"""Look up Bible verses. King James and World English Bible, both public domain, text from eBible.org."""
import functools, gzip, json, os, re
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bible")
BOOKS = """Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth 1_Samuel 2_Samuel 1_Kings 2_Kings 1_Chronicles 2_Chronicles Ezra Nehemiah
Esther Job Psalms Proverbs Ecclesiastes Song_of_Solomon Isaiah Jeremiah Lamentations Ezekiel Daniel Hosea Joel Amos Obadiah Jonah Micah Nahum Habakkuk
Zephaniah Haggai Zechariah Malachi Matthew Mark Luke John Acts Romans 1_Corinthians 2_Corinthians Galatians Ephesians Philippians Colossians
1_Thessalonians 2_Thessalonians 1_Timothy 2_Timothy Titus Philemon Hebrews James 1_Peter 2_Peter 1_John 2_John 3_John Jude Revelation""".split()
BOOKS = [b.replace("_", " ") for b in BOOKS]
SHORT = dict(gn="Genesis", ex="Exodus", lv="Leviticus", nm="Numbers", dt="Deuteronomy", jdg="Judges", ps="Psalms", psalm="Psalms", pr="Proverbs", prv="Proverbs",
    sos="Song of Solomon", songofsongs="Song of Solomon", song="Song of Solomon", mt="Matthew", mk="Mark", lk="Luke", jn="John", jhn="John", rm="Romans", ph="Philippians", phil="Philippians",
    php="Philippians", phm="Philemon", jm="James", jas="James", rv="Revelation", revelations="Revelation", ecc="Ecclesiastes", hb="Hebrews", jude="Jude", jud="Jude")
SHORT |= {"1jn": "1 John", "2jn": "2 John", "3jn": "3 John"}
NAMES = dict(kjv="KJV", web="WEB")

@functools.lru_cache(2)
def bible(v):
    with gzip.open(os.path.join(HERE, v + ".json.gz"), "rt", encoding="utf-8") as f: return json.load(f)
def book(name):
    n = re.sub(r"[^a-z0-9]", "", name.lower())
    n = re.sub(r"^(iii|third|3rd)(?=[a-z])", "3", n); n = re.sub(r"^(ii|second|2nd)(?=[a-z])", "2", n); n = re.sub(r"^(first|1st)(?=[a-z])", "1", n); n = re.sub(r"^i(?=(sam|kin|chr|cor|the|tim|pet|joh))", "1", n)
    if not n: return None
    if n in SHORT: return BOOKS.index(SHORT[n])
    return next((i for i, b in enumerate(BOOKS) if b.lower().replace(" ", "").startswith(n)), None)
def find(q, v="kjv"):
    """'John 3:16-18', 'ps 23', '1 cor 13 4' return verses. Anything else searches the words."""
    if v not in NAMES: raise ValueError("Unknown Bible version")
    b = bible(v); m = re.match(r"^\s*((?:[1-3]|i{1,3}|1st|2nd|3rd)?\s*[a-z][a-z .]*?)\.?\s*(\d+)(?:\s*[:. ]\s*(\d+)(?:\s*[-–]\s*(\d+))?)?\s*$", q, re.I)
    if m and (i := book(m[1])) is not None:
        c = int(m[2])
        if len(b[i]) == 1 and not m[3] and c > 1: c, first, last = 1, c, c      # "Jude 3"
        else: first = int(m[3] or 1); last = int(m[4] or m[3] or 999)
        if not 1 <= c <= len(b[i]): raise ValueError(f"{BOOKS[i]} has {len(b[i])} chapters")
        ch = b[i][c - 1]
        if not 1 <= first <= len(ch): raise ValueError(f"{BOOKS[i]} {c} has {len(ch)} verses")
        name = "Psalm" if BOOKS[i] == "Psalms" else BOOKS[i]
        return [dict(ref=f"{name} {c}:{n}", book=name, chapter=c, verse=n, text=ch[n - 1], version=NAMES[v]) for n in range(first, min(last, len(ch)) + 1) if ch[n - 1]]
    words = re.findall(r"[\w’']+", q.lower()); out = []
    if not words: return []
    for i, bk in enumerate(b):
        for c, ch in enumerate(bk):
            for n, t in enumerate(ch):
                low = t.lower().replace("’", "'")
                if all(w.replace("’", "'") in low for w in words):
                    name = "Psalm" if BOOKS[i] == "Psalms" else BOOKS[i]
                    out.append(dict(ref=f"{name} {c+1}:{n+1}", book=name, chapter=c + 1, verse=n + 1, text=t, version=NAMES[v]))
                    if len(out) == 30: return out
    return out
