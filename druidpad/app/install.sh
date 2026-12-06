#!/bin/bash
# Makes /Applications/DruidPad.app, so macOS gives Accessibility (keys) and Screen Recording (pictures) to
# DruidPad only, never to Terminal. Run it once in Terminal (it needs neither permission itself):
#
#   sh druidpad/app/install.sh
#
# Run it again after moving the druid-kit folder or updating DruidPad. Uninstall: drag DruidPad from
# Applications to the Bin, remove it from both Privacy lists, and delete ~/Library/Application Support/DruidPad.
set -e
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
APP="${DRUIDPAD_APP:-/Applications/DruidPad.app}"   # the Mac's Applications folder (player, 6 Dec)
OLD="$HOME/Applications/DruidPad.app"               # where earlier versions put it
SUPPORT="$HOME/Library/Application Support/DruidPad"
VENV="$SUPPORT/venv"
PY_BASE="${PYTHON:-$(command -v python3 || true)}"

if [ "$(uname)" != "Darwin" ]; then echo "DruidPad.app is for macOS."; exit 1; fi
if [ -z "$PY_BASE" ]; then echo "python3 not found: run  xcode-select --install  and then this again."; exit 1; fi
if ! "$PY_BASE" -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
  echo "DruidPad needs Python 3.9 or newer, this is $("$PY_BASE" --version 2>&1)."; exit 1
fi
if ! xcrun -f clang >/dev/null 2>&1; then
  echo "Apple's compiler is missing: run  xcode-select --install  and then this again."; exit 1
fi

echo "1/4 Python packages, in DruidPad's own folder (nothing else on the Mac changes)"
mkdir -p "$SUPPORT"; chmod 700 "$SUPPORT"
[ -x "$VENV/bin/python3" ] || "$PY_BASE" -m venv "$VENV"
"$VENV/bin/python3" -m pip install --quiet --upgrade pip
"$VENV/bin/python3" -m pip install --quiet pyobjc-framework-Quartz pyobjc-framework-Cocoa \
  pyobjc-framework-ScreenCaptureKit pyobjc-framework-ApplicationServices qrcode

echo "2/4 Building DruidPad.app"
NEW="$APP.new"
rm -rf "$NEW"
mkdir -p "$NEW/Contents/MacOS" "$NEW/Contents/Resources"
cp "$REPO/druidpad/app/Info.plist" "$NEW/Contents/Info.plist"
xcrun clang -O2 -Wall -Wextra -o "$NEW/Contents/MacOS/DruidPad" "$REPO/druidpad/app/launcher.c"
cp "$REPO/druidpad/app/run.sh" "$NEW/Contents/Resources/run.sh"
cp "$REPO/druidpad/app/DruidPad.icns" "$NEW/Contents/Resources/DruidPad.icns"   # icon: druidpad/app/icon.svg
chmod 755 "$NEW/Contents/MacOS/DruidPad" "$NEW/Contents/Resources/run.sh"
printf '%s\n' "$REPO" >"$NEW/Contents/Resources/repo"
printf '%s\n' "$VENV/bin/python3" >"$NEW/Contents/Resources/python"

echo "3/4 Signing it for this Mac only (ad hoc, no Apple account)"
codesign --force --sign - "$NEW"
codesign --verify "$NEW"

echo "4/4 Putting it in $(dirname "$APP")"
pkill -f "$REPO/druidpad/app/menubar.py" 2>/dev/null || true   # stop a running DruidPad first
mkdir -p "$(dirname "$APP")"
rm -rf "$APP"
mv "$NEW" "$APP"
if [ "$APP" != "$OLD" ] && [ -d "$OLD" ]; then rm -rf "$OLD"; echo "   (removed the old copy in ~/Applications)"; fi
touch "$APP"   # Finder and the Dock pick up the new icon

cat <<EOF

Done. Next:
  1. Open DruidPad: Applications > DruidPad, Launchpad, or Spotlight (Cmd+Space, DruidPad).
     "DruidPad" appears in the menu bar at the top right, and the phone link page opens.
  2. macOS asks to let DruidPad control the computer: choose Open System Settings and turn DruidPad on
     under Accessibility. Then use DruidPad's menu > Allow pictures and turn it on under
     Screen & System Audio Recording.
  3. In DruidPad's menu choose Stop DruidPad, then open it again so macOS uses both.
Terminal does not need either permission. If you allowed Terminal before, you can turn it off again.
After running this script again, macOS may ask you to allow DruidPad again.
EOF
