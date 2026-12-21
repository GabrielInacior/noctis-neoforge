"""Round seventeen shared helpers (20/12/2026): fine level grids, a luminance-step colour ramp and a brick engine.

Rounds 12 to 16 drew each face from seven coarse tones (vanilla's ramp spacing, 13 to 25 luminance per step).  Measured against vanilla (compare.py) most of
them fail `step-` (too few soft steps between neighbours: vanilla stone differs by 8 to 11 luminance from pixel to pixel) and `cl+` (clusters too large).  Here a
face is an integer LEVEL grid (0 is the body, +1 one fine step lighter, -1 one darker) turned into colour by `Ramp`, so grain can live at 5 to 9 luminance per
step while the bevel (lit edge, shade, mortar) still sits 2 to 5 levels away from the body, like vanilla's stone bricks.

    Ramp(base_hex, step=8, cool=1.0, warm=1.0).col(level) -> (r, g, b)
    bricks(rng, courses, ...) -> (levels, kind, bid)     kind: 0 body, 1 lit edge, 2 shade row, 3 mortar row, 4 joint column, 5 mortar crossing
    render(levels, ramp, over=None) -> RGBA uint8 (16, 16, 4)
    cli(builders)  ->  python tools/tex17_x.py [--out DIR] [name ...]

Everything wraps (tiles join without a frame) and is deterministic: every face gets its own numpy Generator seeded from a CRC32 of its name.
"""
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
W = np.array([.299, .587, .114])


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lum(c):
    return float(np.dot(np.array(c[:3], float), W))


def seed_of(name, salt=0):
    return zlib.crc32(f"{name}:{salt}".encode()) & 0xFFFFFFFF


def rng_of(name, salt=0):
    return np.random.default_rng(seed_of(name, salt))


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


class Ramp:
    """Colour of a level: the base scaled by exp(level * rel) with rel = step / luminance(base) (capped), cool in the shade and warm in the light."""

    def __init__(self, base, step=8.0, cool=1.0, warm=1.0, lo=.065, hi=.17):
        self.b = np.array(hexc(base) if isinstance(base, str) else base, float)
        self.rel = float(np.clip(step / max(lum(self.b), 30.0), lo, hi))
        self.cool, self.warm = cool, warm

    def col(self, level):
        f = float(np.exp(level * self.rel))
        r, g, b = self.b * f
        if level < 0:
            q = min(1.0, -level * self.rel * 2.2) * self.cool
            r, b = r * (1 - .05 * q), b * (1 + .07 * q)
        elif level > 0:
            q = min(1.0, level * self.rel * 2.2) * self.warm
            r, b = r * (1 + .03 * q), b * (1 - .05 * q)
        return tuple(int(max(0, min(255, round(v)))) for v in (r, g, b))


def render(L, ramp, over=None, vertical=False):
    img = np.zeros((16, 16, 4), np.uint8)
    cache = {}
    for y in range(16):
        for x in range(16):
            v = int(L[y, x])
            if v not in cache:
                cache[v] = ramp.col(v)
            img[y, x, :3] = cache[v]
            img[y, x, 3] = 255
    if over:
        for (x, y), v in over.items():
            c, a = v
            c = hexc(c) if isinstance(c, str) else c
            img[y % 16, x % 16, :3] = mix(tuple(img[y % 16, x % 16, :3]), c, a)
    if vertical:
        img = np.transpose(img, (1, 0, 2)).copy()
    return img


def save(img, out, name):
    Image.fromarray(img).save(Path(out) / f"{name}.png")
    print("wrote", name)


def cli(builders, default_out=BLOCK):
    a = sys.argv[1:]
    out = Path(default_out)
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(builders):
        save(builders[n](), out, n)


# ---------------------------------------------------------------------------------------------------------------------- grain


def runs_noise(rng, h, w, spread=(.2, .5, .2), lens=(1, 3), carry=.0, shift=1):
    """Levels -1, 0, +1 laid in horizontal runs of `lens` pixels (probabilities `spread` for -1, 0, +1; the rest of the mass goes to +-2 never);
    with probability `carry` a run copies the row above shifted by `shift` so grain lines continue from row to row."""
    p = np.array(spread, float)
    p = p / p.sum()
    a = np.zeros((h, w), int)
    for r in range(h):
        x = 0
        row = np.zeros(w, int)
        while x < w:
            n = int(rng.integers(lens[0], lens[1] + 1))
            v = int(rng.choice((-1, 0, 1), p=p))
            row[x:x + n] = v
            x += n
        if r and carry:
            above = np.roll(a[r - 1], shift)
            x = 0
            while x < w:
                n = int(rng.integers(2, 5))
                if rng.random() < carry:
                    row[x:x + n] = above[x:x + n]
                x += n
        a[r] = row
    return a


def torus_noise(rng, scale=4, octaves=2, w=16):
    """Smooth tileable noise in 0..1 (sum of bilinear lattices that wrap)."""
    out = np.zeros((w, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = max(2, scale * (2 ** o))
        g = rng.random((n, n))
        ys = (np.arange(w) * n / w)
        xs = (np.arange(w) * n / w)
        y0 = np.floor(ys).astype(int)
        x0 = np.floor(xs).astype(int)
        fy = (ys - y0)[:, None]
        fx = (xs - x0)[None, :]
        fy = fy * fy * (3 - 2 * fy)
        fx = fx * fx * (3 - 2 * fx)
        a = g[y0[:, None] % n, x0[None, :] % n]
        b = g[y0[:, None] % n, (x0[None, :] + 1) % n]
        c = g[(y0[:, None] + 1) % n, x0[None, :] % n]
        d = g[(y0[:, None] + 1) % n, (x0[None, :] + 1) % n]
        out += amp * (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy)
        tot += amp
        amp *= .5
    out /= tot
    return (out - out.min()) / max(1e-6, out.max() - out.min())


# ---------------------------------------------------------------------------------------------------------------------- bricks


def course_rects(courses):
    """[(height, x offset, [widths])] -> [(x, y, w, h)] (x may exceed 15: everything wraps)."""
    out = []
    y0 = 0
    for (h, off, widths) in courses:
        x = off
        for w in widths:
            out.append((x, y0, w, h))
            x += w
        y0 += h
    return out


def bricks(rng, courses, **kw):
    """Vanilla stone_bricks craft on a level grid, laid in courses; see `blocks`.

    courses [(height, x offset, [widths])]: height and widths include the one pixel mortar (bottom row, right column)."""
    return blocks(rng, course_rects(courses), **kw)


def blocks(rng, rects, lit=3, litl=2, shade=-2, mortar=-3, joint=-4, grain=.5, var=.45, lens=(1, 3), grad=1, soft=True, carry=.0, chamfer=0, shift=0, vshift=0):
    """Vanilla stone_bricks craft for any layout: `rects` [(x, y, w, h)] must cover the 16 x 16 tile exactly once (wrapping), each rect including its
    own mortar (bottom row, right column).  Courses, stack bond, basketweave, columns and flagstones are all just rect lists.

    Each brick: a lit top row (`lit` levels above the body) and a lit left column (`litl`), a body that is `grad` level lighter at the top and
    fades to the body at 2/3, a shade row (`shade`) above the mortar, then the mortar row (`mortar`) and the joint column (`joint`).
    Body grain: runs of -1/0/+1 (`grain` = probability that a run is not 0), brick to brick drift (`var` = share of bricks one level off).
    `chamfer` 1 rounds the four corners of every brick (the corner pixel falls to the mortar level): polished slabs and tiles.
    """
    L = np.zeros((16, 16), int)
    kind = np.zeros((16, 16), int)
    bid = np.zeros((16, 16), int)
    seen = np.zeros((16, 16), int)
    n = runs_noise(rng, 16, 16, spread=(grain / 2, 1 - grain, grain / 2), lens=lens, carry=carry)
    k = 0
    for (x, y0, w, h) in rects:
        x, y0 = x + shift, y0 + vshift                  # slide the whole layout (keeps joints off the wrap)
        k += 1
        drift = 0
        r = rng.random()
        if r < var / 2:
            drift = -1
        elif r < var:
            drift = 1
        for ly in range(h):
            for lx in range(w):
                X, Y = (x + lx) % 16, (y0 + ly) % 16
                seen[Y, X] += 1
                bid[Y, X] = k
                if ly == h - 1 and lx == w - 1:
                    L[Y, X], kind[Y, X] = joint - 1, 5
                elif ly == h - 1:
                    L[Y, X] = mortar + (-1 if (soft and n[Y, X] < 0) else 0)
                    kind[Y, X] = 3
                elif lx == w - 1:
                    L[Y, X] = joint + (-1 if (soft and n[Y, X] < 0 and ly > 1) else 0)
                    kind[Y, X] = 4
                elif ly == 0:
                    L[Y, X] = lit + (-1 if (n[Y, X] < 0 and lx % 3 == 1) else 0) + drift // 2
                    kind[Y, X] = 1
                elif lx == 0 and ly < h - 2:
                    L[Y, X] = litl + (-1 if n[Y, X] < 0 else 0) + drift // 2
                    kind[Y, X] = 1
                elif ly == h - 2:
                    L[Y, X] = shade + (1 if n[Y, X] > 0 else 0) + drift
                    kind[Y, X] = 2
                else:
                    g = grad * (1 - 2 * (ly - 1) / max(1.0, h - 4.0))
                    L[Y, X] = int(round(g + .5 * drift)) + n[Y, X]
                    kind[Y, X] = 0
        if chamfer:
            for (cx, cy) in ((0, 0), (w - 2, 0), (0, h - 2), (w - 2, h - 2)):
                if w > 3 and h > 3:
                    X, Y = (x + cx) % 16, (y0 + cy) % 16
                    if kind[Y, X] in (0, 1, 2):
                        L[Y, X] = mortar + 1
                        kind[Y, X] = 3
    assert (seen == 1).all(), "layout does not cover the tile exactly once"
    return L, kind, bid


def carve(L, x, y, rows, depth=-3, lip=2):
    """Cut a glyph into the stone: '#' pixels sink `depth` levels, the pixel below-right of each is left alone, the pixel above-left of a cut gets a lit lip."""
    cut = {(x + i, y + j) for j, r in enumerate(rows) for i, ch in enumerate(r) if ch == "#"}
    for (cx, cy) in cut:
        L[cy % 16, cx % 16] += depth
    for (cx, cy) in cut:
        for (dx, dy) in ((-1, 0), (0, -1)):
            p = (cx + dx, cy + dy)
            if p not in cut:
                L[p[1] % 16, p[0] % 16] = max(L[p[1] % 16, p[0] % 16], lip)
    return cut


def crack(rng, L, kind, x, y, n, depth=-3, bias=(0, 1), spread=.35):
    """A crack: a walk of `n` steps drifting toward `bias`, sinking the body pixels it crosses (never mortar)."""
    for _ in range(n):
        if kind[y % 16, x % 16] in (0, 2):
            L[y % 16, x % 16] = min(L[y % 16, x % 16], depth)
        if rng.random() < spread:
            x += int(rng.choice((-1, 1)))
        else:
            x += bias[0]
        y += bias[1]
    return L
