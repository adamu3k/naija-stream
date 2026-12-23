"""Runs on its own at low priority: sound in, words out as JSON lines. Started and stopped by the server."""
import json, os, subprocess, sys
import numpy as np, sherpa_onnx
RATE, STEP = 16000, 1600
model, device = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""

def out(**k): sys.stdout.write(json.dumps(k) + "\n"); sys.stdout.flush()

def wav():
    """A recorded file at normal speed, for tests."""
    import time, wave
    with wave.open(device[5:]) as w:
        r, ch = w.getframerate(), w.getnchannels()
        while b := w.readframes(r // 10):
            x = np.frombuffer(b, "<i2").astype(np.float32).reshape(-1, ch).mean(axis=1) / 32768
            yield np.interp(np.arange(0, len(x), r / RATE), np.arange(len(x)), x).astype(np.float32); time.sleep(.1)
    for _ in range(20): yield np.zeros(STEP, np.float32)

def linux():
    cmd = ["ffmpeg", "-v", "error", "-re", "-i", device[5:], "-ar", str(RATE), "-ac", "1", "-f", "s16le", "-"] if device.startswith("file:") else \
          ["parec", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=80", "--client-name=Naija Stream"] + (["--device=" + device] if device and device != "default" else [])
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    while b := p.stdout.read(STEP * 2): yield np.frombuffer(b[:len(b) // 2 * 2], "<i2").astype(np.float32) / 32768

def windows():
    import queue, sounddevice as sd
    api = next((i for i, a in enumerate(sd.query_hostapis()) if "WASAPI" in a["name"]), None); pick = None
    for i, d in enumerate(sd.query_devices()):
        if d["hostapi"] == api and d["max_input_channels"] and device and device.lower() == d["name"].lower(): pick = i
    if pick is None: pick = sd.query_hostapis(api)["default_input_device"] if api is not None else None
    q = queue.Queue(50); ch = min(2, sd.query_devices(pick, "input")["max_input_channels"])
    def cb(data, frames, t, status):
        try: q.put_nowait(data.copy())
        except queue.Full: pass
    with sd.InputStream(samplerate=RATE, blocksize=STEP, device=pick, channels=ch, dtype="float32", callback=cb, extra_settings=sd.WasapiSettings(auto_convert=True) if api is not None else None):
        while True: yield q.get().mean(axis=1)

if os.name == "nt":
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)      # below normal, so games and OBS come first
else: os.nice(10)
f = lambda n: os.path.join(model, n)
rec = sherpa_onnx.OnlineRecognizer.from_transducer(tokens=f("tokens.txt"), encoder=f("encoder.onnx"), decoder=f("decoder.onnx"), joiner=f("joiner.onnx"), num_threads=1,
    enable_endpoint_detection=True, rule1_min_trailing_silence=2.0, rule2_min_trailing_silence=.8, rule3_min_utterance_length=20)
st = rec.create_stream(); last = ""; n = 0; peak = 0.0; out(ready=True)
for x in wav() if device.startswith("file:") and device.lower().endswith(".wav") else windows() if os.name == "nt" or sys.platform == "darwin" else linux():
    peak = max(peak, float(np.abs(x).max()) if len(x) else 0); n += 1
    st.accept_waveform(RATE, x)
    while rec.is_ready(st): rec.decode_stream(st)
    text = rec.get_result(st).strip(); end = rec.is_endpoint(st)
    if text and (text != last or end): out(text=text, final=end)
    last = text
    if end: rec.reset(st); last = ""
    if n % 3 == 0: out(level=round(peak, 3)); peak = 0.0
if last: out(text=last, final=True)
