"""Redesigned base art for faces that tiled as wallpaper (pass 3 of the block texture work, 16/12/2026).

The old faces repeated one loud motif in every tile (a gold lattice, rune bands, a face grid). Here they are built the way
vanilla builds masonry and organic material: calm and clean first (3 to 5 tones, coherent strokes, light from the top left,
one mortar tone, no lone speckles), the faction accent second and sparse (one inlaid brick, one rune stone, a streak of moss),
placed asymmetrically and different for every faction. Brick layouts differ per faction so that two walls never share a grid.

    python tools/masonry.py [--out DIR]       writes the faces (default: the block texture folder)

Run it after every generator and before tools/density.py (generate.py does). The faces listed in REDESIGNED are skipped by the
density pass: they are already finished art. The untouched originals stay in tools/density_base for the BEFORE column of the
review sheets. Deterministic (seed = CRC32 of the name).
"""
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean import _kernel, _quantise, _smooth, despeckle  # noqa: E402
from density import BLOCK, S, lum, roll, shade, split_ore  # noqa: E402


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def tone(col, k, floor=5.0, frac=0.085, cap=11.0):
    """Colour k ramp steps away from col (hue kept)."""
    L = float(lum(np.asarray(col, float)))
    u = float(np.clip(L * frac, floor, cap))
    return shade(np.asarray(col, float)[None], np.array([k * u]))[0]


# ---------------------------------------------------------------------------------------------------------------- bricks
def soften(mortar, body, limit=40.0):
    """Vanilla mortar sits at most about 40 luminance below the brick body (a loud mortar grid reads as wallpaper)."""
    m, b = np.asarray(mortar, float), np.asarray(body, float)
    d = float(lum(b) - lum(m))
    return m if abs(d) <= limit else b + (m - b) * (limit / abs(d))


# layout: list of rows (height, [x positions of the vertical joints]); the last pixel row of every row is mortar
LAYOUTS = {
    "a": [(5, [2, 10]), (6, [6, 13]), (5, [0, 8])],
    "b": [(6, [4, 12]), (5, [0, 9]), (5, [6, 14])],
    "c": [(5, [0, 7]), (5, [3, 11]), (6, [9, 15])],
    "d": [(4, [5, 11]), (4, [1, 8, 13]), (4, [4, 10]), (4, [0, 7, 14])],
    "e": [(8, [3, 11]), (8, [7, 15])],
    "f": [(5, [9]), (6, [3, 12]), (5, [6])],
    "g": [(8, [0, 9]), (8, [4, 12])],  # court ashlar: two courses of large blocks
}


def build_bricks(name, pal, layout, accent=None, chips=0.18, streak="h", scales=False, soft=0.0):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    pal = dict(pal, mortar=soften(pal["mortar"], pal["body"]))
    if soft:  # a quieter accent: every colour but the body and mortar is pulled toward the body (the repetition rule reads a loud inlay as a stamp)
        for key in list(pal):
            if key not in ("body", "mortar"):
                pal[key] = np.asarray(pal["body"], float) + (np.asarray(pal[key], float) - np.asarray(pal["body"], float)) * (1.0 - soft)
    img = np.tile(pal["mortar"], (S, S, 1)).astype(float)
    k = np.zeros((S, S), int)
    body = np.zeros((S, S), bool)
    bricks = []
    y = 0
    for h, cuts in layout:
        cuts = sorted(cuts)
        for i, x0 in enumerate(cuts):
            x1 = cuts[(i + 1) % len(cuts)] + (S if i + 1 == len(cuts) else 0)
            ys = list(range(y, y + h - 1))  # last row is mortar
            xs = [(x % S) for x in range(x0 + 1, x1)]  # first column is mortar
            bricks.append(dict(xs=xs, ys=ys, off=int(rng.choice([-1, 0, 0, 1])), id=len(bricks)))
        y += h
    # per brick: stroke field, light top-left, dark bottom-right
    f = _smooth(rng.normal(size=(S, S)), _kernel(streak)) + 0.5 * _smooth(rng.normal(size=(S, S)), _kernel("blob"))
    q = _quantise(f, 0.20, 0.0)
    for b in bricks:
        for j, yy in enumerate(b["ys"]):
            for i, xx in enumerate(b["xs"]):
                kk = q[yy, xx] + b["off"]
                if j == 0:
                    kk += 1
                if j == len(b["ys"]) - 1:
                    kk -= 1
                if i == 0 and len(b["ys"]) > 2:
                    kk += 1
                if i == len(b["xs"]) - 1:
                    kk -= 1
                k[yy, xx] = int(np.clip(kk, -2, 2))
                body[yy, xx] = True
    # chips: a lone brick corner gives way to mortar, never as a single speckle (2 px)
    for b in bricks:
        if rng.random() < chips:
            corner = rng.choice(4)
            yy = b["ys"][0] if corner < 2 else b["ys"][-1]
            xs = b["xs"]
            xx = xs[0] if corner % 2 == 0 else xs[-1]
            dx = 1 if corner % 2 == 0 else -1
            for ddy, ddx in ((0, 0), (0, dx)):
                body[yy, (xx + ddx) % S] = False
    if scales:  # roof tiles: both lower corners of every tile are rounded off
        for b in bricks:
            for xx in (b["xs"][0], b["xs"][-1]):
                body[b["ys"][-1], xx] = False
    k = despeckle(k, body, np.zeros((S, S), bool))
    for b in bricks:
        for yy in b["ys"]:
            for xx in b["xs"]:
                if body[yy, xx]:
                    img[yy, xx] = tone(pal["body"], k[yy, xx])
    # a darker mortar shadow row under each course reads as depth
    for yy in range(S):
        for xx in range(S):
            if not body[yy, xx] and body[(yy - 1) % S, xx]:
                img[yy, xx] = tone(pal["mortar"], -0.6, 3, 0.12, 8)
    if accent:
        accent(img, bricks, body, rng, pal)
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def paint(img, pts, col):
    for (yy, xx) in pts:
        img[yy % S, xx % S] = col


def pick(bricks, rng, n=1, min_w=4):
    cand = [b for b in bricks if len(b["xs"]) >= min_w]
    idx = rng.permutation(len(cand))[:n]
    return [cand[i] for i in idx]


def frame(img, b, col, inset=1):
    ys, xs = b["ys"], b["xs"]
    for yy in ys[inset:len(ys) - inset] if len(ys) > 2 * inset else ys:
        pass
    pts = []
    y0, y1, x0, x1 = ys[inset], ys[-1 - inset] if len(ys) > 2 * inset else ys[-1], xs[inset], xs[-1 - inset]
    for xx in range(x0, x1 + 1):
        pts += [(y0, xx), (y1, xx)]
    for yy in range(y0, y1 + 1):
        pts += [(yy, x0), (yy, x1)]
    paint(img, pts, col)


# ---- accents: sparse, asymmetric, faction specific -------------------------------------------------------------------
def acc_dawn(img, bricks, body, rng, pal):
    b = pick(bricks, rng, 1, 6)[0]
    frame(img, b, pal["gold"], 1)  # one inlaid brick: a gold frame with a pale centre
    ys, xs = b["ys"], b["xs"]
    img[ys[len(ys) // 2] % S, xs[len(xs) // 2] % S] = pal["gold_hi"]
    for c in pick([x for x in bricks if x is not b], rng, 1, 5):  # one small gold fleck (2 px stroke)
        yy = c["ys"][rng.integers(len(c["ys"]))]
        xx = c["xs"][rng.integers(len(c["xs"]) - 1)]
        paint(img, [(yy, xx), (yy, xx + 1)], tone(pal["gold"], -0.5))


def acc_bjorn(img, bricks, body, rng, pal):
    b = pick(bricks, rng, 1, 6)[0]  # the rune stone: darker, one blue glyph
    for yy in b["ys"]:
        for xx in b["xs"]:
            img[yy % S, xx % S] = tone(img[yy % S, xx % S], -1.3)
    ys, xs = b["ys"], b["xs"]
    cy, cx = ys[len(ys) // 2], xs[len(xs) // 2]
    paint(img, [(cy - 1, cx), (cy, cx), (cy + 1, cx), (cy - 1, cx + 1), (cy, cx - 1)][: 5 if len(ys) >= 4 else 3], pal["rune"])
    for c in pick([x for x in bricks if x is not b], rng, 1, 5):  # weathered blue-green patina along a brick's lower edge
        yy = c["ys"][-1]
        xx0 = c["xs"][rng.integers(max(1, len(c["xs"]) - 3))]
        paint(img, [(yy, xx0), (yy, xx0 + 1), (yy, xx0 + 2), (yy - 1, xx0 + 1)], pal["patina"])


def acc_inlay(colkey, hikey, kind="gem"):
    def f(img, bricks, body, rng, pal):
        b = pick(bricks, rng, 1, 5)[0]
        ys, xs = b["ys"], b["xs"]
        cy, cx = ys[len(ys) // 2], xs[len(xs) // 2]
        if kind == "gem":
            frame(img, b, pal[colkey], 1)
            img[cy % S, cx % S] = pal[hikey]
        elif kind == "band":
            for xx in xs[1:-1]:
                img[cy % S, xx] = pal[colkey]
            img[cy % S, xs[len(xs) // 2]] = pal[hikey]
        elif kind == "star":
            paint(img, [(cy, cx), (cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)], pal[colkey])
            img[cy % S, cx % S] = pal[hikey]
    return f


def acc_streak(colkey, hikey, n=2, length=4, drip=True):
    """A stain or growth along a brick: a short coherent stroke with a lighter tip."""
    def f(img, bricks, body, rng, pal):
        for c in pick(bricks, rng, n, 5):
            yy = c["ys"][0] if not drip else c["ys"][1]
            xx0 = c["xs"][rng.integers(max(1, len(c["xs"]) - length))]
            for i in range(length):
                paint(img, [(yy, xx0 + i)], pal[colkey])
            paint(img, [(yy + 1, xx0 + 1), (yy + 1, xx0 + 2)], pal[colkey])
            img[(yy) % S, (xx0 + length - 1) % S] = pal[hikey]
    return f


def acc_crack(colkey, hikey):
    def f(img, bricks, body, rng, pal):
        b = pick(bricks, rng, 1, 5)[0]
        y, x = b["ys"][0], b["xs"][0]
        pts = []
        for i in range(6):
            pts.append((y + i // 2, x + i))
        paint(img, pts, pal[colkey])
        paint(img, [pts[2], pts[4]], pal[hikey])
    return f


def acc_combo(*fs):
    def f(img, bricks, body, rng, pal):
        for g in fs:
            g(img, bricks, body, rng, pal)
    return f


FACTIONS = {
    "dawn_bricks": dict(layout="a", pal=dict(body="#ebe2cc", mortar="#a89c86", gold="#e8b93a", gold_hi="#fff0b0"), acc=acc_dawn),
    "bjorn_bricks": dict(layout="b", pal=dict(body="#767c85", mortar="#33373d", rune="#2d6cc0", patina="#5f9a8c"), acc=acc_bjorn),
    "arcanum_bricks": dict(layout="c", pal=dict(body="#e2d6b6", mortar="#8c8672", teal="#1c6f6b", teal_hi="#64d2c4"),
                           acc=acc_inlay("teal", "teal_hi", "gem")),
    "bloodmaw_bricks": dict(layout="d", pal=dict(body="#6f5e52", mortar="#23181b", bone="#eee0c3", rust="#994019", rust_hi="#c8612a"),
                            acc=acc_combo(acc_streak("rust", "rust_hi", 1, 3), acc_inlay("bone", "bone", "band"))),
    "draugr_bricks": dict(layout="e", pal=dict(body="#4b4950", mortar="#1c1a21", blood="#6b221d", blood_hi="#a03a30", bone="#dca896"),
                          acc=acc_streak("blood", "blood_hi", 1, 4)),
    "frost_bricks": dict(layout="f", pal=dict(body="#4a5b75", mortar="#1e2131", rime="#b4c6e0", rime_hi="#dce8f8"),
                         acc=acc_streak("rime", "rime_hi", 1, 5, drip=False)),
    "gunwarden_bricks": dict(layout="a", pal=dict(body="#6e6259", mortar="#2a1f1d", brass="#b8812e", brass_hi="#f0cf8c"),
                             acc=acc_inlay("brass", "brass_hi", "band")),
    "lilin_bricks": dict(layout="b", pal=dict(body="#4f4668", mortar="#1c1429", vio="#5a2aa0", vio_hi="#a864f4"),
                         acc=acc_crack("vio", "vio_hi")),
    "moonhowl_bricks": dict(layout="c", pal=dict(body="#565a78", mortar="#222336", glint="#aab6e8", glint_hi="#f0f4ff"),
                            acc=acc_inlay("glint", "glint_hi", "star")),
    "nightblade_bricks": dict(layout="a", pal=dict(body="#35343d", mortar="#17161d", red="#a8182a", red_hi="#e04858"),
                              acc=acc_inlay("red", "red_hi", "band")),
    "strigoi_bricks": dict(layout="f", pal=dict(body="#55534e", mortar="#1d1b1f", moss="#53712e", moss_hi="#9ab66e"),
                           acc=acc_streak("moss", "moss_hi", 2, 4, drip=False)),
    "thornhide_bricks": dict(layout="e", pal=dict(body="#6c5b4b", mortar="#231a1b", vine="#4f9a2e", vine_hi="#9ac870"),
                             acc=acc_streak("vine", "vine_hi", 1, 5)),
    "vesper_bricks": dict(layout="f", pal=dict(body="#6a5f61", mortar="#1c1319", wine="#7e1226", wine_hi="#d03a4e"),
                          acc=acc_inlay("wine", "wine_hi", "gem")),
}


# ---------------------------------------------------------------------------------------------------------------- organic
# Lumps and facets are drawn the way vanilla draws netherrack, raw iron and shroomlight: one flat body tone per piece, a light
# cap on the top-left, a shaded bottom-right, a thin dark crease between pieces, 4 to 6 close tones, no stripes.
def tdist(a, b):
    d = np.abs(a - b)
    return np.minimum(d, S - d)


def poisson(rng, radii, gap=1.05, tries=4000):
    """Dart throwing on the torus: pieces of the given radii that do not overlap (centre distance >= gap * (ri + rj))."""
    pts = []
    rs = []
    for r in radii:
        for _ in range(tries):
            c = rng.uniform(0, S, 2)
            if all(np.hypot(tdist(c[0], q[0]), tdist(c[1], q[1])) >= gap * (r + rr) for q, rr in zip(pts, rs)):
                pts.append(c)
                rs.append(r)
                break
    return np.array(pts), np.array(rs)


def cell_map(pts, rs, mode="mult", sy=1.0, sx=1.0):
    """Id of the owning piece, distances to the nearest and second nearest piece, and the offset to the own centre in radii."""
    n = len(pts)
    ids = np.zeros((S, S), int)
    d1 = np.zeros((S, S))
    d2 = np.zeros((S, S))
    oy = np.zeros((S, S))
    ox = np.zeros((S, S))
    for y in range(S):
        for x in range(S):
            dy = ((y - pts[:, 0] + S / 2) % S) - S / 2
            dx = ((x - pts[:, 1] + S / 2) % S) - S / 2
            h = np.hypot(dy * sy, dx * sx)
            d = h / rs if mode == "mult" else (h - rs if mode == "add" else h)
            o = np.argsort(d)
            i = o[0]
            ids[y, x], d1[y, x], d2[y, x] = i, d[i], d[o[1]]
            oy[y, x], ox[y, x] = dy[i] / rs[i], dx[i] / rs[i]
    return ids, d1, d2, oy, ox


def draw_pieces(rng, ramp, pts, rs, mode, sy, sx, base_levels, crease=0.2, cap=0.5, extra=None, crease_level=0):
    """Levels (indices into ramp) for every pixel: body tone per piece, lit cap, shaded rim, crease."""
    ids, d1, d2, oy, ox = cell_map(pts, rs, mode, sy, sx)
    base = rng.choice(base_levels, size=len(pts))
    k = np.zeros((S, S), int)
    top = len(ramp) - 1
    for y in range(S):
        for x in range(S):
            lit = -(oy[y, x] + ox[y, x]) / 1.4
            kk = base[ids[y, x]] + (1 if lit > cap else -1 if lit < -cap else 0)
            if d2[y, x] - d1[y, x] < crease:
                kk = crease_level
            k[y, x] = int(np.clip(kk, 0, top))
    if extra:
        k = extra(k, ids, base)
    k = despeckle(k, np.ones((S, S), bool), np.zeros((S, S), bool))
    return k, ids, base


def to_img(k, ramp):
    return np.array([[ramp[k[y, x]] for x in range(S)] for y in range(S)])


def rim_pieces(rng, pts, sy, sx, levels, top, dark_rim=True):
    """Flat piece tones (neighbours always differ) with a lit top/left rim row and an optional shaded bottom/right rim row."""
    ids, _, _, _, _ = cell_map(pts, np.ones(len(pts)), "plain", sy, sx)
    adj = {i: set() for i in range(len(pts))}
    for y in range(S):
        for x in range(S):
            for dy, dx in ((1, 0), (0, 1)):
                a, b = ids[y, x], ids[(y + dy) % S, (x + dx) % S]
                if a != b:
                    adj[a].add(b)
                    adj[b].add(a)
    base = {}
    for i in rng.permutation(len(pts)):
        used = {base[j] for j in adj[i] if j in base}
        opts = [v for v in levels if v not in used] or list(levels)
        base[i] = int(rng.choice(opts))
    k = np.zeros((S, S), int)
    for y in range(S):
        for x in range(S):
            i = ids[y, x]
            kk = base[i]
            if ids[(y - 1) % S, x] != i or ids[y, (x - 1) % S] != i:
                kk += 1
            if dark_rim and (ids[(y + 1) % S, x] != i or ids[y, (x + 1) % S] != i):
                kk -= 1
            k[y, x] = int(np.clip(kk, 0, top))
    return despeckle(k, np.ones((S, S), bool), np.zeros((S, S), bool)), ids


def flesh(name):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    ramp = [hexrgb(c) for c in ("#3c0a16", "#5e1020", "#7e1a2a", "#9a2636", "#b53a46", "#cd5a62")]
    pts, rs = poisson(rng, [2.5] * 5 + [2.2] * 9 + [2.0] * 8)
    k, ids, base = draw_pieces(rng, ramp, pts, rs, "mult", 1.0, 0.85, [2, 3, 3, 3, 4], crease=0.20, cap=0.45)
    img = to_img(k, ramp)
    # one pale fat dot, soft, on the brightest lumps (never a regular grid of marks)
    cand = np.argwhere(k >= 4)
    for j in rng.permutation(len(cand))[:1]:
        y, x = cand[j]
        paint(img, [(y, x), (y, x + 1)], hexrgb("#c9787a"))
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def sinew(name):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    ramp = [hexrgb(c) for c in ("#36060f", "#560b17", "#771321", "#961e2c", "#b42f3c", "#c8444e")]
    pts = np.array([(2, 3), (1, 10), (3, 14), (7, 6), (8, 12), (6, 1), (12, 4), (13, 9), (11, 14), (15, 7)], float)
    k, ids = rim_pieces(rng, pts, 0.4, 1.0, [2, 3, 3, 4], 5)
    img = to_img(k, ramp)
    # one thin pale tendon, low contrast, short, a little crooked
    for i in range(6):
        xx = 5 + (1 if i > 2 else 0)
        img[(9 + i) % S, xx] = hexrgb("#b39283")
        img[(9 + i) % S, xx + 1] = tone(img[(9 + i) % S, xx + 1], -1.0)
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def ember_crystal(name):
    """Seven angular shards of unequal size and direction (like amethyst's clusters, but clean): each has a lit upper left half and a shaded lower right half."""
    ramp = [hexrgb(c) for c in ("#4a1004", "#8a2a06", "#c85a10", "#f08a20", "#ffc050", "#fff4b0")]
    # (y, x, reach, angle in degrees, stretch): hand placed, different sizes and directions, nothing on a lattice
    seeds = [(3, 3, 5.0, 35, 1.9), (2, 11, 3.2, 120, 1.6), (6, 15, 3.6, 70, 1.8), (10, 6, 5.2, 160, 1.7),
             (12, 13, 4.0, 20, 1.5), (15, 1, 2.6, 100, 1.4), (8, 10, 2.4, 140, 1.3)]
    ids = np.zeros((S, S), int)
    lit = np.zeros((S, S))
    for y in range(S):
        for x in range(S):
            best, bd, bl = 0, 1e9, 0
            for i, (sy, sx, r, ang, st) in enumerate(seeds):
                dy = ((y - sy + S / 2) % S) - S / 2
                dx = ((x - sx + S / 2) % S) - S / 2
                t = np.radians(ang)
                u = dx * np.cos(t) + dy * np.sin(t)
                v = -dx * np.sin(t) + dy * np.cos(t)
                d = np.hypot(u / st, v * 1.0) / r
                if d < bd:
                    best, bd, bl = i, d, -(dy + dx) / (1.4 * r * st)
            ids[y, x], lit[y, x] = best, bl
    adj = {i: set() for i in range(len(seeds))}
    for y in range(S):
        for x in range(S):
            for dy, dx in ((1, 0), (0, 1)):
                a_, b_ = ids[y, x], ids[(y + dy) % S, (x + dx) % S]
                if a_ != b_:
                    adj[a_].add(b_)
                    adj[b_].add(a_)
    base = {}
    for i in sorted(range(len(seeds)), key=lambda i: -len(adj[i])):
        used = {base[j] for j in adj[i] if j in base}
        base[i] = next((v for v in (3, 2, 4, 1) if v not in used), 3)
    k = np.zeros((S, S), int)
    for y in range(S):
        for x in range(S):
            i = ids[y, x]
            kk = base[i] + (1 if lit[y, x] > 0.25 else -1 if lit[y, x] < -0.3 else 0)
            if ids[(y + 1) % S, x] != i or ids[y, (x + 1) % S] != i:
                kk -= 1  # shaded lower right rim
            k[y, x] = int(np.clip(kk, 0, 5))
    k = despeckle(k, np.ones((S, S), bool), np.zeros((S, S), bool))
    img = to_img(k, ramp)
    paint(img, [(2, 2), (2, 3), (3, 2)], ramp[5])  # one glint on the biggest shard
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def moonsteel(name):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    dark, mid, lite, hi, edge = (hexrgb(c) for c in ("#1e3a66", "#4c96cc", "#88d0ee", "#e0f9ff", "#2f629c"))
    img = np.tile(dark, (S, S, 1)).astype(float)
    # four plates of different sizes, seams off-set like brickwork: a wide column and a narrow one with different splits
    plates = [(0, 0, 7, 10), (7, 0, 9, 10), (0, 10, 11, 6), (11, 10, 5, 6)]  # (y0, x0, h, w) with wrap-free borders
    plates = [(0, 0, 10, 7), (0, 10, 6, 6), (6, 10, 10, 6), (10, 0, 6, 10)]
    plates = [(0, 0, 9, 16), (9, 0, 7, 6), (9, 6, 7, 10)]
    f = _smooth(rng.normal(size=(S, S)), _kernel("run"))
    q = despeckle(_quantise(f, 0.2, 0.0), np.ones((S, S), bool), np.zeros((S, S), bool))
    for pi, (y0, x0, h, w) in enumerate(plates):
        off = (0.0, -0.6, 0.5)[pi]
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                c = tone(mid, off + q[y, x] * 0.7, 4, 0.08, 9)
                if y == y0 or x == x0:
                    c = lite if (y == y0 and x < x0 + w - 1) or (x == x0 and y < y0 + h - 1) else c
                if y == y0 + h - 1 or x == x0 + w - 1:
                    c = edge if (y == y0 + h - 1 and x > x0) or (x == x0 + w - 1 and y > y0) else c
                img[y % S, x % S] = c
    # rivets on the two big plates, scuffs, one diagonal scratch that crosses a seam
    for (y, x) in ((2, 2), (2, 13)):
        paint(img, [(y, x)], hi)
        paint(img, [(y + 1, x + 1)], tone(mid, -1.6))
    for i in range(6):
        paint(img, [(3 + i, 6 + i)], tone(mid, 1.6))
        paint(img, [(4 + i, 6 + i)], tone(mid, -1.6))
    paint(img, [(13, 9), (13, 10), (13, 11), (5, 12), (5, 13)], tone(mid, 1.2))
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def build_planks(name, pal, joints, nails=True):
    """Four boards of 4 px (3 lit rows + a dark gap), one butt joint per board at its own place, grain runs, nail dots."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    pal = dict(pal, gap=soften(pal["gap"], pal["body"], 48.0))
    img = np.tile(pal["gap"], (S, S, 1)).astype(float)
    k = np.zeros((S, S), int)
    body = np.zeros((S, S), bool)
    for r in range(4):
        y0 = r * 4
        jx = joints[r] if joints[r] is not None else -99
        pieces = [(jx + 1, (jx + S) if False else jx + S)]  # wrapped: one piece from the joint round to the previous joint
        # the board is one piece wrapping the tile with a single butt joint at jx
        offs = int(rng.choice([-1, 0, 0, 1]))
        offs2 = int(rng.choice([-1, 0, 1]))
        for yy in range(y0, y0 + 3):
            for xx in range(S):
                if jx != -99 and xx == jx % S:
                    continue
                piece = 0 if (jx == -99 or ((xx - jx) % S) < (S - 5 if r % 2 else 7)) else 1
                kk = (offs if piece == 0 else offs2) + (1 if yy == y0 else 0)
                k[yy, xx] = kk
                body[yy, xx] = True
    # grain: long thin runs a step lighter or darker inside the boards
    for r in range(4):
        for _ in range(2):
            yy = r * 4 + int(rng.integers(1, 3))
            xx0 = int(rng.integers(0, S))
            ln = int(rng.integers(5, 10))
            d = int(rng.choice([-1, 1]))
            for i in range(ln):
                if body[yy, (xx0 + i) % S]:
                    k[yy, (xx0 + i) % S] += d
    # one knot: a 2x2 dark centre with a lighter ring, on one board only
    ky, kx = int(rng.integers(0, 4)) * 4 + 1, int(rng.integers(2, 13))
    for dy, dx, v in ((0, 0, -2), (0, 1, -2), (1, 0, -1), (1, 1, -1), (-1, 0, 1), (-1, 1, 1)):
        yy = ky + dy
        if 0 <= yy < S and body[yy, (kx + dx) % S]:
            k[yy, (kx + dx) % S] += v
    k = np.clip(k, -2, 2)
    k = despeckle(k, body, np.zeros((S, S), bool))
    for y in range(S):
        for x in range(S):
            if body[y, x]:
                img[y, x] = tone(pal["body"], k[y, x])
    for r in range(4):  # the joint: a dark line with a nail dot at each end of the butting boards
        if joints[r] is None:
            continue
        jx = joints[r] % S
        for yy in range(r * 4, r * 4 + 3):
            img[yy, jx] = tone(pal["gap"], 1.0)
        if nails:
            for dx in (-2, 2):
                img[r * 4 + 1, (jx + dx) % S] = tone(pal["gap"], 0.0)
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------------------------------------------- derived faces
# Shingles, roof trims and ores keep the palette of the original face (read from tools/density_base, the untouched art) and
# get a calm vanilla-style layout: roof tiles in offset courses, a plank beam with nails, stone with 3 to 6 small ore clusters.
BASE_ART = Path(__file__).resolve().parent / "density_base"


def original(name):
    for d in (BASE_ART, BLOCK):
        f = d / f"{name}.png"
        if f.exists():
            return np.array(Image.open(f).convert("RGB")).astype(float)
    raise FileNotFoundError(name)


def auto_pal(name):
    """mortar (dark), body (most frequent mid tone), accent (most saturated rare colour) and its highlight."""
    px = original(name).reshape(-1, 3)
    cols, cnt = np.unique(px, axis=0, return_counts=True)
    order = np.argsort(-cnt)
    cols, cnt = cols[order], cnt[order]
    Ls = lum(cols)
    top = np.argsort(Ls[:6])
    mortar = cols[top[0]]
    mids = [i for i in range(min(8, len(cols))) if Ls[i] > Ls[top[0]] + 12]
    body = cols[mids[0]] if mids else cols[0]
    sat = (cols.max(1) - cols.min(1)) * (cnt < 0.12 * cnt.sum())
    acc = cols[int(np.argmax(sat))]
    return dict(body=body, mortar=mortar, acc=acc, acc_hi=tone(acc, 1.8, 6, 0.1, 22))


TILE_LAYOUTS = [[(4, [0, 8]), (4, [4, 12]), (4, [0, 8]), (4, [4, 12])], [(4, [2, 10]), (4, [6, 14]), (4, [2, 10]), (4, [6, 14])]]


def acc_tile(img, bricks, body, rng, pal):
    b = pick(bricks, rng, 1, 5)[0]
    ys, xs = b["ys"], b["xs"]
    paint(img, [(ys[len(ys) // 2], xs[len(xs) // 2]), (ys[len(ys) // 2], xs[len(xs) // 2] + 1)], pal["acc"])
    paint(img, [(ys[0], xs[0])], pal["acc_hi"])


def shingle(name, kind):
    pal = auto_pal(name)
    lay = TILE_LAYOUTS[zlib.crc32(name.encode()) % 2]
    if kind == "top":  # seen from above: the courses run the other way
        lay = [(8, [0, 8]), (8, [4, 12])]
    elif kind == "butt":  # the lower edge: one course of tiles over a dark underside
        lay = [(5, [0, 8]), (5, [4, 12]), (6, [2, 10])]
    return build_bricks(name, pal, lay, acc_tile, 0.0, "h", True)


def trim(name):
    pal = auto_pal(name)
    return build_planks(name, {"body": pal["body"], "gap": pal["mortar"]}, [None, 6, None, 12], True)


BLOBS = [  # hand-drawn ore cluster shapes (# = ore): chunky, irregular, 5 to 11 px, the way vanilla's iron, gold, diamond and lapis clusters are
    ["###.", "####", ".##."], ["##.", "###", "###", ".#."], ["####", ".###", "..#."], [".##", "###", "##.", "#.."],
    ["###", "###"], ["##..", "####", ".###"], [".#.", "###", "###", "#.."], ["#####", ".###."], ["##", "###", ".##", ".#."],
    ["###.", "####", "#..."], [".###", "###.", "##.."], ["##", "##", "##", "#."], ["###", "####", ".##."], [".####", "#####", "..##."],
]
SATELLITES = [["##"], ["#", "#"], ["##", "#."], ["##", ".#"]]  # the one or two small bits that sit beside the big clusters


def _ore_split(a):
    """Host colour and ore pixels by colour distance from the host (works for dark, mid and pale stones alike)."""
    p = a.reshape(-1, 3).astype(float)
    c = np.array([p[p.sum(1).argmin()], p[p.sum(1).argmax()]])
    for _ in range(20):
        lab = ((p[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.array([p[lab == k].mean(0) if (lab == k).any() else c[k] for k in (0, 1)])
    ref = c[np.bincount(lab).argmax()]
    for _ in range(6):
        far = np.sqrt(((p - ref) ** 2).sum(1)) > 70
        if (~far).sum() < 20:
            break
        ref = np.median(p[~far], axis=0)
    return np.round(ref), p[far]


# ores whose stone has pale or tinted streaks the colour-distance split cannot tell from the ore: (host, hi, mid, dark) read off the original
ORE_PAL = {
    "bloodstone_ore": ("#7f7f7f", "#ffc0b0", "#c82c44", "#4a0c1c"),
    "deepslate_bloodstone_ore": ("#3d3d43", "#ffc0b0", "#c82c44", "#4a0c1c"),
    "iolite_ore": ("#47617c", "#c0a0ff", "#7450e0", "#1a1040"),
    "saltpetre_ore": ("#c4c0ba", "#fffbe8", "#d2b06a", "#3e2a12"),
    "abyssal_coal_ore": ("#0e0c12", "#7a7488", "#4a4656", "#27242f"),
    # final pass: the pass 5 silver and sunstone read faint next to vanilla's gold and iron; bold bevelled chunks on their stone
    "silver_ore": ("#7f7f7f", "#ffffff", "#b4c0da", "#2c3450"),
    "deepslate_silver_ore": ("#3d3d43", "#ffffff", "#b4c0da", "#2c3450"),
    "sunstone_ore": ("#7f7f7f", "#fff4a8", "#f0a020", "#7a3a0c"),
    "deepslate_sunstone_ore": ("#3d3d43", "#fff4a8", "#f0a020", "#7a3a0c"),
}


def ore(name):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    a = original(name)
    host, ore_px = _ore_split(a)
    if len(ore_px) < 8:  # nothing clearly separate (coal): use the brightest quarter
        ore_px = a.reshape(-1, 3).astype(float)
        ore_px = ore_px[np.argsort(ore_px.sum(1))][-48:]
    if name in ORE_PAL:
        host, hi_o, mid_o, dk_o = (np.array(hexrgb(c), float) for c in ORE_PAL[name])
        ore_px = np.array([dk_o, mid_o, hi_o])
    order = np.argsort(ore_px.sum(1))
    ore_c = ore_px[order[int(len(order) * 0.6)]]
    hi = ore_px[order[int(len(order) * 0.92)]]
    dk = ore_px[order[int(len(order) * 0.08)]]
    if name not in ORE_PAL and lum(hi) - lum(dk) < 70:  # a flat ramp: open it up
        hi, dk = tone(ore_c, 2.4, 8, 0.12, 40), tone(ore_c, -2.2, 8, 0.12, 40)
    if name not in ORE_PAL and abs(lum(ore_c) - lum(host)) < 45:  # the ore must read against its stone at 1x
        ore_c = tone(ore_c, np.sign(lum(ore_c) - lum(host) or 1) * 2.2, 8, 0.12, 40)
    # host: streaked stone in a few close tones, like vanilla's (no single pixels)
    f = _smooth(rng.normal(size=(S, S)), _kernel("h")) + 0.6 * _smooth(rng.normal(size=(S, S)), _kernel("blob"))
    q = despeckle(_quantise(f, 0.2, 0.06), np.ones((S, S), bool), np.zeros((S, S), bool))
    img = np.array([[tone(host, q[y, x] * 1.5, 4, 0.10, 14) for x in range(S)] for y in range(S)])
    occupied = np.zeros((S, S), bool)
    placed = 0
    want = int(rng.integers(6, 8))
    sizes = []
    for _ in range(9000):
        if placed >= want + 2:
            break
        big = placed < want
        shape = (BLOBS if big else SATELLITES)[int(rng.integers(len(BLOBS) if big else len(SATELLITES)))]
        if rng.random() < 0.5:
            shape = [r[::-1] for r in shape]
        if rng.random() < 0.4:
            shape = shape[::-1]
        cells = [(y, x) for y, r in enumerate(shape) for x, c in enumerate(r) if c == "#"]
        y0, x0 = int(rng.integers(S)), int(rng.integers(S))
        pos = [((y0 + y) % S, (x0 + x) % S) for y, x in cells]
        gap = 1
        margin = {((py + dy) % S, (px + dx) % S) for py, px in pos for dy in (-1, 0, 1) for dx in (-1, 0, 1)}
        if any(occupied[m] for m in margin):
            continue
        for m in margin:
            occupied[m] = True
        cs = set(pos)
        diag = {pt: ((pt[0] - y0) % S) + ((pt[1] - x0) % S) for pt in pos}
        dmin, dmax = min(diag.values()), max(diag.values())
        for pt in pos:
            py, px = pt
            edge = ((py + 1) % S, px) not in cs or (py, (px + 1) % S) not in cs  # lower and right rim of the blob
            img[pt] = hi if diag[pt] <= dmin else dk if (diag[pt] >= dmax or (edge and rng.random() < 0.45)) else ore_c
        for (py, px) in pos:  # one pixel of shadow under the blob
            ny, nx = (py + 1) % S, px
            if (ny, nx) not in cs:
                img[ny, nx] = tone(host, -2.0, 4, 0.10, 14)
        placed += 1
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


F13 = "arcanum bjorn bloodmaw dawn draugr frost gunwarden lilin moonhowl nightblade strigoi thornhide vesper".split()
EXTENDED = {}
for _f in F13:
    EXTENDED[f"{_f}_shingle"] = (lambda n=f"{_f}_shingle": shingle(n, "side"))
    EXTENDED[f"{_f}_shingle_top"] = (lambda n=f"{_f}_shingle_top": shingle(n, "top"))
    EXTENDED[f"{_f}_shingle_butt"] = (lambda n=f"{_f}_shingle_butt": shingle(n, "butt"))
    EXTENDED[f"{_f}_roof_trim"] = (lambda n=f"{_f}_roof_trim": trim(n))
ORES = sorted(p.stem for p in BASE_ART.glob("*_ore.png")) if BASE_ART.exists() else []
for _o in ORES:
    EXTENDED[_o] = (lambda n=_o: ore(n))


# ---------------------------------------------------------------------------------------------------------------- driver
SOFT = {"arcanum_bricks": 0.4, "frost_bricks": 0.55, "bloodmaw_bricks": 0.35, "moonhowl_bricks": 0.4}
GENERATORS = {n: (lambda n=n, s=s: build_bricks(n, {k: (hexrgb(v) if isinstance(v, str) else v) for k, v in s["pal"].items()},
                                                 LAYOUTS[s["layout"]], s["acc"], soft=SOFT.get(n, 0.0))) for n, s in FACTIONS.items()}
for _n, _s in FACTIONS.items():  # the matching court ashlar: the same stone laid as big blocks, no accent
    _a = _n.replace("_bricks", "_court_ashlar")
    GENERATORS[_a] = (lambda a=_a, s=_s: build_bricks(a, {k: (hexrgb(v) if isinstance(v, str) else v) for k, v in s["pal"].items()},
                                                      LAYOUTS["g"], None, 0.25))
GENERATORS["flesh_block"] = lambda: flesh("flesh_block")
GENERATORS["sinew_block"] = lambda: sinew("sinew_block")
GENERATORS["ember_crystal_block"] = lambda: ember_crystal("ember_crystal_block")
GENERATORS["moonsteel_block"] = lambda: moonsteel("moonsteel_block")
GENERATORS["crypt_stone"] = lambda: build_bricks("crypt_stone", {"body": hexrgb("#4f4a55"), "mortar": hexrgb("#1d1b21"), "crk": hexrgb("#17151a"), "crk_hi": hexrgb("#6f6975")},
                                                  LAYOUTS["c"], acc_combo(acc_crack("crk", "crk_hi"), acc_crack("crk", "crk_hi")), 0.3)
GENERATORS["cinderwood_planks"] = lambda: build_planks("cinderwood_planks", {"body": hexrgb("#4c2417"), "gap": hexrgb("#1f0e09")}, [5, None, 11, None])
GENERATORS.update(EXTENDED)
REDESIGNED = sorted(GENERATORS)


def write(out=None, names=None):
    out = Path(out) if out else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    for n, g in GENERATORS.items():
        if names and n not in names:
            continue
        rgb = g()
        Image.fromarray(rgb).save(out / f"{n}.png")
        if n == "ember_crystal_block":  # the emissive overlay is the brightest facets of the new base
            a = np.zeros((S, S, 4), np.uint8)
            m = lum(rgb.astype(float)) >= 195
            a[m, :3] = rgb[m]
            a[m, 3] = 255
            Image.fromarray(a).save(out / "ember_crystal_block_glow.png")
    return len(GENERATORS)


if __name__ == "__main__":
    out = None
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
    names = [a for a in sys.argv[1:] if not a.startswith("--") and a != out]
    print(f"masonry: {write(out, names)} redesigned faces written")
