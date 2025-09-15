"""Main processing pipeline."""

import time
import pandas as pd
from typing import List, Dict, Any
import logging
from datetime import datetime

from .config import Config
from .queries import get_queries_for_mode
from .fetchers import SerperFetcher
from .parsing import download_and_parse, is_article_valid
from .dedupe import DedupeManager, url_sha1
from .extractor import LLMExtractor
from .scoring import score_opportunity
from .io_utils import ExcelManager, create_opportunity_record
from .logging_conf import log_acceptance, log_rejection, log_processing_summary

logger = logging.getLogger(__name__)


class IntegratorMinerPipeline:
    """Main processing pipeline for integrator opportunity mining."""
    
    def __init__(self, config: Config):
        self.config = config
        self.fetcher = SerperFetcher(config.serper_api_key)
        self.extractor = LLMExtractor(config.ollama_model)
        self.excel_manager = ExcelManager(
            config.output_config['excel_dir'],
            config.output_config['master_filename_prefix'],
            unique_per_run=True  # 每次运行生成唯一文件
        )
        self.dedupe_manager = DedupeManager()
        
        # Counters for summary
        self.stats = {
            'processed': 0,
            'accepted': 0,
            'duplicates': 0,
            'excluded': 0,
            'parsing_errors': 0
        }
    
    def run_query(self, query: str, owner: str) -> List[Dict[str, Any]]:
        """
        Process a single query and return accepted opportunities.
        
        Args:
            query: Search query string
            owner: Owner/processor name
            
        Returns:
            List of accepted opportunity records
        """
        logger.info(f"Processing query: {query}")
        
        # Fetch news items
        news_items = self.fetcher.search_serper(
            query, 
            self.config.fetch_config['per_query_limit']
        )
        
        if not news_items:
            logger.warning(f"No news items found for query: {query}")
            return []
        
        # Process top K items
        top_k = min(
            len(news_items), 
            self.config.fetch_config['deep_process_top_k']
        )
        
        accepted_opportunities = []
        
        for i, item in enumerate(news_items[:top_k]):
            logger.info(f"Processing article {i+1}/{top_k}: {item['title'][:60]}...")
            
            self.stats['processed'] += 1
            
            try:
                # Check for duplicates
                duplicate_url = self.dedupe_manager.is_duplicate(item['link'], item['title'])
                if duplicate_url:
                    self.stats['duplicates'] += 1
                    log_rejection("DUPLICATE", item['link'], item['title'])
                    
                    # Still create record but mark as duplicate
                    record = create_opportunity_record(
                        url=item['link'],
                        title=item['title'],
                        source_date=item['date'],
                        extracted_data=None,
                        score=0,
                        breakdown="",
                        owner=owner,
                        query_seed=query,
                        duplicate_of=duplicate_url
                    )
                    accepted_opportunities.append(record)
                    continue
                
                # Parse article content
                parsed_content = download_and_parse(item['link'])
                
                if not is_article_valid(parsed_content, self.config.filters['min_article_chars']):
                    self.stats['parsing_errors'] += 1
                    log_rejection("PARSE_ERROR", item['link'], item['title'])
                    continue
                
                # Check for giant company exclusions
                exclude_reason = self.extractor.check_giant_exclusion(
                    parsed_content['text'], 
                    item['title'],
                    self.config.filters['exclude_giants']
                )
                
                if exclude_reason:
                    self.stats['excluded'] += 1
                    log_rejection("GIANT_EXCLUDED", item['link'], item['title'])
                    
                    # Create record but mark as excluded
                    record = create_opportunity_record(
                        url=item['link'],
                        title=item['title'],
                        source_date=item['date'],
                        extracted_data=None,
                        score=0,
                        breakdown="",
                        owner=owner,
                        query_seed=query,
                        exclude_reason=f"Mentions {exclude_reason}"
                    )
                    accepted_opportunities.append(record)
                    continue
                
                # Extract information using LLM
                extracted_data = self.extractor.extract_sales_info(
                    title=item['title'],
                    url=item['link'],
                    article_text=parsed_content['text'],
                    published=parsed_content['published']
                )
                
                if not extracted_data:
                    logger.warning(f"Failed to extract data from: {item['link']}")
                    continue
                
                # Score the opportunity
                score, breakdown = score_opportunity(
                    extracted_data, 
                    self.config.scoring_weights,
                    parsed_content['text']
                )
                
                # Create opportunity record
                record = create_opportunity_record(
                    url=item['link'],
                    title=item['title'],
                    source_date=item['date'] or parsed_content['published'],
                    extracted_data=extracted_data,
                    score=score,
                    breakdown=breakdown,
                    owner=owner,
                    query_seed=query
                )
                
                accepted_opportunities.append(record)
                self.stats['accepted'] += 1
                
                # Log acceptance
                company = extracted_data.IntegratorCompany or extracted_data.EndCustomerCompany or "Unknown"
                budget = f"${extracted_data.BudgetUSD:,.0f}" if extracted_data.BudgetUSD else "N/A"
                
                log_acceptance(
                    mode=owner,  # Using owner as mode for now
                    industry=extracted_data.Industry or "unknown",
                    company=company,
                    budget=budget,
                    score=score,
                    cooperation_open=extracted_data.CooperationOpen,
                    url_hash=url_sha1(item['link'])
                )
                
            except Exception as e:
                logger.error(f"Error processing article {item['link']}: {e}")
                continue
            
            # Rate limiting between articles
            if i < top_k - 1:  # Don't sleep after last article
                time.sleep(self.config.fetch_config['sleep_between_articles_sec'])
        
        return accepted_opportunities
    
    def run_batch(self, mode: str, owner: str) -> int:
        """
        Run batch processing for a specific mode.
        
        Args:
            mode: Processing mode (CA, TX, IL, SWEEPER)
            owner: Owner/processor name
            
        Returns:
            Number of opportunities processed
        """
        start_time = time.time()
        
        logger.info(f"Starting batch processing: mode={mode}, owner={owner}")
        
        # Reset stats
        self.stats = {k: 0 for k in self.stats}
        
        # Get queries for this mode with exclusion keywords
        queries = get_queries_for_mode(
            mode, 
            self.config.query_sets,
            self.config.states,
            self.config.industries,
            self.config.exclude_keywords
        )
        
        logger.info(f"Processing {len(queries)} queries for mode {mode}")
        
        # Load existing master DataFrame
        master_df = self.excel_manager.load_master_df()
        initial_count = len(master_df)
        
        # Process all queries
        all_opportunities = []
        
        for query in queries:
            opportunities = self.run_query(query, owner)
            all_opportunities.extend(opportunities)
        
        # Add opportunities to master DataFrame
        for opportunity in all_opportunities:
            master_df = self.excel_manager.append_opportunity(master_df, opportunity)
        
        # Save to unique file with mode and owner information
        unique_filepath = self.excel_manager.create_unique_filepath(mode, owner)
        
        # Update the excel manager to use the unique filepath for this run
        original_filename = self.excel_manager.get_current_filename()
        self.excel_manager.run_timestamp = unique_filepath.stem.replace(self.excel_manager.filename_prefix + "_", "")
        
        if all_opportunities or len(master_df) > 0:
            # Save to the unique file
            try:
                # Ensure column order
                master_df = master_df.reindex(columns=self.excel_manager._create_empty_master_df().columns, fill_value="")
                
                # Save to Excel with formatting
                with pd.ExcelWriter(unique_filepath, engine='openpyxl') as writer:
                    master_df.to_excel(writer, sheet_name='Opportunities', index=False)
                    
                    # Get workbook and worksheet for formatting
                    workbook = writer.book
                    worksheet = writer.sheets['Opportunities']
                    
                    # Auto-adjust column widths
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        
                        # Set width with reasonable limits
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
                
                logger.info(f"Saved {len(all_opportunities)} new opportunities to {unique_filepath}")
                
            except Exception as e:
                logger.error(f"Error saving to unique file: {e}")
                # Fallback to original save method
                filepath = self.excel_manager.save_master_df(master_df)
                logger.info(f"Fallback: Saved to {filepath}")
        else:
            logger.info("No opportunities to save")
            unique_filepath = None
        
        # Calculate runtime
        runtime_minutes = (time.time() - start_time) / 60
        
        # Log summary
        log_processing_summary(
            mode=mode,
            processed=self.stats['processed'],
            accepted=self.stats['accepted'],
            duplicates=self.stats['duplicates'],
            excluded=self.stats['excluded'],
            runtime_minutes=runtime_minutes
        )
        
        final_count = len(master_df)
        logger.info(f"Unique file contains {final_count} opportunities (processed {len(all_opportunities)} new)")
        
        # Print the unique file path for user reference
        if unique_filepath:
            print(f"📁 Unique output file: {unique_filepath}")
        
        return len(all_opportunities)
    
    def generate_weekly_report(self) -> Dict[str, Any]:
        """Generate weekly summary report."""
        master_df = self.excel_manager.load_master_df()
        
        if master_df.empty:
            logger.info("No data available for weekly report")
            return {}
        
        # Basic statistics
        total_opportunities = len(master_df)
        high_score = len(master_df[master_df['OpportunityScore'] >= 60])
        with_budget = len(master_df[master_df['BudgetUSD'].notna() & (master_df['BudgetUSD'] > 0)])
        cooperation_open = len(master_df[master_df['CooperationOpen'] == 'Yes'])
        
        # This week's additions
        import pandas as pd
        now = datetime.now()
        week_start = now - pd.Timedelta(days=7)
        
        master_df['IngestedAt_dt'] = pd.to_datetime(master_df['IngestedAt'], errors='coerce')
        this_week = master_df[master_df['IngestedAt_dt'] >= week_start]
        
        report = {
            'report_date': now.strftime('%Y-%m-%d'),
            'total_opportunities': total_opportunities,
            'new_this_week': len(this_week),
            'high_score_opportunities': high_score,
            'opportunities_with_budget': with_budget,
            'cooperation_open': cooperation_open,
            'top_states': master_df['State'].value_counts().head(5).to_dict(),
            'top_industries': master_df['Industry'].value_counts().head(5).to_dict(),
            'average_score': master_df['OpportunityScore'].mean(),
            'excel_file': str(self.excel_manager.get_current_filepath())
        }
        
        logger.info(f"Weekly report generated: {report}")
        return report 