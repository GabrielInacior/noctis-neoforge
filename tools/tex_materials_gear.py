"""Icons of the gear layer's materials (docs/GEAR.md): the ingots, nuggets and raw lumps of spirit iron and frostgold, the nuggets of
vermilion and gehenite, the five things monsters leave behind (werewolf hide, bat membrane, wraith shroud, ossified plate, fiend chitin) and the
four storage blocks. Deterministic, hand-written grids, no vanilla pixels.

    python tools/tex_materials_gear.py [--out DIR] [--sheet FILE]

The ingots keep Mojang's bar (tools/item17_ingots.py, the shape is what makes an ingot an ingot) and differ by ramp and mark:
  spirit_iron_ingot  sea-glass steel, a spirit wisp (three pale teal pixels in an S) and a faint cold rim
  frostgold_ingot    pale gold with a frosted top edge, an ice-blue four-point glint and a hairline crack of frost
"""
import argparse
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import item17_ingots as base  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'

ramp = base.ramp
SPIRIT = ramp('#f4fff9', '#bdeedd', '#82d0ba', '#5cab98', '#4d9684', '#407e70', '#397065', '#234a42')
FROST = ramp('#ffffff', '#fff6d0', '#f5dc8e', '#dcba66', '#c6a456', '#ab8b47', '#9f8041', '#6c552b')
ICE = [(255, 255, 255), (214, 240, 255), (160, 212, 245), (112, 170, 220)]
VERM = base.VERMI
GEHEN = base.GEHEN


def spirit_ingot():
    p = SPIRIT
    # a wisp: an S of three bright pixels and a dim tail, a cold rim along the lower right
    e = {(6, 6): p[0], (7, 7): p[0], (8, 7): p[1], (9, 8): p[0], (10, 9): p[1], (5, 7): p[2], (11, 10): p[2]}
    return base.paint(base.BAR, p, e)


def frost_ingot():
    p = FROST
    e = {}
    # frosted top edge: every other pixel of the bevel turns pale ice
    for i, x in enumerate((4, 5, 6, 7, 8, 9)):
        e[(x, 5)] = ICE[1] if i % 2 else (255, 255, 255)
    # a four-point glint and a hairline crack of frost
    for xy in ((9, 8), (8, 8), (10, 8), (9, 7), (9, 9)):
        e[xy] = ICE[0] if xy == (9, 8) else ICE[2]
    e.update({(5, 9): ICE[3], (6, 10): ICE[3], (7, 10): ICE[2]})
    return base.paint(base.BAR, p, e)


def spirit_nugget():
    return base.nugget(SPIRIT, {(8, 8): (255, 255, 255), (9, 9): SPIRIT[2]})


def frost_nugget():
    return base.nugget(FROST, {(8, 8): (255, 255, 255), (7, 9): ICE[2], (10, 9): ICE[1]})


def vermilion_nugget():
    gold = [(255, 240, 160), (240, 196, 80), (186, 130, 40)]
    return base.nugget(VERM, {(7, 9): gold[1], (8, 9): gold[0], (9, 9): gold[1], (8, 10): gold[2]})


def gehenite_nugget():
    ember = [(255, 214, 120), (255, 150, 60), (200, 70, 40)]
    return base.nugget(GEHEN, {(8, 9): ember[0], (9, 9): ember[1], (9, 10): ember[2]})


def raw_spirit():
    m, t = base.lump([(8, 10.5, 5.8), (4.2, 10, 3.2), (12, 9.5, 3.6), (8.5, 6, 3.0)], base.STONE, 61)
    px = {}
    # luminous seams in a loop, like a pale thread through the rock, and a pair of loose flecks
    for (x, y, k) in [(4, 8, 2), (5, 7, 1), (6, 6, 0), (7, 6, 1), (8, 7, 0), (9, 8, 1), (9, 9, 2), (8, 10, 1), (7, 11, 2), (6, 11, 1), (5, 10, 2),
                      (11, 9, 1), (12, 10, 2), (3, 11, 2)]:
        px[(x, y)] = SPIRIT[k]
    return base.finish(m, t, base.STONE, px)


def raw_frost():
    m, t = base.lump([(7.5, 11, 5.4), (12, 10, 3.6), (3.8, 10.5, 3.2), (8, 6.8, 3.4)], base.STONE, 73)
    px = {}
    # gold nuggets in the rock with pale frost crusting the top of the lump
    for (x, y, k) in [(6, 9, 2), (7, 9, 1), (7, 10, 3), (10, 8, 1), (11, 8, 2), (10, 9, 3), (5, 12, 2), (9, 12, 1), (4, 10, 2)]:
        px[(x, y)] = FROST[k]
    for (x, y) in [(6, 5), (7, 5), (8, 5), (7, 6), (9, 6), (5, 7), (10, 6), (3, 8), (12, 7)]:
        if (x, y) in m:
            px[(x, y)] = ICE[(x + y) % 3]
    return base.finish(m, t, base.STONE, px)


# ---------------------------------------------------------------- mob materials (own grids)
def grid(rows, pal):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x, y), pal[ch] + (255,))
    return im


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def werewolf_hide():
    # an upright pelt: the wolf's head at the top with two ears and a snout, the back, four legs and a tail hanging, a dark saddle stripe
    rows = [
        "................",
        "...O.....O......",
        "..OcO...OcO.....",
        "..OccOOOccO.....",
        "..OcdcccdcO.....",
        "..ObccdccbO.....",
        "...OObccbOO.....",
        "..OObbbbbbOO....",
        ".ObbbaaabbbbO...",
        "ObbbaaaaabbbbbO.",
        "ObBbbaaabbbbBbO.",
        "OBbOBbaabbBOBbO.",
        "OBO.OBbbbBO.OBO.",
        ".O..OOBbbBO..O..",
        ".....OBBBBO.....",
        "......OBBO......",
    ]
    pal = {'O': rgb('#2e2018'), 'a': rgb('#5a4130'), 'b': rgb('#7d5c43'), 'B': rgb('#a07a59'), 'c': rgb('#c19b74'), 'd': rgb('#e1c8a2')}
    im = grid(rows, pal)
    rnd = random.Random(5)
    for _ in range(14):
        x, y = rnd.randrange(16), rnd.randrange(7, 16)
        if im.getpixel((x, y))[3] and im.getpixel((x, y))[:3] in (pal['b'], pal['B']):
            im.putpixel((x, y), pal['c'] + (255,) if rnd.random() < .5 else pal['a'] + (255,))
    return im


def bat_membrane():
    # a wing: a long finger bone across the top, two more fanning down, thin membrane between them with a scalloped lower edge
    rows = [
        "................",
        "..........OOO...",
        "......OOOOoooO..",
        "...OOOoooppppO..",
        "..OoooppmppmpO..",
        ".OoppmmppmmpOO..",
        ".OpmmmpmmpOO.O..",
        "OoOmmpmmpOpO....",
        "OoOOpmpOpOOpO...",
        "O.OOOpOOpO.OpO..",
        "....OpO.OpO.O...",
        ".....O...O......",
        "................",
        "................",
        "................",
        "................",
    ]
    pal = {'O': rgb('#2a1426'), 'o': rgb('#4c2a42'), 'p': rgb('#7a3f62'), 'm': rgb('#a65a7e')}
    im = grid(rows, pal)
    # a pale highlight along the top finger and a faint vein
    for xy in ((8, 2), (9, 2), (10, 2), (6, 3), (7, 3)):
        im.putpixel(xy, rgb('#b890a8') + (255,))
    return im


def wraith_shroud():
    # a hooded drape of cloth: a dark void where a face would be, folds in three tones, a ragged hem of four tongues, one cold glint
    rows = [
        "................",
        ".....OOOO.......",
        "....OvvvwO......",
        "...OvwKKKwO.....",
        "...OvwKKKwuO....",
        "..OsvwwKwwuO....",
        "..OsvvwwwwuuO...",
        ".OsvvvwwwuuuO...",
        ".OssvvvwwuuuwO..",
        ".OsssvvwwuuuwO..",
        ".OsOssvvwuuOwO..",
        ".OO.OsvvwOO.OO..",
        "..O..OsvOO..O...",
        "................",
        "................",
        "................",
    ]
    pal = {'O': rgb('#1c2430'), 's': rgb('#50627a'), 'v': rgb('#7f95b0'), 'w': rgb('#aebfd4'), 'u': rgb('#d8e8f5'), 'K': rgb('#0d1118')}
    im = grid(rows, pal)
    for xy in ((5, 5), (5, 6), (6, 7)):
        im.putpixel(xy, rgb('#e6fbff') + (255,))
    return im


def ossified_plate():
    # a curved rib-plate of bone laid on a diagonal: ridged growth lines across it, a pale lit upper edge and a worn lower one
    rows = [
        "................",
        "..........OOO...",
        "........OOllcO..",
        "......OOlllccbO.",
        "....OOllcchcbbO.",
        "...OllcchccbbbO.",
        "..OlccchcbbbaO..",
        "..OcchccbbbaaO..",
        ".OccchcbbbaaO...",
        ".OchcbbbaaOO....",
        ".OcbbbaaOO......",
        ".ObbbaaO........",
        "..OaaOO.........",
        "................",
        "................",
        "................",
    ]
    pal = {'O': rgb('#3a3226'), 'a': rgb('#8a7c63'), 'b': rgb('#b4a584'), 'c': rgb('#d2c6a4'), 'l': rgb('#ece3c8'), 'h': rgb('#5a4d3a')}
    im = grid(rows, pal)
    for xy in ((9, 3), (8, 2)):
        im.putpixel(xy, rgb('#f8f2dc') + (255,))
    return im


def fiend_chitin():
    # a hooked shard of carapace: broad at the lower left, curling to a point at the upper right, ridged across, oxblood with a lit gloss edge
    rows = [
        "................",
        "...........OO...",
        "..........OgO...",
        ".........OgGO...",
        "........OgGbO...",
        ".......OgGbbO...",
        "......OgGbbBO...",
        ".....OgGbbBbO...",
        "....OgGbbBbbO...",
        "...OgGbbBbbBO...",
        "..OgGbbBbbBO....",
        "..OGbbBbbOO.....",
        "..ObBbbBO.......",
        "...OBbOO........",
        "....OO..........",
        "................",
    ]
    pal = {'O': rgb('#1a0e12'), 'b': rgb('#4a1c24'), 'B': rgb('#34121a'), 'g': rgb('#b8505a'), 'G': rgb('#7e2c36')}
    im = grid(rows, pal)
    for xy in ((10, 2), (9, 3), (8, 4)):
        im.putpixel(xy, rgb('#ffb090') + (255,))
    return im


# ---------------------------------------------------------------- storage blocks (16x16 tiles)
def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def metal_block(pal, mark, seed):
    """Four riveted plates with a lit upper left bevel and a shaded lower right, a mark on every plate."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    base_c, hi, lo, deep = pal[3], pal[1], pal[5], pal[7]
    for y in range(16):
        for x in range(16):
            px, py = x % 8, y % 8
            c = base_c
            if px == 0 or py == 0:
                c = deep if (px == 0 and py == 0) else lo
            elif px == 1 or py == 1:
                c = hi
            elif px == 7 or py == 7:
                c = lo
            else:
                c = shade(base_c, 1 + rnd.uniform(-.045, .045))
            im.putpixel((x, y), tuple(int(v) for v in c) + (255,))
    for (x, y) in ((2, 2), (5, 2), (2, 5), (5, 5)):
        for ox in (0, 8):
            for oy in (0, 8):
                im.putpixel((x + ox, y + oy), pal[0] + (255,)) if (x, y) == (2, 2) else None
    for xy, col in mark.items():
        im.putpixel(xy, col + (255,))
    return im


def block_spirit():
    mark = {}
    for ox, oy in ((0, 0), (8, 8)):
        for (x, y, k) in ((3, 4, 0), (4, 3, 1), (4, 4, 0), (5, 5, 1), (3, 5, 2), (5, 3, 2)):
            mark[(x + ox, y + oy)] = SPIRIT[k] if k < 2 else SPIRIT[2]
    for ox, oy in ((8, 0), (0, 8)):
        for (x, y, k) in ((3, 3, 2), (4, 4, 1), (5, 5, 2)):
            mark[(x + ox, y + oy)] = SPIRIT[k]
    return metal_block(SPIRIT, mark, 31)


def block_frost():
    mark = {}
    for ox, oy in ((0, 0), (8, 8), (8, 0), (0, 8)):
        for xy in ((4, 4), (3, 4), (5, 4), (4, 3), (4, 5)):
            mark[(xy[0] + ox, xy[1] + oy)] = ICE[0] if xy == (4, 4) else ICE[2]
    for xy in ((2, 7), (9, 6), (6, 13), (13, 12)):
        mark[xy] = ICE[1]
    return metal_block(FROST, mark, 47)


def raw_block(stone, ore, seed, extra=None):
    """Raw metal block: four rounded lumps in a 2 by 2 mosaic, dark mortar between them, the metal showing in flecks and one vein."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16), stone[5] + (255,))
    spheres = [(4, 4, 4.6), (11.5, 4, 4.4), (4, 11.5, 4.4), (11.5, 11.5, 4.7)]
    import math

    def height(x, y):
        t = 0.0
        for cx, cy, r in spheres:
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 < r * r:
                t = max(t, math.sqrt(r * r - d2))
        return t

    for y in range(16):
        for x in range(16):
            hh = height(x, y)
            if hh <= 0:
                im.putpixel((x, y), stone[6] + (255,))
                continue
            g = height(x - 1, y - 1) - height(x + 1, y + 1)
            v = 2.8 - g * .7 - hh * .12 + rnd.uniform(-.5, .5)
            im.putpixel((x, y), stone[min(6, max(0, int(round(v))))] + (255,))
    for _ in range(26):
        x, y = rnd.randrange(16), rnd.randrange(16)
        if height(x, y) > 1:
            im.putpixel((x, y), ore[rnd.choice((1, 2, 2, 3))] + (255,))
    for xy, c in (extra or {}).items():
        im.putpixel(xy, c + (255,))
    return im



SUN = ramp('#fff6c0', '#ffe27a', '#ffd24a', '#f0a020', '#c77614', '#a65e10', '#8c4a0c', '#4a2406')


def sunstone_shard():
    # three chips of the gem standing together, lit from the upper left; own drawing, not a vanilla shard
    rows = [
        "................", "................", "................", "......O.........", ".....OhO........", "....OhlmO...O...", "....OhlmO..OhO..",
        ".O..OhlmdO.OhlmO", "OhO.OlmdmO.OlmdO", "OhlOOlmddOOOmddO", "OlmdOmdddOOmdddO", ".OmdOOdddOOdddO.", "..OOO.OOOOOOOO..", "................", "................", "................"]
    pal = {'O': SUN[7], 'h': SUN[0], 'l': SUN[1], 'm': SUN[2], 'd': SUN[3]}
    im = grid(rows, pal)
    im.putpixel((6, 5), (255, 255, 255, 255))
    return im


def lamp(frame, glow, bars, seed):
    """A glowing cube: a metal frame, a bright core that fades to the rim and a cross of dark bars, lit from the upper left."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            edge = min(x, y, 15 - x, 15 - y)
            if edge == 0:
                c = frame[6]
            elif edge == 1:
                c = frame[1] if (x == 1 or y == 1) else frame[5]
            elif edge == 2:
                c = frame[3]
            else:
                d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** .5
                c = glow[min(4, max(0, int(d / 2.1 + rnd.uniform(-.25, .25))))]
            im.putpixel((x, y), tuple(c) + (255,))
    for i in range(3, 13):
        im.putpixel((7, i), bars[0] + (255,))
        im.putpixel((i, 7), bars[1] + (255,))
    return im


def sunstone_lamp():
    glow = [rgb('#fffbe0'), rgb('#ffeea0'), rgb('#ffd24a'), rgb('#f7b030'), rgb('#e08a18')]
    return lamp([SUN[0], SUN[1], SUN[2], SUN[3], SUN[4], SUN[5], SUN[6], SUN[7]], glow, (rgb('#b8700c'), rgb('#8c4a0c')), 111)


def moonsteel_lamp():
    m = base.MOON
    glow = [rgb('#ffffff'), rgb('#e0f2ff'), rgb('#a8d4f6'), rgb('#7ab4ea'), rgb('#5a94d6')]
    return lamp(m, glow, (rgb('#345aa0'), rgb('#2f5296')), 131)


def build():
    ic = {
        'spirit_iron_ingot': spirit_ingot(), 'frostgold_ingot': frost_ingot(), 'spirit_iron_nugget': spirit_nugget(), 'frostgold_nugget': frost_nugget(),
        'vermilion_nugget': vermilion_nugget(), 'gehenite_nugget': gehenite_nugget(), 'raw_spirit_iron': raw_spirit(), 'raw_frostgold': raw_frost(),
        'werewolf_hide': werewolf_hide(), 'bat_membrane': bat_membrane(), 'wraith_shroud': wraith_shroud(), 'ossified_plate': ossified_plate(),
        'fiend_chitin': fiend_chitin(), 'sunstone_shard': sunstone_shard(),
    }
    bl = {
        'spirit_iron_block': block_spirit(), 'frostgold_block': block_frost(),
        'sunstone_lamp': sunstone_lamp(), 'moonsteel_lamp': moonsteel_lamp(),
        'raw_spirit_iron_block': raw_block(base.STONE, SPIRIT, 83),
        'raw_frostgold_block': raw_block(base.STONE, FROST, 97, {(3, 3): ICE[0], (11, 12): ICE[1], (12, 4): ICE[0]}),
    }
    return ic, bl


def sheet(path, scale=8):
    ic, bl = build()
    names = list(ic) + list(bl)
    imgs = {**ic, **bl}
    cell = 16 * scale + 8
    sh = Image.new('RGBA', (cell * 9, cell * 2 + 8), (76, 74, 82, 255))
    for i, k in enumerate(names):
        sh.alpha_composite(imgs[k].resize((16 * scale, 16 * scale), Image.NEAREST), ((i % 9) * cell + 4, (i // 9) * cell + 4))
    sh.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    ap.add_argument('--sheet')
    a = ap.parse_args()
    ic, bl = build()
    oi = Path(a.out) if a.out else ITEM
    ob = Path(a.out) if a.out else BLOCK
    oi.mkdir(parents=True, exist_ok=True)
    ob.mkdir(parents=True, exist_ok=True)
    for k, im in ic.items():
        im.save(oi / (k + '.png'))
    for k, im in bl.items():
        im.save(ob / (k + '.png'))
    if a.sheet:
        sheet(a.sheet)
    print('wrote', len(ic), 'icons and', len(bl), 'blocks')
