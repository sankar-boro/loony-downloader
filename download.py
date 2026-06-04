import datetime
import os
import re
import shutil
import subprocess
import sys
import time
import argparse
import logging
from typing import List, Optional

import yt_dlp

from config import load_config, merge_cli


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

_last_percent: dict = {}


def _is_valid_url(url: str) -> bool:
    return bool(re.match(r"^https?://", url.strip()))


def parse_rate_limit(s: str) -> int:
    s = s.strip().upper()
    multipliers = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}
    if s[-1] in multipliers:
        return int(float(s[:-1]) * multipliers[s[-1]])
    return int(s)


def _read_batch_file(path: str) -> List[str]:
    if not os.path.isfile(path):
        logger.error("Batch file not found: %s", path)
        return []
    with open(path) as f:
        return [
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        ]


def _sleep_until(time_str: str) -> None:
    h, m = map(int, time_str.split(":"))
    now = datetime.datetime.now()
    target = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if target <= now:
        target += datetime.timedelta(days=1)
    wait_sec = (target - now).total_seconds()
    logger.info("Scheduled: sleeping %.0f seconds until %s", wait_sec, target.strftime("%H:%M"))
    time.sleep(wait_sec)


def _notify(title: str, message: str) -> None:
    if shutil.which("notify-send") is None:
        return
    try:
        subprocess.run(
            ["notify-send", title, message],
            timeout=5, check=False, capture_output=True,
        )
    except Exception:
        pass


def progress_hook(d: dict) -> None:
    filename = d.get("filename", "")
    status = d["status"]

    if status == "downloading":
        percent = d.get("_percent_str", "").strip()
        speed = d.get("_speed_str", "N/A").strip()
        eta = d.get("_eta_str", "N/A").strip()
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
    rate_limit: int = 0,
    resume: bool = False,
    subtitles: bool = False,
    subtitle_langs: Optional[List[str]] = None,
    embed_thumbnail: bool = False,
    write_info_json: bool = False,
    dry_run: bool = False,
    verbose: bool = False,
    quiet: bool = True,
    no_playlist: bool = False,
) -> dict:
    opts: dict = {
        "outtmpl": os.path.join(output_path, filename_template),
        "retries": retries,
        "fragment_retries": retries,
        "quiet": False if verbose else quiet,
        "verbose": verbose,
        "no_warnings": False,
        "progress_hooks": [progress_hook],
        "noplaylist": no_playlist,
        "merge_output_format": "mp4",
        "continuedl": resume,
    }

    if rate_limit:
        opts["ratelimit"] = rate_limit

    if dry_run:
        opts["simulate"] = True

    if write_info_json:
        opts["writeinfojson"] = True

    postprocessors: list = []

    if audio_only:
        opts["format"] = "bestaudio/best"
        postprocessors.append({
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        })
    else:
        opts["format"] = quality if quality != "best" else "bestvideo+bestaudio/best"

    if subtitles:
        opts["writesubtitles"] = True
        opts["writeautomaticsub"] = True
        opts["subtitleslangs"] = subtitle_langs or ["en"]

    if embed_thumbnail:
        opts["writethumbnail"] = True
        postprocessors.append({"key": "EmbedThumbnail"})

    if postprocessors:
        opts["postprocessors"] = postprocessors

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
    rate_limit: int = 0,
    resume: bool = False,
    subtitles: bool = False,
    subtitle_langs: Optional[List[str]] = None,
    embed_thumbnail: bool = False,
    write_info_json: bool = False,
    dry_run: bool = False,
    verbose: bool = False,
    quiet: bool = True,
    notify: bool = False,
    schedule_time: Optional[str] = None,
    batch_file: Optional[str] = None,
    no_playlist: bool = False,
) -> dict:
    if batch_file:
        urls = list(urls) + _read_batch_file(batch_file)

    if schedule_time:
        _sleep_until(schedule_time)

    if dry_run:
        logger.info("[DRY RUN] Would download %d URL(s) to: %s", len(urls), output_path)
        for u in urls:
            logger.info("[DRY RUN]  %s", u)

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
        rate_limit=rate_limit,
        resume=resume,
        subtitles=subtitles,
        subtitle_langs=subtitle_langs,
        embed_thumbnail=embed_thumbnail,
        write_info_json=write_info_json,
        dry_run=dry_run,
        verbose=verbose,
        quiet=quiet,
        no_playlist=no_playlist,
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

    logger.info("Done — %d succeeded, %d failed.", len(succeeded), len(failed))

    if notify:
        _notify(
            "loony-downloader",
            f"Done — {len(succeeded)} succeeded, {len(failed)} failed",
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
  python download.py URL --rate-limit 2M --resume
  python download.py URL --subtitles --embed-thumbnail
  python download.py --batch-file urls.txt --notify
  python download.py URL --schedule 02:00
  python download.py URL --dry-run
""",
    )

    parser.add_argument("urls", nargs="*", help="One or more video URLs")
    parser.add_argument("-o", "--output", default=None, help="Output directory (default: ./downloads)")
    parser.add_argument(
        "-q", "--quality",
        default=None,
        help='Format selector (default: best)',
    )
    parser.add_argument("--audio", action="store_true", default=None, help="Extract audio only as MP3")
    parser.add_argument(
        "--filename",
        default=None,
        help="yt-dlp output template (default: %%(title)s.%%(ext)s)",
    )
    parser.add_argument("--retries", type=int, default=None, help="Retry attempts per URL (default: 3)")
    parser.add_argument("--cookies", metavar="FILE", help="Path to a Netscape-format cookies file")
    parser.add_argument(
        "--header",
        metavar="KEY:VALUE",
        action="append",
        dest="headers",
        help='Add a custom HTTP header (repeatable)',
    )
    parser.add_argument("--rate-limit", metavar="RATE", dest="rate_limit",
                        help='Max download speed, e.g. "2M", "500K", "1G"')
    parser.add_argument("--resume", action="store_true", default=None,
                        help="Resume interrupted downloads")
    parser.add_argument("--subtitles", action="store_true", default=None,
                        help="Download subtitles/captions")
    parser.add_argument("--subtitle-langs", default=None, dest="subtitle_langs",
                        help="Comma-separated subtitle languages (default: en)")
    parser.add_argument("--embed-thumbnail", action="store_true", default=None, dest="embed_thumbnail",
                        help="Embed thumbnail into output file")
    parser.add_argument("--write-info-json", action="store_true", default=None, dest="write_info_json",
                        help="Write .info.json metadata file alongside the video")
    parser.add_argument("--dry-run", action="store_true", dest="dry_run",
                        help="Print what would happen; do not download")
    parser.add_argument("--verbose", action="store_true", default=None,
                        help="Enable verbose yt-dlp output")
    parser.add_argument("--quiet", action="store_true", default=None,
                        help="Suppress all non-error output")
    parser.add_argument("--notify", action="store_true", default=None,
                        help="Send desktop notification when done")
    parser.add_argument("--schedule", metavar="HH:MM", dest="schedule_time",
                        help="Delay start until given local time (24-hour)")
    parser.add_argument("--batch-file", metavar="FILE", dest="batch_file",
                        help="Text file with one URL per line (# lines are comments)")
    parser.add_argument("--no-playlist", action="store_true", default=None, dest="no_playlist",
                        help="Download only the single video, not the whole playlist/channel")
    parser.add_argument("--config", metavar="FILE",
                        help="Override config file path (default: ~/.loonyrc)")

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    cfg = load_config(args.config)
    merged = merge_cli(cfg, args, section="download")

    urls = list(args.urls) if args.urls else []
    output_path = merged.get("output_dir", "./downloads")
    quality = merged.get("quality", "best")
    audio_only = merged.get("audio_only", False)
    filename_template = args.filename or "%(title)s.%(ext)s"
    retries = merged.get("retries", 3)
    rate_limit_raw = args.rate_limit
    rate_limit = parse_rate_limit(rate_limit_raw) if rate_limit_raw else merged.get("rate_limit", 0)
    subtitle_langs_raw = merged.get("subtitle_langs", ["en"])
    if isinstance(subtitle_langs_raw, str):
        subtitle_langs = [s.strip() for s in subtitle_langs_raw.split(",")]
    else:
        subtitle_langs = subtitle_langs_raw

    result = download_videos(
        urls=urls,
        output_path=output_path,
        quality=quality,
        audio_only=audio_only,
        filename_template=filename_template,
        retries=retries,
        cookies_file=args.cookies,
        headers=args.headers,
        rate_limit=rate_limit,
        resume=bool(merged.get("resume", False)) or bool(args.resume),
        subtitles=bool(merged.get("subtitles", False)),
        subtitle_langs=subtitle_langs,
        embed_thumbnail=bool(merged.get("embed_thumbnail", False)),
        write_info_json=bool(getattr(args, "write_info_json", False)),
        dry_run=bool(getattr(args, "dry_run", False)),
        verbose=bool(getattr(args, "verbose", False)),
        quiet=bool(getattr(args, "quiet", True)),
        notify=bool(merged.get("notify", False)),
        schedule_time=getattr(args, "schedule_time", None),
        batch_file=getattr(args, "batch_file", None),
        no_playlist=bool(merged.get("no_playlist", False)),
    )
    if result["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
