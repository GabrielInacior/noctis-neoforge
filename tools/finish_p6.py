"""Block pass 6 (epic 2, 17/12/2026), part 1: natural ground, stone and ore faces that were smoother than vanilla or had a loud lone spot.

The pass-5 faces of the sods, turfs and peat were cell-like (iso 0.02, coherence 0.98 against vanilla grass 0.47 / 0.30, mycelium 0.19 / 0.75)
and carried single white flecks that made one loud window per tile (repeat peak 2.2 to 2.8). Here a ground face is a level map made from
three scales of noise (fine 0.5 px, blade 1 px, drift 2.4 px), tones one small luminance step apart so the fine scale reads as grain and not
as speckle, lone pixels removed, and no accent brighter than the top tone of the ramp. Deterministic (CRC32 of the name), tiles.
"""
import numpy as np

import masonry
from finish_lib import S, despeckle, hexrgb, levels, mix, rng_for, to_u8, colour, meander, fnoise
from finish_p5 import R, bark5, bricks5, planks5, tidy, farthest, ember_spots, ember_px, dark_cells
from finish_p5b import rstep, cobbles, mottle, glints, stones
from finish_terrain import P

SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


def grain6(name, base, step=7.0, props=(0.12, 0.22, 0.26, 0.22, 0.12, 0.06), mixes=((0.12, 0, 0), (0.30, 1.8, 1.8), (0.34, 0.9, 0.9), (0.24, 0.5, 0.5)),
           lo=1, despeck=1, warm=0.0, tidy_=True, clumps=0, clump_gap=5.5, dirx=None):
    """Ground by three noise scales. `props` are the shares of the 6 tones (index 0 darkest). `clumps` adds that many bevelled clods
    (3 to 5 px, a lit upper left, a shadow lower right) far apart; `dirx` = (sx, sy) overrides the finest noise (blades)."""
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    m = list(mixes)
    if dirx:
        m[2] = (m[2][0], dirx[0], dirx[1])
    u = mix(rng, m)
    L = levels(u, props)
    L = np.clip(L + lo, 0, 6)
    body = np.ones((S, S), bool)
    if tidy_:
        L = tidy(L, body)
    if despeck:
        L = despeckle(L, despeck, 1.0, seed=3)
    if clumps:
        stones(L, rng, clumps, (3, 5), dark=-1, lit=1, shadow=-1, gap=clump_gap)
    return to_u8(pal[np.clip(L, 0, 6)])



def clusters(img, rng, n, base, step=8.0, size=(2, 4), gap=5.0, tones=(2, 3, 4), soft=0.55):
    """n small clusters (2 to 4 px) of another material in a ramp of its own (lit toward the upper left), far apart. Never a lone pixel."""
    from finish_p5b import blob_cells
    img = np.array(img, float)
    # the accent keeps only part of its own colour: tiled, a bright mark per tile reads as a pattern
    mid = img.reshape(-1, 3).mean(0)
    pal = rstep(hexrgb(base) * soft + mid * (1 - soft), step)
    spots = [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(140)]
    for j in farthest(rng, spots, n):
        x0, y0 = spots[j]
        cells = blob_cells(rng, int(rng.integers(size[0], size[1] + 1)))
        for (dy, dx) in cells:
            y, x = (y0 + dy) % S, (x0 + dx) % S
            t = tones[0] if (dy + dx) >= 2 else (tones[2] if (dy + dx) == 0 else tones[1])
            img[y, x] = pal[t]
    return img


# ------------------------------------------------------------------------------------------------------------------ Limiar and Gehena ground
MIX = ((0.1, 0, 0), (0.2, 1.8, 1.8), (0.35, 0.9, 0.9), (0.35, 0.5, 0.5))


def _top(name, base, step, accent=None, n=3, astep=8.0, size=(2, 3), tones=(2, 3, 4), dirx=(0.5, 1.2), props=(0.12, 0.22, 0.26, 0.22, 0.12, 0.06), lo=1):
    img = grain6(name, base, step, props=props, mixes=MIX, dirx=dirx, tidy_=False, despeck=0, lo=lo)
    if accent:
        img = to_u8(clusters(img, rng_for(name, "acc"), n, accent, astep, size, 5.0, tones))
    return img


reg("twilight_sod_top", lambda: _top("twilight_sod", "#47806f", 6.5, "#8fc0b4", 3, 7.0))
reg("silver_turf_top", lambda: _top("silver_turf", "#8fa59f", 5.5, "#d0dedb", 3, 6.0, props=(0.1, 0.2, 0.28, 0.24, 0.12, 0.06)))
reg("heather_turf_top", lambda: _top("heather_turf", "#7a68a0", 6.5, "#b878cc", 4, 9.0, (2, 3), (2, 3, 4)))
reg("silverwood_duff_top", lambda: _top("silverwood_duff", "#2f5a62", 6.0, "#6a9c9a", 4, 8.0, (2, 3), (2, 3, 4), dirx=(0.7, 0.7)))
reg("gloam_peat_top", lambda: _top("gloam_peat", "#2a2d41", 5.0, "#3d6a5c", 3, 6.0, (3, 5), (2, 3, 4), dirx=(0.8, 0.8), props=(0.2, 0.28, 0.26, 0.16, 0.07, 0.03)))


def _glimmer():
    img = _top("glimmer_sod", "#58709a", 7.5, None, dirx=(0.7, 1.1))
    img = np.array(img, float)
    rng = rng_for("glimmer_sod", "emit")
    emit = ember_px(img, ember_spots(rng, [(x, y) for y in range(S) for x in range(S) if img[y, x].sum() > np.median(img.sum(2))], 2), ["#2a3c5e", "#6f8fc0", "#b8d4f4", "#e0eeff"])
    return to_u8(img), emit


reg("glimmer_sod", _glimmer)
reg("pale_gravel", lambda: grain6("pale_gravel", "#858ca2", 8.5, props=(0.14, 0.22, 0.26, 0.22, 0.1, 0.06),
                                  mixes=((0.08, 0, 0), (0.2, 1.6, 1.6), (0.32, 0.8, 0.8), (0.4, 0.45, 0.45)), tidy_=False, despeck=0, clumps=12, clump_gap=3.2))


def side6(name, top_fn, soil, depths):
    """Turf side: the cap is the top face's own grain (so the two match), ragged to an unequal depth with a dark lower rim, over grainy soil."""
    top = np.array(top_fn(), float)
    soil_img = np.array(grain6(name + "_soil", soil, 6.0, mixes=MIX, tidy_=False, despeck=0, clumps=2, dirx=(0.7, 0.7)), float)
    depth = np.array(depths)
    img = soil_img.copy()
    for x in range(S):
        for y in range(depth[x]):
            img[y, x] = top[(y + 3) % S, x]
        yb = depth[x]
        img[yb % S, x] = img[yb % S, x] * 0.9 + top[(depth[x] + 3) % S, x] * 0.1
        img[(depth[x] - 1) % S, x] = img[(depth[x] - 1) % S, x] * 0.82
    return to_u8(img)


for _n, _top_fn, _soil, _d in (
        ("twilight_sod_side", SPECS["twilight_sod_top"], "#5a4c5e", (3, 5, 2, 4, 1, 5, 3, 2, 5, 4, 2, 4, 5, 1, 3, 4)),
        ("silver_turf_side", SPECS["silver_turf_top"], "#5a4c5e", (4, 2, 5, 3, 1, 4, 5, 2, 3, 5, 2, 4, 1, 3, 5, 3)),
        ("heather_turf_side", SPECS["heather_turf_top"], "#5a4c5e", (5, 3, 6, 2, 4, 5, 2, 4, 6, 3, 2, 5, 4, 1, 4, 5)),
        ("silverwood_duff_side", SPECS["silverwood_duff_top"], "#4a4256", (6, 3, 5, 2, 6, 4, 3, 5, 2, 6, 4, 3, 6, 5, 2, 4)),
        ("gloam_peat_side", SPECS["gloam_peat_top"], "#3a3446", (6, 3, 5, 7, 4, 6, 3, 5, 6, 2, 5, 7, 4, 6, 3, 5))):
    reg(_n, (lambda t=_top_fn, s=_soil, d=_d, n=_n: side6(n, t, s, d)))


# ------------------------------------------------------------------------------------------------------------------ ice
def ice6(name, base, step, glow=None, streaks=3, cracks=2):
    """Packed ice like vanilla's: broad diagonal bands of unequal width (a 1D level along x + y, so it tiles), fine grain across them, a few
    long pale fractures. `glow` = colour of the ghost wisps: three short diagonal strokes far apart (the emission)."""
    rng = rng_for(name)
    pal = rstep(base, step)
    from finish_lib import fnoise
    t = fnoise(rng, 1.8, 0.01)[0]  # 1D smooth profile along the diagonal coordinate
    band = levels(t, (0.16, 0.26, 0.28, 0.2, 0.1))
    ys, xs = np.mgrid[0:S, 0:S]
    d = (xs + ys) % S
    L = band[d] + 1
    u = mix(rng_for(name, "g"), [(0.5, 0.5, 0.5), (0.5, 1.0, 1.0)])
    L = np.clip(L + (u > 0.82).astype(int) - (u < 0.16).astype(int), 0, 6)
    L = tidy(L, np.ones((S, S), bool))
    img = pal[L]
    for i in range(cracks):
        x0, y0 = int(rng.integers(S)), int(rng.integers(S))
        for (px, py) in meander(rng, (x0, y0), 7, (1, 1) if False else ((1, 0) if i % 2 == 0 else (0, 1)), 0.4):
            img[py, px] = pal[0] * 0.9 + pal[1] * 0.1
    emit = []
    if glow:
        gc = hexrgb(glow)
        pts = [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(120)]
        for j in farthest(rng, pts, streaks):
            x, y = pts[j]
            for i, (k, e) in enumerate(((0.5, 90), (0.8, 170), (1.0, 230), (0.75, 150), (0.45, 80))):  # a ghost wisp: a soft ramp up and down
                c = img[(y + i) % S, (x + i) % S] * (1 - k * 0.8) + gc * k * 0.8
                img[(y + i) % S, (x + i) % S] = c
                emit.append(((x + i) % S, (y + i) % S, c, e))
    return (to_u8(img), emit) if glow else to_u8(img)


reg("wailing_ice", lambda: ice6("wailing_ice", "#40329e", 9.0, "#b8f4ff", 2, 1))

# ------------------------------------------------------------------------------------------------------------------ ores
def ore6(name, host, hi, mid, dk, want=5, step=6.0, strata_=True):
    """ore2's chunky bevelled clusters, on a host drawn additively (rstep) so a near black host still shows its strata."""
    rng = rng_for(name)
    pal = rstep(host, step)
    u = mix(rng, [(0.3, 0, 0), (0.4, 2.2, 0.8), (0.3, 0.7, 0.7)])
    L = despeckle(levels(u, (0.2, 0.3, 0.3, 0.2)), 1, 0.5) + 1
    img = pal[L].astype(float)
    occupied = np.zeros((S, S), bool)
    placed = 0
    H, M, D = hexrgb(hi), hexrgb(mid), hexrgb(dk)
    for _ in range(9000):
        if placed >= want + 1:
            break
        big = placed < want
        shapes = masonry.BLOBS if big else masonry.SATELLITES
        shape = shapes[int(rng.integers(len(shapes)))]
        if rng.random() < 0.5:
            shape = [r[::-1] for r in shape]
        if rng.random() < 0.4:
            shape = shape[::-1]
        cells = [(y, x) for y, r in enumerate(shape) for x, c in enumerate(r) if c == "#"]
        if big:
            sh2 = masonry.BLOBS[int(rng.integers(len(masonry.BLOBS)))]
            oy, ox = ((0, 2), (1, 2), (2, 1), (2, 0))[int(rng.integers(4))]
            cells = sorted(set(cells) | {(y + oy, x + ox) for y, r in enumerate(sh2) for x, c in enumerate(r) if c == "#"})
        y0, x0 = int(rng.integers(S)), int(rng.integers(S))
        pos = [((y0 + y) % S, (x0 + x) % S) for y, x in cells]
        margin = {((py + dy) % S, (px + dx) % S) for py, px in pos for dy in (-1, 0, 1) for dx in (-1, 0, 1)}
        if any(occupied[m] for m in margin):
            continue
        for m in margin:
            occupied[m] = True
        cs = set(pos)
        ys_ = [(py - y0) % S for py, _ in pos]
        xs_ = [(px - x0) % S for _, px in pos]
        dmax = max(a + b for a, b in zip(ys_, xs_)) or 1
        for (py, px), a, b in zip(pos, ys_, xs_):
            t = (a + b) / dmax
            dn, rt = ((py + 1) % S, px) in cs, (py, (px + 1) % S) in cs
            img[py, px] = H if t < 0.28 else (D if (t > 0.8 or (not dn and not rt)) else M)
        for (py, px) in pos:
            if (((py + 1) % S), px) not in cs:
                img[(py + 1) % S, px] = pal[0] * 0.8
        placed += 1
    return to_u8(img)


reg("abyssal_gold_ore", lambda: ore6("abyssal_gold_ore", "#27242f", "#fff2a0", "#f4cc34", "#8a5a10", 5, 6.5))
reg("deepslate_sunstone_ore", lambda: ore6("deepslate_sunstone_ore", "#3d3d43", "#ffe890", "#f0a020", "#8a4410", 6, 5.0))


# ------------------------------------------------------------------------------------------------------------------ wood
def planks6(name, base, boards, joints, step=7.0, warm=0.0, knots=0, nails=True, gap_k=0.55):
    """Planks the way vanilla's are: every board is its own piece of wood. Per board a tone shift, grain as long streaks drawn from noise
    stretched along x (different lengths and phases per board), a lit top row, a shaded row above the gap, a butt joint at its own x
    with a nail pair, and (rarely) a knot ring. Rows of `boards` sum to 16; the last row of each board is the gap."""
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    L = np.zeros((S, S), int)
    gaprow = []
    y = 0
    prev = 0
    for bi, h in enumerate(boards):
        shift = int(rng.choice([-1, 0, 0, 1, 1]))
        if shift == prev and shift != 0:
            shift = 0
        prev = shift
        u = mix(rng_for(name, f"b{bi}"), [(0.6, 3.5, 0.35), (0.4, 1.4, 0.4)])
        lv = levels(u, (0.2, 0.34, 0.3, 0.16))  # 0..3
        for j in range(h - 1):
            for x in range(S):
                v = 2 + shift + lv[(y + j) % S, x] - 1
                if j == 0:
                    v += 1
                if j == h - 2 and h >= 4:
                    v -= 1
                L[(y + j) % S, x] = int(np.clip(v, 0, 6))
        gaprow.append(y + h - 1)
        y += h
    L = tidy(L, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)].astype(float)
    gapc = pal[0] * gap_k + pal[1] * (1 - gap_k)
    for g in gaprow:
        img[g % S, :] = gapc
    y = 0
    for bi, h in enumerate(boards):
        jx = joints[bi % len(joints)]
        if jx is not None:
            for j in range(h - 1):
                img[(y + j) % S, jx % S] = pal[0] * 0.85 + pal[1] * 0.15
            if nails and h >= 4:
                for dx in (-2, 2):
                    img[(y + 1) % S, (jx + dx) % S] = pal[1]
        y += h
    for kn in range(knots):
        bi = int(rng.integers(len(boards)))
        if boards[bi] >= 4:
            by = sum(boards[:bi])
            x = int(rng.integers(3, S - 3))
            for (dx, dy, v) in ((0, 1, 1), (1, 1, 0), (0, 2, 1), (-1, 1, 2), (2, 1, 2), (1, 2, 2)):
                img[(by + dy) % S, (x + dx) % S] = pal[v]
    return to_u8(img)


reg("dunecypress_planks", lambda: planks6("dunecypress_planks", "#b28a46", (5, 3, 4, 4), (9, 2, 12, 5), 7.0, 0.6, knots=1))
reg("log_bench_top", lambda: planks6("log_bench_top", "#7e8995", (4, 4, 4, 4), (3, 11, 6, 13), 6.0))


def bark6(name, base, step=7.0, ridges=(3, 2, 4, 2, 3, 2), sy=3.5, emit_cols=None, emit_n=2, warm=0.0):
    """Bark: vertical streaks of noise (long in y) in six tones, split into ridges of unequal width whose tone is offset, a lit left pixel on
    each ridge, a dark furrow between ridges, breaks where a ridge changes tone. Optional embers in furrows (returns the emission)."""
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    u = mix(rng, [(0.55, 0.5, sy), (0.45, 1.0, 1.4)])
    lv = levels(u, (0.14, 0.24, 0.28, 0.22, 0.12))
    x = int(rng.integers(S))
    L = np.zeros((S, S), int)
    prev = 0
    for w in ridges:
        sh = int(rng.choice([-1, 0, 1]))
        if sh == prev:
            sh = (sh + 2) % 3 - 1
        prev = sh
        for i in range(w):
            xx = (x + i) % S
            for y in range(S):
                v = 1 + lv[y, xx] + sh
                if i == 0 and w >= 3:
                    v += 1
                if i == w - 1 and w >= 2:
                    v -= 1
                L[y, xx] = int(np.clip(v, 0, 6))
        x += w
    L = tidy(L, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)].astype(float)
    if emit_cols:
        furrow = [(xx, yy) for yy in range(S) for xx in range(S) if L[yy, xx] <= 1]
        return to_u8(img), ember_px(img, ember_spots(rng_for(name, "e"), furrow or dark_cells(img), emit_n), emit_cols)
    return to_u8(img)


def _cw():
    img = np.array(bark6("cinderwood_log", "#3a3036", 6.5, (3, 2, 4, 2, 3, 2), 2.0, ["#4a1808", "#7a2a0c", "#b8501a", "#f08a30"], 2), dtype=object)
    return img


def _cinderwood():
    rgb, emit = bark6("cinderwood_log", "#3a3036", 6.5, (3, 2, 4, 2, 3, 2), 2.0, ["#4a1808", "#7a2a0c", "#b8501a", "#f08a30"], 2)
    return to_u8(rgb), emit


reg("cinderwood_log", _cinderwood)


# ------------------------------------------------------------------------------------------------------------------ brick and plate faces
def _soften_emit(fn, k=0.8, halo=0.28):
    """Run a pass-5 brick builder and tone its embers down: the ember colour times k, and its left and right neighbours take a share of it
    (an ember warms the mortar around it), so the one bright pixel does not make a loud window."""
    def run():
        rgb, emit = fn()
        rgb = np.array(rgb, float)
        out = []
        for (x, y, col, e) in emit:
            col = np.asarray(col, float) * k
            for dx in (-1, 1):
                rgb[y, (x + dx) % S] = rgb[y, (x + dx) % S] * (1 - halo) + col * halo
            rgb[y, x] = col
            out.append((x, y, col, e))
        return to_u8(rgb), out
    return run


import finish_p5 as _p5
reg("cinderslate_bricks", _soften_emit(_p5.SPECS["cinderslate_bricks"]))
reg("veinrock_bricks", _soften_emit(_p5.SPECS["veinrock_bricks"]))
reg("night_road", lambda: bricks5("night_road", "#4a3a48", "#2a1e2c", [(5, [0, 6, 11]), (6, [3, 9, 14]), (5, [1, 8])], dark=2, chips=2, k=0.11, mortar_gap=28.0, warm=0.3))
reg("draugr_shingle_butt", lambda: bricks5("draugr_shingle_butt", "#5c564c", "#2c2924", [(4, [0, 8]), (6, [3, 11]), (6, [6])], dark=1, chips=1, k=0.10, mortar_gap=24.0))


from finish_lib import voronoi, poisson
from finish_p5c import metal, hammered, scales


def _plate_violet():
    return to_u8(metal("decor_violet", "#5e2f8c", [(7, [4]), (9, [11])], 7.0, rivets=[], brush=0, dark=1, k=0.07))


reg("decor_violet", _plate_violet)


def _rimed():
    """Frost court metal: two steel plates, each with a crust of rime along its top edge: the crust is two tones of the plate lightened (a
    pale steel, not white), unequal in depth, so it is a fringe and not a bright band."""
    img = np.array(metal("frost_court_metal", "#9fb0c0", [(8, [0]), (8, [6])], 6.0, rivets=[(3, 3), (10, 11)], brush=2), float)
    plate = rstep("#9fb0c0", 6.0)
    rime = plate[5] * 0.6 + hexrgb("#e6f0f8") * 0.4
    rng = rng_for("frost_court_metal", "rime")
    for y0, off in ((0, 0), (8, 5)):
        for x in range(S):
            d = int(rng.choice([1, 1, 2, 2, 3]))
            for j in range(d):
                img[(y0 + j) % S, x] = rime if j == 0 else (plate[4] * 0.5 + rime * 0.5)
    return to_u8(img)


reg("frost_court_metal", _rimed)


def _hunter_metal():
    """Gore hunter metal: grey iron plates with a bronze diagonal strap riveted over them; two rivets only, no row of studs."""
    img = np.array(metal("gore_hunter_metal", "#7c776c", [(6, [2]), (10, [9])], 7.0, rivets=[(3, 2), (12, 9)], brush=2, dark=1), float)
    pal = rstep("#9a6e2a", 7.0)
    for i in range(16):
        img[i, (i + 5) % S] = pal[2]
        img[i, (i + 6) % S] = pal[4] if i % 4 else pal[5]
    return to_u8(img)


def _moonfire_metal():
    """Gore moonfire metal: blued steel plates with an engraved crescent arc."""
    img = np.array(metal("gore_moonfire_metal", "#46566e", [(8, [3]), (8, [10])], 7.0, rivets=[(2, 2), (11, 3)], brush=2, dark=1), float)
    pal = rstep("#46566e", 7.0)
    arc = [(7, 9), (6, 10), (6, 11), (7, 12), (8, 12), (9, 12), (10, 11)]
    for (x, y) in arc:
        img[y, x] = pal[0]
    for (x, y) in ((8, 9), (9, 10)):
        img[y, x] = pal[5]
    return to_u8(img)


reg("gore_hunter_metal", _hunter_metal)
reg("gore_moonfire_metal", _moonfire_metal)


def _basin_side():
    """Blood basin side: dark grey ashlar with blood that has run down from the rim in three drips of unequal length."""
    img = np.array(bricks5("blood_basin_side", "#4a444e", "#26222a", [(5, [0, 8]), (6, [4, 12]), (5, [2, 10])], dark=1, chips=1, k=0.1, mortar_gap=24.0), float)
    pal = rstep("#8c1424", 8.0)
    for x, ln in ((2, 6), (9, 3), (13, 8)):
        for j in range(ln):
            img[j, x] = pal[3 if j < ln - 1 else 4]
            if j < 2 and x + 1 < S:
                img[j, x + 1] = pal[2]
    return to_u8(img)


reg("blood_basin_side", _basin_side)


def _crystal(name, pal_hex, n=9, glow_levels=(4, 5), light=(-1, -1)):
    """A mass of crystal facets (angular cells on the torus): each facet leans a different way and takes a tone from the light on the upper
    left, edges dark, one glint. `glow_levels` are the ramp indices that emit. Returns (rgb, emit)."""
    rng = rng_for(name)
    pal = [hexrgb(h) for h in pal_hex]
    cid, d1, d2, pts = voronoi(rng, n, 3.4, 1.0, 1.0)
    ys, xs = np.mgrid[0:S, 0:S]
    L = np.zeros((S, S), int)
    k = len(pal)
    for i, (px, py) in enumerate(pts):
        m = cid == i
        dx = (xs - px + 8) % S - 8
        dy = (ys - py + 8) % S - 8
        tilt = int(rng.integers(1, k - 1))
        base = tilt
        L[m] = base
        L[m & (dx + dy < -1)] = min(k - 1, base + 1)
        L[m & (dx + dy > 1)] = max(0, base - 1)
        L[m & (dx * 1.0 + dy * 1.0 < -3)] = min(k - 1, base + 2)
    L[(d2 - d1) < 0.9] = 0
    L = tidy(L, np.ones((S, S), bool))
    img = np.array([pal[v] for v in L.ravel()]).reshape(S, S, 3)
    emit = [(x, y, img[y, x].copy(), 254 if L[y, x] >= glow_levels[1] else 190) for y in range(S) for x in range(S) if L[y, x] >= glow_levels[0]]
    return to_u8(img), emit


def _ember_crystal():
    return _crystal("ember_crystal_block", ["#3a0e06", "#7a2208", "#b8400c", "#e8741a", "#ffa43a", "#ffd890"], 8, (4, 5))


reg("ember_crystal_block", _ember_crystal)


def _gloomglass():
    """Gloom glass: near black glass in a one pixel bevelled frame, a soft diagonal sheen of three tones and a few motes of the violet inside
    (two to three pixel clusters, nothing brighter than the sheen's top)."""
    rng = rng_for("gloomglass")
    pal = rstep("#1c0c18", 6.0)
    img = np.zeros((S, S, 3))
    ys, xs = np.mgrid[0:S, 0:S]
    u = mix(rng, [(0.5, 2.4, 2.4), (0.5, 1.0, 1.0)])
    L = levels(u, (0.3, 0.35, 0.25, 0.1)) + 1
    band = ((xs + ys) % 16)
    L = np.where((band >= 6) & (band <= 8), L + 1, L)
    L = tidy(np.clip(L, 0, 6), np.ones((S, S), bool))
    img = pal[L].astype(float)
    frame = rstep("#3a1c34", 7.0)
    for i in range(S):
        img[0, i] = frame[4]
        img[i, 0] = frame[4]
        img[S - 1, i] = frame[1]
        img[i, S - 1] = frame[1]
    img = clusters(img, rng, 3, "#8a3a70", 7.0, (2, 3), 5.0, (2, 3, 4), soft=0.45)
    return to_u8(img)


reg("gloomglass", _gloomglass)


def _lamp6():
    """Spirit lamp: rounded cells of unequal size in a silver lattice that is a fringe, not a grid; each cell glows from its middle
    outward (a pale core, a teal rim). The emission follows the cell brightness."""
    rng = rng_for("spirit_lamp")
    pal = np.array([hexrgb("#2c7f86"), hexrgb("#4fb3b3"), hexrgb("#8ee0d6"), hexrgb("#c9fff0"), hexrgb("#f2fffb")])
    frame = rstep("#8f98ac", 6.0)
    cid, d1, d2, pts = voronoi(rng, 6, 4.2, 1.0, 1.0)
    img = np.zeros((S, S, 3))
    emit = []
    for y in range(S):
        for x in range(S):
            if (d2[y, x] - d1[y, x]) < 1.35:
                lit = (x + y) < 15
                img[y, x] = frame[4] if (d2[y, x] - d1[y, x]) < 0.6 and lit else (frame[3] if lit else frame[1])
                continue
            t = 4 if d1[y, x] < 1.3 else 3 if d1[y, x] < 2.3 else 2 if d1[y, x] < 3.2 else 1
            img[y, x] = pal[t]
            emit.append((x, y, pal[t], (60, 130, 200, 235, 254)[t]))
    return to_u8(img), emit


reg("spirit_lamp", _lamp6)


# ------------------------------------------------------------------------------------------------------------------ bones
BONE = ["#1c120c", "#5a4a34", "#8f7e60", "#b9a984", "#d9cca8", "#f2ead0"]


def _bone_pal():
    return [hexrgb(h) for h in BONE]


SKULL = (".###.", "#####", "#o#o#", "##o##", ".#.#.")
SKULL_B = ("####.", "#####", "o#o##", "#o###", "#.#.#")   # leaning left, eyes a row lower on the left
SKULL_C = (".####", "#####", "##o#o", "###o#", "#.#.#")


def put_skull(img, x0, y0, variant, lift=0):
    pal = _bone_pal()
    shape = (SKULL, SKULL_B, SKULL_C)[variant % 3]
    for j, row in enumerate(shape):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            if ch == "o":
                v = 0
            else:
                v = 3 + lift
                if j == 0 or (i == 0 and j < 4):
                    v += 1
                if j >= 3 or i == 4:
                    v -= 1
                if j == 4:
                    v -= 1
            img[(y0 + j) % S, (x0 + i) % S] = pal[int(np.clip(v, 1, 5))] if ch != "o" else pal[0]


def put_femur(img, x0, y0, length, lift=0):
    """A long bone on its side: a 2x3 knob at each end, a shaft of two rows (lit above)."""
    pal = _bone_pal()
    for i in range(length):
        x = (x0 + i) % S
        end = i < 2 or i >= length - 2
        if end:
            for j in range(3):
                v = 3 + lift + (1 if j == 0 else 0) - (1 if j == 2 or i in (length - 1,) else 0)
                img[(y0 + j) % S, x] = pal[int(np.clip(v, 1, 5))]
        else:
            img[(y0 + 0) % S, x] = pal[int(np.clip(4 + lift, 1, 5))]
            img[(y0 + 1) % S, x] = pal[int(np.clip(3 + lift, 1, 5))]
            img[(y0 + 2) % S, x] = pal[int(np.clip(2 + lift, 1, 5))]
    img[(y0 + 1) % S, (x0 + length // 2) % S] = pal[2]  # a seam in the shaft


def _skull_pile():
    pal = _bone_pal()
    rng = rng_for("skull_pile")
    img = np.zeros((S, S, 3))
    img[:] = pal[0] * 0.8 + pal[1] * 0.2
    # filler: a darker bone mass between the skulls (low level noise so the gaps are not flat black)
    u = mix(rng, [(0.5, 1.2, 1.2), (0.5, 0.6, 0.6)])
    L = levels(u, (0.5, 0.35, 0.15))
    for y in range(S):
        for x in range(S):
            img[y, x] = pal[0] * (1 - 0.35 * L[y, x] / 2.0) + pal[1] * (0.35 * L[y, x] / 2.0)
    rows = [(0, 0, ["S", "S", "B"]), (5, 5, ["B", "S", "S"]), (10, 11, ["S", "B", "S"])]
    v = 0
    for (y0, off, seq) in rows:
        x = off
        for it in seq:
            if it == "S":
                put_skull(img, x, y0, v, lift=int(rng.choice([-1, 0, 0, 1])))
                v += 1
                x += 6
            else:
                put_femur(img, x, y0 + 1, 3, lift=0)
                x += 4
    return to_u8(img)


reg("skull_pile", _skull_pile)


def _ossuary():
    pal = _bone_pal()
    rng = rng_for("ossuary_wall")
    img = np.zeros((S, S, 3))
    u = mix(rng, [(0.5, 1.4, 1.4), (0.5, 0.6, 0.6)])
    L = levels(u, (0.5, 0.35, 0.15))
    for y in range(S):
        for x in range(S):
            img[y, x] = pal[0] * (1 - 0.4 * L[y, x] / 2.0) + pal[1] * (0.4 * L[y, x] / 2.0)
    # two long-bone rows and two skull rows, every row at its own offset
    put_femur(img, 0, 0, 9, 0)
    put_femur(img, 9, 0, 7, -1)
    put_skull(img, 1, 3, 1, 0)
    put_skull(img, 7, 3, 0, 0)
    put_skull(img, 12, 3, 2, -1)
    put_femur(img, 5, 9, 8, 0)
    put_femur(img, 13, 9, 6, -1)
    put_skull(img, 3, 12, 2, 0)
    put_skull(img, 9, 12, 0, -1)
    return to_u8(img)


reg("ossuary_wall", _ossuary)


def _vertebra_top():
    """Vertebra block top, after bone_block_top's growth rings but not a lattice: three rings of unequal radius (and the torus wraps the
    others), each a dark outline, a lit upper left, a hollow centre with a marrow pixel, on a bone mass of two close tones."""
    pal = _bone_pal()
    rng = rng_for("vertebra_block_top")
    u = mix(rng, [(0.5, 1.4, 1.4), (0.5, 0.7, 0.7)])
    L = levels(u, (0.45, 0.4, 0.15))
    img = np.zeros((S, S, 3))
    mass = rstep("#9a8a68", 7.0)
    for y in range(S):
        for x in range(S):
            img[y, x] = mass[2 + int(L[y, x])]
    ys, xs = np.mgrid[0:S, 0:S]
    for (cx, cy, r) in ((4.5, 4.5, 4.3), (13, 6, 3.4), (8, 13, 4.1)):
        dx = (xs - cx + 8) % S - 8
        dy = (ys - cy + 8) % S - 8
        d = np.hypot(dx, dy)
        for y in range(S):
            for x in range(S):
                if d[y, x] <= r:
                    lit = (dx[y, x] + dy[y, x])
                    if d[y, x] > r - 1.0:
                        img[y, x] = pal[2] if lit < 1 else pal[1]
                    elif d[y, x] > r * 0.45:
                        img[y, x] = pal[4] if lit < -1 else (pal[3] if lit < 2 else pal[2])
                    else:
                        img[y, x] = pal[2] if lit < 0 else pal[3]
        img[int(round(cy)) % S, int(round(cx)) % S] = pal[1]
    return to_u8(img)


reg("vertebra_block_top", _vertebra_top)


def _gilded():
    """Gilded trim: cream stone with fine vertical flutes of unequal pitch, a gold band near the top and a thin one lower down."""
    rng = rng_for("gilded_trim")
    stone = rstep("#e6dcc4", 6.0, 0.5)
    gold = rstep("#c89a32", 9.0, 0.8)
    img = np.zeros((S, S, 3))
    flute = [0, 1, 2, 2, 1, 0, 1, 2, 3, 2, 1, 1, 2, 3, 2, 1]  # a lit ridge and a shaded groove per flute, pitch 5/4/7
    u = mix(rng, [(0.6, 1.2, 3.0), (0.4, 0.5, 0.5)])
    for y in range(S):
        for x in range(S):
            v = 3 + (flute[x] - 2) + (1 if u[y, x] > 0.8 else (-1 if u[y, x] < 0.15 else 0))
            img[y, x] = stone[int(np.clip(v, 1, 5))]
    for y, k in ((0, 2), (1, 4), (2, 5), (3, 3), (4, 1)):
        for x in range(S):
            img[y, x] = gold[k] if not (y in (1, 2) and x % 7 == 3) else gold[2]
    for y, k in ((10, 4), (11, 2)):
        for x in range(S):
            img[y, x] = gold[k]
    for x in range(S):
        img[15, x] = stone[1]
    return to_u8(img)


reg("gilded_trim", _gilded)


# ------------------------------------------------------------------------------------------------------------------ cloth: awnings
import finish_p5d as _p5d


def awning6(name, stripes, hem, trim=None):
    """Awning cloth that hangs: every stripe has a lit left edge and a shaded right edge, and its own slow fold (a tone that rises and falls
    down the cloth with a phase of its own), so no column is a flat run and the stripes are not copies; the hem keeps its shape (unequal
    scallops, points, tassels); a trim band sits above the hem; a shadow row under the frame."""
    rng = rng_for(name)
    first = hexrgb(stripes[0][1])
    depth = _p5d.hem_depth(hem, rng)
    d0 = 12
    tpal = rstep(trim, 8.0) if trim else None
    img = np.zeros((S, S, 3))
    x = 0
    for si, (w, hx) in enumerate(stripes):
        pal = rstep(first * 0.3 + hexrgb(hx) * 0.7, 7.0)
        ph = rng.random() * 6.28
        per = 9 + 3 * (si % 3)
        for i in range(w):
            xx = x + i
            for y in range(S):
                fold = np.sin(2 * np.pi * y / per + ph + 0.7 * i)
                v = 3 + (1 if fold > 0.55 else (-1 if fold < -0.55 else 0))
                if w >= 3 and i == 0:
                    v += 1
                if w >= 2 and i == w - 1:
                    v -= 1
                if y < 2:
                    v -= 1
                if y == d0 - 1 and trim:
                    img[y, xx] = tpal[3]
                    continue
                if y == d0 and trim:
                    img[y, xx] = tpal[2]
                    continue
                if y >= d0 + (1 if trim else 0):
                    k = y - (d0 + (1 if trim else 0))
                    if k < depth[xx]:
                        img[y, xx] = pal[int(np.clip(v - (1 if k == depth[xx] - 1 else 0), 0, 6))]
                    else:
                        img[y, xx] = pal[1] * 0.7
                    continue
                img[y, xx] = pal[int(np.clip(v, 0, 6))]
        x += w
    return to_u8(img)


for _f, (_st, _h, _t) in _p5d.AWN.items():
    reg(f"salon_{_f}_awning", (lambda n=f"salon_{_f}_awning", st=_st, h=_h, t=_t: awning6(n, st, h, t)))
