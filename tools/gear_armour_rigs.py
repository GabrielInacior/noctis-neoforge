"""Relief of the plain-gear armour sets: horns, crests, pauldrons, tassets, cuffs, drawn as 3D cubes on top of the flat worn layer.

    python tools/gear_armour_rigs.py              writes blockbench/armor_<set>_<piece>.bbmodel, textures/entity/armor_<set>_<piece>(_glow).png and the rigs
    python tools/gear_armour_rigs.py --review DIR front, three-quarter and back previews of every set into DIR (software renderer of tools/regalia.py)

Same pipeline, same Blockbench contract and the same Dressing-style rig as the twelve bloodline regalia (tools/regalia.py: Piece, Mat, art, pauldron,
tails, cuff ...), so the cubes are drawn by ArmourGlow.java on players and on armour stands alike. Every cube sits outside the vanilla armour shell. The
palettes are those of tools/gear_armour_kit.py, so relief and flat layer share their colours; the emissive materials ('glow') also go to
armor_<set>_<piece>_glow.png. A set without relief on a piece simply has no rig for it. Deterministic.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regalia as R  # noqa: E402
import gear_armour_kit as K  # noqa: E402
from regalia import M, art, belt, collar, crescent, cuff, disc, pauldron, sym, tails, toe, hood  # noqa: E402

PIECES = ['helmet', 'chestplate', 'leggings', 'boots']


def hx(c):
    return '#%02x%02x%02x' % tuple(c)


def ramp6(r5, out):
    return [out] + [hx(c) for c in r5]


def glow6(r3):
    a, b, c = r3
    mid = lambda p, q: tuple((p[i] + q[i]) // 2 for i in range(3))
    return [hx(tuple(max(0, v - 40) for v in a)), hx(a), hx(mid(a, b)), hx(b), hx(mid(b, c)), hx(c)]


class Pal:
    """The set's materials: plate (A), trim (B), under (C), glow (G, emissive), gem (H, cut and not emissive)."""

    def __init__(self, name, plate='metal', trim='metal', under='metal', gem='H'):
        p = K.PAL[name]
        out = p['out']
        self.plate = M(plate, ramp6(p['A'], out))
        self.trim = M(trim, ramp6(p['B'], out))
        self.under = M(under, ramp6(p['C'], out))
        self.glow = M('glow', glow6(p['G']))
        self.gem = M('gem', glow6(p[gem]))
        self.gemglow = M('glow', glow6(p['H']))
        self.name = name


# ---------------------------------------------------------------------------------------------------------------- shared shapes
def horn(H, m, tip, segs, mirror=True):
    """A horn from (x, y, z, w, h, d) segments of the player's right side; the last segment is the tip material."""
    for i, s in enumerate(segs):
        (H.pair if mirror else H.box)('head', tip if i == len(segs) - 1 else m, *s)


def fin(H, m, zs, hs, x=-0.5, base=-9.5):
    """A sawtooth crest along the top of the helmet, front to back."""
    for z, h in zip(zs, hs):
        H.box('head', m, x, base - h, z, 1, h, 1)


def spikes(p, bone, m, pts, mirror=True):
    for x, y, z, h in pts:
        (p.pair if mirror else p.box)(bone, m, x, y, z, 1, h, 1)


# ---------------------------------------------------------------------------------------------------------------- the fifteen sets
def frostgold(H, C, L, B, P):
    ice = P.gem
    for x in (-4, -2, 0, 2):
        H.box('head', P.trim, x - .5, -11.5, -5.5, 1, 2, 1)
    H.box('head', P.trim, -4.5, -10, -5.75, 9, 1, 1)
    H.box('head', ice, -1, -13.5, -5.5, 2, 3, 1)
    H.pair('head', P.plate, -6.5, -8, -2, 1, 3, 3)
    H.pair('head', ice, -7.5, -9.5, -1.5, 1, 2, 2)
    H.pair('head', P.plate, -6.5, -9, 2, 1, 2, 2)
    collar(C, P.trim, h=3, flare=1)
    pauldron(C, P.plate, w=7, h=3, d=7, rim=P.trim, edge='b')
    pauldron(C, ice, w=5, h=1, d=5, top=-5.5, out=-4.5)
    spikes(C, 'right_arm', P.trim, [(-4.5, -7, -1, 2), (-2.5, -7, 1, 2)])
    belt(L, P.trim, buckle=ice, rim=P.plate, edge='t')
    tails(L, P.plate, 5, lining=ice)
    cuff(B, P.trim, 4, h=2, r=7)
    toe(B, P.plate, w=4, h=2)


def silver(H, C, L, B, P):
    fin(H, P.plate, (-3, -1.5, 0, 1.5, 3), (1, 2, 2, 2, 1))
    H.pair('head', P.trim, -6.5, -5, -3, 1, 5, 5)
    H.pair('head', P.plate, -6.5, -7, -4, 1, 2, 2)
    H.box('head', P.glow, -.5, -9.5, -5.5, 1, 1, 1)
    collar(C, P.plate, h=2)
    pauldron(C, P.plate, w=7, h=2, d=7, top=-4.5, out=-5.5, rim=P.trim, edge='b')
    pauldron(C, P.trim, w=6, h=2, d=6, top=-2.5, out=-5)
    art(C, 'body', 'xy', (-2, 2, -4), """
.#..#.
..##..
#.##.#
.####.
..##..
..##..""", {'#': P.glow})
    belt(L, P.plate, buckle=P.trim)
    tails(L, P.plate, 6, side=False)
    cuff(B, P.trim, 5, h=2, r=7)
    toe(B, P.plate, w=4, h=2)


def spirit_iron(H, C, L, B, P):
    for x, h in ((-3.5, 4), (-.5, 6), (2.5, 4)):
        H.box('head', P.plate, x, -9 - h, 3.5, 1, h, 2)
    H.box('head', P.glow, -.5, -12, 3, 1, 2, 1)
    H.pair('head', P.trim, -6.5, -7, 1, 1, 4, 3)
    H.box('head', P.glow, -.5, -9.5, -5.5, 1, 1, 1)
    for i, (w, out) in enumerate(((7, -5.5), (6, -5), (5, -4.5))):
        pauldron(C, P.plate if i != 1 else P.trim, w=w, h=2, d=w, top=-4.5 + 2 * i, out=out)
    C.pair('right_arm', P.glow, -5.5, -2, -2.5, 1, 1, 5)
    for i in range(3):
        C.box('body', P.plate if i != 1 else P.trim, -4 + i, 1 + 4 * i, 3.5, 8 - 2 * i, 3, 1)
    C.box('body', P.glow, -.5, 2, 4.5, 1, 9, 1)
    belt(L, P.under, buckle=P.glow)
    tails(L, P.plate, 8)
    cuff(B, P.trim, 4, h=2, r=7)
    B.pair('right_leg', P.plate, -.5, 7, 3, 1, 3, 2)


def moonsteel(H, C, L, B, P):
    art(H, 'head', 'xy', (-6, -19, 6.5), crescent(6, 2.5, -1), {'#': P.glow}, depth=2)
    H.box('head', P.gemglow, -.5, -13, -5.5, 1, 2, 1)
    H.box('head', P.gemglow, -1.5, -12, -5.5, 3, 1, 1)
    H.pair('head', P.plate, -6.5, -7, -2, 1, 3, 4)
    H.pair('head', P.trim, -7, -8.5, -1, 1, 2, 2)
    collar(C, P.plate, h=3, flare=1)
    pauldron(C, P.plate, w=7, h=3, d=7, rim=P.trim, edge='b')
    pauldron(C, P.under, w=5, h=1, d=5, top=-5.5, out=-4.5)
    art(C, 'right_arm', 'xy', (-5, -4, -4), crescent(2.5, 1.5, -.5), {'#': P.glow}, mirror=True)
    art(C, 'body', 'xy', (-2, 3, -4), crescent(3, 1.5), {'#': P.glow})
    C.box('body', P.gemglow, -.5, 5, -4.5, 1, 1, 1)
    belt(L, P.trim, buckle=P.gemglow)
    tails(L, P.plate, 7, lining=P.under)
    cuff(B, P.trim, 4, h=2, r=7)
    toe(B, P.plate, w=4, h=2)
    B.pair('right_leg', P.gemglow, -.5, 7, -4.5, 1, 1, 1)


def sunstone(H, C, L, B, P):
    for x, h in ((-4, 2), (-2, 3), (0, 4), (2, 3), (4, 2)):
        H.box('head', P.trim, x - .5, -9.5 - h, -.5, 1, h, 1)
    art(H, 'head', 'xy', (-9, -17, 6.5), """
........#.........
...#....#....#.....
....#...#...#......
.....#.####.#......
......##..##.......
.....#......#......
#####........#####.
.....#......#......
......##..##.......
.....#.####.#......
....#...#...#......
...#....#....#.....""", {'#': P.glow})
    H.box('head', P.gemglow, -1, -8.5, -5.5, 2, 1, 1)
    collar(C, P.trim, h=3, flare=1)
    pauldron(C, P.plate, w=7, h=3, d=7, rim=P.trim, edge='b')
    spikes(C, 'right_arm', P.trim, [(-5, -7.5, -3, 3), (-3, -8, 0, 4), (-1, -7.5, 2, 3)])
    art(C, 'body', 'xy', (-3, 2, -4), disc(3, 1.2, '#', '+').replace('+', '*'), {'#': P.glow, '*': P.gemglow})
    belt(L, P.trim, buckle=P.glow)
    tails(L, P.plate, 6, side=False)
    cuff(B, P.trim, 4, h=2, r=7)
    toe(B, P.plate, w=4, h=2)


def vermilion(H, C, L, B, P):
    art(H, 'head', 'xy', (-3.5, -15, -5.5), """
#.....#
##...##
.##.##.
..###..
...#...""", {'#': P.trim})
    H.box('head', P.gemglow, -.5, -10.5, -6, 1, 1, 1)
    H.box('head', P.plate, -6, -5, 5.5, 12, 6, 1, rim=P.trim, edge='b')
    H.pair('head', P.plate, -7, -6, -3, 1, 6, 9, rim=P.trim, edge='b')
    H.pair('head', P.trim, -5.5, -9.5, -6, 1, 2, 1)
    for i, (w, out) in enumerate(((8, -6.5), (8, -6.5), (8, -6.5))):
        pauldron(C, P.plate, w=w, h=2, d=8, top=-4.5 + 2 * i, out=out + (0 if i == 1 else .5), rim=P.trim, edge='b')
    C.box('body', P.trim, -5.5, 5, -3.5, 11, 1, 7)
    art(C, 'body', 'xy', (-2, 2, -4), disc(2, 1, '#', '+').replace('+', '*'), {'#': P.trim, '*': P.gem})
    belt(L, P.trim, buckle=P.gem)
    tails(L, P.plate, 7, lining=P.trim)
    cuff(B, P.plate, 3, h=4, r=7, rim=P.trim, edge='tb')
    toe(B, P.plate, w=4, h=2)


def gehenite(H, C, L, B, P):
    horn(H, P.plate, P.glow, [(-7, -9, -1.5, 3, 2, 3), (-8, -11, -1, 2, 2, 3), (-8.5, -13.5, 0, 2, 3, 2), (-8.5, -15.5, 1.5, 1, 2, 1)])
    fin(H, P.plate, (-4, -2.5, -1, .5, 2, 3.5), (1, 2, 3, 3, 2, 1))
    H.box('head', P.glow, -.5, -9.5, -5.5, 1, 1, 1)
    collar(C, P.plate, h=4, flare=2)
    pauldron(C, P.plate, w=7, h=3, d=7, rim=P.under, edge='b')
    C.pair('right_arm', P.glow, -5, -3, -4, 5, 1, 1)
    spikes(C, 'right_arm', P.plate, [(-5, -7.5, -2, 3), (-3, -8.5, 0, 4), (-1, -7.5, 2, 3)])
    for i in range(4):
        C.box('body', P.plate, -1, 1 + 3 * i, 3, 2, 2, 1 + (i < 3))
    C.box('body', P.glow, -.5, 2, 4.5, 1, 9, 1)
    belt(L, P.under, buckle=P.glow)
    tails(L, P.plate, 6)
    cuff(B, P.plate, 4, h=2, r=7)
    toe(B, P.plate, w=4, h=2)
    B.pair('right_leg', P.glow, -.5, 10, -4.5, 1, 1, 1)


def lapis(H, C, L, B, P):
    H.box('head', P.trim, -6, -8, -6, 12, 1, 12)
    H.box('head', P.gem, -1, -9.5, -6.5, 2, 2, 1)
    H.pair('head', P.trim, -6.5, -9.5, -.5, 1, 2, 1)
    collar(C, P.plate, h=2)
    pauldron(C, P.plate, w=7, h=2, d=7, rim=P.trim, edge='b')
    pauldron(C, P.under, w=6, h=2, d=6, top=-2.5, out=-5)
    C.pair('right_arm', P.gem, -4.5, -5, -.5, 1, 1, 1)
    belt(L, P.trim, buckle=P.gem)
    tails(L, P.plate, 5, side=False)
    cuff(B, P.trim, 4, h=2, r=7)
    toe(B, P.plate, w=4, h=2)


def emerald(H, C, L, B, P):
    for x, h in ((-4, 2), (-2, 3), (0, 5), (2, 3), (4, 2)):
        H.box('head', P.gem, x - .5, -9.5 - h, -4.5, 1, h, 1)
    H.box('head', P.trim, -5, -9.5, -5.5, 10, 1, 1)
    H.box('head', P.gem, -1, -9, -6, 2, 2, 1)
    collar(C, P.trim, h=2)
    pauldron(C, P.gem, w=7, h=3, d=7, rim=P.trim, edge='tb')
    pauldron(C, P.trim, w=5, h=1, d=5, top=-5.5, out=-4.5)
    C.pair('right_arm', P.gem, -4.5, -8, -.5, 2, 3, 2)
    belt(L, P.trim, buckle=P.gem)
    tails(L, P.gem, 5, side=False)
    cuff(B, P.trim, 4, h=2, r=7)
    B.pair('right_leg', P.gem, -1, 9, -4, 2, 3, 1)


def bloodstone(H, C, L, B, P):
    for x, z in ((-3.5, -3), (-.5, -4), (2.5, -3), (-4.5, 0), (3.5, 0), (-.5, 2)):
        H.box('head', P.plate, x, -11.5, z, 1, 2, 1)
    H.box('head', P.gem, -1, -9.5, -6, 2, 2, 1)
    collar(C, P.plate, h=3, flare=1)
    pauldron(C, P.plate, w=7, h=3, d=7, rim=P.trim, edge='b')
    pauldron(C, P.gem, w=3, h=2, d=3, top=-5.5, out=-3.5)
    spikes(C, 'right_arm', P.plate, [(-5, -7, -2, 2), (-2.5, -7.5, 1, 3)])
    C.box('body', P.gem, -1, 2, -4, 2, 2, 1)
    belt(L, P.trim, buckle=P.gem)
    tails(L, P.plate, 5)
    cuff(B, P.plate, 4, h=2, r=8)
    spikes(B, 'right_leg', P.plate, [(-3.5, 5, -1, 2), (-3.5, 5, 1, 2)])


def wolfhide(H, C, L, B, P):
    f, lea = P.trim, P.under
    horn(H, f, lea, [(-4.5, -11, -1.5, 3, 2, 2), (-4, -13, -1, 2, 2, 1)])
    H.box('head', f, -6, -9.5, -6, 12, 2, 12)
    collar(C, f, h=3, flare=1)
    pauldron(C, f, w=8, h=4, d=8, top=-5, out=-6)
    pauldron(C, P.plate, w=6, h=1, d=6, top=-1, out=-5)
    art(C, 'body', 'xy', (-3, 0.5, -4), """
.#..#..#.
.#..#..#.
..#.#.#..
..#.#.#..""".replace('#', 'c'), {'c': M('bone', 'bone')}, depth=1)
    C.box('body', P.plate, -5.5, 4, -3.5, 3, 8, 7)
    belt(L, P.plate, buckle=P.gem)
    tails(L, f, 4, side=False)
    L.box('body', f, -1.5, 10, 3.5, 3, 8, 2)
    L.box('body', lea, -1.5, 18, 3.5, 3, 2, 2)
    cuff(B, f, 3, h=3, r=8)
    toe(B, P.plate, w=4, h=2)


def batskin(H, C, L, B, P):
    mem = P.trim
    horn(H, P.plate, mem, [(-5, -11, -1.5, 2, 3, 2), (-4.5, -14, -1, 1, 3, 1), (-4, -15.5, -.5, 1, 2, 1)])
    H.pair('head', P.plate, -5.5, -5, 2.5, 1, 4, 3)
    wing = sym("""
#.......
##.m....
#bbbmm..
#bmmmmm.
.#bmmmmm
..#bmmmm
...#.mmm
....#.m.""")
    art(C, 'body', 'xy', (-9, 0, 3), wing, {'#': (P.plate, 0, 1), 'b': (M('bone', 'bone'), .0, 1), 'm': (P.trim, .5, 1)})
    pauldron(C, P.plate, w=7, h=3, d=7, rim=P.trim, edge='b')
    spikes(C, 'right_arm', P.plate, [(-5, -7, -1, 2), (-2.5, -7.5, 1, 3)])
    C.box('body', P.gemglow, -.5, 4, -3.5, 1, 2, 1)
    belt(L, P.under, buckle=P.gemglow)
    tails(L, mem, 6)
    cuff(B, mem, 4, h=2, r=7)
    spikes(B, 'right_leg', P.plate, [(-1.5, 10, -4, 2), (.5, 10, -4, 2)])


def shroud(H, C, L, B, P):
    rag = P.plate
    hood(H, rag, brim=True, back=7)
    H.box('head', P.glow, -1.5, -9, -6.5, 3, 1, 1)
    pauldron(C, rag, w=7, h=3, d=7)
    pauldron(C, P.under, w=8, h=2, d=8, top=-2, out=-6)
    C.box('body', rag, -5, -1, 3.5, 10, 16, 1)
    C.box('body', P.under, -3, 3, 4.5, 6, 14, 1)
    C.box('body', P.glow, -1, 1, -4, 2, 2, 1)
    belt(L, P.under, buckle=P.glow)
    tails(L, rag, 10, lining=P.under)
    cuff(B, rag, 3, h=3, r=7)
    B.pair('right_leg', P.glow, -.5, 9, 3, 1, 2, 1)


def boneplate(H, C, L, B, P):
    horn(H, P.plate, P.trim, [(-6, -9, -1.5, 2, 2, 3), (-7, -11, -1, 2, 2, 2), (-7.5, -13.5, -.5, 1, 3, 1), (-7.5, -15.5, 0, 1, 2, 1)])
    H.box('head', P.plate, -5.5, -9.5, -6, 11, 2, 1)
    fin(H, P.plate, (-2, 0, 2), (1, 2, 1))
    collar(C, P.plate, h=2)
    for i in range(3):
        C.box('body', P.plate, -4 + i * .5, 1 + i * 1.5, -3.5, 8 - i, 1, 1)
    for i, s in enumerate([(-5.5, -4, -3.5, 3, 2, 7), (-6, -7, -2, 2, 3, 4), (-6.5, -10, -1, 1, 3, 2), (-6.5, -12, 0, 1, 2, 1)]):
        C.pair('right_arm', P.plate if i < 3 else P.trim, *s)
    belt(L, P.trim, buckle=P.plate)
    tails(L, P.plate, 6, side=False)
    cuff(B, P.plate, 4, h=2, r=7)
    spikes(B, 'right_leg', P.trim, [(-1.5, 10, -4, 2), (.5, 10, -4, 2)])


def chitin(H, C, L, B, P):
    for i, (x, y, z, w, h, d) in enumerate([(-2.5, -11, -4, 1, 3, 1), (-3.5, -14, -3.5, 1, 3, 1), (-4.5, -17, -2.5, 1, 3, 1), (-5.5, -19, -1.5, 1, 2, 1)]):
        H.pair('head', P.trim if i == 3 else P.plate, x, y, z, w, h, d)
    H.pair('head', P.plate, -3.5, -1, -6.5, 1, 3, 2)
    H.pair('head', P.plate, -6.5, -6, -3, 1, 4, 3)
    for i, (w, out) in enumerate(((8, -6), (7, -5.5), (6, -5))):
        pauldron(C, P.plate if i != 1 else P.trim, w=w, h=3, d=w, top=-4.5 + 2.5 * i, out=out)
    for i in range(4):
        C.box('body', P.plate if i % 2 == 0 else P.trim, -3 + .5 * i, 1 + 3 * i, 3, 6 - i, 3, 1)
    C.box('body', P.gem, -1, 3, -3.5, 2, 2, 1)
    belt(L, P.under, buckle=P.gem)
    tails(L, P.plate, 7)
    cuff(B, P.plate, 3, h=3, r=8)
    spikes(B, 'right_leg', P.trim, [(-3.5, 6, 0, 3)])


SETS = {'frostgold': (frostgold, {'trim': 'gold'}), 'silver': (silver, {}), 'spirit_iron': (spirit_iron, {}), 'moonsteel': (moonsteel, {}),
        'sunstone': (sunstone, {'trim': 'gold'}), 'vermilion': (vermilion, {'trim': 'gold', 'gem': 'G'}), 'gehenite': (gehenite, {}),
        'lapis': (lapis, {'trim': 'gold'}), 'emerald': (emerald, {'trim': 'gold', 'gem': 'G'}), 'bloodstone': (bloodstone, {'gem': 'G'}),
        'wolfhide': (wolfhide, {'plate': 'leather', 'trim': 'fur', 'under': 'leather'}), 'batskin': (batskin, {'trim': 'membrane'}),
        'shroud': (shroud, {'plate': 'rag', 'under': 'cloth'}), 'boneplate': (boneplate, {'plate': 'bone', 'trim': 'leather'}),
        'chitin': (chitin, {'plate': 'scale', 'trim': 'scale'})}


def build(name):
    fn, kinds = SETS[name]
    P = Pal(name, **kinds)
    pieces = [R.Piece(f'armor_{name}_{k}') for k in PIECES]
    fn(*pieces, P)
    return pieces


def main(only=None, run_export=True):
    warn = []
    for name in only or SETS:
        for p in build(name):
            if not p.boxes:
                continue
            warn += p.lint()
            n, rows = p.save()
            print(f'{p.name}: {n} cubes, texture rows {rows}')
    for w in warn:
        print('warning:', w)
    if run_export:
        subprocess.run([sys.executable, str(R.BB / 'export.py')], check=True)


def review(out, only=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in only or SETS:
        bx = R.dressed(name, 1)
        row = [R.cell(R.render(bx, 0, 6, 5), name + ' front'), R.cell(R.render(bx, -38, 12, 5), '3/4'),
               R.cell(R.render(bx, 150, 10, 5), 'back'), R.cell(R.render(bx, 90, 4, 5), 'side')]
        R.grid_sheet([row]).save(out / f'{name}.png')
        print('review', name)


if __name__ == '__main__':
    a = sys.argv[1:]
    sets = None
    if '--set' in a:
        sets = a[a.index('--set') + 1].split(',')
    if '--review' in a:
        review(a[a.index('--review') + 1], sets)
    else:
        main(sets)
