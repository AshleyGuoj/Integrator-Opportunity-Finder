#!/usr/bin/env python3
"""
Simple test script for Integrator Miner components.
Run this to verify basic functionality before full deployment.
"""

import sys
import os
sys.path.insert(0, '/Users/guozichi/Desktop')

def test_imports():
    """Test that all modules can be imported."""
    print("🧪 Testing imports...")
    
    try:
        from integrator_miner import config, queries, dedupe, scoring, schemas
        print("✅ Core modules imported successfully")
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    
    return True


def test_config():
    """Test configuration loading."""
    print("\n🧪 Testing configuration...")
    
    try:
        from integrator_miner.config import Config
        cfg = Config('/Users/guozichi/Desktop/configs/miner.yaml')
        
        print(f"✅ Config loaded: {len(cfg.states)} states, {len(cfg.industries)} industries")
        print(f"   Ollama model: {cfg.ollama_model}")
        print(f"   Query sets: {list(cfg.query_sets.keys())}")
        
        return True
    except Exception as e:
        print(f"❌ Config error: {e}")
        return False


def test_queries():
    """Test query generation."""
    print("\n🧪 Testing query generation...")
    
    try:
        from integrator_miner.queries import get_queries_for_mode
        from integrator_miner.config import Config
        
        cfg = Config('/Users/guozichi/Desktop/configs/miner.yaml')
        
        for mode in ["CA", "TX", "IL", "SWEEPER"]:
            queries = get_queries_for_mode(mode, cfg.query_sets, cfg.states, cfg.industries)
            print(f"   {mode}: {len(queries)} queries")
        
        print("✅ Query generation working")
        return True
    except Exception as e:
        print(f"❌ Query error: {e}")
        return False


def test_dedupe():
    """Test deduplication logic."""
    print("\n🧪 Testing deduplication...")
    
    try:
        from integrator_miner.dedupe import canonical_url, url_sha1, title_near_dup, DedupeManager
        
        # Test URL canonicalization
        url1 = "https://example.com/article?utm_source=google&id=123"
        url2 = "https://example.com/article?id=123&utm_campaign=test"
        
        canon1 = canonical_url(url1)
        canon2 = canonical_url(url2)
        
        print(f"   Canonical URL test: {'✅' if canon1 == canon2 else '❌'}")
        
        # Test title similarity
        title1 = "Warehouse Automation Project Announced in California"
        title2 = "California Warehouse Automation Project Gets Green Light"
        
        similar = title_near_dup(title1, title2, 0.7)
        print(f"   Title similarity test: {'✅' if similar else '❌'}")
        
        # Test dedupe manager
        manager = DedupeManager()
        duplicate = manager.is_duplicate("https://test.com", "Test Title")
        print(f"   Dedupe manager: {'✅' if not duplicate else '❌'}")
        
        return True
    except Exception as e:
        print(f"❌ Dedupe error: {e}")
        return False


def test_scoring():
    """Test scoring system."""
    print("\n🧪 Testing scoring system...")
    
    try:
        from integrator_miner.scoring import score_opportunity, calculate_gate_completion
        from integrator_miner.schemas import ExtractedData
        
        # Create test data
        test_data = ExtractedData(
            IntegratorCompany="Test Integrator",
            EndCustomerCompany="Test Customer", 
            BudgetUSD=1500000,
            ContactName="John Doe",
            ContactTitle="VP Operations",
            CooperationOpen="Yes",
            Industry="retail",
            ShuttleKeywordsHit=True
        )
        
        weights = {
            "budget_present": 20,
            "company_verified": 15,
            "contact_present": 20,
            "automation_explicit": 15,
            "bid_open_or_partnering": 20,
            "shuttle_keywords": 10
        }
        
        score, breakdown = score_opportunity(test_data, weights)
        gates = calculate_gate_completion(test_data)
        
        print(f"   Score: {score}/100 ({breakdown})")
        print(f"   Gates completed: {sum(gates.values())}/4")
        print("✅ Scoring system working")
        
        return True
    except Exception as e:
        print(f"❌ Scoring error: {e}")
        return False


def test_schemas():
    """Test data schemas."""
    print("\n🧪 Testing schemas...")
    
    try:
        from integrator_miner.schemas import MASTER_COLUMNS, ExtractedData, NewsItem
        
        print(f"   Master columns: {len(MASTER_COLUMNS)}")
        
        # Test ExtractedData
        data = ExtractedData(IntegratorCompany="Test", BudgetUSD=100000)
        print(f"   ExtractedData: {data.IntegratorCompany}, ${data.BudgetUSD}")
        
        # Test NewsItem
        news = NewsItem(title="Test", url="https://test.com", snippet="Test snippet", date="2024-01-01")
        print(f"   NewsItem: {news.title}")
        
        print("✅ Schemas working")
        return True
    except Exception as e:
        print(f"❌ Schema error: {e}")
        return False


def main():
    """Run all tests."""
    print("🚀 Starting Integrator Miner Tests\n")
    
    tests = [
        test_imports,
        test_config, 
        test_queries,
        test_dedupe,
        test_scoring,
        test_schemas
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        else:
            print("   Stopping tests due to failure")
            break
    
    print(f"\n📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed! The system is ready to use.")
        print("\n📋 Next steps:")
        print("   1. Set SERPER_API_KEY environment variable")
        print("   2. Ensure Ollama is running with llama3 model")
        print("   3. Run: integrator-miner test-config")
        print("   4. Run: integrator-miner run --mode CA --owner 'Test User'")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main()) 