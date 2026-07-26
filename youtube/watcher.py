import json
import os
from typing import List

from . import channels, playlists

_STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")


def _state_path(channel_id: str) -> str:
    os.makedirs(_STATE_DIR, exist_ok=True)
    return os.path.join(_STATE_DIR, f"{channel_id}.json")


def _load_last_seen(channel_id: str):
    path = _state_path(channel_id)
    if not os.path.isfile(path):
        return None
    with open(path) as f:
        return json.load(f).get("last_video_id")


def _save_last_seen(channel_id: str, video_id: str) -> None:
    with open(_state_path(channel_id), "w") as f:
        json.dump({"last_video_id": video_id}, f)


def check_new_uploads(channel_id: str, max_check: int = 10) -> List[dict]:
    channel = channels.get_channel_by_id(channel_id)
    if not channel:
        raise ValueError(f"Channel not found: {channel_id}")

    uploads_playlist = channels.get_uploads_playlist_id(channel)
    if not uploads_playlist:
        raise ValueError(f"No uploads playlist for channel: {channel_id}")

    recent = playlists.list_all_items(uploads_playlist, limit=max_check)
    if not recent:
        return []

    last_seen = _load_last_seen(channel_id)
    new_items = []
    for item in recent:
        video_id = item["contentDetails"]["videoId"]
        if video_id == last_seen:
            break
        new_items.append(item)

    _save_last_seen(channel_id, recent[0]["contentDetails"]["videoId"])
    return new_items
