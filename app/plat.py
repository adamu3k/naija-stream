"""Where things live on Linux, Windows and macOS."""
import os, subprocess, sys
WIN = os.name == "nt" or bool(os.environ.get("NAIJA_FAKE_WINDOWS"))
MAC = not WIN and (sys.platform == "darwin" or bool(os.environ.get("NAIJA_FAKE_MAC")))
ASK = WIN or MAC      # OBS lists the cameras itself (on Linux they are read from /sys)
APP = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(APP)
OBS_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "obs-studio") if WIN else os.path.expanduser("~/Library/Application Support/obs-studio") if MAC else os.path.expanduser("~/.config/obs-studio")
PLUGIN_CONFIG = os.path.join(OBS_DIR, "plugin_config")
WEBCAM, CAMKEY = ("dshow_input", "video_device_id") if WIN else ("macos-avcapture", "device") if MAC else ("v4l2_input", "device_id")
MIC, DESKTOP = ("wasapi_input_capture", "wasapi_output_capture") if WIN else ("coreaudio_input_capture", "sck_audio_capture") if MAC else ("pulse_input_capture", "pulse_output_capture")
fwd = lambda p: p.replace("\\", "/")

def obs_running():
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq obs64.exe", "/NH"], capture_output=True, text=True, errors="replace", creationflags=0x08000000)
        return "obs64.exe" in r.stdout.lower()
    return subprocess.run(["pgrep", "-x", "OBS" if sys.platform == "darwin" else "obs"], capture_output=True).returncode == 0

def hw_encoder():
    """Video encoder for the vertical stream, and whether the graphics card can also do the main one."""
    if MAC: return "com.apple.videotoolbox.videoencoder.ave.avc", True      # the Mac's own video encoder
    if not WIN: return "ffmpeg_vaapi_tex", False
    gpus = os.environ.get("NAIJA_FAKE_GPU", "")
    if os.name == "nt":
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"], capture_output=True, text=True, errors="replace", creationflags=0x08000000)
        gpus = r.stdout
    g = gpus.lower()
    if "nvidia" in g and any(k in g for k in ("rtx", "gtx", "quadro")): return "obs_nvenc_h264_tex", True
    few = int(os.environ.get("NAIJA_FAKE_CORES") or os.cpu_count() or 4) < 12      # a small processor should leave video to the graphics card
    if "radeon" in g or "amd" in g: return "h264_texture_amf", few
    if "intel" in g: return "obs_qsv11_v2", few
    return "obs_x264", False

def strong():
    """Enough power for 1080p at 60 frames? If not, the 720p60 profile is chosen at first setup."""
    n = int(os.environ.get("NAIJA_FAKE_CORES") or os.cpu_count() or 4); enc, main = hw_encoder()
    return not WIN or main and (n >= 8 or enc == "obs_nvenc_h264_tex" and n >= 6) or n >= 12
