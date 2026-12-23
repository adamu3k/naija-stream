#!/usr/bin/env python3
"""Create the OBS profiles and scene collections. Run only while OBS is closed.
Existing files with the same name are copied to ~/Streaming/backups first."""
import configparser, io, json, os, shutil, subprocess, sys, time, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D, plat, prep

OBS = plat.OBS_DIR
ROOT = plat.ROOT; FR = plat.fwd(ROOT)
YTCSS = "body{background:transparent!important;margin:0;overflow:hidden}yt-live-chat-renderer,yt-live-chat-app,#chat,#item-scroller{background:transparent!important}yt-live-chat-header-renderer,yt-live-chat-message-input-renderer,#ticker,#reaction-control-panel-overlay{display:none!important}yt-live-chat-text-message-renderer{font-size:22px!important}#message,#author-name{color:#fff!important}"
HIDE = dict(c_lyrics="lyrics", c_verse="verse", c_versecam="verse", c_quote="quote", c_notes="notes", c_giving="giving", c_announce="announce", c_words="lyrics,verse,notes")   # already drawn by that scene
BK = os.path.join(ROOT, "backups", time.strftime("%Y%m%d-%H%M%S"))
MAIN = "6c69626f-6273-4c00-9d88-c5136d61696e"
VERT = "7c74a048-db98-428b-b622-c3a5477934e6"
U = f"http://127.0.0.1:{D.PORT}"
PROFILES = ["Naija Live 1080p60", "Naija Light 720p60", "Record Only HQ"]

def write(path, data):
    if os.path.exists(path):
        b = os.path.join(BK, os.path.relpath(path, OBS)); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(path, b)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f: f.write(data if isinstance(data, str) else json.dumps(data, indent=1))

def src(name, kind, settings, ver=None, mixers=0, filters=(), **kw):
    d = dict(prev_ver=553648131, name=name, uuid=str(uuid.uuid4()), id=kind, versioned_id=ver or kind, settings=settings, mixers=mixers, sync=0, flags=0,
        volume=1.0, balance=.5, enabled=True, muted=False, hotkeys={}, deinterlace_mode=0, deinterlace_field_order=0, monitoring_type=0,
        monitoring_enabled=False, private_settings={}); d.update(kw)
    if filters: d["filters"] = list(filters)
    return d

def browser(name, url, w, h, fps=30, off=False, audio=False, css=""):
    return src(name, "browser_source", dict(url=url, width=w, height=h, fps=fps, fps_custom=True, shutdown=off, restart_when_active=False,
        reroute_audio=audio, css=css, webpage_control_level=0), mixers=ALL if audio else 0)

ALL = 9      # sound tracks, as bits: 1 everything, 2 mic, 4 game, 8 no music, 16 music only
ENC, HWMAIN = plat.hw_encoder()
class Scene:
    def __init__(s, name, canvas=MAIN, w=1920, h=1080, extra=None):
        s.w, s.h, s.items = w, h, []
        s.d = src(name, "scene", dict(custom_size=False, items=s.items, **(extra or {})), canvas_uuid=canvas)
    def add(s, source, rect=None, mode=2, visible=True, locked=False):
        """mode 1 stretch, 2 fit inside, 3 fill and crop"""
        x, y, w, h = rect or (0, 0, 0, 0); f = 2 / s.h; i = len(s.items) + 1
        s.items.append(dict(name=source["name"], source_uuid=source["uuid"], visible=visible, locked=locked, rot=0.0,
            scale_ref=dict(x=float(s.w), y=float(s.h)), align=5, bounds_type=mode if rect else 0, bounds_align=0, bounds_crop=mode == 3,
            crop_left=0, crop_top=0, crop_right=0, crop_bottom=0, id=i, group_item_backup=False,
            pos=dict(x=float(x), y=float(y)), pos_rel=dict(x=(x - s.w / 2) * f, y=(y - s.h / 2) * f),
            scale=dict(x=1.0, y=1.0), scale_rel=dict(x=1.0, y=1.0), bounds=dict(x=float(w), y=float(h)), bounds_rel=dict(x=w * f, y=h * f),
            scale_filter="bicubic" if rect else "disable", blend_method="default", blend_type="normal",
            show_transition=dict(duration=0), hide_transition=dict(duration=0), private_settings={}))
        s.d["settings"]["id_counter"] = i
        return s

def record_filter(name, folder):
    # Off until switched on in OBS: right-click the source > Filters > Record mode.
    return src(name, "source_record_filter", dict(record_mode=0, stream_mode=0, replay_buffer=False,
        path=f"{FR}/Source Recordings/{folder}", filename_formatting=f"{folder} %CCYY-%MM-%DD %hh-%mm-%ss",
        rec_format="mkv", encoder=ENC, rate_control="CBR", bitrate=6000))

def saved(v):
    """Cameras and sound devices you already picked in this collection."""
    try: d = json.load(open(f"{OBS}/basic/scenes/{v['collection'].replace(' ', '_')}.json", encoding="utf-8"))
    except (OSError, ValueError): return {}
    return {x["name"]: x["settings"] for x in d.get("sources", []) + [d.get("AuxAudioDevice1") or {}, d.get("DesktopAudioDevice1") or {}, d.get("AuxAudioDevice2") or {}] if x.get("name") in ("Webcam", "Webcam 2", "Capture Card", "Mic", "Desktop Audio", "Mixer")}

def collection(g, v):
    S = []; church = v["kind"] == "church"; was = saved(v)
    def keep(x): S.append(x); return x
    q = f"&game={g}"
    ph = lambda n, c: keep(src(n, "color_source", dict(width=1920, height=1080, color=c), "color_source_v3"))
    def camera(n, **kw): return keep(src(n, plat.WEBCAM, {**({plat.CAMKEY: ""} if plat.ASK else dict(device_id="", buffering=False)), **was.get(n, {})}, **kw))
    cam = camera("Webcam", filters=[record_filter("Record camera only", "Camera")])
    # A camera over the network: phone, IP camera or another PC. Empty until you choose it in the panel. Its sound starts off.
    def net(n): return keep(src(n, "ffmpeg_source", dict(is_local_file=False, input="", input_format="", reconnect_delay_sec=3, buffering_mb=1, hw_decode=not plat.WIN, restart_on_activate=False, clear_on_media_end=True), mixers=ALL, muted=True))
    cs = Scene("[Camera]").add(ph("No camera yet", 0xFF66302A), D.FULL, 1, locked=True).add(cam, D.FULL, 3).add(net("Network Camera"), D.FULL, 3, visible=False)
    helpers = [cs]; gs = cs2 = clip = None
    if church:
        cs2 = Scene("[Camera 2]").add(ph("No second camera yet", 0xFF50211B), D.FULL, 1, locked=True).add(camera("Webcam 2"), D.FULL, 3).add(net("Network Camera 2"), D.FULL, 3, visible=False); helpers.append(cs2)
    else:
        cap = camera("Capture Card", mixers=13)
        gs = Scene("[Game]").add(ph("No game yet", 0xFF50211B), D.FULL, 1, locked=True)
        if plat.WIN: gs.add(keep(src("Game Capture", "game_capture", dict(capture_mode="any_fullscreen", capture_cursor=False))), D.FULL, 2)
        gs.add(cap, D.FULL, 2, visible=bool(was.get("Capture Card", {}).get(plat.CAMKEY)))
        gs.d["filters"] = [record_filter("Record game only", "Game")]; helpers.append(gs)
        clip = keep(src("Replay Clip", "ffmpeg_source", dict(is_local_file=True, local_file="", looping=False, restart_on_activate=True,
                    clear_on_media_end=False, hw_decode=True), mixers=1))
    music = keep(src("Background Music", "browser_source", dict(url=f"{U}/music.html", width=64, height=64, fps=1, fps_custom=True, shutdown=False, restart_when_active=False, reroute_audio=True, css="", webpage_control_level=0),
        mixers=1 | 16, filters=[src("Turn down while talking", "compressor_filter", dict(ratio=10.0, threshold=-38.0, attack_time=60, release_time=900, output_gain=0.0, sidechain_source="Mic"))]))
    als = Scene("[Alerts]").add(music).add(keep(browser("Naija Alerts", f"{U}/alerts.html?game={g}", 1920, 1080, 30, False, True))).add(
        keep(browser("Streamlabs Alerts", f"{U}/go/alerts", 1920, 1080, 30, False, True))); helpers.append(als)
    if church:      # the second screens: Bible and songs only for the room, and the preacher's screen. Shown with a projector or NDI, never on the stream.
        for k, n in (("room", "Room"), ("stage", "Stage")): helpers.append(Scene(f"[Screen] {n}").add(keep(browser(f"{n} Screen Page", f"{U}/screen?for={k}", 1920, 1080, 30)), D.FULL, 2, locked=True))
    valerts = keep(browser("Vertical Alerts", f"{U}/alerts.html?v=1{q}", D.VW, D.VH, 30))
    made = {}
    def once(name, *a, **kw):
        if name not in made: made[name] = keep(browser(name, *a, **kw))
        return made[name]
    def chat(r): return once(f"Live Chat {r[2]}x{r[3]}", f"{U}/go/chat?game={g}", r[2], r[3], 30, css=YTCSS)
    def gfx(key, vert=False):
        h = HIDE.get(key, ""); w = (D.VW, D.VH) if vert else (1920, 1080)
        return once(("Vertical" if vert else "Live") + " Graphics" + (f" without {h.replace(',', ', ')}" if h else ""), f"{U}/gfx.html?game={g}{'&v=1' if vert else ''}{'&skip=' + h if h else ''}", *w, 30)
    def build(s, key, parts, vert):
        if "game" in parts: s.add(gs.d, parts["game"], 3 if vert else 2)
        if "cam" in parts: s.add(cs.d, parts["cam"], 3)
        if "cam2" in parts: s.add(cs2.d, parts["cam2"], 3)
        if "clip" in parts: s.add(clip, parts["clip"], 2)
        if key != "clean": s.add(keep(browser((s.d["name"] + " Overlay") if vert else "Overlay " + s.d["name"][3:], f"{U}/overlay.html?scene={key}{'&v=1' if vert else ''}{q}", D.VW if vert else 1920, D.VH if vert else 1080)), locked=True)
        if "chat" in parts: s.add(chat(parts["chat"]), parts["chat"], 2)
        s.add(gfx(key, vert), locked=True).add(valerts if vert else als.d, locked=True); return s
    R = D.rects(g)
    scenes = [build(Scene(name, extra=dict(canvas=[dict(width=D.VW, height=D.VH, scene=link)])), key, R["h"][key], False) for name, key, _, link in D.scenes(g)]
    vert = [build(Scene(name, VERT, D.VW, D.VH, dict(order=n, canvas_active=n == 0)), key, R["v"][key], True) for n, (name, key, _) in enumerate(D.vscenes(g))]
    for s in scenes + helpers + vert: S.append(s.d)
    mic = src("Mic", plat.MIC, {"device_id": "default", **was.get("Mic", {})}, mixers=11, filters=[
        src("Noise removal", "noise_suppress_filter", dict(method="rnnoise"), "noise_suppress_filter_v2"),
        src("Compressor", "compressor_filter", dict(ratio=4.0, threshold=-20.0, attack_time=6, release_time=80, output_gain=4.0)),
        src("Limiter", "limiter_filter", dict(threshold=-3.0, release_time=60))])
    mixer = src("Mixer", plat.MIC, {"device_id": "default", **was.get("Mixer", {})}, mixers=9, muted=True, filters=[      # mixer, sound card or capture card sound. Off until you choose it.
        src("Noise removal", "noise_suppress_filter", dict(method="rnnoise"), "noise_suppress_filter_v2", enabled=False),
        src("Compressor", "compressor_filter", dict(ratio=4.0, threshold=-20.0, attack_time=6, release_time=80, output_gain=4.0), enabled=False),
        src("Limiter", "limiter_filter", dict(threshold=-3.0, release_time=60))])
    desk = src("Desktop Audio", plat.DESKTOP, {"device_id": "default", **was.get("Desktop Audio", {})}, mixers=13)
    sting = src("Naija Stinger", "obs_stinger_transition", dict(path=f"{FR}/assets/stinger-{g}.webm", tp_type=0, transition_point=430, hw_decode=False))
    move = src("Smooth Move", "move_transition", {})
    first = scenes[0].d["name"]
    return dict(name=v["collection"], DesktopAudioDevice1=desk, AuxAudioDevice1=mic, AuxAudioDevice2=mixer, sources=S, groups=[],
        scene_order=[dict(name=s.d["name"]) for s in scenes + helpers], current_scene=first, current_program_scene=first,
        canvases=[dict(info=dict(name="Aitum Vertical", uuid=VERT, private=False, flags=14))],
        current_transition="Naija Stinger", transition_duration=400, transitions=[sting, move],
        quick_transitions=[dict(name=n, duration=300, hotkeys=[], id=i, fade_to_black=False) for i, n in enumerate(["Cut", "Fade", "Smooth Move"], 1)],
        saved_projectors=[], preview_locked=False, scaling_enabled=False, scaling_level=0, scaling_off_x=0.0, scaling_off_y=0.0, modules={}, version=2)

def profile(name, out, fps, enc, rec_enc="none", rec=None, abr=160, main="obs_x264"):
    d = f"{OBS}/basic/profiles/{name.replace(' ', '_')}"
    write(d + "/basic.ini", f"""[General]
Name={name}

[Output]
Mode=Advanced
FilenameFormatting=%CCYY-%MM-%DD %hh-%mm-%ss
Reconnect=true
RetryDelay=2
MaxRetries=25

[AdvOut]
ApplyServiceSettings=true
Encoder={main}
AudioEncoder=ffmpeg_aac
TrackIndex=1
RecType=Standard
RecFilePath={FR}/Recordings
RecFormat2=hybrid_mp4
RecEncoder={rec_enc}
RecAudioEncoder=ffmpeg_aac
RecTracks=31
VodTrackEnabled=true
VodTrackIndex=4
Track1Bitrate={abr}
Track2Bitrate=160
Track3Bitrate=160
Track4Bitrate={abr}
Track5Bitrate=160
Track4Name=No music
Track5Name=Music only
Track1Name=Everything
Track2Name=Mic only
Track3Name=Game only
RecRB=true
RecRBTime=30
RecRBSize=512

[SimpleOutput]
RecRBPrefix=Replay

[Video]
BaseCX=1920
BaseCY=1080
OutputCX={out[0]}
OutputCY={out[1]}
FPSType=0
FPSCommon={fps}
ScaleType=bicubic
ColorFormat=NV12
ColorSpace=709
ColorRange=Partial

[Audio]
SampleRate=48000
ChannelSetup=Stereo
""")
    write(d + "/streamEncoder.json", enc)
    if rec: write(d + "/recordEncoder.json", rec)
    if not os.path.exists(d + "/service.json"):      # never overwrite a saved stream key
        write(d + "/service.json", dict(type="rtmp_common", settings=dict(service="YouTube - RTMPS",
            server="rtmps://a.rtmps.youtube.com:443/live2", key="", protocol="RTMPS")))

def x264(br, preset): return dict(rate_control="CBR", bitrate=br, preset=preset, keyint_sec=2, profile="high", bf=2)

def hw(kind, br):
    if kind == "obs_nvenc_h264_tex": return dict(rate_control="CBR", bitrate=br, keyint_sec=2, preset="p5", tune="hq", multipass="qres", profile="high", bf=2)
    if kind == "h264_texture_amf": return dict(rate_control="CBR", bitrate=br, keyint_sec=2, preset="quality", profile="high")
    if kind == "obs_qsv11_v2": return dict(rate_control="CBR", bitrate=br, keyint_sec=2, target_usage="TU4", profile="high")
    if kind == "obs_x264": return x264(br, "veryfast")
    if "videotoolbox" in kind: return dict(rate_control="CBR", bitrate=br, keyint_sec=2, profile="high")
    return dict(rate_control="CBR", bitrate=br, keyint_sec=2, profile=100, bf=0)

DOCKS = [("Bible, Songs and Music", "/dock", "b1a6f3d0-5c1e-4a0f-9d52-7a1e5d0c1001"), ("Stream Control", "/panel", "b1a6f3d0-5c1e-4a0f-9d52-7a1e5d0c1002"),
         ("Second Screen", "/dock?tab=screen", "b1a6f3d0-5c1e-4a0f-9d52-7a1e5d0c1003"), ("Naija Help", "/dock?tab=help", "b1a6f3d0-5c1e-4a0f-9d52-7a1e5d0c1004")]
def docks(c):
    """Add our docks to the OBS Docks menu. Docks you made yourself stay."""
    if not c.has_section("BasicWindow"): c.add_section("BasicWindow")
    try: L = json.loads(c.get("BasicWindow", "ExtraBrowserDocks", fallback="") or "[]")
    except ValueError: return
    ours = {u for _, _, u in DOCKS}; L = [x for x in L if x.get("uuid", "").lower() not in ours and x.get("uuid", "").lower().replace("-", "") not in {u.replace("-", "") for u in ours}]
    c.set("BasicWindow", "ExtraBrowserDocks", json.dumps(L + [dict(title=t, url=U + p, uuid=u) for t, p, u in DOCKS], separators=(",", ":")))

def main():
    if plat.obs_running(): sys.exit("Close OBS first.")
    only = sys.argv[1:]      # e.g. build_obs.py fc26 nba
    for g, v in D.GAMES.items():
        if only and g not in only: continue
        write(f"{OBS}/basic/scenes/{v['collection'].replace(' ', '_')}.json", collection(g, v)); print("scenes", v["collection"])
    if only: return
    m = dict(main=ENC) if HWMAIN else {}; e = (lambda br: hw(ENC, br)) if HWMAIN else (lambda br: x264(br, "veryfast"))
    profile(PROFILES[0], (1920, 1080), 60, e(6000), **m)
    profile(PROFILES[1], (1280, 720), 60, e(4500), **m)
    profile(PROFILES[2], (1920, 1080), 60, x264(6000, "veryfast"), "obs_x264", dict(rate_control="CRF", crf=18, preset="veryfast", keyint_sec=2, profile="high"), 320)
    ms = f"{OBS}/plugin_config/aitum-multistream/config.json"
    cfg = json.load(open(ms, encoding="utf-8")) if os.path.exists(ms) else {}
    plist = cfg.setdefault("profiles", [])
    o = lambda n, sv: dict(name=n, stream_server=sv, stream_key="", enabled=True, advanced=False)
    for n in PROFILES:      # only fill profiles that have no platforms yet, so saved keys are kept
        pr = next((x for x in plist if x.get("name") == n), None)
        if pr is None: pr = dict(name=n); plist.append(pr)
        if not pr.get("outputs"):
            pr["outputs"] = [o("Twitch", "rtmps://live.twitch.tv:443/app"), o("Kick", ""), o("Facebook", "rtmps://rtmp-api.facebook.com:443/rtmp/")]
    prep.twitch_clean(cfg, prep.wants_clean()); write(ms, cfg)
    vc = f"{OBS}/plugin_config/vertical-canvas/config.json"
    cur = (json.load(open(vc, encoding="utf-8")).get("canvas") or [{}])[0] if os.path.exists(vc) else {}
    if cur.get("width") != D.VW:
        cur.update(width=D.VW, height=D.VH, current_scene="V1 Starting", backtrack=False, streaming_match_main=False, recording_match_main=False,
            streaming_video_bitrate=4000, record_video_bitrate=4000, audio_bitrate=160, stream_advanced_settings=True, stream_encoder=ENC,
            stream_encoder_settings=hw(ENC, 4000),
            record_path=f"{FR}/Vertical", backtrack_path=f"{FR}/Vertical",
            stream_outputs=[dict(name="TikTok", stream_server="", stream_key="", enabled=True)])
        write(vc, dict(canvas=[cur]))
    p = f"{OBS}/user.ini"; c = configparser.RawConfigParser(strict=False); c.optionxform = str; c.read(p, encoding="utf-8-sig")
    if not c.has_section("Basic"): c.add_section("Basic")
    if not c.has_section("General"): c.add_section("General")
    if not c.has_option("General", "FirstRun"): c.set("General", "FirstRun", "true")      # skip the first-run wizard
    best = PROFILES[0 if plat.strong() else 1]; now = lambda k: c.get("Basic", k, fallback="")
    first = {"ConfigOnNewProfile": "false"}      # what you had open last time stays
    if now("Profile") not in PROFILES: first.update(Profile=best, ProfileDir=best.replace(" ", "_"))
    if now("SceneCollection") not in [v["collection"] for v in D.GAMES.values()]: first.update(SceneCollection="FC 26", SceneCollectionFile="FC_26.json")
    for k, val in first.items(): c.set("Basic", k, val)
    print("quality:", now("Profile") or best, "| video encoder:", ENC if HWMAIN else "obs_x264", "| vertical:", ENC)
    docks(c)
    b = io.StringIO(); c.write(b, space_around_delimiters=False); write(p, b.getvalue())
    print("done")

if __name__ == "__main__": main()
