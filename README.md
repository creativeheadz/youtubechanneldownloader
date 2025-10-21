# YouTube Channel Downloader

A Python script to download all videos from a YouTube channel in two cycles:
1. **Cycle 1**: Downloads WebM video files with thumbnails
2. **Cycle 2**: Extracts high-quality MP3 audio files (320 kbps)

## Features

- Two-cycle download process (WebM videos first, then MP3 extraction)
- Downloads video thumbnails as JPG files
- High-quality MP3 audio (320 kbps)
- Organized folder structure (webm/, mp3/, thumbnails/)
- Handles channel names automatically
- Resume interrupted downloads
- Error handling for unavailable videos

## Prerequisites

- Python 3.6 or higher
- FFmpeg (required for audio conversion)

### Installing FFmpeg

**Windows:**
1. Download from [ffmpeg.org](https://ffmpeg.org/download.html)
2. Extract and add to PATH, or use: `winget install ffmpeg`

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Basic usage:
```bash
python youtube_channel_downloader.py <channel_url>
```

Specify custom output directory:
```bash
python youtube_channel_downloader.py <channel_url> <output_directory>
```

### Examples

Download from a channel (using @ handle):
```bash
python youtube_channel_downloader.py https://www.youtube.com/@Macroblank/videos
```

Download to a custom directory:
```bash
python youtube_channel_downloader.py https://www.youtube.com/@Macroblank/videos my_music
```

## Output Structure

Files are organized in a structured folder hierarchy:
```
downloads/
└── Macroblank/
    ├── webm/
    │   ├── Video Title 1.webm
    │   ├── Video Title 2.webm
    │   └── Video Title 3.webm
    ├── mp3/
    │   ├── Video Title 1.mp3
    │   ├── Video Title 2.mp3
    │   └── Video Title 3.mp3
    └── thumbnails/
        ├── Video Title 1.jpg
        ├── Video Title 2.jpg
        └── Video Title 3.jpg
```

## How It Works

**Cycle 1: WebM + Thumbnails**
- Downloads best quality WebM videos
- Extracts and converts thumbnails to JPG format
- Stores WebM files in `webm/` folder
- Stores thumbnails in `thumbnails/` folder

**Cycle 2: MP3 Extraction**
- Downloads best audio quality
- Converts to 320 kbps MP3
- Stores MP3 files in `mp3/` folder

## Notes

- The script runs two complete passes through the channel
- Channel name is extracted from the URL and used as the folder name
- If a download is interrupted, you can re-run the same command to resume
- Invalid or private videos are skipped automatically
- WebM files can be played in VLC or other compatible media players

## Troubleshooting

**Error: FFmpeg not found**
- Make sure FFmpeg is installed and available in your system PATH

**Error: Unable to download**
- Check your internet connection
- Verify the channel URL is correct
- Some videos may be unavailable due to restrictions

**Slow downloads**
- This is normal for large channels
- The script will continue running until all videos are downloaded
- You can interrupt with Ctrl+C and resume later

## License

This tool is for personal use only. Respect YouTube's Terms of Service and copyright laws.
