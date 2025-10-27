import os
import sys
import argparse
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import STORY_OUTPUT_DIR as OUTPUT_DIR
from utils.prompt_loader import PromptLoader
from utils.niche_loader import NicheLoader
from utils.gemini_service import gemini

# Set up logger
logger = setup_logger(__name__)

 
def save_story_to_file(story_content: str, filename: str = "generated_content.txt"):
    """Save the generated story content to a file."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(story_content)
    logger.info(f"Story saved to {filepath}")

def save_structured_content_to_file(content_data: dict, filename: str = "generated_content.json"):
    """Save the structured content (with intro and content) to a JSON file."""
    import json
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(content_data, f, indent=2, ensure_ascii=False)
    logger.info(f"Structured content saved to {filepath}")
    
    # Also save the full content as text for backward compatibility
    txt_filename = filename.replace('.json', '.txt')
    full_content = f"{content_data['intro']}\n{content_data['content']}"
    if 'outro' in content_data and content_data['outro']:
        full_content += f"\n{content_data['outro']}"
    save_story_to_file(full_content, txt_filename)
 

def generate_story(prompt: str) -> str:
    """
    Generates content using the centralized Gemini service.

    Args:
        prompt (str): The prompt to guide the content generation.

    Returns:
        str: The generated content.
    """
    try:
        content = gemini.generate_content(prompt, "")  # No niche context for direct prompts
        save_story_to_file(content)  # Save the story
        return content
    except Exception as e:
        logger.error(f"Error generating story with Gemini API: {e}")
        raise

def generate_structured_story(prompt: str) -> dict:
    """
    Generates structured content (intro + content) using the centralized Gemini service.

    Args:
        prompt (str): The prompt to guide the content generation.

    Returns:
        dict: The generated structured content with 'intro' and 'content' fields.
    """
    try:
        content_data = gemini.generate_structured_content(prompt, "")  # No niche context for direct prompts
        save_structured_content_to_file(content_data)  # Save the structured content
        return content_data
    except Exception as e:
        logger.error(f"Error generating structured story with Gemini API: {e}")
        raise
 
def handle_reddit_stories(story_index=None, niche_name=None):
    """Handle Reddit stories enhancement workflow.
    
    Args:
        story_index (int, optional): Index of specific story to process (0-based).
        niche_name (str, optional): Name of the niche to process stories for.
                                   If None, processes all top 10 stories.
    """
    import json
    
    # Path to reddit stories JSON file
    filename = f"{niche_name}_stories.json" if niche_name else "reddit_stories.json"
    reddit_stories_path = os.path.join(OUTPUT_DIR, filename)
    
    if not os.path.exists(reddit_stories_path):
        # Try fallback to old filename
        old_stories_path = os.path.join(OUTPUT_DIR, "reddit_stories.json")
        if os.path.exists(old_stories_path):
            reddit_stories_path = old_stories_path
            print(f"⚠️ Using legacy stories file: {old_stories_path}")
        else:
            print(f"❌ Reddit stories file not found: {reddit_stories_path}")
            print("NOTE: Please run the Reddit story fetcher first:")
        print("   python src/generators/redditStoryFetcher.py nosleep")
        return
    
    try:
        # Load Reddit stories
        with open(reddit_stories_path, 'r', encoding='utf-8') as f:
            reddit_stories = json.load(f)
        
        if not reddit_stories:
            print("❌ No Reddit stories found in file")
            return
        
        # Sort by score (highest first) and get top 10
        sorted_stories = sorted(reddit_stories, key=lambda x: x.get('score', 0), reverse=True)
        top_stories = sorted_stories[:10] if len(sorted_stories) >= 10 else sorted_stories
        
        print(f"Found {len(reddit_stories)} Reddit stories")
        print(f"Available top {len(top_stories)} stories by score")
        
        # Handle single story processing
        if story_index is not None:
            if story_index < 0 or story_index >= len(top_stories):
                print(f"ERROR: Story index {story_index} is out of range (0-{len(top_stories)-1})")
                return
            
            story = top_stories[story_index]
            stories_to_process = [story]
            print(f"Processing single story at index {story_index}: {story['title'][:50]}...")
        else:
            stories_to_process = top_stories
            print(f"Processing all {len(top_stories)} stories")
        
        # Process stories
        for i, story in enumerate(stories_to_process, 1):
            if story_index is not None:
                print(f"\nProcessing story at index {story_index}: {story['title'][:50]}...")
            else:
                print(f"\nProcessing story {i}/{len(stories_to_process)}: {story['title'][:50]}...")
            
            # Create enhancement prompt
            enhancement_prompt = f"""
Please improve and enhance this Reddit story while maintaining its authentic voice and narrative style. 
Fix any grammar, spelling, or formatting issues. Make the story more engaging and readable while preserving the original meaning and tone.

Original Title: {story['title']}

Original Story:
{story['content']}

Please return an improved version that:
1. Fixes any grammatical or spelling errors
2. Improves readability and flow
3. Maintains the authentic Reddit storytelling voice
4. Keeps all the key plot points and details
5. Ensures proper paragraph structure

Return the enhanced story content only, without additional commentary.
"""
            
            # Create engaging intro prompt based on the story
            intro_prompt = f"""
Create ONE powerful sentence that will hook viewers immediately for this story. 
Don't mention "Reddit" or explain anything - just create a killer opening line.

Story Title: {story['title']}
Story Preview: {story['content'][:500]}...

Write ONE sentence that makes people think "I NEED to hear this story." Make it dramatic and compelling.
Return ONLY one sentence, nothing else.
"""
            
            # Create dynamic outro prompt based on the story
            outro_prompt = f"""
Create an engaging, thought-provoking outro for this story that encourages viewer engagement. 
Make it specific to the story's themes and content. Ask a compelling question or make a statement that relates to the story.

Story Title: {story['title']}
Story Theme: {story['content'][:200]}...

Create a 1-2 sentence outro that:
1. Relates to the specific story content or themes
2. Encourages comments, discussion, or reflection  
3. Makes viewers want to engage with the content
4. Feels natural and not generic

Return only the outro text, nothing else.
"""
            
            try:
                print(f"Enhancing story content...")
                enhanced_content = generate_story(enhancement_prompt)
                print(f"Generating engaging intro...")
                engaging_intro = generate_story(intro_prompt)
                print(f"Creating dynamic outro...")
                dynamic_outro = generate_story(outro_prompt)
                
                # Create structured content data
                content_data = {
                    'intro': engaging_intro.strip(),
                    'content': enhanced_content.strip(),
                    'outro': dynamic_outro.strip(),
                    'reddit_metadata': {
                        'original_title': story['title'],
                        'score': story['score'],
                        'subreddit': story['subreddit'],
                        'author': story['author'],
                        'url': story['url'],
                        'comments': story['num_comments']
                    }
                }
                
                # Save enhanced content (overwrite for each story)
                save_structured_content_to_file(content_data, "generated_content.json")
                
                if story_index is not None:
                    print(f"SUCCESS: Enhanced story at index {story_index} saved as generated_content.json")
                else:
                    print(f"SUCCESS: Enhanced story {i} saved as generated_content.json")
                print(f"   Original score: {story['score']} | Subreddit: r/{story['subreddit']}")
                
            except Exception as e:
                if story_index is not None:
                    logger.error(f"Error enhancing story at index {story_index}: {e}")
                    print(f"ERROR: Failed to enhance story at index {story_index}: {e}")
                else:
                    logger.error(f"Error enhancing story {i}: {e}")
                    print(f"ERROR: Failed to enhance story {i}: {e}")
                continue
        
        print(f"\nReddit stories enhancement complete!")
        if story_index is not None:
            print(f"Story at index {story_index} processed and saved to: {OUTPUT_DIR}")
            print(f"Story saved as generated_content.json for video generation")
        else:
            print(f"All {len(stories_to_process)} stories processed and saved to: {OUTPUT_DIR}")
            print(f"Each story overwrites generated_content.json for video generation")
        
    except Exception as e:
        logger.error(f"Error processing Reddit stories: {e}")
        print(f"ERROR: Error processing Reddit stories: {e}")


def main():
    # Set up argument parser
    parser = argparse.ArgumentParser(description='Generate story content')
    parser.add_argument('--auto', type=str, help='Run in auto mode with specified niche')
    parser.add_argument('--niche', type=str, help='Name of the niche to use for content')
    parser.add_argument('--prompt', type=str, help='Direct prompt input for story generation')
    parser.add_argument('--file', type=str, help='Path to file containing the prompt')
    parser.add_argument('--story-index', type=int, help='Index of specific story to process (0-based, for reddit_stories niche)')
    parser.add_argument('--short', action='store_true', help='Generate short-form content instead of video content')
    args = parser.parse_args()

    if not os.environ.get('GEMINI_API_KEY_1'):
        print("Please set GEMINI_API_KEY_1 environment variable.")
        return

    prompt_loader = PromptLoader()
    niche_loader = NicheLoader()
    prompt = None

    # Create output directory if it doesn't exist
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if args.auto or args.niche:
        # Auto/niche mode - use niche configuration
        niche_name = args.auto or args.niche
        
        # Special handling for reddit_stories niche
        if niche_name == "reddit_stories":
            handle_reddit_stories(story_index=getattr(args, 'story_index', None))
            return
        
        # Determine content type (video or short)
        content_type = 'short' if args.short else 'video'
        
        prompt_name = f"{niche_name}_content_{content_type}_prompt"
        prompt = prompt_loader.get_prompt('content', prompt_name, niche_name=niche_name, content_type=content_type)

        if not prompt:
            # Fallback to old prompt name for backward compatibility
            prompt_name_fallback = f"{niche_name}_{content_type}_prompt"
            prompt = prompt_loader.get_prompt('content', prompt_name_fallback)
            if prompt:
                print(f"Using fallback prompt: {prompt_name_fallback}")
            else:
                print(f"No content prompt available for niche '{niche_name}' with content type '{content_type}'")
                return
        if not prompt:
            print(f"Could not load prompt '{prompt_name}'")
            return
            
        print(f"Using randomly selected {content_type} prompt: '{prompt_name}'")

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
                    
                    # Select content type
                    print("\nContent types:")
                    print("1. video - Generate video content")
                    print("2. short - Generate short-form content")
                    content_type = input("Select content type (1-2) [1]: ").strip() or "1"
                    content_type = "video" if content_type == "1" else "short"
                    
                    prompt_config = niche_loader.get_prompts_for_generator(niche_name, 'content', content_type)
                    if prompt_config:
                        # Use random prompt selection
                        prompt_name = niche_loader.get_random_prompt_name(niche_name, 'content', content_type)
                        if prompt_name:
                            prompt = prompt_loader.get_prompt('content', prompt_name)
                            if prompt:
                                print(f"Using randomly selected {content_type} prompt: '{prompt_name}'")
                                break
                    print(f"No valid {content_type} content configuration found for niche '{niche_name}'")
                else:
                    print("No niche configurations found")
            
            elif mode == "2":
                # Manual prompt input
                print("\nEnter your prompt (press Ctrl+Z on Windows or Ctrl+D on Unix then Enter when done):")
                user_input = []
                try:
                    while True:
                        line = input()
                        user_input.append(line)
                except EOFError:
                    prompt = "\n".join(user_input).strip()
                    if prompt:
                        break
                    print("No prompt entered")
            
            elif mode == "3":
                # File input
                filepath = input("\nEnter path to prompt file: ").strip()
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

    # If we got here, we should have a prompt
    try:
        # Generate structured story content
        print("Generating structured story content...")
        content_data = generate_structured_story(prompt)
        
        print("\nGenerated content:")
        print("-" * 50)
        print(f"Intro: {content_data['intro']}")
        print(f"\nContent:\n{content_data['content']}")
        print("-" * 50)

    except Exception as e:
        logger.error(f"Error in story generation: {e}")
        print(f"Error: {e}")
        
        # Fallback to regular story generation if structured fails
        print("Falling back to regular content generation...")
        try:
            story = generate_story(prompt)
            print("\nGenerated story:")
            print("-" * 50)
            print(story)
            print("-" * 50)
        except Exception as fallback_error:
            logger.error(f"Fallback generation also failed: {fallback_error}")
            print(f"Fallback error: {fallback_error}")
 
 
if __name__ == "__main__":
    main()
