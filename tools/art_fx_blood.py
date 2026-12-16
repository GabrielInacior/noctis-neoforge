"""Bloodline art props of the three vampire houses that work blood: Vesper (blood, bats, duels), Strigoi (plague, eyes,
talons) and Lilin (hexes, glyph geometry). Twenty rigs, see docs/ART_FX.md; built by tools/art_fx.py.

Conventions are in art_fx_lib.py: 'stand' on up=0, 'fly' along z with the tip toward -z and centred 6 px up, 'sweep' a
crescent in the x/up plane centred at up=14 and 'ground' a flat disc up to 48 px. A sprite drawn for a side plate has its tip
on the right (the bone is turned 90 degrees so the tip points to -z); a sprite drawn for a flat (top) plate has its tip on
the last row.
"""
import math

import numpy as np
from PIL import Image  # noqa: F401

from art_fx_lib import (ARig, Mat, Mk, Spr, blot, chain, combo, erode, hsh, prop, ramp, spin, sway, FACE_LV, dist_in, blur, line_px)

TAU = math.tau


# ---------------------------------------------------------------------------------------------------------------- helpers
def sprite(mask, rp, **kw):
    h, w = mask.shape
    sp = Spr(w, h)
    sp.layer(mask, rp, **kw)
    return sp


def bone_rot(r, name, parent, at, rot=(0, 0, 0)):
    """A bone with a constant pose (no idle)."""
    b = r.bone(name, parent, at)
    if any(rot):
        r.motion(b, base=tuple(rot))
    return b


def disc_mask(w, h, cx, cy, rad):
    yy, xx = np.mgrid[0:h, 0:w]
    return np.hypot(xx + .5 - cx, yy + .5 - cy) <= rad


def ring_mask(w, h, cx, cy, r0, r1):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx + .5 - cx, yy + .5 - cy)
    return (d >= r0) & (d <= r1)


def line_on(sp, pts, col, g=0., only=True):
    """Paints a 1 px polyline on a sprite (pts are floats)."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        out += line_px(x0, y0, x1, y1)
    (sp.paint if only else sp.paint_any)(out, col, g)
    return sp


def put_glow(sp, mask, g=1.):
    sp.g[mask & sp.a] = g


def tone_map(w, h, fn, rp, mask, outline=None, glow=None):
    """A sprite whose pixel tones come from fn(x, y) -> ramp index (or None for transparent): used for hand-tuned art."""
    sp = Spr(w, h)
    n = len(rp)
    for y in range(h):
        for x in range(w):
            if not mask[y, x]:
                continue
            t = fn(x, y)
            if t is None:
                continue
            sp.rgb[y, x] = rp[max(0, min(n - 1, int(t)))]
            sp.a[y, x] = True
    if outline is not None:
        edge = mask & ~erode(mask)
        for y, x in zip(*np.nonzero(edge)):
            sp.rgb[y, x] = outline
    if glow is not None:
        sp.g[glow & sp.a] = 1.
    return sp


def flip_v(sp):
    o = Spr(sp.w, sp.h)
    o.rgb, o.a, o.g = sp.rgb[::-1].copy(), sp.a[::-1].copy(), sp.g[::-1].copy()
    return o


def flip_h(sp):
    o = Spr(sp.w, sp.h)
    o.rgb, o.a, o.g = sp.rgb[:, ::-1].copy(), sp.a[:, ::-1].copy(), sp.g[:, ::-1].copy()
    return o


def soil(r, bone, rp, rad=8, h=3, seed=1):
    """A small churned mound: three stacked slabs."""
    m = Mat(rp, mid=1, detail=lambda f, i, j, W, H: blot(i, j, 3, seed) * .8)
    for (x, z, w, d, hh) in [(-rad, -rad, rad * 2, rad * 2, 1), (-rad + 2, -rad + 3, rad * 2 - 4, rad * 2 - 5, 2), (-rad + 5, -rad + 5, rad * 2 - 10, rad * 2 - 9, h)]:
        r.box(bone, x, 0, z, w, hh, d, m)


# ================================================================================================================ VESPER
INK = ramp('080208', '1c0610', '3a101c', '5e1a2a', '8e2a3c', 'c04458')
BLOOD = ramp('1c0308', '4a0a14', '8a1424', 'c42238', 'f0505e', 'ffc0c0')
GILT = ramp('2c1e06', '6a4a14', 'b48a28', 'e4c458', 'fff0a0')
IVORY = ramp('2c2224', '665850', 'a89888', 'd8ccb8', 'fff6e4')
WOOD_V = ramp('0e0608', '261016', '441c24', '6a2c34', '8c4048')


def crescent_mask(w, h, t, taper=.985):
    """An arch crescent: ends low and sharp, thick in the middle. t is the thickness at the middle."""
    m = Mk(w, h)
    m.ellipse(w / 2, h, w / 2, h - .5, 255)
    ry = h - .5
    k = 1 / math.sqrt(max(.05, 1 - (t / ry) ** 2)) * taper
    m.ellipse(w / 2, h + t, w / 2 * k, ry, 0)
    return m.mask()


@prop('vesper', 'scythe_arc', 'sweep')
def vesper_scythe_arc(r):
    W, H = 50, 28
    m = crescent_mask(W, H, 12, .975)
    # a long drawn-out right tip rising past the arch, as a scythe's point does
    tip = Mk(W, H).poly([(W - 12, H - 5), (W - 1.5, H - 13), (W - 2, H - 9.5), (W - 7, H - 3)]).mask()
    m = m | tip
    yy, xx = np.mgrid[0:H, 0:W]
    cols = [np.nonzero(m[:, x])[0] for x in range(W)]
    lowest = [c.max() if len(c) else -1 for c in cols]
    highest = [c.min() if len(c) else -1 for c in cols]
    sp = Spr(W, H)
    adj = np.zeros((H, W))
    adj[(xx + yy * 2) % 9 == 0] -= .45
    sp.layer(m, INK, R=4, vgrad=-.9, bias=1.35, adj=adj, lo=.2, hi=.9, ol=INK[0])
    # the outer edge burns blood red, two pixels deep, with white-hot beads
    edge = []
    for x in range(W):
        if highest[x] >= 0:
            edge.append((x, highest[x]))
            if x % 3 != 1: edge.append((x, highest[x] + 1))
    sp.paint(edge, BLOOD[4], .9)
    sp.paint([(x, y) for (x, y) in edge if x % 7 == 3], BLOOD[5], 1.)
    # a ridge line along the blade's belly, one tone lighter
    sp.paint([(x, lowest[x] - 3) for x in range(10, W - 12) if lowest[x] - 3 > highest[x] + 3 and x % 2 == 0], INK[4], .0)
    # drips: three teardrops hanging from the inner edge
    for x0, ln in ((15, 5), (27, 7), (37, 4)):
        y0 = lowest[x0] + 1
        for k in range(ln):
            sp.paint_any([(x0, y0 + k), (x0 + 1, y0 + k)], BLOOD[3 if k < ln - 1 else 4], .55)
        sp.paint_any([(x0 - 1, y0 + ln - 1), (x0 + 2, y0 + ln - 1), (x0, y0 + ln), (x0 + 1, y0 + ln)], BLOOD[3], .55)
        sp.paint_any([(x0 - 1, y0 + ln - 1), (x0, y0 + ln - 1)], BLOOD[5], .9)
    b = r.bone('arc', 'root', (0, 14, 0))
    r.slab(b, sp, 0, 14 - sp.h / 2 + 4, 0, n=3, inset=1)
    r.motion(b, 2.4, sway(2.5, 2, 0))
    return r


@prop('vesper', 'rapier', 'fly')
def vesper_rapier(r):
    r.bone('fx', 'root', (0, 0, 0))
    L, H = 46, 11
    cy = 5
    # side profile: pommel, wrapped grip, a swept bell guard, a long fluted blade tapering to a needle
    mk = Mk(L, H)
    mk.poly([(0, cy - 2.2), (3, cy - 2.6), (3, cy + 2.6), (0, cy + 2.2)])
    mk.poly([(3, cy - 1), (11, cy - 1), (11, cy + 1), (3, cy + 1)])
    mk.poly([(11, cy - 4.8), (13, cy - 4.8), (13.5, cy + 4.8), (11, cy + 4.8)])
    mk.poly([(13, cy - 1.8), (L - 14, cy - 1.7), (L, cy), (L - 14, cy + 1.7), (13, cy + 1.8)])
    mk.line([(11, cy - 4.4), (7, cy - 4.4), (4.4, cy - 2.2)], 1.2)
    mk.line([(11, cy + 4.4), (7, cy + 4.4), (4.4, cy + 2.2)], 1.2)
    side = mk.mask()
    sp = Spr(L, H)
    sp.layer(side, BLOOD, R=2, vgrad=-.5, bias=1.5, lo=.2, hi=.95, ol=INK[1])
    for y in range(H):
        for x in range(L):
            if not side[y, x]: continue
            if x < 3: sp.rgb[y, x], sp.g[y, x] = GILT[3 if y < cy else 2], 0
            elif x < 11 and abs(y - cy) <= 1: sp.rgb[y, x], sp.g[y, x] = INK[3 if x % 2 else 5], 0
            elif x < 11: sp.rgb[y, x], sp.g[y, x] = GILT[2 + (y == cy - 4 or x == 6 and False)], 0
            elif x < 14: sp.rgb[y, x], sp.g[y, x] = GILT[3 if x == 12 else 2], 0
    for x in range(14, L - 1):
        sp.paint([(x, cy)], BLOOD[5], .9)                                      # glowing fuller
        if x < L - 12: sp.paint([(x, cy - 1)], BLOOD[4], .25)
    sp.paint([(1, cy)], BLOOD[5], 1.)
    sp.paint([(L - 1, cy)], (255, 244, 230), 1.)
    # top view (tip on the last row): the guard swept wide, loops either side of the hilt
    TW = 13
    mk = Mk(TW, L)
    mk.poly([(5.2, 0), (7.8, 0), (7.8, 3), (5.2, 3)])
    mk.poly([(6, 3), (7, 3), (7, 11), (6, 11)])
    mk.poly([(.3, 10.4), (12.7, 10.4), (11.4, 13.4), (1.6, 13.4)])
    mk.poly([(5.4, 13), (7.6, 13), (7, L - 14), (6.5, L)])
    mk.poly([(5.4, 13), (7.6, 13), (6.5, L)])
    mk.line([(2.2, 11), (2.2, 6), (5, 3.4)], 1.0)
    mk.line([(10.8, 11), (10.8, 6), (8, 3.4)], 1.0)
    top = mk.mask()
    tp = Spr(TW, L)
    tp.layer(top, BLOOD, R=2, bias=1.5, lo=.2, hi=.95, ol=INK[1])
    for y in range(L):
        for x in range(TW):
            if not top[y, x]: continue
            if y < 3: tp.rgb[y, x] = GILT[3 if y == 1 else 2]
            elif y < 11 and abs(x - 6) <= 0: tp.rgb[y, x] = INK[3 if y % 2 else 5]
            elif y < 14: tp.rgb[y, x] = GILT[3 if y == 11 else 2]
    for y in range(14, L - 1):
        tp.paint([(6, y)], BLOOD[5], .9)
    tp.paint([(6, L - 1)], (255, 244, 230), 1.)
    tipb = r.bone('tipb', 'fx', (0, 6, 0))
    r.motion(tipb, base=(0, 90, 0))
    r.plate(tipb, sp, 0, 6 - H / 2, 0, 1)
    r.flatplate('fx', tp, 0, 6 - .5, 0)
    return r


# ---------------------------------------------------------------------------------------------------------------- bat swarm
def bat_wing_mask(w, h):
    """A top view wing, root at the left, leading edge along the TOP row, scalloped trailing edge."""
    m = Mk(w, h)
    m.poly([(0, 1.2), (w * .34, 0), (w, .4), (w * .9, h * .34), (w * .8, h * .76), (w * .66, h * .44), (w * .52, h * .92), (w * .38, h * .56),
            (w * .2, h), (0, h * .7)])
    return m.mask()


def bat_wing(w, h, rp=INK, rim=BLOOD):
    """Two wing sprites: (flat, upright). Both have the leading edge on the top row (flat: flip it to sit at -z)."""
    m = bat_wing_mask(w, h)
    sp = Spr(w, h)
    sp.layer(m, rp, R=2, vgrad=-.6, bias=1.6, lo=.2, hi=.95, ol=rp[1])
    for (tx, ty) in ((w - 1, 0), (w * .8, h * .76), (w * .52, h * .92)):
        line_on(sp, [(w * .34, 1), (tx, ty)], rp[1])
    sp.paint([(x, 0) for x in range(2, w - 1)], rim[3], .5)
    return flip_v(sp), sp


def bat(r, parent, name, at, yaw, k, phase, rp=INK, wing=(14, 10), glowcol=(255, 70, 80), big=1.):
    """One bat: a body, a head with ears and glowing eyes, and two flapping wings. at is its centre in rig space."""
    x, up, z = at
    g = r.bone(name, parent, at)
    r.motion(g, base=(0, yaw, 0))
    body = Mat(rp, mid=2, vgrad=.5)
    head = Mat(rp, mid=3, detail=lambda f, i, j, W, H: ((glowcol, 1.) if f == 'front' and j == 1 and i in (0, W - 1) else 0), vgrad=.3)
    r.box(g, x - 2, up - 2, z - 2, 4, 4, 7, body)
    r.box(g, x - 2, up - 1.5, z - 6, 4, 4, 4, head)
    r.box(g, x - 2, up + 2.2, z - 5.4, 1, 3, 1, body)
    r.box(g, x + 1, up + 2.2, z - 5.4, 1, 3, 1, body)
    r.box(g, x - 1, up - 1.5, z + 5, 2, 1, 4, body)
    w, h = wing
    for side in (-1, 1):
        flat, up_ = bat_wing(w, h, rp)
        if side < 0: up_ = flip_h(up_)
        wb = r.bone(f'{name}_w{side}', g, (x + side * 1.8, up + 1.2, z + 1))
        r.motion(wb, .9 + k * .07, sway(32, 2, phase + k * .1), (0, 0, side * 12))
        r.plate(wb, up_, x + side * (1.8 + w / 2), up + 1.2 - h + 2, z + 1, 1)
    return g


@prop('vesper', 'bat_swarm', 'stand')
def vesper_bat_swarm(r):
    r.bone('fx', 'root', (0, 0, 0))
    ring = r.bone('swarm', 'fx', (0, 0, 0))
    r.motion(ring, 7.0, spin(1, 1, 1))
    spec = [(13, 9, 0, 1.0, (16, 11)), (15, 20, 72, 1.2, (16, 11)), (12, 30, 144, .8, (12, 8)), (14, 14, 216, 1.1, (14, 10)), (13, 25, 288, .9, (12, 8))]
    for k, (R, up, ang, ph, wing) in enumerate(spec):
        a = math.radians(ang)
        bat(r, ring, f'bat{k}', (R * math.cos(a), up, R * math.sin(a)), -(ang + 90), k, ph * .3, wing=wing)
    return r


# ---------------------------------------------------------------------------------------------------------------- rose
THORN_V = ramp('0a0408', '1c0a10', '34141c', '561e28', '7c2c38')
LEAF_V = ramp('060a08', '102018', '1e3a2a', '32583c', '4c7a54')


def rose_petal(w, h, light=0):
    """A rounded petal: wide at the shoulders, a tapered base, a notched curled tip, a gloss streak and a gilt vein."""
    m = Mk(w, h).poly([(w * .3, h), (0, h * .55), (w * .06, h * .18), (w * .34, 0), (w * .5, h * .1), (w * .66, 0), (w * .94, h * .18), (w, h * .55), (w * .7, h)]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.zeros((h, w))
    adj[(xx == w // 2) & (yy > h * .35)] -= .7
    adj[((xx - w * .5) * 1.6 + yy) % 6 == 0] -= .35
    sp.layer(m, BLOOD, R=2, vgrad=-1.1, bias=1.7 + light, adj=adj, lo=.25, hi=.95, ol=BLOOD[1])
    sp.paint([(int(w * .22), int(h * .3)), (int(w * .22), int(h * .3) + 1), (int(w * .28), int(h * .2))], BLOOD[5], 0)
    sp.paint([(w // 2 + 1, int(h * .55)), (w // 2 + 1, int(h * .55) + 1)], GILT[3], .5)
    return sp


@prop('vesper', 'rose', 'stand')
def vesper_rose(r):
    r.bone('fx', 'root', (0, 0, 0))
    # churned soil with fallen petals
    soil(r, 'fx', ramp('0c0608', '1e0e12', '381a20', '56282e'), rad=8, h=2, seed=9)
    fall = Spr(22, 22)
    for k, (cx, cy) in enumerate([(5, 6), (15, 5), (17, 15), (7, 16), (11, 11)]):
        pm = Mk(22, 22).ellipse(cx, cy, 3.2, 2.1).mask()
        fall.layer(pm, BLOOD, R=2, bias=1.6 + (k % 2) * .4, outline=True, ol=BLOOD[1], lo=.25, hi=.9)
    r.flatplate('fx', fall, 0, 2.2, 0)
    # the stem: black-red, curved, with thorns on alternate segments
    stem = Mat(THORN_V, mid=2, detail=lambda f, i, j, W, H: (1.2 if i == 0 and f == 'front' else 0) - (.6 if j % 4 == 0 else 0), vgrad=.4)
    segs = [(4, 5), (4, 5), (3, 5), (3, 4), (3, 3)]
    names = chain(r, 'fx', 'stem', (0, 2, 0), 0, segs, [5, -9, 10, -8, 4], stem, anim=lambda k, n: (5.0, sway(2 + k * .6, 0, k * .13)))
    up = 2
    thorn = Mk(4, 4).poly([(0, 4), (0, 0), (4, 2)]).mask()
    tspr = sprite(thorn, BLOOD, flat=True, bias=2.0, ol=BLOOD[1])
    for k, (w, h) in enumerate(segs):
        if k in (0, 2, 3):
            for sd in (-1, 1):
                tb = r.bone(f'th{k}{sd}', names[k], (sd * w / 2, up + 2, 0))
                r.motion(tb, base=(0, 0, 0))
                sp = tspr if sd > 0 else flip_h(tspr)
                r.plate(tb, sp, sd * (w / 2 + 2), up + 1.5, 0, 1)
        up += h
    # two black leaves
    leaf = Mk(9, 5).poly([(0, 2.5), (3, 0), (9, 2.5), (3, 5)]).mask()
    lsp = sprite(leaf, LEAF_V, R=2, bias=1.6, ol=LEAF_V[0])
    line_on(lsp, [(0.5, 2.5), (8, 2.5)], LEAF_V[1])
    for k, (idx, sd) in enumerate(((1, 1), (3, -1))):
        a0 = 2 + sum(h for _, h in segs[:idx])
        lb = r.bone(f'leaf{k}', names[idx], (sd * 1.5, a0 + 2, 0))
        r.motion(lb, 4.0 + k, sway(6, 2, k * .3), (0, 0, sd * -24))
        r.plate(lb, lsp if sd > 0 else flip_h(lsp), sd * 6, a0 + 1, 0, 1)
    top = names[-1]
    bud = 2 + sum(h for _, h in segs)
    # the bloom: a dark heart, two tiers of petals around it, black sepals
    heart = Mat(BLOOD, mid=1, glow=.5, detail=lambda f, i, j, W, H: .5 if (i + j) % 3 == 0 else 0)
    r.box(top, -2.5, bud, -2.5, 5, 4, 5, heart)
    for tier, (n, w, h, tilt, rad, up0, light) in enumerate([(5, 8, 9, 34, 2.2, 0, .2), (6, 9, 10, 62, 3.4, -1, -.1)]):
        for k in range(n):
            yaw = k * 360 / n + tier * 31
            ring = r.bone(f'ring{tier}{k}', top, (0, bud, 0))
            r.motion(ring, base=(0, yaw, 0))
            pv = r.bone(f'pet{tier}{k}', ring, (0, bud + 1 + up0, -rad))
            r.motion(pv, 4.0 + tier, sway(3.5, 0, k * .2), (tilt, 0, 0))
            r.plate(pv, rose_petal(w, h, light), 0, bud + 1 + up0, -rad - .5, 1)
    sepal = sprite(Mk(5, 6).poly([(0, 6), (2.5, 0), (5, 6)]).mask(), LEAF_V, flat=True, bias=2.3, ol=LEAF_V[0])
    for k in range(4):
        ring = r.bone(f'sep{k}', top, (0, bud, 0))
        r.motion(ring, base=(0, k * 90 + 40, 0))
        pv = r.bone(f'sepb{k}', ring, (0, bud, -2.6))
        r.motion(pv, base=(105, 0, 0))
        r.plate(pv, sepal, 0, bud - 6, -2.6, 1)
    return r


# ---------------------------------------------------------------------------------------------------------------- blood pool
@prop('vesper', 'blood_pool', 'ground')
def vesper_blood_pool(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = N / 2

    def polar(x, y):
        dx, dy = x + .5 - c, y + .5 - c
        return math.hypot(dx, dy), math.atan2(dy, dx)

    yy, xx = np.mgrid[0:N, 0:N]
    rr = np.hypot(xx + .5 - c, yy + .5 - c)
    disc = rr <= 23.4
    hole = rr < 12.5

    def tone(x, y):
        rd, a = polar(x, y)
        if rd > 21.3:                      # gilded outer ring with segment gaps
            seg = int(((a + math.pi) / TAU) * 24 + .5) % 2
            return 20 + (3 if rd < 22.4 else 2 if seg == 0 else 1)
        if rd > 19.4:                      # a thin dark gap, then pointed gothic arches in gilt
            arch = abs(((a + math.pi) / TAU * 12) % 1 - .5)
            return 20 + (2 if rd > 20.2 - arch * 1.6 and arch < .3 else 0)
        base = 2 + (1 if (x + y * 2) % 5 == 0 else 0)
        for band, wd in ((14.5, .6), (17.3, .6)):
            if abs(rd - band) < wd: base = 1
        if abs(rd - 16) < .5: base = 4
        if rd > 15 and (rd * 2.1 + a * 3) % 5 < .6: base = 3
        # gloss: a crescent of light in the upper left
        if abs(rd - 18.2) < .55 and -2.9 < a < -1.7: base = 5
        return base
    pal = list(BLOOD) + [GILT[0]] * 14 + list(GILT)
    outer = Spr(N, N)
    for y in range(N):
        for x in range(N):
            if not (disc[y, x] and not hole[y, x]): continue
            t = tone(x, y)
            col = pal[t]
            outer.rgb[y, x], outer.a[y, x] = col, True
            outer.g[y, x] = .55 if (t == 5 or (t == 4 and rr[y, x] < 17)) else 0
    edge = outer.a & ~erode(outer.a)
    for y, x in zip(*np.nonzero(edge)): outer.rgb[y, x] = INK[1]
    r.flatplate('fx', outer, 0, 0, 0)
    # the rosette in the middle, turning: eight pointed petals around a gilt eye
    M = 28
    cm = M / 2
    ir = Spr(M, M)
    for y in range(M):
        for x in range(M):
            dx, dy = x + .5 - cm, y + .5 - cm
            rd, a = math.hypot(dx, dy), math.atan2(dy, dx)
            if rd > 13.4: continue
            petal = abs(((a + math.pi) / TAU * 8) % 1 - .5)
            reach = 12.4 - petal * 20
            if rd > reach and rd > 4:
                ir.rgb[y, x], ir.a[y, x], ir.g[y, x] = BLOOD[1 if rd > 12 else 2], True, 0
                continue
            if rd <= 2.4: col, g = GILT[4 if rd < 1.2 else 3], 1.
            elif rd <= 4: col, g = GILT[2], 0
            elif abs(petal) < .06: col, g = BLOOD[1], 0
            else:
                t = 3 + (1 if petal < .22 and rd < 9 else 0) - (1 if rd > reach - 1.2 else 0)
                col, g = BLOOD[t], .35 if t == 4 else 0
            ir.rgb[y, x], ir.a[y, x], ir.g[y, x] = col, True, g
    spin_b = r.bone('rosette', 'fx', (0, 1, 0))
    r.motion(spin_b, 14.0, spin(1, 1, 1))
    r.flatplate(spin_b, ir, 0, 1, 0)
    return r


# ---------------------------------------------------------------------------------------------------------------- fangs
def bez(p0, p1, p2, n=12):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def fang_sprite(w, h, lean=.8, stain=6):
    """A curved canine, wide at the root, hooked to a needle point (tip at the top, bending right), root stained with blood."""
    tip = (w * lean, 0)
    left = bez((.3, h), (.8, h * .32), tip)
    right = bez((w - .3, h), (w * .78, h * .5), tip)
    m = Mk(w, h).poly(left + right[::-1]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.zeros((h, w))
    adj[(xx >= np.array([min(w - 1, int(left[min(11, max(0, int((1 - y / h) * 12)))][0]) + 1) for y in range(h)])[:, None]) & (xx <= np.array([min(w - 1, int(left[min(11, max(0, int((1 - y / h) * 12)))][0]) + 2) for y in range(h)])[:, None])] += .9
    sp.layer(m, IVORY, R=3, vgrad=-.6, bias=1.5, adj=adj, lo=.25, hi=.9, ol=IVORY[0])
    # blood-stained root with drips
    for y in range(h - stain, h):
        for x in range(w):
            if sp.a[y, x]:
                sp.rgb[y, x] = BLOOD[3 if y < h - 2 else 2]
    for x in range(2, w - 2, 2):
        ln = 2 + int(hsh(x, 5, 3) * 3)
        for k in range(ln):
            yy_ = h - stain - k
            if 0 <= yy_ and sp.a[yy_, x]:
                sp.rgb[yy_, x] = BLOOD[3 - (k > 0)]
    return sp


@prop('vesper', 'fangs', 'stand')
def vesper_fangs(r):
    r.bone('fx', 'root', (0, 0, 0))
    gum = Mat(BLOOD, mid=1, detail=lambda f, i, j, W, H: (.9 if f == 'top' and (i + j) % 3 == 0 else 0) + (.7 if f in ('front', 'right') and j == 0 else 0) - (.6 if (i * 2 + j) % 5 == 0 else 0), vgrad=.5)
    FH = 26
    f = fang_sprite(8, FH, lean=.78, stain=5)
    # lower jaw: a ridge of gum and two canines bending toward each other
    r.box('fx', -13, 0, -4, 26, 3, 8, gum)
    r.box('fx', -11, 3, -3, 22, 2, 6, gum)
    lo = r.bone('lower', 'fx', (0, 5, 0))
    r.motion(lo, 3.0, sway(1.5, 2, .25))
    r.slab(lo, f, -8, 5, 0, n=3, inset=1)
    r.slab(lo, flip_h(f), 8, 5, 0, n=3, inset=1)
    # upper jaw: a ridge of gum held in the air, its canines hanging between the lower ones
    up = r.bone('upper', 'fx', (0, 46, 0))
    r.motion(up, 3.0, sway(3.5, 0, 0))
    r.box(up, -13, 38, -4, 26, 3, 8, gum)
    r.box(up, -11, 36, -3, 22, 2, 6, gum)
    g = flip_v(f)
    r.slab(up, g, -4, 36 - FH, 0, n=3, inset=1)
    r.slab(up, flip_h(g), 4, 36 - FH, 0, n=3, inset=1)
    drip = Mat(BLOOD, mid=4, face={f_: 0 for f_ in FACE_LV}, glow=.7, bevel=False, detail=lambda f_, i, j, W, H: .8 if j == 0 else 0)
    for k, x in enumerate((-12, 12, 0)):
        b = r.bone(f'drip{k}', up, (x, 37, 3.5))
        r.motion(b, 2.0 + k * .4, sway(0, 0, 0), (0, 0, 0))
        r.box(b, x - .5, 30 - k * 2, 3.5, 1, 7 + k * 2, 1, drip)
    return r


# ---------------------------------------------------------------------------------------------------------------- coffin
VELVET = ramp('1a0408', '3a0a14', '641424', '921f34', 'bd3248')
STONE_V = ramp('0c0a10', '1e1a24', '342e3a', '4e4656', '6c6474')


def coffin_outline(w, h):
    """The hexagonal coffin face: narrow feet, broad shoulders, a narrower head."""
    sh = h * .62
    return [(w * .22, h), (0, sh), (w * .16, h * .3), (w * .3, 0), (w * .7, 0), (w * .84, h * .3), (w, sh), (w * .78, h)]


def coffin_lid(w, h):
    m = Mk(w, h).poly(coffin_outline(w, h)).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.zeros((h, w))
    adj[(yy % 5 == 0)] -= .4                                # plank seams
    sp.layer(m, WOOD_V, R=2, vgrad=-.5, bias=1.4, adj=adj, lo=.25, hi=.95, ol=INK[0])
    inner = m & erode(erode(m))
    ring = inner & ~erode(inner)
    sp.paint(list(zip(*np.nonzero(ring)[::-1])), GILT[2], 0)       # gilt trim
    cx = w // 2
    for y in range(int(h * .2), int(h * .56)): sp.paint([(cx, y), (cx - 1, y)], GILT[3], 0)
    for x in range(cx - 4, cx + 4): sp.paint([(x, int(h * .3))], GILT[3], 0)
    sp.paint([(cx - 1, int(h * .2)), (cx - 1, int(h * .2) + 1)], GILT[4], 0)
    return sp


def mist_cloud(n=22):
    """A flat, lumpy cloud of blood mist."""
    c = n / 2
    sp = Spr(n, n)
    blobs = [(c, c, 6.5), (c - 5.5, c + 2, 4.5), (c + 5.5, c - 1, 4.5), (c + 1, c - 5.5, 4), (c - 2, c + 5.5, 4)]
    m = np.zeros((n, n), bool)
    for (bx, by, br) in blobs:
        m |= disc_mask(n, n, bx, by, br)
    sp.layer(m, BLOOD, R=3, vgrad=-.4, bias=1.25, lo=.15, hi=.95, ol=BLOOD[1])
    sp.g[sp.a] = .25
    return sp


@prop('vesper', 'coffin', 'stand')
def vesper_coffin(r):
    r.bone('fx', 'root', (0, 0, 0))
    stone = Mat(STONE_V, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 4) * .7 + (.6 if j == 0 and f != 'top' else 0))
    r.box('fx', -10, 0, -8, 20, 2, 16, stone)
    r.box('fx', -9, 2, -7, 18, 1, 14, stone)
    wood = Mat(WOOD_V, mid=2, detail=lambda f, i, j, W, H: (.8 if f in ('top',) else 0) - (.6 if f in ('front', 'back', 'left', 'right') and j % 5 == 4 else 0) + (.7 if i == 0 and f == 'front' else 0), vgrad=.5)
    velvet = Mat(VELVET, mid=2, glow=.25, detail=lambda f, i, j, W, H: (.8 if (i + j) % 4 == 0 else 0) - (1.0 if abs(i - W / 2 + .5) < W * .22 and H * .12 < j < H * .85 else 0), vgrad=.3)

    def interior(f, i, j, W, H):
        return velvet(f, i, j, W, H) if f == 'front' else wood(f, i, j, W, H)
    # the body: three tiers make the coffin's hexagonal profile (feet, shoulders, head)
    r.box('fx', -5, 3, -4, 10, 12, 8, interior)
    r.box('fx', -7, 15, -4, 14, 9, 8, interior)
    r.box('fx', -5, 24, -4, 10, 8, 8, interior)
    # frame: wooden stiles around the open front
    for (x, up, w, h) in [(-6, 3, 1, 12), (5, 3, 1, 12), (-8, 15, 1, 9), (7, 15, 1, 9), (-6, 24, 1, 8), (5, 24, 1, 8)]:
        r.box('fx', x, up, -5, w, h, 2, wood)
    r.box('fx', -8, 32, -5, 16, 1, 9, wood)
    # the lid, hinged on the left stile and swung open
    hinge = r.bone('hinge', 'fx', (-8, 3, -5.5))
    r.motion(hinge, 3.4, sway(4, 1, 0), (0, 62, 0))
    lid = coffin_lid(16, 30)
    r.plate(hinge, lid, 0, 3, -5.5, 1)
    # shift the lid so its left edge sits on the hinge
    # mist pouring over the plinth and rising from the opening
    for k, (up, sc, dur) in enumerate([(2.2, 1.0, 9.0), (3.0, .8, 7.0)]):
        mb = r.bone(f'mist{k}', 'fx', (0, up, -9))
        r.motion(mb, dur, spin(1, 1, 1 if k == 0 else -1), (0, k * 70, 0))
        r.flatplate(mb, mist_cloud(22 if k == 0 else 18), 0, up, -9 if k == 0 else -3)
    return r


# ================================================================================================================ STRIGOI
ROT = ramp('0e0f06', '262a10', '48561e', '708830', '9ab848', 'd0ec88')
BRUISE = ramp('0c0812', '221430', '3e2458', '5e3a82', '845cae', 'b4a0d8')
BONE2 = ramp('221c12', '54482e', '8a7c54', 'b8aa7c', 'e0d4a4')
SINEW = ramp('180a0c', '3a1618', '642828', '8e4034', 'b8604c', 'e09478')
SCLERA = ramp('3a2a1c', '8a7050', 'c8b078', 'ecdca0', 'fff4c8')
GREYN = ramp('0e120c', '222a1a', '404e34', '687a52', '9aae80', 'ccdcaa')
BILE = (214, 238, 70)


def eye_front_painter(Wd=10):
    veins = set()
    side_veins = {}
    c = (Wd - 1) / 2
    for (x0, y0) in ((0, 1), (0, 4), (0, 7), (Wd - 1, 2), (Wd - 1, 5), (Wd - 1, 8), (3, 0), (6, 0), (4, Wd - 1), (7, Wd - 1)):
        tx = c + (x0 - c) * .42
        ty = c + (y0 - c) * .42
        veins.update(line_px(x0, y0, tx, ty))

    def paint(f, i, j, W, H):
        if f == 'front':
            dx, dy = i - (W - 1) / 2, j - (H - 1) / 2
            rr = math.hypot(dx, dy)
            if j < 2: return SINEW[1 if j == 0 else 2], 0.
            if j >= H - 2: return SINEW[1 if j == H - 1 else 2], 0.
            if abs(dx) <= .6 and abs(dy) <= 3.2:
                return (INK[0], 0.) if abs(dy) > .8 else ((20, 8, 8), 0.)
            if abs(dx + 1.6) < .6 and abs(dy + 1.6) < .6: return (255, 255, 230), 1.
            if rr <= 4.4:
                t = 1 if rr > 3.6 else (3 if rr > 2.2 else 4)
                return ROT[t], (.9 if t == 4 else (.4 if t == 3 else 0.))
            if (i, j) in veins: return SINEW[3], 0.
            return SCLERA[3 - (rr > 4.8) - (1 if i == W - 1 or i == 0 else 0)], 0.
        base = 3 - (1 if f in ('right', 'back') else 0) - (1 if f == 'bottom' else 0) + (1 if f == 'top' else 0)
        key = (f, W, H)
        if key not in side_veins:
            vs = set()
            for n in range(4):
                x0 = int(hsh(n, W, ord(f[0])) * W)
                y0 = 0 if n % 2 else H - 1
                vs.update(line_px(x0, y0, W / 2 + (hsh(n, 3, 5) - .5) * W * .6, H / 2 + (hsh(n, 7, 2) - .5) * H * .4))
            side_veins[key] = vs
        if (i, j) in side_veins[key]: return SINEW[3], 0.
        return SCLERA[max(1, base)], 0.
    return paint


@prop('strigoi', 'eye', 'stand')
def strigoi_eye(r):
    r.bone('fx', 'root', (0, 0, 0))
    soil(r, 'fx', ramp('0a0a06', '1c1c0e', '363618', '545a24'), rad=8, h=2, seed=2)
    # bile glow in cracks around the mound
    crack = Spr(22, 22)
    for k in range(7):
        a = k * TAU / 7 + .4
        pts = [(11 + math.cos(a) * 4, 11 + math.sin(a) * 4), (11 + math.cos(a + .12) * 8, 11 + math.sin(a + .12) * 8), (11 + math.cos(a - .08) * 10.4, 11 + math.sin(a - .08) * 10.4)]
        line_on(crack, pts, BILE, 1., only=False)
    r.flatplate('fx', crack, 0, 2.2, 0)
    # the stalk: a sinew rope in a curve, its veins in bruise purple
    stalk = Mat(SINEW, mid=2, detail=lambda f, i, j, W, H: (-.9 if (i + j) % 4 == 0 else 0) + (.9 if f == 'front' and i == 0 else 0) + (blot(i, j, 2, 8) * .5), vgrad=.4)
    segs = [(5, 5), (5, 5), (4, 5), (4, 5), (4, 4)]
    names = chain(r, 'fx', 'stalk', (0, 3, 0), 0, segs, [10, -14, 14, -12, 6], stalk, anim=lambda k, n: (4.0, sway(3 + k, 0, k * .12)))
    top = names[-1]
    cy = 3 + sum(h for _, h in segs) + 6
    # a collar of ruffled flesh, then the eyeball in three crossed blocks (chamfered corners)
    r.box(top, -4, cy - 8, -4, 8, 3, 8, Mat(SINEW, mid=3, detail=lambda f, i, j, W, H: .5 if (i + j) % 2 else -.3))
    gaze = r.bone('gaze', top, (0, cy, 0))
    r.motion(gaze, 5.0, combo(sway(7, 1, 0), sway(4, 0, .3)))
    S = 16
    m = disc_mask(S, S, S / 2, S / 2, S / 2 - .15)
    sp = Spr(S, S)
    sp.layer(m, SCLERA, R=5, vgrad=-.5, bias=1.5, lo=.15, hi=.9, ol=SINEW[2])
    for k in range(9):                                        # veins creeping in from the rim
        a = k * TAU / 9 + .3
        line_on(sp, [(S / 2 + math.cos(a) * 7.6, S / 2 + math.sin(a) * 7.6), (S / 2 + math.cos(a + .25) * 6.2, S / 2 + math.sin(a + .25) * 6.2),
                     (S / 2 + math.cos(a + .1) * 5.4, S / 2 + math.sin(a + .1) * 5.4)], SINEW[3])
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx + .5 - S / 2, yy + .5 - S / 2)
    for y in range(S):
        for x in range(S):
            d = rr[y, x]
            if d <= 4.9:
                t = 1 if d > 4.1 else (3 if d > 2.8 else 4)
                sp.rgb[y, x], sp.g[y, x] = ROT[t], (.9 if t == 4 else (.4 if t == 3 else 0.))
    for y in range(S):
        for x in range(S):
            if abs(x + .5 - S / 2) <= .9 and abs(y + .5 - S / 2) <= 3.6:
                sp.rgb[y, x], sp.g[y, x] = INK[0], 0.
    sp.paint([(S // 2 - 3, S // 2 - 3), (S // 2 - 3, S // 2 - 2), (S // 2 - 2, S // 2 - 3)], (255, 255, 235), 1.)
    r.slab(gaze, sp, 0, cy - 8, 0, n=5, inset=3)
    # two tendrils curl from the back of the eye
    ten = Mat(SINEW, mid=2, detail=lambda f, i, j, W, H: (-.8 if (i + j) % 3 == 0 else 0), vgrad=.3)
    for k, (yaw, bends) in enumerate(((60, [20, 18, 16]), (-70, [22, 16, 18]))):
        chain(r, gaze, f'ten{k}', (0, cy - 2, 4), yaw, [(2, 4), (2, 4), (1, 3)], bends, ten, anim=lambda kk, n, k=k: (2.5 + k * .5, sway(14, 0, kk * .15)))
    return r


@prop('strigoi', 'talon', 'stand')
def strigoi_talon(r):
    r.bone('fx', 'root', (0, 0, 0))
    earth = Mat(ramp('0c0a08', '1e1a12', '38301e', '58492a'), mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 3) * .8 + (.5 if j == 0 else 0))
    for k, (x, z, w, d, h, tilt) in enumerate([(-9, -7, 7, 6, 4, (10, 12)), (3, -9, 7, 7, 3, (-12, -8)), (5, 2, 7, 6, 5, (8, -14)), (-11, 2, 6, 7, 3, (-10, 10)), (-3, 6, 7, 5, 3, (12, 4))]):
        b = r.bone(f'slab{k}', 'fx', (x + w / 2, 0, z + d / 2))
        r.motion(b, base=(tilt[0], k * 53, tilt[1]))
        r.box(b, x, 0, z, w, h, d, earth)
    r.box('fx', -6, 0, -6, 12, 2, 12, earth)
    # bile cracks glowing between the slabs
    crack = Spr(30, 30)
    for k in range(8):
        a = k * TAU / 8 + .2
        line_on(crack, [(15 + math.cos(a) * 5, 15 + math.sin(a) * 5), (15 + math.cos(a + .1) * 10, 15 + math.sin(a + .1) * 10), (15 + math.cos(a - .05) * 14, 15 + math.sin(a - .05) * 14)], BILE, 1., only=False)
    r.flatplate('fx', crack, 0, .2, 0)

    def mat(n):
        def f(k):
            tipish = k >= n - 3
            def detail(face, i, j, W, H):
                d = 0
                if face in ('front', 'left') and i == 0: d += 1.1
                if face in ('right', 'back') and i == W - 1: d -= .6
                if tipish and face not in ('top', 'bottom'): return (BONE2[3 if (face in ('front', 'left') and i == 0) else 2], 0.)
                if face == 'front' and W >= 3 and i == W // 2 and j % 3 == 1: d += .9
                return d
            return Mat(BRUISE, mid=2, detail=detail, vgrad=.5)
        return f
    claws = [(0, [(7, 7), (6, 6), (5, 6), (4, 5), (3, 4), (2, 3), (1, 3)], [3, 5, 8, 11, 15, 20, 26], (0, 0), 3.4),
             (130, [(6, 6), (5, 5), (4, 5), (3, 4), (2, 3), (1, 3)], [4, 7, 10, 14, 19, 24], (0, 12), 3.0),
             (250, [(5, 5), (4, 4), (3, 4), (2, 3), (1, 3)], [4, 8, 12, 17, 23], (0, -14), 2.6)]
    for k, (yaw, segs, bends, tilt, dur) in enumerate(claws):
        chain(r, 'fx', f'claw{k}', (k * 2 - 2, 2, 0), yaw, segs, bends, mat(len(segs)), tilt=tilt, anim=lambda kk, n, dur=dur: (dur, sway(2 + kk * .5, 0, kk * .1)))
    return r


@prop('strigoi', 'tendril', 'stand')
def strigoi_tendril(r):
    r.bone('fx', 'root', (0, 0, 0))
    soil(r, 'fx', ramp('0a0a06', '1c1c0e', '363618', '545a24'), rad=7, h=2, seed=6)
    skin = Mat(GREYN, mid=2, detail=lambda f, i, j, W, H: (-.9 if (i + j * 2) % 5 == 0 else 0) + (.9 if f == 'front' and i == 0 else 0) + blot(i, j, 2, 4) * .4, vgrad=.5)
    segs = [(5, 5), (5, 5), (4, 5), (4, 5), (4, 5), (3, 5), (3, 5), (2, 4)]
    bends = [8, -14, 16, -16, 16, -14, 12, -6]
    names = chain(r, 'fx', 'whip', (0, 2, 0), 0, segs, bends, skin, anim=lambda k, n: (2.6, sway(5 + k * 1.2, 0, k * .09)))
    # barbs: hooked bone-and-sinew thorns down both sides
    bar = Mk(6, 5).poly([(0, 5), (0, 1), (5.5, 4.2), (3, 3.5)]).mask()
    bs = sprite(bar, BONE2, flat=True, bias=2.6, ol=BONE2[0])
    up = 2
    for k, (w, h) in enumerate(segs):
        if k in (1, 2, 4, 5):
            for sd in (-1, 1):
                tb = r.bone(f'barb{k}{sd}', names[k], (sd * w / 2, up + 2, 0))
                r.motion(tb, base=(0, 0, 0))
                r.plate(tb, bs if sd > 0 else flip_h(bs), sd * (w / 2 + 3), up + 1, 0, 1)
        up += h
    top = names[-1]
    tipy = 2 + sum(h for _, h in segs)
    # the spade tip: a flat leaf of bile-lit flesh
    m = Mk(11, 13).poly([(5.5, 13), (3, 10), (0, 6), (4, 0), (5.5, 1.5), (7, 0), (11, 6), (8, 10)]).mask()
    sp = Spr(11, 13)
    sp.layer(m, SINEW, R=3, vgrad=-.7, bias=1.6, lo=.25, hi=.95, ol=SINEW[0])
    for y in range(3, 12): sp.paint([(5, y)], BILE if y > 6 else ROT[4], .9)
    line_on(sp, [(5, 9), (2, 6)], ROT[4], .6)
    line_on(sp, [(5, 9), (8, 6)], ROT[4], .6)
    sb = r.bone('spade', top, (0, tipy - 2, 0))
    r.motion(sb, 2.6, sway(10, 2, .1), (0, 0, 0))
    r.plate(sb, sp, 0, tipy - 2, 0, 1)
    r.plate(sb, sp, 0, tipy - 2, 0, 1)
    return r


@prop('strigoi', 'plague_bat', 'fly')
def strigoi_plague_bat(r):
    r.bone('fx', 'root', (0, 0, 0))
    skin = Mat(BRUISE, mid=2, detail=lambda f, i, j, W, H: (-.7 if (i + j) % 4 == 0 else 0) + blot(i, j, 2, 9) * .4, vgrad=.4)
    head = Mat(BRUISE, mid=3, detail=lambda f, i, j, W, H: ((BILE, 1.) if f == 'front' and j == 1 and i in (0, W - 1) else ((ROT[5], 1.) if f == 'front' and j == H - 1 and 0 < i < W - 1 else 0)), vgrad=.3)
    body = r.bone('body', 'fx', (0, 6, 0))
    r.motion(body, .6, sway(4, 0, 0))
    r.box(body, -2.5, 4, -3, 5, 5, 10, skin)
    r.box(body, -2.5, 4.5, -7.5, 5, 5, 5, head)
    r.box(body, -2.5, 9.5, -6.8, 1, 3, 1, skin)
    r.box(body, 1.5, 9.5, -6.8, 1, 3, 1, skin)
    r.box(body, -.5, 5, 7, 1, 1, 5, skin)
    # fangs
    fang = Mat(IVORY, mid=3, face={f: 0 for f in FACE_LV})
    r.box(body, -1.5, 3, -7.2, 1, 2, 1, fang)
    r.box(body, .5, 3, -7.2, 1, 2, 1, fang)
    # the wings: torn membranes with holes and a ragged trailing edge, flapping about the body's long axis
    W, H = 19, 13
    m = bat_wing_mask(W, H)
    for (cx, cy, rad) in ((W * .55, H * .5, 1.7), (W * .78, H * .3, 1.2), (W * .35, H * .62, 1.1)):
        m &= ~disc_mask(W, H, cx, cy, rad)
    for (x0, y0, x1, y1) in ((W - 3, H * .45, W - 1, H * .5), (W * .66, H * .75, W * .7, H * .9)):
        m &= ~Mk(W, H).poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).mask()
    sp = Spr(W, H)
    sp.layer(m, BRUISE, R=2, vgrad=-.6, bias=1.5, lo=.2, hi=.95, ol=BRUISE[0])
    for (tx, ty) in ((W - 1, 0), (W * .8, H * .76), (W * .52, H * .92)):
        line_on(sp, [(W * .34, 1), (tx, ty)], BRUISE[1])
    sp.paint([(x, 0) for x in range(2, W - 1)], ROT[3], .45)
    flat = flip_v(sp)
    for side in (-1, 1):
        f_ = flat if side > 0 else flip_h(flat)
        wb = r.bone(f'wing{side}', body, (side * 2.5, 9, 0))
        r.motion(wb, .6, sway(34, 2, 0), (0, 0, side * 6))
        r.flatplate(wb, f_, side * (2.5 + W / 2), 8.5, 1.5)
    return r


SPORE = ramp('181a10', '363c22', '5a6636', '84965a', 'b0c282', 'd8e6ae')


def blob(r, bone, cx, up, cz, s, mat):
    """A rounded puff: three crossed boxes and a turned fourth, so the silhouette is an octagon from every side."""
    r.box(bone, cx - s / 2, up, cz - (s - 2) / 2, s, s - 2, s - 2, mat)
    r.box(bone, cx - (s - 2) / 2, up - 1, cz - (s - 2) / 2, s - 2, s, s - 2, mat)
    r.box(bone, cx - (s - 2) / 2, up, cz - s / 2, s - 2, s - 2, s, mat)
    t = r.bone(f'{bone}_t{cx:.0f}{up:.0f}{cz:.0f}', bone, (cx, up + s / 2, cz))
    r.motion(t, base=(0, 45, 0))
    r.box(t, cx - (s - 1) / 2, up + .5, cz - (s - 1) / 2, s - 1, s - 3, s - 1, mat)


@prop('strigoi', 'spore_cloud', 'stand')
def strigoi_spore_cloud(r):
    r.bone('fx', 'root', (0, 0, 0))

    def puff(seed, lo):
        def detail(f, i, j, W, H):
            b = blot(i, j, 3, seed)
            if hsh(i // 2, j // 2, seed + 3) > .93: return (BILE, 1.)
            if hsh(i // 3, j // 3, seed + 7) > .9: return -1.3
            return b * .6
        return Mat(SPORE, mid=lo, detail=detail, vgrad=-.9)
    spec = [  # x, up, z, size, tone, seed
        (-5, 5, -3, 12, 3, 1), (5, 5, 3, 12, 3, 2), (0, 4, -6, 10, 2, 3), (-2, 5, 6, 10, 3, 4),
        (-1, 12, 0, 12, 4, 5), (6, 11, -3, 9, 4, 6), (-7, 11, 2, 9, 4, 7), (1, 19, 1, 9, 4, 8)]
    for k, (x, up, z, sz, tone, seed) in enumerate(spec):
        b = r.bone(f'puff{k}', 'fx', (x, up + sz / 2, z))
        r.motion(b, 5.0 + k * .7, combo(sway(4, 0, k * .17), sway(4, 2, k * .31)))
        blob(r, b, x, up, z, sz, puff(seed, tone))
    mote = Mat(ROT, mid=5, face={f: 0 for f in FACE_LV}, glow=.9, bevel=False, detail=lambda f, i, j, W, H: (BILE, 1.) if (i + j) % 2 == 0 else (ROT[4], .8))
    for k, (rad, up, dur, sz) in enumerate([(12, 10, 6.0, 2), (13, 18, 8.0, 2), (11, 26, 7.0, 1), (12, 4, 9.0, 1), (10, 22, 10.0, 2), (14, 14, 5.0, 1), (9, 28, 6.5, 1), (13, 8, 7.5, 2)]):
        orb = r.bone(f'mote{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, combo(spin(1, 1, 1 if k % 2 else -1), sway(8, 0, k * .2)), (0, k * 60, 0))
        sub = r.bone(f'moteb{k}', orb, (rad, up, 0))
        r.motion(sub, 3.0 + k * .5, combo(sway(40, 2, k * .13), sway(40, 0, k * .29)))
        r.box(sub, rad - sz / 2, up - sz / 2, -sz / 2, sz, sz, sz, mote)
    return r


@prop('strigoi', 'maw', 'ground')
def strigoi_maw(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = N / 2
    yy, xx = np.mgrid[0:N, 0:N]
    rr = np.hypot(xx + .5 - c, yy + .5 - c)
    ang = np.arctan2(yy + .5 - c, xx + .5 - c)
    wob = np.array([[1.3 * math.sin(a * 5 + 1) + 1.1 * math.sin(a * 9) for a in row] for row in ang])
    outer = 23.3 + wob * .6
    mask = rr <= outer
    sp = Spr(N, N)
    soilp = ramp('0c0a06', '1e1a0e', '363016', '544a24', '6e6034')
    for y in range(N):
        for x in range(N):
            if not mask[y, x]: continue
            d = rr[y, x]
            a = ang[y, x]
            if d > 17.5:                                   # torn earth lips
                t = 2 + (1 if blot(x, y, 3, 5) > .3 else 0) - (1 if d > 21.5 else 0)
                sp.rgb[y, x] = soilp[max(0, min(4, t))]
            elif d > 13.2:                                 # gum ring
                t = 2 + (1 if d < 15.2 else 0) + (1 if blot(x, y, 2, 2) > .5 else 0)
                sp.rgb[y, x] = SINEW[min(5, t)]
            elif d > 5.2:                                  # throat: dark rings with a bile glow growing toward the centre
                ring = int(d + a * .9) % 3
                sp.rgb[y, x] = (ROT[1], BRUISE[1], ROT[0])[ring] if d > 9 else (ROT[2], ROT[1], BRUISE[1])[ring]
                if d < 9 and ring == 0: sp.g[y, x] = .5
            else:
                sp.rgb[y, x] = BILE if d < 3 else ROT[4]
                sp.g[y, x] = 1.
            sp.a[y, x] = True
    edge = sp.a & ~erode(sp.a)
    for y, x in zip(*np.nonzero(edge)): sp.rgb[y, x] = soilp[0]
    r.flatplate('fx', sp, 0, 0, 0)
    # two rows of teeth around the mouth, leaning in, snapping a little
    tooth = lambda k: Mat(BONE2, mid=3, detail=lambda f, i, j, W, H: (.9 if f in ('front', 'left') and i == 0 else 0) - (.7 if f in ('back', 'right') and i == W - 1 else 0) + (-1.0 if j >= H - 1 else 0), vgrad=.6)
    for row, (n, rad, segs, lean) in enumerate([(12, 15.5, [(4, 5), (3, 4), (2, 3), (1, 2)], 11), (9, 11.4, [(3, 4), (2, 3), (1, 2)], 14)]):
        for k in range(n):
            a = (k + row * .5) * 360 / n
            x, z = math.cos(math.radians(a)) * rad, math.sin(math.radians(a)) * rad
            chain(r, 'fx', f'tooth{row}_{k}', (x, 1, z), -(a + 90) + 180, segs, [-lean] + [-lean * .5] * (len(segs) - 1), tooth,
                  anim=lambda kk, nn, k=k: (2.4 + (k % 3) * .3, sway(5 + kk * 2, 0, k * .08)))
    return r


# ================================================================================================================ LILIN
VIO = ramp('0a0618', '1e1042', '44288a', '7248d0', 'aa88f8', 'e8dcff')
MAG = ramp('180414', '480e3a', '861a68', 'c63a94', 'f07ac0', 'ffc8ea')
GLASS = ramp('120a28', '2a1a5a', '503aa0', '7e62d8', 'b49cfa', 'f0e6ff')


@prop('lilin', 'hex_glyph', 'ground')
def lilin_hex_glyph(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = N / 2
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx + .5 - c, yy + .5 - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    sp = Spr(N, N)
    cres = np.zeros((N, N), bool)
    for k in range(3):                       # three crescents in the band, opening toward the centre
        a = k * TAU / 3 + math.pi / 2
        cx_, cy_ = c + math.cos(a) * 19.8, c + math.sin(a) * 19.8
        cres |= disc_mask(N, N, cx_, cy_, 3.3) & ~disc_mask(N, N, cx_ + math.cos(a) * 1.9 * -1 + math.cos(a) * 2.6, cy_ + math.sin(a) * 1.9 * -1 + math.sin(a) * 2.6, 2.7)
    for y in range(N):
        for x in range(N):
            d = rr[y, x]
            if d > 23.2: continue
            if d >= 21.2:
                sp.rgb[y, x], sp.g[y, x] = VIO[5 if d < 22.2 else 4], 1.
            elif d >= 18.4:
                tick = int(((ang[y, x] + math.pi) / TAU) * 48 + .5) % 2
                sp.rgb[y, x] = VIO[1]
                if tick == 0 and d > 19.6: sp.rgb[y, x], sp.g[y, x] = VIO[3], .5
                if cres[y, x]: sp.rgb[y, x], sp.g[y, x] = MAG[4], 1.
            elif d >= 17.4:
                sp.rgb[y, x], sp.g[y, x] = VIO[4], .9
            else:
                continue
            sp.a[y, x] = True
    edge = sp.a & ~erode(sp.a)
    for y, x in zip(*np.nonzero(edge)):
        if rr[y, x] < 20: sp.rgb[y, x] = VIO[2]
    r.flatplate('fx', sp, 0, 0, 0)
    # the inner seal turns the other way: ring, inverted triangle, an eye dot at each corner
    M = 38
    cm = M / 2
    ir = Spr(M, M)
    pts = [(cm + math.cos(math.radians(90 + 120 * k)) * 15.2, cm + math.sin(math.radians(90 + 120 * k)) * 15.2) for k in range(3)]
    for (p0, p1) in zip(pts, pts[1:] + pts[:1]):
        line_on(ir, [p0, p1], MAG[4], 1., only=False)
        line_on(ir, [(p0[0] + .0, p0[1] + 1), (p1[0], p1[1] + 1)], MAG[3], 1., only=False)
    for y in range(M):
        for x in range(M):
            d = math.hypot(x + .5 - cm, y + .5 - cm)
            if 16.0 <= d <= 17.2: ir.rgb[y, x], ir.a[y, x], ir.g[y, x] = VIO[4], True, 1.
            if d <= 3.0 and d >= 1.8: ir.rgb[y, x], ir.a[y, x], ir.g[y, x] = VIO[5], True, 1.
            if d < 1.3: ir.rgb[y, x], ir.a[y, x], ir.g[y, x] = MAG[5], True, 1.
    for (px_, py_) in pts:
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                if abs(ddx) + abs(ddy) <= 1: ir.paint_any([(int(px_ + ddx), int(py_ + ddy))], VIO[5], 1.)
    for k in range(6):                       # rune ticks on the ring
        a = math.radians(k * 60 + 30)
        line_on(ir, [(cm + math.cos(a) * 13.4, cm + math.sin(a) * 13.4), (cm + math.cos(a) * 15.6, cm + math.sin(a) * 15.6)], VIO[3], .8, only=False)
    sb = r.bone('seal', 'fx', (0, 1, 0))
    r.motion(sb, 12.0, spin(1, 1, -1))
    r.flatplate(sb, ir, 0, 1, 0)
    return r


def triangle_brand(w=30, h=28):
    m = Mk(w, h).poly([(0, 1), (w, 1), (w / 2, h)]).mask()
    sp = Spr(w, h)
    inner = erode(erode(m))
    sp.layer(m, GLASS, R=3, vgrad=-.5, bias=1.3, lo=.2, hi=.95, ol=VIO[0])
    ring = m & ~erode(m) 
    inn = erode(m, 2) & ~erode(m, 3)
    sp.paint(list(zip(*np.nonzero(inn)[::-1])), VIO[4], .7)
    deep = erode(m, 3)
    for y, x in zip(*np.nonzero(deep)):
        sp.rgb[y, x] = VIO[1 if (x + y) % 5 else 2]
    # the closed eye: an almond lid, a lash fringe, a magenta tear
    cx = w / 2 - .5
    ey = h * .38
    line_on(sp, [(cx - 5, ey), (cx - 3, ey - 1.5), (cx - 1, ey - 2), (cx + 1, ey - 2), (cx + 3, ey - 1.5), (cx + 5, ey)], MAG[4], 1., only=False)
    line_on(sp, [(cx - 5, ey), (cx - 3, ey + 1), (cx, ey + 1.6), (cx + 3, ey + 1), (cx + 5, ey)], MAG[3], .9, only=False)
    for k in range(-3, 4):
        sp.paint_any([(int(cx + k * 1.4), int(ey + 2.4 + (abs(k) < 2)))], MAG[2], .6)
    sp.paint_any([(int(cx), int(ey - 4)), (int(cx), int(ey - 5))], MAG[5], 1.)
    return sp


@prop('lilin', 'hex_brand', 'stand')
def lilin_hex_brand(r):
    r.bone('fx', 'root', (0, 0, 0))
    sp = triangle_brand()
    cen = r.bone('brand', 'fx', (0, 20, 0))
    r.motion(cen, 5.0, combo(sway(5, 0, 0), sway(8, 2, .3)))
    for k, yaw in enumerate((0, 90)):
        g = r.bone(f'tri{k}', cen, (0, 20, 0))
        r.motion(g, 14.0, spin(1, 1, 1), (0, yaw, 0))
        r.slab(g, sp, 0, 20 - sp.h / 2, 0, n=3, inset=1)
    dot = Mat(MAG, mid=4, face={f: 0 for f in FACE_LV}, glow=1., bevel=False, detail=lambda f, i, j, W, H: (MAG[5], 1.) if 0 < i < W - 1 and 0 < j < H - 1 else (MAG[4], 1.))
    for k, (rad, up, dur, tilt) in enumerate([(12, 18, 3.0, 0), (13, 20, 4.2, 60), (11, 16, 5.0, -50)]):
        orb = r.bone(f'orb{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, spin(1, 1, 1 if k != 1 else -1), (tilt, k * 120, 0))
        d = r.bone(f'orbd{k}', orb, (rad, up, 0))
        r.box(d, rad - 1.5, up - 1.5, -1.5, 3, 3, 3, dot)
    return r


@prop('lilin', 'blood_drop', 'fly')
def lilin_blood_drop(r):
    r.bone('fx', 'root', (0, 0, 0))
    L, H = 30, 12
    cy = H / 2
    side = Mk(L, H).ellipse(7.2, cy, 6.4, 5.6).poly([(7, 0), (L - 12, 1.8), (L, cy), (L - 12, H - 1.8), (7, H)]).mask()
    sp = Spr(L, H)
    sp.layer(side, MAG, R=5, vgrad=-.5, bias=1.6, lo=.15, hi=.9, ol=MAG[0])
    for (x, y) in ((4, 2), (5, 2), (3, 3), (4, 3), (6, 1)): sp.paint([(x, y)], MAG[5], .9)
    for x in range(9, L - 6): sp.paint([(x, int(cy))], MAG[4], .9)
    for y in range(int(cy) - 2, int(cy) + 3):
        for x in range(4, 10):
            if sp.a[y, x]: sp.g[y, x] = .55
    sp.paint([(L - 1, int(cy))], (255, 236, 244), 1.)
    TW = 12
    top = Mk(TW, L).ellipse(cy, L - 7.2, 5.6, 6.4).poly([(0 + 0, L - 7), (1.8, 12), (cy, 0), (TW - 1.8, 12), (TW, L - 7)]).mask()
    tp = Spr(TW, L)
    tp.layer(top, MAG, R=5, bias=1.6, lo=.15, hi=.9, ol=MAG[0])
    tp = flip_v(tp)
    tp.paint([(5, 1), (6, 1), (5, 2)], (255, 236, 244), 1.)
    tp = flip_v(tp)
    # NB the top sprite was drawn with the bulb at the bottom: rows run +z (row 0) to -z (tip), so the tip row must be last
    tp = flip_v(tp)
    tipb = r.bone('tipb', 'fx', (0, 6, 0))
    r.motion(tipb, base=(0, 90, 0))
    r.plate(tipb, sp, 0, 6 - H / 2, 0, 1)
    r.flatplate('fx', tp, 0, 6 - .5, 0)
    # two ribbons of blood trailing from the bulb, rippling
    rib = Spr(3, 16)
    for y in range(16):
        w_ = 2 if 2 < y < 12 else 1
        for x in range(w_):
            rib.rgb[y, x], rib.a[y, x], rib.g[y, x] = MAG[3 + (y % 5 == 0)], True, .6
    for k, sd in enumerate((-1, 1)):
        rb = r.bone(f'rib{k}', 'fx', (sd * 1.5, 6, 15))
        r.motion(rb, .8 + k * .12, sway(18, 1, k * .3), (0, sd * 8, 0))
        r.flatplate(rb, rib, sd * 1.5, 6, 15 + 8)
    return r


@prop('lilin', 'marionette', 'stand')
def lilin_marionette(r):
    r.bone('fx', 'root', (0, 0, 0))
    wood = Mat(INK, mid=2, detail=lambda f, i, j, W, H: ((VIO[3], .6) if (i + j) % 6 == 0 and W * H > 6 else (.5 if i == 0 else 0)), vgrad=.4)
    bar = r.bone('bar', 'fx', (0, 38, 0))
    r.motion(bar, 4.0, combo(sway(7, 2, 0), sway(5, 0, .3)))
    r.box(bar, -10, 37, -1, 20, 2, 2, wood)
    r.box(bar, -1, 37, -6, 2, 2, 12, wood)
    gem = Mat(MAG, mid=4, glow=1., face={f: 0 for f in FACE_LV}, bevel=False, detail=lambda f, i, j, W, H: (MAG[5], 1.) if (i + j) % 2 else (MAG[4], 1.))
    r.box(bar, -2, 38.5, -2, 4, 3, 4, gem)
    # the handle ring above the bar
    for (x, up, w, h) in ((-3, 41, 1, 5), (2, 41, 1, 5)):
        r.box(bar, x, up, -.5, w, h, 1, wood)
    r.box(bar, -3, 45, -.5, 6, 1, 1, wood)
    string = Mat(MAG, mid=4, glow=.9, face={f: 0 for f in FACE_LV}, bevel=False, detail=lambda f, i, j, W, H: (MAG[4], 1.) if j % 7 else (MAG[5], 1.))
    hook = Mk(4, 5).poly([(1.5, 0), (2.5, 0), (2.5, 3), (4, 4.6), (1, 5), (0, 3.4), (1.5, 3)]).mask()
    hs = sprite(hook, VIO, flat=True, bias=3.0, ol=VIO[0])
    for k, (x, z, ln) in enumerate([(-9, 0, 26), (-4.5, 0, 18), (0, 5.5, 29), (4.5, 0, 22), (9, 0, 31), (0, -5.5, 14)]):
        sb = r.bone(f'str{k}', bar, (x, 37, z))
        r.motion(sb, 2.6 + k * .3, sway(4, 2 if abs(x) > 1 else 0, k * .17))
        r.box(sb, x - .5, 37 - ln, z - .5, 1, ln, 1, string)
        r.plate(sb, hs, x, 37 - ln - 4, z, 1)
    # a thin shadow-ring of ink on the ground below, where the puppet would stand
    ring = Spr(20, 20)
    for y in range(20):
        for x in range(20):
            d = math.hypot(x + .5 - 10, y + .5 - 10)
            if 7.4 <= d <= 9.4: ring.rgb[y, x], ring.a[y, x], ring.g[y, x] = (VIO[3] if d < 8.6 else VIO[2]), True, .7
    r.flatplate('fx', ring, 0, .2, 0)
    return r


@prop('lilin', 'boil_orb', 'stand')
def lilin_boil_orb(r):
    r.bone('fx', 'root', (0, 0, 0))
    legm = lambda k: Mat(INK, mid=2, detail=lambda f, i, j, W, H: (VIO[3], .6) if f == 'front' and j == 0 else ((.8 if f in ('front', 'left') and i == 0 else 0)), vgrad=.4)
    for k in range(3):
        a = k * 120 + 30
        x, z = math.cos(math.radians(a)) * 8, math.sin(math.radians(a)) * 8
        chain(r, 'fx', f'leg{k}', (x, 0, z), -(a + 90) + 180, [(4, 6), (3, 6), (3, 5), (2, 5), (2, 4)], [-6, -12, -18, -22, -26], legm, plane='x',
              anim=lambda kk, n, k=k: (3.0, sway(1.2, 0, k * .2)))
    orb = r.bone('orb', 'fx', (0, 22, 0))
    r.motion(orb, 4.0, combo(sway(3, 0, 0), sway(3, 2, .4)))

    def boil(f, i, j, W, H):
        cell = hsh(i // 4, j // 4, 4)
        if cell > .93: return (MAG[4], .9)
        if cell > .8: return 1.
        if cell < .2: return -1.
        return blot(i, j, 4, 5) * .4
    mat = Mat(MAG, mid=2, detail=boil, vgrad=-.8, glow=.1)
    blob(r, orb, 0, 14, 0, 15, mat)
    # a violet steam crown and bubbles breaking the surface
    steam = Mat(VIO, mid=3, face={f: 0 for f in FACE_LV}, glow=.35, bevel=False, detail=lambda f, i, j, W, H: -.5 + .7 * (1 - j / max(1, H - 1)))
    for k, (x, z, h, dur) in enumerate([(-3, -2, 6, 2.6), (3, 1, 8, 3.2), (0, -3, 5, 2.2), (-2, 3, 7, 3.0)]):
        b = r.bone(f'steam{k}', 'fx', (x, 30, z))
        r.motion(b, dur, sway(9, 2, k * .25))
        r.box(b, x - 1, 30, z - 1, 2, h, 2, steam)
    bub = Mat(MAG, mid=4, face={f: 0 for f in FACE_LV}, glow=1., bevel=False, detail=lambda f, i, j, W, H: (MAG[5], 1.))
    for k, (x, up, z, dur) in enumerate([(5, 24, 4, 1.6), (-6, 20, 2, 2.0), (2, 29, -5, 1.8)]):
        b = r.bone(f'bub{k}', orb, (x, up, z))
        r.motion(b, dur, sway(30, 0, k * .3))
        r.box(b, x - 1, up - 1, z - 1, 2, 2, 2, bub)
    return r


@prop('lilin', 'eclipse', 'stand')
def lilin_eclipse(r):
    r.bone('fx', 'root', (0, 0, 0))
    S = 24
    c = S / 2
    disc = disc_mask(S, S, c, c, 11.2)
    shade = disc & ~disc_mask(S, S, c + 3.6, c + 3.2, 10.2)          # the lit rim, upper left
    sp = Spr(S, S)
    sp.layer(disc, INK, R=5, vgrad=-.3, bias=.8, lo=.2, hi=.8, ol=INK[0])
    for y, x in zip(*np.nonzero(shade)):
        sp.rgb[y, x], sp.g[y, x] = VIO[4 if (x + y) % 4 else 5], .9
    for (cx_, cy_, rd) in ((14, 14, 2.0), (8, 12, 1.5), (14, 8, 1.2), (11, 17, 1.4)):
        for y, x in zip(*np.nonzero(disc_mask(S, S, cx_, cy_, rd) & disc & ~shade)): sp.rgb[y, x] = INK[3]
    # corona: ten broad, curling flame tongues, long violet ones alternating with short magenta
    CS = 46
    cc = CS / 2
    co = Spr(CS, CS)
    yy2, xx2 = np.mgrid[0:CS, 0:CS]
    long_, short_ = np.zeros((CS, CS), bool), np.zeros((CS, CS), bool)
    for k in range(10):
        a0 = TAU * k / 10
        Lr = 22.4 if k % 2 == 0 else 17.6
        for t in np.linspace(10.6, Lr, 60):
            a = a0 + (t - 10.6) * .05 * (1 if k % 2 == 0 else -1)
            wid = (1 - (t - 10.6) / (Lr - 10.6)) ** .8 * 2.6 + .5
            m = np.hypot(xx2 + .5 - (cc + math.cos(a) * t), yy2 + .5 - (cc + math.sin(a) * t)) < wid
            if k % 2 == 0: long_ |= m
            else: short_ |= m
    co.layer(short_, MAG, R=2, vgrad=-.5, bias=1.8, lo=.2, hi=.9, ol=MAG[0], glow=short_)
    co.layer(long_, VIO, R=2, vgrad=-.5, bias=1.8, lo=.2, hi=.95, ol=VIO[0], glow=long_)
    for k in range(2):
        g = r.bone(f'e{k}', 'fx', (0, 24, 0))
        r.motion(g, base=(0, 90 * k, 0))
        cr = r.bone(f'corona{k}', g, (0, 24, 0))
        r.motion(cr, 12.0, spin(2, 1, 1 if k == 0 else -1))
        r.plate(cr, co, 0, 24 - CS / 2, 0, 1)
        r.plate(g, sp, 0, 24 - S / 2, 0, 2)
    return r


@prop('lilin', 'ward_rune', 'stand')
def lilin_ward_rune(r):
    r.bone('fx', 'root', (0, 0, 0))
    w, h = 18, 30
    m = Mk(w, h).poly([(w / 2, 0), (w, 5), (w, h - 5), (w / 2, h), (0, h - 5), (0, 5)]).mask()
    sp = Spr(w, h)
    sp.layer(m, GLASS, R=4, vgrad=-.6, bias=1.3, lo=.15, hi=.95, ol=VIO[0])
    inn = erode(m, 3)
    for y, x in zip(*np.nonzero(inn)): sp.rgb[y, x] = VIO[1 if (x + y) % 5 else 2]
    cx = w // 2
    rune = [[(cx, 6), (cx, 24)], [(cx, 10), (cx - 4, 6)], [(cx, 10), (cx + 4, 6)], [(cx, 16), (cx - 5, 21)], [(cx, 16), (cx + 5, 21)], [(cx - 4, 13), (cx + 4, 13)]]
    for ln in rune: line_on(sp, ln, MAG[4], 1., only=False)
    sp.paint_any([(cx - 1, 14), (cx, 14), (cx - 1, 13), (cx, 13)], MAG[5], 1.)
    sb = r.bone('slab', 'fx', (0, 24, 0))
    r.motion(sb, 9.0, combo(spin(1, 1, 1), sway(3, 0, 0)))
    r.slab(sb, sp, 0, 24 - h / 2, 0, n=4, inset=2)
    # a pair of tail shards hanging below, ink black with a violet edge
    sh = Mk(8, 14).poly([(0, 0), (8, 0), (4, 14)]).mask()
    ssp = Spr(8, 14)
    ssp.layer(sh, GLASS, R=2, vgrad=-.5, bias=1.4, lo=.15, hi=.95, ol=VIO[0])
    for k, (dx, ln) in enumerate(((-4, 0), (4, 90))):
        tb = r.bone(f'tail{k}', 'fx', (dx, 10, 0))
        r.motion(tb, 3.0 + k, combo(sway(6, 2, k * .3), spin(1, 1, 1 if k else -1)), (0, ln, 0))
        r.plate(tb, ssp, dx, 3, 0, 2)
    chip = Mat(GLASS, mid=3, glow=.5, detail=lambda f, i, j, W, H: (.9 if f == 'top' else 0))
    for k, (rad, up, dur) in enumerate([(12, 26, 3.4), (13, 14, 4.4), (11, 36, 5.0)]):
        orb = r.bone(f'chip{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, spin(1, 1, 1 if k % 2 else -1), (0, k * 120, 0))
        d = r.bone(f'chipd{k}', orb, (rad, up, 0))
        r.motion(d, 2.0, sway(40, 0, k * .3))
        r.box(d, rad - 2, up - 2.5, -2, 4, 5, 4, chip)
    return r
