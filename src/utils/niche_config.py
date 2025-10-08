"""
Niche configuration loading utilities.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from .logger_config import setup_logger

logger = setup_logger(__name__)

def load_niche_config(niche_name: str) -> Optional[Dict[str, Any]]:
    """
    Load niche configuration from JSON file.
    
    Args:
        niche_name: Name of the niche (without .json extension)
        
    Returns:
        Dictionary containing niche configuration, or None if not found
    """
    try:
        niches_dir = Path(__file__).resolve().parent.parent.parent / "config" / "niches"
        niche_path = niches_dir / f"{niche_name}.json"
        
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

def get_niche_media_config(niche_name: str) -> Optional[Dict[str, Any]]:
    """
    Get media configuration for a specific niche.
    
    Args:
        niche_name: Name of the niche
        
    Returns:
        Dictionary containing media configuration, or None if not found
    """
    try:
        config = load_niche_config(niche_name)
        if not config:
            return None
        
        media_config = config.get('media', {})
        logger.info(f"Retrieved media config for niche '{niche_name}': {media_config}")
        return media_config
        
    except Exception as e:
        logger.error(f"Error getting media config for niche {niche_name}: {e}")
        return None

def get_niche_style_config(niche_name: str) -> Optional[Dict[str, Any]]:
    """
    Get style configuration for a specific niche.
    
    Args:
        niche_name: Name of the niche
        
    Returns:
        Dictionary containing style configuration, or None if not found
    """
    try:
        config = load_niche_config(niche_name)
        if not config:
            return None
        
        style_config = config.get('style_config', {})
        logger.info(f"Retrieved style config for niche '{niche_name}': {style_config}")
        return style_config
        
    except Exception as e:
        logger.error(f"Error getting style config for niche {niche_name}: {e}")
        return None

def get_niche_prompts_config(niche_name: str) -> Optional[Dict[str, Any]]:
    """
    Get prompts configuration for a specific niche.
    
    Args:
        niche_name: Name of the niche
        
    Returns:
        Dictionary containing prompts configuration, or None if not found
    """
    try:
        config = load_niche_config(niche_name)
        if not config:
            return None
        
        prompts_config = config.get('prompts', {})
        logger.info(f"Retrieved prompts config for niche '{niche_name}': {prompts_config}")
        return prompts_config
        
    except Exception as e:
        logger.error(f"Error getting prompts config for niche {niche_name}: {e}")
        return None

def list_available_niches() -> list:
    """
    List all available niche configurations.
    
    Returns:
        List of niche names (without .json extension)
    """
    try:
        niches_dir = Path(__file__).resolve().parent.parent.parent / "config" / "niches"
        
        if not niches_dir.exists():
            logger.warning(f"Niche directory not found: {niches_dir}")
            return []
        
        niches = []
        for file_path in niches_dir.glob("*.json"):
            niches.append(file_path.stem)
        
        logger.info(f"Found {len(niches)} niche configurations: {niches}")
        return sorted(niches)
        
    except Exception as e:
        logger.error(f"Error listing niches: {e}")
        return []
