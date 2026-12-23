"""The second screens, the clock, typed words and text sizes, on a throwaway copy. Run: python tests/test_screen.py"""
import http.client, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
for d in ("app", "overlays"): shutil.copytree(os.path.join(HERE, "..", d), os.path.join(TMP, d), ignore=shutil.ignore_patterns("__pycache__", "mine"))
json.dump(dict(studio=dict(text=dict(scale=100, other=130))), open(os.path.join(TMP, "settings.json"), "w"))      # an older settings file
sys.path.insert(0, os.path.join(TMP, "app"))
import design, remote, server, vmix
bad = 0
def check(name, ok, more=""):
    global bad
    print("PASS" if ok else "FAIL", name, more if not ok else "", flush=True); bad += not ok
def free():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]
design.PORT, remote.PORT = free(), free(); remote.BIND = "127.0.0.1"; remote.firewall = lambda: None
main = server.ThreadingHTTPServer(("127.0.0.1", design.PORT), server.H); main.daemon_threads = True; threading.Thread(target=main.serve_forever, daemon=True).start()
def req(port, path, body=None, cookie=""):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10); head = {"X-Naija": "1", **({"Cookie": cookie} if cookie else {})}
    c.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body), head); r = c.getresponse(); b = r.read(); c.close()
    try: b = json.loads(b)
    except ValueError: pass
    return r.status, b, r.getheader("Set-Cookie") or "", r.getheader("Location"), r.getheader("Content-Type") or ""
here = lambda p, b=None: req(design.PORT, p, b); there = lambda p, b=None, cookie="": req(remote.PORT, p, b, cookie)
C, L = server.conf, server.live

# ---- settings ----
t = C["studio"]["text"]
check("old 'notes and the rest' size carried over", t["notes"] == t["quote"] == t["announce"] == t["card"] == 130 and t["ticker"] == 100 and t["screen"] == t["stage"] == t["clock"] == 100)
check("screen and clock settings exist", C["studio"]["screen"]["follow"] is True and C["studio"]["clock"]["pos"] == "tl" and "view" in C["remote"])
check("settings keep a changed screen setting", here("/api/settings", dict(studio=dict(screen={**C["studio"]["screen"], "bg": "black"})))[0] == 200 and C["studio"]["screen"]["bg"] == "black")

# ---- the room screen follows the stream, or shows things on its own ----
v = dict(ref="John 3:16", text="For God so loved the world", version="KJV")
r = here("/api/screen", dict(cmd="show", el="verse", data=v))
check("show on the screen only", r[0] == 200 and L["screen"]["item"]["el"] == "verse" and "verse" not in L["on"], r)
here("/api/studio", dict(cmd="show", el="lyrics"))
check("something new on the stream takes the screen back", L["screen"]["item"] is None and "lyrics" in L["on"])
C["studio"]["screen"]["follow"] = False; here("/api/screen", dict(cmd="show", el="verse", data=v)); here("/api/studio", dict(cmd="show", el="notes", data=dict(title="A", lines="b")))
check("not following: the screen keeps its own verse", L["screen"]["item"] and L["screen"]["item"]["el"] == "verse"); C["studio"]["screen"]["follow"] = True
here("/api/screen", dict(cmd="hide")); check("back to the stream", L["screen"]["item"] is None)
check("unknown graphic refused", here("/api/screen", dict(cmd="show", el="giving", data={}))[0] == 409)
here("/api/screen", dict(cmd="black", on=True)); check("black screen", L["screen"]["black"] is True); here("/api/screen", dict(cmd="black", on=False))
here("/api/screen", dict(cmd="msg", text="  Five   minutes left ")); check("message for the preacher", L["screen"]["msg"] == "Five minutes left")
check("long message cut", here("/api/screen", dict(cmd="msg", text="x" * 999))[0] == 200 and len(L["screen"]["msg"]) == 300); here("/api/screen", dict(cmd="msg", text=""))

# ---- the timer ----
here("/api/screen", dict(cmd="timer", act="set", mins=10)); T = L["screen"]["timer"]
check("timer set", not T["run"] and T["left"] == 600 and C["studio"]["screen"]["mins"] == 10)
here("/api/screen", dict(cmd="timer", act="start")); check("timer runs", T["run"] and 598 < T["end"] - time.time() <= 600)
here("/api/screen", dict(cmd="timer", act="add", secs=60)); check("a minute more", 658 < T["end"] - time.time() <= 660)
here("/api/screen", dict(cmd="timer", act="pause")); check("paused keeps the time", not T["run"] and 658 < T["left"] <= 660)
T["left"] = -75; check("over time in the vMix feed", server.feed()["timer"] == "-1:15" and "stage_message" in server.feed())
here("/api/screen", dict(cmd="timer", act="set", mins=30))

# ---- typed words, songs and verses to the screen only ----
here("/api/studio", dict(cmd="clear")); on_before = dict(L["on"])
r = here("/api/own", dict(cmd="show", to="screen", verse=dict(ref="John 3:16", text="Part one\n\nPart two", version="Paraphrase")))
check("typed words to the screen only", r[0] == 200 and L["screen"]["item"]["data"]["version"] == "Paraphrase" and L["on"] == on_before, r)
here("/api/own", dict(cmd="save", verse=dict(ref="Rom 8:28", text="Line one\n\n\nLine two   here", version="My words")))
check("saved words keep their parts", C["studio"]["own"][0]["text"] == "Line one\n\nLine two here")
r = here("/api/listen", dict(cmd="verse", to="screen", verse=dict(book="John", chapter=3, verse=16), v="kjv"))
check("a found verse to the screen only", r[0] == 200 and L["screen"]["item"]["el"] == "verse" and "verse" not in L["on"] and "16" in L["screen"]["item"]["data"]["ref"], r)
here("/api/screen", dict(cmd="show", el="lyrics")); it = L["screen"]["item"]
check("song to the screen only", it["el"] == "lyrics" and it["data"]["song"] and "verse" not in L["on"])
here("/api/studio", dict(cmd="slide", to=1)); check("next slide reaches the screen", L["screen"]["item"]["data"]["text"] == server.song_slide()["text"])
r = here("/api/song/add", dict(title="Quick", text="One\n\nTwo", show=True, to="screen")); check("save and show on the screen only", r[0] == 200 and "lyrics" not in L["on"] and L["screen"]["item"]["el"] == "lyrics")

# ---- words that are not saved, the clock, clear ----
here("/api/studio", dict(cmd="show", el="lyrics", data=dict(text="Hallelujah\nAmen", quick=True)))
check("typed song words without saving", L["on"]["lyrics"] == dict(text="Hallelujah\nAmen", style=C["studio"]["song"]["style"], quick=True))
here("/api/studio", dict(cmd="slide", to=0)); check("a slide change leaves typed words up", L["on"]["lyrics"].get("quick"))
here("/api/studio", dict(cmd="show", el="clock", data=dict(pos="mark", h24=True))); here("/api/studio", dict(cmd="clear"))
check("the clock stays when you clear", L["on"].get("clock", {}).get("pos") == "mark" and "lyrics" not in L["on"]); here("/api/studio", dict(cmd="hide", el="clock"))
check("server time for clocks", abs(server.public()["now"] - time.time()) < 5)

# ---- pages ----
check("pages", all(here(p)[0] == 200 for p in ("/screen", "/screen?for=stage", "/help", "/screen.html")) and "markdown" in here("/guide.md")[4])

# ---- screen links for TVs and other computers: they may look, never press ----
here("/api/remote", dict(cmd="on")); R = C["remote"]
r = there(f"/s/{R['view']}/stage"); ck = r[2].split(";")[0]
check("screen link", r[0] == 302 and r[3] == "/screen?for=stage" and ck.startswith("naija_screen=") and "HttpOnly" in r[2], r[:4])
check("a screen sees the screen", all(there(p, cookie=ck)[0] == 200 for p in ("/screen", "/base.css", "/common.js", "/fonts/Urbanist.ttf")))
check("a screen cannot list slides or videos", there("/api/decks", cookie=ck)[0] == 401 and there("/api/videos", cookie=ck)[0] == 401)
check("a screen cannot press or read settings", there("/api/studio", dict(cmd="clear"), ck)[0] == 401 and all(there(p, cookie=ck)[0] == 401 for p in ("/api/settings", "/api/status", "/dock", "/panel", "/api/screen/out", "/gfx.html")))
check("a wrong screen link opens nothing", there("/s/wrong/room")[0] == 401 and there("/screen", cookie="naija_screen=wrong")[0] == 401)
info = here("/api/screen/out")[1]; check("links in Stream control", info["phones"] and info["links"] and R["view"] in info["links"][0]["room"])
old = R["view"]; here("/api/remote", dict(cmd="newview"))
check("new screen links stop the old ones", R["view"] != old and there("/screen", cookie=ck)[0] == 401)
here("/api/remote", dict(cmd="off"))
try: there("/s/" + R["view"] + "/room"); check("off: the door is closed", False)
except OSError: check("off: the door is closed", True)
check("off: a screen link is not valid", not remote.viewer(R, key=R["view"]))

# ---- slides ----
def raw(path, body, port=None, cookie="", rng=""):
    c = http.client.HTTPConnection("127.0.0.1", port or design.PORT, timeout=10); h = {"X-Naija": "1", **({"Cookie": cookie} if cookie else {}), **({"Range": rng} if rng else {})}
    c.request("POST" if body is not None else "GET", path, body, h); r = c.getresponse(); b = r.read(); c.close(); return r.status, b, r.getheader("Content-Type") or ""
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
for i in (1, 2, 3): raw(f"/api/decks/add?deck=Sunday%20talk&page={i}{'&new=1' if i == 1 else ''}{'&last=1' if i == 3 else ''}", PNG)
check("slides added", server.decks()[0] == dict(name="Sunday talk", pages=["001.png", "002.png", "003.png"]) and here("/api/decks")[1]["decks"][0]["name"] == "Sunday talk")
check("not a picture refused", raw("/api/decks/add?deck=x&page=1", b"%PDF-1.7 hello")[0] == 400)
check("odd deck names are made safe", raw("/api/decks/add?deck=..%2F..%2Fevil&page=1", PNG)[0] == 200 and not os.path.exists(os.path.join(TMP, "evil")) and server.deck_name("../../evil") == "evil")
here("/api/deck", dict(cmd="remove", deck="evil"))
r = here("/api/deck", dict(cmd="show", deck="Sunday talk", i=0)); dk = L["on"].get("deck", {})
check("show a slide", r[0] == 200 and dk.get("file") == "001.png" and dk.get("n") == 3 and dk.get("next") == "002.png", r)
here("/api/deck", dict(cmd="step", by=1)); check("next slide", L["on"]["deck"]["i"] == 1 and C["studio"]["deck"]["i"] == 1)
here("/api/deck", dict(cmd="step", by=1)); check("no slide after the last", here("/api/deck", dict(cmd="step", by=1))[0] == 409 and L["on"]["deck"]["i"] == 2)
check("slide pictures served", raw("/deck/Sunday%20talk/002.png", None)[0] == 200 and raw("/deck/..%2Fsettings.json/x", None)[0] == 404)
here("/api/deck", dict(cmd="show", deck="Sunday talk", i=0, to="screen")); check("a slide on the second screen only", L["screen"]["item"]["el"] == "deck" and L["on"]["deck"]["i"] == 2)
check("slides stay up with a verse or a name", here("/api/studio", dict(cmd="show", el="verse", data=v))[0] == 200 and "deck" in L["on"])
here("/api/studio", dict(cmd="clear")); check("clear takes slides off", "deck" not in L["on"])

# ---- pictures and video ----
os.makedirs(server.LIB, exist_ok=True); open(os.path.join(server.LIB, "flyer.png"), "wb").write(PNG)
r = raw("/api/videos/add?name=..%2Ftestimony.MP4", b"\x00\x00\x00\x18ftypmp42" + b"1" * 5000); check("video added", r[0] == 200 and [x["name"] for x in server.videos()] == ["testimony.mp4"], r[:2])
r = raw("/vid/testimony.mp4", None, rng="bytes=0-99"); check("video plays in parts", r[0] == 206 and len(r[1]) == 100 and r[2] == "video/mp4", r[0])
here("/api/studio", dict(cmd="show", el="verse", data=v)); here("/api/studio", dict(cmd="show", el="media", data=dict(kind="video", file="testimony.mp4", layout="pip", pos="br", size=30, n=7)))
check("video picture-in-picture with a name", L["on"]["media"]["layout"] == "pip" and "verse" in L["on"])
check("missing file refused", here("/api/studio", dict(cmd="show", el="media", data=dict(kind="video", file="nope.mp4")))[0] == 409 and here("/api/studio", dict(cmd="show", el="media", data=dict(kind="picture", file="../settings.json")))[0] == 409)
here("/api/studio", dict(cmd="hide", el="media", n=6)); check("an old video ending does not hide the new one", "media" in L["on"])
here("/api/studio", dict(cmd="hide", el="media", n=7)); check("the video hides when it ends", "media" not in L["on"])
here("/api/studio", dict(cmd="show", el="media", data=dict(kind="picture", file="flyer.png", layout="lower", caption="Youth week"))); here("/api/studio", dict(cmd="clear"))
check("clear takes the picture off", "media" not in L["on"])
r = here("/api/screen", dict(cmd="show", el="media", data=dict(kind="picture", file="flyer.png", layout="full"))); check("a picture on the second screen only", r[0] == 200 and L["screen"]["item"]["el"] == "media")
here("/api/videos/remove", dict(name="testimony.mp4")); check("video removed", server.videos() == [])

# ---- clear the second screen ----
here("/api/studio", dict(cmd="show", el="verse", data=v)); here("/api/screen", dict(cmd="clear"))
check("second screen cleared, the stream keeps its verse", L["screen"]["empty"] and L["screen"]["item"] is None and "verse" in L["on"])
here("/api/studio", dict(cmd="show", el="lyrics")); check("the next thing comes back on the screen", not L["screen"]["empty"])
here("/api/screen", dict(cmd="clear")); here("/api/screen", dict(cmd="show", el="verse", data=v)); check("or something sent to it", not L["screen"]["empty"])
check("PDF reader served", raw("/pdf/pdf.mjs", None)[2].startswith("text/javascript") and raw("/pdf/pdf.worker.mjs", None)[0] == 200)

# ---- OBS: projector, NDI, other screen (a pretend OBS) ----
class Fake:
    def __init__(s): s.scenes = []; s.inputs = {}; s.items = {}; s.filters = {}; s.log = []; s.kinds = ["ndi_source"]
    def close(s): pass
    def call(s, req, **k):
        s.log.append((req, k))
        if req == "GetSceneList": return dict(scenes=[dict(sceneName=n) for n in s.scenes])
        if req == "CreateScene": s.scenes.append(k["sceneName"]); s.items[k["sceneName"]] = []; return {}
        if req == "GetInputList": return dict(inputs=[dict(inputName=n) for n in s.inputs])
        if req == "CreateInput": s.inputs[k["inputName"]] = dict(k["inputSettings"]); s.items[k["sceneName"]].append(k["inputName"]); return dict(sceneItemId=len(s.log))
        if req == "GetInputSettings": return dict(inputSettings=s.inputs[k["inputName"]])
        if req == "SetInputSettings": s.inputs[k["inputName"]].update(k["inputSettings"]); return {}
        if req == "GetSceneItemList": return dict(sceneItems=[dict(sourceName=n) for n in s.items[k["sceneName"]]])
        if req == "GetSourceFilterKindList": return dict(sourceFilterKinds=["ndi_filter"])
        if req == "GetInputKindList": return dict(inputKinds=s.kinds)
        if req == "GetSourceFilter":
            if (k["sourceName"], k["filterName"]) not in s.filters: raise server.OBSError("No filter")
            return {}
        if req == "CreateSourceFilter": s.filters[(k["sourceName"], k["filterName"])] = k["filterSettings"]; return {}
        if req == "RemoveSourceFilter": s.filters.pop((k["sourceName"], k["filterName"]), None); return {}
        if req == "GetMonitorList": return dict(monitors=[dict(monitorIndex=0, monitorName="Main", monitorWidth=1920, monitorHeight=1080), dict(monitorIndex=1, monitorName="Projector", monitorWidth=1280, monitorHeight=720)])
        if req == "GetSceneItemId": return dict(sceneItemId=1)
        if req == "GetInputPropertiesListPropertyItems": return dict(propertyItems=[dict(itemName="LAPTOP (Bible)", itemValue="LAPTOP (Bible)")])
        return {}
F = Fake(); server.OBS = lambda: F
r = here("/api/screen/out", dict(cmd="projector", which="room", monitor=1))
check("projector on the second monitor", r[0] == 200 and ("OpenSourceProjector", dict(sourceName="[Screen] Room", monitorIndex=1)) in F.log and "[Screen] Stage" in F.scenes, r)
check("screen pages point at the room and stage", F.inputs["Room Screen Page"]["url"].endswith("/screen?for=room") and F.inputs["Stage Screen Page"]["url"].endswith("/screen?for=stage"))
n = len([x for x in F.log if x[0] == "CreateInput"]); here("/api/screen/out", dict(cmd="projector", which="stage", monitor=-1))
check("scenes made once", len([x for x in F.log if x[0] == "CreateInput"]) == n and ("OpenSourceProjector", dict(sourceName="[Screen] Stage", monitorIndex=-1)) in F.log)
here("/api/screen/out", dict(cmd="ndi", which="room", on=True)); check("NDI on", F.filters.get(("[Screen] Room", "NDI output")) == dict(ndi_filter_ndiname="Naija Room Screen"))
i = here("/api/screen/out")[1]; check("status: monitors and NDI", i["open"] and len(i["monitors"]) == 2 and i["ndi"] and i["ndi_on"] == dict(room=True, stage=False) and i["made"], i)
here("/api/screen/out", dict(cmd="ndi", which="room", on=False)); check("NDI off", ("[Screen] Room", "NDI output") not in F.filters)
check("other screen needs a real link", here("/api/screen/out", dict(cmd="other", kind="web", link="javascript:alert(1)"))[0] == 409)
r = here("/api/screen/out", dict(cmd="other", kind="web", link="http://192.168.1.20:7789/s/abc/room"))
check("other screen from a link", r[0] == 200 and F.inputs["Other Screen Page"]["url"] == "http://192.168.1.20:7789/s/abc/room" and "Other Screen" in F.scenes and C["studio"]["screen"]["other"].startswith("http://192.168.1.20"), r)
r = here("/api/screen/out", dict(cmd="other", kind="ndi", link="")); check("NDI sources listed", r[1]["ok"] == [dict(id="LAPTOP (Bible)", name="LAPTOP (Bible)")], r)
here("/api/screen/out", dict(cmd="other", kind="ndi", link="LAPTOP (Bible)")); check("other screen from NDI", F.inputs["Other Screen NDI"]["ndi_source_name"] == "LAPTOP (Bible)")

# ---- vMix (a pretend vMix) ----
class FV:
    def __init__(s): s.ins = [dict(key="k1", n=1, title="Naija Room Screen", type="Browser")]; s.calls = []
    def state(s): return dict(inputs=s.ins)
    def call(s, fn, **k): s.calls.append((fn, k))
V = FV(); server.vm = lambda: V; C["mixer"] = "vmix"
r = here("/api/screen/out", dict(cmd="vmix", which="room", out="fs2")); check("vMix Fullscreen 2", ("SetOutputFullscreen2", dict(Value="Input", Input="k1")) in V.calls, r)
here("/api/screen/out", dict(cmd="vmix", which="room", out="3")); check("vMix Output 3", ("SetOutput3", dict(Value="Input", Input="k1")) in V.calls)
check("vMix links for the screens", vmix.link(vmix.STAGE).endswith("/screen?for=stage") and vmix.STAGE not in [x["title"] for x in []])
C["mixer"] = "obs"

# ---- Mac ----
code = "import os, sys; sys.path.insert(0, '.'); os.name = 'posix'; sys.platform = 'darwin'; import plat; print(plat.MAC, plat.ASK, plat.WEBCAM, plat.CAMKEY, plat.MIC, plat.OBS_DIR.replace(os.sep, '/').endswith('Library/Application Support/obs-studio'), plat.hw_encoder()[0])"
r = subprocess.run([sys.executable, "-c", code], cwd=os.path.join(TMP, "app"), capture_output=True, text=True)
check("Mac paths and sources", r.stdout.split() == ["True", "True", "macos-avcapture", "device", "coreaudio_input_capture", "True", "com.apple.videotoolbox.videoencoder.ave.avc"], r.stdout + r.stderr)

print("ALL PASSED" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)
