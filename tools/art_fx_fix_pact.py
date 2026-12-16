"""Fix pass, group "pact": the weak props of the three pacts rebuilt (docs/ART_FX.md, "Fix pass").

vampire   mist (a swirling column of bat-shaped wisps with red eyes), soul (a wisp with a face and a wavering tail), lance
          (a crystal lance with a head 9 px across and a blood streak), drop (the Blood Rain drop gets a vertical streak)
werewolf  howl (a wolf head and three nested sound crescents), root (a twisting thorned root breaking the ground),
          hide (bark and fur plates that shimmer), bolt (a zig-zag fork of lightning, 6 blocks tall)
hunter    smoke (a grenade canister and a grey cloud around a core flare), jaw / jaw_closed (an open trap of two toothed jaws
          lying flat, and the same trap snapped shut), hook (a four-pronged grapnel trailing a chain), bolt (a crossbow bolt
          with fletching), flask (glass, shine, liquid), stake (a square wooden stake with iron bands)
"""
import math

import numpy as np

from art_fx_fix_lib import AX, B, G, comet_tail, ring_boxes, spin_bone
from art_fx_lib import FACE_LV, Mat, Mk, PROPS, Spr, blot, chain, prop, ramp, spin, sway

RUBY = ramp('1a0308', '4a0a16', '86122a', 'c01e3c', 'e8506a', 'ffb4c0')
OBS = ramp('05030a', '110a1c', '1e1530', '2e2246', '463a66', '6e6290')
MIST = ramp('3a0a18', '6a1228', '9a2040', 'c83a58', 'ee6a82', 'ffb4c4')
SOULP = ramp('4a1a2c', '7a2c48', 'b44a68', 'e08aa4', 'ffc4d4', 'ffffff')
BLOODD = ramp('1a0308', '4a0a16', '86122a', 'c01e3c', 'e8506a', 'ffb4c0')
MOON = ramp('141a38', '2c3a70', '5a70b4', '98b0e4', 'd4e2fa', 'ffffff')
BARK = ramp('120c06', '2c1e10', '4a3418', '6e4e26', '8c6a38', 'aa8850')
PELT = ramp('120c08', '2e2018', '4c3626', '6e5238', '9a7a56', 'c4a67c')
MOSSG = ramp('10180c', '243618', '3e5826', '5f7e34', '86a84c')
ROOT = ramp('0e0804', '24160a', '3e2814', '5c3e1e', '7c5a2e')
EARTH = ramp('140e0a', '2c1e14', '46301f', '664a2e', '86643e', 'a8845a')
THORNP = ramp('241c12', '54452e', '8a7656', 'bfae88', 'e2d6b2', 'f8f0d4')
AMBER = ramp('2a0c04', '6a2408', 'a8480e', 'd88a20', 'f4c040', 'fff0a0')
ZAP = ramp('1c2a6a', '3c60c0', '7cb0f4', 'c0e4ff', 'f4ffff')
STEEL = ramp('141820', '2c3442', '505c72', '808ea8', 'b4c2dc', 'e4eefc')
SIL = ramp('2a3040', '566078', '8c9ab4', 'c2cee4', 'eef4ff', 'ffffff')
LEATH = ramp('241408', '45290f', '6a4218', '8c5e2a', 'b08040')
ROPE = ramp('3a2a14', '6a5028', '98783e', 'c4a45e', 'e4cf92')
WOODH = ramp('1c1208', '3a2410', '5a3a1a', '7c5428', '9c7038')
SMK = ramp('1a1a20', '34343e', '545260', '78758a', 'a09eb2', 'c8c6d6')
EMB = ramp('4a1002', 'a83008', 'e86a14', 'ffa828', 'ffdc60', 'fff6c8')
HOLY = ramp('5c4c2c', 'a89058', 'e4d08c', 'fff0b8', 'fff9e0', 'ffffff')
GLASS = ramp('18344e', '3a688e', '76acd4', 'b4e0f6', 'e4f8ff', 'ffffff')
BLOODH = ramp('2a0408', '641018', 'a8202c', 'e8484c', 'ff8a84')
IRON = ramp('121418', '262b32', '454c56', '6c7480', '9aa4ae', 'cdd6de')


def band(period, dark=-1.0):
    def f(face, i, j, W, H):
        k = j if face in ('top', 'bottom') else (i if face in ('left', 'right') else None)
        return dark if k is not None and k > 0 and k % period == 0 else 0
    return f


def grain(period=3, dark=-.8):
    """Vertical wood grain on the sides of an upright box."""
    def f(face, i, j, W, H):
        return dark if face in ('front', 'back', 'left', 'right') and W > 2 and i % period == 1 else 0
    return f


# ================================================================================================================ vampire
def _bat_sprite():
    W, H = 23, 13
    k = 1.55
    pts = [(0, 1), (3, 4), (4.5, 0.5), (6.2, 3.4), (7.5, 2), (8.8, 3.4), (10.5, .5), (12, 4), (15, 1), (13.5, 6), (10.5, 5.2), (8.6, 9), (7.5, 7.4), (6.4, 9), (4.5, 5.2), (1.5, 6)]
    m = (Mk(W, H).poly([(x * k, y * k - 1) for x, y in pts]).circle(11.5, 5.2, 3.6).mask())
    sp = Spr(W, H)
    sp.layer(m, MIST, R=2, vgrad=-.3, bias=1.2, lo=.2, hi=.95, ol=MIST[1])
    sp.paint([(9, 4), (13, 4), (9, 5), (13, 5)], (255, 70, 80), 1.)         # the red eyes, two pixels each
    sp.paint([(10, 8), (11, 8), (12, 8)], MIST[0], 0.)
    return sp


@prop('pact_vampire', 'mist', 'stand')
def pact_vampire_mist(r):
    r.bone('col', 'root', (0, 0, 0))
    # the core: a thin twisting funnel of mist (thicker at the foot), no solid tower
    for (w, h, up, m) in [(8, 10, 0, 3), (6, 12, 10, 3), (4, 14, 22, 2), (3, 14, 36, 2)]:
        B(r, 'col', 0, up + h / 2, 0, w, h, w, MIST, mid=m, glow=.2, face={f: 0 for f in FACE_LV}, bevel=False)
    spr = _bat_sprite()
    # ten bat-shaped wisps spiralling up the column, each turning about it at its own speed, each tilted a little
    for k in range(10):
        h = 6 + k * 5.0
        rad = 17 - k * .9
        o = r.bone(f'o{k}', 'col', (0, h, 0))
        r.motion(o, 3.2 + (k % 3) * .7, spin(1, 1, 1 if k % 2 == 0 else -1), (0, k * 36, 0))
        w = r.bone(f'w{k}', o, (rad, h, 0))
        r.motion(w, 1.2 + k * .07, sway(9, 2, k * .13), (-14, 90, 0))
        r.plate(w, spr, rad, h - 6.5, 0, 1)
    return r


@prop('pact_vampire', 'soul', 'fly')
def pact_vampire_soul(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -12
    # a face: a pale 10 px skull of a wisp with two hollow eyes, a gaping mouth and a bright brow
    def face(f, i, j, W, H):
        if f != 'front':
            return 0
        if j in (2, 3, 4, 5) and i in (1, 2, 5, 6):
            return (OBS[1], 0.)
        if j in (7, 8) and 2 <= i <= 5:
            return (OBS[0], 0.)
        return 0
    B(r, 'fx', 0, AX, z, 8, 10, 8, SOULP, mid=4, glow=.7, detail=face)
    B(r, 'fx', 0, AX, z + 1, 10, 8, 7, SOULP, mid=4, glow=.7)
    B(r, 'fx', 0, AX, z + 8, 8, 8, 3, SOULP, mid=3, glow=.55)
    # the tail: four wavering segments that thin out and fade, each on its own joint
    prev = 'fx'
    zz = z + 11
    for k, (w, d) in enumerate([(7, 5), (6, 5), (4, 5), (2, 5)]):
        b = r.bone(f't{k}', prev, (0, AX, zz))
        r.motion(b, .9, sway(16, 1, k * .2))
        G(r, b, 0, AX, zz, w, w, d, SOULP, mid=max(1, 4 - k), g=.7 - .15 * k)
        prev, zz = b, zz + d
    return r


@prop('pact_vampire', 'lance', 'fly')
def pact_vampire_lance(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -32
    G(r, 'fx', 0, AX, z, 1, 1, 3, RUBY, mid=5)
    z += 3
    for (w, h, d, m) in [(3, 3, 4, 5), (5, 5, 5, 4), (8, 8, 6, 4), (9, 9, 5, 3), (6, 6, 4, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, RUBY, mid=m, glow=.45 if m >= 4 else .2, detail=lambda f, i, j, W, H: 1.2 if f == 'top' and W > 2 and i == W // 2 else 0)
        z += d
    for (bx, by) in ((-6, 0), (6, 0), (0, 6), (0, -6)):                  # crystal barbs about the head
        B(r, 'fx', bx, AX + by, z - 9, 2, 2, 6, RUBY, mid=5, glow=.5)
    B(r, 'fx', 0, AX, z, 4, 4, 13, OBS, mid=3, detail=band(4))
    z += 13
    B(r, 'fx', 0, AX, z - 3, 12, 2, 5, RUBY, mid=3)                       # crossguard of crystal
    B(r, 'fx', 0, AX, z - 3, 2, 12, 5, RUBY, mid=3)
    comet_tail(r, 'fx', z + 3, BLOODD, [(7, 7, 5), (6, 6, 4), (4, 4, 4), (2, 2, 3)], glow=.8, bright=4)
    return r


@prop('pact_vampire', 'drop', 'fly')
def pact_vampire_drop(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -18
    G(r, 'fx', 0, AX, z, 2, 2, 3, RUBY, mid=5)
    zz = z + 3
    for (w, h, d, m) in [(4, 4, 4, 4), (7, 7, 5, 4), (9, 9, 5, 3), (7, 7, 4, 3)]:
        B(r, 'fx', 0, AX, zz, w, h, d, RUBY, mid=m, glow=.35 if m == 4 else .15)
        zz += d
    G(r, 'fx', -2.5, AX + 2.5, z + 8, 2, 3, 1, RUBY, mid=5, g=1.)
    comet_tail(r, 'fx', zz + 1, BLOODD, [(6, 6, 5), (5, 5, 4), (3, 3, 4), (2, 2, 3)], glow=.8, bright=4)
    return r


# ================================================================================================================ werewolf
def _arc(w, h, t):
    """A sound crescent opening to the right-hand side (toward -z once the plate is turned): an arc of thickness t."""
    m = Mk(w, h)
    m.ellipse(0, h / 2, w - .5, h / 2 - .3, 255)
    m.ellipse(-t, h / 2, w - .5, h / 2 - .3 - t * .6, 0)
    return m.mask()


@prop('pact_werewolf', 'howl', 'stand')
def pact_werewolf_howl(r):
    r.bone('fx', 'root', (0, 0, 0))
    # a howling wolf of moon-silver built from boxes so it reads from every side: a mane-ruffed chest, a neck, then the head
    # (skull, long snout, dropped jaw with fangs, two ears, a glowing eye) thrown back with its muzzle to the sky
    B(r, 'fx', 0, 6, 3, 14, 12, 10, MOON, mid=3, detail=lambda f, i, j, W, H: -.8 if i % 3 == 0 and W > 2 else (.5 if j % 4 == 0 else 0))
    B(r, 'fx', 0, 15, 3, 9, 8, 8, MOON, mid=3)
    for dx in (-5, 5):
        B(r, 'fx', dx, 11, 2, 3, 7, 3, MOON, mid=2)                                 # mane spikes down the neck
    h = r.bone('head', 'fx', (0, 20, 3))
    r.motion(h, 2.4, sway(4, 0, 0), (-40, 0, 0))
    B(r, h, 0, 24, 0, 9, 9, 9, MOON, mid=4)                                          # skull
    B(r, h, 0, 24, -8, 6, 6, 8, MOON, mid=4, detail=lambda f, i, j, W, H: 1.0 if f == 'top' and i == W // 2 else 0)   # snout
    B(r, h, 0, 24, -11, 5, 4, 3, MOON, mid=5)
    G(r, h, 0, 26.6, -11.6, 2, 1, 1, MOON, mid=0, g=0)
    for dx in (-3.5, 3.5):
        B(r, h, dx, 31.5, 1, 2, 6, 3, MOON, mid=3)                                   # ears
        B(r, h, dx * .9, 35, 1, 1, 3, 2, MOON, mid=4)
        G(r, h, dx * 1.18, 26.5, -3.8, 1, 2, 3, MOON, mid=5, g=1.)                   # eyes, glowing
    j = r.bone('jaw', h, (0, 21, -2))
    r.motion(j, 1.2, sway(7, 0, 0), (28, 0, 0))
    B(r, j, 0, 20, -9, 4, 2, 9, MOON, mid=3)                                         # the dropped lower jaw
    for dx in (-1.8, 1.8):
        G(r, j, dx, 22.2, -8.5, 1, 2, 1, MOON, mid=5, g=.8)                          # lower fangs
        G(r, h, dx, 21.3, -9.5, 1, 2, 1, MOON, mid=5, g=.8)                          # upper fangs
    # the sound: three nested crescents of boxes (so they read from every side), centred on the muzzle and fanning out to the
    # sky ahead of it, each wider and fainter than the last
    cz, cu = -9, 33
    for k, (R, n, g) in enumerate([(13, 8, 1.0), (21, 12, .85), (29, 16, .7)]):
        for i in range(n):
            th = math.radians(40 + (i - (n - 1) / 2) * (92 / (n - 1)) * (1 - .12 * k))
            z = cz - R * math.cos(th)
            u = cu + R * math.sin(th)
            G(r, 'fx', 0, u, z - 2, 9 + 2 * k, 4, 4, MOON, mid=5 - k, g=g)
    return r


@prop('pact_werewolf', 'root', 'stand')
def pact_werewolf_root(r):
    r.bone('fx', 'root', (0, 0, 0))
    # the ground breaks: slabs of upturned earth and torn turf round the foot
    for (x, z, w, d, h) in [(-11, -3, 8, 7, 4), (7, -9, 9, 6, 5), (-4, 9, 8, 7, 3), (10, 5, 7, 7, 4), (-9, -11, 6, 5, 3), (0, -2, 12, 10, 3)]:
        B(r, 'fx', x, h / 2, z, w, h, d, EARTH, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 2, 3) * .6)
    for (x, z) in [(-7, 6), (11, -3), (-2, -12), (6, 10)]:
        B(r, 'fx', x, 5.5, z, 4, 3, 4, MOSSG, mid=3)
    wood = lambda k: Mat(ROOT, mid=3 if k % 2 else 2, vgrad=.5, detail=grain(3, -.9))
    segs = [(9, 9), (8, 9), (7, 9), (6, 8), (5, 8), (4, 7), (3, 6)]
    names = chain(r, 'fx', 'rt', (0, 3, 0), 0, segs, [0, 12, -18, 20, -16, 14, -12], wood,
                  anim=lambda k, n: (2.4 + k * .1, sway(7, 0, k * .15)))
    up = 3
    for k, ((w, h), nm) in enumerate(zip(segs, names)):
        # thorns: a spike forward and a spike to the side on alternating joints, reading from every side
        B(r, nm, 0, up + h * .55, -w / 2 - 2, 2, 2, 4, THORNP, mid=4, glow=0)
        B(r, nm, (w / 2 + 1.5) * (1 if k % 2 else -1), up + h * .35, 0, 4, 2, 2, THORNP, mid=4, glow=0)
        up += h
    B(r, names[-1], 0, up + 1, 0, 2, 4, 2, THORNP, mid=5, glow=.3)
    # a second, smaller root twisting out beside the first
    segs2 = [(6, 8), (5, 8), (4, 7), (3, 6)]
    names2 = chain(r, 'fx', 'rs', (9, 3, 4), 0, segs2, [0, -20, 22, -18], wood, anim=lambda k, n: (2.0 + k * .12, sway(9, 0, .4 + k * .2)))
    up = 3
    for k, ((w, h), nm) in enumerate(zip(segs2, names2)):
        B(r, nm, 9, up + h * .5, 4 - w / 2 - 1.5, 2, 2, 3, THORNP, mid=4, glow=0)
        up += h
    return r


@prop('pact_werewolf', 'hide', 'stand')
def pact_werewolf_hide(r):
    r.bone('fx', 'root', (0, 0, 0))
    plate = Mat(BARK, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (-.9 if f in ('front', 'back') and i % 3 == 1 else 0) + (.9 if f == 'front' and j == 1 else 0))
    # three overlapping bark plates curved round a shoulder, each shimmering on its own, with fur tufts on the upper edge
    for k, (x, yaw, up, h) in enumerate([(-8, 28, 4, 15), (0, 0, 7, 17), (8, -28, 4, 15)]):
        b = r.bone(f'p{k}', 'fx', (x, up, 0))
        r.motion(b, 1.8, sway(7, 0, k * .33), (0, yaw, 0))
        r.box(b, x - 4.5, up, -2, 9, h, 3, plate)
        B(r, b, x, up + h + 1.5, -.5, 9, 3, 4, PELT, mid=4, detail=lambda f, i, j, W, H: -.7 if i % 2 else .4)
        for (dx, dy) in ((-3, 0), (0, 2), (3, 0)):
            B(r, b, x + dx, up + h + 4 + dy, -.5, 2, 3, 2, PELT, mid=5 if dy else 4)
        G(r, b, x, up + h * .62, -2.5, 1, 6, 1, MOSSG, mid=4, g=.5)        # a shimmer in the bark
        G(r, b, x + 2, up + h * .3, -2.5, 1, 4, 1, MOSSG, mid=4, g=.5)
    B(r, 'fx', 0, 20, -.5, 6, 2, 2, MOSSG, mid=3)
    return r


def _bolt_sprite(flip):
    W, H = 30, 112
    zig = [(15, 0), (8, 18), (22, 32), (7, 52), (23, 68), (9, 88), (15, 111)]
    if flip:
        zig = [(W - 1 - x, y) for x, y in zig]
    fork = [(22 if not flip else W - 1 - 22, 32), (28 if not flip else W - 1 - 28, 46), (24 if not flip else W - 1 - 24, 58)]
    outer = Mk(W, H).line(zig, 6.0).line(fork, 4.0).mask()
    mid = Mk(W, H).line(zig, 3.6).line(fork, 2.2).mask()
    core = Mk(W, H).line(zig, 1.6).line(fork, 1.0).mask()
    sp = Spr(W, H)
    for m, col, g in ((outer, ZAP[1], .55), (mid, ZAP[2], .85), (core, ZAP[4], 1.)):
        for y, x in zip(*np.nonzero(m)):
            sp.paint_any([(x, y)], col, g)
    return sp


@prop('pact_werewolf', 'bolt', 'stand')
def pact_werewolf_bolt(r):
    """Fork lightning 7 blocks tall: two crossed plates of a zig-zag bolt (a white core in a pale-blue glow) with a side fork,
    and a low splash flash at its foot."""
    r.bone('fx', 'root', (0, 0, 0))
    b0 = r.bone('p0', 'fx', (0, 0, 0))
    r.plate(b0, _bolt_sprite(False), 0, 2, 0, 1)
    b1 = r.bone('p1', 'fx', (0, 0, 0))
    r.motion(b1, base=(0, 90, 0))
    r.plate(b1, _bolt_sprite(True), 0, 2, 0, 1)
    G(r, 'fx', 0, 1.5, 0, 18, 2, 4, ZAP, mid=4, g=.9)
    G(r, 'fx', 0, 1.5, 0, 4, 2, 18, ZAP, mid=4, g=.9)
    G(r, 'fx', 0, 2.5, 0, 6, 4, 6, ZAP, mid=5, g=1.)
    return r


# ================================================================================================================ hunter
@prop('pact_hunter', 'smoke', 'stand')
def pact_hunter_smoke(r):
    r.bone('fx', 'root', (0, 0, 0))
    # the canister stands in front: a grey 7 x 14 grenade body, a brass collar, a pin ring, a nozzle spitting a core flare
    B(r, 'fx', 0, 7, -8, 7, 14, 7, STEEL, mid=3, detail=band(3, -.9))
    B(r, 'fx', 0, 15, -8, 5, 3, 5, AMBER, mid=3, glow=.2)
    ring_boxes(r, 'fx', 4.5, 17, -8, 4, 5, 2, 1, AMBER, mid=4)
    G(r, 'fx', 0, 12, -2, 9, 9, 9, EMB, mid=5, g=1.)                           # the core flare at the mouth
    G(r, 'fx', 0, 12, -2, 15, 3, 15, EMB, mid=3, g=.8)
    def lit(face, i, j, W, H):
        if face == 'bottom':
            return (EMB[2], .5)
        return blot(i, j, 2, 7) * .5
    # the grey cloud billows out of the nozzle, wider as it rises: three tiers of puffs
    for (x, up, z, sz) in [(0, 12, 5, 10), (-7, 10, 9, 9), (7, 10, 9, 9), (0, 22, 9, 12), (-10, 20, 5, 10), (10, 20, 5, 10), (-4, 32, 9, 11), (6, 32, 6, 10), (0, 40, 9, 8)]:
        m = Mat(SMK, mid=3, vgrad=.5, detail=lit)
        n = sz - 4
        r.box('fx', x - sz / 2, up - n / 2, z - n / 2, sz, n, n, m)
        r.box('fx', x - n / 2, up - sz / 2, z - n / 2, n, sz, n, m)
        r.box('fx', x - n / 2, up - n / 2, z - sz / 2, n, n, sz, m)
    return r


def _teeth(r, bone, pts, h, rp, tip, w=2):
    for (x, z) in pts:
        B(r, bone, x, 2.5 + h / 2, z, w, h, w, rp, mid=4, glow=.2)
        G(r, bone, x, 2.5 + h, z, w, 1, w, tip, mid=5, g=.6)


@prop('pact_hunter', 'jaw', 'stand')
def pact_hunter_jaw(r):
    """The trap, set: two toothed half-rings lying flat either side of a pressure plate, a spring bar behind, a chain."""
    r.bone('fx', 'root', (0, 0, 0))
    B(r, 'fx', 0, 1, 0, 8, 2, 8, IRON, mid=3, glow=0)
    G(r, 'fx', 0, 2.2, 0, 4, 1, 4, AMBER, mid=4, g=.5)                       # the pressure plate
    for side in (-1, 1):
        for k in range(7):
            a = -math.pi / 2 + math.pi * k / 6
            ax_ = side * (4.5 + math.cos(a) * 7.5)
            az = math.sin(a) * 11
            B(r, 'fx', ax_ + side * 1, 1.5, az, 5, 3, 5, IRON, mid=3, glow=0)
        for k in range(7):
            a = -math.pi / 2 + math.pi * k / 6
            tx = side * (4.5 + math.cos(a) * 7.5) - side * 2.5
            tz = math.sin(a) * 11
            B(r, 'fx', tx, 5.5, tz, 2, 5, 2, SIL, mid=4, glow=.25)
            G(r, 'fx', tx, 8.5, tz, 1, 1, 1, SIL, mid=5, g=.8)
    for (x, up, z, w, d) in [(-16, 2.5, 9, 3, 3), (16, 2.5, 9, 3, 3)]:
        B(r, 'fx', x, up, z, w, 3, d, IRON, mid=2)
    B(r, 'fx', 0, 2.5, 12.5, 16, 2, 2, IRON, mid=3)                           # the spring bar
    for k in range(4):                                                         # chain links trailing behind
        B(r, 'fx', 0, 1.5, 14 + k * 3, 3 if k % 2 else 2, 2 if k % 2 else 3, 3, IRON, mid=3)
    return r


@prop('pact_hunter', 'jaw_closed', 'stand')
def pact_hunter_jaw_closed(r):
    """The trap, snapped: both jaws stand up on edge as two arches that meet along the middle, their teeth locked across the
    gap, a flash on the bite and the chain behind."""
    r.bone('fx', 'root', (0, 0, 0))
    B(r, 'fx', 0, 1, 0, 10, 2, 14, IRON, mid=3)
    for side in (-1, 1):
        for k in range(9):
            a = math.pi * k / 8
            z = -math.cos(a) * 11
            up = 2 + math.sin(a) * 11
            B(r, 'fx', side * 2.5, up + 2, z, 3, 4, 4, IRON, mid=3 if side < 0 else 4)
            if (k + (side > 0)) % 2 == 0:
                B(r, 'fx', 0, up + 2, z, 4, 2, 2, SIL, mid=5, glow=.35)
    G(r, 'fx', 0, 14, 0, 6, 5, 6, EMB, mid=5, g=1.)
    G(r, 'fx', 0, 14, 0, 14, 2, 2, EMB, mid=4, g=.9)
    G(r, 'fx', 0, 14, 0, 2, 2, 14, EMB, mid=4, g=.9)
    for k in range(3):
        B(r, 'fx', 0, 1.5, 9 + k * 3, 3 if k % 2 else 2, 2 if k % 2 else 3, 3, IRON, mid=3)
    return r


@prop('pact_hunter', 'hook', 'fly')
def pact_hunter_hook(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -26
    # a four-pronged grapnel: a steel shank, four curved prongs spread 14 px, a rope ring, then a chain streaming back
    G(r, 'fx', 0, AX, z, 2, 2, 3, SIL, mid=5)
    B(r, 'fx', 0, AX, z + 3, 4, 4, 14, STEEL, mid=3, detail=band(4))
    for (dx, dy) in ((-1, 0), (1, 0), (0, 1), (0, -1)):
        p = (dx * 5, dy * 5)
        B(r, 'fx', p[0] * .45, AX + p[1] * .45, z + 12, 2 + abs(dx) * 1 if dx else 2, 2 if dx else 2 + 0, 6, STEEL, mid=4)
        B(r, 'fx', p[0] * 1.15, AX + p[1] * 1.15, z + 6, 2, 2, 6, SIL, mid=4, glow=.2)
        B(r, 'fx', p[0] * 1.45, AX + p[1] * 1.45, z + 1, 2, 2, 6, SIL, mid=5, glow=.35)
    ring_boxes(r, 'fx', 0, AX, z + 17, 7, 7, 3, 2, LEATH, mid=3)
    zz = z + 21
    for k in range(5):
        horiz = k % 2 == 0
        ring_boxes(r, 'fx', 0, AX, zz, 5 if horiz else 2, 2 if horiz else 5, 4, 1, IRON, mid=3 if horiz else 4)
        zz += 3
    comet_tail(r, 'fx', zz + 1, ROPE, [(3, 3, 4), (3, 3, 4), (2, 2, 4), (2, 2, 3)], glow=0, bright=3)
    return r


@prop('pact_hunter', 'bolt', 'fly')
def pact_hunter_bolt(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -26
    G(r, 'fx', 0, AX, z, 1, 1, 3, SIL, mid=5)
    z = -23
    for (w, h, d, m) in [(3, 3, 4, 4), (5, 5, 4, 4), (7, 7, 3, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, STEEL, mid=m, glow=.25 if m == 4 else 0, detail=lambda f, i, j, W, H: 1.0 if f == 'top' and W > 2 and i == W // 2 else 0)
        z += d
    B(r, 'fx', 0, AX, z, 3, 3, 16, WOODH, mid=3, detail=band(4))
    z += 16
    # three leather fletching vanes (two crossed, one dropped) 9 px across
    B(r, 'fx', 0, AX, z - 4, 10, 1, 8, LEATH, mid=4)
    B(r, 'fx', 0, AX, z - 4, 1, 10, 8, LEATH, mid=3)
    B(r, 'fx', 0, AX, z - 4, 1, 1, 9, SIL, mid=4)
    comet_tail(r, 'fx', z + 6, STEEL, [(5, 5, 4), (4, 4, 3), (2, 2, 3)], glow=.5, bright=4)
    return r


@prop('pact_hunter', 'flask', 'fly')
def pact_hunter_flask(r):
    r.bone('fx', 'root', (0, 0, 0))
    h = spin_bone(r, 'fx', 'flask', turns=1, dur=.8, axis=0)
    # a stout holy-water flask: 12 px glass belly, glowing white-gold water, a stoppered neck and a bright shine
    B(r, h, 0, AX, -6, 12, 10, 12, GLASS, mid=3, glow=.1)
    B(r, h, 0, AX, -5, 10, 12, 10, GLASS, mid=3, glow=.1)
    B(r, h, 0, AX - 1, -4.5, 9, 8, 9, HOLY, mid=4, glow=.7)
    B(r, h, 0, AX + 8, -2.5, 5, 5, 5, GLASS, mid=3)
    B(r, h, 0, AX + 11.5, -2, 4, 3, 4, LEATH, mid=3)
    G(r, h, -3, AX + 3, -6.5, 2, 4, 1, GLASS, mid=5, g=1.)
    G(r, h, 3, AX - 2, -6.5, 2, 2, 1, HOLY, mid=5, g=1.)
    comet_tail(r, 'fx', 12, GLASS, [(6, 6, 4), (5, 5, 3), (3, 3, 3)], glow=.7, bright=4)
    return r


@prop('pact_hunter', 'stake', 'stand')
def pact_hunter_stake(r):
    """A wooden stake, plainly not a sword: a square timber 5 px thick, bark and knots, a long sharpened foot (it is driven
    point-down), a rough split head and two iron bands with rivets."""
    r.bone('fx', 'root', (0, 0, 0))
    wood = Mat(WOODH, mid=3, vgrad=.35, detail=lambda f, i, j, W, H: (-.9 if f in ('front', 'back', 'left', 'right') and W > 2 and i % 3 == 1 else 0) + (-.7 if f in ('front', 'right') and j % 9 == 4 and W > 2 else 0))
    pale = Mat(WOODH, mid=4, vgrad=.3, detail=grain(2, -.6))
    for (w, h, up) in [(1, 3, 0), (2, 3, 3), (3, 3, 6), (4, 3, 9)]:       # the sharpened foot, point down
        r.box('fx', -w / 2, up, -w / 2, w, h, w, pale)
    r.box('fx', -2.5, 12, -2.5, 5, 24, 5, wood)
    r.box('fx', -2, 36, -2, 4, 2, 4, pale)                                  # the cut head
    r.box('fx', -1.5, 38, 0, 3, 3, 2, pale)                                 # a splinter
    iron = Mat(IRON, mid=3, vgrad=.5, detail=lambda f, i, j, W, H: (1.0 if j == 0 else 0))
    for up in (16, 29):
        r.box('fx', -3.5, up, -3.5, 7, 3, 7, iron)
        for (x, z) in [(-1.5, -3.8), (1.5, -3.8)]:
            r.box('fx', x - .5, up + 1, z, 1, 1, 1, Mat(SIL, mid=5, flat=True))
    r.box('fx', -1, 24, -3, 2, 3, 1, Mat(WOODH, mid=1, flat=True))          # a dark knot
    return r
