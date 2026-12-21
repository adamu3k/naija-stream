"""Phone control and the names of people on screen, on a throwaway copy. Run: python tests/test_remote.py"""
import base64, http.client, json, os, shutil, socket, sys, tempfile, threading
HERE = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
for d in ("app", "overlays"): shutil.copytree(os.path.join(HERE, "..", d), os.path.join(TMP, d), ignore=shutil.ignore_patterns("__pycache__", "mine"))
sys.path.insert(0, os.path.join(TMP, "app"))
import design, remote, server
bad = 0
def check(name, ok, more=""):
    global bad
    print("PASS" if ok else "FAIL", name, more if not ok else "", flush=True); bad += not ok
def free():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]
design.PORT, remote.PORT = free(), free(); remote.BIND = "127.0.0.1"; remote.firewall = lambda: None      # no firewall question, nothing opened to the network
main = server.ThreadingHTTPServer(("127.0.0.1", design.PORT), server.H); main.daemon_threads = True; threading.Thread(target=main.serve_forever, daemon=True).start()
def req(port, path, body=None, cookie="", **h):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10); head = {"X-Naija": "1", **({"Cookie": cookie} if cookie else {}), **{k.replace("_", "-"): v for k, v in h.items()}}
    c.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body), head); r = c.getresponse(); b = r.read(); c.close()
    try: b = json.loads(b)
    except ValueError: pass
    return r.status, b, r.getheader("Set-Cookie") or "", r.getheader("Location")
here = lambda p, b=None, **h: req(design.PORT, p, b, **h); there = lambda p, b=None, **h: req(remote.PORT, p, b, **h)

# ---- phone control ----
try: there("/"); check("closed at first", False)
except OSError: check("closed at first", True)
check("turn on", "ok" in here("/api/remote", dict(cmd="on"))[1] and here("/api/remote")[1]["on"]); R = server.conf["remote"]
check("strangers get the code page", (r := there("/dock"))[0] == 401 and b"6-digit" in r[1] and there("/")[0] == 401)
check("strangers get nothing else", all(there(p)[0] == 401 for p in ("/api/settings", "/api/status", "/api/remote", "/media/logo.png", "/common.js", "/api/events", "/gfx.html")) and there("/api/studio", dict(cmd="clear"))[0] == 401 and there("/api/studio", dict(cmd="clear"), cookie="naija_device=guess")[0] == 401)
r = there("/r/" + R["key"], User_Agent="Mozilla/5.0 (iPhone)"); C = r[2].split(";")[0]
check("QR code connects", r[0] == 302 and r[3] == "/dock" and "HttpOnly" in r[2] and R["devices"][0]["name"] == "iPhone")
check("wrong QR code refused", there("/r/nope")[0] == 401 and there("/r/")[0] == 401)
check("phone opens the pages", all(there(p, cookie=C)[0] == 200 for p in ("/dock", "/panel", "/studio", "/common.js", "/api/settings")) and there("/", cookie=C)[3] == "/dock")
check("phone presses buttons", there("/api/studio", dict(cmd="clear"), cookie=C)[1] == {"ok": "Done"})
check("the button header is still needed", there("/api/studio", dict(cmd="clear"), cookie=C, X_Naija="0")[0] == 403)
check("other websites refused", there("/api/studio", dict(cmd="clear"), cookie=C, Origin="http://evil.example")[0] == 403 and there("/dock", cookie=C, Host="evil.example")[0] == 403 and here("/api/settings", Host="evil.example")[0] == 403)
check("codes stay on the PC", there("/api/remote", cookie=C)[0] == 403 and there("/api/remote", dict(cmd="off"), cookie=C)[0] == 403 and there("/api/update", dict(cmd="apply"), cookie=C)[0] == 403 and R["key"] not in json.dumps([there("/api/settings", cookie=C)[1], server.public(True)]) and "remote" not in here("/api/settings")[1])
here("/api/settings", dict(remote=dict(on=False, key="x", code="1", devices=[]))); check("settings cannot change the code", R["key"] != "x" and server.conf["remote"] is R)
check("pass is not kept in the settings", C.split("=")[1] not in open(server.CONF, encoding="utf-8").read())
def ws(cookie):
    s = socket.create_connection(("127.0.0.1", remote.PORT), 10); me = f"127.0.0.1:{remote.PORT}"
    s.sendall(f"GET /api/events HTTP/1.1\r\nHost: {me}\r\nOrigin: http://{me}\r\nCookie: {cookie}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\n\r\n".encode()); return s
s = ws(C); check("live news reaches the phone", b"101" in s.recv(200))
good = R["code"]; no = "000000" if good != "000000" else "111111"
r = there("/pair", dict(code=good), User_Agent="Mozilla/5.0 (Linux; Android 15)"); check("6-digit code connects", r[1] == {"ok": "Connected"} and "naija_device=" in r[2] and R["devices"][1]["name"] == "Android tablet")
check("wrong code refused", all(there("/pair", dict(code=no))[0] == 401 for _ in range(5))); check("too many wrong codes stop it", there("/pair", dict(code=good))[0] == 429 and there("/pair", [])[0] == 400)
here("/api/remote", dict(cmd="remove", id=R["devices"][0]["id"])); check("removed device is out", there("/dock", cookie=C)[0] == 401)
s.settimeout(5)
try:
    while s.recv(1 << 20): pass
    gone = True
except ConnectionError: gone = True
except OSError: gone = False
check("its open page is cut off at once", gone)
old = R["key"]; here("/api/remote", dict(cmd="new")); check("new code", R["key"] != old and there("/r/" + old)[0] == 401 and there("/dock", cookie=r[2].split(";")[0])[0] == 200)
here("/api/remote", dict(cmd="off"))
try: there("/dock"); check("turn off", False)
except OSError: check("turn off", not here("/api/remote")[1]["on"])

# ---- names ----
st = lambda: server.conf["studio"]; P = lambda **d: here("/api/people", d)[1]; on = lambda: server.live["on"].get("lower")
here("/api/settings", dict(studio=dict(people=[dict(name="Ama", role="Pastor"), dict(name="Kofi", role="Prophet"), dict(name="Esi", role="Deacon")])))
check("two names on screen", P(cmd="pair", a=2, b=0) == {"ok": "Saved"} and "ok" in P(cmd="two") and on()["name"] == "Esi" and on()["two"]["name"] == "Ama")
P(cmd="save", i=0, was="Ama", person=dict(name="Ama Mensah", role="Bishop")); check("a name on screen changes at once", on()["name"] == "Esi" and on()["two"]["name"] == "Ama Mensah" and on()["two"]["role"] == "Bishop")
check("vMix gets both names", server.feed()["name"] == "Esi" and server.feed()["name2"] == "Ama Mensah")
check("one name on screen", "ok" in P(cmd="show", i=1, was="Kofi") and on()["name"] == "Kofi" and "two" not in on())
check("an old list is refused", "error" in P(cmd="save", i=0, was="Ama", person=dict(name="X")) and "error" in P(cmd="show", i=9) and "error" in P(cmd="pair", a=1, b=1) and "error" in P(cmd="add", person=dict(name=" ")))
P(cmd="remove", i=1, was="Kofi"); check("removing keeps the right two", [st()["people"][k]["name"] for k in st()["lower"]["pair"]] == ["Esi", "Ama Mensah"])
P(cmd="add", person=dict(name="Yaw")); check("add a person", st()["people"][-1] == dict(name="Yaw", role=""))
check("400 quick presses all work", all("ok" in P(**d) for _ in range(200) for d in (dict(cmd="pair", a=0, b=1), dict(cmd="two"))))
print("failed:", bad, flush=True); os._exit(bool(bad))
