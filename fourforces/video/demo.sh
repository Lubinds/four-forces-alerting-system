#!/usr/bin/env bash
# 60-second demo for screen recording (macOS, Google Chrome). Narration and timings: fourforces/video/README.md
#
#   fourforces/video/demo.sh prep   # once, a few minutes before recording: builds the Doral board (live)
#   fourforces/video/demo.sh        # the demo itself: start the screen recording, then run this
#
# Env: FF_TERMINAL="iTerm" (app to bring back after the first slide; default: detected from TERM_PROGRAM)
#      FF_SPEED=1.2 (stretch every pause by this factor if you speak slower)
set -u
cd "$(dirname "$0")/../.." || exit 1

OUT="/tmp/ff-video"
VIDEO="$(pwd)/fourforces/video"
SPEED="${FF_SPEED:-1}"
mkdir -p "$OUT"

case "${TERM_PROGRAM:-}" in
  iTerm.app) DEFAULT_TERMINAL="iTerm" ;;
  vscode) DEFAULT_TERMINAL="Visual Studio Code" ;;
  WarpTerminal) DEFAULT_TERMINAL="Warp" ;;
  *) DEFAULT_TERMINAL="Terminal" ;;
esac
TERMINAL_APP="${FF_TERMINAL:-$DEFAULT_TERMINAL}"

pause() { sleep "$(echo "$1 * $SPEED" | bc -l)"; }
page() { open -a "Google Chrome" "$1"; }
terminal() { osascript -e "tell application \"$TERMINAL_APP\" to activate" >/dev/null 2>&1; }
type_out() {  # Show a command as if typed.
  printf '\033[1;32m$\033[0m '
  local text="$1" i
  for ((i = 0; i < ${#text}; i++)); do printf '%s' "${text:i:1}"; sleep 0.025; done
  printf '\n'
}

if [[ "${1:-}" == "prep" ]]; then
  echo "Building the Doral board (all topics, live)…"
  if ! uv run fourforces/brief.py --board --area doral --lang es --html "$OUT/board.html" >/dev/null; then
    echo "Live board failed: using the saved board instead."
    uv run fourforces/brief.py --replay fourforces/demo_board.json --html "$OUT/board.html" >/dev/null
  fi
  echo "Ready: $OUT/board.html. Now start the screen recording and run: fourforces/video/demo.sh"
  exit 0
fi

[[ -f "$OUT/board.html" ]] || uv run fourforces/brief.py --replay fourforces/demo_board.json --html "$OUT/board.html" >/dev/null

# 0:00 Problem
page "file://$VIDEO/problem.html"
pause 10

# 0:10 Demo: live brief (Tavily search + Claude summary, no cache)
terminal
clear
type_out "uv run fourforces/brief.py --topic road_closures --area doral --lang es --no-cache --html $OUT/doral.html"
if ! uv run fourforces/brief.py --topic road_closures --area doral --lang es --no-cache --html "$OUT/doral.html" \
  || ! grep -q "Avisos encontrados" "$OUT/doral.html"; then
  # Backup: the saved real run from Dec 12, 2026.
  uv run fourforces/brief.py --replay fourforces/demo.json --html "$OUT/doral.html"
fi
pause 3

# ~0:36 The HTML report, at the timeline (dates) with the sources below
page "file://$OUT/doral.html#timeline"
pause 7

# ~0:43 "If there's no current information, it says so": the board, with "unknown" topics
page "file://$OUT/board.html"
pause 7

# ~0:50 Close
page "file://$VIDEO/close.html"
