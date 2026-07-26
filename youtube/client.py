import json
import os
import urllib.error
import urllib.parse
import urllib.request

_API_BASE = "https://www.googleapis.com/youtube/v3"
_ENV_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"
)


class YouTubeAPIError(Exception):
    pass


def _load_api_key() -> str:
    key = os.environ.get("YOUTUBE_API_KEY")
    if key:
        return key

    if os.path.isfile(_ENV_FILE):
        with open(_ENV_FILE) as f:
            for line in f:
                line = line.strip()
                if line.startswith("YOUTUBE_API_KEY="):
                    return line.split("=", 1)[1].strip()

    raise YouTubeAPIError(
        "YOUTUBE_API_KEY not set. Export it or add it to .env at the project root."
    )


def get(endpoint: str, params: dict) -> dict:
    query = dict(params)
    query["key"] = _load_api_key()
    url = f"{_API_BASE}/{endpoint}?{urllib.parse.urlencode(query)}"

    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise YouTubeAPIError(f"HTTP {exc.code} on {endpoint}: {body}") from exc
    except urllib.error.URLError as exc:
        raise YouTubeAPIError(f"Network error calling {endpoint}: {exc.reason}") from exc
