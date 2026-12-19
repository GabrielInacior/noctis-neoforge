"""Faction court fires, round nine (19/12/2026): twelve animated 16 by 128 strips that burn in twelve different ways.

Round eight had one step-gradient in twelve palettes (only Bjornheim's hearth was a flame).  Each faction now has its own kind of fire, drawn as an
intensity field over eight looping frames and mapped to a six tone ramp with a 4 by 4 ordered dither (vanilla's lit blocks are banded, not smooth):

    bloodmaw   a bonfire: three broad tongues         dawn      a sun fire: narrow tall rays with a white core
    thornhide  burning wood: tongues with flying embers   draugr  a coal bed: pulsing cells separated by dark cracks
    vesper     a blood pulse: rings rippling outwards      lilin     violet wisps spiralling up
    moonhowl   moonlight: a soft drifting glow and rising motes   frost    cold fire: hard diagonal bands and glints
    gunwarden  a gas flame: one steady teardrop with a blue heart   nightblade  shadow fire: a dark flame with a bright blue rim
    strigoi    green brew: a liquid with rising bubbles     arcanum  rune motes: cyan sparks rising in columns

    python tools/tex9_fires.py [--out DIR] [--sheet FILE]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
F = 8
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

# six tones, dark to hot
RAMP = {
    "bloodmaw": ["#2a0c06", "#6a1a08", "#b0360c", "#e8661a", "#ffa63a", "#ffe9a0"],
    "dawn": ["#5a3a10", "#a56d16", "#e0a428", "#ffd24a", "#fff0a0", "#ffffe8"],
    "thornhide": ["#1e1a08", "#4a4a10", "#8a8a1a", "#c4b830", "#ffcf4a", "#fff3b0"],
    "draugr": ["#120806", "#3a0c08", "#7a1a0c", "#c43a14", "#ff7a2a", "#ffc070"],
    "vesper": ["#1a0408", "#4a0a14", "#8a1424", "#cc2238", "#ff4a64", "#ffb0b8"],
    "lilin": ["#140a24", "#341a5e", "#6a34b0", "#9c5aea", "#c9a0ff", "#f0e4ff"],
    "moonhowl": ["#161a2c", "#2c3458", "#58648e", "#8c98c4", "#c4ccee", "#f4f6ff"],
    "frost": ["#102236", "#1f4a72", "#3a86b4", "#74c4e8", "#bcecff", "#ffffff"],
    "gunwarden": ["#241408", "#5a3410", "#a46a1a", "#e8a838", "#ffd878", "#fff6d0"],
    "nightblade": ["#06060e", "#0e1030", "#1a1e5c", "#3040b0", "#6a7cff", "#c4ceff"],
    "strigoi": ["#0a1a0a", "#164a14", "#2c8a1c", "#58c832", "#9cff5a", "#e4ffc0"],
    "arcanum": ["#08181c", "#0e3a40", "#17707a", "#2cc0c4", "#6cf4e8", "#d8fff8"],
}


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tongues(n, spread, sharp, embers=0):
    def f(x, y, t):
        v = (15 - y) / 15.0
        H = .62 + .26 * math.sin(2 * math.pi * (x / 16 * n + t / F)) + .14 * math.sin(2 * math.pi * (x / 16 * (n * 2 + 1) - 2 * t / F + .3))
        H = max(.15, H)
        i = 1 - v / H
        i = max(0.0, i) ** sharp
        if i > 0:
            i = i * .85 + .15 * (1 - v)
        if embers and ((x * 7 + y * 3 + t * 5) % 23 == 0) and v > .5:
            i = max(i, .8)
        return min(1, i * spread)
    return f


def coals(phase):
    def f(x, y, t):
        cx, cy = x // 4, y // 4
        ph = ((cx * 3 + cy * 5) % 8) / 8.0
        i = .52 + .38 * math.sin(2 * math.pi * (t / F + ph))
        if x % 4 == 3 or y % 4 == 3:
            i = .06 + .12 * math.sin(2 * math.pi * (t / F + ph)) ** 2
        elif x % 4 == 0 and y % 4 == 0:
            i = min(1, i + .25)
        return i
    return f


def pulse(x, y, t):
    r = math.hypot(x - 7.5, y - 7.5)
    i = .5 + .42 * math.sin(2 * math.pi * (r / 5.5 - t / F))
    return max(0, min(1, i * (1.1 - r / 16)))


def wisps(x, y, t):
    ang = math.atan2(y - 7.5, x - 7.5)
    r = math.hypot(x - 7.5, y - 7.5)
    i = .5 + .5 * math.sin(2 * math.pi * (r / 8 * 1.6 + ang / (2 * math.pi) * 2 - t / F))
    return max(0, min(1, i ** 1.4 * (1.15 - r / 14)))


def moon(x, y, t):
    g = .38 + .22 * math.sin(2 * math.pi * (x / 16 + t / F)) * math.sin(2 * math.pi * (y / 16 + .3)) + .14 * math.sin(2 * math.pi * (y / 16 * 2 - t / F))
    mote = ((x * 5 + 3) % 16 == (y + 2 * t * 2) % 16) or ((x * 3 + 7) % 16 == (y + t * 2 + 5) % 16)
    return min(1, g + (.5 if mote else 0))


def frost(x, y, t):
    d = (x + y + t * 2) % 8
    i = .25 + (.35 if d < 3 else 0) + (.2 if d == 0 else 0)
    if (x * 7 + y * 11 + t * 3) % 29 == 0:
        i = 1
    return i + .12 * (1 - y / 15)


def gas(x, y, t):
    cx = 7.5 + .5 * math.sin(2 * math.pi * t / F) * (1 - (15 - y) / 15)
    top = 3.0 + .9 * math.sin(2 * math.pi * (t / F * 2))
    v = y - top
    if v < 0:
        return .08
    w = 4.6 * math.sin(min(1, v / 9) * math.pi / 2) ** .8 if v < 9 else 4.6
    d = abs(x - cx)
    if d > w:
        return .1 + .06 * (1 - y / 15)
    core = max(0.0, 1 - d / max(.8, w * .55)) * min(1, v / 8)
    return min(1, .38 + .3 * (1 - d / max(w, .1)) + .35 * core + (.25 if y > 11 else 0))


def shadow(x, y, t):
    base = tongues(3, 1.0, 1.0)
    inside = base(x, y, t) > .18
    if not inside:
        return 0.04
    nb = [base(x + dx, y + dy, t) > .18 if 0 <= x + dx < 16 and 0 <= y + dy < 16 else False for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return .95 if not all(nb) else .14 + .1 * base(x, y, t)


def brew(x, y, t):
    i = .3 + .22 * (y / 15) + .1 * math.sin(2 * math.pi * (x / 16 * 2 + t / F))
    for k, (bx, sp, r) in enumerate(((3, 1, 1.5), (8, 2, 2.0), (12, 1, 1.2), (6, 3, 1.0))):
        by = (15 - ((t * sp * 2 + k * 5) % 16))
        d = math.hypot(x - bx - .5 * math.sin(t + k), y - by)
        if abs(d - r) < .6:
            return 1.0
        if d < r - .5:
            i += .22
    return min(1, i)


def motes(x, y, t):
    i = .16 + .14 * (1 - y / 15)
    col = x % 4 == 1
    for k in range(2):
        yy = (15 - ((t * 2 + x * 5 + k * 8) % 16))
        if col and y == yy:
            return 1.0
        if col and y == yy + 1:
            i = max(i, .62)
    return i


STYLE = dict(
    bloodmaw=tongues(3, 1.18, .9), dawn=tongues(6, 1.25, .7), thornhide=tongues(2, 1.05, 1.0, embers=1),
    draugr=coals(0), vesper=pulse, lilin=wisps, moonhowl=moon, frost=frost, gunwarden=gas, nightblade=shadow, strigoi=brew, arcanum=motes)


def strip(line):
    ramp = [hexrgb(c) for c in RAMP[line]]
    fn = STYLE[line]
    a = np.zeros((16 * F, 16, 3), np.uint8)
    for t in range(F):
        for y in range(16):
            for x in range(16):
                i = max(0.0, min(1.0, fn(x, y, t)))
                k = i * 5 + (BAYER[y % 4, x % 4] - .5) * .9
                a[t * 16 + y, x] = ramp[max(0, min(5, int(round(k))))]
    return Image.fromarray(a, "RGB")


def sheet(path, imgs):
    from PIL import ImageDraw
    S, cols = 4, 12
    sh = Image.new("RGB", (len(imgs) * (16 * S + 4) + 4, F * (16 * S) // 4 * 1 + 40), (40, 40, 44))
    sh = Image.new("RGB", (len(imgs) * (16 * S + 4) + 4, 2 * 16 * S + 36), (40, 40, 44))
    d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(imgs.items()):
        x = 4 + i * (16 * S + 4)
        for r, f in enumerate((0, 3)):
            sh.paste(im.crop((0, f * 16, 16, f * 16 + 16)).resize((16 * S, 16 * S), Image.NEAREST), (x, 4 + r * 16 * S))
        d.text((x, 6 + 2 * 16 * S), n.replace("_court_fire", ""), fill=(255, 255, 255))
    sh.save(path)


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    imgs = {f"{n}_court_fire": strip(n) for n in STYLE}
    for n, im in imgs.items():
        im.save(out / f"{n}.png")
    if "--sheet" in a:
        sheet(a[a.index("--sheet") + 1], imgs)
