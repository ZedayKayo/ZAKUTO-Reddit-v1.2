import os
import sys
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

# Load environment variables from root directory
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env')
load_dotenv(env_path)
print(f"Loading .env from: {env_path}")
if os.getenv('DISCORD_WEBHOOK_URL'):
    print("✅ Discord webhook URL loaded successfully")

from utils.discord_notifier import DiscordNotifier

def setup_test_data():
    """Set up test data files for notification testing."""
    # Create test content data
    content_data = {
        "intro": "Test story introduction",
        "content": "Test story content",
        "outro": "Test story outro",
        "gender": "female",
        "reddit_metadata": {
            "original_title": "Test Story Title",
            "score": 1500,
            "subreddit": "AmItheAsshole",
            "author": "test_author",
            "url": "https://reddit.com/test",
            "num_comments": 250
        }
    }
    
    # Create test voice metadata
    voice_data = {
        "voice_id": "af_bella",
        "gender": "female",
        "timestamp": datetime.now().isoformat()
    }
    
    # Ensure directories exist
    os.makedirs("remotion/public/content", exist_ok=True)
    os.makedirs("remotion/public/generatedVoice", exist_ok=True)
    
    # Save test data
    with open("remotion/public/content/generated_content.json", "w") as f:
        json.dump(content_data, f, indent=2)
        
    with open("remotion/public/generatedVoice/voice_metadata.json", "w") as f:
        json.dump(voice_data, f, indent=2)
        
    print("✅ Test data files created successfully")

def test_discord_notification():
    """Test Discord notification with complete test data."""
    try:
        # Set up test data first
        setup_test_data()
        
        # Initialize Discord notifier
        notifier = DiscordNotifier()
        
        # Sample processing times
        test_processing_times = {
            "Voice Generation": 3.1,  # minutes
            "Timing Generation": 1.3,
            "Music Generation": 0.058,  # 3.5 seconds
            "Thumbnail Generation": 0.105,  # 6.3 seconds
            "Video Rendering": 44.3,
            "Metadata Generation": 0.008,  # 0.5 seconds
            "Upload": 0.778  # 46.7 seconds
        }
        
        # Send test notification
        success = notifier.send_video_completion_notification(
            title="Test Video: My Amazing Story",
            channel_name="Ultimate Revenge",
            processing_times=test_processing_times,
            upload_time=datetime.now(),
            visibility="public",
            video_url="https://youtube.com/watch?v=test123",
            niche="ultimate_revenge",
            total_duration=2976,  # 49.6 minutes
            video_duration="8:30"
        )
        
        if success:
            print("\n✅ Discord notification sent successfully!")
            print("Check your Discord channel for the test message.")
        else:
            print("\n❌ Failed to send Discord notification.")
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        if "webhook" in str(e).lower():
            print("\nMake sure you have added DISCORD_WEBHOOK_URL to your .env file!")
            print("1. Create a webhook in your Discord channel:")
            print("   - Right-click channel -> Edit Channel -> Integrations -> Create Webhook")
            print("   - Copy the webhook URL")
            print("2. Add it to your .env file:")
            print("   DISCORD_WEBHOOK_URL=your_webhook_url_here")

if __name__ == "__main__":
    test_discord_notification()