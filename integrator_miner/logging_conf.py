"""Logging configuration."""

import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(log_level: str = "INFO", log_file: str = None):
    """
    Setup logging configuration.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional log file path
    """
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_path)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Set specific logger levels
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('newspaper').setLevel(logging.WARNING)


def log_acceptance(mode: str, industry: str, company: str, budget: str, score: int, 
                  cooperation_open: str, url_hash: str):
    """
    Log an accepted opportunity in the standard format.
    
    Args:
        mode: Processing mode (CA, TX, IL, SWEEPER)
        industry: Industry category
        company: Company name
        budget: Budget information
        score: Opportunity score
        cooperation_open: Cooperation status
        url_hash: URL hash for identification
    """
    logger = logging.getLogger(__name__)
    
    budget_str = f"budget:{budget}" if budget else "budget:N/A"
    company_str = company[:30] + "..." if len(company) > 30 else company
    
    logger.info(
        f"ACCEPT [{mode}][{industry}] {company_str} | {budget_str} | "
        f"score:{score} | open:{cooperation_open} | url_hash:{url_hash[:10]}..."
    )


def log_rejection(reason: str, url: str, title: str = ""):
    """
    Log a rejected opportunity.
    
    Args:
        reason: Rejection reason
        url: Article URL
        title: Article title (optional)
    """
    logger = logging.getLogger(__name__)
    
    title_str = f" | {title[:50]}..." if title else ""
    logger.info(f"REJECT [{reason}] {url}{title_str}")


def log_processing_summary(mode: str, processed: int, accepted: int, duplicates: int, 
                         excluded: int, runtime_minutes: float):
    """
    Log processing summary.
    
    Args:
        mode: Processing mode
        processed: Total items processed
        accepted: Items accepted
        duplicates: Duplicate items found
        excluded: Items excluded
        runtime_minutes: Runtime in minutes
    """
    logger = logging.getLogger(__name__)
    
    logger.info(
        f"SUMMARY [{mode}] Processed:{processed} | Accepted:{accepted} | "
        f"Duplicates:{duplicates} | Excluded:{excluded} | "
        f"Runtime:{runtime_minutes:.1f}min"
    ) 