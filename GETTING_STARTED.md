# Getting Started with YouTube Channel Downloader

This guide will help you set up and start using the YouTube Channel Downloader in just a few minutes.

## Quick Start (5 minutes)

### Step 1: Install Dependencies

```bash
# Navigate to the project directory
cd "Youtube Downloader"

# Install Python packages
pip install -r requirements.txt
```

### Step 2: Ensure FFmpeg is Installed

**Windows:**
1. Download from https://ffmpeg.org/download.html
2. Extract to a known location
3. Add to your PATH or place in the project directory

**Mac:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt-get install ffmpeg
```

Verify installation:
```bash
ffmpeg -version
```

### Step 3: Launch the GUI

```bash
python run_gui.py
```

You should see a clean, modern window appear!

## Using the GUI

### Scenario 1: Download an Entire Channel

1. **Enter Channel URL**
   - Copy any YouTube channel URL
   - Paste into "Channel URL" field
   - Examples:
     - `https://www.youtube.com/@channelname/videos`
     - `https://www.youtube.com/channel/UCxxxxxxxxxx/videos`

2. **Set Output Directory** (Optional)
   - Default: Your Downloads folder
   - Click "Browse" to choose a different location

3. **Click "Harvest Channel"**
   - Wait while the app extracts video information
   - You'll see the process in the log on the right
   - This doesn't download videos, just gets the list

4. **Select Videos to Download**
   - All videos are checked by default
   - Uncheck videos you don't want
   - Use "Select All" / "Deselect All" buttons for quick actions
   - Use "Search" to find videos by title

5. **Click "Download Selected Videos"**
   - The app will download and convert all selected videos
   - Watch the real-time log for progress
   - Grab a coffee - this takes time depending on channel size!

### Scenario 2: Download Only Certain Videos

1. Harvest the channel (same as above)

2. **Search for Videos**
   - Type in the search box to filter by title
   - Only matching videos appear

3. **Manually Select Videos**
   - Uncheck videos you don't want
   - For example: keep only music videos, remove shorts

4. **Download Selected Videos**
   - Only your selected videos will be downloaded

### Scenario 3: Use Advanced Options

#### Sleep Between Downloads
- **Why**: YouTube may rate-limit rapid requests
- **How**: Adjust "Sleep between videos" spinner (default: 2 seconds)
- **When**: Increase to 5+ seconds if getting timeouts

#### Use Cookies for Authentication
- **Why**: Access age-restricted or private videos
- **How**:
  1. Install "Get cookies.txt LOCALLY" extension (Chrome) or similar (Firefox)
  2. Visit the YouTube channel you want to download
  3. Export cookies using the extension
  4. Save as `cookies.txt` in the project folder
  5. Check "Use cookies for authentication" in the GUI

#### Use Proxy
- **Why**: Bypass regional restrictions or IP-based blocking
- **How**:
  1. Check "Use proxy"
  2. Enter proxy URL: `http://proxy.example.com:8080`
  3. Make sure proxy is working and accessible

## Using the CLI (Command Line)

If you prefer command line:

```bash
# Download entire channel to default directory
python youtube_channel_downloader.py "https://www.youtube.com/@channelname/videos"

# Download to specific directory
python youtube_channel_downloader.py "https://www.youtube.com/@channelname/videos" "D:/MyDownloads"
```

Note: CLI mode doesn't have selective downloading. Use GUI for that feature.

## Understanding the Output

After downloading, you'll have this structure:

```
D:/MyDownloads/channelname/
├── webm/
│   ├── Video Title 1.webm
│   ├── Video Title 2.webm
│   └── ...
├── mp3/
│   ├── Video Title 1.mp3
│   ├── Video Title 2.mp3
│   └── ...
└── thumbnails/
    ├── Video Title 1.jpg
    ├── Video Title 2.jpg
    └── ...
```

- **webm folder**: Original downloaded videos
- **mp3 folder**: Audio extracted to MP3 format (320kbps)
- **thumbnails folder**: Video thumbnails

## Understanding the Log

The log shows different message types with colors:

- 🔵 **INFO** (Black): General information
- 🟡 **WARNING** (Orange): Something unexpected but handled
- 🔴 **ERROR** (Red): Something went wrong
- 🟢 **SUCCESS** (Green): Task completed successfully

Example log:
```
[14:32:15] INFO: Starting channel harvest...
[14:32:18] INFO: Found video 1: Best Compilation Ever (5:43)
[14:32:20] INFO: Found video 2: How To Guide (12:15)
[14:32:22] INFO: Harvested 2 videos from channel
[14:32:23] SUCCESS: Successfully harvested 2 videos!
```

## Common Tasks

### Task: Stop a Download in Progress
- Click "Stop Download" button
- The downloader will finish current video and stop gracefully

### Task: Save Selected Videos for Later
- Use search to filter videos
- Use checkboxes to select/deselect
- Configuration is preserved in memory during session

### Task: Download Same Channel Again
1. Click "Harvest Channel" again
2. Only new videos will be re-downloaded (existing files skipped)
3. Perfect for channels you follow regularly!

### Task: Handle Download Failures
1. **Check the error in the log**
2. **Try these solutions in order**:
   - Click "Stop" then "Download Selected Videos" again
   - Increase sleep interval (Advanced Options)
   - Check your internet connection
   - Restart the application
   - Update yt-dlp: `pip install --upgrade yt-dlp`

## Tips & Tricks

### Speed Up Harvesting
- Harvest multiple channels in sequence
- App caches results during session

### Save Bandwidth
- Download only audio (MP3) if you don't need videos
- Use smaller sleep intervals if downloads are slow

### Better Organization
- Create custom output directories by channel theme
- Name directories clearly: "Music", "Education", "Streams"

### Reduce Blocking Risk
- Use reasonable sleep intervals (2-5 seconds)
- Don't download massive channels all at once
- Split into multiple sessions across different days

## Troubleshooting Quick Reference

| Problem | Solution |
|---------|----------|
| "Channel URL not found" | Check URL format, ensure it ends with `/videos` |
| "HTTP 403 Forbidden" | Try cookies, wait a while, or use proxy |
| "FFmpeg not found" | Install FFmpeg and ensure it's in PATH |
| "No videos found" | Channel might be private or URL might be wrong |
| "Download stuck" | Click Stop, increase sleep interval, try again |
| "Slow downloads" | Try reducing sleep interval to 1 second |
| "Audio conversion failed" | Ensure FFmpeg is properly installed |

## Next Steps

1. ✅ **Install dependencies** - `pip install -r requirements.txt`
2. ✅ **Install FFmpeg** - See instructions above
3. ✅ **Launch GUI** - `python run_gui.py`
4. ✅ **Harvest a channel** - Try with a small channel first!
5. 📚 **Read README_NEW.md** - For advanced features

## Questions?

Refer to:
- README_NEW.md - Detailed documentation
- Check log messages for specific error details
- Ensure all dependencies are installed: `pip list | grep yt-dlp`

## Common Success Scenarios

### Scenario 1: Downloaded 10 videos successfully
```
Congratulations! The basic setup is working perfectly.
Next: Try using cookies or proxy features.
```

### Scenario 2: Some downloads failed
```
This is normal! Check the log for specific errors.
Solution: Increase sleep interval and try again.
```

### Scenario 3: Downloaded entire 50+ video channel
```
Excellent! Everything is working great.
Next: Try downloading multiple channels or use advanced options.
```

## Performance Expectations

| Channel Size | Expected Time | Tips |
|------|------|------|
| 1-5 videos | 2-5 minutes | Quick test |
| 5-20 videos | 10-30 minutes | Good for most users |
| 20-50 videos | 30-90 minutes | Consider overnight |
| 50-100 videos | 2-4 hours | Download in batches |
| 100+ videos | 4+ hours | Use selective download |

## You're Ready!

Start with a small channel to test everything works, then scale up. The app handles everything else!

Happy downloading! 🎉
