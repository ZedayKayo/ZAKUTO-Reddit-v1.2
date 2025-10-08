import json
import os
import wave
import vosk
from zipfile import ZipFile
import requests
import shutil
import sys
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger

# Set up logger
logger = setup_logger(__name__)

def get_word_timestamps(audio_path: str):
    """
    Transcribes an audio file and returns word-level timestamps using Vosk.
    
    Args:
        audio_path (str): Path to the WAV audio file
        
    Returns:
        list: List of dictionaries containing word timing information
    """
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))  # Go up two levels to project root
        model_path = os.path.join(project_root, "models", "vosk-model-small-en-us-0.15")
        
        # If model exists, use it directly
        if os.path.exists(model_path):
            logger.info(f"Using existing Vosk model at {model_path}")
            return use_vosk_model(model_path, audio_path)
            
        # Fallback to download if not found
        logger.error(f"Model not found at {model_path}. Please ensure the Vosk model is installed in the models directory.")
        raise FileNotFoundError(f"Vosk model not found at {model_path}")
        
    except Exception as e:
        logger.error(f"Error initializing Vosk: {str(e)}")
        raise

def use_vosk_model(model_path: str, audio_path: str):
    """Use Vosk model to get word-level timing from audio file."""
    try:
        # Load the model
        logger.info(f"Loading Vosk model from {model_path}")
        model = vosk.Model(model_path)
        
        # Read and prepare audio file
        wf = wave.open(audio_path, "rb")
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getcomptype() != "NONE":
            logger.error("Audio file must be WAV format mono PCM")
            raise ValueError("Unsupported audio format")
        
        # Create recognizer
        rec = vosk.KaldiRecognizer(model, wf.getframerate())
        rec.SetWords(True)  # Enable word timing
        
        # Process audio file
        logger.info(f"Processing audio file: {audio_path}")
        words_data = []
        while True:
            data = wf.readframes(4000)  # Read in chunks
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                if 'result' in result:
                    words_data.extend(result['result'])
        
        # Get final words
        final_result = json.loads(rec.FinalResult())
        if 'result' in final_result:
            words_data.extend(final_result['result'])
        
        # Close the audio file
        wf.close()
            
        # Convert Vosk format to our format
        processed_words = [
            {
                'word': word['word'],
                'start': word['start'],
                'end': word['end'],
                'conf': word.get('conf', 1.0)
            }
            for word in words_data
        ]
        
        logger.info(f"Successfully processed {len(processed_words)} words")
        return processed_words
        
    except Exception as e:
        logger.error(f"Error processing audio with Vosk: {str(e)}")
        raise

if __name__ == "__main__":
    # Example usage
    sample_audio_file = "output/generatedVoice/voice_0.wav"
    if os.path.exists(sample_audio_file):
        word_timestamps = get_word_timestamps(sample_audio_file)
        if word_timestamps:
            print("\nWord timestamps:")
            for word_info in word_timestamps:
                print(f"  Word: {word_info['word']}")
                print(f"    Start: {word_info['start']:.3f}s")
                print(f"    End: {word_info['end']:.3f}s")
                print(f"    Confidence: {word_info.get('conf', 1.0):.2f}")
    else:
        print(f"Sample audio file not found: {sample_audio_file}")
        print("Please generate voice files first")
