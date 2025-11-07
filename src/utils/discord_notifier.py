import os
import json
from datetime import datetime
import requests
from typing import Dict, Optional
from .logger_config import setup_logger

logger = setup_logger(__name__)

class DiscordNotifier:
    def __init__(self, webhook_url: str = None):
        # Try to load from environment
        env_url = os.getenv('DISCORD_WEBHOOK_URL')
        if env_url:
            print(f"Found webhook URL in environment: {env_url[:20]}...")
        else:
            print("No webhook URL found in environment variables")
            
        self.webhook_url = webhook_url or env_url
        if not self.webhook_url:
            raise ValueError("Discord webhook URL not provided")

    def format_duration(self, seconds: float) -> str:
        """Convert seconds into a human-readable duration."""
        if seconds < 60:
            return f"{seconds:.1f} seconds"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f} minutes"
        else:
            hours = seconds / 3600
            return f"{hours:.1f} hours"

    def format_video_info(self, 
                         title: str,
                         channel_name: str,
                         processing_times: Dict[str, str],
                         upload_time: datetime,
                         visibility: str,
                         video_url: str,
                         niche: str,
                         total_duration: float,
                         video_duration: str = None,
                         voice_info: Dict = None,
                         reddit_info: Dict = None,
                         content_info: Dict = None) -> str:
        """Format video information into a nice Discord message."""
        import socket
        import requests
        
        # Get machine info
        hostname = socket.gethostname()
        try:
            # Get public IP (using ipify API)
            ip = requests.get('https://api.ipify.org').text
        except:
            ip = "Could not retrieve IP"
        
        # Calculate total duration
        total_time = self.format_duration(total_duration)
        
        # Get Reddit stats from provided info
        subreddit = reddit_info.get('subreddit', 'Unknown')
        upvotes = reddit_info.get('score', 0)
        comments = reddit_info.get('num_comments', 0)
        
        # Get voice details
        narrator_gender = voice_info.get('gender', 'Unknown')
        voice_used = voice_info.get('voice_id', 'Unknown')

        # Get voice information
        voice_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                                "..", "remotion", "public", "generatedVoice", "voice_metadata.json")
        voice_name = "Unknown"
        try:
            if os.path.exists(voice_path):
                with open(voice_path, 'r', encoding='utf-8') as f:
                    voice_data = json.load(f)
                    voice_name = voice_data.get('voice_id', 'Unknown')
        except Exception as e:
            logger.warning(f"Could not load voice info: {e}")

        # Format processing times
        process_times = []
        for stage, time in processing_times.items():
            if isinstance(time, (int, float)):
                formatted_time = self.format_duration(float(time))
            else:
                formatted_time = str(time)  # For error messages or other string values
            process_times.append(f"⚡ {stage}: {formatted_time}")
        process_times = "\n".join(process_times)

        # Create message with emoji and formatting
        # Get video format info
        video_format = "Unknown"
        if content_info and 'format_name' in content_info:
            format_map = {
                'video': 'Horizontal (16:9)',
                'short': 'Vertical (9:16)',
                'splitShort': 'Split Vertical',
                'shortStockVideo': 'Vertical Stock Video'
            }
            video_format = format_map.get(content_info.get('format_name'), content_info.get('format_name'))

        # Get all metadata
        voice_info = voice_info or {}
        reddit_info = reddit_info or {}
        content_info = content_info or {}
        
        # Format video info
        video_format = content_info.get('format_name', 'Unknown')
        format_map = {
            'video': 'Horizontal (16:9)',
            'short': 'Vertical (9:16)',
            'splitShort': 'Split Vertical',
            'shortStockVideo': 'Vertical Stock Video'
        }
        display_format = format_map.get(video_format, video_format)

        message = f"""
🎬 **New Video Published!**
━━━━━━━━━━━━━━━━━━━━━━━━━━
📺 **Channel:** {channel_name}
🎯 **Niche:** {niche}
📝 **Title:** {title}
📐 **Format:** {display_format}
⌛ **Length:** {video_duration or 'Unknown'}

📊 **Reddit Stats:**
📱 Subreddit: r/{reddit_info.get('subreddit', 'Unknown')}
⬆️ Upvotes: {reddit_info.get('score', 0):,}
💬 Comments: {reddit_info.get('num_comments', 0):,}

🎙️ **Voice Details:**
👤 Narrator Gender: {voice_info.get('gender', 'Unknown')}
🗣️ Voice Used: {voice_info.get('voice_id', 'Unknown')}

⚙️ **Processing Times:**
{process_times}
📊 **Total Processing:** {total_time}

📤 **Upload Details:**
📅 Date: {upload_time.strftime('%Y-%m-%d %H:%M:%S')}
👁️ Visibility: {visibility}
🖥️ Machine: {hostname}
🌐 IP: {ip}

🔗 **Video URL:**
{video_url}
━━━━━━━━━━━━━━━━━━━━━━━━━━"""

        return message

    def send_video_completion_notification(self,
                                        title: str,
                                        channel_name: str,
                                        processing_times: Dict[str, float],
                                        upload_time: datetime,
                                        visibility: str,
                                        video_url: str,
                                        niche: str,
                                        total_duration: float,
                                        video_duration: str = None,
                                        voice_info: dict = None,
                                        reddit_info: dict = None,
                                        content_info: dict = None):
        """Send a formatted notification about video completion to Discord."""
        try:
            message = self.format_video_info(
                title=title,
                channel_name=channel_name,
                processing_times=processing_times,
                upload_time=upload_time,
                visibility=visibility,
                video_url=video_url,
                niche=niche,
                total_duration=total_duration,
                video_duration=video_duration,
                voice_info=voice_info,
                reddit_info=reddit_info,
                content_info=content_info
            )

            payload = {
                "content": message,
                "username": "ZAKUTO Video Bot",
                "avatar_url": "https://i.imgur.com/YOUR_BOT_AVATAR.png"  # Optional: Add your bot's avatar
            }

            response = requests.post(self.webhook_url, json=payload)
            response.raise_for_status()
            
            logger.info("Successfully sent Discord notification")
            return True

        except Exception as e:
            logger.error(f"Failed to send Discord notification: {str(e)}")
            return False

# Usage example:
# notifier = DiscordNotifier("your_webhook_url_here")
# notifier.send_video_completion_notification(
#     title="My Video",
#     channel_name="My Channel",
#     processing_times={
#         "Content Generation": 120,
#         "Video Rendering": 300,
#         "Upload": 60
#     },
#     upload_time=datetime.now(),
#     visibility="public",
#     video_url="https://youtube.com/watch?v=...",
#     niche="true_crime",
#     total_duration=480
# )