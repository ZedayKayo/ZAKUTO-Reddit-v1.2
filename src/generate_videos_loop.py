#!/usr/bin/env python3
"""
Main video generation loop script.
Allows selecting niches and generating multiple videos for each supported format.
"""

import os
import sys
import json
import time
from pathlib import Path

try:
    import inquirer
except ImportError:
    print("Installing required package: inquirer...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "inquirer"])
    import inquirer

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generate_video import generate_and_render
import subprocess

def generate_and_render_reddit_story(niche_name: str, video_format: str, args, story_index: int):
    """
    Generate a video for a specific Reddit story by index.
    """
    try:
        # Step 1: Generate content for specific story index
        print(f"📖 Generating content for Reddit story #{story_index}...")
        cmd = [
            sys.executable, 
            "src/generators/gen_content.py", 
            "--auto", 
            niche_name, 
            "--story-index", 
            str(story_index)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=Path(__file__).parent.parent)
        
        if result.returncode != 0:
            print(f"❌ Content generation failed for story {story_index}")
            print(f"Error: {result.stderr}")
            return False
        
        print(f"✅ Content generated for story #{story_index}")
        
        # Step 2: Generate the rest of the video pipeline (skip content generation)
        print(f"🎬 Rendering video for story #{story_index}...")
        
        # Create modified args that skip content generation
        class ModifiedArgs:
            def __init__(self, original_args):
                self.upload = original_args.upload
                self.skip_content = True  # Skip content since we just generated it
                self.skip_images = original_args.skip_images
        
        modified_args = ModifiedArgs(args)
        
        # Generate the rest of the video
        success = generate_and_render(niche_name, video_format, modified_args)
        
        return success
        
    except Exception as e:
        print(f"❌ Error in Reddit story generation: {e}")
        return False

def load_niche_config(niche_name):
    """Load niche configuration from JSON file."""
    config_path = Path(__file__).parent.parent / "config" / "niches" / f"{niche_name}.json"
    
    if not config_path.exists():
        print(f"❌ Niche config not found: {config_path}")
        return None
    
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading niche config: {e}")
        return None

def get_available_niches():
    """Get list of available niche configurations."""
    niches_dir = Path(__file__).parent.parent / "config" / "niches"
    niche_files = list(niches_dir.glob("*.json"))
    
    niches = []
    for file in niche_files:
        niche_name = file.stem
        config = load_niche_config(niche_name)
        if config:
            niches.append({
                'name': niche_name,
                'description': config.get('description', ''),
                'formats': config.get('video_formats', ['video'])
            })
    
    return niches

def select_niches():
    """Interactive niche selection with modern UI."""
    available_niches = get_available_niches()
    
    if not available_niches:
        print("❌ No niche configurations found!")
        return []
    
    # Create choices for inquirer
    choices = []
    for niche in available_niches:
        formats_str = ", ".join(niche['formats'])
        choice_text = f"{niche['name']} - {niche['description']} (Formats: {formats_str})"
        choices.append(choice_text)
    
    try:
        print("\n🎯 Select Niches (Use ↑↓ to navigate, Space to select/deselect, Enter to confirm):")
        
        questions = [
            inquirer.Checkbox('niches',
                            message="Which niches do you want to generate videos for?",
                            choices=choices,
                            default=None)
        ]
        
        answers = inquirer.prompt(questions)
        
        if not answers or not answers['niches']:
            return []
        
        # Map selected choices back to niche objects
        selected_niches = []
        for selected_choice in answers['niches']:
            niche_name = selected_choice.split(' - ')[0]
            for niche in available_niches:
                if niche['name'] == niche_name:
                    selected_niches.append(niche)
                    break
        
        return selected_niches
        
    except (KeyboardInterrupt, EOFError):
        print("\n👋 Selection cancelled.")
        return []
    except Exception as e:
        print(f"❌ Error with interactive selection: {e}")
        print("💡 Falling back to manual selection...")
        return select_niches_fallback(available_niches)

def select_niches_fallback(available_niches):
    """Fallback selection method if inquirer fails."""
    print("\n🎯 Available Niches:")
    print("=" * 50)
    for i, niche in enumerate(available_niches, 1):
        formats_str = ", ".join(niche['formats'])
        print(f"{i}. {niche['name']}")
        print(f"   📝 {niche['description']}")
        print(f"   🎬 Formats: {formats_str}")
        print()
    
    print("Selection options:")
    print("• Enter numbers (e.g., '1,3' or '1 3')")
    print("• Enter 'all' for all niches")
    print("• Enter 'q' to quit")
    
    while True:
        selection = input("\n👉 Select niches: ").strip().lower()
        
        if selection == 'q':
            return []
        
        if selection == 'all':
            return available_niches
        
        try:
            # Parse selection
            if ',' in selection:
                indices = [int(x.strip()) for x in selection.split(',')]
            else:
                indices = [int(x.strip()) for x in selection.split()]
            
            selected_niches = []
            for idx in indices:
                if 1 <= idx <= len(available_niches):
                    selected_niches.append(available_niches[idx - 1])
                else:
                    print(f"❌ Invalid selection: {idx}")
                    break
            else:
                return selected_niches
                
        except ValueError:
            print("❌ Invalid input. Please enter numbers, 'all', or 'q'")

def get_video_counts(selected_niches):
    """Get video counts for each niche/format combination with modern UI."""
    video_plan = []
    
    try:
        for niche in selected_niches:
            print(f"\n🎬 {niche['name'].upper()}")
            print(f"📝 {niche['description']}")
            
            for format_name in niche['formats']:
                format_display = {
                    'video': 'VideoHorizontal (16:9 landscape)',
                    'short': 'VideoVertical (9:16 portrait)', 
                    'splitShort': 'VideoSplitVertical (top image + bottom video)'
                }.get(format_name, format_name)
                
                # Simple choices: Skip or Custom amount
                questions = [
                    inquirer.List('action',
                                message=f"Generate {format_display} videos?",
                                choices=['Skip', 'Custom amount'],
                                default='Custom amount')
                ]
                
                answers = inquirer.prompt(questions)
                
                if not answers:
                    continue
                
                action = answers['action']
                
                if action == 'Skip':
                    continue
                else:  # Custom amount
                    while True:
                        try:
                            count = int(input(f"  📹 How many {format_display} videos? "))
                            if count < 0:
                                print("❌ Please enter 0 or positive number")
                                continue
                            elif count == 0:
                                break  # Skip if they enter 0
                            else:
                                break
                        except ValueError:
                            print("❌ Please enter a valid number")
                
                if count > 0:
                    video_plan.append({
                        'niche': niche['name'],
                        'format': format_name,
                        'count': count,
                        'format_display': format_display
                    })
    
    except (KeyboardInterrupt, EOFError):
        print("\n👋 Configuration cancelled.")
        return []
    except Exception as e:
        print(f"❌ Error with interactive configuration: {e}")
        print("💡 Falling back to manual input...")
        return get_video_counts_fallback(selected_niches)
    
    return video_plan

def get_video_counts_fallback(selected_niches):
    """Fallback method for getting video counts."""
    video_plan = []
    
    for niche in selected_niches:
        print(f"\n🎬 {niche['name'].upper()}")
        print(f"📝 {niche['description']}")
        print(f"📁 Available formats: {', '.join(niche['formats'])}")
        
        for format_name in niche['formats']:
            format_display = {
                'video': 'VideoHorizontal (16:9 landscape)',
                'short': 'VideoVertical (9:16 portrait)', 
                'splitShort': 'VideoSplitVertical (top image + bottom video)'
            }.get(format_name, format_name)
            
            while True:
                try:
                    count = input(f"  📹 How many {format_display} videos? (0 to skip): ").strip()
                    count = int(count)
                    
                    if count < 0:
                        print("❌ Please enter 0 or positive number")
                        continue
                    
                    if count > 0:
                        video_plan.append({
                            'niche': niche['name'],
                            'format': format_name,
                            'count': count,
                            'format_display': format_display
                        })
                    
                    break
                    
                except ValueError:
                    print("❌ Please enter a valid number")
    
    return video_plan

def confirm_plan(video_plan):
    """Display and confirm the video generation plan."""
    if not video_plan:
        print("\n⚠️ No videos selected for generation.")
        return False
    
    print(f"\n📋 VIDEO GENERATION PLAN")
    print("=" * 50)
    
    total_videos = 0
    for item in video_plan:
        print(f"🎬 {item['niche']} - {item['format_display']}: {item['count']} videos")
        total_videos += item['count']
    
    print(f"\n📊 Total videos to generate: {total_videos}")
    
    # Estimate time
    avg_time_per_video = 5  # minutes (rough estimate)
    estimated_time = total_videos * avg_time_per_video
    
    print(f"⏱️ Estimated time: ~{estimated_time} minutes")
    print()
    
    while True:
        confirm = input("👉 Proceed with this plan? (y/n): ").strip().lower()
        if confirm in ['y', 'yes']:
            return True
        elif confirm in ['n', 'no']:
            return False
        else:
            print("Please enter 'y' or 'n'")

def generate_videos(video_plan, auto_upload=False):
    """Generate videos according to the plan."""
    if not video_plan:
        return
    
    total_videos = sum(item['count'] for item in video_plan)
    current_video = 0
    
    print(f"\n🚀 Starting video generation...")
    print("=" * 50)
    
    start_time = time.time()
    
    for plan_item in video_plan:
        niche = plan_item['niche']
        format_name = plan_item['format']
        count = plan_item['count']
        format_display = plan_item['format_display']
        
        print(f"\n🎬 Generating {count} videos for {niche} ({format_display})")
        
        # Special handling for Reddit stories - generate one video per story
        if niche == 'reddit_stories':
            # For Reddit stories, generate content for each story index individually
            for story_index in range(count):
                current_video += 1
                
                print(f"\n📹 Video {current_video}/{total_videos}")
                print(f"🎯 Niche: {niche} (Story #{story_index})")
                print(f"📐 Format: {format_display}")
                print(f"⏱️ Progress: {current_video}/{total_videos}")
                
                try:
                    # Create args object for generate_and_render with story index
                    class Args:
                        def __init__(self):
                            self.upload = auto_upload
                            self.skip_content = False
                            self.skip_images = False
                            self.story_index = story_index
                    
                    args = Args()
                    
                    # Generate video with specific story index
                    success = generate_and_render_reddit_story(niche, format_name, args, story_index)
                    
                    if success:
                        print(f"✅ Reddit story video {current_video} completed successfully!")
                    else:
                        print(f"❌ Reddit story video {current_video} failed!")
                        
                except Exception as e:
                    print(f"❌ Error generating Reddit story video {current_video}: {e}")
                
                # Add delay between videos
                if current_video < total_videos:
                    print("⏳ Waiting 10 seconds before next video...")
                    time.sleep(10)
        else:
            # Standard handling for other niches
            for i in range(count):
                current_video += 1
                
                print(f"\n📹 Video {current_video}/{total_videos}")
                print(f"🎯 Niche: {niche}")
                print(f"📐 Format: {format_display}")
                print(f"⏱️ Progress: {current_video}/{total_videos}")
                
                try:
                    # Create args object for generate_and_render
                    class Args:
                        def __init__(self):
                            self.upload = auto_upload
                            self.skip_content = False
                            self.skip_images = False
                    
                    args = Args()
                    
                    # Generate video
                    success = generate_and_render(niche, format_name, args)
                    
                    if success:
                        print(f"✅ Video {current_video} completed successfully!")
                    else:
                        print(f"❌ Video {current_video} failed!")
                        
                except Exception as e:
                    print(f"❌ Error generating video {current_video}: {e}")
                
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
    print("🎬 VIDEO GENERATION LOOP")
    print("=" * 50)
    
    # Step 1: Select niches
    selected_niches = select_niches()
    if not selected_niches:
        print("👋 Goodbye!")
        return
    
    # Step 2: Get video counts for each format
    video_plan = get_video_counts(selected_niches)
    
    # Step 3: Confirm plan
    if not confirm_plan(video_plan):
        print("❌ Operation cancelled.")
        return
    
    # Step 4: Ask about auto-upload
    try:
        questions = [
            inquirer.Confirm('upload',
                           message="Auto-upload to YouTube after generation?",
                           default=False)
        ]
        
        answers = inquirer.prompt(questions)
        auto_upload = answers['upload'] if answers else False
        
    except (KeyboardInterrupt, EOFError):
        print("\n👋 Operation cancelled.")
        return
    except Exception as e:
        print(f"❌ Error with upload selection: {e}")
        # Fallback
        while True:
            upload_choice = input("📤 Auto-upload to YouTube? (y/n): ").strip().lower()
            if upload_choice in ['y', 'yes']:
                auto_upload = True
                break
            elif upload_choice in ['n', 'no']:
                auto_upload = False
                break
            else:
                print("Please enter 'y' or 'n'")
    
    # Step 5: Generate videos
    generate_videos(video_plan, auto_upload)

if __name__ == "__main__":
    main()