from typing import List, Optional

from . import client


def get_playlist_items(
    playlist_id: str,
    max_results: int = 50,
    page_token: Optional[str] = None,
) -> dict:
    params = {
        "part": "snippet,contentDetails",
        "playlistId": playlist_id,
        "maxResults": max_results,
    }
    if page_token:
        params["pageToken"] = page_token
    return client.get("playlistItems", params)


def list_all_items(playlist_id: str, limit: Optional[int] = None) -> List[dict]:
    items: List[dict] = []
    page_token = None

    while True:
        data = get_playlist_items(playlist_id, page_token=page_token)
        items.extend(data.get("items", []))
        if limit and len(items) >= limit:
            return items[:limit]
        page_token = data.get("nextPageToken")
        if not page_token:
            return items
