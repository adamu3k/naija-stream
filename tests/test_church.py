"""Bible files, lyrics files, church presets and vMix, tested on a throwaway copy. Run: python tests/test_church.py"""
import http.server, io, json, os, shutil, sys, tempfile, threading, time, urllib.parse, urllib.request, uuid, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp(); shutil.copytree(os.path.join(HERE, "..", "app"), os.path.join(TMP, "app"), ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree(os.path.join(HERE, "..", "overlays"), os.path.join(TMP, "overlays"))
sys.path.insert(0, os.path.join(TMP, "app"))
import churches, design, ears, heard, lyrics, scripture as S, server, vmix
bad = 0
def check(name, ok, more=""):
    global bad
    print("PASS" if ok else "FAIL", name, more if not ok else "", flush=True); bad += not ok

# ---- Bible files, each made from the KJV ----
K = S.bible("kjv"); rows = [(b, c, v, t) for b, bk in enumerate(K) for c, ch in enumerate(bk, 1) for v, t in enumerate(ch, 1) if t]
from xml.sax.saxutils import escape as X
def nest(book, chap, verse, wrap='<bible name="Test">%s</bible>'):
    return wrap % "".join(f"<{book(b)}>" + "".join(f"<{chap(b, c)}>" + "".join(f"<{verse(b, c, v)}>{X(t)}</{verse(b, c, v).split()[0]}>" for v, t in enumerate(ch, 1)) + f"</{chap(b, c).split()[0]}>" for c, ch in enumerate(bk, 1)) + f"</{book(b).split()[0]}>" for b, bk in enumerate(K))
F = {
    "book/chapter/verse XML": nest(lambda b: f'book number="{b+1}"', lambda b, c: f'chapter number="{c}"', lambda b, c, v: f'verse number="{v}"'),
    "Zefania": nest(lambda b: f'BIBLEBOOK bnumber="{b+1}" bname="{S.BOOKS[b]}"', lambda b, c: f'CHAPTER cnumber="{c}"', lambda b, c, v: f'VERS vnumber="{v}"', '<XMLBIBLE biblename="Test">%s</XMLBIBLE>'),
    "OpenSong": nest(lambda b: f'b n="{S.BOOKS[b]}"', lambda b, c: f'c n="{c}"', lambda b, c, v: f'v n="{v}"'),
    "OSIS": nest(lambda b: f'div type="book" osisID="{S.CODES[b]}"', lambda b, c: f'chapter osisID="{S.CODES[b]}.{c}"', lambda b, c, v: f'verse osisID="{S.CODES[b]}.{c}.{v}"', '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace"><osisText>%s</osisText></osis>'),
    "USFX": "<usfx>" + "".join(f'<book id="{S.CODES[b]}"><h>{S.BOOKS[b]}</h>' + "".join(f'<c id="{c}"/><p>' + "".join(f'<v id="{v}"/>{X(t)}<f>a footnote</f><ve/>' for v, t in enumerate(ch, 1)) + "</p>" for c, ch in enumerate(bk, 1)) + "</book>" for b, bk in enumerate(K)) + "</usfx>",
    "USFM": "\n".join(f"\\id {S.CODES[b]}\n" + "\n".join(f"\\c {c}\n\\s A heading\n\\p\n" + "\n".join(f"\\v {v} {t}\\f + \\ft a footnote\\f*" for v, t in enumerate(ch, 1)) for c, ch in enumerate(bk, 1)) for b, bk in enumerate(K)),
    "plain text": "\n".join(f"{S.BOOKS[b]} {c}:{v} {t}" for b, c, v, t in rows),
    "text with headings": "\n".join(f"{S.BOOKS[b]} {c}\n" + "\n".join(f"{v} {t}" for v, t in enumerate(ch, 1)) for b, bk in enumerate(K) for c, ch in enumerate(bk, 1)),
    "CSV": "book,chapter,verse,text\n" + "\n".join(f'{S.BOOKS[b]},{c},{v},"{t.replace(chr(34), chr(34) * 2)}"' for b, c, v, t in rows),
    "JSON list": json.dumps([dict(book=S.BOOKS[b], chapter=c, verse=v, text=t) for b, c, v, t in rows]),
    "JSON by name": json.dumps({S.BOOKS[b]: {str(c): {str(v): t for v, t in enumerate(ch, 1)} for c, ch in enumerate(bk, 1)} for b, bk in enumerate(K)}),
}
want = lambda g: (g[42][2][15], g[0][0][0], g[65][21][20], sum(1 for bk in g for ch in bk for v in ch if v))
norm = lambda t: " ".join(t.split())
for n, t in F.items():
    try: g, _ = S.parse(t.encode()); ok = want(g)[3] >= len(rows) - 5 and all(norm(a) == norm(b) for a, b in zip(want(g)[:3], want(K)[:3])); more = str(want(g))[:300]
    except Exception as e: ok, more = False, repr(e)[:200]
    check("Bible file: " + n, ok, more)
z = io.BytesIO(); w = zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED); w.writestr("x/bible.xml", F["Zefania"]); w.close(); check("Bible file: ZIP", want(S.parse(z.getvalue())[0]) == want(S.parse(F["Zefania"].encode())[0]))
check("UTF-16 file", want(S.parse(F["plain text"].encode("utf-16"))[0])[3] > 31000)
for n, b in (("entity bomb", b'<?xml version="1.0"?><!DOCTYPE b [<!ENTITY a "x">]><bible>&a;</bible>'), ("not a Bible", b"hello there")):
    try: S.parse(b); check(n + " refused", False)
    except ValueError: check(n + " refused", True)
check("names from the file", S.naming("English NKJ 1982", "") == ("New King James Version", "NKJV") and S.naming("EnglishNIVBible", "")[1] == "NIV" and S.naming("EnglishAmplifiedBible", "")[1] == "AMP" and S.naming("My church", "") == ("My church", ""))
vid, n, books = S.add(F["book/chapter/verse XML"].encode(), "file:EnglishNLTBible"); check("imported Bible works", books == 66 and S.find("John 3:16", vid)[0]["version"] == S.NAMES[vid])

# ---- search ----
R = lambda q, **k: [x["ref"] for x in heard.search(q, **k)["verses"]]
for q, w in (("jhn 3:16", "John 3:16"), ("phillipians 4:13", "Philippians 4:13"), ("john three sixteen", "John 3:16"), ("the lord is my shepherd", "Psalm 23:1"), ("when i am afraid i will trust in god", "Psalm 56:3"), ("jesus wept", "John 11:35"), ("gal 5:22", "Galatians 5:22")): check("search " + q, R(q)[:1] == [w], str(R(q)[:3]))
check("several references", R("Rom 8:28; John 3:16") == ["Romans 8:28", "John 3:16"] and R("john 3:16,18") == ["John 3:16", "John 3:18"])
check("look in part of the Bible", all(x.split()[0] in ("Matthew", "Mark", "Luke", "John") for x in R("faith", where="gospels")) and heard.search("jo")["books"][0]["name"] == "John")

# ---- a number that is still growing ----
class Push(list):
    def __call__(self, *a): self.append(a)
e = ears.Ears(server.conf, Push(), lambda f: None)
def hear(t, final=False): r = e.ear.references(t, "kjv", final); e.settle(t, r); e.add(r, final)
hear("turn to john chapter three verse six"); first = [i["ref"] for i in e.items]; hear("turn to john chapter three verse sixteen", True)
check("six becomes sixteen", first == ["John 3:6"] and [i["ref"] for i in e.items] == ["John 3:16"], str([i["ref"] for i in e.items]))

# ---- lyrics ----
L = lyrics.clean("[Verse 1]\nG        C\nAmazing [G]grace how sweet the sound\nThat saved a wretch like me\n\nChorus:\nI once was lost\nBut now am found\n\nCCLI Song # 22025\n© Public domain")
check("pasted lyrics tidied", L == "Amazing grace how sweet the sound\nThat saved a wretch like me\n\nI once was lost\nBut now am found", repr(L))
check("ordinary lines are kept", "A" not in lyrics.clean("I am a friend of God\nHe calls me friend").split("\n") and lyrics.clean("Bridge over troubled water\nI will lay me down").count("\n") == 1)
check("LRC", lyrics.read("a.lrc", b"[ti:Song]\n[00:01.00]Line one here\n[00:05.20]Line two here") == ("Song", "Line one here\nLine two here"))
check("OpenLyrics", lyrics.read("a.xml", b'<song xmlns="http://openlyrics.info/namespace/2009/song"><properties><titles><title>Holy</title></titles></properties><lyrics><verse name="v1"><lines>Holy <chord name="D"/>holy holy<br/>Lord God Almighty</lines></verse></lyrics></song>') == ("Holy", "Holy holy holy\nLord God Almighty"))
d = io.BytesIO(); w = zipfile.ZipFile(d, "w"); w.writestr("word/document.xml", '<w:document xmlns:w="x"><w:body><w:p><w:r><w:t>Great is thy</w:t></w:r><w:r><w:t xml:space="preserve"> faithfulness</w:t></w:r></w:p><w:p><w:r><w:t>Morning by morning</w:t></w:r></w:p></w:body></w:document>'); w.close()
check("Word file", lyrics.read("Great.docx", d.getvalue()) == ("Great", "Great is thy faithfulness\nMorning by morning"))

# ---- a pretend vMix that answers like the vMix manual ----
class VM:
    def __init__(self): self.i = [dict(key=str(uuid.uuid4()), type="Capture", title="Camera A", muted=True, layers={}), dict(key=str(uuid.uuid4()), type="Audio", title="Mixer", muted=False, layers={})]; self.on = 1; self.pre = 2; self.over = {}; self.live = self.rec = False; self.log = []; self.browser = True
    def find(self, k): return next(i for n, i in enumerate(self.i, 1) if k in (i["key"], i["title"], str(n)))
    def xml(self):
        n = lambda i: self.i.index(i) + 1
        return "<vmix><version>29.0.0.1</version><edition>Trial</edition><inputs>" + "".join(f'<input key="{i["key"]}" number="{n(i)}" type="{i["type"]}" title="{X(i["title"])}" state="Paused" position="0" duration="0" loop="False" muted="{i["muted"]}" volume="100" solo="False" meterF1="0.02" meterF2="0.1">{X(i["title"])}' + "".join(f'<overlay index="{a-1}" key="{b}"/>' for a, b in i["layers"].items()) + "</input>" for i in self.i) + "</inputs><overlays>" + "".join(f'<overlay number="{k}">{self.over.get(k, "")}</overlay>' for k in range(1, 9)) + f"</overlays><preview>{self.pre}</preview><active>{self.on}</active><fadeToBlack>False</fadeToBlack><recording>{self.rec}</recording><streaming>{self.live}</streaming></vmix>"
    def do(self, q):
        f, k, v = q["Function"], q.get("Input", ""), q.get("Value", ""); self.log.append((f, k, v))
        if f == "AddInput":
            t, x = v.split("|", 1)
            if t != "Browser" or self.browser: self.i.append(dict(key=str(uuid.uuid4()), type=t, title=x, muted=True, layers={}))
        elif f == "SetInputName": self.find(k)["title"] = v
        elif f == "SetLayer": a, b = v.split(","); self.find(k)["layers"][int(a)] = self.find(b)["key"]
        elif f in ("Fade", "CutDirect"): self.on = self.i.index(self.find(k)) + 1
        elif f == "PreviewInput": self.pre = self.i.index(self.find(k)) + 1
        elif f.startswith("OverlayInput"): self.over[int(f[12])] = self.i.index(self.find(k)) + 1 if f.endswith("In") else ""
        elif f in ("AudioOn", "AudioOff"): self.find(k)["muted"] = f == "AudioOff"
        elif f in ("StartStreaming", "StopStreaming"): self.live = f[:5] == "Start"
        elif f in ("StartRecording", "StopRecording"): self.rec = f[:5] == "Start"
        elif f == "StartStopRecording": self.rec = not self.rec
        elif not f.startswith(("SetLayer", "LayerO", "SetVolume", "Solo", "BrowserReload")): raise KeyError(f)
V = VM()
class Fake(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()}; code, b = 200, b"Function completed successfully."
        if q:
            try: V.do(q)
            except Exception as x: code, b = 500, repr(x).encode()
        else: b = V.xml().encode()
        self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
fake = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=fake.serve_forever, daemon=True).start()
design.PORT = 17788; srv = http.server.ThreadingHTTPServer(("127.0.0.1", design.PORT), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def call(p, d=None, raw=None):
    q = urllib.request.Request(f"http://127.0.0.1:{design.PORT}{p}", data=raw if raw is not None else json.dumps(d).encode() if d is not None else None, headers={"X-Naija": "1"})
    try: return json.load(urllib.request.urlopen(q, timeout=60))
    except urllib.error.HTTPError as e: return json.load(e)
call("/api/settings", dict(mixer="vmix")); call("/api/vmix", dict(cmd="set", port=fake.server_port)); cam, mic = V.i[0]["key"], V.i[1]["key"]
call("/api/vmix", dict(cmd="set", cam=cam, mic=mic)); r = call("/api/vmix"); check("vMix connects", r.get("open") and r["mixer"] == "vmix" and r["mic_muted"] is False, str(r)[:200])
def setup():
    call("/api/vmix", dict(cmd="setup", scenes=["starting", "c_live", "c_giving", "c_verse"])); t = time.time()
    while call("/api/vmix")["setup"]["busy"] and time.time() - t < 90: time.sleep(.2)
    return call("/api/vmix")
r = setup(); names = [i["title"] for i in V.i]; giving = next((i for i in V.i if i["title"] == "Naija 12 Giving"), dict(layers={}))
check("vMix pages added", not r["setup"]["missing"] and {"Naija Graphics", "Naija Music", "Naija 01 Service Starting", "Naija 12 Giving", "Naija 12 Giving page"} <= set(names), str(r["setup"]) + str(names))
check("camera placed behind the page", giving["layers"].get(1) == cam and giving["layers"].get(3) == V.find("Naija 12 Giving page")["key"] and any(a[0] == "SetLayer1Rectangle" and a[2] == "64,120,1010,568" for a in V.log) if "key" in giving else False)
check("live graphics on the overlay", V.over.get(4) == names.index("Naija Graphics") + 1); n = len(V.i); setup(); check("adding again adds nothing", len(V.i) == n)
check("vMix scene", call("/api/do/scene", dict(name="10 Scripture Full")).get("ok") == "Naija 10 Scripture Full" and server.public()["mixscene"] == "c_verse")
check("vMix go live and stop", "ok" in call("/api/do/golive", {}) and V.live and V.rec and "ok" in call("/api/do/stop", {}) and not V.live and not V.rec)
check("vMix mic", call("/api/do/mic", {}).get("ok") == "Mic muted" and V.find(mic)["muted"])
check("OBS buttons explain themselves", "error" in call("/api/do/replay", {}))
V.__init__(); V.browser = False; t = time.time(); r = setup(); check("pages to add by hand are listed", len(r["setup"]["missing"]) >= 5 and r["setup"]["missing"][0]["link"].startswith("http"), str(r["setup"])[:200])
fake.shutdown(); fake.server_close(); server.STAT["at"] = 0; r = call("/api/status"); check("closed vMix says so", r["open"] is False and "vMix" in r["why"]); call("/api/settings", dict(mixer="obs"))

# ---- churches ----
st = lambda: server.conf["studio"]; PNG = b"\x89PNG\r\n\x1a\n"
call("/api/settings", dict(studio=dict(church=dict(name="Glorious"), people=[dict(name="Ama", role="Pastor")]))); call("/api/upload/logo", raw=PNG + b"one")
call("/api/church", dict(cmd="new", name="Fire")); check("new church is empty", st()["church"]["name"] == "Fire" and st()["people"][0]["name"] != "Ama" and "logo" not in server.media())
call("/api/settings", dict(studio=dict(people=[dict(name="Kofi", role="Prophet"), dict(name="Esi", role="Deacon")], lower=dict(i=1, style="gold", secs=5)))); call("/api/upload/logo", raw=PNG + b"two")
g = next(c["id"] for c in churches.every() if c["name"] == "Glorious"); f = next(c["id"] for c in churches.every() if c["name"] == "Fire"); logo = lambda: open(os.path.join(churches.MEDIA, "logo.png"), "rb").read()[-3:]
call("/api/studio", dict(cmd="show", el="lower", data=dict(name="Kofi", role="Prophet"))); call("/api/church", dict(cmd="open", id=g))
check("first church comes back", st()["church"]["name"] == "Glorious" and [p["name"] for p in st()["people"]] == ["Ama"] and logo() == b"one" and "lower" not in server.live["on"])
call("/api/church", dict(cmd="open", id=f)); check("second church was kept", [p["name"] for p in st()["people"]] == ["Kofi", "Esi"] and st()["lower"]["i"] == 1 and logo() == b"two")
check("open church cannot be removed", "error" in call("/api/church", dict(cmd="remove", id=f)) and "ok" in call("/api/church", dict(cmd="remove", id=g)) and len(churches.every()) == 1)
check("odd church names are refused", "error" in call("/api/church", dict(cmd="open", id="../app")))

# ---- typed words and songs ----
call("/api/own", dict(cmd="save", verse=dict(ref="jhn 3:16", text="God loved us so deeply that he handed over his one Son", version="Paraphrase"))); check("own paraphrase saved", st()["own"][0]["ref"] == "John 3:16")
check("own paraphrase on screen", "ok" in call("/api/own", dict(cmd="show", verse=st()["own"][0])) and server.live["on"]["verse"]["version"] == "Paraphrase")
check("own words without a reference", "ok" in call("/api/own", dict(cmd="show", verse=dict(ref="", text="Jesus is Lord", version=""))))
r = call("/api/song/add", dict(title="", text="Chorus\nWay maker miracle worker\nPromise keeper", clean=True, show=True)); check("typed lyrics on screen", r.get("title") == "Way maker miracle worker" and server.live["on"]["lyrics"]["text"].startswith("Way maker"), str(r))
n = len(st()["songs"]); r = call("/api/song/file?name=My%20Song.txt", raw=b"First line of song\nSecond line\n\nThird line"); check("lyrics file", r.get("title") == "My Song" and len(st()["songs"]) == n + 1, str(r))
r = call("/api/song/add", dict(title="My Song", text="New words here", at=r["i"], replace=True)); check("song edited", len(st()["songs"]) == n + 1 and st()["songs"][r["i"]]["text"] == "New words here"); call("/api/song/remove", dict(i=r["i"], title="My Song")); check("song removed", len(st()["songs"]) == n)
check("vMix data link", b"Way maker" in urllib.request.urlopen(f"http://127.0.0.1:{design.PORT}/data/live.csv").read())
check("settings hide the key", "youtube_key" not in call("/api/settings")); print("failed:", bad, flush=True); os._exit(bool(bad))
