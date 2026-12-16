"""Fix pass, group "guns": the Gunwarden shot rebuilt so the bullet outshines its muzzle flash, and the powder keg blast
(docs/ART_FX.md, "Fix pass").

gunwarden_bullet    a silver ball with a hot tip and a four-segment tracer streak (orange, yellow, white, fading)
gunwarden_muzzle_flash  a small crisp star (about half a block in the game) that lives two or three ticks
gunwarden_impact    the puff where a shot lands: orange sparks, grey puffs
gunwarden_blast     the keg blast: an expanding sphere of smoke puffs lit orange from below, a core flare and a ring of fire
gunwarden_stave     a splintered barrel stave with an iron band, thrown out of the blast
gunwarden_caltrops  the old caltrops with four tall marker posts and pennants, so the patch reads from a distance
"""
import math

from art_fx_fix_lib import AX, B, G, comet_tail, spin_bone
from art_fx_lib import FACE_LV, Mat, blot, prop, ramp

SPARK = ramp('5a1404', 'b83c08', 'f07818', 'ffb030', 'ffe070', 'fffbd0')
GUN = ramp('101216', '22262e', '3c424e', '5c6474', '8a94a6', 'c0c8d8')
SMOKE = ramp('14141a', '2a2a32', '46444e', '67636f', '8c8896', 'b4b0be')
WOOD = ramp('1e1208', '3e2610', '5e3c1c', '7e5428', 'a07038')
SILVER = ramp('2c3040', '5a647c', '94a0bc', 'c8d2e8', 'eef4ff', 'ffffff')
BRASS = ramp('2a1806', '5e380e', '9a6418', 'cc9428', 'f0c850', 'fff0a0')
FLAG = ramp('3a0a06', '7a1a0c', 'b8321a', 'e8602a', 'ff9a48')


@prop('gunwarden', 'bullet', 'fly')
def gunwarden_bullet(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -16
    # the round: a hot tip, a fat silver ball and a brass-ringed base
    G(r, 'fx', 0, AX, z, 2, 2, 2, SPARK, mid=5)
    B(r, 'fx', 0, AX, z + 2, 4, 4, 2, SILVER, mid=4, glow=.5)
    B(r, 'fx', 0, AX, z + 4, 7, 7, 4, SILVER, mid=4, glow=.35)
    B(r, 'fx', 0, AX, z + 8, 7, 7, 3, SILVER, mid=3, glow=.2)
    B(r, 'fx', 0, AX, z + 11, 5, 5, 2, BRASS, mid=3, glow=.3)
    # the tracer: four separate, thinning and cooling segments (orange fire to a pale streak)
    zz = z + 14
    for k, (w, h, d, rp, m, g) in enumerate([(6, 6, 6, SPARK, 4, .95), (5, 5, 6, SPARK, 3, .8), (4, 4, 5, SPARK, 2, .6), (2, 2, 5, SPARK, 1, .4)]):
        G(r, 'fx', 0, AX, zz, w, h, d, rp, mid=m, g=g)
        zz += d + 1
    return r


@prop('gunwarden', 'muzzle_flash', 'stand')
def gunwarden_muzzle_flash(r):
    r.bone('fx', 'root', (0, 0, 0))
    cy = 8
    # a compact star: a white-hot core, four rays and a forward cone of sparks (the game draws it at about 0.4 scale)
    G(r, 'fx', 0, cy, -3, 6, 6, 6, SPARK, mid=5, g=1.)
    for (w, h) in [(22, 3), (3, 22), (14, 6), (6, 14)]:
        G(r, 'fx', 0, cy, -2, w, h, 4, SPARK, mid=4, g=.95)
    G(r, 'fx', 0, cy, -14, 4, 4, 12, SPARK, mid=3, g=.9)           # the cone straight ahead
    G(r, 'fx', 0, cy, -22, 2, 2, 8, SPARK, mid=4, g=.9)
    return r


@prop('gunwarden', 'impact', 'stand')
def gunwarden_impact(r):
    r.bone('fx', 'root', (0, 0, 0))
    cy = 9
    # where the round hits: a bright core, six spark rays thrown out in 3D and three small grey puffs of dust
    G(r, 'fx', 0, cy, -3, 6, 6, 6, SPARK, mid=5, g=1.)
    for (dx, dy, dz) in [(11, 0, 0), (-11, 0, 0), (0, 11, 0), (0, -9, 0), (7, 7, -7), (-7, 7, 7), (7, -5, 7), (-7, -5, -7)]:
        G(r, 'fx', dx, cy + dy, dz - 1.5, 3, 3, 3, SPARK, mid=4 if dx or dz else 3, g=.9)
    for (dx, dy, dz, s) in [(-8, -6, -6, 7), (9, -5, 5, 6), (0, 4, 9, 5)]:
        B(r, 'fx', dx, cy + dy, dz - s / 2, s, s, s, SMOKE, mid=3, glow=0)
    return r


def _puff(r, bone, cx, cy, cz, s, lit=True):
    def d(face, i, j, W, H):
        if lit and face == 'bottom':
            return (SPARK[3], .75)
        if lit and face in ('front', 'left', 'right', 'back') and j >= H - 2:
            return (SPARK[2], .55)
        return blot(i, j, 2, 5 + int(cx)) * .45
    m = Mat(SMOKE, mid=3, vgrad=.5, detail=d)
    k = max(2, s // 4 * 2 - 0)                         # a rounded lump: three boxes crossed, each short by a notch on two axes
    n = s - 4
    r.box(bone, cx - s / 2, cy - n / 2, cz - n / 2, s, n, n, m)
    r.box(bone, cx - n / 2, cy - s / 2, cz - n / 2, n, s, n, m)
    r.box(bone, cx - n / 2, cy - n / 2, cz - s / 2, n, n, s, m)
    r.box(bone, cx - (s - 2) / 2, cy - (s - 2) / 2, cz - (s - 2) / 2, s - 2, s - 2, s - 2, m)


@prop('gunwarden', 'blast', 'stand')
def gunwarden_blast(r):
    r.bone('fx', 'root', (0, 0, 0))
    # the core flare, then a rough sphere of eight smoke puffs around it, then a ring of fire on the ground
    G(r, 'fx', 0, 15, -5, 10, 10, 10, SPARK, mid=5, g=1.)
    G(r, 'fx', 0, 15, -7, 14, 5, 14, SPARK, mid=3, g=.8)
    for (x, up, z, s) in [(0, 28, 0, 11), (-13, 19, 0, 11), (13, 19, 2, 11), (0, 19, -13, 11), (2, 19, 13, 11),
                          (-10, 8, -10, 10), (10, 8, -10, 10), (-10, 8, 10, 10), (10, 8, 10, 10)]:
        _puff(r, 'fx', x, up, z, s)
    for (x, z, a) in [(math.cos(k * math.tau / 8) * 19, math.sin(k * math.tau / 8) * 19, k) for k in range(8)]:
        G(r, 'fx', x, 3, z - 2.5, 5, 6, 5, SPARK, mid=3 + a % 2, g=.85)
        G(r, 'fx', x * 1.0, 8, z - 1, 3, 4, 3, SPARK, mid=4, g=.9)
    return r


@prop('gunwarden', 'stave', 'fly')
def gunwarden_stave(r):
    r.bone('fx', 'root', (0, 0, 0))
    t = spin_bone(r, 'fx', 'tumble', turns=1, dur=.55, axis=0)
    wood = Mat(WOOD, mid=3, detail=lambda f, i, j, W, H: -.9 if f in ('front', 'back', 'top', 'bottom') and i == W // 2 and W > 2 else 0)
    r.box(t, -2, AX - 1.5, -9, 4, 3, 18, wood)                         # the plank, splintered at one end
    r.box(t, -1, AX - 1.5, -12, 2, 3, 3, Mat(WOOD, mid=4))
    r.box(t, -2.5, AX - 2, -3, 5, 4, 3, Mat(GUN, mid=3, glow=0))       # the iron band still on it
    G(r, t, 0, AX + 1, 6, 2, 2, 3, SPARK, mid=4, g=.9)                  # a coal still burning on the broken end
    return r


@prop('gunwarden', 'caltrops', 'ground')
def gunwarden_caltrops(r):
    from art_fx_hunt import gunwarden_caltrops as first
    first(r)
    # four tall marker posts with orange pennants at the corners: the patch is a field of low spikes, the posts make it readable
    for (x, z, flip) in [(-15, -12, 1), (15, -12, -1), (-15, 12, -1), (15, 12, 1)]:
        r.box('fx', x - 1, 1, z - 1, 2, 18, 2, Mat(WOOD, mid=3))
        G(r, 'fx', x + flip * 3.5, 16, z - .5, 5, 4, 1, FLAG, mid=4, g=.8)
        G(r, 'fx', x + flip * 7, 15, z - .5, 3, 3, 1, FLAG, mid=3, g=.7)
        B(r, 'fx', x, 19.5, z - 1.5, 3, 3, 3, GUN, mid=3)
    return r
