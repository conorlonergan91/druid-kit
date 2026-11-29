#!/bin/bash
# Started by DruidPad.app's launcher: runs the DruidPad menu bar app with the Python that install.sh set up.
# Everything started from here counts as DruidPad.app for macOS permissions.
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cat "$HERE/repo" 2>/dev/null)"
PY="$(cat "$HERE/python" 2>/dev/null)"
LOG="${DRUIDPAD_LOG:-$HOME/Library/Logs/DruidPad.log}"
mkdir -p "$(dirname "$LOG")"
if [ -f "$LOG" ] && [ "$(wc -c <"$LOG")" -gt 1000000 ]; then mv -f "$LOG" "$LOG.old"; fi

alert() {
  if [ -x /usr/bin/osascript ]; then
    /usr/bin/osascript -e "display alert \"DruidPad\" message \"$1\"" >/dev/null 2>&1
  fi
  echo "$(date '+%F %T') $1" >>"$LOG"
}

if [ -z "$PY" ] || [ ! -x "$PY" ] || [ ! -f "$REPO/druidpad/app/menubar.py" ]; then
  alert "DruidPad can't find its files. Open Terminal and run druidpad/app/install.sh in the druid-kit folder again."
  exit 1
fi
echo "$(date '+%F %T') DruidPad starting" >>"$LOG"
exec "$PY" "$REPO/druidpad/app/menubar.py" >>"$LOG" 2>&1
