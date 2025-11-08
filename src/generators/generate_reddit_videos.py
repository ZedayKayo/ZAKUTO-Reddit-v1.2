#!/usr/bin/env python3
"""
Main Reddit video generation script.
Allows selecting formats and generating multiple videos from Reddit stories.
"""

import os
import sys
import json
import time
import traceback
from pathlib import Path

try:
    import inquirer
except ImportError:
    print("Installing required package: inquirer...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "inquirer"])
    import inquirer

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import STORY_OUTPUT_DIR, ensure_directories_exist
from utils.niche_loader import NicheLoader
from utils.discord_notifier import DiscordNotifier
from generators.gen_content import main as generate_content
from datetime import datetime
from generators.gen_image_prompts import main as generate_image_prompts
from generators.gen_image import main as generate_images
from generators.gen_voice import main as generate_voice
from generators.gen_timing import main as generate_timing
from generators.gen_music import main as generate_music
from generators.gen_thumbnail import main as generate_thumbnail
from generators.gen_ytb_metadata import main as generate_ytb_metadata
from generators.video_renderer import render_video
from utils.paths import PROJECT_ROOT

logger = setup_logger(__name__)

def get_available_niches():
    """Get list of available niches from config directory."""
    niche_dir = os.path.join(PROJECT_ROOT, "config", "niches")
    niche_files = [f for f in os.listdir(niche_dir) if f.endswith('.json')]
    return [os.path.splitext(f)[0] for f in niche_files]

def select_niches():
    """Interactive niche selection with modern UI."""
    available_niches = get_available_niches()
    
    try:
        # Set default niches to true_crime, ultimate_revenge, and was_i_wrong
        default_niches = ['true_crime', 'ultimate_revenge', 'was_i_wrong']
        # Make sure all default niches exist in available_niches
        default_niches = [niche for niche in default_niches if niche in available_niches]
        
        questions = [
            inquirer.Checkbox('niches',
                            message="Select niches to process",
                            choices=available_niches,
                            default=default_niches),
            inquirer.Confirm('shutdown',
                           message="Would you like to shut down the computer when processing is complete?",
                           default=False)
        ]
        
        answers = inquirer.prompt(questions)
        selected = answers['niches'] if answers else []
        should_shutdown = answers.get('shutdown', False) if answers else False
        
        if selected:
            print(f"\n✅ Selected niches: {', '.join(selected)}")
            return selected, should_shutdown
        return [], False
        
    except Exception as e:
        print(f"❌ Error with niche selection: {e}")
        return [], False

def setup_niche_plan(niche_name: str, format_selections: dict) -> tuple[list, list]:
    """Set up the video generation plan for a niche without executing it."""
    print(f"\n🎬 Setting up plan for niche: {niche_name}")
    print("=" * 50)
    
    try:
        # Step 1: Fetch fresh Reddit stories
        print("\n=== Fetching Fresh Reddit Stories ===")
        from generators.redditStoryFetcher import main as fetch_reddit_stories
        sys.argv = [sys.argv[0], '--niche', niche_name]
        success = fetch_reddit_stories()
        
        if success is False:  # Explicitly check for False as None is a valid return
            print("❌ Failed to fetch stories for this niche")
            return [], []

        # Step 2: Load stories
        stories = load_stories(niche_name)
        if not stories:
            print("❌ No stories found for this niche. Please try again later.")
            return [], []
            
        # Print fetched stories summary
        print(f"\nFetched {len(stories)} stories:")
        for i, story in enumerate(stories[:5], 1):
            print(f"{i}. {story['title'][:50]}...")
            print(f"   Score: {story.get('score', 'N/A')}, Comments: {story.get('num_comments', 'N/A')}")
        if len(stories) > 5:
            print(f"... and {len(stories) - 5} more stories\n")
            
        # Use the pre-selected formats passed to the function
        if niche_name not in format_selections:
            print("👋 No formats were selected for this niche")
            return [], []
            
        selections = format_selections[niche_name]
        format_plan = get_story_counts(selections['formats'], len(stories), selections['counts'])
        
        return format_plan, stories
        
    except Exception as e:
        logger.error(f"Niche setup failed: {str(e)}")
        print(f"❌ Error setting up niche {niche_name}: {e}")
        return [], []

def process_niche(niche_name: str, format_plan: list, stories: list, upload: bool = False, story_index: int = None) -> bool:
    """Process a single niche with a pre-defined plan."""
    try:
        if story_index is not None:
            if 0 <= story_index < len(stories):
                story = stories[story_index]
                format_name = format_plan[0]['format'] if format_plan else 'video'
                success = process_story(
                    niche_name=niche_name,
                    story=story,
                    format_name=format_name,
                    story_index=story_index,
                    current=1,
                    total=1,
                    auto_upload=upload
                )
                return success
            else:
                print(f"❌ Story index {story_index} is out of range (0-{len(stories)-1})")
                return False
            
        # Generate videos according to plan
        generate_videos(niche_name, format_plan, stories, upload)
        return True
        
    except Exception as e:
        logger.error(f"Niche processing failed: {str(e)}")
        print(f"❌ Error processing niche {niche_name}: {e}")
        return False

def load_stories(niche_name: str):
    """Load Reddit stories from niche-specific JSON file."""
    stories_file = os.path.join(STORY_OUTPUT_DIR, f"{niche_name}_stories.json")
    try:
        if not os.path.exists(stories_file):
            # Fallback to old filename for backward compatibility
            old_stories_file = os.path.join(STORY_OUTPUT_DIR, "reddit_stories.json")
            if os.path.exists(old_stories_file):
                stories_file = old_stories_file
                logger.warning(f"Using legacy stories file: {old_stories_file}")
            else:
                raise FileNotFoundError(f"Reddit stories file not found: {stories_file}")
            
        with open(stories_file, 'r', encoding='utf-8') as f:
            stories = json.load(f)
            
        if not stories:
            raise ValueError("No stories found in stories file")
            
        return stories
    except Exception as e:
        logger.error(f"Error loading stories: {e}")
        return []

def select_video_formats():
    """Interactive format selection with modern UI."""
    formats = [
        ('video', 'VideoHorizontal (16:9 landscape)'),
        ('short', 'VideoVertical (9:16 portrait)'),
        ('splitShort', 'VideoSplitVertical (top image + bottom video)'),
        ('shortStockVideo', 'VideoVerticalStockVideo (vertical with stock bg)')
    ]
    
    try:
        questions = [
            inquirer.Checkbox('formats',
                            message="Select video formats to generate",
                            choices=[(f[1], f[0]) for f in formats],
                            default=['shortStockVideo'])
        ]
        
        answers = inquirer.prompt(questions)
        selected_formats = answers['formats'] if answers else []
        return selected_formats
        
    except Exception as e:
        print(f"❌ Error with format selection: {e}")
        print("💡 Falling back to manual selection...")
        return select_formats_fallback()

def select_formats_fallback():
    """Fallback method for format selection."""
    formats = {
        '1': ('video', 'VideoHorizontal (16:9 landscape)'),
        '2': ('short', 'VideoVertical (9:16 portrait)'),
        '3': ('splitShort', 'VideoSplitVertical (top image + bottom video)'),
        '4': ('shortStockVideo', 'VideoVerticalStockVideo (vertical with stock bg)')
    }
    
    print("\n📹 Available Video Formats:")
    print("=" * 50)
    for key, (format_id, desc) in formats.items():
        print(f"{key}. {desc}")
    print("\nSelection options:")
    print("• Enter numbers (e.g., '1,3' or '1 3')")
    print("• Enter 'all' for all formats")
    print("• Enter 'q' to quit")
    
    while True:
        selection = input("\n👉 Select formats: ").strip().lower()
        
        if selection == 'q':
            return []
            
        if selection == 'all':
            return [f[0] for f in formats.values()]
            
        try:
            if ',' in selection:
                indices = [x.strip() for x in selection.split(',')]
            else:
                indices = [x.strip() for x in selection.split()]
                
            selected_formats = []
            for idx in indices:
                if idx in formats:
                    selected_formats.append(formats[idx][0])
                else:
                    print(f"❌ Invalid selection: {idx}")
                    break
            else:
                return selected_formats
                
        except ValueError:
            print("❌ Invalid input. Please enter numbers, 'all', or 'q'")

def get_story_counts(selected_formats, total_stories, pre_selected_counts=None):
    """Get video counts for each format with modern UI."""
    format_plan = []
    
    try:
        for format_name in selected_formats:
            format_display = {
                'video': 'VideoHorizontal (16:9 landscape)',
                'short': 'VideoVertical (9:16 portrait)', 
                'splitShort': 'VideoSplitVertical (top image + bottom video)'
            }.get(format_name, format_name)
            
            # Use pre-selected counts if available
            if pre_selected_counts and format_name in pre_selected_counts:
                count = min(pre_selected_counts[format_name], total_stories)
                format_plan.append({
                    'format': format_name,
                    'format_name': format_name,
                    'count': count,
                    'format_display': format_display
                })
                    
    except Exception as e:
        print(f"❌ Error with story distribution: {e}")
        print("💡 Falling back to manual input...")
        return get_story_counts_fallback(selected_formats, total_stories)
        
    return format_plan

def get_story_counts_fallback(selected_formats, total_stories):
    """Fallback method for getting story counts."""
    format_plan = []
    remaining_stories = total_stories
    
    print(f"\n📚 Total stories available: {total_stories}")
    
    for format_name in selected_formats:
        format_display = {
            'video': 'VideoHorizontal (16:9 landscape)',
            'short': 'VideoVertical (9:16 portrait)', 
            'splitShort': 'VideoSplitVertical (top image + bottom video)',
            'shortStockVideo': 'VideoVerticalStockVideo (vertical with stock bg)'
        }.get(format_name, format_name)
        
        while True:
            try:
                count = input(f"  📹 How many {format_display} videos? (0-{remaining_stories}, 0 to skip): ").strip()
                count = int(count)
                
                if count < 0 or count > remaining_stories:
                    print(f"❌ Please enter a number between 0 and {remaining_stories}")
                    continue
                
                if count > 0:
                    remaining_stories -= count
                    format_plan.append({
                        'format': format_name,
                        'format_name': format_name,
                        'count': count,
                        'format_display': format_display
                    })
                
                break
                
            except ValueError:
                print("❌ Please enter a valid number")
    
    return format_plan

def confirm_plan(format_plan, stories):
    """Display and confirm the video generation plan."""
    if not format_plan:
        print("\n⚠️ No videos selected for generation.")
        return False
    
    print(f"\n📋 REDDIT VIDEO GENERATION PLAN")
    print("=" * 50)
    
    total_videos = 0
    for item in format_plan:
        print(f"🎬 {item['format_display']}: {item['count']} videos")
        total_videos += item['count']
    
    if total_videos > len(stories):
        print(f"\n❌ Error: Plan requires {total_videos} videos but only {len(stories)} stories available")
        return False
    
    print(f"\n📊 Total videos to generate: {total_videos}")
    
    # Estimate time
    avg_time_per_video = 7  # minutes (rough estimate for Reddit videos)
    estimated_time = total_videos * avg_time_per_video
    
    print(f"⏱️ Estimated time: ~{estimated_time} minutes")
    print(f"💡 Videos will be generated in order from shortest to longest story")
    print()
    
    while True:
        confirm = input("👉 Proceed with this plan? (y/n): ").strip().lower()
        if confirm in ['y', 'yes']:
            return True
        elif confirm in ['n', 'no']:
            return False
        else:
            print("Please enter 'y' or 'n'")

def process_story(niche_name: str, story: dict, format_name: str, story_index: int, current: int, total: int, auto_upload=False):
    """Process a single story into a video."""
    processing_times = {}
    start_total = time.time()
    
    try:
        ensure_directories_exist()
        
        print(f"\n📹 Video {current}/{total}")
        print(f"🎯 Story #{story_index}: {story['title'][:50]}...")
        print(f"📐 Format: {format_name}")
        
        # Initialize Discord notifier
        notifier = DiscordNotifier()
        
        # 1. Process and enhance Reddit story content
        print("\n=== Processing Reddit Story ===")
        from generators.process_reddit_story import process_reddit_story
        if not process_reddit_story(story_index, niche_name):
            raise Exception("Failed to process Reddit story")
            
        # Add format information to content file
        content_path = os.path.join("remotion", "public", "content", "generated_content.json")
        try:
            with open(content_path, 'r', encoding='utf-8') as f:
                content_data = json.load(f)
            content_data['format_name'] = format_name
            content_data['format_display'] = {
                'video': 'Horizontal (16:9)',
                'short': 'Vertical (9:16)',
                'splitShort': 'Split Vertical',
                'shortStockVideo': 'Vertical Stock Video'
            }.get(format_name, format_name)
            with open(content_path, 'w', encoding='utf-8') as f:
                json.dump(content_data, f, indent=2)
        except Exception as e:
            logger.warning(f"Could not save format information: {e}")
        
        # Skip image generation for shortStockVideo format
        if format_name != "shortStockVideo":
            # 2. Generate image prompts from enhanced content
            print("\n=== Generating Image Prompts ===")
            prompt_start = time.time()
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_image_prompts()
            processing_times["Image Prompts"] = time.time() - prompt_start
            
            # Generate images (with proper dimensions for format)
            print("\n=== Generating Images ===")
            image_start = time.time()
            images_format = 'short' if format_name in ['short', 'splitShort'] else 'video'
            sys.argv = [sys.argv[0], '--auto', niche_name, '--format', images_format]
            if format_name == 'splitShort':
                sys.argv += ['--width', '1080', '--height', '960']
            generate_images()
            processing_times["Image Generation"] = time.time() - image_start
        else:
            print("\n=== Skipping Image Generation (using stock video) ===")
        
        # 3. Generate voice
        print("\n=== Generating Voice ===")
        voice_start = time.time()
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_voice()
        processing_times["Voice Generation"] = time.time() - voice_start
        
        # 4. Generate timing
        print("\n=== Generating Timing ===")
        timing_start = time.time()
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_timing()
        processing_times["Timing Generation"] = time.time() - timing_start
        
        # 5. Generate background music
        print("\n=== Generating Background Music ===")
        music_start = time.time()
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_music()
        processing_times["Music Generation"] = time.time() - music_start
        
        # 6. Generate thumbnail
        print("\n=== Generating Thumbnail ===")
        thumb_start = time.time()
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_thumbnail()
        processing_times["Thumbnail Generation"] = time.time() - thumb_start
        
        # 7. Render video in appropriate format
        print("\n=== Rendering Video ===")
        render_start = time.time()
        if format_name == "video":
            render_video(niche_name, "VideoHorizontal")
        elif format_name == "short":
            render_video(niche_name, "VideoVertical")
        elif format_name == "splitShort":
            render_video(niche_name, "VideoSplitVertical")
        elif format_name == "shortStockVideo":
            render_video(niche_name, "VideoVerticalStockVideo")
        processing_times["Video Rendering"] = time.time() - render_start
            
        # 8. Generate YouTube metadata
        print("\n=== Generating YouTube Metadata ===")
        metadata_start = time.time()
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_ytb_metadata()
        processing_times["Metadata Generation"] = time.time() - metadata_start

        video_url = None
        upload_time = None
        visibility = "not uploaded"
        channel_id = None
        upload_info = {}

        # 9. Upload to YouTube if requested
        if auto_upload:
            print("\n=== Uploading to YouTube ===")
            from generators.ytb_uploader import upload_video
            upload_start = time.time()
            try:
                # Get video path and metadata
                video_path = os.path.join(os.path.dirname(__file__), "..", "..", "remotion", "public", "ResultVideo", "product.mp4")
                metadata_path = os.path.join(os.path.dirname(__file__), "..", "..", "remotion", "public", "metadata", "generated_ytb_metadata.json")
                
                if not os.path.exists(video_path):
                    raise FileNotFoundError(f"Video file not found: {video_path}")
                if not os.path.exists(metadata_path):
                    raise FileNotFoundError(f"Metadata file not found: {metadata_path}")
                    
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                
                # Get YouTube config and service
                from generators.ytb_uploader import get_niche_youtube_config, get_authenticated_service
                account_name, channel_name = get_niche_youtube_config(niche_name)
                service = get_authenticated_service(account_name, channel_name)
                if not service:
                    raise Exception("Failed to authenticate with YouTube")
                
                # Upload the video
                upload_info = upload_video(service, video_path, metadata)
                
                # Update video information for Discord notification
                if isinstance(upload_info, dict) and upload_info.get('video_id'):
                    print("✅ Video uploaded to YouTube successfully!")
                    video_url = f"https://youtube.com/watch?v={upload_info.get('video_id', '')}"
                    visibility = upload_info.get('privacy_status', 'private')
                    channel_id = upload_info.get('channel_id', '')
                else:
                    print("❌ Video upload completed but no video ID returned")
                    video_url = "Upload completed but URL not available"
                    visibility = "unknown"
                    channel_id = ""
                upload_time = datetime.now()
                
            except Exception as e:
                print(f"❌ Error uploading to YouTube: {str(e)}")
                traceback.print_exc()
                processing_times["Upload Error"] = str(e)
                video_url = "Upload failed"
                visibility = "failed"
                channel_id = ""
                upload_time = datetime.now()
            finally:
                processing_times["Upload"] = time.time() - upload_start
        
        # Calculate total duration
        total_duration = time.time() - start_total
        
        # Send Discord notification
        try:
            # Get video duration from timing.json
            video_duration = "Unknown"
            try:
                timing_path = os.path.join("remotion", "public", "metadata", "timing.json")
                if os.path.exists(timing_path):
                    with open(timing_path, 'r') as f:
                        timing_data = json.load(f)
                        total_seconds = timing_data.get('totalDuration', 0)
                        minutes = int(total_seconds // 60)
                        seconds = int(total_seconds % 60)
                        video_duration = f"{minutes}:{seconds:02d}"
            except Exception as e:
                logger.warning(f"Could not get video duration: {e}")

            # Get all metadata for notification
            try:
                # Get voice metadata
                voice_path = os.path.join("remotion", "public", "generatedVoice", "voice_metadata.json")
                voice_info = {}
                if os.path.exists(voice_path):
                    with open(voice_path, 'r') as f:
                        voice_info = json.load(f)

                # Get content metadata including Reddit stats
                content_path = os.path.join("remotion", "public", "content", "generated_content.json")
                content_info = {}
                if os.path.exists(content_path):
                    with open(content_path, 'r') as f:
                        content_info = json.load(f)

                # Convert processing times from seconds to appropriate units
                formatted_times = {}
                for key, value in processing_times.items():
                    if isinstance(value, (int, float)):
                        if value < 1:  # Less than a minute
                            formatted_times[key] = f"{value * 60:.1f} seconds"
                        else:
                            formatted_times[key] = f"{value:.1f} minutes"
                    else:
                        formatted_times[key] = str(value)

            except Exception as e:
                logger.warning(f"Could not load metadata: {e}")

            notifier.send_video_completion_notification(
                title=story['title'],
                channel_name=niche_name.replace('_', ' ').title(),
                processing_times=formatted_times,
                upload_time=upload_time or datetime.now(),
                visibility=visibility,
                video_url=video_url or "Video not uploaded",
                niche=niche_name,
                total_duration=total_duration,
                video_duration=video_duration,
                voice_info=voice_info,
                reddit_info={
                    'subreddit': story.get('subreddit', 'Unknown'),
                    'score': story.get('score', 0),
                    'num_comments': story.get('num_comments', 0)
                },
                content_info=content_info
            )
        except Exception as e:
            logger.error(f"Failed to send Discord notification: {str(e)}")
        
        print(f"✅ Video {current} completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error generating video {current}: {e}")
        logger.error(f"Error processing story {story_index}: {e}")
        return False

def generate_videos(niche_name: str, format_plan: list, stories: list, auto_upload=False):
    """Generate videos according to the plan."""
    if not format_plan:
        return
    
    # Sort stories by length for optimal processing
    stories.sort(key=lambda x: len(x['content'].split()))
    
    total_videos = sum(item['count'] for item in format_plan)
    current_video = 0
    current_story = 0
    
    print(f"\n🚀 Starting Reddit video generation...")
    print("=" * 50)
    
    start_time = time.time()
    
    for plan_item in format_plan:
        format_name = plan_item['format']
        count = plan_item['count']
        format_display = plan_item['format_display']
        
        print(f"\n🎬 Generating {count} {format_display} videos")
        
        for i in range(count):
            current_video += 1
            
            if current_story >= len(stories):
                print("❌ Ran out of stories!")
                break
            
            story = stories[current_story]
            success = process_story(
                niche_name=niche_name,
                story=story,
                format_name=format_name,
                story_index=current_story,
                current=current_video,
                total=total_videos,
                auto_upload=auto_upload
            )
            
            current_story += 1
            
            # Add delay between videos
            if current_video < total_videos:
                print("⏳ Waiting 10 seconds before next video...")
                time.sleep(10)
    
    end_time = time.time()
    duration = (end_time - start_time) / 60
    
    print(f"\n🎉 ALL VIDEOS COMPLETED!")
    print(f"📊 Generated: {current_video} videos")
    print(f"⏱️ Total time: {duration:.1f} minutes")

def main():
    """Main function."""
    import argparse
    parser = argparse.ArgumentParser(description="Generate videos from Reddit stories")
    parser.add_argument('--niche', help='Optional: Process specific niche only')
    parser.add_argument('--story-index', type=int, help='Optional: Process only this story index')
    parser.add_argument('--upload', action='store_true', help='Auto-upload to YouTube after generation')
    
    args = parser.parse_args()
    
    print("🎬 REDDIT VIDEO GENERATION")
    print("=" * 50)
    
    # Get list of niches to process and shutdown preference
    niches_to_process = []
    should_shutdown = False
    if args.niche:
        niches_to_process = [args.niche]
        # Ask for shutdown preference when using --niche argument
        try:
            questions = [
                inquirer.Confirm('shutdown',
                               message="Would you like to shut down the computer when processing is complete?",
                               default=False)
            ]
            answers = inquirer.prompt(questions)
            should_shutdown = answers.get('shutdown', False) if answers else False
        except Exception as e:
            logger.error(f"Error getting shutdown preference: {e}")
            should_shutdown = False
    else:
        niches_to_process, should_shutdown = select_niches()
        
    if not niches_to_process:
        print("👋 No niches selected. Goodbye!")
        return 0

    # If upload flag not provided, ask user
    if not args.upload:
        try:
            questions = [
                inquirer.List('upload',
                            message="Would you like to upload videos to YouTube?",
                            choices=['Yes', 'No'],
                            default='No')
            ]
            answers = inquirer.prompt(questions)
            args.upload = answers and answers['upload'] == 'Yes'
        except Exception:
            # Fallback to simple input if inquirer fails
            while True:
                response = input("\n👉 Upload videos to YouTube? (y/n): ").strip().lower()
                if response in ['y', 'yes']:
                    args.upload = True
                    break
                elif response in ['n', 'no']:
                    args.upload = False
                    break
                else:
                    print("Please enter 'y' or 'n'")
    
    try:
        print(f"\n🎬 Setting up plans for {len(niches_to_process)} niches: {', '.join(niches_to_process)}")
        print("=" * 50)
        
        # First, get all format selections upfront
        niche_format_selections = {}
        for niche in niches_to_process:
            print(f"\n📋 Select formats for {niche}:")
            selected_formats = select_video_formats()
            if not selected_formats:
                print(f"👋 No formats selected for {niche}, skipping...")
                continue
            
            story_counts = {}
            # Ask counts for each selected format upfront (0 means skip)
            for format_name in selected_formats:
                try:
                    # For shortStockVideo, default to 10 videos
                    if format_name == 'shortStockVideo':
                        questions = [
                            inquirer.List('count_choice',
                                        message=f"Generate {format_name} videos?",
                                        choices=['Skip', 'Custom amount'],
                                        default='Custom amount')
                        ]
                        answers = inquirer.prompt(questions)
                        if answers and answers['count_choice'] == 'Custom amount':
                            max_videos = 10
                            # Default to 10 videos but allow changing
                            while True:
                                try:
                                    default_count = str(max_videos)
                                    count_input = input(f"\n  📹 How many {format_name} videos? (max {max_videos}, press Enter for {default_count}): ").strip()
                                    count = int(count_input) if count_input else max_videos
                                    if 0 <= count <= max_videos:
                                        story_counts[format_name] = count
                                        break
                                    print(f"Please enter a number between 0 and {max_videos}")
                                except ValueError:
                                    print("Please enter a valid number")
                        else:
                            story_counts[format_name] = 0
                    else:
                        # For other formats, keep original behavior
                        questions = [
                            inquirer.List('count_choice',
                                        message=f"Generate {format_name} videos?",
                                        choices=['Skip', 'Custom amount'],
                                        default='Skip')
                        ]
                        answers = inquirer.prompt(questions)
                        if answers and answers['count_choice'] == 'Custom amount':
                            while True:
                                try:
                                    max_videos = 10  # You can adjust this limit
                                    count = int(input(f"\n  📹 How many {format_name} videos? (max {max_videos}, 0 to skip): "))
                                    if 0 <= count <= max_videos:
                                        story_counts[format_name] = count
                                        break
                                    print(f"Please enter a number between 0 and {max_videos}")
                                except ValueError:
                                    print("Please enter a valid number")
                        else:
                            story_counts[format_name] = 0
                except Exception as e:
                    print(f"Error getting video count for {format_name}: {e}")
                    story_counts[format_name] = 0
            
            if story_counts:
                niche_format_selections[niche] = {
                    'formats': selected_formats,
                    'counts': story_counts
                }
        
        if not niche_format_selections:
            print("👋 No valid format selections made. Exiting...")
            return 0

        # Show the plan summary before fetching stories
        print("\n📋 FINAL GENERATION PLAN")
        print("=" * 50)
        total_videos = 0
        for niche, selections in niche_format_selections.items():
            print(f"\n🎬 {niche}:")
            for format_name, count in selections['counts'].items():
                print(f"  • {format_name}: {count} videos")
                total_videos += count

        print(f"\n📊 Total videos across all niches: {total_videos}")
        # Estimate roughly 7 minutes per video
        estimated_minutes = total_videos * 7
        estimated_hours = estimated_minutes / 60
        print(f"⏱️ Estimated total time: ~{estimated_minutes} minutes ({estimated_hours:.1f} hours)")

        while True:
            confirm = input("\n👉 Proceed with all plans? (y/n): ").strip().lower()
            if confirm in ['y', 'yes']:
                break
            elif confirm in ['n', 'no']:
                print("👋 Operation cancelled by user. Goodbye!")
                return 0
            print("Please enter 'y' or 'n'")
            
        # Now fetch stories and create plans
        niche_plans = []
        for i, niche in enumerate(niche_format_selections.keys(), 1):
            print(f"\n📝 Setting up niche {i}/{len(niche_format_selections)}: {niche}")
            selections = niche_format_selections[niche]
            format_plan, stories = setup_niche_plan(niche, niche_format_selections)
            
            if format_plan and stories:
                # Apply pre-selected counts to the format plan
                for item in format_plan:
                    if item['format_name'] in selections['counts']:
                        item['count'] = selections['counts'][item['format_name']]
                
                print(f"\n📋 Plan for {niche}:")
                for item in format_plan:
                    print(f"  • {item['format_display']}: {item['count']} videos")
                niche_plans.append({
                    'niche': niche,
                    'format_plan': format_plan,
                    'stories': stories
                })
            else:
                print(f"❌ Could not create plan for {niche}")
                
        if not niche_plans:
            print("\n❌ No valid plans created. Exiting.")
            return 1
            
        # Verify that the plans match our initial selections
        print("\n✅ Story fetching complete. Verifying plans...")
        for niche_plan in niche_plans:
            niche = niche_plan['niche']
            selections = niche_format_selections[niche]
            for item in niche_plan['format_plan']:
                if item['format_name'] in selections['counts']:
                    item['count'] = selections['counts'][item['format_name']]
                
        # Now execute all plans
        successful_niches = []
        failed_niches = []
        
        for i, plan in enumerate(niche_plans, 1):
            print(f"\n📺 Executing plan {i}/{len(niche_plans)}: {plan['niche']}")
            success = process_niche(
                niche_name=plan['niche'],
                format_plan=plan['format_plan'],
                stories=plan['stories'],
                upload=args.upload,
                story_index=args.story_index
            )
            
            if success:
                successful_niches.append(plan['niche'])
            else:
                failed_niches.append(plan['niche'])
            
            # Add delay between niches
            if i < len(niche_plans):
                print("\n⏳ Waiting 30 seconds before next niche...")
                time.sleep(30)
        
        # Print final summary
        print("\n🎯 PROCESSING COMPLETE")
        print("=" * 50)
        if successful_niches:
            print(f"✅ Successfully processed {len(successful_niches)} niches:")
            for niche in successful_niches:
                print(f"  • {niche}")
        if failed_niches:
            print(f"\n❌ Failed to process {len(failed_niches)} niches:")
            for niche in failed_niches:
                print(f"  • {niche}")
        
        # Only shutdown if all niches were successful and user chose to shut down
        if failed_niches:
            print("\n⚠️ Some niches failed - skipping automatic shutdown")
            return 1
        else:
            print("\n✅ All niches processed successfully!")
            if should_shutdown:
                print("💤 Shutting down the computer in 60 seconds...")
                try:
                    import subprocess
                    subprocess.run(['shutdown', '/s', '/t', '60', '/c', "Video generation completed. Computer will shut down in 60 seconds."])
                    print("👋 You can cancel shutdown by running 'shutdown /a' in terminal")
                except Exception as e:
                    logger.error(f"Failed to initiate shutdown: {e}")
            else:
                print("👋 All done! Computer will not shut down as per your choice.")
            return 0
        
    except Exception as e:
        logger.error(f"Script failed: {str(e)}")
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    exit(main())