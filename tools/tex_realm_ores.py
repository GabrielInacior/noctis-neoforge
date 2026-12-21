"""Ores of the two realms (20/12/2026, docs/ORES.md): hand-drawn faces for the Gehena and Limiar ore families.

    python tools/tex_realm_ores.py                 write textures/block/<ore>.png (+ _glow, _s, _glow_s for the lit ones)
    python tools/tex_realm_ores.py --sheet OUT.png compare sheet: vanilla ore, ours at 1:1 and 8x, one row per realm family

Why a new generator and not another form in tex_ore.py: tex_ore.py gives each mineral a SHAPE but lays it out with a seeded random
placement, so two realms' coal or gold are the same stamp on another rock.  Here every face is a hand-placed drawing.  A piece is a
small ASCII silhouette (`#` is body, shaded by the rule below, any other letter is a pixel of that palette key) put at a chosen
x, y; lines (roots, drips, threads, cracks) are polylines; `stain` pixels dress the host rock.  The shapes are decided per realm:

    Gehena (abyssal slate, lifted x1.3 so ore can read on near-black rock): coal in an ember-cracked diagonal seam, copper nodules
    that bleed crimson drips, iron as stepped plates joined by a blood seam, gold as a wire with two nuggets, redstone as round
    blood clots, lapis as night tiles with star pins, diamond as an upward crown of spikes, emerald as two cut octagons.
    Limiar (gloamstone): coal lumps wearing rime caps, copper flakes in a scale pattern with a bare orange core, spirit iron as tall
    wisp-pods, frostgold as faceted arrowheads with ice spikes, moonlit redstone as a crescent of lit dots, silverroot lapis and
    diamond hung on a branching silver root, cliff emerald as two standing prisms in glass cracks, and the three pact minerals
    redrawn for the Limiar (hanging frozen blood drops, moon slivers, a sun star).

Shading of `#` cells (light from the top left, vanilla's rule): no neighbour above or to the left -> light, none below or to the right
-> dark, else mid; a one-pixel piece is light.  `gem` pieces also get a white glint on the lit corner.  A pixel under a piece takes a
shadow (host x 0.72).  Palette keys listed in `glow` also go to the full-bright overlay (`<ore>_glow.png`, drawn by the model's second
element, like veinrock); everything else is lit by the world.

Host rock: the live `abyssal_slate.png` / `gloamstone.png`, rolled by a different offset per ore so no two ores show the same crack,
then dressed with `stain` (`r` crimson seep, `k` dark crack in Gehena; `f` rime, `g` moss, `k` dark crack in the Limiar).  Run after
every generator that writes those two hosts (generate.py runs it last among the textures).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'
HOSTS = {'gehena': 'abyssal_slate', 'limiar': 'gloamstone'}
GAIN = {'gehena': 1.3, 'limiar': 1.0}
STAIN = {'gehena': {'r': ('#8a1830', .5), 'k': ('#0a0810', .55)}, 'limiar': {'f': ('#e6f0fc', .36), 'g': ('#5a8c78', .38), 'k': ('#161a2c', .5)}}


def hx(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def rows(*r):
    return list(r)


# ---------------------------------------------------------------------------- pieces
def crescent(cx, cy, r_out, ox, oy, r_in):
    """The cells of a moon sliver: inside the outer circle, outside the circle shifted by (ox, oy)."""
    return {(x, y) for y in range(16) for x in range(16)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r_out ** 2 and (x - cx - ox) ** 2 + (y - cy - oy) ** 2 > r_in ** 2}


def cells_of(rows_, x0, y0):
    out = {}
    for j, row in enumerate(rows_):
        for i, ch in enumerate(row):
            if ch != '.':
                out[(x0 + i, y0 + j)] = ch
    return out


def line(pts, ch):
    """Polyline through integer points (4-connected walk between them)."""
    out = {}
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for t in range(n + 1):
            out[(round(x0 + (x1 - x0) * t / n), round(y0 + (y1 - y0) * t / n))] = ch
    return out


# ---------------------------------------------------------------------------- the faces
# pal: key -> hex.  keys h (light), m (mid), d (dark) are the shading ramp of the body; the rest are free pixels.
# piece: (x, y, rows, style) or (cells, style): style 'lump' (lit rim top left, dark rim bottom right) | 'flat' (all mid) | 'raw' (letters are palette keys)
# extra: dict {(x, y): key} painted after the pieces; stain: dict {(x, y): key} on host pixels only.
SPEC = {}


def spec(name, realm, roll, pal, glow, pieces, extra=(), stain=(), flip=False, shadow=True):
    SPEC[name] = dict(realm=realm, roll=roll, pal=pal, glow=set(glow), pieces=pieces, extra=dict(extra) if not isinstance(extra, dict) else extra,
                      stain=dict(stain) if not isinstance(stain, dict) else stain, flip=flip, shadow=shadow)


def merge(*ds):
    out = {}
    for d in ds:
        out.update(d)
    return out


def spike(x, base, h, w, lean=0.0):
    """A shard standing on row `base`, `h` tall, `w` wide at the foot, narrowing to a point, its axis leaning by `lean` columns over its height."""
    out = set()
    for r in range(h):
        wr = max(1, round(w * (1 - r / h) + .35))
        cx = x + lean * r / h
        x0 = round(cx - (wr - 1) / 2)
        for i in range(wr):
            out.add((x0 + i, base - r))
    return out


def bar(x, y, w, h, shear=0):
    """A flat bar; `shear` moves each row to the right by that many columns per row (a leaning plate)."""
    return {(x + i + shear * j, y + j) for j in range(h) for i in range(w)}


def plus(cx, cy, arm):
    return {(cx, cy + k) for k in range(-arm, arm + 1)} | {(cx + k, cy) for k in range(-arm, arm + 1)}


# ============================== GEHENA ==============================
# coal: a diagonal seam of charcoal lumps, ember in every crack between them
spec('abyssal_coal_ore', 'gehena', (3, 6),
     dict(h='#c0bad8', m='#625e7a', d='#2c2938', e='#ff6a22', E='#ffc255'), 'eE',
     [(0, 0, rows('.###.', '#####', '#####', '.###.'), 'lump'),
      (5, 4, rows('..###.', '######', '######', '.#####', '..###.'), 'lump'),
      (11, 9, rows('.###', '####', '####', '.##.'), 'lump'),
      (0, 9, rows('###', '###', '.#.'), 'lump'),
      (12, 1, rows('##', '##'), 'lump')],
     extra={(5, 3): 'e', (4, 4): 'e', (5, 8): 'E', (4, 8): 'e', (10, 8): 'e', (10, 9): 'E', (9, 7): 'e', (4, 12): 'e', (6, 11): 'e',
            (7, 12): 'E', (3, 13): 'e', (10, 3): 'e', (11, 4): 'E', (14, 14): 'e'},
     stain={(7, 0): 'k', (8, 1): 'k', (9, 2): 'k', (13, 6): 'k', (14, 7): 'k', (2, 14): 'k', (1, 15): 'k'})

# copper: nodules with crimson runs down their flanks, never from the middle
spec('abyssal_copper_ore', 'gehena', (9, 2),
     dict(h='#ffb27a', m='#d3703a', d='#74301a', b='#9a1226', B='#e8344c'), '',
     [(1, 1, rows('.###.', '#####', '#####', '#####', '.###.'), 'lump'),
      (9, 2, rows('.####', '#####', '#####', '.###.'), 'lump'),
      (4, 9, rows('.####.', '######', '######', '.####.'), 'lump'),
      (12, 9, rows('##', '##'), 'lump')],
     extra={(1, 6): 'b', (1, 7): 'b', (1, 8): 'B', (5, 5): 'b', (5, 6): 'b', (9, 6): 'b', (9, 7): 'b', (9, 8): 'b', (9, 9): 'B', (13, 6): 'b', (13, 7): 'B',
            (3, 13): 'b', (3, 14): 'B', (9, 14): 'b', (10, 13): 'b', (14, 11): 'b', (14, 12): 'b', (14, 13): 'B'},
     stain={(7, 6): 'r', (7, 7): 'r', (0, 11): 'r', (1, 12): 'r', (12, 0): 'k'})

# iron: three leaning plates with a blood seam running down through them
spec('abyssal_iron_ore', 'gehena', (12, 9),
     dict(h='#f6dcc6', m='#c8967a', d='#74483e', b='#8c1428', B='#d8304a'), '',
     [(bar(1, 1, 7, 3, 0) | {(8, 2), (8, 3)}, 'lump'),
      (bar(6, 6, 6, 3, 1) | {(13, 7), (14, 8)}, 'lump'),
      (bar(0, 11, 6, 3, 0) | {(6, 12), (6, 13)}, 'lump'),
      (bar(11, 12, 3, 3, 0), 'lump')],
     extra={(9, 3): 'b', (9, 4): 'B', (9, 5): 'b', (8, 4): 'b', (3, 8): 'b', (3, 9): 'B', (3, 10): 'b', (4, 9): 'b', (8, 9): 'b', (8, 10): 'B', (9, 11): 'b',
            (2, 2): 'd', (9, 7): 'd', (2, 12): 'd'},
     stain={(13, 4): 'k', (14, 5): 'k', (14, 1): 'r', (15, 2): 'r', (7, 15): 'r'})

# gold: a wavering wire with two nuggets and a mote
spec('abyssal_gold_ore', 'gehena', (5, 11),
     dict(h='#fff6b0', m='#f2c230', d='#8c5a10', G='#ffffff'), 'hG',
     [(2, 2, rows('.##', '###', '##.'), 'lump'),
      (10, 11, rows('.##', '###', '##.'), 'lump'),
      (8, 1, rows('##', '##'), 'lump')],
     extra=merge(line([(0, 9), (2, 8), (4, 9), (6, 10), (8, 8), (10, 7), (12, 8), (15, 8)], 'm'),
                 {(1, 9): 'h', (5, 9): 'h', (9, 7): 'h', (13, 8): 'h', (4, 8): 'd', (11, 9): 'd', (3, 3): 'G', (11, 12): 'G', (8, 1): 'G', (14, 3): 'h', (6, 14): 'h', (2, 13): 'h'}),
     stain={(0, 3): 'k', (1, 4): 'k', (13, 14): 'r', (14, 15): 'r', (7, 5): 'r'})

# redstone: round blood clots, one of them lit
spec('abyssal_redstone_ore', 'gehena', (6, 4),
     dict(h='#ff9a88', m='#d4203a', d='#6a0c1e', g='#ffd2c0'), 'hg',
     [(1, 1, rows('.##.', '####', '####', '.##.'), 'lump'),
      (9, 0, rows('.#.', '###', '.#.'), 'lump'),
      (6, 5, rows('.###.', '#####', '#####', '.###.'), 'lump'),
      (0, 8, rows('.#.', '###', '.#.'), 'lump'),
      (11, 7, rows('.##.', '####', '####', '.##.'), 'lump'),
      (4, 12, rows('##', '##'), 'lump'),
      (10, 13, rows('.#.', '###', '.#.'), 'lump')],
     extra={(2, 2): 'g', (7, 6): 'g', (12, 8): 'g', (14, 2): 'h', (13, 14): 'h', (8, 11): 'h', (2, 14): 'd'},
     stain={(14, 5): 'r', (15, 6): 'r', (3, 6): 'r', (8, 3): 'r'})

# lapis: night tiles under a few star pins
spec('abyssal_lapis_ore', 'gehena', (2, 8),
     dict(h='#92a8ff', m='#3c58cc', d='#1a2674', w='#ffffff', s='#c8d2ff'), 'ws',
     [(1, 1, rows('###', '###'), 'lump'),
      (6, 0, rows('##', '##', '##'), 'lump'),
      (10, 3, rows('####', '###.'), 'lump'),
      (0, 7, rows('##', '##', '##'), 'lump'),
      (4, 8, rows('####', '####'), 'lump'),
      (10, 9, rows('###', '###', '.##'), 'lump'),
      (5, 13, rows('###', '.##'), 'lump')],
     extra={(5, 5): 'w', (9, 6): 's', (14, 0): 'w', (3, 5): 's', (14, 13): 'w', (9, 13): 's', (8, 4): 's', (12, 7): 'w'},
     stain={(7, 7): 'k', (8, 8): 'k', (14, 11): 'r'})

# diamond: shards fanning out of one root, leaning left and right
spec('abyssal_diamond_ore', 'gehena', (10, 1),
     dict(h='#effffb', m='#4adccf', d='#12788a', w='#ffffff'), 'hw',
     [(spike(8, 14, 12, 3, 0), 'lump'), (spike(5, 14, 8, 3, -3), 'lump'), (spike(11, 14, 9, 3, 3), 'lump'),
      (spike(2, 13, 5, 2, -2), 'lump'), (spike(14, 12, 5, 2, 2), 'lump')],
     extra={(8, 3): 'w', (4, 7): 'h', (12, 6): 'w', (6, 14): 'd', (10, 14): 'd', (0, 15): 'd', (15, 14): 'h'},
     stain={(5, 3): 'k', (13, 2): 'k', (1, 5): 'r', (2, 6): 'r', (7, 15): 'r', (8, 15): 'r', (9, 15): 'r'})

# emerald: two cut octagons with a crimson crack between them
OCT = rows('..hhhh..', '.hhhhmm.', 'hhwhmmmd', 'hhhmmmmd', 'hmmmmmdd', 'hmmmmddd', '.mmdddd.', '..dddd..')
OCT2 = rows('.hhhh.', 'hhhmmd', 'hhmmmd', 'hmmmdd', 'hmmddd', '.dddd.')
spec('abyssal_emerald_ore', 'gehena', (7, 12),
     dict(h='#c8ffcc', m='#1fb25a', d='#0a5c30', w='#ffffff', c='#b01632'), 'hw',
     [(1, 0, OCT, 'raw'), (9, 8, OCT2, 'raw'), (12, 1, rows('hm', 'md'), 'raw'), (1, 11, rows('hm', 'md'), 'raw')],
     extra=line([(9, 4), (8, 6), (8, 8)], 'c'),
     stain={(10, 4): 'k', (11, 6): 'k', (7, 11): 'r', (6, 12): 'r', (6, 14): 'k', (15, 13): 'r', (13, 6): 'r'})

# ============================== LIMIAR ==============================
# coal: lumps in a rime cap
spec('gloam_coal_ore', 'limiar', (5, 3),
     dict(h='#8c92ae', m='#2c3042', d='#12141f', w='#f2f8ff', f='#b4c8e2'), '',
     [(1, 2, rows('.###.', '#####', '#####', '.###.'), 'lump'),
      (8, 1, rows('.####', '#####', '#####', '.####'), 'lump'),
      (3, 9, rows('.####.', '######', '######', '.####.'), 'lump'),
      (11, 8, rows('.##', '###', '###', '.##'), 'lump')],
     extra={(2, 2): 'w', (3, 2): 'w', (1, 3): 'f', (4, 3): 'f', (9, 1): 'w', (10, 1): 'w', (11, 1): 'f', (8, 2): 'f', (12, 2): 'f', (4, 9): 'w', (5, 9): 'w',
            (6, 9): 'f', (3, 10): 'f', (12, 8): 'w', (11, 9): 'f', (13, 9): 'f', (14, 14): 'f', (0, 14): 'f'},
     stain={(6, 5): 'f', (7, 6): 'f', (14, 4): 'f', (13, 12): 'g', (14, 13): 'g'})

# copper: scale flakes, a bare orange core showing through
spec('gloam_copper_ore', 'limiar', (11, 7),
     dict(h='#86e8bc', m='#2fa48c', d='#126258', o='#e68a46', O='#ffc482'), '',
     [(0, 1, rows('#####', '.####'), 'lump'),
      (6, 0, rows('####', '####'), 'lump'),
      (11, 1, rows('####', '###.'), 'lump'),
      (2, 5, rows('####', '####'), 'lump'),
      (8, 5, rows('#####', '.####'), 'lump'),
      (0, 9, rows('###', '###'), 'lump'),
      (5, 10, rows('####', '####'), 'lump'),
      (11, 10, rows('####', '.###'), 'lump'),
      (2, 13, rows('###', '.##'), 'lump'),
      (9, 14, rows('####'), 'lump')],
     extra={(7, 1): 'o', (8, 1): 'O', (3, 6): 'o', (4, 6): 'O', (9, 6): 'o', (12, 11): 'o', (13, 11): 'O', (6, 11): 'o', (1, 10): 'o'},
     stain={(5, 4): 'g', (6, 3): 'g', (14, 6): 'g', (15, 7): 'g', (14, 14): 'f'})

# spirit iron: iron-bodied pods, a ghost-blue halo on their lit side and wisps rising
spec('spirit_iron_ore', 'limiar', (2, 13),
     dict(h='#fff0e6', m='#d4aa98', d='#80605a', g='#c6f6ff'), 'g',
     [(2, 4, rows('.##.', '####', '####', '####', '####', '.###', '..#.'), 'lump'),
      (7, 6, rows('.##.', '####', '####', '####', '####', '.##.'), 'lump'),
      (12, 3, rows('.#.', '###', '###', '###', '###', '###', '.##'), 'lump')],
     extra={(1, 6): 'g', (1, 7): 'g', (1, 8): 'g', (6, 8): 'g', (6, 9): 'g', (11, 5): 'g', (11, 6): 'g', (11, 7): 'g',
            (3, 3): 'g', (4, 2): 'g', (4, 1): 'g', (9, 5): 'g', (8, 4): 'g', (8, 3): 'g', (13, 2): 'g', (14, 1): 'g', (14, 0): 'g', (11, 13): 'g', (10, 14): 'g',
            (1, 13): 'g', (6, 14): 'g'},
     stain={(6, 1): 'f', (0, 9): 'f', (10, 10): 'f', (15, 12): 'k', (5, 12): 'k'})

# frostgold: faceted arrowhead nuggets with ice spikes at their feet
spec('frostgold_ore', 'limiar', (8, 6),
     dict(h='#fff2a8', m='#eab834', d='#8a5a14', i='#e2f8ff', I='#8ed2f0'), '',
     [(1, 2, rows('..#..', '.###.', '#####', '#####'), 'lump'),
      (9, 1, rows('.#.', '###', '###', '###'), 'lump'),
      (5, 9, rows('..#..', '.###.', '#####', '#####', '.###.'), 'lump'),
      (12, 9, rows('.#', '##', '##'), 'lump')],
     extra={(0, 6): 'i', (0, 5): 'I', (6, 6): 'i', (7, 5): 'I', (8, 5): 'i', (13, 5): 'i', (13, 4): 'I', (14, 5): 'I', (2, 9): 'i', (2, 8): 'I', (4, 14): 'I', (4, 13): 'i',
            (11, 14): 'i', (11, 13): 'I', (10, 14): 'I', (15, 11): 'i'},
     stain={(7, 8): 'f', (8, 7): 'f', (3, 12): 'f', (12, 13): 'f', (14, 14): 'g'})

# moonlit redstone: a crescent of red with a lit blue rim and strays
CRES = crescent(6.5, 7.5, 5.6, 2.6, -.4, 4.6)
spec('moonlit_redstone_ore', 'limiar', (13, 4),
     dict(h='#ff9c96', m='#d82a42', d='#6c1024', l='#a8d0ff', L='#e8f4ff'), 'lL',
     [(CRES, 'lump'), (bar(12, 10, 2, 2), 'lump'), ({(13, 2)}, 'lump'), (bar(9, 13, 2, 2), 'lump')],
     extra={(10, 4): 'l', (10, 5): 'l', (10, 6): 'L', (9, 7): 'l', (9, 8): 'l', (9, 9): 'L', (10, 10): 'l', (13, 7): 'l', (14, 12): 'L', (2, 14): 'l'},
     stain={(14, 5): 'f', (15, 6): 'f', (5, 14): 'f', (6, 15): 'f', (12, 0): 'k'})

# silverroot lapis: tiles clinging to a branching silver root
ROOT_LINES = merge(line([(8, 0), (8, 5), (7, 8), (8, 12), (8, 15)], 'r'), line([(8, 5), (11, 3), (13, 2)], 'r'), line([(7, 8), (4, 7), (2, 8)], 'r'),
                   line([(8, 12), (11, 13), (14, 14)], 'r'))
spec('silverroot_lapis_ore', 'limiar', (4, 10),
     dict(h='#9ab8ff', m='#3e60cc', d='#1c2e7c', r='#e2ecf0', R='#a0b6c2'), 'r',
     [(9, 1, rows('###', '###'), 'lump'),
      (12, 4, rows('##', '##'), 'lump'),
      (4, 5, rows('###', '###'), 'lump'),
      (0, 8, rows('##', '##', '##'), 'lump'),
      (9, 8, rows('###', '###'), 'lump'),
      (3, 11, rows('###', '###'), 'lump'),
      (12, 11, rows('##', '##', '##'), 'lump')],
     extra=merge(ROOT_LINES, {(8, 0): 'R', (13, 2): 'R', (2, 8): 'R', (14, 14): 'R', (8, 15): 'R'}),
     stain={(6, 2): 'f', (5, 2): 'f', (15, 8): 'f', (1, 3): 'g', (2, 4): 'g'})

# silverroot diamond: three rhombs wrapped by the same kind of root, curled
spec('silverroot_diamond_ore', 'limiar', (7, 3),
     dict(h='#f2ffff', m='#56e6e6', d='#1a88a0', r='#d4dee6', R='#98acba', w='#ffffff'), 'hw',
     [(1, 2, rows('.#.', '###', '###', '###', '.#.'), 'lump'),
      (6, 6, rows('..#..', '.###.', '#####', '#####', '.###.', '..#..'), 'lump'),
      (11, 1, rows('.#.', '###', '###', '###', '.#.'), 'lump'),
      (11, 9, rows('.#.', '###', '.#.'), 'lump')],
     extra=merge(line([(0, 9), (2, 10), (4, 12), (7, 13), (10, 12), (13, 14), (15, 13)], 'r'), line([(4, 12), (3, 14)], 'R'), line([(2, 7), (4, 8), (5, 9)], 'R'),
                 {(15, 13): 'R', (0, 9): 'R', (2, 3): 'w', (8, 8): 'w', (12, 2): 'w'}),
     stain={(5, 2): 'f', (9, 3): 'f', (14, 6): 'g', (15, 7): 'g', (7, 0): 'k'})

# cliff emerald: two standing prisms, glass cracks fanning out of their feet
PRISM = rows('..hh..', '.hhhm.', 'hhhmmd', 'hhmmmd', 'hhmmmd', 'hmmmdd', 'hmmmdd', '.mmddd', '..dd..')
PRISM2 = rows('.hh.', 'hhmd', 'hmmd', 'hmmd', 'hmdd', 'hmdd', '.dd.')
spec('cliff_emerald_ore', 'limiar', (3, 9),
     dict(h='#ccffd0', m='#2ec86a', d='#0e7a3e', q='#eaf6ff', Q='#a8c4de', w='#ffffff'), 'h',
     [(2, 1, PRISM, 'raw'), (9, 5, PRISM2, 'raw')],
     extra=merge(line([(2, 11), (0, 13), (0, 15)], 'q'), line([(5, 11), (6, 13), (9, 14), (11, 15)], 'Q'), line([(10, 12), (12, 14), (15, 15)], 'q'),
                 line([(14, 5), (15, 3)], 'q'), line([(8, 3), (10, 1), (13, 0)], 'Q'), {(4, 3): 'w'}),
     stain={(7, 7): 'f', (7, 8): 'f', (14, 9): 'g', (1, 14): 'g'})

# gloam bloodstone: frost ledges with frozen blood drops hanging from them
spec('gloam_bloodstone_ore', 'limiar', (6, 8),
     dict(h='#ffc2b2', m='#c42c46', d='#520e20', f='#eaf4ff', F='#b2c8e2'), '',
     [(bar(0, 1, 6, 1), 'flat'), (bar(8, 5, 7, 1), 'flat'), (bar(1, 10, 5, 1), 'flat'),
      (bar(1, 2, 1, 3), 'lump'), (bar(4, 2, 1, 5), 'lump'), (bar(9, 6, 1, 4), 'lump'), (bar(12, 6, 1, 6), 'lump'),
      (bar(2, 11, 1, 3), 'lump'), (bar(5, 11, 1, 4), 'lump')],
     extra=merge({(x, 1): 'f' for x in range(0, 6)}, {(x, 5): 'f' for x in range(8, 15)}, {(x, 10): 'f' for x in range(1, 6)},
                 {(0, 2): 'F', (5, 2): 'F', (15, 5): 'F', (8, 6): 'F', (6, 11): 'F', (4, 7): 'h', (12, 11): 'h', (5, 14): 'h', (2, 13): 'd', (1, 3): 'h', (9, 7): 'h'}),
     stain={(10, 1): 'k', (11, 2): 'k', (14, 13): 'f', (15, 14): 'f'}, shadow=False)

# gloam moonsteel: moon slivers, each its own, horns turned every way
spec('gloam_moonsteel_ore', 'limiar', (1, 5),
     dict(h='#effdff', m='#5ea8da', d='#1c3a68', w='#ffffff'), 'w',
     [(crescent(4.2, 4.2, 3.6, 0, 1.9, 3.1), 'lump'), (crescent(12, 6, 3.2, -1.9, 0, 2.7), 'lump'), (crescent(5, 12, 3.4, 1.9, -.3, 2.9), 'lump'),
      (crescent(12.6, 13, 2.4, 0, -1.4, 2.0), 'lump')],
     extra={(3, 2): 'w', (10, 5): 'w', (3, 12): 'w', (12, 14): 'w', (8, 10): 'h', (0, 9): 'h', (15, 2): 'h'},
     stain={(8, 2): 'f', (8, 3): 'f', (9, 9): 'f', (9, 14): 'g', (15, 9): 'k'})

# gloam sunstone: a bright star with long rays and two small ones
spec('gloam_sunstone_ore', 'limiar', (12, 2),
     dict(h='#fffbd0', m='#ffd460', d='#b86018', w='#ffffff', a='#ffeaa0'), 'hwa',
     [(plus(8, 7, 4) - {(8, 7)}, 'flat'), ({(7, 6), (9, 6), (7, 8), (9, 8), (6, 5), (10, 5), (6, 9), (10, 9)}, 'flat'),
      (bar(7, 6, 3, 3), 'lump'), (plus(2, 2, 1), 'lump'), (plus(13, 12, 1), 'lump'), ({(2, 12)}, 'lump'), ({(13, 2)}, 'lump')],
     extra={(8, 7): 'w', (8, 2): 'a', (8, 12): 'a', (3, 7): 'a', (13, 7): 'a', (2, 2): 'w', (13, 12): 'w', (6, 5): 'a', (10, 9): 'a'},
     stain={(10, 14): 'f', (11, 15): 'f', (4, 13): 'k', (14, 0): 'g'})

NAMES = list(SPEC)


# ---------------------------------------------------------------------------- the engine
def host_pixels(realm, roll, flip):
    h = np.asarray(Image.open(BLOCK / (HOSTS[realm] + '.png')).convert('RGB'), float)
    h = np.roll(h, roll, axis=(1, 0))
    if flip:
        h = h[:, ::-1]
    g = GAIN[realm]
    return np.clip(h * g, 0, 255)


def shade_cells(piece):
    if len(piece) == 2:
        body, style = {c: '#' for c in piece[0]}, piece[1]
    else:
        x0, y0, r, style = piece
        body = {(x0 + i, y0 + j): ch for j, row in enumerate(r) for i, ch in enumerate(row) if ch != '.'}
    out = {}
    for (x, y), ch in body.items():
        if ch != '#':
            out[(x, y)] = ch
            continue
        if style == 'flat' or len(body) == 1:
            out[(x, y)] = 'm' if style == 'flat' else 'h'
            continue
        lit = (x, y - 1) not in body or (x - 1, y) not in body
        dark = (x, y + 1) not in body or (x + 1, y) not in body
        out[(x, y)] = 'm' if lit == dark else 'h' if lit else 'd'
    return out


def render(name):
    s = SPEC[name]
    pal = {k: hx(v) for k, v in s['pal'].items()}
    host = host_pixels(s['realm'], s['roll'], s['flip'])
    img = host.copy()
    # host dressing first, ore after, so a stain never covers ore
    for (x, y), k in s['stain'].items():
        col, a = STAIN[s['realm']][k]
        img[y, x] = img[y, x] * (1 - a) + hx(col) * a
    px = {}
    for piece in s['pieces']:
        px.update(shade_cells(piece))
    px.update(s['extra'])
    if s['shadow']:
        for (x, y) in list(px):
            if (x, y + 1) not in px and 0 <= x < 16 and 0 <= y + 1 < 16:
                img[y + 1, x] = img[y + 1, x] * .72
    glow = np.zeros((16, 16, 4), np.uint8)
    for (x, y), k in px.items():
        if not (0 <= x < 16 and 0 <= y < 16):
            continue
        img[y, x] = pal[k]
        if k in s['glow']:
            glow[y, x] = (*[int(round(v)) for v in pal[k]], 255)
    return np.clip(np.rint(img), 0, 255).astype(np.uint8), glow


def companions(name, glow):
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    gs = np.zeros((16, 16, 4), np.uint8)
    em = glow[..., 3] > 0
    s[..., 3] = np.where(em, 255, 0)
    gs[em] = (120, 10, 0, 255)
    return s, gs


def write(names=None):
    n = 0
    for name in NAMES:
        if names and name not in names:
            continue
        rgb, glow = render(name)
        Image.fromarray(rgb).convert('RGB').save(BLOCK / f'{name}.png')
        s, gs = companions(name, glow)
        Image.fromarray(s).save(BLOCK / f'{name}_s.png')
        gp = BLOCK / f'{name}_glow.png'
        if glow[..., 3].any():
            Image.fromarray(glow).save(gp)
            Image.fromarray(gs).save(BLOCK / f'{name}_glow_s.png')
        else:
            for p in (gp, BLOCK / f'{name}_glow_s.png'):
                if p.exists():
                    p.unlink()
        n += 1
    return n


def has_glow(name):
    return bool(SPEC[name]['glow'])


VANILLA_OF = {'abyssal_coal_ore': 'deepslate_coal_ore', 'abyssal_copper_ore': 'deepslate_copper_ore', 'abyssal_iron_ore': 'deepslate_iron_ore',
              'abyssal_gold_ore': 'deepslate_gold_ore', 'abyssal_redstone_ore': 'deepslate_redstone_ore', 'abyssal_lapis_ore': 'deepslate_lapis_ore',
              'abyssal_diamond_ore': 'deepslate_diamond_ore', 'abyssal_emerald_ore': 'deepslate_emerald_ore',
              'gloam_coal_ore': 'coal_ore', 'gloam_copper_ore': 'copper_ore', 'spirit_iron_ore': 'iron_ore', 'frostgold_ore': 'gold_ore',
              'moonlit_redstone_ore': 'redstone_ore', 'silverroot_lapis_ore': 'lapis_ore', 'silverroot_diamond_ore': 'diamond_ore',
              'cliff_emerald_ore': 'emerald_ore', 'gloam_bloodstone_ore': 'bloodstone_ore', 'gloam_moonsteel_ore': 'moonsteel_ore',
              'gloam_sunstone_ore': 'sunstone_ore'}


def sheet(out, vanilla_dir):
    """One row per ore: vanilla twin at 8x, ours at 8x, ours 1:1 on a 3x3 field of itself, ours with the glow overlay lifted."""
    Z = 8
    cw = 16 * Z + 8
    cols = 4
    rows_ = (len(NAMES) + 1) // 2
    im = Image.new('RGB', (2 * (cols * cw + 90), rows_ * (16 * Z + 24)), (24, 24, 28))
    d = ImageDraw.Draw(im)
    for i, name in enumerate(NAMES):
        col, row = divmod(i, rows_)
        ox, oy = col * (cols * cw + 90), row * (16 * Z + 24)
        van = Path(vanilla_dir) / (VANILLA_OF.get(name, 'stone') + '.png')
        rgb, glow = render(name)
        ours = Image.fromarray(rgb)
        if not van.exists():
            van = BLOCK / (VANILLA_OF.get(name, 'stone') + '.png')
        v = Image.open(van).convert('RGB') if van.exists() else Image.new('RGB', (16, 16))
        im.paste(v.resize((16 * Z, 16 * Z), 0), (ox, oy + 12))
        im.paste(ours.resize((16 * Z, 16 * Z), 0), (ox + cw, oy + 12))
        field = Image.new('RGB', (48, 48))
        for a in range(3):
            for b in range(3):
                field.paste(ours, (a * 16, b * 16))
        im.paste(field.resize((16 * Z, 16 * Z), 0), (ox + 2 * cw, oy + 12))
        # glow pass: the lit pixels over a black tile, 1:1 true colour
        g = Image.new('RGB', (16, 16))
        g.paste(Image.fromarray(glow), (0, 0), Image.fromarray(glow))
        im.paste(g.resize((16 * Z, 16 * Z), 0), (ox + 3 * cw, oy + 12))
        # a 1:1 true-size strip: vanilla then ours, three times each
        d.text((ox, oy), f'{name}  vs {VANILLA_OF.get(name, "stone")}', fill=(230, 230, 230))
        strip = Image.new('RGB', (96, 16))
        for k in range(3):
            strip.paste(v, (k * 16, 0))
        im.paste(strip.resize((96, 16), 0), (ox + 4 * cw - 6, oy + 12))
        strip2 = Image.new('RGB', (96, 16))
        for k in range(3):
            strip2.paste(ours, (k * 16, 0))
        im.paste(strip2, (ox + 4 * cw - 6, oy + 36))
    im.save(out)
    return im.size


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--sheet' in args:
        i = args.index('--sheet')
        vd = args[i + 2] if len(args) > i + 2 else 'vanilla_blocks'
        print(sheet(args[i + 1], vd))
    elif '--list' in args:
        print('\n'.join(NAMES))
    else:
        print('tex_realm_ores:', write([a for a in args if not a.startswith('-')]), 'faces written')
