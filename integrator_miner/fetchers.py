"""News fetching from Serper API."""

import requests
import time
from typing import List, Dict, Any, Optional
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging

logger = logging.getLogger(__name__)


class SerperFetcher:
    """Fetcher for Serper API news search."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://google.serper.dev/news"
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create session with retry strategy."""
        session = requests.Session()
        
        # Retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def search_serper(self, query: str, n: int = 20) -> List[Dict[str, Any]]:
        """
        Search news using Serper API.
        
        Args:
            query: Search query string
            n: Number of results to fetch
            
        Returns:
            List of news items with title, link, date, snippet, source
        """
        headers = {"X-API-KEY": self.api_key}
        payload = {"q": query, "num": n}
        
        try:
            logger.info(f"Searching Serper API for: {query}")
            response = self.session.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            news_list = data.get("news", [])
            
            # Standardize the response format
            results = []
            for item in news_list:
                results.append({
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                    "date": item.get("date", ""),
                    "source": item.get("source", "")
                })
            
            logger.info(f"Found {len(results)} news items for query: {query}")
            return results
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching from Serper API: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in Serper search: {e}")
            return []
    
    def search_multiple_queries(self, queries: List[str], n: int = 20, sleep_sec: float = 1.0) -> List[Dict[str, Any]]:
        """
        Search multiple queries with rate limiting.
        
        Args:
            queries: List of search queries
            n: Number of results per query
            sleep_sec: Sleep time between queries
            
        Returns:
            Combined list of all news items
        """
        all_results = []
        
        for i, query in enumerate(queries):
            logger.info(f"Processing query {i+1}/{len(queries)}: {query}")
            
            results = self.search_serper(query, n)
            all_results.extend(results)
            
            # Rate limiting
            if i < len(queries) - 1:  # Don't sleep after last query
                time.sleep(sleep_sec)
        
        logger.info(f"Total news items collected: {len(all_results)}")
        return all_results 