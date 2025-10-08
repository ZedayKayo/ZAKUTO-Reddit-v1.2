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
 
def main():
    # Set up argument parser
    parser = argparse.ArgumentParser(description='Generate story content')
    parser.add_argument('--auto', type=str, help='Run in auto mode with specified niche')
    parser.add_argument('--niche', type=str, help='Name of the niche to use for content')
    parser.add_argument('--prompt', type=str, help='Direct prompt input for story generation')
    parser.add_argument('--file', type=str, help='Path to file containing the prompt')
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
        prompt_config = niche_loader.get_prompts_for_generator(niche_name, 'content')
        if not prompt_config:
            print(f"No content configuration found for niche '{niche_name}'")
            return
            
        # Use default prompt from niche
        default_prompt = prompt_config.get('default')
        if not default_prompt:
            print(f"No default content prompt specified for niche '{niche_name}'")
            return
            
        prompt = prompt_loader.get_prompt('content', default_prompt)
        if not prompt:
            print(f"Could not load prompt '{default_prompt}'")
            return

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
                    prompt_config = niche_loader.get_prompts_for_generator(niche_name, 'content')
                    if prompt_config:
                        default_prompt = prompt_config.get('default')
                        if default_prompt:
                            prompt = prompt_loader.get_prompt('content', default_prompt)
                            if prompt:
                                break
                    print(f"No valid content configuration found for niche '{niche_name}'")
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

    prompt_loader = PromptLoader()
    niche_loader = NicheLoader()

    if args.auto:
        # Auto mode - use niche configuration
        config = niche_loader.get_prompts_for_generator(args.auto, 'content')
        if not config:
            print(f"No content configuration found for niche '{args.auto}'")
            return
            
        # Get the default prompt for this niche
        prompt_name = config.get('default')
        if not prompt_name:
            print(f"No default content prompt specified for niche '{args.auto}'")
            return
            
        prompt = prompt_loader.get_prompt('content', prompt_name)
        if not prompt:
            print(f"Could not load content prompt '{prompt_name}' for niche '{args.auto}'")
            return

        print(f"Using niche '{args.auto}' with prompt '{prompt_name}'")

    elif args.prompt:
        # Use specific configured prompt
        prompt = prompt_loader.get_prompt('content', args.prompt)
        if not prompt:
            print(f"Prompt '{args.prompt}' not found")
            available = prompt_loader.list_prompts('content')
            if available:
                print("Available prompts:", available)
            return

    elif args.file:
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                prompt = f.read()
                if not prompt.strip():
                    print("Error: File is empty")
                    return
        except FileNotFoundError:
            print(f"Error: File not found: {args.file}")
            return

    else:
        # Interactive mode
        while True:
            mode = input("\nSelect mode (auto/config/prompt/file) [config]: ").lower().strip() or 'config'
            
            if mode == 'auto':
                # Show available niches
                niches = niche_loader.list_niches()
                if not niches:
                    print("No niche configurations found")
                    return
                    
                print("\nAvailable niches:", niches)
                niche_name = input(f"Enter niche name (default: {niches[0]}): ").strip() or niches[0]
                
                # Get prompt configuration for chosen niche
                config = niche_loader.get_prompts_for_generator(niche_name, 'content')
                if not config:
                    print(f"No content configuration found for niche '{niche_name}'")
                    return
                    
                # Use default prompt from niche
                prompt_name = config.get('default')
                if not prompt_name:
                    print(f"No default content prompt specified for niche '{niche_name}'")
                    return
                    
                prompt = prompt_loader.get_prompt('content', prompt_name)
                if not prompt:
                    print(f"Could not load prompt '{prompt_name}'")
                    return
                break

            elif mode == 'config':
                # Show available prompts
                prompts = prompt_loader.list_prompts('content')
                if prompts:
                    print("\nAvailable prompts:", prompts)
                    prompt_name = input(f"Enter prompt name (default: {prompts[0]}): ").strip() or prompts[0]
                    prompt = prompt_loader.get_prompt('content', prompt_name)
                    if prompt:
                        break
                else:
                    print("No configured prompts found.")
                    continue

            elif mode == 'prompt':
                prompt = input("Enter prompt for story generation (or 'exit' to quit): ")
                if prompt.lower() == 'exit':
                    return
                if prompt.strip():
                    break

            elif mode == 'file':
                filepath = input("Enter path to prompt file (or 'exit' to quit): ")
                if filepath.lower() == 'exit':
                    return
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        prompt = f.read()
                        if prompt.strip():
                            break
                        print("Error: File is empty")
                except FileNotFoundError:
                    print(f"Error: File not found: {filepath}")
            else:
                print("Invalid mode. Please choose 'auto', 'config', 'prompt', or 'file'.")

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