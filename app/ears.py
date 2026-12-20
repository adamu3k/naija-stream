"""Listens, finds verses and songs, and keeps the list you choose from in the dock."""
import json, os, subprocess, threading, time
import heard, plat, scripture, speech

def own_item(x, n, score=None):
    """A paraphrase you typed yourself, as an item for the list."""
    p = scripture.place(x["ref"]) or (None, None, None)
    return dict(kind="verse", ref=x["ref"], text=x["text"], version=x.get("version", ""), b=p[0], c=p[1], v=p[2], end=p[2], own=n, score=score, why="Yours")

class Ears:
    def __init__(self, conf, push, show): self.conf, self.push, self.show = conf, push, show; self.p = None; self.ear = heard.Ear(); self.songs = heard.Songs(); self.reset(); self.note = ""; self.busy = False; self.level = 0; self.cv = threading.Condition()
    def reset(self): self.items = []; self.text = ""; self.before = ""; self.looks = {}; self.shown = {}; self.job = None; self.start3 = None; self.said = set(); self.own = heard.Songs()
    def state(self):
        s = self.conf["listen"]
        return dict(type="heard", on=bool(self.p), ready=speech.ready(), busy=self.busy, note=self.note, text=self.text[-400:], level=self.level, items=[i for i in self.items if i["score"] >= s["min"]][:12])
    def tell(self): self.push(self.state(), "heard")

    def install(self):
        if self.busy: return "Already downloading"
        self.busy = True
        def run():
            def say(t): self.note = t; self.tell()
            try: speech.install(say); self.note = ""
            except (OSError, subprocess.CalledProcessError, ValueError) as e: self.note = "Could not get the speech engine: " + (str(e) if isinstance(e, OSError) else "check your internet and try again")
            self.busy = False; self.tell()
        threading.Thread(target=run, daemon=True).start(); return "Downloading"

    def start(self, device=""):
        if not speech.ready(): raise ValueError("Download the speech model first")
        self.stop(); self.reset(); self.note = "Starting"
        self.p = subprocess.Popen([speech.PY, "-X", "utf8", os.path.join(plat.APP, "listen.py"), speech.MODEL, device or "default"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                  text=True, encoding="utf-8", cwd=plat.APP, creationflags=0x08000000 if os.name == "nt" else 0)
        threading.Thread(target=heard.ready, daemon=True).start()      # ready before the first sentence
        threading.Thread(target=self.read, args=(self.p,), daemon=True).start(); threading.Thread(target=self.think, args=(self.p,), daemon=True).start(); self.tell(); return "Listening"
    def stop(self):
        p, self.p = self.p, None
        if p:
            p.terminate()
            try: p.wait(3)
            except subprocess.TimeoutExpired: p.kill()
        with self.cv: self.cv.notify_all()
        self.level = 0; self.note = ""; self.tell(); return "Stopped listening"

    def read(self, p):
        sent = 0
        for line in p.stdout:
            try: d = json.loads(line)
            except ValueError: continue
            if d.get("ready"): self.note = ""
            if "level" in d: self.level = d["level"]
            if "text" in d:
                self.text = (self.before + " " + d["text"]).strip()
                with self.cv:      # only the newest words wait; older ones are already out of date
                    self.job = (self.before, d["text"], d["final"] or bool(self.job and self.job[2] and self.job[1] != d["text"])); self.cv.notify()
                if d["final"]: self.before = (self.before + " " + d["text"])[-300:].strip()
            if time.time() - sent > .25 or "text" in d: sent = time.time(); self.tell()
        if self.p is p: self.p = None; self.level = 0; self.note = "Listening stopped by itself. Check the sound input and start again."; self.tell()

    def think(self, p):
        while self.p is p:
            with self.cv:
                while not self.job and self.p is p: self.cv.wait(2)
                job, self.job = self.job, None
            if not job or self.p is not p: continue
            before, now, final = job; s = self.conf["listen"]; v = s["version"]
            tail = " ".join((before + " " + now).split()[-40:])
            refs = self.ear.references(now, v, final); self.settle(now, refs); place = self.ear.place if time.time() - self.ear.when < 900 else None
            found = refs + [f for f in heard.find(tail, v, near=place) if f["why"] != "Paraphrase" or s.get("paraphrase", True)]
            mine = self.conf["studio"].get("own", [])
            if mine: found += [own_item(mine[f["song"]], f["song"], f["score"]) for f in self.own.find(tail, [dict(title=x["ref"], text=x["text"]) for x in mine])]
            if s["songs"]: found += self.songs.find(tail, self.conf["studio"]["songs"])
            self.add([f for f in found if f["score"] >= 35], final); time.sleep(.12)

    def settle(self, now, refs):
        """While a sentence is still being heard, "verse six" can become "verse sixteen". Forget the first reading when it does."""
        first = now.split()[:2]; keys = {("verse", f["ref"], None) for f in refs}
        if first != self.start3: self.start3 = first; self.said = set()
        gone = self.said - keys
        if gone: self.items = [i for i in self.items if tuple(i["key"]) not in gone or tuple(i["key"]) in self.shown]
        self.said = keys

    def add(self, found, final):
        t = time.time(); best = {}
        for f in found:
            k = (f["kind"], f["ref"], f.get("slide"))
            if k not in best or f["score"] > best[k]["score"]: best[k] = f
        for k, f in best.items():
            old = next((i for i in self.items if i["key"] == list(k)), None)
            if old and t - old["at"] < 45: f["score"] = max(f["score"], old["score"])
            f.update(key=list(k), at=t, id=" ".join(map(str, k)))
            self.items = [i for i in self.items if i is not old]; self.items.insert(0, f)
            if f["kind"] == "verse" and f["why"] == "Reference": self.items = [i for i in self.items if not (i.get("why") == "Chapter only" and (i["b"], i["c"]) == (f["b"], f["c"]))]
            self.looks[k] = self.looks.get(k, 0) + 1
        self.items = sorted((i for i in self.items if t - i["at"] < 600), key=lambda i: (-(i["at"] // 8), -i["score"]))[:20]
        auto = self.conf["listen"]["auto"]
        if auto and best:
            k, f = max(best.items(), key=lambda x: x[1]["score"])
            if f["score"] >= auto and f["why"] != "Chapter only" and not f.get("open") and (final or self.looks[k] >= 2) and t - self.shown.get(k, 0) > 60:      # never on one glance
                self.shown[k] = t; self.show(f)
        self.tell()
    def pick(self, id):
        f = next((i for i in self.items if i["id"] == id), None)
        if not f: raise ValueError("That one is gone from the list")
        self.shown[tuple(f["key"])] = time.time(); return f
