"""Icons and block textures of the craft layer (docs/GEAR.md section 6): silver dust, the two alloy ingots, six tonic containers, two shears and
twelve decorative blocks. Hand-written grids and small pattern functions, deterministic, no vanilla pixels.

    python tools/tex_extras_gear.py [--sheet FILE]

Every tonic has its own container (a flask, a square vial, a thin ampoule, a lidded jar, a round bulb, a conical phial), so they are not one bottle
in six colours; the shears differ in blade; every block has its own pattern.
"""
import argparse
import math
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import item17_ingots as base  # noqa: E402
import tex_armor_gear as armor  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def grid(rows, pal):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x, y), tuple(pal[ch]) + (255,))
    return im


GLASS = {'O': rgb('#2a3440'), 'w': rgb('#e8f6ff'), 'g': rgb('#9cc4dc'), 'G': rgb('#6e98b4'), 'c': rgb('#8a6a44'), 'C': rgb('#5c4428')}


def with_liquid(rows, light, mid, dark, extra=None):
    pal = dict(GLASS)
    pal.update({'l': rgb(light), 'm': rgb(mid), 'd': rgb(dark)})
    pal.update(extra or {})
    return grid(rows, pal)


# ---------------------------------------------------------------- tonics: six own containers
def fleetfoot():
    # a round-bottomed flask with a long neck and a wrapped cork: warm amber (werewolf hide)
    return with_liquid([
        "................", "......cC........", "......CC........", ".....OwgO.......", ".....OgwO.......", ".....OgGO.......", "....OOgGOO......", "...OwgllgGO.....",
        "..OwglllmmGO....", "..OglllmmmdGO...", "..OlllmmmddGO...", "..OlmmmmdddGO...", "..OmmmmddddGO...", "...OmmdddddO....", "....OOddddO.....", ".....OOOOOO....."],
        '#ffd27a', '#e08a30', '#a85418')


def nightsight():
    # a square vial with a wide stopper: violet (bat membrane)
    return with_liquid([
        "................", "................", "....OOOOOOO.....", "....OccCcCO.....", "....OCcccCO.....", ".....OOOOO......", "....OwgggGO.....", "....OglllmGO....",
        "....OlllmmdGO...", "....OlllmmdGO...", "....OlmmmddGO...", "....OmmmdddGO...", "....OmmddddGO...", "....OOddddOO....", ".....OOOOOO.....", "................"],
        '#d8a8ff', '#9a58d8', '#5a2c94')


def wraith():
    # a tall thin ampoule with a pointed tip: pale cyan with a wisp (wraith shroud)
    return with_liquid([
        "......OO........", ".....OwgO.......", ".....OgwO.......", "....OOgGOO......", "....OwgggGO.....", "....OgllllGO....", "....OlllmlGO....", "....OllmmmGO....",
        "....OlmmmmGO....", "....OlmmmdGO....", "....OmmmddGO....", "....OmmdddGO....", ".....OmddGO.....", ".....OOddOO.....", "......OOOO......", "................"],
        '#f0ffff', '#9ee8f0', '#4ab0c8')


def salve():
    # a short wide jar with a cloth-tied lid: cream paste (ossified plate)
    return grid([
        "................", "................", "...OOOOOOOOO....", "..OcccccccccO...", "..OcCcCcCcCcO...", "...OOOOOOOOO....", "..OwhhhhhhhGO...", "..OhPPPPPPPGO...",
        "..OhPPPPPPSGO...", "..OPPPPPPSSGO...", "..OPPPPPSSSGO...", "..OPPPPSSSSGO...", "..OPPSSSSSSGO...", "...OOSSSSSOO....", "....OOOOOOO.....", "................"],
        {'O': rgb('#3a3226'), 'w': rgb('#f2ecd8'), 'h': rgb('#d2c8a8'), 'P': rgb('#e8dfc0'), 'S': rgb('#b8a880'), 'G': rgb('#8a7c5c'), 'c': rgb('#a88858'), 'C': rgb('#6a5430')})


def carapace():
    # a round bulb flask on a short neck: dark red with a chitin-coloured lip (fiend chitin)
    return with_liquid([
        "................", ".....OOOO.......", ".....OccO.......", ".....OCCO.......", "....OOwgOO......", "...OwggggGO.....", "..OwgllllmGO....", "..OglllmmmGO....",
        "..OllllmmmdGO...", "..OlllmmmddGO...", "..OllmmmdddGO...", "..OmmmmddddGO...", "...OmmddddGO....", "....OOddddO.....", ".....OOOOO......", "................"],
        '#ff9a8a', '#c83c3c', '#7a1c24', {'c': rgb('#5a2430'), 'C': rgb('#34121a')})


def sunlit():
    # a conical phial, broad at the foot, with a cork: gold (sunstone)
    return with_liquid([
        "................", ".......cC.......", ".......CC.......", "......OwgO......", "......OgGO......", "......OgGO......", ".....OwgggO.....", ".....OgllmGO....",
        "....OglllmmGO...", "...OglllmmmdGO..", "...OllmmmmddGO..", "..OllmmmmdddGGO.", "..OmmmmmddddGGO.", "..OOmmddddddGOO.", "...OOOOOOOOOOO..", "................"],
        '#fff6c0', '#ffd24a', '#e08a18')


# ---------------------------------------------------------------- small items
def silver_dust():
    p = base.SILVER
    rows = [
        "................", "................", "................", "................", "................", ".......OO.......", "......OhhO......", ".....OhlmmO.....",
        "....OhlmmdO.O...", "...OhlmdddOOhO..", "..OhlmddddOhlmO.", ".OhlmdddddOlmddO", ".OmdddddddddddO.", "..OOOOOOOOOOOO..", "................", "................"]
    pal = {'O': p[7], 'h': p[0], 'l': p[1], 'm': p[2], 'd': p[3]}
    im = grid(rows, pal)
    for xy in ((4, 8), (11, 7), (13, 10)):
        im.putpixel(xy, p[0] + (255,))
    return im


def moonsilver():
    # the ingot bar with a pale blue-silver ramp, a crescent notch and a star
    pal = base.ramp('#ffffff', '#dff0ff', '#b4d0ee', '#8fb0d8', '#7a9cc8', '#6585b4', '#5a78a6', '#34486e')
    e = {(8, 6): pal[6], (7, 7): pal[6], (7, 8): pal[5], (9, 6): pal[0], (8, 7): pal[1], (8, 8): pal[1], (11, 5): (255, 255, 255), (5, 8): (255, 255, 255)}
    return base.paint(base.BAR, pal, e)


def dawngold():
    # warm rose-gold bar with a sun ray fan stamped across the face
    pal = base.ramp('#fffbe0', '#ffe0a0', '#f5b868', '#dc9446', '#c8823c', '#a8682c', '#9c5e28', '#5c3414')
    e = {}
    for (x, y) in ((8, 7), (8, 8), (7, 8), (9, 8), (6, 9), (10, 9), (8, 9), (5, 10), (11, 10)):
        e[(x, y)] = (255, 250, 200) if y < 9 else pal[0]
    return base.paint(base.BAR, pal, e)


def _finish(px, out):
    """Pixels dict -> RGBA image with a one pixel outline all round."""
    cells = set(px)
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells and 0 <= n[0] < 16 and 0 <= n[1] < 16:
                px[n] = out
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def shears(blade_a, blade_b, handle, out, star=None):
    """Open shears on the 45 degree grid: two blades that part towards the tip (a dark slit between them), a screw at the pivot and two ring
    handles at the lower left. u = x + y runs across the diagonal, v = x - y along it. Own drawing (a slit and two rings, not the vanilla pair)."""
    px = {}
    for y in range(16):
        for x in range(16):
            u, v = x + y, x - y
            if 3 <= v <= 12:
                k = (v - 3) // 3
                tip = v >= 11
                ua, ub = (13 - k, 14 - k, 15 - k), (17 + k, 18 + k, 19 + k)
                if u in ua and not (tip and u == ua[0]):
                    px[(x, y)] = blade_a[0] if u == ua[0] else blade_a[1]
                if u in ub and not (tip and u == ub[2]):
                    px[(x, y)] = blade_b[1] if u != ub[2] else blade_b[2]
                if u == 16:
                    px[(x, y)] = out
            if -3 <= v <= 2:
                k = (2 - v) // 2
                if u == 14 - k:
                    px[(x, y)] = handle[0]
                if u == 15 - k:
                    px[(x, y)] = handle[1]
                if u == 17 + k:
                    px[(x, y)] = handle[1]
                if u == 18 + k:
                    px[(x, y)] = handle[2]
    px[(7, 8)], px[(8, 8)], px[(7, 9)] = handle[2], handle[0], handle[2]
    for (cx, cy) in ((3, 10), (7, 13)):
        for dx, dy, c in ((-1, -1, 0), (0, -1, 0), (1, -1, 1), (1, 0, 1), (1, 1, 2), (0, 1, 2), (-1, 1, 2), (-1, 0, 0)):
            px[(cx + dx, cy + dy)] = handle[c]
    if star:
        px[star] = (255, 255, 255)
    return _finish(px, out)


def silver_shears():
    p = base.SILVER
    return shears((p[0], p[1], p[2]), (p[1], p[2], p[3]), (rgb('#d9a46c'), rgb('#a8703c'), rgb('#6a4220')), p[7])


def moonsilver_shears():
    pal = base.ramp('#ffffff', '#dff0ff', '#b4d0ee', '#8fb0d8', '#7a9cc8', '#6585b4', '#5a78a6', '#34486e')
    return shears((pal[0], pal[1], pal[2]), (pal[1], pal[2], pal[3]), (rgb('#8fb4ee'), rgb('#4e72c0'), rgb('#2c428a')), pal[7], star=(11, 3))


# ---------------------------------------------------------------- blocks
def P(name, i):
    return armor.rgb(armor.PAL[name][i])


def ramp5(name):
    # light .. dark
    return [P(name, 'd'), P(name, 'c'), P(name, 'b'), P(name, 'a')]


def tile_pattern(name, size=4, grout=None, seed=1, gloss=True):
    """Square tiles of `size` with a dark grout line, a lit top left edge and a shaded lower right edge of each tile."""
    r = ramp5(name)
    g = grout or tuple(int(v * .55) for v in r[3])
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            px, py = x % size, y % size
            if px == size - 1 or py == size - 1:
                c = g
            elif px == 0 or py == 0:
                c = r[0]
            else:
                c = tuple(int(v * (1 + rnd.uniform(-.04, .04))) for v in r[1])
            im.putpixel((x, y), tuple(min(255, int(v)) for v in c) + (255,))
    return im


def brick_pattern(name, seed=2, embers=None, bw=8, bh=4, shift=4):
    r = ramp5(name)
    g = tuple(int(v * .5) for v in r[3])
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            row = y // bh
            xx = (x + (row % 2) * shift) % bw
            py = y % bh
            if py == bh - 1 or xx == bw - 1:
                c = g
            elif py == 0 or xx == 0:
                c = r[0] if (py == 0) else r[1]
            else:
                c = tuple(int(v * (1 + rnd.uniform(-.06, .06))) for v in r[1 if rnd.random() < .7 else 2])
            im.putpixel((x, y), tuple(min(255, int(v)) for v in c) + (255,))
    for xy, col in (embers or {}).items():
        im.putpixel(xy, col + (255,))
    return im


def plating(name, seed=3):
    """Four big plates with riveted corners and a bevel, a fine brushed streak across each."""
    r = ramp5(name)
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            px, py = x % 8, y % 8
            if px == 7 or py == 7:
                c = tuple(int(v * .5) for v in r[3])
            elif px == 0 or py == 0:
                c = r[0]
            else:
                c = r[1] if (y * 3 + x) % 7 else r[2]
                c = tuple(int(v * (1 + rnd.uniform(-.03, .03))) for v in c)
            im.putpixel((x, y), tuple(min(255, int(v)) for v in c) + (255,))
    for ox in (0, 8):
        for oy in (0, 8):
            for (x, y) in ((1, 1), (5, 1), (1, 5), (5, 5)):
                im.putpixel((x + ox, y + oy), r[0] + (255,))
                im.putpixel((x + ox + 1, y + oy + 1), r[3] + (255,)) if x + ox + 1 < 16 and y + oy + 1 < 16 else None
    return im


def chiselled(name, motif):
    """A beveled frame around a carved medallion drawn by `motif(x, y) -> 0 background, 1 lit, 2 shade`."""
    r = ramp5(name)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            edge = min(x, y, 15 - x, 15 - y)
            if edge == 0:
                c = tuple(int(v * .5) for v in r[3])
            elif edge == 1:
                c = r[0] if (x == 1 or y == 1) else r[3]
            elif edge == 2:
                c = r[2]
            else:
                m = motif(x, y)
                c = r[1] if m == 0 else (r[0] if m == 1 else r[3])
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def crescent(x, y):
    d1 = math.hypot(x - 7.5, y - 7.5)
    d2 = math.hypot(x - 9.3, y - 6.8)
    if d1 < 4.3 and d2 >= 3.7:
        return 1 if x + y < 15 else 2
    if (x, y) in ((11, 5), (10, 9)):
        return 1
    return 0


def sun(x, y):
    d = math.hypot(x - 7.5, y - 7.5)
    if d < 2.6:
        return 1
    if d < 3.4:
        return 2
    ang = math.atan2(y - 7.5, x - 7.5)
    if 3.4 <= d < 5.4 and int(round(ang / (math.pi / 4))) % 2 == 0 and abs(ang / (math.pi / 4) - round(ang / (math.pi / 4))) < .3:
        return 1
    return 0


def bands(name, seed=3):
    """Diagonal bands of two tones with a dark seam every eight pixels and a few frost glints: a quilted plate, not the square plating."""
    r = ramp5(name)
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            d = (x + y) % 8
            c = tuple(int(v * .5) for v in r[3]) if d == 7 else (r[0] if d == 0 else (r[1] if d < 4 else r[2]))
            c = tuple(min(255, int(v * (1 + rnd.uniform(-.03, .03)))) for v in c)
            im.putpixel((x, y), c + (255,))
    for xy in ((3, 2), (11, 6), (6, 12), (14, 13)):
        im.putpixel(xy, (240, 250, 255, 255))
    return im


def lattice(name):
    r = ramp5(name)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            d1, d2 = (x + y) % 8, (x - y) % 8
            if d1 in (0, 1) or d2 in (0, 1):
                c = r[0] if (d1 == 0 or d2 == 0) else r[1]
                if d1 == 1 and d2 == 1:
                    c = r[2]
            else:
                c = tuple(int(v * .55) for v in r[3]) if (d1 + d2) % 2 == 0 else tuple(int(v * .7) for v in r[3])
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def patchwork(seed=4):
    r = [armor.rgb(armor.PAL['wolfhide'][k]) for k in 'dcba']
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    # four irregular patches in different furs, stitched with a pale thread
    cuts = [(8, 7), (6, 9)]
    for y in range(16):
        for x in range(16):
            patch = (x >= cuts[0][0]) + 2 * (y >= cuts[1][0] if x < 8 else y >= cuts[0][1])
            base_c = r[(patch + 1) % 3 if patch != 3 else 0]
            k = rnd.random()
            c = base_c if k > .25 else (r[(patch + 2) % 4])
            if k > .93:
                c = r[0]
            im.putpixel((x, y), tuple(c) + (255,))
    thread = armor.rgb('#eadfc8')
    for i in range(16):
        if i % 2 == 0:
            im.putpixel((7, i), thread + (255,)) if True else None
            im.putpixel((i, 8), thread + (255,))
    return im


def mosaic(name='chitin', seed=5):
    r = ramp5(name)
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            v = (y + abs((x % 8) - 4)) % 5
            c = tuple(int(q * .55) for q in r[3]) if v == 0 else (r[2] if v == 1 else (r[0] if (v == 2 and x % 8 in (3, 4, 5)) else r[1]))
            c = tuple(min(255, int(q * (1 + rnd.uniform(-.04, .04)))) for q in c)
            im.putpixel((x, y), c + (255,))
    return im


def bone_plating(seed=6):
    r = ramp5('boneplate')
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            k = y % 4
            if k == 3:
                c = tuple(int(q * .55) for q in r[3])
            elif k == 2:
                c = r[2]
            elif k == 0:
                c = r[0]
            else:
                c = r[1]
            if x % 8 == 0 and k != 0:
                c = r[3]
            c = tuple(min(255, int(q * (1 + rnd.uniform(-.03, .03)))) for q in c)
            im.putpixel((x, y), c + (255,))
    return im


def build():
    items = {
        'silver_dust': silver_dust(), 'moonsilver_ingot': moonsilver(), 'dawngold_ingot': dawngold(),
        'fleetfoot_tonic': fleetfoot(), 'nightsight_tonic': nightsight(), 'wraith_draught': wraith(), 'bonebinder_salve': salve(), 'carapace_elixir': carapace(),
        'sunlit_tonic': sunlit(), 'silver_shears': silver_shears(), 'moonsilver_shears': moonsilver_shears(),
    }
    ember = {(3, 5): (255, 150, 60), (4, 6): (200, 70, 40), (10, 9): (255, 214, 120), (11, 10): (200, 70, 40), (6, 13): (255, 150, 60)}
    blocks = {
        'silver_plating': plating('silver'), 'moonsteel_tiles': tile_pattern('moonsteel', 4, seed=11), 'chiselled_moonsteel': chiselled('moonsteel', crescent),
        'sunstone_bricks': brick_pattern('sunstone', 12), 'chiselled_sunstone': chiselled('sunstone', sun), 'frostgold_plating': bands('frostgold', 13),
        'spirit_iron_lattice': lattice('spirit_iron'), 'vermilion_tiles': tile_pattern('vermilion', 8, grout=P('vermilion', 'T'), seed=14),
        'gehenite_bricks': brick_pattern('gehenite', 15, ember, bw=11, bh=5, shift=5), 'bone_plating': bone_plating(), 'hide_patchwork': patchwork(), 'chitin_mosaic': mosaic(),
    }
    return items, blocks


def sheet(path, scale=8):
    items, blocks = build()
    allv = list(items.items()) + list(blocks.items())
    cell = 16 * scale + 8
    cols = 8
    rows = (len(allv) + cols - 1) // cols
    sh = Image.new('RGBA', (cell * cols, cell * rows), (76, 74, 82, 255))
    for i, (k, im) in enumerate(allv):
        sh.alpha_composite(im.resize((16 * scale, 16 * scale), Image.NEAREST), ((i % cols) * cell + 4, (i // cols) * cell + 4))
    sh.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet')
    a = ap.parse_args()
    items, blocks = build()
    ITEM.mkdir(parents=True, exist_ok=True)
    BLOCK.mkdir(parents=True, exist_ok=True)
    for k, im in items.items():
        im.save(ITEM / (k + '.png'))
    for k, im in blocks.items():
        im.save(BLOCK / (k + '.png'))
    if a.sheet:
        sheet(a.sheet)
    print('wrote', len(items), 'icons and', len(blocks), 'block textures')
