"""Ten boss-signature props, one unique object per boss, each with its own fixed palette baked into the texture.

    python tools/boss_props.py            writes rigs/fx_<name>.json, textures/entity/fx_<name>.png and fx_<name>_glow.png
    python tools/boss_props.py --sheet P  also renders the review sheet (8x props, 1x row against vanilla sprites) to P

feather (Hollow Seraph), thorn (Countess Maren), icicle (Hrodulf), sunblade (Grandmaster Aldric), tendril (The Gorged One),
fang (Fenrath), stake (Witchfinder Kael), geyser (Vharn), rift (Nyx), axe (Jarl Bjarnulf).

Same rig/texture/glow format as tools/fx_props.py: one 256x256 sheet of shelf-packed cuboid unwraps, a glow twin that
renders fullbright, rotation-only bones and an `idle` loop. Rig space: x/z in pixels, `up` is the height above the feet
(the JSON stores y pointing down from the feet line at y=24). Flat shapes are painted as shaded sprites and extruded into
two to four thin layers, so they keep a volume from every side while the game turns them.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx_props import A, hexc  # noqa: E402

NAMES = ['feather', 'thorn', 'icicle', 'sunblade', 'tendril', 'fang', 'stake', 'geyser', 'rift', 'axe']


def ramp(*hx): return [hexc(h) for h in hx]


def hsh(a, b, seed=0):
    n = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.


def blot(i, j, s, seed=0): return hsh(i // s, j // s, seed) * 2 - 1


def clampi(v, n): return max(0, min(n - 1, int(math.floor(v + .5))))


# ---------------------------------------------------------------------------------------------------------------- masks
class Mk:
    """Anti-aliased-then-thresholded shape canvas: draw with float coordinates, get a crisp pixel mask."""

    def __init__(s, w, h, ss=6):
        s.w, s.h, s.ss = w, h, ss
        s.im = Image.new('L', (w * ss, h * ss), 0)
        s.d = ImageDraw.Draw(s.im)

    def P(s, pts): return [(x * s.ss, y * s.ss) for x, y in pts]

    def poly(s, pts, v=255):
        s.d.polygon(s.P(pts), fill=v)
        return s

    def erase(s, pts): return s.poly(pts, 0)

    def circle(s, cx, cy, r, v=255):
        s.d.ellipse([(cx - r) * s.ss, (cy - r) * s.ss, (cx + r) * s.ss, (cy + r) * s.ss], fill=v)
        return s

    def ellipse(s, cx, cy, rx, ry, v=255):
        s.d.ellipse([(cx - rx) * s.ss, (cy - ry) * s.ss, (cx + rx) * s.ss, (cy + ry) * s.ss], fill=v)
        return s

    def line(s, pts, w=1., v=255):
        s.d.line(s.P(pts), fill=v, width=max(1, int(w * s.ss)), joint='curve')
        return s

    def mask(s):
        a = np.asarray(s.im.resize((s.w, s.h), Image.BOX), float)
        return a >= 127.5


def erode(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def dist_in(m):
    """Chamfer distance of every set pixel to the nearest unset one (1 on the border)."""
    d = np.zeros(m.shape, int)
    cur, k = m.copy(), 1
    while cur.any():
        d[cur] = k
        cur = erode(cur)
        k += 1
    return d


def blur(a):
    p = np.pad(a, 1, mode='edge')
    out = np.zeros_like(a, float)
    for dy in range(3):
        for dx in range(3): out += p[dy:dy + a.shape[0], dx:dx + a.shape[1]]
    return out / 9


def line_px(x0, y0, x1, y1):
    pts = []
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy
    return pts


# ---------------------------------------------------------------------------------------------------------------- sprites
class Spr:
    """A shaded 2D sprite built from layers; each layer is inflated (rounded volume) and lit from the upper left."""

    def __init__(s, w, h):
        s.w, s.h = w, h
        s.rgb = np.zeros((h, w, 3), np.uint8)
        s.a = np.zeros((h, w), bool)
        s.g = np.zeros((h, w), float)
        s.lv = {}

    def layer(s, mask, rp, R=3, vgrad=0., lo=.3, hi=1., bias=0., outline=True, ol=None, adj=None, glow=None, flat=False,
              light=(-.55, -.7, .5), k=1.6):
        mask = mask & np.ones((s.h, s.w), bool)
        d = dist_in(mask)
        n = len(rp)
        if flat:
            lum = np.full(mask.shape, .62)
        else:
            hgt = np.minimum(d, R) / R
            hgt = blur(blur(hgt))
            gy, gx = np.gradient(hgt)
            nz = 1.0 / np.sqrt(1 + (k * gx) ** 2 + (k * gy) ** 2)
            nx, ny = -k * gx * nz, -k * gy * nz
            Lx, Ly, Lz = light
            nl = math.sqrt(Lx * Lx + Ly * Ly + Lz * Lz)
            lum = (nx * Lx + ny * Ly + nz * Lz) / nl
        yy = (np.arange(s.h)[:, None] / max(1, s.h - 1)) * np.ones((1, s.w))
        lum = lum + vgrad * (.5 - yy)
        lvl = (lum - lo) / (hi - lo) * (n - 1) + bias
        if adj is not None: lvl = lvl + adj
        idx = np.clip(np.floor(lvl + .5), 1 if outline else 0, n - 1).astype(int)
        for y in range(s.h):
            for x in range(s.w):
                if not mask[y, x]: continue
                if outline and d[y, x] == 1: c = ol if ol is not None else rp[0]
                else: c = rp[idx[y, x]]
                s.rgb[y, x] = c
                s.a[y, x] = True
                s.g[y, x] = 0.
        if glow is not None:
            gm = glow & mask
            s.g[gm] = 1.
            s.lv.setdefault('glow', np.zeros(mask.shape, bool))
        return s

    def paint(s, pts, col, g=0.):
        for x, y in pts:
            if 0 <= x < s.w and 0 <= y < s.h and s.a[y, x]:
                s.rgb[y, x] = col
                s.g[y, x] = g
        return s

    def paint_any(s, pts, col, g=0.):
        for x, y in pts:
            if 0 <= x < s.w and 0 <= y < s.h:
                s.rgb[y, x] = col
                s.a[y, x] = True
                s.g[y, x] = g
        return s


def lvl_from(rp, fn):
    return fn


# ---------------------------------------------------------------------------------------------------------------- boxes
GLOW_GAIN = .62   # the glow layer is added on top of the lit texture, so it carries a fraction of the colour
FACE_LV = dict(top=1.0, front=.2, left=.5, right=-.3, back=-.5, bottom=-1.1)


class Mat:
    """Cuboid face painter: face-dependent tone, a beveled edge, an optional deterministic detail and optional glow."""

    def __init__(s, rp, mid=None, detail=None, glow=0., vgrad=.6, bevel=True, face=FACE_LV, glow_fn=None, flat=False):
        s.rp, s.mid = rp, (len(rp) // 2 if mid is None else mid)
        s.detail, s.glow, s.vgrad, s.bevel, s.face, s.glow_fn, s.flat = detail, glow, vgrad, bevel, face, glow_fn, flat

    def __call__(s, face, i, j, W, H):
        n = len(s.rp)
        lv = s.mid + (0 if s.flat else s.face[face])
        if face in ('left', 'front', 'right', 'back') and H > 1: lv += (.5 - j / (H - 1)) * s.vgrad
        if s.detail:
            dv = s.detail(face, i, j, W, H)
            if isinstance(dv, tuple): return dv
            lv += dv
        if s.bevel and W > 2 and H > 2:
            top = j == 0
            bot = j == H - 1
            lft = i == 0
            rgt = i == W - 1
            if face in ('top', 'front', 'left'):
                if top or lft: lv += .7
                if bot or rgt: lv -= .8
            else:
                if top or lft or bot or rgt: lv -= .8
        g = s.glow_fn(face, i, j, W, H) if s.glow_fn else s.glow
        return s.rp[clampi(lv, n)], g


def fixed(rgb, g=0.):
    return lambda face, i, j, W, H: (rgb, g)


# ---------------------------------------------------------------------------------------------------------------- texture
class Tex:
    def __init__(s):
        s.img = np.zeros((256, 256, 4), np.uint8)
        s.glow = np.zeros((256, 256, 4), np.uint8)
        s.x = s.y = s.row = 0

    def alloc(s, w, h, d):
        W, H = 2 * (w + d), h + d
        if s.x + W > 256: s.x, s.y, s.row = 0, s.y + s.row, 0
        if s.y + H > 256: raise RuntimeError('texture sheet full')
        u, v = s.x, s.y
        s.x += W
        s.row = max(s.row, H)
        return u, v

    def put(s, x, y, rgb, g=0.):
        s.img[y, x] = (*rgb, 255)
        if g > 0: s.glow[y, x] = (*(int(c * GLOW_GAIN) for c in rgb), int(255 * min(1, g)))

    def solid(s, w, h, d, fn):
        u, v = s.alloc(w, h, d)
        faces = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'left': (u, v + d, d, h), 'front': (u + d, v + d, w, h),
                 'right': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}
        for name, (x, y, fw, fh) in faces.items():
            for j in range(fh):
                for i in range(fw):
                    r = fn(name, i, j, fw, fh)
                    if r is None: continue
                    rgb, g = r if isinstance(r[0], tuple) else (r, 0.)
                    s.put(x + i, y + j, rgb, g)
        return u, v

    def flat(s, spr):
        """A sprite lying on the ground: a 1-px cuboid whose top face carries it (everything else transparent)."""
        w, d = spr.w, spr.h
        u, v = s.alloc(w, 1, d)
        for j in range(d):
            for i in range(w):
                if spr.a[j, i]: s.put(u + d + i, v + j, tuple(int(x) for x in spr.rgb[j, i]), spr.g[j, i])
        return u, v

    def plate(s, spr, d):
        """A sprite as a thin cuboid: front and back carry it, the rim faces repeat the edge pixels in shadow."""
        w, h = spr.w, spr.h
        u, v = s.alloc(w, h, d)
        dark = lambda c: tuple(int(x * .62) for x in c)
        for j in range(h):
            for i in range(w):
                if spr.a[j, i]:
                    c, g = tuple(int(x) for x in spr.rgb[j, i]), spr.g[j, i]
                    s.put(u + d + i, v + d + j, c, g)
                    s.put(u + 2 * d + w + i, v + d + j, c, g)
            for k in range(d):
                if spr.a[j, 0]: s.put(u + k, v + d + j, dark(tuple(int(x) for x in spr.rgb[j, 0])), spr.g[j, 0])
                if spr.a[j, w - 1]: s.put(u + d + w + k, v + d + j, dark(tuple(int(x) for x in spr.rgb[j, w - 1])), spr.g[j, w - 1])
        for i in range(w):
            for k in range(d):
                if spr.a[0, i]: s.put(u + d + i, v + k, tuple(int(x) for x in spr.rgb[0, i]), spr.g[0, i])
                if spr.a[h - 1, i]: s.put(u + d + w + i, v + k, dark(tuple(int(x) for x in spr.rgb[h - 1, i])), spr.g[h - 1, i])
        return u, v


# ---------------------------------------------------------------------------------------------------------------- rig
class Rig:
    def __init__(s, name):
        s.name = name
        s.t = Tex()
        s.parts = {}
        s.order = []
        s.tracks = []
        s.at = {'root': (0, 24, 0)}

    def bone(s, name, parent='root', at=(0, 0, 0)):
        px, pup, pz = s.at[parent]
        x, up, z = at
        s.at[name] = at
        s.parts[name] = dict(name=name, parent=parent, pivot=[x - px, pup - up, z - pz], boxes=[])
        s.order.append(name)
        return name

    def add(s, bone, u, v, x, up, z, w, h, d):
        bx, bup, bz = s.at[bone]
        s.parts[bone]['boxes'].append([int(u), int(v), round(float(x - bx), 3), round(float(bup - up - h), 3), round(float(z - bz), 3), int(w), int(h), int(d)])

    def box(s, bone, x, up, z, w, h, d, fn):
        """A shaded cuboid whose bottom-front-left corner is (x, up, z) in rig space."""
        u, v = s.t.solid(w, h, d, fn)
        s.add(bone, u, v, x, up, z, w, h, d)

    def column(s, bone, cx, up, cz, w, h, fn, d=None):
        """A notched-corner column (reads round at 16 px): two crossed cuboids sharing one painter."""
        d = w if d is None else d
        if w >= 4 and d >= 4:
            s.box(bone, cx - w / 2, up, cz - (d - 2) / 2, w, h, d - 2, fn)
            s.box(bone, cx - (w - 2) / 2, up, cz - d / 2, w - 2, h, d, fn)
        else:
            s.box(bone, cx - w / 2, up, cz - d / 2, w, h, d, fn)

    def plate(s, bone, spr, cx, up, cz, d=1):
        """Sprite (bottom-left at (cx - w/2, up), z centred on cz) as a thin cuboid."""
        u, v = s.t.plate(spr, d)
        s.add(bone, u, v, cx - spr.w / 2, up, cz - d / 2, spr.w, spr.h, d)

    def flatplate(s, bone, spr, cx, up, cz):
        u, v = s.t.flat(spr)
        s.add(bone, u, v, cx - spr.w / 2, up, cz - spr.h / 2, spr.w, 1, spr.h)

    def slab(s, bone, spr, cx, up, cz, n=3, inset=1):
        """A sprite extruded into n layers; the outer layers are eroded so the edge reads round from the side."""
        for k in range(n):
            e = int(round(abs(k - (n - 1) / 2) * 2 / max(1, n - 1) * inset)) if n > 1 else 0
            if e == 0: layer = spr
            else:
                layer = Spr(spr.w, spr.h)
                m = erode(spr.a, e)
                layer.a, layer.rgb, layer.g = m, spr.rgb, spr.g
            ys, xs = np.nonzero(layer.a)
            if not len(ys): continue
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            sub = Spr(x1 - x0, y1 - y0)
            sub.a, sub.rgb, sub.g = layer.a[y0:y1, x0:x1], layer.rgb[y0:y1, x0:x1], layer.g[y0:y1, x0:x1]
            bx = cx - spr.w / 2 + x0 + sub.w / 2
            by = up + spr.h - y1
            s.plate(bone, sub, bx, by, cz + (k - (n - 1) / 2), 1)

    def motion(s, bone, dur=None, fn=None, base=(0, 0, 0), n=12):
        """Rotation in degrees about the bone's pivot: a constant pose, or base + fn(phase) looped over dur seconds."""
        if fn is None:
            keys = [[0, *base], [1.0, *base]]
            dur = 1.0
        else:
            keys = []
            for k in range(n + 1):
                ph = (k % n) / n
                r = fn(ph)
                keys.append([round(dur * k / n, 4), *(round(base[i] + r[i], 3) for i in range(3))])
        s.tracks.append(dict(bone=bone, clip='idle', duration=float(dur), keys=keys))

    def rig(s): return dict(parts=[s.parts[b] for b in s.order], tracks=s.tracks)

    def textures(s):
        return Image.fromarray(s.t.img, 'RGBA'), Image.fromarray(s.t.glow, 'RGBA')

    def save(s):
        rid = f'fx_{s.name}'
        (A / 'rigs' / f'{rid}.json').write_text(json.dumps(s.rig()))
        im, gl = s.textures()
        im.save(A / 'textures/entity' / f'{rid}.png')
        gl.save(A / 'textures/entity' / f'{rid}_glow.png')


def sway(amp, ax=0, phase=0., turns=1):
    """An idle rotation function: a sine about one axis (0 x, 1 y, 2 z)."""
    def f(p):
        v = [0, 0, 0]
        v[ax] = amp * math.sin((p * turns + phase) * 2 * math.pi)
        return v
    return f


def spin(axis=1, turns=1, sign=1):
    def f(p):
        v = [0, 0, 0]
        v[axis] = sign * 360. * turns * p
        return v
    return f


def combo(*fs):
    def f(p):
        v = [0, 0, 0]
        for g in fs:
            for i, x in enumerate(g(p)): v[i] += x
        return v
    return f


PROPS = {}


def prop(fn):
    PROPS[fn.__name__] = fn
    return fn


# ================================================================================================================ 1 feather
FEATHER_VANE = ramp('1c0f3a', '3a2276', '6444b0', '9578e0', 'c4abf6', 'ece2ff')
FEATHER_GOLD = ramp('4a3412', '8c6a24', 'd2aa44', 'f2d878', 'fff4c4')


def feather_sprite(w, h, quill, split=True, barb=3, rng=0, rimglow=(140, 100, 236), lean=2.4):
    """A spectral feather standing on its quill: asymmetrical vane, barbs, a split, a glowing violet rim and a gold shaft."""
    cx = (w - 1) // 2
    vb = h - quill                       # the vane runs from the tip (row 0) to row vb
    sgn = 1 if rng % 2 == 0 else -1
    xs = [int(round(cx + sgn * lean * (1 - min(1, y / vb)) ** 2)) for y in range(h)]
    vane = np.zeros((h, w), bool)
    q = np.zeros((h, w), int)
    side = np.zeros((h, w), int)
    for y in range(vb):
        t = (y + .5) / vb
        if t < .24: pr = (t / .24) ** .62
        elif t < .66: pr = 1 - .14 * (t - .24) / .42
        else: pr = max(0., .86 - .86 * ((t - .66) / .34) ** 1.2)
        hw = (w / 2. - .6) * pr
        for x in range(w):
            ax = x - xs[y]
            q[y, x] = y + abs(ax)
            side[y, x] = np.sign(ax)
            lim = hw * (1.0 if ax > 0 else .78) + .5
            if abs(ax) <= lim: vane[y, x] = True
    if split:
        for (sd, q0, reach) in ((1, int(vb * .64), 3), (-1, int(vb * .9), 4), (1, int(vb * .98), 3)):
            cut = (q == q0) & (side * sd > 0) & (np.abs(q - np.arange(h)[:, None]) >= reach)
            vane &= ~cut
    sp = Spr(w, h)
    ax_ = np.abs(np.arange(w)[None, :] - np.array(xs)[:, None])
    for y in range(h):
        for x in range(w):
            if not vane[y, x]: continue
            b = (q[y, x] + 0) % barb
            base = 2 if side[y, x] <= 0 else 1
            tone = base + (1 if b == 0 and ax_[y, x] > 1 else 0) + (1 if ax_[y, x] <= 2 else 0)
            sp.rgb[y, x] = FEATHER_VANE[max(1, min(5, tone))]
            sp.a[y, x] = True
    rim = vane & ~erode(vane)
    sp.paint(list(zip(*np.nonzero(rim)[::-1])), rimglow, .9)
    shaft = []
    for y in range(h):
        thick = 2 if y > vb * .45 else 1
        for k in range(thick): shaft.append((xs[y] + k, y, 3 if k == 0 else 2))
    for (x, y, tone) in shaft:
        if 0 <= x < w and y >= 0:
            if y < vb: sp.paint([(x, y)], FEATHER_GOLD[tone], 0.)
            else: sp.paint_any([(x, y)], FEATHER_GOLD[1 + (x == xs[y])], 0.)
    return sp


@prop
def feather():
    r = Rig('feather')
    r.bone('fx', 'root', (0, 0, 0))
    # two vanes crossed at right angles: crisp from the front and still a feather from the side
    for k, (yaw, spr) in enumerate(((0, feather_sprite(15, 32, 6)), (90, feather_sprite(11, 32, 6, rng=1, lean=2.0)))):
        b = r.bone(f'vane{k}', 'fx', (0, 0, 0))
        r.plate(b, spr, 0, 0, 0, 1)
        r.motion(b, 7.0, sway(2.0, 2, k * .5), (-2, yaw, 0))
    # the quill's foot in the ground: a pale gold sheath
    gold = Mat(FEATHER_GOLD, mid=2, detail=lambda f, i, j, W, H: -.6 if i == W // 2 and W > 2 else 0)
    r.box('fx', -2, 0, -2, 4, 3, 4, gold)
    r.box('fx', -1, 3, -1, 2, 4, 2, Mat(FEATHER_GOLD, mid=3))
    for k, (rad, hgt, dur, ph, sz) in enumerate([(12, 7, 6.0, 0, 15), (13, 15, 8.0, .33, 16), (12, 23, 5.0, .66, 14)]):
        o = r.bone(f'orbit{k}', 'fx', (0, hgt, 0))
        r.motion(o, dur, spin(1, 1, 1 if k != 1 else -1), (0, ph * 360, 0))
        f = r.bone(f'small{k}', o, (rad, hgt, 0))
        small = feather_sprite(6, sz, 4, split=False, barb=2, rng=k, lean=1.2)
        r.plate(f, small, rad, hgt - sz / 2, 0, 1)
        r.motion(f, 3.0 + k, sway(10, 2, k * .3), (0, 0, 14 * (1 if k != 1 else -1)))
    return r


def chain(r, parent, name, at, yaw, segs, bends, mat, plane='x', anim=None, dxs=None, tilt=(0, 0)):
    """A curved column made of nested bones: segs are (w, h) pairs, bends the degrees each joint adds (rotation about x,
    or z when plane == 'z'). anim(k, n) -> (dur, fn) for a per-joint idle sway. Returns the bone names."""
    g = r.bone(name + '_g', parent, at)
    r.motion(g, base=(tilt[0], yaw, tilt[1]))
    names, up, prev = [], at[1], g
    for k, ((w, h), bend) in enumerate(zip(segs, bends)):
        b = r.bone(f'{name}_{k}', prev, (at[0], up, at[2]))
        r.column(b, at[0] + (dxs[k] if dxs else 0), up, at[2], w, h, mat(k) if callable(mat) and not isinstance(mat, Mat) else mat)
        base = (bend, 0, 0) if plane == 'x' else (0, 0, bend)
        if anim:
            dur, fn = anim(k, len(segs))
            r.motion(b, dur, fn, base)
        else: r.motion(b, base=base)
        names.append(b)
        up += h
        prev = b
    return names


# ================================================================================================================ 2 thorn
THORN = ramp('180409', '3a0b16', '6a1624', '9c2536', 'cf3d52', 'ff8e9c')
PETAL = ramp('240710', '4c0c1a', '781628', 'a62238', 'd0384e', 'ff7a8c')
SOIL = ramp('140a0c', '2a1418', '45242a', '6a3a3c')


def thorn_mat(i):
    def detail(f, x, y, W, H):
        d = 0
        if f in ('front', 'left') and W > 2 and x == 1 and (y % 5) in (1, 2, 3) and 0 < y < H - 1: d += 1.6     # wet gloss
        if f in ('front', 'right', 'back', 'left') and W >= 4 and x == W // 2 and (y + i) % 4 == 0: d -= .8
        return d
    return Mat(THORN, mid=2, detail=detail, vgrad=.4)


def petal_sprite(w, h, shade=0.):
    m = Mk(w, h).poly([(w * .22, h), (0, h * .45), (w * .12, h * .1), (w * .5, 0), (w * .88, h * .1), (w, h * .45), (w * .78, h)]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.zeros((h, w))
    adj[(xx == w // 2) & (yy > h * .3)] -= .8                               # centre fold
    adj[((xx - w // 2) * 2 + yy) % 6 == 0] -= .45
    adj[((w // 2 - xx) * 2 + yy) % 6 == 0] -= .45
    sp.layer(m, PETAL, R=2, vgrad=-.9, bias=1.3 + shade, adj=adj, lo=.3, hi=.95, ol=PETAL[1])
    sp.paint([(w // 2, 0), (w // 2 - 1, 1), (w // 2 + 1, 1), (w // 2 - 2, 2)], PETAL[5], 0)     # wet highlight on the rim
    return sp


@prop
def thorn():
    r = Rig('thorn')
    r.bone('fx', 'root', (0, 0, 0))
    # churned soil and a pool of blood at the foot
    for (x, z, w, d, h, t) in [(-8, -8, 16, 16, 1, 1), (-6, -5, 12, 11, 2, 2), (-3, -3, 7, 7, 3, 2)]:
        r.box('fx', x, 0, z, w, h, d, Mat(SOIL, mid=t, detail=lambda f, i, j, W, H: blot(i, j, 3, 5) * .7))
    pool = Mat(THORN, mid=2, face={k: 0 for k in FACE_LV}, detail=lambda f, i, j, W, H: 1.4 if (i + j) % 7 == 0 else 0)
    r.box('fx', -5, 3, -5, 10, 1, 10, pool)
    # the central stalk with the bud, then five bursting briars
    main_segs = [(6, 5), (5, 5), (5, 4), (4, 3), (4, 3)]
    names = chain(r, 'fx', 'main', (0, 3, 0), 0, main_segs, [3, -4, 5, -3, 2], thorn_mat(0), anim=lambda k, n: (6.0, sway(1.5 + k * .5, 0, k * .12)))
    top = names[-1]
    bud_up = 3 + sum(h for _, h in main_segs)

    def calyx(f, i, j, W, H):
        d = 0
        if f != 'top' and f != 'bottom':
            if (i + j // 2) % 4 == 0: d -= .9
            if j == 0: d += .6
        if f == 'top' and max(abs(i - W // 2 + .0), abs(j - H // 2)) < W / 4: d -= .9
        return d
    for (w, h, t) in [(8, 3, 2), (7, 3, 3), (5, 3, 4)]:
        up = bud_up + {8: 0, 7: 3, 5: 6}[w]
        r.column(top, 0, up, 0, w, h, Mat(PETAL, mid=t, detail=calyx, vgrad=.3))
    for k in range(4):
        ring = r.bone(f'bud{k}', top, (0, bud_up, 0))
        r.motion(ring, base=(0, 90 * k, 0))
        hing = r.bone(f'petal{k}', ring, (0, bud_up + 2, -4))
        r.plate(hing, petal_sprite(9, 9), 0, bud_up + 2, -4.6, 1)
        r.motion(hing, 5.0, sway(3.5, 0, k * .25), (30, 0, 0))
    claws = [(20, [26, 14, 4, -8, -18, -24], 6), (88, [30, 14, 2, -10, -20], 5), (160, [28, 14, 2, -8, -18, -26], 6),
             (232, [34, 12, -2, -14, -24], 5), (300, [30, 14, 0, -12, -22, -28], 6), (350, [24, 10, -6, -16], 4)]
    for k, (yaw, bends, n) in enumerate(claws):
        widths = [5, 4, 3, 3, 2, 1][6 - n:] if n < 6 else [5, 4, 3, 3, 2, 1]
        widths = widths[:n] if n == 6 else [5, 4, 3, 2, 1][:n]
        chain(r, 'fx', f'claw{k}', (0, 3, 0), yaw, [(w, 4) for w in widths], bends[:n], thorn_mat(k + 1))
    return r


# ================================================================================================================ 3 icicle
ICE = ramp('0a1a30', '16365e', '2c6a9c', '60aedc', 'a8e0f4', 'f0ffff')
FROST = ramp('2a4666', '5886ae', '98c2dc', 'd0eaf6', 'ffffff')


def faceted(w, h, outline, facets, rp, ol, ridge=True, extra=None):
    """A flat-shaded crystal sprite: an outline polygon, facet polygons with fixed ramp tones, ridge lines where they meet."""
    out = Mk(w, h).poly(outline).mask()
    tone = np.full((h, w), -1)
    for pts, t in facets:
        m = Mk(w, h).poly(pts).mask() & out
        tone[m] = t
    tone[out & (tone < 0)] = 2
    if extra: tone = extra(tone, out)
    sp = Spr(w, h)
    n = len(rp)
    for y in range(h):
        for x in range(w):
            if not out[y, x]: continue
            t = tone[y, x]
            if ridge and x + 1 < w and out[y, x + 1] and tone[y, x + 1] < t and tone[y, x + 1] >= 0 and t - tone[y, x + 1] <= 2: t = min(n - 1, t + 1)
            sp.rgb[y, x] = rp[max(0, min(n - 1, t))]
            sp.a[y, x] = True
    edge = out & ~erode(out)
    for y, x in zip(*np.nonzero(edge)):
        sp.rgb[y, x] = ol
    return sp


def crystal_sprite(w, h, seed=0, core=True, lean=0, jag=1):
    tx = w * .5 + lean
    sl, sr = w * .2 + jag * .6, w * .8 - jag * .4
    outline = [(w * .12, h), (0, h * .6), (sl, h * (.3 - .04 * jag)), (tx - 1.2, h * .08), (tx, 0), (tx + 1.5, h * .1), (sr, h * .2), (w * .9, h * .42), (w, h * .62), (w * .88, h)]
    a, b = w * .38, w * .66
    facets = [([(tx, 0), (sl, h * .3), (0, h * .6), (w * .12, h), (a, h)], 4),
              ([(tx, 0), (a, h), (b, h)], 3),
              ([(tx, 0), (b, h), (w * .88, h), (w, h * .62), (w * .9, h * .42), (sr, h * .2)], 2),
              ([(tx, 0), (a + 1, h), (b - 1, h)], 3)]

    def extra(tone, out):
        if core:
            cm = Mk(w, h).line([(tx, h * .18), (tx - 1.5, h * .38), (tx + .5, h * .55), (tx - 1, h * .76), (tx + .4, h)], 2.2).mask() & out
            tone[cm] = 1
            hl = Mk(w, h).line([(tx - 1.8, h * .2), (tx - 3, h * .4), (tx - .9, h * .55), (tx - 2.3, h * .76), (tx - 1, h)], 1.1).mask() & out & ~cm
            tone[hl] = 5
        return tone
    return faceted(w, h, outline, facets, ICE, ICE[1], extra=extra)


def tuft_stub(r, parent, name, at, yaw, h, bend, ph=0.):
    chain(r, parent, name, at, yaw, [(3, max(2, h // 2 + 1)), (2, max(2, h // 2)), (1, 2)][: 3 if h > 3 else 2], [bend, -bend // 2, 4], Mat(FROST, mid=3, detail=lambda f, i, j, W, H: .6 if (i + j) % 2 else -.2),
          anim=lambda k, n: (3.0 + ph, sway(2.5 + k * 2, 0, ph + k * .1)))


@prop
def icicle():
    r = Rig('icicle')
    r.bone('fx', 'root', (0, 0, 0))
    snow = Mat(FROST, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 3) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-9, -9, 18, 18, 1), (-7, -6, 14, 12, 2), (-5, -3, 10, 8, 3)]:
        r.box('fx', x, 0, z, w, h, d, snow)
    spec = [  # name, x, z, yaw, w, h, tilt, lean, seed
        ('big', 1, 0, 25, 14, 30, (-4, 5), 1.5, 1),
        ('mid', -6, 3, 105, 11, 21, (8, -9), -1, 2),
        ('small', 6, 4, 200, 9, 14, (-11, 8), 1, 3),
        ('chip', -2, -7, 300, 7, 10, (14, 4), 0, 4),
    ]
    for k, (nm, x, z, yaw, w, h, tilt, lean, seed) in enumerate(spec):
        spr = crystal_sprite(w, h, seed, core=k < 3, lean=lean, jag=1 + k % 2)
        g = r.bone(nm, 'fx', (x, 2, z))
        r.motion(g, base=(tilt[0], yaw, tilt[1]))
        for q in range(2):
            b = r.bone(f'{nm}{q}', g, (x, 2, z))
            r.motion(b, base=(0, 90 * q, 0))
            r.slab(b, spr, x, 2, z, n=3)
    for k in range(11):
        a = k * 360 / 11 + 7
        rad = 8.2 + (k % 2) * .8
        x, z = math.sin(math.radians(a)) * rad, -math.cos(math.radians(a)) * rad
        tuft_stub(r, 'fx', f'tuft{k}', (x, 1, z), a, 4 + (k % 3) * 2, 24 + (k % 3) * 6, k * .13)
    # motes of ice drifting up through the cold
    mote = Mat(FROST, mid=4, face={f: 0 for f in FACE_LV}, glow=.8, bevel=False, detail=lambda f, i, j, W, H: .5 if (i + j) % 2 else -.3)
    for k, (rad, up, dur, sz) in enumerate([(11, 12, 7.0, 2), (13, 20, 9.0, 2), (10, 28, 6.0, 1), (12, 6, 8.0, 1), (9, 24, 10.0, 2)]):
        orb = r.bone(f'mote{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, combo(spin(1, 1, 1 if k % 2 else -1), sway(8, 0, k * .2)), (0, k * 70, 0))
        sub = r.bone(f'moteb{k}', orb, (rad, up, 0))
        r.motion(sub, 3.0 + k * .5, combo(sway(40, 2, k * .13), sway(40, 0, k * .29)))
        r.box(sub, rad - sz / 2, up - sz / 2, -sz / 2, sz, sz, sz, mote)
    return r


# ================================================================================================================ 4 sunblade
SUN = ramp('2e1a06', '6c4410', 'b8801c', 'e8b83c', 'ffe27c', 'fffbe2')
ROCK = ramp('141218', '2c2832', '48424e', '6e6672', '9a9098')


def sun_sprite(n=12, R=7):
    """A sun disc: white-hot core, a gold ring and long and short rays, all luminous."""
    S = R * 2 + 1
    c = R
    sp = Spr(S, S)
    yy, xx = np.mgrid[0:S, 0:S]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    ray = np.zeros((S, S), bool)
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / n * 0
        L = R if k % 2 == 0 else R * .72
        for t in np.linspace(0, L, 60):
            wid = (1 - t / L) * 1.05 + .25
            px_, py_ = c + math.cos(a) * t, c + math.sin(a) * t
            ray |= (np.hypot(xx - px_, yy - py_) < wid) & (rr > R * .42)
    disc = rr <= R * .55
    core = rr <= R * .32
    sp.layer(ray, SUN, flat=True, bias=1.9, ol=SUN[1], glow=ray)
    sp.layer(disc, SUN, R=2, bias=1.5, lo=.3, hi=.95, ol=SUN[2], glow=disc)
    sp.layer(core, SUN, flat=True, bias=3.3, outline=False, glow=core)
    return sp


def blade_sprite(w, h):
    tip_w = w - 2
    outline = [(0, 0), (w, 0), (w - .6, h * .4), (w / 2 + tip_w / 2 - .6, h)]
    outline = [(0, 0), (w, 0), (w - .5, h * .5), (w - 1.6, h), (1.6, h), (.5, h * .5)]
    mid = w / 2
    facets = [([(0, 0), (mid - .6, 0), (mid - .6, h), (1.6, h), (.5, h * .5)], 4),
              ([(mid + .6, 0), (w, 0), (w - .5, h * .5), (w - 1.6, h), (mid + .6, h)], 3),
              ([(mid - .6, 0), (mid + .6, 0), (mid + .6, h), (mid - .6, h)], 5)]
    sp = faceted(w, h, outline, facets, SUN, SUN[2], ridge=False)
    sp.g[sp.a] = 0
    for y in range(h):
        for x in range(w):
            if sp.a[y, x] and (tuple(sp.rgb[y, x]) == SUN[5] or y > h * .5 and x < w and (x == int(mid) - 1 or x == int(mid))):
                sp.g[y, x] = 1.
    # light flowing up the edges
    for y in range(0, h, 3): sp.paint([(1, y), (w - 2, y + 1)], SUN[5], .8)
    return sp


@prop
def sunblade():
    r = Rig('sunblade')
    r.bone('fx', 'root', (0, 0, 0))
    rock_detail = lambda f, i, j, W, H: blot(i, j, 3, 9) * .8
    crack = lambda f, i, j, W, H: 1. if f in ('top', 'front', 'left', 'right') and (i * 3 + j * 2) % 9 == 0 else 0
    rock = Mat(ROCK, mid=2, detail=rock_detail, glow_fn=crack)
    for k, (x, z, w, d, h, tilt) in enumerate([(-10, -6, 6, 6, 4, (8, 10)), (4, -10, 6, 7, 3, (-10, -6)), (5, 2, 7, 6, 4, (6, -12)),
                                              (-11, 2, 6, 7, 3, (-8, 8)), (-4, 6, 6, 5, 2, (10, 4)), (-5, -5, 10, 10, 1, (0, 0))]):
        b = r.bone(f'rock{k}', 'fx', (x + w / 2, 0, z + d / 2))
        r.motion(b, base=(tilt[0], k * 40, tilt[1]))
        r.box(b, x, 0, z, w, h, d, rock)
    r.slab('fx', blade_sprite(8, 17), 0, 1, 0, n=3)
    # the cross-guard: a long bar, raised quillons and a boss with a gem
    gold = Mat(SUN, mid=3, detail=lambda f, i, j, W, H: -.5 if f in ('front', 'back') and j == H - 1 else 0, vgrad=.5)
    r.box('fx', -9, 18, -2, 18, 2, 4, gold)
    r.box('fx', -10, 19, -1.5, 3, 3, 3, gold)
    r.box('fx', 7, 19, -1.5, 3, 3, 3, gold)
    r.box('fx', -8, 17, -1.5, 2, 1, 3, gold)
    r.box('fx', 6, 17, -1.5, 2, 1, 3, gold)
    gem = lambda f, i, j, W, H: (SUN[5], 1.) if f in ('front', 'back') and 1 <= i < W - 1 and 1 <= j < H - 1 else gold(f, i, j, W, H)
    r.box('fx', -2.5, 17.5, -2.5, 5, 4, 5, gem)
    # grip and pommel
    wrap = Mat(SUN, mid=1, detail=lambda f, i, j, W, H: 1.4 if j % 2 == 0 and f != 'top' else 0)
    r.box('fx', -1.5, 21.5, -1.5, 3, 4, 3, wrap)
    # the sun disc, two crossed so it reads from every side, turning slowly
    sun = sun_sprite(12, 6)
    for k in range(2):
        grp = r.bone(f'sungrp{k}', 'fx', (0, 30, 0))
        r.motion(grp, base=(0, 90 * k, 0))
        disc = r.bone(f'sun{k}', grp, (0, 30, 0))
        r.plate(disc, sun, 0, 30 - sun.h / 2, 0, 1)
        r.motion(disc, 10.0, spin(2, 1, 1 if k == 0 else -1))
    r.box('fx', -2, 25, -2, 4, 2, 4, gold)
    # thin rays of light beside the blade, shimmering
    for k, (x, z, h) in enumerate([(-7.5, 2, 15), (7.5, -2, 17), (-9.5, -2, 9), (9.5, 2, 10), (-4, -5, 7), (4, 5, 8)]):
        ray = Mat(SUN, mid=4, face={f: 0 for f in FACE_LV}, glow=1., bevel=False,
                  detail=lambda f, i, j, W, H: 1.3 * (1 - j / max(1, H - 1)) - .4)
        b = r.bone(f'ray{k}', 'fx', (x, 1, z))
        r.box(b, x - .5, 1, z - .5, 1, h, 1, ray)
        r.motion(b, 3.0 + k * .4, sway(4, 2, k * .17))
    return r


# ================================================================================================================ 5 tendril
FLESH = ramp('2a1014', '5c2a32', '8c4a50', 'b8706a', 'dc9c88', 'f6d2bc')
VEIN = (74, 34, 84)
BILE = (226, 238, 70)


def flesh_mat(k, eyes=False):
    k = int(k)
    def detail(f, i, j, W, H):
        if eyes and f in ('front', 'back') and W >= 6:
            cy = H // 2
            for ex in ((1, 4) if W < 8 else (1, W - 4)):
                if ex <= i < ex + 3 and cy - 1 <= j <= cy + 1:
                    lx, ly = i - ex, j - cy + 1
                    if lx == 1 and ly == 1: return BILE, 1.
                    if (lx, ly) in ((0, 0), (2, 0), (0, 2), (2, 2)): return FLESH[1], 0.
                    return (26, 8, 12), 0.
        d = 0.
        v = (i * 5 + (j // 3) * 7 + k * 3) % 11
        if f in ('front', 'back', 'left', 'right') and W > 3 and v == 0 and 0 < j < H - 1: return VEIN, 0.
        if f in ('front', 'left') and i == 1 and (j + k) % 4 == 1 and W > 3: d += 1.7     # wet gloss
        d += blot(i + k * 5, j, 4, 11 + k) * .55
        if j == H - 1 and f in ('front', 'right', 'back', 'left'): d -= .7                # the seam between segments
        return d
    return Mat(FLESH, mid=2, detail=detail, vgrad=.4)


def maw_top(G, ox, oz, d):
    """The painter of one piece of the round maw disc (a G x G grid): throat, a ring of gums, lips."""
    def top(f, i, j, W, H):
        c = (G - 1) / 2.
        gx, gz = ox + i, oz + (H - 1 - j)
        rr = math.hypot(gx - c, gz - c)
        if rr < G * .2: return (30, 5, 10), 0.
        if rr < G * .31: return ((120, 26, 40) if (gx + gz) % 3 else (84, 16, 30)), 0.
        if rr < G * .4: return ((236, 226, 190) if int(math.atan2(gz - c, gx - c) / (math.pi / 6) + 12) % 2 == 0 else (128, 64, 58)), 0.
        return FLESH[4 if rr < G * .46 else 3], 0.
    return top


@prop
def tendril():
    r = Rig('tendril')
    r.bone('fx', 'root', (0, 0, 0))
    mound = Mat(FLESH, mid=1, detail=lambda f, i, j, W, H: blot(i, j, 3, 4) * .9, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-9, -8, 18, 16, 1), (-7, -6, 14, 12, 2), (-5, -4, 10, 8, 3)]:
        r.box('fx', x, 0, z, w, h, d, mound)
    for (x, z, s_) in [(-9, 3, 4), (6, -7, 3), (5, 5, 3), (-8, -6, 3)]:
        r.box('fx', x, 1, z, s_, s_, s_, flesh_mat(x))
    segs = [(8, 5), (7, 5), (6, 5), (5, 4), (5, 4), (4, 4)]
    bends = [8, -14, 14, -12, 14, 34]
    names = chain(r, 'fx', 'stalk', (0, 3, 0), 0, segs, bends, lambda k: flesh_mat(k),
                  anim=lambda k, n: (5.0, combo(sway(3.0 + k * .8, 0, k * .09), sway(3.4 + k * .8, 2, .25 + k * .09))))
    up = 3 + sum(h for _, h in segs)
    head = names[-1]
    # a swollen brow on the stalk holding two bile-yellow eyes, front and back
    brow = names[2]
    bu = 3 + 5 + 5 + 5 - 2
    for zz, face in ((-4, 'front'), (2, 'back')):
        def eye(f, i, j, W, H, face=face):
            if f == face and 1 <= j <= 2:
                if i in (1, 6): return BILE, 1.
                if i in (2, 5): return (24, 6, 10), 0.
            if f == face and (j == 0 or j == 3) and i in (1, 2, 5, 6): return FLESH[0], 0.
            return flesh_mat(5).detail(f, i, j, W, H)
        r.box(brow, -4, bu, zz, 8, 4, 2, Mat(FLESH, mid=3, detail=eye, vgrad=.3))
    for (b, x, upx, z) in [(names[1], 3, 9, 1), (names[3], -4, 18, -2)]:
        r.box(b, x, upx, z, 3, 3, 3, flesh_mat(x + 3))
    # the lamprey maw: a swollen, round lip disc, a throat, and rings of teeth
    neck = Mat(FLESH, mid=3, detail=flesh_mat(2).detail, vgrad=.2)
    r.column(head, 0, up, 0, 5, 2, neck)
    for (x, z, w, d) in [(-3, -6, 6, 2), (-5, -4, 10, 2), (-6, -2, 12, 4), (-5, 2, 10, 2), (-3, 4, 6, 2)]:
        top = maw_top(12, x + 6, z + 6, d)
        lip = Mat(FLESH, mid=4, detail=lambda f, i, j, W, H, top=top: top(f, i, j, W, H) if f == 'top' else (.9 if j == 0 else -.2 * (i % 2)), vgrad=.2)
        r.box(head, x, up + 2, z, w, 2, d, lip)
    tooth = Mat([(80, 60, 44), (160, 140, 110), (222, 210, 176), (248, 242, 218)], mid=2, vgrad=.5)
    ring = [(x, z) for x in range(-5, 5) for z in range(-5, 5) if 3.6 < math.hypot(x + .5, z + .5) < 4.7]
    for k, (x, z) in enumerate(ring):
        if (x + z) % 2 == 0: r.box(head, x, up + 4, z, 1, 3 + (k % 2), 1, tooth)
    for (x, z) in [(-2, -2), (1, -2), (-2, 1), (1, 1)]:
        r.box(head, x, up + 4, z, 1, 2, 1, tooth)
    return r


# ================================================================================================================ 6 fang
BONE = ramp('36261e', '74604c', 'b4a086', 'dccfb2', 'f2e9d2', 'fffaf0')
BLOOD = ramp('2c0306', '6a0a10', 'a8161c', 'dc3430', 'ff7a66')
FUR = ramp('1e1612', '3c2e24', '66523e', '948066', 'c4b494')
GUM = ramp('2a0a10', '561420', '8a2234', 'b84458')


def fang_mat(k, n, seed=0):
    """A fang segment: bone shaded continuously along its length, fluted and worn, blood soaked into the last segments."""
    def detail(f, i, j, W, H):
        c = (W - 1) / 2.
        t = (k + j / max(1., H)) / n
        d = (t - .4) * 1.2
        if f in ('front', 'back'):
            d += ((c - i) / max(1., c)) * (.9 if f == 'front' else -.5)
            if W >= 5 and int(abs(i - c) * 2 + .5) % 4 == 3: d -= .7           # fluting
        elif f == 'left': d += .6
        elif f == 'right': d -= .5
        if (i * 3 + j * 5 + k * 7 + seed) % 17 == 0: d -= .6                    # wear
        if k >= n - 3:
            tone = 2 + (1 if (f in ('front', 'left') and i < 2) else 0) - (1 if f in ('back', 'right') else 0)
            if k == n - 3:
                if j * 2 > H or (i + j) % 3 == 0 and j * 3 > H: return BLOOD[max(1, min(4, tone))], 0.
                return d
            return BLOOD[max(0, min(4, tone + (1 if (i + j) % 5 == 0 else 0)))], 0.
        if k == n - 4 and j > 0 and (i * 2 + k) % 5 in (0, 1) and f != 'top' and j < H - 1:
            return BLOOD[2 + (j % 2)], 0.                                       # drips
        return d
    return Mat(BONE, mid=3, detail=detail, vgrad=0, bevel=False, face={f: 0 for f in FACE_LV} | {'top': .8, 'bottom': -1})


def fang(r, name, at, yaw, h_total, base_w, curve, seed=0, phase=0.):
    n = 12
    widths = [max(1, round(base_w * (1 - t / n) ** 1.3 + .3)) for t in range(n)]
    widths[-1] = 1
    hs = [max(2, round(h_total / n))] * n
    bends = [curve * (.3 + .09 * k) for k in range(n)]
    return chain(r, 'fx', name, at, yaw, list(zip(widths, hs)), bends, lambda k: fang_mat(k, n, seed),
                 anim=lambda k, m: (5.0, sway(1.1 + k * .22, 0, phase)))


def fur_stub(r, parent, name, at, yaw, h, bend, ph=0.):
    chain(r, parent, name, at, yaw, [(3, max(2, h // 2 + 1)), (2, max(2, h // 2)), (1, 2)][: 3 if h > 4 else 2], [bend, -bend // 2, 5],
          Mat(FUR, mid=2, detail=lambda f, i, j, W, H: (.9 if (i + j) % 2 else -.5) + (.6 if j < 1 else 0), vgrad=.7),
          anim=lambda k, n: (2.4 + ph, sway(3 + k * 2.5, 0, ph + k * .12)))


@prop
def fang_():
    r = Rig('fang')
    r.bone('fx', 'root', (0, 0, 0))
    gum = Mat(GUM, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 2) * .8 + (.9 if f == 'top' and (i + j) % 5 == 0 else 0), face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-14, -7, 28, 14, 1), (-13, -5, 8, 10, 3), (6, -5, 9, 10, 2), (-5, -4, 10, 8, 2)]:
        r.box('fx', x, 0, z, w, h, d, gum)
    # two great fangs facing each other across the gap, a lower row of small teeth between them
    PROPS_FANG = [('A', (-9, 3, 0), 270, 31, 8, 6.4, 1, 0.), ('B', (9, 3, 0), 90, 27, 7, 7.0, 2, .5),
                  ('C', (-3, 2, 1), 270, 10, 4, 4.5, 3, .2), ('D', (0, 2, -1), 90, 12, 4, 4.5, 4, .7), ('E', (3, 2, 2), 90, 9, 4, 4.5, 5, .4)]
    for (nm, at, yaw, h, bw, cv, sd, ph) in PROPS_FANG:
        fang(r, nm, at, yaw, h, bw, cv, sd, ph)
    for k in range(16):
        a = k * 360 / 16 + 5
        x, z = math.sin(math.radians(a)) * (11 - (k % 3)), -math.cos(math.radians(a)) * (6.5 - (k % 2))
        fur_stub(r, 'fx', f'fur{k}', (x, 1, z), a, 4 + (k * 5) % 5, 26 + (k % 3) * 6, k * .11)
    return r


PROPS['fang'] = fang_


# ================================================================================================================ 7 stake
CHAR = ramp('0c0807', '1c1410', '382a20', '58422f', '7e6244')
STEEL = ramp('14161c', '2e323c', '565c6a', '8890a2', 'c0c8d8')
FLAME = ramp('7a1408', 'c42a0c', 'f26a14', 'ffb42c', 'ffe680', 'fffbd0')
EMBER = (255, 132, 34)


def flame_sprite(w, h, seed=0, lean=0.):
    """A tongue of fire: stacked bands from a red rim to a white-hot heart, a wavering tip. Fully luminous."""
    cx = (w - 1) / 2.
    m = np.zeros((h, w), bool)
    for y in range(h):
        t = y / (h - 1.)                       # 0 tip .. 1 base
        hw = (w / 2.) * (math.sin(min(1, t * 1.25) * math.pi * .5) ** .9) * (1 - .12 * math.sin(t * 9 + seed))
        sh = lean * (1 - t) ** 2 + 1.1 * math.sin(t * 5 + seed) * (1 - t)
        for x in range(w):
            if abs(x - cx - sh) <= hw - .1: m[y, x] = True
    sp = Spr(w, h)
    for lvl, col in enumerate((FLAME[1], FLAME[2], FLAME[3], FLAME[4], FLAME[5])):
        mm = erode(m, lvl)
        mm[:max(0, lvl * 2 + (1 if lvl else 0)), :] &= False if lvl > 1 else True
        sp.rgb[mm] = col
        sp.a |= mm
    sp.g[sp.a] = 1.
    return sp


@prop
def stake():
    r = Rig('stake')
    r.bone('fx', 'root', (0, 0, 0))
    ash = Mat(CHAR, mid=1, detail=lambda f, i, j, W, H: blot(i, j, 2, 8) * .8, face={**FACE_LV, 'top': .6})
    for (x, z, w, d, h) in [(-9, -8, 18, 16, 1), (-7, -6, 14, 12, 1)]:
        r.box('fx', x, 0, z, w, h, d, ash)
    log = Mat(CHAR, mid=2, detail=lambda f, i, j, W, H: (EMBER, 1.) if f in ('front', 'top') and (i * 2 + j * 3) % 11 == 0 else blot(i, j, 3, 2) * .7)
    for k, (x, z, w, d, yaw) in enumerate([(-9, -3, 12, 3, 20), (-3, 4, 12, 3, -15), (-4, -7, 11, 3, 75), (3, -5, 11, 3, 100)]):
        b = r.bone(f'log{k}', 'fx', (x + w / 2, 1, z + d / 2))
        r.motion(b, base=(0, yaw, 7 if k % 2 else -7))
        r.box(b, x, 1, z, w, 3, d, log)
    # the charred stake itself, with glowing seams between the char
    def seam(k):
        def detail(f, i, j, W, H):
            if f in ('front', 'back', 'left', 'right') and W >= 4 and (i * 3 + (j // 3) * 2 + k * 5) % 7 == 0 and 0 < j < H - 1: return EMBER, 1.
            d = blot(i + k * 3, j, 3, 21 + k) * .9
            if f in ('front', 'left') and i == 1: d += .6
            return d
        return Mat(CHAR, mid=2, detail=detail, vgrad=.5)
    for k, (w, h, up) in enumerate([(6, 6, 1), (5, 6, 7), (5, 5, 13), (4, 3, 18)]):
        r.column('fx', 0, up, 0, w, h, seam(k))
    for (x, z, h) in [(-2, -1, 3), (0, 1, 2), (1, -1, 4)]:     # splintered head
        r.box('fx', x - .5, 21, z - .5, 2, h, 2, seam(x + 5))
    # iron chain wound round the stake
    link = Mat(STEEL, mid=2, detail=lambda f, i, j, W, H: (.8 if (i + j) % 2 else -.7), bevel=False, vgrad=.3)
    for k, (up, tilt) in enumerate([(4, 10), (9, -10), (14, 10)]):
        ring = r.bone(f'chain{k}', 'fx', (0, up, 0))
        r.motion(ring, base=(0, k * 30, tilt))
        w = 7 if k == 0 else 6
        for (x, z, bw, bd) in [(-w / 2, -w / 2, w, 1), (-w / 2, w / 2 - 1, w, 1), (-w / 2, -w / 2 + 1, 1, w - 2), (w / 2 - 1, -w / 2 + 1, 1, w - 2)]:
            r.box(ring, x, up, z, bw, 1, bd, link)
        r.box(ring, -w / 2 - 1, up - .5, -.5, 1, 2, 1, link)
    # a bracket, a hanging chain and a lantern that swings
    iron = Mat(STEEL, mid=2, vgrad=.4)
    r.box('fx', 2.5, 17, -.5, 6, 1, 1, iron)
    sw = r.bone('swing', 'fx', (8, 17, 0))
    r.motion(sw, 3.4, sway(6, 2, 0.1))
    for k in range(3):
        if k % 2 == 0: r.box(sw, 7, 14 + k, -.5, 2, 1, 1, link)
        else: r.box(sw, 7.5, 14 + k, -1, 1, 1, 2, link)
    r.box(sw, 6, 13, -2, 4, 1, 4, iron)
    glass = Mat(FLAME, mid=4, face={f: 0 for f in FACE_LV}, glow=1., bevel=False, vgrad=.6)
    r.box(sw, 6.5, 8.5, -1.5, 3, 4, 3, glass)
    for (x, z) in [(6, -2), (9, -2), (6, 1), (9, 1)]:
        r.box(sw, x, 8, z, 1, 5, 1, iron)
    r.box(sw, 6, 7, -2, 4, 1, 4, iron)
    # the fire on top: crossed tongues that flicker, and sparks
    spec = [(0, 9, 12, 0, 2.2, 1.), (90, 9, 11, 1.6, 1.8, -.7), (45, 7, 8, 3.1, 1.5, .6), (135, 7, 9, 4.4, 1.3, -1.)]
    for k, (yaw, w, h, seed, dur, lean) in enumerate(spec):
        grp = r.bone(f'fire{k}', 'fx', (0, 21, 0))
        r.motion(grp, base=(0, yaw, 0))
        fl = r.bone(f'flame{k}', grp, (0, 21, 0))
        r.plate(fl, flame_sprite(w, h, seed, lean), 0, 21, 0, 1)
        r.motion(fl, dur, combo(sway(9, 2, k * .27), sway(4, 0, k * .13, 2)))
    for k, (rad, up, dur) in enumerate([(4, 28, 3.0), (5, 31, 4.2), (3, 34, 2.4)]):
        orb = r.bone(f'spark{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, spin(1, 1, 1 if k % 2 == 0 else -1), (0, k * 120, 0))
        sub = r.bone(f'spark{k}b', orb, (rad, up, 0))
        r.box(sub, rad - .5, up, -.5, 1, 1, 1, Mat(FLAME, mid=4, face={f: 0 for f in FACE_LV}, glow=1., bevel=False))
    return r


# ================================================================================================================ 8 geyser
BASALT = ramp('0a080c', '1a161e', '2c2832', '443e4c', '685f72')
LAVA = ramp('5a0e04', 'b02a08', 'ee5a10', 'ff9a22', 'ffd24c', 'fff6b4')


def lava_mat(k, crust=True):
    def detail(f, i, j, W, H):
        c = (W - 1) / 2.
        d = (1 - j / max(1., H - 1)) * .5 - .1 + math.sin((i + k * 2.1) * 1.3 + (j / 3.)) * .45
        if f in ('front', 'back', 'left', 'right'):
            d += ((c - i) / max(1., c)) * .6 * (1 if f in ('front', 'left') else -.5)
        d += blot(i + k * 7, j, 3, 40 + k) * .55
        if crust and blot(i + k * 3, j + k, 4, 90 + k) > .62: return LAVA[0], 0.            # a floe of cooled crust
        return d, 
    return Mat(LAVA, mid=2, detail=lambda f, i, j, W, H: lava_detail(f, i, j, W, H, k, crust), vgrad=0, bevel=False, glow=1.,
               face={f: 0 for f in FACE_LV})


def lava_detail(f, i, j, W, H, k, crust):
    c = (W - 1) / 2.
    d = (1 - j / max(1., H - 1)) * .6 - .1 + math.sin((i + k * 2.1) * 1.3 + (j / 3.)) * .5
    if f in ('front', 'back', 'left', 'right'): d += ((c - i) / max(1., c)) * .7 * (1 if f in ('front', 'left') else -.5)
    d += blot(i + k * 7, j, 3, 40 + k) * .55
    if f == 'top': d += .8
    if crust and blot(i + k * 3 + len(f) * 5, j + k, 3, 90 + k) > .78: return LAVA[0], 0.
    return d


def basalt_mat(k):
    def detail(f, i, j, W, H):
        if f in ('front', 'back', 'left', 'right') and W >= 3 and (i * 5 + (j // 3) * 3 + k * 4) % 8 == 0 and 0 < j < H - 2: return (LAVA[3 - (j % 2)]), 1.
        d = blot(i + k * 3, j, 3, 61 + k) * .8
        if f in ('front', 'left') and i == 1: d += .6
        return d
    return Mat(BASALT, mid=2, detail=detail, vgrad=.4)


@prop
def geyser():
    r = Rig('geyser')
    r.bone('fx', 'root', (0, 0, 0))
    pool = lava_mat(7)
    r.box('fx', -7, 0, -7, 14, 1, 14, pool)
    r.column('fx', 0, 1, 0, 11, 2, lava_mat(3))
    # radial fissures glowing in the ground
    fis = Mat(LAVA, mid=3, face={f: 0 for f in FACE_LV}, glow=1., bevel=False, detail=lambda f, i, j, W, H: (.9 if (i + j) % 3 == 0 else -.2))
    for k in range(8):
        g = r.bone(f'fis{k}', 'fx', (0, 0, 0))
        r.motion(g, base=(0, k * 45 + 10, 0))
        r.box(g, -.5, 0, -(12 + (k % 3) * 2), 1, 1, 7 + (k % 3), fis)
    # the molten column: swelling at the foot, thinning up, a splash crown
    chain(r, 'fx', 'col', (0, 2, 0), 0, [(9, 5), (8, 5), (7, 5), (6, 5), (6, 4), (7, 3)], [0, 3, -4, 4, -3, 2], lambda k: lava_mat(k),
          anim=lambda k, n: (3.0, combo(sway(1.5 + k * .3, 0, k * .13), sway(1.5 + k * .3, 2, .3 + k * .13))))
    crown = [(-5, 26, -1, 4, 3, 3), (2, 26, -3, 3, 4, 3), (-2, 26, 3, 3, 3, 3), (-1, 27, -1, 3, 3, 3)]
    for k, (x, up, z, w, h, d) in enumerate(crown):
        r.box('fx', x, up, z, w, h, d, lava_mat(10 + k))
    # basalt slabs split open and leaning away, glowing along the cracks
    for k in range(8):
        a = k * 45 + 22
        rad = 7 + (k % 2)
        x, z = math.sin(math.radians(a)) * rad, -math.cos(math.radians(a)) * rad
        h = 8 + (k * 3) % 6
        chain(r, 'fx', f'slab{k}', (x, 1, z), a, [(5, h // 2), (4, h - h // 2)], [-18 - (k % 3) * 6, -8], basalt_mat(k))
    # ember chunks adrift
    for k, (rad, up, dur, sz) in enumerate([(9, 15, 7.0, 3), (11, 22, 5.0, 2), (8, 29, 6.0, 3), (12, 10, 8.0, 2), (7, 33, 4.5, 2), (10, 26, 9.0, 2)]):
        orb = r.bone(f'orbit{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, combo(spin(1, 1, 1 if k % 2 == 0 else -1), sway(7, 0, k * .2)), (0, k * 60, 0))
        sub = r.bone(f'chunk{k}', orb, (rad, up, 0))
        r.motion(sub, 2.0 + k * .3, combo(sway(25, 2, k * .1), sway(25, 0, k * .31)))
        chunk = Mat(BASALT, mid=2, detail=lambda f, i, j, W, H, k=k: (LAVA[4], 1.) if (i + j + k) % 3 == 0 and i > 0 and j > 0 and W > 2 else blot(i, j, 2, k) * .5, bevel=False)
        r.box(sub, rad - sz / 2, up - sz / 2, -sz / 2, sz, sz, sz, chunk)
    return r


# ================================================================================================================ 9 rift
OBS = ramp('06040a', '120c1a', '261c34', '42345a', '6e58a0', 'b49cf0')
VOID = ramp('000000', '04020a', '0a0514', '150a2c')
RIM = (232, 214, 255)
RIM2 = (138, 92, 228)


def rift_sprite(w, h, seed=0):
    """A tear in space: a black lens with a jagged edge, a violet-white rim, a few stars and hairline cracks off both tips."""
    cx = w / 2.
    m = np.zeros((h, w), bool)
    lo, hi = 3, h - 4
    for y in range(h):
        t = (y - lo) / float(hi - lo)
        if 0 <= t <= 1:
            hw = (w / 2. - .6) * (math.sin(math.pi * t) ** .75)
            hw += (hsh(y, seed, 4) - .5) * 1.8 * min(1, hw)            # a ragged edge
            sh = math.sin(t * 6 + seed) * .8
            for x in range(w):
                if abs(x + .5 - cx - sh) <= hw: m[y, x] = True
    cracks = Mk(w, h)
    cracks.line([(cx, lo), (cx - .6, 1.2), (cx + .4, -1)], 1.0)
    cracks.line([(cx, hi), (cx + .8, h - 1.6), (cx - .4, h)], 1.0)
    cracks.line([(cx - 2, lo + 6), (cx - 5, lo + 4)], .9)
    cracks.line([(cx + 2, hi - 7), (cx + 5, hi - 5)], .9)
    cm = cracks.mask() & ~m
    full = m | cm
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    sp.layer(m, VOID, flat=True, bias=1.2 + 0, outline=False)
    rim = m & ~erode(m)
    rim2 = erode(m) & ~erode(m, 2)
    sp.paint(list(zip(*np.nonzero(erode(m, 2) & ~erode(m, 3))[::-1])), (70, 36, 140), .5)
    sp.paint(list(zip(*np.nonzero(rim2)[::-1])), RIM2, .9)
    sp.paint(list(zip(*np.nonzero(rim)[::-1])), RIM, 1.)
    sp.paint_any(list(zip(*np.nonzero(cm)[::-1])), RIM2, .9)
    inner = erode(m, 3)
    stars = [(x, y) for y, x in zip(*np.nonzero(inner)) if hsh(x, y, seed + 77) > .988]
    sp.paint(stars, (214, 190, 255), 1.)
    return sp


def shard_sprite(w, h, seed=0):
    """An obsidian shard: a double-pointed kite, left facet lit, right facet black, a violet edge that glows."""
    tx = w * .5
    mid = h * .42
    outline = [(tx, 0), (w * .9, mid * .8), (w, mid), (w * .85, mid * 1.5), (tx + .3, h), (w * .15, mid * 1.5), (0, mid), (w * .1, mid * .8)]
    facets = [([(tx, 0), (w * .1, mid * .8), (0, mid), (w * .15, mid * 1.5), (tx + .3, h), (tx, mid)], 3),
              ([(tx, 0), (w * .9, mid * .8), (w, mid), (w * .85, mid * 1.5), (tx + .3, h), (tx, mid)], 1)]
    sp = faceted(w, h, outline, facets, OBS, OBS[0], ridge=False)
    for y in range(h):
        for x in range(w):
            if sp.a[y, x] and ((x > 0 and not sp.a[y, x - 1]) or (y > 0 and not sp.a[y - 1, x])):
                sp.rgb[y, x] = OBS[5]
                sp.g[y, x] = .8
    return sp


def shard_boxes(r, bone, cx, cy, w, h, seed):
    """A double-pointed obsidian shard from stacked cuboids (reads as a diamond from every side), edges catching violet light."""
    def mat(k):
        def detail(f, i, j, W, H):
            if W > 1 and i == 0 and f in ('front', 'left') and H > 1: return OBS[5], .7
            if W > 1 and j == 0 and f == 'top': return OBS[4], .5
            d = (.9 if f in ('front', 'left') else -.6 if f in ('right', 'back') else 0) + ((W - 1) / 2. - i) / max(1., W / 2.) * .6
            return d + blot(i, j, 2, seed + k) * .35
        return Mat(OBS, mid=2, detail=detail, vgrad=.3, bevel=False)
    prof = [.34, .67, 1., 1., .67, .34]
    hs = [max(1, round(h / 7.)), max(2, round(h / 5.)), max(2, round(h / 4.5)), max(2, round(h / 4.5)), max(2, round(h / 5.)), max(1, round(h / 7.))]
    total = sum(hs)
    up = cy - total / 2.
    for k, (pw, sh_) in enumerate(zip(prof, hs)):
        ww = max(1, round(w * pw))
        r.box(bone, cx - ww / 2., up, -ww / 2., ww, sh_, ww, mat(k))
        up += sh_


@prop
def rift():
    r = Rig('rift')
    r.bone('fx', 'root', (0, 0, 0))
    # the scarred ground beneath the tear
    sp = Spr(28, 28)
    cr = Mk(28, 28)
    for k in range(9):
        a = k * 40 + 12
        L = 8 + (k * 5) % 5
        pts = [(14, 14)]
        for q in range(1, 4):
            j = (hsh(k, q, 9) - .5) * 3
            pts.append((14 + math.cos(math.radians(a)) * L * q / 3 + j, 14 + math.sin(math.radians(a)) * L * q / 3 + j))
        cr.line(pts, 1.0)
    cm = cr.mask()
    sp.layer(cm, OBS, flat=True, outline=False, bias=3.3)
    for y, x in zip(*np.nonzero(cm)):
        sp.rgb[y, x] = RIM2 if hsh(x, y, 3) > .3 else (80, 46, 150)
        sp.g[y, x] = 1. if hsh(x, y, 3) > .3 else .5
    sp.paint_any([(13, 13), (14, 13), (13, 14), (14, 14)], RIM, 1.)
    r.flatplate('fx', sp, 0, 0, 0)
    big = rift_sprite(16, 34, 1)
    r.slab('fx', big, 0, 1, 0, n=3)
    rings = [(10, [(10, (5, 10)), (19, (5, 12)), (27, (4, 9))], 8.0, 1), (14, [(7, (5, 12)), (15, (4, 9)), (23, (5, 11)), (31, (4, 8))], 10.0, -1)]
    for ri, (rad, items, dur, sg) in enumerate(rings):
        orb = r.bone(f'ring{ri}', 'fx', (0, 17, 0))
        r.motion(orb, dur, spin(1, 1, sg), (0, ri * 40, 0))
        n = len(items)
        for k, (up, (sw_, sh_)) in enumerate(items):
            a = k * 360 / n
            g = r.bone(f'shardg{ri}{k}', orb, (0, 17, 0))
            r.motion(g, base=(0, a, 0))
            sh = r.bone(f'shard{ri}{k}', g, (rad, up, 0))
            r.motion(sh, 3.0 + k * .7, combo(spin(1, 1, 1 if k % 2 else -1), sway(10, 0, k * .3)), (0, 0, 14 * (1 if k % 2 else -1)))
            shard_boxes(r, sh, rad, up, sw_, sh_, ri * 5 + k)
    return r


# ================================================================================================================ 10 axe
STEELB = ramp('0e1118', '232a36', '454f62', '77849a', 'aebbd0', 'e8f2fc')
WOOD = ramp('221408', '42281a', '6a4428', '94683c', 'bc9058')
PELT = ramp('241a12', '54402c', '8a7050', 'c4ab82', 'ece0c0')
RUNE = (150, 232, 255)


def axe_head(w=24, h=24):
    """A bearded axe head in profile: the haft runs down the right, the edge bellies out on the left between a horn and a hooked
    beard. Bevelled edge, a dark flat cheek with a carved frost rune, nicks, rivets on the socket."""
    outline = [(w - 1, 0), (w - 1, h * .72), (w * .78, h * .73), (w * .6, h * .78), (w * .5, h * .86), (w * .34, h * .97), (w * .3, h), (w * .2, h * .9), (w * .08, h * .7),
               (0, h * .45), (0, h * .24), (w * .06, h * .1), (w * .08, h * .05), (w * .3, h * .02), (w * .55, 0)]
    m = Mk(w, h).poly(outline)
    for (y0, d) in ((.32, 1.6), (.5, 2.1), (.66, 1.5)):
        m.erase([(-1, h * y0 - .7), (d, h * y0), (-1, h * y0 + .7)])
    mask = m.mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    bnd = np.array([(x, y) for y, x in zip(*np.nonzero(mask & ~erode(mask))) if x < w * .62 and not (y < 3 and x > w * .3)])
    dE = np.full((h, w), 99.)
    for (bx, by) in bnd: dE = np.minimum(dE, np.hypot(xx - bx, yy - by))
    lv = np.full((h, w), 2.0)
    lv = np.where(dE <= 1.5, 5, np.where(dE <= 3.2, 3.6 - (dE - 1.5) * .3, np.where(dE <= 4.2, .9, lv)))      # edge, bevel, shadow line
    lv = np.where((dE > 4.2) & (dE <= 5.2), 3.0, lv)                                                               # ridge
    lv = np.where((dE > 5.2), 1.9 + .5 * np.clip(1 - xx / (w * .8), 0, 1) - .2 * (yy / h), lv)
    lv = np.where(xx >= w - 5, 1.2 + .6 * (xx == w - 5), lv)                                                       # socket
    lv = lv - np.where((xx + yy * 2) % 9 == 0, .35, 0)
    for y in range(h):
        for x in range(w):
            if mask[y, x]:
                sp.rgb[y, x] = STEELB[max(0, min(5, int(math.floor(lv[y, x] + .5))))]
                sp.a[y, x] = True
    outl = mask & ~erode(mask)
    for y, x in zip(*np.nonzero(outl)):
        if x >= w - 1 or y == 0 and x > w * .3: sp.rgb[y, x] = STEELB[0]
        elif dE[y, x] > 1.5: sp.rgb[y, x] = STEELB[0]
    for (rx, ry) in ((w - 3, 3), (w - 3, 8), (w - 3, 13)):                                                        # rivets
        sp.paint([(rx, ry)], STEELB[5], 0)
        sp.paint([(rx + 1, ry), (rx, ry + 1), (rx + 1, ry + 1)], STEELB[0], 0)
    ox, oy = int(w * .46), int(h * .3)
    rune = ['..X..', '.XXX.', 'X.X.X', '..X..', '.XXX.', '..X..']
    sp.paint([(ox + i - 1, oy + j - 1) for j in range(len(rune) + 2) for i in range(7)], STEELB[0], 0)
    for j, row in enumerate(rune):
        for i, c in enumerate(row):
            if c == 'X': sp.paint([(ox + i, oy + j)], RUNE, 1.)
    for (x, y) in [(3, h - 7), (4, h - 6), (7, h - 3), (8, h - 3), (2, 6), (1, 7), (4, 2), (5, 2), (12, h - 6), (10, h - 4)]:
        sp.paint([(x, y)], (214, 238, 252), 0)
    return sp


@prop
def axe():
    r = Rig('axe')
    r.bone('fx', 'root', (0, 0, 0))
    snow = Mat(FROST, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 6) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-11, -8, 22, 16, 1), (-9, -6, 16, 12, 2), (-12, -2, 8, 6, 2), (5, 1, 7, 7, 3)]:
        r.box('fx', x, 0, z, w, h, d, snow)
    tilt = r.bone('tilt', 'fx', (-8, -3, 0))
    r.motion(tilt, base=(0, 0, -22))
    head = axe_head(19, 19)
    # the head: a 3-layer slab, its socket meeting the haft
    r.slab(tilt, head, -8 + head.w / 2 - 1, -3, 0, n=3)
    hx = -9 + head.w - 2.5
    # the haft: dark wood, a pelt-wrapped grip, straps, an iron butt cap with a spike
    def grain(f, i, j, W, H):
        d = (.5 if f in ('front', 'left') else -.4 if f in ('right', 'back') else 0)
        if f in ('front', 'back', 'left', 'right') and (i * 3 + (j // 5) * 2) % 5 == 0: d -= .7
        return d + (.7 if i == 1 and f == 'front' else 0)
    haft = Mat(WOOD, mid=2, detail=grain, vgrad=.2)
    r.column(tilt, hx, -3 + head.h * .5, 0, 4, 20, haft)
    for k in range(3):
        up = -3 + head.h * .5 + 7 + k * 4
        for (dx, dz, w_, d_) in [(-3, -3, 6, 6)]:
            r.column(tilt, hx, up, 0, 6, 4, Mat(PELT, mid=2, detail=lambda f, i, j, W, H, k=k: (.9 if (i + j + k) % 2 else -.4) + (.8 if j == 0 else 0), vgrad=.5))
    strap = Mat(WOOD, mid=0, detail=lambda f, i, j, W, H: .8 if (i + j) % 4 == 0 else 0)
    r.column(tilt, hx, -3 + head.h * .5 + 7, 0, 6, 1, strap)
    r.column(tilt, hx, -3 + head.h * .5 + 15, 0, 6, 1, strap)
    iron = Mat(STEELB, mid=3, vgrad=.5)
    r.column(tilt, hx, -3 + head.h * .5 + 20, 0, 6, 2, iron)
    r.box(tilt, hx - .5, -3 + head.h * .5 + 22, -.5, 1, 3, 1, iron)
    # iron langets running down the haft from the head
    r.box(tilt, hx - 3, -3 + head.h * .5 + 2, -.5, 1, 6, 1, iron)
    r.box(tilt, hx + 2, -3 + head.h * .5 + 2, -.5, 1, 6, 1, iron)
    return r


# ================================================================================================================ output
def main():
    rigs = {}
    for name in NAMES:
        r = PROPS[name]()
        r.save()
        rigs[name] = r
    return rigs


VANILLA = {'feather': 'item/feather', 'thorn': 'block/rose_bush_top', 'icicle': 'block/blue_ice', 'sunblade': 'item/iron_sword',
           'tendril': 'item/rotten_flesh', 'fang': 'item/bone', 'stake': 'block/torch', 'geyser': 'block/magma', 'rift': 'block/obsidian',
           'axe': 'item/iron_axe'}


def measure(r):
    """Width x height in blocks, from orthographic renders at several turns and idle phases."""
    import forms as F
    rig = r.rig()
    tex, glow = r.textures()
    wmax = hmax = 0
    for yaw in (0, 45, 90, 135):
        for u in (0, .17, .33, .5, .67, .83):
            im = F.render(rig, tex, F.pose(rig, None, u), yaw=yaw, pitch=0, S=4, size=(60, 60), ground=50)
            bb = im.getbbox()
            if bb: wmax, hmax = max(wmax, (bb[2] - bb[0]) / 4), max(hmax, (bb[3] - bb[1]) / 4)
    return wmax / 16, hmax / 16


def sheet(path, rigs):
    import forms as F
    import zipfile
    import io
    from PIL import ImageFont
    jar = zipfile.ZipFile(next((Path(__file__).resolve().parent.parent / 'build/moddev/artifacts').glob('*-merged.jar')))
    S, SIZE, GROUND = 8, (44, 46), 40
    tiles, small = [], []
    font = ImageFont.load_default(size=22)
    for name in NAMES:
        r = rigs[name]
        rig = r.rig()
        tex, glow = r.textures()
        im = F.render(rig, tex, F.pose(rig, None, .0), yaw=-32, pitch=12, S=S, glow=glow, size=SIZE, ground=GROUND)
        bg = Image.new('RGBA', im.size, (116, 116, 124, 255))
        bg.alpha_composite(im)
        ImageDraw.Draw(bg).text((8, 4), name, fill=(255, 255, 255, 255), font=font)
        tiles.append(bg)
        im1 = F.render(rig, tex, F.pose(rig, None, .0), yaw=-32, pitch=12, S=1, glow=glow, size=SIZE, ground=GROUND)
        van = Image.open(io.BytesIO(jar.read(f'assets/minecraft/textures/{VANILLA[name]}.png'))).convert('RGBA').crop((0, 0, 16, 16))
        cell = Image.new('RGBA', (SIZE[0] + 20, SIZE[1]), (139, 139, 139, 255))
        cell.alpha_composite(im1, (0, 0))
        cell.alpha_composite(van, (SIZE[0] + 2, SIZE[1] - 16))
        small.append(cell)
    steve = F.render(F.STEVE, F.STEVE_TEX, {}, yaw=-32, pitch=12, S=1, size=SIZE, ground=GROUND, k=.9375)
    cell = Image.new('RGBA', (SIZE[0], SIZE[1]), (139, 139, 139, 255))
    cell.alpha_composite(steve, (0, 0))
    small.insert(0, cell)
    W = max(sum(t.width for t in tiles), 1)
    out = Image.new('RGBA', (W, tiles[0].height + SIZE[1] * 4 + 30), (24, 22, 28, 255))
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width
    y = tiles[0].height + 10
    x = 6
    for c in small:
        out.paste(c, (x, y))
        x += c.width + 6
    y2 = y + SIZE[1] + 10
    row = Image.new('RGBA', (x, SIZE[1]), (139, 139, 139, 255))
    x = 0
    for c in small:
        row.paste(c, (x, 0))
        x += c.width + 6
    big = row.resize((row.width * 3, row.height * 3), Image.NEAREST)
    out.paste(big, (6, y2))
    out = out.crop((0, 0, W, y2 + big.height + 6))
    out.save(path)
    return out.size


if __name__ == '__main__':
    rigs = main()
    for n, r in rigs.items():
        w, h = measure(r)
        used = int(np.count_nonzero(r.t.img[..., 3]))
        print(f'fx_{n}: {w:.2f} x {h:.2f} blocks, {used} texels, idle: ' + ', '.join(sorted({t["bone"] for t in r.tracks if len(t["keys"]) > 2})))
    if '--sheet' in sys.argv:
        print(sheet(sys.argv[sys.argv.index('--sheet') + 1], rigs))
