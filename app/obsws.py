"""Tiny obs-websocket v5 client (standard library only). Talks to OBS on this computer."""
import base64, hashlib, json, os, socket, struct, uuid
import plat
CFG = os.path.join(plat.PLUGIN_CONFIG, "obs-websocket", "config.json")

class OBSError(Exception):
    pass

class OBS:
    def __init__(self, timeout=8, events=0):
        cfg = json.load(open(CFG, encoding="utf-8"))
        self.s = socket.create_connection(("127.0.0.1", cfg.get("server_port", 4455)), timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.buf = b""
        while b"\r\n\r\n" not in self.buf:
            d = self.s.recv(4096)
            if not d:
                raise OBSError("OBS closed the connection")
            self.buf += d
        self.buf = self.buf.split(b"\r\n\r\n", 1)[1]
        hello = self._recv()["d"]
        ident = {"rpcVersion": 1, "eventSubscriptions": events}
        if "authentication" in hello:
            a = hello["authentication"]
            h = lambda x: base64.b64encode(hashlib.sha256(x.encode()).digest()).decode()
            ident["authentication"] = h(h(cfg["server_password"] + a["salt"]) + a["challenge"])
        self._send({"op": 1, "d": ident})
        if self._recv()["op"] != 2:
            raise OBSError("OBS refused the password")

    def _read(self, n):
        while len(self.buf) < n:
            d = self.s.recv(65536)
            if not d:
                raise OBSError("OBS closed the connection")
            self.buf += d
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _recv(self):
        data = b""
        while True:
            b0, b1 = self._read(2)
            n = b1 & 127
            if n == 126: n = struct.unpack(">H", self._read(2))[0]
            elif n == 127: n = struct.unpack(">Q", self._read(8))[0]
            p = self._read(n)
            op = b0 & 15
            if op == 8: raise OBSError("OBS closed the connection")
            if op == 9: self._frame(10, p); continue
            if op == 10: continue
            data += p
            if b0 & 128: return json.loads(data)

    def _frame(self, op, p):
        m = os.urandom(4); n = len(p)
        h = bytes([128 | op]) + (bytes([128 | n]) if n < 126 else
            bytes([254]) + struct.pack(">H", n) if n < 65536 else bytes([255]) + struct.pack(">Q", n))
        self.s.sendall(h + m + bytes(c ^ m[i % 4] for i, c in enumerate(p)))

    def _send(self, o):
        self._frame(1, json.dumps(o).encode())

    def call(self, req, **data):
        rid = str(uuid.uuid4())
        self._send({"op": 6, "d": {"requestType": req, "requestId": rid, "requestData": data}})
        while True:
            m = self._recv()
            if m["op"] == 7 and m["d"]["requestId"] == rid:
                st = m["d"]["requestStatus"]
                if not st["result"]:
                    raise OBSError(f"{req}: {st.get('comment', st['code'])}")
                return m["d"].get("responseData") or {}

    def close(self):
        self.s.close()
