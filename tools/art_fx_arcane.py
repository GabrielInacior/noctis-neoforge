"""Arcanum and Nightblade art props (14 rigs, seven per bloodline; roster in docs/ART_FX.md).

    python tools/art_fx.py arcanum nightblade [--sheet]

Arcanum is arcane geometry: teal and cyan light, brass, parchment and indigo. Nightblade is shadow steel: black steel, indigo
shadow, smoke grey and a violet gleam. Everything is deterministic (hsh/blot only), built with the boss_props machinery.
"""
import math

import numpy as np

from art_fx_lib import (FACE_LV, Mat, Mk, Spr, blot, chain, clampi, combo, erode, fixed, hsh, line_px, prop, ramp, spin, sway)
from boss_props import faceted

# ------------------------------------------------------------------------------------------------------------- palettes
TEAL = ramp('04141c', '0c3440', '186672', '28a8a8', '70e4d8', 'dcfff6')
BRASS = ramp('2a1806', '64420e', 'a8802a', 'dcb850', 'fff0a0')
PARCH = ramp('3a2a1c', '7c6040', 'b89c6c', 'dcc898', 'f6ecc8')
INDIGO = ramp('080820', '161648', '28287c', '4a4ab8', '8a8aec')
LEATH = ramp('0c0a24', '1c1a52', '2e2c80', '4a48b0')

STEEL = ramp('040408', '0c0c16', '1a1a2a', '303046', '525672', '9a9cc4')
SHADOW = ramp('06040c', '140c26', '26184c', '3e2a7c', '6a4cc4', 'c0a8ff')
SMOKE = ramp('08080e', '161622', '2a2a3c', '46465e', '6e6e8c', '9c9cb8')
VIO = (176, 140, 255)
CYAN = (120, 240, 224)
ICYAN = (220, 255, 246)


def pts_of(mask):
    return list(zip(*np.nonzero(mask)[::-1]))


def annulus(R, th, rp, runes=0, rune=(0, 0, 0), g=.9, ol=None, phase=0., bias=1.4):
    """A flat ring sprite of outer radius R: shaded round, with glowing rune notches cut into its face."""
    S = 2 * R + 1
    m = Mk(S, S).circle(R + .5, R + .5, R + .5).circle(R + .5, R + .5, R + .5 - th, 0).mask()
    sp = Spr(S, S)
    sp.layer(m, rp, R=max(1, th // 2), bias=bias, vgrad=-.6, lo=.2, hi=.95, ol=ol if ol is not None else rp[1])
    if runes:
        mid = R + .5 - th / 2.
        for k in range(runes):
            a = phase + 2 * math.pi * k / runes
            for dr in (-th * .18, th * .18) if th >= 4 else (0,):
                x, y = R + .5 + math.cos(a) * (mid + dr), R + .5 + math.sin(a) * (mid + dr)
                sp.paint([(int(x), int(y))], rune, g)
    return sp


def lines_on(sp, w, h, segs, rgb, g=1., width=1.0, any_=True):
    mk = Mk(w, h)
    for seg in segs:
        mk.line(seg, width)
    pts = pts_of(mk.mask())
    (sp.paint_any if any_ else sp.paint)(pts, rgb, g)
    return sp


# =================================================================================================================== ARCANUM
@prop('arcanum', 'rune_ring')
def rune_ring(r):
    """An armillary: a brass stand and axis, three nested gimbal rings (one flat, two upright) turning on their own
    axes and a white-teal core."""
    r.bone('fx', 'root', (0, 0, 0))
    brass = Mat(BRASS, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: -.6 if f in ('front', 'back') and j == H - 1 else 0)
    # a footed stand: a flared base, a baluster and the axis rod piercing the rings
    r.box('fx', -7, 0, -7, 14, 2, 14, brass)
    r.box('fx', -5, 2, -5, 10, 2, 10, brass)
    r.column('fx', 0, 4, 0, 6, 3, brass)
    r.column('fx', 0, 7, 0, 4, 5, brass)
    r.box('fx', -1, 12, -1, 2, 36, 2, brass)
    r.box('fx', -2, 47, -2, 4, 2, 4, brass)
    r.box('fx', -1, 49, -1, 2, 2, 2, Mat(BRASS, mid=4, glow=.6))
    C = 29
    # equatorial ring: a wide flat band with runes, turning slowly
    eq = annulus(11, 4, TEAL, runes=12, rune=ICYAN, g=1., ol=TEAL[0])
    flat = Spr(eq.w, eq.h)
    flat.a, flat.rgb, flat.g = eq.a.copy(), eq.rgb.copy(), eq.g.copy()
    b = r.bone('eq', 'fx', (0, C, 0))
    r.motion(b, 14.0, spin(1, 1, -1))
    r.flatplate(b, flat, 0, C, 0)
    # the meridian ring (brass, upright) turning about the axis
    outer = annulus(16, 3, BRASS, runes=0, ol=BRASS[0])
    lines_on(outer, outer.w, outer.h, [[(16.5, 1.2), (16.5, 2.2)], [(16.5, 31), (16.5, 30)], [(1.2, 16.5), (2.2, 16.5)], [(31, 16.5), (30, 16.5)]], BRASS[4], .3)
    g1 = r.bone('mer', 'fx', (0, C, 0))
    r.motion(g1, 9.0, spin(1, 1, 1))
    r.plate(g1, outer, 0, C - 16.5, 0, 2)
    # the tilted teal ring on its own gimbal, carrying the glow
    tilt = r.bone('tilt', 'fx', (0, C, 0))
    r.motion(tilt, base=(0, 0, 38))
    turn = r.bone('turn', tilt, (0, C, 0))
    r.motion(turn, 7.0, spin(1, 1, -1), (0, 40, 0))
    mid = annulus(13, 3, TEAL, runes=10, rune=ICYAN, g=1., ol=TEAL[0], phase=.3)
    r.plate(turn, mid, 0, C - 13.5, 0, 2)
    # four brass nodes on the meridian
    for k, (x, up) in enumerate([(0, C + 16), (0, C - 16)]):
        pass
    # the core
    core = r.bone('core', 'fx', (0, C, 0))
    r.motion(core, 5.0, combo(spin(1, 1, 1), sway(20, 0)))
    glow = Mat(TEAL, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV}, detail=lambda f, i, j, W, H: 0 if 0 < i < W - 1 and 0 < j < H - 1 else -1.2)
    r.box(core, -3, C - 3, -3, 6, 6, 6, glow)
    r.box(core, -2, C - 4.5, -2, 4, 9, 4, Mat(TEAL, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV}))
    r.box(core, -4.5, C - 2, -2, 9, 4, 4, Mat(TEAL, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV}))


def page_sprite(w, h, tilt=0, lines=True, seed=0):
    """A loose parchment leaf with ruled glyph lines, a torn lower corner and a glowing edge."""
    m = Mk(w, h).poly([(0, 0), (w, 0), (w, h * .8), (w * .72, h), (w * .5, h * .9), (w * .25, h), (0, h * .85)]).mask()
    sp = Spr(w, h)
    sp.layer(m, PARCH, flat=False, R=1, bias=2.3, lo=.3, hi=.95, ol=PARCH[1])
    if lines:
        for y in range(2, h - 3, 2):
            for x in range(1, w - 1):
                if m[y, x] and hsh(x // 2, y, seed) > .22 and x < w - 1 - (y % 4):
                    sp.paint([(x, y)], CYAN if (y // 2) % 3 else TEAL[3], .8)
    return sp


@prop('arcanum', 'tome')
def tome(r):
    """An open spellbook hovering over a rune plate: two cover halves, fat page blocks with glowing script, loose leaves
    fanning above it and three glyph motes circling."""
    r.bone('fx', 'root', (0, 0, 0))
    disc = Spr(26, 26)
    ringm = Mk(26, 26).circle(13, 13, 12.6).circle(13, 13, 10.8, 0).mask()
    inner = Mk(26, 26).circle(13, 13, 7.4).circle(13, 13, 6.3, 0).mask()
    disc.layer(ringm, TEAL, flat=True, bias=3, ol=TEAL[2], glow=ringm)
    disc.layer(inner, TEAL, flat=True, bias=2.5, ol=TEAL[2], glow=inner)
    lines_on(disc, 26, 26, [[(13, 4), (13, 22)], [(5.5, 8.5), (20.5, 17.5)], [(5.5, 17.5), (20.5, 8.5)]], TEAL[4], .8, .8, any_=False)
    r.flatplate('fx', disc, 0, 0, 0)
    H = 17
    book = r.bone('book', 'fx', (0, H, 0))
    r.motion(book, 7.0, sway(3, 0, .0), (-36, 0, 0))
    page_face = lambda f, i, j, W, H_: None
    cover = Mat(LEATH, mid=2, vgrad=.5, detail=lambda f, i, j, W, H_: (BRASS[3], .0) if f in ('front', 'back', 'left', 'right') and False else 0)

    def pagemat(side):
        def detail(f, i, j, W, H_):
            if f == 'top' and 1 <= j < H_ - 1:
                x = i if side > 0 else W - 1 - i
                if 1 <= x and x < W - 1 and j % 2 == 1 and hsh(x // 2, j, 5 + side) > .25 and x < W - 2 - (j % 3):
                    return CYAN, .9
                return PARCH[3], 0.
            if f in ('front', 'back', 'left', 'right') and j % 2 == 0: return -.8
            return 0
        return Mat(PARCH, mid=3, detail=detail, vgrad=.2, face={**FACE_LV, 'top': 0}, bevel=False)
    for side in (-1, 1):
        half = r.bone(f'half{side}', book, (0, H, 0))
        r.motion(half, 4.0, sway(2.5, 2, .25 if side > 0 else 0), (0, 0, -side * 17))
        x0 = 0 if side > 0 else -12
        r.box(half, x0 - side * .0, H - 2, -8, 12, 2, 16, cover)
        r.box(half, x0 + (1 if side > 0 else 0), H, -7, 11, 3, 14, pagemat(side))
        # brass corner caps
        cap = Mat(BRASS, mid=3, bevel=False)
        cx = 10.5 if side > 0 else -12.5
        for z in (-8.5, 6.5):
            r.box(half, cx, H - 2.5, z, 2, 3, 2, cap)
    r.box(book, -1, H - 2.5, -8, 2, 3, 16, Mat(LEATH, mid=1, vgrad=.3))
    # loose pages fanning up out of the book
    for k, (yaw, tilt, up, w, h, dur) in enumerate([(-8, -14, 25, 11, 14, 3.1), (4, 10, 31, 10, 13, 3.7), (-2, -4, 37, 8, 11, 4.3)]):
        pb = r.bone(f'leaf{k}', book, (0, up, -1 - k))
        r.motion(pb, dur, combo(sway(12, 0, k * .31), sway(8, 2, k * .17)), (-8 * k, yaw * 2, tilt))
        r.plate(pb, page_sprite(w, h, seed=k), 0, up, -1 - k, 1)
    # glyph motes circling
    mote = Mat(TEAL, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV})
    for k in range(3):
        o = r.bone(f'orb{k}', 'fx', (0, 24, 0))
        r.motion(o, 6.0 + k, spin(1, 1, 1), (0, k * 120, 0))
        b = r.bone(f'orbm{k}', o, (13, 22 + k * 4, 0))
        r.motion(b, 2.4 + k * .3, sway(40, 2, k * .3))
        r.box(b, 12, 22 + k * 4, -1, 2, 2, 2, mote)


def hex_crystal(w, h, shift=0):
    """A flat-shaded hexagonal prism crystal with pointed ends and a bright facet cut."""
    tx = w / 2.
    outline = [(tx, 0), (w, h * .2), (w, h * .8), (tx, h), (0, h * .8), (0, h * .2)]
    cut = h * .38
    facets = [([(tx, 0), (0, h * .2), (0, h * .8), (tx - .8, h * .92), (tx - 1.4, cut)], 4),
              ([(tx, 0), (tx - 1.4, cut), (tx - .8, h * .92), (tx, h), (tx + .8, h * .92), (tx + 1.4, cut)], 3),
              ([(tx, 0), (w, h * .2), (w, h * .8), (tx, h), (tx + .8, h * .92), (tx + 1.4, cut)], 2),
              ([(0, h * .2), (tx, 0), (w, h * .2), (tx + 1.4, cut), (tx - 1.4, cut)], 5)]

    def extra(tone, out):
        cm = Mk(w, h).line([(tx - 2.5, h * .26), (tx - 2.2, h * .7)], 1.0).mask() & out
        tone[cm] = 5
        return tone
    sp = faceted(w, h, outline, facets, TEAL, TEAL[0], ridge=True, extra=extra)
    core = Mk(w, h).line([(tx, h * .3), (tx + .3, h * .72)], 1.8).mask() & sp.a
    sp.paint(pts_of(core), TEAL[5], 1.)
    return sp


@prop('arcanum', 'crystal')
def crystal(r):
    """A tall hexagonal crystal floating over three rune-lit stones in a brass collar, two shards circling it."""
    r.bone('fx', 'root', (0, 0, 0))
    stone = Mat(INDIGO, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 4) * .5, glow_fn=lambda f, i, j, W, H: .8 if f == 'front' and i == W // 2 and 1 < j < H - 1 else 0)
    for k, (x, z, w, d, h, yaw) in enumerate([(-9, -5, 7, 6, 5, 20), (3, -8, 7, 6, 4, -15), (2, 3, 8, 7, 5, 10)]):
        b = r.bone(f'st{k}', 'fx', (x + w / 2, 0, z + d / 2))
        r.motion(b, base=(0, yaw, 0))
        r.box(b, x, 0, z, w, h, d, stone)
    r.box('fx', -6, 0, -6, 12, 1, 12, Mat(TEAL, mid=2, glow=.7, face={f: 0 for f in FACE_LV}, bevel=False, detail=lambda f, i, j, W, H: 1. if (i in (0, W - 1) or j in (0, H - 1)) else -.5))
    body = r.bone('body', 'fx', (0, 22, 0))
    r.motion(body, 8.0, sway(4, 2, 0), (0, 0, 0))
    cr = hex_crystal(15, 36)
    for q in range(2):
        b = r.bone(f'pl{q}', body, (0, 22, 0))
        r.motion(b, base=(0, 90 * q + 45 * 0, 0))
        r.slab(b, cr, 0, 6, 0, n=3)
    brass = Mat(BRASS, mid=3, vgrad=.5)
    r.column(body, 0, 20.5, 0, 12, 2, brass)
    # two shards circling
    for k, (rad, up, dur, sg) in enumerate([(12, 30, 6.0, 1), (13, 14, 8.0, -1)]):
        o = r.bone(f'orb{k}', 'fx', (0, up, 0))
        r.motion(o, dur, spin(1, 1, sg), (0, k * 160, 0))
        b = r.bone(f'sh{k}', o, (rad, up, 0))
        r.motion(b, 4.0, combo(spin(1, 1, 1), sway(12, 0, k * .4)), (0, 0, 12))
        sh = hex_crystal(5, 11)
        r.slab(b, sh, rad, up - 5, 0, n=2)


@prop('arcanum', 'rift')
def rift(r):
    """A tear in the air: a jagged slit with peeled, folded edges, a ruled indigo grid and starlight behind it, ringed by
    floating rune tablets over a scored ground circle. Teal and parchment, nothing like the boss's violet lens."""
    r.bone('fx', 'root', (0, 0, 0))
    w, h = 24, 40
    cx = w / 2.
    m = np.zeros((h, w), bool)
    path = []
    for y in range(h):
        t = y / (h - 1.)
        c = cx + math.sin(t * 7.4) * 2.8 + (t - .5) * 4
        hw = 1.0 + 8.5 * math.sin(math.pi * min(1, max(0, t))) ** .9
        hw += (hsh(y, 3, 21) - .5) * 1.6
        path.append((c, hw))
        for x in range(w):
            if abs(x + .5 - c) <= hw: m[y, x] = True
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    grad = np.clip((yy / (h - 1.)) * 1.4, 0, 3)
    sp.layer(m, INDIGO, flat=True, bias=0.9, outline=False)
    for y, x in zip(*np.nonzero(m)):
        c, hw = path[y]
        d = abs(x + .5 - c) / max(hw, 1.)
        tone = 1 + int((1 - d) * 1.8 + grad[y, x] * .4)
        sp.rgb[y, x] = INDIGO[min(3, tone)]
        if (y % 4 == 1 and d < .85) or (x % 6 == int(c) % 6 and d < .7 and y % 2 == 0): sp.rgb[y, x] = TEAL[2]; sp.g[y, x] = .55
    stars = [(x, y) for y, x in zip(*np.nonzero(erode(m, 2))) if hsh(x, y, 99) > .975]
    sp.paint(stars, ICYAN, 1.)
    rim = m & ~erode(m)
    rim2 = erode(m) & ~erode(m, 2)
    sp.paint(pts_of(rim2), TEAL[3], .8)
    sp.paint(pts_of(rim), CYAN, 1.)
    # peeled flaps of the torn reality at both tips: folded parchment-teal corners
    for (fx, fy, d) in ((cx + path[3][0] - cx - 1, 3, -1), (path[h - 4][0] - 1, h - 6, 1)):
        fl = Mk(w, h).poly([(fx, fy), (fx + 5 * d, fy + 2 * d), (fx + 2 * d, fy + 7 * d)]).mask()
        for y, x in zip(*np.nonzero(fl & ~m)):
            sp.rgb[y, x] = PARCH[3] if (x + y) % 3 else PARCH[2]
            sp.a[y, x] = True
    r.slab('fx', sp, 0, 2, 0, n=3)
    r.slab('fx', sp, 0, 2, 0, n=1) if False else None
    # a torn rim behind (a larger, darker copy gives the edge some thickness)
    # ground scoring
    g = Spr(34, 34)
    gm = Mk(34, 34).circle(17, 17, 16.2).circle(17, 17, 14.6, 0).mask()
    g.layer(gm, TEAL, flat=True, bias=3, outline=False, glow=gm)
    for k in range(8):
        a = k * math.pi / 4 + .2
        mk = Mk(34, 34).line([(17 + math.cos(a) * 6, 17 + math.sin(a) * 6), (17 + math.cos(a) * 13.5, 17 + math.sin(a) * 13.5)], .9)
        g.paint_any(pts_of(mk.mask() & ~gm), TEAL[3], .6)
    r.flatplate('fx', g, 0, 0, 0)
    # floating tablets circling the tear
    tab = Mat(BRASS, mid=2, vgrad=.4, detail=lambda f, i, j, W, H: ((CYAN, 1.) if f == 'front' and 1 <= i < W - 1 and 1 <= j < H - 1 and (i + j) % 3 != 1 else 0) if f == 'front' else 0)
    for k in range(6):
        o = r.bone(f'orb{k}', 'fx', (0, 20, 0))
        r.motion(o, 12.0, spin(1, 1, 1), (0, k * 60, 0))
        b = r.bone(f'tab{k}', o, (15, 8 + k * 6, 0))
        r.motion(b, 3.0 + k * .3, sway(10, 2, k * .21), (0, 90, 0))
        r.box(b, 14, 6 + k * 6, -1, 4, 6, 2, tab)


@prop('arcanum', 'glyph_circle', 'ground')
def glyph_circle(r):
    """A hexagram binding glyph: a brass outer ring with tick marks, a square-in-circle border with corner nodes (fixed) and a
    turning hexagram with a core ring (an inner plate that rotates against it)."""
    r.bone('fx', 'root', (0, 0, 0))
    S = 48
    c = S / 2.
    fixed_ = Spr(S, S)
    outer = Mk(S, S).circle(c, c, 23.6).circle(c, c, 22.0, 0).mask()
    ring2 = Mk(S, S).circle(c, c, 20.6).circle(c, c, 19.6, 0).mask()
    fixed_.layer(outer, BRASS, flat=True, bias=3.2, outline=False)
    fixed_.paint(pts_of(outer & (np.add.outer(np.arange(S), np.arange(S)) % 2 == 0) & False), BRASS[1])
    fixed_.layer(ring2, TEAL, flat=True, bias=3.2, outline=False)
    fixed_.g[ring2] = .22
    # tick marks between the rings
    mk = Mk(S, S)
    for k in range(24):
        a = k * math.pi / 12
        L0, L1 = 21.1, 21.9 if k % 2 else 22.3
        mk.line([(c + math.cos(a) * 20.9, c + math.sin(a) * 20.9), (c + math.cos(a) * 21.9, c + math.sin(a) * 21.9)], .7)
    fixed_.paint_any(pts_of(mk.mask() & ~outer), BRASS[3], 0.)
    # the square border (rotated 45 deg: corners touch the ring) and its four nodes
    sq = Mk(S, S)
    R = 19.6
    corners = [(c + math.cos(a) * R, c + math.sin(a) * R) for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]
    sq.line(corners + [corners[0]], 1.2)
    sqm = sq.mask() & ~ring2
    fixed_.paint_any(pts_of(sqm), BRASS[3], 0.)
    fixed_.paint_any(pts_of(sqm & (np.add.outer(np.arange(S), np.arange(S)) % 3 == 0)), TEAL[4], .5)
    for (x, y) in corners:
        nd = Mk(S, S).circle(x, y, 2.6).mask()
        fixed_.layer(nd & ~outer | nd, BRASS, R=1, bias=2.6, ol=BRASS[0])
        fixed_.paint(pts_of(Mk(S, S).circle(x, y, 1.0).mask()), TEAL[4], .6)
    # little runes in the four flats between square and ring
    for k in range(4):
        a = k * math.pi / 2
        x, y = c + math.cos(a) * 19.8, c + math.sin(a) * 19.8
        fixed_.paint_any([(int(x), int(y))], TEAL[4], .6)
    r.flatplate('fx', fixed_, 0, 0, 0)
    # the turning hexagram
    T = 34
    ct = T / 2.
    hx = Spr(T, T)
    tri1 = [(ct + math.cos(math.radians(a)) * 15.4, ct + math.sin(math.radians(a)) * 15.4) for a in (-90, 30, 150)]
    tri2 = [(ct + math.cos(math.radians(a)) * 15.4, ct + math.sin(math.radians(a)) * 15.4) for a in (90, 210, 330)]
    mk = Mk(T, T)
    mk.line(tri1 + [tri1[0]], 1.3)
    mk.line(tri2 + [tri2[0]], 1.3)
    ringc = Mk(T, T).circle(ct, ct, 5.2).circle(ct, ct, 3.8, 0)
    mk2 = mk.mask()
    hx.layer(mk2, TEAL, flat=True, bias=3.2, outline=False, glow=mk2 * 0)
    hx.g[mk2] = .22
    rm = ringc.mask()
    hx.layer(rm, BRASS, flat=True, bias=3.2, outline=False)
    hx.paint_any(pts_of(Mk(T, T).circle(ct, ct, 1.6).mask()), TEAL[4], .6)
    for (x, y) in tri1 + tri2:
        hx.paint_any([(int(x), int(y))], TEAL[4], .6)
    b = r.bone('hex', 'fx', (0, 1, 0))
    r.motion(b, 12.0, spin(1, 1, -1))
    r.flatplate(b, hx, 0, 1, 0)


@prop('arcanum', 'flask', 'fly')
def flask(r):
    """A round-bottomed alchemical flask thrown neck first: a big glass belly with a swirling teal-violet draught and a glint, a
    long neck, a brass lip and a cork. Built upright, then laid along -z with the cork forward."""
    r.bone('fx', 'root', (0, 0, 0))
    lay = r.bone('lay', 'fx', (0, 8, 0))
    r.motion(lay, base=(90, 0, 0))
    liquid = ramp('1a1048', '3a2a98', '5a5ad8', '28b8b0', '9af8ea')
    GLASS = ramp('2a5a68', '58a0ac', '9ad8de', 'd8faf8')

    def belly(f, i, j, W, H):
        if f in ('front', 'back', 'left', 'right'):
            if i == 0 and f in ('front', 'left'): return GLASS[3], 0.
            if i == W - 1: return GLASS[1], 0.
            if j == 0 or i == 1 and f in ('front', 'left'): return GLASS[2], 0.
            k = (j + i // 2 + (3 if f in ('right', 'back') else 0)) % 7
            col = liquid[3] if k in (0, 1) else liquid[2] if k in (2, 3, 4) else liquid[1]
            if (i * 2 + j) % 9 == 0: col = liquid[4]
            return col, .55 if k in (0, 1) else .25
        return GLASS[2], 0.
    gm = Mat(GLASS, mid=2, detail=belly, bevel=False)
    up = 0
    for (w, h) in [(6, 2), (10, 2), (13, 2), (15, 3), (16, 3), (15, 3), (13, 2), (10, 2)]:
        r.column(lay, 0, up, 0, w, h, gm)
        up += h
    neck = Mat(GLASS, mid=2, detail=lambda f, i, j, W, H: ((liquid[3], .4) if 0 < i < W - 1 and f in ('front', 'back', 'left', 'right') else (GLASS[3], 0.) if i == 0 else (GLASS[1], 0.)), bevel=False)
    r.column(lay, 0, up, 0, 7, 3, neck)
    r.column(lay, 0, up + 3, 0, 5, 6, neck)
    up += 9
    brass = Mat(BRASS, mid=3, vgrad=.4)
    r.column(lay, 0, up, 0, 8, 1, brass)
    r.column(lay, 0, up + 1, 0, 6, 1, brass)
    r.column(lay, 0, up + 2, 0, 4, 4, Mat(PARCH, mid=1, detail=lambda f, i, j, W, H: .9 if (j + i) % 2 == 0 else -.3))
    r.box(lay, -1, -2, -1, 2, 3, 2, Mat(TEAL, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV}))


@prop('arcanum', 'hourglass')
def hourglass(r):
    """A brass-framed hourglass with twisted posts, a pale glass waist and glowing cyan sand falling from the upper bulb, the
    whole frame turning, with a ring of sparkles around the waist."""
    r.bone('fx', 'root', (0, 0, 0))
    turn = r.bone('turn', 'fx', (0, 0, 0))
    r.motion(turn, 16.0, spin(1, 1, 1))
    brass = Mat(BRASS, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: -.7 if j == H - 1 and f != 'top' else 0)
    r.box(turn, -8, 0, -8, 16, 2, 16, brass)
    r.box(turn, -6, 2, -6, 12, 1, 12, Mat(BRASS, mid=2))
    r.box(turn, -8, 36, -8, 16, 2, 16, brass)
    r.box(turn, -6, 35, -6, 12, 1, 12, Mat(BRASS, mid=2))
    post = Mat(BRASS, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: .9 if (j + i) % 4 == 0 else 0)
    for (x, z) in ((-7, -7), (5, -7), (-7, 5), (5, 5)):
        r.box(turn, x, 3, z, 2, 32, 2, post)
    GL = ramp('284e5c', '5a98a8', '98d8e2', 'e0fdfa')
    SAND = ramp('0e6a70', '20a8a8', '58e0d4', 'c8fff2')

    def bulb(top):
        def d(f, i, j, W, H):
            if f in ('front', 'back', 'left', 'right'):
                if i == 0 or i == W - 1: return GL[3] if i == 0 and f in ('front', 'left') else GL[1], 0.
                fill = (j > H * .45) if top else (j > H * .35)
                if fill: return SAND[1 + (j + i) % 3 // 1 % 2 + 1], .85
                return GL[2], 0.
            return GL[2], 0.
        return Mat(GL, mid=2, detail=d, bevel=False)
    # upper bulb (inverted funnel) then lower bulb
    prof_up = [(10, 3), (8, 3), (6, 3), (4, 2), (2, 2)]
    prof_dn = [(2, 2), (4, 2), (6, 3), (8, 3), (10, 3)]
    up = 33
    for (w, h) in prof_up:
        up -= h
        r.column(turn, 0, up, 0, w, h, bulb(True))
    up2 = 3
    for (w, h) in prof_dn:
        r.column(turn, 0, up2, 0, w, h, bulb(False))
        up2 += h
    # a falling thread of sand through the waist
    sand = Mat(SAND, mid=3, glow=1., bevel=False, face={f: 0 for f in FACE_LV})
    r.box(turn, -.5 if False else -1, 4, -1, 2, 26, 2, sand)
    mote = Mat(TEAL, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV})
    for k in range(5):
        o = r.bone(f'sp{k}', 'fx', (0, 20, 0))
        r.motion(o, 5.0 + k * .7, spin(1, 1, 1 if k % 2 else -1), (0, k * 72, 0))
        b = r.bone(f'spb{k}', o, (12, 12 + k * 4, 0))
        r.motion(b, 2.0 + k * .3, sway(50, 2, k * .2))
        r.box(b, 11.5, 11 + k * 4, -.5, 1 + k % 2, 2 + k % 2, 1 + k % 2, mote)


# ================================================================================================================== NIGHTBLADE
@prop('nightblade', 'dagger', 'fly')
def dagger(r):
    """A black kukri lying along -z, tip forward: a belly-curved blade built in stepped slices (spine on top, a swollen belly below,
    the point dropping forward) with a violet cutting edge, a wrapped grip, a winged guard and a ringed pommel."""
    r.bone('fx', 'root', (0, 0, 0))
    UP = 6

    def edge(f, i, j, W, H):
        if f == 'bottom': return SHADOW[5], 1.
        if f in ('left', 'right', 'front') and j >= H - 1: return SHADOW[5], 1.
        if f in ('left', 'right') and j == 0: return STEEL[4], 0.
        if f in ('left', 'right') and j == H - 2: return SHADOW[3], .5
        return (.5 if f in ('left', 'front') else -.4) + (.7 if f == 'top' else 0)
    bm = Mat(STEEL, mid=3, detail=edge, vgrad=.5, bevel=False)
    # (z0, length, up_bottom, height): from the guard to the point; narrow at the notch, a swollen belly, the point at spine height
    prof = [(-7, 2, 5, 4), (-9, 2, 4, 6), (-11, 2, 3, 8), (-13, 2, 2, 9), (-15, 2, 1, 10), (-17, 2, 1, 10), (-19, 2, 2, 9), (-21, 2, 3, 7), (-23, 2, 5, 5), (-25, 2, 7, 3)]
    for (z0, ln, ub, h) in prof:
        r.box('fx', -1, UP + ub - 3, z0, 2, int(h), ln, bm)
    wrap = Mat(STEEL, mid=2, detail=lambda f, i, j, W, H: 1.3 if (i + j) % 3 == 0 else -.2)
    steel = Mat(STEEL, mid=3, vgrad=.5)
    r.box('fx', -1.5, UP + 3, -5, 3, 4, 10, wrap)
    r.box('fx', -3, UP + 2, -7, 6, 6, 2, steel)
    r.box('fx', -2, UP + 3, 5, 4, 4, 2, steel)
    r.box('fx', -1, UP + 4, 7, 2, 2, 1, Mat(SHADOW, mid=5, glow=1., bevel=False, face={f: 0 for f in FACE_LV}))


def slash_sprite(w, h, ang, length, thick, curve):
    """A thin tapered slash: bowed centre line, thick in the middle, needle-sharp at both ends, violet-white core."""
    mk = Mk(w, h)
    cx, cy = w / 2., h / 2.
    n = 40
    top, bot = [], []
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for k in range(n + 1):
        t = k / n
        s = (t - .5) * length
        bow = curve * (1 - (2 * t - 1) ** 2)
        tt = thick * math.sin(math.pi * t) ** .8
        px, py = s, bow
        # normal of the bowed line
        dpx, dpy = length / n, curve * -4 * (2 * t - 1) / n
        nl = math.hypot(dpx, dpy)
        nx, ny = -dpy / nl, dpx / nl
        for sgn, lst in ((1, top), (-1, bot)):
            qx, qy = px + nx * tt * .5 * sgn, py + ny * tt * .5 * sgn
            lst.append((cx + qx * ca - qy * sa, cy + qx * sa + qy * ca))
    mk.poly(top + bot[::-1])
    return mk.mask()


@prop('nightblade', 'slash_x', 'sweep')
def slash_x(r):
    """Two crossed shadow slashes: long needle-ended crescents, black steel edges around a violet-white core, with a few
    flying sparks of shadow glass. They open downward, crossing at the middle."""
    r.bone('fx', 'root', (0, 0, 0))
    W = H = 48
    sp = Spr(W, H)
    for k, (ang, curve) in enumerate(((-32, -3.6), (32, -3.6))):
        m = slash_sprite(W, H, ang, 46, 9.5, curve)
        sp.layer(m, STEEL, flat=True, bias=1.2, ol=STEEL[0])
        inner = erode(m)
        sp.layer(inner, SHADOW, flat=True, bias=2.2, outline=False, glow=inner * 0)
        sp.paint(pts_of(inner & ~erode(inner)), SHADOW[3], .6)
        core = erode(m, 2)
        sp.paint(pts_of(core), SHADOW[4], .8)
        core3 = erode(m, 3)
        sp.paint(pts_of(core3), SHADOW[5], 1.)
        sp.paint(pts_of(erode(m, 4)), (226, 210, 255), 1.)
    for (x, y) in ((6, 12), (40, 10), (10, 38), (38, 40), (24, 4), (24, 44), (44, 26), (3, 26)):
        sp.paint_any([(x, y), (x + 1, y), (x, y + 1)], SHADOW[4], .8)
    r.slab('fx', sp, 0, 14 - 24 + 24 - 24 + 14, 0, n=3)
    r.bone('guard', 'fx', (0, 0, 0)) if False else None


SMK = ramp('0a0a14', '181826', '2a2a42', '44445f', '66668a', '9696c0')


def plume_sprite(w, h, seed):
    """A billow of shadow smoke: big separately lit puffs stacked in an S, side puffs breaking away, a thin curling tail, dark creases
    between them and two violet wisps unspooling at the edges."""
    sp = Spr(w, h)
    tall = [(16, 6, 3.2), (17.5, 12, 4.6), (14.5, 19, 6.4), (18.5, 27, 7.6), (13.5, 35, 8.2), (17, 43, 7.4)]
    side = [(6, 41, 4.2), (27, 38, 4.6), (27, 26, 3.4), (5, 29, 3.2), (6, 17, 2.4), (26, 14, 2.2)]
    if seed % 2:
        tall = [(w - x, y, r) for x, y, r in tall]
        side = [(w - x, y, r) for x, y, r in side]
    order = sorted(tall + side, key=lambda t: t[1])
    for k, (cx, cy, rad) in enumerate(order):
        m = Mk(w, h).circle(cx, cy, rad).mask()
        sp.layer(m, SMK, R=max(2, int(rad * .8)), bias=1.9 + (k % 3) * .35, vgrad=-.8, lo=.1, hi=.95, ol=SMK[2])
        if rad > 4:
            lobe = Mk(w, h).circle(cx - rad * .35, cy - rad * .3, rad * .5).mask() & m
            sp.layer(lobe, SMK, R=2, bias=3.0, vgrad=-.5, lo=.1, hi=.95, ol=SMK[3])
    for (x0, y0, d) in ((16, 4, 1), (11, 9, -1)):
        for k in range(7):
            x, y = x0 + d * (k * .7 + 2.5 * math.sin(k * .55)), y0 - k * .9
            if 0 <= int(x) < w and 0 <= int(y) < h:
                sp.paint_any([(int(x), int(y))], SHADOW[4], .9)
    return sp


@prop('nightblade', 'smoke')
def smoke(r):
    """A twist of shadow smoke: three crossed columns of rolling puffs swelling toward the middle and thinning to a curling tail,
    a dark pool of smoke spilling at the foot and a violet thread winding up through it."""
    r.bone('fx', 'root', (0, 0, 0))
    g = Spr(30, 30)
    for (x, y, rad) in ((15, 15, 9), (8, 18, 5.5), (22, 12, 5.5), (19, 22, 5), (10, 8, 4.5)):
        g.layer(Mk(30, 30).circle(x, y, rad).mask(), SMOKE, R=2, flat=True, bias=1.2, ol=SMOKE[0])
    r.flatplate('fx', g, 0, 0, 0)
    for k, (yaw, seed, dur) in enumerate(((0, 0, 5.0), (60, 1, 6.2), (120, 2, 5.6))):
        b = r.bone(f'col{k}', 'fx', (0, 0, 0))
        r.motion(b, dur, sway(4, 2, k * .3), (0, yaw, 0))
        r.slab(b, plume_sprite(32, 50, seed), 0, 1, 0, n=2)


def figure_sprite(w, h, sh=0):
    """A hooded figure mid-stride seen head on: pointed hood with two violet eyes, a long cloak swept to one side, a leading leg,
    an arm out with a blade, a violet outline of afterglow."""
    mk = Mk(w, h)
    cx = w * .5
    # cloak and body
    mk.poly([(cx - 3.4, h * .24), (cx + 3.4, h * .24), (cx + 5.5, h * .45), (cx + 9, h * .8), (cx + 8, h * .96), (cx + 4, h * .86), (cx + 1.5, h * .98),
             (cx - 3, h * .9), (cx - 8.5, h * .99), (cx - 9.5, h * .72), (cx - 5.4, h * .45)])
    # hood: tall point leaning forward
    mk.poly([(cx - 3.2, h * .26), (cx - 3.6, h * .12), (cx - 1.8, h * .03), (cx + .5, 0), (cx + 2.2, h * .06), (cx + 3.6, h * .14), (cx + 3.2, h * .26)])
    # legs: a long stride
    mk.poly([(cx - 3, h * .78), (cx - 1, h * .78), (cx - 6, h * .99), (cx - 8.5, h * .99)])
    mk.poly([(cx + 1.5, h * .78), (cx + 3.5, h * .78), (cx + 5.5, h * .99), (cx + 2.5, h * .99)])
    # the blade arm, swept out to the right, and the blade
    mk.poly([(cx + 4.2, h * .3), (cx + 6.2, h * .34), (cx + 10.5, h * .5), (cx + 9.2, h * .56)])
    m = mk.mask()
    blade = Mk(w, h).poly([(cx + 9, h * .52), (cx + 11.5, h * .34), (cx + 12.4, h * .36), (cx + 10.2, h * .58)]).mask()
    return m, blade


@prop('nightblade', 'afterimage')
def afterimage(r):
    """The ghost of a cloaked killer in full stride: a near-black silhouette with a violet rim, burning eyes and a blade out to the
    side; two dithered echoes trail behind it so it reads as a streak of the same figure left in the air."""
    r.bone('fx', 'root', (0, 0, 0))
    w, h = 26, 38
    m, blade = figure_sprite(w, h)
    m = m | blade
    sp = Spr(w, h)
    sp.layer(m, SHADOW, R=2, bias=.9, vgrad=-.4, lo=.15, hi=.95, ol=SHADOW[3])
    # cloak folds
    yy, xx = np.mgrid[0:h, 0:w]
    for y, x in zip(*np.nonzero(m)):
        if y > h * .45 and (x * 2 + y) % 7 == 0 and sp.rgb[y, x][0] < 60: sp.rgb[y, x] = SHADOW[0]
    rim = m & ~erode(m)
    sp.paint(pts_of(rim), SHADOW[4], .8)
    sp.paint(pts_of(blade & ~erode(blade)), SHADOW[5], 1.)
    sp.paint(pts_of(erode(blade)), (240, 232, 255), 1.)
    # eyes (two slits, burning)
    ey = int(h * .17)
    sp.paint_any([(11, ey), (12, ey), (14, ey), (15, ey)], (236, 228, 255), 1.)
    sp.paint_any([(11, ey + 1), (15, ey + 1)], SHADOW[5], .9)
    r.slab('fx', sp, 0, 0, 0, n=3)
    # two echoes: the same silhouette left behind, dithered so it reads as a fading trace; they follow the figure's path
    for q, (dz, dx, lean) in enumerate(((5, 3, 4), (10, 6, 8))):
        ech = Spr(w, h)
        for y, x in zip(*np.nonzero(m)):
            if (x + y + q) % 2 == 0 and (y > 4):
                ech.rgb[y, x] = SHADOW[1 + q]
                ech.a[y, x] = True
                ech.g[y, x] = .35 if (x + y) % 4 == 0 else 0
        for y, x in zip(*np.nonzero(m & ~erode(m))):
            if (x * 3 + y) % 3 == 0:
                ech.rgb[y, x] = SHADOW[3 + q % 2]
                ech.a[y, x] = True
                ech.g[y, x] = .7
        b = r.bone(f'echo{q}', 'fx', (dx, 0, dz))
        r.motion(b, 3.0 + q, sway(3, 2, q * .3), (0, 0, 0))
        r.plate(b, ech, dx, 0, dz, 1)


@prop('nightblade', 'shadow_gate')
def shadow_gate(r):
    """An upright oval gate of black with a thick violet rim, a spiral of shadow inside, jagged smoky teeth along the rim and
    smoke tendrils curling off it; a dark pool spreads under it."""
    r.bone('fx', 'root', (0, 0, 0))
    w, h = 26, 40
    cx, cy = w / 2., h / 2.
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = (xx + .5 - cx) / (w / 2. - .4), (yy + .5 - cy) / (h / 2. - .4)
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    # a ragged edge: the radius wobbles with the angle
    wob = 1 - .05 * (np.sin(ang * 9) > .3) - .04 * np.sin(ang * 5 + 1)
    m = rr <= wob
    sp = Spr(w, h)
    sp.layer(m, SHADOW, flat=True, bias=1.0, outline=False)
    for y, x in zip(*np.nonzero(m)):
        sw = (np.sin(ang[y, x] * 2 + rr[y, x] * 7 - 1.5) * .5 + .5)
        t = 0 if rr[y, x] < .55 else 1 if sw < .5 else 2
        if rr[y, x] < .3: t = 0
        sp.rgb[y, x] = SHADOW[t]
        if t == 2 and rr[y, x] > .6 and (x + y) % 2 == 0: sp.rgb[y, x] = SHADOW[3]
    ring = m & (rr > .74)
    ring2 = m & (rr > .86)
    sp.paint(pts_of(ring), SHADOW[4], .75)
    sp.paint(pts_of(ring2), SHADOW[5], 1.)
    sp.paint(pts_of(m & (rr > .94)), (240, 232, 255), 1.)
    stars = [(x, y) for y, x in zip(*np.nonzero(m & (rr < .6))) if hsh(x, y, 55) > .985]
    sp.paint(stars, SHADOW[5], 1.)
    # the rim plate behind: a larger jagged ring of black steel, so the gate has a frame
    W2, H2 = 30, 44
    fr = Spr(W2, H2)
    c2x, c2y = W2 / 2., H2 / 2.
    yy2, xx2 = np.mgrid[0:H2, 0:W2]
    d2x, d2y = (xx2 + .5 - c2x) / (W2 / 2. - .3), (yy2 + .5 - c2y) / (H2 / 2. - .3)
    r2 = np.hypot(d2x, d2y)
    a2 = np.arctan2(d2y, d2x)
    outer = r2 <= 1 - .07 * (np.sin(a2 * 11) > .2)
    inner = r2 <= .84
    fr.layer(outer & ~inner, STEEL, R=2, bias=2.2, ol=STEEL[0])
    for y, x in zip(*np.nonzero(outer & ~inner)):
        if (x * 5 + y * 3) % 9 == 0: fr.rgb[y, x] = STEEL[4]
    r.slab('fx', fr, 0, 1, 1.5, n=1)
    r.slab('fx', sp, 0, 3, -.5, n=2)
    # pool of shadow on the ground
    g = Spr(34, 22)
    gm = (np.hypot((np.mgrid[0:22, 0:34][1] + .5 - 17) / 16.2, (np.mgrid[0:22, 0:34][0] + .5 - 11) / 10.2) <= 1)
    g.layer(gm, SHADOW, flat=True, bias=.4, ol=SHADOW[1])
    g.paint(pts_of(gm & ~erode(gm, 2) & erode(gm)), SHADOW[3], .5)
    r.flatplate('fx', g, 0, 0, 0)
    # tendrils curling from the rim
    ten = Mat(SMOKE, mid=2, glow=.0, bevel=False, detail=lambda f, i, j, W, H: blot(i, j, 2, 8) * .6 + (.9 if f == 'top' else 0))
    vio = Mat(SHADOW, mid=4, glow=.8, bevel=False, face={f: 0 for f in FACE_LV})
    for k, (x, up, yaw, bends, tn) in enumerate([(-13, 30, 270, [-30, -24, -18], ten), (13, 14, 90, [30, 24, 18], ten),
                                                (-12, 8, 270, [-34, -20, -14], vio), (11, 34, 90, [28, 22, 14], vio)]):
        chain(r, 'fx', f't{k}', (x, up, -.5), yaw, [(3, 5), (2, 5), (2, 4)], bends, tn, plane='z', anim=lambda j, n, k=k: (2.4 + k * .4, sway(5 + j * 3, 2, k * .3 + j * .1)))


@prop('nightblade', 'dart', 'fly')
def dart(r):
    """An envenomed dart: a stubby black steel shaft, a barbed leaf head tipped with glowing green venom and a crossed pair of black
    fletching vanes with a violet edge; lying along -z, point forward."""
    r.bone('fx', 'root', (0, 0, 0))
    UP = 6
    steel = Mat(STEEL, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: .8 if i == 0 and f in ('front', 'left') else 0)
    ven = ramp('0c3a10', '1c7a22', '3cc83a', '9cff78', 'e0ffc0')
    venom = Mat(ven, mid=3, glow=1., bevel=False, face={f: 0 for f in FACE_LV}, detail=lambda f, i, j, W, H: 1.2 if i == 0 or j == 0 else 0)
    r.box('fx', -1, UP - 1, -6, 2, 2, 14, steel)
    r.box('fx', -2, UP - 2, -9, 4, 4, 3, steel)
    r.box('fx', -1, UP - 1, -12, 2, 2, 3, steel)
    r.box('fx', -3, UP - .5, -8, 6, 1, 2, steel)
    r.box('fx', -.5, UP - 3, -8, 1, 6, 2, steel)
    r.box('fx', -1, UP - 1, -15, 2, 2, 3, venom)
    r.box('fx', -.5, UP - .5, -17, 1, 1, 2, venom)
    # the tail vanes: a vertical one (plate turned along z) and a horizontal one (flat plate), wide at the back
    def vane(w, h):
        sp = Spr(w, h)
        vm = Mk(w, h).poly([(0, h * .3), (w * .75, 0), (w, h * .2), (w, h * .8), (w * .75, h), (0, h * .7)]).mask()
        sp.layer(vm, STEEL, R=1, bias=2.0, ol=STEEL[0])
        sp.paint(pts_of(vm & ~erode(vm)), SHADOW[4], .5)
        return sp
    vv = vane(9, 8)
    vv.a, vv.rgb, vv.g = vv.a[:, ::-1].copy(), vv.rgb[:, ::-1].copy(), vv.g[:, ::-1].copy()
    b = r.bone('vane', 'fx', (0, UP, 4))
    r.motion(b, base=(0, 90, 0))
    r.plate(b, vv, -8 + 0, UP - 4, 0, 1)
    src = vane(9, 8)
    hv = Spr(8, 9)
    hv.a, hv.rgb, hv.g = src.a.T[::-1].copy(), np.transpose(src.rgb, (1, 0, 2))[::-1].copy(), src.g.T[::-1].copy()
    r.flatplate('fx', hv, 0, UP - .5, 8)


def skull_sprite():
    mk = Mk(13, 14)
    mk.poly([(2, 1.4), (4.5, 0), (8.5, 0), (11, 1.4), (12.6, 4.5), (12, 7.5), (10.6, 9), (10.4, 11), (8.6, 11), (8.5, 12.5), (4.5, 12.5), (4.4, 11), (2.4, 11), (2.4, 9), (1, 7.5), (.4, 4.5)])
    m = mk.mask()
    sp = Spr(13, 14)
    sp.layer(m, STEEL, R=2, bias=2.6, ol=STEEL[0], vgrad=-.2)
    sp.paint(pts_of(m & ~erode(m)), SHADOW[4], .6)
    eyes = Mk(13, 14).poly([(2.6, 4.2), (5.6, 4.2), (5.2, 7.2), (3, 7.2)]).mask() | Mk(13, 14).poly([(7.4, 4.2), (10.4, 4.2), (10, 7.2), (7.8, 7.2)]).mask()
    sp.paint(pts_of(eyes), SHADOW[0], 0)
    sp.paint(pts_of(eyes & (np.mgrid[0:14, 0:13][0] >= 5)), SHADOW[5], 1.)
    sp.paint(pts_of(Mk(13, 14).poly([(6, 8.2), (7, 8.2), (7.6, 9.6), (5.4, 9.6)]).mask()), SHADOW[0], 0)
    for x in (5, 7, 9):
        sp.paint([(x - 1, 11), (x - 1, 12)], SHADOW[0], 0)
    return sp


@prop('nightblade', 'death_mark')
def death_mark(r):
    """A violet brand hanging in the air: a skull in a thin runic ring pierced diagonally by a dagger, four small dark shards
    circling it over a dark pool on the ground, tied to the earth by a thread of violet light."""
    r.bone('fx', 'root', (0, 0, 0))
    C = 26
    g = Spr(24, 24)
    gm = Mk(24, 24).circle(12, 12, 11.4).circle(12, 12, 9.6, 0).mask()
    gi = Mk(24, 24).circle(12, 12, 4.4).mask()
    g.layer(gm, SHADOW, flat=True, bias=3.2, outline=False, glow=gm)
    g.layer(gi, SHADOW, flat=True, bias=1.4, outline=False)
    lines_on(g, 24, 24, [[(12, 3), (12, 21)], [(3, 12), (21, 12)]], SHADOW[4], .6, .7, any_=False)
    r.flatplate('fx', g, 0, 0, 0)
    # the thread
    r.box('fx', -.5 if False else 0, 2, 0, 1, C - 12, 1, Mat(SHADOW, mid=4, glow=.9, bevel=False, face={f: 0 for f in FACE_LV}))
    hang = r.bone('mark', 'fx', (0, C, 0))
    r.motion(hang, 6.0, sway(14, 1, 0))
    ring = annulus(15, 3, SHADOW, runes=16, rune=SHADOW[5], g=1., ol=SHADOW[2], phase=.2, bias=3.4)
    r.plate(hang, ring, 0, C - 15.5, 0, 1)
    sk = skull_sprite()
    r.slab(hang, sk, 0, C - 6.5, -.5, n=3)
    # the dagger crossing it, diagonal, behind and in front: one plate rotated about z
    db = r.bone('dag', hang, (0, C, 2))
    r.motion(db, base=(0, 0, -42))
    dg = Spr(5, 24)
    dm = Mk(5, 24).poly([(2.5, 0), (4.6, 4), (4.6, 14), (3.4, 15), (3.4, 19), (3.8, 20), (3.8, 22), (3.2, 24), (1.8, 24), (1.2, 22), (1.2, 20), (1.6, 19), (1.6, 15), (.4, 14), (.4, 4)]).mask()
    dg.layer(dm, STEEL, R=1, bias=2.2, ol=STEEL[0], lo=.1, hi=.9)
    dg.paint(pts_of(Mk(5, 24).line([(2.5, 1), (2.5, 13)], .9).mask() & dm), SHADOW[5], 1.)
    dg.paint(pts_of(Mk(5, 24).poly([(0, 14), (5, 14), (5, 15.4), (0, 15.4)]).mask() & dm), SHADOW[4], .6)
    r.plate(db, dg, 0, C - 12, 2.2, 1)
    for k in range(4):
        o = r.bone(f'o{k}', 'fx', (0, C, 0))
        r.motion(o, 7.0, spin(1, 1, 1), (0, k * 90, 0))
        b = r.bone(f'os{k}', o, (13, C + (k % 2) * 6 - 3, 0))
        r.motion(b, 3.0, spin(1, 1, 1), (0, 0, 45))
        r.box(b, 12, C + (k % 2) * 6 - 4, -1, 2, 3, 2, Mat(STEEL, mid=3, glow_fn=lambda f, i, j, W, H: .8 if f == 'top' else 0))
