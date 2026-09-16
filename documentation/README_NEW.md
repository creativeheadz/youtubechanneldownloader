# YouTube Channel Downloader - Enhanced Edition

A powerful and user-friendly YouTube channel downloader with both CLI and modern GUI interfaces. Download entire channels in high quality with selective video filtering and advanced options.

## Features

### Core Features
- **Full Channel Harvesting**: Extract all videos from a YouTube channel in one go
- **Selective Downloading**: Harvest first, then select which videos to download
- **Dual Format Output**:
  - WebM video files with thumbnails
  - MP3 audio files extracted from videos
- **Search and Filter**: Find and select videos by title before downloading

### Advanced Features
- **HTTP 403 Fix**: Fully compatible with YouTube's current anti-scraping measures
- **Cookie Authentication**: Use browser cookies to bypass age restrictions and private videos
- **Proxy Support**: Route downloads through proxies for IP rotation
- **Configurable Delays**: Add sleep intervals between downloads to avoid rate limiting
- **Automatic Retries**: Built-in retry logic for failed downloads
- **Real-time Logging**: Live feed of all operations in the GUI

### UI Features
- **Modern Tkinter GUI**: Clean, responsive interface with dark theme support
- **Real-time Log Viewer**: Scrolling log with color-coded messages (INFO, WARNING, ERROR, SUCCESS)
- **Interactive Video List**:
  - Checkbox-based selection
  - Search/filter functionality
  - Select All / Deselect All buttons
  - Video duration display
- **Configuration Panel**: Easy access to advanced options
- **Progress Tracking**: Live status updates during downloads

## Installation

### Prerequisites
- Python 3.7+
- FFmpeg (for audio conversion)
- pip package manager

### On Windows
```bash
# Install Python dependencies
pip install -r requirements.txt

# Make sure FFmpeg is installed
# Download from: https://ffmpeg.org/download.html
# Add to PATH or ensure it's accessible
```

### On macOS
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install FFmpeg via Homebrew
brew install ffmpeg
```

### On Linux (Ubuntu/Debian)
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install FFmpeg
sudo apt-get install ffmpeg
```

## Usage

### GUI Mode (Recommended)
```bash
python run_gui.py
```

The GUI provides:
1. **Channel URL Input**: Enter any YouTube channel URL
2. **Harvest Button**: Extract all videos from the channel
3. **Video Selection**: Browse and select which videos to download
4. **Advanced Options**:
   - Sleep interval between downloads (prevents rate limiting)
   - Cookie-based authentication (for restricted content)
   - Proxy configuration (for IP rotation)
5. **Download Control**: Start, monitor, and stop downloads

### CLI Mode
```bash
# Download entire channel
python youtube_channel_downloader.py https://www.youtube.com/@channelname/videos

# Specify custom output directory
python youtube_channel_downloader.py https://www.youtube.com/@channelname/videos /path/to/output
```

## Configuration

### Using Cookies for Authentication
To download age-restricted or private videos:

1. **Export cookies from your browser**:
   - For Chrome: Install "Get cookies.txt LOCALLY" extension
   - For Firefox: Use "Export cookies" add-on
   - Save as `cookies.txt` in the project directory

2. **In GUI**:
   - Check "Use cookies for authentication"
   - The app will automatically look for `cookies.txt`

3. **In CLI**:
   - Modify `downloader_core.py` to set:
   ```python
   config.use_cookies = True
   config.cookies_file = "path/to/cookies.txt"
   ```

### Using Proxy

1. **In GUI**:
   - Check "Use proxy"
   - Enter proxy URL (e.g., `http://proxy.example.com:8080`)

2. **In CLI**:
   - Modify `downloader_core.py` to set:
   ```python
   config.use_proxy = True
   config.proxy_url = "http://proxy.example.com:8080"
   ```

### Adjusting Sleep Interval

The sleep interval prevents rate limiting. Default is 2 seconds between videos.

- **In GUI**: Adjust the spinner in "Advanced Options"
- **In CLI**: Modify `DownloadConfig().sleep_interval`

## Project Structure

```
Youtube Downloader/
├── run_gui.py                      # GUI launcher
├── gui_app.py                      # GUI application (tkinter)
├── downloader_core.py              # Core download logic
├── youtube_channel_downloader.py   # CLI interface
├── requirements.txt                # Python dependencies
├── README.md                       # Original documentation
└── README_NEW.md                   # This file
```

### File Descriptions

- **gui_app.py**: Modern tkinter interface with video selection and real-time logging
- **downloader_core.py**: Core downloading logic supporting cookies, proxies, and selective downloads
- **youtube_channel_downloader.py**: CLI wrapper for backward compatibility

## Output Structure

```
output_directory/
└── channelname/
    ├── webm/
    │   ├── Video1.webm
    │   ├── Video2.webm
    │   └── ...
    ├── mp3/
    │   ├── Video1.mp3
    │   ├── Video2.mp3
    │   └── ...
    └── thumbnails/
        ├── Video1.jpg
        ├── Video2.jpg
        └── ...
```

## Troubleshooting

### HTTP 403 Forbidden Error
This has been fixed in the new version! The downloader now:
- Uses proper browser User-Agent headers
- Implements automatic retry logic
- Supports cookie-based authentication
- Allows proxy configuration

If you still get errors:
1. Try using cookies from your logged-in browser session
2. Increase the sleep interval (5+ seconds)
3. Use a proxy service for IP rotation
4. Update yt-dlp: `pip install --upgrade yt-dlp`

### FFmpeg Not Found
Install FFmpeg:
- **Windows**: Download from https://ffmpeg.org/download.html
- **Mac**: `brew install ffmpeg`
- **Linux**: `sudo apt-get install ffmpeg`

### Videos Not Harvesting
1. Check your internet connection
2. Verify the channel URL is correct
3. Check if the channel has public videos
4. Try increasing socket timeout in advanced options

### Slow Downloads
1. Reduce sleep interval (but not below 1 second)
2. Use a proxy for better routing
3. Try downloading during off-peak hours
4. Check your internet connection speed

## Performance Tips

1. **Batch Downloads**: Harvest once, download later
2. **Selective Downloading**: Don't download videos you don't need
3. **Proxy Rotation**: Use rotating proxies for large channels
4. **Off-Peak Hours**: Download during lower traffic times
5. **Network**: Use a wired connection for better stability

## Security & Privacy

- Cookies are stored locally and only used for authentication
- Proxy URLs are configured locally, never transmitted elsewhere
- No data is collected or sent to external servers
- All operations are logged locally for transparency

## Limitations

- Maximum video quality depends on YouTube's availability
- Some region-locked videos may require specific proxies
- Audio conversion quality depends on FFmpeg installation
- Very large channels (1000+ videos) may take considerable time

## Version History

### Version 2.0 (Current)
- Complete refactor with modular architecture
- Added modern tkinter GUI with video selection
- Implemented cookies and proxy support
- Added configurable sleep intervals
- Improved HTTP header handling
- Better error handling and logging
- Fixed HTTP 403 errors

### Version 1.0
- Original CLI-only implementation
- Basic channel downloading
- WebM to MP3 conversion

## Contributing

To improve this project:
1. Test on different systems and report issues
2. Suggest UI improvements
3. Report any YouTube compatibility issues
4. Share tips for handling edge cases

## Disclaimer

This tool is for downloading content you have the right to download. Respect copyright laws and YouTube's Terms of Service. Use responsibly.

## License

This project is provided as-is for educational and personal use.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the configuration options
3. Check FFmpeg and Python versions
4. Ensure yt-dlp is up to date: `pip install --upgrade yt-dlp`

## Future Enhancements

Planned features:
- [ ] Video quality selection UI
- [ ] Batch processing of multiple channels
- [ ] Download scheduling
- [ ] Statistics and analytics dashboard
- [ ] Theme customization
- [ ] Keyboard shortcuts
- [ ] Export selection to CSV
