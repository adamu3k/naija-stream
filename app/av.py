"""Sound inputs, network and NDI cameras, background music."""
import math, os, re, socket, threading, time, urllib.parse
import plat
from obsws import OBS, OBSError
MUSIC = os.path.join(plat.ROOT, "Music"); SOUND = (".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".wav", ".webm")
INPUTS = {"mic": "Mic", "mixer": "Mixer", "desktop": "Desktop Audio", "music": "Background Music"}
MONITOR = dict(off="OBS_MONITORING_TYPE_NONE", hear="OBS_MONITORING_TYPE_MONITOR_AND_OUTPUT", only="OBS_MONITORING_TYPE_MONITOR_ONLY")      # hear: you and the stream; only: you, not the stream
KIND = dict(voice=("Noise removal", "Compressor", "Limiter"), mixer=("Limiter",), raw=())      # filters that are on for each type of sound
MAX = 6      # cameras in one scene collection
PORT = {n: 9709 + n for n in range(1, MAX + 1)}      # phone cameras: 9710 for camera 1, 9711 for camera 2 ...
PHONE = "phone"      # this computer waits for the camera app to connect

# ---- sound ----
def names(o): return {i["inputName"] for i in o.call("GetInputList")["inputs"]}
def sound(o, conf):
    """Everything the Sound part of the panel shows."""
    have = names(o); out = {}
    for k, n in INPUTS.items():
        if n not in have: continue
        try: items = o.call("GetInputPropertiesListPropertyItems", inputName=n, propertyName="device_id")["propertyItems"] if k != "music" else []
        except OBSError: items = []
        try: mon = {v: k2 for k2, v in MONITOR.items()}.get(o.call("GetInputAudioMonitorType", inputName=n)["monitorType"], "off")
        except OBSError: mon = "off"
        v = o.call("GetInputVolume", inputName=n)
        out[k] = dict(id=o.call("GetInputSettings", inputName=n)["inputSettings"].get("device_id", "default"), muted=o.call("GetInputMute", inputName=n)["inputMuted"],
            volume=round(100 * v["inputVolumeMul"] ** (1 / 3)) if v["inputVolumeMul"] else 0, offset=o.call("GetInputAudioSyncOffset", inputName=n)["inputAudioSyncOffset"],
            kind=conf["devices"].get(k, {}).get("kind", "voice" if k == "mic" else "mixer"), monitor=mon, devices=[dict(id=i["itemValue"], name=i["itemName"]) for i in items])
    return out

def set_sound(o, k, d):
    n = INPUTS[k]
    if "id" in d: o.call("SetInputSettings", inputName=n, inputSettings=dict(device_id=d["id"]))
    if "muted" in d: o.call("SetInputMute", inputName=n, inputMuted=bool(d["muted"]))
    if "volume" in d: o.call("SetInputVolume", inputName=n, inputVolumeMul=(max(0, min(100, int(d["volume"]))) / 100) ** 3)
    if d.get("monitor") in MONITOR: o.call("SetInputAudioMonitorType", inputName=n, monitorType=MONITOR[d["monitor"]])
    if "offset" in d: o.call("SetInputAudioSyncOffset", inputName=n, inputAudioSyncOffset=max(-950, min(5000, int(d["offset"]))))
    if d.get("kind") in KIND and k not in ("desktop", "music"):
        for f in o.call("GetSourceFilterList", sourceName=n)["filters"]:
            if f["filterName"] in KIND["voice"]: o.call("SetSourceFilterEnabled", sourceName=n, filterName=f["filterName"], filterEnabled=f["filterName"] in KIND[d["kind"]])

class Meter:
    """Sound levels from OBS. Runs only while a page is looking."""
    def __init__(self): self.v = {}; self.seen = 0; self.on = False; self.lock = threading.Lock()
    def read(self):
        self.seen = time.time()
        with self.lock:
            if not self.on: self.on = True; threading.Thread(target=self.run, daemon=True).start()
        return self.v
    def run(self):
        o = None
        try:
            o = OBS(5, 1 << 16)
            while time.time() - self.seen < 5:
                m = o._recv()
                if m["op"] == 5 and m["d"]["eventType"] == "InputVolumeMeters":
                    self.v = {i["inputName"]: round(max((c[1] for c in i["inputLevelsMul"]), default=0), 4) for i in m["d"]["eventData"]["inputs"]}
        except (OSError, OBSError, KeyError, ValueError): pass
        finally:
            if o: o.close()
            with self.lock: self.on = False; self.v = {}

# ---- cameras ----
def address():
    """This computer's address on the home network. Nothing is sent."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("192.0.2.1", 9)); return s.getsockname()[0]
    except OSError: return ""
    finally: s.close()

def net_input(slot, link, secret=""):
    if link == PHONE: u = f"srt://0.0.0.0:{PORT[slot]}?mode=listener&latency=200000"
    else:
        p = urllib.parse.urlparse(link.strip())
        if p.scheme not in ("srt", "rtsp", "rtsps", "rtmp", "rtmps", "http", "https", "udp", "tcp") or not p.hostname and p.scheme != "udp": raise ValueError("Use a link that starts with srt://, rtsp://, rtmp:// or http://")
        u = link.strip()
    if secret and u.startswith("srt:"):
        if not 10 <= len(secret) <= 79: raise ValueError("The SRT password needs 10 to 79 letters or numbers")
        u += ("&" if "?" in u else "?") + "passphrase=" + urllib.parse.quote(secret) + "&pbkeylen=16"
    return u

def has_ndi(o): return "ndi_source" in o.call("GetInputKindList")["inputKinds"]
def ndi_names(o, slot):
    n = ndi_make(o, slot, False)
    return [dict(id=i["itemValue"], name=i["itemName"]) for i in o.call("GetInputPropertiesListPropertyItems", inputName=n, propertyName="ndi_source_name")["propertyItems"] if i["itemValue"]]
def tail(slot): return "" if slot == 1 else f" {slot}"
def fill(o, scene, i): o.call("SetSceneItemTransform", sceneName=scene, sceneItemId=i, sceneItemTransform=dict(positionX=0, positionY=0, boundsType="OBS_BOUNDS_SCALE_OUTER", boundsWidth=1920, boundsHeight=1080, boundsAlignment=0, cropToBounds=True))
def ndi_make(o, slot, on=True):
    if not has_ndi(o): raise ValueError("NDI is not installed yet. See the guide: README, NDI.")
    n, scene = "NDI Camera" + tail(slot), f"[Camera{tail(slot)}]"
    if n not in names(o):
        fill(o, scene, o.call("CreateInput", sceneName=scene, inputName=n, inputKind="ndi_source", inputSettings=dict(ndi_source_name="", latency=1), sceneItemEnabled=on)["sceneItemId"])
        o.call("SetInputMute", inputName=n, inputMuted=True)
    return n

def set_camera(o, slot, d):
    """d: type usb, net or ndi; id, link, secret, sound."""
    scene = f"[Camera{tail(slot)}]"; t = d.get("type", "usb"); src = {"usb": "Webcam", "net": "Network Camera", "ndi": "NDI Camera"}[t] + tail(slot)
    if t == "usb": o.call("SetInputSettings", inputName=src, inputSettings={plat.CAMKEY: d.get("id", "")})
    if t == "net": o.call("SetInputSettings", inputName=src, inputSettings=dict(is_local_file=False, input=net_input(slot, d.get("link") or PHONE, d.get("secret", ""))))
    if t == "ndi": ndi_make(o, slot); o.call("SetInputSettings", inputName=src, inputSettings=dict(ndi_source_name=d.get("id", "")))
    if t != "net" and "Network Camera" + tail(slot) in names(o): o.call("SetInputSettings", inputName="Network Camera" + tail(slot), inputSettings=dict(input=""))      # stop waiting for a phone
    for i in o.call("GetSceneItemList", sceneName=scene)["sceneItems"]:
        n = i["sourceName"]
        if n.startswith(("Webcam", "Network Camera", "NDI Camera")): o.call("SetSceneItemEnabled", sceneName=scene, sceneItemId=i["sceneItemId"], sceneItemEnabled=n == src)
    if t != "usb": o.call("SetInputMute", inputName=src, inputMuted=not d.get("sound"))

# ---- more cameras: made in the open scene collection, so nothing has to be rebuilt ----
GRID, GRID_BG = "All Cameras", "All Cameras Background"
KEYS = ("positionX", "positionY", "rotation", "scaleX", "scaleY", "alignment", "boundsType", "boundsAlignment", "boundsWidth", "boundsHeight", "cropLeft", "cropRight", "cropTop", "cropBottom", "cropToBounds")
def slots(o):
    have = names(o); return [n for n in range(1, MAX + 1) if "Webcam" + tail(n) in have]
def added(o, n): return f"No camera {n} yet" in names(o)      # made here, so it can be removed again
def scene_names(o): return [s["sceneName"] for s in reversed(o.call("GetSceneList")["scenes"])]
def items(o, scene): return sorted(o.call("GetSceneItemList", sceneName=scene)["sceneItems"], key=lambda x: x["sceneItemIndex"])
def place(o, scene, i, t):
    t = {k: v for k, v in t.items() if k in KEYS and not (k in ("boundsWidth", "boundsHeight") and v < 1)}
    o.call("SetSceneItemTransform", sceneName=scene, sceneItemId=i, sceneItemTransform=t)
def base_scene(o):
    """The first scene that shows camera 1 on the whole screen. New camera scenes are copies of it."""
    for s in scene_names(o):
        if s.startswith("[") or s == GRID: continue
        for it in items(o, s):
            t = it["sceneItemTransform"]; w = t["boundsWidth"] if t["boundsType"] != "OBS_BOUNDS_NONE" else t["width"]
            if it["sourceName"] == "[Camera]" and w >= 1900 and t["positionX"] <= 10 and t["positionY"] <= 10: return s
def add_camera(o):
    """Camera 2, 3 ... up to MAX: its own camera scene to choose a webcam, phone, network or NDI camera, and a scene that shows it."""
    have = names(o)
    if "Webcam" not in have: raise ValueError("This scene collection has no camera")
    n = next((k for k in range(2, MAX + 1) if "Webcam" + tail(k) not in have), None)
    if not n: raise ValueError(f"{MAX} cameras is the most")
    h, sc = f"[Camera{tail(n)}]", scene_names(o)
    if h not in sc: o.call("CreateScene", sceneName=h)
    fill(o, h, o.call("CreateInput", sceneName=h, inputName=f"No camera {n} yet", inputKind="color_source_v3", inputSettings=dict(width=1920, height=1080, color=0xFF50213A))["sceneItemId"])
    fill(o, h, o.call("CreateInput", sceneName=h, inputName="Webcam" + tail(n), inputKind=plat.WEBCAM, inputSettings={plat.CAMKEY: ""} if plat.ASK else dict(device_id="", buffering=False))["sceneItemId"])
    net = dict(is_local_file=False, input="", input_format="", reconnect_delay_sec=3, buffering_mb=1, hw_decode=not plat.WIN, restart_on_activate=False, clear_on_media_end=True)
    fill(o, h, o.call("CreateInput", sceneName=h, inputName="Network Camera" + tail(n), inputKind="ffmpeg_source", inputSettings=net, sceneItemEnabled=False)["sceneItemId"])
    o.call("SetInputMute", inputName="Network Camera" + tail(n), inputMuted=True)
    for a, b in (("Webcam", "Webcam"), ("Network Camera", "Network Camera")):      # same sound tracks as camera 1
        try: o.call("SetInputAudioTracks", inputName=b + tail(n), inputAudioTracks=o.call("GetInputAudioTracks", inputName=a)["inputAudioTracks"])
        except OBSError: pass
    name, b = f"Camera {n}", base_scene(o)
    if name not in sc:
        o.call("CreateScene", sceneName=name)
        for it in items(o, b) if b else []:
            if it.get("isGroup"): continue
            if it["sourceName"] == "[Camera]": i = o.call("CreateSceneItem", sceneName=name, sourceName=h, sceneItemEnabled=it["sceneItemEnabled"])["sceneItemId"]
            else: i = o.call("DuplicateSceneItem", sceneName=b, sceneItemId=it["sceneItemId"], destinationSceneName=name)["sceneItemId"]
            place(o, name, i, it["sceneItemTransform"])
            if it.get("sceneItemLocked"): o.call("SetSceneItemLocked", sceneName=name, sceneItemId=i, sceneItemLocked=True)
        if not b: fill(o, name, o.call("CreateSceneItem", sceneName=name, sourceName=h)["sceneItemId"])
    grid(o); return n
def remove_camera(o, n):
    if not added(o, n): raise ValueError(f"Camera {n} came with the scenes and stays")
    if o.call("GetCurrentProgramScene")["sceneName"] in (f"Camera {n}", GRID): raise ValueError("Switch to another scene first")
    sc, left = scene_names(o), [k for k in slots(o) if k != n]      # OBS lists a removed input for a moment longer
    for s in (f"Camera {n}", f"[Camera{tail(n)}]"):
        if s in sc: o.call("RemoveScene", sceneName=s)
    for i in ("Webcam", "Network Camera", "NDI Camera", "No camera {} yet"):
        i = i.format(n) if "{}" in i else i + tail(n)
        if i in names(o): o.call("RemoveInput", inputName=i)
    grid(o, left)
def grid(o, cams=None):
    """All Cameras: every camera side by side, with the live graphics on top. Only with three cameras or more."""
    sc = scene_names(o); cams = [n for n in (cams or slots(o)) if f"[Camera{tail(n)}]" in sc]
    if len(cams) < 3:
        if GRID in sc and o.call("GetCurrentProgramScene")["sceneName"] != GRID:
            if GRID_BG in names(o): o.call("RemoveInput", inputName=GRID_BG)
            o.call("RemoveScene", sceneName=GRID)
        return
    if GRID not in sc:
        o.call("CreateScene", sceneName=GRID)
        if GRID_BG in names(o): fill(o, GRID, o.call("CreateSceneItem", sceneName=GRID, sourceName=GRID_BG)["sceneItemId"])
        else: fill(o, GRID, o.call("CreateInput", sceneName=GRID, inputName=GRID_BG, inputKind="color_source_v3", inputSettings=dict(width=1920, height=1080, color=0xFF000000))["sceneItemId"])
        b = base_scene(o)
        for it in items(o, b) if b else []:
            if it["sourceName"].startswith("Live Graphics") or it["sourceName"] == "[Alerts]":
                i = o.call("DuplicateSceneItem", sceneName=b, sceneItemId=it["sceneItemId"], destinationSceneName=GRID)["sceneItemId"]; place(o, GRID, i, it["sceneItemTransform"])
                o.call("SetSceneItemLocked", sceneName=GRID, sceneItemId=i, sceneItemLocked=True)
    for it in items(o, GRID):
        if it["sourceName"].startswith("[Camera"): o.call("RemoveSceneItem", sceneName=GRID, sceneItemId=it["sceneItemId"])
    cols = 2 if len(cams) <= 4 else 3; rows = -(-len(cams) // cols); g = 16; w = (1920 - g * (cols + 1)) / cols; h = w * 9 / 16; top = (1080 - rows * h - (rows - 1) * g) / 2
    for k, n in enumerate(cams):
        r, c = divmod(k, cols); left = (1920 - min(cols, len(cams) - r * cols) * (w + g) + g) / 2      # a short last row is centred
        i = o.call("CreateSceneItem", sceneName=GRID, sourceName=f"[Camera{tail(n)}]")["sceneItemId"]
        o.call("SetSceneItemTransform", sceneName=GRID, sceneItemId=i, sceneItemTransform=dict(positionX=left + c * (w + g), positionY=top + r * (h + g), alignment=5, boundsType="OBS_BOUNDS_SCALE_OUTER", boundsWidth=w, boundsHeight=h, boundsAlignment=0, cropToBounds=True))
        o.call("SetSceneItemIndex", sceneName=GRID, sceneItemId=i, sceneItemIndex=1 + k)

def camera_state(o, slot):
    n = "Network Camera" + tail(slot)
    try: return o.call("GetMediaInputStatus", inputName=n)["mediaState"] == "OBS_MEDIA_STATE_PLAYING"
    except OBSError: return False

def first_camera(o):
    """Nothing chosen yet: use the first real camera on this computer."""
    if o.call("GetInputSettings", inputName="Webcam")["inputSettings"].get(plat.CAMKEY): return
    try: items = o.call("GetInputPropertiesListPropertyItems", inputName="Webcam", propertyName=plat.CAMKEY)["propertyItems"]
    except OBSError: return
    for i in items:
        if i["itemValue"] and i.get("itemEnabled", True) and not re.search(r"virtual|loopback|capture|game|elgato|hdmi", i["itemName"], re.I):
            return o.call("SetInputSettings", inputName="Webcam", inputSettings={plat.CAMKEY: i["itemValue"]})

def apply(o, dev, duck=True):
    """Put the cameras and sound you chose into the scenes that are open now."""
    have = names(o); done = []
    if "Background Music" in have:
        try: o.call("SetSourceFilterEnabled", sourceName="Background Music", filterName="Turn down while talking", filterEnabled=duck)
        except OBSError: pass
    for k in INPUTS:
        if dev.get(k) and INPUTS[k] in have: set_sound(o, k, dev[k]); done.append(k)
    c = dev.get("cam1") or {}
    if c.get("type", "usb") == "usb" and not c.get("id") and "Webcam" in have: first_camera(o)
    for slot in range(1, MAX + 1):
        d = dev.get(f"cam{slot}")
        if d and "Webcam" + tail(slot) in have:
            try: set_camera(o, slot, d); done.append(f"cam{slot}")
            except (OBSError, ValueError): pass      # for example NDI was removed
    return done

# ---- music ----
def songs():
    try: return sorted((f for f in os.listdir(MUSIC) if f.lower().endswith(SOUND) and not f.startswith(".")), key=str.lower)
    except OSError: return []
def music_path(name):
    f = os.path.join(MUSIC, os.path.basename(name))
    return f if os.path.isfile(f) and f.lower().endswith(SOUND) else None
def safe_name(n):
    n = re.sub(r"[^\w .,'&()\-]", "", os.path.basename(n.replace("\\", "/"))).strip(" .")
    if not n.lower().endswith(SOUND): raise ValueError("Use an MP3, M4A, OGG, FLAC or WAV file")
    return n[:140] if len(n) < 140 else n[:130] + os.path.splitext(n)[1]
