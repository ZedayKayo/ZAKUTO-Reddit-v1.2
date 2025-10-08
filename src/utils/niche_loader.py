import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from .logger_config import setup_logger

logger = setup_logger(__name__)

class NicheLoader:
    """Loads and manages niche configurations from the config/niches directory."""
    
    def __init__(self):
        """Initialize the niche loader with the config directory path."""
        self.project_root = Path(__file__).resolve().parent.parent.parent
        self.niches_dir = self.project_root / "config" / "niches"
        
    def get_niche(self, niche_name: str) -> Optional[Dict[str, Any]]:
        """
        Load a specific niche configuration.
        
        Args:
            niche_name: The name of the niche (without .json extension)
            
        Returns:
            The niche configuration as a dictionary, or None if not found
        """
        try:
            niche_path = self.niches_dir / f"{niche_name}.json"
            
            if not niche_path.exists():
                logger.warning(f"Niche configuration not found: {niche_path}")
                return None
                
            with open(niche_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                logger.info(f"Loaded niche configuration: {niche_name}")
                return config
                
        except Exception as e:
            logger.error(f"Error loading niche configuration {niche_name}: {e}")
            return None
    
    def list_niches(self) -> List[str]:
        """
        List all available niche configurations.
        
        Returns:
            List of niche names (without .json extension)
        """
        try:
            if not self.niches_dir.exists():
                logger.warning(f"Niche directory not found: {self.niches_dir}")
                return []
                
            niches = []
            for file_path in self.niches_dir.glob("*.json"):
                niches.append(file_path.stem)
                
            logger.info(f"Found {len(niches)} niche configurations: {niches}")
            return sorted(niches)
            
        except Exception as e:
            logger.error(f"Error listing niches: {e}")
            return []
    
    def get_prompts_for_generator(self, niche_name: str, generator_type: str) -> Optional[Dict[str, str]]:
        """
        Get prompt configuration for a specific generator type within a niche.
        
        Args:
            niche_name: The name of the niche
            generator_type: The type of generator (e.g., 'content', 'image', 'thumbnail', 'metadata')
            
        Returns:
            Dictionary containing prompt configuration, or None if not found
        """
        try:
            niche_config = self.get_niche(niche_name)
            if not niche_config:
                return None
                
            prompts_config = niche_config.get('prompts', {})
            generator_prompts = prompts_config.get(generator_type, {})
            
            if not generator_prompts:
                logger.warning(f"No {generator_type} prompts found for niche '{niche_name}'")
                return None
                
            logger.info(f"Retrieved {generator_type} prompts for niche '{niche_name}': {generator_prompts}")
            return generator_prompts
            
        except Exception as e:
            logger.error(f"Error getting prompts for generator {generator_type} in niche {niche_name}: {e}")
            return None
    
    def get_media_config(self, niche_name: str) -> Optional[Dict[str, Any]]:
        """
        Get media configuration for a niche.
        
        Args:
            niche_name: The name of the niche
            
        Returns:
            Dictionary containing media configuration, or None if not found
        """
        try:
            niche_config = self.get_niche(niche_name)
            if not niche_config:
                return None
                
            media_config = niche_config.get('media', {})
            logger.info(f"Retrieved media config for niche '{niche_name}': {media_config}")
            return media_config
            
        except Exception as e:
            logger.error(f"Error getting media config for niche {niche_name}: {e}")
            return None
    
    def get_style_config(self, niche_name: str) -> Optional[Dict[str, Any]]:
        """
        Get style configuration for a niche.
        
        Args:
            niche_name: The name of the niche
            
        Returns:
            Dictionary containing style configuration, or None if not found
        """
        try:
            niche_config = self.get_niche(niche_name)
            if not niche_config:
                return None
                
            style_config = niche_config.get('style_config', {})
            logger.info(f"Retrieved style config for niche '{niche_name}': {style_config}")
            return style_config
            
        except Exception as e:
            logger.error(f"Error getting style config for niche {niche_name}: {e}")
            return None
