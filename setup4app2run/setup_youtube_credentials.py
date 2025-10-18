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

def discover_all_channels():
    """Discover all available account/channel combinations."""
    channels = []
    g_accounts_dir = Path(__file__).resolve().parent.parent / "config" / "g_accounts"
    
    if not g_accounts_dir.exists():
        return channels
    
    # Scan all Google accounts
    for account_dir in g_accounts_dir.iterdir():
        if account_dir.is_dir() and account_dir.name.startswith("googleAccount_"):
            account_name = account_dir.name
            channels_dir = account_dir / "channels"
            
            if channels_dir.exists():
                # Scan all channels in this account
                for channel_dir in channels_dir.iterdir():
                    if channel_dir.is_dir():
                        channel_name = channel_dir.name
                        channels.append((account_name, channel_name))
    
    return sorted(channels)

def main():
    """Main setup function."""
    print("🔧 YouTube Channel Credentials Setup")
    print("=" * 50)
    
    # Discover all available channels
    all_channels = discover_all_channels()
    
    if not all_channels:
        print("❌ No YouTube channels found in config/g_accounts/")
        print("Please make sure your account structure is set up correctly.")
        return
    
    # Default channels (first 3 from googleAccount_1 if they exist)
    default_channels = [(acc, ch) for acc, ch in all_channels if acc == "googleAccount_1"][:3]
    
    print("Available setup options:")
    print("1. Setup all default channels (honesty_first, true_crime, sleepy_trip)")
    print("2. Setup specific channel")
    print("3. Custom account/channel")
    print("4. Show all channels status")
    
    choice = input("\nSelect option (1-4): ").strip()
    
    if choice == "1":
        # Setup all default channels
        success_count = 0
        for account, channel in default_channels:
            if setup_channel_credentials(account, channel):
                success_count += 1
        
        print(f"\n🎉 Setup complete! {success_count}/{len(default_channels)} channels configured.")
        
    elif choice == "2":
        # Setup specific channel from all available
        print("\nAll available channels:")
        for i, (account, channel) in enumerate(all_channels, 1):
            print(f"{i}. {account}/{channel}")
        
        try:
            channel_choice = int(input("Select channel number: ")) - 1
            if 0 <= channel_choice < len(all_channels):
                account, channel = all_channels[channel_choice]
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
    
    elif choice == "4":
        # Show all channels status
        print(f"\n📋 All Available Channels ({len(all_channels)} found):")
        print("=" * 60)
        
        for account, channel in all_channels:
            try:
                client_file, credentials_file = get_channel_paths(account, channel)
                
                # Check client.json
                client_status = "✅" if os.path.exists(client_file) else "❌"
                
                # Check credentials
                creds_status = "✅" if os.path.exists(credentials_file) else "❌"
                
                print(f"{account}/{channel}")
                print(f"  Client.json: {client_status}")
                print(f"  Credentials: {creds_status}")
                print()
                
            except Exception as e:
                print(f"{account}/{channel}: Error - {str(e)}")
    
    else:
        print("Invalid choice.")

if __name__ == "__main__":
    main()