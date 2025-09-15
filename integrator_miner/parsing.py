"""Article parsing using newspaper3k."""

from newspaper import Article
from typing import Dict, Optional
import logging
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)


def download_and_parse(url: str) -> Dict[str, str]:
    """
    Download and parse article content.
    
    Args:
        url: Article URL
        
    Returns:
        Dict with text, title, and published date
    """
    try:
        # Validate URL
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            logger.warning(f"Invalid URL format: {url}")
            return {"text": "", "title": "", "published": ""}
        
        article = Article(url)
        article.download()
        article.parse()
        
        # Extract content
        text = article.text.strip() if article.text else ""
        title = article.title.strip() if article.title else ""
        published = article.publish_date.strftime("%Y-%m-%d") if article.publish_date else ""
        
        logger.debug(f"Parsed article: {len(text)} chars, title: {title[:50]}...")
        
        return {
            "text": text,
            "title": title,
            "published": published
        }
        
    except Exception as e:
        logger.error(f"Failed to parse article from {url}: {e}")
        return {"text": "", "title": "", "published": ""}


def is_article_valid(parsed_content: Dict[str, str], min_chars: int = 300) -> bool:
    """
    Check if parsed article meets minimum requirements.
    
    Args:
        parsed_content: Result from download_and_parse
        min_chars: Minimum character count for article text
        
    Returns:
        True if article is valid for processing
    """
    text = parsed_content.get("text", "")
    
    if len(text) < min_chars:
        logger.debug(f"Article too short: {len(text)} chars (min: {min_chars})")
        return False
    
    # Additional quality checks could go here
    # - Check for paywall indicators
    # - Check for error pages
    # - Check content language
    
    return True


def extract_article_metadata(url: str, parsed_content: Dict[str, str]) -> Dict[str, str]:
    """
    Extract additional metadata from article.
    
    Args:
        url: Original article URL
        parsed_content: Parsed article content
        
    Returns:
        Dict with metadata fields
    """
    metadata = {
        "domain": urlparse(url).netloc,
        "url_path": urlparse(url).path,
        "word_count": len(parsed_content.get("text", "").split()),
        "char_count": len(parsed_content.get("text", "")),
    }
    
    return metadata 