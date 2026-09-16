#!/usr/bin/env python3
"""
Integration test - Test the actual downloader with browser cookies
"""

from pathlib import Path
from downloader_core import YouTubeChannelDownloader, DownloadConfig

# Test configuration
output_dir = Path(__file__).parent / "integration_test_downloads"
output_dir.mkdir(exist_ok=True)

# Create config with browser cookies enabled
config = DownloadConfig()
config.use_browser_cookies = True
config.browser_name = 'brave'
config.sleep_interval = 2

# Create downloader with logging
log_file = Path(__file__).parent / "integration_test.log"
downloader = YouTubeChannelDownloader(config=config, log_file=str(log_file))

print("=" * 60)
print("Integration Test - Download with Browser Cookies")
print("=" * 60)
print(f"Config: Browser={config.browser_name}, Cookies={config.use_browser_cookies}")
print(f"Output: {output_dir}")
print(f"Log file: {log_file}")
print()
print("Make sure you're logged into YouTube in Brave!")
print()

# Test video - Rick Roll (should work)
test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

try:
    print(f"Testing download from: {test_url}")
    print()

    # First, harvest channel info
    videos = downloader.harvest_channel_info(test_url)
    print(f"Found {len(videos)} video(s)")
    print()

    # Download the video
    if videos:
        video_ids = [v['id'] for v in videos[:1]]  # Download just first video for testing
        downloader.download_channel_videos(test_url, str(output_dir), video_ids)

        print()
        print("=" * 60)
        print("Test completed!")
        print(f"Check {output_dir} for downloads")
        print(f"Check {log_file} for detailed logs")
        print("=" * 60)

except Exception as e:
    print(f"ERROR: {e}")
    print()
    print("Check the log file for details:")
    print(f"  {log_file}")
