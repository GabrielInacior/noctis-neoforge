"""Opaque block faces of the Limiar (the twilight borderland, docs/LIMIAR.md), drawn with the clean method of tools/finish_lib.py.

Loaded by tools/finish_blocks.py (SPECS) and written by tools/limiar_blocks.py (which also draws the faces with transparency: leaves,
plants, glass). Every face is a 16x16 tile in 4 to 7 tones, lit from the upper left, with structure (strata, cobbles, plates, bark scars,
crystal lumps) and no noise layer. The Limiar palette is blue-violet slate, silver and pale teal, so no face is another biome's colour.

Return value of a builder: rgb uint8 16x16x3, or (rgb, emit) with emit = [(x, y, (r, g, b), strength)] for glowing pixels.
"""
import numpy as np

from finish_lib import S, hexrgb, ramp, rng_for, to_u8, fnoise, levels, mix, despeckle, colour
from finish_p5 import R, bark5, bricks5, planks5, tidy
from finish_p5b import cobbles, glints, mottle, rstep
from finish_stone import ore2
from finish_terrain import P
from finish_wood import top as log_top

SPECS = {}


def reg(name, fn):
    SPECS[name] = fn


# ------------------------------------------------------------------------------------------------------------------ ground
def _turf(name, base, step, props=(0.16, 0.26, 0.28, 0.20, 0.10), mixes=((0.25, 0, 0), (0.4, 0.55, 1.5), (0.35, 2.4, 2.4)), flecks=(), fleck_pal=None):
    """Turf top: short vertical blades (tall noise) in five close tones plus a broad two-tone patch (the large noise), and a few two-pixel
    flecks of another colour spaced far apart. Lit from the upper left like the rest of the set."""
    rng = rng_for(name)
    pal = rstep(base, step)
    u = mix(rng, list(mixes))
    L = levels(u, props) + 1
    L = tidy(L, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)].astype(float)
    if fleck_pal is not None:
        for (x, y, k) in flecks:
            img[y % S, x % S] = fleck_pal[k]
    return to_u8(img)


def _sod():
    """Twilight sod: blue-green blades with broad drifting patches of a darker and a lighter tone, and two flecks of moon dust."""
    return _turf("twilight_sod", "#47806f", 5.5, mixes=((0.2, 0, 0), (0.35, 0.5, 1.4), (0.45, 2.6, 2.2)),
                 flecks=((3, 5, 0), (4, 5, 1), (11, 12, 0), (12, 12, 1)), fleck_pal=[hexrgb("#c4dad8"), hexrgb("#8fb6b0")])


def _silver_turf():
    """Silver turf: dry pale grey-green grass, fine short blades, almost flat; a few frost-white tips."""
    return _turf("silver_turf", "#8fa59f", 4.5, props=(0.14, 0.28, 0.30, 0.20, 0.08), mixes=((0.3, 0, 0), (0.4, 0.5, 1.2), (0.3, 2.2, 2.2)),
                 flecks=((2, 9, 0), (10, 3, 0), (13, 13, 0)), fleck_pal=[hexrgb("#e6eef0"), hexrgb("#bccdcc")])


def _heather_turf():
    """Heather turf: dry violet-grey moor grass with small clusters of mauve heather bells and one straw-coloured blade."""
    return _turf("heather_turf", "#7a68a0", 5.5, props=(0.18, 0.26, 0.26, 0.20, 0.10), mixes=((0.25, 0, 0), (0.45, 0.6, 1.3), (0.3, 2.4, 2.4)),
                 flecks=((2, 2, 0), (3, 3, 1), (9, 8, 0), (10, 7, 1), (13, 13, 0), (6, 12, 2)),
                 fleck_pal=[hexrgb("#d29ae0"), hexrgb("#a468bd"), hexrgb("#a69f76")])


def _duff():
    """Silverwood duff: dark blue-green leaf litter, a ground in shade, with pale fallen leaves lying as single pixels."""
    return _turf("silverwood_duff", "#2f5a62", 5.5, props=(0.18, 0.28, 0.28, 0.18, 0.08), mixes=((0.25, 0, 0), (0.45, 0.9, 0.9), (0.3, 2.0, 2.0)),
                 flecks=((1, 3, 0), (2, 4, 1), (8, 1, 0), (12, 8, 0), (13, 9, 1), (4, 11, 0), (10, 14, 0)), fleck_pal=[hexrgb("#8db8b4"), hexrgb("#5f908e")])


def _peat():
    """Gloam peat: nearly black wet ground in four dark tones, a few patches of drowned green moss and one wet glint."""
    rng = rng_for("gloam_peat")
    pal = rstep("#2a2d41", 5.0)
    u = mix(rng, [(0.25, 0, 0), (0.4, 0.9, 0.9), (0.35, 2.2, 2.0)])
    L = tidy(levels(u, (0.2, 0.3, 0.28, 0.16, 0.06)) + 1, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)].astype(float)
    moss = rstep("#3d6a5c", 6.0)
    m = mix(rng_for("gloam_peat", "m"), [(0.5, 0.8, 0.8), (0.5, 1.5, 1.5)]) > 0.88
    for y in range(S):
        for x in range(S):
            if m[y, x]:
                img[y, x] = moss[2 + int(L[y, x] >= 4) - int(L[y, x] <= 1)]
    img[4, 12] = hexrgb("#7c8fb4")
    img[4, 11] = pal[5]
    return to_u8(img)


def _side(name, base, step, depths=(4, 3, 5, 3, 4, 2, 4, 3, 5, 3, 4, 3, 4, 2, 3, 4)):
    """Turf over loam: a ragged cap of the top's own tones, loam below with two pebbles."""
    cap = rstep(base, step)
    ground = np.array(_loam(), float)
    depth = np.array(depths)
    depth = np.round(np.convolve(np.r_[depth[-1], depth, depth[0]], [1, 2, 1], "valid") / 4.0).astype(int)
    for x in range(S):
        for y in range(depth[x]):
            v = 3
            if y == 0:
                v = 4
            elif y == depth[x] - 1:
                v = 2
            v += 1 if x % 5 == 0 and y > 0 else 0
            ground[y, x] = cap[v]
    return to_u8(ground)


def _sod_side():
    return _side("twilight_sod_side", "#47806f", 5.5)


def _silver_turf_side():
    return _side("silver_turf_side", "#8fa59f", 4.5, depths=(3, 3, 4, 2, 3, 3, 4, 3, 2, 3, 4, 3, 3, 2, 3, 3))


def _heather_turf_side():
    return _side("heather_turf_side", "#7a68a0", 5.5, depths=(4, 5, 3, 4, 3, 4, 5, 3, 4, 4, 3, 5, 4, 3, 4, 4))


def _duff_side():
    return _side("silverwood_duff_side", "#2f5a62", 5.5, depths=(5, 4, 5, 6, 4, 5, 4, 5, 6, 4, 5, 5, 4, 6, 5, 4))


def _peat_side():
    return _side("gloam_peat_side", "#2a2d41", 5.0, depths=(5, 6, 5, 4, 6, 5, 5, 6, 4, 5, 6, 5, 5, 4, 6, 5))


def _loam():
    return mottle("gloam_loam", "#5a4c5e", 5.5, sizes=((0.5, 0, 0), (0.3, 0.7, 0.7), (0.2, 1.3, 1.1)), n_stones=4, warm=0.3)


def _gravel():
    """Pale grey-blue pebbles: rounded stones each in its own tone, lit upper left, dark joints."""
    return cobbles("pale_gravel", "#858ca2", 6.5, n=17, gap=2.0, spread=(1, 2, 3, 4, 5))


def _sand():
    """Silver sand: nearly flat in four close tones, a few cool glints (vanilla sand is std 9)."""
    rng = rng_for("mirror_sand")
    pal = P("#bcc3d6", 0.05, (-1, 0, 1, 2))
    u = mix(rng, [(0.75, 0, 0), (0.25, 1.0, 1.0)])
    k = despeckle(levels(u, (0.16, 0.34, 0.34, 0.16)), 1, 0.5)
    img = colour(k, pal)
    for (x, y) in ((4, 3), (12, 9), (7, 13)):
        img[y, x] = hexrgb("#f4f7ff")
    return to_u8(img)


reg("twilight_sod_top", _sod)
reg("twilight_sod_side", _sod_side)
reg("silver_turf_top", _silver_turf)
reg("silver_turf_side", _silver_turf_side)
reg("heather_turf_top", _heather_turf)
reg("heather_turf_side", _heather_turf_side)
reg("silverwood_duff_top", _duff)
reg("silverwood_duff_side", _duff_side)
reg("gloam_peat_top", _peat)
reg("gloam_peat_side", _peat_side)
reg("gloam_loam", _loam)
reg("pale_gravel", _gravel)
reg("mirror_sand", _sand)


# ------------------------------------------------------------------------------------------------------------------ stone
STONE = "#69708f"


def _stone():
    return mottle("gloamstone", STONE, 6.0, sizes=((0.5, 0.9, 0.9), (0.5, 2.0, 1.1)), n_stones=2, stone_dark=-1)


def _cobbled():
    return cobbles("cobbled_gloamstone", "#626985", 7.0, n=9, gap=2.9, spread=(1, 2, 3, 4))


def _polished():
    return bricks5("polished_gloamstone", "#7a82a3", "#555c7b", [(8, [0, 9]), (8, [4, 12])], dark=1, chips=1, k=0.075, mortar_gap=20.0)


def _bricks():
    return bricks5("gloamstone_bricks", "#6c7494", "#444a66", [(4, [0, 8]), (4, [3, 11]), (4, [1, 6, 12]), (4, [5, 13])], dark=2, chips=2)


def _chiseled():
    """Polished plate with a crescent moon in relief (lit rim upper left, shadow lower right)."""
    img = np.array(_polished(), float)
    pal = R("#7a82a3", 0.075)
    ys, xs = np.mgrid[0:S, 0:S]
    outer = (xs - 7.6) ** 2 + (ys - 8.0) ** 2 <= 4.6 ** 2
    inner = (xs - 9.6) ** 2 + (ys - 7.0) ** 2 <= 3.9 ** 2
    moon = outer & ~inner
    img[1:15, 1:15][~moon[1:15, 1:15]] = img[1:15, 1:15][~moon[1:15, 1:15]] * 0.9
    for y in range(S):
        for x in range(S):
            if moon[y, x]:
                lit = (x == 0 or not moon[y, x - 1] or y == 0 or not moon[y - 1, x])
                shade = (x == S - 1 or not moon[y, x + 1] or y == S - 1 or not moon[y + 1, x])
                img[y, x] = pal[5] if lit else pal[1] if shade else pal[4]
    for x in range(1, 15):
        img[0, x] = pal[5] * 0.95
        img[15, x] = pal[1]
    img[0, :] = pal[4]
    img[:, 0] = pal[4]
    img[15, :] = pal[1]
    img[:, 15] = pal[1]
    return to_u8(img)


reg("gloamstone", _stone)
reg("cobbled_gloamstone", _cobbled)
reg("polished_gloamstone", _polished)
reg("gloamstone_bricks", _bricks)
reg("chiseled_gloamstone", _chiseled)
reg("chiseled_gloamstone_top", _polished)


# ------------------------------------------------------------------------------------------------------------------ ghostwood
GW = "#a2adbc"


def _planks():
    return planks5("ghostwood_planks", "#b0a9b8", (4, 4, 4, 4), (3, 11, 6, 13), grain=4, k=0.08, warm=0.6, knots=1)


def _scars(name, img, n=4):
    """Birch-like dark scars across the bark: short horizontal dashes in deep blue, never in a row."""
    rng = rng_for(name, "sc")
    img = np.array(img, float)
    dark = hexrgb("#3a4260")
    mid = hexrgb("#5c6684")
    spots = [(2, 3), (9, 7), (4, 11), (11, 14)][:n]
    for (x, y) in spots:
        w = 2 + int(rng.integers(0, 2))
        for i in range(w):
            img[y % S, (x + i) % S] = dark
        img[(y + 1) % S, (x + 1) % S] = mid
    return to_u8(img)


def _log():
    return _scars("ghostwood_log", bark5("ghostwood_log", "#9aa5b6", (3, 2, 4, 2, 3, 2), k=0.07, warm=-0.4)[0])


def _stripped():
    return bark5("stripped_ghostwood_log", "#b6c0cc", (2, 3, 2, 4, 3, 2), k=0.05, warm=-0.3)[0]


reg("ghostwood_planks", _planks)
reg("ghostwood_log", _log)
reg("ghostwood_log_top", lambda: log_top("ghostwood_log_top", "#8c97a8", "#c3ccd8", 0.07, "wide", "dot"))
reg("stripped_ghostwood_log", _stripped)
reg("stripped_ghostwood_log_top", lambda: log_top("stripped_ghostwood_log_top", "#b6c0cc", "#d6dde6", 0.05, "wide", "dot"))


# ------------------------------------------------------------------------------------------------------------------ ores, lamp, moss
def _quartz_ore():
    """Spirit quartz: chunky violet-white crystal lumps in gloamstone; the lumps glow faintly."""
    img = ore2("spirit_quartz_ore", STONE, "#f1e8ff", "#b9a3ee", "#6e55b4")
    a = np.array(img, int)
    emit = []
    for y in range(S):
        for x in range(S):
            r, g, b = a[y, x]
            if b - g > 55 and r + g + b > 330:
                emit.append((x, y, (r, g, b), 150 if r > 200 else 90))
    return img, emit


def _silver_ore():
    return ore2("mirror_silver_ore", STONE, "#f5f7fb", "#b6bfd0", "#6a7590")


def _lamp():
    """A silver frame around soft pale teal cells: a lantern block, hot in the middle of each cell."""
    rng = rng_for("spirit_lamp")
    pal = np.array([hexrgb("#2c7f86"), hexrgb("#4fb3b3"), hexrgb("#8ee0d6"), hexrgb("#c9fff0"), hexrgb("#f2fffb")])
    frame = R("#8f98ac", 0.07)
    img = np.zeros((S, S, 3))
    emit = []
    cells = [(1, 1, 7, 7), (8, 1, 14, 7), (1, 8, 7, 14), (8, 8, 14, 14)]
    for (x0, y0, x1, y1) in cells:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = max(abs(x - (x0 + x1) / 2), abs(y - (y0 + y1) / 2))
                t = 4 if d < 1.2 else 3 if d < 2.2 else 2 if d < 3.2 else 1
                if (x == x0 or y == y0) and t > 1:
                    t -= 1
                corner = (x in (x0, x1)) and (y in (y0, y1))
                if corner:
                    img[y, x] = frame[2]
                    continue
                img[y, x] = pal[t]
                emit.append((x, y, pal[t], (60, 130, 200, 235, 254)[t]))
    img[0, :] = frame[4]
    img[:, 0] = frame[4]
    img[7, :] = frame[2]
    img[:, 7] = frame[2]
    img[15, :] = frame[1]
    img[:, 15] = frame[1]
    img[7, 1:7] = frame[3]
    img[0, 15] = frame[2]
    img[15, 0] = frame[2]
    emit = [(x, y, c, e) for (x, y, c, e) in emit if (img[y, x] == c).all()]
    return to_u8(img), emit


def _moss():
    rng = rng_for("mist_moss")
    pal = rstep("#5d8d8c", 6.5)
    u = mix(rng, [(0.3, 0, 0), (0.4, 0.8, 0.8), (0.3, 1.4, 1.4)])
    L = tidy(levels(u, (0.16, 0.26, 0.28, 0.20, 0.10)) + 1, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)].astype(float)
    pale = hexrgb("#cfe6e8")
    for (x, y) in ((2, 3), (10, 1), (13, 9), (5, 12)):
        img[y, x] = pale
    return to_u8(img)


reg("spirit_quartz_ore", _quartz_ore)
reg("mirror_silver_ore", _silver_ore)
reg("spirit_lamp", _lamp)
reg("mist_moss", _moss)


# ------------------------------------------------------------------------------------------------------------------ the monolith
def _mono_side():
    return mottle("mirror_monolith_side", "#5c6483", 6.0, sizes=((0.5, 0.9, 0.9), (0.5, 1.6, 2.4)), n_stones=1)


def _mono_face():
    """A polished silver plate in a stone frame: cool sky tones that run diagonally, one long glint."""
    rng = rng_for("mirror_monolith_face")
    pal = R("#aeb9d0", 0.055)
    img = np.zeros((S, S, 3))
    ys, xs = np.mgrid[0:S, 0:S]
    band = ((xs * 1.0 + ys * 0.6) / 3.2).astype(int) % 4
    tone = np.array([3, 4, 3, 2])[band]
    img[:] = pal[tone]
    frame = rstep("#4d5574", 6.0)
    for x in range(S):
        for y in range(S):
            if x < 2 or x > 13 or y < 1 or y > 14:
                img[y, x] = frame[4 if (x < 2 and y < 15) or y < 1 else 2 if x > 13 or y > 14 else 3]
            elif x == 2 or y == 1:
                img[y, x] = pal[1]
            elif x == 13 or y == 14:
                img[y, x] = pal[6]
    for i in range(6):
        img[3 + i, 11 - i] = pal[6]
        if i < 4:
            img[3 + i, 10 - i] = pal[5]
    return to_u8(img)


reg("mirror_monolith_side", _mono_side)
reg("mirror_monolith_face", _mono_face)
