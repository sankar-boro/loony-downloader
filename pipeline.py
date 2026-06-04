import glob
import json
import os
import re
import sys
import argparse
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from config import load_config, merge_cli
from download import download_videos, _notify, parse_rate_limit, _read_batch_file
from split import extract_chapters_from_info_json, split_video, sanitize_filename

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class PipelineConfig:
    urls: List[str] = field(default_factory=list)
    batch_file: Optional[str] = None
    # download
    download_dir: str = "./downloads"
    quality: str = "bestvideo+bestaudio/best"
    audio_only: bool = False
    filename_template: str = "%(title)s.%(ext)s"
    retries: int = 3
    cookies_file: Optional[str] = None
    headers: Optional[List[str]] = None
    rate_limit: int = 0
    resume: bool = False
    subtitles: bool = False
    subtitle_langs: List[str] = field(default_factory=lambda: ["en"])
    embed_thumbnail: bool = False
    no_playlist: bool = False
    # split
    splits_dir: str = "./splits"
    prefix: str = ""
    skip_existing: bool = False
    reencode: bool = False
    per_segment_thumbnail: bool = False
    subfolders: bool = False
    embed_metadata: bool = False
    generate_index: bool = False
    # pipeline
    dry_run: bool = False
    notify: bool = False
    verbose: bool = False


def _find_info_json_for_url(url: str, output_dir: str) -> Optional[str]:
    for path in glob.glob(os.path.join(output_dir, "*.info.json")):
        try:
            with open(path) as f:
                data = json.load(f)
            if url in (data.get("webpage_url", ""), data.get("original_url", "")):
                return path
        except Exception:
            continue
    return None


def _find_video_for_info_json(info_json_path: str) -> Optional[str]:
    try:
        with open(info_json_path) as f:
            data = json.load(f)
        title = data.get("title", "")
        ext = data.get("ext", "mp4")
        output_dir = os.path.dirname(info_json_path)

        # Try exact match first
        candidate = os.path.join(output_dir, f"{title}.{ext}")
        if os.path.isfile(candidate):
            return candidate

        # Fall back: find newest video file in the same dir
        video_exts = {".mp4", ".mkv", ".webm", ".avi", ".mov"}
        candidates = [
            p for p in glob.glob(os.path.join(output_dir, "*"))
            if os.path.splitext(p)[1].lower() in video_exts and not p.endswith(".info.json")
        ]
        if candidates:
            return max(candidates, key=os.path.getmtime)
    except Exception:
        pass
    return None


def run_pipeline(cfg: PipelineConfig) -> dict:
    urls = list(cfg.urls)
    if cfg.batch_file:
        urls += _read_batch_file(cfg.batch_file)

    if not urls:
        logger.error("No URLs provided. Use positional args or --batch-file.")
        return {"succeeded_urls": [], "failed_urls": [], "segments": {}, "failed_segments": {}}

    if cfg.dry_run:
        logger.info("[DRY RUN] Pipeline would process %d URL(s):", len(urls))
        for u in urls:
            logger.info("[DRY RUN]  Download → split → index: %s", u)
        return {"succeeded_urls": urls, "failed_urls": [], "segments": {}, "failed_segments": {}}

    # Download all URLs, always write info JSON so we can extract chapters
    logger.info("=== STEP 1: Download ===")
    dl_result = download_videos(
        urls=urls,
        output_path=cfg.download_dir,
        quality=cfg.quality,
        audio_only=cfg.audio_only,
        filename_template=cfg.filename_template,
        retries=cfg.retries,
        cookies_file=cfg.cookies_file,
        headers=cfg.headers,
        rate_limit=cfg.rate_limit,
        resume=cfg.resume,
        subtitles=cfg.subtitles,
        subtitle_langs=cfg.subtitle_langs,
        embed_thumbnail=cfg.embed_thumbnail,
        write_info_json=True,
        dry_run=False,
        verbose=cfg.verbose,
        notify=False,
        no_playlist=cfg.no_playlist,
    )

    all_segments: Dict[str, List[dict]] = {}
    all_failed_segments: Dict[str, List[dict]] = {}

    logger.info("=== STEP 2: Split ===")
    for url in dl_result["succeeded"]:
        info_json = _find_info_json_for_url(url, cfg.download_dir)
        if not info_json:
            logger.warning("No .info.json found for: %s — skipping split", url)
            continue

        video_file = _find_video_for_info_json(info_json)
        if not video_file:
            logger.warning("No video file found for: %s — skipping split", url)
            continue

        timestamps = extract_chapters_from_info_json(info_json)
        if not timestamps:
            logger.warning("No chapters in info JSON for: %s — skipping split", url)
            continue

        url_slug = re.sub(r'[^\w]', '_', url)[-40:]
        url_splits_dir = os.path.join(cfg.splits_dir, url_slug)

        logger.info("Splitting %d chapters: %s", len(timestamps), os.path.basename(video_file))
        seg_results = split_video(
            input_file=video_file,
            timestamps=timestamps,
            output_dir=url_splits_dir,
            prefix=cfg.prefix,
            skip_existing=cfg.skip_existing,
            reencode=cfg.reencode,
            per_segment_thumbnail=cfg.per_segment_thumbnail,
            subfolders=cfg.subfolders,
            embed_metadata=cfg.embed_metadata,
            generate_index=cfg.generate_index,
        )

        failed_segs = [s for s in seg_results if not s["success"] and not s["skipped"]]
        if failed_segs:
            logger.warning("Retrying %d failed segment(s)...", len(failed_segs))
            retry_timestamps = [timestamps[s["index"] - 1] for s in failed_segs]
            retry_results = split_video(
                input_file=video_file,
                timestamps=retry_timestamps,
                output_dir=url_splits_dir,
                prefix=cfg.prefix,
                skip_existing=False,
                reencode=cfg.reencode,
                per_segment_thumbnail=cfg.per_segment_thumbnail,
                subfolders=cfg.subfolders,
                embed_metadata=cfg.embed_metadata,
                generate_index=False,
            )
            # Merge retry results back
            retry_by_label = {r["label"]: r for r in retry_results}
            seg_results = [
                retry_by_label.get(s["label"], s) if (not s["success"] and not s["skipped"]) else s
                for s in seg_results
            ]

        all_segments[url] = seg_results
        still_failed = [s for s in seg_results if not s["success"] and not s["skipped"]]
        if still_failed:
            all_failed_segments[url] = still_failed

    total_segs = sum(len(v) for v in all_segments.values())
    total_failed_segs = sum(len(v) for v in all_failed_segments.values())
    logger.info(
        "=== DONE: %d URL(s) downloaded, %d segments created, %d failed ===",
        len(dl_result["succeeded"]), total_segs, total_failed_segs,
    )

    if cfg.notify:
        _notify(
            "loony-downloader pipeline",
            f"{len(dl_result['succeeded'])} URL(s) done, {total_segs} segments created",
        )

    return {
        "succeeded_urls": dl_result["succeeded"],
        "failed_urls": dl_result["failed"],
        "segments": all_segments,
        "failed_segments": all_failed_segments,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Full pipeline: download URL(s), extract chapters, split into segments",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python pipeline.py "https://www.youtube.com/watch?v=VIDEO_ID"
  python pipeline.py URL --subfolders --index --notify
  python pipeline.py URL --dry-run
  python pipeline.py --batch-file urls.txt --notify
  python pipeline.py URL --rate-limit 2M --resume --subtitles
  python pipeline.py URL --reencode --embed-metadata --thumbnails
""",
    )

    parser.add_argument("urls", nargs="*", help="One or more video URLs")
    parser.add_argument("--batch-file", metavar="FILE", dest="batch_file",
                        help="Text file with one URL per line")
    # Download options
    parser.add_argument("-o", "--output", default=None,
                        help="Download output directory")
    parser.add_argument("--splits-dir", default=None, dest="splits_dir",
                        help="Directory for split segments")
    parser.add_argument("-q", "--quality", default=None)
    parser.add_argument("--audio", action="store_true", default=None)
    parser.add_argument("--filename", default=None)
    parser.add_argument("--retries", type=int, default=None)
    parser.add_argument("--cookies", metavar="FILE")
    parser.add_argument("--header", metavar="KEY:VALUE", action="append", dest="headers")
    parser.add_argument("--rate-limit", metavar="RATE", dest="rate_limit")
    parser.add_argument("--resume", action="store_true", default=None)
    parser.add_argument("--subtitles", action="store_true", default=None)
    parser.add_argument("--subtitle-langs", default=None, dest="subtitle_langs")
    parser.add_argument("--embed-thumbnail", action="store_true", default=None, dest="embed_thumbnail")
    parser.add_argument("--no-playlist", action="store_true", default=None, dest="no_playlist")
    # Split options
    parser.add_argument("--prefix", default=None)
    parser.add_argument("--skip-existing", action="store_true", default=None, dest="skip_existing")
    parser.add_argument("--reencode", action="store_true", default=None)
    parser.add_argument("--thumbnails", action="store_true", default=None)
    parser.add_argument("--subfolders", action="store_true", default=None)
    parser.add_argument("--embed-metadata", action="store_true", default=None, dest="embed_metadata")
    parser.add_argument("--index", action="store_true", default=None)
    # Pipeline options
    parser.add_argument("--dry-run", action="store_true", dest="dry_run")
    parser.add_argument("--notify", action="store_true", default=None)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--config", metavar="FILE")

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    cfg_raw = load_config(args.config)
    merged = merge_cli(cfg_raw, args, section="pipeline")

    rate_limit_raw = args.rate_limit
    rate_limit = parse_rate_limit(rate_limit_raw) if rate_limit_raw else merged.get("rate_limit", 0)

    subtitle_langs_raw = merged.get("subtitle_langs", ["en"])
    if isinstance(subtitle_langs_raw, str):
        subtitle_langs = [s.strip() for s in subtitle_langs_raw.split(",")]
    else:
        subtitle_langs = subtitle_langs_raw

    cfg = PipelineConfig(
        urls=list(args.urls) if args.urls else [],
        batch_file=args.batch_file,
        download_dir=merged.get("download_dir", "./downloads"),
        quality=merged.get("quality", "bestvideo+bestaudio/best"),
        audio_only=bool(merged.get("audio_only", False)),
        filename_template=args.filename or "%(title)s.%(ext)s",
        retries=merged.get("retries", 3),
        cookies_file=args.cookies,
        headers=args.headers,
        rate_limit=rate_limit,
        resume=bool(merged.get("resume", False)),
        subtitles=bool(merged.get("subtitles", False)),
        subtitle_langs=subtitle_langs,
        embed_thumbnail=bool(merged.get("embed_thumbnail", False)),
        no_playlist=bool(merged.get("no_playlist", False)),
        splits_dir=merged.get("splits_dir", "./splits"),
        prefix=args.prefix or "",
        skip_existing=bool(merged.get("skip_existing", False)),
        reencode=bool(merged.get("reencode", False)),
        per_segment_thumbnail=bool(merged.get("thumbnails", False)),
        subfolders=bool(merged.get("subfolders", False)),
        embed_metadata=bool(merged.get("embed_metadata", False)),
        generate_index=bool(merged.get("index", False)),
        dry_run=bool(args.dry_run),
        notify=bool(merged.get("notify", False)),
        verbose=bool(args.verbose),
    )

    result = run_pipeline(cfg)
    if result["failed_urls"] or result["failed_segments"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
