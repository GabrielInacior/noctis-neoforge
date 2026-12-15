"""Gehena flora, stone, crystals, ores, lights and the Crimson Gate (br.noctis.Flora, br.noctis.Gate).

Run from the repository root:  python tools/flora.py [--review DIR]
Writes block textures (+ labPBR _s maps and .mcmeta animations), blockstates, block and item models,
item definitions, loot tables, shapeless recipes, block and item tags (read-merge-write) and English
names (read-modify-write, only new keys). Idempotent. With --review it renders contact sheets with
vanilla comparisons, 3D block previews and isometric trees built from the shapes gehena_world.py
places, plus docs/gallery/gehena-flora-0.3.png and docs/gallery/gehena-gate-0.3.png.

Every texture is a 16x16 tile drawn on a 6-step ramp (0 darkest .. 5 highlight) with light from the
top left. Natural stone is built from clumps (wrapped Voronoi cells), shaded like vanilla deepslate and
tuff, then a per-stone feature layer (veins, pits, crust, ripples, seams). Sprites (plants, vines,
crystals) are hand-drawn grids. Uses numpy and Pillow.
"""
import json
import math
import random
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RES, TEX, rgb, draw as grid_draw  # noqa: E402
from palette import HOUSES  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
MCT = RES / 'data/minecraft/tags'
JAVA = (ROOT / 'src/main/java/br/noctis/Flora.java').read_text(encoding='utf8')
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'


def arr(name):
    return re.search(r'static final String\[\] ' + name + r'\s*=\s*\{(.*?)\};', JAVA, re.S).group(1).replace('"', '').replace(' ', '').replace('\n', '').split(',')


WOODS, STONES, PLANTS, VINES = arr('WOODS'), arr('STONES'), arr('PLANTS'), arr('VINES')
CRYSTALS, SPIKES, ORES, ORE_ITEMS, LIGHTS = arr('CRYSTALS'), arr('SPIKES'), arr('ORES'), arr('ORE_ITEMS'), arr('LIGHTS')


def no(x):
    return x if ':' in x else 'noctis:' + x


def mc(x):
    return x if ':' in x else 'minecraft:' + x


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def hexc(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def ramp_rgb(r):
    return [tuple(int(v) for v in hexc(c)) for c in r]


def lerp_hex(a, b, t):
    p, q = hexc(a), hexc(b)
    return '#%02x%02x%02x' % tuple(int(round(x)) for x in p + (q - p) * t)


# ==================================================================== ramps
R = {
    # woods: bark, inner wood, leaves
    'thorn_bark': ['#1a090c', '#2e1016', '#44171e', '#5c2028', '#782c32', '#954040'],
    'thorn_wood': ['#2c0e13', '#4e1a20', '#702a2c', '#913b39', '#ad524b', '#c86c60'],
    'thorn_leaf': ['#1e030c', '#3e0717', '#640c22', '#8a132e', '#b01e3c', '#d84052'],
    'mourn_bark': ['#0b0710', '#150e1c', '#211729', '#2e2038', '#3e2c4a', '#54405f'],
    'mourn_wood': ['#1b1322', '#2b2036', '#3c2e49', '#4f3f5d', '#645372', '#7d6a8a'],
    'mourn_leaf': ['#0d0713', '#1b0e26', '#2a1639', '#3b204c', '#512d64', '#714686'],
    'bone_bark': ['#4a4232', '#6c634e', '#8e846a', '#ada387', '#c9c0a4', '#e3dcc2'],
    'bone_wood': ['#5a503c', '#7f745a', '#a39878', '#c2b896', '#dbd2b2', '#f1ebd2'],
    'bone_leaf': ['#6e6650', '#948b70', '#b6ae92', '#d2cbb0', '#e9e3cc', '#fcf9ec'],
    'glass_bark': ['#2a323e', '#434e5c', '#606c7a', '#7f8b98', '#a0acb8', '#c6d0da'],
    'glass_wood': ['#3e4858', '#5d6a7c', '#7e8c9e', '#a0aec0', '#c0ccda', '#e0e8f2'],
    'glass_leaf': ['#4d6aa8', '#6d8cc8', '#8eaee2', '#b0cdf4', '#d2e4ff', '#f4faff'],
    'cinder_bark': ['#070608', '#100e11', '#19161a', '#231f24', '#2f2a30', '#3e383f'],
    'cinder_wood': ['#170a07', '#2a130d', '#3e1d13', '#53291a', '#6c3722', '#88482c'],
    'cinder_leaf': ['#262224', '#3a3537', '#504a4b', '#686262', '#837c7b', '#a39b98'],
    'frost_bark': ['#111924', '#1c2836', '#29394b', '#394c61', '#4f6379', '#6b8096'],
    'frost_wood': ['#3a3c44', '#575c66', '#787e8a', '#99a1ac', '#b9c2cc', '#d9e2ea'],
    'frost_leaf': ['#132a40', '#21405c', '#335a7a', '#4d7a9a', '#7ca4c0', '#cde6f4'],
    'dune_bark': ['#2a2014', '#44361f', '#5f4c30', '#7a6444', '#957e5a', '#b29b76'],
    'dune_wood': ['#4c3818', '#6e5224', '#916e34', '#b28a46', '#cea75e', '#e6c47e'],
    'dune_leaf': ['#262810', '#3e4217', '#565c20', '#71782b', '#8e943c', '#b2b456'],
    # stones
    'rosestone': ['#3c242a', '#5a3741', '#784c57', '#94626d', '#ae7c86', '#caa0a6'],
    'gravemire': ['#0f1311', '#181e1a', '#222924', '#2d362f', '#3a453c', '#4d594f'],
    'ivorite': ['#79725f', '#968f78', '#b0a98f', '#c9c2a7', '#dfd9bf', '#f3efda'],
    'bloodcoral_rock': ['#2a0709', '#4a0d13', '#6c1620', '#8e222c', '#b03a3e', '#d0645a'],
    'mirrorstone': ['#626b80', '#7f889d', '#9ca6ba', '#b8c2d4', '#d3dbe9', '#eef3fb'],
    'cinderslate': ['#0b0a0c', '#141215', '#1d1a1f', '#272329', '#322d34', '#403a42'],
    'spirestone': ['#09060f', '#120b1c', '#1c1229', '#271a38', '#36254b', '#4c3666'],
    'rimeslate': ['#1b273a', '#27374e', '#354965', '#475e7c', '#5d7794', '#7c96b0'],
    'saltstone': ['#57524f', '#716c68', '#8d8782', '#a9a39d', '#c6c0b9', '#e4e0d9'],
    'dunesandstone': ['#6e4c1e', '#8c6628', '#a98036', '#c49a4a', '#dbb465', '#efd08c'],
    'veinrock': ['#130608', '#1e0a0d', '#2b0f14', '#38151b', '#471c23', '#58262d'],
    'hollowstone': ['#3c4452', '#4f5969', '#636e7f', '#7a8696', '#929eac', '#afbac6'],
    'catacomb_slate': ['#1c1e22', '#292c31', '#373b41', '#474c53', '#5a6068', '#72787f'],
    # accents
    'moss': ['#111a0c', '#1c2b12', '#2a3f18', '#3a5420', '#4f6c2c', '#6a8a3c'],
    'blood': ['#1c0306', '#3e060c', '#680a16', '#981424', '#cc2436', '#f45a62'],
    'glowred': ['#5a0612', '#9a0e22', '#d41c34', '#ff4252', '#ff8a8a', '#ffd6cc'],
    'ember': ['#4a0e02', '#8a2204', '#c8460c', '#f47a1e', '#ffb04a', '#fff09a'],
    'bone': ['#4a4030', '#776a52', '#a39678', '#c8bc9c', '#e4dabe', '#fbf6e6'],
    'frost': ['#4a6a8a', '#6e90b0', '#96b6d0', '#bcd4e6', '#dcecf6', '#ffffff'],
    'salt': ['#8a8580', '#a8a39d', '#c4c0ba', '#dcd9d3', '#efede8', '#ffffff'],
    'violet': ['#160a24', '#2c1446', '#47226c', '#673494', '#8e52c0', '#c08af0'],
    'paleglow': ['#5a6e9c', '#7e96c8', '#a4bce8', '#c8dcff', '#e4eeff', '#ffffff'],
    'iron': ['#1a1a1e', '#2e2e34', '#46464e', '#62626c', '#86868e', '#b4b4ba'],
    'hemo': ['#1a0306', '#3a070e', '#600c18', '#8c1424', '#bc2a36', '#ec6a66'],
    'umbral': ['#08040e', '#150a22', '#241238', '#3a1e58', '#5a3484', '#9468c4'],
    'deep': ['#100c12', '#19141b', '#231c25', '#2e2530', '#3a303c', '#4a3e4c'],
    'obsid': ['#060409', '#0d0812', '#150c1c', '#1e1228', '#2a1836', '#3a2048'],
}


# ==================================================================== tile maths (everything wraps)
N = 16


def rng_for(name, salt=0):
    return np.random.default_rng(sum(ord(c) * (i + 7) for i, c in enumerate(name)) + salt * 7919)


def vnoise(rng, cx, cy=None, w=N, h=N):
    """Wrapped value noise with cx x cy lattice cells across the tile, in [0,1]."""
    cy = cy or cx
    g = rng.random((cy, cx))
    ys, xs = np.mgrid[0:h, 0:w]
    fx, fy = (xs + .5) / w * cx, (ys + .5) / h * cy
    x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b = g[y0 % cy, x0 % cx], g[y0 % cy, (x0 + 1) % cx]
    c, d = g[(y0 + 1) % cy, x0 % cx], g[(y0 + 1) % cy, (x0 + 1) % cx]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def fbm(rng, base=2, octaves=3, aniso=1, w=N, h=N):
    v, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = base * 2 ** o
        v += vnoise(rng, min(c * aniso, w), min(c, h), w, h) * amp
        tot += amp
        amp *= .5
    v /= tot
    return (v - v.min()) / (v.max() - v.min() + 1e-9)


def voronoi(rng, n, sx=1.0, sy=1.0, w=N, h=N, pts=None):
    """Wrapped Voronoi: (cell id map, distance to own seed, distance gap to 2nd nearest)."""
    pts = pts if pts is not None else rng.random((n, 2)) * [w, h]
    ys, xs = np.mgrid[0:h, 0:w]
    best = np.full((h, w), 1e9)
    second = np.full((h, w), 1e9)
    ids = np.zeros((h, w), int)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xs + .5 - px)
        dx = np.minimum(dx, w - dx) * sx
        dy = np.abs(ys + .5 - py)
        dy = np.minimum(dy, h - dy) * sy
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < best
        second = np.where(closer, best, np.minimum(second, d))
        ids = np.where(closer, i, ids)
        best = np.where(closer, d, best)
    return ids, best, second - best


def nb(a, dx, dy):
    """Neighbour value with wrap: a[y+dy, x+dx]."""
    return np.roll(np.roll(a, -dy, 0), -dx, 1)


def bevel(levels, ids, up=1, down=1):
    """Clumps catch light on their top/left rim and fall into shade on their bottom/right rim."""
    out = levels.copy()
    top = (nb(ids, 0, -1) != ids) | (nb(ids, -1, 0) != ids)
    bot = (nb(ids, 0, 1) != ids) | (nb(ids, 1, 0) != ids)
    out = np.where(top & ~bot, out + up, out)
    out = np.where(bot & ~top, out - down, out)
    out = np.where(bot & top, out - 1, out)
    return out


def despeckle(levels, passes=1):
    """Replace pixels that differ from all four neighbours with the commonest neighbour: no noise soup."""
    for _ in range(passes):
        n4 = [nb(levels, 1, 0), nb(levels, -1, 0), nb(levels, 0, 1), nb(levels, 0, -1)]
        lone = np.ones_like(levels, bool)
        for n in n4:
            lone &= n != levels
        st = np.stack(n4)
        mode = np.zeros_like(levels)
        best = np.zeros_like(levels)
        for n in n4:
            c = (st == n).sum(0)
            better = c > best
            mode = np.where(better, n, mode)
            best = np.where(better, c, best)
        levels = np.where(lone, mode, levels)
    return levels


def paint_levels(levels, ramp, alpha=None):
    pal = ramp_rgb(ramp)
    lv = np.clip(np.round(levels).astype(int), 0, len(pal) - 1)
    im = Image.new('RGBA', (levels.shape[1], levels.shape[0]))
    px = im.load()
    for y in range(levels.shape[0]):
        for x in range(levels.shape[1]):
            a = 255 if alpha is None else int(alpha[y, x])
            px[x, y] = pal[lv[y, x]] + (a,)
    return im


def put_px(im, x, y, c, a=255):
    col = rgb(c)[:3] if isinstance(c, str) else tuple(int(v) for v in c[:3])
    im.putpixel((x % im.width, y % im.height), col + (a,))


# ==================================================================== natural stone
def clumps(rng, ramp, n=11, sx=1.0, sy=1.6, weights=(0, 1, 3, 4, 2, 0), wobble=0.25, edge=True):
    """Vanilla-like stone: wrapped clumps with a tone each, a soft tone drift inside, bevelled rims."""
    ids, dist, gap = voronoi(rng, n, sx, sy)
    tones = rng.choice(len(weights), size=n, p=np.array(weights) / sum(weights))
    lv = tones[ids].astype(float)
    drift = fbm(rng, 2, 2, aniso=2)
    lv += np.where(drift > 1 - wobble, 1, 0) - np.where(drift < wobble, 1, 0)
    lv = np.round(lv).astype(int)
    if edge:
        lv = bevel(lv, ids)
    return np.clip(despeckle(lv, 2), 0, 5), ids


def worm(rng, length, start=None, dirs=((1, 0), (1, 1), (1, -1)), turn=.35):
    """A wandering 1px line on the wrapped tile, as a list of (x, y)."""
    x, y = start if start else (int(rng.integers(N)), int(rng.integers(N)))
    d = dirs[int(rng.integers(len(dirs)))]
    out = []
    for _ in range(length):
        out.append((x % N, y % N))
        if rng.random() < turn:
            d = dirs[int(rng.integers(len(dirs)))]
        x, y = x + d[0], y + d[1]
    return out


def vein(x0, x1, y0, amp=2.0, freq=1.0, phase=0.0, slope=0.0):
    """A smooth, gap-free 1px vein from x0 to x1 (wrapping), as a list of (x, y)."""
    out = []
    prev = None
    for x in range(x0, x1 + 1):
        y = int(round(y0 + slope * (x - x0) + amp * math.sin(2 * math.pi * freq * (x - x0) / N + phase)))
        if prev is not None:
            step = 1 if y > prev else -1
            for yy in range(prev + step, y, step):
                out.append(((x - 1) % N, yy % N))
        out.append((x % N, y % N))
        prev = y
    return out


def stone_tex(name):
    rng = rng_for(name)
    r = R[name]
    emit = None  # list of (x, y, strength)
    if name == 'rosestone':
        lv, ids = clumps(rng, r, 16, 1.0, 2.0, weights=(0, 2, 3, 3, 2, 0))
        im = paint_levels(lv, r)
        for path, lit in ((vein(1, 12, 4, 1.6, .8, 0, .35), True), (vein(9, 15, 12, 1.0, 1.2, 2), False)):
            for i, (x, y) in enumerate(path):  # rose veins: deep core, lit upper lip
                put_px(im, x, y, '#a8284a')
                if lit and i % 3 != 2:
                    put_px(im, x, y - 1, '#d87894')
        return im, None
    if name == 'gravemire':
        lv, ids = clumps(rng, r, 10, 1.0, 1.3, weights=(0, 2, 3, 3, 2, 0))
        im = paint_levels(lv, r)
        m = ramp_rgb(R['moss'])
        moss = fbm(rng, 2, 3) > .6
        moss = despeckle(moss.astype(int), 2).astype(bool)
        for y in range(N):
            for x in range(N):
                if moss[y, x]:  # moss patches: lit where open to the top-left, darker underneath
                    up = moss[(y - 1) % N, x] and moss[y, (x - 1) % N]
                    dn = moss[(y + 1) % N, x] and moss[y, (x + 1) % N]
                    put_px(im, x, y, m[3] if up and dn else m[4] if not up else m[2])
                elif lv[y, x] >= 4 and (x * 5 + y * 3) % 7 == 0:  # wet gleam
                    put_px(im, x, y, '#62807a')
        return im, None
    if name == 'ivorite':
        lv, ids = clumps(rng, r, 7, 1.0, 1.0, weights=(0, 0, 1, 3, 4, 2), wobble=.2)
        im = paint_levels(lv, r)
        for k in range(3):  # faint bone grain
            y0 = int(rng.integers(N))
            x0 = int(rng.integers(N))
            for i in range(int(rng.integers(4, 8))):
                put_px(im, x0 + i, y0 + (1 if i > 3 else 0), r[2])
        return im, None
    if name == 'bloodcoral_rock':
        n = fbm(rng, 2, 3)
        lv = np.digitize(n, [.22, .42, .62, .8]) + 1
        lv = despeckle(lv, 2)
        im = paint_levels(lv, r)
        pts = []
        while len(pts) < 9:  # pores: dark hole, lit lower-right inner wall, shadowed upper-left rim
            p = (int(rng.integers(N)), int(rng.integers(N)))
            if all(min(abs(p[0] - q[0]), N - abs(p[0] - q[0])) + min(abs(p[1] - q[1]), N - abs(p[1] - q[1])) > 4 for q in pts):
                pts.append(p)
        for i, (x, y) in enumerate(pts):
            big = i % 3 == 0
            put_px(im, x, y, '#1a0204')
            if big:
                put_px(im, x + 1, y, '#1a0204')
                put_px(im, x, y + 1, '#2a0508')
                put_px(im, x + 1, y + 1, '#1a0204')
                put_px(im, x + 2, y + 1, r[5])
                put_px(im, x + 1, y + 2, r[5])
                put_px(im, x - 1, y, r[1])
                put_px(im, x, y - 1, r[1])
            else:
                put_px(im, x + 1, y, r[4])
                put_px(im, x, y + 1, r[4])
                put_px(im, x, y - 1, r[2])
        return im, None
    if name == 'mirrorstone':
        n = fbm(rng, 2, 2, aniso=1)
        lv = despeckle(np.digitize(n, [.3, .62]) + 2, 2)  # broad, soft polished planes
        im = paint_levels(lv, r)
        for t in range(0, 9):  # one broken diagonal sheen across the polish
            if t in (3, 6):
                continue
            put_px(im, 3 + t, 1 + t, '#ffffff')
            put_px(im, 4 + t, 1 + t, r[5])
        for t in range(3):
            put_px(im, 12 + t, 10 + t, r[5])
        return im, None
    if name == 'cinderslate':
        im, emit = strata(rng, r, [3, 2, 4, 3, 2, 2], seam='ember')
        return im, emit
    if name == 'rimeslate':
        im, _ = strata(rng, r, [2, 3, 3, 2, 4, 2], seam='frost')
        return im, None
    if name == 'spirestone':
        ids, dist, gap = voronoi(rng, 8, 1.0, 1.0)
        tones = rng.choice([1, 2, 2, 3], size=8)
        lv = tones[ids].astype(int)
        grad = (np.mgrid[0:N, 0:N][1] + np.mgrid[0:N, 0:N][0]) % 7  # facet gradient
        lv = lv + (grad == 0) - (grad == 6)
        lv = bevel(lv, ids, up=2)
        lv = despeckle(np.clip(lv, 0, 5), 1)
        im = paint_levels(lv, r)
        for (x, y) in [(2, 2), (9, 6), (13, 12), (5, 11)]:  # glossy violet glints
            put_px(im, x, y, '#9a78c8')
            put_px(im, x + 1, y, '#5e4688')
        return im, None
    if name == 'saltstone':
        lv, ids = clumps(rng, r, 10, 1.0, 1.4, weights=(0, 2, 3, 3, 1, 0))
        im = paint_levels(lv, r)
        s = ramp_rgb(R['salt'])
        crust = fbm(rng, 2, 3, aniso=2)
        for y in range(N):
            for x in range(N):
                if crust[y, x] > .7:
                    up_free = crust[(y - 1) % N, x] <= .7 or crust[y, (x - 1) % N] <= .7
                    dn_free = crust[(y + 1) % N, x] <= .7 or crust[y, (x + 1) % N] <= .7
                    put_px(im, x, y, s[5] if up_free and not dn_free else s[2] if dn_free and not up_free else s[4])
                elif crust[y, x] > .6 and crust[(y - 1) % N, x] > .66:
                    put_px(im, x, y, r[1])  # crust casts a shadow below
        return im, None
    if name == 'dunesandstone':
        ys, xs = np.mgrid[0:N, 0:N]
        ph = 2 * np.pi * xs / N
        wave = (ys + 1.6 * np.sin(ph) + .8 * np.sin(2 * ph + 1)) % 4
        lv = np.select([wave < 1, wave < 2, wave < 3], [5, 4, 3], 2)
        n = fbm(rng, 4, 1)
        lv = lv - (n > .75)
        im = paint_levels(despeckle(lv, 1), r)
        return im, None
    if name == 'veinrock':
        lv, ids = clumps(rng, r, 10, 1.0, 1.4, weights=(0, 1, 3, 3, 2, 0))
        im = paint_levels(lv, r)
        g = ramp_rgb(R['glowred'])
        emit = []
        paths = [vein(-3, 9, 3, 1.4, 1.3, .4, .5), vein(5, 11, 8, 1.0, 1.5, 0, .9), vein(8, 17, 12, 1.2, 1.0, 1, -.3)]
        for k, path in enumerate(paths):
            for i, (x, y) in enumerate(path):
                core = 3 if k else (4 if i % 4 == 1 else 3)
                put_px(im, x, y, g[core])
                emit.append((x, y, 254 if core == 4 else 210))
                if k == 0:  # the main vein bleeds a dim halo underneath
                    put_px(im, x, y + 1, g[0])
                    emit.append((x, (y + 1) % N, 70))
        return im, emit
    if name == 'hollowstone':
        lv, ids = clumps(rng, r, 9, 1.0, 1.3, weights=(0, 1, 3, 3, 2, 0))
        im = paint_levels(lv, r)
        emit = []
        for (x, y) in [(3, 4), (12, 2), (9, 10), (2, 13), (14, 12)]:
            put_px(im, x, y, '#eaf6ff')
            emit.append((x, y, 220))
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                put_px(im, x + dx, y + dy, '#a8c8e8')
                emit.append(((x + dx) % N, (y + dy) % N, 70))
        return im, emit
    if name == 'catacomb_slate':
        im, _ = strata(rng, r, [3, 3, 2, 4, 2, 2], seam=None)
        b = ramp_rgb(R['bone'])
        frags = [(2, 2, 'h'), (11, 9, 'v'), (4, 11, 'd')]
        for x, y, k in frags:  # bone shards: lit top, shadowed underside
            if k == 'h':
                for i in range(4):
                    put_px(im, x + i, y, b[4 if i in (0, 3) else 3])
                    put_px(im, x + i, y + 1, b[1])
                put_px(im, x, y - 1, b[3])
                put_px(im, x + 3, y - 1, b[3])
            elif k == 'v':
                for i in range(3):
                    put_px(im, x, y + i, b[4])
                    put_px(im, x + 1, y + i, b[2])
            else:
                for i in range(3):
                    put_px(im, x + i, y + i, b[4])
                    put_px(im, x + i, y + i + 1, b[1])
        return im, None
    raise KeyError(name)


def strata(rng, r, heights, seam=None):
    """Layered slate: horizontal beds with a lit top row, a shaded base, cleavage cracks and a seam
    (glowing ember or rime frost) in some bed joints. Returns (image, emission list)."""
    lv = np.zeros((N, N), int)
    y = 0
    beds = []
    tones = [2, 3, 2, 3, 2, 3, 2]
    for i, h in enumerate(heights):
        beds.append((y, h))
        drift = fbm(rng, 2, 1, aniso=2)
        for yy in range(y, y + h):
            for x in range(N):
                lv[yy % N, x] = tones[i % len(tones)] + (1 if yy == y else 0) - (1 if yy == y + h - 1 and h > 2 else 0) + (1 if drift[yy % N, x] > .82 else 0) - (1 if drift[yy % N, x] < .15 else 0)
        y += h
    # cleavage cracks: short vertical dark ticks inside beds
    for (y0, h) in beds:
        for _ in range(2):
            x = int(rng.integers(N))
            for yy in range(y0 + 1, y0 + h - 1):
                lv[yy % N, x] = 0
                lv[yy % N, (x + 1) % N] = max(lv[yy % N, (x + 1) % N], 4)
    im = paint_levels(np.clip(lv, 0, 5), r)
    emit = []
    if seam:
        s = ramp_rgb(R['ember'] if seam == 'ember' else R['frost'])
        for k, (y0, h) in enumerate(beds):
            if k % 2:
                continue
            x0 = int(rng.integers(N))
            ln = int(rng.integers(7, 13))
            for i in range(ln):
                x = x0 + i
                yy = (y0 - 1) % N
                c = 3 if 0 < i < ln - 1 else 2
                if seam == 'ember':
                    put_px(im, x, yy, s[c + (1 if i % 4 == 1 else 0)])
                    emit.append((x % N, yy, 254 if i % 4 == 1 else 190))
                else:
                    put_px(im, x, yy + 1, s[4 if i % 3 else 5])
    return im, emit


# ==================================================================== masonry
BRICK_LAYOUT = {
    'rosestone': 'large', 'gravemire': 'small', 'ivorite': 'tiles', 'bloodcoral_rock': 'small',
    'mirrorstone': 'tiles', 'cinderslate': 'small', 'spirestone': 'large', 'rimeslate': 'small',
    'saltstone': 'large', 'dunesandstone': 'ashlar', 'veinrock': 'large', 'hollowstone': 'tiles',
    'catacomb_slate': 'small',
}


def brick_rects(layout):
    """Brick rectangles (x, y, w, h) on the wrapped tile; mortar is the last row and column."""
    if layout == 'large':   # stone_bricks: two courses of 8, half-bond
        return [(0, 0, 16, 8), (8, 8, 16, 8)]
    if layout == 'small':   # four courses of 4, bricks 8 wide, half-bond
        out = []
        for i in range(4):
            o = 0 if i % 2 == 0 else 4
            out += [(o, i * 4, 8, 4), (o + 8, i * 4, 8, 4)]
        return out
    if layout == 'tiles':   # four square tiles
        return [(0, 0, 8, 8), (8, 0, 8, 8), (0, 8, 8, 8), (8, 8, 8, 8)]
    if layout == 'ashlar':  # alternating tall and short courses
        return [(0, 0, 10, 6), (10, 0, 6, 6), (3, 6, 8, 4), (11, 6, 8, 4), (0, 10, 7, 6), (7, 10, 9, 6)]
    raise KeyError(layout)


def bricks_tex(name, stone_im):
    r = R[name]
    rng = rng_for(name, 3)
    pal = ramp_rgb(r)
    layout = BRICK_LAYOUT[name]
    lv = np.full((N, N), 3)
    owner = -np.ones((N, N), int)
    for i, (x, y, w, h) in enumerate(brick_rects(layout)):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                owner[yy % N, xx % N] = i
    # mortar: bottom row and right column of every brick
    mortar = (nb(owner, 0, 1) != owner) | (nb(owner, 1, 0) != owner)
    top = (nb(owner, 0, -1) != owner) & ~mortar
    left = (nb(owner, -1, 0) != owner) & ~mortar
    inner_b = (nb(owner, 0, 2) != owner) & ~mortar & ~top
    inner_r = (nb(owner, 2, 0) != owner) & ~mortar & ~top
    face = fbm(rng, 2, 2, aniso=2)
    lv = np.where(face > .7, 4, np.where(face < .25, 2, 3))
    per = rng.choice([-1, 0, 0, 1], size=owner.max() + 1)
    lv = lv + per[owner] * (owner >= 0)
    lv = np.where(top | left, 4 + (per[owner] > 0), lv)
    lv = np.where(inner_b | inner_r, 2, lv)
    lv = np.where(mortar, 0, lv)
    lv = despeckle(np.clip(lv, 0, 5), 1)
    lv = np.where(mortar, 0, lv)
    im = paint_levels(lv, r)
    emit = None
    glowseg = fbm(rng, 3, 2) > .55  # glowing stretches of mortar, irregular
    # material accents carried over from the natural stone
    if name == 'gravemire':
        m = ramp_rgb(R['moss'])
        for y in range(N):
            for x in range(N):
                if mortar[y, x] and (x * 7 + y * 3) % 5 < 2:
                    put_px(im, x, y, m[3 if (x + y) % 2 else 2])
    if name == 'veinrock':
        g = ramp_rgb(R['glowred'])
        emit = []
        for y in range(N):
            for x in range(N):
                if mortar[y, x] and glowseg[y, x]:
                    put_px(im, x, y, g[2])
                    emit.append((x, y, 160))
    if name == 'cinderslate':
        e = ramp_rgb(R['ember'])
        emit = []
        for y in range(N):
            for x in range(N):
                if mortar[y, x] and glowseg[y, x]:
                    put_px(im, x, y, e[2])
                    emit.append((x, y, 170))
    if name == 'mirrorstone':
        for t in range(N):
            x, y = (t + 5) % N, t
            if not mortar[y, x]:
                put_px(im, x, y, r[5])
    if name == 'hollowstone':
        emit = []
        for (x, y) in [(3, 3), (12, 11)]:
            put_px(im, x, y, '#eaf6ff')
            emit.append((x, y, 200))
    if name == 'bloodcoral_rock':
        for (x, y) in [(3, 1), (12, 5), (5, 9), (13, 13), (9, 2)]:
            put_px(im, x, y, '#1a0204')
            put_px(im, x + 1, y, r[4])
    if name == 'catacomb_slate':
        b = ramp_rgb(R['bone'])
        for x in range(2, 5):
            put_px(im, x, 6, b[4])
            put_px(im, x, 7, b[1])
    if name == 'saltstone':
        s = ramp_rgb(R['salt'])
        for (x, y) in [(2, 1), (3, 1), (11, 9), (12, 9), (13, 10)]:
            put_px(im, x, y, s[5])
    if name == 'spirestone':
        for (x, y) in [(3, 2), (12, 10)]:
            put_px(im, x, y, '#9a78c8')
    if name == 'rosestone':
        for x in range(9, 14):
            put_px(im, x, 4 + (x > 11), '#b0304c')
    return im, emit


# ==================================================================== wood
WOOD = {  # ramps (bark, wood, leaf) and style keys
    'thornwood': ('thorn_bark', 'thorn_wood', 'thorn_leaf'),
    'mournwood': ('mourn_bark', 'mourn_wood', 'mourn_leaf'),
    'bonewood': ('bone_bark', 'bone_wood', 'bone_leaf'),
    'glasswillow': ('glass_bark', 'glass_wood', 'glass_leaf'),
    'cinderwood': ('cinder_bark', 'cinder_wood', 'cinder_leaf'),
    'frostpine': ('frost_bark', 'frost_wood', 'frost_leaf'),
    'dunecypress': ('dune_bark', 'dune_wood', 'dune_leaf'),
}


def planks_tex(w):
    """Vanilla plank layout: four boards of four rows; three rows of grain streaks over a dark joint
    row, one butt joint per board, staggered."""
    r = R[WOOD[w][1]]
    rng = rng_for(w, 11)
    lv = np.full((N, N), 3)
    for b in range(4):
        y0 = b * 4
        for y in range(y0, y0 + 3):
            x = int(rng.integers(N))
            while x < N + 16:  # horizontal grain runs
                ln = int(rng.integers(3, 8))
                t = int(rng.choice([2, 3, 3, 4] if y > y0 else [3, 4, 4]))
                for i in range(ln):
                    lv[y, (x + i) % N] = t
                x += ln
                if x >= int(rng.integers(N)) + N:
                    break
        lv[y0 + 3, :] = 1
        joint = [3, 11, 7, 14][b] if w != 'bonewood' else [5, 12, 2, 9][b]
        for y in range(y0, y0 + 3):
            lv[y, joint] = 1
    lv = despeckle(lv, 1)
    for b in range(4):
        lv[b * 4 + 3, :] = 1
    im = paint_levels(lv, r)
    if w == 'thornwood':  # dark knots
        for x, y in [(6, 1), (13, 9)]:
            put_px(im, x, y, r[0])
            put_px(im, x + 1, y, r[1])
    if w == 'bonewood':   # bone pores
        for x, y in [(2, 2), (9, 1), (14, 6), (5, 9), (12, 13), (1, 14)]:
            put_px(im, x, y, r[1])
    if w == 'cinderwood':  # scorch marks along the joints
        for b in range(4):
            for x in range(N):
                if (x * 7 + b * 5) % 9 < 3:
                    put_px(im, x, b * 4 + 2, r[1])
    if w == 'frostpine':  # rime in the joints
        for b in range(4):
            for x in range((b * 5) % 16, (b * 5) % 16 + 2):
                put_px(im, x, b * 4 + 3, '#a8bccc')
    return im


def bark_tex(w):
    """Vertical bark: wandering, broken furrows with a lit ridge beside them, over a tone drift."""
    r = R[WOOD[w][0]]
    rng = rng_for(w, 21)
    lv = np.where(fbm(rng, 2, 2, aniso=1) > .55, 3, 2)
    lv = np.where(fbm(rng, 4, 1) > .8, 4, lv)
    count = {'dunecypress': 7, 'frostpine': 5, 'mournwood': 6}.get(w, 5)
    xs = np.linspace(0, N, count, endpoint=False) + rng.random(count) * 1.5
    for k, x0 in enumerate(xs):
        ph, amp = rng.random() * 6.28, rng.choice([0.6, 1.0, 1.4])
        broken = vnoise(rng, 1, 4)[:, 0]
        for y in range(N):
            if broken[y] < .25:
                continue
            x = int(round(x0 + amp * math.sin(2 * math.pi * y / N + ph))) % N
            lv[y, x] = 0 if broken[y] > .5 else 1
            lv[y, (x + 1) % N] = 4
            if w in ('mournwood', 'thornwood'):
                lv[y, (x - 1) % N] = min(lv[y, (x - 1) % N], 1)
    if w in ('frostpine', 'thornwood'):  # plate breaks
        for _ in range(4):
            x0, y0 = int(rng.integers(N)), int(rng.integers(N))
            for i in range(3):
                lv[y0, (x0 + i) % N] = 1
    im = paint_levels(lv, r)
    emit = None
    if w == 'thornwood':  # pale thorns with a dark root, pointing up-right
        b = ramp_rgb(R['bone'])
        for x, y in [(2, 4), (10, 1), (6, 10), (13, 12)]:
            put_px(im, x, y, b[3])
            put_px(im, x + 1, y, b[2])
            put_px(im, x + 1, y - 1, b[4])
            put_px(im, x + 2, y - 2, b[5])
            put_px(im, x, y + 1, r[0])
            put_px(im, x + 1, y + 1, r[0])
    if w == 'bonewood':  # petrified: smooth bone with dark cracks and pores
        lv2 = np.full((N, N), 3) + (fbm(rng, 2, 2) > .6) - (fbm(rng, 3, 1) < .25)
        im = paint_levels(lv2, r)
        for x0 in (3, 9, 13):
            y = int(rng.integers(N))
            for i in range(int(rng.integers(5, 10))):
                put_px(im, x0 + (1 if i in (3, 4) else 0), y + i, r[0])
                put_px(im, x0 + 1 + (1 if i in (3, 4) else 0), y + i, r[4])
        for x, y in [(1, 2), (6, 7), (11, 3), (14, 12), (7, 13)]:
            put_px(im, x, y, r[1])
            put_px(im, x + 1, y + 1, r[5])
    if w == 'glasswillow':  # smooth silver bark, birch-like lenticels
        im = paint_levels(np.full((N, N), 3) + (fbm(rng, 2, 2, aniso=1) > .62) - (fbm(rng, 3, 1) < .22), r)
        for x, y in [(1, 2), (6, 5), (11, 1), (3, 10), (9, 12), (13, 8)]:
            for i in range(3):
                put_px(im, x + i, y, r[0] if i < 2 else r[1])
            put_px(im, x, y - 1, r[5])
    if w == 'cinderwood':  # charred plates, glowing cracks
        lv = np.full((N, N), 2)
        e = ramp_rgb(R['ember'])
        im = paint_levels(lv + (fbm(rng, 3, 1) > .6) - (fbm(rng, 2, 1) < .3), r)
        emit = []
        rows = [0, 5, 9, 13]
        for i, y0 in enumerate(rows):
            off = (i * 5) % 16
            h = (rows + [16])[i + 1] - y0
            for x0 in (off, (off + 6) % 16, (off + 11) % 16):
                for y in range(y0, y0 + h):  # vertical cracks between plates
                    hot = (y + x0) % 3 == 0
                    put_px(im, x0, y, e[3] if hot else e[1])
                    emit.append((x0 % N, y % N, 254 if hot else 120))
                put_px(im, x0 + 1, y0, r[5])
            for x in range(N):
                if (x * 3 + i) % 5 == 0:
                    put_px(im, x, y0, e[1])
                    emit.append((x, y0 % N, 100))
                else:
                    put_px(im, x, y0, r[0])
    if w == 'frostpine':  # frost on the plate tops
        f = ramp_rgb(R['frost'])
        for y in range(N):
            for x in range(N):
                if lv[y, x] <= 1 and lv[(y + 1) % N, x] >= 3 and (x + y) % 2 == 0:
                    put_px(im, x, (y + 1) % N, f[4])
    if w == 'mournwood':  # weeping streaks
        for x, y in [(4, 0), (12, 6)]:
            for i in range(6):
                put_px(im, x, y + i, '#5a4a6e' if i < 4 else R['mourn_bark'][3])
    return im, emit


def rings_tex(w, stripped=False):
    """End grain: square-ish growth rings, dark pith, bark rim (or stripped rim)."""
    bark, wood = R[WOOD[w][0]], R[WOOD[w][1]]
    pal = ramp_rgb(wood)
    im = Image.new('RGBA', (N, N))
    for y in range(N):
        for x in range(N):
            dx, dy = abs(x - 7.5), abs(y - 7.5)
            d = max(dx, dy) * .75 + math.hypot(dx, dy) * .25 + .3 * math.sin(x * 1.7 + y)
            ring = int(d)
            if max(dx, dy) >= 7:
                c = rgb(bark[2 if (x + y) % 3 else 1])[:3] if not stripped else pal[2]
                if stripped and (x in (0, 15) or y in (0, 15)) and (x + y) % 4 == 0:
                    c = pal[3]
            elif ring <= 0:
                c = pal[1]
            else:
                c = pal[4] if ring % 2 else pal[3]
                if ring == 6:
                    c = pal[2]
            im.putpixel((x, y), tuple(c) + (255,))
    if w == 'cinderwood' and not stripped:  # smouldering heart
        e = ramp_rgb(R['ember'])
        for x, y in [(7, 7), (8, 8), (7, 8), (8, 7)]:
            put_px(im, x, y, e[3])
        for x, y in [(6, 7), (9, 8), (7, 6), (8, 9)]:
            put_px(im, x, y, e[1])
    if w == 'bonewood':  # marrow
        for x, y in [(7, 7), (8, 8), (7, 8), (8, 7)]:
            put_px(im, x, y, R['bone_wood'][0])
    return im


def stripped_tex(w):
    """Stripped wood: fine vertical grain made of runs, like stripped_oak_log."""
    r = R[WOOD[w][1]]
    rng = rng_for(w, 31)
    lv = np.full((N, N), 3)
    for x in range(N):
        base = int(rng.choice([3, 3, 4, 2]))
        y = int(rng.integers(N))
        filled = 0
        while filled < N:
            ln = int(rng.integers(3, 9))
            t = base + int(rng.choice([0, 0, 1, -1]))
            for i in range(ln):
                lv[(y + i) % N, x] = t
            y += ln
            filled += ln
    lv = despeckle(np.clip(lv, 1, 5), 1)
    im = paint_levels(lv, r)
    if w == 'cinderwood':
        for x, y in [(3, 2), (3, 3), (11, 8), (11, 9), (11, 10)]:
            put_px(im, x, y, R['ember'][1])
    return im


def leaves_tex(w, frame=0):
    """Leaf canopy: small lit clusters with see-through gaps on their shaded side (~28%)."""
    r = R[WOOD[w][2]]
    rng = rng_for(w, 41)
    ids, dist, gap = voronoi(rng, 22, 1.0, 1.0)
    tones = rng.choice([2, 3, 3, 4], size=22)
    lv = bevel(tones[ids].astype(int), ids)
    lv = np.where(dist < .9, lv + 1, lv)
    hole_rng = np.random.default_rng(len(w) * 31)
    edge = (nb(ids, 0, 1) != ids) | (nb(ids, 1, 0) != ids)
    alpha = np.full((N, N), 255)
    alpha = np.where(edge & (hole_rng.random((N, N)) < .62), 0, alpha)
    alpha = np.where(hole_rng.random((N, N)) < .06, 0, alpha)
    lv = np.clip(lv, 0, 5)
    emit = None
    if w == 'mournwood':  # drooping strands: open gaps between hanging strands
        alpha = np.where(hole_rng.random((N, N)) < .1, 0, alpha)
        im = paint_levels(lv, r, alpha)
        for x0, y0, ln in [(1, 2, 6), (5, 7, 7), (9, 1, 5), (12, 8, 7), (14, 3, 4)]:
            for i in range(ln):
                put_px(im, x0, y0 + i, r[3 if i < ln - 2 else 2] if i else r[4])
                put_px(im, x0 + 1, y0 + i, (0, 0, 0), 0) if i > 1 else None
                put_px(im, x0 - 1, y0 + i, (0, 0, 0), 0) if i > 2 else None
        return im, None
    im = paint_levels(lv, r, alpha)
    if w == 'thornwood':  # thorns
        b = ramp_rgb(R['bone'])
        for x, y in [(3, 1), (11, 4), (7, 10), (14, 13), (1, 8)]:
            put_px(im, x, y, b[4])
            put_px(im, x + 1, y - 1, b[5])
    if w == 'cinderwood':  # ember specks in the ash
        e = ramp_rgb(R['ember'])
        emit = []
        for x, y in [(2, 3), (10, 2), (6, 8), (13, 10), (3, 13), (9, 14)]:
            put_px(im, x, y, e[3 if (x + y) % 2 else 4])
            emit.append((x, y, 254))
    if w == 'frostpine':  # needles in V strokes, frosted tips
        im = Image.new('RGBA', (N, N))
        pal = ramp_rgb(r)
        for k in range(26):
            x0, y0 = int(rng.integers(N)), int(rng.integers(N))
            t = int(rng.choice([2, 3, 3, 4]))
            for i in range(3):
                put_px(im, x0 - i, y0 + i, pal[t])
                put_px(im, x0 + i + 1, y0 + i, pal[max(1, t - 1)])
            put_px(im, x0, y0 - 1, pal[5] if k % 3 == 0 else pal[t + 1])
        for y in range(N):
            for x in range(N):
                if im.getpixel((x, y))[3] == 0 and (x * 3 + y * 5) % 11 < 4:
                    put_px(im, x, y, pal[1])
    if w == 'dunecypress':  # overlapping scale fronds
        pal = ramp_rgb(r)
        im = Image.new('RGBA', (N, N))
        for row in range(6):
            for col in range(4):
                x0 = col * 4 + (2 if row % 2 else 0)
                y0 = row * 3 - 1
                t = [3, 2, 4, 3][(row + col) % 4]
                for dx, dy, dt in [(0, 0, 0), (1, 0, 1), (2, 0, 0), (0, 1, -1), (1, 1, 0), (2, 1, -1), (1, 2, -1), (3, 0, -2)]:
                    put_px(im, x0 + dx, y0 + dy, pal[max(0, min(5, t + dt))])
        for y in range(N):
            for x in range(N):
                if (x * 7 + y * 11) % 13 == 0:
                    put_px(im, x, y, (0, 0, 0), 0)
    if w == 'glasswillow':  # glints that travel (animated shimmer)
        pts = [(2, 2), (9, 4), (13, 11), (5, 12), (11, 7), (1, 9)]
        for i, (x, y) in enumerate(pts):
            on = (i + frame) % 3 == 0
            if im.getpixel((x, y))[3]:
                put_px(im, x, y, '#ffffff' if on else r[4])
    return im, emit


# ==================================================================== sprites (hand-drawn grids)
def sprite(rows, legend):
    rows = [r for r in rows.strip('\n').split('\n')]
    assert len(rows) == 16, len(rows)
    im = Image.new('RGBA', (16, 16))
    for y, row in enumerate(rows):
        assert len(row) == 16, (y, row, len(row))
        for x, k in enumerate(row):
            if k != '.':
                put_px(im, x, y, legend[k])
    return im


PLANT_ART = {
    'thorn_bramble': ("""
................
.......t........
...t...S...t....
....S.LkS.S.....
..t.SkLLSLSk.t..
...SLLlSkLLS....
.tSkLSlLSLlSSt..
..SLlSkSLSkLS...
.SSkLlSLSlLkSS..
..SLSSkLSLSSLSt.
.tSlLSLlSkLSlS..
..SSkSlSLSSkSS..
...SSlShSlSSS...
....SSsSSsSS....
.....sSssSs.....
......sssss.....
""", dict(s='#2a0c10', S='#4e1a1e', h='#7a3430', t='#ecdcbc', k='#d8364c', L='#9a1630', l='#5e0c1e')),
    'crimson_fern': ("""
................
.......k........
......kLk.......
..k...LlL...k...
..Lk..kLk..kL...
...Lk.LlL.kL....
.k..LkkLkkL..k..
.Lk..LLlLL..kL..
..LkkkLlLkkkL...
...LLLLlLLLL....
.kk..LLlLL..kk..
..LLkkLlLkkLL...
....LLLlLLL.....
......LlL.......
.......l........
.......l........
""", dict(k='#d8445a', L='#9c1832', l='#560a1c')),
    'mourning_lily': ("""
................
......sss.......
.....s...ss.....
....s......s....
....s.......s...
...hPp.......s..
..hPPPp......s..
..PPPPp.....hPp.
..pPpPp....hPPPp
...w.w.....PPPPp
...w.......pPpPp
............w.w.
.......s....w...
..G....s...G....
..gGG..s..GGg...
....gGGsGGg.....
""", dict(s='#3a4634', P='#4a2864', p='#26123a', h='#8a68b0', w='#e8e2f4', G='#4a6040', g='#26341f')),
    'gravecap': ("""
................
................
....hCCC........
...CccCCC.......
...cCCCcc..hCC..
....LLLL..CccCC.
.....Ss...cCCcc.
.....Ss....LLL..
.hCC.Ss.....Ss..
CccCCSs.....Ss..
cCCcc.Ss....Ss..
.LLL..Ss...Ss...
..Ss...Ss..Ss...
..Ss...Ss.Ss....
...Ss...SsSs....
....SSSSSss.....
""", dict(C='#a8ccb4', c='#78a088', h='#e4fff0', L='#4e6458', S='#c8c0aa', s='#8e887a')),
    'bone_reed': ("""
.....w..........
.....W.....w....
.....W.....W....
..w..K.....W....
..W..W.....K....
..W..W.....W....
..K..W..w..W....
..W..K..W..W....
..W..W..W..K....
..W..W..K..W....
..K..W..W..W....
..W..W..W..W....
..W..K..W..K....
..W..W..K..W....
.gWg.WggW.gWg...
gggggggggggggg..
""", dict(w='#fffbe6', W='#d8ccaa', K='#8a7c60', g='#a39678')),
    'pale_thistle': ("""
................
...b.b.b........
..bBbBbBb...b.b.
...bBBBb...bBbBb
..bBHHHBb...bBb.
....HHH....bHHHb
....hsH.....hHh.
.l...s...l...s..
..l..s..ll...s..
..ll.s.ll...ls..
...llsll...ll.l.
....lsl.....s...
.l...s...l..s...
..l..s..l..ls...
...llsll...ls...
.....s......s...
""", dict(b='#f0f6ff', B='#b0c0e8', H='#6a7898', h='#4e5a70', s='#7a847c', l='#aab6ae')),
    'veinkelp_tuft': ("""
..........o.....
...o.....rR.....
..rR.....Rr..o..
..Rr....rR..rR..
...Rr...Rr..Rr..
...rR..rR..rR...
..rRo..Rr..Rr...
..Rr...rRo.rR...
...rR..Rr..Rr...
...Rr..rR.rR....
...rR..Rr.Rr..o.
..oRr..rR.rR.rR.
...rR..Rr.Rr.Rr.
....Rr.rR.rRrR..
.....RrRr.RrR...
......rRrrRr....
""", dict(r='#5e0a14', R='#9a1a26', o='#ff5a5a')),
    'mirror_lotus': ("""
................
................
.......w........
......wbw.......
....w.bYb.w.....
...wbbbYbbbw....
...bBbYYYbBb....
..wbBBbYbBBbw...
...BBBBBBBBB....
....BBBBBBB.....
.......s........
.......s........
..ggg..s..ggg...
.gGGGg.s.gGGGg..
..gggggsggggg...
.......s........
""", dict(w='#ffffff', b='#d0e0ff', B='#90a8e0', Y='#fff4c0', s='#5a7068', g='#3e6a6a', G='#6a9a98')),
    'ember_bloom': ("""
................
.....y...y......
....yOy.yOy.....
...yOROyORy.....
....ORRRROy.....
.....RrrRO......
...yORrrROy.....
..yOROORRORy....
...yy.ORO.yy....
.......c........
..a....c....a...
..aa...c...aa...
...aa..c..aa....
....a.cc.aa.....
.....acca.......
......cc........
""", dict(y='#fff09a', O='#ffb04a', R='#f47a1e', r='#c8460c', c='#2a2022', a='#4a3a36')),
    'ash_fern': ("""
................
.......a........
......aAa.......
..e...AsA...e...
..Ae..aAa..eA...
...Aa.AsA.aA....
.e..AaaAaaA..a..
.Aa..AAsAA..aA..
..AaaaAsAaaaA...
...AAAAsAAAA....
.aa..AAsAA..ae..
..AAaaAsAaaAA...
....AAAsAAA.....
......AsA.......
.......s........
.......s........
""", dict(a='#a39b98', A='#686262', s='#3a3537', e='#ff8a2a')),
    'spire_thorn': ("""
.......h........
.......V........
..h....Vv...h...
..V...vVv...V...
..Vv..vVv..vV...
..Vv..VVv..vV...
.vVv..VVv..vVv..
.vVv.vVVvv.vVv..
.vVvvvVVvvvVVv..
..VVvVVVVvVVv...
..vVVVVVVVVvv...
...vVVVVVVVv....
....vVVVVVv.....
....vvVVVvv.....
.....vvVvv......
......vvv.......
""", dict(h='#c8a0ff', V='#3a2a52', v='#160c22')),
    'frost_lichen': ("""
................
................
................
................
................
................
....w....w......
...wFw..wFw.w...
..wFfFw.wFfwFw..
.wFfFFfwFFfFfw..
..FfFfFFfFFfFw..
.wFfFffFfFffFfw.
.FffFfffFfffffF.
.fFfffFffffFfff.
.ffffffffffffff.
..ff.ff..ff.ff..
""", dict(w='#ffffff', F='#a8cce4', f='#5e88a8')),
    'salt_crust_flower': ("""
................
......W.........
.....WSW........
....WSsSW.......
.....WSW....W...
......s....WSW..
......g...WSsSW.
..W...g....WSW..
.WSW..g.....s...
WSsSW.g.....g...
.WSW..g....g....
..s...g...g.....
...g..g..g......
....g.g.g.......
.....ggg........
......g.........
""", dict(W='#ffffff', S='#d8d4cc', s='#a8a39d', g='#6e6a66')),
    'penitent_sage': ("""
................
....y......y....
....Y......Y....
...yY..y...Yy...
...Y...Y....Y...
..lYl..Y...lYl..
.llLll.Yy.llLl..
..lLl.lYl..lLl..
.ll.LllLll.L.ll.
....lLlLllLl....
..ll.lLLLLl.ll..
...lllLLLlll....
....llLLLll.....
......LLL.......
.......L........
.......L........
""", dict(y='#fff0a0', Y='#e0b040', l='#9aa088', L='#626a54')),
    'dune_candle': ("""
................
.......f........
......fFf.......
......FyF.......
.......y........
......cCc.......
......cCc.......
......CCc.......
......cCc.......
......cCc.......
..b...cCc...b...
..bb..cCc..bb...
...bb.cCc.bb....
....bbcCcbb.....
.....bcCcb......
......ccc.......
""", dict(f='#fff4b0', F='#ffc04a', y='#e07a1a', C='#c8a060', c='#8a6a3a', b='#7e7a3a')),
}

CRYSTAL_ART = {
    # shapes mirror vanilla amethyst_cluster: a tall centre shard flanked by leaning shards
    'shape': """
.......h........
......hLd.......
......hLd.......
..h...hLd...h...
..hL..hLd..Ld...
..hLd.hLd.hLd...
...hLdhLdhLd....
...hLdhLdhLd....
.hh.hLhLdLd.dd..
.hLd.hLLLd.hLd..
..hLdhLLLdhLd...
...hLLLLLLLd....
....hLLLLLd.....
.....hLLLd......
......ddd.......
................
""",
}
CRYSTAL_ART['needles'] = """
.......h........
.......hd.......
...h...hd.......
...hd..hd...h...
...hd..hLd..hd..
...hLd.hLd..hd..
....hd.hLd.hLd..
.h..hLdhLd.hd...
.hd.hLdhLdhLd...
..hdhLLhLdhd..h.
..hLdhLLLhLd.hd.
...hLLLLLLd.hd..
....hLLLLLLLd...
.....hLLLLd.....
......dddd......
................
"""
CRYSTAL_ART['chunks'] = """
................
................
.....hh.........
....hLLd...hh...
....hLLd..hLLd..
.hh.hLLd..hLLd..
hLLdhLLd..hLLd..
hLLdhLLdhhhLd...
.hLLhLLhLLdLd...
.hLLdhLhLLd.d...
..hLLdhLLLd.....
..hLLLLLLLd.....
...hLLLLLd......
....dddddd......
................
................
"""
CRYSTAL_SHAPE = {'vein_crystal': 'needles', 'pale_crystal': 'shape', 'rime_crystal': 'needles', 'ember_crystal': 'chunks', 'void_crystal': 'shape'}
CRYSTAL_COLORS = {  # h highlight, L body, d shade
    'vein_crystal': dict(h='#ffb0a8', L='#e0283c', d='#7a0a1a'),
    'pale_crystal': dict(h='#ffffff', L='#c8dcff', d='#7890c8'),
    'rime_crystal': dict(h='#f0ffff', L='#78d8f0', d='#2a7aa0'),
    'ember_crystal': dict(h='#fff6b0', L='#ff8a24', d='#a8340a'),
    'void_crystal': dict(h='#d0a8ff', L='#5a2c94', d='#1c0a34'),
}


def spike_tex(name):
    """Hanging spike drawn like pointed_dripstone: wide root at the top, tapering to a point, lit on
    the left, banded, with a material-specific tip."""
    mat = name.split('_')[0]
    ramp = {'blood': R['blood'], 'bone': R['bone'], 'ice': R['frost'], 'obsidian': R['obsid']}[mat]
    pal = ramp_rgb(ramp)
    im = Image.new('RGBA', (N, N))
    emit = []
    for y in range(N):
        half = 4.3 * (1 - y / 15.5) ** 0.9 + .3
        x0, x1 = int(round(7.5 - half)), int(round(7.5 + half))
        band = (y in (4, 9)) and mat == 'bone'
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            lvl = 4 if t < .25 else 3 if t < .55 else 2 if t < .8 else 1
            if band:
                lvl = max(0, lvl - 1)
            if mat == 'ice' and t < .2:
                lvl = 5
            put_px(im, x, y, pal[min(5, lvl + (1 if mat == 'ice' else 0))])
    # wobble the silhouette a little so it is not a perfect cone
    for y, dx in [(2, -1), (6, 1), (9, -1)]:
        for x in range(N):
            if im.getpixel((x, y))[3]:
                put_px(im, x, y, pal[1])
                break
    if mat == 'blood':  # glowing drop at the tip
        g = ramp_rgb(R['glowred'])
        for y, c in [(12, 2), (13, 3), (14, 4), (15, 3)]:
            for x in range(N):
                if im.getpixel((x, y))[3]:
                    put_px(im, x, y, g[c])
                    emit.append((x, y, 254))
    if mat == 'obsidian':
        for x, y in [(5, 2), (6, 6), (7, 10)]:
            put_px(im, x, y, '#b080f0')
    if mat == 'ice':
        for x, y in [(6, 1), (6, 4), (7, 8)]:
            put_px(im, x, y, '#ffffff')
    return im, emit


SPRITE_GLOW = {  # sprite -> legend keys that emit light (strength)
    'gravecap': {'C': 150, 'c': 110, 'h': 220}, 'mirror_lotus': {'Y': 254, 'w': 160, 'b': 120},
    'ember_bloom': {'y': 254, 'O': 230, 'R': 200, 'r': 120}, 'dune_candle': {'f': 254, 'F': 254, 'y': 220},
    'blood_vine': {'o': 254, 'R': 90}, 'ghostroot': {'G': 200, 'g': 140}, 'ash_fern': {'e': 254},
    'spire_thorn': {'h': 200}, 'veinkelp_tuft': {'o': 254},
}


def sprite_emit(name, rows, legend):
    glow = SPRITE_GLOW.get(name, {})
    out = []
    for y, row in enumerate(rows.strip('\n').split('\n')):
        for x, k in enumerate(row):
            if k in glow:
                out.append((x, y, glow[k]))
    return out


VINE_STYLE = {
    # strand ramp (dark, mid, light), node colours, strand x positions and phases
    'grave_moss': dict(s=['#26342a', '#3e5040', '#5e7460'], node='tuft', n=['#4a5e48', '#7a9274'], xs=[(3, 0.0), (8, 2.1), (13, 4.0)]),
    'blood_vine': dict(s=['#3a0710', '#6a0e1c', '#962030'], node='bulb', n=['#ff4a52', '#ffb0a0'], xs=[(4, 0.5), (11, 3.4)]),
    'rime_icicle_vine': dict(s=['#2c4e6c', '#4a7898', '#7aa8c8'], node='icicle', n=['#bce0f4', '#ffffff'], xs=[(4, 1.0), (11, 4.2)]),
    'ghostroot': dict(s=['#5a8aa4', '#9cc8de', '#dff6ff'], node='root', n=['#bfe6f6', '#ffffff'], xs=[(3, 0.3), (8, 2.6), (12, 4.9)]),
}


def vine_tex(name, frame=0, frames=1):
    """Hanging strands that tile vertically: 2px stems swaying on a sine, lit on the left, with nodes
    (moss tufts, glowing bulbs, icicles, root hairs) every few pixels. Returns (image, emission)."""
    st = VINE_STYLE[name]
    s = st['s']
    im = Image.new('RGBA', (N, N))
    emit = []
    for k, (x0, ph) in enumerate(st['xs']):
        prev = None
        for y in range(N):
            x = int(round(x0 + 1.2 * math.sin(2 * math.pi * y / N + ph)))
            for xx in ([x] if prev is None or prev == x else [min(prev, x), max(prev, x)]):
                put_px(im, xx, y, s[2] if xx == min(x, prev if prev is not None else x) else s[1])
            put_px(im, max(x, prev if prev is not None else x) + 1, y, s[0])
            if name in ('ghostroot',):
                emit += [(x % N, y, 150), ((x + 1) % N, y, 90)]
            if name == 'blood_vine':
                emit.append((x % N, y, 60))
            prev = x
        for j, y in enumerate(range((k * 3 + 1) % 5, N, 5)):
            x = int(round(x0 + 1.2 * math.sin(2 * math.pi * y / N + ph)))
            side = -1 if (j + k) % 2 == 0 else 2
            if st['node'] == 'tuft':
                for dy in range(3):
                    put_px(im, x + side, y + dy, st['n'][1] if dy == 0 else st['n'][0])
                put_px(im, x + side + (1 if side > 0 else -1), y + 1, s[1])
            elif st['node'] == 'bulb':
                pulse = (frame + j + k) % frames if frames > 1 else 0
                hot = 0.5 + 0.5 * math.cos(2 * math.pi * pulse / max(frames, 1))
                core = lerp_hex('#c01828', st['n'][0], hot)
                hi = lerp_hex('#ff6a6a', st['n'][1], hot)
                bx = x + (side if side < 0 else 1)
                for dx, dy, c in [(0, 0, core), (1, 0, core), (0, 1, core), (1, 1, '#8a0a18'), (0, -1, hi)]:
                    put_px(im, bx + dx, y + dy, c)
                    emit.append(((bx + dx) % N, (y + dy) % N, int(120 + 134 * hot) if c != '#8a0a18' else 80))
            elif st['node'] == 'icicle':
                bx = x + (side if side < 0 else 1)
                for dy, c in enumerate([st['n'][1], st['n'][0], st['n'][0], '#8ab8d8']):
                    put_px(im, bx, y + dy, c)
                put_px(im, bx + (1 if side > 0 else -1), y, st['n'][0])
            elif st['node'] == 'root':
                bx = x + side
                for i in range(3):
                    put_px(im, bx + (i if side > 0 else -i), y + i, st['n'][0] if i < 2 else s[1])
                    emit.append(((bx + (i if side > 0 else -i)) % N, (y + i) % N, 120))
    return im, emit


def crystal_tex(name, frame=0, frames=1):
    c = dict(CRYSTAL_COLORS[name])
    if frames > 1:  # vein crystals throb: the body warms and cools
        t = 0.5 + 0.5 * math.cos(2 * math.pi * frame / frames)
        c['L'] = lerp_hex('#b01428', c['L'], t)
        c['h'] = lerp_hex('#ff7a7a', c['h'], t)
    rows = CRYSTAL_ART[CRYSTAL_SHAPE[name]]
    im = sprite(rows, c)
    if name == 'void_crystal':
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    emit = [(x, y, 254 if im.getpixel((x, y))[:3] != rgb(c['d'])[:3] else 150) for y in range(N) for x in range(N) if im.getpixel((x, y))[3]]
    return im, emit


# ==================================================================== lights
def cells_glow(rng, n, rim, mid, core, hot, sy=1.0):
    """Shroomlight-like glowing cells: bright core fading to a darker rim, dark seams between cells."""
    ids, dist, gap = voronoi(rng, n, 1.0, sy)
    im = Image.new('RGBA', (N, N))
    emit = []
    for y in range(N):
        for x in range(N):
            g, d = gap[y, x], dist[y, x]
            if g < .7:
                c, e = rim, 60
            elif d < 1.2:
                c, e = hot, 254
            elif d < 2.6:
                c, e = core, 230
            else:
                c, e = mid, 170
            put_px(im, x, y, c)
            emit.append((x, y, e))
    return im, emit


def light_tex(name, frame=0, frames=1):
    rng = rng_for(name)
    if name == 'thornglow_bulb':
        im, emit = cells_glow(rng, 7, '#5a0618', '#c41c3c', '#f2485e', '#ffc0b8')
        for x, y in [(0, 3), (7, 0), (12, 9), (4, 12)]:  # dark thorns poke through the skin
            put_px(im, x, y, '#2a0a10')
            put_px(im, x + 1, y, '#4e1a1e')
        return im, emit
    if name == 'lantern_fungus':
        im, emit = cells_glow(rng, 9, '#1e4a44', '#3aa08c', '#6ee0c0', '#d8fff0', sy=1.4)
        for y in range(N):  # gill lines
            for x in (2, 6, 10, 14):
                if (y + x) % 4 == 0:
                    put_px(im, x, y, '#2a6a60')
        return im, emit
    if name == 'frost_lamp_shroom':
        im, emit = cells_glow(rng, 6, '#2a4e78', '#6aa8dc', '#a8dcff', '#ffffff')
        for x, y in vein(0, 15, 8, 3.0, 1, .5):
            put_px(im, x, y, '#e8f8ff')
        return im, emit
    if name == 'ember_coal_block':
        ids, dist, gap = voronoi(rng, 8, 1.0, 1.0)
        tones = rng.choice([1, 2, 2, 3], size=8)
        lv = bevel(tones[ids].astype(int), ids)
        im = paint_levels(np.clip(lv, 0, 5), R['charcoal'] if 'charcoal' in R else ['#0c0c0e', '#1b1b1f', '#2c2c32', '#404048', '#5a5a64', '#80808c'])
        e = ramp_rgb(R['ember'])
        emit = []
        for y in range(N):
            for x in range(N):
                if gap[y, x] < .9:
                    hot = gap[y, x] < .45
                    put_px(im, x, y, e[4] if hot else e[2])
                    emit.append((x, y, 254 if hot else 180))
        return im, emit
    if name == 'spiritwisp_block':
        im = Image.new('RGBA', (N, N))
        emit = []
        t = frame / max(frames, 1)
        base = fbm(np.random.default_rng(5), 2, 2)
        for y in range(N):
            for x in range(N):
                b = base[y, x]
                put_px(im, x, y, lerp_hex('#1a2448', '#3a4c86', b))
                emit.append((x, y, 70))
        for k in range(3):  # three wisps orbit the block
            for i in range(7):
                a = 2 * math.pi * (t + k / 3) - i * .32
                rr = 4.6 + 1.2 * math.sin(a * 2 + k)
                x = int(round(7.5 + rr * math.cos(a)))
                y = int(round(7.5 + rr * math.sin(a) * .85))
                c = ['#ffffff', '#e0fbff', '#b8ecff', '#8ed0f0', '#6aa8d8', '#5a88c0', '#4a70a8'][i]
                put_px(im, x, y, c)
                emit.append((x % N, y % N, 254 - i * 25))
        for x, y in [(1, 1), (14, 2), (2, 14), (13, 13)]:  # glass corners
            put_px(im, x, y, '#8ab0e0')
        for i in range(N):
            for (x, y) in ((i, 0), (0, i), (i, 15), (15, i)):
                put_px(im, x, y, '#5a6ea8' if (x, y)[0] in (0, 15) and (x, y)[1] in (0, 15) else '#4a5c94')
        return im, emit
    raise KeyError(name)


# ==================================================================== ores and their items
def ore_tex(name):
    rng = rng_for(name)
    lv, ids = clumps(rng, R['deep'], 11, 1.0, 1.4, weights=(0, 1, 3, 3, 2, 0))
    im = paint_levels(lv, R['deep'])
    emit = []
    if name == 'hemolite_ore':  # rounded blood-iron nodes, like iron_ore
        h = ramp_rgb(R['hemo'])
        node = [".12.", "1342", "2453", ".23."]
        for x0, y0 in [(1, 2), (9, 1), (5, 8), (12, 10), (1, 12)]:
            for dy, row in enumerate(node):
                for dx, k in enumerate(row):
                    if k != '.':
                        put_px(im, x0 + dx, y0 + dy, h[int(k)])
                        if int(k) >= 4:
                            emit.append(((x0 + dx) % N, (y0 + dy) % N, 120))
    else:  # umbral quartz: diagonal shards like nether_quartz_ore
        u = ramp_rgb(R['umbral'])
        for x0, y0, ln in [(2, 3, 4), (9, 2, 3), (5, 9, 4), (12, 9, 3), (1, 13, 2)]:
            for i in range(ln):
                put_px(im, x0 + i, y0 - i, u[5] if i == ln - 1 else u[4])
                put_px(im, x0 + i, y0 - i + 1, u[3])
                put_px(im, x0 + i + 1, y0 - i + 1, u[1])
                emit.append(((x0 + i) % N, (y0 - i) % N, 140))
    return im, emit


HEMOLITE_ITEM = """
................
................
......0000......
....00344300....
...0234554320...
...0345444320...
..02344333420...
..03443222330...
..02332112320...
..0232211210....
...022111110....
....0011100.....
......000.......
................
................
................
"""
UMBRAL_ITEM = """
................
.........0......
........050.....
.......0540.....
...0...04430....
..050..03420....
..0540.034200...
..04430.33200...
...0342033200...
...0342.0320....
....032003210...
....0221.0210...
.....0210.00....
......00........
................
................
"""


# ==================================================================== the Crimson Gate
def profane_obsidian_tex():
    rng = rng_for('profane_obsidian')
    lv, ids = clumps(rng, R['obsid'], 12, 1.0, 1.2, weights=(1, 3, 3, 2, 1, 0))
    im = paint_levels(lv, R['obsid'])
    g = ramp_rgb(R['glowred'])
    b = ramp_rgb(R['blood'])
    emit = []
    paths = [vein(-2, 7, 3, 1.5, 1.2, .3, .9), vein(5, 14, 10, 1.2, 1.1, 1.0, -.4), vein(9, 13, 2, .8, 1.5, 0, 1.1)]
    for k, path in enumerate(paths):
        for i, (x, y) in enumerate(path):
            put_px(im, x, y, g[2] if i % 4 else g[3])
            emit.append((x, y, 230 if i % 4 else 254))
            if i % 3 == 1:
                put_px(im, x + 1, y, b[3])
    for x, y in [(4, 6), (11, 13), (14, 5)]:  # glistening blood beads
        put_px(im, x, y, g[4])
        put_px(im, x, y + 1, g[2])
        put_px(im, x - 1, y, b[4])
        emit += [(x, y, 254), (x, (y + 1) % N, 200)]
    return im, emit


def brazier_iron_tex():
    r = R['iron']
    rng = rng_for('brazier_iron')
    lv = np.full((N, N), 2) + (fbm(rng, 3, 2) > .66) - (fbm(rng, 2, 1) < .25)
    lv[0, :] = 4
    lv[1, :] = 3
    lv[15, :] = 0
    lv[14, :] = 1
    for x in (0, 8):
        lv[:, x] = np.minimum(lv[:, x], 1)
        lv[:, x + 1] = 3
    im = paint_levels(np.clip(lv, 0, 5), r)
    for x, y in [(3, 4), (12, 4), (3, 11), (12, 11)]:  # rivets
        put_px(im, x, y, r[5])
        put_px(im, x + 1, y + 1, r[0])
    return im


def brazier_coals_tex(frame=0, frames=1):
    rng = rng_for('brazier_coals')
    ids, dist, gap = voronoi(rng, 9, 1.0, 1.0)
    im = Image.new('RGBA', (N, N))
    emit = []
    t = frame / max(1, frames)
    for y in range(N):
        for x in range(N):
            if gap[y, x] < .8:
                hot = 0.5 + 0.5 * math.sin(2 * math.pi * (t + (x + y) / 16))
                put_px(im, x, y, lerp_hex('#a01024', '#ff5a5a', hot))
                emit.append((x, y, int(180 + 74 * hot)))
            else:
                put_px(im, x, y, ['#140608', '#22090e', '#2e0e14'][int(ids[y, x]) % 3] if dist[y, x] > 1.5 else '#3e1218')
    return im, emit


def blood_fire_frames(n=16):
    """Crimson soul-fire: tongues rise and sway; core near white-pink, edges deep blood."""
    frames = []
    emits = []
    tongues = [(3.5, 11, 0.0), (7.5, 15, 1.7), (11.5, 12, 3.1), (5.5, 8, 4.2), (9.8, 9, 5.0)]
    for f in range(n):
        t = f / n
        im = Image.new('RGBA', (N, N))
        emit = []
        for y in range(N):
            h = 15 - y
            for x in range(N):
                v = 0.0
                for cx, height, ph in tongues:
                    sway = 0.9 * math.sin(2 * math.pi * (t * 2 + h / 9) + ph)
                    ht = height * (0.82 + 0.18 * math.sin(2 * math.pi * t + ph))
                    if h > ht:
                        continue
                    w = 2.3 * (1 - h / (ht + .01)) ** .7 + .2
                    dx = abs(x + .5 - cx - sway)
                    v = max(v, 1 - dx / w)
                if v <= 0.05:
                    continue
                c = '#ffd8d0' if v > .9 else '#ff6a74' if v > .7 else '#e8243c' if v > .45 else '#a00c22' if v > .22 else '#5a0414'
                put_px(im, x, y, c)
                emit.append((x, y, 254 if v > .38 else 200))
        frames.append(im)
        emits.append(emit)
    return frames, emits


def portal_frames(n=32):
    """Blood vortex: a spiral that turns once per cycle, dark veins between bright crimson arms,
    darker and calmer towards the edge so neighbouring blocks meet cleanly."""
    rng = np.random.default_rng(66)
    edge = fbm(rng, 2, 3)
    frames = []
    emits = []
    for f in range(n):
        t = f / n
        im = Image.new('RGBA', (N, N))
        emit = []
        for y in range(N):
            for x in range(N):
                dx, dy = x - 7.5, y - 7.5
                r = math.hypot(dx, dy)
                a = math.atan2(dy, dx)
                arm = math.sin(3 * a + r * 0.9 - 2 * math.pi * t)
                rip = math.sin(r * 1.6 - 4 * math.pi * t)
                fade = max(0.0, 1 - r / 9.5)
                v = 0.5 + 0.35 * arm * fade + 0.15 * rip * fade + (edge[y, x] - .5) * .5 * (1 - fade)
                if r < 1.6:
                    v = max(v, 0.92 - r * .1)
                cols = ['#120006', '#3a0410', '#6a0818', '#a01024', '#d81e38', '#ff5a68', '#ffc0c4']
                k = int(np.clip(v * 6.2, 0, 6))
                put_px(im, x, y, cols[k], 225 if k < 5 else 240)
                emit.append((x, y, [40, 80, 130, 180, 220, 254, 254][k]))
        frames.append(im)
        emits.append(emit)
    return frames, emits


# ==================================================================== output helpers
WRITTEN = []
LANG = {}
SPEC = {}         # texture name -> emission list, for labPBR maps
ANIM = {}         # texture name -> frametime
BLOCK_IDS = []    # every block with an item, in display order


def save_tex(name, im, emit=None, frametime=None, kind='block', smooth=None, f0=10):
    p = TEX / kind / (name + '.png')
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    WRITTEN.append(p)
    meta = p.with_suffix('.png.mcmeta')
    if frametime:
        meta.write_text(json.dumps({'animation': {'frametime': frametime, 'interpolate': True}}) + '\n')
        WRITTEN.append(meta)
    elif meta.exists():
        meta.unlink()
    sp = TEX / kind / (name + '_s.png')
    if emit is not None:
        s = Image.new('RGBA', im.size)
        a = im.load()
        out = s.load()
        sm = 120 if smooth is None else smooth
        for y in range(im.height):
            for x in range(im.width):
                if a[x, y][3]:
                    out[x, y] = (sm, f0, 0, 0)
        for x, y, e in emit:
            if a[x, y][3]:
                out[x, y] = (sm, f0, 0, max(1, min(254, int(e))))
        s.save(sp)
        WRITTEN.append(sp)
        SPEC[name] = True
    elif sp.exists():
        sp.unlink()


def save_anim(name, frames, emits, frametime, smooth=None):
    """Vertical strip + mcmeta; the _s map is a strip of the same height."""
    strip = Image.new('RGBA', (N, N * len(frames)))
    for i, f in enumerate(frames):
        strip.paste(f, (0, i * N))
    em = []
    for i, e in enumerate(emits):
        em += [(x, y + i * N, v) for x, y, v in e]
    save_tex(name, strip, em, frametime, smooth=smooth)


def glow_overlay(name, im, emit, threshold=150):
    """Cut-out overlay holding only the strongly emissive pixels (drawn full-bright in the model)."""
    ov = Image.new('RGBA', im.size)
    for x, y, e in emit:
        if e >= threshold:
            ov.putpixel((x, y), im.getpixel((x, y)))
    save_tex(name + '_glow', ov, [(x, y, e) for x, y, e in emit if e >= threshold])
    return no('block/' + name + '_glow')


def model(name, value):
    put(A / 'models/block' / (name + '.json'), value)
    WRITTEN.append(A / 'models/block' / (name + '.json'))


def state(id, value):
    put(A / 'blockstates' / (id + '.json'), value)


def item_def(id, model_ref):
    put(A / 'items' / (id + '.json'), {'model': {'type': 'minecraft:model', 'model': model_ref}})


def flat_item(id, texture):
    put(A / 'models/item' / (id + '.json'), {'parent': 'minecraft:item/generated', 'textures': {'layer0': texture}})
    item_def(id, no('item/' + id))


def title(id):
    return ' '.join(w.capitalize() for w in id.split('_'))


def name(id, text=None, kind='block'):
    LANG[f'{kind}.noctis.{id}'] = text or title(id)


FACES = ('down', 'up', 'north', 'south', 'west', 'east')


def cube(tex, glow=None, render='minecraft:solid', emission=0, cull=True):
    """Full cube model; tex is one texture or a dict per face. glow adds a coplanar full-bright overlay."""
    t = tex if isinstance(tex, dict) else {f: tex for f in FACES}
    textures = {'particle': t['north']}
    faces = {}
    for f in FACES:
        key = 'f_' + f
        textures[key] = t[f]
        faces[f] = {'texture': '#' + key, 'cullface': f} if cull else {'texture': '#' + key}
    el = {'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': faces}
    if emission:
        el['light_emission'] = emission
    m = {'parent': 'minecraft:block/block', 'textures': textures, 'elements': [el]}
    if glow:
        g = glow if isinstance(glow, dict) else {f: glow for f in FACES}
        gf = {}
        for f in FACES:
            if g.get(f):
                textures['g_' + f] = g[f]
                gf[f] = {'texture': '#g_' + f, 'cullface': f}
        m['elements'].append({'from': [0, 0, 0], 'to': [16, 16, 16], 'shade': False, 'light_emission': 15, 'faces': gf})
        render = 'minecraft:cutout' if render == 'minecraft:solid' else render
    if render != 'minecraft:solid':
        m['render_type'] = render
    return m


def cross(tex, glow=None, emission=0):
    def planes(key, emit):
        out = []
        for f, t, faces in [([0.8, 0, 8], [15.2, 16, 8], ('north', 'south')), ([8, 0, 0.8], [8, 16, 15.2], ('west', 'east'))]:
            e = {'from': f, 'to': t, 'rotation': {'origin': [8, 8, 8], 'axis': 'y', 'angle': 45, 'rescale': True}, 'shade': False,
                 'faces': {x: {'uv': [0, 0, 16, 16], 'texture': '#' + key} for x in faces}}
            if emit:
                e['light_emission'] = emit
            out.append(e)
        return out
    m = {'parent': 'minecraft:block/block', 'ambientocclusion': False, 'render_type': 'minecraft:cutout',
         'textures': {'particle': tex, 'cross': tex}, 'elements': planes('cross', emission)}
    if glow:
        m['textures']['glow'] = glow
        m['elements'] += planes('glow', 15)
    return m


def loot_self(id, slab=False, explosion=True):
    entry = {'type': 'minecraft:item', 'name': no(id)}
    pool = {'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [entry]}
    if slab:
        entry['functions'] = [{'function': 'minecraft:set_count', 'add': False, 'count': 2.0, 'conditions': [{
            'condition': 'minecraft:block_state_property', 'block': no(id), 'properties': {'type': 'double'}}]},
            {'function': 'minecraft:explosion_decay'}]
    elif explosion:
        pool['conditions'] = [{'condition': 'minecraft:survives_explosion'}]
    put(D / 'loot_table/blocks' / (id + '.json'), {'type': 'minecraft:block', 'pools': [pool], 'random_sequence': no('blocks/' + id)})


SHEARS_OR_SILK = {'condition': 'minecraft:any_of', 'terms': [
    {'condition': 'minecraft:match_tool', 'predicate': {'items': 'minecraft:shears'}},
    {'condition': 'minecraft:match_tool', 'predicate': {'predicates': {'minecraft:enchantments': [{'enchantments': 'minecraft:silk_touch', 'levels': {'min': 1}}]}}}]}
SILK = {'condition': 'minecraft:match_tool', 'predicate': {'predicates': {'minecraft:enchantments': [{'enchantments': 'minecraft:silk_touch', 'levels': {'min': 1}}]}}}


def loot_table(id, pools):
    put(D / 'loot_table/blocks' / (id + '.json'), {'type': 'minecraft:block', 'pools': pools, 'random_sequence': no('blocks/' + id)})


def loot_leaves(id):
    """Vanilla leaves without a sapling: the block with shears or silk touch, otherwise a few sticks."""
    loot_table(id, [
        {'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:item', 'name': no(id), 'conditions': [SHEARS_OR_SILK]}]},
        {'rolls': 1.0, 'bonus_rolls': 0.0, 'conditions': [{'condition': 'minecraft:inverted', 'term': SHEARS_OR_SILK}],
         'entries': [{'type': 'minecraft:item', 'name': 'minecraft:stick', 'conditions': [
             {'condition': 'minecraft:table_bonus', 'enchantment': 'minecraft:fortune', 'chances': [0.02, 0.022222223, 0.025, 0.033333335, 0.1]}],
             'functions': [{'function': 'minecraft:set_count', 'add': False, 'count': {'type': 'minecraft:uniform', 'min': 1.0, 'max': 2.0}},
                           {'function': 'minecraft:explosion_decay'}]}]}])


def loot_shears(id):
    loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:item', 'name': no(id), 'conditions': [SHEARS_OR_SILK]}]}])


def loot_crystal(id):
    """Like amethyst_cluster: the cluster with silk touch, otherwise glowstone dust (4 with a pickaxe)."""
    loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no(id), 'conditions': [SILK]},
        {'type': 'minecraft:alternatives', 'children': [
            {'type': 'minecraft:item', 'name': 'minecraft:glowstone_dust',
             'conditions': [{'condition': 'minecraft:match_tool', 'predicate': {'items': '#minecraft:cluster_max_harvestables'}}],
             'functions': [{'function': 'minecraft:set_count', 'add': False, 'count': 4.0},
                           {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'}]},
            {'type': 'minecraft:item', 'name': 'minecraft:glowstone_dust',
             'functions': [{'function': 'minecraft:set_count', 'add': False, 'count': 2.0}, {'function': 'minecraft:explosion_decay'}]}]}]}]}])


def loot_ore(id, item):
    loot_table(id, [{'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [{'type': 'minecraft:alternatives', 'children': [
        {'type': 'minecraft:item', 'name': no(id), 'conditions': [SILK]},
        {'type': 'minecraft:item', 'name': no(item), 'functions': [
            {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'},
            {'function': 'minecraft:explosion_decay'}]}]}]}])


RECIPES = {}


def recipe(id, ingredients, count=1, category='building', file=None):
    RECIPES[file or id] = {'type': 'minecraft:crafting_shapeless', 'category': category,
                           'ingredients': [i if (':' in i) else mc(i) for i in ingredients], 'result': {'id': no(id), 'count': count}}


BTAGS, ITAGS = {}, {}


def btag(t, *ids):
    BTAGS.setdefault(t, []).extend(no(i) if not i.startswith('#') else i for i in ids)


def itag(t, *ids):
    ITAGS.setdefault(t, []).extend(no(i) if not i.startswith('#') else i for i in ids)


def merge_tags(base, tags):
    for t, ids in tags.items():
        ns, path = t.split(':')
        p = RES / 'data' / ns / 'tags' / base / (path + '.json')
        v = json.loads(p.read_text(encoding='utf8')) if p.exists() else {'replace': False, 'values': []}
        v['values'] = list(dict.fromkeys(v['values'] + ids))
        put(p, v)


def stairs_state(id):
    v = {}
    for facing, base in [('east', 0), ('north', 270), ('south', 90), ('west', 180)]:
        for half in ('bottom', 'top'):
            for shape in ('inner_left', 'inner_right', 'outer_left', 'outer_right', 'straight'):
                m = id + ('_inner' if 'inner' in shape else '_outer' if 'outer' in shape else '')
                y = base
                if half == 'bottom' and shape.endswith('left'):
                    y -= 90
                if half == 'top' and shape.endswith('right'):
                    y += 90
                y %= 360
                d = {'model': no('block/' + m)}
                if half == 'top':
                    d['x'] = 180
                if y:
                    d['y'] = y
                if half == 'top' or y:
                    d['uvlock'] = True
                v[f'facing={facing},half={half},shape={shape}'] = d
    return {'variants': v}


def stairs_and_slab(stairs, slab, full, tex):
    for suffix, parent in [('', 'stairs'), ('_inner', 'inner_stairs'), ('_outer', 'outer_stairs')]:
        model(stairs + suffix, {'parent': 'minecraft:block/' + parent, 'textures': {'bottom': tex, 'side': tex, 'top': tex}})
    state(stairs, stairs_state(stairs))
    item_def(stairs, no('block/' + stairs))
    loot_self(stairs)
    model(slab, {'parent': 'minecraft:block/slab', 'textures': {'bottom': tex, 'side': tex, 'top': tex}})
    model(slab + '_top', {'parent': 'minecraft:block/slab_top', 'textures': {'bottom': tex, 'side': tex, 'top': tex}})
    state(slab, {'variants': {'type=bottom': {'model': no('block/' + slab)}, 'type=double': {'model': no('block/' + full)},
                              'type=top': {'model': no('block/' + slab + '_top')}}})
    item_def(slab, no('block/' + slab))
    loot_self(slab, slab=True)


def simple_block(id, m, loot=True):
    model(id, m)
    state(id, {'variants': {'': {'model': no('block/' + id)}}})
    item_def(id, no('block/' + id))
    if loot:
        loot_self(id)


# ==================================================================== families
def build_woods():
    for w in WOODS:
        log, slog = w + '_log', 'stripped_' + w + '_log'
        bark, bark_emit = bark_tex(w)
        save_tex(log, bark, bark_emit)
        top = rings_tex(w)
        top_emit = [(x, y, 254) for x, y in [(7, 7), (8, 8), (7, 8), (8, 7)]] if w == 'cinderwood' else None
        save_tex(log + '_top', top, top_emit)
        save_tex(slog, stripped_tex(w))
        save_tex(slog + '_top', rings_tex(w, True))
        save_tex(w + '_planks', planks_tex(w))
        if w == 'glasswillow':
            frames = [leaves_tex(w, f)[0] for f in range(3)]
            for f in frames:  # glassy: the canopy is see-through
                px = f.load()
                for y in range(N):
                    for x in range(N):
                        if px[x, y][3]:
                            px[x, y] = px[x, y][:3] + (215,)
            save_anim(w + '_leaves', frames, [[(x, y, 110) for y in range(N) for x in range(N)]] * 3, 12)
        else:
            lim, lemit = leaves_tex(w)
            save_tex(w + '_leaves', lim, lemit)
        side, end = no('block/' + log), no('block/' + log + '_top')
        if w == 'cinderwood':  # glowing cracks: element model with a full-bright overlay, rotated for x/z
            gside = glow_overlay(log, bark, bark_emit, 200)
            gtop = glow_overlay(log + '_top', top, top_emit, 200)
            m = cube({'up': end, 'down': end, 'north': side, 'south': side, 'west': side, 'east': side},
                     glow={'up': gtop, 'down': gtop, 'north': gside, 'south': gside, 'west': gside, 'east': gside})
            model(log, m)
            state(log, {'variants': {'axis=x': {'model': no('block/' + log), 'x': 90, 'y': 90}, 'axis=y': {'model': no('block/' + log)},
                                     'axis=z': {'model': no('block/' + log), 'x': 90}}})
        else:
            model(log, {'parent': 'minecraft:block/cube_column', 'textures': {'end': end, 'side': side}})
            model(log + '_horizontal', {'parent': 'minecraft:block/cube_column_horizontal', 'textures': {'end': end, 'side': side}})
            state(log, {'variants': {'axis=x': {'model': no('block/' + log + '_horizontal'), 'x': 90, 'y': 90},
                                     'axis=y': {'model': no('block/' + log)}, 'axis=z': {'model': no('block/' + log + '_horizontal'), 'x': 90}}})
        s_side, s_end = no('block/' + slog), no('block/' + slog + '_top')
        model(slog, {'parent': 'minecraft:block/cube_column', 'textures': {'end': s_end, 'side': s_side}})
        model(slog + '_horizontal', {'parent': 'minecraft:block/cube_column_horizontal', 'textures': {'end': s_end, 'side': s_side}})
        state(slog, {'variants': {'axis=x': {'model': no('block/' + slog + '_horizontal'), 'x': 90, 'y': 90},
                                  'axis=y': {'model': no('block/' + slog)}, 'axis=z': {'model': no('block/' + slog + '_horizontal'), 'x': 90}}})
        for i in (log, slog):
            item_def(i, no('block/' + i))
            loot_self(i)
        planks = w + '_planks'
        simple_block(planks, {'parent': 'minecraft:block/cube_all', 'textures': {'all': no('block/' + planks)}})
        leaves = w + '_leaves'
        lt = no('block/' + leaves)
        if w == 'glasswillow':
            m = cube(lt, render='minecraft:translucent', emission=9, cull=False)
            m['elements'][0]['faces'] = {f: {'texture': '#f_' + f, 'cullface': f} for f in FACES}
        else:
            m = {'parent': 'minecraft:block/leaves', 'render_type': 'minecraft:cutout_mipped', 'textures': {'all': lt}}
        simple_block(leaves, m, loot=False)
        loot_leaves(leaves)
        stairs_and_slab(w + '_stairs', w + '_slab', planks, no('block/' + planks))
        recipe(planks, ['#noctis:' + w + '_logs'], 4)
        recipe(w + '_stairs', [no(planks)] * 6, 4)
        recipe(w + '_slab', [no(planks)] * 3, 6)
        itag('noctis:' + w + '_logs', log, slog)
        for t in ('logs_that_burn',):
            btag('minecraft:' + t, log, slog)
            itag('minecraft:' + t, log, slog)
        btag('minecraft:planks', planks)
        itag('minecraft:planks', planks)
        btag('minecraft:leaves', leaves)
        itag('minecraft:leaves', leaves)
        btag('minecraft:wooden_stairs', w + '_stairs')
        itag('minecraft:wooden_stairs', w + '_stairs')
        btag('minecraft:wooden_slabs', w + '_slab')
        itag('minecraft:wooden_slabs', w + '_slab')
        btag('minecraft:mineable/axe', log, slog, planks, w + '_stairs', w + '_slab')
        btag('minecraft:mineable/hoe', leaves)
        btag('minecraft:completes_find_tree_tutorial', log)
        itag('minecraft:completes_find_tree_tutorial', log)
        name(log)
        name(slog)
        name(planks)
        name(leaves)
        name(w + '_stairs')
        name(w + '_slab')
        BLOCK_IDS.extend([log, slog, planks, leaves, w + '_stairs', w + '_slab'])


GLOW_STONES = {'veinrock', 'cinderslate', 'hollowstone'}


def build_stones():
    for s in STONES:
        im, emit = stone_tex(s)
        save_tex(s, im, emit, smooth=230 if s in ('mirrorstone', 'spirestone') else None)
        bim, bemit = bricks_tex(s, im)
        save_tex(s + '_bricks', bim, bemit, smooth=230 if s in ('mirrorstone', 'spirestone') else None)
        t = no('block/' + s)
        glow = glow_overlay(s, im, emit, 150) if s in GLOW_STONES and emit else None
        simple_block(s, cube(t, glow=glow) if glow else {'parent': 'minecraft:block/cube_all', 'textures': {'all': t}})
        bricks = s + '_bricks'
        simple_block(bricks, {'parent': 'minecraft:block/cube_all', 'textures': {'all': no('block/' + bricks)}})
        stairs_and_slab(s + '_brick_stairs', s + '_brick_slab', bricks, no('block/' + bricks))
        recipe(bricks, [no(s)] * 4, 4)
        recipe(s + '_brick_stairs', [no(bricks)] * 6, 4)
        recipe(s + '_brick_slab', [no(bricks)] * 3, 6)
        btag('minecraft:mineable/pickaxe', s, bricks, s + '_brick_stairs', s + '_brick_slab')
        btag('minecraft:stairs', s + '_brick_stairs')
        itag('minecraft:stairs', s + '_brick_stairs')
        btag('minecraft:slabs', s + '_brick_slab')
        itag('minecraft:slabs', s + '_brick_slab')
        itag('minecraft:stone_crafting_materials', s)
        itag('minecraft:stone_tool_materials', s)
        base = 'Bloodcoral' if s == 'bloodcoral_rock' else title(s)
        name(s)
        name(bricks, base + ' Bricks')
        name(s + '_brick_stairs', base + ' Brick Stairs')
        name(s + '_brick_slab', base + ' Brick Slab')
        BLOCK_IDS.extend([s, bricks, s + '_brick_stairs', s + '_brick_slab'])


def build_sprites():
    for p in PLANTS:
        rows, legend = PLANT_ART[p]
        im = sprite(rows, legend)
        emit = sprite_emit(p, rows, legend) or None
        save_tex(p, im, emit)
        t = no('block/' + p)
        glow = glow_overlay(p, im, emit, 150) if emit else None
        simple_block(p, cross(t, glow))
        flat_item(p, t)
        btag('minecraft:replaceable_by_trees', p)
        btag('minecraft:sword_efficient', p)
        name(p)
        BLOCK_IDS.append(p)
    for v in VINES:
        t = no('block/' + v)
        if v == 'blood_vine':  # the bulbs pulse
            fr = [vine_tex(v, f, 8) for f in range(8)]
            save_anim(v, [f[0] for f in fr], [f[1] for f in fr], 4)
            gl = Image.new('RGBA', (N, N * 8))
            ge = []
            for i, (im, emit) in enumerate(fr):
                for x, y, e in emit:
                    if e >= 150:
                        gl.putpixel((x, y + i * N), im.getpixel((x, y)))
                        ge.append((x, y + i * N, e))
            save_tex(v + '_glow', gl, ge, 4)
            glow = no('block/' + v + '_glow')
        else:
            im, emit = vine_tex(v)
            save_tex(v, im, emit or None)
            glow = glow_overlay(v, im, emit, 120) if emit else None
        simple_block(v, cross(t, glow), loot=False)
        loot_shears(v)
        flat_item(v, t)
        btag('minecraft:climbable', v)
        btag('minecraft:replaceable_by_trees', v)
        btag('minecraft:mineable/hoe', v)
        name(v)
        BLOCK_IDS.append(v)
    for s in SPIKES:
        im, emit = spike_tex(s)
        save_tex(s, im, emit or None, smooth=220 if s.startswith(('ice', 'obsidian')) else None)
        t = no('block/' + s)
        glow = glow_overlay(s, im, emit, 150) if emit else None
        simple_block(s, cross(t, glow))
        flat_item(s, t)
        btag('minecraft:mineable/pickaxe', s)
        name(s)
        BLOCK_IDS.append(s)
    for c in CRYSTALS:
        t = no('block/' + c)
        if c == 'vein_crystal':
            fr = [crystal_tex(c, f, 10) for f in range(10)]
            save_anim(c, [f[0] for f in fr], [f[1] for f in fr], 3, smooth=235)
        else:
            im, emit = crystal_tex(c)
            save_tex(c, im, emit, smooth=235)
        model(c, cross(t, emission=15))
        state(c, {'variants': {
            'facing=down': {'model': no('block/' + c), 'x': 180}, 'facing=east': {'model': no('block/' + c), 'x': 90, 'y': 90},
            'facing=north': {'model': no('block/' + c), 'x': 90}, 'facing=south': {'model': no('block/' + c), 'x': 90, 'y': 180},
            'facing=up': {'model': no('block/' + c)}, 'facing=west': {'model': no('block/' + c), 'x': 90, 'y': 270}}})
        flat_item(c, t)
        loot_crystal(c)
        btag('minecraft:mineable/pickaxe', c)
        name(c)
        BLOCK_IDS.append(c)


def build_ores_lights():
    for ore, item in zip(ORES, ORE_ITEMS):
        im, emit = ore_tex(ore)
        save_tex(ore, im, emit)
        simple_block(ore, {'parent': 'minecraft:block/cube_all', 'textures': {'all': no('block/' + ore)}}, loot=False)
        loot_ore(ore, item)
        btag('minecraft:mineable/pickaxe', ore)
        btag('minecraft:needs_iron_tool', ore)
        name(ore)
        BLOCK_IDS.append(ore)
        ramp = R['hemo'] if item == 'hemolite' else R['umbral']
        art = HEMOLITE_ITEM if item == 'hemolite' else UMBRAL_ITEM
        sprite_im = grid_draw(art, ramp)
        save_tex(item, sprite_im, kind='item')
        flat_item(item, no('item/' + item))
        name(item, kind='item')
    for l in LIGHTS:
        t = no('block/' + l)
        if l == 'spiritwisp_block':
            fr = [light_tex(l, f, 12) for f in range(12)]
            save_anim(l, [f[0] for f in fr], [f[1] for f in fr], 3)
        else:
            im, emit = light_tex(l)
            save_tex(l, im, emit)
        simple_block(l, cube(t, emission=15))
        tool = 'pickaxe' if l == 'ember_coal_block' else 'hoe'
        btag('minecraft:mineable/' + tool, l) if l != 'spiritwisp_block' else None
        name(l)
        BLOCK_IDS.append(l)


def build_gate():
    im, emit = profane_obsidian_tex()
    save_tex('profane_obsidian', im, emit, smooth=245)
    simple_block('profane_obsidian', cube(no('block/profane_obsidian'), glow=glow_overlay('profane_obsidian', im, emit, 200)))
    btag('minecraft:mineable/pickaxe', 'profane_obsidian')
    btag('minecraft:needs_diamond_tool', 'profane_obsidian')
    btag('minecraft:dragon_immune', 'profane_obsidian')
    btag('minecraft:wither_immune', 'profane_obsidian')
    name('profane_obsidian', 'Profane Obsidian')
    # Blood Brazier: four legs, an iron bowl with corner prongs, glowing blood coals and a crimson flame
    save_tex('blood_brazier_iron', brazier_iron_tex(), smooth=150, f0=230)
    fr = [brazier_coals_tex(f, 8) for f in range(8)]
    save_anim('blood_brazier_coals', [f[0] for f in fr], [f[1] for f in fr], 4)
    ff, fe = blood_fire_frames(16)
    save_anim('blood_fire', ff, fe, 2)
    iron, coals, fire = '#iron', '#coals', '#fire'
    els = []
    for x, z in [(2, 2), (12, 2), (2, 12), (12, 12)]:
        els.append({'from': [x, 0, z], 'to': [x + 2, 7, z + 2], 'faces': {f: {'texture': iron, 'uv': [x, 9, x + 2, 16]} for f in ('north', 'south', 'west', 'east')} | {'down': {'texture': iron, 'uv': [0, 0, 2, 2], 'cullface': 'down'}}})
    els.append({'from': [3, 4, 3], 'to': [13, 5, 13], 'faces': {f: {'texture': iron, 'uv': [3, 6, 13, 7]} for f in ('north', 'south', 'west', 'east')} | {'up': {'texture': iron, 'uv': [3, 3, 13, 13]}, 'down': {'texture': iron, 'uv': [3, 3, 13, 13]}}})
    els.append({'from': [1, 7, 1], 'to': [15, 11, 15], 'faces': {f: {'texture': iron, 'uv': [1, 0, 15, 4]} for f in ('north', 'south', 'west', 'east')} | {'down': {'texture': iron, 'uv': [1, 1, 15, 15]}, 'up': {'texture': iron, 'uv': [1, 1, 15, 15]}}})
    els.append({'from': [2, 11, 2], 'to': [14, 11.5, 14], 'light_emission': 15, 'faces': {'up': {'texture': coals, 'uv': [2, 2, 14, 14]}}})
    for x, z in [(1, 1), (14, 1), (1, 14), (14, 14)]:
        els.append({'from': [x, 11, z], 'to': [x + 1, 14, z + 1], 'faces': {f: {'texture': iron, 'uv': [x, 0, x + 1, 3]} for f in ('north', 'south', 'west', 'east', 'up')}})
    for f, t, faces in [([1.5, 11, 8], [14.5, 24, 8], ('north', 'south')), ([8, 11, 1.5], [8, 24, 14.5], ('west', 'east'))]:
        els.append({'from': f, 'to': t, 'rotation': {'origin': [8, 8, 8], 'axis': 'y', 'angle': 45, 'rescale': True}, 'shade': False,
                    'light_emission': 15, 'faces': {x: {'texture': fire, 'uv': [0, 0, 16, 16]} for x in faces}})
    simple_block('blood_brazier', {'parent': 'minecraft:block/block', 'render_type': 'minecraft:cutout', 'ambientocclusion': False,
                                   'textures': {'particle': no('block/blood_brazier_iron'), 'iron': no('block/blood_brazier_iron'),
                                                'coals': no('block/blood_brazier_coals'), 'fire': no('block/blood_fire')}, 'elements': els})
    btag('minecraft:mineable/pickaxe', 'blood_brazier')
    name('blood_brazier', 'Blood Brazier')
    # Crimson Gate: vanilla nether_portal shape, translucent and full-bright
    pf, pe = portal_frames(32)
    save_anim('gehena_portal', pf, pe, 2)
    for k, (f, t, faces) in {'ns': ([0, 0, 6], [16, 16, 10], ('north', 'south')), 'ew': ([6, 0, 0], [10, 16, 16], ('east', 'west'))}.items():
        model('gehena_portal_' + k, {'render_type': 'minecraft:translucent', 'ambientocclusion': False,
                                     'textures': {'particle': no('block/gehena_portal'), 'portal': no('block/gehena_portal')},
                                     'elements': [{'from': f, 'to': t, 'shade': False, 'light_emission': 15,
                                                   'faces': {x: {'uv': [0, 0, 16, 16], 'texture': '#portal'} for x in faces}}]})
    state('gehena_portal', {'variants': {'axis=x': {'model': no('block/gehena_portal_ns')}, 'axis=z': {'model': no('block/gehena_portal_ew')}}})
    name('gehena_portal', 'Crimson Gate')
    BLOCK_IDS.extend(['profane_obsidian', 'blood_brazier'])


def build_recipes():
    """Ingredients are checked against the vanilla item list and this mod's item definitions."""
    recipe('profane_obsidian', ['obsidian', 'noctis:blood_vial', 'noctis:blood_vial', '#noctis:profane_catalysts'], 1)
    itag('noctis:profane_catalysts', 'hemolite', 'ichor')
    recipe('blood_brazier', ['iron_bars', 'iron_bars', 'netherrack', 'noctis:blood_vial', 'noctis:bloodstone', 'noctis:hemolite'], 1, 'decorations')
    recipe('thornglow_bulb', ['noctis:thorn_bramble', 'noctis:thorn_bramble', 'noctis:hemolite', 'glowstone_dust'], 1)
    recipe('lantern_fungus', ['noctis:gravecap', 'noctis:gravecap', 'noctis:pale_crystal', 'bone_meal'], 1)
    recipe('frost_lamp_shroom', ['noctis:frost_lichen', 'noctis:frost_lichen', 'noctis:rime_crystal', 'snowball'], 1)
    recipe('ember_coal_block', ['coal', 'coal', 'coal', 'coal', 'noctis:ember_bloom', 'noctis:ember_crystal'], 1)
    recipe('spiritwisp_block', ['noctis:ghostroot', 'noctis:ghostroot', 'noctis:umbral_quartz', 'glass'], 1)
    # hemolite and umbral quartz also temper the masonry of their caves
    recipe('veinrock_bricks', ['noctis:veinrock'] * 8 + ['noctis:hemolite'], 12, file='veinrock_bricks_from_hemolite')
    recipe('spirestone_bricks', ['noctis:spirestone'] * 8 + ['noctis:umbral_quartz'], 12, file='spirestone_bricks_from_umbral_quartz')
    recipe('blood_stalactite', ['noctis:hemolite', 'pointed_dripstone'], 1, 'decorations')
    recipe('obsidian_stalactite', ['noctis:umbral_quartz', 'pointed_dripstone'], 1, 'decorations')
    recipe('void_crystal', ['noctis:umbral_quartz', 'noctis:umbral_quartz', 'amethyst_shard'], 1, 'decorations')
    recipe('vein_crystal', ['noctis:hemolite', 'noctis:hemolite', 'amethyst_shard'], 1, 'decorations')


def vanilla_items():
    import zipfile
    if not JAR.exists():
        return None
    with zipfile.ZipFile(JAR) as z:
        return {n.rsplit('/', 1)[1][:-5] for n in z.namelist() if n.startswith('assets/minecraft/items/') and n.endswith('.json')}


def write_all():
    build_woods()
    build_stones()
    build_sprites()
    build_ores_lights()
    build_gate()
    build_recipes()
    known = vanilla_items()
    ours = {p.stem for p in (A / 'items').glob('*.json')}
    for k, r in RECIPES.items():
        for i in r['ingredients']:
            if i.startswith('#'):
                continue
            ns, path = i.split(':')
            assert (path in known if ns == 'minecraft' and known else path in ours), (k, i)
        put(D / 'recipe' / (k + '.json'), r)
    merge_tags('block', {t: v for t, v in BTAGS.items()})
    merge_tags('item', {t: v for t, v in ITAGS.items()})
    for l in ('en_us', 'pt_br'):
        p = A / 'lang' / (l + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        added = {k: v for k, v in LANG.items() if k not in d}
        if added:
            d.update(added)
            p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


# ==================================================================== review (only with --review)
HOUSE_NAMES = {'court_of_thorns': 'Court of Thorns', 'pale_dynasty': 'Pale Dynasty', 'cinder_pact': 'Cinder Pact',
               'ashen_pack': 'Ashen Pack', 'penitent_order': 'Penitent Order'}


def kit_stone(s):
    return [s, s + '_bricks', s + '_brick_stairs', s + '_brick_slab']


def kit_wood(w):
    return [w + '_log', 'stripped_' + w + '_log', w + '_planks', w + '_leaves', w + '_stairs', w + '_slab']


# biome -> (house, blocks shown first in that biome, trees); tools/gehena_world.py places them
BIOME_KIT = [
    ('thornlands', 'court_of_thorns', kit_stone('rosestone') + kit_wood('thornwood') + ['thorn_bramble', 'crimson_fern', 'thornglow_bulb', 'hemolite_ore', 'hemolite'], ['thornwood']),
    ('weeping_grove', 'court_of_thorns', kit_stone('gravemire') + kit_wood('mournwood') + ['mourning_lily', 'gravecap', 'grave_moss', 'lantern_fungus'], ['mournwood_giant', 'mournwood']),
    ('sanguine_sea', 'court_of_thorns', kit_stone('bloodcoral_rock') + ['veinkelp_tuft'], []),
    ('vein_caverns', 'court_of_thorns', kit_stone('veinrock') + ['blood_vine', 'blood_stalactite', 'vein_crystal'], []),
    ('ivory_wastes', 'pale_dynasty', kit_stone('ivorite') + kit_wood('bonewood') + ['bone_reed', 'pale_thistle', 'spiritwisp_block'], ['bonewood']),
    ('hollow_deeps', 'pale_dynasty', kit_stone('hollowstone') + ['ghostroot', 'pale_crystal', 'bone_stalactite', 'umbral_quartz_ore', 'umbral_quartz'], []),
    ('mirror_lakes', 'pale_dynasty', kit_stone('mirrorstone') + kit_wood('glasswillow') + ['mirror_lotus'], ['glasswillow']),
    ('ember_fen', 'cinder_pact', kit_stone('cinderslate') + kit_wood('cinderwood') + ['ember_bloom', 'ash_fern', 'ember_coal_block', 'ember_crystal'], ['cinderwood']),
    ('obsidian_spires', 'cinder_pact', kit_stone('spirestone') + ['spire_thorn', 'obsidian_stalactite', 'void_crystal'], []),
    ('glacier_of_sorrow', 'ashen_pack', kit_stone('rimeslate') + kit_wood('frostpine') + ['frost_lichen', 'frost_lamp_shroom'], ['frostpine', 'frostpine_giant']),
    ('frozen_catacombs', 'ashen_pack', kit_stone('catacomb_slate') + ['rime_icicle_vine', 'ice_stalactite', 'rime_crystal'], []),
    ('salt_of_ashes', 'penitent_order', kit_stone('saltstone') + ['salt_crust_flower'], []),
    ('penitent_dunes', 'penitent_order', kit_stone('dunesandstone') + kit_wood('dunecypress') + ['penitent_sage', 'dune_candle'], ['dunecypress']),
]

VANILLA_PEER = {  # kind of texture -> closest vanilla texture, for side-by-side review
    'log': 'oak_log', 'log_top': 'oak_log_top', 'stripped': 'stripped_oak_log', 'planks': 'oak_planks', 'leaves': 'spruce_leaves',
    'stone': 'stone', 'bricks': 'stone_bricks', 'plant': 'poppy', 'fern': 'fern', 'vine': 'weeping_vines_plant',
    'spike': 'pointed_dripstone_down_tip', 'crystal': 'amethyst_cluster', 'ore': 'deepslate_iron_ore', 'light': 'shroomlight',
    'crying_obsidian': 'crying_obsidian', 'iron_block': 'iron_block', 'magma': 'magma', 'nether_portal': 'nether_portal',
}


def _vanilla_tex(name):
    import io
    import zipfile
    with zipfile.ZipFile(JAR) as z:
        im = Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/block/{name}.png'))).convert('RGBA')
    return im.crop((0, 0, 16, 16))


def _tex(name, kind='block'):
    return Image.open(TEX / kind / (name + '.png')).convert('RGBA').crop((0, 0, 16, 16))


def _tile(im, n=3):
    out = Image.new('RGBA', (16 * n, 16 * n))
    for i in range(n):
        for j in range(n):
            out.paste(im, (i * 16, j * 16))
    return out


def review_textures(out_dir):
    """One page per family: each texture at 8x beside its vanilla peer, then tiled 3x3 at 2x and at
    1x (ours above vanilla) to judge seams and readability at a distance."""
    fams = {
        'stones': [(s, 'stone') for s in STONES] + [(s + '_bricks', 'bricks') for s in STONES],
        'woods': [(n, k) for w in WOODS for n, k in [(w + '_log', 'log'), (w + '_log_top', 'log_top'), ('stripped_' + w + '_log', 'stripped'),
                                                      (w + '_planks', 'planks'), (w + '_leaves', 'leaves')]],
        'sprites': [(p, 'fern' if 'fern' in p else 'plant') for p in PLANTS] + [(v, 'vine') for v in VINES] + [(s, 'spike') for s in SPIKES]
                   + [(c, 'crystal') for c in CRYSTALS],
        'ores_lights_gate': [(o, 'ore') for o in ORES] + [(l, 'light') for l in LIGHTS] + [('profane_obsidian', 'crying_obsidian'),
                             ('blood_brazier_iron', 'iron_block'), ('blood_brazier_coals', 'magma'), ('gehena_portal', 'nether_portal')],
    }
    for fam, items in fams.items():
        row_h = 8 * 16 + 18
        W = 430
        out = Image.new('RGBA', (W * 2, ((len(items) + 1) // 2) * row_h + 8), (139, 139, 139, 255))
        d = ImageDraw.Draw(out)
        for i, (name, peer) in enumerate(items):
            x0, y0 = (i % 2) * W, (i // 2) * row_h
            im = _tex(name)
            van = _vanilla_tex(VANILLA_PEER[peer])
            out.alpha_composite(im.resize((128, 128), Image.NEAREST), (x0 + 4, y0 + 4))
            out.alpha_composite(van.resize((128, 128), Image.NEAREST), (x0 + 136, y0 + 4))
            out.alpha_composite(_tile(im).resize((96, 96), Image.NEAREST), (x0 + 270, y0 + 4))
            out.alpha_composite(_tile(im), (x0 + 370, y0 + 4))
            out.alpha_composite(_tile(van), (x0 + 370, y0 + 56))
            d.text((x0 + 4, y0 + 134), f'{name}  |  vanilla {VANILLA_PEER[peer]}', fill=(20, 20, 20))
        out.save(out_dir / f'textures-{fam}.png')


def _decor():
    import decor
    return decor


def block_preview(id, size=96):
    dec = _decor()
    if not (A / 'models/block' / (id + '.json')).exists():
        return Image.new('RGBA', (size, size))
    parts = [dec.Part(no('block/' + id), y=180 if id.endswith('_stairs') else 0)]
    return dec.render(parts, size=size, zoom=.62 if id == 'blood_brazier' else .9)


def flat_preview(id, size=96):
    p = TEX / 'item' / (id + '.png')
    return Image.open(p).convert('RGBA').crop((0, 0, 16, 16)).resize((size * 2 // 3, size * 2 // 3), Image.NEAREST)


# ----- isometric compositor (same camera as decor.render), for trees and the gate scene
EL, AZ = math.radians(30), math.radians(45)
DIR = (math.cos(EL) * math.sin(AZ), -math.sin(EL), math.cos(EL) * math.cos(AZ))
RIGHT = (-math.cos(AZ), 0, math.sin(AZ))
UP = (math.sin(EL) * math.sin(AZ), math.cos(EL), math.sin(EL) * math.cos(AZ))


def compose(blocks, sprite_size=40, zoom=.7, bg=None, pad=20):
    """blocks: {(x, y, z): (model ref, x_rot, y_rot)}. Each distinct model is ray-cast once by the
    decor renderer, then the sprites are composited far-to-near."""
    dec = _decor()
    scale = 28.0 / sprite_size / zoom
    cache = {}
    placed = []
    for (x, y, z), key in blocks.items():
        if key not in cache:
            ref, rx, ry = key
            cache[key] = dec.render([dec.Part(ref, x=rx, y=ry)], size=sprite_size, zoom=zoom)
        sx = 16 * (x * RIGHT[0] + z * RIGHT[2]) / scale
        sy = -16 * (x * UP[0] + y * UP[1] + z * UP[2]) / scale
        depth = x * DIR[0] + y * DIR[1] + z * DIR[2]
        placed.append((depth, sx, sy, cache[key]))
    if not placed:
        return Image.new('RGBA', (8, 8))
    xs = [p[1] for p in placed]
    ys = [p[2] for p in placed]
    w = int(max(xs) - min(xs)) + sprite_size + 2 * pad
    h = int(max(ys) - min(ys)) + sprite_size + 2 * pad
    out = Image.new('RGBA', (w, h), bg or (0, 0, 0, 0))
    for depth, sx, sy, im in sorted(placed, key=lambda p: -p[0]):
        out.alpha_composite(im, (int(sx - min(xs)) + pad, int(sy - min(ys)) + pad))
    return out


# ----- tree growth, emulated from the configured_feature JSON that tools/gehena_world.py writes
def _sample(v, rnd):
    if isinstance(v, int):
        return v
    t = v.get('type', 'minecraft:uniform')
    if t.endswith('weighted_list'):
        tot = sum(e['weight'] for e in v['distribution'])
        k = rnd.uniform(0, tot)
        for e in v['distribution']:
            k -= e['weight']
            if k <= 0:
                return _sample(e['data'], rnd)
        return _sample(v['distribution'][-1]['data'], rnd)
    if 'min_inclusive' in v:
        return rnd.randint(v['min_inclusive'], v['max_inclusive'])
    return int(v.get('value', 0))


HORIZ = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def grow(cfg, seed):
    """Approximate the vanilla trunk and foliage placers and the attached_to_leaves decorator."""
    rnd = random.Random(seed)
    tp, fp = cfg['trunk_placer'], cfg['foliage_placer']
    kind, fkind = tp['type'].split(':')[1], fp['type'].split(':')[1]
    H = tp['base_height'] + rnd.randint(0, tp['height_rand_a']) + rnd.randint(0, tp['height_rand_b'])
    logs, leaves, hung = {}, set(), {}
    att = []

    def log(x, y, z, axis='y'):
        logs[(x, y, z)] = axis
    if kind == 'straight_trunk_placer':
        for y in range(H):
            log(0, y, 0)
        att.append(((0, H, 0), 0, False))
    elif kind == 'giant_trunk_placer':
        for y in range(H):
            for dx in (0, 1):
                for dz in (0, 1):
                    log(dx, y, dz)
        att.append(((0, H, 0), 0, True))
    elif kind == 'forking_trunk_placer':
        lean = rnd.choice(HORIZ)
        lean_h = H - rnd.randint(0, 3) - 1
        steps = 3 - rnd.randint(0, 2)
        tx = tz = 0
        for y in range(H):
            if y >= lean_h and steps > 0:
                tx, tz, steps = tx + lean[0], tz + lean[1], steps - 1
            log(tx, y, tz)
        att.append(((tx, H, tz), 1, False))
        br = rnd.choice(HORIZ)
        if br != lean:
            tx = tz = 0
            pos = lean_h - rnd.randint(0, 1) - 1
            ey = None
            for _ in range(1 + rnd.randint(0, 2)):
                if pos >= 1:
                    tx, tz = tx + br[0], tz + br[1]
                    log(tx, pos, tz)
                    ey = pos + 1
                pos += 1
            if ey:
                att.append(((tx, ey, tz), 0, False))
    elif kind == 'dark_oak_trunk_placer':
        lean = rnd.choice(HORIZ)
        lean_h = H - rnd.randint(0, 3)
        steps = 2 - rnd.randint(0, 2)
        tx = tz = 0
        for y in range(H):
            if y >= lean_h and steps > 0:
                tx, tz, steps = tx + lean[0], tz + lean[1], steps - 1
            for dx in (0, 1):
                for dz in (0, 1):
                    log(tx + dx, y, tz + dz)
        ey = H - 1
        att.append(((tx, ey, tz), 0, True))
        for ox in range(-1, 3):
            for oz in range(-1, 3):
                if (ox < 0 or ox > 1 or oz < 0 or oz > 1) and rnd.randint(0, 2) == 0:
                    for by in range(rnd.randint(0, 2) + 2):
                        log(ox, ey - by - 1, oz)
                    att.append(((ox, ey, oz), 0, False))
    elif kind == 'bending_trunk_placer':
        d = rnd.choice(HORIZ)
        x = z = y = 0
        for i in range(H):
            if i + 1 >= H - 1 + rnd.randint(0, 1):
                x, z = x + d[0], z + d[1]
            log(x, y, z)
            if i >= tp['min_height_for_leaves']:
                att.append(((x, y, z), 0, False))
            y += 1
        for i in range(_sample(tp['bend_length'], rnd) + 1):
            log(x, y, z)
            att.append(((x, y, z), 0, False))
            x, z = x + d[0], z + d[1]
    elif kind == 'cherry_trunk_placer':
        s0 = tp['branch_start_offset_from_top']
        first = max(0, H - 1 + rnd.randint(s0['min_inclusive'], s0['max_inclusive']))
        second = max(0, H - 1 + rnd.randint(s0['min_inclusive'], s0['max_inclusive'] - 1))
        if second >= first:
            second += 1
        n = _sample(tp['branch_count'], rnd)
        trunk_h = H if n == 3 else (max(first, second) + 1 if n >= 2 else first + 1)
        for y in range(trunk_h):
            log(0, y, 0)
        if n == 3:
            att.append(((0, trunk_h, 0), 0, False))
        d = rnd.choice(HORIZ)
        for dirn, off in [(d, first), ((-d[0], -d[1]), second)][:2 if n >= 2 else 1]:
            end_off = H - 1 + _sample(tp['branch_end_offset_from_top'], rnd)
            away = off < trunk_h - 1 or end_off < off
            dist = _sample(tp['branch_horizontal_length'], rnd) + (1 if away else 0)
            end = (dirn[0] * dist, end_off, dirn[1] * dist)
            p = [0, off, 0]
            for _ in range(2 if away else 1):
                p[0] += dirn[0]
                p[2] += dirn[1]
                log(*p, axis='x' if dirn[0] else 'z')
            while True:
                dd = abs(end[0] - p[0]) + abs(end[1] - p[1]) + abs(end[2] - p[2])
                if dd == 0:
                    att.append(((end[0], end[1] + 1, end[2]), 0, False))
                    break
                if rnd.random() < abs(end[1] - p[1]) / dd:
                    p[1] += 1 if end[1] > p[1] else -1
                    log(*p)
                else:
                    p[0] += dirn[0]
                    p[2] += dirn[1]
                    log(*p, axis='x' if dirn[0] else 'z')

    radius = _sample(fp['radius'], rnd)
    offset = _sample(fp['offset'], rnd)
    fh = {'blob_foliage_placer': lambda: _sample(fp['height'], rnd), 'pine_foliage_placer': lambda: _sample(fp['height'], rnd),
          'cherry_foliage_placer': lambda: _sample(fp['height'], rnd),
          'spruce_foliage_placer': lambda: max(4, H - _sample(fp['trunk_height'], rnd)),
          'random_spread_foliage_placer': lambda: _sample(fp['foliage_height'], rnd),
          'mega_pine_foliage_placer': lambda: _sample(fp['crown_height'], rnd), 'dark_oak_foliage_placer': lambda: 4}.get(fkind, lambda: 0)()

    def row(cx, cy, cz, r, y, double, skip):
        for dx in range(-r, r + 1 + (1 if double else 0)):
            for dz in range(-r, r + 1 + (1 if double else 0)):
                ax = abs(dx if not double or dx <= 0 else dx - 1)
                az = abs(dz if not double or dz <= 0 else dz - 1)
                if skip(ax, y, az, r):
                    continue
                pos = (cx + dx, cy + y, cz + dz)
                if pos not in logs:
                    leaves.add(pos)
    for (cx, cy, cz), ro, double in att:
        if fkind == 'acacia_foliage_placer':
            cy += offset
            sk = lambda ax, y, az, r: ((ax > 1 or az > 1) and ax != 0 and az != 0) if y == 0 else (ax == r and az == r and r > 0)
            row(cx, cy, cz, radius + ro, -1 - fh, double, sk)
            row(cx, cy, cz, radius - 1, -fh, double, sk)
            row(cx, cy, cz, radius + ro - 1, 0, double, sk)
        elif fkind == 'dark_oak_foliage_placer':
            cy += offset
            sk = lambda ax, y, az, r: (ax == r and az == r) if (y == -1 and not double) else (ax + az > r * 2 - 2 if y == 1 else False)
            if double:
                row(cx, cy, cz, radius + 2, -1, True, sk)
                row(cx, cy, cz, radius + 3, 0, True, lambda ax, y, az, r: ax == r and az == r)
                row(cx, cy, cz, radius + 2, 1, True, sk)
                if rnd.random() < .5:
                    row(cx, cy, cz, radius, 2, True, sk)
            else:
                row(cx, cy, cz, radius + 2, -1, False, sk)
                row(cx, cy, cz, radius + 1, 0, False, sk)
        elif fkind == 'cherry_foliage_placer':
            cy += offset
            cr = radius + ro - 1
            ch = fp['corner_hole_chance']

            def sk(ax, y, az, r):
                if y == -1 and (ax == r or az == r) and rnd.random() < fp['wide_bottom_layer_hole_chance']:
                    return True
                corner = ax == r and az == r
                return (corner or (ax + az > r * 2 - 2 and rnd.random() < ch)) if r > 2 else (corner and rnd.random() < ch)
            row(cx, cy, cz, cr - 2, fh - 3, False, sk)
            row(cx, cy, cz, cr - 1, fh - 4, False, sk)
            for y in range(fh - 5, -1, -1):
                row(cx, cy, cz, cr, y, False, sk)
            for r, y in ((cr, -1), (cr - 1, -2)):
                before = set(leaves)
                row(cx, cy, cz, r, y, False, sk)
                for (lx, ly, lz) in sorted(leaves - before):
                    if (abs(lx - cx) == r or abs(lz - cz) == r) and rnd.random() < fp['hanging_leaves_chance']:
                        leaves.add((lx, ly - 1, lz))
                        if rnd.random() < fp['hanging_leaves_extension_chance']:
                            leaves.add((lx, ly - 2, lz))
        elif fkind == 'random_spread_foliage_placer':
            for _ in range(fp['leaf_placement_attempts']):
                pos = (cx + rnd.randrange(radius) - rnd.randrange(radius), cy + rnd.randrange(fh) - rnd.randrange(fh),
                       cz + rnd.randrange(radius) - rnd.randrange(radius))
                if pos not in logs:
                    leaves.add(pos)
        elif fkind == 'spruce_foliage_placer':
            cur, mx, mn = rnd.randint(0, 1), 1, 0
            for yo in range(offset, -fh - 1, -1):
                row(cx, cy, cz, cur, yo, double, lambda ax, y, az, r: ax == r and az == r and r > 0)
                if cur >= mx:
                    cur, mn, mx = mn, 1, min(mx + 1, radius + ro)
                else:
                    cur += 1
        elif fkind == 'pine_foliage_placer':
            cur = 0
            for yo in range(offset, offset - fh - 1, -1):
                row(cx, cy, cz, cur, yo, double, lambda ax, y, az, r: ax == r and az == r and r > 0)
                if cur >= 1 and yo == offset - fh + 1:
                    cur -= 1
                elif cur < radius + ro:
                    cur += 1
        elif fkind == 'mega_pine_foliage_placer':
            prev = 0
            for yy in range(cy - fh + offset, cy + offset + 1):
                dy = cy - yy
                r = radius + ro + math.floor(dy / fh * 3.5)
                cur = (prev + 1) if (dy > 0 and r == prev and (yy & 1) == 0) else r
                row(cx, yy, cz, cur, 0, double, lambda ax, y, az, r: ax + az >= 7 or ax * ax + az * az > r * r)
                prev = cur
        elif fkind == 'blob_foliage_placer':
            for y in range(offset, offset - fh - 1, -1):
                r = max(radius + ro - 1 - y // 2, 0)
                row(cx, cy, cz, r, y, double, lambda ax, yy, az, rr: ax == rr and az == rr and (rnd.random() < .5 or yy == 0))
    for dec in cfg['decorators']:
        if dec['type'] != 'minecraft:attached_to_leaves':
            continue
        block = dec['block_provider']['state']['Name']
        for (x, y, z) in sorted(leaves):
            below = (x, y - 1, z)
            if below in leaves or below in logs or below in hung:
                continue
            if rnd.random() < dec['probability']:
                hung[below] = block
    return logs, leaves, hung


GROUND = {'thornwood': 'noctis:block/rosestone', 'mournwood': 'noctis:block/gravemire', 'bonewood': 'noctis:block/ivorite',
          'glasswillow': 'noctis:block/mirrorstone', 'cinderwood': 'noctis:block/cinderslate', 'frostpine': 'minecraft:block/snow_block',
          'dunecypress': 'minecraft:block/sand'}


def tree_scene(feature, seed, extra_strands=None):
    cfg = json.loads((D / 'worldgen/configured_feature/gehena' / (feature + '.json')).read_text())['config']
    logs, leaves, hung = grow(cfg, seed)
    wood = cfg['trunk_provider']['state']['Name'].split(':')[1]
    leaf = cfg['foliage_provider']['state']['Name']
    blocks = {}
    horizontal = (A / 'models/block' / (wood + '_horizontal.json')).exists()
    for p, axis in logs.items():
        if axis == 'y':
            blocks[p] = (no('block/' + wood), 0, 0)
        else:
            blocks[p] = (no('block/' + wood + ('_horizontal' if horizontal else '')), 90, 90 if axis == 'x' else 0)
    for p in leaves:
        blocks[p] = (leaf.replace('noctis:', 'noctis:block/'), 0, 0)
    rnd = random.Random(seed * 7)
    if extra_strands:  # the biome's curtain feature hangs longer strands under the same canopy
        for (x, y, z) in sorted(leaves):
            if (x, y - 1, z) not in leaves and (x, y - 1, z) not in logs and rnd.random() < .18:
                for i in range(1, rnd.randint(2, 5)):
                    hung[(x, y - i, z)] = extra_strands
    for p, b in hung.items():
        if p not in blocks and p[1] >= 0:
            blocks[p] = (b.replace('noctis:', 'noctis:block/'), 0, 0)
    for x in range(-4, 6):
        for z in range(-4, 6):
            blocks[(x, -1, z)] = (GROUND[wood.replace('_log', '')], 0, 0)
    return compose(blocks, sprite_size=28, zoom=.7)


TREES = [('thornwood', None), ('mournwood_giant', 'noctis:grave_moss'), ('mournwood', 'noctis:grave_moss'), ('bonewood', None),
         ('glasswillow', 'noctis:ghostroot'), ('cinderwood', None), ('frostpine', None), ('frostpine_giant', None), ('dunecypress', None)]


def review_trees(out_dir):
    renders = []
    for f, strands in TREES:
        for seed in (1, 2):
            renders.append((f, tree_scene(f, seed, strands)))
    cols = 4
    cw = max(r.width for _, r in renders) + 10
    ch = max(r.height for _, r in renders) + 24
    out = Image.new('RGBA', (cols * cw, ((len(renders) + cols - 1) // cols) * ch), (96, 104, 120, 255))
    d = ImageDraw.Draw(out)
    for i, (f, r) in enumerate(renders):
        x0, y0 = (i % cols) * cw, (i // cols) * ch
        out.alpha_composite(r, (x0 + (cw - r.width) // 2, y0 + ch - 20 - r.height))
        d.text((x0 + 6, y0 + 4), f, fill=(255, 255, 255))
    out.save(out_dir / 'trees.png')
    return dict(renders)


def label(d, xy, text, fill=(232, 224, 214)):
    d.text(xy, text, fill=fill)


def gallery_flora(path, trees):
    size, cell, cols = 76, 92, 14
    W = cols * cell + 420
    out = Image.new('RGBA', (W, 4000), (30, 26, 34, 255))
    d = ImageDraw.Draw(out)
    label(d, (12, 12), 'Gehena flora, stone and growths (Noctis 0.3): every block in 3D, grouped by biome, banner in the colour of the '
          'ruling house. Right: trees grown from their configured features.', (255, 220, 170))
    y = 40
    for biome, house, ids, tree_ids in BIOME_KIT:
        col = HOUSES[house]['dominant']
        d.rectangle([8, y, W - 8, y + 22], fill=rgb(col)[:3])
        label(d, (16, y + 5), f'{biome.replace("_", " ").title()}   -   {HOUSE_NAMES[house]}', (255, 255, 255) if house != 'penitent_order' else (30, 20, 10))
        y += 28
        for i, id in enumerate(ids):
            x0, y0 = 10 + (i % cols) * cell, y + (i // cols) * (cell + 12)
            d.rectangle([x0, y0, x0 + size - 1, y0 + size - 1], fill=(78, 72, 84, 255), outline=rgb(col)[:3])
            if id in ORE_ITEMS or id in PLANTS + VINES + SPIKES + CRYSTALS:  # cross models: show the inventory sprite
                im = flat_preview(id, size) if id in ORE_ITEMS else _tex(id).resize((64, 64), Image.NEAREST)
                out.alpha_composite(im, (x0 + (size - im.width) // 2, y0 + (size - im.height) // 2))
            else:
                out.alpha_composite(block_preview(id, size), (x0, y0))
            label(d, (x0, y0 + size + 1), id[:15])
        hh = ((len(ids) + cols - 1) // cols) * (cell + 12)
        tx = 10 + cols * cell + 4
        for t in tree_ids:
            im = trees[t]
            limit = max(hh, 180)
            if im.height > limit:
                k = limit / im.height
                im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
            out.alpha_composite(im, (tx, y))
            label(d, (tx, y + im.height - 10), t, (255, 255, 255))
            tx += im.width + 6
            hh = max(hh, im.height)
        y += hh + 6
    out = out.crop((0, 0, W, y + 6))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def gallery_gate(path):
    frame = (no('block/profane_obsidian'), 0, 0)
    portal = (no('block/gehena_portal_ns'), 0, 0)
    blocks = {}
    for x in range(-2, 2):  # 4 x 5 frame around a 2 x 3 opening, standing along x
        for y in range(0, 5):
            blocks[(x, y, 0)] = frame if (x in (-2, 1) or y in (0, 4)) else portal
    blocks[(-4, 0, 0)] = (no('block/blood_brazier'), 0, 0)
    blocks[(3, 0, 0)] = (no('block/blood_brazier'), 0, 0)
    for x in range(-5, 5):
        for z in range(-3, 4):
            blocks[(x, -1, z)] = ('noctis:block/veinrock_bricks', 0, 0)
    scene = compose(blocks, sprite_size=64, zoom=.62, pad=30)
    pf = Image.open(TEX / 'block/gehena_portal.png').convert('RGBA')
    ff = Image.open(TEX / 'block/blood_fire.png').convert('RGBA')
    nf, nfire = pf.height // 16, ff.height // 16
    W = max(scene.width + 200, 16 * 68 + 30)
    out = Image.new('RGBA', (W, scene.height + 500), (28, 20, 26, 255))
    d = ImageDraw.Draw(out)
    label(d, (12, 10), 'The Crimson Gate (Noctis 0.3): Profane Obsidian frame, Crimson Gate portal, Blood Braziers', (255, 200, 190))
    out.alpha_composite(scene, (12, 30))
    x = scene.width + 30
    for i, id in enumerate(['profane_obsidian', 'blood_brazier']):
        out.alpha_composite(block_preview(id, 128), (x, 40 + i * 150))
        label(d, (x, 40 + i * 150 + 130), id)
    y = scene.height + 46
    label(d, (12, y), f'gehena_portal animation: {nf} frames, frametime 2, interpolated', (255, 200, 190))
    y += 16
    for i in range(nf):
        fr = pf.crop((0, i * 16, 16, i * 16 + 16)).resize((64, 64), Image.NEAREST)
        bg = Image.new('RGBA', (64, 64), (60, 60, 60, 255))
        bg.alpha_composite(fr)
        out.alpha_composite(bg, (12 + (i % 16) * 68, y + (i // 16) * 70))
    y += ((nf + 15) // 16) * 70 + 8
    label(d, (12, y), f'blood_fire animation: {nfire} frames', (255, 200, 190))
    y += 16
    for i in range(nfire):
        fr = ff.crop((0, i * 16, 16, i * 16 + 16)).resize((48, 48), Image.NEAREST)
        bg = Image.new('RGBA', (48, 48), (60, 60, 60, 255))
        bg.alpha_composite(fr)
        out.alpha_composite(bg, (12 + i * 52, y))
    out = out.crop((0, 0, W, y + 60))
    out.save(path)


def review(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    review_textures(out_dir)
    trees = review_trees(out_dir)
    gallery_flora(ROOT / 'docs/gallery/gehena-flora-0.3.png', trees)
    gallery_gate(ROOT / 'docs/gallery/gehena-gate-0.3.png')


def main():
    write_all()
    if '--review' in sys.argv:
        review(sys.argv[sys.argv.index('--review') + 1])
    print(f'flora ok: {len(BLOCK_IDS)} blocks with items, {len(RECIPES)} recipes, {len(SPEC)} emissive maps')


if __name__ == '__main__':
    main()
