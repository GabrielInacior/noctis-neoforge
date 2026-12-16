"""Pact-level art props of the werewolf (primal and lunar): the 36 common arts, the 5 innate powers and the transformations (docs/ART_FX.md).

Rigs afx_pact_<pact>_<name>, registered with art_fx_lib.prop('pact_<pact>', name, kind) and built by tools/art_fx.py.
"""
import math

import numpy as np

from art_fx_lib import (ARig, FACE_LV, Mat, Mk, Spr, blot, chain, clampi, combo, erode, fixed, hsh, line_px, prop, ramp, spin, sway)
from art_fx_lib import blur, dist_in  # noqa: E402

# ---------------------------------------------------------------------------------------------------------------- palettes
PELT = ramp('120c08', '2e2018', '4c3626', '6e5238', '9a7a56', 'c4a67c')       # pelt browns
BONE = ramp('241c12', '54452e', '8a7656', 'bfae88', 'e2d6b2', 'f8f0d4')       # claw bone
RAGE = ramp('2a0808', '6a1010', 'a82418', 'd84a28', 'f88a50', 'ffd0a0')       # raw wound red-orange
MOON = ramp('141a38', '2c3a70', '5a70b4', '98b0e4', 'd4e2fa', 'ffffff')       # lunar silver-blue
RIMEP = ramp('1e3a5a', '4a84aa', '86c0da', 'c4e8f4', 'f0ffff')               # rime cyan-white
BARK = ramp('120c06', '2c1e10', '4a3418', '6e4e26', '8c6a38', 'aa8850')       # oak bark
MOSSG = ramp('10180c', '243618', '3e5826', '5f7e34', '86a84c')
AMBER = ramp('2a0c04', '6a2408', 'a8480e', 'd88a20', 'f4c040', 'fff0a0')      # horn thorn
ZAP = ramp('1c2a6a', '3c60c0', '7cb0f4', 'c0e4ff', 'f4ffff')                  # lightning
ROOT = ramp('0e0804', '24160a', '3e2814', '5c3e1e', '7c5a2e')
IRON = ramp('121418', '262b32', '454c56', '6c7480', '9aa4ae', 'cdd6de')
FLESH = ramp('2a0408', '5e0c14', '8c1620', 'b8242c', 'e0484a', 'ff9a8a')
GHOST = ramp('1c1e2c', '3a3e5a', '60668c', '8a90b8', 'b8bee0', 'eef0ff')      # spectral grey-lavender
EARTH = ramp('140e0a', '2c1e14', '46301f', '664a2e', '86643e', 'a8845a')
STONE = ramp('16181e', '2e323c', '4a5060', '6e7688', '9aa2b4')
NG = {f: 0 for f in FACE_LV}


def B(r, name, parent, at, rot=(0, 0, 0)):
    b = r.bone(name, parent, at)
    r.motion(b, base=rot)
    return b


def shaded(w, h, mask, rp, R=2, **kw):
    sp = Spr(w, h)
    sp.layer(mask, rp, R=R, **kw)
    return sp


def glow_where(sp, thr, g=.85):
    lum = sp.rgb.astype(float).sum(-1) / 3.
    sp.g[sp.a & (lum > thr)] = g
    return sp


def gm(rp, mid=4, g=1.):
    """A luminous cuboid material (no face shading)."""
    return Mat(rp, mid=mid, face=NG, glow=g, bevel=False, vgrad=0)


def jag(q, k, amp):
    return (hsh(q, k, 7) * 2 - 1) * amp


# ================================================================================================================ claws (sweep)
@prop('pact_werewolf', 'claws', 'sweep')
def wolf_claws(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 48, 28
    sp = Spr(W, H)
    n = 30
    for k, (cx, shear, bow, wmax) in enumerate([(10, 5, 4, 5.6), (24, 4, 4, 6.4), (38, 3, 4, 5.6)]):
        left, right = [], []
        for q in range(n + 1):
            t = q / n
            y = 1 + 26 * t
            wd = wmax * math.sin(math.pi * t) ** .7 + .5
            xm = cx + shear * (t - .5) * 2 - bow * math.sin(math.pi * t)
            j = jag(q, k, .9) if 2 < q < n - 2 else 0
            j2 = jag(q, k + 5, .9) if 2 < q < n - 2 else 0
            left.append((xm - wd / 2 + j, y))
            right.append((xm + wd / 2 + j2, y))
        mask = Mk(W, H).poly(left + right[::-1]).mask()
        yy, xx = np.mgrid[0:H, 0:W]
        adj = np.where(xx < cx - 1, .8, -.5)
        sp.layer(mask, BONE, R=2, bias=1.0, adj=adj, lo=.2, hi=.95, ol=BONE[1])
        core = erode(mask, 1)
        # the raw red lies in the middle third, thinning to nothing at the ends
        for q in range(4, n - 3):
            xm = int(round((left[q][0] + right[q][0]) / 2))
            y = int(left[q][1])
            if 0 <= y < H and 0 <= xm < W and core[y, xm]:
                sp.paint([(xm, y)], RAGE[3] if q % 5 else RAGE[4], .9)
                if q in range(9, n - 8) and 0 <= xm + 1 < W and core[y, xm + 1]: sp.paint([(xm + 1, y)], RAGE[2], .7)
        # splinters flying off the lower end and fur tufts off the upper
        yb = int(left[n - 3][1])
        sp.paint_any([(cx + shear + 2 + i, yb + 1 - i) for i in range(3)], BONE[4], 0)
        for (x, y, s_) in [(left[7][0] - 2, left[7][1], -1), (right[22][0] + 1, right[22][1], 1)]:
            tuft = Mk(W, H).poly([(x - s_ * 1.2, y - .8), (x + s_ * 5.5, y - 2.4), (x + s_ * 2.4, y + .4), (x + s_ * 6.2, y + 1.8), (x - s_ * 1.2, y + 1.8)]).mask()
            sp.layer(tuft & ~mask, PELT, flat=True, bias=2.4, ol=PELT[1])
    sp.g[sp.a & (sp.g == 0)] = .12
    g = r.bone('claws', 'fx', (0, 14, 0))
    r.slab(g, sp, 0, 0, 0, n=3, inset=1)
    return r


# ================================================================================================================ paw (ground)
def paw_shape(S, c, k=1.):
    pad = Mk(S, S).poly([(c + (x - c) * k, c + (y - c) * k) for (x, y) in
                         [(c, c + 3), (c + 8, c + 5), (c + 9.4, c + 11), (c + 5, c + 15.4), (c, c + 14), (c - 5, c + 15.4), (c - 9.4, c + 11), (c - 8, c + 5)]])
    pad.ellipse(c, c + 9.4 * k + c * (1 - k), 9.4 * k, 6.4 * k)
    toes = []
    for (x, y, rx, ry, rot) in [(c - 12.5, c - 1, 3.6, 5.0, -.5), (c - 4.6, c - 9.6, 4.0, 5.6, -.14), (c + 4.6, c - 9.6, 4.0, 5.6, .14), (c + 12.5, c - 1, 3.6, 5.0, .5)]:
        pts = []
        for q in range(20):
            t = q / 20 * 2 * math.pi
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((c + (x - c + ex * math.cos(rot) - ey * math.sin(rot)) * k, c + (y - c + ex * math.sin(rot) + ey * math.cos(rot)) * k))
        toes.append(Mk(S, S).poly(pts).mask())
    return pad.mask(), toes


@prop('pact_werewolf', 'paw', 'ground')
def wolf_paw(r):
    r.bone('fx', 'root', (0, 0, 0))
    S, c = 48, 23.5
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    sp = Spr(S, S)
    # a heave of earth around the print: a ridged rim, lit on the upper left
    rim = rr <= 21.5
    adj = np.where(rr > 13, 1.2 - (rr - 13) * .3, 0.) + np.where(((xx + yy) % 6) < 1, -.5, 0)
    sp.layer(rim, EARTH, R=5, bias=1.2, adj=adj, lo=.2, hi=.95, ol=EARTH[1])
    # the print is pressed in: dark floor, a lit lower-right lip
    pad, toes = paw_shape(S, c)
    for m in [pad] + toes:
        sp.layer(m, EARTH, R=2, bias=-1.0, adj=np.where((xx + yy) > 2 * c, .9, -.4), ol=EARTH[0], lo=.2, hi=.95)
    # three claw grooves reaching past every toe
    for (x0, y0, x1, y1) in [(c - 15, c - 6, c - 18, c - 11), (c - 6, c - 15.5, c - 8, c - 21), (c + 6, c - 15.5, c + 8, c - 21), (c + 15, c - 6, c + 18, c - 11)]:
        for (x, y) in line_px(x0, y0, x1, y1):
            if 0 <= x < S and 0 <= y < S: sp.paint_any([(x, y)], EARTH[0], 0)
    # cracks running out of the rim
    for (a0, ln) in [(.4, 5), (1.8, 6), (3.5, 4), (4.7, 6), (5.8, 5)]:
        x0, y0 = c + math.cos(a0) * 20, c + math.sin(a0) * 20
        for (x, y) in line_px(x0, y0, x0 + math.cos(a0 + .3) * ln, y0 + math.sin(a0 + .3) * ln):
            if 0 <= x < S and 0 <= y < S: sp.paint_any([(x, y)], EARTH[0], 0)
    r.flatplate('fx', sp, 0, 0, 0)
    # thrown clods stand around the print
    for k in range(9):
        a = k * 2 * math.pi / 9 + .3
        rad = 20.5 + (k % 3) * 1.4
        s_ = (2, 3, 2)[k % 3]
        b = B(r, f'clod{k}', 'fx', (math.cos(a) * rad, 0, math.sin(a) * rad), (0, k * 40, (k % 3 - 1) * 14))
        r.box(b, math.cos(a) * rad - s_ / 2, 0, math.sin(a) * rad - s_ / 2, s_, s_, s_, Mat(EARTH, mid=3, vgrad=.5))
    return r


# ================================================================================================================ quake (ground)
@prop('pact_werewolf', 'quake', 'ground')
def wolf_quake(r):
    r.bone('fx', 'root', (0, 0, 0))
    S, c = 48, 23.5
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    sp = Spr(S, S)
    crater = rr <= 7.5
    sp.layer(crater, STONE, R=4, bias=-.5, lo=.2, hi=.95, ol=STONE[0])
    tips = []
    for k in range(7):
        a = k * 2 * math.pi / 7 + .25
        pts_l, pts_r, mids = [], [], []
        L = 22 - (k % 3) * 2.5
        steps = 14
        for q in range(steps + 1):
            t = q / steps
            aa = a + (jag(q, k, .2) if q < steps else 0)
            rad = 4 + (L - 4) * t
            px, py = c + math.cos(aa) * rad, c + math.sin(aa) * rad
            w_ = 5.2 * (1 - t) ** .8 + 1.0
            nx, ny = -math.sin(aa), math.cos(aa)
            pts_l.append((px + nx * w_ / 2, py + ny * w_ / 2))
            pts_r.append((px - nx * w_ / 2, py - ny * w_ / 2))
            mids.append((px, py))
            if q == steps: tips.append((px, py, aa))
        m = Mk(S, S).poly(pts_l + pts_r[::-1]).mask()
        sp.layer(m, STONE, R=1, bias=-2, ol=STONE[0], lo=.2, hi=.95)
        inn = erode(m, 1)
        sp.layer(inn, MOON, flat=True, bias=.4, outline=False, glow=inn)
        sp.g[inn] = .3
        # a pale seam of light down the middle of the crack, a warmer step beside it
        for q in range(0, steps - 1):
            (x0, y0), (x1, y1) = mids[q], mids[q + 1]
            for (x, y) in line_px(x0, y0, x1, y1):
                if 0 <= x < S and 0 <= y < S and m[y, x]: sp.paint_any([(x, y)], MOON[4], 1.)
    cm = rr <= 4.2
    sp.layer(cm, MOON, flat=True, bias=1.5, outline=False, glow=cm)
    cm2 = rr <= 2.2
    sp.layer(cm2, MOON, flat=True, bias=3, outline=False, glow=cm2)
    r.flatplate('fx', sp, 0, 0, 0)
    # slivers of rock thrown up at the tips of seven of the cracks, leaning outward
    for k, (px, py, aa) in enumerate(tips):
        ax, az = px - c, py - c
        b = B(r, f'sl{k}', 'fx', (ax, 0, az), (0, 0, 0))
        r.motion(b, base=(0, -math.degrees(aa) + 90, 0))
        h = 4 + (k % 3)
        sb = r.bone(f'slt{k}', b, (ax, 0, az))
        r.motion(sb, 2.4 + k * .1, sway(2, 0, k * .13), (-24, 0, 0))
        r.box(sb, ax - 2, 0, az - 1.5, 4, h, 3, Mat(STONE, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: .7 if (f == 'top' or i == 0) else 0))
        r.box(sb, ax - 1, h, az - .5, 2, 2, 1, Mat(STONE, mid=3, vgrad=.2))
    return r


# ================================================================================================================ wolfmoon (stand)
def wolf_head_poly(K):
    """A howling wolf head and neck in profile, muzzle up and to the right (46 x 54 authored, scaled by K)."""
    return [(x * K, y * K) for (x, y) in [(2, 54), (4, 40), (8, 30), (12, 22), (14, 15), (19, 11), (25, 9), (30, 5), (35, 0), (37, 2), (36, 8), (33, 12), (31, 15), (30, 18), (26, 22), (24, 28), (25, 36), (26, 44), (26, 54)]]


@prop('pact_werewolf', 'wolfmoon', 'stand')
def wolf_wolfmoon(r):
    r.bone('fx', 'root', (0, 0, 0))
    r.box('fx', -1, 0, -1, 2, 6, 2, gm(MOON, 3, .8))
    ring = Spr(22, 22)
    yy, xx = np.mgrid[0:22, 0:22]
    rr = np.hypot(xx - 10.5, yy - 10.5)
    band = (rr >= 8) & (rr <= 10.2)
    ring.layer(band, MOON, flat=True, bias=2.5, outline=False, glow=band)
    r.flatplate('fx', ring, 0, 0, 0)
    UP = 24
    mb = r.bone('moon', 'fx', (0, UP, 0))
    r.motion(mb, 8.0, sway(3, 1, 0))
    S = 33
    c = (S - 1) / 2.
    disc = Mk(S, S).circle(c, c, 15.4).mask()
    sp = Spr(S, S)
    sp.layer(disc, MOON, R=9, bias=2.2, lo=.1, hi=.9, ol=MOON[2], light=(-.6, -.7, .5))
    for (cx_, cy_, cr) in [(8, 9, 2.6), (24, 10, 2.0), (23, 22, 2.8)]:         # a few craters, kept faint
        cmk = Mk(S, S).circle(cx_, cy_, cr).mask() & disc
        sp.rgb[cmk] = MOON[3]
    sp.g[disc] = .6
    r.slab(mb, sp, 0, UP - S / 2, 0, n=3, inset=1)
    # the wolf: a black silhouette with a cold rim, howling, in front of and behind the moon
    W, H = 31, 35
    m = Mk(W, H)
    m.poly([(8, 35), (8, 27), (9, 20), (10, 14), (9, 5), (14, 10), (18, 9), (24, 5), (30, 0.5), (30.6, 3.4), (23, 10), (20, 12), (21, 18), (22, 24), (24, 30), (25, 35)])
    m.poly([(21, 14.5), (28, 10.5), (29.6, 12.5), (23, 17), (20.5, 19)])          # lower jaw, apart from the upper
    wm = m.mask()
    wf = Spr(W, H)
    wf.layer(wm, PELT, flat=True, bias=-3, ol=PELT[0])
    wf.rgb[wf.a] = (10, 10, 20)
    for y, x in zip(*np.nonzero(wm & ~erode(wm))):
        wf.rgb[y, x] = (70, 84, 140)
    wf.paint([(15, 11)], MOON[5], 1.)
    fb = r.bone('wolf', mb, (0, UP, -2.5))
    r.motion(fb, 6.0, sway(2, 0, 0))
    r.plate(fb, wf, 1, UP - H / 2 - 1, -2.5, 1)
    bb = r.bone('wolfb', mb, (0, UP, 2.5))
    r.motion(bb, base=(0, 180, 0))
    r.plate(bb, wf, -1, UP - H / 2 - 1, 2.5, 1)
    # twelve rays turning behind the disc, long and short
    rays = r.bone('rays', mb, (0, UP, 0))
    r.motion(rays, 20.0, spin(2, 1, 1))
    for k in range(12):
        L = 5 if k % 2 == 0 else 3
        rs = Spr(3, L)
        mk = Mk(3, L).poly([(1.5, 0), (3, L), (0, L)]).mask()
        rs.layer(mk, MOON, flat=True, bias=3.2, outline=False, glow=mk)
        rb = B(r, f'ray{k}', rays, (0, UP, 0), (0, 0, 30 * k))
        r.plate(rb, rs, 0, UP + 17, 0, 1)
    return r


# ================================================================================================================ howl (stand, ghost)
def howl_head(W, H, k=1.0, ox=0, oy=0):
    """The howling head in profile (muzzle up and to the right, jaw agape) as a mask, authored in a 31 x 35 box."""
    m = Mk(W, H)
    f = lambda pts: [(ox + x * k, oy + y * k) for (x, y) in pts]
    m.poly(f([(8, 35), (8, 27), (9, 20), (10, 14), (9, 5), (14, 10), (18, 9), (24, 5), (30, 0.5), (30.6, 3.4), (23, 10), (20, 12), (21, 18), (22, 24), (24, 30), (25, 35)]))
    m.poly(f([(21, 14.5), (28, 10.5), (29.6, 12.5), (23, 17), (20.5, 19)]))
    return m.mask()


@prop('pact_werewolf', 'howl', 'stand')
def wolf_howl(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 34, 44
    k = .96
    wm = howl_head(W, H, k, 1, 8)
    m = Mk(W, H)
    # a shaggy ruff round the neck, and the chest thinning to a wisp where a body would be
    m.poly([(3, 40), (-1, 44), (7, 44)]).poly([(4, 34), (-1, 36), (6, 39)]).poly([(26, 40), (32, 41), (24, 44)]).poly([(8, 41), (14, 43.8), (24, 41)])
    wm = wm | m.mask()
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.where(((xx + yy * 2) % 8) < 2, .7, 0.) - np.where(yy > 42, (yy - 42) * .1, 0.)
    sp = shaded(W, H, wm, GHOST, R=3, bias=1.5, adj=adj, vgrad=.15, ol=GHOST[1], lo=.2, hi=.95)
    glow_where(sp, 125, .5)
    sp.g[sp.a] = np.maximum(sp.g[sp.a], .3)
    sp.paint([(16, 20), (17, 20)], (255, 255, 255), 1.)                                                       # the eye
    sp.paint([(14, 19)], GHOST[1], 0)
    sp.paint([(30, 11), (28, 13), (27, 15)], GHOST[5], 1.)                                                       # fangs
    for y in range(40, H):
        for x in range(W):
            if sp.a[y, x] and (x + y) % 2 == 0: sp.a[y, x] = False
    hb = B(r, 'head', 'fx', (0, 4, 0), (0, 90, 0))
    r.motion(hb, 5.0, sway(2, 0, 0))
    r.slab(hb, sp, 0, 4, 0, n=3, inset=1)
    # three sound waves leaving the muzzle, as arcs seen from the front
    for q, (w_, up, z) in enumerate([(10, 36, -15), (16, 38, -19), (22, 40, -23)]):
        arc = Spr(w_ + 2, w_ // 2 + 2)
        pts = []
        for a_ in range(15):
            t = math.pi * a_ / 14
            pts.append(((w_ + 2) / 2 - math.cos(t) * w_ / 2, w_ / 2 + 1 - math.sin(t) * w_ / 2))
        for a_ in range(14, -1, -1):
            t = math.pi * a_ / 14
            pts.append(((w_ + 2) / 2 - math.cos(t) * (w_ / 2 - 2.4), w_ / 2 + 1 - math.sin(t) * (w_ / 2 - 2.4)))
        am = Mk(w_ + 2, w_ // 2 + 2).poly(pts).mask()
        arc.layer(am, GHOST, flat=True, bias=2.5 + q * .4, ol=GHOST[3], glow=am)
        wb = r.bone(f'wave{q}', 'fx', (0, 38, -12))
        r.motion(wb, 1.6, sway(5, 0, q * .33), (-30, 0, 0))
        r.plate(wb, arc, 0, up - 2, z, 1)
    return r


# ================================================================================================================ shock (ground)
@prop('pact_werewolf', 'shock', 'ground')
def wolf_shock(r):
    r.bone('fx', 'root', (0, 0, 0))
    S, c = 48, 23.5
    sp = Spr(S, S)

    def arc(rad, a0, a1, th):
        pts_o, pts_i = [], []
        n = 12
        for q in range(n + 1):
            t = q / n
            a = a0 + (a1 - a0) * t
            w_ = th * (.45 + .55 * math.sin(math.pi * t) ** .6)
            pts_o.append((c + math.cos(a) * (rad + w_ / 2), c + math.sin(a) * (rad + w_ / 2)))
            pts_i.append((c + math.cos(a) * (rad - w_ / 2), c + math.sin(a) * (rad - w_ / 2)))
        return Mk(S, S).poly(pts_o + pts_i[::-1]).mask()

    for (rad, n, th, off, tone) in [(9, 4, 3.6, .3, 3), (15.5, 6, 3.8, 0, 4), (21.5, 8, 3.6, .2, 5)]:
        for q in range(n):
            a = off + 2 * math.pi * q / n
            span = 2 * math.pi / n * .78
            m = arc(rad, a - span / 2, a + span / 2, th)
            sp.layer(m, BONE, flat=True, bias=tone - 2.3, outline=False, glow=m)
            # the leading edge of every arc burns white
            edge = m & ~erode(m)
            for y, x in zip(*np.nonzero(edge)):
                if math.hypot(x - c, y - c) > rad: sp.rgb[y, x] = BONE[5]
    # chevrons pointing outward in the gaps of the two outer rings
    for q in range(6):
        a = 2 * math.pi * (q + .5) / 6 + .1
        tip = (c + math.cos(a) * 19.5, c + math.sin(a) * 19.5)
        for sgn in (-1, 1):
            bx, by = c + math.cos(a + sgn * .2) * 16.0, c + math.sin(a + sgn * .2) * 16.0
            for (x, y) in line_px(tip[0], tip[1], bx, by):
                for (ox, oy) in ((0, 0), (1, 0)):
                    if 0 <= x + ox < S and 0 <= y + oy < S: sp.paint_any([(x + ox, y + oy)], BONE[4], 1.)
    sp.g[sp.a] = np.maximum(sp.g[sp.a], .55)
    ob = r.bone('rings', 'fx', (0, 0, 0))
    r.motion(ob, 40.0, spin(1, 1, 1))
    r.flatplate(ob, sp, 0, 0, 0)
    return r


# ================================================================================================================ thorn (fly)
@prop('pact_werewolf', 'thorn', 'fly')
def wolf_thorn(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 36, 16
    n = 28
    P0, P1, P2 = (1.5, 11.5), (20, 12.5), (35, 2.2)
    left, right, mids = [], [], []
    for q in range(n + 1):
        t = q / n
        x = (1 - t) ** 2 * P0[0] + 2 * t * (1 - t) * P1[0] + t * t * P2[0]
        y = (1 - t) ** 2 * P0[1] + 2 * t * (1 - t) * P1[1] + t * t * P2[1]
        dx = 2 * (1 - t) * (P1[0] - P0[0]) + 2 * t * (P2[0] - P1[0])
        dy = 2 * (1 - t) * (P1[1] - P0[1]) + 2 * t * (P2[1] - P1[1])
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln
        wd = 9.0 * (1 - t) ** .85 + .5
        left.append((x + nx * wd / 2, y + ny * wd / 2))
        right.append((x - nx * wd / 2, y - ny * wd / 2))
        mids.append((x, y, nx, ny))
    mask = Mk(W, H).poly(left + right[::-1]).mask()
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.where(((xx * 3 + yy * 2) % 9) < 1, -.5, 0.)
    sp = shaded(W, H, mask, AMBER, R=3, bias=1.2, adj=adj, lo=.2, hi=.95, ol=AMBER[1])
    # a bright edge along the upper side of the curve, a red root at the base, a dark tip
    for q in range(2, n - 2):
        x, y, nx, ny = mids[q]
        px, py = int(round(left[q][0] - nx * 1.0)), int(round(left[q][1] - ny * 1.0))
        if 0 <= px < W and 0 <= py < H and mask[py, px]: sp.paint([(px, py)], AMBER[5], .6)
    for y, x in zip(*np.nonzero(mask)):
        if x < 8: sp.rgb[y, x] = RAGE[min(5, 1 + (x // 2) + (1 if (x + y) % 5 == 0 else 0))]; sp.g[y, x] = .25
        if x > 30: sp.rgb[y, x] = AMBER[0] if x > 32 else AMBER[1]; sp.g[y, x] = 0
    hb = B(r, 'body', 'fx', (0, 6, 0), (0, 90, 0))
    r.slab(hb, sp, -1, 6 - 8, 0, n=3, inset=1)
    # a sinew cord wound round the root of the horn, and a glinting drop of sap at its tip
    for k, z in enumerate((15, 17)):
        r.box('fx', -2.5, 4.5, z, 5, 5, 1, Mat(BONE, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: .6 if i % 2 == 0 else 0))
    r.box('fx', -.5, 9.5, -17, 1, 1, 2, gm(AMBER, 5, .9))
    return r


# ================================================================================================================ root (stand)
def root_mat(mid=2):
    def detail(f, i, j, W, H):
        d = 0
        if f in ('front', 'back', 'left', 'right'):
            d += -.7 if (j + i // 2) % 5 == 0 else (.5 if (i + j) % 4 == 1 else 0)     # knots and fibres
        return d
    return Mat(ROOT, mid=mid, detail=detail, vgrad=.5)


@prop('pact_werewolf', 'root', 'stand')
def wolf_root(r):
    r.bone('fx', 'root', (0, 0, 0))
    # earth heaved up round the foot, and three buttress roots crawling out along the ground
    for (x, z, w, d, h) in [(-9, -8, 18, 16, 2), (-6, -5, 12, 10, 3)]:
        r.box('fx', x, 0, z, w, h, d, Mat(EARTH, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: .6 if (f == 'top' and (i + j) % 5 == 0) else 0))
    for k, a in enumerate((20, 140, 260)):
        b = B(r, f'bt{k}', 'fx', (0, 0, 0), (0, a, 0))
        r.box(b, -1.5, 0, -12, 3, 3, 8, root_mat(2))
        r.box(b, -1, 0, -15, 2, 2, 4, root_mat(2))
    trunk = chain(r, 'fx', 'tr', (0, 3, 0), 0, [(8, 7), (7, 7), (6, 5)], [5, -9, 8], root_mat(2), plane='x', dxs=[0, -1.2, 1.2],
                  anim=lambda k, n: (3.0, sway(2, 0, k * .15)))
    top = trunk[-1]
    # four finger-roots leave the top of the trunk, spread, and close in again like a hand around its prey
    for k in range(4):
        a = k * 90
        ox, oz = 2.2 * math.sin(math.radians(a)), -2.2 * math.cos(math.radians(a))
        fg = chain(r, top, f'f{k}', (ox, 22, oz), -a, [(3, 6), (3, 6), (2, 5), (2, 5)], [-40, 26, 46, 50], root_mat(3), plane='x',
                   anim=lambda kk, n, k=k: (2.4, sway(4, 0, (k + kk) * .12)))
        # the tip of the last joint is pale, freshly split wood
        r.box(fg[-1], ox - .5, 22 + 6 + 6 + 5 + 5 - 1, oz - .5, 1, 1, 1, Mat(ROOT, mid=5, flat=True))
    return r


# ================================================================================================================ well (stand)
@prop('pact_werewolf', 'well', 'stand')
def wolf_well(r):
    r.bone('fx', 'root', (0, 0, 0))
    R, N = 11.5, 10
    chord = 2 * R * math.tan(math.pi / N) + 1.2
    for k in range(N):
        mossy = k % 3 == 1

        def detail(f, i, j, W, H, mossy=mossy):
            if f == 'top': return (MOSSG[2 + (i + j) % 2], 0) if mossy else (STONE[3] if (i + j) % 5 else STONE[2], 0)
            return (-.8 if j == H // 2 else 0) + (-.6 if i == W // 2 and j < H // 2 else 0) + (-.6 if i in (0, W - 1) and j >= H // 2 else 0)

        b = B(r, f'st{k}', 'fx', (0, 0, 0), (0, 360. / N * k, 0))
        r.box(b, -chord / 2, 0, -R - 2.5, chord, 7, 5, Mat(STONE, mid=3, detail=detail, vgrad=.4))
    for k in range(N):
        b = B(r, f'cap{k}', 'fx', (0, 0, 0), (0, 360. / N * (k + .5), 0))
        r.box(b, -chord / 2 + .3, 7, -R - 3, chord - .6, 2, 6, Mat(STONE, mid=4, vgrad=.3, detail=lambda f, i, j, W, H: .6 if (f == 'top' and i % 4 == 0) else 0))
    # the pool: a disc of pale light with two ripple rings
    S = 22
    c = (S - 1) / 2.
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    pool = rr <= 10.2
    sp = Spr(S, S)
    sp.layer(pool, MOON, R=3, bias=1.6, lo=.1, hi=.9, ol=MOON[2], vgrad=.2)
    for rad in (3.2, 6.6):
        ring = (rr >= rad - .6) & (rr <= rad + .5) & pool
        sp.rgb[ring] = MOON[5]
    sp.g[pool] = .4
    pb = r.bone('pool', 'fx', (0, 5, 0))
    r.motion(pb, 6.0, spin(1, 1, 1))
    r.flatplate(pb, sp, 0, 5, 0)
    # a crescent riding above the well, and motes rising from the water
    cw = 16
    cm = Mk(cw, cw).circle(8, 8, 7.2).mask() & ~Mk(cw, cw).circle(11.2, 6.2, 6).mask()
    cs = Spr(cw, cw)
    cs.layer(cm, MOON, R=2, bias=2.4, ol=MOON[3], glow=cm)
    cb = r.bone('cres', 'fx', (0, 22, 0))
    r.motion(cb, 4.0, combo(sway(10, 1, 0), sway(4, 0, .25)))
    r.plate(cb, cs, 0, 22, 0, 1)
    for k, (x, z, dur) in enumerate([(-4, 2, 2.6), (3, -3, 3.2), (4, 4, 2.9), (-2, -5, 3.6)]):
        m_ = r.bone(f'mote{k}', 'fx', (x, 6, z))
        r.motion(m_, dur, combo(sway(14, 0, k * .2), sway(14, 2, k * .31)))
        r.box(m_, x - .5, 8 + k * 2.5, z - .5, 1, 1, 1, gm(MOON, 5, 1.))
    return r


# ================================================================================================================ bolt (stand)
@prop('pact_werewolf', 'bolt', 'stand')
def wolf_bolt(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 26, 38
    main = [(13, 0), (9, 8), (16, 14), (8, 23), (15, 29), (11, 37)]
    branches = [[(9, 8), (4, 13), (3, 18)], [(16, 14), (22, 19), (23, 24)], [(8, 23), (3, 27), (2, 33)], [(15, 29), (19, 32)]]
    outer = Mk(W, H).line(main, 3.6)
    for b_ in branches: outer.line(b_, 2.4)
    om = outer.mask()
    inner = Mk(W, H).line(main, 1.4)
    for b_ in branches: inner.line(b_, .8)
    im = inner.mask() & om
    sp = Spr(W, H)
    sp.layer(om, ZAP, R=2, bias=1.5, ol=ZAP[1], glow=om)
    sp.paint([(x, y) for y, x in zip(*np.nonzero(im))], ZAP[4], 1.)
    sp.g[om & ~im] = .6
    # the scorched ground: a ring of soot and embers where it lands
    S = 24
    c = (S - 1) / 2.
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    sc_ = Spr(S, S)
    ring = (rr <= 10.5) & (rr >= 3)
    sc_.layer(ring, STONE, R=2, bias=-1.8, ol=STONE[0], lo=.2, hi=.95)
    sc_.layer(rr <= 3.6, ZAP, flat=True, bias=1, outline=False, glow=rr <= 3.6)
    for (x, y) in [(5, 9), (17, 6), (15, 17), (8, 16), (12, 4)]: sc_.paint([(x, y)], ZAP[3], .8)
    r.flatplate('fx', sc_, 0, 0, 0)
    for q, yaw in enumerate((0, 90)):
        b = B(r, f'b{q}', 'fx', (0, 1, 0), (0, yaw, 0))
        r.plate(b, sp, 0, 1, 0, 1)
    d = r.bone('flick', 'fx', (0, 1, 0))
    r.motion(d, 0.6, sway(6, 1, 0))
    return r


# ================================================================================================================ bark (stand)
@prop('pact_werewolf', 'bark', 'stand')
def wolf_bark(r):
    r.bone('fx', 'root', (0, 0, 0))

    def bark_mat(k):
        def detail(f, i, j, W, H):
            if f == 'top': return (MOSSG[2 + (i % 2)], 0)
            return (-.9 if i % 3 == 0 else (.5 if i % 3 == 1 and (j // 4 + i) % 2 == 0 else 0)) + (-.6 if j % 7 == 6 else 0)
        return Mat(BARK, mid=3, detail=detail, vgrad=.6)

    r.box('fx', -4, 0, -1.5, 8, 19, 3, bark_mat(0))
    for sgn, nm in ((-1, 'l'), (1, 'r')):
        b = B(r, f'side{nm}', 'fx', (sgn * 4, 0, 0), (0, sgn * 30, 0))
        r.box(b, 4 if sgn > 0 else -9, 1, -1.5, 5, 15, 3, bark_mat(1))
    # a root-wrapped boss: two roots crossing the plate and a horn thorn in the middle
    for sgn in (-1, 1):
        b = B(r, f'rt{sgn}', 'fx', (0, 9, -1.5), (0, 0, sgn * 38))
        r.box(b, -.5, 3, -2.6, 1, 12, 1, root_mat(2))
    r.box('fx', -2, 7, -3, 4, 4, 2, Mat(AMBER, mid=2, vgrad=.4))
    r.box('fx', -1, 8, -6, 2, 2, 3, Mat(AMBER, mid=3, vgrad=.2))
    r.box('fx', -.5, 8.5, -8, 1, 1, 2, gm(AMBER, 5, .8))
    return r


# ================================================================================================================ gash (stand)
def lens_poly(W, H, cx, top, bot, wmax, skew=0.):
    left, right = [], []
    n = 20
    for q in range(n + 1):
        t = q / n
        y = top + (bot - top) * t
        wd = wmax * math.sin(math.pi * t) ** .8 + .4
        xm = cx + skew * math.sin(2 * math.pi * t)
        left.append((xm - wd / 2 + jag(q, 3, .5) * (0 < q < n), y))
        right.append((xm + wd / 2 + jag(q, 9, .5) * (0 < q < n), y))
    return Mk(W, H).poly(left + right[::-1]).mask()


@prop('pact_werewolf', 'gash', 'stand')
def wolf_gash(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 20, 32
    om = lens_poly(W, H, 10, 0.5, 31.5, 15)
    sp = Spr(W, H)
    sp.layer(om, FLESH, R=3, bias=.2, ol=FLESH[0], lo=.2, hi=.95)
    inn = erode(om, 3)
    sp.layer(inn, RAGE, flat=True, bias=.8, outline=False, glow=inn)
    core = erode(om, 5)
    sp.layer(core, RAGE, flat=True, bias=2.4, outline=False, glow=core)
    sp.g[om & ~inn] = .25
    gb = r.bone('hole', 'fx', (0, 4, 0))
    r.motion(gb, 2.6, sway(1.5, 1, 0))
    r.plate(gb, sp, 0, 4, 0, 1)
    # two flaps of peeled pelt and flesh hang open in front of the hole
    for sgn, nm in ((-1, 'l'), (1, 'r')):
        fw, fh = 9, 30
        fm = Mk(fw, fh)
        left, right = [], []
        for q in range(21):
            t = q / 20
            y = .5 + 29 * t
            wd = 7.5 * math.sin(math.pi * min(1, t * 1.15)) ** .6 + .5
            xs = (0 if sgn > 0 else fw) + sgn * 0
            xo = (fw - wd) if sgn < 0 else 0
            left.append((xo, y))
            right.append((xo + wd + jag(q, 4, .5) * (0 < q < 20), y))
        mm = fm.poly(left + right[::-1]).mask()
        fs = Spr(fw, fh)
        fs.layer(mm, PELT, R=2, bias=1.2, ol=PELT[0], lo=.2, hi=.95, adj=np.where(((np.mgrid[0:fh, 0:fw][0] * 2 + np.mgrid[0:fh, 0:fw][1]) % 6) < 1, .8, 0.))
        edge = mm.copy()
        yy, xx = np.mgrid[0:fh, 0:fw]
        inner_side = (xx >= fw - 3) if sgn > 0 else (xx < 3)
        # the cut side, towards the hole, shows red flesh
        em = mm & (xx < 3 if sgn > 0 else xx >= fw - 3)
        fs.layer(em, FLESH, flat=True, bias=1.2, outline=False)
        b = B(r, f'flap{nm}', 'fx', (sgn * 3, 4, 0), (0, -sgn * 38, 0))
        r.motion(b, 2.2, sway(5, 1, .1 if sgn > 0 else .6), (0, -sgn * 38, 0))
        r.plate(b, fs, sgn * (3 + fw / 2), 4, -.5, 1)
    # drips under the wound
    for k, (x, dur) in enumerate([(-1.5, 1.8), (1, 2.3), (0, 2.9)]):
        d_ = r.bone(f'drip{k}', 'fx', (x, 4, 0))
        r.motion(d_, dur, sway(14, 0, k * .3))
        r.box(d_, x - .5, 1 + (k % 2), -.5, 1, 2 + k % 2, 1, gm(FLESH, 4, .8))
    # small bone teeth along the lip of the hole
    for k, (y, x) in enumerate([(10, -5.4), (16, -6.6), (22, -5), (10, 5.4), (16, 6.6), (22, 5)]):
        r.box('fx', x - .5, 4 + y - 1, -1, 1, 2, 1, Mat(BONE, mid=4, vgrad=.2))
    return r


# ================================================================================================================ aura (stand, ghost)
@prop('pact_werewolf', 'aura', 'stand')
def wolf_aura(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 12, 30
    sp = Spr(W, H)
    left, right = [], []
    n = 24
    for q in range(n + 1):
        t = q / n
        y = H - 1 - (H - 2) * t
        wd = 8.5 * (1 - t) ** .75 + .5
        xm = 6.5 - 5.0 * t ** 1.4                                       # leans toward -x: toward the centre of the ring
        j = jag(q, 2, .7) if 3 < q < n - 2 else 0
        left.append((xm - wd / 2 + j, y))
        right.append((xm + wd / 2, y))
    m = Mk(W, H).poly(left + right[::-1]).mask()
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.where(((xx + yy * 2) % 7) < 1, -.5, 0.) + np.where(yy < 12, .8, 0.)
    sp.layer(m, PELT, R=3, bias=1.2, adj=adj, ol=PELT[0], lo=.2, hi=.95)
    # the upper half is lit from within: pelt turns to ember
    for y, x in zip(*np.nonzero(m)):
        if y < 15:
            lv = 2 + (14 - y) // 5 - (1 if (x + y) % 4 == 0 else 0)
            sp.rgb[y, x] = RAGE[max(1, min(5, lv))]
            sp.g[y, x] = .35 + .4 * (15 - y) / 15
    for k in range(8):
        a = 45 * k
        g = B(r, f'g{k}', 'fx', (0, 0, 0), (0, a, 0))
        sk = r.bone(f'sp{k}', g, (0, 0, -13))
        r.motion(sk, 1.8 + (k % 3) * .3, sway(3, 2, k * .17), (0, 90, 0))
        r.plate(sk, sp, 0, 1, -13, 1)
    # embers drifting up inside the ring
    for k, (x, z, dur) in enumerate([(-4, 3, 2.4), (5, -2, 3.1), (0, 6, 2.8)]):
        e = r.bone(f'em{k}', 'fx', (x, 4, z))
        r.motion(e, dur, combo(sway(16, 0, k * .25), sway(16, 2, k * .4)))
        r.box(e, x - .5, 6 + k * 5, z - .5, 1, 1, 1, gm(RAGE, 5, 1.))
    return r


# ================================================================================================================ rime (ground)
@prop('pact_werewolf', 'rime', 'ground')
def wolf_rime(r):
    r.bone('fx', 'root', (0, 0, 0))
    S, c = 48, 23.5
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    sp = Spr(S, S)
    disc = rr <= 19
    sp.layer(disc, RIMEP, R=4, bias=-.8, lo=.2, hi=.95, ol=RIMEP[0], adj=np.where(rr > 15, .8, 0.))
    # frost ferns: eight spines with paired side branches, growing out of the print
    for k in range(8):
        a = k * math.pi / 4 + .2
        ux, uy = math.cos(a), math.sin(a)
        for rad in range(9, 22):
            x, y = c + ux * rad, c + uy * rad
            sp.paint_any([(int(round(x)), int(round(y)))], RIMEP[3], .5)
        for rad in (12, 15, 18):
            for sgn in (-1, 1):
                aa = a + sgn * .7
                for q in range(1, 4 - (rad > 16)):
                    x, y = c + ux * rad + math.cos(aa) * q, c + uy * rad + math.sin(aa) * q
                    sp.paint_any([(int(round(x)), int(round(y)))], RIMEP[4], .6)
    # the print itself, small and pale, over the ferns
    pad, toes = paw_shape(S, c, .78)
    for m in [pad] + toes:
        sp.layer(m, RIMEP, R=2, bias=1.5, ol=RIMEP[1], lo=.2, hi=.95, glow=m)
        sp.g[m] = .35
    r.flatplate('fx', sp, 0, 0, 0)
    # ice needles standing around the edge, leaning out
    for k in range(8):
        a = k * 45 + 10
        h = 5 if k % 2 else 8
        b = B(r, f'ic{k}', 'fx', (0, 0, 0), (0, -a, 0))
        sb = r.bone(f'ict{k}', b, (0, 0, -18.5))
        r.motion(sb, 3.0, sway(2, 0, k * .1), (-14, 0, 0))
        def ice(f, i, j, W, H):
            if f == 'top': return (RIMEP[4], .3)
            return .7 if (i + j) % 3 == 0 else 0
        r.box(sb, -1.5, 0, -18.5 - 1.5, 3, h, 3, Mat(RIMEP, mid=2, detail=ice, vgrad=.5))
        r.box(sb, -.5, h, -18.5 - .5, 1, 2, 1, Mat(RIMEP, mid=4, flat=True, glow=.5, bevel=False))
    return r


# ================================================================================================================ hide (stand)
@prop('pact_werewolf', 'hide', 'stand')
def wolf_hide(r):
    r.bone('fx', 'root', (0, 0, 0))

    def fur(f, i, j, W, H):
        if f == 'bottom': return 0
        return (.9 if (i + j * 2) % 5 == 0 else (-.5 if (i * 2 + j) % 7 == 3 else 0)) + (.5 if f == 'top' else 0)

    layers = [(18, 11, 3, 4), (16, 10, 3, 7), (12, 8, 3, 10), (7, 6, 2, 13)]
    for (w, d, h, up) in layers:
        r.box('fx', -w / 2, up, -d / 2, w, h, d, Mat(PELT, mid=3, detail=fur, vgrad=.5))
    # three iron bands over the dome, riveted
    def band(f, i, j, W, H):
        if f == 'top' and j % 3 == 1: return (IRON[5], 0)
        return .8 if (i == 0 and f != 'top') else 0
    for x in (-6, -2, 2, 6):
        for (w, d, h, up) in layers:
            if abs(x) + 1 > w / 2 + .5: continue
            r.box('fx', x - 1, up, -d / 2 - .6, 2, h, d + 1.2, Mat(IRON, mid=2, detail=band, vgrad=.5))
    r.box('fx', -1, 15, -1, 2, 4, 2, Mat(IRON, mid=3, vgrad=.5))
    r.box('fx', -.5, 19, -.5, 1, 1, 1, Mat(IRON, mid=5, flat=True))
    # a fringe of pelt hangs below the rim, front and back
    fw, fh = 18, 6
    fm = Mk(fw, fh).poly([(0, 0), (fw, 0), (fw - 1, 3), (fw - 2.5, 6), (fw - 4.5, 3), (fw - 6.5, 6.5), (fw - 9, 3), (fw - 11, 6), (fw - 13.5, 3), (fw - 15, 6), (1, 4)]).mask()
    fs = Spr(fw, fh)
    fs.layer(fm, PELT, R=2, bias=1.2, ol=PELT[0], lo=.2, hi=.95, adj=np.where(((np.mgrid[0:fh, 0:fw][0] * 2 + np.mgrid[0:fh, 0:fw][1]) % 5) < 1, .8, 0.))
    for z in (-5.8, 5.8):
        r.plate('fx', fs, 0, 0, z, 1)
    sb = r.bone('sway', 'fx', (0, 4, 0))
    r.motion(sb, 3.0, sway(2, 0, 0))
    return r
