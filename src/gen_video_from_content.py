#!/usr/bin/env python3
"""
Generate video from existing/customized content.
Skips content generation and uses existing files in remotion/public/generatedContent/
"""

import os
import sys
import argparse
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generators.gen_image import main as generate_images
from generators.gen_voice import main as generate_voice
from generators.gen_timing import main as generate_timing
from generators.gen_music import main as generate_music
from generators.video_renderer import render_video
from utils.logger_config import setup_logger

logger = setup_logger(__name__)

from utils.paths import ensure_directories_exist

def check_existing_content(niche_name: str):
    """Check if content files exist."""
    remotion_dir = Path(__file__).parent.parent / "remotion"
    content_dir = remotion_dir / "public" / "generatedContent"
    
    content_file = content_dir / "generated_content.json"
    
    if not content_file.exists():
        print(f"❌ Content file not found: {content_file}")
        print(f"💡 Please ensure you have generated_content.json with your custom content")
        return False
    
    print(f"✅ Found existing content: {content_file}")
    return True

def generate_from_existing_content(niche_name: str, video_format: str, args=None):
    """
    Generate video using existing content files.
    """
    try:
        # Ensure all required directories exist
        ensure_directories_exist()
        
        # Check if content exists
        if not check_existing_content(niche_name):
            print("❌ Cannot proceed without existing content")
            return False
        
        print(f"\n🎬 Generating video from existing content...")
        print(f"🎯 Niche: {niche_name}")
        print(f"📐 Format: {video_format}")
        print("=" * 50)
        
        # 1. Generate image prompts (skip if requested)
        if not (args and args.skip_images):
            print("\n=== Generating Image Prompts ===")
            from generators.gen_image_prompts import main as generate_image_prompts
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_image_prompts()
        else:
            print("\n⏭️ Skipping image prompt generation")

        # 2. Generate images (skip if requested)
        if not (args and args.skip_images):
            print("\n=== Generating Images ===")
            images_format = 'short' if video_format == 'short' else 'video'
            sys.argv = [sys.argv[0], '--auto', niche_name, '--format', images_format]
            # For splitShort, override dimensions to 1080x960 (top half)
            if video_format == 'splitShort':
                sys.argv += ['--width', '1080', '--height', '960']
            generate_images()
        else:
            print("\n⏭️ Skipping image generation (using existing)")

        # 3. Generate voice (skip if requested)
        if not (args and args.skip_voice):
            print("\n=== Generating Voice ===")
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_voice()
        else:
            print("\n⏭️ Skipping voice generation (using existing)")

        # 4. Generate timing (skip if requested)
        if not (args and args.skip_timing):
            print("\n=== Generating Timing ===")
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_timing()
        else:
            print("\n⏭️ Skipping timing generation (using existing)")

        # 5. Generate background music (skip if requested)
        if not (args and args.skip_music):
            print("\n=== Generating Background Music ===")
            from generators.gen_music import main as generate_music
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_music()
        else:
            print("\n⏭️ Skipping music generation (using existing)")

        # 6. Generate thumbnail (skip if requested)
        if not (args and args.skip_thumbnail):
            print("\n=== Generating Thumbnail ===")
            from generators.gen_thumbnail import main as generate_thumbnail
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_thumbnail()
        else:
            print("\n⏭️ Skipping thumbnail generation (using existing)")

        # 7. Render video in appropriate format
        print("\n=== Rendering Video ===")
        if video_format == "video":
            render_video(niche_name, "VideoHorizontal")
        elif video_format == "short":
            render_video(niche_name, "VideoVertical")
        elif video_format == "splitShort":
            render_video(niche_name, "VideoSplitVertical")

        # 8. Generate YouTube metadata (skip if requested)
        if not (args and args.skip_metadata):
            print("\n=== Generating YouTube Metadata ===")
            from generators.gen_ytb_metadata import main as generate_ytb_metadata
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_ytb_metadata()
        else:
            print("\n⏭️ Skipping metadata generation (using existing)")

        # 9. Optional: Auto-upload to YouTube
        if args and args.upload:
            print("\n=== Uploading to YouTube ===")
            from generators.ytb_uploader import main as upload_video
            sys.argv = [sys.argv[0], '--niche', niche_name]
            upload_video()
            print("✅ Video successfully uploaded to YouTube!")
        
        print(f"\n🎉 Video generation complete for {niche_name}!")
        print(f"📺 Format: {video_format}")
        print(f"📁 Video saved to: remotion/public/ResultVideo/product.mp4")
        print(f"🖼️ Thumbnail saved to: remotion/public/generatedThumbnail/")
        return True

    except Exception as e:
        logger.error(f"Error in generation process: {e}")
        print(f"\n❌ Error: {e}")
        return False

def show_content_help():
    """Show help for content file format."""
    print("\n📝 CONTENT FILE FORMAT")
    print("=" * 50)
    print("Your content should be in: remotion/public/generatedContent/generated_content.json")
    print()
    print("Required JSON structure:")
    print('''{
  "intro": "Your compelling opening line (10-15 words)",
  "content": "Your main story content here...", 
  "outro": "Your call-to-action (10-20 words)"
}''')
    print()
    print("💡 Tips:")
    print("• Edit the content file manually for full control")
    print("• Use proper JSON formatting")
    print("• Keep intro short and compelling")
    print("• Make outro engaging for audience interaction")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate video from existing content")
    parser.add_argument("--niche", required=True, help="Niche name (e.g., sleepy_trip, true_crime)")
    parser.add_argument("--format", choices=["video", "short", "splitShort"], default="video",
                        help="Format: video (horizontal), short (vertical), or splitShort (top image + bottom video)")
    
    # Skip options for faster iterations
    parser.add_argument("--skip-images", action="store_true",
                        help="Skip image generation and use existing images")
    parser.add_argument("--skip-voice", action="store_true",
                        help="Skip voice generation and use existing audio")
    parser.add_argument("--skip-timing", action="store_true",
                        help="Skip timing generation and use existing timing")
    parser.add_argument("--skip-music", action="store_true",
                        help="Skip music generation and use existing music")
    parser.add_argument("--skip-thumbnail", action="store_true",
                        help="Skip thumbnail generation and use existing thumbnail")
    parser.add_argument("--skip-metadata", action="store_true",
                        help="Skip metadata generation and use existing metadata")
    
    parser.add_argument("--upload", action="store_true", 
                        help="Automatically upload to YouTube after rendering")
    
    parser.add_argument("--help-content", action="store_true",
                        help="Show help for content file format")
    
    args = parser.parse_args()
    
    if args.help_content:
        show_content_help()
    else:
        generate_from_existing_content(args.niche, args.format, args)