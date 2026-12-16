"""Shared kit of tools/salon.py: the eight city styles, pixel helpers, tileable carpets, round rugs,
book shelves, lamp glass, awnings and signs, and the splitter that cuts a 32 pixel tall model into
the two blocks it occupies. Uses Pillow only. Light comes from the top left; every material is a
six step ramp (0 outline .. 5 highlight) that cools toward violet in the shade and warms toward
cream in the light, like the vanilla hue shifted ramps.
"""
import copy
import math
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, RES, TEX, rgb  # noqa: E402
import decor as dc  # noqa: E402

A = RES / 'assets/noctis'
D = RES / 'data/noctis'
BLOCK = TEX / 'block'


# ------------------------------------------------------------------ colour
def hx(c):
    return rgb(c)[:3] if isinstance(c, str) else tuple(c[:3])


def tohex(t):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v)))) for v in t[:3])


def mixc(a, b, t):
    a, b = hx(a), hx(b)
    return tohex([a[i] + (b[i] - a[i]) * t for i in range(3)])


def ramp_of(c, at=3):
    """Six steps around one colour: darks cool toward violet-black, lights warm toward cream."""
    out = []
    for lv in range(6):
        d = lv - at
        out.append(mixc(c, '#0a0610', min(.92, -d * .27)) if d < 0 else mixc(c, '#fff6e6', min(.88, d * .3)) if d > 0 else tohex(hx(c)))
    return out


def lum(c):
    r, g, b = hx(c)
    return .3 * r + .59 * g + .11 * b


def hsh(*a):
    v = 0
    for x in a:
        v = (v * 1103515245 + int(x) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 0x5bd1e995) & 0xFFFFFFFF
    v ^= v >> 15
    return (v & 0xFFFF) / 65535


def vnoise(x, y, seed, s=3.0):
    x, y = x / s, y / s
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hsh(x0, y0, seed), hsh(x0 + 1, y0, seed)
    c, d = hsh(x0, y0 + 1, seed), hsh(x0 + 1, y0 + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def put(im, x, y, c, a=255):
    if 0 <= x < im.width and 0 <= y < im.height:
        c = rgb(c) if isinstance(c, str) else tuple(c)
        im.putpixel((x, y), c[:3] + (a,))


def grid(rows, legend):
    """Character rows to an RGBA image; '.' is clear."""
    rows = rows.strip('\n').split('\n') if isinstance(rows, str) else rows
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


def line(im, p, q, c):
    (x0, y0), (x1, y1) = p, q
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        put(im, round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)


def wood_colors(name):
    """Distinct colours of a block texture, dark to light, from the real file."""
    im = Image.open(BLOCK / (name + '.png')).convert('RGB').crop((0, 0, 16, 16))
    cols = sorted({im.getpixel((x, y)) for x in range(16) for y in range(16)}, key=lum)
    return [tohex(c) for c in cols]


# ------------------------------------------------------------------ the eight city styles
# tx maps the standard model keys to textures: real block textures where the city is built from
# them, so a bookcase matches the planks of its walls. Textures without a namespace are Noctis blocks.
STY = {
    'vesper': dict(
        title='Vesper', wood='decor_mahogany', boards='decor_mahogany_boards', metal='decor_blackiron', trim='decor_brass', gilt='decor_gold',
        stone='gloom_bricks', pale='decor_marble', fur='decor_velvet', lamp='#ffa04c', cloth='#a8283c', cloth2='#e3b04b', paper='#e8d8b0',
        books=['#7e1a2c', '#3a0a12', '#a8283c', '#2a2433', '#b6842a', '#5c1220', '#46364d', '#8c4d31'], planks='noctis:mournwood_planks', ingot='noctis:silver_ingot'),
    'frost': dict(
        title='Frostfang', wood='rimewood_planks', boards='rimewood_planks', metal='decor_iron', trim='decor_silver', gilt='decor_bone',
        stone='rimeslate_bricks', pale='decor_bone', fur='fur_block', lamp='#7fe0ff', cloth='#445c79', cloth2='#eef6ff', paper='#d9d2c0',
        books=['#445c79', '#2c3d55', '#8a8f99', '#6e5d48', '#bcab85', '#33291f', '#6a86a5', '#94826a'], planks='noctis:rimewood_planks', ingot='minecraft:iron_ingot'),
    'dawn': dict(
        title='Dawnwatch', wood='decor_oak', boards='decor_oak_boards', metal='decor_iron', trim='decor_brass', gilt='decor_gold',
        stone='amber_masonry', pale='decor_marble', fur='decor_hide', lamp='#ffe07a', cloth='#e8dcb8', cloth2='#c68331', paper='#f1e6c0',
        books=['#f2ead8', '#2c3a66', '#c68331', '#7b4d29', '#a0182a', '#e0b44a', '#46546e', '#d9d2c0'], planks='minecraft:oak_planks', ingot='noctis:silver_ingot'),
    'thorn': dict(
        title='Thorn Court', wood='thornwood_planks', boards='mournwood_planks', metal='decor_blackiron', trim='decor_gold', gilt='decor_gold',
        stone='rosestone_bricks', pale='decor_marble', fur='oxblood_velvet', lamp='#ff4a7a', cloth='#8c1a28', cloth2='#c3a35a', paper='#ead9c8',
        books=['#8c1a28', '#4a1a3a', '#2d4a1b', '#d0505a', '#2a1428', '#c3a35a', '#5c1220', '#6c2fb4'], planks='noctis:thornwood_planks', ingot='noctis:vermilion_ingot'),
    'pale': dict(
        title='Pale Dynasty', wood='bonewood_planks', boards='bonewood_planks', metal='decor_silver', trim='decor_silver', gilt='decor_marble',
        stone='ivorite_bricks', pale='decor_marble', fur='decor_bone', lamp='#cfe0ff', cloth='#9fb7ff', cloth2='#eef2ff', paper='#e6e0d0',
        books=['#9fb7ff', '#5f6c83', '#d8cfb0', '#8f9cb1', '#3e3646', '#c2ccda', '#6a86a5', '#ece4cc'], planks='noctis:bonewood_planks', ingot='noctis:silver_ingot'),
    'cinder': dict(
        title='Cinder Pact', wood='cinderwood_planks', boards='cinderwood_planks', metal='decor_blackiron', trim='salon_copper', gilt='salon_copper',
        stone='cinderslate_bricks', pale='decor_ash', fur='decor_sable', lamp='#ff8a2a', cloth='#86421c', cloth2='#f47a1c', paper='#c9a96f',
        books=['#86421c', '#1f1d24', '#c0440e', '#403a41', '#f47a1c', '#5e2c14', '#34313b', '#ad6131'], planks='noctis:cinderwood_planks', ingot='minecraft:copper_ingot'),
    'ashen': dict(
        title='Ashen Pack', wood='frostpine_planks', boards='frostpine_planks', metal='decor_iron', trim='decor_bone', gilt='decor_bone',
        stone='rimeslate_bricks', pale='decor_bone', fur='fur_block', lamp='#a8d8ff', cloth='#837c71', cloth2='#d9cfae', paper='#c9c0a4',
        books=['#625c53', '#45403a', '#8d7b5c', '#837c71', '#2b2723', '#bcab85', '#6e5d48', '#aaa397'], planks='noctis:frostpine_planks', ingot='minecraft:iron_ingot'),
    'penitent': dict(
        title='Penitent', wood='dunecypress_planks', boards='dunecypress_planks', metal='decor_brass', trim='decor_brass', gilt='decor_gold',
        stone='dunesandstone_bricks', pale='decor_marble', fur='decor_hide', lamp='#ffd04a', cloth='#e0a820', cloth2='#f4ead0', paper='#efe2b8',
        books=['#e0a820', '#7a4c0a', '#f4ead0', '#46321a', '#b87a10', '#fff0a0', '#664326', '#c0b890'], planks='noctis:dunecypress_planks', ingot='noctis:silver_ingot'),
}
ORDER = list(STY)


def tx(name):
    return name if ':' in name else 'noctis:block/' + name


def style_tex(k):
    """The texture map every builder of style k starts from."""
    s = STY[k]
    return dict(wood=s['wood'], boards=s['boards'], metal=s['metal'], trim=s['trim'], gilt=s['gilt'], stone=s['stone'], pale=s['pale'],
                cloth=f'salon_{k}_cloth', fur=s['fur'], books=f'salon_{k}_books', glass=f'salon_{k}_glass', dim=f'salon_{k}_glass_off',
                sign=f'salon_{k}_sign', awning=f'salon_{k}_awning', paper='salon_paper', carpet=f'salon_{k}_carpet',
                vine='salon_vine', bloom='salon_bloom', vials='salon_vials', cork='salon_cork', globe='salon_globe', map='salon_map', mirror='salon_mirror',
                pelt='salon_pelt', straw='salon_straw', coal='salon_coal', ingot='salon_ingot', bark='salon_bark', rough='salon_stone', chain='decor_chain',
                fire='minecraft:block/campfire_fire', lava='minecraft:block/lava_still', glassy='minecraft:block/glass', copper='salon_copper')


# ------------------------------------------------------------------ generated textures
GEN = {}


def gen(name):
    def deco(fn):
        GEN[name] = fn
        return fn
    return deco


def tile(fn):
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            c = fn(x, y)
            if c:
                im.putpixel((x, y), rgb(c) if isinstance(c, str) else tuple(c) + ((255,) if len(c) == 3 else ()))
    return im


def pick(r, i):
    return r[max(0, min(len(r) - 1, i))]


# ---- carpets: one tileable pattern per city
def carpet_vesper():
    V = ['#1a0408', '#3a0a12', '#5c1220', '#7e1a2c', '#a8283c', '#d0505a']
    G = ['#2c1a08', '#563610', '#87591c', '#b6842a', '#e0b44a', '#fff0a6']
    centres = [(8, 8), (0, 0), (16, 0), (0, 16), (16, 16)]

    def f(x, y):
        d = min(abs(x - cx) + abs(y - cy) for cx, cy in centres)
        n = hsh(x, y, 5)
        if d == 7:
            return G[4] if (x + y) % 16 < 8 and x < 8 else G[3] if n > .3 else G[2]
        if d == 6 and False:
            return V[2]
        if d <= 1:
            return G[5] if d == 0 else G[4]
        if d == 2:
            return V[1]
        if d < 7:
            return V[4] if d == 4 and (x + y) % 2 == 0 else V[3 + (1 if n > .93 else 0)]
        return V[2] if n > .1 else V[1]
    return tile(f)


def carpet_frost():
    W = ['#1a2535', '#2c3d55', '#445c79', '#6a86a5', '#a6bdd2', '#dce4ea']
    runes = {
        'f': [((0, 0), (0, 6)), ((0, 2), (3, 0)), ((0, 4), (3, 2))],
        'u': [((0, 6), (0, 0)), ((0, 0), (3, 2)), ((3, 2), (3, 6))],
        't': [((0, 0), (0, 6)), ((0, 1), (3, 3)), ((3, 3), (0, 5))],
        'k': [((3, 0), (0, 3)), ((0, 3), (3, 6))],
        'g': [((0, 0), (3, 6)), ((3, 0), (0, 6))],
        'w': [((0, 0), (0, 6)), ((0, 0), (3, 1)), ((3, 1), (0, 3))],
    }
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            n = hsh(x, y, 11)
            c = W[2] if (x + y) % 2 == 0 else W[3 if n > .85 else 2]
            if y in (0, 1, 14, 15):
                c = W[5] if y in (0, 15) else W[4]
            elif y in (2, 13):
                c = W[0]
            else:
                c = W[2] if (x + y // 2) % 3 else W[1 + (n > .5)]
            im.putpixel((x, y), rgb(c))
    for gx, key in ((2, 'f'), (10, 'k')):
        for p, q in runes[key]:
            line(im, (gx + p[0], 4 + p[1]), (gx + q[0], 4 + q[1]), W[1])
            line(im, (gx + p[0] - 1, 4 + p[1] - 1), (gx + q[0] - 1, 4 + q[1] - 1), W[0]) if False else None
        for p, q in runes[key]:
            line(im, (gx + p[0], 4 + p[1]), (gx + q[0], 4 + q[1]), W[4])
    for x in range(16):
        if x % 4 == 0:
            put(im, x, 7, W[4]) if False else None
    return im


def carpet_dawn():
    cream, navy, gold, red = '#e8dcb8', '#2c3a66', '#c68331', '#a0182a'
    cols = {'c': cream, 'n': navy, 'g': gold, 'r': red, 'N': mixc(navy, '#0a0610', .3)}
    band = 'ccccnnnnnncgcrrc'

    def f(x, y):
        a, b = cols[band[x]], cols[band[y]]
        base = a if ((x + y) // 2) % 2 == 0 else b
        if base == cream and ((x * 3 + y * 5) % 7 == 0):
            base = mixc(base, '#fff6e6', .5)
        return mixc(base, '#0a0610', .0 if (x + y) % 2 == 0 else .12)
    return tile(f)


def carpet_thorn():
    P = ['#14060f', '#2a0c1c', '#43121e', '#5e1a2a', '#7e2839', '#a3434f']
    Gn = ['#0d1609', '#1b2e12', '#2d4a1b', '#436a26', '#638e35', '#94ba55']
    R = ['#2c0610', '#641024', '#a01a3c', '#dc2c54', '#ff6c8a', '#ffc4cf']
    rose = ['.rRr.', 'rRDRr', 'RDrDR', 'rRDRr', '.rRr.']
    centres = [(8, 8), (0, 0), (16, 0), (0, 16), (16, 16)]

    def f(x, y):
        d = min(abs(x - cx) + abs(y - cy) for cx, cy in centres)
        n = hsh(x, y, 9)
        if d == 7:
            return Gn[3] if (x + y) % 2 == 0 else Gn[2]
        if d == 6 and (x + y) % 5 == 0:
            return Gn[4]
        if d == 8 and (x * 7 + y * 3) % 6 == 0:
            return Gn[4]
        if d >= 8:
            return P[1] if n > .15 else P[0]
        return P[3] if n > .12 else P[2]
    im = tile(f)
    key = {'.': None, 'r': R[4], 'R': R[3], 'D': R[1]}
    for cx, cy in ((8, 8),):
        for j, row in enumerate(rose):
            for i, k in enumerate(row):
                if key[k]:
                    put(im, cx - 2 + i, cy - 2 + j, key[k])
    for p in ((5, 8), (10, 7), (8, 5), (7, 11)):
        put(im, *p, Gn[4])
    for q in ((0, 0), (15, 0), (0, 15), (15, 15)):
        put(im, *q, R[3])
    return im


def carpet_pale():
    S = ['#16181d', '#2e323a', '#4b505b', '#6c727e', '#96a1b6', '#d0d4da']
    B = ['#2a3a5c', '#4a5f8c', '#7d94c4', '#9fb7ff', '#c8d6ff', '#f2f6ff']
    cen = [(4 + 8 * i + (4 if j % 2 else 0), 2 + 4 * j) for j in range(-1, 5) for i in range(-1, 3)]

    def f(x, y):
        ds = sorted(((x - cx) ** 2 + ((y - cy) * 1.9) ** 2, i) for i, (cx, cy) in enumerate(cen))
        (d1, i1), (d2, _) = ds[0], ds[1]
        e = d2 - d1
        n = hsh(x, y, 4)
        if e < 6.5:
            return S[4] if (x + y) % 2 == 0 and x < 9 else S[3]
        base = B[2] if i1 % 3 == 0 else B[1] if i1 % 3 == 1 else B[3]
        if d1 < 2.2:
            base = B[4]
        return mixc(base, '#0a0610', .06 if n > .5 else .0)
    return tile(f)


def carpet_cinder():
    K = ['#0c0c0e', '#1b1b1f', '#2c2c32', '#404048', '#5a5a64']
    O = ['#3b1a0e', '#5e2c14', '#86421c', '#c0440e', '#f47a1c', '#ffbe48']

    def f(x, y):
        v = abs(x - 8) + y
        s = v % 8
        n = hsh(x, y, 2)
        if s in (0, 1):
            return O[3] if s == 0 else O[4 if n > .5 else 3]
        if s == 2:
            return O[1]
        if (x in (3, 12)) and y in (3, 11):
            return O[5]
        return K[2] if n > .2 else K[1]
    return tile(f)


def carpet_ashen():
    F = [['#1a1814', '#2b2723', '#45403a', '#625c53'], ['#26211c', '#3a342d', '#59514a', '#7a7168'], ['#1d1a17', '#2d2a26', '#3b3731', '#4a453f']]
    seeds = [(3, 3), (11, 2), (6, 10), (13, 11), (1, 12)]
    stitch = '#cfc5a6'

    def f(x, y):
        ds = sorted(((x - sx) ** 2 + (y - sy) ** 2, i) for i, (sx, sy) in enumerate(seeds + [(sx + dx, sy + dy) for sx, sy in seeds for dx, dy in ((16, 0), (-16, 0), (0, 16), (0, -16))]))
        (d1, i1), (d2, i2) = ds[0], ds[1]
        if i1 % 5 != i2 % 5 and d2 - d1 < 5:
            return stitch if (x + y) % 2 == 0 else F[0][0]
        r = F[i1 % 5 % 3]
        n = vnoise(x, y, 3 + i1 % 5, 2.0) * .7 + hsh(x, y, i1) * .3
        return r[min(3, int(n * 4))]
    return tile(f)


def carpet_penitent():
    S = ['#3a2406', '#7a4c0a', '#b87a10', '#e0a820', '#f4cc48', '#fff0a0']
    W = ['#6a5d48', '#998a6c', '#c3b493', '#e4dcc4', '#f6f0dc']
    cen = [(8, 8), (0, 0), (16, 0), (0, 16), (16, 16)]

    def f(x, y):
        dx, dy = abs(x - 8), abs(y - 8)
        n = hsh(x, y, 3)
        sq = max(dx, dy)
        dia = dx + dy
        if sq <= 4 or dia <= 6:                       # eight pointed star
            edge = (sq == 4 and dia <= 6) or dia == 6
            if dia <= 1:
                return S[1]
            if edge:
                return S[1]
            if dia == 2:
                return W[2]
            return W[3] if n > .2 else W[4]
        d = min(abs(x - cx) + abs(y - cy) for cx, cy in cen[1:])
        if d <= 2:
            return S[1] if d == 2 else W[3]
        return S[3] if n > .18 else S[2]
    return tile(f)


CARPET = dict(vesper=carpet_vesper, frost=carpet_frost, dawn=carpet_dawn, thorn=carpet_thorn, pale=carpet_pale,
              cinder=carpet_cinder, ashen=carpet_ashen, penitent=carpet_penitent)
CARPET_KIND = dict(vesper='damask', frost='runic', dawn='tartan', thorn='rose lattice', pale='hex', cinder='chevron', ashen='pelt patchwork', penitent='star mosaic')
for _k in ORDER:
    GEN[f'salon_{_k}_carpet'] = CARPET[_k]


# ---- round rugs: a 48 by 48 painting with four fold rotational symmetry, cut into centre, edge and corner
def rug_master(k):
    S = STY[k]
    size = 48
    c0 = 23.5
    im = Image.new('RGBA', (size, size))
    pal = {
        'vesper': (['#1a0408', '#3a0a12', '#5c1220', '#7e1a2c', '#a8283c', '#d0505a'], ['#2c1a08', '#563610', '#87591c', '#b6842a', '#e0b44a', '#fff0a6']),
        'frost': (['#1a2535', '#2c3d55', '#445c79', '#6a86a5', '#a6bdd2', '#dce4ea'], ['#3a3226', '#6e6250', '#a3967c', '#cdc2a6', '#ece4cc', '#fffdf2']),
        'dawn': (['#111a36', '#1f2c52', '#2c3a66', '#46546e', '#6a7aa2', '#9aaad0'], ['#3c2207', '#6d4311', '#a86c1a', '#dd9d2a', '#f7d257', '#fff8be']),
        'thorn': (['#14060f', '#2a0c1c', '#43121e', '#5e1a2a', '#7e2839', '#a3434f'], ['#0d1609', '#1b2e12', '#2d4a1b', '#436a26', '#638e35', '#dc2c54']),
        'pale': (['#2a3a5c', '#4a5f8c', '#7d94c4', '#9fb7ff', '#c8d6ff', '#f2f6ff'], ['#16181d', '#2e323a', '#4b505b', '#6c727e', '#96a1b6', '#d0d4da']),
        'cinder': (['#0c0c0e', '#1b1b1f', '#2c2c32', '#404048', '#5a5a64', '#80808c'], ['#3b1a0e', '#5e2c14', '#86421c', '#c0440e', '#f47a1c', '#ffbe48']),
        'ashen': (['#1a1814', '#2b2723', '#45403a', '#625c53', '#7a7168', '#9a9186'], ['#3a3226', '#6e6250', '#a3967c', '#cdc2a6', '#ece4cc', '#fffdf2']),
        'penitent': (['#3a2406', '#7a4c0a', '#b87a10', '#e0a820', '#f4cc48', '#fff0a0'], ['#6a5d48', '#998a6c', '#c3b493', '#e4dcc4', '#f6f0dc', '#ffffff']),
    }[k]
    F, T = pal
    ring_n = {'vesper': 24, 'frost': 16, 'dawn': 32, 'thorn': 20, 'pale': 24, 'cinder': 16, 'ashen': 16, 'penitent': 32}[k]
    petals = {'vesper': 8, 'frost': 8, 'dawn': 12, 'thorn': 8, 'pale': 8, 'cinder': 8, 'ashen': 4, 'penitent': 8}[k]
    for y in range(size):
        for x in range(size):
            dx, dy = x - c0, y - c0
            r = math.hypot(dx, dy)
            th = math.atan2(dy, dx)
            n = hsh(x, y, 7)
            if r > 23.3:
                continue
            col = None
            if r > 22.2:
                col = F[0]
            elif r > 21.2:
                col = T[3] if (x + y) % 2 == 0 else T[2]          # twisted fringe edge
            elif r > 20.2:
                col = F[0]
            elif r > 15.8:                                         # border band with a motif per angle
                idx = ((th + math.pi) / (2 * math.pi) * ring_n)
                frac = idx - math.floor(idx)
                u = (r - 15.8) / 4.4
                base = F[3] if k not in ('pale', 'ashen', 'frost') else F[2]
                col = base
                if k == 'vesper':
                    if abs(frac - .5) + abs(u - .5) < .62:
                        col = T[4] if abs(frac - .5) + abs(u - .5) < .34 else T[3]
                elif k == 'frost':
                    if .2 < frac < .8 and .2 < u < .8:
                        col = F[4] if (frac - .5) * (u - .5) * 8 > -.4 and abs(frac - .5) < .12 or abs(u - .5) < .12 else F[2]
                elif k == 'dawn':
                    col = T[4] if abs(frac - .5) < .18 and .25 < u < .75 else F[2] if int(idx) % 2 else F[1]
                elif k == 'thorn':
                    col = T[3] if abs(u - .5 - .28 * math.sin(frac * math.pi * 2)) < .13 else F[3]
                    if int(idx) % 4 == 0 and abs(frac - .5) < .2 and abs(u - .5) < .26:
                        col = T[5]
                elif k == 'pale':
                    col = T[4] if abs(u - .5) < .13 or (abs(frac - .5) < .1 and u > .15 and u < .85) else F[2] if int(idx) % 2 else F[1]
                elif k == 'cinder':
                    col = T[4] if int(idx) % 2 == 0 and .25 < u < .75 else T[2]
                elif k == 'ashen':
                    col = F[4] if abs(frac - .5) < .28 and u < .2 + (.6 - abs(frac - .5) * 2) * .6 else F[2]
                elif k == 'penitent':
                    col = T[2] if int(idx) % 2 == 0 and .15 < u < .85 else F[3]
                    if abs(u - .5) < .1:
                        col = F[4]
                if n > .93:
                    col = mixc(col, '#000000', .12)
            elif r > 14.6:
                col = F[0]
            elif r > 13.6:
                col = T[3]
            elif r > 8.2:                                          # field
                col = F[2] if n > .12 else F[1]
                if k in ('vesper', 'dawn', 'penitent', 'thorn'):
                    if (abs(dx) + abs(dy)) % 10 in (0, 1) and r > 9:
                        col = F[3] if k != 'thorn' else F[3]
                if k == 'pale':
                    col = F[1] if abs(math.fmod(abs(dx) + 100, 6) - 3) + abs(math.fmod(abs(dy) + 100, 6) - 3) > 3.2 else F[2]
                if k == 'cinder':
                    col = F[1] if (abs(dx) + abs(dy)) % 6 > 1 else F[2]
                if k == 'frost' and int((abs(dx) + abs(dy))) % 7 == 0:
                    col = F[3]
                if k == 'ashen':
                    col = F[1] if vnoise(x, y, 4, 2.4) > .5 else F[2]
            elif r > 7.2:
                col = T[4] if (x + y) % 2 else T[3]
            elif r > 6.2:
                col = F[0]
            else:                                                  # medallion
                a = (th + math.pi) / (2 * math.pi) * petals
                fr = a - math.floor(a)
                pet = r < 5.2 - 2.2 * abs(fr - .5) * 2 + (1.2 if k in ('pale', 'penitent') else 0)
                col = T[4] if pet else F[1]
                if r < 2.4:
                    col = T[5]
                elif pet and r < 3.8:
                    col = T[3]
                if k == 'thorn' and pet:
                    col = F[5] if r > 3.4 else '#a01a3c'
                if k == 'cinder' and pet:
                    col = T[5] if r < 3 else T[4]
            if col is not None:
                put(im, x, y, col)
    return im


def rug_tiles(k):
    m = rug_master(k)
    return {'center': m.crop((16, 16, 32, 32)), 'edge': m.crop((16, 0, 32, 16)), 'corner': m.crop((0, 0, 16, 16))}


for _k in ORDER:
    for _part in ('center', 'edge', 'corner'):
        GEN[f'salon_{_k}_rug_{_part}'] = (lambda k=_k, p=_part: rug_tiles(k)[p])


# ---- shelves: two rows of spines between boards, drawn on the colours of the city's own planks
BOOK_SHAPES = ['#', '##', '##', '###']


def books(k):
    S = STY[k]
    wc = wood_colors(S['boards'])
    shelf_hi, shelf_mid, shelf_lo = wc[-3], wc[len(wc) // 2], wc[1]
    back = mixc(wc[0], '#05030a', .55)
    pal = S['books']
    im = Image.new('RGBA', (16, 16), rgb(back))
    for y in (0, 1, 7, 13, 14, 15):
        for x in range(16):
            put(im, x, y, shelf_hi if y in (0, 7, 13) else shelf_mid if y == 14 else shelf_lo)
    for x in range(16):
        put(im, x, 1, shelf_mid)
        put(im, x, 14, shelf_lo)
    for row, (y0, y1) in enumerate(((2, 6), (8, 12))):
        x = 1 + (row & 1)
        i = row * 7
        while x < 15:
            w = 1 + int(hsh(x, row, 3 + len(k)) * 2.6)
            h = (y1 - y0 + 1) - (0 if hsh(x, row, 8) > .22 else 1)
            c = pal[int(hsh(x, row, 5 + len(k)) * len(pal))]
            r = ramp_of(c)
            top = y1 - h + 1
            for xx in range(x, min(15, x + w)):
                for yy in range(top, y1 + 1):
                    shade = 3 if xx == x else 2 if xx == x + w - 1 and w > 1 else 3
                    col = r[4] if xx == x else r[2] if xx == x + w - 1 and w > 1 else r[3]
                    if w == 1:
                        col = r[3]
                    if yy == top:
                        col = r[5] if xx == x else r[4]
                    put(im, xx, yy, col)
                if w >= 2 and xx == x + (w - 1) // 2:
                    for yy in (top + 1, y1 - 1):
                        if yy < y1:
                            put(im, xx, yy, ramp_of(S['cloth2'])[4])
            x += w + (1 if hsh(x, row, 1) > .84 else 0)
            i += 1
        # a gap: lean one book or leave a dark slot at the row end
    return im


for _k in ORDER:
    GEN[f'salon_{_k}_books'] = (lambda k=_k: books(k))


# ---- lamp glass, lit and dark, and a window pane for fireplaces and hearths
def glass(k, lit=True):
    c = STY[k]['lamp']
    g = [mixc(c, '#000000', .72), mixc(c, '#1a0a14', .52), mixc(c, '#1a0a14', .22), c, mixc(c, '#fff6e0', .42), mixc(c, '#fff6e0', .8)]

    def f(x, y):
        d = math.hypot(x - 7.5, y - 7.5)
        n = hsh(x, y, 4)
        if lit:
            i = 5 if d < 3 else 4 if d < 5.5 else 3 if d < 7.5 else 2
            if n > .93:
                i = max(2, i - 1)
            if x in (0, 15) or y in (0, 15):
                i = 1
            return g[i]
        base = mixc(c, '#10101a', .78)
        v = mixc(base, '#ffffff', .1) if (x + y) % 5 == 0 else base
        return v
    return tile(f)


for _k in ORDER:
    GEN[f'salon_{_k}_glass'] = (lambda k=_k: glass(k, True))
    GEN[f'salon_{_k}_glass_off'] = (lambda k=_k: glass(k, False))


# ---- awnings: striped canvas with weave
def awning(k):
    S = STY[k]
    a, b = {
        'vesper': ('#a8283c', '#241420'), 'frost': ('#8a5d38', '#d9d2c0'), 'dawn': ('#f2ead8', '#c68331'), 'thorn': ('#dc2c54', '#3a1a2c'),
        'pale': ('#c8d6ff', '#8f9cb1'), 'cinder': ('#86421c', '#1f1d24'), 'ashen': ('#625c53', '#c3b493'), 'penitent': ('#e0a820', '#f4ead0')}[k]
    ra, rb = ramp_of(a), ramp_of(b)

    def f(x, y):
        stripe = (x // 4) % 2
        r = ra if stripe == 0 else rb
        wx = x % 4
        v = 3 + (1 if wx == 0 else -1 if wx == 3 else 0) + (1 if (x + y) % 4 == 0 else 0) - (1 if hsh(x, y, 2) > .9 else 0)
        if y == 15:
            v -= 1
        return r[max(0, min(5, v))]
    return tile(f)


for _k in ORDER:
    GEN[f'salon_{_k}_awning'] = (lambda k=_k: awning(k))


# ---- signs: a plaque with the city's emblem
EMBL = {
    'vesper': ['..#...#.', '.##...##', '###.#.##', '########', '.######.', '..####..', '...##...', '........'],
    'frost': ['#..#..#.', '#######.', '.#####..', '.##.##..', '.#...#..', '........', '........', '........'],
    'dawn': ['#..#..#.', '.#####..', '#######.', '#######.', '.#####..', '#..#..#.', '........', '........'],
    'thorn': ['..###...', '.#####..', '###.###.', '##...##.', '###.###.', '.#####..', '...#....', '..##....'],
    'pale': ['.#####..', '#######.', '##.#.##.', '#######.', '.#####..', '..#.#...', '........', '........'],
    'cinder': ['.#####..', '#######.', '..###...', '..###...', '.#####..', '#######.', '........', '........'],
    'ashen': ['#.....#.', '##...##.', '###.###.', '.#####..', '..###...', '...#....', '........', '........'],
    'penitent': ['..###...', '.#...#..', '#..#..#.', '#.###.#.', '#..#..#.', '.#...#..', '..###...', '........'],
}


def sign(k):
    S = STY[k]
    wc = wood_colors(S['boards'])
    cl = ramp_of(S['cloth2'])
    im = Image.new('RGBA', (16, 16), rgb(wc[len(wc) // 2]))
    for x in range(16):
        for y in range(16):
            n = hsh(x, y, 6)
            base = wc[len(wc) // 2 - (1 if n > .7 else 0)]
            if x in (0, 15) or y in (0, 15):
                base = wc[1]
            elif x in (1, 14) or y in (1, 14):
                base = wc[-2]
            put(im, x, y, base)
    for j, row in enumerate(EMBL[k]):
        for i, ch in enumerate(row):
            if ch == '#':
                put(im, 4 + i, 4 + j, cl[4])
    for j, row in enumerate(EMBL[k]):
        for i, ch in enumerate(row):
            if ch == '#' and (i == 0 or row[i - 1] != '#' or j == 0 or EMBL[k][j - 1][i] != '#'):
                put(im, 4 + i, 4 + j, cl[5])
    return im


for _k in ORDER:
    GEN[f'salon_{_k}_sign'] = (lambda k=_k: sign(k))


@gen('salon_paper')
def paper():
    P = ['#6a5030', '#9c7c4c', '#c9a96f', '#e8d29a', '#fff4cf']

    def f(x, y):
        n = hsh(x, y, 1)
        return P[3] if n > .12 else P[2] if n > .03 else P[4]
    return tile(f)


@gen('salon_copper')
def copper():
    C = RAMPS['copper']

    def f(x, y):
        v = (.13, .3, .56, .71, .53, .3, .22, .4)[(x + y) % 8]
        return C[int(v * 5.4)]
    return tile(f)


# ------------------------------------------------------------------ model helpers
FULL = {c: [0, 0, 16, 16] for c in 'nsewud'}


def E(f, t, tex, faces='nsewud', uv=None, rot=None, shade=True, emit=0):
    e = dc.E(f, t, tex, faces, uv, rot, shade)
    if emit:
        e['light_emission'] = emit
    return e


def shift(e, dy):
    e = copy.deepcopy(e)
    e['from'][1] += dy
    e['to'][1] += dy
    if 'rotation' in e:
        e['rotation']['origin'][1] += dy
    return e


def _uv(face, f, t, e):
    return list(e['faces'][face].get('uv') or dc.default_uv(face, f, t))


def split_tall(elements):
    """Cut a model drawn 32 pixels tall into the lower and upper block models. Boxes that cross the
    seam are split and their side face uvs are divided at the seam; rotated elements stay whole in
    the half that holds their centre."""
    lo, hi = [], []
    for e in elements:
        f, t = e['from'], e['to']
        if e.get('rotation'):
            (lo if (f[1] + t[1]) / 2 < 16 else hi).append(e if (f[1] + t[1]) / 2 < 16 else shift(e, -16))
            continue
        if t[1] <= 16:
            lo.append(e)
        elif f[1] >= 16:
            hi.append(shift(e, -16))
        else:
            span = t[1] - f[1]
            a, b = copy.deepcopy(e), copy.deepcopy(e)
            a['to'][1] = 16
            b['from'][1] = 16
            for face in list(e['faces']):
                if face == 'up':
                    del a['faces']['up']
                elif face == 'down':
                    del b['faces']['down']
                else:
                    u0, v0, u1, v1 = _uv(face, f, t, e)
                    frac = (t[1] - 16) / span                  # share of the face above the seam
                    vm = v0 + (v1 - v0) * frac
                    b['faces'][face]['uv'] = [u0, v0, u1, vm]
                    a['faces'][face]['uv'] = [u0, vm, u1, v1]
            lo.append(a)
            hi.append(shift(b, -16))
    return lo, hi


# ------------------------------------------------------------------ model builder and registry
class M:
    """A model under construction. Texture keys resolve through the city style map plus extra."""

    def __init__(s, k, lit=True):
        s.k, s.lit = k, lit
        s.S = STY.get(k)
        s.t = style_tex(k) if k else {}
        s.el = []

    def b(s, f, t, tex, faces='nsewud', uv=None, rot=None, shade=True, emit=0):
        s.el.append(E(f, t, tex, faces, uv, rot, shade, emit))
        return s

    def g(s, f, t, faces='nsewud'):
        """Lamp glass: bright and emissive while lit, dark glass otherwise."""
        s.el.append(E(f, t, 'glass' if s.lit else 'dim', faces, {c: [0, 0, 16, 16] for c in faces}, emit=15 if s.lit else 0, shade=not s.lit))
        return s

    def fire(s, f, t, faces='nsew', emit=14):
        """Flames: vanilla campfire fire while lit, nothing when dark."""
        if s.lit:
            s.el.append(E(f, t, 'fire', faces, {c: [0, 0, 16, 16] for c in faces}, emit=emit, shade=False))
        return s

    def tex(s, **kw):
        s.t.update(kw)
        return s

    def post(s, x, z, y0, y1, w, tex, faces='nsewud'):
        h = w / 2
        return s.b((x - h, y0, z - h), (x + h, y1, z + h), tex, faces)

    def legs(s, x0, x1, z0, z1, h, w=2, tex='wood'):
        for x in (x0, x1 - w):
            for z in (z0, z1 - w):
                s.b((x, 0, z), (x + w, h, z + w), tex)
        return s


SPEC = {}
FXN = ('NONE', 'FLAME', 'SOUL', 'INCENSE', 'EMBER', 'WATER', 'BLOOD', 'KEYS', 'CHIME', 'MOTE', 'ROSE', 'FORGE')


def piece(id, name, box, kind='PROP', light=0, seat=0, fx='NONE', tool='axe', recipe=None, ref=None, style=None, flat=None, scale=None, lift=0):
    """Register a block. box is the north facing selection shape in pixels (y up to 32 for tall kinds).
    recipe is (pattern or None, key/ingredients map, count); ref a vanilla block model for the gallery;
    flat names a texture shown flat as the inventory icon (carpets and rugs)."""
    assert fx in FXN, fx

    def deco(fn):
        SPEC[id] = dict(id=id, name=name, box=tuple(box), kind=kind, light=light, seat=seat, fx=fx, tool=tool, recipe=recipe, ref=ref, style=style, flat=flat, fn=fn, scale=scale, lift=lift)
        return fn
    return deco


# ------------------------------------------------------------------ small shared textures
@gen('salon_vine')
def vine():
    G = RAMPS['moss']

    def f(x, y):
        n = vnoise(x, y, 3, 2.0)
        v = int(n * 4.4)
        if hsh(x, y, 7) > .9:
            v += 1
        if (x + y * 2) % 7 == 0:
            v -= 1
        return G[max(0, min(4, v + 1))]
    return tile(f)


@gen('salon_bloom')
def bloom():
    G = RAMPS['moss']
    R = ['#2c0610', '#641024', '#a01a3c', '#dc2c54', '#ff6c8a', '#ffc4cf']

    def f(x, y):
        n = vnoise(x, y, 5, 2.0)
        c = G[max(0, min(4, int(n * 4.4) + 1))]
        for cx, cy in ((3, 3), (11, 5), (6, 11), (13, 13), (2, 10)):
            d = abs(x - cx) + abs(y - cy)
            if d <= 1:
                c = R[5] if d == 0 and cx % 2 else R[4 if d == 0 else 3]
            elif d == 2 and (x + y) % 2 == 0:
                c = R[1]
        return c
    return tile(f)


@gen('salon_vials')
def vials():
    cols = ['#c0182f', '#3fb54a', '#8a3ff0', '#f5a623']
    im = Image.new('RGBA', (16, 16), rgb('#20202c'))
    for i, c in enumerate(cols):
        r = ramp_of(c)
        for y in range(16):
            for x in range(i * 4, i * 4 + 4):
                lv = 3 if x % 4 in (1, 2) else 2
                if y < 3:
                    lv = 5 if x % 4 == 1 else 4
                if y < 1:
                    lv = 1
                put(im, x, y, r[lv + (1 if (x % 4 == 1 and y > 3) else 0)])
        put(im, i * 4, 0, '#3a3a48')
        put(im, i * 4 + 3, 0, '#3a3a48')
    return im


@gen('salon_cork')
def cork():
    C = ['#4a3118', '#6e4a24', '#8d6535', '#aa8048']
    return tile(lambda x, y: C[int(vnoise(x, y, 2, 1.8) * 3.6)])


@gen('salon_globe')
def globe():
    O = ['#0e2a4a', '#16496e', '#2272a0', '#3ea0cc']
    Lc = ['#3f5a2a', '#5b7d38', '#7c9a4c', '#b0a064']
    blobs = [(4, 5, 4.2), (11, 4, 3), (9, 11, 4.2), (14, 13, 2.2), (1, 12, 2.6)]

    def f(x, y):
        n = vnoise(x, y, 5, 3.0)
        for cx, cy, r in blobs:
            d = math.hypot(x - cx, (y - cy) * 1.3) + (n - .5) * 3
            if d < r:
                return Lc[min(3, int((r - d) / r * 4.4))] if d < r - .6 else Lc[0]
        return O[2 + (hsh(x, y, 3) > .85) - (y % 8 == 0)]
    return tile(f)


@gen('salon_map')
def mapimg():
    P = ['#6a5030', '#9c7c4c', '#c9a96f', '#e8d29a', '#fff4cf']
    ink = '#4a2e18'
    im = tile(lambda x, y: P[3] if hsh(x, y, 1) > .1 else P[2])
    for x in range(16):
        put(im, x, 0, P[1])
        put(im, x, 15, P[1])
    for y in range(16):
        put(im, 0, y, P[1])
        put(im, 15, y, P[1])
    for x, y in ((3, 4), (4, 4), (5, 5), (6, 5), (7, 6), (8, 7), (8, 8), (9, 9), (10, 9), (11, 8), (12, 8), (12, 7), (11, 5), (10, 4), (9, 3)):
        put(im, x, y, ink)
    for x, y in ((4, 10), (5, 11), (6, 11), (7, 12), (8, 12)):
        put(im, x, y, '#2272a0')
    for x, y in ((2, 8), (4, 8), (6, 9), (13, 11)):
        put(im, x, y, '#a01a3c')
    put(im, 11, 11, ink), put(im, 12, 11, ink), put(im, 11, 12, ink), put(im, 12, 12, ink)
    return im


@gen('salon_mirror')
def mirror():
    M = ['#223040', '#36506a', '#5a82a0', '#8ab4cc', '#c8e4f0', '#ffffff']

    def f(x, y):
        d = (x + y * .9) % 16
        v = 2 + (1 if d < 7 else 0) + (1 if d < 2 else 0)
        if 5 < d < 7:
            v = 5 if (x + y) % 2 == 0 else 4
        if 10 < d < 11:
            v = 4
        return M[v]
    return tile(f)


@gen('salon_pelt')
def pelt():
    # a wolf pelt: long vertical strands in umber, tan and a few cream tips
    F = ['#2a1a10', '#4a3020', '#6e4a30', '#94693f', '#b88c5c', '#d8b886']

    def f(x, y):
        strand = (x * 3 + (y // 4) * 7) % 5
        n = vnoise(x, y // 2, 6, 2.2)
        v = 1 + int(n * 3.2) + (1 if strand == 0 else 0) - (1 if strand == 3 and y % 4 == 3 else 0)
        if y % 4 == 3 and strand in (1, 2):
            v += 1
        return F[max(0, min(5, v))]
    return tile(f)


@gen('salon_straw')
def straw():
    S = ['#6e5a1c', '#9a8228', '#c4a83c', '#e4cc5c', '#f6e68a']

    def f(x, y):
        v = (x * 2 + (y // 3) * 5) % 7
        n = hsh(x, y // 2, 4)
        return S[(1 if v < 2 else 3 if v > 4 else 2) + (1 if n > .85 else 0)]
    return tile(f)


@gen('salon_coal')
def coal():
    K = ['#08080a', '#141418', '#232329', '#34343c', '#4e4e58']
    return tile(lambda x, y: K[int(vnoise(x, y, 8, 2.0) * 4.2)] if hsh(x, y, 3) > .12 else K[4])


@gen('salon_ingot')
def ingots():
    C = ['#2a0f07', '#803818', '#b05a2a', '#d88446', '#f5b980']
    I = ['#18181c', '#5c5c64', '#8a8a92', '#c0c0c6', '#f4f4f4']
    im = Image.new('RGBA', (16, 16), rgb('#10101a'))
    for y in range(16):
        for x in range(16):
            r = C if y < 8 else I
            lv = 1 + (1 if (x % 8) in (1, 2, 3) else 0) + (1 if (x % 8) == 1 else 0)
            if y % 4 == 0 or x % 8 == 0:
                lv = 0
            elif y % 4 == 1:
                lv = 3
            put(im, x, y, r[min(4, lv)])
    return im


@gen('salon_bark')
def bark():
    B = RAMPS['bark']
    return tile(lambda x, y: B[int(1 + vnoise(x * 3, y, 2, 2.6) * 3.3)])


@gen('salon_stone')
def stone():
    S = ['#2c2a30', '#46434b', '#625e68', '#817c88', '#a29cac']
    return tile(lambda x, y: S[1 + int(vnoise(x, y, 3, 2.2) * 2.6) + (1 if hsh(x, y, 5) > .9 else 0)])


@gen('salon_rune')
def runes():
    S = ['#2c2a30', '#46434b', '#625e68', '#817c88']
    im = tile(lambda x, y: S[1 + int(vnoise(x, y, 3, 2.2) * 2.4)])
    return im


def cloth(k):
    """Woven upholstery in the city's cloth colour: diagonal twill with a tonal stripe."""
    r = ramp_of(STY[k]['cloth'])
    acc = ramp_of(STY[k]['cloth2'])

    def f(x, y):
        t = (x + y) % 4
        v = 3 + (1 if t == 0 else -1 if t == 2 else 0)
        if y % 8 == 0:
            return acc[2 if x % 2 else 3]
        if hsh(x, y, 5) > .92:
            v += 1
        return r[max(0, min(5, v))]
    return tile(f)


for _k in ORDER:
    GEN[f'salon_{_k}_cloth'] = (lambda k=_k: cloth(k))
