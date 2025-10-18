#!/usr/bin/env python3
import os
import json
import argparse
import logging
from typing import List, Dict
from pathlib import Path
import sys
import time

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

# Import CONFIG_DIR along with other paths
from utils.paths import STORY_OUTPUT_DIR, IMAGE_PROMPTS_OUTPUT_DIR, CONFIG_DIR
from utils.gemini_service import gemini
from utils.logger_config import setup_logger  # Changed from utils.logger
from utils.content_loader import get_full_content_text, load_generated_content

logger = setup_logger(__name__)  # Changed from get_logger

def read_content_file(niche_name: str) -> str:
    """Read the generated content file."""
    return get_full_content_text(STORY_OUTPUT_DIR)

def read_structured_content(niche_name: str) -> dict:
    """Read the structured content file (intro, content, outro)."""
    return load_generated_content(STORY_OUTPUT_DIR)

def split_into_sentences(content: str) -> List[str]:
    """Split content into sentences by periods."""
    import re
    # Split by periods, but keep the period with the sentence
    sentences = re.split(r'(?<=\.)\s+', content)
    # Filter out empty sentences and clean them up
    return [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]

def get_theme_prompt(niche_name: str) -> str:
    """Get the image theme prompt from config."""
    # Read niche config
    niche_config_path = os.path.join(CONFIG_DIR, "niches", f"{niche_name}.json")
    with open(niche_config_path, 'r') as f:
        niche_config = json.load(f)
    
    # Get available prompts from config
    prompts = niche_config["prompts"]["image"]["prompts"]
    
    # Randomly select one prompt
    import random
    prompt_name = random.choice(prompts)
    logger.info(f"Selected image prompt: {prompt_name}")
    
    # Read prompt file
    prompt_path = os.path.join(CONFIG_DIR, "prompts", "image", f"{prompt_name}.txt")
    with open(prompt_path, 'r') as f:
        theme_prompt = f.read().strip()
    
    return theme_prompt

def generate_image_prompts(sentences: List[str], niche_name: str) -> List[Dict[str, str]]:
    """Generate image prompts using Gemini in smaller batches."""
    logger.info(f"Generating prompts for {len(sentences)} sentences in batches")
    
    # Get theme prompt from config
    theme_prompt = get_theme_prompt(niche_name)
    
    # Process in batches of 5 sentences to avoid timeouts
    batch_size = 5
    all_prompts = []
    
    for i in range(0, len(sentences), batch_size):
        batch = sentences[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (len(sentences) + batch_size - 1) // batch_size
        
        logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch)} sentences)")
        
        try:
            batch_result = gemini.generate_image_prompts(batch, theme_prompt=theme_prompt)
            # Extract the prompts array from the result
            batch_prompts = batch_result.get("image_prompts", [])
            all_prompts.extend(batch_prompts)
            logger.info(f"Successfully generated prompts for batch {batch_num}")
        except Exception as e:
            logger.error(f"Failed to generate prompts for batch {batch_num}: {str(e)}")
            raise
    
    logger.info(f"Successfully generated all {len(all_prompts)} prompts")
    return all_prompts

def clear_previous_files():
    """Clear any existing files in the output directory."""
    if os.path.exists(IMAGE_PROMPTS_OUTPUT_DIR):
        logger.info(f"Clearing existing files from {IMAGE_PROMPTS_OUTPUT_DIR}")
        for file in os.listdir(IMAGE_PROMPTS_OUTPUT_DIR):
            if file.endswith('.json'):
                os.remove(os.path.join(IMAGE_PROMPTS_OUTPUT_DIR, file))

def save_prompts(prompts: List[Dict[str, str]], niche_name: str) -> str:
    """Save generated prompts to JSON file."""
    os.makedirs(IMAGE_PROMPTS_OUTPUT_DIR, exist_ok=True)
    
    # Clear existing files before saving
    clear_previous_files()
    
    output_file = os.path.join(IMAGE_PROMPTS_OUTPUT_DIR, "generated_prompts_for_images.json")
    
    # Save as object with image_prompts key
    data = {"image_prompts": prompts}
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    
    logger.info(f"Saved {len(prompts)} prompts to {output_file}")
    return output_file

def main(niche_name: str = None):
    parser = argparse.ArgumentParser(description='Generate image prompts from content')
    parser.add_argument('--auto', type=str, help='Niche name for automatic mode')
    args = parser.parse_args()

    if niche_name is None:
        niche_name = args.auto
    
    if niche_name is None:
        parser.error("Niche name is required. Use --auto <niche_name>")
    
    # Get structured content to process all parts
    try:
        structured_content = read_structured_content(niche_name)
        
        # Combine all parts for sentence processing
        all_parts = []
        if structured_content['intro']:
            all_parts.append(structured_content['intro'])
        if structured_content['content']:
            all_parts.append(structured_content['content'])
        if structured_content['outro']:
            all_parts.append(structured_content['outro'])
        
        full_content = '\n'.join(all_parts)
        sentences = split_into_sentences(full_content)
        
        logger.info(f"Processing {len(sentences)} sentences (including intro, content, and outro)")
        
    except Exception as e:
        logger.warning(f"Could not load structured content: {e}")
        logger.info("Falling back to text-based content")
        content = read_content_file(niche_name)
        sentences = split_into_sentences(content)
    
    prompts = generate_image_prompts(sentences, niche_name)
    save_prompts(prompts, niche_name)

if __name__ == '__main__':
    main()