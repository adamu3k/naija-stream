#!/usr/bin/env bash
# Keyboard shortcuts use this. Example: do.sh replay '{"slow":true}'
r=$(curl -s -X POST -H 'X-Naija: 1' -H 'Content-Type: application/json' -d "${2:-{\}}" "http://127.0.0.1:7788/api/do/$1")
msg=$(python3 -c 'import json,sys; d=json.loads(sys.argv[1]); print(d.get("error") or d["ok"])' "$r" 2>/dev/null || echo "Naija Stream is not running")
notify-send -a "Naija Stream" "Naija Stream" "$msg"
