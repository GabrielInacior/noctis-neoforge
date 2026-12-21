"""Round seventeen metals (20/12/2026): pressed and cast metal on the fine level engine (`tex17_lib`), one surface that runs on instead of plates in frames.

Vanilla gold_block, iron_block and copper_block are one bevelled plate (a lit upper left, a one pixel shaded edge at the right and the bottom) over a smooth
diagonal sheen of three to five soft steps.  Round 16 kept that edge but built each metal from a coarse seven tone ramp; the metals here use the fine ramp and a
character of their own:

    decor_gold      aged gilt: a wide highlight ramp (deep gold to pale leaf), bevel like gold_block, two rubbed-through patches, a hairline scratch and a star glint
    crypt_gold      gold bricks: running bond of cast gold bars with a lit lip and a dark seam (the brick engine on a gold ramp)
    decor_brass     brushed brass: long horizontal grain under a broad lit sweep, one plate seam, bevel, no rivets
    decor_bronze    cast bronze with raised chevrons (V ridges every eight rows, lit above and shaded below) and three flecks of verdigris in the grooves
    decor_iron      bright plated iron beside iron_block: three bolted plates (lit top row, dark seam), rivets near the ends, brushed grain, bevelled edge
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


def inset(L, lit=2, dark=-2):
    """A bevel one pixel inside the tile (lit row and column at 1, shaded row and column at 14) so the outermost ring stays body toned and tiles still join without a frame."""
    L[1, 1:15] += lit
    L[1:15, 1] += lit
    L[14, 2:15] += dark
    L[2:15, 14] += dark
    return L


def bevel(L, lit=3, dark=-4, lip=1):
    """Vanilla gold_block edge: the top row and left column catch the light (`lit` levels up, the corner a bit more), the bottom row and right column fall away (`dark` levels)."""
    L[0, :] += lit
    L[:, 0] += lit - 1
    L[0, 0] += 1
    L[15, :] += dark
    L[:, 15] += dark
    L[15, 15] -= 1
    L[1, 1:15] += lip if lip else 0
    return L


def decor_gold():
    r = T.rng_of("decor_gold")
    L = diag_sheen(0.6, 2.3)                                                    # a wide highlight ramp: five levels from deep gold to pale leaf
    L = speckle(r, L, .08, (2, 4))
    over = {}
    for (x, y, n) in ((3, 11, 3), (11, 5, 2)):                                 # rubbed through: a short patch where the leaf is worn to bronze
        for i in range(n):
            xx, yy = x + i, y + (1 if i == 2 else 0)
            over[(xx % 16, yy % 16)] = ("#a07430", .7)
            L[yy % 16, xx % 16] -= 1
    for i in range(6):                                                         # a hairline scratch that crosses the sheen
        L[(2 + i) % 16, (9 - i) % 16] += 2
    glint(L, over, 5, 5)
    inset(L, 2, -2)
    return T.render(L, T.Ramp("#dcae36", 14, hi=.1), over)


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
    L += diag_sheen(1.5, 2.0)                                                  # a broad lit sweep over the brushing
    for x in range(1, 15):                                                      # one plate seam at mid height: lit lip over a dark line
        L[7, x] -= 4
        L[8, x] += 2
    over = {}
    glint(L, over, 11, 3, "#fff2c0")
    inset(L, 2, -2)
    return T.render(L, T.Ramp("#c4a050", 12, hi=.1), over)


def decor_bronze():
    r = T.rng_of("decor_bronze")
    n = T.runs_noise(r, 16, 16, spread=(.18, .64, .18), lens=(1, 3))
    L = n.copy()
    groove = []
    for y in range(16):                                                         # raised chevrons: a V ridge every eight rows, lit on the upper edge and shaded below
        for x in range(16):
            k = (y + abs(2 * x - 15) // 2) % 8
            if k == 0:
                L[y, x] = 3
            elif k == 1:
                L[y, x] = 2 if n[y, x] > 0 else 1
            elif k == 2:
                L[y, x] = -3
                groove.append((x, y))
            elif k == 3:
                L[y, x] = -1
    over = {}
    for i in r.choice(len(groove), 5, replace=False):                           # verdigris settles in the groove under a ridge: a pixel here and there, never a drip
        over[groove[int(i)]] = ("#4c8c74", .85)
    return T.render(L, T.Ramp("#946432", 10, hi=.1), over)


def decor_iron():
    r = T.rng_of("decor_iron")
    g = T.runs_noise(r, 16, 16, spread=(.26, .48, .26), lens=(3, 7), carry=.5, shift=0)       # brushed, long horizontal grain
    L = np.zeros((16, 16), int)
    over = {}
    y0 = 0
    for h in (5, 5, 6):                                                         # three bolted plates: lit top row, a soft body, a dark seam
        for ly in range(h):
            y = y0 + ly
            for x in range(16):
                if ly == 0:
                    L[y, x] = 3
                elif ly == h - 1:
                    L[y, x] = -3
                elif ly == h - 2:
                    L[y, x] = -1 + (g[y, x] > 0)
                else:
                    L[y, x] = g[y, x] + (1 if ly == 1 else 0)
        for x in (2, 13):                                                       # a rivet near each end of the plate: a lit dome over a short shade
            L[y0 + 2, x] = 3
            L[y0 + 3, x] = -2
            L[y0 + 2, x + 1] = 0
        y0 += h
    return T.render(L, T.Ramp("#b6bcc6", 9, cool=1.3, hi=.1), over)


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
