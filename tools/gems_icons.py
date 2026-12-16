"""Faceted gems, codex books and brooches on vanilla's craft (Epic 3, see docs/ICON_TEXTURES.md).

Vanilla's gems (diamond, emerald) are an 11 x 13 cut with a darker outline (one step lighter on the lit side), a one pixel
lit edge on the upper left, a table of a lighter tone, a body in two or three mids, a dark lower right and a white glint.  The
gems here are cut by that rule from a shape mask: a tone from the diagonal position, a lighter table, a lit edge and a glint.
The codexes and brooches have drawings of their own (see ART below).  Runs after tools/gaps.py and tools/trinkets.py and writes
only textures/item.

    python tools/gems_icons.py [name ...] [--out DIR]
"""
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from atelier import RAMPS, draw, ring  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'


def cut(mask, glint=((0, 0),), table=2.4, bias=0):
    """mask: rows of '#' (inside the stone).  Returns 16 rows of tone digits 1..5 with '*' glints; ring() adds the outline."""
    rows = [r for r in mask.strip('\n').split('\n')]
    h, w = len(rows), max(len(r) for r in rows)
    ox, oy = (16 - w) // 2, (16 - h) // 2
    ins = {(x + ox, y + oy) for y, r in enumerate(rows) for x, k in enumerate(r) if k == '#'}
    cx = sum(x for x, _ in ins) / len(ins)
    cy = sum(y for _, y in ins) / len(ins)
    out = [['.'] * 16 for _ in range(16)]
    for x, y in ins:
        s = (x - cx) + (y - cy) + bias
        t = 5 if s <= -4.5 else 4 if s <= -1.2 else 3 if s <= 1.6 else 2 if s <= 4.2 else 1
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
        if d <= table and t < 5:
            t += 1  # the table
        edge_up = (x, y - 1) not in ins
        edge_left = (x - 1, y) not in ins
        edge_down = (x, y + 1) not in ins
        edge_right = (x + 1, y) not in ins
        if (edge_up or edge_left) and t < 5:
            t += 1  # the lit rim
        if (edge_down or edge_right) and t > 1:
            t -= 1  # the shaded rim
        out[y][x] = str(min(5, max(1, t)))
    inner = sorted((x + y, y, x) for x, y in ins if all(p in ins for p in ((x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1))))
    if inner:
        _, gy, gx = inner[0]
        out[gy][gx] = '*'
    return ring([''.join(r) for r in out], corners=False)


ART = {}


def art(name, rows, *ramps):
    ART[name] = (rows, ramps)


# a pointed rhombus cut (the blood drop of the Vesper)
art('bloodstone', cut("""
....##....
...####...
..######..
.########.
##########
.########.
..######..
...####...
....##....
"""), 'crimson')
# a tall six-sided crystal prism
art('iolite', cut("""
...##...
..####..
.######.
########
########
########
########
########
.######.
..####..
"""), 'violet')
# a round cabochon, deep red
art('hemolite', cut("""
...####...
.########.
.########.
##########
##########
##########
.########.
.########.
..######..
""", table=3.2), 'blood')
# a falling tear
art('nyx_tear', cut("""
...##...
...##...
..####..
.######.
.######.
########
########
.######.
..####..
"""), 'veil')


def rows16(s):
    r = [x.ljust(16, '.') for x in s.strip('\n').split('\n')]
    return r + ['.' * 16] * (16 - len(r))


# ---- codexes: one object each (the three were the vanilla book recoloured) ---------------------------------------------
# Vesper: an upright tome of oxblood leather: a spine, parchment edges, a buckled strap and a gold bat
art('codex_vesper', ring(rows16("""
................
................
...444444444....
...2433333EA....
...24e3e3eEA....
...24eeeeeEA....
...243e3e3EA....
...2433333EA....
...2dddeddEA....
...2cddedcEA....
...2433333EA....
...2432222EA....
...2EEEEEEEA....
"""), corners=False), 'crimson', 'gold', 'parch')

# Frost: an open book, two pages of rune lines over steel-blue covers with a frosted edge
art('codex_frost', ring(rows16("""
................
................
................
...EEEEE..EEEEE.
..EDDDDEEEDDDDE.
.EDCCDDDEDDCCDDE
.EDDDDDDEDDDDDDE
.EDCCDCDEDCCDCDE
.EDDDDDDEDDDDDDE
.EDCDCDDEDCDDCDE
.EEEEEEEEEEEEEEE
..34444444444443
...3555555555.
"""), corners=False), 'steel', 'bone', 'snow')


# ---- brooches: four pins that were one drawing (a stone on a diagonal needle) ---------------------------------------------
def canvas():
    return [['.'] * 16 for _ in range(16)]


def put(g, cells):
    for (x, y), k in cells.items():
        if 0 <= x < 16 and 0 <= y < 16:
            g[y][x] = k


def flower(cx, cy, r, ramp='45'):
    """A rose seen from the front: a lit rim, a spiral of two petal tones, a dark heart."""
    c = {}
    for y in range(16):
        for x in range(16):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            if d <= r:
                ang = int((x - cx) * 2 + (y - cy)) % 3
                c[(x, y)] = '2' if d < 1.3 else ('3' if (d < 2.4 and ang == 0) else '4')
    for (x, y), k in list(c.items()):
        if k != '2' and ((x - 1, y) not in c or (x, y - 1) not in c):
            c[(x, y)] = '5'
        elif k != '2' and ((x + 1, y) not in c or (x, y + 1) not in c):
            c[(x, y)] = '3'
    return c


def flat(g):
    return [''.join(r) for r in g]


g = canvas()
put(g, flower(6.5, 5.5, 4.2))
# two leaves and a stem under a gold pin bar
put(g, {(9, 9): 'C', (10, 9): 'D', (11, 10): 'C', (12, 10): 'D', (12, 11): 'C', (8, 10): 'C', (9, 11): 'D', (10, 12): 'C'})
for x in range(2, 12):
    g[12][x] = 'e' if x % 3 else 'd'
g[13][2] = 'c'
g[13][3] = 'c'
art('bloodrose_clasp', ring(flat(g), corners=False), 'rose', 'gold', 'venom')

# a black rose on a silver pin, three drooping thorns
g = canvas()
put(g, flower(7.5, 5.0, 3.9))
put(g, {(7, 9): 'C', (7, 10): 'C', (8, 11): 'C', (5, 10): 'D', (4, 10): 'D', (10, 10): 'D', (11, 10): 'D', (8, 12): 'C'})
for x in range(3, 13):
    g[13][x] = 'e' if x % 3 else 'd'
art('wither_rose_pin', ring(flat(g), corners=False), 'ink', 'silver', 'ash')

# a clasp: a black-violet crystal in a bracket of silver
g = canvas()
put(g, {(7, 1): '5', (8, 1): '4', (6, 2): '5', (7, 2): '4', (8, 2): '3', (9, 2): '3', (5, 3): '5', (6, 3): '4', (7, 3): '4', (8, 3): '3', (9, 3): '2', (10, 3): '2',
        (5, 4): '4', (6, 4): '4', (7, 4): '3', (8, 4): '3', (9, 4): '2', (10, 4): '2', (5, 5): '4', (6, 5): '3', (7, 5): '3', (8, 5): '2', (9, 5): '2', (10, 5): '1',
        (5, 6): '3', (6, 6): '3', (7, 6): '2', (8, 6): '2', (9, 6): '1', (10, 6): '1', (6, 7): '2', (7, 7): '2', (8, 7): '1', (9, 7): '1'})
put(g, {(4, 7): 'e', (4, 8): 'd', (5, 9): 'd', (6, 10): 'e', (7, 10): 'd', (8, 10): 'd', (9, 10): 'e', (10, 9): 'd', (11, 8): 'd', (11, 7): 'e'})
for x in range(4, 12):
    g[12][x] = 'e' if x % 2 else 'd'
art('umbral_quartz_clasp', ring(flat(g), corners=False), 'ink', 'silver', 'violet')

# a crescent of moonsteel with a tooth hanging from its lower horn
g = canvas()
for y in range(16):
    for x in range(16):
        o = (x - 7.5) ** 2 + (y - 5.5) ** 2 <= 4.8 ** 2
        i = (x - 9.3) ** 2 + (y - 4.4) ** 2 <= 3.9 ** 2
        if o and not i:
            up = (x - 7.5) ** 2 + (y - 5.5 - 1) ** 2 > 4.8 ** 2 or (x - 1 - 7.5) ** 2 + (y - 5.5) ** 2 > 4.8 ** 2
            g[y][x] = '5' if (x + y) < 11 else '4' if (x + y) < 14 else '3'
put(g, {(4, 10): 'c', (4, 11): 'D', (3, 11): 'D', (4, 12): 'E', (4, 13): 'E', (5, 12): 'D', (5, 11): 'C'})
art('moon_tooth_brooch', ring(flat(g), corners=False), 'moon', 'gold', 'ivory')


# ---- output --------------------------------------------------------------------------------------------------------------
def images(only=None):
    return {n: draw(rows, *ramps) for n, (rows, ramps) in ART.items() if not only or n in only}


def main(only=None, out=None):
    out = Path(out) if out else ITEM
    out.mkdir(parents=True, exist_ok=True)
    imgs = images(only)
    for n, im in imgs.items():
        im.save(out / f'{n}.png')
    return imgs


if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = next((a[6:] for a in sys.argv[1:] if a.startswith('--out=')), None)
    print(len(main(only or None, out)), 'icons')
