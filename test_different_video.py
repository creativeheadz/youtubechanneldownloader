#!/usr/bin/env python3
"""
Test with a different video to see if the issue is video-specific or global
"""

from pathlib import Path
from yt_dlp import YoutubeDL

# Test with a very popular, unrestricted video
TEST_VIDEOS = [
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "Rick Roll - Should always work"),
    ("https://www.youtube.com/watch?v=9bZkp7q19f0", "PSY - GANGNAM STYLE"),
    ("https://www.youtube.com/watch?v=Og2uIO0Co14", "Original problematic video"),
]

TEST_OUTPUT_DIR = Path(__file__).parent / "test_downloads"
TEST_OUTPUT_DIR.mkdir(exist_ok=True)

test_options = {
    'format': 'bestvideo+bestaudio/best',
    'outtmpl': str(TEST_OUTPUT_DIR / '%(title)s.%(ext)s'),
    'socket_timeout': 30,
    'retries': 5,
    'fragment_retries': 5,
    'cookies_from_browser': 'brave',
    'quiet': True,
    'no_warnings': True,
}

print("=" * 60)
print("Testing Multiple Videos")
print("=" * 60)
print()

for url, description in TEST_VIDEOS:
    print(f"Testing: {description}")
    print(f"URL: {url}")

    try:
        with YoutubeDL(test_options) as ydl:
            info = ydl.extract_info(url, download=False)
            print(f"✓ Video found: {info.get('title', 'Unknown')}")
            print(f"  Duration: {info.get('duration', 'Unknown')}s")
            print(f"  Available formats: {len(info.get('formats', []))}")

            # Try to download
            print(f"  Attempting download...")
            with YoutubeDL(test_options) as ydl2:
                ydl2.download([url])
            print(f"✓ SUCCESS - Downloaded!")

    except Exception as e:
        error_msg = str(e)
        if "403" in error_msg:
            print(f"✗ FAILED - HTTP 403 (Forbidden)")
        elif "404" in error_msg:
            print(f"✗ FAILED - Video not found")
        else:
            print(f"✗ FAILED - {type(e).__name__}: {error_msg[:80]}")

    print()

print("=" * 60)
print("Summary:")
print("- If Rick Roll works: Your IP/setup is fine, videos have individual restrictions")
print("- If all fail with 403: Your IP may be rate-limited by YouTube CDN")
print("- If all fail with other errors: Check your internet/yt-dlp setup")
print("=" * 60)
