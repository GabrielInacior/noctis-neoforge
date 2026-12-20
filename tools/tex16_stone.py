"""Round sixteen stone (20/12/2026): brick motifs that are carved into the stone, the paw and gold of two court ashlars, marble without a long vein.

The round 12 bricks carried one bright decal per tile (a white cross, a gold sun, a teal Y, a green dot).  On a 3 x 3 wall that is a lattice of nine decals, and
beside vanilla's stone bricks (no decal at all, only a bevel and a grain) it reads as wallpaper.  Here each motif is cut INTO the stone with the kit's `carve`
(a groove two tones under the brick and a lit lip), the only colour left is one or two pixels, and the stone itself varies from brick to brick.

    moonhowl_bricks   a crescent cut into the long brick, five mica flecks (tones, not white) in different bricks
    arcanum_bricks    a cut rune on the slab with one teal pixel glowing at its foot
    dawn_bricks       bricks of two creams (a tone apart), three gilt flecks at different heights
    strigoi_bricks    a pair of fangs cut into the slab with a drop of blood at each tip
    thornhide_bricks  three moss tufts of different size lying on the tops of bricks, one dark bramble scratch
    sun_tiles         a sun rosette cut into one tile, a gold pixel at its heart
    dawn_court_ashlar marble tiles 8 x 8 with a kintsugi crack: one irregular gold thread crossing a joint (no lozenges)
    bjorn_court_ashlar river boulders with a bear paw (pad and five toes) cut into the big one, claw nicks under it, no blue
    decor_marble      cloud marble with three short veins that fork (no diagonal line that repeats every 16 px)

    python tools/tex16_stone.py [--out DIR] [name ...]

Run AFTER tex12_bricks.py, tex15_ashlar.py and tex15_stone.py (same names, this wins).  Deterministic.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_bricks as B
import tex12_kit as K
import tex15_ashlar as A
import tex15_stone as S15
import tex16_lib as L


def brick(name, **over):
    sp = dict(B.SPECS[name])
    for k in ("stamps", "carve", "px"):
        sp.pop(k, None)
    sp.update(over)
    old = B.SPECS[name]
    B.SPECS[name] = sp
    try:
        return B.build(name)
    finally:
        B.SPECS[name] = old


def rgba(img):
    return np.dstack([img, np.full((16, 16), 255, np.uint8)])


def moonhowl_bricks():
    d = "#c4d0f2"
    return rgba(brick("moonhowl_bricks", px=[(8, 3, d), (13, 5, d), (2, 11, d), (9, 13, d), (14, 10, d), (6, 5, d), (3, 2, d), (11, 12, d)]))


def arcanum_bricks():
    return rgba(brick("arcanum_bricks", carve=[(6, 1, ["#.#", "#.#", ".#.", ".#.", ".#."], {})], px=[(7, 6, "#3fc8a8")]))


def dawn_bricks():
    return rgba(brick("dawn_bricks", btone=[3, 4, 4, 3], px=[(4, 3, "#e6b84a"), (13, 12, "#e6b84a"), (8, 5, "#f0cf70")]))


def strigoi_bricks():
    # old blood in the mortar: a run of the joint of the first course turned dark red, a second shorter run in the lower course, and nothing in the stone
    img = brick("strigoi_bricks", btone=[2, 3, 3, 3])
    for (x, y) in ((1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (9, 15), (10, 15), (11, 15), (15, 3), (15, 4), (15, 5)):
        img[y, x] = (96, 30, 38)
    return rgba(img)


def thornhide_bricks():
    g1, g2, g3 = "#6f9a3a", "#8db84c", "#557a2c"
    px = [(3, 1, g1), (4, 1, g2), (5, 1, g1), (4, 2, g3), (3, 2, g3),
          (12, 9, g1), (13, 9, g2), (12, 10, g3), (13, 10, g1), (14, 9, g3),
          (7, 12, g2), (8, 12, g1), (8, 13, g3)]
    return rgba(brick("thornhide_bricks", px=px, carve=[(8, 3, ["#", ".#", "..#"], {})]))


def sun_tiles():
    return rgba(brick("sun_tiles", carve=[(1, 1, ["#.#.#", ".###.", "##.##", ".###.", "#.#.#"], {})], px=[(3, 3, "#e8a830")]))


# ---------------------------------------------------------------------------------------------------------------------------------- court ashlars
def dawn_court_ashlar():
    S = dict(A.SPEC["dawn_court_ashlar"])
    S["stamps"], S["px"] = [], []
    L8 = A.courses([(8, 0, [8, 8]), (8, 0, [8, 8])])
    # the kintsugi thread: one pixel of gold wandering from the upper left tile through the joint into the lower right one, with two spurs
    gold, gold2 = "#e0ae3c", "#f4d878"
    path = [(2, 4), (3, 5), (4, 5), (5, 6), (6, 7), (7, 7), (8, 8), (9, 9), (9, 10), (10, 11)]
    px = [(x, y, gold) for (x, y) in path]
    px += [(5, 7, gold), (9, 11, gold)]
    px += [(6, 7, gold2)]
    S["px"] = px
    img = A.render(L8, S)
    return rgba(img)


PAW = ("..x.x.x..",
       "x.x.x.x.x",
       "x.......x",
       ".........",
       "..xxxxx..",
       ".xxxxxxx.",
       ".xxxxxxx.",
       "..xxxxx..")


def bjorn_court_ashlar():
    S = dict(A.SPEC["bjorn_court_ashlar"])
    seeds = [(8, 7), (14, 1), (1, 1), (2, 14), (13, 15)]
    S["px"], S["stamps"] = [], []
    L16 = A.voronoi(seeds)
    img = A.render(L16, S)
    pal = K.ramp(S["base"], S["shade"], S["light"], S["k"] * K.KB)
    # the paw is worn smooth: the pad and toes are a tone lighter than the boulder with a dark pixel under and right of each, so it reads as a raised print
    x0, y0 = 4, 4
    cut = {}
    for j, row in enumerate(PAW):
        for i, ch in enumerate(row):
            if ch == "x":
                cut[((x0 + i) % 16, (y0 + j) % 16)] = 1
    for (x, y) in cut:
        for dx, dy in ((1, 0), (0, 1), (1, 1)):
            n = ((x + dx) % 16, (y + dy) % 16)
            if n not in cut and L16[n[1], n[0]] == L16[y, x]:
                img[n[1], n[0]] = np.clip(pal[1] * 1.15, 0, 255)
    for (x, y) in cut:
        img[y, x] = np.clip(pal[5], 0, 255)
    return rgba(np.clip(img, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------------------------------------------------------------------------- decor_marble
def decor_marble():
    pal = K.ramp("#ded6c2", "#8a7e66", "#fffaf0", 0.62 * K.KB)
    f = S15.noise(181, 2) * .7 + S15.noise(182, 4) * .3
    T = S15.quant(f, [.3, .75]) + 3
    img = S15.rgb(pal, T)
    vein, vein2 = K.h2c("#cdbf9c"), K.h2c("#b4aa98")
    # three short veins with forks, at different angles; none reaches the tile edge
    veins = [([(2, 3), (3, 4), (4, 4), (5, 5), (6, 6), (7, 6), (8, 7), (9, 8)], [(6, 6), (6, 7), (5, 8), (5, 9)]),
             ([(11, 1), (11, 2), (12, 3), (12, 4), (13, 5), (13, 6)], [(12, 3), (13, 3), (14, 2)]),
             ([(1, 11), (2, 11), (3, 12), (4, 12), (5, 13), (6, 14)], [(3, 12), (3, 13), (2, 14)])]
    for main, fork in veins:
        for i, (x, y) in enumerate(main):
            img[y, x] = vein
        for (x, y) in fork:
            img[y, x] = vein * .55 + pal[3] * .45
        x, y = main[0]
        img[y, x] = vein * .6 + pal[3] * .4
    img[8, 10] = vein2
    img[10, 4] = vein2
    return rgba(S15.finish(img))


BUILD = {"moonhowl_bricks": moonhowl_bricks, "arcanum_bricks": arcanum_bricks, "dawn_bricks": dawn_bricks, "strigoi_bricks": strigoi_bricks,
         "thornhide_bricks": thornhide_bricks, "sun_tiles": sun_tiles, "dawn_court_ashlar": dawn_court_ashlar, "bjorn_court_ashlar": bjorn_court_ashlar,
         "decor_marble": decor_marble}

if __name__ == "__main__":
    L.cli(BUILD)
