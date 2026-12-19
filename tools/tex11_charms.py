"""Round eleven (5): nine charms, seals and circlets that the round ten audit marked weak or that read as something else.

    sunburst_pin           a gold sun brooch: round face, a ruby boss, eight rays, the steel pin crossing behind
    umbral_quartz_clasp    a cloak clasp: a dark quartz point held by silver claws on a bar with two chain stubs
    zealots_seal           a wax seal with an irregular edge, an embossed flame in a ring, two ribbon tails
    zealot_sigil           a gold ring badge on a cord with a flame standing in it
    sigil_mist             a silver blue medallion on a hoop; three mist curls are chased into the face
    ashen_halo             a tilted ash ring (back arc dark, front arc light) cracked with ember, sparks above
    nemesis_claws          three bone talons fanning from a leather and red thread binding
    thorn_diadem           a circlet of thorn vine with thorns standing out and a red rose with two leaves
    fang_crown             an iron band with five ivory fangs standing up and three red gems

    python tools/tex11_charms.py [--out DIR]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L
from tex11_lib import Grid

ICONS = {}


def pal(**groups):
    p = {}
    for keys, base in groups.items():
        r = D.ramp(base, 5, .45, 1.55)
        for ch, c in zip(keys, r):
            p[ch] = c
    return p


def lit(x, y, cx, cy, lo=1.4):
    """5 tone index (0 dark .. 4 light) of a pixel on a disc lit from the upper left."""
    d = ((x - cx) * -.65 + (y - cy) * -.75)
    return 4 if d > 2.6 else 3 if d > .9 else 2 if d > -1.0 else 1 if d > -2.6 else 0


def disc(g, cx, cy, r, keys, hole=0.0, wob=None):
    for y in range(16):
        for x in range(16):
            dd = math.hypot(x + .5 - cx, y + .5 - cy)
            rr = r + (wob(math.atan2(y + .5 - cy, x + .5 - cx)) if wob else 0)
            if hole <= dd <= rr:
                g.px(x, y, keys[lit(x + .5, y + .5, cx, cy)])


def reg(name, g, p):
    ICONS[name] = (g, p)


# ------------------------------------------------------------------------------------------------------------------------------- sunburst_pin
g = Grid()
g.line((1, 14), (14, 2), "p")
g.px(1, 14, "q"); g.px(14, 2, "q")
disc(g, 7.5, 8.0, 3.9, "abcde")
for k in range(8):
    a = k * math.pi / 4
    for t in (4.6, 5.4, 6.2):
        x, y = int(7.5 + math.cos(a) * t + (.5 if math.cos(a) >= 0 else -.5)), int(8.0 + math.sin(a) * t + (.5 if math.sin(a) >= 0 else -.5))
        g.px(x, y, "e" if t < 5 else "d" if k in (5, 6, 7, 0) else "c")
g.rect(7, 7, 8, 8, "r"); g.px(7, 7, "R")
reg("sunburst_pin", g, {**pal(abcde="#e0a828"), "p": "#9aa2b4", "q": "#d8e0ec", "r": "#b0182c", "R": "#ff6070"})

# ------------------------------------------------------------------------------------------------------------------------------- umbral_quartz_clasp
reg("umbral_quartz_clasp", Grid().put(0, 1, [
    "                ",
    "      vv        ",
    "     vVWv       ",
    "    vVVVVv      ",
    "    vVWVVu      ",
    "   SvVVVVuS     ",
    "   SSvVVuSS     ",
    "   SSSuuuSS     ",
    " cMMMMMMMMMMMc  ",
    "  cMLLLLLLLLDc  ",
    "   MMMMMMMMMD   ",
    "   c        c   ",
    "   C        C   "]), {**pal(MLDsS="#9aa4b8"), "v": "#6a3aa0", "V": "#3e2266", "W": "#d8b8ff", "u": "#1e1038", "c": "#6a6e7c", "C": "#4a4e58", "M": "#8a90a4",
                          "D": "#5a6074", "L": "#d4dae8", "S": "#c4cad8", "s": "#8a90a4"})

# ------------------------------------------------------------------------------------------------------------------------------- zealots_seal
g = Grid()
disc(g, 7.5, 7.5, 5.8, "abcde", wob=lambda a: .55 * math.sin(a * 5) + .3 * math.sin(a * 3 + 1))
for y, x in ((5, 7), (5, 8), (6, 7), (6, 8), (7, 6), (7, 7), (7, 8), (7, 9), (8, 6), (8, 7), (8, 8), (8, 9), (9, 7), (9, 8)):
    g.px(x, y, "F")
g.px(7, 4, "f"); g.px(8, 3, "f")
for k in range(16):
    a = k * math.pi / 8
    x, y = int(7.5 + math.cos(a) * 4.6 + .5), int(7.5 + math.sin(a) * 4.6 + .5)
    if g.g[y][x] != "F":
        g.px(x, y, "b")
g.line((5, 12), (3, 15), "t"); g.line((6, 13), (5, 15), "t"); g.line((10, 12), (12, 15), "T"); g.line((9, 13), (10, 15), "T")
reg("zealots_seal", g, {**pal(abcde="#b82a22"), "F": "#ffc84a", "f": "#ff9a2a", "t": "#b8a47c", "T": "#d8c8a0"})

# ------------------------------------------------------------------------------------------------------------------------------- zealot_sigil
g = Grid()
for (x, y) in ((6, 2), (5, 1), (7, 0), (8, 0), (9, 1), (10, 2), (5, 3), (10, 3)):
    g.px(x, y, "k")
disc(g, 7.5, 9.5, 5.6, "abcde", hole=3.3)
for (x, y, c) in ((7, 7, "f"), (8, 7, "f"), (7, 8, "F"), (8, 8, "F"), (6, 9, "f"), (7, 9, "F"), (8, 9, "F"), (9, 9, "f"), (7, 10, "F"), (8, 10, "F"), (7, 11, "f"), (8, 11, "f")):
    g.px(x, y, c)
g.px(7, 6, "f"); g.px(6, 8, "f")
reg("zealot_sigil", g, {**pal(abcde="#d8a028"), "k": "#6a4a2c", "f": "#e8561c", "F": "#ffd24a"})

# ------------------------------------------------------------------------------------------------------------------------------- sigil_mist
g = Grid()
g.rect(7, 0, 8, 0, "h"); g.px(6, 1, "h"); g.px(9, 1, "h"); g.px(6, 2, "h"); g.px(9, 2, "h")
disc(g, 7.5, 9.0, 6.0, "abcde")
disc(g, 7.5, 9.0, 4.4, "fghij")
for (x, y) in ((5, 11), (6, 11), (7, 11), (8, 10), (9, 9), (8, 8), (7, 8), (6, 9), (6, 7), (7, 6), (8, 6), (9, 7)):
    g.px(x, y, "m")
g.px(10, 11, "m"); g.px(5, 9, "m")
reg("sigil_mist", g, {**pal(abcde="#8a98b8"), **pal(fghij="#3a4a6e"), "h": "#aab4cc", "m": "#e8f0ff"})

# ------------------------------------------------------------------------------------------------------------------------------- ashen_halo
g = Grid()
for y in range(16):
    for x in range(16):
        e = ((x + .5 - 8) / 6.7) ** 2 + ((y + .5 - 9) / 3.4) ** 2
        if .42 <= e <= 1.0:
            front = y + .5 >= 9
            g.px(x, y, ("c" if e > .8 else "b") if front else ("a" if e > .7 else "A"))
for (x, y) in ((4, 11), (7, 12), (11, 11), (13, 9), (3, 8)):
    g.px(x, y, "e")
for (x, y) in ((8, 12), (10, 12), (5, 11)):
    g.px(x, y, "E")
for (x, y) in ((4, 4), (8, 2), (11, 5), (6, 1), (12, 3)):
    g.px(x, y, "s")
reg("ashen_halo", g, {"A": "#4a4850", "a": "#625f68", "b": "#928e98", "c": "#bfbbc4", "e": "#e8641c", "E": "#ffc060", "s": "#ff9a38"})

# ------------------------------------------------------------------------------------------------------------------------------- nemesis_claws


def claw(g, p0, p1, p2, w0, keys="abcd"):
    n = 22
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        w = max(1, round(w0 * (1 - t) + .4))
        for k in range(w):
            g.px(int(round(x)) + k - (w - 1) // 2, int(round(y)), keys[min(3, k * 3 // max(w, 1) + (1 if t > .75 else 0))] if w > 1 else keys[1 if t < .8 else 3])


g = Grid()
claw(g, (4, 12), (1, 6), (3, 1), 3)
claw(g, (8, 12), (6, 6), (8, 0), 3)
claw(g, (11, 12), (13, 7), (13, 2), 3)
g.rect(3, 11, 12, 13, "r")
for x in range(3, 13, 2):
    g.px(x, 11, "R"); g.px(x + 1, 12, "R")
g.rect(3, 13, 12, 13, "q")
g.px(7, 14, "R"); g.px(8, 14, "R"); g.px(7, 15, "R")
reg("nemesis_claws", g, {"a": "#f0e8d0", "b": "#d4c8a8", "c": "#a89c7c", "d": "#4a3a2c", "r": "#6a4228", "q": "#3e2816", "R": "#c8283c"})

# ------------------------------------------------------------------------------------------------------------------------------- thorn_diadem
g = Grid()
for y in range(16):
    for x in range(16):
        r = math.hypot(x + .5 - 8, y + .5 - 11.5)
        if 4.6 <= r <= 6.4 and y + .5 < 12.3:
            g.px(x, y, "V" if (x + y) % 5 else "v")
for (x, y) in ((2, 8), (1, 10), (3, 5), (5, 4), (11, 4), (13, 5), (14, 8), (14, 11), (1, 12)):
    g.px(x, y, "T")
for (x, y) in ((2, 4), (13, 3), (6, 3), (10, 3)):
    g.px(x, y, "T")
g.put(6, 2, [" BBB", "BbBB", " BB"])
g.px(7, 3, "W")
g.px(4, 5, "L"); g.px(3, 6, "L"); g.px(12, 5, "L"); g.px(13, 6, "L")
reg("thorn_diadem", g, {"V": "#3e7a2e", "v": "#285a1e", "T": "#e0d4a8", "B": "#d82a3a", "b": "#8a1424", "W": "#ff8a96", "L": "#6ab040"})

# ------------------------------------------------------------------------------------------------------------------------------- fang_crown
g = Grid()
g.rect(1, 10, 14, 13, "M")
g.rect(1, 10, 14, 10, "L"); g.rect(1, 13, 14, 13, "D")
for cx, h in ((2, 4), (5, 6), (8, 9), (11, 6), (13, 4)):
    for r in range(h):
        wid = max(1, 3 - r * 3 // h)
        for k in range(wid):
            x = cx + k - wid // 2
            g.px(x, 10 - 1 - r, "B" if k == 0 else "b" if k == wid - 1 and wid > 1 else "B")
for x in (3, 8, 12):
    g.px(x, 11, "R"); g.px(x, 12, "r")
reg("fang_crown", g, {"M": "#4a4e5c", "L": "#8a90a4", "D": "#2a2c36", "B": "#f0e8d0", "b": "#b8ac8c", "R": "#ff4a5a", "r": "#a01828"})


def build(out):
    for n, (g, p) in ICONS.items():
        L.save_arr(n, L.outlined(g.rows(), p, .5, lit=1.5), out)
    return len(ICONS)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "charm icons ->", out)
