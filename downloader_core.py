#!/usr/bin/env python3
"""
YouTube Channel Downloader - Core Module (Simplified)
Simple, clean approach:
- Use YouTube API v3 for harvesting channel videos
- Use basic yt-dlp for downloading videos
- Decouple download and conversion (separate tools)
"""

import os
import re
import time
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Callable
from yt_dlp import YoutubeDL
from youtube_api import YouTubeAPIClient


# Audio containers offered for audio-only downloads. The lossless ones ignore
# any bitrate setting, so callers should not offer one for them.
AUDIO_FORMATS = ('mp3', 'm4a', 'opus', 'flac', 'wav')
LOSSLESS_AUDIO_FORMATS = ('flac', 'wav')

# yt-dlp asks ffmpeg to do the extraction, so without it an audio-only run
# downloads the stream and then fails at the last step.
FFMPEG_HINT = ("ffmpeg is required for audio-only downloads - install it "
               "(Linux: sudo apt install ffmpeg, macOS: brew install ffmpeg, "
               "Windows: winget install ffmpeg)")


def ffmpeg_available() -> bool:
    """Whether ffmpeg can be found on PATH."""
    return shutil.which('ffmpeg') is not None


def audio_only_opts(audio_format: str = 'mp3', quality: str = '320') -> Dict:
    """
    yt-dlp options that download the sound only and drop the picture.

    'bestaudio' fetches the audio-only stream rather than pulling a full video
    and discarding the image, so these downloads move a fraction of the bytes.
    ffmpeg then just re-containers the stream when it is already in the format
    asked for, and only re-encodes (at `quality` kbps) when it has to - which
    is why m4a/opus ask for a matching source stream first.
    """
    audio_format = (audio_format or 'mp3').lower()
    if audio_format not in AUDIO_FORMATS:
        raise ValueError(f"Unsupported audio format: {audio_format!r} "
                         f"(expected one of {', '.join(AUDIO_FORMATS)})")

    # Prefer a source stream that needs no re-encoding for this container.
    source = {
        'm4a': 'bestaudio[ext=m4a]/bestaudio/best',
        'opus': 'bestaudio[ext=webm]/bestaudio/best',
    }.get(audio_format, 'bestaudio/best')

    extract = {'key': 'FFmpegExtractAudio', 'preferredcodec': audio_format}
    if audio_format not in LOSSLESS_AUDIO_FORMATS:
        extract['preferredquality'] = str(quality)

    return {
        'format': source,
        'postprocessors': [
            extract,
            # Title/artist/date from YouTube, so the files are not untagged.
            {'key': 'FFmpegMetadata'},
        ],
    }


class DownloadConfig:
    """Minimal configuration."""

    def __init__(self):
        self.youtube_api_key = None
        self.sleep_interval = 1.0  # seconds between downloads
        self.browser_for_cookies = None  # None = auto-detect, '' = disable
        self.retry_backoff = 5.0  # seconds, scaled by the attempt number
        self.audio_only = False       # keep the sound, skip the video stream
        self.audio_format = 'mp3'     # one of AUDIO_FORMATS
        self.audio_quality = '320'    # kbps; ignored by the lossless formats


class YouTubeChannelDownloader:
    """Simple YouTube channel downloader."""

    def __init__(self, config: Optional[DownloadConfig] = None, log_callback: Optional[Callable] = None, thumbnail_callback: Optional[Callable] = None):
        """Initialize downloader."""
        self.config = config or DownloadConfig()
        self.log_callback = log_callback
        self.thumbnail_callback = thumbnail_callback
        self.video_info_list = []
        self.stop_requested = False

        # Initialize API client if key provided
        self.api_client = None
        if self.config.youtube_api_key:
            try:
                self.api_client = YouTubeAPIClient(self.config.youtube_api_key, self.log)
            except Exception as e:
                self.log(f"Warning: Could not initialize API: {e}")

    def log(self, message: str, level: str = "INFO"):
        """Log a message."""
        timestamp = time.strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {level}: {message}"

        if self.log_callback:
            self.log_callback(formatted)
        else:
            print(formatted)

    def harvest_channel_info(self, channel_url: str) -> List[Dict]:
        """
        Get video list from a YouTube channel or playlist.
        Uses official YouTube API if available.
        """
        self.log(f"Harvesting: {channel_url}")

        # Try API first
        if self.api_client:
            try:
                self.log("Using YouTube API v3...")

                # Check if it's a playlist URL
                if 'list=' in channel_url or re.match(r'^[A-Z]{2}[A-Za-z0-9_-]{16,}$', channel_url):
                    self.log("Detected playlist URL")
                    videos = self.api_client.get_playlist_videos(channel_url)
                else:
                    # It's a channel URL
                    videos = self.api_client.get_channel_videos(channel_url)

                if videos:
                    self.log(f"Found {len(videos)} videos")
                    self.video_info_list = videos
                    return videos
            except Exception as e:
                self.log(f"API failed: {e}, trying alternative method...")

        # Fallback: Use yt-dlp to get video IDs from channel/playlist
        self.log("Extracting videos...")
        videos = []

        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist',
                'skip_download': True,
                'js_runtimes': {'node': {}},
                'remote_components': {'ejs:github': {}},
            }

            # Determine if it's a playlist or channel
            url = channel_url
            is_playlist = 'list=' in url or re.match(r'^[A-Z]{2}[A-Za-z0-9_-]{16,}$', url)

            # For channels, make sure we have the /videos URL
            if not is_playlist:
                if not url.endswith('/videos'):
                    if not url.endswith('/'):
                        url += '/'
                    url += 'videos'

            with YoutubeDL(ydl_opts) as ydl:
                result = ydl.extract_info(url, download=False)

                if 'entries' in result:
                    for i, entry in enumerate(result['entries'], 1):
                        if entry:
                            video = {
                                'id': entry.get('id', ''),
                                'title': entry.get('title', 'Unknown'),
                                'duration': entry.get('duration', 0),
                                'url': f"https://www.youtube.com/watch?v={entry.get('id', '')}",
                                'selected': True,
                            }
                            videos.append(video)
                            if i % 10 == 0:
                                self.log(f"Found {i} videos...")

            self.log(f"Found {len(videos)} videos total")
            self.video_info_list = videos
            return videos

        except Exception as e:
            self.log(f"Error: {e}")
            return []

    def download_channel_videos(self, channel_url: str, output_dir: str = "downloads",
                                video_ids_to_download: Optional[List[str]] = None) -> Dict[str, List[str]]:
        """
        Download selected videos from channel.
        Stores video files, or audio-only files when config.audio_only is set.

        Returns {'ok': [...], 'failed': [...]} so callers can report honestly
        instead of assuming the run succeeded.
        """

        results: Dict[str, List[str]] = {'ok': [], 'failed': []}

        if not video_ids_to_download:
            self.log("No videos selected")
            return results

        if self.config.audio_only and not ffmpeg_available():
            self.log(FFMPEG_HINT, "ERROR")
            results['failed'] = list(video_ids_to_download)
            return results

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        what = (f"audio ({self.config.audio_format})" if self.config.audio_only
                else "videos")
        self.log(f"Downloading {len(video_ids_to_download)} {what} to: {output_path}")

        base_opts = self._ydl_opts(output_path)
        browser = self._cookie_browser()
        if browser:
            base_opts['cookiesfrombrowser'] = (browser,)
        plans = self._attempt_plans(browser)

        total = len(video_ids_to_download)
        for i, video_id in enumerate(video_ids_to_download, 1):
            if self.stop_requested:
                self.log("Download stopped by user")
                break

            url = f"https://www.youtube.com/watch?v={video_id}"
            self.log(f"[{i}/{total}] Downloading: {video_id}")

            # Notify thumbnail callback about current video
            if self.thumbnail_callback:
                self.thumbnail_callback(video_id)

            error = self._download_one(url, base_opts, plans)
            if error is None:
                self.log("✓ Downloaded successfully")
                results['ok'].append(video_id)
            else:
                self.log(f"✗ Failed: {error}", "ERROR")
                results['failed'].append(video_id)

            # Sleep between downloads to avoid rate limiting
            if i < total:
                time.sleep(self.config.sleep_interval)

        if results['failed']:
            self.log(f"Finished: {len(results['ok'])} downloaded, "
                     f"{len(results['failed'])} failed", "WARNING")
        else:
            self.log("✓ All downloads complete!")
        return results

    # Worth another attempt: YouTube hands out short-lived media URLs and will
    # intermittently 403 a good one, or rate-limit a burst. Anything else
    # (private, removed, members-only) fails identically on a retry, so it is
    # surfaced straight away rather than slept on three more times.
    TRANSIENT_ERROR_RE = re.compile(
        r'\b40[39]\b|\b429\b|too many requests|timed out|timeout|'
        r'connection (?:reset|aborted|refused)|remote end closed|'
        r'temporarily|try again',
        re.IGNORECASE)

    def _download_one(self, url: str, base_opts: Dict, plans: List) -> Optional[str]:
        """
        Download one video, walking the fallback plans until one sticks.
        Returns None on success, or the last error message.
        """
        last_error = None

        for attempt, (label, overrides) in enumerate(plans):
            if self.stop_requested:
                break

            if attempt:
                delay = self.config.retry_backoff * attempt
                self.log(f"Retrying ({label}) in {delay:.0f}s...", "WARNING")
                time.sleep(delay)

            opts = {**base_opts, **overrides}
            opts = {k: v for k, v in opts.items() if v is not None}

            try:
                # A fresh YoutubeDL per attempt: re-extraction is the whole
                # point of the retry, and a reused instance can serve the same
                # stale media URLs back from its caches.
                with YoutubeDL(opts) as ydl:
                    ydl.download([url])
                if attempt:
                    self.log(f"Succeeded on retry ({label})")
                return None
            except Exception as e:
                last_error = self._clean_error(e)
                if not self.TRANSIENT_ERROR_RE.search(last_error):
                    return last_error

        return last_error

    def _attempt_plans(self, browser: Optional[str]) -> List:
        """
        Ordered fallbacks for a single video, as (label, option overrides).

        A 403 on a media URL is usually a stale URL or a rate-limit rather than
        a real refusal, so the first retry simply extracts again. Failing that
        we drop the cookies - an authenticated session attracts stricter
        bot-gating on public videos - and finally pin the player clients that
        serve ungated URLs ('android_vr' needs no JS player or PO token, 'tv'
        still honours cookies; 'web*' clients are being forced onto SABR).
        """
        plans = [('default', {}), ('fresh extraction', {})]
        if browser:
            plans.append(('without cookies', {'cookiesfrombrowser': None}))
        plans.append(('tv/android_vr client', {
            'cookiesfrombrowser': None,
            'extractor_args': {'youtube': {'player_client': ['tv', 'android_vr']}},
        }))
        return plans

    def _ydl_opts(self, output_path: Path) -> Dict:
        """Base yt-dlp options shared by every download attempt."""
        opts = {
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
            'outtmpl': str(output_path / '%(title)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'no_color': True,        # keep ANSI escapes out of the GUI log
            'retries': 10,           # yt-dlp's own per-request retries
            'fragment_retries': 10,
            'extractor_retries': 3,
            'remote_components': {'ejs:github': {}},
        }
        if self.config.audio_only:
            # Nothing to mux when there is no video track.
            opts.pop('merge_output_format', None)
            opts.update(audio_only_opts(self.config.audio_format,
                                        self.config.audio_quality))
        runtime = self._js_runtime()
        if runtime:
            opts['js_runtimes'] = runtime
        return opts

    @staticmethod
    def _clean_error(err: Exception) -> str:
        """yt-dlp colourises its messages; raw escapes look like junk in the GUI."""
        text = re.sub(r'\x1b\[[0-9;]*m', '', str(err))
        return re.sub(r'^ERROR:\s*', '', text.strip())

    def _js_runtime(self) -> Optional[Dict]:
        """
        yt-dlp needs a JS runtime to solve YouTube's player challenges, but only
        looks for 'deno' on PATH by default. Node is usually installed via nvm,
        whose PATH a desktop launcher does not inherit - which is why downloads
        can behave differently from the terminal - so resolve it to an absolute
        path ourselves and hand that over.
        """
        if hasattr(self, '_resolved_runtime'):
            return self._resolved_runtime

        self._resolved_runtime = None
        for name in ('deno', 'node', 'bun'):
            path = shutil.which(name)
            if path:
                self._resolved_runtime = {name: {'path': path}}
                break
        else:
            nvm = sorted(Path.home().glob('.nvm/versions/node/*/bin/node'), reverse=True)
            if nvm:
                self._resolved_runtime = {'node': {'path': str(nvm[0])}}

        if not self._resolved_runtime:
            self.log("No JavaScript runtime found (deno/node) - some formats "
                     "may be unavailable", "WARNING")
        return self._resolved_runtime

    def _cookie_browser(self) -> Optional[str]:
        """
        Pick a browser to take cookies from, for private or members-only videos.
        Resolved once and cached; set browser_for_cookies='' to opt out.
        """
        configured = self.config.browser_for_cookies
        if configured == '':
            return None
        if configured:
            return configured
        if hasattr(self, '_detected_browser'):
            return self._detected_browser

        from yt_dlp.cookies import extract_cookies_from_browser
        self._detected_browser = None
        for browser in ('firefox', 'chrome', 'brave', 'edge'):
            try:
                extract_cookies_from_browser(browser)
                self._detected_browser = browser
                self.log(f"Using cookies from: {browser}")
                break
            except Exception:
                continue
        if not self._detected_browser:
            self.log("No browser cookies found - private videos will be skipped",
                     "WARNING")
        return self._detected_browser

    def request_stop(self):
        """Stop downloads gracefully."""
        self.stop_requested = True
        self.log("Stop requested...")
