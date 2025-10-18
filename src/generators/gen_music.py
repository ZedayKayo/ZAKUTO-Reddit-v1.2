#!/usr/bin/env python3
import argparse
import os
import random
from pathlib import Path
import wave
from typing import List, Optional
import numpy as np
from pydub import AudioSegment
import json
import sys

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.config import load_config
from utils.niche_loader import NicheLoader
from utils.logger_config import setup_logger
from utils.paths import get_project_root, PUBLIC_DIR

logger = setup_logger('gen_music')

# Initialize the niche loader
niche_loader = NicheLoader()

def get_audio_duration(file_path: str) -> float:
    """Get the duration of an audio file in seconds."""
    try:
        audio = AudioSegment.from_file(file_path)
        duration = len(audio) / 1000.0  # Convert milliseconds to seconds
        if duration is None or duration <= 0:
            logger.error(f"Invalid duration for file {file_path}: {duration}")
            return 0.0
        return duration
    except Exception as e:
        logger.error(f"Error getting duration for {file_path}: {str(e)}")
        return 0.0

def load_total_video_duration() -> float:
    """Read total video duration from timing.json to match background assets."""
    timing_path = Path(PUBLIC_DIR) / 'metadata' / 'timing.json'
    if not timing_path.exists():
        raise FileNotFoundError(f"timing.json not found at {timing_path}")
    import json
    with open(timing_path, 'r', encoding='utf-8') as f:
        d = json.load(f)
    
    duration = d.get('totalDuration', 0)
    if duration is None:
        logger.error("totalDuration is None in timing.json")
        return 0.0
    
    try:
        return float(duration)
    except (ValueError, TypeError) as e:
        logger.error(f"Cannot convert totalDuration to float: {duration}, error: {e}")
        return 0.0

def get_music_files(niche_name: str) -> List[Path]:
    """Get list of music files from the niche's music directory."""
    project_root = get_project_root()
    config = load_config()
    niche_config = niche_loader.get_niche(niche_name)
    
    # Debug logging
    logger.info(f"Project root: {project_root}")
    logger.info(f"Niche config: {json.dumps(niche_config, indent=2) if niche_config else None}")
    
    if not niche_config:
        raise ValueError(f"No configuration found for niche: {niche_name}")
    
    # Get music folder from niche config
    if 'media' not in niche_config:
        logger.error("No 'media' section in niche config")
        return []
        
    music_folder = niche_config['media'].get('music_folder', '')
    if not music_folder:
        logger.warning("No music_folder specified in niche config media section")
        return []
    
    logger.info(f"Found music_folder in config: {music_folder}")
    
    # Get full path to music folder
    music_path = project_root / 'config' / 'music' / music_folder
    logger.info(f"Looking for music files in: {music_path}")
    
    # Try alternative paths if the first one doesn't exist
    if not music_path.exists():
        alt_music_path = music_path.parent / music_folder.replace('config/music/', '')
        logger.info(f"First path not found, trying: {alt_music_path}")
        if alt_music_path.exists():
            music_path = alt_music_path
            logger.info(f"Found music folder at alternate path: {music_path}")
        else:
            raise FileNotFoundError(
                f"Music folder not found at either:\n"
                f"1. {music_path}\n"
                f"2. {alt_music_path}\n"
                f"Please check that the folder exists and contains music files."
            )
    
    # Get all audio files
    music_files = []
    supported_formats = ['.mp3', '.wav', '.m4a']
    for ext in supported_formats:
        found_files = list(music_path.glob(f'*{ext}'))
        music_files.extend(found_files)
        if found_files:
            logger.info(f"Found {len(found_files)} {ext} files")
            
    if not music_files:
        logger.error(f"No supported audio files found in {music_path}")
        logger.info(f"Supported formats are: {', '.join(supported_formats)}")
        return []
    
    if not music_files:
        logger.warning(f"No music files found in {music_path}")
        return []
    
    return music_files

def process_music(input_files: List[Path], target_duration: float, niche_config: dict) -> AudioSegment:
    """Process music files to match target duration and apply niche-specific settings."""
    if not input_files:
        raise ValueError("No input files provided")
    
    # Get music configuration
    music_config = niche_config.get('media', {}).get('music_config', {})
    volume_db = -20 * (1 - music_config.get('volume', 0.3))  # Convert 0-1 range to dB
    
    # Randomly shuffle the input files
    random.shuffle(input_files)
    
    # Load the first file
    combined_audio = AudioSegment.from_file(str(input_files[0]))
    combined_audio = combined_audio + volume_db  # Apply volume adjustment
    current_duration = len(combined_audio) / 1000.0  # Convert to seconds
    
    if current_duration is None or current_duration <= 0:
        raise ValueError(f"Invalid duration from first audio file: {current_duration}")
    
    file_index = 1
    
    # If we need more duration and have more files, keep adding them
    while current_duration < target_duration and file_index < len(input_files):
        next_audio = AudioSegment.from_file(str(input_files[file_index]))
        combined_audio = combined_audio.append(next_audio, crossfade=1000)  # 1-second crossfade
        current_duration = len(combined_audio) / 1000.0
        file_index += 1
    
    # If we still need more duration, loop the audio
    if current_duration < target_duration:
        loops_needed = int(target_duration / current_duration) + 1
        combined_audio = combined_audio * loops_needed
    
    # Trim to exact duration
    target_ms = int(target_duration * 1000)
    final_audio = combined_audio[:target_ms]
    
    # Add fade in/out based on niche config
    music_config = niche_config.get('media', {}).get('music_config', {})
    fade_in_seconds = music_config.get('fadeIn', 2.0)
    fade_out_seconds = music_config.get('fadeOut', 2.0)
    
    # Only apply fades if they are greater than 0
    if fade_in_seconds > 0:
        fade_in_ms = int(fade_in_seconds * 1000)
        final_audio = final_audio.fade_in(fade_in_ms)
    
    if fade_out_seconds > 0:
        fade_out_ms = int(fade_out_seconds * 1000)
        final_audio = final_audio.fade_out(fade_out_ms)
    
    return final_audio

def save_music(audio: AudioSegment, niche_name: str):
    """Save the processed music file."""
    project_root = get_project_root()
    # Try both possible output directories
    output_dir = project_root / 'remotion' / 'public' / 'generatedVoice'
    if not output_dir.parent.exists():
        output_dir = project_root / 'remotion' / 'public' / 'generatedVoice'
    
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / 'background_music.wav'
    audio.export(str(output_path), format='wav')
    logger.info(f"Saved processed music to {output_path}")

def generate_music(niche_name: str, auto: bool = False):
    """Main function to generate background music."""
    logger.info(f"Generating music for niche: {niche_name}")
    
    # Get niche configuration
    niche_config = niche_loader.get_niche(niche_name)
    if not niche_config:
        logger.error(f"No configuration found for niche: {niche_name}")
        return
    
    # Get total video duration from timing
    total_duration = load_total_video_duration()
    if total_duration <= 0:
        logger.error("Could not read totalDuration from timing.json")
        return
    
    # Get available music files
    music_files = get_music_files(niche_name)
    if not music_files:
        logger.error("No music files available")
        return
    
    # Process music to match voice duration
    try:
        processed_music = process_music(music_files, total_duration, niche_config)
        save_music(processed_music, niche_name)
        logger.info("Music generation completed successfully")
    except Exception as e:
        logger.error(f"Error processing music: {str(e)}")
        raise

def main():
    parser = argparse.ArgumentParser(description='Generate background music for video')
    parser.add_argument('--auto', action='store_true', help='Run in automatic mode')
    parser.add_argument('niche', type=str, help='Niche name')
    args = parser.parse_args()
    
    try:
        generate_music(args.niche, args.auto)
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise

if __name__ == '__main__':
    main()