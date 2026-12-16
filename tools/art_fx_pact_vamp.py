"""Pact-level art props of the vampire (blood and shadow geometry): the 36 common arts, the 5 innate powers and the transformations (docs/ART_FX.md).

Rigs afx_pact_<pact>_<name>, registered with art_fx_lib.prop('pact_<pact>', name, kind) and built by tools/art_fx.py.
"""
import math

import numpy as np

from art_fx_lib import (ARig, FACE_LV, Mat, Mk, Spr, blot, chain, clampi, combo, erode, fixed, hsh, line_px, prop, ramp, spin, sway)
from boss_props import faceted  # noqa: E402
from art_fx_blood import bat_wing_mask, flip_h, flip_v, line_on, ring_mask, disc_mask, put_glow  # noqa: E402

TAU = math.tau

# ---------------------------------------------------------------------------------------------------------------- palettes
RUBY = ramp('1a0308', '4a0a16', '86122a', 'c01e3c', 'e8506a', 'ffb4c0')        # coagulated blood crystal
WINE = ramp('0a0206', '24060f', '460c1e', '6e1630', '98264a', 'c24868')         # old wine, wet
OBS = ramp('05030a', '110a1c', '1e1530', '2e2246', '463a66', '6e6290')          # obsidian shadow with a violet cast
IVO = ramp('2a2224', '5c4e4a', 'a09080', 'd4c8b0', 'f6eed8')                    # bone
MIST = ramp('3a0a18', '6a1228', '9a2040', 'c83a58', 'ee6a82', 'ffb4c4')         # crimson mist, mid tones (drawn translucent)
NG = {f: 0 for f in FACE_LV}


def glowmat(rp, mid=4, g=1.):
    return Mat(rp, mid=mid, face=NG, glow=g, bevel=False)


def flatten(sp):
    return sp


def crossed(r, parent, name, spr, at, yaw=0, tilt=(0, 0), n=3, planes=2):
    """A faceted sprite standing upright in two crossed planes (a shard seen from every side), tilted and turned as a whole."""
    x, up, z = at
    g = r.bone(name, parent, (x, up, z))
    r.motion(g, base=(tilt[0], yaw, tilt[1]))
    for q in range(planes):
        b = r.bone(f'{name}p{q}', g, (x, up, z))
        r.motion(b, base=(0, 90 * q / planes * 2 if planes == 2 else 60 * q, 0))
        r.slab(b, spr, x, up, z, n=n, inset=1)
    return g


def shard(w, h, rp, lean=0., core=True, jag=1, hot=5):
    """An upright faceted crystal: a left facet, a lit centre, a right facet, a bright vein down the middle."""
    tx = w * .5 + lean
    sl, sr = w * .22 + jag * .5, w * .78 - jag * .3
    outline = [(w * .1, h), (0, h * .62), (sl, h * .32), (tx - 1.2, h * .08), (tx, 0), (tx + 1.4, h * .1), (sr, h * .24), (w * .92, h * .46), (w, h * .66), (w * .9, h)]
    a, b = w * .36, w * .66
    facets = [([(tx, 0), (sl, h * .32), (0, h * .62), (w * .1, h), (a, h)], 4),
              ([(tx, 0), (a, h), (b, h)], 3),
              ([(tx, 0), (b, h), (w * .9, h), (w, h * .66), (w * .92, h * .46), (sr, h * .24)], 2)]

    def extra(tone, out):
        if core:
            cm = Mk(w, h).line([(tx, h * .2), (tx - 1, h * .42), (tx + .4, h * .6), (tx - .6, h * .82)], 1.6).mask() & out
            tone[cm] = 1
        return tone
    sp = faceted(w, h, outline, facets, rp, rp[1], extra=extra)
    return sp


# ================================================================================================================ LANCE
@prop('pact_vampire', 'lance', 'fly')
def lance(r):
    r.bone('fx', 'root', (0, 0, 0))
    L, H, cy = 32, 15, 7.5
    T = lambda pts: [(x * .94, (y - 5.5) * 1.45 + cy) for x, y in pts]
    side_out = [(0, cy), (2, 3.8), (6, 3.3), (8.5, .2), (12.5, 3.1), (20, 3.8), (L, cy), (20, 7.2), (12.5, 7.9), (8.5, 10.8), (6, 7.7), (2, 7.2)]
    up_f = [(0, cy), (2, 3.8), (6, 3.3), (8.5, .2), (12.5, 3.1), (20, 3.8), (L, cy)]
    lo_f = [(0, cy), (2, 7.2), (6, 7.7), (8.5, 10.8), (12.5, 7.9), (20, 7.2), (L, cy)]

    def extra(tone, out):
        core = Mk(L, H).line([(3, cy + 1), (L - 5, cy + 1)], 1.5).mask() & out
        tone[core] = 1
        return tone
    side_out, up_f, lo_f = T(side_out), T(up_f), T(lo_f)
    sp = faceted(L, H, side_out, [(up_f, 4), (lo_f, 2)], RUBY, RUBY[1], extra=extra)
    sp.paint([(x, 6) for x in range(7, L - 6, 1)], RUBY[5], 1.)
    sp.paint([(L - 1, 7), (L - 2, 7)], (255, 232, 236), 1.)
    sp.g[sp.a & (np.arange(L)[None, :] > 9)] = np.maximum(sp.g[sp.a & (np.arange(L)[None, :] > 9)], .35)
    tb = r.bone('side', 'fx', (0, 6, 0))
    r.motion(tb, base=(0, 90, 0))
    r.plate(tb, sp, 0, 6 - H / 2, 0, 1)
    # top view: a leaf-shaped blade with barbs left and right
    TW = 14
    S_ = lambda pts: [(x * 1.25 + .5, y * .94) for x, y in pts]
    top_out = S_([(5.5, 0), (7.4, 1.6), (10.8, 8.5), (8.4, 11), (7.2, 14), (6.3, L), (5.4, L), (4.7, 14), (2.6, 11), (.2, 8.5), (3.6, 1.6)])
    tl = S_([(5.5, 0), (3.6, 1.6), (.2, 8.5), (2.6, 11), (4.7, 14), (5.4, L)])
    tr = S_([(5.5, 0), (7.4, 1.6), (10.8, 8.5), (8.4, 11), (7.2, 14), (6.3, L), (5.4, L)])
    # sprite drawn tail on the first row: flip so the point (last row) faces -z
    top = faceted(TW, L, [(x, L - y) for x, y in top_out], [([(x, L - y) for x, y in tl], 4), ([(x, L - y) for x, y in tr], 2)], RUBY, RUBY[1])
    top.paint([(6, y) for y in range(2, L - 5)], RUBY[5], 1.)
    r.flatplate('fx', top, 0, 6 - .5, 0)
    # clots trailing the shaft
    for k, (x, up, z, w, h, d) in enumerate([(-1, 5, 16, 2, 2, 3), (1, 8, 19, 2, 2, 2), (-2, 3, 22, 2, 3, 2), (0, 6, 25, 1, 1, 3)]):
        r.box('fx', x, up, z, w, h, d, Mat(WINE, mid=4, glow=.4))
    return r


# ================================================================================================================ CRYSTAL CLUSTER
@prop('pact_vampire', 'crystal', 'stand')
def crystal(r):
    r.bone('fx', 'root', (0, 0, 0))
    wet = Mat(WINE, mid=2, vgrad=.3, detail=lambda f, i, j, W, H: (blot(i, j, 3, 4) * .7 if f == 'top' else 0) + (1.4 if f == 'top' and (i * 3 + j * 5) % 11 == 0 else 0))
    for (x, z, w, d, h) in [(-9, -9, 18, 18, 1), (-7, -6, 14, 12, 2)]:
        r.box('fx', x, 0, z, w, h, d, wet)
    spec = [(0, 0, 0, 12, 30, (-3, 3), 1, 0), (-6, 3, 100, 10, 22, (10, -12), -1, 1), (6, 3, 210, 9, 18, (-12, 12), 1, 0), (-1, -7, 300, 8, 14, (14, 4), 0, 1), (7, -5, 40, 6, 11, (-16, 16), 0, 0)]
    for k, (x, z, yaw, w, h, tilt, lean, jag) in enumerate(spec):
        spr = shard(w, h, RUBY, lean, True, 1 + jag)
        crossed(r, 'fx', f'sh{k}', spr, (x, 2, z), yaw, tilt)
    # blood beads glowing at the base
    for k, (x, z) in enumerate([(-7, -6), (8, 1), (-4, 7), (3, -8)]):
        r.box('fx', x, 2, z, 1.5, 1.5, 1.5, glowmat(RUBY, 4, .9))
    return r


# ================================================================================================================ NOVA (splash coronet)
@prop('pact_vampire', 'nova', 'ground')
def nova(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = (N - 1) / 2
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    crater = rr <= 9.5
    rim = (rr > 9.5) & (rr <= 12)
    spikes = np.zeros((N, N), bool)
    tips = np.zeros((N, N), bool)
    for k in range(12):
        a = k * TAU / 12 + .13
        L_ = 23 if k % 2 == 0 else 17
        ux, uy = math.cos(a), math.sin(a)
        along = dx * ux + dy * uy
        across = np.abs(-dx * uy + dy * ux)
        w0 = 3.2 if k % 2 == 0 else 2.5
        spikes |= (along > 10) & (along < L_) & (across < (L_ - along) / (L_ - 10) * w0 + .15)
        tips |= (np.hypot(dx - ux * (L_ + 1.2), dy - uy * (L_ + 1.2)) < 1.6) & (k % 2 == 0)
    sp = Spr(N, N)
    sp.layer(crater, WINE, R=4, bias=1.0, lo=.25, hi=.95, ol=WINE[1])
    sp.layer(rim, RUBY, R=2, bias=1.4, lo=.25, hi=.95, ol=RUBY[1])
    sp.layer(spikes, RUBY, R=2, bias=1.8, lo=.2, hi=.95, ol=RUBY[1], glow=spikes & (rr > 17))
    sp.layer(tips, RUBY, R=2, bias=3.0, outline=False, glow=tips)
    # a bright pool in the crater
    pool = rr <= 4.6
    sp.layer(pool, RUBY, R=3, bias=1.6, lo=.2, hi=.95, ol=RUBY[2], glow=pool)
    sp.paint([(int(c - 2), int(c - 2)), (int(c - 1), int(c - 3))], RUBY[5], 1.)
    r.flatplate('fx', sp, 0, 0, 0)
    ring = r.bone('ring', 'fx', (0, 1, 0))
    r.motion(ring, 9.0, spin(1, 1, -1))
    # a ring of small standing drops that turn above the crater rim
    for k in range(6):
        a = math.radians(60 * k)
        b = r.bone(f'dr{k}', ring, (0, 1, 0))
        r.motion(b, base=(0, 60 * k, 0))
        r.box(b, -.5, 1, -13.5, 1, 3, 1, Mat(RUBY, mid=3, glow=.5))
    return r
from boss_props import chain as bchain  # noqa: E402


def edge_glow(sp, col, g=.9, step=1):
    edge = sp.a & ~erode(sp.a)
    for k, (y, x) in enumerate(zip(*np.nonzero(edge))):
        if k % step == 0:
            sp.rgb[y, x] = col
            sp.g[y, x] = g
    return sp


# ================================================================================================================ BAT (one of a storm)
def storm_wing(w=11, h=8):
    """A top-view-ish bat wing standing in the x/up plane, root at the left: forearm, three finger ribs, scalloped membrane."""
    m = Mk(w, h).poly([(0, 2.2), (w * .28, 0), (w * .62, .6), (w, h * .42), (w * .82, h * .5), (w * .8, h), (w * .6, h * .62), (w * .5, h), (w * .33, h * .64), (w * .18, h * .9), (0, h * .62)]).mask()
    sp = Spr(w, h)
    sp.layer(m, WINE, R=2, vgrad=-.5, bias=1.8, lo=.2, hi=.95, ol=OBS[1])
    for (tx, ty) in ((w - 1, h * .42), (w * .8, h - 1), (w * .5, h - 1)):
        line_on(sp, [(w * .28, 1), (tx, ty)], OBS[2])
    sp.paint([(x, 0) for x in range(2, int(w * .6))], WINE[5], .4)
    return sp


@prop('pact_vampire', 'bat', 'fly')
def bat(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 6
    body = Mat(OBS, mid=3, vgrad=.4)
    r.box('fx', -1.5, up - 1.5, -1, 3, 3, 6, body)                       # torso
    r.box('fx', -2, up - 1.5, -4.5, 4, 3, 3.5, Mat(OBS, mid=4, vgrad=.3,   # head, eyes and a fanged mouth
          detail=lambda f, i, j, W, H: ((RUBY[5], 1.) if f == 'front' and j == 0 and i in (0, W - 1) else (IVO[4], 0.) if f == 'front' and j == H - 1 and i in (1, W - 2) else 0)))
    r.box('fx', -2, up + 1.5, -3.6, 1, 2, 1, body)
    r.box('fx', 1, up + 1.5, -3.6, 1, 2, 1, body)                         # ears
    r.box('fx', -.5, up - 1, 5, 1, 1, 3, body)                           # tail
    r.box('fx', -.5, up - 2.2, -2, 1, 1, 2, glowmat(RUBY, 4, .7))        # a hot belly stripe
    for side in (-1, 1):
        spr = storm_wing()
        if side < 0: spr = flip_h(spr)
        wb = r.bone(f'w{side}', 'fx', (side * 1.5, up + 1, 0))
        r.motion(wb, .55, sway(44, 2, 0 if side > 0 else .5), (0, 0, side * 10))
        r.plate(wb, spr, side * (1.5 + spr.w / 2), up + 1 - spr.h + 2, 0, 1)
    return r


# ================================================================================================================ MIST VEIL
def banner(w, h, seed):
    m = np.zeros((h, w), bool)
    for x in range(w):
        top = 1.5 + 1.6 * math.sin(x * .55 + seed)
        strand = 7 * abs(math.sin(x * .8 + seed * 1.7)) ** .7 + (x % 4 == 0) * 3
        bot = h - 1 - strand
        for y in range(h):
            if top <= y <= bot: m[y, x] = True
    m &= ~(np.arange(w)[None, :] < 1) | True
    sp = Spr(w, h)
    sp.layer(m, MIST, R=3, vgrad=-.9, bias=1.3, lo=.2, hi=.95, ol=MIST[1])
    yy, xx = np.mgrid[0:h, 0:w]
    sp.g[sp.a & (yy > h * .35)] = .55
    return sp


@prop('pact_vampire', 'mist', 'stand')
def mist(r):
    r.bone('fx', 'root', (0, 0, 0))
    core = r.bone('core', 'fx', (0, 0, 0))
    r.motion(core, 9.0, spin(1, 1, 1))
    r.box(core, -1.5, 2, -1.5, 3, 24, 3, glowmat(MIST, 3, .7))
    n = 5
    for k in range(n):
        a = 360. / n * k
        g = r.bone(f'b{k}', core, (0, 2, 0))
        r.motion(g, base=(0, a, 0))
        sw = r.bone(f'bs{k}', g, (0, 2, -7))
        r.motion(sw, 3.0 + k * .4, sway(7, 0, k * .2), (-6, 0, 0))
        spr = banner(18, 30 - (k % 2) * 4, k)
        r.plate(sw, spr, 0, 4 + (k % 2) * 2, -7, 1)
    # a low swirl of mist on the ground
    N = 36
    c = (N - 1) / 2
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    arms = ((ang * 2 + rr * .35) % TAU < 2.1) & (rr > 5) & (rr < 17)
    sp = Spr(N, N)
    sp.layer(arms | (rr < 5), MIST, R=2, bias=1.3, lo=.2, hi=.95, ol=MIST[1], glow=arms)
    sw2 = r.bone('swirl', 'fx', (0, 1, 0))
    r.motion(sw2, 12.0, spin(1, 1, -1))
    r.flatplate(sw2, sp, 0, 1, 0)
    return r


# ================================================================================================================ BLOOD SCUTE
@prop('pact_vampire', 'plate', 'stand')
def plate(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 16, 22
    m = Mk(W, H).poly([(8, 0), (11.5, 3), (15.5, 8), (15.5, 14), (11.5, 19), (8, 22), (4.5, 19), (.5, 14), (.5, 8), (4.5, 3)]).mask()
    sp = Spr(W, H)
    sp.layer(m, OBS, R=2, vgrad=-.3, bias=1.4, ol=OBS[0])
    inner = erode(m, 2)
    sp.layer(inner, RUBY, R=4, vgrad=-.5, bias=1.3, lo=.2, hi=.95, ol=RUBY[1])
    # veins: a trunk and branches, darker than the plate
    for pts in ([(8, 5), (8, 11), (7, 16)], [(8, 11), (4.5, 8.5), (3.2, 5.6)], [(8, 11), (11.8, 8.5), (12.8, 5.8)], [(7.6, 13.5), (4.4, 15.6)], [(8.2, 13.5), (11.8, 15.6)]):
        line_on(sp, pts, RUBY[1])
    gem = Mk(W, H).ellipse(8, 11, 2.2, 2.8).mask()
    sp.layer(gem, RUBY, R=2, bias=3.2, ol=RUBY[4], glow=gem)
    sp.paint([(7, 10), (7, 9)], RUBY[5], 1.)
    sp.paint([(8, 1), (8, 2), (8, 20), (8, 21)], OBS[5], 0)
    r.slab('fx', sp, 0, 4, 0, n=3, inset=1)
    # a pair of short crystal thorns on the crown
    for x in (-3, 3):
        r.box('fx', x - .5, 25, -.5, 1, 3, 1, Mat(RUBY, mid=4, glow=.4))
    return r


# ================================================================================================================ VEIN TENDRIL
VEIN = RUBY


def vein_mat(k):
    def detail(f, i, j, W, H):
        v = 0
        if f in ('front', 'back') and i in (W // 2,): v -= 1.2
        if f == 'top' and (i + j) % 3 == 0: v -= .6
        if k % 2 == 0 and f in ('left', 'right') and j % 3 == 0: v -= .8
        return v
    return Mat(WINE, mid=3, vgrad=.3, detail=detail)


@prop('pact_vampire', 'vein', 'stand')
def vein(r):
    r.bone('fx', 'root', (0, 0, 0))
    pool = Mat(WINE, mid=2, vgrad=.3, detail=lambda f, i, j, W, H: (blot(i, j, 3, 8) * .6) if f == 'top' else 0)
    for (x, z, w, d, h) in [(-8, -8, 16, 16, 1), (-6, -5, 12, 10, 2)]:
        r.box('fx', x, 0, z, w, h, d, pool)
    # trunk: a thick curving vein
    segs = [(6, 5), (5, 5), (5, 5), (4, 5), (3, 4)]
    names = bchain(r, 'fx', 'trunk', (0, 2, 0), 0, segs, [6, -10, 12, -12, 30], vein_mat, anim=lambda k, n: (4.0, combo(sway(3 + k * .8, 0, k * .1), sway(3 + k * .7, 2, .3 + k * .1))))
    # two side veins
    for q, (up, yaw, bends) in enumerate([(9, 140, [34, 10, -20]), (14, -110, [40, 14, -26])]):
        bchain(r, names[1 if q == 0 else 2], f'br{q}', (0, up, 0), yaw, [(3, 5), (3, 4), (2, 4)], bends, vein_mat,
               anim=lambda k, n, q=q: (3.5, sway(6 + k * 2, 0, q * .3 + k * .1)))
    head = names[-1]
    top = 2 + sum(h for _, h in segs)
    # the hooked bulb: a swollen pulsing node with a curved barb
    r.box(head, -3, top, -3, 6, 5, 6, Mat(WINE, mid=4, vgrad=.3, glow=.25))
    r.box(head, -2, top + 1, -4, 4, 3, 1, glowmat(RUBY, 4, .9))
    hook = r.bone('hook', head, (0, top + 5, 0))
    r.motion(hook, base=(0, 0, 0))
    for k, (x, up, w, h) in enumerate([(-1, top + 5, 2, 3), (0, top + 7, 2, 2), (1, top + 8, 2, 2), (2, top + 7, 1, 1)]):
        r.box(hook, x - .5, up, -1, w, h, 2, Mat(RUBY, mid=3 + (k > 1), glow=.4))
    return r


# ================================================================================================================ CHALICE
@prop('pact_vampire', 'chalice', 'stand')
def chalice(r):
    r.bone('fx', 'root', (0, 0, 0))
    iron = Mat(OBS, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: 1.2 if (f == 'top' and (i + j) % 4 == 0) else 0)
    gilt = Mat(IVO, mid=3, vgrad=.3)
    # base: a stepped dais of black iron
    for (x, w, h) in [(-8, 16, 1), (-6, 12, 2), (-4, 8, 3)]:
        r.box('fx', x, 0, x, w, h, w, iron)
    # three fang feet curling out of the base
    for k in range(3):
        a = 120 * k
        b = r.bone(f'ft{k}', 'fx', (0, 1, 0))
        r.motion(b, base=(0, a, 0))
        for (z, up, w, h) in [(-8, 1, 3, 3), (-9, 3, 2, 3), (-9, 5, 1, 2)]:
            r.box(b, -w / 2, up, z, w, h, 2, Mat(IVO, mid=4 - (up > 3), vgrad=.4))
    # stem with a node
    r.column('fx', 0, 6, 0, 3, 5, iron)
    r.column('fx', 0, 10, 0, 6, 3, Mat(IVO, mid=3))
    r.column('fx', 0, 13, 0, 3, 4, iron)
    # bowl: widening steps
    bowl = Mat(OBS, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (-.8 if f in ('front', 'back', 'left', 'right') and i % 5 == 2 else 0))
    for (w, h, up) in [(6, 2, 17), (9, 3, 19), (12, 3, 22), (13, 3, 25)]:
        r.column('fx', 0, up, 0, w, h, bowl)
    r.column('fx', 0, 28, 0, 14, 1, gilt)                              # rim
    # the blood: a brimming surface and a crest of heaped drops
    r.box('fx', -5.5, 27, -5.5, 11, 1, 11, glowmat(RUBY, 3, .9))
    crest = r.bone('crest', 'fx', (0, 28, 0))
    r.motion(crest, 4.0, sway(3, 0, 0))
    for (x, z, s_) in [(-2, -1, 3), (1, 1, 3), (-1, 2, 2), (2, -2, 2)]:
        r.box(crest, x - s_ / 2, 28, z - s_ / 2, s_, s_, s_, glowmat(RUBY, 4, 1.))
    # a rivulet over the lip
    for (up, h) in [(23, 5), (20, 3)]:
        r.box('fx', -.5, up, -7.3 if up > 20 else -6.8, 1, h, 1, glowmat(RUBY, 3, .8))
    return r


# ================================================================================================================ UMBRA
def umbra_sprite(w, h):
    tx = w / 2
    outline = [(tx, 0), (w * .92, h * .32), (w, h * .52), (w * .84, h * .78), (tx, h), (w * .16, h * .78), (0, h * .52), (w * .08, h * .32)]
    f = [([(tx, 0), (w * .08, h * .32), (0, h * .52), (w * .16, h * .78), (tx, h)], 3),
         ([(tx, 0), (tx, h), (w * .84, h * .78), (w, h * .52), (w * .92, h * .32)], 1)]
    sp = faceted(w, h, outline, f, OBS, OBS[0])
    # a thin crimson cut line across the shard and bright edge lines
    line_on(sp, [(w * .08, h * .32), (tx, h * .22), (w * .92, h * .32)], RUBY[3], .9)
    line_on(sp, [(0.5, h * .52), (w - 1.5, h * .52)], RUBY[2], .6)
    sp.paint([(int(tx), y) for y in range(2, int(h * .2))], OBS[5], 0)
    return sp


@prop('pact_vampire', 'umbra', 'stand')
def umbra(r):
    r.bone('fx', 'root', (0, 0, 0))
    big = umbra_sprite(14, 38)
    top = umbra_sprite(11, 14)                              # the sliced-off cap, floating apart
    b = r.bone('main', 'fx', (0, 4, 0))
    r.motion(b, 6.0, combo(sway(3, 0, 0), spin(1, 1, 1)))
    for q in range(2):
        pb = r.bone(f'mp{q}', b, (0, 4, 0))
        r.motion(pb, base=(0, 90 * q, 0))
        r.slab(pb, big, 0, 4, 0, n=3, inset=1)
    c = r.bone('cap', 'fx', (0, 46, 0))
    r.motion(c, 4.0, combo(sway(6, 2, .3), spin(1, 2, -1)))
    for q in range(2):
        pb = r.bone(f'cp{q}', c, (0, 46, 0))
        r.motion(pb, base=(0, 90 * q, 0))
        r.slab(pb, top, 0, 46, 0, n=2, inset=1)
    # ring of ink around the foot
    ring = r.bone('foot', 'fx', (0, 0, 0))
    r.motion(ring, 10.0, spin(1, 1, 1))
    for k in range(8):
        a = r.bone(f'f{k}', ring, (0, 0, 0))
        r.motion(a, base=(0, 45 * k, 0))
        r.box(a, -1.5, 0, -10, 3, 1, 3, Mat(OBS, mid=2 + (k % 2) * 2, glow=.0))
        r.box(a, -.5, 1, -9.5, 1, 1, 1, glowmat(RUBY, 3, .9))
    return r


# ================================================================================================================ DROP (a big falling tear)
@prop('pact_vampire', 'drop', 'fly')
def drop(r):
    r.bone('fx', 'root', (0, 0, 0))
    L, H = 26, 14
    m = Mk(L, H).ellipse(8.5, 7, 8, 6.6).poly([(12, 2.2), (L, 7), (12, 11.8)]).mask()
    adj = np.zeros((H, L))
    sp = Spr(L, H)
    sp.layer(m, RUBY, R=5, vgrad=-.6, bias=1.5, lo=.1, hi=.95, ol=RUBY[1], glow=m & (np.arange(L)[None, :] > 3))
    sp.g[sp.a] = .45
    sp.paint([(5, 3), (6, 3), (4, 4), (4, 5)], RUBY[5], 1.)
    sp.paint([(L - 1, 7)], (255, 230, 235), 1.)
    tb = r.bone('side', 'fx', (0, 6, 0))
    r.motion(tb, base=(0, 90, 0))
    r.plate(tb, sp, 0, 6 - H / 2, 0, 1)
    TW = 14
    mt = Mk(TW, L).ellipse(7, L - 8.5, 6.6, 8).poly([(2.2, L - 12), (7, 0), (11.8, L - 12)]).mask()
    tp = Spr(TW, L)
    tp.layer(mt, RUBY, R=5, vgrad=0, bias=1.5, lo=.1, hi=.95, ol=RUBY[1], glow=mt)
    tp.g[tp.a] = .45
    r.flatplate('fx', tp, 0, 6 - .5, 0)
    # a ribbon of blood behind it
    for k, (z, w, h) in enumerate([(9, 3, 3), (12, 2, 2), (15, 2, 2), (18, 1, 1)]):
        r.box('fx', -w / 2, 6 - h / 2, z, w, h, 2, Mat(RUBY, mid=3, glow=.5))
    return r


# ================================================================================================================ GAZE SIGIL
@prop('pact_vampire', 'gaze', 'stand')
def gaze(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 34
    c = (N - 1) / 2
    cy = 18
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    # petals: eight lobes between radius 9 and 15
    pet = np.zeros((N, N), bool)
    for k in range(8):
        a = k * TAU / 8
        ux, uy = math.cos(a), math.sin(a)
        along = dx * ux + dy * uy
        across = np.abs(-dx * uy + dy * ux)
        pet |= (along > 7) & (along < 15.5) & (across < 3.6 * np.sin(np.pi * np.clip((along - 7) / 8.5, 0, 1)) + .1)
    sclera = rr <= 8.2
    iris = rr <= 5.2
    pupil = (np.abs(dx) <= 1.0 + (rr < 2) * .2) & (np.abs(dy) <= 4.6)
    sp = Spr(N, N)
    sp.layer(pet, RUBY, R=2, vgrad=-.4, bias=1.5, lo=.2, hi=.95, ol=RUBY[1], glow=pet & (rr > 12))
    sp.layer(sclera, IVO, R=3, bias=1.3, lo=.2, hi=.95, ol=OBS[2])
    sp.layer(iris, RUBY, R=3, bias=1.4, lo=.2, hi=.95, ol=RUBY[2], glow=iris)
    sp.layer(pupil, OBS, flat=True, outline=False)
    sp.paint([(int(c - 2), int(c - 3)), (int(c - 3), int(c - 2))], RUBY[5], 1.)
    r.slab('fx', sp, 0, cy - N / 2, 0, n=2, inset=1)
    # outer thin ring of tick marks, counter-rotating
    M = 40
    cc = (M - 1) / 2
    y2, x2 = np.mgrid[0:M, 0:M]
    r2 = np.hypot(x2 - cc, y2 - cc)
    a2 = np.arctan2(y2 - cc, x2 - cc)
    ring = (r2 >= 18) & (r2 <= 19.6)
    ticks = (r2 > 19.6) & (r2 < 21.6) & (((a2 + math.pi) / TAU * 24).astype(int) % 3 == 0)
    rs = Spr(M, M)
    rs.layer(ring, OBS, R=1, bias=2.2, outline=False)
    rs.layer(ticks, RUBY, flat=True, bias=2.5, outline=False, glow=ticks)
    rb = r.bone('ring', 'fx', (0, cy, 0))
    r.motion(rb, 8.0, spin(2, 1, -1))
    r.plate(rb, rs, 0, cy - M / 2, .0, 1)
    return r


# ================================================================================================================ GRASPING HAND
BONEY = ramp('2c2022', '5e4a48', 'a08c80', 'd6c8b6', 'f4ecdc')


def finger_mat(k):
    return Mat(BONEY, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (-.9 if j == 0 else 0))


@prop('pact_vampire', 'hand', 'stand')
def hand(r):
    r.bone('fx', 'root', (0, 0, 0))
    pool = Mat(WINE, mid=2, vgrad=.3, detail=lambda f, i, j, W, H: (blot(i, j, 3, 5) * .6) + (1.3 if f == 'top' and (i * 3 + j) % 9 == 0 else 0))
    for (x, z, w, d, h) in [(-9, -9, 18, 18, 1), (-7, -6, 14, 12, 2)]:
        r.box('fx', x, 0, z, w, h, d, pool)
    # forearm and cuff
    arm = bchain(r, 'fx', 'arm', (0, 2, 0), 0, [(5, 6), (5, 6)], [-8, 12], lambda k: finger_mat(k),
                 anim=lambda k, n: (4.0, sway(2.5, 0, k * .2)))
    r.column(arm[0], 0, 5, 0, 7, 3, Mat(OBS, mid=2, detail=lambda f, i, j, W, H: (RUBY[3], .4) if f in ('front', 'back') and j == 1 and i % 3 == 1 else 0))
    top = 2 + 12
    palm = arm[-1]
    r.box(palm, -4, top, -2, 8, 4, 4, finger_mat(0))
    for k, (x, ln, bend) in enumerate([(-3, 12, 40), (-1, 15, 46), (1, 15, 46), (3, 12, 40)]):
        bchain(r, palm, f'fg{k}', (x, top + 4, -2), 0, [(2, ln // 3 + 1), (2, ln // 3 + 1), (2, ln // 3)], [-bend * .5, -bend * 1.1, -bend * 1.3],
               finger_mat, anim=lambda kk, n, k=k: (3.0 + k * .2, sway(5 + kk * 2, 0, k * .13)))
    bchain(r, palm, 'thumb', (4, top + 1, -1), -35, [(2, 3), (2, 3)], [-20, -50], finger_mat, anim=lambda kk, n: (3.5, sway(4, 0, .3)))
    # claws: dark ruby points on every fingertip are painted in the last segment's top face
    return r


# ================================================================================================================ CROWN
@prop('pact_vampire', 'crown', 'stand')
def crown(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 8
    turn = r.bone('turn', 'fx', (0, up, 0))
    r.motion(turn, 12.0, combo(spin(1, 1, 1), sway(3, 0, 0)))
    band = Mat(OBS, mid=3, vgrad=.3, detail=lambda f, i, j, W, H: (RUBY[2], .3) if f in ('front', 'back') and j == 0 else 0)
    n = 10
    for k in range(n):
        b = r.bone(f'sg{k}', turn, (0, up, 0))
        r.motion(b, base=(0, 360. / n * k, 0))
        r.box(b, -3.3, up, -11.5, 6.6, 3, 2, band)
        h = 7 if k % 2 == 0 else 4
        if k % 2 == 0:
            r.box(b, -2, up + 3, -11.5, 4, 2, 2, Mat(RUBY, mid=3, glow=.3))
            r.box(b, -1.3, up + 5, -11.2, 2.6, 2, 1.6, Mat(RUBY, mid=4, glow=.4))
            r.box(b, -.5, up + 7, -11, 1, 3, 1, Mat(RUBY, mid=5, glow=.8))
        else:
            r.box(b, -1.3, up + 3, -11.3, 2.6, 2, 1.6, Mat(RUBY, mid=3, glow=.3))
            r.box(b, -.5, up + 5, -11, 1, 2, 1, Mat(RUBY, mid=4, glow=.6))
    # the front gem and three drops hanging under the band
    r.box(turn, -2, up - 1, -12.5, 4, 4, 1, glowmat(RUBY, 4, 1.))
    for (k, ln) in [(2, 4), (5, 3), (8, 5)]:
        b = r.bone(f'dp{k}', turn, (0, up, 0))
        r.motion(b, base=(0, 360. / n * k + 18, 0))
        r.box(b, -.5, up - ln, -11.5, 1, ln, 1, Mat(RUBY, mid=3, glow=.5))
        r.box(b, -1, up - ln - 1, -11.7, 2, 1, 1.4, glowmat(RUBY, 4, .9))
    return r


# ================================================================================================================ BITE GLYPH
@prop('pact_vampire', 'bite', 'ground')
def bite(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = (N - 1) / 2
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)                         # -pi/2 is the top of the picture
    ring = (rr >= 21.2) & (rr <= 23.2)
    ring2 = (rr >= 18.6) & (rr <= 19.6)
    ticks = (rr > 19.8) & (rr < 21.0) & (((ang + math.pi) / TAU * 36).astype(int) % 3 == 0)
    jaws = np.zeros((N, N), bool)
    teeth = np.zeros((N, N), bool)
    for sgn in (-1, 1):
        a0 = sgn * math.pi / 2
        da = np.abs(((ang - a0 + math.pi) % TAU) - math.pi)
        band = (rr >= 12.5) & (rr <= 17.4) & (da < 1.12)
        jaws |= band
        for k in range(5):
            a = a0 + (k - 2) * .38
            ux, uy = math.cos(a), math.sin(a)
            along = (dx * ux + dy * uy)
            across = np.abs(-dx * uy + dy * ux)
            L_ = 12.8 - (2 if k in (0, 4) else 0)
            teeth |= (along > L_ - 6.5 - 1) & (along < 12.6) & (along > L_ - 6.5 + 0) & (across < (along - (L_ - 6.5)) / 6.5 * 2.5 * 0 + (12.6 - along) / 6.5 * 2.3 + .15)
    gap = (rr < 11.2) & ~teeth
    sp = Spr(N, N)
    sp.layer(rr <= 18.2, OBS, R=5, bias=.9, lo=.3, hi=.95, ol=OBS[1])
    sp.layer(ring, RUBY, flat=True, bias=1.8, outline=False, glow=ring)
    sp.layer(ring2, RUBY, flat=True, bias=1.2, outline=False, glow=ring2)
    sp.layer(ticks, RUBY, flat=True, bias=2.8, outline=False, glow=ticks)
    sp.layer(jaws, IVO, R=2, bias=1.2, lo=.2, hi=.95, ol=IVO[1])
    sp.layer(teeth, IVO, R=2, bias=1.8, lo=.2, hi=.95, ol=IVO[1])
    sp.paint_any([(int(c - 1), int(c - 3)), (int(c), int(c - 3)), (int(c - 1), int(c + 3)), (int(c), int(c + 3))], RUBY[5], 1.)
    for (x, y) in ((c - 1, c - 3), (c, c - 3), (c - 1, c + 3), (c, c + 3)):
        pass
    r.flatplate('fx', sp, 0, 0, 0)
    spin_b = r.bone('inner', 'fx', (0, 1, 0))
    r.motion(spin_b, 16.0, spin(1, 1, 1))
    # three small rune tablets drifting round the ring
    for k in range(3):
        a = r.bone(f'rn{k}', spin_b, (0, 1, 0))
        r.motion(a, base=(0, 120 * k, 0))
        r.box(a, -1.5, 1, -17, 3, 3, 1, glowmat(RUBY, 4, .8))
    return r


# ================================================================================================================ AEGIS
@prop('pact_vampire', 'aegis', 'stand')
def aegis(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 26, 32
    outline = [(1, 1), (W - 1, 1), (W - 1, 14), (W - 4, 23), (W / 2, H - .5), (4, 23), (1, 14)]
    m = Mk(W, H).poly(outline).mask()
    sp = Spr(W, H)
    sp.layer(m, IVO, R=2, vgrad=-.4, bias=1.4, lo=.2, hi=.95, ol=IVO[0])
    inner = erode(m, 2)
    sp.layer(inner, OBS, R=5, vgrad=-.3, bias=1.5, lo=.2, hi=.95, ol=OBS[1])
    # the bat-wing emblem: body, ears and two scalloped wings, in blood
    em = Mk(W, H)
    em.poly([(13, 8), (14.6, 10), (13, 19), (11.4, 10)])
    em.poly([(11.8, 9.4), (11.2, 6.4), (13, 8.4), (14.8, 6.4), (14.2, 9.4)])
    em.poly([(12, 10), (4, 7), (3.2, 12), (5.8, 12.4), (6.4, 16.2), (8.8, 14.4), (10.2, 18)])
    em.poly([(14, 10), (22, 7), (22.8, 12), (20.2, 12.4), (19.6, 16.2), (17.2, 14.4), (15.8, 18)])
    emm = em.mask() & inner
    sp.layer(emm, RUBY, R=2, bias=1.8, lo=.2, hi=.95, ol=RUBY[1], glow=emm)
    sp.paint([(11, 11), (15, 11)], RUBY[5], 1.)
    # studs on the rim
    sp.paint([(x, 2) for x in (4, 9, 13, 17, 22)] + [(2, 8), (23, 8), (3, 16), (22, 16)], IVO[4], 0)
    # a crystal point on the top edge
    b = r.bone('sh', 'fx', (0, 8, 0))
    r.motion(b, 5.0, sway(4, 1, 0))
    r.slab(b, sp, 0, 8, 0, n=3, inset=1)
    return r


# ================================================================================================================ SOUL
SOULP = ramp('4a1a2c', '7a2c48', 'b44a68', 'e08aa4', 'ffc4d4', 'ffffff')


@prop('pact_vampire', 'soul', 'fly')
def soul(r):
    r.bone('fx', 'root', (0, 0, 0))
    L, H = 34, 14
    m = Mk(L, H).circle(26.5, 7, 6.4).poly([(24, 1.2), (4, 5.2), (0, 7), (5, 8.6), (24, 12.8)]).mask()
    yy, xx = np.mgrid[0:H, 0:L]
    # ragged tail: knock out notches in the trailing half
    for x in range(1, 20):
        wob = 2.2 * math.sin(x * .9)
        m[:, x] &= (np.abs(np.arange(H) - 7 - wob) < (x / 19.0) * 5.6 + .6)
    sp = Spr(L, H)
    sp.layer(m, SOULP, R=4, vgrad=-.3, bias=1.3, lo=.1, hi=.95, ol=SOULP[2], glow=m)
    sp.g[sp.a] = .8
    sp.paint([(28, 5), (29, 5), (28, 6)], OBS[1], 0)                  # an eye socket, a jaw notch
    sp.paint([(31, 9), (30, 10), (32, 10)], OBS[1], 0)
    tb = r.bone('side', 'fx', (0, 6, 0))
    r.motion(tb, 1.2, sway(6, 2, 0), (0, 90, 0))
    r.plate(tb, sp, 0, 6 - H / 2, 0, 1)
    TW = 14
    mt = Mk(TW, L).circle(7, L - 26.5 - .5, 6.2).poly([(2, L - 24), (5.6, 4), (7, 0), (8.4, 4), (12, L - 24)]).mask()
    for y in range(0, 20):
        wob = 2.2 * math.sin(y * .9)
        mt[y, :] &= (np.abs(np.arange(TW) - 6.5 - wob) < ((19 - y) / 19.0) * 0 + (1 - abs(y - 10) / 12) * 5)
    tp = Spr(TW, L)
    tp.layer(mt | Mk(TW, L).circle(7, L - 26.5 - .5, 6.2).mask(), SOULP, R=4, bias=1.3, lo=.1, hi=.95, ol=SOULP[2], glow=mt)
    tp.g[tp.a] = .8
    r.flatplate('fx', tp, 0, 6 - .5, 0)
    return r


# ================================================================================================================ STREAK
@prop('pact_vampire', 'streak', 'fly')
def streak(r):
    r.bone('fx', 'root', (0, 0, 0))
    L, H = 44, 12
    m = Mk(L, H).poly([(0, 6), (10, 3.4), (30, 1.4), (L - 4, 3), (L, 6), (L - 4, 9), (30, 10.6), (10, 8.6)]).mask()
    for x in range(0, 16):
        m[:, x] &= ((np.arange(H) + x * 2) % 5 != 0) | (x > 11)           # frayed tail
    sp = Spr(L, H)
    sp.layer(m, OBS, R=4, vgrad=-.5, bias=1.3, lo=.1, hi=.95, ol=OBS[1])
    edge_glow(sp, OBS[5], .0, 1)
    sp.paint([(L - 7, 4), (L - 6, 4), (L - 7, 5), (L - 12, 4), (L - 11, 4)], RUBY[4], 1.)
    sp.paint([(L - 6, 4), (L - 11, 4)], RUBY[5], 1.)
    tb = r.bone('side', 'fx', (0, 6, 0))
    r.motion(tb, base=(0, 90, 0))
    r.plate(tb, sp, 0, 6 - H / 2, 0, 1)
    # three ribbons streaming behind, each at its own angle
    for k, (rz, yaw) in enumerate([(5, 14), (0, -10), (-4, 4)]):
        rb = r.bone(f'rb{k}', 'fx', (0, 6, 14))
        r.motion(rb, 1.1 + k * .2, sway(14, 1, k * .3), (rz, yaw, 0))
        r.box(rb, -2.5 + (k - 1), 6 - .5, 14, 5, 1, 16 - k * 3, Mat(OBS, mid=2 + k, vgrad=.2))
        r.box(rb, -1, 6 - .5, 14 + 16 - k * 3, 2, 1, 4, Mat(OBS, mid=1, vgrad=.2))
    # the head from above: two burning eyes
    for x in (-2.5, 1.5):
        r.box('fx', x, 6.8, -L / 2 + 2.5 - 8, 1, 1, 1, glowmat(RUBY, 5, 1.))
    return r


# ================================================================================================================ TIDE
@prop('pact_vampire', 'tide', 'stand')
def tide(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 36, 28
    m = np.zeros((H, W), bool)
    # profile: a swell rising to a crest at x~24 that curls over to the right and hangs, hollow underneath
    for x in range(W):
        if x < 22: top = H - 4 - (22 - x) * -.0 - 20 * (1 - ((22 - x) / 22.0) ** 1.8)
        else: top = 6 + (x - 22) * .9
        bot = H - 1 if x < 24 else min(H - 1, 12 + (x - 24) * 1.0 + 0)
        if x >= 24: bot = top + 6 - (x - 24) * .25
        for y in range(H):
            if top <= y <= bot: m[y, x] = True
    m[:, :] &= ~((np.arange(W)[None, :] > 30) & (np.arange(H)[:, None] > 18))
    sp = Spr(W, H)
    sp.layer(m, RUBY, R=5, vgrad=-.7, bias=1.0, lo=.15, hi=.95, ol=RUBY[1])
    crest = m & ~np.roll(m, 1, axis=0)
    sp.paint([(x, y) for y, x in zip(*np.nonzero(crest)) if x > 14], RUBY[5], .8)
    sp.paint([(x, y + 1) for y, x in zip(*np.nonzero(crest)) if x > 14 and x % 2 == 0], RUBY[4], .5)
    b = r.bone('wv', 'fx', (0, 0, 0))
    r.motion(b, 3.0, sway(2, 0, 0), (0, 90, 0))
    for k in range(3):
        sb = r.bone(f'ws{k}', b, (0, 0, 0))
        r.motion(sb, 2.5 + k * .3, sway(1.5, 0, k * .3))
        r.slab(sb, sp, 0, 0, (k - 1) * 4, n=3, inset=1)
    # spray drops above the crest
    for k, (x, up, z) in enumerate([(-6, 26, 2), (2, 29, -3), (-1, 24, 5), (5, 22, -5)]):
        r.box(b, z - .5, up, x, 1.5, 1.5, 1.5, glowmat(RUBY, 4, .9))
    return r
