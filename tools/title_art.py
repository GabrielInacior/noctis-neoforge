"""The title screen scene (docs/TITLE.md): Gehena's blood moon over a gothic castle, in layers, and the Noctis wordmark.

    python tools/title_art.py                     writes assets/noctis/textures/gui/title/*.png and title/scene.json
    python tools/title_art.py --mock DIR          also writes mock screens (with stand-in buttons) at several window sizes
    python tools/title_art.py --mock DIR --comp a|b|c   mocks another composition without touching the assets

Art space is 896 x 372. The part a 16:9 window shows is x 128..768, y 6..366 (640 x 360); wider windows see more to the sides,
and the margins also hold the mouse parallax. All art is original and procedural; every random choice is seeded.
"""
import argparse
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/noctis'
TEX = ASSETS / 'textures/gui/title'
W, H = 896, 372

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


def bayer(h, w, ox=0, oy=0):
    y, x = np.mgrid[0:h, 0:w]
    return BAYER[(y + oy) % 4, (x + ox) % 4]


def ramp(colors, t, dith=True, ox=0, oy=0):
    """Maps t (0..1) to the colour ramp with ordered dithering between neighbouring steps."""
    pal = np.array(colors, dtype=np.uint8)
    n = len(pal) - 1
    v = np.clip(t, 0, 1) * n
    base = np.floor(v)
    frac = v - base
    if dith:
        th = bayer(t.shape[0], t.shape[1], ox, oy)
        # widen the flat parts so dithering reads as deliberate transitions, not noise
        frac = np.clip((frac - 0.5) * 1.8 + 0.5, 0, 1)
        idx = base + (frac > th)
    else:
        idx = np.round(v)
    return pal[np.clip(idx, 0, n).astype(int)]


def value_noise(w, h, cx, cy, seed, periodic=True):
    rnd = np.random.default_rng(seed)
    nx, ny = max(1, int(round(w / cx))), max(1, int(round(h / cy)))
    g = rnd.random((ny + 2, nx))
    y, x = np.mgrid[0:h, 0:w]
    fx, fy = x / w * nx, y / h * ny
    ix, iy = fx.astype(int), fy.astype(int)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = g[iy, ix % nx] * (1 - tx) + g[iy, (ix + 1) % nx] * tx
    b = g[iy + 1, ix % nx] * (1 - tx) + g[iy + 1, (ix + 1) % nx] * tx
    return a * (1 - ty) + b * ty


def fbm(w, h, cx, cy, seed, octaves=4, gain=0.55):
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * value_noise(w, h, max(1, cx / 2 ** o), max(1, cy / 2 ** o), seed + o * 17)
        tot += amp
        amp *= gain
    return out / tot


def blank(w=W, h=H):
    return np.zeros((h, w, 4), dtype=np.uint8)


def over(dst, src, x=0, y=0, alpha=1.0):
    """Alpha-composites src onto dst at (x, y), clipped."""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    a = s[..., 3:4] / 255.0 * alpha
    da = d[..., 3:4] / 255.0
    oa = a + da * (1 - a)
    rgb = (s[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1, :3] = np.clip(rgb + 0.5, 0, 255)
    dst[y0:y1, x0:x1, 3:4] = np.clip(oa * 255 + 0.5, 0, 255)


def poly_mask(points, w=W, h=H):
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon([(round(x), round(y)) for x, y in points], fill=255)
    return np.array(im) > 0


def rect_mask(x0, y0, x1, y1, w=W, h=H):
    m = np.zeros((h, w), bool)
    m[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = True
    return m


def shift(m, dx, dy):
    """m moved by (dx, dy); what enters from outside counts as inside (the canvas edge never gets a rim)."""
    out = np.ones_like(m)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


# ------------------------------------------------------------------------------------------------ sky, stars
SKY = [(5, 3, 12), (9, 5, 19), (14, 7, 27), (21, 9, 34), (30, 10, 40), (41, 12, 44), (55, 14, 46), (72, 17, 47),
       (92, 21, 47), (114, 27, 46), (137, 36, 46)]


def sky(c):
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    mx, my = c['moon']
    t = np.clip(y / 300.0, 0, 1) ** 1.35 * 0.72
    d = np.hypot((x - mx) * 0.78, (y - my))
    t += 0.42 * np.exp(-(d / 170.0) ** 2)                       # the sky burns around the moon
    t += (fbm(W, H, 190, 46, 5) - 0.5) * 0.16 * np.clip(y / 200, 0.2, 1)   # faint strata
    out = blank()
    out[..., :3] = ramp(SKY, t)
    out[..., 3] = 255
    rnd = random.Random(11)
    for _ in range(430):
        sx, sy = rnd.randrange(W), int(rnd.random() ** 1.5 * 230)
        if math.hypot(sx - mx, sy - my) < c['moon_r'] + 34:
            continue
        k = rnd.random()
        col = (196, 170, 190) if k < .55 else (150, 110, 150) if k < .85 else (255, 224, 214)
        fade = 1 - sy / 260
        base = out[sy, sx, :3].astype(float)
        out[sy, sx, :3] = base + (np.array(col) - base) * max(0.25, fade)
        if k > .955 and 2 < sx < W - 3 and 2 < sy < H - 3:       # a few cross-shaped bright ones
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                b = out[sy + dy, sx + dx, :3].astype(float)
                out[sy + dy, sx + dx, :3] = b + (np.array(col) - b) * 0.4
    return out


# ------------------------------------------------------------------------------------------------ moon
MOON = [(52, 2, 12), (78, 5, 18), (108, 9, 24), (138, 14, 28), (166, 22, 32), (190, 34, 36), (212, 52, 40),
        (230, 76, 48), (244, 108, 62), (252, 146, 88), (255, 184, 122)]


def moon(r):
    n = 2 * r + 2
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    cx = cy = (n - 1) / 2
    dx, dy = (x - cx) / r, (y - cy) / r
    d2 = dx * dx + dy * dy
    inside = d2 <= 1.0
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    lam = np.clip(dx * -0.46 + dy * -0.50 + nz * 0.73, 0, 1)
    v = 0.30 + 0.56 * lam
    # warped noise for the maria so the seas have coastlines rather than blobs
    wx = (fbm(n, n, n / 4, n / 4, 41) - 0.5) * r * 0.55
    wy = (fbm(n, n, n / 4, n / 4, 57) - 0.5) * r * 0.55
    sea = fbm(n, n, n / 3.2, n / 3.2, 3, 5)
    ix = np.clip((x + wx).astype(int), 0, n - 1)
    iy = np.clip((y + wy).astype(int), 0, n - 1)
    sea = sea[iy, ix]
    v -= np.clip((sea - 0.50) * 2.6, 0, 0.30)
    v += np.clip((0.40 - sea) * 1.1, 0, 0.09)
    v += (fbm(n, n, 9, 9, 23, 3) - 0.5) * 0.13

    def crater(ccx, ccy, cr, depth=1.0, rays=False):
        px, py = cx + ccx * r, cy + ccy * r
        cr *= r
        ddx, ddy = x - px, y - py
        dist = np.hypot(ddx, ddy)
        side = (ddx * 0.66 + ddy * 0.75) / np.maximum(dist, 1e-3)   # +1 on the side away from the light
        floor = dist < cr * 0.86
        rim = (dist >= cr * 0.86) & (dist < cr * 1.16)
        v[floor] += (side[floor] * 0.12 - 0.05) * depth              # near wall dark, far wall lit
        v[rim] += -side[rim] * 0.17 * depth
        if cr > 9:
            peak = dist < cr * 0.16
            v[peak] += -side[peak] * 0.14
        if rays:
            ang = np.arctan2(ddy, ddx)
            rr = random.Random(int(ccx * 1000) + 7)
            for _ in range(13):
                a0 = rr.uniform(-math.pi, math.pi)
                ln = cr * rr.uniform(2.2, 5.0)
                wdt = rr.uniform(0.018, 0.05)
                diff = np.abs((ang - a0 + math.pi) % math.tau - math.pi)
                m = (diff < wdt) & (dist > cr * 1.15) & (dist < ln)
                v[m] += 0.085 * (1 - dist[m] / ln)

    crater(0.20, 0.52, 0.15, 1.0, True)
    crater(-0.46, -0.30, 0.17, 1.0)
    crater(0.44, -0.34, 0.11, 0.9)
    crater(-0.14, 0.14, 0.09, 0.8)
    crater(0.62, 0.14, 0.13, 0.7)
    crater(-0.60, 0.28, 0.08, 0.9)
    rnd = random.Random(8)
    for _ in range(64):
        a, rad = rnd.uniform(0, math.tau), math.sqrt(rnd.random()) * 0.94
        crater(math.cos(a) * rad, math.sin(a) * rad, rnd.uniform(0.014, 0.048), rnd.uniform(0.5, 0.95))
    v -= np.clip(d2 - 0.55, 0, 1) * 0.34
    out = blank(n, n)
    out[..., :3] = ramp(MOON, v, ox=1)
    # veins: it bleeds
    veins = Image.new('L', (n, n), 0)
    dr = ImageDraw.Draw(veins)
    rv = random.Random(31)

    def vein(px, py, head, steps, depth):
        for _ in range(steps):
            nxp, nyp = px + math.cos(head) * 2.4, py + math.sin(head) * 2.4
            dr.line([(px, py), (nxp, nyp)], fill=255 if depth == 0 else 180)
            px, py = nxp, nyp
            head += rv.uniform(-.55, .55)
            if depth < 2 and rv.random() < 0.09:
                vein(px, py, head + rv.choice([-1.0, 1.0]), steps // 3, depth + 1)

    for a in (0.5, 2.35, 3.9, 5.5):
        vein(cx + math.cos(a) * (r - 1), cy + math.sin(a) * (r - 1), a + math.pi + rv.uniform(-.4, .4), int(r * 0.26), 0)
    vm = (np.array(veins) > 0) & inside
    out[vm, :3] = ramp(MOON, v - 0.17, dith=False)[vm]
    # a hard rim: bright hair on the lit limb, dark hair on the other
    edge = inside & (d2 > ((r - 1.3) / r) ** 2)
    lit = edge & (dx * -0.55 + dy * -0.62 > 0.25)
    out[lit, :3] = (255, 160, 112)
    out[edge & ~lit, :3] = (out[edge & ~lit, :3] * 0.8).astype(np.uint8)
    out[..., 3] = np.where(inside, 255, 0)
    return out


def halo(r, size):
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)
    c = (size - 1) / 2
    d = np.hypot(x - c, y - c)
    reach = size / 2
    t = np.clip((d - r) / (reach - r), 0, 1)
    a = (1 - t) ** 2.6 * 0.80 + np.exp(-((d - r) / 5.0) ** 2) * 0.20
    a += np.exp(-((d - r * 1.52) / 1.1) ** 2) * 0.07 * (fbm(size, size, 40, 40, 77) * 1.6)   # a broken thin ring
    a[d >= reach - 1] = 0
    levels = 22.0
    q = np.floor(a * levels + bayer(size, size)) / levels
    out = blank(size, size)
    out[..., :3] = ramp([(170, 18, 40), (214, 38, 46), (255, 96, 70)], np.clip(1 - t * 1.7, 0, 1), ox=2)
    out[..., 3] = np.clip(q * 255, 0, 255)
    return out


# ------------------------------------------------------------------------------------------------ clouds and mist
def clouds(w, h, seed, banks, body, edge, alpha_max):
    """Long banks of cloud built from flattened puffs, warped by noise; periodic in x. banks: (x, y, length, thickness)."""
    rnd = random.Random(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    warp_x = (fbm(w, h, 34, 16, seed + 1, 3) - 0.5) * 30
    warp_y = (fbm(w, h, 26, 10, seed + 2, 4) - 0.5) * 12
    dens = np.zeros((h, w))
    for bx, by, length, thick in banks:
        for _ in range(int(length / 8)):
            u = rnd.uniform(-0.5, 0.5)
            taper = (1 - (2 * u) ** 2) ** 0.6
            px = bx + u * length
            py = by + rnd.uniform(-0.35, 0.25) * thick * taper
            rx = rnd.uniform(10, 26) * (0.5 + taper)
            ry = max(1.2, rnd.uniform(0.3, 0.7) * thick * taper)
            dx = (x + warp_x - px + w / 2) % w - w / 2
            d = np.hypot(dx / rx, (y + warp_y - py) / ry)
            dens = np.maximum(dens, np.clip((1.12 - d) * 2.2, 0, 1) * (0.55 + 0.45 * taper))
    q = np.floor(dens * 4 + bayer(h, w)) / 4
    out = blank(w, h)
    below = np.zeros_like(dens)
    below[:-4] = dens[4:]
    under = np.clip((dens - below) * 2.4, 0, 1) * (dens > 0.2)     # the underside catches the red light
    mid = np.zeros_like(dens)
    mid[:-9] = dens[9:]
    under2 = np.clip((dens - mid) * 1.2, 0, 1)
    tone = np.clip(under * 0.85 + under2 * 0.35 + (dens < .3) * 0.25, 0, 1)
    out[..., :3] = ramp([body[0], body[1], mix(body[1], edge, .5), edge], tone)
    out[..., 3] = np.clip(q * alpha_max, 0, 255)
    return out


def mist(w, h, seed, color, alpha_max):
    n = fbm(w, h, 150, 22, seed, 4)
    y = np.arange(h)[:, None] / (h - 1)
    env = np.where(y < 0.68, (y / 0.68) ** 1.7, ((1 - y) / 0.32) ** 0.9)
    a = np.clip((n - 0.30) * 2.1, 0, 1) * np.clip(env, 0, 1)
    q = np.floor(a * 12 + bayer(h, w)) / 12
    out = blank(w, h)
    out[..., :3] = color
    out[..., 3] = np.clip(q * alpha_max, 0, 255)
    return out


# ------------------------------------------------------------------------------------------------ mountains
def ridge(seed, base, amp, rough, w=W):
    rnd = np.random.default_rng(seed)
    y = np.zeros(w)
    a, cell = amp, 210.0
    while cell >= 3:
        n = int(w / cell) + 3
        g = rnd.random(n) - 0.5
        x = np.arange(w) / cell
        i = x.astype(int)
        f = x - i
        y += a * (g[i] * (1 - f) + g[i + 1] * f)              # linear: sharp crests
        a *= rough
        cell /= 2
    return base + y


def range_layer(c, seed, base, amp, col_top, col_low, rim, snow=None):
    line = ridge(seed, base, amp, 0.56)
    yy, xx = np.mgrid[0:H, 0:W]
    m = yy >= line[None, :]
    depth = np.clip((yy - line[None, :]) / 90.0, 0, 1)
    out = blank()
    col = ramp([col_top, mix(col_top, col_low, .33), mix(col_top, col_low, .66), col_low], depth)
    out[..., :3][m] = col[m]
    # gullies: facets darker on the side away from the moon
    mx = c['moon'][0]
    slope = np.gradient(line)
    away = np.where(np.arange(W) < mx, slope > 0.12, slope < -0.12)
    gully = fbm(W, H, 13, 30, seed + 3, 4)
    sheared = (xx + ((yy - line[None, :]) * np.where(away[None, :], 0.9, -0.9)).astype(int)) % W
    gully = gully[yy, sheared]
    sh = m & (depth < 0.55) & ((away[None, :] & (gully > 0.40)) | (gully > 0.66)) & (bayer(H, W) > depth * 1.5)
    out[..., :3][sh] = (out[..., :3][sh] * 0.82).astype(np.uint8)
    near = np.clip(1 - np.abs(xx - mx) / 260.0, 0, 1)
    edge = m & ~shift(m, 0, 1)
    edge2 = m & ~shift(m, 0, 2) & ~edge
    for e, s in ((edge, 1.0), (edge2, 0.45)):
        k = (s * (0.25 + 0.75 * near))[..., None]
        out[..., :3][e] = (out[..., :3] + (np.array(rim) - out[..., :3].astype(float)) * k)[e].astype(np.uint8)
    out[..., 3] = np.where(m, 255, 0)
    return out


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# ------------------------------------------------------------------------------------------------ silhouettes with rim light
class Build:
    """A layer painted from back to front, part by part; each part gets its own shading and a rim on the moon side."""

    def __init__(self, c, seed=1):
        self.c = c
        self.img = blank()
        self.rimmask = np.zeros((H, W), bool)
        self.windows = []
        self.rnd = random.Random(seed)
        self.tex = fbm(W, H, 11, 9, 61, 3)

    def part(self, m, base, light=None, rim=(206, 52, 58), shade=None, brick=False, slate=False, rim_k=1.0, haze=0.0):
        """shade: None, ('cyl', x0, x1) or ('slope', x_mid) -- how light falls across the part."""
        if not m.any():
            return
        light = light or mix(base, (90, 24, 46), .5)
        yy, xx = np.nonzero(m)
        mx, my = self.c['moon']
        side = 1 if mx > (xx.min() + xx.max()) / 2 else -1
        t = np.zeros(len(xx))
        if shade and shade[0] == 'cyl':
            x0, x1 = shade[1], shade[2]
            u = np.clip((xx - x0) / max(1, x1 - x0), 0, 1)
            if side < 0:
                u = 1 - u
            t = np.clip((u - 0.30) / 0.70, 0, 1) ** 1.4
        elif shade and shade[0] == 'slope':
            t = np.where((xx - shade[1]) * side > 0, 0.62, 0.08)
        t = np.clip(t + (self.tex[yy, xx] - 0.5) * 0.42, 0, 1)
        th = BAYER[yy % 4, xx % 4]
        steps = np.floor(t * 3 + th).clip(0, 3) / 3
        col = np.array(base, float)[None, :] + (np.array(light, float) - np.array(base, float))[None, :] * steps[:, None]
        if brick:
            row = yy // 4
            mortar = ((yy % 4) == 0) | (((xx + (row % 2) * 4 + (row * 7) % 3) % 9) == 0)
            keep = self.tex[(yy * 3) % H, (xx * 5) % W] > 0.42       # broken courses, not graph paper
            col[mortar & keep] *= 0.68
            stone = self.tex[(row * 13) % H, ((xx + (row % 2) * 4) // 9 * 29) % W] > 0.63
            col[stone & ~mortar] *= 1.18
        if slate:
            row = yy // 3
            course = (yy % 3) == 0
            col[course] *= 0.66
            joint = ((xx + row * 3) % 5) == 0
            col[joint & ~course] *= 0.82
        if haze:
            col = col + (np.array((86, 18, 50)) - col) * haze
        self.img[yy, xx, :3] = np.clip(col, 0, 255)
        self.img[yy, xx, 3] = 255
        self.rimmask[m] = False
        # rim light: outline towards the moon; strong against the sky, faint against other masonry
        inside_all = self.img[..., 3] > 0
        near = np.clip(1.15 - np.abs(np.arange(W) - mx) / 300.0, 0.3, 1)
        for dx, dy, k in ((side, 0, 0.95), (0, -1, 0.80), (-side, 0, 0.30)):
            e = m & ~shift(m, -dx, -dy)
            sky = e & shift(~inside_all, -dx, -dy)
            for sel, kk in ((sky, k), (e & ~sky, k * 0.34)):
                sy, sx = np.nonzero(sel)
                if not len(sx):
                    continue
                a = (kk * rim_k * near[sx])[:, None]
                cur = self.img[sy, sx, :3].astype(float)
                self.img[sy, sx, :3] = np.clip(cur + (np.array(rim) - cur) * a, 0, 255)
                if kk >= 0.5:
                    self.rimmask[sy, sx] = True

    def poly(self, pts, base, **kw):
        self.part(poly_mask(pts), base, **kw)

    def rect(self, x0, y0, x1, y1, base, **kw):
        self.part(rect_mask(x0, y0, x1, y1), base, **kw)

    def dark(self, m, col=(5, 2, 8)):
        yy, xx = np.nonzero(m)
        self.img[yy, xx, :3] = col
        self.img[yy, xx, 3] = 255

    def put(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            self.img[int(y), int(x)] = (*col, 255)

    def window(self, x, y, w, h, lit=True, group=None):
        """A lancet window: pointed head, stone sill; lit ones are listed for the flicker overlay."""
        x, y = int(round(x)), int(round(y))
        head = max(1, w // 2)
        cells = []
        for i in range(head):
            cells.append((x + (w - 1) // 2 - i, y + i, 2 - (w % 2) + 2 * i, 1))
        cells.append((x, y + head, w, h - head))
        for cx, cy, cw, ch in cells:
            self.dark(rect_mask(cx - 1, cy - 1, cx + cw + 1, cy + ch + 1), (8, 3, 10))
        if not lit:
            for cx, cy, cw, ch in cells:
                self.dark(rect_mask(cx, cy, cx + cw, cy + ch), (20, 7, 22))
            return
        g = self.rnd.randrange(6) if group is None else group
        for cx, cy, cw, ch in cells:
            self.dark(rect_mask(cx, cy, cx + cw, cy + ch), (176, 62, 34))
            self.windows.append([cx, cy, cw, ch, g])
        if w >= 4:                                                      # mullion
            self.dark(rect_mask(x + w // 2, y + head, x + w // 2 + 1, y + h), (58, 14, 18))
        self.dark(rect_mask(x - 1, y + h + 1, x + w + 1, y + h + 2), (96, 28, 40))

    def finial(self, x, y, h, cross=False):
        for i in range(h):
            self.put(x, y - i, (20, 8, 18))
        self.put(x, y - h, (255, 120, 90))
        if cross:
            self.put(x - 2, y - h + 3, (150, 40, 50)); self.put(x - 1, y - h + 3, (60, 16, 28))
            self.put(x + 1, y - h + 3, (60, 16, 28)); self.put(x + 2, y - h + 3, (150, 40, 50))
        else:
            self.put(x - 1, y - h + 2, (90, 24, 38)); self.put(x + 1, y - h + 2, (90, 24, 38))

    def crenels(self, x0, x1, y, base, size=4, **kw):
        x = x0
        while x < x1:
            self.rect(x, y - size, min(x1, x + size), y + 1, base, **kw)
            x += size * 2

    def cone(self, cx, y, half, height, base, flare=3, crockets=False, haze=0.0, rim=(226, 66, 60)):
        """A steep concave spire roof with its eave at y."""
        left, right = [], []
        for i in range(17):
            t = i / 16
            yy = y - height * t
            wdt = (half + flare * (1 - t) ** 4) * (1 - t) ** 1.12
            left.append((cx - wdt, yy))
            right.append((cx + wdt, yy))
        self.poly(left + right[::-1], base, light=mix(base, (112, 30, 50), .7), shade=('slope', cx), slate=True, haze=haze, rim=rim)
        if crockets:
            for i in range(1, 9):
                t = i / 10
                yy = int(y - height * t)
                wdt = (half + flare * (1 - t) ** 4) * (1 - t) ** 1.12
                for s in (-1, 1):
                    self.put(int(round(cx + s * (wdt + 1))), yy, (150, 40, 52))
                    self.put(int(round(cx + s * (wdt + 2))), yy - 1, (112, 28, 44))
        self.finial(int(round(cx)), int(y - height), max(5, int(height * 0.14)), cross=half > 10)

    def tower(self, cx, base_y, top_y, half, roof_h, stone, haze=0.0, windows=(), lit=0.6, machic=True, crockets=False):
        light = mix(stone, (104, 30, 50), .55)
        self.poly([(cx - half - 1.5, base_y), (cx - half, top_y), (cx + half, top_y), (cx + half + 1.5, base_y)], stone,
                  light=light, shade=('cyl', cx - half, cx + half), brick=True, haze=haze)
        if machic:
            over_ = max(2, half // 5)
            self.rect(cx - half - over_, top_y - 5, cx + half + over_ + 1, top_y + 3, stone, light=light,
                      shade=('cyl', cx - half - over_, cx + half + over_), haze=haze)
            x = cx - half - over_ + 1
            while x < cx + half + over_:
                self.dark(rect_mask(x, top_y + 1, x + 2, top_y + 4), (6, 2, 9))
                x += 4
            top_y -= 5
        self.cone(cx, top_y, half + max(1, half // 6), roof_h, mix(stone, (6, 3, 14), .35), haze=haze, crockets=crockets)
        for wy, n, wh in windows:
            ww = 3 if half < 12 else 4 if half < 20 else 5
            span = half * 1.2
            for i in range(n):
                off = 0 if n == 1 else -span / 2 + span * i / (n - 1)
                self.window(cx + off - ww // 2, base_y - wy, ww, wh, lit=self.rnd.random() < lit)
        for off in (-half // 2, half // 2):                             # arrow slits
            yy = top_y + self.rnd.randrange(14, 40)
            if yy < base_y - 10:
                self.dark(rect_mask(cx + off, yy, cx + off + 1, yy + 6), (6, 2, 9))

    def pinnacle(self, x, base_y, h, stone, half=3):
        self.rect(x - half, base_y - h, x + half + 1, base_y, stone, shade=('cyl', x - half, x + half), brick=False)
        self.cone(x + 0.5, base_y - h, half + 1, int(h * 0.55) + 8, mix(stone, (6, 3, 14), .3), flare=1)

    def flyer(self, x_pier, y_pier, x_wall, y_wall, stone, thick=4):
        """A flying buttress: straight weathered back, quarter-circle belly."""
        pts = [(x_wall, y_wall), (x_pier, y_pier)]
        pts.append((x_pier, y_pier + thick + 2))
        for i in range(13):
            a = i / 12 * math.pi / 2
            px = x_pier + (x_wall - x_pier) * math.sin(a)
            py = y_wall + thick + 2 + (y_pier - y_wall + 20) * (1 - math.sin(a * 0.999)) * 0 + (1 - math.cos(a)) * 0
            py = (y_pier + thick + 2) + (y_wall + thick + 26 - (y_pier + thick + 2)) * (1 - math.cos(a))
            pts.append((px, py))
        pts.append((x_wall, y_wall))
        self.poly(pts, stone, rim_k=0.9)

    def rose(self, cx, cy, r):
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.hypot(xx - cx, yy - cy)
        self.dark(d <= r + 2.6, (44, 12, 26))
        self.dark(d <= r + 1.4, (7, 2, 9))
        glass = d <= r
        self.dark(glass, (150, 40, 36))
        ang = np.arctan2(yy - cy, xx - cx)
        spoke = (np.abs(((ang / math.tau * 12) % 1) - 0.5) > 0.5 - 0.11 * r / np.maximum(d, 1) * 1.4) & (d > r * 0.28)
        lead = spoke | (np.abs(d - r * 0.62) < 0.6) | (np.abs(d - r * 0.28) < 0.6)
        self.dark(glass & lead, (26, 6, 16))
        self.dark(d <= r * 0.14, (255, 150, 80))
        ys, xs = np.nonzero(glass & ~lead)
        for yv in np.unique(ys):
            row = np.sort(xs[ys == yv])
            start = prev = row[0]
            for v in list(row[1:]) + [None]:
                if v is None or v != prev + 1:
                    self.windows.append([int(start), int(yv), int(prev - start + 1), 1, 5])
                    start = v
                prev = v


def rock(b, pts, base=(14, 5, 14), seed=3, strata=True, rim=(176, 44, 52)):
    """A cliff: jagged outline, faceted faces."""
    rnd = random.Random(seed)
    out = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        out.append(p)
        ln = math.dist(p, q)
        n = int(ln / 9)
        for k in range(1, n):
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if y < H - 1:
                out.append((x + rnd.uniform(-3.5, 3.5), y + rnd.uniform(-2.5, 3.5)))
    m = poly_mask(out)
    b.part(m, base, light=mix(base, (60, 14, 32), .6), rim=rim)
    if strata:
        face = fbm(W, H, 13, 46, seed + 5, 3)
        edge = face - np.roll(face, 4, axis=1)
        lit = m & (edge > 0.085) & (bayer(H, W) > 0.35)
        shade = m & (edge < -0.085) & (bayer(H, W) > 0.25)
        b.img[..., :3][lit] = np.clip(b.img[..., :3][lit] * 1.55 + (6, 0, 2), 0, 255)
        b.img[..., :3][shade] = (b.img[..., :3][shade] * 0.55).astype(np.uint8)
    return m


def fade_bottom(img, y0, y1, color, strength=1.0):
    """Sinks the bottom of a layer into haze of one colour (dithered)."""
    yy = np.arange(H)[:, None].repeat(W, 1)
    t = np.clip((yy - y0) / max(1, y1 - y0), 0, 1) * strength
    q = np.floor(t * 6 + bayer(H, W)) / 6
    a = q[..., None]
    rgb = img[..., :3].astype(float)
    m = img[..., 3] > 0
    img[..., :3][m] = (rgb + (np.array(color) - rgb) * a)[m]


# ------------------------------------------------------------------------------------------------ the castle
STONE = (20, 8, 20)
FAR_STONE = (40, 12, 34)


def castle(c):
    b = Build(c, 4)
    cx, g = c['castle']           # centre of the nave, the ground line of the court
    # ---- the far wards, hazed by distance
    b.tower(cx - 58, g, g - 98, 7, 40, FAR_STONE, haze=.28, windows=[(70, 1, 7)], lit=.5)
    b.tower(cx + 54, g, g - 116, 8, 48, FAR_STONE, haze=.28, windows=[(96, 1, 8), (62, 1, 7)], lit=.5)
    b.tower(cx + 88, g, g - 74, 6, 34, FAR_STONE, haze=.34, lit=.4)
    b.tower(cx - 22, g, g - 128, 5, 36, FAR_STONE, haze=.24, machic=False, windows=[(108, 1, 7)])
    # ---- the great keep
    kx = cx + 20
    b.tower(kx, g, g - 148, 17, 68, STONE, windows=[(134, 2, 11), (102, 3, 9), (76, 2, 9)], lit=.75, crockets=True)
    for s in (-1, 1):
        px = kx + s * 19
        b.rect(px - 4, g - 168, px + 5, g - 138, STONE, shade=('cyl', px - 4, px + 4), brick=True)
        b.poly([(px - 4, g - 138), (px + 5, g - 138), (px + 0.5, g - 128)], STONE)
        b.cone(px + 0.5, g - 168, 6, 30, (14, 5, 18), flare=2)
        b.window(px - 1, g - 160, 3, 7, lit=s > 0)
    b.window(kx - 3, g - 170, 6, 13, group=0)
    # ---- the cathedral nave: clerestory, steep roof, gable with the rose
    nx0, nx1 = cx - 66, cx + 6
    b.rect(nx0, g - 66, nx1, g, STONE, shade=None, brick=True)
    b.poly([(nx0 - 3, g - 66), (nx0 + 16, g - 100), (nx1 - 10, g - 100), (nx1 + 3, g - 66)], (16, 6, 20),
           light=(44, 12, 32), slate=True)
    for i in range(9):                                                   # ridge cresting
        b.finial(nx0 + 18 + i * 5, g - 100, 3)
    for i in range(5):
        b.window(nx0 + 6 + i * 13, g - 58, 5, 20, lit=i != 3, group=1 + i % 2)
        b.pinnacle(nx0 + 1 + i * 13, g - 66, 9, STONE, half=1)
    # transept gable with rose window
    tx = cx - 30
    b.rect(tx - 23, g - 84, tx + 24, g, STONE, brick=True, shade=('slope', tx))
    b.poly([(tx - 28, g - 83), (tx + 0.5, g - 132), (tx + 29, g - 83)], STONE, light=(34, 10, 28), brick=True)
    for s in (-1, 1):                                                    # coping and crockets on the gable
        for i in range(1, 9):
            t = i / 10
            px, py = tx + s * 28 * (1 - t), g - 83 - 49 * t
            b.put(int(px + s), int(py - 2), (128, 34, 48)); b.put(int(px + s), int(py - 3), (84, 22, 36))
        b.pinnacle(tx + s * 26, g - 66, 34, STONE, half=3)
    b.finial(tx, g - 131, 12, cross=True)
    b.rose(tx, g - 75, 14)
    b.window(tx - 2, g - 112, 4, 10, group=2)
    for i in range(3):
        b.window(tx - 14 + i * 12, g - 57, 5, 19, group=3)
    # flying buttresses on the near flank
    for i, px in enumerate((nx0 - 30, nx0 - 15)):
        h = 46 + i * 9
        b.flyer(px, g - h, nx0 + 1, g - 62 - i * 6 + 8, STONE, thick=3)
        b.pinnacle(px, g, h + 4, STONE, half=3 + (i == 0))
    # ---- front towers
    b.tower(cx - 108, g + 14, g - 56, 12, 52, STONE, windows=[(56, 1, 9), (34, 2, 8)], lit=.6, crockets=True)
    b.tower(cx + 62, g + 8, g - 92, 13, 58, STONE, windows=[(84, 2, 10), (56, 1, 9), (34, 2, 8)], lit=.65, crockets=True)
    b.tower(cx + 97, g + 16, g - 40, 9, 36, STONE, windows=[(36, 1, 8)], lit=.5)
    # ---- curtain wall and gatehouse
    wall = (15, 6, 16)
    b.rect(cx - 98, g - 22, cx - 53, g + 18, wall, brick=True)
    b.crenels(cx - 98, cx - 58, g - 22, wall)
    b.rect(cx + 2, g - 26, cx + 96, g + 18, wall, brick=True)
    b.crenels(cx + 2, cx + 96, g - 26, wall)
    for i in range(5):
        b.window(cx + 14 + i * 17, g - 14, 3, 7, lit=i in (1, 3, 4))
    gx = cx - 53                      # centred under the gable, low enough to leave its windows
    b.rect(gx, g - 32, gx + 46, g + 18, STONE, brick=True, shade=('slope', gx + 23))
    b.crenels(gx - 2, gx + 48, g - 32, STONE)
    for s, px in ((-1, gx), (1, gx + 46)):
        b.tower(px, g + 18, g - 34, 7, 28, STONE, windows=[(40, 1, 7)], lit=.8)
    c['gate'] = (gx + 23, g + 18)
    # gate arch with its glow and portcullis
    ax, ay = gx + 23, g + 18
    arch = poly_mask([(ax - 11, ay), (ax - 11, ay - 18), (ax - 7, ay - 26), (ax, ay - 31), (ax + 7, ay - 26), (ax + 11, ay - 18), (ax + 11, ay)])
    ring = arch.copy()
    for d in ((2, 0), (-2, 0), (0, -2)):
        ring |= shift(arch, *d) & ~np.zeros_like(arch)
    ring = poly_mask([(ax - 13, ay), (ax - 13, ay - 19), (ax - 8, ay - 28), (ax, ay - 34), (ax + 8, ay - 28), (ax + 13, ay - 19), (ax + 13, ay)])
    b.part(ring & ~arch, (46, 14, 28))
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.clip(1 - np.hypot((xx - ax) / 13.0, (yy - ay) / 30.0), 0, 1)
    col = ramp([(30, 6, 10), (74, 14, 14), (138, 36, 20), (206, 82, 34), (255, 156, 74)], glow * 1.15)
    b.img[..., :3][arch] = col[arch]
    bars = arch & ((((xx - ax) % 5) == 0) | (((yy - ay) % 6) == 0))
    b.dark(bars, (10, 3, 8))
    for x0 in range(ax - 10, ax + 11):
        col_ys = np.nonzero(arch[:, x0] & ~bars[:, x0])[0]
        if len(col_ys) and (x0 - ax) % 2 == 0:
            b.windows.append([x0, int(col_ys.max()) - 9, 1, 9, 4])
    for bx, by, blen in ((gx + 8, g - 27, 18), (gx + 34, g - 27, 18), (cx + 62, g - 74, 26)):
        b.dark(rect_mask(bx - 1, by - 2, bx + 6, by - 1), (60, 30, 36))
        b.poly([(bx, by - 1), (bx + 4, by - 1), (bx + 4, by + blen), (bx + 2, by + blen - 4), (bx, by + blen)], (112, 10, 28),
               light=(150, 18, 34), rim=(236, 80, 70), rim_k=.6)
        b.dark(rect_mask(bx + 2, by + 3, bx + 3, by + blen - 7), (204, 150, 120))
        b.dark(rect_mask(bx + 1, by + 5, bx + 4, by + 6), (204, 150, 120))
    # ---- the crag
    crag = [(cx - 150, H + 4), (cx - 138, g + 44), (cx - 124, g + 30), (cx - 122, g + 13), (cx - 96, g + 12), (cx - 70, g + 17),
            (cx + 4, g + 17), (cx + 40, g + 10), (cx + 80, g + 14), (cx + 110, g + 15), (cx + 132, g + 34), (cx + 150, g + 40),
            (cx + 176, g + 72), (cx + 196, H + 4)]
    rock(b, crag, base=(17, 6, 17), seed=9, rim=(210, 60, 62))
    for y0, x0, x1 in ((g + 40, cx - 118, cx - 40), (g + 62, cx + 66, cx + 166), (g + 84, cx - 96, cx + 20)):   # ledges
        for x in range(x0, x1):
            yy_ = y0 + int(3 * math.sin(x / 9.0) + 2 * math.sin(x / 4.0))
            if 0 <= yy_ < H - 1 and b.img[yy_, x, 3]:
                b.put(x, yy_, (84, 22, 40))
                b.put(x, yy_ + 1, (8, 2, 10))
    # roots of the walls biting into the rock
    for px, wdt, depth in ((cx - 108, 13, 34), (cx + 62, 14, 40), (cx + 97, 9, 26), (cx + 24, 7, 30), (cx - 52, 8, 24)):
        b.poly([(px - wdt, g + 12), (px + wdt, g + 12), (px + wdt * 0.55, g + depth), (px - wdt * 0.3, g + depth + 6)], (18, 7, 18),
               light=(36, 10, 26), brick=True, rim_k=.7)
    fade_bottom(b.img, g + 30, H - 6, (52, 11, 34), 0.8)
    fx, fy = cx + 82, g + 30                                             # the culvert the blood pours from
    b.dark(poly_mask([(fx - 7, fy + 2), (fx - 7, fy - 6), (fx - 3, fy - 10), (fx + 4, fy - 10), (fx + 8, fy - 6), (fx + 8, fy + 2)]), (5, 1, 7))
    b.rect(fx - 9, fy + 2, fx + 10, fy + 4, (30, 9, 24), rim=(210, 60, 62))
    for y in range(fy - 3, H):
        wdt = 3 + (y - fy) // 40
        for i in range(-wdt, wdt + 1):
            if y < fy + 4 and abs(i) > 3:
                continue
            x = fx + i + int((y - fy) * 0.03)
            v = 0.55 + 0.45 * math.sin(i * 1.9 + y * 0.11) - abs(i) / (wdt + 1) * 0.4
            col = [(78, 6, 20), (116, 10, 26), (158, 20, 32), (204, 44, 44)][max(0, min(3, int(v * 4)))]
            b.put(x, y, col)
    c['fall'] = [fx - 3, fy - 2, 7, H - fy + 2]
    return b


def bridge(c):
    """The causeway from the western cliff to the gate, on tall lancet arches."""
    b = Build(c, 8)
    gx, gy = c['gate']
    x0 = c['bridge_from']
    deck = gy
    stone = (13, 5, 15)
    shore = c['castle'][0] - 118                                          # where the crag takes over the weight
    m = rect_mask(x0, deck, shore, H) | rect_mask(shore, deck, gx + 4, deck + 9)
    span = 46
    px = shore - 8 - span
    holes = np.zeros((H, W), bool)
    while px + span > x0:
        a, z = px + 8, px + span - 0
        mid = (a + z) / 2
        holes |= poly_mask([(a, H), (a, deck + 34), (a + 5, deck + 22), (mid, deck + 11), (z - 5, deck + 22), (z, deck + 34), (z, H)])
        px -= span
    b.part(m & ~holes, stone, light=(30, 9, 24), brick=True, rim=(170, 42, 52))
    b.rect(x0, deck - 2, gx + 4, deck + 3, (24, 9, 22), rim=(216, 62, 60))
    for x in range(x0, int(gx) - 6, 7):                                  # balustrade
        b.rect(x, deck - 7, x + 2, deck - 2, (16, 6, 17))
    b.rect(x0, deck - 8, gx - 4, deck - 6, (26, 9, 22), rim=(216, 62, 60))
    px = shore - 8 - span
    while px + span > x0:
        a = px + 8
        for lamp_x in (px + 4,):
            if lamp_x > x0 + 4:                                          # a lantern post over each pier
                for i in range(9):
                    b.put(lamp_x, deck - 9 - i, (10, 4, 12))
                b.dark(rect_mask(lamp_x - 2, deck - 21, lamp_x + 3, deck - 17), (8, 3, 10))
                b.dark(rect_mask(lamp_x - 1, deck - 20, lamp_x + 2, deck - 18), (236, 116, 48))
                b.windows.append([int(lamp_x - 1), int(deck - 20), 3, 2, 4])
        b.poly([(px, deck + 3), (px + 8, deck + 3), (px + 11, H), (px - 3, H)], (16, 6, 17), light=(34, 10, 26), brick=True, rim=(150, 36, 48))
        px -= span
    fx = c['bridge_from'] + 72                                           # a traveller with a lantern, halfway to the gate
    b.poly([(fx - 4, deck - 7), (fx - 2, deck - 17), (fx, deck - 19), (fx + 2, deck - 17), (fx + 3, deck - 7)], (5, 1, 7), rim=(255, 120, 90))
    b.poly([(fx - 2, deck - 18), (fx - 1, deck - 22), (fx + 2, deck - 22), (fx + 3, deck - 18)], (5, 1, 7), rim=(255, 120, 90))
    b.dark(rect_mask(fx + 5, deck - 13, fx + 7, deck - 11), (255, 190, 100))
    b.put(fx + 4, deck - 14, (10, 3, 10))
    b.windows.append([fx + 5, deck - 13, 2, 2, 4])
    fade_bottom(b.img, deck + 14, H - 4, (44, 9, 30), 0.9)
    return b


# ------------------------------------------------------------------------------------------------ trees and graves
def pine(b, x, base, h, col, rim, seed, lean=0.0):
    rnd = random.Random(seed)
    half = h * 0.26
    left, right = [(x + lean, base - h)], []
    tiers = max(5, h // 9)
    for i in range(1, tiers + 1):
        t = i / tiers
        y = base - h + h * 0.92 * t
        wl = half * t ** 0.85 * rnd.uniform(.85, 1.15)
        wr = half * t ** 0.85 * rnd.uniform(.85, 1.15)
        cx = x + lean * (1 - t)
        left += [(cx - wl, y + rnd.uniform(0, 3)), (cx - wl * 0.42, y - h * 0.025)]
        right += [(cx + wr, y + rnd.uniform(0, 3)), (cx + wr * 0.42, y - h * 0.025)]
    pts = left + [(x - 2, base - h * 0.08), (x - 2, base), (x + 2, base), (x + 2, base - h * 0.08)] + right[::-1]
    b.poly(pts, col, light=mix(col, (44, 10, 28), .45), rim=rim, rim_k=.85)


def forest(c, seed, y_of, h0, h1, step, col, rim, skip=()):
    b = Build(c, seed)
    rnd = random.Random(seed)
    x = -10
    items = []
    while x < W + 10:
        items.append((x, rnd.randint(h0, h1)))
        x += rnd.uniform(step * .5, step * 1.5)
    for x, h in items:
        if any(a <= x <= z for a, z in skip):
            continue
        pine(b, x, y_of(x) + 6, h, col, rim, int(x * 7) + seed)
    ground = [(0, H)] + [(x, y_of(x)) for x in range(0, W + 8, 8)] + [(W, H)]
    b.poly(ground, col, rim=rim, rim_k=.5)
    return b


def dead_tree(b, x, y, ang, length, width, rnd, depth=0, col=(7, 2, 9)):
    if length < 4 or depth > 6:
        return
    mx = x + math.cos(ang) * length * 0.5 + rnd.uniform(-length, length) * 0.14
    my = y + math.sin(ang) * length * 0.5 + rnd.uniform(-length, length) * 0.14
    ex, ey = x + math.cos(ang) * length, y + math.sin(ang) * length
    for (ax, ay), (bx, by), w0, w1 in (((x, y), (mx, my), width, width * .8), ((mx, my), (ex, ey), width * .8, width * .55)):
        nx, ny = -(by - ay), bx - ax
        ln = math.hypot(nx, ny) or 1
        nx, ny = nx / ln, ny / ln
        if w0 < 1.6:
            im = Image.new('L', (W, H), 0)
            ImageDraw.Draw(im).line([(ax, ay), (bx, by)], fill=255, width=1)
            b.part(np.array(im) > 0, col, rim=(150, 34, 48), rim_k=.35)
        else:
            b.poly([(ax + nx * w0 / 2, ay + ny * w0 / 2), (bx + nx * w1 / 2, by + ny * w1 / 2),
                    (bx - nx * w1 / 2, by - ny * w1 / 2), (ax - nx * w0 / 2, ay - ny * w0 / 2)], col, rim=(190, 46, 54), rim_k=.75)
    for k, s in enumerate((-1, 1) if depth < 4 else (rnd.choice((-1, 1)),)):
        dead_tree(b, ex, ey, ang + s * rnd.uniform(.35, .85) + (-math.pi / 2 - ang) * .12, length * rnd.uniform(.62, .80), width * .55, rnd, depth + 1, col)
    if depth < 3 and rnd.random() < .7:
        dead_tree(b, mx, my, ang + rnd.choice((-1, 1)) * rnd.uniform(.8, 1.3), length * .45, width * .34, rnd, depth + 2, col)


def cross(b, x, y, h, col=(9, 3, 11), tilt=0):
    b.poly([(x - 2, y), (x + 2, y), (x + 2 + tilt, y - h), (x - 2 + tilt, y - h)], col, rim_k=.7)
    b.poly([(x - 7 + tilt * .7, y - h + 5), (x + 7 + tilt * .7, y - h + 5), (x + 7 + tilt * .7, y - h + 9), (x - 7 + tilt * .7, y - h + 9)], col, rim_k=.7)


def stone(b, x, y, w, h, col=(11, 4, 13)):
    b.poly([(x, y), (x, y - h + w / 2), (x + w * .2, y - h + 2), (x + w / 2, y - h), (x + w * .8, y - h + 2), (x + w, y - h + w / 2), (x + w, y)], col, rim_k=.6)


def ruin(b, ax, floor):
    """What is left of the chapel: a tall lancet window with its tracery, one shoulder of the gable and a broken pier."""
    col = (10, 4, 13)
    rim = (188, 48, 56)

    def lancet(cx, sill, half, spring, apex, n=10):
        pts = [(cx - half, sill), (cx - half, spring)]
        for i in range(1, n):
            t = i / n
            pts.append((cx - half + half * t ** 1.7, spring - (spring - apex) * math.sin(t * math.pi / 2) ** 0.95))
        pts.append((cx, apex))
        pts += [(2 * cx - x, y) for x, y in pts[:-1]][::-1]
        return pts

    outer = poly_mask([(ax - 30, floor), (ax - 30, floor - 78), (ax - 22, floor - 96), (ax, floor - 122), (ax + 8, floor - 112),
                       (ax + 6, floor - 107), (ax + 15, floor - 101), (ax + 18, floor - 90), (ax + 27, floor - 80),
                       (ax + 22, floor - 74), (ax + 30, floor - 66), (ax + 30, floor)])
    opening = poly_mask(lancet(ax, floor - 24, 18, floor - 68, floor - 102))
    b.part(outer & ~opening, col, light=(30, 9, 26), brick=True, rim=rim)
    # tracery: a mullion, two sub-lancets and a ringed eye, the right light broken out
    yy, xx = np.mgrid[0:H, 0:W]
    bars = rect_mask(ax - 1, floor - 76, ax + 2, floor - 24)
    for cx in (ax - 9, ax + 10):
        arch = poly_mask(lancet(cx, floor - 58, 9, floor - 66, floor - 79)) & ~poly_mask(lancet(cx, floor - 56, 7, floor - 65, floor - 76))
        bars |= arch & (yy < floor - 62)
    eye = np.hypot(xx - ax, yy - (floor - 86))
    bars |= (eye <= 8) & (eye > 5.6)
    bars |= ((np.abs(xx - ax) < 1) | (np.abs(yy - (floor - 86)) < 1)) & (eye <= 6)
    bars &= opening & ~((xx > ax + 8) & (yy > floor - 66) & (yy < floor - 50))
    bars &= ~((xx > ax + 2) & (np.abs((yy - floor + 80) + (xx - ax) * 0.8) < 3))
    b.part(bars, col, rim=rim, rim_k=.8)
    b.rect(ax - 34, floor - 27, ax + 34, floor - 22, col, rim=rim)                       # sill
    for s, h in ((-1, 92), (1, 58)):                                                     # stepped buttresses
        x = ax + s * 34
        b.poly([(x - 6, floor), (x - 6, floor - h + 16), (x - 4, floor - h), (x + 4, floor - h), (x + 6, floor - h + 16), (x + 6, floor)],
               col, light=(30, 9, 26), brick=True, rim=rim)
        b.rect(x - 8, floor - h // 2, x + 9, floor - h // 2 + 3, col, rim=rim)
    b.pinnacle(ax - 34, floor - 92, 14, col, half=3)
    rnd = random.Random(12)
    for _ in range(9):                                                                   # fallen stone
        x, w = ax + rnd.randint(-52, 46), rnd.randint(5, 12)
        h = rnd.randint(3, 7)
        b.poly([(x, floor + 3), (x + 1, floor + 3 - h), (x + w - 2, floor + 2 - h), (x + w, floor + 3)], col, rim=rim, rim_k=.7)


def gargoyle(b, x, floor):
    """A winged watcher on its plinth at the cliff's lip, facing the castle."""
    col = (8, 2, 10)
    rim = (214, 60, 62)
    b.rect(x - 9, floor - 30, x + 10, floor + 8, (11, 4, 14), light=(30, 9, 26), brick=True, rim=rim)
    b.rect(x - 12, floor - 34, x + 13, floor - 29, col, rim=rim)
    g = floor - 34
    for flip, ox in ((1, -4),):                                                          # wings
        b.poly([(x + ox, g - 14), (x - 12, g - 34), (x - 24, g - 42), (x - 22, g - 30), (x - 30, g - 26), (x - 20, g - 22),
                (x - 24, g - 13), (x - 14, g - 15), (x - 12, g - 6), (x - 4, g - 4)], col, rim=rim)
    b.poly([(x - 9, g), (x - 10, g - 9), (x - 5, g - 17), (x + 3, g - 19), (x + 8, g - 14), (x + 6, g - 7), (x + 9, g - 3), (x + 9, g)], col, rim=rim)
    b.poly([(x + 2, g - 17), (x + 3, g - 25), (x + 8, g - 29), (x + 13, g - 26), (x + 17, g - 22), (x + 16, g - 19), (x + 10, g - 19), (x + 8, g - 15)], col, rim=rim)
    b.poly([(x + 4, g - 26), (x + 1, g - 35), (x + 7, g - 29)], col, rim=rim)
    b.poly([(x + 9, g - 28), (x + 10, g - 36), (x + 12, g - 27)], col, rim=rim)
    b.poly([(x + 7, g - 10), (x + 13, g - 8), (x + 12, g), (x + 9, g), (x + 9, g - 5)], col, rim=rim)
    b.put(x + 12, g - 24, (255, 150, 70))
    b.windows.append([x + 12, g - 24, 1, 1, 0])


def foreground(c):
    """The western cliff with its ruined chapel arch and graves, and the black ground along the bottom."""
    b = Build(c, 21)
    rnd = random.Random(77)
    L = c['fore']
    top = L['top']
    edge = L['edge']
    cliff = [(-4, H + 4), (-4, top - 8), (edge - 150, top - 4), (edge - 96, top + 8), (edge - 44, top), (edge, top + 4),
             (edge - 8, top + 26), (edge + 10, H + 4)]
    rock(b, cliff, base=(9, 3, 11), seed=15, rim=(150, 36, 48))
    ax = L['arch']
    ruin(b, ax, top + 4)
    gargoyle(b, L['gargoyle'], top - 1)
    for gxx, hh in L['crosses']:
        cross(b, gxx, top + 6 + rnd.randint(-2, 3), hh, tilt=rnd.randint(-3, 3))
    for gxx, ww, hh in L['stones']:
        stone(b, gxx, top + 8 + rnd.randint(-2, 3), ww, hh)
    dead_tree(b, L['tree'], top + 6, -math.pi / 2 - 0.10, 46, 11, random.Random(5))
    for x in range(edge - 140, edge - 2, 8):                              # iron fence at the drop
        for i in range(15):
            b.put(x, top + 2 - i, (8, 3, 10))
        b.put(x, top - 13, (170, 46, 52))
        b.put(x - 1, top - 11, (40, 10, 20)); b.put(x + 1, top - 11, (40, 10, 20))
    b.rect(edge - 142, top - 8, edge - 2, top - 7, (10, 4, 12), rim_k=.6)
    for x, h in L['pines']:
        pine(b, x, H + 8, h, (6, 2, 9), (110, 24, 40), x)
    # tufts along the cliff edge
    for x in range(0, edge, 3):
        yy = np.nonzero(b.img[:, x, 3])[0]
        yy = yy[yy > top - 14]
        if len(yy):
            for i in range(rnd.randint(0, 3)):
                b.put(x + rnd.randint(-1, 1), int(yy.min()) - i, (13, 4, 13))
    return b


def near_right(c):
    """Black pines closing the frame on the right, in front of the crag."""
    b = Build(c, 33)
    for x, h in c['right_pines']:
        pine(b, x, H + 10, h, (6, 2, 9), (110, 24, 40), x)
    return b


# ------------------------------------------------------------------------------------------------ small sprites
def bats():
    """Four wing poses, 23x13 each, side by side."""
    poses = [
        [(11, 5), (8, 0), (5, 1), (0, 0), (3, 4), (5, 4), (7, 6), (9, 6), (10, 8)],
        [(11, 5), (7, 4), (4, 3), (0, 4), (3, 6), (5, 5), (7, 7), (9, 6), (10, 8)],
        [(11, 5), (8, 5), (4, 6), (1, 9), (4, 8), (6, 9), (8, 7), (9, 8), (10, 8)],
        [(11, 5), (7, 7), (5, 9), (4, 12), (6, 10), (8, 10), (8, 8), (9, 9), (10, 8)],
    ]
    sheet = blank(23 * 4, 13)
    for i, half in enumerate(poses):
        im = Image.new('L', (23, 13), 0)
        d = ImageDraw.Draw(im)
        d.polygon(half + [(12, 8)] + [(22 - x, y) for x, y in half[::-1]], fill=255)
        d.rectangle([10, 4, 12, 9], fill=255)
        d.point([(10, 3), (12, 3), (10, 2), (12, 2)], fill=255)
        m = np.array(im) > 0
        sheet[:, i * 23:(i + 1) * 23][m] = (9, 2, 10, 255)
    return sheet


def bolts():
    """Three forked lightning bolts, 64x150 each."""
    sheet = blank(64 * 3, 150)
    for i in range(3):
        rnd = random.Random(90 + i)
        core = Image.new('L', (64, 150), 0)
        d = ImageDraw.Draw(core)

        def walk(x, y, n, w, spread):
            for _ in range(n):
                nx_, ny_ = x + rnd.uniform(-spread, spread), y + rnd.uniform(5, 11)
                nx_ = min(58, max(5, nx_))
                d.line([(x, y), (nx_, ny_)], fill=255, width=w)
                x, y = nx_, ny_
                if w > 1 and rnd.random() < .22:
                    walk(x, y, rnd.randint(4, 7), 1, 9)
                if y > 148:
                    break

        walk(32 + rnd.randint(-8, 8), 0, 20, 2, 7)
        m = np.array(core) > 0
        glow = m.copy()
        for _ in range(3):
            glow = glow | ~shift(~glow, 1, 0) | ~shift(~glow, -1, 0) | ~shift(~glow, 0, 1) | ~shift(~glow, 0, -1)
        part = sheet[:, i * 64:(i + 1) * 64]
        part[glow] = (232, 110, 160, 70)
        part[m] = (255, 232, 240, 255)
    return sheet


# ------------------------------------------------------------------------------------------------ the wordmark
def wordmark():
    """NOCTIS in blackletter built from stems with lozenge terminals. Returns a 240x72 RGBA image (GUI pixels)."""
    S = 4                                   # draw at 4x and take the majority: crisp, even edges
    gw, gh = 240, 72
    im = Image.new('L', (gw * S, gh * S), 0)
    d = ImageDraw.Draw(im)
    top, bot = 14, 52                       # cap height in GUI pixels
    T = 8                                   # stem width

    def poly(pts, v=255):
        d.polygon([(x * S, y * S) for x, y in pts], fill=v)

    def stem(x, y0=top, y1=bot, head=True, foot=True):
        poly([(x, y0 + 4), (x + T, y0 + 1), (x + T, y1 - 4), (x, y1 - 1)])
        if head:    # pointed lozenge head with a small spur to the left
            poly([(x - 3, y0 + 5), (x + 4, y0 - 3), (x + T + 1, y0 + 2), (x + 4, y0 + 8)])
        if foot:    # lozenge foot
            poly([(x - 1, y1 - 3), (x + 4, y1 - 8), (x + T + 3, y1 - 4), (x + 4, y1 + 3)])

    def letter_N(x):
        stem(x)
        poly([(x + T - 2, top + 5), (x + T + 5, top + 1), (x + 24, bot - 14), (x + 24, bot - 4), (x + 20, bot - 4)])
        stem(x + 20, foot=False)
        poly([(x + 19, bot - 6), (x + 29, bot - 6), (x + 24, bot + 2)])
        return 29

    def letter_O(x):
        outer = [(x, top + 9), (x + 6, top + 2), (x + 14, top - 5), (x + 22, top + 2), (x + 28, top + 9),
                 (x + 28, bot - 9), (x + 22, bot - 2), (x + 14, bot + 4), (x + 6, bot - 2), (x, bot - 9)]
        poly(outer)
        poly([(x + 8, top + 11), (x + 14, top + 5), (x + 20, top + 11), (x + 20, bot - 11), (x + 14, bot - 5), (x + 8, bot - 11)], 0)
        return 29

    def letter_C(x):
        poly([(x, top + 9), (x + 6, top + 2), (x + 14, top - 5), (x + 20, top + 1), (x + 27, top + 2), (x + 24, top + 14),
              (x + 20, top + 9), (x + 14, top + 5), (x + 8, top + 11), (x + 8, bot - 11), (x + 14, bot - 5), (x + 20, bot - 9),
              (x + 24, bot - 14), (x + 27, bot - 4), (x + 20, bot - 2), (x + 14, bot + 4), (x + 6, bot - 2), (x, bot - 9)])
        return 27

    def letter_T(x):
        poly([(x - 1, top + 2), (x + 4, top - 3), (x + 9, top), (x + 22, top), (x + 28, top - 4), (x + 27, top + 7),
              (x + 23, top + 9), (x + 3, top + 9), (x, top + 15), (x - 1, top + 9)])
        stem(x + 9, top + 6, head=False)
        return 27

    def letter_I(x):
        stem(x + 1)
        poly([(x + 9, top + 17), (x + 13, top + 20), (x + 9, top + 24)])
        return 12

    def letter_S(x):
        poly([(x + 1, top + 8), (x + 7, top + 1), (x + 13, top - 4), (x + 19, top + 1), (x + 25, top), (x + 23, top + 13),
              (x + 18, top + 8), (x + 13, top + 4), (x + 9, top + 8), (x + 9, top + 12), (x + 20, top + 17), (x + 26, top + 23),
              (x + 26, bot - 9), (x + 20, bot - 2), (x + 13, bot + 4), (x + 7, bot - 1), (x, bot + 1), (x + 3, bot - 13),
              (x + 8, bot - 8), (x + 13, bot - 5), (x + 18, bot - 9), (x + 18, bot - 15), (x + 7, top + 22), (x + 1, top + 16)])
        return 27

    letters = [letter_N, letter_O, letter_C, letter_T, letter_I, letter_S]
    widths = [29, 29, 27, 27, 12, 27]
    gap = 7
    x = (gw - (sum(widths) + gap * 5)) // 2
    positions = []
    for fn in letters:
        positions.append(x)
        x += fn(x) + gap
    small = np.array(im.resize((gw, gh), Image.BOX))
    m = small >= 118

    def grow(a, n=1):
        for _ in range(n):
            a = a | ~shift(~a, 1, 0) | ~shift(~a, -1, 0) | ~shift(~a, 0, 1) | ~shift(~a, 0, -1)
        return a

    out = blank(gw, gh)
    y, xx = np.mgrid[0:gh, 0:gw]
    # soft red glow behind the word
    glow = m.astype(float)
    k = np.array([math.exp(-(i / 4.0) ** 2) for i in range(-7, 8)])
    k /= k.sum()
    glow = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, glow)
    glow = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, glow)
    ga = np.floor(np.clip(glow * 1.9, 0, 1) * 8 + bayer(gh, gw)) / 8
    out[..., :3] = (150, 8, 30)
    out[..., 3] = (ga * 190).astype(np.uint8)
    # drop shadow, outline
    shadow = np.zeros_like(m)
    shadow[4:, 2:] = grow(m, 1)[:-4, :-2]
    out[shadow] = (8, 1, 6, 225)
    outline = grow(m, 2) & ~m
    out[grow(m, 2)] = (14, 2, 10, 255)
    inner_ring = grow(m, 1) & ~m
    out[inner_ring] = (96, 10, 24, 255)
    # face: bone at the top, falling to blood at the foot
    t = np.clip((y - (top - 3)) / (bot + 3 - (top - 3)), 0, 1)
    face = ramp([(255, 246, 232), (242, 222, 208), (222, 188, 180), (208, 140, 138), (196, 72, 74), (168, 24, 40), (122, 8, 30)], t * 1.02)
    out[..., :3][m] = face[m]
    out[..., 3][m] = 255
    # bevel
    hi = m & ~shift(m, 1, 1)
    lo = m & ~shift(m, -1, -1)
    out[..., :3][hi] = np.clip(out[..., :3][hi] * 1.0 + 70, 0, 255)
    out[..., :3][lo] = (out[..., :3][lo] * 0.55).astype(np.uint8)
    # the underline: a thin blade with a small blood moon at its middle
    cy = bot + 15
    cx = gw // 2

    def dot(px, py, col):
        if 0 <= px < gw and 0 <= py < gh:
            out[py, px] = (*col, 255)

    for i in range(10, 92):
        col = mix((224, 196, 188), (110, 14, 34), (i - 10) / 82)
        for s in (-1, 1):
            px = cx + s * i - (1 if s < 0 else 0)
            dot(px, cy, col)
            dot(px, cy + 1, (20, 2, 10))
            if i < 30:
                dot(px, cy - 1, mix((255, 240, 230), col, i / 30))
    for dy in range(-5, 6):
        for dx in range(-6, 6):
            rr = math.hypot(dx + 0.5, dy)
            if rr <= 3.4:
                col = mix((244, 96, 66), (140, 8, 32), min(1, math.hypot(dx + 2, dy + 2) / 7))
                dot(cx + dx, cy + dy, col)
            elif rr <= 4.6:
                dot(cx + dx, cy + dy, (20, 2, 10))
    return Image.fromarray(out, 'RGBA')


# ------------------------------------------------------------------------------------------------ compositions
def composition(name):
    """a: castle on the right against the moon (chosen). b: symmetric, moon behind the logo. c: castle on the left."""
    base = dict(moon=(646, 110), moon_r=82, castle=(664, 262), bridge_from=250,
                fore=dict(top=306, edge=304, arch=188, gargoyle=284, tree=112, crosses=[(146, 20), (240, 15)],
                          stones=[(124, 11, 15), (242, 9, 12), (96, 12, 16)],
                          pines=[(14, 150), (48, 120), (78, 84)]),
                right_pines=[(786, 74), (812, 104), (842, 132), (874, 150), (760, 50), (892, 120)])
    if name == 'b':
        base.update(moon=(448, 108), moon_r=92, castle=(454, 296), bridge_from=190)
        base['fore'] = dict(top=322, edge=280, arch=182, gargoyle=262, tree=250, crosses=[(146, 22), (232, 17)], stones=[(126, 11, 15), (214, 9, 12)],
                            pines=[(14, 150), (48, 120), (84, 96), (126, 66)])
    if name == 'c':
        base.update(moon=(620, 100), moon_r=70, castle=(246, 262), bridge_from=330)
        base['fore'] = dict(top=318, edge=190, arch=130, gargoyle=172, tree=166, crosses=[(96, 18)], stones=[(60, 11, 15)], pines=[(14, 150), (48, 120)])
        base['right_pines'] = [(690, 90), (726, 130), (762, 160), (804, 140), (850, 170)]
    return base


def build(c):
    layers = {}
    layers['sky'] = sky(c)
    layers['halo'] = halo(c['moon_r'], 4 * c['moon_r'] + 40)
    layers['moon'] = moon(c['moon_r'])
    layers['cloud_high'] = clouds(W, 132, 3, [(90, 34, 280, 15), (330, 96, 190, 9), (560, 18, 240, 10), (770, 70, 270, 17)],
                                  [(26, 8, 33), (44, 11, 43)], (108, 26, 54), 215)
    layers['cloud_low'] = clouds(W, 104, 14, [(130, 56, 250, 17), (452, 80, 210, 9), (640, 22, 210, 13), (600, 90, 190, 11), (860, 46, 130, 12)],
                                 [(19, 3, 20), (38, 6, 28)], (140, 27, 42), 238)
    far = range_layer(c, 12, 232, 112, (74, 17, 50), (112, 29, 52), (184, 58, 68))
    over(far, range_layer(c, 23, 268, 92, (48, 11, 41), (92, 23, 50), (176, 48, 58)))
    rt = random.Random(5)
    for tx, ty, n in ((318, 296, 16), (452, 303, 12), (566, 292, 7)):              # hamlets in the valley
        for _ in range(n):
            px, py = int(tx + rt.gauss(0, 14)), int(ty + rt.gauss(0, 4))
            roof = rt.randint(2, 4)
            far[py - roof:py + 1, px - 2:px + 3] = (30, 7, 28, 255)
            far[py - roof - 1, px - 1:px + 2] = (30, 7, 28, 255)
            far[py - 1, px - 1 + rt.randrange(3)] = rt.choice([(255, 164, 84, 255), (220, 100, 56, 255)])
    fw = forest(c, 41, lambda x: 318 + 14 * math.sin(x / 71.0) + 7 * math.sin(x / 23.0), 10, 26, 8, (30, 7, 28), (112, 28, 48))
    fade_bottom(fw.img, 320, 366, (60, 13, 36), 0.9)
    over(far, fw.img)
    layers['far'] = far
    cx_, g_ = c['castle']
    yy_, xx_ = np.mgrid[0:H, 0:W]
    glow = np.clip(1 - np.hypot((xx_ - cx_ - 40) / 230.0, (yy_ - g_ - 58) / 62.0), 0, 1) ** 1.3
    haze = blank()
    haze[..., :3] = (148, 34, 58)
    haze[..., 3] = (np.floor(glow * 9 + bayer(H, W)) / 9 * 200).astype(np.uint8)
    over(far, haze)
    cas = castle(c)
    layers['castle'] = cas.img
    br = bridge(c)
    layers['bridge'] = br.img
    nf = forest(c, 52, lambda x: 352 + 7 * math.sin(x / 47.0 + 2), 14, 34, 11, (14, 4, 17), (92, 22, 40))
    layers['wood'] = nf.img
    fg = foreground(c)
    over(fg.img, near_right(c).img)
    layers['fore'] = fg.img
    layers['mist_far'] = mist(512, 80, 6, (156, 46, 72), 178)
    layers['mist_near'] = mist(512, 72, 19, (130, 33, 58), 170)
    layers['bats'] = bats()
    layers['bolts'] = bolts()
    # lightning rim: the edges of castle and bridge that face the sky, in white rose
    flash = blank()
    for bb, cover in ((cas, br.img[..., 3] > 0), (br, np.zeros((H, W), bool))):
        a = bb.img[..., 3] > 0
        edge = bb.rimmask | (a & ~shift(a, 0, 1)) | (a & ~shift(a, 1, 0))
        near = edge | (a & (shift(edge, 0, 1) & shift(edge, 1, 0)))
        flash[edge & ~cover] = (255, 205, 214, 235)
        flash[near & ~edge & ~cover] = (255, 150, 176, 110)
    layers['flash'] = flash
    # only what can still be seen may flicker: later masonry hides windows that were painted before it
    windows = (visible(cas, cas.windows, br.img[..., 3] > 0) + visible(br, br.windows, fg.img[..., 3] > 0)
               + visible(fg, fg.windows, np.zeros((H, W), bool)))
    return layers, windows


def visible(b, windows, hidden):
    """Cuts each window rectangle into the runs of pixels that still show warm glass in the finished layer."""
    warm = (b.img[..., 0] >= 140) & (b.img[..., 1].astype(int) * 10 >= b.img[..., 2].astype(int) * 9) & (b.img[..., 3] > 0) & ~hidden
    out = []
    for x, y, w, h, g in windows:
        rows = []
        for yy in range(y, min(H, y + h)):
            xs = [xx for xx in range(x, min(W, x + w)) if warm[yy, xx]]
            run = (xs[0], xs[-1] - xs[0] + 1) if xs else None
            if rows and run and rows[-1][0] == run and rows[-1][1] + rows[-1][2] == yy:
                rows[-1][2] += 1
            elif run:
                rows.append([run, yy, 1])
        out += [[rx, ry, rw, rh, g] for (rx, rw), ry, rh in rows]
    return out


# layer -> parallax depth (art pixels of travel at the screen edge) in draw order; moving strips and sprites are placed by code
DEPTH = {'sky': 0.0, 'halo': 1.0, 'moon': 1.0, 'cloud_high': 1.6, 'far': 2.4, 'mist_far': 3.2, 'castle': 4.0,
         'bridge': 4.0, 'mist_near': 5.5, 'wood': 6.5, 'fore': 8.0}


def crop(img):
    """The smallest rectangle with something in it."""
    ys, xs = np.nonzero(img[..., 3])
    if not len(xs):
        return img[:1, :1], 0, 0
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    return img[y0:y1, x0:x1], x0, y0


def pack(c, layers, windows):
    """Crops each layer and describes where it goes. Returns (textures, scene)."""
    textures, place = {}, {}
    mx, my = c['moon']
    for name, img in layers.items():
        x = y = 0
        if name in ('castle', 'bridge', 'wood', 'fore', 'far', 'flash'):
            img, x, y = crop(img)
        elif name in ('halo', 'moon'):
            x, y = mx - img.shape[1] // 2, my - img.shape[0] // 2
        elif name == 'cloud_high':
            y = 26
        elif name == 'cloud_low':
            y = my - 52
        elif name == 'mist_far':
            y = c['castle'][1] - 2
        elif name == 'mist_near':
            y = H - 72
        textures[name] = img
        place[name] = [x, y, img.shape[1], img.shape[0]]
    scene = {'width': W, 'height': H, 'moon': [mx, my, c['moon_r']], 'layers': place, 'windows': windows, 'fall': c['fall']}
    return textures, scene


def save_png(img, path):
    Image.fromarray(img, 'RGBA').save(path, optimize=True)


def write(c):
    layers, windows = build(c)
    textures, scene = pack(c, layers, windows)
    TEX.mkdir(parents=True, exist_ok=True)
    total, mem = 0, 0
    for name, img in textures.items():
        p = TEX / (name + '.png')
        save_png(img, p)
        total += p.stat().st_size
        mem += img.shape[0] * img.shape[1] * 4
    lg = wordmark()
    lg.save(TEX / 'logo.png', optimize=True)
    total += (TEX / 'logo.png').stat().st_size
    mem += lg.width * lg.height * 4
    (TEX / 'scene.json').write_text(json.dumps(scene, separators=(',', ':')) + '\n', encoding='utf8', newline='\n')
    print(f'{len(textures) + 1} textures, {total / 1024:.0f} KB on disk, {mem / 1048576:.2f} MB decoded, {len(windows)} window rects')


# ------------------------------------------------------------------------------------------------ mocks
def render(textures, scene, logo, win_w, win_h, gui, t=7.0, mouse=(0.0, 0.0), buttons=True):
    """A still of what TitleScene.java draws, with stand-ins for the vanilla widgets."""
    s = max(win_h / 360.0, win_w / 880.0)
    canvas = blank()
    lay = scene['layers']

    def put(name, dx=0.0, dy=0.0, alpha=1.0):
        x, y, w, h = lay[name]
        over(canvas, textures[name], int(round(x + dx)), int(round(y + dy)), alpha)

    def par(name):
        return mouse[0] * DEPTH.get(name, 0), mouse[1] * DEPTH.get(name, 0) * 0.4

    def strip(name, scroll):
        x, y, w, h = lay[name]
        px, py = par(name)
        start = int(scroll + px) % w - w
        for xx in range(start, W, w):
            over(canvas, textures[name], xx, int(round(y + py)))

    put('sky')
    put('halo', *par('halo'))
    put('moon', *par('moon'))
    strip('cloud_high', t * 2.0)
    strip('cloud_low', -t * 4.0 + 300)
    put('far', *par('far'))
    strip('mist_far', t * 5.0)
    put('castle', *par('castle'))
    for x, y, w, h, g in scene['windows']:
        px, py = par('castle')
        if True:
            patch = np.zeros((h + 4, w + 4, 4), np.uint8)
            patch[:] = (255, 110, 40, 26)
            patch[2:-2, 2:-2] = (255, 186, 96, 120 + (g * 23) % 100)
            over(canvas, patch, int(x - 2 + px), int(y - 2 + py))
    fx, fy, fw_, fh = scene['fall']
    px, py = par('castle')
    for k in range(14):
        yy_ = (k * 29 + int(t * 46) + (k % 3) * 11) % fh
        xx_ = fx + (k * 3) % fw_
        over(canvas, np.full((min(6, fh - yy_), 1, 4), (255, 132, 108, 120), np.uint8), int(xx_ + px), int(fy + yy_ + py))
    put('bridge', *par('bridge'))
    strip('mist_near', -t * 7.0)
    put('wood', *par('wood'))
    put('fore', *par('fore'))
    rnd = random.Random(3)
    for i in range(6):
        f = (i + 2) % 4
        sprite = textures['bats'][:, f * 23:(f + 1) * 23]
        over(canvas, sprite, int(scene['moon'][0] - 120 + i * 34 + rnd.randint(-12, 12)), int(scene['moon'][1] - 10 + rnd.randint(-38, 40)))
    for i in range(70):
        ex, ey = rnd.randrange(W), rnd.randrange(150, 366)
        canvas[ey:ey + 1, ex:ex + 1] = (255, 120, 60, 255) if i % 3 else (190, 160, 160, 255)
    art = Image.fromarray(canvas, 'RGBA')
    sw, sh = int(round(896 * s)), int(round(372 * s))
    big = art.resize((sw, sh), Image.NEAREST)
    frame = big.crop(((sw - win_w) // 2, (sh - win_h) // 2, (sw - win_w) // 2 + win_w, (sh - win_h) // 2 + win_h)).convert('RGBA')
    gw, gh = math.ceil(win_w / gui), math.ceil(win_h / gui)
    ui = Image.new('RGBA', (gw, gh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)
    ui.alpha_composite(logo, (gw // 2 - logo.width // 2, 8))
    if buttons:
        top = gh // 4 + 32 + 24

        def button(x, y, w, label):
            d.rectangle([x, y, x + w - 1, y + 19], fill=(0, 0, 0, 255))
            d.rectangle([x + 1, y + 1, x + w - 2, y + 18], fill=(110, 110, 110, 255))
            d.line([(x + 1, y + 1), (x + w - 2, y + 1)], fill=(165, 165, 165, 255))
            d.text((x + w // 2 - d.textlength(label) // 2, y + 4), label, fill=(255, 255, 255, 255))

        y0 = gh // 4 + 32
        for i, label in enumerate(('Singleplayer', 'Multiplayer', 'Minecraft Realms', 'Mods')):
            button(gw // 2 - 100, y0 + 24 * i, 200, label)
        y1 = y0 + 24 * 3 + 36
        button(gw // 2 - 100, y1, 98, 'Options...')
        button(gw // 2 + 2, y1, 98, 'Quit Game')
        button(gw // 2 - 124, y1, 20, 'L')
        button(gw // 2 + 104, y1, 20, 'A')
        d.text((2, gh - 11), 'Minecraft 26.1.2', fill=(255, 255, 255, 255))
    frame.alpha_composite(ui.resize((gw * gui, gh * gui), Image.NEAREST).crop((0, 0, win_w, win_h)))
    return frame.convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mock')
    ap.add_argument('--comp', default='a')
    a = ap.parse_args()
    c = composition(a.comp)
    if a.comp == 'a':
        write(c)
    if a.mock:
        out = Path(a.mock)
        out.mkdir(parents=True, exist_ok=True)
        layers, windows = build(c)
        textures, scene = pack(c, layers, windows)
        logo = wordmark()
        for w, h, g in ((1280, 720, 3), (854, 480, 2), (1920, 1080, 4), (2560, 1080, 4), (1280, 720, 1), (1280, 720, 4)):
            render(textures, scene, logo, w, h, g).save(out / f'mock-{a.comp}-{w}x{h}-g{g}.png')
        render(textures, scene, logo, 1280, 720, 3, buttons=False).save(out / f'mock-{a.comp}-clean.png')
        logo.resize((logo.width * 4, logo.height * 4), Image.NEAREST).save(out / 'logo4x.png')


if __name__ == '__main__':
    main()
