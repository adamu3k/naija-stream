"""Find Bible verses and songs in what was just said or sung, with an accuracy from 0 to 100."""
import collections, difflib, functools, math, re, time
import scripture as S

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 20 + 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
SOUNDS = {"for": 4, "fore": 4, "to": 2, "too": 2, "won": 1, "ate": 8, "tree": 3, "free": 3, "sex": 6, "tin": 10}      # only used where a number is expected
CHAPTER = {"chapter", "chapters", "chap", "psalm", "psalms"}; VERSE = {"verse", "verses", "vs", "versus", "vers", "v"}
UPTO = {"to", "through", "till", "until", "thru", "and"}; FILL = {"the", "of", "from", "at", "in", "reading", "let", "us", "read", "says", "book", "number", "we"}
NTH = {"first": 1, "1st": 1, "i": 1, "one": 1, "1": 1, "second": 2, "2nd": 2, "ii": 2, "two": 2, "2": 2, "third": 3, "3rd": 3, "iii": 3, "three": 3, "3": 3}
PLAIN = {}      # spoken name -> book number; numbered books are kept by their family name
FAMILY = collections.defaultdict(dict)
for _i, _b in enumerate(S.BOOKS):
    _m = re.match(r"(\d) (.+)", _b)
    if _m: FAMILY[_m[2].lower()][int(_m[1])] = _i
    else: PLAIN[_b.lower()] = _i
PLAIN |= {"psalm": PLAIN["psalms"], "revelations": PLAIN["revelation"], "proverb": PLAIN["proverbs"], "act": PLAIN["acts"], "song of songs": PLAIN["song of solomon"], "songs of solomon": PLAIN["song of solomon"],
          "lamentation": PLAIN["lamentations"], "roman": PLAIN["romans"], "hebrew": PLAIN["hebrews"], "ephesian": PLAIN["ephesians"], "galatian": PLAIN["galatians"], "philippian": PLAIN["philippians"], "colossian": PLAIN["colossians"]}
for _a, _f in (("corinthian", "corinthians"), ("thessalonian", "thessalonians"), ("king", "kings"), ("chronicle", "chronicles")): FAMILY[_a] = FAMILY[_f]
WORDY = {"job", "mark", "acts", "act", "numbers", "judges", "ruth", "james", "joel", "amos", "daniel", "joshua", "micah", "john", "king", "kings", "samuel", "peter", "timothy", "titus", "jude", "ezra", "luke", "matthew"}      # also ordinary words or people
FUZZY = [n for n in list(PLAIN) + list(FAMILY) if len(n) >= 6 and " " not in n and n not in ("judges", "joshua", "daniel", "samuel", "numbers")]
words = lambda t: re.findall(r"\d+|[a-z]+", t.lower().replace("’", "").replace("'", ""))

def number(w, i, homophones=False):
    """(value, next position) of one spoken number, e.g. 'one hundred and nineteen', 'twenty eight', '28'."""
    if i >= len(w): return None
    t = w[i]
    if t.isdigit(): return int(t), i + 1
    if t in UNITS: v, i = UNITS[t], i + 1
    elif t in TENS:
        v, i = TENS[t], i + 1
        if i < len(w) and 0 < UNITS.get(w[i], 0) < 10: v, i = v + UNITS[w[i]], i + 1
        return v, i
    elif homophones and t in SOUNDS: return SOUNDS[t], i + 1
    else: return None
    if v < 10 and i < len(w) and w[i] == "hundred":
        v, i = v * 100, i + 1
        j = i + 1 if i < len(w) and w[i] == "and" else i
        n = number(w, j)
        if n and n[0] < 100: v, i = v + n[0], n[1]
    return v, i

def names(w, i):
    """Books that could start at word i: (book number, next position, how sure)."""
    if i > 0 and w[i - 1] in NTH and w[i] in FAMILY: return []      # already read from its number
    nth, j = None, i
    if w[i] in NTH and i + 1 < len(w): nth, j = NTH[w[i]], i + 1
    out = []
    for n in (3, 1):
        k = " ".join(w[j:j + n])
        if nth and k in FAMILY and nth in FAMILY[k]: return [(FAMILY[k][nth], j + n, 1.0)]
        if not nth and k in PLAIN: return [(PLAIN[k], j + n, 1.0)]
        if not nth and k in FAMILY and k != "john": return [(b, j + n, .55 if x > 1 else .6) for x, b in FAMILY[k].items()]      # "Corinthians 13": first or second?
    for n in (1, 2):      # misheard names: "philippias", "for lipians"
        k = "".join(w[j:j + n])
        if len(k) < 6 or len(w[j:j + n]) < n or (n == 2 and (w[j + 1] in PLAIN or w[j + 1] in FAMILY or (nth is None and w[j + 1] in NTH and w[j + 1] not in SOUNDS))): continue
        hit = difflib.get_close_matches(k, FUZZY, 1, .74)
        if hit:
            sure = difflib.SequenceMatcher(None, k, hit[0]).ratio()
            if nth and hit[0] in FAMILY and nth in FAMILY[hit[0]]: out.append((FAMILY[hit[0]][nth], j + n, sure))
            elif not nth and hit[0] in PLAIN: out.append((PLAIN[hit[0]], j + n, sure))
            if out: return out
    return out

def skip(w, i, also=()):
    while i < len(w) and (w[i] in FILL or w[i] in also) and w[i] not in SOUNDS: i += 1
    return i

def make(b, c, v, last, v_="kjv"):
    """A showable verse or short run of verses."""
    try: ch = S.bible(v_)[b][c - 1]; ch[v - 1]
    except (IndexError, ValueError): v_ = "kjv"; ch = S.bible(v_)[b][c - 1]      # this version numbers the verses another way
    last = min(last or v, len(ch)); text, n = ch[v - 1], v
    while n < last and len(text) + len(ch[n]) < 420: text += " " + ch[n]; n += 1
    name = "Psalm" if S.BOOKS[b] == "Psalms" else S.BOOKS[b]
    return dict(kind="verse", ref=f"{name} {c}:{v}" + (f"-{n}" if n > v else ""), text=text.strip(), version=S.NAMES[v_], b=b, c=c, v=v, end=n)

def valid(b, c, v=1):
    B = S.bible("kjv")
    return 0 <= b < 66 and 1 <= c <= len(B[b]) and 1 <= v <= len(B[b][c - 1])

class Ear:
    """Remembers the last book and chapter, so 'verse 17' and 'next verse' work."""
    def __init__(self): self.place = None; self.when = 0
    def at(self, b, c, v): self.place, self.when = (b, c, v), time.time()

    def references(self, text, version="kjv", final=True):
        w = words(text); out = []; i = 0; place = self.place if time.time() - self.when < 900 else None
        while i < len(w):
            hit = None
            for b, j, sure in names(w, i):
                r = self.address(w, j, b, sure, " ".join(w[i:j]))
                if r: out.append(r[:5]); hit = max(hit or 0, r[5]); place = r[:3] if r[2] else (r[0], r[1], 0)
            if hit: i = hit; continue
            if place and w[i] in ("next", "following") and i + 1 < len(w) and w[i + 1] in VERSE and valid(place[0], place[1], place[2] + 1):
                place = (place[0], place[1], place[2] + 1); out.append((*place, None, .9)); i += 2; continue
            if place and w[i] in VERSE:
                n = number(w, skip(w, i + 1), True)
                if n and valid(place[0], place[1], n[0]):
                    last, i = self.until(w, n[1], n[0]); place = (place[0], place[1], n[0]); out.append((*place, last, .92)); continue
            if place and w[i] in ("chapter", "chapters"):
                r = self.address(w, i, place[0], .93, "")
                if r: out.append(r[:5]); place = (r[0], r[1], r[2] or 0); i = r[5]; continue
            i += 1
        if final and place and out: self.at(*place)
        return [dict(make(b, c, v or 1, last, version), score=round(100 * s), why="Reference" if v else "Chapter only") for b, c, v, last, s in out]

    def until(self, w, i, v):
        if i < len(w) and (w[i] in UPTO or w[i] == "dash"):
            j = skip(w, i + 1, VERSE); n = number(w, j)
            if n and v < n[0] <= v + 60: return n[0], n[1]
        return None, i

    def address(self, w, i, b, sure, said):
        """Read '[chapter] 3 [verse] 16 [to 18]' from word i."""
        i = skip(w, i); clear = i < len(w) and w[i] in CHAPTER
        if not clear and i + 1 < len(w) and sure < 1 and number(w, i + 1) and len(w[i]) > 4 and difflib.SequenceMatcher(None, w[i], "chapters").ratio() > .55: clear = True; i += 1      # "jeffers three"
        elif not clear and sure == 1 and i + 1 < len(w) and w[i][0] in "cj" and len(w[i]) > 4 and number(w, i + 1): clear = True; i += 1; sure = .93
        elif clear: i += 1
        n = number(w, skip(w, i), True)
        if not n: return None
        c, i = n; one = len(S.bible("kjv")[b]) == 1
        j = skip(w, i); word = j < len(w) and w[j] in VERSE
        if not clear and not word and said in WORDY and not (number(w, i)): return None      # "mark two things"
        m = number(w, skip(w, j + 1) if word else i, word)
        if one and not m and c > 1 and valid(b, 1, c): return b, 1, c, None, .9 * sure, i      # "Jude 3"
        if m:
            v, k = m
            if not word and not valid(b, c, v) and c < 10 and valid(b, c * 100 + v):      # "Psalm one nineteen"
                c, i = c * 100 + v, k; j = skip(w, i); word = j < len(w) and w[j] in VERSE; m = number(w, j + 1 if word else i, word)
                if not m: return (b, c, None, None, .72 * sure, i)
                v, k = m
            if not valid(b, c, v): return None
            last, k = self.until(w, k, v)
            return b, c, v, last, (.99 if clear and word else .96 if clear or word else .93) * sure, k
        if c > 999 or not valid(b, c):      # "316" heard as one number
            t = str(c)
            if len(t) == 3 and valid(b, int(t[0]), int(t[1:])): return b, int(t[0]), int(t[1:]), None, .9 * sure, i
            return None
        return b, c, None, None, (.75 if clear else .6) * sure, i

# ---- matching by the words themselves ----
COMMON = set("the a an and or but to of in on at is it for with as that this be are was we you i he his him they them their my me not shall will all have had which unto from so by o oh".split())
def weight(df, n): return math.log((n + 1) / (df + .5))

class Index:
    """Finds the passages that share the most unusual words, then compares word order."""
    def __init__(self, texts):
        self.t = [words(x) for x in texts]; self.p = collections.defaultdict(list)
        for i, w in enumerate(self.t):
            for x in set(w): self.p[x].append(i)
        n = len(self.t); self.w = {x: min(weight(len(p), n), 9) for x, p in self.p.items()}; self.n = n
    def search(self, heard, take=6):
        q = words(heard)[-40:]; best = {}
        for size in (7, 11, 16, 24):
            if size == 7 and len(q) < 6: break
            part = q[-size:]
            rare = sorted((x for x in set(part) if x in self.p and len(self.p[x]) < max(40, self.n * .09)), key=lambda x: len(self.p[x]))[:9]
            got = collections.Counter()
            for x in rare:
                for i in self.p[x]: got[i] += self.w[x]
            full = sum(self.w.get(x, 5.0) for x in part) or 1
            for i, _ in got.most_common(14):
                m = difflib.SequenceMatcher(None, part, self.t[i], autojunk=False); hit = []; run = 0
                for a, _, k in m.get_matching_blocks():
                    if k >= 2 or (k == 1 and part[a] not in COMMON): hit += part[a:a + k]; run = max(run, k)
                strong = len({x for x in hit if x not in COMMON})
                if len(hit) < 4 or strong < 2 or run < 3: continue
                whole = len(hit) >= .9 * len(self.t[i])      # a short verse or line said in full
                s = sum(self.w.get(x, 5.0) for x in hit) / full * (1 if whole else min(1, .5 + len(hit) / 16)) * min(1, .7 + .1 * strong)
                if s > best.get(i, 0): best[i] = s
            if len(q) <= size: break
        return sorted(((round(100 * min(s, .99)), i) for i, s in best.items()), reverse=True)[:take]

@functools.lru_cache(4)
def verses(v):
    at = [(b, c + 1, n + 1) for b, bk in enumerate(S.bible(v)) for c, ch in enumerate(bk) for n, t in enumerate(ch) if t]
    B = S.bible(v); return Index([B[b][c - 1][n - 1] for b, c, n in at]), at

def quotes(text, version="kjv"):
    ix, at = verses(version)
    return [dict(make(*at[i], None, version), score=s, why="Words") for s, i in ix.search(text)]

PARAPHRASE = ("t4t", "bbe")      # meaning-based and plain-English Bibles: closest to how a preacher retells a verse
def paraphrase(text, version="kjv"):
    """Verses said in other words. Compared with plain-English Bibles, shown in your chosen version."""
    out = []
    for u in PARAPHRASE:
        if u == version or u not in S.NAMES: continue
        ix, at = verses(u)
        out += [dict(make(*at[i], None, version), score=round(s * .95), why="Paraphrase") for s, i in ix.search(text)]
    return out

class Songs:
    """Your song library. Rebuilt only when it changes."""
    def __init__(self): self.sig = None
    def find(self, text, songs):
        sig = hash(tuple((s["title"], s["text"]) for s in songs))
        if sig != self.sig:
            self.at = []; lines = []
            for i, s in enumerate(songs):
                for j, t in enumerate(x.strip() for x in re.split(r"\n\s*\n", s["text"].replace("\r", "")) if x.strip()): self.at.append((i, j)); lines.append(t)
            self.ix = Index(lines); self.lines = lines; self.sig = sig
            self.ix.w = {x: max(1.0, v) for x, v in self.ix.w.items()}      # a small library has no rare words
        out, seen = [], set()
        for s, k in self.ix.search(text, 12):
            i, j = self.at[k]
            if i in seen: continue
            seen.add(i); out.append(dict(kind="song", song=i, slide=j, ref=songs[i]["title"], text=self.lines[k], score=s, why="Words"))
        return out[:5]
