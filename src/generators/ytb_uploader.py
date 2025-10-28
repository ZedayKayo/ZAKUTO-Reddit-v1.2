import os
import json
import sys
import time
from datetime import datetime, timezone, timedelta
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from dotenv import load_dotenv
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger

# Set up logger
logger = setup_logger(__name__)

# Load environment variables from .env file in the root directory
root_dir = str(Path(__file__).resolve().parent.parent.parent)
env_path = os.path.join(root_dir, '.env')
load_dotenv(env_path)

# YouTube API settings
API_SERVICE_NAME = 'youtube'
API_VERSION = 'v3'

# Scopes for full channel access including upload and read
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube"
]

def get_channel_paths(account_name: str, channel_name: str):
    """Get file paths for account and channel credentials."""
    config_dir = os.path.join(Path(__file__).resolve().parent.parent.parent, 'config', 'g_accounts')
    
    account_dir = os.path.join(config_dir, account_name)
    client_file = os.path.join(account_dir, 'client.json')
    
    channel_dir = os.path.join(account_dir, 'channels', channel_name)
    credentials_file = os.path.join(channel_dir, 'credentials.json')
    
    return client_file, credentials_file

def get_niche_youtube_config(niche_name: str):
    """Get YouTube account/channel config from niche."""
    config_dir = os.path.join(Path(__file__).resolve().parent.parent.parent, 'config')
    niche_file = os.path.join(config_dir, 'niches', f'{niche_name}.json')
    
    if not os.path.exists(niche_file):
        raise FileNotFoundError(f"Niche config '{niche_file}' not found.")
        
    with open(niche_file, 'r') as f:
        niche_config = json.load(f)
        
    if 'youtube' not in niche_config:
        raise ValueError(f"YouTube config not found in niche '{niche_name}'")
        
    return niche_config['youtube']['account'], niche_config['youtube']['channel']

def get_authenticated_service(account_name: str, channel_name: str):
    """Authenticate and return YouTube API service for specific account/channel."""
    client_file, credentials_file = get_channel_paths(account_name, channel_name)
    
    if not os.path.exists(client_file):
        raise FileNotFoundError(f"Client file not found: {client_file}")
    
    creds = None
    
    if os.path.exists(credentials_file):
        creds = Credentials.from_authorized_user_file(credentials_file, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(client_file):
                print(f"ERROR: {client_file} not found.")
                sys.exit(1)

            flow = InstalledAppFlow.from_client_secrets_file(client_file, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(credentials_file, 'w') as token:
            token.write(creds.to_json())

    try:
        return build(API_SERVICE_NAME, API_VERSION, credentials=creds)
    except HttpError as e:
        print(f"Error building YouTube service: {e}")
        return None

def parse_schedule_time(schedule_str):
    """Parse schedule time string into ISO 8601 format."""
    if schedule_str.startswith("in "):
        try:
            duration_str = schedule_str[3:]
            if duration_str.endswith('h'):
                hours = int(duration_str[:-1])
                future = datetime.now(timezone.utc) + timedelta(hours=hours)
                return future.isoformat()
        except Exception:
            return None
    else:
        try:
            dt = datetime.fromisoformat(schedule_str.replace('Z', '+00:00'))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.isoformat()
        except ValueError:
            return None
    return None

def upload_thumbnail(service, video_id, thumbnail_path):
    """Upload custom thumbnail for a video."""
    if not os.path.exists(thumbnail_path):
        print(f"WARNING: Thumbnail file '{thumbnail_path}' not found. Skipping thumbnail upload.")
        return False
    
    try:
        print(f"Uploading thumbnail: {thumbnail_path}")
        service.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path)
        ).execute()
        print("✅ Thumbnail uploaded successfully!")
        return True
    except HttpError as e:
        print(f"❌ Failed to upload thumbnail: {e}")
        return False

def upload_video(service, video_file_path, metadata, publish_at=None):
    """Upload video and ensure it appears on channel."""
    if not os.path.exists(video_file_path):
        print(f"ERROR: Video file '{video_file_path}' not found.")
        return False

    media = MediaFileUpload(video_file_path, chunksize=1024*1024, resumable=True)

    video_title = metadata.get('title', 'Untitled Video')
    video_description = metadata.get('description', '')
    video_tags = metadata.get('tags', [])
    video_category_id = '22'  # People & Blogs
    
    # Read privacy status from environment variable, default to 'private'
    privacy_status = os.getenv('YOUTUBE_PRIVACY_STATUS', 'private').lower()
    if privacy_status not in ['public', 'private', 'unlisted']:
        print(f"Warning: Invalid YOUTUBE_PRIVACY_STATUS '{privacy_status}' in .env. Defaulting to 'private'.")
        privacy_status = 'private'

    video_status = {
        'privacyStatus': privacy_status,
        'madeForKids': False
    }

    if publish_at:
        video_status['publishAt'] = publish_at

    body = {
        'snippet': {
            'title': video_title,
            'description': video_description,
            'tags': video_tags,
            'categoryId': video_category_id
        },
        'status': video_status
    }

    print(f"Uploading video: {video_title}")
    max_retries = 3
    retry_delay = 5

    for attempt in range(max_retries):
        try:
            request = service.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    print(f"Upload {int(status.progress() * 100)}% complete.")

            print(f"Video upload chunking complete. Final response processing...")
            print(f"Raw API response: {response}") # Added for debugging
            if 'id' in response:
                video_id = response['id']
                print(f"Successfully uploaded video with ID: {video_id}")
                print(f"View your video at: https://www.youtube.com/watch?v={video_id}")
                
                # Upload thumbnail if available
                remotion_dir = os.path.join(Path(__file__).resolve().parent.parent.parent, 'remotion')
                thumbnail_path = os.path.join(remotion_dir, 'public', 'generatedThumbnail', 'generated_thumbnail.png')
                upload_thumbnail(service, video_id, thumbnail_path)
                
                print("\n--- Full Video Information ---")
                print(json.dumps(response, indent=2))
                print("------------------------------")
                return True
            else:
                print("Upload failed: No video ID returned.")
                return False

        except (HttpError, TimeoutError, OSError) as e:
            print(f'Upload attempt {attempt + 1} failed: {e}')
            if attempt < max_retries - 1:
                print(f'Retrying in {retry_delay} seconds...')
                time.sleep(retry_delay)
                retry_delay *= 2
            else:
                print('Max retries reached. Upload failed.')
                return False

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Upload video to YouTube channel")
    
    # Option 1: Specify niche (automatically gets account/channel)
    parser.add_argument("--niche", help="Niche name (automatically gets account/channel from config)")
    
    # Option 2: Specify account/channel directly
    parser.add_argument("--account", help="Google account name")
    parser.add_argument("--channel", help="Channel name")
    
    parser.add_argument("--video", default="remotion/public/ResultVideo/product.mp4", help="Video file path")
    parser.add_argument("--metadata", help="Metadata file path (defaults to generated metadata)")
    parser.add_argument("--schedule", help="Schedule time (e.g., 'in 2h', '2024-12-25 15:30')")
    
    args = parser.parse_args()
    
    # Determine account and channel
    try:
        if args.niche:
            # Get account/channel from niche config
            account, channel = get_niche_youtube_config(args.niche)
            print(f"Using niche '{args.niche}' -> account: {account}, channel: {channel}")
            
        elif args.account and args.channel:
            # Use directly specified account/channel
            account = args.account
            channel = args.channel
        else:
            print("ERROR: Must specify either --niche OR both --account and --channel")
            return
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}")
        return
    
    # Default metadata file path
    if not args.metadata:
        remotion_dir = os.path.join(Path(__file__).resolve().parent.parent.parent, 'remotion')
        metadata_file = os.path.join(remotion_dir, 'public', 'metadata', 'generated_ytb_metadata.json')
    else:
        metadata_file = args.metadata
    
    schedule_time = None
    if args.schedule:
        schedule_time = parse_schedule_time(args.schedule)
        if schedule_time:
            print(f"Video will be scheduled for: {schedule_time}")
        else:
            print("Failed to parse schedule time. Uploading immediately.")

    if not os.path.exists(metadata_file):
        print(f"ERROR: Metadata file '{metadata_file}' not found.")
        return

    with open(metadata_file, 'r', encoding='utf-8') as f:
        metadata = json.load(f)

    service = get_authenticated_service(account, channel)
    if not service:
        print("Failed to authenticate with YouTube API.")
        return

    action = "scheduled" if schedule_time else "uploaded"
    upload_result = upload_video(service, args.video, metadata, schedule_time)

    if isinstance(upload_result, dict) and upload_result.get('video_id'):
        print(f"Video {action} successfully to {account}/{channel}!")
        print(f"Video URL: https://youtube.com/watch?v={upload_result['video_id']}")
    else:
        print(f"Failed to {action} video.")

if __name__ == '__main__':
    main()
