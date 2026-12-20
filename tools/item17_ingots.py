"""Ingots, raw metal and nuggets that read as Minecraft metal items, each with its own mark.

Owner: "a bar has to be a Minecraft bar ... with its own particularities". Mojang draws every ingot on one parallelogram with an 8-tone ramp: a bright
top face, a lit left edge, a dark lower right. We keep that bar (the shape is what makes an ingot an ingot to a player) and give each metal its own ramp,
its own mark on the face and a small change of silhouette, so no two are a recolour of each other:

  silver_ingot     cold polished bar, a hallmark notch (two dark pixels) and a sharp bevel line
  moonsteel        blue steel, a crescent cut into the face and one star glint
  gehenite_ingot   violet, chipped upper corner and three ember cracks glowing across the face
  vermilion_ingot  lacquered red-orange with a gold band wrapped around the middle

The raw pieces are lumps of rock with the metal showing (own drawings, not the vanilla raw sprites).  Nuggets: a small bean in the ramp of the bar.
Deterministic.   python tools/item17_ingots.py [--out DIR] [--sheet FILE]
"""
import argparse
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/assets/noctis/textures/item'

# the bar: letters index the 8-tone ramp, A lightest .. H darkest (the structure of Mojang's ingot, see docs/TOOLS.md)
BAR = [
    "................",
    "................",
    "..........FF....",
    ".......FFFCCE...",
    "....FFFCBBBBCE..",
    ".FFFCBBBBBBBBCE.",
    "FABBBBBBBBBBAABE",
    "FCABBBBBBAAABECH",
    "FCCABBAAABDEEDCH",
    "FCCCAABDEEEECCCH",
    "FDCCBDEEEECCDHH.",
    ".FDCBDEEDDHHH...",
    "..FDCDGHHH......",
    "...FFHH.........",
    "................",
    "................",
]


def ramp(*hexes):
    return [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in hexes]


# A (specular) .. H (darkest); the outline is a dark tone of the metal, never black
SILVER = ramp('#fbfdff', '#dfe8f2', '#b4c2d4', '#8e9db6', '#7a89a4', '#65748f', '#5d6c88', '#3c485f')
MOON = ramp('#f0f8ff', '#a8d4f6', '#6aa6e0', '#4a7fcb', '#3e6cb8', '#345aa0', '#2f5296', '#1f3668')
GEHEN = ramp('#e8c8ff', '#b78ae6', '#8a5cc2', '#6c459f', '#5f3b90', '#4f307a', '#492c72', '#2c1a47')
VERMI = ramp('#ffe0b8', '#f58a52', '#e0563a', '#bb3b2e', '#a5322a', '#8d2926', '#842624', '#561616')


def paint(bar, pal, edits=None, cut=()):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(bar):
        for x, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x, y), pal[ord(ch) - 65] + (255,))
    for (x, y), c in (edits or {}).items():
        im.putpixel((x, y), (c if len(c) == 4 else c + (255,)))
    for xy in cut:
        im.putpixel(xy, (0, 0, 0, 0))
    return im


def silver():
    p = SILVER
    # hallmark: a small stamped notch on the face, and a bright bevel line along the top edge
    e = {(4, 7): p[5], (5, 7): p[5], (6, 7): p[5], (5, 8): p[4], (6, 6): p[5], (7, 8): p[5]}
    e.update({(x, 5): p[0] for x in (4, 5, 6, 7, 8, 9)})
    return paint(BAR, p, e)


def moonsteel():
    p = MOON
    # a crescent cut into the face (dark inside, lit rim) and one star glint
    e = {(8, 6): p[6], (7, 7): p[6], (7, 8): p[5],
         (9, 6): p[0], (8, 7): p[1], (8, 8): p[1],
         (11, 5): (255, 255, 255)}
    return paint(BAR, p, e)


def gehenite():
    p = GEHEN
    ember = [(255, 214, 120), (255, 150, 60), (200, 70, 40)]
    e = {(5, 7): ember[1], (6, 7): ember[0], (6, 8): ember[1], (7, 8): ember[2],
         (9, 8): ember[1], (10, 9): ember[2], (9, 9): ember[2],
         (3, 6): ember[1], (4, 6): ember[2]}
    # chipped upper corner
    return paint(BAR, p, e, cut=[(10, 2), (11, 2), (11, 3)])


def vermilion():
    p = VERMI
    gold = [(255, 240, 160), (240, 196, 80), (186, 130, 40)]
    e = {}
    for x in (8, 9):
        for y in range(4, 12):
            ch = BAR[y][x] if x < len(BAR[y]) else '.'
            if ch in 'ABC':
                e[(x, y)] = gold[0 if x == 8 else 1]
            elif ch in 'DEG':
                e[(x, y)] = gold[1 if x == 8 else 2]
    return paint(BAR, p, e)


# raw lumps: a few rounded rocks lit from the top left (height field of overlapping spheres), the metal showing in veins and flecks.
# Each metal has its own silhouette and vein style, so no two raw pieces are the same lump with another colour.
import math
import random

STONE = ramp('#c9c4bd', '#a8a39c', '#8d8882', '#77736e', '#615d59', '#4e4b48', '#403d3b', '#2f2d2c')
STONE_G = ramp('#8c7f98', '#6f6379', '#5a5062', '#483f50', '#3a3341', '#2e2833', '#252029', '#1a161e')


def lump(spheres, stone, seed):
    rnd = random.Random(seed)

    def h(x, y):
        t = 0.0
        for cx, cy, r in spheres:
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 < r * r:
                t = max(t, math.sqrt(r * r - d2))
        return t

    mask = {(x, y) for y in range(16) for x in range(16) if h(x, y) > 0.0}
    tone = {}
    for (x, y) in mask:
        g = h(x - 1, y - 1) - h(x + 1, y + 1)
        v = 3.4 - g * 0.9 - h(x, y) * 0.12 + rnd.uniform(-0.45, 0.45)
        edge_lo = ((x + 1, y) not in mask) or ((x, y + 1) not in mask)
        edge_hi = ((x - 1, y) not in mask) or ((x, y - 1) not in mask)
        if edge_lo:
            v = 6.4 + rnd.uniform(-0.3, 0.3)
        elif edge_hi:
            v = 4.6 + rnd.uniform(-0.4, 0.4)
        tone[(x, y)] = min(7, max(0, int(round(v))))
    return mask, tone


def finish(mask, tone, stone, ore_px):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for (x, y) in mask:
        im.putpixel((x, y), stone[tone[(x, y)]] + (255,))
    for (x, y), c in ore_px.items():
        if (x, y) in mask or c[3:] == (1,):
            im.putpixel((x, y), tuple(c[:3]) + (255,))
    return im


def raw_silver():
    m, t = lump([(5, 10, 4.6), (10.5, 9.5, 5.0), (8, 6.5, 3.8)], STONE, 11)
    o = SILVER
    px = {}
    # a bright vein running diagonally through the middle, plus scattered silver flecks
    for (x, y, k) in [(6, 5, 0), (7, 6, 1), (8, 7, 0), (9, 8, 1), (10, 9, 0), (11, 10, 2),
                      (4, 9, 1), (5, 10, 0), (3, 11, 2), (12, 7, 1), (13, 8, 2), (8, 11, 1), (7, 4, 2)]:
        px[(x, y)] = o[k]
    return finish(m, t, STONE, px)


def raw_moonsteel():
    m, t = lump([(7.5, 10.5, 5.6), (11.5, 9, 3.4), (4, 9.5, 3.0)], STONE, 23)
    o = MOON
    px = {}
    # blue crystals standing out of the rock: three spikes with a lit left face
    for x, y0, hgt in [(6, 3, 5), (9, 2, 6), (11, 5, 4)]:
        for i in range(hgt):
            px[(x, y0 + i)] = o[1] if i < 2 else o[3]
            px[(x + 1, y0 + i + 1)] = o[5]
        px[(x, y0 - 1)] = o[0]
    for xy, k in [((5, 11), 2), ((10, 12), 3), ((8, 9), 2)]:
        px[xy] = o[k]
    # crystals extend outside the rock, so let them draw there
    px = {k: tuple(v) + (1,) if k not in m else tuple(v) for k, v in px.items()}
    return finish(m, t, STONE, px)


def raw_gehenite():
    m, t = lump([(8, 10.5, 6.2), (3.8, 11.5, 3.0), (12.5, 11, 3.2), (8.5, 6.5, 2.8)], STONE_G, 37)
    px = {}
    ember = [(255, 214, 120), (255, 150, 60), (200, 70, 40)]
    for (x, y, k) in [(7, 7, 1), (8, 8, 0), (9, 9, 1), (9, 10, 2), (8, 11, 1), (7, 12, 2),
                      (5, 10, 2), (4, 11, 1), (12, 10, 1), (11, 11, 2)]:
        px[(x, y)] = ember[k]
    for (x, y, k) in [(6, 9, 1), (10, 7, 2), (13, 12, 1)]:
        px[(x, y)] = GEHEN[k]
    return finish(m, t, STONE_G, px)


NUG = [
    "................", "................", "................", "................", "................", "................",
    "................", "........EE......", "......DCBBE.....", ".....DCBBBCE....", ".....FCBBCDE....", "......FDDEH.....",
    ".......HH.......", "................", "................", "................",
]


def nugget(pal, edits=None):
    return paint(NUG, pal, edits)


def build():
    n = {}
    n['silver_ingot'] = silver()
    n['moonsteel'] = moonsteel()
    n['gehenite_ingot'] = gehenite()
    n['vermilion_ingot'] = vermilion()
    n['raw_silver'] = raw_silver()
    n['raw_moonsteel'] = raw_moonsteel()
    n['raw_gehenite'] = raw_gehenite()
    n['silver_nugget'] = nugget(SILVER)
    n['moonsteel_nugget'] = nugget(MOON, {(8, 8): (255, 255, 255)})
    return n


def sheet(imgs, path, scale=8):
    names = list(imgs)
    cell = 16 * scale + 8
    sh = Image.new('RGBA', (cell * len(names), cell), (110, 110, 110, 255))
    for i, k in enumerate(names):
        sh.alpha_composite(imgs[k].resize((16 * scale, 16 * scale), Image.NEAREST), (i * cell + 4, 4))
    sh.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--sheet')
    a = ap.parse_args()
    imgs = build()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for k, im in imgs.items():
        im.save(out / (k + '.png'))
    if a.sheet:
        sheet(imgs, a.sheet)
    print('wrote', len(imgs), 'icons to', out)
