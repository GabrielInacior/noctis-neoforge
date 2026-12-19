"""Scythes, sickles, axes and cleavers, round eight (19/12/2026).

The round seven comparison put the scythes at 72 to 100 px with a near-black outline against vanilla's hoe at 51 and axe at 60, and skullsplitter (123 px,
the worst icon in the set) and ripper_cleaver (101 px) at twice an iron axe.  Each is redrawn on vanilla's tool construction: a one pixel handle on the
anti-diagonal whose outline gives the three pixel stripe of vanilla's stick (lit left, dark right), and a head of its own whose body is two to three pixels
thick with a lit outer edge, a mid and a shaded inner edge, the outline added outside the body in the dark step of the material.  A scythe is a crescent cut
from two circles; every blade differs in curvature, thickness and detail (teeth, drips, a moon bite, a hook).

    python tools/tex8_polearms.py [--out DIR] [names ...]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L


def pal(**r):
    p = {}
    for letters, (base, dark, light) in r.items():
        for ch, c in zip(letters, D.ramp(base, 5, dark, light)):
            p[ch] = c
    return p


class G:
    """A 16 by 16 character grid."""

    def __init__(self):
        self.g = [["."] * 16 for _ in range(16)]

    def put(self, x, y, ch):
        if 0 <= x < 16 and 0 <= y < 16:
            self.g[y][x] = ch

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < 16 and 0 <= y < 16 else "."

    def handle(self, p0, p1, light="h", dark="g", cap="j"):
        """One pixel on the diagonal from p0 (butt) to p1; the cells alternate between two tones like a grain."""
        n = max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))
        for i in range(n + 1):
            x = round(p0[0] + (p1[0] - p0[0]) * i / n)
            y = round(p0[1] + (p1[1] - p0[1]) * i / n)
            self.put(x, y, light if i % 2 else dark)
        self.put(*p0, cap)

    def crescent(self, c1, R, c2, r, letters, clip=None, notch=None):
        """Cells inside disc(c1, R) and outside disc(c2, r).  letters = (outer lit, mid, inner shade, edge light): outer band lit on the upper left."""
        cells = []
        for y in range(16):
            for x in range(16):
                px, py = x + .5, y + .5
                d1 = math.hypot(px - c1[0], py - c1[1])
                d2 = math.hypot(px - c2[0], py - c2[1])
                if d1 <= R and d2 > r and (not clip or clip(x, y)):
                    cells.append((x, y, R - d1, d2 - r))
        for (x, y, o, i) in cells:
            ang = math.atan2(c1[1] - (y + .5), c1[0] - (x + .5))  # unused: tone by depth only
            if o < 1.0:
                ch = letters[3] if (x + y) < c1[0] + c1[1] - R * .6 else letters[0]
            elif i < 1.0:
                ch = letters[2]
            else:
                ch = letters[1]
            self.put(x, y, ch)
        return cells

    def rows(self):
        return ["".join(r) for r in self.g]


def lit_corner(g):
    """A last pass: the top-left pixel of every head cell run keeps its lit letter (already set); nothing to do, kept for symmetry."""
    return g


WOOD = dict(fghij=("#7a4c26", .42, 1.45))
BONE = dict(klmno=("#d8d0b4", .45, 1.15))
CRIM = dict(pqrst=("#c43a4a", .4, 1.45))
PINK = dict(uvwxy=("#e08088", .45, 1.3))
PURP = dict(ABCDE=("#6a4a92", .4, 1.5))
NAVY = dict(FGHIJ=("#34426e", .4, 1.6))
GREY = dict(abcde=("#8a93a6", .4, 1.35))
GRN = dict(KLMNO=("#8a9a78", .4, 1.3))
EXTRA = {"W": (255, 255, 255), "R": (170, 24, 40), "S": (240, 240, 250), "Z": (40, 30, 50)}
HANDLE = ((3, 13), (11, 5))


def arc(g, centre, rx, ry, n, a0, a1, half, taper, letters, flick=0.0):
    """A curved blade: the centre line is a superellipse arc (angles in degrees, 90 up, 180 left), the body `half` pixels either side, thinning towards both
    tips by `taper`; letters = (rim, lit, mid, shade) for the layers o, l, m, d of tex7_draw.limb."""
    pts = D.curve_points(centre[0], centre[1], rx, ry, n, a0, a1, flick)
    cells = D.limb(pts, half, taper, (0, 15))
    for (x, y), (ly, t) in cells.items():
        g.put(x, y, letters["olmd".index(ly)])
    return cells


def crimson():
    g = G()
    g.handle(*HANDLE)
    arc(g, (8.6, 9.6), 6.2, 6.2, 2.3, 28, 178, 1.25, .8, "rtsq")
    for (x, y) in ((3, 10), (4, 11)):  # two teeth on the inner edge
        g.put(x, y, "q")
    return g.rows()


def sanguine():
    g = G()
    g.handle(*HANDLE)
    arc(g, (8.4, 9.6), 6.4, 6.0, 2.1, 24, 176, 1.45, .85, "yywv")
    for (x, y) in ((2, 11), (2, 12), (4, 12)):  # blood hanging from the edge
        g.put(x, y, "R")
    return g.rows()


def reaper():
    g = G()
    g.handle(*HANDLE, light="m", dark="l", cap="k")
    arc(g, (9.0, 9.2), 6.4, 6.6, 2.6, 30, 182, 1.15, .9, "oonl")
    for (x, y) in ((6, 12), (8, 10)):  # a bone ring: ribs on the handle
        g.put(x, y, "n")
    return g.rows()


def gehenite():
    g = G()
    g.handle(*HANDLE, light="B", dark="A", cap="A")
    # an angular blade: a bar leaving the handle to the left, a hook turning down at its end
    for x in range(4, 14):
        g.put(x, 3, "E" if x < 7 else "D")
        g.put(x, 4, "D" if x < 8 else "C")
    for (x, y, ch) in ((3, 4, "C"), (3, 5, "C"), (3, 6, "B"), (2, 5, "D"), (2, 6, "C"), (2, 7, "B"), (3, 7, "B")):
        g.put(x, y, ch)
    for x in range(9, 13):
        g.put(x, 5, "B")
    g.put(14, 2, "W")
    return g.rows()


def last_night():
    g = G()
    g.handle(*HANDLE, light="G", dark="F", cap="F")
    arc(g, (8.8, 9.8), 6.0, 7.0, 2.0, 44, 190, 1.15, .9, "JJIH")
    g.put(13, 3, "S")
    g.put(12, 2, "S")
    return g.rows()


def carrion():
    g = G()
    g.handle((3, 13), (9, 7), light="h", dark="g", cap="j")
    arc(g, (11.0, 9.0), 4.4, 4.6, 2.2, 100, 320, 1.0, .8, "NNML")
    return g.rows()


def skullsplitter():
    """A bearded battle axe: a crescent edge swept to the left, a squared poll behind it, a spike at the back."""
    g = G()
    g.handle((3, 13), (10, 6), light="h", dark="g", cap="j")
    arc(g, (8.6, 5.6), 4.6, 4.8, 2.2, 100, 236, 1.45, .55, "edcb")
    for (x, y, ch) in ((8, 3, "c"), (9, 3, "b"), (8, 4, "c"), (9, 4, "b"), (10, 4, "b"), (8, 5, "c"), (9, 5, "b"), (8, 6, "b"), (9, 7, "b"), (11, 3, "c"), (12, 2, "b")):
        g.put(x, y, ch)
    g.put(4, 4, "W")
    return g.rows()


def cleaver():
    g = G()
    g.handle((3, 13), (8, 8), light="h", dark="g", cap="j")
    rows = [
        "......ee",
        ".....eddc",
        "....eddcb",
        "...eddcbb",
        "..eddc.bb",
        "..edcbbb",
        "...ccbb",
    ]
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != ".":
                g.put(i + 4, 1 + j, ch)
    g.put(8, 5, "Z")   # the cleaver's hanging hole
    return g.rows()


ART = {
    "crimson_scythe": (crimson, {**WOOD, **CRIM}),
    "sanguine_scythe": (sanguine, {**WOOD, **PINK}),
    "reaper_scythe": (reaper, BONE),
    "gehenite_reaper": (gehenite, PURP),
    "last_night": (last_night, NAVY),
    "carrion_sickle": (carrion, {**WOOD, **GRN}),
    "skullsplitter": (skullsplitter, {**WOOD, **GREY}),
    "ripper_cleaver": (cleaver, {**WOOD, **GREY}),
}


def build():
    out = {}
    for n, (fn, ramps) in ART.items():
        p = {**pal(**ramps), **EXTRA}
        out[n] = L.outlined(fn(), p, .5, lit=1.55)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    imgs = build()
    for n, arr in imgs.items():
        if not names or n in names:
            L.save_arr(n, arr, out)
    import weapons
    for n, arr in imgs.items():
        if not names or n in names:
            weapons.write_sockets(n, [Image.fromarray(arr, "RGBA")], out)
