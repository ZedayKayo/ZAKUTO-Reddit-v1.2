import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

# Load environment variables from .env file
env_path = os.path.join(os.path.dirname(src_dir), '.env')
load_dotenv(env_path)

from utils.discord_notifier import DiscordNotifier

# Initialize the Discord notifier
notifier = DiscordNotifier()

# Test data
test_data = {
    "title": "[TEST] Ultimate Revenge Video",
    "channel_name": "Your Channel",
    "processing_times": {
        "Content Generation": 30.5,
        "Voice Generation": 45.2,
        "Video Rendering": 120.8
    },
    "upload_time": datetime.now(),
    "visibility": "private",
    "video_url": "https://youtube.com/test",
    "niche": "ultimate_revenge",
    "total_duration": 196.5,  # sum of processing times
    "video_duration": "3:15",
    "voice_info": {
        "voice_id": "bm_daniel",  # One of your configured male voices
        "gender": "male"
    },
    "reddit_info": {
        "subreddit": "ProRevenge",
        "score": 2500,
        "num_comments": 320
    },
    "content_info": {
        "format_name": "video",  # This will show as Horizontal (16:9)
    }
}

# Send test notification
result = notifier.send_video_completion_notification(
    title=test_data["title"],
    channel_name=test_data["channel_name"],
    processing_times=test_data["processing_times"],
    upload_time=test_data["upload_time"],
    visibility=test_data["visibility"],
    video_url=test_data["video_url"],
    niche=test_data["niche"],
    total_duration=test_data["total_duration"],
    video_duration=test_data["video_duration"],
    voice_info=test_data["voice_info"],
    reddit_info=test_data["reddit_info"],
    content_info=test_data["content_info"]
)

print("✅ Discord notification sent!" if result else "❌ Failed to send notification")