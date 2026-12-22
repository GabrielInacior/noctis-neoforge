"""Art of the third gear round (docs/GEAR.md section 2.7): the waterskin in four states, the Moon Farglass, two trim templates and their trim patterns,
seven boss trophies (block textures) and the scope ring of the farglass. Hand-written grids and pattern functions, deterministic; no vanilla pixel is read.

    python tools/tex_gear3.py [--sheet FILE]

Grids are 16 rows of 16 characters, '.' is empty, 'O' is the outline colour of the palette (a one pixel outline is added all round), every other
character is a key of the palette. Shading follows the vanilla reading: light from the upper left, shade at the lower right.
"""
import argparse
import math
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tex_gear2 import grid, rgb, mixc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources/assets/noctis/textures'
ITEM, BLOCK, MISC, EQ = RES / 'item', RES / 'block', RES / 'misc', RES / 'entity/equipment'
TRIM = RES / 'trims/entity'

# ---------------------------------------------------------------- the waterskin: four states, each its own silhouette (a full skin is round, an empty one hangs limp)
SKIN = dict(O='#2a1a10', t='#f2dcb2', a='#d8a870', b='#b07a48', c='#8a5a30', d='#5a3a1e', w='#d2a468', W='#8a6038', s='#efe2b8', S='#a88c58', q='#9ee0ff', Q='#4a90d0', x='#4a3a2a')
# the pips on the bottom row show the swallows left: lit blue drops, spent ones dark. A full skin bulges, an empty one hangs in folds.


def skin(rows, pips):
    rows = [r.ljust(16, '.') for r in rows] + ['.' * 16] * (16 - len(rows))
    row = list('.' * 16)
    for i, on in enumerate(pips):
        row[4 + i * 3] = 'q' if on else 'x'
        row[5 + i * 3] = 'Q' if on else 'x'
    rows[14] = ''.join(row)
    return grid(rows, SKIN)


def skin_full():
    return skin([
        "................", "......wWw.......", "......wWw.......", ".....ssSSs......", "......abbc......", "...s.abbbbc.....", "..s.aabbbbbcc...", "..s.aabbbbbbbc..",
        "..s.atbbbbbbbcd.", "..s.abbbbbbbbcd.", "...sabbbbbbbccd.", "...saabbbbbccd..", "....abbbbbbcdd..", ".....cccccddd..."], (1, 1, 1))


def skin_two():
    return skin([
        "................", "......wWw.......", "......wWw.......", ".....ssSSs......", "......abbc......", "...s.abbbbc.....", "..s..aabbbbcc...", "..s..atbbbbbbc..",
        "..s..abbbbbbbcd.", "...s.abbbbbbbcd.", "...s.aabbbbbccd.", "....sabbbbbccd..", ".....abbbbbcdd..", "......cccccdd..."], (1, 1, 0))


def skin_one():
    return skin([
        "................", "......wWw.......", "......wWw.......", ".....ssSSs......", "......abbc......", "....s.abbbc.....", "...s..abbbbc....", "...s..atbbbbc...",
        "....s.abbbbcd...", "....s.aabbbcd...", ".....sabbbbcd...", ".....sabbbccd...", "......abbbcdd...", ".......cccdd...."], (1, 0, 0))


def skin_empty():
    return skin([
        "................", "......wWw.......", "......wWw.......", ".....ssSSs......", "......abcb......", "....s.abcbc.....", "....s.abbcbd....", "....s.acbbcd....",
        ".....sabcbcd....", ".....sacbbcd....", "......abcbd.....", "......acbcd.....", ".......bcd......", ".......cdd......"], (0, 0, 0))


# ---------------------------------------------------------------- the Moon Farglass: three sections on the diagonal, a flared objective with a cold lens, silver bands, a pale blue barrel
GLASS = dict(O='#101c3c', a='#f0f8ff', b='#a8d4f6', c='#6aa6e0', d='#4a7fcb', e='#2f5296', k='#ddb860', K='#a07a28', n='#1a2850', L='#7ae0ff', l='#2f90c0', h='#ffffff', m='#e6edf6', M='#8e9db6')


def farglass():
    """Built from the geometry (a centre line from the eyepiece at the lower left to the objective at the upper right, sections of growing width,
    shaded across the line from the lit upper left to the shaded lower right) so that every section keeps a clean edge."""
    cells = {}
    x0, y0, x1, y1 = 1.6, 14.0, 12.8, 2.6
    n = 12.0
    dx, dy = (x1 - x0) / n, (y1 - y0) / n
    # sections along the line (t from 0 to n): half width, kind
    sections = [(0, 2.2, 1.15, 'eye'), (2.2, 2.9, 1.5, 'band'), (2.9, 6.4, 1.55, 'tube'), (6.4, 7.1, 1.95, 'band'), (7.1, 10.4, 1.95, 'tube'), (10.4, 11.3, 2.5, 'band'), (11.3, 12.2, 2.9, 'bell')]
    for ix in range(16):
        for iy in range(16):
            px, py = ix + .5, iy + .5
            t = ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy)
            u = ((px - x0) * (-dy) + (py - y0) * dx) / math.hypot(dx, dy)  # across the line, negative toward the upper left
            for lo, hi, w, kind in sections:
                if lo <= t < hi and abs(u) <= w:
                    f = u / w  # -1 lit .. 1 shaded
                    if kind == 'band':
                        ch = 'm' if f < -.2 else ('M' if f < .5 else 'n')
                    elif kind == 'bell':
                        ch = 'a' if f < -.55 else ('b' if f < 0 else ('c' if f < .6 else 'd'))
                    elif kind == 'eye':
                        ch = 'K' if f > .1 else 'k'
                    else:
                        ch = 'a' if f < -.6 else ('b' if f < -.05 else ('c' if f < .5 else 'd'))
                    cells[(ix, iy)] = ch
            if 12.2 <= t < 12.9 and abs(u) <= 2.75:  # the lens: a pale ellipse across the open end, as wide as the bell
                f = u / 2.75
                cells[(ix, iy)] = 'h' if abs(f) < .4 and t < 12.6 else ('L' if f < .15 else 'l')
    rows = []
    for y in range(16):
        rows.append(''.join(cells.get((x, y), '.') for x in range(16)))
    return grid(rows, GLASS)


# ---------------------------------------------------------------- smithing templates: a tablet engraved with the glyph of its pattern (vanilla: a slab with a cyan glyph; own shapes and stones)
def tablet(body, glyph, rows):
    """A tablet in the colours of body (hi, mid, lo, outline) with the glyph rows ('x' glyph, 'y' glyph shade) laid over its middle."""
    hi, mid, lo, out = (rgb(c) for c in body)
    mask = ["................", "................", "...aaaaaaaaaa...", "..abbbbbbbbbbc..", "..abbbbbbbbbbc..", "..abbbbbbbbbbc..", "..abbbbbbbbbbc..", "..abbbbbbbbbcc..",
            "..abbbbbbbbbcd..", "..abbbbbbbbbcd..", "..abbbbbbbbccd..", "..abbbbbbbbccd..", "...cccccccccdd.."]
    mask = [r.ljust(16, '.') for r in mask] + ['.' * 16] * (16 - len(mask))
    mask[12] = "...cccccccccd..."
    pal = dict(O=body[3], a=body[0], b=body[1], c=body[2], d=body[2])
    pal.update(glyph[1])
    rows = [r.ljust(16, '.') for r in rows]
    out_rows = []
    for y in range(16):
        r = list(mask[y])
        for x in range(16):
            g = rows[y][x] if y < len(rows) else '.'
            if g != '.' and r[x] != '.':
                r[x] = g
        out_rows.append(''.join(r))
    return grid(out_rows, pal)


GLYPH_MOON = (None, dict(x='#9fe8ff', y='#3aa0d0', z='#e8fbff'))
GLYPH_TALON = (None, dict(x='#ff9a6a', y='#c0402a', z='#ffd8b0'))


def template_crescent():
    return tablet(('#e6eaf2', '#b4bccc', '#7e88a0', '#2a3248'), GLYPH_MOON, [
        "", "", "", "....zxxx........", "...zxy..........", "...xy...........", "...xy....x......", "...xy...........", "...xyy.....x....", "....xyyy........", ".....xxyyy......", ])


def template_talon():
    return tablet(('#a8957c', '#6e5a48', '#40322a', '#1c1410'), GLYPH_TALON, [
        "", "", "", "....zx....zx....", "....xy....xy....", ".....xy....xy...", ".....xy....xy...", "......xy....xy..", "......xy....xy..", ".......xy....y..", ".......y.....y..", ])


# ---------------------------------------------------------------- trim patterns (64x32 humanoid and humanoid_leggings): the eight greys of minecraft:trims/color_palettes/trim_palette
G = {k: (v, v, v, 255) for k, v in zip('abcdefgh', (0xe0, 0xc0, 0xa0, 0x80, 0x60, 0x40, 0x20, 0x00))}


def _put(im, x, y, k):
    if 0 <= x < 64 and 0 <= y < 32:
        im.putpixel((x, y), G[k])


def _rows(im, ox, oy, rows):
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != '.':
                _put(im, ox + i, oy + j, c)


CRESCENT = ["..aab.", ".abc..", "abc...", "abc...", "abc...", ".abd..", "..bcdd"]
CRESCENT_SMALL = [".ab.", "ab..", "ab..", ".bc."]
TALON = ["a..a..a", "ab.ab.ab", ".bc.bc.bc", ".c..c..c", "..d..d..d", "...d..d..d"]
TALON_SMALL = ["a.a.a", ".b.b.b", "..c.c.c"]


def trim_humanoid(big, small, band):
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    # helmet: a line over the brow on the four sides of the head (rows 11..12), the crest on the top
    for x0 in (0, 8, 16, 24):
        for x in range(x0, x0 + 8):
            _put(im, x, 11, band[(x + 0) % len(band)])
    # chest: the glyph on the front, a spine on the back, a shoulder mark on the arms
    _rows(im, 21, 22, big)
    for y in range(21, 31):
        _put(im, 36, y, 'b')
        _put(im, 35, y, 'c')
    _rows(im, 45, 21, small)
    _rows(im, 41, 21, small)
    # boots and shins: a band on the lower legs
    for x in range(0, 16):
        _put(im, x, 28, 'd')
        _put(im, x, 29, 'c')
    return im


def trim_leggings(big, small, band):
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    for x in range(16, 40):  # the belt of the leggings (rows 20..21 of the body faces)
        _put(im, x, 20, band[x % len(band)])
        _put(im, x, 21, 'c')
    _rows(im, 5, 21, small)  # the front of the right leg (x 4..8)
    _rows(im, 9, 21, small)
    for x in range(0, 16):
        _put(im, x, 27, 'd')
    return im


# ---------------------------------------------------------------- the scope ring of the farglass: black outside, a cold moonlit rim, a dark vignette, ticks and a gap crosshair
def scope(size=256):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - c, y - c) / (size / 2)
            if r >= 1.0:
                im.putpixel((x, y), (0, 0, 0, 255))
            elif r > .985:
                im.putpixel((x, y), (16, 24, 52, 255))
            elif r > .965:
                im.putpixel((x, y), (168, 212, 246, 255))  # the bright rim
            elif r > .945:
                im.putpixel((x, y), (74, 127, 203, 255))
            elif r > .93:
                im.putpixel((x, y), (20, 32, 66, 255))
            elif r > .60:
                a = int(220 * ((r - .60) / .33) ** 2.2)  # vignette toward the rim
                im.putpixel((x, y), (6, 10, 26, min(230, a)))
            # the faint ticks and the crosshair, inside the clear circle
            dx, dy = x - c, y - c
            if r < .93:
                on_h = abs(dy) < .8 and (abs(dx) > size * .035)
                on_v = abs(dx) < .8 and (abs(dy) > size * .035)
                if (on_h or on_v) and r < .55:
                    im.putpixel((x, y), (168, 212, 246, 120))
                for k in range(1, 6):
                    t = size * .09 * k
                    if (abs(dy) < 1.2 and abs(abs(dx) - t) < .8 and abs(dx) > size * .035) or (abs(dx) < 1.2 and abs(abs(dy) - t) < .8 and abs(dy) > size * .035):
                        if r < .5:
                            im.putpixel((x, y), (200, 232, 255, 190))
    return im


# ---------------------------------------------------------------- boss trophies: a 32x32 sheet of four 16x16 regions, used by the models of tools/gear3.py
# A (0,0) the emblem face, B (16,0) the plinth stone, C (0,16) the accent material, D (16,16) the dark back and border
def noise_tile(base, spread, seed, size=16):
    rng = random.Random(seed)
    im = Image.new('RGBA', (size, size))
    for y in range(size):
        for x in range(size):
            k = rng.random()
            c = mixc(rgb(base[0]), rgb(base[1]), k) if len(base) == 2 else rgb(base[0])
            im.putpixel((x, y), tuple(int(max(0, min(255, v + (rng.random() - .5) * spread))) for v in c) + (255,))
    return im


def paste_grid(sheet, ox, oy, rows, pal):
    g = grid(rows, pal, outline=False)
    sheet.alpha_composite(g, (ox, oy))


def trophy_sheet(emblem_rows, emblem_pal, stone, accent, dark, seed):
    sh = Image.new('RGBA', (32, 32), (0, 0, 0, 255))
    # D: dark back with a lit frame
    d = noise_tile((dark, mixc_hex(dark, '#000000', .35)), 14, seed + 'd')
    sh.alpha_composite(d, (16, 16))
    # B: the plinth stone, laid in courses
    b = noise_tile((stone, mixc_hex(stone, '#000000', .3)), 18, seed + 'b')
    for y in (5, 10):
        for x in range(16):
            b.putpixel((x, y), rgb(mixc_hex(stone, '#000000', .55)) + (255,))
    for y0, xs in ((0, (3, 11)), (6, (7, 15)), (11, (2, 10))):
        for x in xs:
            for y in range(y0, min(16, y0 + 5)):
                b.putpixel((x, y), rgb(mixc_hex(stone, '#000000', .55)) + (255,))
    sh.alpha_composite(b, (16, 0))
    # C: the accent (metal or bone), with a bright top edge
    c = noise_tile((accent, mixc_hex(accent, '#000000', .25)), 10, seed + 'c')
    for x in range(16):
        c.putpixel((x, 0), rgb(mixc_hex(accent, '#ffffff', .35)) + (255,))
        c.putpixel((x, 15), rgb(mixc_hex(accent, '#000000', .45)) + (255,))
    sh.alpha_composite(c, (0, 16))
    # A: the emblem, on a dark disc of the plate
    paste_grid(sh, 0, 0, emblem_rows, emblem_pal)
    return sh


def mixc_hex(a, b, t):
    return '#%02x%02x%02x' % mixc(rgb(a), rgb(b), t)


TROPHY = {}


def emblem(inner):
    """Fourteen rows inside a one pixel border ('O'); a row shorter than fourteen is padded with plate ('p') to the right, centred glyphs are written full width."""
    rows = [r[:14].ljust(14, 'p') for r in inner][:14]
    rows += ['p' * 14] * (14 - len(rows))
    return ['O' * 16] + ['O' + r + 'O' for r in rows] + ['O' * 16]


# wolf: a skull of bone in front view with two ears and fangs, on a grey-blue plate
TROPHY['trophy_wolf'] = dict(
    stone='#6a7080', accent='#cfc6ae', dark='#2a2e3a', rows=emblem([
        'pppppppppppppp',
        'ppEEppppppEEpp',
        'pEEEEppppEEEEp',
        'pEEeEEEEEEeEEp',
        'ppEEEEEEEEEEpp',
        'pEEEEEEEEEEEEp',
        'pEkkkEEEEkkkEp',
        'pEkkkEEEEkkkEp',
        'pEEkEEEEEEkEEp',
        'ppEEEEkkEEEEpp',
        'pppEEEkkEEEppp',
        'pppEEwEEwEEppp',
        'ppppEwEEwEpppp',
        'pppppppppppppp']),
    pal=dict(O='#14161c', p='#3a4054', E='#e6e0cc', e='#b4ac94', k='#14161c', w='#ffffff'))

# fang: a bat with spread wings and two long fangs, on a red plate
TROPHY['trophy_fang'] = dict(
    stone='#6a2a34', accent='#d8c8a8', dark='#2a0c14', rows=emblem([
        'pppppppppppppp',
        'pbbppppppppbbp',
        'bbbbppppppbbbb',
        'bbbbbbppbbbbbb',
        'bpbbbbbBBbbbbp',
        'ppbbbbBBBBbbpp',
        'pppbbBeBBeBbpp',
        'ppppbBBBBBBbpp',
        'pppppBBWWBBppp',
        'pppppbBWWBbppp',
        'ppppppbWWbpppp',
        'ppppppbWWbpppp',
        'pppppppWWppppp',
        'pppppppppppppp']),
    pal=dict(O='#14080c', p='#4a1620', b='#1c0c10', B='#34141c', W='#f2ecd8', e='#ff3a4a'))

# hunter: a silver cross-star over a ring, dark leather plate
TROPHY['trophy_hunter'] = dict(
    stone='#6a5a46', accent='#c8ccd6', dark='#2a2218', rows=emblem([
        'pppppppSSppppp',
        'pppppppSSppppp',
        'pppppppSSppppp',
        'pppppSSSSSSppp',
        'ppppSSsSSsSSpp',
        'pSSSSsppppsSSp',
        'pSSSSSSSSSSSSp',
        'pSSSSsppppsSSp',
        'ppppSSsSSsSSpp',
        'pppppSSSSSSppp',
        'pppppppSSppppp',
        'pppppppSSppppp',
        'pppppppSSppppp',
        'pppppppppppppp']),
    pal=dict(O='#14110c', p='#3c3226', S='#e6edf6', s='#8e9db6'))

# draugr: a double-bitted axe on a plank shield
TROPHY['trophy_draugr'] = dict(
    stone='#5a626e', accent='#9aa6b4', dark='#1c2028', rows=emblem([
        'pppppppppppppp',
        'pAAAppppppAAAp',
        'AAaAAppppAAaAA',
        'AAaaAAhhAAaaAA',
        'AAaaaAhhAaaaAA',
        'pAAAAAhhAAAAAp',
        'ppAAAAhhAAAApp',
        'pppppphhpppppp',
        'pppppphhpppppp',
        'pppppphhpppppp',
        'pppppphhpppppp',
        'pppppphhpppppp',
        'pppppphhpppppp',
        'pppppppppppppp']),
    pal=dict(O='#0e1016', p='#2c3240', A='#cfd8e4', a='#7e8aa0', h='#a8743c'))

# cinder: an ember crystal in a cracked black plate
TROPHY['trophy_cinder'] = dict(
    stone='#3a2c2c', accent='#e0603a', dark='#160c0c', rows=emblem([
        'pppppppEEppppp',
        'pppppppEEppppp',
        'ppppppEEyEpppp',
        'pppppEEyyEEppp',
        'ppppEEyyYyEEpp',
        'pppEEyyYYYyEEp',
        'pppEEyYYYYyEEp',
        'pppEEyyYYYyEEp',
        'ppppEEyyYyEEpp',
        'pppppEEyyEEppp',
        'ppppppEEEEpppp',
        'pppppppEEppppp',
        'pppppppEpppppp',
        'pppppppppppppp']),
    pal=dict(O='#0c0606', p='#241616', E='#c8341e', e='#8a2014', y='#ff9a3a', Y='#fff0a0'))

# void: a pale eye among stars, on a violet plate
TROPHY['trophy_void'] = dict(
    stone='#3a3060', accent='#9b7bff', dark='#120c28', rows=emblem([
        'pspppppppppspp',
        'pppppppppspppp',
        'ppppeeeeeepppp',
        'pppeEEEEEEeppp',
        'ppeEEIIIIEEepp',
        'peEEIIvvIIEEep',
        'peEIIvvvvIIEep',
        'peEEIIvvIIEEep',
        'ppeEEIIIIEEepp',
        'pppeEEEEEEeppp',
        'ppppeeeeeepppp',
        'psppppppppppsp',
        'pppppsppppppps',
        'pppppppppppppp']),
    pal=dict(O='#08041a', p='#1c1440', s='#e6dcff', e='#5a3ca8', E='#9b7bff', I='#e6dcff', v='#ffffff'))

# seraph: one broken wing of white feathers with a gold edge, on a deep violet plate
TROPHY['trophy_seraph'] = dict(
    stone='#5a4a78', accent='#e8d8a0', dark='#1a1030', rows=emblem([
        'pppppppppppppp',
        'pppppppppWWWWp',
        'ppppppppWwwwWp',
        'pppppppWwwwWpp',
        'ppppppWwwwWWpp',
        'pppppWwwwWWppp',
        'ppppWwwwWWpppp',
        'pppWwwwWWppGpp',
        'ppWwwwWWpppGpp',
        'pWwwWWppppGppp',
        'pWwWWppppGpppp',
        'pWWpppGGppppppp',
        'pppppGpppppppp',
        'pppppppppppppp']),
    pal=dict(O='#0c0618', p='#2c1c4c', W='#f6f2ff', w='#c8bce8', G='#e8c040'))


def trophy_images():
    out = {}
    for k, t in TROPHY.items():
        rows = t['rows']
        out[k] = trophy_sheet(rows, t['pal'], t['stone'], t['accent'], t['dark'], k)
    return out


# ---------------------------------------------------------------- the registry of what is drawn here
ICONS = {'waterskin': skin_full, 'waterskin_two': skin_two, 'waterskin_one': skin_one, 'waterskin_empty': skin_empty, 'moon_farglass': farglass,
         'crescent_armor_trim_smithing_template': template_crescent, 'talon_armor_trim_smithing_template': template_talon}


def pattern_images():
    return {
        'crescent': (trim_humanoid(CRESCENT, CRESCENT_SMALL, 'bcb'), trim_leggings(CRESCENT, CRESCENT_SMALL, 'bcb')),
        'talon': (trim_humanoid(TALON, TALON_SMALL, 'cdc'), trim_leggings(TALON, TALON_SMALL, 'cdc')),
    }


def build():
    return {k: f() for k, f in ICONS.items()}


def sheet(path, scale=8):
    items = build()
    cell = 16 * scale + 8
    sh = Image.new('RGBA', (cell * len(items), cell + 3 * 32 * 4 // 1), (68, 68, 78, 255))
    for i, (k, im) in enumerate(items.items()):
        sh.alpha_composite(im.resize((16 * scale, 16 * scale), Image.NEAREST), (i * cell + 4, 4))
    for i, (k, im) in enumerate(trophy_images().items()):
        sh.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 136 + 4, cell + 4))
    sh.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet')
    a = ap.parse_args()
    for d in (ITEM, BLOCK, MISC, TRIM / 'humanoid', TRIM / 'humanoid_leggings'):
        d.mkdir(parents=True, exist_ok=True)
    for k, im in build().items():
        im.save(ITEM / (k + '.png'))
    scope().save(MISC / 'moon_lens.png')
    for k, im in trophy_images().items():
        im.save(BLOCK / (k + '.png'))
    for k, (h, l) in pattern_images().items():
        h.save(TRIM / 'humanoid' / (k + '.png'))
        l.save(TRIM / 'humanoid_leggings' / (k + '.png'))
    if a.sheet:
        sheet(a.sheet)
    print('wrote', len(ICONS), 'icons,', len(TROPHY), 'trophy sheets,', len(pattern_images()), 'trim patterns')
