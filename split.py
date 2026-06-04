import os
import re
import sys
import json
import argparse
import logging
import subprocess
from typing import List, Tuple, Optional

from config import load_config, merge_cli

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def parse_timestamp(ts: str) -> int:
    ts = ts.strip()
    parts = ts.split(":")
    if len(parts) == 3:
        h, m, s = int(parts[0]), int(parts[1]), int(parts[2])
        return h * 3600 + m * 60 + s
    elif len(parts) == 2:
        m, s = int(parts[0]), int(parts[1])
        return m * 60 + s
    else:
        return int(parts[0])


def seconds_to_ts(seconds: int) -> str:
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^\w\s\-]', '', name).strip().replace(' ', '_')


def get_video_duration(input_file: str) -> Optional[int]:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            input_file,
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return None
    try:
        return int(float(result.stdout.strip()))
    except ValueError:
        return None


def extract_chapters_from_info_json(info_json_path: str) -> List[Tuple[str, str]]:
    if not os.path.isfile(info_json_path):
        logger.warning("Info JSON not found: %s", info_json_path)
        return []
    with open(info_json_path) as f:
        data = json.load(f)
    chapters = data.get("chapters") or []
    if not chapters:
        logger.warning("No chapters found in: %s", info_json_path)
        return []
    result = []
    for i, ch in enumerate(chapters):
        start = int(ch.get("start_time", 0))
        title = ch.get("title") or f"Chapter_{i + 1}"
        result.append((seconds_to_ts(start), title))
    return result


def _extract_thumbnail(input_file: str, output_jpg: str, timestamp_sec: int) -> bool:
    cmd = [
        "ffmpeg", "-y",
        "-ss", seconds_to_ts(timestamp_sec),
        "-i", input_file,
        "-vframes", "1",
        "-q:v", "2",
        output_jpg,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def _write_index(output_dir: str, segments: List[dict], input_file: str) -> None:
    index_data = {
        "source": os.path.basename(input_file),
        "total": len(segments),
        "segments": segments,
    }
    json_path = os.path.join(output_dir, "index.json")
    md_path = os.path.join(output_dir, "index.md")

    with open(json_path, "w") as f:
        json.dump(index_data, f, indent=2)

    with open(md_path, "w") as f:
        f.write(f"# {os.path.basename(input_file)}\n\n")
        f.write(f"Total segments: {len(segments)}\n\n")
        f.write("| # | Title | File | Status |\n")
        f.write("|---|---|---|---|\n")
        for seg in segments:
            status = "skipped" if seg["skipped"] else ("ok" if seg["success"] else "FAILED")
            fname = os.path.basename(seg["path"])
            f.write(f"| {seg['index']} | {seg['label']} | `{fname}` | {status} |\n")

    logger.info("Index written: %s", output_dir)


def split_video(
    input_file: str,
    timestamps: List[Tuple[str, str]],
    output_dir: str = "./splits",
    prefix: str = "",
    skip_existing: bool = False,
    reencode: bool = False,
    per_segment_thumbnail: bool = False,
    subfolders: bool = False,
    embed_metadata: bool = False,
    generate_index: bool = False,
) -> List[dict]:
    if not os.path.isfile(input_file):
        logger.error("Input file not found: %s", input_file)
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    duration = get_video_duration(input_file)
    ext = os.path.splitext(input_file)[1] or ".mp4"
    total = len(timestamps)
    results: List[dict] = []

    for i, (ts, label) in enumerate(timestamps):
        start = parse_timestamp(ts)
        end = parse_timestamp(timestamps[i + 1][0]) if i + 1 < total else duration

        safe_label = sanitize_filename(label)
        out_name = f"{i + 1:02d}_{prefix + '_' if prefix else ''}{safe_label}{ext}"

        if subfolders:
            segment_dir = os.path.join(output_dir, safe_label)
            os.makedirs(segment_dir, exist_ok=True)
            out_path = os.path.join(segment_dir, out_name)
        else:
            out_path = os.path.join(output_dir, out_name)

        if skip_existing and os.path.isfile(out_path):
            logger.info("[%d/%d] Skipping existing: %s", i + 1, total, out_name)
            results.append({"index": i + 1, "label": label, "path": out_path, "skipped": True, "success": True})
            continue

        if reencode:
            codec_args = ["-c:v", "libx264", "-c:a", "aac", "-crf", "23", "-preset", "fast"]
        else:
            codec_args = ["-c", "copy"]

        metadata_args = []
        if embed_metadata:
            metadata_args = [
                "-metadata", f"title={label}",
                "-metadata", f"track={i + 1}",
                "-metadata", f"comment=Segment {i + 1} of {total}",
            ]

        cmd = [
            "ffmpeg", "-y",
            "-i", input_file,
            "-ss", seconds_to_ts(start),
        ]
        if end is not None:
            cmd += ["-to", seconds_to_ts(end)]
        cmd += codec_args + metadata_args + [out_path]

        logger.info("[%d/%d] %s → %s", i + 1, total, label, out_path)
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error("ffmpeg failed for segment '%s':\n%s", label, result.stderr)
            results.append({"index": i + 1, "label": label, "path": out_path, "skipped": False, "success": False})
        else:
            logger.info("Done: %s", out_name)
            results.append({"index": i + 1, "label": label, "path": out_path, "skipped": False, "success": True})

            if per_segment_thumbnail:
                midpoint = start + ((end - start) // 2 if end is not None else 0)
                thumb_path = os.path.splitext(out_path)[0] + ".jpg"
                if _extract_thumbnail(input_file, thumb_path, midpoint):
                    logger.info("Thumbnail: %s", os.path.basename(thumb_path))
                else:
                    logger.warning("Thumbnail failed for: %s", out_name)

    if generate_index:
        _write_index(output_dir, results, input_file)

    return results


EXAMPLE_TIMESTAMPS = [
    ("0:00:00", "00-Name"),
    ("0:10:00", "01-Name"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Split a video into segments using chapter timestamps.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python split.py video.mp4
  python split.py video.mp4 -o ./chapters
  python split.py video.mp4 -o ./chapters --prefix pytorch
  python split.py video.mp4 --timestamps-file timestamps.json
  python split.py video.mp4 --info-json video.info.json
  python split.py video.mp4 --skip-existing --index --embed-metadata
  python split.py video.mp4 --reencode --subfolders --thumbnails
""",
    )
    parser.add_argument("input", help="Path to the input video file")
    parser.add_argument("-o", "--output", default=None, help="Output directory (default: ./splits)")
    parser.add_argument("--prefix", default="", help="Optional filename prefix for each segment")
    parser.add_argument(
        "--timestamps-file",
        metavar="FILE",
        help="JSON file containing [[timestamp, label], ...] pairs",
    )
    parser.add_argument(
        "--info-json",
        metavar="FILE",
        dest="info_json",
        help="Auto-extract chapters from a yt-dlp .info.json file",
    )
    parser.add_argument("--skip-existing", action="store_true", dest="skip_existing",
                        help="Skip segments whose output file already exists")
    parser.add_argument("--reencode", action="store_true",
                        help="Re-encode with libx264/aac instead of stream copy")
    parser.add_argument("--thumbnails", action="store_true",
                        help="Extract a thumbnail JPEG for each segment")
    parser.add_argument("--subfolders", action="store_true",
                        help="Create a subdirectory per segment")
    parser.add_argument("--embed-metadata", action="store_true", dest="embed_metadata",
                        help="Embed title/track metadata into each split")
    parser.add_argument("--index", action="store_true",
                        help="Generate index.json and index.md listing all segments")
    parser.add_argument("--config", metavar="FILE",
                        help="Override config file path (default: ~/.loonyrc)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    cfg = load_config(args.config)
    merged = merge_cli(cfg, args, section="split")

    output_dir = merged.get("output_dir", "./splits")

    # Timestamp priority: --info-json > --timestamps-file > EXAMPLE_TIMESTAMPS
    if args.info_json:
        timestamps = extract_chapters_from_info_json(args.info_json)
        if not timestamps:
            logger.error("No chapters found in info JSON, aborting.")
            sys.exit(1)
    elif args.timestamps_file:
        with open(args.timestamps_file) as f:
            timestamps = [tuple(entry) for entry in json.load(f)]
    else:
        timestamps = EXAMPLE_TIMESTAMPS

    split_video(
        input_file=args.input,
        timestamps=timestamps,
        output_dir=output_dir,
        prefix=args.prefix,
        skip_existing=bool(merged.get("skip_existing", False)),
        reencode=bool(merged.get("reencode", False)),
        per_segment_thumbnail=bool(merged.get("thumbnails", False)),
        subfolders=bool(merged.get("subfolders", False)),
        embed_metadata=bool(merged.get("embed_metadata", False)),
        generate_index=bool(merged.get("index", False)),
    )


if __name__ == "__main__":
    main()
