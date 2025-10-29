#!/usr/bin/env python3
"""
YouTube Channel Downloader - Core Module
Contains all download logic with support for:
- Cookies/authentication
- Proxy support
- Configurable sleep intervals
- Video info harvesting before download
"""

import os
import sys
import re
import json
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Callable
from yt_dlp import YoutubeDL


class DownloadConfig:
    """Configuration for downloads."""

    def __init__(self):
        self.use_cookies = False
        self.cookies_file = None
        self.use_proxy = False
        self.proxy_url = None
        self.sleep_interval = 2.0  # seconds between videos
        self.socket_timeout = 30
        self.retries = 10
        self.fragment_retries = 10

    def to_dict(self):
        """Convert config to dictionary."""
        return {
            'use_cookies': self.use_cookies,
            'cookies_file': self.cookies_file,
            'use_proxy': self.use_proxy,
            'proxy_url': self.proxy_url,
            'sleep_interval': self.sleep_interval,
            'socket_timeout': self.socket_timeout,
            'retries': self.retries,
            'fragment_retries': self.fragment_retries,
        }

    @staticmethod
    def from_dict(data: Dict):
        """Create config from dictionary."""
        config = DownloadConfig()
        for key, value in data.items():
            if hasattr(config, key):
                setattr(config, key, value)
        return config


def sanitize_filename(filename):
    """Remove or replace characters that are invalid in filenames."""
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    filename = filename.strip('. ')
    return filename


def get_channel_name(url):
    """Extract channel name from URL."""
    match = re.search(r'@([^/]+)', url)
    if match:
        return sanitize_filename(match.group(1))

    match = re.search(r'/channel/([^/]+)', url)
    if match:
        return sanitize_filename(match.group(1))

    return "channel"


class YouTubeChannelDownloader:
    """Main downloader class with full feature support."""

    def __init__(self, config: Optional[DownloadConfig] = None, log_callback: Optional[Callable] = None):
        """
        Initialize downloader.

        Args:
            config: DownloadConfig instance
            log_callback: Function to call for logging (will receive log messages)
        """
        self.config = config or DownloadConfig()
        self.log_callback = log_callback
        self.video_info_list = []
        self.stop_requested = False

    def log(self, message: str, level: str = "INFO"):
        """Log a message."""
        timestamp = time.strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {level}: {message}"

        if self.log_callback:
            self.log_callback(formatted)
        else:
            print(formatted)

    def _build_ydl_options(self, output_dir: str, extract_info_only: bool = False) -> Dict:
        """Build yt-dlp options with config."""
        opts = {
            'format': 'bestvideo[ext=webm]+bestaudio[ext=webm]/best[ext=webm]/best',
            'outtmpl': str(Path(output_dir) / '%(title)s.%(ext)s'),
            'writethumbnail': True,
            'postprocessors': [{
                'key': 'FFmpegThumbnailsConvertor',
                'format': 'jpg',
            }],
            'ignoreerrors': True,
            'no_warnings': False,
            'quiet': False,
            'extract_flat': 'in_playlist',  # Don't download, just get info
            'playlistend': None,
            'continuedl': True,
            'noplaylist': False,
            'socket_timeout': self.config.socket_timeout,
            'retries': self.config.retries,
            'fragment_retries': self.config.fragment_retries,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            },
        }

        # Add cookies if enabled
        if self.config.use_cookies and self.config.cookies_file:
            opts['cookiefile'] = self.config.cookies_file
            self.log(f"Using cookies from: {self.config.cookies_file}")

        # Add proxy if enabled
        if self.config.use_proxy and self.config.proxy_url:
            opts['proxy'] = self.config.proxy_url
            self.log(f"Using proxy: {self.config.proxy_url}")

        return opts

    def harvest_channel_info(self, channel_url: str) -> List[Dict]:
        """
        Extract video information from channel without downloading.

        Args:
            channel_url: YouTube channel URL

        Returns:
            List of video info dictionaries
        """
        self.log(f"Harvesting channel information from: {channel_url}")

        # Ensure we're getting the videos tab
        if not channel_url.endswith('/videos'):
            if channel_url.endswith('/'):
                channel_url = channel_url + 'videos'
            else:
                channel_url = channel_url + '/videos'

        opts = self._build_ydl_options("")
        opts['extract_flat'] = 'in_playlist'
        opts['skip_download'] = True

        videos = []
        try:
            with YoutubeDL(opts) as ydl:
                result = ydl.extract_info(channel_url, download=False)

                if 'entries' in result:
                    for i, entry in enumerate(result['entries'], 1):
                        if entry:
                            video_data = {
                                'id': entry.get('id', 'unknown'),
                                'title': entry.get('title', 'Unknown Title'),
                                'url': entry.get('url', ''),
                                'duration': entry.get('duration', 0),
                                'upload_date': entry.get('upload_date', 'Unknown'),
                                'view_count': entry.get('view_count', 0),
                                'selected': True,  # Default to selected
                            }
                            videos.append(video_data)
                            self.log(f"Found video {i}: {video_data['title'][:50]}...")

        except Exception as e:
            self.log(f"Error harvesting channel info: {e}", level="ERROR")

        self.video_info_list = videos
        self.log(f"Harvested {len(videos)} videos from channel")
        return videos

    def download_channel_videos(self, channel_url: str, output_base_dir: str = "downloads",
                                video_ids_to_download: Optional[List[str]] = None) -> None:
        """
        Download selected videos from a YouTube channel.

        Args:
            channel_url: URL of the YouTube channel
            output_base_dir: Base directory for downloads
            video_ids_to_download: List of video IDs to download (None = all)
        """
        if self.stop_requested:
            self.log("Download cancelled by user")
            return

        channel_name = get_channel_name(channel_url)
        output_dir = Path(output_base_dir) / channel_name
        webm_dir = output_dir / "webm"
        mp3_dir = output_dir / "mp3"
        thumb_dir = output_dir / "thumbnails"

        webm_dir.mkdir(parents=True, exist_ok=True)
        mp3_dir.mkdir(parents=True, exist_ok=True)
        thumb_dir.mkdir(parents=True, exist_ok=True)

        self.log(f"Channel: {channel_name}")
        self.log(f"Output directory: {output_dir}")

        # Ensure we're getting the videos tab
        if not channel_url.endswith('/videos'):
            if channel_url.endswith('/'):
                channel_url = channel_url + 'videos'
            else:
                channel_url = channel_url + '/videos'

        # CYCLE 1: Download WebM videos with thumbnails
        self.log("CYCLE 1: Downloading WebM videos and thumbnails...")

        webm_opts = self._build_ydl_options(str(webm_dir))
        webm_opts['format'] = 'bestvideo[ext=webm]+bestaudio[ext=webm]/best[ext=webm]/best'

        downloaded = 0
        failed = 0

        try:
            with YoutubeDL(webm_opts) as ydl:
                # If specific videos provided, download only those
                if video_ids_to_download:
                    for i, video_id in enumerate(video_ids_to_download, 1):
                        if self.stop_requested:
                            break

                        video_url = f"https://www.youtube.com/watch?v={video_id}"
                        self.log(f"Downloading video {i}/{len(video_ids_to_download)}: {video_id}")

                        try:
                            ydl.download([video_url])
                            downloaded += 1
                        except Exception as e:
                            self.log(f"Failed to download {video_id}: {e}", level="WARNING")
                            failed += 1

                        # Sleep between downloads
                        if i < len(video_ids_to_download) and self.config.sleep_interval > 0:
                            time.sleep(self.config.sleep_interval)
                else:
                    # Download entire channel
                    ydl.download([channel_url])
                    downloaded = len(list(webm_dir.glob("*.webm")))

            self.log("CYCLE 1 COMPLETE: WebM videos and thumbnails downloaded!")
            self.log(f"WebM files: {webm_dir.absolute()}")

        except Exception as e:
            self.log(f"Error in Cycle 1: {e}", level="ERROR")

        # Move thumbnails to dedicated folder
        for thumb in webm_dir.glob("*.jpg"):
            dest = thumb_dir / thumb.name
            if not dest.exists():
                thumb.rename(dest)
            else:
                thumb.unlink()

        # CYCLE 2: Convert existing WebM files to MP3
        if not self.stop_requested:
            self.log("CYCLE 2: Converting WebM files to MP3...")

            webm_files = list(webm_dir.glob("*.webm"))

            if not webm_files:
                self.log("No WebM files found to convert!")
            else:
                self.log(f"Found {len(webm_files)} WebM files to convert")

                converted = 0
                convert_failed = 0

                for idx, webm_file in enumerate(webm_files, 1):
                    if self.stop_requested:
                        break

                    mp3_file = mp3_dir / f"{webm_file.stem}.mp3"

                    if mp3_file.exists():
                        self.log(f"Skipping (already exists): {webm_file.name}")
                        continue

                    self.log(f"Converting {idx}/{len(webm_files)}: {webm_file.name}")

                    try:
                        subprocess.run([
                            'ffmpeg',
                            '-i', str(webm_file),
                            '-vn',
                            '-ar', '44100',
                            '-ac', '2',
                            '-b:a', '320k',
                            str(mp3_file)
                        ], check=True, capture_output=True)
                        converted += 1
                        self.log(f"✓ Converted successfully")

                    except subprocess.CalledProcessError as e:
                        convert_failed += 1
                        self.log(f"✗ Failed to convert: {e}", level="ERROR")
                    except FileNotFoundError:
                        self.log("FFmpeg not found! Please install FFmpeg.", level="ERROR")
                        return

                self.log(f"CYCLE 2 COMPLETE: Converted {converted} files, {convert_failed} failed")
                self.log(f"MP3 files: {mp3_dir.absolute()}")

        # Final summary
        self.log("ALL DOWNLOADS COMPLETE!")
        self.log(f"WebM videos:  {webm_dir.absolute()}")
        self.log(f"MP3 audio:    {mp3_dir.absolute()}")
        self.log(f"Thumbnails:   {thumb_dir.absolute()}")

    def request_stop(self):
        """Request the downloader to stop gracefully."""
        self.stop_requested = True
        self.log("Stop requested - will finish current operation")
