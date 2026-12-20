"""Find Bible verses and songs in what was just said or sung, with an accuracy from 0 to 100."""
import array, collections, difflib, functools, math, re, threading, time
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
                if r: out.append((*r[:5], r[5] >= len(w))); hit = max(hit or 0, r[5]); place = r[:3] if r[2] else (r[0], r[1], 0)
            if hit: i = hit; continue
            if place and w[i] in ("next", "following") and i + 1 < len(w) and w[i + 1] in VERSE and valid(place[0], place[1], place[2] + 1):
                place = (place[0], place[1], place[2] + 1); out.append((*place, None, .9, False)); i += 2; continue
            if place and w[i] in VERSE:
                n = number(w, skip(w, i + 1), True)
                if n and valid(place[0], place[1], n[0]):
                    last, i = self.until(w, n[1], n[0]); place = (place[0], place[1], n[0]); out.append((*place, last, .92, i >= len(w))); continue
            if place and w[i] in ("chapter", "chapters"):
                r = self.address(w, i, place[0], .93, "")
                if r: out.append((*r[:5], r[5] >= len(w))); place = (r[0], r[1], r[2] or 0); i = r[5]; continue
            i += 1
        if final and place and out: self.at(*place)
        return [dict(make(b, c, v or 1, last, version), score=round(100 * s), why="Reference" if v else "Chapter only", open=end and not final) for b, c, v, last, s, end in out]      # open: the number may still grow, like six to sixteen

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

# ---- several Bibles at once ----
# Speech is compared with every Bible in the pool: old and plain English, and the Bibles you added. The verse is then shown in the Bible you chose.
BASE = ("kjv", "web", "bsb", "bbe", "t4t", "fbv")
SAME = {"unto": "to", "ye": "you", "thou": "you", "thee": "you", "thy": "your", "thine": "your", "hath": "has", "doth": "does", "shall": "will", "shalt": "will", "wilt": "will", "art": "are", "saith": "say", "said": "say", "spake": "speak", "spoke": "speak", "spoken": "speak",
        "gave": "give", "given": "give", "came": "come", "went": "go", "gone": "go", "knew": "know", "known": "know", "saw": "see", "seen": "see", "took": "take", "taken": "take", "made": "make", "children": "child", "men": "man", "women": "woman", "brethren": "brother", "ghost": "spirit", "upon": "on",
        "heaven": "heaven", "believeth": "believe", "loveth": "love", "died": "die", "dead": "die", "death": "die", "thought": "think", "found": "find", "kept": "keep", "brought": "bring", "told": "tell", "left": "leave", "fell": "fall", "fallen": "fall", "wrote": "write", "written": "write"}
@functools.lru_cache(60000)
def stem(w):
    if w in SAME: return SAME[w]
    if len(w) < 4 or w.isdigit(): return w
    for e, n in (("ingly", 4), ("edly", 4), ("eth", 4), ("est", 4), ("ing", 4), ("ies", 3), ("ed", 4), ("ly", 4), ("es", 4), ("s", 3)):
        if w.endswith(e) and len(w) - len(e) >= n and not w.endswith("ss"):
            w = w[:-len(e)] + ("y" if e == "ies" else ""); break
    if len(w) > 4 and w[-1] == w[-2] and w[-1] not in "lsz": w = w[:-1]
    return w[:-1] if len(w) > 4 and w[-1] == "e" else w
stems = lambda t: [stem(x) for x in words(t)]

def pool():
    return tuple(u for u in BASE if u in S.NAMES) + tuple(v["id"] for v in S.VERSIONS if v.get("mine"))[:6]

class Pool:
    """Every verse as the words all the Bibles use for it. Finds the verse whose words, in any Bible, best explain what was said."""
    def __init__(self, ids):
        self.ids = ids; self.at = [(b, c, n) for b, bk in enumerate(S.bible("kjv")) for c, ch in enumerate(bk) for n, t in enumerate(ch) if t]
        post = collections.defaultdict(lambda: array.array("H")); B = [S.bible(u) for u in ids]
        for i, (b, c, n) in enumerate(self.at):
            if i % 400 == 0: time.sleep(0)      # let the rest of the app work
            seen = set()
            for x in B:
                try: seen.update(stems(x[b][c][n]))
                except IndexError: pass      # this Bible numbers the verses another way
            for w in seen: post[w].append(i)
        self.post = dict(post); n = len(self.at); self.w = {x: min(weight(len(p), n), 9) for x, p in self.post.items()}
    @functools.lru_cache(3000)
    def texts(self, i):
        b, c, n = self.at[i]; out = []
        for u in self.ids:
            try: out.append(stems(S.bible(u)[b][c][n]))
            except IndexError: pass
        return [x for x in out if x]
    def window(self, q):
        """The best verses for these words: [(evidence, order, how much of the speech is explained, verse)]."""
        have = [x for x in q if x in self.w]; full = sum(self.w.get(x, 7.0) for x in q) or 1; got = collections.Counter()
        for x in set(have):
            p = self.post[x]
            if len(p) < 5000:
                g = self.w[x]
                for i in p: got[i] += g
        out = []
        for i, _ in got.most_common(24):
            best = 0; run = 0; strong = 0
            for t in self.texts(i):
                hit = 0; r = 0; st = set()
                for a, _, k in difflib.SequenceMatcher(None, q, t, autojunk=False).get_matching_blocks():
                    if k >= 2 or (k == 1 and self.w.get(q[a], 0) > 3.2): hit += sum(self.w.get(x, 5.0) for x in q[a:a + k]); r = max(r, k); st.update(x for x in q[a:a + k] if self.w.get(x, 0) > 3)
                if hit > best: best, run, strong = hit, r, len(st)
            cov = sum(self.w[x] for x in have if i in self.sets(x)) / full
            out.append((.6 * best / full + .4 * cov, best, run, i, strong))
        return sorted(out, reverse=True)
    @functools.lru_cache(4000)
    def sets(self, x): return frozenset(self.post[x])
    def features(self, heard):
        """For each window size: the best verse, and the facts that say how sure we can be."""
        q = stems(heard)[-40:]; out = []
        for size in (7, 10, 14, 20, 30):
            if len(q) < 6: break
            part = q[-size:]; r = self.window(part)
            if r:
                raw, mass, run, i = r[0][:4]; mine = set(self.texts(i)[0])
                other = next((x for x in r[1:] if len(mine & set(self.texts(x[3])[0])) < .7 * len(mine)), None)      # the same words elsewhere are not a rival
                out.append((i, (raw, raw - (other[0] if other else 0), min(mass, 80) / 40, min(run, 8) / 8, min(len(part), 24) / 24, min(r[0][4], 6) / 6)))
                if len(r) > 1: out.append((r[1][3], (r[1][0], min(0, r[1][0] - raw), min(r[1][1], 80) / 40, min(r[1][2], 8) / 8, min(len(part), 24) / 24, min(r[1][4], 6) / 6)))
            if len(q) <= size: break
        return out
# How sure: fitted on thousands of noisy quotes from Bibles outside the pool and on ordinary church talk, so 80% means right about 8 times in 10.
SURE = (-3.72, 0.39, 11.58, 4.75, 2.05, -1.08, -0.15)
def sure(f): return 1 / (1 + math.exp(-max(-30, min(30, SURE[0] + sum(a * b for a, b in zip(SURE[1:], f))))))

_pool = None; _lock = threading.Lock()
def ready():
    """The pool for the Bibles you have now. Built once, again only after you add or remove a Bible."""
    global _pool
    ids = pool()
    with _lock:
        if not _pool or _pool.ids != ids: _pool = Pool(ids)
        return _pool

def now():
    """The pool without waiting: the last one while a new one is made in the background. None if there is none yet."""
    if (not _pool or _pool.ids != pool()) and not _lock.locked(): threading.Thread(target=ready, daemon=True).start()
    return _pool

def find(text, version="kjv", take=6, near=None):
    """Verses quoted or retold in what was said, from any Bible. near: the book and chapter being read now."""
    P = now() or ready(); best = {}
    for i, f in P.features(text):
        s = sure(f)
        if near and P.at[i][:2] == (near[0], near[1] - 1): s += (1 - s) * .35      # the preacher is already in this chapter
        if s > best.get(i, (0,))[0]: best[i] = (s, f)
    out = []
    for i, (s, f) in sorted(best.items(), key=lambda x: -x[1][0])[:take]:
        b, c, n = P.at[i]; out.append(dict(make(b, c + 1, n + 1, None, version), score=round(100 * min(s, .99)), why="Words" if f[3] >= .6 else "Paraphrase"))
    return out

GROUPS = dict(all=(0, 66), ot=(0, 39), nt=(39, 66), law=(0, 5), history=(5, 17), poetry=(17, 22), psalms=(18, 19), proverbs=(19, 20), prophets=(22, 39), gospels=(39, 43), letters=(44, 65))
def search(q, v="kjv", where="all", how="all", typing=False):
    """Everything the search box finds: references (also spoken, misspelt, or several), exact words, and verses with the same meaning."""
    q = q.strip()[:300]; lo, hi = GROUPS.get(where, (0, 66)); out = dict(books=[], verses=[])
    if not q: return out
    if v not in S.NAMES: raise ValueError("Unknown Bible version")
    parts = [x for x in re.split(r"\s*;\s*", q) if x]
    if len(parts) > 1 and all(S.REF.match(x) for x in parts):      # "John 3:16; Rom 8:28"
        for x in parts: out["verses"] += S.find(x, v)
        return out
    out = S.suggest(q, v)
    if out["verses"] and S.is_ref(q) or out["books"]: return out
    spoken = [x for x in Ear().references(q, v) if x["score"] >= 80 and x["why"] == "Reference"]      # "john three sixteen"
    if spoken: out.pop("note", None); out["verses"] = [S.verse(v, x["b"], x["c"], n, S.bible(v)[x["b"]][x["c"] - 1][n - 1]) for x in spoken[:5] for n in range(x["v"], x["end"] + 1) if x["version"] == S.NAMES[v]]
    if out["verses"] and spoken or out.get("note"): return out
    out["verses"] = [] if how == "meaning" else S.words(q, v, 40, lo, hi, how == "phrase")
    n = len(stems(q))
    if how == "phrase" or n < 3 or (typing and n < 4) or (how == "all" and len(out["verses"]) >= 3): return out
    P = now() if typing else now() or ready()
    if not P: return out      # still getting ready
    seen = {x["ref"] for x in out["verses"]}; near = []
    for _, mass, _, i, strong in P.window(stems(q)[-30:]):
        b, c, n = P.at[i]
        if lo <= b < hi:
            try: t = S.bible(v)[b][c][n]
            except IndexError: continue
            x = S.verse(v, b, c + 1, n + 1, t)
            if t and x["ref"] not in seen: near.append(dict(x, near=True))
    out["verses"] += near[:12]; return out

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
