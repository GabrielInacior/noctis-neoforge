"""Pixel-art toolkit for Noctis item sprites.

Sprites are authored by hand as 16x16 character grids. Each character selects a tone from a
six-step colour ramp, so one drawing can be re-skinned for every clan and tier while keeping the
vanilla conventions: tinted outlines, hue-shifted ramps and light from the top left.

  digits 0-5  first ramp     a-f  second ramp     A-F  third ramp     u-z  fourth ramp
  '.' transparent            '*'  pure white glint

Level 0 is the outline tone and level 5 the highlight. Uses Pillow only.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
TEX = RES / 'assets/noctis/textures'

RAMPS = {
    # clan metals
    'crimson':  ['#2b0a16', '#5e1228', '#931c36', '#c62f48', '#ee6068', '#ffb8a6'],
    'moon':     ['#0e1b36', '#1e3a66', '#2f629c', '#4c96cc', '#88d0ee', '#e0f9ff'],
    'sun':      ['#3d1a0a', '#73350f', '#ad5916', '#e08d25', '#f9c84c', '#fff5b4'],
    # dark plate bodies, one per clan
    'gloom':    ['#160b16', '#2a1826', '#40283a', '#5c3b52', '#82586f', '#b68fa4'],
    'rime':     ['#0b1019', '#1a2535', '#2c3d55', '#445c79', '#6a86a5', '#a6bdd2'],
    'amber':    ['#1d120d', '#3a241a', '#5e3e2a', '#886040', '#b88c60', '#e6c59a'],
    # shared materials
    'iron':     ['#18181c', '#35353b', '#5c5c64', '#8a8a92', '#c0c0c6', '#f4f4f4'],
    'silver':   ['#1c2230', '#394355', '#5f6c83', '#8f9cb1', '#c2ccda', '#f6f9fc'],
    'gold':     ['#3c2207', '#6d4311', '#a86c1a', '#dd9d2a', '#f7d257', '#fff8be'],
    'wood':     ['#1b110a', '#33200e', '#4f3517', '#6d4b22', '#8d6831', '#b18a4b'],
    'leather':  ['#1d0f0c', '#3a1d15', '#5a2e1f', '#7c432b', '#a05f3c', '#c68658'],
    'glass':    ['#2c4a72', '#5a8cc0', '#89abcf', '#b2ceeb', '#d5e6f7', '#ffffff'],
    'bone':     ['#2e261c', '#5b4d38', '#8d7b5c', '#bcab85', '#e2d5b0', '#fffbe6'],
    'ink':      ['#0b0813', '#171124', '#261b38', '#38294f', '#523d6e', '#7a609a'],
    'parch':    ['#3a2a1a', '#6a5030', '#9c7c4c', '#c9a96f', '#e8d29a', '#fff4cf'],
    'ichor':    ['#1f0a3a', '#431a78', '#6c2fb4', '#9a4fe4', '#c88bff', '#f1d8ff'],
    'obsid':    ['#07050d', '#120d1f', '#1f1733', '#31254c', '#4a3a6b', '#6f5a94'],
    # Gehena gems
    'garnet':   ['#2c0620', '#641040', '#a01a5c', '#dc2c74', '#ff6c9a', '#ffc4cf'],
    'veil':     ['#161a3c', '#2e3a74', '#4e64b0', '#7c9ee2', '#b4d4ff', '#f0fbff'],
    'opal':     ['#3c1006', '#7a240a', '#c0440e', '#f47a1c', '#ffbe48', '#fffac0'],
    # accents
    'venom':    ['#0a2a12', '#12531f', '#1f8231', '#3fb54a', '#84e070', '#d6ffb0'],
    'spirit':   ['#062a2c', '#0d5356', '#178488', '#2dbdb6', '#74ecd8', '#d4fff4'],
    'ash':      ['#121013', '#262227', '#403a41', '#5f5760', '#857c86', '#b4abb4'],
    'rose':     ['#3a0a1a', '#70142e', '#a82448', '#dc4a6c', '#ff8ea0', '#ffd4d6'],
    # gear materials: leathers, cloths and fittings
    'blackiron': ['#0d0c10', '#1f1d24', '#34313b', '#4c4854', '#6c6776', '#9a94a3'],
    'oxblood':  ['#140609', '#2a0c13', '#43121e', '#5e1a2a', '#7e2839', '#a3434f'],
    'sable':    ['#0a080c', '#16121a', '#241d29', '#342a3a', '#483b4f', '#655468'],
    'fur':      ['#1a1410', '#33291f', '#4f4131', '#6e5d48', '#94826a', '#bfb096'],
    'snow':     ['#2a3038', '#56606c', '#8693a0', '#b4bfc9', '#dce4ea', '#ffffff'],
    'steel':    ['#0f1724', '#22324a', '#38506e', '#557394', '#7f9fbe', '#c2d8e8'],
    'brass':    ['#2a1a08', '#4e3412', '#7a5420', '#a67a32', '#cfa652', '#f2d88e'],
    'tan':      ['#24140a', '#452814', '#69401f', '#8f5b2e', '#b67b45', '#dba468'],
    'ivory':    ['#3a3226', '#6e6250', '#a3967c', '#cdc2a6', '#ece4cc', '#fffdf2'],
    'pewter':   ['#16181d', '#2e323a', '#4b505b', '#6c727e', '#969ca6', '#d0d4da'],
    'rot':      ['#121611', '#262e22', '#3e4936', '#5b674d', '#7f8b6b', '#aab592'],
    'shroud':   ['#17150f', '#2f2b20', '#4a4433', '#6b634c', '#8f876a', '#b9b192'],
    'violet':   ['#140a22', '#2a1442', '#432066', '#5e2f8c', '#8250b4', '#b48ae0'],
    'blood':    ['#1c0508', '#3d0a10', '#650f19', '#8f1822', '#b8303a', '#e06a68'],
    'nightblue': ['#0a0f1f', '#16203c', '#24345c', '#364c80', '#5470a6', '#8ea6d0'],
    'rust':     ['#1d0d08', '#3b1a0e', '#5e2c14', '#86421c', '#ad6131', '#d48d5a'],
    'bark':     ['#160f09', '#2c1f13', '#47321e', '#62472b', '#80613d', '#a5845a'],
    'moss':     ['#0d1609', '#1b2e12', '#2d4a1b', '#436a26', '#638e35', '#94ba55'],
    'teal':     ['#061a1c', '#0d3236', '#154e52', '#1f6f70', '#349793', '#6cc4b8'],
    'copper':   ['#2a0f07', '#52200e', '#803818', '#b05a2a', '#d88446', '#f5b980'],
    'bloodsteel': ['#1a0a0e', '#3a1219', '#621c26', '#8e2c33', '#bc4c4c', '#f0b8ac'],
    'charcoal': ['#0c0c0e', '#1b1b1f', '#2c2c32', '#404048', '#5a5a64', '#80808c'],
}
KEYS = ['012345', 'abcdef', 'ABCDEF', 'uvwxyz']


def rgb(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + ((int(c[6:8], 16),) if len(c) == 8 else (255,))


def ramp(name):
    return RAMPS[name] if isinstance(name, str) else name


def mix(a, b, t):
    a, b = ramp(a), ramp(b)
    out = []
    for x, y in zip(a, b):
        p, q = rgb(x), rgb(y)
        out.append('#%02x%02x%02x' % tuple(round(p[i] + (q[i] - p[i]) * t) for i in range(3)))
    return out


def draw(rows, *ramps, size=16, relight=True):
    """Turn a character grid into an RGBA image.

    With relight, every '0' on the silhouette is treated as outline: it takes the darkest tone of
    the material it borders, one step lighter where the edge faces up or left. That is the vanilla
    item convention and keeps hand-drawn grids free of per-pixel outline bookkeeping.
    """
    rows = [r for r in rows.strip('\n').split('\n')] if isinstance(rows, str) else rows
    assert len(rows) == size, f'{len(rows)} rows'
    table = {'.': (0, 0, 0, 0), '*': (255, 255, 255, 255)}
    owner = {}
    for index, (keys, name) in enumerate(zip(KEYS, ramps)):
        for level, (k, c) in enumerate(zip(keys, ramp(name))):
            table[k] = rgb(c)
            owner[k] = (index, level)
    im = Image.new('RGBA', (size, size))
    for y, row in enumerate(rows):
        assert len(row) == size, f'row {y} has {len(row)} chars: {row!r}'
        for x, k in enumerate(row):
            im.putpixel((x, y), table[k])

    def at(x, y):
        return rows[y][x] if 0 <= x < size and 0 <= y < size else '.'

    if relight:
        for y in range(size):
            for x in range(size):
                if at(x, y) != '0':
                    continue
                up, left, down, right = at(x, y - 1), at(x - 1, y), at(x, y + 1), at(x + 1, y)
                if '.' not in (up, left, down, right):
                    continue
                material = 0
                for k in (down, right, up, left, at(x + 1, y + 1), at(x - 1, y - 1), at(x - 1, y + 1), at(x + 1, y - 1)):
                    if k in owner and owner[k][1] > 0:
                        material = owner[k][0]
                        break
                score = (up == '.') + (left == '.') - (down == '.') - (right == '.')
                im.putpixel((x, y), rgb(ramp(ramps[material])[1 if score > 0 else 0]))
    return im


SHADE = str.maketrans('54edEDyx', '43dcDCxw')


def grid(rows):
    return [r for r in rows.strip('\n').split('\n')] if isinstance(rows, str) else list(rows)


def sym(rows, shade=SHADE):
    """Mirror 8-wide rows into 16-wide ones, the right half one tone darker (light comes from the
    top left). Rows already 16 wide are kept as drawn, for asymmetric details."""
    out = []
    for r in grid(rows):
        out.append(r if len(r) == 16 else r + r[::-1].translate(shade))
    return out


def diag(rows, shade=SHADE, axis=15):
    """Mirror the upper-left triangle of a diagonal blade onto its lower-right half, one tone
    darker, so swords are symmetric about the line x + y = axis. Cells drawn below the axis
    override the mirror; ',' there forces transparency."""
    rows = [r.ljust(16, '.') for r in grid(rows)]
    out = []
    for y in range(16):
        row = ''
        for x in range(16):
            k = rows[y][x]
            if x + y > axis and k == '.':
                k = rows[axis - x][axis - y].translate(shade)
            row += '.' if k == ',' else k
        out.append(row)
    return out


def ring(rows, corners=True):
    """Wrap every filled shape in outline: empty cells touching a fill become '0'. With corners,
    diagonal contact counts too, which is how vanilla armor icons are outlined."""
    rows = grid(rows)
    h, w = len(rows), len(rows[0])
    near = [(0, 1), (1, 0), (0, -1), (-1, 0)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if corners else [])

    def filled(x, y):
        return 0 <= x < w and 0 <= y < h and rows[y][x] not in '.0'

    return [''.join('0' if k == '.' and any(filled(x + i, y + j) for i, j in near) else k
                    for x, k in enumerate(r)) for y, r in enumerate(rows)]


def paint(base, *layers):
    """Stack partial grids: any character but ' ' replaces the one below; ',' clears a cell."""
    rows = [list(r) for r in grid(base)]
    for layer in layers:
        for y, r in enumerate(grid(layer)):
            for x, k in enumerate(r):
                if k != ' ':
                    rows[y][x] = '.' if k == ',' else k
    return [''.join(r) for r in rows]


def over(base, top):
    out = base.copy()
    out.alpha_composite(top)
    return out


def strip(frames):
    """Stack frames vertically for an animated texture."""
    im = Image.new('RGBA', (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * f.height))
    return im


def save(kind, name, im, frametime=None):
    p = TEX / kind / (name + '.png')
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    meta = p.with_suffix('.png.mcmeta')
    if frametime:
        meta.write_text('{"animation":{"frametime":%d,"interpolate":true}}' % frametime)
    elif meta.exists() and im.height == im.width:
        meta.unlink()


def sheet(images, path, scale=8, columns=16, bg=(139, 139, 139, 255)):
    """Contact sheet used to review sprites against the inventory slot colour."""
    images = [im.crop((0, 0, im.width, im.width)) for im in images]
    rows = (len(images) + columns - 1) // columns
    out = Image.new('RGBA', (columns * 18 * scale, rows * 18 * scale), bg)
    for i, im in enumerate(images):
        big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        out.alpha_composite(big, ((i % columns) * 18 * scale + scale, (i // columns) * 18 * scale + scale))
    out.save(path)
