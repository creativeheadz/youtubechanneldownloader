#!/usr/bin/env python3
"""
YouTube Channel Downloader
Downloads all videos from a YouTube channel in two cycles:
1. First cycle: Download WebM videos with thumbnails
2. Second cycle: Extract MP3 audio files
"""

import os
import sys
import re
import subprocess
from pathlib import Path
from yt_dlp import YoutubeDL


def sanitize_filename(filename):
    """Remove or replace characters that are invalid in filenames."""
    # Replace invalid characters with underscore
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')
    return filename


def get_channel_name(url):
    """Extract channel name from URL."""
    # Extract the channel handle or ID from the URL
    match = re.search(r'@([^/]+)', url)
    if match:
        return sanitize_filename(match.group(1))

    # Try to get channel ID format
    match = re.search(r'/channel/([^/]+)', url)
    if match:
        return sanitize_filename(match.group(1))

    # Fallback to "channel"
    return "channel"


def download_channel_videos(channel_url, output_base_dir="downloads"):
    """
    Download all videos from a YouTube channel in two cycles:
    Cycle 1: Download WebM videos with thumbnails
    Cycle 2: Extract MP3 audio files

    Args:
        channel_url: URL of the YouTube channel (e.g., https://www.youtube.com/@username/videos)
        output_base_dir: Base directory where downloads will be stored
    """
    # Get channel name for folder creation
    channel_name = get_channel_name(channel_url)

    # Create output directories
    output_dir = Path(output_base_dir) / channel_name
    webm_dir = output_dir / "webm"
    mp3_dir = output_dir / "mp3"
    thumb_dir = output_dir / "thumbnails"

    webm_dir.mkdir(parents=True, exist_ok=True)
    mp3_dir.mkdir(parents=True, exist_ok=True)
    thumb_dir.mkdir(parents=True, exist_ok=True)

    print(f"Channel: {channel_name}")
    print(f"Output directory: {output_dir}")
    print("=" * 60)

    # Ensure we're getting the videos tab
    if not channel_url.endswith('/videos'):
        if channel_url.endswith('/'):
            channel_url = channel_url + 'videos'
        else:
            channel_url = channel_url + '/videos'

    # CYCLE 1: Download WebM videos with thumbnails
    print("\nCYCLE 1: Downloading WebM videos and thumbnails...")
    print("-" * 60)

    webm_opts = {
        'format': 'bestvideo[ext=webm]+bestaudio[ext=webm]/best[ext=webm]/best',
        'outtmpl': str(webm_dir / '%(title)s.%(ext)s'),
        'writethumbnail': True,
        'postprocessors': [{
            'key': 'FFmpegThumbnailsConvertor',
            'format': 'jpg',
        }],
        'ignoreerrors': True,
        'no_warnings': False,
        'quiet': False,
        'extract_flat': False,
        'playlistend': None,
        'continuedl': True,
        'noplaylist': False,
    }

    try:
        with YoutubeDL(webm_opts) as ydl:
            ydl.download([channel_url])

        print("\n" + "=" * 60)
        print("CYCLE 1 COMPLETE: WebM videos and thumbnails downloaded!")
        print(f"WebM files: {webm_dir.absolute()}")
        print("=" * 60)

    except Exception as e:
        print(f"Error in Cycle 1: {e}", file=sys.stderr)
        print("Continuing to Cycle 2...")

    # Move thumbnails to dedicated folder
    for thumb in webm_dir.glob("*.jpg"):
        dest = thumb_dir / thumb.name
        if not dest.exists():
            thumb.rename(dest)
        else:
            # If thumbnail already exists in destination, remove the source
            thumb.unlink()

    # CYCLE 2: Convert existing WebM files to MP3
    print("\nCYCLE 2: Converting WebM files to MP3...")
    print("-" * 60)

    # Get list of downloaded WebM files
    webm_files = list(webm_dir.glob("*.webm"))

    if not webm_files:
        print("No WebM files found to convert!")
        print("=" * 60)
    else:
        print(f"Found {len(webm_files)} WebM files to convert")

        converted = 0
        failed = 0

        for webm_file in webm_files:
            mp3_file = mp3_dir / f"{webm_file.stem}.mp3"

            # Skip if MP3 already exists
            if mp3_file.exists():
                print(f"Skipping (already exists): {webm_file.name}")
                continue

            print(f"Converting: {webm_file.name}")

            try:
                # Use FFmpeg to extract audio and convert to MP3
                subprocess.run([
                    'ffmpeg',
                    '-i', str(webm_file),
                    '-vn',  # No video
                    '-ar', '44100',  # Audio sample rate
                    '-ac', '2',  # Stereo
                    '-b:a', '320k',  # 320 kbps bitrate
                    str(mp3_file)
                ], check=True, capture_output=True)
                converted += 1
                print(f"  ✓ Converted successfully")

            except subprocess.CalledProcessError as e:
                failed += 1
                print(f"  ✗ Failed to convert: {e}", file=sys.stderr)
            except FileNotFoundError:
                print("\nError: FFmpeg not found!", file=sys.stderr)
                print("Please install FFmpeg to convert audio files.", file=sys.stderr)
                sys.exit(1)

        print("\n" + "=" * 60)
        print(f"CYCLE 2 COMPLETE: Converted {converted} files, {failed} failed")
        print(f"MP3 files: {mp3_dir.absolute()}")
        print("=" * 60)

    # Final summary
    print("\n" + "=" * 60)
    print("ALL DOWNLOADS COMPLETE!")
    print("=" * 60)
    print(f"WebM videos:  {webm_dir.absolute()}")
    print(f"MP3 audio:    {mp3_dir.absolute()}")
    print(f"Thumbnails:   {thumb_dir.absolute()}")
    print("=" * 60)


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python youtube_channel_downloader.py <channel_url> [output_directory]")
        print("\nExample:")
        print("  python youtube_channel_downloader.py https://www.youtube.com/@Macroblank/videos")
        print("  python youtube_channel_downloader.py https://www.youtube.com/@Macroblank/videos my_downloads")
        sys.exit(1)

    channel_url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "downloads"

    # Validate URL format
    if not re.search(r'youtube\.com/@|youtube\.com/channel/|youtube\.com/c/', channel_url):
        print("Error: Please provide a valid YouTube channel URL", file=sys.stderr)
        print("Examples:", file=sys.stderr)
        print("  https://www.youtube.com/@username/videos", file=sys.stderr)
        print("  https://www.youtube.com/channel/UC...", file=sys.stderr)
        sys.exit(1)

    download_channel_videos(channel_url, output_dir)


if __name__ == "__main__":
    main()
