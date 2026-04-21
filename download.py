import os
import re
import sys
import argparse
import logging
from typing import List, Optional

import yt_dlp


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

_last_percent: dict = {}


def _is_valid_url(url: str) -> bool:
    return bool(re.match(r"^https?://", url.strip()))


def progress_hook(d: dict) -> None:
    filename = d.get("filename", "")
    status = d["status"]

    if status == "downloading":
        percent = d.get("_percent_str", "").strip()
        speed = d.get("_speed_str", "N/A").strip()
        eta = d.get("_eta_str", "N/A").strip()
        # Avoid log spam — only log when percent changes
        if percent and _last_percent.get(filename) != percent:
            _last_percent[filename] = percent
            logger.info("  %s  speed=%s  eta=%s", percent, speed, eta)

    elif status == "finished":
        _last_percent.pop(filename, None)
        logger.info("Finished: %s", os.path.basename(d.get("filename", "")))

    elif status == "error":
        logger.error("Error during download of: %s", filename)


def build_ydl_opts(
    output_path: str,
    quality: str,
    audio_only: bool,
    filename_template: str,
    retries: int,
    cookies_file: Optional[str],
    headers: Optional[List[str]],
) -> dict:
    opts: dict = {
        "outtmpl": os.path.join(output_path, filename_template),
        "retries": retries,
        "fragment_retries": retries,
        "quiet": True,          # suppress yt-dlp's own output; we use progress_hooks
        "no_warnings": False,
        "progress_hooks": [progress_hook],
        "noplaylist": False,
        # Merge best video+audio into a single container by default
        "merge_output_format": "mp4",
    }

    if audio_only:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
    else:
        # "bestvideo+bestaudio/best" selects the highest quality stream pair,
        # falling back to the single best stream when separate tracks aren't available.
        opts["format"] = quality if quality != "best" else "bestvideo+bestaudio/best"

    if cookies_file:
        if not os.path.isfile(cookies_file):
            logger.warning("Cookies file not found: %s — skipping", cookies_file)
        else:
            opts["cookiefile"] = cookies_file

    if headers:
        parsed: dict = {}
        for h in headers:
            if ":" not in h:
                logger.warning("Ignoring malformed header (missing ':'): %s", h)
                continue
            key, _, value = h.partition(":")
            parsed[key.strip()] = value.strip()
        if parsed:
            opts["http_headers"] = parsed

    return opts


def download_videos(
    urls: List[str],
    output_path: str = "./downloads",
    quality: str = "best",
    audio_only: bool = False,
    filename_template: str = "%(title)s.%(ext)s",
    retries: int = 3,
    cookies_file: Optional[str] = None,
    headers: Optional[List[str]] = None,
) -> dict:
    """
    Download one or more videos using yt-dlp.

    Returns:
        dict with keys "succeeded" and "failed" (lists of URLs).
    """
    valid_urls = [u for u in urls if _is_valid_url(u)]
    invalid = [u for u in urls if not _is_valid_url(u)]
    for u in invalid:
        logger.error("Skipping invalid URL: %s", u)

    if not valid_urls:
        logger.error("No valid URLs to download.")
        return {"succeeded": [], "failed": list(urls)}

    os.makedirs(output_path, exist_ok=True)
    opts = build_ydl_opts(
        output_path, quality, audio_only, filename_template,
        retries, cookies_file, headers,
    )

    succeeded: List[str] = []
    failed: List[str] = list(invalid)

    with yt_dlp.YoutubeDL(opts) as ydl:
        for url in valid_urls:
            logger.info("Downloading: %s", url)
            try:
                ydl.download([url])
                succeeded.append(url)
                logger.info("Success: %s", url)
            except yt_dlp.utils.DownloadError as exc:
                logger.error("Download error [%s]: %s", url, exc)
                failed.append(url)
            except Exception as exc:
                logger.exception("Unexpected error [%s]: %s", url, exc)
                failed.append(url)

    logger.info(
        "Done — %d succeeded, %d failed.",
        len(succeeded), len(failed),
    )
    return {"succeeded": succeeded, "failed": failed}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download videos via yt-dlp (YouTube, Instagram, and 1000+ sites)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python download.py "https://youtu.be/VIDEO_ID"
  python download.py URL1 URL2 -o ~/Videos
  python download.py URL --audio
  python download.py URL -q "bestvideo[height<=720]+bestaudio/best[height<=720]"
  python download.py URL --cookies cookies.txt
  python download.py URL --header "Referer: https://example.com" --header "X-Custom: value"
""",
    )

    parser.add_argument("urls", nargs="+", help="One or more video URLs")
    parser.add_argument("-o", "--output", default="./downloads", help="Output directory (default: ./downloads)")
    parser.add_argument(
        "-q", "--quality",
        default="best",
        help='Format selector (default: best). Examples: "bestvideo+bestaudio/best", "bestvideo[height<=1080]+bestaudio/best"',
    )
    parser.add_argument("--audio", action="store_true", help="Extract audio only as MP3")
    parser.add_argument(
        "--filename",
        default="%(title)s.%(ext)s",
        help="yt-dlp output template (default: %%(title)s.%%(ext)s)",
    )
    parser.add_argument("--retries", type=int, default=3, help="Retry attempts per URL (default: 3)")
    parser.add_argument("--cookies", metavar="FILE", help="Path to a Netscape-format cookies file")
    parser.add_argument(
        "--header",
        metavar="KEY:VALUE",
        action="append",
        dest="headers",
        help='Add a custom HTTP header. Can be repeated: --header "Referer: https://example.com"',
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = download_videos(
        urls=args.urls,
        output_path=args.output,
        quality=args.quality,
        audio_only=args.audio,
        filename_template=args.filename,
        retries=args.retries,
        cookies_file=args.cookies,
        headers=args.headers,
    )
    if result["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
