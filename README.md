# loony-downloader

A production-ready toolkit for downloading and splitting videos. Includes a video downloader built on [yt-dlp](https://github.com/yt-dlp/yt-dlp) and a video splitter powered by [FFmpeg](https://ffmpeg.org/). Supports YouTube, Instagram, Twitter/X, and 1000+ other sites. All tools are available in both Python and Node.js with identical behaviour.

---

## Tools

| Script | Purpose |
|---|---|
| `download.py` / `download.js` | Download videos from 1000+ sites via yt-dlp |
| `split.py` / `split.js` | Split a local video file into segments using chapter timestamps |

---

## Features

### Downloader
- Batch downloads (multiple URLs in one command)
- Quality/format selection via yt-dlp format selectors
- Audio-only extraction to MP3 (192 kbps)
- Custom output directory and filename templates
- Retry mechanism with per-fragment retries
- Cookie file support for age-restricted or login-gated content
- Custom HTTP headers
- Per-URL success/failure tracking — exits with code 1 if any URL fails

### Splitter
- Split any video file into labelled segments using chapter timestamps
- Lossless, near-instant splits via `ffmpeg -c copy` (no re-encoding)
- Auto-detects video duration — last segment always runs to end of file
- Sequential output naming: `01_Chapter_Name.mp4`, `02_Next_Chapter.mp4`, …
- Optional filename prefix per batch

---

## Requirements

| Dependency | Purpose |
|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Core download engine |
| [FFmpeg](https://ffmpeg.org/) | Merging video+audio streams; MP3 extraction; video splitting |

---

## Installation

### Python

```bash
# Recommended: use a virtual environment
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install yt-dlp
```

Or install globally with pipx (no venv needed):

```bash
pipx install yt-dlp
```

### Node.js

No npm packages required. yt-dlp must be on your `PATH`.

```bash
# yt-dlp is a Python tool — install it first (see above)
node download.js --help
```

### FFmpeg

```bash
# Ubuntu / Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (via Chocolatey)
choco install ffmpeg
```

---

## Usage — Python

```
python download.py <url> [url2 ...] [options]
```

### Options

| Flag | Default | Description |
|---|---|---|
| `-o, --output <dir>` | `./downloads` | Output directory |
| `-q, --quality <selector>` | `best` | yt-dlp format selector |
| `--audio` | off | Extract audio only as MP3 |
| `--filename <template>` | `%(title)s.%(ext)s` | yt-dlp output template |
| `--retries <n>` | `3` | Retry attempts per URL |
| `--cookies <file>` | — | Path to a Netscape-format cookies file |
| `--header "Key: Value"` | — | Add a custom HTTP header (repeatable) |

### Examples

```bash
# Single video — best quality
python download.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Multiple URLs
python download.py URL1 URL2 URL3

# Save to a specific folder
python download.py URL -o ~/Videos

# Audio only (MP3)
python download.py URL --audio

# Cap resolution at 1080p
python download.py URL -q "bestvideo[height<=1080]+bestaudio/best[height<=1080]"

# 720p MP4 specifically
python download.py URL -q "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]"

# Custom filename: include upload date
python download.py URL --filename "%(upload_date)s - %(title)s.%(ext)s"

# Age-restricted video using exported cookies
python download.py URL --cookies cookies.txt

# Custom HTTP headers
python download.py URL --header "Referer: https://example.com" --header "X-Custom: value"

# Combine flags
python download.py URL1 URL2 -o ~/Videos -q "bestvideo+bestaudio/best" --retries 5
```

### Programmatic use

```python
from download import download_videos

result = download_videos(
    urls=["https://www.youtube.com/watch?v=VIDEO_ID"],
    output_path="./downloads",
    quality="bestvideo+bestaudio/best",
    audio_only=False,
    filename_template="%(title)s.%(ext)s",
    retries=3,
    cookies_file=None,       # e.g. "cookies.txt"
    headers=None,            # e.g. ["Referer: https://example.com"]
)

print(result["succeeded"])  # list of URLs that succeeded
print(result["failed"])     # list of URLs that failed
```

---

## Usage — Node.js

```
node download.js <url> [url2 ...] [options]
```

### Options

| Flag | Default | Description |
|---|---|---|
| `-o, --output <dir>` | `./downloads` | Output directory |
| `-q, --quality <selector>` | `best` | yt-dlp format selector |
| `--audio` | off | Extract audio only as MP3 |
| `--filename <template>` | `%(title)s.%(ext)s` | yt-dlp output template |
| `--retries <n>` | `3` | Retry attempts per URL |
| `--cookies <file>` | — | Path to a Netscape-format cookies file |
| `--header "Key: Value"` | — | Add a custom HTTP header (repeatable) |
| `-h, --help` | — | Show help |

### Examples

```bash
# Single video
node download.js "https://www.youtube.com/watch?v=VIDEO_ID"

# Multiple URLs, custom output
node download.js URL1 URL2 -o ~/Videos

# Audio only
node download.js URL --audio

# 720p cap
node download.js URL -q "bestvideo[height<=720]+bestaudio/best[height<=720]"

# Cookies + custom header
node download.js URL --cookies cookies.txt --header "Referer: https://example.com"
```

### Programmatic use

```js
const { downloadVideos } = require("./download");

const { succeeded, failed } = await downloadVideos({
  urls: ["https://www.youtube.com/watch?v=VIDEO_ID"],
  outputDir: "./downloads",
  quality: "best",
  audioOnly: false,
  filenameTemplate: "%(title)s.%(ext)s",
  retries: 3,
  cookiesFile: null,     // e.g. "cookies.txt"
  headers: [],           // e.g. ["Referer: https://example.com"]
});

console.log("Succeeded:", succeeded);
console.log("Failed:", failed);
```

---

## Format selector reference

yt-dlp format selectors give fine-grained control over what gets downloaded.

| Selector | Meaning |
|---|---|
| `bestvideo+bestaudio/best` | Best separate streams merged (default) |
| `bestvideo[height<=1080]+bestaudio/best[height<=1080]` | Best quality up to 1080p |
| `bestvideo[height<=720]+bestaudio/best[height<=720]` | Best quality up to 720p |
| `bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]` | Prefer MP4 container |
| `bestaudio/best` | Audio stream only (use with `--audio` for MP3 output) |
| `worst` | Lowest quality (fast testing) |

Run `yt-dlp -F <url>` to list all available formats for a specific URL.

---

## Cookies

Some platforms require authentication for age-restricted or members-only content. Export your browser cookies in Netscape format and pass them with `--cookies`.

**Browser extensions that export Netscape-format cookies:**
- Chrome / Edge: [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
- Firefox: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)

```bash
python download.py URL --cookies ~/Downloads/cookies.txt
```

> Only use cookies exported from your own browser session for content you have legitimate access to.

---

## Exit codes

| Code | Meaning |
|---|---|
| `0` | All URLs downloaded successfully |
| `1` | One or more URLs failed |

---

## Supported platforms

yt-dlp supports 1000+ sites including YouTube, Instagram, Twitter/X, TikTok, Vimeo, Twitch, Reddit, and many more. See the [full extractor list](https://github.com/yt-dlp/yt-dlp/blob/master/supportedSites.md).

---

---

## Video Splitter

Split a locally downloaded video into labelled chapter segments using an array of timestamps.

### Usage — Python

```bash
python split.py <input-file> [output-dir] [--prefix <prefix>]
```

### Usage — Node.js

```bash
node split.js <input-file> [output-dir] [prefix]
```

### Options

| Argument | Default | Description |
|---|---|---|
| `input-file` | *(required)* | Path to the input video file |
| `output-dir` | `./splits` | Directory to write segment files into |
| `--prefix` / `prefix` | *(none)* | Optional string prepended to each output filename |

### Examples

```bash
# Python — split into ./splits/
python split.py video.mp4

# Python — custom output dir and prefix
python split.py video.mp4 -o ./chapters --prefix algebra

# Node.js — split into ./splits/
node split.js video.mp4

# Node.js — custom output dir and prefix
node split.js video.mp4 ./chapters algebra
```

### Output naming

Segments are written as:

```
01_Exponent_Rules.mp4
02_Simplifying_using_Exponent_Rules.mp4
03_Simplifying_Radicals.mp4
...
```

### Defining timestamps

Edit the `TIMESTAMPS` / `EXAMPLE_TIMESTAMPS` array in `split.js` / `split.py`:

```js
// split.js
const TIMESTAMPS = [
  ["0:00:00", "Intro"],
  ["0:10:14", "Chapter Two"],
  ["1:05:00", "Chapter Three"],
  // ...
];
```

```python
# split.py
EXAMPLE_TIMESTAMPS = [
    ("0:00:00", "Intro"),
    ("0:10:14", "Chapter Two"),
    ("1:05:00", "Chapter Three"),
    # ...
]
```

### Programmatic use — Python

```python
from split import split_video

split_video(
    input_file="video.mp4",
    timestamps=[
        ("0:00:00", "Intro"),
        ("0:10:14", "Chapter Two"),
    ],
    output_dir="./chapters",
    prefix="algebra",
)
```

### Programmatic use — Node.js

```js
const { splitVideo } = require("./split");

splitVideo("video.mp4", [
  ["0:00:00", "Intro"],
  ["0:10:14", "Chapter Two"],
], "./chapters", "algebra");
```

> **Note:** Splitting uses `ffmpeg -c copy` — no re-encoding occurs. Splits are lossless and complete in seconds regardless of file size.

---

## Disclaimer

Use this tool only to download content you have the right to download. Respect each platform's Terms of Service. Do not use it to download private, paywalled, or DRM-protected content without authorisation.
