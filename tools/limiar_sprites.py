"""Sprites of the Limiar with transparency: plants, sapling, leaves, mirror glass and the three item icons.

Drawn by construction (small primitives, a fixed light from the upper left, four to six tones, a dark root and a pale tip), the way the
vanilla plant sprites are built: a clear silhouette first, then two shades. Used by tools/limiar_blocks.py; run this file to write a
review sheet of every sprite (python tools/limiar_sprites.py SHEET.png).

Every function returns (PIL RGBA image, emit) where emit is a list of (x, y, strength) for the glow map (empty for dull sprites).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from finish_lib import fnoise, levels, rng_for, mix, rank  # noqa: E402
from finish_p5 import tidy  # noqa: E402

S = 16


def hx(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self):
        self.im = Image.new('RGBA', (S, S))
        self.emit = []

    def px(self, x, y, c, a=255, glow=0):
        if 0 <= x < S and 0 <= y < S:
            self.im.putpixel((x, y), hx(c) + (a,))
            if glow:
                self.emit.append((x, y, glow))

    def line(self, x0, y0, x1, y1, c, glow=0):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c, glow=glow)

    def grid(self, rows, legend, glow=None):
        rows = rows.strip('\n').split('\n')
        assert len(rows) == 16, len(rows)
        for y, row in enumerate(rows):
            row = row.ljust(16, '.')
            assert len(row) == 16, (y, row)
            for x, k in enumerate(row):
                if k != '.':
                    self.px(x, y, legend[k], glow=(glow or {}).get(k, 0))
        return self

    def out(self):
        return self.im, self.emit


# ------------------------------------------------------------------------------------------------------------------ plants
STEM = ['#233f45', '#356a63', '#4f9684', '#7cc2a8']      # dark root, stem, lit side, tip


def silverbloom():
    """Three small star flowers, silver petals with a blue shade and a pale gold heart, on slim stems with paired leaves."""
    c = Canvas()
    d, m, l, t = STEM
    for (cx, top, base, lean) in ((4, 8, 15, 0), (11, 3, 15, 1), (8, 6, 15, 0)):
        for y in range(top + 2, base + 1):
            x = cx + (lean if y < (top + base) // 2 else 0)
            c.px(x, y, m if y % 3 else l)
        c.px(cx + lean if lean else cx, base, d)
    # leaves
    for (x, y, dx) in ((3, 12, -1), (5, 13, 1), (10, 11, -1), (12, 12, 1), (7, 11, -1), (9, 13, 1)):
        c.px(x, y, l)
        c.px(x + dx, y - 1, t if dx > 0 else l)
    # heads: plus shape, silver with a shade on the lower right, gold centre
    for (cx, cy) in ((4, 7), (12, 2), (8, 5)):
        for (dx, dy, col) in ((0, -1, '#f4f8ff'), (-1, 0, '#e3ebf8'), (1, 0, '#b5c4de'), (0, 1, '#9fb1d0'), (0, 0, '#f6d982')):
            c.px(cx + dx, cy + dy, col)
        c.px(cx - 1, cy - 1, '#c9d6ea')
        c.px(cx + 1, cy + 1, '#7f93b8')
    return c.out()


def wisp_reed():
    """Three tall reeds crowned with pale seed wisps; a slim blade leans from the foot of each. The wisps are faintly lit."""
    c = Canvas()
    d, m, l, t = STEM
    for (x, top, lean) in ((3, 4, -1), (8, 1, 0), (12, 5, 1)):
        for y in range(top + 3, 16):
            xx = x + (lean if y < top + 8 else 0)
            c.px(xx, y, m if (y + x) % 4 else l)
        c.px(x, 15, d)
        # the seed head: an oval of fluff
        hx_ = x + lean
        for dy, row in enumerate(((0, '#f1f6fb'), (1, '#dde8f2'), (2, '#c4d4e6'))):
            pass
        for (dx, dy, col) in ((0, 0, '#f4f8fc'), (0, 1, '#e4edf6'), (-1, 1, '#d2dff0'), (1, 1, '#b8c9de'), (0, 2, '#c8d7ea'), (0, 3, '#a8bcd6')):
            c.px(hx_ + dx, top + dy, col, glow=60 if dy < 2 else 0)
    # blades
    for (x0, y0, x1, y1) in ((5, 15, 2, 9), (6, 15, 6, 10), (10, 15, 13, 9), (11, 15, 9, 11)):
        c.line(x0, y0, x1, y1, m)
        c.px(x1, y1, t)
    # a drifting wisp beside the middle reed
    c.px(10, 2, '#9fd6d4', a=150, glow=90)
    c.px(11, 1, '#9fd6d4', a=110, glow=70)
    return c.out()


def spirit_lantern():
    """A stem that bows over and hangs a lantern-shaped flower: dark cap, a bulb that glows from teal to white at its heart."""
    c = Canvas()
    d, m, l, t = STEM
    for (x, y) in ((6, 15), (6, 14), (6, 13), (6, 12), (6, 11), (6, 10), (6, 9), (6, 8), (6, 7), (7, 6), (8, 5), (9, 4), (10, 3)):
        c.px(x, y, m if y % 2 else l)
    c.px(6, 15, d)
    for (x, y, dx) in ((4, 14, -1), (8, 13, 1), (3, 13, 0), (9, 12, 0)):
        c.px(x, y, l)
        c.px(x + dx, y - 1, t if dx else l)
    # cap and bulb (centre x 10)
    cap = ['#3a4a6c', '#566a92', '#2a3652']
    for x in range(8, 13):
        c.px(x, 4, cap[0] if x < 11 else cap[2])
    for x in range(9, 12):
        c.px(x, 3, cap[1])
    bulb = [
        (5, ['#2f8f8a', '#52c4b6', '#2a7a7c']),
        (6, ['#3fa8a0', '#8ee8d6', '#c8fff0', '#2f8f8a']),
        (7, ['#52c4b6', '#d6fff4', '#ffffff', '#8ee8d6']),
        (8, ['#52c4b6', '#c8fff0', '#f2fffb', '#8ee8d6']),
        (9, ['#3fa8a0', '#8ee8d6', '#c8fff0', '#2f8f8a']),
        (10, ['#2f8f8a', '#52c4b6', '#2a7a7c']),
    ]
    for y, cols in bulb:
        x0 = 10 - len(cols) // 2 if len(cols) % 2 else 9 - len(cols) // 2 + 1
        x0 = 10 - (len(cols) // 2) if len(cols) == 3 else 8
        for i, col in enumerate(cols):
            c.px(x0 + i, y, col, glow=254 if col in ('#ffffff', '#f2fffb', '#d6fff4', '#c8fff0') else 200)
    c.px(10, 11, '#8ee8d6', glow=120)
    return c.out()


def glow_caps():
    """Three small mushrooms: pale lilac stems, violet domes with a lit upper left and cold blue spots that glow."""
    c = Canvas()
    stem = ['#9a98b8', '#c4c2dc', '#e6e4f2']
    cap = ['#2b2a6a', '#4543b4', '#6a68e0', '#9a98ff']
    spot = '#bff4ff'

    def mushroom(cx, base, h, w):
        for y in range(base - h, base + 1):
            c.px(cx, y, stem[1])
            c.px(cx - 1, y, stem[2]) if w >= 4 and y > base - h + 1 else None
            c.px(cx + 1, y, stem[0]) if w >= 4 and y > base - h + 1 else None
        top = base - h - 1
        for dy in range(0, 3):
            half = w // 2 - (1 if dy == 0 else 0) + (0 if dy < 2 else 0)
            for x in range(cx - half, cx + half + 1):
                col = cap[2] if dy == 0 else cap[1] if dy == 1 else cap[0]
                if dy == 0 and x < cx:
                    col = cap[3] if x == cx - half + 1 else cap[2]
                if dy == 1 and x == cx - half:
                    col = cap[2]
                c.px(x, top + dy, col)
        c.px(cx - 1, top, spot, glow=254)
        c.px(cx + 2 if w >= 5 else cx + 1, top + 1, spot, glow=254)
        c.px(cx, top + 1, spot, glow=200) if w >= 6 else None
    mushroom(4, 15, 5, 6)
    mushroom(10, 15, 7, 6)
    mushroom(14, 15, 3, 3)
    mushroom(7, 15, 2, 4)
    return c.out()


def sapling():
    """A thin pale trunk in a Y with three clumps of silver-teal leaves."""
    c = Canvas()
    bark = ['#6f7a8c', '#a4aebc', '#d0d8e2']
    leaf = ['#2f6a6c', '#4f9a98', '#86c9c0', '#c4eee6']
    for y in range(9, 16):
        c.px(8, y, bark[1] if y % 2 else bark[2])
    c.px(7, 9, bark[1])
    c.px(9, 8, bark[1])
    c.px(8, 15, bark[0])
    def clump(cx, cy, r):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + 1:
                    t = 1 + (1 if dx + dy < 0 else 0) - (1 if dx + dy > r else 0)
                    c.px(cx + dx, cy + dy, leaf[max(0, min(3, t))])
        c.px(cx - 1, cy - r, leaf[3])
    clump(5, 6, 2)
    clump(11, 5, 2)
    clump(8, 3, 2)
    return c.out()


# ------------------------------------------------------------------------------------------------------------------ leaves
def leaves():
    """Ghostwood leaves, redrawn in pass 6: the pass-5 leaves were a solid pale teal slab (opaque 0.96, five light tones in 3 to 5 px blocks)
    and read lighter and flatter than vanilla's. Vanilla leaves are dark, dense foliage with dark see-through gaps: roughly 0.6 to 0.8
    opaque, a deep shadow tone, clumps of 1 to 3 px and a few bright leaf strokes. Here: three noise scales cut into five dark silver-teal
    tones (the darkest share is the biggest), nine bright two to three pixel leaf strokes far apart, and see-through gaps (a quarter of
    the tile) only where the tone is darkest, in clumps of one to three pixels. Never a lone pixel."""
    from finish_p5 import farthest
    rng = rng_for('ghostwood_leaves')
    u = mix(rng, [(0.12, 0, 0), (0.28, 1.6, 1.6), (0.3, 0.9, 0.9), (0.3, 0.55, 0.55)])
    L = levels(u, (0.26, 0.30, 0.26, 0.14, 0.04))
    L = tidy(L, np.ones((S, S), bool))
    spots = [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(150)]
    for j in farthest(rng, spots, 8):
        x, y = spots[j]
        for (dx, dy, lv) in ((1, 0, 3), (0, 1, 3), (1, 1, 2), (-1, 0, 2)):
            if lv >= 3:
                L[(y + dy) % S, (x + dx) % S] = max(L[(y + dy) % S, (x + dx) % S], lv)
        L[y % S, x % S] = 4
    h = mix(rng_for('ghostwood_leaves', 'h'), [(0.5, 0.8, 0.8), (0.5, 1.5, 1.5)])
    pal = [hx(c) for c in ('#0d2327', '#163b3d', '#225553', '#30736c', '#4a9084')]
    im = Image.new('RGBA', (S, S))
    for y in range(S):
        for x in range(S):
            if h[y, x] < 0.42 and L[y, x] <= 1:
                continue
            im.putpixel((x, y), pal[int(L[y, x])] + (255,))
    return im, []


# ------------------------------------------------------------------------------------------------------------------ glass
def mirror_glass():
    """A glass block: a one pixel frame in silver-lilac, a pale blue translucent field and two diagonal glints (as vanilla glass)."""
    im = Image.new('RGBA', (S, S))
    frame = [hx(h) for h in ('#7e88a6', '#b9c3dc', '#e9eefa')]
    for y in range(S):
        for x in range(S):
            if x in (0, S - 1) or y in (0, S - 1):
                col = frame[2] if (x == 0 or y == 0) else frame[0]
                im.putpixel((x, y), col + (255,))
            else:
                im.putpixel((x, y), hx('#cfdcf5') + (84,))
    for (x, y) in ((2, 2), (3, 3), (4, 4), (5, 5), (3, 2), (4, 3), (5, 4)):
        im.putpixel((x, y), hx('#ffffff') + (235,))
    for (x, y) in ((9, 3), (10, 4), (11, 5), (7, 8), (8, 9), (9, 10)):
        im.putpixel((x, y), hx('#f2f6ff') + (190,))
    for (x, y) in ((12, 12), (11, 13), (13, 11)):
        im.putpixel((x, y), hx('#98a8cc') + (170,))
    return im, []


def mirror_pane_top():
    im = Image.new('RGBA', (S, S))
    for y in range(S):
        im.putpixel((7, y), hx('#e9eefa') + (255,))
        im.putpixel((8, y), hx('#7e88a6') + (255,))
    return im, []


# ------------------------------------------------------------------------------------------------------------------ items
def spirit_quartz():
    """An upright crystal with a pointed head: three facets (lit left, mid, shaded right) and a bright ridge, a deep violet outline."""
    c = Canvas()
    legend = dict(o='#3b2a6e', H='#f6efff', h='#c9b6f6', d='#8a6fd0', D='#5a43a6', w='#ffffff')
    c.grid("""
................
.......oo.......
......owHo......
.....owHhho.....
.....oHhhhdo....
....oHHhhhddo...
....oHhwhhddo...
....oHhhhhddo...
....oHhhhhddo...
....oHhhhhdDo...
....oHhhhddDo...
.....oHhhddDo...
.....oodddDoo...
.......ooDo.....
................
................
""", legend, glow={})
    return c.out()


def mirror_silver():
    c = Canvas()
    legend = dict(o='#394058', H='#fbfcff', h='#cfd6e6', m='#a3adc4', d='#6f7a96', D='#4a536e')
    c.grid("""
................
................
................
................
.......oooooooo.
......oHHHHHhho.
.....oHhhhhhhho.
....oHhhhhhhmdo.
...ooooooooodo..
..oHhhhhhhhmDo..
..oHhhhhhhmdDo..
..oHmmmmmmddDo..
..ooooooooooo...
................
................
................
""", legend)
    return c.out()


def spirit_pearl():
    """A pearl in the shape of vanilla's ender pearl: round, pale blue-white, a teal swirl, one bright glint on the upper left."""
    im = Image.new('RGBA', (S, S))
    cx, cy, r = 7.5, 7.5, 5.6
    base = [hx(h) for h in ('#2c4f6e', '#4f86a6', '#8fc4d6', '#c9ecf0', '#f4ffff')]
    rim = hx('#1e3350')
    for y in range(S):
        for x in range(S):
            dx, dy = x - cx, y - cy
            d = (dx * dx + dy * dy) ** 0.5
            if d > r:
                continue
            if d > r - 1.0:
                im.putpixel((x, y), rim + (255,))
                continue
            # light from the upper left, a swirl band wraps the sphere
            lit = 0.5 - (dx + dy) / (2.2 * r)
            swirl = ((dx * 0.8 - dy * 0.6) / r + 0.15 * (dy / r) ** 2)
            tone = lit * 4.0
            if abs(swirl + 0.1) < 0.16:
                tone -= 1.1
            if abs(swirl - 0.55) < 0.1:
                tone -= 0.8
            t = int(max(0, min(4, round(tone))))
            im.putpixel((x, y), base[t] + (255,))
    for (x, y) in ((5, 4), (6, 4), (5, 5)):
        im.putpixel((x, y), hx('#ffffff') + (255,))
    return im, [(x, y, 60) for y in range(S) for x in range(S) if im.getpixel((x, y))[3] and im.getpixel((x, y))[0] > 190]


ALL = {'silverbloom': silverbloom, 'wisp_reed': wisp_reed, 'spirit_lantern': spirit_lantern, 'glow_caps': glow_caps, 'ghostwood_sapling': sapling,
       'ghostwood_leaves': leaves, 'mirror_glass': mirror_glass, 'mirror_glass_pane_top': mirror_pane_top,
       'spirit_quartz': spirit_quartz, 'mirror_silver': mirror_silver, 'spirit_pearl': spirit_pearl}

if __name__ == '__main__':
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'limiar_sprites.png')
    scale = 8
    names = list(ALL)
    sheet = Image.new('RGBA', (len(names) * (S * scale + 8) + 8, S * scale * 2 + 24), (84, 84, 96, 255))
    flat = Image.new('RGBA', (S * scale, S * scale), (139, 139, 139, 255))
    for i, n in enumerate(names):
        im, _ = ALL[n]()
        big = im.resize((S * scale, S * scale), Image.NEAREST)
        x0 = 8 + i * (S * scale + 8)
        tile = Image.new('RGBA', big.size, (60, 62, 78, 255))
        tile.alpha_composite(big)
        sheet.alpha_composite(tile, (x0, 8))
        t2 = flat.copy()
        t2.alpha_composite(im)
        sheet.alpha_composite(t2.resize((S * 2, S * 2), Image.NEAREST).resize((S * scale, S * scale), Image.NEAREST) if False else t2.resize((S * scale, S * scale), Image.NEAREST), (x0, 16 + S * scale))
    sheet.convert('RGB').save(out)
    print(out, sheet.size)
