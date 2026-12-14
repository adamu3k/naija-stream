"""Small helpers in the control server: YouTube links and PC font names."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))
import server
bad = 0
def check(name, ok):
    global bad
    print(("PASS " if ok else "FAIL ") + name); bad += not ok
check("youtube links", all(server.yt_id(u) == "dQw4w9WgXcQ" for u in ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "https://youtu.be/dQw4w9WgXcQ", "https://www.youtube.com/watch?list=x&v=dQw4w9WgXcQ", "https://music.youtube.com/watch?v=dQw4w9WgXcQ", "https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ")))
check("not youtube", server.yt_id("amazing grace") is None and server.yt_id("https://example.com/watch?v=x") is None)
f = lambda n: server.STYLE.sub("", n)
check("font families", f("Abrade-BlackItalic") == "Abrade" and f("Segoe UI Bold") == "Segoe UI" and f("Times New Roman") == "Times New Roman" and f("Arial") == "Arial" and f("Montserrat ExtraBold Italic") == "Montserrat")
check("text settings", all(k in server.DEFAULT["studio"]["text"] for k in ("scale", "verse", "lyrics", "font", "head")))
sys.exit(1 if bad else 0)
