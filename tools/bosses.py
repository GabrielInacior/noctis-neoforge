"""Author the seven Noctis boss rigs as Blockbench projects.

    python tools/bosses.py              writes blockbench/boss_*.bbmodel (then run blockbench/export.py)
    python tools/bosses.py --render DIR renders review sheets of the exported rigs into DIR
    python tools/bosses.py --gallery    writes docs/gallery/bosses-0.3.png and boss-clips-0.3.png

Same contract as tools/forge_art2.py: Blockbench 4.10 free format, box UV on a 256x256 texture,
bone pivots only (cube rotations stay zero) and linear rotation keyframes. Besides idle, walk,
strike and awaken every rig carries the one-shot attack clips Dread plays by name. The idle clip
also carries each rig's base pose (wing angles, hunches, held weapons), because PactModel always
adds idle on top of every other clip. Needs Pillow; the renderer also needs numpy.
"""
import base64, io, json, math, random, sys, uuid
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BB = ROOT / 'blockbench'
ASSETS = ROOT / 'src/main/resources/assets/noctis'
TICKS = dict(cast=50, rain=70, eclipse=60, slam=60, dash=40, drain=60, summon=40, leap=45, howl=40, volley=50)
# Fraction of each attack clip at the end of the telegraph and at the hit, used by the review renders.
PEAK = dict(cast=(.5, .6), rain=(.55, .64), eclipse=(.55, .64), slam=(.5, .6), dash=(.45, .55),
            drain=(.5, .6), summon=(.5, .6), leap=(.45, .58), howl=(.45, .6), volley=(.45, .52))

# ---------------------------------------------------------------- colour and materials


def rgb(c):
    if isinstance(c, tuple): return c[:3]
    c = c.lstrip('#')
    return tuple(int(c[k:k + 2], 16) for k in (0, 2, 4))


HI, LO = (255, 246, 222), (14, 8, 26)


def shade(base, lvl):
    """Hue-shifted ramp: positive levels warm towards ivory, negative cool towards violet black."""
    b = rgb(base)
    t, tg = (min(.8, lvl * .13), HI) if lvl >= 0 else (min(.9, -lvl * .16), LO)
    return tuple(int(round(b[k] + (tg[k] - b[k]) * t)) for k in range(3))


class Mat:
    """A material: base colour, a face pattern and options. emit marks it for the _glow texture
    (glow and flame patterns emit unless told otherwise)."""

    def __init__(self, name, base, pat='plain', emit=None, **o):
        self.name, self.base, self.pat, self.o = name, base, pat, o
        self.emit = pat in ('glow', 'flame') if emit is None else emit


class Lit(tuple):
    """An explicit colour that also goes into the emissive texture."""


def lit(c): return Lit(rgb(c))


SIDES = ('front', 'back', 'left', 'right')
FACE_LVL = {'top': 1.0, 'left': .35, 'front': 0, 'right': -.45, 'back': -.6, 'bottom': -1.4}


def hsh(i, j, s):
    return ((i * 73856093) ^ (j * 19349663) ^ (s * 83492791) ^ 0x5bd1e995) & 0xffff


def pat_plain(m, f, i, j, A, C, s): return 0, None


def pat_cloth(m, f, i, j, A, C, s):
    d = 0
    if f in SIDES and A >= 3 and C >= 3:
        k = (i + s) % m.o.get('period', 4)
        d += (-.9 if k == 0 else .45 if k == 2 else 0) * m.o.get('fold', 1)
        if m.o.get('stitch') and C >= 5 and j == C - 2 and i % 2 == 0: return 0, rgb(m.o['stitch'])
    return d, None


def pat_tatter(m, f, i, j, A, C, s):
    if f == 'bottom': return None
    if f in SIDES and C >= 4:
        cut = [0, 1, 3, 1, 0, 2, 4, 2, 1, 0, 3, 1][(i * 5 + s * 7) % 12]
        cut = min(cut, C // 2, m.o.get('rag', 4))
        if j >= C - cut: return None
        if j == C - cut - 1: return -1.2, None
    return pat_cloth(m, f, i, j, A, C, s)


def pat_scallop(m, f, i, j, A, C, s):
    if f in SIDES and C >= 5:
        p = m.o.get('period', 5)
        k = i % p
        cut = [0, 2, 3, 2, 1, 0, 0][k] if p == 5 else [0, 1, 2, 3, 2, 1, 0][k % 7]
        if j >= C - cut: return None
        if j == C - cut - 1: return -1.3, None
    if f == 'bottom': return None
    return pat_cloth(m, f, i, j, A, C, s)


def pat_fur(m, f, i, j, A, C, s):
    # strand detail comes from micro(); the pattern only cuts the shaggy hem
    if f in ('top', 'bottom'): return 0, None
    d = 0
    if m.o.get('shag') and f in SIDES and C >= 3:
        if j == C - 1 and (i + s) % 2 == 0: return None
        if j == C - 2 and (i + s) % 4 == 1: return None
    return d, None


def pat_leather(m, f, i, j, A, C, s):
    if f in SIDES and A >= 4 and C >= 4:
        if (j == 1 or j == C - 2) and 0 < i < A - 1 and i % 2 == 1: return 1.4, None
        if (i == 1 or i == A - 2) and 1 < j < C - 2 and j % 2 == 1: return 1.4, None
    if hsh(i, j, s) % 31 == 0: return .8, None
    if hsh(i, j, s + 1) % 37 == 0: return -.8, None
    return 0, None


def pat_metal(m, f, i, j, A, C, s):
    d = 0
    if f in SIDES:
        if C >= 3: d += 1.3 if j == 0 else -1.4 if j == C - 1 else 0
        if A >= 4 and C >= 3 and (i in (1, A - 2)) and (j in (1, C - 2)): return 2.4, None
        if A >= 4 and C >= 4 and (i in (1, A - 2)) and (j in (2, C - 1)): d -= 1
        if (i - j + s) % 6 == 0: d += .8
    else:
        d += .5 if (i + j) % 5 == 0 else 0
    return d, None


def pat_gold(m, f, i, j, A, C, s):
    d = 0
    if f in SIDES and C >= 3: d += 1.2 if j == 0 else -1.2 if j == C - 1 else 0
    if (i - j) % 3 == 0: d += .9
    elif (i + j + s) % 4 == 0: d -= .6
    return d, None


def pat_bone(m, f, i, j, A, C, s):
    if f in ('top', 'bottom'): return (.6 if f == 'top' else 0), None
    p = m.o.get('ring', 4)
    if C >= p and j % p == p - 1: return -1.1, None
    if C >= p and j % p == 0: return .5, None
    if A >= 6 and C <= 3:   # long horizontal struts carry rings along their length
        if i % p == p - 1: return -1.1, None
        if i % p == 0: return .5, None
    return 0, None


def pat_porcelain(m, f, i, j, A, C, s):
    if f == 'front' and A >= 3 and i == 1 and 0 < j < C - 2: return 1, None
    return 0, None


def pat_membrane(m, f, i, j, A, C, s):
    if f in SIDES and C >= 4:
        cut = [0, 2, 1, 3, 0, 1, 2, 4, 1][(i * 4 + s) % 9]
        cut = min(cut, C // 2)
        if j >= C - cut: return None
        if j > 2 and j < C - cut - 1 and hsh(i, j, s) % 13 == 0: return None
        if j == C - cut - 1: return -1.4, None
    if f in ('front', 'back'):
        if i % 4 == 1: return -1.1, None
        return (.5 - 1.2 * j / max(1, C)), None
    return 0, None


def pat_glow(m, f, i, j, A, C, s):
    if A <= 2 or C <= 2: return 1.2, None
    dist = min(i, A - 1 - i, j, C - 1 - j)
    return (2.2 if dist >= 1 else 0), None


def pat_void(m, f, i, j, A, C, s):
    return (.8 if (i * 3 + j * 5 + s) % 11 == 0 else 0), None


def pat_chain(m, f, i, j, A, C, s):
    return (1.4 if (i + j + s) % 2 == 0 else -1.6), None


def pat_flame(m, f, i, j, A, C, s):
    if f == 'bottom': return 0, rgb('ffe68a')
    if f == 'top': return (None if (i + j + s) % 2 else (0, rgb('ff7a1e')))
    if j == 0 and (i + s) % 2 == 1: return None
    r = j / max(1, C - 1)
    col = 'ff4a12' if r < .34 else 'ff9a1e' if r < .7 else 'ffe27a'
    return 0, rgb(col)


def pat_wood(m, f, i, j, A, C, s):
    if f in SIDES and A >= 2 and (i + s) % 3 == 0: return -.9, None
    if f in SIDES and A < 2 and j % 3 == 0: return -.8, None
    return 0, None


def pat_hair(m, f, i, j, A, C, s):
    if f == 'top': return 0, None
    return (.6 if j == 0 else 0), None


def pat_lace(m, f, i, j, A, C, s):
    if f in SIDES and C >= 2 and A >= 3 and j == C - 1 and i % 2 == 1: return None
    return (1 if (i + j) % 2 == 0 else -.6), None


def pat_cage(m, f, i, j, A, C, s):
    if f in SIDES and i % 2 == 1 and 0 < j < C - 1: return None
    if f == 'top' and 0 < i < A - 1 and 0 < j < C - 1: return None
    return pat_metal(m, f, i, j, A, C, s)


def pat_skin(m, f, i, j, A, C, s):
    return 0, None


PATS = {k[4:]: v for k, v in globals().items() if k.startswith('pat_')}

# ---------------------------------------------------------------- micro detail
# Every non-emissive pixel gets a material-specific grain on top of its pattern: fur clumps, cloth
# weave, leather grain, brushed and scratched metal, bone pores, stone grit. Edges get a top-left
# rim light, worn chips and ambient occlusion, and lower faces collect dirt. Levels are quantized
# to half steps so each material reads in 4-6 tones instead of 2-3.

KIND = dict(fur='fur', hair='hair', skin='skin', cloth='cloth', tatter='cloth', scallop='cloth', dune='cloth', lace='cloth', stars='cloth',
            ember='cloth', leather='leather', metal='metal', cage='metal', chain='metal', magma='metal', gold='gold', bone='bone',
            porcelain='porcelain', stone='stone', charred='stone', ash='stone', glass='glass', ice='glass', membrane='membrane', hide='hide',
            ring='flesh', wood='wood', plain='skin', void='void')
DIRTY = {'fur', 'hair', 'cloth', 'leather', 'metal', 'bone', 'stone', 'hide', 'skin', 'wood'}


def blend(c, t, a):
    t = rgb(t)
    return tuple(int(round(c[k] + (t[k] - c[k]) * a)) for k in range(3))


def lum(c):
    c = rgb(c)
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def fur_strands(i, j, s, period=3, band=3):
    """Clumps of strands, staggered row bands: lit left strand, dark right strand, a shadow under
    each clump tip and a bright tip pixel, varied per clump."""
    off = (j // band) * 2 + s
    pos = (i + off) % period
    jj = j % band
    d = [.8, .15, -.7][pos] if period == 3 else [.6, -.6][pos]
    if jj == band - 1 and pos != 0: d -= .9
    if jj == 0 and pos == 0: d += .4
    d += ((hsh((i + off) // period, j // band, s) % 3) - 1) * .35
    return d


def micro(m, f, i, j, A, C, s, deco=False):
    """(level delta, tint or None) for one pixel of material m."""
    if m.emit: return 0., None
    k = m.o.get('kind') or KIND.get(m.pat, 'skin')
    g = m.o.get('grain', 1.6) * (1.7 if lum(m.base) < 50 else 1.3 if lum(m.base) < 80 else 1.)
    if m.pat in ('stars', 'void'): g *= .45
    h = hsh(i + 3, j + 5, s + 77)
    side = f in SIDES
    d, tint = 0., None
    if k in ('fur', 'hair'):
        if side or f == 'top':
            a, b = (i, j) if side else (j, i)
            d = fur_strands(a, b, s, 3 if k == 'fur' else 2, 3 if k == 'fur' else 4) * (.9 if k == 'fur' else .7)
            if d > .7: tint = ('e8dcc0', .14)
            elif d < -.9: tint = ('1a1430', .2)
    elif k == 'porcelain':
        d = ((hsh(i // 2, j // 2, s) % 5) - 2) * .1
        if min(A, C) >= 3 and vgap(i, j, s + 2, 4) < .38: d -= 1.1
    elif k == 'skin':
        d = ((hsh(i // 3, j // 3, s) % 7) - 3) * .16 + ((hsh(i // 2, j // 2, s) % 5) - 2) * .1
        if A * C >= 64:
            if vgap(i, j, s + 4, 6) < .32: tint = ('4a2a5a', .3)
            if hsh(i // 3, j, s + 8) % 13 == 0: d += .7
        if side and hsh(i // 3, j, s + 5) % 9 == 0: d -= .8
        elif side and hsh(i // 3, j + 1, s + 5) % 9 == 0: d += .4
        if h % 23 == 0: d -= .7
        elif h % 41 == 0: d += .55
        if h % 97 == 1: tint = ('6a2a2a', .35)
    elif k == 'cloth':
        d = ((i + j) % 2) * .3 - .15 + ((hsh(i // 3, j // 2, s) % 5) - 2) * .12
        if side and (i + s) % 5 == 0 and h % 4: d -= .3
        if side and A >= 3 and C >= 4:
            fc = (i + s + (j // 5)) % 4
            d += (.75, .1, -.75, -.35)[fc]
            if C >= 6 and j == C - 2 and i % 2 == 0: d += .9
        elif f == 'top' and A >= 3 and C >= 3:
            d += (.5, 0, -.5)[(i + j // 2 + s) % 3]
        if side and j % 4 == 3 and h % 3: d -= .35
        if h % 29 == 0: d += .6
        if side and C >= 5 and j == C - 1 and (i + s) % 2 == 0: d -= .6
    elif k == 'leather':
        d = ((hsh(i // 2, j, s) % 5) - 2) * .2
        if side and A >= 4 and C >= 4 and i in (1, A - 2) and j % 2 == 0 and 0 < j < C - 1: d += 1.1
        if hsh(i // 3, j, s) % 11 == 0: d -= .75
        if h % 29 == 0: d += .8
    elif k == 'metal':
        d = ((hsh(0, j, s) % 5) - 2) * .17 + (hsh(i // 4, j, s) % 7 == 0) * .45
        if side and C >= 5 and A >= 2:
            r = (j + s) % 4
            if r == 3 and 0 < j < C - 1: d -= 1.1 if not (i % 4 == 1 and A >= 4) else -1.6
            elif r == 0 and j > 0: d += .6
            if A >= 6 and i == A // 2 and r != 0: d -= .7
        if (i + 2 * j + s) % 13 == 0 and h % 2: d += .9
        if h % 31 == 0: d -= .9
        if lum(m.base) < 90 and side and j > C / 2 and h % 13 == 0: tint = ('8a4a2a', .45)
    elif k == 'gold':
        d = .45 if (i + j + s) % 4 == 0 else 0
        if side and C >= 3: d += (.6, 0, -.4)[j % 3]
        if h % 19 == 0: d -= .8
        if h % 43 == 0: d += 1
    elif k == 'bone':
        if h % 9 == 0: d -= .85
        if side and (i + s) % 3 == 0 and h % 3: d -= .3
        if hsh(i, j // 3, s) % 23 == 0: d -= .9
        d += ((hsh(i // 2, j // 3, s) % 5) - 2) * .12
        if side and j > C * .6 and (i + j) % 3 == 0: tint = ('8a7050', .22)
    elif k == 'stone':
        d = (-.4 if h % 5 == 0 else .35 if h % 7 == 0 else 0) + ((hsh(i // 2, j // 2, s) % 5) - 2) * .12
    elif k == 'glass':
        if h % 37 == 0: d += 1.2
        elif h % 29 == 0: d -= .6
    elif k == 'membrane':
        if min(A, C) >= 3 and vgap(i, j, s + 6, 5) < .4: d -= .9
        elif h % 11 == 0: d += .5
        d += ((hsh(i // 2, j // 2, s) % 5) - 2) * .15
        if h % 31 == 0: d += .6
    elif k == 'hide':
        d = ((hsh(i // 2, j // 2, s) % 5) - 2) * .18
        if side:
            rr = (j + (i // 3 + s) % 2) % 4
            d += (.6, .2, -.2, -.7)[rr]
            vx = (hsh(j // 3, 7, s) % max(1, A)) if A > 2 else -1
            if i == vx or i == vx + (j % 3 == 1): tint = ('3a0612', .4)
        if side and (i + j + 3 * s) % 11 == 0 and hsh(i // 4, j // 4, s) % 3 == 0: tint = ('d07882', .55)
        if h % 27 == 0: d -= .7
    elif k == 'flesh':
        if h % 19 == 0: d += 1.1
        elif h % 23 == 0: d -= .6
        d += ((hsh(i // 2, j, s) % 3) - 1) * .15
    elif k == 'wood':
        d = ((hsh(i, 0, s) % 5) - 2) * .22 + (.5 if (j + hsh(i, 1, s)) % 7 == 0 else 0)
        if h % 37 == 0: d -= .9
    elif k == 'void':
        if h % 53 == 0: d += .8
    d *= g
    if deco: return d * .55, None
    if A * C >= 48 and k in DIRTY and hsh(i // 3, j // 3, s + 11) % 13 == 0 and h % 2:
        tint = (m.o.get('stain', '3b2c22'), .28)
    # edges: top-left rim light, worn chips, ambient occlusion where faces meet
    if side and A >= 3 and C >= 3:
        if j == 0 and i == 0: d += .6
        if i == 0: d += .25
        if i == A - 1: d -= .3
        if j >= C - 2: d -= .45 if j == C - 1 else .2
        if (i in (0, A - 1) or j == 0) and h % 5 == 0: d += .7
        if k in DIRTY and C >= 6 and j > C * .7 and h % 3 == 0:
            tint = (m.o.get('dirt', '3b2c22'), .18 + .35 * (j - C * .7) / (C * .3))
    elif f == 'top' and A >= 3 and C >= 3:
        if i == 0 or j == 0: d += .35
        if (i in (0, A - 1) or j in (0, C - 1)) and h % 4 == 0: d += .5
    return d, tint


def q(v): return round(v * 2) / 2


class Face:
    """A face of a box on the texture, addressed in the viewer's orientation (i right, j down)."""

    def __init__(self, img, x0, y0, w, h, mat, glow=None, f='front', seed=0):
        self.img, self.x0, self.y0, self.w, self.h, self.mat, self.glow = img, x0, y0, w, h, mat, glow
        self.f, self.seed, self.at = f, seed, (0, 0)

    def grain(self, m, lvl):
        """A level colour painted by a deco keeps the material's grain (at reduced strength)."""
        d, tint = micro(m, self.f, self.at[0], self.at[1], self.w, self.h, self.seed, True)
        c = shade(m.base, q(lvl + d))
        return blend(c, *tint) if tint else c

    def col(self, c):
        if isinstance(c, (int, float)): return self.grain(self.mat, c)
        if isinstance(c, Mat): return self.grain(c, 0)
        if isinstance(c, tuple) and len(c) == 2 and isinstance(c[0], Mat): return self.grain(c[0], c[1])
        return rgb(c)

    def emits(self, c):
        if isinstance(c, Lit): return True
        if isinstance(c, (int, float)): return self.mat.emit
        if isinstance(c, Mat): return c.emit
        if isinstance(c, tuple) and len(c) == 2 and isinstance(c[0], Mat): return c[0].emit
        return False

    def px(self, i, j, c, keep=False):
        if i < 0: i += self.w
        if j < 0: j += self.h
        if not (0 <= i < self.w and 0 <= j < self.h): return
        p = (self.x0 + i, self.y0 + j)
        if keep and self.img.getpixel(p)[3] == 0: return
        self.at = (i, j)
        col = (0, 0, 0, 0) if c is None else self.col(c) + (255,)
        self.img.putpixel(p, col)
        if self.glow is not None: self.glow.putpixel(p, col if c is not None and self.emits(c) else (0, 0, 0, 0))

    def rect(self, i, j, w, h, c, keep=False):
        for a in range(w):
            for b in range(h): self.px(i + a, j + b, c, keep)

    def lvl(self, i, j, d):
        """Darken or lighten an existing pixel by d ramp levels of its material."""
        if not (0 <= i < self.w and 0 <= j < self.h): return
        p = (self.x0 + i, self.y0 + j)
        r, g, b, a = self.img.getpixel(p)
        if a:
            c = shade((r, g, b), d) + (255,)
            self.img.putpixel(p, c)
            if self.glow is not None and self.glow.getpixel(p)[3]: self.glow.putpixel(p, c)

# ---------------------------------------------------------------- animation curves


def hermite(ts, vs, loop):
    """Monotone cubic (Fritsch-Carlson) through the keys. One-shot clips ease out of and into rest;
    loops wrap their tangents around."""
    T, V = list(ts), list(vs)
    assert all(b > a for a, b in zip(T, T[1:])), ts
    if loop:
        if len(T) > 1 and T[-1] >= 1 - 1e-9 and T[0] <= 1e-9: T.pop(); V.pop()
        k = min(2, len(T))
        T = [t - 1 for t in T[-k:]] + T + [t + 1 for t in T[:k]]
        V = V[-k:] + V + V[:k]
    if len(T) == 1: return lambda t: V[0]
    h = [T[i + 1] - T[i] for i in range(len(T) - 1)]
    d = [(V[i + 1] - V[i]) / h[i] for i in range(len(h))]
    m = [0.] * len(T)
    for i in range(1, len(T) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(t):
        if t <= T[0]: return V[0]
        if t >= T[-1]: return V[-1]
        i = max(0, min(len(h) - 1, next(k for k in range(len(h)) if t <= T[k + 1])))
        u = (t - T[i]) / h[i]
        u2, u3 = u * u, u * u * u
        return ((2 * u3 - 3 * u2 + 1) * V[i] + (u3 - 2 * u2 + u) * h[i] * m[i] + (-2 * u3 + 3 * u2) * V[i + 1]
                + (u3 - u2) * h[i] * m[i + 1])
    return f


def thin(s, tol):
    """Indices of the samples to keep so linear playback stays within tol degrees (Douglas-Peucker)."""
    n = len(s[0]) - 1
    keep = {0, n}
    stack = [(0, n)]
    while stack:
        a, b = stack.pop()
        if b - a < 2: continue
        worst, at = 0, None
        for k in range(a + 1, b):
            u = (k - a) / (b - a)
            e = max(abs(s[ax][a] + (s[ax][b] - s[ax][a]) * u - s[ax][k]) for ax in range(3))
            if e > worst: worst, at = e, k
        if worst > tol:
            keep.add(at); stack += [(a, at), (at, b)]
    return sorted(keep)


def punch(keys, t_hit):
    """Insert an overshoot after the hit key (motion carried on 18% past it) and a settle 10% past rest
    late in the recovery."""
    keys = list(keys)
    i = min(range(len(keys)), key=lambda k: abs(keys[k][0] - t_hit))
    if 0 < i < len(keys) - 1:
        (t0, a), (t1, b), (t2, c) = keys[i - 1], keys[i], keys[i + 1]
        if t2 - t1 >= .07:
            over = {k: tuple(b.get(k, (0, 0, 0))[x] + .18 * (b.get(k, (0, 0, 0))[x] - a.get(k, (0, 0, 0))[x]) for x in range(3))
                    for k in set(a) | set(b)}
            keys.insert(i + 1, (t1 + min(.05, (t2 - t1) / 3), over))
    t, last = keys[-2]
    if last and 1 - t >= .12:
        keys.insert(len(keys) - 1, (t + (1 - t) * .6, {k: tuple(-.1 * v for v in p) for k, p in last.items()}))
    return keys


def wave(t, cycles=1, phase=0.):
    return math.sin(2 * math.pi * (t * cycles + phase))


def life(amp=1., look=6., arms=('armL', 'armR'), extra=None):
    """Procedural idle layer: breathing in the chest, a weight shift in the hips, the head looking
    about on a different phase, arms drifting a little behind the breath."""
    def f(t):
        p = {'chest': (1.8 * amp * wave(t), 0, .8 * amp * wave(t, 1, .3)), 'body': (0, 0, 1.1 * amp * wave(t, 1, .25)),
             'head': (-1.2 * amp * wave(t, 1, .12) + .8 * wave(t, 2, .4), look * wave(t, 1, .35), .3 * look * wave(t, 1, .6))}
        for a in arms: p[a] = mirror(1 if a.endswith('L') else -1, (2 * amp * wave(t, 1, .2), 0, 1.6 * amp * wave(t, 1, .2)))
        return merge(p, extra(t)) if extra else p
    return f


_tendrils = ['tendril%d%s' % (q, t) for q in range(5) for t in ('', 'a', 'b')]
BOSS_FX = {
    'boss_seraph': dict(springs=[(['hemF', 'hemB', 'hemL', 'hemR'], 1.8, .35, (1, 0, 1), 30),
                                 (['wingAL3', 'wingAR3', 'wingBL3', 'wingBR3', 'wingAL2', 'wingAR2'], 2.6, .3, (0, 1, 1), 18),
                                 (['handL', 'handR'], 2.8, .35, (1, 0, 1), 20)], life=dict(amp=.8, look=5)),
    'boss_maren': dict(springs=[(['capeL', 'capeR', 'capeL2', 'capeR2'], 1.7, .32, (1, 0, 1), 35), (['skirt2', 'skirt3'], 2.2, .35, (1, 0, 1), 18),
                                (['handL', 'handR'], 3, .35, (1, 0, 1), 20)], life=dict(amp=.9, look=7)),
    'boss_hrodulf': dict(springs=[(['tail', 'tail2'], 1.8, .3, (1, 1, 0), 30), (['jaw'], 3.5, .3, (1, 0, 0), 22), (['handL', 'handR'], 2.6, .4, (1, 0, 1), 18)],
                         life=dict(amp=1.5, look=5, arms=())),
    'boss_aldric': dict(springs=[(['coatB', 'coatL', 'coatR'], 1.8, .35, (1, 0, 1), 30), (['handL'], 2.8, .4, (1, 0, 1), 15)], life=dict(amp=.9, look=6)),
    'boss_gorged': dict(springs=[(['belly'], 2.4, .16, (1, 0, 1), 14), (['jaw'], 3, .25, (1, 0, 0), 25), (['wingL', 'wingR'], 2.4, .3, (1, 1, 1), 25),
                                 (['handL', 'handR'], 2.4, .3, (1, 0, 1), 22)], life=dict(amp=1.6, look=5)),
    'boss_fenrath': dict(springs=[(['tail', 'tail2'], 2, .28, (1, 1, 0), 30), (['jaw'], 3.6, .3, (1, 0, 0), 22), (['chain'], 1.8, .18, (1, 0, 1), 45)],
                         life=dict(amp=1.3, look=7, arms=())),
    'boss_kael': dict(springs=[(['coatB', 'coatL', 'coatR'], 1.8, .35, (1, 0, 1), 30), (['flame'], 3.4, .25, (1, 0, 1), 30), (['handL'], 2.8, .4, (1, 0, 1), 15)],
                      life=dict(amp=.8, look=8)),
    'boss_vharn': dict(springs=[(['capeL', 'capeR', 'capeL2', 'capeR2'], 1.5, .32, (1, 0, 1), 35), (['tassetL', 'tassetR'], 2.4, .35, (1, 0, 1), 20)],
                       life=dict(amp=1.2, look=5)),
    'boss_bjarnulf': dict(springs=[(['capeL', 'capeR', 'capeL2', 'capeR2'], 1.6, .32, (1, 0, 1), 35), (['tassetF', 'tassetB'], 2.2, .35, (1, 0, 1), 20),
                                   (['jaw'], 3.2, .3, (1, 0, 0), 22), (['horn'], 2.6, .3, (1, 0, 1), 25)], life=dict(amp=1.3, look=5)),
    'boss_nyx': dict(springs=[(_tendrils, 1.4, .3, (1, 0, 1), 30), (['shroudF', 'shroudB'], 1.8, .35, (1, 0, 1), 30), (['lantern'], 2, .2, (1, 0, 1), 35)],
                     life=dict(amp=.8, look=6)),
}


# ---------------------------------------------------------------- rig builder


class Rig:
    def __init__(self, name, seed):
        self.name, self.rng = name, random.Random(seed)
        self.bones, self.outline, self.specs, self.anims, self.base = {}, [], [], [], {}
        self.parent, self.follow = {}, {}

    def uid(self): return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    def bone(self, n, pivot, parent=None):
        assert n not in self.bones, n
        obj = dict(name=n, uuid=self.uid(), origin=[float(v) for v in pivot], rotation=[0, 0, 0], color=0,
                   children=[], visibility=True, export=True, isOpen=True)
        self.bones[n] = obj
        self.parent[n] = parent
        (self.bones[parent]['children'] if parent else self.outline).append(obj)

    def spring(self, names, hz=2.2, zeta=.35, w=(1, 0, 1), cap=40):
        """Secondary motion: these bones lag behind the motion they inherit and settle on a damped
        spring (capes, hems, tails, hair, jaws, chains). Applied to every clip at authoring time."""
        for n in names:
            assert n in self.bones, (self.name, n)
            self.follow[n] = (hz, zeta, w, cap)

    def box(self, bone, mat, x, y, z, w, h, d, deco=None):
        """Box centred on x and z with its bottom at y, in Blockbench pixels (y up, front is -z)."""
        assert bone in self.bones, bone
        assert all(isinstance(v, int) and v >= 1 for v in (w, h, d)), (bone, w, h, d)
        self.specs.append(dict(bone=bone, mat=mat, frm=[x - w / 2, y, z - d / 2], to=[x + w / 2, y + h, z + d / 2],
                               size=(w, h, d), deco=deco))

    def sym(self, fn):
        for s, k in ((-1, 'R'), (1, 'L')): fn(s, k)

    # -- animation
    def clip(self, name, length, keys, loop=False, layer=None):
        """keys: list of (fraction, {bone: (x, y, z)}); a bone missing from a key rests at zero.
        The key poses are eased with a monotone cubic (holds stay still, no accidental overshoot),
        an optional layer(t) adds procedural motion (breathing, flicker), the spring bones get their
        lag and settle, and the result is baked to dense linear keys PactModel can play."""
        fx = BOSS_FX.get(self.name)
        if fx and not self.follow:
            for names, hz, zeta, w, cap in fx['springs']: self.spring(names, hz, zeta, w, cap)
        if fx and name == 'idle' and layer is None: layer = life(**fx.get('life', {}))
        if fx and name == 'strike': keys = punch(keys, .6)
        n = max(12, min(96, round(length * 24)))
        ts = [k / n for k in range(n + 1)]
        series = {}

        def put(b, k, v):
            s = series.setdefault(b, [[0.] * (n + 1) for _ in range(3)])
            for ax in range(3): s[ax][k] += v[ax]
        names = {b for _, p in keys for b in p}
        for b in sorted(names):
            assert b in self.bones, (self.name, name, b)
            for ax in range(3):
                f = hermite([t for t, _ in keys], [p.get(b, (0, 0, 0))[ax] for _, p in keys], loop)
                s = series.setdefault(b, [[0.] * (n + 1) for _ in range(3)])
                for k, t in enumerate(ts): s[ax][k] = f(t)
        if layer:
            for k, t in enumerate(ts):
                for b, v in layer(t).items():
                    assert b in self.bones, (self.name, name, b)
                    put(b, k, v)
        if self.follow: self.settle(series, ts, length, loop)
        if name == 'idle':
            for b, v in self.base.items():
                for k in range(n + 1): put(b, k, v)
        a = dict(uuid=self.uid(), name=name, length=length, loop='loop' if loop else 'once', snapping=20, animators={})
        for b in [b for b in self.bones if b in series]:
            s = series[b]
            if all(abs(v) < .05 for ax in s for v in ax): continue
            frames = [dict(channel='rotation', uuid=self.uid(), time=round(length * ts[k], 4), interpolation='linear',
                           data_points=[dict(x=str(round(s[0][k], 2)), y=str(round(s[1][k], 2)), z=str(round(s[2][k], 2)))])
                      for k in thin(s, .35)]
            a['animators'][self.bones[b]['uuid']] = dict(name=b, type='bone', keyframes=frames)
        self.anims.append(a)

    def settle(self, series, ts, length, loop):
        """Run every spring bone in hierarchy order: its world angle (the sum of its own and its
        ancestors' rotations, per axis) chases the authored one on a damped spring."""
        n = len(ts) - 1
        zero = [[0.] * (n + 1) for _ in range(3)]

        def chain(b):
            out = []
            while b: out.append(b); b = self.parent[b]
            return out
        for b in self.bones:
            if b not in self.follow: continue
            hz, zeta, w, cap = self.follow[b]
            om = 2 * math.pi * hz
            anc = chain(b)
            off = [[0.] * (n + 1) for _ in range(3)]
            for ax in range(3):
                if not w[ax]: continue
                tgt = [sum(series.get(a, zero)[ax][k] for a in anc) for k in range(n + 1)]
                if max(tgt) - min(tgt) < .01: continue
                sub = 8
                dt = length / n / sub
                x, v = tgt[0], 0.
                for rep in range(3 if loop else 1):
                    for k in range(n):
                        for q in range(sub):
                            g = tgt[k] + (tgt[k + 1] - tgt[k]) * (q + 1) / sub
                            v += (om * om * (g - x) - 2 * zeta * om * v) * dt
                            x += v * dt
                        if rep == (2 if loop else 0):
                            d = max(-cap, min(cap, (x - tgt[k + 1]) * w[ax]))
                            if not loop: d *= min(1., (1 - ts[k + 1]) / .15) ** 2 if ts[k + 1] > .85 else 1
                            off[ax][k + 1] = d
                if loop: off[ax][0] = off[ax][n]
            s = series.setdefault(b, [[0.] * (n + 1) for _ in range(3)])
            for ax in range(3):
                for k in range(n + 1): s[ax][k] += off[ax][k]

    def attack(self, name, keys, accent=True):
        """A one-shot boss clip. accent adds a follow-through overshoot just after the hit and a
        small settle past rest during the recovery, so blows land with weight."""
        if accent: keys = punch(keys, PEAK[name][1])
        self.clip(name, TICKS[name] / 20, keys)

    # -- proportions
    def reshape(self, S, D=None, ground=('leg', 'shin', 'hock', 'foot')):
        """Re-proportion a finished rig without redrawing it. S maps a bone-name prefix (longest prefix wins) to the (x, y, z) factors
        its boxes grow by about the bone's own pivot, so a leg that hangs below its hip gets longer and an arm below its shoulder
        gets longer; every pivot follows its parent's transformed geometry, so the joints stay joined. Root bones are lifted by D
        (a prefix map) or, for the ground chain, by whatever puts the lowest foot box back where it was; all other roots move with it.
        Box sizes are rounded to whole pixels, so the texture is simply painted again at the new size."""
        def scale(n):
            best = max((k for k in S if n.startswith(k)), key=len, default=None)
            return S[best] if best else (1, 1, 1)
        P0 = {n: tuple(b['origin']) for n, b in self.bones.items()}
        order = list(self.bones)
        assert all(self.parent[n] is None or order.index(self.parent[n]) < order.index(n) for n in order)

        def solve(lift):
            piv, tf = {}, {}
            for n in order:
                par = self.parent[n]
                if par is None:
                    d = lift if n.startswith(ground) else (D or {}).get(n, lift)
                    piv[n] = tuple(P0[n][i] + d[i] for i in range(3))
                else:
                    piv[n] = tf[par](P0[n])
                sn, p0, pn = scale(n), P0[n], piv[n]
                tf[n] = (lambda sn, p0, pn: lambda p: tuple(pn[i] + sn[i] * (p[i] - p0[i]) for i in range(3)))(sn, p0, pn)
            return piv, tf
        low0 = min(sp['frm'][1] for sp in self.specs if sp['bone'].startswith(ground))
        piv, tf = solve((0, 0, 0))
        low1 = min(tf[sp['bone']]([(sp['frm'][i] + sp['to'][i]) / 2 for i in range(3)])[1] - max(1, round(sp['size'][1] * scale(sp['bone'])[1])) / 2
                   for sp in self.specs if sp['bone'].startswith(ground))
        piv, tf = solve((0, low0 - low1, 0))
        for sp in self.specs:
            sc = scale(sp['bone'])
            c = tf[sp['bone']]([(sp['frm'][i] + sp['to'][i]) / 2 for i in range(3)])
            size = tuple(max(1, round(sp['size'][i] * sc[i])) for i in range(3))
            sp['size'] = size
            sp['frm'] = [c[i] - size[i] / 2 for i in range(3)]
            sp['to'] = [c[i] + size[i] / 2 for i in range(3)]
        for n in order:
            self.bones[n]['origin'] = [float(v) for v in piv[n]]

    # -- output
    def save(self, write=True):
        assert 'head' in self.bones and 'body' in self.bones
        tex = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        self.glow = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        uvs, order = {}, []
        for k, sp in enumerate(self.specs):
            w, h, d = sp['size']
            key = (sp['mat'].name, w, h, d) if sp['deco'] is None else ('deco', k)
            sp['key'] = key
            if key not in uvs: uvs[key] = None; order.append((key, sp))
        order.sort(key=lambda e: (-(e[1]['size'][1] + e[1]['size'][2]), -2 * (e[1]['size'][0] + e[1]['size'][2])))
        x = y = rowh = 0
        used = [[False] * 256 for _ in range(256)]
        for key, sp in order:
            w, h, d = sp['size']
            W, H = 2 * (w + d), h + d
            if x + W > 256: x, y, rowh = 0, y + rowh + 1, 0
            assert y + H <= 256 and W <= 256, (self.name, 'texture full')
            uvs[key] = (x, y)
            u, v = x, y
            regions = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'left': (u, v + d, d, h),
                       'front': (u + d, v + d, w, h), 'right': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}
            for X, Y, A, C in regions.values():
                for i in range(A):
                    for j in range(C):
                        assert not used[Y + j][X + i], (self.name, 'uv overlap', key)
                        used[Y + j][X + i] = True
            self.paint(tex, regions, sp)
            x += W + 1
            rowh = max(rowh, H)
        el = []
        for k, sp in enumerate(self.specs):
            w, h, d = sp['size']
            u, v = uvs[sp['key']]
            faces = {a: {'uv': b, 'texture': 0} for a, b in zip(
                ['north', 'east', 'south', 'west', 'up', 'down'],
                [[u + d, v + d, u + d + w, v + d + h], [u, v + d, u + d, v + d + h], [u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h],
                 [u + d + w, v + d, u + 2 * d + w, v + d + h], [u + d + w, v + d, u + d, v], [u + d + 2 * w, v, u + d + w, v + d]])}
            obj = dict(name=f"{sp['bone']}_{k}", type='cube', uuid=self.uid(), origin=self.bones[sp['bone']]['origin'],
                       box_uv=True, uv_offset=[u, v], faces=faces, rotation=[0, 0, 0], color=k % 8,
                       **{'from': sp['frm'], 'to': sp['to']})
            self.bones[sp['bone']]['children'].append(obj['uuid'])
            el.append(obj)
        buf = io.BytesIO()
        tex.save(buf, 'PNG')
        n = self.name
        obj = dict(meta=dict(format_version='4.10', model_format='free', box_uv=True), name=n,
                   resolution=dict(width=256, height=256), elements=el, outliner=self.outline, animations=self.anims,
                   textures=[dict(name=n + '.png', id='0', uuid=self.uid(), width=256, height=256, uv_width=256,
                                  uv_height=256, relative_path=n + '.png',
                                  source='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode(), internal=True)])
        if write:
            (BB / (n + '.bbmodel')).write_text(json.dumps(obj))
            gp = ASSETS / 'textures/entity' / (n + '_glow.png')
            if self.glow.getbbox(): gp.parent.mkdir(parents=True, exist_ok=True); self.glow.save(gp)
            elif gp.exists(): gp.unlink()
        lo = min(sp['frm'][1] for sp in self.specs)
        hi = max(sp['to'][1] for sp in self.specs)
        lit_px = sum(self.glow.getchannel('A').histogram()[1:])
        print(f"{n}: {len(el)} cubes, {len(self.bones)} bones, rest height {lo:g}..{hi:g}, texture rows {y + rowh}/256, glow px {lit_px}")

    def paint(self, tex, regions, sp):
        m, (w, h, d) = sp['mat'], sp['size']
        seed = int(sp['frm'][0] * 3 + sp['frm'][1] * 7 + sp['frm'][2] * 5) & 7
        for f, (X, Y, A, C) in regions.items():
            for i in range(A):
                for j in range(C):
                    lvl = FACE_LVL[f]
                    if f in SIDES:
                        if C >= 3: lvl += .9 if j == 0 else -.8 if j == C - 1 else 0
                        if C >= 6: lvl += .5 - 1.0 * j / (C - 1)
                        if A >= 4 and f in ('front', 'back'): lvl += .4 if i == 0 else -.4 if i == A - 1 else 0
                    elif A >= 3 and C >= 3:
                        lvl += .5 if (i == 0 or j == 0) else -.4 if (i == A - 1 or j == C - 1) else 0
                    r = PATS[m.pat](m, f, i, j, A, C, seed)
                    if r is None: continue
                    dl, col = r[:2]
                    if col: c = rgb(col)
                    else:
                        md, tint = micro(m, f, i, j, A, C, seed)
                        c = shade(m.base, q(lvl + dl + md))
                        if tint: c = blend(c, *tint)
                    tex.putpixel((X + i, Y + j), c + (255,))
                    if m.emit or isinstance(col, Lit) or (len(r) > 2 and r[2]): self.glow.putpixel((X + i, Y + j), c + (255,))
        if sp['deco']:
            for f, fn in sp['deco'].items():
                X, Y, A, C = regions[f]
                fn(Face(tex, X, Y, A, C, m, self.glow, f, seed))

# ---------------------------------------------------------------- shared helpers


def mirror(s, pose):
    """Pose for side s from a pose authored for the L side (s=+1): y and z flip sign."""
    return (pose[0], pose[1] * s, pose[2] * s)


def sides(prefix, pose, extra=()):
    """{prefixR: mirrored pose, prefixL: pose} for an L-authored pose."""
    return {prefix + k: mirror(s, pose) for s, k in ((-1, 'R'), (1, 'L'))}


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            if k in out: out[k] = tuple(out[k][i] + v[i] for i in range(3))
            else: out[k] = v
    return out


def shake(pose, amt, axis=0):
    """The same pose with a small offset on one axis, used to make held telegraphs tremble."""
    out = {}
    for k, v in pose.items():
        v = list(v)
        v[axis] += amt
        out[k] = tuple(v)
    return out


def grad_fill(F, c0, c1):
    for j in range(F.h):
        for i in range(F.w): F.px(i, j, c0 if j < F.h / 2 else c1, keep=True)


# ---------------------------------------------------------------- 1. The Hollow Seraph

def seraph():
    r = Rig('boss_seraph', 101)
    ivory = Mat('ivory', 'e6dcc4', 'cloth', stitch='c9a95a')
    rag = Mat('rag', 'ddd2b8', 'tatter')
    lining = Mat('lining', '3c2a5c', 'cloth')
    bone = Mat('bone', 'd6c8a2', 'bone')
    strut = Mat('strut', 'cbbb92', 'bone', ring=3)
    porc = Mat('porc', 'f4efe6', 'porcelain')
    core = Mat('core', '8f58e8', 'glow')
    hot = Mat('hot', 'c9a6ff', 'glow')
    void = Mat('void', '15101e', 'void')
    gold = Mat('gold', 'd8b25c', 'gold')
    halo = Mat('halo', 'e0bc66', 'gold', emit=True)
    plume = Mat('plume', 'efe7d4', 'cloth', fold=.3, period=2)
    covert = Mat('covert', '6a3ca8', 'cloth', fold=.4, period=2)
    violet = Mat('violet', '7a4cc4', 'cloth')
    # ---- a tall regal figure: a long robe, a hollow ribcage under a gold-trimmed yoke, a crowned hood and a great halo
    r.bone('body', (0, 24, 0))
    r.bone('robe', (0, 22, 0), 'body')

    def robe_front(F):
        for j in range(F.h):
            F.px(F.w // 2, j, lining)
            F.px(F.w // 2 - 1, j, (gold, 0) if j % 2 == 0 else (gold, -1))
            F.px(F.w // 2 + 1, j, (gold, 0) if j % 2 else (gold, -1))
        F.rect(0, 0, F.w, 1, (gold, 1))
    r.box('robe', void, 0, 4, .5, 9, 19, 7)
    r.box('robe', ivory, 0, 14, .5, 13, 9, 9, deco={'front': robe_front})
    r.box('robe', gold, 0, 22, .5, 14, 2, 10)
    for n, piv, box, dec in [('hemF', (0, 18, -4.5), (0, 0, -5, 11, 18, 1), True), ('hemB', (0, 18, 5.5), (0, 0, 5.5, 13, 21, 1), False)]:
        r.bone(n, piv, 'robe')

        def hem(F):
            c = F.w // 2
            for j in range(F.h - 2): F.px(c, j, lining, keep=True)
            F.rect(0, 0, F.w, 1, (gold, 0))
        r.box(n, rag, *box, deco={'front': hem} if dec else None)
    r.box('hemF', rag, -6, 2, -4.5, 3, 14, 1)
    r.box('hemF', rag, 6, 2, -4.5, 3, 14, 1)
    r.box('hemF', lining, 0, 3, -5.9, 3, 15, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (gold, 0)), F.rect(0, F.h - 3, F.w, 1, (gold, -1)))})
    r.box('hemB', lining, 0, 2, 6.6, 5, 17, 1, deco={'back': lambda F: (F.rect(0, 0, F.w, 1, (gold, 0)), F.rect(F.w // 2, 2, 1, F.h - 4, (core, .5)))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('hem' + k, (s * 6.5, 18, .5), 'robe')
        r.box('hem' + k, rag, s * 7, 1, .5, 1, 17, 9)
        r.box('hem' + k, rag, s * 7.5, 3, 1.5, 1, 13, 6)
    r.box('hemB', rag, 3, .5, 5.6, 3, 4, 1)
    r.box('hemF', rag, -3, 0, -4.6, 3, 4, 1)

    r.bone('chest', (0, 24, 0), 'body')
    r.box('chest', bone, 0, 24, 1.5, 2, 15, 2)
    r.box('chest', ivory, 0, 24, 3, 11, 14, 1)
    r.box('chest', void, 0, 25, 1, 7, 13, 3)
    r.box('chest', core, 0, 28, -.5, 4, 4, 3)
    r.box('chest', hot, 0, 29, -2.1, 2, 2, 1)
    r.box('chest', bone, 0, 25, -2.5, 1, 11, 1)
    for y, half in [(25, 4), (28, 5), (31, 5), (34, 4)]:
        for s in (-1, 1):
            r.box('chest', bone, s * (half / 2 + .75), y, -2.5, half, 1, 1)
            r.box('chest', bone, s * (half + 1.25), y, .25, 1, 1, 6)
    r.box('chest', ivory, 0, 37, .5, 15, 3, 9)
    r.box('chest', gold, 0, 36, .5, 15, 1, 9)
    r.box('chest', ivory, 0, 40, 3, 9, 3, 1)
    r.box('chest', gold, 0, 43, 3, 7, 1, 1)
    for s in (-1, 1):
        r.box('chest', ivory, s * 9.5, 36, .5, 6, 4, 9, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, (gold, 0)), 'back': lambda F: F.rect(0, F.h - 1, F.w, 1, (gold, 0))})
        r.box('chest', gold, s * 11, 33, .5, 5, 3, 8, deco={'front': lambda F: F.px(F.w // 2, 1, (core, 1))})
        r.box('chest', bone, s * 11, 40, .5, 1, 5, 2)
        r.box('chest', bone, s * 8.5, 40, .5, 1, 3, 2)
    r.sym(lambda s, k: r.box('chest', rag, s * 5.5, 22, .5, 3, 6, 6))

    r.bone('head', (0, 40, 0), 'chest')

    def hood_front(F):
        F.rect(1, 1, F.w - 2, F.h - 1, void)
        F.rect(0, 0, F.w, 1, 1)

    def mask(F):
        w, h = F.w, F.h
        for p in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (0, h - 2), (w - 1, h - 2)]: F.px(*p, None)
        for i in (1, w - 2):
            F.px(i, 2, -1.6); F.px(i, 3, (hot, 1.4)); F.px(i, 4, -1)
        F.px(2, 4, .6); F.px(3, 4, .6); F.px(2, 5, -.4); F.px(3, 5, -.4)
        for i, j in [(2, 5), (3, 6), (2, 7)]: F.px(i, j, (core, 1))
        F.px(1, 6, -1.4); F.px(w - 2, 5, -1.4); F.px(0, 2, 1); F.px(w - 1, 2, 1)
    r.box('head', ivory, 0, 40, .5, 9, 10, 9, deco={'front': hood_front})
    r.box('head', porc, 0, 40.5, -4.4, 6, 8, 1, deco={'front': mask})
    r.box('head', ivory, 0, 50, 1, 7, 1, 7)
    r.box('head', gold, 0, 50, .5, 11, 2, 11)
    r.box('head', ivory, 0, 52, 1.5, 5, 1, 5)
    for x, hgt in [(-4, 3), (-2, 4), (0, 6), (2, 4), (4, 3)]: r.box('head', gold, x, 52, -4.5, 1, hgt, 1)
    for x, hgt in [(-4, 3), (0, 5), (4, 3)]: r.box('head', gold, x, 52, 5.5, 1, hgt, 1)
    for s in (-1, 1): r.box('head', gold, s * 5, 52, .5, 1, 3, 1)
    r.box('head', core, 0, 58, -4.5, 1, 1, 1)
    r.box('head', hot, 0, 59, -4.5, 1, 1, 1)
    r.bone('halo', (0, 53, 6), 'head')
    nseg, rad = 20, 10.5
    for k in range(nseg):
        if k in (3, 9, 14): continue
        a = math.radians(k * 360 / nseg + 9)
        cx, cy = rad * math.cos(a), 53 + rad * math.sin(a)
        c, sn = abs(math.cos(a)), abs(math.sin(a))
        w, h = (3, 2) if c > .8 else (2, 3) if sn > .8 else (2, 2)
        r.box('halo', core if k in (5, 15) else halo, round(cx * 2) / 2, round((cy - h / 2) * 2) / 2, 6, w, h, 1)

    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 9.5, 38, .5), 'chest')
        r.box('arm' + k, bone, s * 9.5, 28, .5, 2, 10, 2)
        r.box('arm' + k, rag, s * 10, 26, .5, 5, 12, 5)
        r.bone('fore' + k, (s * 9.5, 28, .5), 'arm' + k)
        r.box('fore' + k, bone, s * 9.5, 18, .5, 2, 10, 2)
        r.box('fore' + k, gold, s * 9.5, 24, .5, 4, 1, 4)
        r.box('fore' + k, rag, s * 10, 19, .5, 5, 5, 5)
        r.bone('hand' + k, (s * 9.5, 18, .5), 'fore' + k)
        r.box('hand' + k, bone, s * 9.5, 16, .5, 3, 2, 2)
        for dx in (-1, 0, 1):
            r.box('hand' + k, bone, s * 9.5 + dx, 10 + (dx == 0) * -1, -.5 + abs(dx) * .5, 1, 6 + (dx == 0), 1)

    # ---- wings: two layered pairs (broad upper, shorter lower); each wing is a gold-and-bone arm of three segments carrying rows of
    # individual feathers: short violet coverts in front, a middle row, long ivory flight feathers behind with violet glowing tips
    def plumage(tip, glow, rib):
        def f(F):
            w, h = F.w, F.h
            ctr = [w // 2 - 1, w // 2] if w % 2 == 0 else [w // 2]
            for i in range(w):
                if abs(i - (w - 1) / 2) > (.5 if w % 2 == 0 else 0): F.px(i, h - 1, None)
            if w >= 5:
                for i in (0, w - 1): F.px(i, h - 2, None)
            tl = max(3, h // 4)
            for j in range(h - tl, h - 1):
                for i in range(w): F.px(i, j, (tip, (j - (h - tl)) * .22 - .5), keep=True)
            for j in range(1, h - tl):
                for i in ctr: F.px(i, j, (rib, .3), keep=True)
            for i in range(w):
                for j in range(2, h - tl):
                    if (i * 2 + j) % 7 == 0: F.lvl(i, j, -.8)
            if glow:
                for i in ctr: F.px(i, h - 3, (core, 1.3))
                F.px(ctr[0], h - 5, (core, .6)) if h > 10 else None
        return f

    def tip_edge(F):
        w, h = F.w, F.h
        for i in range(w):
            if abs(i - (w - 1) / 2) > (w - 1) / 2 - 1.5: F.px(i, h - 1, None)
        for i in range(w): F.px(i, h - 2, (gold, -.3), keep=True)
        for j in range(1, h - 2):
            if j % 3 == 1: F.px(w // 2, j, (violet, 1), keep=True)
        if h >= 8: F.px(w // 2, h // 2, (core, 1.2))

    def prof(u, mx):
        return mx * (.42 + .58 * u / .68) if u < .68 else mx * (1 - .72 * ((u - .68) / .32) ** 1.25)

    def wing(name, py, z, segs, mx, tipm, s, k):
        l1, l2, l3 = segs
        L = l1 + l2 + l3
        xs = [2.5, 2.5 + l1, 2.5 + l1 + l2]
        a, b, c = name + k, name + k + '2', name + k + '3'
        r.bone(a, (s * xs[0], py, z), 'chest')
        r.bone(b, (s * xs[1], py, z), a)
        r.bone(c, (s * xs[2], py, z), b)
        bn = lambda x: a if x < xs[1] else b if x < xs[2] else c
        r.box('chest', bone, s * 3.5, py - 4, z - 1.5, 5, 7, 3)
        r.box('chest', gold, s * 3.5, py + 2, z - 1.5, 5, 1, 3)
        r.box(a, strut, s * (xs[0] + l1 / 2), py - 3, z, l1, 3, 2)
        r.box(a, gold, s * (xs[0] + 1), py - 3.5, z, 2, 4, 3)
        r.box(b, strut, s * (xs[1] + l2 / 2), py - 2, z, l2, 2, 2)
        r.box(b, gold, s * xs[1], py - 3.5, z, 3, 4, 3)
        r.box(c, strut, s * (xs[2] + l3 / 2), py - 2, z, l3, 2, 2)
        r.box(c, gold, s * xs[2], py - 3.5, z, 3, 4, 3)
        r.box(c, bone, s * (xs[2] + l3), py - 6, z, 1, 6, 1)
        r.box(c, core, s * (xs[2] + l3), py - 1, z, 1, 1, 1)
        layers = [(plume, 4, 0, 1.0, 1.0, tipm, True, 'fl'), (plume, 4, 2, 0, .74, tipm, False, 'fl'), (covert, 6, 1, -1.0, .45, gold, False, 'cv')]
        for mat, w, off, zo, scl, tm, gl, kind in layers:
            for i in range(int((L - off) // w)):
                xf = xs[0] + off + w / 2 + i * w
                if xf + w / 2 > xs[0] + L + .01: break
                ln = max(5, round(prof((xf - xs[0]) / L, mx) * scl)) - (2 if i % 2 else 0)
                fn = tip_edge if kind == 'cv' else plumage(tm, gl and i % 3 == 1, strut)
                r.box(bn(xf), mat, s * xf, py - 3 - ln, z + zo, w, ln, 1, deco={'front': fn, 'back': fn})
    for s, k in ((-1, 'R'), (1, 'L')):
        wing('wingA', 37, 5.5, (28, 26, 24), 34, violet, s, k)
        wing('wingB', 30, 9.5, (19, 17, 15), 23, violet, s, k)
    # base pose: wings spread wide and a little raised, tips curling back, hands drawn forward, head bowed
    B = r.base
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wingA' + k] = mirror(s, (0, 6, 12)); B['wingA' + k + '2'] = mirror(s, (0, 2, 6)); B['wingA' + k + '3'] = mirror(s, (0, 2, -8))
        B['wingB' + k] = mirror(s, (0, 12, -6)); B['wingB' + k + '2'] = mirror(s, (0, 4, -6)); B['wingB' + k + '3'] = mirror(s, (0, 0, 4))
        B['arm' + k] = mirror(s, (-8, 0, 10)); B['fore' + k] = (-28, 0, 0); B['hand' + k] = (-12, 0, 0)
    B['head'] = (6, 0, 0)
    hem = lambda a: {'hemF': (a, 0, 0), 'hemB': (-a, 0, 0), 'hemL': (0, 0, a / 2), 'hemR': (0, 0, -a / 2)}

    def flap(a, b, c):
        p = {}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wingA' + k] = mirror(s, (0, 0, a)); p['wingA' + k + '2'] = mirror(s, (0, 0, b)); p['wingA' + k + '3'] = mirror(s, (0, 0, c))
            p['wingB' + k] = mirror(s, (0, 0, -a * .6)); p['wingB' + k + '2'] = mirror(s, (0, 0, -b * .5))
        return p
    r.clip('idle', 4, [(0, merge(flap(0, -4, 0), hem(0), {'halo': (0, 0, 0), 'body': (0, 0, 0)})),
                       (.25, merge(flap(12, 8, -8), hem(5), {'halo': (0, 0, 90), 'body': (3, 0, 0), 'armL': (0, 0, 4), 'armR': (0, 0, -4)})),
                       (.5, merge(flap(0, -4, 0), hem(0), {'halo': (0, 0, 180), 'body': (0, 0, 0)})),
                       (.75, merge(flap(12, 8, -8), hem(-4), {'halo': (0, 0, 270), 'body': (3, 0, 0), 'armL': (0, 0, 4), 'armR': (0, 0, -4)})),
                       (1, merge(flap(0, -4, 0), hem(0), {'halo': (0, 0, 360), 'body': (0, 0, 0)}))], True)
    lean = {'body': (14, 0, 0), 'head': (-10, 0, 0), 'hemF': (18, 0, 0), 'hemB': (22, 0, 0), 'hemL': (12, 0, 0), 'hemR': (12, 0, 0)}
    r.clip('walk', 1, [(0, merge(lean, flap(-6, 0, 0))), (.5, merge(lean, flap(14, 10, -8), {'hemB': (6, 0, 0)})), (1, merge(lean, flap(-6, 0, 0)))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-150, 0, 20), 'chest': (-8, -20, 0)}),
                          (.6, {'armR': (-40, 0, -30), 'foreR': (-20, 0, 0), 'chest': (12, 25, 0)}), (1, {})])
    wrap = merge(sides('wingA', (0, -70, 0)), sides('wingB', (0, -60, 10)), {'chest': (18, 0, 0), 'head': (25, 0, 0)},
                 sides('arm', (-60, 0, -35)), sides('fore', (-50, 0, 0)))
    r.clip('awaken', .7, [(0, wrap), (.6, merge(sides('wingA', (0, 10, 18)), {'chest': (-12, 0, 0), 'head': (-18, 0, 0)})), (1, {})])
    # cast: right hand lifts and gathers, then points; lances launch on release
    up = merge({'armR': (-165, 0, 15), 'foreR': (10, 0, 0), 'armL': (-50, 0, 35), 'head': (-22, 0, 0), 'chest': (-12, 0, 0),
                'halo': (0, 0, 120)}, sides('wingA', (0, -18, 18)), sides('wingB', (0, -10, 10)))
    out = merge({'armR': (-85, 0, 5), 'foreR': (10, 0, 0), 'handR': (10, 0, 0), 'armL': (20, 0, 20), 'chest': (16, 0, 0), 'head': (-8, 0, 0),
                 'body': (8, 0, 0), 'halo': (0, 0, 200)}, sides('wingA', (0, 22, -12)), sides('wingB', (0, 18, -8)), hem(12))
    r.attack('cast', [(0, {}), (.18, shake(up, -40)), (.42, up), (.5, shake(up, -6)), (.6, out), (.75, out), (1, {})])
    up = merge(sides('arm', (-160, 0, 28)), sides('fore', (-10, 0, 0)), {'head': (-35, 0, 0), 'chest': (-14, 0, 0), 'halo': (0, 0, 90)},
               sides('wingA', (0, -10, 34)), sides('wingA', (0, 0, 0)), {'wingAL2': (0, 0, 16), 'wingAR2': (0, 0, -16)}, hem(-8))
    down = merge(sides('arm', (-30, 0, 75)), {'head': (8, 0, 0), 'chest': (12, 0, 0), 'halo': (0, 0, 270)},
                 sides('wingA', (0, 20, -18)), sides('wingB', (0, 15, -15)), hem(14))
    r.attack('rain', [(0, {}), (.2, shake(up, 30)), (.45, up), (.5, shake(up, -5)), (.55, up), (.64, down), (.8, down), (1, {})])
    coil = merge(sides('wingA', (0, -55, 8)), sides('wingB', (0, -45, 0)), sides('arm', (-172, 0, -14)),
                 {'chest': (-16, 0, 0), 'head': (-14, 0, 0)}, hem(-6))
    smash = merge(sides('wingA', (0, 25, -26)), sides('wingB', (0, 20, -10)), sides('arm', (-45, 0, 8)), sides('fore', (-20, 0, 0)),
                  {'body': (24, 0, 0), 'chest': (18, 0, 0), 'head': (-25, 0, 0)}, hem(20))
    r.attack('slam', [(0, {}), (.2, shake(coil, 20)), (.42, coil), (.5, shake(coil, -6)), (.6, smash), (.75, smash), (1, {})])
    rear = merge(sides('wingA', (0, -30, 38)), sides('wingB', (0, -20, 20)), sides('arm', (25, 0, 25)), {'body': (-12, 0, 0), 'head': (-6, 0, 0)}, hem(-10))
    lunge = merge(sides('wingA', (0, 55, 4)), sides('wingB', (0, 45, -10)), sides('arm', (55, 0, 12)), {'body': (40, 0, 0), 'head': (-35, 0, 0)}, hem(35))
    r.attack('dash', [(0, {}), (.25, shake(rear, 8)), (.45, rear), (.55, lunge), (.85, lunge), (1, {})])
    curl = merge(sides('wingA', (0, -75, 0)), sides('wingA', (0, 0, 0)), {'wingAL2': (0, -30, 0), 'wingAR2': (0, 30, 0)},
                 sides('wingB', (0, -70, 12)), sides('arm', (-65, 0, -40)), sides('fore', (-45, 0, 0)),
                 {'body': (14, 0, 0), 'chest': (18, 0, 0), 'head': (28, 0, 0), 'halo': (0, 0, -90)})
    burst = merge(sides('wingA', (0, 12, 42)), {'wingAL2': (0, 0, 24), 'wingAR2': (0, 0, -24)}, sides('wingB', (0, 10, 10)),
                  sides('arm', (-35, 0, 95)), {'chest': (-24, 0, 0), 'head': (-30, 0, 0), 'halo': (0, 0, 270)}, hem(-14))
    r.attack('eclipse', [(0, {}), (.2, shake(curl, 10)), (.45, curl), (.55, shake(curl, 4)), (.64, burst), (.85, burst), (1, {})])
    return r


# ---------------------------------------------------------------- 2. Countess Maren

def maren():
    r = Rig('boss_maren', 202)
    ox = Mat('ox', '6e1626', 'cloth', stitch='b8863a')
    oxs = Mat('oxs', '6a1424', 'cloth')
    blk = Mat('blk', '1e1722', 'cloth')
    cape = Mat('cape', '1b1420', 'scallop')
    lace = Mat('lace', '2d2434', 'lace')
    skin = Mat('skin', 'e9dcd8', 'skin')
    hair = Mat('hair', '24141f', 'hair')
    gold = Mat('gold', 'd9a441', 'gold')
    ruby = Mat('ruby', 'e0354f', 'glow')
    nail = Mat('nail', '3a0d18', 'plain')
    r.bone('body', (0, 14, 0))

    def corset(F):
        F.rect(0, 0, F.w, F.h, (blk, -.3))
        for j in range(F.h):
            F.px(F.w // 2 - 1 + (j % 2), j, gold)
            F.px(F.w // 2 + 1 - (j % 2), j, (gold, -1))
    r.box('body', blk, 0, 13, .5, 7, 3, 5, deco={'front': corset})

    def panel(F):
        c = F.w // 2
        wd = 1 + F.h // 4
        for j in range(F.h):
            k = min(c, 1 + j // 2 + (F.h > 4))
            for i in range(c - k, c + k + 1): F.px(i, j, (blk, -.5 + (i == c) * .8), keep=True)
            F.px(c - k - 1, j, gold, keep=True); F.px(c + k + 1, j, (gold, -1), keep=True)
    prev = 'body'
    for k, (y, h, w, d, z) in enumerate([(9, 5, 9, 7, .5), (4, 5, 11, 9, 1), (0, 4, 13, 11, 1.5)]):
        n = 'skirt%d' % (k + 1)
        r.bone(n, (0, y + h, z - .5 if k else 0), prev)
        r.box(n, ox, 0, y, z, w, h, d, deco={'front': panel})
        prev = n
    r.box('skirt3', lace, 0, 0, 1.5, 14, 1, 12)
    r.box('skirt1', gold, 0, 13, .5, 9, 1, 7)

    r.bone('chest', (0, 16, 0), 'body')

    def bodice(F):
        c = F.w // 2
        for j in range(F.h):
            k = max(0, 2 - j // 2)
            for i in range(c - k - 1, c + k + 1): F.px(i, j, (lace, (i + j) % 2 * .8))
        for j in (1, 3, 5): F.px(c - 3, j, gold); F.px(c + 2, j, gold)
        F.px(c - 1, 0, ruby); F.px(c, 0, ruby)
    r.box('chest', ox, 0, 16, .5, 8, 6, 5, deco={'front': bodice})
    r.box('chest', gold, 0, 20.5, -2.3, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, ruby), F.px(1, 1, (ruby, -1)), F.px(1, 0, (ruby, 1)), F.px(0, 1, ruby))})

    def collar_front(F):
        F.rect(0, 0, F.w, F.h, (ox, 0))
        F.rect(F.w // 2 - 1, 0, 2, F.h, skin)
        F.rect(0, 0, F.w, 1, gold)
    r.box('chest', blk, 0, 22, .5, 7, 3, 6, deco={'front': collar_front})

    def bat_front(F):
        F.rect(0, 0, F.w, F.h, (ox, 1))
        F.rect(0, 0, 1, F.h, (ox, -1))
        F.rect(0, 0, F.w, 1, gold)
    for s in (-1, 1):
        for (x, y, w, h) in [(3.5, 23, 2, 4), (5, 24, 2, 5), (6.5, 26, 2, 5), (7.5, 29, 1, 4)]:
            r.box('chest', blk, s * x, y, 2.5, w, h, 1, deco={'front': bat_front})
        r.box('chest', gold, s * 7.5, 33, 2.5, 1, 1, 1)

    def puff(F):
        F.rect(0, F.h - 1, F.w, 1, gold)
        for i in range(0, F.w, 2): F.px(i, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5, 22, .5), 'chest')
        r.box('arm' + k, ox, s * 5.2, 19, .5, 4, 4, 5, deco={'front': puff})
        r.box('arm' + k, blk, s * 5, 16, .5, 3, 5, 3)
        r.bone('fore' + k, (s * 5, 16, .5), 'arm' + k)
        r.box('fore' + k, ox, s * 5, 11, .5, 3, 5, 3)
        r.box('fore' + k, lace, s * 5, 10, .5, 4, 2, 4)
        r.bone('hand' + k, (s * 5, 10, .5), 'fore' + k)
        r.box('hand' + k, skin, s * 5, 8, .5, 2, 2, 2)
        for dx, ln in ((-.5, 3), (.5, 3)):
            r.box('hand' + k, nail, s * 5 + dx, 8 - ln, 0, 1, ln, 1)
        r.box('hand' + k, nail, s * 5 - s * 1.5, 7, 0, 1, 2, 1)
        r.bone('cape' + k, (s * 3, 22.5, 3), 'chest')

        def lining(F, s=s):
            F.rect(0, 0, F.w, F.h, (ox, -.5), keep=True)
            for j in range(F.h):
                F.px(F.w - 1 if s > 0 else 0, j, (gold, -1), keep=True)
        r.box('cape' + k, cape, s * 3.5, 11, 3.5, 7, 12, 1, deco={'front': lining})
        r.box('cape' + k, blk, s * 3.2, 21, 3, 6, 2, 2)
        r.bone('cape' + k + '2', (s * 3.5, 11, 3.5), 'cape' + k)
        r.box('cape' + k + '2', cape, s * 3.8, 1, 3.5, 8, 10, 1, deco={'front': lining})

    r.bone('head', (0, 23, .5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, hair)
        F.px(0, 1, hair); F.px(F.w - 1, 1, hair); F.px(2, 1, (hair, 1))
        F.px(1, 2, (hair, -1)); F.px(4, 2, (hair, -1)); F.px(0, 2, (hair, .5))
        F.px(1, 3, ruby); F.px(4, 3, ruby); F.px(0, 3, -1); F.px(5, 3, -1)
        F.px(2, 3, .5); F.px(3, 3, .5)
        F.px(0, 4, -1); F.px(5, 4, -1); F.px(3, 4, -.6)
        F.px(2, 5, '8a1020'); F.px(3, 5, '8a1020')
        F.px(2, 6, 'f4f0e8'); F.px(3, 6, 'f4f0e8'); F.px(1, 6, -1); F.px(4, 6, -1)

    def side(F):
        F.rect(0, 0, F.w, 2, hair)
        F.rect(0, 0, 2, F.h - 1, hair) if F is not None else None
    r.box('head', skin, 0, 23, .5, 6, 7, 6, deco={'front': face, 'left': lambda F: (F.rect(0, 0, F.w, 2, hair), F.rect(0, 0, 3, F.h - 2, hair)),
                                                    'right': lambda F: (F.rect(0, 0, F.w, 2, hair), F.rect(F.w - 3, 0, 3, F.h - 2, hair))})
    r.box('head', hair, 0, 24, 3.6, 7, 6, 1)
    r.box('head', hair, 0, 29.5, 1, 7, 2, 6)
    r.box('head', hair, 0, 31.5, 2, 4, 3, 4)

    def tiara(F):
        for i in range(F.w):
            if i % 2: F.px(i, 0, ruby)
    r.box('head', gold, 0, 29.5, -2.6, 6, 1, 1, deco={'front': tiara})
    r.box('head', gold, 0, 30.5, -2.6, 1, 3, 1, deco={'front': lambda F: F.px(0, 1, ruby)})
    r.box('head', gold, -2, 30.5, -2.6, 1, 2, 1)
    r.box('head', gold, 2, 30.5, -2.6, 1, 2, 1)
    r.box('head', ruby, 0, 34, -2.6, 1, 1, 1)
    B = r.base
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-6, 0, 6)); B['fore' + k] = (-24, 0, 0); B['hand' + k] = (-14, 0, 0)
        B['cape' + k] = mirror(s, (4, 0, 6)); B['cape' + k + '2'] = mirror(s, (4, 0, 2))
    B['head'] = (-3, 0, 0)
    capes = lambda x, z, z2=0: merge(sides('cape', (x, 0, z)), sides('cape', (0, 0, 0)), {'capeL2': (x / 2, 0, z2), 'capeR2': (x / 2, 0, -z2)})
    r.clip('idle', 3, [(0, {}), (.5, merge({'chest': (-3, 0, 0), 'head': (2, 8, 0)}, capes(3, 4), sides('arm', (0, 0, 3)))), (1, {})], True)
    r.clip('walk', 1.2, [(0, merge({'skirt1': (6, 0, 0), 'skirt2': (-6, 0, 0), 'skirt3': (4, 0, 0), 'body': (0, 0, 3)}, capes(14, 0))),
                         (.5, merge({'skirt1': (-6, 0, 0), 'skirt2': (6, 0, 0), 'skirt3': (-4, 0, 0), 'body': (0, 0, -3)}, capes(22, 4))),
                         (1, merge({'skirt1': (6, 0, 0), 'skirt2': (-6, 0, 0), 'skirt3': (4, 0, 0), 'body': (0, 0, 3)}, capes(14, 0)))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-140, 0, -15), 'chest': (-6, -25, 0)}),
                          (.6, {'armR': (-50, 0, 35), 'handR': (-20, 0, 0), 'chest': (10, 25, 0)}), (1, {})])
    shroud = merge(sides('cape', (-30, -55, 0)), {'chest': (20, 0, 0), 'head': (25, 0, 0)}, sides('arm', (-60, 0, -30)))
    r.clip('awaken', .7, [(0, shroud), (.6, merge(capes(-10, 60, 20), {'chest': (-10, 0, 0)})), (1, {})])
    grab = merge({'armR': (-95, 0, -8), 'foreR': (10, 0, 0), 'handR': (10, 0, 0), 'armL': (-35, 0, -45), 'foreL': (-70, 0, 0),
                  'chest': (8, 15, 0), 'head': (8, -10, 0)}, capes(-10, 28, 6))
    pull = merge({'armR': (-40, 0, -25), 'foreR': (-80, 0, 0), 'handR': (-30, 0, 0), 'armL': (-15, 0, 30),
                  'chest': (-14, -10, 0), 'head': (-24, 0, 0)}, capes(-20, 48, 16))
    r.attack('drain', [(0, {}), (.2, shake(grab, -20)), (.42, grab), (.5, shake(grab, 6)), (.6, pull), (.68, shake(pull, 4)), (.8, pull), (1, {})])
    up = merge(sides('arm', (-165, 0, 25)), sides('fore', (24, 0, 0)), {'head': (-30, 0, 0), 'chest': (-12, 0, 0)}, capes(-15, 72, 22))
    down = merge(sides('arm', (-35, 0, 70)), {'head': (10, 0, 0), 'chest': (10, 0, 0)}, capes(-25, 82, 28))
    r.attack('rain', [(0, {}), (.2, shake(up, 30)), (.45, up), (.55, shake(up, -5)), (.64, down), (.82, down), (1, {})])
    coil = merge({'chest': (20, 0, 0), 'head': (-14, 0, 0)}, sides('cape', (-35, -45, 10)), sides('arm', (-40, 0, -30)))
    rush = merge({'chest': (34, 0, 0), 'head': (-30, 0, 0), 'skirt1': (20, 0, 0), 'skirt2': (15, 0, 0)}, sides('arm', (45, 0, 22)), capes(60, 10, 0))
    r.attack('dash', [(0, {}), (.25, shake(coil, 6)), (.45, coil), (.55, rush), (.85, rush), (1, {})])
    spread = merge(sides('arm', (-25, 0, 62)), sides('fore', (-40, 0, 0)), {'head': (-12, 0, 0)}, capes(-10, 80, 26))
    lift = merge(sides('arm', (-150, 0, 35)), sides('fore', (20, 0, 0)), {'head': (-30, 0, 0), 'chest': (-10, 0, 0)}, capes(-20, 95, 34))
    r.attack('summon', [(0, {}), (.2, shake(spread, -20)), (.45, spread), (.5, shake(spread, 5)), (.6, lift), (.8, lift), (1, {})])
    over = merge(sides('arm', (-175, 0, -10)), sides('fore', (10, 0, 0)), {'chest': (-16, 0, 0), 'head': (-10, 0, 0)}, capes(-10, 45, 10))
    smash = merge(sides('arm', (-55, 0, 6)), {'chest': (34, 0, 0), 'head': (-30, 0, 0), 'skirt1': (-10, 0, 0)}, capes(-45, 40, 14))
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.76, smash), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Hrodulf, Alpha of Frostfang

def hrodulf():
    r = Rig('boss_hrodulf', 303)
    fur = Mat('fur', '4a4b55', 'fur')
    furd = Mat('furd', '34353e', 'fur')
    pale = Mat('pale', '8d93a0', 'fur')
    mantle = Mat('mantle', '5b6b80', 'fur', shag=True)
    iron = Mat('iron', '5d636c', 'metal')
    chain = Mat('chain', '828a96', 'chain')
    bone = Mat('bone', 'd8ccac', 'bone', ring=3)
    claw = Mat('claw', 'e8e2d0', 'bone', ring=2)
    frost = Mat('frost', '7fd4ff', 'glow')
    nose = Mat('nose', '1b1b22', 'plain')
    leather = Mat('strap', '4a3428', 'leather')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 4.5, 16, 1))
        r.box('leg' + k, fur, s * 4.5, 9, 0, 5, 8, 6)
        r.bone('shin' + k, (s * 4.5, 10, 1.5), 'leg' + k)
        r.box('shin' + k, furd, s * 4.5, 3, 2.5, 3, 7, 3)
        r.bone('foot' + k, (s * 4.5, 3.5, 2.5), 'shin' + k)
        r.box('foot' + k, furd, s * 4.5, 0, 0, 4, 3, 6)
        for dx in (-1.5, 0, 1.5): r.box('foot' + k, claw, s * 4.5 + dx, 0, -3.5, 1, 1, 1)
    r.bone('body', (0, 17, 1))
    r.box('body', fur, 0, 13, 1.5, 10, 5, 7)

    def belt(F):
        F.px(F.w // 2, 0, 2); F.px(F.w // 2, 1, 1)
    r.box('body', leather, 0, 15, 1.5, 11, 2, 8, deco={'front': belt})
    r.box('body', iron, 0, 14.5, -2.8, 3, 3, 1)
    r.box('body', Mat('pelt', '6b5a4a', 'fur', shag=True), 0, 9, -2.6, 6, 6, 1)
    r.bone('tail', (0, 15, 5), 'body')
    r.box('tail', fur, 0, 12.5, 8, 4, 4, 6)
    r.bone('tail2', (0, 14.5, 11), 'tail')
    r.box('tail2', pale, 0, 13, 13.5, 3, 3, 5)

    r.bone('chest', (0, 18, 1), 'body')

    def belly(F):
        c = F.w // 2
        for j in range(F.h):
            k = max(1, 4 - j // 2)
            for i in range(c - k, c + k): F.px(i, j, (pale, -.4 + ((i + 2 * (j // 2)) % 3 == 0) * .9 - (j == F.h - 1)))
        for q, (i0, j0) in enumerate([(2, 2), (4, 3), (6, 4)]):
            for t in range(4): F.px(i0 + t, j0 + t, 'c49a9a' if t % 3 else 'a87878')
    r.box('chest', fur, 0, 18, 0, 14, 10, 10, deco={'front': belly})
    r.box('chest', mantle, 0, 25, 1, 16, 5, 12)
    r.box('chest', mantle, 0, 29, 3.5, 11, 3, 7)
    r.box('chest', pale, 0, 21, -4, 11, 6, 3)
    # trophies: a skull on the left pauldron, a tooth necklace and crossing chains
    r.box('chest', bone, 7, 30, -1, 3, 3, 3, deco={'front': lambda F: (F.px(0, 1, nose), F.px(2, 1, nose), F.px(1, 2, -2))})
    r.box('chest', bone, 7, 29, -1, 2, 1, 2)
    for q in range(5): r.box('chest', claw, -3 + q * 1.5, 22.5 - (q % 2 == 1) * 0 - abs(q - 2) * .5, -5.6, 1, 2, 1)
    for q in range(7): r.box('chest', chain, 5.5 - q * 1.8, 27 - q * 1.4, -5.3, 2, 1, 1)
    r.box('chest', iron, -6, 25, -1, 6, 3, 8)
    for q in range(3): r.box('chest', iron, -6 - 1.5 + q * 1.5, 28, -1, 1, 1 + (q == 1), 1)

    r.bone('head', (0, 25, -5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.5))
        for i, j in [(1, 1), (2, 2), (6, 1), (5, 2)]: F.px(i, j, (nose, 0))
        for t in range(4): F.px(5 + (t > 1), 1 + t, 'b89a9a')
        c = F.w // 2
        F.rect(c - 2, 4, 4, 3, (pale, 0))
    r.box('head', fur, 0, 24, -8, 8, 6, 7, deco={'front': face})
    r.box('head', furd, 0, 29.5, -10.5, 8, 1, 2)

    def snout_top(F):
        for j in range(F.h): F.px(F.w // 2, j, -1)
    r.box('head', fur, 0, 25, -14, 5, 3, 5, deco={'top': snout_top, 'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, nose), F.px(1, F.h - 1, 'efe8d8'), F.px(F.w - 2, F.h - 1, 'efe8d8'))})
    r.box('head', nose, 0, 27, -16.3, 2, 1, 1)
    for s in (-1, 1):
        r.box('head', claw, s * 1.6, 24, -16, 1, 1, 1)
        r.box('head', frost, s * 2.5, 28, -11.8, 2, 1, 1)
        r.box('head', fur, s * 3, 30, -6.5, 2, 3, 3)
        r.box('head', furd, s * 3, 33, -6.5, 1, 2, 2)
        r.box('head', pale, s * 4.4, 24.5, -8, 1, 4, 4)
    r.bone('jaw', (0, 25, -11), 'head')
    r.box('jaw', pale, 0, 23, -13.5, 4, 2, 5, deco={'front': lambda F: [F.px(i, 0, 'efe8d8') for i in (0, 3)],
                                                     'top': lambda F: (F.rect(0, 0, F.w, F.h, '6a2030'), [F.px(i, F.h - 1, 'efe8d8') for i in range(F.w)])})

    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 8.5, 26, 0), 'chest')
        r.box('arm' + k, fur, s * 9, 19, 0, 6, 7, 6)
        r.bone('fore' + k, (s * 9, 19.5, 0), 'arm' + k)
        r.box('fore' + k, fur, s * 9, 11.5, -.5, 5, 8, 5)
        r.box('fore' + k, iron, s * 9, 12, -.5, 6, 3, 6)
        r.box('fore' + k, chain, s * 9 + s * 1, 9, -3.6, 1, 3, 1)
        r.bone('hand' + k, (s * 9, 12, -.5), 'fore' + k)
        r.box('hand' + k, furd, s * 9, 8.5, -1, 5, 3, 5)
        for dx in (-1.5, -.5, .5, 1.5): r.box('hand' + k, claw, s * 9 + dx, 5.5, -3, 1, 3, 1)
    B = r.base
    B['chest'] = (10, 0, 0); B['head'] = (-9, 0, 0); B['tail'] = (-26, 0, 0); B['tail2'] = (-10, 0, 0)
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-34, 0, 8)); B['fore' + k] = (-16, 0, 0); B['hand' + k] = (10, 0, 0)
    r.clip('idle', 2.5, [(0, {}), (.5, merge({'chest': (4, 0, 0), 'jaw': (8, 0, 0), 'head': (-3, 6, 0), 'tail': (0, 12, 0), 'tail2': (0, 10, 0)},
                                             sides('arm', (5, 0, 3)))), (1, {})], True)
    st = lambda a: merge({'legL': (-a, 0, 0), 'legR': (a, 0, 0), 'armL': (a * .8, 0, 0), 'armR': (-a * .8, 0, 0), 'chest': (0, 0, a / 8), 'tail': (0, a / 2, 0)})
    r.clip('walk', 1, [(0, st(30)), (.25, merge({'shinL': (20, 0, 0)}, st(0))), (.5, st(-30)), (.75, merge({'shinR': (20, 0, 0)}, st(0))), (1, st(30))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-150, 0, -20), 'chest': (-10, -25, 0)}),
                          (.6, {'armR': (-30, 0, 30), 'chest': (12, 25, 0), 'jaw': (25, 0, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, merge({'chest': (30, 0, 0), 'head': (30, 0, 0)}, sides('arm', (-20, 0, -10)))),
                          (.5, {'chest': (-20, 0, 0), 'head': (-40, 0, 0), 'jaw': (30, 0, 0)}), (1, {})])
    crouch = merge({'chest': (18, 0, 0), 'head': (-22, 0, 0), 'legL': (-35, 0, 0), 'legR': (-35, 0, 0), 'shinL': (45, 0, 0), 'shinR': (45, 0, 0),
                    'footL': (-12, 0, 0), 'footR': (-12, 0, 0), 'tail': (20, 0, 0)}, sides('arm', (45, 0, 18)))
    soar = merge({'chest': (-30, 0, 0), 'head': (10, 0, 0), 'jaw': (30, 0, 0), 'legL': (35, 0, 0), 'legR': (30, 0, 0), 'tail': (35, 0, 0)},
                 sides('arm', (-150, 0, 22)), sides('fore', (10, 0, 0)))
    land = merge({'chest': (25, 0, 0), 'head': (-20, 0, 0), 'jaw': (20, 0, 0)}, sides('arm', (-80, 0, 10)))
    r.attack('leap', [(0, {}), (.2, shake(crouch, 8)), (.45, crouch), (.58, soar), (.72, land), (.85, land), (1, {})])
    wind = merge({'chest': (10, -30, 0), 'head': (-10, 25, 0), 'armR': (40, 0, -35), 'armL': (-60, 0, 10)})
    rip = merge({'chest': (28, 28, 0), 'head': (-20, -25, 0), 'armR': (-110, 0, 25), 'armL': (30, 0, 20), 'jaw': (25, 0, 0), 'legL': (-35, 0, 0), 'legR': (30, 0, 0)})
    r.attack('dash', [(0, {}), (.25, shake(wind, 6)), (.4, wind), (.55, rip), (.8, rip), (1, {})])
    throw = merge({'head': (-50, 0, 0), 'jaw': (38, 0, 0), 'chest': (-28, 0, 0)}, sides('arm', (-10, 0, 40)), sides('fore', (-35, 0, 0)), {'tail': (25, 0, 0)})
    r.attack('howl', [(0, {}), (.2, merge({'chest': (10, 0, 0), 'head': (15, 0, 0)}, sides('arm', (10, 0, -10)))), (.45, throw),
                      (.55, shake(throw, 6, 1)), (.65, shake(throw, -6, 1)), (.75, throw), (1, {})])
    beat = merge(sides('arm', (-110, 0, -25)), sides('fore', (-55, 0, 0)), {'head': (-30, 0, 0), 'jaw': (20, 0, 0), 'chest': (-12, 0, 0)})
    pound = merge(sides('arm', (-50, 0, 8)), sides('fore', (-10, 0, 0)), {'chest': (25, 0, 0), 'jaw': (32, 0, 0), 'head': (-20, 0, 0)})
    r.attack('summon', [(0, {}), (.2, shake(beat, -15)), (.45, beat), (.6, pound), (.8, pound), (1, {})])
    over = merge(sides('arm', (-170, 0, -12)), sides('fore', (-10, 0, 0)), {'chest': (-25, 0, 0), 'head': (5, 0, 0), 'jaw': (20, 0, 0)})
    smash = merge(sides('arm', (-70, 0, 0)), {'chest': (40, 0, 0), 'head': (-35, 0, 0), 'jaw': (32, 0, 0)})
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.78, smash), (1, {})])
    # taller and more upright: long digitigrade legs, a longer torso, the head carried high and long arms ending in longer claws
    r.reshape({'leg': (1.05, 1.5, 1.05), 'shin': (1.05, 1.5, 1.05), 'foot': (1.05, 1, 1.1), 'body': (1, 1.3, 1), 'chest': (1.04, 1.42, 1.04), 'head': (1.1, 1.2, 1.1),
               'jaw': (1.1, 1.2, 1.1), 'arm': (1.05, 1.55, 1.05), 'fore': (1.05, 1.55, 1.05), 'hand': (1.05, 1.5, 1.05), 'tail': (1, 1, 1.15)})
    return r


# ---------------------------------------------------------------- 4. Grandmaster Aldric

def aldric():
    r = Rig('boss_aldric', 404)
    coat = Mat('coat', '6b4428', 'leather')
    coatc = Mat('coatc', '64402a', 'cloth')
    dark = Mat('dark', '3e2818', 'leather')
    trou = Mat('trou', '3b3539', 'cloth')
    wht = Mat('wht', 'e8e4da', 'cloth', stitch='d8b048')
    gold = Mat('gold', 'e0b040', 'gold')
    silv = Mat('silv', 'c9d2dc', 'metal')
    blade = Mat('blade', 'd6dee8', 'metal')
    skin = Mat('skin', 'd8a688', 'skin')
    beard = Mat('beard', 'b9b5ad', 'hair')
    hat = Mat('hat', '2d2320', 'leather')
    wood = Mat('wood', '7a5232', 'wood')
    red = Mat('vialr', 'c83040', 'glow')
    green = Mat('vialg', '4ec070', 'glow')
    holy = Mat('holy', 'ffe680', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2, 12, 0))
        r.box('leg' + k, trou, s * 2, 6, 0, 3, 6, 3)
        r.bone('shin' + k, (s * 2, 6.5, 0), 'leg' + k)
        r.box('shin' + k, dark, s * 2, 0, 0, 3, 6, 3)
        r.box('shin' + k, coat, s * 2, 5, 0, 4, 2, 4, deco={'front': lambda F: F.px(F.w // 2, 1, silv)})
        r.box('shin' + k, dark, s * 2, 0, -1.5, 3, 2, 2)
    r.bone('body', (0, 12, 0))
    r.box('body', coat, 0, 10, 0, 8, 3, 4)
    r.box('body', dark, 0, 12, 0, 9, 1, 5, deco={'front': lambda F: (F.px(F.w // 2, 0, gold), F.px(F.w // 2 - 1, 0, (gold, -1)))})
    r.bone('coatB', (0, 12, 2.5), 'body')
    r.box('coatB', coatc, 0, 2, 2.8, 9, 10, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('coat' + k, (s * 3, 12, -1), 'body')
        r.box('coat' + k, coatc, s * 4.6, 3, .2, 1, 9, 5)
        r.box('coat' + k, coatc, s * 3.4, 3, -2.6, 2, 9, 1, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, gold)})

    r.bone('chest', (0, 13, 0), 'body')

    def torso(F):
        c = F.w // 2
        F.rect(c - 1, 0, 2, F.h, wht)
        F.rect(c - 1, 0, 2, 3, (wht, 1))
        F.px(c - 1, 1, gold); F.px(c, 1, (gold, -1))
        for j in range(F.h): F.px(c - 2, j, (dark, 0)); F.px(c + 1, j, (dark, -1))
        for j in (3, 5, 7): F.px(c - 3, j, gold); F.px(c + 2, j, gold)
    r.box('chest', coat, 0, 13, 0, 8, 9, 5, deco={'front': torso})

    def sun(F):
        F.rect(0, 0, F.w, F.h, (gold, 1))
        F.px(1, 1, holy); F.px(0, 0, None); F.px(2, 0, None); F.px(0, 2, None); F.px(2, 2, None)
    r.box('chest', gold, 0, 16, -2.8, 3, 3, 1, deco={'front': sun})
    for (x, y) in [(0, 19.2), (0, 15), (-2, 17), (2, 17)]: r.box('chest', gold, x, y, -2.8, 1, 1, 1)
    for q in range(7): r.box('chest', dark, 3.3 - q * 1.15, 20.5 - q * 1.25, -2.9, 2, 1, 1)
    for q, m in ((1, red), (3, green), (5, red)): r.box('chest', m, 3.3 - q * 1.15, 18.6 - q * 1.25, -3.3, 1, 2, 1)
    for q in range(3): r.box('chest', wood, -2 + q * 2, 15 + q * .5, 2.9, 1, 6, 1)
    r.box('chest', silv, -2, 21, 2.9, 1, 1, 1); r.box('chest', silv, 0, 21.5, 2.9, 1, 1, 1); r.box('chest', silv, 2, 22, 2.9, 1, 1, 1)

    def capelet(F):
        F.rect(0, F.h - 1, F.w, 1, gold)
    r.box('chest', wht, 0, 19, .5, 10, 4, 6, deco={'front': capelet, 'back': capelet, 'left': capelet, 'right': capelet})
    r.box('chest', wht, 0, 22, .5, 6, 2, 6)

    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5, 21, 0), 'chest')
        r.box('arm' + k, coat, s * 5.2, 15, 0, 3, 6, 3)
        r.bone('fore' + k, (s * 5.2, 15, 0), 'arm' + k)
        r.box('fore' + k, coat, s * 5.2, 10, 0, 3, 5, 3)
        r.box('fore' + k, dark, s * 5.2, 10.5, 0, 4, 2, 4, deco={'front': lambda F: (F.px(0, 0, silv), F.px(F.w - 1, 0, silv))})
        r.bone('hand' + k, (s * 5.2, 10, 0), 'fore' + k)
        r.box('hand' + k, dark, s * 5.2, 8, 0, 3, 2, 3)
    # silver greatsword in the right hand, point down in the rig, carried forward by the base pose
    r.bone('blade', (-5.2, 9, 0), 'handR')
    r.box('blade', dark, -5.2, 7, 0, 1, 4, 1)
    r.box('blade', gold, -5.2, 11, 0, 1, 1, 1)
    r.box('blade', gold, -5.2, 6, 0, 1, 1, 5, deco={'left': lambda F: F.px(F.w // 2, 0, holy)})

    def edge(F):
        for j in range(F.h): F.px(0, j, 2); F.px(F.w - 1, j, -1)
        for j in range(2, F.h - 3, 3): F.px(1, j, (holy, -1))
    r.box('blade', blade, -5.2, -13, 0, 1, 19, 3, deco={'left': edge, 'right': edge})
    r.box('blade', blade, -5.2, -14, 0, 1, 1, 1)
    # repeating crossbow in the left hand
    r.bone('bow', (5.2, 9, 0), 'handL')
    r.box('bow', wood, 5.2, 8, -2.5, 2, 2, 8)
    r.box('bow', silv, 5.2, 9.5, -6, 9, 1, 1)
    for s in (-1, 1): r.box('bow', silv, 5.2 + s * 5, 9, -5.5, 1, 1, 2)
    r.box('bow', dark, 5.2, 10, -2, 2, 2, 3)
    r.box('bow', silv, 5.2, 10, -6.8, 1, 1, 1)

    r.bone('head', (0, 22, 0), 'chest')

    def face(F):
        F.rect(0, 1, 3, 1, (beard, -1)); F.rect(3, 1, 3, 1, (beard, -1))
        F.px(1, 2, '3c4c5c'); F.px(4, 2, '3c4c5c'); F.px(0, 2, -1); F.px(5, 2, -1)
        F.px(4, 1, '7a3a30'); F.px(5, 3, '7a3a30'); F.px(4, 3, -1)
        F.px(2, 3, -.5); F.px(3, 3, -1)
        F.rect(1, 4, 4, 1, beard); F.px(0, 4, -1); F.px(5, 4, -1)
        F.rect(0, 5, 6, 1, (beard, -.5)); F.px(2, 5, (beard, -2)); F.px(3, 5, (beard, -2))
        F.rect(0, 0, 6, 1, (hat, -1))
    r.box('head', skin, 0, 22, 0, 6, 6, 6, deco={'front': face, 'left': lambda F: F.rect(0, 0, 3, F.h, beard), 'right': lambda F: F.rect(F.w - 3, 0, 3, F.h, beard)})
    r.box('head', beard, 0, 19.5, -2.6, 5, 3, 1, deco={'front': lambda F: (F.px(0, F.h - 1, None), F.px(F.w - 1, F.h - 1, None))})
    r.box('head', beard, 0, 23, 3.4, 6, 4, 1)
    r.box('head', hat, 0, 28, 0, 14, 1, 14, deco={'top': lambda F: [F.px(i, j, -1) for i in range(F.w) for j in range(F.h) if 3 <= i < F.w - 3 and 3 <= j < F.h - 3]})

    def crown(F):
        F.rect(0, F.h - 1, F.w, 1, (dark, -1))
        F.px(F.w // 2, F.h - 1, silv); F.px(F.w // 2 - 1, F.h - 1, (silv, -1))
    r.box('head', hat, 0, 29, 0, 7, 4, 7, deco={'front': crown, 'left': crown, 'right': crown, 'back': crown})
    r.box('head', hat, 0, 33, 0, 5, 1, 5)
    r.box('head', gold, 3.6, 30, -1, 1, 2, 1)
    B = r.base
    B['armR'] = (-8, 0, -4); B['foreR'] = (-52, 0, 0); B['handR'] = (-6, 0, 0)
    B['armL'] = (-6, 0, 6); B['foreL'] = (-55, 0, 0); B['handL'] = (55, 0, 0)
    r.clip('idle', 3, [(0, {}), (.5, {'chest': (-3, 0, 0), 'head': (2, -8, 0), 'coatB': (4, 0, 0), 'blade': (4, 0, 0)}), (1, {})], True)
    st = lambda a: {'legL': (-a, 0, 0), 'legR': (a, 0, 0), 'armL': (a * .3, 0, 0), 'armR': (-a * .3, 0, 0), 'coatB': (abs(a) / 3 + 6, 0, 0),
                    'coatL': (max(0, a) * .6, 0, 0), 'coatR': (max(0, -a) * .6, 0, 0)}
    r.clip('walk', 1, [(0, st(30)), (.25, merge(st(0), {'shinL': (25, 0, 0)})), (.5, st(-30)), (.75, merge(st(0), {'shinR': (25, 0, 0)})), (1, st(30))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-150, 0, 10), 'foreR': (40, 0, 0), 'chest': (-8, -25, 0)}),
                          (.6, {'armR': (-40, 0, -10), 'foreR': (40, 0, 0), 'chest': (12, 25, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, {'chest': (25, 0, 0), 'head': (30, 0, 0), 'armR': (-30, 0, 0)}), (.5, {'chest': (-8, 0, 0), 'head': (-12, 0, 0)}), (1, {})])
    aim = {'armL': (-80, 0, -20), 'foreL': (55, 0, 0), 'handL': (35, 0, 0), 'chest': (0, 20, 0), 'head': (0, -18, 0), 'armR': (10, 0, -10)}
    kick = shake(merge(aim, {'armL': (-18, 0, 0), 'chest': (-6, 0, 0)}), 0)
    r.attack('volley', [(0, {}), (.2, shake(aim, 30)), (.45, aim), (.52, kick), (.58, aim), (.64, kick), (.7, aim), (.76, kick), (.84, aim), (1, {})])
    sky = {'armL': (-165, 0, -10), 'foreL': (55, 0, 0), 'handL': (-15, 0, 0), 'head': (-30, 0, 0), 'chest': (-10, 0, 0), 'armR': (-20, 0, -20)}
    skick = merge(sky, {'armL': (12, 0, 0), 'chest': (4, 0, 0)})
    r.attack('rain', [(0, {}), (.2, shake(sky, 25)), (.5, sky), (.55, shake(sky, -4)), (.64, skick), (.7, sky), (.76, skick), (.85, sky), (1, {})])
    lift = {'armR': (-165, 0, 10), 'foreR': (52, 0, 0), 'handR': (6, 0, 0), 'blade': (0, 0, 0), 'chest': (-14, 0, 0), 'head': (-20, 0, 0), 'armL': (20, 0, 15)}
    thrust = {'armR': (-80, 0, 0), 'foreR': (52, 0, 0), 'handR': (-80, 0, 0), 'chest': (16, 15, 0), 'head': (-12, -10, 0), 'armL': (30, 0, 20)}
    r.attack('cast', [(0, {}), (.2, shake(lift, 30)), (.45, lift), (.5, shake(lift, -5)), (.6, thrust), (.76, thrust), (1, {})])
    call = {'armL': (-170, 0, 12), 'foreL': (55, 0, 0), 'handL': (-60, 0, 0), 'head': (-18, 10, 0), 'chest': (-6, 0, 0)}
    point = {'armL': (-95, 0, -8), 'foreL': (55, 0, 0), 'handL': (35, 0, 0), 'chest': (10, 18, 0), 'head': (-6, -14, 0)}
    r.attack('summon', [(0, {}), (.2, shake(call, 30)), (.45, call), (.6, point), (.8, point), (1, {})])
    over = {'armR': (-170, 0, -15), 'foreR': (52, 0, 0), 'handR': (-30, 0, 0), 'armL': (-150, 0, -25), 'foreL': (50, 0, 0), 'chest': (-18, 0, 0), 'head': (-10, 0, 0)}
    smash = {'armR': (-60, 0, -5), 'foreR': (30, 0, 0), 'handR': (-40, 0, 0), 'armL': (-50, 0, -20), 'chest': (34, 0, 0), 'head': (-26, 0, 0),
             'legR': (-30, 0, 0), 'legL': (25, 0, 0), 'coatB': (-20, 0, 0)}
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.78, smash), (1, {})])
    return r


# ---------------------------------------------------------------- 5. The Gorged One

def gorged():
    r = Rig('boss_gorged', 505)
    pall = Mat('pall', '8e8198', 'skin')
    palld = Mat('palld', '74677e', 'skin')
    vest = Mat('vest', '42202e', 'tatter', rag=3)
    rag = Mat('rag', '1e1a22', 'tatter')
    shirt = Mat('shirt', 'b8ad9e', 'tatter', rag=2)
    claw = Mat('claw', 'ddd3be', 'bone', ring=2)
    memb = Mat('memb', '4a3a52', 'membrane')
    bone = Mat('bone', 'b8aa98', 'bone', ring=3)
    eye = Mat('eye', 'ff3046', 'glow')
    gold = Mat('gold', 'c9973e', 'gold')
    blood = '6a0e1a'
    dried = '4e1018'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 4.5, 9, 1))
        r.box('leg' + k, rag, s * 4.8, 4, 1, 5, 6, 5)
        r.bone('shin' + k, (s * 4.8, 4.5, 1), 'leg' + k)
        r.box('shin' + k, palld, s * 4.8, 0, .5, 4, 5, 4)
        for dx in (-1.2, 0, 1.2): r.box('shin' + k, claw, s * 4.8 + dx, 0, -2, 1, 1, 1)
    r.bone('body', (0, 9, 1))
    r.box('body', rag, 0, 6, 1.5, 12, 5, 9)
    r.bone('belly', (0, 11, 0), 'body')

    def stains(F):
        c = F.w // 2
        for i, ln in [(c - 3, 5), (c - 1, 8), (c, 10), (c + 1, 6), (c + 3, 4), (c - 5, 2), (c + 5, 3)]:
            for j in range(ln): F.px(i, j, blood if j < ln - 1 else dried)
        F.px(c, 7, (pall, -2)); F.px(c, 8, (pall, -1.5))
        for j in (3, 5, 8, 10): F.px(1, j, 1.2); F.px(F.w - 2, j, 1.2)
        for j in range(F.h): F.px(c - 4, j, -.6, keep=True) if j % 3 else None
    r.box('belly', pall, 0, 8, -1, 16, 12, 13, deco={'front': stains})
    for s in (-1, 1):
        def flap(F, s=s):
            for j in range(1, F.h - 2, 2): F.px(F.w - 1 if s > 0 else 0, j, gold, keep=True)
        r.box('belly', vest, s * 6, 11, -7.9, 4, 9, 1, deco={'front': flap})
        r.box('belly', vest, s * 8.1, 11, -1, 1, 9, 12)
    r.bone('chest', (0, 19, 1), 'body')
    r.box('chest', pall, 0, 18, 1, 14, 8, 10)
    r.box('chest', vest, 0, 21, 1, 15, 5, 11)
    r.box('chest', pall, 0, 24, 3.5, 10, 4, 7)
    r.box('chest', shirt, 0, 24, -4.6, 6, 3, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('wing' + k, (s * 3, 27, 6), 'chest')
        r.box('wing' + k, bone, s * 6.5, 26.5, 6.5, 7, 1, 1)
        r.box('wing' + k, memb, s * 6.5, 21.5, 6.5, 7, 5, 1)
        r.box('wing' + k, memb, s * 9.5, 24, 6.5, 1, 2, 1)
        r.box('wing' + k, claw, s * 10.5, 27, 6.5, 1, 1, 1)
    r.bone('head', (0, 25, -3), 'chest')

    def skull(F):
        F.rect(1, 2, 2, 1, -1.5); F.rect(5, 2, 2, 1, -1.5)
        F.px(2, 3, eye); F.px(5, 3, eye)
        F.px(3, 0, '6a5878'); F.px(4, 1, '6a5878'); F.px(4, 0, '6a5878')
        F.px(0, 4, -1); F.px(F.w - 1, 4, -1)

    def upper(F):
        F.rect(0, 0, F.w, 1, (pall, -1))
        for i in range(F.w): F.px(i, 1, 'efe6d6' if i % 2 == 0 else '2a0a12')

    def maw(F):
        F.rect(0, 0, F.w, F.h, '2a0a12')
        for i in range(F.w): F.px(i, F.h - 1, 'efe6d6' if i % 2 == 0 else '5a1424')
        for j in range(F.h): F.px(0, j, 'efe6d6' if j % 2 else '5a1424'); F.px(F.w - 1, j, 'efe6d6' if j % 2 else '5a1424')
    r.box('head', pall, 0, 25, -6, 8, 5, 7, deco={'front': skull})
    r.box('head', pall, 0, 23, -6.5, 10, 2, 8, deco={'front': upper, 'bottom': maw})
    for s in (-1, 1):
        r.box('head', pall, s * 4.5, 27, -4.5, 1, 4, 2)
        r.box('head', eye, s * 1.8, 27.5, -9.6, 1, 1, 1)
    r.bone('jaw', (0, 24, -3), 'head')

    def lower(F):
        for i in range(F.w): F.px(i, 0, 'efe6d6' if i % 2 else '2a0a12')
        F.rect(0, 1, F.w, 1, (pall, -1))
        for i in (3, 4, 6, 8): F.px(i, 1, blood); F.px(i, 2, dried) if i in (4, 8) else None

    def gum(F):
        F.rect(0, 0, F.w, F.h, '5a1424')
        for i in range(F.w): F.px(i, F.h - 1, 'efe6d6' if i % 2 else '3a0a16')
        for j in range(F.h - 1): F.px(0, j, 'efe6d6' if j % 2 else '3a0a16'); F.px(F.w - 1, j, 'efe6d6' if j % 2 else '3a0a16')
    r.box('jaw', pall, 0, 20, -7, 11, 3, 8, deco={'front': lower, 'top': gum})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 7.5, 25, 0), 'chest')
        r.box('arm' + k, vest, s * 8, 20, 0, 3, 5, 3)
        r.box('arm' + k, pall, s * 8, 15, 0, 2, 10, 2)
        r.bone('fore' + k, (s * 8, 15.5, 0), 'arm' + k)
        r.box('fore' + k, palld, s * 8, 6, 0, 2, 10, 2)
        r.box('fore' + k, shirt, s * 8, 7, 0, 3, 2, 3)
        r.bone('hand' + k, (s * 8, 6, 0), 'fore' + k)
        r.box('hand' + k, palld, s * 8, 4, 0, 3, 2, 3)
        for dx in (-1, 0, 1):
            r.box('hand' + k, claw, s * 8 + dx, 0, 0, 1, 4, 1)
            r.box('hand' + k, claw, s * 8 + dx, 0, -1, 1, 1, 1)
    B = r.base
    B['chest'] = (28, 0, 0); B['head'] = (-30, 0, 0)
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-30, 0, 12)); B['fore' + k] = (-22, 0, 0); B['hand' + k] = (16, 0, 0)
        B['wing' + k] = mirror(s, (-25, 18, -22)); B['leg' + k] = (-8, 0, 0); B['shin' + k] = (10, 0, 0)
    r.clip('idle', 2.4, [(0, {}), (.5, merge({'belly': (4, 0, 0), 'jaw': (12, 0, 0), 'head': (-4, 0, 3), 'chest': (3, 0, 0)},
                                             sides('wing', (0, -12, 8)), sides('arm', (6, 0, 4)))), (1, {})], True)
    st = lambda a: merge({'legL': (-a, 0, 0), 'legR': (a, 0, 0), 'body': (0, 0, a / 5), 'armL': (a / 2, 0, 0), 'armR': (-a / 2, 0, 0), 'belly': (0, 0, -a / 6)})
    r.clip('walk', 1.4, [(0, st(25)), (.5, st(-25)), (1, st(25))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-150, 0, -15), 'chest': (-12, -20, 0), 'jaw': (20, 0, 0)}),
                          (.6, {'armR': (-30, 0, 30), 'chest': (10, 25, 0), 'jaw': (35, 0, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, merge({'chest': (25, 0, 0), 'head': (30, 0, 0)}, sides('wing', (0, -20, -20)))), (.5, {'chest': (-25, 0, 0), 'jaw': (45, 0, 0)}), (1, {})])
    reach = merge(sides('arm', (-95, 0, 15)), sides('fore', (10, 0, 0)), sides('hand', (-30, 0, 0)), {'chest': (14, 0, 0), 'head': (-10, 0, 0), 'jaw': (50, 0, 0)},
                  sides('wing', (0, 0, 25)))
    gulp = merge(sides('arm', (-60, 0, -25)), sides('fore', (-80, 0, 0)), {'chest': (-8, 0, 0), 'head': (-22, 0, 0), 'jaw': (20, 0, 0), 'belly': (-6, 0, 0)},
                 sides('wing', (0, -10, 35)))
    r.attack('drain', [(0, {}), (.2, shake(reach, -20)), (.42, reach), (.5, shake(reach, 8)), (.6, gulp), (.68, merge(gulp, {'jaw': (0, 0, 0)})),
                       (.76, gulp), (.84, merge(gulp, {'jaw': (0, 0, 0)})), (1, {})])
    rear = merge(sides('arm', (-170, 0, 15)), sides('fore', (15, 0, 0)), {'chest': (-35, 0, 0), 'head': (10, 0, 0), 'jaw': (35, 0, 0)}, sides('wing', (0, -15, 40)))
    flop = merge(sides('arm', (-50, 0, 10)), {'chest': (25, 0, 0), 'head': (-20, 0, 0), 'jaw': (15, 0, 0), 'belly': (12, 0, 0)}, sides('wing', (0, 20, -20)))
    r.attack('slam', [(0, {}), (.2, shake(rear, 20)), (.42, rear), (.5, shake(rear, -6)), (.6, flop), (.78, flop), (1, {})])
    retch = merge(sides('arm', (-30, 0, -35)), sides('fore', (-60, 0, 0)), {'chest': (18, 0, 0), 'head': (30, 0, 0), 'jaw': (50, 0, 0), 'belly': (8, 0, 0)},
                  sides('wing', (0, -20, 45)))
    spew = merge(sides('arm', (-20, 0, 40)), {'chest': (-20, 0, 0), 'head': (-25, 0, 0), 'jaw': (58, 0, 0), 'belly': (-8, 0, 0)}, sides('wing', (0, 20, 55)))
    r.attack('summon', [(0, {}), (.2, shake(retch, 8)), (.35, shake(retch, -8)), (.45, retch), (.6, spew), (.8, spew), (1, {})])
    up = merge(sides('arm', (-160, 0, 35)), sides('fore', (20, 0, 0)), {'chest': (-25, 0, 0), 'head': (-30, 0, 0), 'jaw': (45, 0, 0)}, sides('wing', (0, -10, 50)))
    fling = merge(sides('arm', (-40, 0, 60)), {'chest': (18, 0, 0), 'head': (-10, 0, 0), 'jaw': (25, 0, 0)}, sides('wing', (0, 20, 15)))
    r.attack('rain', [(0, {}), (.2, shake(up, 25)), (.45, up), (.55, shake(up, -6, 2)), (.64, fling), (.82, fling), (1, {})])
    return r


# ---------------------------------------------------------------- 6. Fenrath the Feral

def fenrath():
    r = Rig('boss_fenrath', 606)
    fur = Mat('fur', '3b2d25', 'fur', shag=True)
    furd = Mat('furd', '241b17', 'fur')
    furs = Mat('furs', '3b2d25', 'fur')
    hide = Mat('hide', '5e4740', 'skin')
    rib = Mat('rib', 'cdbf9f', 'bone')
    claw = Mat('claw', 'e2dccb', 'bone', ring=2)
    eye = Mat('eye', 'd8f4ff', 'glow')
    chain = Mat('chain', '737780', 'chain')
    iron = Mat('iron', '5e6168', 'metal')
    nose = Mat('nose', '161214', 'plain')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3, 14, 5))
        r.box('leg' + k, furs, s * 3.3, 8, 4.5, 3, 7, 5)
        r.bone('hock' + k, (s * 3.3, 8.5, 6), 'leg' + k)
        r.box('hock' + k, furd, s * 3.3, 3, 7, 2, 6, 2)
        r.bone('foot' + k, (s * 3.3, 3.5, 7), 'hock' + k)
        r.box('foot' + k, furd, s * 3.3, 0, 5.5, 3, 3, 4)
        for dx in (-1, 0, 1): r.box('foot' + k, claw, s * 3.3 + dx, 0, 3, 1, 1, 1)
    r.bone('body', (0, 13, 3))
    r.box('body', furs, 0, 10, 4, 7, 6, 8)
    r.box('body', fur, 0, 15, 4, 5, 2, 6)
    r.bone('tail', (0, 14.5, 8), 'body')
    r.box('tail', fur, 0, 12.5, 11, 3, 3, 6)
    r.bone('tail2', (0, 14, 14), 'tail')
    r.box('tail2', fur, 0, 12.5, 16.5, 2, 2, 5)

    r.bone('chest', (0, 13, 1), 'body')

    def ribs(F):
        for j in range(F.h):
            for i in range(F.w):
                if j < 2 or j == F.h - 1: continue
                F.px(i, j, (rib, -1 if j == F.h - 2 else 0) if i % 2 == 0 and 1 < i < F.w - 2 else (hide, -1.5 if j > 2 else -.5))
        for i in range(F.w): F.px(i, 2, (furd, 0) if i % 3 else (hide, -1))
    r.box('chest', furs, 0, 10, -5, 8, 8, 10, deco={'left': ribs, 'right': ribs})
    for q, (y, z, h) in enumerate([(18, -2, 2), (18, -6, 3), (18, -9, 2), (16, 2, 2)]):
        r.box('chest', fur, 0, y, z, 4 - (q == 2), h, 3)
    r.box('chest', fur, 0, 13, -11, 6, 6, 4)
    r.box('chest', chain, 0, 14, -11, 7, 1, 5)
    r.box('chest', iron, 0, 13.5, -13.8, 2, 2, 1)
    r.bone('chain', (0, 14, -13.8), 'chest')
    for q in range(3): r.box('chain', chain, .5 * (q % 2), 11.5 - q * 2, -13.8, 1, 2, 1)
    r.box('chain', iron, .5, 5.8, -13.8, 2, 1, 1)
    r.bone('head', (0, 16, -12), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.5))
        F.px(1, 2, (nose, 0)); F.px(F.w - 2, 2, (nose, 0))
        F.px(2, 3, 'b89a8a'); F.px(3, 4, 'b89a8a')
    r.box('head', fur, 0, 14, -14.5, 6, 5, 5, deco={'front': face})
    r.box('head', furs, 0, 14.5, -19, 3, 2, 4)
    r.box('head', nose, 0, 15.5, -21.1, 2, 1, 1)
    for s in (-1, 1):
        r.box('head', eye, s * 1.8, 16.5, -17.1, 1, 1, 1)
        r.box('head', fur, s * 2.2, 19, -13, 2, 3, 2)
        r.box('head', furd, s * 2.6, 22, -12.5, 1, 2, 1)
        r.box('head', claw, s * 1, 13.5, -20.6, 1, 1, 1)
    r.bone('jaw', (0, 14.5, -15), 'head')
    r.box('jaw', furd, 0, 12.5, -18.5, 3, 2, 5, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, '5a1a22'), [F.px(i, F.h - 1, 'e8e2d0') for i in range(F.w)])})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4, 16, -6), 'chest')
        r.box('arm' + k, furs, s * 4.3, 8, -6.5, 3, 8, 4)
        r.bone('fore' + k, (s * 4.3, 8.5, -6.5), 'arm' + k)
        r.box('fore' + k, furd, s * 4.3, 2, -6.5, 2, 7, 2)
        r.bone('hand' + k, (s * 4.3, 2.5, -6.5), 'fore' + k)
        r.box('hand' + k, furd, s * 4.3, 0, -7.5, 3, 2, 4)
        for dx in (-1, 0, 1): r.box('hand' + k, claw, s * 4.3 + dx, 0, -10, 1, 1, 1)
    B = r.base
    B['tail'] = (-18, 0, 0); B['tail2'] = (-12, 0, 0); B['head'] = (30, 0, 0); B['chest'] = (-38, 0, 0); B['armL'] = (36, 0, 0); B['armR'] = (36, 0, 0)
    r.clip('idle', 1.6, [(0, {}), (.5, {'chest': (3, 0, 0), 'jaw': (14, 0, 0), 'tail': (0, 14, 0), 'tail2': (0, 12, 0), 'chain': (0, 0, 10), 'head': (2, 5, 0)}),
                         (1, {})], True)
    st = lambda a: {'armL': (-a, 0, 0), 'armR': (a, 0, 0), 'legL': (a, 0, 0), 'legR': (-a, 0, 0), 'chest': (0, 0, a / 10), 'chain': (a / 2, 0, 0), 'tail': (0, a / 3, 0)}
    r.clip('walk', .8, [(0, st(34)), (.25, merge(st(0), {'foreL': (-20, 0, 0)})), (.5, st(-34)), (.75, merge(st(0), {'foreR': (-20, 0, 0)})), (1, st(34))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'head': (-25, 0, 0), 'jaw': (40, 0, 0), 'armR': (-70, 0, 0), 'chest': (-10, 0, 0)}),
                          (.6, {'head': (25, 0, 0), 'jaw': (0, 0, 0), 'armR': (-20, 0, 0), 'chest': (8, 0, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, {'chest': (25, 0, 0), 'head': (30, 0, 0), 'armL': (40, 0, 0), 'armR': (40, 0, 0)}), (.5, {'head': (-45, 0, 0), 'jaw': (35, 0, 0)}), (1, {})])
    coil = {'chest': (14, 0, 0), 'head': (-16, 0, 0), 'armL': (30, 0, 0), 'armR': (30, 0, 0), 'foreL': (-30, 0, 0), 'foreR': (-30, 0, 0),
            'legL': (-30, 0, 0), 'legR': (-30, 0, 0), 'hockL': (35, 0, 0), 'hockR': (35, 0, 0), 'tail': (-15, 0, 0), 'jaw': (10, 0, 0)}
    fly = {'chest': (-22, 0, 0), 'head': (14, 0, 0), 'jaw': (40, 0, 0), 'armL': (-95, 0, 0), 'armR': (-85, 0, 0), 'foreL': (10, 0, 0), 'foreR': (10, 0, 0),
           'legL': (55, 0, 0), 'legR': (50, 0, 0), 'hockL': (-20, 0, 0), 'hockR': (-20, 0, 0), 'tail': (30, 0, 0), 'chain': (40, 0, 0)}
    land = {'chest': (10, 0, 0), 'armL': (-35, 0, 0), 'armR': (-30, 0, 0), 'jaw': (25, 0, 0), 'head': (-10, 0, 0)}
    r.attack('leap', [(0, {}), (.2, shake(coil, 6)), (.45, coil), (.58, fly), (.72, land), (.85, land), (1, {})])
    up = {'head': (-62, 0, 0), 'jaw': (42, 0, 0), 'chest': (-24, 0, 0), 'armL': (20, 0, 0), 'armR': (20, 0, 0), 'tail': (-20, 0, 0), 'chain': (-30, 0, 0)}
    r.attack('howl', [(0, {}), (.2, {'head': (20, 0, 0), 'chest': (10, 0, 0)}), (.45, up), (.55, shake(up, 6, 1)), (.65, shake(up, -6, 1)),
                      (.75, up), (1, {})])
    low = {'chest': (12, 0, 0), 'head': (-12, 0, 0), 'armL': (20, 0, 0), 'armR': (25, 0, 0), 'legL': (-25, 0, 0), 'legR': (-20, 0, 0), 'jaw': (15, 0, 0)}
    lunge = {'chest': (-6, 0, 0), 'head': (8, 0, 0), 'jaw': (42, 0, 0), 'armL': (-75, 0, 0), 'armR': (-60, 0, 0), 'legL': (50, 0, 0), 'legR': (45, 0, 0),
             'tail': (25, 0, 0), 'chain': (50, 0, 0)}
    r.attack('dash', [(0, {}), (.25, shake(low, 6)), (.4, low), (.55, lunge), (.7, merge(lunge, {'jaw': (-40, 0, 0)})), (.85, lunge), (1, {})])
    # taller and more upright: long hind legs, a deeper chest, the head carried high, long arms
    r.reshape({'leg': (1.1, 1.45, 1.1), 'hock': (1.1, 1.45, 1.1), 'foot': (1.1, 1, 1.15), 'body': (1.05, 1.3, 1.05), 'chest': (1.1, 1.45, 1.1), 'head': (1.15, 1.25, 1.15),
               'jaw': (1.15, 1.25, 1.15), 'arm': (1.1, 1.5, 1.1), 'fore': (1.1, 1.5, 1.1), 'hand': (1.1, 1.4, 1.1), 'tail': (1, 1, 1.15)})
    return r


# ---------------------------------------------------------------- 7. Witchfinder Kael

def kael():
    r = Rig('boss_kael', 707)
    coat = Mat('coat', '1f1c22', 'cloth')
    coatl = Mat('coatl', '25212a', 'leather')
    wht = Mat('wht', 'ece8e0', 'cloth')
    sash = Mat('sash', 'a3201e', 'cloth')
    skin = Mat('skin', 'c9bcae', 'skin')
    hair = Mat('hair', '18141a', 'hair')
    hat = Mat('hat', '151318', 'leather')
    silv = Mat('silv', 'c4ccd4', 'metal')
    iron = Mat('iron', '45454c', 'metal')
    cage = Mat('cage', '3c3c44', 'cage')
    ember = Mat('ember', 'ff8a1e', 'glow')
    flame = Mat('flame', 'ff9a1e', 'flame')
    wood = Mat('wood', '5a3a22', 'wood')
    trou = Mat('trou', '2b272e', 'cloth')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 1.6, 15, 0))
        r.box('leg' + k, trou, s * 1.6, 8, 0, 2, 7, 2)
        r.bone('shin' + k, (s * 1.6, 8.5, 0), 'leg' + k)
        r.box('shin' + k, coatl, s * 1.6, 0, 0, 2, 8, 3)
        r.box('shin' + k, coatl, s * 1.6, 6, 0, 3, 2, 3, deco={'front': lambda F: F.px(1, 1, silv)})
        r.box('shin' + k, coatl, s * 1.6, 0, -2, 2, 1, 1)
    r.bone('body', (0, 15, 0))
    r.box('body', coat, 0, 13.5, 0, 6, 2, 4)

    def sash_front(F):
        for i in range(F.w): F.px(i, 0, 1) if i % 2 else None
    r.box('body', sash, 0, 15, 0, 7, 2, 5, deco={'front': sash_front})
    r.box('body', sash, 2.4, 10, -2.6, 1, 5, 1)
    r.box('body', sash, 3.4, 11, -2.6, 1, 4, 1)
    r.box('body', sash, 2.9, 14.5, -2.9, 2, 2, 1)
    r.bone('coatB', (0, 15, 2), 'body')
    r.box('coatB', coat, 0, 4, 2.3, 7, 11, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('coat' + k, (s * 2, 15, -1), 'body')
        r.box('coat' + k, coat, s * 3.6, 5, .2, 1, 10, 4)
        r.box('coat' + k, coat, s * 2.4, 5, -2.3, 2, 9, 1)

    r.bone('chest', (0, 16, 0), 'body')

    def torso(F):
        c = F.w // 2
        for j in range(1, F.h, 2): F.px(c, j, silv)
        for j in range(F.h): F.px(c - 1, j, -1)
    r.box('chest', coat, 0, 16, 0, 6, 10, 4, deco={'front': torso})
    r.box('chest', wht, 0, 24, 0, 8, 2, 5)
    r.box('chest', wht, 0, 21.5, -2.3, 3, 3, 1, deco={'front': lambda F: (F.px(1, 0, -1), F.px(1, 1, -1), F.px(1, 2, -1))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4, 25, 0), 'chest')
        r.box('arm' + k, coat, s * 4, 19, 0, 2, 6, 3)
        r.bone('fore' + k, (s * 4, 19.5, 0), 'arm' + k)
        r.box('fore' + k, coat, s * 4, 14, 0, 2, 6, 3)
        r.box('fore' + k, wht, s * 4, 14, 0, 3, 2, 4)
        r.bone('hand' + k, (s * 4, 14, 0), 'fore' + k)
        r.box('hand' + k, coatl, s * 4, 12, 0, 2, 2, 2)
    # burning brazier-torch in the right hand
    r.bone('torch', (-4, 13, 0), 'handR')
    r.box('torch', wood, -4, 9, -.5, 1, 12, 1)
    r.box('torch', iron, -4, 18, -.5, 2, 1, 2)
    r.box('torch', cage, -4, 20, -.5, 3, 3, 3)
    r.box('torch', ember, -4, 20.5, -.5, 2, 2, 2)
    r.bone('flame', (-4, 23, -.5), 'torch')
    r.box('flame', flame, -4, 23, -.5, 3, 3, 3)
    r.box('flame', flame, -4, 26, -.5, 2, 2, 2)
    r.box('flame', flame, -3.5, 28, -1, 1, 2, 1)
    # repeating crossbow in the left hand
    r.bone('bow', (4, 13, 0), 'handL')
    r.box('bow', wood, 4, 12, -2.5, 2, 2, 8)
    r.box('bow', iron, 4, 13.5, -6, 11, 1, 1)
    for s in (-1, 1): r.box('bow', iron, 4 + s * 6, 13, -5.5, 1, 1, 2)
    r.box('bow', wood, 4, 14, -2, 2, 3, 3, deco={'front': lambda F: F.rect(0, 0, F.w, 1, silv)})
    r.box('bow', silv, 4, 12.5, -6.8, 1, 1, 1)

    r.bone('head', (0, 26, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, hair)
        F.px(1, 1, (hair, 1)); F.px(3, 1, (hair, 1))
        F.px(1, 2, '0c080e'); F.px(3, 2, '0c080e'); F.px(1, 3, (skin, -2.5)); F.px(3, 3, (skin, -2.5))
        F.px(1, 2, 'd0601a')
        F.px(3, 2, 'd0601a')
        F.px(0, 3, -1.5); F.px(4, 3, -1.5); F.px(2, 3, -.5)
        F.rect(1, 4, 3, 1, (skin, -2.2)); F.px(0, 4, -1); F.px(4, 4, -1)
        F.rect(0, 5, 5, 1, -.8)
    r.box('head', skin, 0, 26, 0, 5, 6, 5, deco={'front': face, 'left': lambda F: F.rect(0, 0, 3, F.h - 1, hair), 'right': lambda F: F.rect(F.w - 3, 0, 3, F.h - 1, hair)})
    r.box('head', hair, 0, 27, 2.6, 5, 4, 1)
    r.box('head', hat, 0, 31, 0, 11, 1, 11)

    def crown(F):
        F.rect(0, F.h - 1, F.w, 1, (hat, 2))
    r.box('head', hat, 0, 32, 0, 6, 4, 6, deco={'front': lambda F: (crown(F), F.rect(F.w // 2 - 1, F.h - 2, 2, 2, silv), F.px(F.w // 2 - 1, F.h - 2, (silv, -1))),
                                                  'left': crown, 'right': crown, 'back': crown})
    r.box('head', hat, 0, 36, 0, 5, 2, 5)
    B = r.base
    B['armR'] = (-10, 0, -6); B['foreR'] = (-48, 0, 0); B['torch'] = (48, 0, 0)
    B['armL'] = (-6, 0, 6); B['foreL'] = (-60, 0, 0); B['handL'] = (60, 0, 0)
    r.clip('idle', 2.5, [(0, {'flame': (0, 0, -6)}), (.25, {'flame': (6, 0, 8)}), (.5, {'chest': (-2, 0, 0), 'head': (3, 10, 0), 'flame': (-4, 0, -2), 'torch': (0, 0, -4)}),
                         (.75, {'flame': (4, 0, 9)}), (1, {'flame': (0, 0, -6)})], True)
    st = lambda a: {'legL': (-a, 0, 0), 'legR': (a, 0, 0), 'coatB': (abs(a) / 3 + 4, 0, 0), 'coatL': (max(0, a) * .5, 0, 0), 'coatR': (max(0, -a) * .5, 0, 0),
                    'flame': (a / 2, 0, 0)}
    r.clip('walk', 1.1, [(0, st(28)), (.25, merge(st(0), {'shinL': (25, 0, 0)})), (.5, st(-28)), (.75, merge(st(0), {'shinR': (25, 0, 0)})), (1, st(28))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-140, 0, 10), 'foreR': (40, 0, 0), 'chest': (-8, -20, 0)}),
                          (.6, {'armR': (-40, 0, -15), 'foreR': (30, 0, 0), 'chest': (12, 25, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, {'chest': (20, 0, 0), 'head': (30, 0, 0)}), (.5, {'armR': (-90, 0, 0), 'head': (-15, 0, 0)}), (1, {})])
    aim = {'armL': (-86, 0, -12), 'foreL': (60, 0, 0), 'handL': (28, 0, 0), 'chest': (0, 22, 0), 'head': (0, -20, 0), 'armR': (15, 0, -10)}
    kick = merge(aim, {'armL': (-16, 0, 0), 'chest': (-5, 0, 0)})
    r.attack('volley', [(0, {}), (.2, shake(aim, 30)), (.45, aim), (.52, kick), (.58, aim), (.64, kick), (.7, aim), (.76, kick), (.84, aim), (1, {})])
    high = {'armR': (-170, 0, 8), 'foreR': (48, 0, 0), 'torch': (122, 0, 0), 'chest': (-12, 0, 0), 'head': (-25, 0, 0), 'flame': (0, 0, 12)}
    sweep = {'armR': (-95, 0, -25), 'foreR': (48, 0, 0), 'torch': (110, 0, 0), 'chest': (14, 15, 0), 'head': (-6, -10, 0), 'flame': (25, 0, 0)}
    r.attack('rain', [(0, {}), (.2, shake(high, 25)), (.5, high), (.55, shake(high, -5)), (.64, sweep), (.82, sweep), (1, {})])
    call = merge(high, {'armL': (25, 0, 15), 'head': (-34, 0, 0), 'chest': (-14, 0, 0)})
    command = {'armR': (-110, 0, 0), 'foreR': (48, 0, 0), 'torch': (140, 0, 0), 'chest': (14, 0, 0), 'head': (-10, 0, 0), 'armL': (10, 0, 10), 'flame': (30, 0, 0)}
    r.attack('summon', [(0, {}), (.2, shake(call, 25)), (.45, call), (.6, command), (.8, command), (1, {})])
    back = {'armR': (40, 0, -25), 'foreR': (20, 0, 0), 'chest': (-6, -35, 0), 'head': (0, 30, 0), 'flame': (-20, 0, 0)}
    thrust = {'armR': (-100, 0, 5), 'foreR': (48, 0, 0), 'torch': (135, 0, 0), 'chest': (16, 20, 0), 'head': (-12, -18, 0), 'flame': (40, 0, 0)}
    r.attack('cast', [(0, {}), (.2, shake(back, 6)), (.45, back), (.5, shake(back, -4)), (.6, thrust), (.76, thrust), (1, {})])
    return r


# ---------------------------------------------------------------- 8. Vharn, the Cinder Tyrant

def pat_magma(m, f, i, j, A, C, s):
    """Obsidian plate with glowing seams running diagonally, brighter where two seams meet."""
    if (f in SIDES or f == 'top') and A >= 4 and C >= 4:
        k = (i + j + 2 * s) % 10
        run = (j + s) % 6 < 3
        if k == 0 and run: return 0, lit('ff6a1e') if (i + s) % 3 else lit('ffb050')
        if k == 1 and run: return 0, rgb('6e1c0e')
    d = 0
    if f in SIDES and C >= 3: d += .9 if j == 0 else -.8 if j == C - 1 else 0
    return d, None


def pat_stars(m, f, i, j, A, C, s):
    """Starry shroud: a sparse fixed lattice of stars over violet black folds, ragged hem."""
    r = pat_tatter(m, f, i, j, A, C, s)
    if r is None: return None
    if (i * 7 + j * 11 + s * 5) % 23 == 0: return 0, lit('e8dcff')
    if (i * 5 + j * 3 + s) % 29 == 0: return 0, rgb('9b7bff')
    return r


def pat_ember(m, f, i, j, A, C, s):
    """Smouldering cloth: black with embers that thicken towards a burning, ragged hem."""
    r = pat_tatter(m, f, i, j, A, C, s)
    if r is None: return None
    if f in SIDES and C >= 4:
        h = j / (C - 1)
        if h > .7 and (i + j + s) % 3 == 0: return 0, (lit('ff6a1e') if h > .85 else rgb('b8380e'))
        if (i * 5 + j * 7 + s) % 19 == 0: return 0, lit('ff8a2a')
    return r


PATS.update(magma=pat_magma, stars=pat_stars, ember=pat_ember)


def vharn():
    r = Rig('boss_vharn', 808)
    plate = Mat('plate', '2a2528', 'magma')
    iron = Mat('iron', '35313a', 'metal')
    gold = Mat('gold', 'd6a43c', 'gold')
    ash = Mat('ash', '8a8480', 'skin')
    ember = Mat('emberc', '1c1618', 'ember')
    mag = Mat('mag', 'ff6a1e', 'glow')
    horn = Mat('horn', '2b2224', 'bone', ring=2)
    molten = Mat('molten', 'ff7a26', 'glow')
    chain = Mat('chain', '5a5660', 'chain')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3.2, 15, 0))
        r.box('leg' + k, iron, s * 3.2, 8, 0, 5, 7, 5)
        r.bone('shin' + k, (s * 3.2, 8.5, 0), 'leg' + k)
        r.box('shin' + k, plate, s * 3.2, 1, 0, 5, 8, 5)
        r.box('shin' + k, gold, s * 3.2, 7.5, -.5, 6, 2, 5, deco={'front': lambda F: F.px(F.w // 2, 1, mag)})
        r.box('shin' + k, plate, s * 3.2, 0, -1, 6, 2, 7)
    r.bone('body', (0, 15, 0))
    r.box('body', plate, 0, 13, 0, 11, 4, 6)
    r.box('body', gold, 0, 15.5, 0, 12, 2, 7, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 2, mag), F.px(F.w // 2 - 1, 0, (mag, 2)))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('tasset' + k, (s * 3.5, 15, -1), 'body')
        r.box('tasset' + k, plate, s * 3.5, 8, -2.6, 5, 7, 1, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, gold)})
    r.bone('chest', (0, 17, 0), 'body')

    def cuirass(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, (gold, 0) if j % 3 else (gold, 1))
        F.rect(c - 2, 3, 5, 3, (mag, 0))
        F.rect(c - 1, 4, 3, 1, (mag, 2))
        F.px(c - 2, 3, (plate, 0)); F.px(c + 2, 3, (plate, 0)); F.px(c - 2, 5, (plate, 0)); F.px(c + 2, 5, (plate, 0))
        F.rect(0, 0, F.w, 1, gold)
    r.box('chest', plate, 0, 17, 0, 12, 11, 7, deco={'front': cuirass})
    r.box('chest', iron, 0, 27, .5, 8, 2, 6)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('chest', plate, s * 7, 24, 0, 6, 5, 8)
        r.box('chest', gold, s * 7, 23.5, 0, 7, 1, 9)
        for q in range(3): r.box('chest', horn, s * (5.5 + q * 1.5), 29 + q * .7, 1, 1, 2 + q, 1)
        r.bone('arm' + k, (s * 7.5, 25, 0), 'chest')
        r.box('arm' + k, iron, s * 8, 18, 0, 4, 7, 4)
        r.bone('fore' + k, (s * 8, 18.5, 0), 'arm' + k)
        r.box('fore' + k, plate, s * 8, 11, 0, 5, 8, 5)
        r.box('fore' + k, gold, s * 8, 16, 0, 6, 2, 6)
        r.bone('hand' + k, (s * 8, 11.5, 0), 'fore' + k)
        r.box('hand' + k, iron, s * 8, 8.5, 0, 4, 3, 4, deco={'front': lambda F: [F.px(i, 0, gold) for i in range(0, F.w, 2)]})
        r.bone('cape' + k, (s * 3, 27, 4), 'chest')
        r.box('cape' + k, ember, s * 3.5, 12, 4.2, 7, 15, 1)
        r.bone('cape' + k + '2', (s * 3.5, 12, 4.2), 'cape' + k)
        r.box('cape' + k + '2', ember, s * 3.8, 1, 4.2, 8, 11, 1)
    # molten greatsword, point down in the rig like Aldric's
    r.bone('blade', (-8, 10, 0), 'handR')
    r.box('blade', iron, -8, 7.5, 0, 1, 5, 1)
    r.box('blade', gold, -8, 6.5, 0, 1, 1, 7, deco={'left': lambda F: F.px(F.w // 2, 0, mag)})
    for q in (-1, 1): r.box('blade', horn, -8, 5.5, q * 4, 1, 2, 1)

    def molten_edge(F):
        for j in range(F.h):
            F.px(0, j, (plate, 1)); F.px(F.w - 1, j, (plate, -1))
            if j % 4 == 1: F.px(1, j, (plate, 0)); F.px(F.w - 2, j, (plate, 0))
    r.box('blade', molten, -8, -16, 0, 1, 22, 5, deco={'left': molten_edge, 'right': molten_edge})
    r.box('blade', molten, -8, -18, 0, 1, 2, 3)
    r.bone('head', (0, 28, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (iron, 0))
        F.rect(0, 0, F.w, 1, gold)
        F.px(1, 2, (mag, 2)); F.px(2, 2, mag); F.px(4, 2, mag); F.px(5, 2, (mag, 2))
        F.px(3, 2, -1); F.px(3, 3, -1.2)
        F.px(0, 3, -1); F.px(F.w - 1, 3, -1)
        F.rect(1, 5, 5, 1, (plate, -1)); F.px(2, 5, 'f0e6d8'); F.px(4, 5, 'f0e6d8')
        for j in range(2, F.h): F.px(0, j, (iron, 0)); F.px(F.w - 1, j, (iron, -1))
    r.box('head', ash, 0, 28, 0, 7, 7, 7, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, F.h, (iron, 0)), 'right': lambda F: F.rect(0, 0, F.w, F.h, (iron, -1)),
                                                   'back': lambda F: F.rect(0, 0, F.w, F.h, (iron, -1))})
    r.box('head', gold, 0, 35, 0, 8, 1, 8)
    for s in (-1, 1):
        for q, (x, y, h) in enumerate([(3.5, 36, 3), (4.5, 38, 3), (5.5, 40, 2)]):
            r.box('head', horn, s * x, y, -1 + q * .5, 1 + (q == 0), h, 1 + (q == 0))
        r.box('head', mag, s * 5.5, 42, 0, 1, 1, 1)
        r.box('head', horn, s * 1.8, 36, -2.5, 1, 3, 1)
        r.box('head', mag, s * 1.8, 39, -2.5, 1, 1, 1)
    r.box('head', horn, 0, 36, -3, 1, 4, 1)
    r.box('head', mag, 0, 40, -3, 1, 1, 1)
    B = r.base
    B['armR'] = (-8, 0, -6); B['foreR'] = (-54, 0, 0); B['handR'] = (-4, 0, 0)
    B['armL'] = (-6, 0, 10); B['foreL'] = (-16, 0, 0)
    for s, k in ((-1, 'R'), (1, 'L')): B['cape' + k] = mirror(s, (6, 0, 5)); B['cape' + k + '2'] = mirror(s, (4, 0, 2))
    r.clip('idle', 3, [(0, {}), (.5, merge({'chest': (-3, 0, 0), 'head': (2, 6, 0), 'blade': (4, 0, 0)}, sides('cape', (4, 0, 3)))), (1, {})], True)
    st = lambda a: merge({'legL': (-a, 0, 0), 'legR': (a, 0, 0), 'armL': (a * .4, 0, 0), 'chest': (0, a / 6, 0), 'tassetL': (max(0, a) * .6, 0, 0),
                          'tassetR': (max(0, -a) * .6, 0, 0)}, sides('cape', (abs(a) / 2 + 8, 0, 0)))
    r.clip('walk', 1.2, [(0, st(26)), (.25, merge(st(0), {'shinL': (25, 0, 0)})), (.5, st(-26)), (.75, merge(st(0), {'shinR': (25, 0, 0)})), (1, st(26))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-150, 0, 10), 'foreR': (40, 0, 0), 'chest': (-8, -25, 0)}),
                          (.6, {'armR': (-40, 0, -10), 'foreR': (40, 0, 0), 'chest': (12, 25, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, merge({'chest': (25, 0, 0), 'head': (30, 0, 0)}, sides('cape', (-20, -40, 0)))), (.5, {'chest': (-10, 0, 0), 'head': (-20, 0, 0)}), (1, {})])
    sky = merge({'armR': (-172, 0, 10), 'foreR': (48, 0, 0), 'handR': (-170, 0, 0), 'armL': (-160, 0, 20), 'foreL': (16, 0, 0), 'chest': (-14, 0, 0),
                 'head': (-25, 0, 0)}, sides('cape', (-10, 0, 30)))
    plunge = merge({'armR': (-60, 0, -10), 'foreR': (20, 0, 0), 'handR': (-40, 0, 0), 'armL': (-50, 0, -20), 'chest': (34, 0, 0), 'head': (-28, 0, 0),
                    'legR': (-25, 0, 0), 'legL': (20, 0, 0)}, sides('cape', (-35, 0, 25)))
    r.attack('rain', [(0, {}), (.2, shake(sky, 25)), (.48, sky), (.55, shake(sky, -5)), (.64, plunge), (.82, plunge), (1, {})])
    crouch = merge({'chest': (25, 0, 0), 'head': (-25, 0, 0), 'legL': (-40, 0, 0), 'legR': (-40, 0, 0), 'shinL': (55, 0, 0), 'shinR': (55, 0, 0),
                    'armR': (30, 0, -20), 'armL': (30, 0, 20)}, sides('cape', (-15, 0, 10)))
    jump = merge({'chest': (-18, 0, 0), 'head': (-5, 0, 0), 'armR': (-175, 0, 0), 'foreR': (48, 0, 0), 'handR': (-150, 0, 0), 'armL': (-170, 0, -10),
                  'legL': (20, 0, 0), 'legR': (35, 0, 0), 'shinL': (30, 0, 0), 'shinR': (45, 0, 0)}, sides('cape', (50, 0, 10)))
    crash = merge({'chest': (38, 0, 0), 'head': (-30, 0, 0), 'armR': (-55, 0, 0), 'foreR': (20, 0, 0), 'handR': (-50, 0, 0), 'armL': (-45, 0, -15),
                   'legL': (-35, 0, 0), 'shinL': (40, 0, 0)}, sides('cape', (-30, 0, 20)))
    r.attack('leap', [(0, {}), (.2, shake(crouch, 8)), (.45, crouch), (.58, jump), (.72, crash), (.86, crash), (1, {})])
    aim = {'armL': (-85, 0, -8), 'foreL': (16, 0, 0), 'handL': (-20, 0, 0), 'chest': (0, 28, 0), 'head': (0, -22, 0), 'armR': (20, 0, -15)}
    pulse = merge(aim, {'armL': (-15, 0, 0), 'chest': (-6, 0, 0), 'handL': (-25, 0, 0)})
    r.attack('volley', [(0, {}), (.2, shake(aim, 25)), (.45, aim), (.52, pulse), (.58, aim), (.64, pulse), (.7, aim), (.76, pulse), (.84, aim), (1, {})])
    over = merge({'armR': (-172, 0, -12), 'foreR': (48, 0, 0), 'handR': (-160, 0, 0), 'armL': (-165, 0, -25), 'foreL': (16, 0, 0), 'chest': (-18, 0, 0),
                  'head': (-12, 0, 0)}, sides('cape', (-10, 0, 25)))
    smash = merge({'armR': (-60, 0, -5), 'foreR': (25, 0, 0), 'handR': (-45, 0, 0), 'armL': (-55, 0, -25), 'chest': (36, 0, 0), 'head': (-28, 0, 0),
                   'legR': (-30, 0, 0), 'legL': (25, 0, 0)}, sides('cape', (-30, 0, 30)))
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.78, smash), (1, {})])
    plant = merge({'armR': (-30, 0, 0), 'foreR': (0, 0, 0), 'handR': (-10, 0, 0), 'chest': (12, 0, 0), 'head': (10, 0, 0), 'armL': (-40, 0, -20)},
                  sides('cape', (0, 0, 10)))
    roar = merge({'armR': (-30, 0, 0), 'handR': (-10, 0, 0), 'armL': (-170, 0, 15), 'foreL': (16, 0, 0), 'chest': (-16, 0, 0), 'head': (-35, 0, 0)},
                 sides('cape', (-25, 0, 45)), {'capeL2': (0, 0, 20), 'capeR2': (0, 0, -20)})
    r.attack('summon', [(0, {}), (.2, shake(plant, 10)), (.45, plant), (.6, roar), (.82, roar), (1, {})])
    brace = merge({'chest': (10, -35, 0), 'head': (-8, 30, 0), 'armR': (35, 0, -30), 'armL': (-60, 0, -40), 'legL': (-20, 0, 0)}, sides('cape', (-10, 0, 8)))
    charge = merge({'chest': (38, 20, 0), 'head': (-34, -15, 0), 'armR': (-100, 0, 30), 'foreR': (30, 0, 0), 'armL': (40, 0, 30), 'legL': (-45, 0, 0),
                    'legR': (35, 0, 0)}, sides('cape', (60, 0, 10)))
    r.attack('dash', [(0, {}), (.25, shake(brace, 6)), (.42, brace), (.55, charge), (.82, charge), (1, {})])
    return r


# ---------------------------------------------------------------- 9. Nyx, Shepherd of the Void

def nyx():
    r = Rig('boss_nyx', 909)
    stone = Mat('stone', 'e6e2ae', 'skin')
    stoned = Mat('stoned', 'a8a47a', 'bone', ring=3)
    shroud = Mat('shroud', '1e1630', 'stars')
    hood = Mat('hood', '22193a', 'cloth')
    void = Mat('void', '0c0814', 'void')
    violet = Mat('violet', '9b7bff', 'glow')
    magenta = Mat('magenta', 'e040c8', 'glow')
    chorus = Mat('chorus', '8e5ea8', 'bone', ring=2)
    obsid = Mat('obsid', '2c2240', 'metal')
    tend = Mat('tend', '2a1f40', 'fur')
    r.bone('body', (0, 18, 0))
    r.box('body', stoned, 0, 13, .5, 5, 5, 4)
    r.box('body', shroud, 0, 14, .5, 8, 4, 6)
    # trailing tendrils, three segments each, fanned around the waist
    for q, (x, z) in enumerate([(-3, -1), (3, -1), (0, -1.5), (-2.5, 2.5), (2.5, 2.5)]):
        a, b, c = 'tendril%d' % q, 'tendril%da' % q, 'tendril%db' % q
        r.bone(a, (x, 15, z), 'body')
        r.box(a, tend, x, 9, z, 2, 6, 2)
        r.bone(b, (x, 9.5, z), a)
        r.box(b, tend, x, 4, z, 2, 6, 2)
        r.box(b, violet, x, 6, z - 1.1, 1, 1, 1) if q < 3 else None
        r.bone(c, (x, 4.5, z), b)
        r.box(c, tend, x, 0, z, 1, 5, 1)
    for n, piv, bx in [('shroudF', (0, 18, -3), (0, 6, -3.2, 8, 12, 1)), ('shroudB', (0, 18, 3.8), (0, 3, 4, 9, 15, 1))]:
        r.bone(n, piv, 'body')
        r.box(n, shroud, *bx)
    r.bone('chest', (0, 18, 0), 'body')

    def torso(F):
        c = F.w // 2
        for j in range(1, F.h - 1, 2): F.px(c - 2, j, -1.5); F.px(c + 1, j, -1.5)
        F.rect(c - 1, 3, 2, 2, magenta)
    r.box('chest', stone, 0, 18, .5, 6, 8, 4, deco={'front': torso})
    r.box('chest', shroud, 0, 22, 1, 11, 5, 6)
    r.box('chest', shroud, 0, 26, 1.5, 9, 2, 5)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('chest', shroud, s * 4.2, 17, -1.6, 3, 6, 1)
        r.bone('arm' + k, (s * 5, 25, .5), 'chest')
        r.box('arm' + k, stoned, s * 5.5, 17, .5, 2, 8, 2)
        r.box('arm' + k, shroud, s * 5.8, 18, .5, 4, 7, 4)
        r.bone('fore' + k, (s * 5.5, 17.5, .5), 'arm' + k)
        r.box('fore' + k, stoned, s * 5.5, 10, .5, 2, 8, 2)
        r.bone('hand' + k, (s * 5.5, 10.5, .5), 'fore' + k)
        r.box('hand' + k, stone, s * 5.5, 8.5, .5, 2, 2, 2)
        for dx in (-.5, .5): r.box('hand' + k, stone, s * 5.5 + dx, 5.5, .5, 1, 3, 1)
    # shepherd's staff with a caged floating eye
    r.bone('staff', (-5.5, 9.5, .5), 'handR')
    r.box('staff', obsid, -5.5, -2, -1.5, 1, 24, 1)
    r.box('staff', obsid, -5.5, 22, -1.5, 3, 1, 1)
    for s in (-1, 1): r.box('staff', obsid, -5.5 + s * 2, 22, -1.5, 1, 5, 1)
    r.box('staff', obsid, -5.5, 27, -1.5, 5, 1, 1)
    r.bone('lantern', (-5.5, 24.5, -1.5), 'staff')

    def lens(F):
        F.rect(0, 0, F.w, F.h, stone)
        F.px(0, 0, (stone, -1)); F.px(F.w - 1, F.h - 1, (stone, -2))
        F.px(F.w // 2, F.h // 2, magenta); F.px(F.w // 2 - 1, F.h // 2, (magenta, -2))
    r.box('lantern', stone, -5.5, 23.5, -1.5, 2, 2, 2, deco={'front': lens, 'back': lens, 'left': lens, 'right': lens})
    r.box('staff', violet, -5.5, -3, -1.5, 1, 1, 1)
    r.bone('head', (0, 27, .5), 'chest')

    def hood_front(F):
        F.rect(1, 1, F.w - 2, F.h - 1, void)
        F.rect(F.w // 2 - 1, 3, 2, 2, magenta)
        F.px(F.w // 2 - 1, 3, (magenta, 2))
        F.px(F.w // 2 - 2, 3, (violet, -1)); F.px(F.w // 2 + 1, 4, (violet, -1))
    r.box('head', hood, 0, 27, .5, 7, 8, 7, deco={'front': hood_front})
    r.box('head', hood, 0, 35, 1.5, 5, 2, 5)
    r.box('head', hood, 0, 37, 3, 3, 2, 3)
    r.box('head', hood, 0, 38.5, 5, 1, 2, 2)
    # two rings of orbiting shards: a level one around the chest, a tilted one around the head
    r.bone('orbit', (0, 22, .5), 'body')
    for q in range(6):
        a = math.radians(q * 60)
        m = [chorus, violet, chorus, magenta, chorus, violet][q]
        r.box('orbit', m, round(10 * math.cos(a) * 2) / 2, 21 + (q % 2), round(10 * math.sin(a) * 2) / 2 + .5, 2 if m is chorus else 1, 2 if m is chorus else 1, 2 if m is chorus else 1)
    r.bone('tilt', (0, 31, .5), 'chest')
    r.bone('orbit2', (0, 31, .5), 'tilt')
    for q in range(4):
        a = math.radians(q * 90 + 45)
        r.box('orbit2', stoned if q % 2 else magenta, round(7 * math.cos(a) * 2) / 2, 30.5, round(7 * math.sin(a) * 2) / 2 + .5, 1, 1, 1)
    B = r.base
    B['tilt'] = (20, 0, 14); B['head'] = (8, 0, 0)
    B['armR'] = (-8, 0, -8); B['foreR'] = (-40, 0, 0); B['staff'] = (40, 0, 0)
    B['armL'] = (-10, 0, 14); B['foreL'] = (-30, 0, 0); B['handL'] = (-10, 0, 0)
    for q in range(5):
        side = (-1, 1, 0, -1, 1)[q]
        B['tendril%d' % q] = (12 if q > 2 else -10, 0, -side * 10)
    sway = lambda a: {('tendril%d%s' % (q, t)): ((a if (q + len(t)) % 2 else -a) * (1 + len(t) * .5), 0, 0) for q in range(5) for t in ('', 'a', 'b')}
    r.clip('idle', 4, [(0, merge(sway(6), {'orbit': (0, 0, 0), 'orbit2': (0, 0, 0)})),
                       (.25, merge(sway(0), {'orbit': (0, 90, 0), 'orbit2': (0, -90, 0), 'lantern': (0, 0, 10), 'chest': (2, 0, 0)})),
                       (.5, merge(sway(-6), {'orbit': (0, 180, 0), 'orbit2': (0, -180, 0), 'head': (0, 8, 0)})),
                       (.75, merge(sway(0), {'orbit': (0, 270, 0), 'orbit2': (0, -270, 0), 'lantern': (0, 0, -10), 'chest': (2, 0, 0)})),
                       (1, merge(sway(6), {'orbit': (0, 360, 0), 'orbit2': (0, -360, 0)}))], True)
    trail = lambda a: {('tendril%d%s' % (q, t)): (a * (1 + len(t) * .3), 0, 0) for q in range(5) for t in ('', 'a', 'b')}
    r.clip('walk', 1, [(0, merge(trail(18), {'body': (10, 0, 0), 'shroudF': (10, 0, 0), 'shroudB': (14, 0, 0)})),
                       (.5, merge(trail(28), {'body': (12, 0, 0), 'shroudF': (16, 0, 0), 'shroudB': (22, 0, 0)})),
                       (1, merge(trail(18), {'body': (10, 0, 0), 'shroudF': (10, 0, 0), 'shroudB': (14, 0, 0)}))], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-140, 0, 10), 'foreR': (40, 0, 0), 'chest': (-8, -20, 0)}),
                          (.6, {'armR': (-40, 0, -10), 'foreR': (30, 0, 0), 'chest': (12, 25, 0)}), (1, {})])
    r.clip('awaken', .7, [(0, merge({'chest': (30, 0, 0), 'head': (25, 0, 0)}, trail(-30))), (.5, merge({'chest': (-10, 0, 0)}, trail(20))), (1, {})])
    gather = merge({'armR': (-150, 0, 10), 'foreR': (40, 0, 0), 'staff': (-40, 0, 0), 'armL': (-60, 0, 30), 'chest': (-12, 0, 0), 'head': (-18, 0, 0),
                    'orbit': (0, 120, 0)}, trail(-10))
    point = merge({'armR': (-90, 0, 0), 'foreR': (40, 0, 0), 'staff': (50, 0, 0), 'armL': (20, 0, 20), 'chest': (14, 0, 0), 'head': (-10, 0, 0),
                   'orbit': (0, 240, 0)}, trail(20))
    r.attack('cast', [(0, {}), (.2, shake(gather, 25)), (.45, gather), (.5, shake(gather, -5)), (.6, point), (.76, point), (1, {})])
    draw = merge({'body': (-14, 0, 0), 'armL': (30, 0, 30), 'armR': (25, 0, -10), 'head': (10, 0, 0)}, trail(-25))
    streak = merge({'body': (50, 0, 0), 'head': (-40, 0, 0), 'armL': (60, 0, 15), 'armR': (60, 0, -15), 'shroudB': (40, 0, 0), 'shroudF': (30, 0, 0),
                    'orbit': (0, 180, 0)}, trail(50))
    r.attack('dash', [(0, {}), (.25, shake(draw, 6)), (.45, draw), (.55, streak), (.85, streak), (1, {})])
    over = merge({'armR': (-172, 0, -10), 'foreR': (40, 0, 0), 'staff': (-40, 0, 0), 'armL': (-160, 0, -15), 'chest': (-18, 0, 0), 'head': (-10, 0, 0)}, trail(-15))
    smash = merge({'armR': (-70, 0, 0), 'foreR': (20, 0, 0), 'staff': (40, 0, 0), 'armL': (-40, 0, -10), 'body': (20, 0, 0), 'chest': (22, 0, 0),
                   'head': (-28, 0, 0), 'orbit': (0, 0, 0), 'tilt': (-30, 0, 0)}, trail(30))
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.78, smash), (1, {})])
    reach = merge({'armL': (-95, 0, -10), 'foreL': (30, 0, 0), 'handL': (-30, 0, 0), 'chest': (8, -18, 0), 'head': (6, 10, 0), 'shroudF': (-25, 0, 0)}, trail(-12))
    pull = merge({'armL': (-45, 0, 20), 'foreL': (-60, 0, 0), 'handL': (-10, 0, 0), 'chest': (-14, 10, 0), 'head': (-20, 0, 0), 'orbit': (0, -180, 0)}, trail(15))
    r.attack('drain', [(0, {}), (.2, shake(reach, -20)), (.42, reach), (.5, shake(reach, 6)), (.6, pull), (.8, pull), (1, {})])
    up = merge({'armR': (-170, 0, 18), 'foreR': (40, 0, 0), 'staff': (-40, 0, 0), 'armL': (-160, 0, 25), 'chest': (-14, 0, 0), 'head': (-30, 0, 0),
                'orbit': (0, 180, 0), 'tilt': (-20, 0, 0)}, trail(-20))
    fan = merge({'armR': (-70, 0, -40), 'foreR': (40, 0, 0), 'armL': (-40, 0, 70), 'chest': (10, 0, 0), 'head': (6, 0, 0), 'orbit': (0, 360, 0)}, trail(25))
    r.attack('rain', [(0, {}), (.2, shake(up, 25)), (.45, up), (.55, shake(up, -5)), (.64, fan), (.82, fan), (1, {})])
    curl = merge({'body': (20, 0, 0), 'chest': (20, 0, 0), 'head': (25, 0, 0), 'armL': (-70, 0, -40), 'foreL': (-50, 0, 0), 'armR': (-60, 0, 25),
                  'shroudF': (-30, 0, 0), 'tilt': (40, 0, 0), 'orbit': (0, -90, 0)}, trail(-45))
    burst = merge({'chest': (-24, 0, 0), 'head': (-30, 0, 0), 'armL': (-30, 0, 95), 'armR': (-30, 0, -95), 'foreR': (40, 0, 0), 'shroudF': (35, 0, 0),
                   'shroudB': (-25, 0, 0), 'tilt': (-25, 0, 0), 'orbit': (0, 270, 0)}, trail(40))
    r.attack('eclipse', [(0, {}), (.2, shake(curl, 10)), (.45, curl), (.55, shake(curl, 4)), (.64, burst), (.85, burst), (1, {})])
    return r


# ---------------------------------------------------------------- 10. Jarl Bjarnulf, Elder of Bjornheim

def bjarnulf():
    """The bear-jarl: a colossal armoured bear-man in a bear-pelt mantle and a bronze breastplate with a woad-blue rune knot,
    swinging a bearded greataxe, a round shield and a war horn at his back."""
    r = Rig('boss_bjarnulf', 909)
    fur = Mat('fur', '4a3524', 'fur')
    furd = Mat('furd', '2a1d15', 'fur')
    furl = Mat('furl', '7a5a3c', 'fur')
    mantle = Mat('mantle', '33241a', 'fur', shag=True)
    bronze = Mat('bronze', 'b27a34', 'gold')
    bronzed = Mat('bronzed', '7a4f24', 'metal')
    steel = Mat('steel', '9aa0ab', 'metal')
    oak = Mat('oak', '5a3b22', 'wood')
    woad = Mat('woad', '2f6bb8', 'cloth')
    woadw = Mat('woadw', '2f6bb8', 'wood')
    leather = Mat('strap', '4a3428', 'leather')
    bone = Mat('bone', 'd8ccac', 'bone', ring=3)
    claw = Mat('claw', 'e8e0cc', 'bone', ring=2)
    nose = Mat('nose', '171210', 'plain')
    rune = Mat('rune', '3f7fd0', 'glow')
    amber = Mat('amber', 'ffa94a', 'glow')
    O = lit('9fd0ff')

    def knot(F, c=None):
        """Othala rune knot, 7x6, centred."""
        rows = ['...x...', '..x.x..', '.x...x.', '..x.x..', '.x.x.x.', 'x.....x']
        ox, oy = (F.w - 7) // 2, (F.h - 6) // 2
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == 'x': F.px(ox + i, oy + j, c or rune)

    def rune_line(F, y, step=3, c=None):
        for i in range(1, F.w - 1, step): F.px(i, y, c or rune)

    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 6, 16, 0))
        r.box('leg' + k, fur, s * 6, 8.5, 0, 8, 8, 8)
        r.bone('shin' + k, (s * 6, 9.5, 1), 'leg' + k)
        r.box('shin' + k, furd, s * 6, 3, 1, 7, 7, 7)
        r.box('shin' + k, bronzed, s * 6, 3.5, -2.8, 5, 5, 1, deco={'front': lambda F: F.px(F.w // 2, 1, rune)})
        r.box('shin' + k, leather, s * 6, 8, 1, 8, 2, 8)
        r.bone('foot' + k, (s * 6, 3, 2), 'shin' + k)
        r.box('foot' + k, leather, s * 6, 0, -.5, 7, 3, 10)
        r.box('foot' + k, bronzed, s * 6, 0, -5.5, 5, 2, 1)
        for dx in (-2, 0, 2): r.box('foot' + k, claw, s * 6 + dx, 0, -6.5, 1, 1, 1)
    r.bone('body', (0, 17, 0))
    r.box('body', furd, 0, 12, 0, 14, 5, 9)
    r.box('body', leather, 0, 15, 0, 15, 2, 10, deco={'front': lambda F: rune_line(F, 1, 3)})
    r.box('body', bronze, 0, 13.5, -5.4, 5, 3, 1, deco={'front': lambda F: (F.px(2, 0, rune), F.px(2, 1, rune), F.px(1, 1, rune), F.px(3, 1, rune), F.px(2, 2, rune))})
    for dx in (-5.5, 5.5): r.box('body', bronzed, dx, 14.5, -5.2, 2, 2, 1)
    r.bone('tassetF', (0, 15, -5), 'body')
    r.box('tassetF', woad, 0, 7, -5.8, 7, 8, 1, deco={'front': lambda F: (F.rect(0, F.h - 2, F.w, 2, (bronze, 0)), F.px(F.w // 2, 2, rune), F.px(F.w // 2, 3, rune), F.px(F.w // 2 - 1, 3, rune), F.px(F.w // 2 + 1, 3, rune))})
    r.bone('tassetB', (0, 15, 5), 'body')
    r.box('tassetB', woad, 0, 7, 5.3, 8, 8, 1, deco={'back': lambda F: F.rect(0, F.h - 2, F.w, 2, (bronze, 0))})
    r.bone('horn', (8, 15.5, 3), 'body')
    for q, (x, y, z, w, h, d, m) in enumerate([(8.5, 13.5, 3, 4, 3, 4, bronze), (9, 11, 3.5, 4, 3, 4, bone), (9.5, 9, 3, 3, 3, 4, bone), (10, 7.3, 1.5, 3, 2, 4, bone),
                                               (10, 6.3, -.5, 2, 2, 3, bronze)]):
        r.box('horn', m, x, y, z, w, h, d)

    r.bone('chest', (0, 18, 0), 'body')

    def plate(F):
        for i in range(F.w): F.px(i, 0, (bronze, 1.2))
        knot(F)
    r.box('chest', fur, 0, 17, 0, 17, 11, 11)
    r.box('chest', bronze, 0, 18.5, -6.2, 14, 8, 2, deco={'front': plate})
    r.box('chest', bronzed, 0, 17.5, -6, 15, 2, 2)
    r.box('chest', bronze, 0, 25.5, -5.8, 16, 2, 1)
    # pelt mantle and the bear's hump, a shield strapped over the back
    r.box('chest', mantle, 0, 26, 1, 25, 4, 14)
    r.box('chest', mantle, 0, 29.5, 2.5, 15, 4, 10)
    r.box('chest', furd, 0, 24, 3.5, 4, 2, 8)
    for s in (-1, 1):
        r.box('chest', bronze, s * 11.5, 28, -.5, 8, 2, 10, deco={'top': lambda F: F.rect(F.w // 2 - 1, 1, 2, F.h - 2, rune)})
        r.box('chest', bronzed, s * 11.5, 26.2, -.5, 9, 2, 11)
        r.box('chest', bone, s * 10.5, 30, -.5, 2, 2, 2)
    r.bone('shield', (0, 22, 6), 'chest')
    r.box('shield', bronze, 0, 17, 7.5, 12, 8, 1)
    r.box('shield', bronze, 0, 15, 7.5, 8, 12, 1)
    r.box('shield', bronze, 0, 16, 7.5, 10, 10, 1)
    r.box('shield', woadw, 0, 18, 8.5, 10, 6, 1)
    r.box('shield', woadw, 0, 16.5, 8.5, 6, 9, 1, deco={'back': lambda F: F.px(F.w // 2, F.h // 2, (bronze, 0))})
    r.box('shield', oak, 0, 17, 8.5, 8, 8, 1, deco={'back': lambda F: (F.rect(0, 0, F.w, F.h, (woadw, 0)), knot(F, O))})
    r.box('shield', bronze, 0, 19, 9.5, 4, 4, 2)
    for q in range(2):
        for s in (-1, 1): r.box('shield', bronzed, s * 4.5, 24 - q * 9.5, 8.6, 1, 1, 1) if False else None
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('cape' + k, (s * 8.5, 28, 7), 'chest')
        r.box('cape' + k, mantle, s * 9.5, 15, 7.3, 7, 13, 2)
        r.bone('cape' + k + '2', (s * 9.5, 15, 7.3), 'cape' + k)
        r.box('cape' + k + '2', mantle, s * 9.8, 5, 7.3, 8, 10, 2)

    r.bone('head', (0, 27, -4), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.5))
        F.px(1, 2, (furd, -1)); F.px(F.w - 2, 2, (furd, -1))
    r.box('head', fur, 0, 25.5, -6.5, 11, 8, 10, deco={'front': face})
    for s in (-1, 1):
        r.box('head', furl, s * 6.4, 25, -4.5, 2, 5, 5)
        r.box('head', furd, s * 4.8, 33.5, -3, 3, 3, 2)
        r.box('head', furl, s * 4.8, 34.5, -4.1, 2, 2, 1)
        r.box('head', amber, s * 4, 29.5, -11.5, 2, 1, 1)
    r.box('head', furl, 0, 26, -13.5, 7, 4, 6, deco={'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, (furd, -.5)), [F.px(i, F.h - 1, 'efe8d8') for i in (1, F.w - 2)])})
    r.box('head', nose, 0, 28.5, -16.6, 3, 2, 1)
    # bronze half-helm with a bone crest, brow plate and nasal bar
    r.box('head', bronze, 0, 32.2, -6.5, 12, 3, 11, deco={'front': lambda F: (F.px(F.w // 2, 1, rune), F.px(F.w // 2, 2, rune), F.px(F.w // 2 - 1, 1, rune), F.px(F.w // 2 + 1, 1, rune))})
    r.box('head', bronzed, 0, 31, -11.8, 12, 1, 1)
    r.box('head', bronze, 0, 29, -12.4, 1, 4, 1)
    r.box('head', bronze, 0, 30.5, -14.4, 1, 1, 5)
    r.box('head', bone, 0, 35.2, -6, 2, 2, 9)
    for s in (-1, 1): r.box('head', bone, s * 4.5, 33, -11.6, 1, 1, 1)
    r.bone('jaw', (0, 26.5, -10), 'head')

    def mouth(F):
        F.rect(0, 0, F.w, F.h, '5a1a1a')
        for i in (0, F.w - 1): F.px(i, F.h - 1, 'efe8d8')
    r.box('jaw', furd, 0, 24.3, -13, 5, 2, 6, deco={'top': mouth})
    for s in (-1, 1):
        r.box('jaw', bronze, s * 2.2, 26.3, -15, 1, 3, 1)
        r.box('jaw', bronzed, s * 2.2, 25.3, -15, 1, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 11.5, 26.5, 0), 'chest')
        r.box('arm' + k, fur, s * 12, 19, 0, 8, 8, 8)
        r.box('arm' + k, bronze, s * 12, 20.5, 0, 9, 1, 9, deco={'top': lambda F: None})
        r.bone('fore' + k, (s * 12, 19.5, 0), 'arm' + k)
        r.box('fore' + k, furd, s * 12, 11.5, 0, 7, 8, 7)
        r.box('fore' + k, bronze, s * 12, 12.5, 0, 8, 4, 8, deco={'front': lambda F: (F.px(F.w // 2, 1, rune), F.px(F.w // 2, 2, rune))})
        r.bone('hand' + k, (s * 12, 12, 0), 'fore' + k)
        r.box('hand' + k, furd, s * 12, 8.5, -.5, 7, 4, 7)
        for dx in (-2.2, -.7, .7, 2.2): r.box('hand' + k, claw, s * 12 + dx, 6.2, -3.8, 1, 3, 1)
    # the greataxe: oak haft with a bronze collar and butt, a broad bearded blade and a back spike
    r.bone('axe', (-12, 11, 0), 'handR')
    r.box('axe', oak, -12, 0, 0, 2, 34, 2)
    r.box('axe', bronze, -12, -1, 0, 3, 2, 3)
    r.box('axe', bronze, -12, 19, 0, 3, 3, 3)

    def blade(F):
        rune_line(F, 3, 2)
        F.px(F.w // 2 - 1, F.h // 2, rune); F.px(F.w // 2, F.h // 2 + 1, rune)
    r.box('axe', steel, -12, 21, -5, 2, 13, 10, deco={'left': blade, 'right': blade})
    r.box('axe', steel, -12, 15, -9, 2, 7, 5)
    r.box('axe', steel, -12, 11, -8, 2, 5, 3)
    r.box('axe', steel, -12, 25, 4.5, 2, 5, 4)
    r.box('axe', bronze, -12, 34, 0, 2, 3, 2)
    r.box('axe', claw, -12, 19, -10.5, 2, 12, 1)
    B = r.base
    BC, BA, BF = 12, -14, -52      # base chest, right arm and forearm pitch; the hand is solved so the haft keeps a chosen angle

    def hold(pose, net):
        """Add the right-hand pitch that gives the axe haft a world pitch of net degrees (positive: head forward) for this pose."""
        tot = BC + pose.get('chest', (0, 0, 0))[0] + BA + pose.get('armR', (0, 0, 0))[0] + BF + pose.get('foreR', (0, 0, 0))[0]
        out = dict(pose)
        h = out.get('handR', (0, 0, 0))
        out['handR'] = (net - tot - B['handR'][0] + h[0] * 0, h[1], h[2])
        return out
    B['chest'] = (BC, 0, 0); B['head'] = (-12, 0, 0)
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-12, 0, 14)); B['fore' + k] = (-22, 0, 0); B['hand' + k] = (4, 0, 0)
        B['cape' + k] = mirror(s, (10, 0, 3)); B['cape' + k + '2'] = mirror(s, (6, 0, 1))
        B['leg' + k] = mirror(s, (0, 0, 3))
    B['armR'] = (BA, 0, -10); B['foreR'] = (BF, 0, 0); B['handR'] = (14 - BC - BA - BF, 0, 0)
    r.clip('idle', 2.6, [(0, {}), (.5, merge({'chest': (3, 0, 0), 'jaw': (6, 0, 0), 'head': (-3, 7, 0), 'axe': (0, 0, 3), 'horn': (0, 0, 6)}, sides('arm', (3, 0, 2)))), (1, {})], True)
    st = lambda a: merge({'legL': (-a, 0, 0), 'legR': (a, 0, 0), 'armL': (a * .7, 0, 0), 'armR': (-a * .25, 0, 0), 'chest': (0, a / 4, a / 10),
                          'body': (0, -a / 5, 0), 'head': (0, -a / 6, 0), 'horn': (a / 2, 0, 0)})
    r.clip('walk', 1.1, [(0, st(26)), (.25, merge({'shinL': (26, 0, 0)}, st(0))), (.5, st(-26)), (.75, merge({'shinR': (26, 0, 0)}, st(0))), (1, st(26))], True)
    wind = hold({'armR': (-120, 0, -18), 'foreR': (-10, 0, 0), 'chest': (-14, -30, 0), 'jaw': (14, 0, 0)}, -55)
    hit = hold({'armR': (-30, 0, 24), 'foreR': (-10, 0, 0), 'chest': (16, 30, 0), 'jaw': (25, 0, 0)}, 85)
    r.clip('strike', .5, [(0, {}), (.35, wind), (.6, hit), (1, {})])
    r.clip('awaken', .7, [(0, merge({'chest': (34, 0, 0), 'head': (28, 0, 0), 'legL': (-12, 0, 0), 'legR': (-12, 0, 0)}, sides('arm', (-14, 0, -8)))),
                          (.5, merge({'chest': (-20, 0, 0), 'head': (-40, 0, 0), 'jaw': (34, 0, 0)}, sides('arm', (-20, 0, 14)))), (1, {})])
    # cast: the free hand sweeps up and the rune on the breastplate flares
    lift = hold({'armL': (-104, 0, 16), 'foreL': (-18, 0, 0), 'chest': (-12, 0, 0), 'head': (-14, 0, 0), 'armR': (-4, 0, -14), 'foreR': (-14, 0, 0)}, 8)
    r.attack('cast', [(0, {}), (.2, shake(lift, 8)), (.5, lift), (.6, merge(lift, {'armL': (-60, 0, 16), 'chest': (10, 0, 0), 'jaw': (18, 0, 0)})), (.85, {'chest': (6, 0, 0)}), (1, {})])
    # rain: axe thrown to the sky in both fists, then driven down so the volley falls
    sky = merge(hold({'armR': (-150, 0, -4), 'foreR': (-14, 0, 0), 'chest': (-24, 0, 0)}, -12),
                {'armL': (-150, 0, 18), 'foreL': (-12, 0, 0), 'head': (-24, 0, 0), 'jaw': (18, 0, 0)}, sides('cape', (-14, 0, 10)))
    plunge = merge(hold({'armR': (-48, 0, -4), 'foreR': (-14, 0, 0), 'chest': (34, 0, 0)}, 100),
                   {'armL': (-44, 0, 14), 'head': (-26, 0, 0), 'legL': (-22, 0, 0), 'legR': (18, 0, 0)}, sides('cape', (-30, 0, 18)))
    r.attack('rain', [(0, {}), (.2, shake(sky, 20)), (.48, sky), (.55, shake(sky, -5)), (.64, plunge), (.82, plunge), (1, {})])
    # eclipse: guard up behind the shield wall, then burst the arms out
    curl = merge(hold({'armR': (-52, 0, 26), 'foreR': (-62, 0, 0), 'chest': (20, 0, 0)}, 70),
                 {'head': (-20, 0, 0), 'armL': (-62, 0, -26), 'foreL': (-70, 0, 0), 'legL': (-16, 0, 0), 'legR': (-16, 0, 0), 'shinL': (24, 0, 0), 'shinR': (24, 0, 0)})
    burst = merge(hold({'armR': (-30, 0, -70), 'foreR': (-6, 0, 0), 'chest': (-18, 0, 0)}, -10),
                  {'head': (-30, 0, 0), 'jaw': (30, 0, 0), 'armL': (-24, 0, 70), 'foreL': (-6, 0, 0)}, sides('cape', (18, 0, 16)))
    r.attack('eclipse', [(0, {}), (.2, shake(curl, 10)), (.45, curl), (.55, shake(curl, 4)), (.64, burst), (.85, burst), (1, {})])
    # slam: the overhead axe stroke
    over = merge(hold({'armR': (-156, 0, -8), 'foreR': (-16, 0, 0), 'chest': (-26, 0, 0)}, -40),
                 {'armL': (-136, 0, 20), 'foreL': (-30, 0, 0), 'head': (4, 0, 0), 'jaw': (18, 0, 0), 'legL': (-10, 0, 0), 'legR': (10, 0, 0)}, sides('cape', (-12, 0, 8)))
    smash = merge(hold({'armR': (-46, 0, -4), 'foreR': (-20, 0, 0), 'chest': (42, 0, 0)}, 110),
                  {'armL': (-40, 0, 14), 'foreL': (-30, 0, 0), 'head': (-34, 0, 0), 'jaw': (30, 0, 0), 'legL': (-30, 0, 0), 'legR': (22, 0, 0), 'shinL': (20, 0, 0)}, sides('cape', (-32, 0, 22)))
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.78, smash), (1, {})])
    # dash: shoulder down, axe trailing, a bull rush
    brace = merge(hold({'armR': (24, 0, -22), 'foreR': (-30, 0, 0), 'chest': (24, -20, 0)}, -60),
                  {'head': (-20, 14, 0), 'armL': (-50, 0, 30), 'legL': (-26, 0, 0), 'legR': (18, 0, 0), 'shinR': (26, 0, 0)})
    charge = merge(hold({'armR': (40, 0, -26), 'foreR': (-20, 0, 0), 'chest': (44, 14, 0)}, -85),
                   {'head': (-38, -10, 0), 'jaw': (30, 0, 0), 'armL': (-84, 0, 24), 'legL': (-44, 0, 0), 'legR': (36, 0, 0), 'shinL': (30, 0, 0)}, sides('cape', (30, 0, 10)))
    r.attack('dash', [(0, {}), (.25, shake(brace, 6)), (.42, brace), (.55, charge), (.82, charge), (1, {})])
    # drain: both arms clamp forward, head lunges and bites
    reach = merge(hold({'armR': (-80, 0, -14), 'foreR': (-24, 0, 0), 'chest': (14, 0, 0)}, 40),
                  {'head': (-16, 0, 0), 'jaw': (36, 0, 0), 'armL': (-92, 0, 10), 'foreL': (-12, 0, 0), 'legL': (-20, 0, 0)})
    clamp = merge(hold({'armR': (-56, 0, 18), 'foreR': (-70, 0, 0), 'chest': (30, 0, 0)}, 30),
                  {'head': (-22, 0, 0), 'jaw': (-6, 0, 0), 'armL': (-64, 0, -18), 'foreL': (-60, 0, 0), 'legL': (-26, 0, 0)})
    r.attack('drain', [(0, {}), (.2, shake(reach, 8)), (.45, reach), (.55, clamp), (.7, merge(clamp, {'jaw': (30, 0, 0)})), (.85, clamp), (1, {})])
    # summon: the war-axe is raised high, the head thrown back to bellow the horn call
    plant = merge(hold({'armR': (-70, 0, -8), 'foreR': (-24, 0, 0), 'chest': (10, 0, 0)}, 5), {'head': (8, 0, 0), 'armL': (-30, 0, 20), 'legL': (-12, 0, 0), 'legR': (-12, 0, 0)})
    horn_up = merge(hold({'armR': (-160, 0, -14), 'foreR': (-12, 0, 0), 'chest': (-22, 0, 0)}, -6),
                    {'armL': (-120, 0, 24), 'foreL': (-30, 0, 0), 'head': (-44, 0, 0), 'jaw': (40, 0, 0), 'horn': (-30, 0, 0)},
                    sides('cape', (-18, 0, 24)), {'capeL2': (0, 0, 10), 'capeR2': (0, 0, -10)})
    r.attack('summon', [(0, {}), (.2, shake(plant, 10)), (.45, plant), (.6, horn_up), (.7, shake(horn_up, 5, 1)), (.82, horn_up), (1, {})])
    # leap: crouch, tuck the axe, spring and land on the haft
    crouch = merge(hold({'armR': (10, 0, -10), 'chest': (24, 0, 0)}, 25),
                   {'head': (-24, 0, 0), 'legL': (-42, 0, 0), 'legR': (-42, 0, 0), 'shinL': (58, 0, 0), 'shinR': (58, 0, 0), 'footL': (-14, 0, 0), 'footR': (-14, 0, 0), 'armL': (28, 0, 18)},
                   sides('cape', (-12, 0, 6)))
    soar = merge(hold({'armR': (-150, 0, -6), 'foreR': (-18, 0, 0), 'chest': (-16, 0, 0)}, -15),
                 {'head': (-6, 0, 0), 'jaw': (32, 0, 0), 'legL': (20, 0, 0), 'legR': (34, 0, 0), 'shinL': (28, 0, 0), 'shinR': (40, 0, 0), 'armL': (-110, 0, 22)}, sides('cape', (36, 0, 10)))
    land = merge(hold({'armR': (-40, 0, -4), 'foreR': (-22, 0, 0), 'chest': (38, 0, 0)}, 95),
                 {'head': (-30, 0, 0), 'jaw': (22, 0, 0), 'armL': (-48, 0, 18), 'legL': (-34, 0, 0), 'shinL': (40, 0, 0)}, sides('cape', (-30, 0, 20)))
    r.attack('leap', [(0, {}), (.2, shake(crouch, 8)), (.45, crouch), (.58, soar), (.72, land), (.85, land), (1, {})])
    # howl: rears up on his hind legs and roars with arms spread
    rear = merge(hold({'armR': (-48, 0, -62), 'foreR': (-8, 0, 0), 'chest': (-34, 0, 0)}, -5),
                 {'head': (-48, 0, 0), 'jaw': (44, 0, 0), 'legL': (6, 0, 0), 'legR': (6, 0, 0), 'armL': (-34, 0, 62), 'foreL': (-8, 0, 0)}, sides('cape', (-12, 0, 20)))
    r.attack('howl', [(0, {}), (.2, merge({'chest': (14, 0, 0), 'head': (12, 0, 0), 'legL': (-10, 0, 0), 'legR': (-10, 0, 0)}, sides('arm', (10, 0, 10)))), (.45, rear),
                      (.55, shake(rear, 5, 1)), (.65, shake(rear, -5, 1)), (.75, rear), (1, {})])
    # volley: the free hand hurls an axe-rune forward over and over
    aim = merge(hold({'armR': (-46, 0, -22), 'foreR': (-30, 0, 0), 'chest': (0, 26, 0)}, 35),
                {'armL': (-88, 0, 10), 'foreL': (-12, 0, 0), 'handL': (-20, 0, 0), 'head': (0, -18, 0), 'jaw': (14, 0, 0)})
    pulse = merge(aim, {'armL': (-30, 0, 0), 'chest': (-8, 0, 0), 'handL': (-30, 0, 0)})
    r.attack('volley', [(0, {}), (.2, shake(aim, 25)), (.45, aim), (.52, pulse), (.58, aim), (.64, pulse), (.7, aim), (.76, pulse), (.84, aim), (1, {})])
    # towering proportions: long legs, a tall torso, a head carried high and long arms; the axe and shield grow with him
    r.reshape({'leg': (1, 1.85, 1), 'shin': (1, 1.85, 1), 'foot': (1, 1, 1.1), 'body': (1, 1.35, 1), 'tasset': (1, 1.5, 1),
               'horn': (1, 1.2, 1), 'chest': (1.04, 1.5, 1), 'shield': (1.1, 1.45, 1.1), 'cape': (1, 1.8, 1), 'head': (1.08, 1.2, 1.08),
               'jaw': (1.08, 1.2, 1.08), 'arm': (1, 1.65, 1), 'fore': (1, 1.65, 1), 'hand': (1, 1.3, 1), 'axe': (1.1, 1.55, 1.1)})
    return r


# ---------------------------------------------------------------- 11-13. The three Elders of Gehena (Phase 4)
# Baba Rada (Strigoi), Mother Naamah (Lilin) and Steinar Unpaid (Draugr). Three silhouettes, not three palettes: a hunched root-bound
# crone with a sickle and a clay jar; a tall veiled scribe whose sentence turns around her as plates of glyphs and a pen of light; a
# barrow-iron farmer in chains and a yoke with a gavel the size of a fence post.

def elder_clips(r, hunch=0, walk_legs=False, long_sleeves=True):
    """The clips the three share: idle, walk, strike, awaken and the five attack poses. Bone names are common to all three."""
    B = r.base
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-8, 0, 7)); B['fore' + k] = (-22, 0, 0)
    B['chest'] = (hunch, 0, 0); B['head'] = (-hunch * .7 - 2, 0, 0)
    r.clip('idle', 3.4, [(0, {}), (.5, merge({'chest': (-3, 0, 0), 'head': (2, 6, 0)}, sides('arm', (0, 0, 3)))), (1, {})], True)
    if walk_legs:
        r.clip('walk', 1.3, [(0, {'legR': (-24, 0, 0), 'legL': (24, 0, 0), 'shinR': (6, 0, 0), 'shinL': (-30, 0, 0), 'body': (0, 0, 3)}),
                             (.5, {'legR': (24, 0, 0), 'legL': (-24, 0, 0), 'shinR': (-30, 0, 0), 'shinL': (6, 0, 0), 'body': (0, 0, -3)}),
                             (1, {'legR': (-24, 0, 0), 'legL': (24, 0, 0), 'shinR': (6, 0, 0), 'shinL': (-30, 0, 0), 'body': (0, 0, 3)})], True)
    else:
        r.clip('walk', 1.3, [(0, {'skirt1': (5, 0, 0), 'skirt2': (-5, 0, 0), 'body': (0, 0, 3)}), (.5, {'skirt1': (-5, 0, 0), 'skirt2': (5, 0, 0), 'body': (0, 0, -3)}),
                             (1, {'skirt1': (5, 0, 0), 'skirt2': (-5, 0, 0), 'body': (0, 0, 3)})], True)
    r.clip('strike', .5, [(0, {}), (.35, {'armR': (-140, 0, -15), 'chest': (-6, -25, 0)}), (.6, {'armR': (-50, 0, 35), 'handR': (-20, 0, 0), 'chest': (10, 25, 0)}), (1, {})])
    r.clip('awaken', .8, [(0, merge({'chest': (24, 0, 0), 'head': (30, 0, 0)}, sides('arm', (-40, 0, -20)))), (.6, {'chest': (-8, 0, 0), 'head': (-10, 0, 0)}), (1, {})])
    grab = merge({'armR': (-95, 0, -8), 'foreR': (10, 0, 0), 'armL': (-35, 0, -45), 'foreL': (-70, 0, 0), 'chest': (8, 15, 0), 'head': (8, -10, 0)})
    pull = merge({'armR': (-40, 0, -25), 'foreR': (-80, 0, 0), 'armL': (-15, 0, 30), 'chest': (-14, -10, 0), 'head': (-24, 0, 0)})
    r.attack('drain', [(0, {}), (.2, shake(grab, -20)), (.42, grab), (.5, shake(grab, 6)), (.6, pull), (.68, shake(pull, 4)), (.8, pull), (1, {})])
    up = merge(sides('arm', (-165, 0, 25)), sides('fore', (24, 0, 0)), {'head': (-30, 0, 0), 'chest': (-12, 0, 0)})
    down = merge(sides('arm', (-35, 0, 70)), {'head': (10, 0, 0), 'chest': (10, 0, 0)})
    r.attack('rain', [(0, {}), (.2, shake(up, 30)), (.45, up), (.55, shake(up, -5)), (.64, down), (.82, down), (1, {})])
    coil = merge({'chest': (20, 0, 0), 'head': (-14, 0, 0)}, sides('arm', (-40, 0, -30)))
    rush = merge({'chest': (34, 0, 0), 'head': (-30, 0, 0)}, sides('arm', (45, 0, 22)))
    r.attack('dash', [(0, {}), (.25, shake(coil, 6)), (.45, coil), (.55, rush), (.85, rush), (1, {})])
    spread = merge(sides('arm', (-25, 0, 62)), sides('fore', (-40, 0, 0)), {'head': (-12, 0, 0)})
    lift = merge(sides('arm', (-150, 0, 35)), sides('fore', (20, 0, 0)), {'head': (-30, 0, 0), 'chest': (-10, 0, 0)})
    r.attack('summon', [(0, {}), (.2, shake(spread, -20)), (.45, spread), (.5, shake(spread, 5)), (.6, lift), (.8, lift), (1, {})])
    over = merge(sides('arm', (-175, 0, -10)), sides('fore', (10, 0, 0)), {'chest': (-16, 0, 0), 'head': (-10, 0, 0)})
    smash = merge(sides('arm', (-55, 0, 6)), {'chest': (34, 0, 0), 'head': (-30, 0, 0)})
    r.attack('slam', [(0, {}), (.2, shake(over, 25)), (.42, over), (.5, shake(over, -5)), (.6, smash), (.76, smash), (1, {})])
    curl = merge(sides('arm', (-110, 0, 55)), sides('fore', (-30, 0, 0)), {'head': (-20, 0, 0), 'chest': (-8, 0, 0)})
    r.attack('eclipse', [(0, {}), (.25, shake(curl, 8)), (.5, curl), (.6, shake(curl, 3)), (.9, curl), (1, {})])


def rada():
    r = Rig('boss_rada', 1101)
    shawl = Mat('shawl', '3d5a2c', 'tatter', stitch='8a9a5a')
    dress = Mat('dress', '5b4632', 'cloth', stitch='a88a5a')
    apron = Mat('apron', 'b8a888', 'cloth')
    skin = Mat('skin', 'b8a98a', 'skin')
    scarf = Mat('scarf', '2a3a22', 'cloth', stitch='6a8a4a')
    bark = Mat('bark', '4a3626', 'hide')
    wood = Mat('wood', '6b4a2a', 'wood')
    blade = Mat('blade', 'a8b0a0', 'metal')
    clay = Mat('clay', '9a5a38', 'cloth')
    eye = Mat('eye', 'd6ffa0', 'glow')
    r.bone('body', (0, 12, 0))
    r.box('body', dress, 0, 11, 0, 8, 5, 5)
    prev = 'body'
    for k, (y, h, w, d) in enumerate([(5, 6, 10, 7), (0, 5, 12, 9)]):
        n = 'skirt%d' % (k + 1)
        r.bone(n, (0, y + h, 0), prev)
        r.box(n, dress, 0, y, 0, w, h, d, deco={'front': lambda F: [F.px(i, j, apron) for j in range(F.h) for i in range(F.w // 2 - 2, F.w // 2 + 2)]} if k == 0 else None)
        prev = n
    # the hem is root: bark ends and knuckles of root trail on the boards
    for i, x in enumerate((-5, -2, 1, 4)):
        r.box('skirt2', bark, x, -2, 1 + (i % 2) * 2, 2, 3, 2)
    r.bone('chest', (0, 15, 0), 'body')
    r.box('chest', dress, 0, 15, 0, 8, 5, 5)
    r.box('chest', shawl, 0, 19, 0, 11, 3, 7)
    r.box('chest', shawl, 0, 15, 3.5, 11, 5, 1)
    r.box('chest', shawl, 0, 13, 3.5, 9, 2, 1)
    # the roots of her back: four twisted limbs that climb past the shoulder
    for i, (x, y, h) in enumerate(((-4, 15, 9), (-1, 16, 11), (2, 16, 10), (5, 15, 8))):
        r.box('chest', bark, x, y, 3.2 + (i % 2), 2, h, 2)
    r.box('chest', bark, -3, 24, 3.4, 2, 3, 2); r.box('chest', bark, 3, 25, 3.8, 2, 3, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5.5, 20, 0), 'chest')
        r.box('arm' + k, shawl, s * 5.7, 14, 0, 3, 7, 3)
        r.bone('fore' + k, (s * 5.7, 14, 0), 'arm' + k)
        r.box('fore' + k, dress, s * 5.7, 8, 0, 3, 6, 3)
        r.bone('hand' + k, (s * 5.7, 8, 0), 'fore' + k)
        r.box('hand' + k, skin, s * 5.7, 5, 0, 2, 3, 2)
        for dx in (-.5, .5): r.box('hand' + k, skin, s * 5.7 + dx, 2, -.5, 1, 3, 1)
    # the sickle (right) and the jar with a green light in it (left)
    r.box('handR', wood, -5.7, -3, 0, 1, 10, 1)
    r.box('handR', blade, -5.7, 6, -1, 1, 2, 4); r.box('handR', blade, -5.7, 8, -4, 1, 2, 3); r.box('handR', blade, -5.7, 6, -5, 1, 2, 1)
    r.box('handL', clay, 5.7, -2, -2, 5, 5, 5); r.box('handL', eye, 5.7, 3, -1, 3, 1, 3)
    r.bone('head', (0, 22, 0.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, scarf)
        F.px(1, 3, eye); F.px(4, 3, eye); F.px(0, 3, -1); F.px(5, 3, -1)
        F.px(3, 4, -.7); F.px(2, 5, -1.2); F.px(3, 5, -1.2)
    r.box('head', skin, 0, 22, 0.5, 6, 6, 6, deco={'front': face})
    r.box('head', skin, 0, 24, -3, 2, 3, 2)
    r.box('head', scarf, 0, 26, 0.5, 8, 4, 8, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, (scarf, 1))})
    r.box('head', scarf, 0, 21, 3, 8, 7, 2)
    r.box('head', Mat('grey', 'c8c8c0', 'hair'), 0, 21, 3.8, 3, 4, 1)
    elder_clips(r, hunch=16)
    return r


def naamah():
    r = Rig('boss_naamah', 1102)
    robe = Mat('robe', '3a1f56', 'cloth', stitch='d86cc8')
    robed = Mat('robed', '241238', 'cloth')
    veil = Mat('veil', 'b88ad8', 'lace')
    gold = Mat('gold', 'd9b24a', 'gold')
    skin = Mat('skin', 'e6d2d0', 'skin')
    hair = Mat('hair', '120a1c', 'hair')
    glyph = Mat('glyph', 'e8b4ff', 'glow')
    ink = Mat('ink', '16101e', 'plain')
    r.bone('body', (0, 14, 0))
    r.box('body', robed, 0, 13, 0, 6, 3, 4)
    prev = 'body'
    for k, (y, h, w, d) in enumerate([(7, 6, 8, 6), (0, 7, 10, 8)]):
        n = 'skirt%d' % (k + 1)
        r.bone(n, (0, y + h, 0), prev)
        r.box(n, robe, 0, y, 0, w, h, d, deco={'front': lambda F: [F.px(F.w // 2, j, gold) for j in range(F.h)]})
        prev = n
    r.box('skirt2', gold, 0, 0, 0, 10, 1, 8)
    r.bone('chest', (0, 16, 0), 'body')
    r.box('chest', robe, 0, 16, 0, 7, 6, 4, deco={'front': lambda F: [F.px(F.w // 2, j, gold) for j in range(F.h)]})
    r.box('chest', ink, 0, 21, 0, 9, 3, 5)
    # a stole of writing: three lines of glyph-light down the front
    r.box('chest', glyph, -2, 17, -2.3, 1, 5, 1); r.box('chest', glyph, 0, 18, -2.3, 1, 4, 1); r.box('chest', glyph, 2, 17, -2.3, 1, 5, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5, 22, 0), 'chest')
        r.box('arm' + k, robe, s * 5.2, 15, 0, 3, 8, 3)
        r.bone('fore' + k, (s * 5.2, 15, 0), 'arm' + k)
        r.box('fore' + k, robed, s * 5.2, 8, 0, 4, 7, 4)
        r.box('fore' + k, veil, s * 5.2, 7, 0, 5, 3, 5)
        r.bone('hand' + k, (s * 5.2, 8, 0), 'fore' + k)
        r.box('hand' + k, skin, s * 5.2, 5, 0, 2, 3, 2)
        for dx in (-.5, .5): r.box('hand' + k, skin, s * 5.2 + dx, 2, 0, 1, 3, 1)
    # the quill she writes with: a long pen of light in the right hand
    r.box('handR', gold, -5.2, 0, -2, 1, 1, 8); r.box('handR', glyph, -5.2, 0, -9, 1, 1, 2); r.box('handR', Mat('feather', 'f0e0ff', 'lace'), -5.2, 2, 2, 1, 6, 3)
    # four plates of glyphs that turn about her (bone 'plates' spins in the idle)
    r.bone('plates', (0, 24, 0), 'chest')
    for i in range(4):
        a = i * math.pi / 2
        x, z = round(math.sin(a) * 11), round(math.cos(a) * 11)
        r.box('plates', glyph if i % 2 == 0 else gold, x, 22 + (i % 2) * 5, z, 4, 5, 1)
    r.bone('head', (0, 23, 0.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, hair)
        F.px(1, 3, glyph); F.px(4, 3, glyph); F.px(0, 2, hair); F.px(5, 2, hair)
        F.px(2, 5, '8a2a5a'); F.px(3, 5, '8a2a5a'); F.px(3, 4, -.5)
    r.box('head', skin, 0, 23, 0.5, 6, 7, 6, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, 2, hair), 'right': lambda F: F.rect(0, 0, F.w, 2, hair)})
    r.box('head', hair, 0, 24, 3.6, 7, 8, 1)
    r.box('head', hair, 0, 29.5, 0.5, 7, 2, 7)
    r.box('head', veil, 0, 22, -3.4, 8, 6, 1)
    r.box('head', gold, 0, 30, -3, 8, 1, 1)
    for dx in (-3, 0, 3): r.box('head', gold, dx, 31, -3, 1, 2, 1)
    elder_clips(r, hunch=-2)
    return r


def steinar():
    r = Rig('boss_steinar', 1103)
    grey = Mat('grey', '6a7a72', 'ash')
    greyd = Mat('greyd', '4a5852', 'ash')
    cloth = Mat('cloth', '5a5048', 'tatter', stitch='8a7a62')
    iron = Mat('iron', '5a6070', 'metal')
    chain = Mat('chain', '9aa4b4', 'chain')
    bone = Mat('bone', 'd8ccac', 'bone', ring=3)
    wood = Mat('wood', '5a3e24', 'wood')
    leather = Mat('strap', '4a3428', 'leather')
    eye = Mat('eye', 'c8e8ff', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 4, 16, 0))
        r.box('leg' + k, cloth, s * 4, 9, 0, 4, 7, 5)
        r.bone('shin' + k, (s * 4, 9, 0), 'leg' + k)
        r.box('shin' + k, greyd, s * 4, 2, 0, 3, 7, 4)
        r.box('shin' + k, chain, s * 4, 2, 0, 5, 1, 5)
        r.box('shin' + k, leather, s * 4, 0, -1, 4, 2, 6)
    r.bone('body', (0, 16, 0))
    r.box('body', cloth, 0, 14, 0, 9, 3, 6)
    r.box('body', leather, 0, 16, 0, 10, 2, 7)
    r.bone('chest', (0, 18, 0), 'body')
    r.box('chest', grey, 0, 18, 0, 10, 7, 6)
    # ribs show through where the cloth rotted off, and a barrow-iron breastplate takes the rest
    def plate(F):
        for j in range(F.h):
            F.px(F.w // 2, j, (iron, -.5))
        for j in (1, 3, 5):
            for i in range(1, F.w - 1): F.px(i, j, (bone, -.3), keep=True)
    r.box('chest', iron, 0, 19, -2.6, 8, 6, 1, deco={'front': plate})
    r.box('chest', iron, 0, 25, 0, 14, 2, 7)       # the yoke: a heavy beam across the shoulders
    r.box('chest', wood, 0, 26.5, 0, 18, 2, 3)
    for s in (-1, 1):
        r.box('chest', chain, s * 8.5, 18, 0, 1, 8, 1)  # chains from the yoke to the hips
        r.box('chest', iron, s * 9, 25, 0, 2, 5, 2)    # and the hooks at its ends
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 6.5, 24, 0), 'chest')
        r.box('arm' + k, greyd, s * 6.7, 17, 0, 3, 8, 3)
        r.box('arm' + k, iron, s * 6.7, 20, 0, 4, 3, 4)
        r.bone('fore' + k, (s * 6.7, 17, 0), 'arm' + k)
        r.box('fore' + k, grey, s * 6.7, 10, 0, 3, 7, 3)
        r.box('fore' + k, chain, s * 6.7, 11, 0, 4, 1, 4); r.box('fore' + k, chain, s * 6.7, 14, 0, 4, 1, 4)
        r.bone('hand' + k, (s * 6.7, 10, 0), 'fore' + k)
        r.box('hand' + k, greyd, s * 6.7, 7, 0, 3, 3, 3)
    # the gavel: a fence post with an iron head, carried in the right hand
    r.box('handR', wood, -6.7, 0, -1, 2, 2, 14)
    r.box('handR', iron, -6.7, -2, -8, 5, 6, 6)
    r.box('handR', chain, -6.7, 4, -5, 1, 1, 6)
    r.bone('head', (0, 25, 0), 'chest')

    def face(F):
        F.px(1, 3, eye); F.px(4, 3, eye); F.px(0, 3, -1); F.px(5, 3, -1)
        F.rect(1, 5, 4, 1, (greyd, -1)); F.px(2, 6, bone); F.px(3, 6, bone)
        F.px(0, 1, greyd); F.px(5, 1, greyd)
    r.box('head', grey, 0, 25, 0, 6, 7, 6, deco={'front': face})
    r.box('head', cloth, 0, 31, 0, 8, 2, 8)
    r.box('head', iron, 0, 30, -3.2, 8, 1, 1)
    for s in (-1, 1): r.box('head', bone, s * 4.5, 29, 0, 1, 4, 2)
    elder_clips(r, hunch=6, walk_legs=True)
    return r


def _arms(r, s, k, top, upper, sleeve, skin, hand_mat=None, width=3, reach=8):
    """Shared arm chain for the three lodge Elders: upper arm, forearm and hand on the bones that elder_clips animates."""
    # Box y is the BOTTOM of the box: the upper arm hangs from the shoulder, the forearm from the elbow, the hand under the wrist.
    r.bone('arm' + k, (s * 6.5, top, 0), 'chest')
    r.box('arm' + k, sleeve, s * 6.7, top - reach, 0, width, reach, width)
    r.bone('fore' + k, (s * 6.7, top - reach, 0), 'arm' + k)
    r.box('fore' + k, upper, s * 6.7, top - 2 * reach, 0, width, reach, width)
    r.bone('hand' + k, (s * 6.7, top - 2 * reach, 0), 'fore' + k)
    r.box('hand' + k, hand_mat or skin, s * 6.7, top - 2 * reach - 3, 0, width, 3, width)


def oona():
    """Oona Who Answers: a tall robed seer under a wolf-skull hood, a moon-crescent halo behind her shoulders, a hanging row of
    blue lamps on her belt, and a staff with a lamp that burns blue. The only Elder who carries light."""
    r = Rig('boss_oona', 1301)
    robe = Mat('robe', '3a4a78', 'cloth', stitch='9ab0e0')
    robed = Mat('robed', '26324f', 'cloth')
    pale = Mat('pale', 'd8e2f4', 'fur', shag=True)
    skin = Mat('skin', 'a8b0c4', 'skin')
    bone = Mat('bone', 'e4dcc4', 'bone', ring=3)
    iron = Mat('iron', '4a5064', 'metal')
    wood = Mat('wood', '4a3a2c', 'wood')
    lamp = Mat('lamp', 'a8d8ff', 'glow')
    moon = Mat('moon', 'e8f4ff', 'glow')
    eye = Mat('eye', 'f0ffff', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3.5, 14, 0))
        r.box('leg' + k, robed, s * 3.5, 8, 0, 4, 7, 5)
        r.bone('shin' + k, (s * 3.5, 8, 0), 'leg' + k)
        r.box('shin' + k, robed, s * 3.5, 1, 0, 4, 8, 5)
        r.box('shin' + k, bone, s * 3.5, 0, -1, 4, 1, 6)
    r.bone('body', (0, 14, 0))
    r.box('body', robe, 0, 13, 0, 9, 5, 6)
    r.box('body', robed, 0, 11, 0, 11, 3, 8)
    r.bone('chest', (0, 16, 0), 'body')
    r.box('chest', robe, 0, 19, 0, 10, 8, 6)

    def trim(F):
        F.px(F.w // 2, 0, (moon, .2))
        for j in range(1, F.h): F.px(F.w // 2, j, (bone, -.3 + (j % 2) * .5))
    r.box('chest', robed, 0, 19, -3.2, 4, 8, 1, deco={'front': trim})
    r.box('chest', pale, 0, 24.5, 0, 14, 3, 8)                 # the fur mantle
    # the lamps on the belt: five small blue lamps on short chains, each one an answered question
    for q in range(5):
        x = -4 + q * 2
        r.box('body', iron, x, 15.5, -4.2, 1, 3, 1)
        r.box('body', lamp, x, 13.6, -4.2, 2, 2, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        _arms(r, s, k, 24, robe, robe, skin, hand_mat=skin)
    # the staff: a crooked pole in the right hand, a lamp and its flame on top
    r.box('handR', wood, -6.7, 0, -2, 2, 26, 2)
    r.box('handR', iron, -6.7, 25.5, -2, 4, 1, 4)
    r.box('handR', lamp, -6.7, 26.5, -2, 3, 4, 3)
    r.box('handR', eye, -6.7, 30.5, -2, 1, 2, 1)
    r.bone('head', (0, 25, 0), 'chest')

    def face(F):
        F.px(1, 3, eye); F.px(4, 3, eye)
        F.rect(2, 5, 2, 1, (robed, -1))
    r.box('head', skin, 0, 25, 0, 6, 7, 6, deco={'front': face})
    # the wolf-skull hood: a long muzzle bone above her brow, two ear-spikes and a fall of white hair
    r.box('head', bone, 0, 31.5, -3, 6, 3, 8)
    r.box('head', bone, 0, 30.5, -8, 4, 2, 4)
    for s in (-1, 1):
        r.box('head', bone, s * 3, 34, 0, 1, 3, 1)
        r.box('head', pale, s * 3.8, 27, 1.5, 2, 9, 3)
    r.box('head', pale, 0, 27, 3.8, 6, 8, 2)
    # the halo: a crescent of moon-light standing behind the shoulders
    for i, (x, y) in enumerate(((-6, 30), (-8, 32), (-9, 35), (-8, 38), (-6, 40), (-3, 41))):
        r.box('chest', moon, x, y - 6, 5.5, 3, 3, 1)
    elder_clips(r, hunch=3, walk_legs=True)
    return r


def dagan():
    """Dagan the Lean: starved on purpose and standing very straight. A gaunt wolf-headed man, ribs plain through the shirt, long
    hands, a bowl at his belt that is empty and a knife behind it. The thinnest silhouette of the Elders."""
    r = Rig('boss_dagan', 1302)
    fur = Mat('fur', '6a4a38', 'fur')
    furd = Mat('furd', '4a3226', 'fur')
    pale = Mat('pale', 'b8a48a', 'fur')
    rag = Mat('rag', '5a4e3e', 'tatter', stitch='9a8a6a')
    bone = Mat('bone', 'e0d4b4', 'bone', ring=3)
    claw = Mat('claw', 'efe6cc', 'bone', ring=2)
    iron = Mat('iron', '6a6e74', 'metal')
    leather = Mat('strap', '3e2c20', 'leather')
    wood = Mat('wood', '7a5a36', 'wood')
    nose = Mat('nose', '1c1612', 'plain')
    eye = Mat('eye', 'ffa84a', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3.2, 17, 0))
        r.box('leg' + k, furd, s * 3.2, 10, 0, 3, 8, 3)
        r.bone('shin' + k, (s * 3.2, 10, 0), 'leg' + k)
        r.box('shin' + k, fur, s * 3.2, 1, 0.5, 3, 10, 3)
        r.box('shin' + k, claw, s * 3.2, 0, -2.5, 3, 1, 3)
    r.bone('body', (0, 17, 0))
    r.box('body', rag, 0, 15, 0, 7, 4, 5)
    r.box('body', furd, 0, 19, 0, 5, 3, 3)                       # the starved waist, the thinnest part of him
    r.box('body', leather, 0, 16, 0, 8, 1, 6)
    # the empty bowl and the knife at the belt
    r.box('body', wood, -3, 14.5, -3.5, 4, 2, 2)
    r.box('body', iron, 3, 14, -3.2, 1, 4, 1)
    r.bone('chest', (0, 18, 0), 'body')
    r.box('chest', pale, 0, 22, 0, 8, 8, 5)

    def ribs(F):
        for j in (1, 3, 5, 7):
            for i in range(1, F.w - 1): F.px(i, j, (bone, -.2 + (i % 2) * .3))
        for j in range(F.h): F.px(F.w // 2, j, (furd, -.6))
    r.box('chest', pale, 0, 22, -2.6, 6, 8, 1, deco={'front': ribs})
    r.box('chest', furd, 0, 28, 0, 12, 2, 6)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5.5, 27, 0), 'chest')
        r.box('arm' + k, fur, s * 5.7, 21, 0, 3, 9, 3)
        r.bone('fore' + k, (s * 5.7, 18, 0), 'arm' + k)
        r.box('fore' + k, furd, s * 5.7, 12, 0, 3, 9, 3)
        r.bone('hand' + k, (s * 5.7, 9, 0), 'fore' + k)
        r.box('hand' + k, fur, s * 5.7, 9, 0, 3, 3, 3)
        for dx in (-1, 0, 1): r.box('hand' + k, claw, s * 5.7 + dx, 6, -1.2, 1, 3, 1)
    r.bone('head', (0, 28, 0), 'chest')

    def face(F):
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye)
        F.rect(2, F.h - 2, F.w - 4, 1, (nose, 0))
    r.box('head', fur, 0, 30, 0, 6, 6, 6, deco={'front': face})
    r.box('head', fur, 0, 29, -5.5, 4, 3, 6)            # the long muzzle
    r.box('head', nose, 0, 30.4, -8.8, 2, 1, 1)
    r.bone('jaw', (0, 28.5, -3), 'head')
    r.box('jaw', furd, 0, 27.4, -5.5, 3, 1, 5)
    for dx in (-1, 1): r.box('jaw', bone, dx, 28.4, -7.5, 1, 1, 1)
    for s in (-1, 1): r.box('head', furd, s * 2.5, 34, 0.5, 2, 3, 1)   # ears
    r.box('head', pale, 0, 32, 3.2, 5, 4, 2)                          # a thin mane
    elder_clips(r, hunch=2, walk_legs=True)
    return r


def hesper():
    """Hesper Rootbound: a woman gone to tree. Bark body, her legs flare into a mat of root-feet, her arms are branches that end in
    leaf-crowns, a green shoot glows in her chest and lichen grows across her hands. The widest silhouette of the Elders."""
    r = Rig('boss_hesper', 1303)
    bark = Mat('bark', '4a3a2a', 'hide')
    barkd = Mat('barkd', '30261c', 'hide')
    bark2 = Mat('bark2', '5e4a34', 'wood')
    leaf = Mat('leaf', '3e7a3a', 'moss' if 'moss' in PATS else 'cloth', stitch='8ac46a')
    leafd = Mat('leafd', '2a5a2c', 'cloth')
    lichen = Mat('lichen', 'c4dcc0', 'fur', shag=True)
    skin = Mat('skin', 'a89a78', 'skin')
    shoot = Mat('shoot', '8aff6a', 'glow')
    eye = Mat('eye', 'c8ff8a', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 5, 14, 0))
        r.box('leg' + k, bark, s * 5, 8, 0, 6, 8, 6)
        r.bone('shin' + k, (s * 5, 8, 0), 'leg' + k)
        r.box('shin' + k, barkd, s * 5, 1, 0, 7, 8, 7)
        r.box('shin' + k, bark2, s * 7, 0, -2, 3, 1, 6)             # roots splay out from the foot
        r.box('shin' + k, bark2, s * 4, 0, -4, 6, 1, 3)
        r.box('shin' + k, bark2, s * 8, 0, 2, 3, 1, 5)
    r.bone('body', (0, 14, 0))
    r.box('body', bark, 0, 13, 0, 11, 8, 8)
    r.box('body', barkd, 0, 11, 0, 13, 3, 9)
    r.bone('chest', (0, 16, 0), 'body')
    r.box('chest', bark, 0, 21, 0, 12, 10, 8)

    def hollow(F):
        c = F.w // 2
        for j in range(F.h):
            for i in range(max(0, c - 2), min(F.w, c + 2)): F.px(i, j, (barkd, -.8))
        F.px(c - 1, F.h // 2, shoot); F.px(c, F.h // 2 - 1, shoot); F.px(c, F.h // 2, shoot)
    r.box('chest', bark2, 0, 21, -4.2, 8, 9, 1, deco={'front': hollow})   # the hollow in her chest, and the shoot in it
    r.box('chest', lichen, -4, 24.5, -4, 3, 3, 1)
    r.box('chest', leafd, 0, 27.5, 0, 16, 2, 9)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 7.5, 26, 0), 'chest')
        r.box('arm' + k, bark, s * 7.7, 20, 0, 4, 8, 4)
        r.bone('fore' + k, (s * 7.7, 16, 0), 'arm' + k)
        r.box('fore' + k, bark2, s * 7.7, 13, 0, 4, 7, 4)
        r.bone('hand' + k, (s * 7.7, 9, 0), 'fore' + k)
        r.box('hand' + k, lichen, s * 7.7, 10, 0, 4, 3, 4)
        for dx in (-1, 1): r.box('hand' + k, bark, s * 7.7 + dx, 7, -0.5, 1, 3, 1)
        r.box('arm' + k, leaf, s * 11, 24, 0, 4, 4, 5)               # a leaf-crown at each shoulder
        r.box('arm' + k, leafd, s * 12.5, 26, 1, 3, 3, 4)
    r.bone('head', (0, 28, 0), 'chest')

    def face(F):
        F.px(1, 3, eye); F.px(F.w - 2, 3, eye)
        F.rect(2, F.h - 2, F.w - 4, 1, (barkd, -1))
        F.px(0, 0, lichen); F.px(F.w - 1, 1, lichen)
    r.box('head', skin, 0, 29, 0, 6, 7, 6, deco={'front': face})
    r.box('head', bark, 0, 33, 0, 8, 2, 8)
    for q, (x, y, z, h) in enumerate(((-3, 35, 0, 4), (0, 36, -1, 5), (3, 35, 1, 4), (-1, 35, 3, 3), (2, 34, -3, 3))):
        r.box('head', bark2, x, y, z, 2, h, 2)                    # a crown of small branches
        r.box('head', leaf, x, y + h / 2 + 1, z, 3, 2, 3)
    r.box('head', lichen, 0, 28, 3.6, 7, 8, 2)                          # hair of lichen
    elder_clips(r, hunch=1, walk_legs=True)
    return r


def dorcas():
    """Marshal Dorcas Reed: a dry deputy of the Gunwardens in a dust-coloured duster and a wide hat with a few wildflowers in the band,
    a silver star at the breast, a bandolier of brass, a silver ball on a chain at the belt and a lever-action rifle in her hands.
    Human-sized and plain: the only Elder who looks like she walked in from a road."""
    r = Rig('boss_dorcas', 1401)
    duster = Mat('duster', 'b39a6c', 'cloth', stitch='8a7248')
    dusterd = Mat('dusterd', '8f774f', 'cloth')
    shirt = Mat('shirt', 'd8d0bc', 'cloth')
    jeans = Mat('jeans', '4d5c70', 'cloth')
    boot = Mat('boot', '3a281c', 'leather')
    strap = Mat('strap', '5a3e26', 'leather')
    brass = Mat('brass', 'd9a441', 'gold')
    silv = Mat('silv', 'cfd6e0', 'metal')
    iron = Mat('iron', '4a4e56', 'metal')
    wood = Mat('wood', '7a4e2c', 'wood')
    skin = Mat('skin', 'c89a78', 'skin')
    hair = Mat('hair', '6a5a48', 'hair')
    felt = Mat('felt', '5c4630', 'leather')
    kerch = Mat('kerch', 'a03a2a', 'cloth')
    flower = Mat('flower', 'ffd84a', 'glow')
    sight = Mat('sight', 'ffb040', 'glow')
    eye = Mat('eye', 'ffe9a0', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.2, 14, 0))
        r.box('leg' + k, jeans, s * 2.2, 7, 0, 3, 7, 3)
        r.bone('shin' + k, (s * 2.2, 7, 0), 'leg' + k)
        r.box('shin' + k, boot, s * 2.2, 0, 0, 3, 7, 3)
        r.box('shin' + k, boot, s * 2.2, 0, -1.5, 3, 2, 2)
        r.box('shin' + k, silv, s * 2.2, 1, 2, 1, 1, 1)                      # the spur
    r.bone('body', (0, 14, 0))
    r.box('body', strap, 0, 13, 0, 8, 2, 4, deco={'front': lambda F: (F.px(F.w // 2, 0, brass), F.px(F.w // 2 - 1, 0, (brass, -1)))})
    r.box('body', jeans, 0, 11, 0, 7, 2, 4)
    # the duster: two front panels, a back panel and the silver ball on its chain at the left hip
    r.box('body', duster, -3.4, 4, -2.3, 3, 10, 1)
    r.box('body', duster, 3.4, 4, -2.3, 3, 10, 1)
    r.box('body', dusterd, 0, 4, 2.4, 9, 10, 1)
    r.box('body', duster, -4.5, 4, 0, 1, 10, 4)
    r.box('body', duster, 4.5, 4, 0, 1, 10, 4)
    r.box('body', iron, 3.6, 10, -2.9, 1, 3, 1)
    r.box('body', silv, 3.6, 8, -3.2, 2, 2, 2)
    r.bone('chest', (0, 14, 0), 'body')

    def torso(F):
        c = F.w // 2
        F.rect(c - 1, 0, 2, F.h, shirt)
        for j in range(F.h): F.px(c - 2, j, (dusterd, 0)); F.px(c + 1, j, (dusterd, -1))
        for j in (2, 4, 6): F.px(c, j, brass)
    r.box('chest', duster, 0, 14, 0, 8, 9, 4, deco={'front': torso})

    def star(F):
        F.rect(0, 0, F.w, F.h, (silv, 1))
        F.px(0, 0, None); F.px(F.w - 1, 0, None); F.px(0, F.h - 1, None); F.px(F.w - 1, F.h - 1, None)
    r.box('chest', silv, -2, 19, -2.7, 3, 3, 1, deco={'front': star})
    r.box('chest', kerch, 0, 22, -.5, 6, 2, 4)
    for q in range(6):                                                         # the bandolier, shoulder to hip
        r.box('chest', strap, 3.2 - q * 1.2, 21.4 - q * 1.35, -2.5, 2, 1, 1)
        if q % 2 == 0: r.box('chest', brass, 3.2 - q * 1.2, 20.4 - q * 1.35, -2.9, 1, 1, 1)
    r.box('chest', dusterd, 0, 23, 0, 10, 2, 5)
    for s, k in ((-1, 'R'), (1, 'L')):
        _arms(r, s, k, 23, duster, duster, skin, hand_mat=strap, width=3, reach=5)
    # the lever-action rifle, carried in the right hand across the body, muzzle forward
    r.bone('rifle', (-6.7, 7, 0), 'handR')
    r.box('rifle', wood, -6.7, 5, 2, 2, 3, 6)
    r.box('rifle', iron, -6.7, 6, -2, 2, 2, 4)
    r.box('rifle', iron, -6.7, 6.5, -9, 1, 1, 10)
    r.box('rifle', sight, -6.7, 7.5, -13, 1, 1, 1)
    r.box('rifle', brass, -6.7, 4.5, -1, 1, 1, 3)
    r.bone('head', (0, 23, 0), 'chest')

    def face(F):
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye)
        F.rect(1, 3, F.w - 2, 1, (hair, -.5))                                  # the moustache
        F.px(F.w // 2, F.h - 1, (skin, -1.5))
        F.rect(0, 0, F.w, 1, (felt, -1))
    r.box('head', skin, 0, 23, 0, 6, 6, 6, deco={'front': face})
    r.box('head', hair, 0, 24, 3.4, 6, 4, 1)
    r.box('head', felt, 0, 29, 0, 12, 1, 12, deco={'top': lambda F: [F.px(i, j, -1) for i in range(F.w) for j in range(F.h) if 3 <= i < F.w - 3 and 3 <= j < F.h - 3]})

    def crown(F):
        F.rect(0, F.h - 2, F.w, 1, (strap, 0))
    r.box('head', felt, 0, 30, 0, 7, 4, 7, deco={'front': crown, 'left': crown, 'right': crown, 'back': crown})
    r.box('head', felt, 0, 34, 0, 5, 1, 5)
    for q, (x, z) in enumerate(((-3, -3.6), (-1.5, -3.8), (0.5, -3.7), (2.5, -3.6))):
        r.box('head', flower, x, 30.8 + (q % 2) * .6, z, 1, 1, 1)               # the wildflowers in the band
    elder_clips(r, hunch=0, walk_legs=True)
    aim = {'armR': (-78, 0, 6), 'foreR': (-12, 0, 0), 'handR': (-8, 0, 0), 'armL': (-70, 0, -20), 'foreL': (-22, 0, 0), 'chest': (0, -14, 0), 'head': (0, 12, 0)}
    kick = merge(aim, {'chest': (-6, -14, 0), 'armR': (-84, 0, 6)})
    r.attack('volley', [(0, {}), (.2, shake(aim, 26)), (.45, aim), (.52, kick), (.6, aim), (.68, kick), (.76, aim), (.9, aim), (1, {})])
    return r


def quell():
    """Magister Quell: tall and narrow in a deep teal gown with a high collar, a square academic cap with a long tassel and round
    spectacles that burn cyan. An armillary of three glowing rings turns above his shoulders, a ledger hangs at his belt, and his
    sleeves end in long white hands. The only Elder who is mostly a lesson."""
    r = Rig('boss_quell', 1402)
    gown = Mat('gown', '1f5a62', 'cloth', stitch='8ae6e0')
    gownd = Mat('gownd', '143a42', 'cloth')
    lining = Mat('lining', 'e0d8c0', 'cloth')
    skin = Mat('skin', 'd8c8b8', 'skin')
    hair = Mat('hair', 'c8c8d0', 'hair')
    cap = Mat('cap', '10282e', 'cloth')
    gold = Mat('gold', 'd6b050', 'gold')
    ledger = Mat('ledger', '5a2e36', 'leather')
    page = Mat('page', 'e8e0cc', 'cloth')
    rune = Mat('rune', '5ff0e0', 'glow')
    core = Mat('core', 'fff0a0', 'glow')
    lens = Mat('lens', '8ffff4', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.8, 15, 0))
        r.box('leg' + k, gownd, s * 2.8, 8, 0, 4, 7, 4)
        r.bone('shin' + k, (s * 2.8, 8, 0), 'leg' + k)
        r.box('shin' + k, gownd, s * 2.8, 1, 0, 4, 7, 4)
        r.box('shin' + k, cap, s * 2.8, 0, -1, 4, 1, 5)
    r.bone('body', (0, 15, 0))
    r.box('body', gown, 0, 12, 0, 8, 5, 5)
    r.box('body', gownd, 0, 9, 0, 9, 4, 6, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, rune)})
    r.box('body', gold, 0, 14, 0, 9, 1, 6)
    # the ledger and a ring of keys at the belt
    r.box('body', ledger, 4.6, 8, -1, 1, 6, 4)
    r.box('body', page, 5.2, 8.5, -1, 1, 5, 3)
    r.bone('chest', (0, 17, 0), 'body')

    def runes(F):
        c = F.w // 2
        for j in range(0, F.h, 2): F.px(c, j, rune)
        for j in (1, 4, 7): F.px(c - 2, j, (gold, 0)); F.px(c + 2, j, (gold, 0))
    r.box('chest', gown, 0, 17, 0, 8, 10, 5, deco={'front': runes})
    r.box('chest', lining, 0, 25, -.5, 6, 1, 5)
    r.box('chest', gownd, 0, 26, 0, 10, 3, 6)                                    # the high collar
    r.box('chest', gownd, 0, 26, 2.5, 8, 5, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        _arms(r, s, k, 26, gown, gownd, lining, hand_mat=skin, width=3, reach=7)
    r.bone('head', (0, 28, 0), 'chest')

    def face(F):
        F.px(1, 3, lens); F.px(F.w - 2, 3, lens)
        F.rect(0, 3, 1, 1, (gold, 0)); F.rect(F.w - 1, 3, 1, 1, (gold, 0))
        F.rect(2, F.h - 2, F.w - 4, 1, (skin, -1.5))
    r.box('head', skin, 0, 28, 0, 6, 6, 6, deco={'front': face})
    r.box('head', hair, 0, 28, 3.4, 6, 5, 1)
    for s in (-1, 1): r.box('head', hair, s * 3.4, 29, 0, 1, 4, 4)
    r.box('head', cap, 0, 34, 0, 6, 1, 6)
    r.box('head', cap, 0, 35, 0, 11, 1, 11)                                     # the square board of the cap
    r.box('head', gold, 5.5, 33, -3, 1, 3, 1)                                   # the tassel
    r.box('head', gold, 5.5, 32, -3, 2, 1, 2)
    # the armillary: three crossed rings of runes and a bright core, turning behind his head
    r.bone('orrery', (0, 38, 9), 'chest')
    cy, rr = 38, 5.5
    for sgn in (-1, 1):
        r.box('orrery', rune, 0, cy + sgn * rr, 9, 11, 1, 1)          # ring standing in the plane that faces the front
        r.box('orrery', rune, sgn * rr, cy - rr, 9, 1, 12, 1)
        r.box('orrery', rune, 0, cy, 9 + sgn * rr, 11, 1, 1)          # ring laid flat
        r.box('orrery', rune, sgn * rr, cy, 9, 1, 1, 11)
        r.box('orrery', rune, sgn * 2, cy - rr, 9 + sgn * 3, 1, 12, 1)  # a third ring crossing the other two
    r.box('orrery', core, 0, cy - 1, 9, 3, 3, 3)
    elder_clips(r, hunch=2, walk_legs=True)
    r.clip('idle', 3.4, [(0, {'orrery': (0, 0, 0)}), (.5, {'chest': (-3, 0, 0), 'head': (2, 6, 0), 'armL': (0, 0, 3), 'armR': (0, 0, 3), 'orrery': (0, 30, 6)}), (1, {'orrery': (0, 0, 0)})], True)
    return r


def lamb():
    """Mister Lamb: a man you would pass in a corridor. A grey overcoat with a collar of pale wool, a flat cap, a thin tie, a whistle
    on a cord, and in each fist a short knife held point-down. Nothing about him is loud, on purpose. The plainest Elder, and the
    quietest silhouette in the game."""
    r = Rig('boss_lamb', 1403)
    coat = Mat('coat', '6a6e78', 'cloth', stitch='8a8e98')
    coatd = Mat('coatd', '4c5058', 'cloth')
    wool = Mat('wool', 'ece8dc', 'fur', shag=True)
    shirt = Mat('shirt', 'dcdcd8', 'cloth')
    tie = Mat('tie', '3a3a48', 'cloth')
    trou = Mat('trou', '3a3a44', 'cloth')
    shoe = Mat('shoe', '24201e', 'leather')
    skin = Mat('skin', 'dcb8a0', 'skin')
    hair = Mat('hair', '8a7a68', 'hair')
    cap = Mat('cap', '56504a', 'cloth')
    steel = Mat('steel', 'c8ced8', 'metal')
    grip = Mat('grip', '2a2420', 'leather')
    silv = Mat('silv', 'cfd6e0', 'metal')
    eye = Mat('eye', 'e8f0ff', 'glow')
    note = Mat('note', 'b8c8ff', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.2, 14, 0))
        r.box('leg' + k, trou, s * 2.2, 7, 0, 3, 7, 3)
        r.bone('shin' + k, (s * 2.2, 7, 0), 'leg' + k)
        r.box('shin' + k, trou, s * 2.2, 2, 0, 3, 5, 3)
        r.box('shin' + k, shoe, s * 2.2, 0, -.5, 3, 2, 4)
    r.bone('body', (0, 14, 0))
    r.box('body', trou, 0, 11, 0, 7, 3, 4)
    r.box('body', coat, 0, 5, -2.3, 3, 9, 1)
    r.box('body', coat, 0, 5, 2.3, 8, 9, 1)
    r.box('body', coatd, -3.8, 5, 0, 1, 9, 4)
    r.box('body', coatd, 3.8, 5, 0, 1, 9, 4)
    r.bone('chest', (0, 14, 0), 'body')

    def front(F):
        c = F.w // 2
        F.rect(c - 1, 0, 2, F.h, shirt)
        F.rect(c - 1, 1, 1, F.h - 2, tie)
        for j in range(F.h): F.px(c - 2, j, (coatd, 0)); F.px(c + 1, j, (coatd, -1))
    r.box('chest', coat, 0, 14, 0, 8, 9, 4, deco={'front': front})
    r.box('chest', wool, 0, 21, -.3, 10, 3, 6)                                      # the collar of pale wool: the only soft thing on him
    r.box('chest', iron_ := Mat('cord', '2a2a2a', 'leather'), 0, 19, -2.7, 1, 3, 1)
    r.box('chest', silv, 0, 17.5, -3.1, 2, 2, 1)                                    # the whistle
    r.box('chest', note, 0, 18, -3.7, 1, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        _arms(r, s, k, 22, coat, coat, skin, hand_mat=skin, width=3, reach=5)
        # a short knife held point-down in each fist
        r.bone('knife' + k, (s * 6.7, 7, 0), 'hand' + k)
        r.box('knife' + k, grip, s * 6.7, 5, 0, 1, 3, 1)
        r.box('knife' + k, steel, s * 6.7, -1, 0, 1, 6, 1)
    r.bone('head', (0, 22, 0), 'chest')

    def face(F):
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye)
        F.rect(2, F.h - 2, F.w - 4, 1, (skin, -1.5))
        F.rect(0, 0, F.w, 1, (hair, 0))
    r.box('head', skin, 0, 22, 0, 6, 6, 6, deco={'front': face})
    r.box('head', hair, 0, 23, 3.4, 6, 4, 1)
    r.box('head', cap, 0, 28, 0, 7, 2, 7)
    r.box('head', cap, 0, 28, -4.5, 6, 1, 3)                                         # the flat peak
    elder_clips(r, hunch=3, walk_legs=True)
    return r


BOSSES = [seraph, maren, hrodulf, aldric, gorged, fenrath, kael, vharn, nyx, bjarnulf, rada, naamah, steinar, oona, dagan, hesper, dorcas, quell, lamb]
NAMES = ['The Hollow Seraph', 'Countess Maren', 'Hrodulf', 'Grandmaster Aldric', 'The Gorged One', 'Fenrath the Feral', 'Witchfinder Kael',
         'Vharn, Cinder Tyrant', 'Nyx, Void Shepherd', 'Jarl Bjarnulf, Bear-Jarl', 'Baba Rada', 'Mother Naamah', 'Steinar Unpaid', 'Oona Who Answers', 'Dagan the Lean', 'Hesper Rootbound', 'Marshal Dorcas Reed', 'Magister Quell', 'Mister Lamb']
IDS = ['boss_' + n for n in ('seraph', 'maren', 'hrodulf', 'aldric', 'gorged', 'fenrath', 'kael', 'vharn', 'nyx', 'bjarnulf', 'rada', 'naamah', 'steinar', 'oona', 'dagan', 'hesper', 'dorcas', 'quell', 'lamb')]

# ================================================================ Gehena fiends
# Ten regular mobs (rig ids fiend_<kind>), 1 to 2.2 blocks tall before the Java scale. Same contract
# as the bosses: idle (carrying the base pose), walk, strike, awaken; flyers hover from a far pivot.


def vgap(i, j, s, cell):
    """Distance gap between the two nearest jittered cell points: small on a Voronoi crack."""
    ci, cj = i // cell, j // cell
    d = []
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            gx, gy = ci + a, cj + b
            h = hsh(gx + 31, gy + 17, s)
            px, py = gx * cell + (h % 97) / 97 * cell, gy * cell + ((h >> 7) % 89) / 89 * cell
            d.append((i + .5 - px) ** 2 + (j + .5 - py) ** 2)
    d.sort()
    return math.sqrt(d[1]) - math.sqrt(d[0])


def pat_stone(m, f, i, j, A, C, s):
    """Carved stone: soft 3px blotches, Voronoi cracks, optional lichen on top."""
    if f == 'bottom': return -.4, None
    blot = hsh(i // 3 + 7 * (j // 3), j // 3, s) % 7
    d = -.5 if blot == 0 else .45 if blot == 1 else 0
    if min(A, C) >= 4 and vgap(i, j, s, m.o.get('cell', 5)) < .5: return -1.7, None
    if m.o.get('moss') and f == 'top' and hsh(i, j, s + 3) % 4 == 0: return 0, rgb(m.o['moss'])
    return d, None


def pat_charred(m, f, i, j, A, C, s):
    """Charred rock split by ember cracks; 'hot' is the share of cracks still burning."""
    if f == 'bottom': return -.6, None
    if min(A, C) >= 3:
        g = vgap(i, j, s, m.o.get('cell', 4))
        hot = (hsh(i // 4, j // 4, s + 9) % 100) < m.o.get('hot', 1.) * 100
        if g < .5:
            if not hot: return -1.8, None
            return 0, (lit('ffc458') if g < .2 else lit('ff6a1e'))
        if g < 1.05 and hot: return 0, rgb('5e200e')
    blot = hsh(i // 2, j // 2, s) % 6
    return (-.5 if blot == 0 else .4 if blot == 1 else 0), None


def pat_glass(m, f, i, j, A, C, s):
    """Faceted glass: one diagonal splits each face into a lit and a shaded facet, with a bright
    edge along the split and a fainter parallel streak, giving a see-through read."""
    if A < 2 or C < 2: return 1.0, None
    u, v = (i + .5) / A, (j + .5) / C
    k = (u - v) if s % 2 else (u + v - 1)
    e = .5 / max(A, C) + .03
    if abs(k) < e: return 2.6, None
    d = .8 if k > 0 else -.6
    if abs(k - .5) < e: d += 1.3
    if i == 0 or j == 0: d += .7
    if i == A - 1 or j == C - 1: d -= 1.0
    return d, None


def pat_ice(m, f, i, j, A, C, s):
    """Ice: glass facets, gentler, under a rime crust with drips."""
    if f in SIDES and j == 0: return 0, rgb('f2fbff')
    if f in SIDES and j == 1 and (i + s) % 3 == 0: return 0, rgb('e0f3ff')
    if f == 'top' and (i + 2 * j + s) % 3 == 0: return 0, rgb('f2fbff')
    d = pat_glass(m, f, i, j, A, C, s)[0]
    return d * .6, None


def pat_ash(m, f, i, j, A, C, s):
    """Compacted ash: soft blotches, settled strata, charcoal flecks, optional embers."""
    blot = hsh(i // 2, j // 2, s) % 9
    d = -.6 if blot == 0 else .5 if blot == 1 else 0
    if (i * 7 + j * 13 + s * 3) % 37 == 0: return 0, rgb('2a2628')
    if m.o.get('ember') and (i * 11 + j * 5 + s) % 47 == 0: return 0, lit('ff7a2a')
    if f in SIDES and j % 4 == 3 and (i + s) % 3: d -= .45
    return d, None


def pat_ring(m, f, i, j, A, C, s):
    """Segmented wet flesh: ring creases along the body (z), a gloss line on top, pale belly."""
    if f in ('left', 'right'): k = i
    elif f in ('top', 'bottom'): k = j
    else: return (.4 if (i + j) % 3 == 0 else 0), None
    if k % 3 == 2: return -1.3, None
    d = .4 if k % 3 == 0 else 0
    if f == 'top' and i in (1, A - 3) and k % 3 == 0: return 2.2, None
    if f in ('left', 'right') and j == 1 and k % 3 == 0: return 1.6, None
    if f in ('left', 'right') and j >= C - 2 and m.o.get('belly'): return 0, shade(m.o['belly'], d - .3 * (j - C + 2))
    if f == 'bottom' and m.o.get('belly'): return 0, shade(m.o['belly'], -.5)
    return d, None


def pat_hide(m, f, i, j, A, C, s):
    """Lean sinewy hide: vertical tendon striations, a few lit sinews."""
    if f in SIDES and C >= 3:
        if (i + s) % 4 == 0: return -.7, None
        if (i + s) % 4 == 2 and j % 3 == 1: return .7, None
    if f == 'top' and (i + j + s) % 5 == 0: return .6, None
    return 0, None


def pat_dune(m, f, i, j, A, C, s):
    """Sun-bleached cloth: paler towards the top, sand settling in the ragged hem."""
    r = pat_tatter(m, f, i, j, A, C, s)
    if r is None: return None
    if f in SIDES and C >= 4 and j >= C - 3 and (i + j + s) % 2 == 0:
        return 0, shade(m.o.get('dust', 'b8946a'), -.4 * (j - C + 3))
    if f == 'top' or (f in SIDES and j < 2): return r[0] + .5, None
    return r


PATS.update(stone=pat_stone, charred=pat_charred, glass=pat_glass, ice=pat_ice, ash=pat_ash, ring=pat_ring, hide=pat_hide,
            dune=pat_dune)


def loop(r, name, length, layer):
    r.clip(name, length, [(0, {}), (1, {})], True, layer)


def once(r, name, length, keys, hit=None, layer=None):
    r.clip(name, length, punch(keys, hit) if hit else keys, False, layer)


def W(t, a, c=1, p=0.): return a * wave(t, c, p)


def pos(t, a, c=1, p=0.): return a * max(0., wave(t, c, p))


def chainwave(names, t, amp, axis=1, lag=.12, c=1, grow=.25):
    """A travelling wave down a chain of bones (tails, worm bodies)."""
    out = {}
    for k, n in enumerate(names):
        v = [0, 0, 0]
        v[axis] = amp * (1 + grow * k) * wave(t, c, -lag * k)
        out[n] = tuple(v)
    return out


# ---------------------------------------------------------------- F1. Thorn Stalker

def thorn_stalker():
    r = Rig('fiend_thorn_stalker', 1101)
    hide = Mat('hide', '8e1832', 'hide')
    hided = Mat('hided', '5c0e22', 'hide')
    thorn = Mat('thorn', '35201f', 'bone', ring=2)
    skull = Mat('skull', 'e2d8c0', 'bone', ring=3)
    eye = Mat('eye', 'ff3a4a', 'glow')
    sock, tooth, gum = '160810', 'f0ead8', '4a0a16'

    def thorntip(F): F.rect(0, 0, F.w, F.h, (thorn, 2))
    r.bone('body', (0, 12, 4))
    r.box('body', hide, 0, 8.5, 5, 6, 6, 8)
    r.box('body', hided, 0, 7.5, 5.5, 4, 2, 6)
    for z, h in ((2.5, 2), (5, 3), (7.5, 2)): r.box('body', thorn, 0, 14.5, z, 1, h, 1, deco={'top': thorntip})
    for s in (-1, 1): r.box('body', thorn, s * 3.2, 12, 6, 1, 2, 1)
    r.bone('chest', (0, 12, 1), 'body')

    def ribs(F):
        for i in range(F.w):
            for j in range(1, F.h - 1):
                if i % 2 == 1 and 0 < i < F.w - 1 and j < F.h - 2: F.px(i, j, (skull, -.4 * (j > 3)))
                elif j < F.h - 2: F.px(i, j, (hided, -1.2))
    r.box('chest', hide, 0, 7, -3.5, 7, 8, 8, deco={'left': ribs, 'right': ribs})
    r.box('chest', hided, 0, 6.5, -4, 5, 2, 6)
    for z, h in ((-6.5, 3), (-4, 4), (-1.5, 3), (1, 2)): r.box('chest', thorn, 0, 15, z, 1, h, 1, deco={'top': thorntip})
    for s in (-1, 1):
        r.box('chest', thorn, s * 3.7, 12.5, -5, 1, 1, 2)
        r.box('chest', thorn, s * 3.7, 10, -2, 1, 1, 2)
    r.bone('neck', (0, 13, -7), 'chest')
    r.box('neck', hide, 0, 10.5, -9.5, 4, 5, 5)
    for z, h in ((-8.5, 3), (-10.5, 2)): r.box('neck', thorn, 0, 15.5, z, 1, h, 1, deco={'top': thorntip})
    r.bone('head', (0, 13.5, -11.5), 'neck')

    def cranium(F):
        F.rect(0, 0, F.w, 1, 1); F.px(2, 0, -1.6)
        F.px(0, 1, sock); F.px(1, 1, eye); F.px(3, 1, eye); F.px(4, 1, sock); F.px(2, 1, -.8)
        F.px(0, 2, sock); F.px(4, 2, sock); F.px(1, 2, -1.4); F.px(3, 2, -1.4)
    r.box('head', skull, 0, 11.5, -14, 5, 5, 5, deco={'front': cranium, 'left': lambda F: (F.px(0, 1, sock), F.px(1, 1, -1)),
                                                      'right': lambda F: (F.px(F.w - 1, 1, sock), F.px(F.w - 2, 1, -1))})

    def snout(F):
        F.px(0, 0, .6); F.px(1, 0, sock); F.px(2, 0, .6); F.px(1, 1, -1)
        F.px(0, 2, tooth); F.px(1, 2, gum); F.px(2, 2, tooth)

    def teeth_side(F):
        for i in range(F.w): F.px(i, F.h - 1, tooth if i % 2 == 0 else gum)
    r.box('head', skull, 0, 11.5, -19, 3, 3, 5, deco={'front': snout, 'left': teeth_side, 'right': teeth_side})
    r.box('head', skull, 0, 16.5, -13.5, 3, 1, 3)
    for s in (-1, 1):
        r.box('head', thorn, s * 2, 16, -12.5, 1, 2, 1)
        r.box('head', thorn, s * 2.5, 17, -11, 1, 1, 3)
        r.box('head', thorn, s * 2.5, 17.5, -9, 1, 2, 1, deco={'top': thorntip})
        r.box('head', hided, s * 2.4, 12, -11, 1, 4, 2)
    r.bone('jaw', (0, 12, -13.5), 'head')

    def jawtop(F):
        F.rect(0, 0, F.w, F.h, gum)
        for j in range(F.h): F.px(0, j, tooth if j % 2 else gum); F.px(F.w - 1, j, tooth if j % 2 else gum)
    r.box('jaw', skull, 0, 10.5, -18.5, 3, 1, 5, deco={'top': jawtop, 'left': lambda F: [F.px(i, 0, tooth) for i in range(0, F.w, 2)],
                                                       'right': lambda F: [F.px(i, 0, tooth) for i in range(1, F.w, 2)]})
    r.box('jaw', hided, 0, 10, -15, 3, 1, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 3, 12, -5.5), 'chest')
        r.box('arm' + k, hide, s * 3.3, 6, -5.5, 2, 7, 3)
        r.box('arm' + k, thorn, s * 4.5, 10, -5, 1, 1, 2)
        r.bone('fore' + k, (s * 3.3, 6.5, -5.5), 'arm' + k)
        r.box('fore' + k, hided, s * 3.3, 1.5, -5.5, 2, 5, 2)
        r.bone('paw' + k, (s * 3.3, 2, -5.5), 'fore' + k)
        r.box('paw' + k, hided, s * 3.3, 0, -6.5, 3, 2, 4)
        for dx in (-1, 1): r.box('paw' + k, skull, s * 3.3 + dx, 0, -9, 1, 1, 1)
        r.bone('leg' + k, (s * 3, 12, 6), 'body')
        r.box('leg' + k, hide, s * 3.4, 6.5, 6.5, 3, 7, 4)
        r.box('leg' + k, thorn, s * 4.4, 11, 8, 1, 2, 1, deco={'top': thorntip})
        r.bone('hock' + k, (s * 3.4, 7, 8), 'leg' + k)
        r.box('hock' + k, hided, s * 3.4, 2, 8.5, 2, 5, 2)
        r.bone('foot' + k, (s * 3.4, 2.5, 8.5), 'hock' + k)
        r.box('foot' + k, hided, s * 3.4, 0, 7, 2, 2, 4)
        r.box('foot' + k, skull, s * 3.4, 0, 4.5, 1, 1, 1)
    prev = 'body'
    segs = [('tail', (0, 13, 9), 2, 2, 5), ('tail2', (0, 13, 14), 2, 2, 5), ('tail3', (0, 13, 19), 1, 1, 5), ('tail4', (0, 13, 24), 1, 1, 4)]
    for k, (n, piv, w, h, d) in enumerate(segs):
        r.bone(n, piv, prev)
        r.box(n, hide if k < 2 else hided, 0, piv[1] - h / 2 - .5 + (w == 1) * .5, piv[2] + d / 2, w, h, d)
        if k < 3: r.box(n, thorn, 0, piv[1] + (h / 2 if w == 2 else .5) - .5 + (w == 1) * .5, piv[2] + d / 2, 1, 2, 1, deco={'top': thorntip})
        prev = n
    r.box('tail4', thorn, 0, 12.5, 28.5, 3, 1, 1)
    r.box('tail4', thorn, 0, 11.5, 28.5, 1, 3, 1, deco={'top': thorntip})
    r.box('tail4', thorn, 0, 12.5, 29.5, 1, 1, 1)
    B = r.base
    B.update({'chest': (4, 0, 0), 'neck': (14, 0, 0), 'head': (-12, 0, 0), 'tail': (-12, 0, 0), 'tail2': (12, 0, 0), 'tail3': (22, 0, 0),
              'tail4': (26, 0, 0), 'jaw': (6, 0, 0)})
    r.spring(['tail', 'tail2', 'tail3', 'tail4'], 1.8, .3, (1, 1, 0), 35)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 20)
    tail = ['tail', 'tail2', 'tail3', 'tail4']
    loop(r, 'idle', 2.4, lambda t: merge(
        {'chest': (W(t, 1.6), 0, 0), 'neck': (W(t, -1.2, 1, .1), W(t, 6, 1, .3), 0), 'head': (W(t, 3, 2, .2), W(t, 5, 1, .45), W(t, 3, 1, .6)),
         'jaw': (pos(t, 7, 2, .1), 0, 0), 'body': (W(t, -.8), 0, 0)}, chainwave(tail, t, 7, 1, .13)))

    def trot(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            o = .5 - ph
            p['arm' + k] = (W(t, 30, 1, ph), 0, 0)
            p['fore' + k] = (pos(t, 38, 1, ph + .25), 0, 0)
            p['paw' + k] = (W(t, -16, 1, ph + .1), 0, 0)
            p['leg' + k] = (W(t, 28, 1, o), 0, 0)
            p['hock' + k] = (-pos(t, 30, 1, o - .25) + 6, 0, 0)
        p['chest'] = (W(t, 2.5, 2, .1), 0, W(t, 3))
        p['body'] = (W(t, -2, 2), 0, W(t, -3))
        p['neck'] = (W(t, -4, 2, .2), 0, 0)
        p['head'] = (W(t, 4, 2, .3), 0, 0)
        return merge(p, chainwave(tail, t, 9, 1, .15), {'tail': (-8, 0, 0)})
    loop(r, 'walk', .7, trot)
    rear = {'chest': (-12, 0, 0), 'neck': (-22, 0, 0), 'head': (-14, 0, 0), 'jaw': (38, 0, 0), 'armL': (-35, 0, 0), 'foreL': (30, 0, 0),
            'legL': (-14, 0, 0), 'legR': (-14, 0, 0), 'hockL': (18, 0, 0), 'hockR': (18, 0, 0), 'tail': (18, 0, 0)}
    bite = {'chest': (8, 0, 0), 'neck': (12, 0, 0), 'head': (6, 0, 0), 'jaw': (-4, 0, 0), 'armL': (-10, 0, 0), 'armR': (-40, 0, 0),
            'legL': (18, 0, 0), 'legR': (12, 0, 0), 'tail': (-14, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.32, rear), (.5, bite), (.72, merge(bite, {'jaw': (8, 0, 0)})), (1, {})], .5)
    curl = merge({'chest': (18, 0, 0), 'neck': (24, 0, 0), 'head': (14, 0, 0), 'jaw': (0, 0, 0)}, sides('arm', (40, 0, -10)), sides('fore', (-60, 0, 0)),
                 sides('leg', (-50, 0, 0)), sides('hock', (60, 0, 0)), {'tail': (-20, 40, 0), 'tail2': (0, 45, 0), 'tail3': (0, 40, 0), 'tail4': (0, 30, 0)})
    roar = {'chest': (-16, 0, 0), 'neck': (-34, 0, 0), 'head': (-20, 0, 0), 'jaw': (42, 0, 0), 'tail': (30, 0, 0), 'tail2': (10, 0, 0)}
    once(r, 'awaken', .7, [(0, curl), (.22, shake(curl, -6)), (.55, roar), (.75, shake(roar, 4, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- F2. Mourner

def mourner():
    r = Rig('fiend_mourner', 1102)
    skin = Mat('skin', 'a89eb2', 'skin')
    skind = Mat('skind', '7e7290', 'skin')
    veil = Mat('veil', '3a3046', 'tatter', rag=3)
    veild = Mat('veild', '2a2234', 'tatter', rag=4)
    robe = Mat('robe', '463a52', 'tatter', rag=3)
    nail = Mat('nail', 'd8d0c0', 'bone', ring=2)
    tear = Mat('tear', 'bfeaff', 'glow')
    sock, mouth = '120a14', '1c0c16'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 1.5, 13, 0))
        r.box('leg' + k, skind, s * 1.5, 6.5, 0, 2, 7, 2)
        r.bone('shin' + k, (s * 1.5, 7, 0), 'leg' + k)
        r.box('shin' + k, skind, s * 1.5, 1, .5, 2, 6, 2)
        r.box('shin' + k, skind, s * 1.5, 0, -.5, 2, 1, 3)
    r.bone('body', (0, 13, 0))
    r.box('body', robe, 0, 11.5, 0, 5, 3, 3)
    for n, piv, bx in [('skirtF', (0, 13.5, -1.6), (0, 4, -1.9, 6, 10, 1)), ('skirtB', (0, 13.5, 1.6), (0, 3, 1.9, 6, 11, 1))]:
        r.bone(n, piv, 'body'); r.box(n, robe, *bx)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('skirt' + k, (s * 3, 13.5, 0), 'body')
        r.box('skirt' + k, robe, s * 3.2, 5, 0, 1, 9, 3)
    r.bone('chest', (0, 14, 0), 'body')

    def torso(F):
        c = F.w // 2
        for j in range(1, F.h - 2, 2):
            for i in range(F.w):
                if i != c: F.px(i, j, -1.1)
        F.rect(c, 0, 1, F.h, .6)
    r.box('chest', skin, 0, 14, .3, 5, 7, 3, deco={'front': torso})
    r.box('chest', veil, 0, 19.5, .3, 8, 3, 5)
    r.box('chest', veild, 0, 15, 1.4, 7, 5, 1)
    r.bone('head', (0, 21.5, -.3), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, .5)
        F.px(1, 1, sock); F.px(3, 1, sock); F.px(0, 1, -1); F.px(4, 1, -1); F.px(2, 1, -.4)
        F.px(1, 2, tear); F.px(3, 2, tear); F.px(2, 2, -1.3)
        F.px(1, 3, (tear, -1)); F.px(3, 3, (tear, -1)); F.px(2, 3, mouth); F.px(0, 3, -1.2); F.px(4, 3, -1.2)
        F.px(1, 4, (tear, -2)); F.px(3, 4, (tear, -2)); F.px(2, 4, '3a1424'); F.px(0, 4, -.8); F.px(4, 4, -.8)
    r.box('head', skin, 0, 21.5, -.6, 5, 5, 4, deco={'front': face})
    r.box('head', veil, 0, 26, 0, 7, 2, 6)
    r.box('head', veil, 0, 27.5, .8, 5, 2, 5)
    r.box('head', veild, 0, 29.5, 1.8, 3, 2, 3)
    r.box('head', veild, 0, 31, 3, 1, 2, 2)
    for s in (-1, 1): r.box('head', veil, s * 3, 18, .3, 1, 9, 6)
    r.box('head', veil, 0, 25, -3.3, 7, 2, 1, deco={'front': lambda F: [F.px(i, F.h - 1, None) for i in range(1, F.w - 1, 2)]})
    r.bone('veilB', (0, 27, 3), 'head')
    r.box('veilB', veild, 0, 16, 3.3, 7, 11, 1)
    r.bone('veilB2', (0, 16, 3.3), 'veilB')
    r.box('veilB2', veild, 0, 7, 3.3, 8, 9, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 3.5, 20.5, .3), 'chest')
        r.box('arm' + k, skin, s * 3.7, 11.5, .3, 2, 9, 2)
        r.box('arm' + k, veil, s * 3.9, 16.5, .3, 3, 5, 3)
        r.bone('fore' + k, (s * 3.7, 12, .3), 'arm' + k)
        r.box('fore' + k, skind, s * 3.7, 2.5, .3, 2, 10, 2, deco={'front': lambda F: [F.px(0, j, -1) for j in range(2, F.h, 3)]})
        r.bone('hand' + k, (s * 3.7, 3, .3), 'fore' + k)
        r.box('hand' + k, skind, s * 3.7, 1, .3, 2, 2, 2)
        for dx, ln in ((-.5, 5), (.5, 6)): r.box('hand' + k, nail, s * 3.7 + dx, 1 - ln, -.2, 1, ln, 1)
        r.box('hand' + k, nail, s * 3.7 - s * 1.2, -2, -.2, 1, 3, 1)
    B = r.base
    B.update({'chest': (30, 0, 0), 'head': (-20, 0, 9), 'veilB': (-6, 0, 0), 'veilB2': (6, 0, 0), 'skirtB': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-22, 0, 7)); B['fore' + k] = (-6, 0, 0); B['hand' + k] = (-14, 0, 0)
    r.spring(['veilB', 'veilB2', 'skirtF', 'skirtB', 'skirtL', 'skirtR'], 1.8, .35, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 2.8, .35, (1, 0, 1), 25)

    def sob(t):
        sh = W(t, 1.6, 9) * max(0., wave(t, 1, .1)) ** 2
        return merge({'chest': (W(t, 2.5) + sh, 0, W(t, 1.5, 1, .3)), 'head': (W(t, -2) - sh * 1.4, W(t, 6, 1, .35), W(t, 4, 1, .2)),
                      'body': (0, 0, W(t, -1.2, 1, .3))}, sides('arm', (W(t, 3, 1, .25), 0, W(t, 2, 1, .4))), sides('fore', (W(t, -4, 1, .4), 0, 0)))
    loop(r, 'idle', 3.2, sob)

    def shamble(t):
        p = {'legL': (W(t, -24), 0, 0), 'legR': (W(t, 24), 0, 0), 'shinL': (pos(t, 30, 1, .25), 0, 0), 'shinR': (pos(t, 30, 1, .75), 0, 0),
             'chest': (W(t, 3, 2, .1), W(t, 6), W(t, -5)), 'head': (W(t, -3, 2, .2), W(t, -5), W(t, 6, 1, .15)), 'body': (0, 0, W(t, 3))}
        p.update({'armL': (W(t, 10, 1, .6) - 8, 0, 0), 'armR': (W(t, -10, 1, .6) - 8, 0, 0), 'foreL': (W(t, -8, 1, .7), 0, 0), 'foreR': (W(t, 8, 1, .7), 0, 0)})
        return p
    loop(r, 'walk', 1.4, shamble)
    up = merge(sides('arm', (-155, 0, 24)), sides('fore', (-18, 0, 0)), {'chest': (-18, 0, 0), 'head': (-22, 0, 0), 'body': (-4, 0, 0)})
    rake = merge(sides('arm', (-35, 0, -14)), sides('fore', (-30, 0, 0)), sides('hand', (-20, 0, 0)), {'chest': (14, 0, 0), 'head': (-4, 0, 0), 'body': (4, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.36, up), (.56, rake), (.74, rake), (1, {})], .56)
    huddle = merge(sides('arm', (-40, 0, -30)), sides('fore', (-80, 0, 0)), {'chest': (20, 0, 0), 'head': (24, 0, 0), 'veilB': (16, 0, 0)})
    wail = merge(sides('arm', (-150, 0, 40)), sides('fore', (-10, 0, 0)), {'chest': (-22, 0, 0), 'head': (-42, 0, 0)})
    once(r, 'awaken', .7, [(0, huddle), (.25, shake(huddle, 5)), (.58, wail), (.78, shake(wail, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- F3. Blood Leech

def blood_leech():
    r = Rig('fiend_blood_leech', 1103)
    flesh = Mat('flesh', '7a0e22', 'ring', belly='b4505a')
    fleshd = Mat('fleshd', '560a1a', 'ring', belly='9a3e48')
    lip = Mat('lip', '5a0c1a', 'skin')
    tooth = Mat('tooth', 'efe4cc', 'bone', ring=2)
    sac = Mat('sac', 'e8344e', 'glow')
    throat, deep, gum, ivory = '2a0408', '120204', '8a1a2a', 'efe4cc'
    r.bone('body', (0, 6, 3))
    r.box('body', flesh, 0, 0, 3, 12, 11, 8)
    sacdeco = {'top': lambda F: (F.px(0, 0, (sac, 2)), F.px(F.w - 1, F.h - 1, (sac, -1)))}
    r.box('body', sac, -3, 10.5, 2, 3, 2, 3, deco=sacdeco)
    r.box('body', sac, 3.5, 10.5, 5, 2, 2, 2, deco=sacdeco)
    r.box('body', flesh, 0, 11, 5.5, 2, 1, 2)
    r.bone('seg1', (0, 6, -1), 'body')
    r.box('seg1', flesh, 0, 0, -4, 11, 9, 6)
    r.box('seg1', sac, 2.5, 9, -4, 2, 1, 2)
    r.box('seg1', flesh, -1, 9, -3, 2, 1, 2)
    r.bone('head', (0, 5.5, -7), 'seg1')

    def maw(F):
        F.rect(0, 0, F.w, F.h, (lip, 0))
        for i in range(F.w):
            for j in range(F.h):
                if (i in (1, F.w - 2) and 1 <= j <= F.h - 2) or (j in (0, F.h - 1) and 2 <= i <= F.w - 3):
                    F.px(i, j, ivory if (i + j) % 2 == 0 else gum)
        F.rect(2, 1, F.w - 4, F.h - 2, throat)
        F.rect(3, 2, F.w - 6, F.h - 4, deep)
        for i, j in ((2, 1), (F.w - 3, F.h - 2), (2, F.h - 2), (F.w - 3, 1)): F.px(i, j, ivory)
        F.rect(F.w // 2 - 1, F.h // 2 - 1, 2, 2, '060102')
    r.box('head', flesh, 0, .5, -9.5, 9, 8, 5, deco={'front': maw})
    r.bone('lipT', (0, 8.5, -12), 'head')
    r.box('lipT', lip, 0, 8, -12.8, 7, 1, 2, deco={'bottom': lambda F: [F.px(i, F.h - 1, ivory if i % 2 == 0 else gum) for i in range(F.w)]})
    r.bone('lipB', (0, 1, -12), 'head')
    r.box('lipB', lip, 0, .5, -12.8, 7, 1, 2, deco={'top': lambda F: [F.px(i, 0, ivory if i % 2 == 0 else gum) for i in range(F.w)]})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('lip' + k, (s * 4, 4.5, -12), 'head')
        r.box('lip' + k, lip, s * 4, 1.5, -12.8, 1, 6, 2)
        r.box('lip' + k, tooth, s * 3.3, 3.5, -13.3, 1, 2, 1)
    r.box('lipT', tooth, 0, 7.3, -13.3, 1, 1, 1)
    r.box('lipB', tooth, 0, 1.5, -13.3, 1, 1, 1)
    prev = 'body'
    for k, (n, piv, w, h, d, m) in enumerate([('seg2', (0, 6, 7), 10, 9, 6, fleshd), ('seg3', (0, 5, 13), 8, 7, 6, fleshd),
                                               ('seg4', (0, 4, 19), 6, 5, 5, fleshd), ('seg5', (0, 3, 24), 4, 3, 4, fleshd)]):
        r.bone(n, piv, prev)
        r.box(n, m, 0, 0, piv[2] + d / 2, w, h, d)
        prev = n
    r.box('seg2', sac, -2, 9, 9.5, 2, 1, 2)
    r.box('seg2', flesh, 1, 9, 11, 2, 1, 2)
    r.box('seg3', flesh, 0, 7, 16, 2, 1, 2)
    r.box('seg5', lip, 0, 0, 28, 6, 1, 5)
    B = r.base
    B.update({'seg1': (-6, 0, 0), 'head': (-8, 0, 0), 'lipT': (-12, 0, 0), 'lipB': (10, 0, 0), 'lipL': (0, 10, 0), 'lipR': (0, -10, 0)})
    r.spring(['seg2', 'seg3', 'seg4', 'seg5'], 1.6, .3, (1, 1, 0), 30)
    r.spring(['lipT', 'lipB', 'lipL', 'lipR'], 3.5, .25, (1, 1, 0), 25)
    segs = ['head', 'seg1', 'body', 'seg2', 'seg3', 'seg4', 'seg5']

    def lips(a): return {'lipT': (-a, 0, 0), 'lipB': (a, 0, 0), 'lipL': (0, a, 0), 'lipR': (0, -a, 0)}

    def breathe(t):
        p = chainwave(segs, t, 2.2, 0, .14, 1, 0)
        return merge(p, lips(pos(t, 16, 2, .1)), {'head': (0, W(t, 10, 1, .3), 0), 'seg1': (0, W(t, 5, 1, .2), 0)})
    loop(r, 'idle', 2.2, breathe)

    def crawl(t):
        return merge(chainwave(segs, t, 9, 1, .16, 1, .1), chainwave(segs, t, 3, 0, .16, 2, 0), lips(pos(t, 10, 1, .3)))
    loop(r, 'walk', 1.0, crawl)
    rear = merge({'seg1': (-34, 0, 0), 'head': (-22, 0, 0), 'body': (-4, 0, 0), 'seg2': (6, 0, 0)}, lips(-8))
    lunge = merge({'seg1': (14, 0, 0), 'head': (8, 0, 0), 'body': (4, 0, 0), 'seg2': (-6, 0, 0)}, lips(62))
    clamp = merge({'seg1': (10, 0, 0), 'head': (12, 0, 0), 'body': (3, 0, 0)}, lips(-6))
    once(r, 'strike', .5, [(0, {}), (.32, rear), (.52, lunge), (.68, clamp), (.8, clamp), (1, {})])
    coil = {'seg1': (0, 55, 0), 'head': (-10, 50, 0), 'seg2': (0, -45, 0), 'seg3': (0, -50, 0), 'seg4': (0, -50, 0), 'seg5': (0, -45, 0)}
    rise = merge({'seg1': (-48, 0, 0), 'head': (-30, 0, 0), 'body': (-6, 0, 0)}, lips(60))
    once(r, 'awaken', .7, [(0, coil), (.25, shake(coil, 6, 1)), (.6, rise), (.8, merge(rise, lips(10))), (1, {})])
    return r


# ---------------------------------------------------------------- F4. Ivory Ghoul

def ivory_ghoul():
    r = Rig('fiend_ivory_ghoul', 1104)
    ivory = Mat('ivory', 'e2d9c0', 'skin')
    ivoryd = Mat('ivoryd', 'b6aa8e', 'skin')
    rib = Mat('rib', 'f2ecdc', 'bone', ring=3)
    club = Mat('club', 'e0d4b8', 'bone', ring=3)
    rag = Mat('rag', '584638', 'tatter', rag=2)
    claw = Mat('claw', '3a3028', 'bone', ring=2)
    eye = Mat('eye', 'ffcc55', 'glow')
    gap, tooth = '2a1e22', 'f6f0e0'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.5, 11, 1))
        r.box('leg' + k, ivory, s * 2.6, 5.5, .5, 3, 6, 3)
        r.bone('shin' + k, (s * 2.6, 6, 1.5), 'leg' + k)
        r.box('shin' + k, ivoryd, s * 2.6, 1, 2, 2, 5, 2)
        r.box('shin' + k, ivoryd, s * 2.6, 0, .5, 3, 1, 4)
        for dx in (-1, 0, 1): r.box('shin' + k, claw, s * 2.6 + dx, 0, -2, 1, 1, 1)
    r.bone('body', (0, 11, 1))
    r.box('body', ivoryd, 0, 9.5, 1, 6, 3, 4)
    r.bone('loin', (0, 11.5, -1.2), 'body')
    r.box('loin', rag, 0, 5, -1.5, 4, 6, 1)
    r.box('body', rag, 0, 10.5, 1, 7, 2, 5)
    r.bone('chest', (0, 12, 1), 'body')
    r.box('chest', ivoryd, 0, 12, 1.5, 4, 3, 3)

    def cage(F):
        c = F.w // 2
        for j in range(F.h):
            for i in range(F.w):
                if j == 0 or j == F.h - 1: continue
                F.px(i, j, (rib, -.6 * (i in (0, F.w - 1))) if j % 2 == 1 else gap)
            F.px(c, j, (rib, .5)); F.px(c - 1, j, (rib, -.3)) if j % 2 == 0 else None
        F.rect(0, 0, F.w, 1, .6)

    def cage_side(F):
        for j in range(1, F.h - 1):
            for i in range(F.w): F.px(i, j, (rib, -.4) if j % 2 == 1 else gap)
    r.box('chest', ivory, 0, 14.5, .5, 8, 7, 6, deco={'front': cage, 'left': cage_side, 'right': cage_side})
    for y in (15, 17, 19, 21): r.box('chest', rib, 0, y, 3.9, 1, 1, 1)
    for s in (-1, 1): r.box('chest', rib, s * 4.5, 19.5, .5, 3, 3, 4)
    r.bone('head', (0, 21, -1.5), 'chest')

    def skullface(F):
        F.rect(0, 0, F.w, 1, .8)
        F.px(0, 1, gap); F.px(1, 1, eye); F.px(3, 1, eye); F.px(4, 1, gap); F.px(2, 1, -1)
        F.px(1, 2, -1.4); F.px(3, 2, -1.4); F.px(2, 2, gap)
        for i in range(F.w): F.px(i, 3, tooth if i % 2 == 0 else gap)
    r.box('head', ivory, 0, 20.5, -3.5, 5, 4, 5, deco={'front': skullface})
    r.box('head', ivory, 0, 24.5, -3, 4, 1, 4)
    for s in (-1, 1): r.box('head', ivoryd, s * 3, 21.5, -3, 1, 2, 3)
    r.bone('jaw', (0, 21, -2), 'head')
    r.box('jaw', ivoryd, 0, 19, -4.5, 4, 2, 4, deco={'front': lambda F: [F.px(i, 0, tooth if i % 2 else gap) for i in range(F.w)],
                                                     'top': lambda F: F.rect(0, 0, F.w, F.h, '4a1a20')})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5, 21, .5), 'chest')
        r.box('arm' + k, ivory, s * 5.2, 14, .5, 2, 7, 2)
        r.bone('fore' + k, (s * 5.2, 14.5, .5), 'arm' + k)
        r.box('fore' + k, ivoryd, s * 5.2, 7.5, .5, 2, 7, 2)
        r.box('fore' + k, rib, s * 5.2, 13.5, 2, 1, 1, 1)
        r.bone('hand' + k, (s * 5.2, 8, .5), 'fore' + k)
        r.box('hand' + k, ivoryd, s * 5.2, 6, .5, 3, 2, 3)
        for dx in (-1, 0, 1): r.box('hand' + k, claw, s * 5.2 + dx, 3.5, -.5, 1, 3, 1)
    r.bone('club', (-5.2, 7, .5), 'handR')
    r.box('club', club, -5.2, -1, .5, 2, 9, 2)

    def knob(F):
        F.px(0, 0, -1); F.px(F.w - 1, F.h - 1, -1.5); F.px(1, 1, 1.2)
    r.box('club', club, -5.2, -5.5, .5, 5, 5, 5, deco={'front': knob, 'left': knob, 'right': knob, 'back': knob})
    for dx, dz, y in ((-2.8, 0, -3), (2.8, 0, -4.5), (0, -2.8, -2.5), (0, 2.8, -4), (-2.8, 0, -5), (0, -2.8, -4.5)): r.box('club', claw, -5.2 + dx, y, .5 + dz, 1, 1, 1)
    r.box('club', club, -5.2, 8, .5, 3, 1, 3)
    B = r.base
    B.update({'chest': (30, 0, 0), 'head': (-34, 0, 0), 'legL': (-12, 0, 0), 'legR': (-12, 0, 0), 'shinL': (16, 0, 0), 'shinR': (16, 0, 0),
              'armL': (-24, 0, 8), 'foreL': (-16, 0, 0), 'handL': (-10, 0, 0), 'armR': (-16, 0, -10), 'foreR': (-26, 0, 0), 'handR': (-48, 0, 0),
              'jaw': (8, 0, 0), 'loin': (-6, 0, 0)})
    r.spring(['loin'], 2, .3, (1, 0, 1), 30)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 25)
    r.spring(['handL', 'club'], 2.5, .4, (1, 0, 1), 20)

    def breath(t):
        tw = W(t, 1, 8) * (wave(t, 1, .55) > .85)
        return {'chest': (W(t, 3), 0, W(t, 1.5, 1, .25)), 'head': (W(t, -2.5, 1, .1), W(t, 9, 1, .5) + tw * 6, W(t, 6, 1, .3) + tw * 4),
                'jaw': (pos(t, 9, 1, .1), 0, 0), 'armL': (W(t, 3, 1, .3), 0, W(t, 2, 1, .3)), 'armR': (W(t, 2, 1, .35), 0, 0)}
    loop(r, 'idle', 2.6, breath)

    def lope(t):
        return {'legL': (W(t, -26), 0, 0), 'legR': (W(t, 26), 0, 0), 'shinL': (pos(t, 34, 1, .25), 0, 0), 'shinR': (pos(t, 34, 1, .75), 0, 0),
                'armL': (W(t, 24), 0, 0), 'foreL': (pos(t, -20, 1, .1), 0, 0), 'armR': (W(t, -10), 0, 0),
                'chest': (W(t, 3, 2, .1), W(t, -8), 0), 'head': (W(t, -3, 2, .2), W(t, 8), 0), 'body': (0, W(t, 5), W(t, 3, 1, .25))}
    loop(r, 'walk', 1.0, lope)
    wind = {'armR': (-168, 0, -16), 'foreR': (-8, 0, 0), 'handR': (30, 0, 0), 'chest': (-14, -16, 0), 'head': (10, 10, 0), 'armL': (-40, 0, 30),
            'legL': (-14, 0, 0), 'jaw': (25, 0, 0)}
    smash = {'armR': (-30, 0, 10), 'foreR': (-10, 0, 0), 'handR': (-20, 0, 0), 'chest': (12, 14, 0), 'head': (-10, -8, 0), 'armL': (20, 0, 20),
             'legL': (-30, 0, 0), 'legR': (16, 0, 0), 'jaw': (-6, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.36, wind), (.56, smash), (.76, smash), (1, {})], .56)
    crouch = merge({'chest': (22, 0, 0), 'head': (8, 0, 0)}, sides('leg', (-45, 0, 0)), sides('shin', (60, 0, 0)), sides('arm', (20, 0, 18)))
    rise = merge({'chest': (-22, 0, 0), 'head': (-30, 0, 0), 'jaw': (40, 0, 0)}, sides('arm', (-70, 0, 40)), {'foreR': (-20, 0, 0)})
    once(r, 'awaken', .7, [(0, crouch), (.25, shake(crouch, 5, 1)), (.58, rise), (.78, shake(rise, -5)), (1, {})])
    return r


# ---------------------------------------------------------------- F5. Glass Wraith

def glass_wraith():
    r = Rig('fiend_glass_wraith', 1105)
    glass = Mat('glass', 'a4c4ee', 'glass')
    glassd = Mat('glassd', '6c8cc6', 'glass')
    glassl = Mat('glassl', 'd2e8ff', 'glass')
    frame = Mat('frame', '3a4258', 'metal')
    core = Mat('core', 'f2fbff', 'glow')
    coreb = Mat('coreb', '8fd4ff', 'glow')
    void = '0e1424'
    r.bone('hover', (0, 16, 48))
    r.bone('body', (0, 15, 0), 'hover')
    r.box('body', glassd, 0, 12.5, 0, 4, 3, 3)
    shards = [(-2.5, -1.2, 7, 5), (0, -1.6, 8, 6), (2.5, -1.2, 6, 6), (-1.6, 1.4, 7, 5), (1.6, 1.4, 6, 6)]
    for q, (x, z, h1, h2) in enumerate(shards):
        a, b = 'shard%d' % q, 'shard%da' % q
        r.bone(a, (x, 13.5, z), 'body')
        r.box(a, glass if q % 2 else glassl, x, 13.5 - h1, z, 2, h1, 2)
        r.bone(b, (x, 13.5 - h1 + .5, z), a)
        r.box(b, glassl if q % 2 else glass, x, 13.5 - h1 + .5 - h2, z, 1, h2, 1)
    r.bone('chest', (0, 15.5, 0), 'body')
    r.box('chest', glassd, 0, 15.5, 1.8, 6, 7, 1)
    for s in (-1, 1):
        r.box('chest', glass, s * 3, 16, .2, 1, 6, 3)
        r.box('chest', glassl, s * 2.6, 16.5, -1.6, 1, 5, 1)
        r.box('chest', glassl, s * 4.2, 22.5, .3, 1, 3, 1)
        r.box('chest', glass, s * 3.4, 22, 1, 2, 2, 2)
    r.box('chest', glass, 0, 21.5, .3, 6, 1, 4)

    def jag(F):
        for i in range(F.w):
            for j in range(F.h - [0, 3, 1, 4, 2][(i + F.w) % 5], F.h): F.px(i, j, None)
        for j in range(0, F.h - 4, 3): F.px(F.w // 2, j, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('cloak' + k, (s * 2.2, 22.5, 2.2), 'chest')
        r.box('cloak' + k, glassd, s * 2.6, 7, 2.5, 4, 15, 1, deco={'front': jag, 'back': jag})
        r.bone('cloak' + k + '2', (s * 2.6, 7.5, 2.5), 'cloak' + k)
        r.box('cloak' + k + '2', glass, s * 2.8, 2.5, 2.5, 3, 5, 1, deco={'front': jag, 'back': jag})
    r.bone('core', (0, 19, 0), 'chest')
    r.box('core', frame, 0, 21, 0, 4, 1, 4)
    r.box('core', frame, 0, 17, 0, 4, 1, 4)
    r.box('core', frame, 0, 22, 0, 2, 1, 2)
    for dx, dz in ((-1.5, -1.5), (1.5, -1.5), (-1.5, 1.5), (1.5, 1.5)): r.box('core', frame, dx, 18, dz, 1, 3, 1)

    def flicker(F): F.rect(0, 0, F.w, F.h, core); F.px(0, F.h - 1, coreb); F.px(F.w - 1, 0, (core, 1))
    r.box('core', core, 0, 18, 0, 2, 3, 2, deco={'front': flicker, 'back': flicker, 'left': flicker, 'right': flicker})
    r.bone('head', (0, 22.5, 0), 'chest')

    def mask(F):
        F.rect(1, 1, F.w - 2, F.h - 2, void)
        F.px(1, 2, coreb); F.px(F.w - 2, 2, coreb); F.px(2, 2, (coreb, -1)); F.px(F.w - 3, 2, (coreb, -1))
        F.px(F.w // 2, 3, (glassd, -1))
    r.box('head', glass, 0, 22.5, -.3, 5, 5, 5, deco={'front': mask})
    for x, h, z in ((-2, 3, 0), (0, 4, 1), (2, 3, 0), (-1, 2, 2), (1, 2, -1.5)): r.box('head', glassl if h > 2 else glass, x, 27.5, z, 1, h, 1)
    r.box('head', glassd, 0, 23, 2.7, 4, 4, 1)
    r.box('head', glassl, 0, 22, -3.2, 3, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4, 21, 0), 'chest')
        r.box('arm' + k, glass, s * 4.8, 15.5, 0, 2, 5, 2)
        r.bone('fore' + k, (s * 4.8, 15.5, 0), 'arm' + k)
        r.box('fore' + k, glassl, s * 4.8, 10.5, 0, 1, 5, 1)
        for dx, h in ((-1, 4), (0, 5), (1, 3)): r.box('fore' + k, glass if dx else glassl, s * 4.8 + dx, 10.5 - h, -.5 + abs(dx) * .5, 1, h, 1)
    r.bone('orbit', (0, 18, 0), 'body')
    for q in range(5):
        a = math.radians(q * 72 + 10)
        r.box('orbit', glassl if q % 2 else glass, round(8.5 * math.cos(a) * 2) / 2, 17 + (q % 3), round(8.5 * math.sin(a) * 2) / 2, 1, 2 - (q % 2), 1)
    B = r.base
    B.update({'body': (6, 0, 0), 'head': (-4, 0, 0)})
    B.update(sides('cloak', (10, 0, 7)))
    for q, (x, z, _, _) in enumerate(shards): B['shard%d' % q] = (-10 if z < 0 else 10, 0, 12 if x > 0 else -12 if x < 0 else 0)
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-14, 0, 14)); B['fore' + k] = (-18, 0, 0)
    sh = ['shard%d' % q for q in range(5)] + ['shard%da' % q for q in range(5)] + ['cloakL', 'cloakR', 'cloakL2', 'cloakR2']
    r.spring(sh, 1.7, .3, (1, 0, 1), 35)
    r.spring(['foreL', 'foreR'], 2.4, .35, (1, 0, 1), 25)

    def drift(t):
        p = {'hover': (W(t, 2.4), 0, 0), 'body': (W(t, -1.5, 1, .1), 0, W(t, 3, 1, .25)), 'head': (W(t, 3, 1, .2), W(t, 10, 1, .6), W(t, -3, 1, .35)),
             'orbit': (0, 360 * t, 0), 'core': (0, -720 * t, 0), 'chest': (W(t, 1.5, 1, .15), 0, 0)}
        for q in range(5): p['shard%d' % q] = (W(t, 5, 2, q * .21), 0, W(t, 4, 1, q * .17))
        p.update(sides('arm', (W(t, 5, 1, .3), 0, W(t, 6, 1, .1))))
        return p
    loop(r, 'idle', 3.0, drift)

    def glide(t):
        p = {'hover': (W(t, 2, 2), 0, 0), 'body': (16, 0, W(t, 3)), 'head': (-14, 0, 0), 'orbit': (0, 360 * t, 0), 'core': (0, -720 * t, 0)}
        for q in range(5): p['shard%d' % q] = (24 + W(t, 7, 2, q * .2), 0, 0)
        p.update(sides('arm', (26 + W(t, 5, 1, .2), 0, 6)))
        return p
    loop(r, 'walk', 1.2, glide)
    spread = merge(sides('arm', (-125, 0, 52)), sides('fore', (-20, 0, 0)), {'chest': (-14, 0, 0), 'head': (-12, 0, 0), 'body': (-10, 0, 0)},
                   {'shard%d' % q: (-18, 0, 0) for q in range(5)})
    slash = merge(sides('arm', (-62, 0, -34)), sides('fore', (-30, 0, 0)), {'chest': (10, 0, 0), 'head': (-4, 0, 0), 'body': (8, 0, 0)},
                  {'shard%d' % q: (24, 0, 0) for q in range(5)})
    once(r, 'strike', .5, [(0, {}), (.34, spread), (.54, slash), (.74, slash), (1, {})], .54)
    shut = merge(sides('arm', (-90, 0, -60)), sides('fore', (-50, 0, 0)), {'chest': (20, 0, 0), 'head': (22, 0, 0), 'body': (6, 0, 0)},
                 {'shard%d' % q: (0, 0, (-28 if shards[q][0] > 0 else 28 if shards[q][0] < 0 else 0)) for q in range(5)})
    burst = merge(sides('arm', (-30, 0, 85)), {'chest': (-22, 0, 0), 'head': (-28, 0, 0), 'body': (-8, 0, 0)},
                  {'shard%d' % q: (-20 if shards[q][1] < 0 else 20, 0, (34 if shards[q][0] > 0 else -34 if shards[q][0] < 0 else 0)) for q in range(5)})
    once(r, 'awaken', .7, [(0, shut), (.3, shake(shut, 4)), (.55, burst), (.75, burst), (1, {})])
    return r


# ---------------------------------------------------------------- F6. Cinder Imp

def cinder_imp():
    r = Rig('fiend_cinder_imp', 1106)
    char = Mat('char', '3e322e', 'charred', cell=7, hot=.5)
    chard = Mat('chard', '2c2220', 'charred', cell=5, hot=.45)
    horn = Mat('horn', '1e1614', 'bone', ring=2)
    wing = Mat('wingm', '4a2a22', 'membrane')
    eye = Mat('eye', 'ffd84a', 'glow')
    flame = Mat('flame', 'ff9a1e', 'flame')
    ember = Mat('ember', 'ff6a1e', 'glow')
    tooth = 'e8d8b8'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2, 8, .5))
        r.box('leg' + k, char, s * 2.1, 4.5, 0, 2, 4, 3)
        r.bone('shin' + k, (s * 2.1, 5, 1), 'leg' + k)
        r.box('shin' + k, chard, s * 2.1, 1, 1.5, 2, 4, 2)
        r.box('shin' + k, chard, s * 2.1, 0, 0, 2, 1, 3)
        r.box('shin' + k, horn, s * 2.1, 0, -2, 1, 1, 1)
    r.bone('body', (0, 8, .5))
    r.box('body', char, 0, 7, .5, 5, 3, 4)
    for n, piv, d, z in [('tail', (0, 8, 2.5), 4, 4.5), ('tail2', (0, 8, 6.5), 4, 8.5), ('tail3', (0, 8, 10.5), 3, 12)]:
        r.bone(n, piv, 'body' if n == 'tail' else ('tail' if n == 'tail2' else 'tail2'))
        r.box(n, char if n == 'tail' else chard, 0, 7.5, z, 1, 1, d)
    r.bone('flame', (0, 8, 13.5), 'tail3')
    r.box('flame', ember, 0, 7, 13.5, 2, 2, 2)
    r.box('flame', flame, 0, 9, 13.5, 2, 2, 2)
    r.box('flame', flame, .5, 11, 13.5, 1, 2, 1)
    r.bone('chest', (0, 9.5, .5), 'body')

    def belly(F):
        c = F.w // 2
        F.rect(c - 1, 2, 3, 3, (char, .6), keep=True)
        F.px(c, 3, ember); F.px(c - 1, 4, (ember, -1))
    r.box('chest', char, 0, 9.5, 0, 6, 6, 5, deco={'front': belly})
    r.bone('head', (0, 15, -.5), 'chest')

    def face(F):
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, .5 - .35 * j - .4 * (i in (0, F.w - 1)))
        F.rect(0, 0, F.w, 1, -.6)
        F.px(3, 0, ember); F.px(3, 1, (ember, -1)); F.px(0, 3, (ember, -1)); F.px(6, 4, (ember, -1))
        F.rect(1, 1, 2, 1, (horn, 0)); F.rect(4, 1, 2, 1, (horn, 0))
        F.px(1, 2, eye); F.px(2, 2, (eye, 1)); F.px(4, 2, (eye, 1)); F.px(5, 2, eye)
        F.px(0, 2, -1); F.px(6, 2, -1); F.px(3, 2, -.3); F.px(3, 3, -1.4)
        F.px(2, 4, -1.2); F.px(4, 4, -1.2)
    r.box('head', char, 0, 16, -.5, 7, 5, 6, deco={'front': face})
    r.bone('jaw', (0, 16.5, 1), 'head')

    def grin(F):
        for i in range(F.w): F.px(i, 0, tooth if i % 2 == 0 else ember)
        F.rect(0, 1, F.w, 1, -1)
    r.box('jaw', chard, 0, 14.5, -1, 6, 2, 5, deco={'front': grin, 'top': lambda F: F.rect(0, 0, F.w, F.h, ember)})
    for s in (-1, 1):
        r.box('head', horn, s * 3.2, 20.5, 0, 2, 2, 2)
        r.box('head', horn, s * 4.5, 22, 1, 1, 2, 1)
        r.box('head', horn, s * 5, 23.5, 2, 1, 2, 1, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, 'c8a88a')})
        r.box('head', chard, s * 4.4, 18, 0, 2, 1, 1)
        r.box('head', chard, s * 5.2, 18.5, .5, 1, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 3.5, 14.5, .5), 'chest')
        r.box('arm' + k, char, s * 3.8, 10.5, .5, 2, 4, 2)
        r.bone('fore' + k, (s * 3.8, 11, .5), 'arm' + k)
        r.box('fore' + k, chard, s * 3.8, 7, .5, 2, 4, 2)
        for dx in (-.5, .5): r.box('fore' + k, horn, s * 3.8 + dx, 5, 0, 1, 2, 1)
        r.bone('wing' + k, (s * 2, 14, 2.5), 'chest')
        r.box('wing' + k, horn, s * 4, 14, 2.5, 4, 1, 1)
        r.box('wing' + k, wing, s * 4, 11, 2.6, 4, 3, 1)
        r.box('wing' + k, horn, s * 6.5, 14.5, 2.5, 1, 1, 1)
    B = r.base
    B.update({'chest': (8, 0, 0), 'head': (-8, 0, 0), 'tail': (28, 0, 0), 'tail2': (24, 0, 0), 'tail3': (18, 0, 0), 'flame': (-60, 0, 0),
              'legL': (-14, 0, 0), 'legR': (-14, 0, 0), 'shinL': (20, 0, 0), 'shinR': (20, 0, 0), 'jaw': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-14, 0, 12)); B['fore' + k] = (-34, 0, 0); B['wing' + k] = mirror(s, (0, 30, 24))
    r.spring(['tail', 'tail2', 'tail3', 'flame'], 2.4, .3, (1, 1, 1), 35)
    r.spring(['jaw'], 4, .3, (1, 0, 0), 20)
    r.spring(['wingL', 'wingR'], 3, .3, (0, 1, 1), 25)
    tail = ['tail', 'tail2', 'tail3']

    def fidget(t):
        hop = pos(t, 1, 2, .05) ** 3
        return merge({'chest': (W(t, 3, 2) - hop * 6, 0, W(t, 2, 1, .2)), 'head': (W(t, -3, 2, .1) + hop * 8, W(t, 12, 1, .4), W(t, 9, 2, .3)),
                      'jaw': (pos(t, 12, 4, .1), 0, 0), 'flame': (W(t, 10, 4), 0, W(t, 8, 3, .2)),
                      'legL': (-hop * 14, 0, 0), 'legR': (-hop * 14, 0, 0), 'shinL': (hop * 24, 0, 0), 'shinR': (hop * 24, 0, 0)},
                     chainwave(tail, t, 14, 1, .14), sides('wing', (0, 0, W(t, 14, 4))), sides('arm', (W(t, 6, 2, .2), 0, W(t, 4, 2))))
    loop(r, 'idle', 1.6, fidget)

    def scamper(t):
        return merge({'legL': (W(t, -36), 0, 0), 'legR': (W(t, 36), 0, 0), 'shinL': (pos(t, 40, 1, .25), 0, 0), 'shinR': (pos(t, 40, 1, .75), 0, 0),
                      'armL': (W(t, 30), 0, 0), 'armR': (W(t, -30), 0, 0), 'chest': (10 + W(t, 4, 2, .1), W(t, -6), 0), 'head': (-8 + W(t, -4, 2, .2), W(t, 6), 0),
                      'tail': (-18, 0, 0), 'flame': (40, 0, W(t, 10, 2))}, chainwave(tail, t, 12, 1, .15), sides('wing', (0, 0, W(t, 18, 2))))
    loop(r, 'walk', .6, scamper)
    cock = merge({'chest': (-18, -20, 0), 'head': (-6, 16, 0), 'armR': (-160, 0, -24), 'foreR': (-24, 0, 0), 'armL': (-30, 0, 20), 'jaw': (20, 0, 0)},
                 sides('leg', (-24, 0, 0)), sides('shin', (34, 0, 0)), sides('wing', (0, 0, 30)))
    swipe = merge({'chest': (14, 22, 0), 'head': (-12, -14, 0), 'armR': (-20, 0, 26), 'foreR': (-10, 0, 0), 'armL': (20, 0, 10), 'jaw': (34, 0, 0)},
                  {'legR': (-30, 0, 0), 'legL': (16, 0, 0)}, sides('wing', (0, 0, -20)))
    once(r, 'strike', .5, [(0, {}), (.3, cock), (.5, swipe), (.72, swipe), (1, {})], .5)
    ball = merge({'chest': (40, 0, 0), 'head': (24, 0, 0)}, sides('arm', (-60, 0, -40)), sides('fore', (-50, 0, 0)), sides('leg', (-55, 0, 0)),
                 sides('shin', (60, 0, 0)), sides('wing', (0, -40, -10)), {'tail': (-30, 50, 0), 'tail2': (0, 40, 0)})
    burst = merge({'chest': (-24, 0, 0), 'head': (-30, 0, 0), 'jaw': (38, 0, 0)}, sides('arm', (-140, 0, 50)), sides('wing', (0, 0, 45)), {'tail': (30, 0, 0)})
    once(r, 'awaken', .7, [(0, ball), (.3, shake(ball, -5)), (.5, burst), (.72, shake(burst, 4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- F7. Spire Gargoyle

def spire_gargoyle():
    r = Rig('fiend_spire_gargoyle', 1107)
    stone = Mat('stone', '5e566e', 'stone', moss='4e5a44')
    stoned = Mat('stoned', '433c52', 'stone', cell=4)
    stonel = Mat('stonel', '7a7290', 'stone')
    memb = Mat('gmemb', '3c3048', 'membrane')
    horn = Mat('horn', '28222f', 'bone', ring=2)
    claw = Mat('claw', 'cfc6d8', 'bone', ring=2)
    eye = Mat('eye', 'c27aff', 'glow')
    rune = Mat('rune', 'a466ff', 'glow')
    r.bone('hover', (0, 14, 52))
    r.bone('body', (0, 10, 2), 'hover')
    r.box('body', stone, 0, 7.5, 2, 6, 4, 5)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3, 9.5, 1.5), 'body')
        r.box('leg' + k, stone, s * 3.4, 6.5, -.5, 3, 3, 6)
        r.bone('shin' + k, (s * 3.4, 8, -2.5), 'leg' + k)
        r.box('shin' + k, stoned, s * 3.4, 1, -2, 2, 7, 3)
        r.bone('foot' + k, (s * 3.4, 1.5, -2), 'shin' + k)
        r.box('foot' + k, stoned, s * 3.4, 0, -2.5, 3, 2, 4)
        for dx in (-1, 0, 1): r.box('foot' + k, claw, s * 3.4 + dx, 0, -5.5, 1, 1, 2)
    for n, piv, w, d, z, par in [('tail', (0, 9, 4.5), 2, 5, 7, 'body'), ('tail2', (0, 9, 9.5), 1, 5, 12, 'tail'), ('tail3', (0, 9, 14.5), 1, 3, 16, 'tail2')]:
        r.bone(n, piv, par)
        r.box(n, stoned, 0, 9 - w / 2, z, w, w, d)
    r.box('tail3', stonel, 0, 8.5, 18, 3, 1, 2)
    r.box('tail3', stonel, 0, 8.5, 19.5, 1, 1, 1)
    r.bone('chest', (0, 11, 2), 'body')

    def sigil(F):
        c = F.w // 2
        for j in range(1, F.h - 1): F.px(c, j, (rune, -1 if j % 2 else 0))
        F.px(c - 1, 2, rune); F.px(c + 1, 2, rune); F.px(c - 2, 3, (rune, -1)); F.px(c + 2, 3, (rune, -1))
        F.px(c - 1, F.h - 3, (rune, -1)); F.px(c + 1, F.h - 3, (rune, -1))
        F.rect(0, 0, F.w, 1, 1.2)
    r.box('chest', stonel, 0, 11, 0, 9, 8, 6, deco={'front': sigil})
    for s in (-1, 1):
        r.box('chest', stoned, s * 5.5, 16.5, 0, 3, 3, 4)
        r.box('chest', horn, s * 5.5, 19.5, .5, 1, 2, 1)
    for z in (2.5, 4.5): r.box('chest', horn, 0, 19, z, 1, 2, 1)
    r.bone('head', (0, 18.5, -2), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, 1.4)
        F.rect(0, 1, F.w, 1, -1.2)
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye); F.px(0, 2, -1.6); F.px(F.w - 1, 2, -1.6)
        F.px(2, 2, (eye, -2)); F.px(F.w - 3, 2, (eye, -2))
    r.box('head', stone, 0, 17.5, -3.5, 6, 5, 5, deco={'front': face})

    def snout(F):
        F.px(1, 0, -1.6); F.px(F.w - 2, 0, -1.6)
        for i in range(F.w): F.px(i, F.h - 1, 'e8e0ee' if i % 2 == 0 else '1a1420')
    r.box('head', stone, 0, 17.5, -7, 4, 2, 3, deco={'front': snout})
    r.bone('jaw', (0, 18, -5), 'head')
    r.box('jaw', stoned, 0, 16.5, -7, 4, 1, 4, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, '2a1428'), [F.px(i, 0, 'e8e0ee') for i in range(0, F.w, 2)])})
    for s in (-1, 1):
        r.box('head', horn, s * 2.5, 22.5, -3, 1, 2, 1)
        r.box('head', horn, s * 2.5, 24, -1.5, 1, 1, 3)
        r.box('head', horn, s * 2.5, 24.5, .5, 1, 2, 1, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, 'a89cb8')})
        r.box('head', stonel, s * 3.5, 20, -2, 1, 2, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5.5, 17, 0), 'chest')
        r.box('arm' + k, stone, s * 5.8, 11, 0, 3, 6, 3)
        r.bone('fore' + k, (s * 5.8, 11.5, 0), 'arm' + k)
        r.box('fore' + k, stoned, s * 5.8, 5.5, 0, 2, 6, 2)
        r.box('fore' + k, stonel, s * 5.8, 4, -.5, 3, 2, 3)
        for dx in (-1, 0, 1): r.box('fore' + k, claw, s * 5.8 + dx, 2, -1.5, 1, 2, 1)
        a, b, c = 'wing' + k, 'wing' + k + '2', 'wing' + k + '3'
        r.bone(a, (s * 3, 18, 3), 'chest')
        r.box(a, stonel, s * 7, 17, 3, 8, 2, 2)
        r.box(a, memb, s * 7, 9, 3, 8, 8, 1)
        r.bone(b, (s * 11, 18, 3), a)
        r.box(b, stonel, s * 15.5, 17.5, 3, 9, 1, 1)
        r.box(b, memb, s * 15.5, 8, 3, 9, 9, 1)
        for q in range(2): r.box(b, stoned, s * (13.5 + q * 4), 10 + q * 2, 3.2, 1, 8 - q * 2, 1)
        r.box(b, horn, s * 11, 19, 3, 1, 2, 1)
        r.bone(c, (s * 20, 18, 3), b)
        r.box(c, stonel, s * 23, 17.5, 3, 6, 1, 1)
        r.box(c, memb, s * 22.5, 11, 3, 5, 7, 1)
        r.box(c, horn, s * 26.5, 17, 3, 1, 2, 1)
    B = r.base
    B.update({'chest': (26, 0, 0), 'head': (-30, 0, 0), 'tail': (-14, 0, 0), 'tail2': (14, 0, 0), 'tail3': (18, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-30, 0, 8)); B['fore' + k] = (-6, 0, 0)
        B['wing' + k] = mirror(s, (0, 28, 18)); B['wing' + k + '2'] = mirror(s, (0, 14, 8)); B['wing' + k + '3'] = mirror(s, (0, 10, -12))
    r.spring(['tail', 'tail2', 'tail3'], 1.8, .3, (1, 1, 0), 30)
    r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2'], 3, .3, (0, 1, 1), 22)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 20)

    def beat(t, amp=1.):
        # fast downstroke over the first 40%, slow recovery: a skewed flap curve
        u = t % 1
        f = math.cos(math.pi * u / .4) if u < .4 else -math.cos(math.pi * (u - .4) / .6)
        p = {}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -6 * f * amp, 30 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 0, 16 * math.cos(math.pi * ((u - .08) % 1) / .5) * amp if ((u - .08) % 1) < .5 else -16 * amp))
        p['hover'] = (-2.6 * f * amp, 0, 0)
        p['chest'] = (2.5 * f * amp, 0, 0)
        return p

    def idle(t):
        return merge(beat(t), {'head': (W(t, 3), W(t, 14, 1, .3), W(t, 4, 1, .1)), 'tail': (W(t, 4, 1, .2), W(t, 10, 1, .4), 0), 'jaw': (pos(t, 6, 1, .6), 0, 0)},
                     sides('arm', (W(t, 4, 1, .3), 0, 0)))
    loop(r, 'idle', 1.4, idle)

    def fly(t):
        return merge(beat(t, 1.25), {'body': (18, 0, 0), 'head': (-16, 0, 0), 'tail': (10, W(t, 6), 0)}, sides('arm', (30, 0, 6)), sides('leg', (30, 0, 0)))
    loop(r, 'walk', .8, fly)
    rearup = merge({'chest': (-18, 0, 0), 'head': (-10, 0, 0), 'jaw': (36, 0, 0), 'body': (-10, 0, 0)}, sides('arm', (-155, 0, 26)), sides('fore', (-20, 0, 0)),
                   sides('wing', (0, -14, 58)), sides('wing', (0, 0, 0)))
    rake = merge({'chest': (16, 0, 0), 'head': (-14, 0, 0), 'jaw': (8, 0, 0), 'body': (8, 0, 0)}, sides('arm', (-40, 0, -14)), sides('fore', (-30, 0, 0)),
                 sides('wing', (0, 10, -34)))
    once(r, 'strike', .5, [(0, {}), (.34, rearup), (.54, rake), (.74, rake), (1, {})], .54)
    wrap = merge({'chest': (24, 0, 0), 'head': (30, 0, 0)}, sides('wing', (0, -70, -14)), {'wingL2': (0, -55, 0), 'wingR2': (0, 55, 0)},
                 sides('arm', (-70, 0, -30)))
    spread = merge({'chest': (-24, 0, 0), 'head': (-34, 0, 0), 'jaw': (40, 0, 0)}, sides('wing', (0, 4, 60)), {'wingL2': (0, 0, 18), 'wingR2': (0, 0, -18)},
                   sides('arm', (-30, 0, 40)))
    once(r, 'awaken', .7, [(0, wrap), (.3, shake(wrap, 4)), (.58, spread), (.78, shake(spread, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- F8. Frost Wight

def frost_wight():
    r = Rig('fiend_frost_wight', 1108)
    arm = Mat('iarmor', '8ea6bc', 'metal')
    armd = Mat('iarmord', '5c7390', 'metal')
    rime = Mat('rime', 'cfeafa', 'ice')
    cape = Mat('fcape', '2e3a52', 'tatter', rag=4)
    leather = Mat('leather', '3a3440', 'leather')
    beard = Mat('beard', 'd8eef8', 'hair')
    blade = Mat('rimeblade', '9cdcff', 'ice')
    runeM = Mat('frune', '9adfff', 'glow')
    eye = Mat('eye', 'bff4ff', 'glow')
    void = '0e1420'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.2, 15, 0))
        r.box('leg' + k, armd, s * 2.2, 8, 0, 3, 7, 3)
        r.bone('shin' + k, (s * 2.2, 8.5, 0), 'leg' + k)
        r.box('shin' + k, arm, s * 2.2, .5, 0, 3, 8, 3)
        r.box('shin' + k, armd, s * 2.2, 0, -.5, 3, 2, 4)
        r.box('shin' + k, rime, s * 2.2, 6.5, -1.8, 3, 2, 1)
    r.bone('body', (0, 15, 0))
    r.box('body', armd, 0, 13, 0, 7, 3, 4)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('tasset' + k, (s * 2.2, 14, -1.8), 'body')
        r.box('tasset' + k, arm, s * 2.2, 9, -2.2, 3, 5, 1, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, rime)})
    r.bone('chest', (0, 16, 0), 'body')

    def plate(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, 1.2 if j % 2 else .6); F.px(c - 1, j, -.8)
        F.rect(0, 0, F.w, 1, rime); F.px(1, 1, rime); F.px(F.w - 2, 1, rime); F.px(3, 1, rime)
        F.px(c, 4, runeM); F.px(c - 1, 5, (runeM, -1)); F.px(c, 6, (runeM, -1))
    r.box('chest', arm, 0, 16, 0, 8, 9, 5, deco={'front': plate})
    for s in (-1, 1):
        r.box('chest', arm, s * 5, 22.5, 0, 4, 3, 5, deco={'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i + j) % 2 == 0]})
        r.box('chest', rime, s * 5.5, 25.5, 0, 1, 3, 1)
        r.box('chest', rime, s * 6.5, 25, 1, 1, 2, 1)
        r.box('chest', rime, s * 4.5, 25.5, 1.5, 1, 2, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('cape' + k, (s * 2.5, 24.5, 2.6), 'chest')
        r.box('cape' + k, cape, s * 2.5, 12.5, 2.8, 5, 12, 1)
        r.bone('cape' + k + '2', (s * 2.5, 12.5, 2.8), 'cape' + k)
        r.box('cape' + k + '2', cape, s * 2.7, 1.5, 2.8, 6, 11, 1)
    r.bone('head', (0, 25, 0), 'chest')

    def helm(F):
        F.rect(0, 0, F.w, 1, rime)
        F.rect(1, 2, F.w - 2, 1, void); F.rect(F.w // 2 - 1 + F.w % 2, 2, 1, 4, void) if False else F.rect(F.w // 2 - 1, 3, 2, 3, void)
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye); F.px(2, 2, (eye, -2)); F.px(F.w - 3, 2, (eye, -2))
        F.px(0, 1, rime); F.px(F.w - 1, 1, (rime, -1))
    r.box('head', arm, 0, 25, 0, 6, 7, 6, deco={'front': helm, 'top': lambda F: F.rect(0, 0, F.w, F.h, rime)})
    for x, h in ((-2, 3), (0, 4), (2, 3)): r.box('head', rime, x, 32, -.5, 1, h, 1)
    r.box('head', rime, -1, 32, 1, 1, 2, 1)
    r.box('head', rime, 1, 32, 1.5, 1, 2, 1)
    r.bone('beard', (0, 26, -3), 'head')

    def icicles(F):
        for i in range(F.w):
            for j in range(F.h - 1 - (i % 2) * 2, F.h): F.px(i, j, None)
    r.box('beard', beard, 0, 21.5, -3.4, 4, 5, 1, deco={'front': icicles, 'back': icicles})
    r.box('beard', rime, -1, 19.5, -3.4, 1, 2, 1)
    r.box('beard', rime, .5, 18.5, -3.4, 1, 3, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5, 23, 0), 'chest')
        r.box('arm' + k, armd, s * 5.2, 17, 0, 3, 6, 3)
        r.bone('fore' + k, (s * 5.2, 17.5, 0), 'arm' + k)
        r.box('fore' + k, arm, s * 5.2, 11.5, 0, 3, 6, 3)
        r.box('fore' + k, armd, s * 5.2, 12, 0, 4, 2, 4, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, rime)})
        r.bone('hand' + k, (s * 5.2, 11.5, 0), 'fore' + k)
        r.box('hand' + k, leather, s * 5.2, 9.5, 0, 3, 2, 3)
    r.bone('sword', (-5.2, 10.5, 0), 'handR')
    r.box('sword', leather, -5.2, 8, 0, 1, 4, 1)
    r.box('sword', rime, -5.2, 12, 0, 1, 1, 1)
    r.box('sword', armd, -5.2, 7, 0, 1, 1, 6, deco={'left': lambda F: F.px(F.w // 2, 0, runeM)})
    r.box('sword', rime, -5.2, 6.5, -3.5, 1, 2, 1)
    r.box('sword', rime, -5.2, 6.5, 3.5, 1, 2, 1)

    def fuller(F):
        for j in range(F.h):
            F.px(0, j, 2.2); F.px(F.w - 1, j, -.6)
            if 1 < j < F.h - 3: F.px(F.w // 2, j, (runeM, -1) if j % 3 else runeM)
    r.box('sword', blade, -5.2, -13, 0, 1, 20, 3, deco={'left': fuller, 'right': fuller})
    r.box('sword', blade, -5.2, -14, 0, 1, 1, 1)
    B = r.base
    B.update({'armR': (-8, 0, -4), 'foreR': (-50, 0, 0), 'handR': (-8, 0, 0), 'armL': (-6, 0, 8), 'foreL': (-22, 0, 0), 'head': (4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['cape' + k] = mirror(s, (6, 0, 5)); B['cape' + k + '2'] = mirror(s, (4, 0, 2))
    r.spring(['capeL', 'capeR', 'capeL2', 'capeR2', 'tassetL', 'tassetR'], 1.6, .35, (1, 0, 1), 35)
    r.spring(['beard'], 2.6, .3, (1, 0, 1), 25)

    def stand(t):
        return merge({'chest': (W(t, 1.8), W(t, 2, 1, .3), 0), 'head': (W(t, -1.5, 1, .1), W(t, 8, 1, .4), W(t, 2, 1, .2)),
                      'body': (0, 0, W(t, 1.2, 1, .25)), 'legL': (0, 0, W(t, -1.2, 1, .25)), 'legR': (0, 0, W(t, -1.2, 1, .25)),
                      'sword': (W(t, 3, 1, .2), 0, 0)}, sides('cape', (W(t, 3, 1, .2), 0, W(t, 2, 1, .5))), sides('arm', (W(t, 2, 1, .3), 0, W(t, 1.5))))
    loop(r, 'idle', 3.2, stand)

    def march(t):
        return merge({'legL': (W(t, -24), 0, 0), 'legR': (W(t, 24), 0, 0), 'shinL': (pos(t, 30, 1, .25), 0, 0), 'shinR': (pos(t, 30, 1, .75), 0, 0),
                      'armL': (W(t, 16), 0, 0), 'armR': (W(t, -6), 0, 0), 'chest': (3 + W(t, 2, 2, .1), W(t, 7), 0), 'head': (W(t, -2, 2, .2), W(t, -6), 0),
                      'tassetL': (pos(t, 20, 1, .5), 0, 0), 'tassetR': (pos(t, 20, 1, 0), 0, 0), 'body': (0, W(t, -4), W(t, 2, 1, .25))},
                     sides('cape', (14, 0, 0)))
    loop(r, 'walk', 1.3, march)
    over = {'armR': (-170, 0, -15), 'foreR': (40, 0, 0), 'handR': (-30, 0, 0), 'armL': (-150, 0, -25), 'foreL': (40, 0, 0), 'chest': (-16, -14, 0),
            'head': (-10, 8, 0), 'legL': (-18, 0, 0)}
    cleave = {'armR': (-34, 0, -5), 'foreR': (12, 0, 0), 'handR': (0, 0, 0), 'armL': (-36, 0, -20), 'chest': (16, 16, 0), 'head': (-14, -8, 0),
              'legR': (-26, 0, 0), 'legL': (22, 0, 0), 'shinL': (10, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.36, over), (.56, cleave), (.76, cleave), (1, {})], .56)
    bowed = merge({'chest': (20, 0, 0), 'head': (30, 0, 0)}, sides('arm', (14, 0, -6)), sides('cape', (-12, 0, 0)))
    once(r, 'awaken', .7, [(0, bowed), (.22, shake(bowed, 3, 2)), (.36, shake(bowed, -3, 2)), (.62, merge({'chest': (-14, 0, 0), 'head': (-26, 0, 0)},
                                                                                                     sides('arm', (-30, 0, 24)))), (1, {})])
    return r


# ---------------------------------------------------------------- F9. Ash Revenant

def ash_revenant():
    r = Rig('fiend_ash_revenant', 1109)
    ash = Mat('ash', '8a8f99', 'ash', ember=True)
    ashd = Mat('ashd', '5e626c', 'ash')
    smoulder = Mat('smoulder', '4a4448', 'charred', cell=5, hot=.35)
    cbone = Mat('cbone', '2e2a2c', 'bone', ring=3)
    rib = Mat('rib', '6a5c54', 'bone', ring=3)
    eye = Mat('eye', 'ff6a2a', 'glow')
    ember = Mat('ember', 'ff7a2a', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3.5, 13, 1))
        r.box('leg' + k, ash, s * 3.6, 7.5, 1, 5, 6, 5)
        r.bone('shin' + k, (s * 3.6, 8, 1), 'leg' + k)
        r.box('shin' + k, ashd, s * 3.6, 1, 1, 4, 7, 4)
        r.box('shin' + k, ashd, s * 3.6, 0, 0, 5, 2, 6)
        r.box('shin' + k, cbone, s * 3.6, 5, -1.2, 2, 2, 1)
    r.bone('body', (0, 13, 1))
    r.box('body', smoulder, 0, 10.5, 1, 9, 4, 6)
    r.bone('chest', (0, 14, 1), 'body')

    def ribs(F):
        # a torn cavity in the ash shows the charred ribcage and the embers banked inside
        c = F.w // 2
        for j in range(2, F.h - 1):
            half = min(4, 1 + j) if j < F.h - 3 else 3
            for i in range(c - half, c + half):
                F.px(i, j, '1a1214')
                if j % 2 == 0 and abs(i - c + .5) > .5: F.px(i, j, (rib, -.5 * (abs(i - c + .5) > 2.5)))
                elif (i * 3 + j * 5) % 7 == 0: F.px(i, j, ember)
                elif (i + j) % 4 == 0: F.px(i, j, '5e200e')
            F.px(c - half - 1, j, 1.2); F.px(c + half, j, -1.2)
        F.rect(c - 1, 2, 2, F.h - 4, (rib, .4))
    r.box('chest', ash, 0, 14, .5, 12, 10, 8, deco={'front': ribs})
    r.box('chest', ashd, 0, 24, 1.5, 10, 3, 7)
    for z in (1, 3, 5): r.box('chest', cbone, 0, 26.5, z, 1, 2, 1)
    for s in (-1, 1):
        r.box('chest', ash, s * 7.5, 20, .5, 5, 5, 6)
        r.box('chest', ashd, s * 7, 25, 0, 2, 1, 2)
        r.box('chest', ashd, s * 8.5, 25, 1.5, 1, 1, 2)
        r.box('chest', cbone, s * 4, 23.5, -3.6, 3, 1, 1)
    r.bone('head', (0, 22, -3), 'chest')

    def skull(F):
        F.rect(0, 0, F.w, F.h, cbone)
        F.rect(0, 0, F.w, 1, (ash, 0))
        F.px(1, 2, '120a08'); F.px(F.w - 2, 2, '120a08')
        F.px(1, 1, (cbone, -1)); F.px(F.w - 2, 1, (cbone, -1))
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye); F.px(2, 2, (eye, -2)); F.px(F.w - 3, 2, (eye, -2))
        F.px(F.w // 2, 3, '120a08'); F.px(F.w // 2 - 1, 3, (cbone, -1))
        for i in range(F.w): F.px(i, F.h - 1, 'd8ccb4' if i % 2 else '120a08')
        F.px(0, 3, (ash, -1)); F.px(F.w - 1, 4, (ash, -1))
    r.box('head', ash, 0, 21, -5.5, 6, 6, 5, deco={'front': skull})
    r.bone('jaw', (0, 22, -5), 'head')
    r.box('jaw', cbone, 0, 19.5, -6.5, 5, 2, 4, deco={'front': lambda F: [F.px(i, 0, 'd8ccb4' if i % 2 == 0 else '120a08') for i in range(F.w)],
                                                      'top': lambda F: F.rect(0, 0, F.w, F.h, ember)})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 7.5, 23, .5), 'chest')
        r.box('arm' + k, ash, s * 8.5, 14.5, .5, 5, 8, 5)
        r.bone('fore' + k, (s * 8.5, 15, .5), 'arm' + k)
        r.box('fore' + k, ashd, s * 8.5, 7, .5, 5, 8, 5)
        r.box('fore' + k, cbone, s * 8.5, 13, 3.4, 1, 1, 3)
        r.box('fore' + k, cbone, s * 8.5 + s * 2.6, 9, .5, 1, 4, 1)
        r.bone('fist' + k, (s * 8.5, 7.5, .5), 'fore' + k)

        def knuck(F):
            for i in range(F.w): F.px(i, 0, (cbone, 1) if i % 2 == 0 else (cbone, -1))
            F.px(F.w // 2, 2, ember)
        r.box('fist' + k, smoulder, s * 8.5, 2, .5, 6, 5, 6, deco={'front': knuck})
    B = r.base
    B.update({'chest': (18, 0, 0), 'head': (-20, 0, 0), 'jaw': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-8, 0, 10)); B['fore' + k] = (-14, 0, 0)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 25)
    r.spring(['fistL', 'fistR'], 2.4, .4, (1, 0, 1), 18)

    def heave(t):
        cr = W(t, .7, 7) * (wave(t, 1, .3) > .6)
        return merge({'chest': (W(t, 3), 0, cr), 'head': (W(t, -2, 1, .1), W(t, 8, 1, .35), W(t, 3, 1, .1) + cr * 2), 'jaw': (pos(t, 7, 1, .1), 0, 0)},
                     sides('arm', (W(t, 2, 1, .2), 0, W(t, 3))), {'body': (0, 0, W(t, 1, 1, .3))})
    loop(r, 'idle', 3.0, heave)

    def lumber(t):
        return {'legL': (W(t, -20), 0, 0), 'legR': (W(t, 20), 0, 0), 'shinL': (pos(t, 24, 1, .25), 0, 0), 'shinR': (pos(t, 24, 1, .75), 0, 0),
                'armL': (W(t, 18), 0, 0), 'armR': (W(t, -18), 0, 0), 'chest': (W(t, 2.5, 2, .1), W(t, 8), W(t, -3)), 'head': (W(t, -2, 2, .2), W(t, -6), 0),
                'body': (0, W(t, -4), W(t, 4))}
    loop(r, 'walk', 1.5, lumber)
    lift = merge(sides('arm', (-172, 0, 6)), sides('fore', (-20, 0, 0)), {'chest': (-18, 0, 0), 'head': (-10, 0, 0), 'jaw': (25, 0, 0), 'body': (-4, 0, 0)})
    hammer = merge(sides('arm', (-56, 0, -4)), sides('fore', (-8, 0, 0)), {'chest': (22, 0, 0), 'head': (-20, 0, 0), 'jaw': (32, 0, 0), 'body': (4, 0, 0)},
                   sides('leg', (-12, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.38, lift), (.58, hammer), (.78, hammer), (1, {})], .58)
    slump = merge({'chest': (30, 0, 0), 'head': (22, 0, 0)}, sides('arm', (40, 0, 14)), sides('fore', (6, 0, 0)))
    rise = merge({'chest': (-24, 0, 0), 'head': (-42, 0, 0), 'jaw': (42, 0, 0)}, sides('arm', (-80, 0, 60)), sides('fore', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, slump), (.3, shake(slump, -6)), (.6, rise), (.78, shake(rise, 4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- F10. Dune Flagellant

def dune_flagellant():
    r = Rig('fiend_dune_flagellant', 1110)
    robe = Mat('robe', 'd8ccb0', 'dune')
    robed = Mat('robed', 'b4a486', 'dune', rag=2)
    hood = Mat('hood', 'cdbf9e', 'cloth')
    skin = Mat('skin', 'b48664', 'skin')
    mask = Mat('mask', 'e0b040', 'gold')
    rope = Mat('rope', '9a7446', 'wood')
    iron = Mat('iron', '5a5650', 'metal')
    spike = Mat('spike', '8e8a84', 'bone', ring=2)
    eye = Mat('eye', 'ffe08a', 'glow')
    scar, scard, void = 'a83a2c', '6e1e18', '1a120c'

    def lashes(F):
        for q, (i0, j0) in enumerate([(0, 1), (1, 3), (0, 5), (2, 0)]):
            for t in range(F.w):
                i, j = i0 + t, j0 + (t * (1 if q % 2 else -1)) // 2
                if 0 <= i < F.w and 0 <= j < F.h: F.px(i, j, scar if t % 3 else scard)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 1.6, 13, 0))
        r.box('leg' + k, robed, s * 1.6, 6.5, 0, 2, 7, 2)
        r.bone('shin' + k, (s * 1.6, 7, 0), 'leg' + k)
        r.box('shin' + k, skin, s * 1.6, .5, 0, 2, 7, 2, deco={'front': lashes})
        r.box('shin' + k, robed, s * 1.6, 4, 0, 3, 2, 3)
        r.box('shin' + k, rope, s * 1.6, 0, -.5, 2, 1, 3)
    r.bone('body', (0, 13, 0))
    r.box('body', robe, 0, 11.5, 0, 6, 3, 4)
    r.box('body', rope, 0, 13, 0, 7, 1, 5, deco={'front': lambda F: F.px(F.w // 2 + 1, 0, 1.5)})
    r.bone('cord', (1.5, 13, -2.6), 'body')
    r.box('cord', rope, 1.5, 8.5, -2.6, 1, 5, 1)
    r.box('cord', iron, 1.5, 7.5, -2.6, 1, 1, 1)
    for n, piv, bx in [('robeF', (0, 13, -1.8), (0, 2, -2.2, 6, 11, 1)), ('robeB', (0, 13, 1.8), (0, 1, 2.2, 6, 12, 1))]:
        r.bone(n, piv, 'body'); r.box(n, robe, *bx)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('robe' + k, (s * 3, 13, 0), 'body')
        r.box('robe' + k, robed, s * 3.2, 2.5, 0, 1, 10, 4)
    r.bone('chest', (0, 14, 0), 'body')

    def back(F):
        F.rect(0, 0, F.w, F.h, skin)
        lashes(F)
        for j in range(F.h): F.px(0 if j % 2 else 1, j, (robe, 0))
    r.box('chest', robe, 0, 14.5, 0, 6, 8, 4, deco={'back': back})
    r.box('chest', robe, 2, 21.5, 0, 3, 2, 5)
    r.box('chest', robed, -1, 16, -2.2, 3, 6, 1)
    for q in range(5): r.box('chest', rope, -2.5 + q * 1.2, 21 - q * 1.3, -2.4, 1, 1, 1)
    r.bone('head', (0, 22.5, 0), 'chest')

    def hood_front(F):
        F.rect(1, 1, F.w - 2, F.h - 1, void)
        F.rect(0, 0, F.w, 1, 1)
    r.box('head', hood, 0, 22, .3, 6, 7, 6, deco={'front': hood_front})

    def face(F):
        F.rect(0, 0, F.w, F.h, (mask, 0))
        F.px(0, 1, eye); F.px(F.w - 1, 1, eye); F.px(1, 1, '2a1a08'); F.px(F.w - 2, 1, '2a1a08')
        F.px(F.w // 2 - 1, 0, (mask, 2)); F.px(F.w // 2, 0, (mask, 2))
        F.px(F.w // 2 - 1, 2, (mask, -1.4)); F.px(F.w // 2, 2, (mask, -.6))
        F.rect(1, 3, F.w - 2, 1, (mask, -1)); F.px(F.w // 2, 4, (mask, -2))
        F.px(0, 4, None); F.px(F.w - 1, 4, None)
    r.box('head', mask, 0, 22.5, -2.6, 4, 5, 1, deco={'front': face})
    r.box('head', mask, 0, 27.5, -2.6, 2, 1, 1, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, (mask, 2))})
    r.box('head', hood, 0, 29, 1, 4, 2, 4)
    r.box('head', hood, 0, 30.5, 2.5, 2, 2, 2)
    r.bone('cowl', (0, 24, 3.3), 'head')
    r.box('cowl', robed, 0, 16.5, 3.4, 6, 7, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4, 21.5, 0), 'chest')
        r.box('arm' + k, skin, s * 4.1, 15.5, 0, 2, 6, 2, deco={'front': lashes, 'back': lashes})
        if s > 0: r.box('arm' + k, robe, s * 4.2, 18, 0, 3, 4, 3)
        r.bone('fore' + k, (s * 4.1, 16, 0), 'arm' + k)
        r.box('fore' + k, skin, s * 4.1, 10.5, 0, 2, 6, 2, deco={'front': lashes})
        r.box('fore' + k, robed, s * 4.1, 11, 0, 3, 2, 3)
        r.bone('hand' + k, (s * 4.1, 11, 0), 'fore' + k)
        r.box('hand' + k, skin, s * 4.1, 9, 0, 2, 2, 2)
    r.bone('flail', (-4.1, 10, 0), 'handR')
    r.box('flail', rope, -4.1, 8, 0, 1, 6, 1)
    r.box('flail', iron, -4.1, 7, 0, 1, 1, 1)
    r.box('flail', mask, -4.1, 14, 0, 1, 1, 1)
    r.bone('chain1', (-4.1, 7.5, 0), 'flail')
    r.box('chain1', iron, -4.1, 4.5, 0, 1, 3, 1)
    r.bone('chain2', (-4.1, 4.5, 0), 'chain1')
    r.box('chain2', iron, -4.1, 1.5, 0, 1, 3, 1)
    r.bone('ball', (-4.1, 1.5, 0), 'chain2')
    r.box('ball', iron, -4.1, -1.5, 0, 3, 3, 3, deco={'front': lambda F: (F.px(0, 0, 1.4), F.px(2, 2, -1.5))})
    for dx, y, dz in ((-2, -.5, 0), (2, -.5, 0), (0, -.5, -2), (0, -.5, 2), (0, -2.5, 0)): r.box('ball', spike, -4.1 + dx, y, dz, 1, 1, 1)
    r.bone('beads', (4.1, 9, 0), 'handL')
    for q in range(4): r.box('beads', rope if q % 2 else spike, 4.1, 8 - q, -.5, 1, 1, 1)
    r.box('beads', mask, 4.1, 3.5, -.5, 1, 1, 1)
    B = r.base
    B.update({'chest': (10, 0, 0), 'head': (8, 0, 0), 'armR': (-16, 0, -8), 'foreR': (-44, 0, 0), 'chain1': (60, 0, 0),
              'armL': (-26, 0, 10), 'foreL': (-54, 0, 0), 'handL': (-10, 0, 0), 'beads': (80, 0, 0)})
    r.spring(['chain1', 'chain2', 'ball'], 1.6, .2, (1, 0, 1), 70)
    r.spring(['robeF', 'robeB', 'robeL', 'robeR', 'cowl', 'cord'], 1.8, .35, (1, 0, 1), 35)
    r.spring(['beads'], 2.2, .25, (1, 0, 1), 40)
    lash = [(0, {}), (.18, {'armR': (-60, 0, -20), 'foreR': (-50, 0, 0), 'chest': (-3, -6, 0)}),
            (.32, {'armR': (-150, 0, -34), 'foreR': (-40, 0, 0), 'chest': (-6, -10, 0), 'head': (-4, 0, 0)}),
            (.4, {'armR': (-196, 0, -16), 'foreR': (-70, 0, 0), 'chest': (2, 8, 0), 'head': (2, 0, 0)}),
            (.46, {'armR': (-190, 0, -14), 'foreR': (-74, 0, 0), 'chest': (14, 4, 4), 'head': (-14, 0, 0)}),
            (.62, {'armR': (-110, 0, -20), 'foreR': (-50, 0, 0), 'chest': (6, 0, 0), 'head': (4, 0, 0)}), (.9, {}), (1, {})]
    r.clip('idle', 3.2, lash, True, lambda t: {'chest': (W(t, 1.5, 1, .7), 0, 0), 'head': (0, W(t, 5, 1, .3), 0), 'armL': (W(t, 3, 1, .2), 0, 0)})

    def trudge(t):
        return {'legL': (W(t, -22), 0, 0), 'legR': (W(t, 22), 0, 0), 'shinL': (pos(t, 28, 1, .25), 0, 0), 'shinR': (pos(t, 28, 1, .75), 0, 0),
                'armR': (W(t, -14), 0, 0), 'armL': (W(t, 8), 0, 0), 'chest': (6 + W(t, 2, 2, .1), W(t, 6), 0), 'head': (W(t, -2, 2, .2), W(t, -4), 0),
                'body': (0, W(t, -3), W(t, 2, 1, .25)), 'robeF': (pos(t, 14, 1, .5), 0, 0), 'robeB': (8 + pos(t, 10, 1), 0, 0)}
    loop(r, 'walk', 1.3, trudge)
    windup = {'armR': (-175, 0, -34), 'foreR': (10, 0, 0), 'chest': (-16, -18, 0), 'head': (-10, 10, 0), 'armL': (-10, 0, 30), 'legL': (-16, 0, 0)}
    whip = {'armR': (-36, 0, 12), 'foreR': (-24, 0, 0), 'chest': (14, 18, 0), 'head': (-4, -10, 0), 'armL': (20, 0, 20), 'legL': (-26, 0, 0), 'legR': (18, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.35, windup), (.55, whip), (.75, whip), (1, {})], .55)
    pray = merge(sides('arm', (-36, 0, -30)), sides('fore', (-70, 0, 0)), {'chest': (22, 0, 0), 'head': (30, 0, 0), 'chain1': (-40, 0, 0)})
    exalt = merge(sides('arm', (-168, 0, 26)), {'foreR': (40, 0, 0), 'chest': (-20, 0, 0), 'head': (-36, 0, 0)})
    once(r, 'awaken', .7, [(0, pray), (.3, shake(pray, 3, 2)), (.6, exalt), (.78, exalt), (1, {})])
    return r


FIENDS = [thorn_stalker, mourner, blood_leech, ivory_ghoul, glass_wraith, cinder_imp, spire_gargoyle, frost_wight, ash_revenant, dune_flagellant]
FIEND_NAMES = ['Thorn Stalker', 'Mourner', 'Blood Leech', 'Ivory Ghoul', 'Glass Wraith', 'Cinder Imp', 'Spire Gargoyle', 'Frost Wight', 'Ash Revenant',
               'Dune Flagellant']
FIEND_IDS = ['fiend_' + f.__name__ for f in FIENDS]


# ================================================================ Overworld fiends
# Eleven horrors of the Overworld. Shared limb builders keep the humanoids consistent; every face is
# painted through the same material grain as the rest, and glow comes from emissive materials.


def legs(r, x, m1, m2, w=2, d=2, top=12, l1=6, foot=None, parent=None):
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * x, top, 0), parent)
        r.box('leg' + k, m1, s * x, top - l1, 0, w, l1, d)
        r.bone('shin' + k, (s * x, top - l1 + .5, 0), 'leg' + k)
        r.box('shin' + k, m2, s * x, 0, 0, w, top - l1, d)
        if foot: r.box('shin' + k, foot, s * x, 0, -.5, w, 1, d + 1)


def arms(r, x, y, m1, m2, mh, w=2, l1=6, l2=6, d=None, claws=None, parent='chest'):
    d = d or w
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * x, y, 0), parent)
        r.box('arm' + k, m1, s * x, y - l1, 0, w, l1, d)
        r.bone('fore' + k, (s * x, y - l1 + .5, 0), 'arm' + k)
        r.box('fore' + k, m2, s * x, y - l1 - l2, 0, w, l2, d)
        r.bone('hand' + k, (s * x, y - l1 - l2 + .5, 0), 'fore' + k)
        r.box('hand' + k, mh, s * x, y - l1 - l2 - 2, 0, w, 2, d)
        if claws:
            m, ln = claws
            for dx in ([-.5, .5] if w == 2 else [-1, 0, 1]): r.box('hand' + k, m, s * x + dx, y - l1 - l2 - 2 - ln, -.5, 1, ln, 1)


def stride(t, a, arm=.6, knee=28, sway=4):
    """Biped walk: legs, knees on the lifting leg, counter-swinging arms, hip roll and chest twist."""
    return {'legL': (W(t, -a), 0, 0), 'legR': (W(t, a), 0, 0), 'shinL': (pos(t, knee, 1, .25), 0, 0), 'shinR': (pos(t, knee, 1, .75), 0, 0),
            'armL': (W(t, a * arm), 0, 0), 'armR': (W(t, -a * arm), 0, 0), 'body': (0, W(t, -sway), W(t, sway * .5, 1, .25)),
            'chest': (W(t, 2, 2, .1), W(t, sway * 1.5), 0), 'head': (W(t, -2, 2, .2), W(t, -sway), 0)}


def breathe(t, amp=1., look=6.):
    return life(amp, look)(t)


# ---------------------------------------------------------------- O1. Feral Vampire

def feral_vampire():
    r = Rig('fiend_feral_vampire', 1201)
    skin = Mat('skin', 'c8c0c8', 'skin')
    coat = Mat('coat', '4a1222', 'tatter', rag=3, stain='1a0408')
    coatd = Mat('coatd', '2e0c18', 'tatter', rag=4)
    shirt = Mat('shirt', 'd8d0c4', 'tatter', rag=2, stain='6a0e1a')
    trou = Mat('trou', '221a22', 'cloth')
    gold = Mat('gold', 'c89a40', 'gold')
    hair = Mat('hair', '1a1218', 'hair')
    claw = Mat('claw', 'd8ccc0', 'bone', ring=2)
    eye = Mat('eye', 'ff2030', 'glow')
    fang, mouth, blood = 'f4f0e8', '2a0408', '7a0a18'
    legs(r, 1.6, trou, trou, top=12, l1=6, foot=Mat('boot', '1a1418', 'leather'))
    r.bone('body', (0, 12, 0))
    r.box('body', trou, 0, 10.5, 0, 6, 3, 4)
    r.box('body', gold, 0, 12.5, 0, 7, 1, 5, deco={'front': lambda F: F.px(F.w // 2, 0, 2)})
    r.bone('coatB', (0, 13, 2.2), 'body')
    r.box('coatB', coat, 0, 2, 2.4, 7, 11, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('coat' + k, (s * 3, 13, -1), 'body')
        r.box('coat' + k, coat, s * 3.6, 4, .2, 1, 9, 4)
        r.box('coat' + k, coatd, s * 2.6, 4, -2.3, 2, 9, 1, deco={'front': lambda F, s=s: [F.px(F.w - 1 if s > 0 else 0, j, gold) for j in range(0, F.h - 3, 2)]})
    r.bone('chest', (0, 13.5, 0), 'body')

    def ruffle(F):
        c = F.w // 2
        for j in range(F.h):
            for i in range(c - 1, c + 1): F.px(i, j, (shirt, .6 if (i + j) % 2 else -.3))
        for j in (2, 5): F.px(c - 1, j, blood); F.px(c, j + 1, blood)
        F.px(c, 7, skin); F.px(c - 1, 8, (skin, -1))
    r.box('chest', coat, 0, 13.5, 0, 6, 9, 4, deco={'front': ruffle})
    r.box('chest', coat, 0, 21, .5, 8, 2, 5, deco={'front': lambda F: F.rect(0, 0, F.w, 1, gold)})
    for s in (-1, 1): r.box('chest', coatd, s * 3, 22.5, 1.5, 2, 2, 3)
    r.bone('head', (0, 22.5, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, hair); F.px(1, 1, (skin, -.5)); F.px(4, 1, (skin, -.5)); F.px(2, 1, hair)
        F.px(1, 2, eye); F.px(4, 2, eye); F.px(0, 2, -1.2); F.px(5, 2, -1.2); F.px(2, 2, -.6); F.px(3, 2, -.6)
        F.px(2, 3, -1.2); F.px(0, 3, -.6); F.px(5, 3, -.6)
        F.rect(1, 4, 4, 2, mouth); F.px(1, 4, fang); F.px(4, 4, fang); F.px(1, 5, fang); F.px(4, 5, fang)
        F.px(2, 5, blood); F.px(3, 4, (skin, -1.5))
    r.box('head', skin, 0, 22.5, 0, 6, 6, 6, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, F.h - 2, hair),
                                                   'right': lambda F: F.rect(0, 0, F.w, F.h - 2, hair)})
    r.box('head', hair, 0, 28.5, .5, 7, 2, 7)
    for x in (-2, 1, 3): r.box('head', hair, x, 30, 1 + (x == 1), 1, 1 + (x == 1), 2)
    r.bone('hair', (0, 29, 3.2), 'head')
    r.box('hair', hair, 0, 21, 3.5, 6, 8, 1)
    r.box('hair', hair, .5, 18.5, 3.5, 4, 3, 1)
    arms(r, 4, 22, coat, coat, skin, 2, 6, 6, claws=(claw, 4))
    for s, k in ((-1, 'R'), (1, 'L')): r.box('fore' + k, shirt, s * 4, 10.5, 0, 3, 2, 3)
    B = r.base
    B.update({'chest': (24, 0, 0), 'head': (-24, 0, 6), 'legL': (-10, 0, 0), 'legR': (-6, 0, 0), 'shinL': (14, 0, 0), 'shinR': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-26, 0, 14)); B['fore' + k] = (-30, 0, 0); B['hand' + k] = (-24, 0, 0)
    r.spring(['coatB', 'coatL', 'coatR', 'hair'], 1.8, .32, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 20)

    def twitch(t):
        jerk = W(t, 1, 10) * (wave(t, 1, .62) > .82)
        return merge(breathe(t, 1.4, 8), {'head': (jerk * 4, jerk * 10, jerk * 9)}, sides('hand', (W(t, 10, 2, .1), 0, 0)))
    loop(r, 'idle', 2.4, twitch)
    loop(r, 'walk', .9, lambda t: merge(stride(t, 26, .4, 32, 5), sides('hand', (W(t, 8, 2), 0, 0))))
    cock = merge(sides('arm', (-150, 0, 40)), sides('fore', (-30, 0, 0)), sides('hand', (20, 0, 0)), {'chest': (-12, 0, 0), 'head': (-6, 0, 0),
                                                                                                      'legL': (-20, 0, 0)})
    rend = merge(sides('arm', (-40, 0, -26)), sides('fore', (-10, 0, 0)), sides('hand', (-30, 0, 0)), {'chest': (14, 0, 0), 'head': (-10, 0, 0),
                                                                                                        'legL': (-30, 0, 0), 'legR': (16, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, cock), (.54, rend), (.74, rend), (1, {})], .54)
    crouch = merge({'chest': (26, 0, 0), 'head': (30, 0, 0)}, sides('arm', (10, 0, -10)), sides('leg', (-40, 0, 0)), sides('shin', (55, 0, 0)))
    hiss = merge({'chest': (-14, 0, 0), 'head': (-30, 0, 0)}, sides('arm', (-70, 0, 60)), sides('hand', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, crouch), (.28, shake(crouch, 4, 1)), (.58, hiss), (.78, shake(hiss, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- O2. Wild Werewolf

def wild_werewolf():
    r = Rig('fiend_wild_werewolf', 1202)
    fur = Mat('fur', '6e5a46', 'fur', shag=True, dirt='2a2018', grain=1.1)
    furd = Mat('furd', '4a3c30', 'fur', shag=True, grain=1.1)
    furl = Mat('furl', '9e9080', 'fur', grain=1.1)
    claw = Mat('claw', '2a2420', 'bone', ring=2)
    nose = Mat('nose', '181414', 'leather')
    eye = Mat('eye', 'ffc030', 'glow')
    tooth, gum = 'efe8d4', '5a1420'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3, 15, 1))
        r.box('leg' + k, fur, s * 3.2, 9, 0, 4, 6, 5)
        r.bone('hock' + k, (s * 3.2, 9.5, 2), 'leg' + k)
        r.box('hock' + k, furd, s * 3.2, 4, 2.5, 3, 6, 3)
        r.bone('foot' + k, (s * 3.2, 4.5, 3), 'hock' + k)
        r.box('foot' + k, furd, s * 3.2, 0, 1.5, 3, 5, 2)
        r.box('foot' + k, furd, s * 3.2, 0, -.5, 4, 1, 4)
        for dx in (-1.5, -.5, .5, 1.5): r.box('foot' + k, claw, s * 3.2 + dx, 0, -3, 1, 1, 1)
    r.bone('body', (0, 15, 1))
    r.box('body', fur, 0, 12.5, 1, 7, 4, 6)
    r.box('body', Mat('rag', '3a3028', 'tatter', rag=3), 0, 8.5, -1.6, 5, 5, 1)
    for n, piv, w, d, z, par in [('tail', (0, 14, 4), 3, 5, 6.5, 'body'), ('tail2', (0, 14, 9), 3, 5, 11.5, 'tail'), ('tail3', (0, 14, 14), 2, 4, 16, 'tail2')]:
        r.bone(n, piv, par)
        r.box(n, fur if n != 'tail3' else furl, 0, 14 - w / 2, z, w, w, d)
    r.bone('chest', (0, 16.5, 1), 'body')

    def belly(F):
        c = F.w // 2
        for j in range(1, F.h):
            k = max(1, 3 - j // 3)
            for i in range(c - k, c + k): F.px(i, j, (furl, -.3 * (j > 5)))
        for j in (3, 5): F.px(c - 3, j, '5a3a30'); F.px(c + 2, j + 1, '5a3a30')
    r.box('chest', fur, 0, 16.5, 0, 10, 9, 8, deco={'front': belly})
    r.box('chest', furd, 0, 23.5, .5, 12, 4, 9)
    r.box('chest', furd, 0, 27, 2, 8, 2, 6)
    r.bone('head', (0, 25, -4), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.4))
        F.px(1, 2, eye); F.px(4, 2, eye); F.px(0, 2, -1.4); F.px(5, 2, -1.4); F.px(2, 1, -1.6); F.px(3, 1, -1.6)
        F.rect(1, 3, 4, 3, (furl, 0))
    r.box('head', fur, 0, 23, -6.5, 6, 6, 6, deco={'front': face})
    r.box('head', furl, 0, 23.5, -11.5, 4, 3, 4, deco={'top': lambda F: [F.px(F.w // 2, j, -1) for j in range(F.h)],
                                                       'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, tooth), F.px(1, F.h - 1, gum), F.px(2, F.h - 1, gum))})
    r.box('head', nose, 0, 25.5, -13.8, 2, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('head', fur, s * 3.4, 22.5, -6, 1, 4, 4)
        r.bone('ear' + k, (s * 2, 29, -5), 'head')
        r.box('ear' + k, furd, s * 2.2, 29, -5, 2, 4, 1, deco={'front': lambda F: (F.rect(0, 1, F.w, F.h - 1, '6a4a40'), F.px(0, 0, None) if F.w > 1 else None)})
    r.bone('jaw', (0, 23.5, -8.5), 'head')
    r.box('jaw', furl, 0, 22, -11.3, 4, 2, 4, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, gum), [F.px(i, F.h - 1, tooth) for i in range(F.w)],
                                                                         [F.px(0, j, tooth) for j in range(0, F.h, 2)], [F.px(F.w - 1, j, tooth) for j in range(0, F.h, 2)])})
    arms(r, 6.5, 25, fur, furd, furd, 4, 8, 9, 4, claws=(claw, 3))
    B = r.base
    B.update({'chest': (12, 0, 0), 'head': (-12, 0, 0), 'tail': (-26, 0, 0), 'tail2': (-10, 0, 0), 'jaw': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-24, 0, 0); B['hock' + k] = (46, 0, 0); B['foot' + k] = (-22, 0, 0)
        B['arm' + k] = mirror(s, (-22, 0, 12)); B['fore' + k] = (-16, 0, 0); B['hand' + k] = (-10, 0, 0); B['ear' + k] = mirror(s, (-10, 0, 16))
    r.spring(['tail', 'tail2', 'tail3'], 1.8, .3, (1, 1, 0), 35)
    r.spring(['earL', 'earR'], 3.5, .25, (1, 0, 1), 25)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 22)
    r.spring(['handL', 'handR'], 2.6, .35, (1, 0, 1), 18)
    loop(r, 'idle', 2.2, lambda t: merge(breathe(t, 2, 7), {'jaw': (pos(t, 12, 2, .1), 0, 0)}, chainwave(['tail', 'tail2', 'tail3'], t, 9, 1, .14),
                                         sides('ear', (W(t, 8, 1, .7) * (wave(t, 1, .7) > .6), 0, 0))))

    def lope(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            p['leg' + k] = (W(t, 30, 1, ph), 0, 0)
            p['hock' + k] = (-pos(t, 30, 1, ph + .25), 0, 0)
            p['arm' + k] = (W(t, -30, 1, ph), 0, 0)
        return merge(p, {'chest': (6 + W(t, 3, 2, .1), W(t, 6), 0), 'head': (-6 + W(t, -3, 2, .2), W(t, -6), 0), 'body': (0, W(t, -4), 0)},
                     chainwave(['tail', 'tail2', 'tail3'], t, 10, 1, .14), {'tail': (16, 0, 0)})
    loop(r, 'walk', .8, lope)
    rear = merge({'chest': (-16, -20, 0), 'head': (10, 14, 0), 'jaw': (34, 0, 0), 'armR': (-165, 0, -26), 'foreR': (-20, 0, 0), 'armL': (-40, 0, 26)},
                 sides('leg', (-14, 0, 0)), sides('hock', (16, 0, 0)))
    maul = merge({'chest': (4, 24, 0), 'head': (-6, -18, 0), 'jaw': (-6, 0, 0), 'armR': (-30, 0, 24), 'foreR': (-10, 0, 0), 'armL': (10, 0, 10)},
                 {'legL': (-34, 0, 0), 'legR': (12, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.32, rear), (.52, maul), (.72, maul), (1, {})], .52)
    hunch = merge({'chest': (24, 0, 0), 'head': (30, 0, 0)}, sides('arm', (20, 0, -10)), sides('leg', (-30, 0, 0)), sides('hock', (40, 0, 0)))
    howl = merge({'chest': (-26, 0, 0), 'head': (-44, 0, 0), 'jaw': (40, 0, 0), 'tail': (30, 0, 0)}, sides('arm', (-40, 0, 40)), sides('ear', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, hunch), (.3, shake(hunch, 4, 1)), (.58, howl), (.8, shake(howl, 4, 1)), (1, {})])
    # about 1.3x taller: upright digitigrade legs, a longer torso, head carried high, long arms
    r.reshape({'leg': (1.05, 1.45, 1.05), 'hock': (1.05, 1.45, 1.05), 'foot': (1.05, 1, 1.1), 'body': (1, 1.3, 1), 'chest': (1.03, 1.4, 1.03), 'head': (1.1, 1.2, 1.1),
               'jaw': (1.1, 1.2, 1.1), 'ear': (1, 1.2, 1), 'arm': (1.03, 1.5, 1.03), 'fore': (1.03, 1.5, 1.03), 'hand': (1.03, 1.4, 1.03), 'tail': (1, 1, 1.1)})
    return r


# ---------------------------------------------------------------- O3. Ghoul

def ghoul():
    r = Rig('fiend_ghoul', 1203)
    skin = Mat('skin', '9aa48a', 'skin', stain='3a3020', dirt='3a2e20')
    skind = Mat('skind', '74806a', 'skin', dirt='3a2e20')
    rag = Mat('rag', '4a4234', 'tatter', rag=3)
    claw = Mat('claw', '2a2a20', 'bone', ring=2)
    tongue = Mat('tongue', '8a2a3a', 'skin')
    eye = Mat('eye', 'e8ff60', 'glow')
    tooth, mouth = 'd8d0a8', '1a0a0c'
    legs(r, 2.2, skind, skind, w=3, d=3, top=11, l1=5)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, skind, s * 2.2, 0, -1, 3, 1, 4)
        for dx in (-1, 1): r.box('shin' + k, claw, s * 2.2 + dx, 0, -3.5, 1, 1, 1)
    r.bone('body', (0, 11, 0))
    r.box('body', skind, 0, 9.5, .5, 6, 3, 4)
    r.box('body', rag, 0, 6, .5, 7, 5, 5)
    r.bone('chest', (0, 12, .5), 'body')

    def spine(F):
        for j in range(0, F.h, 2): F.px(F.w // 2, j, 1.2); F.px(F.w // 2, j + 1, -.8)
        for j in range(1, F.h - 1, 2):
            for i in (1, F.w - 2): F.px(i, j, -1)
    r.box('chest', skin, 0, 12, .5, 7, 8, 5, deco={'back': spine, 'front': lambda F: [F.px(i, j, -1.1) for j in range(2, F.h - 2, 2) for i in range(1, F.w - 1)]})
    r.bone('head', (0, 19.5, -1.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, -.6)
        F.px(1, 1, eye); F.px(F.w - 2, 1, eye); F.px(0, 1, -1.4); F.px(F.w - 1, 1, -1.4); F.px(2, 2, -1.2)
        F.rect(0, 3, F.w, 2, mouth)
        for i in range(F.w): F.px(i, 3, tooth if i % 2 == 0 else mouth)
    r.box('head', skin, 0, 18.5, -3.5, 5, 5, 5, deco={'front': face})
    r.box('head', skind, 0, 23.5, -3, 4, 1, 4)
    for s in (-1, 1): r.box('head', skin, s * 3, 21, -2.5, 1, 2, 1)
    r.bone('jaw', (0, 19, -2), 'head')
    r.box('jaw', skind, 0, 17, -4, 4, 2, 4, deco={'front': lambda F: [F.px(i, 0, tooth if i % 2 else mouth) for i in range(F.w)],
                                                  'top': lambda F: F.rect(0, 0, F.w, F.h, mouth)})
    r.bone('tongue', (0, 18, -5.5), 'jaw')
    r.box('tongue', tongue, 0, 15, -6, 1, 3, 1)
    r.bone('tongue2', (0, 15.5, -6), 'tongue')
    r.box('tongue2', tongue, 0, 12, -6, 1, 4, 1)
    arms(r, 4.5, 19.5, skin, skind, skind, 2, 7, 7, claws=(claw, 3))
    B = r.base
    B.update({'chest': (52, 0, 0), 'head': (-56, 0, 0), 'jaw': (18, 0, 0), 'tongue': (-20, 0, 0), 'legL': (-26, 0, 0), 'legR': (-22, 0, 0),
              'shinL': (40, 0, 0), 'shinR': (36, 0, 0), 'body': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-50, 0, 10)); B['fore' + k] = (-8, 0, 0); B['hand' + k] = (30, 0, 0)
    r.spring(['tongue', 'tongue2'], 2.2, .2, (1, 0, 1), 50)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 20)
    loop(r, 'idle', 2.0, lambda t: merge(breathe(t, 1.6, 10), {'jaw': (pos(t, 10, 2, .2), 0, 0), 'tongue': (0, 0, W(t, 14, 1, .3))}))

    def crawl(t):
        return merge(stride(t, 22, 0, 26, 5), {'armL': (W(t, -30), 0, 0), 'armR': (W(t, 30), 0, 0), 'foreL': (pos(t, -20, 1, .25), 0, 0),
                                               'foreR': (pos(t, -20, 1, .75), 0, 0)})
    loop(r, 'walk', .9, crawl)
    pounce = merge({'chest': (-24, 0, 0), 'head': (16, 0, 0), 'jaw': (30, 0, 0)}, sides('arm', (-150, 0, 30)), sides('leg', (-18, 0, 0)))
    slash = merge({'chest': (10, 0, 0), 'head': (-10, 0, 0), 'jaw': (40, 0, 0)}, sides('arm', (-30, 0, -20)), sides('hand', (-20, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, pounce), (.54, slash), (.74, slash), (1, {})], .54)
    feed = merge({'chest': (20, 0, 0), 'head': (30, 0, 0)}, sides('arm', (20, 0, -20)), sides('fore', (-60, 0, 0)))
    look = merge({'chest': (-30, 0, 0), 'head': (-10, 30, 0), 'jaw': (36, 0, 0)}, sides('arm', (-20, 0, 30)))
    once(r, 'awaken', .7, [(0, feed), (.2, shake(feed, 6)), (.36, shake(feed, -6)), (.62, look), (1, {})])
    return r


# ---------------------------------------------------------------- O4. Vampire Bat

def vampire_bat():
    r = Rig('fiend_vampire_bat', 1204)
    fur = Mat('fur', '3a2a2c', 'fur')
    furd = Mat('furd', '241a1e', 'fur')
    face = Mat('face', 'b8a0a4', 'skin')
    memb = Mat('memb', '4a2028', 'membrane')
    bone = Mat('bone', '2a1c20', 'bone', ring=2)
    eye = Mat('eye', 'ff2a3a', 'glow')
    fang = 'f4f0e8'
    r.bone('hover', (0, 9, 40))
    r.bone('body', (0, 9, 0), 'hover')
    r.box('body', fur, 0, 5, .5, 5, 7, 4)
    r.box('body', furd, 0, 10, 0, 6, 3, 5)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('foot' + k, (s * 1.5, 5.5, 1), 'body')
        r.box('foot' + k, furd, s * 1.5, 3, 1, 1, 3, 1)
        for dx in (-.5, .5): r.box('foot' + k, bone, s * 1.5 + dx, 2, .5, 1, 1, 1)
    r.bone('tail', (0, 5.5, 2.5), 'body')
    r.box('tail', memb, 0, 2.5, 2.8, 4, 3, 1)
    r.bone('head', (0, 12.5, -.5), 'body')

    def mug(F):
        F.rect(0, 0, F.w, F.h, face)
        F.rect(0, 0, F.w, 1, (fur, 0))
        F.px(1, 1, eye); F.px(F.w - 2, 1, eye); F.px(0, 1, (face, -1.5)); F.px(F.w - 1, 1, (face, -1.5))
        F.px(F.w // 2 - 1, 2, (face, -2)); F.px(F.w // 2, 2, (face, -2))
        F.rect(1, 3, F.w - 2, 1, '2a0408'); F.px(1, 3, fang); F.px(F.w - 2, 3, fang)
    r.box('head', fur, 0, 12, -1, 5, 4, 4, deco={'front': mug})
    for s in (-1, 1):
        r.box('head', furd, s * 2, 16, -1, 2, 4, 1, deco={'front': lambda F: F.rect(0, 1, F.w, F.h - 1, '6a3a40')})
        r.box('head', furd, s * 2.5, 20, -1, 1, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        a, b, c = 'wing' + k, 'wing' + k + '2', 'wing' + k + '3'
        r.bone(a, (s * 2.5, 11, .5), 'body')
        r.box(a, bone, s * 5.5, 10.5, .5, 6, 1, 1)
        r.box(a, memb, s * 5.5, 4.5, .5, 6, 6, 1)
        r.bone(b, (s * 8.5, 11, .5), a)
        r.box(b, bone, s * 12, 10.5, .5, 7, 1, 1)
        r.box(b, memb, s * 12, 3.5, .5, 7, 7, 1)
        r.box(b, bone, s * 10.5, 5, .7, 1, 5, 1)
        r.box(b, bone, s * 8.5, 11.5, .5, 1, 2, 1)
        r.bone(c, (s * 15.5, 11, .5), b)
        r.box(c, bone, s * 17.5, 10.5, .5, 4, 1, 1)
        r.box(c, memb, s * 17.5, 5.5, .5, 4, 5, 1)
    B = r.base
    B.update({'head': (-6, 0, 0), 'body': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, 16, 14)); B['wing' + k + '2'] = mirror(s, (0, 10, 6)); B['wing' + k + '3'] = mirror(s, (0, 0, -10))
    r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2'], 4, .3, (0, 1, 1), 22)
    r.spring(['tail', 'footL', 'footR'], 3, .3, (1, 0, 1), 30)

    def flap(t, amp=1.):
        u = t % 1
        f = math.cos(math.pi * u / .4) if u < .4 else -math.cos(math.pi * (u - .4) / .6)
        p = {'hover': (-3 * f * amp, 0, 0), 'body': (2 * f * amp, 0, 0), 'head': (-2 * f * amp, 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -8 * f * amp, 36 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 0, 18 * f * amp))
        return p
    loop(r, 'idle', .6, lambda t: merge(flap(t), {'head': (0, W(t, 8), 0)}))
    loop(r, 'walk', .45, lambda t: merge(flap(t, 1.2), {'body': (24, 0, 0), 'head': (-18, 0, 0)}))
    rise = merge(flap(.0, 1.3), {'body': (-20, 0, 0), 'head': (20, 0, 0)})
    dive = merge(flap(.4, 1.2), {'body': (40, 0, 0), 'head': (-30, 0, 0)}, sides('foot', (-60, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.32, rise), (.52, dive), (.72, dive), (1, {})], .52)
    hang = merge({'body': (170, 0, 0), 'head': (0, 0, 0)}, sides('wing', (0, -80, -30)), sides('wing', (0, 0, 0)), {'wingL2': (0, -60, 0), 'wingR2': (0, 60, 0)})
    spread = merge(flap(.1, 1.3), {'body': (-10, 0, 0)})
    once(r, 'awaken', .7, [(0, hang), (.3, hang), (.55, spread), (.75, merge(flap(.5, 1.2))), (1, {})])
    return r


# ---------------------------------------------------------------- O5. Zealot Hunter

def zealot_hunter():
    r = Rig('fiend_zealot_hunter', 1205)
    coat = Mat('coat', '3a3430', 'leather')
    tabard = Mat('tabard', 'd8ceb4', 'tatter', rag=2, stain='6a5030')
    trou = Mat('trou', '4a4038', 'cloth')
    skin = Mat('skin', 'c49a80', 'skin')
    burn = Mat('burn', '8a4a3a', 'skin')
    hat = Mat('hat', '2a2420', 'leather')
    gold = Mat('gold', 'd8a038', 'gold')
    wood = Mat('wood', '6a4a2a', 'wood')
    iron = Mat('iron', '4a4a50', 'metal')
    rope = Mat('rope', 'a08050', 'wood')
    ember = Mat('ember', 'ff8a1e', 'glow')
    flame = Mat('flame', 'ff9a1e', 'flame')
    legs(r, 1.6, trou, coat, top=12, l1=6, foot=Mat('boot', '2a221e', 'leather'))
    r.bone('body', (0, 12, 0))
    r.box('body', coat, 0, 10.5, 0, 6, 3, 4)
    r.box('body', Mat('belt', '2a1e18', 'leather'), 0, 12.5, 0, 7, 1, 5, deco={'front': lambda F: (F.px(F.w // 2, 0, gold), F.px(F.w // 2 - 1, 0, (gold, -1)))})

    def sun(F):
        c = F.w // 2
        F.rect(c - 1, 1, 2, 2, gold); F.px(c - 1, 1, (gold, 1))
        for i, j in ((c - 2, 0), (c + 1, 0), (c - 2, 3), (c + 1, 3), (c - 3, 2), (c + 2, 1), (c, 4), (c - 1, -1 + 5)): F.px(i, j, (gold, -.5))
        F.rect(0, 0, 1, F.h, (tabard, -1)); F.rect(F.w - 1, 0, 1, F.h, (tabard, -1))
    for n, z, sg in (('tabF', -2.2, -1), ('tabB', 2.2, 1)):
        r.bone(n, (0, 13, z), 'body')
        r.box(n, tabard, 0, 4, z, 4, 9, 1, deco={'front': sun} if sg < 0 else None)
    r.bone('chest', (0, 13.5, 0), 'body')
    r.box('chest', coat, 0, 13.5, 0, 6, 9, 4)
    r.box('chest', tabard, 0, 14, 0, 5, 8, 5, deco={'front': lambda F: (sun(F), F.rect(0, 0, F.w, 1, (tabard, 1)))})
    for q in range(5): r.box('chest', rope, 2.5 - q * 1.2, 21.5 - q * 1.6, -2.7, 1, 1, 1)
    r.box('chest', Mat('vial', 'c8e8ff', 'glass'), -2.3, 15, -2.8, 1, 2, 1)
    r.bone('head', (0, 22.5, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (hat, 0))
        F.px(1, 2, '2a1a14'); F.px(4, 2, '2a1a14'); F.px(1, 1, -1); F.px(4, 1, -1)
        F.rect(3, 1, 2, 4, (burn, 0), keep=True); F.px(4, 2, 'e8c0a0'); F.px(5, 3, (burn, -1)); F.px(3, 4, (burn, 1))
        F.px(2, 3, -1.2); F.rect(1, 4, 3, 1, -1.6); F.rect(0, 5, F.w, 1, (Mat('stub', '6a5040'), -.5))
    r.box('head', skin, 0, 22.5, 0, 6, 6, 6, deco={'front': face, 'right': lambda F: (F.rect(0, 1, 3, 4, (burn, 0)), F.px(1, 2, (burn, 1.5)))})
    r.box('head', hat, 0, 28, 0, 14, 1, 14, deco={'top': lambda F: [F.px(i, j, -1) for i in range(3, F.w - 3) for j in range(3, F.h - 3)]})
    r.box('head', hat, 0, 29, 0, 6, 5, 6, deco={s: (lambda F: (F.rect(0, F.h - 1, F.w, 1, (gold, -1)), F.px(F.w // 2, F.h - 1, (gold, 1)))) for s in SIDES})
    arms(r, 4, 22, coat, coat, Mat('glove', '2a221e', 'leather'), 2, 6, 6, d=3)
    r.bone('torch', (4, 10.5, 0), 'handL')
    r.box('torch', wood, 4, 7, -.5, 1, 11, 1)
    r.box('torch', iron, 4, 16, -.5, 2, 1, 2)
    r.box('torch', ember, 4, 17, -.5, 2, 2, 2)
    r.bone('flame', (4, 19, -.5), 'torch')
    r.box('flame', flame, 4, 19, -.5, 3, 3, 3)
    r.box('flame', flame, 4, 22, -.5, 2, 2, 2)
    r.box('flame', flame, 4.5, 24, -1, 1, 2, 1)
    r.bone('bow', (-4, 10, 0), 'handR')
    r.box('bow', wood, -4, 9, -2.5, 2, 2, 9, deco={'top': lambda F: [F.px(F.w // 2, j, (iron, 0)) for j in range(0, F.h, 3)]})
    r.box('bow', iron, -4, 10.5, -6.5, 11, 1, 1)
    for s in (-1, 1): r.box('bow', iron, -4 + s * 6, 10, -6, 1, 1, 2)
    r.box('bow', Mat('bolt', 'b8b0a0', 'wood'), -4, 11, -3.5, 1, 1, 7)
    B = r.base
    B.update({'armR': (-10, 0, -6), 'foreR': (-62, 0, 0), 'handR': (60, 0, 0), 'armL': (-10, 0, 8), 'foreL': (-44, 0, 0), 'torch': (46, 0, 0)})
    r.spring(['tabF', 'tabB'], 1.8, .35, (1, 0, 1), 30)
    r.spring(['flame'], 3.4, .25, (1, 0, 1), 30)
    loop(r, 'idle', 2.6, lambda t: merge(breathe(t, .9, 9), {'flame': (W(t, 8, 4), 0, W(t, 7, 3, .2))}))
    loop(r, 'walk', 1.1, lambda t: merge(stride(t, 26, .2), {'flame': (14, 0, 0)}))
    wind = {'armL': (-150, 0, 30), 'foreL': (-10, 0, 0), 'torch': (20, 0, 0), 'chest': (-8, 24, 0), 'head': (0, -12, 0), 'flame': (-20, 0, 0)}
    swing = {'armL': (-60, 0, -30), 'foreL': (-30, 0, 0), 'torch': (60, 0, 0), 'chest': (14, -24, 0), 'head': (-6, 12, 0), 'flame': (30, 0, 0), 'legL': (-26, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.34, wind), (.54, swing), (.74, swing), (1, {})], .54)
    kneel = merge({'chest': (30, 0, 0), 'head': (34, 0, 0), 'armL': (-40, 0, -10)}, {'legR': (-70, 0, 0), 'shinR': (80, 0, 0)})
    raise_ = {'armL': (-170, 0, 6), 'foreL': (10, 0, 0), 'torch': (0, 0, 0), 'chest': (-14, 0, 0), 'head': (-24, 0, 0)}
    once(r, 'awaken', .7, [(0, kneel), (.3, kneel), (.6, raise_), (.8, raise_), (1, {})])
    return r


# ---------------------------------------------------------------- O6. Wendigo

def wendigo():
    r = Rig('fiend_wendigo', 1206)
    skin = Mat('skin', 'a8a49c', 'skin', stain='4a3a3a')
    skind = Mat('skind', '7c7872', 'skin')
    fur = Mat('fur', '3a3230', 'fur', shag=True)
    skull = Mat('skull', 'e8e0cc', 'bone', ring=3)
    antler = Mat('antler', 'b0a080', 'bone', ring=2)
    rib = Mat('rib', 'd8d0bc', 'bone', ring=3)
    frost = Mat('frost', 'e6f6ff', 'ice')
    claw = Mat('claw', '1e1a1c', 'bone', ring=2)
    eye = Mat('eye', 'aef0ff', 'glow')
    sock, tooth = '0c0a10', 'f0ead8'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.6, 17, 1))
        r.box('leg' + k, skin, s * 2.6, 10, .5, 3, 7, 3)
        r.bone('hock' + k, (s * 2.6, 10.5, 1.5), 'leg' + k)
        r.box('hock' + k, skind, s * 2.6, 4, 2, 2, 7, 2)
        r.bone('foot' + k, (s * 2.6, 4.5, 2), 'hock' + k)
        r.box('foot' + k, skind, s * 2.6, 0, 2, 2, 5, 2)
        r.box('foot' + k, claw, s * 2.6, 0, .5, 3, 1, 2)
    r.bone('body', (0, 17, 1))
    r.box('body', skind, 0, 15, 1, 5, 3, 3)
    r.box('body', fur, 0, 13, 1.5, 6, 3, 4)
    r.bone('chest', (0, 18, 1), 'body')

    def ribcage(F):
        c = F.w // 2
        for j in range(1, F.h - 1):
            for i in range(F.w):
                if i == c: F.px(i, j, (rib, .4)); continue
                F.px(i, j, (rib, -.4 * (abs(i - c) > 2)) if j % 2 == 1 else sock if 0 < i < F.w - 1 else (skin, -1))
    r.box('chest', skin, 0, 18, .5, 7, 8, 4, deco={'front': ribcage, 'left': ribcage, 'right': ribcage})
    r.box('chest', fur, 0, 24, 1, 10, 4, 6)
    r.box('chest', frost, 0, 27.5, 1, 8, 1, 5)
    for z in (3.5, 2): r.box('chest', rib, 0, 26, z + 1, 1, 2, 1)
    r.bone('neck', (0, 26, -1), 'chest')
    r.box('neck', skind, 0, 25, -2.5, 2, 3, 3)
    r.bone('head', (0, 27.5, -3), 'neck')

    def deer(F):
        F.px(0, 1, sock); F.px(1, 1, eye); F.px(F.w - 2, 1, eye); F.px(F.w - 1, 1, sock)
        F.px(0, 2, sock); F.px(F.w - 1, 2, sock); F.px(F.w // 2, 2, -1.5)
        F.rect(0, 0, F.w, 1, .8)
    r.box('head', skull, 0, 26, -5, 5, 4, 5, deco={'front': deer})
    r.box('head', skull, 0, 26, -9, 3, 2, 4, deco={'front': lambda F: (F.px(0, 0, sock), F.px(F.w - 1, 0, sock), [F.px(i, F.h - 1, tooth if i % 2 == 0 else sock) for i in range(F.w)])})
    for s in (-1, 1):
        r.box('head', antler, s * 2, 30, -3, 1, 3, 1)
        r.box('head', antler, s * 3, 32.5, -2.5, 3, 1, 1)
        r.box('head', antler, s * 4.5, 33.5, -2.5, 1, 4, 1)
        r.box('head', antler, s * 3.5, 35.5, -2.5, 1, 3, 1)
        r.box('head', antler, s * 5.5, 37, -2.5, 2, 1, 1)
        r.box('head', antler, s * 6.5, 38, -2.5, 1, 2, 1)
        r.box('head', antler, s * 4.5, 33.5, -1, 1, 1, 3)
        r.box('head', antler, s * 2.5, 38.5, -2.5, 1, 2, 1)
    r.bone('jaw', (0, 26.5, -5), 'head')
    r.box('jaw', skull, 0, 25, -8, 3, 1, 4, deco={'top': lambda F: [F.px(0, j, tooth) for j in range(0, F.h, 2)]})
    arms(r, 4.6, 26.5, skin, skind, skind, 2, 9, 10, claws=(claw, 5))
    for s, k in ((-1, 'R'), (1, 'L')): r.box('arm' + k, frost, s * 4.6, 25.5, 0, 3, 1, 3)
    B = r.base
    B.update({'chest': (26, 0, 0), 'neck': (20, 0, 0), 'head': (-36, 0, 0), 'jaw': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-24, 0, 0); B['hock' + k] = (44, 0, 0); B['foot' + k] = (-20, 0, 0)
        B['arm' + k] = mirror(s, (-18, 0, 10)); B['fore' + k] = (-12, 0, 0); B['hand' + k] = (-10, 0, 0)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 22)
    r.spring(['handL', 'handR'], 2.4, .3, (1, 0, 1), 22)
    loop(r, 'idle', 3.4, lambda t: merge(breathe(t, 1.6, 10), {'neck': (0, W(t, 8, 1, .5), 0), 'jaw': (pos(t, 10, 1, .6), 0, 0)}))

    def stalk(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            p['leg' + k] = (W(t, 26, 1, ph), 0, 0)
            p['hock' + k] = (-pos(t, 26, 1, ph + .25), 0, 0)
            p['arm' + k] = (W(t, -16, 1, ph), 0, 0)
        return merge(p, {'chest': (W(t, 2, 2), W(t, 8), 0), 'neck': (0, W(t, -6), 0), 'body': (0, W(t, -4), W(t, 3, 1, .25))})
    loop(r, 'walk', 1.3, stalk)
    loom = merge({'chest': (-14, 0, 0), 'neck': (-10, 0, 0), 'head': (-10, 0, 0), 'jaw': (30, 0, 0)}, sides('arm', (-160, 0, 34)), sides('fore', (-20, 0, 0)))
    rake = merge({'chest': (18, 0, 0), 'neck': (10, 0, 0), 'head': (-8, 0, 0), 'jaw': (14, 0, 0)}, sides('arm', (-40, 0, -24)), sides('hand', (-30, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.36, loom), (.56, rake), (.76, rake), (1, {})], .56)
    folded = merge({'chest': (30, 0, 0), 'neck': (30, 0, 0), 'head': (20, 0, 0)}, sides('arm', (-60, 0, -30)), sides('fore', (-70, 0, 0)))
    unfurl = merge({'chest': (-24, 0, 0), 'neck': (-20, 0, 0), 'head': (-30, 0, 0), 'jaw': (40, 0, 0)}, sides('arm', (-110, 0, 70)))
    once(r, 'awaken', .7, [(0, folded), (.3, shake(folded, 3)), (.62, unfurl), (.8, shake(unfurl, 4, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- O7. Wailing Spirit

def pat_ecto(m, f, i, j, A, C, s):
    """Ghost cloth: faceted glass with sparse glowing wisps."""
    if (i * 5 + j * 3 + s) % 17 == 0: return 0, lit(m.o.get('wisp', 'd8f4ff'))
    r = pat_tatter(m, f, i, j, A, C, s) if m.o.get('rag') else (0, None)
    if r is None: return None
    return r[0] + pat_glass(m, f, i, j, A, C, s)[0] * .6, None


PATS.update(ecto=pat_ecto)
KIND['ecto'] = 'glass'


def wailing_spirit():
    r = Rig('fiend_wailing_spirit', 1207)
    ecto = Mat('ecto', 'a8d0ec', 'ecto')
    veil = Mat('veil', '86acd0', 'ecto', rag=4)
    pale = Mat('pale', 'd4ecfa', 'ecto')
    hair = Mat('shair', '6f90b8', 'ecto', rag=3)
    eye = Mat('eye', 'e8fbff', 'glow')
    wail = Mat('wail', '5ab8ff', 'glow')
    r.bone('hover', (0, 16, 50))
    r.bone('body', (0, 14, 0), 'hover')
    r.box('body', ecto, 0, 11, 0, 5, 4, 3)
    prev = 'body'
    for k, (y, w, h, z) in enumerate([(5, 5, 6, .5), (0, 4, 6, 1.5), (-4, 3, 5, 2.5)]):
        n = 'tail%d' % k
        r.bone(n, (0, y + h, z - .5), prev)
        r.box(n, veil if k else ecto, 0, y, z, w, h, 2)
        prev = n
    r.bone('chest', (0, 15, 0), 'body')
    r.box('chest', ecto, 0, 15, 0, 5, 7, 3, deco={'front': lambda F: [F.px(F.w // 2, j, -1) for j in range(1, F.h, 2)]})
    r.box('chest', veil, 0, 20, .3, 7, 2, 4)
    r.bone('head', (0, 22, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (hair, 0))
        F.px(1, 1, '0c1a2a'); F.px(3, 1, '0c1a2a'); F.px(1, 2, eye); F.px(3, 2, eye)
        F.px(2, 2, -1); F.rect(2, 3, 1, 2, wail); F.px(1, 4, (pale, -1)); F.px(3, 4, (pale, -1))
    r.box('head', pale, 0, 22, -.3, 5, 5, 4, deco={'front': face})
    r.box('head', hair, 0, 27, .3, 6, 1, 5)
    for s in (-1, 1): r.box('head', hair, s * 3, 20, .3, 1, 7, 4)
    for n, x in (('hairB', 0), ('veilL', 2.5), ('veilR', -2.5)):
        r.bone(n, (x, 27, 2.3), 'head')
        r.box(n, hair if n == 'hairB' else veil, x, 15 if n == 'hairB' else 12, 2.6, 5 if n == 'hairB' else 2, 12 if n == 'hairB' else 15, 1)
        r.bone(n + '2', (x, 15 if n == 'hairB' else 12, 2.6), n)
        r.box(n + '2', veil, x, 6 if n == 'hairB' else 4, 2.6, 4 if n == 'hairB' else 2, 9 if n == 'hairB' else 8, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 3, 21, 0), 'chest')
        r.box('arm' + k, pale, s * 3.4, 14, 0, 1, 7, 1)
        r.box('arm' + k, veil, s * 3.6, 15, .5, 2, 6, 2)
        r.bone('fore' + k, (s * 3.4, 14.5, 0), 'arm' + k)
        r.box('fore' + k, pale, s * 3.4, 8.5, 0, 1, 6, 1)
        for dx in (-.5, .5): r.box('fore' + k, pale, s * 3.4 + dx, 6, 0, 1, 3, 1)
        r.bone('sleeve' + k, (s * 3.6, 15, 1.4), 'arm' + k)
        r.box('sleeve' + k, veil, s * 3.6, 7, 1.6, 2, 8, 1)
    B = r.base
    B.update({'tail0': (12, 0, 0), 'tail1': (16, 0, 0), 'tail2': (20, 0, 0), 'head': (8, 0, 8), 'veilL': (8, 0, 8), 'veilR': (8, 0, -8), 'hairB': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-40, 0, 16)); B['fore' + k] = (-24, 0, 0)
    flow = ['tail0', 'tail1', 'tail2', 'hairB', 'hairB2', 'veilL', 'veilL2', 'veilR', 'veilR2', 'sleeveL', 'sleeveR']
    r.spring(flow, 1.4, .28, (1, 0, 1), 40)

    def drift(t):
        return merge({'hover': (W(t, 2.6), 0, 0), 'body': (0, 0, W(t, 4, 1, .2)), 'head': (W(t, 3, 1, .3), W(t, 10, 1, .5), W(t, 6, 1, .1))},
                     chainwave(['tail0', 'tail1', 'tail2'], t, 8, 2, .15), sides('arm', (W(t, 8, 1, .3), 0, W(t, 6, 1, .2))),
                     {'veilL': (W(t, 6, 1, .2), 0, 0), 'veilR': (W(t, 6, 1, .45), 0, 0)})
    loop(r, 'idle', 3.4, drift)
    loop(r, 'walk', 1.6, lambda t: merge({'hover': (W(t, 2, 2), 0, 0), 'body': (16, 0, 0), 'head': (-14, 0, 0)}, chainwave(['tail0', 'tail1', 'tail2'], t, 10, 2, .15),
                                         {'tail0': (22, 0, 0)}, sides('arm', (30, 0, 0))))
    draw = merge({'chest': (-14, 0, 0), 'head': (-24, 0, 0), 'body': (-10, 0, 0)}, sides('arm', (-160, 0, 30)))
    lash = merge({'chest': (16, 0, 0), 'head': (8, 0, 0), 'body': (10, 0, 0)}, sides('arm', (-50, 0, -28)), sides('fore', (-20, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, draw), (.54, lash), (.74, lash), (1, {})], .54)
    huddle = merge({'chest': (30, 0, 0), 'head': (36, 0, 0)}, sides('arm', (-70, 0, -40)), sides('fore', (-60, 0, 0)))
    scream = merge({'chest': (-20, 0, 0), 'head': (-40, 0, 0)}, sides('arm', (-40, 0, 80)))
    once(r, 'awaken', .7, [(0, huddle), (.3, shake(huddle, 3)), (.58, scream), (.8, shake(scream, 5, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- O8. Plague Zombie

def plague_zombie():
    r = Rig('fiend_plague_zombie', 1208)
    skin = Mat('skin', '7e8e5a', 'skin', stain='3a4020')
    skind = Mat('skind', '5e6c44', 'skin')
    shirt = Mat('shirt', '7a6e58', 'tatter', rag=3, stain='4a5020')
    trou = Mat('trou', '3e3a4a', 'tatter', rag=2)
    mask = Mat('mask', 'a89878', 'tatter', rag=1, stain='5a4a30')
    beak = Mat('beak', '4a3a2a', 'leather')
    boil = Mat('boil', 'c8d060', 'skin')
    lens = Mat('lens', 'b8ff6a', 'glow')
    pus = Mat('pus', 'd8f070', 'glow')
    legs(r, 2, trou, skind, top=12, l1=6)
    r.bone('body', (0, 12, 0))
    r.box('body', trou, 0, 10.5, 0, 8, 3, 4)
    r.bone('chest', (0, 13, 0), 'body')

    def boils(F):
        for i, j in ((1, 2), (5, 5), (3, 7), (6, 1)):
            if i < F.w and j < F.h: F.px(i, j, (boil, 1)); F.px(i, j + 1, (boil, -1)) if j + 1 < F.h else None
    r.box('chest', skin, 0, 13, 0, 8, 9, 4, deco={'right': boils, 'back': boils})
    r.box('chest', shirt, 0, 15, 0, 9, 7, 5, deco={'front': lambda F: (F.rect(3, 3, 3, 3, (skin, 0)), F.px(4, 4, pus), F.px(3, 5, (boil, 0)))})
    for x, y, z in ((3.6, 19, -2.6), (-4.5, 16, .5), (2, 21.5, 2.6)): r.box('chest', boil, x, y, z, 1, 1, 1, deco={'front': lambda F: F.px(0, 0, pus)})
    r.bone('head', (0, 22, 0), 'chest')

    def wrap(F):
        for j in range(F.h):
            for i in range(F.w):
                if (i + j * 2) % 5 == 0: F.px(i, j, (mask, -1))
        F.px(1, 2, lens); F.px(F.w - 2, 2, lens); F.px(0, 2, (beak, 0)); F.px(F.w - 1, 2, (beak, 0)); F.px(2, 2, (beak, 0)); F.px(F.w - 3, 2, (beak, 0))
        F.px(1, 3, (beak, -1)); F.px(F.w - 2, 3, (beak, -1))
    r.box('head', skin, 0, 22, 0, 6, 6, 6, deco={'back': boils})
    r.box('head', mask, 0, 23, -.2, 7, 5, 7, deco={'front': wrap})
    r.box('head', beak, 0, 22.5, -5, 2, 2, 3)
    r.box('head', beak, 0, 22, -7, 1, 1, 2)
    r.box('head', Mat('hood', '3a3224', 'tatter', rag=2), 0, 27.5, .5, 7, 2, 7)
    r.bone('rag', (0, 23, 3.5), 'head')
    r.box('rag', mask, 0, 17, 3.6, 5, 6, 1)
    arms(r, 5, 22, shirt, skin, skind, 3, 6, 6, d=3)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('fore' + k, boil, s * 5 + s * 1.6, 12, -.5, 1, 1, 1)
    B = r.base
    B.update({'chest': (10, 0, 4), 'head': (-4, 0, -12)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-80, 6, 4)); B['fore' + k] = (-6, 0, 0); B['hand' + k] = (16, 0, 0)
    r.spring(['rag'], 1.8, .3, (1, 0, 1), 30)
    r.spring(['handL', 'handR'], 2.6, .3, (1, 0, 1), 18)
    loop(r, 'idle', 2.8, lambda t: merge(breathe(t, 1.4, 6), {'head': (0, 0, W(t, 8, 1, .3))}, sides('arm', (W(t, 5, 1, .1), 0, 0))))
    loop(r, 'walk', 1.3, lambda t: merge(stride(t, 20, 0, 22, 6), sides('arm', (W(t, 6, 1, .2), 0, 0)), {'head': (0, 0, W(t, 6))}))
    grab = merge({'chest': (-10, 0, 0)}, sides('arm', (-130, 0, 30)), sides('fore', (-20, 0, 0)))
    bite = merge({'chest': (16, 0, 0), 'head': (-10, 0, 0)}, sides('arm', (-60, 0, -16)), sides('hand', (-30, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, grab), (.54, bite), (.74, bite), (1, {})], .54)
    limp = merge({'chest': (40, 0, 10), 'head': (30, 0, 20)}, sides('arm', (70, 0, 0)))
    lurch = merge({'chest': (-12, 0, -6), 'head': (-24, 0, 0)}, sides('arm', (-80, 0, 20)))
    once(r, 'awaken', .7, [(0, limp), (.25, shake(limp, 6, 2)), (.6, lurch), (1, {})])
    return r


# ---------------------------------------------------------------- O9. Bloated Corpse

def bloated_corpse():
    r = Rig('fiend_bloated_corpse', 1209)
    skin = Mat('skin', '8a9070', 'skin', stain='4a3a4a')
    bloat = Mat('bloat', '9a8e8a', 'skin', stain='5a3a5a')
    skind = Mat('skind', '6a6e58', 'skin')
    rag = Mat('rag', '4e463a', 'tatter', rag=3)
    gas = Mat('gas', 'a8e070', 'glow')
    rot = '4a2a3a'
    legs(r, 3, rag, skind, w=3, d=3, top=10, l1=5)
    r.bone('body', (0, 10, 0))
    r.box('body', rag, 0, 8.5, .5, 9, 3, 6)
    r.bone('belly', (0, 12, -1), 'body')

    def stretch(F):
        c, m = F.w // 2, F.h // 2
        for i in range(F.w):
            for j in range(F.h):
                if abs(i - c) + abs(j - m) in (4, 5) and (i + j) % 3 == 0: F.px(i, j, rot)
        for a, b in ((c - 3, m - 1), (c + 2, m + 2)): F.px(a, b, (gas, -1)); F.px(a + 1, b, rot)
        F.px(c, m, (bloat, -2)); F.px(c, m + 1, (bloat, -1))
        for j in range(1, F.h - 1, 3): F.px(1, j, 1.2); F.px(F.w - 2, j + 1, 1)
    r.box('belly', bloat, 0, 8, -1.5, 13, 12, 11, deco={'front': stretch, 'left': stretch, 'right': stretch})
    r.bone('chest', (0, 19, 1), 'body')
    r.box('chest', skin, 0, 18, 1.5, 9, 6, 7)
    r.box('chest', rag, 0, 20, 1.5, 10, 4, 8)
    r.bone('head', (0, 24, 0), 'chest')

    def face(F):
        F.px(1, 1, 'e8e0a0'); F.px(3, 1, (skin, -2)); F.px(1, 2, -1); F.px(3, 2, -1.4)
        F.rect(1, 3, 3, 1, '2a1018'); F.px(2, 4, (skin, -1.5)); F.px(0, 0, -.8)
    r.box('head', skin, 0, 23, -1, 5, 5, 5, deco={'front': face})
    r.box('head', Mat('hair', '2a2620', 'hair'), 0, 28, -.5, 4, 1, 4)
    arms(r, 6, 23, rag, skind, skind, 2, 6, 7)
    B = r.base
    B.update({'chest': (-10, 0, 6), 'head': (10, 0, 22), 'body': (-4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (6, 0, 24)); B['fore' + k] = (-10, 0, 0); B['leg' + k] = mirror(s, (0, 0, 6))
    r.spring(['belly'], 2.2, .14, (1, 0, 1), 14)
    r.spring(['head'], 1.6, .25, (1, 0, 1), 20)
    r.spring(['handL', 'handR'], 2, .25, (1, 0, 1), 25)
    loop(r, 'idle', 3, lambda t: merge(breathe(t, 2, 4), {'belly': (W(t, 3), 0, W(t, 2, 2, .2))}))
    loop(r, 'walk', 1.6, lambda t: merge(stride(t, 16, .3, 16, 8), {'body': (0, 0, W(t, 8))}))
    heave = merge({'chest': (-20, 0, 0), 'body': (-10, 0, 0), 'belly': (-8, 0, 0)}, sides('arm', (-140, 0, 30)))
    flop = merge({'chest': (24, 0, 0), 'body': (10, 0, 0), 'belly': (10, 0, 0)}, sides('arm', (-50, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.38, heave), (.58, flop), (.78, flop), (1, {})], .58)
    slump = merge({'chest': (40, 0, 0), 'head': (20, 0, 0)}, sides('arm', (30, 0, 10)))
    once(r, 'awaken', .7, [(0, slump), (.3, shake(slump, 4)), (.6, merge({'chest': (-14, 0, 0), 'belly': (-10, 0, 0)}, sides('arm', (-40, 0, 40)))), (1, {})])
    return r


# ---------------------------------------------------------------- O10. Grave Knight

def grave_knight():
    r = Rig('fiend_grave_knight', 1210)
    rust = Mat('rust', '6a6058', 'metal', dirt='5a3018', stain='7a3a18')
    rustd = Mat('rustd', '4a4240', 'metal', dirt='5a3018')
    tab = Mat('tab', '4a1a1e', 'tatter', rag=4)
    chain = Mat('chain', '5a5450', 'chain')
    leather = Mat('leather', '2e2420', 'leather')
    blade = Mat('blade', '7a746c', 'metal', stain='7a3a18')
    gold = Mat('gold', '8a7040', 'gold')
    eye = Mat('eye', '8cffb0', 'glow')
    void = '0a0c0a'
    legs(r, 2.2, rustd, rust, w=3, d=3, top=14, l1=7)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, rustd, s * 2.2, 0, -.5, 3, 2, 4)
        r.box('shin' + k, rust, s * 2.2, 6, -1.8, 3, 2, 1)
    r.bone('body', (0, 14, 0))
    r.box('body', chain, 0, 11.5, 0, 7, 3, 4)
    r.box('body', leather, 0, 14, 0, 8, 1, 5, deco={'front': lambda F: F.px(F.w // 2, 0, gold)})

    def heraldry(F):
        c = F.w // 2
        for j in range(1, 6): F.px(c, j, (gold, -.5))
        F.px(c - 1, 2, (gold, -.5)); F.px(c + 1, 2, (gold, -.5))
    for n, z in (('tabF', -2.2), ('tabB', 2.2)):
        r.bone(n, (0, 14, z), 'body')
        r.box(n, tab, 0, 3, z, 5, 11, 1, deco={'front': heraldry} if z < 0 else None)
    r.bone('chest', (0, 15, 0), 'body')

    def cuirass(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, 1)
        F.rect(1, 3, F.w - 2, 4, (tab, 0)); heraldry(F) if F.w > 4 else None
        for i in range(1, F.w - 1, 2): F.px(i, 7, (tab, -1))
    r.box('chest', rust, 0, 15, 0, 8, 9, 5, deco={'front': cuirass})
    for s in (-1, 1):
        r.box('chest', rust, s * 5, 21.5, 0, 4, 3, 5)
        r.box('chest', rustd, s * 5.5, 20.5, 0, 4, 1, 6)
    r.bone('head', (0, 24, 0), 'chest')

    def visor(F):
        F.rect(0, 2, F.w, 1, void); F.px(1, 2, eye); F.px(F.w - 2, 2, eye)
        for j in range(4, F.h - 1): F.px(F.w // 2 - 1, j, void); F.px(F.w // 2 + 1, j, void) if j % 2 else None
        F.rect(0, 0, F.w, 1, 1)
    r.box('head', rust, 0, 24, 0, 6, 7, 6, deco={'front': visor})
    r.box('head', rustd, 0, 31, .5, 2, 1, 5)
    r.bone('plume', (0, 31.5, 2.5), 'head')
    r.box('plume', tab, 0, 26.5, 3.2, 2, 6, 1)
    arms(r, 5.2, 22, rustd, rust, leather, 3, 6, 6, d=3)
    r.bone('sword', (-5.2, 9.5, 0), 'handR')
    r.box('sword', leather, -5.2, 7, 0, 1, 5, 1)
    r.box('sword', gold, -5.2, 12, 0, 1, 1, 1)
    r.box('sword', rustd, -5.2, 6, 0, 1, 1, 7)

    def notched(F):
        for j in range(F.h):
            F.px(0, j, 1.5); F.px(F.w - 1, j, -.8)
            if j % 5 == 2: F.px(F.w - 1, j, None) if F.w > 2 else None
            if j % 4 == 1: F.px(1, j, ('8a4a2a'))
    r.box('sword', blade, -5.2, -15, 0, 1, 21, 4, deco={'left': notched, 'right': notched})
    r.box('sword', blade, -5.2, -16, 0, 1, 1, 2)
    B = r.base
    B.update({'armR': (-14, 0, -6), 'foreR': (-60, 0, 0), 'handR': (-10, 0, 0), 'armL': (-30, 0, 30), 'foreL': (-70, 0, 0), 'head': (6, 0, 0)})
    r.spring(['tabF', 'tabB', 'plume'], 1.6, .32, (1, 0, 1), 35)
    loop(r, 'idle', 3.2, lambda t: merge(breathe(t, 1, 6), {'sword': (W(t, 3, 1, .2), 0, 0)}))
    loop(r, 'walk', 1.3, lambda t: merge(stride(t, 22, .2, 26, 5), {'tabF': (pos(t, 18, 1, .5), 0, 0)}))
    over = {'armR': (-170, 0, -15), 'foreR': (40, 0, 0), 'handR': (-30, 0, 0), 'armL': (-150, 0, -25), 'foreL': (40, 0, 0), 'chest': (-14, -12, 0),
            'head': (-8, 8, 0), 'legL': (-16, 0, 0)}
    cleave = {'armR': (-34, 0, -5), 'foreR': (12, 0, 0), 'handR': (0, 0, 0), 'armL': (-36, 0, -20), 'chest': (16, 14, 0), 'head': (-14, -8, 0),
              'legR': (-26, 0, 0), 'legL': (22, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.36, over), (.56, cleave), (.76, cleave), (1, {})], .56)
    kneel = merge({'chest': (24, 0, 0), 'head': (30, 0, 0), 'armR': (-40, 0, 0)}, {'legL': (-70, 0, 0), 'shinL': (80, 0, 0)})
    once(r, 'awaken', .7, [(0, kneel), (.3, shake(kneel, 3, 2)), (.62, {'chest': (-10, 0, 0), 'head': (-20, 0, 0), 'armL': (-40, 0, 20)}), (1, {})])
    return r


# ---------------------------------------------------------------- O11. Crypt Archer

def crypt_archer():
    r = Rig('fiend_crypt_archer', 1211)
    bone = Mat('bone', 'd8d0b8', 'bone', ring=3, stain='6a5a3a')
    boned = Mat('boned', 'b0a890', 'bone', ring=2)
    hood = Mat('hood', '3e3a34', 'tatter', rag=3)
    cloak = Mat('cloak', '34302c', 'tatter', rag=4)
    wood = Mat('wood', '5a4028', 'wood')
    leather = Mat('leather', '4a3424', 'leather')
    feather = Mat('feather', 'c8c0b0', 'cloth')
    eye = Mat('eye', 'c8f0ff', 'glow')
    sock, string = '0e0c0c', 'e0d8c8'
    legs(r, 1.5, bone, boned, w=1, d=1, top=12, l1=6)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('shin' + k, boned, s * 1.5, 0, -.5, 2, 1, 3)
    r.bone('body', (0, 12, 0))
    r.box('body', bone, 0, 11, 0, 5, 2, 2)
    r.box('body', leather, 0, 12.5, 0, 6, 1, 3)
    r.box('body', hood, 0, 7, -.5, 4, 5, 1)
    r.bone('chest', (0, 13, 0), 'body')
    r.box('chest', bone, 0, 13, .5, 1, 9, 1)

    def ribs(F):
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, (bone, -.3 * (i in (0, F.w - 1))) if j % 2 == 0 else None)
    r.box('chest', bone, 0, 16, 0, 6, 6, 3, deco={'front': ribs, 'back': ribs, 'left': ribs, 'right': ribs, 'top': lambda F: None})
    r.box('chest', leather, 0, 15, 0, 7, 1, 4, deco={'front': lambda F: F.px(1, 0, (bone, 1))})
    for q in range(6): r.box('chest', leather, -2.5 + q * 1, 21.5 - q * 1.3, -1.8, 1, 1, 1)
    r.bone('quiver', (2, 22, 2), 'chest')
    r.box('quiver', leather, 2, 14, 2.5, 3, 8, 3)
    for dx, h in ((-.7, 3), (.3, 4), (1.2, 2)):
        r.box('quiver', wood, 2 + dx, 22, 2.5, 1, h, 1)
        r.box('quiver', feather, 2 + dx, 22 + h, 2.5, 1, 1, 1)
    r.bone('cloak', (0, 22, 2), 'chest')
    r.box('cloak', cloak, 0, 9, 4.3, 7, 13, 1)
    r.bone('head', (0, 22, 0), 'chest')

    def skull(F):
        F.px(1, 1, sock); F.px(F.w - 2, 1, sock); F.px(1, 2, eye); F.px(F.w - 2, 2, (eye, -1)); F.px(F.w // 2, 3, sock)
        for i in range(F.w): F.px(i, F.h - 1, string if i % 2 == 0 else sock)
    r.box('head', bone, 0, 22, 0, 5, 5, 5, deco={'front': skull})

    def hood_front(F):
        F.rect(1, 1, F.w - 2, F.h - 1, None)
    r.box('head', hood, 0, 21.5, .5, 7, 7, 7, deco={'front': hood_front, 'bottom': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, None)})
    r.box('head', hood, 0, 28.5, 2, 4, 2, 4)
    r.bone('hoodTail', (0, 27, 4), 'head')
    r.box('hoodTail', hood, 0, 21, 4.2, 5, 6, 1)
    arms(r, 4, 21, bone, boned, boned, 1, 6, 6)
    r.bone('bow', (4, 8.5, 0), 'handL')
    r.box('bow', wood, 4, 6, -1, 1, 5, 1)
    for k, (y, h, z) in enumerate([(11, 4, -1.5), (15, 3, -.5), (1, 5, -1.5), (-2, 3, -.5)]): r.box('bow', wood, 4, y, z, 1, h, 1)
    r.box('bow', leather, 4, 7.5, -1.2, 1, 2, 1)
    B = r.base
    B.update({'armL': (-30, 0, 10), 'foreL': (-40, 0, 0), 'bow': (60, 0, 0), 'armR': (-10, 0, -6), 'foreR': (-20, 0, 0), 'head': (6, 0, 0), 'chest': (6, 0, 0)})
    r.spring(['cloak', 'hoodTail'], 1.8, .3, (1, 0, 1), 35)
    r.spring(['quiver'], 3, .35, (1, 0, 1), 10)
    loop(r, 'idle', 2.8, lambda t: merge(breathe(t, .8, 10), {'head': (0, 0, W(t, 5, 1, .6))}))
    loop(r, 'walk', 1.1, lambda t: stride(t, 24, .4, 30, 4))
    draw = {'armL': (-90, -20, -10), 'foreL': (0, 0, 0), 'bow': (0, 0, -80), 'armR': (-90, 20, 10), 'foreR': (-90, 0, 0), 'chest': (0, 30, 0), 'head': (0, -28, 0)}
    jab = {'armL': (-70, 0, 0), 'bow': (20, 0, -80), 'armR': (-110, 0, 10), 'foreR': (-10, 0, 0), 'chest': (14, -10, 0), 'head': (-6, 6, 0), 'legL': (-20, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.34, draw), (.54, jab), (.74, jab), (1, {})], .54)
    sit = merge({'chest': (30, 0, 0), 'head': (40, 0, 0)}, sides('leg', (-60, 0, 0)), sides('shin', (80, 0, 0)), sides('arm', (20, 0, 0)))
    once(r, 'awaken', .7, [(0, sit), (.3, shake(sit, 6, 1)), (.6, {'chest': (-10, 0, 0), 'head': (-20, 20, 0)}), (1, {})])
    return r


FIENDS += [feral_vampire, wild_werewolf, ghoul, vampire_bat, zealot_hunter, wendigo, wailing_spirit, plague_zombie, bloated_corpse, grave_knight, crypt_archer]
FIEND_NAMES += ['Feral Vampire', 'Wild Werewolf', 'Ghoul', 'Vampire Bat', 'Zealot Hunter', 'Wendigo', 'Wailing Spirit', 'Plague Zombie', 'Bloated Corpse',
                'Grave Knight', 'Crypt Archer']
FIEND_IDS = ['fiend_' + f.__name__ for f in FIENDS]


# ---------------------------------------------------------------- review renderer (reads the exported rigs)


def load(name, glow=False):
    rig = json.loads((ASSETS / 'rigs' / (name + '.json')).read_text())
    tex = Image.open(ASSETS / 'textures/entity' / (name + '.png')).convert('RGBA')
    gp = ASSETS / 'textures/entity' / (name + '_glow.png')
    if glow: return rig, tex, (Image.open(gp).convert('RGBA') if gp.exists() else None)
    return rig, tex


def pose(rig, clip=None, progress=0., idle=0.):
    """Bone rotations in degrees, mirroring PactModel.setupAnim (idle always, one other clip)."""
    rot = {}
    for t in rig['tracks']:
        if t['clip'] == 'idle': u = idle % 1
        elif t['clip'] == clip: u = min(.999, progress)
        else: continue
        time, keys = u * t['duration'], t['keys']
        for i in range(1, len(keys)):
            a, b = keys[i - 1], keys[i]
            if time > b[0]: continue
            k = (time - a[0]) / max(1e-4, b[0] - a[0])
            v = rot.setdefault(t['bone'], [0, 0, 0])
            for ax in range(3): v[ax] += a[1 + ax] + (b[1 + ax] - a[1 + ax]) * k
            break
    return rot


def render(rig, tex, rot, yaw=0., pitch=10., S=6, light=True, glow=None, night=1., canvas=(80, 76), ground=66):
    """Software render of a rig. glow adds the emissive texture at full brightness on top (as the
    eyes render type does); night < 1 dims the lit base to preview the glow in darkness."""
    import numpy as np
    T = np.asarray(tex)
    G = np.asarray(glow).astype(float) if glow is not None else None

    def R(x, y, z):
        x, y, z = map(math.radians, (x, y, z))
        cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
        Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        return Rz @ Ry @ Rx
    V = R(pitch, 0, 0) @ R(0, yaw, 0)
    world = {'root': (np.eye(3), np.zeros(3))}
    faces = []
    Ld = np.array([-.45, -1., -.6]); Ld /= np.linalg.norm(Ld)
    for p in rig['parts']:
        PR, PT = world[p['parent']]
        r = rot.get(p['name'], (0, 0, 0))
        M = PR @ R(*r)
        Tt = PT + PR @ np.array(p['pivot'], float)
        world[p['name']] = (M, Tt)
        for (u, v, x, y, z, w, h, d) in p['boxes']:
            X0, Y0, Z0, X1, Y1, Z1 = x, y, z, x + w, y + h, z + d
            w, h, d = int(w), int(h), int(d)
            spec = [  # P0, P1 (texture u axis), P2 (texture v axis), texture rect, normal
                ((X0, Y0, Z0), (X1, Y0, Z0), (X0, Y1, Z0), (u + d, v + d, w, h), (0, 0, -1)),
                ((X1, Y0, Z1), (X0, Y0, Z1), (X1, Y1, Z1), (u + 2 * d + w, v + d, w, h), (0, 0, 1)),
                ((X0, Y0, Z1), (X0, Y0, Z0), (X0, Y1, Z1), (u, v + d, d, h), (-1, 0, 0)),
                ((X1, Y0, Z0), (X1, Y0, Z1), (X1, Y1, Z0), (u + d + w, v + d, d, h), (1, 0, 0)),
                ((X0, Y0, Z1), (X1, Y0, Z1), (X0, Y0, Z0), (u + d, v, w, d), (0, -1, 0)),
                ((X0, Y1, Z1), (X1, Y1, Z1), (X0, Y1, Z0), (u + d + w, v, w, d), (0, 1, 0))]
            for P0, P1, P2, rect, n in spec:
                pts = [V @ (Tt + M @ np.array(q, float)) for q in (P0, P1, P2)]
                nw = M @ np.array(n, float)
                nv = V @ nw
                if nv[2] >= -1e-6: continue
                b = 1.0
                if light: b = min(1., .5 + .55 * max(0., float(nw @ Ld)) + .12 * max(0., -float(nw[1])))
                faces.append((pts, rect, b))
    allp = np.array([q for f in faces for q in f[0]])
    W, H = int(canvas[0] * S), int(canvas[1] * S)
    ox, oy = W / 2, ground * S - 24 * S * math.cos(math.radians(pitch))
    img = np.zeros((H, W, 4), np.uint8)
    zb = np.full((H, W), np.inf)
    for pts, (tu, tv, tw, th), b in faces:
        p0, p1, p2 = [np.array([q[0] * S + ox, q[1] * S + oy, q[2]]) for q in pts]
        e1, e2 = p1 - p0, p2 - p0
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9: continue
        cs = [p0, p1, p2, p1 + e2]
        x0 = max(0, int(math.floor(min(c[0] for c in cs)))); x1 = min(W, int(math.ceil(max(c[0] for c in cs))))
        y0 = max(0, int(math.floor(min(c[1] for c in cs)))); y1 = min(H, int(math.ceil(max(c[1] for c in cs))))
        if x0 >= x1 or y0 >= y1: continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dx, dy = xs + .5 - p0[0], ys + .5 - p0[1]
        a = (dx * e2[1] - dy * e2[0]) / det
        c = (e1[0] * dy - e1[1] * dx) / det
        m = (a >= 0) & (a < 1) & (c >= 0) & (c < 1)
        if not m.any(): continue
        sc = T.shape[0] // 256   # supersampled skins (tools/mob17_paint.py): sc texels per model unit
        tx = np.clip(np.floor((tu + a * tw) * sc).astype(int), 0, T.shape[1] - 1)
        ty = np.clip(np.floor((tv + c * th) * sc).astype(int), 0, T.shape[0] - 1)
        col = T[ty, tx]
        m &= col[..., 3] > 25
        dep = p0[2] + a * e1[2] + c * e2[2]
        m &= dep < zb[y0:y1, x0:x1]
        zb[y0:y1, x0:x1][m] = dep[m]
        sh = col[..., :3] * b * night
        if G is not None:
            g = G[ty, tx]
            sh = sh + g[..., :3] * (g[..., 3:4] / 255) * .85
        sh = np.clip(sh, 0, 255).astype(np.uint8)
        img[y0:y1, x0:x1][m] = np.concatenate([sh, np.full(sh.shape[:2] + (1,), 255, np.uint8)], -1)[m]
    return Image.fromarray(img, 'RGBA')


def backdrop(w, h, S):
    bg = Image.new('RGBA', (w, h), (30, 24, 38, 255))
    d = ImageDraw.Draw(bg)
    for j in range(h):
        k = j / h
        d.line([(0, j), (w, j)], fill=(int(34 - 14 * k), int(27 - 12 * k), int(44 - 14 * k), 255))
    return bg


def tile(img, label, S, size=None):
    bb = img.getbbox() or (0, 0, 10, 10)
    pad = 2 * S
    x0, x1 = max(0, bb[0] - pad), min(img.width, bb[2] + pad)
    y0, y1 = max(0, bb[1] - pad), img.height
    crop = img.crop((x0, y0, x1, y1))
    w, h = size or (crop.width, crop.height + 18)
    out = backdrop(w, h, S)
    gy = h - 18 - (img.height - (66 * S - 24 * S * math.cos(math.radians(10))) - 0) * 0
    d = ImageDraw.Draw(out)
    ground = h - 18 - (y1 - y0 - (66 * S - 24 * S * math.cos(math.radians(10)) - y0)) - 0
    out.alpha_composite(crop, ((w - crop.width) // 2, h - 18 - crop.height))
    font = ImageFont.load_default(size=13)
    d.text((6, h - 16), label, fill=(226, 214, 190, 255), font=font)
    return out


def sheet(tiles, cols, gap=6, bg=(16, 12, 20, 255)):
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    W = max(sum(t.width for t in r) + gap * (len(r) + 1) for r in rows)
    H = sum(max(t.height for t in r) for r in rows) + gap * (len(rows) + 1)
    out = Image.new('RGBA', (W, H), bg)
    y = gap
    for r in rows:
        x = gap
        rh = max(t.height for t in r)
        for t in r:
            out.alpha_composite(t, (x, y + rh - t.height))
            x += t.width + gap
        y += rh + gap
    return out


def clips_of(rig):
    seen = []
    for t in rig['tracks']:
        if t['clip'] not in seen: seen.append(t['clip'])
    return seen


def strip(rig, tex, glow, clip, frames, S, yaw=-35, pitch=14):
    """A filmstrip of one clip (idle runs underneath, as in game)."""
    out = []
    for k in range(frames):
        u = k / (frames - 1) if clip not in ('idle', 'walk') else k / frames
        rot = pose(rig, None if clip == 'idle' else clip, u, u if clip == 'idle' else 0)
        out.append(tile(render(rig, tex, rot, yaw, pitch, S), f'{clip} {u:.2f}', S))
    return out


def review(out):
    """Per rig: turnaround, a night view with the glow, and filmstrips of every clip."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    S = 4
    for name in (sys.argv[sys.argv.index('--render') + 2:] or IDS + FIEND_IDS):
        rig, tex, glow = load(name, True)
        rows = [[tile(render(rig, tex, pose(rig), 0, 8, S), 'front', S), tile(render(rig, tex, pose(rig), -35, 14, S), '3/4', S),
                 tile(render(rig, tex, pose(rig), 90, 5, S), 'side', S), tile(render(rig, tex, pose(rig), 180, 10, S), 'back', S),
                 tile(render(rig, tex, pose(rig), -35, 14, S, glow=glow, night=.28), 'night + glow', S)]]
        for c in clips_of(rig):
            n = 10 if c in TICKS else 8
            rows.append(strip(rig, tex, glow, c, n, S))
        sheet([sheet(r, len(r), 4, (24, 18, 30, 255)) for r in rows], 1, 0).save(out / (name + '.png'))
        tex.resize((512, 512), Image.NEAREST).save(out / (name + '_tex.png'))
        if glow is not None:
            g = Image.new('RGBA', (256, 256), (0, 0, 0, 255)); g.alpha_composite(tex.point(lambda v: v // 4)); g.alpha_composite(glow)
            g.resize((512, 512), Image.NEAREST).save(out / (name + '_glowtex.png'))
        print('rendered', name)


def compare(out, before, names):
    """Before/after of each rig: close-up 3/4 front and back at S=9, and at in-game size (S=3)."""
    out, before = Path(out), Path(before)
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        rig, tex = load(name)
        old = Image.open(before / (name + '.png')).convert('RGBA')
        row = []
        for S, views in ((9, ((-35, 14), (145, 14))), (3, ((-35, 14),))):
            for yaw, pitch in views:
                for t, lab in ((old, 'before'), (tex, 'after')):
                    row.append(tile(render(rig, t, pose(rig), yaw, pitch, S), f'{lab} S{S}', S))
        sheet(row, len(row), 4, (24, 18, 30, 255)).save(out / (name + '_cmp.png'))
        print('compared', name)


def lineup(ids, names, S, path, cols, before=None):
    """The lineup with glow; with a before directory, a strip of before/after close-ups follows."""
    tiles = []
    for name, label in zip(ids, names):
        rig, tex, glow = load(name, True)
        tiles.append(tile(render(rig, tex, pose(rig, None, 0, .3), -32, 12, S, glow=glow, night=.62), label, S))
    (ROOT / 'docs/gallery').mkdir(parents=True, exist_ok=True)
    parts = [sheet(tiles, cols)]
    if before and Path(before).is_dir():
        pairs = []
        for name, label in zip(ids, names):
            if not (Path(before) / (name + '.png')).exists(): continue
            rig, tex = load(name)
            old = Image.open(Path(before) / (name + '.png')).convert('RGBA')
            pairs.append(sheet([tile(render(rig, old, pose(rig), -35, 14, S), label + ' before', S),
                                tile(render(rig, tex, pose(rig), -35, 14, S), 'after', S)], 2, 2, (40, 30, 48, 255)))
        parts.append(sheet(pairs, cols if len(ids) > 9 else 5))
    sheet(parts, 1, 0).convert('RGB').save(path)


def gallery(before=None):
    lineup(IDS, NAMES, 5, ROOT / 'docs/gallery/bosses-0.3.png', 9, before)
    lineup(FIEND_IDS, FIEND_NAMES, 6, ROOT / 'docs/gallery/fiends-0.3.png', 7, before)
    S = 3
    rows = []
    for name, label in zip(IDS, NAMES):
        rig, tex, glow = load(name, True)
        row = [tile(render(rig, tex, pose(rig), -32, 12, S, glow=glow), label, S)]
        for c in clips_of(rig):
            if c in PEAK:
                row.append(tile(render(rig, tex, pose(rig, c, PEAK[c][0]), -32, 12, S, glow=glow), c + ' (tell)', S))
                row.append(tile(render(rig, tex, pose(rig, c, PEAK[c][1]), -32, 12, S, glow=glow), c + ' (hit)', S))
        rows.append(sheet(row, len(row), 4, (24, 18, 30, 255)))
    W = max(r.width for r in rows)
    out = Image.new('RGBA', (W, sum(r.height for r in rows)), (16, 12, 20, 255))
    y = 0
    for r in rows:
        out.alpha_composite(r, (0, y)); y += r.height
    out.convert('RGB').save(ROOT / 'docs/gallery/boss-clips-0.3.png')
    print('gallery written')


if __name__ == '__main__':
    if '--render' in sys.argv: review(sys.argv[sys.argv.index('--render') + 1])
    elif '--compare' in sys.argv:
        k = sys.argv.index('--compare')
        compare(sys.argv[k + 1], sys.argv[k + 2], sys.argv[k + 3:] or IDS + FIEND_IDS)
    elif '--gallery' in sys.argv: gallery(sys.argv[sys.argv.index('--gallery') + 1] if len(sys.argv) > sys.argv.index('--gallery') + 1 else None)
    else:
        only = sys.argv[1:]
        for f in BOSSES + FIENDS:
            if not only or f.__name__ in only or 'fiend_' + f.__name__ in only or 'boss_' + f.__name__ in only: f().save()
