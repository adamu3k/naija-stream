"""Small jobs that must happen while OBS is closed. Runs each time you open Naija Stream."""
import json, os
import plat
CONF = os.path.join(plat.ROOT, "settings.json"); AITUM = os.path.join(plat.PLUGIN_CONFIG, "aitum-multistream", "config.json")

def wants_clean():
    try: return bool(json.load(open(CONF, encoding="utf-8")).get("twitch_clean", True))
    except (OSError, ValueError): return True

def twitch_clean(cfg, on):
    """Twitch as an extra platform: send the 'No music' sound track (number 4), or the full sound again. True if something changed."""
    changed = False
    for p in cfg.get("profiles", []):
        for o in p.get("outputs", []):
            if "twitch" not in (o.get("stream_server", "") + o.get("name", "")).lower(): continue
            if on and not (o.get("advanced") and o.get("audio_encoder")):      # sound options you set yourself stay
                o.update(advanced=True, audio_encoder="ffmpeg_aac", audio_track=3, audio_encoder_settings=dict(bitrate=160, rate_control="CBR")); changed = True
            elif not on and o.get("audio_track") == 3 and o.get("audio_encoder") == "ffmpeg_aac":
                for k in ("audio_encoder", "audio_track", "audio_encoder_settings"): o.pop(k, None)
                o["advanced"] = bool(o.get("video_encoder")); changed = True
    return changed

def main():
    if plat.obs_running() or not os.path.exists(AITUM): return
    try: cfg = json.load(open(AITUM, encoding="utf-8"))
    except ValueError: return
    if twitch_clean(cfg, wants_clean()):
        tmp = AITUM + ".new"; fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=1)
        os.replace(tmp, AITUM)

if __name__ == "__main__": main()
