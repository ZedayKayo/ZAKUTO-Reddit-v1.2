import os
import json
import soundfile as sf
import pysbd
import re
import argparse
import random
from pathlib import Path
import sys

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generators.timing_utils import analyze_text_for_pauses, adjust_word_timing

from utils.logger_config import setup_logger
from utils.content_loader import get_full_content_text
from utils.paths import (
    STORY_OUTPUT_DIR, 
    VOICE_OUTPUT_DIR, 
    IMAGE_OUTPUT_DIR,
    OUTPUT_DIR,
    PUBLIC_DIR
)

# Set up logger
logger = setup_logger(__name__)

def get_random_subscribe_gif(niche_name):
    """Get a random subscribe GIF for the given niche."""
    gif_dir = Path(PUBLIC_DIR) / "assets" / "gifs" / f"{niche_name}_gifs"
    
    if not gif_dir.exists():
        logger.warning(f"GIF directory not found: {gif_dir}")
        return None
    
    # Get all .gif files that start with "sub_"
    gif_files = list(gif_dir.glob("sub_*.gif"))
    
    if not gif_files:
        logger.warning(f"No subscribe GIFs found in {gif_dir}")
        return None
    
    # Select a random GIF
    selected_gif = random.choice(gif_files)
    
    # Return path relative to PUBLIC_DIR for use in Remotion
    relative_path = os.path.relpath(str(selected_gif), PUBLIC_DIR)
    logger.info(f"Selected subscribe GIF: {relative_path}")
    return relative_path

def is_subscribe_sentence(text):
    """Check if the sentence contains subscribe-related keywords (outro sentence)."""
    subscribe_keywords = ['subscribe', 'like', 'follow', 'notification', 'bell', 'more stories', 'channel']
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in subscribe_keywords)

def get_audio_duration(wav_file, niche_name=None):
    """Get the duration of a WAV file in seconds, adjusted for voice speed."""
    info = sf.info(str(wav_file))
    base_duration = info.duration
    
    # Adjust duration based on voice speed if niche config is available
    if niche_name:
        config = load_niche_config(niche_name)
        if config and 'media' in config and 'voice_config' in config['media']:
            voice_speed = config['media']['voice_config'].get('speed', 1.0)
            return base_duration / voice_speed
    
    return base_duration

def get_scene_files():
    """Get all scene files (text, audio, images) sorted by scene number."""
    # Get single voice file
    voice_file = Path(VOICE_OUTPUT_DIR) / "generated_voice.wav"
    voice_files = [voice_file] if voice_file.exists() else []
    
    # Get image files
    image_files = sorted(
        [f for f in Path(IMAGE_OUTPUT_DIR).glob("img_scene_*.png")],
        key=lambda x: int(x.stem.split('_')[-1])
    )
    
    return voice_files, image_files

def get_story_segments():
    """Read the processed story text (same as used for TTS) and split it into sentences."""
    # First try to read the processed text that was actually used for TTS
    processed_text_file = os.path.join(VOICE_OUTPUT_DIR, "generated_voice.txt")
    
    if os.path.exists(processed_text_file):
        with open(processed_text_file, 'r', encoding='utf-8') as f:
            text = f.read().strip()
    else:
        # Fallback to original content file - use new content loader
        try:
            text = get_full_content_text(STORY_OUTPUT_DIR)
        except FileNotFoundError:
            raise FileNotFoundError("No content file found for timing generation")

    # Check if we have multiple images - if so, force split to match image count
    image_files = sorted(
        [f for f in Path(IMAGE_OUTPUT_DIR).glob("img_scene_*.png")],
        key=lambda x: int(x.stem.split('_')[-1])
    )
    target_scenes = len(image_files)
    
    print(f"Target scenes based on images: {target_scenes}")
    
    # Try pysbd first for proper sentence splitting
    import pysbd
    seg = pysbd.Segmenter(language="en", clean=False)
    sentences = [s.strip() for s in seg.segment(text) if s.strip()]
    
    # If pysbd gives us only 1 sentence but we have multiple images, force split
    if len(sentences) == 1 and target_scenes > 1:
        print(f"Forcing split: {len(sentences)} sentence -> {target_scenes} scenes")
        
        # Split by common sentence boundaries that might be missing periods
        # Look for capital letters after common words or phrases
        import re
        
        # Add periods before capital letters that start new thoughts
        text_with_periods = re.sub(r'(\w) ([A-Z][a-z])', r'\1. \2', text)
        text_with_periods = re.sub(r'(her|him|them|you|it|us) ([A-Z][a-z])', r'\1. \2', text_with_periods)
        text_with_periods = re.sub(r'(alone|away|down|up|now|then|again) ([A-Z][a-z])', r'\1. \2', text_with_periods)
        
        # Try splitting again with added periods
        sentences = [s.strip() for s in seg.segment(text_with_periods) if s.strip()]
        
        # If still not enough sentences, split by word count
        if len(sentences) < target_scenes:
            words = text.split()
            words_per_scene = max(1, len(words) // target_scenes)
            
            sentences = []
            for i in range(0, len(words), words_per_scene):
                scene_words = words[i:i + words_per_scene]
                if scene_words:
                    sentences.append(' '.join(scene_words))
            
            # Ensure we don't exceed target scenes
            sentences = sentences[:target_scenes]
    
    print(f"Final sentence count: {len(sentences)}")
    return sentences

def is_special_text(text):
    """Check if the text is a special cue like sound effects or character names."""
    # Check for sound effects (text in parentheses or starting with SOUND)
    if re.match(r'^\(.*\)$', text) or text.startswith('SOUND'):
        return 'sound_effect'
    
    # Check for character names (text in ** or ending with :)
    if re.match(r'^\*\*.*\*\*$', text) or text.endswith(':'):
        return 'character_name'
    
    return None

def get_word_timing(audio_path, niche_name=None, config=None):
    """Get accurate word timing using whisper-timestamped with natural timing adjustments."""
    try:
        import whisper_timestamped as whisper
        
        # Load audio and transcribe
        audio = whisper.load_audio(audio_path)
        result = whisper.transcribe(model="base", audio=audio, language="en")
        
        words_data = []
        current_time = 0.0  # Track current time to ensure continuous timing
        
        for segment in result['segments']:
            for word in segment['words']:
                # Clean the word text
                clean_word = word['text'].strip()
                if not clean_word:
                    continue
                
                # Ensure timing is continuous and monotonically increasing
                start_time = max(current_time, word['start'])
                end_time = max(start_time + 0.1, word['end'])  # Ensure minimum duration
                current_time = end_time

                # Normalize unicode quotes and strip surrounding quotes
                clean_word = clean_word.replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
                clean_word = re.sub(r'^["\'\u2018\u2019\u201c\u201d]+|["\'\u2018\u2019\u201c\u201d]+$', '', clean_word)

                # Strip trailing punctuation that causes choppy captions
                clean_word = re.sub(r'[\.,!?;:]+$', '', clean_word)
                clean_word = clean_word.strip()
                if not clean_word:
                    continue

                # Check if this is a special text
                special_type = is_special_text(clean_word)

                words_data.append({
                    'word': clean_word,
                    'start': word['start'],
                    'end': word['end'],
                    'special_type': special_type
                })
                
        # Get timing configuration
        timing_config = {}
        if config and 'media' in config and 'timing_config' in config['media']:
            timing_config = config['media']['timing_config']

        # Apply natural timing adjustments based on context and niche
        adjusted_data = words_data.copy()
        prev_word = None
        
        for i, word_data in enumerate(adjusted_data):
            if prev_word:
                # Natural pause after punctuation
                if any(prev_word['word'].endswith(p) for p in ['.', '!', '?']):
                    delay = timing_config.get('endDelay', 0.4)  # Default to 0.4s if not specified
                    word_data['start'] += delay
                    word_data['end'] += delay
                elif prev_word['word'].endswith(','):
                    delay = timing_config.get('commaDelay', 0.3)  # Default to 0.3s if not specified
                    word_data['start'] += delay
                    word_data['end'] += delay
                
                # Natural emphasis for special text
                if word_data['special_type']:
                    word_data['start'] += 0.15  # Slight pause before special text
                    word_data['end'] += 0.15
                
                # Niche-specific timing adjustments if natural timing is enabled
                if timing_config.get('naturalTiming', True):
                    if niche_name == "sleepy_trip":
                        # Slower, more relaxed timing for sleepy content
                        word_data['start'] += 0.1
                        word_data['end'] += 0.1
                    elif niche_name == "true_crime":
                        # More dramatic pauses for emphasis in true crime
                        if word_data['special_type'] or any(prev_word['word'].endswith(p) for p in ['.', '!', '?']):
                            word_data['start'] += 0.2
                            word_data['end'] += 0.2
            
            prev_word = word_data
            
            # Propagate timing changes to subsequent words
            if i < len(adjusted_data) - 1:
                time_diff = word_data['end'] - adjusted_data[i + 1]['start']
                if time_diff > 0:
                    adjusted_data[i + 1]['start'] += time_diff
                    adjusted_data[i + 1]['end'] += time_diff
        
        return adjusted_data
        
    except ImportError:
        print("Warning: whisper-timestamped not installed. Falling back to basic timing...")
        # Fallback to basic timing if whisper-timestamped is not available
        info = sf.info(str(audio_path))
        base_duration = info.duration
        
        # Adjust duration based on voice speed if niche config is available
        if niche_name:
            config = load_niche_config(niche_name)
            if config and 'media' in config and 'voice_config' in config['media']:
                voice_speed = config['media']['voice_config'].get('speed', 1.0)
                duration = base_duration / voice_speed
            else:
                duration = base_duration
        else:
            duration = base_duration
        
        # Get text from the audio file name
        scene_num = int(Path(audio_path).stem.split('_')[-1]) - 1
        segments = get_story_segments()
        if scene_num < len(segments):
            text = segments[scene_num]
        else:
            text = ""
        
        # Split text into words and sanitize punctuation
        raw_words = text.split()
        words = []
        for w in raw_words:
            w_clean = w.strip()
            w_clean = w_clean.replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
            w_clean = re.sub(r'^["\'\u2018\u2019\u201c\u201d]+|["\'\u2018\u2019\u201c\u201d]+$', '', w_clean)
            w_clean = re.sub(r'[\.,!?;:]+$', '', w_clean)
            if w_clean:
                words.append(w_clean)
        word_duration = duration / len(words) if words else duration
        
        return [{
            'word': word,
            'start': word_duration * idx,
            'end': word_duration * (idx + 1),
            'special_type': is_special_text(word)
        } for idx, word in enumerate(words)]

from utils.niche_config import load_niche_config

def generate_timing_data(niche_name=None):
    """Generate timing data for Remotion synchronization."""
    FPS = 30  # Standard frame rate
    
    # For error checking
    if niche_name:
        config = load_niche_config(niche_name)
        if not config:
            logger.error(f"Could not load niche config for {niche_name}")
            return None
    
    # Get words_to_display from niche config if available
    words_to_display = 3  # Default value
    if niche_name:
        config = load_niche_config(niche_name)
        if config and 'style_config' in config:
            words_to_display = config['style_config']['regularText'].get('wordsToDisplay', 3)
            print(f"Using {words_to_display} words to display from niche configuration")
    else:
        # Get user input only if not in auto mode
        while True:
            try:
                words_to_display = int(input("Enter number of words to display at a time (recommended 3-5): "))
                if 1 <= words_to_display <= 10:
                    break
                print("Please enter a number between 1 and 10")
            except ValueError:
                print("Please enter a valid number")
    
    # Get all assets
    voice_files, image_files = get_scene_files()
    sentences = get_story_segments()
    
    print(f"Found {len(voice_files)} voice files")
    print(f"Found {len(image_files)} image files")
    print(f"Found {len(sentences)} sentences")
    
    # Check if we have a single voice file
    if len(voice_files) != 1:
        raise ValueError(f"Expected 1 voice file, found {len(voice_files)}. Run voice generation first.")
    
    voice_file = voice_files[0]
    
    # Create scene data
    scenes_data = []
    current_time = 0
    
    # Get timing settings from niche config
    end_delay = 0.5  # Default delay
    sentence_gap = 0.3  # Default gap
    config = None  # Initialize config variable
    if niche_name:
        config = load_niche_config(niche_name)
        if config and 'media' in config and 'timing_config' in config['media']:
            timing_config = config['media']['timing_config']
            end_delay = timing_config.get('endDelay', 0.5)
            sentence_gap = timing_config.get('sentenceGap', 0.3)
            logger.info(f"Using timing config from niche: gap={sentence_gap}s, delay={end_delay}s")
    else:
        # Load default config if no niche_name provided
        config = load_niche_config('true_crime')
    
    # Get word timing for the entire audio file
    try:
        words_data = get_word_timing(voice_file, niche_name, config)
        if not words_data:
            raise ValueError("No word timing data generated")
    except Exception as e:
        print(f"Error processing voice file: {str(e)}")
        raise
    
    # Better approach: Match transcribed words to actual sentence content
    # This aligns the whisper timing with the original sentence structure
    sentence_words = []
    
    # Create a flattened list of words from all sentences for matching
    all_sentence_words = []
    sentence_boundaries = []
    current_word_count = 0
    
    for sentence in sentences:
        # Split sentence into words and clean them the same way as whisper processing
        raw_words = sentence.split()
        clean_words = []
        for w in raw_words:
            # Apply the same cleaning as in get_word_timing
            clean_word = w.strip()
            clean_word = clean_word.replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
            clean_word = re.sub(r'^["\'\u2018\u2019\u201c\u201d]+|["\'\u2018\u2019\u201c\u201d]+$', '', clean_word)
            clean_word = re.sub(r'[\.,!?;:]+$', '', clean_word)
            clean_word = clean_word.strip()
            if clean_word:
                clean_words.append(clean_word.lower())  # Use lowercase for matching
        
        all_sentence_words.extend(clean_words)
        sentence_boundaries.append((current_word_count, current_word_count + len(clean_words)))
        current_word_count += len(clean_words)
    
    # Create mapping from transcribed words to original words
    transcribed_words = [w['word'].lower() for w in words_data]
    
    # Simple alignment: try to match word sequences
    word_mapping = []
    transcribed_idx = 0
    
    for original_idx, original_word in enumerate(all_sentence_words):
        if transcribed_idx >= len(transcribed_words):
            # If we run out of transcribed words, map to the last one
            word_mapping.append(len(words_data) - 1)
            continue
            
        # Try to find a match within a reasonable window
        best_match = transcribed_idx
        max_look_ahead = min(3, len(transcribed_words) - transcribed_idx)
        
        for look_ahead in range(max_look_ahead):
            if transcribed_words[transcribed_idx + look_ahead] == original_word:
                best_match = transcribed_idx + look_ahead
                break
                
        word_mapping.append(best_match)
        transcribed_idx = best_match + 1
    
    # Now create sentence_words based on the mapping
    for start_word, end_word in sentence_boundaries:
        if start_word < len(word_mapping) and end_word <= len(word_mapping):
            start_idx = word_mapping[start_word] if start_word < len(word_mapping) else 0
            end_idx = word_mapping[end_word - 1] + 1 if end_word > 0 and (end_word - 1) < len(word_mapping) else len(words_data)
            end_idx = min(end_idx, len(words_data))  # Ensure we don't exceed bounds
            
            sentence_word_data = words_data[start_idx:end_idx]
            sentence_words.append(sentence_word_data)
            print(f"Sentence {len(sentence_words)}: {len(sentence_word_data)} words (indices {start_idx}-{end_idx-1})")
        else:
            # Fallback for edge cases
            sentence_words.append([])
            print(f"Sentence {len(sentence_words)}: 0 words (fallback)")
    
    # Ensure we have the right number of sentences
    if len(sentence_words) != len(sentences):
        print(f"Warning: Word timing has {len(sentence_words)} sentences, but content has {len(sentences)} sentences")
        # Use the minimum to avoid errors
        min_sentences = min(len(sentence_words), len(sentences))
        sentence_words = sentence_words[:min_sentences]
        sentences = sentences[:min_sentences]
    
    # Create scene data for each sentence
    for i, (sentence_text, sentence_word_data) in enumerate(zip(sentences, sentence_words), 1):
        # Calculate timing from actual audio timestamps to prevent drift
        if sentence_word_data:
            # Use actual audio timestamps from whisper
            audio_start_time = sentence_word_data[0]['start']
            audio_end_time = sentence_word_data[-1]['end']
            audio_duration = audio_end_time - audio_start_time
            
            # Make word timings relative to the scene start (subtract scene start time)
            relative_word_data = []
            for word in sentence_word_data:
                relative_word_data.append({
                    'word': word['word'],
                    'start': word['start'] - audio_start_time,
                    'end': word['end'] - audio_start_time,
                    'special_type': word['special_type']
                })
            
            # Use the actual audio timestamps for scene timing
            scene_start_time = audio_start_time
            scene_audio_duration = audio_duration
        else:
            # Fallback for scenes with no word data
            audio_duration = 2.0
            scene_start_time = current_time
            scene_audio_duration = audio_duration
            relative_word_data = []
        
        # Use original audio timing to maintain voice synchronization
        video_start_time = scene_start_time
        video_end_time = scene_start_time + scene_audio_duration
        
        # Find corresponding image
        image = next((img for img in image_files if int(img.stem.split('_')[-1]) == i), None)
        
        # Check if this is a subscribe sentence and add GIF if so
        subscribe_gif = None
        if is_subscribe_sentence(sentence_text):
            subscribe_gif = get_random_subscribe_gif(niche_name)
        
        scene_data = {
            'text': sentence_text,
            'audio': os.path.relpath(str(voice_file), PUBLIC_DIR),
            'image': os.path.relpath(str(image or image_files[-1]), PUBLIC_DIR),
            'duration': scene_audio_duration,
            'start_time': video_start_time,
            'end_time': video_end_time,
            'fps': FPS,
            'words': relative_word_data,  # Use relative timings
            'words_to_display': words_to_display
        }
        
        # Add GIF to scene data if this is a subscribe sentence
        if subscribe_gif:
            scene_data['gif'] = subscribe_gif
            # Calculate exact time when first word starts (for precise GIF timing)
            if relative_word_data:
                first_word_start = relative_word_data[0]['start']
                scene_data['gif_start_time'] = video_start_time + first_word_start
            else:
                scene_data['gif_start_time'] = video_start_time
            logger.info(f"Added subscribe GIF to scene {i}: {subscribe_gif} at {scene_data['gif_start_time']}")
        scenes_data.append(scene_data)
        # Update current_time using pure audio timing
        current_time = video_end_time
    
    # Load niche config to embed style_config in timing.json
    niche_config = load_niche_config(niche_name or 'true_crime')
    
    # Create full timing data
    timing_data = {
        'version': '1.0',
        'totalDuration': current_time,
        'frameRate': FPS,
        'niche': niche_name or 'true_crime',  # Store the niche name
        'style_config': niche_config,  # Embed the entire niche config including styles
        'scenes': scenes_data,
        'transitions': {
            'duration': 0.2,  # Quick fade transition
            'type': 'fade'    # fade transition type
        }
    }
    
    # Save timing data
    output_path = os.path.join(PUBLIC_DIR, 'metadata', 'timing.json')
    print(f"\nSaving timing data to: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(timing_data, f, indent=2)
    print("Timing data saved successfully!")
    return timing_data

def generate_timing(niche_name=None):
    """
    Main function to generate timing data. Wrapper around generate_timing_data for compatibility.
    """
    try:
        timing_data = generate_timing_data(niche_name=niche_name)
        if not timing_data:
            logger.error("Failed to generate timing data")
            return False
        
        # Validate the generated timing data
        if not timing_data.get('scenes'):
            logger.error("No scenes found in timing data")
            return False
            
        # Check if we have proper word timing for each scene
        for i, scene in enumerate(timing_data['scenes']):
            if not scene.get('words'):
                logger.warning(f"Scene {i + 1} has no word timing data, adding default timing")
                # Add default timing based on word count if missing
                words = scene['text'].split()
                duration = scene['duration']
                word_duration = duration / len(words) if words else duration
                
                scene['words'] = [{
                    'word': word,
                    'start': word_duration * idx,
                    'end': word_duration * (idx + 1),
                    'special_type': None
                } for idx, word in enumerate(words)]
        
        logger.info(f"Successfully generated timing data. Duration: {timing_data['totalDuration']:.2f}s, Scenes: {len(timing_data['scenes'])}")
        return True
            
    except Exception as e:
        logger.error(f"Error generating timing data: {str(e)}")
        logger.error("Stack trace:", exc_info=True)
        return False

def main():
    """Main function to generate timing data."""
    parser = argparse.ArgumentParser(description="Generate timing data for scenes")
    parser.add_argument("--auto", help="Run in automatic mode with specified niche", type=str)
    args = parser.parse_args()
    
    print("Generating sequence timing data...")
    try:
        timing_data = generate_timing_data(niche_name=args.auto)
        print("\nSequence timing generation complete!")
        print(f"Total Duration: {timing_data['totalDuration']:.2f} seconds")
        print(f"Total Scenes: {len(timing_data['scenes'])}")
    except Exception as e:
        print(f"\nError generating sequence timing: {str(e)}")
        raise

if __name__ == "__main__":
    main()
