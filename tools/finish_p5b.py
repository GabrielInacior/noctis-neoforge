"""Block pass 5, part 2: fills, soils, metals, woods and cloth drawn by construction (see finish_p5.py for the method).

Every face here is a level map on a seven step ramp (3 is the base tone), built from a few large things instead of a noise layer:

  mottle   soft blotches (two sizes of smoothed noise cut into five tones), then a handful of bevelled *stones* (clods, pebbles) of 3 to
           6 pixels each, a lit pixel top left and a shadow bottom right, placed as far from each other as the tile allows so that no
           lattice of them can form; optional meandering cracks; optional ember seams (return the emission list)
  strata   rock in layers of unequal thickness (2 to 4 px), each layer of its own tone, cut where it ends at its own x, thin dark seams
  bands    polished stone, ice, glass: broad diagonal bands of unequal width with a sharp lit edge, two hairline cracks
  plates   metal: plates of unequal size with a bevel, a seam in two tones, rivets only on some plates, brushing as long lines
Light comes from the top left; shadows are cooler, lights warmer (`ramp` does it). Isolated pixels are removed (`tidy`).
"""
import numpy as np

import masonry
from finish_lib import S, despeckle, fnoise, hexrgb, levels, meander, mix, ramp, rng_for, to_u8
from finish_p5 import EMBER, REDV, R, bricks5, dark_cells, ember_px, ember_spots, farthest, tidy

SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


def lumof(c):
    c = np.asarray(c, float)
    return float(c[0] * 0.299 + c[1] * 0.587 + c[2] * 0.114)


def rstep(base, step, warm=0.0):
    """Ramp whose neighbouring steps differ by about `step` luminance units (dark faces need an additive step, a percentage vanishes)."""
    b = hexrgb(base) if isinstance(base, str) else np.asarray(base, float)
    return R(b, k=max(0.03, step / max(lumof(b), 14.0)), warm=warm)


def blob_cells(rng, n):
    """A connected cluster of n cells grown by a random walk from (0, 0) (clods and pebbles)."""
    cells = [(0, 0)]
    while len(cells) < n:
        y, x = cells[int(rng.integers(len(cells)))]
        dy, dx = ((0, 1), (1, 0), (0, -1), (-1, 0))[int(rng.integers(4))]
        c = (y + dy, x + dx)
        if c not in cells and c[0] >= -1 and c[1] >= -2:
            cells.append(c)
    my = min(c[0] for c in cells)
    mx = min(c[1] for c in cells)
    return [(y - my, x - mx) for y, x in cells]


def stones(L, rng, n, size=(3, 5), dark=-2, lit=1, shadow=-1, gap=5.0, mask=None):
    """n bevelled stones on the level map, spread far apart: body `dark` steps below the ground, a lit top-left cell, a shadow cell on the
    lower right. Returns the occupied cells."""
    pts = []
    spots = [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(160)]
    pick = farthest(rng, spots, n)
    occ = set()
    for j in pick:
        x0, y0 = spots[j]
        cells = blob_cells(rng, int(rng.integers(size[0], size[1] + 1)))
        pos = {((y0 + y) % S, (x0 + x) % S) for y, x in cells}
        if mask is not None and any(not mask[p] for p in pos):
            continue
        for (y, x) in pos:
            base = L[y, x]
            v = base + dark
            up = ((y - 1) % S, x) not in pos
            lf = (y, (x - 1) % S) not in pos
            dn = ((y + 1) % S, x) not in pos
            rt = (y, (x + 1) % S) not in pos
            if up and lf:
                v = base + dark + lit + 1
            elif up or lf:
                v = base + dark + lit
            elif dn and rt:
                v = base + dark + shadow
            elif dn or rt:
                v = base + dark + shadow + 1
            L[y, x] = int(np.clip(v, 0, 6))
        occ |= pos
    return occ


def mottle(name, base, step=7.0, props=(0.18, 0.22, 0.24, 0.22, 0.14), sizes=((0.65, 0.8, 0.8), (0.35, 1.6, 1.6)), n_stones=2, size=(3, 5), cracks=0, crack_len=8,
           embers=None, warm=0.0, lights=0, ember_n=0, tone_shift=0, stone_dark=-1):
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    u = mix(rng, list(sizes))
    L = levels(u, props) + 1 + tone_shift  # 1..5
    L = tidy(L, np.ones((S, S), bool))
    stones(L, rng, n_stones, size, dark=stone_dark)
    if lights:
        stones(L, rng, lights, (2, 4), dark=1, lit=1, shadow=0)
    for i in range(cracks):
        x, y = int(rng.integers(S)), int(rng.integers(S))
        for (px, py) in meander(rng, (x, y), crack_len, (1, 0) if i % 2 == 0 else (0, 1), 0.3):
            L[py, px] = max(0, L[py, px] - 2)
    L = np.clip(L, 0, 6)
    img = pal[L]
    emit = []
    if embers:
        img = to_u8(img).astype(float)
        emit = ember_px(img, ember_spots(rng, dark_cells(img), min(ember_n, 2) or 1), embers)
    return (to_u8(img), emit) if embers else to_u8(img)


def strata(name, base, step=7.0, layers=(3, 4, 2, 4, 3), tones=None, seams=2, ends=True, warm=0.0, embers=None, vertical=False):
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    assert sum(layers) == S, layers
    L = np.zeros((S, S), int)
    y = 0
    prev = 3
    for ti, h in enumerate(layers):
        t = int(rng.choice([1, 2, 3, 3, 4, 5]))
        while abs(t - prev) < 1:
            t = int(rng.choice([1, 2, 3, 4, 5]))
        prev = t
        cut = int(rng.integers(0, S))
        for j in range(h):
            for x in range(S):
                v = t
                if j == 0:
                    v += 1
                if j == h - 1 and h > 2:
                    v -= 1
                if ends and ((x - cut) % S) < int(rng.integers(0, 3)) + 3 and j >= 1:
                    v = t + (1 if ti % 2 else -1)
                L[(y + j) % S, x] = v
        y += h
    L = tidy(np.clip(L, 0, 6), np.ones((S, S), bool))
    for i in range(seams):
        x, y = int(rng.integers(S)), int(rng.integers(S))
        for k in range(int(rng.integers(4, 8))):
            L[y, (x + k) % S] = max(0, L[y, (x + k) % S] - 2)
        L[(y + 1) % S, (x + 3) % S] = max(0, L[(y + 1) % S, (x + 3) % S] - 1)
    if vertical:
        L = L.T.copy()
    img = pal[np.clip(L, 0, 6)]
    emit = []
    if embers:
        img = np.array(img, float)
        emit = ember_px(img, ember_spots(rng, dark_cells(img), 2), embers)
    return (to_u8(img), emit) if embers else to_u8(img)


def cobbles(name, base, step=7.0, n=9, gap=2.9, sy=1.0, warm=0.0, mortar=2, spread=(1, 2, 3, 4)):
    """Rounded stones: a tone per stone (neighbours differ), lit upper left, shaded lower right, a dark joint where two stones meet."""
    from finish_lib import voronoi
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    cid, d1, d2, pts = voronoi(rng, n, gap, 1.0, sy)
    t = [int(rng.choice(spread)) + 0 for _ in pts]
    for i in range(len(t)):
        for j in range(i):
            pass
    L = np.zeros((S, S), int)
    ys, xs = np.mgrid[0:S, 0:S]
    for i, (px, py) in enumerate(pts):
        m = cid == i
        dx = (xs - px + 8) % S - 8
        dy = (ys - py + 8) % S - 8
        L[m] = t[i]
        L[m & (dx + dy < -1)] = t[i] + 1
        L[m & (dx + dy > 2)] = t[i] - 1
    L[(d2 - d1) < 0.8] = mortar - 1
    L = tidy(np.clip(L, 0, 6), np.ones((S, S), bool))
    return to_u8(pal[np.clip(L, 0, 6)])


# ------------------------------------------------------------------------------------------------------------------ stone, ice, crystal fills
def _vein(name, img, cols, n=1, length=6):
    """Draw n dim glowing veins (one hot pixel) over a built face; returns (img, emit)."""
    rng = rng_for(name, "vein")
    c = [hexrgb(h) for h in cols]
    img = np.array(img, float)
    emit = ember_px(img, ember_spots(rng, dark_cells(img), min(2, max(n, 1))), cols)
    return to_u8(img), emit


def glints(name, img, n=3, step=1.0):
    """A few short bright diagonal strokes (polished surfaces): 3 px, far apart."""
    rng = rng_for(name, "gl")
    img = np.array(img, float)
    for j in farthest(rng, [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(60)], n):
        pass
    pts = [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(80)]
    for j in farthest(rng, pts, n):
        x, y = pts[j]
        for i in range(3):
            c = img[(y + i) % S, (x - i) % S]
            img[(y + i) % S, (x - i) % S] = np.clip(c + (255 - c) * 0.35 * step, 0, 255)
    return to_u8(img)


# ------------------------------------------------------------------------------------------------------------------ stone, ice, crystal fills
BL = ((0.45, 1.0, 1.0), (0.55, 2.2, 0.9))  # blotches stretched along x: faint strata, no stripes
reg("cinderslate", lambda: mottle("cinderslate", "#34303a", 10.0, sizes=BL, n_stones=2, embers=EMBER, ember_n=1))
reg("veinrock", lambda: mottle("veinrock", "#521c24", 7.0, n_stones=2, embers=REDV, ember_n=1))
reg("profane_obsidian", lambda: _vein("profane_obsidian", mottle("profane_obsidian", "#2c1c3a", 8.0, n_stones=2), REDV, 2))
reg("rosestone", lambda: mottle("rosestone", "#94626d", 5.5, n_stones=3, warm=0.5))
reg("ivorite", lambda: mottle("ivorite", "#c9c2a7", 5.0, n_stones=2, stone_dark=-1, warm=0.6))
reg("mirrorstone", lambda: glints("mirrorstone", mottle("mirrorstone", "#b8c2d4", 6.0, n_stones=2, stone_dark=-1), 3))
reg("polished_nightstone", lambda: bricks5("polished_nightstone", "#2b2b3e", "#1b1b2a", [(8, [0, 9]), (8, [4, 12])], dark=1, chips=1, k=0.16, mortar_gap=18.0))
reg("smooth_ashen_basalt", lambda: mottle("smooth_ashen_basalt", "#4e4a46", 6.0, sizes=((0.4, 1.0, 1.0), (0.6, 0.9, 2.6)), n_stones=2, stone_dark=-1))
reg("polished_ashen_basalt", lambda: bricks5("polished_ashen_basalt", "#4e4a46", "#34312e", [(8, [0, 7]), (8, [5, 13])], dark=1, chips=1, k=0.1, mortar_gap=18.0))
reg("bloodcoral_rock", lambda: mottle("bloodcoral_rock", "#8e222c", 6.0, n_stones=4, size=(4, 7), cracks=2, warm=0.4, tone_shift=0))
reg("gravemire", lambda: mottle("gravemire", "#3c4a3e", 7.0, n_stones=3))
reg("bone_mass_top", lambda: cobbles("bone_mass_top", "#a39678", 8.0, n=6, gap=3.4, warm=0.5, spread=(2, 3, 3, 4)))
reg("frost_tiles", lambda: bricks5("frost_tiles", "#6a86a2", "#4a647e", [(8, [0, 9]), (8, [5, 12])], dark=1, chips=1, k=0.09, mortar_gap=26.0))
reg("sun_tiles", lambda: bricks5("sun_tiles", "#c9b089", "#8f7a55", [(5, [0, 9]), (6, [4, 13]), (5, [2, 10])], dark=1, chips=1, k=0.08, mortar_gap=26.0, warm=0.6))
