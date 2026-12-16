"""Rings and belts with their own silhouettes (Epic 3, see docs/ICON_TEXTURES.md).

tools/gaps_art.py drew every ring as the same tilted band with a stone and every belt as the same strap with a round buckle, so
nine rings and five belts were one icon in different colours. This module redraws the rings and two belts, each with its own setting or cut, on the same
16x16 canvas and the same ramps (SPECS in gaps_art.py). It runs after tools/gaps.py, which wrote the old ones.

Rings (the gem is the second ramp, the band the first):
  garnet_signet     a square seal plate in a frame             kings_signet      a three-pronged crown holding a jewel
  sanguine_signet   a teardrop gem between two claws           iolite_ring       an octagonal stone in four prongs
  silver_seal_ring  a round seal disc with a cross engraved    veil_silver_ring  three tiny stones in a trefoil on a thin band
  cinder_opal_band  a wide band with a flat opal cabochon      vermilion_band    two interlocked bands and a small stone
  howlers_band      a wide band with a crescent inlay
Belts (crimson_cincture and pelt_girdle keep the old strap and framed stone with an edge of their own; the other three are drawn
from scratch with their own palettes and silhouettes, pass 2):
  crimson_cincture  two sash tails hanging from the knot       pelt_girdle       a fur fringe and a pelt tail
  blaze_sash        a flame-edged cloth sash, a knot and two fringed tails
  gehenite_girdle   black iron lames with silver rims around a faceted violet gem
  bandolier_belt    a diagonal leather strap with four brass shells

    python tools/trinkets.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, draw, save  # noqa: E402
from gaps_art import SPECS, band, canvas, finish, put, tones  # noqa: E402


def outline(c, holes=False):
    """Put a '0' around every filled cell on the outside (atelier.draw then colours it from the material and relights the lit sides).
    The hole of a ring stays open unless holes is set."""
    ext = [[False] * 16 for _ in range(16)]
    st = [(x, y) for x in range(16) for y in range(16) if (x in (0, 15) or y in (0, 15)) and c[y][x] == '.']
    while st:
        x, y = st.pop()
        if ext[y][x]:
            continue
        ext[y][x] = True
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < 16 and 0 <= ny < 16 and c[ny][nx] == '.' and not ext[ny][nx]:
                st.append((nx, ny))
    out = [r[:] for r in c]
    for y in range(16):
        for x in range(16):
            if c[y][x] == '.' and (ext[y][x] or holes) and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and c[y + dy][x + dx] not in '.0'
                                                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = '0'
    return out


def rows(c):
    return [''.join(r) for r in c]


# ---------------------------------------------------------------- rings
SETTINGS = {
    # x, y, key: digits are the band's metal ramp, letters the stone's
    'garnet_signet': [
        (5, 1, '4'), (6, 1, '5'), (7, 1, '4'), (8, 1, '4'), (9, 1, '3'), (10, 1, '3'),
        (5, 2, '4'), (6, 2, 'd'), (7, 2, 'e'), (8, 2, 'd'), (9, 2, 'c'), (10, 2, '2'),
        (5, 3, '4'), (6, 3, 'c'), (7, 3, 'e'), (8, 3, 'c'), (9, 3, 'b'), (10, 3, '2'),
        (5, 4, '3'), (6, 4, 'b'), (7, 4, 'c'), (8, 4, 'b'), (9, 4, 'a'), (10, 4, '2'),
        (5, 5, '3'), (6, 5, '2'), (7, 5, '2'), (8, 5, '2'), (9, 5, '1'), (10, 5, '1')],
    'kings_signet': [
        (5, 0, '4'), (7, 0, '5'), (9, 0, '4'),
        (5, 1, '4'), (6, 1, '3'), (7, 1, 'e'), (8, 1, '3'), (9, 1, '3'),
        (5, 2, '4'), (6, 2, 'd'), (7, 2, 'f'), (8, 2, 'c'), (9, 2, '2'),
        (5, 3, '3'), (6, 3, 'c'), (7, 3, 'd'), (8, 3, 'b'), (9, 3, '2'),
        (5, 4, '3'), (6, 4, '2'), (7, 4, '2'), (8, 4, '2'), (9, 4, '1')],
    'sanguine_signet': [
        (7, 0, 'f'),
        (6, 1, 'd'), (7, 1, 'e'), (8, 1, 'c'),
        (6, 2, 'c'), (7, 2, 'e'), (8, 2, 'b'),
        (5, 3, 'c'), (6, 3, 'd'), (7, 3, 'c'), (8, 3, 'b'), (9, 3, 'a'),
        (6, 4, 'b'), (7, 4, 'b'), (8, 4, 'a'),
        (4, 3, '4'), (4, 4, '3'), (10, 3, '3'), (10, 4, '2'), (5, 5, '3'), (9, 5, '2')],
    'iolite_ring': [
        (6, 1, 'e'), (7, 1, 'f'), (8, 1, 'd'), (9, 1, 'c'),
        (5, 2, 'd'), (6, 2, 'e'), (7, 2, 'e'), (8, 2, 'd'), (9, 2, 'c'), (10, 2, 'b'),
        (5, 3, 'c'), (6, 3, 'd'), (7, 3, 'd'), (8, 3, 'c'), (9, 3, 'b'), (10, 3, 'a'),
        (6, 4, 'b'), (7, 4, 'c'), (8, 4, 'b'), (9, 4, 'a'),
        (4, 2, '4'), (4, 3, '3'), (11, 2, '3'), (11, 3, '2'), (6, 5, '4'), (9, 5, '2')],
    'silver_seal_ring': [
        (6, 0, '4'), (7, 0, '5'), (8, 0, '4'), (9, 0, '3'),
        (5, 1, '4'), (6, 1, 'd'), (7, 1, 'a'), (8, 1, 'd'), (9, 1, 'c'), (10, 1, '2'),
        (5, 2, '4'), (6, 2, 'a'), (7, 2, 'a'), (8, 2, 'a'), (9, 2, 'a'), (10, 2, '2'),
        (5, 3, '3'), (6, 3, 'c'), (7, 3, 'a'), (8, 3, 'c'), (9, 3, 'b'), (10, 3, '2'),
        (6, 4, '3'), (7, 4, '2'), (8, 4, '2'), (9, 4, '1')],
    'veil_silver_ring': [
        (7, 1, 'e'), (8, 1, 'c'), (7, 2, 'c'), (8, 2, 'b'),
        (3, 3, 'e'), (4, 3, 'c'), (3, 4, 'c'), (4, 4, 'b'),
        (11, 3, 'e'), (12, 3, 'c'), (11, 4, 'c'), (12, 4, 'a'),
        (6, 5, '4'), (9, 5, '3')],
    'cinder_opal_band': [
        (5, 2, 'd'), (6, 2, 'e'), (7, 2, 'f'), (8, 2, 'e'), (9, 2, 'd'),
        (4, 3, 'c'), (5, 3, 'd'), (6, 3, 'e'), (7, 3, 'e'), (8, 3, 'f'), (9, 3, 'd'), (10, 3, 'c'),
        (4, 4, 'b'), (5, 4, 'c'), (6, 4, 'd'), (7, 4, 'c'), (8, 4, 'd'), (9, 4, 'b'), (10, 4, 'a'),
        (5, 5, 'a'), (6, 5, 'b'), (7, 5, 'b'), (8, 5, 'a'), (9, 5, 'a')],
    'howlers_band': [
        (6, 1, 'e'), (7, 1, 'd'), (8, 1, 'c'),
        (5, 2, 'd'), (6, 2, 'c'),
        (5, 3, 'c'), (6, 3, 'b'),
        (5, 4, 'b'), (6, 4, 'b'), (7, 4, 'a'), (8, 4, 'a'),
        (7, 5, '4')],
}
BANDS = {   # cx, cy, rx, ry, thick
    'garnet_signet': (7.5, 9.9, 4.9, 3.7, .44),
    'kings_signet': (7.5, 10.0, 5.2, 3.7, .44),
    'sanguine_signet': (7.5, 9.9, 5.0, 3.8, .4),
    'iolite_ring': (7.5, 9.9, 5.0, 3.8, .42),
    'silver_seal_ring': (7.5, 10.1, 5.0, 3.6, .44),
    'veil_silver_ring': (7.5, 9.9, 5.3, 4.1, .34),
    'cinder_opal_band': (7.5, 9.8, 5.6, 3.9, .5),
    'howlers_band': (7.5, 9.8, 5.6, 3.9, .5),
}


def ring(name):
    c = canvas()
    if name == 'vermilion_band':
        band(c, 5.6, 10.2, 4.4, 4.2, .4)
        band(c, 9.8, 10.2, 4.4, 4.2, .4)
        # the second band passes over the first on the right and under it on the left: re-lay the overlap
        for y in range(16):
            for x in range(16):
                nx, ny = (x + .5 - 5.6) / 4.4, (y + .5 - 10.2) / 4.2
                if 6 <= x <= 7 and 1 - .4 <= math.hypot(nx, ny) <= 1.0:
                    c[y][x] = '3' if y < 10 else '2'
        put(c, [(7, 4, 'e'), (8, 4, 'c'), (7, 5, 'c'), (8, 5, 'b'), (6, 4, '4'), (9, 4, '3')])
        return outline(c)
    band(c, *BANDS[name])
    put(c, SETTINGS[name])
    return outline(c)


# ---------------------------------------------------------------- belts
# The old strap with its framed stone is kept as the base (it is clean and reads well); each belt adds what makes it its own at the
# edges and below, where the silhouette is: tails, a flame hem, plates, a fur fringe, cartridges.
def belt(name):
    from gaps_art import belt_icon
    c = [list(r) for r in belt_icon(name in ('gehenite_girdle', 'bandolier_belt', 'crimson_cincture'), 'efdcdbba')]
    if name == 'crimson_cincture':
        # a thicker sash and two tails hanging from the knot
        for x in range(0, 16):
            if c[7][x] in '234' and not 3 < x < 12:
                c[6][x] = '4'
        put(c, [(5, 13, '4'), (6, 13, '3'), (5, 14, '3'), (6, 14, '3'), (5, 15, '2'), (6, 15, '1'),
                (9, 13, '3'), (10, 13, '2'), (9, 14, '3'), (10, 14, '2'), (10, 15, '1'), (9, 15, '2')])
    elif name == 'pelt_girdle':
        # a fringe of fur along the top edge and a pelt tail at the right
        for x in range(0, 16):
            if 3 < x < 12:
                continue
            h = (2, 3, 2, 3, 0, 0, 0, 0, 0, 0, 0, 0, 3, 2, 3, 2)[x]
            for k in range(h):
                c[6 - k][x] = 'fdeedc'[(k + x) % 5] if k < 2 else 'f'
        put(c, [(12, 11, 'd'), (13, 11, 'e'), (14, 11, 'd'), (12, 12, 'c'), (13, 12, 'd'), (14, 12, 'c'), (13, 13, 'c'), (14, 13, 'b'), (13, 14, 'b')])
    return outline(c, holes=False)


# ---------------------------------------------------------------------------------------------- belts drawn from scratch
BLAZE = [
    '................',
    '................',
    '..y...y...y.....',
    '.ywy.ywy.ywy....',
    '.dydddydddydd...',
    '.dddddddddddcd..',
    '.cccycccycccccd.',
    '.bbbbbbbbbbbbcb.',
    '.aaaaaaaaaaaabb.',
    '..aaaaaaaaaa.bb.',
    '...........cbcbb',
    '...........cb.cb',
    '...........bb.bb',
    '...........gg.gg',
    '...........hg.hg',
    '................',
]
BLAZE_PAL = dict(a='#6e1408', b='#a82a10', c='#d9501a', d='#f58a2c', y='#ffc83c', w='#fff0a0', g='#e6b84a', h='#9a6a20')

_L = ['.e.ee', '.cbcd', '.dbcc', '.cbcc', '.bbbb', '.a.aa']
_G = ['essrqe', 'esrrqe', 'esrqqe', 'esrrqe', 'errqqe', 'eqqqqe']
GEHENITE = ['................', '.......ee.......', '......esre......', '.....esrrqe.....']
for _l, _g in zip(_L, _G):
    GEHENITE.append(_l + _g + _l[::-1])
GEHENITE += ['......eqqe......', '.......ee.......']
GEHENITE += ['.' * 16] * (16 - len(GEHENITE))
GEHENITE_PAL = dict(a='#17151f', b='#2d2c3a', c='#4a4960', d='#7a789a', e='#c8cde0', q='#2a0e4a', r='#7a2ff0', s='#d8b4ff')


def bandolier_rows():
    """A diagonal strap four cells wide from the top left to the bottom right, lit on its upper edge, with four brass shells (two
    cells wide, three tall, a red cap and a dark side) standing across it."""
    g = [['.'] * 16 for _ in range(16)]
    for i in range(12):
        x, y = i + 1, i + 1
        for dx, ch in ((0, 'd'), (1, 'c'), (2, 'c'), (3, 'b')):
            if x + dx < 16:
                g[y][x + dx] = ch
        for dx, ch in ((0, 'c'), (1, 'b'), (2, 'b'), (3, 'a')):
            if x + dx < 16 and g[y + 1][x + dx] == '.':
                g[y + 1][x + dx] = ch
    for (x, y) in ((2, 1), (5, 4), (8, 7), (11, 10)):
        for dy, (c1, c2) in enumerate((('r', 'r'), ('u', 'v'), ('u', 'v'))):
            g[y + dy][x] = c1
            g[y + dy][x + 1] = c2
    return [''.join(r) for r in g]


BANDOLIER_PAL = dict(a='#2a1608', b='#5a3414', c='#7e4c20', d='#a86c34', u='#f0c85a', v='#b08428', r='#c43a1c')
SCRATCH = {'blaze_sash': (lambda: BLAZE, BLAZE_PAL, '#2a0a06'), 'gehenite_girdle': (lambda: GEHENITE, GEHENITE_PAL, '#08070d'),
           'bandolier_belt': (bandolier_rows, BANDOLIER_PAL, '#140a04')}


def paint(rows, pal, edge):
    """Fill the cells with the palette's colours and add a one-cell outline outside the shape."""
    from PIL import Image
    hexrgb = lambda h: tuple(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    fill = {(x, y) for y in range(16) for x in range(16) if rows[y][x] != '.'}
    for (x, y) in fill:
        im.putpixel((x, y), hexrgb(pal[rows[y][x]]) + (255,))
    for (x, y) in fill:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if 0 <= n[0] < 16 and 0 <= n[1] < 16 and n not in fill:
                im.putpixel(n, hexrgb(edge) + (255,))
    return im


def render(name):
    if name in SCRATCH:
        make, pal, edge = SCRATCH[name]
        return paint(make(), pal, edge)
    shape, variant, metal, gem, extra = SPECS[name]
    gemramp = RAMPS.get(gem, gem)
    if shape == 'ring':
        return draw(rows(ring(name)), RAMPS[metal], gemramp)
    return draw(rows(belt(name)), RAMPS[metal], gemramp, RAMPS[extra])


NAMES = ['garnet_signet', 'kings_signet', 'sanguine_signet', 'iolite_ring', 'silver_seal_ring', 'veil_silver_ring', 'cinder_opal_band',
         'vermilion_band', 'howlers_band', 'crimson_cincture', 'pelt_girdle', 'blaze_sash', 'gehenite_girdle', 'bandolier_belt']


def main(sheet_path=None):
    ims = []
    for n in NAMES:
        im = render(n)
        save('item', n, im)
        ims.append(im)
    print('trinkets', len(ims))
    return ims


if __name__ == '__main__':
    main()
