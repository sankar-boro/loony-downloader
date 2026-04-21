import os
import re
import sys
import json
import argparse
import logging
import subprocess
from typing import List, Tuple, Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def parse_timestamp(ts: str) -> int:
    """Convert H:MM:SS or M:SS or raw seconds string to total seconds."""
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


def split_video(
    input_file: str,
    timestamps: List[Tuple[str, str]],
    output_dir: str = "./splits",
    prefix: str = "",
) -> None:
    """
    Split a video file at the given timestamps.

    timestamps: list of (time, label) tuples, e.g. [("0:00:00", "Intro"), ("0:10:14", "Chapter 2")]
    Each segment runs from its start time to the next entry's start time (last segment runs to end).
    """
    if not os.path.isfile(input_file):
        logger.error("Input file not found: %s", input_file)
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    duration = get_video_duration(input_file)
    ext = os.path.splitext(input_file)[1] or ".mp4"

    segments: List[Tuple[int, Optional[int], str]] = []
    for i, (ts, label) in enumerate(timestamps):
        start = parse_timestamp(ts)
        end = parse_timestamp(timestamps[i + 1][0]) if i + 1 < len(timestamps) else duration
        segments.append((start, end, label))

    for i, (start, end, label) in enumerate(segments):
        safe_label = sanitize_filename(label)
        out_name = f"{i+1:02d}_{prefix + '_' if prefix else ''}{safe_label}{ext}"
        out_path = os.path.join(output_dir, out_name)

        cmd = [
            "ffmpeg", "-y",
            "-i", input_file,
            "-ss", seconds_to_ts(start),
        ]
        if end is not None:
            cmd += ["-to", seconds_to_ts(end)]
        cmd += ["-c", "copy", out_path]

        logger.info("[%d/%d] %s → %s", i + 1, len(segments), label, out_path)
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.error("ffmpeg failed for segment '%s':\n%s", label, result.stderr)
        else:
            logger.info("Done: %s", out_name)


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
  python split.py video.mp4 -o ./chapters --prefix algebra
  python split.py video.mp4 --timestamps-file timestamps.json
""",
    )
    parser.add_argument("input", help="Path to the input video file")
    parser.add_argument("-o", "--output", default="./splits", help="Output directory (default: ./splits)")
    parser.add_argument("--prefix", default="", help="Optional filename prefix for each segment")
    parser.add_argument(
        "--timestamps-file",
        metavar="FILE",
        help="Path to a JSON file containing [[timestamp, label], ...] pairs. Falls back to built-in EXAMPLE_TIMESTAMPS if omitted.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.timestamps_file:
        with open(args.timestamps_file) as f:
            timestamps = [tuple(entry) for entry in json.load(f)]
    else:
        timestamps = EXAMPLE_TIMESTAMPS

    split_video(
        input_file=args.input,
        timestamps=timestamps,
        output_dir=args.output,
        prefix=args.prefix,
    )


if __name__ == "__main__":
    main()
