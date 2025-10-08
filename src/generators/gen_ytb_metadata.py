import os
import sys
import json
import argparse
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.paths import METADATA_OUTPUT_DIR, STORY_OUTPUT_DIR, OUTPUT_DIR
from utils.gemini_service import gemini
from utils.prompt_loader import PromptLoader
from utils.niche_loader import NicheLoader
from utils.logger_config import setup_logger
from utils.content_loader import get_full_content_text

# Set up logger
logger = setup_logger(__name__)
logger.setLevel('DEBUG')  # Set debug level to see what files we're checking

# Thumbnail output directory
THUMBNAIL_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "generatedThumbnail")

def get_thumbnail_path() -> str:
    """
    Get the path to the generated thumbnail if it exists.
    Returns the standardized thumbnail path or None if not found.
    """
    thumbnail_path = os.path.join(THUMBNAIL_OUTPUT_DIR, "generated_thumbnail.png")
    if os.path.exists(thumbnail_path):
        return thumbnail_path
    return None



def get_generated_content(niche_name=None):
    """
    Get the latest generated content from the content output directory.
    Content is always saved as 'generated_content.json' regardless of niche.
    """
    try:
        # First try the standard generated_content.json file
        json_content_file = os.path.join(STORY_OUTPUT_DIR, "generated_content.json")
        logger.debug(f"Checking for JSON content file: {json_content_file}")
        
        if os.path.exists(json_content_file):
            logger.debug(f"Found JSON content file: {json_content_file}")
            with open(json_content_file, 'r', encoding='utf-8') as f:
                try:
                    content_data = json.load(f)
                    # Extract the text content from JSON
                    if isinstance(content_data, dict):
                        # Look for common content fields
                        content_text = (content_data.get('content') or 
                                      content_data.get('story') or 
                                      content_data.get('text') or
                                      content_data.get('generated_content') or
                                      str(content_data))
                        
                        if content_text and content_text.strip():
                            logger.debug("Successfully extracted content from JSON file")
                            return content_text.strip()
                    elif isinstance(content_data, str):
                        if content_data.strip():
                            logger.debug("Found string content in JSON file")
                            return content_data.strip()
                except json.JSONDecodeError:
                    logger.debug("JSON file is malformed, trying as plain text")
                    # If JSON parsing fails, try reading as plain text
                    f.seek(0)
                    content = f.read().strip()
                    if content:
                        return content
        
        # Fallback: try the content loader for other formats
        content = get_full_content_text(STORY_OUTPUT_DIR)
        if content and content.strip():
            logger.debug("Found content using content loader")
            return content
            
        # Final fallback: check for any .txt or .json files with content-like names
        if os.path.exists(STORY_OUTPUT_DIR):
            possible_files = [
                "generated_content.txt",
                "content.txt", 
                "content.json",
                "story.txt",
                "story.json"
            ]
            
            for filename in possible_files:
                content_file = os.path.join(STORY_OUTPUT_DIR, filename)
                logger.debug(f"Checking fallback file: {content_file}")
                if os.path.exists(content_file):
                    logger.debug(f"Found fallback content file: {content_file}")
                    with open(content_file, 'r', encoding='utf-8') as f:
                        if filename.endswith('.json'):
                            try:
                                content_data = json.load(f)
                                content = (content_data.get('content') if isinstance(content_data, dict) 
                                         else str(content_data))
                            except json.JSONDecodeError:
                                content = f.read()
                        else:
                            content = f.read()
                        
                        if content and content.strip():
                            logger.debug(f"Successfully loaded content from: {filename}")
                            return content.strip()
        
        # If we got here, no valid file was found
        available_files = os.listdir(STORY_OUTPUT_DIR) if os.path.exists(STORY_OUTPUT_DIR) else []
        logger.error(f"No content file found. Available files in {STORY_OUTPUT_DIR}: {available_files}")
        
    except Exception as e:
        logger.error(f"Error reading generated content: {e}")
    return None

def generate_optimized_youtube_metadata(story_text: str, niche_name: str = "true_crime") -> dict:
    """
    Generate SEO-optimized YouTube metadata using Gemini AI.
    
    Args:
        story_text (str): The generated content to base metadata on
        niche_name (str): The niche category for context
        
    Returns:
        dict: Optimized YouTube metadata with title, description, and tags
    """
    
    # Enhanced prompt for YouTube optimization
    optimization_prompt = f"""
    Based on this story content, generate highly optimized YouTube metadata for maximum discoverability and engagement.
    
    STORY CONTENT:
    {story_text[:2000]}...
    
    NICHE: {niche_name.replace('_', ' ').title()}
    
    Generate YouTube metadata that will RANK HIGH and GET CLICKS:
    
    TITLE REQUIREMENTS:
    - 60 characters or less (YouTube truncates longer titles)
    - Include power words
    - Create emotional hooks and curiosity gaps
    - Include relevant keywords naturally
    - Make it click-worthy but not clickbait
    
    DESCRIPTION REQUIREMENTS:
    - First 125 characters are crucial (mobile preview)
    - Include main keywords in first sentence
    - Add relevant hashtags (#TrueStory #Mystery #Shocking)
    - Include a call-to-action ("Subscribe for more shocking stories!")
    - Add timestamps if story has clear segments
    - Use emotional language that matches the niche
    - Include related keywords throughout naturally
    
    TAGS REQUIREMENTS:
    - Mix of broad and specific tags
    - Include main topic keywords
    - Add emotional descriptors
    - Include niche-specific terms
    - Add trending/popular related terms
    - Use both single words and phrases
    - Maximum 15-20 tags for best performance
    
    Return ONLY a valid JSON object with this exact structure:
    {{
        "title": "Compelling 60-char title with power words",
        "description": "SEO-optimized description with keywords, hashtags, and CTA",
        "tags": ["keyword1", "keyword2", "emotional word", "niche term", "trending topic"]
    }}
    
    Make it irresistible to click while staying truthful to the content!
    """
    
    try:
        logger.info("Generating optimized YouTube metadata with Gemini...")
        
        # Use Gemini to generate structured response
        response = gemini.generate_structured_content(
            optimization_prompt,
            system_prompt="You are a YouTube SEO expert. Generate metadata that maximizes views, engagement, and search rankings while maintaining authenticity."
        )
        
        if response and isinstance(response, dict):
            # Validate required fields
            if all(key in response for key in ['title', 'description', 'tags']):
                
                # Ensure title is under 60 characters
                if len(response['title']) > 60:
                    # Truncate but keep it meaningful
                    response['title'] = response['title'][:57] + "..."
                
                # Ensure tags is a list
                if isinstance(response['tags'], str):
                    response['tags'] = [tag.strip() for tag in response['tags'].split(',')]
                
                # Clean up tags
                response['tags'] = [tag.strip().lower() for tag in response['tags'] if tag.strip()][:20]
                
                # Add performance metrics and thumbnail path
                thumbnail_path = get_thumbnail_path()
                response['metadata'] = {
                    "generated_at": "auto",
                    "niche": niche_name,
                    "optimization_level": "high",
                    "title_length": len(response['title']),
                    "description_length": len(response['description']),
                    "tag_count": len(response['tags']),
                    "thumbnail_path": thumbnail_path
                }
                
                logger.info(f"Generated optimized metadata - Title: {len(response['title'])} chars, Tags: {len(response['tags'])}")
                return response
            else:
                logger.error("Invalid response structure from Gemini")
        
        # Fallback if Gemini fails
        logger.warning("Gemini failed, generating fallback metadata")
        return generate_fallback_metadata(story_text, niche_name)
        
    except Exception as e:
        logger.error(f"Error generating optimized metadata: {e}")
        return generate_fallback_metadata(story_text, niche_name)

def generate_fallback_metadata(story_text: str, niche_name: str) -> dict:
    """Generate basic fallback metadata if Gemini fails."""
    
    # Extract key elements from story
    sentences = story_text.split('.')[:3]
    first_sentence = sentences[0].strip() if sentences else "Incredible True Story"
    
    # Simple title generation
    power_words = ["Shocking", "Unbelievable", "True", "Real", "Secret"]
    power_word = power_words[hash(story_text) % len(power_words)]
    
    title = f"{power_word} {niche_name.replace('_', ' ').title()} Story"[:60]
    
    description = f"""🔥 {first_sentence}

This incredible true story will leave you speechless! 

#TrueStory #{niche_name.replace('_', '')} #Shocking #Real #Story

👍 LIKE if this story shocked you!
🔔 SUBSCRIBE for more unbelievable true stories!
💬 COMMENT your thoughts below!

New videos every week featuring the most incredible real-life stories you've never heard!"""
    
    tags = [
        "true story", "real story", "shocking", "unbelievable", 
        niche_name.replace('_', ' '), "incredible", "real life",
        "story time", "true events", "mystery", "drama"
    ]
    
    return {
        "title": title,
        "description": description,
        "tags": tags,
        "metadata": {
            "generated_at": "fallback",
            "niche": niche_name,
            "optimization_level": "basic",
            "thumbnail_path": get_thumbnail_path()
        }
    }

def generate_metadata(prompt: str, output_path: str, niche_name=None) -> bool:
    """
    Generate YouTube metadata based on the provided content using AI optimization.
    
    Args:
        prompt (str): Not used anymore - kept for compatibility
        output_path (str): Path to save the metadata
        niche_name (str, optional): Name of the niche to get content for
        
    Returns:
        bool: True if metadata was generated successfully, False otherwise
    """
    try:
        # Get the generated content
        story_text = get_generated_content(niche_name)
        if not story_text:
            logger.error("No generated content found to use as context")
            return False
        
        logger.info(f"Generating optimized YouTube metadata for niche: {niche_name}")
        
        # Generate optimized metadata
        metadata = generate_optimized_youtube_metadata(story_text, niche_name or "true_crime")
        
        # Ensure the directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Remove existing file if it exists
        if os.path.exists(output_path):
            os.remove(output_path)
        
        # Save formatted JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved optimized YouTube metadata to: {output_path}")
        logger.info(f"Title: {metadata['title']}")
        logger.info(f"Tags: {len(metadata['tags'])} tags generated")
        
        return True
        
    except Exception as e:
        logger.error(f"Error generating metadata: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Generate YouTube metadata')
    parser.add_argument('--auto', type=str, help='Run in auto mode with specified niche')
    parser.add_argument('--niche', type=str, help='Name of the niche to use for metadata generation')
    parser.add_argument('--prompt', type=str, help='Direct metadata template input')
    parser.add_argument('--file', type=str, help='Path to file containing the metadata template')
    args = parser.parse_args()

    prompt_loader = PromptLoader()
    niche_loader = NicheLoader()
    
    # Create output directory if it doesn't exist
    os.makedirs(METADATA_OUTPUT_DIR, exist_ok=True)

    prompt = None

    if args.auto or args.niche:
        # Auto/niche mode - use niche configuration
        niche_name = args.auto or args.niche
        prompt_config = niche_loader.get_prompts_for_generator(niche_name, 'metadata')
        if not prompt_config:
            print(f"No metadata configuration found for niche '{niche_name}'")
            return

        # Use default prompt from niche
        default_prompt = prompt_config.get('default')
        if not default_prompt:
            print(f"No default metadata prompt specified for niche '{niche_name}'")
            return
            
        prompt = prompt_loader.get_prompt('metadata', default_prompt)
        if not prompt:
            print(f"Could not load prompt '{default_prompt}'")
            return
            
        print(f"Using niche '{niche_name}' with prompt '{default_prompt}'")

    elif args.prompt:
        # Direct prompt input
        prompt = args.prompt

    elif args.file:
        # Load prompt from file
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                prompt = f.read().strip()
                if not prompt:
                    print("Error: Prompt file is empty")
                    return
        except Exception as e:
            print(f"Error reading prompt file: {e}")
            return

    else:
        # Interactive mode
        print("\nAvailable modes:")
        print("1. niche  - Use niche configuration")
        print("2. prompt - Enter prompt manually")
        print("3. file   - Load prompt from file")
        
        while True:
            mode = input("\nSelect mode (1-3): ").strip()
            
            if mode == "1":
                # Show available niches
                niches = niche_loader.list_niches()
                if niches:
                    print("\nAvailable niches:", niches)
                    niche_name = input(f"Enter niche name (default: {niches[0]}): ").strip() or niches[0]
                    prompt_config = niche_loader.get_prompts_for_generator(niche_name, 'metadata')
                    if prompt_config:
                        default_prompt = prompt_config.get('default')
                        if default_prompt:
                            prompt = prompt_loader.get_prompt('metadata', default_prompt)
                            if prompt:
                                break
                    print(f"No valid metadata configuration found for niche '{niche_name}'")
                else:
                    print("No niche configurations found")
            
            elif mode == "2":
                # Manual prompt input
                print("\nEnter your metadata template (press Ctrl+Z on Windows or Ctrl+D on Unix then Enter when done):")
                user_input = []
                try:
                    while True:
                        line = input()
                        user_input.append(line)
                except EOFError:
                    prompt = "\n".join(user_input).strip()
                    if prompt:
                        break
                    print("No template entered")
            
            elif mode == "3":
                # File input
                filepath = input("\nEnter path to template file: ").strip()
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        prompt = f.read().strip()
                        if prompt:
                            break
                        print("Error: File is empty")
                except FileNotFoundError:
                    print(f"Error: File not found: {filepath}")
            else:
                print("Invalid choice. Please select 1, 2, or 3.")

    # If we have a prompt, generate the metadata
    if prompt and prompt.strip():
        # Use fixed filename for generated metadata with .json extension
        output_path = os.path.join(METADATA_OUTPUT_DIR, "generated_ytb_metadata.json")
        
        # Get niche name if in auto/niche mode
        niche_name = None
        if args.auto or args.niche:
            niche_name = args.auto or args.niche
        
        # Generate the metadata
        print(f"\nGenerating metadata to {output_path}...")
        if generate_metadata(prompt, output_path, niche_name):
            print("Metadata generation completed successfully.")
        else:
            print("Failed to generate metadata.")

if __name__ == "__main__":
    main()