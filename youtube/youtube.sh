#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/.env"

if [[ -f "$ENV_FILE" ]]; then
    set -a
    source "$ENV_FILE"
    set +a
fi

if [[ -z "${YOUTUBE_API_KEY:-}" ]]; then
    echo "Error: set YOUTUBE_API_KEY in your environment before running this script." >&2
    exit 1
fi

QUERY="TaylorSwift"

curl -sS -G "https://www.googleapis.com/youtube/v3/search" \
    --data-urlencode "part=snippet" \
    --data-urlencode "q=${QUERY}" \
    --data-urlencode "type=channel" \
    --data-urlencode "key=${YOUTUBE_API_KEY}"
