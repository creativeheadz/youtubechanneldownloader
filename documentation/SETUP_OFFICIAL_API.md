# YouTube Official API Integration Setup Guide

This guide explains how to set up and use the YouTube Downloader with the official YouTube API v3.

## What Changed

The YouTube Downloader has been upgraded to support the **official YouTube API v3**. This provides several advantages:

### Benefits of Official API
- ✅ **Official Support**: Uses Google's official API (no scraping)
- ✅ **Better Reliability**: Doesn't break when YouTube changes its website
- ✅ **Rich Metadata**: Access to view counts, like counts, comment counts, upload dates, etc.
- ✅ **Rate Limiting**: Proper quota system instead of IP-based blocking
- ✅ **Channel Handle Support**: Works with @channel_name format directly
- ✅ **Automatic Fallback**: Falls back to yt-dlp if API is not configured

### How It Works

1. **Harvest Phase** (uses official API if available):
   - Fetches channel information via API
   - Gets all video metadata without downloading
   - Displays video list with titles, durations, view counts, etc.

2. **Download Phase** (still uses yt-dlp):
   - Downloads actual video files using yt-dlp
   - Converts to MP3 using FFmpeg
   - Extracts thumbnails

## Installation Steps

### 1. Install Python Dependencies

First, install the required packages using your preferred method:

#### Option A: Using pip (with --break-system-packages on Debian/Ubuntu)
```bash
pip install -r requirements.txt --break-system-packages
```

#### Option B: Using a Virtual Environment (Recommended)
```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Option C: Using apt (Debian/Ubuntu)
```bash
sudo apt install python3-google-api-client python3-yt-dlp python3-ffmpeg
```

### 2. Get Your YouTube API Key

To use the official YouTube API, you need an API key from Google Cloud Console:

1. **Go to Google Cloud Console**: https://console.cloud.google.com/
2. **Create a new project** or select an existing one
3. **Enable YouTube Data API v3**:
   - Click "Enable APIs and Services"
   - Search for "YouTube Data API v3"
   - Click "Enable"
4. **Create an API Key**:
   - Go to "Credentials" in the left sidebar
   - Click "Create Credentials" → "API Key"
   - Copy your API key
   - (Optional) Restrict the key to IP addresses for security

**Your API Key**: `YOUR_API_KEY_HERE`

### 3. Configure the Downloader

#### Using the GUI

1. Launch the application:
   ```bash
   python3 run_gui.py
   ```

2. In the "Advanced Options" section, paste your API key in the "YouTube API Key" field
3. The key is optional - if not provided, the app will fall back to yt-dlp

#### Using Command Line

Set the API key in your config or environment:

```python
from downloader_core import YouTubeChannelDownloader, DownloadConfig

config = DownloadConfig()
config.youtube_api_key = "YOUR_API_KEY_HERE"

downloader = YouTubeChannelDownloader(config)
videos = downloader.harvest_channel_info("@YourChannelHandle")
```

### 4. Test the Integration

Run the test script to verify everything is working:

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
   1. Video Title Here
      ID: xxxxxxxxxxxxx
      Duration: 12 minutes
      Views: 1,234,567
      Published: 2024-10-30
...
```

## Features Enabled by Official API

### 1. Channel Information
When you provide a channel identifier, the API client can now extract:
- Channel title and description
- Subscriber count
- Total view count
- Total video count
- Custom URL
- Channel thumbnail

### 2. Enhanced Video Metadata
For each video, you get:
- Video ID and URL
- Title and description
- Duration (in seconds)
- Upload date (YYYY-MM-DD format)
- View count
- Like count
- Comment count
- Published timestamp
- Thumbnail URL

### 3. Multiple Channel Format Support
The API works with multiple input formats:
- Full URL: `https://www.youtube.com/@ChannelName`
- Channel handle: `@ChannelName`
- Channel ID: `UCxxxxxxxxxxxxxxxxxxxxxx`

## API Quotas

YouTube API has quotas to prevent abuse:

### Free Tier Quota
- **10,000 units per day**
- Typical operations cost:
  - Getting channel info: 3 units
  - Getting 50 videos: 100 units
  - Getting video details: 1 unit per video

### Quota Management
- Monitor your quota at: https://console.cloud.google.com/apis/api/youtube.googleapis.com/quotas
- If you hit the quota, wait until the next day (quotas reset at midnight PST)

### Tips to Reduce Quota Usage
- The app already batches requests efficiently
- Set max_results to what you actually need
- Reuse API clients instead of creating new ones

## Troubleshooting

### "ModuleNotFoundError: No module named 'googleapiclient'"
**Solution**: Install the package:
```bash
pip install google-api-python-client --break-system-packages
# Or use a virtual environment
```

### "Invalid API key" error
**Solution**:
1. Verify your API key is correct
2. Make sure the YouTube Data API v3 is enabled in Google Cloud Console
3. Check if the key is restricted to certain IPs (if so, allow your current IP)

### "Quota exceeded" error
**Solution**:
- Wait until quota resets (typically at midnight PST)
- Reduce batch sizes or frequency of requests
- Monitor your quota usage

### App falls back to yt-dlp without API key
**This is expected behavior**: If no API key is provided, the app automatically uses yt-dlp for harvesting. This still works fine but may be less reliable.

## CLI Usage

```bash
# Using the GUI (easiest)
python3 run_gui.py

# Using CLI with API key
python3 youtube_channel_downloader.py "https://www.youtube.com/@channelname" \
  --api-key "YOUR_API_KEY_HERE"

# Using CLI without API key (falls back to yt-dlp)
python3 youtube_channel_downloader.py "https://www.youtube.com/@channelname"
```

## File Structure

### New Files
- **`youtube_api.py`**: Official YouTube API v3 client implementation
- **`test_api_integration.py`**: Test script to verify API setup
- **`SETUP_OFFICIAL_API.md`**: This file

### Updated Files
- **`downloader_core.py`**: Added API key support in DownloadConfig, updated harvest_channel_info()
- **`gui_app.py`**: Added API key input field in Advanced Options
- **`requirements.txt`**: Added google-api-python-client>=2.100.0

## Example Workflow

```python
from downloader_core import YouTubeChannelDownloader, DownloadConfig

# Set up configuration with API key
config = DownloadConfig()
config.youtube_api_key = "YOUR_API_KEY_HERE"
config.sleep_interval = 2.0

# Create downloader
downloader = YouTubeChannelDownloader(config, log_callback=print)

# Harvest videos using official API
videos = downloader.harvest_channel_info("@TED")
print(f"Found {len(videos)} videos from TED channel")

# Display video information
for video in videos[:5]:
    print(f"- {video['title']} ({video['duration']} seconds)")
    print(f"  Views: {video['view_count']:,}")
    print(f"  Published: {video['upload_date']}")

# Download selected videos
downloader.download_channel_videos(
    "@TED",
    "downloads",
    video_ids_to_download=[v['id'] for v in videos[:5]]
)
```

## Security Notes

- **API Key Security**: Treat your API key like a password
  - Don't commit it to version control
  - Don't share it publicly
  - Rotate it if compromised
  - Restrict it to specific IPs in production

- **Rate Limiting**: The official API has proper quota limits
  - Much safer than scraping
  - Won't get you IP-banned
  - Fair usage guaranteed

## Support

For issues with:
- **YouTube API**: See https://developers.google.com/youtube/v3
- **yt-dlp**: See https://github.com/yt-dlp/yt-dlp
- **This downloader**: Check the documentation files

## License

This tool uses:
- YouTube API v3 (by Google)
- yt-dlp (GPL-3.0)
- FFmpeg (LGPL/GPL)

Respect copyright and terms of service when downloading videos.
