"""Art props of the beast bloodlines: Draugr Host (bone, rust, chains, graves), Frostfang (ice facets, rime) and Moonhowl Pack
(soft silver light, spectral wolves). Registered with art_fx_lib.prop(); built by tools/art_fx.py. Conventions: art_fx_lib.

Orientation note used below: a sprite plate sits in the bone's x/up plane; a bone yawed +90 sends the sprite's +x toward -z, so
a 'fly' prop is drawn facing right and put on a yaw-90 bone. Yaw t sends +x to (cos t, -sin t) in (x, z).
"""
import math

from art_fx_lib import (FACE_LV, Mat, Mk, Spr, blot, blur, chain, clampi, combo, dist_in, erode, hsh, line_px, prop, ramp, spin, sway)
import numpy as np

# ------------------------------------------------------------------------------------------------------------------ palettes
RUST = ramp('1c0e08', '4a2410', '7a4018', 'b0642a', 'd88a44', 'f0b870')
IRON = ramp('121418', '262b32', '454c56', '6c7480', '9aa4ae', 'cdd6de')
BONE = ramp('241c12', '54452e', '8a7656', 'bfae88', 'e2d6b2', 'f8f0d4')
MOSS = ramp('10180c', '243618', '3e5826', '5f7e34', '86a84c')
GORE = ramp('1c0408', '4a0c14', '7a1620', 'a82432', 'd24a48')
EARTH = ramp('140e0a', '2c1e14', '46301f', '664a2e', '86643e')
CLOTH = ramp('140a0a', '3a1612', '5e2a1a', '86462a', 'b0703c')

GLAC = ramp('0a1830', '16386a', '2c70b4', '68b8e8', 'b4e6fa', 'f2ffff')
RIME = ramp('2a4666', '5886ae', '98c2dc', 'd0eaf6', 'ffffff')
CRAG = ramp('14161e', '2e3440', '4e5868', '7a8698', 'a8b4c4')

SILV = ramp('10162c', '28386a', '5870a8', '96aedc', 'd2e0f6', 'fbfdff')
LAVN = ramp('1c1a3a', '3c3878', '6a64b0', '9c98d8', 'cbc8f2', 'f4f2ff')

T = 'top'


def B(r, name, parent, at, rot=(0, 0, 0)):
    """A bone with a constant pose."""
    b = r.bone(name, parent, at)
    r.motion(b, base=rot)
    return b


class MkS(Mk):
    """An Mk whose coordinates are authored at full size and drawn at scale k (so a big sprite can be reduced without redrawing)."""

    def __init__(s, w, h, k=1., ss=6):
        super().__init__(w, h, ss)
        s.k = k

    def P(s, pts): return [(x * s.k * s.ss, y * s.k * s.ss) for x, y in pts]

    def circle(s, cx, cy, r, v=255): return super().circle(cx * s.k, cy * s.k, r * s.k, v)

    def ellipse(s, cx, cy, rx, ry, v=255): return super().ellipse(cx * s.k, cy * s.k, rx * s.k, ry * s.k, v)


def sc(k, pts): return [(int(x * k), int(y * k)) for x, y in pts]


def shaded(w, h, mask, rp, R=2, **kw):
    sp = Spr(w, h)
    sp.layer(mask, rp, R=R, **kw)
    return sp


def poly_spr(w, h, pts, rp, R=2, **kw):
    return shaded(w, h, Mk(w, h).poly(pts).mask(), rp, R=R, **kw)


def bar(r, bone, x, up, z, w, h, d, rp, mid=2, detail=None, vgrad=.5, **kw):
    r.box(bone, x, up, z, w, h, d, Mat(rp, mid=mid, detail=detail, vgrad=vgrad, **kw))


def glow_edge(sp, mask, rp_col, g=1., lower=True):
    """Light the lower rim of a sprite (the cutting edge of a slash)."""
    h, w = mask.shape
    pts = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and (y + 1 >= h or not mask[y + 1, x]): pts.append((x, y))
    sp.paint(pts, rp_col, g)
    return sp


# ================================================================================================================ DRAUGR
@prop('draugr', 'axe', 'fly')
def draugr_axe(r):
    r.bone('fx', 'root', (0, 0, 0))
    # haft along z (bone-grey, leather grip), head at the -z end with its cutting edge leading
    haft = Mat(BONE, mid=2, vgrad=.4, detail=lambda f, i, j, W, H: (-.7 if (i + j) % 5 == 0 and f != T else 0) + (.5 if f == 'front' else 0))
    r.box('fx', -1, 5, -7, 2, 2, 26, haft)
    wrap = Mat(RUST, mid=1, vgrad=.3, detail=lambda f, i, j, W, H: 1.1 if (i + j) % 3 == 0 else -.3)
    for k in range(4):
        r.box("fx", -1.5, 4.5, 4 + k * 2.2, 3, 3, 2, wrap)
    r.box('fx', -2, 4, 14, 4, 4, 3, Mat(IRON, mid=3))
    r.box('fx', -1, 4.5, 17, 2, 3, 1, Mat(IRON, mid=4))
    # the head: a dished bearded blade in profile, the edge leading (+x of the sprite), two horns swept back, nicks and a smear of blood
    w, h = 20, 32
    m = Mk(w, h)
    m.poly([(0, 14), (3, 13), (4, 6), (3, 1), (9, 0), (14, 3), (18, 8), (19.6, 16), (18, 24), (14, 29), (9, 32), (4, 31), (3, 26), (4, 20), (3, 18), (0, 18)])
    m.erase([(7, 12), (11, 13), (7, 15)]).erase([(7, 17), (11, 16), (7, 20)])
    for (x, y) in ((19.5, 9), (19.8, 14), (19.5, 21)):
        m.erase([(x + 1, y - 1.1), (x - 1.8, y), (x + 1, y + 1.1)])
    mask = m.mask()
    yy, xx = np.mgrid[0:h, 0:w]
    bevel = np.zeros((h, w))
    d = dist_in(mask)
    sp = Spr(w, h)
    sp.layer(mask, IRON, R=3, bias=.9, vgrad=.3, lo=.2, hi=.95, ol=IRON[0], adj=((xx * 2 + yy) % 9 == 0) * -.5)
    # rust bloom eating the cheek, a bright ground edge, a smear of blood from the edge inward
    for y in range(h):
        for x in range(w):
            if mask[y, x] and d[y, x] > 1 and blot(x, y, 3, 21) > .15 and x < 15: sp.rgb[y, x] = RUST[2 + (x + y) % 2]
            if mask[y, x] and (x + 1 >= w or not mask[y, x + 1]) and y > 1: sp.rgb[y, x] = IRON[5]
            if mask[y, x] and x >= 15 and x < 18 and d[y, x] > 1 and 11 < y < 22 and (x + y) % 2: sp.rgb[y, x] = GORE[2 + (y % 2)]
    for y in range(12, 20): sp.paint([(1, y), (2, y)], RUST[3] if y % 2 else IRON[2], 0)
    sp.paint([(10, 3), (11, 4), (13, 5)], RUST[5], .5)
    hb = B(r, 'head', 'fx', (0, 6, 0), (0, 90, 0))
    # plate x maps to -z: the head sits at the -z end, its socket meeting the haft
    r.slab(hb, sp, 7 + w / 2, 6 - 16, 0, n=3)
    # a spike on the poll
    return r


def _oval(w, h, cx, cy, rx, ry, ang, hole):
    """A link seen from above as a pixel mask on a w x h canvas."""
    pts, ipts = [], []
    ca, sa = math.cos(ang), math.sin(ang)
    for k in range(28):
        t = k / 28 * 2 * math.pi
        for (rr, out) in ((1.0, pts), (hole, ipts)):
            ex, ey = rx * rr * math.cos(t), ry * (rr if rr == 1.0 else rr * 1.0) * math.sin(t)
            out.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    m = Mk(w, h).poly(pts)
    outer = m.mask()
    # the hole: a smaller oval
    ip = []
    for k in range(28):
        t = k / 28 * 2 * math.pi
        ex, ey = (rx - 3.1) * math.cos(t), (ry - 2.7) * math.sin(t)
        ip.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    hole_m = Mk(w, h).poly(ip).mask()
    return outer & ~hole_m


@prop('draugr', 'chain_ring', 'ground')
def draugr_chain_ring(r):
    r.bone('fx', 'root', (0, 0, 0))
    S = 48
    sp = Spr(S, S)
    c = (S - 1) / 2.
    rad = 17.5
    for k in range(10):
        a = k * 2 * math.pi / 10
        x, y = c + rad * math.cos(a), c + rad * math.sin(a)
        tang = a + math.pi / 2
        if k % 2 == 0:
            m = _oval(S, S, x, y, 6.6, 4.6, tang, 0)
            rp = RUST if k % 4 == 0 else IRON
            sp.layer(m, rp, R=1, bias=1.8, lo=.1, hi=.9, ol=rp[1])
        else:
            # an upright link seen edge-on: a thick bar with a bright back
            ct, st, ca, sa = math.cos(tang), math.sin(tang), math.cos(a), math.sin(a)
            m = Mk(S, S).poly([(x + ct * 5 - ca * 2, y + st * 5 - sa * 2), (x + ct * 5 + ca * 2, y + st * 5 + sa * 2),
                               (x - ct * 5 + ca * 2, y - st * 5 + sa * 2), (x - ct * 5 - ca * 2, y - st * 5 - sa * 2)]).mask()
            sp.layer(m, IRON, flat=True, bias=1.7, ol=IRON[0])
    r.flatplate('fx', sp, 0, 0, 0)
    # four hooks: thick curved iron, tips curled toward the centre, a bright barb and a rust ring
    hm = Mat(IRON, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (.7 if f in ('front', 'left') else -.3) + (-.8 if j == 0 else 0))
    for k, a in enumerate((45, 135, 225, 315)):
        x, z = (rad + 5) * math.cos(math.radians(a)), -(rad + 5) * math.sin(math.radians(a))
        chain(r, 'fx', f'hk{k}', (x, 1, z), a + 90, [(3, 4), (3, 4), (2, 3), (2, 3), (2, 3)], [0, -10, -24, -36, -40], hm, plane='x')
        r.box('fx', x - 2, 5, z - 2, 4, 2, 4, Mat(RUST, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 2) * .6))
    return r


@prop('draugr', 'grave_spike')
def draugr_grave_spike(r):
    r.bone('fx', 'root', (0, 0, 0))
    soil = Mat(EARTH, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 8) * .9, face={**FACE_LV, 'top': .9})
    for (x, z, w, d, h) in [(-12, -10, 24, 20, 1), (-9, -8, 18, 15, 2), (-6, -5, 12, 10, 3)]:
        r.box('fx', x, 0, z, w, h, d, soil)
    # torn slabs of earth heaved up around the spear
    for k, (x, z, w, h, d, rx, rz, ry) in enumerate([(-9, 2, 7, 11, 4, 14, 24, 20), (5, 3, 7, 9, 4, -10, -26, -10), (-3, -9, 8, 8, 4, -26, 6, 4),
                                                       (7, -5, 5, 7, 4, -14, -20, 50), (-10, -4, 5, 6, 3, 8, 18, 80)]):
        b = B(r, f'slab{k}', 'fx', (x + w / 2, 2, z + d / 2), (rx, ry, rz))
        r.box(b, x, 2, z, w, h, d, Mat(EARTH, mid=2 + k % 2, detail=lambda f, i, j, W, H, k=k: blot(i, j, 2, k) * .8 + (1 if (f == T and (i + j) % 3 == 0) else 0)))
        r.box(b, x - .5, 2 + h, z, w + 1, 1, d, Mat(MOSS, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 2, 1) * .7))
    # the rusted spearhead pushed through: a leaf blade with a ridge, riveted socket, blood at the tip
    w, h = 11, 40
    spear = Mk(w, h).poly([(5.5, 0), (7.6, 5), (10.4, 14), (10.4, 19), (8, 23), (6.6, 25), (6.6, 40), (4.4, 40), (4.4, 25), (3, 23), (.6, 19), (.6, 14), (3.4, 5)])
    mask = spear.mask()
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.where(xx == 5, 1.4, np.where(xx < 5, .6, -.7)) * (yy < 25)
    sp = shaded(w, h, mask, IRON, R=3, bias=.7, adj=adj, ol=IRON[0], lo=.2, hi=.95)
    for y in range(h):
        for x in range(w):
            if mask[y, x] and blot(x, y, 3, 17) > .05 and y > 6 and sp.rgb[y, x].tolist() != list(IRON[0]): sp.rgb[y, x] = RUST[2 + (x + y) % 3]
    for y in range(26, 38): sp.paint([(5, y)], RUST[4] if y % 3 else RUST[3], 0)
    for (x, y) in [(5, 1), (5, 2), (5, 3), (4, 5)]: sp.paint([(x, y)], IRON[5], .3)
    for (x, y) in [(5, 4), (6, 6), (5, 8), (5, 10)]: sp.paint([(x, y)], GORE[3], 0)
    g = B(r, 'spear', 'fx', (0, 2, 0), (0, 0, 9))
    for q in range(2):
        b = B(r, f'sp{q}', g, (0, 2, 0), (0, 90 * q, 0))
        r.slab(b, sp, 0, 2, 0, n=2 if q else 3)
    # bones thrown up with the earth: a femur, a rib and a skull
    for k, (x, z, ry, rz, l) in enumerate([(8, 7, 30, 38, 13), (-9, 6, 200, 26, 10)]):
        b = B(r, f'bone{k}', 'fx', (x, 2, z), (0, ry, rz))
        bd = Mat(BONE, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: -.6 if (i + j * 2) % 7 == 0 else 0)
        r.box(b, x - 1, 2, z - 1, 2, l, 2, bd)
        r.box(b, x - 2, 2 + l - 1, z - 1.5, 4, 3, 3, bd)
        r.box(b, x - 2, 1, z - 1.5, 4, 3, 3, bd)
    sk = B(r, 'skull', 'fx', (-6, 3, -7), (10, -25, 8))
    def skin(f, i, j, W, H):
        if f == 'front' and ((2 <= i <= 3 or W - 4 <= i <= W - 3) and 2 <= j <= 3): return (BONE[0], 0)
        if f == 'front' and j == 5 and i % 2 == 0: return (BONE[1], 0)
        return (.6 if f == T else 0)
    r.box(sk, -9, 2, -10, 6, 5, 6, Mat(BONE, mid=3, detail=skin, bevel=True))
    return r


@prop('draugr', 'tombstone')
def draugr_tombstone(r):
    r.bone('fx', 'root', (0, 0, 0))
    soil = Mat(EARTH, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 2) * .9, face={**FACE_LV, 'top': .9})
    for (x, z, w, d, h) in [(-11, -8, 22, 18, 1), (-9, -6, 18, 14, 2), (-7, -4, 14, 10, 3)]:
        r.box('fx', x, 0, z, w, h, d, soil)
    tilt = r.bone('tilt', 'fx', (0, 2, 0))
    stone = ramp('14161a', '2c3036', '4a5058', '727a80', '9aa2a8')

    def face(f, i, j, W, H, ):
        d = (.5 if f == 'front' else 0)
        if f == 'front':
            # a carved cross and a hairline crack, moss climbing from the bottom corners
            cx = W // 2
            if (i == cx or i == cx - 1) and 5 <= j <= 17: return (stone[1], 0)
            if 9 <= j <= 10 and cx - 3 <= i <= cx + 2: return (stone[1], 0)
            if i == cx - 2 and 12 <= j <= 17 and False: return (stone[1], 0)
            if (i + 2 * j) % 29 == 0 and j > 8: d -= 1.4
            if blot(i, j, 3, 4) > .2 and j > H - 8: return (MOSS[2 + (i + j) % 2], 0)
            if j > H - 3 and (i + j) % 3: return (MOSS[3], 0)
        d += blot(i, j, 2, 8) * .4
        return d
    b = Mat(stone, mid=2, detail=face, vgrad=.3)
    r.box(tilt, -8, 2, -2.5, 16, 14, 5, b)
    r.box(tilt, -7, 16, -2.5, 14, 2, 5, b)
    r.box(tilt, -5, 18, -2.5, 10, 2, 5, b)
    r.box(tilt, -3, 20, -2.5, 6, 1, 5, b)
    # a skull set on the shoulder of the stone, and a rusted blade rammed through the base
    def skin(f, i, j, W, H):
        if f == 'front' and ((1 <= i <= 2 or W - 3 <= i <= W - 2) and 2 <= j <= 3): return (BONE[0], 0)
        if f == 'front' and j == H - 1 and i % 2 == 1: return (BONE[1], 0)
        return 0
    r.box(tilt, -3, 21, -2.5, 6, 5, 5, Mat(BONE, mid=3, detail=skin))
    r.box(tilt, -2, 21, -1.5, 4, 1, 3, Mat(BONE, mid=2))
    cs = B(r, 'sword', 'fx', (6, 2, -5), (12, 0, -28))
    r.box(cs, 5, 2, -5.5, 2, 15, 1, Mat(IRON, mid=3, detail=lambda f, i, j, W, H: 1 if i == 0 and f == 'front' else 0))
    r.box(cs, 3, 17, -6, 6, 1, 2, Mat(RUST, mid=2))
    r.box(cs, 5.5, 18, -5.5, 1, 4, 1, Mat(RUST, mid=1))
    # grave moss clumps and a few flowers of bone dust at the foot
    for k, (x, z) in enumerate([(-9, 4), (8, 3), (-2, 5)]):
        r.box('fx', x - 2, 3, z - 1, 4, 2, 3, Mat(MOSS, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 2, 7) * .9))
    r.motion(tilt, 3.0, sway(.8, 2), (0, 0, 7))
    return r


@prop('draugr', 'banner')
def draugr_banner(r):
    r.bone('fx', 'root', (0, 0, 0))
    stone = ramp('14161a', '2c3036', '4a5058', '727a80', '9aa2a8')
    rock = Mat(stone, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 5) * .9, face={**FACE_LV, 'top': .9})
    for (x, z, w, d, h) in [(-11, -9, 22, 18, 3), (-8, -6, 16, 12, 3), (-5, -4, 10, 8, 2)]:
        r.box('fx', x, 0, z, w, h, d, rock)
    skullc = Mat(BONE, mid=3, detail=lambda f, i, j, W, H: (BONE[0], 0) if f == 'front' and j in (2, 3) and (i in (1, 2) or i in (W - 3, W - 2)) else 0)
    r.box('fx', -9, 3, 3, 4, 3, 4, skullc)
    # pole: dark oak with iron bands, a crosspiece, a spear finial
    wood = ramp('100a06', '2a1a0e', '46301a', '66482a', '8a6a3c')
    grain = lambda f, i, j, W, H: (.5 if f == 'front' else -.3) + (-.7 if (i * 2 + j // 4) % 5 == 0 else 0)
    r.column('fx', 0, 5, 0, 3, 32, Mat(wood, mid=2, detail=grain, vgrad=.3))
    for up in (9, 22, 34):
        r.column('fx', 0, up, 0, 4, 2, Mat(IRON, mid=3))
    cross = r.bone('cross', 'fx', (0, 34, 0))
    r.box(cross, -9, 32, -1, 18, 2, 2, Mat(wood, mid=2, detail=grain))
    r.box(cross, -10, 31.5, -1.5, 2, 3, 3, Mat(IRON, mid=3))
    r.box(cross, 8, 31.5, -1.5, 2, 3, 3, Mat(IRON, mid=3))
    # finial
    w, h = 7, 13
    fin = poly_spr(w, h, [(3.5, 0), (6, 6), (5, 9), (5, 13), (2, 13), (2, 9), (1, 6)], IRON, R=2, bias=.8, ol=IRON[0])
    fin.paint([(3, 2), (3, 3), (3, 4)], IRON[5], 0)
    for q in range(2):
        b = B(r, f'fin{q}', 'fx', (0, 37, 0), (0, 90 * q, 0))
        r.slab(b, fin, 0, 37, 0, n=1)
    # cloth: a torn standard, two layers back to back, a skull emblem; sways in the wind
    cw, ch = 17, 24
    cm = Mk(cw, ch)
    cm.poly([(0, 0), (17, 0), (17, 17), (15.5, 20), (14, 17), (12, 24), (10, 18), (8, 22), (6, 17), (4, 23), (2, 17), (0, 20)])
    cm.erase([(10, 6), (13, 7), (11, 9)]).erase([(3, 12), (5, 11), (5, 14)])
    cmask = cm.mask()
    yy, xx = np.mgrid[0:ch, 0:cw]
    fold = ((xx * 2 + (yy // 4)) % 6 == 0) * -.55 + (xx % 6 == 1) * .35
    cl = shaded(cw, ch, cmask, CLOTH, R=2, bias=1.2, vgrad=.4, adj=fold, ol=CLOTH[0], lo=.25, hi=.9)
    # the emblem: a pale skull with dark sockets and a jaw
    sk = ['.XXXXX.', 'XXXXXXX', 'X..X..X', 'X..X..X', 'XXXXXXX', '.XXXXX.', '..X.X..', '.XXXXX.']
    for j, row in enumerate(sk):
        for i, c in enumerate(row):
            if c == 'X': cl.paint([(5 + i, 5 + j)], BONE[4] if j < 5 else BONE[3], 0)
            else: cl.paint([(5 + i, 5 + j)], CLOTH[0] if 0 < i < 6 and 2 <= j <= 3 else cl.rgb[5 + j, 5 + i], 0)
    for x in range(0, cw): cl.paint([(x, 0)], CLOTH[1], 0)
    hang = r.bone('cloth', cross, (-8, 34, 0))
    r.motion(hang, 4.0, combo(sway(5, 0, 0), sway(3, 2, .25)))
    r.plate(hang, cl, 0, 33 - ch, 0, 1)
    back = Spr(cw, ch)
    back.a, back.rgb, back.g = cl.a.copy(), (cl.rgb * .78).astype(np.uint8), cl.g
    r.plate(hang, back, 0, 33 - ch, 1, 1)
    return r


@prop('draugr', 'cleave_arc', 'sweep')
def draugr_cleave_arc(r):
    r.bone('fx', 'root', (0, 0, 0))
    w, h = 52, 24
    pts_o, pts_i = [], []
    n = 40
    for k in range(n + 1):
        t = k / n
        s = math.sin(math.pi * t)
        notch = (1.4 if k % 4 in (1, 2) else 0) * min(1, s * 3)
        yo = 22 - 19 * s ** .85 - notch
        yi = yo + .6 + 12 * s ** .8 + notch * .3
        x = 1 + 50 * t
        pts_o.append((x, yo))
        pts_i.append((x, min(23.5, yi)))
    pts = pts_o + pts_i[::-1]
    # hooked tips curl up at both ends
    mask = Mk(w, h).poly(pts).mask()
    yy, xx = np.mgrid[0:h, 0:w]
    adj = ((xx + yy) % 7 == 0) * -.5 + ((xx * 3 + yy) % 11 == 0) * .4
    sp = shaded(w, h, mask, RUST, R=4, bias=.9, vgrad=-.4, adj=adj, ol=RUST[0], lo=.2, hi=.95)
    glow_edge(sp, mask, IRON[5], .8)
    low = [(x, y) for y in range(h - 1) for x in range(w) if mask[y, x] and (y + 2 >= h or not mask[y + 2, x]) and not (y + 1 >= h or not mask[y + 1, x])]
    sp.paint(low, RUST[5], .55)
    # a smear of old blood along the middle
    for x in range(14, 40):
        y = int(22 - 19 * math.sin(math.pi * (x - 1) / 50) ** .85) + 3
        if 0 <= y < h and mask[y, x] and x % 3: sp.paint([(x, y)], GORE[3], 0)
    g = r.bone('arc', 'fx', (0, 14, 0))
    r.slab(g, sp, 0, 14 - 12, 0, n=3, inset=1)
    return r


@prop('draugr', 'grave_hand')
def draugr_grave_hand(r):
    r.bone('fx', 'root', (0, 0, 0))
    soil = Mat(EARTH, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 11) * .9, face={**FACE_LV, 'top': .9})
    for (x, z, w, d, h) in [(-12, -9, 24, 18, 1), (-9, -7, 18, 14, 2), (-7, -5, 14, 10, 3)]:
        r.box('fx', x, 0, z, w, h, d, soil)
    for k, (x, z, w, h, d, rx, rz) in enumerate([(-10, 1, 6, 6, 4, 12, 28), (6, 0, 6, 5, 4, -10, -30), (-2, 6, 7, 5, 4, 30, 6)]):
        b = B(r, f'clod{k}', 'fx', (x + 3, 3, z + 2), (rx, k * 50, rz))
        r.box(b, x, 3, z, w, h, d, Mat(EARTH, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 3) * .8 + (1 if f == T and (i + j) % 2 else 0)))
    bone = Mat(BONE, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (-.7 if (i * 3 + j) % 9 == 0 else 0) + (.4 if f == 'front' else 0))
    arm = r.bone('arm', 'fx', (0, 3, 0))
    r.motion(arm, 4.0, sway(2.5, 2, 0), (-8, 0, 8))
    # radius and ulna, the knob of the elbow in the soil
    r.box(arm, -2.4, 2, -1.2, 2, 14, 2, bone)
    r.box(arm, .4, 2, -1.2, 2, 14, 2, bone)
    r.box(arm, -3, 2, -2, 6, 3, 4, bone)
    # a rusted bracer and the wrist
    wr = r.bone('wrist', arm, (0, 16, 0))
    rust = Mat(RUST, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: (1 if (i + j) % 4 == 0 else 0) + (-.6 if j == H - 1 else 0))
    r.box(wr, -4, 12, -3, 8, 3, 6, rust)
    r.box(wr, -4.5, 13, -.5, 1, 2, 1, Mat(IRON, mid=4))
    r.motion(wr, 3.0, sway(5, 2, .3), (-14, 0, 0))
    r.box(wr, -5.5, 15, -2.5, 11, 3, 5, bone)           # the palm
    # five fingers: three joints each, hooked into claws; a thumb to the side
    fm = Mat(BONE, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (-.7 if j == 0 else (.5 if f == 'front' else 0)))
    for k, (x, fan, l1, bend) in enumerate([(-5, -24, 7, 26), (-1.6, -8, 9, 30), (1.8, 8, 9, 30), (5.2, 24, 7, 26)]):
        segs = [(2, l1), (2, 6), (1, 5)]
        names = chain(r, wr, f'f{k}', (x, 18, -.5), 0, segs, [-6, bend, bend + 14], fm, plane='x', tilt=(0, fan),
                      anim=lambda j, n, k=k: (2.4 + k * .3, sway(5 + j * 3, 0, k * .17)))
    chain(r, wr, 'thumb', (-5.5, 16, 0), 270, [(2, 5), (2, 5), (1, 4)], [40, 30, 16], fm, plane='x', anim=lambda j, n: (3.0, sway(4, 0, .3)))
    return r


# ================================================================================================================ FROSTFANG
def _ice_mat(mid=3, band=6, glowline=False, frost_top=True):
    """Faceted ice: diagonal bands of tone, a bright bevel, white rime on top faces."""
    def detail(f, i, j, W, H):
        d = 0
        if f in ('front', 'back', 'left', 'right'):
            d += .7 if (i + j * 2) % band < 2 else (-.4 if (i + j * 2) % band == band - 1 else 0)
        if f == T and frost_top: return (RIME[3 + (i + j) % 2], 0)
        if glowline and f != T and (i * 2 + j) % 11 == 0: return (GLAC[5], .7)
        return d
    return Mat(GLAC, mid=mid, detail=detail, vgrad=.5)


@prop('frost', 'claw', 'sweep')
def frost_claw(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 44, 36
    sp = Spr(W, H)
    specs = [(-13, 30, 8, 5), (0, 36, 9, 5), (13, 30, 8, 5)]     # centre x offset, length, top width, shear
    for k, (dx, L, w0, shear) in enumerate(specs):
        cx = W / 2 + dx
        left, right = [], []
        n = 24
        for q in range(n + 1):
            t = q / n
            y = 1 + L * t
            wd = w0 * (1 - t) ** .75 + .4
            xm = cx + shear * (t - .35) + 5.5 * math.sin(math.pi * t)
            left.append((xm - wd / 2, y))
            right.append((xm + wd / 2, y))
        pts = left + right[::-1]
        m = Mk(W, H).poly(pts).mask()
        # frost spikes along the outer side
        for q in (5, 10, 15):
            t = q / n
            xo, yo = right[q]
            sgn = 1
            m2 = Mk(W, H).poly([(xo, yo - 1.2), (xo + sgn * 4.2, yo + 1.6), (xo, yo + 2.0)]).mask()
            m |= m2
        yy, xx = np.mgrid[0:H, 0:W]
        # facets: the left half of each claw lit, the right shadowed, a bright ridge down the middle
        ridge = np.zeros((H, W), bool)
        for q in range(n):
            xm = (left[q][0] + right[q][0]) / 2
            ridge[int(left[q][1]), int(round(xm))] = True
        adj = np.zeros((H, W))
        cxs = np.array([(left[min(n, max(0, int((y - 1) / max(1, L) * n)))][0] + right[min(n, max(0, int((y - 1) / max(1, L) * n)))][0]) / 2 for y in range(H)])
        adj += np.where(xx < cxs[:, None] - .4, .9, np.where(xx > cxs[:, None] + .4, -.7, 1.8))
        sp.layer(m, GLAC, R=2, bias=1.2, adj=adj, lo=.2, hi=.95, ol=GLAC[1])
        # the leading tip burns white
        for q in range(n - 3, n + 1):
            for xx_ in (int(round((left[q][0] + right[q][0]) / 2)),):
                sp.paint([(xx_, int(left[q][1]))], RIME[4], .9)
        for q in range(1, n - 2, 3):
            sp.paint([(int(round(left[q][0])) + 1, int(left[q][1]))], GLAC[5], .7)
    g = r.bone('claws', 'fx', (0, 18, 0))
    r.slab(g, sp, 0, 18 - 18, 0, n=3, inset=1)
    return r


@prop('frost', 'ice_lance', 'fly')
def frost_ice_lance(r):
    r.bone('fx', 'root', (0, 0, 0))
    segs = [(1, 1, 5, -17), (3, 3, 6, -13), (5, 5, 8, -7), (6, 6, 9, 0), (7, 7, 3, 8)]    # w, h, d, z
    for k, (w, h, d, z) in enumerate(segs):
        for q in range(2):
            b = B(r, f'seg{k}_{q}', 'fx', (0, 6, 0), (0, 0, 45 * q))
            r.box(b, -w / 2, 6 - h / 2, z, w, h, d, _ice_mat(mid=3 + (k % 2), band=5 + k % 3, glowline=(k >= 2)))
    r.box('fx', -.5, 5.5, -19, 1, 1, 3, Mat(RIME, mid=4, flat=True, glow=.9, bevel=False))
    # rime feathers streaming from the rear, splayed around the axis
    fm = Mk(18, 12)
    fm.poly([(18, 3.5), (13, .8), (11, 4), (6, 0), (5, 4.4), (0, 5.6), (4.4, 7), (5.5, 11.6), (11, 8), (13, 11.4), (18, 9)])
    fs = shaded(18, 12, fm.mask(), RIME, R=1, bias=1.0, ol=RIME[1])
    for (x, y) in [(17, 5), (16, 5), (15, 6)]: fs.paint([(x, y)], GLAC[5], .8)
    for k, roll in enumerate((0, 45, 90, 135)):
        b = B(r, f'fea{k}', 'fx', (0, 6, 0), (0, 90, roll))
        r.slab(b, fs, -17, 6 - 6, 0, n=1)
    # a glinting ring of ice around the head
    for q in range(2):
        b = B(r, f'ring{q}', 'fx', (0, 6, 0), (0, 0, 45 * q))
        r.box(b, -5, 3.5, -9, 10, 5, 2, _ice_mat(mid=4, band=4)) if False else None
    return r


@prop('frost', 'rime_wolf')
def frost_rime_wolf(r):
    r.bone('fx', 'root', (0, 0, 0))
    for (x, z, w, d, h) in [(-13, -10, 26, 20, 2), (-10, -8, 20, 16, 3)]:
        r.box('fx', x, 0, z, w, h, d, Mat(RIME, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 12) * .5, face={**FACE_LV, 'top': .9}))
    for k, (x, z, w, h, rx, rz) in enumerate([(-10, 2, 4, 12, 8, 20), (8, 3, 4, 10, -6, -22), (-4, -9, 4, 9, -20, 6), (9, -6, 3, 8, -12, -10)]):
        b = B(r, f'shard{k}', 'fx', (x, 3, z), (rx, k * 60, rz))
        r.box(b, x - w / 2, 3, z - w / 2, w, h, w, _ice_mat(mid=4, band=4))
    # the howling wolf in profile (facing -z): arched neck, head thrown back, muzzle to the sky, jaw open; a carved ice slab
    K = .7
    W, H = int(46 * K) + 1, int(54 * K) + 1
    m = MkS(W, H, K)
    m.poly([(0, 54), (0, 36), (5, 29), (9, 24), (12, 19), (15, 15), (21, 13), (28, 11), (35, 8), (41, 3), (43, 5), (38, 13), (33, 17), (31, 21), (27, 25), (26, 32), (28, 40), (27, 54)])
    m.poly([(28, 19), (35, 16), (42, 11), (42.8, 13.2), (36, 19.4), (31, 22.4)])                                      # lower jaw
    m.poly([(21, 13), (20, 3), (28, 10)])                                                                               # ear
    m.poly([(16, 16), (13, 7), (21, 13)])                                                                              # far ear
    m.poly([(12, 24), (3, 22), (9, 29)]).poly([(7, 31), (0, 33), (6, 37)])                                            # two spikes of mane
    mask = m.mask()
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.where(((xx + yy) % 7) < 2, .9, 0) + np.where(((xx - yy) % 11) == 0, -.6, 0) + np.where(xx < 8, -.3, 0)
    sp = shaded(W, H, mask, GLAC, R=3, bias=1.3, adj=adj, vgrad=.3, ol=GLAC[0], lo=.2, hi=.95)
        # white rime on the back edge, a glowing eye, fangs, a cold breath line
    for y in range(H):
        for x in range(W):
            if mask[y, x] and (y == 0 or not mask[y - 1, x]) and x > 3: sp.rgb[y, x] = RIME[3 + (x % 2)]
    sp.paint(sc(K, [(26, 14), (27, 14)]), GLAC[5], 1.)
    sp.paint(sc(K, [(25, 14)]), GLAC[4], .5)
    for x in range(32, 41, 3): sp.paint(sc(K, [(x, int(15 - (x - 32) * .5) + 2)]), RIME[4], 0)
    for x in range(33, 41, 3): sp.paint(sc(K, [(x, int(18.5 - (x - 33) * .55) - 1)]), RIME[4], 0)
    sp.paint(sc(K, [(2, 25), (10, 21)]), GLAC[5], .4)
    body = r.bone('body', 'fx', (0, 3, 0))
    r.motion(body, 5.0, sway(1.5, 0, 0))
    hb = B(r, 'prof', body, (0, 3, 0), (0, 90, 0))
    r.slab(hb, sp, 0, 3, 0, n=4, inset=1)
    # a broad chest of ice and a ruff of spikes facing the viewer
    ch = MkS(11, 15, .7).poly([(0, 22), (1, 12), (3, 5), (8, 0), (13, 5), (15, 12), (16, 22), (12, 17), (8, 22), (4, 17)]).mask()
    g2 = np.mgrid[0:15, 0:11]
    cs = shaded(11, 15, ch, GLAC, R=3, bias=1.4, adj=(((g2[1] + g2[0]) % 6) < 2) * .8, ol=GLAC[1])
    cb = B(r, 'ruff', body, (0, 3, -3), (0, 0, 0))
    r.slab(cb, cs, 0, 3, -2, n=3)
    r.box(body, -5, 3, -2, 10, 10, 10, _ice_mat(mid=3, band=6))
    # breath of frost drifting from the muzzle
    for k, (dz, up, dur) in enumerate([(-16, 42, 3.0), (-18, 46, 4.0), (-14, 49, 5.0)]):
        puff = r.bone(f'puff{k}', 'fx', (0, up, dz))
        r.motion(puff, dur, combo(sway(10, 0, k * .2), sway(6, 2, k * .3)))
        r.box(puff, -1, up - 1, dz - 1, 2, 2, 2, Mat(RIME, mid=4, face={f: 0 for f in FACE_LV}, glow=.8, bevel=False))
    return r


def _snow_sprite(S=35):
    c = (S - 1) / 2.
    m = np.zeros((S, S), bool)
    mm = Mk(S, S)
    for a in range(6):
        ang = math.radians(a * 60 - 90)
        ca, sa = math.cos(ang), math.sin(ang)
        R = c - 1.2
        mm.line([(c, c), (c + ca * R, c + sa * R)], 3.4)
        for (f, L, wd) in ((.42, 7.5, 2.2), (.7, 5.0, 2.0)):
            bx, by = c + ca * R * f, c + sa * R * f
            for s_ in (-1, 1):
                ba = ang + s_ * math.radians(55)
                mm.line([(bx, by), (bx + math.cos(ba) * L, by + math.sin(ba) * L)], wd)
        # a diamond tip
        tx, ty = c + ca * R, c + sa * R
        px, py = -sa, ca
        mm.poly([(tx + ca * 2.6, ty + sa * 2.6), (tx + px * 2.2, ty + py * 2.2), (tx - ca * 3, ty - sa * 3), (tx - px * 2.2, ty - py * 2.2)])
    mm.ellipse(c, c, 4.6, 4.6)
    mask = mm.mask()
    sp = shaded(S, S, mask, GLAC, R=2, bias=1.4, lo=.2, hi=.95, ol=GLAC[1])
    for a in range(6):
        ang = math.radians(a * 60 - 90)
        for t in np.linspace(2, c - 4, 14):
            x, y = int(round(c + math.cos(ang) * t)), int(round(c + math.sin(ang) * t))
            sp.paint([(x, y)], RIME[4], .6)
    core = Mk(S, S).ellipse(c, c, 2.4, 2.4).mask()
    sp.layer(core, GLAC, flat=True, bias=3.6, outline=False, glow=core)
    return sp


@prop('frost', 'snowflake')
def frost_snowflake(r):
    r.bone('fx', 'root', (0, 0, 0))
    snow = Mat(RIME, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 5) * .5, face={**FACE_LV, 'top': .9})
    for (x, z, w, d, h) in [(-9, -7, 18, 14, 2), (-6, -5, 12, 10, 3)]:
        r.box('fx', x, 0, z, w, h, d, snow)
    for k, (x, z, h, rx, rz) in enumerate([(-5, 1, 11, 6, 16), (4, -2, 9, -8, -18), (0, 4, 7, 12, 4)]):
        b = B(r, f'stem{k}', 'fx', (x, 3, z), (rx, k * 70, rz))
        r.box(b, x - 1.5, 3, z - 1.5, 3, h, 3, _ice_mat(mid=4, band=4))
    spr = _snow_sprite(35)
    top = r.bone('flake', 'fx', (0, 25, 0))
    r.motion(top, 6.0, sway(4, 0, 0))
    for q in range(2):
        grp = B(r, f'fg{q}', top, (0, 25, 0), (0, 90 * q, 0))
        spin_b = r.bone(f'fs{q}', grp, (0, 25, 0))
        r.motion(spin_b, 9.0, spin(2, 1, 1 if q == 0 else -1))
        r.slab(spin_b, spr, 0, 25 - 17, 0, n=3)
    return r


@prop('frost', 'ice_block')
def frost_ice_block(r):
    r.bone('fx', 'root', (0, 0, 0))
    snow = Mat(RIME, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 15) * .5, face={**FACE_LV, 'top': .9})
    for (x, z, w, d, h) in [(-15, -13, 30, 26, 2), (-13, -11, 26, 22, 2)]:
        r.box('fx', x, 0, z, w, h, d, snow)

    def block(f, i, j, W, H):
        base = GLAC[3] if f == T else GLAC[2] if f in ('front', 'left') else GLAC[1] if f != 'bottom' else GLAC[0]
        if f == T: return (RIME[3 + (i + j) % 2], 0)
        if f == 'bottom': return (GLAC[0], 0)
        # a bright bevel frame, a deep inner pane, a frozen figure inside, hairline cracks
        edge = min(i, j, W - 1 - i, H - 1 - j)
        if edge == 0: return (GLAC[4], 0)
        if edge == 1: return (GLAC[3], 0)
        u, v = (i - 2) / max(1, W - 5), (j - 2) / max(1, H - 5)
        fig = (((u - .5) ** 2 + ((v - .27) * 1.1) ** 2) < .011) or (.36 < u < .64 and .34 < v < .72) or (.24 < u < .76 and .36 < v < .5) \
            or ((.36 < u < .48 or .52 < u < .64) and .72 <= v < .92)
        if fig and f in ('front', 'back'):
            return (GLAC[0] if (i + j) % 4 else GLAC[1], 0)
        d = (i * 2 + j) % 13
        if d == 0 and f != 'bottom' and 3 < edge: return (RIME[4], .6)
        tone = 2 if f in ('front', 'left') else 1
        if edge == 2: tone += 1
        return (GLAC[tone + ((i + j * 3) % 9 == 0)], 0)
    cube = Mat(GLAC, mid=2, detail=block, bevel=False)
    r.box('fx', -10, 2, -10, 20, 22, 20, cube)
    # chipped corner blocks and a crown of broken ice spikes on top
    r.box('fx', -10, 22, -10, 6, 4, 6, _ice_mat(mid=3, band=4))
    r.box('fx', 5, 22, 3, 5, 3, 6, _ice_mat(mid=3, band=6))
    for k, (x, z, w, h, rx, rz) in enumerate([(-5, -2, 5, 9, -10, 14), (3, 1, 4, 12, 8, -16), (-1, 5, 4, 7, 20, 6), (6, -6, 3, 6, -18, -10)]):
        b = B(r, f'cr{k}', 'fx', (x, 22, z), (rx, k * 70, rz))
        r.box(b, x - w / 2, 22, z - w / 2, w, h, w, _ice_mat(mid=4, band=4, glowline=True))
        r.box(b, x - w / 4, 22 + h, z - w / 4, max(1, w // 2), 3, max(1, w // 2), Mat(RIME, mid=4, flat=True, glow=.5, bevel=False))
    return r


@prop('frost', 'boulder')
def frost_boulder(r):
    r.bone('fx', 'root', (0, 0, 0))
    for (x, z, w, d, h) in [(-13, -10, 26, 20, 1), (-10, -8, 20, 16, 2)]:
        r.box('fx', x, 0, z, w, h, d, Mat(RIME, mid=3, detail=lambda f, i, j, W, H: blot(i, j, 2, 12) * .5, face={**FACE_LV, 'top': .9}))
    def rockf(f, i, j, W, H):
        if f == T: return (RIME[3 + ((i + j) % 2)], 0)
        if j < H * .22 and blot(i, j, 3, 9) > -.3: return (RIME[2 + (i % 2)], 0)       # the rime crust on the shoulders
        return blot(i, j, 2, 3) * .9 + (.6 if (i + 2 * j) % 11 == 0 else 0)
    rock = Mat(CRAG, mid=2, vgrad=.4, detail=rockf)
    bits = [(-10, 1, 20, 13, 18, 0, 0, 0), (4, 1, 10, 11, 13, 4, 50, 8), (-14, 1, 8, 10, 11, 0, 30, -8), (-7, 12, 13, 9, 13, 8, 20, 10), (-2, 19, 8, 7, 8, -8, 60, -6)]
    for k, (x, up, w, h, d, rx, ry, rz) in enumerate(bits):
        b = B(r, f'rk{k}', 'fx', (x + w / 2, up, 0), (rx, ry, rz))
        r.box(b, x, up, -d / 2, w, h, d, rock)
    # long icicles hanging from the overhangs
    for k, (x, z, up, l) in enumerate([(-8, -9, 14, 8), (-3, -9, 14, 10), (3, -7, 12, 7), (8, -4, 11, 9), (-12, 0, 11, 7), (8, 5, 11, 8), (0, 8, 14, 9), (-8, 8, 13, 6)]):
        chain(r, 'fx', f'ic{k}', (x, up, z), k * 40, [(3, max(2, l // 2)), (2, max(2, l // 3)), (1, 3)], [0, 0, 0], _ice_mat(mid=4, band=3, frost_top=False), tilt=(180, 0))
    for k, (x, z, up, h) in enumerate([(-3, -1, 26, 7), (2, 2, 20, 5)]):
        b = B(r, f'cr{k}', 'fx', (x, up, z), (8 - k * 14, k * 70, -10 + k * 18))
        r.box(b, x - 1.5, up, z - 1.5, 3, h, 3, _ice_mat(mid=4, band=3, glowline=True))
    return r


@prop('frost', 'ice_plate')
def frost_ice_plate(r):
    r.bone('fx', 'root', (0, 0, 0))
    def shell(w, h):
        m = Mk(w, h).poly([(0, h), (0, h * .55), (w * .1, h * .25), (w * .3, h * .06), (w * .5, 0), (w * .7, h * .06), (w * .9, h * .25), (w, h * .55), (w, h),
                           (w * .84, h * .72), (w * .68, h), (w * .5, h * .74), (w * .32, h), (w * .16, h * .72)])
        mask = m.mask()
        yy, xx = np.mgrid[0:h, 0:w]
        adj = np.where(((xx + yy * 2) % 7) < 2, .8, 0) + np.where(xx < w * .3, .6, 0)
        sp = shaded(w, h, mask, GLAC, R=3, bias=1.1, adj=adj, vgrad=.5, ol=GLAC[0])
        glow_edge(sp, mask, GLAC[5], .6)
        return sp
    big, small = shell(26, 17), shell(20, 13)
    mid = r.bone('plates', 'fx', (0, 12, 0))
    r.motion(mid, 4.0, combo(sway(6, 1, 0), sway(3, 2, .25)))
    def curved(name, sp, up, z, bend):
        half = sp.w // 2
        for side in (-1, 1):
            part = Spr(half, sp.h)
            sl = slice(0, half) if side < 0 else slice(sp.w - half, sp.w)
            part.a, part.rgb, part.g = sp.a[:, sl].copy(), sp.rgb[:, sl].copy(), sp.g[:, sl].copy()
            b = B(r, f'{name}{side}', mid, (0, up, z), (0, -side * bend, 0))
            r.slab(b, part, side * half / 2, up, z, n=3, inset=1)
    curved('big', big, 12, 0, 26)
    curved('sml', small, 4, 4, 26)
    for k, (x, h, ang) in enumerate([(-8, 8, 16), (0, 11, 0), (8, 8, -16)]):
        b = B(r, f'sp{k}', mid, (x, 28, 0), (0, 0, ang))
        r.box(b, x - 2, 27, -2, 4, h, 4, _ice_mat(mid=4, band=3, frost_top=False))
        r.box(b, x - 1, 27 + h, -1, 2, 3, 2, Mat(RIME, mid=4, flat=True, glow=.7, bevel=False))
    return r


# ================================================================================================================ MOONHOWL
def _crescent_mask(S, x, y, ang, R, inner, off):
    """A crescent seen on a S x S canvas: disc R at (x, y) minus a disc `inner` pushed `off` along ang (the horns open that way)."""
    a = Mk(S, S).circle(x, y, R).mask()
    b = Mk(S, S).circle(x + math.cos(ang) * off, y + math.sin(ang) * off, inner).mask()
    return a & ~b


def _glow_where(sp, thr):
    """Light every pixel whose tone is brighter than thr (spectral things shine from within)."""
    lum = sp.rgb.astype(float).sum(-1) / 3.
    sp.g[sp.a & (lum > thr)] = .85
    return sp


@prop('moonhowl', 'moon_wolf', 'fly')
def moonhowl_moon_wolf(r):
    r.bone('fx', 'root', (0, 0, 0))
    K = .64
    W, H = int(60 * K) + 1, int(38 * K) + 1
    m = MkS(W, H, K)
    m.poly([(45, 12), (48, 8), (53, 9), (58, 14), (59, 15.6), (53, 18.2), (48, 19), (45, 18)])                       # skull and muzzle
    m.poly([(45.5, 9), (47, 0), (52.5, 8)])                                                                       # near ear
    m.poly([(42, 11), (41, 2), (47, 9)])                                                                          # far ear
    m.poly([(46, 12), (42, 10), (36, 9), (28, 11), (18, 12), (12, 14), (10, 17), (14, 23), (22, 23), (30, 24), (38, 27), (45, 24), (47, 19)])
    m.poly([(38, 25), (43, 25), (51, 28), (56, 32), (54, 34.4), (48, 32.4), (41, 30), (37, 29)])                  # near foreleg reaching
    m.poly([(33, 25), (38, 25), (45, 31), (49, 35), (46, 36.6), (39, 33.4), (33, 29)])                            # far foreleg
    m.poly([(12, 17), (19, 17), (12, 27), (7, 33), (4, 32.4), (7, 26)])                                           # hind leg thrown back
    m.poly([(17, 22), (22, 22), (16, 30), (12, 36), (9, 35), (12, 29)])                                           # far hind leg
    m.poly([(11, 15), (6, 10), (1, 5), (0, 10), (3, 16), (9, 20), (11, 19)])                                      # the brush
    mask = m.mask()
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.where(yy < 14 * K, .5, 0) + (((xx * 2 + yy) % 7) < 2) * .45
    sp = shaded(W, H, mask, SILV, R=3, bias=2.1, vgrad=.2, adj=adj, ol=SILV[1], lo=.2, hi=.95)
    # flame-fur streaming back from the neck and spine
    mane = MkS(W, H, K)
    for k, (x, y) in enumerate([(41, 11), (36, 9.6), (31, 9.8)]):
        mane.poly([(x + 1, y + 2), (x - 4.2, y - 2.6), (x - 2, y + 4)])
    sp.layer(mane.mask() & ~mask, SILV, flat=True, bias=3.6, ol=SILV[2])
    # the hind end and the brush fray: every other pixel dies away toward the tail
    for y in range(H):
        for x in range(0, int(13 * K)):
            if sp.a[y, x] and (x + y) % 2 == 0 and (int(13 * K) - x) > 2 + (y % 2):
                sp.a[y, x] = False
    # eye, brow, a crescent on the shoulder and a bright nose
    sp.paint(sc(K, [(48, 12), (49, 12)]), (255, 255, 255), 1.)
    sp.paint(sc(K, [(48, 11)]), SILV[2], 0)
    sp.paint(sc(K, [(58, 14)]), SILV[0], 0)
    sp.paint(sc(K, [(35, 15), (34, 17), (35, 18)]), LAVN[5], 1.)
    sp.paint(sc(K, [(51, 17), (53, 17)]), SILV[5], 0)
    _glow_where(sp, 150)
    sp.g[sp.a] = np.maximum(sp.g[sp.a], .35)
    hb = B(r, 'body', 'fx', (0, 6, 0), (0, 90, 0))
    r.slab(hb, sp, -1, 6 - H / 2, 0, n=3, inset=1)
    # a ruff of fur at the chest, seen from the front: a flat sprite crossing the body
    ruff = MkS(10, 12, .68).poly([(0, 18), (1, 10), (3, 4), (7, 0), (11, 4), (13, 10), (14, 18), (10, 14), (7, 18), (4, 14)]).mask()
    rs_ = shaded(10, 12, ruff, SILV, R=2, bias=1.8, ol=SILV[2])
    _glow_where(rs_, 130)
    rb = B(r, 'ruff', 'fx', (0, 6, -9), (0, 0, 0))
    r.plate(rb, rs_, 0, 6 - 6, -9, 1)
    # two ribbons of the tail, swishing
    rib = MkS(18, 6, .7).poly([(26, 3), (18, 0), (10, 1), (4, 4), (0, 7), (5, 6.4), (11, 5), (18, 5), (26, 5)]).mask()
    rs = shaded(18, 6, rib, SILV, R=1, bias=2.2, ol=SILV[2])
    _glow_where(rs, 120)
    for q, (up, yaw) in enumerate(((8, 90 + 12), (3, 90 - 12))):
        b = r.bone(f'rib{q}', 'fx', (0, up, 17))
        r.motion(b, 1.4, sway(10, 0, q * .5), (0, yaw, 0))
        r.slab(b, rs, -9.5, up - 3, 0, n=1)
    return r


@prop('moonhowl', 'moon_ring', 'ground')
def moonhowl_moon_ring(r):
    r.bone('fx', 'root', (0, 0, 0))
    def ring_sprite(S, r1, r2, n, cres_r, band_lo=None):
        c = (S - 1) / 2.
        sp = Spr(S, S)
        yy, xx = np.mgrid[0:S, 0:S]
        rr = np.hypot(xx - c, yy - c)
        band = (rr >= r1) & (rr <= r2)
        sp.layer(band, SILV, R=1, bias=1.7, lo=.1, hi=.9, ol=SILV[1])
        sp.g[band] = .65
        for k in range(n):
            a = k * 2 * math.pi / n
            rad = r1 - cres_r - 1.2
            x, y = c + math.cos(a) * rad, c + math.sin(a) * rad
            cm = _crescent_mask(S, x, y, a + math.pi, cres_r, cres_r * .85, cres_r * .75)
            sp.layer(cm, SILV, flat=True, bias=3.4, outline=False, glow=cm)
        return sp, c
    outer, _ = ring_sprite(48, 20.4, 23.4, 8, 4.4)
    # paw marks between the crescents on the outer ring's inside
    paw = ['.X.X.', 'XXXXX', '.XXX.', '..X..']
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        x, y = 23.5 + math.cos(a) * 13.5, 23.5 + math.sin(a) * 13.5
        for j, row in enumerate(paw):
            for i, c_ in enumerate(row):
                if c_ == 'X': outer.paint_any([(int(x) - 2 + i, int(y) - 2 + j)], SILV[4], .9)
    inner, _ = ring_sprite(34, 12.6, 15.5, 6, 3.2)
    ob = r.bone('outer', 'fx', (0, 0, 0))
    r.motion(ob, 24.0, spin(1, 1, 1))
    r.flatplate(ob, outer, 0, 0, 0)
    ib = r.bone('inner', 'fx', (0, 1, 0))
    r.motion(ib, 18.0, spin(1, 1, -1))
    r.flatplate(ib, inner, 0, 1, 0)
    # a pale star-point at the very centre
    cs = Spr(7, 7)
    cs.layer(Mk(7, 7).poly([(3.5, 0), (4.4, 2.6), (7, 3.5), (4.4, 4.4), (3.5, 7), (2.6, 4.4), (0, 3.5), (2.6, 2.6)]).mask(), SILV, flat=True, bias=4, outline=False, glow=np.ones((7, 7), bool))
    r.flatplate('fx', cs, 0, 2, 0)
    return r


def _crescent_blade(W, H, thick, tip_up=2):
    pts_o, pts_i = [], []
    n = 44
    for k in range(n + 1):
        t = k / n
        s = math.sin(math.pi * t)
        yo = H - 2 - (H - 5) * s ** .9
        yi = yo + .5 + thick * s ** .85
        x = 1 + (W - 2) * t
        pts_o.append((x, yo))
        pts_i.append((x, min(H - .5, yi)))
    return pts_o + pts_i[::-1]


@prop('moonhowl', 'crescent', 'sweep')
def moonhowl_crescent(r):
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 50, 26
    # the trail: a longer, thinner, dithered ghost of the blade behind it
    tw, th = 56, 26
    tm = Mk(tw, th).poly(_crescent_blade(tw, th, 5.5)).mask()
    yy, xx = np.mgrid[0:th, 0:tw]
    tm &= ((xx + yy) % 2 == 0) | (yy % 3 == 0)
    ts = shaded(tw, th, tm, LAVN, R=1, bias=2.0, ol=LAVN[2])
    ts.g[ts.a] = .8
    mask = Mk(W, H).poly(_crescent_blade(W, H, 9.5)).mask()
    yy, xx = np.mgrid[0:H, 0:W]
    sp = shaded(W, H, mask, SILV, R=3, bias=1.5, vgrad=-.5, adj=(xx < W / 2) * .2, ol=SILV[1], lo=.2, hi=.95)
    glow_edge(sp, mask, SILV[5], .9)
    for y in range(H):
        for x in range(W):
            if mask[y, x] and sp.rgb[y, x].sum() > 480: sp.g[y, x] = .8
    # the pearl cradled in the curve
    pc = (W / 2 - .5, H - 2 - (H - 5) - 3 + 15.5)
    pm = Mk(W, H).circle(W / 2 - .5, 15.5, 3.2).mask()
    sp.layer(pm, SILV, R=3, bias=3.5, outline=False, glow=pm)
    sp.paint([(int(W / 2) - 2, 14), (int(W / 2) - 1, 14)], (255, 255, 255), 1.)
    g = r.bone('arc', 'fx', (0, 14, 0))
    r.slab(g, sp, 0, 14 - 13, 0, n=3, inset=1)
    r.plate(g, ts, 0, 14 - 13 + 1, 3.5, 1)
    return r


@prop('moonhowl', 'moonbeam')
def moonhowl_moonbeam(r):
    r.bone('fx', 'root', (0, 0, 0))
    S = 28
    c = (S - 1) / 2.
    base = Spr(S, S)
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - c, yy - c)
    band = (rr >= 11.2) & (rr <= 13.4)
    base.layer(band, SILV, R=1, bias=1.8, ol=SILV[1])
    base.g[band] = .7
    for k in range(8):
        a = k * math.pi / 4
        x, y = c + math.cos(a) * 8.4, c + math.sin(a) * 8.4
        cm = _crescent_mask(S, x, y, a + math.pi, 2.6, 2.2, 1.9)
        base.layer(cm, SILV, flat=True, bias=3.6, outline=False, glow=cm)
    r.flatplate('fx', base, 0, 0, 0)
    # the pale core and the veil: four crossed plates with vertical striations, thinning toward the top
    r.box('fx', -2, 1, -2, 4, 46, 4, Mat(SILV, mid=5, flat=True, glow=1., bevel=False))
    vh, vw = 48, 16
    for q in range(2):
        v = Spr(vw, vh)
        mk = np.zeros((vh, vw), bool)
        for y in range(vh):
            half = 3.2 + 4.2 * (y / vh) ** 1.4 if False else 7.0 - 3.5 * (y / vh) ** 1.2
            for x in range(vw):
                dx = abs(x - (vw - 1) / 2.)
                stripe = (x % 3 != 1) or (y % 4 < 2)
                top = y < 6 and (x + y) % 2
                mk[y, x] = dx <= half and stripe and not top
        v.layer(mk, SILV, flat=True, bias=3.2 - (q * .4), outline=False, glow=mk)
        for y in range(vh):
            for x in range(vw):
                if mk[y, x]:
                    v.rgb[y, x] = SILV[3 + ((x + y) % 3 == 0) + (y > vh * .6)] if abs(x - (vw - 1) / 2.) < 3 else SILV[2 + (y % 4 == 0)]
                    v.g[y, x] = .75
        b = B(r, f'veil{q}', 'fx', (0, 2, 0), (0, 90 * q, 0))
        r.plate(b, v, 0, 2, 0, 1)
    # motes of light spiralling up the column
    mote = Mat(SILV, mid=5, face={f: 0 for f in FACE_LV}, glow=1., bevel=False)
    for k, (rad, up, dur, sz) in enumerate([(7, 8, 5.0, 2), (8, 18, 7.0, 2), (6, 28, 6.0, 1), (9, 38, 8.0, 2), (7, 14, 9.0, 1), (8, 32, 4.0, 1)]):
        orb = r.bone(f'mote{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, combo(spin(1, 1, 1 if k % 2 else -1), sway(10, 0, k * .2)), (0, k * 60, 0))
        sub = r.bone(f'moteb{k}', orb, (rad, up, 0))
        r.motion(sub, 3.0 + k * .5, combo(sway(30, 2, k * .13), sway(30, 0, k * .29)))
        r.box(sub, rad - sz / 2, up - sz / 2, -sz / 2, sz, sz, sz, mote)
    return r


@prop('moonhowl', 'star_shard', 'fly')
def moonhowl_star_shard(r):
    r.bone('fx', 'root', (0, 0, 0))
    # a spindle of faceted silver at the heart: two crossed octagonal prisms tapering at both ends
    for k, (w, d, z) in enumerate([(2, 4, -10), (4, 5, -6), (6, 6, -1), (4, 5, 5), (2, 4, 9)]):
        for q in range(2):
            b = B(r, f'sp{k}_{q}', 'fx', (0, 8, 0), (0, 0, 45 * q))
            r.box(b, -w / 2, 8 - w / 2, z, w, w, d, Mat(SILV, mid=3 + (k % 2), vgrad=.5, glow_fn=lambda f, i, j, W, H: .5 if (i + j) % 3 == 0 else 0,
                                                         detail=lambda f, i, j, W, H: .9 if (i * 2 + j) % 5 < 2 else 0))
    S = 25
    c = 12
    outline = [(12, 0), (14.4, 9.6), (24, 12), (14.4, 14.4), (12, 24), (9.6, 14.4), (0, 12), (9.6, 9.6)]
    mask = Mk(S, S).poly(outline).mask()
    yy, xx = np.mgrid[0:S, 0:S]
    adj = np.where((yy < xx) & (yy < S - 1 - xx), 1.4, np.where((yy >= xx) & (yy < S - 1 - xx), .5, np.where((yy >= xx) & (yy >= S - 1 - xx), -.6, .1)))
    sp = shaded(S, S, mask, SILV, R=2, bias=1.6, adj=adj, ol=SILV[1], lo=.2, hi=.95)
    core = Mk(S, S).circle(12, 12, 3).mask()
    sp.layer(core, SILV, flat=True, bias=4.5, outline=False, glow=core)
    _glow_where(sp, 200)
    for q, roll in enumerate((0, 90)):
        b = B(r, f'star{q}', 'fx', (0, 8, 0), (0, 90, roll))
        r.slab(b, sp, 0, 8 - 12.5, 0, n=1)
    # a comet tail of fading blocks trailing behind
    for k, (w, d, z, tone, g) in enumerate([(5, 5, 12, 4, .9), (4, 5, 16, 3, .8), (3, 5, 20, 3, .7), (2, 4, 24, 2, .6), (1, 4, 27, 2, .5)]):
        r.box('fx', -w / 2, 8 - w / 2, z, w, w, d, Mat(SILV, mid=tone, face={f: 0 for f in FACE_LV}, glow=g, bevel=False,
                                                     detail=lambda f, i, j, W, H: .5 if (i + j) % 2 else -.3))
    return r


@prop('moonhowl', 'moon_disc')
def moonhowl_moon_disc(r):
    r.bone('fx', 'root', (0, 0, 0))
    # a silver crescent cradle on a stem and a base ring hold the full moon
    base = Mat(SILV, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: .8 if (i + j) % 4 == 0 else 0)
    r.box('fx', -7, 0, -7, 14, 2, 14, base)
    r.box('fx', -4, 2, -4, 8, 2, 8, base)
    r.box('fx', -1.5, 4, -1.5, 3, 8, 3, Mat(SILV, mid=3, vgrad=.5))
    cw, ch = 28, 12
    cm = Mk(cw, ch).poly(_crescent_blade(cw, ch, 5.5)).mask()
    cs = shaded(cw, ch, cm, SILV, R=2, bias=1.6, ol=SILV[1], vgrad=-.3)
    cs.g[cs.a] = .3
    for q in range(2):
        b = B(r, f'cr{q}', 'fx', (0, 12, 0), (0, 90 * q, 0))
        r.slab(b, cs, 0, 12, 0, n=1)
    # the moon: a lit sphere with craters
    S = 29
    c = (S - 1) / 2.
    disc = Mk(S, S).circle(c, c, 13.6).mask()
    sp = Spr(S, S)
    sp.layer(disc, SILV, R=9, bias=1.5, lo=.1, hi=.9, ol=SILV[2], light=(-.6, -.7, .5))
    for (cx_, cy_, cr) in [(9, 10, 3.6), (18, 8, 2.4), (15, 18, 4.4), (7, 19, 2.2), (21, 15, 2.2)]:
        cmk = Mk(S, S).circle(cx_, cy_, cr).mask() & disc
        rim = cmk & ~erode(cmk)
        for y, x in zip(*np.nonzero(cmk)):
            lit = (x < cx_ and y < cy_)
            sp.rgb[y, x] = SILV[1 if not rim[y, x] else 3 if lit else 1] if True else sp.rgb[y, x]
        for y, x in zip(*np.nonzero(cmk & ~rim)):
            sp.rgb[y, x] = SILV[2] if (x + y) % 3 else SILV[1]
        for y, x in zip(*np.nonzero(rim)):
            if x <= cx_ and y <= cy_: sp.rgb[y, x] = SILV[5]
    sp.g[disc] = .55
    halo = Spr(40, 40)
    hc = 19.5
    yy, xx = np.mgrid[0:40, 0:40]
    rr = np.hypot(xx - hc, yy - hc)
    ring = (rr >= 18) & (rr <= 19.6) & ((xx + yy) % 3 != 0)
    halo.layer(ring, SILV, flat=True, bias=3.5, outline=False, glow=ring)
    mb = r.bone('moon', 'fx', (0, 27, 0))
    r.motion(mb, 8.0, sway(4, 1, 0))
    for q in range(2):
        pb = B(r, f'mp{q}', mb, (0, 27, 0), (0, 90 * q, 0))
        if q == 0: r.slab(pb, sp, 0, 27 - 14.5, 0, n=3, inset=1)
        else: r.slab(pb, sp, 0, 27 - 14.5, 0, n=1)
    hb = r.bone('halo', mb, (0, 27, 3))
    r.motion(hb, 12.0, spin(2, 1, 1))
    r.plate(hb, halo, 0, 27 - 20, 3, 1)
    # two sparkles drifting beside it
    sparkle = Mk(9, 9).poly([(4.5, 0), (5.5, 3.5), (9, 4.5), (5.5, 5.5), (4.5, 9), (3.5, 5.5), (0, 4.5), (3.5, 3.5)]).mask()
    ss = Spr(9, 9)
    ss.layer(sparkle, SILV, flat=True, bias=4.2, outline=False, glow=sparkle)
    for k, (x, up, dur) in enumerate([(-19, 36, 3.0), (19, 20, 4.0)]):
        b = r.bone(f'sp{k}', 'fx', (x, up, 0))
        r.motion(b, dur, combo(sway(14, 0, k * .3), sway(18, 2, k * .1)))
        r.plate(b, ss, x, up - 4, 0, 1)
    return r


@prop('moonhowl', 'paw_glyph', 'ground')
def moonhowl_paw_glyph(r):
    r.bone('fx', 'root', (0, 0, 0))
    S = 48
    c = 23.5
    paw = Spr(S, S)
    pad = Mk(S, S).poly([(c, c + 3), (c + 9, c + 6), (c + 10, c + 12), (c + 6, c + 17), (c, c + 15), (c - 6, c + 17), (c - 10, c + 12), (c - 9, c + 6)])
    pad.ellipse(c, c + 11, 10.5, 7.5)
    paw.layer(pad.mask(), SILV, R=3, bias=2.0, lo=.1, hi=.9, ol=SILV[1])
    toes = [(c - 13.5, c - 1, 4.2, 5.6, -.45), (c - 5.2, c - 10, 4.6, 6.2, -.15), (c + 5.2, c - 10, 4.6, 6.2, .15), (c + 13.5, c - 1, 4.2, 5.6, .45)]
    for (x, y, rx, ry, rot) in toes:
        pts = []
        for k in range(24):
            t = k / 24 * 2 * math.pi
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((x + ex * math.cos(rot) - ey * math.sin(rot), y + ex * math.sin(rot) + ey * math.cos(rot)))
        paw.layer(Mk(S, S).poly(pts).mask(), SILV, R=2, bias=2.0, lo=.1, hi=.9, ol=SILV[1])
    paw.g[paw.a] = .8
    for (x, y) in [(c - 3, c + 9), (c - 2, c + 8), (c - 4, c - 10), (c + 6, c - 11), (c - 14, c - 3)]: paw.paint([(int(x), int(y))], (255, 255, 255), 1.)
    r.flatplate('fx', paw, 0, 1, 0)
    ring = Spr(S, S)
    for k in range(12):
        a = k * 2 * math.pi / 12
        x, y = c + math.cos(a) * 21, c + math.sin(a) * 21
        cm = _crescent_mask(S, x, y, a + math.pi, 3.0, 2.5, 1.7)
        ring.layer(cm, SILV, flat=True, bias=3.4, outline=False, glow=cm)
    rb = r.bone('ring', 'fx', (0, 0, 0))
    r.motion(rb, 30.0, spin(1, 1, 1))
    r.flatplate(rb, ring, 0, 0, 0)
    return r
