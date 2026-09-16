# Quick Start: YouTube Official API Setup

Your API Key: `YOUR_API_KEY_HERE`

## 3-Minute Setup

### Step 1: Install Dependencies
```bash
pip install google-api-python-client --break-system-packages
```

Or if that doesn't work, use a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Launch the GUI
```bash
python3 run_gui.py
```

### Step 3: Add Your API Key
1. In the "Advanced Options" section
2. Paste this key: `YOUR_API_KEY_HERE`
3. That's it!

### Step 4: Use as Normal
1. Paste a YouTube channel URL (or @handle)
2. Click "Harvest Channel"
3. Watch the official API fetch videos much faster
4. Select videos and download

## What You Get

With the official API, you now have:
- ✅ View counts for each video
- ✅ Like counts (not available via yt-dlp)
- ✅ Comment counts (not available via yt-dlp)
- ✅ Faster, more reliable harvesting
- ✅ Works with @handle format directly
- ✅ Better error messages

## No API Key? No Problem!

If you don't provide an API key, the app automatically falls back to the old yt-dlp method. Everything still works, just without the extra metadata.

## Test It

```bash
python3 test_api_integration.py
```

Expected output:
```
============================================================
YouTube API v3 Integration Test
============================================================

1. Initializing YouTube API client...
✓ API client initialized successfully

2. Testing channel harvesting...
   Using sample channel: @YouTube
✓ Successfully fetched 10 videos

   Sample videos:
   1. Video Title
      ID: xxxxxxxxxxxxx
      Duration: 12 minutes
      Views: 1,234,567
      Published: 2024-10-30
...
✓ All tests passed!
```

## Code Example

```python
from downloader_core import YouTubeChannelDownloader, DownloadConfig

# Set up with API key
config = DownloadConfig()
config.youtube_api_key = "YOUR_API_KEY_HERE"

# Create downloader
downloader = YouTubeChannelDownloader(config)

# Harvest videos (uses official API!)
videos = downloader.harvest_channel_info("@TED")

# Download them
downloader.download_channel_videos("@TED", "downloads")
```

## Supported Channel Formats

All of these work now:
```
https://www.youtube.com/@ChannelName    # Full URL
@ChannelName                             # Just the handle
UCxxxxxxxxxxxxxxxxxxxxxx                 # Channel ID
```

## API Key Security

⚠️ **Important**: This API key is used only for reading channel data. It:
- Cannot download videos directly
- Cannot delete anything
- Cannot access private content
- Only reads public channel information

Keep it in a safe place, but there's no critical security risk if it's exposed (just quota risk).

## What If It Doesn't Work?

### "ModuleNotFoundError: No module named 'googleapiclient'"
```bash
pip install google-api-python-client --break-system-packages
```

### "Invalid API key"
- Verify the key is correct: `YOUR_API_KEY_HERE`
- Make sure YouTube Data API v3 is enabled in Google Cloud Console
- Check for any IP restrictions

### App still using yt-dlp
- This is fine! It means either:
  - You didn't paste the key yet
  - The key isn't configured
  - The API initialization failed
- App works great either way, just with less metadata

## Daily Quota

- You get 10,000 quota units per day
- A typical channel harvest uses ~100-300 units
- Meaning you can harvest ~30-100 channels per day
- Quota resets at midnight PST

## That's It!

Your YouTube Downloader now uses the official API. Enjoy better harvesting! 🎉

For detailed info, see: `SETUP_OFFICIAL_API.md` or `API_MIGRATION_SUMMARY.md`
