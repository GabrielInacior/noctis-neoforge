"""Round eleven (10): four belts that were one loop in four colours (mask IoU 0.98: blaze_sash, crimson_cincture, gehenite_girdle, pelt_girdle).
All four were redrawn flat; by eye only gehenite_girdle and pelt_girdle beat the loops they replace (a belt lying flat reads as a belt; the new blaze_sash was a
blob and the new crimson_cincture no better than the old rope loop), so ADOPT writes those two and the other two loops stay.

    blaze_sash         a cloth sash tied in a knot, two tails hanging with flame-tongued ends
    crimson_cincture   a monk's cincture: a twisted crimson rope loop, a knot at the foot, two tasselled cords
    gehenite_girdle    a girdle of five riveted plates of dark violet metal with a large gem on the middle plate
    pelt_girdle        a leather strap edged with grey fur tufts above and below, a bone toggle through a loop

    python tools/tex11_belts.py [--out DIR]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L
from tex11_lib import Grid

ICONS = {}
ADOPT = ("gehenite_girdle", "pelt_girdle")


def pal_of(**groups):
    p = {}
    for keys, base in groups.items():
        for ch, c in zip(keys, D.ramp(base, 5, .42, 1.5)):
            p[ch] = c
    return p


def icon(name, rows, pal):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, [len(r) for r in rows])
    ICONS[name] = (rows, pal)


icon("blaze_sash", [
    "................",
    "................",
    "................",
    ".LLLLLLLLLLLLLL.",
    ".MMMMMMMLLMMMMM.",
    ".DDDDDDMLLMDDDD.",
    "......DMMMMD....",
    ".....DMMLMMD....",
    "....LMMD.DMML...",
    "....MMD...DMM...",
    "....MMD...DMM...",
    "...LMD.....DML..",
    "...MD.......DM..",
    "...YM.Y...Y.MY..",
    "....Y.......Y...",
    "................"],
     {**pal_of(dMmlL="#d8561c"), "Y": "#ffc84a", "D": "#8a2a10", "M": "#d8561c", "L": "#f08a30"})

# crimson_cincture: a rope loop by rule, then the knot and cords
g = Grid()
for y in range(16):
    for x in range(16):
        e = ((x + .5 - 8) / 6.4) ** 2 + ((y + .5 - 6.2) / 4.4) ** 2
        if .52 <= e <= 1.0:
            a = math.atan2(y + .5 - 6.2, x + .5 - 8)
            g.px(x, y, ("L" if int(a * 4.2 + 20) % 2 else "M") if y + .5 < 6.2 else ("M" if int(a * 4.2 + 20) % 2 else "D"))
g.rect(7, 10, 9, 12, "K"); g.px(7, 10, "L"); g.px(9, 12, "D")
for (x, y) in ((6, 13), (6, 14), (5, 15), (10, 13), (10, 14), (11, 15), (8, 13), (8, 14)):
    g.px(x, y, "M")
for (x, y) in ((5, 15), (6, 15), (10, 15), (11, 15), (9, 15), (8, 15)):
    g.px(x, y, "T")
ICONS["crimson_cincture"] = (g.rows(), {**pal_of(DMKlL="#a8203a"), "K": "#c8304a", "D": "#6a1224", "M": "#a8203a", "L": "#e0506a", "T": "#e8c060"})

g = Grid()
for x0, x1 in ((1, 3), (4, 6), (9, 11), (12, 14)):
    g.rect(x0, 5, x1, 10, "M"); g.rect(x0, 5, x1, 5, "L"); g.rect(x0, 10, x1, 10, "D"); g.px(x0, 6, "L"); g.px(x1, 9, "D")
    g.px(x0 + 1, 7, "r")
g.rect(6, 4, 9, 11, "N"); g.rect(6, 4, 9, 4, "L"); g.rect(6, 11, 9, 11, "D")
g.rect(7, 6, 8, 9, "V"); g.px(7, 6, "W"); g.px(8, 9, "v")
g.put(2, 11, ["c", "c"]); g.put(13, 11, ["c", "c"])
ICONS["gehenite_girdle"] = (g.rows(), {**pal_of(DMNLl="#5a4a7a"), "r": "#9a8ac0", "c": "#8a90a4", "V": "#c84aff", "v": "#7a1ab0", "W": "#f0c8ff", "L": "#8a78b0", "M": "#5a4a7a", "N": "#6e5c92", "D": "#34284c"})

# pelt_girdle
g = Grid()
g.rect(1, 6, 14, 9, "S")
g.rect(1, 6, 14, 6, "T"); g.rect(1, 9, 14, 9, "s")
for x in range(1, 15):
    if x % 2:
        g.px(x, 5, "F"); g.px(x, 10, "f")
    else:
        g.px(x, 4 if x % 4 == 0 else 5, "F"); g.px(x, 11 if x % 4 == 0 else 10, "f")
g.rect(6, 6, 9, 9, "N"); g.rect(7, 7, 8, 8, "h")
g.rect(6, 12, 9, 12, ".")
g.put(7, 3, [" ", ])
g.put(6, 11, [" "])
for (x, y) in ((7, 10), (8, 10), (7, 11), (8, 11), (7, 12), (8, 12), (6, 13), (7, 13), (8, 13), (9, 13)):
    g.px(x, y, "B")
g.px(6, 13, "b"); g.px(9, 13, "b")
ICONS["pelt_girdle"] = (g.rows(), {**pal_of(sSTtT="#7a4a2c"), "S": "#7a4a2c", "T": "#a8683c", "s": "#4a2a18", "F": "#c4c0cc", "f": "#8a8694", "N": "#b8a050", "h": "#6a4a20", "B": "#f0e8d0", "b": "#b8ac8c"})


def build(out):
    for n, (rows, pal) in ICONS.items():
        if n not in ADOPT:
            continue
        L.save_arr(n, L.outlined(rows, pal, .5, lit=1.5), out)
    return len(ADOPT)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "belt icons ->", out)
