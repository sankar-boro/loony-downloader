#!/bin/bash

set -euo pipefail

INPUT="${1:-/home/sankar/Videos/Pytorch/#Pytorch#.mp4}"
OUTPUT="${2:-./splits}"
PREFIX="${3:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
TIMESTAMPS_FILE="$(mktemp /tmp/timestamps_XXXXXX.json)"

cleanup() { rm -f "$TIMESTAMPS_FILE"; }
trap cleanup EXIT

cat > "$TIMESTAMPS_FILE" <<'EOF'
[
  ["0:00:00", "Introduction"],
  ["0:01:45", "0. Welcome and what is deep learning"]
]
EOF

python "$ROOT_DIR/split.py" "$INPUT" \
  -o "$OUTPUT" \
  ${PREFIX:+--prefix "$PREFIX"} \
  --timestamps-file "$TIMESTAMPS_FILE"
