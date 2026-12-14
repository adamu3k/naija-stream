"""Stream check: finds what makes a stream drop frames or show a red signal on this computer, and fixes it.
Upload speed is measured by sending random bytes to speed.cloudflare.com. Nothing else leaves the computer."""
import glob, json, os, re, subprocess, tempfile, time, urllib.request
import plat

# Quality choices. The bitrate is what every platform accepts for that size, so one setting works for all of them.
QUALITY = {
    "1080p60": dict(w=1920, h=1080, fps=60, kbps=6000, text="1080p, 60 frames"),
    "1080p30": dict(w=1920, h=1080, fps=30, kbps=4500, text="1080p, 30 frames"),
    "720p60":  dict(w=1280, h=720,  fps=60, kbps=4500, text="720p, 60 frames"),
    "720p30":  dict(w=1280, h=720,  fps=30, kbps=3000, text="720p, 30 frames"),
}
# Highest bitrate each platform takes without trouble (kbps). Facebook refuses or stalls above about 6000.
LIMIT = {"facebook": 6000, "tiktok": 6000, "instagram": 3500, "kick": 8000, "twitch": 6000, "youtube": 12000, "x.com": 9000, "twitter": 9000}
KILLER = ("KNDBWM", "Killer Network Service", "Killer Analytics Service", "KillerSmartphoneSleepService")
HIGH_POWER = ("8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c", "e9a42b02-d5df-448d-aa00-03f14749eb61")    # High performance, Ultimate
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PROFILES = os.path.join(plat.OBS_DIR, "basic", "profiles")
LOGS = os.path.join(plat.OBS_DIR, "logs")

def run(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
    return r.stdout + r.stderr

def platform_of(url):
    u = (url or "").lower()
    return next((p for p in LIMIT if p in u), "")

# ---- OBS profile files (an ini file and a json file per profile) ----
def ini_read(path):
    out, sec = {}, ""
    try: lines = open(path, encoding="utf-8-sig").read().splitlines()
    except OSError: return out
    for l in lines:
        m = re.match(r"\[(.+)\]\s*$", l)
        if m: sec = m.group(1); out.setdefault(sec, {}); continue
        if "=" in l and sec: k, v = l.split("=", 1); out[sec][k.strip()] = v.strip()
    return out

def ini_set(path, changes):
    """changes: {section: {key: value}}. Keeps every other line as it was."""
    try: lines = open(path, encoding="utf-8-sig").read().splitlines()
    except OSError: lines = []
    todo = {s: dict(kv) for s, kv in changes.items()}; out = []; sec = None
    def flush():
        for k, v in todo.pop(sec, {}).items(): out.append(f"{k}={v}")
    for l in lines:
        m = re.match(r"\[(.+)\]\s*$", l)
        if m:
            if sec is not None:
                while out and not out[-1].strip(): out.pop()
                flush(); out.append("")
            sec = m.group(1); out.append(l); continue
        if "=" in l and sec in todo and l.split("=", 1)[0].strip() in todo[sec]:
            k = l.split("=", 1)[0].strip(); out.append(f"{k}={todo[sec].pop(k)}"); continue
        out.append(l)
    if sec is not None: flush()
    for s, kv in todo.items():
        if kv: out += ["", f"[{s}]"] + [f"{k}={v}" for k, v in kv.items()]
    with open(path, "w", encoding="utf-8") as f: f.write("\n".join(out).strip("\n") + "\n")

def profile_dir(name=None):
    """Folder of the profile called name, or of the one OBS opens."""
    if not name:
        g = ini_read(os.path.join(plat.OBS_DIR, "user.ini")) or ini_read(os.path.join(plat.OBS_DIR, "global.ini"))
        d = g.get("Basic", {}).get("ProfileDir")
        if d and os.path.isdir(os.path.join(PROFILES, d)): return os.path.join(PROFILES, d)
        name = g.get("Basic", {}).get("Profile")
    for d in glob.glob(os.path.join(PROFILES, "*")):
        if ini_read(os.path.join(d, "basic.ini")).get("General", {}).get("Name") == name: return d
    return None

def json_read(path):
    try: return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError): return {}
def json_write(path, data):
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, indent=1)

def main_settings(d):
    """What the main stream of this profile uses: encoder, kbps, size, fps, platform."""
    ini = ini_read(os.path.join(d, "basic.ini")); out = ini.get("Output", {}); vid = ini.get("Video", {})
    adv = out.get("Mode") == "Advanced"
    if adv:
        enc = ini.get("AdvOut", {}).get("Encoder", "obs_x264"); kbps = int(json_read(os.path.join(d, "streamEncoder.json")).get("bitrate", 2500))
    else:
        enc = ini.get("SimpleOutput", {}).get("StreamEncoder", "x264"); kbps = int(ini.get("SimpleOutput", {}).get("VBitrate", 2500))
    fps = int(vid.get("FPSCommon", "30")) if vid.get("FPSType", "0") == "0" else int(vid.get("FPSInt", "30"))
    svc = json_read(os.path.join(d, "service.json")).get("settings", {})
    return dict(advanced=adv, encoder=enc, kbps=kbps, w=int(vid.get("OutputCX", 1920)), h=int(vid.get("OutputCY", 1080)), fps=fps,
                platform=platform_of(svc.get("server", "") + " " + str(svc.get("service", ""))), name=ini.get("General", {}).get("Name", os.path.basename(d)),
                dynamic=out.get("DynamicBitrate", "true") != "false")

def aitum():
    p = os.path.join(plat.PLUGIN_CONFIG, "aitum-multistream", "config.json"); return p, json_read(p)
def vertical():
    p = os.path.join(plat.PLUGIN_CONFIG, "vertical-canvas", "config.json"); return p, json_read(p)

def extras(profile):
    """Other platforms that stream at the same time (Aitum Multistream for this profile, and the vertical canvas)."""
    out = []
    for p in aitum()[1].get("profiles", []):
        if p.get("name") != profile: continue
        for x in p.get("outputs", []):
            if x.get("enabled", True) and x.get("stream_key"):
                own = x.get("advanced") and x.get("video_encoder")
                out.append(dict(name=x.get("name", "?"), platform=platform_of(x.get("stream_server")), own=bool(own),
                                kbps=int((x.get("video_encoder_settings") or {}).get("bitrate", 0)) if own else 0))
    for c in vertical()[1].get("canvas", []):
        for x in c.get("stream_outputs", []):
            if x.get("enabled", True) and x.get("stream_key"):
                out.append(dict(name=x.get("name", "Vertical"), platform=platform_of(x.get("stream_server")), own=True, kbps=int(c.get("streaming_video_bitrate", 4000)), vertical=True))
    return out

# ---- the computer ----
def services():
    """Killer network services that are running. They ration upload speed per app and make OBS drop frames."""
    if os.name != "nt": return []
    return [s for s in KILLER if re.search(r"STATE\s*:\s*\d+\s+RUNNING", run("sc", "query", s))]

def power():
    if os.name != "nt": return "", True
    t = run("powercfg", "/getactivescheme"); m = re.search(r"([0-9a-f-]{36})\s+\((.+?)\)", t, re.I)
    return (m.group(2), m.group(1).lower() in HIGH_POWER) if m else ("", True)

def gpu_names():
    if os.name != "nt": return ""
    return run("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name")

def upload_mbps(mb=10, tries=2):
    """Measured upload speed in megabits per second, or None when the test could not run."""
    data = os.urandom(mb * 1000 * 1000); best = None
    for _ in range(tries):
        try:
            t = time.time()
            urllib.request.urlopen(urllib.request.Request("https://speed.cloudflare.com/__up", data=data, method="POST",
                                   headers={"Content-Type": "application/octet-stream", "User-Agent": "naija-stream"}), timeout=60).read()
            v = len(data) * 8 / (time.time() - t) / 1e6; best = max(best or 0, v)
        except OSError: pass
    return round(best, 1) if best else None

def last_streams(n=6):
    """Dropped frames and refused connections from the newest OBS logs."""
    out = []
    for f in sorted(glob.glob(os.path.join(LOGS, "*.txt")), key=os.path.getmtime, reverse=True)[:n]:
        try: t = open(f, encoding="utf-8", errors="replace").read()
        except OSError: continue
        tried = {}; mine = []      # each stream's own numbers: "attempted" comes just before its "dropped" line
        for l in t.splitlines():
            a = re.search(r"(?:(\d\d:\d\d):\d\d\.\d+: )?Output '((?![^']*(?:file|record|virtualcam|Replay))[^']*)': Total frames output: (\d+)(?: \((\d+) attempted\))?", l, re.I)
            if a:      # with nothing dropped OBS leaves out "attempted"
                tried[a.group(2)] = int(a.group(4) or a.group(3)); mine.append(dict(kind="drops", output=a.group(2), pct=0.0, log=os.path.basename(f), at=a.group(1))); continue
            b = re.search(r"Output '([^']*)': Number of dropped frames due to insufficient bandwidth/connection stalls: (\d+)", l)
            if b and tried.get(b.group(1)): mine[-1]["pct"] = round(100 * int(b.group(2)) / tried.pop(b.group(1)), 1)
        out += mine[::-1]      # newest first
        for url in re.findall(r"Connection to (\S+) failed: -3", t):
            out.append(dict(kind="refused", platform=platform_of(url) or url, log=os.path.basename(f)))
    return out

# ---- the check ----
WARP = r"C:\Program Files\Cloudflare\Cloudflare WARP\warp-cli.exe"
def warp():
    """Cloudflare WARP: None when it is not installed, else True when connected."""
    if os.name != "nt" or not os.path.isfile(WARP): return None
    return "Connected" in run(WARP, "--accept-tos", "status")
def obs_link():
    """(running, answers): is OBS open, and does its remote control answer?"""
    if not plat.obs_running(): return False, False
    try:
        from obsws import OBS
        o = OBS(4); o.close(); return True, True
    except Exception: return True, False
def free_gb(path):
    try:
        import shutil
        return round(shutil.disk_usage(path).free / 1e9)
    except OSError: return None
def replay_enabled(d):
    ini = ini_read(os.path.join(d, "basic.ini")); adv = ini.get("Output", {}).get("Mode") == "Advanced"
    return ini.get("AdvOut" if adv else "SimpleOutput", {}).get("RecRB", "false") == "true"

def item(key, ok, title, detail, fix=""):
    return dict(key=key, ok=ok, title=title, detail=detail, fix=fix)

def check(upload=True):
    """Everything the Stream check part of the panel shows. ok: True good, None worth a look, False a problem."""
    out = []; d = profile_dir(); m = main_settings(d) if d else None
    running, answers = obs_link()
    out.append(item("obs", True if answers else None if not running else False, "OBS: " + ("open and answering" if answers else "closed" if not running else "open, but not answering"),
        "Naija Stream can see and control OBS." if answers else "Open OBS to check everything." if not running
        else "OBS is running but its remote control (WebSocket) does not answer. Press Fix OBS connection at the top, then restart OBS.", ""))
    w = warp()
    if w is not None:
        out.append(item("warp", True if w else None, "Cloudflare WARP: " + ("connected" if w else "not connected"),
            "Your stream goes through Cloudflare's fast route to YouTube and Facebook. Leave it on while you are live." if w
            else "On this internet line the normal route to YouTube and Facebook is slow; with WARP on, a test stream went from 61% dropped frames to 0%. Fix connects it.", "" if w else "warp"))
    gb = free_gb(os.path.join(plat.ROOT, "Recordings") if os.path.isdir(os.path.join(plat.ROOT, "Recordings")) else plat.ROOT)
    if gb is not None:
        out.append(item("disk", True if gb >= 30 else None if gb >= 10 else False, f"Free space for recordings: {gb} GB",
            "Enough for many hours of recording." if gb >= 30 else "A 2-hour 1080p recording needs about 5 to 10 GB. Delete or move old recordings soon." if gb >= 10
            else "Recording may stop in the middle of a service. Move old recordings to another drive first.", ""))
    if d:
        rb = replay_enabled(d)
        out.append(item("replay", True if rb else None, "Replay buffer: " + ("on" if rb else "off"),
            "Instant replay and highlights can save the last moments." if rb else "Instant replay needs the replay buffer. It is off in this OBS profile; everything else works. Fix turns it on.", "" if rb else "obs"))
    k = services()
    out.append(item("killer", not k, "Killer network control" if k else "No upload limits from Killer",
        "Killer software on this PC limits how fast OBS may upload. This is the usual cause of a red signal and dropped frames on a fast line. Running: " + ", ".join(k) if k
        else "Nothing on this PC is holding back OBS's upload.", "admin" if k else ""))
    name, high = power()
    out.append(item("power", True if high else None, "Power plan: " + (name or "unknown"),
        "Good for streaming." if high else "Balanced and power-saving plans slow the processor and graphics card down while you stream. Fix switches to High performance.", "" if high else "admin"))
    if m:
        ex = extras(m["name"]); gpu = gpu_names().lower(); old_nv = bool(re.search(r"gtx\s*(9|10)\d\d|mx\s*\d", gpu))
        hw = any(x in m["encoder"] for x in ("nvenc", "amf", "qsv", "jim"))
        out.append(item("encoder", hw or None, "Video made by the " + ("graphics card" if hw else "processor"),
            f"Profile {m['name']}: {m['w']}x{m['h']}, {m['fps']} frames, {m['kbps']} kbps." + ("" if hw else " A laptop processor cannot stream and run a game at the same time. Choose the graphics card in OBS, Settings, Output."), ""))
        for x in [dict(name="Main (" + (m["platform"] or "OBS Settings, Stream") + ")", platform=m["platform"], kbps=m["kbps"], own=True)] + ex:
            cap = LIMIT.get(x["platform"])
            if cap and x["own"] and x["kbps"] > cap:
                out.append(item("cap:" + x["name"], False, f"{x['name']}: bitrate too high", f"{x['kbps']} kbps is sent, but {x['platform'].title()} takes at most {cap}. It refuses or stalls the stream. Fix lowers it to {cap}.", "obs"))
        enc = 1 + sum(1 for x in ex if x["own"])
        if old_nv and enc > 2:
            out.append(item("sessions", None, f"{enc} video encoders at once", "This graphics card is a few years old. Streaming to more than two places with their own encoder can make it fall behind. Let extra platforms use the main encoder, or choose 720p.", ""))
        if not m["dynamic"]:
            out.append(item("dynamic", None, "Bitrate does not adjust", "When the line slows down, OBS should lower the quality for a moment instead of dropping frames. Fix turns this on.", "obs"))
        need = (m["kbps"] + 160 + sum(x["kbps"] + 160 for x in ex if x["own"]) + sum(m["kbps"] + 160 for x in ex if not x["own"])) / 1000
        if upload:
            up = upload_mbps()
            if up is None: out.append(item("upload", None, "Upload speed not measured", "The test server could not be reached. Check that the internet works.", ""))
            else: out.append(item("upload", up >= need * 1.5 or (None if up >= need * 1.1 else False), f"Upload speed: {up} Mbps",
                f"Your streams need about {need:.1f} Mbps." + (" That leaves plenty of room." if up >= need * 1.5 else " Choose a lower quality or fewer platforms.")))
    hist = last_streams(); drops = [h for h in hist if h["kind"] == "drops"]; refused = sorted({h["platform"] for h in hist if h["kind"] == "refused"})
    if drops:
        w = drops[0]; worst = max(h["pct"] for h in drops)
        out.append(item("history", w["pct"] < 1 or (None if w["pct"] < 5 else False), f"Last stream: {w['pct']}% frames dropped",
            ("Under 1% is fine. A high number with fast internet comes from limits on this PC or a slow route; this check fixes both." if w["pct"] >= 1 else "Your last stream was smooth.")
            + (f" Worst of your recent streams: {worst}%." if worst > w["pct"] + 1 else ""), ""))
    for p in refused:
        out.append(item("refused:" + p, False, f"{(p or 'A platform').title()} refused the stream key",
            "The key was not accepted. Facebook keys stop working after each live: in Facebook Live Producer copy a new key, or turn on 'Use a persistent stream key', then paste it in OBS." if p == "facebook"
            else "Copy a new stream key from the platform and paste it in OBS.", ""))
    return dict(items=out, quality=quality_now(m), choices={k: v["text"] for k, v in QUALITY.items()}, time=int(time.time()))

def quality_now(m):
    if not m: return ""
    return next((k for k, q in QUALITY.items() if (q["w"], q["h"], q["fps"]) == (m["w"], m["h"], m["fps"])), "")

# ---- fixing ----
ADMIN_PS = r"""
$ErrorActionPreference = 'SilentlyContinue'
foreach ($s in @(%s)) { Stop-Service -Name $s -Force; Set-Service -Name $s -StartupType Disabled }
powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c
if ($LASTEXITCODE) { powercfg /duplicatescheme 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c | Out-Null; powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c }
"""
def fix_computer():
    """Stop Killer's upload limits and choose the High performance plan. Windows asks for permission once."""
    if os.name != "nt": return "Nothing to change on this computer"
    if warp() is False: run(WARP, "--accept-tos", "connect")
    k = services(); _, high = power()
    if not high: run("powercfg", "/setactive", HIGH_POWER[0]); _, high = power()      # allowed without admin on most PCs
    if not k: return "Power plan set to High performance" if high else "Nothing to fix on this PC"
    f = os.path.join(tempfile.gettempdir(), "naija-stream-fix.ps1")
    with open(f, "w", encoding="utf-8") as h: h.write(ADMIN_PS % ", ".join("'" + s + "'" for s in KILLER))
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "try { $p = Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -PassThru "
        "-ArgumentList ('-NoProfile -ExecutionPolicy Bypass -File \"' + $env:NS_FIX + '\"'); exit $p.ExitCode } catch { [Console]::Error.WriteLine($_.Exception.Message); exit 5 }"],
        env={**os.environ, "NS_FIX": f}, creationflags=NO_WINDOW, capture_output=True, text=True, errors="replace")
    try: os.remove(f)
    except OSError: pass
    if r.returncode == 5: raise ValueError("Windows did not give permission (" + (r.stderr.strip() or "no answer") + "). Press Fix again and choose Yes.")
    left = services(); _, high = power()
    return "Killer upload limits are off" + ("" if high else ", but the power plan could not be changed") if not left else "Some Killer services are still running: " + ", ".join(left)

def fix_obs(o=None):
    """Lower bitrates platforms refuse, and let the bitrate adjust. Files are changed while OBS is closed; with OBS open, what can change now does."""
    d = profile_dir(); done = []
    if not d: return "No OBS profile found"
    m = main_settings(d)
    if o: o.call("SetProfileParameter", parameterCategory="Output", parameterName="DynamicBitrate", parameterValue="true")
    else: ini_set(os.path.join(d, "basic.ini"), {"Output": {"DynamicBitrate": "true"}})
    if not replay_enabled(d):
        sec = "AdvOut" if m["advanced"] else "SimpleOutput"
        if not o: ini_set(os.path.join(d, "basic.ini"), {sec: {"RecRB": "true"}}); done.append("replay buffer on")
        elif not o.call("GetStreamStatus")["outputActive"] and not o.call("GetRecordStatus")["outputActive"]:
            o.call("SetProfileParameter", parameterCategory=sec, parameterName="RecRB", parameterValue="true"); reload_profile(o, m["name"]); done.append("replay buffer on")
        else: done.append("stop the stream, then press Fix again to turn on the replay buffer")
    cap = LIMIT.get(m["platform"])
    if cap and m["kbps"] > cap: set_bitrate(d, m, cap, o); done.append(f"main stream {cap} kbps")
    if not o or not plat.obs_running():
        p, cfg = aitum(); changed = False
        for pr in cfg.get("profiles", []):
            for x in pr.get("outputs", []):
                c = LIMIT.get(platform_of(x.get("stream_server"))); s = x.get("video_encoder_settings") or {}
                if c and x.get("advanced") and int(s.get("bitrate", 0)) > c:
                    s.update(bitrate=c, max_bitrate=c, keyint_sec=2); x["video_encoder_settings"] = s; changed = True; done.append(f"{x.get('name')} {c} kbps")
        if changed: json_write(p, cfg)
    elif any(x["own"] and LIMIT.get(x["platform"], 1e9) < x["kbps"] for x in extras(m["name"])):
        done.append("close OBS and press Fix again to lower the extra platforms")
    return "Done: bitrate adjusts by itself" + ("; " + ", ".join(done) if done else "")

def set_bitrate(d, m, kbps, o=None):
    if m["advanced"]:
        p = os.path.join(d, "streamEncoder.json"); e = json_read(p); e.update(bitrate=kbps, keyint_sec=2); e.setdefault("rate_control", "CBR"); json_write(p, e)
    elif o: o.call("SetProfileParameter", parameterCategory="SimpleOutput", parameterName="VBitrate", parameterValue=str(kbps))
    else: ini_set(os.path.join(d, "basic.ini"), {"SimpleOutput": {"VBitrate": str(kbps)}})

def set_quality(key, o=None):
    """Size, frames and bitrate for the main stream and the extra platforms of the open profile."""
    q = QUALITY.get(key)
    if not q: raise ValueError("Unknown quality")
    d = profile_dir()
    if not d: raise ValueError("No OBS profile found")
    m = main_settings(d)
    if o:
        if o.call("GetStreamStatus")["outputActive"] or o.call("GetRecordStatus")["outputActive"]: raise ValueError("Stop the stream or recording before you change quality")
        v = o.call("GetVideoSettings")
        o.call("SetVideoSettings", baseWidth=v["baseWidth"], baseHeight=v["baseHeight"], outputWidth=q["w"], outputHeight=q["h"], fpsNumerator=q["fps"], fpsDenominator=1)
    else:
        ini_set(os.path.join(d, "basic.ini"), {"Video": {"OutputCX": q["w"], "OutputCY": q["h"], "FPSType": 0, "FPSCommon": q["fps"]}})
    set_bitrate(d, m, min(q["kbps"], LIMIT.get(m["platform"], q["kbps"])), o)
    if not o or not plat.obs_running():
        p, cfg = aitum()
        for pr in cfg.get("profiles", []):
            if pr.get("name") != m["name"]: continue
            for x in pr.get("outputs", []):
                if x.get("advanced"):
                    c = min(q["kbps"], LIMIT.get(platform_of(x.get("stream_server")), q["kbps"]))
                    x.setdefault("video_encoder_settings", {}).update(bitrate=c, max_bitrate=c, keyint_sec=2)
        json_write(p, cfg)
    if o and m["advanced"]: reload_profile(o, m["name"])      # OBS reads the encoder file again
    return f"Quality set to {q['text']}"

def reload_profile(o, name):
    others = [p for p in o.call("GetProfileList")["profiles"] if p != name]
    if not others: return
    o.call("SetCurrentProfile", profileName=others[0]); time.sleep(1); o.call("SetCurrentProfile", profileName=name)

def tiktok(o, on=True):
    """TikTok LIVE Studio has no stream key: send it the vertical picture through the OBS Virtual Camera."""
    ask = lambda r: o.call("CallVendorRequest", vendorName="aitum-vertical-canvas", requestType=r, requestData={}).get("responseData", {})
    for _ in range(2):      # right after OBS opens, the first start can be undone: check, and try once more
        ask("start_virtual_camera" if on else "stop_virtual_camera")
        for _ in range(10):
            time.sleep(.5)
            if bool(ask("status").get("virtual_camera")) == on:
                return ("Vertical picture sent to the OBS Virtual Camera. In TikTok LIVE Studio: Add source, Video capture device, OBS Virtual Camera."
                        if on else "Vertical virtual camera stopped")
    raise ValueError("The vertical virtual camera did not start. Open the Vertical dock in OBS and press its camera button.")
