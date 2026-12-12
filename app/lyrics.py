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
