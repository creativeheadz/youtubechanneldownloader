# Setup Checklist - YouTube Channel Downloader

Complete this checklist to ensure everything is properly configured and ready to use.

## Pre-Installation

- [ ] You have Python 3.7 or higher installed
  - Check: Open terminal/command prompt and run: `python --version`
  - Expected output: `Python 3.X.X` (3.7 or higher)

- [ ] You have pip package manager installed
  - Check: Run `pip --version`
  - Expected output: `pip X.X.X from...`

- [ ] You have admin/sudo access to install packages
  - Check: Can you run `pip install requests` without permission errors?

- [ ] You have internet connection
  - Required to download Python packages and harvest channel data


## Installation Steps

### Step 1: Install Python Dependencies

- [ ] Navigate to project folder
  ```bash
  cd "Youtube Downloader"
  ```

- [ ] Install requirements
  ```bash
  pip install -r requirements.txt
  ```

- [ ] Verify installation
  ```bash
  pip list | grep yt-dlp
  ```
  Expected: `yt-dlp 2024.X.X`

### Step 2: Install FFmpeg

#### Windows Users

- [ ] Download FFmpeg
  - Visit: https://ffmpeg.org/download.html
  - Download static build

- [ ] Extract FFmpeg
  - Extract to a permanent location (e.g., C:\ffmpeg)
  - Don't put in temp folder

- [ ] Add to PATH
  - Open Environment Variables (Windows Key + X → System)
  - Click "Environment Variables"
  - Under "Path", click "Edit" and add FFmpeg bin folder
  - Example: `C:\ffmpeg\bin`

- [ ] Verify installation
  ```bash
  ffmpeg -version
  ```
  Expected: FFmpeg version information

#### Mac Users

- [ ] Install Homebrew (if not already installed)
  ```bash
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  ```

- [ ] Install FFmpeg
  ```bash
  brew install ffmpeg
  ```

- [ ] Verify installation
  ```bash
  ffmpeg -version
  ```
  Expected: FFmpeg version information

#### Linux Users (Ubuntu/Debian)

- [ ] Install FFmpeg
  ```bash
  sudo apt-get update
  sudo apt-get install ffmpeg
  ```

- [ ] Verify installation
  ```bash
  ffmpeg -version
  ```
  Expected: FFmpeg version information


## Verification Steps

### Verify Python Environment

- [ ] Python version is correct
  ```bash
  python --version
  ```
  Should be 3.7 or higher

- [ ] yt-dlp is installed
  ```bash
  python -m yt_dlp --version
  ```
  Should show version 2024.X.X or higher

- [ ] FFmpeg is accessible
  ```bash
  ffmpeg -version
  ```
  Should show FFmpeg version information

- [ ] Project directory structure is correct
  ```bash
  ls -la
  ```
  Should show these files:
  - [ ] run_gui.py
  - [ ] gui_app.py
  - [ ] downloader_core.py
  - [ ] youtube_channel_downloader.py
  - [ ] requirements.txt


## First Launch

### GUI Launch

- [ ] Run the GUI application
  ```bash
  python run_gui.py
  ```

- [ ] Verify GUI window appears
  - Should see a titled window "YouTube Channel Downloader"
  - Should have input fields and buttons

- [ ] GUI has all components
  - [ ] Channel URL input field
  - [ ] Output directory input and browse button
  - [ ] Advanced options section
  - [ ] Video list area
  - [ ] Log display area
  - [ ] Control buttons (Harvest, Download, Stop)


## Configuration (Optional)

### Cookies Setup (for restricted videos)

- [ ] Get cookies from your browser
  - Install "Get cookies.txt LOCALLY" extension (Chrome) or equivalent for Firefox
  - Visit the YouTube channel you want to download
  - Export cookies using the extension

- [ ] Save cookies file
  - Save as `cookies.txt` in project directory
  - Keep it in the same folder as `run_gui.py`

- [ ] Verify cookies work
  - In GUI, check "Use cookies for authentication"
  - Try harvesting an age-restricted channel


### Proxy Setup (for regional restrictions)

- [ ] Get a proxy service
  - Options: VPN with proxy API, free proxy list, paid proxy service
  - Note the proxy URL (e.g., http://proxy.service.com:8080)

- [ ] Test proxy
  - In GUI, check "Use proxy"
  - Enter proxy URL
  - Try harvesting a channel

- [ ] Monitor logs
  - Check if proxy is being used in the log messages


## First Download Test

### Test with Small Channel

- [ ] Choose a test channel
  - Recommendation: Channel with 3-10 videos
  - Note the URL: https://www.youtube.com/@channelname/videos

- [ ] Harvest the channel
  - Paste URL into "Channel URL" field
  - Click "Harvest Channel"
  - Wait for harvest to complete (watch the log)
  - Should see videos appear in the list

- [ ] Select videos
  - At least 1 video should be checked by default
  - Try using "Select All" or "Deselect All"
  - Try using the Search box

- [ ] Configure output
  - Set output directory (or use default)
  - Ensure you have enough disk space
  - Recommended minimum: 500MB for testing

- [ ] Start download
  - Click "Download Selected Videos"
  - Watch the log for progress
  - Should see "Converting..." messages for MP3 creation

- [ ] Verify output
  - Navigate to output folder
  - Should see this structure:
    ```
    channelname/
    ├── webm/          (video files)
    ├── mp3/           (audio files)
    └── thumbnails/    (cover images)
    ```

- [ ] Verify file quality
  - Play one WebM file in media player
  - Play one MP3 file in media player
  - Both should work without errors


## Troubleshooting Quick Checks

### GUI Won't Start

- [ ] tkinter is available
  ```bash
  python -c "import tkinter; print('OK')"
  ```
  Expected: `OK`

- [ ] GUI file exists
  ```bash
  ls -la gui_app.py
  ```
  Should show file exists

- [ ] No syntax errors
  ```bash
  python -m py_compile gui_app.py
  ```
  Should complete without output

### Can't Harvest Channel

- [ ] URL format is correct
  ```
  https://www.youtube.com/@channelname/videos
  ```
  Must end with `/videos`

- [ ] Internet connection working
  ```bash
  ping www.youtube.com
  ```
  Should get responses

- [ ] yt-dlp is up to date
  ```bash
  pip install --upgrade yt-dlp
  ```

### Downloads Fail with HTTP 403

- [ ] Update yt-dlp
  ```bash
  pip install --upgrade yt-dlp
  ```

- [ ] Try with cookies
  - Set up cookies (see above)
  - Enable "Use cookies for authentication"

- [ ] Increase sleep interval
  - Set to 5 seconds instead of default 2

- [ ] Try smaller videos first
  - Harvest again and try downloading just 1-2 videos

### FFmpeg Error

- [ ] FFmpeg is installed
  ```bash
  ffmpeg -version
  ```
  Should show version info

- [ ] FFmpeg is in PATH
  ```bash
  which ffmpeg
  ```
  or `where ffmpeg` on Windows
  Should show path to FFmpeg executable

- [ ] FFmpeg has execute permissions
  ```bash
  chmod +x /path/to/ffmpeg
  ```

### Slow Downloads

- [ ] Reduce sleep interval
  - Change from 2 seconds to 1 second

- [ ] Check internet speed
  - Run speed test at speedtest.net
  - Should be at least 5 Mbps for video

- [ ] Close other applications
  - Stop downloads, streaming, backups, etc.

- [ ] Use wired connection
  - WiFi can be slower; ethernet is better


## Performance Baseline

### Expected Performance

After setup, you should be able to:

- [ ] Harvest 10 videos in < 30 seconds
- [ ] Download 1 video (5-10 min) in < 5 minutes
- [ ] Convert 1 video to MP3 in < 1 minute
- [ ] See real-time updates in the log
- [ ] Stop a download gracefully
- [ ] Download multiple videos without errors

### Storage Requirements

- [ ] Have at least 5GB free space for test
- [ ] Check disk space: `df -h` (Linux/Mac) or Properties (Windows)
- [ ] Ensure output folder is writable
- [ ] Monitor free space during large downloads


## Documentation

- [ ] Read GETTING_STARTED.md
  - Location: Open the file in your text editor
  - Time: ~10 minutes
  - Learn: Basic workflow and common scenarios

- [ ] Bookmark QUICK_REFERENCE.txt
  - Quick lookup for commands and options
  - Reference during operation

- [ ] Review README_NEW.md (later)
  - Complete feature documentation
  - Advanced configuration
  - Troubleshooting guide


## Success Criteria

Your setup is complete and ready when you can:

- [ ] Launch `python run_gui.py` without errors
- [ ] See the GUI window with all components
- [ ] Harvest a YouTube channel in < 1 minute
- [ ] View harvested videos in the list
- [ ] Download and convert a test video successfully
- [ ] Find output files in the correct folder
- [ ] Play WebM and MP3 files without errors
- [ ] Read and understand the log messages


## Next Steps

1. **First Test Run**
   - Choose a small test channel (5-10 videos)
   - Follow the workflow in GETTING_STARTED.md
   - Verify everything works

2. **Configure Optional Features**
   - Set up cookies for restricted content (if needed)
   - Configure proxy (if needed)
   - Adjust sleep interval for optimal speed

3. **Production Use**
   - Download your desired channels
   - Monitor disk space
   - Keep yt-dlp updated
   - Refer to documentation as needed

4. **Provide Feedback**
   - Note any issues or improvements
   - Suggest features you'd like
   - Share your experience


## Support Resources

### Files to Reference

- [ ] **GETTING_STARTED.md** - Setup and basic usage
- [ ] **QUICK_REFERENCE.txt** - Quick command lookup
- [ ] **README_NEW.md** - Complete documentation
- [ ] **IMPLEMENTATION_SUMMARY.md** - Technical details

### Online Resources

- yt-dlp: https://github.com/yt-dlp/yt-dlp
- FFmpeg: https://ffmpeg.org
- Python: https://www.python.org
- tkinter: https://docs.python.org/3/library/tkinter.html


## Completion Status

Mark this complete when:

- [ ] All pre-installation checks passed
- [ ] All installation steps completed
- [ ] All verification steps passed
- [ ] First test download successful
- [ ] All troubleshooting checks passed (if issues occurred)
- [ ] Baseline performance achieved

**Completion Date:** ________________

**Tester Name:** ________________

**Notes/Issues:**
```
[Add any notes or remaining issues here]
```

---

## You're All Set! 🎉

When this checklist is complete, you're ready to:
- Download entire YouTube channels
- Select specific videos to download
- Use advanced features (cookies, proxy, sleep intervals)
- Troubleshoot any issues that arise
- Manage your media library efficiently

Happy downloading!
