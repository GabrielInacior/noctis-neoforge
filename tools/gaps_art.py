"""Art for the polish pass (tools/gaps.py): accessories, rune tiers and new runes, brew items,
effect icons and the workstation textures. Icons are character grids rendered by atelier.draw:
digits are the first ramp (0 outline .. 5 glint), letters a-f the second, A-F the third, with the
outline relit by the atelier. Rings and belts are built from small shape helpers so that the
accessories share one silhouette language per slot: a ring is a tilted band with a stone, a belt a
strap with a buckle, a pin a stickpin with a head, a charm hangs from a cord, a relic is a vessel.

    python tools/gaps_art.py        writes the review sheet to $NOCTIS_SCRATCH/accessories.png
"""
import math, os, sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import draw, save, ROOT, TEX, RAMPS, sheet


def tones(color):
    """Six tones of a colour: 0 outline, 3 the colour itself, 5 a pale glint. Shadows lean cool."""
    r, g, b = color >> 16 & 255, color >> 8 & 255, color & 255

    def shadow(f):
        return (int(r * f * .9), int(g * f * .92), min(255, int(b * f * 1.05) + 6))

    def toward(f):
        return (int(r + (255 - r) * f), int(g + (255 - g) * f), int(b + (255 - b) * f))

    out = [shadow(.16), shadow(.34), shadow(.6), (r, g, b), toward(.38), toward(.82)]
    return ['#%02x%02x%02x' % t for t in out]


# ---------------------------------------------------------------- shape helpers
def canvas():
    return [['.'] * 16 for _ in range(16)]


def finish(c):
    return [''.join(r) for r in c]


def band(c, cx, cy, rx, ry, thick, keys='012345'):
    """An elliptical ring lit from the top left; the hole stays transparent."""
    for y in range(16):
        for x in range(16):
            nx, ny = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            d = math.hypot(nx, ny)
            if 1 - thick <= d <= 1.0:
                t = int(round(3 - (nx * .55 + ny * .85) * 2.2))
                t = max(1, min(5, t))
                if d > .86 and ny > 0:
                    t = max(1, t - 1)
                c[y][x] = keys[t]


def put(c, cells):
    for x, y, k in cells:
        c[y][x] = k


GEMS = {
    # (x, y, tone) tone 0..5 of the gem ramp; five cells of light, three of shade
    'square': [(6, 2, 'd'), (7, 2, 'e'), (8, 2, 'c'), (6, 3, 'c'), (7, 3, 'd'), (8, 3, 'b'), (6, 4, 'b'), (7, 4, 'c'), (8, 4, 'a')],
    'diamond': [(7, 1, 'e'), (8, 1, 'c'), (6, 2, 'd'), (7, 2, 'e'), (8, 2, 'c'), (9, 2, 'b'), (6, 3, 'c'), (7, 3, 'd'), (8, 3, 'c'), (9, 3, 'a'), (7, 4, 'b'), (8, 4, 'a')],
    'round': [(7, 2, 'f'), (8, 2, 'd'), (6, 3, 'd'), (7, 3, 'e'), (8, 3, 'c'), (9, 3, 'b'), (6, 4, 'c'), (7, 4, 'c'), (8, 4, 'b'), (9, 4, 'a'), (7, 5, 'b'), (8, 5, 'a')],
    'flat': [(6, 3, 'd'), (7, 3, 'e'), (8, 3, 'd'), (9, 3, 'c'), (6, 4, 'c'), (7, 4, 'd'), (8, 4, 'c'), (9, 4, 'b')],
}


def ring_icon(gem, wide=False):
    c = canvas()
    band(c, 7.5, 10.0, 5.9 if wide else 5.4, 4.5, .46 if wide else .42)
    if gem:
        # setting: two prongs and a collar on top of the band
        put(c, [(5, 5, '4'), (10, 5, '2'), (6, 6, '3'), (9, 6, '2'), (7, 6, '4'), (8, 6, '3')])
        put(c, [(x, y + 1, k) for x, y, k in GEMS[gem]])
        put(c, [(5, 5, '4'), (10, 5, '2')])
    return finish(c)


def belt_icon(studs, gem):
    """A strap running across with a gently sagging line, a framed buckle with a stone in the middle."""
    c = canvas()
    for x in range(0, 16):
        y0 = 6 + (1 if 3 < x < 12 else 0) if False else 7 + int(round(((x - 7.5) / 7.5) ** 2 * -1))
        for k, t in enumerate('432'):
            c[y0 + k][x] = t
        c[y0 + 3][x] = '1'
        if studs and x % 3 == 0 and not 3 < x < 12:
            c[y0 + 1][x] = '5'
        if not studs and x % 4 == 0 and not 3 < x < 12:
            c[y0 + 1][x] = '0'
    # buckle: an oval frame in the third ramp with a stone in the second
    for y in range(4, 13):
        for x in range(4, 12):
            nx, ny = (x - 7.5) / 4.0, (y - 8.0) / 4.6
            d = nx * nx + ny * ny
            if d <= 1.0:
                if d > .5:
                    c[y][x] = 'FEDC'[min(3, int((nx + ny + 2) * .9))]
                    if ny > .3 and nx > -.2:
                        c[y][x] = 'CBBA'[min(3, int(ny * 3))]
                else:
                    c[y][x] = 'abcd'[(0 if ny < -.2 else 1 if ny < .2 else 2)]
    for (x, y), k in zip([(7, 7), (8, 7), (7, 8), (8, 8), (7, 9), (8, 9)], 'efdcba'):
        c[y][x] = k
    return finish(c)


def charm_heart():
    """A heart locket on a cord: body in the gem ramp, a rim in the metal ramp."""
    c = canvas()
    for y in range(16):
        for x in range(16):
            nx, ny = (x + .5 - 7.5) / 5.6, -(y + .5 - 10.0) / 5.2
            f = (nx * nx + ny * ny - 1) ** 3 - nx * nx * ny ** 3
            if f <= 0:
                t = max(0, min(5, int(round(3 - (nx * .5 - ny * .6) * 1.6))))
                c[y][x] = 'abcdef'[t]
    for y in range(16):
        for x in range(16):
            if c[y][x] != '.' and any(0 <= x + i < 16 and 0 <= y + j < 16 and c[y + j][x + i] == '.' for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c[y][x] = '4' if x < 8 and y < 11 else '3' if y < 12 else '2'
    for (x, y), k in [((7, 0), '4'), ((8, 0), '3'), ((6, 1), '4'), ((9, 1), '3'), ((5, 2), '4'), ((10, 2), '3'), ((4, 3), '3'), ((11, 3), '2')]:
        c[y][x] = k
    return finish(c)


def charm_medal(variant):
    """A round medallion on a short cord: rim in metal, field in metal shade, a stone in the middle."""
    c = canvas()
    band(c, 7.5, 9.6, 5.4, 5.2, .34)
    for y in range(16):
        for x in range(16):
            nx, ny = (x + .5 - 7.5) / 5.4, (y + .5 - 9.6) / 5.2
            if math.hypot(nx, ny) < .66:
                c[y][x] = '2' if ny > -.1 else '3'
    for (x, y), k in zip([(7, 8), (8, 8), (6, 9), (7, 9), (8, 9), (9, 9), (7, 10), (8, 10), (7, 11), (8, 11)], 'fdecdcbbba'):
        c[y][x] = k
    if variant == 'sun':
        for x, y in [(7, 6), (8, 6), (4, 9), (11, 9), (7, 13), (8, 13)]:
            c[y][x] = '4'
    # cord loop
    for (x, y), k in [((6, 0), '4'), ((9, 0), '3'), ((5, 1), '4'), ((10, 1), '3'), ((5, 2), '3'), ((10, 2), '2'), ((6, 3), '3'), ((9, 3), '2')]:
        c[y][x] = k
    return finish(c)


def pin_icon(head):
    """A stickpin: the head upper left, a long shaft to the lower right, a point."""
    c = canvas()
    for i in range(9):
        x, y = 7 + i, 7 + i
        if x > 15 or y > 15:
            break
        c[y][x] = '4' if i % 2 == 0 else '3'
    c[15][15] = '1'
    c[14][14] = '2'
    # small crossbar clasp
    put(c, [(9, 11, '2'), (10, 12, '2'), (11, 12, '1')] if False else [])
    put(c, HEADS[head])
    return finish(c)


HEADS = {
    'round': [
        (3, 2, '3'), (4, 2, '4'), (5, 2, '4'), (6, 2, '3'),
        (2, 3, '4'), (3, 3, 'd'), (4, 3, 'e'), (5, 3, 'd'), (6, 3, 'c'), (7, 3, '2'),
        (2, 4, '4'), (3, 4, 'd'), (4, 4, 'f'), (5, 4, 'd'), (6, 4, 'b'), (7, 4, '2'),
        (2, 5, '3'), (3, 5, 'c'), (4, 5, 'd'), (5, 5, 'c'), (6, 5, 'b'), (7, 5, '2'),
        (3, 6, '3'), (4, 6, 'b'), (5, 6, 'b'), (6, 6, 'a'), (7, 6, '2'),
        (4, 7, '3'), (5, 7, '2'), (6, 7, '2'), (6, 8, '3'), (7, 8, '2')],
    'leaf': [
        (5, 1, '4'), (6, 1, '3'),
        (4, 2, '4'), (5, 2, 'e'), (6, 2, 'd'), (7, 2, '3'),
        (3, 3, '4'), (4, 3, 'e'), (5, 3, 'd'), (6, 3, 'c'), (7, 3, '3'),
        (3, 4, '3'), (4, 4, 'd'), (5, 4, 'c'), (6, 4, 'c'), (7, 4, '2'),
        (4, 5, '3'), (5, 5, 'c'), (6, 5, 'b'), (7, 5, '2'),
        (5, 6, '3'), (6, 6, 'a'), (7, 6, '2'), (7, 7, '3'), (6, 7, '2')],
    'star': [
        (4, 0, '4'),
        (4, 1, 'e'), (3, 2, '4'), (4, 2, 'f'), (5, 2, '3'),
        (1, 3, '4'), (2, 3, 'd'), (3, 3, 'e'), (4, 3, 'f'), (5, 3, 'd'), (6, 3, 'c'), (7, 3, '2'),
        (2, 4, '4'), (3, 4, 'd'), (4, 4, 'e'), (5, 4, 'c'), (6, 4, '2'),
        (2, 5, '3'), (3, 5, 'c'), (4, 5, 'c'), (5, 5, 'b'), (6, 5, '2'),
        (3, 6, '3'), (4, 6, 'a'), (5, 6, '2'), (4, 7, '2'), (6, 7, '3'), (7, 7, '2')],
    'rose': [
        (4, 1, 'd'), (5, 1, 'e'),
        (3, 2, 'c'), (4, 2, 'e'), (5, 2, 'd'), (6, 2, 'c'),
        (2, 3, 'c'), (3, 3, 'd'), (4, 3, 'f'), (5, 3, 'd'), (6, 3, 'b'), (7, 3, 'b'),
        (2, 4, 'b'), (3, 4, 'c'), (4, 4, 'c'), (5, 4, 'd'), (6, 4, 'b'), (7, 4, 'a'),
        (3, 5, 'b'), (4, 5, 'b'), (5, 5, 'c'), (6, 5, 'a'), (4, 6, 'a'), (5, 6, 'a'),
        (4, 7, '2'), (3, 8, '3'), (6, 7, '3'), (7, 8, '2')],
}

CHARMS = {
    'pouch': (".......00.......\n......0440......\n.....04..30.....\n.....04..30.....\n......0430......\n.....000000.....\n"
              "....05444330....\n...0544444330...\n...054ee44330...\n...04edde4330...\n...04dccd4230...\n...044ccc2230...\n"
              "...0443bb2230...\n....04332220....\n.....0222210....\n......00000....."),
    'fang': (".....000000.....\n"
             "....04444430....\n"
             "...04......30...\n"
             "...04......30...\n"
             "....04....30....\n"
             ".....04..30.....\n"
             "......0cd0......\n"
             "....0555544430..\n"
             "....0554444330..\n"
             ".....05444330...\n"
             ".....05444320...\n"
             "......0544320...\n"
             "......054320....\n"
             ".......04320....\n"
             ".......0430.....\n"
             "........00......"),
    'coin': ("................\n......0000......\n.....04..30.....\n......0440......\n....00000000....\n"
             "...0555555540...\n..055444444330..\n..05edddddd30...\n..05edcccddc30..\n..05dcbbbccd30..\n"
             "..04dcbaabcc30..\n..044dcbbbc330..\n...04444333330..\n....0222222100..\n.....00000000...\n................"),
    'bundle': ("................\n.....00.00......\n....0440430.....\n.....04430......\n.....0330.......\n....000000......\n"
               "...05444430.....\n..0544444330....\n..0544ee4330....\n..054edde330....\n..054dcd2330....\n..054ecc2230....\n"
               "...04b222230....\n....0433220.....\n.....02210......\n......000......."),
}

RELICS = {
    'phial': ("......0000......\n.....045540.....\n......0340......\n......0340......\n.....0cddc0.....\n....0cdeefc0....\n"
              "....0cdffec0....\n....0bcdedb0....\n....0abcdcb0....\n.....0abbb0.....\n......0000......\n................\n"
              "................\n................\n................\n................"),
    'tear': (".......00.......\n......0ee0......\n......0de0......\n.....0cdfe0.....\n.....0cdee0.....\n....0bcdede0....\n"
             "....0bcddee0....\n....0abccdd0....\n....0aabbcc0....\n.....0aabbb0....\n......0aab0.....\n.......000......\n"
             "................\n................\n................\n................"),
    'shard': ("................\n.......00.......\n......0e50......\n.....0dfe40.....\n....0cdee440....\n....0bcdd430....\n"
              "...0abcdd3320...\n...0aabcc3220...\n....0aabb220....\n....0aaab20.....\n.....0aab0......\n......0a0.......\n"
              ".......0........\n................\n................\n................"),
    'feather': None,
}


def fix(rows):
    """Pad or trim ragged hand grids to 16 columns and rows so a typo fails visibly in review."""
    rows = rows.split('\n') if isinstance(rows, str) else list(rows)
    rows = [r[:16].ljust(16, '.') for r in rows[:16]]
    return rows + ['.' * 16] * (16 - len(rows))


# ---------------------------------------------------------------- the 27 accessories
# id: (shape, variant, metal ramp, second ramp (gem, or leather for belts), third ramp (belt metal))
LEATHER = ['#1d0f0c', '#3a1d15', '#5a2e1f', '#7c432b', '#a05f3c', '#c68658']


def render(spec, color):
    shape, variant, metal, gem, extra = spec
    gemramp = tones(color) if gem is None else RAMPS.get(gem, gem)
    if shape == 'ring':
        return draw(ring_icon(variant[0], variant[1]), RAMPS[metal], gemramp)
    if shape == 'belt':
        return draw(belt_icon(variant, 'efdcdbba'), RAMPS[metal], gemramp, RAMPS[extra])
    if shape == 'pin':
        return draw(pin_icon(variant), RAMPS[metal], gemramp)
    if shape == 'charm':
        if variant == 'heart':
            return draw(charm_heart(), RAMPS[metal], gemramp)
        if variant in ('coin', 'sun'):
            return draw(charm_medal(variant), RAMPS[metal], gemramp)
        return draw(fix(CHARMS[variant]), RAMPS[metal], gemramp)
    if shape == 'relic':
        return draw(fix(RELICS[variant]), RAMPS[metal], gemramp)
    raise KeyError(shape)


SPECS = {
    'sanguine_signet': ('ring', ('square', False), 'gold', 'crimson', None),
    'crimson_cincture': ('belt', True, 'oxblood', 'crimson', 'gold'),
    'bloodrose_clasp': ('pin', 'rose', 'gold', 'rose', None),
    'vein_charm': ('charm', 'heart', 'gold', 'crimson', None),
    'howlers_band': ('ring', (None, True), 'silver', 'moon', None),
    'pelt_girdle': ('belt', False, 'leather', 'amber', 'iron'),
    'moon_tooth_brooch': ('pin', 'leaf', 'silver', 'moon', None),
    'packmate_charm': ('charm', 'fang', 'bone', 'moon', None),
    'silver_seal_ring': ('ring', ('flat', False), 'silver', 'sun', None),
    'bandolier_belt': ('belt', True, 'leather', 'sun', 'brass'),
    'sunburst_pin': ('pin', 'star', 'brass', 'sun', None),
    'hunters_token': ('charm', 'sun', 'silver', 'sun', None),
    'garlic_charm': ('charm', 'bundle', 'bone', 'ivory', None),
    'wolfsbane_sachet': ('charm', 'bundle', 'violet', 'steel', None),
    'vermilion_band': ('ring', ('diamond', False), 'gold', 'rose', None),
    'blaze_sash': ('belt', False, 'copper', 'opal', 'gold'),
    'wither_rose_pin': ('pin', 'rose', 'iron', 'obsid', None),
    'cinder_charm': ('charm', 'coin', 'blackiron', 'opal', None),
    'eclipse_reliquary': ('relic', 'phial', 'ink', 'ichor', None),
    'nyx_tear': ('relic', 'tear', 'obsid', 'veil', None),
    'garnet_signet': ('ring', ('round', False), 'gold', 'garnet', None),
    'veil_silver_ring': ('ring', ('diamond', True), 'silver', 'veil', None),
    'cinder_opal_band': ('ring', ('round', True), 'copper', 'opal', None),
    'iolite_ring': ('ring', ('square', True), 'silver', 'ichor', None),
    'gehenite_girdle': ('belt', True, 'blackiron', 'ichor', 'silver'),
    'umbral_quartz_clasp': ('pin', 'leaf', 'blackiron', 'ink', None),
    'kings_signet': ('ring', ('diamond', True), 'gold', 'garnet', None),
}


# ---------------------------------------------------------------- effect icons (18x18, from 16x16 designs)
def pad18(im):
    out = Image.new('RGBA', (18, 18))
    out.alpha_composite(im, (1, 1))
    return out


def shaded(c, test, keys, light=(-.55, -.85), span=2.0, base=3):
    """Fill the cells where test(nx, ny) is true, lit from the top left."""
    for y in range(16):
        for x in range(16):
            r = test(x + .5, y + .5)
            if r is not None:
                nx, ny = r
                t = int(round(base + (nx * light[0] * -1 + ny * light[1] * -1 + 0) * -span * -1))
                t = int(round(base - (nx * -light[0] + ny * -light[1]) * span))
                c[y][x] = keys[max(0, min(5, t))]


def fx_bleeding():
    """A wound with weeping drips: pale flesh around a dark slit, three trails of blood."""
    c = canvas()
    for y in range(16):
        for x in range(16):
            nx, ny = (x + .5 - 7.5) / 6.6, (y + .5 - 4.6) / 3.4
            d = nx * nx + ny * ny
            if d <= 1:
                c[y][x] = 'cdeb'[min(3, int((nx * -.5 + ny * -.7 + 1.2) * 1.4))] if d > .42 else '2' if ny < 0 else '3'
    for x, y in [(5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 4)]:
        c[y][x] = '1'
    for x, length in ((4, 5), (8, 8), (11, 4)):
        for k in range(length):
            c[6 + k][x] = '3' if k % 2 else '4'
        c[6 + length][x] = '4'
        c[7 + length][x] = '2'
        c[6 + length][x - 1] = '3'
        c[6 + length][x + 1] = '2'
    return finish(c)


def fx_silver_poison():
    c = canvas()
    shaded(c, lambda x, y: ((x - 7.5) / 5.6, (y - 5.2) / 4.8) if ((x - 7.5) / 5.6) ** 2 + ((y - 5.2) / 4.8) ** 2 <= 1 else None, '012345', span=1.6)
    for y in range(10, 14):
        for x in range(5, 11):
            c[y][x] = '4' if x < 8 else '3'
    for x in (6, 8, 10):
        for y in range(11, 14):
            c[y][x] = '1'
    for x, y in [(5, 4), (6, 4), (5, 5), (6, 5), (5, 6), (9, 4), (10, 4), (9, 5), (10, 5), (9, 6), (7, 8), (8, 8), (7, 9)]:
        c[y][x] = '0'
    for x, y, k in [(7, 14, 'd'), (8, 14, 'c'), (7, 15, 'b'), (8, 15, 'a'), (12, 11, 'd'), (12, 12, 'c'), (3, 12, 'd'), (3, 13, 'b')]:
        c[y][x] = k
    return finish(c)


def fx_garlic_burn():
    c = canvas()
    # the bulb
    shaded(c, lambda x, y: ((x - 7.5) / 5.2, (y - 10.0) / 4.6) if ((x - 7.5) / 5.2) ** 2 + ((y - 10.0) / 4.6) ** 2 <= 1 else None, '012345', span=1.5)
    for y in range(4, 7):
        for x in range(7, 9):
            c[y][x] = '3'
    c[3][7] = '4'
    for x in (5, 8, 10):
        for y in range(8, 14):
            if c[y][x] != '.':
                c[y][x] = '1'
    # flame crowning it
    for x, y, k in [(7, 0, 'd'), (7, 1, 'e'), (8, 1, 'c'), (6, 2, 'c'), (7, 2, 'f'), (8, 2, 'd'), (9, 2, 'b'), (6, 3, 'b'), (7, 3, 'e'), (8, 3, 'c'), (9, 3, 'a'),
                    (11, 5, 'c'), (11, 6, 'd'), (12, 6, 'b'), (3, 6, 'c'), (3, 7, 'b')]:
        c[y][x] = k
    return finish(c)


EFFECTS = {
    'bleeding': (fx_bleeding, ['blood', 'bone']),
    'silver_poison': (fx_silver_poison, ['silver', 'venom']),
    'garlic_burn': (fx_garlic_burn, ['bone', 'opal']),
    'blood_fever': (None, ['crimson', 'bone']),
    'moon_madness': (None, ['moon', 'ichor']),
}

FX_GRIDS = {
    'blood_fever': """
................
...0000..0000...
..055440.054430.
.05544430544430.
.05555443544330.
.05554444444330.
.05544444444330.
..054444444330..
..0444bb44a430..
...044b4aa430...
....04b4a320....
.....04a30......
......030.......
.......0........
""",
    'moon_madness': """
.....00000......
...00555540.....
..0555444430....
.0554400.0330...
.05540....030...
.0554....0cdc0..
.0554...0cdeed0.
.0554...0cded0..
.0544....0dcd0..
.0544400.0cd0...
..044433000.....
...0443332200...
....04433322200.
......00000000..
""",
}


def effect_icons():
    out = {}
    for name, (fn, ramps) in EFFECTS.items():
        rows = fn() if fn else fix(FX_GRIDS[name])
        out[name] = pad18(draw(rows, *ramps))
    return out



# ---------------------------------------------------------------- bottles
def bottle(shape, cork='A', label=None):
    """Procedural glass bottles: digits glass, a-f liquid, A-F the stopper and trim.
    shape: vial (slim), round (flask), decanter (tall, faceted), conical (Erlenmeyer)."""
    c = canvas()
    if shape == 'vial':
        top, neck, cy, rx, ry, level = 3, 1, 10.2, 3.6, 3.9, 8
    elif shape == 'round':
        top, neck, cy, rx, ry, level = 4, 1, 10.6, 5.0, 4.4, 8
    elif shape == 'decanter':
        top, neck, cy, rx, ry, level = 2, 1, 10.9, 4.6, 4.2, 9
    else:
        top, neck, cy, rx, ry, level = 3, 1, 10.5, 5.2, 4.6, 8
    for y in range(16):
        for x in range(16):
            if shape == 'conical':
                # a cone: width grows from the neck to the base
                if y < 5 or y > 14:
                    continue
                half = 1.4 + (y - 5) * .45
                if abs(x + .5 - 8) > half:
                    continue
                edge = abs(x + .5 - 8) > half - 1.3 or y > 13
                nx = (x + .5 - 8) / half
                light = -nx * .6
                t = int(round(3 + light * 2))
                if edge:
                    c[y][x] = '012345'[max(1, min(5, t))]
                else:
                    c[y][x] = 'abcdef'[max(0, min(5, 3 - int(nx * 2 + (y - 5) * .15)))] if y >= level else '3'
                continue
            nx, ny = (x + .5 - 8) / rx, (y + .5 - cy) / ry
            d = nx * nx + ny * ny
            if d > 1:
                continue
            t = int(round(3 - (nx * .6 + ny * .8) * 1.8))
            if d > .55:
                c[y][x] = '012345'[max(1, min(5, t))]
            elif y >= level:
                c[y][x] = 'abcdef'[max(0, min(5, 3 - int(nx * 1.6 + ny * .9)))]
            else:
                c[y][x] = '3'
    # neck and lip
    nx0 = 7 if neck else 6
    neck_bottom = 5 if shape in ('vial', 'conical') else 6
    if shape == 'decanter':
        neck_bottom = 6
    for y in range(top, neck_bottom + 1):
        c[y][7] = '4'
        c[y][8] = '3'
    # stopper
    cr = 'ABCDEF'
    for y in range(top - 2, top):
        if y >= 0:
            c[y][7] = cork if False else 'D'
            c[y][8] = 'C'
    if shape == 'decanter':
        c[top - 2][6] = 'E'
        c[top - 2][9] = 'B'
        c[top - 1][6] = 'D'
        c[top - 1][9] = 'B'
    # lip
    for x in (6, 9):
        c[top][x] = '5' if x == 6 else '3'
    # liquid line and glints
    for x in range(5, 11):
        if c[level][x] in 'abcdef':
            c[level][x] = 'e' if x < 8 else 'd'
    if label:
        for x, y, k in label:
            c[y][x] = k
    return finish(c)


def vial(color, cork='wood'):
    return draw(bottle('vial'), 'glass', tones(color), cork)



# ---------------------------------------------------------------- runes
TABLET = """
................
................
....00000000....
...0455444430...
..045444443320..
..044444433320..
..044444433220..
..044444333220..
..044443333220..
..043333332220..
..043333322210..
..033332222210..
...0222221110...
....00000000....
................
................"""

GLYPH = {
    'venom':    ["..###.", ".#...#", ".#....", "..##..", "...##.", "....#.", "#...#.", ".###.."],
    'stag':     ["#.##.#", "#.##.#", "######", ".####.", "..##..", "..##..", "..##..", ".####."],
    'tide':     ["......", "##.##.", ".#.#.#", "#.#.#.", "......", "##.##.", ".#.#.#", "#.#.#."],
    'feather':  ["....##", "...###", "..###.", ".####.", "####..", "###...", "#.#...", "#....."],
    'gloam':    [".####.", "##....", "#.....", "#.##..", "#.##..", "#.....", "##....", ".####."],
    'brand':    ["..##..", "..##..", "######", "######", "..##..", "..##..", "..##..", "..##.."],
    'claret':   ["######", "#....#", ".#..#.", ".####.", "..##..", "..##..", "..##..", ".####."],
    'miasma':   [".####.", "######", "#.##.#", "######", ".####.", ".#.#.#", ".####.", "......"],
    'hex':      ["..##..", ".#..#.", "#.##.#", "#.##.#", ".#..#.", "..##..", "#.##.#", ".#..#."],
    'barrow':   ["..##..", ".####.", "##..##", "#....#", "#.##.#", "#.##.#", "#.##.#", "######"],
    'hoarfrost': ["..##..", "#.##.#", ".####.", "######", ".####.", "#.##.#", "..##..", "..##.."],
    'lunar':    [".####.", "##....", "#.....", "#...##", "#...##", "#.....", "##....", ".####."],
    'frenzy':   ["#..#..", "##.##.", ".#.#.#", "..###.", ".#.#.#", "##.##.", "#..#..", "......"],
    'briar':    ["..#...", ".###.#", "..#.#.", "#.###.", ".##.#.", "..#.#.", "..#...", ".###.."],
    'aurora':   ["#.##.#", ".#..#.", "#.##.#", "######", "#.##.#", ".#..#.", "#.##.#", "..##.."],
    'powder':   [".#.##.", "..###.", ".####.", "######", "######", ".####.", "..##..", "..##.."],
    'sigil':    ["######", "#....#", "#.##.#", "#.##.#", "######", "..##..", ".####.", "#.##.#"],
    'shade':    ["..##..", ".####.", "######", "##..##", "######", ".####.", "..##..", "......"],
}


def rune_base(name, color, clan):
    im = draw(TABLET, 'obsid' if clan else 'ash')
    r, g, b = color >> 16, color >> 8 & 255, color & 255
    for y, row in enumerate(GLYPH[name]):
        for x, k in enumerate(row):
            if k == '#':
                lit = min(1, .78 + .22 * (y < 3))
                add = 40 * (y < 2)
                im.putpixel((5 + x, 4 + y), (min(255, int(r * lit + add)), min(255, int(g * lit + add)), min(255, int(b * lit + add)), 255))
    return im


def _edge(im, x, y):
    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        xx, yy = x + i, y + j
        if not (0 <= xx < 16 and 0 <= yy < 16) or im.getpixel((xx, yy))[3] == 0:
            return True
    return False


def rune_quality(base, blank, quality):
    """Cracked: dull glyph, a dark fracture and a chipped corner. Flawless: a bright bevel and a glint.
    Radiant: a gold frame, a white-hot glyph and four sparkle pixels outside the tablet."""
    im = base.copy()
    glyph = [(x, y) for y in range(16) for x in range(16) if im.getpixel((x, y)) != blank.getpixel((x, y)) and im.getpixel((x, y))[3]]
    if quality == 'cracked':
        for x, y in glyph:
            r, g, b, a = im.getpixel((x, y))
            im.putpixel((x, y), (int(r * .55), int(g * .55), int(b * .6), a))
        for x, y in [(9, 3), (9, 4), (8, 5), (8, 6), (7, 7), (7, 8), (6, 9), (6, 10), (5, 11)]:
            im.putpixel((x, y), (14, 10, 18, 255))
        for x, y in [(8, 3), (8, 4), (7, 6), (6, 8)]:
            r, g, b, a = im.getpixel((x, y))
            im.putpixel((x, y), (int(r * .6), int(g * .6), int(b * .65), a))
        im.putpixel((12, 12), (0, 0, 0, 0))
        im.putpixel((11, 12), (14, 10, 18, 255))
        im.putpixel((12, 11), (14, 10, 18, 255))
    elif quality == 'flawless':
        for y in range(16):
            for x in range(16):
                r, g, b, a = im.getpixel((x, y))
                if a and (x, y) in glyph:
                    im.putpixel((x, y), (min(255, r + 34), min(255, g + 34), min(255, b + 34), a))
                elif a and not _edge(im, x, y):
                    t = 14 if (x + y) < 15 else 0
                    im.putpixel((x, y), (min(255, r + 18 + t), min(255, g + 18 + t), min(255, b + 22 + t), a))
        for x, y in [(4, 4), (5, 3), (3, 5)]:
            im.putpixel((x, y), (240, 250, 255, 255))
    else:
        for y in range(16):
            for x in range(16):
                r, g, b, a = im.getpixel((x, y))
                if not a:
                    continue
                if _edge(im, x, y):
                    im.putpixel((x, y), (214, 160, 38, 255) if (x + y) < 16 else (150, 98, 22, 255))
                elif (x, y) in glyph:
                    im.putpixel((x, y), (min(255, r + 70), min(255, g + 70), min(255, b + 60), a))
                else:
                    im.putpixel((x, y), (min(255, r + 26), min(255, g + 20), min(255, b + 6), a))
        for x, y in [(3, 3), (12, 3), (3, 12), (12, 12)]:
            im.putpixel((x, y), (255, 244, 170, 255))
        for x, y in [(2, 2), (13, 2)]:
            im.putpixel((x, y), (255, 214, 90, 255))
        im.putpixel((13, 2), (255, 244, 170, 255))
        im.putpixel((2, 2), (255, 214, 90, 255))
    return im


# ---------------------------------------------------------------- satchel
def satchel():
    c = canvas()
    for y in range(6, 15):
        for x in range(2, 14):
            c[y][x] = '3' if x > 9 else '4' if x > 4 else '5'
            if y > 12:
                c[y][x] = '2'
    # flap
    for y in range(5, 10):
        for x in range(3, 13):
            if (x - 7.5) ** 2 / 24 + (y - 5) ** 2 / 20 <= 1.05:
                c[y][x] = '4' if x < 9 else '3'
    for x in range(3, 13):
        c[9][x] = '2' if c[9][x] != '.' else c[9][x]
    # strap
    for x, y in [(4, 5), (4, 4), (5, 3), (6, 2), (7, 1), (8, 1), (9, 2), (10, 3), (11, 4), (11, 5)]:
        c[y][x] = '1'
    for x, y in [(7, 2), (8, 2)]:
        c[y][x] = '3'
    # buckle and stitching
    for x, y, k in [(7, 9, 'E'), (8, 9, 'D'), (7, 10, 'D'), (8, 10, 'C')]:
        c[y][x] = k
    for x in range(3, 13, 2):
        if c[13][x] != '.':
            c[13][x] = '1'
    return finish(c)


COLORS = {}


def accessory_icons(colors):
    out = {}
    for name, spec in SPECS.items():
        gem = spec[3]
        out[name] = render(spec, colors.get(name, 0xc0182f))
    return out


if __name__ == '__main__':
    import json
    icons = accessory_icons({})
    out = Path(os.environ.get('NOCTIS_SCRATCH', ROOT / 'build')) / 'accessories.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet(list(icons.values()), out, scale=8, columns=9)
    bottles = [draw(bottle(sh), 'glass', tones(col), 'wood') for sh, col in (('vial', 0x58c878), ('vial', 0xff8aa8), ('vial', 0xf4d36a), ('round', 0xe8e0b8), ('round', 0x6a8aff),
                                                                         ('decanter', 0xc0182f), ('round', 0x88d0ee), ('conical', 0xf9c84c))]
    sheet(bottles, out.with_name('bottles.png'), scale=8, columns=8)
    fx = effect_icons()
    sheet(list(fx.values()), out.with_name('effects.png'), scale=8, columns=5)
    print('wrote', out)
