"""Art props of the hunter bloodlines: Dawn Order (holy light) and Gunwardens (brass, powder and shot).

Fourteen rigs, registered with art_fx_lib.prop and built by tools/art_fx.py. Conventions (art_fx_lib): 'stand' props have their
feet on up=0, 'fly' props lie along z with the tip toward -z, 'ground' props lie flat on up=0. Everything is deterministic.
A sprite rotated by a bone yaw of +90 turns its +x edge toward -z (so the tip of a vertical plate sits on its right edge).
"""
import math

import numpy as np

from art_fx_lib import (ARig, FACE_LV, Mat, Mk, Spr, blot, chain, clampi, combo, erode, fixed, hsh, line_px, prop, ramp, spin, sway)

_box = ARig.box


def _rounded_box(s, bone, x, up, z, w, h, d, fn):
    """Cuboid sizes are whole pixels; this module thinks in fractions, so round them (at least one pixel)."""
    return _box(s, bone, x, up, z, *(max(1, int(round(v))) for v in (w, h, d)), fn)


ARig.box = _rounded_box

# ---------------------------------------------------------------------------------------------------------------- palettes
DG = ramp('4a3012', '8a621e', 'cc9a34', 'f0c85c', 'ffe99a', 'fffbe0')            # dawn gold
WH = ramp('7a7290', 'b0aac0', 'dedada', 'faf6ee', 'ffffff')                       # holy white, warm cream shadows
SKY = ramp('243e78', '4672b8', '82b0e8', 'c0dcff', 'f2faff')
BRASS = ramp('2a1806', '5e380e', '9a6418', 'cc9428', 'f0c850', 'fff0a0')
GUN = ramp('101216', '22262e', '3c424e', '5c6474', '8a94a6', 'c0c8d8')
WOOD = ramp('1e1208', '3e2610', '5e3c1c', '7e5428', 'a07038')
SMOKE = ramp('14141a', '2a2a32', '46444e', '67636f', '8c8896', 'b4b0be')
SPARK = ramp('5a1404', 'b83c08', 'f07818', 'ffb030', 'ffe070', 'fffbd0')
SILVER = ramp('2c3040', '5a647c', '94a0bc', 'c8d2e8', 'eef4ff', 'ffffff')

NG = {f: 0 for f in FACE_LV}      # no face-dependent shading (luminous parts)


def swatch(rp, i):
    return rp[max(0, min(len(rp) - 1, i))]


def retint(sp, mask, src, dst):
    """Re-colour the pixels of a sprite that sit in `mask` and use a colour of ramp `src` with the same step of ramp `dst`."""
    for y, x in zip(*np.nonzero(mask & sp.a)):
        c = tuple(int(v) for v in sp.rgb[y, x])
        if c in src: sp.rgb[y, x] = dst[min(len(dst) - 1, src.index(c))]
    return sp


def glowmat(rp, mid=4, g=1.):
    return Mat(rp, mid=mid, face=NG, glow=g, bevel=False)


def seg_ring(r, parent, name, R, n, up, chord, h, d, mat, spin_dur=None, sgn=1):
    """A ring made of n straight cuboid segments around the vertical axis through the origin (a polygonal torus)."""
    g = r.bone(name, parent, (0, up, 0))
    if spin_dur: r.motion(g, spin_dur, spin(1, 1, sgn))
    else: r.motion(g)
    for k in range(n):
        b = r.bone(f'{name}{k}', g, (0, up, 0))
        r.motion(b, base=(0, 360. / n * k, 0))
        r.box(b, -chord / 2, up, -R - d / 2, chord, h, d, mat)
    return g


def poly_sprite(w, h, polys, rp, flat=False, bias=1.4, R=2, vgrad=.2, ol=None, glow=None, lo=.3, hi=.95):
    m = Mk(w, h)
    for p in polys: m.poly(p)
    sp = Spr(w, h)
    mask = m.mask()
    sp.layer(mask, rp, R=R, vgrad=vgrad, bias=bias, flat=flat, ol=ol if ol is not None else rp[0], glow=mask if glow else None, lo=lo, hi=hi)
    return sp


# ================================================================================================================ DAWN
# ---------------------------------------------------------------------------------------------------------------- light lance
def lance_plate(w=34, h=12):
    """Profile of the spear head, tip on the right: a long leaf-diamond with a bright ridge and a barbed base."""
    m = Mk(w, h).poly([(0, h * .40), (w * .06, h * .08), (w * .22, h * .34), (w * .42, 0), (w * .7, h * .28), (w, h * .5), (w * .7, h * .72), (w * .42, h), (w * .22, h * .66), (w * .06, h * .92), (0, h * .60)]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.zeros((h, w))
    adj[(yy == h // 2) | (yy == (h - 1) // 2)] += 1.7                              # the bright ridge down the middle
    adj[(yy < h // 2) & (xx > w * .2)] += .6                                        # upper facet catches the light
    adj[(yy > h // 2) & (xx > w * .2)] -= .6
    sp.layer(m, DG, R=3, bias=2.2, adj=adj, ol=DG[1], lo=.3, hi=.95, glow=m & (adj > 1))
    sp.g[m & (xx > w * .55)] = .5
    sp.paint([(x, y) for x in range(int(w * .52), w) for y in range(h) if m[y, x] and abs(y - h / 2 + .5) < 1.2], DG[5], 1.)
    return sp


def feather_plate(w, h):
    """A small swept wing-feather (flat, white to gold), root at the left edge."""
    m = Mk(w, h).poly([(0, h * .5), (w * .2, h * .1), (w * .62, 0), (w - .5, h * .22), (w * .8, h * .5), (w - .5, h * .78), (w * .6, h), (w * .2, h * .9)]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.where((np.abs(yy - h / 2 + .5) < .8), 1.0, 0.) - (xx % 4 == 0) * .35
    sp.layer(m, WH, R=2, bias=2.4, adj=adj, ol=WH[1], glow=None)
    retint(sp, m & (xx > w * .62), WH, DG)
    sp.g[m & (xx > w * .72)] = .6
    return sp


@prop('dawn', 'light_lance', 'fly')
def dawn_light_lance(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    head = lance_plate(34, 12)
    # the head, in two crossed planes (vertical and horizontal) so the point reads from every side
    v = r.bone('headv', 'fx', (0, up, 0))
    r.motion(v, base=(0, 90, 0))
    r.slab(v, head, -8, up - 6, 0, n=3, inset=1)
    hb = r.bone('headh', 'fx', (0, up, 0))
    r.motion(hb)
    # the flat copy lies along z: its tip row must face -z, so turn the sprite a quarter and use it as a ground plate
    rot = Spr(12, 34)
    rot.a, rot.rgb, rot.g = np.rot90(head.a, 1)[::-1].copy(), np.rot90(head.rgb, 1)[::-1].copy(), np.rot90(head.g, 1)[::-1].copy()
    r.flatplate(hb, rot, 0, up, -9)
    # a gold shaft with a swelling and rings, running back along +z
    shaft = Mat(DG, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: .7 if f == 'top' and i == W // 2 else 0)
    r.box('fx', -1.5, up - 1.5, 8, 3, 3, 20, shaft)
    for z in (11, 18, 25):
        r.box('fx', -2, up - 2, z, 4, 4, 2, Mat(DG, mid=4, vgrad=.2))
    r.box('fx', -2, up - 2, 6, 4, 4, 2, Mat(DG, mid=2))
    r.box('fx', -.5, up - .5, 26, 1, 1, 6, glowmat(DG, 5))
    # feathered wings flaring back from the neck of the head
    for k, sgn in enumerate((-1, 1)):
        wb = r.bone(f'wing{k}', 'fx', (sgn * 2, up, 6))
        r.motion(wb, 1.4, sway(10, 1, k * .5), (0, -sgn * 42, 0))
        r.flatplate(wb, feather_plate(18, 8), sgn * 11, up, 6)
        wb2 = r.bone(f'wing{k}b', wb, (sgn * 2, up, 9))
        r.motion(wb2, base=(0, -sgn * 18, 0))
        r.flatplate(wb2, feather_plate(13, 6), sgn * 8.5, up, 9.5)
    # a spray of rays trailing the shaft
    for k, (x, up2, ln) in enumerate([(0, 7, 16), (-4, 9, 10), (4, 5, 11), (0, 2, 8), (-5, 5, 7), (5, 9, 7)]):
        r.box('fx', x - .5, up2 - .5, 30 + (k % 2) * 2, 1, 1, ln, glowmat(DG, 5 - (k % 2), .9))
    return r


# ---------------------------------------------------------------------------------------------------------------- halo
def ray_sprite(w, h):
    m = Mk(w, h).poly([(w / 2, 0), (w - .5, h), (w / 2, h * .8), (.5, h)]).mask()
    sp = Spr(w, h)
    sp.layer(m, DG, flat=True, bias=3.2, outline=False, glow=m)
    return sp


@prop('dawn', 'halo', 'stand')
def dawn_halo(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 16
    tilt = r.bone('tilt', 'fx', (0, up, 0))
    r.motion(tilt, 5.0, sway(6, 0, 0), (0, 0, 8))
    turn = r.bone('turn', tilt, (0, up, 0))
    r.motion(turn, 14.0, spin(1, 1, 1))
    band = Mat(DG, mid=3, vgrad=.2, detail=lambda f, i, j, W, H: (1.5 if f == 'top' and W > 4 and i == W // 2 else 0) + (-.6 if f in ('front', 'back') and (i % 3 == 0) else 0),
               glow_fn=lambda f, i, j, W, H: .5 if f == 'top' else 0)
    seg = 16
    for k in range(seg):
        b = r.bone(f'seg{k}', turn, (0, up, 0))
        r.motion(b, base=(0, 360. / seg * k, 0))
        r.box(b, -3.2, up, -13 - 2, 6.4, 3, 4, band)
    # a thin inner ring of pale light and a ring of jewels on the band
    for k in range(12):
        b = r.bone(f'in{k}', turn, (0, up, 0))
        r.motion(b, base=(0, 30 * k, 0))
        r.box(b, -2.5, up + 1, -9.5, 5, 1, 1, glowmat(WH, 4, .8))
    for k in range(8):
        b = r.bone(f'gem{k}', turn, (0, up, 0))
        r.motion(b, base=(0, 45 * k, 0))
        r.box(b, -1.5, up + 3, -14.5, 3, 2, 3, glowmat(DG, 5, 1.))
    # twelve flat rays standing off the rim in the plane of the ring: long, short, long...
    for k in range(12):
        b = r.bone(f'ray{k}', turn, (0, up, 0))
        r.motion(b, base=(0, 30 * k + 15, 0))
        ln = 9 if k % 2 == 0 else 5
        sp_ = Spr(5, ln)
        m = Mk(5, ln).poly([(2.5, 0), (5, ln), (2.5, ln * .74), (0, ln)]).mask()
        sp_.layer(m, DG, flat=True, bias=3.2, outline=False, glow=m)
        # tip outward (-z): the sprite's first row is its tip, which Tex.flat puts at +z, so flip it
        fl = Spr(5, ln)
        fl.a, fl.rgb, fl.g = sp_.a[::-1].copy(), sp_.rgb[::-1].copy(), sp_.g[::-1].copy()
        r.flatplate(b, fl, 0, up + 1, -15.5 - ln / 2)
    return r


# ---------------------------------------------------------------------------------------------------------------- smite pillar
def feather_wing(w, h, tip_gold=True):
    """An angel's wing raised in a V: a bony arm on the leading edge and long feathers hanging from it, primaries at the
    tip, shorter secondaries and a row of coverts near the arm. Drawn back to front, every feather outlined."""
    sp = Spr(w, h)
    arm = [(1.5, h - 4.5), (w * .22, h * .46), (w * .46, h * .17), (w * .70, h * .10), (w - 3.5, h * .26)]

    def at(s_):
        seg = s_ * (len(arm) - 1)
        i = min(len(arm) - 2, int(seg))
        f = seg - i
        return (arm[i][0] + (arm[i + 1][0] - arm[i][0]) * f, arm[i][1] + (arm[i + 1][1] - arm[i][1]) * f)

    yy, xx = np.mgrid[0:h, 0:w]

    def feather(px, py, ang, L, wd, tipgold):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        nx, ny = -sa, ca
        prof = ((0, .55), (.30, 1.0), (.72, .95), (.9, .66), (1.0, .18))
        pts = [(px + ca * L * t + nx * wd * wf, py + sa * L * t + ny * wd * wf) for t, wf in prof]
        pts += [(px + ca * L * t - nx * wd * wf, py + sa * L * t - ny * wd * wf) for t, wf in reversed(prof)]
        mask = Mk(w, h).poly(pts).mask()
        proj = ((xx - px) * ca + (yy - py) * sa) / L
        side = (xx - px) * nx + (yy - py) * ny
        adj = np.where(np.abs(side) < .55, .9, 0.) + np.where(side > 0, -.25, .3) - np.clip(proj, 0, 1) * .25
        sp.layer(mask, WH, R=2, bias=3.5, adj=adj, ol=WH[2], lo=.3, hi=.95)
        if tipgold:
            retint(sp, mask & (proj > .66), WH, DG)
            sp.g[mask & (proj > .86)] = .55

    rows = []
    for k in range(12):                            # long flight feathers, tip first
        s_ = 1.0 - k / 11.0
        px, py = at(s_)
        ang = 96 - 62 * s_ ** .9                   # hanging down at the root, raking out at the tip
        L = h * (.52 + .46 * math.sin(math.pi * min(1, .15 + s_ * .95)) ** .8)
        rows.append((px, py, ang, L, 2.1, tip_gold and s_ > .32))
    for r_ in rows: feather(*r_)
    for k in range(9):                             # coverts
        s_ = 1.0 - k / 8.0 * .92
        px, py = at(s_)
        ang = 96 - 62 * s_ ** .9
        feather(px, py, ang, h * .28, 1.9, False)
    pts = [at(t / 24.0) for t in range(25)]
    for (x, y) in pts:                             # the arm, gold-white, a knuckle at the wrist
        sp.paint_any([(int(round(x)), int(round(y))), (int(round(x)), int(round(y)) - 1)], DG[3], 0)
    sp.paint_any([(int(round(x)) , int(round(y)) - 1) for x, y in pts[::2]], DG[5], .7)
    wx, wy = at(1.0)
    sp.paint_any([(int(wx) + dx, int(wy) + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)], DG[4], .9)
    return sp


@prop('dawn', 'smite_pillar', 'stand')
def dawn_smite_pillar(r):
    r.bone('fx', 'root', (0, 0, 0))
    # stepped gold dais
    for (x, z, w, d, h, t) in [(-9, -9, 18, 18, 1, 1), (-7, -7, 14, 14, 2, 2), (-5, -5, 10, 10, 3, 3)]:
        r.box('fx', x, 0, z, w, h, d, Mat(DG, mid=t, vgrad=.3, detail=lambda f, i, j, W, H: .5 if f == 'top' and (i + j) % 4 == 0 else 0))
    # the column: a white-hot core wrapped in a four-finned shell of light
    core = r.bone('core', 'fx', (0, 3, 0))
    r.motion(core, 6.0, spin(1, 1, 1))
    r.box(core, -2, 3, -2, 4, 34, 4, Mat(WH, mid=4, face=NG, glow=1., bevel=False, vgrad=0))
    for k in range(4):
        fin = r.bone(f'fin{k}', core, (0, 3, 0))
        r.motion(fin, base=(0, 90 * k, 0))
        for (up, h, d_) in [(3, 11, 5), (14, 11, 4), (25, 12, 3)]:
            r.box(fin, -.5, up, -2 - d_ - 0, 1, h, d_, Mat(WH, mid=4, face=NG, glow=.55, bevel=False, vgrad=-.4))
    r.box('fx', -7, 3, -7, 14, 1, 14, Mat(WH, mid=4, face=NG, glow=.7, bevel=False))
    for up in (11, 22, 33):
        r.column('core', 0, up, 0, 8 - (up // 11), 1, Mat(DG, mid=4, vgrad=0, face=NG, glow=.9, bevel=False))
    # wings at the foot, raised and out
    wing = feather_wing(30, 32)
    wingR = Spr(30, 32)
    wingR.a, wingR.rgb, wingR.g = wing.a[:, ::-1].copy(), wing.rgb[:, ::-1].copy(), wing.g[:, ::-1].copy()
    for k, (sgn, spr) in enumerate(((1, wing), (-1, wingR))):
        wb = r.bone(f'wing{k}', 'fx', (sgn * 3, 4, 0))
        r.motion(wb, 1.6, sway(7, 2, k * .5), (0, 0, 0))
        r.slab(wb, spr, sgn * (3 + 15 - 2), 4, 0, n=2, inset=1)
    # the cross-flare crowning it
    star = Spr(25, 25)
    c = 12
    m = Mk(25, 25).poly([(c, 0), (c + 1.8, c - 1.8), (25, c), (c + 1.8, c + 1.8), (c, 25), (c - 1.8, c + 1.8), (0, c), (c - 1.8, c - 1.8)]).poly(
        [(c + 6, c - 6), (c + 1.4, c - 1.4), (c + 6, c + 6)]).mask()
    star.layer(m, DG, flat=True, bias=3.4, outline=False, glow=m)
    cc = Mk(25, 25).circle(c, c, 3.4).mask()
    star.layer(cc, WH, flat=True, bias=4.5, outline=False, glow=cc)
    for k in range(2):
        g_ = r.bone(f'flare{k}', 'fx', (0, 40, 0))
        r.motion(g_, base=(0, 90 * k, 0))
        f_ = r.bone(f'flareb{k}', g_, (0, 40, 0))
        r.motion(f_, 5.0, spin(2, 1, 1 if k == 0 else -1))
        r.plate(f_, star, 0, 40 - 12.5, 0, 1)
    return r


# ---------------------------------------------------------------------------------------------------------------- sun circle (ground)
@prop('dawn', 'sun_circle', 'ground')
def dawn_sun_circle(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = (N - 1) / 2
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    # outer: a double ring, a border of rune blocks, four arms ending in sun-points
    ring = (rr >= 22.0) & (rr <= 23.8)
    ring2 = (rr >= 19.2) & (rr <= 20.4)
    blocks = (rr > 20.6) & (rr < 21.8) & (((ang + math.pi) / (2 * math.pi) * 32 + .5).astype(int) % 2 == 0)
    arms = np.zeros((N, N), bool)
    for k in range(4):
        a = k * math.pi / 2
        ux, uy = math.cos(a), math.sin(a)
        along = dx * ux + dy * uy
        across = np.abs(-dx * uy + dy * ux)
        arms |= (along > 7) & (along < 19.4) & (across < 1.3)
        tip = (along > 14) & (along < 19.4) & (across < (19.4 - along) * .62 + .4) & (across > 1.3)
        arms |= tip
    outer = Spr(N, N)
    outer.layer(ring, DG, flat=True, bias=1.9, outline=False, glow=ring)
    outer.layer(ring2, DG, flat=True, bias=1.4, outline=False, glow=ring2)
    outer.layer(blocks, DG, flat=True, bias=2.6, outline=False, glow=blocks)
    outer.layer(arms, DG, flat=True, bias=2.1, outline=False, glow=arms)
    outer.g[outer.a] = .35
    outer.paint([(x, y) for y, x in zip(*np.nonzero(arms & (rr > 17)))], DG[5], 1.)
    r.flatplate('fx', outer, 0, 0, 0)
    inner = r.bone('inner', 'fx', (0, 1, 0))
    r.motion(inner, 8.0, spin(1, 1, -1))
    S = 26
    c2 = (S - 1) / 2
    yy2, xx2 = np.mgrid[0:S, 0:S]
    d2x, d2y = xx2 - c2, yy2 - c2
    r2 = np.hypot(d2x, d2y)
    a2 = np.arctan2(d2y, d2x)
    rays = np.zeros((S, S), bool)
    for k in range(12):
        a = k * math.tau / 12
        L = 12.4 if k % 2 == 0 else 8.8
        ux, uy = math.cos(a), math.sin(a)
        along = d2x * ux + d2y * uy
        across = np.abs(-d2x * uy + d2y * ux)
        rays |= (along > 4) & (along < L) & (across < (L - along) / L * 1.7 + .2)
    disc = r2 <= 5.6
    core = r2 <= 3.0
    ringo = (r2 >= 6.6) & (r2 <= 7.6)
    sun = Spr(S, S)
    sun.layer(rays, DG, flat=True, bias=2.8, outline=False, glow=rays)
    sun.layer(ringo, DG, flat=True, bias=1.6, outline=False, glow=ringo)
    sun.layer(disc, DG, R=2, bias=2.4, outline=True, ol=DG[1], glow=disc)
    sun.layer(core, DG, flat=True, bias=4.8, outline=False, glow=core)
    sun.g[sun.a & (r2 > 7.8)] = .4
    r.flatplate(inner, sun, 0, 1, 0)
    return r


# ---------------------------------------------------------------------------------------------------------------- bell
@prop('dawn', 'bell', 'stand')
def dawn_bell(r):
    r.bone('fx', 'root', (0, 0, 0))
    wood = Mat(WOOD, mid=2, vgrad=.3, detail=lambda f, i, j, W, H: (.7 if (i + j // 4) % 3 == 0 else 0))
    # a little yoke: two posts on feet and a crossbeam, with iron-gold caps
    r.box('fx', -9, 0, -3, 18, 2, 6, Mat(WOOD, mid=1, vgrad=.3))
    for x in (-9, 6):
        r.box('fx', x, 2, -1.5, 3, 24, 3, wood)
        r.box('fx', x - .5, 24, -2, 4, 3, 4, Mat(DG, mid=3, vgrad=.5))
    r.box('fx', -9, 25, -1.5, 18, 3, 3, wood)
    r.box('fx', -3, 28, -1, 6, 1, 2, Mat(DG, mid=3))
    # the bell swings about the crossbeam (x axis)
    sw = r.bone('swing', 'fx', (0, 25, 0))
    r.motion(sw, 2.0, sway(16, 0, 0))
    gold = lambda mid: Mat(DG, mid=mid, vgrad=.6, detail=lambda f, i, j, W, H: (-.7 if f != 'top' and j == H - 1 else 0) + (.9 if f in ('front', 'left') and i == 1 else 0))
    r.column(sw, 0, 22, 0, 4, 3, gold(2))            # crown
    r.column(sw, 0, 19, 0, 7, 3, gold(3))            # shoulder
    r.column(sw, 0, 15, 0, 9, 4, gold(3))
    r.column(sw, 0, 11, 0, 11, 4, gold(3))
    r.column(sw, 0, 8, 0, 13, 3, gold(3))
    band = Mat(DG, mid=4, vgrad=.2, detail=lambda f, i, j, W, H: .8 if j == 0 else -.4)
    r.column(sw, 0, 6, 0, 15, 2, band)               # the lip
    r.column(sw, 0, 8.0, 0, 14, 1, Mat(DG, mid=1))
    # an embossed cross on the face
    cross = Mat(DG, mid=5, face=NG, glow=.9, bevel=False)
    r.box(sw, -.5, 9.5, -7.4, 1, 8, 1, cross)
    r.box(sw, -2.5, 14.5, -7.4, 5, 1, 1, cross)
    # clapper
    cl = r.bone('clap', sw, (0, 12, 0))
    r.motion(cl, 2.0, sway(24, 0, .12))
    r.box(cl, -.5, 6, -.5, 1, 6, 1, Mat(GUN, mid=3))
    r.box(cl, -1.5, 3.8, -1.5, 3, 3, 3, Mat(DG, mid=3))
    # two little rays of sound on either side, drifting
    for k, sgn in enumerate((-1, 1)):
        rb = r.bone(f'ray{k}', 'fx', (sgn * 14, 16, 0))
        r.motion(rb, 2.0, sway(12, 2, .25 * k))
        for j, (dy, ln) in enumerate([(0, 7), (4, 5), (-4, 5)]):
            r.box(rb, sgn * 14 + (0 if sgn > 0 else -1), 16 + dy, -.5, 1, 1, 1, glowmat(DG, 5))
    return r


# ---------------------------------------------------------------------------------------------------------------- wings
@prop('dawn', 'wings', 'stand')
def dawn_wings(r):
    r.bone('fx', 'root', (0, 0, 0))
    # a stand of gold with a floating gem between the wings
    for (x, z, w, d, h, t) in [(-5, -5, 10, 10, 1, 1), (-3, -3, 6, 6, 3, 2)]:
        r.box('fx', x, 0, z, w, h, d, Mat(DG, mid=t, vgrad=.3))
    r.box('fx', -1, 4, -1, 2, 8, 2, Mat(DG, mid=3))
    gem = r.bone('gem', 'fx', (0, 18, 0))
    r.motion(gem, 4.0, combo(spin(1, 1, 1), sway(6, 0, 0)))
    r.box(gem, -2.5, 15.5, -2.5, 5, 5, 5, Mat(WH, mid=4, glow=.9, face=NG, bevel=False))
    r.box(gem, -1, 21, -1, 2, 2, 2, glowmat(DG, 5))
    r.box(gem, -1, 13, -1, 2, 2, 2, glowmat(DG, 5))
    wing = feather_wing(32, 34)
    wingR = Spr(32, 34)
    wingR.a, wingR.rgb, wingR.g = wing.a[:, ::-1].copy(), wing.rgb[:, ::-1].copy(), wing.g[:, ::-1].copy()
    for k, (sgn, spr) in enumerate(((1, wing), (-1, wingR))):
        wb = r.bone(f'wing{k}', 'fx', (sgn * 3, 12, 0))
        r.motion(wb, 1.3, sway(9, 2, 0 if sgn > 0 else .5), (0, sgn * -8, 0))
        r.slab(wb, spr, sgn * (3 + 16 - 3), 12, 0, n=2, inset=1)
    return r


# ---------------------------------------------------------------------------------------------------------------- sun burst
def burst_rays(S=40, n=16):
    """Heraldic sun in splendour: straight triangular rays alternate with wavy flame rays."""
    c = (S - 1) / 2
    yy, xx = np.mgrid[0:S, 0:S]
    dx, dy = xx - c, yy - c
    m = np.zeros((S, S), bool)
    for k in range(n):
        a = k * math.tau / n
        ux, uy = math.cos(a), math.sin(a)
        along = dx * ux + dy * uy
        perp = -dx * uy + dy * ux
        if k % 2 == 0:
            L = c - .5
            m |= (along > 8) & (along < L) & (np.abs(perp) < (L - along) / (L - 8) * 4.2 + .2)
        else:
            L = c * .78
            wav = np.sin((along - 8) * .7) * 1.6
            m |= (along > 8) & (along < L) & (np.abs(perp - wav) < (L - along) / (L - 8) * 2.8 + .4)
    return m


@prop('dawn', 'sun_burst', 'stand')
def dawn_sun_burst(r):
    r.bone('fx', 'root', (0, 0, 0))
    S = 40
    up = 22
    c = (S - 1) / 2
    rays = burst_rays(S, 16)
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    rs = Spr(S, S)
    rs.layer(rays, DG, R=2, bias=1.6, lo=.2, hi=.95, ol=DG[1], glow=None)
    rs.g[rays] = .5
    rs.paint([(x, y) for y, x in zip(*np.nonzero(rays & (rr > c * .8)))], DG[5], 1.)
    ring = (rr >= 10.2) & (rr <= 11.4)
    rs.layer(ring, DG, flat=True, bias=3.0, outline=False, glow=ring)
    ra = r.bone('rays', 'fx', (0, up, 0))
    r.motion(ra, 12.0, spin(2, 1, 1))
    r.slab(ra, rs, 0, up - S / 2, -2, n=2, inset=1)
    # the face: a golden disc with closed serene eyes, a nose and a mouth
    D = 22
    f = Spr(D, D)
    fc = (D - 1) / 2
    fy, fx = np.mgrid[0:D, 0:D]
    fr = np.hypot(fx - fc, fy - fc)
    face = fr <= D / 2 - .3
    f.layer(face, DG, R=5, bias=1.5, lo=.2, hi=.9, ol=DG[1])
    f.g[face & (fr > D / 2 - 2.6)] = .45
    for ex in (5, 13):
        f.paint([(ex, 8), (ex + 1, 8), (ex + 2, 8), (ex - 1, 7), (ex + 3, 7)], DG[1], 0)
        f.paint([(ex, 7), (ex + 1, 7), (ex + 2, 7)], DG[0], 0)
        f.paint([(ex, 5), (ex + 1, 5), (ex + 2, 5)], DG[4], 0)
    f.paint([(10, 9), (11, 9), (10, 10), (10, 11), (11, 12)], DG[2], 0)
    f.paint([(8, 15), (9, 16), (10, 16), (11, 16), (12, 15)], DG[1], 0)
    f.paint([(5, 12), (6, 13), (15, 13), (16, 12)], DG[4], .3)
    r.slab('fx', f, 0, up - D / 2, 0, n=3, inset=2)
    # a gem of pure light on the brow
    r.box('fx', -1, up + 5, -3, 2, 2, 1, glowmat(WH, 4, 1.))
    return r


# ================================================================================================================ GUNWARDEN
# ---------------------------------------------------------------------------------------------------------------- bullet
@prop('gunwarden', 'bullet', 'fly')
def gunwarden_bullet(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    ball = Mat(SILVER, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (1.4 if f in ('front', 'left', 'top') and i == 1 and j == 1 else 0))
    # a round ball: three crossed cuboids with the corners notched
    r.box('fx', -4, up - 2.5, -2.5, 8, 5, 5, ball)
    r.box('fx', -2.5, up - 4, -2.5, 5, 8, 5, ball)
    r.box('fx', -2.5, up - 2.5, -4, 5, 5, 8, ball)
    # the hot tip and the heated band
    r.box('fx', -2, up - 2, -8, 4, 4, 4, glowmat(SPARK, 4, 1.))
    r.box('fx', -1, up - 1, -11, 2, 2, 3, glowmat(SPARK, 5, 1.))
    r.box('fx', -4.5, up - 1, -1, 9, 2, 2, Mat(GUN, mid=3, vgrad=.3))                  # the rifling scar around the middle
    # tracer: a spiral of glow beads turning about the flight line, thinning out behind
    tr = r.bone('tracer', 'fx', (0, up, 0))
    r.motion(tr, .6, spin(2, 1, 1))
    for k in range(10):
        a = k * 1.3
        rad = 4.6 - k * .3
        sz = 2 if k < 6 else 1
        r.box(tr, math.cos(a) * rad - sz / 2, up + math.sin(a) * rad - sz / 2, 4 + k * 2.4, sz, sz, sz + (1 if k % 2 == 0 else 0), glowmat(SPARK, 5 - k // 4, .95))
    # a straight streak of smoke along the axis
    for k, (z, w, ln) in enumerate([(4, 3, 7), (12, 3, 6), (19, 2, 6), (26, 2, 4)]):
        r.box('fx', -w / 2, up - w / 2, z, w, w, ln, Mat(SMOKE, mid=3 - k // 2, face=NG, bevel=False))
    return r


# ---------------------------------------------------------------------------------------------------------------- muzzle flash
@prop('gunwarden', 'muzzle_flash', 'stand')
def gunwarden_muzzle_flash(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 12
    S = 31
    c = 15
    yy, xx = np.mgrid[0:S, 0:S]
    dx, dy = xx - c, yy - c
    m = np.zeros((S, S), bool)
    for k in range(8):
        a = k * math.tau / 8 + math.radians(22.5 if k % 2 else 0)
        L = 15 if k % 2 == 0 else 9.5
        ux, uy = math.cos(a), math.sin(a)
        along = dx * ux + dy * uy
        across = np.abs(-dx * uy + dy * ux)
        m |= (along > -1) & (along < L) & (across < (L - along) / L * 3.2 + .2)
    star = Spr(S, S)
    star.layer(m, SPARK, flat=True, bias=2.2, outline=False, glow=m)
    rr = np.hypot(dx, dy)
    star.layer(rr <= 6.4, SPARK, flat=True, bias=3.6, outline=False, glow=rr <= 6.4)
    star.layer(rr <= 3.6, SPARK, flat=True, bias=5.2, outline=False, glow=rr <= 3.6)
    sb = r.bone('star', 'fx', (0, up, 0))
    r.motion(sb, .5, spin(2, 1, 1))
    r.plate(sb, star, 0, up - 15.5, 0, 1)
    # a flame jet toward -z: stacked, tapering, hot at the root
    z = 0
    for k, (w, ln, t) in enumerate([(7, 5, 3), (6, 5, 4), (5, 5, 4), (4, 5, 5), (3, 4, 5), (2, 4, 5)]):
        z -= ln
        r.box('fx', -w / 2, up - w / 2, z, w, w, ln, Mat(SPARK, mid=t, face=NG, glow=1., bevel=False, vgrad=0))
    # side spikes of the jet: crossed thin blades
    for k, sgn in enumerate((-1, 1)):
        b = r.bone(f'sp{k}', 'fx', (0, up, -6))
        r.motion(b, base=(0, sgn * 24, 0))
        r.box(b, -.5, up - .5, -22, 1, 1, 16, glowmat(SPARK, 4))
        b2 = r.bone(f'su{k}', 'fx', (0, up, -6))
        r.motion(b2, base=(sgn * 24, 0, 0))
        r.box(b2, -.5, up - .5, -20, 1, 1, 14, glowmat(SPARK, 4))
    # sparks thrown out round the mouth, flickering
    for k in range(8):
        a = k * math.tau / 8 + .4
        rad = 9 + (k % 3) * 2
        b = r.bone(f'sk{k}', 'fx', (0, up, 0))
        r.motion(b, .4 + k * .03, sway(30, 1, k * .13))
        r.box(b, math.cos(a) * rad - .5, up + math.sin(a) * rad - .5, -3 - (k % 4) * 3, 1, 1, 2, glowmat(SPARK, 5, 1.))
    return r


# ---------------------------------------------------------------------------------------------------------------- casing
@prop('gunwarden', 'casing', 'fly')
def gunwarden_casing(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    tum = r.bone('tumble', 'fx', (0, up, 4))
    r.motion(tum, .8, spin(2, 1, 1))
    stripe = lambda f, i, j, W, H: (1.5 if f in ('top', 'front', 'left') and i == 1 else 0) + (-.5 if (j + i) % 11 == 0 else 0)
    body = Mat(BRASS, mid=2, vgrad=.5, detail=stripe)
    # a bottle-necked cartridge case lying along z, mouth toward -z
    r.box(tum, -4, up - 2.5, 4, 8, 5, 11, body)
    r.box(tum, -2.5, up - 4, 4, 5, 8, 11, body)
    r.box(tum, -3.5, up - 3.5, -2, 7, 7, 6, body)
    r.box(tum, -2.5, up - 2.5, -6, 5, 5, 4, Mat(BRASS, mid=3, vgrad=.4))
    r.box(tum, -1.5, up - 1.5, -7.5, 3, 3, 1.5, Mat(GUN, mid=0, face=NG, bevel=False))        # the dark mouth
    # the rim and the primer at the back
    r.box(tum, -4.5, up - 4.5, 15, 9, 9, 1.5, Mat(BRASS, mid=3, vgrad=.2))
    r.box(tum, -2, up - 2, 16.5, 4, 4, 1, Mat(SILVER, mid=3, vgrad=.4))
    r.box(tum, -.5, up - .5, 17.5, 1, 1, 1, glowmat(SPARK, 4))
    # a curl of smoke trailing from the mouth
    for k, (x, y, z, w) in enumerate([(0, 1, -10, 4), (1, 3.5, -14, 4), (0, 6, -19, 3), (-1, 8, -24, 3)]):
        r.box('fx', x - w / 2, up + y - w / 2 - 1, z - w / 2, w, w, w, Mat(SMOKE, mid=4 - k // 2, face=NG, bevel=False, detail=lambda f, i, j, W, H: .4 if (i + j) % 2 else -.2))
    return r


# ---------------------------------------------------------------------------------------------------------------- caltrops
def caltrop(r, parent, name, cx, cz, yaw, tilt=(0, 0), s=1.0):
    g = r.bone(name, parent, (cx, 0, cz))
    r.motion(g, base=(tilt[0], yaw, tilt[1]))
    iron = Mat(GUN, mid=3, vgrad=.6, detail=lambda f, i, j, W, H: (1.2 if f in ('front', 'left', 'top') and i == 0 else 0))
    hot = Mat(GUN, mid=5, vgrad=.2)
    k = s
    r.box(g, cx - 2 * k, 2.5 * k, cz - 2 * k, 4 * k, 4 * k, 4 * k, iron)               # hub
    # the up-spike and three raking spikes: a tetrahedron of iron
    r.box(g, cx - 1.5 * k, 6.5 * k, cz - 1.5 * k, 3 * k, 3 * k, 3 * k, iron)
    r.box(g, cx - .5 * k, 9.5 * k, cz - .5 * k, 1 * k, 3 * k, 1 * k, hot)
    for j in range(3):
        sb = r.bone(f'{name}s{j}', g, (cx, 4.5 * k, cz))
        r.motion(sb, base=(-52 if j else 0, 0, 0) if False else (0, j * 120, 0))
        lb = r.bone(f'{name}l{j}', sb, (cx, 4.5 * k, cz))
        r.motion(lb, base=(-56, 0, 0))
        r.box(lb, cx - 1.5 * k, 4.5 * k - 1.5 * k, cz - 5.5 * k, 3 * k, 3 * k, 4 * k, iron)
        r.box(lb, cx - .5 * k, 4.5 * k - .5 * k, cz - 9 * k, 1 * k, 1 * k, 3.5 * k, hot)
    return g


@prop('gunwarden', 'caltrops', 'ground')
def gunwarden_caltrops(r):
    r.bone('fx', 'root', (0, 0, 0))
    # a patch of scuffed packed earth holding them
    soil = Mat(WOOD, mid=1, vgrad=.2, face={**FACE_LV, 'top': .6}, detail=lambda f, i, j, W, H: blot(i, j, 3, 11) * .8)
    r.box('fx', -17, 0, -15, 34, 1, 30, Mat(ramp('241a14', '3a2c20', '54402e', '705440'), mid=1, vgrad=0, face={**FACE_LV, 'top': .5}, detail=lambda f, i, j, W, H: blot(i, j, 3, 11) * .9 + .2 * blot(i, j, 1, 5)))
    spots = [(0, 0, 20, (0, 0)), (-15, -8, 100, (0, 0)), (14, -9, 200, (0, 0)), (-10, 10, 300, (0, 0)), (14, 9, 60, (0, 0))]
    for k, (x, z, yaw, tilt) in enumerate(spots):
        caltrop(r, 'fx', f'c{k}', x, z, yaw, tilt, 1.3 if k == 0 else 1.15)
    # a few bright glints and spilled sparks of burnt powder
    for k, (x, z) in enumerate([(-6, -2), (7, 3), (-2, 12), (4, -14), (18, 0), (-19, 2)]):
        r.box('fx', x, 1, z, 1, 1, 1, glowmat(SPARK, 4 + k % 2, .8))
    return r


# ---------------------------------------------------------------------------------------------------------------- powder keg
@prop('gunwarden', 'powder_keg', 'stand')
def gunwarden_powder_keg(r):
    r.bone('fx', 'root', (0, 0, 0))
    # spilled black powder
    pw = Mat(SMOKE, mid=1, vgrad=0, face={**FACE_LV, 'top': .4}, detail=lambda f, i, j, W, H: blot(i, j, 2, 4) * .7)
    r.box('fx', -9, 0, -8, 18, 1, 16, pw)
    r.box('fx', 3, 0, 5, 12, 1, 6, pw)
    def stave(f, i, j, W, H):
        d = 0.
        if f in ('front', 'back', 'left', 'right') and i % 3 == 0 and 0 < i < W - 1: d -= .8          # the gaps between staves
        if f in ('front', 'left') and i % 3 == 1: d += .5
        return d
    wood = Mat(WOOD, mid=2, vgrad=.3, detail=stave)
    # a bulging barrel: five rings of stacked columns, widest in the middle
    for (up, h, w) in [(1, 3, 10), (4, 3, 12), (7, 6, 14), (13, 3, 12), (16, 3, 10)]:
        r.column('fx', 0, up, 0, w, h, wood)
    iron = Mat(GUN, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: (1.2 if j == 0 else 0) + (.9 if f != 'top' and i % 4 == 0 else 0))
    for (up, w) in [(2, 11), (6.5, 15), (11.5, 15), (16.5, 11)]:
        r.column('fx', 0, up, 0, w, 1.5, iron)
    # a skull stencil on the front, in powder-white
    sk = ['.XXXX.', 'XXXXXX', 'X.XX.X', 'XXXXXX', '.XXXX.', '.X.X.X'][:5]
    for j, row in enumerate(sk):
        for i, ch in enumerate(row):
            if ch == 'X': r.box('fx', -3 + i, 9.5 + (4 - j), -7.6, 1, 1, .6, Mat(WH, mid=2 if (i + j) % 2 else 3, face=NG, bevel=False))
    for (x, y) in ((-2, 11), (1, 11)):
        r.box('fx', x, y, -7.8, 1, 1, .5, Mat(SMOKE, mid=0, face=NG, bevel=False))
    # the lid: a flat head with a bung and the fuse running out
    r.column('fx', 0, 19, 0, 9, 1.5, Mat(WOOD, mid=3, vgrad=.2))
    r.column('fx', 3, 20.5, 2, 3, 1.5, Mat(GUN, mid=2, vgrad=.4))
    fuse = Mat(WOOD, mid=3, face=NG, bevel=False, detail=lambda f, i, j, W, H: .5 if (i + j) % 2 else -.3)
    names = chain(r, 'fx', 'fuse', (3, 21, 2), 0, [(2, 3), (2, 3), (2, 3), (2, 2)], [18, 14, 14, 10], fuse, plane='z',
                  anim=lambda k, n: (1.1, sway(7 + k, 2, k * .15)))
    # the burning tip
    tip = names[-1]
    r.box(tip, 3 - 1.5, 21 + 11, 2 - 1.5, 3, 3, 3, glowmat(SPARK, 5, 1.))
    r.box(tip, 3 - .5, 21 + 14, 2 - .5, 1, 2, 1, glowmat(SPARK, 4, 1.))
    for k, (x, up, z) in enumerate([(5, 31, 4), (1, 33, 2), (6, 29, -1), (3, 36, 3)]):
        b = r.bone(f'spk{k}', 'fx', (x, up, z))
        r.motion(b, 1.0 + k * .13, combo(sway(35, 2, k * .21), sway(35, 0, k * .4)))
        r.box(b, x - .5, up - .5, z - .5, 1, 1, 1, glowmat(SPARK, 5, 1.))
    return r


# ---------------------------------------------------------------------------------------------------------------- turret
@prop('gunwarden', 'turret', 'stand')
def gunwarden_turret(r):
    r.bone('fx', 'root', (0, 0, 0))
    brass = lambda mid: Mat(BRASS, mid=mid, vgrad=.55, detail=lambda f, i, j, W, H: (1.1 if f in ('front', 'left', 'top') and (i == 0 or j == 0) else 0))
    plate = Mat(BRASS, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: (1.2 if W > 4 and H > 4 and ((i == 1 and j == 1) or (i == W - 2 and j == 1) or (i == 1 and j == H - 2) or (i == W - 2 and j == H - 2)) else 0)
                + (.8 if f in ('front', 'left', 'top') and (i == 0 or j == 0) else 0) + (-.6 if f in ('front', 'back', 'left', 'right') and W > 6 and j == H // 2 else 0))
    steel = Mat(GUN, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (.9 if f in ('front', 'left', 'top') and (i == 0 or j == 0) else 0))
    # tripod: three splayed legs on iron feet, a collar where they meet
    for k in range(3):
        a = k * 120
        lg = r.bone(f'leg{k}', 'fx', (0, 12, 0))
        r.motion(lg, base=(0, a, 0))
        tl = r.bone(f'legt{k}', lg, (0, 12, 0))
        r.motion(tl, base=(-28, 0, 0))
        r.box(tl, -1.5, 0, -2 - 1.5, 3, 12, 3, steel)
        r.box(tl, -2, -.5, -3.5, 4, 2, 4, brass(2))                           # foot cap
    r.box('fx', -6.5, 0, -6.5, 13, 1, 13, Mat(GUN, mid=1, vgrad=.2, face={**FACE_LV, 'top': .4}))
    r.column('fx', 0, 10, 0, 8, 3, brass(3))
    # the pillar and a slewing ring with gear teeth
    r.column('fx', 0, 13, 0, 6, 6, steel)
    r.column('fx', 0, 18, 0, 12, 2, brass(2))
    for k in range(10):
        b = r.bone(f'tooth{k}', 'fx', (0, 18, 0))
        r.motion(b, base=(0, 36 * k, 0))
        r.box(b, -1, 18, -7, 2, 2, 1.2, Mat(BRASS, mid=4, vgrad=.2))
    # the head turns, scanning left and right
    head = r.bone('head', 'fx', (0, 20, 0))
    r.motion(head, 6.0, sway(38, 1, 0))
    r.box(head, -6, 20, -5, 12, 8, 10, plate)                                  # armoured housing
    r.box(head, -5, 28, -4, 10, 2, 8, brass(2))                                # roof
    r.box(head, -4, 30, -3, 8, 1, 6, steel)
    # the lens: a glowing amber eye set in a brass collar at the front
    r.box(head, -3, 22, -6, 6, 6, 1, brass(4))
    r.box(head, -2, 23, -6.8, 4, 4, 1, Mat(SPARK, mid=4, face=NG, glow=1., bevel=False))
    r.box(head, -1, 24, -7.2, 2, 2, .6, glowmat(SPARK, 5, 1.))
    r.box(head, 1.5, 27.5, -6.4, 1.5, 1.5, .8, glowmat(ramp('5a0808', 'b01818', 'ff4040', 'ff9090'), 2, 1.))      # a red status lamp
    # ammunition hopper on the back, with a belt of brass climbing over the shoulder
    r.box(head, -4, 28, 3.5, 8, 5, 5, plate)
    for k in range(5):
        r.box(head, -3.2 + k * 1.6, 27 - (k % 2) * .5, 4.2 + (k % 2), 1, 2, 1, Mat(BRASS, mid=5, vgrad=.2))
    for k in range(4):
        r.box(head, -5.5, 25.2 - k * 2, 3.8 + k * .5, 1, 1.6, 1.4, Mat(BRASS, mid=4, vgrad=.2))
    # side gears
    for k, sgn in enumerate((-1, 1)):
        gb = r.bone(f'gear{k}', head, (sgn * 6.6, 24, 0))
        r.motion(gb, 2.4, spin(0, 1, sgn))
        r.box(gb, sgn * 6.6 - (0 if sgn > 0 else 1), 22, -2, 1, 4, 4, brass(3))
        for q in range(4):
            gb2 = r.bone(f'gear{k}t{q}', gb, (sgn * 6.6, 24, 0))
            r.motion(gb2, base=(45 * q, 0, 0))
            r.box(gb2, sgn * 6.6 - (0 if sgn > 0 else 1), 23.2, -3, 1, 1.6, 6, brass(4))
    # the rotating barrel cluster: a shroud, then three long barrels turning about the z axis, rings and a muzzle brake
    r.box(head, -4, 22, -12, 8, 8, 6, steel)
    r.box(head, -4.5, 21.5, -13.5, 9, 9, 1.5, brass(3))
    cl = r.bone('cluster', head, (0, 26, 0))
    r.motion(cl, 1.0, spin(2, 1, 1))
    for q in range(3):
        a = q * math.tau / 3 + math.pi / 2
        bx, by = math.cos(a) * 2.8, math.sin(a) * 2.8
        r.box(cl, bx - 1.5, 26 + by - 1.5, -28, 3, 3, 14, Mat(GUN, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: .9 if f in ('top', 'front', 'left') and i == 0 else 0))
        r.box(cl, bx - 1.8, 26 + by - 1.8, -31, 3.6, 3.6, 3, brass(2))
        r.box(cl, bx - .8, 26 + by - .8, -31.6, 1.6, 1.6, .8, Mat(SMOKE, mid=0, face=NG, bevel=False))
    r.box(cl, -1.5, 24.5, -28, 3, 3, 14, Mat(GUN, mid=2))
    r.box(cl, -4.5, 21.5, -21, 9, 9, 1.5, brass(3))
    r.box(cl, -4.5, 21.5, -26, 9, 9, 1.5, brass(3))
    # a little pennant antenna with a glowing tip
    ant = r.bone('ant', head, (4, 30, 3))
    r.motion(ant, 3.0, sway(8, 2, .2))
    r.box(ant, 3.5, 30, 2.5, 1, 7, 1, steel)
    r.box(ant, 3, 36.5, 2, 2, 2, 2, glowmat(SPARK, 4, 1.))
    # vents with a lick of steam
    for k, (x, z) in enumerate([(-5.5, 1), (5.5, -1)]):
        b = r.bone(f'steam{k}', head, (x, 30, z))
        r.motion(b, 2.0 + k * .4, sway(12, 2, k * .3))
        r.box(b, x - .8, 30, z - .8, 1.6, 2.5, 1.6, Mat(SMOKE, mid=5, face=NG, bevel=False))
    return r


# ---------------------------------------------------------------------------------------------------------------- smoke
def plume_sprite(variant):
    """A billowing plume as a flat cloud sprite: overlapping round lobes, each outlined by a dark lower-right rim, lit from
    the upper left, with a warm glow along the base where the shot went off."""
    W, H = 34, 50
    circles = [(17, 43, 8), (8, 44, 6), (26, 44, 6), (17, 34, 9), (8, 32, 6), (26, 33, 7), (16, 24, 8), (23, 21, 6), (10, 20, 6), (17, 13, 6.5), (13, 6.5, 4.5), (20, 4.5, 3.5)]
    if variant == 1:
        circles = [(17, 44, 7), (9, 43, 6), (25, 45, 5), (18, 35, 8), (26, 31, 6), (9, 31, 7), (18, 24, 7), (11, 17, 5), (23, 16, 6), (16, 9, 5.5), (21, 3.5, 3.5)]
    elif variant == 2:
        circles = [(16, 44, 8), (26, 43, 6), (7, 45, 5), (15, 34, 8), (25, 33, 6), (7, 28, 5), (17, 24, 7), (10, 15, 5.5), (21, 17, 5), (14, 7, 5), (18, 2.5, 2.5)]
    m = Mk(W, H)
    for (cx, cy, rr) in circles: m.circle(cx, cy, rr)
    mask = m.mask()
    sp = Spr(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.zeros((H, W))
    for (cx, cy, rr) in circles:                       # lobe rims: darker on the lower-right edge of each puff, lighter top-left
        d = np.hypot(xx - cx, yy - cy)
        rim = (d > rr - 1.7) & (d <= rr)
        lower = (xx - cx) * .6 + (yy - cy) > 0
        adj[rim & lower & mask] -= 1.3
        adj[rim & ~lower & mask] += .5
    sp.layer(mask, SMOKE, R=7, bias=2.6, adj=adj, ol=SMOKE[1], lo=.25, hi=.95, vgrad=.35)
    base = mask & (yy > H - 9)
    for y, x in zip(*np.nonzero(base)):
        t = (y - (H - 9)) / 8.0
        sp.rgb[y, x] = swatch(SPARK, 1 + int(t * 2.4) + (1 if (x + y) % 3 == 0 and t > .3 else 0)) if t > .25 else sp.rgb[y, x]
        sp.g[y, x] = .35 + .45 * t if t > .25 else 0
    return sp


@prop('gunwarden', 'smoke', 'stand')
def gunwarden_smoke(r):
    r.bone('fx', 'root', (0, 0, 0))
    # three crossed cloud planes, drifting against each other
    for k, yaw in enumerate((0, 60, 120)):
        g_ = r.bone(f'pl{k}', 'fx', (0, 0, 0))
        r.motion(g_, base=(0, yaw, 0))
        b_ = r.bone(f'plb{k}', g_, (0, 0, 0))
        r.motion(b_, 8.0 + k * 1.5, sway(5, 2, k * .3))
        r.slab(b_, plume_sprite(k), 0, 1, 0, n=2, inset=1)
    # a few detached wisps hanging off the top
    for k, (x, up, z, s_, dur, ph) in enumerate([(-10, 24, 3, 7, 5.0, 0), (11, 31, -2, 6, 4.5, .4), (-6, 38, -3, 5, 4.0, .7)]):
        sp_ = plume_sprite(2)
        small = Spr(14, 14)
        mm = Mk(14, 14).circle(7, 7, 5.5).circle(10, 5, 3).mask()
        small.layer(mm, SMOKE, R=4, bias=2.8, ol=SMOKE[2], lo=.25, hi=.95)
        b = r.bone(f'wisp{k}', 'fx', (x, up, z))
        r.motion(b, dur, combo(spin(1, 1, 1), sway(10, 0, ph)))
        r.plate(b, small, x, up, z, 1)
        b2 = r.bone(f'wispx{k}', b, (x, up, z))
        r.motion(b2, base=(0, 90, 0))
        r.plate(b2, small, x, up, z, 1)
    # orange embers flicking up through the plume
    for k, (x, up, z, dur) in enumerate([(-9, 8, 3, 1.6), (9, 14, -2, 2.0), (-4, 22, -6, 1.8), (6, 28, 5, 2.2), (0, 18, 9, 1.4)]):
        b = r.bone(f'ember{k}', 'fx', (x, up, z))
        r.motion(b, dur, sway(40, 2, k * .17))
        r.box(b, x - .5, up - .5, z - .5, 1, 1, 1, glowmat(SPARK, 5, 1.))
    return r
