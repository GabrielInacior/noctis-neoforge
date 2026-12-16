"""Fix pass, group "ground": ground discs that read from every angle, falling props that can be seen from far away, the pillar
of light and the Starfall star (docs/ART_FX.md, "Fix pass").

* Every flat ring or disc gets 4 to 6 standing posts around its rim (golden feathers, silver stelae, bone claws, glass shards,
  blood spires, crystal prisms, ice spikes ...) so a disc seen from the side is no longer a line. The posts keep their height
  in the game (the renderer only widens a flat prop), so they are 13 to 20 px tall whatever the radius.
* Expanding rings (nova_ring, seal_ring) keep a plain ring rig of their own: posts would smear while the ring spreads.
* New: frost_rime_ring and nightblade_shade_ring (the telegraphs of Avalanche and Smoke Veil), arcanum_star (the falling star
  of Starfall), dawn_embers (slow gold motes rising off a pillar), a new dawn_smite_pillar (a tall stacked column of light).
* frost_boulder gets a plume of rime above it, a vertical streak while it falls.
"""
import math

import numpy as np

from art_fx_fix_lib import AX, B, G, comet_tail, post, ring_of, spin_bone
from art_fx_lib import FACE_LV, Mat, Mk, PROPS, Spr, blot, prop, ramp, spin, sway

DG = ramp('4a3012', '8a621e', 'cc9a34', 'f0c85c', 'ffe99a', 'fffbe0')
WH = ramp('7a7290', 'b0aac0', 'dedada', 'faf6ee', 'ffffff')
SILV = ramp('10162c', '28386a', '5870a8', '96aedc', 'd2e0f6', 'fbfdff')
BONE = ramp('2a2218', '5c4e3c', '968466', 'c8b890', 'e8dcb8', 'fbf4dc')
ICEB = ramp('10243a', '24507c', '4a8cc0', '88c4ec', 'c4e8fa', 'f4ffff')
VIO = ramp('0a0618', '1e1042', '44288a', '7248d0', 'aa88f8', 'e8dcff')
GLASS = ramp('120a28', '2a1a5a', '503aa0', '7e62d8', 'b49cfa', 'f0e6ff')
BLOOD = ramp('1c0308', '4a0a14', '8a1424', 'c42238', 'f0505e', 'ffc0c0')
TEAL = ramp('04141c', '0c3440', '186672', '28a8a8', '70e4d8', 'dcfff6')
RIME = ramp('2a4666', '5886ae', '98c2dc', 'd0eaf6', 'ffffff')
SHADOW = ramp('06040c', '140c26', '26184c', '3e2a7c', '6a4cc4', 'c0a8ff')
STEEL = ramp('040408', '0c0c16', '1a1a2a', '303046', '525672', '9a9cc4')
RUBY = ramp('1a0308', '4a0a16', '86122a', 'c01e3c', 'e8506a', 'ffb4c0')
IVO = ramp('2a2224', '5c4e4a', 'a09080', 'd4c8b0', 'f6eed8')
MOON = ramp('141a38', '2c3a70', '5a70b4', '98b0e4', 'd4e2fa', 'ffffff')
STONE = ramp('16181e', '2e323c', '4a5060', '6e7688', '9aa2b4')
RIMEP = ramp('1e3a5a', '4a84aa', '86c0da', 'c4e8f4', 'f0ffff')
HOLY = ramp('5c4c2c', 'a89058', 'e4d08c', 'fff0b8', 'fff9e0', 'ffffff')
IRONB = ramp('0e1014', '262c36', '4a5464', '7a8696', 'aeb8c6', 'dce4ee')
WOOD = ramp('1a1008', '3a2410', '5c3a1a', '8a5e2c', 'b4864a', 'd8b070')
EMBER = ramp('4a2204', '8a4a0a', 'd08a18', 'f4c040', 'ffe58a', 'fff6cc')


# ---------------------------------------------------------------------------------------------------------------- posts
def spire(r, bone, x, z, h, rp, top='point', tip=None, glow=.45, w=3, lean=(0, 0)):
    """A standing post on the ground at (x, z): a wider foot, a shaft and a crown (a point, an orb or a flare)."""
    tip = tip or rp
    B(r, bone, x, 1, z, w + 2, 2, w + 2, rp, mid=2)
    shaft = h - 6
    B(r, bone, x + lean[0] * .3, 2 + shaft / 2, z + lean[1] * .3, w, shaft, w, rp, mid=3, glow=glow * .4, detail=lambda f, i, j, W, H: -.8 if f in ('front', 'right') and j % 5 == 0 else 0)
    B(r, bone, x + lean[0] * .6, 2 + shaft + 1, z + lean[1] * .6, w - 1 if w > 2 else w, 2, w - 1 if w > 2 else w, rp, mid=4, glow=glow)
    cx, cz = x + lean[0], z + lean[1]
    if top == 'orb':
        G(r, bone, cx, h - 1, cz, 4, 4, 4, tip, mid=5, g=1.)
    elif top == 'flare':
        G(r, bone, cx, h - 1, cz, 5, 1, 1, tip, mid=5, g=1.)
        G(r, bone, cx, h - 1, cz, 1, 5, 1, tip, mid=5, g=1.)
        G(r, bone, cx, h - 1, cz, 3, 3, 3, tip, mid=4, g=1.)
    else:
        G(r, bone, cx, h - 2, cz, 2, 4, 2, tip, mid=5, g=.9)


def fang(r, bone, x, z, h, rp, toward=(0, 0), tip=None, glow=.3, w=4):
    """A curved claw: stacked boxes that narrow and lean toward the centre of the ring."""
    dx, dz = toward[0] - x, toward[1] - z
    n = math.hypot(dx, dz) or 1
    ux, uz = dx / n, dz / n
    steps = [(w + 1, 3), (w, 4), (w - 1, 4), (max(2, w - 2), 3), (2, 3)]
    up = 1
    k = 0
    for (ww, hh) in steps:
        off = k * k * .45
        B(r, bone, x + ux * off, up + hh / 2, z + uz * off, ww, hh, ww, rp, mid=3 if k < 4 else 4, glow=glow if k >= 3 else 0)
        up += hh
        k += 1
    G(r, bone, x + ux * k * k * .45, up, z + uz * k * k * .45, 2, 2, 2, tip or rp, mid=5, g=.9)


def posts(r, bone, n, rad, ph, fn):
    for (x, z, a) in ring_of(n, rad, ph):
        fn(x, z, a)


# ---------------------------------------------------------------------------------------------------------------- wrappers
def wrap_ground(line, name, post_fn, kind='ground', ring_name=None):
    """Registers `line_name` = the first-generation rig plus posts. Optionally `ring_name` = the plain first-generation rig."""
    orig = PROPS[f'{line}_{name}'][3]

    @prop(line, name, kind)
    def _w(r):
        orig(r)
        post_fn(r)
        return r
    if ring_name:
        @prop(line, ring_name, kind)
        def _ring(r):
            orig(r)
            return r


def _bone(r):
    return 'fx'


def sun_posts(r):
    posts(r, 'fx', 4, 21, math.pi / 4, lambda x, z, a: spire(r, 'fx', x, z, 19, DG, 'flare', WH, glow=.5))


def paw_posts(r):
    posts(r, 'fx', 4, 21, math.pi / 4, lambda x, z, a: spire(r, 'fx', x, z, 15, SILV, 'orb', SILV, glow=.4))


def moonring_posts(r):
    posts(r, 'fx', 5, 21, .3, lambda x, z, a: spire(r, 'fx', x, z, 20, SILV, 'orb', MOON, glow=.5))


def bear_posts(r):
    posts(r, 'fx', 4, 21, math.pi / 4, lambda x, z, a: fang(r, 'fx', x, z, 17, BONE, toward=(0, 0), tip=ICEB, glow=.4, w=5))


def hex_posts(r):
    posts(r, 'fx', 5, 21, .6, lambda x, z, a: spire(r, 'fx', x, z, 18, GLASS, 'point', VIO, glow=.55, w=3))


def pool_posts(r):
    posts(r, 'fx', 5, 21, .3, lambda x, z, a: fang(r, 'fx', x, z, 16, BLOOD, toward=(0, 0), tip=BLOOD, glow=.4, w=4))


def glyph_posts(r):
    posts(r, 'fx', 6, 21, 0, lambda x, z, a: spire(r, 'fx', x, z, 17, TEAL, 'orb', TEAL, glow=.5))


def nova_posts(r):
    posts(r, 'fx', 6, 21, .2, lambda x, z, a: fang(r, 'fx', x, z, 18, RUBY, toward=(0, 0), tip=RUBY, glow=.5, w=4))


def bite_posts(r):
    posts(r, 'fx', 4, 21, math.pi / 4, lambda x, z, a: fang(r, 'fx', x, z, 15, IVO, toward=(0, 0), tip=RUBY, glow=.3, w=4))


def wpaw_posts(r):
    posts(r, 'fx', 4, 21, math.pi / 4, lambda x, z, a: spire(r, 'fx', x, z, 14, MOON, 'orb', MOON, glow=.5))


def quake_posts(r):
    posts(r, 'fx', 5, 20, .5, lambda x, z, a: fang(r, 'fx', x, z, 17, STONE, toward=(x * .4, z * .4), tip=MOON, glow=.3, w=5))


def rime_posts(r):
    posts(r, 'fx', 5, 21, .3, lambda x, z, a: fang(r, 'fx', x, z, 18, RIMEP, toward=(0, 0), tip=RIMEP, glow=.45, w=4))


def seal_posts(r):
    posts(r, 'fx', 4, 21, math.pi / 4, lambda x, z, a: spire(r, 'fx', x, z, 19, HOLY, 'flare', HOLY, glow=.6))


wrap_ground('dawn', 'sun_circle', sun_posts)
wrap_ground('moonhowl', 'paw_glyph', paw_posts)
wrap_ground('moonhowl', 'moon_ring', moonring_posts)
wrap_ground('bjorn', 'bear_paw', bear_posts)
wrap_ground('lilin', 'hex_glyph', hex_posts)
wrap_ground('vesper', 'blood_pool', pool_posts)
wrap_ground('arcanum', 'glyph_circle', glyph_posts)
wrap_ground('pact_vampire', 'nova', nova_posts, ring_name='nova_ring')
wrap_ground('pact_vampire', 'bite', bite_posts)
wrap_ground('pact_werewolf', 'paw', wpaw_posts)
wrap_ground('pact_werewolf', 'quake', quake_posts)
wrap_ground('pact_werewolf', 'rime', rime_posts)
wrap_ground('pact_hunter', 'seal', seal_posts, ring_name='seal_ring')


# ---------------------------------------------------------------------------------------------------------------- telegraph discs
def disc(rp, fill=1, spokes=0, rings=((21, 23), (14.5, 15.5)), star=None, cracks=0, hi=4):
    """A 48 x 48 ground sprite: a dark filled disc, bright rings, optional radial spokes (cracks), optional emblem (a polygon)."""
    W = 48
    yy, xx = np.mgrid[0:W, 0:W]
    dx, dy = xx + .5 - 24, yy + .5 - 24
    d = np.hypot(dx, dy)
    sp = Spr(W, W)
    base = d <= 23
    sp.layer(base, rp, R=2, lo=.2, hi=.95, bias=fill - 1.2, ol=rp[1])
    for (r0, r1) in rings:
        m = (d >= r0) & (d <= r1) & base
        sp.rgb[m] = rp[hi]
        sp.g[m] = .5
    ang = np.arctan2(dy, dx)
    if spokes:
        for k in range(spokes):
            a = math.tau * k / spokes + .2
            dd = np.abs(np.sin(ang - a) * d)
            m = (dd < .75) & (np.cos(ang - a) > 0) & (d < 21) & (d > 3)
            sp.rgb[m] = rp[0]
            sp.g[m] = 0
    if star:
        m = Mk(W, W)
        for poly in star:
            m.poly(poly)
        mm = m.mask() & base
        sp.rgb[mm] = rp[hi]
        sp.a[mm] = True
        sp.g[mm] = .8
    return sp


def _star_pts(n, r_out, r_in, ph=0.):
    pts = []
    for k in range(n * 2):
        a = ph + math.pi * k / n
        rr = r_out if k % 2 == 0 else r_in
        pts.append((24 + math.cos(a) * rr, 24 + math.sin(a) * rr))
    return pts


@prop('frost', 'rime_ring', 'ground')
def frost_rime_ring(r):
    r.bone('fx', 'root', (0, 0, 0))
    sp = disc(RIME, fill=1.6, spokes=6, rings=((21, 22.5), (12, 13)), star=[_star_pts(6, 10.5, 4.6, .26)], hi=4)
    r.flatplate('fx', sp, 0, 0, 0)
    posts(r, 'fx', 6, 20, 0, lambda x, z, a: fang(r, 'fx', x, z, 19, RIMEP, toward=(0, 0), tip=RIMEP, glow=.45, w=4))
    return r


@prop('nightblade', 'shade_ring', 'ground')
def nightblade_shade_ring(r):
    r.bone('fx', 'root', (0, 0, 0))
    blade = [[(24, 4), (27, 24), (24, 44), (21, 24)], [(4, 24), (24, 21), (44, 24), (24, 27)]]
    sp = disc(SHADOW, fill=1.2, spokes=0, rings=((21, 22.5), (9.5, 10.5)), star=blade, hi=4)
    r.flatplate('fx', sp, 0, 0, 0)
    # four daggers stuck point-down in the ground around the sigil, pommels glowing
    def dagger(x, z, a):
        B(r, 'fx', x, 1.5, z, 4, 3, 4, STEEL, mid=2)
        B(r, 'fx', x, 8, z, 3, 12, 3, STEEL, mid=3, glow=.1, detail=lambda f, i, j, W, H: 1.2 if f == 'front' and i == 1 else 0)
        B(r, 'fx', x, 15, z, 9, 2, 3, STEEL, mid=4)
        B(r, 'fx', x, 19, z, 3, 6, 3, SHADOW, mid=3)
        G(r, 'fx', x, 23, z, 4, 3, 4, SHADOW, mid=5, g=1.)
    posts(r, 'fx', 4, 20, math.pi / 4, dagger)
    return r


# ---------------------------------------------------------------------------------------------------------------- frost boulder: the plume
@prop('frost', 'boulder', 'stand')
def frost_boulder(r):
    from art_fx_beast import frost_boulder as first
    first(r)
    # a streak of rime stretching up behind the rock, narrowing and darkening as it climbs: the vertical trail of its fall
    up = 30
    for k, (w, h) in enumerate([(14, 9), (11, 9), (8, 9), (5, 9), (3, 8)]):
        G(r, 'fx', 0, up + h / 2, 0, w, h, w, ICEB, mid=max(1, 4 - k), g=.7 - .1 * k)
        up += h
    return r


# ---------------------------------------------------------------------------------------------------------------- Starfall
@prop('arcanum', 'star', 'fly')
def arcanum_star(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -22
    G(r, 'fx', 0, AX, z, 2, 2, 3, TEAL, mid=5)
    s = spin_bone(r, 'fx', 'crystal', turns=1, dur=1.2, axis=2)
    # a faceted hexagonal crystal 9 px across, with a long point forward, and four fins about it
    for (w, h, d, m, g) in [(4, 4, 4, 4, .5), (8, 8, 6, 4, .45), (10, 10, 6, 3, .35), (6, 6, 4, 3, .3)]:
        B(r, s, 0, AX, z + 3 + (0 if d == 4 else 4 if w == 8 else 10 if w == 10 else 16), w, h, d, TEAL, mid=m, glow=g)
    for (w, h) in [(18, 3), (3, 18)]:
        B(r, s, 0, AX, z + 12, w, h, 3, TEAL, mid=4, glow=.6)
    G(r, s, 0, AX, z + 11, 5, 5, 5, TEAL, mid=5, g=1.)
    B(r, 'fx', 0, AX, z + 20, 4, 4, 3, TEAL, mid=3, glow=.3)
    comet_tail(r, 'fx', z + 24, TEAL, [(7, 7, 5), (6, 6, 5), (4, 4, 4), (2, 2, 4)], glow=.8, bright=4)
    return r


# ---------------------------------------------------------------------------------------------------------------- pillar of light
@prop('dawn', 'smite_pillar', 'stand')
def dawn_smite_pillar(r):
    """A column of light 7 blocks tall: five stacked drums (each wider at the foot and brighter in the core), seams between
    them, a flash star at the base, a cross flare at the top and a thin bright core. The game draws it translucent."""
    r.bone('fx', 'root', (0, 0, 0))
    up = 0
    # the impact at the base: a flat flare of white-gold and four low rays
    G(r, 'fx', 0, 2, 0, 22, 3, 22, DG, mid=4, g=.9)
    G(r, 'fx', 0, 2, 0, 34, 2, 5, WH, mid=5, g=1.)
    G(r, 'fx', 0, 2, 0, 5, 2, 34, WH, mid=5, g=1.)
    up = 3
    drums = [(16, 24), (14, 22), (12, 22), (11, 22), (9, 22)]
    for k, (w, h) in enumerate(drums):
        B(r, 'fx', 0, up + h / 2, 0, w, h, w, DG if k % 2 == 0 else WH, mid=3, glow=.35 + .1 * (k % 2), face={f: 0 for f in FACE_LV}, bevel=False)
        # the bright seam ring between two drums
        G(r, 'fx', 0, up + h + .5, 0, w + 4, 1, w + 4, WH, mid=5, g=1.)
        up += h + 1
    # a thin white core through the whole column and a wing of light at two heights
    for k0 in range(0, int(up), 30):
        hh = min(30, int(up) - k0)
        G(r, 'fx', 0, k0 + hh / 2, 0, 4, hh, 4, WH, mid=5, g=1.)
    for h0 in (30, 70):
        G(r, 'fx', 0, h0, 0, 26, 2, 3, DG, mid=4, g=.7)
        G(r, 'fx', 0, h0, 0, 3, 2, 26, DG, mid=4, g=.7)
    # the cross flare on top
    G(r, 'fx', 0, up + 3, 0, 18, 3, 3, WH, mid=5, g=1.)
    G(r, 'fx', 0, up + 3, 0, 3, 3, 18, WH, mid=5, g=1.)
    G(r, 'fx', 0, up + 3, 0, 6, 8, 6, WH, mid=5, g=1.)
    return r


@prop('dawn', 'embers', 'stand')
def dawn_embers(r):
    """Slow motes of gold: twelve tiny sparks scattered in a column, the game lets the whole prop drift upward."""
    r.bone('fx', 'root', (0, 0, 0))
    rng = [(-7, 4, 3), (6, 10, -5), (-3, 17, 7), (8, 24, 2), (-8, 30, -3), (2, 37, -8), (-5, 44, 6), (7, 50, 4), (-2, 57, -6), (5, 64, 0), (-7, 70, 5), (1, 78, -2)]
    for k, (x, y, z) in enumerate(rng):
        s = 2 if k % 3 else 3
        G(r, 'fx', x, y, z, s, s, s, EMBER, mid=5 if k % 2 else 4, g=1.)
    return r
