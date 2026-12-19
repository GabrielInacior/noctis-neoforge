"""Round seven drawing kit for 16x16 item icons: curved limbs with a lit outer face and shaded inner face, Bresenham lines, an outline that is the dark
step of the material (never black), and palettes built from one base colour.  Used by tex7_bows.py and the other round seven icon scripts.

A canvas is a dict {(x, y): colour tuple}.  `limb(...)` returns {(x, y): (layer, t)} where layer is one of o (outer outline), l (lit), m (mid), d (inner
shade) and t runs 0 to 1 from the first tip to the second; the caller maps layers to colours with `ramp()` and paints them.
"""
import math

import numpy as np
from PIL import Image


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def ramp(base, n=5, dark=0.5, light=1.45):
    """n tones dark to light around `base` (a hex string): the shade turns cooler, the light warmer and paler, the way vanilla steps a material."""
    b = hexrgb(base)
    out = []
    for i in range(n):
        f = dark + (light - dark) * i / (n - 1)
        if f < 1:
            k = (1 - f) / (1 - dark) if dark < 1 else 0
            c = b * f + np.array([-4.0, 0.0, 10.0]) * k
        else:
            k = (f - 1) / (light - 1)
            c = b * (1 + (f - 1) * .55) + (255 - b) * (f - 1) * .3 + np.array([6.0, 3.0, -6.0]) * k
        out.append(tuple(int(round(v)) for v in np.clip(c, 0, 255)))
    return out


def line(a, b):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))) for i in range(n + 1)]


def curve_points(cx, cy, rx, ry, n, p0, p1, flick=0.0, steps=240):
    """Centre line of a superellipse arc from angle p0 to p1 (degrees, 90 is straight up, 180 straight left, y down); returns [(x, y, t, nx, ny)]
    with the outward unit normal.  `flick` pushes the last 18 percent at each end outward (a recurve)."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        ph = math.radians(p0 + (p1 - p0) * t)
        c, s = math.cos(ph), math.sin(ph)
        x = cx + rx * math.copysign(abs(c) ** (2 / n), c)
        y = cy - ry * math.copysign(abs(s) ** (2 / n), s)
        pts.append([x, y, t])
    out = []
    for i, (x, y, t) in enumerate(pts):
        j0, j1 = max(i - 1, 0), min(i + 1, len(pts) - 1)
        tx, ty = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]
        L = math.hypot(tx, ty) or 1
        nx, ny = ty / L, -tx / L
        if (nx * (x - cx) + ny * (y - cy)) < 0:
            nx, ny = -nx, -ny
        out.append([x, y, t, nx, ny])
    if flick:
        for p in out:
            e = max(0.0, (p[2] - 0.82) / 0.18, (0.18 - p[2]) / 0.18)
            p[0] += p[3] * flick * e * e
            p[1] += p[4] * flick * e * e
    return out


def limb(pts, half, taper=0.0, bounds=(0, 15)):
    """Rasterise the thick curve: pixels whose centre lies within `half` (a number or f(t)) of the centre line.  Layers by signed offset u from the
    line, positive outward: u above half-0.75 is the outer outline `o`, down to half-1.75 the lit face `l`, then `m`, and the inner edge `d`."""
    P = np.array([(p[0], p[1]) for p in pts])
    T = np.array([p[2] for p in pts])
    N = np.array([(p[3], p[4]) for p in pts])
    out = {}
    lo, hi = bounds
    for y in range(lo, hi + 1):
        for x in range(lo, hi + 1):
            c = np.array([x + .5, y + .5])
            d = np.hypot(*(P - c).T)
            i = int(d.argmin())
            t = T[i]
            h = half(t) if callable(half) else half
            h = h * (1 - taper * (abs(t - .5) * 2) ** 2)
            if d[i] > h:
                continue
            u = float(np.dot(c - P[i], N[i]))
            if u > h - 0.8:
                layer = "o"
            elif u > h - 1.95:
                layer = "l"
            elif u > -h + 0.9:
                layer = "m"
            else:
                layer = "d"
            out[(x, y)] = (layer, t)
    return out


def outline_of(cells):
    """Cells of the 4-neighbour border of a set."""
    s = set(cells)
    return {c for c in s if any((c[0] + dx, c[1] + dy) not in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def to_image(canvas):
    a = np.zeros((16, 16, 4), np.uint8)
    for (x, y), c in canvas.items():
        if 0 <= x < 16 and 0 <= y < 16:
            a[y, x] = (*c[:3], 255)
    return a


def lum(c):
    return c[0] * .299 + c[1] * .587 + c[2] * .114


def shade(c, f):
    return tuple(int(max(0, min(255, round(v * f)))) for v in c[:3])
