"""Data schemas and column definitions."""

from typing import Dict, Any, Optional
from dataclasses import dataclass

MASTER_COLUMNS = [
    "UUID", "URL", "TitleText", "SourceDate", "IngestedAt", "Region", "State", "City", "Industry",
    "IntegratorCompany", "EndCustomerCompany", "BudgetUSD", "BudgetCurrency", "BudgetSource",
    "ContactName", "ContactTitle", "ContactEmail", "ContactPhone",
    "CooperationOpen", "RFPLink", "OpportunityScore", "ScoreBreakdown",
    "LLM_Summary", "Stage", "Owner", "QuerySeed", "DuplicateOf", "ExcludeReason", "Notes"
]

@dataclass
class ExtractedData:
    """Schema for LLM extracted data."""
    IntegratorCompany: Optional[str] = None
    EndCustomerCompany: Optional[str] = None
    State: Optional[str] = None
    City: Optional[str] = None
    Industry: Optional[str] = None  # retail|manufacturing|cold chain|3PL|null
    BudgetUSD: Optional[float] = None
    BudgetCurrency: Optional[str] = None
    BudgetSource: Optional[str] = None
    ContactName: Optional[str] = None
    ContactTitle: Optional[str] = None
    ContactEmail: Optional[str] = None
    ContactPhone: Optional[str] = None
    CooperationOpen: str = "Unknown"  # Yes|No|Unknown
    RFPLink: Optional[str] = None
    NewsSummary: Optional[str] = None
    ShuttleKeywordsHit: bool = False

@dataclass
class NewsItem:
    """Schema for news item data."""
    title: str
    url: str
    snippet: str
    date: str
    source: str = ""
    text: str = ""
    published: str = "" 