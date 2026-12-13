#!/usr/bin/env bash
# Checks an installed copy on Linux. Never starts OBS or a stream. Usage: tests/linux_check.sh [number of plugins expected]
set -u; bad=0; want=${1:-9}
ok() { if eval "$2" >/dev/null 2>&1; then echo "PASS $1"; else echo "FAIL $1"; bad=1; fi; }
P=$HOME/.config/obs-studio/plugins
n=$(ls "$P"/*/bin/64bit/*.so 2>/dev/null | wc -l); echo "plugins built: $n"; ls "$P"
ok "at least $want plugins" "[ $n -ge $want ]"
ok "scenes" "[ \$(ls $HOME/.config/obs-studio/basic/scenes/*.json | wc -l) -ge 2 ]"
ok "control panel password" "grep -q server_password $HOME/.config/obs-studio/plugin_config/obs-websocket/config.json"
ok "menu entry" "[ -f $HOME/.local/share/applications/naija-stream.desktop ]"
cd "$HOME/Streaming/app"; python3 server.py >/tmp/naija-server.log 2>&1 & S=$!
for _ in $(seq 30); do curl -sf -o /dev/null 127.0.0.1:7788/base.css && break; sleep .3; done
ok "server starts" "curl -sf 127.0.0.1:7788/panel"
ok "31 Bibles" "[ \$(curl -s 127.0.0.1:7788/api/bibles | python3 -c 'import json,sys;print(len(json.load(sys.stdin)[\"versions\"]))') -ge 31 ]"
ok "type-ahead search" "curl -s '127.0.0.1:7788/api/bible?type=1&q=joh&v=yoruba' | grep -q John"
ok "verse in Twi" "curl -s '127.0.0.1:7788/api/bible?q=John%203:16&v=twi' | grep -q Onyankop"
for p in /studio /dock "/gfx.html?game=church" "/overlay.html?scene=starting&game=church"; do ok "page $p" "curl -sf '127.0.0.1:7788$p'"; done
kill $S; exit $bad
