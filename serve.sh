#!/usr/bin/env bash
# Local preview server. Usage: ./serve.sh [port]
set -euo pipefail
PORT="${1:-8899}"
cd "$(dirname "$0")"
echo "Cinematic Bible → http://127.0.0.1:${PORT}/"
echo "(Ctrl-C to stop)"
exec python3 -m http.server "$PORT" --bind 127.0.0.1
