"""Stone, slate, basalt and gravel faces (texture round two, 19/12/2026): sampled bodies around hand-placed structure.

Each face is a recipe: a palette from three key colours (shadow, body, light) at chosen luminances, a sampler setting (coupling along x and
y, temperature), the STRUCTURE (strata bands, cobble cells, columns, cracks, pits, gleams) placed by hand, and a seed.  The seed is chosen
from a short list by the scale-free metrics of tools/tex_metric.py (cluster size, soft steps, structure share) against the vanilla stone
band, and then by eye on a sheet next to vanilla; it is written into the recipe so the face is reproducible.

    python tools/tex_stone.py [--out DIR] [--sheet FILE] [names]
Registered in finish_blocks.SPECS through SPECS below (loaded after wood_art).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
from wood_ramp import ramp3

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def rgbs(hexes):
    return [tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (1 - 1, 2, 4)) if False else tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in hexes]


def pal(lums, dark, mid, light, sat=1.0):
    return rgbs(ramp3(lums, dark, mid, light, sat=sat))


def lv(k, n):  # clamp
    return np.clip(k, 0, n - 1)


# ----------------------------------------------------------------------------------------------------------------- structure helpers
def torus_d(a, b, n=16):
    d = abs(a - b)
    return min(d, n - d)


def cells(points):
    """Cell id per pixel (nearest point on the torus) and the distance to the owner."""
    ids = np.zeros((16, 16), int)
    dist = np.zeros((16, 16))
    for y in range(16):
        for x in range(16):
            best = (1e9, 0)
            for i, (px, py) in enumerate(points):
                d = torus_d(x, px) ** 2 + torus_d(y, py) ** 2
                if d < best[0]:
                    best = (d, i)
            ids[y, x], dist[y, x] = best[1], best[0] ** .5
    return ids, dist


def mortar_mask(ids, sides="rd"):
    """Pixels whose right and/or lower neighbour belongs to another cell: the dark rim of each stone (lit top left, dark bottom right)."""
    m = np.zeros((16, 16), bool)
    if "r" in sides:
        m |= ids != np.roll(ids, -1, 1)
    if "d" in sides:
        m |= ids != np.roll(ids, -1, 0)
    if "l" in sides:
        m |= ids != np.roll(ids, 1, 1)
    if "u" in sides:
        m |= ids != np.roll(ids, 1, 0)
    return m


def hold(d, fixed):
    out = dict(fixed or {})
    out.update(d)
    return out


# ----------------------------------------------------------------------------------------------------------------- face kinds
def solid(n, seed, shares, jh, jv, temp, fixed=None, bias=None, sweeps=60):
    return P.paint_fast(shares, jh, jv, seed, temp=temp, fixed=fixed, bias=bias, sweeps=sweeps)


def strata(n, seed, bands, shares, jh=1.8, jv=.15, temp=2.0, edge=True, step=1.0, fixed=None, weight=2.0):
    """Horizontal strata: `bands` is a list of (height, tone offset in levels); the first row of a band is lit (+1) and the last is
    shaded (-1) when edge is true.  The sampler fills the body with long horizontal runs."""
    assert sum(h for h, _ in bands) == 16, bands
    tgt = np.zeros((16, 16))
    y = 0
    mid = (n - 1) / 2.0
    for h, off in bands:
        for t in range(h):
            e = 0.0
            if edge:
                e = (0.9 if t == 0 else 0) - (0.9 if t == h - 1 and h > 2 else 0)
            tgt[y + t, :] = mid + off * step + e
        y += h
    return P.paint_fast(n, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, weight, n), fixed=fixed)


def columns(n, seed, lanes, jh=.25, jv=1.7, temp=1.8, fixed=None, weight=2.0, step=.7):
    """Vertical columns (basalt): `lanes` is 16 digits, 4 = body, each step `step` levels."""
    lane = "".join(lanes.split())
    mid = (n - 1) / 2.0
    tgt = np.array([[mid + (int(lane[x]) - 4) * step for x in range(16)] for _ in range(16)])
    return P.paint_fast(n, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, weight, n), fixed=fixed)


def cobble(n, seed, points, mortar=(0, 0, 1), light=1.0, base=None, jh=.45, jv=.45, temp=1.5, fixed=None, tone_jitter=.5, sides="rd"):
    """Cobbles: Voronoi cells, dark rim bottom and right, each stone lit toward its upper left and a little different from the next."""
    rng = np.random.default_rng(seed + 7)
    ids, dist = cells(points)
    base = (n - 1) / 2.0 + 0.4 if base is None else base
    jit = [rng.normal(0, tone_jitter) for _ in points]
    tgt = np.zeros((16, 16))
    fx = dict(fixed or {})
    m = mortar_mask(ids, sides)
    for y in range(16):
        for x in range(16):
            px, py = points[ids[y, x]]
            dx, dy = ((x - px + 8) % 16) - 8, ((y - py + 8) % 16) - 8
            tgt[y, x] = base + jit[ids[y, x]] - light * (dx + dy) / 6.0
            if m[y, x]:
                fx[(x, y)] = int(mortar[int(rng.integers(len(mortar)))])
    return P.paint_fast(n, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, 1.6, n), fixed=fx)


def polished(n, seed, shares, bevel=True, jh=.6, jv=.6, temp=1.6, fixed=None):
    """Polished stone: a fine low contrast mottle, one pixel lit on the top and left edge and shaded on the bottom and right."""
    mid = (n - 1) / 2.0
    tgt = np.full((16, 16), mid)
    if bevel:
        tgt[0, :] += 1.0
        tgt[:, 0] += 1.0
        tgt[15, :] -= 1.0
        tgt[:, 15] -= 1.0
    return P.paint_fast(n, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, 1.4, n), fixed=fixed)


def rings(n, seed, spacing=2.4, amp=1.0, rim=0.4, cx=7.5, cy=7.5, base=None, fixed=None, octagon=False):
    base = (n - 1) / 2.0 if base is None else base
    tgt = np.zeros((16, 16))
    for y in range(16):
        for x in range(16):
            dx, dy = abs(x - cx), abs(y - cy)
            d = max(dx, dy) if not octagon else max(dx, dy, (dx + dy) * .72)
            tgt[y, x] = base + amp * np.sin(d * np.pi / spacing + .5) - (rim if d > 6.4 else 0)
    return P.paint_fast(n, .55, .55, seed, temp=1.3, bias=P.target_bias(tgt, 2.2, n), fixed=fixed)


def trace(x, y, moves):
    mv = {"d": (0, 1), "l": (-1, 1), "r": (1, 1), "L": (-1, 0), "R": (1, 0), "u": (0, -1)}
    pts = [(x % 16, y % 16)]
    for m in moves:
        dx, dy = mv[m]
        x, y = x + dx, y + dy
        pts.append((x % 16, y % 16))
    return pts


def put(pts, v):
    return {p: v for p in pts}


def merge(*ds):
    o = {}
    for d in ds:
        o.update(d)
    return o


def best_seed(make, seeds, palette, want=None):
    """Seed whose sampled face is closest to the vanilla stone band on cluster size, soft steps and structure share."""
    import tex_metric as M
    want = want or dict(cl=(2.0, 3.4), step=(0.22, 0.6), lowf=(0.0, 0.14))
    best = None
    for sd in seeds:
        k = make(sd)
        rgb = P.colour(k, palette)
        s, _ = P.score(rgb, want)
        if best is None or s < best[0]:
            best = (s, sd, k)
    return best


# ----------------------------------------------------------------------------------------------------------------- the faces
SPECS = {}
RECIPES = {}


def recipe(name, fn=None):
    def deco(f):
        RECIPES[name] = f
        SPECS[name] = (lambda f=f: f())
        return f
    return deco(fn) if fn else deco


def render(name):
    return RECIPES[name]()


def bricks(n, seed, heights, widths, mortar=(0, 0, 1), jitter=.6, base=None, chips=2, jh=.8, jv=.5, temp=1.5, fixed=None, lit=.7):
    """Masonry: courses of bricks (the last row of each course is the mortar bed), vertical joints from `widths` (one list per course),
    each brick a little different in tone, lit at its top and left, shaded at its bottom and right, a couple of chipped corners."""
    assert sum(heights) == 16 and all(sum(w) == 16 for w in widths), (heights, widths)
    rng = np.random.default_rng(seed + 11)
    base = (n - 1) / 2.0 + 0.5 if base is None else base
    tgt = np.zeros((16, 16))
    fx = dict(fixed or {})
    y0 = 0
    bid = 0
    corners = []
    for h, ws in zip(heights, widths):
        x0 = 0
        for w in ws:
            j = rng.normal(0, jitter)
            for y in range(y0, y0 + h - 1):
                for x in range(x0, x0 + w):
                    t = base + j
                    if y == y0:
                        t += lit
                    if y == y0 + h - 2:
                        t -= lit * .7
                    if x == x0:
                        t += lit * .5
                    if x == x0 + w - 1:
                        t -= lit * .5
                    tgt[y, x] = t
            for y in range(y0, y0 + h):
                fx[(x0 % 16, y)] = int(mortar[int(rng.integers(len(mortar)))]) if y < y0 + h - 1 else fx.get((x0 % 16, y), 0)
            corners.append((x0, y0))
            x0 += w
            bid += 1
        for x in range(16):
            fx[(x, y0 + h - 1)] = int(mortar[int(rng.integers(len(mortar)))])
        y0 += h
    for _ in range(chips):
        cx, cy = corners[int(rng.integers(len(corners)))]
        fx[((cx + 1) % 16, (cy) % 16)] = 1
    return P.paint_fast(n, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, 1.5, n), fixed=fx)
