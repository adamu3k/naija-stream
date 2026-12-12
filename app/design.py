"""Games, themes, scenes and geometry. Shared by the OBS builder and the overlay server.
world = the animated background. ink/ink2 = dark panels, soft = quiet text, a2 = second colour."""
def G(collection, title, world, accent, a2, ink, ink2, soft, cam, hype, sting, kind="game"):
    return dict(collection=collection, title=title, world=world, accent=accent, a2=a2, ink=ink, ink2=ink2, soft=soft, cam=cam, hype=hype, sting=sting, kind=kind)
GAMES = {
 "fc26":     G("FC 26", "FC 26", "pitch", "#1FD36C", "#E9FF70", "#06170F", "#0E2C1D", "#A9CDB9", "tr", "Ball don start to roll", "bars"),
 "phantom":  G("Phantom Blade", "Phantom Blade Zero", "ink", "#D9A441", "#B3262E", "#0B0E12", "#1B2129", "#B5BCC6", "tr", "Blade don comot", "slash"),
 "nba":      G("NBA 2K", "NBA 2K", "court", "#FF7A1F", "#FFD08A", "#1A0D08", "#331A0F", "#DDBFAE", "tl", "Na for the court we go settle am", "circle"),
 "fortnite": G("Fortnite", "Fortnite", "storm", "#35B8FF", "#B45CFF", "#141042", "#241C6B", "#B9BCEC", "ml", "Last man standing na me", "shards"),
 "apex":     G("Apex Legends", "Apex Legends", "ring", "#F0443A", "#FFB13D", "#170A0A", "#331514", "#DBB7B3", "ml", "Squad don land", "shards"),
 "racing":   G("Racing Sim", "Racing Sim", "road", "#FFD21F", "#FF3B30", "#0E0F12", "#23252C", "#BFC3CC", "tr", "Foot for throttle", "speed"),
 "gta6":     G("GTA VI", "GTA VI", "vice", "#FF4FA0", "#FFA94D", "#1A0B2E", "#34175A", "#D9BCE8", "br", "Wahala for the city", "circle"),
 "ghost":    G("Ghost of Yotei", "Ghost of Yōtei", "ghost", "#E0342B", "#E8C27A", "#12100E", "#2A2520", "#CFC4B4", "tr", "The wind dey show road", "slash"),
 "ufc":      G("UFC", "UFC", "octagon", "#E5252A", "#D4AF6A", "#0C0C0E", "#232327", "#C2C2C8", "tr", "Who wan collect?", "octagon"),
 "valorant": G("Valorant", "Valorant", "shards", "#FF4655", "#6FE0D2", "#0F1923", "#1E3040", "#B4C3CE", "ml", "Plant am, defend am", "shards"),
 "cod":      G("Call of Duty", "Call of Duty", "tactical", "#9BE15D", "#FFB020", "#0B0F0B", "#1B251B", "#B3C2AE", "br", "Enemy dey your back", "bars"),
 "tekken":   G("Tekken 8", "Tekken 8", "volt", "#7C5CFF", "#FF5A1F", "#0B0820", "#1D1645", "#BDB5E6", "br", "Round one. Make we go.", "slash"),
 "minecraft":G("Minecraft", "Minecraft", "voxel", "#6CC24A", "#7EC8F0", "#152313", "#2A4226", "#BFD6B6", "br", "Who thief my diamond?", "blocks"),
 "naija":    G("Naija Vibes", "Naija Vibes", "danfo", "#12B76A", "#FFC21A", "#10142F", "#1B2150", "#AEB6DE", "br", "Gist don land", "bars", "talk"),
 "variety":  G("Variety Gaming", "Variety Gaming", "adire", "#FF6FA3", "#35B8FF", "#10142F", "#1B2150", "#AEB6DE", "br", "Any game, we dey", "bars"),
 "church":   G("Church Service", "Church Service", "grace", "#F2B544", "#7A6BFF", "#14153A", "#24266B", "#C9CBF0", "br", "Welcome to church", "light", "church"),
}
CAMS = {"tr": (1488, 32, 400, 225), "tl": (32, 32, 400, 225), "ml": (32, 400, 400, 225), "br": (1488, 771, 400, 225)}
FULL = (0, 0, 1920, 1080)
CLIP = (96, 96, 1728, 972)      # where replays play
# name, key, what goes in it (rectangles; cam "auto" = per game), vertical scene it links to
SCENES = [
 ("01 Starting Soon",    "starting",   {}, "V1 Starting"),
 ("02 Intro",            "intro",      {}, "V1 Starting"),
 ("03 Gameplay",         "game",       dict(game=FULL, cam="auto"), "V2 Cam + Game"),
 ("04 Gameplay Clean",   "clean",      dict(game=FULL), "V3 Game Full"),
 ("05 Gameplay Big Cam", "bigcam",     dict(game=FULL, cam=(1248, 660, 640, 360)), "V2 Cam + Game"),
 ("06 Gameplay + Chat",  "gamechat",   dict(game=(32, 56, 1440, 810), cam=(1504, 56, 384, 216), chat=(1504, 296, 384, 570)), "V2 Cam + Game"),
 ("07 Full Cam",         "cam",        dict(cam=FULL), "V4 Cam Full"),
 ("08 Cam + Chat",       "camchat",    dict(cam=(72, 214, 1232, 693), chat=(1368, 214, 480, 693)), "V8 Cam + Chat"),
 ("09 Side by Side",     "split",      dict(game=(32, 188, 1180, 664), cam=(1244, 188, 644, 664)), "V2 Cam + Game"),
 ("10 Lobby",            "lobby",      dict(game=(672, 56, 1216, 684), cam=(32, 56, 608, 684)), "V2 Cam + Game"),
 ("11 Instant Replay",   "replay",     dict(clip=CLIP), "V5 Replay"),
 ("12 Slow-Mo Replay",   "slowmo",     dict(clip=CLIP), "V5 Replay"),
 ("13 Highlights",       "highlights", dict(clip=CLIP), "V5 Replay"),
 ("14 Versus",           "versus",     {}, "V1 Starting"),
 ("15 Scoreboard",       "score",      dict(game=FULL, cam="auto"), "V2 Cam + Game"),
 ("16 We Win",           "win",        dict(cam=(660, 300, 600, 480)), "V4 Cam Full"),
 ("17 BRB",              "brb",        {}, "V6 BRB"),
 ("18 Socials",          "socials",    dict(cam=(1120, 190, 700, 700)), "V4 Cam Full"),
 ("19 Goals",            "goals",      dict(cam=(1120, 190, 700, 700)), "V4 Cam Full"),
 ("20 Ending",           "ending",     {}, "V7 Ending"),
 ("21 Chat Wall",        "chatwall",   dict(chat=(560, 208, 800, 720)), "V8 Cam + Chat"),
]
VW, VH = 720, 1280
VFULL = (0, 0, 720, 1280)
VCLIP = (0, 360, 720, 405)
VSCENES = [
 ("V1 Starting",   "starting", {}),
 ("V2 Cam + Game", "game",     dict(game=(0, 405, 720, 875), cam=(0, 0, 720, 405))),
 ("V3 Game Full",  "clean",    dict(game=VFULL)),
 ("V4 Cam Full",   "cam",      dict(cam=VFULL)),
 ("V5 Replay",     "replay",   dict(clip=VCLIP)),
 ("V6 BRB",        "brb",      {}),
 ("V7 Ending",     "ending",   {}),
 ("V8 Cam + Chat", "camchat",  dict(cam=(40, 150, 640, 480), chat=(40, 670, 640, 450))),
]
# Church: "cam" is the main camera, "cam2" a second camera (wide shot, host or sign-language interpreter).
CHURCH = [
 ("01 Service Starting", "starting",    {}, "V1 Starting"),
 ("02 Welcome",          "c_welcome",   {}, "V1 Starting"),
 ("03 Main Camera",      "c_live",      dict(cam=FULL), "V2 Camera"),
 ("04 Second Camera",    "c_live2",     dict(cam2=FULL), "V2 Camera"),
 ("05 Worship",          "c_worship",   dict(cam=FULL), "V3 Camera + Words"),
 ("06 Lyrics Full",      "c_lyrics",    {}, "V3 Camera + Words"),
 ("07 Sermon",           "c_sermon",    dict(cam=FULL), "V2 Camera"),
 ("08 Sermon Notes",     "c_notes",     dict(cam=(64, 190, 1088, 700)), "V3 Camera + Words"),
 ("09 Scripture + Camera","c_versecam", dict(cam=(1104, 0, 816, 1080)), "V3 Camera + Words"),
 ("10 Scripture Full",   "c_verse",     {}, "V3 Camera + Words"),
 ("11 Quote",            "c_quote",     {}, "V3 Camera + Words"),
 ("12 Giving",           "c_giving",    dict(cam=(64, 120, 1010, 568)), "V4 Giving"),
 ("13 Announcements",    "c_announce",  dict(cam=(96, 216, 1152, 648)), "V2 Camera"),
 ("14 Two People",       "c_two",       dict(cam=(64, 200, 880, 660), cam2=(976, 200, 880, 660)), "V2 Camera"),
 ("15 Sign Language",    "c_sign",      dict(cam=FULL, cam2=(1456, 608, 400, 400)), "V2 Camera"),
 ("16 Prayer",           "c_prayer",    {}, "V1 Starting"),
 ("17 Testimony",        "c_testimony", dict(cam=(660, 130, 1196, 673)), "V2 Camera"),
 ("18 Church Chat",      "c_chat",      dict(cam=(72, 214, 1232, 693), chat=(1368, 214, 480, 693)), "V2 Camera"),
 ("19 Short Break",      "brb",         {}, "V1 Starting"),
 ("20 Thank You",        "ending",      {}, "V5 Ending"),
]
CHURCH_V = [
 ("V1 Starting",       "starting", {}),
 ("V2 Camera",         "c_live",   dict(cam=VFULL)),
 ("V3 Camera + Words", "c_words",  dict(cam=(0, 0, 720, 620))),
 ("V4 Giving",         "c_giving", dict(cam=(0, 0, 720, 405))),
 ("V5 Ending",         "ending",   {}),
]
PORT = 7788

def scenes(game): return CHURCH if GAMES[game]["kind"] == "church" else SCENES
def vscenes(game): return CHURCH_V if GAMES[game]["kind"] == "church" else VSCENES
def fill(game, parts): return {k: CAMS[GAMES[game]["cam"]] if r == "auto" else r for k, r in parts.items()}
def rects(game):
    return dict(h={k: fill(game, p) for _, k, p, _ in scenes(game)}, v={k: fill(game, p) for _, k, p in vscenes(game)})
