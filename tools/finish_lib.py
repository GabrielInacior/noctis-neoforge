"""Helpers of the final block pass (tools/finish_blocks.py): everything is a 16x16 torus, deterministic, no speckle.

The way vanilla faces are made, in numbers (636 faces of the dev jar): natural faces have 4 to 7 tones, a luminance std of 8 to
25, coherent clusters of 2 to 6 pixels and no bright lone dots; sand and snow are nearly flat (std 9 and 2), stone 11 to 21.
So here a face is a *level map* (integers 0..n-1 from smoothed, rank-normalised noise with the tone shares chosen up front)
that is turned into colours by a short ramp. Identity comes from the structure (strata, cobbles, ripples, strokes, a vein),
never from an extra layer of noise.
"""
import zlib

import numpy as np

S = 16


def rng_for(name, salt=""):
    return np.random.default_rng(zlib.crc32((name + salt).encode()))


def rank(a):
    flat = a.ravel()
    order = flat.argsort(kind="stable").argsort(kind="stable")
    return ((order + 0.5) / flat.size).reshape(a.shape)


def fnoise(rng, sx, sy=None):
    """Periodic gaussian-filtered noise (sigma in pixels along x and y), rank-normalised to uniform (0, 1)."""
    sy = sx if sy is None else sy
    w = rng.normal(size=(S, S))
    fy = np.fft.fftfreq(S)[:, None]
    fx = np.fft.fftfreq(S)[None, :]
    h = np.exp(-2 * np.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2))
    return rank(np.fft.ifft2(np.fft.fft2(w) * h).real)


def mix(rng, parts):
    """Weighted mix of noises [(weight, sx, sy), ...], re-ranked."""
    return rank(sum(w * fnoise(rng, sx, sy) for w, sx, sy in parts))


def levels(u, props):
    """Integer levels 0..n-1 with the given shares (rank-normalised input)."""
    c = np.cumsum(np.asarray(props, float) / sum(props))
    k = np.zeros(u.shape, int)
    for t in c[:-1]:
        k += (u >= t).astype(int)
    return k


def nbr4(k):
    return [np.roll(k, 1, 0), np.roll(k, -1, 0), np.roll(k, 1, 1), np.roll(k, -1, 1)]


def despeckle(k, passes=2, frac=1.0, seed=0):
    """A pixel that has no 4-neighbour of its own level takes the level most of its neighbours have (vanilla's lone pixels are rare)."""
    k = k.copy()
    for _ in range(passes):
        n4 = nbr4(k)
        lone = np.ones(k.shape, bool)
        for n in n4:
            lone &= n != k
        if not lone.any():
            break
        st = np.stack(n4)
        r = np.random.default_rng(seed + 7)
        for y, x in zip(*np.nonzero(lone)):
            if frac < 1.0 and r.random() > frac:
                continue
            vals, cnt = np.unique(st[:, y, x], return_counts=True)
            k[y, x] = vals[cnt.argmax()] if cnt.max() > 1 else int(np.median(st[:, y, x]))
    return k


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def lum(c):
    c = np.asarray(c, float)
    return c[..., 0] * 0.299 + c[..., 1] * 0.587 + c[..., 2] * 0.114


def ramp(base, steps, k=0.09, warm=0.0):
    """Colours around base: negative steps darken (a touch more saturated), positive lighten toward white. k = share per step."""
    base = np.asarray(base, float) if not isinstance(base, str) else hexrgb(base)
    out = []
    for s in steps:
        if s < 0:
            c = base * (1 + s * k)
            m = c.mean()
            c = m + (c - m) * (1 + 0.06 * -s)
        else:
            c = base * (1 + s * k * 1.2) + (255 - base) * s * k * 0.4
            c = c + np.array([4.0, 1.0, -4.0]) * warm * s
        out.append(np.clip(c, 0, 255))
    return np.array(out)


def quant_pal(rgba_path, n=5, squeeze=1.0, qs=None):
    """n tones taken from the quantiles of an existing face (identity of the hue), luminance contrast scaled by `squeeze`."""
    from PIL import Image
    a = np.array(Image.open(rgba_path).convert("RGBA")).reshape(-1, 4)
    rgb = a[a[:, 3] > 0][:, :3].astype(float)
    L = lum(rgb)
    o = L.argsort()
    qs = qs or np.linspace(0.08, 0.92, n)
    cols = np.array([rgb[o[int(q * (len(o) - 1))]] for q in qs])
    mid = cols[len(cols) // 2]
    return np.clip(mid + (cols - mid) * squeeze, 0, 255)


def colour(k, pal):
    pal = np.asarray(pal, float)
    return pal[np.clip(k, 0, len(pal) - 1)]


def to_u8(rgb):
    return np.clip(np.round(rgb), 0, 255).astype(np.uint8)


def poisson(rng, n, gap, tries=3000):
    """n points on the torus at least `gap` apart (so accents never form a lattice)."""
    pts = []
    if n <= 0:
        return pts
    for _ in range(tries):
        p = (int(rng.integers(0, S)), int(rng.integers(0, S)))
        if all(min(abs(p[0] - q[0]), S - abs(p[0] - q[0])) ** 2 + min(abs(p[1] - q[1]), S - abs(p[1] - q[1])) ** 2 >= gap * gap for q in pts):
            pts.append(p)
            if len(pts) == n:
                break
    return pts


def voronoi(rng, n, gap=3.2, sx=1.0, sy=1.0):
    """Cell id per pixel for n well-spread seeds on the torus, plus the distance to the nearest and second nearest seed."""
    pts = poisson(rng, n, gap)
    ys, xs = np.mgrid[0:S, 0:S]
    d = []
    for (px, py) in pts:
        dx = np.minimum(abs(xs - px), S - abs(xs - px)) * sx
        dy = np.minimum(abs(ys - py), S - abs(ys - py)) * sy
        d.append(np.hypot(dx, dy))
    d = np.stack(d)
    o = np.sort(d, 0)
    return d.argmin(0), o[0], (o[1] if len(pts) > 1 else o[0] + 9), pts


def lit_edge(k, hi_from=None):
    """+1 where the pixel up-left of the cluster edge is lower (light from the top left), -1 where the lower-right one is."""
    up = np.roll(np.roll(k, 1, 0), 1, 1)
    dn = np.roll(np.roll(k, -1, 0), -1, 1)
    return (up < k).astype(int) - (dn < k).astype(int) * 0


def meander(rng, start, length, bias=(1, 0), turn=0.35):
    """A wandering polyline of 4-connected pixels on the torus (veins, cracks, roots)."""
    x, y = start
    d = np.array(bias, int)
    pts = [(x % S, y % S)]
    for _ in range(length):
        if rng.random() < turn:
            d = np.array([(0, 1), (1, 0), (0, -1), (-1, 0)][int(rng.integers(0, 4))]) if rng.random() < 0.4 else np.array(bias)
        x += int(d[0])
        y += int(d[1])
        pts.append((x % S, y % S))
        if rng.random() < 0.3:
            if d[0]:
                y += int(rng.choice([-1, 1]))
            else:
                x += int(rng.choice([-1, 1]))
            pts.append((x % S, y % S))
    return pts


def save_rgb(path, rgb):
    from PIL import Image
    Image.fromarray(to_u8(rgb)).save(path)
