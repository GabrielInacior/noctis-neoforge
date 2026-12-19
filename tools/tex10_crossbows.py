"""Crossbows, round ten (19/12/2026): drawn as crossbows, not as bows glued to a stick.

Owner, 19/12/2026: "crossbows with an ugly handle".  Round seven's thin prod on a diagonal bar had no stock to hold, no trigger, no foot stirrup, no
bolt seat.  Here every piece is a body of its own on vanilla's layout (a prod across the upper left, an L of two bars whose tips carry the string, a
chunky stock running to the lower right, a stirrup at the lower left):

    hunters_crossbow  wood prod with steel caps, a stock with a wrist and a flared butt, steel butt plate, trigger and guard, steel stirrup, a bolt groove
    gehenite_arbalest a thick violet gehenite prod with a gem and bands, a heavy dark stock, a winch drum near the butt, a big stirrup, a wide latch
    repeating_crossbow a short brass prod, a slim stock, a magazine box on top with a feed slot, a cocking lever hanging behind the grip

Frames: standby (string straight tip to tip), pulling_0..2 (the string drawn to the nock on the stock; a bolt seated from pulling_1), arrow and firework
(string drawn, the bolt or rocket laid along the stock).  Every frame is the same body, only the string and the bolt change.

    python tools/tex10_crossbows.py [--out DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"


def ramp(base, dark=.42, light=1.45):
    r = D.ramp(base, 5, dark, light)
    return r


def pal_of(**sets):
    p = {}
    for letters, rr in sets.items():
        for ch, c in zip(letters, rr):
            p[ch] = c
    return p


STEEL = ramp("#8d9bb0", .4, 1.3)
WOOD = ramp("#8a5a2c", .4, 1.45)
BRASS = ramp("#c89a3c", .4, 1.35)
GEH = ramp("#6a4a9c", .36, 1.6)
EBONY = ramp("#5a3c34", .42, 1.5)

G = lambda: [["."] * 16 for _ in range(16)]


def put(g, x, y, ch):
    if 0 <= x < 16 and 0 <= y < 16:
        g[y][x] = ch


def hbar(g, x0, x1, y0, y1, ch3):
    """Horizontal bar of 2 or 3 rows: the top row lit, the bottom row shaded."""
    rows = y1 - y0 + 1
    for y in range(y0, y1 + 1):
        k = 0 if y == y0 else 2 if y == y1 else 1
        for x in range(x0, x1 + 1):
            put(g, x, y, ch3[k if rows > 2 else (0 if y == y0 else 2)])


def vbar(g, x0, x1, y0, y1, ch3):
    cols = x1 - x0 + 1
    for x in range(x0, x1 + 1):
        k = 0 if x == x0 else 2 if x == x1 else 1
        for y in range(y0, y1 + 1):
            put(g, x, y, ch3[k if cols > 2 else (0 if x == x0 else 2)])


def band(g, y0, widths, x_of, ch):
    """A stock running down to the right: row y0+i spans x_of(y) - hl .. x_of(y) + hr; the upper right face is lit, the lower left shaded.
    ch = (shade, mid, lit)."""
    for i, (hl, hr) in enumerate(widths):
        y = y0 + i
        xc = x_of(y)
        for x in range(xc - hl, xc + hr + 1):
            k = 2 if x >= xc + hr - 0 else 0 if x <= xc - hl + 0 else 1
            if hr >= 2 and x == xc + hr - 1:
                k = 2
            put(g, x, y, ch[k])


def finish(g, pal, extra):
    rows = ["".join(r) for r in g]
    return rows, {**pal, **extra}


# ------------------------------------------------------------------------------------------------------------------------------------ the bodies
def hunter():
    g = G()
    hbar(g, 4, 13, 2, 3, "lmd")                       # prod: a wooden L, two thick, steel caps on both tips
    vbar(g, 2, 3, 4, 12, "lmd")
    for p in ((3, 3), (2, 4), (3, 4), (2, 3)):
        put(g, *p, "l")
    for p in ((13, 2), (14, 2), (13, 3), (14, 3)):
        put(g, *p, "S" if p[1] == 2 else "s")
    for p in ((2, 12), (3, 12), (2, 13), (3, 13)):
        put(g, *p, "S" if p[0] == 2 else "s")
    # the stock runs from the apex of the prod: a tiller, a wrist, a flared butt
    w = [(0, 1), (1, 1), (1, 1), (1, 2), (1, 2), (1, 2), (1, 1), (1, 1), (1, 2), (2, 2), (2, 2), (1, 1)]
    band(g, 4, w, lambda y: y - 1, "dml")
    for i in range(3, 9):                              # the bolt groove
        put(g, 3 + i, 4 + i, "d")
    put(g, 10, 11, "T")
    put(g, 11, 12, "S")                                # the latch nut
    for p in ((8, 12), (8, 13), (9, 13)):                  # trigger guard under the wrist
        put(g, *p, "s")
    put(g, 9, 12, "T")
    for p in ((13, 14), (14, 14), (14, 15), (13, 15), (15, 15)):           # butt plate
        put(g, *p, "S" if p[1] == 14 else "s")
    for p in ((0, 12), (0, 13), (0, 14), (1, 14)):                         # foot stirrup
        put(g, *p, "s")
    put(g, 0, 12, "S")
    return g


def arbalest():
    g = G()
    hbar(g, 4, 13, 1, 3, "lmd")                        # a thick violet prod
    vbar(g, 1, 3, 4, 12, "lmd")
    for p in ((3, 3), (2, 3), (3, 2), (2, 2), (1, 3), (3, 1)):
        put(g, *p, "l")
    put(g, 2, 2, "G")
    put(g, 3, 3, "g")
    for x in (8, 9):                                   # gilded bands across the prod
        put(g, x, 1, "S"); put(g, x, 2, "s"); put(g, x, 3, "T")
    for y in (8, 9):
        put(g, 1, y, "S"); put(g, 2, y, "s"); put(g, 3, y, "T")
    for p in ((13, 1), (14, 1), (14, 2), (13, 2), (14, 3), (13, 3)):
        put(g, *p, "s")
    for p in ((1, 12), (2, 12), (3, 12), (1, 13), (2, 13)):
        put(g, *p, "s")
    w = [(0, 1), (1, 1), (1, 2), (1, 2), (2, 2), (2, 2), (2, 2), (2, 3), (2, 3), (2, 2), (1, 2)]
    band(g, 4, w, lambda y: y - 2, "EMV")
    for i in range(2, 7):                              # the latch rail
        put(g, 4 + i, 4 + i, "T")
    put(g, 9, 11, "g")
    for p in ((6, 11), (7, 11), (6, 12), (8, 12), (6, 13), (7, 13), (8, 13)):    # winch drum with a violet hub
        put(g, *p, "T")
    put(g, 7, 12, "G")
    for p in ((5, 13), (4, 13), (4, 12)):              # the crank
        put(g, *p, "s")
    for p in ((0, 13), (0, 14), (0, 15), (1, 15), (2, 15), (2, 14)):    # the stirrup
        put(g, *p, "s")
    for p in ((13, 14), (14, 14), (14, 15), (13, 15)):
        put(g, *p, "T")
    return g


def repeater():
    g = G()
    hbar(g, 4, 13, 2, 3, "SsT")                        # an iron prod bound in brass
    vbar(g, 2, 3, 4, 12, "SsT")
    for p in ((3, 3), (2, 4), (3, 4), (2, 3)):
        put(g, *p, "S")
    for x in (7, 8):
        put(g, x, 2, "B"); put(g, x, 3, "D")
    for y in (7, 8):
        put(g, 2, y, "B"); put(g, 3, y, "D")
    for p in ((13, 2), (14, 2), (14, 3)):
        put(g, *p, "b")
    for p in ((2, 12), (3, 12), (2, 13)):
        put(g, *p, "b")
    w = [(0, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 2), (1, 2), (1, 2), (1, 2), (1, 2), (1, 1)]
    band(g, 4, w, lambda y: y - 1, "dml")
    for y in range(6, 10):                             # the magazine: a wooden box standing on the stock, brass straps, a dark feed slot
        for x in range(10, 14):
            put(g, x, y, "m" if x in (11, 12) else "l" if x == 10 else "d")
    for x in range(10, 14):
        put(g, x, 6, "b" if x < 13 else "D")
        put(g, x, 9, "b" if x < 13 else "D")
    for x in (11, 12):
        put(g, x, 7, "T"); put(g, x, 8, "T")
    for p in ((8, 11), (7, 12), (6, 13)):              # the cocking lever hanging behind the grip, a ring at its end
        put(g, *p, "s")
    for p in ((5, 14), (6, 14), (5, 15), (6, 15)):
        put(g, *p, "B" if p[0] == 5 else "D")
    for p in ((14, 14), (14, 15), (13, 15), (13, 14)):
        put(g, *p, "B")
    return g


STYLES = {
    "hunter": dict(body=hunter, ta=(14, 3), tb=(3, 13), nocks=((7, 7), (9, 9), (11, 11)), col=(214, 206, 190),
                   pal=dict(l=WOOD[4], m=WOOD[3], d=WOOD[2], S=STEEL[4], s=STEEL[2], T=STEEL[0]),
                   bolt=((140, 96, 56), (190, 196, 206), (226, 222, 204))),
    "arbalest": dict(body=arbalest, ta=(14, 2), tb=(2, 13), nocks=((7, 7), (9, 9), (11, 11)), col=(190, 150, 240),
                     pal=dict(E=EBONY[1], M=EBONY[2], V=EBONY[3], l=GEH[4], m=GEH[3], d=GEH[1], G=(236, 150, 255), g=(160, 70, 220), S=STEEL[4], s=STEEL[2], T=STEEL[0]),
                     bolt=((112, 84, 140), (200, 160, 255), (236, 220, 255))),
    "repeater": dict(body=repeater, ta=(14, 3), tb=(3, 13), nocks=((7, 7), (9, 9), (11, 11)), col=(224, 208, 160),
                     pal=dict(l=WOOD[4], m=WOOD[3], d=WOOD[2], B=BRASS[3], b=BRASS[2], D=BRASS[1], S=STEEL[4], s=STEEL[2], T=STEEL[0]),
                     bolt=((140, 100, 60), (210, 190, 130), (230, 214, 170))),
}


def frame(style, state, bolt=None):
    st = STYLES[style]
    rows = ["".join(r) for r in st["body"]()]
    a = L.outlined(rows, st["pal"], .45, lit=1.5)
    c = {}
    free = a[..., 3] == 0
    def draw(pts, col):
        for p in pts:
            if 0 <= p[0] < 16 and 0 <= p[1] < 16 and free[p[1], p[0]]:
                c[p] = col
    ta, tb = st["ta"], st["tb"]
    if state == "standby":
        draw(D.line(ta, tb), st["col"])
    else:
        n = st["nocks"][state]
        draw(D.line(ta, n) + D.line(n, tb), st["col"])
    out = a.copy()
    for (x, y), col in c.items():
        out[y, x] = (*col, 255)
    if bolt and state != "standby":
        sh, hd, fe = st["bolt"]
        n = st["nocks"][state]
        front = (4, 4) if state == 2 or bolt else (5, 5)
        pts = D.line((n[0] - 1, n[1] - 1), (5, 5))
        for p in pts:
            out[p[1], p[0]] = (*(sh if bolt == "arrow" else (190, 190, 200)), 255)
        if bolt == "arrow":
            for p in ((5, 5), (4, 4), (5, 4), (4, 5)):
                out[p[1], p[0]] = (*hd, 255)
            for p in (pts[0], (pts[0][0] + 1, pts[0][1] + 1)):
                out[p[1], p[0]] = (*fe, 255)
        else:                                          # a firework rocket: a red tube with a gold band and a spark
            for k, p in enumerate(pts):
                out[p[1], p[0]] = (*((200, 52, 48) if k % 3 else (240, 200, 90)), 255)
            out[4, 4] = (255, 236, 150, 255); out[3, 3] = (255, 255, 255, 255)
    return out


def images():
    out = {}
    for n, style in (("hunters_crossbow", "hunter"), ("gehenite_arbalest", "arbalest")):
        out[n + "_standby"] = frame(style, "standby")
        for i in range(3):
            out[f"{n}_pulling_{i}"] = frame(style, i, bolt="arrow" if i else None)
        out[n + "_arrow"] = frame(style, 2, bolt="arrow")
        out[n + "_firework"] = frame(style, 2, bolt="firework")
    out["repeating_crossbow"] = frame("repeater", "standby")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    imgs = images()
    for n, arr in imgs.items():
        Image.fromarray(arr, "RGBA").save(Path(out) / f"{n}.png")
    print(len(imgs), "crossbow icons ->", out)
