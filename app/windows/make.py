#!/usr/bin/env python3
"""Build Naija-Stream-Windows.zip. Contains no settings, keys, pictures or recordings.
--keep also leaves the open folder, which installer.nsi turns into the .exe."""
import glob, hashlib, json, os, shutil, sys, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); PARTS = os.path.join(HERE, "parts")
OUT = os.path.join(ROOT, "Windows"); PK = os.path.join(OUT, "Naija-Stream-Windows"); F = os.path.join(PK, "files")
# zip, folder inside it, plugin name, project page, version
PLUGINS = [("aitum-multistream-windows-programdata", "aitum-multistream", "Aitum/obs-aitum-multistream", "1.0.10"),
    ("vertical-canvas-windows-programdata", "vertical-canvas", "Aitum/obs-vertical-canvas", "1.6.9"),
    ("move-transition-3.2.2-windows-programdata", "move-transition", "exeldro/obs-move-transition", "3.2.2"),
    ("source-record-0.5.0-windows-OBS33", "source-record", "exeldro/obs-source-record", "0.5.0"),
    ("replay-source-1.8.2-windows", "replay-source", "exeldro/obs-replay-source", "1.8.2"),
    ("obs-shaderfilter-2.6.1-windows", "obs-shaderfilter", "exeldro/obs-shaderfilter", "2.6.1"),
    ("obs-composite-blur-1.6.1-windows-x64", "obs-composite-blur", "FiniteSingularity/obs-composite-blur", "1.6.1"),
    ("obs-advanced-masks-1.6.1-windows-x64", "obs-advanced-masks", "FiniteSingularity/obs-advanced-masks", "1.6.1")]

def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(data)
def fetch():
    """Download the parts in parts.json. Every file must match its checksum."""
    os.makedirs(PARTS, exist_ok=True)
    for p in json.load(open(f"{HERE}/parts.json")):
        f = os.path.join(PARTS, p["file"])
        if not os.path.exists(f):
            print("  downloading", p["file"])
            with urllib.request.urlopen(urllib.request.Request(p["url"], headers={"User-Agent": "NaijaStream"}), timeout=60) as r, open(f + ".part", "wb") as o: shutil.copyfileobj(r, o)
            os.replace(f + ".part", f)
        if hashlib.sha256(open(f, "rb").read()).hexdigest() != p["sha256"]: raise SystemExit(f"{p['file']} does not match its checksum. Delete it and try again.")

def wheels():
    """Python packages for listening, unpacked next to the bundled Python."""
    site = f"{F}/python/Lib/site-packages"
    for w in glob.glob(f"{PARTS}/*.whl"):
        with zipfile.ZipFile(w) as a:
            for i in a.namelist():
                if i.endswith("/") or ".." in i or "/tests/" in i or "portaudio-binaries/" in i and not i.endswith("libportaudio64bit.dll"): continue
                top, _, rest = i.partition("/")
                if top.endswith(".data"):
                    kind, _, rel = rest.partition("/")
                    if kind in ("purelib", "platlib"): put(f"{site}/{rel}", a.read(i))
                else: put(f"{site}/{i}", a.read(i))

crlf = lambda t: t.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")

def plugin(z, n):
    """Any release layout -> <name>/bin/64bit/<name>.dll and <name>/data/..."""
    a = zipfile.ZipFile(os.path.join(PARTS, z + ".zip")); dll = 0; data = 0
    for i in a.namelist():
        if i.endswith("/") or "32bit" in i: continue
        if os.path.basename(i) == n + ".dll": put(f"{F}/plugins/{n}/bin/64bit/{n}.dll", a.read(i)); dll += 1; continue
        for mark in (f"data/obs-plugins/{n}/", f"{n}/data/", "data/"):
            if mark in i:
                rel = i.split(mark, 1)[1]
                if rel and ".." not in rel: put(f"{F}/plugins/{n}/data/{rel}", a.read(i)); data += 1
                break
    assert dll == 1 and data, (n, dll, data); print(f"  {n}: {data} data files")

def main():
    fetch(); shutil.rmtree(PK, ignore_errors=True); os.makedirs(F)
    skip = shutil.ignore_patterns("__pycache__", "windows", "*.sh", "*.bak*")
    for d in ("app", "assets", "overlays"): shutil.copytree(f"{ROOT}/{d}", f"{F}/{d}", ignore=skip)
    for z, n, _, _ in PLUGINS: plugin(z, n)
    with zipfile.ZipFile(f"{PARTS}/python-3.14.11-embed-amd64.zip") as a: a.extractall(f"{F}/python")
    pth = glob.glob(f"{F}/python/python*._pth")[0]
    put(pth, crlf(os.path.basename(pth).replace("._pth", ".zip") + "\n.\nLib\\site-packages\n..\\app\n"))      # this Python only looks where this file says
    wheels()
    shutil.copy2(f"{HERE}/icon.ico", f"{F}/assets/icon.ico")
    put(f"{PK}/Install.bat", crlf("""@echo off
title Naija Stream setup
cd /d "%~dp0"
if not exist "files\\python\\python.exe" (
  echo Please extract the zip first: right-click it and choose Extract All.
  pause
  exit /b 1
)
"files\\python\\python.exe" -X utf8 "files\\app\\win_setup.py" %*
echo.
pause
"""))
    txt = open(f"{HERE}/README.txt", encoding="utf-8").read(); put(f"{PK}/README.txt", crlf(txt)); put(f"{F}/README.txt", crlf(txt))
    tp = "This package includes unmodified copies of these programs.\n\nOBS plugins, GNU General Public License version 2. The licence is in GPL-2.0.txt.\nSource code:\n"
    tp += "".join(f"  {n} {v}: https://github.com/{r}\n" for _, n, r, v in PLUGINS)
    tp += "\nPython 3.14.11, https://www.python.org. Licence in python\\LICENSE.txt.\nListening: sherpa-onnx 2.0.4 and sherpa-onnx-core (Apache 2.0), numpy 2.5.5 (BSD), python-sounddevice 0.5.6 with PortAudio (MIT), cffi 2.1.1 (MIT),\npycparser 3.12 (BSD).\nBackground remover: ONNX Runtime 1.32.0 (MIT); the silueta model from rembg (MIT) is downloaded when first used. Licences are in python\\Lib\\site-packages. The speech model is downloaded at setup: Kroko community model, CC BY-SA.\nFonts: SIL Open Font License, in overlays\\fonts.\nqrcode-generator 2.0.4 by Kazuhiko Arase, MIT licence.\nBible texts: 31 Bibles from eBible.org, public domain or CC BY-SA 4.0. Each one:\n"
    tp += "".join(f"  {v['name']} ({v['abbr']}): " + ("public domain" if v["licence"].startswith("Public") else v["copyright"] + ", CC BY-SA 4.0") + "\n" for v in json.load(open(f"{ROOT}/app/bible/index.json", encoding="utf-8")))
    put(f"{F}/THIRD-PARTY.txt", crlf(tp)); put(f"{F}/plugins/GPL-2.0.txt", open(f"{HERE}/GPL-2.0.txt", "rb").read())
    z = f"{OUT}/Naija-Stream-Windows.zip"
    if os.path.exists(z): os.remove(z)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as a:
        for d, _, fs in os.walk(PK):
            for x in sorted(fs): p = os.path.join(d, x); a.write(p, os.path.relpath(p, OUT))
    if "--keep" not in sys.argv: shutil.rmtree(PK)
    print(z, round(os.path.getsize(z) / 1e6, 1), "MB")
main()
