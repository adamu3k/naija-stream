"""vMix: the same graphics, scenes and buttons, inside vMix instead of OBS. Talks to the vMix Web Controller on this computer.
Only functions in vMix's Shortcut Function Reference are used. AddInput with "Browser|link" is not in that list, so when vMix does not add the page the panel shows how to add it by hand."""
import os, subprocess, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
import design
GFX, MUSIC = "Naija Graphics", "Naija Music"; U = f"http://127.0.0.1:{design.PORT}"
ROOM, STAGE = "Naija Room Screen", "Naija Stage Screen"      # the second screens: Bible and songs only, and the preacher's screen
MAIN = ("starting", "c_welcome", "c_live", "c_lyrics", "c_sermon", "c_versecam", "c_verse", "c_giving", "c_announce", "brb", "ending")      # the scenes ticked at first
class VmixError(Exception): pass

class Vmix:
    def __init__(self, port=8088, timeout=4): self.url = f"http://127.0.0.1:{int(port)}/api/"; self.t = timeout
    def _get(self, q=""):
        try:
            with urllib.request.urlopen(self.url + q, timeout=self.t) as r: return r.read()
        except urllib.error.HTTPError as e:
            raise VmixError("vMix asks for a password. In vMix: Settings, Web Controller, clear the password." if e.code in (401, 403) else "vMix did not accept that: " + e.read(200).decode(errors="replace").strip()) from None
        except OSError: raise ConnectionRefusedError("vMix is not open, or its Web Controller is off") from None
    def call(self, fn, **k): self._get("?" + urllib.parse.urlencode(dict(Function=fn, **{a: str(b) for a, b in k.items()}), quote_via=urllib.parse.quote))
    def state(self):
        """What vMix is doing now."""
        try: x = ET.fromstring(self._get())
        except ET.ParseError: raise VmixError("The answer did not come from vMix. Check the port.") from None
        if x.tag != "vmix": raise VmixError("The answer did not come from vMix. Check the port.")
        yes = lambda v: str(v or "").strip().lower() == "true"; num = lambda v, d=0.0: float(v) if str(v or "").replace(".", "", 1).replace("-", "", 1).replace("E", "", 1).isdigit() else d
        ins = [dict(key=i.get("key", ""), n=int(i.get("number", 0)), type=i.get("type", ""), title=i.get("title", ""), state=i.get("state", ""), sound=i.get("volume") is not None, muted=yes(i.get("muted")), volume=round(num(i.get("volume"), 100)), solo=yes(i.get("solo")),
                    level=max(num(i.get("meterF1")), num(i.get("meterF2"))), layers={int(o.get("index", 0)) + 1: o.get("key", "") for o in i.findall("overlay")}) for i in x.findall("inputs/input")]
        t = lambda n: (x.findtext(n) or "").strip(); m = x.find("audio/master"); m = m if m is not None else {}
        return dict(version=t("version"), edition=t("edition"), inputs=ins, preview=int(t("preview") or 0), active=int(t("active") or 0), recording=yes(t("recording")), live=yes(t("streaming")), ftb=yes(t("fadeToBlack")),
            overlays={int(o.get("number", 0)): int(o.text) if (o.text or "").strip().isdigit() else 0 for o in x.findall("overlays/overlay")}, master=dict(volume=round(num(m.get("volume"), 100)), muted=yes(m.get("muted")), level=max(num(m.get("meterF1")), num(m.get("meterF2")))))

SCENES = {k: (name, parts) for name, k, parts, _ in design.CHURCH}
title = lambda k: "Naija " + SCENES[k][0]
def link(k): return f"{U}/gfx.html?game=church&mix=1" if k == GFX else f"{U}/music.html" if k == MUSIC else f"{U}/screen?for=room" if k == ROOM else f"{U}/screen?for=stage" if k == STAGE else f"{U}/overlay.html?scene={k}&game=church"
def page(k): return title(k) + " page" if SCENES[k][1] else title(k)
def by(s, name): return next((i for i in s["inputs"] if i["title"] == name), None)
def ours(i): return i["title"].startswith("Naija ")

def add(v, value, name, secs=12):
    """Add an input and give it a name. Returns it, or None when vMix did not add it."""
    s = v.state(); have = by(s, name)
    if have: return have
    old = {i["key"] for i in s["inputs"]}; v.call("AddInput", Value=value); end = time.time() + secs
    while time.time() < end:
        new = next((i for i in v.state()["inputs"] if i["key"] not in old), None)
        if new:
            v.call("SetInputName", Input=new["key"], Value=name); end2 = time.time() + 4
            while time.time() < end2:
                if got := by(v.state(), name): return got
                time.sleep(.15)
            return new
        time.sleep(.25)
    return None

def setup(v, c, scenes, say=lambda t: None):
    """Add the live graphics, the music page and the chosen scenes, then place the cameras in them. Safe to run again: what is there stays."""
    missing = []; made = 0
    for name, k in [(GFX, GFX), (MUSIC, MUSIC)] + [(page(k), k) for k in scenes]:
        say("Adding " + name); got = add(v, "Browser|" + link(k), name, 12 if not missing else 3)
        if got: made += 1
        else: missing.append(dict(name=name, link=link(k)))
    for k in scenes:
        if SCENES[k][1] and by(v.state(), page(k)) and not add(v, "Colour|#000000", title(k)): missing.append(dict(name=title(k), link=""))
    cams(v, c, scenes); s = v.state(); g = by(s, GFX); ch = c["overlay"]
    if g and s["overlays"].get(ch) != g["n"]: v.call(f"OverlayInput{ch}In", Input=g["key"])
    if (m := by(s, MUSIC)) and m["muted"]: v.call("AudioOn", Input=m["key"])
    return made, missing

def cams(v, c, scenes=None):
    """Scenes with a camera are a black input with layers: camera 1, camera 2, then the page with a clear hole on top."""
    s = v.state()
    for k, (_, parts) in SCENES.items():
        base, pg = by(s, title(k)), by(s, page(k))
        if not parts or not base or not pg or scenes is not None and k not in scenes: continue
        for n, slot in ((1, "cam"), (2, "cam2")):
            cam = next((i for i in s["inputs"] if i["key"] == c["cams"].get(slot)), None)
            if slot in parts and cam:
                v.call("SetLayer", Input=base["key"], Value=f"{n},{cam['n']}"); v.call(f"SetLayer{n}Rectangle", Input=base["key"], Value=",".join(map(str, parts[slot]))); v.call("LayerOn", Input=base["key"], Value=n)
            elif base["layers"].get(n): v.call("LayerOff", Input=base["key"], Value=n)
        v.call("SetLayer", Input=base["key"], Value=f"3,{pg['n']}"); v.call("LayerOn", Input=base["key"], Value=3)

def show(v, name, fade=True):
    """Put an input on air by name, like pressing a scene."""
    i = by(v.state(), name) or by(v.state(), "Naija " + name)
    if not i: raise VmixError(f'"{name}" is not in vMix yet. Add it on the vMix page.')
    v.call("Fade", Input=i["key"], Duration=500) if fade else v.call("CutDirect", Input=i["key"]); return i["title"]

def status(v, c):
    """The same facts the pages show for OBS, taken from vMix."""
    s = v.state(); on = next((i for i in s["inputs"] if i["n"] == s["active"]), None); mic = next((i for i in s["inputs"] if i["key"] == c["cams"].get("mic")), None)
    scenes = [i["title"] for i in s["inputs"] if not i["title"].endswith(" page") and i["title"] not in (GFX, MUSIC, ROOM, STAGE)]
    return dict(open=True, mixer="vmix", collection="Church Service", collections=["Church Service"], profile="vMix " + s["version"], profiles=[], live=s["live"], timecode="", recording=s["recording"], replay=False, scene=on["title"] if on else "", vertical_live=False,
        platforms=[dict(name="Set in vMix, next to Stream", ready=True, main=True)], scenes=scenes, cameras=[], camera="", camera2=None, capture=None, window=False, sound={}, net=dict(cams={}, address="", ndi=False), mic_muted=mic["muted"] if mic else None, fps=0, cpu=0, dropped=0, lag=0, vmix=s)

def running():
    if os.name != "nt": return False
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq vMix64.exe", "/NH"], capture_output=True, text=True, errors="replace", creationflags=0x08000000); return "vmix64.exe" in r.stdout.lower()
def closed(): return dict(open=False, mixer="vmix", running=(r := running()), why="vMix is open, but its remote control is off. In vMix: Settings, Web Controller, tick Enabled." if r else "vMix is closed")
