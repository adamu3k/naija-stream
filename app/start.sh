#!/usr/bin/env bash
# Opens everything you need to stream: overlays, OBS, the control panel and your platform dashboards.
systemctl --user start naija-stream
for _ in {1..30}; do curl -so /dev/null http://127.0.0.1:7788/base.css && break; sleep .2; done
python3 "$(dirname "$(readlink -f "$0")")/prep.py"
pgrep -x obs >/dev/null || setsid -f uwsm-app -- obs >/dev/null 2>&1
if [[ $1 != --no-platforms ]]; then
  mapfile -t urls < <(curl -s http://127.0.0.1:7788/api/settings | python3 -c 'import json,sys; print("\n".join(json.load(sys.stdin)["platforms"]))')
  (( ${#urls[@]} )) && setsid -f omarchy-launch-browser "${urls[@]}" >/dev/null 2>&1
fi
sleep 2
setsid -f omarchy-launch-webapp http://127.0.0.1:7788/panel >/dev/null 2>&1
