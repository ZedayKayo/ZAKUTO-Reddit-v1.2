#!/usr/bin/env python3
"""Test YouTube upload functionality."""

import os
import sys
import json
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generators.ytb_uploader import upload_video, get_niche_youtube_config, get_authenticated_service

def test_upload(niche_name: str):
    """Test uploading an existing video with its metadata."""
    try:
        # Get paths
        video_path = os.path.join(Path(__file__).resolve().parent.parent.parent, 
                                "remotion", "public", "ResultVideo", "product.mp4")
        metadata_path = os.path.join(Path(__file__).resolve().parent.parent.parent,
                                   "remotion", "public", "metadata", "generated_ytb_metadata.json")
        
        # Verify files exist
        if not os.path.exists(video_path):
            print(f"❌ Video file not found: {video_path}")
            return False
        if not os.path.exists(metadata_path):
            print(f"❌ Metadata file not found: {metadata_path}")
            return False
            
        # Load metadata
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
            print(f"📄 Loaded metadata - Title: {metadata.get('title', 'N/A')}")
        
        # Get YouTube config and service
        print(f"\n🔍 Getting YouTube config for niche: {niche_name}")
        account_name, channel_name = get_niche_youtube_config(niche_name)
        print(f"📺 Using YouTube account: {account_name}, channel: {channel_name}")
        
        print("\n🔑 Authenticating with YouTube...")
        service = get_authenticated_service(account_name, channel_name)
        if not service:
            print("❌ Failed to authenticate with YouTube")
            return False
        
        # Upload video
        print("\n📤 Uploading video to YouTube...")
        upload_video(service, video_path, metadata)
        print("✅ Video uploaded successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error during upload test: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Test YouTube upload functionality")
    parser.add_argument('--niche', required=True, help='Name of the niche to use for YouTube config')
    
    args = parser.parse_args()
    exit(0 if test_upload(args.niche) else 1)