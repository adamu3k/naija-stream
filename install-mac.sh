#!/usr/bin/env bash
# Naija Stream setup for macOS (Apple silicon or Intel, macOS 13 or newer).
# Adds the scenes, the control panel, the Bible and the second screens to OBS, and starts the control panel with your Mac.
# Your own OBS scenes, profiles and stream keys stay. The OBS plugins are not built on a Mac; see the end of this script.
#
#   ./install-mac.sh          everything
#   ./install-mac.sh --yes    no questions
set -euo pipefail

SRC=$(cd "$(dirname "$0")" && pwd)
DEST=${NAIJA_HOME:-$HOME/Streaming}
OBSCFG=${NAIJA_OBS_CONFIG:-"$HOME/Library/Application Support/obs-studio"}
AGENT=$HOME/Library/LaunchAgents/com.naijastream.server.plist
YES=0
for a in "$@"; do case $a in --yes) YES=1 ;; -h|--help) sed -n 2,7p "$0"; exit 0 ;; *) echo "Unknown option: $a"; exit 1 ;; esac; done
say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
stop() { printf '\n%s\n' "$*" >&2; exit 1; }
ask() { ((YES)) && return 0; read -rp "$1 [Y/n] " r; [[ ! $r =~ ^[Nn] ]]; }
[[ $(uname) == Darwin ]] || stop "This script is for a Mac. On Linux use ./install.sh, on Windows the Setup program."
[[ $EUID -eq 0 ]] && stop "Run this as yourself, not with sudo."

say "Naija Stream setup for Mac"
pgrep -x OBS >/dev/null && stop "OBS is open. Save your work, quit OBS, then run this again."

say "1. What the Mac needs"
[[ -d /Applications/OBS.app ]] || stop "OBS Studio is not installed. Get it from https://obsproject.com, open it once, quit it, then run this again."
PY=$(command -v python3 || true)
if [[ -z $PY ]] || ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "  Python 3.9 or newer is needed. macOS offers to install it with the Command Line Tools now."
  xcode-select --install 2>/dev/null || true
  stop "When the Command Line Tools are installed, run this again. (Or install Python from https://www.python.org.)"
fi
echo "  OBS Studio and $("$PY" --version) found"

say "2. Copying to $DEST"
mkdir -p "$DEST"
if [[ $(cd "$SRC" && pwd -P) != $(mkdir -p "$DEST" && cd "$DEST" && pwd -P) ]]; then
  for d in app assets overlays tests; do mkdir -p "$DEST/$d"; cp -R "$SRC/$d/." "$DEST/$d/"; done
  for f in README.md LICENSE THIRD-PARTY.md install.sh install-mac.sh; do [[ -f $SRC/$f ]] && cp "$SRC/$f" "$DEST/"; done
fi
for d in media Music Recordings Replays Clips Vertical "Source Recordings" Thumbnails backups; do mkdir -p "$DEST/$d"; done
chmod +x "$DEST"/app/*.sh "$DEST"/*.sh 2>/dev/null || true

say "3. Letting the control panel talk to OBS"
"$PY" - "$OBSCFG" <<'PY'
import json, os, secrets, sys
p = os.path.join(sys.argv[1], "plugin_config", "obs-websocket", "config.json")
try: c = json.load(open(p))
except (OSError, ValueError): c = {}
c.update(server_enabled=True, auth_required=True, first_load=False); c.setdefault("server_port", 4455); c.setdefault("alerts_enabled", False)
if not c.get("server_password"): c["server_password"] = secrets.token_urlsafe(18)
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w") as f: json.dump(c, f, indent=2)
print("  Done (a password only this Mac knows)")
PY

say "4. Creating the scenes and profiles"
"$PY" "$DEST/app/build_obs.py" || stop "The scenes were not created. The message above says why."

say "5. Starting the control panel with your Mac"
mkdir -p "$(dirname "$AGENT")"
cat >"$AGENT" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.naijastream.server</string>
  <key>ProgramArguments</key><array><string>$PY</string><string>-X</string><string>utf8</string><string>$DEST/app/server.py</string></array>
  <key>WorkingDirectory</key><string>$DEST</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>StandardOutPath</key><string>$DEST/server.log</string><key>StandardErrorPath</key><string>$DEST/server.log</string>
</dict></plist>
EOF
launchctl bootout "gui/$(id -u)" "$AGENT" 2>/dev/null || true
if launchctl bootstrap "gui/$(id -u)" "$AGENT" 2>/dev/null; then echo "  The control panel runs now and starts when you log in"
else
  (cd "$DEST" && nohup "$PY" -X utf8 "$DEST/app/server.py" >>"$DEST/server.log" 2>&1 &)
  echo "  The control panel runs now. macOS did not accept the login item; it starts again after the next restart of the Mac if you run this script once more."
fi
cat >"$DEST/Naija Stream.command" <<EOF
#!/bin/bash
# Opens OBS and the control panel.
launchctl kickstart "gui/\$(id -u)/com.naijastream.server" 2>/dev/null
for _ in {1..30}; do curl -so /dev/null http://127.0.0.1:7788/base.css && break; sleep .2; done
"$PY" "$DEST/app/prep.py" 2>/dev/null
pgrep -x OBS >/dev/null || open -a OBS
open "http://127.0.0.1:7788/panel"
EOF
chmod +x "$DEST/Naija Stream.command"
ln -sf "$DEST/Naija Stream.command" "$HOME/Desktop/Naija Stream.command" 2>/dev/null && echo "  Double-click \"Naija Stream\" on your Desktop to start"

say "6. Speech model for Bible listening (57 MB)"
if ask "Download it now? (The Listen button can also get it later.)"; then
  (cd "$DEST/app" && "$PY" -c "
import speech
seen = set()
def s(t):
    n = t.rstrip('%').rsplit(' ', 1)[-1]
    if not n.isdigit() or (int(n) % 25 == 0 and n not in seen): seen.add(n); print(' ', t)
speech.install(s)") || echo "  Not downloaded now. The Listen button gets it later."
fi

say "Finished"
cat <<'EOF'
Open Naija Stream from the Desktop. In OBS, add your stream keys: they are never copied from another computer.
The first time, macOS asks to let OBS use the camera and microphone, and Python the microphone (for Bible listening): choose Allow.
If it does not ask: System Settings, Privacy & Security, Microphone, and switch on Python.

Optional OBS plugins (they have Mac installers on their pages):
  Vertical stream:  https://github.com/Aitum/obs-vertical-canvas/releases
  More platforms:   https://github.com/Aitum/obs-aitum-multistream/releases
  Smooth moves:     https://github.com/exeldro/obs-move-transition/releases
  NDI:              https://github.com/DistroAV/DistroAV/releases (and the NDI runtime)
To stop the background service: launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.naijastream.server.plist
EOF
