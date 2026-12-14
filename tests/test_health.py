"""Checks the Stream check helpers without OBS or internet: python3 tests/test_health.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import health
bad = []
def check(name, ok):
    print("PASS" if ok else "FAIL", name)
    if not ok: bad.append(name)

d = tempfile.mkdtemp(); ini = os.path.join(d, "basic.ini")
open(ini, "w", encoding="utf-8-sig").write("[General]\nName=Test\n\n[Output]\nMode=Simple\n\n[Video]\nOutputCX=1280\nOutputCY=720\n")
health.ini_set(ini, {"Output": {"DynamicBitrate": "true"}, "Video": {"OutputCX": 1920}, "New": {"A": 1}})
r = health.ini_read(ini)
check("ini keeps old keys", r["General"]["Name"] == "Test" and r["Output"]["Mode"] == "Simple")
check("ini adds and changes keys", r["Output"]["DynamicBitrate"] == "true" and r["Video"]["OutputCX"] == "1920" and r["New"]["A"] == "1")
check("platform from server", health.platform_of("rtmps://rtmp-api.facebook.com:443/rtmp/") == "facebook" and health.platform_of("rtmps://a.rtmps.youtube.com/live2") == "youtube")

health.LOGS = d
open(os.path.join(d, "a.txt"), "w").write(
    "Output 'adv_stream': Total frames output: 1626 (4691 attempted)\n"
    "Output 'adv_stream': Number of dropped frames due to insufficient bandwidth/connection stalls: 3065 (65.3%)\n"
    "Output 'adv_file_output': Total frames output: 24070\n"
    "Output 'adv_stream': Total frames output: 1000 (1000 attempted)\n"
    "16:13:32.503: Output 'adv_stream': Total frames output: 7492\n"
    "Connection to rtmps://rtmp-api.facebook.com:443/rtmp/ failed: -3\n")
h = health.last_streams()
check("dropped frames per stream", [x["pct"] for x in h if x["kind"] == "drops"] == [0.0, 0.0, 65.3])      # newest first; no "attempted" means nothing dropped
check("refused key found", any(x["kind"] == "refused" and x["platform"] == "facebook" for x in h))
check("quality presets", all(q["kbps"] <= health.LIMIT["facebook"] for q in health.QUALITY.values()))
sys.exit(1 if bad else 0)
