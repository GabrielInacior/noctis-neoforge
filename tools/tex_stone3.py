"""Four stones that round two skipped (texture round three, 19/12/2026): chiseled gloamstone (side and top), hemomancy stone, howl stone bottom.

    chiseled_gloamstone      a bevelled plate (lit top left, shaded bottom right, a one pixel recess) cut with a crescent drawn from two circles
    chiseled_gloamstone_top  two courses of large blocks (the brick sampler), the same stone
    hemomancy_stone          obsidian-like blotches in five violet tones with two dark crimson veins (was a speckle of 20 tones)
    howl_stone_bottom        the grey-blue stone of the side, a low-contrast sampled grain (was speckle)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

GLOAM = ("#3a4062", "#6a7190", "#a0a8c4")
hx = P.hexrgb


def chiseled_side(sd=7):
    pl = S.pal([100, 110, 119, 127, 137, 150], *GLOAM, sat=.9)
    tgt = np.full((16, 16), 3.0)
    fx = {}
    for y in range(16):
        for x in range(16):
            b = min(x, y, 15 - x, 15 - y)
            if b == 0:
                fx[(x, y)] = 4 if (x == 0 or y == 0) and not (x == 15 or y == 15) else 1
            elif b == 1:
                fx[(x, y)] = 2 if (x == 1 or y == 1) and x < 14 and y < 14 else 3
    k = P.paint_fast(6, 1.4, .8, sd, temp=1.3, bias=P.target_bias(tgt, 1.0, 6), fixed=fx)
    rgb = P.colour(k, pl)
    inA = lambda x, y: (x - 7.2) ** 2 + (y - 7.6) ** 2 <= 4.7 ** 2
    inB = lambda x, y: (x - 9.4) ** 2 + (y - 6.6) ** 2 <= 3.9 ** 2
    cres = {(x, y) for y in range(2, 14) for x in range(2, 14) if inA(x, y) and not inB(x, y)}
    for (x, y) in cres:
        if (x + 1, y + 1) not in cres:
            pass
    for (x, y) in sorted(cres):
        lit = (x - 1, y) not in cres or (x, y - 1) not in cres
        rgb[y, x] = pl[5] if lit else pl[4]
    for (x, y) in cres:
        for dx, dy in ((1, 1), (1, 0), (0, 1)):
            q = (x + dx, y + dy)
            if q not in cres and 2 <= q[0] <= 13 and 2 <= q[1] <= 13:
                rgb[q[1], q[0]] = pl[0]
    return rgb


def chiseled_top(sd=11):
    pl = S.pal([98, 110, 119, 127, 138, 150], *GLOAM, sat=.9)
    return P.colour(S.bricks(6, sd, [8, 8], [[10, 6], [6, 10]], base=3.3, lit=1.3, jitter=.7, temp=1.15, chips=1), pl)


def hemomancy(sd=5):
    pl = S.pal([24, 33, 43, 53, 66, 86], "#0a0612", "#2a1a44", "#6a4a9a", sat=.8)
    k = S.solid(6, sd, [.14, .24, .28, .2, .1, .04], .9, .9, 1.8)
    rgb = P.colour(k, pl)
    for (x, y) in S.trace(3, 2, "dldr") + S.trace(11, 9, "ddlr"):
        rgb[y, x] = hx("#6a1428")
    for (x, y) in [(4, 3), (12, 10)]:
        rgb[y, x] = hx("#a8243c")
    return rgb


def howl_bottom(sd=3):
    pl = S.pal([62, 72, 82, 92, 103, 116], "#1c242c", "#4a5864", "#8a9aa8", sat=.9)
    return P.colour(S.solid(6, sd, [.1, .2, .28, .24, .12, .06], 1.5, 1.1, 2.0), pl)


SPECS = {"chiseled_gloamstone": chiseled_side, "chiseled_gloamstone_top": chiseled_top, "hemomancy_stone": hemomancy, "howl_stone_bottom": howl_bottom}
