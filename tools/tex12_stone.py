"""Round twelve, stone and plain stone faces (19/12/2026): the natural and carved stones that are not brick walls.

Vanilla's stone textures are calm: a body of two to four neighbouring tones with soft strokes that follow one direction (andesite and stone run
horizontally, deepslate in short layers, obsidian is almost one tone with a few arcs), a bevel only where the block is polished (polished_blackstone:
lit top row and left column, darker bottom row and right column), and ore or vein pixels in a few clusters, never evenly sprinkled.  This module draws
every face of the family on that craft: a wrapping anisotropic noise field ranked into tone shares (so strokes and clusters tile seamlessly), a
seven tone ramp from tex12_kit, and one motif per material (fluting, veins, gold clusters, a sheen, shaded lumps).

    python tools/tex12_stone.py [--out DIR] [name ...]

Run after finish_stone.py, tex_stone3.py, tex_stone_set.py, tex_misc.py, ores.py, decor.py, crypt.py, salon.py and density.py (it overwrites their output for
these names).  Do not run tools/density.py or tools/tex_stone_set.py --search afterwards.  Deterministic.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_kit as K

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

SPECS = {}


def spec(fn):
    SPECS[fn.__name__] = fn
    return fn


# ---- engine -----------------------------------------------------------------------------------------------------------------------------

def noise(seed, kx, ky, fine=0.25):
    """Wrapping noise: a random grid blurred with a kx by ky box (strokes lie along the longer side), plus a little per pixel grain."""
    rng = np.random.default_rng(seed)
    f = rng.random((16, 16))
    acc = np.zeros_like(f)
    for dx in range(kx):
        for dy in range(ky):
            acc += np.roll(np.roll(f, dx - kx // 2, 1), dy - ky // 2, 0)
    acc /= kx * ky
    return acc + fine * (rng.random((16, 16)) - .5) * acc.std() * 2


def quant(f, shares):
    """Rank the field and cut it into len(shares) tones with the given shares (so the tone mix is exactly what the craft asks for)."""
    order = f.ravel().argsort().argsort() / (f.size - 1)
    t = np.zeros(f.shape, int)
    for i, e in enumerate(np.cumsum(shares)[:-1]):
        t[order.reshape(f.shape) >= e] = i + 1
    return t


def render(tone, pal):
    out = np.zeros((16, 16, 3))
    for y in range(16):
        for x in range(16):
            out[y, x] = pal[int(max(0, min(len(pal) - 1, tone[y, x])))]
    return np.clip(out + .5, 0, 255).astype(np.uint8)


def stone(seed, kx, ky, shares, first=1, fine=.25, rot=False):
    f = noise(seed, kx, ky, fine)
    if rot:
        f = np.rot90(f)
    return quant(f, shares) + first


def bevel(tone, lit=1, shade=1, row=True, col=True, inset=0):
    """Polished block: the top row and left column lit, the bottom row and right column darker (vanilla polished_blackstone)."""
    t = tone.copy()
    if row:
        t[inset, inset:16 - inset] += lit
        t[15 - inset, inset:16 - inset] -= shade
    if col:
        t[inset:16 - inset, inset] += lit
        t[inset:16 - inset, 15 - inset] -= shade
    return t


def put(img, x, y, c):
    img[y % 16, x % 16] = K.h2c(c) if isinstance(c, str) else c


def ascii_stamp(img, x, y, rows, cols):
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != ".":
                put(img, x + i, y + j, cols[ch])


# ---- plain and dark stones ---------------------------------------------------------------------------------------------------------------

@spec
def salon_stone():
    # a cool lilac grey salon stone: vanilla stone's calm horizontal strokes, one tone more contrast than stone, a few pale flecks
    pal = K.ramp("#7e7a88", "#2c2a34", "#c8c4d2", 1.0)
    t = stone(11, 5, 2, [.08, .24, .36, .22, .10], first=1)
    return render(t, pal)


@spec
def nightstone():
    # Gehena's black stone: blackstone's grouped clusters, blue black, the lighter clusters cooler than the body
    pal = K.ramp("#303044", "#0e0e1a", "#7a7aa0", 1.4)
    t = stone(21, 3, 3, [.14, .30, .30, .17, .09], first=1, fine=.15)
    t = np.clip(t, 1, 5)
    return render(t, pal)


@spec
def polished_nightstone():
    # polished_blackstone's craft: lit top row and left column, darker bottom row and right column, a fine dark body
    pal = K.ramp("#2a2a3e", "#0e0e1a", "#80809e", 1.3)
    t = stone(22, 2, 1, [.14, .40, .32, .14], first=1, fine=.5)
    t = bevel(t, lit=1, shade=1)
    t[0, 0] = 4
    t[15, 15] = 1
    return render(np.clip(t, 0, 5), pal)


@spec
def spirestone():
    # spires are tall: the strokes run vertically, violet, one pale lavender stroke per tile
    pal = K.ramp("#5c4a76", "#221838", "#b09cd0", 1.1)
    t = stone(31, 2, 5, [.10, .26, .34, .20, .10], first=1, fine=.2)
    return render(t, pal)


@spec
def abyssal_slate_top():
    # the flat top of the abyssal slab: fine grey violet layers seen from above, short strokes both ways, darker than the side
    pal = K.ramp("#3a3640", "#0e0c14", "#7c7488", 1.5)
    t = stone(41, 3, 3, [.12, .28, .32, .18, .10], first=0, fine=.2)
    return render(np.clip(t, 0, 4), pal)


# ---- veined and ore-bearing stones ---------------------------------------------------------------------------------------------------------

def vein(img, pts, dark, bright, hi=()):
    for i, (x, y) in enumerate(pts):
        put(img, x, y, bright if i in hi else dark)


@spec
def hemomancy_stone():
    # blood-purple stone laid with two thin veins of dried blood, each with a branch and a bright knot; not the same stroke on every tile
    pal = K.ramp("#43305c", "#160e22", "#8a6ab0", 1.4)
    t = stone(51, 4, 3, [.12, .28, .32, .18, .10], first=1, fine=.2)
    t = np.clip(t, 1, 4)
    img = render(t, pal).astype(float)
    dark, mid, bright = "#641226", "#8a1c34", "#d03850"
    frags = [
        [(2, 2), (3, 3), (4, 3), (5, 4), (5, 5)],
        [(11, 1), (11, 2), (12, 3), (12, 4)],
        [(5, 10), (6, 10), (7, 11), (7, 12), (8, 13)],
        [(13, 9), (14, 10), (14, 11)],
        [(1, 13), (2, 13), (3, 14)],
    ]
    for f in frags:
        for i, (x, y) in enumerate(f):
            put(img, x, y, dark if i % 2 == 0 else mid)
    for (x, y) in [(4, 3), (12, 3), (7, 11)]:
        put(img, x, y, bright)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def gilded_nightstone():
    # nightstone with five gold clusters of different shapes in a ring of shadow: vanilla gold ore's clustering, not a grid of identical nuggets
    pal = K.ramp("#2a2a3a", "#0a0a14", "#6c6c90", 1.6)
    t = np.clip(stone(61, 3, 3, [.16, .32, .30, .15, .07], first=0, fine=.15), 0, 3)
    img = render(t, pal).astype(float)
    g = dict(h="#fff0a0", g="#f2c53c", G="#c8901c", d="#7e5614", s="#3a2a10")
    blobs = [
        (1, 1, ["sggs", "ghgGs", "sGGds", ".sss."]),
        (9, 0, [".sgs.", "sgGhs", "sGgds", ".sds."]),
        (5, 6, ["sgGs.", "ghggs", ".sGds", "..ss."]),
        (11, 8, [".sgs", "sgGs", "sGds", ".ss."]),
        (1, 11, [".sgs.", "sghGs", ".sGds", "..ss."]),
        (8, 12, ["sgs.", "gGhs", "sGds", ".ss."]),
    ]
    for (x, y, rows) in blobs:
        ascii_stamp(img, x, y, rows, g)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


# ---- obsidian ---------------------------------------------------------------------------------------------------------------------------

EMIT = {}


@spec
def profane_obsidian():
    # obsidian's craft (almost one tone, a few violet arcs) with three crimson cracks; the two brightest pixels glow at night
    pal = K.ramp("#1c1232", "#06030e", "#7a52c0", 1.7)
    rng = np.random.default_rng(71)
    t = np.full((16, 16), 2, int)
    # arcs: short horizontal strokes of one tone up, a few two up, like vanilla's obsidian
    for (x, y, n, d) in [(2, 1, 3, 1), (9, 2, 2, 1), (12, 4, 3, 1), (4, 6, 2, 1), (1, 9, 3, 1), (7, 10, 2, 1), (10, 12, 3, 1), (3, 14, 2, 1), (13, 9, 2, 1)]:
        for i in range(n):
            t[y % 16, (x + i) % 16] += d
    for (x, y) in [(3, 1), (12, 5), (8, 10), (11, 12)]:
        t[y, x] += 1
    for (x, y) in [(6, 3), (0, 12), (14, 14), (5, 12)]:
        t[y, x] -= 1
    img = render(np.clip(t, 0, 5), pal).astype(float)
    crack = "#4a0c1c"
    cracks = [[(4, 4), (5, 5), (5, 6), (6, 7), (7, 8)], [(11, 0), (11, 1), (12, 2)], [(8, 13), (9, 14), (10, 14), (10, 15)]]
    for c in cracks:
        for (x, y) in c:
            put(img, x, y, crack)
    glow = [(5, 6, "#c72739", 254), (6, 7, "#97172a", 170), (11, 1, "#97172a", 170), (9, 14, "#c72739", 254)]
    for (x, y, c, e) in glow:
        put(img, x, y, c)
    EMIT["profane_obsidian"] = [(x, y, K.h2c(c), e) for (x, y, c, e) in glow]
    return np.clip(img + .5, 0, 255).astype(np.uint8)


# ---- polished and carved ----------------------------------------------------------------------------------------------------------------

@spec
def mirrorstone():
    # polished pale blue stone like a mirror: a bevelled slab with two parallel diagonal sheens that run on across the neighbouring tiles
    pal = K.ramp("#c2cee0", "#6e7c9c", "#f6faff", .75)
    t = np.full((16, 16), 3, int)
    for y in range(16):
        for x in range(16):
            s = (x + y) % 16
            if s in (8, 9):
                t[y, x] = 5
            elif s in (7, 10):
                t[y, x] = 4
            elif s in (13, 14):
                t[y, x] = 4
            elif s in (3, 4):
                t[y, x] = 2
    n = noise(81, 3, 3, .3)
    q = quant(n, [.08, .84, .08])
    t = t + np.where(t == 3, q - 1, 0)
    t = bevel(t, lit=1, shade=2)
    t[0, 0] = 5
    t[15, 15] = 0
    t[0, 15] = t[15, 0] = 3
    return render(np.clip(t, 0, 6), pal)


@spec
def decor_marble():
    # veined marble swatch for statues and fonts: soft pale cloud, two thin grey veins that wander diagonally and wrap, no brick pattern
    pal = K.ramp("#d6cdb9", "#8c8576", "#f4ecda", .8)
    t = stone(91, 5, 5, [.22, .56, .22], first=2, fine=.1)
    img = render(t, pal).astype(float)
    v1 = [(0, 2), (1, 3), (2, 3), (3, 4), (4, 5), (4, 6), (5, 7), (6, 7), (7, 8), (8, 8), (9, 9), (10, 10), (10, 11), (11, 12), (12, 12), (13, 13), (14, 14), (15, 14)]
    v2 = [(5, 0), (5, 1), (6, 2), (7, 2), (7, 3), (8, 4), (9, 5), (9, 6), (10, 7)]
    vc = K.h2c("#a89f8a")
    vd = K.h2c("#bdb4a0")
    for i, (x, y) in enumerate(v1):
        put(img, x, y, vc if i % 5 != 2 else vd)
    for i, (x, y) in enumerate(v2):
        put(img, x, y, vd if i % 3 else vc)
    put(img, 11, 9, vc)
    put(img, 2, 5, vd)
    put(img, 13, 12, vd)
    put(img, 8, 9, vd)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def decor_granite():
    # a blue grey granite swatch: vanilla granite's dense speckle in four tones with two-pixel grains, no courses
    pal = K.ramp("#566270", "#1c2530", "#9ab0c4", 1.5)
    t = stone(101, 2, 1, [.10, .24, .30, .24, .12], first=1, fine=.9)
    return render(t, pal)


@spec
def decor_gloomstone():
    # a dark violet carved stone swatch: smooth, long soft strokes, two cooler glints; it stays calm because gargoyles and trims show only a part of it
    pal = K.ramp("#3e3048", "#120a1c", "#8870a8", 1.3)
    t = stone(111, 4, 2, [.10, .30, .34, .18, .08], first=1, fine=.2)
    img = render(t, pal).astype(float)
    return img.astype(np.uint8)


# ---- crypt column ------------------------------------------------------------------------------------------------------------------------

def flutes():
    t = np.zeros((16, 16), int)
    for x in range(16):
        t[:, x] = [5, 4, 3, 1][x % 4]
    return t


@spec
def crypt_column():
    # a fluted shaft: four flutes of four pixels (lit edge, body, body, shadow), old: a few dark weathering streaks and one chip per flute pair
    pal = K.ramp("#96907f", "#2e2a26", "#dcd6c6", 1.0)
    t = flutes()
    for (x, y, n) in [(2, 2, 3), (6, 9, 4), (11, 4, 3), (14, 11, 3), (3, 13, 2), (9, 0, 2), (13, 6, 2), (7, 3, 2), (1, 7, 2)]:
        for i in range(n):
            t[(y + i) % 16, x] = max(0, t[(y + i) % 16, x] - 1)
    for (x, y) in [(5, 3), (9, 12), (13, 7), (1, 8)]:
        t[y, x] = min(5, t[y, x] + 1)
    for (x, y) in [(10, 6), (10, 7), (7, 14)]:
        t[y, x] = 0
    return render(t, pal)


@spec
def crypt_column_break():
    # the same fluting above, then a jagged fracture and a rough, darker broken face below
    pal = K.ramp("#96907f", "#2e2a26", "#dcd6c6", 1.0)
    t = flutes()
    edge = [6, 6, 7, 8, 7, 6, 7, 8, 9, 8, 7, 7, 8, 9, 8, 7]
    rough = stone(121, 3, 2, [.15, .35, .35, .15], first=1, fine=.5)
    for x in range(16):
        e = edge[x]
        for y in range(16):
            if y == e - 1:
                t[y, x] = 0
            elif y >= e:
                t[y, x] = rough[y, x] if y > e else 4
                if y >= e + 4:
                    t[y, x] = max(0, rough[y, x] - 1)
    return render(np.clip(t, 0, 5), pal)


# ---- howl stone --------------------------------------------------------------------------------------------------------------------------

def howl_slab(seed):
    """The howl stone's chiselled slab, shared by its three faces: lit top row and left column, a second lit row, shadowed right and bottom, a calm blue grey body."""
    pal = K.ramp("#4c5c6c", "#161c26", "#94acc0", 1.0)
    t = stone(seed, 3, 3, [.12, .46, .30, .12], first=2, fine=.2)
    t = np.clip(t, 2, 4)
    t[0, :] = 5
    t[:, 0] = 5
    t[15, :] = 0
    t[:, 15] = 0
    t[14, 1:15] = 1
    t[1:14, 14] = 1
    t[1, 1:14] = 4
    t[1:14, 1] = 4
    t[0, 15] = t[15, 0] = 3
    t[0, 0] = 6
    return render(t, pal).astype(float)


GLYPH = dict(h="#8ad4f4", m="#3f86cc", d="#27589c", w="#e6fbff")


@spec
def howl_stone_side():
    # a frontal wolf head, ears up, eyes lit, a long muzzle with two fangs, cut into the slab: pale rim on the upper left, deep blue on the lower right, so it reads at 16 pixels
    img = howl_slab(131)
    ascii_stamp(img, 2, 2, [
        "h..........h",
        "hh........hh",
        "hmh......hmh",
        "hmmhhhhhhmmd",
        "hmmmmmmmmmmd",
        ".mmwmmmmwmmd",
        ".dmmmmmmmmd.",
        "..dmmhhmmd..",
        "...dmhhmd...",
        "...dmmmmd...",
        "...dwddwd...",
    ], GLYPH)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def howl_stone_top():
    # the moon ring of the howl stone: a pale ring, deep blue on its lower right, and a lit centre, on the same slab
    img = howl_slab(132)
    ascii_stamp(img, 3, 3, [
        "...hhhhhh...",
        "..hh....hh..",
        ".hh......hm.",
        "hh........mm",
        "h....hh....m",
        "h....hw....m",
        "h....hm....m",
        "hh........dm",
        ".hm......dm.",
        "..md....md..",
        "...ddmmdd...",
    ], GLYPH)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def howl_stone_bottom():
    # the underside of the howl stone: the same slab without a glyph
    return np.clip(howl_slab(133) + .5, 0, 255).astype(np.uint8)


@spec
def veinrock():
    # dark maroon rock with three veins of glowing blood: the glow is the full-bright overlay, the body keeps the vein's dark rim
    pal = K.ramp("#4c2430", "#14080e", "#a05460", 1.4)
    t = stone(171, 4, 2, [.12, .30, .32, .18, .08], first=1, fine=.2)
    img = render(np.clip(t, 1, 5), pal).astype(float)
    veins = [
        [(2, 3), (3, 3), (3, 4), (4, 5), (5, 5), (5, 6)],
        [(10, 1), (10, 2), (11, 3), (11, 4), (12, 4), (12, 5)],
        [(7, 11), (8, 11), (8, 12), (9, 13), (10, 13), (11, 14)],
    ]
    emit = []
    for v in veins:
        for i, (x, y) in enumerate(v):
            put(img, x, y, "#5a1222")
        for i in (1, 3, 4):
            x, y = v[i]
            put(img, x, y, "#97172a" if i != 3 else "#c72739")
            emit.append((x, y, K.h2c("#97172a" if i != 3 else "#c72739"), 170 if i != 3 else 254))
    EMIT["veinrock"] = emit
    return np.clip(img + .5, 0, 255).astype(np.uint8)


# ---- metal and mineral -------------------------------------------------------------------------------------------------------------------

@spec
def raw_silver_block():
    # raw silver: six pale grey blue lumps (lit upper left, shaded lower right, dark seams between them) with one glint each; raw_iron_block's craft
    pal = K.ramp("#8c98b0", "#10162a", "#eef4ff", 1.7)
    cells = [(3, 3), (11, 2), (7, 9), (14, 10), (2, 12)]
    tone = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            best = []
            for i, (cx, cy) in enumerate(cells):
                for ox in (-16, 0, 16):
                    for oy in (-16, 0, 16):
                        dx, dy = x - (cx + ox), y - (cy + oy)
                        best.append((dx * dx + dy * dy * 1.1, i, dx, dy))
            best.sort()
            gap = (best[1][0] ** .5) - (best[0][0] ** .5)
            lit = (-best[0][2] - best[0][3]) / 3.6  # upper left of the lump is lit, lower right in shade
            tone[y, x] = int(round(3 + lit))
            if gap < 1.4:
                tone[y, x] = 0 if gap < .9 else 1
    tone = np.clip(tone, 0, 5)
    img = render(tone, pal).astype(float)
    for (x, y) in [(2, 2), (10, 1), (6, 8), (13, 9), (1, 11)]:
        if tone[y, x] >= 3:
            put(img, x, y, pal[6])
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def gehenite_block():
    # gehenite: the ingot's violet metal in four bevelled plates, a crimson vein that runs across all four (like the ingot's) and one rivet in each plate
    pal = K.ramp("#563b6b", "#180e24", "#b9a0d4", 1.25)
    t = np.full((16, 16), 3, int)
    rng = np.random.default_rng(151)
    n = quant(noise(151, 3, 3, .3), [.18, .64, .18]) - 1
    t = t + n
    for (px, py) in [(0, 0), (8, 0), (0, 8), (8, 8)]:
        for i in range(8):
            t[py, px + i] = 5 if i else 5
            t[py + 7, px + i] = 1
            t[py + i, px] = 5
            t[py + i, px + 7] = 1
        t[py + 7, px] = 2
        t[py, px + 7] = 3
        t[py + 7, px + 7] = 0
        t[py, px] = 6
        # inner lip
        for i in range(1, 7):
            t[py + 1, px + i] = max(t[py + 1, px + i], 4) if i < 6 else t[py + 1, px + i]
    t = np.clip(t, 0, 6)
    img = render(t, pal).astype(float)
    # rivets
    for (px, py) in [(0, 0), (8, 0), (0, 8), (8, 8)]:
        put(img, px + 3, py + 3, pal[6])
        put(img, px + 4, py + 4, pal[1])
    # the vein: crimson, runs from the upper left plate to the lower right plate across the seams
    vein_pts = [(1, 5), (2, 5), (3, 6), (4, 6), (5, 7), (6, 8), (7, 9), (8, 9), (9, 10), (10, 10), (11, 11), (12, 12), (13, 12)]
    for i, (x, y) in enumerate(vein_pts):
        put(img, x, y, "#7a1830" if i % 4 else "#a02040")
    for (x, y) in [(4, 7), (10, 11)]:
        put(img, x, y, "#4a0c20")
    put(img, 6, 8, "#e04860")
    put(img, 12, 12, "#e04860")
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def bloodcoral_rock():
    # coral rock under the bricks' dusty rose: vanilla stone's calm strokes, a few darker pores, no saturated red
    pal = K.ramp("#8a4a4a", "#2a1214", "#d49a92", 1.4)
    t = stone(161, 3, 2, [.10, .28, .34, .20, .08], first=1, fine=.25)
    img = render(t, pal).astype(float)
    for (x, y) in [(3, 3), (4, 3), (10, 6), (7, 11), (8, 11)]:
        put(img, x, y, pal[0])
    for (x, y) in [(3, 2), (10, 5), (7, 10)]:
        put(img, x, y, pal[5])
    return np.clip(img + .5, 0, 255).astype(np.uint8)


def write_emit(out, name, emit):
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    g = np.zeros((16, 16, 4), np.uint8)
    gs = np.zeros((16, 16, 4), np.uint8)
    for x, y, col, e in emit:
        s[y, x, 3] = e
        g[y, x] = (*[int(round(v)) for v in col], 255)
        gs[y, x] = (120, 10, 0, e)
    Image.fromarray(s).save(out / f"{name}_s.png")
    Image.fromarray(g).save(out / f"{name}_glow.png")
    Image.fromarray(gs).save(out / f"{name}_glow_s.png")


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
    out.mkdir(parents=True, exist_ok=True)
    names = a or list(SPECS)
    for n in names:
        arr = SPECS[n]()
        Image.fromarray(arr).convert("RGB").save(out / f"{n}.png")
        if n in EMIT:
            write_emit(out, n, EMIT[n])
        print("wrote", n)


if __name__ == "__main__":
    main()
