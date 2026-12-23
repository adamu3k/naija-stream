"""Update Naija Stream from GitHub: see what changed, then put the new files in place and restart.
Your settings, pictures, music, recordings and Bibles you added are never touched."""
import io, json, os, shutil, subprocess, sys, time, urllib.request, zipfile
import plat
REPO = "adamu3k/naija-stream"; BRANCH = "main"
ROOT = plat.ROOT; VERSION = os.path.join(ROOT, "VERSION.json")
PARTS = ("app/", "overlays/", "assets/", "README.md", "THIRD-PARTY.md", "LICENSE")      # what an update replaces
KEEP = ("app/bible/mine/",)      # Bibles you added yourself
UA = {"User-Agent": "naija-stream-updater", "Accept": "application/vnd.github+json"}

def get(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r: return r.read()

def installed():
    try: return json.load(open(VERSION, encoding="utf-8"))
    except (OSError, ValueError): return {}

def check():
    """Your version, the newest one, and the changes in between."""
    me = installed()
    try: log = json.loads(get(f"https://api.github.com/repos/{REPO}/commits?sha={BRANCH}&per_page=30"))
    except OSError as e: return dict(ok=False, error="Could not reach GitHub. Check the internet and try again. (" + str(e)[:120] + ")", version=me)
    if not isinstance(log, list) or not log: return dict(ok=False, error="GitHub gave no answer. Try again in a minute.", version=me)
    news = []
    for c in log:
        if c["sha"] == me.get("commit"): break
        m = c["commit"]["message"].strip().split("\n")
        news.append(dict(sha=c["sha"][:7], title=m[0][:160], more=" ".join(x.strip() for x in m[1:] if x.strip() and not x.startswith("Co-Authored"))[:400], date=c["commit"]["committer"]["date"][:10]))
    known = any(c["sha"] == me.get("commit") for c in log)
    return dict(ok=True, current=me.get("commit", "")[:7], date=me.get("date", ""), latest=log[0]["sha"][:7], new=len(news) if known or not me else len(news),
                uptodate=bool(me) and me.get("commit") == log[0]["sha"], changes=news[:15], known=known or not me)

def apply():
    """Download the newest version and put it in place. A copy of the old files is kept in backups."""
    log = json.loads(get(f"https://api.github.com/repos/{REPO}/commits?sha={BRANCH}&per_page=1"))
    sha = log[0]["sha"]; date = log[0]["commit"]["committer"]["date"][:10]
    if installed().get("commit") == sha: return dict(ok="You already have the newest version", restart=False)
    z = zipfile.ZipFile(io.BytesIO(get(f"https://codeload.github.com/{REPO}/zip/{sha}", 120)))
    top = z.namelist()[0].split("/")[0] + "/"
    files = [(n, n[len(top):]) for n in z.namelist() if not n.endswith("/") and n[len(top):].startswith(PARTS) and not n[len(top):].startswith(KEEP)]
    if not any(r == "app/server.py" for _, r in files): raise OSError("The download looks broken. Nothing was changed.")
    def same(f, data):
        try:
            with open(f, "rb") as h: old = h.read()
        except OSError: return False
        return old == data or old.replace(b"\r\n", b"\n") == data.replace(b"\r\n", b"\n")
    todo = [(r, z.read(n)) for n, r in files]; todo = [(r, d) for r, d in todo if not same(os.path.join(ROOT, r), d)]      # unchanged files are left alone; OBS may be using them
    back = os.path.join(ROOT, "backups", "before-update-" + time.strftime("%Y%m%d-%H%M%S"))
    for r, _ in todo:      # keep the old copy first
        f = os.path.join(ROOT, r)
        if os.path.isfile(f): os.makedirs(os.path.dirname(os.path.join(back, r)), exist_ok=True); shutil.copy2(f, os.path.join(back, r))
    busy = []
    for r, data in todo:
        f = os.path.join(ROOT, r); os.makedirs(os.path.dirname(f), exist_ok=True); tmp = f + ".new"
        try:
            with open(tmp, "wb") as h: h.write(data)
            os.replace(tmp, f)
        except PermissionError:      # open in OBS right now
            busy.append(r)
            try: os.remove(tmp)
            except OSError: pass
    if busy: return dict(ok=f"Updated {len(todo) - len(busy)} files. {len(busy)} are in use by OBS ({', '.join(os.path.basename(b) for b in busy[:3])}): close OBS and press Update now again to finish.", restart=bool(len(todo) - len(busy)), backup=back)
    json.dump(dict(commit=sha, date=date, installed=time.strftime("%Y-%m-%d %H:%M")), open(VERSION, "w", encoding="utf-8"), indent=1)
    return dict(ok=f"Updated to {sha[:7]} ({date}): {len(todo)} files changed. Naija Stream restarts now; this page reloads by itself.", restart=True, backup=back)

def restart():
    """Start a fresh copy of the server, then stop this one. The new copy waits for the port."""
    if os.environ.get("INVOCATION_ID"): os._exit(75)      # Linux background service: systemd starts it again (Restart=on-failure)
    if os.environ.get("XPC_SERVICE_NAME") == "com.naijastream.server": os._exit(75)      # Mac background service: launchd starts it again
    py = sys.executable
    if os.name == "nt":
        w = os.path.join(os.path.dirname(py), "pythonw.exe")
        if os.path.isfile(w): py = w
        log = open(os.path.join(ROOT, "server.log"), "a", encoding="utf-8")
        subprocess.Popen([py, "-X", "utf8", os.path.join(plat.APP, "server.py")], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=0x00000008 | 0x00000200)
    else:
        subprocess.Popen([py, os.path.join(plat.APP, "server.py")], cwd=ROOT, stdin=subprocess.DEVNULL, start_new_session=True)
    os._exit(0)
