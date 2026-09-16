# Audio only (no video)

Flip **Save as** to **Audio** in the bar at the bottom of the window, and
every download — *Download selected* for a channel or playlist, and the
*Download* button on the **Single video** tab — saves just the sound.

```
Save as  [ Video | Audio ]   mp3 ▾   320 ▾ kbps
```

This is not "download the video and throw the picture away": yt-dlp asks
YouTube for the audio-only stream, so a 1 GB video becomes a few MB of
transfer. ffmpeg then puts that stream into the container you picked and tags
it with the title, uploader and upload date.

## Formats

| Format | What happens |
|--------|--------------|
| `mp3`  | Re-encoded at the chosen bitrate (320 kbps default). Plays anywhere. |
| `m4a`  | YouTube's AAC stream, re-containered — no quality loss, no re-encode. |
| `opus` | YouTube's Opus stream, re-containered — smallest file, no re-encode. |
| `flac` | Lossless container around a lossy source: bigger files, no gain. |
| `wav`  | Uncompressed, no tags. For editing, not for listening. |

The bitrate box only applies to the lossy formats, so it greys out for `flac`
and `wav`. If you want the best sound per byte and your player supports it,
use `m4a` or `opus` — they skip re-encoding entirely. `mp3` is the safe choice
for car stereos, DJ software and old hardware.

## Requirements

ffmpeg must be on PATH. Without it the download is refused up front rather
than failing after the bytes have been fetched:

```
Linux:   sudo apt install ffmpeg
macOS:   brew install ffmpeg
Windows: winget install ffmpeg
```

## Already downloaded the videos?

`extract_mp3.py` converts a folder of existing video files to 320 kbps MP3
without re-downloading anything:

```
python extract_mp3.py ~/Downloads/YouTube/SomeChannel
```

## From code

```python
from downloader_core import YouTubeChannelDownloader, DownloadConfig

config = DownloadConfig()
config.audio_only = True
config.audio_format = 'mp3'   # mp3 | m4a | opus | flac | wav
config.audio_quality = '320'  # kbps, lossy formats only

downloader = YouTubeChannelDownloader(config)
downloader.download_channel_videos(channel_url, output_dir, video_ids)
```
