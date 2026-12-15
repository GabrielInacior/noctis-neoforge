"""Client and data resources for the trophies, remains, blood and fires in br.noctis.Gore.

Run from the project root: python tools/gore.py [--review]. Writes block textures (16x16 tiles and
32x32 sheets mapped one texel per model pixel), animated pact flames, block and item models,
blockstates, item definitions, loot tables, shaped and shapeless recipes under recipe/gore, the
impaled damage type, English names and the mineable and campfire tags. Lang and tag files are read,
merged and written back so other generators keep their keys. With --review it renders every block
in 3D, its inventory icon and the texture sheets at 1x and 8x beside vanilla references into
docs/gallery/gore-0.3.png. Uses Pillow only; the review needs the vanilla jar built by Gradle.

Light comes from the top left. Every material is a six-step ramp, 0 outline to 5 highlight.
Vanilla textures are referenced, never copied: campfire logs, campfire and fire flames, iron chain,
coarse dirt and hay.
"""
import json
import math
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RES, TEX, rgb
import decor as dc

A = RES / 'assets/noctis'
D = RES / 'data/noctis'
MC = RES / 'data/minecraft/tags/block'
ROOT = Path(__file__).resolve().parents[1]
JAVA = (ROOT / 'src/main/java/br/noctis/Gore.java').read_text(encoding='utf-8')


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


def no(x):
    return 'noctis:' + x


# ------------------------------------------------------------------ palettes
WOOD = ['#1d1812', '#2f271e', '#463a2c', '#5e4e3b', '#79664d', '#968162']        # weathered stake
WHITTLE = ['#4a3a26', '#6c573a', '#8f7650', '#b09668', '#ccb282', '#e3cc9c']     # fresh cut
BLOOD = ['#1a0306', '#38060c', '#5c0b13', '#84101b', '#ab1a24', '#d23a38']
WET = '#f07a6a'
BONE = ['#3b3326', '#6a5d48', '#998a6c', '#c3b493', '#ddd0b0', '#f3ead2']
FUR = ['#17130f', '#2a231c', '#40362b', '#584b3c', '#736250', '#917e67']
MUZ = ['#33271c', '#57452f', '#7d6648', '#a08763', '#bfa680', '#dbc6a0']
PALE = ['#3e3646', '#625870', '#877c93', '#aca2b4', '#cbc3d0', '#e8e2ea']
HAIR = ['#060508', '#100e14', '#1b1721', '#28222f', '#373041', '#4a4256']
GHOUL = ['#161b14', '#283022', '#3f4935', '#58654a', '#738163', '#93a080']
SKIN = ['#3a261c', '#5a3c2d', '#7c5641', '#9b7158', '#b88d72', '#d2ab90']
BEARD = ['#160f0a', '#2a1d14', '#3e2c1f', '#54402e', '#6c5440']
FELT = ['#0b0a0b', '#161314', '#221d1e', '#2f2829', '#3e3536', '#4f4446']
LINEN = ['#6e6a60', '#9a9587', '#c0bba9', '#d9d4c2', '#ece8d8', '#faf8ee']
BRASS = ['#2c1a08', '#563610', '#87591c', '#b6842a', '#e0b44a', '#fff0a6']
IRON = ['#100f12', '#1d1b20', '#2d2a31', '#403b45', '#57515c', '#757079']
RUST = ['#2e1409', '#4c2210', '#6e3417', '#8f4a22', '#b06632']
FLESH = ['#260508', '#460a10', '#6e1219', '#951c24', '#b83a3c', '#d66a62']
FAT = ['#b29a80', '#cdb79c', '#e4d2ba', '#f3e6d2']
PIG = ['#4e2e2a', '#77493f', '#9c6656', '#ba8270', '#d39f8b', '#e8bca8']
STONE = ['#0e0d10', '#19171c', '#252228', '#322e36', '#413c46', '#555059']
WAX = ['#3a070c', '#5e0e16', '#86161f', '#a8222a', '#c8403e', '#e46a5e']
ROPE = ['#2b2014', '#47371f', '#66522e', '#86703f', '#a58d54', '#c2aa6e']
ASH = ['#121112', '#1f1d1e', '#2e2b2b', '#3f3b3a', '#524d4b', '#6a6461']
KIND_RAMPS = {   # metal, enamel band, flame ramp (dark rim to white core)
    'bloodfire': (['#140709', '#24100f', '#3a1a1a', '#552624', '#73332f', '#94473f'], ['#3a0610', '#5e0a18', '#8c1222', '#ba2030'],
                  ['#2c0208', '#6a0612', '#a80e1a', '#e02a2a', '#ff6a54', '#ffd0b8']),
    'moonfire': (['#0c0e14', '#181c26', '#28303e', '#3c4658', '#566278', '#7c89a0'], ['#0e2a4a', '#18447a', '#2c6aaa', '#5aa0d8'],
                 ['#06203a', '#0a4a7a', '#1a86c0', '#4cc4f0', '#a6ecff', '#eefcff']),
    'hunter': (['#1a1208', '#2e2010', '#46321a', '#624826', '#806236', '#a0804a'], ['#5a3a0c', '#8a5c14', '#c08a22', '#f0c040'],
               ['#4a1c02', '#8a3a04', '#c8700a', '#f4ac20', '#ffe070', '#fffbe0']),
}


def grid(rows, legend):
    """List of equal strings to RGBA; '.' is clear."""
    h, w = len(rows), len(rows[0])
    im = Image.new('RGBA', (w, h))
    for y, r in enumerate(rows):
        assert len(r) == w, (rows, y, r)
        for x, k in enumerate(r):
            if k != '.':
                im.putpixel((x, y), rgb(legend[k]))
    return im


def R(*pairs):
    out = {}
    for keys, ramp in pairs:
        for k, c in zip(keys, ramp):
            out[k] = c
    return out


def mirror(rows):
    return [r[::-1] for r in rows]


def hsh(*a):
    """Deterministic 0..1 hash."""
    v = 0
    for x in a:
        v = (v * 1103515245 + int(x) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 0x5bd1e995) & 0xFFFFFFFF
    v ^= v >> 15
    return (v & 0xFFFF) / 65535


def vnoise(x, y, seed, s=3.0):
    """Smooth value noise in 0..1."""
    x, y = x / s, y / s
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hsh(x0, y0, seed), hsh(x0 + 1, y0, seed)
    c, d = hsh(x0, y0 + 1, seed), hsh(x0 + 1, y0 + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def mottle(w, h, seed, lo=2, hi=4, s=2.2, keys='012345'):
    rows = []
    for y in range(h):
        r = ''
        for x in range(w):
            v = vnoise(x, y, seed, s) * .7 + hsh(x, y, seed + 9) * .3
            r += keys[lo + min(hi - lo, int(v * (hi - lo + 1)))]
        rows.append(r)
    return rows


def paint(im, x, y, c, a=255):
    if 0 <= x < im.width and 0 <= y < im.height:
        c = rgb(c) if isinstance(c, str) else c
        im.putpixel((x, y), c[:3] + (a,))


class Sheet:
    """A texture of named regions mapped one texel per model pixel."""

    def __init__(s, name, size=32):
        s.name, s.size = name, size
        s.im = Image.new('RGBA', (size, size))
        s.x = s.y = s.row = 0
        s.reg = {}

    def add(s, key, rows, legend):
        im = rows if isinstance(rows, Image.Image) else grid(rows, legend)
        w, h = im.size
        if s.x + w > s.size:
            s.x, s.y, s.row = 0, s.y + s.row, 0
        assert s.y + h <= s.size, (s.name, key, 'sheet full')
        s.im.paste(im, (s.x, s.y))
        s.reg[key] = (s.x, s.y, w, h)
        s.x += w
        s.row = max(s.row, h)
        return s

    def uv(s, key, flip=False, vflip=False):
        x, y, w, h = s.reg[key]
        k = s.size / 16
        u = [x / k, y / k, (x + w) / k, (y + h) / k]
        if flip:
            u = [u[2], u[1], u[0], u[3]]
        if vflip:
            u = [u[0], u[3], u[2], u[1]]
        return u


FACE = dict(n='north', s='south', e='east', w='west', u='up', d='down')


def E(f, t, tex, faces='nsewud', uv=None, rot=None, shade=True, emit=0):
    e = dc.E(f, t, tex, faces, uv, rot, shade)
    if emit:
        e['light_emission'] = emit
    return e


def SB(f, t, tex, sheet, faces, rot=None, shade=True, emit=0):
    """Box whose faces map to sheet regions. faces: letter -> key, (key, 'flip') or (key, 'v')."""
    dx, dy, dz = (round(t[i] - f[i], 3) for i in range(3))
    dims = dict(n=(dx, dy), s=(dx, dy), e=(dz, dy), w=(dz, dy), u=(dx, dz), d=(dx, dz))
    out = {}
    for c, k in faces.items():
        flip = vflip = False
        if isinstance(k, tuple):
            k, mode = k
            flip, vflip = mode == 'flip', mode == 'v'
        x, y, w, h = sheet.reg[k]
        assert (w, h) == tuple(int(v) for v in dims[c]), (sheet.name, k, c, (w, h), dims[c])
        out[FACE[c]] = dict(texture='#' + tex, uv=sheet.uv(k, flip, vflip))
    e = {'from': list(f), 'to': list(t), 'faces': out}
    if rot:
        e['rotation'] = dict(axis=rot[0], angle=rot[1], origin=list(rot[2]))
    if not shade:
        e['shade'] = False
    if emit:
        e['light_emission'] = emit
    return e


def tile(fn, seed=0):
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            c = fn(x, y, seed)
            if c:
                im.putpixel((x, y), rgb(c) if isinstance(c, str) else c)
    return im


# ------------------------------------------------------------------ tiled materials
def wood_tex(blood=False, charred=False):
    """Weathered stake: long vertical grain, a few dark checks, optional blood run from the top."""
    im = Image.new('RGBA', (16, 16))
    for x in range(16):
        streak = hsh(x, 3) > .62
        for y in range(16):
            v = math.sin(x * 2.1 + math.sin(y * .45 + x) * .8)
            lv = 3 + (1 if v > .7 else -1 if v < -.6 else 0)
            if streak and (y + x * 5) % 11 < 4:
                lv = max(1, lv - 1)
            if x % 4 == 0 and hsh(x, y // 3, 5) > .7:
                lv = 1
            c = WOOD[lv]
            if charred and y > 6:
                k = (y - 6) / 9
                if hsh(x, y, 2) < k * .9:
                    c = ASH[1 + int(hsh(x, y, 4) * 2)]
                if hsh(x, y, 6) < k * .12:
                    c = ['#c8501a', '#f08a2a'][int(hsh(x, y) * 2)]
            im.putpixel((x, y), rgb(c))
    if blood:
        for x in range(16):
            n = int(2 + hsh(x, 11) * 5) if hsh(x, 17) > .3 else int(hsh(x, 19) * 2)
            if x % 5 == 2:
                n += 3
            for y in range(n):
                lv = 4 if y == 0 else 3 if y < n - 2 else 2
                if x % 4 == 1:
                    lv = min(5, lv + 1)
                paint(im, x, y, BLOOD[lv])
            if n > 2:
                paint(im, x, n, BLOOD[1])
            if n > 4 and x % 3 == 0:
                paint(im, x, 1, WET)
    return im


def whittle_tex(blood=False):
    """Knife facets on a sharpened point: pale diagonal planes split by dark cuts."""
    def f(x, y, s):
        u = (x + y * 2) % 7
        lv = 4 if u < 3 else 3 if u < 5 else 2
        if u == 6:
            lv = 1
        if blood and y < 6 and hsh(x, y, 3) < (6 - y) / 6:
            return BLOOD[3 if (x + y) % 3 else 4]
        return WHITTLE[lv]
    return tile(f)


def bone_tex(charred=False):
    """Bone for limbs and logs: soft lengthwise shading, pores, a hairline crack."""
    def f(x, y, s):
        v = vnoise(x, y * .4, 21, 2.5)
        lv = 3 if v < .35 else 4 if v < .8 else 5
        if x in (0, 15):
            lv = 2
        if hsh(x, y, 7) > .93:
            lv = 2
        if (x == 9 and 3 <= y <= 7) or (x == 10 and 7 <= y <= 9):
            lv = 2
        c = BONE[lv]
        if charred:
            d = min(y, 15 - y)
            if d < 4 and hsh(x, y, 8) < (4 - d) / 4.5:
                c = ASH[2 + int(hsh(x, y, 9) * 2)] if d < 2 else '#5a4a38'
        return c
    return tile(f)


def iron_tex():
    """Wrought iron: hammered dark plates, rivets and rust blooms."""
    def f(x, y, s):
        v = vnoise(x, y, 31, 3)
        lv = 2 if v < .4 else 3 if v < .78 else 4
        if (x % 8 == 1 and y % 8 == 1):
            return IRON[5]
        if (x % 8 == 2 and y % 8 == 2):
            return IRON[1]
        r = vnoise(x, y, 77, 2.5)
        if r > .8:
            return RUST[1 + int(hsh(x, y) * 2)]
        if r > .76:
            return RUST[0]
        return IRON[lv]
    return tile(f)


def rope_tex():
    """Twisted hemp: diagonal strands."""
    def f(x, y, s):
        u = (x + y) % 4
        return ROPE[[4, 3, 2, 1][u]] if hsh(x, y, 5) > .08 else ROPE[5]
    return tile(f)


def flesh_tex():
    """Raw muscle with white marbling and darker clotted edges."""
    def f(x, y, s):
        v = vnoise(x, y, 41, 2.6)
        m = abs(math.sin((x * .7 + y * 1.3) + vnoise(x, y, 43, 4) * 4))
        if m < .12:
            return FAT[1 + int(hsh(x, y) * 2)]
        lv = 2 if v < .35 else 3 if v < .7 else 4
        if hsh(x, y, 47) > .94:
            lv = 5
        return FLESH[lv]
    return tile(f)


def blood_tex():
    """Thick blood for drips and bloody faces: deep red with wet highlights."""
    def f(x, y, s):
        v = vnoise(x, y, 51, 3)
        lv = 2 if v < .35 else 3 if v < .75 else 4
        if hsh(x, y, 53) > .95:
            return WET
        return BLOOD[lv]
    return tile(f)


def ash_tex(kind=None):
    """Bed of coals: ash, cinders and, when lit, a glow in the pact colour."""
    fl = KIND_RAMPS[kind][2] if kind else None

    def f(x, y, s):
        v = vnoise(x, y, 61, 2)
        c = ASH[1 + int(v * 3)]
        if hsh(x, y, 62) > .86:
            c = ASH[4]
        if fl:
            g = vnoise(x, y, 63, 2.2)
            if g > .55:
                c = fl[2 + min(3, int((g - .55) * 9))]
            elif g > .45:
                c = fl[1]
        return c
    return tile(f)


def splatter(seed, pool=False):
    """Floor stain. pool: one large glossy puddle; otherwise a burst with droplets and streaks."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    cx, cy = 7.5 + rnd.uniform(-1.5, 1.5), 7.5 + rnd.uniform(-1.5, 1.5)
    lobes = [(rnd.uniform(0, 6.3), rnd.uniform(.6, 1.0)) for _ in range(5)]
    base = 5.8 if pool else 3.2

    def radius(a):
        r = base
        for ang, k in lobes:
            r += (1.6 if pool else 2.4) * k * max(0, math.cos(a - ang)) ** (6 if pool else 10)
        return r
    for y in range(16):
        for x in range(16):
            dx, dy = x + .5 - cx, y + .5 - cy
            d, a = math.hypot(dx, dy), math.atan2(dy, dx)
            r = radius(a)
            if d < r:
                e = r - d
                lv = 1 if e < 1 else 2 if e < 2.2 else 3
                if pool and e > 3.5:
                    lv = 2
                im.putpixel((x, y), rgb(BLOOD[lv]) if not pool else rgb(BLOOD[lv])[:3] + (232,))
    # droplets thrown along the lobes
    if not pool:
        for ang, k in lobes:
            for i in range(3):
                d = radius(ang) + 1.5 + i * 1.6 + rnd.uniform(0, 1)
                x, y = int(cx + math.cos(ang) * d), int(cy + math.sin(ang) * d)
                if 0 <= x < 16 and 0 <= y < 16:
                    im.putpixel((x, y), rgb(BLOOD[2 if i else 3]))
        for _ in range(5):
            x, y = rnd.randrange(16), rnd.randrange(16)
            if im.getpixel((x, y))[3] == 0:
                im.putpixel((x, y), rgb(BLOOD[2]))
    # wet highlights on the thickest part, top-left
    for y in range(16):
        for x in range(16):
            p = im.getpixel((x, y))
            if p[3] and x + 1 < 16 and y + 1 < 16:
                inner = all(im.getpixel((x + i, y + j))[3] for i, j in [(-1, 0), (0, -1), (1, 0), (0, 1)] if 0 <= x + i < 16 and 0 <= y + j < 16)
                if inner and hsh(x, y, seed) > (.86 if pool else .93) and (x + y) < 20:
                    im.putpixel((x, y), rgb(BLOOD[4])[:3] + (p[3],))
    if pool:
        for x, y in [(int(cx) - 2, int(cy) - 2), (int(cx) - 1, int(cy) - 2), (int(cx) - 2, int(cy) - 1), (int(cx) + 2, int(cy) + 1)]:
            if 0 <= x < 16 and 0 <= y < 16 and im.getpixel((x, y))[3]:
                im.putpixel((x, y), rgb(WET)[:3] + (240,))
    return im


def drip_tex(seed):
    """Wall smear: a bloody hand-wide wipe at the top, runs of different length below."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    top = 1 + rnd.randrange(3)
    for x in range(1, 15):
        h0 = top + int(vnoise(x, 0, seed, 2) * 3)
        for y in range(top, h0 + 2):
            im.putpixel((x, y), rgb(BLOOD[3 if y < h0 else 2]))
        if hsh(x, seed) > .45:
            n = h0 + 2 + int(hsh(x, seed, 3) * (12 - h0))
            for y in range(h0 + 2, min(16, n)):
                im.putpixel((x, y), rgb(BLOOD[2 if y < n - 1 else 3]))
            if n < 16:
                im.putpixel((x, n), rgb(BLOOD[4]))
                if n + 1 < 16:
                    im.putpixel((x, n + 1), rgb(BLOOD[1]))
    for x in range(2, 14, 3):
        im.putpixel((x, top), rgb(BLOOD[4]))
    im.putpixel((4, top + 1), rgb(WET))
    return im


def flame_frames(ramp, n=16, seed=0):
    """Vanilla-style tongue of fire: wide at the base, licking tips, hotter core, 16 frames."""
    frames = []
    for f in range(n):
        t = f / n * math.tau
        im = Image.new('RGBA', (16, 16))
        for y in range(16):
            h = (15 - y) / 15
            sway = math.sin(h * 4.2 - t * 2 + seed) * 1.2 * h + math.sin(h * 9 + t * 3) * .45 * h
            half = 6.6 * (1 - h) ** .85 + .5
            half += (vnoise(y * 1.0, f * 2.3, seed + 3, 1.6) - .5) * 2.0 * h
            cx = 7.5 + sway
            for x in range(16):
                d = abs(x + .5 - cx)
                tongue = vnoise(x * 1.5, y * 1.2 + f * 2.1, seed + 7, 1.7)
                edge = half - d + (tongue - .5) * 4.2 * h
                if edge <= 0:
                    continue
                heat = (1 - h) * 1.7 + edge * .5
                lv = 1 if edge < 1 else max(2, min(5, int(1 + heat)))
                if lv == 5 and (h > .28 or edge < 3):
                    lv = 4
                if lv == 4 and h > .62:
                    lv = 3
                im.putpixel((x, y), rgb(ramp[lv]))
        for _ in range(2):   # rising sparks
            x = int(hsh(f, _, seed) * 12) + 2
            y = int((hsh(_, seed) * 16 - f * 1.5) % 7)
            if im.getpixel((x, y))[3] == 0:
                im.putpixel((x, y), rgb(ramp[2]))
        frames.append(im)
    return frames


# ------------------------------------------------------------------ head sheets
EYE = '#d8aa3a'
GUM = '#7a1a22'
TONGUE = '#b05060'
FANG = '#eee6cc'
FANGS = '#b8ab8c'


def werewolf_sheet():
    lg = R(('012345', FUR), ('abcdef', MUZ), ('rRs', [BLOOD[3], BLOOD[1], BLOOD[4]]))
    lg.update(E_=EYE, e=EYE, E='#8a5a12', p='#0c0907', n='#0d0a09', w=FANG, W=FANGS, g=GUM, t=TONGUE, i='#5c3a34', f=FLESH[3], F=FLESH[2], b=BONE[4])
    s = Sheet('gore_werewolf_head')
    s.add('front', ['34544543',
                    '44333344',
                    '32111123',
                    '2Ee11eE2',
                    '31122113',
                    '432aa234',
                    '53abba35',
                    '4abccba4'], lg)
    s.add('side', ['44543343',
                   '34443434',
                   '33433322',
                   '343332E2',
                   '23333212',
                   '34433a23',
                   '23443ab3',
                   '12344bc4'], lg)
    s.add('top', ['33444433',
                  '34555543',
                  '45544554',
                  '45444454',
                  '44544544',
                  '34444443',
                  '34433443',
                  '23333332'], lg)
    s.add('back', ['34444443',
                   '45455454',
                   '44544544',
                   '34444443',
                   '34433443',
                   '23333332',
                   '22333322',
                   '12222221'], lg)
    s.add('bottom', ['12222221', '22333322', '23222232', '22222222', '23222232', '22333322', '12aaaa21', '1abbba21'], lg)
    # snout 4x3x4, jaw 4x1x4, ears 2x3x1, ruff 6x2x6
    s.add('sn_n', ['anna', 'bccb', 'wccw'], lg)
    s.add('sn_u', ['anna', 'bccb', '3bb3', '3443'], lg)
    s.add('sn_e', ['33bb', '3bcb', 'ggWw'], lg)
    s.add('sn_d', ['gggg', 'wggw', 'wggw', 'wwww'], lg)
    s.add('sn_s', ['3333', '3333', '2222'], lg)
    s.add('jaw_u', ['wttw', 'gttg', 'gttg', 'gggg'], lg)
    s.add('jaw_n', ['WaaW'], lg)
    s.add('jaw_e', ['3aab'], lg)
    s.add('jaw_d', ['2aa2', '2ab2', '2ab2', '2222'], lg)
    s.add('ear_n', ['.4', '4i', '3i'], lg)
    s.add('ear_s', ['4.', '44', '33'], lg)
    s.add('ear_u', ['.4'], lg)
    s.add('ear_i', ['4', '4', '3'], lg)
    s.add('ear_o', ['.', '4', '3'], lg)
    s.add('ruff_side', ['343434', 'rs3r3R'], lg)
    s.add('ruff_d', ['RrrrrR', 'rfFFfr', 'rFbbFr', 'rFbbFr', 'rfFFfr', 'RrrrrR'], lg)
    return s


def vampire_sheet():
    lg = R(('012345', PALE), ('hHkK', HAIR[1:5]), ('rRs', [BLOOD[3], BLOOD[1], BLOOD[4]]))
    lg.update(e='#ff2a32', E='#7a0a14', m='#1e060c', l='#4e1622', w=FANG, f=FLESH[3], F=FLESH[2], b=BONE[4], c='#14080c', C='#5a0e1a')
    s = Sheet('gore_vampire_head')
    s.add('front', ['hHkHHkHh',
                    'hh4hh4hh',
                    '34444443',
                    '3hh33hh3',
                    '3Ee44eE3',
                    '34435443',
                    '3lwmmwl3',
                    '23r44s32'], lg)
    s.add('side', ['hHkHHkHh',
                   'hHHkhhh4',
                   'hhHh4444',
                   'hHh44443',
                   'hh444443',
                   'hh444434',
                   'h4444343',
                   '34433433'], lg)
    s.add('top', ['hhHkkHhh',
                  'hHkKKkHh',
                  'hHkKkkHh',
                  'hHkkKkHh',
                  'hhHkkHhh',
                  'hhHkkHhh',
                  'hhhHHhhh',
                  'hhhhhhhh'], lg)
    s.add('back', ['hhHkkHhh', 'hHkKkkHh', 'hhHkkHhh', 'hhHkkHhh', 'hhhHHhhh', 'hhhhhhhh', 'h3hhhh3h', '33433433'], lg)
    s.add('bottom', ['22222222', '23333332', '23333332', '23333332', '23333332', '23333332', '2333r332', '223rr322'], lg)
    s.add('ear_o', ['.4', '44', '34'], lg)
    s.add('ear_s', ['4', '4', '3'], lg)
    s.add('ear_n', ['.', '4', '3'], lg)
    s.add('ear_u', ['.', '4'], lg)
    # neck 4x2x4 with a black and crimson collar band
    s.add('neck', ['3r43', 'cCCc'], lg)
    s.add('neck_d', ['RrrR', 'rbbr', 'rbbr', 'RrrR'], lg)
    return s


def ghoul_sheet():
    lg = R(('012345', GHOUL), ('rRs', [BLOOD[3], BLOOD[1], BLOOD[4]]), ('v', ['#2c3a24']))
    lg.update(o='#050605', g='#d6f08a', t='#d8cfa4', T='#9a8f66', m='#120806', B=BONE[4], b=BONE[3], f=FLESH[3], F=FLESH[2])
    s = Sheet('gore_ghoul_head')
    s.add('front', ['34433443',
                    '43344334',
                    '2oo33oo2',
                    '2og33go2',
                    '32233223',
                    '333oo333',
                    '2tTtTtT2',
                    '2mmmmmm2'], lg)
    side = mottle(8, 8, 3, 2, 4)
    side[3] = side[3][:6] + 'oo'
    side[6] = side[6][:6] + 'tm'
    side[7] = side[7][:6] + 'mm'
    s.add('side', side, lg)
    top = mottle(8, 8, 5, 2, 4)
    top[2] = top[2][:3] + 'BBb' + top[2][6:]
    top[3] = top[3][:2] + 'vBBbv' + top[3][7:]
    s.add('top', top, lg)
    back = mottle(8, 8, 7, 1, 4)
    back[2] = back[2][:2] + 'vv' + back[2][4:]
    s.add('back', back, lg)
    s.add('bottom', mottle(8, 8, 8, 1, 3), lg)
    s.add('jaw_n', ['tTtTtT', '322223'], lg)
    s.add('jaw_u', ['tTtTtT', 'tmmmmt', 'tmrrmt', 'tmmmmt', 'mmmmmm'], lg)
    s.add('jaw_e', ['33333', '22222'], lg)
    s.add('jaw_d', mottle(6, 5, 9, 1, 3), lg)
    s.add('ear_o', ['..4', '.43', '432'], lg)
    s.add('ear_s', ['4', '3', '2'], lg)
    s.add('ear_n', ['.', '.', '3'], lg)
    s.add('ear_u', ['.', '.', '4'], lg)
    s.add('neck', ['3r23', 'RrrR'], lg)
    s.add('neck_d', ['RrrR', 'rbbr', 'rbbr', 'RrrR'], lg)
    return s


def hunter_sheet():
    lg = R(('012345', SKIN), ('bBcC', BEARD[1:5]), ('rRs', [BLOOD[3], BLOOD[1], BLOOD[4]]), ('hHkK', FELT[1:5]))
    lg.update(w='#d8d2c0', i='#2a2a34', x='#2a1810', m='#1c0a08', l=LINEN[4], L=LINEN[2], G=BRASS[4], g=BRASS[2], j='#3a2414', f=FLESH[3], F=FLESH[2], q=BONE[4])
    s = Sheet('gore_hunter_head', 64)
    s.add('front', ['12222221',
                    '23333332',
                    '3xx33xx3',
                    '3wi34iw3',
                    '33345333',
                    '3bBccBb3',
                    'bBmmmmBb',
                    'bBbBBbBb'], lg)
    s.add('side', ['bbbb2222',
                   'bBb23333',
                   'bb233333',
                   'bb22332w',
                   'bb223333',
                   'b2333bB3',
                   'b333bBcB',
                   '2333bBbB'], lg)
    s.add('top', ['bbbbbbbb'] * 8, lg)
    s.add('back', ['bBbbbbBb', 'bbBbbBbb', 'bBbbbbBb', 'bbbBBbbb', 'bBbbbbBb', 'bbbbbbbb', '2bbbbbb2', '23333332'], lg)
    s.add('bottom', ['22222222', '23333332', '23rr3332', '233r3332', '23333332', '2bbbbbb2', 'bBbbbbBb', 'bBbBBbBb'], lg)
    # capotain hat: crown 8x4x8, brim 12x1x12, puritan collar 8x1x8
    s.add('crown_n', ['hHhhhhHh', 'hhHhhHhh', 'hhhhhhhh', 'jjjGGjjj'], lg)
    s.add('crown_s', ['hHhhhhHh', 'hhHhhHhh', 'hhhhhhhh', 'jjjjjjjj'], lg)
    s.add('crown_u', ['hhhhhhhh', 'hkkkkkkh', 'hkKKKKkh', 'hkKkkKkh', 'hkKkkKkh', 'hkKKKKkh', 'hkkkkkkh', 'hhhhhhhh'], lg)
    s.add('brim_side', ['hHhhhHhhhHhh'], lg)
    s.add('brim_u', ['hhhhhhhhhhhh', 'hkkkkkkkkkkh', 'hkKkkkkkkKkh', 'hkkKkkkkKkkh',
                     'hkkk....kkkh', 'hkkk....kkkh', 'hkkk....kkkh', 'hkkk....kkkh',
                     'hkkKkkkkKkkh', 'hkKkkkkkkKkh', 'hkkkkkkkkkkh', 'hhhhhhhhhhhh'], lg)
    s.add('brim_d', ['hhhhhhhhhhhh'] * 12, lg)
    s.add('collar_n', ['lLlllLll'], lg)
    s.add('collar_u', ['lllllll.', 'llllllll', 'll....ll', 'll....ll', 'll....ll', 'll....ll', 'llllllll', '.lllllll'], lg)
    s.add('collar_d', ['LLLLLLLL'] * 8, lg)
    s.add('neck', ['3r43', 'RrrR'], lg)
    s.add('neck_d', ['RrrR', 'rqqr', 'rqqr', 'RrrR'], lg)
    return s


def skull_sheet():
    """Human skull 7x6x7 with a loose 5x2x4 jaw, and a small 5x4x5 skull for skeletons."""
    lg = R(('012345', BONE))
    lg.update(o='#120e08', O='#2e2418', n='#241c12', t='#e8dfc4', T='#8a7c5e', c='#5e5240')
    s = Sheet('gore_skull')
    s.add('front', ['3455543',
                    '4445444',
                    '4oo4oo4',
                    '3oO3Oo3',
                    '443n344',
                    '3tTtTt3'], lg)
    s.add('side', ['3445543', '3444544', '2344444', '2334443', '2233433', '.22333O'], lg)
    s.add('top', ['3444443', '4455544', '445c544', '4455c44', '4454544', '3444443', '2333332'], lg)
    s.add('back', ['3444443', '4445444', '4444444', '3444443', '2344432', '.22222.'], lg)
    s.add('bottom', ['2222222', '2333332', '2311132', '2310132', '2311132', '23ooo32', '2tttt32'], lg)
    s.add('jaw_n', ['tTtTt', '34443'], lg)
    s.add('jaw_u', ['tTtTt', 'tOOOt', 'tOOOt', '33333'], lg)
    s.add('jaw_e', ['3333', '2233'], lg)
    s.add('jaw_d', ['33333', '34443', '34443', '23332'], lg)
    # small skull for skeletons
    s.add('s_front', ['34543', '4o4o4', '34n43', '3tTt3'], lg)
    s.add('s_side', ['34443', '34444', '23443', '.2333'], lg)
    s.add('s_top', ['34443', '44544', '445c4', '44444', '23332'], lg)
    s.add('s_back', ['34443', '44444', '34443', '.222.'], lg)
    s.add('s_bottom', ['22222', '23332', '23o32', '23332', '2ttt2'], lg)
    return s


def skeleton_sheet():
    """Ribcage, pelvis and vertebrae for the skeleton props (16x16)."""
    lg = R(('012345', BONE))
    lg.update(o='#1a140c')
    s = Sheet('gore_skeleton', 16)
    s.add('rib_n', ['44544', '3.4.3', '44544', '3.4.3', '34443'], lg)   # front: sternum and ribs
    s.add('rib_e', ['454', '...', '444', '...', '343'], lg)              # side: rib arcs
    s.add('rib_s', ['3.4.3', '3.4.3', '3.5.3', '3.4.3', '3.4.3'], lg)   # back: spine and rib heads
    s.add('rib_u', ['44544', '4...4', '34543'], lg)                      # shoulders
    s.add('pelvis_n', ['44.44', '34543', '.3.3.'], lg)
    s.add('pelvis_e', ['343', '444', '.33'], lg)
    s.add('pelvis_u', ['34.43', '4o4o4', '34443'], lg)
    s.add('spine', ['5', '3', '4', '2', '5', '3', '4', '2'], lg)
    return s


def meat_sheet():
    """Hanging boar carcass: haunches, split belly with ribs, scalded hide, hooves, a neck stump."""
    lg = R(('012345', PIG), ('fFgGhH', FLESH), ('wWx', FAT[:3]), ('rRs', [BLOOD[3], BLOOD[1], BLOOD[4]]))
    lg.update(b=BONE[4], B=BONE[3], k='#1c1410', K='#3a2c22', o=BONE[2])
    s = Sheet('gore_carcass')
    s.add('haunch_n', ['xwwwwx', 'wgGGgw', 'xgHHgx'], lg)
    s.add('haunch_s', ['434434', '343343', '334433'], lg)
    s.add('haunch_e', ['4343', '3434', '2333'], lg)
    s.add('haunch_u', ['xwwwwx', 'wgrrgw', 'wgrrgw', 'xwwwwx'], lg)
    s.add('belly', ['wHbHw', 'gBgBg', 'bHbGb', 'gBgBg'], lg)
    s.add('hide_s', ['34434', '43343', '34333', '23332'], lg)
    s.add('hide_e', ['3443', '4334', '3343', '2333'], lg)
    s.add('torso_d', ['33332', '3hhh3', '23332', '33333'], lg)
    s.add('stump_n', ['3443', 'rRrR'], lg)
    s.add('stump_e', ['343', 'rRr'], lg)
    s.add('stump_d', ['rGGr', 'GbbG', 'rGGR'], lg)
    s.add('leg_side', ['k', '4', '3', '3', '4'], lg)
    s.add('hoof', ['k'], lg)
    return s


def altar_sheet():
    """Sacrificial altar: a carved ring channel brimming with blood, runs over the edge."""
    lg = R(('012345', STONE), ('rRsS', [BLOOD[3], BLOOD[1], BLOOD[4], BLOOD[2]]))
    lg.update(w=WET, g=BRASS[3])
    s = Sheet('gore_altar', 32)
    top = []
    for y in range(16):
        r = ''
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            v = hsh(x, y, 71)
            k = '4' if v > .7 else '3'
            if x in (0, 15) or y in (0, 15):
                k = '5' if (x == 0 or y == 0) else '2'
            if 4.6 < d < 6.1:
                k = 'r' if v > .25 else 's'
                if d < 5.0:
                    k = '1'
            if d < 2.4:
                k = 'r' if d > 1 else 's'
            if abs(x - 7.5) < 1 and 2.4 <= d <= 5 and y > 7:
                k = 'r'
            if abs(x - 7.5) < 1 and y > 13:
                k = 'r'
            r += k
        top.append(r)
    top[6] = top[6][:6] + 'w' + top[6][7:]
    s.add('top', top, lg)
    s.add('lip_n', ['5444454444445445', '3RrSrr3332rrrS33'], lg)
    s.add('lip_e', ['5444454444445445', '3333233332333323'], lg)
    body = []
    for y in range(4):
        r = ''
        for x in range(12):
            k = '3' if (x // 4 + y // 2) % 2 else '2'
            if y % 2 == 1 and x % 4 == 0:
                k = '1'
            if x in (5, 6) and y < 3:
                k = 'r' if y < 2 else 'R'
            r += k
        body.append(r)
    s.add('body_n', body, lg)
    s.add('body_e', [r.replace('r', '3').replace('R', '2') for r in body], lg)
    s.add('base', ['44544454445444', '23332223332223'], lg)
    s.add('base_u', ['3' * 14] * 1, lg)
    return s


# ------------------------------------------------------------------ textures written by this script
SHEETS = {}


def build_textures():
    tex = {
        'gore_stake': wood_tex(),
        'gore_pike_pole': wood_tex(blood=True),
        'gore_stake_charred': wood_tex(charred=True),
        'gore_whittled': whittle_tex(),
        'gore_whittled_bloody': whittle_tex(True),
        'gore_bone': bone_tex(),
        'gore_bone_charred': bone_tex(True),
        'gore_iron': iron_tex(),
        'gore_rope': rope_tex(),
        'gore_flesh': flesh_tex(),
        'gore_blood': blood_tex(),
        'gore_ash': ash_tex(),
        'gore_wax': tile(lambda x, y, s: WAX[3 if x % 4 else 2] if y > 1 else WAX[4]),
    }
    for i in range(4):
        tex[f'gore_blood_splatter_{i}'] = splatter(100 + i * 7)
    for i in range(2):
        tex[f'gore_blood_pool_{i}'] = splatter(200 + i * 11, pool=True)
        tex[f'gore_blood_drip_{i}'] = drip_tex(300 + i * 13)
    for kind, (metal, band, fl) in KIND_RAMPS.items():
        tex[f'gore_{kind}_coals'] = ash_tex(kind)
        tex[f'gore_{kind}_metal'] = brazier_metal(kind)
    for f in (werewolf_sheet, vampire_sheet, ghoul_sheet, hunter_sheet, skull_sheet, skeleton_sheet, meat_sheet, altar_sheet):
        sh = f()
        SHEETS[sh.name] = sh
        tex[sh.name] = sh.im
    return tex


def brazier_metal(kind):
    """Bowl metal: dark forged body, an enamel band in the pact colour, rivets, a lit rim."""
    metal, band, fl = KIND_RAMPS[kind]

    def f(x, y, s):
        v = vnoise(x, y, 81, 3)
        c = metal[2 if v < .45 else 3]
        if y in (0,):
            c = metal[5]
        elif y == 1:
            c = metal[4]
        elif 4 <= y <= 6:
            c = band[2 if y == 5 else 1]
            if y == 5 and x % 4 == 1:
                c = band[3]
            if kind == 'hunter' and y == 5 and x % 8 == 5:
                c = '#fff4c0'
            if kind == 'moonfire' and y == 5 and x % 8 == 3:
                c = '#e6f6ff'
        elif y == 7:
            c = metal[1]
        elif y == 3:
            c = metal[4]
        if y in (9, 13) and x % 5 == 2:
            c = metal[5]
        if y == 15:
            c = metal[1]
        return c
    return tile(f)


def write_anim(name, frames, frametime=2):
    strip = Image.new('RGBA', (16, 16 * len(frames)))
    for i, fr in enumerate(frames):
        strip.paste(fr, (0, i * 16))
    p = TEX / 'block' / (name + '.png')
    p.parent.mkdir(parents=True, exist_ok=True)
    strip.save(p)
    p.with_suffix('.png.mcmeta').write_text(json.dumps({'animation': {'frametime': frametime}}), encoding='utf-8')


def specular(im, emit, smooth=60, f0=10):
    out = Image.new('RGBA', im.size)
    for y in range(im.height):
        for x in range(im.width):
            c = im.getpixel((x, y))
            out.putpixel((x, y), (smooth if c[3] else 0, f0, 0, max(0, min(254, emit(c))) if c[3] else 0))
    return out


# ------------------------------------------------------------------ geometry helpers
def chain(x, z, y0, y1):
    """Vanilla iron chain planes between y0 and y1 (both crossed at 45 degrees)."""
    h = y1 - y0
    uv1, uv2 = [0, 16 - h, 3, 16], [3, 16 - h, 6, 16]
    return [E((x - 1.5, y0, z), (x + 1.5, y1, z), 'chain', 'ns', uv=dict(n=uv1, s=uv1), rot=('y', 45, (x, y0, z))),
            E((x, y0, z - 1.5), (x, y1, z + 1.5), 'chain', 'ew', uv=dict(e=uv2, w=uv2), rot=('y', 45, (x, y0, z)))]


def pole(x0, z0, y0, y1, w=2, tex='pole'):
    """Square pole whose four faces use different columns of the wood tile, top at row 0."""
    h = y1 - y0
    uv = {c: [u, 0, u + w, h] for c, u in zip('nesw', (0, 4, 9, 13))}
    return E((x0, y0, z0), (x0 + w, y1, z0 + w), tex, 'nsewd', uv=uv)


def mound():
    return [E((5.5, 0, 5.5), (10.5, 1, 10.5), 'dirt', 'nsewu', uv={c: [5, 0, 10, 1] for c in 'nsew'}),
            E((6.5, 1, 6.5), (9.5, 1.5, 9.5), 'dirt', 'nsewu', uv={c: [6, 3, 9, 3.5] for c in 'nsew'})]


def flames(tex, x0, x1, y0, y1, emit=15, both=True):
    """Two crossed fire planes like the vanilla campfire, rotated 45 degrees about the centre."""
    c = (x0 + x1) / 2
    uv = [0, 0, 16, 16]
    out = [E((x0, y0, c), (x1, y1, c), tex, 'ns', uv=dict(n=uv, s=uv), rot=('y', 45, (8, 8, 8)), shade=False, emit=emit),
           E((c, y0, x0), (c, y1, x1), tex, 'ew', uv=dict(e=uv, w=uv), rot=('y', 45, (8, 8, 8)), shade=False, emit=emit)]
    return out


def ring_flames(tex, lo, hi, y0, y1, lean=22.5, emit=15):
    """Four sheets of fire standing on the edges of a square and leaning in, like vanilla fire sides."""
    uv = [0, 0, 16, 16]
    return [E((lo, y0, lo + .01), (hi, y1, lo + .01), tex, 'ns', uv=dict(n=uv, s=uv), rot=('x', lean, (8, y0, lo)), shade=False, emit=emit),
            E((lo, y0, hi - .01), (hi, y1, hi - .01), tex, 'ns', uv=dict(n=uv, s=uv), rot=('x', -lean, (8, y0, hi)), shade=False, emit=emit),
            E((lo + .01, y0, lo), (lo + .01, y1, hi), tex, 'ew', uv=dict(e=uv, w=uv), rot=('z', -lean, (lo, y0, 8)), shade=False, emit=emit),
            E((hi - .01, y0, lo), (hi - .01, y1, hi), tex, 'ew', uv=dict(e=uv, w=uv), rot=('z', lean, (hi, y0, 8)), shade=False, emit=emit)]


def flat_flames(tex, x0, x1, y0, y1, emit=15):
    """Axis-aligned fire planes (fire_0 style) through the centre."""
    c = (x0 + x1) / 2
    uv = [0, 0, 16, 16]
    return [E((x0, y0, c), (x1, y1, c), tex, 'ns', uv=dict(n=uv, s=uv), shade=False, emit=emit),
            E((c, y0, x0), (c, y1, x1), tex, 'ew', uv=dict(e=uv, w=uv), shade=False, emit=emit)]


# ------------------------------------------------------------------ models
POLE_TEX = dict(pole='gore_pike_pole', tip='gore_whittled_bloody', dirt='minecraft:block/coarse_dirt', blood='gore_blood')


def pike_base(top):
    """Bloodied pole from the mound to the neck, and the point bursting through the crown."""
    return [*mound(), pole(7, 7, 0, 14), E((7.5, top, 7.5), (8.5, top + 2.5, 8.5), 'tip', 'nsewu', uv={c: [7, 0, 8, 3] for c in 'nsewu'})]


def werewolf_pike():
    s = SHEETS['gore_werewolf_head']
    h = 'head'
    el = pike_base(23)
    el.append(SB((4, 15, 5), (12, 23, 13), h, s, dict(n='front', s='back', e='side', w=('side', 'flip'), u='top', d='bottom')))
    el.append(SB((6, 16, 1), (10, 19, 5), h, s, dict(n='sn_n', u='sn_u', e='sn_e', w=('sn_e', 'flip'), d='sn_d', s='sn_s')))
    el.append(SB((6, 14, 1.5), (10, 15, 5.5), h, s, dict(n='jaw_n', u='jaw_u', e='jaw_e', w=('jaw_e', 'flip'), d='jaw_d')))
    el.append(SB((4.5, 23, 9), (6.5, 26, 10), h, s, dict(n='ear_n', s='ear_s', u='ear_u', e='ear_i', w='ear_o')))
    el.append(SB((9.5, 23, 9), (11.5, 26, 10), h, s, dict(n=('ear_n', 'flip'), s=('ear_s', 'flip'), u=('ear_u', 'flip'), e='ear_o', w='ear_i')))
    el.append(SB((5, 13, 6), (11, 15, 12), h, s, dict(n='ruff_side', s='ruff_side', e='ruff_side', w='ruff_side', d='ruff_d')))
    # drool of blood from the jaw
    el.append(E((8.5, 12, 2), (9, 14, 2.5), 'blood', 'nsewd'))
    return dict(head='gore_werewolf_head', **POLE_TEX), el


def vampire_pike():
    s = SHEETS['gore_vampire_head']
    h = 'head'
    el = pike_base(23)
    el.append(SB((4, 15, 4), (12, 23, 12), h, s, dict(n='front', s='back', e='side', w=('side', 'flip'), u='top', d='bottom')))
    el.append(SB((3, 18, 7), (4, 21, 9), h, s, dict(w='ear_o', n='ear_n', s='ear_s', u='ear_u')))
    el.append(SB((12, 18, 7), (13, 21, 9), h, s, dict(e=('ear_o', 'flip'), n='ear_n', s='ear_s', u='ear_u')))
    el.append(SB((6, 13, 6), (10, 15, 10), h, s, dict(n='neck', s='neck', e='neck', w='neck', d='neck_d')))
    el.append(E((9.5, 13.5, 3.5), (10, 15, 4), 'blood', 'nsewd'))
    return dict(head='gore_vampire_head', **POLE_TEX), el


def ghoul_pike():
    s = SHEETS['gore_ghoul_head']
    h = 'head'
    el = pike_base(23)
    el.append(SB((4, 15, 4), (12, 23, 12), h, s, dict(n='front', s='back', e='side', w=('side', 'flip'), u='top', d='bottom')))
    el.append(SB((5, 13, 3.5), (11, 15, 8.5), h, s, dict(n='jaw_n', u='jaw_u', e='jaw_e', w=('jaw_e', 'flip'), d='jaw_d')))
    el.append(SB((2, 19, 7), (3, 22, 10), h, s, dict(w=('ear_o', 'flip'), e=('ear_o', 'flip'), n='ear_n', s='ear_s', u='ear_u'),
                 rot=('z', 22.5, (3, 19, 8.5))))
    el.append(SB((13, 19, 7), (14, 22, 10), h, s, dict(e='ear_o', w='ear_o', n='ear_n', s='ear_s', u='ear_u'),
                 rot=('z', -22.5, (13, 19, 8.5))))
    el.append(SB((6, 13, 8.5), (10, 15, 12.5), h, s, dict(n='neck', s='neck', e='neck', w='neck', d='neck_d')))
    return dict(head='gore_ghoul_head', **POLE_TEX), el


def hunter_pike():
    s = SHEETS['gore_hunter_head']
    h = 'head'
    el = pike_base(28)
    el.append(SB((4, 15, 4), (12, 23, 12), h, s, dict(n='front', s='back', e='side', w=('side', 'flip'), u='top', d='bottom')))
    el.append(SB((2, 23, 2), (14, 24, 14), h, s, dict(n='brim_side', s='brim_side', e='brim_side', w='brim_side', u='brim_u', d='brim_d')))
    el.append(SB((4, 24, 4), (12, 28, 12), h, s, dict(n='crown_n', s='crown_s', e='crown_s', w='crown_s', u='crown_u')))
    el.append(SB((4, 14, 4), (12, 15, 12), h, s, dict(n='collar_n', s='collar_n', e='collar_n', w='collar_n', u='collar_u', d='collar_d')))
    el.append(SB((6, 13, 6), (10, 15, 10), h, s, dict(n='neck', s='neck', e='neck', w='neck', d='neck_d')))
    el.append(E((5, 12.5, 5.5), (5.5, 14, 6), 'blood', 'nsewd'))
    return dict(head='gore_hunter_head', **POLE_TEX), el


def skull_pike():
    s = SHEETS['gore_skull']
    h = 'skull'
    el = pike_base(21)
    el.append(SB((4.5, 15, 4.5), (11.5, 21, 11.5), h, s, dict(n='front', s='back', e='side', w=('side', 'flip'), u='top', d='bottom')))
    el.append(SB((5.5, 13, 4.5), (10.5, 15, 8.5), h, s, dict(n='jaw_n', u='jaw_u', e='jaw_e', w=('jaw_e', 'flip'), d='jaw_d'),
                 rot=('x', 22.5, (8, 15, 8.5))))
    el.append(E((7, 12, 8), (9, 14, 10), 'bone', 'nsewd'))
    t = dict(POLE_TEX, skull='gore_skull', bone='gore_bone')
    t['tip'] = 'gore_whittled'
    return t, el


def stake():
    """Three fire-hardened stakes driven into a mound, the tallest leaning at the enemy."""
    el = [E((4.5, 0, 4.5), (11.5, 1, 11.5), 'dirt', 'nsewu', uv={c: [4, 0, 11, 1] for c in 'nsew'}),
          E((5.5, 1, 5.5), (10.5, 2, 10.5), 'dirt', 'nsewu', uv={c: [5, 3, 10, 4] for c in 'nsew'})]

    def one(x, z, h, r, w=2.5):
        a = (16 - w) / 2
        o = [E((x - w / 2, 0, z - w / 2), (x + w / 2, h, z + w / 2), 'wood', 'nsewd', uv={c: [u, 15 - h, u + w, 15] for c, u in zip('nesw', (1, 5, 9, 12))}, rot=r),
             E((x - w / 2 + .5, h, z - w / 2 + .5), (x + w / 2 - .5, h + 3, z + w / 2 - .5), 'tip', 'nsewu', uv={c: [u, 0, u + w - 1, 3] for c, u in zip('nesw', (2, 6, 10, 13))}, rot=r),
             E((x - .5, h + 3, z - .5), (x + .5, h + 5, z + .5), 'tip', 'nsewu', uv={c: [u, 4, u + 1, 6] for c, u in zip('nesw', (3, 7, 11, 14))}, rot=r)]
        return o
    el += one(8.5, 8.5, 10, ('x', -22.5, (8.5, 0, 8.5)), 3)
    el += one(5, 11, 6, ('z', 22.5, (5, 0, 11)))
    el += one(11.5, 11.5, 5, ('z', -22.5, (11.5, 0, 11.5)))
    el.append(E((6.75, 3, 6.75), (10.25, 4.5, 10.25), 'rope', 'nsew', rot=('x', -22.5, (8.5, 0, 8.5))))
    return dict(wood='gore_stake', tip='gore_whittled', rope='gore_rope', dirt='minecraft:block/coarse_dirt'), el


def stake_bundle():
    """Cheval de frise: a rail pierced by crossed sharpened stakes, lashed with rope."""
    el = [E((0, 5, 6.5), (16, 8, 9.5), dict(n='wood', s='wood', e='end', w='end', u='wood', d='wood'), 'nsewud',
            uv=dict(e=[0, 4, 3, 7], w=[0, 4, 3, 7]))]
    for i, x in enumerate((2.5, 8, 13.5)):
        for a in (45, -45):
            el.append(E((x - 1, -1.5, 7), (x + 1, 13.5, 9), 'wood', 'nsewd', uv={c: [u, 0, u + 2, 15] for c, u in zip('nesw', (1, 5, 9, 13))},
                        rot=('x', a, (x, 6.5, 8))))
            el.append(E((x - .75, 13.5, 7.25), (x + .75, 15.5, 8.75), 'tip', 'nsewu', uv={c: [u, 0, u + 1.5, 2] for c, u in zip('nesw', (2, 6, 10, 13))},
                        rot=('x', a, (x, 6.5, 8))))
            el.append(E((x - .25, 15.5, 7.75), (x + .25, 17, 8.25), 'tip', 'nsewu', uv={c: [u, 3, u + .5, 4.5] for c, u in zip('nesw', (3, 7, 11, 14))},
                        rot=('x', a, (x, 6.5, 8))))
        el.append(E((x - 1.25, 4.75, 6.25), (x + 1.25, 8.25, 9.75), 'rope', 'nsewu'))
    return dict(wood='gore_stake', end='minecraft:block/campfire_log', tip='gore_whittled', rope='gore_rope'), el


def small_skull(f, rot=None):
    s = SHEETS['gore_skull']
    x, y, z = f
    return SB((x, y, z), (x + 5, y + 4, z + 5), 'skull', s, dict(n='s_front', s='s_back', e='s_side', w=('s_side', 'flip'), u='s_top', d='s_bottom'), rot=rot)


def ribcage_box(f, rot=None):
    s = SHEETS['gore_skeleton']
    x, y, z = f
    return SB((x, y, z), (x + 5, y + 5, z + 3), 'skel', s, dict(n='rib_n', s='rib_s', e='rib_e', w=('rib_e', 'flip'), u='rib_u'), rot=rot)


def pelvis_box(f, rot=None):
    s = SHEETS['gore_skeleton']
    x, y, z = f
    return SB((x, y, z), (x + 5, y + 3, z + 3), 'skel', s, dict(n='pelvis_n', s='pelvis_n', e='pelvis_e', w=('pelvis_e', 'flip'), u='pelvis_u'), rot=rot)


def bone(f, t, rot=None, knobs=True):
    """A long bone with knuckled ends along its longest axis."""
    el = [E(f, t, 'bone', 'nsewud', rot=rot)]
    if knobs:
        d = [t[i] - f[i] for i in range(3)]
        ax = d.index(max(d))
        for end in (f[ax], t[ax] - 1):
            a, b = list(f), list(t)
            for i in range(3):
                if i == ax:
                    a[i], b[i] = end, end + 1
                else:
                    a[i], b[i] = f[i] - .25, t[i] + .25
            el.append(E(tuple(a), tuple(b), 'bone', 'nsewud', rot=rot))
    return el


SKEL_TEX = dict(skull='gore_skull', skel='gore_skeleton', bone='gore_bone')


def slumped():
    el = [small_skull((5.5, 10.5, 9.5), rot=('z', 22.5, (8, 10.5, 12))),
          ribcage_box((5.5, 5, 10.5)),
          pelvis_box((5.5, 1, 11)),
          E((7.5, 3, 13), (8.5, 5, 14), 'bone', 'nsewu'),
          E((4, 9.5, 11.25), (12, 10.5, 12.25), 'bone', 'nsewud')]
    el += bone((5.5, 1, 4.5), (7, 2.5, 11))
    el += bone((5.75, 0, 0.5), (7.25, 1.5, 5))
    el += bone((9, 1, 4.5), (10.5, 2.5, 11), rot=('y', -22.5, (9.75, 1.75, 11)))
    el += bone((9.5, 0, 0.5), (11, 1.5, 5), rot=('y', -22.5, (9.75, 1.75, 11)))
    el.append(E((5.25, 0, -.5), (7.75, 1, 1), 'bone', 'nsewu'))
    # arms: hanging humeri, forearms resting on the thighs and on the floor
    el += bone((3.75, 4, 11.25), (5.25, 10, 12.75))
    el += bone((4.25, 2.5, 6), (5.75, 4, 11.5))
    el += bone((10.75, 1, 11.25), (12.25, 10, 12.75))
    el += bone((11, 0, 5.5), (12.5, 1.5, 11.5), rot=('y', 22.5, (11.75, .75, 11.5)))
    el.append(E((4, 2, 4.5), (6, 3, 6), 'bone', 'nsewu'))
    return dict(SKEL_TEX), el


def chained():
    """Hung by the wrists from two wall rings: arms straight up, head fallen forward, legs dangling."""
    el = []
    for x in (4.75, 11.25):
        el += [E((x - 2, 14.5, 15), (x + 2, 16, 16), 'iron', 'nsewud'),
               E((x - .5, 15, 14), (x + .5, 16, 15), 'iron', 'nsewud'),
               *chain(x, 14.75, 12.5, 15),
               E((x - 1.25, 11, 12.75), (x + 1.25, 12.5, 15.25), 'iron', 'nsewud')]
        el += bone((x - .75, 8, 13.25), (x + .75, 12, 14.75), knobs=False)
        el.append(E((x - .5, 12.5, 13.5), (x + .5, 13.5, 14.5), 'bone', 'nsewu'))
    el += [small_skull((5.5, 7.5, 10.5), rot=('x', -22.5, (8, 7.5, 13))),
           ribcage_box((5.5, 3, 12)),
           E((4, 7.5, 12.75), (12, 8.5, 13.75), 'bone', 'nsewud'),
           E((7.5, 0, 14), (8.5, 3, 15), 'bone', 'nsewu'),
           pelvis_box((5.5, -1.5, 12.5))]
    el += bone((5.75, -7, 13), (7.25, -1.5, 14.5))
    el += bone((8.75, -7, 13), (10.25, -1.5, 14.5), rot=('z', -22.5, (9.5, -1.5, 13.75)))
    return dict(SKEL_TEX, iron='gore_iron', chain='minecraft:block/iron_chain'), el


def bone_pile():
    el = [small_skull((2, 0, 8.5), rot=('y', 22.5, (4.5, 0, 11)))]
    el += bone((6, 0, 2), (7.5, 1.5, 11), rot=('y', 45, (6.75, 0, 6.5)))
    el += bone((9, 0, 5), (10.5, 1.5, 14), rot=('y', -22.5, (9.75, 0, 9.5)))
    el += bone((3, 0, 3.5), (11, 1, 4.5), rot=('y', 22.5, (7, 0, 4)), knobs=False)
    el += bone((11.5, 0, 2), (12.5, 1, 7), rot=('y', -45, (12, 0, 4.5)), knobs=False)
    el += bone((12, 0, 9), (13, 1, 14), knobs=False)
    for x, z in [(13, 3), (11, 12), (4, 14), (8, 8), (14, 11)]:
        el.append(E((x, 0, z), (x + 1, 1, z + 1), 'bone', 'nsewu'))
    # ribs curling off the floor
    for i, z in enumerate((10, 12, 14)):
        el.append(E((6, 0, z), (7, 2, z + 1), 'bone', 'nsewu'))
        el.append(E((6, 2, z), (9, 3, z + 1), 'bone', 'nsewud', rot=('z', -22.5, (6, 2, z))))
    return dict(SKEL_TEX), el


def ribcage():
    """A great beast's ribcage arching over the floor: spine, five rib pairs, tail vertebrae."""
    el = [E((7, 10, 0), (9, 12, 16), 'bone', 'nsewud')]
    for z in range(1, 16, 3):
        el.append(E((6.5, 12, z), (9.5, 13, z + 1), 'bone', 'nsewu'))
    for i, z in enumerate((2, 5, 8, 11, 14)):
        reach = 5 - (1 if i == 4 else 0)
        for side in (-1, 1):
            if side > 0:
                x0, x1 = 9, 9 + reach - 1
                ox, vx = x1, (x1, x1 + 1.5)
            else:
                x1, x0 = 7, 7 - reach + 1
                ox, vx = x0, (x0 - 1.5, x0)
            el.append(E((x0, 9.5, z), (x1, 11, z + 1), 'bone', 'nsewud', rot=('z', -22.5 * side, (8, 10.5, z))))
            low = 1 + i * .5
            el.append(E((vx[0], low, z), (vx[1], 9.5, z + 1), 'bone', 'nsewud', rot=('z', 22.5 * side, ((vx[0] + vx[1]) / 2, low, z))))
    return dict(bone='gore_bone'), el


def gibbet():
    el = [*chain(8, 8, 13.5, 16),
          E((7, 13, 7), (9, 14, 9), 'iron', 'nsewud'),
          E((4, 12, 4), (12, 13, 12), dict(n='iron', s='iron', e='iron', w='iron', u='iron', d='grate'), 'nsewud'),
          E((4, 0, 4), (12, 1, 12), dict(n='iron', s='iron', e='iron', w='iron', u='grate', d='iron'), 'nsewud'),
          E((7.5, 12, 4), (8.5, 13.5, 12), 'iron', 'nsewu'), E((4, 12, 7.5), (12, 13.5, 8.5), 'iron', 'nsewu')]
    for x, z in [(4, 4), (11, 4), (4, 11), (11, 11)]:
        el.append(E((x, 1, z), (x + 1, 12, z + 1), 'iron', 'nsew'))
    el.append(E((4, 6, 4), (12, 7, 4.5), 'iron', 'nsud'))
    el.append(E((4, 6, 11.5), (12, 7, 12), 'iron', 'nsud'))
    el.append(E((4, 6, 4.5), (4.5, 7, 11.5), 'iron', 'ewud'))
    el.append(E((11.5, 6, 4.5), (12, 7, 11.5), 'iron', 'ewud'))
    uv = [5, 1, 11, 12]
    el += [E((5, 1, 4.5), (11, 12, 4.5), 'bars', 'ns', uv=dict(n=uv, s=uv)),
           E((5, 1, 11.5), (11, 12, 11.5), 'bars', 'ns', uv=dict(n=uv, s=uv)),
           E((4.5, 1, 5), (4.5, 12, 11), 'bars', 'ew', uv=dict(e=uv, w=uv)),
           E((11.5, 1, 5), (11.5, 12, 11), 'bars', 'ew', uv=dict(e=uv, w=uv))]
    # the remains, curled on the grate, one arm through the bars
    el += [pelvis_box((5.5, 1, 7)), ribcage_box((5.5, 3, 7.5), rot=('x', 22.5, (8, 3, 9))),
           small_skull((5.5, 7, 5.5), rot=('x', -22.5, (8, 7, 8)))]
    el += bone((6, 1, 5), (7.5, 2.5, 8))
    el += bone((8.5, 1, 5), (10, 2.5, 8))
    el += bone((10, 4.5, 4), (11.5, 6, 10), rot=('y', -22.5, (10.75, 5, 10)))
    el += bone((9.5, 2, 1.5), (11, 3.5, 5))
    return dict(SKEL_TEX, iron='gore_iron', grate='minecraft:block/iron_bars', bars='minecraft:block/iron_bars',
                chain='minecraft:block/iron_chain'), el


def meat_hook():
    s = SHEETS['gore_carcass']
    m = 'meat'
    el = [*chain(8, 8, 12, 16),
          E((7.5, 9, 7.5), (8.5, 12, 8.5), 'iron', 'nsewud'),
          E((7.5, 8, 7.5), (8.5, 9, 10.5), 'iron', 'nsewud'),
          E((7.5, 9, 9.5), (8.5, 10.5, 10.5), 'iron', 'nsewu'),
          # hind legs spread to the hook, hooves up
          SB((5.5, 7, 8.5), (6.5, 12, 9.5), m, s, dict(n='leg_side', s='leg_side', e='leg_side', w='leg_side', u='hoof'), rot=('z', -22.5, (6, 7, 9))),
          SB((9.5, 7, 8.5), (10.5, 12, 9.5), m, s, dict(n='leg_side', s='leg_side', e='leg_side', w='leg_side', u='hoof'), rot=('z', 22.5, (10, 7, 9))),
          SB((5, 5, 6.5), (11, 8, 10.5), m, s, dict(n='haunch_n', s='haunch_s', e='haunch_e', w=('haunch_e', 'flip'), u='haunch_u')),
          SB((5.5, 1, 6.5), (10.5, 5, 10.5), m, s, dict(n='belly', s='hide_s', e='hide_e', w=('hide_e', 'flip'), d='torso_d')),
          SB((6, -1, 7), (10, 1, 10), m, s, dict(n='stump_n', s='stump_n', e='stump_e', w=('stump_e', 'flip'), d='stump_d')),
          E((7.75, -3, 8.25), (8.25, -1, 8.75), 'blood', 'nsewd')]
    return dict(meat='gore_carcass', iron='gore_iron', chain='minecraft:block/iron_chain', blood='gore_blood'), el


def decal(tex, y=.25):
    return dict(stain=tex), [E((0, y, 0), (16, y, 16), 'stain', 'u', uv=dict(u=[0, 0, 16, 16]))]


def drip(tex):
    return dict(stain=tex), [E((0, 0, 15.8), (16, 16, 15.8), 'stain', 'n', uv=dict(n=[0, 0, 16, 16]))]


def altar():
    s = SHEETS['gore_altar']
    a = 'altar'
    el = [SB((1, 0, 1), (15, 2, 15), a, s, dict(n='base', s='base', e='base', w='base')),
          SB((2, 2, 2), (14, 6, 14), a, s, dict(n='body_n', s='body_e', e='body_e', w='body_e')),
          SB((0, 6, 0), (16, 8, 16), a, s, dict(n='lip_n', s='lip_e', e='lip_e', w='lip_e', u='top')),
          E((7, 0, 0), (9, 6, 2), 'blood', 'nsewu'),
          # a sacrificial knife across the slab and two guttering red candles
          E((3, 8, 4), (4, 8.5, 9), 'iron', 'nsewu', rot=('y', 22.5, (3.5, 8, 9))),
          E((2, 8, 9), (5, 8.75, 10), 'gold', 'nsewud', rot=('y', 22.5, (3.5, 8, 9))),
          E((3, 8, 10), (4, 8.75, 12.5), 'grip', 'nsewud', rot=('y', 22.5, (3.5, 8, 9))),
          E((11, 8, 11), (13, 10.5, 13), 'wax', 'nsewu'), E((13, 8, 2.5), (14.5, 9.5, 4), 'wax', 'nsewu')]
    el += dc.flame_at(12, 10.5, 12, 2.5, 2)
    el += dc.flame_at(13.75, 9.5, 3.25, 2, 1.5)
    return dict(altar='gore_altar', blood='gore_blood', iron='gore_iron', gold='minecraft:block/gold_block',
                grip='gore_rope', wax='gore_wax', flame='decor_flame'), el


# --- fires
def log(f, t, axis, lit_side=None):
    """Campfire log with vanilla UVs: bark along the length, rings on the ends."""
    ln = 16
    faces = {}
    if axis == 'z':
        faces = dict(n=dict(uv=[0, 4, 4, 8], tex='log'), s=dict(uv=[0, 4, 4, 8], tex='log'),
                     e=dict(uv=[0, 1, ln, 5], tex='lit' if lit_side == 'e' else 'log'),
                     w=dict(uv=[16, 0, 0, 4], tex='lit' if lit_side == 'w' else 'log'),
                     u=dict(uv=[0, 0, 16, 4], tex='log', rotation=90), d=dict(uv=[0, 0, 16, 4], tex='log', rotation=90))
    else:
        faces = dict(e=dict(uv=[0, 4, 4, 8], tex='log'), w=dict(uv=[0, 4, 4, 8], tex='log'),
                     n=dict(uv=[16, 0, 0, 4], tex='lit' if lit_side == 'n' else 'log'),
                     s=dict(uv=[0, 0, 16, 4], tex='lit' if lit_side == 's' else 'log'),
                     u=dict(uv=[0, 0, 16, 4], tex='log', rotation=180), d=dict(uv=[0, 4, 16, 8], tex='log'))
    out = {}
    for c, v in faces.items():
        face = {'texture': '#' + v['tex'], 'uv': v['uv']}
        if 'rotation' in v:
            face['rotation'] = v['rotation']
        out[FACE[c]] = face
    return {'from': list(f), 'to': list(t), 'faces': out}


def pyre_lower(lit):
    el = [E((0, 0, 0), (16, 1, 16), dict(u='lit'), 'u', uv=dict(u=[0, 8, 16, 14])),
          log((1, 0, 0), (5, 4, 16), 'z', 'e'), log((11, 0, 0), (15, 4, 16), 'z', 'w'),
          log((0, 3, 1), (16, 7, 5), 'x', 's'), log((0, 3, 11), (16, 7, 15), 'x', 'n'),
          log((3, 6, 1.5), (6.5, 9.5, 14.5), 'z', 'e'), log((9.5, 6, 1.5), (13, 9.5, 14.5), 'z', 'w'),
          log((1.5, 9, 3), (14.5, 12, 6), 'x', 's'), log((1.5, 9, 10), (14.5, 12, 13), 'x', 'n'),
          E((5, 11.5, 5), (11, 13, 11), 'hay', 'nsewu', uv={c: [2, 4, 8, 5.5] for c in 'nsew'} | dict(u=[2, 2, 8, 8])),
          E((6.5, 0, 6.5), (9.5, 16, 9.5), 'stake', 'nsew', uv={c: [u, 0, u + 3, 16] for c, u in zip('nesw', (1, 5, 9, 12))})]
    # kindling leaning on the stake, a teepee rising into the upper block
    for (x, z, ax, ang) in [(2, 7, 'z', -22.5), (14, 9, 'z', 22.5), (7, 2, 'x', 22.5), (9, 14, 'x', -22.5)]:
        el.append(E((x - 1, 2, z - 1), (x + 1, 19, z + 1), 'stake', 'nsew', uv={c: [u, 0, u + 2, 16] for c, u in zip('nesw', (2, 6, 10, 13))},
                    rot=(ax, ang, (x, 2, z))))
    if lit:
        el += flames('fire', .8, 15.2, 1, 17)
        el += flat_flames('blaze', 1, 15, 4, 20)
        el += ring_flames('blaze', 1.5, 14.5, 1, 15)
    t = dict(log='minecraft:block/campfire_log', lit='minecraft:block/campfire_log_lit' if lit else 'minecraft:block/campfire_log',
             hay='minecraft:block/hay_block_side', stake='gore_stake_charred' if lit else 'gore_stake',
             fire='minecraft:block/campfire_fire', blaze='minecraft:block/fire_0')
    return t, el


def pyre_upper(lit):
    el = [E((6.5, 0, 6.5), (9.5, 14, 9.5), 'stake', 'nsew', uv={c: [u, 0, u + 3, 14] for c, u in zip('nesw', (1, 5, 9, 12))}),
          E((7, 14, 7), (9, 16.5, 9), 'tip', 'nsewu', uv={c: [u, 0, u + 2, 2.5] for c, u in zip('nesw', (2, 6, 10, 13))}),
          E((2, 9, 7), (14, 11, 9), 'stake', 'nsewud', uv={c: [0, u, 12, u + 2] for c, u in zip('nsud', (1, 5, 9, 12))} | dict(e=[1, 0, 3, 2], w=[5, 0, 7, 2])),
          E((6, 3, 6), (10, 4.5, 10), 'rope', 'nsewud'), E((6, 6, 6), (10, 7, 10), 'iron', 'nsewud'),
          E((2.5, 8.5, 6.5), (4, 11.5, 9.5), 'rope', 'nsewud'), E((12, 8.5, 6.5), (13.5, 11.5, 9.5), 'rope', 'nsewud'),
          *chain(8, 10, 1, 6)]
    if lit:
        el += flames('fire', 2, 14, -2, 12)
        el += flat_flames('blaze', 3.5, 12.5, -3, 9)
        el += ring_flames('blaze', 4, 12, -4, 8)
    t = dict(stake='gore_stake_charred' if lit else 'gore_stake', tip='gore_whittled', rope='gore_rope', iron='gore_iron',
             chain='minecraft:block/iron_chain', fire='minecraft:block/campfire_fire', blaze='minecraft:block/fire_0')
    return t, el


def bone_campfire(lit):
    b = 'bonec' if lit else 'bone'
    el = [E((0, 0, 0), (16, 1, 16), dict(u='bed'), 'u', uv=dict(u=[0, 8, 16, 14]))]
    for x in (1.5, 11.5):
        el.append(E((x, 0, 1), (x + 3, 3, 15), b, 'nsewud'))
        el.append(E((x - .5, 0, 0), (x + 3.5, 4, 2.5), 'bone', 'nsewud'))
        el.append(E((x - .5, 0, 13.5), (x + 3.5, 4, 16), 'bone', 'nsewud'))
    for z in (1.5, 11.5):
        el.append(E((1, 3, z), (15, 6, z + 3), b, 'nsewud'))
        el.append(E((0, 3, z - .5), (2.5, 7, z + 3.5), 'bone', 'nsewud'))
        el.append(E((13.5, 3, z - .5), (16, 7, z + 3.5), 'bone', 'nsewud'))
    el.append(small_skull((10.5, 6, 10), rot=('y', -22.5, (13, 6, 12.5))))
    if lit:
        el += flames('fire', .8, 15.2, 1, 17)
    t = dict(bone='gore_bone', bonec='gore_bone_charred', skull='gore_skull',
             bed='minecraft:block/campfire_log_lit' if lit else 'minecraft:block/campfire_log', fire='minecraft:block/campfire_fire')
    return t, el


def brazier(kind, lit):
    m = 'metal'
    uvb = {c: [0, 3, 12, 7] for c in 'nsew'}
    el = [E((4, 0, 4), (12, 1, 12), m, 'nsewud', uv={c: [4, 14, 12, 15] for c in 'nsew'}),
          E((6.5, 1, 6.5), (9.5, 7, 9.5), m, 'nsew', uv={c: [u, 8, u + 3, 14] for c, u in zip('nesw', (0, 4, 8, 12))}),
          E((5.5, 6, 5.5), (10.5, 8, 10.5), m, 'nsewud', uv={c: [2, 0, 7, 2] for c in 'nsew'}),
          E((3, 8, 3), (13, 9, 13), m, 'nsewud', uv={c: [3, 7, 13, 8] for c in 'nsew'}),
          E((2, 9, 2), (14, 13, 3), m, 'nsewud', uv=dict(n=[2, 3, 14, 7], s=[2, 3, 14, 7], e=[0, 3, 1, 7], w=[0, 3, 1, 7])),
          E((2, 9, 13), (14, 13, 14), m, 'nsewud', uv=dict(n=[2, 3, 14, 7], s=[2, 3, 14, 7], e=[0, 3, 1, 7], w=[0, 3, 1, 7])),
          E((2, 9, 3), (3, 13, 13), m, 'nsewud', uv=dict(e=[3, 3, 13, 7], w=[3, 3, 13, 7])),
          E((13, 9, 3), (14, 13, 13), m, 'nsewud', uv=dict(e=[3, 3, 13, 7], w=[3, 3, 13, 7])),
          E((3, 9, 3), (13, 11.5, 13), 'coals', 'u', emit=12 if lit else 0)]
    # feet: four claws splaying from the base
    for x, z in [(2, 7), (12, 7), (7, 2), (7, 12)]:
        el.append(E((x, 0, z), (x + 2, 1.5, z + 2), m, 'nsewud', uv={c: [0, 0, 2, 1.5] for c in 'nsew'}))
    gold = 'trim'
    if kind == 'bloodfire':
        for x, z in [(1.5, 1.5), (13, 1.5), (1.5, 13), (13, 13)]:
            el.append(E((x, 12, z), (x + 1.5, 15, z + 1.5), gold, 'nsewu'))
            el.append(E((x + .25, 15, z + .25), (x + 1.25, 16.5, z + 1.25), gold, 'nsewu'))
        el.append(E((7, 7, 5), (9, 9, 5.5), 'gem', 'nsewud'))
    elif kind == 'moonfire':
        for side in (-1, 1):
            x = 14 if side > 0 else 1
            el.append(E((x, 10, 6.5), (x + 1, 13, 9.5), gold, 'nsewud'))
            el.append(E((x, 13, 5), (x + 1, 15, 6.5), gold, 'nsewud'))
            el.append(E((x, 13, 9.5), (x + 1, 15, 11), gold, 'nsewud'))
            el.append(E((x, 15, 4.5), (x + 1, 16.5, 5.5), gold, 'nsewud'))
            el.append(E((x, 15, 10.5), (x + 1, 16.5, 11.5), gold, 'nsewud'))
    else:
        for x, z in [(7, 1), (7, 14), (1, 7), (14, 7)]:
            el.append(E((x, 12, z), (x + 2, 14, z + 1 if z in (1, 14) else z + 2), gold, 'nsewu'))
            el.append(E((x + .5, 14, z), (x + 1.5, 15.5, z + 1 if z in (1, 14) else z + 1.5), gold, 'nsewu'))
        el.append(E((7.5, 2, 6), (8.5, 6, 6.5), gold, 'nsew'))
        el.append(E((6.5, 4, 6), (9.5, 5, 6.5), gold, 'nsew'))
    if lit:
        el += flames('fire', 2, 14, 10, 26)
    trim = {'bloodfire': 'minecraft:block/gold_block', 'moonfire': 'minecraft:block/iron_block', 'hunter': 'minecraft:block/gold_block'}[kind]
    t = dict(metal=f'gore_{kind}_metal', coals=f'gore_{kind}_coals' if lit else 'gore_ash', trim=trim,
             gem='minecraft:block/redstone_block', fire=f'gore_{kind}_fire')
    return t, el


PIKES = {'werewolf_head_pike': werewolf_pike, 'vampire_head_pike': vampire_pike, 'ghoul_head_pike': ghoul_pike,
         'hunter_head_pike': hunter_pike, 'skull_pike': skull_pike}
PROPS = dict(PIKES, sharpened_stake=stake, stake_bundle=stake_bundle, slumped_skeleton=slumped, chained_skeleton=chained,
             bone_pile=bone_pile, ribcage=ribcage, gibbet_cage=gibbet, meat_hook=meat_hook, bloodied_altar=altar)
FIRES = ['pyre', 'bone_campfire', 'bloodfire_brazier', 'moonfire_brazier', 'hunter_brazier']

NAMES = {
    'werewolf_head_pike': 'Werewolf Head on a Pike', 'vampire_head_pike': 'Vampire Head on a Pike',
    'ghoul_head_pike': 'Ghoul Head on a Pike', 'hunter_head_pike': 'Hunter Head on a Pike', 'skull_pike': 'Skull on a Pike',
    'sharpened_stake': 'Sharpened Stake', 'stake_bundle': 'Bundle of Stakes', 'slumped_skeleton': 'Slumped Skeleton',
    'chained_skeleton': 'Chained Skeleton', 'bone_pile': 'Pile of Bones', 'ribcage': 'Beast Ribcage', 'gibbet_cage': 'Gibbet Cage',
    'meat_hook': 'Meat Hook', 'spilled_blood': 'Spilled Blood', 'blood_pool': 'Pool of Blood', 'blood_drip': 'Blood Smear',
    'bloodied_altar': 'Bloodied Altar', 'pyre': 'Pyre', 'bone_campfire': 'Bone Campfire', 'bloodfire_brazier': 'Bloodfire Brazier',
    'moonfire_brazier': 'Moonfire Brazier', 'hunter_brazier': "Hunter's Brazier",
}

# recipes: shaped (pattern, key, count) or shapeless (list, count). Tags start with '#'.
RECIPES = {
    'sharpened_stake': (['F', 'S', 'S'], dict(F='minecraft:flint', S='minecraft:stick'), 3),
    'stake_bundle': (['K K', ' R ', 'K K'], dict(K='noctis:sharpened_stake', R='minecraft:string'), 1),
    'werewolf_head_pike': (['noctis:sharpened_stake', 'noctis:beast_pelt', 'minecraft:bone', 'noctis:blood_vial'], 1),
    'vampire_head_pike': (['noctis:sharpened_stake', 'noctis:vampire_fang', 'minecraft:bone', 'noctis:blood_vial'], 1),
    'ghoul_head_pike': (['noctis:sharpened_stake', 'minecraft:rotten_flesh', 'minecraft:rotten_flesh', 'noctis:grave_dust'], 1),
    'hunter_head_pike': (['noctis:sharpened_stake', 'minecraft:leather', 'minecraft:bone', 'noctis:blood_vial'], 1),
    'skull_pike': (['noctis:sharpened_stake', 'minecraft:bone', 'minecraft:bone', 'minecraft:bone'], 1),
    'slumped_skeleton': (['minecraft:bone_block', 'minecraft:bone', 'minecraft:bone', 'minecraft:bone', 'minecraft:bone'], 1),
    'chained_skeleton': (['minecraft:bone_block', 'minecraft:bone', 'minecraft:bone', 'minecraft:iron_chain', 'minecraft:iron_chain'], 1),
    'bone_pile': (['minecraft:bone', 'minecraft:bone', 'minecraft:bone', 'minecraft:bone_meal'], 2),
    'ribcage': (['minecraft:bone_block', 'minecraft:bone_block', 'minecraft:bone', 'minecraft:bone'], 1),
    'gibbet_cage': ([' C ', 'IBI', 'III'], dict(C='minecraft:iron_chain', I='minecraft:iron_bars', B='minecraft:bone_block'), 1),
    'meat_hook': (['minecraft:iron_chain', 'minecraft:iron_ingot', 'minecraft:porkchop', 'minecraft:beef'], 1),
    'spilled_blood': (['noctis:blood_vial'], 6),
    'blood_pool': (['noctis:blood_vial', 'noctis:blood_vial'], 3),
    'blood_drip': (['noctis:spilled_blood', 'noctis:spilled_blood'], 2),
    'bloodied_altar': (['KVK', 'SSS'], dict(K='minecraft:red_candle', V='noctis:blood_vial', S='minecraft:polished_blackstone_slab'), 1),
    'pyre': ([' K ', 'SCS', 'LHL'], dict(K='noctis:sharpened_stake', S='minecraft:stick', C='#minecraft:coals', L='#minecraft:logs', H='minecraft:hay_block'), 1),
    'bone_campfire': ([' B ', 'BCB', 'DDD'], dict(B='minecraft:bone', C='#minecraft:coals', D='minecraft:bone_block'), 1),
    'bloodfire_brazier': (['ICI', ' X ', 'III'], dict(I='minecraft:iron_ingot', C='#minecraft:coals', X='noctis:bloodstone'), 1),
    'moonfire_brazier': (['ICI', ' X ', 'III'], dict(I='minecraft:iron_ingot', C='#minecraft:coals', X='noctis:moonsteel'), 1),
    'hunter_brazier': (['ICI', ' X ', 'III'], dict(I='minecraft:iron_ingot', C='#minecraft:coals', X='noctis:sunstone'), 1),
}
AXE = ['werewolf_head_pike', 'vampire_head_pike', 'ghoul_head_pike', 'hunter_head_pike', 'skull_pike', 'sharpened_stake', 'stake_bundle', 'pyre']
PICKAXE = ['slumped_skeleton', 'chained_skeleton', 'bone_pile', 'ribcage', 'gibbet_cage', 'meat_hook', 'bloodied_altar', 'bone_campfire',
           'bloodfire_brazier', 'moonfire_brazier', 'hunter_brazier']
DECALS = ['spilled_blood', 'blood_pool', 'blood_drip']


def java_ids():
    import re
    ids = re.findall(r'add\("(\w+)", Kind', JAVA)
    heads = re.search(r'HEADS = \{([^}]*)\}', JAVA).group(1)
    ids = [h.strip(' "') + ('_pike' if 'skull' in h else '_head_pike') for h in heads.split(',')] + ids
    return ids + FIRES


def all_ids():
    ids = java_ids()
    assert set(ids) == set(PROPS) | set(DECALS) | set(FIRES), set(ids) ^ (set(PROPS) | set(DECALS) | set(FIRES))
    return ids


def block_model(name, textures, elements, render='minecraft:cutout', ao=True):
    t = {k: (v if ':' in v else no('block/' + v)) for k, v in textures.items()}
    t.setdefault('particle', t[next(iter(textures))])
    m = dict(parent='minecraft:block/block', render_type=render, textures=t, elements=elements)
    if not ao:
        m['ambientocclusion'] = False
    put(A / 'models/block' / (name + '.json'), m)


ROT = [('north', 0), ('east', 90), ('south', 180), ('west', 270)]


def facing_state(id, model=None):
    model = model or id
    return dict(variants={f'facing={f}': (dict(model=no('block/' + model), y=y) if y else dict(model=no('block/' + model))) for f, y in ROT})


def item_def(id, model):
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:model', model=no(model))))


def loot(id, half=False):
    pool = dict(rolls=1.0, bonus_rolls=0.0, entries=[dict(type='minecraft:item', name=no(id))],
                conditions=[dict(condition='minecraft:survives_explosion')])
    if half:
        pool['conditions'].append(dict(condition='minecraft:block_state_property', block=no(id), properties=dict(half='lower')))
    put(D / 'loot_table/blocks' / (id + '.json'), dict(type='minecraft:block', pools=[pool], random_sequence=no('blocks/' + id)))


def recipe(id):
    r = RECIPES[id]
    if len(r) == 3:
        pattern, key, count = r
        v = dict(type='minecraft:crafting_shaped', category='decorations', pattern=pattern, key=key, result=dict(id=no(id), count=count))
    else:
        ings, count = r
        v = dict(type='minecraft:crafting_shapeless', category='decorations', ingredients=ings, result=dict(id=no(id), count=count))
    put(D / 'recipe/gore' / (id + '.json'), v)


def tag(path, ids):
    p = MC / (path + '.json')
    v = json.loads(p.read_text(encoding='utf-8')) if p.exists() else dict(replace=False, values=[])
    v['values'] = list(dict.fromkeys(v['values'] + [no(i) for i in ids]))
    put(p, v)


GUI_PIKE = {'gui': dict(rotation=[30, 225, 0], translation=[0, -3.5, 0], scale=[.42, .42, .42]),
            'fixed': dict(rotation=[0, 0, 0], translation=[0, -3, 0], scale=[.4, .4, .4]),
            'ground': dict(rotation=[0, 0, 0], translation=[0, 2, 0], scale=[.2, .2, .2])}
GUI_TALL = {'gui': dict(rotation=[30, 225, 0], translation=[0, -5, 0], scale=[.36, .36, .36]),
            'fixed': dict(rotation=[0, 0, 0], translation=[0, -4, 0], scale=[.35, .35, .35]),
            'ground': dict(rotation=[0, 0, 0], translation=[0, 2, 0], scale=[.18, .18, .18])}
GUI_HANG = {'gui': dict(rotation=[30, 225, 0], translation=[0, 0, 0], scale=[.6, .6, .6])}


def write():
    tex = build_textures()
    for name, im in tex.items():
        p = TEX / 'block' / (name + '.png')
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p)
        m = p.with_suffix('.png.mcmeta')
        if m.exists():
            m.unlink()
    for kind, (_, _, fl) in KIND_RAMPS.items():
        frames = flame_frames(fl, 16, seed={'bloodfire': 1, 'moonfire': 4, 'hunter': 9}[kind])
        write_anim(f'gore_{kind}_fire', frames, 2)
        strip = Image.open(TEX / 'block' / f'gore_{kind}_fire.png')
        specular(strip, lambda c: 254, 0).save(TEX / 'block' / f'gore_{kind}_fire_s.png')
        specular(tex[f'gore_{kind}_coals'], lambda c: 200 if c[0] + c[1] + c[2] > 300 else 0, 30).save(TEX / 'block' / f'gore_{kind}_coals_s.png')
    for i in range(2):
        specular(tex[f'gore_blood_pool_{i}'], lambda c: 0, 235, 30).save(TEX / 'block' / f'gore_blood_pool_{i}_s.png')
    specular(tex['gore_blood'], lambda c: 0, 200, 25).save(TEX / 'block' / 'gore_blood_s.png')

    lang = {}
    for id in all_ids():
        lang['block.noctis.' + id] = NAMES[id]
        if id in PROPS:
            t, el = PROPS[id]()
            block_model(id, t, el)
            put(A / 'blockstates' / (id + '.json'), facing_state(id))
            if id in PIKES or id == 'chained_skeleton':
                put(A / 'models/item' / (id + '.json'), dict(parent=no('block/' + id), display=GUI_PIKE))
                item_def(id, 'item/' + id)
            elif id in ('gibbet_cage', 'meat_hook'):
                put(A / 'models/item' / (id + '.json'), dict(parent=no('block/' + id), display=GUI_HANG))
                item_def(id, 'item/' + id)
            else:
                item_def(id, 'block/' + id)
            loot(id)
        elif id in DECALS:
            if id == 'spilled_blood':
                for i in range(4):
                    t, el = decal(f'gore_blood_splatter_{i}')
                    block_model(f'{id}_{i}', t, el)
                put(A / 'blockstates' / (id + '.json'), dict(variants={'': [dict(model=no(f'block/{id}_{i}'), **({'y': y} if y else {}))
                                                                           for i in range(4) for y in (0, 90, 180, 270)]}))
                put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/gore_blood_splatter_0'))))
            elif id == 'blood_pool':
                for i in range(2):
                    t, el = decal(f'gore_blood_pool_{i}', .5)
                    block_model(f'{id}_{i}', t, el, render='minecraft:translucent')
                put(A / 'blockstates' / (id + '.json'), dict(variants={'': [dict(model=no(f'block/{id}_{i}'), **({'y': y} if y else {}))
                                                                           for i in range(2) for y in (0, 90, 180, 270)]}))
                put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/gore_blood_pool_0'))))
            else:
                for i in range(2):
                    t, el = drip(f'gore_blood_drip_{i}')
                    block_model(f'{id}_{i}', t, el)
                put(A / 'blockstates' / (id + '.json'), dict(variants={f'facing={f}': [dict(model=no(f'block/{id}_{i}'), **({'y': y} if y else {}))
                                                                                       for i in range(2)] for f, y in ROT}))
                put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/gore_blood_drip_0'))))
            item_def(id, 'item/' + id)
            loot(id)
        elif id == 'pyre':
            for lit in (False, True):
                sfx = '_lit' if lit else ''
                block_model('pyre_lower' + sfx, *pyre_lower(lit))
                block_model('pyre_upper' + sfx, *pyre_upper(lit))
            put(A / 'blockstates/pyre.json', dict(variants={
                f'facing={f},half={h},lit={str(l).lower()}': (dict(model=no(f'block/pyre_{h}' + ('_lit' if l else '')), **({'y': y} if y else {})))
                for f, y in ROT for h in ('lower', 'upper') for l in (False, True)}))
            tl, el = pyre_lower(True)
            tu, eu = pyre_upper(True)
            t = dict(tl, **tu)
            t['stake'] = 'gore_stake_charred'
            for e in eu:
                e = json.loads(json.dumps(e))
                e['from'][1] += 16
                e['to'][1] += 16
                if 'rotation' in e:
                    e['rotation']['origin'][1] += 16
                el.append(e)
            for e in el:
                e['from'] = [max(-16, min(32, v)) for v in e['from']]
                e['to'] = [max(-16, min(32, v)) for v in e['to']]
            tt = {k: (v if ':' in v else no('block/' + v)) for k, v in t.items()}
            tt['particle'] = 'minecraft:block/campfire_log'
            put(A / 'models/item/pyre.json', dict(parent='minecraft:block/block', render_type='minecraft:cutout', textures=tt, elements=el, display=GUI_TALL))
            item_def(id, 'item/pyre')
            loot(id, half=True)
        elif id == 'bone_campfire':
            for lit in (False, True):
                block_model(id + ('_lit' if lit else ''), *bone_campfire(lit))
            put(A / 'blockstates' / (id + '.json'), dict(variants={
                f'facing={f},lit={str(l).lower()}': dict(model=no('block/' + id + ('_lit' if l else '')), **({'y': y} if y else {}))
                for f, y in ROT for l in (False, True)}))
            item_def(id, 'block/' + id + '_lit')
            loot(id)
        else:
            kind = id[:-len('_brazier')]
            for lit in (False, True):
                block_model(id + ('_lit' if lit else ''), *brazier(kind, lit))
            put(A / 'blockstates' / (id + '.json'), dict(variants={
                'lit=false': dict(model=no('block/' + id)), 'lit=true': dict(model=no('block/' + id + '_lit'))}))
            item_def(id, 'block/' + id + '_lit')
            loot(id)
        recipe(id)
    lang['death.attack.noctis.impaled'] = '%1$s was impaled on a stake'
    lang['death.attack.noctis.impaled.player'] = '%1$s was impaled on a stake while fleeing %2$s'
    put(D / 'damage_type/impaled.json', dict(exhaustion=.1, message_id='noctis.impaled', scaling='when_caused_by_living_non_player'))
    tag('mineable/axe', AXE)
    tag('mineable/pickaxe', PICKAXE)
    tag('campfires', FIRES)
    p = A / 'lang/en_us.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    d.update(lang)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    return tex


# ------------------------------------------------------------------ review
def models_for(id, lit=True):
    """Placed parts the game would draw, for the review renderer."""
    P = dc.Part
    if id == 'pyre':
        s = '_lit' if lit else ''
        return [P(no('block/pyre_lower' + s)), P(no('block/pyre_upper' + s), offset=(0, 16, 0))]
    if id == 'bone_campfire' or id.endswith('_brazier'):
        return [P(no('block/' + id + ('_lit' if lit else '')))]
    if id == 'spilled_blood':
        return [P(no('block/spilled_blood_0'))]
    if id == 'blood_pool':
        return [P(no('block/blood_pool_0'))]
    if id == 'blood_drip':
        return [P(no('block/blood_drip_0'))]
    return [P(no('block/' + id))]


def front_render(parts, size, zoom=1.0, bg=None):
    """Render with the camera turned to look at the model's north face (the face a player sees)."""
    return dc.render(parts, size=size, zoom=zoom, bg=bg)


ICON_SCALE = {**{k: .42 for k in PIKES}, 'chained_skeleton': .42, 'pyre': .36, 'gibbet_cage': .6, 'meat_hook': .6}
ICON_LIFT = {**{k: -5 for k in PIKES}, 'pyre': -8, 'chained_skeleton': -2}


def icon(id, px=16):
    """Inventory icon rendered at slot size (1x) and enlarged 4x without smoothing."""
    if id in DECALS:
        t = {'spilled_blood': 'gore_blood_splatter_0', 'blood_pool': 'gore_blood_pool_0', 'blood_drip': 'gore_blood_drip_0'}[id]
        im = Image.open(TEX / 'block' / (t + '.png')).convert('RGBA').crop((0, 0, 16, 16))
        return im.resize((64, 64), Image.NEAREST)
    parts = models_for(id)
    for p in parts:
        p.offset = (p.offset[0], p.offset[1] + ICON_LIFT.get(id, 0), p.offset[2])
    zoom = 1.17 * ICON_SCALE.get(id, .625) / .625
    im = front_render(parts, px, zoom=zoom)
    return im.resize((64, 64), Image.NEAREST)


def label(d, xy, text, fill=(232, 224, 208)):
    d.text(xy, text, fill=fill)


def gallery(path):
    ids = all_ids()
    cell, size = 214, 196
    cols = 6
    rows = (len(ids) + cols - 1) // cols
    extra_fire = ['pyre', 'bone_campfire', 'bloodfire_brazier', 'moonfire_brazier', 'hunter_brazier']
    tex_names = [p.stem for p in sorted((TEX / 'block').glob('gore_*.png')) if not p.stem.endswith('_s')]
    tcols = 12
    trows = (len(tex_names) + tcols - 1) // tcols
    W = cols * cell + 16
    H = 40 + rows * (cell + 84) + 40 + 230 + 40 + trows * 150 + 300
    out = Image.new('RGBA', (W, H), (34, 30, 38, 255))
    d = ImageDraw.Draw(out)
    label(d, (10, 10), 'Noctis 0.3 - gore, trophies and fires. 3D view from the front-left, 4x inventory icon, night view of lit fires.', (255, 210, 140))
    y = 40
    for i, id in enumerate(ids):
        x0, y0 = 8 + (i % cols) * cell, y + (i // cols) * (cell + 84)
        d.rectangle([x0, y0, x0 + size - 1, y0 + size - 1], fill=(139, 139, 139, 255))
        parts = models_for(id)
        zoom = .58 if id == 'pyre' else .78 if id in PIKES or id in ('stake_bundle', 'chained_skeleton', 'sharpened_stake') else 1.0
        if id == 'pyre':
            for p in parts:
                p.offset = (p.offset[0], p.offset[1] - 8, p.offset[2])
        elif zoom < 1:
            for p in parts:
                p.offset = (p.offset[0], p.offset[1] - 3, p.offset[2])
        out.alpha_composite(front_render(parts, size, zoom=zoom), (x0, y0))
        ic = icon(id)
        d.rectangle([x0, y0 + size + 4, x0 + 71, y0 + size + 75], fill=(139, 139, 139, 255))
        out.alpha_composite(ic, (x0 + 4, y0 + size + 8))
        if id in extra_fire:
            nparts = models_for(id, lit=False)
            if id == 'pyre':
                for p in nparts:
                    p.offset = (p.offset[0], p.offset[1] - 8, p.offset[2])
            un = front_render(nparts, 72, zoom=zoom)
            d.rectangle([x0 + 78, y0 + size + 4, x0 + 149, y0 + size + 75], fill=(139, 139, 139, 255))
            out.alpha_composite(un, (x0 + 78, y0 + size + 4))
            label(d, (x0 + 152, y0 + size + 30), 'unlit')
        label(d, (x0 + 2, y0 + 2), id, (20, 16, 20))
        label(d, (x0 + 2, y0 + size - 12), NAMES[id], (36, 28, 30))
    y += rows * (cell + 84) + 10
    # night: lit fires on a dark ground, to judge how they read
    label(d, (10, y), 'Night check: lit fires and blood against darkness', (255, 210, 140))
    y += 20
    night = Image.new('RGBA', (W - 16, 220), (10, 10, 16, 255))
    for i, id in enumerate(extra_fire + ['blood_pool', 'werewolf_head_pike']):
        parts = models_for(id)
        if id == 'pyre':
            for p in parts:
                p.offset = (p.offset[0], p.offset[1] - 8, p.offset[2])
        im = front_render(parts, 200, zoom=.6 if id == 'pyre' else .9)
        px = im.load()
        for yy in range(im.height):
            for xx in range(im.width):
                c = px[xx, yy]
                if c[3]:
                    bright = max(c[:3]) > 150 and (c[0] > 180 or c[2] > 180)
                    k = 1.0 if bright else .28
                    px[xx, yy] = (int(c[0] * k), int(c[1] * k), int(c[2] * k), c[3])
        night.alpha_composite(im, (10 + i * 180, 10))
    out.alpha_composite(night, (8, y))
    y += 230
    # textures at 8x and 1x, then vanilla references for scale and palette
    label(d, (10, y), 'Textures at 8x (1x beside each)', (255, 210, 140))
    y += 20
    for i, n in enumerate(tex_names):
        x0, y0 = 8 + (i % tcols) * 136, y + (i // tcols) * 150
        im = Image.open(TEX / 'block' / (n + '.png')).convert('RGBA')
        im = im.crop((0, 0, im.width, im.width))
        s = 128 // im.width
        d.rectangle([x0, y0, x0 + 127, y0 + 127], fill=(139, 139, 139, 255))
        out.alpha_composite(im.resize((im.width * s, im.width * s), Image.NEAREST), (x0, y0))
        label(d, (x0, y0 + 130), n[5:24])
    y += trows * 150 + 10
    label(d, (10, y), 'Vanilla at the same scale: campfire, soul campfire, lantern, bone block, iron chain (renders) - with our pikes and braziers', (255, 210, 140))
    y += 20
    refs = [('minecraft:block/campfire', 0), ('minecraft:block/soul_campfire', 0), ('minecraft:block/lantern', 0), ('minecraft:block/bone_block', 0),
            ('minecraft:block/iron_chain', 0)]
    x = 8
    for ref, _ in refs:
        d.rectangle([x, y, x + 139, y + 139], fill=(139, 139, 139, 255))
        out.alpha_composite(front_render([dc.Part(ref)], 140), (x, y))
        x += 146
    for id in ('vampire_head_pike', 'hunter_brazier', 'bone_campfire', 'slumped_skeleton'):
        parts = models_for(id)
        d.rectangle([x, y, x + 139, y + 139], fill=(139, 139, 139, 255))
        out.alpha_composite(front_render(parts, 140, zoom=.78 if id in PIKES else 1), (x, y))
        x += 146
    out = out.crop((0, 0, W, y + 150))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.convert('RGB').save(path)


def main():
    write()
    if '--review' in sys.argv:
        gallery(ROOT / 'docs/gallery/gore-0.3.png')
    print(f'gore ok: {len(all_ids())} blocks')


if __name__ == '__main__':
    main()
