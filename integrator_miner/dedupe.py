"""Deduplication utilities for URLs and titles."""

from urllib.parse import urlparse, urlunparse, parse_qs
from difflib import SequenceMatcher
import hashlib
import re
from typing import Set, Optional
import logging

logger = logging.getLogger(__name__)


def canonical_url(url: str) -> str:
    """
    Convert URL to canonical form for deduplication.
    
    Args:
        url: Original URL
        
    Returns:
        Canonical URL string
    """
    try:
        parsed = urlparse(url.lower().strip())
        
        # Remove common tracking parameters
        tracking_params = {
            'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
            'fbclid', 'gclid', 'ref', 'source', 'campaign',
            '_ga', '_gid', 'mc_cid', 'mc_eid'
        }
        
        # Parse and filter query parameters
        query_dict = parse_qs(parsed.query)
        filtered_query = {
            k: v for k, v in query_dict.items() 
            if k.lower() not in tracking_params
        }
        
        # Reconstruct query string
        if filtered_query:
            query_pairs = []
            for k, v_list in sorted(filtered_query.items()):
                for v in sorted(v_list):
                    query_pairs.append(f"{k}={v}")
            new_query = "&".join(query_pairs)
        else:
            new_query = ""
        
        # Remove trailing slashes from path
        path = parsed.path.rstrip('/')
        if not path:
            path = '/'
        
        # Reconstruct canonical URL
        canonical = urlunparse((
            parsed.scheme,
            parsed.netloc,
            path,
            parsed.params,
            new_query,
            ""  # Remove fragment
        ))
        
        return canonical
        
    except Exception as e:
        logger.warning(f"Error canonicalizing URL {url}: {e}")
        return url.lower().strip()


def url_sha1(url: str) -> str:
    """
    Generate SHA1 hash of canonical URL.
    
    Args:
        url: URL to hash
        
    Returns:
        SHA1 hash string
    """
    canonical = canonical_url(url)
    return hashlib.sha1(canonical.encode("utf-8")).hexdigest()


def title_near_dup(a: str, b: str, threshold: float = 0.90) -> bool:
    """
    Check if two titles are near-duplicates using sequence matching.
    
    Args:
        a: First title
        b: Second title  
        threshold: Similarity threshold (0.0-1.0)
        
    Returns:
        True if titles are similar above threshold
    """
    if not a or not b:
        return False
    
    # Normalize titles
    def normalize_title(title: str) -> str:
        # Convert to lowercase
        title = title.lower().strip()
        # Remove extra whitespace
        title = re.sub(r'\s+', ' ', title)
        # Remove common prefixes/suffixes that don't affect content
        title = re.sub(r'^(breaking|news|update):\s*', '', title)
        title = re.sub(r'\s*-\s*(reuters|ap|bloomberg|cnbc|.*news)$', '', title)
        return title
    
    norm_a = normalize_title(a)
    norm_b = normalize_title(b)
    
    similarity = SequenceMatcher(None, norm_a, norm_b).ratio()
    
    logger.debug(f"Title similarity: {similarity:.3f} - '{norm_a[:50]}...' vs '{norm_b[:50]}...'")
    
    return similarity >= threshold


class DedupeManager:
    """Manager for tracking and detecting duplicates."""
    
    def __init__(self):
        self.seen_urls: Set[str] = set()
        self.seen_titles: list = []  # Keep list to check against all previous titles
        self.url_to_title: dict = {}
    
    def is_url_duplicate(self, url: str) -> bool:
        """Check if URL is a duplicate."""
        url_hash = url_sha1(url)
        if url_hash in self.seen_urls:
            logger.info(f"URL duplicate detected: {url}")
            return True
        
        self.seen_urls.add(url_hash)
        return False
    
    def find_title_duplicate(self, title: str, threshold: float = 0.90) -> Optional[str]:
        """
        Find if title is a near-duplicate of any seen title.
        
        Returns:
            Original URL of duplicate title, or None if no duplicate found
        """
        for seen_title, seen_url in self.seen_titles:
            if title_near_dup(title, seen_title, threshold):
                logger.info(f"Title near-duplicate detected: '{title}' similar to '{seen_title}'")
                return seen_url
        
        return None
    
    def add_title(self, title: str, url: str):
        """Add title to seen list."""
        self.seen_titles.append((title, url))
        self.url_to_title[url] = title
    
    def is_duplicate(self, url: str, title: str) -> Optional[str]:
        """
        Check for both URL and title duplicates.
        
        Returns:
            URL of original item if duplicate found, None otherwise
        """
        # Check URL duplicate first (faster)
        if self.is_url_duplicate(url):
            return self.url_to_title.get(url, url)
        
        # Check title duplicate
        duplicate_url = self.find_title_duplicate(title)
        if duplicate_url:
            return duplicate_url
        
        # Not a duplicate, add to tracking
        self.add_title(title, url)
        return None 