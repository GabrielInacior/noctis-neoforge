"""Per-bloodline Blood Web art: backdrops, passive sigils and active seal frames.

Run from the project root:  python tools/ui_lines.py [--review DIR]

Sheets written (contract with WebScreen and Grimoire):
  textures/gui/web/backdrop_<line>.png  640x400  the bloodline's world behind the web, drawn at 320x200 and
                                                 doubled so every scene shares one chunky 2x pixel scale
  textures/gui/sigils_<line>.png        400x16   25 icons of 16x16: 0..7 pact talents, 8..11 unused,
                                                 12..15 general talents, 16..19 power upgrades,
                                                 20..24 the five pact powers (Powers.NAMES[pact][0..4])
  textures/gui/web/seal_<pact>.png      102x34   large octagon seal for powers and arts: locked, open, taken
  textures/gui/web/seal_lines.png       102x(34*lines) the same seal recoloured per bloodline, one row per line
  textures/gui/web/talent_<pact>.png    60x20    small seal for talent nodes: locked, open, taken
  textures/gui/web/talent_lines.png     60x(20*lines) the small seal per bloodline

Reuses the glyph engine and ramps of tools/ui.py (imported, never modified). Pillow and numpy only.
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui  # noqa: E402
from ui import (Glyph, R, _set, line, disc, ringp, poly, mirror, drop, orb, star, crescent,  # noqa: E402
                tone_ramp, slashes, up, Font, blade)
from atelier import rgb, ROOT, TEX  # noqa: E402
from palette import LINES  # noqa: E402

GUI = TEX / 'gui'
KEYS = list(LINES)
PACT_OF = ui.LINE_PACT   # pact of each line (the 5th werewolf line, bjorn, is index 12): never i // 4

# ============================================================================================
#                                          BACKDROPS
# ============================================================================================
W, H = 320, 200


def hx(c):
    return np.array(rgb(c)[:3], float)


def ramp8(base, light=None, shadow='#1c1234', night='#07050b'):
    """Eight tones from near black to a warm highlight: 0..2 shadow, 5 the base, 7 the highlight.
    Shadows drift toward a cold violet, so every scene shares the same night."""
    b, n, s = hx(base), hx(night), hx(shadow)
    lt = hx(light) if light else b + (np.array([255, 246, 226]) - b) * .55
    mid = b * .42 + s * .5
    anchors = {0: n, 3: mid, 5: b, 7: lt}
    out = []
    keys = sorted(anchors)
    for t in range(8):
        for a, c in zip(keys, keys[1:]):
            if a <= t <= c:
                f = (t - a) / (c - a)
                out.append(np.clip(anchors[a] * (1 - f) + anchors[c] * f, 0, 255))
                break
    return np.array(out)


class Scene:
    """A 320x200 painting stored as (ramp, tone) per pixel. Lights raise tones in clean bands,
    the centre is pushed into shadow, emissive pixels ignore both, then it is doubled."""

    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.ramps, self.names = [], {}
        self.Rm = np.zeros((H, W), np.int16)
        self.T = np.zeros((H, W))
        self.E = np.zeros((H, W), bool)
        self.lights, self.halos = [], []
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(float)
        self.ramp('void', '#120c1a')

    # ---- palette
    def ramp(self, key, base, **kw):
        self.names[key] = len(self.ramps)
        self.ramps.append(ramp8(base, **kw))
        return key

    # ---- masks
    def rect(self, x0, y0, x1, y1):
        return (self.xx >= x0) & (self.xx < x1) & (self.yy >= y0) & (self.yy < y1)

    def ellipse(self, cx, cy, rx, ry):
        return ((self.xx - cx) / max(rx, .01)) ** 2 + ((self.yy - cy) / max(ry, .01)) ** 2 <= 1

    def ring(self, cx, cy, rx, ry, w=1.0):
        e = np.sqrt(((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2)
        return np.abs(e - 1) * min(rx, ry) <= w / 2

    def polygon(self, pts):
        im = Image.new('L', (W, H))
        ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
        return np.array(im) > 0

    def seg(self, x0, y0, x1, y1, w=1):
        im = Image.new('L', (W, H))
        ImageDraw.Draw(im).line([(x0, y0), (x1, y1)], fill=255, width=w)
        return np.array(im) > 0

    def arch(self, cx, y0, w, h, k=1.0):
        """A pointed (gothic) arch: two circle arcs of radius k*w meeting at the apex."""
        r = k * w
        half = w / 2
        ya = y0 + math.sqrt(max(0, r * r - (r - half) ** 2))
        body = self.rect(cx - half, ya, cx + half, y0 + h)
        top = ((self.xx - (cx + half - r)) ** 2 + (self.yy - ya) ** 2 <= r * r) & \
              ((self.xx - (cx - half + r)) ** 2 + (self.yy - ya) ** 2 <= r * r) & (self.yy >= y0) & (self.yy < ya)
        return body | top

    def round_arch(self, cx, y0, w, h):
        half = w / 2
        return self.rect(cx - half, y0 + half, cx + half, y0 + h) | (self.ellipse(cx, y0 + half, half, half) & (self.yy <= y0 + half))

    # ---- painting
    def put(self, mask, ramp, tone, emit=False):
        mask = mask & True
        self.Rm[mask] = self.names[ramp]
        self.T[mask] = tone[mask] if isinstance(tone, np.ndarray) else tone
        self.E[mask] = emit

    def add(self, mask, delta):
        self.T[mask] += delta[mask] if isinstance(delta, np.ndarray) else delta

    def px(self, x, y, ramp, tone, emit=False):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.Rm[y, x] = self.names[ramp]
            self.T[y, x] = tone
            self.E[y, x] = emit

    def light(self, x, y, r, k=2.0, halo=None, alpha=.22):
        self.lights.append((x, y, r, k))
        if halo:
            self.halos.append((x, y, r * .8, hx(halo), alpha * .6))

    # ---- render
    def render(self, vignette=2.6, cx=160, cy=104):
        t = self.T.copy()
        lit = np.zeros((H, W))
        for x, y, r, k in self.lights:
            d = np.hypot(self.xx - x, (self.yy - y) * 1.1)
            lit += k * np.clip(1 - d / r, 0, 1) ** 1.3
        t += np.where(self.E, 0, lit)
        e = np.sqrt(((self.xx - cx) / 150) ** 2 + ((self.yy - cy) / 96) ** 2)
        shade = vignette * np.clip((.95 - e) / .62, 0, 1) ** 1.1
        # the shade steps down in whole tones with a 2x2 ordered dither at each step, so the dark
        # centre fades in like a painted vignette instead of a blob, and materials keep clean tones
        bayer = np.array([[.2, .7], [.95, .45]])[self.yy.astype(int) % 2, self.xx.astype(int) % 2]
        shade = np.floor(shade + bayer)
        t -= np.where(self.E, np.floor(shade * .5), shade)
        idx = np.clip(np.floor(t + .5), 0, 7).astype(int)
        pal = np.stack(self.ramps)
        out = pal[self.Rm, idx]
        # the centre also loses a little colour so the web's lines read on top
        sat = np.clip((.8 - e) / .5, 0, 1)[..., None] * .3
        grey = out.mean(axis=2, keepdims=True)
        out = out + (grey - out) * sat
        for x, y, r, col, a in self.halos:
            d = np.hypot(self.xx - x, self.yy - y)
            band = (np.ceil(np.clip(1 - d / r, 0, 1) * 4) / 4) ** 1.6
            f = (a * band * ~self.E)[..., None]
            out = out + (col - out) * f
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
        return im.resize((W * 2, H * 2), Image.NEAREST)


# ------------------------------------------------------------------------------- scene parts

def bricks(s, mask, ramp, tone, bw=14, bh=6, var=.6, seed=0, mortar=-1.2, lip=.7):
    """Ashlar courses inside a mask: offset rows, a lit top lip and a dark mortar line."""
    rnd = random.Random(seed)
    T = np.full((H, W), float(tone))
    for row in range(H // bh + 1):
        y0 = row * bh
        off = (row % 2) * bw // 2
        for col in range(-1, W // bw + 2):
            x0 = col * bw - off
            v = rnd.choice([0, 0, 0, var, -var])
            T[y0:y0 + bh, max(0, x0):max(0, x0 + bw)] += v
        T[y0:y0 + 1, :] += lip
        if y0 + bh - 1 < H:
            T[y0 + bh - 1, :] = tone + mortar
        for col in range(-1, W // bw + 2):
            x = col * bw - off + bw - 1
            if 0 <= x < W:
                T[y0:y0 + bh, x] = tone + mortar
    s.put(mask, ramp, T)


def planks(s, mask, ramp, tone, pw=9, vertical=True, seed=0, var=.5):
    rnd = random.Random(seed)
    T = np.full((H, W), float(tone))
    n = (W if vertical else H) // pw + 1
    for i in range(n):
        v = rnd.choice([0, var, -var, 0])
        if vertical:
            if i * pw >= W:
                break
            T[:, i * pw:(i + 1) * pw] += v
            T[:, i * pw] = tone - 1.2
            T[:, min(W - 1, i * pw + 1)] += .6
            for k in range(rnd.randint(0, 2)):
                y = rnd.randrange(H)
                T[y:y + 2, i * pw + 3:i * pw + 5] = tone - .9
        else:
            if i * pw >= H:
                break
            T[i * pw:(i + 1) * pw, :] += v
            T[i * pw, :] = tone - 1.2
            T[min(H - 1, i * pw + 1), :] += .6
    s.put(mask, ramp, T)


def pillar(s, x, w, y0, y1, ramp, tone=3, cap=True):
    """A round column: lit left third, base tone, a dark core shadow on the right."""
    xs = s.xx - x
    u = xs / max(1, w - 1)
    T = tone + np.select([u < .2, u < .45, u < .8], [1.2, .6, 0], -1.0)
    s.put(s.rect(x, y0, x + w, y1), ramp, T)
    if cap:
        for (yy, hh) in ((y0, 3), (y1 - 4, 4)):
            m = s.rect(x - 2, yy, x + w + 2, yy + hh)
            s.put(m, ramp, tone + np.where(s.yy == yy, 1.3, np.where(s.xx > x + w - 1, -.6, .3)))
        s.put(s.rect(x - 2, y0 + 3, x + w + 2, y0 + 4), ramp, tone - 1.3)


def floor_tiles(s, y0, ramp, tone, ramp2=None, vx=160, depth=46, tile=.36, seam=True, var=0):
    """A true perspective floor from y0 down: the horizon sits `depth` rows above y0, square
    tiles shrink toward it and every seam converges on (vx, horizon)."""
    m = s.rect(0, y0, W, H)
    dz = np.maximum(s.yy - (y0 - depth), 1)
    z, u = 150 / dz / tile, (s.xx - vx) / dz / tile
    T = tone + (s.yy - y0) / (H - y0) * 1.0
    s.put(m, ramp, T)
    ti, tj = np.floor(z), np.floor(u)
    if ramp2:
        s.put(m & ((ti + tj) % 2 == 1), ramp2, T)
    if var:
        h = (ti * 7 + tj * 13) % 5
        s.add(m & (h == 0), var)
        s.add(m & (h == 1), -var)
    if seam:
        wz, wu = 150 / dz ** 2 / tile, 1 / dz / tile
        s.add(m & ((z % 1 < wz) | (u % 1 < wu)), -1)
    s.put(s.rect(0, y0, W, y0 + 1), ramp, tone + 1.4)


def drape(s, x0, x1, y0, y1, ramp, tone=3, tie=.62, toward=-1, folds=4):
    """A heavy curtain hanging from a rod, cinched at `tie` of its height and pulled toward a side
    (-1 left, +1 right). Folds are vertical stripes of light and shadow that follow the cinch."""
    w0 = x1 - x0
    ty = y0 + (y1 - y0) * tie
    for y in range(int(y0), int(y1)):
        if y < ty:
            f = (y - y0) / (ty - y0)
            w = w0 * (1 - .55 * f ** 1.6)
        else:
            f = (y - ty) / (y1 - ty)
            w = w0 * (.45 + .4 * f ** .8)
        a = x0 if toward < 0 else x1 - w
        for x in range(int(round(a)), int(round(a + w))):
            if not (0 <= x < W and 0 <= y < H):
                continue
            u = (x - a) / max(1, w)
            ph = math.sin(u * folds * 2 * math.pi + .6)
            t = tone + (1.1 if ph > .55 else .3 if ph > -.1 else -.6 if ph > -.7 else -1.3)
            if abs(y - ty) < 1.5:
                t = tone - 1.4
            s.Rm[y, x] = s.names[ramp]
            s.T[y, x] = t
            s.E[y, x] = False
    # the tasselled tie-back
    tx = x0 + w0 * .45 * .5 if toward < 0 else x1 - w0 * .45 * .5
    return tx, ty


def flame(s, x, y, size=1, ramp='flame'):
    """A small flame whose base sits at (x, y)."""
    if size <= 1:
        s.px(x, y, ramp, 5, True)
        s.px(x, y - 1, ramp, 7, True)
        s.px(x, y - 2, ramp, 6, True)
    else:
        for dy, ws in enumerate((1, 1, 1, 0, 0)):
            for dx in range(-ws, ws + 1):
                s.px(x + dx, y - dy, ramp, 7 if abs(dx) == 0 and dy in (1, 2) else 5 if dy == 0 else 6, True)
        s.px(x, y - 5, ramp, 5, True)


def candle(s, x, y, h, wax='wax', fl='flame', light=24, k=1.4, halo='#ff9a40', alpha=.18):
    s.put(s.rect(x, y - h, x + 2, y), wax, 5)
    s.put(s.rect(x + 1, y - h, x + 2, y), wax, 3.6)
    s.px(x, y - h, wax, 6.5)
    flame(s, x, y - h - 1, 1, fl)
    if light:
        s.light(x, y - h - 2, light, k, halo, alpha)


def candelabra(s, x, y, metal, wax='wax', fl='flame', arms=2, h=26, halo='#ff9a40'):
    """A standing candelabrum: foot, stem, curled arms and arms*2+1 candles."""
    s.put(s.polygon([(x - 5, y), (x + 6, y), (x + 2, y - 3), (x - 1, y - 3)]), metal, 3.5)
    s.put(s.rect(x, y - h, x + 1, y - 3), metal, 4.5)
    s.put(s.rect(x + 1, y - h, x + 2, y - 3), metal, 3)
    for k in (8, 16):
        s.put(s.rect(x - 1, y - k, x + 3, y - k + 1), metal, 5)
    tops = [(x, y - h)]
    for i in range(1, arms + 1):
        dx = 5 * i
        ay = y - h + 3 + i
        for sgn in (-1, 1):
            ex = x + sgn * dx
            for xx in range(min(x, ex), max(x, ex) + 1):
                s.px(xx, ay, metal, 4)
            s.put(s.rect(ex, ay - 4 + i, ex + 1, ay), metal, 4.5)
            tops.append((ex, ay - 4 + i))
    for tx, ty in tops:
        s.put(s.rect(tx - 1, ty, tx + 2, ty + 1), metal, 5.5)
        candle(s, tx, ty, 4, wax, fl, 0)
    s.light(x, y - h - 4, 42, 1.9, halo, .16)


def stars(s, mask, n, seed, ramp, tones=(4, 5, 7)):
    rnd = random.Random(seed)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return
    for _ in range(n):
        i = rnd.randrange(len(xs))
        t = rnd.choice(tones)
        s.px(xs[i], ys[i], ramp, t, True)
        if t == 7 and rnd.random() < .4:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                s.px(xs[i] + dx, ys[i] + dy, ramp, 4, True)


def skull(s, x, y, ramp, tone=5):
    """A 5x5 skull, eyes and nose cut dark."""
    rows = ['.###.', '#####', '#.#.#', '#####', '.#.#.']
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c == '#':
                t = tone + (.8 if j == 0 or i == 0 else -.8 if i == 4 else 0)
                s.px(x + i, y + j, ramp, t)
            elif j == 2:
                s.px(x + i, y + j, ramp, 0.4)


def round_shield(s, cx, cy, r, ramp, rim, tone=3.5, boss='iron', pattern=0):
    m = s.ellipse(cx, cy, r, r)
    d = np.hypot(s.xx - cx, s.yy - cy)
    ang = np.arctan2(s.yy - cy, s.xx - cx)
    T = tone + np.where((s.xx - cx) + (s.yy - cy) < -r * .5, .8, np.where((s.xx - cx) + (s.yy - cy) > r * .6, -.8, 0))
    if pattern == 1:
        T = T + np.where(np.sin(ang * 2) > 0, .9, -.3)
    elif pattern == 2:
        T = T + np.where(np.abs(s.xx - cx) < r * .25, 1.0, 0)
    s.put(m, ramp, T)
    s.put(m & (d > r - 1.2), rim, np.where(s.yy < cy, 4.5, 3))
    s.put(s.ellipse(cx, cy, r * .3, r * .3), boss, np.where(s.xx + s.yy < cx + cy, 5.5, 4))


def banner(s, x, y, w, h, ramp, tone=3.5, tatter=True, seed=0, pole='wood', emblem=None):
    rnd = random.Random(seed)
    s.put(s.rect(x - 2, y - 1, x + w + 2, y + 1), pole, 4)
    for xx in range(x, x + w):
        hh = h - (rnd.randint(0, 5) if tatter else (abs(xx - (x + w / 2)) < 2) * 0 + (0 if abs(xx - x - w / 2) > w / 4 else 4))
        if not tatter:
            hh = h - int(4 * (1 - abs(xx - x - (w - 1) / 2) / (w / 2)))
        u = (xx - x) / max(1, w - 1)
        t = tone + (1 if u < .15 else -.8 if u > .8 else math.sin(u * 9) * .4)
        s.put(s.rect(xx, y + 1, xx + 1, y + hh), ramp, t)
    s.put(s.rect(x, y + 1, x + w, y + 3), ramp, tone - 1)
    if emblem:
        emblem(x + w / 2, y + h / 2 - 2)


def chain(s, x, y0, y1, ramp, tone=4):
    for y in range(int(y0), int(y1)):
        k = (y - int(y0)) % 4
        if k in (0, 2):
            s.px(x, y, ramp, tone + (k == 0) * .6)
            s.px(x + 1, y, ramp, tone - 1)
        elif k == 1:
            s.px(x - 1 + 0, y, ramp, tone)
            s.px(x + 2, y, ramp, tone - 1.2)
        else:
            s.px(x, y, ramp, tone - .5)


# ------------------------------------------------------------------------------------ scenes

def scene_vesper():
    s = Scene(11)
    s.ramp('wall', '#5a1426', shadow='#1a0a1e')
    s.ramp('damask', '#7a1a30', shadow='#1a0a1e')
    s.ramp('wood', '#5c3220')
    s.ramp('gold', '#d8a040', light='#fff0b0')
    s.ramp('drape', '#b01630', shadow='#1c0818')
    s.ramp('marble', '#4a3a48')
    s.ramp('marble2', '#2a1622')
    s.ramp('glass', '#4a64a8', light='#cfe0ff', shadow='#0c1030')
    s.ramp('wax', '#e8dcc0')
    s.ramp('flame', '#ff9030', light='#fff6c0')
    s.ramp('iron', '#3a3440')
    # damask wallpaper: a repeating lily-like lozenge pattern one tone above the ground
    s.put(s.rect(0, 0, W, 150), 'wall', 1.6)
    u, v = s.xx % 16, s.yy % 20
    lily = (np.abs(u - 8) + np.abs(v - 10) * .8 < 6) & ~(np.abs(u - 8) + np.abs(v - 10) * .8 < 4.5)
    lily |= (np.abs(u - 8) < 1) & (np.abs(v - 10) < 3)
    s.put(s.rect(0, 0, W, 150) & lily, 'damask', 2.2)
    # crown moulding and a gilt picture rail
    s.put(s.rect(0, 22, W, 26), 'wood', 2.6)
    s.put(s.rect(0, 22, W, 23), 'gold', 3.4)
    # wainscot panels
    s.put(s.rect(0, 120, W, 152), 'wood', 2.4)
    s.put(s.rect(0, 120, W, 122), 'wood', 3.6)
    for px_ in range(4, W, 26):
        s.put(s.rect(px_, 126, px_ + 20, 147), 'wood', 1.8)
        s.put(s.rect(px_, 126, px_ + 20, 127), 'wood', 1.0)
        s.put(s.rect(px_, 146, px_ + 20, 147), 'wood', 3.2)
    floor_tiles(s, 152, 'marble', 2.2, 'marble2')
    # tall moonlit windows, one per side, with crimson drapes cinched back
    for side, cx in ((-1, 40), (1, 280)):
        s.put(s.arch(cx, 34, 44, 96, .9), 'wood', 2.5)
        win = s.arch(cx, 37, 38, 90, .9)
        g = 3.2 + (130 - s.yy) / 90 * 1.6
        s.put(win, 'glass', g, True)
        # leading: a mullion, a transom and diamond quarries
        q = (((s.xx - cx) + (s.yy)) % 8 == 0) | (((s.xx - cx) - (s.yy)) % 8 == 0)
        s.put(win & q, 'glass', 1.8, True)
        s.put(win & (np.abs(s.xx - cx) < 1.5), 'wood', 2)
        s.put(win & (np.abs(s.yy - 70) < 1), 'wood', 2)
        s.put(s.rect(cx - 25, 127, cx + 25, 132), 'wood', 3.5)
        s.put(s.rect(cx - 25, 127, cx + 25, 128), 'gold', 4)
        # rod and finials
        s.put(s.rect(cx - 34, 30, cx + 34, 32), 'gold', 4.5)
        for fx in (cx - 35, cx + 34):
            s.put(s.ellipse(fx, 31, 2, 2), 'gold', 5)
        drape(s, cx - 33, cx - 8, 32, 150, 'drape', 3, .6, -1, 3)
        drape(s, cx + 8, cx + 33, 32, 150, 'drape', 3, .6, 1, 3)
        # valance with swags
        for i in range(-32, 33):
            hgt = 9 + int(4 * abs(math.sin((i + 32) / 64 * math.pi * 2)))
            t = 3.6 - (hgt - 9) * .3
            s.put(s.rect(cx + i, 32, cx + i + 1, 32 + hgt), 'drape', t)
            s.px(cx + i, 32 + hgt, 'gold', 4 if i % 2 else 5)
        s.light(cx, 60, 60, 1.3, None)
    # candelabra on the floor beside the windows
    for x in (86, 234):
        candelabra(s, x, 168, 'gold', arms=2, h=30)
    # gilt portraits between window and centre, nearly lost in shadow
    for cx in (110, 210):
        s.put(s.rect(cx - 12, 52, cx + 12, 86), 'gold', 3)
        s.put(s.rect(cx - 12, 52, cx + 12, 53), 'gold', 4.2)
        s.put(s.rect(cx - 10, 54, cx + 10, 84), 'marble2', 1.5)
        s.put(s.ellipse(cx, 66, 5, 6), 'damask', 2.2)
        s.put(s.rect(cx - 7, 72, cx + 7, 84) & s.ellipse(cx, 84, 8, 10), 'damask', 2)
    # a chandelier hangs dark in the middle
    s.put(s.rect(159, 0, 161, 30), 'iron', 2.5)
    s.put(s.ellipse(160, 34, 26, 4) & ~s.ellipse(160, 33, 23, 2.5), 'gold', 3)
    for i in range(-3, 4):
        candle(s, 160 + i * 7, 31, 3, 'wax', 'flame', 18, .8, '#ff9a40', .08)
    # a long red carpet runner into the dark
    runner = s.polygon([(146, 152), (174, 152), (214, 200), (106, 200)])
    s.put(runner, 'drape', 2 + (s.yy - 152) / 48 * 1.2)
    s.put(runner & (np.abs((s.yy - 152) % 9) < 1), 'gold', 2.4)
    return s


def brazier(s, x, y, metal, fire='fire', h=22, w=9, halo='#ff7a30', k=2.2, r=56):
    """A tall iron brazier: tripod legs, a bowl and a heap of flame."""
    for dx in (-4, 0, 4):
        s.put(s.seg(x + dx * .4, y - h + 4, x + dx, y, 1), metal, 3 if dx > 0 else 4)
    bowl = s.ellipse(x, y - h, w, 4) & (s.yy >= y - h)
    s.put(bowl, metal, np.where(s.xx < x, 4.5, 3))
    s.put(s.rect(x - w, y - h - 1, x + w + 1, y - h + 1), metal, 5)
    for i in range(-w + 2, w - 1):
        top = int(3 + 6 * (1 - abs(i) / w) + (i * 7 % 3))
        for j in range(top):
            t = 7 if j < top * .4 and abs(i) < w * .5 else 6 if j < top * .7 else 5
            s.px(x + i, y - h - 1 - j, fire, t if (i + j) % 5 else t - 1, True)
    for ex, ey in ((x - 3, y - h - 14), (x + 2, y - h - 17), (x + 5, y - h - 12)):
        s.px(ex, ey, fire, 6, True)
    s.light(x, y - h - 4, r, k, halo, .2)


def moon(s, cx, cy, r, ramp, craters=True, halo='#c8d8ff'):
    m = s.ellipse(cx, cy, r, r)
    d = np.hypot(s.xx - cx + r * .25, s.yy - cy + r * .25) / r
    s.put(m, ramp, 7 - np.floor(np.clip(d, 0, 1.3) * 2.2), True)
    if craters:
        rnd = random.Random(int(cx * 7 + cy))
        for _ in range(int(r / 2.5)):
            a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, r * .75)
            ccx, ccy, cr = cx + math.cos(a) * rr, cy + math.sin(a) * rr, rnd.uniform(r * .06, r * .16)
            c = s.ellipse(ccx, ccy, cr, cr) & m
            s.add(c, -1)
            s.add(c & ~s.ellipse(ccx + .8, ccy + .8, cr, cr), 1.6)
    s.halos.append((cx, cy, r * 2.2, hx(halo), .14))


def stone_block(s, pts, ramp, tone=3, seed=0, lit=-1):
    """A rough megalith: polygon with a lit left face and a darker right face."""
    m = s.polygon(pts)
    xs = [p[0] for p in pts]
    mid = (min(xs) + max(xs)) / 2
    rnd = random.Random(seed)
    T = tone + np.where(s.xx < mid - 2, 1 if lit < 0 else -.8, np.where(s.xx > mid + 2, -.8 if lit < 0 else 1, 0))
    s.put(m, ramp, T)
    for _ in range(3):
        x0 = rnd.uniform(min(xs) + 2, max(xs) - 2)
        y0 = rnd.uniform(min(p[1] for p in pts) + 6, max(p[1] for p in pts) - 4)
        s.add(m & s.seg(x0, y0, x0 + rnd.uniform(-3, 3), y0 + rnd.uniform(3, 7)), -1.2)
    return m


def trunk(s, x, w, y0, y1, ramp, tone=3, roots=True, seed=0):
    for y in range(int(y0), int(y1)):
        f = (y - y0) / (y1 - y0)
        ww = w * (1 + (max(0, f - .75) * 2.4) ** 2 if roots else 1)
        a = x - ww / 2 + math.sin(y / 11 + seed) * 1.5
        for xx in range(int(a), int(a + ww)):
            u = (xx - a) / ww
            stripe = math.sin(u * 13 + y * .05 + seed) > .65
            t = tone + (1 if u < .25 else -1 if u > .72 else 0) - (stripe * .9)
            if 0 <= xx < W and 0 <= y < H:
                s.Rm[y, xx] = s.names[ramp]
                s.T[y, xx] = t
                s.E[y, xx] = False


def canopy(s, x0, x1, base, ramp, tone=2.5, seed=0, depth=3):
    """A hanging mass of leaves: dark above, layered clumps along the lower edge, each lit on its
    upper left with a few leaf flecks, back rows darker than front rows."""
    rnd = random.Random(seed)
    s.put(s.rect(x0, 0, x1, base - 6), ramp, tone - 1.2)
    for row in range(depth):
        y = base - (depth - 1 - row) * 7
        x = x0 - rnd.uniform(0, 8)
        while x < x1 + 8:
            r = rnd.uniform(5, 9)
            cy = y + rnd.uniform(-3, 3)
            t = tone - (depth - 1 - row) * .7
            m = s.ellipse(x, cy, r, r * .85)
            lit = s.ellipse(x - r * .3, cy - r * .35, r * .75, r * .6)
            s.put(m, ramp, np.where(lit, t + .9, np.where(s.yy > cy + r * .35, t - .9, t)))
            for _ in range(3):
                fx, fy = x + rnd.uniform(-r * .6, r * .3), cy + rnd.uniform(-r * .6, 0)
                s.px(fx, fy, ramp, t + 1.7)
            x += r * rnd.uniform(1.1, 1.5)


def scene_strigoi():
    s = Scene(21)
    s.ramp('stone', '#5b6450', shadow='#141a16')
    s.ramp('niche', '#1a1f18', shadow='#06080a')
    s.ramp('bone', '#c8bc98', shadow='#2a261c')
    s.ramp('rot', '#7fd44a', light='#e8ffb0', shadow='#0e2410')
    s.ramp('moss', '#4c6a2c', shadow='#10180c')
    s.ramp('wax', '#b8b49a')
    s.ramp('root', '#4a3a2a')
    bricks(s, s.rect(0, 0, W, 158), 'stone', 2.2, 12, 7, .5, 3)
    # a barrel vault overhead and a receding arched passage in the middle
    s.put(s.rect(0, 0, W, 30), 'stone', 1.4 + (s.yy / 30) * .8)
    for x in range(0, W, 20):
        s.put(s.rect(x, 0, x + 3, 30), 'stone', 3)
    s.put(s.rect(0, 28, W, 32), 'stone', 3.2)
    for k, (w, t) in enumerate(((120, 1.4), (90, .9), (64, .5), (40, .2))):
        s.put(s.round_arch(160, 40 + k * 12, w, 118 - k * 12), 'stone', t + 1.2)
        s.put(s.round_arch(160, 43 + k * 12, w - 6, 115 - k * 12), 'niche', t)
    # ossuary walls: niches stacked with skulls and long bones
    for side in (-1, 1):
        for row in range(4):
            for col in range(3):
                x0 = 8 + col * 26 if side < 0 else W - 8 - 22 - col * 26
                y0 = 36 + row * 30
                n = s.round_arch(x0 + 11, y0, 22, 24)
                s.put(s.round_arch(x0 + 11, y0 - 2, 26, 28), 'stone', 3.4)
                s.put(n, 'niche', 1 + (s.yy - y0) / 24)
                for b in range(3):
                    by = y0 + 20 - b * 3
                    s.put(s.rect(x0 + 2, by, x0 + 20, by + 2), 'bone', 3.5 - b * .2)
                    for ex in (x0 + 1, x0 + 19):
                        s.put(s.ellipse(ex, by + .5, 1.6, 1.6), 'bone', 4.5)
                for k in range(3 if col != 1 else 2):
                    skull(s, x0 + 2 + k * 7 + (col == 1) * 3, y0 + 9, 'bone', 4.2)
    # rot candles: sickly green flames on skull sconces, moss creeping up the walls
    for x, y in ((92, 112), (228, 112), (40, 162), (280, 162), (110, 168), (210, 168)):
        s.put(s.rect(x - 2, y, x + 3, y + 2), 'bone', 3.5)
        candle(s, x, y, 5, 'wax', 'rot', 34, 1.4, '#9cff5a', .08)
    moss = s.rect(0, 140, W, 160) & (np.sin(s.xx / 5) * 4 + np.sin(s.xx / 2.3) * 2 + 150 < s.yy)
    s.put(moss, 'moss', 2.5)
    rnd = random.Random(4)
    for _ in range(16):
        x = rnd.randrange(0, W)
        ln = rnd.randint(8, 30)
        for y in range(30, 30 + ln):
            s.px(x + int(math.sin(y / 4 + x) * 1.2), y, 'root', 2.5 + (y < 34))
    floor_tiles(s, 158, 'stone', 1.4, None, depth=40, tile=.42, var=.5)
    s.put(s.rect(0, 158, W, 162) & (np.sin(s.xx / 3) > .3), 'moss', 2.2)
    for x, y in ((60, 176), (250, 182), (95, 190), (225, 172)):
        skull(s, x, y, 'bone', 3.6)
        s.put(s.rect(x + 6, y + 3, x + 14, y + 4), 'bone', 3.2)
    return s


def scene_lilin():
    s = Scene(31)
    s.ramp('wall', '#3c2a5a', shadow='#100a20')
    s.ramp('wood', '#4a2e3a')
    s.ramp('sigil', '#b06bff', light='#f2deff', shadow='#2a0c50')
    s.ramp('wax', '#e6dcf0')
    s.ramp('flame', '#c890ff', light='#ffffff')
    s.ramp('glass', '#6aa088')
    s.ramp('book', '#7a2a4a')
    s.ramp('book2', '#2a4a6a')
    s.ramp('cloth', '#5a1a6a', shadow='#12061c')
    bricks(s, s.rect(0, 0, W, 156), 'wall', 1.8, 16, 8, .5, 7)
    for side in (-1, 1):
        x0 = 4 if side < 0 else W - 4 - 70
        s.put(s.rect(x0, 34, x0 + 70, 156), 'wood', 2.5)
        s.put(s.rect(x0 + 3, 38, x0 + 67, 152), 'wood', .8)
        rnd = random.Random(x0)
        for sy in range(38, 150, 22):
            s.put(s.rect(x0 + 3, sy + 19, x0 + 67, sy + 22), 'wood', 3.2)
            x = x0 + 4
            while x < x0 + 64:
                kind = rnd.random()
                if kind < .12:
                    s.put(s.rect(x, sy + 9, x + 6, sy + 19), 'glass', 3.5)
                    s.put(s.rect(x + 1, sy + 7, x + 5, sy + 9), 'wood', 3)
                    s.px(x + 2, sy + 13, 'wax', 4)
                    s.px(x + 3, sy + 12, 'wax', 4.5)
                    x += 8
                elif kind < .2:
                    skull(s, x, sy + 14, 'wax', 3.8)
                    x += 7
                else:
                    bw, bh = rnd.randint(2, 4), rnd.randint(11, 17)
                    s.put(s.rect(x, sy + 19 - bh, x + bw, sy + 19), rnd.choice(['book', 'book2', 'cloth']), 3 + rnd.choice([0, .6, -.5]))
                    s.put(s.rect(x, sy + 19 - bh + 2, x + bw, sy + 19 - bh + 3), 'wood', 4.5)
                    x += bw + (rnd.random() < .2)
        s.put(s.rect(x0 - 2, 30, x0 + 72, 35), 'wood', 3.6)
    # a great sigil circle painted on the back wall, and another glowing on the floor
    for r, w in ((56, 1.4), (48, 1.0)):
        s.put(s.ring(160, 92, r, r, w), 'sigil', 3.4, True)
    for k in range(5):
        a1, a2 = math.radians(-90 + k * 144), math.radians(-90 + (k + 1) * 144)
        s.put(s.seg(160 + math.cos(a1) * 48, 92 + math.sin(a1) * 48, 160 + math.cos(a2) * 48, 92 + math.sin(a2) * 48), 'sigil', 3, True)
    for k in range(12):
        a = math.radians(k * 30)
        x, y = 160 + math.cos(a) * 52, 92 + math.sin(a) * 52
        s.put(s.rect(x - 1, y - 1, x + 2, y + 2), 'sigil', 4.5, True)
    s.put(s.rect(0, 156, W, H), 'wood', 1.5 + (s.yy - 156) / 44)
    for y in range(158, H, 6):
        s.put(s.rect(0, y, W, y + 1), 'wood', .8)
    s.put(s.ring(160, 182, 90, 16, 1.6) | s.ring(160, 182, 74, 12, 1), 'sigil', 4.2, True)
    for k in range(8):
        a = math.radians(k * 45 + 10)
        x, y = 160 + math.cos(a) * 82, 182 + math.sin(a) * 14
        s.put(s.rect(x - 1, y - 1, x + 2, y + 1), 'sigil', 5.5, True)
    s.light(160, 182, 90, 1.4, '#b76bff', .12)
    rnd = random.Random(9)
    for x, y in ((92, 60), (104, 44), (214, 50), (230, 66), (84, 96), (240, 100), (120, 30), (200, 34), (30, 20), (290, 24)):
        h = rnd.randint(5, 8)
        s.put(s.rect(x - 1, y - h, x + 2, y), 'wax', 4.6)
        s.put(s.rect(x + 1, y - h, x + 2, y), 'wax', 3.4)
        s.put(s.rect(x - 1, y - h, x + 2, y - h + 1), 'wax', 5.6)
        s.px(x - 1, y - h + 2, 'wax', 6)
        s.px(x, y - h + 3, 'wax', 6)
        flame(s, x, y - h - 1, 2, 'flame')
        s.light(x, y - h - 3, 30, 1.5, '#c890ff', .14)
    s.put(s.rect(0, 0, W, 6), 'wood', 2.6)
    for x in range(84, 240, 16):
        ln = 4 + (x * 7) % 7
        s.put(s.rect(x, 6, x + 1, 6 + ln), 'wood', 3.5)
        for k in range(-2, 3):
            s.put(s.seg(x, 6 + ln, x + k * 1.5, 6 + ln + 9 - abs(k)), 'glass', 2.8 - abs(k) * .3)
        s.put(s.rect(x - 1, 6 + ln, x + 2, 7 + ln), 'cloth', 4)
    return s


def scene_draugr():
    s = Scene(41)
    s.ramp('earth', '#4a3a34', shadow='#120c0c')
    s.ramp('stone', '#5a5a64', shadow='#121218')
    s.ramp('timber', '#5a3a26', shadow='#140a08')
    s.ramp('iron', '#6a6e78')
    s.ramp('fire', '#ff6a2a', light='#fff0a0')
    s.ramp('shield', '#8a2a1e', shadow='#1a0806')
    s.ramp('shield2', '#3a4a5a')
    s.ramp('shield3', '#7a6a3a')
    s.ramp('bone', '#b8ac90')
    bricks(s, s.rect(0, 0, W, 160), 'stone', 1.8, 10, 5, .7, 13, -1.4, .6)
    for x in range(-10, W + 20, 40):
        s.put(s.polygon([(x, 0), (x + 10, 0), (x + 22, 26), (x + 12, 26)]), 'timber', 2.4)
    s.put(s.rect(0, 22, W, 30), 'timber', 2.8)
    s.put(s.rect(0, 22, W, 23), 'timber', 4)
    for x in (54, 266):
        s.put(s.rect(x - 5, 26, x + 5, 160), 'timber', 2.6 + np.where(s.xx < x - 2, 1, np.where(s.xx > x + 2, -.8, 0)))
        for y in range(40, 150, 18):
            s.put(s.rect(x - 5, y, x + 5, y + 2), 'timber', 1.4)
    for side in (-1, 1):
        for row, y in enumerate((56, 96)):
            for k in range(3):
                x = 14 + k * 18 if side < 0 else W - 14 - k * 18
                if abs(x - (54 if side < 0 else 266)) < 9:
                    x += 10 * -side
                round_shield(s, x, y + (k % 2) * 4, 9, ('shield', 'shield2', 'shield3')[(k + row) % 3], 'iron', 2.8, 'iron', (k + row) % 3)
        ax = 36 if side < 0 else W - 36
        for sgn in (-1, 1):
            s.put(s.seg(ax - 10 * sgn, 140, ax + 8 * sgn, 118, 1), 'timber', 3.8)
            s.put(s.polygon([(ax + 8 * sgn, 116), (ax + 14 * sgn, 114), (ax + 13 * sgn, 124), (ax + 7 * sgn, 121)]), 'iron', 4)
    # the barrow: a stepped stone dais with a carved high seat, dark in the middle
    s.put(s.rect(116, 136, 204, 160), 'stone', 1.6)
    s.put(s.rect(116, 136, 204, 137), 'stone', 2.6)
    s.put(s.rect(128, 126, 192, 136), 'stone', 1.6)
    s.put(s.rect(128, 126, 192, 127), 'stone', 2.6)
    s.put(s.polygon([(146, 126), (174, 126), (172, 76), (166, 70), (154, 70), (148, 76)]), 'stone', 1.4)
    for x in (146, 172):
        s.put(s.rect(x - 2, 64, x + 2, 126), 'stone', 2)
    s.put(s.rect(140, 110, 180, 114), 'stone', 2.4)
    s.put(s.rect(0, 160, W, H), 'earth', 1.8 + (s.yy - 160) / 40 * 1.2)
    rnd = random.Random(2)
    for _ in range(60):
        x, y = rnd.randrange(W), rnd.randrange(162, H)
        s.put(s.rect(x, y, x + rnd.randint(2, 5), y + 1), 'earth', 1.2 if rnd.random() < .6 else 3.4)
    for x, y in ((80, 178), (230, 186), (36, 190)):
        skull(s, x, y, 'bone', 3.4)
    for x in (98, 222):
        brazier(s, x, 170, 'iron', 'fire', 26, 9, '#ff6a2a', 2.4, 70)
    for x in (12, 308):
        brazier(s, x, 186, 'iron', 'fire', 20, 7, '#ff6a2a', 1.6, 44)
    return s


def aurora(s, y0, ramp, seed=0, bands=2, amp=10):
    """Aurora curtains: a bright wavy lower hem with vertical rays fading upward into the sky."""
    rnd = random.Random(seed)
    sky = s.names['sky']
    for b in range(bands):
        ph, fr, base = rnd.uniform(0, 6), rnd.uniform(.018, .03), y0 + b * 14
        for x in range(W):
            hem = base + math.sin(x * fr + ph) * amp + math.sin(x * fr * 2.7 + ph * 2) * amp * .3
            ray = .5 + .5 * math.sin(x * .55 + ph) * math.sin(x * .13 + b)
            ln = 12 + 16 * ray
            for j in range(int(ln)):
                f = j / ln
                t = 5.2 - f * 3.4 - b * .8 + (ray > .7) * .6
                yy = int(hem - j)
                if 0 <= yy < H and t > 2.2 and s.Rm[yy, x] in (sky, s.names[ramp]):
                    old = s.T[yy, x] if s.Rm[yy, x] != sky else 0
                    s.Rm[yy, x], s.T[yy, x], s.E[yy, x] = s.names[ramp], max(old, t), True


def scene_frost():
    s = Scene(51)
    s.ramp('sky', '#16264a', shadow='#06081a')
    s.ramp('aur', '#3ad8b0', light='#d8fff0', shadow='#0a2440')
    s.ramp('timber', '#4a5a72', shadow='#0c1220')
    s.ramp('ice', '#7fd0f0', light='#f0fdff', shadow='#0c2440')
    s.ramp('snow', '#c8dcf0', light='#ffffff', shadow='#1a2a44')
    s.ramp('pelt', '#8a7a6a', shadow='#1a1410')
    s.ramp('pelt2', '#b8b4ac', shadow='#20242c')
    s.ramp('fire', '#ff9a40', light='#fff0b0')
    s.ramp('iron', '#5a6474')
    # the longhouse is open at its gable end: night sky and aurora behind the frame
    s.put(s.rect(0, 0, W, H), 'sky', 2.4 - s.yy / 160)
    stars(s, s.rect(0, 0, W, 120), 90, 5, 'snow', (3, 4, 6))
    aurora(s, 58, 'aur', 3, 2, 10)
    ridge = s.yy > 128 + np.sin(s.xx / 23) * 6 + np.sin(s.xx / 9) * 2
    s.put(ridge & s.rect(0, 0, W, 160), 'snow', 2.2)
    for side in (-1, 1):
        wall = s.rect(0, 0, 96, H) if side < 0 else s.rect(224, 0, W, H)
        planks(s, wall, 'timber', 2.2, 8, True, 3 + side)
        x = 96 if side < 0 else 224
        s.put(s.rect(x - 6, 0, x + 6, 200), 'timber', 3 + np.where(s.xx < x - 2, 1, np.where(s.xx > x + 2, -1, 0)))
        cx = 48 if side < 0 else 272
        pelt = s.polygon([(cx - 18, 40), (cx + 18, 40), (cx + 22, 64), (cx + 16, 70), (cx + 20, 104), (cx + 6, 98),
                          (cx, 112), (cx - 6, 98), (cx - 20, 104), (cx - 16, 70), (cx - 22, 64)])
        s.put(pelt, 'pelt2' if side < 0 else 'pelt', 3 + np.where(np.sin((s.xx - cx) / 3 + s.yy / 9) > .5, .8, 0) - (s.yy - 40) / 80)
        s.put(s.rect(cx - 22, 37, cx + 22, 40), 'timber', 4)
        s.put(s.polygon([(cx - 7, 40), (cx + 7, 40), (cx + 4, 52), (cx - 4, 52)]), 'pelt2' if side < 0 else 'pelt', 4)
        for ex in (cx - 3, cx + 3):
            s.px(ex, 44, 'ice', 6, True)
        for sgn in (-1, 1):
            s.put(s.seg(cx - 20 * sgn, 146, cx + 18 * sgn, 112, 1), 'timber', 4)
            s.put(s.polygon([(cx + 18 * sgn, 112), (cx + 22 * sgn, 104), (cx + 20 * sgn, 114)]), 'iron', 5)
    s.put(s.rect(96, 0, 224, 12), 'timber', 2.6)
    s.put(s.rect(96, 11, 224, 12), 'timber', 1.4)
    rnd = random.Random(7)
    for x in range(98, 224, 3):
        ln = rnd.randint(2, 9)
        for j in range(ln):
            s.px(x, 12 + j, 'ice', 6 - j * 4 / ln, j < 2)
    s.put(s.rect(0, 160, W, H), 'timber', 1.6 + (s.yy - 160) / 40)
    for y in range(162, H, 7):
        s.put(s.rect(0, y, W, y + 1), 'timber', 1)
    drift = (s.yy > 168 + np.sin(s.xx / 17) * 6 + np.sin(s.xx / 5) * 2) & ((s.xx < 110) | (s.xx > 210))
    s.put(drift, 'snow', 3.6 - (s.yy - 168) / 30)
    for x in (70, 250):
        brazier(s, x, 184, 'iron', 'fire', 16, 8, '#ffb070', 1.6, 50)
    return s


def scene_moonhowl():
    s = Scene(61)
    s.ramp('sky', '#2a3466', shadow='#080a1e')
    s.ramp('moon', '#d8e0ff', light='#ffffff', shadow='#3a4270')
    s.ramp('stone', '#6a7088', shadow='#12141e')
    s.ramp('grass', '#3a4a5a', shadow='#0a0e16')
    s.ramp('rune', '#a8c0ff', light='#ffffff', shadow='#202a5a')
    s.ramp('cloud', '#4a5684', shadow='#10142a')
    s.ramp('wolf', '#20263a', shadow='#06080e')
    s.put(s.rect(0, 0, W, H), 'sky', 3.2 - s.yy / 70)
    stars(s, s.rect(0, 0, W, 140), 140, 6, 'rune', (3, 4, 5, 7))
    moon(s, 212, 50, 42, 'moon', True, '#dfe6ff')
    for cx, cy, w in ((96, 92, 70), (250, 30, 80), (200, 80, 50), (40, 30, 50)):
        for k in range(3):
            m = s.ellipse(cx + (k - 1) * w / 3, cy + k % 2, w / 3, 1.6 + (k == 1))
            s.put(m, 'cloud', 2.6)
            s.put(m & (s.yy < cy), 'cloud', 3.4)
    for k, (base, amp, t) in enumerate(((134, 8, 1.4), (148, 10, .9), (162, 6, .5))):
        s.put(s.yy > base + np.sin(s.xx / (40 + k * 13) + k) * amp + np.sin(s.xx / 11) * 2, 'grass', t + 1)
    for x, y, w, h in ((116, 140, 8, 18), (140, 136, 6, 14), (180, 136, 6, 14), (204, 140, 8, 18)):
        stone_block(s, [(x - w / 2, y), (x - w / 2 + 1, y - h), (x + w / 2 - 1, y - h - 1), (x + w / 2, y)], 'stone', 1.6, x)
    for side in (-1, 1):
        x = 62 if side < 0 else 258
        stone_block(s, [(x - 22, 176), (x - 20, 86), (x - 8, 84), (x - 6, 176)], 'stone', 3, x)
        stone_block(s, [(x + 6, 176), (x + 8, 88), (x + 20, 86), (x + 22, 176)], 'stone', 3, x + 1)
        stone_block(s, [(x - 28, 86), (x + 28, 82), (x + 28, 72), (x - 28, 74)], 'stone', 3.4, x + 2)
        for y in (104, 122, 140):
            rx = x - 14
            s.put(s.ring(rx, y, 3, 3, 1) & ~s.ellipse(rx + 2, y - 1, 3, 3), 'rune', 4.5, True)
            s.put(s.seg(x + 14, y - 4, x + 14, y + 4) | s.seg(x + 11, y - 1, x + 17, y + 2), 'rune', 4, True)
    for x, h in ((12, 120), (306, 112)):
        stone_block(s, [(x - 14, 200), (x - 12, 200 - h), (x + 2, 196 - h), (x + 14, 200)], 'stone', 3.2, x, 1 if x > 160 else -1)
    # a wolf howls on the left lintel, muzzle to the moon
    rows = """
..........##........
.........###........
........####........
.......#####........
......######........
.....#####..........
....#####...........
...######...........
...#######..........
...########.........
....##########......
....#############...
.....##############.
.....###############
.....###.###....###.
.....##...##.....##.
.....#....#.......#.""".strip('\n').split('\n')
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c == '#':
                s.px(40 + i, 57 + j, 'wolf', 1.2)
    s.put(s.rect(0, 176, W, H), 'grass', 1.6 + (s.yy - 176) / 30)
    rnd = random.Random(3)
    for _ in range(90):
        x, y = rnd.randrange(W), rnd.randrange(170, H)
        s.put(s.rect(x, y - rnd.randint(1, 4), x + 1, y), 'grass', 2.6)
    s.light(212, 50, 130, .9)
    return s


def scene_bloodmaw():
    s = Scene(71)
    s.ramp('sky', '#3a1a1a', shadow='#0c0606')
    s.ramp('hide', '#8a5a3a', shadow='#1a0c06')
    s.ramp('wood', '#5a3a24', shadow='#140a06')
    s.ramp('rust', '#c0501c', shadow='#2a0a04')
    s.ramp('bone', '#d8c8a8', shadow='#2a2018')
    s.ramp('iron', '#5a5450')
    s.ramp('fire', '#ff7a20', light='#fff0a0')
    s.ramp('dirt', '#4a2e20', shadow='#100806')
    s.ramp('smoke', '#5a3a34', shadow='#140a0a')
    s.put(s.rect(0, 0, W, H), 'sky', 2.6 - s.yy / 90)
    for cx in (70, 250, 160):
        for k in range(10):
            s.put(s.ellipse(cx + math.sin(k) * 6 + k * 2, 120 - k * 12, 10 + k, 6 + k * .5), 'smoke', 1.8 + (k % 2) * .4)
    for x in range(0, W, 7):
        h = 46 + (x * 37) % 9
        s.put(s.polygon([(x, 150), (x, 150 - h + 6), (x + 3, 150 - h), (x + 6, 150 - h + 6), (x + 6, 150)]), 'wood',
              2 + np.where(s.xx < x + 2, .8, 0))
    s.put(s.rect(0, 120, W, 123), 'iron', 2.2)
    for side in (-1, 1):
        cx = 50 if side < 0 else 270
        tent = s.polygon([(cx - 52, 168), (cx - 4, 64), (cx + 4, 64), (cx + 52, 168)])
        T = 3 + np.where(((s.xx - cx) * .6 + s.yy) % 22 < 2, -1.2, 0) + np.where(s.xx < cx, .6, -.6)
        s.put(tent, 'hide', T)
        s.put(s.polygon([(cx - 14, 168), (cx, 120), (cx + 14, 168)]), 'hide', .6)
        for px_ in (cx - 6, cx + 6):
            s.put(s.seg(px_, 70, px_ - 14 * (1 if px_ < cx else -1), 40, 2), 'wood', 3.5)
        skull(s, cx - 2, 56, 'bone', 4.5)
        s.put(s.rect(cx - 10, 62, cx + 10, 63), 'bone', 4)
    for x, sd in ((112, 3), (200, 5)):
        s.put(s.rect(x, 50, x + 2, 168), 'wood', 3)
        banner(s, x + 2, 54, 16, 44, 'rust', 3.2, True, sd, 'wood')
        for i in range(5):
            s.px(x + 5 + i * 3, 70, 'bone', 5)
            s.px(x + 5 + i * 3, 71, 'bone', 4)
            s.px(x + 6 + i * 3, 78, 'bone', 4.5)
            s.px(x + 6 + i * 3, 77, 'bone', 4)
        skull(s, x - 2, 44, 'bone', 4.8)
    for x0, x1 in ((24, 112), (114, 200), (202, 296)):
        for i in range(0, x1 - x0, 2):
            t = i / (x1 - x0)
            y = 60 + math.sin(t * math.pi) * 18
            s.px(x0 + i, y, 'iron', 4 if i % 4 == 0 else 3)
            s.px(x0 + i + 1, y, 'iron', 3)
        mx = (x0 + x1) // 2
        chain(s, mx, 78, 92, 'iron', 4)
        s.put(s.rect(mx - 1, 92, mx + 3, 94), 'iron', 4.5)
    s.put(s.rect(0, 160, W, H), 'dirt', 1.8 + (s.yy - 160) / 40)
    rnd = random.Random(6)
    for _ in range(70):
        x, y = rnd.randrange(W), rnd.randrange(162, H)
        s.px(x, y, 'dirt', 3.2 if rnd.random() < .5 else .8)
    for cx in (34, 286, 100, 220):
        for k in range(6):
            x, y = cx + rnd.randint(-10, 10), 186 + rnd.randint(-4, 4)
            s.put(s.rect(x, y, x + rnd.randint(4, 8), y + 1), 'bone', 3.6)
        skull(s, cx - 2, 180, 'bone', 4)
    brazier(s, 160, 210, 'iron', 'fire', 14, 22, '#ff8a2a', 2.6, 90)
    for x in (12, 308):
        brazier(s, x, 150, 'iron', 'fire', 10, 5, '#ff8a2a', 1.4, 40)
    return s


def scene_thornhide():
    s = Scene(81)
    s.ramp('sky', '#14302a', shadow='#040c0a')
    s.ramp('bark', '#5a4430', shadow='#100a06')
    s.ramp('leaf', '#3f7a2a', shadow='#061206')
    s.ramp('moss', '#5a8a30', shadow='#0a1806')
    s.ramp('glow', '#a8ff5a', light='#ffffe0', shadow='#1a4010')
    s.ramp('bloom', '#ffd84a', light='#ffffff', shadow='#4a2a08')
    s.ramp('bone', '#d8ccaa', shadow='#2a2418')
    s.ramp('stone', '#5a6458')
    s.ramp('thorn', '#3a2a1a')
    s.put(s.rect(0, 0, W, H), 'sky', 2.2 - s.yy / 110)
    for x in range(10, W, 24):
        s.put(s.rect(x, 0, x + 8 + x % 5, 160), 'sky', 2.9 + (x % 3) * .2)
    canopy(s, -10, W + 10, 22, 'leaf', 1.8, 2, 2)
    for x in (122, 142, 178, 198):
        stone_block(s, [(x - 4, 148), (x - 3, 132), (x + 3, 131), (x + 4, 148)], 'stone', 1.6, x)
    for x, w, sd in ((26, 46, 1), (294, 50, 2), (88, 16, 3), (234, 18, 4)):
        trunk(s, x, w, 0, 176, 'bark', 2.8 if w > 20 else 1.8, True, sd)
    for x, sd in ((26, 1), (294, 2)):
        for k in range(40):
            y = 20 + k * 3.6
            vx = x + math.sin(y / 9 + sd) * 18
            s.px(vx, y, 'thorn', 3)
            s.px(vx + 1, y + 1, 'thorn', 2)
            if k % 3 == 0:
                s.px(vx + 2, y, 'thorn', 4)
            if k % 7 == 0:
                s.put(s.ellipse(vx, y, 2, 1.5), 'leaf', 3.6)
    canopy(s, -10, 84, 44, 'leaf', 2.8, 5, 3)
    canopy(s, 236, W + 10, 40, 'leaf', 2.8, 6, 3)
    for x in (66, 254):
        s.put(s.rect(x - 1, 96, x + 2, 172), 'bark', 3.2)
        skull(s, x - 2, 90, 'bone', 4.6)
        for sgn in (-1, 1):
            pts = [(x + sgn * 2, 90), (x + sgn * 7, 82), (x + sgn * 10, 74), (x + sgn * 11, 66)]
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                s.put(s.seg(ax, ay, bx, by, 1), 'bone', 4.2)
            for (ax, ay), ln in zip(pts[1:], (5, 4, 3)):
                s.put(s.seg(ax, ay, ax - sgn, ay - ln, 1), 'bone', 4.8)
        for dx in (-8, 8):
            s.put(s.rect(x + dx, 80, x + dx + 1, 90), 'thorn', 3)
            s.put(s.ellipse(x + dx, 92, 1.5, 2), 'glow', 5, True)
    ground = s.yy > 160 + np.sin(s.xx / 19) * 3
    s.put(ground, 'moss', 2 + (s.yy - 160) / 40 + np.where(np.sin(s.xx * 1.7 + s.yy * 3) > .8, .6, 0))
    rnd = random.Random(8)
    for _ in range(36):
        x = rnd.choice([rnd.randrange(0, 110), rnd.randrange(210, W)])
        y = rnd.randrange(166, 196)
        s.put(s.rect(x, y, x + 1, y + 5), 'leaf', 3)
        r = 'glow' if rnd.random() < .55 else 'bloom'
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1)):
            s.px(x + dx, y + dy, r, 5 if (dx, dy) != (0, 0) else 7, True)
        if rnd.random() < .3:
            s.light(x, y, 18, 1.0, '#a8ff5a', .1)
    for _ in range(40):
        s.px(rnd.randrange(W), rnd.randrange(30, 160), 'glow', rnd.choice([5, 6, 7]), True)
    for x, y in ((40, 176), (280, 180), (110, 188), (212, 186)):
        s.light(x, y, 40, 1.2, '#7dff4a', .12)
    return s


def scene_dawn():
    s = Scene(91)
    s.ramp('stone', '#c8bca0', shadow='#2a2430')
    s.ramp('gold', '#f5c542', light='#fffbe0', shadow='#4a2a08')
    s.ramp('glass', '#ffb040', light='#fff8d0', shadow='#5a2008')
    s.ramp('glass2', '#d04a30', light='#ffd0a0', shadow='#3a0808')
    s.ramp('glass3', '#4a7ad0', light='#d0e8ff', shadow='#0a1440')
    s.ramp('wax', '#f2ead8')
    s.ramp('flame', '#ffc040', light='#ffffff')
    bricks(s, s.rect(0, 0, W, 160), 'stone', 2, 16, 8, .4, 17)
    for x in range(-40, W + 40, 40):
        s.put(s.ring(x + 20, 0, 22, 30, 2) & (s.yy < 30), 'stone', 3.6)
    for cx in (28, 78, 242, 292):
        s.put(s.arch(cx, 24, 34, 120, 1.0), 'stone', 3.2)
        win = s.arch(cx, 28, 26, 112, 1.0)
        panel = np.floor((s.yy - 28) / 14).astype(int) + np.floor((s.xx - cx + 13) / 9).astype(int)
        T = 4.4 + ((panel * 7) % 3) * .6 - (s.yy - 28) / 112
        s.put(win, 'glass', T, True)
        s.put(win & ((panel * 5) % 7 == 0), 'glass2', 4.4, True)
        s.put(win & ((panel * 3) % 11 == 1), 'glass3', 4.2, True)
        s.put(win & (((s.yy - 28) % 14 == 0) | (((s.xx - cx + 13) % 9) == 0)), 'stone', 1.2, True)
        s.put(s.ellipse(cx, 44, 6, 6), 'gold', 6.2, True)
        s.put(s.rect(cx - 13, 140, cx + 13, 146), 'stone', 3.6)
        s.light(cx, 80, 60, 1.4, '#ffe07a', .16)
    for cx, dirx in ((78, 1), (242, -1)):
        shaft = s.polygon([(cx - 10, 60), (cx + 10, 60), (cx + 10 + 70 * dirx, 200), (cx - 10 + 50 * dirx, 200)])
        s.add(shaft & ~s.E, .8)
    for x in (50, 104, 210, 264):
        pillar(s, x, 9, 20, 160, 'stone', 2.6)
    s.put(s.ellipse(160, 50, 30, 30), 'stone', 2.8)
    s.put(s.ellipse(160, 50, 26, 26), 'glass', 3.4, True)
    for k in range(12):
        a = math.radians(k * 30)
        s.put(s.seg(160, 50, 160 + math.cos(a) * 26, 50 + math.sin(a) * 26), 'stone', 1.6, True)
    s.put(s.ring(160, 50, 14, 14, 1.4), 'stone', 1.6, True)
    s.put(s.ellipse(160, 50, 5, 5), 'gold', 6, True)
    floor_tiles(s, 160, 'stone', 2.2, None, depth=50, tile=.4)
    runner = s.polygon([(148, 160), (172, 160), (210, 200), (110, 200)])
    s.put(runner, 'glass2', 1.8 + (s.yy - 160) / 40)
    for x0 in (8, 220):
        for i in range(14):
            candle(s, x0 + i * 7, 158 - (i % 2) * 3, 3 + (i * 5) % 4, 'wax', 'flame', 14, .8, '#ffd060', .06)
        s.put(s.rect(x0 - 2, 158, x0 + 98, 161), 'gold', 3.6)
    return s


def lantern(s, x, y, wire, metal, fire, drop_=26):
    """A hanging lantern: wire, ring, peaked cap, a glass cage with three bars, a base."""
    s.put(s.rect(x, y, x + 1, y + drop_), wire, 3)
    y += drop_
    s.put(s.ring(x + .5, y + 1, 1.6, 1.6, 1), metal, 4.6)
    s.put(s.polygon([(x - 4, y + 7), (x + 5, y + 7), (x + .5, y + 2)]), metal, np.where(s.xx <= x, 5.2, 3.8))
    s.put(s.rect(x - 3, y + 7, x + 4, y + 17), fire, np.where(s.yy < y + 11, 6.2, 5.4), True)
    s.put(s.rect(x - 1, y + 10, x + 2, y + 15), fire, 7, True)
    for bx in (x - 3, x + 3):
        s.put(s.rect(bx, y + 7, bx + 1, y + 17), metal, 4.2, True)
    s.put(s.rect(x - 4, y + 17, x + 5, y + 19), metal, np.where(s.xx <= x, 5, 3.6))
    s.put(s.rect(x - 2, y + 19, x + 3, y + 20), metal, 3.4)
    s.light(x, y + 12, 58, 2, '#ffb35a', .16)


def scene_gunwarden():
    s = Scene(101)
    s.ramp('wood', '#7a5434', shadow='#160c06')
    s.ramp('dark', '#3a2a20', shadow='#0c0806')
    s.ramp('brass', '#d8a040', light='#fff0b0', shadow='#3a2008')
    s.ramp('steel', '#7a8494', shadow='#141820')
    s.ramp('parch', '#d8c49a', shadow='#3a2a18')
    s.ramp('ink', '#7a3a2a')
    s.ramp('sky', '#1a2a4a', shadow='#060a16')
    s.ramp('fire', '#ffb35a', light='#ffffff')
    s.ramp('cloth', '#6a2a24')
    s.ramp('stone', '#5a5458')
    bricks(s, s.rect(0, 0, W, 160), 'stone', 1.8, 14, 7, .5, 23)
    for x in (0, 104, 216, 312):
        s.put(s.rect(x, 0, x + 8, 160), 'wood', 2.8 + np.where(s.xx < x + 2, 1, np.where(s.xx > x + 5, -1, 0)))
    s.put(s.rect(0, 26, W, 32), 'wood', 3)
    s.put(s.rect(0, 26, W, 27), 'wood', 4.2)
    win = s.round_arch(160, 40, 18, 60)
    s.put(s.round_arch(160, 37, 24, 66), 'stone', 3)
    s.put(win, 'sky', 2.4, True)
    stars(s, win, 10, 2, 'parch', (4, 6))
    s.put(win & (np.abs(s.xx - 160) < 1), 'dark', 2, True)
    for side in (-1, 1):
        x0 = 12 if side < 0 else W - 12 - 84
        s.put(s.rect(x0, 50, x0 + 84, 54), 'wood', 3.6)
        s.put(s.rect(x0, 124, x0 + 84, 130), 'wood', 3.4)
        for k in range(6):
            x = x0 + 8 + k * 13
            long_ = k % 2 == 0
            top = 40 if long_ else 62
            # barrel, wooden fore-stock along its lower half, brass lock, then the stock flaring to the butt
            s.put(s.rect(x, top, x + 1, 104), 'steel', 5)
            s.px(x, top, 'steel', 6.5)
            s.put(s.rect(x + 1, top + 2, x + 2, 104), 'steel', 3.4)
            s.put(s.rect(x - 1, top + 26, x, 104), 'wood', 4)
            s.put(s.rect(x + 2, top + 26, x + 3, 104), 'wood', 3)
            for by in (top + 30, top + 44):
                s.put(s.rect(x - 1, by, x + 3, by + 1), 'brass', 5)
            s.put(s.rect(x - 1, 102, x + 3, 108), 'brass', np.where(s.xx < x + 1, 5.5, 4.2))
            s.px(x + 3, 103, 'steel', 5)
            s.put(s.polygon([(x - 1, 108), (x + 3, 108), (x + 6, 126), (x + 6, 130), (x - 2, 130), (x - 2, 120)]), 'wood',
                  np.where(s.xx < x + 1, 4.2, 3.2))
            s.put(s.rect(x - 2, 129, x + 7, 131), 'brass', 4)
            s.put(s.ring(x + 3, 111, 2, 2, 1) & (s.yy > 110), 'brass', 4.4)
        lx = x0 + 92 if side < 0 else x0 - 8
        lantern(s, lx, 32, 'steel', 'brass', 'fire')
    for x, y, w, h in ((120, 46, 22, 28), (178, 50, 24, 24), (124, 82, 18, 20), (180, 80, 22, 26)):
        m = s.rect(x, y, x + w, y + h)
        s.put(m, 'parch', 3.4 - (s.xx - x) / w * .8)
        rnd = random.Random(x + y)
        for _ in range(5):
            a = (x + rnd.randint(2, w - 2), y + rnd.randint(2, h - 2))
            b = (x + rnd.randint(2, w - 2), y + rnd.randint(2, h - 2))
            s.put(m & s.seg(a[0], a[1], b[0], b[1]), 'ink', 2.5)
        s.put(s.ellipse(x + w * .6, y + h * .5, 2, 2) & m, 'cloth', 4)
        s.px(x + 1, y + 1, 'brass', 6)
        s.px(x + w - 2, y + 1, 'brass', 6)
    planks(s, s.rect(0, 160, W, H), 'wood', 2, 6, False, 4)
    for x, w, h in ((14, 30, 22), (40, 22, 14), (264, 30, 24), (290, 24, 16)):
        c = s.rect(x, 178 - h, x + w, 178)
        s.put(c, 'wood', 3.2)
        s.put(c & ((s.xx - x) % 6 == 0), 'wood', 2)
        s.put(s.rect(x, 178 - h, x + w, 178 - h + 1), 'wood', 4.4)
        s.put(c & ((np.abs((s.xx - x) - (s.yy - 178 + h) * w / h) < 1.2)), 'dark', 2.4)
    for cx in (80, 240):
        b = s.ellipse(cx, 180, 12, 16) & s.rect(cx - 12, 166, cx + 13, 194)
        s.put(b, 'wood', 3 + np.where(s.xx < cx - 4, 1, np.where(s.xx > cx + 6, -1, 0)))
        for y in (170, 190):
            s.put(b & (s.yy == y), 'steel', 3.6)
    return s


def scene_arcanum():
    s = Scene(111)
    s.ramp('stone', '#d8ccae', shadow='#1a1a2a')
    s.ramp('sky', '#102a40', shadow='#040a14')
    s.ramp('teal', '#22c3b5', light='#e0fff6', shadow='#04282a')
    s.ramp('brass', '#c89040', light='#fff0b0', shadow='#3a2008')
    s.ramp('wood', '#5a3a2a')
    s.ramp('book', '#3a5a6a')
    s.ramp('book2', '#7a3a2a')
    s.ramp('glass', '#a8e8ff', light='#ffffff')
    s.ramp('star', '#e8f4ff', light='#ffffff')
    s.put(s.rect(0, 0, W, H), 'stone', 1.6)
    dome = s.ellipse(160, 150, 200, 150)
    s.put(dome, 'stone', 1.8 + np.where(((np.arctan2(s.yy - 150, s.xx - 160) * 12 / math.pi) % 1) < .1, 1.2, 0))
    slit = s.rect(134, 0, 186, 120) & dome
    s.put(slit, 'sky', 2.6 - s.yy / 90, True)
    stars(s, slit, 40, 9, 'star', (3, 5, 7))
    s.put(s.rect(132, 0, 134, 120) | s.rect(186, 0, 188, 120), 'brass', 3.4)
    s.put(s.rect(0, 124, W, 134), 'stone', 2.6)
    rnd = random.Random(5)
    for x in range(4, W - 4, 9):
        g = [(rnd.randint(0, 4), rnd.randint(0, 6)) for _ in range(3)]
        for (a, b), (c, d) in zip(g, g[1:]):
            s.put(s.seg(x + a, 126 + b * .9, x + c, 126 + d * .9), 'teal', 4.4, True)
    for x0 in (0, W - 40):
        s.put(s.rect(x0, 30, x0 + 40, 160), 'wood', 2.4)
        for sy in range(34, 156, 20):
            s.put(s.rect(x0 + 2, sy, x0 + 38, sy + 18), 'wood', .9)
            x = x0 + 3
            while x < x0 + 36:
                bw, bh = rnd.randint(2, 4), rnd.randint(10, 16)
                s.put(s.rect(x, sy + 18 - bh, x + bw, sy + 18), rnd.choice(['book', 'book2', 'wood']), 3 + rnd.choice([0, .6, -.5]))
                x += bw
            s.put(s.rect(x0, sy + 18, x0 + 40, sy + 20), 'wood', 3.4)
    ox, oy = 76, 92
    s.put(s.rect(ox - 1, oy, ox + 2, 160), 'brass', 4)
    s.put(s.polygon([(ox - 14, 160), (ox + 15, 160), (ox + 6, 150), (ox - 5, 150)]), 'brass', 3.6)
    for rx, ry, t, (px_, py_) in ((40, 12, 4.4, (-36, 5)), (30, 9, 4.8, (24, -6)), (20, 6, 5, (-12, 6))):
        s.put(s.ring(ox, oy, rx, ry, 1.2), 'brass', t)
        s.put(s.ellipse(ox + px_, oy + py_, 3.5, 3.5), 'teal', 5.4, True)
        s.put(s.ellipse(ox + px_ - 1, oy + py_ - 1, 1.2, 1.2), 'teal', 7, True)
    s.put(s.ellipse(ox, oy, 8, 8), 'brass', 6, True)
    s.put(s.ellipse(ox - 2, oy - 2, 3, 3), 'brass', 7, True)
    s.put(s.ring(ox, oy, 44, 44, 1) & (s.yy < oy), 'brass', 3.4)
    s.light(ox, oy, 60, 1.6, '#ffd080', .14)
    tx, ty = 246, 150
    for dx in (-12, 0, 12):
        s.put(s.seg(tx, ty - 30, tx + dx, ty, 1), 'wood', 3.6)
    tube = s.polygon([(tx - 30, ty - 76), (tx - 24, ty - 82), (tx + 14, ty - 26), (tx + 8, ty - 20)])
    s.put(tube, 'brass', 4 + np.where((s.xx - tx) - (s.yy - ty) * -.7 > 0, -.8, .6))
    s.put(s.ellipse(tx - 27, ty - 79, 5, 5), 'glass', 5.4, True)
    s.put(s.rect(0, 160, W, H), 'stone', 1.6 + (s.yy - 160) / 40)
    for y in range(160, H, 8):
        s.put(s.rect(0, y, W, y + 1), 'stone', 1)
    for rx in (70, 54):
        s.put(s.ring(160, 182, rx, rx * .2, 1.2), 'teal', 4.6, True)
    for k in range(16):
        a = math.radians(k * 22.5)
        x, y = 160 + math.cos(a) * 62, 182 + math.sin(a) * 12.4
        s.put(s.rect(x, y, x + 2, y + 1), 'teal', 6, True)
    s.light(160, 182, 80, 1.2, '#4affe8', .1)
    return s


def scene_nightblade():
    s = Scene(121)
    s.ramp('sky', '#2a2a66', shadow='#06061a')
    s.ramp('moon', '#c8c4ff', light='#ffffff', shadow='#2a2a5a')
    s.ramp('roof', '#3a3a54', shadow='#08080e')
    s.ramp('brick', '#4a3440', shadow='#0c0810')
    s.ramp('steel', '#b0b8d0', light='#ffffff', shadow='#141826')
    s.ramp('cloth', '#b0182a', shadow='#200408')
    s.ramp('win', '#ffb35a', light='#fff0c0')
    s.ramp('rope', '#5a4a3a')
    s.put(s.rect(0, 0, W, H), 'sky', 3.4 - s.yy / 60)
    stars(s, s.rect(0, 0, W, 120), 80, 12, 'moon', (3, 4, 6))
    moon(s, 236, 40, 20, 'moon', True, '#6a5cff')
    rnd = random.Random(12)
    x = 0
    while x < W:
        w, h = rnd.randint(10, 24), rnd.randint(20, 46)
        s.put(s.rect(x, 150 - h, x + w, 160), 'roof', 1.2)
        if rnd.random() < .5:
            s.put(s.polygon([(x, 150 - h), (x + w / 2, 150 - h - w * .7), (x + w, 150 - h)]), 'roof', 1.2)
        if rnd.random() < .5:
            wx, wy = x + rnd.randint(2, max(3, w - 4)), 150 - h + rnd.randint(6, max(7, h - 6))
            s.put(s.rect(wx, wy, wx + 2, wy + 3), 'win', 4.4, True)
        x += w
    s.put(s.polygon([(150, 160), (150, 96), (160, 56), (170, 96), (170, 160)]), 'roof', .8)
    for side in (-1, 1):
        pts = [(0, 200), (0, 80), (40, 70), (96, 128), (96, 200)] if side < 0 else [(320, 200), (320, 76), (280, 66), (224, 128), (224, 200)]
        roof = s.polygon(pts)
        s.put(roof, 'roof', 2.4 + np.where(((s.yy + (s.xx * .9 * -side)) % 7) < 1, -1, 0))
        s.put(roof & ~s.polygon([(p[0], p[1] + 2) for p in pts]), 'roof', 4.6)
        cx = 24 if side < 0 else 296
        s.put(s.rect(cx - 6, 46, cx + 6, 80), 'brick', 2.6 + np.where(s.xx < cx - 2, .8, 0) + np.where((s.yy % 4) == 0, -1, 0))
        s.put(s.rect(cx - 8, 44, cx + 8, 48), 'brick', 3.6)
        wx = 50 if side < 0 else 262
        s.put(s.rect(wx, 112, wx + 10, 126), 'brick', 2)
        s.put(s.rect(wx + 1, 113, wx + 9, 125), 'win', 4.6, True)
        s.put(s.rect(wx + 5, 113, wx + 6, 125) | s.rect(wx + 1, 118, wx + 9, 119), 'brick', 1.6, True)
        s.light(wx + 5, 118, 30, 1.2, '#ffb35a', .12)
    for i in range(0, 200):
        t = i / 200
        s.px(40 + t * 240, 70 + math.sin(t * math.pi) * 34, 'rope', 3)
    for k, t in enumerate((.12, .26, .4, .6, .74, .88)):
        x = 40 + t * 240
        y = 70 + math.sin(t * math.pi) * 34
        ln = 6 + (k % 3) * 3
        s.put(s.rect(x, y, x + 1, y + ln), 'rope', 2.6)
        by = y + ln
        if k % 2 == 0:
            s.put(s.rect(x - 1, by, x + 2, by + 4), 'cloth', 3.6)
            s.put(s.polygon([(x - 1, by + 4), (x + 2, by + 4), (x + 5, by + 12), (x + 2, by + 16), (x + 1, by + 12)]), 'steel',
                  np.where(s.xx < x + 2, 5.4, 3.8))
        else:
            s.put(s.rect(x - 2, by + 3, x + 3, by + 4), 'steel', 4)
            s.put(s.rect(x, by, x + 1, by + 3), 'cloth', 3.6)
            s.put(s.polygon([(x - 1, by + 4), (x + 2, by + 4), (x + 1, by + 15)]), 'steel', np.where(s.xx < x + 1, 5.6, 4))
    for cx, side in ((24, -1), (296, 1)):
        for j in range(10):
            for i in range(18 - j):
                xx = cx + side * -(6 + i) + int(math.sin(i / 3 + j) * 1)
                s.px(xx, 50 + j + int(math.sin(i / 2.5) * 1.5), 'cloth', 3.6 - j * .15)
    s.put(s.rect(0, 186, W, H), 'roof', 1.2)
    return s


def pine_tier(s, x, yb, h, ramp, tone, tiers=4):
    """A spruce silhouette: stacked drooping tiers, lit on the left."""
    for k in range(tiers):
        top = yb - h + k * h * .2
        w = 3 + k * h * .13
        by = top + h * .3
        m = s.polygon([(x, top), (x + w, by), (x - w, by)])
        s.put(m, ramp, tone + np.where(s.xx < x - w * .25, .6, np.where(s.xx > x + w * .4, -.5, 0)))
    s.put(s.rect(x - 1, yb - h * .12, x + 1, yb), ramp, tone - .8)


def scene_bjorn():
    s = Scene(131)
    s.ramp('sky', '#1b3a78', shadow='#07102a')
    s.ramp('glow', '#ff9a40', light='#ffe8b0', shadow='#5a2a40')
    s.ramp('far', '#2c4478', shadow='#0a1228', light='#8aa4d8')
    s.ramp('snow', '#bcd0ec', light='#ffffff', shadow='#2a3a66')
    s.ramp('water', '#2a5a9a', shadow='#081634', light='#b4d8f4')
    s.ramp('pine', '#1a4034', shadow='#050f0e', light='#5a9a74')
    s.ramp('oak', '#5a3a1e', shadow='#120a06', light='#b08850')
    s.ramp('woad', '#2f6bb8', shadow='#081430', light='#8cc4f0')
    s.ramp('bronze', '#d9b36a', shadow='#3a2410', light='#fff0c0')
    s.ramp('fire', '#ff9a40', light='#fff0b0')
    s.ramp('iron', '#5a6474', shadow='#12161e')
    s.ramp('ship', '#1a1018', shadow='#06040a', light='#4a3a44')
    HZ = 130
    bay = np.array([[.2, .7], [.95, .45]])[(s.yy.astype(int)) % 2, (s.xx.astype(int)) % 2]
    # dusk sky: woad above, a band of hearth-fire below the mountains
    s.put(s.rect(0, 0, W, HZ), 'sky', 4.4 - s.yy / 56, True)
    glow = np.clip((s.yy - 64) / 66, 0, 1)
    s.put(s.rect(0, 64, W, HZ) & (glow * 4.4 + bay - 2.4 > 0), 'glow', 1.6 + glow * 4.6, True)
    stars(s, s.rect(0, 0, W, 64), 70, 9, 'snow', (3, 4, 6))
    # far mountains with snow, then a nearer dark ridge
    ridge1 = HZ - 12 - (np.abs(np.sin(s.xx / 31 + 1)) * 17 + np.sin(s.xx / 11) * 2.4)
    m1 = s.yy >= ridge1
    s.put(m1 & (s.yy < HZ), 'far', 2.6 + np.where(s.yy < ridge1 + 4, 2.0, 0) - (s.yy - ridge1) / 40, True)
    s.put(m1 & (s.yy < ridge1 + 3) & (ridge1 < HZ - 30), 'snow', 4.6, True)
    ridge2 = HZ - 8 - (np.abs(np.sin(s.xx / 23 + 3)) * 12 + np.sin(s.xx / 7) * 2)
    s.put((s.yy >= ridge2) & (s.yy < HZ), 'far', 1.2 + (s.yy - ridge2) / 30, True)
    # the fjord and its dusk reflection
    wave = np.sin(s.xx / 9 + s.yy * .9) * .4 + np.where(((s.yy - HZ) % 5) == 0, -.5, 0)
    s.put(s.rect(0, HZ, W, H), 'water', 3.8 - (s.yy - HZ) / 22 + wave, True)
    refl = (np.abs(s.xx - 150) < 26 + (s.yy - HZ) * .5) & (s.yy > HZ) & (((s.yy - HZ) % 3) != 1) & (np.abs(np.sin(s.xx / 3.1 + s.yy)) > .25 * (s.yy - HZ) / 8)
    s.put(refl & (s.yy < HZ + 28), 'glow', 5.6 - (s.yy - HZ) / 9, True)
    # forested banks on both sides
    for side in (-1, 1):
        for x in range(0 if side < 0 else 250, 100 if side < 0 else 320, 4):
            n = abs(x - (0 if side < 0 else 320))
            top = HZ - 14 - max(0, 30 - n * .35) + (x * 7 % 5)
        bank = s.polygon([(0, HZ + 4), (0, 90), (60, 112), (120, HZ - 4), (132, HZ + 6)]) if side < 0 else \
            s.polygon([(W, HZ + 4), (W, 84), (262, 110), (200, HZ - 4), (188, HZ + 6)])
        s.put(bank, 'pine', 1.2)
    rnd = random.Random(17)
    for x in list(range(2, 132, 6)) + list(range(188, 320, 6)):
        yb = HZ + rnd.randint(-3, 4) - (24 if (x < 70 or x > 250) else 2)
        pine_tier(s, x + rnd.randint(-2, 2), yb + 18, rnd.randint(26, 46) if (x < 70 or x > 250) else rnd.randint(16, 30), 'pine', 2.0 + rnd.random() * .7)
    # a turf-roofed longhouse on the left bank, hearth light in its door and smoke-hole
    lx, ly = 104, HZ - 2
    s.put(s.rect(lx - 14, ly - 7, lx + 14, ly + 2), 'oak', 1.6)
    s.put(s.polygon([(lx - 17, ly - 6), (lx - 6, ly - 15), (lx + 6, ly - 15), (lx + 17, ly - 6)]), 'pine', 2.8)
    s.put(s.polygon([(lx - 17, ly - 6), (lx - 6, ly - 15), (lx - 5, ly - 14), (lx - 16, ly - 6)]), 'pine', 3.8)
    s.put(s.rect(lx - 2, ly - 5, lx + 3, ly + 2), 'fire', 5.4, True)
    for k, x0 in enumerate((lx - 11, lx + 7)):
        s.put(s.rect(x0, ly - 4, x0 + 2, ly - 2), 'fire', 4.6, True)
    s.px(lx - 8, ly - 16, 'bronze', 5, True); s.px(lx + 8, ly - 16, 'bronze', 5, True)
    s.light(lx, ly - 3, 22, 1.2, '#ff9a40', .12)
    s.put(s.rect(lx - 6, ly + 3, lx + 6, ly + 5), 'fire', 3.4, True)
    # a longship under sail on the fjord, bronze-striped woad sail, dragon prow
    sx, sy = 168, HZ + 8
    hull = s.polygon([(sx - 36, sy - 4), (sx - 30, sy + 4), (sx + 28, sy + 4), (sx + 36, sy - 6), (sx + 38, sy - 16), (sx + 35, sy - 17), (sx + 31, sy - 6), (sx - 30, sy - 5)])
    s.put(hull, 'ship', 1.2 + np.where(s.yy < sy - 3, .8, 0))
    s.put(s.seg(sx + 36, sy - 6, sx + 38, sy - 16, 2), 'ship', 1.6)
    s.put(s.rect(sx + 34, sy - 20, sx + 41, sy - 16), 'ship', 1.8)
    s.px(sx + 38, sy - 19, 'bronze', 5.5, True)
    s.put(s.seg(sx - 36, sy - 4, sx - 40, sy - 12, 2), 'ship', 1.6)
    s.put(s.rect(sx - 2, sy - 46, sx, sy - 4), 'ship', 1.8)
    s.put(s.rect(sx - 24, sy - 44, sx + 22, sy - 43), 'ship', 1.8)
    sail = s.polygon([(sx - 22, sy - 43), (sx + 20, sy - 43), (sx + 17, sy - 14), (sx - 19, sy - 14)])
    s.put(sail, 'woad', 4.2 + np.where(((s.xx - sx + 22) % 9) < 3, .9, 0) - (s.yy - sy) / 40, True)
    s.put(sail & (((s.xx - sx + 22) % 9) == 3), 'bronze', 4.8, True)
    for k in range(-5, 6):
        s.px(sx + k * 6, sy - 2, 'bronze' if k % 2 else 'woad', 4.2)
        s.px(sx + k * 6, sy - 1, 'bronze' if k % 2 else 'woad', 3)
    s.put(s.rect(sx - 38, sy + 4, sx + 40, sy + 5), 'water', 1.4)
    for k in range(6):
        s.put(s.rect(sx - 30 + k * 9, sy + 6 + k % 2, sx - 22 + k * 9, sy + 7 + k % 2), 'water', 1.8)
    # the hall frame: oak planking, carved posts, a roof beam hung with shields
    for side in (-1, 1):
        wall = s.rect(0, 0, 70, H) if side < 0 else s.rect(250, 0, W, H)
        planks(s, wall, 'oak', 2.0, 7, True, 3 + side)
        x = 70 if side < 0 else 250
        s.put(s.rect(x - 7, 0, x + 7, 200), 'oak', 2.8 + np.where(s.xx < x - 2, 1.2, np.where(s.xx > x + 3, -.9, 0)))
        for yb in range(18, 190, 18):
            s.put(s.rect(x - 8, yb, x + 8, yb + 2), 'bronze', 3.4 + np.where(s.xx < x - 2, 1, 0))
            s.put(s.polygon([(x, yb + 5), (x + 4, yb + 9), (x, yb + 13), (x - 4, yb + 9)]), 'oak', 1.2)
            s.put(s.polygon([(x, yb + 7), (x + 2, yb + 9), (x, yb + 11), (x - 2, yb + 9)]), 'bronze', 2.6)
        cx = 34 if side < 0 else 286
        for k, yy in enumerate((34, 70, 106)):
            ramp = ('woad', 'oak', 'bronze')[(k + (side > 0)) % 3]
            round_shield(s, cx + (k % 2) * 10 * side, yy, 14, ramp, 'bronze' if ramp != 'bronze' else 'oak', 3.6, 'iron', (k + 1) % 3)
        s.put(s.rect(cx - 28, 0, cx + 28, 5), 'oak', 3.4)
    s.put(s.rect(0, 0, W, 16), 'oak', 2.6 + np.where(s.yy < 2, 1.2, np.where(s.yy > 13, -1.4, 0)))
    for x in range(8, W, 10):
        s.put(s.rect(x, 5, x + 5, 7), 'bronze', 2.4)
    s.put(s.rect(0, 16, W, 18), 'oak', 1.4)
    for x in (110, 210):
        banner(s, x, 18, 16, 38, 'woad', 3.2, False, x, 'bronze')
        s.put(s.polygon([(x + 8, 28), (x + 12, 34), (x + 8, 40), (x + 4, 34)]), 'bronze', 4.2)
    # the hall floor and two braziers
    s.put(s.rect(0, 176, W, H), 'oak', 1.6 + (s.yy - 176) / 40)
    for y in range(178, H, 6):
        s.put(s.rect(0, y, W, y + 1), 'oak', 0.9)
    for x in (96, 224):
        brazier(s, x, 190, 'iron', 'fire', 16, 8, '#ffb070', 1.8, 54)
    return s


SCENES = {'vesper': scene_vesper, 'strigoi': scene_strigoi, 'lilin': scene_lilin, 'draugr': scene_draugr,
          'frost': scene_frost, 'moonhowl': scene_moonhowl, 'bloodmaw': scene_bloodmaw, 'thornhide': scene_thornhide,
          'dawn': scene_dawn, 'gunwarden': scene_gunwarden, 'arcanum': scene_arcanum, 'nightblade': scene_nightblade,
          'bjorn': scene_bjorn}


def backdrop(key):
    return SCENES[key]().render()


# ============================================================================================
#                                           SIGILS
# ============================================================================================
# Each bloodline paints the same drawings with its own materials, so a talent keeps its shape
# across a pact and its colours tell the bloodline. Roles:
#   P  the bloodline's dominant colour (blood, glow, gems, liquid)
#   M  its metal or trim (crowns, rims, frames, hilts)
#   S  its dark secondary material (gums, bat wings, cloud, tower stone)
#   F  fur or hide (werewolf drawings)
#   X  a small accent (eyes, sparks)
for key, line_ in LINES.items():
    R['G_' + key] = tone_ramp(line_['light'])
R['L_nightblade'] = tone_ramp('#5a56c4')
R['fang'] = ['#3a3430', '#6e665a', '#b4ac98', '#e4dccb', '#f6f1e4', '#ffffff']
R['frost_fur'] = tone_ramp('#b8c8d8')
R['moon_fur'] = tone_ramp('#8a92b8')
R['maw_fur'] = tone_ramp('#7a5a44')
R['thorn_fur'] = tone_ramp('#6a5a3a')
R['bear_fur'] = ['#1c110b', '#38221a', '#5c3a28', '#85563a', '#b07a50', '#d9a678']   # honey-brown pelt (same as ui.R['bear'])
R['oakb'] = ['#1a0f08', '#33200f', '#523417', '#734b22', '#966a32', '#bf9552']
R['vial'] = ['#1a2a38', '#2e4a5e', '#4e7288', '#86a8bc', '#c4dcea', '#ffffff']

ROLES = {
    'vesper':     dict(P='L_vesper', M='gold', S='blackiron', F='gloom', X='A_vesper'),
    'strigoi':    dict(P='L_strigoi', M='bone', S='rot', F='rot', X='A_strigoi'),
    'lilin':      dict(P='L_lilin', M='silver', S='ink', F='ink', X='A_lilin'),
    'draugr':     dict(P='L_draugr', M='iron', S='blackiron', F='pewter', X='G_draugr'),
    'frost':      dict(P='L_frost', M='silver', S='steel', F='frost_fur', X='A_frost'),
    'moonhowl':   dict(P='L_moonhowl', M='silver', S='nightblue', F='moon_fur', X='A_moonhowl'),
    'bloodmaw':   dict(P='L_bloodmaw', M='bone', S='rust', F='maw_fur', X='A_bloodmaw'),
    'thornhide':  dict(P='L_thornhide', M='wood', S='bark', F='thorn_fur', X='A_thornhide'),
    'dawn':       dict(P='L_dawn', M='ivory', S='tan', F='tan', X='A_dawn'),
    'gunwarden':  dict(P='L_gunwarden', M='brass', S='leather', F='leather', X='A_gunwarden'),
    'arcanum':    dict(P='L_arcanum', M='gold', S='parch', F='parch', X='A_arcanum'),
    'nightblade': dict(P='L_nightblade', M='silver', S='night', F='night', X='A_nightblade'),
    'bjorn':      dict(P='L_bjorn', M='brass', S='oakb', F='bear_fur', X='A_bjorn'),
}


def keyof(k):
    return {'P': k['P'], 'M': k['M'], 'S': k['S'], 'F': k['F'], 'X': k['X'], 'W': 'fang', 'D': 'dark',
            'I': 'silver', 'L': 'leather', 'G': 'vial', 'B': 'bone', 'O': 'white'}


def grid_icon(text, extra=None):
    """A drawing from a 16-row grid in role letters (see ROLES)."""
    def draw(g, k):
        key = keyof(k)
        key.update({c: (k[v[0]] if v[0] in k else v[0], v[1]) for c, v in (extra or {}).items()})
        g.add(text, key)
    return draw


def hi(g, pts, mat, tone=5):
    for x, y in pts:
        _set(g, x, y, mat, tone, mat + 'h')


def hourglass_small(g, k, x, y):
    """A 5x5 hourglass with its top-left at (x, y): the shared mark for 'lasts longer'."""
    for i in range(5):
        _set(g, x + i, y, k['M'], 4 if i < 2 else 3, 'hgm')
        _set(g, x + i, y + 4, k['M'], 3 if i < 2 else 2, 'hgm2')
    for xx, yy, t in ((x + 1, y + 1, 4), (x + 2, y + 1, 4), (x + 3, y + 1, 3), (x + 2, y + 2, 5), (x + 2, y + 3, 3),
                      (x + 1, y + 3, 3), (x + 3, y + 3, 2)):
        _set(g, xx, yy, k['P'], t, 'hgp')


SIGIL = {}


def sigil(pact, *idx):
    def reg(f):
        for i in idx:
            SIGIL[(pact, i)] = f
        return f
    return reg


# ---- vampire talents
sigil(1, 0)(grid_icon(mirror("""
........
..222222
..W22222
..WW....
...W....
...W....
.......P
......PP
.....PPP
....PPPP
....PPPP
....PPPP
....PPPP
.....PPP
......PP
........"""), None))


@sigil(1, 1)
def _(g, k):
    grid_icon(mirror("""
........
........
..PPPP..
.PPPPPP.
.PPPPPPP
.PPPPPPP
.PPPPPPP
.PPPPPPP
..PPPPPP
...PPPPP
....PPPP
.....PPP
......PP
........
........
........"""))(g, k)
    for x, y in ((5, 5), (10, 5)):
        _set(g, x, y, 'dark', 1, 'hole')
        _set(g, x, y + 1, k['P'], 2, 'drip')
    _set(g, 10, 7, k['P'], 1, 'drip2')
    hi(g, [(3, 4), (4, 3), (2, 5)], k['P'])
    for x, y, t in ((13, 1, 5), (12, 1, 3), (14, 1, 3), (13, 0, 3), (13, 2, 3)):
        _set(g, x, y, k['M'], t, 'spark')


@sigil(1, 2)
def _(g, k):
    grid_icon(mirror("""
........
........
S.......
SS......
SSS...S.
SSSS..SS
SSSSSSSS
SSSSSSSS
.SSSSSSS
.S.SSSSS
....S.SS
......SS
........
........
........
........"""))(g, k)
    for x in (6, 9):
        _set(g, x, 7, k['P'], 5, 'eye')
    hourglass_small(g, k, 6, 11)


@sigil(1, 3)
def _(g, k):
    """A dark moon sliding across the sun: a thin bright crescent and a few corona rays."""
    for a, ln in ((200, 7.4), (160, 6.8), (240, 6.8), (120, 6.2), (280, 6.2)):
        r = math.radians(a)
        line(g, 7 + math.cos(r) * 5.6, 8 + math.sin(r) * 5.6, 7 + math.cos(r) * ln, 8 + math.sin(r) * ln, k['P'], 3, 'ray%d' % a)
    disc(g, 7, 8, 5.4, k['P'], None, 'sun')
    disc(g, 8.6, 6.8, 4.9, k['S'], 1, 'moon')
    ringp(g, 8.6, 6.8, 4.0, 4.9, k['S'], 2, 'moon', 120, 220)
    hi(g, [(3, 9), (3, 10), (4, 11)], k['P'])


@sigil(1, 4)
def _(g, k):
    grid_icon("""
................
................
..........P.....
.........PP.....
........PPPP....
.......PPPPPP...
.......PPPPPP...
......PPPPPPPP..
......PPPPPPPP..
......PPPPPPPP..
.......PPPPPP...
........PPPP....
................
................
................
................""")(g, k)
    for y, x0, x1, t in ((6, 1, 5, 4), (9, 0, 4, 3), (12, 2, 7, 3)):
        line(g, x0, y, x1, y, k['M'], t, 'st%d' % y)
    hi(g, [(8, 7), (8, 8)], k['P'])


sigil(1, 5)(grid_icon(mirror("""
........
........
........
........
......SS
....SSWW
..SSWWPP
.SWWWPPD
.SWWWPPD
..SSWWPP
....SSWW
......SS
........
........
........
........"""), None))


@sigil(1, 6)
def _(g, k):
    grid_icon(mirror("""
........
.......P
......PP
......PP
........
..MMMMMM
..MPPPPP
...MPPPP
....MMMM
.....MMM
......MM
......MM
.....MMM
...MMMMM
........
........"""))(g, k)
    hi(g, [(4, 6), (5, 6)], k['P'])
    hi(g, [(3, 5), (4, 5)], k['M'])


@sigil(1, 7)
def _(g, k):
    grid_icon(mirror("""
........
......MM
.....MMM
....MM..
....MM..
....MM..
.....MM.
..MMMMMM
..MMMMMM
......MM
......MM
......MM
......MM
.....MMM
........
........"""))(g, k)
    for x, y in ((6, 3), (7, 3), (8, 3), (9, 3), (6, 4), (7, 4), (8, 4), (9, 4), (7, 5), (8, 5)):
        _set(g, x, y, k['P'], None, 'gem')
    hi(g, [(6, 3)], k['P'])


# ---- werewolf talents
@sigil(2, 0)
def _(g, k):
    g.add(ui.WOLF, {'P': k['F'], 'J': 'fang', 'D': 'dark', 'e': (k['P'], 5)}, -1, 1)
    for y, ph in ((3, 0), (6, 1), (9, 2)):
        for i in range(4):
            yy = y + (1 if (i + ph) % 4 in (1, 2) else 0)
            _set(g, 11 + i, yy, k['P'], 4 - (i > 1), 'wisp%d' % y)


@sigil(2, 1)
def _(g, k):
    slashes(g, k['P'], 3, 2, 2, 11, 3, 1.0)
    for x, y in ((3, 13), (8, 14)):
        _set(g, x, y, k['P'], 2, 'dr')


@sigil(2, 2)
def _(g, k):
    grid_icon("""
................
....FF..FF......
....FF..FF......
.FF.FF..FF.FF...
.FF........FF...
.FF........FF...
................
.....FFFF.......
....FFFFFF......
...FFFFFFFF.....
...FFFFFFFF.....
...FFF..FFF.....
................
................
................
................""")(g, k)
    hi(g, [(4, 1), (8, 1), (1, 3), (11, 3), (5, 7), (4, 8)], k['F'])
    hourglass_small(g, k, 10, 10)


WOLF_HEAD = mirror("""
........
.F......
.FF.....
.FfF....
.FfFF...
.FFFFFFF
FFFFFFFF
.FFFXFFF
..FFFFFF
...FFFFf
....FFFf
.....FFf
.....FFD
......FF
........
........""")
WOLF_SKULL = mirror("""
........
.B......
.BB.....
.BBB....
.BBBB...
.BBBBBBB
..BBBBBB
..BXXBBB
..BXBBBB
...BBBBB
...BBBBB
....BBBB
....BBBD
....BWBW
.....BBB
........""")


@sigil(2, 3)
def _(g, k):
    grid_icon(WOLF_HEAD, {'X': ('P', 5)})(g, k)
    for x, y in ((6, 1), (9, 1), (6, 2), (7, 2), (8, 2), (9, 2), (6, 3), (7, 3), (8, 3), (9, 3)):
        _set(g, x, y, k['M'], None, 'crown')
    hi(g, [(6, 1), (6, 2)], k['M'])
    _set(g, 7, 1, k['P'], 5, 'gem')
    _set(g, 8, 1, k['P'], 5, 'gem')


@sigil(2, 4)
def _(g, k):
    grid_icon(mirror("""
........
........
..PPPP..
.PPPPPP.
.PPPPPPP
.PPPPPPP
.PPPPPPP
.PPPPPPP
..PPPPPP
...PPPPP
....PPPP
.....PPP
......PP
........
........
........"""))(g, k)
    for k2, (x0, y0) in enumerate(((4, 3), (7, 4), (10, 5))):
        for i in range(4):
            _set(g, x0 - i * .5 + 1, y0 + i * 1.6, k['F'], 5 - (i > 1), 'cl%d' % k2)
    hi(g, [(3, 4), (2, 5)], k['P'])


@sigil(2, 5)
def _(g, k):
    crescent(g, 7.5, 4.5, 4.2, 2.2, -1.4, 3.6, k['M'])
    for y0, t in ((8, 4), (11, 3)):
        for i in range(4):
            _set(g, 7 - i, y0 + i, k['P'], t, 'ch%d' % y0)
            _set(g, 8 + i, y0 + i, k['P'], t - 1, 'ch%d' % y0)
            _set(g, 7 - i, y0 + i + 1, k['P'], t - 1, 'ch%d' % y0)
            _set(g, 8 + i, y0 + i + 1, k['P'], t - 2, 'ch%d' % y0)


sigil(2, 6)(grid_icon("""
................
................
................
..FF........FF..
...FFF....FFF...
................
...FFWWWWWWW....
..FWWPPPPPWWF...
.FWWPPDDPPPWWF..
..FWWPPPPPWWF...
....WWWWWWW.....
................
................
................
................
................""", {'d': ('P', 5)}))


@sigil(2, 7)
def _(g, k):
    grid_icon(WOLF_SKULL, {'X': ('P', 5)})(g, k)
    for x, y in ((4, 8), (11, 7)):
        _set(g, x, y, k['P'], 3, 'eye2')


# ---- Bjornheim Hold: the werewolf talents that show a wolf are drawn as bears for this line (roles as above)
LINE_SIGIL = {}


def line_sigil(key, *idx):
    def reg(f):
        for i in idx:
            LINE_SIGIL[(key, i)] = f
        return f
    return reg


BEAR_HEAD = mirror("""
........
.FFF....
FFfFFFFF
FFFFFFFF
FFFFFFFF
FFFXFFFF
FFFFFFFF
.FFFFWWW
.FFFWWWW
..FFWWDD
..FFWWDD
...FFWWW
....FFFF
........
........
........""")


@line_sigil('bjorn', 0)
def _(g, k):
    # a bear's head in profile, nose up, scent rolling off it
    grid_icon("""
................
.....FF.........
....FFFF........
...FFFFFFFF.....
..FFFFFFFFFF....
..FFFFXFFFFWWW..
..FFFFFFFFWWWWD.
..FFFFFFFFFWWWD.
...FFFFFFFFWWW..
....FFFFFFFFF...
.....FFFFFFF....
................
................
................
................
................""", {'X': ('P', 5)})(g, k)
    hi(g, [(4, 4), (5, 3)], k['F'])
    for y, ph in ((2, 0), (5, 1), (8, 2)):
        for i in range(3):
            yy = y + (1 if (i + ph) % 4 in (1, 2) else 0)
            _set(g, 13 + i - (1 if y == 8 else 0), yy, k['P'], 4 - (i > 1), 'wisp%d' % y)


@line_sigil('bjorn', 3)
def _(g, k):
    # the jarl: a bear with a bronze circlet and a woad stone
    grid_icon(BEAR_HEAD, {'X': ('P', 5)})(g, k)
    for x in range(3, 13):
        _set(g, x, 4, k['M'], None, 'crown')
    hi(g, [(3, 4), (4, 4)], k['M'])
    _set(g, 7, 4, k['P'], 5, 'gem')
    _set(g, 8, 4, k['P'], 5, 'gem')
    _set(g, 7, 3, k['M'], 5, 'crown')
    _set(g, 8, 3, k['M'], 5, 'crown')


@line_sigil('bjorn', 7)
def _(g, k):
    # a bear whose eyes burn with woad rune light
    grid_icon(BEAR_HEAD, {'X': ('P', 5)})(g, k)
    for x, y in ((3, 5), (12, 5)):
        _set(g, x, y, k['P'], 4, 'eye2')
    for y in (1, 2):
        _set(g, 7, y, k['P'], 5, 'rune')
        _set(g, 8, y, k['P'], 3, 'rune')
    _set(g, 6, 2, k['P'], 4, 'rune'); _set(g, 9, 2, k['P'], 3, 'rune')


# ---- hunter talents
@sigil(3, 0)
def _(g, k):
    grid_icon(mirror("""
........
.......I
.......I
.......I
.......I
.......I
.......I
.......I
.......I
...MMMMP
.......L
.......L
.......L
......MM
......MM
........"""))(g, k)
    hi(g, [(7, 1), (7, 2), (7, 3), (7, 4)], 'silver')
    for x, y, t in ((3, 3, 5), (2, 3, 3), (4, 3, 3), (3, 2, 3), (3, 4, 3)):
        _set(g, x, y, k['X'], t, 'spark')


sigil(3, 1)(grid_icon("""
................
......MMMM......
.......GG.......
.......GG.......
......GGGG......
....GGGGGGGG....
...GPPPPPPPPG...
..GPPPPWWPPPPG..
..GPPPPWWPPPPG..
..GPPWWWWWWPPG..
..GPPWWWWWWPPG..
..GPPPPWWPPPPG..
...GPPPWWPPPG...
....GPPPPPPG....
.....GGGGGG.....
................"""))


sigil(3, 2)(grid_icon("""
................
..MMMMMMMMMMMM..
...GGGGGGGGGG...
...GPPPPPPPPG...
....GPPPPPPG....
.....GPPPPG.....
......GPPG......
.......PP.......
......G.PG......
.....G..P.G.....
....G...P..G....
...G...PPP..G...
...GPPPPPPPPG...
..MMMMMMMMMMMM..
................
................"""))


sigil(3, 3)(grid_icon("""
................
.......MM.......
......MMMM......
......M..M......
.....M....M.....
.....M.WW.M.....
....M.WPPW.M....
....MWPDDPWM....
...M.WPDDPW.M...
...M..WPPW..M...
..M....WW....M..
..M..........M..
.MMMMMMMMMMMMMM.
................
................
................"""))


@sigil(3, 4)
def _(g, k):
    for y, x1, r, t in ((4, 9, 2.0, 4), (8, 11, 2.0, 3), (12, 7, 1.6, 3)):
        line(g, 1, y, x1, y, k['P'], t, 'w%d' % y)
        ringp(g, x1, y - r, r - .6, r + .5, k['P'], t, 'w%d' % y, 270, 140)
    for x, y in ((12, 13), (13, 12), (14, 11)):
        _set(g, x, y, 'fang', 5, 'feather')
    line(g, 10, 14, 14, 10, 'fang', 4, 'feather')


sigil(3, 5)(grid_icon("""
................
.......MM.......
......M..M......
.......MM.......
.....MMMMMM.....
....MMMMMMMM....
....MPPPPPPM....
....MPPwwPPM....
....MPwOOwPM....
....MPwOOwPM....
....MPPwwPPM....
....MPPPPPPM....
...MMMMMMMMMM...
....MMMMMMMM....
................
................"""))


sigil(3, 6)(grid_icon("""
................
..MMMMMMMMMMMM..
..MPPPPWWPPPPM..
..MPPPPWWPPPPM..
..MWWWWWWWWWWM..
..MWWWWWWWWWWM..
..MPPPPWWPPPPM..
..MPPPPWWPPPPM..
...MPPPWWPPPM...
...MPPPWWPPPM...
....MPPWWPPM....
.....MPWWPM.....
......MWWM......
.......MM.......
................
................"""))


@sigil(3, 7)
def _(g, k):
    grid_icon(mirror("""
........
........
.......P
......PP
......PO
.....PPO
......PP
.......D
.....WWW
.....WWW
.....WWW
.....WWW
.....WWW
...MMMMM
....MMMM
........"""))(g, k)
    _set(g, 6, 9, 'fang', 2, 'drip')
    _set(g, 6, 10, 'fang', 2, 'drip')


# ---- general talents, the same drawing for every pact
@sigil(0, 12)
def _(g, k):
    grid_icon("""
................
................
......PPPP......
.....PPPPPP.....
....PPPPPPPP....
...PPPPPPPPPP...
..MMMMMMMMMMMM..
...PPPPPPPPPP...
....PPPPPPPP....
.....PPPPPP.....
......PPPP......
.......PP.......
................
................
................
................""")(g, k)
    hi(g, [(6, 3), (5, 4), (4, 5), (6, 4)], k['P'])
    for x, y in ((13, 2), (2, 11)):
        for dx, dy, t in ((0, 0, 5), (1, 0, 3), (-1, 0, 3), (0, 1, 3), (0, -1, 3)):
            _set(g, x + dx, y + dy, k['X'], t, 'sp%d' % x)
    for x in (5, 7, 9):
        _set(g, x + 1, 13, k['P'], 3, 'flow')
        _set(g, x + 1, 14, k['P'], 2, 'flow')


@sigil(0, 13)
def _(g, k):
    disc(g, 7.5, 8.5, 6.4, k['M'], None, 'case')
    disc(g, 7.5, 8.5, 4.9, 'fang', None, 'face')
    for x, y in ((7, 1), (8, 1), (6, 0), (7, 0), (8, 0), (9, 0)):
        _set(g, x, y, k['M'], 4 if y == 0 else 3, 'crown')
    for x, y in ((12, 3), (13, 3), (13, 4)):
        _set(g, x, y, k['M'], 3, 'btn')
    line(g, 7, 8, 7, 5, 'dark', 2, 'hand')
    line(g, 8, 8, 10, 10, k['P'], 3, 'hand2')
    _set(g, 7, 8, k['P'], 5, 'hub')
    for x, y in ((7, 4), (11, 8), (7, 12), (3, 8)):
        _set(g, x, y, 'fang', 2, 'tick')


@sigil(0, 14)
def _(g, k):
    ringp(g, 7.5, 7.5, 2.6, 3.8, k['P'], None, 'ring')
    disc(g, 7.5, 7.5, 1.1, k['P'], 5, 'dot')
    for (x, y), pts in (((7.5, 0), [(7.5, 0.2), (4.6, 3), (10.6, 3)]),):
        pass
    arrows = {
        'n': [(8, .2), (4.8, 3.4), (11.2, 3.4)], 's': [(8, 15.8), (4.8, 12.6), (11.2, 12.6)],
        'w': [(.2, 8), (3.4, 4.8), (3.4, 11.2)], 'e': [(15.8, 8), (12.6, 4.8), (12.6, 11.2)]}
    for name, pts in arrows.items():
        poly(g, pts, k['M'], None, 'a' + name)


@sigil(0, 15)
def _(g, k):
    ringp(g, 7.5, 7.5, 5.4, 6.9, k['M'], None, 'loop', 320, 230)
    poly(g, [(9.2, 0.0), (13.8, 2.6), (9.2, 4.6)], k['M'], None, 'head')
    grid_icon("""
................
................
................
................
................
.....PP..PP.....
....PPPPPPPP....
....PPPPPPPP....
.....PPPPPP.....
......PPPP......
.......PP.......
................
................
................
................
................""")(g, k)
    hi(g, [(5, 6), (5, 5)], k['P'])


# ---- power upgrades (each shortens one power's cooldown)
sigil(0, 16)(grid_icon("""
................
......MMMMM.....
..W...LLLLL.....
.WW...LLLLL.....
.WWW..LLLLL.....
..WWW.LLLLL.....
...WWWLLLLL.....
....WWLLLLL.....
......LLLLLL....
......LLLLLLLL..
......LLLLLLLLL.
......MMMMMMMMM.
................
..PP.PPPP.......
................
................"""))


@sigil(0, 17)
def _(g, k):
    disc(g, 3, 7.5, 1.6, k['P'], None, 'dot')
    for r, t in ((4.2, 4), (7.2, 3), (10.2, 2)):
        ringp(g, 3, 7.5, r - .6, r + .6, k['P'], t, 'arc%d' % r, 305, 55)


sigil(0, 18)(grid_icon(mirror("""
........
...MM.MM
...MMMMM
....SSSS
....SSSS
....SSSP
....SSSP
....SSSS
...MMMMM
....SSSS
....SSSS
....SSSD
....SSSD
...SSSSD
..MMMMMM
........""")))


@sigil(0, 19)
def _(g, k):
    star(g, 7.5, 4.2, 4.2, 1.8, 5, k['M'])
    for y0, t in ((9, 4), (12, 3)):
        for i in range(4):
            for dy in (0, 1):
                _set(g, 7 - i, y0 + i + dy, k['P'], t - dy, 'c%d' % y0)
                _set(g, 8 + i, y0 + i + dy, k['P'], t - dy - 1, 'c%d' % y0)


# ---- powers: index 20 is Powers.NAMES[pact][0], 21..24 are NAMES[pact][1..4]
sigil(1, 20)(grid_icon("""
................
................
.........PPPP...
.......PPPPPPP..
......PPP...PPP.
.....PPP...PPPP.
....PPP....PPP..
...PPPP.........
..PPPPP.........
.PPPPPP....P....
.PPPPPPP..PPP...
..PPPPPPPPPPPP..
...PPPPPPPPPPPP.
.PPPPPPPPPPPPPPP
................
................"""))


@sigil(1, 21)
def _(g, k):
    grid_icon("""
................
................
................
...........S....
..........SS....
.......S.SSS..S.
.......SSSSSSSS.
.......SSSSSSSS.
........SSSSSS..
.........SSS.S..
..........S.....
................
................
................
................
................""")(g, k)
    _set(g, 11, 7, k['P'], 5, 'eye')
    _set(g, 13, 7, k['P'], 5, 'eye2')
    for y, x0, x1, t in ((5, 1, 5, 4), (8, 0, 6, 3), (11, 2, 8, 3)):
        line(g, x0, y, x1, y, k['P'], t, 'st%d' % y)


@sigil(1, 22)
def _(g, k):
    grid_icon("""
................
................
.....SSSS.......
....SSSSSS.SSS..
..SSSSSSSSSSSSS.
.SSSSSSSSSSSSSS.
.SSSSSSSSSSSSSSS
.SSSSSSSSSSSSSSS
..SSSSSSSSSSSSS.
...S..S...S..S..
...S......S.....
......S.........
................
................
................
................""")(g, k)
    for x in (5, 10):
        _set(g, x, 6, k['P'], 5, 'eye')
        _set(g, x, 7, k['P'], 3, 'eye')
    for x, y in ((3, 12), (10, 12), (6, 13)):
        _set(g, x, y, k['P'], 2, 'drip')


sigil(1, 23)(grid_icon("""
................
..MMMMMMMMMMMM..
..MPPPPPPPPPPM..
..MPPPPWPPPPPM..
..MPPPWWWPPPPM..
..MPPPWWWPPPPM..
..MPPWWWWWPPPM..
..MPPWWWWWPPPM..
...MPPWWWPPPM...
...MPPPPPPPPM...
....MPPPPPPM....
.....MPPPPM.....
......MPPM......
.......MM.......
................
................"""))


@sigil(1, 24)
def _(g, k):
    line(g, 3, 14, 11, 2, 'wood', None, 'haft')
    line(g, 4, 14, 12, 2, 'wood', 2, 'haft')
    for i in range(9):
        t = i / 8
        x = 11 - 9 * t + math.sin(t * math.pi) * -1
        y = 2 + math.sin(t * math.pi) * 3.6 - t * 0
        _set(g, x, y, k['M'], 4, 'blade')
        _set(g, x, y + 1, k['M'], 3 if i > 1 else 4, 'blade')
    _set(g, 2, 4, k['M'], 5, 'tip')
    disc(g, 11, 10, 2.2, k['P'], None, 'soul')
    for x, y, t in ((12, 13, 3), (13, 14, 2), (11, 13, 3)):
        _set(g, x, y, k['P'], t, 'soul')
    _set(g, 10, 9, k['P'], 5, 'soulh')


@sigil(2, 20)
def _(g, k):
    grid_icon("""
................
................
............FF..
...........FFF..
..........FFF...
...F.....FFF.F..
...FF...FFF.FF..
...FFF.FFFFFF...
....FFFFFFFF....
....FFXFFFF.....
...FFFFFFF......
...FFFFFFF......
..FFFFFFFF......
..FFFFFFFFF.....
.FFFFFFFFFFF....
................""", {'X': ('P', 5)})(g, k)
    for x, y in ((11, 6), (12, 5)):
        _set(g, x, y, 'dark', 1, 'mouth')
    for r, t in ((2.4, 4), (4.4, 3)):
        ringp(g, 14, 1.5, r - .5, r + .5, k['P'], t, 'arc%d' % r, 100, 200)
    hi(g, [(4, 7), (5, 8), (3, 6)], k['F'])


@sigil(2, 21)
def _(g, k):
    grid_icon("""
................
................
...........F.F..
..........FFFF..
.........FFFFFF.
F........FFFFX..
FF......FFFF....
.FF...FFFFFFF...
..FFFFFFFFFFFFF.
...FFFFFFFF..FF.
...FFFFFFF......
..FFF...........
.FF.............
FF..............
................
................""", {'X': ('P', 5)})(g, k)
    for y, x0, x1, t in ((12, 6, 9, 3), (13, 9, 13, 4), (11, 11, 14, 2)):
        line(g, x0, y, x1, y, k['P'], t, 'm%d' % y)


@sigil(2, 22)
def _(g, k):
    for i in range(3):
        a = math.radians(i * 60 + 90)
        x0, y0 = 7.5 + math.cos(a) * 6.5, 7.5 + math.sin(a) * 6.5
        x1, y1 = 7.5 - math.cos(a) * 6.5, 7.5 - math.sin(a) * 6.5
        line(g, x0, y0, x1, y1, k['P'], 4, 'arm%d' % i)
        for s_ in (-1, 1):
            for d in (4.2,):
                bx, by = 7.5 + math.cos(a) * d * s_, 7.5 + math.sin(a) * d * s_
                for da in (-50, 50):
                    b = a + math.radians(da) + (math.pi if s_ < 0 else 0)
                    _set(g, bx + math.cos(b) * 1.6, by + math.sin(b) * 1.6, k['P'], 3, 'arm%d' % i)
    disc(g, 7.5, 7.5, 1.4, 'white', 5, 'core')


@sigil(2, 23)
def _(g, k):
    disc(g, 7.5, 7.5, 6.6, k['M'], None, 'rim')
    disc(g, 7.5, 7.5, 5.0, k['S'], None, 'face')
    for x, y in ((5, 4), (7, 3), (9, 3), (11, 4)):
        _set(g, x, y, k['P'], 4, 'toe%d' % x)
        _set(g, x, y + 1, k['P'], 3, 'toe%d' % x)
    for x, y, t in ((6, 7, 4), (7, 7, 4), (8, 7, 4), (9, 7, 3), (5, 8, 4), (6, 8, 4), (7, 8, 3), (8, 8, 3), (9, 8, 3), (10, 8, 2),
                    (5, 9, 3), (6, 9, 3), (7, 9, 3), (8, 9, 2), (9, 9, 2), (10, 9, 2), (6, 10, 2), (9, 10, 2)):
        _set(g, x, y, k['P'], t, 'pad')
    for a in (45, 135, 225, 315):
        _set(g, 7.5 + math.cos(math.radians(a)) * 5.8, 7.5 + math.sin(math.radians(a)) * 5.8, 'white', 5, 'rivet')


@sigil(2, 24)
def _(g, k):
    crescent(g, 7.5, 3.6, 3.2, 1.8, -1.2, 2.8, k['M'])
    grid_icon("""
................
................
................
................
................
................
................
................
................
................
.SSSSS.SS.SSSSS.
SSSSSS.SS.SSSSSS
SSSSS.SSSS.SSSSS
SSSS.SSSSSS.SSSS
................
................""")(g, k)
    for x, y in ((6, 10), (6, 11), (5, 12), (4, 13), (9, 10), (9, 11), (10, 12), (11, 13), (7, 9), (8, 9)):
        _set(g, x, y, k['P'], 5, 'crack')
    for x, y in ((7, 7), (8, 7), (4, 8), (11, 8)):
        _set(g, x, y, k['P'], 3, 'dust')


@sigil(3, 20)
def _(g, k):
    star(g, 7.5, 7.5, 7.4, 4.4, 8, k['M'], -90)
    disc(g, 7.5, 7.5, 4.2, k['P'], None, 'sun')
    hi(g, [(6, 5), (5, 6), (6, 6)], k['P'])


@sigil(3, 21)
def _(g, k):
    grid_icon("""
................
................
.........FFFF...
........F.FFFF..
.......F.FFFFF..
......F.FFFFF...
.....F.FFFFF....
....F.FFFFF.....
...F.FFFF.......
..F.FFF.........
.F.FF...........
.F..............
................
................
................
................""")(g, k)
    for y, x0, x1, t in ((10, 7, 14, 4), (13, 3, 12, 3)):
        line(g, x0, y, x1, y, k['P'], t, 'g%d' % y)
    ringp(g, 13, 8.6, .8, 1.8, k['P'], 4, 'g10', 200, 100)


@sigil(3, 22)
def _(g, k):
    ringp(g, 6.5, 6.5, 4.2, 5.6, k['M'], None, 'rim')
    disc(g, 6.5, 6.5, 4.2, 'vial', 2, 'lens')
    grid_icon("""
................
................
................
................
.....WW.........
....WPPW........
....WPDW........
.....WW.........
................
................
................
................
................
................
................
................""")(g, k)
    for i in range(4):
        _set(g, 10 + i, 10 + i, 'wood', 3, 'h')
        _set(g, 11 + i, 10 + i, 'wood', 2, 'h')
    hi(g, [(4, 4)], 'vial', 5)


@sigil(3, 23)
def _(g, k):
    ringp(g, 7.5, 7.5, 5.6, 7.0, k['P'], None, 'halo')
    for x0, y0, x1, y1 in ((7, 2, 7, 13), (8, 2, 8, 13), (3, 6, 12, 6), (3, 7, 12, 7)):
        line(g, x0, y0, x1, y1, k['M'], None, 'cross')
    for a in (45, 135, 225, 315):
        x, y = 7.5 + math.cos(math.radians(a)) * 4, 7.5 + math.sin(math.radians(a)) * 4
        _set(g, x, y, k['P'], 5, 'spark')


@sigil(3, 24)
def _(g, k):
    for x, t in ((2, 3), (5, 4), (10, 4), (13, 3)):
        line(g, x, 0, x + (7.5 - x) * .3, 6, k['P'], t, 'ray%d' % x)
    grid_icon(mirror("""
........
......MM
.....MMM
...MMMMM
......II
......II
......II
......II
......II
......II
......II
......II
.......I
........
........
........"""))(g, k)
    hi(g, [(6, 4), (6, 5), (6, 6)], 'silver')


SIGIL_NAMES = {
    1: ['Thirst', 'Rapture', 'Veil', 'Eclipse', 'Blood Rush', 'Night Sight', 'Frugality', 'Immortal'],
    2: ['Scent', 'Frenzy', 'Kinship', 'Alpha', 'Wild Heart', 'Moon Leap', 'Instinct', 'Undying'],
    3: ['Discipline', 'Triage', 'Patience', 'Oracle', 'Second Wind', 'True Sight', 'Resolve', 'Last Light'],
}
POWER_NAMES = {
    1: ['Blood Tide', 'Night Rush', 'Gloom', 'Crimson Ward', 'Soul Harvest'],
    2: ['Rending Howl', 'Pounce', 'Frost Roar', 'Iron Hide', 'Moonquake'],
    3: ['Sunburst', 'Wind Step', 'Inquest', 'Sanctuary', 'Judgment'],
}
GENERAL = ['Conduit', 'Haste', 'Reach', 'Rebirth', 'Swift Step', 'Echo', 'Bastion', 'Ascension']


def sigil_name(pact, i):
    if i < 8:
        return SIGIL_NAMES[pact][i]
    if i < 12:
        return ''
    if i < 20:
        return GENERAL[i - 12]
    return POWER_NAMES[pact][i - 20]


def sigil_icon(key, i):
    pact = PACT_OF[key]
    f = LINE_SIGIL.get((key, i)) or SIGIL.get((pact, i)) or SIGIL.get((0, i))
    if f is None:
        return Image.new('RGBA', (16, 16))
    g = Glyph(16, 16)
    f(g, ROLES[key])
    g.outline()
    return g.render()


def sigils_sheet(key):
    sheet = Image.new('RGBA', (400, 16))
    for i in range(25):
        sheet.alpha_composite(sigil_icon(key, i), (i * 16, 0))
    return sheet


# ============================================================================================

# ============================================================================================
#                                         SEAL FRAMES
# ============================================================================================
# The octagon matches WebScreen.octagon(): |x| + |y| <= r + 2r/5, so oct() below is the
# Chebyshev distance with the corners cut at that slope. Bands are measured in oct units.

def oct_dist(u, v, size):
    r = size / 2
    return max(abs(u), abs(v), (abs(u) + abs(v)) * r / (r + r * .4))


def ramp_rgb(name, t):
    return rgb(R[name][max(0, min(5, int(round(t))))])[:3]


SEAL_STYLE = {
    1: dict(metal=('blackiron', 'pewter', 'blackiron'), sock='sockv', dimglass='glassdim'),
    2: dict(metal=('stonedim', 'stone', 'stone'), sock='sockw', dimglass='moondim'),
    3: dict(metal=('brassdim', 'brass', 'brass'), sock='sockh', dimglass='leatherdim'),
}
PACT_ACCENT = {1: 'glassred', 2: 'moonglow', 3: 'goldhot'}


def seal(pact, state, size=34, accent=None):
    """One octagon seal. Bands from the outside in: dark outline, the pact's ornamented band
    (gold edged once taken), an accent ring in the bloodline's colour, a dark lip and the socket."""
    st = SEAL_STYLE[pact]
    acc = accent or PACT_ACCENT[pact]
    metal = st['metal'][state]
    big = size > 24
    im = Image.new('RGBA', (size, size))
    px = im.load()
    c = size / 2
    rim_out = c - 1                      # outline beyond
    band_in = c - (4.2 if big else 2.2)  # the metal band
    acc_in = band_in - (1.2 if big else 0)
    sock = acc_in - (1 if big else 0)
    for y in range(size):
        for x in range(size):
            u, v = x + .5 - c, y + .5 - c
            d = oct_dist(u, v, size)
            if d > c:
                continue
            lit = (u + v) < 0           # top-left faces catch the light
            diag = abs(abs(u) - abs(v)) < 1.0 and d > band_in
            if d > rim_out:
                col = ramp_rgb('dark', 0 if not lit else 1)
                if state == 2:
                    col = ramp_rgb('gold', 1 if not lit else 2)
            elif d > band_in:
                # bevelled band: outer row lit top-left, inner row lit bottom-right
                outer = d > rim_out - 1
                inner = d <= band_in + 1
                t = 3
                if outer:
                    t = 4 if lit else 2
                elif inner:
                    t = 2 if lit else 3.6
                if state == 2 and outer:
                    col = ramp_rgb('gold', 5 if lit else 3)
                else:
                    col = ramp_rgb(metal, t - (.7 if state == 0 else 0))
                if diag and big and not outer:
                    col = ramp_rgb(metal, 1.5 if lit else 1)
            elif d > acc_in:
                t = (4 if lit else 3) if state else 2
                col = ramp_rgb(acc if state else st['dimglass'], t + (1 if state == 2 else 0))
            elif d > sock:
                col = ramp_rgb('dark', 1 if not lit else 0)
            else:
                # the socket: shadowed under its top-left lip, a faint lift on the bottom right
                t = 1.2
                if d > sock - 1.2:
                    t = 0.4 if lit else 2.2
                col = ramp_rgb(st['sock'], t)
                if state == 2 and d > sock - 1.2 and not lit:
                    col = ramp_rgb(acc, 2)
            px[x, y] = col + (255,)
    ornament(im, pact, state, size, acc, metal, band_in)
    return im


def ornament(im, pact, state, size, acc, metal, band_in):
    px = im.load()
    c = size / 2
    big = size > 24
    put = lambda x, y, col: px.__setitem__((int(x), int(y)), col + (255,)) if 0 <= x < size and 0 <= y < size else None
    mid = (c - 1 + band_in) / 2         # the middle of the band
    if pact == 1:
        # vampire: rivets on the four faces, red glass jewels set in the four cut corners
        for ax, ay in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            x, y = c - .5 + ax * mid, c - .5 + ay * mid
            put(x, y, ramp_rgb(metal, 5 if ax + ay < 0 else 4))
            put(x + 1, y + 1, ramp_rgb(metal, 1))
            if big:
                for s_ in (-6, 6):
                    xx, yy = x + (s_ if ay else 0), y + (s_ if ax else 0)
                    put(xx, yy, ramp_rgb(metal, 4.4))
        if big:
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                cx, cy = c + sx * mid * .62, c + sy * mid * .62
                g = acc if state else 'glassdim'
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if abs(dx) + abs(dy) <= 1:
                            t = 5 if (dx, dy) == (-1, 0) or (dx, dy) == (0, -1) else 3 if (dx, dy) == (0, 0) else 2
                            put(cx + dx - .5, cy + dy - .5, ramp_rgb(g, t - (0 if state else 1)))
    elif pact == 2:
        # werewolf: grooves cut into the runestone, glowing in the bloodline's colour when lit
        rnd = random.Random(size)
        ticks = 12 if big else 8
        for i in range(ticks):
            a = math.radians(i * 360 / ticks + 15)
            for k in range(2 if big else 1):
                rr = mid + (k - .5) * 1.0 if big else mid
                x, y = c - .5 + math.cos(a) * rr * 1.0, c - .5 + math.sin(a) * rr * 1.0
                x = max(1, min(size - 2, x))
                y = max(1, min(size - 2, y))
                if oct_dist(x + .5 - c, y + .5 - c, size) <= band_in or oct_dist(x + .5 - c, y + .5 - c, size) > c - 1.5:
                    continue
                col = ramp_rgb(acc, 4 if state == 2 else 3) if state else ramp_rgb(metal, 1)
                put(x, y, col)
        if big:
            # three claw marks raking the lower right face
            for k in range(3):
                x0, y0 = c + 5 + k * 2.2, c + 10.5
                for j in range(3):
                    put(x0 + j * .7, y0 + j - 1, ramp_rgb(metal, 1))
                    put(x0 + j * .7 + 1, y0 + j - 1, ramp_rgb(metal, 4))
    else:
        # hunter: brass rivets at the cut corners and stitched leather in the accent ring
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, y = c - .5 + sx * mid * .7, c - .5 + sy * mid * .7
            put(x, y, ramp_rgb('goldhot' if state else 'brassdim', 5 if sx + sy < 0 else 4))
            put(x + 1, y + 1, ramp_rgb(metal, 1))
        if big:
            for ax, ay in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                for s_ in (-4, -2, 0, 2, 4):
                    x = c - .5 + ax * mid + (s_ if ay else 0)
                    y = c - .5 + ay * mid + (s_ if ax else 0)
                    put(x, y, ramp_rgb(metal, 1.4))


def seal_sheet(pact, size, accent=None):
    sheet = Image.new('RGBA', (size * 3, size))
    for st in range(3):
        sheet.alpha_composite(seal(pact, st, size, accent), (st * size, 0))
    return sheet


def seal_lines(size):
    sheet = Image.new('RGBA', (size * 3, size * len(KEYS)))
    for i, key in enumerate(KEYS):
        sheet.alpha_composite(seal_sheet(PACT_OF[key], size, 'L_' + key), (0, i * size))
    return sheet


def review_seals(folder):
    """Seals at 1x with icons inside, at the sizes WebScreen draws them, and at 6x."""
    out = Image.new('RGBA', (len(KEYS) * 112 + 8, 3 * 44 + 10), (12, 8, 18, 255))
    for i, key in enumerate(KEYS):
        p = PACT_OF[key]
        sh, tl = seal_sheet(p, 34, 'L_' + key), seal_sheet(p, 20, 'L_' + key)
        icons = sigils_sheet(key)
        for st in range(3):
            x, y = 4 + i * 112, 4 + st * 44
            out.alpha_composite(sh.crop((st * 34, 0, st * 34 + 34, 34)), (x, y))
            ic = icons.crop((21 * 16, 0, 22 * 16, 16)).resize((20, 20), Image.NEAREST)
            out.alpha_composite(ic, (x + 7, y + 7))
            out.alpha_composite(tl.crop((st * 20, 0, st * 20 + 20, 20)), (x + 40, y + 7))
            out.alpha_composite(icons.crop((0, 0, 16, 16)), (x + 42, y + 9))
            out.alpha_composite(sh.crop((st * 34, 0, st * 34 + 34, 34)), (x + 64, y))
    out.save(folder / 'seals_1x.png')
    up(out, 3).save(folder / 'seals_3x.png')
    big = Image.new('RGBA', (102 * 3 + 120 + 8, 34 * 3 + 8), (12, 8, 18, 255))
    for p in (1, 2, 3):
        big.alpha_composite(seal_sheet(p, 34), (4, 4 + (p - 1) * 34))
        big.alpha_composite(seal_sheet(p, 20), (112, 4 + (p - 1) * 34))
    up(big, 6).save(folder / 'seals_6x.png')


SPOKE_HUE = [0xe0354f, 0xff8a1e, 0xffd84a, 0xa76bff, 0x7fa8d8, 0x58e0a0]
CORE = 130
ART_SPOTS = [(3.2, -10), (4.8, 13), (7.5, -12), (9.8, -28)]


def web_mock(key, w=427, h=240, zoom=1.0):
    """The Blood Web's centre over a bloodline backdrop, drawn the way WebScreen does it at the
    default zoom: backdrop scaled to cover, links, the pact core of seals and the first spoke nodes."""
    pact = PACT_OF[key]
    bg = Image.open(GUI / 'web' / f'backdrop_{key}.png').convert('RGBA')
    bw = max(w, int(math.ceil(h * 1.6)))
    bh = max(h, int(math.ceil(w / 1.6)))
    im = Image.new('RGBA', (w, h))
    im.alpha_composite(bg.resize((bw, bh), Image.NEAREST), ((w - bw) // 2, (h - bh) // 2))
    hue = rgb(LINES[key]['dominant'])[:3]
    cx, cy = w / 2, h / 2 + 10
    P = lambda x, y: (int(round(cx + x * zoom)), int(round(cy + y * zoom)))
    nodes = {'o': (0, 0)}
    for i in range(8):
        a = math.radians(-90 + 22.5 + 45 * i)
        nodes['t%d' % i] = (math.cos(a) * 48, math.sin(a) * 48)
    for j in range(12):
        a = math.radians(-90 + 15 + 30 * j)
        nodes['r%d' % j] = (math.cos(a) * 96, math.sin(a) * 96)
    for s_ in range(6):
        a = math.radians(-90 + s_ * 60)
        for r in range(1, 4):
            nodes['s%d_%d' % (s_, r)] = (math.cos(a) * (r * 34 + CORE), math.sin(a) * (r * 34 + CORE))
        for d, (rr, off) in enumerate(ART_SPOTS[:2]):
            b = math.radians(-90 + s_ * 60 + off)
            nodes['a%d_%d' % (s_, d)] = (math.cos(b) * (rr * 34 + CORE), math.sin(b) * (rr * 34 + CORE))
    edges = [('o', 't%d' % i) for i in range(8)]
    for j in range(12):
        deg = -90 + 15 + 30 * j
        edges.append(('t%d' % (round((deg + 90 - 22.5) / 45) % 8), 'r%d' % j))
    for s_ in range(6):
        for j in range(12):
            if abs(((-90 + 15 + 30 * j) - (-90 + s_ * 60) + 540) % 360 - 180) < 16:
                edges.append(('r%d' % j, 's%d_1' % s_))
        edges += [('s%d_1' % s_, 's%d_2' % s_), ('s%d_2' % s_, 's%d_3' % s_), ('s%d_3' % s_, 'a%d_0' % s_), ('s%d_3' % s_, 'a%d_1' % s_)]
    taken = {'o', 't0', 't1', 't2', 't7', 'r0', 'r1', 'r11', 's0_1', 's0_2'}
    d = ImageDraw.Draw(im)
    for a, b in edges:
        lit = a in taken and b in taken
        near = a in taken or b in taken
        col = hue if lit else (0x7a, 0x4a, 0x56) if near else (0x35, 0x26, 0x3a)
        d.line([P(*nodes[a]), P(*nodes[b])], fill=col + (255,), width=1)
    open_ = {n for a, b in edges for n in (a, b) if (a in taken) != (b in taken)} - taken
    seal34, seal20 = seal_lines(34).crop((0, KEYS.index(key) * 34, 102, KEYS.index(key) * 34 + 34)), \
        seal_lines(20).crop((0, KEYS.index(key) * 20, 60, KEYS.index(key) * 20 + 20))
    icons = sigils_sheet(key)
    arts = Image.open(GUI / 'arts.png').convert('RGBA')
    frames = Image.open(GUI / f'web/frames_{pact}.png').convert('RGBA')
    webicons = Image.open(GUI / 'web/icons.png').convert('RGBA')
    for name, (x, y) in nodes.items():
        X, Y = P(x, y)
        st = 2 if name in taken else 1 if name in open_ else 0
        if name == 'o':
            im.alpha_composite(frames.crop((st * 34, 46, st * 34 + 34, 80)).resize((20, 20), Image.NEAREST), (X - 10, Y - 10))
            im.alpha_composite(webicons.crop((96, 16, 112, 32)).resize((12, 12), Image.NEAREST), (X - 6, Y - 6))
            continue
        if name[0] == 's':
            col = (0xff, 0xcb, 0x78) if st == 2 else tuple(SPOKE_HUE[int(name[1])].to_bytes(3, 'big')) if st else (0x78, 0x63, 0x7a)
            for j in range(-5, 6):
                ww = 5 - abs(j)
                d.line([(X - ww, Y + j), (X + ww, Y + j)], fill=col + (255,))
            continue
        big = name[0] in 'ra' and not (name[0] == 'r' and int(name[1:]) % 3)
        size = 26 if big else 16
        fs = 34 if big else 20
        frame = (seal34 if big else seal20).crop((st * fs, 0, st * fs + fs, fs)).resize((size, size), Image.NEAREST)
        im.alpha_composite(frame, (X - size // 2, Y - size // 2))
        if name[0] == 't':
            ic = icons.crop((int(name[1]) * 16, 0, int(name[1]) * 16 + 16, 16))
        elif name[0] == 'r':
            j = int(name[1:])
            q, role = j // 3, j % 3
            t = 21 + q if role == 0 else 16 + q if role == 1 else 12 + q
            ic = icons.crop((t * 16, 0, t * 16 + 16, 16))
        else:
            own = [i for i, x in enumerate(ui.parse_arts()) if x['line'] == KEYS.index(key)]
            n = own[(int(name[1]) * 2 + int(name[3])) % len(own)]
            ic = arts.crop(((n % 16) * 16, (n // 16) * 16, (n % 16) * 16 + 16, (n // 16) * 16 + 16))
        isz = round(size * (20 / 34 if big else 16 / 20))
        ic = ic.resize((isz, isz), Image.NEAREST)
        if st == 0:
            dark = Image.new('RGBA', ic.size, (16, 10, 24, 154))
            ic = Image.alpha_composite(ic, Image.composite(dark, Image.new('RGBA', ic.size), ic.split()[3]))
        im.alpha_composite(ic, (X - isz // 2, Y - isz // 2))
    # the header and footer bars WebScreen draws over everything
    d.rectangle([0, 0, w, 25], fill=(0x10, 0x0a, 0x18, 255))
    d.line([0, 25, w, 25], fill=(0x75, 0x50, 0x3c, 255))
    d.rectangle([0, h - 16, w, h], fill=(0x10, 0x0a, 0x18, 238))
    return im


def gallery(path):
    font = Font()
    names = lambda p: [sigil_name(p, i) for i in range(25)]
    panels = []
    for key in KEYS:
        m = web_mock(key)
        font.draw(m, 6, 9, LINES[key]['name'], LINES[key]['dominant'])
        panels.append(m)
    pw, ph = panels[0].size
    top = Image.new('RGBA', (4 * (pw + 4) + 4, ((len(KEYS) + 3) // 4) * (ph + 4) + 4), (8, 5, 16, 255))
    for i, m in enumerate(panels):
        top.alpha_composite(m, (4 + (i % 4) * (pw + 4), 4 + (i // 4) * (ph + 4)))
    S = 4
    cell = 16 * S + 4
    rows = []
    for key in KEYS:
        sheet = sigils_sheet(key)
        idx = [i for i in range(25) if not 8 <= i <= 11]
        row = Image.new('RGBA', (len(idx) * cell + 8, 16 * S + 44), (14, 10, 20, 255))
        font.draw(row, 4, 3, LINES[key]['name'] + '  -  sigils_' + key + '.png  (1x below each)', LINES[key]['dominant'])
        for n, i in enumerate(idx):
            ic = sheet.crop((i * 16, 0, i * 16 + 16, 16))
            row.alpha_composite(up(ic, S), (4 + n * cell, 14))
            row.alpha_composite(ic, (4 + n * cell, 16 * S + 16))
            font.draw(row, 22 + n * cell, 16 * S + 20, font.fit(sigil_name(PACT_OF[key], i), cell - 20), '#d3c1bf', False)
        rows.append(row)
    seals = Image.open(GUI / 'web/seal_lines.png').convert('RGBA')
    tal = Image.open(GUI / 'web/talent_lines.png').convert('RGBA')
    srow = Image.new('RGBA', (len(KEYS) * 112 + 8, 3 * 44 + 22), (14, 10, 20, 255))
    font.draw(srow, 4, 3, 'Seal frames: locked / open / taken, per bloodline (seal_lines 34px, talent_lines 20px)', '#e3ad66')
    for i, key in enumerate(KEYS):
        icons = sigils_sheet(key)
        for st in range(3):
            x, y = 4 + i * 112, 16 + st * 44
            srow.alpha_composite(seals.crop((st * 34, i * 34, st * 34 + 34, i * 34 + 34)), (x, y))
            srow.alpha_composite(icons.crop((21 * 16, 0, 22 * 16, 16)).resize((20, 20), Image.NEAREST), (x + 7, y + 7))
            srow.alpha_composite(tal.crop((st * 20, i * 20, st * 20 + 20, i * 20 + 20)), (x + 40, y + 7))
            srow.alpha_composite(icons.crop((0, 0, 16, 16)), (x + 42, y + 9))
    srow = up(srow, 2)
    width = max(top.width, max(r.width for r in rows), srow.width)
    height = top.height + sum(r.height for r in rows) + srow.height + 12
    out = Image.new('RGBA', (width, height), (8, 5, 16, 255))
    out.alpha_composite(top, (0, 0))
    y = top.height + 4
    for r in rows:
        out.alpha_composite(r, (0, y))
        y += r.height
    out.alpha_composite(srow, (0, y + 4))
    out.save(path)


def vanilla_effects(n=24):
    out = []
    try:
        import zipfile
        from io import BytesIO
        with zipfile.ZipFile(ui.JAR) as jar:
            for nm in sorted(x for x in jar.namelist() if x.startswith('assets/minecraft/textures/mob_effect/') and x.endswith('.png'))[:n]:
                out.append(Image.open(BytesIO(jar.read(nm))).convert('RGBA'))
    except Exception:
        pass
    return out


def review_sigils(folder):
    """Every bloodline's sheet at 1x and 4x over the dark web colour, the old pact sheets and
    vanilla effect icons for comparison."""
    rows = [Image.open(GUI / f'sigils{p}.png').convert('RGBA') for p in (1, 2, 3)]
    rows += [sigils_sheet(k) for k in KEYS]
    van = vanilla_effects(24)
    vrow = Image.new('RGBA', (400, 18))
    for i, v in enumerate(van[:22]):
        vrow.alpha_composite(v.crop((0, 0, 18, 18)), (i * 18, 0))
    one = Image.new('RGBA', (410, 18 * (len(rows) + 1) + 4), (21, 14, 28, 255))
    for i, r in enumerate(rows):
        one.alpha_composite(r, (5, 2 + i * 18))
    one.alpha_composite(vrow, (5, 2 + len(rows) * 18))
    one.save(folder / 'sigils_1x.png')
    up(one, 4).save(folder / 'sigils_4x.png')
    for k in KEYS:
        up(sigils_sheet(k), 6).save(folder / f'sigils_{k}_6x.png')


def main():
    review = Path(sys.argv[sys.argv.index('--review') + 1]) if '--review' in sys.argv else None
    for key in SCENES:
        im = backdrop(key)
        assert im.size == (640, 400)
        im.save(GUI / 'web' / f'backdrop_{key}.png')
        if review:
            review.mkdir(parents=True, exist_ok=True)
            im.save(review / f'backdrop_{key}.png')
    for key in KEYS:
        sheet = sigils_sheet(key)
        assert sheet.size == (400, 16)
        sheet.save(GUI / f'sigils_{key}.png')
    if review:
        review_sigils(review)
    seals = {}
    for p in (1, 2, 3):
        seals[f'web/seal_{p}'] = (seal_sheet(p, 34), (102, 34))
        seals[f'web/talent_{p}'] = (seal_sheet(p, 20), (60, 20))
    seals['web/seal_lines'] = (seal_lines(34), (102, 34 * len(KEYS)))
    seals['web/talent_lines'] = (seal_lines(20), (60, 20 * len(KEYS)))
    for name, (im, size) in seals.items():
        assert im.size == size, (name, im.size)
        im.save(GUI / (name + '.png'))
    if review:
        review_seals(review)
    gallery(ROOT / 'docs/gallery/ui-lines-0.3.png')
    sheet = Image.new('RGB', (640 * 3 + 8, 400 * ((len(SCENES) + 2) // 3) + 12))
    for i, key in enumerate(SCENES):
        sheet.paste(Image.open(GUI / 'web' / f'backdrop_{key}.png'), ((i % 3) * 644, (i // 3) * 404))
    if review:
        sheet.save(review / 'backdrops_all.png')
    print('ok')


if __name__ == '__main__':
    main()
