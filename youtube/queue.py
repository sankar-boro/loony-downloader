import os
import sys
from typing import List

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from download import download_videos  # noqa: E402

from . import videos


def download_from_video_ids(video_ids: List[str], **kwargs) -> dict:
    urls = [videos.video_url(vid) for vid in video_ids]
    return download_videos(urls, **kwargs)
