import os
import json
import sys
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.paths import VOICE_OUTPUT_DIR, STORY_OUTPUT_DIR
from utils.logger_config import setup_logger

logger = setup_logger(__name__)

def transcribe_voice_to_content(voice_file_path, content_file_path):
    """
    Transcribes an audio file and saves the content in the generated_content.json format.
    """
    try:
        import whisper_timestamped as whisper
        logger.info(f"Loading audio from: {voice_file_path}")
        audio = whisper.load_audio(voice_file_path)
        
        logger.info("Transcribing audio... (This may take a moment)")
        result = whisper.transcribe(model="base", audio=audio, language="en")
        
        full_text = result.get("text", "").strip()
        
        if not full_text:
            logger.error("Transcription failed or produced no text.")
            return

        # Simple logic to split into intro/content/outro
        sentences = full_text.split('.')
        sentences = [s.strip() for s in sentences if s.strip()]

        if len(sentences) < 3:
            intro = sentences[0] if len(sentences) > 0 else ""
            content = sentences[1] if len(sentences) > 1 else ""
            outro = ""
        else:
            intro = sentences[0]
            outro = sentences[-1]
            content = ". ".join(sentences[1:-1])

        content_data = {
            "intro": intro + ".",
            "content": content + ".",
            "outro": outro + "."
        }
        
        os.makedirs(os.path.dirname(content_file_path), exist_ok=True)
        with open(content_file_path, 'w', encoding='utf-8') as f:
            json.dump(content_data, f, indent=2)
            
        logger.info(f"Transcription successful. Content saved to {content_file_path}")

    except ImportError:
        logger.error("whisper-timestamped is not installed. Please install it with 'pip install whisper-timestamped'")
        raise
    except Exception as e:
        logger.error(f"An error occurred during transcription: {e}")
        raise

def main():
    """
    Main function to run the transcription process.
    """
    voice_file = Path(VOICE_OUTPUT_DIR) / "generated_voice.wav"
    content_file = Path(STORY_OUTPUT_DIR) / "generated_content.json"

    if not voice_file.exists():
        logger.error(f"Voice file not found at {voice_file}")
        print(f"Error: Voice file not found at {voice_file}")
        return

    print("Starting transcription from voice to content...")
    transcribe_voice_to_content(str(voice_file), str(content_file))
    print("Transcription complete.")

if __name__ == "__main__":
    main()
