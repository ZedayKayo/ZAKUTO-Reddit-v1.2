import os
import sys
import json
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import STORY_OUTPUT_DIR as OUTPUT_DIR
from utils.gemini_service import gemini

# Set up logger
logger = setup_logger(__name__)

def enhance_reddit_story(story):
    """
    Enhance a Reddit story with proper formatting, grammar fixes, and engaging elements.
    """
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
    
    # Create engaging intro prompt
    intro_prompt = f"""
Create ONE powerful sentence that will hook viewers immediately for this story. 
Don't mention "Reddit" or explain anything - just create a killer opening line.

Story Title: {story['title']}
Story Preview: {story['content'][:500]}...

Write ONE sentence that makes people think "I NEED to hear this story." Make it dramatic and compelling.
Return ONLY one sentence, nothing else.
"""

    # Create dynamic outro prompt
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
        # Generate enhanced versions
        print("Enhancing story content...")
        enhanced_content = gemini.generate_content(enhancement_prompt, "")
        
        print("Generating engaging intro...")
        engaging_intro = gemini.generate_content(intro_prompt, "")
        
        print("Creating dynamic outro...")
        dynamic_outro = gemini.generate_content(outro_prompt, "")
        
        # Create the structured content
        content_data = {
            'intro': engaging_intro.strip(),
            'content': enhanced_content.strip(),
            'outro': dynamic_outro.strip(),
            'reddit_metadata': {
                'original_title': story['title'],
                'score': story.get('score', 0),
                'subreddit': story.get('subreddit', ''),
                'author': story.get('author', ''),
                'url': story.get('url', ''),
                'num_comments': story.get('num_comments', 0)
            }
        }
        
        # Save the enhanced content
        filepath = os.path.join(OUTPUT_DIR, "generated_content.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(content_data, f, indent=2, ensure_ascii=False)
            
        # Also save as text for compatibility
        txt_filepath = os.path.join(OUTPUT_DIR, "generated_content.txt")
        full_content = f"{content_data['intro']}\n\n{content_data['content']}\n\n{content_data['outro']}"
        with open(txt_filepath, "w", encoding="utf-8") as f:
            f.write(full_content)
            
        print("✅ Enhanced content saved successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error enhancing Reddit story: {e}")
        print(f"❌ Failed to enhance story: {e}")
        return False

def process_reddit_story(story_index=None, niche_name=None):
    """Process a Reddit story into enhanced content."""
    # Load Reddit stories
    filename = f"{niche_name}_stories.json" if niche_name else "reddit_stories.json"
    stories_path = os.path.join(OUTPUT_DIR, filename)
    
    try:
        if not os.path.exists(stories_path):
            # Fallback to old filename for backward compatibility
            old_stories_path = os.path.join(OUTPUT_DIR, "reddit_stories.json")
            if os.path.exists(old_stories_path):
                stories_path = old_stories_path
                logger.warning(f"Using legacy stories file: {old_stories_path}")
            else:
                raise FileNotFoundError(f"Reddit stories file not found: {stories_path}")
            
        with open(stories_path, 'r', encoding='utf-8') as f:
            stories = json.load(f)
            
        if not stories:
            raise ValueError("No stories found in the file")
            
        # Sort by length for optimal processing
        stories.sort(key=lambda x: len(x['content'].split()))
        
        # Process specific story or first story
        if story_index is not None:
            if story_index < 0 or story_index >= len(stories):
                raise ValueError(f"Story index {story_index} out of range (0-{len(stories)-1})")
            story = stories[story_index]
        else:
            story = stories[0]
            
        print(f"Processing story: {story['title'][:50]}...")
        return enhance_reddit_story(story)
        
    except Exception as e:
        logger.error(f"Error processing Reddit story: {e}")
        print(f"❌ Error: {e}")
        return False

def main():
    """Main function."""
    import argparse
    parser = argparse.ArgumentParser(description="Process and enhance Reddit stories")
    parser.add_argument("--story-index", type=int, help="Index of story to process (0-based)")
    args = parser.parse_args()
    
    success = process_reddit_story(args.story_index)
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())