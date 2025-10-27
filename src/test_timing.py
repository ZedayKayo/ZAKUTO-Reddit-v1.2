import os
from pathlib import Path
import sys

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generators.gen_timing import get_story_segments
from utils.paths import VOICE_OUTPUT_DIR

def test_timing():
    # Sample text for testing
    test_text = """I endured a coworker so utterly despicable, the only fitting end to our shared misery was leaving him exactly where he stood.

**Coworker from hell tried to get me to give him a ride so I blew out of the parking lot without him**

This is a test paragraph. It contains multiple sentences. Let's see how it handles them.

**Another Section:** This is another test with formatting. It should handle *italics* and **bold** text properly."""

    # Ensure the voice output directory exists
    os.makedirs(VOICE_OUTPUT_DIR, exist_ok=True)
    
    # Get the absolute path for the test file
    test_file = os.path.join(VOICE_OUTPUT_DIR, "generated_voice.txt")
    
    print(f"\nWriting test content to: {test_file}")
    
    # Remove the existing file if it exists
    if os.path.exists(test_file):
        os.remove(test_file)
        
    # Write the new test content
    with open(test_file, "w", encoding="utf-8") as f:
        f.write(test_text)
    
    print("=== Testing Timing Generation ===")
    print("Original text:")
    print(test_text)
    print("\nProcessing sentences...")
    
    try:
        sentences = get_story_segments()
        print("\nProcessed sentences:")
        for i, sentence in enumerate(sentences, 1):
            print(f"\n{i}. {sentence}")
        print(f"\nTotal sentences found: {len(sentences)}")
        
    except Exception as e:
        print(f"Error during processing: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_timing()