#!/usr/bin/env bash
# Naija Stream setup for Linux.
# Installs what OBS and the app need, builds the OBS plugins, then adds the scenes, the control panel and a menu entry.
# Your own OBS scenes, profiles and stream keys stay.
#
#   ./install.sh                 everything
#   ./install.sh --no-plugins    skip the OBS plugins
#   ./install.sh --rebuild       build the plugins again, even ones that are already there
#   ./install.sh --no-packages   do not install system packages (you install them yourself)
#   ./install.sh --yes           no questions
set -euo pipefail

SRC=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
DEST=${NAIJA_HOME:-$HOME/Streaming}
OBSCFG=${NAIJA_OBS_CONFIG:-$HOME/.config/obs-studio}
PLUG=$OBSCFG/plugins
WORK=${XDG_CACHE_HOME:-$HOME/.cache}/naija-stream-build
PLUGINS=1 REBUILD=0 PACKAGES=1 YES=0 SIMDE_OPT=
for a in "$@"; do case $a in
  --no-plugins) PLUGINS=0 ;; --rebuild) REBUILD=1 ;; --no-packages) PACKAGES=0 ;; --yes) YES=1 ;;
  -h|--help) sed -n 2,12p "$0"; exit 0 ;;
  *) echo "Unknown option: $a"; exit 1 ;;
esac; done

# Newer OBS marks some functions as old. The plugins still work, so those warnings must not stop the build.
FLAGS="-Wno-error -Wno-deprecated-declarations"
say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
stop() { printf '\n%s\n' "$*" >&2; exit 1; }
ask() { ((YES)) && return 0; read -rp "$1 [Y/n] " r; [[ ! $r =~ ^[Nn] ]]; }
[[ $EUID -eq 0 ]] && stop "Run this as yourself, not as root. It asks for your password when it needs it."

# name | git repository | version | extra cmake options
LIST=(
  "aitum-multistream|https://github.com/Aitum/obs-aitum-multistream|1.0.10|"
  "vertical-canvas|https://github.com/Aitum/obs-vertical-canvas|1.6.9|"
  "move-transition|https://github.com/exeldro/obs-move-transition|3.2.2|"
  "replay-source|https://github.com/exeldro/obs-replay-source|1.8.2|"
  "source-record|https://github.com/exeldro/obs-source-record|0.5.0|"
  "obs-shaderfilter|https://github.com/exeldro/obs-shaderfilter|2.6.1|"
  "browser-transition|https://github.com/exeldro/obs-browser-transition|0.1.3|"
  "obs-composite-blur|https://github.com/FiniteSingularity/obs-composite-blur|v1.6.1|"
  "obs-advanced-masks|https://github.com/FiniteSingularity/obs-advanced-masks|v1.6.1|"
  "linux-pipewire-audio|https://github.com/dimtpap/obs-pipewire-audio-capture|1.2.2|"
)

packages() {
  local pm cmd
  if command -v pacman >/dev/null; then pm=pacman
    cmd=(sudo pacman -S --needed --noconfirm obs-studio python git cmake base-devel pkgconf qt6-base simde pipewire libpipewire curl ffmpeg)
  elif command -v apt-get >/dev/null; then pm=apt
    cmd=(sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y obs-studio python3 python3-venv git cmake build-essential pkg-config qt6-base-dev qt6-base-private-dev libsimde-dev libpipewire-0.3-dev libcurl4-openssl-dev curl)
    if grep -qi ubuntu /etc/os-release; then
      # Ubuntu: the OBS team's own packages are newer and include the files needed to build plugins.
      echo "  Adding the OBS team's package source (ppa:obsproject/obs-studio)"
      sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y software-properties-common >/dev/null
      sudo add-apt-repository -y ppa:obsproject/obs-studio >/dev/null && sudo apt-get update -q >/dev/null || true
    else cmd+=(libobs-dev); fi
  elif command -v dnf >/dev/null; then pm=dnf
    cmd=(sudo dnf install -y obs-studio obs-studio-devel python3 git cmake gcc-c++ make pkgconf qt6-qtbase-devel qt6-qtbase-private-devel simde-devel pipewire-devel libcurl-devel curl)
  else
    echo "  Your Linux uses a package manager this script does not know."
    echo "  Install yourself: OBS Studio 30 or newer with its development files, Python 3, git, cmake, a C++ compiler, Qt 6 development files, PipeWire development files."
    return 0
  fi
  echo "  ${cmd[*]}"
  "${cmd[@]}" || echo "  Some packages were not installed. The steps below say if something is missing."
}

simde() {
  # OBS's headers need SIMDe. Use the system copy, or get the official release into the build folder.
  for d in /usr/include /usr/local/include; do [[ -f $d/simde/x86/sse2.h ]] && return 0; done
  local t=$WORK/simde
  if [[ ! -f $t/simde/x86/sse2.h ]]; then
    mkdir -p "$t/simde"; echo "  Getting SIMDe headers"
    curl -fsSL https://github.com/simd-everywhere/simde/releases/download/v0.8.2/simde-amalgamated-0.8.2.tar.xz | tar -xJ -C "$t/simde" --strip-components=1
  fi
  export CPATH=$t${CPATH:+:$CPATH}; SIMDE_OPT=-DSIMDe_INCLUDE_DIR=$t
}

build() {
  local name=$1 url=$2 tag=$3 extra=$4 src=$WORK/$1 stage=$WORK/stage-$1
  if [[ -d $PLUG/$name/bin/64bit ]] && ((!REBUILD)); then echo "  $name: already there"; return 0; fi
  for d in /usr/lib/obs-plugins /usr/lib64/obs-plugins /usr/lib/x86_64-linux-gnu/obs-plugins; do
    [[ -f $d/$name.so ]] && ((!REBUILD)) && { echo "  $name: already in your OBS"; return 0; }
  done
  echo "  $name $tag"
  rm -rf "$src" "$stage"
  git clone -q --depth 1 --branch "$tag" --recurse-submodules --shallow-submodules "$url" "$src" 2>/dev/null || { echo "    could not download"; return 1; }
  # Some plugins turn every warning into an error; newer compilers warn more. Keep the warnings as warnings.
  find "$src" \( -name '*.cmake' -o -name CMakeLists.txt \) -exec sed -i -E 's/-Werror([[:space:]";)]|$)/-Wno-error\1/g' {} +
  [[ $name == vertical-canvas ]] && sed -i 's/Widgets Core)/Widgets Core GuiPrivate)/; s/Widgets Core$/Widgets Core GuiPrivate/' "$src/CMakeLists.txt"
  # shellcheck disable=SC2086
  cmake -S "$src" -B "$src/build" -Wno-dev -DBUILD_OUT_OF_TREE=On -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_INSTALL_PREFIX=/usr \
    -DCMAKE_INSTALL_LIBDIR=lib -DLINUX_PORTABLE=OFF -DQT_VERSION=6 -DENABLE_FRONTEND_API=ON -DENABLE_QT=ON \
    -DCMAKE_COMPILE_WARNING_AS_ERROR=OFF "-DCMAKE_C_FLAGS=$FLAGS" "-DCMAKE_CXX_FLAGS=$FLAGS" $SIMDE_OPT $extra >"$src/log.txt" 2>&1 \
    && cmake --build "$src/build" -j"$(nproc)" >>"$src/log.txt" 2>&1 \
    && DESTDIR=$stage cmake --install "$src/build" >>"$src/log.txt" 2>&1 \
    || { echo "    did not build. Details: $src/log.txt"; return 1; }
  local so; so=$(find "$stage" -name "$name.so" -print -quit); [[ -n $so ]] || so=$(find "$stage" -path '*obs-plugins*' -name '*.so' -print -quit)
  [[ -n $so ]] || { echo "    built, but the plugin file was not found"; return 1; }
  rm -rf "$PLUG/$name"; mkdir -p "$PLUG/$name/bin/64bit" "$PLUG/$name/data"
  cp "$so" "$PLUG/$name/bin/64bit/$name.so"
  local data; data=$(find "$stage" -type d -path "*/obs-plugins/$name" -not -path '*/lib/*' -print -quit)
  [[ -n $data ]] && cp -r "$data/." "$PLUG/$name/data/"
  rm -rf "$stage"
}

# ---------------------------------------------------------------------------
say "Naija Stream setup"
echo "This adds the scenes, graphics, Bible and plugins to OBS on this computer."
echo "Your own OBS scenes, profiles and stream keys stay."
pgrep -x obs >/dev/null && stop "OBS is open. Save your work, close OBS, then run this again."

say "1. System packages"
if ((PACKAGES)); then packages; else echo "  Skipped"; fi
command -v obs >/dev/null || stop "OBS Studio is not installed. Install it, open it once, close it, then run this again."
command -v python3 >/dev/null || stop "Python 3 is missing."

say "2. OBS plugins"
if ((PLUGINS)); then
  mkdir -p "$WORK" "$PLUG"; failed=()
  if command -v cmake >/dev/null && command -v git >/dev/null; then
    simde
    for row in "${LIST[@]}"; do IFS='|' read -r n u t x <<<"$row"
      [[ $n == linux-pipewire-audio ]] && ! pkg-config --exists libpipewire-0.3 2>/dev/null && { echo "  $n: needs PipeWire development files, skipped"; continue; }
      build "$n" "$u" "$t" "$x" || failed+=("$n")
    done
  else failed=(all); echo "  cmake or git is missing, so plugins cannot be built"; fi
  ((${#failed[@]})) && echo "  Not added: ${failed[*]}. Everything else works without them; run ./install.sh --rebuild later to try again."
else echo "  Skipped"; fi

say "3. Copying to $DEST"
mkdir -p "$DEST"
if [[ $(readlink -f "$SRC") != $(readlink -f "$DEST") ]]; then
  for d in app assets overlays tests; do mkdir -p "$DEST/$d"; cp -r "$SRC/$d/." "$DEST/$d/"; done
  for f in README.md LICENSE THIRD-PARTY.md install.sh; do [[ -f $SRC/$f ]] && cp "$SRC/$f" "$DEST/"; done
fi
for d in media Music Recordings Replays Clips Vertical "Source Recordings" Thumbnails backups; do mkdir -p "$DEST/$d"; done
chmod +x "$DEST"/app/*.sh "$DEST/install.sh" 2>/dev/null || true

say "4. Letting the control panel talk to OBS"
python3 - "$OBSCFG" <<'PY'
import json, os, secrets, sys
p = os.path.join(sys.argv[1], "plugin_config", "obs-websocket", "config.json")
try: c = json.load(open(p))
except (OSError, ValueError): c = {}
c.update(server_enabled=True, auth_required=True, first_load=False); c.setdefault("server_port", 4455); c.setdefault("alerts_enabled", False)
if not c.get("server_password"): c["server_password"] = secrets.token_urlsafe(18)
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w") as f: json.dump(c, f, indent=2)
print("  Done (a password only this computer knows)")
PY

say "5. Creating the scenes and profiles"
[[ -f $OBSCFG/user.ini || -f $OBSCFG/global.ini ]] || echo "  OBS has never been opened here. That is fine: the scenes are added now."
python3 "$DEST/app/build_obs.py" || stop "The scenes were not created. The message above says why."

say "6. Background service and menu entry"
if command -v systemctl >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
  mkdir -p "$HOME/.config/systemd/user"
  cat >"$HOME/.config/systemd/user/naija-stream.service" <<EOF
[Unit]
Description=Naija Stream overlays and control panel
[Service]
ExecStart=$(command -v python3) $DEST/app/server.py
Restart=on-failure
[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload; systemctl --user enable naija-stream >/dev/null 2>&1; systemctl --user restart naija-stream
  echo "  The overlay server starts with your session"
else
  echo "  No systemd here. Start it yourself with: python3 $DEST/app/server.py"
fi
mkdir -p "$HOME/.local/share/applications"
cat >"$HOME/.local/share/applications/naija-stream.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Naija Stream
Comment=Open OBS, the control panel and all streaming platforms
Exec=$DEST/app/start.sh
Icon=$DEST/assets/icon.svg
Terminal=false
Categories=AudioVideo;
Actions=quick;

[Desktop Action quick]
Name=Without platform tabs
Exec=$DEST/app/start.sh --no-platforms
EOF
echo "  Naija Stream is in your app menu"
B=$HOME/.config/hypr/bindings.lua
if [[ -f $B ]] && ! grep -q "Streaming/app/do.sh mic\|naija-do mic" "$B"; then
  cat >>"$B" <<EOF
o.bind("SUPER + F8", "Stream: mute or unmute mic", "$DEST/app/do.sh mic")
o.bind("SUPER + F9", "Stream: instant replay", "$DEST/app/do.sh replay")
o.bind("SUPER + F10", "Stream: slow-mo replay", "$DEST/app/do.sh replay '{\"slow\":true}'")
EOF
  echo "  Keys added: Super+F8 microphone, Super+F9 replay, Super+F10 slow replay"
fi

say "7. Speech model for Bible listening (57 MB)"
if ask "Download it now? (The Listen button can also get it later.)"; then
  (cd "$DEST/app" && python3 -c "
import speech
seen = set()
def s(t):
    n = t.rstrip('%').rsplit(' ', 1)[-1]
    if not n.isdigit() or (int(n) % 25 == 0 and n not in seen): seen.add(n); print(' ', t)
speech.install(s)") || echo "  Not downloaded now. The Listen button gets it later."
fi

say "Finished"
echo "Open Naija Stream from your app menu. In OBS, add your stream keys: they are never copied from another computer."
echo "To remove the background service: systemctl --user disable --now naija-stream"
