"""
Utility for loading and managing thumbnail templates.
"""

import os
import random
from pathlib import Path
from typing import Optional, List

def get_random_thumbnail_template(niche_name: str) -> Optional[str]:
    """
    Get a random thumbnail template HTML file for the specified niche.
    
    Args:
        niche_name: Name of the niche
        
    Returns:
        Path to the selected thumbnail template, or None if no templates found
    """
    try:
        from utils.logger_config import setup_logger
        logger = setup_logger(__name__)
        # Get the thumbnails directory for this niche
        thumbnails_dir = Path(__file__).resolve().parent.parent.parent / 'config' / 'thumbnails' / niche_name

        logger.info(f"Looking for templates in: {thumbnails_dir}")
        
        if not thumbnails_dir.exists():
            logger.error(f"Thumbnails directory not found: {thumbnails_dir}")
            return None
            
        # Look for all HTML files in the niche directory
        pattern = "*.html"
        logger.info(f"Using pattern: {pattern}")

        # Get all HTML files that match the niche pattern
        thumbnail_files = list(thumbnails_dir.glob(pattern))
        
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