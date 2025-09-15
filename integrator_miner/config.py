"""Configuration loader and management."""

import os
import yaml
from typing import Dict, Any, List
from pathlib import Path


class Config:
    """Configuration manager."""
    
    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Expand environment variables
        config['serper_api_key'] = os.getenv('SERPER_API_KEY', config.get('serper_api_key', ''))
        
        return config
    
    @property
    def serper_api_key(self) -> str:
        return self._config['serper_api_key']
    
    @property
    def ollama_model(self) -> str:
        return self._config['ollama_model']
    
    @property
    def states(self) -> List[str]:
        return self._config['states']
    
    @property
    def industries(self) -> List[str]:
        return self._config['industries']
    
    @property
    def query_sets(self) -> Dict[str, List[str]]:
        return self._config['query_sets']
    
    @property
    def fetch_config(self) -> Dict[str, Any]:
        return self._config['fetch']
    
    @property
    def filters(self) -> Dict[str, Any]:
        return self._config['filters']
    
    @property
    def exclude_keywords(self) -> List[str]:
        """Get exclude keywords for search queries."""
        return self._config.get('filters', {}).get('exclude_keywords', [])
    
    @property
    def scoring_weights(self) -> Dict[str, int]:
        return self._config['scoring_weights']
    
    @property
    def output_config(self) -> Dict[str, Any]:
        return self._config['output'] 