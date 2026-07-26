from typing import List, Optional

from . import client

_PARTS = "snippet,statistics,contentDetails,brandingSettings"


def search_channels(query: str, max_results: int = 5) -> List[dict]:
    data = client.get("search", {
        "part": "snippet",
        "q": query,
        "type": "channel",
        "maxResults": max_results,
    })
    return data.get("items", [])


def get_channel_by_id(channel_id: str) -> Optional[dict]:
    data = client.get("channels", {"part": _PARTS, "id": channel_id})
    items = data.get("items", [])
    return items[0] if items else None


def get_channel_by_handle(handle: str) -> Optional[dict]:
    data = client.get("channels", {"part": _PARTS, "forHandle": handle.lstrip("@")})
    items = data.get("items", [])
    return items[0] if items else None


def get_avatar_url(channel: dict, size: str = "high") -> Optional[str]:
    thumbs = channel.get("snippet", {}).get("thumbnails", {})
    thumb = thumbs.get(size) or thumbs.get("default")
    return thumb.get("url") if thumb else None


def get_uploads_playlist_id(channel: dict) -> Optional[str]:
    return channel.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
