# downloader

A production-ready video downloader built on [yt-dlp](https://github.com/yt-dlp/yt-dlp). Supports YouTube, Instagram, Twitter/X, and 1000+ other sites. Available as a Python script and a Node.js script — both share identical CLI flags and behaviour.

---

## Features

- Batch downloads (multiple URLs in one command)
- Quality/format selection via yt-dlp format selectors
- Audio-only extraction to MP3 (192 kbps)
- Custom output directory and filename templates
- Retry mechanism with per-fragment retries
- Cookie file support for age-restricted or login-gated content
- Custom HTTP headers
- Per-URL success/failure tracking — exits with code 1 if any URL fails

---

## Requirements

| Dependency | Purpose |
|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Core download engine |
| [FFmpeg](https://ffmpeg.org/) | Merging video+audio streams; MP3 extraction |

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

## Disclaimer

Use this tool only to download content you have the right to download. Respect each platform's Terms of Service. Do not use it to download private, paywalled, or DRM-protected content without authorisation.
