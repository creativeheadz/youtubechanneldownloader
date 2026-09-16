#!/usr/bin/env python3
"""
Test script for YouTube API integration
Tests the official YouTube API v3 client with the provided API key
"""

import os
import sys
from pathlib import Path

from youtube_api import YouTubeAPIClient

# Read the key the way the app does - first line of .env, or the environment -
# so no key ever sits in a file that gets committed.
env_file = Path(__file__).with_name('.env')
API_KEY = os.environ.get('YOUTUBE_API_KEY', '')
if not API_KEY and env_file.exists():
    API_KEY = next((line.strip() for line in env_file.read_text().splitlines()
                    if line.strip()), '')
if not API_KEY:
    print("No API key found. Put one in .env or set YOUTUBE_API_KEY.")
    sys.exit(1)

def test_api_client():
    """Test the YouTube API client."""
    print("=" * 60)
    print("YouTube API v3 Integration Test")
    print("=" * 60)

    try:
        # Initialize the API client
        print("\n1. Initializing YouTube API client...")
        client = YouTubeAPIClient(API_KEY)
        print("✓ API client initialized successfully")

        # Test with a sample channel
        print("\n2. Testing channel harvesting...")
        print("   Using sample channel: @YouTube")

        # You can test with any of these formats:
        # - Full URL: https://www.youtube.com/@YouTube
        # - Handle: @YouTube
        # - Channel ID: UCkRfArvrzheW2E7b6SVV6vQ

        channel_identifier = "@YouTube"
        videos = client.get_channel_videos(channel_identifier, max_results=10)

        if videos:
            print(f"✓ Successfully fetched {len(videos)} videos")
            print("\n   Sample videos:")
            for i, video in enumerate(videos[:3], 1):
                duration_mins = video['duration'] // 60
                print(f"   {i}. {video['title'][:60]}")
                print(f"      ID: {video['id']}")
                print(f"      Duration: {duration_mins} minutes")
                print(f"      Views: {video['view_count']:,}")
                print(f"      Published: {video['upload_date']}")
        else:
            print("✗ No videos found")
            return False

        # Test channel info
        print("\n3. Testing channel info retrieval...")
        channel_info = client.get_channel_info(channel_identifier)

        if channel_info:
            print(f"✓ Channel info retrieved:")
            print(f"   Title: {channel_info['title']}")
            print(f"   Total Videos: {channel_info['video_count']}")
            print(f"   Subscribers: {channel_info['subscriber_count']}")
            print(f"   Total Views: {channel_info['view_count']}")
        else:
            print("✗ Failed to get channel info")
            return False

        print("\n" + "=" * 60)
        print("✓ All tests passed! API integration is working correctly.")
        print("=" * 60)
        return True

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_api_client()
    sys.exit(0 if success else 1)
