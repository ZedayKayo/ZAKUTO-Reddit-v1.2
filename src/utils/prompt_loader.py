import os
import json
from pathlib import Path
from typing import Dict, List, Optional
from .logger_config import setup_logger

logger = setup_logger(__name__)

class PromptLoader:
    """Loads and manages prompt files from the config/prompts directory."""
    
    def __init__(self):
        """Initialize the prompt loader with the config directory path."""
        self.project_root = Path(__file__).resolve().parent.parent.parent
        self.prompts_dir = self.project_root / "config" / "prompts"
        
    def get_prompt(self, category: str, prompt_name: str, niche_name: str = None, content_type: str = None) -> Optional[str]:
        """
        Load a specific prompt file.
        
        Args:
            category: The prompt category (e.g., 'content', 'image', 'thumbnail', 'metadata')
            prompt_name: The name of the prompt file (without extension)
            niche_name: The name of the niche (optional)
            content_type: The type of content (e.g., 'short', 'video', optional)
            
        Returns:
            The prompt content as a string, or None if not found
        """
        try:
            if niche_name and content_type:
                prompt_path = self.prompts_dir / category / niche_name / content_type / f"{prompt_name}.txt"
            else:
                prompt_path = self.prompts_dir / category / f"{prompt_name}.txt"
            
            if not prompt_path.exists():
                logger.warning(f"Prompt file not found: {prompt_path}")
                return None
                
            with open(prompt_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                logger.info(f"Loaded prompt from: {prompt_path}")
                return content
                
        except Exception as e:
            logger.error(f"Error loading prompt {prompt_name}: {e}")
            return None
    
    def list_prompts(self, category: str) -> List[str]:
        """
        List all available prompts in a category.
        
        Args:
            category: The prompt category to list
            
        Returns:
            List of prompt names (without .txt extension)
        """
        try:
            category_dir = self.prompts_dir / category
            if not category_dir.exists():
                logger.warning(f"Prompt category directory not found: {category_dir}")
                return []
                
            prompts = []
            for file_path in category_dir.glob("*.txt"):
                prompts.append(file_path.stem)
                
            logger.info(f"Found {len(prompts)} prompts in category '{category}': {prompts}")
            return sorted(prompts)
            
        except Exception as e:
            logger.error(f"Error listing prompts for category '{category}': {e}")
            return []
    
    def get_all_prompts(self, category: str) -> Dict[str, str]:
        """
        Get all prompts in a category as a dictionary.
        
        Args:
            category: The prompt category
            
        Returns:
            Dictionary mapping prompt names to their content
        """
        prompts = {}
        prompt_names = self.list_prompts(category)
        
        for prompt_name in prompt_names:
            content = self.get_prompt(category, prompt_name)
            if content:
                prompts[prompt_name] = content
                
        return prompts
