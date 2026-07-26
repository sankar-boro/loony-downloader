from typing import List, Optional

from . import client


def search_videos(
    query: str,
    channel_id: Optional[str] = None,
    max_results: int = 10,
    order: str = "date",
) -> List[dict]:
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": max_results,
        "order": order,
    }
    if channel_id:
        params["channelId"] = channel_id

    data = client.get("search", params)
    return data.get("items", [])


def get_video_details(video_ids: List[str]) -> List[dict]:
    if not video_ids:
        return []
    data = client.get("videos", {
        "part": "snippet,statistics,contentDetails",
        "id": ",".join(video_ids),
    })
    return data.get("items", [])


def video_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"
