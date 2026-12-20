"""Bible versions, verse lookup, type-ahead search and importing a Bible file.
Built-in versions are in app/bible (index.json gives each one's source and licence). Bibles you import are kept in the Streaming folder under "bibles"."""
import csv, difflib, functools, gzip, io, json, os, re, threading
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

@functools.lru_cache(12)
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
    i = next((i for i, b in enumerate(BOOKS) if b.lower().replace(" ", "").startswith(n)), None)
    if i is None and len(n) >= 4:      # a spelling mistake: "Phillipians", "Revalations"
        hit = difflib.get_close_matches(n, FLAT, 1, .75); i = FLAT.index(hit[0]) if hit else None
    if i is None and 2 <= len(n) <= 5 and n[0].isdigit() is False:      # letters in order: "jhn", "mrk", "gal"
        i = next((i for i, f in enumerate(FLAT) if f[0] == n[0] and re.match(".*?".join(n), f)), None)
    return i

FLAT = [b.lower().replace(" ", "") for b in BOOKS]
def is_ref(q): m = REF.match(q) or re.match(r"^((?:[1-3]\s*)?[^\W\d_][^\d]*?)\.?\s*(\d+)", q); return bool(m and book(m[1]) is not None)
def tidy(q):
    """A typed reference in the app's own style: 'jhn 3.16-17' -> 'John 3:16-17'. Anything else stays as typed."""
    m = REF.match(q or ""); i = book(m[1]) if m else None
    return q if i is None else f"{label(i)} {m[2]}" + (f":{m[3]}" if m[3] else "") + (f"-{m[4]}" if m[4] else "")
def place(q):
    """'John 3:16' -> (book, chapter, verse), or None."""
    m = REF.match(q or ""); i = book(m[1]) if m else None
    return None if i is None else (i, int(m[2]), int(m[3] or 1))
def label(i): return "Psalm" if BOOKS[i] == "Psalms" else BOOKS[i]
def verse(v, i, c, n, t): return dict(ref=f"{label(i)} {c}:{n}", book=label(i), chapter=c, verse=n, text=t, version=NAMES[v])
REF = re.compile(r"^\s*((?:[1-3]|i{1,3}|1st|2nd|3rd)?\s*[^\W\d_][^\d]*?)\.?\s*(\d+)(?:\s*[:. ]\s*(\d+)(?:\s*[-–]\s*(\d+))?)?\s*$", re.I)

def find(q, v="kjv"):
    """One reference, or several verses of a chapter: 'John 3:16,18-20'."""
    m = re.match(r"^(.*?\d+\s*:\s*)(\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)+)\s*$", q)
    if m: return [x for p in m[2].split(",") for x in _find(m[1] + p.strip(), v)]
    return _find(q, v)
def _find(q, v="kjv"):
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

def words(q, v, most=30, lo=0, hi=66, exact=False):
    """Verses with all these words: the exact phrase first, then whole words, then parts of words. exact: only the phrase."""
    q = re.sub(r"[’‘`]", "'", q.lower()).strip(' "'); ws = re.findall(r"[^\W_]+(?:'[^\W_]+)?", q)
    if not ws: return []
    phrase = re.compile(r"(?<![^\W_])" + r"[\W_]+".join(map(re.escape, ws)) + ("(?![^\\W_])" if exact else "")); whole = [re.compile(rf"(?<![^\W_]){re.escape(w)}(?![^\W_])") for w in ws]; hits = []
    for k, (i, c, n, low) in enumerate(_flat(v)):
        if lo <= i < hi and all(w in low for w in ws):
            rank = 0 if phrase.search(low) else 1 if all(w.search(low) for w in whole) else 2
            if rank == 0 or not exact: hits.append((rank, len(low) if rank and len(ws) > 1 else 0, k, i, c, n))
    b = bible(v); return [verse(v, i, c + 1, n + 1, b[i][c][n]) for _, _, _, i, c, n in sorted(hits)[:most]]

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
        hits.sort(key=lambda i: (BOOKS[i] != "John" or not "john".startswith(key), i))      # "jo" is most often John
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

def _text(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"): return data.decode("utf-16", errors="replace").lstrip()
    try: return data.decode("utf-8-sig").lstrip()
    except UnicodeDecodeError: return data.decode("cp1252", errors="replace").lstrip()
_num = lambda x: int(m[0]) if (m := re.search(r"\d+", str(x or ""))) else 0
NOTES = {"note", "notes", "footnote", "f", "x", "xref", "gram", "caption", "title", "s", "h", "remark", "prolog"}      # words that are not part of the verse
_tag = lambda e: e.tag.rsplit("}", 1)[-1].lower() if isinstance(e.tag, str) else ""

def _xml(t):
    """Any XML Bible: books that hold chapters that hold verses, whatever they are called, or verse marks in running text (OSIS, USFX)."""
    import xml.etree.ElementTree as ET
    head = t[:20000]
    if "<!ENTITY" in head or "<!DOCTYPE" in head and "[" in head.split("<!DOCTYPE", 1)[1].split(">", 1)[0]: raise ValueError("This XML file is not allowed")
    t = re.sub(r"^<\?xml[^>]*\?>", "", t)
    try: root = ET.fromstring(t)
    except ET.ParseError:      # common mistakes in shared files: a bare & and stray control characters
        try: root = ET.fromstring(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", re.sub(r"&(?!#?\w+;)", "&amp;", t)))
        except ET.ParseError as e: raise ValueError(f"The XML file is damaged (line {e.position[0]})") from None
    low = lambda e: {k.rsplit("}", 1)[-1].lower(): v for k, v in e.attrib.items()}
    a = low(root); name = a.get("biblename") or a.get("translation") or a.get("name") or a.get("title") or a.get("n") or ""
    def said(e):      # the words, without footnotes
        out = [e.text or ""]
        for x in e:
            if _tag(x) not in NOTES: out.append(said(x))
            out.append(x.tail or "")
        return "".join(out)
    rows = []; B, C, V = {"biblebook", "book", "b"}, {"chapter", "c", "chap"}, {"vers", "verse", "v"}
    def number(e, *keys): x = low(e); return next((x[k] for k in keys if x.get(k)), "")
    books = [e for e in root.iter() if _tag(e) in B and any(_tag(x) in C for x in e)]
    for k, bk in enumerate(books):
        x = low(bk); i = next((i for i in (_book_of(x[n]) for n in ("bnumber", "number", "num", "code", "id", "osisid", "bname", "name", "n", "bsname", "abbr", "title") if x.get(n)) if 0 <= i < 66), k)
        for ck, ch in enumerate([e for e in bk if _tag(e) in C], 1):
            c = _num(number(ch, "cnumber", "number", "num", "n", "id", "name").split(".")[-1]) or ck
            for vk, vs in enumerate([e for e in ch.iter() if _tag(e) in V], 1):
                if not (number(vs, "sid", "eid") and not said(vs)): rows.append((i, c, _num(number(vs, "vnumber", "number", "num", "n", "id", "osisid", "name").split(".")[-1]) or vk, said(vs)))
    if sum(1 for r in rows if r[3].strip()) < 1000:      # marks in running text: <verse osisID="Gen.1.1"/> words, or <v id="1"/> words <ve/>
        rows = []; at = [0, 0, 0]; buf = []
        def flush():
            if at[2] and buf: rows.append((at[0], at[1], at[2], "".join(buf)))
            buf.clear()
        def walk(e):
            g, x = _tag(e), low(e)
            if g in NOTES: return
            if g in B and x.get("id"): flush(); at[:] = [_book_of(x["id"]), 0, 0]
            elif g in C and (n := x.get("osisid") or x.get("sid") or x.get("id") or x.get("number")):
                flush(); at[1:] = [_num(n.split(".")[-1].split(" ")[-1]), 0]
            elif g in V:
                n = x.get("osisid") or x.get("sid") or ""; p = re.split(r"[.: ]", n.split()[0] if "." in n else n)
                if x.get("eid"): flush(); at[2] = 0
                elif len(p) == 3: flush(); at[:] = [_book_of(p[0]), _num(p[1]), _num(p[2])]
                elif n := x.get("id") or x.get("number") or x.get("n"): flush(); at[2] = _num(n)
            elif g == "ve": flush(); at[2] = 0
            buf.append(e.text or "")
            for y in e: walk(y); buf.append(y.tail or "")
            if g in V and (e.text or len(e)): flush(); at[2] = 0
        walk(root); flush()
    for e in root.iter():
        if not name and _tag(e) in ("title", "name") and e.text: name = e.text
    return rows, name

def _usfm(t):
    """USFM, the Bible translators' text format: \\id GEN, \\c 1, \\v 1 words."""
    rows = []; b = c = 0
    t = re.sub(r"\\(f|x|fe)\s.*?\\\1\*", "", t, flags=re.S); t = re.sub(r"\|[^\\]*(?=\\w\*)", "", t)
    for m in re.finditer(r"\\(id|c|v)\s+(\S+)([^\\]*(?:\\(?!id\s|c\s|v\s)[^\\]*)*)", t):
        if m[1] == "id": b, c = _book_of(m[2][:3]), 0
        elif m[1] == "c": c = _num(m[2])
        else: rows.append((b, c, _num(m[2]), re.sub(r"\\(s\d?|r|d|ms\d?|mr)\s[^\n\\]*", " ", m[3])))
    return [(b, c, v, re.sub(r"\\\+?\w+\*?", " ", x)) for b, c, v, x in rows]

LINE = re.compile(r"^\W{0,2}((?:[1-3]|I{1,3})?\s?[^\W\d_][^\d:]{0,24}?)\.?\s+(\d+)\s*[:.]\s*(\d+)[\s.:|\-–]*(.+)$")
def _lines(t):
    """Plain text. 'Genesis 1:1 In the beginning', or a heading 'Genesis 1' and then '1 In the beginning'."""
    rows = []; b = c = None; known = {}
    for line in t.splitlines():
        line = line.strip()
        if m := LINE.match(line):
            if m[1] not in known: known[m[1]] = _book_of(m[1])
            if known[m[1]] >= 0: rows.append((known[m[1]], int(m[2]), int(m[3]), m[4])); continue
        if (m := re.match(r"^(?:chapter\s+)(\d+)$", line, re.I)) and b is not None: c = int(m[1])
        elif (m := re.match(r"^((?:[1-3]\s?)?[^\W\d_][^\d]{1,24}?)(?:\s+(?:chapter\s+)?(\d+))?$", line)) and (i := next((i for i, n in enumerate(BOOKS) if n.lower() == m[1].lower() or label(i).lower() == m[1].lower()), None)) is not None: b, c = i, int(m[2] or 0)
        elif (m := re.match(r"^\[?(\d+)\]?[.:)]?\s+(.+)$", line)) and b is not None and c: rows.append((b, c, int(m[1]), m[2]))
    return rows

def _table(t):
    """A table saved as CSV or TSV: book, chapter, verse, text, in that order or named in the first row."""
    sep = max("\t,;|", key=t[:5000].count); R = [r for r in csv.reader(io.StringIO(t), delimiter=sep) if len(r) >= 4]
    if len(R) < 1000: return []
    h = [x.strip().lower() for x in R[0]]; col = lambda names: next((k for k, x in enumerate(h) if x in names), None)
    at = [col({"book", "b", "book_id", "book_number", "bookname", "book name", "book_name"}), col({"chapter", "c", "chapter_number"}), col({"verse", "v", "verse_number", "versenum"}), col({"text", "t", "scripture", "verse_text", "content"})]
    if None in at: at = next(([k, k + 1, k + 2, k + 3] for k in range(len(R[1]) - 3) if R[1][k + 1].strip().isdigit() and R[1][k + 2].strip().isdigit() and not R[1][k + 3].strip().isdigit()), None)
    return [(_book_of(r[at[0]]), _num(r[at[1]]), _num(r[at[2]]), r[at[3]]) for r in R if len(r) > max(at)] if at else []

def _json(t):
    d = json.loads(t); rows = []; name = ""
    if isinstance(d, dict):
        meta = d.get("metadata") if isinstance(d.get("metadata"), dict) else d; name = next((str(meta[k]) for k in ("name", "translation", "title", "version") if isinstance(meta.get(k), str)), "")
    if isinstance(d, list) and len(d) == 66 and all(isinstance(x, list) for x in d): return [(i, c + 1, v + 1, x) for i, bk in enumerate(d) for c, ch in enumerate(bk) for v, x in enumerate(ch) if isinstance(x, str)], ""
    g = lambda r, *k: next((r[x] for x in k if x in r), None); each = lambda x: x.items() if isinstance(x, dict) else enumerate(x, 1)
    flat = d.get("verses") if isinstance(d, dict) else d
    if isinstance(flat, list) and flat and isinstance(flat[0], dict) and g(flat[0], "chapter", "c") is not None and not isinstance(g(flat[0], "chapter", "c"), (list, dict)):
        return [(_book_of(g(r, "book", "book_id", "book_name", "b")), _num(g(r, "chapter", "c")), _num(g(r, "verse", "v")), str(g(r, "text", "t") or "")) for r in flat if isinstance(r, dict)], name
    books = g(d, "books", "bible") if isinstance(d, dict) and g(d, "books", "bible") else d      # books that hold chapters that hold verses, as lists or names
    for k, bk in each(books):
        i = _book_of(g(bk, "name", "book", "abbrev", "id") if isinstance(bk, dict) and "chapters" in bk else k)
        for ck, ch in each(bk["chapters"] if isinstance(bk, dict) and "chapters" in bk else bk if isinstance(bk, (dict, list)) else []):
            c = _num(g(ch, "chapter", "number") or ck) if isinstance(ch, dict) and "verses" in ch else _num(ck)
            for vk, x in each(ch["verses"] if isinstance(ch, dict) and "verses" in ch else ch if isinstance(ch, (dict, list)) else []):
                rows.append((i, c, _num(g(x, "verse", "number") or vk), str(g(x, "text", "t") or "")) if isinstance(x, dict) else (i, c, _num(vk), str(x)))
    return rows, name

def parse(data):
    """Nearly every free Bible layout: XML (Zefania, OpenSong, OSIS, USFX, or book, chapter and verse under any name), USFM, JSON, CSV, or plain text. A ZIP may hold one file, or one file for each book."""
    if data[:4] == b"PK\x03\x04":
        import zipfile
        z = zipfile.ZipFile(io.BytesIO(data)); names = [n for n in z.infolist() if not n.is_dir() and re.search(r"\.(xml|json|txt|csv|tsv|usfm|sfm|usfx|osis|usx)$", n.filename, re.I)]
        if not names or sum(n.file_size for n in names) > 200_000_000: raise ValueError("There is no Bible file in this ZIP")
        if len(names) > 1 and all(re.search(r"\.(usfm|sfm|txt)$", n.filename, re.I) for n in names): return _rows("\n".join(_text(z.read(n)) for n in sorted(names, key=lambda n: n.filename)))
        return _rows(_text(z.read(max(names, key=lambda n: n.file_size))))
    return _rows(_text(data))
def _rows(t):
    name = ""
    if t.startswith("<"): rows, name = _xml(t)
    elif t.startswith(("[", "{")) and not re.match(r"\[\d+\]", t): rows, name = _json(t)
    elif re.search(r"^\\(id|c|v) ", t, re.M): rows = _usfm(t)
    else: rows = max(_lines(t), _table(t), key=len)
    return _from_rows(rows), re.sub(r"\s+", " ", name or "").strip()

KNOWN = ((r"amplified|\bamp\b", "Amplified Bible", "AMP"), (r"new king james|\bnkjv?\b", "New King James Version", "NKJV"), (r"new international|\bniv\b", "New International Version", "NIV"), (r"new living|\bnlt\b", "New Living Translation", "NLT"),
         (r"english standard|\besv\b", "English Standard Version", "ESV"), (r"message|\bmsg\b", "The Message", "MSG"), (r"good news|\bgnt\b|\bgnb\b", "Good News Translation", "GNT"), (r"passion|\btpt\b", "The Passion Translation", "TPT"), (r"new american standard|\bnasb\b", "New American Standard Bible", "NASB"))
def naming(name, abbr):
    """A clean name and short label, from the file's own title: 'English NKJ 1982' is shown as NKJV."""
    k = re.sub(r"(?<=[a-z])(?=[A-Z])|[_\-.]+", " ", re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", name)).lower()
    hit = next(((n, a) for p, n, a in KNOWN if re.search(p, k)), None)
    return (hit[0], abbr or hit[1]) if hit else (re.split(r"\s+-\s+Copyright|\s*©", name)[0][:60], abbr)

def add(data, name="", abbr=""):
    """Save a Bible file you have the right to use. Returns its id."""
    b, found = parse(data)
    if not name or name.startswith("file:"):      # no name typed: use the file's own title, or the file name
        n1, a1 = naming(found, abbr) if found else ("", ""); n2, a2 = naming(name[5:], abbr)
        name, abbr = (n1, a1) if a1 or not a2 and n1 else (n2, a2)
    name = re.sub(r"\s+", " ", name or "My Bible").strip()[:60]
    abbr = re.sub(r"[^\w\- ]", "", abbr or "".join(w[0] for w in name.split()[:4])).upper().strip()[:10] or "MINE"
    vid = "my-" + (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "bible")
    with LOCK:
        os.makedirs(MINE, exist_ok=True)
        with gzip.open(os.path.join(MINE, vid + ".json.gz"), "wt", encoding="utf-8") as f: json.dump(b, f, ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join(MINE, vid + ".meta.json"), "w", encoding="utf-8") as f: json.dump(dict(id=vid, name=name, abbr=abbr, lang=""), f)
        refresh()
    return vid, sum(1 for bk in b for ch in bk for v in ch if v), sum(1 for bk in b if bk)

def remove(vid):
    if not re.fullmatch(r"my-[a-z0-9-]+", vid or ""): raise ValueError("Only Bibles you added yourself can be removed")
    with LOCK:
        for x in (".json.gz", ".meta.json"):
            try: os.remove(os.path.join(MINE, vid + x))
            except FileNotFoundError: pass
        refresh()
