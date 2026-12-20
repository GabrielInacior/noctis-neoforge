"""Round twelve, stone and plain stone faces (19/12/2026): the natural and carved stones that are not brick walls.

Vanilla's stone textures are calm: a body of two to four neighbouring tones with soft strokes that follow one direction (andesite and stone run
horizontally, deepslate in short layers, obsidian is almost one tone with a few arcs), a bevel only where the block is polished (polished_blackstone:
lit top row and left column, darker bottom row and right column), and ore or vein pixels in a few clusters, never evenly sprinkled.  This module draws
every face of the family on that craft: a wrapping anisotropic noise field ranked into tone shares (so strokes and clusters tile seamlessly), a
seven tone ramp from tex12_kit, and one motif per material (fluting, veins, gold clusters, a sheen, shaded lumps).

    python tools/tex12_stone.py [--out DIR] [name ...]

Round 12h (second pass after a critic): thirteen of these faces are redrawn on a plate engine instead of the noise field: wrapping Voronoi plates (`cells`,
`plates`, `seams`: a shaded lower and right edge per plate, optional lit upper left edge) for blackstone, deepslate and obsidian craft, sparse horizontal
`dashes` for stone craft, `trail` for veins that follow plate seams, `blob` and `grow` for compact shaded gold nuggets, `walk` for marble veins.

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
def spirestone():
    # spires are tall: the strokes run vertically, violet, one pale lavender stroke per tile
    pal = K.ramp("#5c4a76", "#221838", "#b09cd0", 1.1)
    t = stone(31, 2, 5, [.10, .26, .34, .20, .10], first=1, fine=.2)
    return render(t, pal)


# ---- veined and ore-bearing stones ---------------------------------------------------------------------------------------------------------

# ---- obsidian ---------------------------------------------------------------------------------------------------------------------------

EMIT = {}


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


# ---- round 12h: plates, dashes and trails (second pass after a critic found noise, wallpaper veins and weak bevels) ----------------------------------

def cells(seed, gx, gy, aniso=1.0, jit=.85):
    rng = np.random.default_rng(seed)
    pts = []
    for j in range(gy):
        for i in range(gx):
            pts.append(((i + .5 + (rng.random() - .5) * jit) * 16 / gx, (j + .5 + (rng.random() - .5) * jit) * 16 / gy))
    ids = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            best, bi = 1e9, 0
            for k, (px, py) in enumerate(pts):
                dx = (x + .5 - px + 8) % 16 - 8
                dy = (y + .5 - py + 8) % 16 - 8
                d = (dx / aniso) ** 2 + dy * dy
                if d < best:
                    best, bi = d, k
            ids[y, x] = bi
    return ids

def plate_tones(ids, levels, seed):
    rng = np.random.default_rng(seed)
    n = ids.max() + 1
    ct = [levels[int(rng.integers(len(levels)))] for _ in range(n)]
    nb = [set() for _ in range(n)]
    for y in range(16):
        for x in range(16):
            for (dx, dy) in ((1, 0), (0, 1)):
                a, b = ids[y, x], ids[(y + dy) % 16, (x + dx) % 16]
                if a != b:
                    nb[a].add(b); nb[b].add(a)
    for _ in range(4):
        for k in range(n):
            if any(ct[o] == ct[k] for o in nb[k]) and len(levels) > 1:
                ct[k] = levels[int(rng.integers(len(levels)))]
    return np.array(ct)

def seams(ids):
    up = ids != np.roll(ids, 1, 0); lf = ids != np.roll(ids, 1, 1)
    dn = ids != np.roll(ids, -1, 0); rt = ids != np.roll(ids, -1, 1)
    return (up | lf), (dn | rt)

def plates(seed, gx, gy, aniso, levels, lit=0, shade=1, jit=.85):
    ids = cells(seed, gx, gy, aniso, jit)
    ct = plate_tones(ids, levels, seed + 1)
    t = ct[ids].copy()
    l, s = seams(ids)
    t = t + lit * (l & ~s) - shade * s
    return t, ids

def dashes(t, seed, n_up, n_dn, lo=2, hi=4, up=1, dn=1):
    rng = np.random.default_rng(seed)
    t = t.copy(); taken = np.zeros((16, 16), bool)
    for amount, n in ((up, n_up), (-dn, n_dn)):
        k = 0; guard = 0
        while k < n and guard < 600:
            guard += 1
            x, y, ln = int(rng.integers(16)), int(rng.integers(16)), int(rng.integers(lo, hi + 1))
            cs = [((x + i) % 16, y) for i in range(ln)]
            ring = {((cx + dx) % 16, (y + dy) % 16) for (cx, _) in cs for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
            if any(taken[yy, xx] for (xx, yy) in ring): continue
            for (cx, cy) in cs:
                t[cy, cx] += amount; taken[cy, cx] = True
            k += 1
    return t


def H(*a):
    return [K.h2c(x) for x in a]


def trail(mask, seed, n, start=None):
    """A connected run of n pixels along mask (a seam), 8-neighbour steps, no immediate backtracking."""
    rng = np.random.default_rng(seed)
    mask = mask.copy(); mask[:2, :] = False; mask[14:, :] = False; mask[:, :2] = False; mask[:, 14:] = False
    pts = [(x, y) for y in range(16) for x in range(16) if mask[y, x]]
    x, y = start or pts[int(rng.integers(len(pts)))]
    out = [(x, y)]
    guard = 0
    while len(out) < n and guard < 200:
        guard += 1
        c = [((x + dx) % 16, (y + dy) % 16) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and mask[(y + dy) % 16, (x + dx) % 16] and ((x + dx) % 16, (y + dy) % 16) not in out]
        # prefer orthogonal steps (reads as a line, not a diagonal dust)
        o = [p for p in c if abs(p[0] - x) + abs(p[1] - y) == 1 or abs(((p[0] - x + 8) % 16) - 8) + abs(((p[1] - y + 8) % 16) - 8) == 1]
        c = o or c
        if not c: break
        x, y = c[int(rng.integers(len(c)))]
        out.append((x, y))
    return out


def blob(img, pts, c):
    s = set((x % 16, y % 16) for (x, y) in pts)
    for (x, y) in s:
        ul = ((x - 1) % 16, y) not in s or (x, (y - 1) % 16) not in s
        dr = ((x + 1) % 16, y) not in s or (x, (y + 1) % 16) not in s
        put(img, x, y, c["h"] if ul and not dr else c["d"] if dr and not ul else c["m"])
    for (x, y) in s:
        for (dx, dy) in ((1, 0), (0, 1), (1, 1)):
            q = ((x + dx) % 16, (y + dy) % 16)
            if q not in s: put(img, q[0], q[1], c["s"])


def grow(seed, cx, cy, n, wide=True):
    rng = np.random.default_rng(seed)
    s = [(cx, cy)]
    while len(s) < n:
        cand = {(x + dx, y + dy) for (x, y) in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(s)
        sc = sorted(cand, key=lambda p: ((p[0] - cx) / 1.3) ** 2 + (p[1] - cy) ** 2 + rng.random() * 2.6)
        s.append(sc[0])
    return s


def walk(seed, x, y, n, bias=(1, 1)):
    rng = np.random.default_rng(seed)
    pts = [(x, y)]
    while len(pts) < n:
        dx, dy = [(1, 0), (0, 1), (1, 1), (1, 0), (0, 1)][int(rng.integers(5))]
        dx *= bias[0]; dy *= bias[1]
        x += dx; y += dy
        if not (1 <= x <= 14 and 1 <= y <= 14): break
        pts.append((x, y))
    return pts


PALC = ("#4c473d", "#6a6455", "#847d6b", "#9b9482", "#b1aa97", "#c9c2ae")


@spec
def salon_stone():
    pal = H("#4e4a5c", "#6e6a7e", "#84808f", "#9894a4", "#aeaabb", "#c8c4d2")
    t = np.full((16, 16), 2, int)
    t = dashes(t, 12, 7, 5, lo=2, hi=4)
    return render(t, pal)


@spec
def nightstone():
    pal = H("#0e0e18", "#191926", "#242436", "#303046", "#42425c", "#5a5a7a")
    t, ids = plates(21, 4, 4, 1.2, [2, 3, 3, 4], lit=0, shade=1)
    return render(np.clip(t, 0, 5), pal)


@spec
def polished_nightstone():
    pal = H("#12121e", "#1e1e2e", "#2c2c40", "#3a3a52", "#4c4c68", "#6a6a8c")
    rng = np.random.default_rng(22)
    f = rng.random((16,16))
    t = np.where(f < .22, 2, np.where(f > .78, 4, 3))
    t = bevel(t, lit=1, shade=2)
    return render(np.clip(t, 0, 5), pal)


@spec
def abyssal_slate_top():
    pal = H("#12101a", "#1f1c28", "#2b2835", "#393542", "#4a4658", "#625d72")
    t, ids = plates(41, 3, 7, 2.2, [2, 3, 3, 4], lit=0, shade=1)
    return render(np.clip(t, 0, 5), pal)


@spec
def hemomancy_stone():
    pal = H("#1a0f1e", "#2a1830", "#3a2442", "#4c3256", "#624068", "#7c5686")
    t, ids = plates(51, 4, 4, 1.3, [2, 3, 3, 3, 4], shade=1)
    img = render(np.clip(t, 0, 5), pal).astype(float)
    l, s = seams(ids)
    for k, (seed, n) in enumerate([(3, 6), (14, 6)]):
        tr = trail(s, seed, n)
        for i, (x, y) in enumerate(tr):
            put(img, x, y, "#5a1022" if i % 3 else "#8e1a34")
    return np.clip(img + .5, 0, 255).astype(np.uint8)

def blob(img, pts, c):
    s = set((x % 16, y % 16) for (x, y) in pts)
    for (x, y) in s:
        ul = ((x - 1) % 16, y) not in s or (x, (y - 1) % 16) not in s
        dr = ((x + 1) % 16, y) not in s or (x, (y + 1) % 16) not in s
        put(img, x, y, c["h"] if ul and not dr else c["d"] if dr and not ul else c["m"])
    for (x, y) in s:
        for (dx, dy) in ((1, 0), (0, 1), (1, 1)):
            q = ((x + dx) % 16, (y + dy) % 16)
            if q not in s: put(img, q[0], q[1], c["s"])

def grow(seed, cx, cy, n, wide=True):
    rng = np.random.default_rng(seed)
    s = [(cx, cy)]
    while len(s) < n:
        cand = {(x + dx, y + dy) for (x, y) in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(s)
        sc = sorted(cand, key=lambda p: ((p[0] - cx) / 1.3) ** 2 + (p[1] - cy) ** 2 + rng.random() * 2.6)
        s.append(sc[0])
    return s


@spec
def gilded_nightstone():
    pal = H("#0a0a14", "#14141f", "#1e1e2e", "#2a2a3e", "#3a3a54", "#4e4e6e")
    t, ids = plates(61, 4, 4, 1.2, [1, 2, 2, 3], shade=1)
    img = render(np.clip(t, 0, 5), pal).astype(float)
    g = dict(h="#ffe27a", m="#e0a82c", d="#946414", s="#2a1c0a")
    l, sm = seams(ids)
    for (seed, cx, cy, n) in [(3, 4, 10, 10), (4, 12, 3, 6)]:
        blob(img, grow(seed, cx, cy, n), g)
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def profane_obsidian():
    pal = H("#050309", "#0b0613", "#150c26", "#21133f", "#33205f", "#4a3088")
    t, ids = plates(71, 4, 4, 1.0, [0, 0, 1, 1, 1], lit=2, shade=0)
    t = t.copy()
    l, s = seams(ids)
    img = render(np.clip(t, 0, 5), pal).astype(float)
    glow = []
    for (seed, n, start) in [(5, 12, None)]:
        tr = trail(s, seed, n)
        for i, (x, y) in enumerate(tr):
            put(img, x, y, "#7a1228")
        for i in (3, 6, 8):
            if i < len(tr):
                x, y = tr[i]; cc = "#c72739" if i == 6 else "#97172a"
                put(img, x, y, cc); glow.append((x, y, K.h2c(cc), 254 if i == 6 else 170))
    EMIT["profane_obsidian"] = glow
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def veinrock():
    pal = H("#140a0e", "#22121a", "#33202a", "#462c36", "#5e3c48", "#7c5260")
    t, ids = plates(171, 6, 4, .5, [2, 3, 3, 4], shade=1)
    img = render(np.clip(t, 0, 5), pal).astype(float)
    l, s = seams(ids)
    emit = []
    for (seed, n) in [(4, 12)]:
        tr = trail(s, seed, n)
        for i, (x, y) in enumerate(tr):
            c = "#d8303f" if i % 4 == 2 else "#97172a"
            put(img, x, y, c); emit.append((x, y, K.h2c(c), 254 if i % 4 == 2 else 170))
    EMIT["veinrock"] = emit
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def decor_marble():
    pal = H("#a49b87", "#bbb29e", "#d0c8b5", "#ded7c5", "#eae4d5", "#f7f2e7")
    n = noise(91, 6, 5, .12)
    t = quant(n, [.22, .56, .22]) + 2
    t = np.clip(t, 2, 4)
    t[0, :] = 5; t[:, 0] = 5
    t[15, :] = 1; t[:, 15] = 1
    t[0, 15] = t[15, 0] = 3
    img = render(t, pal).astype(float)
    # one long soft vein climbing from the lower left to the upper right in runs of two and three pixels, a ghost pixel under some runs, a few darker accents
    x, y = 1, 12
    rng = np.random.default_rng(3)
    i = 0
    while x < 15 and y > 1:
        run = int(rng.integers(2, 4))
        for k in range(run):
            if x >= 15: break
            put(img, x, y, pal[0] if i % 7 == 4 else pal[1])
            if k == 0 and i % 2 == 0: put(img, x, y + 1, pal[2])
            x += 1; i += 1
        y -= 1 if rng.random() < .75 else 2
        if x > 12 and y < 4: break
    for (x, y) in [(4, 4), (5, 4), (10, 10), (11, 10), (12, 11)]:
        put(img, x, y, pal[2])
    return np.clip(img + .5, 0, 255).astype(np.uint8)

PALC = ("#4c473d", "#6a6455", "#847d6b", "#9b9482", "#b1aa97", "#c9c2ae")


@spec
def crypt_column():
    pal = H(*PALC)
    t = np.zeros((16, 16), int)
    prof = [5, 4, 4, 3, 3, 3, 2, 1]
    for x in range(16): t[:, x] = prof[x % 8]
    # weathering: vertical grains of one tone down, a couple of stains, one chip
    rng = np.random.default_rng(4)
    for (x, y, n) in [(2, 3, 3), (5, 9, 4), (10, 2, 3), (13, 10, 4), (3, 13, 2)]:
        for i in range(n): t[(y + i) % 16, x] = max(0, t[(y + i) % 16, x] - 1)
    for (x, y, n) in [(4, 5, 2), (11, 12, 2), (9, 7, 2)]:
        for i in range(n): t[(y + i) % 16, x] = min(5, t[(y + i) % 16, x] + 1)
    t[7:9, 12] = 1
    t[0, :] = np.minimum(5, t[0, :] + 1)
    t[15, :] = np.maximum(0, t[15, :] - 1)
    return render(t, pal)


@spec
def crypt_column_break():
    pal = H(*PALC)
    t = np.zeros((16, 16), int)
    prof = [5, 4, 4, 3, 3, 3, 2, 1]
    for x in range(16): t[:, x] = prof[x % 8]
    edge = [7, 7, 8, 8, 8, 7, 7, 8, 8, 9, 8, 8, 7, 7, 8, 8]
    rough, ids = plates(121, 4, 4, 1.4, [1, 2, 2, 3], lit=1, shade=1)
    for x in range(16):
        e = edge[x]
        for y in range(16):
            if y < e - 1:
                pass
            elif y == e - 1:
                t[y, x] = 0
            elif y == e:
                t[y, x] = 4
            else:
                t[y, x] = rough[y, x]
    t[:2, :] = t[:2, :]
    return render(np.clip(t, 0, 5), pal)


@spec
def gehenite_block():
    pal = H("#1b1632", "#30234a", "#3e2d5f", "#5a3f7f", "#76559c", "#946eb4", "#c4a0f0")
    rng = np.random.default_rng(151)
    n = quant(noise(151, 3, 3, .3), [.16, .68, .16]) - 1
    t = np.full((16, 16), 3, int) + n
    for (px, py) in [(0, 0), (8, 0), (0, 8), (8, 8)]:
        for i in range(8):
            t[py, px + i] = 5; t[py + 7, px + i] = 1
            t[py + i, px] = 5; t[py + i, px + 7] = 1
        t[py + 7, px] = 2; t[py, px + 7] = 3; t[py + 7, px + 7] = 0; t[py, px] = 6
        for i in range(1, 6): t[py + 1, px + i] = max(t[py + 1, px + i], 4)
    img = render(np.clip(t, 0, 6), pal).astype(float)
    # no rivets: four clean plates; two of them carry one short crimson crack of their own, one a lit glint, none runs into its neighbour
    cracks = [
        [(10, 3), (10, 4), (11, 4), (11, 5), (12, 5)],
        [(3, 11), (4, 11), (4, 12), (5, 12)],
    ]
    for pts in cracks:
        for i, (x, y) in enumerate(pts):
            put(img, x, y, "#7a1830" if i % 2 == 0 else "#b03040")
    put(img, 3, 3, pal[6]); put(img, 4, 3, pal[5]); put(img, 3, 4, pal[5])
    put(img, 12, 12, pal[6]); put(img, 12, 13, pal[5])
    return np.clip(img + .5, 0, 255).astype(np.uint8)


@spec
def bloodcoral_rock():
    pal = H("#3a1c1e", "#5e3032", "#7c4444", "#96575a", "#b06c6c", "#cc8a84", "#e4b0a4")
    # coral rock: a calm rose body of soft horizontal strokes with polyps, small pits ringed by a lit rim and a shaded lower lip, at different places and sizes
    t = np.full((16, 16), 3, int)
    t = quant(noise(161, 4, 2, .2), [.25, .5, .25]) + 2
    img = render(np.clip(t, 0, 6), pal).astype(float)
    for (x, y) in [(3, 3), (11, 2), (7, 8), (13, 12), (2, 12)]:
        for (dx, dy) in ((0, -1), (-1, 0)):
            put(img, x + dx, y + dy, pal[5])
        for (dx, dy) in ((1, 0), (0, 1)):
            put(img, x + dx, y + dy, pal[2])
        put(img, x, y, pal[0])
    for (x, y) in [(8, 1), (5, 13), (14, 7)]:
        put(img, x, y, pal[1]); put(img, x - 1, y - 1, pal[5]) if False else None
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
