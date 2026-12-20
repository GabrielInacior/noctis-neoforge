"""Draws the icon sheets of the Atlas (compass and world map): textures/gui/atlas_small.png (9 px cells, the compass) and
textures/gui/atlas_big.png (15 px cells, the map). Original shapes, drawn here with polygons at eight times the size and reduced to pixels,
so both sheets show the same icons. Fill is near white so the game can tint it (a faction colour, a pact colour, an age fade);
the outline is a dark violet and stays dark under any tint.

Order of the cells = Atlas.I_* in src/main/java/br/noctis/Atlas.java:
 0 quest diamond  1 area diamond (hollow)  2 town  3 castle  4 crypt  5 lair (Seat of an Elder)  6 dungeon  7 portal  8 camp  9 shrine
 10 ruin  11 Nemesis (crossed blades)  12 death (skull)  13 bed  14 custom waypoint (flag)  15 player arrow  16 edge arrow  17 ring

  python tools/atlas_icons.py            writes both sheets and a preview at build/atlas_icons_preview.png
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'src/main/resources/assets/noctis/textures/gui'
INK = (26, 12, 30, 255)
FILL = (250, 246, 240, 255)
SS = 8


def poly(d, pts, s, fill=255):
    d.polygon([(x * s, y * s) for x, y in pts], fill=fill)


def rect(d, x0, y0, x1, y1, s, fill=255):
    d.rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], fill=fill)


def circle(d, cx, cy, r, s, fill=255):
    d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s - 1, (cy + r) * s - 1], fill=fill)


def quest(d, s):
    poly(d, [(.5, 0), (1, .5), (.5, 1), (0, .5)], s)


def area(d, s):
    poly(d, [(.5, 0), (1, .5), (.5, 1), (0, .5)], s)
    poly(d, [(.5, .27), (.73, .5), (.5, .73), (.27, .5)], s, 0)


def town(d, s):
    poly(d, [(.5, .02), (1, .46), (.86, .46), (.86, .98), (.14, .98), (.14, .46), (0, .46)], s)
    rect(d, .42, .62, .58, .98, s, 0)


def castle(d, s):
    rect(d, .08, .30, .92, .98, s)
    for x in (.08, .38, .66):
        rect(d, x, .05, x + .26, .34, s)
    poly(d, [(.38, .98), (.38, .66), (.5, .56), (.62, .66), (.62, .98)], s, 0)


def crypt(d, s):
    rect(d, .12, .3, .88, .98, s)
    circle(d, .5, .34, .38, s)
    rect(d, .44, .3, .56, .86, s, 0)
    rect(d, .3, .45, .7, .56, s, 0)


def lair(d, s):
    poly(d, [(0, .94), (0, .28), (.24, .56), (.5, .04), (.76, .56), (1, .28), (1, .94)], s)
    rect(d, .0, .72, 1, .8, s, 0)


def dungeon(d, s):
    rect(d, .08, .06, .92, .98, s)
    circle(d, .5, .34, .34, s, 0)
    rect(d, .16, .34, .84, .98, s, 0)
    for x in (.26, .44, .62):
        rect(d, x, .1, x + .1, .94, s)


def portal(d, s):
    circle(d, .5, .5, .5, s)
    circle(d, .5, .5, .26, s, 0)
    rect(d, .46, 0, .54, .12, s, 0)


def camp(d, s):
    poly(d, [(.5, .04), (1, .96), (0, .96)], s)
    poly(d, [(.5, .5), (.66, .96), (.34, .96)], s, 0)


def shrine(d, s):
    rect(d, .4, .02, .6, .98, s)
    rect(d, .12, .26, .88, .44, s)
    poly(d, [(.2, .98), (.8, .98), (.7, .84), (.3, .84)], s)


def ruin(d, s):
    poly(d, [(.04, .98), (.04, .1), (.3, .0), (.34, .3), (.4, .98)], s)
    poly(d, [(.56, .98), (.6, .5), (.74, .38), (.78, .56), (.96, .5), (.96, .98)], s)


def nemesis(d, s):
    w = .12
    for sx in (1, -1):
        a = (.5 - sx * .5, .02)
        b = (.5 + sx * .5, .98)
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        nx, ny = -dy / n * w, dx / n * w
        poly(d, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], s)
    circle(d, .5, .5, .16, s)


def death(d, s):
    circle(d, .5, .4, .46, s)
    rect(d, .26, .66, .74, .98, s)
    circle(d, .32, .42, .12, s, 0)
    circle(d, .68, .42, .12, s, 0)
    poly(d, [(.5, .52), (.42, .68), (.58, .68)], s, 0)
    for x in (.38, .5, .62):
        rect(d, x - .02, .8, x + .02, .98, s, 0)


def bed(d, s):
    rect(d, 0, .56, 1, .82, s)
    rect(d, 0, .22, .14, .98, s)
    rect(d, .86, .5, 1, .98, s)
    rect(d, .2, .36, .44, .56, s)
    rect(d, .02, .2, .14, .3, s)


def flag(d, s):
    rect(d, .12, 0, .24, 1, s)
    poly(d, [(.24, .06), (.96, .06), (.7, .32), (.96, .58), (.24, .58)], s)


def player(d, s):
    poly(d, [(.5, 0), (1, 1), (.5, .72), (0, 1)], s)


def edge(d, s):
    poly(d, [(.5, 0), (1, .9), (0, .9)], s)


def ring(d, s):
    circle(d, .5, .5, .5, s)
    circle(d, .5, .5, .36, s, 0)


ICONS = [quest, area, town, castle, crypt, lair, dungeon, portal, camp, shrine, ruin, nemesis, death, bed, flag, player, edge, ring]


def sheet(n):
    """n is the cell size; the shape gets n - 2 pixels and a one pixel outline."""
    inner = n - 2
    img = Image.new('RGBA', (n * len(ICONS), n), (0, 0, 0, 0))
    for i, fn in enumerate(ICONS):
        big = Image.new('L', (inner * SS, inner * SS), 0)
        d = ImageDraw.Draw(big)
        fn(d, inner * SS)
        small = big.resize((inner, inner), Image.BOX)
        mask = [[small.getpixel((x, y)) >= 110 for x in range(inner)] for y in range(inner)]
        cell = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        px = cell.load()
        for y in range(inner):
            for x in range(inner):
                if mask[y][x]:
                    px[x + 1, y + 1] = FILL
        # outline: every empty pixel that touches a filled one (8 neighbours)
        ref = [[(cell.getpixel((x, y))[3] > 0) for x in range(n)] for y in range(n)]
        for y in range(n):
            for x in range(n):
                if ref[y][x]:
                    continue
                if any(0 <= x + dx < n and 0 <= y + dy < n and ref[y + dy][x + dx] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    px[x, y] = INK
        img.paste(cell, (i * n, 0))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    small, big = sheet(9), sheet(15)
    small.save(OUT / 'atlas_small.png', optimize=True)
    big.save(OUT / 'atlas_big.png', optimize=True)
    prev = Image.new('RGBA', (big.width * 4, big.height * 4 + small.height * 4 + 12), (30, 24, 34, 255))
    prev.paste(big.resize((big.width * 4, big.height * 4), Image.NEAREST), (0, 0), big.resize((big.width * 4, big.height * 4), Image.NEAREST))
    sm = small.resize((small.width * 4, small.height * 4), Image.NEAREST)
    prev.paste(sm, (0, big.height * 4 + 12), sm)
    p = ROOT / 'build'
    p.mkdir(exist_ok=True)
    prev.save(p / 'atlas_icons_preview.png')
    print('wrote', OUT / 'atlas_small.png', small.size, OUT / 'atlas_big.png', big.size)


if __name__ == '__main__':
    main()
