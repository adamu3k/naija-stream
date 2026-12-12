"""The offline speech engine: where it lives and how to get it. Nothing you say leaves this computer."""
import hashlib, os, shutil, subprocess, sys, tarfile, urllib.request
import plat
HOME = os.path.join(plat.ROOT, "speech"); MODEL = os.path.join(HOME, "model")
URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06.tar.bz2"      # Kroko community model, CC BY-SA
SHA = "c8676e5ff9ac2a85296e53ee0fd4d5fb1db6770e7a7647166eeafe349ade6834"
PACKAGES = ["sherpa-onnx==2.0.4", "sherpa-onnx-core==2.0.4", "numpy==2.5.5"]
PY = os.path.join(plat.ROOT, "python", "python.exe") if os.name == "nt" else os.path.join(HOME, "venv", "bin", "python")

def engine():
    if os.name == "nt": return os.path.isdir(os.path.join(plat.ROOT, "python", "Lib", "site-packages", "sherpa_onnx"))
    return os.path.exists(os.path.join(HOME, "venv", "ok"))
def model(): return os.path.exists(os.path.join(MODEL, "encoder.onnx"))
def ready(): return engine() and model()

def install(say=print):
    """Download what is missing. say(text) reports progress."""
    os.makedirs(HOME, exist_ok=True)
    if not engine():
        if os.name == "nt": raise OSError("The speech engine is missing. Run Install again.")
        say("Installing the speech engine"); v = os.path.join(HOME, "venv")
        subprocess.run([sys.executable, "-m", "venv", "--clear", v], check=True, capture_output=True)
        subprocess.run([PY, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--only-binary", ":all:", *PACKAGES], check=True, capture_output=True)
        open(os.path.join(v, "ok"), "w").close()
    if not model():
        part = os.path.join(HOME, "model.part"); h = hashlib.sha256(); n = 0; pct = -1
        req = urllib.request.Request(URL, headers={"User-Agent": "NaijaStream"})
        with urllib.request.urlopen(req, timeout=30) as r, open(part, "wb") as f:
            size = int(r.headers.get("Content-Length") or 0)
            while b := r.read(1 << 18):
                f.write(b); h.update(b); n += len(b)
                if size and 100 * n // size > pct: pct = 100 * n // size; say(f"Downloading the speech model, {pct}%")
        if h.hexdigest() != SHA: os.remove(part); raise OSError("The speech model download was damaged. Try again.")
        tmp = MODEL + ".tmp"; shutil.rmtree(tmp, ignore_errors=True)
        with tarfile.open(part) as t: t.extractall(tmp, filter="data")
        shutil.rmtree(MODEL, ignore_errors=True); os.replace(os.path.join(tmp, os.listdir(tmp)[0]), MODEL); shutil.rmtree(tmp, ignore_errors=True); os.remove(part)
    say("Ready")

if __name__ == "__main__": install()
