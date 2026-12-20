"""Round seventeen metals (20/12/2026): pressed and cast metal on the fine level engine (`tex17_lib`), one surface that runs on instead of plates in frames.

Vanilla gold_block, iron_block and copper_block are one bevelled plate (a lit upper left, a one pixel shaded edge at the right and the bottom) over a smooth
diagonal sheen of three to five soft steps.  Round 16 kept that edge but built each metal from a coarse seven tone ramp; the metals here use the fine ramp and a
character of their own:

    decor_gold      aged gilt: sheen bands, rubbed-through patches that show the dull bronze under the leaf, a hairline scratch and two star glints
    crypt_gold      gold bricks: running bond of cast gold bars with a lit lip and a dark seam (the brick engine on a gold ramp)
    decor_brass     brushed brass: long horizontal grain, a row of domed rivets (lit pixel over a shaded one) every 8 px, no plate seam
    decor_bronze    cast bronze with verdigris: drips of green patina hanging from the top of the tile over a darker casting grain
    decor_iron      wrought iron: vertical hammered staves with a lit left edge and rust freckles
    vermilion_block cinnabar lacquer: a deep glossy red with one broad lit sweep and a dark lower right, no creases

    python tools/tex17_metal.py [--out DIR] [name ...]

Run AFTER tex16_metal.py, tex13_metal.py, decor.py and everything else that writes the same names.  Deterministic.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex17_lib as T


def diag_sheen(phi=0.0, amp=2.4, period=16, slope=1):
    y, x = np.mgrid[0:16, 0:16]
    return np.round(amp * np.sin(2 * np.pi * ((x + slope * y) % period) / period + phi)).astype(int)


def edge(L, k=1):
    """Vanilla's only edge: the right column and the bottom row `k` levels under the body."""
    L[:, 15] -= k
    L[15, :] -= k
    return L


def speckle(rng, L, p=.22, lens=(1, 3)):
    n = T.runs_noise(rng, 16, 16, spread=(p / 2, 1 - p, p / 2), lens=lens)
    return L + n


def glint(L, over, x, y, color="#fff8d8"):
    """A four point star: the heart and the four neighbours one to two levels up."""
    L[y % 16, x % 16] += 4
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        L[(y + dy) % 16, (x + dx) % 16] += 2
    over[(x % 16, y % 16)] = (color, .55)


def decor_gold():
    r = T.rng_of("decor_gold")
    L = diag_sheen(0.6, 2.1)
    L = speckle(r, L, .1, (2, 4))
    over = {}
    for (x, y, n) in ((3, 11, 4), (11, 4, 3), (8, 13, 3)):                    # rubbed through: a short patch of dull bronze
        for i in range(n):
            xx, yy = x + i, y + (1 if i == 2 else 0)
            over[(xx % 16, yy % 16)] = ("#8c6a2c", .75)
            L[yy % 16, xx % 16] -= 1
    for i in range(6):                                                         # a hairline scratch that crosses the sheen
        L[(2 + i) % 16, (9 - i) % 16] += 2
    glint(L, over, 4, 4)
    edge(L)
    return T.render(L, T.Ramp("#d9a93c", 12, hi=.09), over)


def crypt_gold():
    r = T.rng_of("crypt_gold")
    L, kind, bid = T.bricks(r, [(4, 0, [16]), (4, 8, [16]), (4, 0, [9, 7]), (4, 4, [8, 8])], lit=3, litl=2, shade=-1, mortar=-3, joint=-4, grain=.35, lens=(2, 5), grad=1)
    over = {}
    for (x, y) in ((5, 1), (13, 6), (2, 10)):
        glint(L, over, x, y)
    return T.render(L, T.Ramp("#cf9f3a", 11, hi=.1), over)


def decor_brass():
    r = T.rng_of("decor_brass")
    L = np.zeros((16, 16), int)
    g = T.runs_noise(r, 16, 16, spread=(.3, .4, .3), lens=(3, 7), carry=.5, shift=0)          # long horizontal grain, brushed
    L += g
    L += diag_sheen(1.5, 1.2)
    for y in (3, 11):                                                          # a row of domed rivets, no seam
        for x in (2, 6, 10, 14):
            L[y, x] += 4
            L[y + 1, x] -= 3
            L[y, x + 1 if x < 15 else 0] -= 1
    edge(L)
    return T.render(L, T.Ramp("#c0963e", 11, hi=.1))


def decor_bronze():
    r = T.rng_of("decor_bronze")
    L = speckle(r, diag_sheen(2.2, 1.6), .3, (1, 3))
    over = {}
    for (x, n) in ((2, 4), (5, 2), (9, 5), (13, 3)):                           # verdigris drips from the top of the tile
        for i in range(n):
            over[(x, i)] = ("#4a8a72" if i < n - 1 else "#3a6e5c", 1)
            if i < n - 1 and r.random() < .5:
                over[(x + 1, i)] = ("#5a9c82", 1)
    for (x, y) in ((7, 9), (8, 9), (7, 10), (12, 12), (3, 13)):                # patina freckles
        over[(x, y)] = ("#4a8a72", 1)
    edge(L)
    return T.render(L, T.Ramp("#8a5a2c", 10, hi=.1), over)


def decor_iron():
    r = T.rng_of("decor_iron")
    L = np.zeros((16, 16), int)
    g = T.runs_noise(r, 16, 16, spread=(.3, .4, .3), lens=(3, 6), carry=.5, shift=0)
    g = g.T.copy()                                                              # vertical hammered grain
    L += g
    for x0 in (0, 4, 8, 12):                                                    # staves 4 px wide: a lit left edge, a dark right edge
        L[:, x0] += 2
        L[:, x0 + 3] -= 2
    over = {}
    for (x, y) in ((2, 3), (9, 12), (14, 7), (5, 14)):                          # rust freckles
        over[(x, y)] = ("#7a4a2a", 1)
    return T.render(L, T.Ramp("#585c64", 9), over)


def vermilion_block():
    r = T.rng_of("vermilion_block")
    y, x = np.mgrid[0:16, 0:16]
    d = (x + y) % 16
    sweep = np.round(3.2 * np.exp(-((d - 4.5) ** 2) / 8.0) + 3.2 * np.exp(-((d - 20.5) ** 2) / 8.0))   # one broad lit sweep (wraps)
    shade = -np.round(2.0 * np.exp(-((d - 12.0) ** 2) / 10.0))
    L = (sweep + shade).astype(int)
    L = speckle(r, L, .12, (1, 2))
    over = {}
    for (px, py) in ((11, 3), (2, 12)):
        over[(px, py)] = ("#ff9a6a", .6)
    edge(L)
    return T.render(L, T.Ramp("#b8301a", 11, cool=.5, warm=1.4, hi=.1), over)


BUILDERS = {n: globals()[n] for n in ("decor_gold", "crypt_gold", "decor_brass", "decor_bronze", "decor_iron", "vermilion_block")}

if __name__ == "__main__":
    T.cli(BUILDERS)
