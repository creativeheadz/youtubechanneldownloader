#!/usr/bin/env python3
"""
Livestream Splitter - record a YouTube livestream and slice it into per-track files.

Designed for 24/7 music streams. One ffmpeg process records the live audio to an
mp3 while a second output feeds low-rate PCM back to this script, which measures
the loudness envelope. Track boundaries are found as sustained *dips* in loudness
relative to the recent playing level, so this works on streams that cross-fade
between tracks - where the audio never actually reaches silence - as well as on
streams with true gaps. Finished tracks are cut out of the recording with a
stream copy: fast, and lossless.

ffmpeg's HLS demuxer gives up on YouTube's live playlists every few minutes
("EOF while reading input"), and it cannot re-sign an expired URL. So the
recorder supervises ffmpeg, asks yt-dlp for a fresh URL, and appends each new
part onto one continuous recording. Because the timeline never resets, a song
playing across a dropout still comes out as a single track.

Usage:
    python livestream_splitter.py <livestream_url> [output_dir]

Press Ctrl+C to stop; the in-progress track is flushed before exit.
"""

import json
import math
import re
import signal
import statistics
import subprocess
import sys
import threading
import time
from array import array
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Dict, List, Optional

from yt_dlp import YoutubeDL


# ffmpeg lines worth surfacing during a long recording.
FFMPEG_PROBLEM_RE = re.compile(
    r'\b(error|failed|unable|invalid|no such|timed out|refused|'
    r'403|404)\b', re.IGNORECASE)

SILENCE_FLOOR_DB = -96.0        # reported for digital silence
ANALYSIS_RATE = 8000            # Hz, mono - plenty for a loudness envelope
FRAME_SECONDS = 0.5             # one measurement every half second
FRAME_BYTES = int(ANALYSIS_RATE * FRAME_SECONDS) * 2   # s16 = 2 bytes/sample

# Shortest remainder still worth keeping when recording stops mid-song.
MIN_PARTIAL_SECONDS = 10.0


class SplitterConfig:
    """Tuning knobs for livestream recording and track splitting."""

    def __init__(self):
        # --- boundary detection ---
        # A boundary is a stretch where loudness sits `drop_db` below the
        # recent playing level for at least `min_gap_seconds`. Relative rather
        # than absolute, because music streams are loudness-normalised and a
        # cross-fade often bottoms out around -33dB, nowhere near silence.
        self.drop_db = 9.0
        self.min_gap_seconds = 1.5

        # Median over this trailing window defines "the recent playing level".
        self.baseline_seconds = 90.0

        # Moving average applied to the envelope before detection, to ride out
        # the wobble inside a cross-fade.
        self.smooth_seconds = 1.5

        # Songs contain quiet passages; ignore any boundary that would produce
        # a track shorter than this.
        self.min_track_seconds = 45.0

        # Force a cut if no boundary is found for this long (0 = never force).
        # Off by default: a forced cut lands mid-song, which is usually worse
        # than one oversized file. A warning is logged instead.
        self.max_track_seconds = 0.0

        # Keep this much either side of a cut so tracks do not start or end
        # abruptly on the first/last sample.
        self.pad_seconds = 0.5

        # --- recording ---
        # CBR, so a byte offset in the recording maps exactly to a timestamp.
        self.audio_bitrate = '320k'

        # Live broadcasts rarely publish an audio-only rendition, so we usually
        # end up on a muxed format and throw the video away. Cap the height:
        # on YouTube, 360p is the cheapest tier that still carries full AAC-LC
        # audio (144p/240p drop to HE-AAC), and it costs ~960kbps against
        # ~4.5Mbps for the 1080p rendition of the very same audio.
        self.format_selector = 'bestaudio/best[height<=360]/best'

        self.keep_recording = True           # keep the full session recording
        self.browser_for_cookies = None      # None = auto-detect, '' = disable
        self.max_reconnects = 5              # consecutive failures before giving up

    @property
    def bytes_per_second(self) -> int:
        kbps = int(re.sub(r'\D', '', self.audio_bitrate) or 320)
        return kbps * 1000 // 8


class BoundaryDetector:
    """
    Finds track boundaries in a stream of (time, RMS dB) measurements.

    Emits a boundary once loudness has stayed `drop_db` below the trailing
    median for `min_gap_seconds`, placing the cut at the quietest instant of
    the dip - for a cross-fade that is the point where the outgoing track has
    faded out and the incoming one has not yet come up.
    """

    def __init__(self, config: SplitterConfig):
        self.config = config
        smooth_n = max(1, round(config.smooth_seconds / FRAME_SECONDS))
        self._baseline_n = max(4, round(config.baseline_seconds / FRAME_SECONDS))
        self._smooth_window = deque(maxlen=smooth_n)
        self._baseline_window = deque(maxlen=self._baseline_n)
        self.reset_dip()

    def reset_dip(self):
        """Forget any half-seen dip (used when the stream reconnects)."""
        self._in_dip = False
        self._dip_start = 0.0
        self._dip_min_db = 0.0
        self._dip_min_time = 0.0
        self._dip_baseline = 0.0

    def push(self, t: float, rms_db_value: float) -> Optional[Dict]:
        """Feed one measurement; returns a boundary dict when one completes."""
        self._smooth_window.append(rms_db_value)
        level = sum(self._smooth_window) / len(self._smooth_window)

        self._baseline_window.append(level)
        # Wait until there is enough history for the median to mean anything.
        if len(self._baseline_window) < self._baseline_n // 4:
            return None

        baseline = statistics.median(self._baseline_window)
        trigger = baseline - self.config.drop_db

        if level < trigger:
            if not self._in_dip:
                self._in_dip = True
                self._dip_start = t
                self._dip_min_db = level
                self._dip_min_time = t
                # Remember the level the music was at when the dip began. A
                # long dip drags the trailing median down with it, so reading
                # the baseline again at the end would understate the drop.
                self._dip_baseline = baseline
            elif level < self._dip_min_db:
                self._dip_min_db = level
                self._dip_min_time = t
            return None

        if not self._in_dip:
            return None

        # The dip just ended.
        self._in_dip = False
        duration = t - self._dip_start
        if duration < self.config.min_gap_seconds:
            return None

        return {
            'at': self._dip_min_time,
            'gap_start': round(self._dip_start, 2),
            'gap_end': round(t, 2),
            'gap_duration': round(duration, 2),
            'depth_db': round(self._dip_baseline - self._dip_min_db, 1),
            'baseline_db': round(self._dip_baseline, 1),
        }


def rms_db(pcm: bytes) -> float:
    """RMS level of a mono s16le buffer, in dBFS."""
    samples = array('h')
    samples.frombytes(pcm)
    if sys.byteorder == 'big':
        samples.byteswap()
    if not samples:
        return SILENCE_FLOOR_DB
    total = 0
    for s in samples:
        total += s * s
    mean_square = total / len(samples)
    if mean_square <= 0:
        return SILENCE_FLOOR_DB
    return max(SILENCE_FLOOR_DB,
               10.0 * math.log10(mean_square / (32768.0 * 32768.0)))


class LivestreamSplitter:
    """Records a livestream and writes each detected track as its own file."""

    def __init__(self, config: Optional[SplitterConfig] = None,
                 log_callback: Optional[Callable] = None,
                 track_callback: Optional[Callable] = None):
        self.config = config or SplitterConfig()
        self.log_callback = log_callback
        self.track_callback = track_callback

        self.stop_requested = False
        self._stop_event = threading.Event()
        self.proc: Optional[subprocess.Popen] = None

        self.stream_dir: Optional[Path] = None
        self.tracks: List[Dict] = []
        self.total_elapsed = 0.0

        # The single continuous recording every track is cut from.
        self._master_path: Optional[Path] = None
        self._master_fh = None
        self._master_bytes = 0
        self._master_lock = threading.Lock()

        # Current track, in recording-timeline seconds.
        self._track_start = 0.0
        self._track_start_wall: Optional[datetime] = None

    # ------------------------------------------------------------------ utils

    def log(self, message: str, level: str = "INFO"):
        timestamp = time.strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {level}: {message}"
        if self.log_callback:
            self.log_callback(formatted, level)
        else:
            print(formatted, flush=True)

    @staticmethod
    def sanitize(name: str) -> str:
        """Strip characters that are invalid in Windows/Linux folder names."""
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', name)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip(' .')
        return cleaned[:120] or "Livestream"

    @staticmethod
    def stream_name(title: str) -> str:
        """
        The stable name of a stream, for use as its folder and album.

        A live title carries the current time ("Some Radio 2026-08-01 21:33"),
        which would otherwise scatter one stream across a new folder per
        session - and even per reconnect, since the title is re-read each time.
        """
        return re.sub(r'\s*\d{4}-\d{2}-\d{2}([ T]\d{2}[:_.-]\d{2}([:_.-]\d{2})?)?\s*$',
                      '', title).strip() or title.strip()

    def _ydl_opts(self) -> Dict:
        opts = {
            'quiet': True,
            'no_warnings': True,
            'js_runtimes': {'node': {}},
            'remote_components': {'ejs:github': {}},
        }
        browser = self._cookie_browser()
        if browser:
            opts['cookiesfrombrowser'] = (browser,)
        return opts

    def _cookie_browser(self) -> Optional[str]:
        """
        Pick a browser to take cookies from. Segment URLs get handed to ffmpeg
        unauthenticated, and YouTube is markedly more willing to serve them for
        a signed-in session - without cookies long recordings collect 403s.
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
            self.log("No browser cookies found - the stream may return 403s "
                     "on long recordings", "WARNING")
        return self._detected_browser

    # ------------------------------------------------------------------ probe

    def probe(self, url: str) -> Dict:
        """Resolve stream metadata and a fresh direct media URL."""
        opts = self._ydl_opts()
        opts['format'] = self.config.format_selector

        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        # Most YouTube live broadcasts publish no audio-only rendition, so the
        # selected format is usually muxed A/V; the video is dropped by -vn.
        media_url = info.get('url')
        if not media_url:
            requested = info.get('requested_formats') or []
            if requested:
                media_url = requested[0].get('url')
        if not media_url:
            raise RuntimeError("Could not resolve a media URL for this stream")

        title = info.get('title') or 'Livestream'
        return {
            'id': info.get('id', ''),
            'title': title,
            'name': self.stream_name(title),
            'uploader': info.get('uploader') or info.get('channel') or '',
            'is_live': bool(info.get('is_live')),
            'format_id': info.get('format_id', ''),
            'url': media_url,
            'webpage_url': info.get('webpage_url', url),
        }

    # -------------------------------------------------------------- recording

    def _ffmpeg_command(self, media_url: str, part_file: Path) -> List[str]:
        """
        One process, two outputs: the mp3 for this part, plus low-rate mono PCM
        on stdout for envelope analysis. asplit keeps the analysis downsampling
        away from the audio that actually gets encoded.
        """
        cfg = self.config
        return [
            'ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'warning',
            # Deliberately no -reconnect flags. YouTube moves segments between
            # CDN hosts mid-stream and ffmpeg's reconnect then dies with
            # "cannot reuse HTTP connection for different host"; it also cannot
            # re-sign an expired URL. Recovery is the supervisor's job.
            '-i', media_url,
            '-vn',
            '-filter_complex', '[0:a]asplit=2[enc][ana]',
            '-map', '[enc]',
            '-c:a', 'libmp3lame', '-b:a', cfg.audio_bitrate,
            # No Xing header and no ID3: keeps the part a pure stream of CBR
            # frames, so it can simply be appended onto the master recording
            # and byte offsets still map exactly onto timestamps.
            '-write_xing', '0', '-id3v2_version', '0',
            '-flush_packets', '1',
            '-f', 'mp3', '-y', str(part_file),
            '-map', '[ana]',
            '-ac', '1', '-ar', str(ANALYSIS_RATE), '-f', 's16le', '-',
        ]

    def run(self, url: str, base_output_dir: str) -> List[Dict]:
        """
        Record `url` until stopped, writing one file per detected track.
        Blocking - call from a worker thread in a GUI.
        """
        self.stop_requested = False
        self._stop_event.clear()
        self.tracks = []
        self.total_elapsed = 0.0
        self._master_bytes = 0
        self._track_start = 0.0

        info = self.probe(url)
        if not info['is_live']:
            self.log("This URL is not a live stream; recording it anyway.", "WARNING")

        self.stream_dir = Path(base_output_dir) / self.sanitize(info['name'])
        work_dir = self.stream_dir / '.recording'
        work_dir.mkdir(parents=True, exist_ok=True)

        session_start = datetime.now()
        session_stamp = session_start.strftime('%Y-%m-%d %H-%M-%S')
        self._master_path = work_dir / f'session {session_stamp}.mp3'
        self._track_start_wall = session_start

        self.log(f"Stream: {info['name']}")
        self.log(f"Saving tracks to: {self.stream_dir}")
        self.log(f"Boundary: {self.config.drop_db:.0f}dB below the running level "
                 f"for >= {self.config.min_gap_seconds}s, "
                 f"min track {self.config.min_track_seconds:.0f}s")

        detector = BoundaryDetector(self.config)
        part = 0
        failures = 0

        self._master_fh = open(self._master_path, 'wb')
        try:
            while not self.stop_requested:
                part += 1
                part_file = work_dir / f'.part{part:03d}.mp3'
                recorded = self._record_part(info, part_file, detector)
                self.total_elapsed += recorded

                if self.stop_requested:
                    break

                # ffmpeg exited on its own - the stream dropped or expired.
                if recorded < 5.0:
                    failures += 1
                    if failures >= self.config.max_reconnects:
                        self.log(f"Stream did not come back after {failures} "
                                 f"attempts - stopping", "ERROR")
                        break
                    delay = min(60, 5 * failures)
                    self.log(f"Stream ended after {recorded:.0f}s - retrying in "
                             f"{delay}s (attempt {failures}/"
                             f"{self.config.max_reconnects})", "WARNING")
                    if self._stop_event.wait(delay):
                        break
                else:
                    failures = 0
                    self.log(f"Stream dropped after {recorded / 60:.1f} min - "
                             f"reconnecting (current track continues)", "WARNING")

                detector.reset_dip()
                try:
                    info = self.probe(url)
                except Exception as e:
                    failures += 1
                    self.log(f"Could not refresh stream URL: {e}", "WARNING")
                    if failures >= self.config.max_reconnects:
                        break
                    if self._stop_event.wait(min(60, 5 * failures)):
                        break

            # Flush whatever was still playing when we stopped.
            end = self._master_seconds()
            if end - self._track_start >= MIN_PARTIAL_SECONDS:
                self._write_track(self._track_start, end, info, None, partial=True)
        finally:
            if self._master_fh:
                self._master_fh.close()
                self._master_fh = None

        self._write_tracklist(session_stamp, session_start, info)
        self._finish_recording()

        self.log(f"Done - {len(self.tracks)} track(s) saved to {self.stream_dir}",
                 "SUCCESS")
        return self.tracks

    def _master_seconds(self) -> float:
        """Current length of the continuous recording, in seconds."""
        with self._master_lock:
            return self._master_bytes / self.config.bytes_per_second

    def _record_part(self, info: Dict, part_file: Path,
                     detector: BoundaryDetector) -> float:
        """
        Record one continuous stretch, appending it onto the master recording
        and cutting tracks as boundaries are found. Returns seconds recorded.
        """
        base = self._master_seconds()
        if part_file.exists():
            part_file.unlink()

        cmd = self._ffmpeg_command(info['url'], part_file)
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        part_done = threading.Event()
        pump = threading.Thread(target=self._pump_part,
                                args=(part_file, part_done), daemon=True)
        pump.start()
        threading.Thread(target=self._drain_stderr,
                         args=(self.proc.stderr,), daemon=True).start()

        local_t = 0.0
        long_track_warned = False

        try:
            while True:
                chunk = self._read_exact(self.proc.stdout, FRAME_BYTES)
                if chunk is None:
                    break
                local_t += FRAME_SECONDS
                t = base + local_t

                boundary = detector.push(t, rms_db(chunk))
                if boundary:
                    if boundary['at'] - self._track_start >= self.config.min_track_seconds:
                        self._write_track(self._track_start, boundary['at'],
                                          info, boundary)
                        long_track_warned = False
                    continue

                running = t - self._track_start
                if self.config.max_track_seconds and running > self.config.max_track_seconds:
                    self.log(f"No boundary for {running / 60:.1f} min - forcing a cut",
                             "WARNING")
                    self._write_track(self._track_start, t, info, None)
                elif running > 900 and not long_track_warned:
                    long_track_warned = True
                    self.log(f"No boundary detected for {running / 60:.1f} min - "
                             f"try lowering 'level drop' (currently "
                             f"{self.config.drop_db:.0f}dB)", "WARNING")
        finally:
            self._shutdown_ffmpeg()
            part_done.set()
            pump.join(timeout=30)
            try:
                part_file.unlink()
            except OSError:
                pass

        return local_t

    def _pump_part(self, part_file: Path, done: threading.Event):
        """
        Tail this part's mp3 and append it onto the master recording, so the
        recording - and therefore the track timeline - survives dropouts.
        """
        while not part_file.exists():
            if done.wait(0.2) and not part_file.exists():
                return

        try:
            with open(part_file, 'rb') as src:
                while True:
                    data = src.read(256 * 1024)
                    if data:
                        self._append_master(data)
                        continue
                    if done.is_set():
                        data = src.read()          # final drain
                        if data:
                            self._append_master(data)
                        return
                    time.sleep(0.2)
        except OSError as e:
            self.log(f"Could not append recording part: {e}", "ERROR")

    def _append_master(self, data: bytes):
        with self._master_lock:
            if self._master_fh:
                self._master_fh.write(data)
                self._master_fh.flush()
                self._master_bytes += len(data)

    @staticmethod
    def _read_exact(stream, nbytes: int) -> Optional[bytes]:
        """Read exactly nbytes from a pipe, or None once it runs dry."""
        buf = bytearray()
        while len(buf) < nbytes:
            part = stream.read(nbytes - len(buf))
            if not part:
                return None          # partial tail is discarded, < 0.5s
            buf.extend(part)
        return bytes(buf)

    def _drain_stderr(self, stream):
        """Surface ffmpeg problems without spamming the log with progress."""
        for raw in stream:
            line = raw.decode('utf-8', errors='replace').strip()
            if line and FFMPEG_PROBLEM_RE.search(line):
                self.log(f"ffmpeg: {line[:200]}", "WARNING")

    def _shutdown_ffmpeg(self):
        proc, self.proc = self.proc, None
        if not proc or proc.poll() is not None:
            return
        # SIGINT makes ffmpeg finalise the file instead of leaving it truncated.
        try:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=15)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=5)
            except Exception:
                pass

    # ----------------------------------------------------------- track output

    def _write_track(self, start: float, end: float, info: Dict,
                     boundary: Optional[Dict],
                     partial: bool = False) -> Optional[Path]:
        """Cut [start, end] out of the master recording as its own file."""
        pad = self.config.pad_seconds
        cut_start = max(0.0, start - pad)
        duration = (end + pad) - cut_start
        started_at = self._track_start_wall or datetime.now()

        # Advance to the next track before any early return, so a failed cut
        # cannot wedge the recorder on the same boundary forever.
        self._track_start = end
        self._track_start_wall = datetime.now()

        if duration <= 1.0:
            return None

        index = len(self.tracks) + 1
        suffix = ' (partial)' if partial else ''
        name = (f"{started_at.strftime('%Y-%m-%d %H-%M-%S')} - "
                f"Track {index:03d}{suffix}.mp3")
        out_file = self.stream_dir / name

        cmd = [
            'ffmpeg', '-hide_banner', '-nostdin', '-loglevel', 'error',
            '-ss', f'{cut_start:.3f}',
            '-i', str(self._master_path),
            '-t', f'{duration:.3f}',
            '-c', 'copy',
            '-id3v2_version', '3',
            '-metadata', f'title={out_file.stem}',
            '-metadata', f'album={info["name"]}',
            '-metadata', f'artist={info["uploader"]}',
            '-metadata', f'track={index}',
            '-metadata', f'date={started_at.strftime("%Y-%m-%d")}',
            '-metadata', f'comment={info["webpage_url"]} @ {start:.1f}s',
            '-y', str(out_file),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 or not out_file.exists():
            self.log(f"Failed to cut track {index:03d}: "
                     f"{result.stderr.strip()[:200]}", "ERROR")
            return None

        record = {
            'index': index,
            'file': out_file.name,
            'start': round(start, 3),
            'end': round(end, 3),
            'duration': round(end - start, 3),
            'started_at': started_at.isoformat(timespec='seconds'),
        }
        if boundary:
            record['gap'] = boundary
        if partial:
            record['partial'] = True
        self.tracks.append(record)

        mins, secs = divmod(int(end - start), 60)
        detail = (f" [gap {boundary['gap_duration']}s, -{boundary['depth_db']}dB]"
                  if boundary else " [cut short]")
        self.log(f"Track {index:03d} saved ({mins}:{secs:02d}){detail} - {name}",
                 "SUCCESS")
        if self.track_callback:
            self.track_callback(record)
        return out_file

    def _write_tracklist(self, session_stamp: str, session_start: datetime,
                         info: Dict):
        if not self.tracks or not self.stream_dir:
            return
        listing = {
            'stream': info['name'],
            'live_title': info['title'],
            'url': info['webpage_url'],
            'uploader': info['uploader'],
            'session_started': session_start.isoformat(timespec='seconds'),
            'recording': self._master_path.name if self._master_path else None,
            'settings': {
                'drop_db': self.config.drop_db,
                'min_gap_seconds': self.config.min_gap_seconds,
                'min_track_seconds': self.config.min_track_seconds,
            },
            'tracks': self.tracks,
        }
        path = self.stream_dir / f'tracklist {session_stamp}.json'
        path.write_text(json.dumps(listing, indent=2, ensure_ascii=False),
                        encoding='utf-8')
        self.log(f"Tracklist written: {path.name}")

    def _finish_recording(self):
        if not self._master_path or not self._master_path.exists():
            return
        if self.config.keep_recording:
            size_mb = self._master_path.stat().st_size / (1024 * 1024)
            self.log(f"Full recording kept: {self._master_path.name} "
                     f"({size_mb:.0f} MB)")
        else:
            try:
                self._master_path.unlink()
                self.log("Removed working recording")
            except OSError:
                pass

    def request_stop(self):
        """Stop recording; the in-progress track is flushed to disk."""
        if self.stop_requested:
            return
        self.stop_requested = True
        self._stop_event.set()
        self.log("Stopping - finishing current track...", "WARNING")
        self._shutdown_ffmpeg()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    url = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else str(
        Path.home() / 'Downloads' / 'YouTube' / 'Livestreams')

    splitter = LivestreamSplitter()
    signal.signal(signal.SIGINT, lambda *_: splitter.request_stop())
    splitter.run(url, output_dir)


if __name__ == '__main__':
    main()
