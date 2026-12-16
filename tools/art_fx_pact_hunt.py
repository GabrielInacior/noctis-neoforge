"""Pact-level art props of the hunter (silver, fire and craft): the 36 common arts, the 5 innate powers and the transformations (docs/ART_FX.md).

Rigs afx_pact_<pact>_<name>, registered with art_fx_lib.prop('pact_<pact>', name, kind) and built by tools/art_fx.py.
"""
import math

import numpy as np

from art_fx_lib import (ARig, FACE_LV, Mat, Mk, Spr, blot, chain, clampi, combo, erode, fixed, hsh, line_px, prop, ramp, spin, sway)

from art_fx_hunt import NG, glowmat, retint, seg_ring, swatch  # noqa: E402  (also applies the fractional-size box patch)

# ---------------------------------------------------------------------------------------------------------------- palettes
STEEL = ramp('141820', '2c3442', '505c72', '808ea8', 'b4c2dc', 'e4eefc')           # blued hunter steel
SIL = ramp('2a3040', '566078', '8c9ab4', 'c2cee4', 'eef4ff', 'ffffff')              # polished silver
LEATH = ramp('241408', '45290f', '6a4218', '8c5e2a', 'b08040')
ROPE = ramp('3a2a14', '6a5028', '98783e', 'c4a45e', 'e4cf92')
WOODH = ramp('1c1208', '3a2410', '5a3a1a', '7c5428', '9c7038')
SMK = ramp('1a1a20', '34343e', '545260', '78758a', 'a09eb2', 'c8c6d6')
EMB = ramp('4a1002', 'a83008', 'e86a14', 'ffa828', 'ffdc60', 'fff6c8')
HOLY = ramp('5c4c2c', 'a89058', 'e4d08c', 'fff0b8', 'fff9e0', 'ffffff')            # white-gold holy light
GLASS = ramp('18344e', '3a688e', '76acd4', 'b4e0f6', 'e4f8ff', 'ffffff')
BLOOD = ramp('2a0408', '641018', 'a8202c', 'e8484c', 'ff8a84')
EARTH = ramp('20160e', '382818', '54402a', '72583a', '8e7048')


def _glow(rp, mid=4, g=1.):
    return Mat(rp, mid=mid, face=NG, glow=g, bevel=False, vgrad=0)


def _edge(f, i, j, W, H):
    """A bright upper-left edge on lit faces (cheap bevel for metals)."""
    return .9 if f in ('front', 'left', 'top') and (i == 0 or j == 0) else 0


def metal(rp, mid=3, vgrad=.5):
    return Mat(rp, mid=mid, vgrad=vgrad, detail=_edge)


def arc_ring(r, parent, name, R, a0, a1, n, up, h, d, mat, overlap=1.2, yaw0=0):
    """Straight cuboid chords laid on an arc of radius R about the vertical axis (a0..a1 degrees, n segments)."""
    g = r.bone(name, parent, (0, up, 0))
    r.motion(g)
    step = (a1 - a0) / n
    chord = 2 * R * math.sin(math.radians(abs(step)) / 2) + overlap
    for k in range(n):
        b = r.bone(f'{name}{k}', g, (0, up, 0))
        r.motion(b, base=(0, yaw0 + a0 + step * (k + .5), 0))
        r.box(b, -chord / 2, up, -R - d / 2, chord, h, d, mat)
    return g


# ================================================================================================================ JAW
@prop('pact_hunter', 'jaw', 'stand')
def jaw(r):
    r.bone('fx', 'root', (0, 0, 0))
    iron = metal(STEEL, 3, .4)
    dark = Mat(STEEL, mid=1, vgrad=.2, detail=_edge)
    # base plate with a lock tongue, the spring and a chain to an anchor stake
    r.box('fx', -7, 0, -2.5, 14, 2, 5, dark)
    r.box('fx', -2.5, 2, -5, 5, 1, 10, iron)                                  # the trigger pan
    r.box('fx', -1, 3, -1.5, 2, 1, 3, Mat(EMB, mid=3, face=NG, glow=.8, bevel=False))   # trigger plate catches the light
    for sx in (-1, 1):                                                       # leaf springs along the plate
        r.box('fx', sx * 4 - 1, 2, -1, 2, 3, 2, iron)
    for k, x in enumerate((7, 10, 13, 16)):
        r.box('fx', x, 0 if k % 2 == 0 else .5, -1, 3, 1.5, 2, Mat(STEEL, mid=2 + k % 2, vgrad=.3, detail=_edge))
    r.box('fx', 17, 0, -1.5, 3, 7, 3, Mat(WOODH, mid=2, vgrad=.4))              # the anchor stake
    r.box('fx', 17.5, 7, -1, 2, 1, 2, Mat(WOODH, mid=1))
    # the jaws: two toothed half rings hinged on the x axis, gaping wide and working back and forth
    for k, (a0, a1, sgn) in enumerate(((-90, 90, 1), (90, 270, -1))):
        hinge = r.bone(f'jaw{k}', 'fx', (0, 3, 0))
        r.motion(hinge, 2.4, sway(10, 0, k * .5), (sgn * -62, 0, 0))
        arc_ring(r, hinge, f'rim{k}', 9.5, a0, a1, 6, 3, 1.8, 3, iron, yaw0=0)
        for t in range(6):                                                   # the teeth, pointing inward and up
            a = a0 + 18 + t * (a1 - a0 - 36) / 5.
            tb = r.bone(f'tooth{k}_{t}', hinge, (0, 3, 0))
            r.motion(tb, base=(0, a, 0))
            r.box(tb, -1, 3, -7.4, 2, 3.6, 1.8, metal(SIL, 4, .1))
            r.box(tb, -.5, 6.6, -7.1, 1, 1.8, 1.2, _glow(SIL, 5, .5))
        r.box(hinge, -10.4, 3, -.9, 1.8, 1.8, 1.8, dark)                 # hinge pins
    return r


# ================================================================================================================ MINE
@prop('pact_hunter', 'mine', 'stand')
def mine(r):
    r.bone('fx', 'root', (0, 0, 0))
    soil = Mat(EARTH, mid=1, vgrad=.2, face={**FACE_LV, 'top': .6}, detail=lambda f, i, j, W, H: blot(i, j, 3, 6) * .8)
    r.column('fx', 0, 0, 0, 22, 3, soil)
    r.column('fx', 0, 3, 0, 18, 1, soil)
    iron = metal(STEEL, 3, .5)
    r.column('fx', 0, 3, 0, 14, 3, iron)                                      # the casing, half sunk
    r.column('fx', 0, 6, 0, 11, 1, metal(SIL, 3, .2))
    for k in range(8):                                                       # rivets round the rim
        b = r.bone(f'rv{k}', 'fx', (0, 6, 0))
        r.motion(b, base=(0, 45 * k + 22, 0))
        r.box(b, -.8, 6.5, -4.6, 1.6, 1, 1.6, metal(SIL, 5, 0))
    # the pressure pad and its lamp
    r.column('fx', 0, 7, 0, 7, 1.5, Mat(STEEL, mid=1, vgrad=.2, detail=_edge))
    r.box('fx', -1.5, 8.5, -1.5, 3, 1.5, 3, Mat(BLOOD, mid=3, face=NG, glow=1., bevel=False, vgrad=0))
    r.box('fx', -.5, 10, -.5, 1, .8, 1, _glow(EMB, 5, 1.))
    # three raked spikes of silver fanning outward, and three short ones between
    for k in range(6):
        b = r.bone(f'sp{k}', 'fx', (0, 5, 0))
        r.motion(b, base=(0, 60 * k + 30, 0))
        t = r.bone(f'spt{k}', b, (0, 5, -6))
        L = 9 if k % 2 == 0 else 6
        r.motion(t, base=(-48, 0, 0))
        r.box(t, -1.5, 5, -6 - 2.5, 3, 3, 3, metal(STEEL, 3, .4))
        r.box(t, -1, 5.3, -6 - 6, 2, 2, L - 3, metal(SIL, 4, .2))
        r.box(t, -.5, 5.6, -6 - L - 3, 1, 1, 3, _glow(SIL, 5, .5))
    return r


# ================================================================================================================ BURST
def blade_sprite(w, h):
    """A long thin silver shard, tip on the first row, lit from the left; a bright ridge, glowing tip."""
    m = Mk(w, h).poly([(w / 2, 0), (w - .3, h * .72), (w / 2, h), (.3, h * .72)]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.where(xx < w / 2 - .6, .9, -.5) - (yy / h) * .4
    sp.layer(m, SIL, R=1, bias=2.4, adj=adj, ol=SIL[1], lo=.3, hi=.95, glow=m & (yy < h * .4))
    sp.g[m] = np.maximum(sp.g[m], .25)
    return sp


@prop('pact_hunter', 'burst', 'stand')
def burst(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 14
    # a hot core
    r.box('fx', -2.5, up - 2.5, -2.5, 5, 5, 5, _glow(HOLY, 5, 1.))
    r.box('fx', -1.5, up - 4, -1.5, 3, 8, 3, _glow(HOLY, 4, .9))
    r.box('fx', -4, up - 1.5, -1.5, 8, 3, 3, _glow(HOLY, 4, .9))
    spr = blade_sprite(7, 19)
    # twelve shards fired out of the core in every direction (a silver urchin), two crossed plates each
    dirs = [(0, 0), (30, 0), (60, 0), (-30, 0), (-60, 0), (0, 90)] + [(0, 0)]
    spec = [(0, 0), (0, 45), (0, 90), (0, 135), (0, 180), (0, 225), (0, 270), (0, 315), (50, 20), (50, 200), (-50, 110), (-50, 290)]
    for k, (pitch, yaw) in enumerate(spec):
        g = r.bone(f'a{k}', 'fx', (0, up, 0))
        r.motion(g, base=(0, yaw, 0))
        t = r.bone(f'b{k}', g, (0, up, 0))
        r.motion(t, 1.1 + k * .03, sway(6, 0, k * .2), (pitch, 0, 0))
        # sprite tip row is up; stand it so the tip points outward (-z): lay flat tip toward -z
        flat = Spr(7, 19)
        flat.a, flat.rgb, flat.g = spr.a[::-1].copy(), spr.rgb[::-1].copy(), spr.g[::-1].copy()
        r.flatplate(t, flat, 0, up, -3 - 9.5)
        q = r.bone(f'c{k}', t, (0, up, -11))
        r.motion(q, base=(0, 0, 90))
    for k, (x, y, z) in enumerate([(-8, 6, 5), (8, -4, 6), (4, 10, -9), (-6, -8, -7), (0, 12, 10)]):    # loose sparks
        b = r.bone(f'sk{k}', 'fx', (x, up + y, z))
        r.motion(b, .7 + .1 * k, combo(sway(40, 2, k * .2), sway(40, 0, k * .31)))
        r.box(b, x - .5, up + y - .5, z - .5, 1, 1, 1, _glow(SIL, 5, 1.))
    return r


# ================================================================================================================ RETICLE
def reticle_sprite(S=30):
    c = (S - 1) / 2
    yy, xx = np.mgrid[0:S, 0:S]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    sp = Spr(S, S)
    outer = (rr >= S / 2 - 2.2) & (rr <= S / 2 - .4)
    inner = (rr >= S / 2 - 7) & (rr <= S / 2 - 6)
    cross = ((np.abs(dx) < .8) | (np.abs(dy) < .8)) & (rr > 3.2) & (rr < S / 2 - 1)
    ticks = np.zeros((S, S), bool)
    for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):                        # four triangular ticks pointing inward
        along = dx * ax + dy * ay
        across = np.abs(-dx * ay + dy * ax)
        ticks |= (along > S / 2 - 7.5) & (along < S / 2 - .5) & (across < (S / 2 - .5 - along) * .4 + .3) & (rr > S / 2 - 9)
    sp.layer(outer | ticks, SIL, flat=True, bias=2.6, outline=False, glow=outer | ticks)
    sp.layer(inner, SIL, flat=True, bias=1.2, outline=False, glow=inner)
    sp.layer(cross, HOLY, flat=True, bias=1.6, outline=False, glow=cross)
    core = rr <= 1.6
    sp.layer(core, HOLY, flat=True, bias=4.5, outline=False, glow=core)
    return sp


@prop('pact_hunter', 'reticle', 'stand')
def reticle(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 24
    rb = r.bone('ring', 'fx', (0, up, 0))
    r.motion(rb, 6.0, sway(32, 1, 0))
    sp = reticle_sprite(30)
    r.plate(rb, sp, 0, up - 15, -.5, 1)
    r.plate(rb, sp, 0, up - 15, .5, 1)
    ib = r.bone('inner', rb, (0, up, 0))
    r.motion(ib, 3.0, spin(2, 1, 1))
    # the silver arrowhead hanging beneath it, point down
    for k, (w, h, up2, mid) in enumerate([(5, 3, 10, 5), (4, 3, 7, 4), (3, 3, 4, 3), (1.6, 3, 1, 5)]):
        r.box(rb, -w / 2, up2, -w / 2, w, h, w, metal(SIL, mid, .2) if k < 3 else _glow(SIL, 5, .8))
    r.box(rb, -.7, 13, -.7, 1.4, 7, 1.4, metal(STEEL, 3, .2))
    return r


# ================================================================================================================ SMOKE (ring)
def puff_sprite(D, seed=0):
    """A round smoke puff: one soft disc, pale upper left, a darker lower-right rim, two small side bumps."""
    m = Mk(D, D).circle(D / 2, D / 2, D / 2 - .3).mask()
    sp = Spr(D, D)
    yy, xx = np.mgrid[0:D, 0:D]
    sp.layer(m, SMK, R=D // 2 + 1, bias=4.4, ol=SMK[2], lo=.25, hi=.95, vgrad=.2, light=(-.5, -.6, .6))
    sp.paint([(x, y) for y, x in zip(*np.nonzero(m & (xx + yy < D * .5)))], SMK[5], 0)
    sp.paint([(x, y) for y, x in zip(*np.nonzero(m & (xx + yy > D * 1.45)))], SMK[2], 0)
    return sp



SOFT = {k: v * .4 for k, v in FACE_LV.items()}


def box_puff(r, bone, cx, up, cz, D, k=0):
    """A soft smoke lump: three crossed cuboids and a core, low-contrast so it reads round, pale on top."""
    t = 4 if k % 3 else 3
    mat = Mat(SMK, mid=t, vgrad=.3, face=SOFT, bevel=False)
    for (w, h, d) in [(D, D * .7, D * .7), (D * .7, D, D * .7), (D * .7, D * .7, D), (D * .85, D * .85, D * .85)]:
        r.box(bone, cx - w / 2, up - h / 2, cz - d / 2, w, h, d, mat)


@prop('pact_hunter', 'smoke', 'stand')
def smoke(r):
    r.bone('fx', 'root', (0, 0, 0))
    for ring, (n, R, up, dur, sgn, sz) in enumerate([(8, 15, 7, 14.0, 1, 10), (6, 10, 14, 11.0, -1, 8)]):
        g = r.bone(f'ring{ring}', 'fx', (0, up, 0))
        r.motion(g, dur, spin(1, 1, sgn), (0, ring * 20, 0))
        for k in range(n):
            b = r.bone(f'p{ring}_{k}', g, (0, up, 0))
            r.motion(b, base=(0, 360. / n * k, 0))
            ub = r.bone(f'pb{ring}_{k}', b, (0, up, -R))
            r.motion(ub, 3.0 + k * .17, sway(14, 2, k * .2))
            D = sz + (k * 5 % 3) - 1
            box_puff(r, ub, 0, up + ((k * 5) % 3) - 1, -R, D, k)
    # embers and silver flecks threading the ring
    for k in range(9):
        a = 40 * k
        g = r.bone(f'e{k}', 'fx', (0, 8, 0))
        r.motion(g, 4.0 + (k % 3), spin(1, 1, 1 if k % 2 else -1), (0, a, 0))
        rad = 9 + (k % 3) * 2
        r.box(g, -.5, 7 + (k % 4) * 2, -rad - .5, 1, 1, 1, _glow(EMB if k % 3 else SIL, 5, 1.))
    # a pale hollow in the middle: a faint cross of silver glints (so it reads as a ring, not a cloud)
    return r


# ================================================================================================================ HOOK
@prop('pact_hunter', 'hook', 'fly')
def hook(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    iron = metal(STEEL, 3, .5)
    # the shank along z, a collar and an eye at the back
    r.box('fx', -2, up - 2, -8, 4, 4, 16, iron)
    r.box('fx', -2.5, up - 2.5, -6, 5, 5, 2.5, metal(SIL, 3, .3))
    r.box('fx', -2, up - 2, 2, 4, 4, 2, metal(SIL, 3, .3))
    for (x, y, w, h) in [(-3, up - .75, 1.5, 1.5), (1.5, up - .75, 1.5, 1.5), (-.75, up - 3, 1.5, 1.5), (-.75, up + 1.5, 1.5, 1.5)]:   # the eye ring
        r.box('fx', x, y, 8, w, h, 1.5, iron)
    r.box('fx', -1, up + 3, 8, 2, 1, 1.5, iron)
    # three flukes: each rolled round the shank; local shape runs outward (up) and sweeps back (+z) to a point
    flukes = [(0, -8.5, 2.5, 3, 2.4), (3, -7.5, 4.5, 3, 2.2), (6.5, -5, 6.5, 3, 2.0), (9.5, -1.5, 8.4, 3, 1.6), (11.5, 2.5, 9.6, 3, 1.0)]
    for k in range(3):
        g = r.bone(f'fl{k}', 'fx', (0, up, 0))
        r.motion(g, 1.6, sway(10, 2, k * .33), (0, 0, 120 * k))
        for i, (o, z, h2, w, t) in enumerate(flukes):
            r.box(g, -t * .8, up + o * 1.2 + 1, z, t * 1.6, 3.2, 3.6, metal(SIL if i > 2 else STEEL, 4 if i > 2 else 3, .3))
        r.box(g, -.4, up + 10.6, 1.4, .8, 1.6, 2.4, _glow(SIL, 5, .8))
    # the rope trailing back, a few loose knotted lengths
    rope = Mat(ROPE, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: .6 if (i + j) % 3 == 0 else -.3)
    names = chain(r, 'fx', 'rope', (0, up + 4.5, 9), 0, [(2, 4), (2, 4), (2, 4)], [10, 12, 14], rope, plane='x',
                  anim=lambda k, n: (1.0, sway(9 + 2 * k, 0, k * .2)))
    return r


# ================================================================================================================ SENTRY
@prop('pact_hunter', 'sentry', 'stand')
def sentry(r):
    r.bone('fx', 'root', (0, 0, 0))
    wood = Mat(WOODH, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (.8 if f in ('front', 'left') and i == 0 else 0) + (-.5 if f in ('front', 'left') and j % 6 == 5 else 0))
    steel = metal(STEEL, 3, .5)
    leath = Mat(LEATH, mid=3, vgrad=.4, detail=_edge)
    # a wooden tripod, legs splayed, iron-shod
    for k in range(3):
        lg = r.bone(f'leg{k}', 'fx', (0, 14, 0))
        r.motion(lg, base=(0, 120 * k + 30, 0))
        tl = r.bone(f'legt{k}', lg, (0, 14, 0))
        r.motion(tl, base=(-26, 0, 0))
        r.box(tl, -1.5, 0, -3.5, 3, 15, 3, wood)
        r.box(tl, -1.8, -.5, -4, 3.6, 2.5, 4, steel)
    r.column('fx', 0, 12, 0, 7, 3, steel)
    r.box('fx', -1, 15, -1, 2, 3, 2, steel)
    # the swivelling crossbow
    head = r.bone('head', 'fx', (0, 18, 0))
    r.motion(head, 7.0, sway(34, 1, 0))
    r.box(head, -2, 18, -9, 4, 3, 22, wood)                                  # the stock
    r.box(head, -1.5, 21, -4, 3, 2, 12, leath)                               # the cheek leather
    r.box(head, -.8, 21, -12, 1.6, 1.2, 8, steel)                            # the bolt rail
    # the bolt, loaded
    r.box(head, -.5, 22.2, -14, 1, 1, 10, metal(WOODH, 4, .2))
    r.box(head, -1, 22, -17, 2, 1.6, 3.2, metal(SIL, 4, .2))
    r.box(head, -.5, 22.4, -18.2, 1, 1, 1.2, _glow(SIL, 5, .7))
    # the steel prod across the front, limbs swept forward, with a drawn string
    for sgn in (-1, 1):
        lb = r.bone(f'limb{sgn}', head, (sgn * 3, 22, -10))
        r.motion(lb, base=(0, sgn * -16, 0))
        r.box(lb, sgn * 3 - (0 if sgn > 0 else 9), 21.4, -11.6, 9, 1.6, 2.2, metal(STEEL, 3, .3))
        r.box(lb, sgn * 11.5 - (0 if sgn > 0 else 1.5), 21.4, -12.6, 1.5, 1.6, 2.2, metal(SIL, 4, .2))
    r.box(head, -6.4, 22, -6.4, 12.8, .6, .6, Mat(ROPE, mid=4, face=NG, bevel=False))
    # a quiver on the side and a small lantern hanging from the back
    r.box(head, 3, 19, 1, 3, 9, 3, leath)
    for k, (x, z) in enumerate([(3.5, 1.5), (4.8, 2.4), (5.2, 1.2)]):
        r.box(head, x, 28, z, .8, 3.5, .8, Mat(ROPE, mid=4 - k % 2, face=NG, bevel=False))
    lb = r.bone('lamp', head, (0, 21, 10))
    r.motion(lb, 2.6, sway(10, 0, 0))
    r.box(lb, -.4, 16, 9.5, .8, 5, .8, steel)
    r.box(lb, -2, 12, 8, 4, 4, 4, Mat(EMB, mid=4, face=NG, glow=.9, bevel=False))
    r.box(lb, -2.4, 15.6, 7.6, 4.8, .8, 4.8, steel)
    r.box(lb, -2.4, 11.4, 7.6, 4.8, .6, 4.8, steel)
    return r


# ================================================================================================================ FLASH
def sparkle_sprite(S, wd=2.4):
    """A four-point sparkle with concave sides (an astroid), white hot."""
    c = (S - 1) / 2
    yy, xx = np.mgrid[0:S, 0:S]
    dx, dy = np.abs(xx - c) / (S / 2), np.abs(yy - c) / (S / 2)
    m = (dx ** .6 + dy ** .6) <= 1.0
    sp = Spr(S, S)
    sp.layer(m, HOLY, flat=True, bias=3.0, outline=False, glow=m)
    rr = np.hypot(xx - c, yy - c)
    sp.layer(rr <= S * .16, HOLY, flat=True, bias=5, outline=False, glow=rr <= S * .16)
    sp.paint([(x, y) for y, x in zip(*np.nonzero(m & (rr > S * .3)))], HOLY[3], 1.)
    return sp


@prop('pact_hunter', 'flash', 'stand')
def flash(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 18
    spr = sparkle_sprite(37)
    for k in range(2):
        g = r.bone(f'sp{k}', 'fx', (0, up, 0))
        r.motion(g, base=(0, 90 * k, 0))
        b = r.bone(f'spb{k}', g, (0, up, 0))
        r.motion(b, 1.2, sway(9, 2, k * .5))
        r.plate(b, spr, 0, up - 18, 0, 1)
    fl = r.bone('flat', 'fx', (0, up, 0))
    r.motion(fl, 2.0, spin(1, 1, 1))
    r.flatplate(fl, sparkle_sprite(27), 0, up, 0)
    r.box('fx', -3, up - 3, -3, 6, 6, 6, _glow(HOLY, 5, 1.))
    # powder puffs blown low and a ring of dust
    for k, (x, z, D) in enumerate([(-8, -3, 8), (8, 2, 7), (0, 8, 7), (-2, -9, 6)]):
        b = r.bone(f'pf{k}', 'fx', (x, 0, z))
        r.motion(b, 6.0 + k, spin(1, 1, 1 if k % 2 else -1), (0, k * 45, 0))
        box_puff(r, b, x, D / 2, z, D, k)
    for k in range(6):
        a = k * 60 + 15
        b = r.bone(f'fk{k}', 'fx', (0, up, 0))
        r.motion(b, .6 + k * .05, sway(25, 2, k * .17), (0, a, 0))
        r.box(b, -.5, up - 11 + (k % 3), -13 - (k % 2) * 3, 1, 1, 1, _glow(HOLY, 5, 1.))
    return r


# ================================================================================================================ BOLT
def fletch_sprite(w, h):
    m = Mk(w, h).poly([(0, h * .1), (w * .65, 0), (w, h * .25), (w * .55, h), (0, h * .9)]).mask()
    sp = Spr(w, h)
    sp.layer(m, ROPE, flat=True, bias=2.2, outline=True, ol=ROPE[1], glow=None)
    sp.paint([(x, h // 2) for x in range(1, w - 1)], ROPE[0], 0)
    sp.paint([(x, h // 2 - 1) for x in range(w - 3, w)], BLOOD[3], 0)
    return sp


@prop('pact_hunter', 'bolt', 'fly')
def bolt(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    sp = r.bone('spin', 'fx', (0, up, 0))
    r.motion(sp, .9, spin(2, 1, 1))
    shaft = Mat(WOODH, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (.8 if f in ('top', 'front', 'left') and (i == 0 or j == 0) else 0))
    r.box(sp, -1.3, up - 1.3, -6, 2.6, 2.6, 22, shaft)
    # the steel head: three steps tapering to a silver point
    for z, w, ln, rp, mid in [(-9, 4, 3.5, STEEL, 3), (-12, 3, 3, SIL, 3), (-14.5, 2, 2.5, SIL, 4), (-16, 1, 2, SIL, 5)]:
        r.box(sp, -w / 2, up - w / 2, z, w, w, ln, metal(rp, mid, .3))
    r.box(sp, -2.8, up - .5, -9.5, 5.6, 1, 2, metal(SIL, 4, .2))              # barbs
    r.box(sp, -.5, up - 2.8, -9.5, 1, 5.6, 2, metal(SIL, 4, .2))
    r.box(sp, -.5, up - .5, -17.2, 1, 1, 1.4, _glow(SIL, 5, .8))
    r.box(sp, -1.6, up - 1.6, -6.4, 3.2, 3.2, 1.2, leath_band())
    # three vanes round the tail
    spr = fletch_sprite(9, 6)
    for k in range(3):
        g = r.bone(f'vane{k}', sp, (0, up, 0))
        r.motion(g, base=(0, 0, 120 * k))
        q = r.bone(f'vq{k}', g, (0, up, 0))
        r.motion(q, base=(0, 90, 0))
        r.plate(q, spr, 11, up + 1, 0, 1)
    return r


def leath_band():
    return Mat(LEATH, mid=3, vgrad=.3, detail=_edge)


# ================================================================================================================ FLASK
@prop('pact_hunter', 'flask', 'fly')
def flask(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    tum = r.bone('tumble', 'fx', (0, up, 0))
    r.motion(tum, 1.4, spin(0, 1, 1))
    glass = Mat(GLASS, mid=2, vgrad=.5, detail=lambda f, i, j, W, H: (1.4 if f in ('front', 'left', 'top') and i == 1 and 0 < j < H - 1 else 0))
    water = Mat(GLASS, mid=4, face=NG, glow=.9, bevel=False, vgrad=0)
    # a round-bellied vial: crossed cuboids make the sphere, a long neck points toward -z, a cork stops it
    for (w, h, d, x, y, z) in [(11, 7, 7, 0, 0, 3), (7, 11, 7, 0, 0, 3), (7, 7, 11, 0, 0, 3), (9, 9, 9, 0, 0, 3)]:
        r.box(tum, x - w / 2, up + y - h / 2, z - d / 2, w, h, d, glass)
    r.box(tum, -3.2, up - 3.2, 0, 6.4, 6.4, 6, water)
    r.box(tum, -3.2, up - 3.2, 3, 6.4, 6.4, 3, water)
    r.box(tum, -1.8, up - 1.8, -6, 3.6, 3.6, 5, glass)
    r.box(tum, -2.4, up - 2.4, -7.4, 4.8, 4.8, 1.6, metal(SIL, 4, .2))
    r.box(tum, -1.5, up - 1.5, -10.4, 3, 3, 3, Mat(WOODH, mid=4, vgrad=.2, detail=_edge))
    # the leather strap round the belly and a white cross on the side that faces up
    r.box(tum, -5, up - 5, 4, 10, 10, 1.2, Mat(LEATH, mid=3, vgrad=.3, detail=_edge))
    cross = _glow(HOLY, 5, 1.)
    r.box(tum, -.7, up + 4.6, 1, 1.4, .8, 5, cross)
    r.box(tum, -2.2, up + 4.6, 2.6, 4.4, .8, 1.4, cross)
    return r


# ================================================================================================================ SEAL (ground)
@prop('pact_hunter', 'seal', 'ground')
def seal(r):
    r.bone('fx', 'root', (0, 0, 0))
    N = 48
    c = (N - 1) / 2
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    outer = Spr(N, N)
    ring1 = (rr >= 22.2) & (rr <= 23.8)
    ring2 = (rr >= 18.2) & (rr <= 19.4)
    ticks = (rr > 19.8) & (rr < 21.8) & (((ang + math.pi) / math.tau * 24 + .5).astype(int) % 2 == 0)
    outer.layer(ring1, SIL, flat=True, bias=1.4, outline=False, glow=ring1)
    outer.layer(ring2 | ticks, SIL, flat=True, bias=.8, outline=False, glow=ring2 | ticks)
    # small drops of water splashed in the gutter between the rings, and eight bigger beads outside
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        px, py = c + math.cos(a) * 15.6, c + math.sin(a) * 15.6
        outer.paint_any([(int(round(px)) + ox, int(round(py)) + oy) for ox, oy in ((0, 0), (1, 0), (0, 1))], GLASS[3], .9)
        outer.paint_any([(int(round(px)) + 1, int(round(py)) + 1)], GLASS[5], 1.)
    outer.g[outer.a & (outer.g < .2)] = .3
    r.flatplate('fx', outer, 0, 0, 0)
    # the star: two squares laid over each other (an octagram) turning slowly inside the ring
    inner = r.bone('inner', 'fx', (0, 1, 0))
    r.motion(inner, 12.0, spin(1, 1, -1))
    S = 34
    c2 = (S - 1) / 2
    y2, x2 = np.mgrid[0:S, 0:S]
    d2x, d2y = x2 - c2, y2 - c2
    r2 = np.hypot(d2x, d2y)
    star = np.zeros((S, S), bool)
    for rot in (0, math.pi / 4):
        u = (d2x * math.cos(rot) + d2y * math.sin(rot))
        v = (-d2x * math.sin(rot) + d2y * math.cos(rot))
        star |= (np.abs(u) + np.abs(v) * .0 <= 12.5) & (np.abs(v) <= 12.5) & (np.hypot(u, v) <= 15.5)
    hole = r2 <= 4.2
    sp = Spr(S, S)
    sp.layer(star & ~hole, SIL, R=2, bias=1.6, ol=SIL[1], lo=.2, hi=.95, glow=None)
    sp.g[sp.a] = .35
    rim = (r2 > 10.5) & (r2 < 11.8)
    sp.layer(rim, HOLY, flat=True, bias=3.2, outline=False, glow=rim)
    core = (r2 <= 4.2)
    sp.layer(core, HOLY, flat=True, bias=4.6, outline=False, glow=core)
    r.flatplate(inner, sp, 0, 1, 0)
    return r


# ================================================================================================================ SYRINGE
@prop('pact_hunter', 'syringe', 'stand')
def syringe(r):
    r.bone('fx', 'root', (0, 0, 0))
    up0 = 6
    tilt = r.bone('tilt', 'fx', (0, 14, 0))
    r.motion(tilt, 3.0, sway(8, 2, 0), (0, 0, 14))
    spin_ = r.bone('turn', tilt, (0, 14, 0))
    r.motion(spin_, 7.0, spin(1, 1, 1))
    glass = Mat(GLASS, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (1.2 if f in ('front', 'left') and i == 0 else 0))
    fluid = Mat(BLOOD, mid=3, face=NG, glow=.85, bevel=False, vgrad=0)
    # the needle (point down), the hub, the barrel with a red-gold draught, the flange, the plunger and its thumb disc
    r.box(spin_, -.4, up0, -.4, .8, 5, .8, metal(SIL, 4, .2))
    r.box(spin_, -.5, up0 + 4.5, -.5, 1, 1, 1, _glow(SIL, 5, .8))
    r.column(spin_, 0, up0 + 5, 0, 3, 2, metal(BRASS_, 3, .3))
    r.column(spin_, 0, up0 + 7, 0, 5, 14, glass)
    r.column(spin_, 0, up0 + 7.5, 0, 3.4, 8, fluid)
    r.column(spin_, 0, up0 + 15.5, 0, 3.4, 4, _glow(EMB, 4, .9))
    r.box(spin_, -4.5, up0 + 20, -1.2, 9, 1.2, 2.4, metal(SIL, 3, .3))
    r.box(spin_, -.8, up0 + 21, -.8, 1.6, 5, 1.6, metal(SIL, 3, .3))
    r.column(spin_, 0, up0 + 26, 0, 6, 1.5, metal(BRASS_, 4, .2))
    # graduation marks
    for k in range(4):
        r.box(spin_, -2.8, up0 + 9 + k * 3, -.4, .8, .5, .8, Mat(STEEL, mid=1, face=NG, bevel=False))
    # a drop falling from the needle
    d = r.bone('drop', spin_, (0, up0, 0))
    r.motion(d, 1.2, sway(3, 0, 0))
    r.box(d, -.6, up0 - 3, -.6, 1.2, 1.6, 1.2, _glow(BLOOD, 4, 1.))
    return r


BRASS_ = ramp('2a1806', '5e380e', '9a6418', 'cc9428', 'f0c850', 'fff0a0')


# ================================================================================================================ NET
def net_sprite(w, h, tri=False):
    """Rope mesh: diamond knots on transparency, a heavier border."""
    sp = Spr(w, h)
    pts = set()
    for k in range(-h, w + h, 4):
        for (x0, y0, x1, y1) in ((k, 0, k + h, h), (k + h, 0, k, h)):
            for (x, y) in line_px(x0, y0, x1, y1):
                if 0 <= x < w and 0 <= y < h: pts.add((x, y))
    for x in range(w):
        pts.add((x, 0)); pts.add((x, h - 1))
    for y in range(h):
        pts.add((0, y)); pts.add((w - 1, y))
    for (x, y) in pts:
        sp.rgb[y, x] = ROPE[3] if (x + y) % 2 == 0 else ROPE[2]
        sp.a[y, x] = True
    for (x, y) in list(pts):
        if x % 4 == 0 and y % 4 == 0 and 0 < x < w - 1:
            sp.rgb[y, x] = ROPE[4]
    for x in range(w):
        for y in (0, h - 1):
            sp.rgb[y, x] = ROPE[1] if (x % 2) else ROPE[2]
    return sp


@prop('pact_hunter', 'net', 'stand')
def net(r):
    r.bone('fx', 'root', (0, 0, 0))
    B, H = 30, 18
    spr = net_sprite(B, 20)
    # four mesh sides leaning in to a flat apex (a draped pyramid)
    for k in range(4):
        g = r.bone(f'side{k}', 'fx', (0, 0, 0))
        r.motion(g, base=(0, 90 * k, 0))
        t = r.bone(f'lean{k}', g, (0, 0, -B / 2 + 1))
        r.motion(t, 4.0 + k * .3, sway(2, 0, k * .2), (-38, 0, 0))
        r.plate(t, spr, 0, 0, -B / 2 + 1, 1)
    # the top, a flat patch of mesh
    r.flatplate('fx', net_sprite(14, 14), 0, 14.5, 0)
    # iron weights at the four corners on short cords, and a knot of rope at the top
    for k, (x, z) in enumerate([(-15, -15), (15, -15), (15, 15), (-15, 15)]):
        r.box('fx', x - 2.2, 0, z - 2.2, 4.4, 4.4, 4.4, metal(STEEL, 3, .6))
        r.box('fx', x - 1, 4.4, z - 1, 2, 1.2, 2, Mat(ROPE, mid=3, vgrad=.2))
    r.box('fx', -2, 14, -2, 4, 3, 4, Mat(ROPE, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: .6 if (i + j) % 2 else -.4))
    return r


# ================================================================================================================ FLAME
def hflame_sprite(w, h, seed=0, lean=0.):
    """A tongue of holy fire: gold rim, white-gold body, white core, a wavering tip. Luminous."""
    cx = (w - 1) / 2.
    m = np.zeros((h, w), bool)
    for y in range(h):
        t = y / (h - 1.)
        hw = (w / 2.) * (math.sin(min(1, t * 1.25) * math.pi * .5) ** .9) * (1 - .12 * math.sin(t * 9 + seed))
        sh = lean * (1 - t) ** 2 + 1.1 * math.sin(t * 5 + seed) * (1 - t)
        for x in range(w):
            if abs(x - cx - sh) <= hw - .1: m[y, x] = True
    sp = Spr(w, h)
    for lvl in range(4):
        mm = erode(m, lvl)
        if lvl > 1: mm[:lvl * 2, :] = False
        sp.rgb[mm] = HOLY[min(5, 1 + lvl + (1 if lvl == 3 else 0))]
        sp.a |= mm
    sp.g[sp.a] = 1.
    return sp


@prop('pact_hunter', 'flame', 'stand')
def flame(r):
    r.bone('fx', 'root', (0, 0, 0))
    # a low silver brazier ring and a dark hearth
    arc_ring(r, 'fx', 'ring', 9, 0, 360, 10, 0, 3.5, 3, metal(SIL, 3, .4), overlap=1)
    r.column('fx', 0, 0, 0, 14, 1.5, Mat(STEEL, mid=1, vgrad=.2))
    for k in range(5):
        b = r.bone(f'ft{k}', 'fx', (0, 0, 0))
        r.motion(b, base=(0, 72 * k, 0))
        r.box(b, -.8, 3.5, -10.6, 1.6, 2.4, 1.6, metal(SIL, 5, 0))
    spec = [(0, 15, 30, 0, 2.2, 1.), (90, 14, 26, 1.6, 1.8, -.7), (45, 12, 20, 3.1, 1.5, .6), (135, 12, 22, 4.4, 1.3, -1.)]
    for k, (yaw, w, h, seed, dur, lean) in enumerate(spec):
        grp = r.bone(f'fire{k}', 'fx', (0, 2, 0))
        r.motion(grp, base=(0, yaw, 0))
        fl = r.bone(f'flame{k}', grp, (0, 2, 0))
        r.plate(fl, hflame_sprite(w, h, seed, lean), 0, 2, 0, 1)
        r.motion(fl, dur, combo(sway(7, 2, k * .27), sway(3, 0, k * .13, 2)))
    for k, (rad, up, dur) in enumerate([(5, 14, 3.0), (6, 22, 4.2), (4, 28, 2.4)]):
        orb = r.bone(f'spark{k}', 'fx', (0, up, 0))
        r.motion(orb, dur, spin(1, 1, 1 if k % 2 == 0 else -1), (0, k * 120, 0))
        r.box(orb, rad - .5, up, -.5, 1, 1, 1, _glow(HOLY, 5, 1.))
    return r


# ================================================================================================================ FLARE
@prop('pact_hunter', 'flare', 'stand')
def flare(r):
    r.bone('fx', 'root', (0, 0, 0))
    tilt = r.bone('tilt', 'fx', (0, 0, 0))
    r.motion(tilt, 2.5, sway(4, 2, 0), (0, 0, -6))
    # a red paper tube with a white band, a striker cap and a spike to plant it
    r.box(tilt, -.8, 0, -.8, 1.6, 6, 1.6, metal(STEEL, 3, .2))
    r.column(tilt, 0, 6, 0, 4, 14, Mat(BLOOD, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (1.1 if f in ('front', 'left') and i == 0 else 0)))
    r.column(tilt, 0, 11, 0, 4.4, 3, Mat(WH_, mid=3, vgrad=.2))
    r.column(tilt, 0, 20, 0, 4.6, 2, metal(STEEL, 3, .3))
    # the burning head: crossed flame tongues of ember, a white-hot core
    spec = [(0, 8, 14, 0, 1.4, .8), (90, 8, 13, 1.7, 1.2, -.6)]
    for k, (yaw, w, h, seed, dur, lean) in enumerate(spec):
        grp = r.bone(f'fire{k}', tilt, (0, 22, 0))
        r.motion(grp, base=(0, yaw, 0))
        fl = r.bone(f'flame{k}', grp, (0, 22, 0))
        spr = hflame_sprite(w, h, seed, lean)
        for y, x in zip(*np.nonzero(spr.a)):
            c = tuple(int(v) for v in spr.rgb[y, x])
            if c in HOLY: spr.rgb[y, x] = EMB[min(5, HOLY.index(c))]
        r.plate(fl, spr, 0, 22, 0, 1)
        r.motion(fl, dur, combo(sway(10, 2, k * .27), sway(4, 0, k * .13, 2)))
    r.box(tilt, -1.5, 22, -1.5, 3, 3, 3, _glow(HOLY, 5, 1.))
    # sparks flung out in a ring, thin and long, and a smoke tail
    for k in range(10):
        a = k * 36
        b = r.bone(f'sk{k}', tilt, (0, 27, 0))
        r.motion(b, .5 + (k % 4) * .1, sway(18, 2, k * .1), (0, a, 0))
        L = 5 + (k % 3) * 2
        r.box(b, -.5, 27 + (k % 2) * 2, -7 - (k % 3), 1, 1, L, _glow(EMB, 5 if k % 2 else 4, 1.))
    for k, (x, up, D) in enumerate([(-1, 34, 7), (2, 41, 6), (-1, 47, 5)]):
        b = r.bone(f'sm{k}', 'fx', (x, up, 0))
        r.motion(b, 5.0, spin(1, 1, 1), (0, k * 40, 0))
        box_puff(r, b, x, up, 0, D, k)
    return r


WH_ = ramp('7a7290', 'b0aac0', 'dedada', 'faf6ee', 'ffffff')


# ================================================================================================================ WINGBOOT
def wing_feather(w, h):
    """A long swept feather plate, root on the left, silver-white with a leading edge."""
    m = Mk(w, h).poly([(0, h * .5), (w * .15, h * .12), (w * .6, 0), (w - .5, h * .3), (w * .85, h * .55), (w - .5, h * .85), (w * .55, h), (w * .12, h * .88)]).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.where(np.abs(yy - h / 2 + .5) < .8, 1.0, 0.) - (xx % 5 == 0) * .4
    sp.layer(m, WH_, R=2, bias=2.4, adj=adj, ol=WH_[1], glow=None)
    retint(sp, m & (xx > w * .6), WH_, SIL)
    sp.g[m & (xx > w * .75)] = .5
    return sp


@prop('pact_hunter', 'wingboot', 'fly')
def wingboot(r):
    r.bone('fx', 'root', (0, 0, 0))
    up = 7
    leather = Mat(LEATH, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (.9 if f in ('front', 'left', 'top') and (i == 0 or j == 0) else 0))
    # the boot lies along z, toe toward -z: sole, foot, a tall shaft at the back, a silver toecap, cuff and buckle strap
    r.box('fx', -3.2, up - 5, -8, 6.4, 1.6, 16, Mat(STEEL, mid=1, vgrad=.2, detail=_edge))      # sole
    r.box('fx', -3.2, up - 3.4, -7, 6.4, 3.6, 12, leather)                                      # foot
    r.box('fx', -3, up - .2, 1, 6, 8, 6, leather)                                               # ankle and shaft
    r.box('fx', -3.4, up + 7.4, .6, 6.8, 2, 6.8, metal(SIL, 3, .3))                              # silver cuff
    r.box('fx', -3.2, up - 3.4, -11, 6.4, 3.6, 4.4, metal(SIL, 3, .4))                          # toecap
    r.box('fx', -2.6, up - 1.2, -11.4, 5.2, 1.5, 1.2, metal(SIL, 5, .1))
    r.box('fx', -3.4, up + 2.5, .6, 6.8, 1.1, 6.8, metal(SIL, 4, .1))                           # strap
    r.box('fx', -3.4, up + 2.2, 2.4, 1, 1.7, 1.8, _glow(HOLY, 5, .8))
    r.box('fx', -3.2, up - 5, 5, 6.4, 3, 3, Mat(STEEL, mid=2, vgrad=.2, detail=_edge))          # heel
    # a wing on each ankle, flapping
    for k, sgn in enumerate((-1, 1)):
        wb = r.bone(f'wing{k}', 'fx', (sgn * 3.4, up + 3, 4))
        r.motion(wb, .7, sway(20, 2, k * .5), (0, -sgn * 34, 0))
        r.flatplate(wb, wing_feather(18, 7), sgn * 12, up + 3, 5)
        wb2 = r.bone(f'wing{k}b', wb, (sgn * 4, up + 4, 4))
        r.motion(wb2, base=(0, -sgn * 14, 0))
        r.flatplate(wb2, wing_feather(13, 6), sgn * 9, up + 4.5, 7.5)
    # speed lines streaking back
    for k, (x, y, z, L) in enumerate([(-5, up - 2, 9, 14), (5, up - 2, 10, 12), (0, up + 5, 10, 10), (-2, up - 4, 14, 8)]):
        r.box('fx', x - .5, y - .5, z, 1, 1, L, _glow(SIL, 5 - k % 2, .9))
    return r


# ================================================================================================================ LENS
def lens_sprite(S=26):
    c = (S - 1) / 2
    yy, xx = np.mgrid[0:S, 0:S]
    dx, dy = xx - c, yy - c
    rr = np.hypot(dx, dy)
    sp = Spr(S, S)
    ring = (rr >= S / 2 - 3) & (rr <= S / 2 - .4)
    sp.layer(ring, SIL, R=2, bias=1.8, ol=SIL[1], lo=.2, hi=.95)
    glass = rr < S / 2 - 3
    sp.layer(glass, GLASS, flat=True, bias=-.2, outline=False)
    sp.g[glass] = .25
    # a highlight arc upper left
    hl = glass & (rr > S / 2 - 7) & (dx + dy < -S * .22) & (dx + dy > -S * .42)
    sp.paint([(x, y) for y, x in zip(*np.nonzero(hl))], GLASS[5], .6)
    # the eye: an almond with a slit pupil
    ey = np.abs(dy) <= 3.8 * np.sqrt(np.clip(1 - (dx / 7.5) ** 2, 0, 1))
    eye = glass & ey & (np.abs(dx) < 7.5)
    sp.layer(eye, HOLY, flat=True, bias=2.0, outline=True, ol=HOLY[1], glow=eye)
    iris = glass & (np.hypot(dx / 1.6, dy / 3.4) <= 1.0)
    sp.layer(iris, STEEL, flat=True, bias=-1, outline=False)
    sp.g[iris] = 0
    return sp


@prop('pact_hunter', 'lens', 'stand')
def lens(r):
    r.bone('fx', 'root', (0, 0, 0))
    sw = r.bone('sw', 'fx', (0, 12, 0))
    r.motion(sw, 5.0, sway(28, 1, 0))
    tl = r.bone('tl', sw, (0, 12, 0))
    r.motion(tl, 3.0, sway(5, 2, .25), (0, 0, 8))
    spr = lens_sprite(26)
    r.plate(tl, spr, 0, 14, -.5, 1)
    r.plate(tl, spr, 0, 14, .5, 1)
    # collar and a leather-wrapped handle
    r.box(tl, -2, 10.5, -1.5, 4, 3, 3, metal(SIL, 3, .4))
    r.box(tl, -1.4, 1, -1.4, 2.8, 9.5, 2.8, Mat(LEATH, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (.8 if j % 3 == 0 else 0) + (_edge(f, i, j, W, H))))
    r.box(tl, -2, 0, -2, 4, 1.5, 4, metal(SIL, 4, .3))
    return r


# ================================================================================================================ LANTERN
@prop('pact_hunter', 'lantern', 'stand')
def lantern(r):
    r.bone('fx', 'root', (0, 0, 0))
    iron = metal(STEEL, 3, .5)
    # a shepherd's-crook post with a curl of iron at the top
    r.column('fx', 0, 0, 0, 7, 1.5, Mat(STEEL, mid=1, vgrad=.2))
    r.box('fx', -1, 1.5, -1, 2, 25, 2, iron)
    r.box('fx', -1, 26.5, -1, 2, 2, 2, iron)
    r.box('fx', 0, 27, -1, 5, 2, 2, iron)
    r.box('fx', 4, 25, -1, 2, 4, 2, iron)
    sw = r.bone('swing', 'fx', (5, 25, 0))
    r.motion(sw, 3.0, sway(7, 2, 0))
    for k in range(3):
        r.box(sw, 4.4 if k % 2 == 0 else 4.8, 22.5 - k * 1.5, -.6 if k % 2 == 0 else -1, 1.2 if k % 2 == 0 else .4, 1.3, 1.2 if k % 2 == 0 else 2, metal(SIL, 3, .2))
    cx = 5
    # the lantern: base, four corner posts, glowing panes with a dark cross-cut, a roof and a ring
    r.column(sw, cx, 8, 0, 9, 2, iron)
    pane = Mat(HOLY, mid=3, face=NG, glow=1., bevel=False, vgrad=0, detail=lambda f, i, j, W, H: (-3, 1.) if False else 0)
    r.box(sw, cx - 3, 10, -3, 6, 9, 6, pane)
    for (x, z) in [(-4, -4), (3, -4), (-4, 3), (3, 3)]:
        r.box(sw, cx + x, 9.5, z, 1.2, 10.5, 1.2, iron)
    cross = Mat(STEEL, mid=1, face=NG, bevel=False)
    for sgn, f in ((-1, 0), (1, 1)):
        r.box(sw, cx - .4, 10, sgn * 3.7 - (0 if sgn > 0 else .6), .8, 9, .6, cross)
        r.box(sw, cx - 3, 14.2, sgn * 3.7 - (0 if sgn > 0 else .6), 6, .8, .6, cross)
        r.box(sw, sgn * 3.7 + cx - (0 if sgn > 0 else .6), 10, -.4, .6, 9, .8, cross)
        r.box(sw, sgn * 3.7 + cx - (0 if sgn > 0 else .6), 14.2, -3, .6, .8, 6, cross)
    r.column(sw, cx, 19.5, 0, 9, 2, iron)
    r.column(sw, cx, 21.5, 0, 6, 2, iron)
    r.column(sw, cx, 23.5, 0, 3, 1.5, metal(SIL, 4, .2))
    r.box(sw, cx - 1, 25, -.5, 2, .6, 1, metal(SIL, 3, .2))
    r.box(sw, cx - 1.5, 12.2, -1.5, 3, 3, 3, _glow(HOLY, 5, 1.))
    # a halo of motes round it
    for k in range(5):
        b = r.bone(f'm{k}', sw, (cx, 14, 0))
        r.motion(b, 3.0 + k * .7, spin(1, 1, 1 if k % 2 else -1), (0, k * 72, 0))
        r.box(b, cx - .5, 11 + (k * 3) % 8, -9 - (k % 2) * 2, 1, 1, 1, _glow(HOLY, 5, 1.))
    return r


# ================================================================================================================ STAKE
@prop('pact_hunter', 'stake', 'stand')
def stake(r):
    r.bone('fx', 'root', (0, 0, 0))
    # cracked earth where it is driven in
    r.column('fx', 0, 0, 0, 10, 1.5, Mat(EARTH, mid=1, vgrad=.2, face={**FACE_LV, 'top': .6}, detail=lambda f, i, j, W, H: blot(i, j, 2, 5) * .8))
    sil = lambda mid: Mat(SIL, mid=mid, vgrad=.5, detail=lambda f, i, j, W, H: (1.2 if f in ('front', 'left') and i == 0 else 0) + (-.4 if f in ('right', 'back') and i == W - 1 else 0))
    # the shank, tapering to the point at the ground
    for (w, h, up, mid) in [(1.6, 4, 1.5, 4), (2.6, 5, 5.5, 3), (3.4, 6, 10.5, 3), (4, 6, 16.5, 3)]:
        r.column('fx', 0, up, 0, w, h, sil(mid))
    r.box('fx', -.5, 1.5, -.5, 1, 4, 1, _glow(SIL, 5, .8))                                   # the glinting point
    # a cross guard, a wrapped grip and a ring pommel
    r.box('fx', -7, 22.5, -1.5, 14, 2, 3, metal(STEEL, 3, .4))
    r.box('fx', -7.4, 22, -1.8, 1.6, 3, 3.6, metal(SIL, 4, .2))
    r.box('fx', 5.8, 22, -1.8, 1.6, 3, 3.6, metal(SIL, 4, .2))
    r.column('fx', 0, 24.5, 0, 3, 8, Mat(LEATH, mid=3, vgrad=.4, detail=lambda f, i, j, W, H: (.9 if j % 2 == 0 else -.3) + _edge(f, i, j, W, H)))
    for (x, y, w, h) in [(-3, 32.5, 6, 1.4), (-3, 36.3, 6, 1.4), (-3, 33.5, 1.4, 3.8), (1.6, 33.5, 1.4, 3.8)]:
        r.box('fx', x, y, -.8, w, h, 1.6, metal(SIL, 4, .2))
    # a faint holy glint travelling up the blade
    g = r.bone('glint', 'fx', (0, 6, 0))
    r.motion(g, 2.0, sway(40, 1, 0))
    r.box(g, 1.9, 6, -.5, .8, 12, 1, _glow(HOLY, 4, .8))
    return r
