import soundfile as sf
from kokoro_onnx import Kokoro
import random
import onnxruntime as ort
import os
import pysbd
import numpy as np
import re
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Tuple, Dict

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger
from utils.paths import VOICE_OUTPUT_DIR, STORY_OUTPUT_DIR

# Set up logger
logger = setup_logger(__name__)

def generate_voice(content: str, title: str, voice_options: List[str], voice_config: dict, story_id: str) -> str:
    """
    Generate voice narration for the story content using Kokoro TTS.
    
    Args:
        content: The story content to narrate
        title: The story title
        voice_options: List of available voice options for this niche
        voice_config: Voice configuration (speed, pitch, volume)
        story_id: ID of the story for organizing outputs
    
    Returns:
        Path to the generated voice file
    """
    try:
        # Create output directory
        output_dir = os.path.join(VOICE_OUTPUT_DIR, story_id)
        os.makedirs(output_dir, exist_ok=True)
        
        # Output path for final voice file
        output_path = os.path.join(output_dir, "narration.wav")
        
        # Model paths
        model_path = os.path.join(os.path.dirname(src_dir), "models", "kokoro-v1.0.onnx")
        voices_path = os.path.join(os.path.dirname(src_dir), "models", "voices-v1.0.bin")
        
        # Verify model files exist
        if not os.path.exists(model_path) or not os.path.exists(voices_path):
            raise FileNotFoundError("Kokoro model files not found in the models directory")
        
        # If already generated, return existing file
        if os.path.exists(output_path):
            logger.info(f"Using existing voice file: {output_path}")
            return output_path
            
        # Initialize Kokoro TTS with model and voices paths
        kokoro = Kokoro(model_path=model_path, voices_path=voices_path)
        
        # Select random voice from options
        voice_id = random.choice(voice_options)
        
        # Split content into manageable scenes
        scenes = split_into_scenes(f"{title}. {content}")
        scene_audios = []
        
        # Generate audio for each scene
        for i, scene_text in enumerate(scenes):
            logger.info(f"Generating voice for scene {i+1}/{len(scenes)}")
            
            # Generate audio using Kokoro
            audio = kokoro.synthesize(
                text=scene_text,
                voice=voice_id,
                speed=voice_config.get('speed', 1.0),
                pitch=voice_config.get('pitch', 1.0),
                volume=voice_config.get('volume', 1.0)
            )
            
            scene_audios.append(audio)
            
        # Concatenate all scene audios
        final_audio = np.concatenate(scene_audios)
        
        # Save the final audio file
        sf.write(output_path, final_audio, kokoro.sample_rate)
        logger.info(f"Voice generation complete: {output_path}")

        # Load gender from content file
        content_file = os.path.join(STORY_OUTPUT_DIR, "generated_content.json")
        gender = None
        try:
            if os.path.exists(content_file):
                with open(content_file, 'r', encoding='utf-8') as f:
                    content_data = json.load(f)
                    gender = content_data.get('gender')
        except Exception as e:
            logger.warning(f"Could not load gender from content: {e}")

        # Save voice metadata
        metadata_path = os.path.join(VOICE_OUTPUT_DIR, "voice_metadata.json")
        voice_metadata = {
            "voice_id": voice_id,
            "gender": gender,
            "timestamp": datetime.now().isoformat(),
            "config": voice_config
        }
        try:
            os.makedirs(os.path.dirname(metadata_path), exist_ok=True)
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(voice_metadata, f, indent=2)
            logger.info(f"Voice metadata saved: {metadata_path}")
        except Exception as e:
            logger.warning(f"Could not save voice metadata: {e}")
        
        return output_path
        
    except Exception as e:
        logger.error(f"Error generating voice: {e}")
        raise

def clear_voice_output_dir():
    """
    Remove previously generated voice files to avoid mismatches.
    Keeps non-scene assets (e.g., background_music.wav).
    """
    try:
        if not os.path.exists(VOICE_OUTPUT_DIR):
            return
        for filename in os.listdir(VOICE_OUTPUT_DIR):
            # Remove only scene wavs and the aggregated text file
            if filename.startswith("scene_") and filename.endswith(".wav"):
                try:
                    os.remove(os.path.join(VOICE_OUTPUT_DIR, filename))
                except Exception:
                    pass
            if filename == "generated_voice.txt":
                try:
                    os.remove(os.path.join(VOICE_OUTPUT_DIR, filename))
                except Exception:
                    pass
    except Exception:
        # Non-fatal – continue even if cleanup fails
        pass

def split_into_scenes(text: str) -> List[str]:
    """
    Split text into scenes based on sentence boundaries.
    
    Args:
        text: The text to split into scenes
        
    Returns:
        List of strings, each representing a scene's text
    """
    # Use pysbd for better sentence boundary detection
    seg = pysbd.Segmenter(language="en", clean=False)
    
    # Split into sentences and remove empty ones
    sentences = [s.strip() for s in seg.segment(text) if s.strip()]
    
    return sentences

from utils.paths import VOICE_OUTPUT_DIR, STORY_OUTPUT_DIR, IMAGE_PROMPTS_OUTPUT_DIR
from utils.prompt_loader import PromptLoader
from utils.niche_loader import NicheLoader
from utils.audio_processing import process_audio
from utils.content_loader import get_full_content_text

# -------------------------
# Helper to get GPU providers
# -------------------------
def get_onnx_providers():
    providers = ort.get_available_providers()
    print("Detected ONNX providers:", providers)
    if "DmlExecutionProvider" in providers:
        print("Using DirectML GPU if available")
        return ["DmlExecutionProvider", "CPUExecutionProvider"]
    elif "CUDAExecutionProvider" in providers:
        print("Using CUDA GPU if available")
        return ["CUDAExecutionProvider", "CPUExecutionProvider"]
    print("No GPU detected, using CPU")
    return ["CPUExecutionProvider"]

# -------------------------
# Load Kokoro model
# -------------------------
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))  # Go up two levels to reach project root
print("Current directory:", current_dir)
print("Project root:", project_root)

kokoro_model_path = os.path.join(project_root, "models", "kokoro-v1.0.onnx")
voices_file_path = os.path.join(project_root, "models", "voices-v1.0.bin")

print("\nChecking model files:")
if os.path.exists(kokoro_model_path):
    print(f"✓ Found ONNX model: {kokoro_model_path}")
    print(f"  Size: {os.path.getsize(kokoro_model_path) / (1024*1024):.1f} MB")
else:
    print(f"✗ Missing ONNX model: {kokoro_model_path}")

if os.path.exists(voices_file_path):
    print(f"✓ Found voices file: {voices_file_path}")
    print(f"  Size: {os.path.getsize(voices_file_path) / (1024*1024):.1f} MB")
else:
    print(f"✗ Missing voices file: {voices_file_path}")

print("Loading Kokoro TTS model...")
kokoro = Kokoro(kokoro_model_path, voices_file_path)
print("Kokoro model loaded successfully")

print("Available voices:", list(kokoro.voices.keys()))
print("ONNX Runtime providers detected:", get_onnx_providers())

# -------------------------
# Allowed voices
# -------------------------
available_voices = list(kokoro.voices.keys())

def get_voice_for_niche(niche_name: str, niche_loader: NicheLoader, gender: str = None) -> Optional[str]:
    """
    Get a voice from the niche's preferred voices, optionally filtered by gender.
    
    Args:
        niche_name: Name of the niche configuration
        niche_loader: NicheLoader instance
        gender: 'male' or 'female' to select from gender-specific voices
        
    Returns:
        Voice ID string or None if no valid voice found
    """
    print(f"\nSelecting voice for niche: {niche_name}")
    if not gender:
        print("No gender specified, will attempt to load from content")
    if niche_loader:
        config = niche_loader.get_niche(niche_name)
        print(f"\nLoaded niche config: {config}")
        if config and 'media' in config and 'voices' in config['media']:
            voices = config['media']['voices']
            print(f"Found voices in niche config: {voices}")
            
            # Handle gender-specific voice configuration
            if isinstance(voices, dict) and ('male' in voices or 'female' in voices):
                valid_voices = []
                
                # Get appropriate voice list based on gender
                if gender and gender.lower() in voices:
                    # Filter gender-specific voices
                    gender_voices = voices[gender.lower()]
                    valid_voices = [v for v in gender_voices if v in available_voices]
                    print(f"Using gender-specific voices for {gender}")
                    print(f"Available {gender} voices: {gender_voices}")
                    print(f"Valid {gender} voices: {valid_voices}")
                
                # If no valid gender-specific voices, use all available voices
                if not valid_voices:
                    print("No valid gender-specific voices found, falling back to all voices")
                    all_voices = []
                    if 'male' in voices:
                        all_voices.extend(voices['male'])
                    if 'female' in voices:
                        all_voices.extend(voices['female'])
                    valid_voices = [v for v in all_voices if v in available_voices]
                    print(f"Combined available voices: {all_voices}")
                    print(f"Valid voices: {valid_voices}")
                
                if valid_voices:
                    selected = random.choice(valid_voices)
                    print(f"Selected voice: {selected}")
                    return selected
            
            # Fallback for old format where voices is a list
            elif isinstance(voices, list):
                valid_voices = [v for v in voices if v in available_voices]
                if valid_voices:
                    selected = random.choice(valid_voices)
                    print(f"Selected voice from legacy format: {selected}")
                    return selected
                return selected
            print(f"Warning: No configured voices available for niche '{niche_name}'. Using random voice.")
    return None

# -------------------------
# Clean story text
# -------------------------
def extract_story_text(text: str) -> str:
    """
    Remove all metadata, bracketed text, emojis, image labels, and titles.
    Keeps only the story narration with natural flow and proper sentence structure.
    """
    print("Extracting story text from raw input...")
    lines = text.splitlines()
    story_lines = []

    for line in lines:
        # Skip empty lines
        if not line.strip():
            continue

        # Skip metadata lines and headers
        if re.match(r"^Image:|^Text:|^#+\s.*|\[.*?\]:|^>|^\d+\.", line):
            print(f"Skipping metadata line: {line[:50]}...")
            continue

        # Remove bracketed content (sounds, notes, etc)
        clean_line = re.sub(r"\[.*?\]", "", line)
        
        # Remove emojis and extended unicode characters
        clean_line = re.sub(r"[\U0001F300-\U0001F9FF\U0001F600-\U0001F64F\U0001F680-\U0001F6FF\u2600-\u26FF\u2700-\u27BF]", "", clean_line)
        
        # Remove markdown formatting
        # Asterisks for emphasis
        clean_line = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', clean_line)
        clean_line = clean_line.replace('*', '')
        # Underscores for emphasis
        clean_line = re.sub(r'_{1,3}([^_]+)_{1,3}', r'\1', clean_line)
        clean_line = clean_line.replace('_', ' ')
        # Strikethrough
        clean_line = re.sub(r'~~([^~]+)~~', r'\1', clean_line)
        # Superscript
        clean_line = re.sub(r'\^([^\s]+)', r'\1', clean_line)
        
        # Remove URLs
        clean_line = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', clean_line)
        
        # Convert common HTML entities
        clean_line = clean_line.replace('&amp;', 'and')
        clean_line = clean_line.replace('&lt;', 'less than')
        clean_line = clean_line.replace('&gt;', 'greater than')
        clean_line = clean_line.replace('&quot;', '"')
        clean_line = clean_line.replace('&apos;', "'")
        
        # Normalize multiple punctuation
        clean_line = re.sub(r'\.{3,}', '...', clean_line)  # ellipsis
        clean_line = re.sub(r'!{2,}', '!', clean_line)     # multiple exclamation
        clean_line = re.sub(r'\?{2,}', '?', clean_line)    # multiple question marks
        
        # Remove leading/trailing whitespace and normalize spaces
        clean_line = ' '.join(clean_line.split())

        # Add the cleaned line if it's not empty
        if clean_line:
            story_lines.append(clean_line)

    print(f"Extracted {len(story_lines)} story lines")
    
    # Join lines with proper spacing - preserve natural sentence flow
    # Check if lines end with sentence-ending punctuation
    result_text = []
    for i, line in enumerate(story_lines):
        if i == 0:
            result_text.append(line)
        else:
            # If previous line doesn't end with sentence punctuation, add space
            # If it does end with punctuation, add natural pause
            prev_line = story_lines[i-1]
            if prev_line.endswith(('.', '!', '?', '...')):
                result_text.append(' ' + line)  # Natural continuation after sentence
            else:
                result_text.append(' ' + line)  # Space continuation for incomplete thoughts
    
    final_text = ''.join(result_text)
    
    # Ensure clean text flow - remove double spaces and normalize punctuation
    final_text = re.sub(r'\s+', ' ', final_text).strip()
    
    return final_text

# -------------------------
# Generate voice function
# -------------------------
def load_voice_config(niche_name: str = None) -> dict:
    """Load voice configuration from niche settings."""
    default_config = {"speed": 1.0, "pitch": 1.0, "volume": 1.0}
    if not niche_name:
        return default_config
    
    try:
        config_path = Path(__file__).resolve().parent.parent.parent / 'config' / 'niches' / f'{niche_name}.json'
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            voice_config = config.get('media', {}).get('voice_config', {})
            return {
                "speed": float(voice_config.get('speed', 1.0)),
                "pitch": float(voice_config.get('pitch', 1.0)),
                "volume": float(voice_config.get('volume', 1.0))
            }
    except Exception as e:
        print(f"Warning: Could not load voice config: {e}")
        return default_config

def generate_voice_for_content(
    text: str,
    voice: str = None,
    niche_name: str = None,
    gender: str = None
) -> Tuple[str, float]:
    """
    Generates a single .wav file for the entire content using Kokoro TTS.
    
    Args:
        text: The full text to convert to speech
        voice: The voice to use (will be randomly selected if None)
        niche_name: Niche name for voice configuration
        gender: The gender of the narrator/protagonist ('male' or 'female')
    
    Returns:
        Tuple of (output_path, duration)
    """
    # Load voice configuration from niche
    voice_config = load_voice_config(niche_name)
    
    # Try to load gender from generated content if not provided
    if gender is None and os.path.exists(os.path.join(VOICE_OUTPUT_DIR, "..", "content", "generated_content.json")):
        try:
            with open(os.path.join(VOICE_OUTPUT_DIR, "..", "content", "generated_content.json"), 'r', encoding='utf-8') as f:
                content_data = json.load(f)
                gender = content_data.get('gender', None)
                print(f"Loaded gender from content: {gender}")
        except Exception as e:
            print(f"Warning: Could not load gender from content file: {e}")
    
    # Create single output filename
    output_filename = "generated_voice.wav"
    output_path = os.path.join(VOICE_OUTPUT_DIR, output_filename)

    print("Starting voice generation...")
    if voice is None:
        if niche_name and gender:
            # Try to get gender-specific voice from niche config
            niche_loader = NicheLoader()
            voice = get_voice_for_niche(niche_name, niche_loader, gender)
            if voice:
                print(f"Selected {gender} voice from niche config: {voice}")
        
        # Fallback to random selection if no voice found
        if voice is None:
            voice = random.choice(available_voices)
            print(f"No specific voice found, randomly selected: {voice}")

    if voice not in kokoro.voices:
        raise ValueError(f"Voice '{voice}' not found. Available voices: {list(kokoro.voices.keys())}")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    print(f"Output directory ensured: {os.path.dirname(output_path)}")

    # Clean text
    clean_text = extract_story_text(text)
    print(f"Generating audio for full content: '{clean_text[:100]}...'")

    try:
        # Generate audio for the entire content as one piece
        samples, sample_rate = kokoro.create(
            text=clean_text,
            voice=voice,
            speed=voice_config["speed"],
            lang="en-us"
        )
        
        # Apply pitch and volume adjustments
        if voice_config["pitch"] != 1.0 or voice_config["volume"] != 1.0:
            samples = process_audio(
                samples,
                pitch_factor=voice_config["pitch"],
                volume_factor=voice_config["volume"]
            )
        
        print(f"Saving generated audio to {output_path}...")
        sf.write(output_path, samples, sample_rate)
        
        duration = len(samples) / sample_rate
        print(f"Voice '{voice}' successfully generated and saved. Duration: {duration:.2f}s")
        return output_path, duration
        
    except Exception as e:
        print(f"Error generating voice: {e}")
        raise

def get_text_from_source(
    args,
    prompt_loader: PromptLoader,
    niche_loader: Optional[NicheLoader] = None
) -> tuple[Optional[str], Optional[str]]:
    """
    Get text content from various sources based on arguments and mode.
    Returns tuple of (text, base_filename).
    """
    text = None
    base_filename = None

    if args.auto:
        # In auto mode, prioritize generated content over image prompts
        content_file = os.path.join(STORY_OUTPUT_DIR, "generated_content.txt")
        json_file = os.path.join(STORY_OUTPUT_DIR, "generated_content.json")
        
        # Try to load from JSON format first (new structure)
        if os.path.exists(json_file):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    content_data = json.load(f)
                
                # Combine intro, content, and outro
                text_parts = []
                if content_data.get('intro'):
                    text_parts.append(content_data['intro'])
                if content_data.get('content'):
                    text_parts.append(content_data['content'])
                if content_data.get('outro'):
                    text_parts.append(content_data['outro'])
                
                text = "\n\n".join(text_parts)
                
                if text.strip():
                    base_filename = "generated_voice"
                    print("Loading content from JSON format (intro + content + outro)")
                else:
                    print("Generated content JSON is empty, trying other sources")
                    text = None
            except Exception as e:
                print(f"Error reading JSON content file: {e}, trying other sources")
                text = None
        
        # Try generated_content.txt if JSON didn't work
        elif os.path.exists(content_file):
            try:
                with open(content_file, 'r', encoding='utf-8') as f:
                    text = f.read()
                    if text.strip():
                        base_filename = "generated_voice"
                        print("Loading content from generated_content.txt")
                    else:
                        print("Generated content txt is empty, trying image prompts")
                        text = None
            except Exception as e:
                print(f"Error reading generated content file: {e}, trying image prompts")
                text = None
        else:
            text = None
        
        # Fall back to image prompts if no generated content
        if not text:
            image_prompts_file = os.path.join(IMAGE_PROMPTS_OUTPUT_DIR, "generated_prompts_for_images.json")
            
            if os.path.exists(image_prompts_file):
                try:
                    with open(image_prompts_file, 'r', encoding='utf-8') as f:
                        image_prompts_data = json.load(f)
                    
                    # Extract sentences from image prompts
                    sentences = []
                    if 'image_prompts' in image_prompts_data:
                        for prompt_data in image_prompts_data['image_prompts']:
                            if 'sentence' in prompt_data:
                                sentences.append(prompt_data['sentence'])
                    
                    if sentences:
                        # Join sentences naturally with proper spacing for continuous reading
                        text = ' '.join(sentences)
                        base_filename = "generated_voice"
                        print(f"Using {len(sentences)} sentences from image prompts for voice generation")
                    else:
                        print("No sentences found in image prompts file")
                        return None, None
                        
                except Exception as e:
                    print(f"Error reading image prompts file: {e}")
                    return None, None
            else:
                # Fallback to content file if image prompts don't exist
                try:
                    content = get_full_content_text(STORY_OUTPUT_DIR)
                    if not content.strip():
                        raise ValueError("Content is empty")
                    text = content
                    base_filename = "generated_voice"
                    print("Using fallback content from story directory")
                except (FileNotFoundError, ValueError):
                    print(f"\nNo content found or content is empty")
                    print("\nEnter the content for voice generation (press Ctrl+Z on Windows or Ctrl+D on Unix then Enter when done):")
                    user_content = []
                try:
                    while True:
                        line = input()
                        user_content.append(line)
                except EOFError:
                    content = "\n".join(user_content)
                    if content.strip():
                        # Save the entered content to original txt file for backward compatibility
                        content_file = os.path.join(STORY_OUTPUT_DIR, "generated_content.txt")
                        try:
                            with open(content_file, 'w', encoding='utf-8') as f:
                                f.write(content)
                            print(f"\nContent saved to {content_file}")
                        except Exception as e:
                            print(f"Warning: Could not save content to file: {e}")
                    else:
                        print("No content entered.")
                        return None, None
            
            # Try to load from JSON format first (new structure)
            json_file = os.path.join(STORY_OUTPUT_DIR, "generated_content.json")
            if os.path.exists(json_file):
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        content_data = json.load(f)
                    
                    # Combine intro, content, and outro
                    text_parts = []
                    if content_data.get('intro'):
                        text_parts.append(content_data['intro'])
                    if content_data.get('content'):
                        text_parts.append(content_data['content'])
                    if content_data.get('outro'):
                        text_parts.append(content_data['outro'])
                    
                    text = "\n\n".join(text_parts)
                    
                    if not text.strip():
                        print("Generated content JSON is empty")
                        return None, None
                    base_filename = "generated_voice"
                    print("Loading content from JSON format (intro + content + outro)")
                except Exception as e:
                    print(f"Error reading JSON content file: {e}, falling back to txt")
                    # Fall back to txt file
                    try:
                        with open(content_file, 'r', encoding='utf-8') as f:
                            text = f.read()
                            if not text.strip():
                                print("Generated content file is empty")
                                return None, None
                            base_filename = "generated_voice"
                    except Exception as e:
                        print(f"Error reading generated content file: {e}")
                        return None, None
            else:
                # Use old txt format
                try:
                    with open(content_file, 'r', encoding='utf-8') as f:
                        text = f.read()
                        if not text.strip():
                            print("Generated content file is empty")
                            return None, None
                        base_filename = "generated_voice"
                except Exception as e:
                    print(f"Error reading generated content file: {e}")
                    return None, None

    elif args.niche or args.prompt:
        niche_name = args.niche
        
        if not niche_name:
            # Show available niches
            niches = niche_loader.list_niches()
            if niches:
                print("\nAvailable niches:", niches)
                print("\nWould you like to:")
                print("1. Select a niche")
                print("2. Enter content manually")
                print("3. Exit")
                
                choice = input("\nEnter your choice (1-3): ").strip()
                
                if choice == "1":
                    niche_name = input(f"Enter niche name (default: {niches[0]}): ").strip() or niches[0]
                elif choice == "2":
                    pass  # Will handle manual input below
                else:
                    print("\nExiting...")
                    return None, None
        
        if niche_name:
            # Try to get content from the niche
            try:
                text = get_full_content_text(STORY_OUTPUT_DIR)
                if text.strip():
                    print(f"\nUsing existing content for niche '{niche_name}'")
                    base_filename = "generated_voice"
                    return text, base_filename
            except Exception as e:
                print(f"Error reading content file: {e}")
        
        # If we reach here, either no niche was selected or no content was found
        print("\nEnter the content for voice generation (press Ctrl+Z on Windows or Ctrl+D on Unix then Enter when done):")
        user_content = []
        try:
            while True:
                line = input()
                user_content.append(line)
        except EOFError:
            text = "\n".join(user_content)
            if text.strip():
                # Save the entered content
                os.makedirs(os.path.dirname(content_file), exist_ok=True)
                try:
                    with open(content_file, 'w', encoding='utf-8') as f:
                        f.write(text)
                    print(f"\nContent saved to {content_file}")
                    base_filename = "generated_voice"
                except Exception as e:
                    print(f"Warning: Could not save content to file: {e}")
            else:
                print("No content entered.")
                return None, None
            print(f"Prompt '{args.prompt}' not found in voice category")
            available_prompts = prompt_loader.list_prompts('voice')
            if available_prompts:
                print("Available prompts:", available_prompts)
            return None, None

    elif args.text:
        text = args.text

    elif args.file:
        if not os.path.exists(args.file):
            print(f"File not found: {args.file}")
            return None, None
        with open(args.file, 'r', encoding='utf-8') as f:
            text = f.read()
        base_filename = os.path.splitext(os.path.basename(args.file))[0]

    else:
        # Interactive mode
        mode = input("\nSelect mode (auto/config/manual) [config]: ").lower().strip() or 'config'
        
        if mode == 'auto':
            # Show available niches
            niches = niche_loader.list_niches()
            if not niches:
                print("No niche configurations found")
                return None, None
                
            print("\nAvailable niches:", niches)
            niche_name = input(f"Enter niche name (default: {niches[0]}): ").strip() or niches[0]
            
            # Get configuration for chosen niche
            config = niche_loader.get_niche(niche_name)
            if not config or 'prompts' not in config:
                print(f"No prompts configuration found for niche '{niche_name}'")
                return None, None
                
            prompts = config['prompts'].get('content_prompt', [])
            if not prompts:
                print(f"No content prompts specified for niche '{niche_name}'")
                return None, None
                
            prompt_name = prompts[0]  # Use first prompt as default
            text = prompt_loader.get_prompt('content', prompt_name)
            if text:
                base_filename = f"{niche_name}_{prompt_name}"
            else:
                print(f"Could not load prompt '{prompt_name}'")
                return None, None
                
        elif mode == 'config':
            prompts = prompt_loader.list_prompts('voice')
            if prompts:
                print("\nAvailable prompts:", prompts)
                prompt_name = input(f"Enter prompt name (default: {prompts[0]}): ").strip() or prompts[0]
                text = prompt_loader.get_prompt('voice', prompt_name)
                if text:
                    base_filename = prompt_name
                else:
                    print(f"Prompt '{prompt_name}' not found")
                    return None, None
            else:
                print("No configured prompts found.")
                text = input("Enter text to convert to voice: ")
        else:  # manual mode
            text = input("Enter text to convert to voice: ")

    return text, base_filename

def main():
    parser = argparse.ArgumentParser(description='Generate voice from text')
    parser.add_argument('--text', type=str, help='Text to convert to voice')
    parser.add_argument('--file', type=str, help='Path to text file to convert to voice')
    parser.add_argument('--output', type=str, help='Output file path', default=os.path.join(VOICE_OUTPUT_DIR, 'output.wav'))
    parser.add_argument('--voice', type=str, help='Voice to use (default: random)', choices=available_voices + ['random'])
    parser.add_argument('--niche', type=str, help='Name of the niche to use for content')
    parser.add_argument('--prompt', type=str, help='Name of configured prompt to use')
    parser.add_argument('--auto', type=str, help='Run in auto mode with specified niche')
    args = parser.parse_args()

    prompt_loader = PromptLoader()
    niche_loader = NicheLoader()
    
    # Get text content from appropriate source
    text, base_filename = get_text_from_source(args, prompt_loader, niche_loader)
    
    if not text or not text.strip():
        print("Empty text provided")
        return

    # Get gender from generated content if available
    gender = None
    content_json = os.path.join(STORY_OUTPUT_DIR, "generated_content.json")
    if os.path.exists(content_json):
        try:
            with open(content_json, 'r', encoding='utf-8') as f:
                content_data = json.load(f)
                gender = content_data.get('gender')
                if gender:
                    print(f"\nDetected story gender: {gender}")
        except Exception as e:
            print(f"Warning: Could not read gender from content: {e}")

    # Choose voice based on gender and niche configuration
    voice = args.voice
    # Choose voice based on niche and gender
    voice = None
    niche_name = args.niche or args.auto
    
    if niche_name:
        # Load niche configuration
        config = niche_loader.get_niche(niche_name)
        if config and 'media' in config and 'voices' in config['media']:
            voices = config['media']['voices']
            
            # Select voice based on gender
            if gender and gender.lower() in voices:
                gender_voices = voices[gender.lower()]
                valid_voices = [v for v in gender_voices if v in available_voices]
                if valid_voices:
                    voice = random.choice(valid_voices)
                    print(f"\nSelected {gender} voice for {gender} narrator: {voice}")
            
            # Fallback to all voices if no gender-specific voice found
            if not voice:
                all_voices = []
                for gender_list in voices.values():
                    all_voices.extend([v for v in gender_list if v in available_voices])
                if all_voices:
                    voice = random.choice(all_voices)
                    print(f"\nNo gender-specific voice found, using random voice: {voice}")
    
    # Final fallback to random available voice
    if not voice:
        voice = random.choice(available_voices)
        print(f"\nUsing random voice from all available: {voice}")

    # Determine output file
    if base_filename:
        output_file = os.path.join(VOICE_OUTPUT_DIR, f"{base_filename}.wav")
    else:
        output_file = args.output

    os.makedirs(VOICE_OUTPUT_DIR, exist_ok=True)
    # Clear previously generated scene files to avoid mismatches
    clear_voice_output_dir()
    
    # Get gender from generated content if available
    gender = None
    content_json = os.path.join(STORY_OUTPUT_DIR, "generated_content.json")
    if os.path.exists(content_json):
        try:
            with open(content_json, 'r', encoding='utf-8') as f:
                content_data = json.load(f)
                gender = content_data.get('gender')
                if gender:
                    print(f"\nDetected story gender: {gender}")
        except Exception as e:
            print(f"Warning: Could not read gender from content: {e}")
    
    # Generate single voice file for entire content
    print(f"\nGenerating voice for full content...")
    print(f"Text: {text[:100]}...")
    
    # Save the processed text
    text_output = os.path.splitext(output_file)[0] + ".txt"
    with open(text_output, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Processed text saved to {text_output}")
    
    output_path, duration = generate_voice_for_content(text, voice, args.auto, gender)
    print(f"Saved to: {output_path}")
    print(f"Duration: {duration:.2f} seconds")
    
    print("\nVoice generation complete!")

if __name__ == "__main__":
    main()