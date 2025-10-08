#!/usr/bin/env python3
"""
Setup script to generate YouTube channel credentials for each channel.
This script will run the OAuth flow for each channel and save the credentials.
"""

import os
import json
import sys
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent / "src")
if src_dir not in sys.path:
    sys.path.append(src_dir)

from generators.ytb_uploader import get_channel_paths

# YouTube API scopes
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube"
]

def setup_channel_credentials(account_name, channel_name):
    """
    Set up OAuth credentials for a specific channel.
    """
    print(f"\n=== Setting up credentials for {account_name}/{channel_name} ===")
    
    # Get file paths
    client_file, credentials_file = get_channel_paths(account_name, channel_name)
    
    # Check if client.json exists
    if not os.path.exists(client_file):
        print(f"ERROR: Client file not found: {client_file}")
        print("Please make sure you've placed the client.json file from Google Cloud Console.")
        return False
    
    # Check if credentials already exist
    if os.path.exists(credentials_file):
        response = input(f"Credentials already exist for {channel_name}. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("Skipping...")
            return True
    
    try:
        # Create the OAuth flow
        flow = InstalledAppFlow.from_client_secrets_file(client_file, SCOPES)
        
        print(f"\nStarting OAuth flow for channel: {channel_name}")
        print("This will open a web browser for authentication...")
        print("Please authenticate with the Google account that owns this YouTube channel.")
        
        # Run the OAuth flow
        credentials = flow.run_local_server(port=0)
        
        # Ensure the directory exists
        os.makedirs(os.path.dirname(credentials_file), exist_ok=True)
        
        # Save credentials
        with open(credentials_file, 'w') as f:
            f.write(credentials.to_json())
        
        print(f"✅ Credentials saved successfully: {credentials_file}")
        return True
        
    except Exception as e:
        print(f"❌ Error setting up credentials: {str(e)}")
        return False

def main():
    """Main setup function."""
    print("🔧 YouTube Channel Credentials Setup")
    print("=" * 50)
    
    # Default channels for googleAccount_1
    default_channels = [
        ("googleAccount_1", "honesty_first"),
        ("googleAccount_1", "true_crime"), 
        ("googleAccount_1", "sleepy_trip")
    ]
    
    print("Available setup options:")
    print("1. Setup all default channels (honesty_first, true_crime, sleepy_trip)")
    print("2. Setup specific channel")
    print("3. Custom account/channel")
    
    choice = input("\nSelect option (1-3): ").strip()
    
    if choice == "1":
        # Setup all default channels
        success_count = 0
        for account, channel in default_channels:
            if setup_channel_credentials(account, channel):
                success_count += 1
        
        print(f"\n🎉 Setup complete! {success_count}/{len(default_channels)} channels configured.")
        
    elif choice == "2":
        # Setup specific channel from defaults
        print("\nAvailable channels:")
        for i, (account, channel) in enumerate(default_channels, 1):
            print(f"{i}. {account}/{channel}")
        
        try:
            channel_choice = int(input("Select channel number: ")) - 1
            if 0 <= channel_choice < len(default_channels):
                account, channel = default_channels[channel_choice]
                setup_channel_credentials(account, channel)
            else:
                print("Invalid choice.")
        except ValueError:
            print("Invalid input.")
            
    elif choice == "3":
        # Custom setup
        account = input("Enter account name (e.g., googleAccount_1): ").strip()
        channel = input("Enter channel name: ").strip()
        
        if account and channel:
            setup_channel_credentials(account, channel)
        else:
            print("Both account and channel names are required.")
    
    else:
        print("Invalid choice.")

if __name__ == "__main__":
    main()