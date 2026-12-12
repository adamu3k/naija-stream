#!/usr/bin/env python3
"""Draw one transition per game. Each closes over the screen, then opens. Names on the command line redraw only those."""
import math, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import GAMES
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
N = 54   # 0.9 s at 60 fps
ease = lambda t: 1 - (1 - t) ** 3

def bars(t, v):
    accent, ink = v["accent"], v["ink"]; bars = []
    for r in range(6):
        d = r * .035
        a = ease(min(1, max(0, (t - d) / .30))); b = ease(min(1, max(0, (t - .53 - d) / .28)))
        x0, x1 = -140 + 2200 * b, -140 + 2200 * a
        if r % 2: x0, x1 = 1920 - x1, 1920 - x0
        if x1 - x0 < 1: continue
        y = r * 180; c = accent if r % 3 == 1 else ink
        bars.append(f'<rect x="{x0:.1f}" y="{y}" width="{x1-x0:.1f}" height="181" fill="{c}"/>')
        line = ink if c == accent else v["a2"]
        for k in range(int(x0 // 180), int(x1 // 180) + 1):
            cx = k * 180 + 90
            if not x0 + 80 < cx < x1 - 80: continue
            if (k + r) % 2:
                for q in (64, 44, 24):
                    bars.append(f'<circle cx="{cx}" cy="{y+90}" r="{q}" fill="none" stroke="{line}" stroke-width="4" opacity=".55"/>')
            else:
                bars.append(f'<path d="M{cx} {y+26}l64 64l-64 64l-64 -64ZM{cx} {y+56}l34 34l-34 34l-34 -34Z" fill="none" stroke="{line}" stroke-width="4" opacity=".55"/>')
    return "".join(bars)

# t runs 0 to 1. shut(t) goes 0 to 1 while closing, part(t) goes 0 to 1 while opening. Fully covered from .40 to .55.
shut = lambda t, d=0: ease(min(1, max(0, (t - d) / .30)))
part = lambda t, d=0: ease(min(1, max(0, (t - .56 - d) / .30)))
def diagonal(t, v, tilt=420):
    out = []
    for k, (c, d) in enumerate([(v["a2"], 0), (v["accent"], .045), (v["ink"], .09)]):
        a = -tilt - 60 + (1920 + 2 * tilt + 120) * shut(t, d); b = -tilt - 60 + (1920 + 2 * tilt + 120) * part(t, .09 - d)
        if a - b > 1: out.append(f'<path d="M{b+tilt:.0f} 0H{a+tilt:.0f}L{a:.0f} 1080H{b:.0f}Z" fill="{c}"/>')
    return "".join(out)
def slash(t, v):
    o = diagonal(t, v, 700); q = max(0, 1 - abs(t - .1) / .1) + max(0, 1 - abs(t - .6) / .1)
    return o + (f'<path d="M-40 1000Q960 520 1960 60Q960 {520+46*q:.0f} -40 1000Z" fill="#FFF8E8" opacity="{q:.2f}"/>' if q > 0 else "")
def ring(t, v, sides=0):
    out = []; big = 1180
    def shape(r, cw=True):
        if not sides: return f"M{960-r:.0f} 540a{r:.0f} {r:.0f} 0 1 1 {2*r:.0f} 0a{r:.0f} {r:.0f} 0 1 1 {-2*r:.0f} 0Z"
        return "M" + "L".join(f"{960+r*math.cos(math.pi/8+k*math.pi/4+t):.0f} {540+r*math.sin(math.pi/8+k*math.pi/4+t):.0f}" for k in range(8)) + "Z"
    for c, d in [(v["a2"], 0), (v["accent"], .045), (v["ink"], .09)]:
        a, b = big * 1.1 * shut(t, d), big * 1.1 * part(t, .09 - d)
        if a - b > 1: out.append(f'<path fill-rule="evenodd" d="{shape(a)}{shape(b) if b > 1 else ""}" fill="{c}"/>')
    return "".join(out)
def shards(t, v):
    r = random.Random(4); out = []
    for k in range(13):
        d = r.random() * .08; x = -260 + k * 180; up = k % 2; a, b = shut(t, d), part(t, d)
        y0, y1 = -60 + 1200 * b, -60 + 1200 * a
        if up: y0, y1 = 1080 - y1, 1080 - y0
        if y1 - y0 < 1: continue
        c = [v["accent"], v["ink"], v["ink2"], v["a2"], v["ink"]][k % 5]; s = 150
        out.append(f'<path d="M{x+s*(1-y0/1080):.0f} {y0:.0f}H{x+s*(1-y0/1080)+184:.0f}L{x+s*(1-y1/1080)+184:.0f} {y1:.0f}H{x+s*(1-y1/1080):.0f}Z" fill="{c}"/>')
    return "".join(out)
def speed(t, v):
    r = random.Random(9); out = []
    for k in range(36):
        d = r.random() * .09; a, b = -200 + 2400 * shut(t, d), -200 + 2400 * part(t, d)
        if a - b > 1: out.append(f'<rect x="{b:.0f}" y="{k*30}" width="{a-b:.0f}" height="31" fill="{[v["ink"], v["ink2"], v["accent"], v["ink"], v["a2"], v["ink"]][r.randrange(6)]}"/><rect x="{a-260:.0f}" y="{k*30}" width="260" height="31" fill="#fff" opacity=".35"/>')
    return "".join(out)
def blocks(t, v):
    r = random.Random(2); out = []
    for y in range(9):
        for x in range(16):
            d = r.random(); z = min(1, max(0, (t - d * .26) / .09)) * (1 - min(1, max(0, (t - .57 - d * .26) / .09))); c = [v["accent"], v["ink2"], "#8A6542", "#6B4A2E"][r.randrange(4)]
            if z > 0: w = 121 * z; out.append(f'<rect x="{x*120+60-w/2:.1f}" y="{y*120+60-w/2:.1f}" width="{w:.1f}" height="{w:.1f}" fill="{c}"/>')
    return "".join(out)
def light(t, v):
    z = min(1, t / .36) if t < .5 else 1 - min(1, max(0, (t - .56) / .4)); z = z * z * (3 - 2 * z)
    rays = "".join(f'<path d="M960 -200L{960+math.cos(k*.26+t*.5)*3000:.0f} {-200+math.sin(k*.26+t*.5)*3000:.0f}L{960+math.cos(k*.26+.12+t*.5)*3000:.0f} {-200+math.sin(k*.26+.12+t*.5)*3000:.0f}Z" fill="#fff" opacity=".35"/>' for k in range(13))
    return f'<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#FFF6DC"/><stop offset=".55" stop-color="#FFE2A0"/><stop offset="1" stop-color="#F2B544"/></linearGradient></defs><g opacity="{z:.3f}"><rect width="1920" height="1080" fill="url(#g)"/>{rays}</g>'
KIND = dict(bars=bars, slash=slash, shards=shards, speed=speed, blocks=blocks, light=light, circle=ring, octagon=lambda t, v: ring(t, v, 8))
def svg(i, v): return f'<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">{KIND[v["sting"]](i / (N - 1), v)}</svg>'

if __name__ == "__main__":
  only = sys.argv[1:]
  for g, v in GAMES.items():
    if only and g not in only: continue
    with tempfile.TemporaryDirectory() as d:
        def one(i):
            subprocess.run(["rsvg-convert", "-o", f"{d}/{i:03}.png"], input=svg(i, v).encode(), check=True)
        with ThreadPoolExecutor(4) as ex: list(ex.map(one, range(N)))
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-framerate", "60", "-i", f"{d}/%03d.png", "-c:v", "libvpx-vp9",
                        "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1",
                        f"{OUT}/stinger-{g}.webm"], check=True)
    print("stinger", g, flush=True)
