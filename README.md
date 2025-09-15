# 🚀 Integrator Opportunity Miner

A production-grade tool for mining warehouse automation system integrator opportunities from news sources, designed for B2B sales teams.

## Features

- **Multi-source News Mining**: Uses Serper API to search Google News
- **AI-Powered Extraction**: Leverages local Ollama LLM for information extraction
- **Intelligent Deduplication**: URL canonicalization and title similarity matching
- **Opportunity Scoring**: 4-gate scoring system aligned with sales process
- **Excel Integration**: Weekly Excel reports with formatted output
- **State-based Processing**: Separate processing modes for CA, TX, IL, and SWEEPER
- **Robust Error Handling**: Comprehensive logging and retry mechanisms

## Quick Start

### 1. Installation

```bash
# Clone and install
git clone <repository-url>
cd integrator-miner
pip install -r requirements.txt
pip install -e .
```

### 2. Environment Setup

```bash
# Set Serper API key
export SERPER_API_KEY="your_api_key_here"

# Ensure Ollama is running with llama3 model
ollama pull llama3
ollama serve
```

### 3. Configuration

Edit `configs/miner.yaml` to customize:
- Query sets and search terms
- Scoring weights
- Processing limits
- Output settings

### 4. Run Processing

```bash
# Process California opportunities
integrator-miner run --mode CA --owner "A.Jiaqi"

# Process Texas opportunities  
integrator-miner run --mode TX --owner "B.Member"

# Process Illinois opportunities
integrator-miner run --mode IL --owner "C.Member"

# Run sweeper (partnership + company-specific queries)
integrator-miner run --mode SWEEPER --owner "D.Sweeper"

# Generate weekly report
integrator-miner weekly-report
```

## Architecture

### Directory Structure

```
integrator_miner/
├── __init__.py
├── config.py          # Configuration management
├── queries.py         # Query building and templates
├── fetchers.py        # Serper API integration
├── parsing.py         # Article content extraction
├── dedupe.py          # Deduplication logic
├── extractor.py       # LLM-based information extraction
├── scoring.py         # Opportunity scoring system
├── io_utils.py        # Excel I/O operations
├── pipeline.py        # Main processing pipeline
├── cli.py             # Command line interface
├── schemas.py         # Data schemas and models
└── logging_conf.py    # Logging configuration

configs/
└── miner.yaml         # Main configuration file

outputs/
└── warehouse_opportunities_YYYYMMDD.xlsx  # Generated reports
```

### Processing Pipeline

1. **Query Generation**: Build search queries based on mode (CA/TX/IL/SWEEPER)
2. **News Fetching**: Search Serper API for relevant articles
3. **Content Parsing**: Extract full article text using newspaper3k
4. **Deduplication**: Check for URL and title duplicates
5. **Giant Filtering**: Exclude articles mentioning major competitors
6. **LLM Extraction**: Extract structured data using Ollama
7. **Opportunity Scoring**: Apply weighted scoring algorithm
8. **Excel Output**: Save to formatted Excel with all master columns

### 4-Gate Scoring System

The system evaluates opportunities against four key gates:

1. **Company Found**: IntegratorCompany or EndCustomerCompany identified
2. **Budget Found**: BudgetUSD amount extracted
3. **Decision Maker Found**: Contact with relevant title identified  
4. **Bid-Open Confirmed**: CooperationOpen = "Yes"

## Configuration

### Query Sets

- **geo_industry**: State-specific automation queries
- **coop_project**: Partnership and collaboration queries  
- **list_driven**: Company-specific targeted queries

### Scoring Weights

```yaml
scoring_weights:
  budget_present: 20
  company_verified: 15
  contact_present: 20
  automation_explicit: 15
  bid_open_or_partnering: 20
  shuttle_keywords: 10
```

### Processing Modes

- **CA/TX/IL**: State-specific processing with geo_industry queries
- **SWEEPER**: Broader sweep using coop_project + list_driven queries

## Scheduling

Add to crontab for automated weekly processing:

```bash
# Every Monday 7:00 AM - California
0 7 * * 1  /usr/bin/env bash -lc 'cd /path/to/project && source venv/bin/activate && integrator-miner run --mode CA --owner "A.Jiaqi"'

# Every Tuesday 7:00 AM - Texas  
0 7 * * 2  /usr/bin/env bash -lc 'cd /path/to/project && source venv/bin/activate && integrator-miner run --mode TX --owner "B.Member"'

# Every Wednesday 7:00 AM - Illinois
0 7 * * 3  /usr/bin/env bash -lc 'cd /path/to/project && source venv/bin/activate && integrator-miner run --mode IL --owner "C.Member"'

# Every day 7:00 AM - Sweeper
0 7 * * *  /usr/bin/env bash -lc 'cd /path/to/project && source venv/bin/activate && integrator-miner run --mode SWEEPER --owner "D.Sweeper"'
```

## Output Format

Excel files contain all master columns:

- **Basic Info**: UUID, URL, TitleText, SourceDate, IngestedAt
- **Location**: Region, State, City, Industry  
- **Companies**: IntegratorCompany, EndCustomerCompany
- **Budget**: BudgetUSD, BudgetCurrency, BudgetSource
- **Contacts**: ContactName, ContactTitle, ContactEmail, ContactPhone
- **Opportunity**: CooperationOpen, RFPLink, OpportunityScore, ScoreBreakdown
- **Processing**: LLM_Summary, Stage, Owner, QuerySeed, DuplicateOf, ExcludeReason, Notes

## Commands

```bash
# Test configuration
integrator-miner test-config

# Run with custom parameters
integrator-miner run --mode CA --owner "User" --topk 10 --outdir custom_output

# Generate report with JSON export
integrator-miner weekly-report --output report.json

# Show version
integrator-miner version
```

## Logging

The system provides comprehensive logging:

- **ACCEPT**: Successfully processed opportunities
- **REJECT**: Filtered out articles with reasons
- **SUMMARY**: Processing statistics and runtime

Example log output:
```
ACCEPT [CA][retail] Bastian Solutions | budget:$1.5M | score:80 | open:Yes | url_hash:abc123...
REJECT [DUPLICATE] https://example.com/article | Similar title found
SUMMARY [CA] Processed:45 | Accepted:12 | Duplicates:8 | Excluded:3 | Runtime:15.2min
```

## Dependencies

- **requests**: HTTP client for API calls
- **pandas**: Data manipulation and Excel I/O
- **newspaper3k**: Article content extraction  
- **ollama**: Local LLM integration
- **typer**: Command line interface
- **pyyaml**: Configuration file parsing
- **openpyxl**: Excel file generation

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
1. Check the logs for detailed error messages
2. Verify Serper API key and Ollama setup
3. Test configuration with `integrator-miner test-config`
4. Review query performance and adjust limits if needed 