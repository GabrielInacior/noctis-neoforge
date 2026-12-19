"""Potions and gems, round eight (19/12/2026): the weak ones of round seven, drawn as ASCII sprites.

beast_draught was a log, wildheart_salve a green ball and barkskin_salve a tin lid; none read as a brew next to vanilla's bottles.  Now a corked flask with a
fang in the liquid, a tied jar of green salve and a bark pot with moss on its lid.  umbral_quartz was one flat grey hexagon (a cut crystal cluster now, two
prisms with lit facets) and rootstone a dark disc (a stone knuckle bound with living roots).

    python tools/tex8_trinkets.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L

BEAST = [
    "................",
    "................",
    "......kkkk......",
    "......kKKk......",
    "......gHHg......",
    ".....gHhhhg.....",
    ".....ghRRhg.....",
    "....gHLLLLRg....",
    "...gHLLRRRRRg...",
    "...gHLRRWRRrg...",
    "...gLRRrWwRrg...",
    "...gLRRRrwRrg...",
    "...gRRRRrrrDg...",
    "....gRRrrrDg....",
    ".....ggDDgg.....",
    "................",
]
BEAST_P = {"g": (62, 80, 92), "H": (176, 204, 216), "h": (122, 150, 164), "R": (150, 42, 40), "r": (104, 28, 32), "L": (204, 78, 62), "D": (66, 18, 26),
           "W": (248, 240, 220), "w": (206, 192, 164), "k": (112, 76, 44), "K": (178, 130, 78)}

WILD = [
    "................",
    "................",
    "................",
    "................",
    "....kkkkkkkk....",
    "...kKKKKKKKKk...",
    "...kKKKKKKkKk...",
    "....ttTttTtt....",
    "...gHHHHHHHHg...",
    "..gHSSSSSSSShg..",
    "..gHSSSwSSSSsg..",
    "..gHSSSSSSsssg..",
    "..ghSSssssssdg..",
    "...gsssssssdg...",
    "....gggggggg....",
    "................",
]
WILD_P = {"g": (50, 82, 56), "H": (170, 212, 176), "h": (120, 170, 128), "S": (150, 208, 70), "s": (104, 164, 50), "d": (60, 112, 40), "w": (230, 250, 190),
          "k": (110, 74, 42), "K": (170, 122, 72), "t": (60, 140, 70), "T": (110, 196, 92)}

BARK = [
    "................",
    "................",
    "......mMm.......",
    ".....mMMMm......",
    "....bBBlBBb.....",
    "...bBBBBBBBb....",
    "..bdddddddddb...",
    "..tTtTtTtTtTt...",
    "..bBBlBBBBlBb...",
    "..bBbBBBBBBBb...",
    "..bBBBBlBBBBb...",
    "...bBBBBBBBb....",
    "...bdBBBBBdb....",
    "....bdddddb.....",
    "................",
    "................",
]
BARK_P = {"b": (52, 34, 22), "B": (122, 84, 52), "l": (164, 120, 78), "d": (78, 50, 30), "t": (122, 140, 66), "T": (88, 106, 50), "m": (60, 120, 48), "M": (102, 172, 72)}

UMBRAL = [
    "................",
    ".......00.......",
    "......0ww0......",
    ".....0w440......",
    ".....0w4330.....",
    "..00.0w43320.00.",
    ".0ww00w43320w0..",
    ".0w4300w4332w30.",
    ".0w43300433033..",
    ".0w433204332110.",
    "..0433220332210.",
    "..0332211022210.",
    "...022110022100.",
    "....0011000110..",
    ".....00000000...",
    "................",
]

ROOT = [
    "................",
    "................",
    "......0000......",
    "....00wwww00....",
    "...0wwaa443g0...",
    "..0waa44433gg0..",
    "..0a44g4333g20..",
    ".0a44g444g3320..",
    ".0a4g44434g320..",
    ".0a44g4g33g220..",
    "..0a443g322g0...",
    "..00433g2210g0..",
    "...00g2110gg00..",
    "....0g000g0.....",
    "...0g0...0g0....",
    "................",
]


def build():
    stone = L.ramp_pal("#9a8f9c", .36, 1.25, spec="#f4eefa")
    um = L.ramp_pal("#9c7fc8", .32, 1.3, spec="#f6ecff")
    um["w"] = (236, 222, 252)
    rt = L.ramp_pal("#8a7a62", .36, 1.2, spec="#f2ead4")
    rt["g"] = (76, 150, 66)
    rt["a"] = (170, 156, 130)
    return {"beast_draught": (BEAST, BEAST_P), "wildheart_salve": (WILD, WILD_P), "barkskin_salve": (BARK, BARK_P),
            "umbral_quartz": (UMBRAL, um), "rootstone": (ROOT, rt)}


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    for n, (rows, pal) in build().items():
        L.save(n, L.pad(rows), pal, out)
    print("trinkets written to", out)


# ------------------------------------------------------------------------------------------------------------------ belts
import math

import numpy as np
from PIL import Image


def belt(strap, strap_hi, strap_lo, buckle, buckle_hi, buckle_lo, gem, mark, tuft=None, spikes=None):
    """A belt laid in a loop: an oval band two pixels wide with a front plate and a hanging tail, instead of a flat 16 px bar (round seven's girdles were
    the full width of the icon and 40 percent bigger than vanilla's lead and saddle).  Lit upper left, shaded lower right, outline the dark step."""
    a = np.zeros((16, 16, 4), np.uint8)
    cx, cy, rx, ry = 7.5, 7.0, 5.6, 4.0
    band = set()
    for y in range(16):
        for x in range(16):
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            if 0.8 <= d <= 1.16:
                band.add((x, y))
    def put(c, col):
        x, y = c
        if 0 <= x < 16 and 0 <= y < 16:
            a[y, x] = (*col, 255)
    outline = set()
    for (x, y) in band:
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in band:
                outline.add(n)
    # tail hangs from the plate down to the right
    tail = {(10, 12), (11, 12), (10, 13), (11, 13), (11, 14), (12, 14)}
    body = band | tail
    outline = {n for c in body for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)) if n not in body}
    dark = tuple(int(v * .5) for v in strap_lo)
    for c in outline:
        put(c, dark)
    for (x, y) in body:
        d = math.hypot((x - cx) / rx, (y - cy) / ry)
        col = strap_hi if (x + y < 13 and d < 1.0) else (strap_lo if (x + y > 17 or d > 1.1) else strap)
        put((x, y), col)
    # stitches or marks along the band
    for (x, y) in sorted(band):
        if (x * 3 + y) % 5 == 0 and x + y < 16:
            put((x, y), mark)
    if tuft:
        for (x, y) in sorted(outline):
            if y < cy and (x + y) % 3 == 0:
                put((x, y), tuft)
    if spikes:
        for (x, y) in ((3, 4), (6, 2), (9, 2), (12, 4)):
            put((x, y), spikes[0]); put((x, y - 1), spikes[1])
    # front plate over the lower middle
    plate = [(6, 9), (7, 9), (8, 9), (9, 9), (6, 10), (7, 10), (8, 10), (9, 10), (6, 11), (7, 11), (8, 11), (9, 11), (7, 12), (8, 12)]
    pl = set(plate)
    for c in {n for q in pl for n in ((q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)) if n not in pl}:
        put(c, tuple(int(v * .45) for v in buckle_lo))
    for (x, y) in plate:
        put((x, y), buckle_hi if (x == 6 or y == 9) else (buckle_lo if (x == 9 or y == 11) else buckle))
    for c in ((7, 10), (8, 10)):
        put(c, gem)
    return a


BELTS = {
    "pelt_girdle": dict(strap=(126, 88, 56), strap_hi=(170, 124, 80), strap_lo=(84, 56, 36), buckle=(214, 204, 180), buckle_hi=(244, 238, 220), buckle_lo=(156, 146, 124),
                        gem=(70, 54, 40), mark=(198, 160, 110), tuft=(190, 150, 100)),
    "crimson_cincture": dict(strap=(138, 36, 48), strap_hi=(190, 64, 74), strap_lo=(86, 20, 32), buckle=(206, 160, 52), buckle_hi=(250, 220, 120), buckle_lo=(140, 100, 30),
                             gem=(236, 70, 90), mark=(230, 120, 120)),
    "blaze_sash": dict(strap=(214, 100, 24), strap_hi=(255, 170, 50), strap_lo=(150, 56, 20), buckle=(250, 190, 60), buckle_hi=(255, 240, 150), buckle_lo=(190, 120, 30),
                       gem=(255, 250, 200), mark=(255, 210, 90), spikes=((255, 200, 70), (255, 120, 30))),
    "gehenite_girdle": dict(strap=(70, 66, 84), strap_hi=(118, 112, 138), strap_lo=(40, 36, 52), buckle=(150, 146, 168), buckle_hi=(214, 210, 232), buckle_lo=(90, 86, 108),
                            gem=(176, 90, 240), mark=(138, 132, 160)),
}

if __name__ == "__main__":
    for n, kw in BELTS.items():
        Image.fromarray(belt(**kw)).save(Path(out) / f"{n}.png")
    print("belts written to", out)
