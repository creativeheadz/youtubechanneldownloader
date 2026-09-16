#!/usr/bin/env python3
"""
Test script to diagnose yt-dlp download issues
Run this directly to test if yt-dlp can download videos

Note: Some videos require a PO Token for download. You can:
1. Use --extractor-args "youtube:po_token=DEFAULT" to auto-extract from browser
2. Try a different video
3. Install browser extension for automatic token extraction
"""

import os
import sys
from pathlib import Path
from yt_dlp import YoutubeDL

# Test video URL (replace with one from your error log)
TEST_VIDEO_URL = "https://www.youtube.com/watch?v=Og2uIO0Co14"
# Alternative: try a different video that might not have restrictions
# TEST_VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll - usually works

# Output directory for test
TEST_OUTPUT_DIR = Path(__file__).parent / "test_downloads"
TEST_OUTPUT_DIR.mkdir(exist_ok=True)

# Test options - trying with 'ios' client to bypass SABR restrictions
test_options = {
    'format': 'bestvideo+bestaudio/best',
    'outtmpl': str(TEST_OUTPUT_DIR / '%(title)s.%(ext)s'),
    'verbose': True,  # Enable verbose output
    'no_warnings': False,
    'socket_timeout': 30,
    'retries': 10,
    'fragment_retries': 10,
    'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-us,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    },
    'extractor_args': {'youtube': {'player_client': ['ios', 'web']}},  # Try iOS first, then web
    'allow_unplayable_formats': True,  # Allow formats that might have playback restrictions
}

print("=" * 60)
print("YT-DLP Download Test")
print("=" * 60)
print(f"Video URL: {TEST_VIDEO_URL}")
print(f"Output directory: {TEST_OUTPUT_DIR}")
print()

# Try to extract PO token automatically
print("Attempting to extract PO token from browser...")
try:
    # This requires selenium or pyppeteer to be installed
    from yt_dlp.extractor.youtube import YoutubeBaseInfoExtractor
    po_token = None
    try:
        # Try to get PO token using yt-dlp's built-in method
        import subprocess
        result = subprocess.run(
            [sys.executable, '-m', 'yt_dlp', '--extractor-args', 'youtube:po_token=DEFAULT', '--dump-json', TEST_VIDEO_URL],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            print("✓ PO token extracted successfully")
        else:
            print("Could not extract PO token from browser")
            print("  Make sure YouTube is open in your browser")
    except Exception as e:
        print(f"PO token extraction failed: {e}")
        print("  Will attempt download without PO token")

except ImportError:
    print("Note: PO token extraction requires additional dependencies")

print()

try:
    print("Attempting download...")
    with YoutubeDL(test_options) as ydl:
        result = ydl.download([TEST_VIDEO_URL])

    if result == 0:
        print("\n" + "=" * 60)
        print("SUCCESS! Download completed without errors.")
        print("=" * 60)

        # Check what files were created
        downloaded_files = list(TEST_OUTPUT_DIR.glob("*"))
        print(f"\nFiles created: {len(downloaded_files)}")
        for f in downloaded_files:
            print(f"  - {f.name} ({f.stat().st_size / 1024 / 1024:.2f} MB)")
    else:
        print("\n" + "=" * 60)
        print(f"Download failed with code: {result}")
        print("=" * 60)

except Exception as e:
    print("\n" + "=" * 60)
    print(f"ERROR: {type(e).__name__}")
    print("=" * 60)
    print(f"\n{e}\n")
    import traceback
    traceback.print_exc()
