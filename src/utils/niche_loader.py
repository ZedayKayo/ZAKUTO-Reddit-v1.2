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
    
    def get_prompts_for_generator(self, niche_name: str, generator_type: str, content_type: str = None) -> Optional[Dict[str, str]]:
        """
        Get prompt configuration for a specific generator type within a niche.
        
        Args:
            niche_name: The name of the niche
            generator_type: The type of generator (e.g., 'content', 'image', 'thumbnail', 'metadata')
            content_type: The type of content ('video' or 'short') for content prompts
            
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
            
            # Handle content prompts differently
            if generator_type == 'content' and content_type:
                if content_type not in ['video', 'short']:
                    logger.error(f"Invalid content type '{content_type}'. Must be 'video' or 'short'")
                    return None
                    
                content_prompts = generator_prompts.get(content_type, {})
                if not content_prompts:
                    logger.warning(f"No {content_type} prompts found for niche '{niche_name}'")
                    return None
                    
                logger.info(f"Retrieved {content_type} prompts for niche '{niche_name}': {content_prompts}")
                return content_prompts
                
            logger.info(f"Retrieved {generator_type} prompts for niche '{niche_name}': {generator_prompts}")
            return generator_prompts
            
        except Exception as e:
            logger.error(f"Error getting prompts for generator {generator_type} in niche {niche_name}: {e}")
            return None
            
    def get_random_prompt_name(self, niche_name: str, generator_type: str, content_type: str = None) -> Optional[str]:
        """
        Get a random prompt name from a niche's alternates list for a specific generator type.
        If alternates list is empty, returns the default prompt.
        
        Args:
            niche_name: The name of the niche
            generator_type: The type of generator (e.g., 'content', 'image', 'thumbnail', 'metadata')
            content_type: The type of content ('video' or 'short') for content prompts
            
        Returns:
            A randomly selected prompt name, or None if not found
        """
        import random
        
        try:
            generator_prompts = self.get_prompts_for_generator(niche_name, generator_type, content_type)
            if not generator_prompts:
                # For short content, try using the direct prompt name
                if content_type == 'short':
                    prompt_name = f"{niche_name}_short_prompt"
                    logger.info(f"Using direct short prompt name: {prompt_name}")
                    return prompt_name
                return None
                
            # Get alternates list and default prompt
            alternates = generator_prompts.get('alternates', [])
            default_prompt = generator_prompts.get('default')
            
            # If alternates list is empty or only contains the default, just return the default
            if not alternates or (len(alternates) == 1 and alternates[0] == default_prompt):
                prompt_type = f"{content_type} " if content_type else ""
                logger.info(f"No alternates found for {prompt_type}{generator_type} in niche '{niche_name}', using default: {default_prompt}")
                return default_prompt
                
            # Select a random prompt from alternates
            selected_prompt = random.choice(alternates)
            prompt_type = f"{content_type} " if content_type else ""
            logger.info(f"Randomly selected {prompt_type}{generator_type} prompt for niche '{niche_name}': {selected_prompt}")
            return selected_prompt
            
        except Exception as e:
            prompt_type = f"{content_type} " if content_type else ""
            logger.error(f"Error getting random prompt for {prompt_type}{generator_type} in niche {niche_name}: {e}")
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
