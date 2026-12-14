"""Checks an installed copy on real Windows. Never starts a stream. Usage: python win_check.py voice.wav"""
import json, os, subprocess, sys, time, urllib.request
ROOT = os.path.join(os.environ["USERPROFILE"], "Streaming"); sys.path.insert(0, os.path.join(ROOT, "app"))
import plat, speech, win_start as W
bad = []
def check(name, ok, more=""):
    print("PASS" if ok else "FAIL", name, more, flush=True)
    if not ok: bad.append(name)
def get(p): return urllib.request.urlopen(W.URL + p, timeout=20).read()
def post(p, d): return json.load(urllib.request.urlopen(urllib.request.Request(W.URL + p, data=json.dumps(d).encode(), headers={"X-Naija": "1"}), timeout=20))

print("Video:", plat.hw_encoder(), "strong:", plat.strong(), "OBS:", W.obs_exe())
check("OBS found", bool(W.obs_exe()))
for n in ("aitum-multistream", "vertical-canvas", "source-record", "move-transition"): check("plugin " + n, os.path.isfile(os.path.join(os.environ["ProgramData"], "obs-studio", "plugins", n, "bin", "64bit", n + ".dll")))
check("scenes", len(os.listdir(os.path.join(plat.OBS_DIR, "basic", "scenes"))) >= 16)
check("speech engine and model", speech.ready())
check("desktop shortcut", any(os.path.exists(os.path.join(os.environ["USERPROFILE"], d, "Desktop", "Naija Stream.lnk")) for d in ("", "OneDrive")))
r = subprocess.run([speech.PY, "-X", "utf8", os.path.join(plat.APP, "listen.py"), speech.MODEL, "file:" + sys.argv[1]], capture_output=True, text=True, timeout=120)
said = " ".join(json.loads(l).get("text", "") for l in r.stdout.splitlines() if '"final": true' in l); check("hears speech", "john" in said.lower(), said or r.stderr[-800:])
check("background remover", speech.cut_engine())
try:
    speech.install_cutout(lambda t: None)
except Exception as e: print("remover download:", e)
check("background remover model", os.path.exists(speech.CUT))
check("sound library", subprocess.run([speech.PY, "-c", "import sounddevice as s; s.query_devices()"], capture_output=True).returncode == 0)
check("server starts", W.server())
for p in ("/panel", "/studio", "/dock", "/overlay.html?scene=starting&game=fc26", "/api/settings"): check("page " + p, len(get(p)) > 200)
post("/api/settings", dict(listen=dict(device="file:" + sys.argv[1], min=45))); print(post("/api/listen", dict(cmd="start"))); t = time.time(); found = False
while time.time() - t < 60 and not found: time.sleep(2); found = b"John 3:16" in get("/api/listen")
check("finds the verse it heard", found); post("/api/listen", dict(cmd="stop"))
import urllib.request as U
q = U.Request(f"http://127.0.0.1:7788/api/cutout", data=bytes(320 * 320 * 4), method="POST", headers={"X-Naija": "1"})
try: m = U.urlopen(q, timeout=120).read()
except Exception as e: m = str(e).encode()
check("removes a background", len(m) == 320 * 320, m[:200])
check("31 Bibles", len(json.loads(get("/api/bibles"))["versions"]) >= 31)
check("type-ahead Bible search", b"John" in get("/api/bible?type=1&q=jo&v=twi"))
from obsws import OBS, OBSError
if W.obs_exe():
    W.obs(); o = None
    for _ in range(30):
        time.sleep(2)
        try: o = OBS(5); o.call("GetVersion"); break
        except (OSError, OBSError): o = None
    if not o:      # test machines have no graphics card, so this one is only reported
        print("NOTE OBS did not open on this machine")
    else:
        time.sleep(5); s = json.loads(get("/api/status")); kinds = o.call("GetInputKindList")["inputKinds"]
        check("OBS scenes loaded", len(o.call("GetSceneList")["scenes"]) >= 18); check("OBS plugins loaded", "replay_source" in kinds, str(len(kinds)))
        check("sound inputs", set(s["sound"]) == {"mic", "mixer", "desktop", "music"}); print("live:", o.call("GetStreamStatus")["outputActive"])
        o.close()
print("\n%d failed" % len(bad)); sys.exit(bool(bad))
