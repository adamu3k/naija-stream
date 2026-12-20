"""Find song words online. LRCLIB is a free, open lyrics library. Only the words you search for are sent."""
import json, re, urllib.error, urllib.parse, urllib.request
URL = "https://lrclib.net/api/search?"

def split(text):
    """Make slides of two to four lines. Blank lines in the song stay slide breaks."""
    text = re.sub(r"^\[[\d:.]+\]\s*", "", text.replace("\r", ""), flags=re.M)
    out = []
    for part in re.split(r"\n\s*\n", text):
        lines = [x.strip() for x in part.split("\n") if x.strip() and not re.fullmatch(r"[\[(].{0,30}[\])]", x.strip())]
        while lines:
            n = len(lines) if len(lines) <= 4 else 3 if len(lines) in (5, 6) and len(lines) % 2 else 4 if len(lines) % 4 == 0 and max(map(len, lines[:4])) < 34 else 2
            out.append("\n".join(lines[:n])); lines = lines[n:]
    return "\n\n".join(out)

def search(title="", artist=""):
    title, artist = title.strip()[:120], artist.strip()[:120]
    if not title and not artist: raise ValueError("Type a song title or an artist")
    q = dict(track_name=title, artist_name=artist) if title and artist else dict(q=title or artist)
    try:
        with urllib.request.urlopen(urllib.request.Request(URL + urllib.parse.urlencode(q), headers={"User-Agent": "NaijaStream"}), timeout=12) as r: d = json.loads(r.read(6_000_000))
    except (urllib.error.URLError, TimeoutError, ValueError): raise ValueError("The lyrics library did not answer. Check your internet and try again.") from None
    out, seen = [], set()
    for x in d:
        t = x.get("plainLyrics") or x.get("syncedLyrics") or ""; k = re.sub(r"\W", "", t.lower())[:400]
        if not t or k in seen: continue
        seen.add(k); s = split(t); out.append(dict(title=str(x.get("trackName", ""))[:120], artist=str(x.get("artistName", ""))[:120], album=str(x.get("albumName") or "")[:120], slides=s.count("\n\n") + 1, text=s))
    return out[:20]

# ---- lyrics you bring yourself: pasted, typed, or files ----
LABEL = re.compile(r"^\W*(?:(?:pre|post)[- ]?)?(?:verse|chorus|refrain|bridge|intro|outro|ending|tag|interlude|instrumental|vamp|hook|coda|solo|stanza|part|v|c|b)\s*\d*\s*(?:\(?\s*(?:x\s*\d+|\d+\s*x|repeat)\s*\)?)?\W*$", re.I)
FOOT = re.compile(r"^(?:ccli|©|\(c\)|copyright|words and music|written by|for use solely|all rights reserved|www\.|https?://|lyrics (?:from|powered|by)|embed$|you might also like|\d+ contributors?|note: reproduction)", re.I)
CHORD = re.compile(r"^(?:\s*(?:[A-G][#b♯♭]?(?:maj|min|m|dim|aug|sus|add)?\d*(?:sus\d|add\d|[#b]\d+)*(?:/[A-G][#b]?)?|[|/%.\-x\d]+|N\.?C\.?))+\s*$")

def clean(text):
    """Lyrics copied from the internet: drop chords, 'Verse 1' labels and copyright lines, and make slides. A blank line starts a new slide."""
    text = re.sub(r"\[(?:ti|ar|al|by|offset|length|au|re|ve):[^\]]*\]", "", text.replace("\r\n", "\n").replace("\r", "\n"), flags=re.I)
    text = re.sub(r"[\[<]\d+:\d+(?:[.:]\d+)?[\]>]\s*", "", text); text = re.sub(r"\[[A-G][#b]?[^\]\s]{0,8}\]", "", text); out = []      # times, chords in the line
    for line in text.split("\n"):
        line = line.replace("\u200b", "").replace("\xa0", " ").strip()
        if FOOT.match(line): continue
        if LABEL.match(line) or re.fullmatch(r"[\[(][^\])]{0,40}[\])]", line): out.append(""); continue
        if line and CHORD.match(line): continue
        out.append(line)
    return split(re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip())

def _text(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"): return data.decode("utf-16", errors="replace")
    try: return data.decode("utf-8-sig")
    except UnicodeDecodeError: return data.decode("cp1252", errors="replace")

def read(name, data):
    """A lyrics file -> (title, words). Text, LRC, SRT, ChordPro, CCLI SongSelect, OpenLyrics or OpenSong XML, and Word."""
    import io, zipfile, xml.etree.ElementTree as ET
    base, _, ext = name.replace("\\", "/").split("/")[-1].rpartition("."); ext = ext.lower(); base = base or name; title = re.sub(r"[_]+", " ", base).strip()
    tag = lambda e: e.tag.rsplit("}", 1)[-1].lower() if isinstance(e.tag, str) else ""
    if data[:4] == b"PK\x03\x04":
        z = zipfile.ZipFile(io.BytesIO(data))
        if "word/document.xml" not in z.namelist() or z.getinfo("word/document.xml").file_size > 20_000_000: raise ValueError("Use a text, LRC, ChordPro, OpenLyrics or Word (.docx) file")
        t = "\n".join("".join(x.text or "" if tag(x) == "t" else "\n" if tag(x) == "br" else "" for x in p.iter()) for p in ET.fromstring(z.read("word/document.xml")).iter() if tag(p) == "p")
    elif data[:4] in (b"%PDF", b"\xd0\xcf\x11\xe0"): raise ValueError("PDF and old Word files cannot be read. Copy the words and paste them instead.")
    else: t = _text(data)
    if t.lstrip().startswith("<"):
        if "<!ENTITY" in t[:20000]: raise ValueError("This XML file is not allowed")
        try: root = ET.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", t))
        except ET.ParseError: raise ValueError("The XML file is damaged") from None
        title = next((e.text.strip() for e in root.iter() if tag(e) == "title" and e.text and e.text.strip()), title)
        parts = [e for e in root.iter() if tag(e) == "lines"]      # OpenLyrics
        if parts:
            def said(e): return (e.text or "") + "".join(("\n" if tag(x) == "br" else said(x) if tag(x) not in ("chord", "comment") else "") + (x.tail or "") for x in e)
            t = "\n\n".join(re.sub(r"\s*\n\s*", "\n", said(p)).strip() for p in parts)
        else: t = "\n".join(re.sub(r"^ ", "", x) for x in next((e.text or "" for e in root.iter() if tag(e) == "lyrics"), "").replace("||", "\n\n").replace("|", "\n").split("\n") if not x.startswith((".", ";")))      # OpenSong
    elif ext == "srt" or re.search(r"^\d\d:\d\d:\d\d[,.]\d+ -->", t, re.M): t = re.sub(r"(?m)^\d+\s*\n(?=\d\d:)|^\d\d:\d\d:\d\d.*-->.*\n", "", t.replace("\r", "")); t = re.sub(r"\n\s*\n", "\n", t)
    elif ext == "usr":      # CCLI SongSelect
        g = lambda k: (re.search(rf"^{k}=(.*)$", t, re.M) or ["", ""])[1].strip(); title = g("Title") or title; t = g("Words").replace("/t", "\n\n").replace("/n", "\n")
    else:
        if m := re.search(r"\{(?:title|t):\s*([^}]+)\}", t, re.I) or re.search(r"^\[ti:([^\]]+)\]", t, re.M | re.I): title = m[1].strip()
        t = re.sub(r"(?m)^\s*\{[^}]*\}\s*$", "", t); lines = t.strip().split("\n")
        if len(lines) > 2 and lines[0].strip().lower() == title.lower() or len(lines) > 3 and not lines[1].strip() and len(lines[0]) < 70 and (LABEL.match(lines[2].strip()) or re.match(r"(song|untitled|lyrics|new)", title, re.I)): title = lines[0].strip() or title; t = "\n".join(lines[1:])
    t = clean(t)
    if len(t) < 8: raise ValueError("There are no words in this file")
    return title[:160], t[:60000]
