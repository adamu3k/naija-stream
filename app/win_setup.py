"""Windows installer. Started by Install.bat. Run it again at any time to repair or update."""
import ctypes, json, os, secrets, shutil, subprocess, sys, time
import plat
import win_start as W
HERE = plat.ROOT                                            # the unzipped package ("files"), or the installed copy
DEST = os.path.join(os.environ["USERPROFILE"], "Streaming")
PLUG = os.path.join(os.environ["ProgramData"], "obs-studio", "plugins")
FOLDERS = ["Recordings", "Replays", "Vertical", "Clips", "Source Recordings", "Thumbnails", "Music", "media"]

AUTO = "--yes" in sys.argv                                  # no questions: used by automatic installs and tests
def ask(q): return "" if AUTO else input(q)
def yes(q, auto=False): return auto if AUTO else input(q + " [Y/N] ").strip().lower().startswith("y")
def stop(t): print("\n" + t); sys.exit(1)

def plugins(src):
    """Copy the OBS plugins. A plugin already installed next to OBS is left alone."""
    old = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(W.obs_exe()))), "obs-plugins", "64bit")
    for n in sorted(os.listdir(src)):
        if not os.path.isdir(os.path.join(src, n)): continue
        if os.path.exists(os.path.join(old, n + ".dll")): print("  already in OBS:", n); continue
        shutil.copytree(os.path.join(src, n), os.path.join(PLUG, n), dirs_exist_ok=True); print("  added:", n)

def admin(args):
    """Run this file again with a Windows permission prompt and wait for it."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
        "$p = Start-Process -FilePath $env:NS_EXE -ArgumentList $env:NS_ARGS -Verb RunAs -Wait -PassThru; exit $p.ExitCode"],
        env={**os.environ, "NS_EXE": sys.executable, "NS_ARGS": subprocess.list2cmdline(["-X", "utf8", os.path.abspath(__file__), *args])})
    return r.returncode == 0

def find_obs():
    while not W.obs_exe():
        print("\nOBS Studio is not on this computer yet.")
        if shutil.which("winget") and yes("Install it now with Windows' own installer (winget)?", True):
            subprocess.run(["winget", "install", "--id", "OBSProject.OBSStudio", "-e"] + (["--silent", "--accept-package-agreements", "--accept-source-agreements"] if AUTO else []))
            if W.obs_exe(): break
        if AUTO: stop("OBS could not be installed.")
        input("Install OBS from https://obsproject.com, then press Enter here. ")

def close_obs():
    while plat.obs_running():
        if AUTO: stop("OBS is open. Close it and run Install again.")
        input("\nOBS is open. Save your work, close OBS, then press Enter. ")

def copy():
    if os.path.normcase(HERE) == os.path.normcase(DEST): return
    os.makedirs(DEST, exist_ok=True)
    for d in ("app", "assets", "overlays", "python", "plugins"):
        shutil.copytree(os.path.join(HERE, d), os.path.join(DEST, d), dirs_exist_ok=True)
    for f in ("README.txt", "THIRD-PARTY.txt"): shutil.copy2(os.path.join(HERE, f), DEST)

def computer():
    """Say what was found here and what was chosen for it."""
    enc, main = plat.hw_encoder(); card = {"obs_nvenc_h264_tex": "NVIDIA", "h264_texture_amf": "AMD", "obs_qsv11_v2": "Intel"}.get(enc)
    print("  Processor threads:", os.environ.get("NAIJA_FAKE_CORES") or os.cpu_count()); print("  Graphics card for video:", card or "none found, the processor will do it")
    print("  Main stream made by:", "the graphics card" if main else "the processor"); print("  Quality to start with:", "1080p, 60 frames" if plat.strong() else "720p, 60 frames")
    free = shutil.disk_usage(DEST).free // 10 ** 9
    if free < 20: print(f"  Only {free} GB is free on this disk. Recordings need space.")

def listening():
    """The speech model is downloaded once. Everything else works without it."""
    import speech
    speech.HOME = os.path.join(DEST, "speech"); speech.MODEL = os.path.join(speech.HOME, "model")
    if speech.model(): return print("  Already here")
    try:
        seen = []
        def say(t):
            n = t.rstrip("%").rsplit(" ", 1)[-1]
            if not n.isdigit() or int(n) % 20 == 0 and n not in seen: seen.append(n); print(" ", t)
        speech.install(say)
    except Exception as e: print("  Not downloaded now:", e, "\n  The Listen button gets it later.")

def control():
    """Let the control panel talk to OBS on this computer, with a password only these two know."""
    p = os.path.join(plat.PLUGIN_CONFIG, "obs-websocket", "config.json")
    try: c = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): c = {}
    c.update(server_enabled=True, auth_required=True, first_load=False); c.setdefault("server_port", 4455); c.setdefault("alerts_enabled", False)
    if not c.get("server_password"): c["server_password"] = secrets.token_urlsafe(18)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: json.dump(c, f, indent=2)

def shortcuts():
    ps = """$s = New-Object -ComObject WScript.Shell
foreach ($d in [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs')) {
  $l = $s.CreateShortcut((Join-Path $d 'Naija Stream.lnk')); $l.TargetPath = $env:NS_EXE; $l.Arguments = $env:NS_ARGS
  $l.WorkingDirectory = $env:NS_DIR; $l.IconLocation = $env:NS_ICO; $l.Description = 'Open OBS and the stream control panel'; $l.Save() }"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], env={**os.environ, "NS_DIR": DEST, "NS_ICO": os.path.join(DEST, "assets", "icon.ico"),
        "NS_EXE": os.path.join(DEST, "python", "pythonw.exe"), "NS_ARGS": subprocess.list2cmdline(["-X", "utf8", os.path.join(DEST, "app", "win_start.py")])}, check=True)

def stop_server():
    """Close an older copy of our own overlay server so its files can be replaced."""
    exe = os.path.join(DEST, "python", "pythonw.exe")
    subprocess.run(["powershell", "-NoProfile", "-Command",
        "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | Where-Object { $_.ExecutablePath -eq $env:NS_EXE } | ForEach-Object { Stop-Process -Id $_.ProcessId }"],
        env={**os.environ, "NS_EXE": exe}); time.sleep(1)

def main():
    if "--plugins" in sys.argv: return plugins(os.path.join(HERE, "plugins"))
    print("Naija Stream setup\n==================\nThis adds the scenes, graphics and plugins to OBS on this computer.\nYour own OBS scenes, profiles and stream keys stay.")
    find_obs(); print("\nOBS found:", W.obs_exe()); close_obs()
    ini = lambda n: os.path.exists(os.path.join(plat.OBS_DIR, n))
    if ini("global.ini") and not ini("user.ini"): stop("This OBS is an old version. Update OBS to version 33 or newer, open it once, close it, then run Install again.")
    print("\n1. Copying to", DEST); stop_server(); copy()
    for f in FOLDERS: os.makedirs(os.path.join(DEST, f), exist_ok=True)
    print("2. Adding the OBS plugins")
    try: plugins(os.path.join(HERE, "plugins"))
    except PermissionError:
        print("  Windows will ask for permission.")
        if not admin(["--plugins"]): stop("The plugins were not added. Run Install again and choose Yes when Windows asks.")
    print("3. Checking this computer"); computer()
    print("4. Creating the scenes and profiles"); control()
    if subprocess.run([os.path.join(DEST, "python", "python.exe"), "-X", "utf8", os.path.join(DEST, "app", "build_obs.py")]).returncode: stop("The scenes were not created. The message above says why.")
    print("5. Getting the speech model for Bible listening (57 MB)"); listening()
    print("6. Adding the Naija Stream shortcut"); shortcuts()
    print("\nFinished. Use the Naija Stream icon on your desktop from now on.\nIn OBS, add your stream keys. Keys are never copied from another computer.")
    if yes("Open it now?"): subprocess.run([os.path.join(DEST, "python", "python.exe"), "-X", "utf8", os.path.join(DEST, "app", "win_start.py"), "--no-platforms"])

if __name__ == "__main__":
    code = 0
    try: main()
    except KeyboardInterrupt: print("\nStopped."); code = 1
    except SystemExit as e: code = e.code or 0
    except Exception as e:
        import traceback; traceback.print_exc(); print("\nSetup stopped because of the error above."); code = 1
    if "--pause" in sys.argv: input("\nPress Enter to close. ")
    sys.exit(code)
