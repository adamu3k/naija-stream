"""Bible versions, verse lookup, type-ahead search and importing a Bible file.
Built-in versions are in app/bible (index.json gives each one's source and licence). Bibles you import are kept in the Streaming folder under "bibles"."""
import functools, gzip, json, os, re, threading
import plat
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bible")
MINE = os.path.join(plat.ROOT, "bibles")
BOOKS = """Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth 1_Samuel 2_Samuel 1_Kings 2_Kings 1_Chronicles 2_Chronicles Ezra Nehemiah
Esther Job Psalms Proverbs Ecclesiastes Song_of_Solomon Isaiah Jeremiah Lamentations Ezekiel Daniel Hosea Joel Amos Obadiah Jonah Micah Nahum Habakkuk
Zephaniah Haggai Zechariah Malachi Matthew Mark Luke John Acts Romans 1_Corinthians 2_Corinthians Galatians Ephesians Philippians Colossians
1_Thessalonians 2_Thessalonians 1_Timothy 2_Timothy Titus Philemon Hebrews James 1_Peter 2_Peter 1_John 2_John 3_John Jude Revelation""".split()
BOOKS = [b.replace("_", " ") for b in BOOKS]
CODES = """GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL
MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV""".split()
ALIAS = dict(SOL="SNG", EZE="EZK", JOE="JOL", NAH="NAM", MAR="MRK", JOH="JHN", PHI="PHP", JAM="JAS", **{"1JO": "1JN", "2JO": "2JN", "3JO": "3JN"})      # other spellings of the book codes
SHORT = dict(gn="Genesis", ex="Exodus", lv="Leviticus", nm="Numbers", dt="Deuteronomy", jdg="Judges", jg="Judges", ps="Psalms", psalm="Psalms", pr="Proverbs", prv="Proverbs",
    sos="Song of Solomon", songofsongs="Song of Solomon", song="Song of Solomon", canticles="Song of Solomon", mt="Matthew", mk="Mark", lk="Luke", jn="John", jhn="John", rm="Romans",
    ph="Philippians", phil="Philippians", php="Philippians", phm="Philemon", jm="James", jas="James", rv="Revelation", revelations="Revelation", ecc="Ecclesiastes",
    hb="Hebrews", jude="Jude", jud="Jude", ezk="Ezekiel", eze="Ezekiel", nam="Nahum", zep="Zephaniah", zec="Zechariah")
SHORT |= {"1jn": "1 John", "2jn": "2 John", "3jn": "3 John"}
LOCK = threading.Lock()

def _index():
    out = json.load(open(os.path.join(HERE, "index.json"), encoding="utf-8"))
    for f in sorted(os.listdir(MINE)) if os.path.isdir(MINE) else []:
        if f.endswith(".meta.json"):
            try: out.append(dict(json.load(open(os.path.join(MINE, f), encoding="utf-8")), mine=True))
            except (OSError, ValueError): pass
    return out
VERSIONS = _index()
NAMES = {v["id"]: v["abbr"] for v in VERSIONS}      # id -> short label shown on screen
def refresh():
    global VERSIONS
    VERSIONS = _index(); NAMES.clear(); NAMES.update({v["id"]: v["abbr"] for v in VERSIONS}); bible.cache_clear(); _flat.cache_clear()
def versions(): return [dict(id=v["id"], name=v["name"], abbr=v["abbr"], lang=v.get("lang", ""), mine=bool(v.get("mine"))) for v in VERSIONS]

@functools.lru_cache(3)
def bible(v):
    if v not in NAMES: raise ValueError("Unknown Bible version")
    mine = any(x["id"] == v and x.get("mine") for x in VERSIONS)
    with gzip.open(os.path.join(MINE if mine else HERE, v + ".json.gz"), "rt", encoding="utf-8") as f: return json.load(f)

@functools.lru_cache(2)
def _flat(v):
    """Every verse once, in lower case, for fast word search."""
    return [(i, c, n, re.sub(r"[’‘`]", "'", t.lower())) for i, bk in enumerate(bible(v)) for c, ch in enumerate(bk) for n, t in enumerate(ch) if t]

def book(name):
    n = re.sub(r"[^a-z0-9]", "", name.lower())
    n = re.sub(r"^(iii|third|3rd)(?=[a-z])", "3", n); n = re.sub(r"^(ii|second|2nd)(?=[a-z])", "2", n); n = re.sub(r"^(first|1st)(?=[a-z])", "1", n); n = re.sub(r"^i(?=(sam|kin|chr|cor|the|tim|pet|joh))", "1", n)
    if not n: return None
    if n in SHORT: return BOOKS.index(SHORT[n])
    return next((i for i, b in enumerate(BOOKS) if b.lower().replace(" ", "").startswith(n)), None)

def label(i): return "Psalm" if BOOKS[i] == "Psalms" else BOOKS[i]
def verse(v, i, c, n, t): return dict(ref=f"{label(i)} {c}:{n}", book=label(i), chapter=c, verse=n, text=t, version=NAMES[v])
REF = re.compile(r"^\s*((?:[1-3]|i{1,3}|1st|2nd|3rd)?\s*[^\W\d_][^\d]*?)\.?\s*(\d+)(?:\s*[:. ]\s*(\d+)(?:\s*[-–]\s*(\d+))?)?\s*$", re.I)

def find(q, v="kjv"):
    """'John 3:16-18', 'ps 23', '1 cor 13 4' return verses. Anything else searches the words."""
    b = bible(v); m = REF.match(q)
    if m and (i := book(m[1])) is not None:
        if not b[i]: raise ValueError(f"{BOOKS[i]} is not in this Bible")
        c = int(m[2])
        if len(b[i]) == 1 and not m[3] and c > 1: c, first, last = 1, c, c      # "Jude 3"
        else: first = int(m[3] or 1); last = int(m[4] or m[3] or 999)
        if not 1 <= c <= len(b[i]): raise ValueError(f"{BOOKS[i]} has {len(b[i])} chapters")
        ch = b[i][c - 1]
        if not 1 <= first <= len(ch): raise ValueError(f"{BOOKS[i]} {c} has {len(ch)} verses")
        return [verse(v, i, c, n, ch[n - 1]) for n in range(first, min(last, len(ch)) + 1) if ch[n - 1]]
    return words(q, v)

def words(q, v, most=30):
    """Verses with all these words. Verses that have them as one phrase come first."""
    q = re.sub(r"[’‘`]", "'", q.lower()).strip(); ws = re.findall(r"[^\W_]+(?:'[^\W_]+)?", q)
    if not ws: return []
    whole = " ".join(ws); phrase, rest = [], []
    for i, c, n, low in _flat(v):
        if all(w in low for w in ws):
            (phrase if whole in low else rest).append((i, c, n))
            if len(phrase) >= most: break
    b = bible(v); return [verse(v, i, c + 1, n + 1, b[i][c][n]) for i, c, n in (phrase + rest)[:most]]

def suggest(q, v="kjv"):
    """Type-ahead: book names while you type a book, then the verses that fit, or verses with the words."""
    q = q.strip()[:120]; b = bible(v); out = dict(books=[], verses=[])
    if not q: return out
    m = re.match(r"^((?:[1-3]\s*)?[^\W\d_][^\d:]*?)$", q)
    if m:      # only a book name so far, or words
        key = re.sub(r"[^a-z0-9]", "", m[1].lower()); hits = []
        for i, n in enumerate(BOOKS):
            flat = n.lower().replace(" ", "")
            if b[i] and (flat.startswith(key) or re.sub(r"^\d", "", flat).startswith(key) or SHORT.get(key) == n): hits.append(i)
        out["books"] = [dict(name=label(i), chapters=len(b[i])) for i in hits[:8]]
        if not hits and len(key) >= 3 or len(q.split()) > 1 and not (len(q.split()) == 2 and q[0] in "123"): out["verses"] = words(q, v, 12)
        return out
    m = re.match(r"^((?:[1-3]\s*)?[^\W\d_][^\d]*?)\.?\s*(\d+)\s*(?:[:. ]\s*(\d*))?$", q)
    if m and (i := book(m[1])) is not None and b[i]:
        c = int(m[2])
        if not 1 <= c <= len(b[i]): return dict(out, note=f"{BOOKS[i]} has {len(b[i])} chapters")
        ch = b[i][c - 1]; start = m[3] or ""
        nums = [n for n in range(1, len(ch) + 1) if not start or str(n).startswith(start)]
        out["verses"] = [verse(v, i, c, n, ch[n - 1]) for n in nums[:40] if ch[n - 1]]
        return out
    try: out["verses"] = find(q, v)[:20]
    except ValueError as e: out["note"] = str(e)
    return out

# ---- Bible files you add yourself ----
def _from_rows(rows):
    """rows of (book 0-65, chapter, verse, text) -> books, chapters, verses."""
    b = [[] for _ in range(66)]; n = 0
    for i, c, v, t in rows:
        if not (0 <= i < 66 and 0 < c < 200 and 0 < v < 200): continue
        t = re.sub(r"\s+", " ", t or "").strip()
        if not t: continue
        while len(b[i]) < c: b[i].append([])
        ch = b[i][c - 1]
        while len(ch) < v: ch.append("")
        ch[v - 1] = t; n += 1
    if n < 1000: raise ValueError("This file has too few verses to be a Bible, or its layout is unknown")
    return b

def _book_of(x):
    x = str(x or "").strip()
    if x.isdigit(): return int(x) - 1
    k = ALIAS.get(x.upper()[:3], x.upper()[:3])
    if len(x) <= 4 and k in CODES: return CODES.index(k)
    i = book(x); return -1 if i is None else i

def parse(data):
    """Zefania XML, OpenSong XML, OSIS XML, eBible VPL text, or JSON (this app's own, or a list of book, chapter, verse, text)."""
    t = data.decode("utf-8-sig", errors="replace").lstrip()
    if t.startswith("<"):
        import xml.etree.ElementTree as ET
        if "<!ENTITY" in t[:20000] or "<!DOCTYPE" in t[:20000] and "[" in t[:20000].split("<!DOCTYPE", 1)[1].split(">", 1)[0]: raise ValueError("This XML file is not allowed")
        root = ET.fromstring(t); tag = lambda e: e.tag.rsplit("}", 1)[-1].lower(); rows = []; name = root.get("biblename") or root.get("n") or ""
        books = [e for e in root.iter() if tag(e) in ("biblebook", "b")]
        if books:      # Zefania (BIBLEBOOK, CHAPTER, VERS) or OpenSong (b, c, v)
            for k, bk in enumerate(books):
                i = _book_of(bk.get("bnumber")) if bk.get("bnumber") else _book_of(bk.get("n")) if bk.get("n") else k
                for ch in [e for e in bk if tag(e) in ("chapter", "c")]:
                    c = int(re.sub(r"\D", "", ch.get("cnumber") or ch.get("n") or "0") or 0)
                    for vs in [e for e in ch if tag(e) in ("vers", "v")]:
                        rows.append((i, c, int(re.sub(r"\D.*", "", vs.get("vnumber") or vs.get("n") or "0") or 0), "".join(vs.itertext())))
        else:      # OSIS: <verse osisID="Gen.1.1">
            for vs in root.iter():
                if tag(vs) == "verse" and vs.get("osisID"):
                    p = vs.get("osisID").split()[0].split(".")
                    if len(p) == 3 and p[1].isdigit() and p[2].isdigit(): rows.append((_book_of(p[0]), int(p[1]), int(p[2]), "".join(vs.itertext())))
            name = name or next((e.text for e in root.iter() if tag(e) == "title" and e.text), "")
        return _from_rows(rows), name.strip()
    if t.startswith(("[", "{")):
        d = json.loads(t)
        if isinstance(d, list) and len(d) == 66 and all(isinstance(x, list) for x in d):
            return _from_rows((i, c + 1, v + 1, x) for i, bk in enumerate(d) for c, ch in enumerate(bk) for v, x in enumerate(ch) if isinstance(x, str)), ""
        rows = d.get("verses") if isinstance(d, dict) else d
        if not isinstance(rows, list): raise ValueError("Unknown JSON Bible layout")
        g = lambda r, *k: next((r[x] for x in k if x in r), None)
        return _from_rows((_book_of(g(r, "book", "book_id", "book_name", "b")), int(g(r, "chapter", "c") or 0), int(g(r, "verse", "v") or 0), str(g(r, "text", "t") or "")) for r in rows if isinstance(r, dict)), \
            (d.get("metadata", {}).get("name", "") if isinstance(d, dict) and isinstance(d.get("metadata"), dict) else "")
    rows = []
    for line in t.splitlines():      # VPL: "GEN 1:1 In the beginning"
        m = re.match(r"^(\w{3})\s+(\d+):(\d+)\s+(.*)$", line)
        k = ALIAS.get(m[1].upper(), m[1].upper()) if m else ""
        if k in CODES: rows.append((CODES.index(k), int(m[2]), int(m[3]), m[4]))
    return _from_rows(rows), ""

def add(data, name="", abbr=""):
    """Save a Bible file you have the right to use. Returns its id."""
    b, found = parse(data); name = re.sub(r"\s+", " ", name or found or "My Bible").strip()[:60]
    abbr = re.sub(r"[^\w\- ]", "", abbr or "".join(w[0] for w in name.split()[:4])).upper().strip()[:10] or "MINE"
    vid = "my-" + (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "bible")
    with LOCK:
        os.makedirs(MINE, exist_ok=True)
        with gzip.open(os.path.join(MINE, vid + ".json.gz"), "wt", encoding="utf-8") as f: json.dump(b, f, ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join(MINE, vid + ".meta.json"), "w", encoding="utf-8") as f: json.dump(dict(id=vid, name=name, abbr=abbr, lang=""), f)
        refresh()
    return vid

def remove(vid):
    if not re.fullmatch(r"my-[a-z0-9-]+", vid or ""): raise ValueError("Only Bibles you added yourself can be removed")
    with LOCK:
        for x in (".json.gz", ".meta.json"):
            try: os.remove(os.path.join(MINE, vid + x))
            except FileNotFoundError: pass
        refresh()
