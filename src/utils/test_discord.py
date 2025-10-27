import os
import sys
from datetime import datetime
from dotenv import load_dotenv
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv()
print("Current working directory:", os.getcwd())
print("Environment variables loaded from:", os.path.abspath('.env'))

from utils.discord_notifier import DiscordNotifier

def test_discord_notification():
    """Test Discord notification with sample data."""
    try:
        notifier = DiscordNotifier()
        
        # Sample data for testing
        test_processing_times = {
            "Content Generation": 45.5,  # seconds
            "Image Generation": 120.3,
            "Voice Generation": 30.2,
            "Video Rendering": 180.5,
            "Total Processing": 376.5
        }
        
        # Send test notification
        success = notifier.send_video_completion_notification(
            title="Test Video Title",
            channel_name="Test Channel",
            processing_times=test_processing_times,
            upload_time=datetime.now(),
            visibility="test",
            video_url="https://youtube.com/test",
            niche="test_niche",
            total_duration=376.5,
            video_duration="3:45"  # Example video length
        )
        
        if success:
            print("✅ Discord notification sent successfully!")
            print("Check your Discord channel for the test message.")
        else:
            print("❌ Failed to send Discord notification.")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        if "webhook" in str(e).lower():
            print("\nMake sure you have added DISCORD_WEBHOOK_URL to your .env file!")
            print("1. Create a webhook in your Discord channel:")
            print("   - Right-click channel -> Edit Channel -> Integrations -> Create Webhook")
            print("   - Copy the webhook URL")
            print("2. Add it to your .env file:")
            print("   DISCORD_WEBHOOK_URL=your_webhook_url_here")

if __name__ == "__main__":
    test_discord_notification()