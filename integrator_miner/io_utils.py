"""Input/Output utilities for Excel and data management."""

import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import uuid
import logging
from .schemas import MASTER_COLUMNS

logger = logging.getLogger(__name__)


class ExcelManager:
    """Manager for Excel file operations with unique file generation."""
    
    def __init__(self, output_dir: str, filename_prefix: str = "warehouse_opportunities", unique_per_run: bool = True):
        self.output_dir = Path(output_dir)
        self.filename_prefix = filename_prefix
        self.unique_per_run = unique_per_run
        self.output_dir.mkdir(exist_ok=True)
        
        # 为每次运行生成唯一的时间戳
        if unique_per_run:
            self.run_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        else:
            self.run_timestamp = datetime.now().strftime("%Y%m%d")
    
    def get_current_filename(self) -> str:
        """Get current Excel filename with date and optional timestamp."""
        if self.unique_per_run:
            return f"{self.filename_prefix}_{self.run_timestamp}.xlsx"
        else:
            date_str = datetime.now().strftime("%Y%m%d")
            return f"{self.filename_prefix}_{date_str}.xlsx"
    
    def get_current_filepath(self) -> Path:
        """Get current Excel file path."""
        return self.output_dir / self.get_current_filename()
    
    def get_master_filename(self, mode: str = "", owner: str = "") -> str:
        """Get master filename with mode and owner information."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 构建文件名组件
        components = [self.filename_prefix]
        
        if mode:
            components.append(mode.lower())
        if owner:
            # 清理owner名称，移除特殊字符
            clean_owner = "".join(c for c in owner if c.isalnum() or c in (' ', '-', '_')).strip()
            clean_owner = clean_owner.replace(' ', '_')[:20]  # 限制长度
            if clean_owner:
                components.append(clean_owner)
        
        components.append(timestamp)
        
        return "_".join(components) + ".xlsx"
    
    def create_unique_filepath(self, mode: str = "", owner: str = "") -> Path:
        """Create a unique filepath for this run."""
        filename = self.get_master_filename(mode, owner)
        return self.output_dir / filename
    
    def load_master_df(self) -> pd.DataFrame:
        """
        Load existing master DataFrame or create new one.
        For unique files, always create new DataFrame.
        
        Returns:
            DataFrame with master columns
        """
        if self.unique_per_run:
            # 每次运行都创建新的DataFrame
            logger.info(f"Creating new Excel file: {self.get_current_filepath()}")
            return self._create_empty_master_df()
        else:
            # 原有逻辑：尝试加载现有文件
            filepath = self.get_current_filepath()
            
            if filepath.exists():
                logger.info(f"Loading existing Excel file: {filepath}")
                try:
                    df = pd.read_excel(filepath)
                    # Ensure all required columns exist
                    for col in MASTER_COLUMNS:
                        if col not in df.columns:
                            df[col] = ""
                    return df
                except Exception as e:
                    logger.error(f"Error loading Excel file: {e}")
                    return self._create_empty_master_df()
            else:
                logger.info(f"Creating new Excel file: {filepath}")
                return self._create_empty_master_df()
    
    def _create_empty_master_df(self) -> pd.DataFrame:
        """Create empty DataFrame with master columns."""
        return pd.DataFrame(columns=MASTER_COLUMNS)
    
    def save_master_df(self, df: pd.DataFrame) -> Path:
        """
        Save master DataFrame to Excel.
        
        Args:
            df: DataFrame to save
            
        Returns:
            Path to saved file
        """
        filepath = self.get_current_filepath()
        
        try:
            # Ensure column order
            df = df.reindex(columns=MASTER_COLUMNS, fill_value="")
            
            # Save to Excel with formatting
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Opportunities', index=False)
                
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
            
            logger.info(f"Saved {len(df)} opportunities to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error saving Excel file: {e}")
            raise
    
    def append_opportunity(self, df: pd.DataFrame, opportunity_data: Dict[str, Any]) -> pd.DataFrame:
        """
        Append opportunity to DataFrame.
        
        Args:
            df: Existing DataFrame
            opportunity_data: Dictionary with opportunity data
            
        Returns:
            Updated DataFrame
        """
        # Generate UUID if not provided
        if 'UUID' not in opportunity_data or not opportunity_data['UUID']:
            opportunity_data['UUID'] = str(uuid.uuid4())
        
        # Set ingestion timestamp
        opportunity_data['IngestedAt'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Create new row
        new_row = pd.DataFrame([opportunity_data])
        
        # Append to existing DataFrame
        updated_df = pd.concat([df, new_row], ignore_index=True)
        
        return updated_df


def create_opportunity_record(
    url: str,
    title: str,
    source_date: str,
    extracted_data: Any,  # ExtractedData object
    score: int,
    breakdown: str,
    owner: str,
    query_seed: str,
    duplicate_of: str = None,
    exclude_reason: str = None,
    notes: str = None
) -> Dict[str, Any]:
    """
    Create a standardized opportunity record.
    
    Returns:
        Dictionary with all master columns
    """
    from .dedupe import url_sha1
    
    # Convert ExtractedData to dict
    if hasattr(extracted_data, '__dict__'):
        extracted_dict = extracted_data.__dict__
    else:
        extracted_dict = extracted_data
    
    # Create base record
    record = {
        'UUID': str(uuid.uuid4()),
        'URL': url,
        'TitleText': title,
        'SourceDate': source_date,
        'IngestedAt': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'Region': 'USA',  # Default region
        'OpportunityScore': score,
        'ScoreBreakdown': breakdown,
        'Stage': 'ACCEPTED',
        'Owner': owner,
        'QuerySeed': query_seed,
        'DuplicateOf': duplicate_of,
        'ExcludeReason': exclude_reason,
        'Notes': notes
    }
    
    # Add extracted data fields
    for field in MASTER_COLUMNS:
        if field not in record:
            record[field] = extracted_dict.get(field, None)
    
    return record


def list_output_files(output_dir: str, pattern: str = "warehouse_opportunities_*.xlsx") -> List[Path]:
    """
    List all output files in the directory.
    
    Args:
        output_dir: Output directory path
        pattern: File pattern to match
        
    Returns:
        List of file paths sorted by modification time (newest first)
    """
    output_path = Path(output_dir)
    if not output_path.exists():
        return []
    
    files = list(output_path.glob(pattern))
    # Sort by modification time, newest first
    files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    return files


def get_latest_output_file(output_dir: str) -> Optional[Path]:
    """
    Get the most recently created output file.
    
    Args:
        output_dir: Output directory path
        
    Returns:
        Path to latest file or None if no files found
    """
    files = list_output_files(output_dir)
    return files[0] if files else None 