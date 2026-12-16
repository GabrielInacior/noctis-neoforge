"""Block pass 6, part 2: lantern panes, stained-glass pane edges and the coffin boards (see finish_p6.py).

Lantern panes: pass 5 drew one flame on flat glass, so every tile was one loud window (repeat peak 2.1 to 3.1). Now the glass carries a
soft light that spreads from the flame to the frame in four steps, so the contrast is shared by the whole pane, and a bevelled frame.
The emission map is unchanged in meaning: exactly the halo, light and core pixels of the flame shape.

Pane edges: the thirteen stained-glass panes shared one flat dark strip. The strip is the lead came seen from the side and only columns 7
and 8 show in game (uv 7..9), so each faction gets its own came there (twisted, studded, beaded, rimed, knotted) and a quiet gradient elsewhere.
"""
import numpy as np

from finish_lib import S, hexrgb, rng_for, to_u8
from finish_glass import SHAPES, PAL
from finish_p5b import rstep

SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


BJORN = [  # an Othala rune cut in the horn glass: a diamond over two legs
    "....hh....", "...h##h...", "..h#oo#h..", ".h#o##o#h.", "..h#oo#h..", ".h#o##o#h.", "h#o#hh#o#h", ".h#h..h#h.", "..hh..hh..", ".........."]
SHAPES = dict(SHAPES, bjorn=BJORN)
PAL = dict(PAL, bjorn=("#7a5a2a", "#c8863a", "#ffc468", "#fff2d0"))


def lantern6(f):
    shape = SHAPES[f]
    glass, halo, light, core = (hexrgb(c) for c in PAL[f])
    flame = np.zeros((S, S), bool)
    for ry, row in enumerate(shape):
        for rx, ch in enumerate(row):
            if ch != ".":
                flame[ry + 3, rx + 3] = True
    ys, xs = np.mgrid[0:S, 0:S]
    fy, fx = np.nonzero(flame)
    d = np.min(np.hypot(ys[..., None] - fy, xs[..., None] - fx), axis=2)
    glow = np.clip(1.0 - d / 5.5, 0, 1) ** 1.2  # 1 at the flame, 0 five pixels away
    glow = np.round(glow * 4) / 4  # four steps: bands, not a gradient of 16 colours
    img = np.zeros((S, S, 3))
    from finish_lib import mix, levels
    u = mix(rng_for(f + "_lantern_glass", "m"), [(0.4, 1.8, 1.8), (0.6, 0.7, 0.7)])
    g = levels(u, (0.3, 0.4, 0.3)) - 1  # -1, 0, +1: the glass is not a flat tint (hand-blown glass, as vanilla's panes are mottled)
    for y in range(S):
        for x in range(S):
            img[y, x] = (glass * (1 - 0.55 * glow[y, x]) + halo * (0.55 * glow[y, x]) * 0.85) * (1 + 0.09 * g[y, x])
    fr = rstep(glass * 0.8, 7.0)
    for i in range(S):  # a bevelled frame: lit top and left, shaded bottom and right
        img[0, i] = fr[4]
        img[i, 0] = fr[4]
        img[S - 1, i] = fr[1]
        img[i, S - 1] = fr[1]
    img[0, S - 1] = img[S - 1, 0] = fr[2]
    emit = []
    for ry, row in enumerate(shape):
        for rx, ch in enumerate(row):
            y, x = ry + 3, rx + 3
            if ch == "h":
                img[y, x] = halo
                emit.append((x, y, halo, 150))
            elif ch == "#":
                img[y, x] = light
                emit.append((x, y, light, 210))
            elif ch == "o":
                img[y, x] = core
                emit.append((x, y, core, 254))
    return to_u8(img), emit


for _f in SHAPES:
    reg(f"{_f}_lantern_glass", (lambda f=_f: lantern6(f)))


# ------------------------------------------------------------------------------------------------------------------ pane edges
CAME = {
    "vesper": ("#3a1c28", "twist"), "strigoi": ("#2c3a22", "stud"), "lilin": ("#34244c", "bead"), "draugr": ("#4a463c", "knot"),
    "frost": ("#34445a", "rime"), "moonhowl": ("#464a66", "twist"), "bloodmaw": ("#4a2a1e", "stud"), "thornhide": ("#3c4220", "knot"),
    "dawn": ("#5a4018", "bead"), "gunwarden": ("#34363c", "stud"), "arcanum": ("#1e3c40", "bead"), "nightblade": ("#1e2034", "twist"),
    "bjorn": ("#3a2a1e", "knot"), "grave": ("#2a2a34", "rime"),
}


def came(f):
    base, kind = CAME[f]
    rng = rng_for(f + "_pane_top")
    pal = rstep(base, 8.0)
    img = np.zeros((S, S, 3))
    # the same came four times across the strip (pitch 4: a lit column then a shaded one, columns 7 and 8 are the visible pair), so the
    # tile has no single loud stripe; the design marks go on every pair, shifted per pair
    prof = {3: pal[4], 0: pal[3], 1: pal[1], 2: pal[2]}
    for y in range(S):
        for x in range(S):
            img[y, x] = prof[x % 4]
    if kind == "twist":  # a twisted wire: light and dark pairs on a diagonal, pitch 3
        for y in range(S):
            if (y % 3) == 0:
                img[y, 7], img[y, 8] = pal[5], pal[4]
            elif (y % 3) == 1:
                img[y, 7], img[y, 8] = pal[3], pal[2]
    elif kind == "stud":  # rivet heads at uneven rows
        for y in (1, 6, 8, 13):
            img[y, 7], img[y, 8] = pal[5], pal[3]
            img[(y + 1) % S, 8] = pal[1]
    elif kind == "bead":  # beaded wire: a pair of bright rows every fourth row, with a dark between
        for y in range(S):
            if y % 4 in (0, 1):
                img[y, 7], img[y, 8] = pal[5], pal[3]
            else:
                img[y, 7], img[y, 8] = pal[2], pal[1]
    elif kind == "knot":  # a soldered node (3 rows) at three uneven heights
        for y0 in (1, 6, 12):
            for j in range(3):
                img[(y0 + j) % S, 7], img[(y0 + j) % S, 8] = (pal[5], pal[4]) if j == 1 else (pal[4], pal[3])
    elif kind == "rime":  # frost caught on the lead: short pale runs at uneven rows, on every pair of columns at a different height
        for k, (cx, shift) in enumerate(((3, 6), (7, 0), (11, 11), (15, 3))):
            for y0, ln in ((0, 3), (5, 2), (9, 4), (14, 2)):
                for j in range(ln):
                    yy = (y0 + j + shift) % S
                    img[yy, cx % S] = pal[4]
                    img[yy, (cx + 1) % S] = pal[3]
    return to_u8(img)


for _f in CAME:
    reg(f"{_f}_stained_glass_pane_top", (lambda f=_f: came(f)))
