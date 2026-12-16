"""Noctis user-interface art: Blood Web icons and frames, web backgrounds, art icons, panels, HUDs.

Run from the project root:  python tools/ui.py [--review DIR]

Every sheet layout is a contract with the Java side (UiKit, WebScreen, ArtScreen, NoctisClient):
  textures/gui/web/icons.png        256x48   stats (v=0), keystones + origin (v=16), notables (v=32)
  textures/gui/web/frames_<p>.png   102x80   node frames 20 / 26 / 34 px, columns locked, open, taken
  textures/gui/web/bg_<p>.png       512x512  ritual ground behind the web
  textures/gui/arts.png             256xN    one icon per art in Arts.ALL order, 16 per row
  textures/gui/panel_<p>.png        32x96    three 9-slice panels: normal, highlighted, dim
  textures/gui/hud_<p>.png          128x48   124x40 HUD frame, 100x6 bar fill at v=40

Icons are authored as 16x16 character grids. Upper-case letters are materials shaded
automatically (light from the top left, a soft diagonal volume, tinted outlines); other
characters are explicit tones. Uses Pillow only.
"""
import colorsys
import math
import random
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, rgb, ROOT, TEX  # noqa: E402
from palette import LINES  # noqa: E402

GUI = TEX / 'gui'
JAVA = ROOT / 'src/main/java/br/noctis'


# ---------------------------------------------------------------------------------------- colour

def hexs(c):
    return '#%02x%02x%02x' % tuple(int(round(max(0, min(255, v)))) for v in c[:3])


def tone_ramp(base, dark_hue=.72, light_hue=.13, sat=1.0):
    """Six-step hue-shifted ramp around a mid colour: shadows drift to violet, lights to warm."""
    r, g, b = [v / 255 for v in rgb(base)[:3]]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i, (dv, ds, shift) in enumerate([(.22, 1.05, .35), (.42, 1.05, .22), (.68, 1.02, .1),
                                         (1, 1, 0), (1.18, .78, .12), (1.36, .42, .26)]):
        hh = h
        target = dark_hue if i < 3 else light_hue
        d = ((target - h + .5) % 1) - .5
        hh = (h + d * shift) % 1
        vv = min(1, v * dv) if i < 4 else min(1, v + (1 - v) * (dv - 1) * 2.2)
        ss = max(0, min(1, s * ds * sat))
        rr, gg, bb = colorsys.hsv_to_rgb(hh, ss, vv)
        out.append(hexs((rr * 255, gg * 255, bb * 255)))
    return out


R = dict(RAMPS)
R.update({
    'red': ['#25060f', '#55091d', '#8e1029', '#c81f36', '#f2545a', '#ffb4a2'],
    'flame': ['#3a0c06', '#7a1d08', '#c43d0a', '#f47a1c', '#ffc048', '#fff6c0'],
    'holy': ['#4a2a08', '#8a5a12', '#c99222', '#f2c544', '#ffe98a', '#fffbe0'],
    'frostr': ['#0b1e3a', '#1c4a7c', '#2f7fb8', '#5fc6ff', '#a8e8ff', '#f0fdff'],
    'moonr': ['#1a1c3a', '#363c6e', '#5d68a6', '#9aa8e2', '#d2dcff', '#ffffff'],
    'spectre': ['#0a2230', '#16485a', '#2a7c8c', '#58bcc0', '#a2ecdc', '#eafff8'],
    'smoke': ['#141218', '#2a2630', '#46404e', '#6a6274', '#958ca0', '#c8c0d0'],
    'plague': ['#101a08', '#22380e', '#3c5e18', '#6f9a3a', '#a8cc5c', '#e4f6a8'],
    'arcane': ['#06262a', '#0c4a50', '#14787a', '#22c3b5', '#76f0dc', '#e0fff6'],
    'night': ['#0c0a1c', '#1c1838', '#2e2a5e', '#4a4494', '#7a72cc', '#b8b0f4'],
    'lilac': ['#1e0a3a', '#3e166e', '#6226ae', '#8a3ff0', '#be86ff', '#ecd8ff'],
    'rust2': ['#240806', '#4c120c', '#7a2214', '#a8321e', '#d8603a', '#f8a880'],
    'ember': ['#2a0a04', '#5e1a06', '#9a320c', '#d0561c', '#f4924a', '#ffd6a0'],
    'leaf': ['#0a1c06', '#163a0c', '#2a6216', '#4f9a2e', '#84c84e', '#ccf096'],
    'flesh': ['#2a1410', '#54281e', '#8a4a36', '#b87458', '#dca486', '#f8d8c0'],
    'white': ['#3a3a4a', '#6a6a80', '#a0a0b4', '#cfd0dc', '#eeeef4', '#ffffff'],
    'dark': ['#050308', '#0c0812', '#16101e', '#221a2c', '#30263c', '#40344e'],
})
for key, line in LINES.items():
    R['L_' + key] = tone_ramp(line['dominant'])
    R['A_' + key] = tone_ramp(line['accent'])

# material letters shared by every glyph; a glyph may extend or override them
MAT = {
    'R': 'red', 'B': 'bone', 'G': 'gold', 'S': 'silver', 'I': 'iron', 'W': 'wood', 'L': 'leather',
    'K': 'blackiron', 'F': 'flame', 'H': 'holy', 'M': 'moonr', 'C': 'frostr', 'V': 'venom', 'T': 'spectre',
    'O': 'smoke', 'N': 'night', 'X': 'lilac', 'E': 'ember', 'Y': 'leaf', 'Q': 'brass', 'U': 'rust2',
    'D': 'dark', 'Z': 'arcane', 'J': 'flesh', 'A': 'ash', 'P': 'plague',
}


# ----------------------------------------------------------------------------------- glyph engine

def rows_of(text):
    rows = [r for r in text.strip('\n').split('\n')]
    w = max(len(r) for r in rows)
    return [r.ljust(w, '.') for r in rows]


class Glyph:
    """A grid of cells. Each cell is None or (ramp, tone) where tone None means auto-shade,
    plus a region id so separate parts shade separately."""

    def __init__(self, w=16, h=16):
        self.w, self.h = w, h
        self.c = [[None] * w for _ in range(h)]

    @staticmethod
    def parse(text, key=None, w=16, h=16):
        g = Glyph(w, h)
        g.add(text, key)
        return g

    def add(self, text, key=None, dx=0, dy=0, flip=False):
        """Paint a grid onto the glyph. ' ' keeps the cell below, '.' keeps it too, ',' clears."""
        key = dict(MAT, **(key or {}))
        for y, row in enumerate(rows_of(text)):
            if flip:
                row = row[::-1]
            for x, ch in enumerate(row):
                X, Y = x + dx, y + dy
                if not (0 <= X < self.w and 0 <= Y < self.h) or ch in ' .':
                    continue
                if ch == ',':
                    self.c[Y][X] = None
                elif ch == '0':
                    self.c[Y][X] = ('#outline', 0, None)
                elif ch == '*':
                    self.c[Y][X] = ('white', 5, '*')
                elif ch in key:
                    v = key[ch]
                    if isinstance(v, tuple):
                        self.c[Y][X] = (R_OF(v[0]), v[1], ch)
                    else:
                        self.c[Y][X] = (R_OF(v), None, ch)
                elif ch.lower() != ch.upper() and ch.upper() in key and not isinstance(key[ch.upper()], tuple):
                    # lower case of a material letter: its highlight
                    self.c[Y][X] = (R_OF(key[ch.upper()]), 5, ch.upper())
                elif ch in '12345':
                    self.c[Y][X] = (key.get('P', 'red') if not isinstance(key.get('P'), tuple) else 'red', int(ch), 'P')
                else:
                    raise KeyError(f'unknown glyph char {ch!r}')
        return self

    def copy(self):
        g = Glyph(self.w, self.h)
        g.c = [r[:] for r in self.c]
        return g

    def over(self, other, dx=0, dy=0):
        for y in range(other.h):
            for x in range(other.w):
                v = other.c[y][x]
                if v is not None and 0 <= x + dx < self.w and 0 <= y + dy < self.h:
                    self.c[y + dy][x + dx] = v
        return self

    def recolor(self, mapping):
        """Swap ramps: {'red': 'venom'}."""
        for y in range(self.h):
            for x in range(self.w):
                v = self.c[y][x]
                if v and v[0] in mapping:
                    self.c[y][x] = (mapping[v[0]],) + v[1:]
        return self

    def flip(self):
        for r in self.c:
            r.reverse()
        return self

    def shift(self, dx, dy):
        g = Glyph(self.w, self.h)
        return g.over(self, dx, dy)

    def filled(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.c[y][x] is not None

    def outline(self, corners=False):
        """Wrap every filled cell in a tinted outline."""
        near = [(0, 1), (1, 0), (0, -1), (-1, 0)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if corners else [])
        add = []
        for y in range(self.h):
            for x in range(self.w):
                if self.c[y][x] is None and any(self.filled(x + i, y + j) and self.c[y + j][x + i][0] != '#outline'
                                                for i, j in near):
                    add.append((x, y))
        for x, y in add:
            self.c[y][x] = ('#outline', 0, None)
        return self

    # ---- rendering
    def regions(self):
        seen = {}
        rid = 0
        for y in range(self.h):
            for x in range(self.w):
                v = self.c[y][x]
                if v is None or v[1] is not None or (x, y) in seen:
                    continue
                stack = [(x, y)]
                seen[(x, y)] = rid
                cells = []
                while stack:
                    cx, cy = stack.pop()
                    cells.append((cx, cy))
                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + i, cy + j
                        if (nx, ny) in seen or not self.filled(nx, ny):
                            continue
                        n = self.c[ny][nx]
                        if n[1] is None and n[2] == v[2]:
                            seen[(nx, ny)] = rid
                            stack.append((nx, ny))
                yield cells
                rid += 1

    def render(self, light=1.0):
        tone = {}
        for cells in self.regions():
            xs = [p[0] for p in cells]
            ys = [p[1] for p in cells]
            x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
            span = max(1, (x1 - x0) + (y1 - y0))
            cs = set(cells)
            for x, y in cells:
                u = ((x - x0) + (y - y0)) / span
                base = 4 if u < .3 else 3 if u < .62 else 2
                if span <= 2:
                    base = 3
                up, left = (x, y - 1) not in cs, (x - 1, y) not in cs
                down, right = (x, y + 1) not in cs, (x + 1, y) not in cs
                t = base
                if up and left:
                    t += 1
                elif up or left:
                    t += 1 if not (down or right) else 0
                if (down and right) and not (up or left):
                    t -= 1
                elif (down or right) and not (up or left):
                    t -= 1 if base <= 3 else 0
                tone[(x, y)] = max(1, min(5, t))
        im = Image.new('RGBA', (self.w, self.h))
        for y in range(self.h):
            for x in range(self.w):
                v = self.c[y][x]
                if v is None:
                    continue
                if v[0] == '#outline':
                    continue
                t = v[1] if v[1] is not None else tone[(x, y)]
                im.putpixel((x, y), rgb(R[v[0]][t]))
        # outlines: darkest tone of the neighbouring material, a step lighter facing the light
        for y in range(self.h):
            for x in range(self.w):
                v = self.c[y][x]
                if v is None or v[0] != '#outline':
                    continue
                mat = None
                for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    if self.filled(x + i, y + j) and self.c[y + j][x + i][0] not in ('#outline', 'white'):
                        mat = self.c[y + j][x + i][0]
                        break
                mat = mat or 'dark'
                empty = lambda i, j: not self.filled(x + i, y + j)
                score = empty(0, -1) + empty(-1, 0) - empty(0, 1) - empty(1, 0)
                im.putpixel((x, y), rgb(R[mat][1 if score > 0 else 0]))
        return im


def G(text, key=None, outline=True, corners=False):
    g = Glyph.parse(text, key)
    if outline:
        g.outline(corners)
    return g


def stack(*images):
    out = Image.new('RGBA', images[0].size)
    for im in images:
        out.alpha_composite(im)
    return out


# ------------------------------------------------------------------------------------ primitives

def _set(g, x, y, mat, tone=None, tag=None):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < g.w and 0 <= y < g.h:
        g.c[y][x] = (R_OF(mat), tone, tag or mat)


def R_OF(mat):
    return MAT.get(mat, mat) if len(mat) == 1 else mat


def line(g, x0, y0, x1, y1, mat, tone=None, tag=None):
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    for i in range(n + 1):
        t = i / max(1, n)
        _set(g, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, mat, tone, tag)
    return g


def disc(g, cx, cy, r, mat, tone=None, tag=None):
    for y in range(g.h):
        for x in range(g.w):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                _set(g, x, y, mat, tone, tag)
    return g


def ringp(g, cx, cy, r0, r1, mat, tone=None, tag=None, a0=0, a1=360):
    for y in range(g.h):
        for x in range(g.w):
            d = math.hypot(x - cx, y - cy)
            a = math.degrees(math.atan2(y - cy, x - cx)) % 360
            inside = (a0 <= a <= a1) if a0 <= a1 else (a >= a0 or a <= a1)
            if r0 <= d <= r1 and inside:
                _set(g, x, y, mat, tone, tag)
    return g


def poly(g, pts, mat, tone=None, tag=None):
    for y in range(g.h):
        for x in range(g.w):
            px, py = x + .5, y + .5
            inside = False
            j = len(pts) - 1
            for i in range(len(pts)):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                _set(g, x, y, mat, tone, tag)
    return g


def thick(g, x0, y0, x1, y1, mat, w=2, tone=None, tag=None):
    """A diagonal-friendly thick line: the main line plus parallel copies."""
    for k in range(w):
        ox, oy = (k + 1) // 2 * (1 if k % 2 else -1), 0
        line(g, x0 + ox, y0 + oy, x1 + ox, y1 + oy, mat, tone, tag)
    return g


def blade(g, x0, y0, x1, y1, mat='S', hi=True):
    """A diagonal blade from hilt (x0,y0) to tip (x1,y1), lit on its upper-left edge."""
    line(g, x0, y0, x1, y1, mat, 3, mat + 'b')
    line(g, x0 + 1, y0, x1, y1 + 1 if y1 < y0 else y1, mat, 2, mat + 'b')
    line(g, x0, y0 - 1 if y1 < y0 else y0 + 1, x1 - 1 if x1 > x0 else x1 + 1, y1, mat, 5 if hi else 4, mat + 'b')
    return g


def review(images, labels, path, scale=5, cols=16, bg=(22, 16, 28, 255), pad=6):
    """Contact sheet: every image at `scale` with its 1x copy and a label."""
    font = ImageFont.load_default()
    cw = max(im.width for im in images) * scale + pad * 2
    ch = max(im.height for im in images) * scale + 34
    rows = (len(images) + cols - 1) // cols
    out = Image.new('RGBA', (cols * cw, rows * ch), bg)
    d = ImageDraw.Draw(out)
    for i, (im, lab) in enumerate(zip(images, labels)):
        x, y = (i % cols) * cw + pad, (i // cols) * ch + 4
        out.alpha_composite(im.resize((im.width * scale, im.height * scale), Image.NEAREST), (x, y))
        out.alpha_composite(im, (x, y + im.height * scale + 3))
        d.text((x + im.width + 4, y + im.height * scale + 2), str(lab)[:16], fill=(200, 180, 190, 255), font=font)
    out.save(path)
    return out


# ----------------------------------------------------------------------------------- stat icons
# Each stat has a material key; '~' style explicit tones are declared per glyph.
SK = {'~': ('silver', 2), '+': ('silver', 5), '^': ('gold', 5), '_': ('gold', 2), '-': ('red', 2),
      '%': ('wood', 2), ':': ('leather', 2), '!': ('white', 5), ';': ('frostr', 2), '=': ('iron', 2)}

STAT_GRIDS = {
    'HEALTH': """
................
................
...RRR....RRR...
..RrrRR..RRRRR..
.RrrRRRRRRRRRRR.
.RrRRRRRRRRRRRR.
.RRRRRRRRRRRRRR.
.RRRRRRRRRRRRR-.
..RRRRRRRRRRR-..
...RRRRRRRRR-...
....RRRRRRR-....
.....RRRRR-.....
......RRR-......
.......R-.......
................
................""",
    'DAMAGE': """
................
.............+..
............sS~.
...........sS~..
..........sS~...
.........sS~....
........sS~.....
...G...sS~......
....G.sS~.......
.....GS~........
.....LGG........
....LL..G.......
...LL...........
..GG............
..GG............
................""",
}

STAT_GRIDS.update({
    'ARMOR': """
................
..PPP......PPP..
.PPPPS....SPPPP.
.PPPPSS..SSPPPP.
.PPPSSSSSSSSPPP.
.PP.SSSSSSSS.PP.
.PP.SSSSSSSS.PP.
.P..SSSSSSSS..P.
....SSSSSSSS....
....SSSSSSSS....
....LLLGGLLL....
....SSSSSSSS....
....SSSSSSSS....
.....SSSSSS.....
................
................""",    'SPEED': """
................
................
Z....QQQQQ......
ZZz..LLLLL......
.ZZZZLLLLL......
..ZZZLLLLL......
ZZZZZLLLLL......
.ZZZZLLLLL......
...ZZLLLLLL.....
.....LLLLLLLL...
.....LLLLLLLLLL.
.....LLLLLLLLLL.
.....KKKKKKKKKK.
................
................
................""",
    'LIFESTEAL': """
................
.BBBB......BBBB.
.BBBB......BBBB.
..BBB......BBB..
..BBB..RR..BBB..
...BB.RRRR.BB...
...B..RRRR..B...
.....RRRRRR.....
....RRRRRRRR....
....RrRRRRRR....
....RrRRRRRR....
....RRRRRRR-....
.....RRRRR-.....
......RRRR......
................
................""",    'ENERGY_CAP': """
................
...RRRRRRRRRR...
.GGGGGGGGGGGGGG.
.GRGGGGGGGGGGGG.
..RGGGGRRGGGGG..
..GGGGGRRGGGGG..
...GGGGGGGGGG...
....GGGGGGGG....
......GGGG......
.......GG.......
.......GG.......
......GGGG......
....GGGGGGGG....
...GGGGGGGGGG...
................
................""",
    'COOLDOWN': """
................
..WWWWWWWWWWWW..
...CCCCCCCCCC...
...COOOOOOOOC...
....CGGGGGGC....
.....CGGGGC.....
......CGGC......
.......CC.......
......CGGC......
.....COGGOC.....
....COOGGOOC....
...COOGGGGOOC...
...CGGGGGGGGC...
..WWWWWWWWWWWW..
................
................""",
    'KNOCKBACK': """
................
.......II.......
......I..I......
.......II.......
....IIIIIIII....
.......II.......
.......II.......
.......II.......
.......II.......
.I.....II.....I.
.II....II....II.
..II...II...II..
...III.II.III...
.....IIIIII.....
................
................""",
})
STAT_KEYS = {
    'ARMOR': {'P': 'steel', 'S': 'silver'},
    'SPEED': {'Z': 'white'},
    'COOLDOWN': {'C': 'glass', 'O': 'ink'},
    'KNOCKBACK': {'I': 'steel'},
}


def stat_glyph(name):
    key = dict(SK, **STAT_KEYS.get(name, {}))
    if name in STAT_GRIDS:
        return G(STAT_GRIDS[name], key)
    g = Glyph()
    if name == 'RANGED':
        ringp(g, 14.5, 14.5, 10.6, 12.2, 'W', None, 'W', 180, 270)
        line(g, 3, 13, 13, 3, 'white', 3, 's')
        line(g, 12, 12, 4, 4, 'W', 4, 'a')
        poly(g, [(1, 1), (6, 2.2), (2.2, 6)], 'S', None, 'S')
        for p in [(12, 10), (13, 11), (10, 12), (11, 13), (13, 12), (12, 13)]:
            _set(g, *p, 'R', 4, 'f')
    elif name == 'CRIT_CHANCE':
        ringp(g, 7.5, 7.5, 4.6, 6.3, 'G', None, 'G')
        for a in (0, 90, 180, 270):
            for r in (5.0, 6.0, 7.0):
                pass
        for x0, y0, x1, y1 in [(7, 0, 7, 3), (8, 0, 8, 3), (7, 12, 7, 15), (8, 12, 8, 15),
                               (0, 7, 3, 7), (0, 8, 3, 8), (12, 7, 15, 7), (12, 8, 15, 8)]:
            line(g, x0, y0, x1, y1, 'S', None, 'S%d%d' % (x0, y0))
        disc(g, 7.5, 7.5, 1.6, 'R', None, 'R')
    elif name == 'CRIT_DAMAGE':
        pts = []
        for i in range(16):
            r = 7.6 if i % 2 == 0 else 3.4
            if i % 4 == 2:
                r = 5.6
            a = math.radians(i * 22.5 - 90 + 11)
            pts.append((8 + math.cos(a) * r, 8 + math.sin(a) * r))
        poly(g, pts, 'F', None, 'F')
        disc(g, 8, 8, 2.2, 'H', None, 'H')
        _set(g, 7, 7, 'white', 5, '*')
    elif name == 'TOUGHNESS':
        poly(g, [(1.5, 1.5), (14.5, 1.5), (14.5, 8), (8, 15), (1.5, 8)], 'Q', None, 'Q')
        poly(g, [(3, 3), (13, 3), (13, 8), (8, 13.4), (3, 8)], 'S', None, 'S')
        line(g, 8, 3, 8, 13, 'Q', None, 'q1')
        line(g, 3, 7, 12, 7, 'Q', None, 'q1')
        line(g, 7, 3, 7, 13, 'Q', None, 'q1')
    elif name == 'ATTACK_SPEED':
        for flip in (False, True):
            h = Glyph()
            blade(h, 6, 9, 13, 2)
            line(h, 3, 7, 7, 11, 'G', None, 'G')
            line(h, 4, 11, 2, 13, 'L', None, 'L')
            _set(h, 1, 14, 'G', 4, 'g')
            if flip:
                h.flip()
            g.over(h)
    elif name == 'LIFESTEAL':
        disc(g, 7.5, 10, 4.6, 'R', None, 'R')
        poly(g, [(7.5, 2.5), (3.2, 9), (11.8, 9)], 'R', None, 'R')
        poly(g, [(1.5, 0.5), (5.5, 0.5), (3, 6.5)], 'B', None, 'B1')
        poly(g, [(10, 0.5), (14, 0.5), (12.5, 6.5)], 'B', None, 'B2')
        _set(g, 5, 9, 'red', 5, 'h')
        _set(g, 5, 10, 'red', 5, 'h')
        _set(g, 6, 8, 'red', 5, 'h')
    elif name == 'ENERGY_REGEN':
        disc(g, 7.5, 10.5, 4.8, 'C', None, 'C')
        line(g, 6, 3, 6, 6, 'C', None, 'C')
        line(g, 9, 3, 9, 6, 'C', None, 'C')
        for y in range(3, 7):
            _set(g, 7, y, 'glass', 2, 'n')
            _set(g, 8, y, 'glass', 2, 'n')
        line(g, 5, 2, 10, 2, 'Q', None, 'Q')
        for y in range(9, 16):
            for x in range(16):
                if (x - 7.5) ** 2 + (y - 10.5) ** 2 <= 3.6 ** 2:
                    _set(g, x, y, 'T', None, 'T')
        for x, y in [(5, 9), (9, 11)]:
            _set(g, x, y, 'spectre', 5, '*')
        for x, y in [(12, 2), (13, 0), (11, 0)]:
            _set(g, x, y, 'T', 4, 'b%d' % x)
        g = g.copy()
        g.c = [r for r in g.c]
        g2 = Glyph().over(g, 0, 0)
        g = g2
        for x, y in [(11, 1), (13, 3), (12, 0)]:
            pass
    elif name == 'ART_POWER':
        ringp(g, 7.5, 7.5, 5.4, 6.4, 'G', None, 'G')
        pts = []
        for i in range(8):
            r = 7.4 if i % 2 == 0 else 2.2
            a = math.radians(i * 45 - 90)
            pts.append((8 + math.cos(a) * r, 8 + math.sin(a) * r))
        poly(g, pts, 'X', None, 'X')
        disc(g, 7.6, 7.6, 1.2, 'white', 5, '*')
    elif name == 'REGEN':
        poly(g, [(7.5, 13), (1.5, 9), (1, 4), (5, 5.5), (8, 10)], 'Y', None, 'Y1')
        poly(g, [(8, 13), (14, 9), (14.5, 4), (10.5, 5.5), (7.5, 10)], 'Y', None, 'Y2')
        line(g, 7, 9, 7, 14, 'W', None, 'W')
        for x, y in [(7, 1), (7, 2), (7, 3), (7, 4), (6, 2), (8, 2), (5, 2), (9, 2), (6, 3), (8, 3)]:
            pass
        for x, y in [(7, 1), (8, 1), (7, 2), (8, 2), (5, 3), (6, 3), (7, 3), (8, 3), (9, 3), (10, 3),
                     (5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 4), (7, 5), (8, 5), (7, 6), (8, 6)]:
            _set(g, x, y, 'R', None, 'R')
    return g.outline()


STATS = ['HEALTH', 'DAMAGE', 'RANGED', 'CRIT_CHANCE', 'CRIT_DAMAGE', 'ARMOR', 'TOUGHNESS', 'SPEED',
         'ATTACK_SPEED', 'LIFESTEAL', 'ENERGY_CAP', 'ENERGY_REGEN', 'ART_POWER', 'COOLDOWN', 'REGEN', 'KNOCKBACK']


def mirror(text):
    """Left halves (8 wide) mirrored into 16-wide rows; auto shading keeps the light top-left."""
    return '\n'.join(r + r[::-1] if len(r) == 8 else r for r in rows_of(text))


def gild(glyph, sparkle=True):
    """The notable variant: the outline turns to gold filigree, an outer dark rim sets it off,
    and a four-point glint marks the top right."""
    g = glyph.copy()
    im = g.render()
    out = Image.new('RGBA', im.size)
    gold = R['gold']
    for y in range(16):
        for x in range(16):
            v = g.c[y][x]
            if v is None:
                continue
            if v[0] == '#outline':
                emp = lambda i, j: not g.filled(x + i, y + j)
                score = emp(0, -1) + emp(-1, 0) - emp(0, 1) - emp(1, 0)
                out.putpixel((x, y), rgb(gold[3] if score > 0 else gold[2] if score == 0 else gold[1]))
            else:
                r, gg, b, a = im.getpixel((x, y))
                # richer: a touch brighter and warmer
                out.putpixel((x, y), (min(255, int(r * 1.08 + 10)), min(255, int(gg * 1.05 + 4)), int(b * .96), a))
    # dark rim outside the gold
    rim = []
    for y in range(16):
        for x in range(16):
            if g.c[y][x] is None and any(0 <= x + i < 16 and 0 <= y + j < 16 and g.c[y + j][x + i] is not None
                                         for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0))):
                rim.append((x, y))
    for x, y in rim:
        out.putpixel((x, y), rgb('#1a0c06'))
    if sparkle:
        # a glint in the emptiest corner
        best = None
        for cx, cy in ((13, 2), (2, 2), (13, 13), (2, 13)):
            occ = sum(1 for i in range(-2, 3) for j in range(-2, 3) if out.getpixel((cx + i, cy + j))[3] > 0)
            if best is None or occ < best[0]:
                best = (occ, cx, cy)
        _, cx, cy = best
        for i, j, c in ((0, 0, '#ffffff'), (1, 0, '#fff2a8'), (-1, 0, '#fff2a8'), (0, 1, '#fff2a8'), (0, -1, '#fff2a8'),
                        (2, 0, '#c99222'), (-2, 0, '#c99222'), (0, 2, '#c99222'), (0, -2, '#c99222')):
            if 0 <= cx + i < 16 and 0 <= cy + j < 16:
                out.putpixel((cx + i, cy + j), rgb(c))
    return out


KEYSTONE_GRIDS = {
    'UNDYING': mirror("""
........
Z.......
ZZZ.....
ZZZZZ...
.ZZZZ...
ZZZZRRR.
.ZZRRRRR
..ZRRRRR
ZZZRRRRR
.ZZZRRRR
...ZRRRR
.....RRR
......RR
.......R
........
........"""),
    'EXECUTIONER': """
..........SS....
...ss.....WW....
..sSSS....WW....
.sSSSSS..SWW....
.sSSSSSSSSWW....
sSSSSSSSSSWW....
sSSSSSSSSSWW....
RSSSSSSSSSWW....
RSSSSSSSSSWW....
.RSSSSSS..WW....
.RRSSS....WW....
..RR......WW....
.R........WW....
.........GWWG...
..........WW....
..........GG....""",    'OVERFLOW': """
....XXXXXXXX....
..XXXXxxXXXXXX..
.XGGGGGGGGGGGGX.
.XGGGGGGGGGGGGX.
.X.GGGGGGGGGG.X.
.X.GGGGRRGGGG.X.
.X..GGGRRGGG..X.
.X...GGGGGG...X.
......GGGG....X.
.X.....GG.......
.......GG.....X.
......GGGG......
....GGGGGGGG..X.
...GGGGGGGGGG...
................
................""",
    'IRON': """
................
....IIIIIIII....
...IIIIGGIIII...
..IIIIIGGIIIII..
..IIIIIGGIIIII..
..DDDDDGGDDDDD..
..IIIIIGGIIIII..
..IIIIIGGIIIII..
..IIIIIGGIDIDI..
..IIIIIGGIIDII..
..IIIIIGGIDIDI..
..IIIIIGGIIIII..
..IIIIIGGIIIII..
..GGGGGGGGGGGG..
................
................""",
}
KEYSTONES = ['Undying Blood', 'Executioner', 'Deadeye', 'Overflow', 'Iron Covenant', 'Bloodrush']
SPOKE_HUE = ['#e0354f', '#ff8a1e', '#ffd84a', '#a76bff', '#7fa8d8', '#58e0a0']


def keystone_glyph(i):
    key = dict(SK, Z='white', D=('dark', 1))
    if i == 0:
        g = G(KEYSTONE_GRIDS['UNDYING'], key)
        _set(g, 5, 7, 'red', 5, 'h')
        _set(g, 5, 8, 'red', 5, 'h')
        _set(g, 6, 6, 'red', 5, 'h')
        return g
    if i == 1:
        return G(KEYSTONE_GRIDS['EXECUTIONER'], key)
    if i == 2:
        g = Glyph()
        for y in range(16):
            for x in range(16):
                if (x - 7.5) ** 2 + (y - 13.5) ** 2 <= 9.5 ** 2 and (x - 7.5) ** 2 + (y - 1.5) ** 2 <= 9.5 ** 2:
                    _set(g, x, y, 'white', None, 'w')
        disc(g, 7.5, 7.5, 3.2, 'R', None, 'R')
        for y in range(6, 10):
            _set(g, 7, y, 'dark', 1, 'p')
            _set(g, 8, y, 'dark', 1, 'p')
        _set(g, 6, 5, 'red', 5, 'h')
        for x0, y0, x1, y1 in [(7, 0, 7, 1), (8, 0, 8, 1), (7, 14, 7, 15), (8, 14, 8, 15)]:
            line(g, x0, y0, x1, y1, 'G', None, 'G%d%d' % (x0, y0))
        return g.outline()
    if i == 3:
        return G(KEYSTONE_GRIDS['OVERFLOW'], key)
    if i == 4:
        return G(KEYSTONE_GRIDS['IRON'], key)
    g = Glyph()
    disc(g, 8.5, 8, 4.4, 'R', None, 'R')
    poly(g, [(8.5, 3.4), (8.5, 12.6), (15.2, 8)], 'R', None, 'R')
    for y, x0, x1 in [(5, 0, 3), (8, 0, 2), (11, 0, 3)]:
        line(g, x0, y, x1, y, 'white', None, 'w%d' % y)
    _set(g, 6, 6, 'red', 5, 'h')
    _set(g, 6, 7, 'red', 5, 'h')
    _set(g, 7, 5, 'red', 5, 'h')
    return g.outline()


def origin_glyph():
    g = Glyph()
    ringp(g, 7.5, 7.5, 5.6, 7.3, 'G', None, 'G')
    disc(g, 7.5, 7.5, 5.5, 'dark', 2, 'd')
    for s in range(6):
        a = math.radians(-90 + s * 60)
        x, y = 7.5 + math.cos(a) * 6.4, 7.5 + math.sin(a) * 6.4
        hue = tone_ramp(SPOKE_HUE[s])
        R['spoke%d' % s] = hue
        for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
            _set(g, x - .5 + i, y - .5 + j, 'spoke%d' % s, 4 if (i, j) == (0, 0) else 3, 'sp%d' % s)
    disc(g, 7.5, 7.5, 3.1, 'R', None, 'R')
    _set(g, 6, 6, 'white', 5, '*')
    return g.outline()


# ------------------------------------------------------------------------------------- web frames

FRAME_SIZES = (20, 26, 34)


def outline_cell(g, x, y):
    if 0 <= x < g.w and 0 <= y < g.h:
        g.c[y][x] = ('#outline', 0, None)


def socket(g, size, r, tint, lit=None):
    """The dark round socket the icon sits in, faintly tinted and lit from the top left. A taken
    node's socket glows along its rim."""
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c)
            if d < r:
                rimcell = d > r - 1.1
                if lit and rimcell:
                    up = (x - c) + (y - c) > 0
                    _set(g, x, y, lit, 2 if up else 1, 'sock')
                else:
                    k = 1 if rimcell else 2
                    _set(g, x, y, tint, k, 'sock')


def carve(g, x0, y0, x1, y1, mats, deep=0, lip=4):
    """Gouge a line into cells of the given materials: a dark groove with a lit lower lip."""
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    for i in range(n + 1):
        t = i / max(1, n)
        x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
        if 0 <= x < g.w and 0 <= y < g.h and g.c[y][x] and g.c[y][x][0] in mats:
            mat = g.c[y][x][0]
            g.c[y][x] = (mat, deep, 'carve')
            if 0 <= y + 1 < g.h and g.c[y + 1][x] and g.c[y + 1][x][0] in mats and g.c[y + 1][x][2] != 'carve':
                g.c[y + 1][x] = (mat, lip, 'lip')


def glow(im, color, strength=.55, reach=3):
    """Soft light spilling into the transparent margin of a frame cell."""
    w, h = im.size
    src = im.copy()
    col = rgb(color)
    for y in range(h):
        for x in range(w):
            if src.getpixel((x, y))[3]:
                continue
            best = 99
            for j in range(-reach, reach + 1):
                for i in range(-reach, reach + 1):
                    if 0 <= x + i < w and 0 <= y + j < h and src.getpixel((x + i, y + j))[3] == 255:
                        best = min(best, math.hypot(i, j))
            if best <= reach:
                a = int(255 * strength * (1 - (best - 1) / reach) ** 1.4)
                if a > 8:
                    im.putpixel((x, y), col[:3] + (max(0, min(255, a)),))
    return im


R.update({
    'sockv': tone_ramp('#2a1420'), 'sockw': tone_ramp('#18202e'), 'sockh': tone_ramp('#2a2014'),
    'glassdim': ['#140608', '#22090e', '#341016', '#46161e', '#5a2028', '#703038'],
    'glassred': ['#3a0610', '#6e0a1c', '#a8122a', '#e0243c', '#ff6a6a', '#ffd0c0'],
    'glasshot': ['#6e0a1c', '#b8142e', '#ff2a44', '#ff6070', '#ffb0a8', '#ffffff'],
    'stone': ['#121418', '#22262e', '#363b46', '#4d5360', '#6a717e', '#8e95a2'],
    'stonedim': ['#0e0f12', '#1a1c22', '#272a32', '#343842', '#444955', '#565c68'],
    'moonglow': ['#1a3050', '#2e5a8a', '#4a8ac0', '#7ab8ee', '#b4dcff', '#f0faff'],
    'moondim': ['#10141c', '#1a2130', '#263044', '#344158', '#465670', '#5c6e8a'],
    'brassdim': ['#140e06', '#24190c', '#382814', '#4a3620', '#5e472c', '#76603e'],
    'goldhot': ['#5a3208', '#9a6010', '#d89a20', '#ffcc40', '#ffec90', '#ffffff'],
    'leatherdim': ['#0e0806', '#1a0f0b', '#281812', '#36211a', '#462c22', '#5a3a2e'],
})


def frame_vampire(size, state):
    g = Glyph(size, size)
    c = (size - 1) / 2
    iron = 'blackiron' if state else 'pewter'
    glass = ['glassdim', 'glassred', 'glasshot'][state]
    rim = size / 2 - 1.2
    if size == 20:
        ringp(g, c, c, 8.0, rim, iron, None, 'i')
        ringp(g, c, c, 7.2, 8.0, glass, None, 'g')
        socket(g, size, 7.2, 'sockv', 'glassred' if state == 2 else None)
    elif size == 26:
        # dark iron band with a ring of red glass and four blood drops at the cardinal points
        ringp(g, c, c, 9.4, rim, iron, None, 'i')
        ringp(g, c, c, 8.0, 9.4, glass, None, 'g')
        for a in (45, 135, 225, 315):
            x, y = c + math.cos(math.radians(a)) * (rim - .4), c + math.sin(math.radians(a)) * (rim - .4)
            disc(g, x, y, 1.6, glass, None, 'd%d' % a)
        socket(g, size, 8.0, 'sockv', 'glassred' if state == 2 else None)
    else:
        # the keystone: a ritual seal of iron with eight thorns and dripping red glass
        pts = []
        for i in range(16):
            r = rim + .6 if i % 2 == 0 else rim - 2.6
            a = math.radians(i * 22.5 - 90)
            pts.append((c + .5 + math.cos(a) * r, c + .5 + math.sin(a) * r))
        poly(g, pts, iron, None, 'thorn')
        ringp(g, c, c, 10.2, 13.2, iron, None, 'i')
        ringp(g, c, c, 8.6, 10.2, glass, None, 'g')
        for i in range(6):
            a = math.radians(-90 + i * 60 + 30)
            disc(g, c + math.cos(a) * 11.7, c + math.sin(a) * 11.7, 1.25, glass, None, 'j%d' % i)
        socket(g, size, 8.6, 'sockv', 'glassred' if state == 2 else None)
    g.outline()
    im = g.render()
    if size == 34 or size == 26:
        # drops of blood hang from the bottom of the frame
        for x, ln in ((c - 3, 2), (c + 2, 3)) if size == 34 else ((c + 1, 2),):
            x = int(x)
            for k in range(ln + 1):
                y = size - 3 - (2 if size == 34 else 1) + k
                if 0 <= y < size:
                    col = R[glass][3 if k < ln else 4]
                    im.putpixel((x, y), rgb(col))
    if state == 2:
        glow(im, '#ff2a44', .5, 2)
    elif state == 1:
        glow(im, '#a8122a', .25, 1)
    return im


def frame_werewolf(size, state):
    g = Glyph(size, size)
    c = (size - 1) / 2
    stone = 'stone' if state else 'stonedim'
    rune = ['moondim', 'moonr', 'moonglow'][state]
    rnd = random.Random(size * 7 + 3)
    rim = size / 2 - 1.3
    n = 12 if size > 20 else 10
    pts = []
    for i in range(n):
        a = math.radians(i * 360 / n - 90 + 8)
        r = rim - rnd.uniform(0, 1.1 if size > 20 else .6)
        pts.append((c + .5 + math.cos(a) * r, c + .5 + math.sin(a) * r))
    poly(g, pts, stone, None, 'st')
    sock = 7.2 if size == 20 else 8.0 if size == 26 else 8.6
    if size >= 26:
        ringp(g, c, c, sock, sock + 1.1, rune, None, 'rr')
        # carved runes: short ticks around the band
        for i in range(8 if size == 26 else 12):
            a = math.radians(i * (45 if size == 26 else 30) - 90 + 22)
            r0, r1 = sock + 2.0, rim - 1.6
            x0, y0 = c + math.cos(a) * r0, c + math.sin(a) * r0
            x1, y1 = c + math.cos(a) * r1, c + math.sin(a) * r1
            if size == 34 and i % 3 == 0:
                continue
            line(g, x0, y0, x1, y1, rune, 2 if state == 0 else 3, 'run')
    else:
        ringp(g, c, c, sock, sock + .8, rune, None, 'rr')
    if size == 34:
        # a crescent moon inlaid at the crown of the stone, three claw marks raking its lower right
        for y in range(size):
            for x in range(size):
                if (x - c) ** 2 + (y - 4.6) ** 2 <= 3.9 ** 2 and (x - c - 1.9) ** 2 + (y - 3.7) ** 2 > 3.2 ** 2:
                    edge = (x - c) ** 2 + (y - 4.6) ** 2 > 2.9 ** 2
                    _set(g, x, y, rune, 5 if edge and x < c else 4 if state else 3, 'moon')
        cells = [(x, y) for y in range(size) for x in range(size) if g.c[y][x] and g.c[y][x][2] == 'moon']
        for x, y in cells:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = g.c[y + j][x + i] if 0 <= x + i < size and 0 <= y + j < size else None
                if n and n[2] not in ('moon',):
                    g.c[y + j][x + i] = (stone, 0, 'mo')
    for k in range(3 if size == 34 else 2 if size == 26 else 0):
        r = (10.2 + 1.8 * k) if size == 34 else (9.0 + 1.6 * k)
        cx = c + r * .7071
        cy = c + r * .7071
        carve(g, cx - 3, cy + 1.5, cx + 2, cy - 3.5, (stone,), 0, 4 if state else 3)
    socket(g, size, sock, 'sockw', 'moonglow' if state == 2 else None)
    g.outline()
    im = g.render()
    if state == 2:
        glow(im, '#9ad0ff', .5, 2)
    elif state == 1:
        glow(im, '#4c96cc', .22, 1)
    return im


def frame_hunter(size, state):
    g = Glyph(size, size)
    c = (size - 1) / 2
    brass = ['brassdim', 'brass', 'goldhot'][state]
    leather = 'leatherdim' if state == 0 else 'leather'
    m = 1
    sock = 7.2 if size == 20 else 8.0 if size == 26 else 8.6
    if size == 20:
        poly(g, [(m, m), (size - m, m), (size - m, size - m), (m, size - m)], brass, None, 'b')
    elif size == 26:
        poly(g, [(m, m), (size - m, m), (size - m, size - m), (m, size - m)], leather, None, 'l')
        # brass corner clasps
        for cx, cy in ((m, m), (size - m, m), (m, size - m), (size - m, size - m)):
            sx, sy = (1 if cx == m else -1), (1 if cy == m else -1)
            poly(g, [(cx, cy), (cx + sx * 8, cy), (cx, cy + sy * 8)], brass, None, 'c%d%d' % (sx, sy))
        # stitches
        for k in range(9, size - 9, 2):
            for x, y in ((k, 2), (k, size - 3), (2, k), (size - 3, k)):
                _set(g, x, y, 'bone' if state else 'leatherdim', 2 if state == 0 else 3, 'stitch')
    else:
        # a gilded seal: an eight-pointed rosette of brass with a ring of rivets
        pts = []
        for i in range(16):
            r = (size / 2 - 1) if i % 2 == 0 else (size / 2 - 4.2)
            a = math.radians(i * 22.5 - 90 + 22.5 * 0)
            if i % 4 == 0:
                r = size / 2 - .8
            pts.append((c + .5 + math.cos(a) * r, c + .5 + math.sin(a) * r))
        poly(g, pts, brass, None, 'ros')
        ringp(g, c, c, sock, 13.0, leather, None, 'l')
        for i in range(8):
            a = math.radians(i * 45 - 90 + 22.5)
            disc(g, c + math.cos(a) * 11.2, c + math.sin(a) * 11.2, .8, brass, None, 'rv%d' % i)
        ringp(g, c, c, sock, sock + .9, brass, None, 'inner')
    socket(g, size, sock, 'sockh', 'goldhot' if state == 2 else None)
    if size == 20:
        for x, y in ((2, 2), (size - 3, 2), (2, size - 3), (size - 3, size - 3)):
            _set(g, x, y, brass, 5, 'rivet')
    g.outline()
    im = g.render()
    if state == 2:
        glow(im, '#ffcc40', .45, 2)
    elif state == 1:
        glow(im, '#e08d25', .2, 1)
    return im


FRAMES = {1: frame_vampire, 2: frame_werewolf, 3: frame_hunter}


def frames_sheet(pact):
    sheet = Image.new('RGBA', (102, 80))
    for size, v in zip(FRAME_SIZES, (0, 20, 46)):
        for state in range(3):
            sheet.alpha_composite(FRAMES[pact](size, state), (state * size, v))
    return sheet


# ------------------------------------------------------------------------------- web backgrounds

BG = 512
FILL = (8, 5, 16)


def noise(size, cell, seed, octaves=3):
    """Smooth value noise from upscaled random images, 0..1 floats in an 'L' image."""
    rnd = random.Random(seed)
    acc = None
    amp, total = 1.0, 0.0
    for o in range(octaves):
        n = max(2, size // max(1, cell >> o))
        small = Image.new('L', (n + 1, n + 1))
        small.putdata([rnd.randrange(256) for _ in range((n + 1) * (n + 1))])
        big = small.resize((size, size), Image.BICUBIC, box=(0, 0, n, n))
        if acc is None:
            acc = big
            total = amp
        else:
            acc = Image.blend(acc, big, amp / (total + amp))
            total += amp
        amp *= .5
    return acc


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def posterize(field, colors, cuts):
    """Map an 'L' field to a few flat tones: no per-pixel noise, only soft-edged blobs."""
    lut = []
    for v in range(256):
        k = sum(1 for c in cuts if v >= c)
        lut.append(k)
    data = [colors[lut[v]] for v in field.tobytes()]
    im = Image.new('RGB', field.size)
    im.putdata(data)
    return im


def vignette(im, inner=170, outer=256, color=FILL):
    """Fade to the screen fill colour toward the rim so the edge of the texture never shows."""
    px = im.load()
    c = (im.width - 1) / 2
    for y in range(im.height):
        for x in range(im.width):
            d = math.hypot(x - c, y - c)
            if d > inner:
                t = min(1, (d - inner) / (outer - inner))
                t = t * t * (3 - 2 * t)
                px[x, y] = lerp(px[x, y][:3], color, t)
    return im


def glow_dot(im, x, y, r, color, strength=.35):
    px = im.load()
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            d = math.hypot(i, j) / r
            if d < 1 and 0 <= x + i < im.width and 0 <= y + j < im.height:
                t = strength * (1 - d) ** 2
                px[x + i, y + j] = lerp(px[x + i, y + j][:3], color, t)


def rune_strokes(rnd, w=7, h=9):
    """A made-up rune: a stem and two or three angled strokes on a small grid."""
    strokes = [((w // 2, 0), (w // 2, h - 1))] if rnd.random() < .7 else [((0, 0), (0, h - 1))]
    for _ in range(rnd.randint(1, 3)):
        y0 = rnd.randrange(h)
        y1 = max(0, min(h - 1, y0 + rnd.choice((-3, -2, 2, 3))))
        x0 = rnd.choice((0, w // 2, w - 1))
        x1 = rnd.choice((0, w - 1, w // 2))
        if x0 == x1:
            x1 = w - 1 - x0
        strokes.append(((x0, y0), (x1, y1)))
    return strokes


def draw_rune(d, rnd, x, y, color, w=7, h=9, angle=0):
    ca, sa = math.cos(angle), math.sin(angle)
    for (x0, y0), (x1, y1) in rune_strokes(rnd, w, h):
        pts = []
        for px_, py_ in ((x0 - w / 2, y0 - h / 2), (x1 - w / 2, y1 - h / 2)):
            pts.append((x + px_ * ca - py_ * sa, y + px_ * sa + py_ * ca))
        d.line(pts, fill=color, width=1)


def circle(d, c, r, color, width=1):
    d.ellipse((c - r, c - r, c + r, c + r), outline=color, width=width)


SPOKES = [math.radians(-90 + s * 60) for s in range(6)]


def bg_vampire():
    rnd = random.Random(11)
    c = BG / 2
    base = posterize(noise(BG, 96, 1), [(15, 10, 14), (18, 12, 17), (21, 14, 20), (24, 16, 23)], (96, 132, 170))
    d = ImageDraw.Draw(base)
    # a circular paved floor: rings of flagstones with staggered radial joints
    mortar = (9, 6, 10)
    radii = [0, 46, 92, 140, 190, 242, 300, 360]
    for i, r in enumerate(radii[1:], 1):
        circle(d, c, r, mortar)
        n = 6 + i * 5
        off = rnd.random() * math.tau
        for k in range(n):
            a = off + k * math.tau / n
            r0, r1 = radii[i - 1] + 1, r - 1
            d.line([(c + math.cos(a) * r0, c + math.sin(a) * r0), (c + math.cos(a) * r1, c + math.sin(a) * r1)], fill=mortar)
    # stone edges catch a little light on their upper-left sides
    px = base.load()
    lit = (27, 19, 26)
    for y in range(1, BG):
        for x in range(1, BG):
            if px[x - 1, y - 1] == mortar and px[x, y] != mortar:
                px[x, y] = lerp(px[x, y], lit, .6)
    # cracks and wear
    for _ in range(40):
        x, y = rnd.randrange(BG), rnd.randrange(BG)
        a = rnd.random() * math.tau
        for _ in range(rnd.randint(6, 18)):
            nx, ny = x + math.cos(a) * 3, y + math.sin(a) * 3
            d.line([(x, y), (nx, ny)], fill=mortar)
            x, y, a = nx, ny, a + rnd.uniform(-.7, .7)
    # the ritual circle, painted in old blood
    blood, dark, wet = (62, 10, 20), (40, 7, 14), (86, 16, 28)
    for r, col, w in ((238, dark, 3), (238, blood, 1), (226, blood, 1), (156, dark, 2), (156, blood, 1),
                      (148, dark, 1), (48, blood, 1), (40, dark, 1)):
        circle(d, c, r, col, w)
    for k in range(64):
        a = k * math.tau / 64 + .02
        draw_rune(d, rnd, c + math.cos(a) * 232, c + math.sin(a) * 232, blood, 6, 7, a + math.pi / 2)
    for k in range(36):
        a = k * math.tau / 36 + .05
        draw_rune(d, rnd, c + math.cos(a) * 152, c + math.sin(a) * 152, dark, 4, 5, a + math.pi / 2)
    # the hexagram joins the six spokes
    for tri in ((0, 2, 4), (1, 3, 5)):
        pts = [(c + math.cos(SPOKES[s]) * 226, c + math.sin(SPOKES[s]) * 226) for s in tri]
        d.line(pts + [pts[0]], fill=blood, width=1)
    # sigils between spokes
    for s in range(6):
        a = SPOKES[s] + math.pi / 6
        x, y = c + math.cos(a) * 196, c + math.sin(a) * 196
        circle_at = lambda r: d.ellipse((x - r, y - r, x + r, y + r), outline=dark)
        circle_at(11)
        draw_rune(d, rnd, x, y, blood, 9, 11, a + math.pi / 2)
    # drips run down from the rings; pools and splatter where it gathered
    for _ in range(70):
        a = rnd.random() * math.tau
        r = rnd.choice((238, 226, 156, 148, 48))
        x, y = int(c + math.cos(a) * r), int(c + math.sin(a) * r)
        ln = rnd.randint(4, 22)
        d.line([(x, y), (x, y + ln)], fill=dark)
        d.point((x, y + ln + 1), fill=blood)
        if rnd.random() < .4:
            d.ellipse((x - 1, y + ln, x + 1, y + ln + 2), fill=dark)
    for _ in range(26):
        a, r = rnd.random() * math.tau, rnd.uniform(60, 250)
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        s = rnd.uniform(2, 6)
        d.ellipse((x - s, y - s * .7, x + s, y + s * .7), fill=dark)
        for _ in range(5):
            b = rnd.random() * math.tau
            q = s + rnd.uniform(2, 7)
            d.point((x + math.cos(b) * q, y + math.sin(b) * q), fill=dark)
    # candles between the spokes, their light pooled on the stone
    for s in range(6):
        a = SPOKES[s] + math.pi / 6
        x, y = int(c + math.cos(a) * 168), int(c + math.sin(a) * 168)
        glow_dot(base, x, y - 4, 22, (120, 40, 30), .3)
        d.rectangle((x - 2, y - 3, x + 1, y + 5), fill=(70, 60, 54))
        d.line([(x - 2, y - 3), (x - 2, y + 5)], fill=(96, 84, 74))
        d.line([(x + 1, y - 3), (x + 1, y + 5)], fill=(44, 36, 34))
        d.point((x - 1, y - 4), fill=(30, 20, 20))
        d.point((x - 1, y - 6), fill=(255, 190, 110))
        d.point((x - 1, y - 5), fill=(230, 120, 50))
        d.point((x, y - 5), fill=(160, 60, 30))
        d.line([(x - 2, y + 4), (x - 4, y + 6)], fill=(56, 48, 44))
    glow_dot(base, int(c), int(c), 70, (60, 8, 16), .35)
    return vignette(base, 205, 256)


def bg_werewolf():
    rnd = random.Random(23)
    c = BG / 2
    base = posterize(noise(BG, 80, 2), [(14, 12, 11), (17, 14, 12), (20, 17, 14), (17, 19, 14)], (90, 130, 176))
    d = ImageDraw.Draw(base)
    # moonlight pooled at the centre of the circle
    glow_dot(base, int(c), int(c), 200, (40, 52, 78), .55)
    # grass tufts and pebbles
    for _ in range(420):
        x, y = rnd.randrange(BG), rnd.randrange(BG)
        if rnd.random() < .7:
            col = rnd.choice(((22, 28, 18), (26, 32, 20), (18, 23, 15)))
            d.line([(x, y), (x - 1, y - 2)], fill=col)
            d.line([(x + 1, y), (x + 2, y - 3)], fill=col)
        else:
            d.point((x, y), fill=(30, 28, 26))
            d.point((x + 1, y + 1), fill=(10, 9, 8))
    # a trodden ring and carved runes in the earth
    for r, col in ((160, (11, 10, 9)), (164, (24, 22, 20)), (100, (11, 10, 9))):
        circle(d, c, r, col)
    for k in range(40):
        a = k * math.tau / 40
        draw_rune(d, rnd, c + math.cos(a) * 172, c + math.sin(a) * 172, (34, 44, 60), 5, 7, a + math.pi / 2)
    # the moon itself, faint, at the heart of the circle
    for r, col in ((62, (30, 36, 52)), (58, (26, 31, 46))):
        d.ellipse((c - r, c - r, c + r, c + r), fill=col)
    for cx, cy, r in ((-20, -16, 12), (18, 8, 9), (-6, 24, 7), (24, -24, 5), (-30, 14, 4)):
        d.ellipse((c + cx - r, c + cy - r, c + cx + r, c + cy + r), fill=(22, 27, 40))
        d.arc((c + cx - r, c + cy - r, c + cx + r, c + cy + r), 200, 20, fill=(34, 40, 58))
    d.arc((c - 58, c - 58, c + 58, c + 58), 150, 300, fill=(40, 48, 68))
    # standing stones between the spokes, seen from above
    for k in range(12):
        a = SPOKES[0] + math.pi / 12 + k * math.tau / 12
        x, y = c + math.cos(a) * 226, c + math.sin(a) * 226
        w, h = 13, 8
        pts = []
        for j in range(10):
            b = j * math.tau / 10
            rr = 1 + rnd.uniform(-.12, .1)
            px_, py_ = math.cos(b) * w * rr, math.sin(b) * h * rr
            pts.append((x + px_ * math.cos(a) - py_ * math.sin(a), y + px_ * math.sin(a) + py_ * math.cos(a)))
        shadow = [(p[0] + 4, p[1] + 5) for p in pts]
        d.polygon(shadow, fill=(8, 7, 7))
        d.polygon(pts, fill=(36, 40, 46))
        inner = [(x + (p[0] - x) * .72 - 1, y + (p[1] - y) * .72 - 1) for p in pts]
        d.polygon(inner, fill=(44, 49, 56))
        d.line(pts + [pts[0]], fill=(18, 20, 24))
        draw_rune(d, rnd, x, y, (70, 96, 128), 4, 6, a + math.pi / 2)
    # claw marks raked into the ground
    for _ in range(9):
        a, r = rnd.random() * math.tau, rnd.uniform(70, 250)
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        b = rnd.random() * math.tau
        for k in range(3):
            ox, oy = math.cos(b + math.pi / 2) * k * 5, math.sin(b + math.pi / 2) * k * 5
            ln = rnd.randint(14, 22)
            x0, y0 = x + ox, y + oy
            x1, y1 = x0 + math.cos(b) * ln, y0 + math.sin(b) * ln
            d.line([(x0, y0), (x1, y1)], fill=(6, 5, 5), width=2)
            d.line([(x0 + 1, y0 + 2), (x1 + 1, y1 + 2)], fill=(30, 26, 22))
    return vignette(base, 210, 256)


def bg_hunter():
    rnd = random.Random(37)
    c = BG / 2
    base = Image.new('RGB', (BG, BG), (12, 9, 7))
    page = posterize(noise(BG, 72, 3), [(29, 22, 16), (32, 25, 18), (35, 27, 19), (30, 23, 17)], (80, 128, 182))
    mask = Image.new('L', (BG, BG))
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((34, 40, 254, 472), 6, fill=255)
    md.rounded_rectangle((258, 40, 478, 472), 6, fill=255)
    base.paste(page, (0, 0), mask)
    d = ImageDraw.Draw(base)
    # stacked page edges and the shadowed gutter
    for k in range(1, 5):
        col = (28 - k * 3, 22 - k * 2, 16 - k * 2)
        d.line([(34 - k * 2, 46 + k), (34 - k * 2, 470 + k)], fill=col)
        d.line([(478 + k * 2, 46 + k), (478 + k * 2, 470 + k)], fill=col)
        d.line([(36, 472 + k * 2), (254, 472 + k * 2)], fill=col)
        d.line([(258, 472 + k * 2), (476, 472 + k * 2)], fill=col)
    px = base.load()
    for y in range(40, 473):
        for x in range(226, 287):
            if px[x, y] != (12, 9, 7):
                t = max(0, 1 - abs(x - 256) / 30) ** 1.5
                px[x, y] = lerp(px[x, y], (14, 10, 8), t * .85)
    ink, red, faint = (19, 14, 10), (46, 19, 14), (25, 19, 13)
    # left page: an astrolabe of six spokes
    cx, cy = 144, 190
    for r in (70, 64, 40, 14):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ink)
    for k in range(48):
        a = k * math.tau / 48
        r0 = 64 if k % 4 else 58
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * 70, cy + math.sin(a) * 70)], fill=ink)
    for s in range(6):
        a = SPOKES[s]
        d.line([(cx + math.cos(a) * 14, cy + math.sin(a) * 14), (cx + math.cos(a) * 64, cy + math.sin(a) * 64)], fill=red)
    pts = [(cx + math.cos(SPOKES[s]) * 40, cy + math.sin(SPOKES[s]) * 40) for s in (0, 2, 4)]
    d.line(pts + [pts[0]], fill=ink)
    # right page: a constellation and a wolf's moon phases
    stars = [(330, 110), (352, 96), (384, 104), (402, 130), (380, 150), (420, 160), (440, 140)]
    d.line(stars, fill=faint)
    for x, y in stars:
        d.point((x, y), fill=(70, 56, 36))
        d.point((x - 1, y), fill=ink)
        d.point((x + 1, y), fill=ink)
        d.point((x, y - 1), fill=ink)
        d.point((x, y + 1), fill=ink)
    for k in range(5):
        x = 312 + k * 34
        d.ellipse((x - 9, 370, x + 9, 388), outline=ink)
        sh = k * 4.5 - 9
        d.chord((x - 9 + sh, 370, x + 9 + sh, 388), 90, 270, fill=ink) if k != 2 else None
    # lines of faded writing and marginalia
    for (x0, x1, y0, y1) in ((52, 236, 286, 452), (276, 462, 190, 350), (276, 462, 404, 456), (52, 236, 58, 104)):
        for y in range(y0, y1, 9):
            x = x0 + rnd.randint(0, 6)
            while x < x1 - 8:
                w = rnd.randint(4, 22)
                if x + w > x1:
                    break
                col = ink if rnd.random() < .85 else red
                d.line([(x, y), (x + w, y)], fill=col)
                if rnd.random() < .3:
                    d.point((x + rnd.randrange(w), y - 1), fill=col)
                x += w + rnd.randint(3, 6)
    # a red initial and a few marginal sketches
    d.rectangle((52, 286, 66, 302), outline=red)
    draw_rune(d, rnd, 59, 294, red, 7, 9)
    for x, y in ((48, 140), (470, 280), (240, 430)):
        draw_rune(d, rnd, x, y, faint, 5, 7)
    # ink stains
    for x, y, r in ((214, 132, 9), (318, 452, 12), (420, 236, 6), (96, 420, 7)):
        d.ellipse((x - r, y - r * .8, x + r, y + r * .8), fill=(20, 14, 10))
        for _ in range(8):
            b = rnd.random() * math.tau
            q = r + rnd.uniform(2, 9)
            s = rnd.choice((0, 1))
            d.ellipse((x + math.cos(b) * q - s, y + math.sin(b) * q - s, x + math.cos(b) * q + s, y + math.sin(b) * q + s), fill=(22, 16, 11))
    # a ribbon bookmark down the gutter
    d.line([(258, 40), (258, 500)], fill=(60, 16, 18))
    d.line([(259, 40), (259, 500)], fill=(44, 12, 14))
    d.polygon([(257, 500), (260, 500), (258, 496)], fill=(12, 9, 7))
    return vignette(base, 190, 262)


BACKGROUNDS = {1: bg_vampire, 2: bg_werewolf, 3: bg_hunter}


# ------------------------------------------------------------------------------ web layout (mock)

def web_layout():
    """Recompute Web.java's node graph: (kind, x, y, stats, spoke) per node, and the edges."""
    THEME = [['HEALTH', 'REGEN', 'HEALTH', 'TOUGHNESS'], ['DAMAGE', 'ATTACK_SPEED', 'DAMAGE', 'CRIT_DAMAGE'],
             ['RANGED', 'CRIT_CHANCE', 'RANGED', 'CRIT_DAMAGE'], ['ART_POWER', 'ENERGY_CAP', 'ART_POWER', 'COOLDOWN'],
             ['ARMOR', 'TOUGHNESS', 'ARMOR', 'KNOCKBACK'], ['SPEED', 'LIFESTEAL', 'ENERGY_REGEN', 'CRIT_CHANCE']]
    nodes, edges = [('ORIGIN', 0.0, 0.0, None, -1)], []
    path = [[0] * 12 for _ in range(6)]
    for s in range(6):
        ang = math.radians(-90 + s * 60)
        prev = 0
        for r in range(1, 12):
            x, y = math.cos(ang) * r * 34, math.sin(ang) * r * 34
            if r == 11:
                nodes.append(('KEYSTONE', x, y, None, s))
            elif r in (4, 8):
                nodes.append(('NOTABLE', x, y, THEME[s][0], s))
            else:
                nodes.append(('MINOR', x, y, THEME[s][r % 4], s))
            nid = len(nodes) - 1
            edges.append((prev, nid))
            path[s][r] = nid
            prev = nid
        fork = 2
        for f in (2, 5, 7):
            side = -1 if f == 5 else 1
            last = path[s][f]
            for k in range(1, 4):
                a = ang + side * math.radians(17 + 4 * k)
                rr = (f + k * .7) * 34
                x, y = math.cos(a) * rr, math.sin(a) * rr
                if k == 3:
                    nodes.append(('NOTABLE', x, y, THEME[s][(fork + 1) % 4], s))
                else:
                    nodes.append(('MINOR', x, y, THEME[s][(f + k) % 4], s))
                nid = len(nodes) - 1
                edges.append((last, nid))
                last = nid
            fork += 1
    for s in range(6):
        n = (s + 1) % 6
        for r in (3, 6, 9):
            a0, a1 = math.radians(-90 + s * 60), math.radians(-90 + (s + 1) * 60)
            last = path[s][r]
            for k in (1, 2):
                a = a0 + (a1 - a0) * k / 3
                stat = THEME[s][r % 4] if k == 1 else THEME[n][r % 4]
                nodes.append(('MINOR', math.cos(a) * r * 34, math.sin(a) * r * 34, stat, s if k == 1 else n))
                nid = len(nodes) - 1
                edges.append((last, nid))
                last = nid
            edges.append((last, path[n][r]))
    return nodes, edges, path


def icons_sheet():
    sheet = Image.new('RGBA', (256, 48))
    for i, name in enumerate(STATS):
        g = stat_glyph(name)
        sheet.alpha_composite(g.render(), (i * 16, 0))
        sheet.alpha_composite(gild(g), (i * 16, 32))
    for i in range(6):
        sheet.alpha_composite(keystone_glyph(i).render(), (i * 16, 16))
    sheet.alpha_composite(origin_glyph().render(), (6 * 16, 16))
    return sheet


def blend_rect(im, box, argb):
    a = (argb >> 24 & 255) / 255
    col = ((argb >> 16) & 255, (argb >> 8) & 255, argb & 255)
    px = im.load()
    x0, y0, x1, y1 = box
    for y in range(max(0, y0), min(im.height, y1)):
        for x in range(max(0, x0), min(im.width, x1)):
            px[x, y] = lerp(px[x, y][:3], col, a) + (255,)


def web_mock(pact, w=760, h=560, taken=None, zoom=1.0, icons=None, frames=None, bg=None):
    """Draw the Blood Web the way WebScreen does, for review."""
    nodes, edges, path = web_layout()
    icons = icons or icons_sheet()
    frames = frames or frames_sheet(pact)
    bg = bg or BACKGROUNDS[pact]()
    im = Image.new('RGBA', (w, h), FILL + (255,))
    size = int(512 * max(.8, zoom))
    b = bg.convert('RGBA').resize((size, size), Image.NEAREST)
    im.alpha_composite(b, (int(w / 2 - size / 2), int(h / 2 + 10 - size / 2)))
    if taken is None:
        taken = {0}
        for s, upto in ((0, 6), (1, 11), (3, 4), (5, 2)):
            taken |= {path[s][r] for r in range(1, upto + 1)}
        taken |= {n for n in range(len(nodes)) if n in (path[0][2] + 1,)}
        for a, b2 in edges:
            if a == path[1][3] and nodes[b2][0] == 'MINOR' and b2 > 66:
                taken.add(b2)
    links = {i: set() for i in range(len(nodes))}
    for a, b2 in edges:
        links[a].add(b2)
        links[b2].add(a)
    is_open = lambda n: n not in taken and any(m in taken for m in links[n])
    sx = lambda n: int(round(w / 2 + nodes[n][1] * zoom))
    sy = lambda n: int(round(h / 2 + 10 + nodes[n][2] * zoom))
    lit = {1: 0xffd0142c, 2: 0xff9ad0ff, 3: 0xffe3ad66}[pact]
    d = ImageDraw.Draw(im)
    argb = lambda v: ((v >> 16) & 255, (v >> 8) & 255, v & 255, 255)
    for a, b2 in edges:
        both = a in taken and b2 in taken
        near = a in taken or b2 in taken
        col = lit if both else 0xff7a4a56 if near else 0xff35263a
        x0, y0, x1, y1 = sx(a), sy(a), sx(b2), sy(b2)
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(steps + 1):
            u, v = x0 + (x1 - x0) * i // max(1, steps), y0 + (y1 - y0) * i // max(1, steps)
            if 0 <= u < w and 0 <= v < h:
                im.putpixel((u, v), argb(col))
                if both and 0 <= v + 1 < h:
                    blend_rect(im, (u, v + 1, u + 1, v + 2), (lit & 0x00ffffff) | 0x80000000)
    stat_index = {n: i for i, n in enumerate(STATS)}
    for n, (kind, x, y, stat, spoke) in enumerate(nodes):
        X, Y = sx(n), sy(n)
        fs = 34 if kind in ('KEYSTONE', 'ORIGIN') else 26 if kind == 'NOTABLE' else 20
        fv = {20: 0, 26: 20, 34: 46}[fs]
        state = 2 if n in taken else 1 if is_open(n) else 0
        im.alpha_composite(frames.crop((state * fs, fv, state * fs + fs, fv + fs)), (X - fs // 2, Y - fs // 2))
        if kind == 'KEYSTONE':
            iu, iv = spoke * 16, 16
        elif kind == 'ORIGIN':
            iu, iv = 96, 16
        else:
            iu, iv = stat_index[stat] * 16, 32 if kind == 'NOTABLE' else 0
        im.alpha_composite(icons.crop((iu, iv, iu + 16, iv + 16)), (X - 8, Y - 8))
        if state == 0:
            blend_rect(im, (X - 8, Y - 8, X + 8, Y + 8), 0x90100a18)
    return im


# ------------------------------------------------------------------------------------------ arts

LINE_KEYS = list(LINES)   # Bloodline.LINES order: palette.LINES is the single source (bjorn, index 12, is the 5th werewolf line)
# pact of every line (1 vampire, 2 werewolf, 3 hunter), the same table as Bloodline.BY_PACT; never line // 4
LINE_PACT = {k: (1 if i < 4 else 2 if i < 8 else 3) for i, k in enumerate(LINE_KEYS[:12])}
LINE_PACT.update({k: 2 for k in LINE_KEYS[12:13]})
assert LINE_KEYS[12] == 'bjorn'
PACT_HUE = {1: '#ff6578', 2: '#72dafa', 3: '#ffbe5b'}
KIND_HUE = {'ATTACK': '#e0354f', 'FORM': '#a76bff', 'BUFF': '#58e0a0', 'CONTROL': '#5fc6ff',
            'SUMMON': '#ffb35a', 'TRAP': '#d9a441'}


def parse_arts():
    """Arts.ALL in order: the pact arts declared with a(...), then every Spellcraft s(...)."""
    arts = []
    src = (JAVA / 'Arts.java').read_text(encoding='utf8')
    for m in re.finditer(r'^\s*a\((\d), "(\w+)", "([^"]+)", Kind\.(\w+),', src, re.M):
        arts.append(dict(pact=int(m.group(1)), id=m.group(2), name=m.group(3), kind=m.group(4), line=-1, shape=None))
    spell = (JAVA / 'Spellcraft.java').read_text(encoding='utf8')
    line = None
    for m in re.finditer(r'L = (\d+);|int L = (\d+)|^\s*s\(L, "(\w+)", "([^"]+)", (?:T\.n\()?"([^"]+)"\)?, Shape\.(\w+), ([\d.]+)f?,', spell, re.M):
        if m.group(1) or m.group(2):
            line = int(m.group(1) or m.group(2))
            continue
        shape, dmg = m.group(6), float(m.group(7))
        kind = {'SUMMON': 'SUMMON', 'TRAP': 'TRAP', 'ZONE': 'TRAP', 'FORM': 'FORM', 'SELF': 'BUFF'}.get(
            shape, ('ATTACK' if dmg > 0 else 'CONTROL') if shape == 'TARGET' else 'ATTACK')
        arts.append(dict(pact=LINE_PACT[LINE_KEYS[line]], id=m.group(3), name=m.group(4), kind=kind, line=line, shape=shape,
                         archetype=m.group(5)))
    assert len(arts) == 36 + 12 * len(LINE_KEYS), len(arts)
    assert sum(1 for a in arts if a['line'] < 0) == 36
    return arts


def plate(hue, kind):
    """The art icon's backing: a dark rounded tile rimmed in the bloodline's colour, lit from the
    top left, with a small corner notch in the colour of the art's kind."""
    ramp = tone_ramp(hue)
    tint = lambda k, f: lerp((9, 6, 13), rgb(ramp[k])[:3], f)
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            if x in (0, 15) and y in (0, 15):
                continue
            if x in (0, 15) or y in (0, 15):
                col = rgb(ramp[2])[:3] if (x == 0 or y == 0) else rgb(ramp[1])[:3]
            elif x in (1, 14) or y in (1, 14):
                col = tint(0, .55) if (x == 1 or y == 1) and x < 14 and y < 14 else tint(0, .3)
            else:
                u = (x + y) / 28
                col = tint(1, .26) if u < .3 else tint(1, .19) if u < .55 else tint(0, .3) if u < .8 else tint(0, .2)
            im.putpixel((x, y), col + (255,))
    k = rgb(KIND_HUE[kind])[:3]
    kd = lerp(k, (0, 0, 0), .4)
    for x, y, c in ((15, 12, k), (14, 13, k), (13, 14, k), (12, 15, k), (15, 13, kd), (14, 14, kd), (13, 15, kd),
                    (15, 14, kd), (14, 15, kd)):
        im.putpixel((x, y), c + (255,))
    return im


# motif helpers: every one draws into a Glyph with material names or letters

def drop(g, cx, cy, r, mat, tag=None, hi=True):
    disc(g, cx, cy, r, mat, None, tag or mat)
    poly(g, [(cx + .5, cy - r * 2.3 + .5), (cx - r + .5 + .3, cy + .4), (cx + r + .5 - .3, cy + .4)], mat, None, tag or mat)
    if hi:
        _set(g, cx - r * .5, cy - r * .1, R_OF(mat), 5, (tag or mat) + 'h')
    return g


def orb(g, cx, cy, r, mat, tag=None):
    disc(g, cx, cy, r, mat, None, tag or mat)
    _set(g, cx - r * .45, cy - r * .45, R_OF(mat), 5, (tag or mat) + 'h')
    return g


def star(g, cx, cy, ro, ri, n, mat, rot=-90, tag=None):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + .5 + math.cos(a) * r, cy + .5 + math.sin(a) * r))
    return poly(g, pts, mat, None, tag or mat)


def crescent(g, cx, cy, r, ox, oy, r2, mat, tag=None, tone=None):
    for y in range(g.h):
        for x in range(g.w):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r and (x - cx - ox) ** 2 + (y - cy - oy) ** 2 > r2 * r2:
                _set(g, x, y, mat, tone, tag or mat)
    return g


def cloud(g, x, y, w, mat, tag=None):
    """A puffy cloud spanning x..x+w with its flat base on row y."""
    k = w / 10
    for cx, cy, r in ((x + 2.2 * k, y - 1.6 * k, 2.3 * k), (x + 5 * k, y - 3 * k, 3.2 * k), (x + 7.8 * k, y - 1.8 * k, 2.4 * k)):
        disc(g, cx, cy, r, mat, None, tag or mat)
    for xx in range(int(x + 1), int(x + w)):
        for yy in range(int(y - 2 * k), int(y + 1)):
            _set(g, xx, yy, mat, None, tag or mat)
    return g


def zigzag(g, pts, mat, tone=None, tag=None, w=1):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        line(g, x0, y0, x1, y1, mat, tone, tag or mat)
        if w > 1:
            line(g, x0 + 1, y0, x1 + 1, y1, mat, tone, tag or mat)
    return g


def slashes(g, mat, n=3, x0=3, y0=2, length=11, gap=3, curve=1.0, tag=None, w=2):
    """Claw marks: n parallel arcs from upper right to lower left, thick in the middle."""
    for k in range(n):
        for i in range(length + 1):
            t = i / length
            x = x0 + gap * k + (1 - t) * 8 + math.sin(t * math.pi) * curve
            y = y0 + t * length
            width = w if .2 < t < .8 else 1
            for j in range(width):
                _set(g, x + j, y, mat, None, (tag or mat) + str(k))
    return g


def dagger(g, hx, hy, tx, ty, bl='S', hilt='G', grip='L'):
    """A short blade from hilt to tip with a crossguard and a pommel."""
    blade(g, hx, hy, tx, ty, bl)
    dx, dy = tx - hx, ty - hy
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    px_, py_ = -uy, ux
    line(g, hx - px_ * 2, hy - py_ * 2, hx + px_ * 2, hy + py_ * 2, hilt, None, hilt + 'g')
    line(g, hx - ux * 1.2, hy - uy * 1.2, hx - ux * 2.6, hy - uy * 2.6, grip, None, grip + 'p')
    _set(g, hx - ux * 3.6, hy - uy * 3.6, hilt, 4, hilt + 'o')
    return g


def chainlinks(g, pts, mat, tag=None):
    """Alternate open and edge-on links along a path."""
    for i, (x, y) in enumerate(pts):
        if i % 2 == 0:
            ringp(g, x, y, .6, 1.6, mat, None, (tag or mat) + str(i))
        else:
            _set(g, x, y, mat, None, (tag or mat) + str(i))
            _set(g, x + .9, y, mat, None, (tag or mat) + str(i))
    return g


def spiral(g, cx, cy, turns, r1, mat, tag=None, w=1, a0=0):
    n = int(turns * 60)
    for i in range(n):
        t = i / n
        a = a0 + t * turns * math.tau
        r = r1 * t
        _set(g, cx + math.cos(a) * r, cy + math.sin(a) * r, mat, None, tag or mat)
        if w > 1:
            _set(g, cx + math.cos(a) * (r + .8), cy + math.sin(a) * (r + .8), mat, None, tag or mat)
    return g


# creature and object grids ('P' is the motif's primary material, set per icon)
SKULL = mirror("""
........
........
....BBBB
...BBBBB
..BBBBBB
..BBBBBB
..BDDDBB
..BDDDBB
..BBDBBB
...BBBBD
....BBBB
....BDBB
.....BBB
........
........
........""")
BAT = mirror("""
........
........
........
D.......
DD......
DDD...D.
DDDD..DD
DDDDDDDD
DDDDDDDD
.DDDDDDD
.D.DDDDD
....D.DD
......DD
........
........
........""")
WOLF = """
................
....P..P........
...PP.PP........
...PJPPP........
..PPJPPPP.......
..PPPPPPPP......
.PPPPPPePPP.....
.PPPPPPPPPPPPP..
.PPPPPPPPPPPPPD.
.PPPPPPJJJJJJJ..
.PPPPPJJJDDD....
.PPPPPJJJJ......
.PPPPPJJ........
..PPPPJ.........
..PP.PP.........
................"""
WOLF_FRONT = mirror("""
........
.P......
.PP.....
.PJP....
.PJPP...
..PPPPPP
.PPPPPPP
.PPPePPP
.PPPPPPP
..PPPJJJ
...PPJJJ
....PJJD
.....JBJ
......JJ
........
........""")
HOWL = """
................
............D...
...........PPJ..
..........PPPJ..
..P......PPPJ...
..PP....PPPJJ...
..PPP.PPPPJ.....
...PPPPePPJ.....
...PPPPPPJJ.....
..PPPPPPPJ......
..PPPPPPPJ......
.PPPPPPPPJ......
.PPPPPPPPP......
.PPPPPPPPP......
..PPPPPPPP......
................"""
SMALLWOLF = """
P........P
PP......PP
PJPPPPPPJP
PPPPPPPPPP
PPePPPPePP
.PPPPPPPP.
..PPJJPP..
...JJJJ...
....DD...."""
LORD = mirror("""
........
....DDDD
...DDDDD
...DDDDJ
..RDDJJJ
.RRDJJJJ
.RRDJeJJ
.RRRJJJJ
.RRRJJJJ
.RRRRJJB
..RRRRJJ
..RRRRRJ
.KKRRRRR
KKKKKKKR
KKKKKKKK
........""")
HELM = mirror("""
........
........
.....PPP
....PPPP
...PPPPP
...PPPPP
..PPPPPP
..PDDDDD
..PPPPPP
..PPPDPP
..PPPPDP
..PPPDPP
..PPPPPP
...PPPPP
........
........""")


ART_DRAW = {}


def art(*ids):
    def reg(f):
        for i in ids:
            ART_DRAW[i] = f
        return f
    return reg


def grid(g, text, key=None, dx=0, dy=0, flip=False):
    g.add(text, key, dx, dy, flip)
    return g


# ----- vampire pact arts
@art('hemorrhage_lance')
def _(g, P):
    for i in range(9):
        x, y = 2 + i, 13 - i
        _set(g, x, y, 'red', 3, 'sh')
        _set(g, x + 1, y, 'red', 2, 'sh')
        _set(g, x, y - 1, 'red', 5 if i > 1 else 4, 'sh')
    poly(g, [(15.4, .6), (9, 2.6), (13.4, 7)], 'red', None, 'hd')
    _set(g, 13, 2, 'red', 5, 'hh')
    for x, y in ((1, 14), (0, 15), (2, 15)):
        _set(g, x, y, 'red', 2, 'tl')
    drop(g, 4, 6.5, 1.4, 'red', 'd1')
    drop(g, 11, 13, 1.2, 'red', 'd2')


@art('crimson_nova')
def _(g, P):
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        x, y = 7.5 + math.cos(a) * 5.6, 7.5 + math.sin(a) * 5.6
        disc(g, x, y, 1.3, 'red', None, 'n%d' % k)
        line(g, 7.5 + math.cos(a) * 3, 7.5 + math.sin(a) * 3, x, y, 'red', 2, 'n%d' % k)
    orb(g, 7.5, 7.5, 2.6, 'red', 'core')
    _set(g, 7, 7, 'white', 5, '*')


@art('bat_form')
def _(g, P):
    grid(g, BAT, {'D': 'gloom'}, 0, 1)
    _set(g, 6, 9, 'red', 5, 'e')
    _set(g, 9, 9, 'red', 5, 'e')


@art('mist_form')
def _(g, P):
    for k, (y, x0, x1, sgn) in enumerate(((4, 2, 12, 1), (8, 4, 14, -1), (12, 1, 11, 1))):
        for x in range(x0, x1 + 1):
            yy = y + math.sin((x - x0) / 2.2) * .8 * sgn
            _set(g, x, yy, 'smoke', None, 'w%d' % k)
            _set(g, x, yy + 1, 'smoke', None, 'w%d' % k)
        cx = x1 if sgn > 0 else x0
        ringp(g, cx, y - .5 if sgn > 0 else y + 1.5, .6, 1.7, 'smoke', None, 'w%d' % k)
    _set(g, 6, 8, 'red', 5, 'e')
    _set(g, 9, 8, 'red', 5, 'e')


@art('sanguine_shield')
def _(g, P):
    poly(g, [(1.5, 2), (14.5, 2), (14.5, 8), (8, 15), (1.5, 8)], 'blackiron', None, 'rim')
    poly(g, [(3, 3.5), (13, 3.5), (13, 8), (8, 13.2), (3, 8)], 'red', None, 'f')
    drop(g, 7.5, 9, 2.2, 'bone', 'dr')


@art('blood_puppet')
def _(g, P):
    line(g, 2, 2, 13, 2, 'W', None, 'bar')
    line(g, 7, 0, 7, 4, 'W', None, 'bar2')
    for x in (3, 12):
        line(g, x, 3, x, 7, 'red', 4, 's%d' % x)
    line(g, 7, 5, 7, 6, 'red', 4, 's7')
    disc(g, 7.5, 8, 1.6, 'bone', None, 'hd')
    poly(g, [(5.5, 10), (10.5, 10), (9.5, 14), (6.5, 14)], 'red', None, 'body')
    line(g, 4, 8, 6, 10, 'bone', None, 'arm')
    line(g, 11, 8, 9, 10, 'bone', None, 'arm2')
    line(g, 6, 14, 6, 15, 'bone', None, 'l')
    line(g, 9, 14, 9, 15, 'bone', None, 'l2')


@art('exsanguinate')
def _(g, P):
    grid(g, """
................
.UUUUUUUUUUUUUU.
.UBBBUUUUUUBBBU.
..BBB......BBB..
...BB......BB...
...B........B...
................""", {'U': 'oxblood'})
    for y in range(5, 11):
        _set(g, 7, y, 'red', 4 if y % 2 else 3, 'st')
        _set(g, 8, y, 'red', 3, 'st')
    grid(g, """
................
................
................
................
................
................
................
................
................
................
.....RR.RR......
....RrRRRRR.....
....RRRRRRR.....
.....RRRRR......
......RRR.......
.......R........""")


@art('night_veil')
def _(g, P):
    crescent(g, 6, 5.5, 4.6, 2.4, -1.4, 3.8, 'lilac', 'moon')
    for x in range(1, 15):
        y = 11 - math.sin((x - 1) / 13 * math.pi) * 2.6
        _set(g, x, y, 'white', None, 'lid')
        _set(g, x, y + 1, 'red', 2, 'lid2')
    for k, x in enumerate((3, 6, 9, 12)):
        y = 11 - math.sin((x - 1) / 13 * math.pi) * 2.6 + 2
        line(g, x, y, x - 1 + k * .7, y + 2, 'night', 4, 'lash%d' % k)


@art('blood_rain')
def _(g, P):
    cloud(g, 2, 7, 12, 'smoke', 'c')
    for k, (x, y) in enumerate(((4, 11.5), (8, 13.5), (12, 11.5), (6, 15.5))):
        drop(g, x, y, 1.15, 'red', 'r%d' % k, False)


@art('gaze_of_command')
def _(g, P):
    for k in range(8):
        a = math.radians(k * 45)
        line(g, 7.5 + math.cos(a) * 6, 7.5 + math.sin(a) * 6, 7.5 + math.cos(a) * 7.5, 7.5 + math.sin(a) * 7.5, 'red', 3, 'ray%d' % k)
    for y in range(16):
        for x in range(16):
            if (x - 7.5) ** 2 + (y - 13) ** 2 <= 8.2 ** 2 and (x - 7.5) ** 2 + (y - 2) ** 2 <= 8.2 ** 2:
                _set(g, x, y, 'white', None, 'w')
    disc(g, 7.5, 7.5, 2.6, 'red', None, 'iris')
    ringp(g, 7.5, 7.5, 1.0, 1.8, 'red', 1, 'sp')
    _set(g, 6, 6, 'white', 5, '*')


@art('thrall_call')
def _(g, P):
    for k, (cx, top, s) in enumerate(((3.5, 5, .85), (12, 5, .85), (7.5, 3, 1.0))):
        poly(g, [(cx + .5, top), (cx + .5 - 3.4 * s, top + 5.5 * s), (cx + .5 - 3.6 * s, 16), (cx + .5 + 3.6 * s, 16),
                 (cx + .5 + 3.4 * s, top + 5.5 * s)], 'sable', None, 'h%d' % k)
        disc(g, cx, top + 4.4 * s, 1.7 * s, 'dark', 1, 'f%d' % k)
        _set(g, cx - .8, top + 4.2 * s, 'red', 5, 'e')
        _set(g, cx + .8, top + 4.2 * s, 'red', 5, 'e')
    for k, (cx, top, s) in enumerate(((7.5, 3, 1.0),)):
        g2 = Glyph()
        poly(g2, [(cx + .5, top), (cx + .5 - 3.4 * s, top + 5.5 * s), (cx + .5 - 3.6 * s, 16), (cx + .5 + 3.6 * s, 16),
                  (cx + .5 + 3.4 * s, top + 5.5 * s)], 'gloom', None, 'front')
        disc(g2, cx, top + 4.4 * s, 1.8, 'dark', 1, 'f')
        _set(g2, cx - .8, top + 4.2, 'red', 5, 'e')
        _set(g2, cx + .8, top + 4.2, 'red', 5, 'e')
        g2.outline()
        g.over(g2)


@art('ancient_form')
def _(g, P):
    grid(g, LORD, {'J': 'white', 'D': ('dark', 2), 'R': 'red', 'K': 'oxblood', 'e': ('red', 5), 'B': ('white', 5)})


# ----- werewolf pact arts
@art('maul')
def _(g, P):
    slashes(g, 'white', 3, 3, 2, 11, 3)
    for x, y in ((5, 13), (8, 14), (11, 13)):
        _set(g, x, y, 'red', 3, 'bl')


@art('feral_leap')
def _(g, P):
    grid(g, """
................
.....FF..FF.....
....FFF..FFF....
.FF..FF..FF..FF.
FFF..........FFF
.FF...FFFF...FF.
.....FFFFFF.....
....FFFFFFFF....
....FFFFFFFF....
.....FFFFFF.....
................""", {'F': 'fur'}, 0, 0)
    for k, (x0, x1) in enumerate(((1, 14), (4, 11))):
        for x in range(x0, x1 + 1):
            y = 14.5 - math.sin((x - x0) / (x1 - x0) * math.pi) * (2.6 - k * 1.2)
            _set(g, x, y, 'moonr', 4 - k, 'arc%d' % k)


@art('wolf_form')
def _(g, P):
    grid(g, WOLF, {'P': 'fur', 'J': 'bone', 'e': ('holy', 5), 'D': ('dark', 1)})


@art('entangling_roots')
def _(g, P):
    ringp(g, 7.5, 8, 4, 5.4, 'bark', None, 'r1')
    for a0 in (0, 120, 240):
        for i in range(14):
            t = i / 13
            a = math.radians(a0 + t * 200)
            r = 2 + t * 5.2
            _set(g, 7.5 + math.cos(a) * r, 8 + math.sin(a) * r, 'bark', None, 'v%d' % a0)
    for x, y in ((3, 3), (12, 13), (13, 4)):
        _set(g, x, y, 'leaf', 4, 'lf')
        _set(g, x + 1, y, 'leaf', 3, 'lf')


@art('alpha_howl')
def _(g, P):
    grid(g, HOWL, {'P': 'fur', 'J': 'bone', 'e': ('holy', 5), 'D': ('dark', 1)})
    for k, r in enumerate((2.6, 4.4)):
        ringp(g, 12, 2.5, r - .7, r, 'moonr', 5 - k, 'arc%d' % k, 330, 80)


@art('thorn_volley')
def _(g, P):
    for k, (bx, tx, ty) in enumerate(((4, 1, 2), (7.5, 7.5, 0), (11, 14, 2))):
        poly(g, [(bx - 1.3, 15), (bx + 2.3, 15), (tx + .5, ty + .5)], 'leaf', None, 't%d' % k)
    for x, y in ((2, 9), (13, 9), (6, 6), (9, 6)):
        _set(g, x, y, 'leaf', 5, 'barb')


@art('moonwell')
def _(g, P):
    crescent(g, 7.5, 4.5, 4, 1.8, -1, 3.4, 'moonr', 'moon')
    for y in range(10, 15):
        for x in range(16):
            if ((x - 7.5) / 6.8) ** 2 + ((y - 12) / 2.6) ** 2 <= 1:
                _set(g, x, y, 'frostr', None, 'pool')
    for x in range(4, 12):
        _set(g, x, 11, 'moonr', 5 if x % 3 else 4, 'shine')
    line(g, 7, 8, 7, 9, 'moonr', 4, 'drip')


@art('stormcaller')
def _(g, P):
    cloud(g, 1, 5, 14, 'smoke', 'c')
    zigzag(g, [(9, 5), (6, 9), (9, 9), (5, 15)], 'holy', 5, 'bolt')
    zigzag(g, [(10, 5), (7, 9), (10, 9), (6, 15)], 'holy', 4, 'bolt')


@art('bark_ward')
def _(g, P):
    disc(g, 7.5, 8, 6.6, 'bark', None, 'b')
    for x0, y0, x1, y1 in ((4, 4, 5, 12), (8, 2, 8, 13), (11, 4, 11, 12)):
        line(g, x0, y0, x1, y1, 'bark', 1, 'grain')
    for x, y in ((3, 7), (13, 9), (7, 1)):
        _set(g, x, y, 'leaf', 4, 'l')
    poly(g, [(9, 6), (13, 3), (12, 7)], 'leaf', None, 'leaf')


@art('rend')
def _(g, P):
    zigzag(g, [(2, 13), (5, 10), (5, 8), (8, 7), (8, 5), (11, 4), (13, 2)], 'red', None, 'gash', 2)
    for x, y in ((6, 9), (9, 6), (12, 3)):
        _set(g, x, y, 'red', 5, 'h')
    for k, (x, y, n) in enumerate(((3, 13, 2), (6, 10, 3), (9, 7, 4), (12, 4, 2))):
        line(g, x, y + 1, x, y + n, 'red', 2, 'drip%d' % k)
        _set(g, x, y + n + 1, 'red', 3, 'dd%d' % k)


@art('spirit_pack')
def _(g, P):
    front = Glyph().add(WOLF, {'P': 'spectre', 'J': 'spirit', 'e': ('white', 5), 'D': ('spectre', 1)})
    g.over(front.shift(1, 0))
    for k, (y, x0, x1) in enumerate(((10, 0, 3), (12, 0, 4), (14, 1, 3))):
        line(g, x0, y, x1, y, 'spectre', 4 - k, 'wisp%d' % k)
    for x, y in ((1, 2), (3, 5), (0, 7)):
        _set(g, x, y, 'spirit', 5, 'mote')


@art('primal_form')
def _(g, P):
    grid(g, WOLF_FRONT, {'P': 'rust', 'J': 'fur', 'e': ('red', 5), 'D': ('dark', 1), 'B': ('bone', 5)})
    for x, y in ((0, 2), (0, 3), (1, 0), (15, 2), (15, 3), (14, 0)):
        _set(g, x, y, 'bone', None, 'horn')


# ----- hunter pact arts
@art('bear_trap')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 7) ** 2 + ((y - 9) / 4.4) ** 2 <= 1 and ((x - 7.5) / 5) ** 2 + ((y - 9) / 2.6) ** 2 > 1:
                _set(g, x, y, 'iron', None, 'jaw')
    for k in range(7):
        x = 2 + k * 2
        _set(g, x, 6 + (1 if k in (0, 6) else 0), 'silver', 5, 't')
        _set(g, x, 12 - (1 if k in (0, 6) else 0), 'silver', 4, 't')
    ringp(g, 7.5, 9, 0, 1.4, 'rust', None, 'plate')
    line(g, 13, 13, 15, 15, 'iron', None, 'chain')


@art('silver_mine')
def _(g, P):
    star(g, 7.5, 8.5, 7.4, 3.5, 8, 'silver', -90, 'sp')
    disc(g, 7.5, 8.5, 4.4, 'iron', None, 'body')
    disc(g, 7.5, 8.5, 1.6, 'red', None, 'lamp')
    _set(g, 7, 8, 'white', 5, '*')


@art('hunters_mark')
def _(g, P):
    ringp(g, 7.5, 7.5, 5, 6.3, 'red', None, 'r')
    for x0, y0, x1, y1 in ((7, 0, 7, 4), (8, 0, 8, 4), (7, 11, 7, 15), (8, 11, 8, 15),
                           (0, 7, 4, 7), (0, 8, 4, 8), (11, 7, 15, 7), (11, 8, 15, 8)):
        line(g, x0, y0, x1, y1, 'red', None, 'tick')
    disc(g, 7.5, 7.5, 1.2, 'holy', None, 'dot')


@art('smoke_bomb')
def _(g, P):
    for cx, cy, r in ((10.5, 4, 2.8), (13, 7, 2), (8, 2, 1.8)):
        disc(g, cx, cy, r, 'smoke', None, 's')
    orb(g, 6, 10, 4.6, 'blackiron', 'bomb')
    line(g, 8, 5, 9, 4, 'rust', 3, 'fuse')
    _set(g, 9, 3, 'holy', 5, 'spark')


@art('grapple')
def _(g, P):
    line(g, 8, 3, 8, 12, 'iron', None, 'shaft')
    ringp(g, 8, 2, .6, 1.6, 'iron', None, 'eye')
    for side in (-1, 1):
        for i in range(7):
            a = math.radians(i * 15)
            _set(g, 8 + side * 4.2 * math.sin(a), 12 - 4.2 * (1 - math.cos(a)) - 0, 'iron', None, 'p%d' % side)
        _set(g, 8 + side * 4.2, 8, 'silver', 5, 'pt%d' % side)
    _set(g, 8, 13, 'iron', None, 'shaft')
    for i in range(10):
        _set(g, 7 - i * .75, 2 + i * 1.3 + math.sin(i * 1.2) * .5, 'tan', None, 'rope')


@art('sentry')
def _(g, P):
    line(g, 2, 5, 13, 5, 'W', None, 'stock')
    ringp(g, 7.5, 9, 5.5, 6.6, 'iron', None, 'bow', 190, 350)
    line(g, 7, 4, 7, 10, 'W', None, 'post')
    line(g, 7, 10, 3, 15, 'W', None, 'leg1')
    line(g, 8, 10, 12, 15, 'W', None, 'leg2')
    line(g, 7, 11, 7, 15, 'W', None, 'leg3')
    _set(g, 14, 5, 'silver', 5, 'tip')


@art('flash_powder')
def _(g, P):
    star(g, 7.5, 7.5, 7.6, 2.2, 8, 'holy', -90, 's1')
    star(g, 7.5, 7.5, 5.5, 2, 8, 'white', -67.5, 's2')
    disc(g, 7.5, 7.5, 2, 'white', 5, 'c')


@art('volley')
def _(g, P):
    for k, (x, y) in enumerate(((1, 2), (5, 0), (9, -1), (3, 7), (7, 5))):
        if k > 2:
            continue
        x0, y0 = x, y + 3
        line(g, x0, y0, x0 + 5, y0 + 5, 'W', 4, 'sh%d' % k)
        poly(g, [(x0 + 4.5, y0 + 6.8), (x0 + 7.8, y0 + 4.2), (x0 + 8.2, y0 + 8.4)], 'silver', None, 'hd%d' % k)
        _set(g, x0 - 1, y0, 'red', 4, 'f%d' % k)
        _set(g, x0, y0 - 1, 'red', 3, 'f%d' % k)
        _set(g, x0 - 1, y0 - 1, 'red', 4, 'f%d' % k)


@art('holy_water')
def _(g, P):
    disc(g, 7.5, 10, 4.8, 'glass', None, 'fl')
    for y in range(9, 16):
        for x in range(16):
            if (x - 7.5) ** 2 + (y - 10) ** 2 <= 3.6 ** 2:
                _set(g, x, y, 'holy', None, 'liq')
    line(g, 6, 2, 6, 6, 'glass', None, 'neck')
    line(g, 9, 2, 9, 6, 'glass', None, 'neck')
    line(g, 7, 3, 8, 3, 'glass', 2, 'neck')
    line(g, 6, 1, 9, 1, 'W', None, 'cork')
    line(g, 7, 8, 7, 13, 'white', 5, 'x')
    line(g, 8, 8, 8, 13, 'white', 4, 'x')
    line(g, 5, 10, 10, 10, 'white', 5, 'x')


@art('adrenaline')
def _(g, P):
    line(g, 3, 12, 11, 4, 'glass', None, 'barrel')
    line(g, 4, 12, 12, 4, 'glass', None, 'barrel')
    line(g, 3, 11, 10, 4, 'glass', None, 'barrel')
    line(g, 4, 11, 9, 6, 'red', 4, 'liq')
    line(g, 5, 11, 10, 6, 'red', 3, 'liq')
    line(g, 12, 3, 14, 1, 'silver', 5, 'needle')
    line(g, 1, 12, 4, 15, 'brass', None, 'grip')
    line(g, 2, 11, 0, 9, 'brass', None, 'plunger')
    line(g, 9, 1, 15, 7, 'holy', 4, 'zap')


@art('net_launcher')
def _(g, P):
    for k in range(5):
        line(g, 1 + k * 3, 1, 1 + k * 3 - 1, 14, 'tan', None, 'v%d' % k)
        line(g, 1, 1 + k * 3, 14, 1 + k * 3 - 1, 'tan', None, 'h%d' % k)
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 13)):
        disc(g, x, y, 1.1, 'iron', None, 'w')


@art('witchfire')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 7) ** 2 + ((y - 11) / 3.2) ** 2 <= 1 and ((x - 7.5) / 4.6) ** 2 + ((y - 11) / 1.7) ** 2 > 1:
                _set(g, x, y, 'holy', None, 'ring')
    for k, x in enumerate((1.5, 4, 7.5, 11, 13.5)):
        h = 6 if k == 2 else 4
        base = 11 if k in (0, 4) else 8.5 if k in (1, 3) else 8
        poly(g, [(x - 1.6, base + 1), (x + 1.6, base + 1), (x + .3, base - h)], 'flame', None, 'f%d' % k)


@art('riposte')
def _(g, P):
    line(g, 4, 11, 14, 1, 'silver', None, 'bl')
    line(g, 4, 10, 13, 1, 'silver', 5, 'bl2')
    ringp(g, 4, 11, 1.4, 2.6, 'G', None, 'guard', 300, 200)
    line(g, 3, 12, 1, 14, 'L_vesper', None, 'grip')
    _set(g, 0, 15, 'G', 4, 'pom')
    star(g, 9.5, 5.5, 3.6, 1, 4, 'white', -45, 'spark')
    _set(g, 9, 5, 'white', 5, '*')


@art('crimson_waltz')
def _(g, P):
    for i in range(40):
        t = i / 39
        x = 1.5 + t * 12.5
        y = 7.5 + math.sin(t * math.tau * 1.1) * 4.6
        _set(g, x, y, 'L_vesper', None, 'rib')
        _set(g, x, y + 1, 'L_vesper', None, 'rib')
    for x, y in ((2, 4), (13, 12), (7, 2)):
        star(g, x, y, 1.6, .5, 4, 'G', -90, 's%d%d' % (x, y))
    line(g, 6, 13, 14, 5, 'silver', 5, 'bl')


@art('sanguine_thrust')
def _(g, P):
    poly(g, [(4, 6.5), (15.4, 8), (4, 9.5)], 'silver', None, 'bl')
    line(g, 5, 7, 13, 8, 'silver', 5, 'edge')
    line(g, 3, 4, 3, 11, 'G', None, 'guard')
    line(g, 0, 8, 2, 8, 'L_vesper', None, 'grip')
    for k, (y, x0, x1) in enumerate(((3, 6, 12), (12, 5, 11), (14, 8, 13), (1, 9, 13))):
        line(g, x0, y, x1, y, 'red', 4 - k % 2, 'tr%d' % k)


@art('noble_blood')
def _(g, P):
    grid(g, """
................
..G...GG...G....
..GG.GGGG.GG....
..GGGGGGGGGG....
..GRGGGRGGGG....
..GGGGGGGGGG....
................""", {}, 1, 0)
    drop(g, 7.5, 11.5, 3, 'L_vesper', 'drop')


@art('masquerade')
def _(g, P):
    grid(g, mirror("""
........
........
........
...GG...
.GWWWWWW
GWWWWWWW
WWDDDWWW
WWDDDDWW
WWWWWWWW
.WWWWWWW
..WWWW..
...WW...
........
........
........
........"""), {'W': 'white', 'D': ('dark', 1), 'G': 'G'})
    line(g, 0, 9, 1, 12, 'L_vesper', 4, 'rib')
    line(g, 15, 9, 15, 13, 'L_vesper', 3, 'rib2')
    for x in (4, 11):
        _set(g, x, 4, 'red', 4, 'gem')


@art('blood_rapier')
def _(g, P):
    for k in range(3):
        o = k * 2.6 - 2.6
        hx, hy, tx, ty = 3 + o, 11 + o, 10 + o, 4 + o
        dagger(g, hx + 1, hy - 1, tx + 1, ty - 1, 'L_vesper', 'G', 'L_vesper')


@art('court_of_knives')
def _(g, P):
    for k in range(6):
        a = math.radians(k * 60 - 90)
        x0, y0 = 7.5 + math.cos(a) * 2.6, 7.5 + math.sin(a) * 2.6
        x1, y1 = 7.5 + math.cos(a) * 7.4, 7.5 + math.sin(a) * 7.4
        line(g, x0, y0, x1, y1, 'silver', None, 'k%d' % k)
        _set(g, 7.5 + math.cos(a) * 3.6 + math.cos(a + 1.57), 7.5 + math.sin(a) * 3.6 + math.sin(a + 1.57), 'G', 4, 'g%d' % k)
    ringp(g, 7.5, 7.5, 1.4, 2.4, 'L_vesper', None, 'core')


@art('dominate')
def _(g, P):
    grid(g, """
................
....G..G..G.....
....GG.GG.GG....
....GGGGGGGG....
....GRGGGRGG....
................""", {}, 0, 0)
    for y in range(16):
        for x in range(16):
            if (x - 7.5) ** 2 + (y - 16.5) ** 2 <= 8.6 ** 2 and (x - 7.5) ** 2 + (y - 4) ** 2 <= 8.6 ** 2 and y > 6:
                _set(g, x, y, 'white', None, 'w')
    disc(g, 7.5, 10.6, 2.4, 'L_vesper', None, 'iris')
    line(g, 7, 9, 7, 12, 'dark', 1, 'p')
    line(g, 8, 9, 8, 12, 'dark', 1, 'p')


@art('exsanguine_kiss')
def _(g, P):
    grid(g, mirror("""
........
........
........
........
....RR..
..RRRRR.
.RRRRRRR
RRrRRRRR
RRRDDDDD
.RRBDDDD
..RBRDDD
...RRRRR
....RRRR
........
........
........"""), {'R': 'L_vesper', 'D': ('dark', 1), 'B': ('white', 5)})
    drop(g, 7.5, 14.4, 1, 'red', 'drop', False)


@art('scarlet_ballroom')
def _(g, P):
    line(g, 7, 0, 7, 3, 'G', None, 'chain')
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 6.4) ** 2 + ((y - 7) / 2.2) ** 2 <= 1 and y >= 7:
                _set(g, x, y, 'G', None, 'bowl')
    line(g, 2, 7, 13, 7, 'G', None, 'arm')
    for k, x in enumerate((2, 5, 10, 13)):
        line(g, x, 4, x, 6, 'white', None, 'c%d' % k)
        _set(g, x, 3, 'flame', 5, 'fl%d' % k)
    for k, (x, y) in enumerate(((4, 12.5), (8, 14.5), (11, 12.5))):
        drop(g, x, y, .9, 'red', 'd%d' % k, False)


@art('vesper_guard')
def _(g, P):
    grid(g, HELM, {'P': 'blackiron', 'D': ('dark', 1)}, 0, 1)
    for x, y in ((8, 1), (9, 0), (10, 0), (11, 1), (12, 2), (12, 3), (9, 1), (10, 1), (11, 2)):
        _set(g, x, y, 'L_vesper', None, 'plume')
    for x in range(4, 12):
        _set(g, x, 9, 'L_vesper', 3, 'band')


@art('endless_night')
def _(g, P):
    grid(g, LORD, {'J': 'white', 'D': ('dark', 2), 'R': 'L_vesper', 'K': 'oxblood', 'e': ('red', 5), 'B': ('white', 5)}, 0, 1)
    grid(g, """
....G..G..G.....
....GGGGGGG.....
................""", {}, 0, 0)
    _set(g, 7, 0, 'G', 4, 'gem')


# ----- strigoi


@art('plague_claw')
def _(g, P):
    slashes(g, 'L_strigoi', 3, 3, 1, 11, 3)
    for k, (x, y) in enumerate(((4, 13), (7, 14), (10, 13))):
        line(g, x, y, x, y + 1, 'venom', 4, 'dr%d' % k)


@art('swarm_burst')
def _(g, P):
    mini = """
D...D
DDeDD
.DDD."""
    for k, (x, y) in enumerate(((1, 2), (9, 1), (5, 6), (10, 9), (1, 10))):
        grid(g, mini, {'D': 'gloom', 'e': ('venom', 5)}, x, y)
    star(g, 7.5, 12.5, 2.5, 1, 4, 'venom', -90, 'puff')


@art('grave_step')
def _(g, P):
    grid(g, """
................
.....SSSSS......
....SSSSSSS.....
....SSSDSSS.....
....SDDDDDS.....
....SSSDSSS.....
....SSSDSSS.....
....SSSSSSS.....
....SSSSSSS.....
....SSSSSSS.....
....SSSSSSS.....
................""", {'S': 'ash', 'D': ('ash', 1)}, 2, 0)
    for x in range(0, 16):
        _set(g, x, 12 + (x % 3 == 0), 'L_strigoi', None, 'mist')
        if x % 2:
            _set(g, x, 13, 'L_strigoi', None, 'mist')
    for x, y in ((1, 9), (3, 6)):
        _set(g, x, y, 'L_strigoi', 4, 'foot')
        _set(g, x, y + 1, 'L_strigoi', 3, 'foot')


@art('rot_cloud')
def _(g, P):
    cloud(g, 1, 12, 14, 'plague', 'c')
    grid(g, mirror("""
........
........
........
........
........
.....DDD
....DDDD
....BBDD
....DDDB
.....DDD
.....DBD
........
........
........
........
........"""), {'D': ('plague', 1), 'B': ('venom', 5)}, 0, 1)


@art('ambush')
def _(g, P):
    poly(g, [(7.5, 0.5), (1.5, 9), (0.5, 16), (14.5, 16), (13.5, 9)], 'sable', None, 'hood')
    disc(g, 7.5, 8, 3.4, 'dark', 1, 'face')
    _set(g, 6, 8, 'venom', 5, 'e')
    _set(g, 9, 8, 'venom', 5, 'e')
    line(g, 9, 15, 15, 9, 'silver', 5, 'dg')
    line(g, 10, 15, 15, 10, 'silver', 3, 'dg')
    line(g, 8, 12, 11, 15, 'G', None, 'cg')


@art('bat_storm')
def _(g, P):
    for side, x0 in ((0, 2), (1, 9)):
        grid(g, """
.P.P.
.PPPP
PPPPP
.PPPP
..PPP
..PPP
..PPP""", {'P': 'rot'}, x0, 3 + side * 2, flip=bool(side))
    for x in range(16):
        _set(g, x, 13, 'bark', None, 'soil')
        _set(g, x, 14, 'bark', None, 'soil')
        _set(g, x, 15, 'bark', None, 'soil')
    for x in (1, 6, 12):
        _set(g, x, 12, 'bark', 3, 'clod')


@art('contagion')
def _(g, P):
    pts = [(3, 12), (7.5, 4), (12, 11)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 2
        zigzag(g, [(x0, y0), (mx, my), (x1, y1)], 'venom', 3, 'arc')
    for k, (x, y) in enumerate(pts):
        orb(g, x, y, 2.4, 'L_strigoi', 'o%d' % k)


@art('night_feast')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 7) ** 2 + ((y - 8) / 5.6) ** 2 <= 1:
                _set(g, x, y, 'oxblood', None, 'lip')
            if ((x - 7.5) / 5.2) ** 2 + ((y - 8) / 3.6) ** 2 <= 1:
                _set(g, x, y, 'dark', 1, 'maw')
    for x in range(3, 13):
        if x % 2:
            _set(g, x, 5, 'bone', 5, 'tt')
            _set(g, x, 11, 'bone', 4, 'tb')
    for x in (4, 11):
        line(g, x, 5, x, 8, 'bone', 5, 'fang')
    drop(g, 7.5, 14.6, .9, 'red', 'dr', False)


@art('catacomb_shroud')
def _(g, P):
    for k in range(8):
        a = math.radians(k * 45 + 22)
        line(g, 7.5 + math.cos(a) * 5, 7.5 + math.sin(a) * 5, 7.5 + math.cos(a) * 7.6, 7.5 + math.sin(a) * 7.6, 'L_strigoi', 3, 'r%d' % k)
    grid(g, SKULL, {'B': 'bone', 'D': ('dark', 1)}, 0, 0)


@art('carrion_rain')
def _(g, P):
    cloud(g, 2, 7, 12, 'rot', 'c')
    for k, (x, y) in enumerate(((4, 11.5), (8, 13.5), (12, 11.5), (6, 15.5))):
        drop(g, x, y, 1.15, 'L_strigoi', 'r%d' % k, False)


@art('deathless_sleep')
def _(g, P):
    poly(g, [(7.5, 0.5), (12.5, 4), (10.5, 15.5), (4.5, 15.5), (2.5, 4)], 'W', None, 'coffin')
    line(g, 7, 4, 7, 11, 'bone', 5, 'x')
    line(g, 8, 4, 8, 11, 'bone', 4, 'x')
    line(g, 5, 6, 10, 6, 'bone', 5, 'x')
    for x, y in ((12, 1), (14, 3), (13, 0)):
        _set(g, x, y, 'L_strigoi', 5, 'z')


@art('nosferatu')
def _(g, P):
    grid(g, mirror("""
........
........
.....JJJ
....JJJJ
....JJJJ
J..JJJJJ
JJ.JJJJJ
.JJJeeJJ
..JJJJJJ
...JJJJJ
...JJJJD
....JJBD
....JJJJ
.....JJJ
.....DDD
....DDDD"""), {'J': 'rot', 'e': ('red', 5), 'D': ('dark', 1), 'B': ('bone', 5)})


# ----- lilin


@art('blood_bolt')
def _(g, P):
    for i in range(9):
        x, y = 1 + i, 14 - i
        _set(g, x, y, 'L_lilin', 2 + i // 3, 't')
        if i > 3:
            _set(g, x + 1, y, 'L_lilin', 2 + i // 4, 't')
    orb(g, 11, 4.5, 3.4, 'red', 'orb')
    ringp(g, 11, 4.5, 3.3, 4.3, 'L_lilin', 4, 'halo', 200, 340)


@art('hex_of_frailty')
def _(g, P):
    ringp(g, 7.5, 7.5, 6.3, 7.3, 'L_lilin', None, 'ring')
    pts = [(7.5 + math.cos(math.radians(-90 + k * 144)) * 6, 7.5 + math.sin(math.radians(-90 + k * 144)) * 6) for k in range(6)]
    zigzag(g, pts, 'L_lilin', 5, 'star')
    _set(g, 7, 8, 'red', 5, 'c')


@art('crimson_chain')
def _(g, P):
    pts = [(2, 3), (12, 5), (4, 9), (13, 13)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx, my = (x0 + x1) / 2 + 1, (y0 + y1) / 2 - 1
        zigzag(g, [(x0, y0), (mx, my), (x1, y1)], 'red', 4, 'arc')
    for k, (x, y) in enumerate(pts):
        orb(g, x, y, 1.5, 'L_lilin', 'o%d' % k)


@art('sigil_ward')
def _(g, P):
    pts = [(7.5 + math.cos(math.radians(-90 + k * 60)) * 7.2 + .5, 7.5 + math.sin(math.radians(-90 + k * 60)) * 7.2 + .5) for k in range(6)]
    poly(g, pts, 'L_lilin', None, 'hex')
    pts2 = [(7.5 + math.cos(math.radians(-90 + k * 60)) * 5 + .5, 7.5 + math.sin(math.radians(-90 + k * 60)) * 5 + .5) for k in range(6)]
    poly(g, pts2, 'night', None, 'in')
    line(g, 7, 4, 7, 11, 'red', 5, 'r')
    line(g, 8, 4, 8, 11, 'red', 4, 'r')
    line(g, 5, 6, 10, 9, 'red', 4, 'r2')
    line(g, 10, 6, 5, 9, 'red', 4, 'r3')


@art('boiling_blood')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 6.4) ** 2 + ((y - 9.5) / 5.4) ** 2 <= 1 and y >= 7:
                _set(g, x, y, 'blackiron', None, 'pot')
    line(g, 1, 7, 14, 7, 'blackiron', None, 'rim')
    line(g, 2, 6, 13, 6, 'red', None, 'blood')
    for k, (x, y, r) in enumerate(((5, 4, 1.5), (9.5, 3, 1.9), (12, 5, 1.0), (7, 1, .9))):
        ringp(g, x, y, r - 1, r, 'red', None, 'b%d' % k)
    for x in (4, 11):
        line(g, x, 15, x, 14, 'blackiron', None, 'leg')
    for x in (4, 7, 10):
        _set(g, x, 15, 'flame', 4, 'fire')


@art('coven_circle')
def _(g, P):
    for y in range(16):
        for x in range(16):
            v = ((x - 7.5) / 7.2) ** 2 + ((y - 9.5) / 4.6) ** 2
            if .72 <= v <= 1:
                _set(g, x, y, 'L_lilin', None, 'ring')
    pts = [(7.5 + math.cos(math.radians(-90 + k * 120)) * 6.2, 9.5 + math.sin(math.radians(-90 + k * 120)) * 3.8) for k in range(4)]
    zigzag(g, pts, 'red', 3, 'tri')
    for k, (x, y) in enumerate(pts[:3]):
        line(g, x, y - 1, x, y - 3, 'white', None, 'c%d' % k)
        _set(g, x, y - 4, 'flame', 5, 'f%d' % k)


@art('sanguine_volley')
def _(g, P):
    for k, ang in enumerate((-60, -30, 0, 30, 60)):
        a = math.radians(ang - 90)
        x0, y0 = 7.5 + math.cos(a) * 2, 14 + math.sin(a) * 2
        x1, y1 = 7.5 + math.cos(a) * 11, 14 + math.sin(a) * 11
        line(g, x0, y0, x1, y1, 'L_lilin', 3, 't%d' % k)
        disc(g, x1, y1, 1.1, 'red', None, 'h%d' % k)


@art('puppet_strings')
def _(g, P):
    line(g, 2, 3, 13, 3, 'W', None, 'bar')
    line(g, 7, 1, 7, 6, 'W', None, 'bar2')
    line(g, 8, 1, 8, 6, 'W', None, 'bar2')
    for x in (2, 13):
        line(g, x, 4, x, 11, 'L_lilin', 5, 's%d' % x)
    line(g, 7, 7, 7, 10, 'L_lilin', 5, 's7')
    grid(g, """
................
................
................
................
................
................
................
................
................
................
....RR...RR.....
...RrRR.RRRR....
...RRRRRRRRR....
....RRRRRRR.....
.....RRRRR......
.......R........""", {}, 0, 0)


@art('moon_eclipse')
def _(g, P):
    ringp(g, 7.5, 7.5, 5.2, 7.4, 'L_lilin', None, 'corona')
    for k in range(8):
        a = math.radians(k * 45 + 10)
        _set(g, 7.5 + math.cos(a) * 7.4, 7.5 + math.sin(a) * 7.4, 'L_lilin', 5, 'f')
    disc(g, 7.5, 7.5, 5.1, 'dark', 1, 'disc')
    crescent(g, 7.5, 7.5, 5.2, -1.3, -1.3, 5, 'lilac', 'rim', 4)


@art('hemorrhage_storm')
def _(g, P):
    spiral(g, 7.5, 7, 2.2, 7, 'red', 'sp', 2)
    for k, (x, y) in enumerate(((3, 13), (12, 14), (7.5, 15))):
        drop(g, x, y, .9, 'L_lilin', 'd%d' % k, False)


@art('familiar')
def _(g, P):
    grid(g, SKULL, {'B': 'spectre', 'D': ('dark', 1)}, 0, -1)
    for x, y in ((6, 10), (7, 11), (8, 11), (9, 10)):
        _set(g, x, y, 'dark', 1, 'mouth')
    for k, y in enumerate((13, 15)):
        for x in range(16):
            if (x + k * 2) % 5 != 4:
                _set(g, x, y, 'L_lilin', 4 - k, 'water%d' % k)


@art('lilith_ascendant')
def _(g, P):
    grid(g, BAT, {'D': 'L_lilin'}, 0, 2)
    grid(g, """
................
.....G.GG.G.....
.....GGGGGG.....
......GRRG......
................""", {}, 0, 0)


# ----- draugr


@art('war_cry')
def _(g, P):
    grid(g, mirror("""
........
........
...BBBBB
..BBBBBB
..BBBBBB
..BDDBBB
..BDDBBB
..BBBBBD
...BBDDD
....BDDD
....BDDD
....BBBB
........
........
........
........"""), {'B': 'bone', 'D': ('dark', 1)}, -2, 1)
    for k, r in enumerate((2.5, 4.6)):
        ringp(g, 9, 10, r - .8, r, 'L_draugr', 5 - k, 'arc%d' % k, 300, 60)


@art('barrow_charge')
def _(g, P):
    grid(g, HELM, {'P': 'steel', 'D': ('dark', 1)}, 1, 1)
    for x, y in ((2, 2), (1, 1), (1, 0), (13, 2), (14, 1), (14, 0)):
        _set(g, x, y, 'bone', None, 'horn')
    for k, y in enumerate((5, 9, 13)):
        line(g, 0, y, 2, y, 'L_draugr', 4, 'sp%d' % k)


@art('iron_will')
def _(g, P):
    grid(g, STAT_GRIDS['HEALTH'], dict(SK, R='steel', r=('steel', 5), **{'-': ('steel', 2)}))
    for x, y in ((4, 5), (11, 5), (7, 11), (4, 8), (11, 8)):
        _set(g, x, y, 'steel', 5, 'rivet')
    for x in range(2, 14):
        _set(g, x, 7, 'L_draugr', 3, 'band')


@art('earthsplitter')
def _(g, P):
    for x in range(16):
        for y in range(10, 16):
            _set(g, x, y, 'bark', None, 'ground')
    zigzag(g, [(0, 15), (4, 12), (6, 13), (10, 10), (12, 11), (15, 9)], 'flame', 4, 'crack')
    for k, (x, y, r) in enumerate(((3, 7, 1.6), (8, 5, 2), (13, 4, 1.4))):
        disc(g, x, y, r, 'ash', None, 'rk%d' % k)


@art('taunt')
def _(g, P):
    for i in range(26):
        t = i / 25
        x = 2 + t * 11
        y = 11 - math.sin(t * math.pi) * 6 + t * -2
        r = .5 + t * 2.2
        disc(g, x, y, r, 'bone' if i % 7 else 'L_draugr', None, 'horn')
    line(g, 2, 13, 13, 13, 'leather', None, 'strap')


@art('grave_slam')
def _(g, P):
    for y in range(16):
        for x in range(16):
            v = ((x - 7.5) / 7.4) ** 2 + ((y - 13) / 2.4) ** 2
            if .45 <= v <= 1:
                _set(g, x, y, 'L_draugr', None, 'wave')
    grid(g, """
................
....SSSSSSSS....
...SSSSSSSSSS...
...SDSSDSSDSS...
...SSSSSSSSSS...
....SSSSSSSS....
.....SSSSSS.....
.....LLLLLL.....
.....SSSSSS.....
................""", {'S': 'steel', 'D': ('steel', 1), 'L': 'L_draugr'})
    for x, y in ((2, 9), (13, 9), (1, 12), (14, 12)):
        _set(g, x, y, 'ash', 4, 'debris')


@art('deathless_legion')
def _(g, P):
    ringp(g, 9.5, 8, 6, 7.2, 'W', None, 'bow', 250, 110)
    line(g, 7, 1, 7, 15, 'white', 3, 'string')
    grid(g, SKULL, {'B': 'bone', 'D': ('L_draugr', 1)}, -3, 1)


@art('blood_axe')
def _(g, P):
    for k, r in enumerate((6.6,)):
        ringp(g, 7.5, 7.5, r - .6, r + .2, 'L_draugr', 3, 'arc', 200, 330)
        ringp(g, 7.5, 7.5, r - .6, r + .2, 'L_draugr', 3, 'arc2', 20, 150)
    line(g, 4, 11, 11, 4, 'W', None, 'haft')
    poly(g, [(9, 2), (14, 3), (12.5, 8.5), (10.5, 6.5)], 'red', None, 'head')
    _set(g, 13, 4, 'red', 5, 'edge')


@art('unbroken_line')
def _(g, P):
    line(g, 3, 0, 3, 15, 'W', None, 'pole')
    _set(g, 3, 0, 'G', 5, 'top')
    poly(g, [(4, 1.5), (14.5, 1.5), (14.5, 10), (9.5, 8), (4, 10)], 'L_draugr', None, 'flag')
    grid(g, """
................
................
................
........BB......
.......BBBB.....
.......BDBD.....
........BB......
................""", {'B': 'bone', 'D': ('dark', 1)})
    for x in range(0, 8):
        _set(g, x, 15, 'ash', 3, 'gr')


@art('revenant_king')
def _(g, P):
    grid(g, SKULL, {'B': 'bone', 'D': ('L_draugr', 2)}, 0, 2)
    grid(g, """
..K..K..K..K....
..KKKKKKKKKK....
..KRKKKKKKRK....
................""", {'K': 'steel', 'R': 'L_draugr'}, 1, 0)
    _set(g, 6, 9, 'flame', 5, 'e')
    _set(g, 9, 9, 'flame', 5, 'e')


@art('grave_cleave')
def _(g, P):
    ringp(g, 3, 13, 9.6, 11.4, 'L_draugr', None, 'arc', 270, 360)
    line(g, 3, 12, 12, 3, 'steel', None, 'bl')
    line(g, 4, 12, 13, 3, 'steel', None, 'bl')
    line(g, 3, 11, 12, 2, 'steel', 5, 'bl')
    line(g, 1, 10, 5, 14, 'G', None, 'guard')
    line(g, 2, 13, 0, 15, 'leather', None, 'grip')


@art('reaping_whirl')
def _(g, P):
    ringp(g, 7.5, 8.5, 6.2, 7.4, 'L_draugr', None, 'whirl', 20, 300)
    line(g, 4, 14, 10, 2, 'W', None, 'snath')
    for y in range(16):
        for x in range(16):
            if (x - 5) ** 2 + (y - 5.5) ** 2 <= 5.2 ** 2 and (x - 5.5) ** 2 + (y - 7.6) ** 2 > 4.6 ** 2 and y < 6 and x < 11:
                _set(g, x, y, 'steel', None, 'blade')
    _set(g, 1, 4, 'steel', 5, 'tip')


# ----- frostfang


@art('rime_claw')
def _(g, P):
    slashes(g, 'L_frost', 3, 3, 2, 11, 3)
    for x, y in ((2, 3), (13, 12), (14, 5)):
        star(g, x, y, 1.5, .4, 4, 'white', -90, 's%d%d' % (x, y))


@art('glacial_roar')
def _(g, P):
    grid(g, WOLF_FRONT, {'P': 'snow', 'J': 'white', 'e': ('L_frost', 5), 'D': ('dark', 1), 'B': ('white', 5)}, 0, -1)
    for k, r in enumerate((3, 5)):
        ringp(g, 7.5, 12, r - .7, r, 'L_frost', 5 - k, 'w%d' % k, 30, 150)


@art('frost_lunge')
def _(g, P):
    for k, y in enumerate((4, 8, 12)):
        line(g, 0, y, 4 - (k == 1), y, 'L_frost', 4 - (k != 1), 'sp%d' % k)
    cx, cy = 10, 8
    for k in range(3):
        a = math.radians(k * 60)
        line(g, cx - math.cos(a) * 5, cy - math.sin(a) * 5, cx + math.cos(a) * 5, cy + math.sin(a) * 5, 'white', None, 'f%d' % k)
    for k in range(6):
        a = math.radians(k * 60)
        x, y = cx + math.cos(a) * 3.4, cy + math.sin(a) * 3.4
        _set(g, x + math.cos(a + 1.2), y + math.sin(a + 1.2), 'L_frost', 5, 'tw')
        _set(g, x + math.cos(a - 1.2), y + math.sin(a - 1.2), 'L_frost', 5, 'tw')
    _set(g, cx, cy, 'L_frost', 5, 'c')


@art('ice_hide')
def _(g, P):
    pts = [(7.5 + math.cos(math.radians(-90 + k * 60)) * 7.4 + .5, 7.5 + math.sin(math.radians(-90 + k * 60)) * 7.4 + .5) for k in range(6)]
    poly(g, pts, 'L_frost', None, 'hex')
    poly(g, [(8, 1), (13.5, 4.5), (8, 8)], 'frostr', None, 'f1')
    poly(g, [(8, 8), (13.5, 11.5), (8, 15)], 'frostr', None, 'f2')
    line(g, 8, 1, 8, 14, 'white', 5, 'ridge')
    line(g, 2, 5, 7, 8, 'white', 4, 'ridge2')


@art('shatter_strike')
def _(g, P):
    poly(g, [(3, 3), (12, 3), (13, 12), (3, 12)], 'L_frost', None, 'block')
    zigzag(g, [(7, 3), (8, 6), (6, 8), (9, 10), (8, 12)], 'white', 5, 'crack')
    zigzag(g, [(8, 6), (11, 7), (13, 6)], 'white', 4, 'crack2')
    for k, (x, y) in enumerate(((1, 1), (14, 1), (1, 14), (14, 14), (14, 8))):
        _set(g, x, y, 'L_frost', 5, 'sh%d' % k)


@art('blizzard')
def _(g, P):
    cloud(g, 2, 6, 12, 'snow', 'c')
    for k, (x, y) in enumerate(((3, 10), (8, 12), (12, 10), (5, 14), (11, 14))):
        _set(g, x, y, 'white', 5, 's%d' % k)
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            _set(g, x + i, y + j, 'L_frost', 4, 's%d' % k)
    line(g, 0, 8, 2, 8, 'L_frost', 3, 'wind')


@art('icicle_lance')
def _(g, P):
    poly(g, [(15.4, 0.6), (11, 1.6), (1, 15), (14.4, 5)], 'L_frost', None, 'ice')
    line(g, 12, 2, 3, 13, 'white', 5, 'edge')
    for x, y in ((6, 4), (3, 7), (12, 11)):
        star(g, x, y, 1.4, .4, 4, 'white', -90, 's%d' % x)


@art('winter_pack')
def _(g, P):
    for k, (x, y, mat) in enumerate(((5, 0, 'snow'), (1, 6, 'white'))):
        w = Glyph().add(SMALLWOLF, {'P': mat, 'J': 'white', 'e': ('L_frost', 5), 'D': ('dark', 1)})
        w.outline()
        g.over(w.shift(x, y))


@art('avalanche')
def _(g, P):
    poly(g, [(-1, 16), (6, 3), (10, 9), (12, 7), (17, 16)], 'stone', None, 'mtn')
    poly(g, [(3.4, 8), (6, 3), (8.4, 7.2), (6.5, 6.4), (5, 8.4)], 'white', None, 'cap')
    for k, (x, y, r) in enumerate(((12, 2, 1.6), (14, 5, 1.1), (9.5, 1, 1.0))):
        disc(g, x, y, r, 'snow', None, 'b%d' % k)


@art('frozen_tomb')
def _(g, P):
    poly(g, [(2, 1), (13, 1), (14, 14), (1, 14)], 'L_frost', None, 'ice')
    grid(g, """
................
................
................
......DD........
.....DDDD.......
......DD........
....DDDDDD......
...D.DDDD.D.....
.....DDDD.......
.....D..D.......
.....D..D.......
................""", {'D': ('nightblue', 1)}, 1, 1)
    line(g, 3, 2, 3, 6, 'white', 5, 'gl')
    line(g, 12, 9, 12, 12, 'white', 4, 'gl2')


@art('polar_vortex')
def _(g, P):
    spiral(g, 7.5, 7.5, 2.3, 7.2, 'L_frost', 'sp', 2)
    disc(g, 7.5, 7.5, 1.2, 'white', 5, 'c')


@art('winter_king')
def _(g, P):
    grid(g, WOLF_FRONT, {'P': 'white', 'J': 'snow', 'e': ('L_frost', 5), 'D': ('dark', 1), 'B': ('white', 5)}, 0, 1)
    for k, (x, h) in enumerate(((4, 2), (6, 3), (7.5, 4), (9, 3), (11, 2))):
        poly(g, [(x - .6, 4.4), (x + 1.6, 4.4), (x + .5, 4.4 - h)], 'L_frost', None, 'c%d' % k)


# ----- moonhowl


@art('moon_fang')
def _(g, P):
    crescent(g, 7.5, 7.5, 7.2, 3.8, -1.6, 6.2, 'L_moonhowl', 'moon')
    poly(g, [(7.5, 1.5), (13.5, 1.5), (12.8, 6), (11, 11), (9.6, 15), (9, 8)], 'bone', None, 'fang')
    line(g, 9, 3, 10, 11, 'white', 5, 'hl')


@art('pack_call')
def _(g, P):
    disc(g, 7.5, 7, 6.8, 'L_moonhowl', None, 'moon')
    for x, y, r in ((5, 4, 1.2), (10, 9, 1.4), (9, 3, .8)):
        disc(g, x, y, r, 'moonr', 3, 'crater')
    grid(g, """
................
................
................
................
.....D..........
....DD..........
....DDD.........
....DDDD........
....DDDDD.......
.....DDDDD......
.....DDDDDD.....
....DDDDDDD.....
...DDDDDDDD.....
...DDDDDDDDD....
..DDDDDDDDDDD...
................""", {'D': ('dark', 2)}, 0, 0)


@art('lunar_beam')
def _(g, P):
    for i in range(14):
        x, y = 4 + i * .85, 3 + i
        for j in range(-1, 2):
            _set(g, x + j, y, 'L_moonhowl', 4 if j == 0 else 3, 'beam')
    crescent(g, 4, 4, 3.6, 1.5, -1, 3, 'white', 'moon')


@art('hunters_pace')
def _(g, P):
    paw = """
.P..P.
.P..P.
P.PP.P
.PPPP.
.PPPP.
..PP.."""
    grid(g, paw, {'P': 'white'}, 2, 9)
    grid(g, paw, {'P': 'L_moonhowl'}, 8, 2)
    for k, (y, x0, x1) in enumerate(((10, 9, 14), (13, 10, 14), (4, 1, 5))):
        line(g, x0, y, x1, y, 'moonr', 3, 'tr%d' % k)


@art('pounce')
def _(g, P):
    grid(g, """
................
..........PP....
..........PPP...
.........PPPPP..
P.......PPPPePD.
PP....PPPPPPP...
.PPPPPPPPPPP....
..PPPPPPPPPP....
...PPPPPPPPPP...
...PP.....PPP...
..PP.......PPP..
.PP.........PP..
PP...........PP.
................""", {'P': 'L_moonhowl', 'e': ('dark', 1), 'D': ('dark', 1)}, 0, 1)
    for k, y in enumerate((15,)):
        line(g, 2, y, 13, y, 'moonr', 3, 'gr')


@art('moonlight_pool')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 7.2) ** 2 + ((y - 9) / 4.6) ** 2 <= 1:
                _set(g, x, y, 'nightblue', None, 'pool')
    disc(g, 7.5, 9, 2.6, 'L_moonhowl', None, 'moon')
    for x, y in ((3, 8), (12, 10), (5, 12), (11, 6)):
        _set(g, x, y, 'white', 5, 'g')


@art('star_shards')
def _(g, P):
    for k, (x, y, r) in enumerate(((4, 4, 3.6), (11, 7, 2.6), (5, 12, 2.2), (12, 13, 1.6))):
        star(g, x, y, r, r * .32, 4, 'L_moonhowl', -90, 's%d' % k)
        _set(g, x, y, 'white', 5, 'c%d' % k)


@art('alpha_mark')
def _(g, P):
    ringp(g, 7.5, 7.5, 6, 7.3, 'red', None, 'ring')
    grid(g, """
.P..P.
.P..P.
P.PP.P
.PPPP.
.PPPP.
..PP..""", {'P': 'white'}, 5, 5)


@art('howl_of_the_moon')
def _(g, P):
    disc(g, 4, 3.5, 3.2, 'L_moonhowl', None, 'moon')
    grid(g, HOWL, {'P': 'moonr', 'J': 'white', 'e': ('dark', 1), 'D': ('dark', 1)}, 1, 1)


@art('eclipse_bite')
def _(g, P):
    crescent(g, 7.5, 7.5, 7, 4, -1, 5, 'L_moonhowl', 'moon')
    for k, (x, y) in enumerate(((10, 3), (11.5, 5.5), (12, 8.5), (11, 11.5))):
        _set(g, x, y, 'white', 5, 't%d' % k)
    _set(g, 4, 3, 'white', 5, 'h')


@art('full_pack')
def _(g, P):
    for k, (x, y, mat, eye) in enumerate(((0, 0, 'nightblue', 'frostr'), (6, 0, 'nightblue', 'frostr'), (3, 6, 'L_moonhowl', 'white'))):
        w = Glyph().add(SMALLWOLF, {'P': mat, 'J': 'white' if k == 2 else 'moonr', 'e': (eye, 5), 'D': ('dark', 1)})
        w.outline()
        g.over(w.shift(x, y))


@art('moonwolf')
def _(g, P):
    ringp(g, 7.5, 7.5, 6.4, 7.6, 'L_moonhowl', None, 'halo')
    grid(g, WOLF_FRONT, {'P': 'white', 'J': 'L_moonhowl', 'e': ('frostr', 4), 'D': ('dark', 1), 'B': ('white', 5)}, 0, 0)


# ----- bloodmaw


@art('gore')
def _(g, P):
    poly(g, [(1, 15.5), (6.5, 15.5), (9.5, 11), (12.5, 6.5), (14.6, 0.6), (10.5, 4.5), (6.5, 8), (2.5, 11)], 'bone', None, 'horn')
    for x, y in ((13, 2), (13, 3), (12, 4)):
        _set(g, x, y, 'red', 4, 'blood')
    line(g, 12, 5, 12, 7, 'red', 2, 'drip')
    for k, y in enumerate((12, 13)):
        line(g, 3, y, 6, y, 'bone', 2, 'ridge%d' % k)


@art('frenzy')
def _(g, P):
    for flip in (False, True):
        h = Glyph()
        line(h, 3, 14, 11, 4, 'W', None, 'haft')
        poly(h, [(9, 2), (14.5, 2.5), (13, 7.5), (10.4, 5)], 'L_bloodmaw', None, 'head')
        if flip:
            h.flip()
        h.outline()
        g.over(h)
    for k, (x, y) in enumerate(((7, 0), (2, 6), (13, 9))):
        _set(g, x, y, 'flame', 5, 'sp%d' % k)


@art('bone_crusher')
def _(g, P):
    grid(g, """
................
.BB.............
BBBB............
BBBBB...........
.BBBBB..........
...BBBB.........
....BBBB........
.....BBB........
........B.......
.........BBB....
.........BBBB...
..........BBBBB.
...........BBBBB
............BBBB
.............BB.
................""", {'B': 'bone'}, 0, 0)
    zigzag(g, [(7, 6), (9, 8), (8, 9), (10, 10)], 'red', 3, 'crack')
    for x, y in ((11, 5), (5, 11), (12, 7)):
        _set(g, x, y, 'bone', 4, 'chip')


@art('blood_frenzy')
def _(g, P):
    grid(g, STAT_GRIDS['HEALTH'], dict(SK, R='L_bloodmaw', **{'-': ('ember', 2)}))
    for k in range(3):
        line(g, 4 + k * 3, 4, 7 + k * 3, 10, 'dark', 1, 'gash%d' % k)


@art('ravage')
def _(g, P):
    slashes(g, 'L_bloodmaw', 3, 4, 2, 11, 3)
    for k, y in enumerate((4, 8, 12)):
        line(g, 0, y, 2, y, 'ember', 4, 'sp%d' % k)


@art('skull_toss')
def _(g, P):
    for i in range(10):
        t = i / 9
        _set(g, 1 + t * 6, 14 - math.sin(t * 1.6) * 7, 'L_bloodmaw', 2 + i // 4, 'trail')
    small = Glyph().add(SKULL, {'B': 'bone', 'D': ('dark', 1)})
    small.outline()
    g.over(small.shift(3, -3))


@art('chains_of_war')
def _(g, P):
    chainlinks(g, [(2 + i * 1.6, 2 + i * 1.6) for i in range(6)], 'iron')
    for i in range(7):
        a = math.radians(-40 + i * 30)
        _set(g, 12 + math.cos(a) * 2.6, 11.5 + math.sin(a) * 2.6, 'steel', None, 'hook')
    _set(g, 14, 9, 'silver', 5, 'pt')
    line(g, 11, 10, 12, 9, 'steel', None, 'hook')


@art('bloodbath')
def _(g, P):
    for k in range(3):
        a0 = k * 120
        for i in range(16):
            t = i / 15
            a = math.radians(a0 + t * 100)
            r = 3 + t * 4.2
            _set(g, 7.5 + math.cos(a) * r, 7.5 + math.sin(a) * r, 'red', None, 'w%d' % k)
            if t > .4:
                _set(g, 7.5 + math.cos(a) * (r - 1), 7.5 + math.sin(a) * (r - 1), 'red', None, 'w%d' % k)
    orb(g, 7.5, 7.5, 2, 'L_bloodmaw', 'c')


@art('trophy_totem')
def _(g, P):
    line(g, 7, 6, 7, 15, 'W', None, 'pole')
    line(g, 8, 6, 8, 15, 'W', None, 'pole')
    small = Glyph().add(SKULL, {'B': 'bone', 'D': ('dark', 1)})
    small.outline()
    g.over(small.shift(0, -2))
    for x, y in ((3, 9), (12, 9)):
        line(g, x, y, x, y + 4, 'L_bloodmaw', None, 'f%d' % x)
        _set(g, x, y + 5, 'red', 3, 'ft%d' % x)
    line(g, 4, 9, 11, 9, 'leather', None, 'cord')


@art('unstoppable')
def _(g, P):
    grid(g, SKULL, {'B': 'bone', 'D': ('L_bloodmaw', 2)}, 0, 2)
    ringp(g, 2.5, 5, 1, 2.8, 'brass', None, 'h1')
    ringp(g, 12.5, 5, 1, 2.8, 'brass', None, 'h2')
    _set(g, 6, 8, 'flame', 5, 'e')
    _set(g, 9, 8, 'flame', 5, 'e')


@art('warband')
def _(g, P):
    line(g, 1, 15, 12, 0, 'W', None, 'sp1')
    line(g, 14, 15, 3, 0, 'W', None, 'sp2')
    grid(g, WOLF_FRONT, {'P': 'L_bloodmaw', 'J': 'fur', 'e': ('flame', 5), 'D': ('dark', 1), 'B': ('bone', 5)}, 0, 1)
    for x, y in ((4, 9), (11, 9), (4, 10), (11, 10)):
        _set(g, x, y, 'bone', 5, 'paint')


@art('maw_of_the_world')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 7.4) ** 2 + ((y - 7.5) / 7.4) ** 2 <= 1:
                _set(g, x, y, 'L_bloodmaw', None, 'gum')
            if ((x - 7.5) / 5.4) ** 2 + ((y - 7.5) / 4.4) ** 2 <= 1:
                _set(g, x, y, 'oxblood', 1, 'throat')
    for x in range(2, 14):
        h = 3 if x in (4, 11) else 2 if x % 2 else 1
        for j in range(h):
            _set(g, x, 3 + j + (1 if x in (2, 13) else 0), 'bone', 5 - j, 'tt')
            _set(g, x, 12 - j - (1 if x in (2, 13) else 0), 'bone', 4 - j, 'tb')
    disc(g, 7.5, 7.5, 1.2, 'red', 2, 'deep')


# ----- thornhide


@art('thorn_bolt')
def _(g, P):
    for k, (x, y) in enumerate(((2, 9), (5, 2))):
        poly(g, [(x, y + 2.5), (x + 1.5, y), (x + 10, y + 4.5)], 'tan', None, 't%d' % k)
        _set(g, x + 4, y + 1, 'L_thornhide', 5, 'b%d' % k)
        _set(g, x + 6, y + 4, 'L_thornhide', 4, 'b%d' % k)
        line(g, x - 1, y + 2, x - 2, y + 3, 'L_thornhide', 3, 'tr%d' % k)


# ----- dawn order


@art('rejuvenate')
def _(g, P):
    poly(g, [(2, 14), (1, 7), (5, 2), (13, 1), (14, 9), (9, 13)], 'L_thornhide', None, 'leaf')
    line(g, 2, 14, 12, 3, 'leaf', 1, 'vein')
    for x0, y0 in ((5, 10), (8, 7)):
        line(g, x0, y0, x0 - 2, y0 - 3, 'leaf', 2, 'v2')
    for x, y in ((13, 12), (2, 2)):
        star(g, x, y, 2, .5, 4, 'white', -90, 's%d' % x)


@art('grasping_roots')
def _(g, P):
    for x in range(16):
        for y in (13, 14, 15):
            _set(g, x, y, 'bark', None, 'soil')
    for k, (x0, lean) in enumerate(((3, -1), (7.5, 0), (12, 1))):
        for i in range(10):
            t = i / 9
            x = x0 + lean * t * 2 + math.sin(t * 3 + k) * .8
            y = 13 - t * 10
            _set(g, x, y, 'wood', None, 'r%d' % k)
            if t < .6:
                _set(g, x + 1, y, 'wood', None, 'r%d' % k)
        _set(g, x0 + lean * 2 + (1 if lean >= 0 else -1), 2, 'wood', None, 'r%d' % k)
    for x, y in ((5, 6), (10, 4)):
        _set(g, x, y, 'leaf', 4, 'lf')


@art('swarm_of_wasps')
def _(g, P):
    grid(g, mirror("""
........
......D.
.......D
..WW.DDD
.WWWWDDD
.WWWWYYY
..WWWDDD
.....YYY
.....DDD
.....YYY
......DD
.......D
........
........
........
........"""), {'W': 'glass', 'D': ('dark', 2), 'Y': 'holy'}, 0, 1)


@art('barkskin')
def _(g, P):
    poly(g, [(7.5, .5), (14.5, 3), (13, 11), (7.5, 15.5), (2, 11), (.5, 3)], 'bark', None, 'b')
    for x0, y0, x1, y1 in ((5, 3, 4, 12), (8, 2, 8, 14), (11, 3, 11, 11)):
        line(g, x0, y0, x1, y1, 'bark', 1, 'grain')
    for x, y in ((0, 6), (15, 6), (3, 13), (12, 13), (7, 0)):
        _set(g, x, y, 'L_thornhide', 4, 'thorn')


@art('wildfire_seed')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 4.4) ** 2 + ((y - 10.5) / 4.8) ** 2 <= 1 and y >= 8:
                _set(g, x, y, 'wood', None, 'nut')
    for y in range(6, 9):
        for x in range(2, 14):
            if ((x - 7.5) / 5.6) ** 2 + ((y - 8) / 2.2) ** 2 <= 1:
                _set(g, x, y, 'bark', None, 'cap')
    poly(g, [(4, 6), (11, 6), (7.5, -0.5)], 'flame', None, 'fl')
    poly(g, [(6, 6), (9, 6), (7.5, 2)], 'holy', None, 'fl2')


@art('stag_spirit')
def _(g, P):
    grid(g, mirror("""
........
........
.BB.....
BBBB....
BBBBBBBB
.BBBBBBB
.BBBBBBB
.BBeBBBB
.BBBBBBB
..BBBJJJ
..BBJJJD
...BJJJJ
....BJJJ
.....BBB
........
........"""), {'B': 'rust', 'J': 'tan', 'e': ('dark', 1), 'D': ('dark', 1)})


@art('thornwall')
def _(g, P):
    for k, y0 in enumerate((5, 10)):
        for x in range(16):
            y = y0 + math.sin(x / 1.6 + k * 2) * 1.6
            _set(g, x, y, 'L_thornhide', None, 'v%d' % k)
            _set(g, x, y + 1, 'bark', None, 'v%d' % k)
            if x % 3 == 1:
                _set(g, x, y - 1, 'leaf', 5, 'th')
                _set(g, x + 1, y + 2, 'leaf', 4, 'th')


@art('storm_of_leaves')
def _(g, P):
    for k, (x, y, a) in enumerate(((3, 4, 30), (10, 3, -20), (6, 10, 70), (12, 11, 10))):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(x + ca * 3, y + sa * 3), (x - sa * 1.6, y + ca * 1.6), (x - ca * 3, y - sa * 3), (x + sa * 1.6, y - ca * 1.6)]
        poly(g, pts, 'L_thornhide', None, 'l%d' % k)
    for k, (y, x0, x1) in enumerate(((7, 1, 6), (14, 4, 10))):
        line(g, x0, y, x1, y, 'white', 3, 'w%d' % k)


@art('lifebloom')
def _(g, P):
    for k in range(5):
        a = math.radians(-90 + k * 72)
        disc(g, 7.5 + math.cos(a) * 3.8, 7 + math.sin(a) * 3.8, 2.8, 'rose', None, 'p%d' % k)
    disc(g, 7.5, 7, 2, 'holy', None, 'c')
    line(g, 7, 12, 7, 15, 'L_thornhide', None, 'stem')
    poly(g, [(7, 14), (2, 12), (5, 15)], 'L_thornhide', None, 'lf')


@art('earthquake')
def _(g, P):
    for x in range(16):
        for y in range(9, 16):
            _set(g, x, y, 'bark', None, 'ground')
    for k, x0 in enumerate((3, 8, 12)):
        zigzag(g, [(x0, 9), (x0 - 1, 11), (x0 + 1, 13), (x0, 15)], 'dark', 1, 'cr%d' % k)
    for k, (x, y, r) in enumerate(((3, 5, 1.6), (8, 3, 2), (13, 6, 1.4))):
        disc(g, x, y, r, 'stone', None, 'rk%d' % k)
    for x in (1, 6, 10, 15):
        _set(g, x, 8, 'stone', 3, 'dust')


@art('elder_stag')
def _(g, P):
    grid(g, mirror("""
A.......
A.A.....
AAA.A...
.AAAA...
...AA...
PP..PPPP
.PPPPPPP
..PPePPP
...PPPPP
....PPPP
....PPJJ
....PJJJ
.....JJD
......JJ
........
........"""), {'A': 'bone', 'P': 'tan', 'J': 'fur', 'e': ('leaf', 5), 'D': ('dark', 1)})


@art('smite')
def _(g, P):
    for k in range(8):
        a = math.radians(k * 45)
        line(g, 10 + math.cos(a) * 4.6, 5 + math.sin(a) * 4.6, 10 + math.cos(a) * 5.8, 5 + math.sin(a) * 5.8, 'holy', 4, 'r%d' % k)
    poly(g, [(7, 2), (13, 2), (13, 8), (7, 8)], 'holy', None, 'head')
    line(g, 7, 5, 13, 5, 'gold', 2, 'band')
    line(g, 9, 8, 2, 15, 'W', None, 'haft')
    line(g, 10, 8, 3, 15, 'W', None, 'haft')


@art('consecrate')
def _(g, P):
    for y in range(16):
        for x in range(16):
            v = ((x - 7.5) / 7.3) ** 2 + ((y - 11) / 3.6) ** 2
            if .6 <= v <= 1:
                _set(g, x, y, 'holy', None, 'ring')
    line(g, 7, 1, 7, 12, 'white', 5, 'x')
    line(g, 8, 1, 8, 12, 'holy', 4, 'x')
    line(g, 4, 4, 11, 4, 'white', 5, 'x2')
    for x, y in ((2, 6), (13, 6), (4, 1), (11, 1)):
        _set(g, x, y, 'holy', 5, 'mote')


@art('shield_of_dawn')
def _(g, P):
    disc(g, 7.5, 7.5, 7, 'gold', None, 'rim')
    disc(g, 7.5, 7.5, 5.4, 'white', None, 'field')
    star(g, 7.5, 7.5, 4.8, 2, 8, 'holy', -90, 'sun')
    disc(g, 7.5, 7.5, 1.6, 'flame', None, 'c')


@art('radiant_charge')
def _(g, P):
    for k, x0 in enumerate((1, 6)):
        for i in range(6):
            _set(g, x0 + i, 2 + i, 'holy', None, 'c%d' % k)
            _set(g, x0 + i + 1, 2 + i, 'holy', None, 'c%d' % k)
            _set(g, x0 + i, 13 - i, 'holy', None, 'c%d' % k)
            _set(g, x0 + i + 1, 13 - i, 'holy', None, 'c%d' % k)
    star(g, 13, 7.5, 3, .8, 4, 'white', -90, 'tip')


@art('judgment')
def _(g, P):
    for y in range(0, 12):
        for x in range(6, 10):
            _set(g, x, y, 'holy', 5 if x in (7, 8) else 4, 'beam')
    for x, y in ((5, 2), (10, 5), (5, 8), (10, 0)):
        _set(g, x, y, 'holy', 3, 'mote')
    star(g, 7.5, 12, 3.8, 1.4, 8, 'holy', -90, 'burst')
    for y in range(16):
        for x in range(16):
            v = ((x - 7.5) / 7.2) ** 2 + ((y - 13) / 2.4) ** 2
            if .55 <= v <= 1 and y >= 12:
                _set(g, x, y, 'gold', None, 'ring')
    _set(g, 7, 12, 'white', 5, '*')


@art('aura_of_valor')
def _(g, P):
    for k in range(12):
        a = math.radians(k * 30)
        line(g, 7.5 + math.cos(a) * 5, 6 + math.sin(a) * 5, 7.5 + math.cos(a) * 7, 6 + math.sin(a) * 7, 'holy', 3 + k % 2, 'r%d' % k)
    line(g, 7, 0, 7, 10, 'silver', 5, 'bl')
    line(g, 8, 0, 8, 10, 'silver', 3, 'bl')
    line(g, 4, 10, 11, 10, 'gold', None, 'guard')
    line(g, 7, 11, 7, 13, 'leather', None, 'grip')
    line(g, 8, 11, 8, 13, 'leather', None, 'grip')
    _set(g, 7, 14, 'gold', 4, 'pom')
    _set(g, 8, 14, 'gold', 3, 'pom')


@art('holy_lance')
def _(g, P):
    poly(g, [(15.4, 0.6), (11, 1.6), (1, 15), (14.4, 5)], 'holy', None, 'lance')
    line(g, 12, 2, 3, 13, 'white', 5, 'edge')
    for x, y in ((5, 4), (12, 11), (2, 9)):
        star(g, x, y, 1.6, .4, 4, 'white', -90, 's%d' % x)


@art('sanctuary_bell')
def _(g, P):
    grid(g, mirror("""
........
.......G
......GG
.....GGG
....GGGG
....GGGG
....GGGG
...GGGGG
...GGGGG
..GGGGGG
.GGGGGGG
.GGGGGGG
........
.......G
........
........"""), {})
    for k, r in enumerate((2.2, 4)):
        ringp(g, 7.5, 13, r - .7, r, 'holy', 5 - k, 'w%d' % k, 20, 160)


@art('sunfire')
def _(g, P):
    disc(g, 3.5, 7.5, 3.2, 'holy', None, 'sun')
    for k, (a, ln) in enumerate(((-30, 11), (-15, 12), (0, 12), (15, 12), (30, 11))):
        r = math.radians(a)
        line(g, 6 + math.cos(r) * 1, 7.5 + math.sin(r) * 1, 6 + math.cos(r) * ln * .85, 7.5 + math.sin(r) * ln * .85, 'flame' if k % 2 else 'holy', 4, 'ray%d' % k)
    _set(g, 2, 6, 'white', 5, '*')


@art('angel_ward')
def _(g, P):
    for side in (0, 1):
        h = Glyph()
        grid(h, """
................
................
Z...............
ZZ..............
ZZZ.............
.ZZZ............
ZZZZ............
.ZZZ............
..ZZ............
................""", {'Z': 'white'})
        if side:
            h.flip()
        g.over(h)
    poly(g, [(4, 2), (11, 2), (11, 8), (7.5, 13), (4, 8)], 'gold', None, 'sh')
    line(g, 7, 3, 7, 10, 'white', 5, 'x')
    line(g, 5, 5, 10, 5, 'white', 5, 'x2')
    ringp(g, 7.5, 0, 1.6, 2.6, 'holy', None, 'halo', 0, 180)


@art('dawnbreak')
def _(g, P):
    for k in range(7):
        a = math.radians(180 + k * 30)
        line(g, 7.5 + math.cos(a) * 5.4, 11 + math.sin(a) * 5.4, 7.5 + math.cos(a) * 7.6, 11 + math.sin(a) * 7.6, 'holy', 4, 'r%d' % k)
    for y in range(16):
        for x in range(16):
            if (x - 7.5) ** 2 + (y - 11) ** 2 <= 4.4 ** 2 and y <= 11:
                _set(g, x, y, 'holy', None, 'sun')
    for x in range(16):
        _set(g, x, 12, 'gold', 2, 'hz')
        _set(g, x, 13, 'L_dawn', 2, 'hz2')
        if x % 3 == 0:
            _set(g, x, 14, 'gold', 2, 'hz3')


@art('seraphic_form')
def _(g, P):
    ringp(g, 7.5, 2.5, 1.4, 2.4, 'holy', None, 'halo')
    for side in (0, 1):
        h = Glyph()
        grid(h, """
................
................
Z...............
ZZ..............
ZZZ.............
ZZZZ............
.ZZZZ...........
ZZZZZ...........
.ZZZZ...........
..ZZZ...........
ZZZZ............
.ZZ.............
................""", {'Z': 'white'})
        if side:
            h.flip()
        g.over(h)
    disc(g, 7.5, 6, 1.6, 'flesh', None, 'head')
    poly(g, [(5.5, 8), (10.5, 8), (11.5, 15.5), (4.5, 15.5)], 'L_dawn', None, 'robe')


# ----- gunwardens


@art('quickdraw')
def _(g, P):
    grid(g, """
................
................
................
.....SSSSSSSSS..
....WSSSSSSSSS..
...WWWWWW.......
..WWWWWWW.......
..WWWQQ.........
.WWWW.Q.........
.WWW............
WWWW............
WWW.............
................""", {'W': 'wood', 'S': 'iron', 'Q': 'L_gunwarden'}, 0, 1)
    star(g, 14, 4.5, 2.4, .8, 4, 'flame', -90, 'flash')


@art('fan_the_hammer')
def _(g, P):
    grid(g, """
................
................
................
................
................
................
....SSSSSSSS....
...SSCCCSSSS....
...WWCCCC.......
..WWWWWQ........
..WWWW.Q........
.WWWW...........
.WWW............
................""", {'W': 'wood', 'S': 'iron', 'C': 'L_gunwarden', 'Q': 'brass'}, -1, 2)
    for k, (x, y) in enumerate(((13, 3), (14, 7), (11, 1))):
        disc(g, x, y, 1, 'brass', None, 'b%d' % k)
        _set(g, x - 1.6, y + .6, 'flame', 4, 'fl%d' % k)


@art('explosive_round')
def _(g, P):
    star(g, 10, 6, 6, 2.6, 8, 'flame', -80, 'boom')
    disc(g, 10, 6, 2.2, 'holy', None, 'core')
    poly(g, [(1, 12), (4, 9), (7, 12), (4, 15)], 'brass', None, 'shell')
    poly(g, [(4, 9), (6, 7), (9, 10), (7, 12)], 'L_gunwarden', None, 'tip')


@art('steady_aim')
def _(g, P):
    for i in range(3):
        line(g, 1 + i * 0, 13 - i, 9 + i * 0, 5 - i, 'brass', None, 'tube')
    line(g, 1, 14, 8, 7, 'brass', 2, 'tube')
    ringp(g, 11, 4.5, 2.4, 3.6, 'L_gunwarden', None, 'lens')
    disc(g, 11, 4.5, 2.4, 'glass', None, 'glass')
    _set(g, 11, 4, 'red', 5, 'dot')
    line(g, 9, 4, 13, 4, 'dark', 2, 'cross')
    line(g, 11, 2, 11, 6, 'dark', 2, 'cross')
    _set(g, 11, 4, 'red', 5, 'dot2')


@art('piercing_shot')
def _(g, P):
    ringp(g, 6, 9.5, 3, 4.2, 'red', None, 'target', 60, 330)
    for i in range(9):
        _set(g, 1 + i, 14 - i, 'silver', 2 + i // 3, 'trail')
    for i in range(6):
        _set(g, 1 + i, 12 - i, 'silver', 2, 'trail2')
    poly(g, [(9, 4.6), (11.4, 7), (15.4, 0.6)], 'silver', None, 'bullet')
    _set(g, 12, 4, 'white', 5, '*')


@art('caltrops')
def _(g, P):
    star(g, 6.5, 7.5, 6.6, 1.6, 4, 'iron', -90, 'big')
    _set(g, 6, 2, 'silver', 5, 't')
    _set(g, 2, 7, 'silver', 5, 't')
    star(g, 12, 12.5, 3.2, 1, 4, 'iron', -45, 'small')
    for x, y in ((2, 14), (14, 3)):
        _set(g, x, y, 'red', 3, 'bl')


@art('turret')
def _(g, P):
    grid(g, """
................
................
.....QQQ........
....QQQQQBBBBBB.
...QQQQQQBBBBBBD
...QQQQQQBBBBBB.
...QQQQQQ.......
....QQQQ........
......W.........
.....WWW........
....W.W.W.......
...W..W..W......
..W...W...W.....
.W....W....W....
................
................""", {'Q': 'L_gunwarden', 'B': 'iron', 'W': 'wood', 'D': ('dark', 1)})
    _set(g, 5, 4, 'brass', 5, 'rivet')


@art('ricochet')
def _(g, P):
    zigzag(g, [(0, 3), (5, 12), (10, 4), (14, 11)], 'L_gunwarden', 4, 'path')
    for x, y in ((5, 13), (10, 3)):
        star(g, x, y, 2, .6, 4, 'holy', -45, 's%d' % x)
    orb(g, 14, 11, 1.6, 'silver', 'ball')


@art('smoke_and_powder')
def _(g, P):
    for cx, cy, r in ((10.5, 4.5, 3.4), (13, 7.5, 2.4), (8, 2.5, 2), (13.5, 2.5, 1.8)):
        disc(g, cx, cy, r, 'ash', None, 's')
    for i in range(16):
        t = i / 15
        x = 1.5 + t * 7.5
        y = 14 - t * 6 - math.sin(t * math.pi) * 2
        disc(g, x, y, .5 + t * 1.7, 'bone', None, 'horn')
    for t in (.35, .7):
        x = 1.5 + t * 7.5
        y = 14 - t * 6 - math.sin(t * math.pi) * 2
        _set(g, x, y, 'brass', 3, 'band')
        _set(g, x, y + 1, 'brass', 2, 'band')
    disc(g, 9.5, 7.6, 1.3, 'brass', None, 'cap')


@art('deadeye')
def _(g, P):
    grid(g, SKULL, {'B': 'bone', 'D': ('dark', 1)}, 0, 0)
    ringp(g, 7.5, 7.5, 6.4, 7.4, 'red', None, 'ring')
    for x0, y0, x1, y1 in ((7, 0, 7, 2), (8, 0, 8, 2), (7, 13, 7, 15), (8, 13, 8, 15), (0, 7, 2, 7), (13, 7, 15, 7)):
        line(g, x0, y0, x1, y1, 'red', 4, 'tick')


@art('powder_keg')
def _(g, P):
    for y in range(4, 16):
        for x in range(16):
            w = 5.2 + math.sin((y - 4) / 11 * math.pi) * 1.4
            if abs(x - 7.5) <= w:
                _set(g, x, y, 'wood', None, 'keg')
    for y in (6, 13):
        line(g, 1, y, 14, y, 'iron', None, 'hoop%d' % y)
    line(g, 7, 9, 8, 9, 'dark', 1, 'x')
    line(g, 6, 10, 9, 10, 'dark', 1, 'x')
    line(g, 9, 4, 11, 1, 'bone', 3, 'fuse')
    star(g, 12, 0.5, 2, .6, 4, 'flame', -90, 'spark')


@art('high_noon')
def _(g, P):
    for k in range(8):
        a = math.radians(k * 45)
        line(g, 7.5 + math.cos(a) * 6.2, 8.5 + math.sin(a) * 6.2, 7.5 + math.cos(a) * 7.6, 8.5 + math.sin(a) * 7.6, 'holy', 4, 'r%d' % k)
    disc(g, 7.5, 8.5, 5.6, 'brass', None, 'case')
    disc(g, 7.5, 8.5, 4.4, 'white', None, 'face')
    line(g, 7, 5, 7, 9, 'dark', 1, 'hand')
    line(g, 8, 5, 8, 9, 'dark', 2, 'hand')
    ringp(g, 7.5, 1.6, .6, 1.6, 'brass', None, 'bow')
    _set(g, 7, 9, 'red', 4, 'pin')


# ----- arcanum


@art('arcane_missile')
def _(g, P):
    for k, (x, y) in enumerate(((11, 3), (13, 8), (9, 12))):
        line(g, x - 7, y + 2, x - 1, y, 'L_arcanum', 3, 't%d' % k)
        orb(g, x, y, 1.8, 'arcane', 'o%d' % k)


@art('glyph_of_binding')
def _(g, P):
    ringp(g, 7.5, 7.5, 6.2, 7.3, 'L_arcanum', None, 'ring')
    ringp(g, 7.5, 7.5, 3, 3.8, 'L_arcanum', None, 'ring2')
    for k in range(4):
        a = math.radians(k * 90 + 45)
        _set(g, 7.5 + math.cos(a) * 5, 7.5 + math.sin(a) * 5, 'white', 5, 'g%d' % k)
    chainlinks(g, [(1 + i * 1.6, 1 + i * 1.6) for i in range(9)], 'iron', 'ch')


@art('transmute_blood')
def _(g, P):
    poly(g, [(1, 2), (15, 2), (8, 15)], 'L_arcanum', None, 'tri')
    poly(g, [(3.6, 3.6), (12.4, 3.6), (8, 12)], 'dark', 2, 'in')
    drop(g, 7.5, 7, 1.8, 'red', 'drop')
    for x, y in ((10, 9), (11, 7)):
        _set(g, x, y, 'pewter', 4, 'lead')


@art('mirror_image')
def _(g, P):
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 5) ** 2 + ((y - 6) / 5.8) ** 2 <= 1:
                _set(g, x, y, 'brass', None, 'frame')
            if ((x - 7.5) / 3.6) ** 2 + ((y - 6) / 4.4) ** 2 <= 1:
                _set(g, x, y, 'glass', None, 'glass')
    disc(g, 7.5, 4.6, 1.2, 'L_arcanum', 2, 'fig')
    line(g, 6, 6, 9, 9, 'L_arcanum', 2, 'fig')
    line(g, 9, 6, 6, 9, 'L_arcanum', 2, 'fig')
    line(g, 7, 12, 7, 15, 'brass', None, 'handle')
    line(g, 8, 12, 8, 15, 'brass', None, 'handle')
    _set(g, 6, 3, 'white', 5, 'gl')


@art('alchemical_flask')
def _(g, P):
    poly(g, [(6, 5), (10, 5), (14, 15), (2, 15)], 'glass', None, 'flask')
    poly(g, [(4.6, 10), (11.4, 10), (13, 14.6), (3, 14.6)], 'venom', None, 'liq')
    line(g, 6, 2, 6, 5, 'glass', None, 'neck')
    line(g, 9, 2, 9, 5, 'glass', None, 'neck')
    line(g, 6, 1, 9, 1, 'W', None, 'cork')
    for k, (x, y, r) in enumerate(((11, 1, 1), (13, 4, 1.4), (12, 7, .8))):
        ringp(g, x, y, r - .9, r, 'venom', None, 'b%d' % k)
    star(g, 4, 3, 1.6, .5, 4, 'flame', -90, 'spark')


@art('time_glyph')
def _(g, P):
    ringp(g, 7.5, 7.5, 5.8, 7.3, 'L_arcanum', None, 'ring')
    for k in range(12):
        a = math.radians(k * 30)
        _set(g, 7.5 + math.cos(a) * 6.5, 7.5 + math.sin(a) * 6.5, 'white', 5 if k % 3 == 0 else 3, 'tk')
    disc(g, 7.5, 7.5, 5.6, 'nightblue', 2, 'face')
    line(g, 7, 7, 7, 3, 'arcane', 5, 'h1')
    line(g, 8, 8, 11, 9, 'arcane', 4, 'h2')
    _set(g, 7, 7, 'white', 5, 'pin')


@art('chain_lightning')
def _(g, P):
    zigzag(g, [(2, 2), (6, 5), (4, 7), (9, 9), (7, 11), (13, 13)], 'arcane', 5, 'bolt')
    zigzag(g, [(3, 2), (7, 5), (5, 7), (10, 9), (8, 11), (14, 13)], 'L_arcanum', 3, 'bolt2')
    for k, (x, y) in enumerate(((2, 2), (9, 9), (13.5, 13.5))):
        orb(g, x, y, 1.4, 'white', 'o%d' % k)


@art('homunculus')
def _(g, P):
    disc(g, 7.5, 9.5, 6, 'glass', None, 'flask')
    line(g, 6, 1, 6, 4, 'glass', None, 'neck')
    line(g, 9, 1, 9, 4, 'glass', None, 'neck')
    line(g, 6, 0, 9, 0, 'brass', None, 'cap')
    disc(g, 7.5, 7.5, 1.8, 'L_arcanum', None, 'head')
    poly(g, [(5.5, 9), (10.5, 9), (10, 13), (6, 13)], 'L_arcanum', None, 'body')
    _set(g, 7, 7, 'holy', 5, 'e')
    _set(g, 8, 7, 'holy', 5, 'e')
    for x in range(3, 13):
        _set(g, x, 14, 'arcane', 2, 'fluid')


@art('philosophers_ward')
def _(g, P):
    ringp(g, 7.5, 8, 6.2, 7.4, 'gold', None, 'ring')
    poly(g, [(7.5, 1.6), (13.2, 11.4), (1.8, 11.4)], 'gold', None, 'tri')
    poly(g, [(7.5, 4), (11, 10.2), (4, 10.2)], 'dark', 2, 'in')
    pts = [(7.5 + math.cos(math.radians(k * 60)) * 2.4 + .5, 8 + math.sin(math.radians(k * 60)) * 2.4 + .5) for k in range(6)]
    poly(g, pts, 'red', None, 'stone')
    _set(g, 7, 7, 'white', 5, '*')


@art('starfall')
def _(g, P):
    for k, (x, y, r) in enumerate(((11, 11, 2.8), (5, 6, 2), (13, 3, 1.6))):
        line(g, x - 5, y - 5, x - 1, y - 1, 'L_arcanum', 3, 't%d' % k)
        star(g, x, y, r, r * .4, 4, 'holy', -90 + 45 * (k % 2), 's%d' % k)


@art('elemental_vial')
def _(g, P):
    poly(g, [(5, 6), (11, 6), (12, 15), (4, 15)], 'glass', None, 'vial')
    poly(g, [(5.6, 9), (8, 9), (8, 14.6), (4.6, 14.6)], 'flame', None, 'fire')
    poly(g, [(8, 9), (10.4, 9), (11.4, 14.6), (8, 14.6)], 'frostr', None, 'ice')
    line(g, 6, 3, 6, 6, 'glass', None, 'neck')
    line(g, 9, 3, 9, 6, 'glass', None, 'neck')
    line(g, 6, 2, 9, 2, 'W', None, 'cork')
    poly(g, [(1, 5), (3, 5), (2, 1)], 'flame', None, 'f')
    star(g, 13.5, 3, 1.8, .5, 4, 'white', -90, 'fr')


@art('magnum_opus')
def _(g, P):
    for i in range(80):
        t = i / 80
        a = math.radians(-60 + t * 330)
        r = 5.6
        w = 1.6 * (1 - t) + .7
        for j in (-.6, 0, .6):
            _set(g, 7.5 + math.cos(a) * (r + j * w), 7.5 + math.sin(a) * (r + j * w), 'L_arcanum', None, 'snake')
    disc(g, 7.5 + math.cos(math.radians(-60)) * 5.6, 7.5 + math.sin(math.radians(-60)) * 5.6, 2, 'L_arcanum', None, 'head')
    _set(g, 7.5 + math.cos(math.radians(-60)) * 5.6, 7.5 + math.sin(math.radians(-60)) * 5.6 - 1, 'holy', 5, 'eye')
    star(g, 7.5, 7.5, 2.6, 1, 4, 'gold', -90, 'core')


# ----- nightblades


@art('backstab')
def _(g, P):
    dagger(g, 7.5, 5, 7.5, 14, 'S', 'G', 'L')
    for x, y in ((5, 13), (10, 14), (4, 15), (11, 12)):
        _set(g, x, y, 'L_nightblade', 4, 'b')
    drop(g, 11, 9, 1, 'red', 'dr', False)


@art('shadow_dash')
def _(g, P):
    grid(g, """
................
..........DD....
..........DD....
........DDDD....
.......DDDDDD...
......D.DDD.D...
........DDD.....
.......DDDDD....
......DD...DD...
.....DD.....D...
....DD......D...
................""", {'D': 'L_nightblade'}, 1, 2)
    for k, y in enumerate((5, 8, 11)):
        line(g, 0, y, 4 - k, y, 'night', 4 - k % 2, 'sp%d' % k)


@art('poison_kiss')
def _(g, P):
    for k, (x, y) in enumerate(((2, 4), (4, 9))):
        line(g, x, y + 4, x + 8, y, 'silver', 4, 'd%d' % k)
        _set(g, x + 9, y, 'silver', 5, 'd%d' % k)
        _set(g, x - 1, y + 5, 'L_nightblade', 4, 'f%d' % k)
        _set(g, x, y + 5, 'L_nightblade', 3, 'f%d' % k)
        _set(g, x - 1, y + 4, 'L_nightblade', 3, 'f%d' % k)
    drop(g, 12, 6, 1.1, 'venom', 'v1', False)
    drop(g, 13, 13, 1.1, 'venom', 'v2', False)


@art('vanish')
def _(g, P):
    for cx, cy, r in ((5, 10, 3.4), (10, 9, 3.8), (7.5, 6, 3.2), (12, 12.5, 2.4), (3, 13, 2.2)):
        disc(g, cx, cy, r, 'smoke', None, 's')
    for x, y in ((7, 2), (12, 3), (3, 4)):
        _set(g, x, y, 'L_nightblade', 4, 'm')
    for x, y in ((6, 8), (9, 8)):
        _set(g, x, y, 'L_nightblade', 5, 'e')


@art('blade_flurry')
def _(g, P):
    for k in range(4):
        a = math.radians(k * 90 + 20)
        x0, y0 = 7.5 + math.cos(a) * 1.6, 7.5 + math.sin(a) * 1.6
        x1, y1 = 7.5 + math.cos(a) * 7.2, 7.5 + math.sin(a) * 7.2
        line(g, x0, y0, x1, y1, 'silver', 5, 'k%d' % k)
        b = a + math.radians(90)
        line(g, x0 + math.cos(b) * .9, y0 + math.sin(b) * .9, x1 + math.cos(b) * .4, y1 + math.sin(b) * .4, 'silver', 3, 'k%d' % k)
        ringp(g, 7.5, 7.5, 4.4, 5.2, 'L_nightblade', 3, 'arc%d' % k, (k * 90 + 40) % 360, (k * 90 + 80) % 360)
    disc(g, 7.5, 7.5, 1.4, 'red', None, 'c')


@art('garrote')
def _(g, P):
    ringp(g, 7.5, 6.5, 4.4, 5.4, 'silver', 4, 'wire', 160, 380 % 360)
    for i in range(10):
        _set(g, 3.2 + i * .9, 9.5 + math.sin(i / 9 * math.pi) * 1.6, 'silver', 4, 'wire2')
    for x in (1, 12):
        poly(g, [(x, 10), (x + 3, 10), (x + 3, 15), (x, 15)], 'wood', None, 'h%d' % x)
    for x, y in ((7, 13), (8, 14)):
        _set(g, x, y, 'red', 3, 'b')


@art('shadow_clone')
def _(g, P):
    for k, (dx, mat) in enumerate(((3, 'night'), (-2, 'L_nightblade'))):
        h = Glyph()
        poly(h, [(7.5, 1), (3, 8), (2, 16), (13, 16), (12, 8)], mat, None, 'hood')
        disc(h, 7.5, 7, 2.6, 'dark', 1, 'face')
        _set(h, 6.6, 7, 'red' if k else 'night', 5, 'e')
        _set(h, 8.6, 7, 'red' if k else 'night', 5, 'e')
        h.outline()
        g.over(h.shift(dx, 0))


@art('smoke_veil')
def _(g, P):
    for cx, cy, r in ((4.5, 9.5, 3.6), (8, 6, 4.4), (11.5, 9.5, 3.6), (8, 11.5, 3.2)):
        disc(g, cx, cy, r, 'night', None, 'c')
    for x in range(4, 12):
        y = 8.6 + abs(x - 7.5) * .3
        _set(g, x, y, 'L_nightblade', 5, 'lid')
    for x in (5, 8, 10):
        _set(g, x, 10, 'L_nightblade', 3, 'lash')


@art('throat_slit')
def _(g, P):
    ringp(g, 7.5, 2, 9, 10.4, 'red', None, 'slash', 40, 140)
    dagger(g, 4, 9, 12, 1, 'S', 'G', 'L')
    for x, y, n in ((5, 11, 2), (9, 12, 3)):
        line(g, x, y + 1, x, y + n, 'red', 2, 'dr%d' % x)


@art('deadly_poison')
def _(g, P):
    disc(g, 7.5, 10, 5, 'glass', None, 'vial')
    for y in range(8, 16):
        for x in range(16):
            if (x - 7.5) ** 2 + (y - 10) ** 2 <= 3.8 ** 2 and y >= 9:
                _set(g, x, y, 'venom', None, 'liq')
    line(g, 6, 2, 6, 5, 'glass', None, 'neck')
    line(g, 9, 2, 9, 5, 'glass', None, 'neck')
    line(g, 6, 1, 9, 1, 'L_nightblade', None, 'cork')
    grid(g, """
......BB........
.....BBBB.......
.....BDBD.......
......BB........""", {'B': 'bone', 'D': ('dark', 1)}, 1, 8)


@art('death_mark')
def _(g, P):
    grid(g, SKULL, {'B': 'bone', 'D': ('dark', 1)}, 0, 0)
    line(g, 1, 1, 14, 14, 'red', 4, 'x1')
    line(g, 2, 1, 15, 14, 'red', 3, 'x1')
    line(g, 14, 1, 1, 14, 'red', 4, 'x2')
    line(g, 15, 1, 2, 14, 'red', 3, 'x2')


@art('phantom')
def _(g, P):
    poly(g, [(7.5, .5), (2.5, 6), (2, 13), (4, 11.5), (5.5, 15), (7.5, 12.5), (9.5, 15), (11, 11.5), (13, 13), (12.5, 6)], 'L_nightblade', None, 'ghost')
    disc(g, 7.5, 6.5, 2.8, 'dark', 1, 'face')
    _set(g, 6.5, 6.5, 'arcane', 5, 'e')
    _set(g, 8.5, 6.5, 'arcane', 5, 'e')


# ----- bjornheim hold: the shieldbearers, skalds and runecasters of the fifth werewolf line
# materials: L_bjorn woad blue, A_bjorn bronze-amber, bear (honey-brown pelt), oak, pine, rune (woad light)
R['bear'] = ['#1c110b', '#38221a', '#5c3a28', '#85563a', '#b07a50', '#d9a678']
R['oak'] = ['#1a0f08', '#33200f', '#523417', '#734b22', '#966a32', '#bf9552']
R['pine'] = ['#07140f', '#0f2a1f', '#1a4730', '#2a6a44', '#4c9462', '#8cc79a']
R['rune'] = ['#0a1f3a', '#164a8a', '#2f8ae0', '#6ac8ff', '#b4ecff', '#ffffff']


@art('cleaving_stroke')
def _(g, P):
    # a bearded axe at the end of a sweeping blow; the arc is the cut left in the air
    line(g, 2, 14, 9, 7, 'oak', None, 'haft')
    line(g, 3, 14, 10, 7, 'oak', None, 'haft')
    poly(g, [(8, 4.5), (11, 1.5), (14.5, 2.5), (15, 6.5), (13, 10.5), (11.5, 8.5), (9.5, 8.5)], 'steel', None, 'head')
    line(g, 12, 2.5, 14, 4, 'steel', 5, 'edge')
    line(g, 14, 5, 13, 9, 'steel', 5, 'edge')
    ringp(g, 6, 8, 6.6, 7.6, 'rune', 4, 'arc', 300, 360)
    ringp(g, 6, 8, 6.6, 7.6, 'rune', 3, 'arc2', 0, 70)
    for x, y in ((1, 3), (3, 1)):
        _set(g, x, y, 'rune', 5, 'sp%d' % x)


@art('shield_wall')
def _(g, P):
    # a round shield with its boss, flanked by the edges of the shields beside it
    for sx in (-1, 1):
        disc(g, 7.5 + sx * 6.2, 8.5, 4.6, 'oak', None, 'side%d' % sx)
    disc(g, 7.5, 8, 6.4, 'bark', 2, 'rim')
    for y in range(16):
        for x in range(16):
            if math.hypot(x - 7, y - 7.5) <= 5.4:
                _set(g, x, y, 'L_bjorn', 3 if x < 8 else 2, 'face')
    line(g, 7.5, 3, 7.5, 13, 'A_bjorn', 3, 'cross')
    line(g, 2.5, 8, 12.5, 8, 'A_bjorn', 3, 'cross')
    disc(g, 7.5, 8, 2.0, 'A_bjorn', None, 'boss')
    _set(g, 6.5, 7, 'A_bjorn', 5, 'bosshi')


@art('thrown_axe')
def _(g, P):
    # a throwing axe spinning toward the right, three speed streaks behind it
    for y, x0, x1, t in ((4, 0, 3, 2), (8, 0, 5, 3), (12, 1, 4, 2)):
        line(g, x0, y, x1, y, 'rune', t, 'speed%d' % y)
    line(g, 4, 11, 10, 5, 'oak', None, 'haft')
    line(g, 5, 11, 11, 5, 'oak', None, 'haft')
    poly(g, [(9, 2), (13, 1), (15.5, 3.5), (14, 8.5), (11, 9), (11, 5)], 'steel', None, 'head')
    line(g, 13, 2, 15, 4, 'steel', 5, 'edge')
    line(g, 15, 5, 13, 8, 'steel', 5, 'edge')
    _set(g, 4, 12, 'A_bjorn', 4, 'pom')


@art('war_horn')
def _(g, P):
    # a curved war horn, bronze-banded, its bell on the right throwing sound waves
    n = 60
    for i in range(n + 1):
        t = i / n
        a = math.radians(165 - 150 * t)
        cx, cy = 8 + 6.4 * math.cos(a), 5.2 + 6.4 * math.sin(a)
        w = .6 + 3.2 * t ** 1.6
        for y in range(16):
            for x in range(16):
                if math.hypot(x + .5 - cx - .5, y + .5 - cy - .5) <= w / 2 + .35:
                    band = (.36 < t < .43) or (.68 < t < .75)
                    _set(g, x, y, 'A_bjorn' if band or t < .06 else 'bone', 3 if band else None, 'bandh' if band or t < .06 else 'horn')
    for r in (2.8, 4.6):
        ringp(g, 12.5, 3.5, r - .6, r + .2, 'rune', 4 if r < 3 else 3, 'wave%d' % r, 285, 350)


@art('ward_rune')
def _(g, P):
    # a carved standing stone with a glowing rune, a ring of light around it
    ringp(g, 7.5, 7.5, 6.0, 7.4, 'rune', 3, 'ring')
    for a in range(0, 360, 45):
        _set(g, 7.5 + math.cos(math.radians(a)) * 6.7, 7.5 + math.sin(math.radians(a)) * 6.7, 'rune', 5, 'rk%d' % a)
    disc(g, 7.5, 7.5, 5.0, 'iron', None, 'slab')
    disc(g, 7.5, 7.5, 3.9, 'iron', 2, 'slabin')
    line(g, 7.5, 4, 7.5, 11, 'rune', 4, 'stave')
    line(g, 7.5, 7, 5, 4.5, 'rune', 4, 'armL')
    line(g, 7.5, 7, 10, 4.5, 'rune', 4, 'armR')
    for x, y in ((7, 4), (7, 5), (7, 6)):
        _set(g, x, y, 'rune', 5, 'hot%d' % y)


@art('thunder_strike')
def _(g, P):
    # a woad storm cloud, the bolt that leaves it and the sparks where it lands
    for cx, cy, r in ((3.5, 4.8, 2.6), (7.5, 3.4, 3.4), (11.8, 4.6, 2.8)):
        disc(g, cx, cy, r, 'L_bjorn', 3, 'cloud')
    for x in range(1, 15):
        for y in range(5, 7):
            _set(g, x, y, 'L_bjorn', 3, 'cloud')
    for x in range(1, 15):
        _set(g, x, 6, 'L_bjorn', 2, 'cloudlow')
    for x, y in ((6, 1), (7, 1), (8, 1), (4, 3), (3, 3), (11, 3), (12, 3), (9, 2), (2, 4), (13, 4)):
        _set(g, x, y, 'L_bjorn', 4, 'cloudhi')
    poly(g, [(10.5, 6.8), (4, 11.5), (7.2, 11.5), (4.5, 15.8), (12.5, 9), (9, 9), (12, 6.8)], 'gold', None, 'bolt')
    for p in ((10, 7), (9, 8), (6, 11), (5, 13)):
        _set(g, p[0], p[1], 'gold', 5, 'bh%d' % p[0])
    for x, y in ((1, 13), (14, 14), (1, 10), (14, 11)):
        _set(g, x, y, 'gold', 4, 'sp%d' % x)


@art('bear_charge')
def _(g, P):
    # a bear's head at a full run, mouth open, the wind streaming behind it
    for y, x0, x1, t in ((4, 0, 4, 2), (8, 0, 3, 3), (12, 0, 4, 2)):
        line(g, x0, y, x1, y, 'rune', t, 'streak%d' % y)
    grid(g, """
................
.......BB.......
......BLBB......
.....BBBBBBBB...
....BBBBBBBBBB..
....BBBBBBBBBBB.
...BBBBBBeBBMMM.
...BBBBBBBBMMMMN
....BBBBBBBMMMMN
....BBBBBBBWDWWD
.....BBBBBBWDWD.
......BBBBBBBB..
.......BBBBBB...
""", {'B': 'bear', 'L': 'leather', 'M': 'oak', 'N': ('dark', 1), 'D': ('dark', 1), 'W': ('bone', 5), 'e': ('rune', 5)})


@art('honeyed_mead')
def _(g, P):
    # a bronze-banded tankard of golden mead, the foam running over its rim
    poly(g, [(3, 5), (11, 5), (10.5, 14.5), (3.5, 14.5)], 'oak', None, 'mug')
    line(g, 3.5, 7, 10.5, 7, 'A_bjorn', 4, 'band')
    line(g, 3.5, 12, 10.5, 12, 'A_bjorn', 3, 'band2')
    ringp(g, 12, 9.5, 1.8, 3.2, 'A_bjorn', None, 'handle', 270, 90)
    for x, y, r in ((4, 4, 1.4), (7, 3, 1.8), (10, 4, 1.4)):
        disc(g, x, y, r, 'bone', 5, 'foam')
    for y in (5, 6):
        for x in (4, 5, 6, 7):
            _set(g, x, y, 'gold', 4 - (y - 5), 'mead')
    line(g, 11, 5, 11, 7, 'gold', 4, 'drip')


@art('pine_bear')
def _(g, P):
    # a bear of the pines, walking in front of a spruce
    poly(g, [(5, 0.5), (8.5, 4.5), (7, 4.5), (10.5, 8.5), (8.5, 8.5), (11.5, 12), (-1, 12), (2.5, 8.5), (.5, 8.5), (3, 4.5), (1.5, 4.5)], 'pine', None, 'spruce')
    grid(g, """
................
................
................
................
................
................
..........BB....
.....BBBB.BBBB..
...BBBBBBBBBBBB.
..BBBBBBBBBBBBMM
..BBBBBBBBBBBMMN
..BBBBBBBBBBBBM.
..BBBBBBBBBBBB..
..BBBBBBBBBBBB..
..BBB.BBB..BBB.B
..BBB.BBB..BBB.B
""", {'B': 'bear', 'M': 'oak', 'N': ('dark', 1)}, 0, 0)
    _set(g, 12, 9, 'dark', 1, 'eye')
    for x in (4, 7, 11):
        _set(g, x, 8, 'bear', 5, 'furhi%d' % x)


@art('fenrirs_chain')
def _(g, P):
    # a ring of heavy chain closed around a glowing rune
    n = 10
    for k in range(n):
        a = math.radians(-90 + 360 * k / n)
        x, y = 7.5 + math.cos(a) * 5.6, 7.5 + math.sin(a) * 5.6
        if k % 2:
            disc(g, x, y, 1.4, 'silver', 4, 'lk%d' % k)
            _set(g, x, y, 'steel', 1, 'hole%d' % k)
        else:
            for dx, dy in ((-1, 0), (0, 0), (1, 0), (0, -1), (0, 1)):
                _set(g, x + dx, y + dy, 'silver', 5 if (dx, dy) in ((0, -1), (-1, 0)) else 3, 'ed%d' % k)
    disc(g, 7.5, 7.5, 2.8, 'dark', 1, 'seat')
    line(g, 7.5, 5.2, 7.5, 9.8, 'rune', 5, 'stave')
    line(g, 7.5, 7, 5.5, 5.4, 'rune', 5, 'armL')
    line(g, 7.5, 7, 9.5, 5.4, 'rune', 5, 'armR')


@art('valkyrie_spear')
def _(g, P):
    # a winged spear of light, point up: the wings are the Valkyrie's, the beam is what it pierces
    wing = [(7.2, 9.6), (3.4, 10), (.4, 7.4), (3, 7.6), (1.2, 4.8), (4.4, 6.2), (3.8, 3.4), (7.2, 6.8)]
    poly(g, wing, 'white', None, 'wingL')
    poly(g, [(15 - x, y) for x, y in wing], 'white', None, 'wingR')
    for x in (7, 8):
        line(g, x, 5, x, 15, 'oak', None, 'shaft')
    poly(g, [(7.5, 0), (10, 3.4), (8.9, 6), (6.1, 6), (5, 3.4)], 'rune', None, 'head')
    _set(g, 7, 2, 'white', 5, 'hi'); _set(g, 7, 3, 'white', 4, 'hi')
    for x, y in ((7, 15), (8, 15)):
        _set(g, x, y, 'A_bjorn', 4, 'cap')


@art('great_bear')
def _(g, P):
    # the colossal bear: pelt, rounded ears, a bronze brow-band, a woad rune on the brow and eyes that burn
    for cx in (3, 12):
        disc(g, cx, 3.3, 2.5, 'bear', None, 'ear%d' % cx)
        disc(g, cx, 3.6, 1.2, 'leather', 3, 'ein%d' % cx)
    disc(g, 7.5, 8.4, 6.6, 'bear', None, 'head')
    for x in range(3, 13):
        _set(g, x, 5, 'A_bjorn', 4 if x < 8 else 3, 'brow')
    for y in (2, 3, 4):
        _set(g, 7, y, 'rune', 5 if y == 3 else 4, 'rune%d' % y)
        _set(g, 8, y, 'rune', 3, 'runeb%d' % y)
    _set(g, 6, 3, 'rune', 4, 'runel'); _set(g, 9, 3, 'rune', 3, 'runer')
    for cx in (4.5, 10.5):
        _set(g, cx, 7, 'rune', 5, 'eye%d' % cx)
        _set(g, cx + (1 if cx < 8 else -1), 7, 'rune', 3, 'eyeb%d' % cx)
        _set(g, cx, 6, 'dark', 1, 'lid%d' % cx)
    for y in range(9, 15):
        for x in range(4, 12):
            if ((x - 7.5) / 3.6) ** 2 + ((y - 11.6) / 2.9) ** 2 <= 1:
                _set(g, x, y, 'bone', None, 'muzzle')
    for x, y in ((7, 10), (8, 10), (7, 11), (8, 11)):
        _set(g, x, y, 'dark', 1, 'nose')
    _set(g, 7, 12, 'dark', 1, 'mouth'); _set(g, 8, 12, 'dark', 1, 'mouth')
    _set(g, 5, 13, 'dark', 2, 'mouth2'); _set(g, 10, 13, 'dark', 2, 'mouth2')


def art_icon(a):
    hue = PACT_HUE[a['pact']] if a['line'] < 0 else LINES[LINE_KEYS[a['line']]]['dominant']
    im = plate(hue, a['kind'])
    g = Glyph()
    ART_DRAW[a['id']](g, None)
    g.outline()
    im.alpha_composite(g.render())
    return im


def arts_sheet(arts=None):
    arts = arts or parse_arts()
    missing = [a['id'] for a in arts if a['id'] not in ART_DRAW]
    assert not missing, missing
    rows = (len(arts) + 15) // 16
    sheet = Image.new('RGBA', (256, rows * 16))
    for i, a in enumerate(arts):
        sheet.alpha_composite(art_icon(a), ((i % 16) * 16, (i // 16) * 16))
    return sheet


# ------------------------------------------------------------------------------------- panels

def shade(c, f):
    """Scale a colour toward black (f<1) or white (f>1)."""
    c = rgb(c)[:3] if isinstance(c, str) else c
    if f <= 1:
        return tuple(int(v * f) for v in c)
    return tuple(int(v + (255 - v) * (f - 1)) for v in c)


def desat(c, f):
    c = rgb(c)[:3] if isinstance(c, str) else c
    m = sum(c) / 3
    return tuple(int(m + (v - m) * f) for v in c)


PANEL_STYLE = {
    1: dict(outline='#060207', lit='#4a2032', band='#2c1420', shade='#1a0a12', line='#b07a2c', linelit='#ecc060',
            inner='#0a0408', fill='#130a11', glow='#5a0e1c'),
    2: dict(outline='#060708', lit='#5a4a38', band='#3a2e22', shade='#241c14', line='#3c5c80', linelit='#7cb4e6',
            inner='#08090b', fill='#121417', glow='#24405c'),
    3: dict(outline='#080503', lit='#6e4630', band='#4c2e1e', shade='#301c12', line='#c8a070', linelit='#ecd0a0',
            inner='#0a0604', fill='#1a120d', glow='#5a3a14'),
}


def panel_tile(pact, style):
    """One 32x32 nine-slice panel: 8px corners, edges that repeat every 16px, a quiet centre."""
    s = dict(PANEL_STYLE[pact])
    s = {k: rgb(v)[:3] for k, v in s.items()}
    if style == 0:
        s['line'], s['linelit'] = shade(s['line'], .78), shade(s['linelit'], .8)
    if style == 1:
        s['line'], s['linelit'] = shade(s['linelit'], 1.0), shade(s['linelit'], 1.25)
        s['lit'], s['band'] = shade(s['lit'], 1.12), shade(s['band'], 1.1)
        s['inner'] = s['glow']
    elif style == 2:
        for k in s:
            s[k] = desat(shade(s[k], .72), .55)
    im = Image.new('RGBA', (32, 32))
    px = im.load()
    for y in range(32):
        for x in range(32):
            d = min(x, y, 31 - x, 31 - y)
            top_left = (y <= x and y <= 31 - x and y == d) or (x == d and x <= y and x <= 31 - y)
            top_left = (d == y and y <= 31 - x) or (d == x and x <= 31 - y)
            if d == 0:
                c = s['outline']
            elif d == 1:
                c = s['lit'] if top_left else s['shade']
            elif d == 2:
                c = s['linelit'] if top_left else s['line']
            elif d == 3:
                c = s['inner']
            else:
                c = s['fill']
            px[x, y] = c + (255,)
    # periodic edge motifs (period 16 along the edge, so tiles join)
    for i in range(8, 24):
        k = (i - 8) % 16
        if pact == 1 and k in (7, 8):
            # a gold bead on the band
            for x, y in ((i, 1), (i, 30), (1, i), (30, i)):
                px[x, y] = s['linelit'] + (255,)
        if pact == 2 and k in (3, 4, 11, 12):
            # bark grain notches and carved rune ticks
            for x, y in ((i, 1), (1, i)):
                px[x, y] = s['band'] + (255,)
            for x, y in ((i, 30), (30, i)):
                px[x, y] = shade(s['shade'], .8) + (255,)
        if pact == 2 and k == 8:
            for x, y in ((i, 1), (1, i), (i, 30), (30, i)):
                px[x, y] = s['linelit'] + (255,)
        if pact == 3:
            # running stitches over the line
            if k % 3 == 2:
                for x, y in ((i, 2), (2, i), (i, 29), (29, i)):
                    px[x, y] = s['band'] + (255,)
    # corner ornaments
    def put(x, y, c):
        for X, Y in ((x, y), (31 - x, y), (x, 31 - y), (31 - x, 31 - y)):
            px[X, Y] = c + (255,)
    if pact == 1:
        gold, goldlit, red, redlit = s['line'], s['linelit'], shade((200, 24, 48), .8 if style != 2 else .5), (255, 110, 110)
        if style == 2:
            redlit = desat(shade(redlit, .6), .5)
        for x, y in ((1, 1), (2, 1), (3, 1), (4, 1), (1, 2), (1, 3), (1, 4), (5, 2), (6, 3), (2, 5), (3, 6), (5, 1), (1, 5)):
            put(x, y, goldlit if x + y < 7 else gold)
        for x, y in ((2, 2), (3, 2), (2, 3), (3, 3), (4, 3), (3, 4), (4, 4)):
            put(x, y, red)
        put(2, 2, redlit)
        put(4, 4, shade(red, .7))
        put(6, 2, gold)
        put(2, 6, gold)
        put(7, 3, gold)
        put(3, 7, gold)
    elif pact == 2:
        bone, bonelit, bonedk = (190, 178, 150), (236, 228, 204), (120, 108, 86)
        if style == 2:
            bone, bonelit, bonedk = desat(shade(bone, .6), .5), desat(shade(bonelit, .6), .5), desat(shade(bonedk, .6), .5)
        claw = [(1, 1), (2, 1), (3, 1), (1, 2), (2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3),
                (2, 4), (3, 4), (4, 4), (5, 4), (6, 5), (5, 5), (4, 5), (7, 6), (6, 6), (5, 6)]
        for x, y in claw:
            put(x, y, bonelit if x + y < 5 else bone if x + y < 9 else bonedk)
        put(4, 1, s['outline'])
        put(1, 4, bone)
        put(1, 5, bonedk)
    else:
        brass, brasslit, brassdk = (166, 122, 50), (242, 216, 142), (100, 70, 30)
        if style == 2:
            brass, brasslit, brassdk = desat(shade(brass, .6), .5), desat(shade(brasslit, .6), .5), desat(shade(brassdk, .6), .5)
        for y in range(0, 8):
            for x in range(0, 8 - y):
                c = brasslit if (x == 1 or y == 1) else brass if x + y < 6 else brassdk
                if x == 0 or y == 0 or x + y == 7:
                    c = s['outline'] if x == 0 or y == 0 else brassdk
                put(x, y, c)
        put(2, 2, brasslit)
        put(3, 3, brassdk)
        put(3, 2, brass)
    return im


def panel_sheet(pact):
    sheet = Image.new('RGBA', (32, 96))
    for style in range(3):
        sheet.alpha_composite(panel_tile(pact, style), (0, style * 32))
    return sheet


def nine_slice(sheet, style, w, h):
    """Draw a panel the way UiKit.panel does, for review."""
    out = Image.new('RGBA', (w, h))
    v, c = style * 32, 8
    tile = lambda u, vv, ww, hh: sheet.crop((u, v + vv, u + ww, v + vv + hh))
    out.alpha_composite(tile(0, 0, c, c), (0, 0))
    out.alpha_composite(tile(32 - c, 0, c, c), (w - c, 0))
    out.alpha_composite(tile(0, 32 - c, c, c), (0, h - c))
    out.alpha_composite(tile(32 - c, 32 - c, c, c), (w - c, h - c))
    for xx in range(c, w - c, 16):
        ww = min(16, w - c - xx)
        out.alpha_composite(tile(c, 0, ww, c), (xx, 0))
        out.alpha_composite(tile(c, 32 - c, ww, c), (xx, h - c))
    for yy in range(c, h - c, 16):
        hh = min(16, h - c - yy)
        out.alpha_composite(tile(0, c, c, hh), (0, yy))
        out.alpha_composite(tile(32 - c, c, c, hh), (w - c, yy))
        for xx in range(c, w - c, 16):
            out.alpha_composite(tile(c, c, min(16, w - c - xx), hh), (xx, yy))
    return out


# ---------------------------------------------------------------------------------------- HUD

def hud_sheet(pact):
    """124x40 frame for the energy HUD and, at v=40, the 100x6 bar fill."""
    s = {k: rgb(v)[:3] for k, v in PANEL_STYLE[pact].items()}
    im = Image.new('RGBA', (128, 48))
    px = im.load()
    W, H = 124, 40
    for y in range(H):
        for x in range(W):
            d = min(x, y, W - 1 - x, H - 1 - y)
            tl = (d == y and y <= W - 1 - x) or (d == x and x <= H - 1 - y)
            if (x in (0, W - 1)) and (y in (0, H - 1)):
                continue
            c = s['outline'] if d == 0 else (s['lit'] if tl else s['shade']) if d == 1 else \
                (s['band'] if tl else shade(s['band'], .8)) if d == 2 else (s['linelit'] if tl else s['line']) if d == 3 else \
                s['inner'] if d == 4 else s['fill']
            px[x, y] = c + (255,)
    # the recessed trough of the bar
    for y in range(18, 26):
        for x in range(10, 112):
            edge = y in (18, 25) or x in (10, 111)
            c = s['outline'] if edge else (12, 8, 14)
            if not edge and y == 19:
                c = (20, 14, 22)
            px[x, y] = c + (255,)
    for x in range(21, 111, 10):
        px[x, 24] = (28, 20, 30, 255)
    for x in range(10, 112):
        px[x, 26] = shade(s['lit'], .9) + (255,)
    d = ImageDraw.Draw(im)
    if pact == 1:
        # a blood vial standing at the right end, and blood dripping from the frame
        glass, glasslit = (150, 120, 140), (230, 210, 220)
        d.rectangle((113, 6, 119, 30), fill=s['outline'])
        d.rectangle((114, 7, 118, 29), fill=(40, 14, 24))
        d.rectangle((114, 13, 118, 29), fill=(150, 18, 36))
        d.line([(114, 13), (114, 29)], fill=(220, 60, 70))
        d.line([(118, 13), (118, 29)], fill=(90, 8, 20))
        d.line([(115, 13), (117, 13)], fill=(255, 130, 120))
        d.line([(115, 8), (115, 27)], fill=glasslit) if False else None
        d.point((115, 9), fill=glasslit)
        d.point((115, 10), fill=glass)
        d.rectangle((113, 3, 119, 5), fill=s['line'])
        d.line([(113, 3), (119, 3)], fill=s['linelit'])
        d.rectangle((112, 31, 120, 33), fill=s['line'])
        d.line([(112, 31), (120, 31)], fill=s['linelit'])
        for x, ln in ((9, 3), (24, 2), (31, 3), (58, 1), (87, 2), (99, 3)):
            for k in range(ln + 1):
                px[x, 3 + k] = ((150, 18, 36) if k < ln else (226, 70, 76)) + (255,)
            px[x, 2] = (196, 40, 56, 255)
        for x in (113, 119):
            for k in range(3):
                px[x, 34 + k] = ((150, 18, 36) if k < 2 else (226, 70, 76)) + (255,)
        for x, y in ((6, 4), (4, 6)):
            px[x, y] = (210, 40, 56, 255)
    elif pact == 2:
        # a crescent moon at the right end and claw marks raked across the stone
        for y in range(4, 18):
            for x in range(110, 124):
                if (x - 117) ** 2 + (y - 10.5) ** 2 <= 5.4 ** 2 and (x - 119.5) ** 2 + (y - 9) ** 2 > 4.4 ** 2:
                    edge = (x - 117) ** 2 + (y - 10.5) ** 2 > 4.2 ** 2
                    px[x, y] = ((236, 244, 255) if edge and x < 117 else (170, 196, 236)) + (255,)
        for k in range(3):
            x0 = 112 + k * 3
            for i in range(14):
                x, y = x0 + i // 3, 21 + i
                if 0 <= x < 123 and y < 38:
                    px[x, y] = (4, 4, 6, 255)
                    px[x + 1, y] = (4, 4, 6, 255)
                    if y + 1 < 38:
                        px[x, y + 1] = (110, 116, 128, 255)
        for x, y in ((4, 30), (5, 31), (6, 32)):
            px[x, y] = (6, 6, 8, 255)
    else:
        # a brass pressure gauge at the right end, and rivets on the frame
        cx, cy = 117, 20
        for y in range(12, 29):
            for x in range(110, 124):
                r = math.hypot(x - cx, y - cy)
                if r <= 6.4:
                    c = (60, 40, 16) if r > 5.6 else (166, 122, 50) if r > 4.6 else (232, 220, 190)
                    if 4.6 < r <= 5.6 and (x - cx) + (y - cy) < 0:
                        c = (242, 216, 142)
                    px[x, y] = c + (255,)
        for a in range(-200, 30, 40):
            ra = math.radians(a)
            px[int(round(cx + math.cos(ra) * 3.6)), int(round(cy + math.sin(ra) * 3.6))] = (60, 40, 16, 255)
        d.line([(cx, cy), (cx + 3, cy - 2)], fill=(180, 30, 30))
        px[cx, cy] = (40, 28, 12, 255)
        for x, y in ((6, 6), (117, 6), (6, 32), (117, 32), (60, 2), (60, 36)):
            px[x, y] = (242, 216, 142, 255)
            px[x + 1, y + 1] = (100, 70, 30, 255)
    # the bar fill at v=40
    fills = {1: ['#ffb0a0', '#f04050', '#c81830', '#a01026', '#7a0a1c', '#4a0612'],
             2: ['#f0faff', '#b8dcff', '#8ac0f0', '#6aa4dc', '#4c84c0', '#2e5a8e'],
             3: ['#fff2c0', '#ffd070', '#f0a838', '#d88a22', '#b06a14', '#6e4008']}[pact]
    rnd = random.Random(pact)
    for y in range(6):
        for x in range(100):
            c = rgb(fills[y])[:3]
            if pact == 1 and y in (2, 3) and (x * 7 + y * 3) % 23 == 0:
                c = rgb(fills[0])[:3]
            if pact == 2 and (x + y * 2) % 12 == 0 and y < 4:
                c = rgb(fills[max(0, y - 1)])[:3]
            if pact == 3 and x % 10 == 9 and y > 0:
                c = shade(c, .78)
            px[x, 40 + y] = c + (255,)
    return im


# ---------------------------------------------------------------------------------- review art

JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'


class Font:
    """The game's bitmap font when the patched jar is around (review mocks only), else Pillow's."""

    def __init__(self):
        self.sheet = None
        try:
            import zipfile
            with zipfile.ZipFile(JAR) as jar:
                from io import BytesIO
                self.sheet = Image.open(BytesIO(jar.read('assets/minecraft/textures/font/ascii.png'))).convert('RGBA')
        except Exception:
            self.fallback = ImageFont.load_default()
        if self.sheet:
            self.widths = {}
            for code in range(256):
                cx, cy = (code % 16) * 8, (code // 16) * 8
                w = 0
                for x in range(8):
                    if any(self.sheet.getpixel((cx + x, cy + y))[3] for y in range(8)):
                        w = x + 1
                self.widths[code] = w + 1 if code != 32 else 4

    def width(self, text):
        if not self.sheet:
            return int(self.fallback.getlength(text))
        return sum(self.widths.get(ord(c), 6) for c in text)

    def draw(self, im, x, y, text, color, shadow=True):
        color = rgb(color)[:3] if isinstance(color, str) else color
        if not self.sheet:
            ImageDraw.Draw(im).text((x, y - 2), text, fill=color + (255,), font=self.fallback)
            return
        for pass_, (dx, col) in enumerate(((1, tuple(v // 4 for v in color)), (0, color))):
            if pass_ == 0 and not shadow:
                continue
            cx = x
            for ch in text:
                code = ord(ch) if ord(ch) < 256 else ord('?')
                gx, gy = (code % 16) * 8, (code // 16) * 8
                for j in range(8):
                    for i in range(8):
                        if self.sheet.getpixel((gx + i, gy + j))[3]:
                            X, Y = cx + i + dx, y + j + dx
                            if 0 <= X < im.width and 0 <= Y < im.height:
                                im.putpixel((X, Y), col + (255,))
                cx += self.widths.get(code, 6)

    def fit(self, text, w):
        while text and self.width(text) > w:
            text = text[:-1]
        return text


def up(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def card_mock(font, pact, arts, line, cols=2, cw=150, level=40):
    """The Art Library cards as ArtScreen draws them."""
    sheet = panel_sheet(pact)
    kind_c = {k: rgb(v)[:3] for k, v in KIND_HUE.items()}
    rows = (len(arts) + cols - 1) // cols
    out = Image.new('RGBA', (cols * (cw + 4) + 8, rows * 29 + 22), (9, 5, 18, 255))
    title = 'Pact arts' if line < 0 else LINES[LINE_KEYS[line]]['name'] + ' arts'
    font.draw(out, 4, 4, title, '#ac91a2' if line < 0 else LINES[LINE_KEYS[line]]['dominant'])
    for i, a in enumerate(arts):
        x, y = 4 + (i % cols) * (cw + 4), 16 + (i // cols) * 29
        open_ = i < len(arts) - 2
        hot = i == 1
        style = 1 if hot else 0 if open_ else 2
        out.alpha_composite(nine_slice(sheet, style, cw, 26), (x, y))
        for yy in range(y + 3, y + 23):
            out.putpixel((x + 3, yy), kind_c[a['kind']] + (255,))
        icon = art_icon(a)
        out.alpha_composite(icon, (x + 5, y + 5))
        if not open_:
            blend_rect(out, (x + 5, y + 5, x + 21, y + 21), 0xa0100a18)
        font.draw(out, x + 24, y + 4, font.fit(a['name'], cw - 30), '#ffe5b4' if open_ else '#7a6a7a', False)
        sub = (a.get('archetype', 'Pact') + ' \u2022 12 / 8s') if open_ else 'Blood Level 60'
        font.draw(out, x + 24, y + 15, font.fit(sub.replace('\u2022', '-'), cw - 28), '#ac91a2' if open_ else '#5a4a5a', False)
    return out


def hud_mock(font, pact):
    names = {1: ('Blood', '#ff6578'), 2: ('Fury', '#72dafa'), 3: ('Focus', '#ffbe5b')}
    sheet = hud_sheet(pact)
    out = Image.new('RGBA', (132, 46), (78, 104, 66, 255))
    for y in range(46):
        for x in range(132):
            if (x // 8 + y // 8) % 2:
                out.putpixel((x, y), (70, 96, 60, 255))
    out.alpha_composite(sheet.crop((0, 0, 124, 40)), (2, 2))
    out.alpha_composite(sheet.crop((0, 40, 72, 46)), (13, 21))
    name, col = names[pact]
    font.draw(out, 13, 10, name + '  72 / 100', '#ffe5b4')
    font.draw(out, 13, 29, 'Ready  /  3 SP', col)
    return out


def gallery_icons(font, path):
    arts = parse_arts()
    icons = icons_sheet()
    S = 3
    cell_w, cell_h = 16 * S + 92, 16 * S + 8
    cols = 8
    blocks = []
    head = lambda text: (text, None)
    entries = [head('BLOOD WEB  -  stat icons (minor)')]
    entries += [(n.replace('_', ' ').title(), icons.crop((i * 16, 0, i * 16 + 16, 16))) for i, n in enumerate(STATS)]
    entries += [head('notable variants (gilded)')]
    entries += [(n.replace('_', ' ').title(), icons.crop((i * 16, 32, i * 16 + 16, 48))) for i, n in enumerate(STATS)]
    entries += [head('keystones and the Origin')]
    entries += [(n, icons.crop((i * 16, 16, i * 16 + 16, 32))) for i, n in enumerate(KEYSTONES + ['Origin'])]
    groups = [(-1, 1), (-1, 2), (-1, 3)] + [(l, None) for l in range(len(LINE_KEYS))]
    for line, pact in groups:
        sel = [a for a in arts if a['line'] == line and (pact is None or a['pact'] == pact)]
        label = {1: 'vampire pact arts', 2: 'werewolf pact arts', 3: 'hunter pact arts'}[pact] if line < 0 else LINES[LINE_KEYS[line]]['name']
        entries += [head(label)]
        entries += [(a['name'], art_icon(a)) for a in sel]
    # lay out: headers start a new row
    rows, row = [], []
    for e in entries:
        if e[1] is None:
            if row:
                rows.append(row)
            rows.append([e])
            row = []
        else:
            row.append(e)
            if len(row) == cols:
                rows.append(row)
                row = []
    if row:
        rows.append(row)
    height = sum(14 if r[0][1] is None else cell_h for r in rows) + 8
    out = Image.new('RGBA', (cols * cell_w + 8, height), (14, 10, 20, 255))
    y = 4
    for r in rows:
        if r[0][1] is None:
            font.draw(out, 6, y + 3, r[0][0].upper(), '#e3ad66')
            y += 14
            continue
        for i, (name, im) in enumerate(r):
            x = 4 + i * cell_w
            out.alpha_composite(up(im, S), (x, y + 2))
            out.alpha_composite(im, (x + 16 * S + 4, y + 2))
            words, ln, lines = name.split(), '', []
            for w in words:
                if font.width((ln + ' ' + w).strip()) > cell_w - 16 * S - 8 and ln:
                    lines.append(ln)
                    ln = w
                else:
                    ln = (ln + ' ' + w).strip()
            lines.append(ln)
            for k, l in enumerate(lines[:3]):
                font.draw(out, x + 16 * S + 4, y + 20 + k * 9, l, '#d3c1bf', False)
        y += cell_h
    up(out, 2).save(path)


def gallery_web(font, path):
    panels = []
    titles = {1: 'BLOOD WEB - The Red Rite', 2: 'BLOOD WEB - Circle of the Moon', 3: "BLOOD WEB - The Hunter's Codex"}
    for p in (1, 2, 3):
        m = web_mock(p, 640, 520)
        bar = Image.new('RGBA', (640, 22), (16, 10, 24, 220))
        m.alpha_composite(bar, (0, 0))
        font.draw(m, 8, 7, titles[p], '#e3ad66')
        panels.append(m)
    out = Image.new('RGBA', (640 * 3 + 8, 520), (8, 5, 16, 255))
    for i, m in enumerate(panels):
        out.alpha_composite(m, (i * 644, 0))
    crops = [m.crop((170, 120, 470, 400)) for m in panels]
    zoom = Image.new('RGBA', (300 * 3 * 2 + 16, 280 * 2), (8, 5, 16, 255))
    for i, c in enumerate(crops):
        zoom.alpha_composite(up(c, 2), (i * 608, 0))
    final = Image.new('RGBA', (max(out.width, zoom.width), out.height + zoom.height + 4), (8, 5, 16, 255))
    final.alpha_composite(out, (0, 0))
    final.alpha_composite(zoom, (0, out.height + 4))
    final.save(path)


def gallery_panels(font, path):
    arts = parse_arts()
    blocks = []
    for p in (1, 2, 3):
        sheet = panel_sheet(p)
        left = Image.new('RGBA', (250, 126), (9, 5, 18, 255))
        left.alpha_composite(sheet, (0, 0))
        for s in range(3):
            left.alpha_composite(nine_slice(sheet, s, 70, 26), (40, s * 32 + 3))
        left.alpha_composite(hud_mock(font, p), (116, 0))
        pact_arts = [a for a in arts if a['pact'] == p and a['line'] < 0][:8]
        line = (p - 1) * 4 + 1
        own = [a for a in arts if a['line'] == line][:8]
        b = Image.new('RGBA', (250 + 2 * 316 + 8, 4 * 29 + 22), (9, 5, 18, 255))
        b.alpha_composite(left, (0, 0))
        b.alpha_composite(card_mock(font, p, pact_arts, -1), (254, 0))
        b.alpha_composite(card_mock(font, p, own, line), (254 + 316, 0))
        blocks.append(b)
    out = Image.new('RGBA', (blocks[0].width, sum(b.height + 8 for b in blocks)), (9, 5, 18, 255))
    for i, b in enumerate(blocks):
        out.alpha_composite(b, (0, i * (b.height + 8)))
    up(out, 2).save(path)


def review_sheets(font, folder):
    folder.mkdir(parents=True, exist_ok=True)
    icons = icons_sheet()
    arts = arts_sheet()
    # icons on dark, on a panel and next to vanilla effect icons
    vanilla = []
    try:
        import zipfile
        from io import BytesIO
        with zipfile.ZipFile(JAR) as jar:
            for n in sorted(x for x in jar.namelist() if x.startswith('assets/minecraft/textures/mob_effect/'))[:16]:
                vanilla.append(Image.open(BytesIO(jar.read(n))).convert('RGBA').crop((0, 0, 18, 18)))
    except Exception:
        pass
    for bgname, bg in (('dark', None), ('panel', 1)):
        canvas = Image.new('RGBA', (256 + 8, 48 + 192 + 40), (14, 10, 20, 255))
        if bg:
            canvas.alpha_composite(nine_slice(panel_sheet(bg), 0, canvas.width, canvas.height), (0, 0))
        canvas.alpha_composite(icons, (4, 4))
        canvas.alpha_composite(arts, (4, 56))
        for i, v in enumerate(vanilla):
            canvas.alpha_composite(v, (4 + i * 16, 56 + 196))
        canvas.save(folder / f'icons_1x_{bgname}.png')
        up(canvas, 4).save(folder / f'icons_4x_{bgname}.png')
    for p in (1, 2, 3):
        web_mock(p, 760, 560).save(folder / f'web_{p}.png')
        up(frames_sheet(p), 6).save(folder / f'frames_{p}.png')
    for p in (1, 2, 3):
        up(hud_mock(font, p), 4).save(folder / f'hud_{p}.png')


def main():
    out = {}
    (GUI / 'web').mkdir(parents=True, exist_ok=True)
    out['web/icons'] = icons_sheet()
    for p in (1, 2, 3):
        out[f'web/frames_{p}'] = frames_sheet(p)
        out[f'web/bg_{p}'] = BACKGROUNDS[p]().convert('RGBA')
        out[f'panel_{p}'] = panel_sheet(p)
        out[f'hud_{p}'] = hud_sheet(p)
    arts = parse_arts()
    out['arts'] = arts_sheet(arts)
    sizes = {'web/icons': (256, 48), 'arts': (256, (len(arts) + 15) // 16 * 16)}
    for p in (1, 2, 3):
        sizes.update({f'web/frames_{p}': (102, 80), f'web/bg_{p}': (512, 512), f'panel_{p}': (32, 96), f'hud_{p}': (128, 48)})
    for name, im in out.items():
        assert im.size == sizes[name], (name, im.size)
        im.save(GUI / (name + '.png'))
    font = Font()
    gallery = ROOT / 'docs/gallery'
    gallery_icons(font, gallery / 'ui-icons-0.3.png')
    gallery_web(font, gallery / 'ui-web-0.3.png')
    gallery_panels(font, gallery / 'ui-panels-0.3.png')
    if '--review' in sys.argv:
        review_sheets(font, Path(sys.argv[sys.argv.index('--review') + 1]))
    print(f'{len(out)} UI sheets, {len(arts)} art icons, galleries in docs/gallery')


if __name__ == '__main__':
    main()
