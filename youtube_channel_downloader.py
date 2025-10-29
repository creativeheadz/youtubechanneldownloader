#!/usr/bin/env python3
"""
YouTube Channel Downloader - CLI Interface
This is the command-line interface that wraps the core downloader module.

For the modern GUI, use: python run_gui.py

FIXES for HTTP 403 Forbidden errors:
- Added proper HTTP headers with User-Agent to appear as a real browser
- Increased socket timeout and retry attempts
- Updated yt-dlp to latest version (>=2024.10.0)
- Added cookies, proxy, and sleep interval support
- These changes help bypass YouTube's anti-scraping measures
"""

import sys
import re
from pathlib import Path
from downloader_core import YouTubeChannelDownloader, DownloadConfig


def main():
    """Main entry point for CLI."""
    if len(sys.argv) < 2:
        print("Usage: python youtube_channel_downloader.py <channel_url> [output_directory]")
        print("\nExample:")
        print("  python youtube_channel_downloader.py https://www.youtube.com/@Macroblank/videos")
        print("  python youtube_channel_downloader.py https://www.youtube.com/@Macroblank/videos my_downloads")
        print("\nFor GUI interface, use: python run_gui.py")
        sys.exit(1)

    channel_url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else str(Path.home() / "Downloads" / "YouTube")

    # Validate URL format
    if not re.search(r'youtube\.com/@|youtube\.com/channel/|youtube\.com/c/', channel_url):
        print("Error: Please provide a valid YouTube channel URL", file=sys.stderr)
        print("Examples:", file=sys.stderr)
        print("  https://www.youtube.com/@username/videos", file=sys.stderr)
        print("  https://www.youtube.com/channel/UC...", file=sys.stderr)
        sys.exit(1)

    # Create downloader with default config
    config = DownloadConfig()
    downloader = YouTubeChannelDownloader(config)

    # Download all videos
    downloader.download_channel_videos(channel_url, output_dir)


if __name__ == "__main__":
    main()
