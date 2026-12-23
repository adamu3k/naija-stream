#!/usr/bin/env python3
"""Naija Stream control server. Serves overlays and drives OBS. Listens on this computer only, unless you turn on Phone and tablet (remote.py)."""
import base64, glob, hashlib, json, os, queue, shutil, struct, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse
import urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import av, churches, design, ears, heard, health, lyrics, plat, re, remote, scripture, speech, update, vmix
from obsws import OBS, OBSError
ROOT = os.path.dirname(HERE); MEDIA = os.path.join(ROOT, "media"); WEB = os.path.join(ROOT, "overlays"); CONF = os.path.join(ROOT, "settings.json")
PLUG = plat.PLUGIN_CONFIG
DEFAULT = dict(
  name="Your Channel", topic="", twitch="", youtube="", tiktok="", kick="", instagram="", x="",
  countdown=300, motion=True, confetti=True, sound=True, frame="neon", accents={},
  text_starting="We go live now now", text_now="Now now", text_brb="I dey come", sub_brb="Small break. No go anywhere.",
  text_ending="Thank you, my people", sub_ending="Follow so you no go miss the next one.",
  text_lobby="Next match dey load", text_replay="Instant replay", text_slowmo="Slow motion", text_highlights="Best moments",
  text_win="We don win!", text_socials="Follow me", text_goals="Today's goals", text_chat="Make we gist", sub_chat="Live chat",
  vs=dict(a="Home", b="Away", sa="0", sb="0", label="First to 3"),
  goals=[dict(label="Followers", now=0, target=100), dict(label="Subscribers", now=0, target=20)],
  hypes=["E choke!", "Goal!", "Wahala!", "God when?", "No gree for anybody"],
  alerts_url="", chat_url="", record_with_stream=True, go_vertical=True, twitch_clean=True,
  platforms=["https://studio.youtube.com", "https://dashboard.twitch.tv/stream-manager", "https://kick.com/dashboard/stream",
             "https://www.facebook.com/live/producer", "https://www.tiktok.com/live/producer"])
DEFAULT["listen"] = dict(min=45, auto=0, songs=True, version="kjv", device="", paraphrase=True)      # accuracy in percent; auto 0 = never by itself
DEFAULT["music"] = dict(on=False, volume=40, shuffle=True, duck=True, file="", source="files", yt=[], ytcur="")      # source: your files or YouTube
DEFAULT["youtube_key"] = ""      # free YouTube Data API key, only for searching
DEFAULT["mixer"] = "obs"      # the program you stream with: obs or vmix
DEFAULT["vmix"] = dict(port=8088, overlay=4, cams={}, scenes=list(vmix.MAIN))      # cams: which vMix input is camera 1, camera 2 and the microphone
DEFAULT["church_id"] = ""      # the church preset in use
DEFAULT["remote"] = remote.new()      # phones and tablets that may control the app
DEFAULT["devices"] = {}                  # cameras and sound you picked; used in every scene collection
DEFAULT["studio"] = dict(
  bug=True,
  church=dict(name="Your Church", service="Sunday Service", series="", topic="Sermon title", preacher="Pastor's name", start="Service starts soon", now="We are live",
    welcome="Welcome to church", **{"break": "We will be right back"}, break_line="Stay with us. The service continues shortly.", end="Thank you for worshipping with us", end_line="God bless you. See you next service.",
    announce="Announcements", talk="In conversation", prayer="Let us pray", prayer_line="Send your prayer request in the chat.", testimony="Testimony time", chat="Church family", chat_line="Live chat"),
  people=[dict(name="Pastor's name", role="Lead Pastor"), dict(name="Worship leader", role="Worship Team"), dict(name="Guest speaker", role="Special Guest")],
  lower=dict(i=0, style="capsule", secs=12, pair=[0, 1]),
  ticker=dict(label="News", text="Welcome. Thank you for joining us live.\nShare this stream with a friend.", style="dark", speed=120),
  verse=dict(q="John 3:16", v="kjv", ref="John 3:16", text="For God so loved the world, that he gave his only begotten Son, that whosoever believeth in him should not perish, but have everlasting life.", version="KJV",
    style="box", bar_bg="picture", bar_logo=True, bar_name=True, bar_logo2=True),      # bar: the verse pops up as a band across the bottom
  songs=[dict(title="Amazing Grace", text="Amazing grace! how sweet the sound\nThat saved a wretch like me!\n\nI once was lost, but now am found,\nWas blind, but now I see.\n\n'Twas grace that taught my heart to fear,\nAnd grace my fears relieved;\n\nHow precious did that grace appear\nThe hour I first believed!")],
  song=dict(i=0, slide=0, style="clean"),
  notes=dict(title="Main point", lines="First point\nSecond point\nThird point"),
  quote=dict(text="Write a quote from the message here.", by="Pastor's name"),
  giving=dict(title="Give", line="Thank you for giving", link="", qr="link", qrcap="Scan to give", items=[dict(k="Mobile money", v=""), dict(k="Bank transfer", v=""), dict(k="USSD code", v=""), dict(k="Merchant ID", v=""), dict(k="Website", v="")]),
  announce=dict(title="Midweek service", when="Wednesday, 6:30 PM", text="Join us in person or online."),
  cues=[], own=[],      # own: paraphrases you typed yourself
  look="standard",      # "glory": warm gold light, white and deep red, like a church event flyer
  brand=dict(logo=True, logo2=False, text="", program="", pos="tr", x=88, y=6, size=100, style="glass", pos2="tl", x2=12, y2=6, size2=100),
  card=dict(word="Welcome", band="Stay tuned", logos=True, bg="glory"),
  pics=dict(fit="overlay", secs=8, sort="new"),
  text=dict(scale=100, verse=100, lyrics=100, lower=100, giving=100, other=100, notes=100, quote=100, announce=100, card=100, ticker=100, clock=100, screen=100, stage=100, font="", head=""),      # text size in percent, and fonts
  clock=dict(pos="tl", style="glass", secs=False, h24=False, date=False),      # the clock on the stream
  media=dict(kind="picture", file="", layout="pip", pos="br", size=34, caption="", loop=True, sound=False, end="stay"),      # a picture or video: picture-in-picture, small lower third or full screen
  deck=dict(deck="", i=0, fit="full", pos="br", size=40),      # slides: pictures or PDF pages
  # The second screens. Room: only the Bible and songs, for a projector or TV. Stage: for the preacher, with the time.
  screen=dict(follow=True, verse=True, lyrics=True, notes=False, quote=False, announce=False, card=False, deck=True, media=False, bg="dark", ref="top", caps=False, clock="off",
    stage_clock="top", secs=False, h24=False, next=True, mins=30, other="", other_kind="web"))
SECRET = ("alerts_url", "chat_url", "devices", "youtube_key", "vmix", "remote")
def app_version():
    """Changes whenever the app's files change, so open pages (OBS docks too) reload themselves after an update."""
    h = hashlib.sha1()
    for d in (WEB, HERE):
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if os.path.isfile(p): h.update(f"{f}{os.path.getmtime(p)}{os.path.getsize(p)}".encode())
    return h.hexdigest()[:12]
VERSION = app_version()   # never sent to overlays
lock = threading.RLock(); clients = []      # (queue, topics)
replay_lock = threading.Lock()

def load():
    s = json.loads(json.dumps(DEFAULT))
    try: s.update(json.load(open(CONF, encoding="utf-8")))
    except FileNotFoundError: pass
    for k, v in DEFAULT["studio"].items(): s["studio"].setdefault(k, v)
    t = s["studio"].get("text")
    if isinstance(t, dict) and "notes" not in t:      # "Notes, quotes and the rest" became one size for each
        for k in ("notes", "quote", "announce", "card"): t[k] = t.get("other", 100)
    for part in ("church", "brand", "card", "pics", "lower", "song", "ticker", "verse", "giving", "text", "clock", "screen", "media", "deck"):      # new settings inside older saved ones
        if isinstance(s["studio"].get(part), dict):
            for k, v in DEFAULT["studio"][part].items(): s["studio"][part].setdefault(k, v)
    for k, v in DEFAULT["listen"].items(): s["listen"].setdefault(k, v)
    for k, v in DEFAULT["music"].items(): s["music"].setdefault(k, v)
    for k, v in DEFAULT["remote"].items(): s["remote"].setdefault(k, v)
    for k, v in DEFAULT["vmix"].items(): s["vmix"].setdefault(k, v)
    return s
conf = load()
# What is on screen right now. Only one main graphic at a time; the ticker runs on its own.
live = dict(on={}, last="verse", screen=dict(item=None, empty=False, black=False, msg="", timer=dict(run=False, end=0, left=1800)))
MAIN = ("lower", "lyrics", "verse", "notes", "quote", "giving", "announce", "card"); hide_timer = None
KEEP = ("brand", "clock")      # stays on when you clear the screen
ROOM = ("verse", "lyrics", "notes", "quote", "announce", "card", "deck", "media")      # what the second screens can show
VIDS = os.path.join(MEDIA, "videos"); VID_EXT = (".mp4", ".webm", ".mov", ".m4v"); DECKS = os.path.join(MEDIA, "slides")
VTYPES = dict(mp4="video/mp4", m4v="video/mp4", mov="video/quicktime", webm="video/webm")
def safe_file(n, exts, default):
    n = re.sub(r"[^\w .,'&()\-]", "", os.path.basename(str(n).replace("\\", "/"))).strip(" .")[:90]
    base, ext = os.path.splitext(n)
    return (base or default) + (ext.lower() if ext.lower() in exts else exts[0])
def videos():
    try: return [dict(name=f, size=os.path.getsize(os.path.join(VIDS, f))) for f in sorted((f for f in os.listdir(VIDS) if f.lower().endswith(VID_EXT)), key=lambda f: -os.path.getmtime(os.path.join(VIDS, f)))]
    except OSError: return []
def deck_name(n): return re.sub(r"[^\w .,'&()\-]", "", str(n)).strip(" .")[:60] or "Slides"
def deck_pages(d):
    p = os.path.join(DECKS, deck_name(d))
    try: return sorted(f for f in os.listdir(p) if f.lower().endswith(PICS))
    except OSError: return []
def decks():
    try: names = sorted((d for d in os.listdir(DECKS) if os.path.isdir(os.path.join(DECKS, d))), key=lambda d: -os.path.getmtime(os.path.join(DECKS, d)))
    except OSError: names = []
    return [dict(name=d, pages=deck_pages(d)) for d in names]
def media_ok(d):
    """A picture or video graphic: only files that are in your library."""
    if not isinstance(d, dict) or d.get("kind") not in ("picture", "video"): raise ValueError("Choose a picture or a video")
    f = os.path.basename(str(d.get("file", "")))
    if not f or not os.path.isfile(os.path.join(LIB if d["kind"] == "picture" else VIDS, f)): raise ValueError("Choose a picture or a video first")
    return {**{k: d[k] for k in ("layout", "pos", "size", "caption", "loop", "sound", "end", "n") if k in d}, "kind": d["kind"], "file": f}
LIB = os.path.join(MEDIA, "lib"); PICS = (".png", ".jpg", ".jpeg", ".webp")
KINDS = ("logo", "logo2", "bg", "flyer", "speaker", "qr")
FONTS = os.path.join(ROOT, "fonts"); FONT_EXT = (".ttf", ".otf", ".woff", ".woff2")
def my_fonts():
    try: return sorted(f for f in os.listdir(FONTS) if f.lower().endswith(FONT_EXT))
    except OSError: return []
STYLE = re.compile(r"(?:(?:[\s-]+|(?<=[a-z]))(?:Extra|Ultra|Semi|Demi)?(?:Bold|Italic|Light|Black|Medium|Thin|Regular|Oblique|Condensed|Narrow|Heavy|Book|Hairline|Cond|Expanded|SemiCondensed|BdIt|Bd|It))+\s*$")
def pc_fonts():
    """Fonts installed on this computer, by family name. Overlays in OBS can use them by name."""
    out = set()
    if os.name == "nt":
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as k:
                    for i in range(winreg.QueryInfoKey(k)[1]):
                        n = winreg.EnumValue(k, i)[0]
                        n = re.sub(r"\s*\((TrueType|OpenType|All res)\)\s*$", "", n, flags=re.I)
                        for part in n.split(" & "):
                            part = STYLE.sub("", part.strip())
                            if part and not part[0].isdigit(): out.add(part)
            except OSError: pass
    else:
        try: out.update(x.split(",")[0].strip() for x in subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout.splitlines() if x.strip())
        except OSError: pass
    return sorted(out, key=str.lower)
def yt_id(u):
    m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|live/|shorts/|embed/)|youtu\.be/|music\.youtube\.com/watch\?v=)([\w-]{11})", u or "")
    return m[1] if m else (u if re.fullmatch(r"[\w-]{11}", u or "") else None)
def yt_search(q):
    """Search YouTube with your own free API key. Only the words you type are sent."""
    key = conf.get("youtube_key", "")
    vid = yt_id(q.strip())
    if vid:      # a link: no key needed
        try: t = json.load(urllib.request.urlopen(urllib.request.Request("https://www.youtube.com/oembed?format=json&url=" + quote("https://www.youtube.com/watch?v=" + vid), headers={"User-Agent": "naija-stream"}), timeout=10))
        except (OSError, ValueError): t = {}
        return dict(videos=[dict(id=vid, title=t.get("title", "YouTube video"), channel=t.get("author_name", ""), thumb=f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg")])
    if not key: return dict(videos=[], error="To search, add your free YouTube API key once (Music, YouTube settings). You can also paste a YouTube link.")
    u = "https://www.googleapis.com/youtube/v3/search?" + urlencode(dict(part="snippet", type="video", videoEmbeddable="true", maxResults=15, q=q[:200], key=key))
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "naija-stream"}), timeout=12))
    except urllib.error.HTTPError as e: return dict(videos=[], error="YouTube refused the search: " + ("check the API key" if e.code in (400, 403) else str(e.code)))
    except (OSError, ValueError) as e: return dict(videos=[], error="Could not reach YouTube: " + str(e)[:100])
    import html
    return dict(videos=[dict(id=i["id"]["videoId"], title=html.unescape(i["snippet"]["title"]), channel=html.unescape(i["snippet"]["channelTitle"]), thumb=i["snippet"]["thumbnails"].get("medium", i["snippet"]["thumbnails"].get("default", {})).get("url", "")) for i in r.get("items", []) if i.get("id", {}).get("videoId")])
SLIDE = dict(files=[], secs=8, i=0, timer=None)
def slideshow(files=None, secs=8):
    """Show your pictures one after another. Stops when you hide the pictures or clear the screen."""
    if SLIDE["timer"]: SLIDE["timer"].cancel(); SLIDE["timer"] = None
    if files is None: SLIDE["files"] = []; return
    SLIDE.update(files=[f for f in files if os.path.isfile(os.path.join(LIB, os.path.basename(f)))], secs=max(2, min(600, int(secs))), i=0)
    if not SLIDE["files"]: raise ValueError("Choose pictures for the slideshow first")
    def step():
        if not SLIDE["files"]: return
        f = SLIDE["files"][SLIDE["i"] % len(SLIDE["files"])]; SLIDE["i"] += 1
        with lock: live["on"]["picture"] = dict(h=dict(file=f, fit=conf["studio"]["pics"]["fit"]))
        tell(); SLIDE["timer"] = threading.Timer(SLIDE["secs"], step); SLIDE["timer"].daemon = True; SLIDE["timer"].start()
    step()
def pictures():
    try: return sorted((f for f in os.listdir(LIB) if f.lower().endswith(PICS)), key=lambda f: -os.path.getmtime(os.path.join(LIB, f)))
    except OSError: return []
def pic_name(n):
    n = re.sub(r"[^\w .,'&()\-]", "", os.path.basename(n.replace("\\", "/"))).strip(" .")[:90]
    base, ext = os.path.splitext(n)
    if ext.lower() not in PICS: base, ext = n or "picture", ".png"
    out = base + ext; k = 2
    while os.path.exists(os.path.join(LIB, out)): out = f"{base} {k}{ext}"; k += 1
    return out
def media():
    out = {}
    for f in (os.listdir(MEDIA) if os.path.isdir(MEDIA) else []):
        kind = f.rsplit(".", 1)[0]
        if kind in KINDS: out[kind] = f"/media/{f}?v={int(os.path.getmtime(os.path.join(MEDIA, f)))}"
    return out
def slides(text): return [x.strip() for x in re.split(r"\n\s*\n", text.replace("\r", "")) if x.strip()]
def song_slide():
    st = conf["studio"]; g = st["song"]; sl = slides(st["songs"][g["i"]]["text"]) if 0 <= g["i"] < len(st["songs"]) else []
    g["slide"] = max(0, min(g["slide"], len(sl) - 1)); return dict(text=sl[g["slide"]] if sl else "", style=g["style"])
def studio(d):
    """Show, hide and step the live graphics."""
    global hide_timer
    cmd, e = d.get("cmd"), d.get("el")
    with lock:
        if hide_timer and (cmd != "show" or e != "ticker"): hide_timer.cancel(); hide_timer = None
        if cmd == "show":
            if e not in MAIN + ("ticker", "brand", "picture", "clock", "media", "deck"): raise ValueError("Unknown graphic")
            quick = e == "lyrics" and isinstance(d.get("data"), dict) and d["data"].get("quick")      # words typed just now, not a saved song
            data = song_slide() if e == "lyrics" and not quick else d.get("data")
            if quick: data = dict(text=str(data.get("text", ""))[:3000], style=str(data.get("style") or conf["studio"]["song"]["style"]), quick=True)
            if e == "media": data = media_ok(data)
            if not isinstance(data, dict) or len(json.dumps(data)) > 20000: raise ValueError("Nothing to show")
            if e == "picture": slideshow(None); data = {**live["on"].get("picture", {}), **{k: v for k, v in data.items() if k in ("h", "v")}}      # a wide and a tall picture can be up together
            if e in MAIN:
                for k in MAIN: live["on"].pop(k, None)
            live["on"][e] = data
            if e in ROOM and conf["studio"]["screen"]["follow"]: live["screen"].update(item=None, empty=False)      # the room screen follows the stream again
            if e in ("lyrics", "verse", "notes"): live["last"] = e
            secs = int(d.get("secs") or 0)
            if e == "lower" and secs > 0:
                hide_timer = threading.Timer(min(secs, 600), lambda: studio(dict(cmd="hide", el="lower"))); hide_timer.daemon = True; hide_timer.start()
        elif cmd == "hide":
            if e == "media" and d.get("n") and live["on"].get("media", {}).get("n") != d["n"]: return "Done"      # a video that ended, but another one is up now
            if e == "picture": slideshow(None)
            if e == "picture" and d.get("side") in ("h", "v") and "picture" in live["on"]:
                live["on"]["picture"].pop(d["side"], None)
                if not live["on"]["picture"]: live["on"].pop("picture")
            else: live["on"].pop(e, None)
        elif cmd == "clear":
            slideshow(None)
            if conf["studio"]["screen"]["follow"]: live["screen"]["item"] = None
            for k in [k for k in live["on"] if k not in KEEP]: live["on"].pop(k)
        elif cmd == "last" and e in ("lyrics", "verse", "notes"): live["last"] = e
        elif cmd == "slide":
            conf["studio"]["song"]["slide"] = int(d["to"]); data = song_slide(); live["last"] = "lyrics"; save()
            if "lyrics" in live["on"] and not live["on"]["lyrics"].get("quick"): live["on"]["lyrics"] = data
            it = live["screen"]["item"]
            if it and it["el"] == "lyrics" and it["data"].get("song"): it["data"] = {**data, "song": True}
        else: raise ValueError("Unknown command")
    tell(); return "Done"
def screen(d):
    """The second screens. Show something on them only, blank the room screen, a message for the preacher, and the preacher's timer."""
    c = d.get("cmd"); L = live["screen"]; msg = "Done"
    with lock:
        if c == "show":
            e = d.get("el")
            if e not in ROOM: raise ValueError("Unknown graphic")
            data = d.get("data")
            if e == "lyrics" and not (isinstance(data, dict) and data.get("quick")): data = {**song_slide(), "song": True}
            if e == "deck": return deck(dict(cmd="show", to="screen", **{k: v for k, v in (data or {}).items() if k in ("deck", "i")}))
            if not isinstance(data, dict) or len(json.dumps(data)) > 20000: raise ValueError("Nothing to show")
            if e == "media": data = media_ok(data)
            L.update(item=dict(el=e, data=data), black=False, empty=False); msg = "On the second screen only"
        elif c == "hide": L.update(item=None, empty=False); msg = "The screen follows the stream" if conf["studio"]["screen"]["follow"] else "Screen cleared"
        elif c == "clear": L.update(item=None, empty=True); msg = "Second screen cleared. It shows the next thing you put up."
        elif c == "black": L["black"] = bool(d.get("on")); msg = "Room screen is black" if L["black"] else "Room screen is back"
        elif c == "msg": L["msg"] = re.sub(r"\s+", " ", str(d.get("text", ""))).strip()[:300]; msg = "Message on the stage screen" if L["msg"] else "Message removed"
        elif c == "timer":
            T = L["timer"]; a = d.get("act"); now = time.time(); left = T["end"] - now if T["run"] else T["left"]
            if a == "start": T.update(run=True, end=now + left); msg = "Timer running"
            elif a == "pause": T.update(run=False, left=left); msg = "Timer paused"
            elif a == "set":
                m = max(1, min(600, int(d.get("mins") or 30))); T.update(run=False, left=m * 60, end=0); conf["studio"]["screen"]["mins"] = m; save(); msg = f"Timer set to {m} minutes"
            elif a == "add":
                k = max(-3600, min(3600, int(d.get("secs") or 60)))
                if T["run"]: T["end"] += k
                else: T["left"] += k
                msg = "Time added" if k > 0 else "Time taken off"
            else: raise ValueError("Unknown command")
        else: raise ValueError("Unknown command")
    tell(); return msg
def deck(d):
    """Slides: show a page, the next or the one before, on the stream or the second screen only."""
    c = d.get("cmd")
    with lock:
        g = conf["studio"]["deck"]
        if c == "remove":
            n = deck_name(d.get("deck", "")); p = os.path.join(DECKS, n)
            if os.path.isdir(p) and os.path.dirname(os.path.realpath(p)) == os.path.realpath(DECKS): shutil.rmtree(p)
            if g["deck"] == n: g.update(deck="", i=0)
            if live["on"].get("deck", {}).get("deck") == n: live["on"].pop("deck")
            save(); tell(); return "Slides removed"
        if c not in ("show", "step"): raise ValueError("Unknown command")
        name = deck_name(d.get("deck") or g["deck"]); pages = deck_pages(name)
        if not pages: raise ValueError("Add slides first: a PDF or pictures")
        i = g["i"] + (1 if int(d.get("by", 1)) > 0 else -1) if c == "step" else int(d.get("i", 0))
        if c == "step" and name != g["deck"]: i = 0
        if not 0 <= i < len(pages): raise ValueError("That is the last slide" if i >= len(pages) else "That is the first slide")
        g.update(deck=name, i=i); save()
        data = dict(deck=name, file=pages[i], i=i, n=len(pages), fit=g["fit"], pos=g["pos"], size=g["size"], next=pages[i + 1] if i + 1 < len(pages) else "")
    if d.get("to") == "screen":
        with lock: live["screen"].update(item=dict(el="deck", data=data), black=False, empty=False)
        tell(); return f"Slide {i + 1} of {len(pages)} on the second screen"
    studio(dict(cmd="show", el="deck", data=data)); return f"Slide {i + 1} of {len(pages)}"
def people(d):
    """The names of the people on screen: change them, show one name, or two side by side. A name that is on screen changes at once."""
    cmd = d.get("cmd"); msg = None
    with lock:
        st = conf["studio"]; P, low = st["people"], st["lower"]
        def at(k="i"):
            i = d.get(k)
            if type(i) is not int or not 0 <= i < len(P) or "was" in d and P[i]["name"] != d["was"]: raise ValueError("The list has changed. Try again.")
            return i
        if cmd in ("save", "add"):
            x = {k: str(v).strip()[:120] for k, v in (d.get("person") or {}).items() if k in ("name", "role", "tag", "photo")}
            if not x.get("name"): raise ValueError("Type the name first")
            if cmd == "add":
                if len(P) >= 200: raise ValueError("Remove some names first")
                P.append({"role": "", **x}); msg = x["name"] + " added"
            else:
                i = at(); old = P[i]; P[i] = {**old, **x}; msg = "Saved"; air = live["on"].get("lower")
                if air:
                    air = json.loads(json.dumps(air))
                    for a in (air, air.get("two")):
                        if a and (a.get("name"), a.get("role") or "") == (old["name"], old.get("role") or ""): a.update(P[i])
                    live["on"]["lower"] = air
        elif cmd == "remove":
            i = at()
            if len(P) < 2: raise ValueError("Keep at least one name")
            P.pop(i); fix = lambda k: 0 if k == i else k - (k > i)
            low["i"] = fix(low["i"]); low["pair"] = [fix(k) for k in low["pair"]]; msg = "Name removed"
        elif cmd == "pair":
            a, b = at("a"), at("b")
            if a == b: raise ValueError("Choose two different people")
            low["pair"] = [a, b]; msg = "Saved"
        elif cmd == "show": low["i"] = at(); data = {**P[low["i"]], "style": low["style"]}
        elif cmd == "two":
            pr = low["pair"]
            if len(pr) != 2 or pr[0] == pr[1] or not all(type(k) is int and 0 <= k < len(P) for k in pr): raise ValueError("Choose two different people")
            data = {**P[pr[0]], "style": low["style"], "two": dict(P[pr[1]])}
        else: raise ValueError("Unknown command")
        save()
    if msg is None: return studio(dict(cmd="show", el="lower", data=data, secs=low["secs"]))
    tell(); return msg
def phones(d):
    """Phone and tablet control: on, off, a new code, and removing a device."""
    R = conf["remote"]; c = d.get("cmd")
    if c == "on": remote.firewall(); remote.start(H); msg = "Phone and tablet control is on"
    elif c == "off": remote.stop(); msg = "Phone and tablet control is off"
    with lock:
        if c in ("on", "off"): R["on"] = c == "on"
        elif c == "new": n = remote.new(); R.update(key=n["key"], code=n["code"]); msg = "New code. Connected devices stay connected."
        elif c == "newview": R["view"] = remote.new()["view"]; msg = "New screen links. Screens with the old link stop showing."
        elif c == "remove": R["devices"] = [x for x in R["devices"] if x["id"] != d.get("id")]; msg = "Device removed"
        else: raise ValueError("Unknown command")
        save()
    return msg
class Cut:
    """The background remover. The model is downloaded once, when you first use it."""
    def __init__(self): self.busy = False; self.note = ""; self.lock = threading.Lock()
    def state(self): return dict(ready=speech.cut_ready(), busy=self.busy, note=self.note)
    def tell(self): push(dict(type="cut", cut=self.state()), "pictures")
    def install(self):
        if self.busy: return "Already downloading"
        if speech.cut_ready(): return "Ready"
        def run():
            try: speech.install_cutout(lambda t: (setattr(self, "note", t), self.tell()))
            except Exception as e: self.note = "Could not get the background remover: " + str(e)[:160]
            finally: self.busy = False; self.tell()
        self.busy = True; self.note = "Starting"; threading.Thread(target=run, daemon=True).start(); return "Downloading the background remover (44 MB)"
    def mask(self, rgba):
        if not speech.cut_ready(): raise OSError("Get the background remover first")
        with self.lock:      # one picture at a time, so the stream keeps its power
            r = subprocess.run([speech.PY, "-X", "utf8", os.path.join(HERE, "cutout.py"), speech.CUT], input=rgba, capture_output=True, timeout=120, **({"creationflags": 0x08000000} if os.name == "nt" else {}))
        if r.returncode or len(r.stdout) != 320 * 320: raise OSError("The background could not be removed: " + r.stderr.decode(errors="replace")[-200:])
        return r.stdout
def show_verse(v, vid=None, to=None):
    """A verse picked from search: look it up again, so the version and numbering are right."""
    b = scripture.book(str(v.get("book", "")))
    if b is None: raise ValueError("Unknown book")
    vid = vid if vid in scripture.NAMES else conf["listen"]["version"]
    n = int(v.get("verse", 1)); last = int(v.get("end") or n)
    return show_heard(heard.make(b, int(v.get("chapter", 1)), n, last, vid), to)
def chat_link(u):
    """Turn a YouTube live link into its chat box link. Other links are used as they are."""
    m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|live/)|youtu\.be/|studio\.youtube\.com/video/)([\w-]{11})", u)
    return f"https://www.youtube.com/live_chat?is_popout=1&v={m[1]}" if m else u
def save():
    tmp = CONF + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(conf, f, indent=1, ensure_ascii=False)
    for wait in range(40):      # Windows can lock the file for a moment, for example while it is scanned
        try: os.replace(tmp, CONF); break
        except PermissionError:
            if wait == 39: raise
            time.sleep(.025)
def church(d):
    """Save, open, add or remove a church. The one you leave is always saved first, so nothing you typed is lost."""
    global live
    cmd, i = d.get("cmd"), str(d.get("id", ""))
    with lock:
        st = conf["studio"]; now = conf["church_id"]
        if now and not os.path.isfile(os.path.join(churches.path(now), "church.json")): now = ""
        def keep():
            nonlocal now
            if not now: now = churches.new_id(st["church"].get("name", "") or "church")
            churches.save(now, st)
        if cmd == "save": keep(); msg = st["church"]["name"].strip() + " saved"
        elif cmd in ("open", "new", "copy"):
            if cmd == "open": churches.read(i)
            else:
                name = str(d.get("name", "")).strip()[:100]
                if not name: raise ValueError("Type the name of the church")
            if cmd == "open" and i == now: keep(); msg = "This church is already open. Saved."
            else:
                keep()
                if cmd == "open": new = churches.load(i, st)
                else:
                    new = churches.copy(st); i = churches.new_id(name)
                    if cmd == "new":
                        fresh = churches.copy(DEFAULT["studio"]); new.update({k: fresh[k] for k in churches.PARTS}); new["verse"] = {**st["verse"], **{k: fresh["verse"][k] for k in ("style", "bar_bg", "bar_logo", "bar_name", "bar_logo2")}}
                        for f in churches.pictures(MEDIA): os.remove(os.path.join(MEDIA, f))
                    new["church"]["name"] = name
                for k, v in DEFAULT["studio"].items(): new.setdefault(k, v)
                new["lower"]["i"] = max(0, min(int(new["lower"].get("i", 0)), len(new["people"]) - 1)); conf["studio"] = new; now = i
                if cmd != "open": churches.save(i, new)
                for k in [k for k in live["on"] if k not in ("picture", "lyrics", "verse")]:      # the other church's name must not stay on air
                    if k == "brand": live["on"][k] = dict(new["brand"])
                    else: live["on"].pop(k)
                msg = new["church"]["name"].strip() + " is ready"
        elif cmd == "remove":
            if i == now: raise ValueError("This church is open. Open another one first, then remove it.")
            churches.remove(i); msg = "Removed. A copy is in the backups folder."
        else: raise ValueError("Unknown command")
        conf["church_id"] = now; save()
    tell(); return msg
def public(full=False):
    s = {k: v for k, v in conf.items() if k not in SECRET}
    if not full:      # overlays need the words of the current song only
        st = dict(s["studio"]); now = st["song"]["i"]; st["songs"] = [x if i == now else dict(title=x["title"], text="") for i, x in enumerate(st["songs"])]; st["cues"] = []; s["studio"] = st
    s.update(version=VERSION, mixscene=MIX["scene"], churches=churches.every() if full else [], decks=decks() if full else [], videos=videos() if full else [], fonts=my_fonts(), games=design.GAMES, rects={g: design.rects(g) for g in design.GAMES}, clip=design.CLIP, vclip=design.VCLIP, live=live, media=media(), now=time.time())
    return s
def push(ev, topic=None):
    with lock:
        cut = None
        for q, topics in list(clients):
            if topic and topic not in topics: continue
            if ev["type"] == "state" and "full" not in topics:
                cut = cut or dict(type="state", state=public()); q.put(cut)
            else: q.put(ev)
MIX = dict(scene="")      # the church scene that is on air in vMix, so the live graphics do not repeat its words
def tell(): push(dict(type="state", state=public(True)))
def show_heard(f, to=None):
    """Put a verse or song slide from the list on screen. to="screen": on the second screens only, not the stream."""
    with lock:
        st = conf["studio"]
        if f["kind"] == "verse":
            st["verse"].update(ref=f["ref"], text=f["text"], version=f["version"])
            if f.get("b") is not None and heard.valid(f["b"], f["c"], f["v"]): hear.ear.at(f["b"], f["c"], f.get("end") or f["v"])
            data = dict(ref=f["ref"], text=f["text"], version=f["version"], style=st["verse"].get("style", "box"))
        else:
            if not 0 <= f["song"] < len(st["songs"]): raise ValueError("That song was removed")
            st["song"].update(i=f["song"], slide=f["slide"]); data = None
        save()
    if to == "screen": return screen(dict(cmd="show", el="verse" if f["kind"] == "verse" else "lyrics", data=data))
    return studio(dict(cmd="show", el="verse" if f["kind"] == "verse" else "lyrics", data=data))
cut = Cut(); hear = ears.Ears(conf, push, show_heard); meter = av.Meter(); playing = dict(title="", at=0, length=0, count=0)
def step_verse(by, to=None):
    p = hear.ear.place
    if not p: raise ValueError("Show a verse first")
    b, c, v = p; B = scripture.bible("kjv")[b]; v += by
    if v < 1: c -= 1; v = len(B[c - 1]) if c >= 1 else 0
    elif v > len(B[c - 1]): c += 1; v = 1
    if not heard.valid(b, c, v): raise ValueError("That is the end of the book")
    return show_heard(heard.make(b, c, v, None, conf["listen"]["version"]), to)
def music(d):
    """Background music, played inside OBS."""
    m = conf["music"]; cmd = d.get("cmd")
    with lock:
        for k in ("shuffle", "duck"):
            if k in d: m[k] = bool(d[k])
        if "volume" in d: m["volume"] = max(0, min(100, int(d["volume"])))
        if cmd == "play":
            if m["source"] == "youtube" and not m["yt"]: raise ValueError("Find a song on YouTube first")
            if m["source"] != "youtube" and not av.songs(): raise ValueError("Add music files first")
            m["on"] = True
            if d.get("file"): m["file"] = d["file"]
        elif cmd == "pause": m["on"] = False
        elif cmd == "source": m["source"] = "youtube" if d.get("to") == "youtube" else "files"
        elif cmd == "yt":      # play this YouTube video now, keep it in the list
            v = d.get("video") or {}; vid = yt_id(str(v.get("id", "")))
            if not vid: raise ValueError("That is not a YouTube video")
            m["yt"] = [x for x in m["yt"] if x["id"] != vid]; m["yt"].insert(0, dict(id=vid, title=str(v.get("title", ""))[:200], thumb=str(v.get("thumb", ""))[:300]))
            m["yt"] = m["yt"][:100]; m.update(ytcur=vid, source="youtube", on=True)
        elif cmd == "ytadd":
            v = d.get("video") or {}; vid = yt_id(str(v.get("id", "")))
            if not vid: raise ValueError("That is not a YouTube video")
            if not any(x["id"] == vid for x in m["yt"]): m["yt"].append(dict(id=vid, title=str(v.get("title", ""))[:200], thumb=str(v.get("thumb", ""))[:300]))
        elif cmd == "ytremove": m["yt"] = [x for x in m["yt"] if x["id"] != d.get("id")]
        elif cmd == "ytat" and any(x["id"] == d.get("id") for x in m["yt"]): m["ytcur"] = d["id"]
        elif cmd == "delete":
            f = av.music_path(d.get("file", ""))
            if f: os.remove(f)
        save()
    push(dict(type="music", music=m, cmd=cmd, files=av.songs()), "music")
    if "duck" in d:
        try:
            o = OBS(4)
            try: o.call("SetSourceFilterEnabled", sourceName="Background Music", filterName="Turn down while talking", filterEnabled=m["duck"])
            finally: o.close()
        except (OSError, OBSError): pass      # OBS is closed or the scenes are older
    return "Done"

def vendor(o, plugin, req, **data):
    r = o.call("CallVendorRequest", vendorName=plugin, requestType=req, requestData=data)
    return r.get("responseData", {})
def plugin_json(name):
    try: return json.load(open(os.path.join(PLUG, name, "config.json"), encoding="utf-8"))
    except (FileNotFoundError, ValueError): return {}
def extra_outputs(profile):
    """Names of multistream platforms that are switched on and have a key. Keys are never returned."""
    for p in plugin_json("aitum-multistream").get("profiles", []):
        if p.get("name") == profile:
            return [(x["name"], bool(x.get("stream_key") and x.get("stream_server")), x.get("enabled", True)) for x in p.get("outputs", [])]
    return []
def vertical_outputs():
    for c in plugin_json("vertical-canvas").get("canvas", []):
        return [(x["name"], bool(x.get("stream_key") and x.get("stream_server")), x.get("enabled", True)) for x in c.get("stream_outputs", [])]
    return []
def main_key(o):
    s = o.call("GetStreamServiceSettings")["streamServiceSettings"]
    return s.get("service") or "Main", bool(s.get("key"))

def cameras(o=None):
    out = []
    if plat.ASK:      # Windows and Mac: ask OBS which cameras it can see
        if not o: return out
        try: items = o.call("GetInputPropertiesListPropertyItems", inputName="Webcam", propertyName=plat.CAMKEY)["propertyItems"]
        except OBSError: return out
        return [dict(id=i["itemValue"], name=i["itemName"]) for i in items if i["itemValue"]]
    for d in sorted(glob.glob("/sys/class/video4linux/video*")):
        try:
            if open(d + "/index").read().strip() != "0": continue
            out.append(dict(id="/dev/" + os.path.basename(d), name=open(d + "/name").read().strip()))
        except OSError: pass
    return out

def replay_on(o):
    """Is the replay buffer running? False when it is switched off in this OBS profile."""
    try: return o.call("GetReplayBufferStatus")["outputActive"]
    except OBSError: return False
def replay_start(o):
    try: o.call("StartReplayBuffer"); return True
    except OBSError: return False      # not switched on in OBS: Settings, Output, Replay Buffer
def safe(fn, default=None):
    try: return fn()
    except (OBSError, KeyError, IndexError, TypeError, ValueError): return default

opened = None
def remember(o, name):
    """A different collection was opened: put your cameras and sound into it."""
    global opened
    if name != opened: opened = name; av.apply(o, conf["devices"], conf["music"]["duck"])
def status(o):
    """Everything the panel shows. One part that fails (a plugin missing, replay buffer off) never hides the rest."""
    cols = o.call("GetSceneCollectionList"); safe(lambda: remember(o, cols["currentSceneCollectionName"])); prof = o.call("GetProfileList")
    st = safe(lambda: o.call("GetStreamStatus"), {}); stats = safe(lambda: o.call("GetStats"), {})
    service, has = safe(lambda: main_key(o), ("Main", False))
    vs = safe(lambda: vendor(o, "aitum-vertical-canvas", "status"), {}) if conf["go_vertical"] else {}
    plats = [dict(name=service, ready=has, main=True)] + [dict(name=n, ready=k and e) for n, k, e in extra_outputs(prof["currentProfileName"])] \
          + [dict(name=n, ready=k and e, vertical=True) for n, k, e in vertical_outputs()]
    inputs = {i["inputName"]: i for i in o.call("GetInputList")["inputs"]}
    get = lambda n: safe(lambda: o.call("GetInputSettings", inputName=n)["inputSettings"], {}) if n in inputs else {}
    scenes = safe(lambda: o.call("GetSceneList")["scenes"], [])
    return dict(open=True, collection=cols["currentSceneCollectionName"], collections=cols["sceneCollections"],
        profile=prof["currentProfileName"], profiles=prof["profiles"], live=st.get("outputActive", False), timecode=st.get("outputTimecode", "00:00:00"),
        recording=safe(lambda: o.call("GetRecordStatus")["outputActive"], False), replay=replay_on(o),
        scene=safe(lambda: o.call("GetCurrentProgramScene")["sceneName"], ""), vertical_live=bool(vs.get("streaming")), platforms=plats,
        scenes=[x["sceneName"] for x in reversed(scenes) if not x["sceneName"].startswith("[")],
        cameras=safe(lambda: cameras(o), []), camera=get("Webcam").get(plat.CAMKEY, ""), camera2=get("Webcam 2").get(plat.CAMKEY, "") if "Webcam 2" in inputs else None, capture=get("Capture Card").get(plat.CAMKEY, "") if "Capture Card" in inputs else None, window="[Game]" in [x["sceneName"] for x in scenes],
        sound=safe(lambda: av.sound(o, conf), {}), net=dict(address=av.address(), ndi=safe(lambda: av.has_ndi(o), False), cams={str(n): dict(type=conf["devices"].get(f"cam{n}", {}).get("type", "usb"), link=conf["devices"].get(f"cam{n}", {}).get("link", ""), ok=safe(lambda: av.camera_state(o, n), False), usb=get("Webcam" + av.tail(n)).get(plat.CAMKEY, ""), extra=f"No camera {n} yet" in inputs) for n in range(1, av.MAX + 1) if "Webcam" + av.tail(n) in inputs}, most=av.MAX),
        mic_muted=safe(lambda: o.call("GetInputMute", inputName="Mic")["inputMuted"]) if "Mic" in inputs else None,
        fps=round(stats.get("activeFps", 0)), cpu=round(stats.get("cpuUsage", 0)), dropped=st.get("outputSkippedFrames", 0), lag=stats.get("renderSkippedFrames", 0))

def why_closed(e):
    """OBS did not answer. Say why in plain words, so 'closed' only means closed."""
    if not plat.obs_running(): return dict(open=False, running=False, why="OBS is closed")
    try: cfg = json.load(open(os.path.join(PLUG, "obs-websocket", "config.json"), encoding="utf-8"))
    except (OSError, ValueError): cfg = {}
    if cfg and not cfg.get("server_enabled", True): return dict(open=False, running=True, fix="websocket", why="OBS is open, but its remote control is off. Press Fix, then restart OBS.")
    if "password" in str(e): return dict(open=False, running=True, fix="websocket", why="OBS is open, but refused the password. Press Fix, then restart OBS.")
    return dict(open=False, running=True, why="OBS is open and still starting, or busy. Trying again.", detail=str(e)[:200])
# ---- vMix in place of OBS ----
VSET = dict(busy=False, note="", missing=[])
def vm(): return vmix.Vmix(conf["vmix"]["port"])
def vmix_scene(title):
    """Remember which of our scenes is on air, and restart its countdown and entrance."""
    k = next((k for k in vmix.SCENES if vmix.title(k) == title), "")
    if k != MIX["scene"]: MIX["scene"] = k; tell(); push(dict(type="onair", scene=k))
def vmix_status():
    try: r = vmix.status(vm(), conf["vmix"])
    except (OSError, vmix.VmixError) as e: r = vmix.closed(); r.update(why=str(e)) if isinstance(e, vmix.VmixError) else None; return r
    vmix_scene(r["scene"]); return r
def vmix_setup(scenes):
    if VSET["busy"]: return "Already adding"
    v = vm(); v.state(); scenes = [k for k in vmix.SCENES if k in scenes]
    with lock: conf["vmix"]["scenes"] = scenes; save()
    def run():
        try: n, VSET["missing"] = vmix.setup(v, conf["vmix"], scenes, lambda t: VSET.update(note=t)); VSET["note"] = f"Ready: {n} pages in vMix." if not VSET["missing"] else "vMix did not add some pages by itself. Add them by hand with the links below."
        except (OSError, vmix.VmixError) as e: VSET["note"] = str(e)
        finally: VSET["busy"] = False; STAT["at"] = 0
    VSET.update(busy=True, note="Starting", missing=[]); threading.Thread(target=run, daemon=True).start(); return "Adding the pages to vMix"
def vmix_do(d):
    c = d.get("cmd"); v = vm(); key = str(d.get("key", ""))
    if c == "setup": return vmix_setup(list(d.get("scenes") or []))
    if c == "set":
        with lock:
            m = conf["vmix"]
            if "port" in d: m["port"] = max(1, min(65535, int(d["port"])))
            if d.get("overlay") in (1, 2, 3, 4): old, m["overlay"] = m["overlay"], d["overlay"]
            for k in ("cam", "cam2", "mic"):
                if k in d: m["cams"][k] = str(d[k])
            save()
        if "cam" in d or "cam2" in d: vmix.cams(v, conf["vmix"])
        if "overlay" in d and (g := vmix.by(v.state(), vmix.GFX)): v.call(f"OverlayInput{old}Out"); v.call(f"OverlayInput{m['overlay']}In", Input=g["key"])
        return "Saved"
    if c == "graphics":
        s = v.state(); g = vmix.by(s, vmix.GFX); n = conf["vmix"]["overlay"]
        if not g: raise ValueError("Add the pages to vMix first")
        if s["overlays"].get(n) == g["n"]: v.call(f"OverlayInput{n}Out"); return "Live graphics off"
        v.call(f"OverlayInput{n}In", Input=g["key"]); return "Live graphics on"
    if c == "preview": v.call("PreviewInput", Input=key); return "In Preview"
    if c == "cut": v.call("CutDirect", Input=key); return "On air"
    if c == "fade": v.call("Fade", Input=key, Duration=500); return "On air"
    if c == "volume": v.call("SetVolume", Input=key, Value=max(0, min(100, int(d["to"])))); return "Volume set"
    if c == "mute": v.call("AudioOff" if d.get("on") else "AudioOn", Input=key); return "Muted" if d.get("on") else "Sound on"
    if c == "solo": v.call("SoloOn" if d.get("on") else "SoloOff", Input=key); return "Done"
    if c == "ftb": v.call("FadeToBlack"); return "Done"
    if c == "reload":
        for i in v.state()["inputs"]:
            if vmix.ours(i) and i["type"].lower() == "browser": v.call("BrowserReload", Input=i["key"])
        return "Pages reloaded"
    raise ValueError("Unknown command")
def vmix_action(a, d):
    """The buttons you know from Stream control and the dock, for vMix."""
    v = vm(); s = v.state()
    if a == "scene": t = vmix.show(v, d["name"]); vmix_scene(t); return t
    if a == "golive":
        if not s["live"]: v.call("StartStreaming")
        if not wait_for(lambda: v.state()["live"], 15, .5): raise vmix.VmixError("vMix did not start the stream. In vMix, press the small wheel next to Stream and fill in your platform and key.")
        if conf["record_with_stream"] and not s["recording"]: v.call("StartRecording")
        return "Live with vMix"
    if a == "stop":
        if s["live"]: v.call("StopStreaming")
        if s["recording"]: v.call("StopRecording")
        return "Stream and recording stopped"
    if a == "record": v.call("StartStopRecording"); return "Recording toggled"
    if a == "mic":
        m = next((i for i in s["inputs"] if i["key"] == conf["vmix"]["cams"].get("mic")), None)
        if not m: raise vmix.VmixError("Choose your microphone on the vMix page first")
        v.call("AudioOn" if m["muted"] else "AudioOff", Input=m["key"]); return "Mic on" if m["muted"] else "Mic muted"
    if a == "collection": raise vmix.VmixError("With vMix the church scenes are used. Choose OBS at the top to change game.")
    raise vmix.VmixError("This button works with OBS. In vMix, use the vMix page or vMix itself.")
def timer_text():
    T = live["screen"]["timer"]; left = int(round(T["end"] - time.time() if T["run"] else T["left"])); a = abs(left)
    return ("-" if left < 0 else "") + (f"{a // 3600}:{a // 60 % 60:02d}:{a % 60:02d}" if a >= 3600 else f"{a // 60}:{a % 60:02d}")
def feed():
    """What is on screen, as one row, for vMix titles (Data Sources) and other programs."""
    on, st = live["on"], conf["studio"]; g = lambda e, k: str(on.get(e, {}).get(k, "") or "")
    two = on.get("lower", {}).get("two") or {}
    row = dict(verse_ref=g("verse", "ref"), verse_text=g("verse", "text"), verse_version=g("verse", "version"), lyrics=g("lyrics", "text"), name=g("lower", "name"), role=g("lower", "role"), name2=str(two.get("name", "")), role2=str(two.get("role", "")), notes_title=g("notes", "title"), notes=g("notes", "lines"), quote=g("quote", "text"), quote_by=g("quote", "by"),
        announce_title=g("announce", "title"), announce_when=g("announce", "when"), stage_message=live["screen"]["msg"], timer=timer_text(), church=st["church"]["name"], service=st["church"]["service"], sermon=st["church"]["topic"], preacher=st["church"]["preacher"], giving_title=st["giving"]["title"])
    for n, x in enumerate(st["giving"]["items"][:6], 1): row[f"giving{n}_name"] = x["k"]; row[f"giving{n}"] = x["v"]
    return row

STAT = dict(at=0, r=None); stat_lock = threading.Lock()
def obs_status():
    """Cached for a second, so several pages asking at once cost OBS one round of questions."""
    with stat_lock:
        if STAT["r"] and time.time() - STAT["at"] < 1.0: return STAT["r"]
        if conf["mixer"] == "vmix": STAT.update(r=vmix_status(), at=time.time()); return STAT["r"]
        r = None
        for attempt in (1, 2):      # OBS can be slow to answer while a scene loads
            try:
                o = OBS(6)
                try: r = status(o); break
                finally: o.close()
            except (OSError, OBSError, KeyError) as e:
                r = why_closed(e)
                if not r["running"]: break
                time.sleep(.4)
        STAT.update(at=time.time(), r=r); return r
def fix_websocket():
    f = os.path.join(PLUG, "obs-websocket", "config.json")
    try: cfg = json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): cfg = {}
    cfg.update(server_enabled=True, server_port=cfg.get("server_port", 4455))
    if cfg.get("auth_required") and not cfg.get("server_password"): cfg["auth_required"] = False
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(cfg, open(f, "w", encoding="utf-8"), indent=1)
    return "Remote control switched on. Close OBS and open it again."

def listen_device():
    """What to listen to: your choice in the dock, or the microphone OBS uses. Windows knows sound devices by name."""
    want = conf["listen"]["device"]
    try:
        o = OBS(4)
        try: snd = av.sound(o, conf)
        finally: o.close()
    except (OSError, OBSError, KeyError): return "" if want in INKEYS else want
    d = snd.get(want or "mic", {}) if want in INKEYS else None
    if d is None: return next((x["name"] for x in snd.get("mic", {}).get("devices", []) if x["id"] == want), want) if plat.WIN else want
    if plat.WIN: return next((x["name"] for x in d.get("devices", []) if x["id"] == d.get("id") and d.get("id") != "default"), "")
    return d.get("id", "")
INKEYS = ("", "mic", "mixer")
def wait_for(fn, secs, step=.25):
    end = time.time() + secs
    while time.time() < end:
        v = fn()
        if v: return v
        time.sleep(step)
    return None

def go_live(o):
    service, has = main_key(o); prof = o.call("GetProfileList")["currentProfileName"]; notes = []
    if not has:
        raise OBSError(f"No stream key for {service} yet. In OBS open Settings > Stream and connect it first.")
    if not o.call("GetStreamStatus")["outputActive"]: o.call("StartStream")
    if not wait_for(lambda: o.call("GetStreamStatus")["outputActive"], 15):
        raise OBSError(f"OBS could not connect to {service}. Check the stream key and your internet.")
    started = [service]
    for name, key, on in extra_outputs(prof):
        if key and on:
            r = vendor(o, "aitum-multistream", "start_output", name=name)
            (started if r.get("success") else notes).append(name)
    if conf["go_vertical"] and any(k and e for _, k, e in vertical_outputs()):
        vendor(o, "aitum-vertical-canvas", "start_streaming"); started.append("Vertical")
    if not replay_on(o): replay_start(o)
    if conf["record_with_stream"] and not o.call("GetRecordStatus")["outputActive"]: o.call("StartRecord")
    return "Live on " + ", ".join(started) + (". Did not start: " + ", ".join(notes) if notes else "")

def stop_all(o):
    prof = o.call("GetProfileList")["currentProfileName"]
    for name, key, on in extra_outputs(prof):
        if key and on: vendor(o, "aitum-multistream", "stop_output", name=name)
    if vertical_outputs(): vendor(o, "aitum-vertical-canvas", "stop_streaming")
    if o.call("GetStreamStatus")["outputActive"]: o.call("StopStream")
    if replay_on(o): safe(lambda: o.call("StopReplayBuffer"))
    if o.call("GetRecordStatus")["outputActive"]: o.call("StopRecord")
    return "Stream and recording stopped"

def play(files, scene, speed):
    """Play clips in a replay scene, then return to the scene that was on before."""
    o = OBS()
    try:
        before = o.call("GetCurrentProgramScene")["sceneName"]
        for f in files:
            o.call("SetInputSettings", inputName="Replay Clip", inputSettings=dict(local_file=f, is_local_file=True, speed_percent=speed))
            if o.call("GetCurrentProgramScene")["sceneName"] != scene: o.call("SetCurrentProgramScene", sceneName=scene)
            else: o.call("TriggerMediaInputAction", inputName="Replay Clip", mediaAction="OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART")
            state = lambda: o.call("GetMediaInputStatus", inputName="Replay Clip")["mediaState"]
            wait_for(lambda: state() == "OBS_MEDIA_STATE_PLAYING", 5, .1)
            wait_for(lambda: state() in ("OBS_MEDIA_STATE_ENDED", "OBS_MEDIA_STATE_STOPPED", "OBS_MEDIA_STATE_ERROR")
                     or o.call("GetCurrentProgramScene")["sceneName"] != scene, 150, .2)
            if o.call("GetCurrentProgramScene")["sceneName"] != scene: break    # you moved on yourself
        else: o.call("SetCurrentProgramScene", sceneName=before if before != scene else "03 Gameplay")
        time.sleep(2)   # let the transition finish, then forget the file so OBS never complains if you delete it
        o.call("SetInputSettings", inputName="Replay Clip", inputSettings=dict(local_file=""))
    finally: o.close()

def replay(o, slow):
    if not replay_lock.acquire(blocking=False): return "A replay is already playing"
    try:
        if not replay_on(o):
            ok = replay_start(o); replay_lock.release()
            if not ok: raise OBSError("Replay buffer is switched off in this OBS profile. In OBS open Settings, Output, Replay Buffer and tick Enable.")
            return "Replay was off, so I turned it on. Press again after the next big moment."
        def last():
            try: return o.call("GetLastReplayBufferReplay").get("savedReplayPath")
            except OBSError: return None
        old = last(); o.call("SaveReplayBuffer")
        new = wait_for(lambda: (lambda p: p if p and p != old and os.path.exists(p) else None)(last()), 8)
        if not new: raise OBSError("OBS did not save the replay")
        dest = os.path.join(ROOT, "Replays", os.path.basename(new)); os.makedirs(os.path.dirname(dest), exist_ok=True); shutil.move(new, dest)
    except BaseException:
        if replay_lock.locked(): replay_lock.release()
        raise
    def run():
        try: play([dest], "12 Slow-Mo Replay" if slow else "11 Instant Replay", 50 if slow else 100)
        except (OSError, OBSError) as e: print("replay:", e, flush=True)
        finally: replay_lock.release()
    threading.Thread(target=run, daemon=True).start()
    return "Replay saved and playing"

def highlights(o):
    files = sorted(glob.glob(os.path.join(ROOT, "Replays", "*.*")), key=os.path.getmtime)[-5:]
    if not files: raise OBSError("No replays saved yet")
    if not replay_lock.acquire(blocking=False): return "A replay is already playing"
    def run():
        try: play(files, "13 Highlights", 100)
        except (OSError, OBSError) as e: print("highlights:", e, flush=True)
        finally: replay_lock.release()
    threading.Thread(target=run, daemon=True).start()
    return f"Playing your last {len(files)} replays"

SCR = dict(room=("[Screen] Room", "Room Screen Page", "Naija Room Screen"), stage=("[Screen] Stage", "Stage Screen Page", "Naija Stage Screen"))
OTHER = ("Other Screen", "Other Screen Page", "Other Screen NDI")
def page_in(o, scene, name, url, have=None):
    """A scene with one full-size web page in it. Made if missing; the link is set again if it changed."""
    have = av.scene_names(o) if have is None else have
    if scene not in have: o.call("CreateScene", sceneName=scene)
    if name in av.names(o):
        if o.call("GetInputSettings", inputName=name)["inputSettings"].get("url") != url: o.call("SetInputSettings", inputName=name, inputSettings=dict(url=url))
        if not any(i["sourceName"] == name for i in o.call("GetSceneItemList", sceneName=scene)["sceneItems"]): av.fill(o, scene, o.call("CreateSceneItem", sceneName=scene, sourceName=name)["sceneItemId"])
        return
    av.fill(o, scene, o.call("CreateInput", sceneName=scene, inputName=name, inputKind="browser_source", inputSettings=dict(url=url, width=1920, height=1080, fps=30, fps_custom=True, shutdown=False, restart_when_active=False, webpage_control_level=0))["sceneItemId"])
def screen_scenes(o):
    have = av.scene_names(o)
    for k, (scene, name, _) in SCR.items(): page_in(o, scene, name, f"http://127.0.0.1:{design.PORT}/screen?for={k}", have)
def has_filter(o, source, name):
    try: o.call("GetSourceFilter", sourceName=source, filterName=name); return True
    except OBSError: return False
def ndi_out(o):
    return "ndi_filter" in safe(lambda: o.call("GetSourceFilterKindList")["sourceFilterKinds"], [])
def screen_info():
    """What the second screen card shows: monitors, NDI, screen links and the screen from another computer."""
    R = conf["remote"]; st = remote.state(R); out = dict(mixer=conf["mixer"], links=[dict(room=x["room"], stage=x["stage"]) for x in st["links"]], phones=st["on"], local=dict(room=f"http://127.0.0.1:{design.PORT}/screen?for=room", stage=f"http://127.0.0.1:{design.PORT}/screen?for=stage"))
    if conf["mixer"] == "vmix":
        try: s = vm().state(); out.update(open=True, vmix=dict(room=bool(vmix.by(s, vmix.ROOM)), stage=bool(vmix.by(s, vmix.STAGE))))
        except (OSError, vmix.VmixError) as e: out.update(open=False, why=str(e))
        return out
    try: o = OBS()
    except (OSError, OBSError): return dict(out, open=False)
    try:
        sc = safe(lambda: av.scene_names(o), []); nd = ndi_out(o)
        on = {k: has_filter(o, v[0], "NDI output") for k, v in SCR.items() if v[0] in sc} if nd else {}
        return dict(out, open=True, monitors=[dict(i=m["monitorIndex"], name=m["monitorName"], w=m["monitorWidth"], h=m["monitorHeight"]) for m in safe(lambda: o.call("GetMonitorList")["monitors"], [])],
            made=all(v[0] in sc for v in SCR.values()), ndi=nd, ndi_on=on, ndi_in=safe(lambda: av.has_ndi(o), False), other=OTHER[0] in sc)
    finally: o.close()
def screen_out(d):
    """Send the second screens out: an OBS projector on a monitor or in a window, NDI, or vMix outputs. And bring in a screen from another computer."""
    c = d.get("cmd"); which = d.get("which", "room")
    if c == "vmix":
        v = vm(); s = v.state(); name = vmix.ROOM if which == "room" else vmix.STAGE
        i = vmix.by(s, name) or vmix.add(v, "Browser|" + vmix.link(name), name)
        if not i: raise vmix.VmixError(f"vMix did not add the page by itself. In vMix: Add Input, Web Browser, paste the link from the vMix page and name it {name}.")
        out = d.get("out")
        if out == "fs2": v.call("SetOutputFullscreen2", Value="Input", Input=i["key"]); return f"{name} is on vMix Fullscreen 2. Choose the monitor in vMix: Settings, Outputs."
        if out in ("2", "3", "4"): v.call(f"SetOutput{out}", Value="Input", Input=i["key"]); return f"{name} is on vMix Output {out}. Switch NDI on for that output in vMix: Settings, Outputs / NDI / SRT."
        return f"{name} is in vMix"
    if which not in SCR and c != "other": raise ValueError("Unknown screen")
    o = OBS()
    try:
        if c == "scenes": screen_scenes(o); return "The screen scenes are in OBS: [Screen] Room and [Screen] Stage"
        if c == "projector":
            screen_scenes(o); m = int(d.get("monitor", -1))
            o.call("OpenSourceProjector", sourceName=SCR[which][0], monitorIndex=m)
            return ("Opened in a window. Drag it to the screen you want, then double-click it" if m < 0 else "Showing full screen on that monitor. To close it: right-click it, Close")
        if c == "ndi":
            if not ndi_out(o): raise ValueError("NDI is not installed in OBS. Install DistroAV (the NDI plugin) and the NDI runtime, then restart OBS.")
            screen_scenes(o); scene, _, nd = SCR[which]
            if d.get("on"):
                if not has_filter(o, scene, "NDI output"): o.call("CreateSourceFilter", sourceName=scene, filterName="NDI output", filterKind="ndi_filter", filterSettings=dict(ndi_filter_ndiname=nd))
                return f'Sent on the network by NDI as "{nd}"'
            safe(lambda: o.call("RemoveSourceFilter", sourceName=scene, filterName="NDI output")); return "NDI stopped"
        if c == "other":      # a screen from another computer, as a scene you can put on air
            kind = "ndi" if d.get("kind") == "ndi" else "web"; link = str(d.get("link", "")).strip()[:500]
            if kind == "web" and not re.match(r"https?://", link): raise ValueError("Type a link that starts with http:// or https://")
            if kind == "web":
                page_in(o, OTHER[0], OTHER[1], link)
                if OTHER[2] in av.names(o): safe(lambda: item_show(o, OTHER[0], OTHER[2], False))
                safe(lambda: item_show(o, OTHER[0], OTHER[1], True))
            else:
                if not av.has_ndi(o): raise ValueError("NDI is not installed in OBS. Install DistroAV and the NDI runtime, then restart OBS.")
                if OTHER[0] not in av.scene_names(o): o.call("CreateScene", sceneName=OTHER[0])
                if OTHER[2] not in av.names(o): av.fill(o, OTHER[0], o.call("CreateInput", sceneName=OTHER[0], inputName=OTHER[2], inputKind="ndi_source", inputSettings=dict(ndi_source_name=link, latency=1))["sceneItemId"])
                else: o.call("SetInputSettings", inputName=OTHER[2], inputSettings=dict(ndi_source_name=link))
                safe(lambda: item_show(o, OTHER[0], OTHER[2], True))
                if OTHER[1] in av.names(o): safe(lambda: item_show(o, OTHER[0], OTHER[1], False))
                if not link: return [dict(id=i["itemValue"], name=i["itemName"]) for i in o.call("GetInputPropertiesListPropertyItems", inputName=OTHER[2], propertyName="ndi_source_name")["propertyItems"] if i["itemValue"]]
            with lock: conf["studio"]["screen"].update(other=link, other_kind=kind); save()
            return "The scene Other Screen shows it. Put it on air like any scene."
        raise ValueError("Unknown command")
    finally: o.close()
def item_show(o, scene, source, on):
    i = o.call("GetSceneItemId", sceneName=scene, sourceName=source)["sceneItemId"]
    o.call("SetSceneItemEnabled", sceneName=scene, sceneItemId=i, sceneItemEnabled=on)

def action(a, d):
    if conf["mixer"] == "vmix": return vmix_action(a, d)
    o = OBS()
    try:
        if a in ("replay", "highlights") and "11 Instant Replay" not in [x["sceneName"] for x in o.call("GetSceneList")["scenes"]]:
            raise OBSError("These scenes have no replay. Choose a game first.")
        if a == "golive": return go_live(o)
        if a == "stop": return stop_all(o)
        if a == "scene": o.call("SetCurrentProgramScene", sceneName=d["name"]); STAT["at"] = 0; return d["name"]
        if a == "collection":
            if o.call("GetStreamStatus")["outputActive"] or o.call("GetRecordStatus")["outputActive"]:
                raise OBSError("Stop the stream or recording before you change game")
            if replay_on(o): safe(lambda: o.call("StopReplayBuffer")); time.sleep(1)
            o.call("SetCurrentSceneCollection", sceneCollectionName=d["name"]); return d["name"] + " loaded"
        if a == "profile":
            if o.call("GetStreamStatus")["outputActive"] or o.call("GetRecordStatus")["outputActive"]:
                raise OBSError("Stop the stream or recording before you change quality")
            if replay_on(o): safe(lambda: o.call("StopReplayBuffer")); time.sleep(1)
            o.call("SetCurrentProfile", profileName=d["name"]); return d["name"]
        if a == "record": o.call("ToggleRecord"); return "Recording toggled"
        if a == "replay": return replay(o, bool(d.get("slow")))
        if a == "highlights": return highlights(o)
        if a == "mic": o.call("ToggleInputMute", inputName="Mic"); return "Mic toggled"
        if a == "camera":
            slot = int(d.get("slot") or (2 if d.get("second") else 1))
            if not 1 <= slot <= av.MAX: raise ValueError("Unknown camera")
            d = dict(type="usb", id=d["id"]) if "type" not in d else {k: d[k] for k in ("type", "id", "link", "secret", "sound") if k in d}
            av.set_camera(o, slot, d)
            with lock: conf["devices"][f"cam{slot}"] = d; save()
            return "Waiting for the phone" if d["type"] == "net" and d.get("link") in ("", None, av.PHONE) else "Camera set"
        if a == "addcam":
            n = av.add_camera(o); return f"Camera {n} added. Choose it below; the scene Camera {n} shows it" + (", and All Cameras shows them all" if len(av.slots(o)) >= 3 else "")
        if a == "removecam":
            n = int(d.get("slot", 0)); av.remove_camera(o, n)
            with lock: conf["devices"].pop(f"cam{n}", None); save()
            return f"Camera {n} removed"
        if a == "ndi": return av.ndi_names(o, int(d.get("slot", 1)))
        if a == "hearall":      # hear everything that goes to the stream, or nothing
            on = bool(d.get("on")); have = av.names(o)
            for k, n in av.INPUTS.items():
                if n in have: av.set_sound(o, k, dict(monitor="hear" if on else "off"))
            with lock:
                for k in av.INPUTS: conf["devices"].setdefault(k, {})["monitor"] = "hear" if on else "off"
                save()
            return "You now hear what goes to the stream. Use headphones, or the speakers will echo." if on else "Listening stopped"
        if a == "sound":
            k = d.pop("input")
            if k not in av.INPUTS: raise ValueError("Unknown sound input")
            d = {x: d[x] for x in ("id", "muted", "volume", "offset", "kind", "monitor") if x in d}
            if k == "mixer" and d.get("id") and "muted" not in d: d["muted"] = False      # choosing a mixer switches it on
            av.set_sound(o, k, d)
            with lock: conf["devices"].setdefault(k, {}).update(d); save()
            return "Sound set"
        if a == "capture":
            o.call("SetInputSettings", inputName="Capture Card", inputSettings={plat.CAMKEY: d["id"]}); item_show(o, "[Game]", "Capture Card", True); return "Capture card set"
        if a == "window" and plat.MAC: raise OBSError("On a Mac: in OBS, add a macOS Screen Capture source to the [Game] scene and choose the game window.")
        if a == "window" and plat.WIN:
            o.call("OpenInputPropertiesDialog", inputName="Game Capture"); return "Choose the game in the OBS window. Full-screen games are picked up by themselves."
        if a == "window":
            names = [i["inputName"] for i in o.call("GetInputList")["inputs"]]
            if "Game Window" in names:
                o.call("PressInputPropertiesButton", inputName="Game Window", propertyName="Reload"); return "Choose the window in the pop-up"
            r = o.call("CreateInput", sceneName="[Game]", inputName="Game Window", inputKind="pipewire-screen-capture-source", inputSettings=dict(ShowCursor=False))
            o.call("SetSceneItemTransform", sceneName="[Game]", sceneItemId=r["sceneItemId"], sceneItemTransform=dict(
                positionX=0, positionY=0, boundsType="OBS_BOUNDS_SCALE_INNER", boundsWidth=1920, boundsHeight=1080, boundsAlignment=0))
            return "Choose the window in the pop-up"
        raise OBSError("Unknown action")
    finally: o.close()

def clean(new):
    """Accept only known settings with the right type."""
    out = {}
    for k, v in new.items():
        if k not in DEFAULT or k in ("devices", "music", "youtube_key", "vmix", "church_id", "remote"): continue      # these have their own buttons
        d = DEFAULT[k]
        if type(d) is int: out[k] = max(0, min(36000, int(v)))
        elif type(v) is not type(d): continue
        elif k in SECRET and v and not v.startswith("https://"): raise ValueError("Widget links must start with https://")
        elif k == "studio":
            if len(json.dumps(v)) > 4_000_000: raise ValueError("Too much text")
            out[k] = {**conf["studio"], **{a: b for a, b in v.items() if a in d and type(b) is type(d[a])}}
        elif k == "mixer": out[k] = "vmix" if v == "vmix" else "obs"; STAT["at"] = 0
        elif k == "listen":
            out[k] = {**conf[k], **{a: b for a, b in v.items() if a in d and type(b) is type(d[a])}}; out[k].update(min=max(35, min(99, out[k]["min"])), auto=max(0, min(99, out[k]["auto"])))
            if out[k]["version"] not in scripture.NAMES: out[k]["version"] = "kjv"
        elif k == "platforms": out[k] = [u for u in v if isinstance(u, str) and u.startswith("https://")][:8]
        else: out[k] = v
    return out

TYPES = dict(mjs="text/javascript", md="text/markdown; charset=utf-8", html="text/html; charset=utf-8", css="text/css", js="text/javascript", ttf="font/ttf", svg="image/svg+xml", png="image/png", jpg="image/jpeg", webp="image/webp", mp3="audio/mpeg", m4a="audio/mp4", aac="audio/aac", ogg="audio/ogg", opus="audio/ogg", flac="audio/flac", wav="audio/wav", webm="audio/webm")
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def ok_host(self): return self.headers.get("Host", "") in (f"127.0.0.1:{design.PORT}", f"localhost:{design.PORT}")
    def far(self): return getattr(self.server, "remote", False)
    viewer = False      # a screen that may only look
    def gate(self):
        """True when this request may go on. On this computer: only our own address. From the network: only devices you connected."""
        if not self.far():
            if self.ok_host(): return True
            self.send(403, {"error": "local only"}); return False
        p = urlparse(self.path).path; me = f"{self.connection.getsockname()[0]}:{self.server.server_address[1]}"; html = "text/html; charset=utf-8"
        try: left = max(0, int(self.headers.get("Content-Length", 0)))
        except ValueError: left = 0
        def no(code, body, *a, **k):
            self.close_connection = True
            if 0 < left <= 65536:      # read what was sent first, or the answer is lost
                self.connection.settimeout(5)
                try: self.rfile.read(left)
                except OSError: return False
            self.send(code, body, *a, **k); return False
        if self.headers.get("Host", "") != me or self.headers.get("Origin", "http://" + me) != "http://" + me or not remote.ipaddress.ip_address(self.client_address[0]).is_private: return no(403, {"error": "home network only"})
        R = conf["remote"]; ua = self.headers.get("User-Agent", ""); get = self.command == "GET"; dev = remote.who(R, self.headers.get("Cookie"))
        def welcome(t):
            with lock: save()
            return [("Set-Cookie", f"{remote.COOKIE}={t}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax")]
        if get and p.startswith("/r/"):
            t = None if dev else remote.pair(R, ua, key=unquote(p[3:]) or "-")
            return no(302, b"", extra=[("Location", "/dock")] + (welcome(t) if t else [])) if dev or t else no(401, remote.PAGE, html)
        if not get and p == "/pair" and self.headers.get("X-Naija") == "1":
            n, left = min(left, 1000), 0; self.connection.settimeout(5)
            try: code = str(json.loads(self.rfile.read(n))["code"])
            except (OSError, ValueError, KeyError, TypeError): return no(400, {"error": "Type the 6-digit code"})
            try: t = remote.pair(R, ua, code=code)
            except ValueError as e: return no(429, {"error": str(e)})
            return no(200, {"ok": "Connected"}, extra=welcome(t)) if t else no(401, {"error": "That code is not right. Look at the streaming PC again."})
        if get and p.startswith("/s/"):      # a screen link: this device may show the second screens, and press nothing
            a = (unquote(p[3:]).split("/") + [""])[:2]
            if not remote.viewer(R, key=a[0]): return no(401, remote.PAGE, html)
            return no(302, b"", extra=[("Location", "/screen?for=" + ("stage" if a[1] == "stage" else "room")), ("Set-Cookie", f"{remote.VIEW}={a[0]}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax")])
        if not dev and get and remote.viewer(R, self.headers.get("Cookie")) and (p in ("/screen", "/api/events", "/base.css", "/common.js") or p.startswith(("/media/", "/pic/", "/myfonts/", "/fonts/", "/vid/", "/deck/"))):
            self.viewer = True; return True
        if not dev: return no(401, remote.PAGE, html) if get and p in ("/", "/dock", "/panel", "/studio", "/vmix", "/screen") else no(401, {"error": "This device is not connected. Scan the code on the streaming PC."})
        if p.startswith("/api/remote") or p == "/api/update" and not get: return no(403, {"error": "Do this on the streaming PC itself"})
        if get and p == "/": return no(302, b"", extra=[("Location", "/dock")])
        return True
    def send(self, code, body, ctype="application/json", extra=()):
        if not isinstance(body, bytes): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if not self.gate(): return
        u = urlparse(self.path); p = u.path
        if p == "/api/events": return self.events()
        if p == "/api/settings": return self.send(200, {**{k: v for k, v in conf.items() if k not in ("youtube_key", "remote")}, "churches": churches.every(), "has_youtube_key": bool(conf.get("youtube_key"))})
        if p == "/api/listen": return self.send(200, hear.state())
        if p == "/api/remote": return self.send(200, remote.state(conf["remote"]))
        if p == "/api/screen/out": return self.send(200, screen_info())
        if p == "/api/health": return self.send(200, check_health(False))
        if p == "/api/status":
            r = dict(obs_status()); r.setdefault("cameras", cameras() if not plat.ASK else []); return self.send(200, r)
        if p == "/api/update": return self.send(200, update.check())
        if p == "/api/fonts": return self.send(200, dict(mine=my_fonts(), pc=pc_fonts()))
        if p.startswith("/myfonts/"):
            f = os.path.join(FONTS, os.path.basename(unquote(p[9:])))
            if os.path.isfile(f) and f.lower().endswith(FONT_EXT): return self.send(200, open(f, "rb").read(), {"ttf": "font/ttf", "otf": "font/otf", "woff": "font/woff", "woff2": "font/woff2"}[f.rsplit(".", 1)[-1].lower()], extra=[("Cache-Control", "max-age=3600")])
            return self.send(404, {"error": "not found"})
        if p == "/api/yt":
            q = parse_qs(u.query).get("q", [""])[0]
            return self.send(200, yt_search(q) if q.strip() else dict(videos=[]))
        if p == "/api/bible":
            q = parse_qs(u.query); text, v = q.get("q", [""])[0][:200], q.get("v", ["kjv"])[0]
            try: return self.send(200, heard.search(text, v, q.get("in", ["all"])[0], q.get("how", ["all"])[0], bool(q.get("type"))))
            except ValueError as e: return self.send(200, dict(verses=[], books=[], error=str(e)))
        if p == "/api/bibles": return self.send(200, dict(versions=scripture.versions()))
        if p == "/api/lyrics":
            q = parse_qs(u.query)
            try: return self.send(200, dict(songs=lyrics.search(q.get("t", [""])[0], q.get("a", [""])[0])))
            except ValueError as e: return self.send(200, dict(songs=[], error=str(e)))
        if p == "/api/vmix":
            r = obs_status() if conf["mixer"] == "vmix" else vmix_status()
            return self.send(200, dict(r, setup=VSET, conf=conf["vmix"], mixer=conf["mixer"], links=[dict(key=k, name=vmix.title(k), page=vmix.page(k), link=vmix.link(k), cams=sorted(x[1])) for k, x in vmix.SCENES.items()], gfx=dict(name=vmix.GFX, link=vmix.link(vmix.GFX)), music=dict(name=vmix.MUSIC, link=vmix.link(vmix.MUSIC)), screens=[dict(name=n, link=vmix.link(n)) for n in (vmix.ROOM, vmix.STAGE)]))
        if p in ("/data/live.csv", "/data/live.xml", "/data/live.json"):
            row = feed()
            if p.endswith("json"): return self.send(200, [row])
            if p.endswith("csv"):
                import csv, io
                f = io.StringIO(); w = csv.writer(f); w.writerow(row); w.writerow(row.values()); return self.send(200, ("\ufeff" + f.getvalue()).encode(), "text/csv; charset=utf-8")
            from xml.sax.saxutils import escape
            return self.send(200, ('<?xml version="1.0" encoding="utf-8"?><rows><row>' + "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in row.items()) + "</row></rows>").encode(), "text/xml; charset=utf-8")
        if p.startswith("/church/"):
            a = [unquote(x) for x in p[8:].split("/")]; f = os.path.join(churches.DIR, os.path.basename(a[0]), os.path.basename(a[-1]))
            if len(a) == 2 and os.path.basename(f) in churches.pictures(os.path.dirname(f)): return self.send(200, open(f, "rb").read(), TYPES.get(f.rsplit(".", 1)[-1], "image/png"))
            return self.send(404, {"error": "not found"})
        if p == "/api/levels": return self.send(200, meter.read())
        if p == "/api/music": return self.send(200, dict(music=conf["music"], files=av.songs(), now=playing, folder=av.MUSIC))
        if p.startswith("/music/"): return self.song(av.music_path(unquote(p[7:])))
        if p == "/api/pictures": return self.send(200, dict(pictures=pictures(), cut=cut.state()))
        if p == "/api/videos": return self.send(200, dict(videos=videos(), folder=VIDS))
        if p == "/api/decks": return self.send(200, dict(decks=decks()))
        if p.startswith("/vid/"):
            f = os.path.join(VIDS, os.path.basename(unquote(p[5:])))
            return self.song(f if os.path.isfile(f) and f.lower().endswith(VID_EXT) else None, VTYPES)
        if p.startswith("/deck/"):
            a = [unquote(x) for x in p[6:].split("/")]; f = os.path.join(DECKS, deck_name(a[0]), os.path.basename(a[-1]))
            if len(a) == 2 and os.path.isfile(f) and f.lower().endswith(PICS): return self.send(200, open(f, "rb").read(), TYPES.get(f.rsplit(".", 1)[-1].lower(), "image/png"), extra=[("Cache-Control", "max-age=3600")])
            return self.send(404, {"error": "not found"})
        if p.startswith("/pic/"):
            f = os.path.join(LIB, os.path.basename(unquote(p[5:])))
            if os.path.isfile(f) and f.lower().endswith(PICS): return self.send(200, open(f, "rb").read(), TYPES.get(f.rsplit(".", 1)[-1].lower(), "image/png"), extra=[("Cache-Control", "max-age=3600")])
            return self.send(404, {"error": "not found"})
        if p.startswith("/media/"):
            f = os.path.join(MEDIA, os.path.basename(p))
            if os.path.isfile(f): return self.send(200, open(f, "rb").read(), TYPES.get(f.rsplit(".", 1)[-1], "application/octet-stream"))
            return self.send(404, {"error": "not found"})
        if p in ("/go/alerts", "/go/chat"):
            u = conf["alerts_url" if p.endswith("alerts") else "chat_url"]
            if u and p.endswith("chat"): u = chat_link(u)
            if not u and p.endswith("chat"): u = "/chat.html?" + urlparse(self.path).query
            return self.send(302, b"", extra=[("Location", u)]) if u else self.send(200, b"<!DOCTYPE html><title>No widget</title>", "text/html")
        name = {"/": "panel.html", "/panel": "panel.html", "/studio": "studio.html", "/dock": "dock.html", "/vmix": "vmix.html", "/screen": "screen.html", "/help": "help.html"}.get(p, p.lstrip("/"))
        f = os.path.realpath(os.path.join(WEB, name))
        if not f.startswith(os.path.realpath(WEB) + os.sep) or not os.path.isfile(f): return self.send(404, {"error": "not found"})
        self.send(200, open(f, "rb").read(), TYPES.get(f.rsplit(".", 1)[-1], "application/octet-stream"))
    def song(self, f, types=TYPES):
        """Music and video files, in parts, so a long file starts at once and can be skipped."""
        if not f: return self.send(404, {"error": "not found"})
        size = os.path.getsize(f); a, b = 0, size - 1; m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if m and (m[1] or m[2]):
            a = int(m[1]) if m[1] else max(0, size - int(m[2])); b = min(int(m[2]), size - 1) if m[1] and m[2] else size - 1
            if a > b: return self.send(416, b"", extra=[("Content-Range", f"bytes */{size}")])
        self.send_response(206 if m else 200); self.send_header("Content-Type", types.get(f.rsplit(".", 1)[-1].lower(), "audio/mpeg")); self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes"); self.send_header("Cache-Control", "no-store")
        if m: self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.end_headers(); left = b - a + 1
        try:
            with open(f, "rb") as h:
                h.seek(a)
                while left and (d := h.read(min(left, 1 << 17))): self.wfile.write(d); left -= len(d)
        except OSError: self.close_connection = True      # skipped to another song
    def add_song(self):
        n = int(self.headers.get("Content-Length", 0)); name = av.safe_name(parse_qs(urlparse(self.path).query).get("name", [""])[0])
        if not 0 < n < 400_000_000: self.close_connection = True; return self.send(413, {"error": "That file is too big. Use one under 400 MB."})
        os.makedirs(av.MUSIC, exist_ok=True); dest = os.path.join(av.MUSIC, name); part = dest + ".part"
        with open(part, "wb") as f:
            while n and (d := self.rfile.read(min(n, 1 << 18))): f.write(d); n -= len(d)
        if n: os.remove(part); return
        os.replace(part, dest); music({}); self.send(200, {"ok": name + " added"})
    def events(self):
        # WebSocket, because browsers allow only six ordinary live connections per site.
        key = self.headers.get("Sec-WebSocket-Key")
        origin = self.headers.get("Origin", "")
        if not key or origin not in ((f"http://{self.headers.get('Host')}",) if self.far() else (f"http://127.0.0.1:{design.PORT}", f"http://localhost:{design.PORT}")): return self.send(403, {"error": "local only"})
        self.send_response(101); self.send_header("Upgrade", "websocket"); self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()); self.end_headers()
        def frame(text, op=1):
            b = text.encode(); n = len(b)
            h = bytes([128 | op, n]) if n < 126 else bytes([128 | op, 126]) + struct.pack(">H", n) if n < 65536 else bytes([128 | op, 127]) + struct.pack(">Q", n)
            self.wfile.write(h + b); self.wfile.flush()
        q = queue.Queue(); topics = set() if self.viewer else set(parse_qs(urlparse(self.path).query).get("also", [""])[0].split(",")); me = (q, topics)
        with lock: clients.append(me)
        if "heard" in topics: q.put(hear.state())
        if "music" in topics: q.put(dict(type="music", music=conf["music"], files=av.songs()))
        try:
            ev = dict(type="state", state=public("full" in topics))
            while True:
                frame(json.dumps(ev, ensure_ascii=False))
                while True:
                    try: ev = q.get(timeout=20)
                    except queue.Empty: ev = None
                    if self.far() and not (remote.viewer(conf["remote"], self.headers.get("Cookie")) if self.viewer else remote.who(conf["remote"], self.headers.get("Cookie"))): raise OSError("removed")
                    if ev: break
                    frame("", 9)
        except OSError: pass
        finally:
            self.close_connection = True
            with lock: clients.remove(me)
    def upload(self, kind):
        n = int(self.headers.get("Content-Length", 0))
        if kind not in KINDS: return self.send(404, {"error": "unknown picture"})
        if n > 15_000_000: self.close_connection = True; return self.send(413, {"error": "That picture is too big. Use one under 15 MB."})
        b = self.rfile.read(n); ext = "png" if b[:8] == b"\x89PNG\r\n\x1a\n" else "jpg" if b[:3] == b"\xff\xd8\xff" else "webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else None
        if b and not ext: return self.send(400, {"error": "Use a PNG, JPG or WebP picture"})
        os.makedirs(MEDIA, exist_ok=True)
        for old in glob.glob(os.path.join(MEDIA, kind + ".*")): os.remove(old)
        if b:
            with open(os.path.join(MEDIA, f"{kind}.{ext}"), "wb") as f: f.write(b)
        tell(); self.send(200, {"ok": "Picture saved" if b else "Picture removed"})
    def do_POST(self):
        # The custom header stops other websites from pressing your buttons.
        if not self.gate(): return
        if self.headers.get("X-Naija") != "1": self.close_connection = True; return self.send(403, {"error": "local only"})
        if self.path.startswith("/api/upload/"): return self.upload(self.path[12:])
        if self.path.startswith("/api/pictures/add"):
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n < 30_000_000: self.close_connection = True; return self.send(413, {"error": "Use a picture under 30 MB"})
            b = self.rfile.read(n); ext = ".png" if b[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg" if b[:3] == b"\xff\xd8\xff" else ".webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else None
            if not ext: return self.send(400, {"error": "Use a PNG, JPG or WebP picture"})
            os.makedirs(LIB, exist_ok=True); name = pic_name(os.path.splitext(parse_qs(urlparse(self.path).query).get("name", ["picture"])[0])[0] + ext)
            with open(os.path.join(LIB, name), "wb") as f: f.write(b)
            push(dict(type="pictures", pictures=pictures()), "pictures"); return self.send(200, {"ok": name + " added", "name": name})
        if self.path == "/api/cutout":
            n = int(self.headers.get("Content-Length", 0))
            if n != 320 * 320 * 4: self.close_connection = True; return self.send(400, {"error": "wrong size"})
            try: return self.send(200, cut.mask(self.rfile.read(n)), "application/octet-stream")
            except OSError as e: return self.send(409, {"error": str(e)})
        if self.path.startswith("/api/fonts/add"):
            n = int(self.headers.get("Content-Length", 0)); name = os.path.basename(parse_qs(urlparse(self.path).query).get("name", [""])[0])
            name = re.sub(r"[^\w .()\-]", "", name).strip(" .")[:80]
            if not name.lower().endswith(FONT_EXT): self.close_connection = True; return self.send(400, {"error": "Use a TTF, OTF, WOFF or WOFF2 font file"})
            if not 0 < n < 30_000_000: self.close_connection = True; return self.send(413, {"error": "Use a font file under 30 MB"})
            os.makedirs(FONTS, exist_ok=True)
            with open(os.path.join(FONTS, name), "wb") as f: f.write(self.rfile.read(n))
            tell(); return self.send(200, {"ok": name + " added", "name": name})
        if self.path.startswith("/api/bibles/add"):
            n = int(self.headers.get("Content-Length", 0)); q = parse_qs(urlparse(self.path).query)
            if not 0 < n < 60_000_000: self.close_connection = True; return self.send(413, {"error": "Use a Bible file under 60 MB"})
            try: vid, n, books = scripture.add(self.rfile.read(n), q.get("title", [""])[0] or "file:" + os.path.splitext(q.get("name", [""])[0])[0], q.get("abbr", [""])[0])
            except Exception as e: return self.send(400, {"error": "This Bible file could not be read: " + str(e)[:200]})
            threading.Thread(target=heard.ready, daemon=True).start()      # listening compares with your Bibles too
            tell(); return self.send(200, {"ok": f"{scripture.NAMES[vid]} added: {books} books, {n:,} verses", "id": vid})
        if self.path.startswith("/api/song/file"):
            n = int(self.headers.get("Content-Length", 0)); name = parse_qs(urlparse(self.path).query).get("name", ["song"])[0]
            if not 0 < n < 10_000_000: self.close_connection = True; return self.send(413, {"error": "Use a lyrics file under 10 MB"})
            try: t, x = lyrics.read(name, self.rfile.read(n))
            except Exception as e: return self.send(400, {"error": f"{name}: " + (str(e) if isinstance(e, ValueError) else "this file could not be read")[:200]})
            return self.send(200, add_lyrics(t, x))
        if self.path.startswith("/api/videos/add"):
            n = int(self.headers.get("Content-Length", 0)); name = safe_file(parse_qs(urlparse(self.path).query).get("name", ["video"])[0], VID_EXT, "video")
            if not 0 < n < 4_000_000_000: self.close_connection = True; return self.send(413, {"error": "Use a video under 4 GB"})
            os.makedirs(VIDS, exist_ok=True); dest = os.path.join(VIDS, name); part = dest + ".part"
            with open(part, "wb") as f:
                while n and (b := self.rfile.read(min(n, 1 << 18))): f.write(b); n -= len(b)
            if n: os.remove(part); return
            os.replace(part, dest); tell(); return self.send(200, {"ok": name + " added", "name": name})
        if self.path.startswith("/api/decks/add"):      # one page of slides: a picture, or a PDF page made into a picture in the browser
            n = int(self.headers.get("Content-Length", 0)); q = parse_qs(urlparse(self.path).query)
            if not 0 < n < 30_000_000: self.close_connection = True; return self.send(413, {"error": "Use pictures under 30 MB"})
            b = self.rfile.read(n); ext = ".png" if b[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg" if b[:3] == b"\xff\xd8\xff" else ".webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else None
            if not ext: return self.send(400, {"error": "Slides must be PNG, JPG or WebP pictures, or a PDF"})
            name = deck_name(q.get("deck", ["Slides"])[0]); p = os.path.join(DECKS, name)
            try: page = max(1, min(999, int(q.get("page", ["1"])[0])))
            except ValueError: page = 1
            if q.get("new", [""])[0] == "1" and os.path.isdir(p): shutil.rmtree(p)
            os.makedirs(p, exist_ok=True)
            for old in glob.glob(os.path.join(p, f"{page:03d}.*")): os.remove(old)
            with open(os.path.join(p, f"{page:03d}{ext}"), "wb") as f: f.write(b)
            if q.get("last", [""])[0] == "1": tell()
            return self.send(200, {"ok": f"Page {page} added", "deck": name})
        if self.path.startswith("/api/music/add"):
            try: return self.add_song()
            except ValueError as e: self.close_connection = True; return self.send(400, {"error": str(e)})
        try: d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 5_000_000)) or b"{}")
        except ValueError: return self.send(400, {"error": "bad request"})
        p = self.path
        try:
            if p == "/api/settings":
                with lock: conf.update(clean(d)); save()
                tell(); return self.send(200, {"ok": "Saved"})
            if p == "/api/studio": return self.send(200, {"ok": studio(d)})
            if p == "/api/people": return self.send(200, {"ok": people(d)})
            if p == "/api/remote":
                r = phones(d)
                if d.get("cmd") in ("off", "remove"): tell()      # wakes open phone pages, so a removed device is dropped now
                return self.send(200, {"ok": r})
            if p == "/api/music": return self.send(200, {"ok": music(d)})
            if p == "/api/music/now":
                playing.update(title=str(d.get("title", ""))[:200], at=d.get("at", 0), length=d.get("length", 0))
                if d.get("file") and d["file"] != conf["music"]["file"]: conf["music"]["file"] = str(d["file"]); save()
                push(dict(type="playing", now=playing), "music"); return self.send(200, {"ok": "ok"})
            if p == "/api/listen":
                c = d.get("cmd"); r = hear.install() if c == "install" else hear.stop() if c == "stop" else hear.start(listen_device()) if c == "start" else show_heard(hear.pick(d["id"]), d.get("to")) if c == "show" else \
                    step_verse(1 if d.get("by", 1) > 0 else -1, d.get("to")) if c == "step" else show_verse(d.get("verse") or {}, d.get("v"), d.get("to")) if c == "verse" else None
                if c == "forget": hear.reset(); hear.tell(); r = "Cleared"
                return self.send(200, {"ok": r or "Done"})
            if p == "/api/song/add":
                x = str(d.get("text", "")).strip()[:60000]; x = lyrics.clean(x) if d.get("clean") else x
                t = (str(d.get("title", "")).strip() or x.split("\n")[0])[:160]
                if not t or not x: raise ValueError("That song has no words")
                r = add_lyrics(t, x, d.get("at") if isinstance(d.get("at"), int) else None, bool(d.get("replace")), bool(d.get("show")))
                if d.get("show"): screen(dict(cmd="show", el="lyrics")) if d.get("to") == "screen" else studio(dict(cmd="show", el="lyrics"))
                return self.send(200, r)
            if p == "/api/song/remove":
                with lock:
                    L = conf["studio"]["songs"]; i = int(d["i"])
                    if len(L) < 2: raise ValueError("Keep at least one song")
                    if not 0 <= i < len(L) or L[i]["title"] != d.get("title"): raise ValueError("The list has changed. Try again.")
                    L.pop(i); g = conf["studio"]["song"]; was = g["i"]
                    if was == i: g.update(i=0, slide=0); live["on"].pop("lyrics", None)
                    elif was > i: g["i"] -= 1
                    save()
                tell(); return self.send(200, {"ok": "Song removed"})
            if p == "/api/own":      # paraphrases you type yourself
                with lock:
                    L = conf["studio"]["own"]; c = d.get("cmd"); f = None
                    if c in ("save", "show"):
                        x = d.get("verse") or {}; x = dict(ref=str(x.get("ref", "")).strip()[:80], text=re.sub(r"\n\s*\n\s*", "\n\n", re.sub(r"[ \t\r\f\v]+", " ", str(x.get("text", "")))).strip()[:4000], version=str(x.get("version", "")).strip()[:30])
                        if not x["text"]: raise ValueError("Type the words first")
                        x["ref"] = scripture.tidy(x["ref"])
                        f = ears.own_item(x, -1)
                        if c == "save":
                            k = next((k for k, y in enumerate(L) if y["ref"].lower() == x["ref"].lower() and y["version"] == x["version"]), None) if x["ref"] else None
                            if k is None: L.insert(0, x); del L[500:]
                            else: L[k] = x
                            save()
                    elif c == "remove" and 0 <= int(d["i"]) < len(L) and L[int(d["i"])]["text"] == d.get("text"): L.pop(int(d["i"])); save()
                    else: raise ValueError("Unknown command")
                if c == "show": return self.send(200, {"ok": show_heard(f, d.get("to"))})
                tell(); return self.send(200, {"ok": "Saved" if c == "save" else "Removed"})
            if p == "/api/church": return self.send(200, {"ok": church(d)})
            if p == "/api/screen": return self.send(200, {"ok": screen(d)})
            if p == "/api/screen/out": r = screen_out(d); STAT["at"] = 0; return self.send(200, {"ok": r})
            if p == "/api/vmix": r = vmix_do(d); STAT["at"] = 0; return self.send(200, {"ok": r})
            if p == "/api/videos/remove":
                f = os.path.join(VIDS, os.path.basename(str(d.get("name", ""))))
                if live["on"].get("media", {}).get("file") == os.path.basename(f): studio(dict(cmd="hide", el="media"))
                if os.path.isfile(f) and f.lower().endswith(VID_EXT): os.remove(f)
                tell(); return self.send(200, {"ok": "Video removed"})
            if p == "/api/deck": r = deck(d); return self.send(200, {"ok": r})
            if p == "/api/pictures/remove":
                f = os.path.join(LIB, os.path.basename(str(d.get("name", ""))))
                if os.path.isfile(f) and f.lower().endswith(PICS): os.remove(f)
                push(dict(type="pictures", pictures=pictures()), "pictures"); return self.send(200, {"ok": "Picture removed"})
            if p == "/api/cutout/install": return self.send(200, {"ok": cut.install()})
            if p == "/api/pictures/rename":
                a = os.path.join(LIB, os.path.basename(str(d.get("name", ""))))
                if not os.path.isfile(a): raise ValueError("That picture is gone")
                ext = os.path.splitext(a)[1]; b = pic_name(str(d.get("to", "")).strip() + ext); os.rename(a, os.path.join(LIB, b))
                push(dict(type="pictures", pictures=pictures()), "pictures"); return self.send(200, {"ok": "Renamed to " + b, "name": b})
            if p == "/api/pictures/slideshow":
                if d.get("cmd") == "stop": slideshow(None); studio(dict(cmd="hide", el="picture")); return self.send(200, {"ok": "Slideshow stopped"})
                slideshow([str(x) for x in d.get("files", [])][:200], d.get("secs", 8)); return self.send(200, {"ok": f"Slideshow: {len(SLIDE['files'])} pictures, {SLIDE['secs']} seconds each"})
            if p == "/api/fonts/remove":
                f = os.path.join(FONTS, os.path.basename(str(d.get("name", ""))))
                if os.path.isfile(f) and f.lower().endswith(FONT_EXT): os.remove(f)
                tell(); return self.send(200, {"ok": "Font removed"})
            if p == "/api/youtube_key":
                k = str(d.get("key", "")).strip()
                if k and not re.fullmatch(r"[\w-]{20,60}", k): raise ValueError("That does not look like an API key")
                with lock: conf["youtube_key"] = k; save()
                return self.send(200, {"ok": "YouTube key saved" if k else "YouTube key removed"})
            if p == "/api/bibles/remove":
                scripture.remove(str(d.get("id", "")))
                if conf["listen"]["version"] not in scripture.NAMES: conf["listen"]["version"] = "kjv"; save()
                tell(); return self.send(200, {"ok": "Bible removed"})
            if p == "/api/event":
                if d.get("type") not in ("alert", "hype", "fx", "chat"): return self.send(400, {"error": "unknown event"})
                push(d); return self.send(200, {"ok": "Sent"})
            if p == "/api/health": return self.send(200, health_cmd(d))
            if p == "/api/update":
                if d.get("cmd") != "apply": raise ValueError("Unknown command")
                r = update.apply(); threading.Timer(1.5, update.restart).start(); return self.send(200, r)
            if p == "/api/obs/fix": return self.send(200, {"ok": fix_websocket()})
            if p.startswith("/api/do/"): r = action(p[8:], d); STAT["at"] = 0; return self.send(200, {"ok": r})
            self.send(404, {"error": "not found"})
        except ConnectionRefusedError as e: self.send(503, {"error": str(e) if "vMix" in str(e) else "OBS is not open"})
        except (OBSError, vmix.VmixError, OSError, KeyError, ValueError, TypeError) as e: self.send(409, {"error": str(e)})

def add_lyrics(t, x, at=None, replace=False, use=False):
    """Put a song in your library. A song with the same title gets a number, so the first one is never overwritten, unless you are editing it."""
    with lock:
        L = conf["studio"]["songs"]; i = at if replace and at is not None and 0 <= at < len(L) else next((i for i, s in enumerate(L) if s["title"].lower() == t.lower() and s["text"].strip() == x.strip()), None)
        if i is None:
            base, n = t, 2
            while any(s["title"].lower() == t.lower() for s in L): t = f"{base} ({n})"; n += 1
            L.append(dict(title=t, text=x)); i = len(L) - 1
        else: L[i] = dict(title=t, text=x)
        if use or "lyrics" not in live["on"]: conf["studio"]["song"].update(i=i, slide=0)      # never change the song that is on screen now
        save()
    tell(); return {"ok": t + (" saved" if replace else " added to your songs"), "i": i, "title": t}

def with_obs(fn):
    """Run fn(o) with OBS when it is open, or fn(None) when it is closed."""
    try: o = OBS(4)
    except (OSError, OBSError): return fn(None)
    try: return fn(o)
    finally: o.close()
def check_health(upload): return health.check(upload)
def health_cmd(d):
    c = d.get("cmd")
    if c == "check": return check_health(bool(d.get("upload", True)))
    if c == "fix":
        notes = [health.fix_computer(), with_obs(health.fix_obs)]
        return dict(check_health(False), ok=". ".join(notes))
    if c == "quality": return dict(check_health(False), ok=with_obs(lambda o: health.set_quality(str(d.get("name")), o)))
    if c == "tiktok":
        def go(o):
            if not o: raise OBSError("Open OBS first")
            return health.tiktok(o, bool(d.get("on", True)))
        return dict(ok=with_obs(go))
    raise ValueError("Unknown command")

def hotkeys():
    """Windows: Ctrl+Alt+F8 mic, F9 replay, F10 slow-mo, from inside any game."""
    import ctypes, ctypes.wintypes as wt
    u32 = ctypes.windll.user32
    for i, k in enumerate((0x77, 0x78, 0x79), 1): u32.RegisterHotKey(None, i, 0x4003, k)
    msg = wt.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == 0x0312:
            a, d = {1: ("mic", {}), 2: ("replay", {}), 3: ("replay", {"slow": True})}[msg.wParam]
            try: action(a, d)
            except (OSError, OBSError, KeyError) as e: print("hotkey:", e, flush=True)

if __name__ == "__main__":
    threading.Timer(4, heard.ready).start()      # ready before the first search or sentence
    if os.name == "nt": threading.Thread(target=hotkeys, daemon=True).start()
    ThreadingHTTPServer.allow_reuse_address = os.name != "nt"     # on Windows this would let two copies run at once
    ThreadingHTTPServer.request_queue_size = 256     # a whole scene collection connects at once
    for wait in range(40):      # after an update the old copy needs a moment to let go of the port
        try: s = ThreadingHTTPServer(("127.0.0.1", design.PORT), H); break
        except OSError:
            if wait == 39: raise
            time.sleep(.5)
    s.daemon_threads = True
    if conf["remote"]["on"]:
        try: remote.start(H)
        except ValueError as e: print("phone control:", e, flush=True)
    print(f"Naija Stream on http://127.0.0.1:{design.PORT}", flush=True); s.serve_forever()
