import os
import tomllib
import argparse
from typing import Optional

DEFAULTS: dict = {
    "download": {
        "output_dir": "~/downloads",
        "quality": "bestvideo+bestaudio/best",
        "retries": 3,
        "rate_limit": 0,
        "audio_only": False,
        "subtitles": False,
        "subtitle_langs": ["en"],
        "embed_thumbnail": False,
        "notify": False,
        "no_playlist": False,
    },
    "split": {
        "output_dir": "~/splits",
        "subfolders": False,
        "reencode": False,
        "index": False,
        "skip_existing": False,
        "embed_metadata": False,
        "thumbnails": False,
    },
    "pipeline": {
        "download_dir": "~/Videos",
        "splits_dir": "~/splits",
        "notify": False,
        "subfolders": False,
        "index": False,
        "skip_existing": False,
        "embed_metadata": False,
        "thumbnails": False,
        "reencode": False,
        "quality": "bestvideo+bestaudio/best",
        "retries": 3,
        "rate_limit": 0,
        "audio_only": False,
        "subtitles": False,
        "subtitle_langs": ["en"],
        "embed_thumbnail": False,
        "resume": False,
        "no_playlist": False,
    },
}

_CLI_TO_CONFIG: dict = {
    "download": {
        "output": "output_dir",
        "quality": "quality",
        "retries": "retries",
        "rate_limit": "rate_limit",
        "audio": "audio_only",
        "subtitles": "subtitles",
        "subtitle_langs": "subtitle_langs",
        "embed_thumbnail": "embed_thumbnail",
        "notify": "notify",
        "no_playlist": "no_playlist",
    },
    "split": {
        "output": "output_dir",
        "subfolders": "subfolders",
        "reencode": "reencode",
        "index": "index",
        "skip_existing": "skip_existing",
        "embed_metadata": "embed_metadata",
        "thumbnails": "thumbnails",
    },
    "pipeline": {
        "output": "download_dir",
        "splits_dir": "splits_dir",
        "notify": "notify",
        "subfolders": "subfolders",
        "index": "index",
        "skip_existing": "skip_existing",
        "embed_metadata": "embed_metadata",
        "thumbnails": "thumbnails",
        "reencode": "reencode",
        "quality": "quality",
        "retries": "retries",
        "rate_limit": "rate_limit",
        "audio": "audio_only",
        "subtitles": "subtitles",
        "subtitle_langs": "subtitle_langs",
        "embed_thumbnail": "embed_thumbnail",
        "resume": "resume",
        "no_playlist": "no_playlist",
    },
}


def _expand_paths(section: dict) -> dict:
    result = {}
    for k, v in section.items():
        if isinstance(v, str) and v.startswith("~"):
            result[k] = os.path.expanduser(v)
        else:
            result[k] = v
    return result


def load_config(path: Optional[str] = None) -> dict:
    config_path = path or os.path.expanduser("~/.loonyrc")
    import copy
    result = copy.deepcopy(DEFAULTS)

    if not os.path.isfile(config_path):
        return result

    with open(config_path, "rb") as f:
        try:
            file_cfg = tomllib.load(f)
        except tomllib.TOMLDecodeError:
            raise

    for section in ("download", "split", "pipeline"):
        if section in file_cfg:
            result[section].update(file_cfg[section])

    for section in result:
        result[section] = _expand_paths(result[section])

    return result


def merge_cli(config: dict, cli_ns: argparse.Namespace, section: str) -> dict:
    import copy
    merged = copy.deepcopy(config.get(section, {}))
    mapping = _CLI_TO_CONFIG.get(section, {})

    for cli_key, cfg_key in mapping.items():
        val = getattr(cli_ns, cli_key, None)
        if val is not None and val is not False:
            merged[cfg_key] = val

    return merged
