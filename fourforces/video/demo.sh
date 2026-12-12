#!/usr/bin/env bash
# 60-second demo for screen recording, in ONE browser window (the web app's demo mode).
# Narration and timings: fourforces/video/README.md
#
#   fourforces/video/demo.sh prep   # optional, <10 min before recording: pre-builds the board (cache)
#   fourforces/video/demo.sh        # starts the web app and opens the demo window; Ctrl+C stops the server
#
# In the demo window: Cmd+Ctrl+F (full screen) → start recording → Space. → skips ahead, Esc stops.
# Env: FF_PORT=8000, FF_SPEED=1.2 (stretch every pause if you speak slower)
set -u
cd "$(dirname "$0")/../.." || exit 1
PORT="${FF_PORT:-8000}"
URL="http://127.0.0.1:$PORT/?demo=1&speed=${FF_SPEED:-1}"

if [[ "${1:-}" == "prep" ]]; then
  echo "Pre-building the Doral board (all topics, live). It stays cached for 10 minutes…"
  uv run fourforces/brief.py --board --area doral --lang es >/dev/null && echo "Ready. Now run: fourforces/video/demo.sh"
  exit $?
fi

if ! curl -s -o /dev/null "http://127.0.0.1:$PORT/"; then
  uv run fourforces/app.py --port "$PORT" &
  SERVER=$!
  trap 'kill "$SERVER" 2>/dev/null' EXIT
  for _ in $(seq 1 30); do curl -s -o /dev/null "http://127.0.0.1:$PORT/" && break; sleep 0.5; done
fi

# A chromeless app window: no tabs, no address bar.
open -na "Google Chrome" --args --new-window --app="$URL"
echo "Demo window open. Cmd+Ctrl+F for full screen, start recording, then press Space."
echo "Press Ctrl+C here when you're done to stop the server."
wait
