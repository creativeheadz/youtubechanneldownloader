# YouTube Downloader

A desktop app for pulling videos off YouTube in bulk: point it at a channel or
playlist, tick what you want, and download it as video or as tagged audio. It
also records live streams and cuts them into one file per track.

```
python run_gui.py
```

## What it does

- **Channel or playlist** — lists every video, then downloads the ones you tick.
- **Single video** — paste a link, press Download.
- **Audio only** — mp3, m4a, opus, flac or wav, tagged with title, artist and
  date. It fetches the audio stream, so it never downloads the picture at all.
  See [AUDIO_ONLY.md](AUDIO_ONLY.md).
- **Livestream → tracks** — records a stream and writes each song as its own
  MP3 while it plays. See [LIVESTREAM_SPLITTING.md](LIVESTREAM_SPLITTING.md).
- **Preview and log** — the thumbnail of the selected (and the downloading)
  video, and a running log of what yt-dlp is doing.

## Requirements

| | |
|---|---|
| Python | 3.9 or newer, with tkinter |
| ffmpeg | required for audio, and for merging video+audio streams |
| Node or Deno | optional, but YouTube's player challenges need a JS runtime |
| YouTube Data API key | optional, makes harvesting large channels much faster |

**ffmpeg**

```bash
sudo apt install ffmpeg        # Debian/Ubuntu
brew install ffmpeg            # macOS
winget install ffmpeg          # Windows
```

## Install

```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python run_gui.py
```

On Windows you can also double-click `launch_gui.bat` (with a console) or
`launch_gui_silent.vbs` (without), or build a standalone .exe — see
[LAUNCHER_GUIDE.md](LAUNCHER_GUIDE.md).

## The window

```
Save to   [ ~/Downloads/YouTube ]                    [Browse] [Open]
┌ Channel / Playlist │ Single video │ Livestream │ Settings ┐
│ Channel URL [ …………………………………………………… ]        [ Harvest ] │
└──────────────────────────────────────────────────────────┘
┌ search ─────────────────── [All] [None] ┐┌ Preview ──────┐
│ ☑  1  Track title              1:02:00  ││    thumbnail  │
│ ☑  2  Another one                 4:21  │├ Log ──────────┤
│ ☐  3  Not this one                1:35  ││ 21:06 ✓ done  │
└─────────────────────────────────────────┘└───────────────┘
Save as [ Video │ Audio ] mp3 ▾ 320 ▾   [Download selected] [Stop]
```

- The **output folder** and the **Video / Audio** switch apply to everything,
  whichever tab you are on.
- In the table: click the **box** to include or exclude a video, click the
  **row** to preview it, **Space** toggles the highlighted one. Unticked rows
  grey out. **All** and **None** apply to whatever the search box is showing.
- **Dark / Light** switch sits in the top right.

### A typical run

1. Paste a channel URL — `youtube.com/@handle`, `/channel/UC…`, or a playlist
   link — into the **Channel / Playlist** tab and press **Harvest**.
2. Untick anything you don't want, or search and use **None** then tick a few.
3. Pick **Video** or **Audio** in the bottom bar.
4. **Download selected**. Progress runs along the bottom; **Stop** ends the run
   after the current video.

## Where files land

```
~/Downloads/YouTube/
└── ChannelName/                     ← made automatically from the channel
    ├── Some Video.mp4               ← or .mp3/.m4a/… in audio mode
    └── Another Video.mp4
```

Single-video downloads go straight into the output folder. Livestream
recordings get their own folder named after the stream.

## YouTube API key (optional)

Without a key the app asks yt-dlp to list the channel, which works but is slow
on big channels. With a key it uses the official API instead.

1. Create a key in the [Google Cloud console](https://console.cloud.google.com/)
   and enable **YouTube Data API v3** — the long version is in
   [documentation/SETUP_OFFICIAL_API.md](documentation/SETUP_OFFICIAL_API.md).
2. Paste it into the **Settings** tab and press **Save key**.

Keys are kept in `.env`, one per line, which is gitignored — do not paste a key
into any file that gets committed.

## Command line

The GUI is the main way in, but each piece runs on its own:

```bash
python youtube_channel_downloader.py <channel_url> [output_dir]   # whole channel
python livestream_splitter.py <livestream_url> [output_dir]       # record + split
python extract_mp3.py <folder> [output_folder]                    # videos you already have
```

## Project layout

| File | What it is |
|---|---|
| `run_gui.py` | launcher for the GUI |
| `gui_app.py` | the CustomTkinter interface |
| `downloader_core.py` | harvesting and downloading, video and audio |
| `youtube_api.py` | YouTube Data API v3 client |
| `livestream_splitter.py` | live recording and track splitting |
| `extract_mp3.py` | batch MP3 conversion of existing files |
| `youtube_channel_downloader.py` | command-line wrapper for the core |
| `documentation/` | older setup guides and design notes |

## Troubleshooting

**"ffmpeg is required for audio-only downloads"** — install ffmpeg and make
sure it is on PATH. The Settings tab says whether it was found.

**HTTP 403, or "Sign in to confirm you're not a bot"** — the downloader
retries by re-extracting, then without cookies, then against the `tv` and
`android_vr` players. If everything fails, log into YouTube in Firefox, Chrome,
Brave or Edge; cookies are picked up from the first one that has them.

**"No JavaScript runtime found"** — install Node or Deno. Without one, some
formats are unavailable. A Node installed through nvm is found automatically.

**Harvest is slow** — add an API key (see above).

**Some videos fail** — private, removed and members-only videos are reported
per video in the log; the rest of the run continues.

## Notes

For personal use. Respect YouTube's Terms of Service and copyright law.
