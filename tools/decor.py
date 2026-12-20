"""Client and data resources for the clan architecture and furniture in br.noctis.Decor.

Run from the project root: python tools/decor.py [--review DIR]. Writes, for every Piece in
Decor.ALL: block textures, blockstates, block models, item definitions, loot tables, mineable and
shape tags, shapeless recipes and English names. Lang and tag files are read, merged and written
back so other generators keep their keys. With --review it also renders every block in 3D for the
contact sheet docs/gallery/decor-0.3.png. Uses Pillow only.

Grids below use one character per pixel; each texture lists its own legend. Light comes from the
top left, every material is a 6-step ramp (0 darkest, 5 highlight).
"""
import json
import math
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, RES, TEX, rgb, save

A = RES / 'assets/noctis'
D = RES / 'data/noctis'
MC = RES / 'data/minecraft/tags/block'


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2))


def no(x):
    return 'noctis:' + x


# ------------------------------------------------------------------ palettes
GLOOM = ['#140c17', '#221827', '#33263a', '#46364d', '#5b4963', '#77637f']
MARBLE = ['#4f4a42', '#7f786c', '#a9a294', '#cdc7b8', '#e7e2d6', '#fbf8ef']
GOLD = RAMPS['gold']
BRASS = ['#2c1a08', '#563610', '#87591c', '#b6842a', '#e0b44a', '#fff0a6']
MAHOG = ['#120706', '#26110c', '#3b1b13', '#53281b', '#6d3824', '#8c4d31']
VELVET = ['#1a0408', '#3a0a12', '#5c1220', '#7e1a2c', '#a8283c', '#d0505a']
IRON = ['#0d0c10', '#1f1d24', '#34313b', '#4c4854', '#6c6776', '#9a94a3']
WAX = ['#6e6250', '#a3967c', '#cdc2a6', '#e4dcc4', '#f4eedc', '#fffdf2']
FLAME = ['#7a2a08', '#c4520c', '#f08a1c', '#ffc040', '#ffe890', '#fffbe0']
RWOOD = ['#1e2229', '#363d47', '#525b67', '#6f7a87', '#909ba7', '#b6c0ca']
RBARK = ['#0e1116', '#1b2129', '#2b333e', '#3d4754', '#55606e', '#77838f']
FROST = ['#4a6a86', '#7c9cb8', '#a8c4da', '#cfe2ef', '#eaf4fa', '#ffffff']
FUR = ['#151311', '#2b2723', '#45403a', '#625c53', '#837c71', '#aaa397']
BONE = RAMPS['bone']
HIDE = ['#24160c', '#432a17', '#664326', '#8a5d38', '#ad7c50', '#cfa274']
OAK = ['#1d1009', '#3a2213', '#5a361d', '#7b4d29', '#9c6838', '#bf8a50']
WATER = ['#0c2a44', '#16496e', '#2272a0', '#3ea0cc', '#7cd0ee', '#d0f4ff']
GRANITE = ['#151b24', '#242d39', '#36414f', '#4a5665', '#64717f', '#8a96a4']
RED = ['#2a0508', '#55101a', '#8c1a28', '#c02a36', '#e8504e', '#ff9a86']
LEAD = ['#141418', '#26262c', '#3a3a42']
CLOTH = ['#2a2418', '#4c4430', '#857a5c', '#b8ad8c', '#ddd4b6', '#f6f0dc']


def img(rows, legend):
    """Grid to RGBA. legend maps a character to a colour '#rrggbb' or '#rrggbbaa'; '.' is clear."""
    rows = [r for r in rows.strip('\n').split('\n')]
    h, w = len(rows), len(rows[0])
    im = Image.new('RGBA', (w, h))
    for y, r in enumerate(rows):
        assert len(r) == w, (y, r, len(r))
        for x, k in enumerate(r):
            if k != '.':
                im.putpixel((x, y), rgb(legend[k]))
    return im


def L(*pairs):
    out = {}
    for keys, r in pairs:
        for k, c in zip(keys, r):
            out[k] = c
    return out


def px(im, x, y, c, a=255):
    if 0 <= x < im.width and 0 <= y < im.height:
        c = rgb(c) if isinstance(c, str) else c
        im.putpixel((x, y), c[:3] + (a,))


def fill(w, h, c):
    return Image.new('RGBA', (w, h), rgb(c))


def bevel(im, x0, y0, x1, y1, r, lit=4, dark=1, inner=None):
    """Raised panel edge: light top/left, dark bottom/right, inclusive box."""
    for x in range(x0, x1 + 1):
        px(im, x, y0, r[lit])
        px(im, x, y1, r[dark])
    for y in range(y0, y1 + 1):
        px(im, x0, y, r[lit])
        px(im, x1, y, r[dark])
    px(im, x1, y0, r[(lit + dark) // 2 + 1])
    px(im, x0, y1, r[(lit + dark) // 2])
    if inner is not None:
        for y in range(y0 + 1, y1):
            for x in range(x0 + 1, x1):
                px(im, x, y, r[inner])


def grain(r, seed=0, vertical=True, base=3, w=16, h=16):
    """Wood grain: long wavering streaks, no single-pixel speckle."""
    im = Image.new('RGBA', (w, h))
    for y in range(h):
        for x in range(w):
            a, b = (x, y) if vertical else (y, x)
            v = math.sin(a * 1.9 + seed + math.sin(b * .35 + a + seed) * .9)
            lv = base + (1 if v > .72 else -1 if v < -.55 else 0)
            im.putpixel((x, y), rgb(r[lv]))
    return im


# ------------------------------------------------------------------ building blocks
def tex_tracery():
    """Carved gloom-stone tracery: a recessed rose of six foils round a crimson boss."""
    g = """
4555555555555554
5322222222222213
5210000000000112
5201133443311012
5203321111233012
5213210990123102
5232109889012302
5231098778901302
5231098778901302
5232109889012302
5213210990123102
5203321111233012
5201133443311012
5210000000000112
5211111111111112
4222222222222221"""
    lg = L(('012345', GLOOM), ('789', [VELVET[5], VELVET[4], VELVET[2]]))
    return img(g, lg)


def tex_velvet():
    """Chesterfield tufting: diamond cushions, creases and brass buttons."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            u, v = (x + y) % 8, (x - y) % 8
            if u == 0 and v == 0:
                c = BRASS[4]
            elif u == 0 or v == 0:
                c = VELVET[1]
            elif u == 1 and v in (1, 7):
                c = VELVET[2]
            elif u == 1 or v == 7:
                c = VELVET[4]
            elif u == 7 or v == 1:
                c = VELVET[2]
            elif u in (2, 3) and v in (5, 6):
                c = VELVET[5] if (u, v) == (2, 6) else VELVET[4]
            else:
                c = VELVET[3]
            im.putpixel((x, y), rgb(c))
    for x, y in [(0, 0), (8, 0), (4, 4), (12, 4), (0, 8), (8, 8), (4, 12), (12, 12)]:
        px(im, (x + 1) % 16, y, BRASS[2])
        px(im, x, (y + 1) % 16, BRASS[2])
    return im


def tex_planks(r, frost=False):
    """Four boards like vanilla planks: seams, staggered joints, long grain streaks."""
    im = Image.new('RGBA', (16, 16))
    streaks = {0: [(1, 6, 1), (9, 14, 2)], 1: [(3, 9, 2), (12, 15, 1)], 2: [(0, 4, 2), (7, 12, 1)], 3: [(2, 7, 1), (10, 15, 2)]}
    joints = {0: 11, 1: 4, 2: 13, 3: 7}
    for y in range(16):
        b, j = y // 4, y % 4
        for x in range(16):
            lv = 3
            if j == 3:
                lv = 1
            elif j == 0:
                lv = 4
            else:
                for a, z, row in streaks[b]:
                    if a <= x <= z and row == j:
                        lv = 2
            if x == joints[b] and j != 3:
                lv = 1
            if x == joints[b] + 1 and j == 0:
                lv = 4
            im.putpixel((x, y), rgb(r[lv]))
    if frost:
        for x, y in [(2, 0), (3, 0), (6, 4), (13, 8), (14, 8), (1, 12), (9, 12), (10, 12)]:
            px(im, x, y, FROST[4])
    return im


def tex_bark():
    """Rimewood bark: long plates split by dark fissures, rime on the upper lips."""
    # each column belongs to a plate; fissures break at staggered heights
    plates = [(0, 2, 0), (3, 6, 5), (7, 9, 11), (10, 13, 2), (14, 15, 8)]
    im = Image.new('RGBA', (16, 16))
    for x0, x1, cut in plates:
        for y in range(16):
            for x in range(x0, x1 + 1):
                if x == x1:
                    lv = 1
                elif x == x0:
                    lv = 4
                else:
                    lv = 3 if (x - x0) % 2 else 2
                yy = (y - cut) % 16
                if yy == 0:
                    lv = 1
                elif yy == 1 and x != x1:
                    lv = 5 if x == x0 else 4
                im.putpixel((x, y), rgb(RBARK[lv]))
        # rime caught on the plate lip just below each break
        for x in range(x0, x1):
            px(im, x, (cut + 1) % 16, FROST[3] if x == x0 else FROST[2])
    return im


def tex_log_top():
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            edge = min(x, y, 15 - x, 15 - y)
            if edge == 0:
                c = RBARK[2] if (x + y) % 3 else RBARK[1]
            elif edge == 1:
                c = RBARK[3]
            else:
                r = max(abs(x - 7.5), abs(y - 7.5))
                ring = int(r) % 3
                c = RWOOD[[4, 3, 3][ring]] if r < 6.5 else RWOOD[2]
                if int(r) in (2, 5):
                    c = RWOOD[2]
                if r < 1:
                    c = RWOOD[3]
            im.putpixel((x, y), rgb(c))
    return im


def tex_fur():
    """Wolf fur: two-pixel locks hanging in staggered columns, lit on the left, dark tips."""
    im = Image.new('RGBA', (16, 16))
    offs = [0, 3, 1, 4, 2, 5, 1, 3]
    for y in range(16):
        for x in range(16):
            c, side = x // 2, x % 2
            ly = (y + offs[c]) % 6
            lv = [4, 3, 3, 3, 2, 1][ly] - side
            if ly == 0 and side == 0:
                lv = 5
            im.putpixel((x, y), rgb(FUR[max(0, lv)]))
    return im


def tex_sun_tiles():
    """Four marble tiles in gold grout, each with a gold sun boss."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            lx, ly = x % 8, y % 8
            if lx == 7 or ly == 7:
                c = GOLD[2]
            elif lx == 0 or ly == 0:
                c = MARBLE[5]
            elif lx == 6 or ly == 6:
                c = MARBLE[2]
            else:
                c = MARBLE[4] if (lx + ly) < 6 else MARBLE[3]
            im.putpixel((x, y), rgb(c))
    for ox in (0, 8):
        for oy in (0, 8):
            for dx, dy, c in [(3, 2, GOLD[3]), (2, 3, GOLD[3]), (3, 3, GOLD[5]), (4, 3, GOLD[3]), (3, 4, GOLD[2]),
                              (1, 1, GOLD[2]), (5, 5, GOLD[1]), (5, 1, GOLD[2]), (1, 5, GOLD[2])]:
                px(im, ox + dx, oy + dy, c)
    for x, y in [(7, 7), (15, 7), (7, 15), (15, 15)]:
        px(im, x, y, GOLD[4])
    return im


def tex_gilded():
    """White marble with a gilded egg-and-dart moulding band and fluted panel."""
    g = """
dddddddddddddddc
ceeeeeeeeeeeeeeb
bbbbbbbbbbbbbbba
5435543554355431
4ddc4ddc4ddc4ddc
3cb23cb23cb23cb2
2222222222222221
5444444444444442
4443443444344432
4442443444244432
4442443444244432
4442443444244432
4441443444144431
3333333333333331
dddddddddddddddc
cbbbbbbbbbbbbbba"""
    return img(g, L(('012345', MARBLE), ('abcdef', GOLD)))


def glass_img(g, lg, alpha):
    """Leaded glass: lead is opaque, panes take their alpha from the table."""
    im = img(g, lg)
    rows = g.strip('\n').split('\n')
    for y, r in enumerate(rows):
        for x, k in enumerate(r):
            if k in alpha:
                c = im.getpixel((x, y))
                im.putpixel((x, y), c[:3] + (alpha[k],))
    return im


VESPER_GLASS = """
0000000000000000
0rr0aaa00aaa0rr0
0r0aaba0abaa00r0
00aab00cc00baa00
0aab0cddddc0baa0
0ab0cdeffedc0ba0
0a00deffffed00a0
00cdefffggfedc00
00cdeffggffedc00
0a00defffffd00a0
0ab0cdeffedc0ba0
0aab0cddddc0baa0
00aab00cc00baa00
0r00aaba0abaa0r0
0rr0aaa00aaa0rr0
0000000000000000"""


def tex_vesper_glass():
    lg = {'0': LEAD[1], 'r': '#3c0b20', 'a': '#7a1430', 'b': '#a4203c', 'c': '#5a1840',
          'd': '#c0304a', 'e': '#e4586a', 'f': '#f08a8a', 'g': '#ffd27a'}
    alpha = {'r': 210, 'a': 170, 'b': 160, 'c': 175, 'd': 150, 'e': 140, 'f': 130, 'g': 200}
    return glass_img(VESPER_GLASS, lg, alpha)


WOLF = """
......w.......
.....ww.......
..w.www.......
..wwwww.......
..wewww.......
.wwwwww.......
.wwwwwww......
wwwwwwwww.....
wwwwwwwwwww..."""


def frost_grid():
    """Night quarries in a diagonal lead lattice, a full moon and a howling wolf."""
    wolf = WOLF.strip('\n').split('\n')
    rows = []
    for y in range(16):
        r = ''
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                k = '0'
            else:
                k = '0' if (x + y) % 5 == 0 else ('b' if (x - y) % 6 < 3 else 'a')
                d = math.hypot(x - 11, y - 4)
                if d < 2.6:
                    k = 'm'
                elif d < 3.4:
                    k = 'n'
                elif d < 4.1:
                    k = '0'
                wy = y - 6
                if 0 <= wy < len(wolf) and wolf[wy][x - 1] != '.':
                    k = wolf[wy][x - 1]
            r += k
        rows.append(r)
    return '\n'.join(rows)


def tex_frost_glass():
    lg = {'0': LEAD[1], 'a': '#3c78a8', 'b': '#5a9ccc', 'm': '#eef8ff', 'n': '#b0d4ec', 'w': '#101a30', 'e': '#9fe0ff'}
    alpha = {'a': 150, 'b': 135, 'm': 225, 'n': 205, 'w': 225, 'e': 230}
    return glass_img(frost_grid(), lg, alpha)


DAWN_GLASS = """
0000000000000000
0ww0aa0ww0aa0ww0
0w0waa0ww0aaw0w0
00wa0aa00aa0aw00
0aa0w0cccc0w0aa0
0aaw0cddddc0waa0
00000cdeedc00000
0wwwcdeffedcwww0
0wwwcdeffedcwww0
00000cdeedc00000
0aaw0cddddc0waa0
0aa0w0cccc0w0aa0
00wa0aa00aa0aw00
0w0waa0ww0aaw0w0
0ww0aa0ww0aa0ww0
0000000000000000"""


def tex_dawn_glass():
    lg = {'0': '#4a3410', 'w': '#f6f0dc', 'a': '#e8b432', 'c': '#c47a16', 'd': '#f0a02a', 'e': '#ffd25a', 'f': '#fff4b0'}
    alpha = {'w': 150, 'a': 165, 'c': 190, 'd': 180, 'e': 170, 'f': 200}
    return glass_img(DAWN_GLASS, lg, alpha)


def tex_pane_top(c):
    im = fill(16, 16, c[1])
    for y in range(16):
        px(im, 7, y, c[2])
    return im


# ------------------------------------------------------------------ prop materials
def metal(r, sheen=8):
    """Smooth metal for small parts: mid tone, a soft diagonal sheen and a matching shadow."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            k = (x + y) % sheen
            lv = 4 if k == 0 else 2 if k == sheen // 2 else 3
            im.putpixel((x, y), rgb(r[lv]))
    return im


def stone(r, courses=True):
    """Dressed stone: large ashlar blocks with a lit top edge and a dark bed joint."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            ly = y % 8
            j = (x + (8 if (y // 8) % 2 else 0)) % 16
            lv = 3
            if courses:
                if ly == 7 or j == 15:
                    lv = 1
                elif ly == 0 or j == 0:
                    lv = 4
            im.putpixel((x, y), rgb(r[lv]))
    return im


def velvet_plain():
    """Upholstery velvet: smooth nap with soft lit and shaded folds."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            k = (x + (y // 4)) % 8
            lv = 4 if k == 0 else 2 if k == 5 else 3
            im.putpixel((x, y), rgb(VELVET[lv]))
    return im


def candle():
    """Wax candle: soft vertical bands, drips at the top, wick socket."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            lv = [4, 4, 3, 3, 3, 2][x % 6] if x % 6 else 5
            im.putpixel((x, y), rgb(WAX[lv]))
    for x, n in [(1, 3), (4, 2), (8, 4), (13, 2)]:
        for y in range(n):
            px(im, x, y, WAX[5])
    for x in range(16):
        px(im, x, 0, WAX[5])
    return im


def flame():
    g = """
................
................
................
.......0........
.......1........
......121.......
......131.......
.....12321......
.....13431......
.....24542......
.....24542......
.....13531......
......343.......
......232.......
.......2........
................"""
    return img(g, L(('012345', FLAME)))


def chain():
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            link = (y // 3) % 2
            edge = (x in (6, 9) and not link) or (x in (7, 8) and link) or (y % 3 == 0 and 6 <= x <= 9 and not link)
            if 6 <= x <= 9 and edge:
                im.putpixel((x, y), rgb(IRON[4] if x < 8 else IRON[2]))
            elif 6 <= x <= 9:
                im.putpixel((x, y), rgb(IRON[1]))
    # fill any column fully so thin chain elements never go transparent
    for y in range(16):
        for x in range(16):
            if im.getpixel((x, y))[3] == 0:
                im.putpixel((x, y), rgb(IRON[3] if (y // 2) % 2 else IRON[2]))
    return im


def water():
    g = """
3333344443333333
3333444443333322
3334444333332222
3333333333322223
2333333333222233
2223333333333333
3222233333344443
3333333334444333
3333333333333333
3334443333333222
3344443333332223
3333333333222333
2233333333333333
3222333344443333
3333333444433333
3333333333333332"""
    im = img(g, L(('012345', WATER)))
    for x, y in [(5, 1), (11, 7), (6, 13)]:
        px(im, x, y, WATER[5])
    return im


# ------------------------------------------------------------------ vesper props
def wine_front():
    """Diamond lattice of bottle ends: cork and red foil, green and dark glass."""
    im = Image.new('RGBA', (16, 16), rgb(MAHOG[1]))
    for cy in range(4):
        for cx in range(4):
            x0, y0 = cx * 4, cy * 4
            # cell frame
            for i in range(4):
                px(im, x0 + i, y0, MAHOG[4] if i < 3 else MAHOG[3])
                px(im, x0, y0 + i, MAHOG[4])
                px(im, x0 + 3, y0 + i, MAHOG[2])
                px(im, x0 + i, y0 + 3, MAHOG[2])
            green = (cx + cy) % 3 != 0
            glass = ['#0c1a10', '#1c3a22', '#3a6a40'] if green else ['#14060a', '#3a0f1c', '#6a2034']
            px(im, x0 + 1, y0 + 1, glass[2])
            px(im, x0 + 2, y0 + 1, glass[1])
            px(im, x0 + 1, y0 + 2, glass[1])
            px(im, x0 + 2, y0 + 2, glass[0])
            if (cx * 3 + cy) % 4 == 1:
                px(im, x0 + 2, y0 + 1, VELVET[4])   # foil
                px(im, x0 + 1, y0 + 1, VELVET[5])
            elif (cx + cy * 2) % 5 == 2:
                px(im, x0 + 1, y0 + 1, '#c8a070')    # cork
    for i in range(16):
        px(im, i, 0, MAHOG[5])
        px(im, 0, i, MAHOG[5])
        px(im, i, 15, MAHOG[1])
        px(im, 15, i, MAHOG[1])
    return im


def wine_side():
    im = grain(MAHOG, 2)
    for i in range(16):
        px(im, i, 0, MAHOG[5])
        px(im, 0, i, MAHOG[5])
        px(im, i, 15, MAHOG[1])
        px(im, 15, i, MAHOG[1])
    for k in range(1, 4):
        for x in range(1, 15):
            px(im, x, k * 4, MAHOG[1])
            px(im, x, k * 4 - 1, MAHOG[4])
    return im


def mahogany_top():
    im = tex_planks(MAHOG)
    return im


def bat_face():
    """Gargoyle head front, 4 wide by 4 tall at uv (6..10, 3..7)."""
    im = stone(GLOOM, courses=False)
    face = {(6, 3): GLOOM[4], (7, 3): GLOOM[4], (8, 3): GLOOM[4], (9, 3): GLOOM[3],
            (6, 4): RED[4], (7, 4): GLOOM[2], (8, 4): GLOOM[2], (9, 4): RED[3],
            (6, 5): GLOOM[3], (7, 5): GLOOM[1], (8, 5): GLOOM[1], (9, 5): GLOOM[2],
            (6, 6): BONE[5], (7, 6): GLOOM[0], (8, 6): GLOOM[0], (9, 6): BONE[4]}
    for (x, y), c in face.items():
        px(im, x, y, c)
    return im


def bat_wing():
    """Membrane wing, 5 wide by 9 tall at uv (5..10, 2..11), attached on its right edge."""
    g = """
................
................
.......123......
......13442.....
.....134432.....
.....243322.....
.....234332.....
.....2.3322.....
.....2.2232.....
.......2.22.....
.........2......
................
................
................
................
................"""
    lg = L(('012345', GLOOM))
    return img(g, lg)


def vanity_front():
    im = grain(MAHOG, 1, vertical=False)
    bevel(im, 0, 0, 15, 15, MAHOG, 5, 1)
    for y0 in (2, 9):
        bevel(im, 2, y0, 13, y0 + 4, MAHOG, 4, 1, inner=3)
        px(im, 7, y0 + 2, BRASS[5])
        px(im, 8, y0 + 2, BRASS[3])
        px(im, 6, y0 + 2, BRASS[2])
    return im


def vanity_mirror():
    """Gilded frame (uv 3..13, 0..9) round a tall silvered glass with a pale reflection."""
    im = metal(GOLD)
    glass = ['#2a3848', '#3c5064', '#5a7088', '#86a0b8', '#c0d4e4']
    for y in range(9):
        for x in range(3, 13):
            edge = x in (3, 12) or y in (0, 8)
            if edge:
                c = GOLD[4] if (x == 3 or y == 0) else GOLD[2]
            elif x in (4, 11) or y in (1, 7):
                c = GOLD[1] if (x == 4 or y == 1) else GOLD[3]
            else:
                d = (x - 5) - (y - 2)
                c = glass[4] if d in (2, 3) else glass[3] if d in (1, 4, 6) else glass[2] if y < 5 else glass[1]
            px(im, x, y, c)
    # arched crest on the frame top
    px(im, 7, 0, GOLD[5])
    px(im, 8, 0, GOLD[5])
    px(im, 7, 1, VELVET[4])
    px(im, 8, 1, VELVET[3])
    return im


def table_top():
    """Mahogany boards across, an oxblood runner with gold fringe down the middle."""
    im = tex_planks(MAHOG)
    for y in range(16):
        for x in range(5, 11):
            lv = 3 if x in (6, 7, 8) else 2
            if x == 5:
                lv = 4
            if x == 10:
                lv = 1
            px(im, x, y, VELVET[lv])
        px(im, 4, y, GOLD[3] if y % 2 else GOLD[2])
        px(im, 11, y, GOLD[2] if y % 2 else GOLD[1])
    for y in (3, 11):
        px(im, 7, y, GOLD[4])
        px(im, 8, y, GOLD[3])
    return im


def throne_crest():
    g = """
.a..a..aa..a..a.
.ba.ba.bb.ab.ab.
bbbbbbbbbbbbbbbb
bcbbbbbbbbbbbbcb
cbbbcbbrrbbcbbbc
cbbbbbrrrrbbbbbc
dddddddddddddddd
................
................
................
................
................
................
................
................
................"""
    lg = {'a': GOLD[5], 'b': GOLD[3], 'c': GOLD[2], 'd': GOLD[1], 'r': RED[4]}
    return img(g, lg)


def dais():
    im = grain(MAHOG, 3, vertical=False)
    for x in range(16):
        px(im, x, 0, GOLD[4])
        px(im, x, 1, GOLD[2])
        px(im, x, 15, MAHOG[0])
    return im


# ------------------------------------------------------------------ frostfang props
PELT = """
......01
.....034
.....e44
...01344
...02344
0....234
10..1234
21112344
.1223444
..234444
..234444
.1223444
21112344
10..1234
0....123
......12"""


def fur_rug():
    """A wolf pelt seen from above: head to the north, legs splayed, tail to the south."""
    rows = [r + r[::-1].translate(str.maketrans('543', '432')) for r in PELT.strip('\n').split('\n')]
    lg = L(('012345', FUR))
    lg['e'] = '#9fe0ff'
    im = img('\n'.join(rows), lg)
    for y in range(4, 15):     # dark spine stripe
        for x in (7, 8):
            if im.getpixel((x, y))[3]:
                px(im, x, y, FUR[2] if x == 7 else FUR[1])
    px(im, 7, 0, FUR[0])
    px(im, 8, 0, FUR[0])
    return im


def bench_top():
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            lv = 4 if y % 5 else 3
            if (x + y * 3) % 13 == 0:
                lv = 3
            im.putpixel((x, y), rgb(RWOOD[lv]))
    for x in range(16):
        px(im, x, 0, RBARK[3])
        px(im, x, 15, RBARK[2])
    return im


def drum_side():
    """Hide stretched over a rimewood shell, laced in a zigzag of rawhide cord."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            if y < 2 or y > 12:
                lv = 4 if y in (0, 13) else 2
                im.putpixel((x, y), rgb(RBARK[lv + 1 if y in (0, 13) else lv]))
            else:
                lv = 3 if (x // 2) % 2 else 2
                im.putpixel((x, y), rgb(HIDE[lv + 1 if y < 4 else lv]))
    # zigzag lacing between the rims
    for x in range(16):
        y = 2 + abs((x % 8) - 4) * 10 // 4
        for yy in (y, y + 1):
            if 2 <= yy <= 12:
                px(im, x, yy, BONE[4] if yy == y else BONE[2])
    for x in range(0, 16, 4):
        px(im, x, 1, BRASS[4])
        px(im, x, 13, BRASS[3])
    for x in range(16):
        px(im, x, 15, RBARK[1])
        px(im, x, 14, RBARK[2])
    return im


def drum_top():
    """Stretched hide with a painted moon and three claw marks, cords round the rim."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 7.2:
                c = RBARK[2]
            elif d > 6.2:
                c = RBARK[4] if (x + y) < 15 else RBARK[3]
            else:
                c = HIDE[4] if d < 3 else HIDE[3] if d < 5.4 else HIDE[2]
            im.putpixel((x, y), rgb(c))
    for x, y in [(6, 4), (7, 4), (5, 5), (5, 6), (5, 7), (6, 8), (7, 8)]:   # crescent
        px(im, x, y, RED[3])
    for k in range(3):    # claw marks
        for i in range(3):
            px(im, 9 + k, 6 + i + (k % 2), RED[2])
    return im


def wolf_skull(front=True):
    """Bone with eye sockets, brow and fangs. Front art sits at uv (5..11, 4..10)."""
    im = metal(BONE, 11)
    if front:
        g = """
.333332
3444443
4211243
3200023
3322333
3445443"""
        rows = g.strip('\n').split('\n')
        for y, r in enumerate(rows):
            for x, k in enumerate(r):
                if k != '.':
                    px(im, 5 + x, 4 + y, BONE[int(k)])
        px(im, 6, 6, '#7fd0ff')
        px(im, 10, 6, '#5ab0e0')
    return im


def snout():
    """Snout front at uv (6..9.5, 7.5..11): dark nose on top, fangs at the bottom."""
    im = metal(BONE, 11)
    for x in range(6, 10):
        px(im, x, 7, BONE[0] if 7 <= x <= 8 else BONE[3])
        px(im, x, 8, BONE[1] if 7 <= x <= 8 else BONE[4])
        px(im, x, 10, BONE[5] if x in (6, 9) else BONE[2])
    return im


def totem_pole():
    """Carved pole: stacked bands of red ochre and charcoal chevrons."""
    im = grain(RBARK, 4)
    for y in range(16):
        band = y // 4
        for x in range(16):
            if band % 2 == 0 and y % 4 in (1, 2):
                if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                    px(im, x, y, RED[3] if y % 4 == 1 else RED[2])
            if y % 4 == 3:
                px(im, x, y, RBARK[1])
    return im


def plaque():
    im = grain(OAK, 5)
    bevel(im, 0, 0, 15, 15, OAK, 5, 1)
    return im


def spoils_hide():
    """Stretched hide with a painted howling wolf and moon, lashed to its frame."""
    g = """
aaaaaaaaaaaaaaaa
abbbbbbbbbbbbbba
abcccccccccccbba
abccccccccrrcbba
abcccccccrrrrcba
abccccccccrrcbba
abcccccccccccbba
abcccrccccccccba
abccrrcccccccbba
abcrrrrcccccccba
abcrrrrrrccccbba
abrrrrrrrrrrccba
abcccccccccccbba
abbbbbbbbbbbbbba
aaaaaaaaaaaaaaaa
aaaaaaaaaaaaaaaa"""
    lg = {'a': HIDE[1], 'b': HIDE[2], 'c': HIDE[4], 'r': '#2a1a14'}
    im = img(g, lg)
    for x, y in [(10, 3), (11, 3), (10, 4)]:
        px(im, x, y, BONE[5])
    return im


def spear():
    """Shaft texture: ash wood with a moonsteel head at the top (v 0..4) and bindings."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            c = RWOOD[3] if x % 2 else RWOOD[2]
            if y < 4:
                c = RAMPS['moon'][4] if x % 2 == 0 else RAMPS['moon'][3]
                if y == 0:
                    c = RAMPS['moon'][5]
            elif y == 4 or y == 5:
                c = HIDE[3] if y == 4 else HIDE[2]
            im.putpixel((x, y), rgb(c))
    return im


def antler():
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            lv = 4 if (x + y) % 5 == 0 else 3 if (x * 3 + y) % 7 else 2
            im.putpixel((x, y), rgb(BONE[lv]))
    return im


# ------------------------------------------------------------------ dawn props
def pew_end():
    """Pew end panel: carved pointed arch with a gilded sun boss."""
    g = """
....45555554....
..455444444554..
.45444444444434.
4544433333344343
5444322222234343
5443211111123343
5443211111123343
5443211aa1123343
5443211aa1123343
5443211111123343
5443211111123343
5443211111123343
5443222222223343
5444333333333343
5444444444444443
3333333333333332"""
    lg = L(('012345', OAK))
    lg['a'] = GOLD[4]
    im = img(g.replace('.', '4'), lg)
    return im


def weapon_arms():
    """A silver longsword and a hunter's crossbow hung on the rack, cut out."""
    g = """
..f.............
.fge........u...
.fge.......uvu..
.fge......uvvwu.
.fge.....uvwwvu.
.fge.....uvw.vu.
.fge.....uvwwvu.
.fge......uwwu..
.fge.......ww...
hhhhh......ww...
.aba.......ww...
.aba......wxxw..
.aba.......xx...
.aba.......xx...
.cdc.......xx...
..c........ww..."""
    lg = {'f': '#f6f9fc', 'g': '#c2ccda', 'e': '#5f6c83', 'h': GOLD[3], 'a': HIDE[3], 'b': HIDE[1], 'c': GOLD[2], 'd': GOLD[4],
          'u': OAK[2], 'v': OAK[4], 'w': OAK[3], 'x': GOLD[3]}
    return img(g, lg)


def lectern_book():
    """An open book of hours: two cream pages, ruled lines, an illuminated sun, red ribbon."""
    g = """
dddddddddddddddd
deeeeeeedeeeeeee
de1111e1d1e111ee
deeeeeeedeeeeeee
de1e111ede11e11e
deeeeeeedeeeeeee
de111e1edeaaaeee
deeeeeeedeabaeee
de11e11edeaaaeee
deeeeeeedeeeeeee
de1111eede1e111e
deeeeeeedeeeeeee
de11e111de111e1e
deeeeeeerdeeeeee
dddddddrrddddddd
ddddddddrddddddd"""
    lg = {'d': OAK[1], 'e': CLOTH[5], '1': CLOTH[2], 'a': GOLD[3], 'b': GOLD[5], 'r': RED[3]}
    return img(g, lg)


def lectern_front():
    im = grain(OAK, 6)
    bevel(im, 0, 0, 15, 15, OAK, 5, 1)
    cx, cy = 7.5, 5.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            a = math.atan2(y - cy, x - cx)
            if d < 1.6:
                px(im, x, y, GOLD[5] if x + y < 13 else GOLD[4])
            elif d < 2.5:
                px(im, x, y, GOLD[3])
            elif d < 4.4 and (round(a / (math.pi / 4)) % 2 == 0) and abs(a / (math.pi / 4) - round(a / (math.pi / 4))) < .22:
                px(im, x, y, GOLD[4] if y < cy else GOLD[2])
    return im


def reliquary_side():
    """Gilded casket side: enamel panel, a crystal window and the glowing relic inside."""
    g = """
dddddddddddddddd
deeeeeeeeeeeeeec
deffffffffffffbc
defbbbbbbbbbbebc
defbxxxxxxxxbebc
defbxyyyyyyxbebc
defbxyzzzzyxbebc
defbxyz**zyxbebc
defbxyzzzzyxbebc
defbxyyyyyyxbebc
defbxxxxxxxxbebc
defbbbbbbbbbbebc
deeeeeeeeeeeeebc
dbbbbbbbbbbbbbbc
dcccccccccccccca
aaaaaaaaaaaaaaaa"""
    lg = L(('abcdef', GOLD))
    lg.update({'x': '#5a7c9c', 'y': '#9cc4e0', 'z': '#e8f4ff', '*': '#ffffff'})
    return img(g, lg)


def sun_boss():
    """Sun boss for the crucifix crossing: gold rays round a white-gold centre."""
    im = metal(GOLD)
    g = """
..4.
.454
4553
.43."""
    for y, r in enumerate(g.strip('\n').split('\n')):
        for x, k in enumerate(r):
            if k != '.':
                px(im, 6 + x, 3 + y, GOLD[int(k)])
    return im


def font_side():
    im = stone(MARBLE, courses=False)
    for x in range(16):
        px(im, x, 0, GOLD[4])
        px(im, x, 1, GOLD[2])
        px(im, x, 15, MARBLE[1])
    for x in range(1, 16, 3):
        px(im, x, 7, MARBLE[1])
        px(im, x, 8, MARBLE[5])
    return im


# ------------------------------------------------------------------ textures written by this script
TEXTURES = {
    'vesper_tracery': tex_tracery, 'oxblood_velvet': tex_velvet, 'rimewood_planks': lambda: tex_planks(RWOOD, True),
    'rimewood_log': tex_bark, 'rimewood_log_top': tex_log_top, 'fur_block': tex_fur, 'sun_tiles': tex_sun_tiles,
    'gilded_trim': tex_gilded, 'vesper_stained_glass': tex_vesper_glass, 'frost_stained_glass': tex_frost_glass,
    'dawn_stained_glass': tex_dawn_glass, 'vesper_stained_glass_pane_top': lambda: tex_pane_top(LEAD),
    'frost_stained_glass_pane_top': lambda: tex_pane_top(LEAD), 'dawn_stained_glass_pane_top': lambda: tex_pane_top(['#2a1c08', '#4a3410', '#6a4c18']),
    # shared prop materials
    'decor_mahogany': lambda: grain(MAHOG, 0), 'decor_mahogany_boards': mahogany_top, 'decor_velvet': velvet_plain,
    'decor_brass': lambda: metal(BRASS), 'decor_gold': lambda: metal(GOLD), 'decor_iron': lambda: metal(IRON, 6),
    'decor_wax': candle, 'decor_flame': flame, 'decor_chain': chain, 'decor_gloomstone': lambda: stone(GLOOM),
    'decor_marble': lambda: stone(MARBLE), 'decor_granite': lambda: stone(GRANITE), 'decor_bone': lambda: metal(BONE, 11),
    'decor_antler': antler, 'decor_hide': lambda: grain(HIDE, 2), 'decor_oak': lambda: grain(OAK, 0),
    'decor_oak_boards': lambda: tex_planks(OAK), 'decor_water': water, 'decor_crimson_glass': lambda: metal(RED, 5),
    # props
    'wine_rack_front': wine_front, 'wine_rack_side': wine_side, 'bat_gargoyle_face': bat_face, 'bat_gargoyle_wing': bat_wing,
    'vanity_mirror_front': vanity_front, 'vanity_mirror_glass': vanity_mirror, 'dining_table_top': table_top,
    'velvet_throne_crest': throne_crest, 'velvet_throne_dais': dais,
    'fur_rug': fur_rug, 'log_bench_top': bench_top, 'hide_drum_side': drum_side, 'hide_drum_top': drum_top,
    'wolf_skull_front': wolf_skull, 'wolf_skull_snout': snout, 'bone_totem_pole': totem_pole, 'wolf_skull_plaque': plaque,
    'hunting_spoils_hide': spoils_hide, 'hunting_spoils_spear': spear,
    'chapel_pew_end': pew_end, 'weapon_rack_arms': weapon_arms, 'sun_lectern_book': lectern_book,
    'sun_lectern_front': lectern_front, 'reliquary_side': reliquary_side, 'crucifix_boss': sun_boss,
    'holy_water_font_side': font_side,
}

FACE = dict(n='north', s='south', e='east', w='west', u='up', d='down')


def E(f, t, tex, faces='nsewud', uv=None, rot=None, shade=True, tint=None):
    """One cuboid. tex is a texture key for every face or a {face letter: key} map; uv maps a
    face letter to an explicit uv rectangle; rot is (axis, angle, origin)."""
    out = {}
    for c in faces:
        k = tex[c] if isinstance(tex, dict) else tex
        if k is None:
            continue
        face = dict(texture='#' + k)
        if uv and c in uv:
            face['uv'] = uv[c]
        out[FACE[c]] = face
    e = {'from': list(f), 'to': list(t), 'faces': out}
    if rot:
        e['rotation'] = dict(axis=rot[0], angle=rot[1], origin=list(rot[2]))
    if not shade:
        e['shade'] = False
    return e


def flame_at(x, y, z, h=2.5, w=2.0):
    """Two crossed planes of candle flame centred on (x, z), from y up h pixels."""
    uv = [6, 3, 10, 15]
    return [
        E((x - w / 2, y, z), (x + w / 2, y + h, z), 'flame', 'ns', uv=dict(n=uv, s=uv), rot=('y', 45, (x, y, z)), shade=False),
        E((x, y, z - w / 2), (x, y + h, z + w / 2), 'flame', 'ew', uv=dict(e=uv, w=uv), rot=('y', 45, (x, y, z)), shade=False),
    ]


def candle_at(x, z, y0, y1, w=2.0):
    h = w / 2
    return [E((x - h, y0, z - h), (x + h, y1, z + h), 'wax', 'nsewu')] + flame_at(x, y1, z)


def chair():
    el = []
    for x0 in (3, 11):
        el.append(E((x0, 0, 3), (x0 + 2, 5, 5), 'wood', 'nsewd'))                    # front legs
        el.append(E((x0, 0, 11), (x0 + 2, 15, 13), 'wood'))                         # back posts
        el.append(E((x0 + .5, 15, 11.5), (x0 + 1.5, 16, 12.5), 'gold', 'nsewu'))     # finials
    el.append(E((3, 5, 3), (13, 6, 11), 'wood', 'nsewd'))                            # seat rail
    el.append(E((3, 6, 3), (13, 8, 11), dict(n='velvet', s='velvet', e='velvet', w='velvet', u='tuft'), 'nsewu'))
    el.append(E((5, 8, 11.5), (11, 14, 12.5), dict(n='tuft', s='wood', e='wood', w='wood'), 'nsew'))
    el.append(E((5, 14, 11), (11, 15.5, 13), 'wood', 'nsewu'))                       # crest rail
    el.append(E((7, 15.5, 11.5), (9, 16, 12.5), 'gold', 'nsewu'))
    return dict(wood='decor_mahogany', velvet='decor_velvet', tuft='oxblood_velvet', gold='decor_gold'), el


def throne():
    el = [E((1, 0, 2), (15, 2, 15), dict(n='dais', s='dais', e='dais', w='dais', u='boards', d='boards'))]
    el.append(E((2, 2, 3), (14, 5, 13), 'wood', 'nsew'))
    el.append(E((3, 5, 3), (13, 7, 12.5), dict(n='velvet', e='velvet', w='velvet', u='tuft'), 'newu'))
    for x0 in (1, 13):
        el.append(E((x0, 2, 4), (x0 + 2, 9, 13), 'wood', 'nsewu'))                   # arm panels
        el.append(E((x0 - .25, 9, 3), (x0 + 2.25, 10, 13.5), 'velvet', 'nsewud'))    # arm pads
        el.append(E((x0, 7, 3), (x0 + 2, 9, 4), 'gold', 'nsew'))                     # lion caps
    el.append(E((2, 2, 13), (14, 14, 15), dict(n='wood', s='wood', e='wood', w='wood', u='wood'), 'nsewu'))
    el.append(E((3.5, 7, 12.5), (12.5, 13.5, 13), dict(n='tuft'), 'n'))
    el.append(E((2, 14, 13.5), (14, 16, 14.5), dict(n='crest', s='crest'), 'ns', uv=dict(n=[2, 0, 14, 2], s=[2, 0, 14, 2])))
    for x0 in (1.5, 12.5):
        el.append(E((x0, 12, 12.5), (x0 + 2, 16, 15.5), 'gold', 'nsewu'))           # spires
    return dict(wood='decor_mahogany', velvet='decor_velvet', tuft='oxblood_velvet', gold='decor_gold',
                crest='velvet_throne_crest', dais='velvet_throne_dais', boards='decor_mahogany_boards'), el


def candelabra():
    el = [E((5, 0, 5), (11, 1, 11), 'iron'), E((6, 1, 6), (10, 2, 10), 'iron', 'nsewu'),
          E((7, 2, 7), (9, 11, 9), 'iron', 'nsew'), E((6.5, 5, 6.5), (9.5, 6.5, 9.5), 'brass'),
          E((4, 10, 7.25), (12, 11, 8.75), 'iron')]
    for x in (5, 11):
        el.append(E((x - 1, 11, 7), (x + 1, 12, 9), 'brass', 'nsewud'))
        el += candle_at(x, 8, 12, 14.5)
    el.append(E((7, 11, 7), (9, 13, 9), 'brass', 'nsewu'))
    el += candle_at(8, 8, 13, 15.5)
    return dict(iron='decor_iron', brass='decor_brass', wax='decor_wax', flame='decor_flame'), el


def chandelier():
    el = [E((7.5, 12, 7.5), (8.5, 16, 8.5), 'chain', 'nsew'),
          E((6, 9, 6), (10, 12, 10), 'brass'), E((7, 7, 7), (9, 9, 9), 'glass'),
          E((7.5, 5, 7.5), (8.5, 7, 8.5), 'glass', 'nsewd'),
          E((2, 9, 7.5), (14, 10, 8.5), 'brass'), E((7.5, 9, 2), (8.5, 10, 14), 'brass')]
    for x, z in [(3, 8), (13, 8), (8, 3), (8, 13)]:
        el.append(E((x - 1, 10, z - 1), (x + 1, 11, z + 1), 'brass'))
        el += candle_at(x, z, 11, 13.5)
        el.append(E((x - .5, 6.5, z - .5), (x + .5, 9, z + .5), 'glass', 'nsewd'))
    for x, z in [(5, 5), (11, 5), (5, 11), (11, 11)]:
        el.append(E((x - .5, 7.5, z - .5), (x + .5, 9.5, z + .5), 'glass', 'nsewd'))
    el.append(E((4.5, 9.5, 4.5), (11.5, 10, 11.5), 'brass', 'nsewud'))
    return dict(chain='decor_chain', brass='decor_brass', glass='decor_crimson_glass', wax='decor_wax', flame='decor_flame'), el


def wine_rack():
    el = [E((0, 0, 0), (16, 16, 16), dict(n='front', s='side', e='side', w='side', u='top', d='top'))]
    return dict(front='wine_rack_front', side='wine_rack_side', top='decor_mahogany_boards'), el


def gargoyle():
    el = [E((4, 0, 4), (12, 3, 12), 'stone'), E((5, 3, 6), (11, 9, 11), 'stone'),
          E((5, 3, 4), (7, 5, 6), 'stone', 'nsewu'), E((9, 3, 4), (11, 5, 6), 'stone', 'nsewu'),
          E((6, 9, 5), (10, 13, 9), dict(n='face', s='stone', e='stone', w='stone', u='stone', d='stone'),
            uv=dict(n=[6, 3, 10, 7])),
          E((6, 13, 6), (7, 15, 8), 'stone', 'nsewu'), E((9, 13, 6), (10, 15, 8), 'stone', 'nsewu')]
    wing = [5, 2, 10, 11]
    flip = [10, 2, 5, 11]
    el.append(E((1, 5, 9), (6, 14, 9), dict(n='wing', s='wing'), 'ns', uv=dict(n=flip, s=wing)))
    el.append(E((10, 5, 9), (15, 14, 9), dict(n='wing', s='wing'), 'ns', uv=dict(n=wing, s=flip)))
    return dict(stone='decor_gloomstone', face='bat_gargoyle_face', wing='bat_gargoyle_wing'), el


def vanity():
    el = [E((1, 0, 11), (15, 7, 16), dict(n='front', s='wood', e='wood', w='wood', u='boards', d='boards')),
          E((3, 7, 14), (13, 16, 15.5), dict(n='mirror', s='gold', e='gold', w='gold', u='gold'), 'nsewu', uv=dict(n=[3, 0, 13, 9])),
          E((4, 7, 12), (5, 9, 13), 'glass', 'nsewu'), E((4.25, 9, 12.25), (4.75, 9.5, 12.75), 'gold', 'nsewu'),
          E((10, 7, 12), (12, 8, 13.5), 'gold', 'nsewu')]
    return dict(front='vanity_mirror_front', wood='decor_mahogany', boards='decor_mahogany_boards', mirror='vanity_mirror_glass',
                gold='decor_gold', glass='decor_crimson_glass'), el


def table():
    el = [E((0, 13, 0), (16, 15, 16), dict(n='wood', s='wood', e='wood', w='wood', u='top', d='boards')),
          E((1.5, 11, 1.5), (14.5, 13, 14.5), 'wood', 'nsewd')]
    for x in (1, 13):
        for z in (1, 13):
            el.append(E((x, 0, z), (x + 2, 11, z + 2), 'wood', 'nsew'))
            el.append(E((x - .25, 4, z - .25), (x + 2.25, 5, z + 2.25), 'gold', 'nsewud'))
            el.append(E((x - .25, 0, z - .25), (x + 2.25, 1, z + 2.25), 'wood', 'nsewu'))
    return dict(wood='decor_mahogany', top='dining_table_top', boards='decor_mahogany_boards', gold='decor_gold'), el


def rug():
    el = [E((0, .1, 0), (16, .1, 16), 'pelt', 'ud', uv=dict(u=[0, 0, 16, 16], d=[0, 16, 16, 0]))]
    return dict(pelt='fur_rug'), el


def bench():
    el = []
    for x0 in (1, 12):
        el.append(E((x0, 0, 5), (x0 + 3, 4, 11), dict(n='bark', s='bark', e='bark', w='bark', u='ring', d='ring')))
    el.append(E((0, 4, 3), (16, 7, 13), dict(n='bark', s='bark', e='ring', w='ring', u='top', d='bark')))
    el.append(E((5, 7, 3), (11, 7.5, 13), 'fur', 'nsewu'))
    el.append(E((5, 4, 2.5), (11, 7.5, 3), 'fur', 'nsewd'))
    el.append(E((5, 4, 13), (11, 7.5, 13.5), 'fur', 'nsewd'))
    return dict(bark='rimewood_log', ring='rimewood_log_top', top='log_bench_top', fur='fur_block'), el


def antlers():
    el = [E((7.5, 11, 7.5), (8.5, 16, 8.5), 'chain', 'nsew')]
    # cartwheel rim and spokes
    el += [E((4, 10, 4), (12, 11.5, 5), 'wood'), E((4, 10, 11), (12, 11.5, 12), 'wood'),
           E((4, 10, 5), (5, 11.5, 11), 'wood'), E((11, 10, 5), (12, 11.5, 11), 'wood'),
           E((7.5, 10.25, 5), (8.5, 11.25, 11), 'wood'), E((5, 10.25, 7.5), (11, 11.25, 8.5), 'wood'),
           E((7, 9.5, 7), (9, 12, 9), 'iron')]
    # four antlers sweeping out and up, with tines
    for sx, sz in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        def at(a, b):   # a along the arm from the rim outward, b lateral
            x = 8 + sx * a + (sz != 0) * b
            z = 8 + sz * a + (sx != 0) * b
            return x, z
        for a0, a1, y0, y1 in [(4, 6.5, 10.25, 11.25), (6, 7, 11.25, 14.5), (5, 5.75, 11.25, 13)]:
            (x0, z0), (x1, z1) = at(a0, -.5), at(a1, .5)
            el.append(E((min(x0, x1), y0, min(z0, z1)), (max(x0, x1), y1, max(z0, z1)), 'antler', 'nsewud'))
    for x, z in [(4.5, 4.5), (11.5, 4.5), (4.5, 11.5), (11.5, 11.5)]:
        el += candle_at(x, z, 11.5, 13.5, w=1.5)
    el.append(E((7.5, 6, 7.5), (8.5, 9.5, 8.5), 'hide', 'nsewd'))
    el.append(E((7, 5, 7), (9, 6, 9), 'bone'))
    return dict(chain='decor_chain', wood='rimewood_log', iron='decor_iron', antler='decor_antler', wax='decor_wax',
                flame='decor_flame', hide='decor_hide', bone='decor_bone'), el


def totem():
    el = [E((3, 0, 3), (13, 2, 13), 'stone'), E((4, 2, 4), (12, 3, 12), 'stone', 'nsewu'),
          E((6.5, 3, 6.5), (9.5, 12, 9.5), 'pole', 'nsew'),
          E((3, 8, 7.5), (13, 9, 8.5), 'bone'),
          E((3.5, 5, 7.75), (4.5, 8, 8.25), 'hide', 'nsewd'), E((11.5, 5, 7.75), (12.5, 8, 8.25), 'hide', 'nsewd'),
          E((3.5, 4, 7.5), (4.5, 5, 8.5), 'bone', 'nsewd'), E((11.5, 4, 7.5), (12.5, 5, 8.5), 'bone', 'nsewd'),
          E((5, 12, 6), (11, 16, 12), dict(n='skull', s='bone', e='bone', w='bone', u='bone', d='bone'), uv=dict(n=[5, 4, 11, 8])),
          E((6.5, 12, 3), (9.5, 14.5, 6), dict(n='snout', s='bone', e='bone', w='bone', u='bone', d='bone'), uv=dict(n=[6, 7.5, 9, 10])),
          E((5, 15, 9), (6, 16.5, 10.5), 'bone', 'nsewu'), E((10, 15, 9), (11, 16.5, 10.5), 'bone', 'nsewu')]
    return dict(stone='decor_granite', pole='bone_totem_pole', bone='decor_bone', hide='decor_hide',
                skull='wolf_skull_front', snout='wolf_skull_snout'), el


def trophy():
    el = [E((3, 4, 15), (13, 12, 16), 'plaque'), E((4, 2, 15), (12, 14, 16), 'plaque'),
          E((5, 6, 12), (11, 12, 15), dict(n='skull', s='bone', e='bone', w='bone', u='bone', d='bone'), uv=dict(n=[5, 4, 11, 10])),
          E((6.5, 5.5, 10), (9.5, 9, 12), dict(n='snout', s='bone', e='bone', w='bone', u='bone', d='bone'), uv=dict(n=[6, 7.5, 9, 11])),
          E((6.5, 4.5, 10.5), (9.5, 5.5, 12.5), 'bone', 'nsewud'),
          E((5.5, 12, 13), (7, 13.5, 14), 'bone', 'nsewu'), E((9, 12, 13), (10.5, 13.5, 14), 'bone', 'nsewu')]
    return dict(plaque='wolf_skull_plaque', bone='decor_bone', skull='wolf_skull_front', snout='wolf_skull_snout'), el


def drum():
    el = [E((3, 1, 2), (13, 11, 14), dict(n='side', s='side', e='side', w='side', u='top'), 'nsewu'),
          E((2, 1, 3), (14, 11, 13), dict(n='side', s='side', e='side', w='side', u='top'), 'nsewu'),
          E((3, 0, 3), (13, 1, 13), 'wood')]
    return dict(side='hide_drum_side', top='hide_drum_top', wood='rimewood_log'), el


def spoils():
    el = [E((2, 1, 14), (3, 13, 15), 'wood'), E((13, 1, 14), (14, 13, 15), 'wood'),
          E((1, 12, 14), (15, 13, 15), 'wood'), E((1, 1, 14), (15, 2, 15), 'wood'),
          E((3, 2, 14.5), (13, 12, 14.5), dict(n='hide', s='hide'), 'ns', uv=dict(n=[3, 2, 13, 12], s=[3, 2, 13, 12])),
          E((2, 13, 14), (14, 15, 16), 'fur')]
    for ang in (45, -45):
        el.append(E((7.5, -1, 12.5), (8.5, 17, 13.5), 'spear', 'nsewud', rot=('z', ang, (8, 8, 13)),
                    uv=dict(n=[7, 0, 8, 16], s=[7, 0, 8, 16], e=[7, 0, 8, 16], w=[7, 0, 8, 16])))
    return dict(wood='rimewood_log', hide='hunting_spoils_hide', spear='hunting_spoils_spear', fur='fur_block'), el


def crucifix():
    el = [E((4, 0, 6), (12, 2, 10), 'marble'), E((5, 2, 6.5), (11, 3, 9.5), 'marble', 'nsewu'),
          E((7, 3, 7), (9, 15, 9), 'iron', 'nsew'), E((4.5, 10, 7), (11.5, 12, 9), 'iron', 'nsud'),
          E((6.5, 15, 6.5), (9.5, 16, 9.5), 'gold'),
          E((4, 9.5, 6.5), (5, 12.5, 9.5), 'gold'), E((11, 9.5, 6.5), (12, 12.5, 9.5), 'gold'),
          E((6.5, 9.5, 6.5), (9.5, 12.5, 9.5), dict(n='boss', s='boss', e='gold', w='gold', u='gold', d='gold'),
            uv=dict(n=[6, 3, 9, 6], s=[6, 3, 9, 6]))]
    return dict(marble='decor_marble', iron='decor_iron', gold='decor_gold', boss='crucifix_boss'), el


def wall_cross():
    el = [E((7, 2, 14.5), (9, 15, 16), 'iron', 'nsew'), E((4.5, 9, 14.5), (11.5, 11, 16), 'iron', 'nsud'),
          E((6.5, 14, 14), (9.5, 15, 16), 'gold'), E((4, 8.5, 14), (5, 11.5, 16), 'gold'), E((11, 8.5, 14), (12, 11.5, 16), 'gold'),
          E((6.5, 8.5, 14), (9.5, 11.5, 16), dict(n='boss', e='gold', w='gold', u='gold', d='gold'), 'newud', uv=dict(n=[6, 3, 9, 6])),
          E((6, 1, 14), (10, 2, 16), 'gold')]
    return dict(iron='decor_iron', gold='decor_gold', boss='crucifix_boss'), el


def pew():
    el = []
    for x0 in (0, 14.5):
        el.append(E((x0, 0, 2), (x0 + 1.5, 15, 14), dict(n='oak', s='oak', e='end', w='end', u='oak', d='oak'),
                    uv=dict(e=[2, 1, 14, 16], w=[2, 1, 14, 16])))
    el += [E((1.5, 6, 3), (14.5, 7.5, 11), dict(n='oak', s='oak', u='boards', d='boards'), 'nsud'),
           E((1.5, 7.5, 11), (14.5, 14, 12.5), dict(n='boards', s='boards', u='oak'), 'nsu'),
           E((1.5, 14, 10.5), (14.5, 15, 13), 'oak', 'nsud'),
           E((1.5, 3, 10.5), (14.5, 6, 11.5), 'oak', 'nsd'),
           E((1.5, 1, 2.5), (14.5, 2.5, 4.5), 'velvet', 'nsu'),
           E((1.5, 13.5, 11), (14.5, 14, 12.5), 'gold', 'n')]
    return dict(oak='decor_oak', boards='decor_oak_boards', end='chapel_pew_end', velvet='decor_velvet', gold='decor_gold'), el


def font():
    el = [E((4, 0, 4), (12, 2, 12), 'marble'), E((6, 2, 6), (10, 8, 10), 'marble', 'nsew'),
          E((5.5, 5, 5.5), (10.5, 6, 10.5), 'gold'),
          E((3, 8, 3), (13, 10, 13), 'marble', 'nsewd'),
          E((2, 10, 2), (14, 13, 3), 'side', uv=dict(n=[2, 0, 14, 3], s=[2, 0, 14, 3])), E((2, 10, 13), (14, 13, 14), 'side', uv=dict(n=[2, 0, 14, 3], s=[2, 0, 14, 3])),
          E((2, 10, 3), (3, 13, 13), 'side', uv=dict(e=[3, 0, 13, 3], w=[3, 0, 13, 3])), E((13, 10, 3), (14, 13, 13), 'side', uv=dict(e=[3, 0, 13, 3], w=[3, 0, 13, 3])),
          E((3, 10, 3), (13, 12, 13), 'water', 'u', shade=False)]
    return dict(marble='decor_marble', gold='decor_gold', side='holy_water_font_side', water='decor_water'), el


def candlestick():
    el = [E((5, 0, 5), (11, 1, 11), 'brass'), E((6, 1, 6), (10, 2, 10), 'brass', 'nsewu'),
          E((7, 2, 7), (9, 9, 9), 'brass', 'nsew'), E((6.5, 5, 6.5), (9.5, 6.5, 9.5), 'brass'),
          E((6, 9, 6), (10, 10, 10), 'brass')]
    el += candle_at(8, 8, 10, 14)
    return dict(brass='decor_brass', wax='decor_wax', flame='decor_flame'), el


def rack():
    el = [E((1, 0, 14), (3, 16, 16), 'oak'), E((13, 0, 14), (15, 16, 16), 'oak'),
          E((3, 3, 14.5), (13, 5, 16), 'oak', 'nsud'), E((3, 11, 14.5), (13, 13, 16), 'oak', 'nsud'),
          E((1, 15, 13.5), (3, 16, 16), 'gold'), E((13, 15, 13.5), (15, 16, 16), 'gold'),
          E((3, 0, 13.5), (13, 16, 13.5), dict(n='arms', s='arms'), 'ns', uv=dict(n=[0, 0, 16, 16], s=[16, 0, 0, 16]))]
    for x in (4, 11):
        el.append(E((x, 11.5, 12.5), (x + 1, 12.5, 14.5), 'gold', 'nsewu'))
    return dict(oak='decor_oak', gold='decor_gold', arms='weapon_rack_arms'), el


def lectern():
    el = [E((2, 0, 2), (14, 2, 14), dict(n='oak', s='oak', e='oak', w='oak', u='boards', d='boards')),
          E((5, 2, 5), (11, 12, 11), dict(n='front', s='front', e='oak', w='oak'), 'nsew'),
          E((2, 11, 3), (14, 14, 14), dict(n='oak', s='oak', e='oak', w='oak', u='boards', d='boards'), rot=('x', -22.5, (8, 12, 8))),
          E((3, 14, 4), (13, 14.5, 13), dict(u='book', n='page', s='page', e='page', w='page'), 'nsewu',
            rot=('x', -22.5, (8, 12, 8)), uv=dict(u=[0, 1, 16, 15]))]
    return dict(oak='decor_oak', boards='decor_oak_boards', front='sun_lectern_front', book='sun_lectern_book', page='decor_marble'), el


def reliquary():
    el = [E((3, 0, 3), (13, 2, 13), 'gold'), E((4, 2, 4), (12, 8, 12), dict(n='side', s='side', e='side', w='side'), 'nsew',
                                                   uv={c: [0, 2, 16, 14] for c in 'nsew'}),
          E((3.5, 8, 3.5), (12.5, 9, 12.5), 'gold'), E((5, 9, 4.5), (11, 10, 11.5), 'gold', 'nsewu'),
          E((6.5, 10, 5), (9.5, 11, 11), 'gold', 'nsewu'),
          E((7.5, 10, 7.5), (8.5, 14, 8.5), 'gold', 'nsew'), E((6.5, 12, 7.5), (9.5, 13, 8.5), 'gold')]
    for x in (3, 12):
        for z in (3, 12):
            el.append(E((x, 2, z), (x + 1, 9, z + 1), 'gold', 'nsew'))
    return dict(gold='decor_gold', side='reliquary_side'), el


PROPS = {
    'velvet_chair': chair, 'velvet_throne': throne, 'gothic_candelabra': candelabra, 'crimson_chandelier': chandelier,
    'wine_rack': wine_rack, 'bat_gargoyle': gargoyle, 'vanity_mirror': vanity, 'dining_table': table,
    'fur_rug': rug, 'log_bench': bench, 'antler_chandelier': antlers, 'bone_totem': totem, 'wolf_skull_trophy': trophy,
    'hide_drum': drum, 'hunting_spoils': spoils,
    'iron_crucifix': crucifix, 'wall_crucifix': wall_cross, 'chapel_pew': pew, 'holy_water_font': font,
    'brass_candlestick': candlestick, 'weapon_rack': rack, 'sun_lectern': lectern, 'reliquary': reliquary,
}


# ------------------------------------------------------------------ bloodline sets
from palette import LINES as PALETTE
LINE_IDS = list(PALETTE)
LINE_CLAN = {i: 2 if i == 'bjorn' else 1 + k // 4 for k, i in enumerate(LINE_IDS)}   # werewolves are lines 4-7 and 12
import bjorn_decor as BJ


def hexmix(a, b, t):
    p, q = rgb(a), rgb(b)
    return '#%02x%02x%02x' % tuple(round(p[i] + (q[i] - p[i]) * t) for i in range(3))


def shades(c, at=3):
    """Six-step ramp around one colour (placed at level at): darker steps cool toward violet-black,
    lighter steps warm toward cream, like the vanilla hue-shifted ramps."""
    out = []
    for lv in range(6):
        d = lv - at
        if d < 0:
            out.append(hexmix(c, '#0a0610', min(.92, -d * .28)))
        elif d > 0:
            out.append(hexmix(c, '#fff6e6', min(.85, d * .3)))
        else:
            out.append(c)
    return out


# 7x7 emblems shared by banners, glass, oaths and the Grimoire books
EMBLEM = {
    'vesper': ['#..#..#', '##.#.##', '#######', '##.#.##', '#######', '.......', '.#####.'],
    'strigoi': ['..#.#..', '#.###.#', '#######', '#######', '.#####.', '.#.#.#.', '...#...'],
    'lilin': ['.###...', '##.....', '#....#.', '#...###', '#...###', '##...#.', '.###...'],
    'draugr': ['.#####.', '#######', '#..#..#', '#######', '.##.##.', '.#####.', '.#.#.#.'],
    'frost': ['#.....#', '##...##', '#######', '#.###.#', '.#####.', '..###..', '...#...'],
    'moonhowl': ['..###..', '.#####.', '##.####', '#######', '####.##', '.#####.', '..###..'],
    'bloodmaw': ['#######', '.#####.', '.#...#.', '.#...#.', '.#...#.', '..#.#..', '.......'],
    'thornhide': ['#.#.#.#', '#.#.#.#', '.##.##.', '..#.#..', '..###..', '..###..', '...#...'],
    'dawn': ['#..#..#', '.#####.', '.#####.', '#######', '.#####.', '.#####.', '#..#..#'],
    'gunwarden': ['...#...', '.#####.', '.#.#.#.', '#######', '.#.#.#.', '.#####.', '...#...'],
    'arcanum': ['..###..', '.#...#.', '#..#..#', '#.###.#', '#..#..#', '.#...#.', '..###..'],
    'nightblade': ['...#...', '..###..', '#######', '..###..', '..###..', '..###..', '...#...'],
    'bjorn': list(BJ.KNOT7),
}

# (layout, accent) for each signature masonry
MASONRY = {
    'vesper': ('running', 'inlay'), 'strigoi': ('ashlar', 'moss'), 'lilin': ('slate', 'veins'),
    'draugr': ('rough', 'embers'), 'frost': ('running', 'rime'), 'moonhowl': ('ashlar', 'moonglint'),
    'bloodmaw': ('rough', 'bones'), 'thornhide': ('rough', 'vines'), 'dawn': ('ashlar', 'gilt'),
    'gunwarden': ('running', 'bands'), 'arcanum': ('slate', 'runes'), 'nightblade': ('slate', 'edge'),
    'bjorn': ('beam', 'rune'),
}


def bricks(line):
    """Signature masonry: stone in the bloodline's second colour, its dominant colour in the
    mortar, veins, moss or inlay."""
    if line == 'bjorn':
        return BJ.bricks()
    pal = PALETTE[line]
    stone = shades(hexmix(pal['second'], '#6a6470', .18) if rgb(pal['second'])[0] < 60 else pal['second'], 3)
    dom, acc = shades(pal['dominant']), shades(pal['accent'])
    layout, accent = MASONRY[line]
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            if layout == 'running':        # 8x4 bricks, half-offset courses
                lx, ly = (x + (4 if (y // 4) % 2 else 0)) % 8, y % 4
                joint_r, joint_b, top, left = lx == 7, ly == 3, ly == 0, lx == 0
            elif layout == 'ashlar':       # 8x8 blocks, offset rows, chiselled faces
                lx, ly = (x + (4 if (y // 8) % 2 else 0)) % 8, y % 8
                joint_r, joint_b, top, left = lx == 7, ly == 7, ly == 0, lx == 0
            elif layout == 'slate':        # 16x4 long slabs with staggered short joints
                lx, ly = (x + (5 if (y // 4) % 2 else 11)) % 16, y % 4
                joint_r, joint_b, top, left = lx == 15, ly == 3, ly == 0, lx == 0
            else:                          # rough: irregular stones
                cells = [(0, 0, 6, 5), (6, 0, 10, 4), (10, 0, 16, 6), (0, 5, 4, 11), (4, 5, 10, 10),
                         (10, 6, 16, 11), (0, 11, 7, 16), (7, 10, 12, 16), (12, 11, 16, 16)]
                for x0, y0, x1, y1 in cells:
                    if x0 <= x < x1 and y0 <= y < y1:
                        break
                joint_r, joint_b, top, left = x == x1 - 1, y == y1 - 1, y == y0, x == x0
                lx, ly = x - x0, y - y0
            if joint_r or joint_b:
                c = dom[1] if accent in ('inlay', 'veins', 'embers', 'runes', 'edge') else stone[1]
            elif top or left:
                c = stone[4]
            else:
                c = stone[3] if (lx + ly) % 7 else stone[2]
            im.putpixel((x, y), rgb(c))
    rng = random.Random(line)
    if accent == 'inlay':      # crimson diamond inlays on every other brick
        for cx, cy in [(3, 1), (11, 5), (3, 9), (11, 13)]:
            for dx, dy, lv in [(0, 0, 4), (1, 0, 3), (0, 1, 2), (-1, 0, 3)]:
                px(im, cx + dx, cy + dy, dom[lv])
    elif accent == 'moss':
        for x in range(16):
            for y0 in (0, 8):
                n = [2, 1, 1, 0, 1, 2, 2, 1][(x + y0 // 8 * 3) % 8]
                for y in range(y0, y0 + n):
                    px(im, x, y, dom[4] if y == y0 else dom[2])
    elif accent == 'veins':
        for pts in [[(0, 2), (3, 5), (6, 6), (9, 9), (12, 10), (15, 13)], [(4, 0), (6, 2), (10, 3), (13, 1)]]:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                for i in range(6):
                    t = i / 5
                    px(im, round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), dom[4] if i % 2 else dom[3])
    elif accent == 'embers':
        for x, y in [(5, 4), (9, 9), (6, 10), (14, 5), (2, 14), (10, 15)]:
            px(im, x, y, dom[5])
    elif accent == 'rime':
        for y in range(0, 16, 4):
            for x in range(16):
                if (x + y) % 5 < 3:
                    px(im, x, y, acc[4] if x % 2 else acc[3])
    elif accent == 'moonglint':
        for cx, cy in [(3, 3), (11, 11)]:
            px(im, cx, cy, dom[5])
            px(im, cx + 1, cy, dom[4])
            px(im, cx, cy + 1, dom[3])
    elif accent == 'bones':
        for pts in [[(2, 2), (3, 2), (4, 3)], [(12, 8), (13, 8), (12, 9)], [(5, 13), (6, 12)]]:
            for x, y in pts:
                px(im, x, y, acc[4])
        for x, y in [(7, 6), (8, 6), (8, 7), (13, 2), (2, 9)]:
            px(im, x, y, dom[2])
    elif accent == 'vines':
        for x in range(16):
            y = 7 + round(2 * math.sin(x * .8))
            px(im, x, y, dom[3])
            if x % 4 == 1:
                px(im, x, y - 1, dom[5])
                px(im, x + 1, y - 1, dom[4])
    elif accent == 'gilt':
        for x in range(16):
            for y in (7, 15):
                px(im, x, y, dom[3] if x % 8 != 7 else dom[1])
        for x in range(16):
            if x % 8 == 7:
                for y in range(16):
                    px(im, x, y, dom[3] if y % 8 != 7 else dom[5])
    elif accent == 'bands':
        for y in (5, 6):
            for x in range(16):
                px(im, x, y, dom[4] if y == 5 else dom[2])
            for x in (2, 7, 12):
                px(im, x, 5, acc[5])
    elif accent == 'runes':
        for cx, cy, g in [(4, 1, ['#.#', '.#.', '#.#']), (11, 9, ['###', '#..', '##.']), (2, 9, ['.#.', '###', '.#.'])]:
            for j, r in enumerate(g):
                for i, k in enumerate(r):
                    if k == '#':
                        px(im, cx + i, cy + j, dom[4])
    elif accent == 'edge':
        for x in range(16):
            px(im, x, 8, acc[3] if x % 5 else acc[4])
    return im


def glass_line(line):
    """Leaded glass: quarries in two tones of the dominant colour round an emblem medallion."""
    if line == 'bjorn':
        return BJ.glass()
    pal = PALETTE[line]
    dom, lit = shades(pal['dominant']), shades(pal['light'], 2)
    lead = '#1c1a20'
    em = EMBLEM[line]
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                im.putpixel((x, y), rgb(lead))
                continue
            d = max(abs(x - 7.5), abs(y - 7.5))
            ex, ey = x - 4, y - 4
            if 0 <= ex < 7 and 0 <= ey < 7:
                if em[ey][ex] == '#':
                    c, a = lit[4] if ex + ey < 7 else lit[3], 215
                else:
                    c, a = dom[1], 185
            elif d < 5:
                c, a = lead, 255
            elif (x + y) % 4 == 1 or (x - y) % 4 == 1:
                c, a = lead, 255
            else:
                c, a = (dom[3] if (x // 2 + y // 2) % 2 else dom[2]), 150
            im.putpixel((x, y), rgb(c)[:3] + (a,))
    return im


def lantern_glass(line):
    """Glowing lantern pane: the bloodline's light colour, a white-hot flame core in the middle."""
    if line == 'bjorn':
        return BJ.lantern_glass()
    lit = shades(PALETTE[line]['light'], 2)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            d = math.hypot((x - 7.5) * 1.3, (y - 9) * .8)
            lv = 5 if d < 1.6 else 4 if d < 3.4 else 3 if d < 5.5 else 2
            im.putpixel((x, y), rgb(lit[lv]))
    for x in range(16):
        px(im, x, 0, lit[1])
    return im


def banner_cloth(line):
    """Wall banner, cloth in the dominant colour with an accent border, the emblem and a forked
    hem. Drawn at x 3..12, y 0..14 (uv of the cloth plane)."""
    if line == 'bjorn':
        return BJ.banner()
    pal = PALETTE[line]
    dom, acc = shades(pal['dominant']), shades(pal['accent'])
    em = EMBLEM[line]
    im = Image.new('RGBA', (16, 16))
    for y in range(15):
        for x in range(3, 13):
            if y >= 12 and abs(x - 7.5) < (y - 11) * 1.6:
                continue                                   # swallowtail cut
            edge = x in (3, 12) or y == 0
            fold = (x - 3) % 3 == 0
            c = acc[3] if edge else dom[4] if fold and y < 12 else dom[3]
            if x == 12 or (y >= 11 and x > 7):
                c = acc[2] if edge else dom[2]
            im.putpixel((x, y), rgb(c))
    for j, r in enumerate(em):
        for i, k in enumerate(r):
            if k == '#':
                px(im, 4 + i, 3 + j, acc[5] if i + j < 6 else acc[4])
                if j + 1 < 7 and em[j + 1][i] == '.':
                    px(im, 4 + i, 4 + j, dom[1])
    return im


LANTERN_STYLE = {
    # frame ramp, cap style
    'vesper': ('iron', 'spire'), 'strigoi': ('ash', 'wings'), 'lilin': ('violet', 'crescent'),
    'draugr': ('blackiron', 'spikes'), 'frost': ('steel', 'crystal'), 'moonhowl': ('silver', 'ring'),
    'bloodmaw': ('bone', 'tusks'), 'thornhide': ('bark', 'leaves'), 'dawn': ('gold', 'rays'),
    'gunwarden': ('brass', 'bands'), 'arcanum': ('teal', 'orbit'), 'nightblade': ('sable', 'hood'),
    'bjorn': ('bronze', 'longhouse'),
}


def lantern(line):
    frame, style = LANTERN_STYLE[line]
    el = [E((5, 0, 5), (11, 1, 11), 'frame'),
          dict(E((6, 1, 6), (10, 7, 10), 'glass', 'nsewu', shade=False), light_emission=15)]
    for x in (5, 10):
        for z in (5, 10):
            el.append(E((x, 1, z), (x + 1, 7, z + 1), 'frame', 'nsew'))
    el.append(E((5, 7, 5), (11, 8, 11), 'frame'))
    if style == 'spire':
        el += [E((6, 8, 6), (10, 9, 10), 'frame'), E((7, 9, 7), (9, 10, 9), 'frame', 'nsewu'),
               E((7.5, 10, 7.5), (8.5, 12, 8.5), 'trim', 'nsewu')]
    elif style == 'wings':
        el += [E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'), E((3.5, 6, 7.5), (5, 9, 8.5), 'frame', 'nsewu'),
               E((11, 6, 7.5), (12.5, 9, 8.5), 'frame', 'nsewu'), E((7.5, 9, 7.5), (8.5, 10.5, 8.5), 'frame', 'nsewu')]
    elif style == 'crescent':
        el += [E((7, 8, 7), (9, 9, 9), 'frame'), E((7.5, 9, 7.5), (8.5, 11, 8.5), 'frame', 'nsew'),
               E((8.5, 10.5, 7.5), (10, 11.5, 8.5), 'trim', 'nsewud'), E((6, 10.5, 7.5), (7.5, 11.5, 8.5), 'trim', 'nsewud')]
    elif style == 'spikes':
        for x in (5, 10):
            for z in (5, 10):
                el.append(E((x, 8, z), (x + 1, 10, z + 1), 'trim', 'nsewu'))
        el.append(E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'))
    elif style == 'crystal':
        el += [E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'),
               dict(E((7, 9, 7), (9, 11.5, 9), 'glass', 'nsewu', shade=False), light_emission=15)]
    elif style == 'ring':
        el += [E((7.5, 8, 7.5), (8.5, 9, 8.5), 'frame', 'nsew'), E((6, 9, 7.5), (10, 10, 8.5), 'trim', 'nsewud'),
               E((6, 11, 7.5), (10, 12, 8.5), 'trim', 'nsewud'), E((5.5, 10, 7.5), (6.5, 11, 8.5), 'trim', 'nsew'),
               E((9.5, 10, 7.5), (10.5, 11, 8.5), 'trim', 'nsew')]
    elif style == 'tusks':
        for x, dx in ((4.5, -1), (11.5, 1)):
            for z in (5.5, 10.5):
                el.append(E((min(x, x + dx * .0), 5, z - .5), (max(x, x) + 1, 9, z + .5), 'trim', 'nsewu'))
        el.append(E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'))
    elif style == 'leaves':
        el += [E((6.5, 8, 6.5), (9.5, 9.5, 9.5), 'frame'), E((5, 8, 7.5), (11, 8.5, 8.5), 'trim', 'nsewud'),
               E((7.5, 8, 5), (8.5, 8.5, 11), 'trim', 'nsewud')]
    elif style == 'rays':
        el += [E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'), E((7.5, 9, 7.5), (8.5, 11, 8.5), 'frame', 'nsewu'),
               E((6, 9, 7.75), (10, 9.5, 8.25), 'frame', 'nsewu'), E((7.75, 9, 6), (8.25, 9.5, 10), 'frame', 'nsewu')]
    elif style == 'bands':
        el += [E((5.5, 3.5, 5.5), (10.5, 4.5, 10.5), 'frame', 'nsew'), E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'),
               E((7.5, 9, 6.5), (8.5, 11, 7.5), 'trim', 'nsew'), E((7.5, 9, 8.5), (8.5, 11, 9.5), 'trim', 'nsew'),
               E((7.5, 10.5, 7.5), (8.5, 11, 8.5), 'trim', 'u')]
    elif style == 'orbit':
        el += [E((4, 4, 4), (12, 4.5, 4.5), 'trim', 'nsewud'), E((4, 4, 11.5), (12, 4.5, 12), 'trim', 'nsewud'),
               E((4, 4, 4.5), (4.5, 4.5, 11.5), 'trim', 'nsewud'), E((11.5, 4, 4.5), (12, 4.5, 11.5), 'trim', 'nsewud'),
               E((6.5, 8, 6.5), (9.5, 9, 9.5), 'frame'),
               dict(E((7.25, 9.5, 7.25), (8.75, 11, 8.75), 'glass', 'nsewud', shade=False), light_emission=15)]
    elif style == 'hood':
        el += [E((5, 8, 5.5), (11, 9, 11), 'frame'), E((5.5, 9, 7), (10.5, 10, 11), 'frame'),
               E((6.5, 10, 8.5), (9.5, 10.5, 11), 'frame', 'nsewu')]
    elif style == 'longhouse':       # Bjornheim: a carved oak roof in three steps, bronze cap and up-turned gable horns
        el += BJ.lantern_roof(E)
    return dict(frame='decor_' + frame, trim='decor_' + ('oak' if style == 'longhouse' else 'gold' if frame not in ('gold', 'brass') else 'iron'),
                glass=line + '_lantern_glass'), el


def banner(line):
    el = [E((2, 15, 14), (14, 16, 15), 'rod'), E((1.5, 14.5, 13.75), (2.5, 16.25, 15.25), 'trim'),
          E((13.5, 14.5, 13.75), (14.5, 16.25, 15.25), 'trim'),
          E((3, 0, 15), (13, 15, 15), dict(n='cloth', s='cloth'), 'ns', uv=dict(n=[3, 0, 13, 15], s=[13, 0, 3, 15])),
          E((7, 15, 15), (9, 16, 16), 'rod', 'nsewu')]
    if line == 'bjorn':
        return dict(cloth=line + '_banner', rod='decor_oak', trim='decor_bronze'), el
    return dict(cloth=line + '_banner', rod='decor_iron', trim='decor_' + ('gold' if LINE_CLAN[line] != 2 else 'bone')), el


for _l in LINE_IDS:
    TEXTURES[_l + '_bricks'] = (lambda l: lambda: bricks(l))(_l)
    TEXTURES[_l + '_lantern_glass'] = (lambda l: lambda: lantern_glass(l))(_l)
    TEXTURES[_l + '_banner'] = (lambda l: lambda: banner_cloth(l))(_l)
    if _l not in ('vesper', 'frost', 'dawn'):
        TEXTURES[_l + '_stained_glass'] = (lambda l: lambda: glass_line(l))(_l)
        TEXTURES[_l + '_stained_glass_pane_top'] = (lambda: BJ.pane_edge()) if _l == 'bjorn' else (lambda: tex_pane_top(LEAD))
    PROPS[_l + '_lantern'] = (lambda l: lambda: lantern(l))(_l)
    PROPS[_l + '_banner'] = (lambda l: lambda: banner(l))(_l)
TEXTURES.update({'decor_ash': lambda: metal(RAMPS['ash']), 'decor_violet': lambda: metal(RAMPS['violet']),
                 'decor_blackiron': lambda: metal(RAMPS['blackiron'], 6), 'decor_steel': lambda: metal(RAMPS['steel']),
                 'decor_silver': lambda: metal(RAMPS['silver']), 'decor_bark': lambda: grain(RAMPS['bark'], 3),
                 'decor_teal': lambda: metal(RAMPS['teal']), 'decor_sable': lambda: metal(RAMPS['sable'], 6),
                 'decor_bronze': BJ.bronze})


# ------------------------------------------------------------------ pieces (mirrors Decor.java)
JAVA = (Path(__file__).resolve().parents[1] / 'src/main/java/br/noctis/Decor.java').read_text()
CUBES = ['vesper_tracery', 'oxblood_velvet', 'rimewood_planks', 'rimewood_log', 'fur_block', 'sun_tiles', 'gilded_trim']
GLASSES = list(LINE_IDS)
CUBES += [l + '_bricks' for l in LINE_IDS]
BASES = {'gloom_bricks': 'gloom_brick', 'frost_tiles': 'frost_tile', 'amber_masonry': 'amber_masonry',
         'rimewood_planks': 'rimewood', 'sun_tiles': 'sun_tile'}
CLAN = {}
for _id in CUBES:
    if _id.endswith('_bricks'):
        CLAN[_id] = LINE_CLAN[_id[:-7]]
        continue
    CLAN[_id] = 1 if _id in ('vesper_tracery', 'oxblood_velvet') else 2 if _id in ('rimewood_planks', 'rimewood_log', 'fur_block') else 3
SHAPED = {}   # stairs/slab/wall id -> (kind, base)
for _g in GLASSES:
    CLAN[_g + '_stained_glass'] = CLAN[_g + '_stained_glass_pane'] = LINE_CLAN[_g]
for _l in LINE_IDS:
    for kind in ('stairs', 'slab'):
        SHAPED[f'{_l}_brick_{kind}'] = (kind, _l + '_bricks')
        CLAN[f'{_l}_brick_{kind}'] = LINE_CLAN[_l]
    CLAN[_l + '_lantern'] = CLAN[_l + '_banner'] = LINE_CLAN[_l]
for _b, _stem in BASES.items():
    _c = 1 if _b.startswith('gloom') else 2 if _b.startswith(('frost', 'rime')) else 3
    for kind in ('stairs', 'slab', 'wall'):
        if kind == 'wall' and _b == 'rimewood_planks':
            continue
        SHAPED[f'{_stem}_{kind}'] = (kind, _b)
        CLAN[f'{_stem}_{kind}'] = _c
for _m in __import__('re').finditer(r'prop\("(\w+)", (\d)', JAVA):
    CLAN[_m.group(1)] = int(_m.group(2))
assert set(PROPS) == {k for k in CLAN if k in PROPS} and all(k in CLAN for k in PROPS), 'prop list out of sync with Decor.java'
for _id in CUBES:
    assert f'"{_id}"' in JAVA or _id.endswith('_bricks'), _id

GLASS_TEX = {'vesper': 'vesper_stained_glass', 'frost': 'frost_stained_glass', 'dawn': 'dawn_stained_glass'}
MINERAL = {1: 'noctis:bloodstone', 2: 'noctis:moonsteel', 3: 'noctis:sunstone'}

RECIPES = {
    # id: (ingredients, count)
    'vesper_tracery': (['noctis:gloom_bricks'] * 4 + ['noctis:bloodstone'], 4),
    'oxblood_velvet': (['red_wool', 'red_wool', 'black_dye', 'gold_nugget'], 2),
    'rimewood_log': (['spruce_log'] * 4 + ['noctis:moonsteel'], 4),
    'rimewood_planks': (['noctis:rimewood_log'], 4),
    'fur_block': (['leather', 'leather', 'gray_wool', 'gray_wool'], 2),
    'sun_tiles': (['quartz_block'] * 4 + ['noctis:sunstone'], 4),
    'gilded_trim': (['smooth_quartz'] * 4 + ['gold_ingot'], 4),
    'velvet_chair': (['noctis:oxblood_velvet', 'dark_oak_planks', 'dark_oak_planks', 'stick', 'stick', 'gold_nugget'], 1),
    'velvet_throne': (['noctis:oxblood_velvet', 'noctis:oxblood_velvet', 'dark_oak_planks', 'dark_oak_planks', 'dark_oak_planks',
                       'gold_ingot', 'gold_ingot', 'noctis:bloodstone'], 1),
    'gothic_candelabra': (['iron_ingot', 'iron_ingot', 'candle', 'candle', 'candle', 'noctis:bloodstone'], 1),
    'crimson_chandelier': (['iron_chain', 'gold_ingot', 'gold_ingot', 'candle', 'candle', 'candle', 'candle',
                            'red_stained_glass_pane', 'noctis:bloodstone'], 1),
    'wine_rack': (['dark_oak_planks'] * 4 + ['glass_bottle', 'glass_bottle', 'sweet_berries', 'sweet_berries'], 1),
    'bat_gargoyle': (['noctis:gloom_bricks'] * 3 + ['phantom_membrane', 'noctis:bloodstone'], 1),
    'vanity_mirror': (['dark_oak_planks'] * 3 + ['glass', 'iron_ingot', 'gold_ingot'], 1),
    'dining_table': (['dark_oak_planks'] * 3 + ['stick'] * 4 + ['red_carpet'], 1),
    'fur_rug': (['noctis:fur_block', 'noctis:fur_block'], 3),
    'log_bench': (['noctis:rimewood_log'] * 3 + ['noctis:fur_block'], 2),
    'antler_chandelier': (['iron_chain', 'noctis:rimewood_planks', 'noctis:rimewood_planks', 'bone', 'bone', 'bone', 'bone',
                           'candle', 'candle'], 1),
    'bone_totem': (['bone_block', 'bone', 'bone', 'noctis:rimewood_log', 'noctis:moonsteel'], 1),
    'wolf_skull_trophy': (['bone', 'bone', 'bone', 'noctis:rimewood_planks', 'noctis:rimewood_planks'], 1),
    'hide_drum': (['leather', 'leather', 'noctis:rimewood_log', 'string', 'string'], 1),
    'hunting_spoils': (['leather'] * 3 + ['stick'] * 4 + ['flint', 'noctis:moonsteel'], 1),
    'iron_crucifix': (['iron_ingot'] * 3 + ['gold_ingot', 'smooth_quartz', 'noctis:sunstone'], 1),
    'wall_crucifix': (['iron_ingot', 'iron_ingot', 'gold_nugget', 'gold_nugget', 'noctis:sunstone'], 1),
    'chapel_pew': (['oak_planks'] * 3 + ['oak_slab', 'oak_slab', 'red_carpet'], 1),
    'holy_water_font': (['smooth_quartz'] * 3 + ['water_bucket', 'gold_ingot', 'noctis:sunstone'], 1),
    'brass_candlestick': (['copper_ingot', 'gold_nugget', 'candle'], 1),
    'weapon_rack': (['oak_planks'] * 3 + ['stick', 'stick', 'iron_ingot', 'iron_ingot', 'gold_nugget'], 1),
    'sun_lectern': (['lectern', 'gold_ingot', 'noctis:sunstone'], 1),
    'reliquary': (['gold_ingot'] * 4 + ['glass', 'bone', 'noctis:sunstone'], 1),
}
DYE = dict(vesper='red_dye', strigoi='green_dye', lilin='purple_dye', draugr='black_dye', frost='light_blue_dye',
           moonhowl='white_dye', bloodmaw='orange_dye', thornhide='lime_dye', dawn='yellow_dye', gunwarden='brown_dye',
           arcanum='cyan_dye', nightblade='blue_dye', bjorn='lapis_lazuli')   # woad pigment
REAGENT = dict(zip(LINE_IDS, ['wither_rose', 'rotten_flesh', 'amethyst_shard', 'iron_ingot', 'snowball', 'noctis:spirit_pearl', 'noctis:spirit_quartz',
                              'noctis:silverbloom', 'gold_ingot', 'copper_ingot', 'lapis_lazuli', 'ink_sac']), bjorn='honeycomb')
for _l in LINE_IDS:
    _m = MINERAL[LINE_CLAN[_l]]
    RECIPES[_l + '_bricks'] = (['stone_bricks'] * 8 + [DYE[_l]], 8)
    RECIPES[_l + '_lantern'] = (['lantern', REAGENT[_l], _m], 1)
    RECIPES[_l + '_banner'] = (['white_wool'] * 6 + ['stick', _m, DYE[_l]], 1)
for _g in GLASSES:
    _c = LINE_CLAN[_g]
    RECIPES[_g + '_stained_glass'] = ((['glass'] * 8 + [MINERAL[_c]]) if _g in ('vesper', 'frost', 'dawn')
                                      else (['glass'] * 7 + [MINERAL[_c], DYE[_g]]), 8)
    RECIPES[_g + '_stained_glass_pane'] = (['noctis:' + _g + '_stained_glass'] * 6, 16)
for _id, (_kind, _b) in SHAPED.items():
    RECIPES[_id] = ((['noctis:' + _b] * {'stairs': 6, 'slab': 3, 'wall': 5}[_kind]), {'stairs': 4, 'slab': 6, 'wall': 6}[_kind])

PICKAXE = {'vesper_tracery', 'sun_tiles', 'gilded_trim', 'gothic_candelabra', 'crimson_chandelier', 'bat_gargoyle',
           'bone_totem', 'iron_crucifix', 'wall_crucifix', 'holy_water_font', 'brass_candlestick', 'reliquary'}
AXE = {'rimewood_planks', 'rimewood_log', 'velvet_chair', 'velvet_throne', 'wine_rack', 'vanity_mirror', 'dining_table',
       'log_bench', 'antler_chandelier', 'wolf_skull_trophy', 'hide_drum', 'hunting_spoils', 'chapel_pew', 'weapon_rack',
       'sun_lectern'}
for _id, (_kind, _b) in SHAPED.items():
    (AXE if _b == 'rimewood_planks' else PICKAXE).add(_id)
for _l in LINE_IDS:
    PICKAXE.update({_l + '_bricks', _l + '_lantern'})
assert 'reagent' or True


def all_ids():
    return CUBES + [g + s for g in [x + '_stained_glass' for x in GLASSES] for s in ('', '_pane')] + list(SHAPED) + list(PROPS)


def title(id):
    if id.startswith('bjorn_'):
        id = 'bjornheim_' + id[6:]
    return ' '.join(w.capitalize() for w in id.split('_'))


def block_model(id, value):
    put(A / 'models/block' / (id + '.json'), value)


def simple(id, model):
    put(A / 'blockstates' / (id + '.json'), dict(variants={'': dict(model=no('block/' + model))}))


def item_model(id, model):
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:model', model=no(model))))


PANE = {   # vanilla template_glass_pane_* elements, re-emitted with light_emission
    'noside': [{'from': [7, 0, 7], 'to': [9, 16, 9], 'faces': {'north': {'uv': [9, 0, 7, 16], 'texture': '#pane'}}}],
    'noside_alt': [{'from': [7, 0, 7], 'to': [9, 16, 9], 'faces': {'east': {'uv': [7, 0, 9, 16], 'texture': '#pane'}}}],
    'post': [{'from': [7, 0, 7], 'to': [9, 16, 9], 'faces': {'down': {'uv': [7, 7, 9, 9], 'texture': '#edge'},
                                                            'up': {'uv': [7, 7, 9, 9], 'texture': '#edge'}}}],
    'side': [{'from': [7, 0, 0], 'to': [9, 16, 7], 'faces': {
        'down': {'uv': [7, 0, 9, 7], 'texture': '#edge'}, 'up': {'uv': [7, 0, 9, 7], 'texture': '#edge'},
        'north': {'uv': [7, 0, 9, 16], 'texture': '#edge', 'cullface': 'north'},
        'west': {'uv': [16, 0, 9, 16], 'texture': '#pane'}, 'east': {'uv': [9, 0, 16, 16], 'texture': '#pane'}}}],
    'side_alt': [{'from': [7, 0, 9], 'to': [9, 16, 16], 'faces': {
        'down': {'uv': [7, 0, 9, 7], 'texture': '#edge'}, 'up': {'uv': [7, 0, 9, 7], 'texture': '#edge'},
        'south': {'uv': [7, 0, 9, 16], 'texture': '#edge', 'cullface': 'south'},
        'west': {'uv': [7, 0, 0, 16], 'texture': '#pane'}, 'east': {'uv': [0, 0, 7, 16], 'texture': '#pane'}}}],
}


def stairs_state(id):
    v = {}
    for facing, base in [('east', 0), ('north', 270), ('south', 90), ('west', 180)]:
        for half in ('bottom', 'top'):
            for shape in ('inner_left', 'inner_right', 'outer_left', 'outer_right', 'straight'):
                m = id + ('_inner' if 'inner' in shape else '_outer' if 'outer' in shape else '')
                y = base
                if half == 'bottom' and shape.endswith('left'):
                    y -= 90
                if half == 'top' and shape.endswith('right'):
                    y += 90
                y %= 360
                d = dict(model=no('block/' + m))
                if half == 'top':
                    d['x'] = 180
                if y:
                    d['y'] = y
                if half == 'top' or y:
                    d['uvlock'] = True
                v[f'facing={facing},half={half},shape={shape}'] = d
    return dict(variants=v)


def wall_state(id):
    mp = [dict(apply=dict(model=no(f'block/{id}_post')), when=dict(up='true'))]
    for tall in ('low', 'tall'):
        for side, y in [('north', 0), ('east', 90), ('south', 180), ('west', 270)]:
            a = dict(model=no(f'block/{id}_side' + ('_tall' if tall == 'tall' else '')), uvlock=True)
            if y:
                a['y'] = y
            mp.append(dict(apply=a, when={side: tall}))
    return dict(multipart=mp)


def pane_state(id):
    m = lambda s: no(f'block/{id}_{s}')
    return dict(multipart=[
        dict(apply=dict(model=m('post'))),
        dict(apply=dict(model=m('side')), when=dict(north='true')),
        dict(apply=dict(model=m('side'), y=90), when=dict(east='true')),
        dict(apply=dict(model=m('side_alt')), when=dict(south='true')),
        dict(apply=dict(model=m('side_alt'), y=90), when=dict(west='true')),
        dict(apply=dict(model=m('noside')), when=dict(north='false')),
        dict(apply=dict(model=m('noside_alt')), when=dict(east='false')),
        dict(apply=dict(model=m('noside_alt'), y=90), when=dict(south='false')),
        dict(apply=dict(model=m('noside'), y=270), when=dict(west='false'))])


def loot(id, slab=False):
    entry = dict(type='minecraft:item', name=no(id))
    if slab:
        entry['functions'] = [dict(function='minecraft:set_count', add=False, count=2.0, conditions=[dict(
            condition='minecraft:block_state_property', block=no(id), properties=dict(type='double'))]),
            dict(function='minecraft:explosion_decay')]
        pool = dict(rolls=1.0, bonus_rolls=0.0, entries=[entry])
    else:
        pool = dict(rolls=1.0, bonus_rolls=0.0, entries=[entry], conditions=[dict(condition='minecraft:survives_explosion')])
    put(D / 'loot_table/blocks' / (id + '.json'), dict(type='minecraft:block', pools=[pool], random_sequence=no('blocks/' + id)))


def recipe(id, ingredients, count):
    cat = 'building' if id in CUBES or id in SHAPED or 'glass' in id else 'decorations'
    put(D / 'recipe' / (id + '.json'), dict(
        type='minecraft:crafting_shapeless', category=cat,
        ingredients=[x if ':' in x else 'minecraft:' + x for x in ingredients],
        result=dict(id=no(id), count=count)))


def tag(path, ids):
    p = MC / (path + '.json')
    v = json.loads(p.read_text()) if p.exists() else dict(replace=False, values=[])
    v['values'] = list(dict.fromkeys(v['values'] + [no(i) for i in ids]))
    put(p, v)


def vanilla_items():
    """Ids of every vanilla item, to catch typos in recipes."""
    import zipfile
    jar = Path(__file__).resolve().parents[1] / 'build/moddev/artifacts/minecraft-patched-26.1.2.130-merged.jar'
    if not jar.exists():
        return None
    with zipfile.ZipFile(jar) as z:
        return {n.rsplit('/', 1)[1][:-5] for n in z.namelist() if n.startswith('assets/minecraft/items/') and n.endswith('.json')}


def specular(im, emit, smooth=200, f0=10):
    """labPBR _s map: red smoothness, green F0 (10 dielectric, 230+ metal), alpha emission
    (0 none, 1..254 strength). emit(pixel) returns the emission for one albedo pixel."""
    out = Image.new('RGBA', im.size)
    for y in range(im.height):
        for x in range(im.width):
            c = im.getpixel((x, y))
            out.putpixel((x, y), (smooth if c[3] else 0, f0, 0, max(0, min(254, emit(c))) if c[3] else 0))
    return out


def glow(lo, hi):
    """Emission that grows with the pixel's brightness, from lo to hi."""
    return lambda c: round(lo + (hi - lo) * (max(c[:3]) / 255))


def spec_for(name):
    if name.endswith('_stained_glass'):
        return dict(emit=lambda c: 0 if c[3] == 255 and max(c[:3]) < 70 else glow(90, 200)(c), smooth=235)
    if name.endswith('_lantern_glass'):
        return dict(emit=glow(120, 254), smooth=220)
    if name == 'decor_flame':
        return dict(emit=lambda c: 254, smooth=0)
    if name == 'decor_wax':
        return dict(emit=lambda c: 12, smooth=120)
    if name in ('decor_crimson_glass', 'decor_water'):
        return dict(emit=glow(40, 160), smooth=240)
    if name in ('decor_gold', 'decor_brass', 'decor_silver'):
        return dict(emit=lambda c: 0, smooth=190, f0=235)
    return None


def write():
    for name, f in TEXTURES.items():
        im = f()
        save('block', name, im)
        sp = spec_for(name)
        if sp:
            sp = dict(sp)
            specular(im, sp.pop('emit'), **sp).save(TEX / 'block' / (name + '_s.png'))
    known = vanilla_items()
    lang = {}
    for id in all_ids():
        lang['block.noctis.' + id] = title(id)
        if id in CUBES:
            if id == 'rimewood_log':
                block_model(id, dict(parent='minecraft:block/cube_column', textures=dict(
                    end=no('block/rimewood_log_top'), side=no('block/rimewood_log'))))
            else:
                block_model(id, dict(parent='minecraft:block/cube_all', textures=dict(all=no('block/' + id))))
            simple(id, id)
            item_model(id, 'block/' + id)
            loot(id)
        elif id.endswith('_stained_glass'):
            block_model(id, dict(parent='minecraft:block/block', render_type='minecraft:translucent',
                                 textures=dict(all=no('block/' + id), particle=no('block/' + id)), elements=[dict(
                                     {'from': [0, 0, 0], 'to': [16, 16, 16]}, light_emission=15, faces={
                                         f: dict(texture='#all', cullface=f) for f in ('down', 'up', 'north', 'south', 'west', 'east')})]))
            simple(id, id)
            item_model(id, 'block/' + id)
            loot(id)
        elif id.endswith('_pane'):
            glass = id[:-5]
            for part in ('post', 'side', 'side_alt', 'noside', 'noside_alt'):
                t = dict(pane=no('block/' + glass))
                if part in ('post', 'side', 'side_alt'):
                    t['edge'] = no(f'block/{glass}_pane_top')
                t['particle'] = no('block/' + glass)
                block_model(f'{id}_{part}', dict(ambientocclusion=False, render_type='minecraft:translucent', textures=t,
                                                 elements=[dict(e, light_emission=15) for e in PANE[part]]))
            put(A / 'blockstates' / (id + '.json'), pane_state(id))
            put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/' + glass))))
            item_model(id, 'item/' + id)
            loot(id)
        elif id in SHAPED:
            kind, base = SHAPED[id]
            t = no('block/' + base)
            if kind == 'stairs':
                for suffix, parent in [('', 'stairs'), ('_inner', 'inner_stairs'), ('_outer', 'outer_stairs')]:
                    block_model(id + suffix, dict(parent='minecraft:block/' + parent, textures=dict(bottom=t, side=t, top=t)))
                put(A / 'blockstates' / (id + '.json'), stairs_state(id))
                item_model(id, 'block/' + id)
                loot(id)
            elif kind == 'slab':
                block_model(id, dict(parent='minecraft:block/slab', textures=dict(bottom=t, side=t, top=t)))
                block_model(id + '_top', dict(parent='minecraft:block/slab_top', textures=dict(bottom=t, side=t, top=t)))
                put(A / 'blockstates' / (id + '.json'), dict(variants={
                    'type=bottom': dict(model=no('block/' + id)), 'type=double': dict(model=no('block/' + base)),
                    'type=top': dict(model=no('block/' + id + '_top'))}))
                item_model(id, 'block/' + id)
                loot(id, slab=True)
            else:
                for suffix, parent in [('_post', 'template_wall_post'), ('_side', 'template_wall_side'),
                                       ('_side_tall', 'template_wall_side_tall'), ('_inventory', 'wall_inventory')]:
                    block_model(id + suffix, dict(parent='minecraft:block/' + parent, textures=dict(wall=t)))
                put(A / 'blockstates' / (id + '.json'), wall_state(id))
                item_model(id, 'block/' + id + '_inventory')
                loot(id)
        else:
            textures, elements = PROPS[id]()
            t = {k: no('block/' + v) for k, v in textures.items()}
            t['particle'] = t[next(iter(textures))]
            block_model(id, dict(parent='minecraft:block/block', render_type='minecraft:cutout', textures=t, elements=elements))
            put(A / 'blockstates' / (id + '.json'), dict(variants={
                f'facing={f}': (dict(model=no('block/' + id), y=y) if y else dict(model=no('block/' + id)))
                for f, y in [('north', 0), ('east', 90), ('south', 180), ('west', 270)]}))
            if id == 'fur_rug':
                put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/fur_rug'))))
                item_model(id, 'item/' + id)
            else:
                item_model(id, 'block/' + id)
            loot(id)
        ings, count = RECIPES[id]
        if known:
            for k in ings:
                assert ':' in k or k in known, (id, k)
        recipe(id, ings, count)
    tag('mineable/pickaxe', sorted(PICKAXE))
    tag('mineable/axe', sorted(AXE))
    tag('stairs', [i for i, (k, _) in SHAPED.items() if k == 'stairs'])
    tag('slabs', [i for i, (k, _) in SHAPED.items() if k == 'slab'])
    tag('walls', [i for i, (k, _) in SHAPED.items() if k == 'wall'])
    tag('impermeable', [g + '_stained_glass' for g in GLASSES])
    for l in ('en_us', 'pt_br'):
        p = A / 'lang' / (l + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        d.update(lang)
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf8')


# ------------------------------------------------------------------ review renderer
# A tiny orthographic ray caster for block models, used only for the review sheets: loads a model
# with its parents (from these resources or the vanilla jar) and renders it as the inventory shows
# a block, from above the north-west corner, with vanilla face shading, element rotations, cutout
# and translucency.
import zipfile
R3_ROOT = Path(__file__).resolve().parents[1]
R3_RES = R3_ROOT / 'src/main/resources/assets'
JAR = R3_ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.2.130-merged.jar'
_jar = None
_tex = {}
FACE_SHADE = dict(up=1.0, down=.5, north=.8, south=.8, east=.6, west=.6)


def _read(ns, path):
    p = R3_RES / ns / path
    if p.exists():
        return p.read_bytes()
    global _jar
    if _jar is None:
        _jar = zipfile.ZipFile(JAR)
    return _jar.read(f'assets/{ns}/{path}')


def split(ref):
    ns, _, path = ref.partition(':') if ':' in ref else ('minecraft', '', ref)
    return ns, path


def texture(ref):
    if ref not in _tex:
        import io
        ns, path = split(ref)
        im = Image.open(io.BytesIO(_read(ns, f'textures/{path}.png'))).convert('RGBA')
        _tex[ref] = im.crop((0, 0, im.width, im.width))
    return _tex[ref]


def load_model(ref):
    """Resolved model: (elements, textures)."""
    ns, path = split(ref)
    m = json.loads(_read(ns, f'models/{path}.json'))
    textures = {}
    elements = None
    chain = [m]
    while 'parent' in chain[-1]:
        pn, pp = split(chain[-1]['parent'])
        chain.append(json.loads(_read(pn, f'models/{pp}.json')))
    for c in reversed(chain):
        for k, v in c.get('textures', {}).items():
            textures[k] = v['sprite'] if isinstance(v, dict) else v
        if 'elements' in c:
            elements = c['elements']
    return elements or [], textures


def resolve(textures, key):
    seen = 0
    while key.startswith('#') and seen < 10:
        key = textures.get(key[1:], 'minecraft:block/stone')
        seen += 1
    return key


def default_uv(face, f, t):
    x1, y1, z1 = f
    x2, y2, z2 = t
    return {'down': [x1, 16 - z2, x2, 16 - z1], 'up': [x1, z1, x2, z2],
            'north': [16 - x2, 16 - y2, 16 - x1, 16 - y1], 'south': [x1, 16 - y2, x2, 16 - y1],
            'west': [z1, 16 - y2, z2, 16 - y1], 'east': [16 - z2, 16 - y2, 16 - z1, 16 - y1]}[face]


def rot_axis(p, axis, ang, origin):
    if not ang:
        return p
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = (p[i] - origin[i] for i in range(3))
    if axis == 'x':
        y, z = y * c - z * s, y * s + z * c
    elif axis == 'y':
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    return (x + origin[0], y + origin[1], z + origin[2])


def rot_dir(d, axis, ang):
    return rot_axis(d, axis, ang, (0, 0, 0))


class Part:
    """One model placed with a blockstate x/y rotation."""

    def __init__(self, ref, x=0, y=0, offset=(0, 0, 0)):
        self.elements, self.textures = load_model(ref)
        self.x, self.y, self.offset = x, y, offset


def hits(part, o, d):
    """All front-facing face hits of a ray against a placed model: list of (t, rgba, shade)."""
    out = []
    o = tuple(o[i] - part.offset[i] for i in range(3))
    # undo the blockstate rotation: the model is rotated by x then y around the block centre
    c = (8, 8, 8)
    if part.y:
        o = rot_axis(o, 'y', math.radians(part.y), c)
        d = rot_dir(d, 'y', math.radians(part.y))
    if part.x:
        o = rot_axis(o, 'x', math.radians(part.x), c)
        d = rot_dir(d, 'x', math.radians(part.x))
    for e in part.elements:
        lo, ld = o, d
        r = e.get('rotation')
        if r and r.get('angle'):
            a = -math.radians(r['angle'])
            lo = rot_axis(lo, r['axis'], a, r['origin'])
            ld = rot_dir(ld, r['axis'], a)
        f, t = e['from'], e['to']
        tmin, tmax, face = -1e9, 1e9, None
        ok = True
        for i, (neg, pos) in enumerate([('west', 'east'), ('down', 'up'), ('north', 'south')]):
            if abs(ld[i]) < 1e-9:
                if not (f[i] - 1e-6 <= lo[i] <= t[i] + 1e-6):
                    ok = False
                    break
                continue
            t1, t2 = (f[i] - lo[i]) / ld[i], (t[i] - lo[i]) / ld[i]
            fa = neg if ld[i] > 0 else pos
            if t1 > t2:
                t1, t2 = t2, t1
            if t1 > tmin:
                tmin, face = t1, fa
            tmax = min(tmax, t2)
        if not ok or face is None or tmin > tmax + 1e-6:
            continue
        # flat elements: allow hitting both sides
        cand = [(tmin, face)]
        for i, (neg, pos) in enumerate([('west', 'east'), ('down', 'up'), ('north', 'south')]):
            if abs(f[i] - t[i]) < 1e-6 and abs(ld[i]) > 1e-9:
                fa = neg if ld[i] > 0 else pos
                tt = (f[i] - lo[i]) / ld[i]
                cand = [(tt, fa)]
        for tt, fa in cand:
            spec = e['faces'].get(fa)
            if not spec:
                continue
            p = [lo[i] + ld[i] * tt for i in range(3)]
            uv = spec.get('uv') or default_uv(fa, f, t)
            x1, y1, z1 = f
            x2, y2, z2 = t

            def frac(v, a, b):
                return 0 if b == a else (v - a) / (b - a)
            if fa == 'north':
                s, q = frac(p[0], x2, x1), frac(p[1], y2, y1)
            elif fa == 'south':
                s, q = frac(p[0], x1, x2), frac(p[1], y2, y1)
            elif fa == 'west':
                s, q = frac(p[2], z1, z2), frac(p[1], y2, y1)
            elif fa == 'east':
                s, q = frac(p[2], z2, z1), frac(p[1], y2, y1)
            elif fa == 'up':
                s, q = frac(p[0], x1, x2), frac(p[2], z1, z2)
            else:
                s, q = frac(p[0], x1, x2), frac(p[2], z2, z1)
            s, q = min(max(s, 0), .9999), min(max(q, 0), .9999)
            rr = spec.get('rotation', 0)
            for _ in range(rr // 90):
                s, q = q, 1 - s
            u = uv[0] + (uv[2] - uv[0]) * s
            v = uv[1] + (uv[3] - uv[1]) * q
            im = texture(resolve(part.textures, spec['texture']))
            k = im.width / 16
            px = im.getpixel((min(im.width - 1, max(0, int(u * k))), min(im.width - 1, max(0, int(v * k)))))
            if px[3] < 8:
                continue
            sh = FACE_SHADE[_world_face(fa, r, part)] if e.get('shade', True) else 1.0
            out.append((tt, px, sh))
    return out


def _world_face(fa, r, part):
    """Approximate world direction of a face after the blockstate y rotation, for shading."""
    order = ['north', 'east', 'south', 'west']
    if fa in order and part.y:
        fa = order[(order.index(fa) + part.y // 90) % 4]
    return fa


def render(parts, size=128, zoom=1.0, bg=None, light=(1.0, 1.0, 1.0)):
    """Render placed parts. Camera above the north-west corner looking south-east."""
    if isinstance(parts, Part):
        parts = [parts]
    el, az = math.radians(30), math.radians(45)
    d = (math.cos(el) * math.sin(az), -math.sin(el), math.cos(el) * math.cos(az))
    right = (-math.cos(az), 0, math.sin(az))
    up = (d[1] * right[2] - d[2] * right[1], d[2] * right[0] - d[0] * right[2], d[0] * right[1] - d[1] * right[0])
    up = tuple(-x for x in up) if up[1] < 0 else up
    centre = (8, 8, 8)
    scale = 28.0 / size / zoom
    im = Image.new('RGBA', (size, size), bg or (0, 0, 0, 0))
    for sy in range(size):
        for sx in range(size):
            a, b = (sx - size / 2 + .5) * scale, -(sy - size / 2 + .5) * scale
            o = tuple(centre[i] + a * right[i] + b * up[i] - d[i] * 60 for i in range(3))
            hs = []
            for p in parts:
                hs += hits(p, o, d)
            if not hs:
                continue
            hs.sort(key=lambda h: h[0])
            r = g = bl = 0.0
            al = 0.0
            for _, px, sh in hs:
                pa = px[3] / 255
                w = (1 - al) * pa
                r += px[0] * sh * w
                g += px[1] * sh * w
                bl += px[2] * sh * w
                al += w
                if al > .99:
                    break
            base = im.getpixel((sx, sy))
            ba = base[3] / 255
            fa = al + ba * (1 - al)
            if fa <= 0:
                continue
            col = [(c + base[i] * ba * (1 - al)) / fa for i, c in enumerate((r, g, bl))]
            im.putpixel((sx, sy), tuple(int(min(255, c)) for c in col) + (int(fa * 255),))
    return im


# ------------------------------------------------------------------ review
def preview(id, size=128):
    if id.endswith('_pane'):
        parts = [Part(no(f'block/{id}_post')), Part(no(f'block/{id}_side')), Part(no(f'block/{id}_side_alt'))]
    elif id in SHAPED and SHAPED[id][0] == 'wall':
        parts = [Part(no(f'block/{id}_post')), Part(no(f'block/{id}_side')), Part(no(f'block/{id}_side'), y=180)]
    elif id in SHAPED and SHAPED[id][0] == 'stairs':
        parts = [Part(no('block/' + id), y=180)]
    else:
        parts = [Part(no('block/' + id))]
    return render(parts, size=size)


def label(d, xy, text, fill=(230, 222, 205)):
    d.text(xy, text, fill=fill)


SET = ['_stained_glass', '_stained_glass_pane', '_bricks', '_brick_stairs', '_brick_slab', '_lantern', '_banner']


def in_set(id):
    return any(id == l + k for l in LINE_IDS for k in SET)


def gallery(path, size=112):
    cols = 9
    cell = size + 14
    groups = [(c, [i for i in all_ids() if CLAN[i] == c and not in_set(i)]) for c in (1, 2, 3)]
    names = {1: 'House Vesper', 2: 'Frostfang', 3: 'Dawn Order'}
    texnames = list(TEXTURES)
    tcols = 16
    tex_rows = (len(texnames) + tcols - 1) // tcols
    W = max(cols * cell, 110 + len(SET) * cell, tcols * 74) + 16
    h = sum(24 + ((len(ids) + cols - 1) // cols) * cell for _, ids in groups) + 24 + len(LINE_IDS) * cell + 24 + tex_rows * 80 + 8
    out = Image.new('RGBA', (W, h), (40, 36, 44, 255))
    d = ImageDraw.Draw(out)

    def tile(id, x0, y0):
        d.rectangle([x0, y0, x0 + size - 1, y0 + size - 1], fill=(139, 139, 139, 255))
        out.alpha_composite(preview(id, size), (x0, y0))
        label(d, (x0 + 2, y0 + size + 1), id[:20])
    y = 4
    for c, ids in groups:
        label(d, (10, y + 6), names[c] + f'  ({len(ids)} blocks)', (255, 210, 140))
        y += 24
        for i, id in enumerate(ids):
            tile(id, 8 + (i % cols) * cell, y + (i // cols) * cell)
        y += ((len(ids) + cols - 1) // cols) * cell
    label(d, (10, y + 6), 'Bloodline sets: glass, pane, bricks, stairs, slab, lantern, banner', (255, 210, 140))
    y += 24
    for r, l in enumerate(LINE_IDS):
        pal = PALETTE[l]
        d.rectangle([8, y + r * cell, 100, y + r * cell + size - 1], fill=rgb(pal['second']))
        d.rectangle([8, y + r * cell, 100, y + r * cell + 28], fill=rgb(pal['dominant']))
        for i, k in enumerate(('accent', 'light')):
            d.rectangle([8 + i * 46, y + r * cell + 30, 52 + i * 46, y + r * cell + 50], fill=rgb(pal[k]))
        label(d, (12, y + r * cell + 60), pal['name'], (240, 230, 210))
        for i, k in enumerate(SET):
            tile(l + k, 110 + i * cell, y + r * cell)
    y += len(LINE_IDS) * cell
    label(d, (10, y + 6), 'Textures (4x)', (255, 210, 140))
    y += 24
    for i, n in enumerate(texnames):
        x0, y0 = 8 + (i % tcols) * 74, y + (i // tcols) * 80
        im = Image.open(TEX / 'block' / (n + '.png')).convert('RGBA')
        im = im.crop((0, 0, 16, 16)).resize((64, 64), Image.NEAREST)
        d.rectangle([x0, y0, x0 + 63, y0 + 63], fill=(139, 139, 139, 255))
        out.alpha_composite(im, (x0, y0))
        label(d, (x0, y0 + 66), n[:12])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def main():
    write()
    if '--review' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--review') + 1])
        gallery(out)
    print(f'decor ok: {len(all_ids())} blocks')


if __name__ == '__main__':
    main()
