import os
from pathlib import Path

def get_project_root() -> Path:
    """Get the absolute path to the project root directory."""
    return Path(__file__).resolve().parent.parent.parent

# Get absolute project root
PROJECT_ROOT = get_project_root()

# Base directories
PUBLIC_DIR = os.path.join(PROJECT_ROOT, "remotion", "public")  # Output to remotion/public directory
OUTPUT_DIR = PUBLIC_DIR  # No need for output subdirectory in Remotion structure

# Generator output directories (all absolute paths)
STORY_OUTPUT_DIR = os.path.join(PUBLIC_DIR, "generatedContent")
IMAGE_OUTPUT_DIR = os.path.join(PUBLIC_DIR, "generatedImage")
IMAGE_PROMPTS_OUTPUT_DIR = os.path.join(PUBLIC_DIR, "generatedPrompts")
THUMBNAIL_OUTPUT_DIR = os.path.join(PUBLIC_DIR, "generatedThumbnail")
VOICE_OUTPUT_DIR = os.path.join(PUBLIC_DIR, "generatedVoice")
METADATA_OUTPUT_DIR = os.path.join(PUBLIC_DIR, "metadata")
STOCK_VIDEO_DIR = os.path.join(PUBLIC_DIR, "generatedStockVideo")

# Add CONFIG_DIR path
CONFIG_DIR = os.path.join(PROJECT_ROOT, "config")

# Create all required directories
def ensure_directories_exist():
    """Create all required output directories if they don't exist."""
    directories = [
        STORY_OUTPUT_DIR,
        IMAGE_OUTPUT_DIR,
        IMAGE_PROMPTS_OUTPUT_DIR,
        THUMBNAIL_OUTPUT_DIR,
        VOICE_OUTPUT_DIR,
        METADATA_OUTPUT_DIR,
        STOCK_VIDEO_DIR
    ]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
def ensure_output_dirs():
    """Ensure all output directories exist."""
    directories = [
        OUTPUT_DIR,
        STORY_OUTPUT_DIR,
        IMAGE_OUTPUT_DIR,
        IMAGE_PROMPTS_OUTPUT_DIR,
        THUMBNAIL_OUTPUT_DIR,
        VOICE_OUTPUT_DIR,
        METADATA_OUTPUT_DIR,
        STOCK_VIDEO_DIR
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        
# Call this at import time to ensure directories exist
ensure_output_dirs()