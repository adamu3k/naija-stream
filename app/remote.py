"""Phone and tablet control. A second door, on the home network only, that opens just for devices you connected with the QR code or the 6-digit code."""
import hashlib, hmac, ipaddress, os, secrets, socket, socketserver, subprocess, threading, time
from http.server import ThreadingHTTPServer
import av, design
PORT = design.PORT + 1; RULE = "Naija Stream phone control"; COOKIE = "naija_device"; VIEW = "naija_screen"      # VIEW: a screen that may only look, never press
BIND = "0.0.0.0"
new = lambda: dict(on=False, key=secrets.token_urlsafe(18), code=f"{secrets.randbelow(10**6):06d}", devices=[], view=secrets.token_urlsafe(18))
seen = {}; wrong = []; door = None; names = None; lock = threading.RLock()
digest = lambda t: hashlib.sha256(t.encode()).hexdigest()

def addresses():
    """This computer's addresses on the home network, the most likely one first. A VPN address usually comes last."""
    global names
    if names is None:      # looking up this computer's own name can hang for seconds on a Mac, so it runs once, on the side, and the answer is kept
        names = []
        def look():
            global names
            try: names = [a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
            except OSError: pass
        t = threading.Thread(target=look, daemon=True); t.start(); t.join(1.5)
    out = list(names) + [av.address()]
    good = [a for a in dict.fromkeys(out) if a and (i := ipaddress.ip_address(a)).is_private and not i.is_loopback and not i.is_link_local]
    return sorted(good, key=lambda a: 0 if a.startswith("192.168.") else 1 if a.startswith("10.") else 2)
def firewall():
    """Windows: let the home network reach this one port. Windows asks for permission, once."""
    if os.name != "nt": return
    have = lambda: subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", "name=" + RULE], capture_output=True, creationflags=0x08000000).returncode == 0
    if have(): return
    args = f'advfirewall firewall add rule name="{RULE}" dir=in action=allow protocol=TCP localport={PORT} remoteip=localsubnet profile=any'
    subprocess.run(["powershell", "-NoProfile", "-Command", "try { Start-Process netsh -Verb RunAs -WindowStyle Hidden -Wait -ArgumentList $env:NS_ARGS } catch { exit 5 }"], env={**os.environ, "NS_ARGS": args}, creationflags=0x08000000, capture_output=True)
    if not have(): raise ValueError("Windows did not give permission, so phones cannot connect yet. Press Turn on again and choose Yes.")
def start(handler):
    global door
    with lock:
        if door: return
        class Door(ThreadingHTTPServer):
            remote = True; daemon_threads = True; allow_reuse_address = os.name != "nt"; request_queue_size = 64
            def server_bind(self):      # skips looking up this computer's full name, which can hang for a long time on a Mac
                socketserver.TCPServer.server_bind(self); self.server_name, self.server_port = "naija-stream", self.server_address[1]
        try: door = Door((BIND, PORT), handler)
        except OSError as e: raise ValueError(f"Port {PORT} is used by another program: {e}")
        threading.Thread(target=door.serve_forever, daemon=True).start()
def stop():
    global door
    with lock: d, door = door, None
    if d: d.shutdown(); d.server_close()
def kind(ua):
    for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android phone" if "Mobile" in ua else "Android tablet"), ("Windows", "Windows PC"), ("Macintosh", "iPad or Mac"), ("Linux", "Linux PC")):
        if k in ua: return n
    return "Device"
def pair(R, ua, key="", code=""):
    """The key from the QR code, or the code typed by hand. Returns the device's own pass, or None. Five wrong codes stop code entry for five minutes."""
    with lock:
        if key: ok = hmac.compare_digest(key.encode(), R["key"].encode())
        else:
            wrong[:] = [t for t in wrong if time.time() - t < 300]
            if len(wrong) >= 5: raise ValueError("Too many wrong codes. Wait five minutes, or scan the QR code.")
            ok = hmac.compare_digest(code.encode(), R["code"].encode())
            if not ok: wrong.append(time.time())
        if not ok or not R["on"]: return None
        t = secrets.token_urlsafe(32); i = secrets.token_hex(6)
        R["devices"].append(dict(id=i, hash=digest(t), name=kind(ua), added=int(time.time()))); del R["devices"][:-30]; seen[i] = time.time(); return t
def who(R, cookies):
    """The connected device behind this request, or None."""
    if not R["on"]: return None
    t = next((c.split("=", 1)[1] for c in map(str.strip, (cookies or "").split(";")) if c.startswith(COOKIE + "=")), "")
    if not t: return None
    h = digest(t); d = next((d for d in R["devices"] if hmac.compare_digest(d["hash"], h)), None)
    if d: seen[d["id"]] = time.time()
    return d
def viewer(R, cookies="", key=None):
    """A TV, projector PC or OBS on another computer that opened a screen link. It may show the second screens, nothing else."""
    if not R["on"] or not R.get("view"): return False
    t = key if key is not None else next((c.split("=", 1)[1] for c in map(str.strip, (cookies or "").split(";")) if c.startswith(VIEW + "=")), "")
    return bool(t) and hmac.compare_digest(t.encode(), R["view"].encode())
def state(R):
    """For the page on this PC only: it holds the key."""
    on = bool(R["on"] and door)
    return dict(on=on, code=R["code"], port=PORT, linux=os.name != "nt", links=[dict(url=f"http://{a}:{PORT}", scan=f"http://{a}:{PORT}/r/{R['key']}", room=f"http://{a}:{PORT}/s/{R['view']}/room", stage=f"http://{a}:{PORT}/s/{R['view']}/stage") for a in addresses()] if on else [],
        devices=[dict(id=d["id"], name=d["name"], added=d["added"], now=time.time() - seen.get(d["id"], 0) < 45) for d in R["devices"]])
PAGE = r"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Connect to Naija Stream</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#14153A;color:#fff;font:18px/1.45 system-ui,sans-serif}main{width:min(340px,86vw);display:grid;gap:14px}h1{font-size:28px;margin:0;line-height:1.15}p{margin:0;color:#C9CBEA}
input{font:700 34px/1 system-ui;letter-spacing:.2em;text-align:center;padding:14px;border-radius:8px;border:2px solid #444D90;background:#1F2558;color:#fff;width:100%;box-sizing:border-box}button{font:800 19px system-ui;padding:15px;border:0;border-radius:8px;background:#12B76A;color:#06140d}#e{color:#FFC466;min-height:1.4em}:focus-visible{outline:3px solid #FFD21F}</style>
<main><h1>Connect to Naija Stream</h1><p>Type the 6-digit code shown on the streaming PC: Stream control, Phone and tablet. Or scan the QR code there.</p><form style="display:contents"><input id="c" inputmode="numeric" autocomplete="off" maxlength="7" aria-label="6-digit code" autofocus><button>Connect</button></form><p id="e" role="alert"></p></main>
<script>document.forms[0].onsubmit=async e=>{e.preventDefault();const r=await fetch('/pair',{method:'POST',headers:{'X-Naija':'1'},body:JSON.stringify({code:document.getElementById('c').value.replace(/\D/g,'')})}).then(r=>r.json()).catch(()=>({error:'The streaming PC does not answer'}));if(r.ok)location.href='/dock';else document.getElementById('e').textContent=r.error}</script></html>""".encode()
