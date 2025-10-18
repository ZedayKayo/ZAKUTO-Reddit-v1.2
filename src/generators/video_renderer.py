import os
import sys
import subprocess
import json
from pathlib import Path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import PUBLIC_DIR, PROJECT_ROOT, OUTPUT_DIR

logger = setup_logger(__name__)

def determine_video_format(timing_file):
    """
    Determine if the video should be vertical or horizontal based on timing data.
    Returns 'vertical' or 'horizontal'.
    """
    try:
        with open(timing_file, 'r') as f:
            timing_data = json.load(f)
            # Check if video format is specified in timing data
            if 'format' in timing_data:
                return timing_data['format']
            # Default to horizontal if not specified
            return 'horizontal'
    except Exception as e:
        logger.warning(f"Error reading timing file format: {e}")
        return 'horizontal'

def calculate_frames(timing_path: str) -> tuple[int, int]:
    """
    Calculate frame range for Remotion video rendering.
    Returns tuple of (start_frame, end_frame).
    """
    with open(timing_path, 'r') as f:
        timing_data = json.load(f)
    
    # Get total duration in seconds
    total_duration = timing_data.get('totalDuration', 0)
    
    # Convert to frames (30fps)
    fps = 30
    # Round down to nearest frame to match Remotion's calculation
    total_frames = int(total_duration * fps)
    
    # Remotion's valid frame range is 0 to (total_frames - 1)
    start_frame = 0
    end_frame = total_frames - 1
    
    logger.info(f"Video duration: {total_duration}s, frames: {total_frames}, range: {start_frame}-{end_frame}")
    return start_frame, end_frame

def render_video(niche_name: str, composition_id: str):
    """Render video with specified composition."""
    logger.info(f"Rendering {composition_id} for niche: {niche_name}")
    
    # Get timing data and calculate frame range
    timing_path = os.path.join(PUBLIC_DIR, "metadata", "timing.json")
    start_frame, end_frame = calculate_frames(timing_path)
    frames_arg = f"--frames={start_frame}-{end_frame}"
    
    # Create ResultVideo directory if it doesn't exist
    result_video_dir = os.path.join(PUBLIC_DIR, "ResultVideo")
    os.makedirs(result_video_dir, exist_ok=True)
    
    # Save all videos as product.mp4 in public/ResultVideo/
    output_path = os.path.join(result_video_dir, "product.mp4")
    
    cmd = [
        "npm", "run", "render", "--",
        composition_id,  # Use specified composition ID
        frames_arg,
        "--props", json.dumps({"nicheName": niche_name}),
        "--output", output_path,
        "--codec", "h264"
    ]

    try:
        # Change to remotion directory
        remotion_dir = os.path.join(PROJECT_ROOT, "remotion")
        
        # Find npm executable
        npm_paths = [
            r"C:\Program Files\nodejs\npm.cmd",
            r"C:\Program Files (x86)\nodejs\npm.cmd",
            os.path.expanduser("~\\AppData\\Roaming\\npm\\npm.cmd"),
            "npm.cmd",  # Try npm.cmd in PATH
            "npm"       # Try npm in PATH
        ]
        
        npm_exe = None
        for path in npm_paths:
            if os.path.exists(path):
                npm_exe = path
                break
        
        if not npm_exe:
            # Try to find npm using subprocess
            try:
                result = subprocess.run(["where", "npm"], capture_output=True, text=True, shell=True)
                if result.returncode == 0 and result.stdout.strip():
                    npm_exe = result.stdout.strip().split('\n')[0]
                    logger.info(f"Found npm at: {npm_exe}")
                else:
                    raise FileNotFoundError("npm not found. Please make sure Node.js is installed and in PATH")
            except Exception as e:
                logger.error(f"Error finding npm: {e}")
                raise FileNotFoundError("npm not found. Please make sure Node.js is installed and in PATH")
            
        # Install dependencies if needed
        logger.info("Installing dependencies...")
        subprocess.run([npm_exe, "install"], cwd=remotion_dir, check=True)
        
        # Build the video using Remotion
        logger.info("Rendering video...")
        # Update the command to use the found npm executable
        cmd[0] = npm_exe
        subprocess.run(cmd, cwd=remotion_dir, check=True)
        
        logger.info(f"Video rendered successfully! Output: {output_path}")
        return output_path
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Error in video rendering command: {e}")
        raise
    except Exception as e:
        logger.error(f"Error in video rendering: {e}")
        raise

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Render video using Remotion")
    parser.add_argument("--niche", required=True, help="Niche name (e.g., sleepy_trip, true_crime)")
    parser.add_argument("--format", choices=['horizontal', 'vertical'], help="Force video format (horizontal or vertical)")
    args = parser.parse_args()
    
    try:
        output_file = render_video(args.niche, args.format)
        print(f"\nVideo rendered successfully! Output: {output_file}")
    except Exception as e:
        print(f"\nError: {e}")
        raise
