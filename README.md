# loony-downloader

A toolkit for downloading and splitting videos. Built on [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org/). Supports YouTube, Instagram, Twitter/X, TikTok, and 1000+ other sites.

---

## Tools

| Script | Purpose |
|---|---|
| `pipeline.py` | **Full pipeline** — download, extract chapters, split, index, notify |
| `download.py` | Download videos from 1000+ sites |
| `split.py` | Split a local video into segments by chapter timestamps |
| `download.js` / `split.js` | Node.js equivalents of the above |

---

## Requirements

| Dependency | Install |
|---|---|
| Python 3.11+ | [python.org](https://www.python.org/) |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | `pip install yt-dlp` |
| [FFmpeg](https://ffmpeg.org/) | `sudo apt install ffmpeg` / `brew install ffmpeg` |

```bash
python3 -m venv venv
source venv/bin/activate
pip install yt-dlp
```

---

## Quick Start

```bash
# Download a video and split it by chapters in one command
python pipeline.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Download only
python download.py "https://www.youtube.com/watch?v=VIDEO_ID" -o ~/Videos

# Split a local file by chapters in its metadata
python split.py video.mp4 --info-json video.info.json -o ./chapters

# Split a local file using manual timestamps
python split.py video.mp4 --timestamps-file timestamps.json
```

---

## Configuration

All tools read `~/.loonyrc` for defaults. CLI flags always override config values.

Create `~/.loonyrc`:

```toml
[download]
output_dir     = "~/Videos"
quality        = "bestvideo[height=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best"
retries        = 5
rate_limit     = 2097152   # 2 MB/s in bytes; 0 = no limit
subtitles      = false
embed_thumbnail = false
notify         = true
no_playlist    = false

[split]
output_dir     = "~/splits"
subfolders     = false
reencode       = false
index          = false
skip_existing  = true
embed_metadata = false
thumbnails     = false

[pipeline]
download_dir   = "~/Videos"
splits_dir     = "~/splits"
notify         = true
subfolders     = true
index          = true
skip_existing  = true
embed_metadata = true
```

Pass `--config /path/to/file` to any tool to use a different config file.

---

## Pipeline

`pipeline.py` runs the full workflow in one command:
**download → extract chapters → split → retry failures → generate index → notify**

```bash
python pipeline.py <url> [urls...] [options]
# or
scripts/pipeline.sh <url> [urls...]
```

### Options

| Flag | Description |
|---|---|
| `--batch-file <file>` | Text file with one URL per line (`#` lines are comments) |
| `-o, --output <dir>` | Download output directory |
| `--splits-dir <dir>` | Directory for split segments |
| `-q, --quality <selector>` | yt-dlp format selector |
| `--retries <n>` | Retry attempts per URL |
| `--rate-limit <rate>` | Max download speed, e.g. `2M`, `500K`, `1G` |
| `--resume` | Resume interrupted downloads |
| `--subtitles` | Download subtitles alongside video |
| `--subtitle-langs <langs>` | Comma-separated language codes (default: `en`) |
| `--embed-thumbnail` | Embed thumbnail into output file |
| `--no-playlist` | Download only the single video, not the full playlist |
| `--cookies <file>` | Netscape-format cookies file |
| `--header "Key: Value"` | Custom HTTP header (repeatable) |
| `--prefix <prefix>` | Filename prefix for each segment |
| `--skip-existing` | Skip segments whose output file already exists |
| `--reencode` | Re-encode with libx264/aac instead of lossless stream copy |
| `--thumbnails` | Extract a JPEG thumbnail for each segment |
| `--subfolders` | Create one subdirectory per segment |
| `--embed-metadata` | Embed title and track number into each split |
| `--index` | Write `index.json` and `index.md` listing all segments |
| `--dry-run` | Print what would happen; do not download or split |
| `--notify` | Send a desktop notification when done |
| `--verbose` | Enable verbose output |
| `--config <file>` | Override config file path |

### Examples

```bash
# Full pipeline — download and split by chapters
python pipeline.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Preview what would happen without doing anything
python pipeline.py URL --dry-run

# Full pipeline with all organisation features
python pipeline.py URL --subfolders --index --embed-metadata --thumbnails --notify

# Batch: process all URLs in a file
python pipeline.py --batch-file urls.txt --skip-existing --notify

# Throttle bandwidth, resume if interrupted
python pipeline.py URL --rate-limit 2M --resume

# Download at 2am
python pipeline.py URL --schedule 02:00 --notify
```

### Output structure

With `--subfolders --index`, the output looks like:

```
splits/
  <video-id>/
    01_Introduction/
      01_Introduction.mp4
      01_Introduction.jpg       # with --thumbnails
    02_Getting_Started/
      02_Getting_Started.mp4
    ...
    index.json
    index.md
```

### How chapter extraction works

The pipeline forces `--write-info-json` on every download. yt-dlp embeds chapter metadata in the `.info.json` file. The pipeline reads the `chapters` array from that file to determine split points. If a video has no chapters, the split step is skipped and the full video is left in the download directory.

---

## Downloader

```bash
python download.py <url> [urls...] [options]
```

### Options

| Flag | Default | Description |
|---|---|---|
| `-o, --output <dir>` | `./downloads` | Output directory |
| `-q, --quality <selector>` | `best` | yt-dlp format selector |
| `--audio` | off | Extract audio only as MP3 (192 kbps) |
| `--filename <template>` | `%(title)s.%(ext)s` | yt-dlp output template |
| `--retries <n>` | `3` | Retry attempts per URL |
| `--rate-limit <rate>` | — | Max speed: `2M`, `500K`, `1G` |
| `--resume` | off | Resume interrupted downloads |
| `--subtitles` | off | Download subtitles/captions |
| `--subtitle-langs <langs>` | `en` | Comma-separated language codes |
| `--embed-thumbnail` | off | Embed thumbnail into output file |
| `--write-info-json` | off | Write `.info.json` metadata file |
| `--no-playlist` | off | Single video only, skip playlist |
| `--cookies <file>` | — | Netscape-format cookies file |
| `--header "Key: Value"` | — | Custom HTTP header (repeatable) |
| `--batch-file <file>` | — | Text file with one URL per line |
| `--schedule <HH:MM>` | — | Start at this local time (24-hour) |
| `--dry-run` | off | Print what would happen; do not download |
| `--notify` | off | Desktop notification when done |
| `--verbose` | off | Verbose yt-dlp output |
| `--quiet` | off | Suppress all non-error output |
| `--config <file>` | `~/.loonyrc` | Config file path |

### Examples

```bash
# Single video
python download.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Multiple URLs
python download.py URL1 URL2 URL3 -o ~/Videos

# Audio only (MP3)
python download.py URL --audio

# 1080p MP4, fall back to 720p
python download.py URL -q "bestvideo[height=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best"

# Download with subtitles and embedded thumbnail
python download.py URL --subtitles --embed-thumbnail

# Resume a partial download at 2 MB/s
python download.py URL --resume --rate-limit 2M

# Process a list of URLs from a file, notify when done
python download.py --batch-file urls.txt --notify

# Start at 2am (off-peak)
python download.py URL --schedule 02:00

# Preview without downloading
python download.py URL --dry-run

# Whole playlist
python download.py "https://www.youtube.com/playlist?list=PLAYLIST_ID"

# Single video from a playlist URL (skip the rest)
python download.py "https://www.youtube.com/watch?v=VIDEO_ID&list=PLAYLIST_ID" --no-playlist

# Age-restricted content
python download.py URL --cookies ~/Downloads/cookies.txt
```

### Batch file format

```
# urls.txt — lines starting with # are ignored
https://www.youtube.com/watch?v=VIDEO_ID_1
https://www.youtube.com/watch?v=VIDEO_ID_2
https://vimeo.com/VIDEO_ID
```

### Programmatic use

```python
from download import download_videos

result = download_videos(
    urls=["https://www.youtube.com/watch?v=VIDEO_ID"],
    output_path="./downloads",
    quality="bestvideo+bestaudio/best",
    retries=3,
    rate_limit=2097152,         # 2 MB/s
    resume=True,
    subtitles=True,
    embed_thumbnail=True,
    write_info_json=True,
    notify=True,
)

print(result["succeeded"])   # list of URLs that worked
print(result["failed"])      # list of URLs that failed
```

---

## Splitter

```bash
python split.py <input-file> [options]
```

### Options

| Flag | Default | Description |
|---|---|---|
| `-o, --output <dir>` | `./splits` | Output directory |
| `--prefix <prefix>` | — | String prepended to each filename |
| `--info-json <file>` | — | Auto-extract chapters from a yt-dlp `.info.json` |
| `--timestamps-file <file>` | — | JSON file: `[[timestamp, label], ...]` |
| `--skip-existing` | off | Skip segments whose file already exists |
| `--reencode` | off | Re-encode with libx264/aac (instead of lossless copy) |
| `--thumbnails` | off | Extract a JPEG thumbnail per segment |
| `--subfolders` | off | Create one subdirectory per segment |
| `--embed-metadata` | off | Embed title and track number into each split |
| `--index` | off | Write `index.json` and `index.md` |
| `--config <file>` | `~/.loonyrc` | Config file path |

### Examples

```bash
# Split using chapters embedded in a yt-dlp info JSON
python split.py video.mp4 --info-json video.info.json

# Split using a manual timestamps file
python split.py video.mp4 --timestamps-file timestamps.json -o ./chapters

# Full output: subfolders, thumbnails, metadata, index
python split.py video.mp4 --info-json video.info.json \
  --subfolders --thumbnails --embed-metadata --index

# Resume a partial split — skip segments already on disk
python split.py video.mp4 --info-json video.info.json --skip-existing

# Re-encode (for players that choke on stream-copy splits)
python split.py video.mp4 --timestamps-file ts.json --reencode
```

### Timestamps file format

```json
[
  ["0:00:00", "Introduction"],
  ["0:10:14", "Chapter One"],
  ["1:05:00", "Chapter Two"]
]
```

Timestamps accept `H:MM:SS`, `M:SS`, or raw seconds. The last segment always runs to the end of the video.

### Output naming

```
01_Introduction.mp4
02_Chapter_One.mp4
03_Chapter_Two.mp4
```

With `--prefix pytorch`:
```
01_pytorch_Introduction.mp4
02_pytorch_Chapter_One.mp4
```

With `--subfolders`:
```
Introduction/01_Introduction.mp4
Chapter_One/02_Chapter_One.mp4
```

### Programmatic use

```python
from split import split_video, extract_chapters_from_info_json

# From info JSON
timestamps = extract_chapters_from_info_json("video.info.json")

results = split_video(
    input_file="video.mp4",
    timestamps=timestamps,
    output_dir="./chapters",
    prefix="pytorch",
    skip_existing=True,
    embed_metadata=True,
    generate_index=True,
)

for seg in results:
    status = "skipped" if seg["skipped"] else ("ok" if seg["success"] else "FAILED")
    print(f"  [{status}] {seg['label']} → {seg['path']}")
```

---

## Node.js

`download.js` and `split.js` are standalone Node.js equivalents. They require yt-dlp and ffmpeg on your `PATH` and do not need any npm packages.

```bash
node download.js <url> [urls...] [options]
node split.js <input-file> [output-dir] [prefix]
```

**Note:** The Node.js tools cover the original feature set. New features (pipeline, config file, auto-chapter extraction, etc.) are Python-only.

---

## Format selector reference

| Selector | Result |
|---|---|
| `bestvideo+bestaudio/best` | Best quality, merges separate streams (default) |
| `bestvideo[height=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best` | 1080p MP4, fall back to 720p |
| `bestvideo[height<=720]+bestaudio/best[height<=720]` | Cap at 720p |
| `bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]` | Prefer MP4 container |
| `bestaudio/best` | Audio stream only |
| `worst` | Lowest quality (fast testing) |

Run `yt-dlp -F <url>` to list every available format for a specific URL.

> **Why does 1080p show two download bars?** YouTube stores video and audio as separate streams above 720p. yt-dlp downloads both and merges them with FFmpeg. This is expected — you are not downloading the file twice.

---

## Cookies

Some platforms require authentication. Export your browser cookies in Netscape format and pass them with `--cookies`.

**Browser extensions:**
- Chrome / Edge: [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
- Firefox: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)

```bash
python download.py URL --cookies ~/Downloads/cookies.txt
```

---

## Exit codes

| Code | Meaning |
|---|---|
| `0` | All operations succeeded |
| `1` | One or more URLs or segments failed |

---

## Disclaimer

Use this tool only to download content you have the right to access. Respect each platform's Terms of Service. Do not use it to download private, paywalled, or DRM-protected content without authorisation.
