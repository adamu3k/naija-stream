"""Windows: opens everything you need to stream. Overlays, OBS, the control panel and your platform pages."""
import json, os, subprocess, sys, time, urllib.request, webbrowser, winreg
import design, plat, prep
URL = f"http://127.0.0.1:{design.PORT}"
PYW = os.path.join(plat.ROOT, "python", "pythonw.exe")
HKLM, HKCU = winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER

def reg(root, key, name=""):
    try:
        with winreg.OpenKey(root, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k: return winreg.QueryValueEx(k, name)[0]
    except OSError: return ""

def obs_exe():
    for d in (reg(HKLM, r"SOFTWARE\OBS Studio"), reg(HKLM, r"SOFTWARE\WOW6432Node\OBS Studio"), os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "obs-studio"),
              r"C:\Program Files (x86)\Steam\steamapps\common\OBS Studio"):
        f = os.path.join(d, "bin", "64bit", "obs64.exe") if d else ""
        if f and os.path.isfile(f): return f
    return ""

def up():
    try: return urllib.request.urlopen(URL + "/base.css", timeout=2).status == 200
    except OSError: return False

def server():
    """Start the overlay server in the background if it is not running yet."""
    if up(): return True
    log = open(os.path.join(plat.ROOT, "server.log"), "w", encoding="utf-8")
    subprocess.Popen([PYW, "-X", "utf8", os.path.join(plat.APP, "server.py")], cwd=plat.ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                     creationflags=0x00000008 | 0x00000200)      # no window, keeps running after this closes
    for _ in range(60):
        if up(): return True
        time.sleep(.25)
    return False

def obs():
    f = obs_exe()
    if f and not plat.obs_running(): prep.main(); subprocess.Popen([f], cwd=os.path.dirname(f))      # OBS must start from its own folder
    return bool(f)

def panel():
    edge = reg(HKLM, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe")
    if edge and os.path.isfile(edge): subprocess.Popen([edge, f"--app={URL}/panel"])
    else: webbrowser.open(URL + "/panel")

def message(text):
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, text, "Naija Stream", 0x30)

def main():
    if not server(): return message("The overlays did not start. Look in server.log in the Streaming folder.")
    if not obs(): message("OBS was not found. Install OBS from obsproject.com, then run Install again.")
    if "--no-platforms" not in sys.argv:
        for u in json.load(urllib.request.urlopen(URL + "/api/settings", timeout=5)).get("platforms", []): webbrowser.open(u)
    time.sleep(2); panel()

if __name__ == "__main__": main()
