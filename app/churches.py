"""Church presets. Each church keeps its own details, lower thirds, giving, pictures and look in a folder, so one press changes everything."""
import json, os, re, shutil, threading, time
import plat
DIR = os.path.join(plat.ROOT, "churches"); MEDIA = os.path.join(plat.ROOT, "media")
PARTS = ("church", "people", "lower", "ticker", "giving", "announce", "quote", "notes", "brand", "card", "look", "bug", "cues", "text")      # songs, pictures and Bibles are shared by all churches
KINDS = ("logo", "logo2", "bg", "flyer", "speaker", "qr"); LOCK = threading.RLock()
copy = lambda x: json.loads(json.dumps(x))

def path(i):
    if not re.fullmatch(r"[a-z0-9-]{1,50}", i or ""): raise ValueError("Unknown church")
    return os.path.join(DIR, i)
def pictures(d):
    try: return [f for f in os.listdir(d) if f.rsplit(".", 1)[0] in KINDS]
    except OSError: return []
def read(i):
    try: return json.load(open(os.path.join(path(i), "church.json"), encoding="utf-8"))
    except (OSError, ValueError): raise ValueError("That church is not saved any more") from None
def every():
    out = []
    for i in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        try: d = read(i)
        except ValueError: continue
        logo = next((f for f in pictures(path(i)) if f.startswith("logo.")), "")
        out.append(dict(id=i, name=d["studio"]["church"].get("name", "").strip() or i, people=len(d["studio"].get("people", [])), saved=d.get("saved", 0), logo=f"/church/{i}/{logo}?v={int(os.path.getmtime(os.path.join(path(i), logo)))}" if logo else ""))
    return sorted(out, key=lambda x: x["name"].lower())
def new_id(name):
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "church"; i = base; k = 2
    while os.path.exists(os.path.join(DIR, i)): i = f"{base}-{k}"; k += 1
    return i

def save(i, st, media=True):
    """Write this church's details and pictures."""
    with LOCK:
        d = path(i); os.makedirs(d, exist_ok=True); tmp = os.path.join(d, "church.json.tmp")
        sty = {k: st["verse"][k] for k in ("style", "bar_bg", "bar_logo", "bar_name", "bar_logo2") if k in st["verse"]}
        with open(tmp, "w", encoding="utf-8") as f: json.dump(dict(studio={k: st[k] for k in PARTS if k in st}, verse=sty, saved=int(time.time())), f, ensure_ascii=False, indent=1)
        os.replace(tmp, os.path.join(d, "church.json"))
        if media:
            now = pictures(MEDIA)
            for f in now: shutil.copy2(os.path.join(MEDIA, f), os.path.join(d, f))
            for f in pictures(d):
                if f not in now: os.remove(os.path.join(d, f))

def load(i, st):
    """Put a saved church on: returns the new studio settings and changes the pictures."""
    with LOCK:
        d = read(i); src = path(i); out = {**st, **copy(d["studio"]), "verse": {**st["verse"], **d.get("verse", {})}}
        os.makedirs(MEDIA, exist_ok=True); new = pictures(src)
        for f in new: shutil.copy2(os.path.join(src, f), os.path.join(MEDIA, f + ".new"))
        for f in pictures(MEDIA): 
            if f.rsplit(".", 1)[0] in KINDS and not f.endswith(".new"): os.remove(os.path.join(MEDIA, f))
        for f in new: os.replace(os.path.join(MEDIA, f + ".new"), os.path.join(MEDIA, f)); os.utime(os.path.join(MEDIA, f))      # a new time, so pages load the new picture
        return out

def remove(i):
    """Out of the list, but kept in backups, so a wrong press loses nothing."""
    d = path(i); read(i); to = os.path.join(plat.ROOT, "backups", "church-" + i + time.strftime("-%Y%m%d-%H%M%S")); os.makedirs(os.path.dirname(to), exist_ok=True); shutil.move(d, to)
