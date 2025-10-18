#!/usr/bin/env python3
import os
import re
import json
import argparse
import logging
from pathlib import Path
import requests
from PIL import Image, ImageDraw
from io import BytesIO
import urllib.parse
import time
import sys
import random

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

# Available Pollinations AI models
POLLINATIONS_MODELS = ['flux']  # Using only flux model for reliability

# Import PIL errors for exception handling
from PIL.Image import UnidentifiedImageError

from utils.paths import IMAGE_OUTPUT_DIR, IMAGE_PROMPTS_OUTPUT_DIR
from utils.logger_config import setup_logger
from utils.niche_loader import NicheLoader

# Set up logger
logger = setup_logger(__name__)
from utils.video_config import VIDEO_CONFIG, DEFAULT_FORMAT

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_images(prompts: list, niche_name: str, story_id: str) -> list:
    """
    Generate images from a list of prompts.
    
    Args:
        prompts: List of image prompts
        niche_name: Name of the niche for style configuration
        story_id: ID of the story for organizing outputs
        
    Returns:
        List of paths to generated images
    """
    # Create output directory for this story
    output_dir = os.path.join(IMAGE_OUTPUT_DIR, story_id)
    os.makedirs(output_dir, exist_ok=True)
    
    generated_images = []
    for i, prompt in enumerate(prompts):
        try:
            # Generate unique filename for this image
            image_filename = f"img_scene_{i:04d}.png"
            image_path = os.path.join(output_dir, image_filename)
            
            # Skip if image already exists
            if os.path.exists(image_path):
                generated_images.append(image_path)
                continue
                
            # Select random model from available models
            model = random.choice(POLLINATIONS_MODELS)
            
            # Get video format configuration
            niche_config = NicheLoader().get_niche(niche_name)
            video_format = niche_config.get('video_formats', ['video'])[0]  # Use first format if multiple
            dimensions = VIDEO_CONFIG[video_format]
            
            # Extract prompt text from the dictionary
            prompt_text = prompt.get('prompt', '') if isinstance(prompt, dict) else str(prompt)
            
            # Construct the API URL with the prompt
            encoded_prompt = urllib.parse.quote(prompt_text)
            api_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?model={model}&width={dimensions['width']}&height={dimensions['height']}"
            
            # Download the generated image with retries
            max_retries = 3
            retry_delay = 2
            success = False
            
            for retry in range(max_retries):
                try:
                    response = requests.get(api_url, timeout=30)
                    if response.status_code == 200:
                        # Save the image
                        img = Image.open(BytesIO(response.content))
                        img.save(image_path)
                        generated_images.append(image_path)
                        logger.info(f"Generated image {i+1}/{len(prompts)}: {image_filename}")
                        success = True
                        break
                    elif response.status_code in [502, 503, 504]:  # Common temporary errors
                        logger.warning(f"Attempt {retry + 1}/{max_retries}: Server error {response.status_code}, retrying in {retry_delay}s...")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                    else:
                        logger.error(f"Failed to generate image {i+1}: HTTP {response.status_code}")
                        break
                except (requests.exceptions.RequestException, UnidentifiedImageError) as e:
                    logger.warning(f"Attempt {retry + 1}/{max_retries}: Error: {str(e)}, retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                    retry_delay *= 2
            
            if not success:
                logger.error(f"Failed to generate image {i+1} after {max_retries} attempts")
            
            # Add a delay between images to avoid rate limiting
            time.sleep(2)
                
        except Exception as e:
            logger.error(f"Error generating image {i+1}: {e}")
            continue
    
    return generated_images

def get_next_scene_number(output_dir):
    """Get the next scene number by checking existing files."""
    pattern = re.compile(r'img_scene_(\d{4})\.png')
    max_number = 0
    
    # Check all existing scene files
    if os.path.exists(output_dir):
        for filename in os.listdir(output_dir):
            match = pattern.match(filename)
            if match:
                number = int(match.group(1))
                max_number = max(max_number, number)
    
    return max_number + 1

def get_scene_filename(number):
    """Generate a scene filename with padded number."""
    return f"img_scene_{number:04d}.png"

def load_image_prompts(niche_name=None):
    """Load generated image prompts from JSON file."""
    prompts_file = os.path.join(IMAGE_PROMPTS_OUTPUT_DIR, "generated_prompts_for_images.json")
            
    if not os.path.exists(prompts_file):
        raise FileNotFoundError(f"Image prompts file not found: {prompts_file}. Run gen_image_prompts.py first.")
        
    with open(prompts_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def clean_prompt(prompt):
    """Clean and normalize the prompt to improve single-frame generation success.

    Heuristics applied:
    - Use only the first clause before the first comma to avoid overly long prompts
    - Collapse multi-shot language (e.g., "sequence of three close-ups") into a single-frame description
    - Normalize some plurals/special terms to singular framing where appropriate
    - Strip quotes and excessive punctuation
    - Truncate to a safe length
    """
    try:
        original = (prompt or "").strip()
        if not original:
            return "Intimate close-up. Cinematic lighting, dramatic, professional quality."

        # Prefer a fuller phrase: take before first period or comma, whichever yields a clearer clause
        clause_comma = original.split(',')[0].strip()
        clause_period = original.split('.')[0].strip()
        # Choose the longer non-empty candidate as it's likely more descriptive
        candidate = clause_comma if len(clause_comma) >= len(clause_period) else clause_period
        if len(candidate) < 12:
            # Fall back to first 8 words from original
            words = original.split()
            candidate = ' '.join(words[:8]).strip()

        # Normalize vague references and ensure a subject is present
        candidate = re.sub(r"\bprotagonist\b", "person", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bcharacter\b", "person", candidate, flags=re.IGNORECASE)

        # If the phrase is truncated like 'A tight' or 'An extreme', expand to a sensible shot
        if re.match(r"^(a|an)\s+(tight|extreme|intimate|medium|wide)\b$", candidate.strip(), re.IGNORECASE):
            word = re.findall(r"(tight|extreme|intimate|medium|wide)", candidate, flags=re.IGNORECASE)[0].lower()
            mapping = {
                'tight': 'tight close-up of a face',
                'extreme': 'extreme close-up of an eye',
                'intimate': 'intimate close-up of a face',
                'medium': 'medium shot of a person',
                'wide': 'wide shot of a room'
            }
            candidate = f"A {mapping.get(word, 'cinematic single frame')}"

        # If no common shot keyword present, prepend a cinematic portrait hint
        lowered_full = candidate.lower()
        if not re.search(r"\b(close\-?up|medium\s+shot|wide\s+shot|over\-the\-shoulder|ots)\b", lowered_full):
            candidate = f"Cinematic portrait of a person, {candidate}"

        main_prompt = candidate.strip()

        # Multi-shot language -> reduce to single frame
        lowered = main_prompt.lower()
        if re.search(r"\b(sequence|series|montage|three|multiple|triptych|set of)\b", lowered, re.IGNORECASE):
            # Prefer a single close-up when multi-shot language is detected
            # Keep hint words like close-up/medium shot if present
            if re.search(r"close[- ]?ups?", lowered):
                main_prompt = "An intimate close-up"
            elif re.search(r"medium\s+shot", lowered):
                main_prompt = "A medium shot"
            elif re.search(r"wide\s+shot", lowered):
                main_prompt = "A wide shot"
            else:
                main_prompt = "A cinematic single frame"

        # Normalize some plural forms to singular framing
        main_prompt = re.sub(r"\bclose-ups\b", "close-up", main_prompt, flags=re.IGNORECASE)
        main_prompt = re.sub(r"\bhands\b", "a hand", main_prompt, flags=re.IGNORECASE)

        # Strip quotes and stray punctuation
        main_prompt = main_prompt.replace('"', '').replace("\u201c", '').replace("\u201d", '')
        main_prompt = main_prompt.replace("\u2019", "'")  # curly apostrophe to straight
        main_prompt = re.sub(r"\s+", " ", main_prompt).strip()

        # Hard limit to keep the request short for better reliability
        if len(main_prompt) > 200:
            main_prompt = main_prompt[:200].rstrip()

        # Add a consistent, compact style suffix
        return f"{main_prompt}. Cinematic lighting, dramatic, professional quality."
    except Exception:
        # Fallback to a safe, generic prompt
        return "Intimate close-up. Cinematic lighting, dramatic, professional quality."

def _nearest_multiple(value: int, base: int) -> int:
    return ((value + base - 1) // base) * base

def generate_pollinations_image(prompt, output_path, width, height, model='flux', retries=3, delay=10):
    """
    Generates an image using Pollinations AI and saves it.
    """
    # Clean and optimize the prompt
    cleaned_prompt = clean_prompt(prompt)
    logger.info(f"Generating image for prompt: '{cleaned_prompt}' ...")
    
    # URL-encode the prompt
    encoded_prompt = urllib.parse.quote(cleaned_prompt)
    
    # Some providers are finicky about dimensions; request nearest multiples of 64 and then resize to target
    request_width = _nearest_multiple(width, 64)
    request_height = _nearest_multiple(height, 64)
    # Construct the Pollinations URL with the specified model
    url = f"https://pollinations.ai/p/{encoded_prompt}?model={model}&width={request_width}&height={request_height}&nologo=true"
    
    # Try to generate the image with retries
    for attempt in range(retries):
        try:
            # Get the image
            response = requests.get(url)
            if response.status_code == 200:
                # Save the image
                image = Image.open(BytesIO(response.content))
                # Resize to exact target after download to match our layout precisely
                if image.size != (width, height):
                    image = image.resize((width, height), Image.LANCZOS)
                image.save(output_path)
                logger.info(f"Successfully generated and saved image: {output_path}")
                return True
            else:
                snippet = ''
                try:
                    snippet = response.text[:200]
                except Exception:
                    snippet = ''
                logger.warning(
                    f"Failed to generate image (attempt {attempt + 1}/{retries}) - "
                    f"status={response.status_code} url={url} body_preview='{snippet}'"
                )
                time.sleep(delay)
        except Exception as e:
            logger.error(f"Error generating image: {str(e)}")
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                raise
    
    return False

def clear_previous_images():
    """Clear existing images from output directory."""
    if os.path.exists(IMAGE_OUTPUT_DIR):
        logger.info("Clearing existing images...")
        for file in os.listdir(IMAGE_OUTPUT_DIR):
            if file.endswith(('.png', '.jpg', '.jpeg')):
                os.remove(os.path.join(IMAGE_OUTPUT_DIR, file))

def main():
    parser = argparse.ArgumentParser(description="Generate images for each scene")
    parser.add_argument("--auto", help="Run in automatic mode with specified niche", type=str)
    parser.add_argument("--format", type=str, choices=['video', 'short', 'splitShort'], default=DEFAULT_FORMAT,
                      help=f"Image format: 'video' for landscape or 'short' for vertical (default: {DEFAULT_FORMAT})")
    parser.add_argument("--width", type=int, help="Override default width")
    parser.add_argument("--height", type=int, help="Override default height")
    args = parser.parse_args()
    
    try:
        # Load image prompts
        prompts_data = load_image_prompts(args.auto)
        
        if not prompts_data.get("image_prompts"):
            raise ValueError("No image prompts found in the prompts file")
            
        # Create output directory
        os.makedirs(IMAGE_OUTPUT_DIR, exist_ok=True)
        
        # Clear existing images
        clear_previous_images()
        
        # Get format configuration
        format_choice = args.format if args.format in VIDEO_CONFIG else DEFAULT_FORMAT
        config = VIDEO_CONFIG[format_choice]
        
        # Use explicitly provided dimensions if given, otherwise use format config
        width = args.width if args.width is not None else config["width"]
        height = args.height if args.height is not None else config["height"]
        
        logger.info(f"Using {format_choice} format ({width}x{height})")
        
        # Generate an image for each prompt
        scene_num = get_next_scene_number(IMAGE_OUTPUT_DIR)
        for prompt_data in prompts_data["image_prompts"]:
            output_path = os.path.join(IMAGE_OUTPUT_DIR, get_scene_filename(scene_num))
            
            # Randomly select models and try them until success or all models fail
            success = False
            available_models = POLLINATIONS_MODELS.copy()
            while available_models and not success:
                # Randomly select a model
                model = random.choice(available_models)
                available_models.remove(model)  # Remove it from the list so we don't try it again
                
                logger.info(f"Attempting image generation with randomly selected model: {model}")
                if generate_pollinations_image(prompt_data["prompt"], output_path, width, height, model=model):
                    scene_num += 1
                    success = True
                    time.sleep(2)  # Add a small delay between generations
                time.sleep(1)  # Small delay between model attempts
            
            if not success:
                # Try a very simple fallback prompt to keep pipeline moving
                fallback_prompt = "Cinematic portrait of a person. Cinematic lighting, dramatic, professional quality."
                logger.warning(f"All models failed for scene {scene_num}. Trying fallback prompt...")
                try:
                    if generate_pollinations_image(fallback_prompt, output_path, width, height, model=POLLINATIONS_MODELS[0]):
                        scene_num += 1
                        success = True
                    else:
                        raise RuntimeError("Fallback prompt also failed")
                except Exception:
                    # As a last resort, generate a placeholder image to avoid aborting the run
                    logger.warning(f"Using placeholder image for scene {scene_num}")
                    placeholder = Image.new('RGB', (width, height), color=(30, 30, 30))
                    try:
                        draw = ImageDraw.Draw(placeholder)
                        text = f"Scene {scene_num}"
                        draw.text((20, 20), text, fill=(220, 220, 220))
                    except Exception:
                        pass
                    placeholder.save(output_path)
                    scene_num += 1
        
        logger.info("All images generated successfully")
        
    except Exception as e:
        logger.error(f"Error generating images: {str(e)}")
        raise

if __name__ == "__main__":
    main()