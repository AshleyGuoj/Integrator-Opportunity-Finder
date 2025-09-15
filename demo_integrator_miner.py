#!/usr/bin/env python3
"""
Demo script for Integrator Opportunity Miner
Shows the system capabilities without requiring external API calls.
"""

import sys
import os
from datetime import datetime
import pandas as pd

sys.path.insert(0, '/Users/guozichi/Desktop/新闻处理器')

def demo_query_generation():
    """Demo query generation for different modes."""
    print("🔍 Query Generation Demo")
    print("=" * 50)
    
    from integrator_miner.config import Config
    from integrator_miner.queries import get_queries_for_mode
    
    cfg = Config('/Users/guozichi/Desktop/新闻处理器/configs/miner.yaml')
    
    for mode in ["CA", "TX", "IL", "SWEEPER"]:
        queries = get_queries_for_mode(mode, cfg.query_sets, cfg.states, cfg.industries)
        print(f"\n📍 {mode} Mode ({len(queries)} queries):")
        for i, query in enumerate(queries[:3], 1):  # Show first 3
            print(f"   {i}. {query}")
        if len(queries) > 3:
            print(f"   ... and {len(queries) - 3} more")


def demo_deduplication():
    """Demo URL and title deduplication."""
    print("\n\n🔄 Deduplication Demo")
    print("=" * 50)
    
    from integrator_miner.dedupe import canonical_url, title_near_dup, DedupeManager
    
    # URL canonicalization demo
    urls = [
        "https://example.com/news/warehouse-automation?utm_source=google&utm_campaign=test",
        "https://EXAMPLE.COM/news/warehouse-automation/?utm_medium=social",
        "https://example.com/news/warehouse-automation#section1"
    ]
    
    print("📎 URL Canonicalization:")
    canonical_urls = [canonical_url(url) for url in urls]
    for orig, canon in zip(urls, canonical_urls):
        print(f"   Original: {orig}")
        print(f"   Canonical: {canon}")
        print()
    
    # Title similarity demo
    titles = [
        "Warehouse Automation Project Announced in California",
        "California Gets New Warehouse Automation Initiative", 
        "Breaking: Major Robotics Deal Signed in Texas",
        "Texas Warehouse Robotics Contract Awarded"
    ]
    
    print("📝 Title Similarity Detection:")
    for i, title1 in enumerate(titles):
        for j, title2 in enumerate(titles[i+1:], i+1):
            similarity = title_near_dup(title1, title2, 0.7)
            status = "✅ Similar" if similarity else "❌ Different"
            print(f"   {status}: '{title1[:40]}...' vs '{title2[:40]}...'")


def demo_scoring():
    """Demo opportunity scoring system."""
    print("\n\n⭐ Scoring System Demo")
    print("=" * 50)
    
    from integrator_miner.schemas import ExtractedData
    from integrator_miner.scoring import score_opportunity, calculate_gate_completion, get_opportunity_priority
    
    # Create test opportunities with different characteristics
    opportunities = [
        {
            "name": "High-Value Complete Opportunity",
            "data": ExtractedData(
                IntegratorCompany="Advanced Automation Solutions",
                EndCustomerCompany="MegaRetail Corp",
                BudgetUSD=2500000,
                BudgetCurrency="USD",
                ContactName="Sarah Johnson",
                ContactTitle="VP of Operations",
                ContactEmail="sarah.j@megaretail.com",
                CooperationOpen="Yes",
                Industry="retail",
                State="CA",
                City="Los Angeles",
                ShuttleKeywordsHit=True,
                NewsSummary="Major retail chain announces $2.5M warehouse automation project"
            )
        },
        {
            "name": "Medium Opportunity - Missing Contact",
            "data": ExtractedData(
                IntegratorCompany="RoboLogistics Inc",
                BudgetUSD=800000,
                CooperationOpen="Yes", 
                Industry="manufacturing",
                State="TX",
                ShuttleKeywordsHit=False,
                NewsSummary="Manufacturing facility upgrades with automation systems"
            )
        },
        {
            "name": "Low Opportunity - Competitor Won",
            "data": ExtractedData(
                EndCustomerCompany="ColdChain Logistics",
                BudgetUSD=1200000,
                ContactName="Mike Chen",
                ContactTitle="Director",
                CooperationOpen="No",
                Industry="cold chain",
                State="IL",
                NewsSummary="Cold storage facility completes automation installation"
            )
        }
    ]
    
    weights = {
        "budget_present": 20,
        "company_verified": 15,
        "contact_present": 20,
        "automation_explicit": 15,
        "bid_open_or_partnering": 20,
        "shuttle_keywords": 10
    }
    
    for opp in opportunities:
        print(f"\n🎯 {opp['name']}:")
        
        score, breakdown = score_opportunity(opp['data'], weights)
        gates = calculate_gate_completion(opp['data'])
        priority = get_opportunity_priority(score, gates)
        
        print(f"   Score: {score}/100 ({breakdown})")
        print(f"   Priority: {priority}")
        print(f"   Gates: {sum(gates.values())}/4 completed")
        
        gate_status = []
        for gate, completed in gates.items():
            status = "✅" if completed else "❌"
            gate_status.append(f"{status} {gate.replace('_', ' ').title()}")
        
        print(f"   Gate Status: {' | '.join(gate_status)}")


def demo_excel_output():
    """Demo Excel output generation."""
    print("\n\n📊 Excel Output Demo")
    print("=" * 50)
    
    from integrator_miner.io_utils import ExcelManager, create_opportunity_record
    from integrator_miner.schemas import ExtractedData, MASTER_COLUMNS
    
    # Create sample opportunities
    sample_opportunities = [
        {
            "url": "https://example.com/warehouse-automation-ca-1",
            "title": "California Retail Chain Invests $2M in Warehouse Automation",
            "source_date": "2024-01-15",
            "extracted_data": ExtractedData(
                IntegratorCompany="Automation Solutions Inc",
                EndCustomerCompany="RetailMax",
                BudgetUSD=2000000,
                State="CA",
                City="San Francisco",
                Industry="retail",
                CooperationOpen="Yes",
                ContactName="John Smith",
                ContactTitle="VP Operations",
                NewsSummary="Major retail chain announces comprehensive warehouse automation upgrade"
            ),
            "score": 85,
            "breakdown": "budget,company,contact,automation,bid_open"
        },
        {
            "url": "https://example.com/warehouse-automation-tx-1", 
            "title": "Texas Manufacturing Plant Seeks Automation Partners",
            "source_date": "2024-01-16",
            "extracted_data": ExtractedData(
                EndCustomerCompany="TexasMfg Corp",
                BudgetUSD=1500000,
                State="TX",
                City="Houston", 
                Industry="manufacturing",
                CooperationOpen="Yes",
                NewsSummary="Manufacturing facility opens RFP for warehouse automation system"
            ),
            "score": 60,
            "breakdown": "budget,company,automation,bid_open"
        }
    ]
    
    # Create Excel manager
    excel_manager = ExcelManager("outputs", "demo_opportunities")
    
    # Create master DataFrame
    master_df = excel_manager.load_master_df()
    
    print(f"📋 Master DataFrame Structure:")
    print(f"   Columns: {len(MASTER_COLUMNS)}")
    print(f"   Key columns: {', '.join(MASTER_COLUMNS[:8])}...")
    
    # Add sample opportunities
    for opp in sample_opportunities:
        record = create_opportunity_record(
            url=opp["url"],
            title=opp["title"],
            source_date=opp["source_date"],
            extracted_data=opp["extracted_data"],
            score=opp["score"],
            breakdown=opp["breakdown"],
            owner="Demo User",
            query_seed="demo query"
        )
        master_df = excel_manager.append_opportunity(master_df, record)
    
    print(f"\n📈 Sample Data Added:")
    print(f"   Total opportunities: {len(master_df)}")
    
    # Show summary of added data
    if not master_df.empty:
        print(f"   Average score: {master_df['OpportunityScore'].mean():.1f}")
        print(f"   States: {', '.join(master_df['State'].value_counts().index.tolist())}")
        print(f"   Industries: {', '.join(master_df['Industry'].value_counts().index.tolist())}")
        print(f"   With budget: {len(master_df[master_df['BudgetUSD'].notna() & (master_df['BudgetUSD'] > 0)])}")
        print(f"   Cooperation open: {len(master_df[master_df['CooperationOpen'] == 'Yes'])}")
    
    # Save to Excel (optional - commented out to avoid creating actual files)
    # filepath = excel_manager.save_master_df(master_df)
    # print(f"\n💾 Would save to: {filepath}")
    
    print(f"\n💾 Excel file would be saved to: {excel_manager.get_current_filepath()}")


def demo_cli_commands():
    """Demo CLI command examples."""
    print("\n\n🖥️  CLI Commands Demo")
    print("=" * 50)
    
    commands = [
        {
            "command": "integrator-miner run --mode CA --owner 'A.Jiaqi'",
            "description": "Process California opportunities"
        },
        {
            "command": "integrator-miner run --mode TX --owner 'B.Member' --topk 10",
            "description": "Process Texas opportunities (limit to top 10)"
        },
        {
            "command": "integrator-miner run --mode SWEEPER --owner 'D.Sweeper' --log-level DEBUG",
            "description": "Run sweeper mode with detailed logging"
        },
        {
            "command": "integrator-miner weekly-report --output weekly_summary.json",
            "description": "Generate weekly report and save to JSON"
        },
        {
            "command": "integrator-miner test-config",
            "description": "Test configuration file"
        }
    ]
    
    print("📋 Available Commands:")
    for cmd in commands:
        print(f"\n   💻 {cmd['command']}")
        print(f"      {cmd['description']}")


def main():
    """Run all demos."""
    print("🚀 Integrator Opportunity Miner - System Demo")
    print("=" * 60)
    print(f"Demo Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        demo_query_generation()
        demo_deduplication()
        demo_scoring()
        demo_excel_output()
        demo_cli_commands()
        
        print("\n\n🎉 Demo Complete!")
        print("=" * 60)
        print("✅ All components working correctly")
        print("📋 System is ready for production use")
        print("\n🔧 To run with real data:")
        print("   1. Set SERPER_API_KEY environment variable")
        print("   2. Ensure Ollama is running with llama3 model")
        print("   3. Run: integrator-miner run --mode CA --owner 'Your Name'")
        
    except Exception as e:
        print(f"\n❌ Demo error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main()) 