#!/usr/bin/env python3
"""
Test downloading with browser cookies
This bypasses many YouTube restrictions by making requests appear to come from a logged-in user
"""

import sys
from pathlib import Path
from yt_dlp import YoutubeDL

TEST_VIDEO_URL = "https://www.youtube.com/watch?v=Og2uIO0Co14"
TEST_OUTPUT_DIR = Path(__file__).parent / "test_downloads"
TEST_OUTPUT_DIR.mkdir(exist_ok=True)

# Options with cookies from browser
test_options = {
    'format': 'bestvideo+bestaudio/best',
    'outtmpl': str(TEST_OUTPUT_DIR / '%(title)s.%(ext)s'),
    'verbose': True,
    'no_warnings': False,
    'socket_timeout': 30,
    'retries': 10,
    'fragment_retries': 10,
    'cookies_from_browser': 'brave',  # or 'firefox', 'edge', 'safari', 'chrome'
    'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-us,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    },
}

print("=" * 60)
print("YT-DLP Download Test with Browser Cookies")
print("=" * 60)
print(f"Video URL: {TEST_VIDEO_URL}")
print(f"Output directory: {TEST_OUTPUT_DIR}")
print(f"Browser: Brave")
print()
print("Make sure you are logged into YouTube in Brave!")
print()

try:
    print("Attempting download with browser cookies...")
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
            size_mb = f.stat().st_size / 1024 / 1024
            print(f"  - {f.name} ({size_mb:.2f} MB)")
    else:
        print("\n" + "=" * 60)
        print(f"Download failed with code: {result}")
        print("=" * 60)

except Exception as e:
    print("\n" + "=" * 60)
    print(f"ERROR: {type(e).__name__}")
    print("=" * 60)
    print(f"\n{e}\n")

    if "cookies" in str(e).lower():
        print("TROUBLESHOOTING:")
        print("1. Make sure you're logged into YouTube in Brave")
        print("2. Try a different browser: 'firefox', 'edge', 'chrome', 'safari'")
        print("3. Check that yt-dlp can access browser cookies")
