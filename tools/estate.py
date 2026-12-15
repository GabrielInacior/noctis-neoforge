"""Client and data resources for the Estate (household blocks), the Codex guide books, the Elder
Heart and the code-driven advancements.

Run from the project root: python tools/estate.py. Writes blockstates, models, item definitions,
block and item textures, the three Codex GUI pages, loot tables, tags, recipes, advancements and
translations. Every file it touches is either its own or merged (lang, tags, heart_bloom loot).
Uses Pillow only. With --review DIR it also writes contact sheets for visual checking.
"""
import json
import math
import random
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, RES, TEX, draw, mix, ramp, rgb, save, sheet, strip

A = RES / 'assets/noctis'
D = RES / 'data/noctis'
T = RES / 'data/minecraft/tags/block'


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2))


def no(x):
    return 'noctis:' + x


# ------------------------------------------------------------------ palettes
OXBLOOD = ['#1a0408', '#3a0a12', '#5c1220', '#7e1a2c', '#a8283c', '#d0505a']
DARKWOOD = ['#100a08', '#1f140f', '#2e1d15', '#40291d', '#563826', '#714b31']
BRASS = ['#2c1a08', '#563610', '#87591c', '#b6842a', '#e0b44a', '#fff0a6']
BASALT = ['#121116', '#1e1c23', '#2c2933', '#3c3844', '#524c5a', '#6e6878']
GRANITE = ['#151b24', '#242d39', '#36414f', '#4a5665', '#64717f', '#8a96a4']
THORN = ['#0a130c', '#14241a', '#1f3828', '#2c4e36', '#40684a', '#62885e']
ROSE = ['#1c0309', '#480a19', '#781428', '#a61e36', '#d23c4e', '#f48c8c']
FLESH = ['#120408', '#2c0812', '#4a0f1e', '#6e1a2c', '#94283c', '#bc4a56']
PAGE = ['#4a3622', '#8c7454', '#c2ab84', '#dccaa2', '#efe2c2', '#fff8e4']
STEEL = ['#0d1622', '#1c2c42', '#2c4664', '#3e6288', '#5a84aa', '#8eb2d0']
AMBERL = ['#2a1406', '#522a0c', '#7c4414', '#a8621c', '#cc8630', '#eab060']
WIRON = ['#0e0d10', '#1c1a20', '#2c2930', '#3e3a44', '#58525e', '#7a7482']
BLACK = ['#0a0608', '#160e12', '#22161c', '#302028', '#432c36', '#5c3c48']


def px(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), rgb(c) if isinstance(c, str) else c)


def noise(w, h, tone, rng, spread=(-1, 0, 0, 0, 1), light=True):
    """Stone or wood fill: a base level per pixel jittered, a touch lighter to the top left."""
    im = Image.new('RGBA', (w, h))
    for y in range(h):
        for x in range(w):
            lv = 3 + rng.choice(spread)
            if light and x + y < 6 and rng.random() < .4:
                lv += 1
            im.putpixel((x, y), rgb(tone[max(0, min(5, lv))]))
    return im


# ------------------------------------------------------------------ blood basin
def basin_textures():
    rng = random.Random(11)
    st = BASALT
    side = noise(16, 16, st, rng)
    # stone courses with mortar, iron band and plinth
    for x in range(16):
        px(side, x, 0, st[5] if x < 15 else st[4])
        px(side, x, 1, st[4] if x else st[5])
        px(side, x, 2, st[1])
        px(side, x, 7, st[1])
        px(side, x, 11, st[0])
        px(side, x, 12, st[5] if x < 15 else st[4])
        px(side, x, 13, st[4])
        px(side, x, 15, st[1])
    for x, y0 in [(5, 3), (11, 3), (2, 8), (8, 8), (14, 8)]:
        for y in range(y0, y0 + 4):
            px(side, x, y, st[1])
            px(side, x + 1, y, st[4] if y < y0 + 3 else st[3])
    for x in range(16):
        if x % 4 == 1:
            px(side, x, 14, st[2])
    # iron band with rivets across the middle course
    for x in range(16):
        px(side, x, 9, RAMPS['iron'][2] if x % 5 else RAMPS['iron'][4])
        px(side, x, 10, RAMPS['iron'][1])
    # blood spilled over the rim
    for x, n in [(3, 3), (4, 5), (9, 2), (12, 4), (13, 2)]:
        for y in range(1, 1 + n):
            px(side, x, y, OXBLOOD[3] if y < n else OXBLOOD[2])
        px(side, x, 1, OXBLOOD[4])
    top = Image.new('RGBA', (16, 16), rgb(BASALT[1]))
    for y in range(16):
        for x in range(16):
            ring = min(x, y, 15 - x, 15 - y)
            if ring == 0:
                c = st[5] if (x == 0 or y == 0) and x < 15 and y < 15 else st[3]
            elif ring == 1:
                c = st[4] if (x == 1 or y == 1) and x < 14 and y < 14 else st[2]
                if (x == 14 or y == 14) and 1 <= x <= 14 and 1 <= y <= 14:
                    c = st[1]
            else:
                c = st[1]
            px(top, x, y, c)
    for x, y in [(4, 0), (4, 1), (12, 15), (15, 6), (0, 10)]:
        px(top, x, y, st[2])
    for x, y in [(3, 1), (12, 14)]:
        px(top, x, y, OXBLOOD[3])
    inner = noise(16, 16, [BASALT[0], BASALT[0], BASALT[1], BASALT[1], BASALT[2], BASALT[3]], rng, light=False)
    for x in range(16):
        if x % 5 == 2:
            for y in range(8, 16):
                if rng.random() < .7:
                    px(inner, x, y, OXBLOOD[1])
    bottom = noise(16, 16, BASALT, random.Random(3), light=False)
    frames = []
    for f in range(4):
        im = Image.new('RGBA', (16, 16))
        a = f * math.pi / 2
        for y in range(16):
            for x in range(16):
                v = math.sin(x * .7 + y * .35 + a) + math.sin(y * .8 - x * .25 - a) * .8
                lv = 2 if v < -.6 else 3 if v < .9 else 4
                if v > 1.55:
                    lv = 5
                im.putpixel((x, y), rgb(OXBLOOD[lv]))
        frames.append(im)
    for name, im in [('blood_basin_side', side), ('blood_basin_top', top), ('blood_basin_inner', inner),
                     ('blood_basin_bottom', bottom)]:
        save('block', name, im)
    save('block', 'blood_basin_blood', strip(frames), frametime=10)
    return [side, top, inner, frames[0]]


def basin_model(level):
    t = dict(particle=no('block/blood_basin_side'), side=no('block/blood_basin_side'), top=no('block/blood_basin_top'),
             inside=no('block/blood_basin_inner'), bottom=no('block/blood_basin_bottom'))

    def f(tex, cull=None, **k):
        d = dict(texture='#' + tex)
        if cull:
            d['cullface'] = cull
        d.update(k)
        return d
    el = [
        dict(**{'from': [0, 0, 0], 'to': [16, 4, 16]}, faces=dict(
            north=f('side', 'north'), south=f('side', 'south'), west=f('side', 'west'), east=f('side', 'east'),
            down=f('bottom', 'down'), up=f('inside'))),
        dict(**{'from': [0, 4, 0], 'to': [2, 16, 16]}, faces=dict(
            north=f('side', 'north'), south=f('side', 'south'), west=f('side', 'west'), east=f('inside'), up=f('top', 'up'))),
        dict(**{'from': [14, 4, 0], 'to': [16, 16, 16]}, faces=dict(
            north=f('side', 'north'), south=f('side', 'south'), east=f('side', 'east'), west=f('inside'), up=f('top', 'up'))),
        dict(**{'from': [2, 4, 0], 'to': [14, 16, 2]}, faces=dict(
            north=f('side', 'north'), south=f('inside'), up=f('top', 'up'))),
        dict(**{'from': [2, 4, 14], 'to': [14, 16, 16]}, faces=dict(
            south=f('side', 'south'), north=f('inside'), up=f('top', 'up'))),
    ]
    if level:
        t['content'] = no('block/blood_basin_blood')
        el.append(dict(**{'from': [2, 4, 2], 'to': [14, [0, 6, 9, 12, 15][level], 14]},
                       faces=dict(up=f('content', uv=[2, 2, 14, 14]))))
    return dict(parent='minecraft:block/block', ambientocclusion=False, textures=t, elements=el)


# ------------------------------------------------------------------ bloodrose
ROSE_STAGES = [
    """
................
................
................
................
................
................
................
................
................
................
................
.......0........
.....0.40.0.....
......034.40....
.......330......
.......32.......
""", """
................
................
................
................
................
................
.........0......
....0...040.....
...040..43......
....340.3...0...
.....33.3..040..
..0...3434.43...
.040..0.3.33....
..3434..343.....
.....3..33......
......3.32......
""", """
................
................
................
.....a.....a....
....aba...aba...
....bcb...bcb...
.....0..b..0....
.....3.aba.3....
..0..3.bcb.3....
.040.3..0..3.0..
..33.3..3.0340..
....33..3.43....
.0...3.0343.....
.43..34.33..0...
..3434..3..34...
.....3333.33....
""", """
................
...0aaa0........
..0bdeda0..0a0..
..abcedcb.0bdb0.
..0bccba0.abcda.
...0bba0..0bcb0.
.....3.....00...
.....3..0aa0.3..
..0..3.0bdeb03..
.040.3.abcda.3..
..33.3.0bcb0.3..
....33..030.33..
.0...3...3.3....
.43..34..33..0..
..3434..343.343.
.....3333.33....
"""]


def rose_textures():
    out = []
    for i, g in enumerate(ROSE_STAGES):
        im = draw(g, THORN, ROSE)
        save('block', f'bloodrose_stage{i}', im)
        out.append(im)
    return out


# ------------------------------------------------------------------ warding lantern
def lantern_texture():
    im = Image.new('RGBA', (16, 16))
    b, s, i = BRASS, RAMPS['sun'], WIRON
    # body side 6x8 at (0,0): thin brass posts round sunstone glass
    glass = [
        '432223',
        '3abba1',
        '3bcdb1',
        '3cdfc1',
        '3cefc1',
        '3bddb1',
        '3abba1',
        '211110']
    for y, row in enumerate(glass):
        for x, k in enumerate(row):
            px(im, x, y, b[int(k)] if k.isdigit() else s['abcdef'.index(k)])
    # roof side 8x2 at (0,8): iron with a brass drip rim; base side 8x2 at (0,10)
    for x in range(8):
        px(im, x, 8, i[4] if x < 7 else i[3])
        px(im, x, 9, b[3] if 0 < x < 7 else b[2])
        px(im, x, 10, b[3] if x < 7 else b[2])
        px(im, x, 11, i[1])
    # cap side 4x2 at (0,12) and cap top 4x4 at (4,12)
    for x in range(4):
        px(im, x, 12, i[4] if x < 3 else i[3])
        px(im, x, 13, i[2])
    for y in range(4):
        for x in range(4):
            edge = x in (0, 3) or y in (0, 3)
            px(im, 4 + x, 12 + y, (i[4] if x == 0 or y == 0 else i[2]) if edge else s[4])
    # handle 3x2 at (0,14)
    for x in range(3):
        px(im, x, 14, i[4])
    px(im, 0, 15, i[3])
    px(im, 2, 15, i[3])
    # roof top 8x8 at (8,0), base top/bottom 8x8 at (8,8)
    for y in range(8):
        for x in range(8):
            ring = min(x, y, 7 - x, 7 - y)
            lit = x == 0 or y == 0
            roof = (b[4] if lit else b[2]) if ring == 0 else (i[4] if x + y < 7 else i[3]) if ring == 1 else i[2] if ring == 2 else i[1]
            base = (b[3] if lit else b[1]) if ring == 0 else i[2] if ring == 1 else i[1]
            px(im, 8 + x, y, roof)
            px(im, 8 + x, 8 + y, base)
    save('block', 'warding_lantern', im)
    return im


def lantern_model():
    t = '#lantern'

    def side(uv, cull=None):
        d = dict(uv=uv, texture=t)
        if cull:
            d['cullface'] = cull
        return d

    def box(a, b, sides, up=None, down=None, cull_down=False):
        faces = {k: side(sides) for k in ('north', 'south', 'east', 'west')}
        if up:
            faces['up'] = side(up)
        if down:
            faces['down'] = side(down, 'down' if cull_down else None)
        return {'from': a, 'to': b, 'faces': faces}
    el = [
        box([4, 0, 4], [12, 2, 12], [0, 10, 8, 12], up=[8, 8, 16, 16], down=[8, 8, 16, 16], cull_down=True),
        box([5, 2, 5], [11, 10, 11], [0, 0, 6, 8]),
        box([4, 10, 4], [12, 12, 12], [0, 8, 8, 10], up=[8, 0, 16, 8], down=[8, 8, 16, 16]),
        box([6, 12, 6], [10, 14, 10], [0, 12, 4, 14], up=[4, 12, 8, 16]),
        {'from': [6.5, 14, 8], 'to': [9.5, 16, 8], 'shade': False,
         'rotation': dict(origin=[8, 8, 8], axis='y', angle=45),
         'faces': dict(north=dict(uv=[3, 14, 0, 16], texture=t), south=dict(uv=[0, 14, 3, 16], texture=t))},
        {'from': [8, 14, 6.5], 'to': [8, 16, 9.5], 'shade': False,
         'rotation': dict(origin=[8, 8, 8], axis='y', angle=45),
         'faces': dict(west=dict(uv=[3, 14, 0, 16], texture=t), east=dict(uv=[0, 14, 3, 16], texture=t))},
    ]
    return dict(parent='minecraft:block/block', render_type='minecraft:cutout',
                textures=dict(lantern=no('block/warding_lantern'), particle=no('block/warding_lantern')), elements=el)


LANTERN_ITEM = """
................
......0000......
.....0D..D0.....
......0000......
.....0EDDC0.....
....0EDDDDC0....
....04444320....
.....4abba1.....
.....3bdeb1.....
.....3beff1.....
.....3bdeb1.....
.....3abba1.....
....04333320....
....0DCCCCB0....
.....000000.....
................
"""


# ------------------------------------------------------------------ howl stone
# a wolf howling against the full moon: m moon, w carved wolf
HOWL_GLYPH = """
.........mm.
........mmmm
........mmmm
........wmm.
.......ww...
..w...ww....
..ww.www....
..wwewww.w..
..wwwwwwww..
...wwwwww...
...wwww.....
..wwwwww....
"""


def howl_textures():
    rng = random.Random(7)
    st = GRANITE
    side = noise(16, 16, st, rng)
    for i in range(16):
        px(side, i, 0, st[5] if i < 15 else st[3])
        px(side, 0, i, st[5] if i < 15 else st[3])
        px(side, i, 15, st[1])
        px(side, 15, i, st[1])
    for i in range(1, 15):        # recessed panel: shadow on the top left, light on the bottom right
        px(side, i, 1, st[1])
        px(side, 1, i, st[1])
        px(side, i, 14, st[4])
        px(side, 14, i, st[4])
    for y in range(2, 14):
        for x in range(2, 14):
            px(side, x, y, st[2] if rng.random() < .75 else st[3])
    m = RAMPS['moon']
    rows = HOWL_GLYPH.strip('\n').split('\n')
    def at(x, y):
        return rows[y][x] if 0 <= x < 12 and 0 <= y < 12 else '.'
    for y, row in enumerate(rows):
        for x, k in enumerate(row):
            if k == '.':
                continue
            if k == 'm':
                c = m[5] if x + y < 10 else m[4]
            elif k == 'e':
                c = st[0]
            else:
                c = m[3] if at(x, y - 1) == '.' or at(x - 1, y) == '.' else m[2]
            px(side, 2 + x, 2 + y, c)
            if at(x + 1, y + 1) == '.' and x < 11 and y < 11 and k != 'e':
                px(side, 3 + x, 3 + y, st[0])
    top = noise(16, 16, st, random.Random(8))
    for i in range(16):
        px(top, i, 0, st[5] if i < 15 else st[3])
        px(top, 0, i, st[5] if i < 15 else st[3])
        px(top, i, 15, st[1])
        px(top, 15, i, st[1])
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            if 4.1 < r < 5.2:
                px(top, x, y, m[3] if (x + y) < 15 else m[2])
            elif 3.2 < r <= 4.1:
                px(top, x, y, st[1])
    for x, y in [(7, 7), (8, 8), (7, 8), (8, 7)]:
        px(top, x, y, m[4] if (x, y) == (7, 7) else m[3])
    bottom = noise(16, 16, st, random.Random(9), light=False)
    save('block', 'howl_stone_side', side)
    save('block', 'howl_stone_top', top)
    save('block', 'howl_stone_bottom', bottom)
    return [side, top]


# ------------------------------------------------------------------ bounty board
def board_textures():
    rng = random.Random(5)
    w, dw, p = RAMPS['wood'], DARKWOOD, PAGE
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            lv = 2 + (1 if (x // 4) % 2 else 0)
            if x % 4 == 0:
                lv = 1
            if rng.random() < .15:
                lv += rng.choice((-1, 1))
            px(im, x, y, w[max(0, lv)])
    for i in range(16):
        px(im, i, 0, dw[5] if i < 15 else dw[3])
        px(im, i, 1, dw[3])
        px(im, 0, i, dw[5] if i < 15 else dw[3])
        px(im, 1, i, dw[3] if i > 0 else dw[5])
        px(im, i, 14, dw[2])
        px(im, i, 15, dw[1])
        px(im, 14, i, dw[2] if i > 1 else dw[3])
        px(im, 15, i, dw[1])

    def note(x0, y0, w_, h_, lines, pin):
        for y in range(h_):
            for x in range(w_):
                c = p[4] if (x == 0 or y == 0) else p[3]
                if x == w_ - 1 or y == h_ - 1:
                    c = p[2]
                px(im, x0 + x, y0 + y, c)
        for y in range(y0 + 1, y0 + h_ + 1):
            px(im, x0 + w_, y, w[0])
        for x in range(x0 + 1, x0 + w_ + 1):
            px(im, x, y0 + h_, w[0])
        for ly, lx0, lx1 in lines:
            for x in range(lx0, lx1):
                px(im, x0 + x, y0 + ly, p[0] if (x + ly) % 3 else p[1])
        if pin:
            px(im, x0 + w_ // 2, y0, pin)
    note(2, 3, 6, 8, [(2, 1, 5), (3, 1, 4), (5, 1, 5), (6, 1, 3)], ROSE[4])
    note(9, 2, 4, 5, [(2, 1, 3), (3, 1, 3)], RAMPS['iron'][4])
    note(10, 9, 4, 4, [(1, 1, 3)], RAMPS['iron'][4])
    for x, y in [(3, 5), (4, 6), (5, 5)]:   # a slain mark on the first contract
        px(im, x, y, OXBLOOD[3])
    px(im, 6, 9, OXBLOOD[4])   # wax seal
    px(im, 6, 10, OXBLOOD[2])
    px(im, 5, 10, OXBLOOD[3])
    top = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            lv = 2 + (1 if (y // 4) % 2 == 0 else 0)
            if y % 4 == 3:
                lv = 1
            if rng.random() < .12:
                lv += rng.choice((-1, 1))
            px(top, x, y, dw[max(0, min(5, lv + 1))])
        px(top, 0, y, dw[1])
        px(top, 15, y, dw[1])
    save('block', 'bounty_board', im)
    save('block', 'bounty_board_top', top)
    return [im, top]


# ------------------------------------------------------------------ coffin
# head, shoulders, legs and foot: the stepped hexagonal outline of a coffin (z1, z2, x1, x2)
COFFIN = [(0, 3, 3, 13), (3, 7, 1, 15), (7, 12, 2, 14), (12, 16, 3, 13)]


def coffin_textures():
    rng = random.Random(13)
    dw, b, ox = DARKWOOD, BRASS, OXBLOOD

    def grain(vertical):
        im = Image.new('RGBA', (16, 16))
        for y in range(16):
            for x in range(16):
                lane = x if vertical else y
                lv = 3 if lane % 3 else 2
                if rng.random() < .18:
                    lv += rng.choice((-1, 1))
                px(im, x, y, dw[lv])
        return im

    def inside(x, z):
        return any(z1 <= z < z2 and x1 <= x < x2 for z1, z2, x1, x2 in COFFIN)
    top = grain(True)
    for z in range(16):
        for x in range(16):
            if not inside(x, z):
                px(top, x, z, dw[0])
                continue
            if not inside(x - 1, z) or not inside(x, z - 1):
                px(top, x, z, dw[5])
            elif not inside(x + 1, z) or not inside(x, z + 1):
                px(top, x, z, dw[1])
            elif not inside(x - 2, z) or not inside(x, z - 2):
                px(top, x, z, dw[4])
    for z in range(2, 14):       # brass cross
        px(top, 7, z, b[4] if z != 5 else b[5])
        px(top, 8, z, b[2])
    for x in range(5, 11):
        px(top, x, 5, b[4] if x != 8 else b[3])
        px(top, x, 6, b[2] if x != 7 else b[3])
    px(top, 7, 2, b[5])
    px(top, 7, 13, b[3])
    px(top, 8, 13, b[1])
    for x, z in [(2, 4), (13, 4), (3, 11), (12, 11)]:   # coffin nails
        px(top, x, z, b[3])
    side = grain(False)
    for x in range(16):
        px(side, x, 6, dw[5])
        px(side, x, 7, dw[4])
        px(side, x, 8, ox[4] if x % 4 else ox[3])   # oxblood lining at the seam
        px(side, x, 9, dw[1])
        px(side, x, 15, dw[1])
    for hx in (5, 10):           # brass handles
        px(side, hx, 11, b[4])
        px(side, hx + 1, 11, b[4])
        px(side, hx + 2, 11, b[3])
        px(side, hx, 12, b[2])
        px(side, hx + 2, 12, b[1])
    end = grain(False)
    for x in range(16):
        px(end, x, 6, dw[5])
        px(end, x, 7, dw[4])
        px(end, x, 8, ox[4] if x % 4 else ox[3])
        px(end, x, 9, dw[1])
        px(end, x, 15, dw[1])
    for x in range(6, 10):       # brass name plate
        px(end, x, 11, b[4] if x < 9 else b[3])
        px(end, x, 12, b[2])
    bottom = grain(True)
    for name, im in [('coffin_top', top), ('coffin_side', side), ('coffin_end', end), ('coffin_bottom', bottom)]:
        save('block', name, im)
    return [top, side, end]


def coffin_model():
    el = []
    for z1, z2, x1, x2 in COFFIN:
        faces = dict(north=dict(texture='#end'), south=dict(texture='#end'), west=dict(texture='#side'),
                     east=dict(texture='#side'), up=dict(texture='#top'), down=dict(texture='#bottom', cullface='down'))
        if z1 == 0:
            faces['north']['cullface'] = 'north'
        if z2 == 16:
            faces['south']['cullface'] = 'south'
        el.append({'from': [x1, 0, z1], 'to': [x2, 10, z2], 'faces': faces})
    return dict(parent='minecraft:block/block', textures=dict(
        particle=no('block/coffin_side'), top=no('block/coffin_top'), side=no('block/coffin_side'),
        end=no('block/coffin_end'), bottom=no('block/coffin_bottom')), elements=el)


# ------------------------------------------------------------------ items
SEEDS = """
................
................
................
................
......00........
.....0430...00..
.....0320..0430.
......00...0320.
..00........00..
.0430..00.......
.0320.0430......
..00..0320..00..
.......00..0430.
...........0320.
............00..
................
"""
BOOK = """
................
..0000000000....
.0U5444444440...
.0U4333333331A0.
.0U433333333aB0.
.0V433333333aB0.
.0U433333333aB0.
.0U433333333aB0.
.0U433333333aB0.
.0V433333333aB0.
.0U433333333aB0.
.0U433333333aB0.
.0U432222222aB0.
.0U2111111111B0.
..00000000000AA.
................
"""
EMBLEM = {
    'vesper': """
A.......A
AA.....AA
AAA.A.AAA
AAAAAAAAA
.A.AAA.A.
....A....
""",
    'frost': """
A.....A
AA...AA
AAAAAAA
A.AAA.A
.AAAAA.
..AAA..
...A...
""",
    'dawn': """
....A....
.A.....A.
...AAA...
..AAAAA..
A.AAAAA.A
..AAAAA..
...AAA...
.A.....A.
....A....
""",
}


def outline(levels):
    """Level grid (None outside) to a draw() string with '0' on the silhouette edge."""
    h, w = len(levels), len(levels[0])
    rows = []
    for y in range(h):
        r = ''
        for x in range(w):
            if levels[y][x] is None:
                r += '.'
                continue
            edge = any(not (0 <= x + dx < w and 0 <= y + dy < h) or levels[y + dy][x + dx] is None
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            r += '0' if edge else str(levels[y][x])
        rows.append(r)
    return '\n'.join(rows)


def petal_sprite(ang=45, W=4.8, L=14.5):
    """A single rose petal lying on the diagonal: notched lip top right, folded midrib, narrow heel."""
    lv = [[None] * 16 for _ in range(16)]
    a = math.radians(ang)
    for y in range(16):
        for x in range(16):
            dx, dy = x + .5 - 8, y + .5 - 8.6
            u = dx * math.sin(a) - dy * math.cos(a)     # along the petal, toward the lip
            v = dx * math.cos(a) + dy * math.sin(a)     # across it
            t = (u + L / 2) / L                         # 0 heel .. 1 lip
            if not 0 <= t <= 1:
                continue
            if t > .62:
                hw = W * math.sqrt(max(0, 1 - ((t - .62) / .40) ** 2))
            else:
                hw = W * math.sin(t / .62 * math.pi / 2) ** .6
            if abs(v) > hw or (t > .9 and abs(v) < .9):
                continue
            r = abs(v) / max(hw, .1)
            if t > .86 or (r > .72 and v < 0):
                l = 5 if v < 1 else 4
            elif r > .72:
                l = 2
            elif abs(v - .3) < .55 and t < .8:
                l = 2
            else:
                l = 4 if v < 0 else 3
            lv[y][x] = 1 if t < .16 else l
    return draw(outline(lv), ROSE)


def heart_sprite():
    lv = [[None] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            X, Y = (x + .5 - 8) / 6.6, -(y + .5 - 9.2) / 6.2
            if (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3 <= 0:
                lv[y][x] = max(1, min(5, round(3.6 - (x + y - 10) / 7)))
    for x, y in [(6, 1), (7, 1), (6, 2), (7, 2), (6, 3), (7, 3), (10, 0), (11, 0), (10, 1), (11, 1), (10, 2), (11, 2), (10, 3)]:
        lv[y][x] = 3 if x in (6, 10) else 2
    g = outline(lv).split('\n')
    g = [list(r) for r in g]
    for x, y in [(6, 1), (7, 1), (10, 0), (11, 0)]:        # gilded vessel rims
        g[y][x] = 'E' if x in (6, 10) else 'D'
    for x, y, k in [(8, 4, 'E'), (8, 5, 'D'), (7, 6, 'D'), (7, 7, 'C'), (7, 8, 'C'), (8, 9, 'C'), (8, 10, 'C'),
                    (6, 6, 'D'), (5, 7, 'C'), (9, 7, 'C'), (10, 8, 'C'), (11, 8, 'C'), (6, 10, 'C')]:
        g[y][x] = k
    return draw('\n'.join(''.join(r) for r in g), FLESH, FLESH, RAMPS['gold'])


def book(clan):
    leather, spine, metal, corner = {
        'vesper': (mix('crimson', OXBLOOD, .35), BLACK, RAMPS['gold'], BLACK),
        'frost': (STEEL, RAMPS['rime'], RAMPS['bone'], RAMPS['bone']),
        'dawn': (AMBERL, RAMPS['amber'], RAMPS['gold'], RAMPS['gold']),
    }[clan]
    grid = BOOK.replace('U', 'u').replace('V', 'z')
    # spine bands in metal, page block in parchment
    im = draw(grid.replace('A', 'C').replace('B', 'D').replace('a', 'e'), leather, PAGE, PAGE, mix(spine, metal, 0) if clan != 'vesper' else spine)
    # recolour spine: u = spine mid, z = metal band
    rows = grid.strip('\n').split('\n')
    for y, row in enumerate(rows):
        for x, k in enumerate(row):
            if k == 'u':
                px(im, x, y, spine[2 if x > 1 else 1])
            elif k == 'z':
                px(im, x, y, metal[4])
    # page block: light edge with ruled shading
    for y in range(3, 14):
        px(im, 13, y, PAGE[3] if y % 2 else PAGE[2])
        if y >= 4:
            px(im, 12, y, PAGE[4] if y < 13 else PAGE[3])
    px(im, 13, 14, PAGE[2])
    px(im, 14, 14, rgb(leather[0]))
    px(im, 13, 2, rgb(leather[0]))
    # corners
    for x, y, lv in [(10, 2, 4), (11, 2, 3), (11, 3, 3), (10, 12, 3), (11, 12, 2), (11, 11, 2),
                     (3, 13, 3), (4, 13, 2), (3, 12, 3)]:
        if corner is not BLACK or True:
            px(im, x, y, corner[lv])
    # emblem centred on the cover (x 3..11, y 2..12)
    e = EMBLEM[clan].strip('\n').split('\n')
    ox, oy = 7 - len(e[0]) // 2, 7 - len(e) // 2
    for y, row in enumerate(e):
        for x, k in enumerate(row):
            if k == 'A':
                px(im, ox + x, oy + y, metal[4] if (x + y) < 5 else metal[3])
                below = e[y + 1][x] if y + 1 < len(e) else '.'
                if below == '.' and oy + y + 1 < 13:
                    px(im, ox + x, oy + y + 1, metal[1]) if clan == 'dawn' else px(im, ox + x, oy + y + 1, leather[1])
    if clan == 'vesper':        # clasp strap across the fore edge
        for x in range(12, 15):
            px(im, x, 7, BLACK[3] if x < 14 else BLACK[1])
            px(im, x, 8, BLACK[1])
        px(im, 14, 7, metal[4])
        px(im, 14, 8, metal[2])
    return im


# ------------------------------------------------------------------ codex GUI
GUI = {
    1: dict(cover=['#12070b', '#2a0a12', '#4a0f1c', '#6a1626', '#8a2232', '#a8343e'], trim=RAMPS['gold'], ribbon=BLACK),
    2: dict(cover=['#0a111b', '#16243a', '#22385a', '#304c74', '#40628e', '#5a7ea8'], trim=RAMPS['bone'], ribbon=ROSE),
    3: dict(cover=['#1c0e05', '#3c200a', '#5e3410', '#7e4a18', '#9c6224', '#bc8236'], trim=RAMPS['gold'], ribbon=OXBLOOD),
}


def codex_gui(clan):
    W, H = 292, 190
    pal = GUI[clan]
    cv, tr, rb = [rgb(c) for c in pal['cover']], [rgb(c) for c in pal['trim']], [rgb(c) for c in pal['ribbon']]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rng = random.Random(clan)
    # leather cover with chamfered corners and a dark rim
    for y in range(H):
        for x in range(W):
            if min(x, W - 1 - x) + min(y, H - 1 - y) < 3:
                continue
            edge = min(x, y, W - 1 - x, H - 1 - y)
            lv = 3
            if edge == 0:
                lv = 0
            elif edge == 1:
                lv = 4 if (x == 1 or y == 1) else 1
            elif rng.random() < .18:
                lv = 2 if rng.random() < .6 else 4
            im.putpixel((x, y), cv[lv])
    # tooled border line on the cover
    for x in range(4, W - 4):
        for y in (4, H - 5):
            if x % 6 != 3:
                im.putpixel((x, y), tr[2])
    for y in range(4, H - 4):
        for x in (4, W - 5):
            if y % 6 != 3:
                im.putpixel((x, y), tr[2])
    # spine shadow between the pages
    for y in range(3, H - 3):
        for x in range(142, 150):
            im.putpixel((x, y), cv[1 if x in (145, 146) else 2])
    # page stacks peeking under the pages
    for (x0, x1) in [(10, 142), (150, 282)]:
        for i, y in enumerate(range(183, 186)):
            for x in range(x0 + i, x1 - i):
                im.putpixel((x, y), rgb(PAGE[3 - i if (x + y) % 7 else 2 - i]))
        for i in range(1, 3):
            outer = x0 - i if x0 == 10 else x1 - 1 + i
            for y in range(8 + i, 183 + 3 - i):
                im.putpixel((outer, y), rgb(PAGE[3 - i]))
    # parchment: light centre, slightly darker rim, gutter shadow toward the spine
    base, warm, deep = (243, 231, 202), (230, 212, 174), (205, 183, 140)
    for (x0, x1, gutter) in [(10, 142, 141), (150, 282, 150)]:
        for y in range(8, 183):
            for x in range(x0, x1):
                g = abs(x - gutter)
                edge = min(x - x0, x1 - 1 - x, y - 8, 182 - y)
                t = 0
                if edge < 6:
                    t = max(t, (6 - edge) / 6 * .5)
                if g < 10:
                    t = max(t, (10 - g) / 10)
                c = tuple(round(base[i] + (warm[i] - base[i]) * min(1, t * 1.6)) for i in range(3))
                if g < 4:
                    c = tuple(round(warm[i] + (deep[i] - warm[i]) * (4 - g) / 4) for i in range(3))
                # sparse fibres, quantised so the page stays crisp
                if rng.random() < .05:
                    c = tuple(max(0, v - 9) for v in c)
                c = tuple(v // 3 * 3 for v in c)
                im.putpixel((x, y), c + (255,))
        # page edge line
        for x in range(x0, x1):
            im.putpixel((x, 8), rgb(PAGE[4]))
            im.putpixel((x, 182), rgb(PAGE[2]))
        for y in range(8, 183):
            im.putpixel((x0 if x0 == 10 else x1 - 1, y), rgb(PAGE[2]))
    # faint ruled divider under each heading
    ink = (176, 146, 104, 255)
    for cx in (76, 216):
        for x in range(cx - 44, cx + 45):
            if abs(x - cx) > 3:
                im.putpixel((x, 25), ink)
        for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1), (0, 0)]:
            im.putpixel((cx + dx, 25 + dy), rgb(PAGE[0]) if (dx, dy) == (0, 0) else ink)
    # corner ornaments in metal, filigree triangles
    def corner(cx, cy, sx, sy):
        for i in range(14):
            for j in range(14 - i):
                if i + j > 12:
                    continue
                if i + j in (12, 11) or i == 0 or j == 0:
                    c = tr[4] if (i == 0 or j == 0) and (i + j) < 6 else tr[3]
                    if i + j == 11:
                        c = tr[2]
                    im.putpixel((cx + sx * i, cy + sy * j), c)
                elif i + j < 5:
                    im.putpixel((cx + sx * i, cy + sy * j), tr[3] if (i + j) % 2 else tr[2])
        im.putpixel((cx + sx * 2, cy + sy * 2), cv[0])
        im.putpixel((cx + sx * 7, cy + sy * 2), tr[4])
        im.putpixel((cx + sx * 2, cy + sy * 7), tr[4])
    for cx, cy, sx, sy in [(2, 2, 1, 1), (W - 3, 2, -1, 1), (2, H - 3, 1, -1), (W - 3, H - 3, -1, -1)]:
        corner(cx, cy, sx, sy)
    # ribbon hanging over the right page and past the cover
    rx = 151
    for y in range(0, H + 0):
        if y > H - 1:
            break
        for i in range(5):
            if y > H - 9 and (i == 2 and y > H - 7 or (i in (1, 3) and y > H - 5)):
                continue   # forked tail
            c = rb[4] if i == 1 else rb[1] if i == 4 else rb[3] if i in (2, 3) else rb[2]
            if y < 8 or y > 182:
                c = rb[min(5, [2, 4, 3, 3, 1][i])]
            im.putpixel((rx + i, y), c)
    for y in range(8, 183):   # ribbon shadow on the page
        im.putpixel((rx + 5, y), (205, 183, 140, 255))
    for i in range(5):        # a clan clasp gem on the spine head and foot
        pass
    gem = {1: RAMPS['garnet'], 2: RAMPS['moon'], 3: RAMPS['sun']}[clan]
    for cy in (2, H - 6):
        for dy in range(4):
            for dx in range(-3, 4):
                if abs(dx) + abs(dy - 1.5) < 3.6:
                    lv = 4 if dx < 0 and dy < 2 else 2 if dx > 0 or dy > 2 else 3
                    im.putpixel((146 + dx, cy + dy), tr[1] if abs(dx) + abs(dy - 1.5) > 2.6 else rgb(gem[lv]))
    p = TEX / 'gui' / f'codex{clan}.png'
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    return im


# ------------------------------------------------------------------ data
def block_loot(id, drop=None):
    put(D / 'loot_table/blocks' / (id + '.json'), dict(type='minecraft:block', pools=[dict(
        rolls=1, entries=[dict(type='minecraft:item', name=no(drop or id))],
        conditions=[dict(condition='minecraft:survives_explosion')])]))


def recipe(id, ingredients, count=1, result=None):
    put(D / 'recipe' / (id + '.json'), dict(
        type='minecraft:crafting_shapeless', category='misc',
        ingredients=[x if ':' in x else 'minecraft:' + x for x in ingredients],
        result=dict(id=no(result or id), count=count)))


def item_sprite(id, im):
    save('item', id, im)
    put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('item/' + id))))
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:model', model=no('item/' + id))))


def block_item(id, model):
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:model', model=no(model))))


def tag(name, ids):
    p = T / (name + '.json')
    v = json.loads(p.read_text()) if p.exists() else dict(replace=False, values=[])
    v['values'] = list(dict.fromkeys(v['values'] + [no(i) for i in ids]))
    put(p, v)


ADV = [
    # id, parent, icon, title, description, frame
    ('codex', None, 'grimorio', 'Noctis', 'Open a Codex and bind your soul to the night', 'task'),
    ('feed', 'codex', 'blood_vial', 'First Taste', 'Feed on a living creature', 'task'),
    ('thrall', 'feed', 'blood_vial', 'Willing Servant', 'Bind a villager as your Thrall', 'task'),
    ('coffin', 'feed', 'coffin', 'Torpor', 'Rest in a Coffin and wake restored', 'task'),
    ('exposed', 'feed', 'veil_charm', 'The Veil Thins', 'Let your Exposure reach 60', 'task'),
    ('form', 'codex', 'presa', 'The Beast Within', 'Take the form of your pact', 'task'),
    ('hunt', 'form', 'howl_stone', 'Call of the Hunt', 'Call a hunt at a Howl Stone', 'task'),
    ('bounty', 'codex', 'bounty_board', 'Paid in Silver', 'Complete a contract from a Bounty Board', 'task'),
    ('rune', 'codex', 'rune_vitae', 'Etched in Blood', 'Set a rune into socketed gear at the Runeforge', 'task'),
    ('full_set', 'rune', 'vesper_chestplate', 'Clan Regalia', 'Wear a full set of your clan\'s gear', 'goal'),
    ('signature', 'full_set', 'crimson_scythe', 'Signature Steel', 'Use the power of your signature weapon', 'goal'),
    ('basin', 'codex', 'blood_basin', 'Harvest of the Dead', 'Bottle blood from a Blood Basin', 'task'),
    ('bloodrose', 'basin', 'bloodrose_petal', 'Gardener of Night', 'Pick a blooming Bloodrose', 'task'),
    ('rite', 'codex', 'pact_altar', 'Candle and Chalk', 'Perform a rite at a Pact Altar', 'task'),
    ('blood_moon', 'rite', 'eclipse_shard', 'Under the Red Moon', 'Raise a Blood Moon', 'goal'),
    ('trial', 'rite', 'blank_rune', 'Proven', 'Defeat the creature of a Trial', 'goal'),
    ('elder', 'trial', 'elder_heart', 'Elder Slayer', 'Defeat the elder of a clan', 'challenge'),
    ('seraph', 'elder', 'primordial_core', 'Unmade the Seraph', 'Defeat the Hollow Seraph in Gehena', 'challenge'),
]


def advancements():
    for id, parent, icon, title, desc, frame in ADV:
        display = dict(icon=dict(id=no(icon)), title=dict(text=title), description=dict(text=desc), frame=frame)
        if parent is None:
            display.update(background='minecraft:block/blackstone', show_toast=True, announce_to_chat=False)
        a = dict(criteria=dict(done=dict(trigger='minecraft:impossible')), display=display, requirements=[['done']])
        if parent:
            a = dict(parent=no(parent), **a)
        put(D / 'advancement' / (id + '.json'), a)


NAMES = {
    'block.noctis.blood_basin': 'Blood Basin', 'block.noctis.bloodrose': 'Bloodrose',
    'item.noctis.bloodrose_seeds': 'Bloodrose Seeds', 'item.noctis.bloodrose_petal': 'Bloodrose Petal',
    'block.noctis.warding_lantern': 'Warding Lantern', 'block.noctis.howl_stone': 'Howl Stone',
    'block.noctis.bounty_board': 'Bounty Board', 'block.noctis.coffin': 'Coffin',
    'item.noctis.elder_heart': 'Elder Heart', 'item.noctis.codex_vesper': 'Codex Sanguinis',
    'item.noctis.codex_frost': 'Codex Lupinus', 'item.noctis.codex_dawn': 'Codex Aurorae',
    'entity.noctis.dread': 'Dread',
}


def main():
    review = []
    # blood basin
    review += basin_textures()
    variants = {}
    for level in range(5):
        put(A / 'models/block' / f'blood_basin_{level}.json', basin_model(level))
        for powered in ('false', 'true'):
            variants[f'blood={level},powered={powered}'] = dict(model=no(f'block/blood_basin_{level}'))
    put(A / 'blockstates/blood_basin.json', dict(variants=variants))
    block_item('blood_basin', 'block/blood_basin_3')
    block_loot('blood_basin')

    # bloodrose
    review += rose_textures()
    for i in range(4):
        put(A / 'models/block' / f'bloodrose_stage{i}.json', dict(
            parent='minecraft:block/cross', textures=dict(cross=no(f'block/bloodrose_stage{i}')), render_type='minecraft:cutout'))
    put(A / 'blockstates/bloodrose.json', dict(variants={f'age={i}': dict(model=no(f'block/bloodrose_stage{i}')) for i in range(4)}))
    put(D / 'loot_table/blocks/bloodrose.json', dict(type='minecraft:block', pools=[
        dict(rolls=1, entries=[dict(type='minecraft:item', name=no('bloodrose_seeds'))],
             conditions=[dict(condition='minecraft:survives_explosion')]),
        dict(rolls=1, entries=[dict(type='minecraft:item', name=no('bloodrose_petal'), functions=[
            dict(function='minecraft:set_count', count=dict(type='minecraft:uniform', min=1, max=3))])],
             conditions=[dict(condition='minecraft:block_state_property', block=no('bloodrose'), properties=dict(age='3')),
                         dict(condition='minecraft:survives_explosion')])]))

    # warding lantern
    review.append(lantern_texture())
    put(A / 'models/block/warding_lantern.json', lantern_model())
    put(A / 'blockstates/warding_lantern.json', dict(variants={'': dict(model=no('block/warding_lantern'))}))
    lantern_item = draw(LANTERN_ITEM, BRASS, RAMPS['sun'], WIRON)
    item_sprite('warding_lantern', lantern_item)
    review.append(lantern_item)
    block_loot('warding_lantern')

    # howl stone
    review += howl_textures()
    put(A / 'models/block/howl_stone.json', dict(parent='minecraft:block/cube_bottom_top', textures=dict(
        top=no('block/howl_stone_top'), side=no('block/howl_stone_side'), bottom=no('block/howl_stone_bottom'))))
    put(A / 'blockstates/howl_stone.json', dict(variants={'': dict(model=no('block/howl_stone'))}))
    block_item('howl_stone', 'block/howl_stone')
    block_loot('howl_stone')

    # bounty board
    review += board_textures()
    put(A / 'models/block/bounty_board.json', dict(parent='minecraft:block/cube_column', textures=dict(
        end=no('block/bounty_board_top'), side=no('block/bounty_board'))))
    put(A / 'blockstates/bounty_board.json', dict(variants={'': dict(model=no('block/bounty_board'))}))
    block_item('bounty_board', 'block/bounty_board')
    block_loot('bounty_board')

    # coffin
    review += coffin_textures()
    put(A / 'models/block/coffin.json', coffin_model())
    put(A / 'blockstates/coffin.json', dict(variants={'': dict(model=no('block/coffin'))}))
    block_item('coffin', 'block/coffin')
    block_loot('coffin')

    # items
    petal = petal_sprite()
    seeds = draw(SEEDS, mix(ROSE, DARKWOOD, .55))
    heart = heart_sprite()
    item_sprite('bloodrose_petal', petal)
    item_sprite('bloodrose_seeds', seeds)
    item_sprite('elder_heart', heart)
    books = []
    for clan in ('vesper', 'frost', 'dawn'):
        im = book(clan)
        item_sprite('codex_' + clan, im)
        books.append(im)
    review += [petal, seeds, heart] + books

    # heart bloom also yields seeds now
    p = D / 'loot_table/blocks/heart_bloom.json'
    loot = json.loads(p.read_text())
    loot['pools'] = [x for x in loot['pools'] if not any(e.get('name') == no('bloodrose_seeds') for e in x['entries'])]
    loot['pools'].append(dict(rolls=1, entries=[dict(type='minecraft:item', name=no('bloodrose_seeds'))], conditions=[
        dict(condition='minecraft:random_chance', chance=0.25), dict(condition='minecraft:survives_explosion')]))
    put(p, loot)

    tag('mineable/pickaxe', ['blood_basin', 'howl_stone', 'warding_lantern'])
    tag('mineable/axe', ['bounty_board', 'coffin'])

    recipe('coffin', ['dark_oak_planks', 'dark_oak_planks', 'red_wool', no('bloodstone')])
    recipe('howl_stone', ['stone', 'bone', no('moonsteel')])
    recipe('bounty_board', ['oak_planks', 'paper', 'iron_nugget'])
    recipe('warding_lantern', ['lantern', no('sunstone'), 'gold_nugget'])
    recipe('blood_basin', ['cauldron', no('bloodstone'), 'iron_ingot'])
    recipe('blood_vial', [no('bloodrose_petal')] * 3 + ['glass_bottle'])
    recipe('codex_vesper', ['book', 'redstone'])
    recipe('codex_frost', ['book', 'bone'])
    recipe('codex_dawn', ['book', 'gold_nugget'])

    advancements()

    for l in ('en_us', 'pt_br'):
        p = A / 'lang' / (l + '.json')
        lang = json.loads(p.read_text(encoding='utf8'))
        lang.update(NAMES)
        p.write_text(json.dumps(lang, indent=2, ensure_ascii=False), encoding='utf8')

    guis = [codex_gui(c) for c in (1, 2, 3)]
    if '--review' in sys.argv:
        out = Path(sys.argv[sys.argv.index('--review') + 1])
        out.mkdir(parents=True, exist_ok=True)
        sheet(review, out / 'estate.png', scale=8, columns=8)
        for i, g in enumerate(guis, 1):
            g.resize((g.width * 3, g.height * 3), Image.NEAREST).save(out / f'codex{i}.png')
    print('estate ok')
    return review, guis


if __name__ == '__main__':
    main()
