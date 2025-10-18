import os
import sys
import argparse
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generators.transcriber import main as transcribe_voice
from generators.gen_image import main as generate_images
from generators.gen_timing import main as generate_timing
from generators.gen_music import main as generate_music
from generators.video_renderer import render_video
from utils.logger_config import setup_logger

logger = setup_logger(__name__)

from utils.paths import ensure_directories_exist

def generate_and_render_from_voice(niche_name: str, video_format: str, args=None):
    """
    Generate video from an existing voice file.
    """
    try:
        # Ensure all required directories exist
        ensure_directories_exist()
        
        print("\n=== Starting video generation from existing voice ===")

        # 1. Transcribe voice to content
        print("\n=== Transcribing Voice to Content ===")
        transcribe_voice()

        # 2. Generate timing from existing voice
        print("\n=== Generating Timing ===")
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_timing()

        # 2. Generate image prompts (skip if skipping images)
        if not (args and args.skip_images):
            print("\n=== Generating Image Prompts ===")
            from generators.gen_image_prompts import main as generate_image_prompts
            sys.argv = [sys.argv[0], '--auto', niche_name]
            generate_image_prompts()
        else:
            print("\n⏭️ Skipping image prompt generation")

        # 3. Generate images (skip if requested)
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

        # 4. Generate background music
        print("\n=== Generating Background Music ===")
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_music()

        # 5. Generate thumbnail
        print("\n=== Generating Thumbnail ===")
        from generators.gen_thumbnail import main as generate_thumbnail
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_thumbnail()

        # 6. Render video in appropriate format
        print("\n=== Rendering Video ===")
        if video_format == "video":
            render_video(niche_name, "VideoHorizontal")
        elif video_format == "short":
            render_video(niche_name, "VideoVertical")
        elif video_format == "splitShort":
            render_video(niche_name, "VideoSplitVertical")

        # 7. Generate YouTube metadata
        print("\n=== Generating YouTube Metadata ===")
        from generators.gen_ytb_metadata import main as generate_ytb_metadata
        sys.argv = [sys.argv[0], '--auto', niche_name]
        generate_ytb_metadata()

        print(f"\n🎉 Video generation from voice complete for {niche_name}!")
        print(f"📺 Format: {video_format}")
        print(f"📁 Video saved to: remotion/public/ResultVideo/product.mp4")
        print(f"🖼️ Thumbnail saved to: remotion/public/generatedThumbnail/")

    except Exception as e:
        logger.error(f"Error in generation process: {e}")
        print(f"\nError: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate and render video content from an existing voice file.")
    parser.add_argument("--niche", required=True, help="Niche name (e.g., sleepy_trip, true_crime)")
    parser.add_argument("--format", choices=["video", "short", "splitShort"], default="video",
                        help="Format: video (horizontal), short (vertical), or splitShort (top image + bottom stock)")
    parser.add_argument("--skip-images", action="store_true", 
                        help="Skip image generation and use existing images")
    args = parser.parse_args()
    
    generate_and_render_from_voice(args.niche, args.format, args)
