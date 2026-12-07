#!/bin/zsh
cd "$(dirname "$0")/../.." || exit 1
printf 'Open http://127.0.0.1:4174 in your browser. Press Ctrl+C to stop.\n'
python3 tools/serve_review_hub.py --port 4174
