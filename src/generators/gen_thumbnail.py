import os
import sys
import json
import random
import argparse
import tempfile
import base64
from pathlib import Path
from typing import Optional, Dict, Any
from jinja2 import Template, Environment, FileSystemLoader

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.content_loader import load_generated_content
from utils.paths import (
    STORY_OUTPUT_DIR, 
    IMAGE_OUTPUT_DIR,
    OUTPUT_DIR,
    PROJECT_ROOT
)
from utils.niche_loader import NicheLoader
from utils.prompt_loader import PromptLoader
from utils.thumbnail_loader import get_random_thumbnail_template

# Set up logger
logger = setup_logger(__name__)

# Thumbnail output directory
THUMBNAIL_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "generatedThumbnail")

def ensure_directories():
    """Ensure all required directories exist."""
    os.makedirs(THUMBNAIL_OUTPUT_DIR, exist_ok=True)

def get_content_data(is_intro: bool = False) -> Dict[str, Any]:
    """
    Extract key information from generated content for thumbnail.
    
    Args:
        is_intro (bool): If True, don't truncate text for intro thumbnails
    """
    try:
        content_data = load_generated_content(STORY_OUTPUT_DIR)
        
        # Use intro from JSON format for thumbnail title
        title = ""
        if content_data['intro'] and content_data['intro'].strip():
            intro = content_data['intro'].strip()
            
            # For intro thumbnails, don't truncate the text
            if is_intro:
                title = intro
            else:
                # Check intro length and adjust if needed for regular thumbnails
                if len(intro) < 20:
                    logger.warning(f"Intro too short ({len(intro)} chars), extending from content")
                    # Try to extend with content
                    content_words = content_data['content'].split()
                    current_words = intro.split()
                    while len(' '.join(current_words)) < 20 and content_words:
                        current_words.append(content_words.pop(0))
                    title = ' '.join(current_words)
                elif len(intro) > 200:  # Only truncate if extremely long
                    logger.warning(f"Intro extremely long ({len(intro)} chars), truncating")
                    # Try to truncate at a sentence boundary first
                    sentences = intro.split('.')
                    title = ''
                    for sentence in sentences:
                        if len(title + sentence) <= 200:
                            title += sentence + '.'
                        else:
                            break
                    title = title.strip()
                    if not title.endswith(('?', '!', '.')):
                        title += '...'
                else:
                    title = intro
                
            content = content_data['content']
        else:
            # Fallback: Extract first sentence as title from content
            content = content_data['content']
            sentences = content.split('.')
            if sentences:
                first_sentence = sentences[0].strip()
                # Apply the same length restrictions to the first sentence
                if len(first_sentence) < 20:
                    # If first sentence is too short, try to add more content
                    words = ' '.join(sentences[:2]).split()
                    current = []
                    for word in words:
                        if len(' '.join(current + [word])) <= 68:
                            current.append(word)
                        else:
                            break
                    title = ' '.join(current)
                elif len(first_sentence) > 68:
                    words = first_sentence.split()
                    current = []
                    for word in words:
                        if len(' '.join(current + [word])) <= 68:
                            current.append(word)
                        else:
                            break
                    title = ' '.join(current) + '...'
                else:
                    title = first_sentence
            else:
                title = "Amazing Story"
        
        logger.info(f"Final title length: {len(title)} chars")
        logger.debug(f"Title: {title}")
        
        # No subtitle needed - just show the intro text
        subtitle = ""
        
        return {
            "title": title,
            "subtitle": subtitle,
            "content_preview": content[:200] + "..." if len(content) > 200 else content
        }
    
    except Exception as e:
        logger.error(f"Error reading content: {e}")
        return {"title": "Amazing Story", "subtitle": "You Won't Believe What Happens"}

def get_background_image() -> Optional[str]:
    """Get a background image for the thumbnail."""
    try:
        # Look for generated images
        image_files = list(Path(IMAGE_OUTPUT_DIR).glob("img_scene_*.png"))
        if image_files:
            # Use the first image as background
            img_path = image_files[0]
            # Convert to base64 for embedding in HTML
            with open(img_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode()
                return f"data:image/png;base64,{img_data}"
    except Exception as e:
        logger.warning(f"Could not load background image: {e}")
    
    return None

def get_profile_picture(niche_name: str) -> str:
    """Get profile picture for the niche from config/logo directory."""
    try:
        # Look for niche-specific logo in config/logo directory
        logo_dir = Path(PROJECT_ROOT) / 'config' / 'logo'
        logger.info(f"Looking for profile picture in: {logo_dir}")
        
        # Try different image formats and variations
        possible_files = [
            f"{niche_name}.png",
            f"{niche_name}.jpg", 
            f"{niche_name}.jpeg",
            "true_crime.png", 
            "honesty_first.png",
            "conspiracy_theory.png",  
            "sleepy_trip.avif"
        ]
        
        for filename in possible_files:
            logo_path = logo_dir / filename
            logger.info(f"Checking: {logo_path}")
            if logo_path.exists():
                logger.info(f"Found profile picture: {logo_path}")
                # Convert to base64 for embedding in HTML
                with open(logo_path, 'rb') as f:
                    img_data = base64.b64encode(f.read()).decode()
                    return f"data:image/png;base64,{img_data}"
        
        # List all available files for debugging
        if logo_dir.exists():
            available_files = list(logo_dir.glob("*"))
            logger.warning(f"Available files in logo dir: {[f.name for f in available_files]}")
        
        logger.warning(f"No profile picture found for niche: {niche_name}")
        
    except Exception as e:
        logger.warning(f"Could not load profile picture: {e}")
    
    # Return better default avatar
    return "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ccircle cx='50' cy='50' r='45' fill='%23ff1493'/%3E%3Ctext x='50' y='60' text-anchor='middle' font-family='Arial' font-size='40' fill='white'%3EH%3C/text%3E%3C/svg%3E"

def create_html_template(niche_name: str, is_intro: bool = False) -> str:
    """
    Load HTML template for thumbnail based on niche.
    
    Args:
        niche_name (str): Name of the niche to generate thumbnail for
        is_intro (bool): Whether this is for the intro section
    """
    
    # Get content data - don't truncate for intro thumbnails
    content_data = get_content_data(is_intro=is_intro)
    profile_pic = get_profile_picture(niche_name)
    
    # Get specific thumbnail template for this niche and type
    base_dir = Path(PROJECT_ROOT) / 'config' / 'thumbnails' / niche_name
    template_path = None
    
    if is_intro:
        # For intro thumbnails, look in the intro/ subdirectory
        thumbnails_dir = base_dir / 'intro'
        pattern = f"{niche_name}_INTRO_THUMBNAIL*.html"
    else:
        thumbnails_dir = base_dir
        pattern = "*.html"
        # Exclude intro thumbnails from regular thumbnail selection
        exclude_pattern = "*_INTRO_THUMBNAIL*.html"
    
    if thumbnails_dir.exists():
        logger.info(f"Looking for {'intro' if is_intro else 'regular'} templates in: {thumbnails_dir}")
        logger.info(f"Using pattern: {pattern}")
        
        templates = list(thumbnails_dir.glob(pattern))
        
        # For regular thumbnails, exclude intro thumbnails
        if not is_intro and templates:
            exclude_files = set(thumbnails_dir.glob(exclude_pattern))
            templates = [f for f in templates if f not in exclude_files]
        
        if templates:
            logger.info(f"Found templates: {[f.name for f in templates]}")
            template_path = str(random.choice(templates))
            logger.info(f"Selected template: {Path(template_path).name}")
        else:
            logger.warning(f"No {'intro' if is_intro else 'regular'} template found for {niche_name}")
    
    # If no template found, try fallback to default
    if not template_path:
        logger.warning(f"No templates found for niche {niche_name}, using default")
        # Try to get a random template from true_crime niche as fallback
        template_path = get_random_thumbnail_template('true_crime')
        if not template_path:
            logger.error("No default templates found either!")
            return create_fallback_template(content_data, profile_pic)
    
    try:
        # Load template file
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        def format_k(value):
            """Format number in K format (e.g., 15.2K)"""
            k = value / 1000.0
            return f"{k:.1f}".rstrip('0').rstrip('.')
        
        # Create Jinja environment with filters
        env = Environment()
        env.filters['format_k'] = format_k
        
        # Use Jinja2 for template rendering
        template = env.from_string(template_content)
        
        # Generate random numbers that look realistic
        likes = random.randint(15_000, 150_000)
        shares = random.randint(max(1000, likes//30), max(5000, likes//10))
        comments = random.randint(max(500, shares//2), max(2000, shares*2))
        
        # Render template with content data
        html_content = template.render(
            title=content_data['title'],
            profile_pic=profile_pic,
            likes=likes,
            shares=shares,
            comments=comments
        )
        
        logger.info(f"Successfully loaded template for niche: {niche_name}")
        return html_content
        
    except Exception as e:
        logger.error(f"Error loading template for niche {niche_name}: {e}")
        return create_fallback_template(content_data, profile_pic)

def create_fallback_template(content_data: Dict[str, Any], profile_pic: str) -> str:
    """Create a basic fallback template if niche templates fail."""
    
    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Fallback Thumbnail</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            width: 1280px;
            height: 720px;
            background: #f0f2f5;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0;
            padding: 40px;
        }}
        .content {{
            text-align: center;
            background: white;
            padding: 60px;
            border-radius: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            max-width: 90%;
        }}
        h1 {{
            font-size: 72px;
            color: #333;
            margin-bottom: 30px;
            line-height: 1.2;
        }}
        .profile {{
            margin-top: 40px;
        }}
        .profile img {{
            width: 100px;
            height: 100px;
            border-radius: 50%;
            border: 3px solid #1877f2;
        }}
    </style>
</head>
<body>
    <div class="content">
        <h1>{content_data['title']}</h1>
        <div class="profile">
            <img src="{profile_pic}" alt="Profile">
        </div>
    </div>
</body>
</html>"""
    
    return html_template

def html_to_image(html_content: str, output_path: str) -> bool:
    """Convert HTML content to image using playwright."""
    try:
        # Try to import playwright
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error("Playwright not installed. Install with: pip install playwright")
            logger.error("Then run: playwright install chromium")
            return False
        
        with sync_playwright() as p:
            # Launch browser with device scale factor for better quality
            browser = p.chromium.launch()
            
            # Create context with higher DPR for better quality
            context = browser.new_context(
                viewport={"width": 1280, "height": 720},
                device_scale_factor=2.0
            )
            page = context.new_page()
            
            # Set HTML content
            page.set_content(html_content)
            
            # Wait for all fonts and shadows to load
            page.wait_for_timeout(2000)
            
            # Take screenshot with padding to capture shadows
            # Get the element that has the paper effect
            page.evaluate("""() => {
                const post = document.querySelector('.facebook-post');
                if (post) {
                    // Add padding to container to ensure shadows are captured
                    post.style.margin = '40px';
                    document.body.style.padding = '40px';
                    // Set transparent background
                    document.body.style.background = 'transparent';
                }
            }""")
            
            # Take screenshot of the specific element with transparency
            element = page.locator('.facebook-post')
            element.screenshot(
                path=output_path,
                omit_background=True  # This ensures transparency
            )
            
            browser.close()
            logger.info(f"Thumbnail saved to: {output_path}")
            return True
            
    except Exception as e:
        logger.error(f"Error converting HTML to image: {e}")
        return False

def generate_thumbnail(niche_name: str, auto: bool = False, is_intro: bool = False) -> str:
    """
    Generate thumbnail for the given niche.
    
    Args:
        niche_name (str): Name of the niche to generate thumbnail for
        auto (bool): Whether to run in automatic mode
        is_intro (bool): Whether to generate an intro thumbnail (True) or regular thumbnail (False)
    """
    logger.info(f"Generating {'intro' if is_intro else 'regular'} thumbnail for niche: {niche_name}")
    
    ensure_directories()
    
    # Create HTML template
    html_content = create_html_template(niche_name, is_intro)
    
    # Generate appropriate filenames
    filename_suffix = "intro_thumbnail" if is_intro else "thumbnail"
    html_path = os.path.join(THUMBNAIL_OUTPUT_DIR, f"generated_{filename_suffix}.html")
    output_path = os.path.join(THUMBNAIL_OUTPUT_DIR, f"generated_{filename_suffix}.png")
    
    # Save HTML for debugging (optional)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    logger.info(f"HTML template saved to: {html_path}")
    
    # Convert to image
    
    success = html_to_image(html_content, output_path)
    
    # Update timing.json with the selected thumbnail path
    timing_path = os.path.join(OUTPUT_DIR, "metadata", "timing.json")
    if os.path.exists(timing_path):
        try:
            with open(timing_path, 'r') as f:
                timing_data = json.load(f)
            
            # Set the relative path to the thumbnail
            timing_data['thumbnailPath'] = "generatedThumbnail/generated_thumbnail.png"
            
            with open(timing_path, 'w') as f:
                json.dump(timing_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error updating timing.json: {e}")
    
    if success:
        logger.info("Thumbnail generation completed successfully")
        return output_path
    else:
        logger.error("Failed to generate thumbnail image")
        return html_path  # Return HTML path as fallback

def main():
    parser = argparse.ArgumentParser(description='Generate YouTube thumbnail')
    parser.add_argument('--niche', type=str, help='Name of the niche to use for thumbnail style')
    parser.add_argument('--auto', type=str, help='Run in auto mode with specified niche')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')
    args = parser.parse_args()

    # Set debug logging if requested
    if args.debug:
        import logging
        logger.setLevel(logging.DEBUG)
        # Also set the root logger to debug
        logging.getLogger().setLevel(logging.DEBUG)

    # Determine niche name
    niche_name = args.auto or args.niche
    
    if not niche_name:
        # Interactive mode
        niche_loader = NicheLoader()
        niches = niche_loader.list_niches()
        
        if niches:
            print("Available niches:", niches)
            niche_name = input(f"Enter niche name (default: {niches[0]}): ").strip() or niches[0]
        else:
            niche_name = input("Enter niche name: ").strip() or "true_crime"
    
    # Check if any HTML templates exist for the niche
    template_path = get_random_thumbnail_template(niche_name)
    if not template_path:
        niche_dir = os.path.join(PROJECT_ROOT, 'config', 'thumbnails', niche_name)
        print(f"❌ No thumbnail templates found in directory: {niche_dir}")
        print("\nAvailable template directories:")
        template_dir = os.path.join(PROJECT_ROOT, 'config', 'thumbnails')
        subdirs = [d for d in os.listdir(template_dir) if os.path.isdir(os.path.join(template_dir, d))]
        for subdir in subdirs:
            print(f"  - {subdir}/")
            templates = [f for f in os.listdir(os.path.join(template_dir, subdir)) if f.endswith('.html')]
            for template in templates:
                print(f"      {template}")
        return
    
    try:
        regular_path = generate_thumbnail(niche_name, bool(args.auto), is_intro=False)
        if regular_path and regular_path.endswith('.png'):
            print(f"✅ Regular thumbnail generated: {regular_path}")
        else:
            print(f"⚠️ Only regular HTML template generated: {regular_path}")
            raise Exception("Thumbnail failed to generate completely")
    except Exception as e:
        logger.error(f"Error generating thumbnail(s): {e}")
        raise

if __name__ == "__main__":
    main()