"""Fix pass, group "bolts": the thin bloodline projectiles rebuilt as fat, readable comets (docs/ART_FX.md, "Fix pass").

Each one has a head at least 6 to 8 px across, a bright core and a tail of three or four separate, shrinking and dimming segments
on +z (the game tilts the prop along the flight, so a falling one streaks vertically). Spinning projectiles (axes, flasks, stars)
spin their head in a bone of the rig, never the tail. Registered after the first generation, so these builders replace the old ones.
"""
import math

from art_fx_fix_lib import AX, B, G, comet_tail, fins, ring_boxes, spin_bone, taper, flick
from art_fx_lib import Mat, prop, ramp, spin, sway

BLOOD = ramp('1c0308', '4a0a14', '8a1424', 'c42238', 'f0505e', 'ffc0c0')
INK = ramp('080208', '1c0610', '3a101c', '5e1a2a', '8e2a3c', 'c04458')
GILT = ramp('2c1e06', '6a4a14', 'b48a28', 'e4c458', 'fff0a0')
LEAF = ramp('0a2010', '1c4a1c', '2e7a2a', '4ea03c', '86c850', 'c8ec84')
BARK = ramp('1a0e08', '3a2212', '5e3c1e', '86582c', 'b0803e', 'd4a45e')
THORNG = ramp('0c1408', '22301a', '3c4a2a', '5c6c3a', '88984e', 'bccc78')
SILV = ramp('10162c', '28386a', '5870a8', '96aedc', 'd2e0f6', 'fbfdff')
LAVN = ramp('1c1a3a', '3c3878', '6a64b0', '9c98d8', 'cbc8f2', 'f4f2ff')
GLAC = ramp('0a1830', '16386a', '2c70b4', '68b8e8', 'b4e6fa', 'f2ffff')
RIME = ramp('2a4666', '5886ae', '98c2dc', 'd0eaf6', 'ffffff')
WOOD = ramp('1a1008', '3a2410', '5c3a1a', '8a5e2c', 'b4864a', 'd8b070')
IRONB = ramp('0e1014', '262c36', '4a5464', '7a8696', 'aeb8c6', 'dce4ee')
ICEB = ramp('10243a', '24507c', '4a8cc0', '88c4ec', 'c4e8fa', 'f4ffff')
DG = ramp('4a3012', '8a621e', 'cc9a34', 'f0c85c', 'ffe99a', 'fffbe0')
WH = ramp('7a7290', 'b0aac0', 'dedada', 'faf6ee', 'ffffff')
SKY = ramp('243e78', '4672b8', '82b0e8', 'c0dcff', 'f2faff')
STEEL = ramp('040408', '0c0c16', '1a1a2a', '303046', '525672', '9a9cc4')
SHADOW = ramp('06040c', '140c26', '26184c', '3e2a7c', '6a4cc4', 'c0a8ff')
VEN = ramp('0c3a10', '1c7a22', '3cc83a', '9cff78', 'e0ffc0')
VIO = ramp('0a0618', '1e1042', '44288a', '7248d0', 'aa88f8', 'e8dcff')
MAG = ramp('180414', '480e3a', '861a68', 'c63a94', 'f07ac0', 'ffc8ea')
IRON = ramp('0e0e10', '24242a', '44444e', '6e6e7a', '9a9aa8', 'c8c8d4')
RAW = ramp('1c0608', '4a0e12', '8a1c1c', 'c43224', 'ee5a3a', 'ffb48a')
GLASSA = ramp('2a5a68', '58a0ac', '9ad8de', 'd8faf8', 'ffffff')
LIQ = ramp('1a1048', '3a2a98', '5a5ad8', '28b8b0', '9af8ea')
TEAL = ramp('04141c', '0c3440', '186672', '28a8a8', '70e4d8', 'dcfff6')
BRASS = ramp('2a1806', '64420e', 'a8802a', 'dcb850', 'fff0a0')
SPARK = ramp('5a1404', 'b83c08', 'f07818', 'ffb030', 'ffe070', 'fffbd0')
GUN = ramp('101216', '22262e', '3c424e', '5c6474', '8a94a6', 'c0c8d8')
SMOKE = ramp('14141a', '2a2a32', '46444e', '67636f', '8c8896', 'b4b0be')
BONE = ramp('2a2218', '5c4e3c', '968466', 'c8b890', 'e8dcb8', 'fbf4dc')
ROT = ramp('0e0f06', '262a10', '48561e', '708830', '9ab848', 'd0ec88')


def band(period, dark=-1.0, face_axes=('top', 'bottom')):
    """A painter detail: dark rings every `period` px along the length (z) of the box."""
    def f(face, i, j, W, H):
        k = j if face in face_axes else (i if face in ('left', 'right') else None)
        if k is not None and k % period == 0 and k > 0:
            return dark
        return 0
    return f


def spine(light=1.2):
    """A light line along the middle of the top face: a fuller, a ridge."""
    def f(face, i, j, W, H):
        if face == 'top' and W > 2 and i == W // 2:
            return light
        return 0
    return f


# ================================================================================================================ vesper rapier
@prop('vesper', 'rapier', 'fly')
def vesper_rapier(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -30
    # blade: needle, then a tapering fluted blade with a glowing fuller on its spine
    G(r, 'fx', 0, AX, z, 1, 1, 3, BLOOD, mid=5)
    z += 3
    for (w, h, d, m) in [(2, 2, 4, 5), (3, 3, 6, 4), (4, 4, 6, 4), (5, 5, 6, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, BLOOD, mid=m, glow=.5 if m >= 4 else .2, detail=spine(1.4))
        z += d
    # swept basket guard: a crossbar, two quillons that curl up and a small bell
    B(r, 'fx', 0, AX, z, 15, 2, 3, GILT, mid=3)
    B(r, 'fx', -6.5, AX + 1, z, 2, 7, 3, GILT, mid=3)
    B(r, 'fx', 6.5, AX + 1, z, 2, 7, 3, GILT, mid=3)
    B(r, 'fx', 0, AX + 3.5, z, 9, 2, 3, GILT, mid=2)
    z += 3
    B(r, 'fx', 0, AX, z, 3, 3, 8, INK, mid=2, detail=band(2, -.9, ('top', 'bottom', 'left', 'right')))
    z += 8
    G(r, 'fx', 0, AX, z, 5, 5, 3, GILT, mid=3, g=.55)
    z += 3
    comet_tail(r, 'fx', z + 1, BLOOD, [(7, 7, 5), (5, 5, 4), (4, 4, 4), (2, 2, 3)], glow=.9)
    return r


# ================================================================================================================ thornhide thorn dart
@prop('thornhide', 'thorn_dart', 'fly')
def thornhide_thorn_dart(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -24
    G(r, 'fx', 0, AX, z, 2, 2, 3, LEAF, mid=5)
    z += 3
    for (w, h, d, m) in [(3, 3, 4, 4), (5, 5, 4, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, THORNG, mid=m, glow=.45 if m == 4 else .2, detail=spine(1.0))
        z += d
    # four barbs flaring off the head
    for (bx, by) in ((-4, 0), (4, 0), (0, 4), (0, -4)):
        B(r, 'fx', bx, AX + by, z - 5, 2 if bx else 2, 2, 5, THORNG, mid=3)
    B(r, 'fx', 0, AX, z, 4, 4, 14, BARK, mid=3, detail=band(4))
    z += 14
    # leaf fletching: two long vanes and two short ones behind them
    B(r, 'fx', 0, AX, z - 2, 11, 1, 7, LEAF, mid=3)
    B(r, 'fx', 0, AX, z - 2, 1, 11, 7, LEAF, mid=2)
    B(r, 'fx', 0, AX, z + 4, 7, 1, 4, LEAF, mid=4, glow=.2)
    B(r, 'fx', 0, AX, z + 4, 1, 7, 4, LEAF, mid=3)
    comet_tail(r, 'fx', z + 9, LEAF, [(6, 6, 4), (5, 5, 3), (3, 3, 3)], glow=.7, bright=4)
    return r


# ================================================================================================================ moonhowl star shard
@prop('moonhowl', 'star_shard', 'fly')
def moonhowl_star_shard(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -24
    G(r, 'fx', 0, AX, z, 1, 1, 3, SILV, mid=5)
    B(r, 'fx', 0, AX, z + 3, 3, 3, 4, SILV, mid=4, glow=.4)
    B(r, 'fx', 0, AX, z + 7, 6, 6, 4, SILV, mid=4, glow=.3)
    # the star: a spinning head of four long points about a white core (arms 4 px thick at the root, 2 at the tip)
    s = spin_bone(r, 'fx', 'star', turns=1, dur=1.6, axis=2)
    z0 = z + 11
    for (w, h, m, g) in [(26, 2, 4, .6), (2, 26, 4, .6), (16, 5, 3, .35), (5, 16, 3, .35), (9, 9, 4, .5)]:
        B(r, s, 0, AX, z0, w, h, 4, SILV, mid=m, glow=g)
    G(r, s, 0, AX, z0 - 1, 7, 7, 6, SILV, mid=5, g=.9)
    B(r, 'fx', 0, AX, z + 16, 5, 5, 3, SILV, mid=3, glow=.2)
    comet_tail(r, 'fx', z + 20, SILV, [(7, 7, 4), (6, 6, 4), (4, 4, 3), (2, 2, 3)], glow=.7, bright=4)
    return r


# ================================================================================================================ bjorn spear and axe
@prop('bjorn', 'spear', 'fly')
def bjorn_spear(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -32
    # a leaf-shaped head: pointed, then fat, then narrowing to the socket
    G(r, 'fx', 0, AX, z, 1, 1, 3, ICEB, mid=5)
    z += 3
    for (w, h, d, m) in [(3, 2, 4, 4), (7, 2, 5, 3), (9, 3, 5, 3), (6, 2, 4, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, IRONB, mid=m, glow=.35 if m == 4 else 0, detail=spine(1.2))
        z += d
    B(r, 'fx', 0, AX + 1.5, z - 11, 2, 7, 9, IRONB, mid=3)           # the head is two-sided: a thin upright blade through it
    B(r, 'fx', 0, AX, z, 4, 4, 3, DG, mid=3)                          # gold socket
    z += 3
    B(r, 'fx', 0, AX, z, 3, 3, 17, WOOD, mid=3, detail=band(5))
    # wolf-fur tassel and a gold ring
    B(r, 'fx', 0, AX, z + 4, 5, 5, 2, DG, mid=3, glow=.4)
    B(r, 'fx', -2.5, AX - 3, z + 5, 2, 5, 4, BONE, mid=3)
    B(r, 'fx', 2.5, AX - 3, z + 5, 2, 5, 4, BONE, mid=4)
    z += 17
    comet_tail(r, 'fx', z + 1, SKY, [(6, 6, 5), (5, 5, 4), (4, 4, 4), (2, 2, 3)], glow=.7, bright=4)
    return r


@prop('bjorn', 'axe', 'fly')
def bjorn_axe(r):
    r.bone('fx', 'root', (0, 0, 0))
    h = spin_bone(r, 'fx', 'head', turns=1, dur=.55, axis=0)
    # haft along z (the axis the axe turns about), a bearded iron head standing up from it and a glowing rune
    B(r, h, 0, AX, -12, 3, 3, 24, WOOD, mid=3, detail=band(6))
    B(r, h, 0, AX, -14, 2, 2, 2, IRONB, mid=4)
    for (up, z0, z1, m) in [(3, -11, -3, 3), (6, -14, -3, 4), (9, -15, -4, 4), (12, -14, -5, 3), (15, -11, -7, 3)]:
        B(r, h, 0, AX + up, z0, 3, 3, z1 - z0, IRONB, mid=m, glow=.2 if m == 4 else 0)
    G(r, h, 1.7, AX + 9, -11, 1, 4, 4, ICEB, mid=5, g=.9)
    B(r, h, 0, AX - 3, 8, 3, 5, 5, IRONB, mid=3)
    # the tail is a separate bone-less streak: rune-blue sparks
    comet_tail(r, 'fx', 18, SKY, [(6, 6, 5), (5, 5, 4), (4, 4, 3)], glow=.7, bright=4)
    return r


# ================================================================================================================ frost ice lance
@prop('frost', 'ice_lance', 'fly')
def frost_ice_lance(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -30
    G(r, 'fx', 0, AX, z, 1, 1, 4, GLAC, mid=5)
    z += 4
    for (w, h, d, m) in [(3, 3, 5, 5), (5, 5, 5, 4), (7, 7, 6, 4), (5, 5, 5, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, ICEB, mid=m, glow=.4 if m == 5 else .2, detail=spine(1.2))
        z += d
    # frost spikes sprouting off the shoulders of the head
    for (bx, by) in ((-5, 0), (5, 0), (0, 5), (0, -5)):
        B(r, 'fx', bx, AX + by, z - 9, 2, 2, 6, GLAC, mid=5)
    B(r, 'fx', 0, AX, z, 4, 4, 12, RIME, mid=3)
    z += 12
    # rime feathers: crossed vanes at the butt
    B(r, 'fx', 0, AX, z - 4, 10, 1, 6, RIME, mid=4)
    B(r, 'fx', 0, AX, z - 4, 1, 10, 6, RIME, mid=3)
    comet_tail(r, 'fx', z + 3, RIME, [(6, 6, 5), (5, 5, 4), (4, 4, 4), (2, 2, 3)], glow=.7, bright=4)
    return r


# ================================================================================================================ dawn light lance
@prop('dawn', 'light_lance', 'fly')
def dawn_light_lance(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -32
    G(r, 'fx', 0, AX, z, 1, 1, 3, WH, mid=4)
    z += 3
    # a diamond head of white-gold light
    for (w, h, d) in [(3, 3, 3), (5, 5, 4), (8, 8, 5), (5, 5, 4)]:
        G(r, 'fx', 0, AX, z, w, h, d, WH, mid=4 if w < 8 else 3, g=.8)
        z += d
    # the winged shaft: two broad wings sweeping back
    B(r, 'fx', 0, AX, z, 3, 3, 12, DG, mid=3, glow=.35, detail=band(4))
    for k, (span, th, d) in enumerate([(14, 1, 5), (10, 1, 5)]):
        B(r, 'fx', 0, AX, z + 1 + k * 6, span, th, d, DG, mid=4, glow=.5)
    B(r, 'fx', 0, AX, z + 1, 1, 8, 5, DG, mid=4, glow=.5)
    z += 12
    comet_tail(r, 'fx', z + 2, WH, [(7, 7, 5), (5, 5, 4), (4, 4, 4), (2, 2, 3)], glow=.7, bright=3)
    return r


# ================================================================================================================ nightblade dart and dagger
@prop('nightblade', 'dart', 'fly')
def nightblade_dart(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -24
    G(r, 'fx', 0, AX, z, 1, 1, 3, VEN, mid=4)
    z += 3
    for (w, h, d, m) in [(3, 3, 4, 3), (5, 5, 4, 3), (4, 4, 3, 2)]:
        B(r, 'fx', 0, AX, z, w, h, d, VEN, mid=m, glow=.7 if m == 3 else .3)
        z += d
    B(r, 'fx', 0, AX, z, 4, 4, 12, STEEL, mid=3, detail=band(4))
    z += 12
    # black fletching: four vanes
    B(r, 'fx', 0, AX, z - 2, 11, 1, 7, STEEL, mid=2)
    B(r, 'fx', 0, AX, z - 2, 1, 11, 7, STEEL, mid=3)
    B(r, 'fx', 0, AX, z + 5, 7, 1, 4, SHADOW, mid=3, glow=.2)
    comet_tail(r, 'fx', z + 9, VEN, [(6, 6, 4), (5, 5, 3), (3, 3, 3)], glow=.9, bright=3)
    return r


@prop('nightblade', 'dagger', 'fly')
def nightblade_dagger(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -28
    G(r, 'fx', 0, AX, z, 1, 1, 3, SHADOW, mid=5)
    z += 3
    # a curved kukri blade: it belly widens, seen from above it bows to one side
    for (w, h, d, m, dx) in [(2, 3, 4, 3, 0), (3, 5, 5, 3, 0), (4, 6, 6, 3, .5), (4, 7, 6, 2, 1), (3, 5, 4, 2, 1)]:
        B(r, 'fx', dx, AX + 1, z, w, h, d, STEEL, mid=m, glow=.15, detail=spine(1.0))
        z += d
    B(r, 'fx', 1, AX - 2, z - 20, 1, 1, 20, SHADOW, mid=5, glow=1.)       # the violet edge gleam, low on the belly
    B(r, 'fx', 0, AX, z, 11, 2, 3, IRONB, mid=3)                        # guard
    z += 3
    B(r, 'fx', 0, AX, z, 3, 3, 8, WOOD, mid=2, detail=band(2, -.8, ('top', 'bottom', 'left', 'right')))
    z += 8
    B(r, 'fx', 0, AX, z, 5, 5, 3, IRONB, mid=3)
    z += 3
    comet_tail(r, 'fx', z + 1, SHADOW, [(6, 6, 5), (5, 5, 4), (4, 4, 4), (2, 2, 3)], glow=.7, bright=4)
    return r


# ================================================================================================================ lilin blood drop
@prop('lilin', 'blood_drop', 'fly')
def lilin_blood_drop(r):
    r.bone('fx', 'root', (0, 0, 0))
    # A slim comet, no longer a fat log (spells pass, 21/12/2026): a round bright head made of two crossed boxes around a white core, a nose,
    # and a long ribbon of twelve segments that thins by a pixel at a time into a single bead; the particle trail of the cast does the rest.
    z = -17
    G(r, 'fx', 0, AX, z, 2, 2, 2, MAG, mid=5)                          # the nose
    B(r, 'fx', 0, AX, z + 2, 6, 4, 5, MAG, mid=4, glow=.55)            # the head: two crossed boxes
    B(r, 'fx', 0, AX, z + 2, 4, 6, 5, MAG, mid=4, glow=.55)
    G(r, 'fx', 0, AX, z + 3, 3, 3, 3, MAG, mid=5, g=1.)                # the white-hot core
    G(r, 'fx', -1.5, AX + 2, z + 3, 2, 1, 2, MAG, mid=5, g=1.)         # the glossy highlight
    zz = z + 7
    segs = [(5, 5, 3), (4, 4, 3), (4, 4, 2), (3, 3, 3), (3, 3, 2), (2, 2, 3), (2, 2, 2), (2, 2, 2), (1, 1, 3), (1, 1, 2), (1, 1, 2), (1, 1, 1)]
    comet_tail(r, 'fx', zz, MAG, segs, glow=.9, bright=4, gap=0)
    return r


# ================================================================================================================ bloodmaw war chain
@prop('bloodmaw', 'war_chain', 'fly')
def bloodmaw_war_chain(r):
    r.bone('fx', 'root', (0, 0, 0))
    z = -34
    # the barbed hook at the front: a thick shank and three flared barbs
    G(r, 'fx', 0, AX, z, 2, 2, 3, RAW, mid=4)
    z = -31
    for (w, h, d, m) in [(3, 3, 4, 4), (5, 5, 4, 3)]:
        B(r, 'fx', 0, AX, z, w, h, d, IRON, mid=m, glow=.3 if m == 4 else 0)
        z += d
    for (bx, by) in ((-4, -2), (4, -2), (0, 4)):
        B(r, 'fx', bx, AX + by, z - 7, 2, 2, 6, IRON, mid=4)
    B(r, 'fx', 0, AX, z, 6, 6, 3, BONE, mid=2)
    z += 3
    # five heavy links, alternating flat and upright, each a real hollow frame 8 px across
    for k in range(5):
        ring_boxes(r, 'fx', 0, AX, z, 8 if k % 2 == 0 else 3, 3 if k % 2 == 0 else 8, 6, 2 if k % 2 else 2, IRON, mid=3 if k % 2 else 4, glow=.0)
        if k % 2 == 0:
            B(r, 'fx', 0, AX, z + 2, 3, 3, 2, IRON, mid=2)
        z += 5
    ring_boxes(r, 'fx', 0, AX, z, 8, 8, 4, 2, RAW, mid=4, glow=.45)
    z += 5
    comet_tail(r, 'fx', z + 1, RAW, [(6, 6, 4), (5, 5, 3), (3, 3, 3)], glow=.8, bright=4)
    return r


# ================================================================================================================ arcanum flask
@prop('arcanum', 'flask', 'fly')
def arcanum_flask(r):
    r.bone('fx', 'root', (0, 0, 0))
    h = spin_bone(r, 'fx', 'flask', turns=1, dur=.8, axis=0)
    # a round alchemist's flask: a glass belly 11 px across full of swirling teal, a neck, a cork, a bright highlight
    B(r, h, 0, AX, -5, 11, 9, 11, GLASSA, mid=3, glow=.1)
    B(r, h, 0, AX, -4, 9, 11, 9, GLASSA, mid=3, glow=.1)
    B(r, h, 0, AX, -4, 8, 7, 8, LIQ, mid=4, glow=.55)
    B(r, h, 0, AX + 7, -2.5, 5, 5, 5, GLASSA, mid=3)
    B(r, h, 0, AX + 10.5, -2, 4, 3, 4, BRASS, mid=3)
    G(r, h, -3, AX + 2.5, -5.5, 2, 3, 1, GLASSA, mid=4, g=1.)
    G(r, h, 2, AX - 1, -5.5, 2, 2, 1, TEAL, mid=5, g=1.)
    comet_tail(r, 'fx', 12, TEAL, [(6, 6, 4), (5, 5, 3), (4, 4, 3), (2, 2, 2)], glow=.85, bright=4)
    return r


# ================================================================================================================ strigoi plague bat (the rain of Carrion Rain)
@prop('strigoi', 'plague_bat', 'fly')
def strigoi_plague_bat(r):
    from art_fx_blood import strigoi_plague_bat as first
    first(r)
    # a trail of rot: four dripping segments streak behind it (straight up when it dives)
    comet_tail(r, 'fx', 15, ROT, [(6, 6, 5), (5, 5, 4), (4, 4, 4), (2, 2, 3)], cy=7, glow=.75, bright=4)
    return r
