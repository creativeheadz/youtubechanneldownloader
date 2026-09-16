# Livestream → Tracks

Records a live YouTube stream and writes each song out as its own MP3, into a
folder named after the stream.

```
python livestream_splitter.py "https://www.youtube.com/watch?v=tRsQsTMvPNg" ~/Downloads/YouTube
```

Or in the GUI: paste the URL into **Livestream → Tracks** and press
**Start Recording**. Press **Stop Recording** (or Ctrl+C on the CLI) when done —
the song that is still playing is flushed to disk before exit.

## What you get

```
Claude FM 🎵 music for thinking and building/
├── 2026-08-01 21-38-05 - Track 001.mp3
├── 2026-08-01 21-40-11 - Track 002.mp3
├── 2026-08-01 21-42-30 - Track 003 (partial).mp3   ← cut short by stopping
├── tracklist 2026-08-01 21-38-05.json
└── .recording/
    └── session 2026-08-01 21-38-05.mp3             ← the unsplit recording
```

Tracks are 320kbps CBR MP3 with ID3 tags (album = stream name, artist =
channel, comment = source URL and offset). `tracklist ….json` records every
cut point, so you can re-cut differently from the kept recording without
re-recording the stream.

The folder name deliberately drops the trailing timestamp YouTube puts on live
titles ("… 2026-08-01 21:33"), so every session for a stream lands in the same
directory instead of creating a new one each time.

## How boundaries are found

Detection is **relative, not absolute**. Music streams are loudness-normalised
and usually cross-fade, so the audio never actually goes silent — on the stream
above, the quiet point between two songs only reaches about −33 dBFS against a
−18 dBFS playing level. `ffmpeg`'s `silencedetect` finds nothing there at any
usable threshold.

Instead the recorder measures a loudness envelope twice a second and looks for a
sustained **dip below the recent playing level**. The cut is placed at the
quietest instant of the dip — for a cross-fade, the moment the outgoing song has
faded out and the incoming one has not yet come up.

| Setting | Default | Meaning |
|---|---|---|
| Level drop (dB) | 9 | How far below the running level counts as a gap |
| Min gap (s) | 1.5 | How long it must stay down |
| Min track (s) | 45 | Ignore boundaries that would make a shorter track — songs have quiet passages |

If everything ends up in one huge track, **lower** the level drop. If songs are
being split in the middle, **raise** it, or raise min track.

## Dropouts

`ffmpeg`'s HLS demuxer gives up on YouTube's live playlists every few minutes
("EOF while reading input"), and it cannot re-sign an expired URL, so its own
`-reconnect` flags do not help — with them it fails *sooner*, on
`cannot reuse HTTP connection for different host`.

So the recorder supervises `ffmpeg` itself: when it exits, yt-dlp is asked for a
fresh URL and the new audio is **appended onto the same recording**. Because the
timeline never resets, a song playing across a dropout still comes out as one
track rather than two halves. Only a genuine stop (or five failed reconnects in
a row) ends the session.

## Notes

- Bandwidth: live broadcasts rarely publish an audio-only rendition, so a muxed
  format is used and the video discarded. The format selector caps height at
  360p — on YouTube that is the cheapest tier still carrying full AAC-LC audio
  (144p/240p drop to HE-AAC), ~960kbps instead of ~4.5Mbps for *the same audio*.
- Browser cookies are picked up automatically; without them YouTube starts
  returning 403s on longer recordings. Set `browser_for_cookies = ''` to opt out.
- Disk: the kept recording is ~144 MB/hour. Untick **Keep full recording**
  (or set `keep_recording = False`) to delete it once the session ends.
