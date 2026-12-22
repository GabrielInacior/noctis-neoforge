"""Painting kit of the armour beauty pass (docs/GEAR.md, section "Armour art").

Every piece of every plain-gear armour set, icon or worn layer, is drawn as ASCII grids of *zones* and *decals* and turned into pixels by one shader,
so that all fifteen sets share one light (top left), one bevel rule and one outline rule, and nothing is noise: every pixel is a decision.

Zones (a flat tone). P Q R are *plates*: each is bevelled where it meets anything that is not the same plate letter (top and left edges lit, bottom and
right edges shaded), so a block of P between seams of p reads as a raised plate. p q r L l M V are flat tones, bevelled only at the silhouette.
    P p L   ramp A at tone 2, 1, 3          Q q l   ramp B at tone 2, 1, 3          R r M   ramp C at tone 2, 1, 3          V  the dark opening (face, hood)
Decals (a fixed colour; they do not take part in the bevel)
    0..4 ramp A dark..light   5..9 ramp B dark..light   j..n ramp C dark..light   x X *  glow ramp G dark, mid, bright   u U +  ramp H dark, mid, bright
    w white spark    o outline colour    v deep shadow    k void    . empty
X * U + are the emissive pixels of a set whose palette says glow=True (they also go into the *_glow layer).
The ramps run dark to light and shift hue as they climb (shadows cooler and deeper, lights warmer): see PAL.
"""
import io
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
JAR = Path.home() / '.gradle/caches/neoformruntime/artifacts/minecraft_26.1.2_client.jar'


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def R(*hexes):
    return [rgb(h) for h in hexes]


# ---------------------------------------------------------------------------------------------------------- palettes
# A main metal or hide, B second material (trim, enamel, fur, cord), C third (undertone), G and H glow / gem accents, out outline, glow emissive.
PAL = {
    'frostgold': dict(
        A=R('#4e2e22', '#8c5a2a', '#cd9437', '#f0c85a', '#fff0a8'), B=R('#34508c', '#5b8fcf', '#8cc4f0', '#c4e8ff', '#f6fcff'),
        C=R('#5a6c94', '#8498bc', '#b4c4de', '#dae6f4', '#ffffff'), G=R('#5a9ad8', '#bfe8ff', '#ffffff'), H=R('#8c5a2a', '#f0c85a', '#fff6c0'),
        out='#2a1620', glow=False),
    'silver': dict(
        A=R('#323c5e', '#5f6f98', '#97a9cc', '#cfdcf0', '#fcfeff'), B=R('#232a46', '#3a4570', '#55639a', '#7a8cbc', '#a4b6dc'),
        C=R('#3c2a6c', '#6a4cb0', '#9a80e0', '#c8b4ff', '#eee4ff'), G=R('#5a42a8', '#a48ae8', '#f0e8ff'), H=R('#55639a', '#97a9cc', '#ffffff'),
        out='#171c32', glow=False),
    'spirit_iron': dict(
        A=R('#1f3b42', '#36665f', '#5fa593', '#98d8c0', '#e0fff0'), B=R('#3f6a78', '#6a9fb0', '#9ccad4', '#cdeef0', '#f4ffff'),
        C=R('#141f28', '#22343a', '#33494f', '#4a666a', '#6a8a8a'), G=R('#1a9a90', '#4ff0d8', '#d8fff8'), H=R('#5fa593', '#98d8c0', '#ffffff'),
        out='#0c1a1e', glow=True),
    'moonsteel': dict(
        A=R('#121a3a', '#22337a', '#3a58b0', '#6c90dc', '#b8d8ff'), B=R('#4a5a8a', '#8a9cc8', '#c4d4f0', '#eaf2ff', '#ffffff'),
        C=R('#0a0f26', '#141d44', '#1f2d62', '#2e4486', '#4460aa'), G=R('#6a8ad8', '#b8d0ff', '#f4f8ff'), H=R('#b8802c', '#ffd060', '#fff4b8'),
        out='#080c1e', glow=True),
    'sunstone': dict(
        A=R('#6a2410', '#b84a14', '#ee8a20', '#ffc23c', '#fff2a0'), B=R('#d49a24', '#ffd04c', '#fff09a', '#fffbd0', '#ffffff'),
        C=R('#3e1808', '#64300e', '#8a4a12', '#b06a1a', '#d48a28'), G=R('#ff7a22', '#ffc040', '#fff6c0'), H=R('#8a1c14', '#e0482a', '#ff9060'),
        out='#3c1408', glow=True),
    'vermilion': dict(
        A=R('#40101c', '#801a26', '#c4322c', '#ee6038', '#ffa070'), B=R('#6e3c18', '#b47a24', '#e8b440', '#fbdc7c', '#fff6c4'),
        C=R('#1c0c14', '#321420', '#4c2030', '#6a3040', '#884858'), G=R('#7a1020', '#e0283c', '#ff8a94'), H=R('#b47a24', '#fbdc7c', '#ffffff'),
        out='#22080c', glow=False),
    'gehenite': dict(
        A=R('#0a0710', '#1b1426', '#302440', '#4b3c60', '#766890'), B=R('#3a1810', '#6a2c14', '#9a4418', '#c46a24', '#f09a40'),
        C=R('#05030a', '#0d0814', '#170f22', '#241833', '#34264a'), G=R('#9a2a10', '#ff5a1c', '#ffc060'), H=R('#ff9a40', '#ffd070', '#fff4c0'),
        out='#04020a', glow=True),
    'lapis': dict(
        A=R('#0e1648', '#1e3496', '#3358cc', '#5f88ee', '#a8c4ff'), B=R('#5a3c10', '#a07418', '#dcaa30', '#ffd85c', '#fff4a8'),
        C=R('#080c2c', '#101a58', '#1a2a80', '#2a42b0', '#4062d8'), G=R('#a07418', '#ffd04c', '#fff4b0'), H=R('#2a42b0', '#5f88ee', '#d8e4ff'),
        out='#060a28', glow=False),
    'emerald': dict(
        A=R('#05382a', '#0d7040', '#1faa58', '#5ce08c', '#c8ffe4'), B=R('#6e4a14', '#b8861c', '#ecc03c', '#ffe880', '#fff8c8'),
        C=R('#031f18', '#07382a', '#0c5238', '#147450', '#20a070'), G=R('#9affc8', '#d8fff0', '#ffffff'), H=R('#b8861c', '#ffe880', '#ffffff'),
        out='#03221a', glow=False),
    'bloodstone': dict(
        A=R('#14111a', '#26222e', '#3e3a48', '#5e5a6a', '#8a8698'), B=R('#3a3844', '#5a5866', '#82808e', '#a8a6b4', '#d0cfda'),
        C=R('#2a0c10', '#4a141c', '#6a1e28', '#8a2c36', '#a8404a'), G=R('#5a0814', '#b01a30', '#ff6a7a'), H=R('#ff9aa4', '#ffd0d4', '#ffffff'),
        out='#0a080e', glow=False),
    'wolfhide': dict(
        A=R('#34200f', '#5a3820', '#835230', '#ad7a48', '#d9a874'), B=R('#6e6658', '#9a937f', '#c4bda8', '#e6e0cc', '#faf6ea'),
        C=R('#241408', '#3a2412', '#543620', '#724a2c', '#8e6238'), G=R('#a89870', '#d8cca0', '#f4ecd0'), H=R('#4a4640', '#7a766c', '#aaa498'),
        out='#1c0f08', glow=False),
    'batskin': dict(
        A=R('#170c22', '#321a4a', '#52306e', '#7a4e98', '#a87cc4'), B=R('#4e3a5a', '#7a6088', '#a890b4', '#cdb8d8', '#ece0f2'),
        C=R('#0c0614', '#1a0e2a', '#2a1840', '#3e2860', '#583c82'), G=R('#7a1428', '#e0284a', '#ff8090'), H=R('#a890b4', '#cdb8d8', '#ffffff'),
        out='#0c0612', glow=True),
    'shroud': dict(
        A=R('#243348', '#425a78', '#6c88a8', '#a0bcd6', '#d8ecf8'), B=R('#1e7a82', '#38c0c4', '#78ecdc', '#b8fff0', '#f0ffff'),
        C=R('#141c2c', '#222f44', '#34445e', '#4a5e7a', '#667c98'), G=R('#28a8b0', '#70f0e0', '#e0fffc'), H=R('#78ecdc', '#b8fff0', '#ffffff'),
        out='#0e1624', glow=True),
    'boneplate': dict(
        A=R('#5e4e3c', '#9c8a68', '#cfc09a', '#ecdfb8', '#fff8e2'), B=R('#3c2818', '#5e4228', '#8a6038', '#b48850', '#d8b070'),
        C=R('#261c14', '#3a2c20', '#54402c', '#705840', '#8e7454'), G=R('#8a6418', '#d8a830', '#fff0a0'), H=R('#8e7454', '#cfc09a', '#fff8e2'),
        out='#231a12', glow=False),
    'chitin': dict(
        A=R('#200a1c', '#48163a', '#732456', '#a63a76', '#d86a9c'), B=R('#0e5a58', '#1ea098', '#48d8c0', '#98f4dc', '#e0fff4'),
        C=R('#12060e', '#240c1a', '#3a1428', '#52203a', '#72304e'), G=R('#a06a1c', '#e8b030', '#fff0a0'), H=R('#4a3ab0', '#8a78f0', '#c8c0ff'),
        out='#12060e', glow=True),
}

ZONE = {'P': ('A', 2), 'p': ('A', 1), 'L': ('A', 3), 'Q': ('B', 2), 'q': ('B', 1), 'l': ('B', 3), 'R': ('C', 2), 'r': ('C', 1), 'M': ('C', 3), 'V': None}
DECAL = {}
for _i, _c in enumerate('01234'):
    DECAL[_c] = ('A', _i)
for _i, _c in enumerate('56789'):
    DECAL[_c] = ('B', _i)
for _i, _c in enumerate('jklmn'):
    DECAL[_c] = ('C', _i)
for _i, _c in enumerate('xX*'):
    DECAL[_c] = ('G', _i)
for _i, _c in enumerate('uU+'):
    DECAL[_c] = ('H', _i)
GLOW_CHARS = set('X*U+')


def color(pal, key, idx):
    """A tone of a ramp; a fractional idx blends the two neighbours (the half steps of the grain and of the form light)."""
    ramp = pal[key]
    idx = max(0, min(len(ramp) - 1, idx))
    lo = int(idx)
    if lo == idx or lo + 1 >= len(ramp):
        return ramp[lo]
    return mix(ramp[lo], ramp[lo + 1], idx - lo)


def decal_color(pal, ch):
    if ch == 'w':
        return (255, 255, 255)
    if ch == 'o':
        return rgb(pal['out'])
    if ch == 'k':
        return (12, 8, 16)
    if ch == 'v':
        return mix(rgb(pal['out']), pal['A'][0], .5)
    key, i = DECAL[ch]
    return color(pal, key, i)


def _components(rows):
    """Size of the connected area (4-neighbour) of every zone pixel, for the interior gradient."""
    h, w = len(rows), len(rows[0])
    size = {}
    seen = set()
    for y in range(h):
        for x in range(w):
            ch = rows[y][x]
            if ch in ZONE and ch != 'V' and (x, y) not in seen:
                stack, comp = [(x, y)], []
                seen.add((x, y))
                while stack:
                    cx, cy = stack.pop()
                    comp.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and rows[ny][nx] == ch:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
                for p in comp:
                    size[p] = len(comp)
    return size


def _hash(a, b, c):
    v = ((a + 11) * 73856093 ^ (b + 17) * 19349663 ^ (c + 23) * 83492791) & 0xffffffff
    v = (v ^ (v >> 13)) * 0x5bd1e995 & 0xffffffff
    return ((v ^ (v >> 15)) & 0xffff) / 65535.0


def _grain(x, y, seed, pct):
    """Clustered mottling: two cells of noise (2 px and 1 px) so that the light and dark pixels gather in small clouds like the faces of vanilla armour."""
    n = .6 * _hash(x // 2, y // 2, seed) + .4 * _hash(x, y, seed + 101)
    lo, hi = .5 - pct / 200.0, .5 + pct / 200.0
    return 1 if n > hi else (-1 if n < lo else 0)


def shade(rows, pal, *, wrap=False, grad=True, edge_up=True, edge_down=True, form=False, grain=0, seed=0):
    """rows: list of equal-length strings. Returns {(x, y): (rgb, glow)}. `wrap`: left and right outside count as the same zone (a band that goes around a box).
    `edge_up` / `edge_down`: the outside above and below counts as a different zone (the piece has a rim there).
    `form`: light the face as a rounded volume (the left column one tone lighter, the right column one darker, top left light). `grain` (percent) and `seed`:
    that share of the flat pixels step one tone up or down by a fixed hash, the hammer marks of metal, the pores of hide."""
    h, w = len(rows), len(rows[0])
    comp = _components(rows) if grad else {}
    out = {}

    def at(x, y):
        if y < 0:
            return None if edge_up else 'same'
        if y >= h:
            return None if edge_down else 'same'
        if x < 0 or x >= w:
            return 'same' if wrap else None
        return rows[y][x]

    for y in range(h):
        for x in range(w):
            ch = rows[y][x]
            if ch == '.':
                continue
            if ch in DECAL or ch in 'wovk':
                out[(x, y)] = (decal_color(pal, ch), pal['glow'] and ch in GLOW_CHARS)
                continue
            if ch == 'V':
                out[(x, y)] = ((14, 10, 20), False)
                continue

            def diff(n):
                # P Q R are plates: they bevel against anything that is not the same plate (other zones, openings, the edge of the piece);
                # decals count as part of the plate. The other zone letters are flat tones and bevel only at the silhouette.
                if n is None or n == '.':
                    return True
                return ch in 'PQR' and n in ZONE and n != ch

            u, l, d, r = diff(at(x, y - 1)), diff(at(x - 1, y)), diff(at(x, y + 1)), diff(at(x + 1, y))
            key, base = ZONE[ch]
            t = base + max(-1, min(2, int(u) + int(l) - int(d) - int(r)))
            if grad and (x, y) in comp and comp[(x, y)] >= 18 and not (u or l or d or r):
                f = (x / max(1, w - 1) + y / max(1, h - 1)) / 2
                t += 1 if f < .28 else (-1 if f > .72 else 0)
            if form and w >= 3:
                t += (.5 if x == 0 else 0) - (.5 if x == w - 1 else 0)
            if grain and ch in 'PpQRLl':
                t += .5 * _grain(x, y, seed, grain)
            out[(x, y)] = (color(pal, key, t), False)
    return out


def mirror_rows(half, shift_right=True):
    """A half map (the left half, centre last) to the full row. The right half is a mirror."""
    return [r + r[::-1] for r in half]


def outline_icon(cells, pal, size=16):
    full = dict(cells)
    oc = rgb(pal['out'])
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells:
                full[n] = (oc, False)
    return full


def to_image(cells, size):
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    for (x, y), (c, _g) in cells.items():
        if 0 <= x < size[0] and 0 <= y < size[1]:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


class Vanilla:
    """Vanilla sprites for the review sheets (read from the client jar, never copied into the repo)."""
    def __init__(self, jar=JAR):
        self.z = zipfile.ZipFile(jar)

    def get(self, path):
        return Image.open(io.BytesIO(self.z.read('assets/minecraft/textures/' + path))).convert('RGBA')

    def item(self, name):
        return self.get(f'item/{name}.png')

    def layer(self, mat, kind):
        return self.get(f'entity/equipment/{kind}/{mat}.png')
