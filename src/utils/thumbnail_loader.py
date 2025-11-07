"""
Utility for loading and managing thumbnail templates.
"""

import os
import random
from pathlib import Path
from typing import Optional, List

def get_random_thumbnail_template(niche_name: str, is_intro: bool = False) -> Optional[str]:
    """
    Get a random thumbnail template HTML file for the specified niche.
    
    Args:
        niche_name: Name of the niche
        is_intro: If True, look in the intro/ subdirectory for intro thumbnails
        
    Returns:
        Path to the selected thumbnail template, or None if no templates found
    """
    try:
        from utils.logger_config import setup_logger
        logger = setup_logger(__name__)
        # Get the thumbnails directory for this niche
        base_dir = Path(__file__).resolve().parent.parent.parent / 'config' / 'thumbnails' / niche_name
        
        # For intro thumbnails, look in the intro/ subdirectory
        if is_intro:
            thumbnails_dir = base_dir / 'intro'
            pattern = f"{niche_name}_INTRO_THUMBNAIL*.html"
        else:
            thumbnails_dir = base_dir
            pattern = "*.html"
            # Exclude intro thumbnails from regular thumbnail selection
            exclude_pattern = "*_INTRO_THUMBNAIL*.html"

        logger.info(f"Looking for {'intro' if is_intro else 'regular'} templates in: {thumbnails_dir}")
        
        if not thumbnails_dir.exists():
            logger.error(f"Thumbnails directory not found: {thumbnails_dir}")
            return None
            
        logger.info(f"Using pattern: {pattern}")

        # Get all HTML files that match the pattern
        thumbnail_files = list(thumbnails_dir.glob(pattern))
        
        # For regular thumbnails, exclude intro thumbnails
        if not is_intro:
            exclude_files = set(thumbnails_dir.glob(exclude_pattern))
            thumbnail_files = [f for f in thumbnail_files if f not in exclude_files]
        
        if not thumbnail_files:
            logger.warning(f"No templates found matching pattern: {pattern}")
            return None
            
        logger.info(f"Found templates: {[f.name for f in thumbnail_files]}")
            
        # Select a random thumbnail template
        selected_template = random.choice(thumbnail_files)
        logger.info(f"Selected template: {selected_template.name}")
        return str(selected_template)
        
    except Exception as e:
        print(f"Error getting random thumbnail template: {e}")
        return None