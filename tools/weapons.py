"""Signature weapons on a vanilla footprint (Epic 3, see docs/ICON_TEXTURES.md).

The unique weapons were drawn corner to corner and larger than vanilla's tools (median 101 px against 60 for the axes, hoes,
pickaxes and the bow).  This module redraws them on vanilla's footprint: a tool is a three pixel wide stair-step handle (dark
left edge, lit centre, darkest right edge: the iron hoe's) with a small head, a gun is a compact side view, and the
head of every weapon is a silhouette of its own.  Drawings are 16x16 character grids (atelier.draw): digits are the first ramp
(the metal), a-f the second (the wood or the grip), A-F the third (an accent) and u-z the fourth.  Runs after tools/gaps.py,
tools/blades.py, tools/trinkets.py; writes only textures/item and the socket overlays of the same items.

    python tools/weapons.py [name ...] [--out DIR] [--sheet FILE]
"""
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from atelier import RAMPS, draw, ring  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'


def stick(rows, s, y0, y1=13, tail=True, mid='bc'):
    """Vanilla's handle: rows y0..y1, three cells per row centred on x = s - y: dark left edge 'c', lit centre
    ('e' and 'd' alternating) and the darkest right edge 'a'; a two cell tail below."""
    rows = [list(r.ljust(16, '.')) for r in rows]
    for y in range(y0, y1 + 1):
        x = s - y
        for dx, ch in ((-1, 'c'), (0, 'ed'[y % 2]), (1, 'a')):
            if 0 <= x + dx < 16:
                rows[y][x + dx] = ch
    if tail:
        x = s - y1 - 1
        for dx in (0, 1):
            rows[y1 + 1][x + dx] = 'a'
    return [''.join(r) for r in rows]


def head(rows, outline=True):
    rows = [r.ljust(16, '.') for r in rows.strip('\n').split('\n')]
    rows += ['.' * 16] * (16 - len(rows))
    return ring(rows, corners=False) if outline else rows


def compose(top, s, y0, y1=13, tail=True):
    """A head (ringed) with the stick drawn over it."""
    h = head(top)
    st = stick(['.' * 16] * 16, s, y0, y1, tail)
    out = []
    for hr, sr in zip(h, st):
        out.append(''.join(b if b != '.' else a for a, b in zip(hr, sr)))
    return out


def render(rows, *ramps):
    return draw(rows, *ramps)


ART = {}
# name -> (rows, ramps)


def art(name, rows, *ramps):
    ART[name] = (rows, ramps)


# ------------------------------------------------------------------------------------------------ scythes
# the snath runs from the lower left to the upper right; the blade sweeps from its top over to the left and hooks down
art('crimson_scythe', compose("""
................
......5555555...
....55444433332.
..55443......33.
.54..........32.
.5..............
""", 17, 4, 13), 'crimson', 'wood', 'gold')

# a long straight reaping blade that only hooks at the tip, a spur on its back
art('reaper_scythe', compose("""
................
..........55....
.5555555555443..
.5444444443322..
.52.222222......
.2..............
""", 17, 4, 13), 'iron', 'bark', 'gold')

# a thin crescent; the inner edge carries three hanging teeth
art('sanguine_scythe', compose("""
................
.....55555555...
...554444443332.
..54.3..3..3..2.
..5..2..2..2....
..2.............
""", 17, 4, 13), 'bloodsteel', 'wood', 'gold')

# a broad violet blade, a horn rising from its root, a burning edge
art('gehenite_reaper', compose("""
...........5....
..........55....
...55555555445..
..5544443333AA..
.543.22222AAA...
.5..............
""", 17, 4, 13), 'obsid', 'ink', 'ichor')

# a slim moonlit crescent with a gem at its root
art('last_night', compose("""
................
......555555....
....55444444433.
..5544......AA3.
.54..........A..
.5..............
""", 17, 4, 13), 'silver', 'obsid', 'garnet')

# a short sickle: a bone-bound grip and a rotten hooked blade
art('carrion_sickle', compose("""
................
.......5555.....
......544433....
.....54....43...
............43..
............33..
...........43...
.........A33....
""", 16, 8, 13), 'rot', 'bone', 'violet')

# a cleaver: a broad, square blade with a hanging hole on a short grip
art('ripper_cleaver', compose("""
................
.......555555...
......55444433..
......5444.433..
......5444.433..
.......33322....
""", 17, 6, 13), 'iron', 'bone', 'blood')


def kukris():
    """Two curved daggers crossed in an X, one pair: A rises to the upper right, B (its mirror) to the upper left."""
    a = {}
    for i in range(8):
        x, y = 6 + i, 9 - i
        a[(x, y)] = '5'
        if i < 7:
            a[(x + 1, y)] = '4' if i % 2 == 0 or i > 5 else '3'
    for x, y in ((6, 9), (7, 9), (7, 10), (8, 8), (9, 9)):  # the belly of the blade, a leaf swelling at two thirds
        pass
    for x, y, k in ((4, 9, 'E'), (6, 11, 'D'), (5, 10, 'd'), (4, 11, 'c'), (3, 12, 'd'), (2, 13, 'C'), (1, 14, 'B')):
        a[(x, y)] = k
    grid = [['.'] * 16 for _ in range(16)]
    shade = str.maketrans('54edcbEDCB32', '43dcbaDCBA21')
    for (x, y), k in a.items():
        grid[y][15 - x] = k.translate(shade)
    for (x, y), k in a.items():
        grid[y][x] = k
    return [''.join(r) for r in grid]


art('twin_kukris', ring([''.join(r) for r in kukris()], corners=False), 'steel', 'wood', 'gold')


def sword(cells):
    """A sword drawn on its upper-left half: cells {(x, y): tone} with x + y <= 15, mirrored about x + y = 15 one tone darker."""
    from atelier import diag
    rows = [['.'] * 16 for _ in range(16)]
    for (x, y), k in cells.items():
        rows[y][x] = k
    return ring(diag([''.join(r) for r in rows]), corners=False)


def line(a, b, k):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0))
    return {(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)): k for i in range(n + 1)}


# a broad pewter blade with a blood-red rune line, a horned guard, a bone grip
c = {}
for i, y in enumerate(range(1, 8)):
    c[(14 - i, y)] = 'E' if i > 0 else '4'
    c[(13 - i, y)] = '5'
for y, x in ((5, 7), (6, 6), (7, 5)):
    c[(x, y)] = '4'
c.update({(4, 5): '4', (5, 6): '3', (6, 7): '3', (7, 8): '3'})
c.update({(6, 9): 'e', (5, 9): 'c', (5, 10): 'd', (4, 10): 'c', (4, 11): 'e', (3, 11): 'c', (3, 12): 'D', (2, 12): 'C', (2, 13): 'C', (1, 14): 'B'})
art('grave_greatsword', sword(c), 'pewter', 'bone', 'blood')

# ------------------------------------------------------------------------------------------------ staffs
# a rose gem caged in four iron claws
art('hemomancer_staff', compose("""
................
..........2222..
.........23EE32.
.........3EFFE3.
.........3DEED3.
..........2332..
""", 17, 6, 13), 'iron', 'ink', 'rose')

# root fingers cradling a green stone
art('thornroot_staff', compose("""
................
.........5...5..
.........4...4..
.........34E43.
.........3EFE3..
..........333...
""", 17, 6, 13), 'bark', 'bark', 'venom')


def disc(cx, cy, r2, cells, k):
    for y in range(16):
        for x in range(16):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                cells[(x, y)] = k


def moonclaw():
    """A crescent moon blade (convex side toward the grip) on a short haft: Frost's signature."""
    g = [['.'] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            o = (x - 9.2) ** 2 + (y - 6.2) ** 2 <= 5.2 ** 2
            i = (x - 11.4) ** 2 + (y - 4.0) ** 2 <= 4.5 ** 2
            if o and not i:
                g[y][x] = '4'
    # tones: lit on the upper left rim, shade on the lower right
    out = [r[:] for r in g]
    for y in range(16):
        for x in range(16):
            if g[y][x] != '4':
                continue
            up = y == 0 or g[y - 1][x] == '.'
            left = x == 0 or g[y][x - 1] == '.'
            down = y == 15 or g[y + 1][x] == '.'
            right = x == 15 or g[y][x + 1] == '.'
            if up or left:
                out[y][x] = '5'
            elif down or right:
                out[y][x] = '3'
    rows = [''.join(r) for r in out]
    h = head('\n'.join(rows))
    st = stick(['.' * 16] * 16, 14, 8, 13)
    return [''.join(b if b != '.' else a for a, b in zip(hr, sr)) for hr, sr in zip(h, st)]


art('moonclaw', moonclaw(), 'moon', 'leather', 'silver')


def sunburst():
    c = {}
    disc(7.5, 7.5, 7.5, c, '4')
    for (x, y) in list(c):  # the rim of the disc is lit on the upper left and in shade on the lower right
        n = [(x + i, y + j) in c for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if not all(n):
            c[(x, y)] = '5' if x + y < 14 else '3'
    for x, y in ((7, 7), (8, 7), (7, 8), (8, 8)):
        c[(x, y)] = 'E'
    c[(7, 7)] = 'F'
    for x, y in ((7, 2), (8, 2), (7, 1), (7, 12), (8, 12), (8, 13), (2, 7), (2, 8), (1, 8), (12, 7), (12, 8), (13, 7),
                 (3, 3), (12, 3), (3, 12), (12, 12), (2, 2), (13, 2), (2, 13), (13, 13)):
        c[(x, y)] = '5' if x + y < 15 else '3'
    rows = [['.'] * 16 for _ in range(16)]
    for (x, y), k in c.items():
        rows[y][x] = k
    return ring([''.join(r) for r in rows], corners=False)


art('sunburst_pin', sunburst(), 'gold', 'iron', 'opal')

# ------------------------------------------------------------------------------------------------ guns
# side views, muzzle to the right, on a footprint of about 14 x 8: barrel, lock or body, grip, one detail
def gun(rows, *ramps):
    art_rows = head('\n'.join(rows))
    return art_rows, ramps


def put_gun(name, rows, *ramps):
    h = head('\n'.join(rows))
    ART[name] = (h, ramps)


put_gun('flintlock_pistol', [
    "................",
    "................",
    "................",
    "................",
    "......4.........",
    "...eee3555555555",
    "...ddd4333333333",
    "...ddc..........",
    "..eddc.3........",
    "..edc..3........",
    ".eddc...........",
    ".edc............",
], 'iron', 'wood', 'brass')

put_gun('silver_flintlock', [
    "................",
    "................",
    "................",
    "................",
    ".......3........",
    "...eeee355555C..",
    "...dddd4444444D.",
    "...ddcc3333333..",
    "..eddc..D.......",
    "..edc...D.......",
    ".eddc...........",
    ".edc............",
], 'silver', 'bark', 'gold')

put_gun('ember_pistol', [
    "................",
    "................",
    "................",
    "................",
    "......3.........",
    "...eeee555555EE.",
    "...ddddD4D4D4EF.",
    "...ddc.3333333..",
    "..eddc..3.......",
    "..edc...3.......",
    ".eddc...........",
    ".edc............",
], 'copper', 'rust', 'opal')

put_gun('pepperbox_revolver', [
    "................",
    "................",
    "................",
    "................",
    "......3.........",
    "...eeee55555D...",
    "...dddd4A4A4D...",
    "...ddcc3A3A3D...",
    "..eddc.4A4A4D...",
    "..edc...33333...",
    ".eddc...........",
    ".edc............",
], 'iron', 'wood', 'brass')

put_gun('blunderbuss', [
    "................",
    "................",
    "................",
    ".............5..",
    "...........55D..",
    "..........5D4...",
    ".....55555D43...",
    "..eee44444333...",
    ".edddd333.......",
    ".eddc.4.........",
    "edc.............",
    "dc..............",
], 'brass', 'wood', 'iron')

put_gun('double_barrel', [
    "................",
    "................",
    "................",
    "........5555555D",
    "......ee43333333",
    "....eedd45555555",
    "..eedddc.3333333",
    ".eddddc3.3.D....",
    "eddddc..33......",
    "edddc..3..3.....",
    "edcc...3333.....",
    ".dc.............",
], 'iron', 'wood', 'brass')

put_gun('eclipse_handcannon', [
    "................",
    "................",
    "................",
    "................",
    "......3....D..D.",
    "...eee3333DD33DD",
    "...dddyy333D333D",
    "...ddcyy333DD33D",
    "...ddc.2222D222.",
    "..eddc..........",
    "..edc...........",
    ".eddc...........",
    ".edc............",
], 'obsid', 'ink', 'gold', 'ichor')

put_gun('dragonmouth', [
    "................",
    "................",
    "................",
    "................",
    ".............EE.",
    "........555555EE",
    "....eeee33333.FE",
    "..eeddd4555555EE",
    ".eddddc.3333DE..",
    "eddddc.....D....",
    "edddc...........",
    ".dcc............",
], 'iron', 'wood', 'opal')

# ------------------------------------------------------------------------------------------------ crossbows
def line_cells(a, b):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]


def xbow(stage, style='hunter', bolt=None):
    """A crossbow on vanilla's layout: the limb arcs across the upper left, the stock runs down to the right.  stage 0..3 pulls the
    string back toward the stock (0 is the resting string), bolt is None, 'arrow' or 'firework'."""
    g = {}
    for y in range(16):
        for x in range(16):
            d = ((x - 11) ** 2 + (y - 11) ** 2) ** .5
            if (8.2 if style == 'arbalest' else 8.6) <= d <= (10.6 if style == 'arbalest' else 10.3) and x <= 10 and y <= 10:
                g[(x, y)] = 'L'
    for y in range(7, 15):  # the stock, three cells wide on the main diagonal
        for dx, k in ((-1, 'e'), (0, 'd'), (1, 'b')):
            g[(y + dx, y)] = k
    g[(14, 14)] = 'b'
    g[(10, 12)] = 'c'
    g[(10, 13)] = 'c'
    g[(9, 13)] = 'a'
    if style == 'repeater':  # a box magazine above the stock with a gear on its side
        for y in range(6, 10):
            for x in range(10, 13):
                g[(x, y)] = 'd' if y > 6 else 'e'
        g[(11, 8)] = 'D'
        g[(10, 7)] = 'b'
    if style == 'arbalest':  # a stone set in the stock, spikes at the limb tips
        g[(11, 11)] = 'E'
        g[(12, 12)] = 'E'
        g[(0, 10)] = '5'
        g[(10, 0)] = '5'
    # the limb: lit on the outer rim, shade on the inside of the curve
    out = {}
    for (x, y), k in g.items():
        if k != 'L':
            out[(x, y)] = k
            continue
        up = (x, y - 1) not in g
        left = (x - 1, y) not in g
        out[(x, y)] = '5' if (up or left) else '3' if ((x + 1, y) not in g or (x, y + 1) not in g) else '4'
    n = (6 + stage, 6 + stage) if stage else (6, 6)
    string = set(line_cells((1, 10), n) + line_cells(n, (10, 1)))
    if bolt:
        for x, y in line_cells((n[0], n[1]), (2, 2)):
            out[(x, y)] = 'e' if bolt == 'arrow' else 'E'
        out[(2, 2)] = '5' if bolt == 'arrow' else 'F'
    rows = [['.'] * 16 for _ in range(16)]
    for (x, y), k in out.items():
        rows[y][x] = k
    ringed = ring([''.join(r) for r in rows], corners=False)
    rows = [list(r) for r in ringed]
    for x, y in string:
        if 0 <= x < 16 and 0 <= y < 16 and rows[y][x] in '.0':
            rows[y][x] = 'y'
    return [''.join(r) for r in rows]


XBOW = {'hunters_crossbow': ('hunter', ('iron', 'bark', 'copper', 'bone')), 'gehenite_arbalest': ('arbalest', ('obsid', 'ink', 'ichor', 'ichor'))}
for _n, (_st, _r) in XBOW.items():
    art(_n + '_standby', xbow(0, _st), *_r)
    for _i in range(3):
        art(f'{_n}_pulling_{_i}', xbow(_i + 1, _st, bolt='arrow' if _i else None), *_r)
    art(_n + '_arrow', xbow(3, _st, bolt='arrow'), *_r)
    art(_n + '_firework', xbow(3, _st, bolt='firework'), *_r)
art('repeating_crossbow', xbow(0, 'repeater'), 'brass', 'wood', 'gold', 'bone')


# ------------------------------------------------------------------------------------------------ output
SOCKETED = 'crimson_scythe reaper_scythe sanguine_scythe gehenite_reaper last_night carrion_sickle ripper_cleaver twin_kukris grave_greatsword hemomancer_staff thornroot_staff moonclaw flintlock_pistol silver_flintlock ember_pistol pepperbox_revolver double_barrel dragonmouth eclipse_handcannon hunters_crossbow gehenite_arbalest repeating_crossbow'.split()


def spots(images, n):
    """n socket spots (an L of three cells) that are opaque in every frame; the lit, mid-tone cells first, far from each other."""
    def solid(im, x, y, dark):
        p = im.getpixel((x, y))
        return p[3] and sum(p[:3]) > dark
    for dark in (120, 70, 0):
        cand = [(abs(x - 7.5) + abs(y - 7.5), x, y) for y in range(15) for x in range(15)
                if all(solid(im, i, j, dark) for im in images for i, j in ((x, y), (x + 1, y), (x, y + 1)))]
        for gap in (4, 3, 2, 1):
            chosen = []
            for _, x, y in sorted(cand):
                if all(abs(x - a) + abs(y - b) >= gap for a, b in chosen):
                    chosen.append((x, y))
                if len(chosen) == n:
                    return chosen
    raise ValueError('no socket room')


def write_sockets(name, frames, out):
    n = sum((ITEM / f'socket_{name}_{i}.png').exists() for i in range(3))
    if not n:
        return 0
    for i, (x, y) in enumerate(spots(frames, n)):
        m = Image.new('RGBA', (16, 16))
        m.putpixel((x, y), (255, 255, 255, 255))
        m.putpixel((x + 1, y), (190, 190, 190, 255))
        m.putpixel((x, y + 1), (150, 150, 150, 255))
        m.save(Path(out) / f'socket_{name}_{i}.png')
    return n


def images(only=None):
    return {n: render(rows, *ramps) for n, (rows, ramps) in ART.items() if not only or n in only}


def main(only=None, out=None):
    out = Path(out) if out else ITEM
    out.mkdir(parents=True, exist_ok=True)
    imgs = images(only)
    for n, im in imgs.items():
        im.save(out / f'{n}.png')
    for n in SOCKETED:
        frames = [im for k, im in imgs.items() if k == n or (k.startswith(n + '_') and k[len(n) + 1:].split('_')[0] in ('standby', 'pulling', 'arrow', 'firework'))]
        if frames:
            write_sockets(n, frames, out)
    return imgs


if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = next((a[6:] for a in sys.argv[1:] if a.startswith('--out=')), None)
    imgs = main(only or None, out)
    print(len(imgs), 'weapon icons')
