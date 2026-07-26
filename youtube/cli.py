import argparse
import json
import sys

from . import channels, videos, watcher
from .queue import download_from_video_ids


def cmd_channel_search(args: argparse.Namespace) -> None:
    results = channels.search_channels(args.query, max_results=args.limit)
    print(json.dumps(results, indent=2))


def cmd_channel_get(args: argparse.Namespace) -> None:
    if args.handle:
        channel = channels.get_channel_by_handle(args.handle)
    elif args.id:
        channel = channels.get_channel_by_id(args.id)
    else:
        print("Provide --id or --handle.", file=sys.stderr)
        sys.exit(1)

    if not channel:
        print("Channel not found.", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(channel, indent=2))


def cmd_video_search(args: argparse.Namespace) -> None:
    results = videos.search_videos(
        args.query, channel_id=args.channel_id, max_results=args.limit, order=args.order
    )
    for item in results:
        vid = item["id"]["videoId"]
        title = item["snippet"]["title"]
        print(f"{vid}  {title}  {videos.video_url(vid)}")


def cmd_watch(args: argparse.Namespace) -> None:
    new_items = watcher.check_new_uploads(args.channel_id, max_check=args.limit)
    if not new_items:
        print("No new uploads.")
        return

    video_ids = [item["contentDetails"]["videoId"] for item in new_items]
    for item, vid in zip(new_items, video_ids):
        print(f"NEW: {vid}  {item['snippet']['title']}")

    if args.download:
        result = download_from_video_ids(video_ids, output_path=args.output)
        print(f"Downloaded {len(result['succeeded'])}, failed {len(result['failed'])}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="youtube",
        description="YouTube Data API toolkit (free tier, 10,000 units/day)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_cs = sub.add_parser("channel-search", help="Search channels by name")
    p_cs.add_argument("query")
    p_cs.add_argument("--limit", type=int, default=5)
    p_cs.set_defaults(func=cmd_channel_search)

    p_cg = sub.add_parser("channel-get", help="Get full channel details by ID or handle")
    p_cg.add_argument("--id", dest="id")
    p_cg.add_argument("--handle", dest="handle")
    p_cg.set_defaults(func=cmd_channel_get)

    p_vs = sub.add_parser("video-search", help="Search videos")
    p_vs.add_argument("query")
    p_vs.add_argument("--channel-id", dest="channel_id")
    p_vs.add_argument("--limit", type=int, default=10)
    p_vs.add_argument(
        "--order", default="date",
        choices=["date", "rating", "relevance", "title", "viewCount"],
    )
    p_vs.set_defaults(func=cmd_video_search)

    p_w = sub.add_parser("watch", help="Check a channel for uploads since the last run")
    p_w.add_argument("channel_id")
    p_w.add_argument("--limit", type=int, default=10)
    p_w.add_argument("--download", action="store_true", help="Download new uploads via yt-dlp")
    p_w.add_argument("--output", default="./downloads")
    p_w.set_defaults(func=cmd_watch)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
