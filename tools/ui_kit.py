"""The Noctis GUI component kit (docs/UI.md): one hand-authored sheet per material, the same geometry in all four.

    python tools/ui_kit.py                 write textures/gui/ui/<skin>.png and the tooltip sprites
    python tools/ui_kit.py --sheet         also write docs/gallery/ui3-stylesheet.png and a mock (--mock PATH)
    python tools/ui_kit.py --check         fail if the committed PNGs differ from a fresh render

The colours are read from src/main/java/br/noctis/Skin.java (the one palette). The pixel art is the character grids below: every letter is a
role of the palette, never a colour. Deterministic, Pillow only, no noise, no anti-aliasing. The sheet layout is a contract with UiKit.java
(the Part table there): keep the two in step.
"""
import re
import sys
from pathlib import Path

from PIL import Image

import ui_portraits

ROOT = Path(__file__).resolve().parent.parent
GUI = ROOT / 'src/main/resources/assets/noctis/textures/gui'
SKIN_JAVA = ROOT / 'src/main/java/br/noctis/Skin.java'

FIELDS = ('outline dark body light surface grainLight grainDark well card cardTop metalDark metal metalLight '
          'jewelDark jewel jewelLight text bright muted faint').split()


def skins():
    src = SKIN_JAVA.read_text(encoding='utf-8')
    out = {}
    for m in re.finditer(r'new Skin\("(\w+)",(.*?)\);', src, re.S):
        vals = [int(v, 16) for v in re.findall(r'0x([0-9a-fA-F]{8})', m.group(2))]
        assert len(vals) == len(FIELDS), (m.group(1), len(vals))
        out[m.group(1)] = {f: ((v >> 16) & 255, (v >> 8) & 255, v & 255, (v >> 24) & 255) for f, v in zip(FIELDS, vals)}
    assert list(out) == ['mortal', 'vampire', 'werewolf', 'hunter'], list(out)
    return out


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


# ------------------------------------------------------------------ layout (mirrored in UiKit.Part)

SHEET = (128, 152)
WINDOW = (0, 0, 52, 10)          # u, v, size, border: centre 32x32
CREST = (54, 0, 13, 9)
MOTIF = (54, 12, 9, 5)           # the centre of a divider
CHECK_OFF = (54, 20, 9, 9)
CHECK_ON = (64, 20, 9, 9)
LOCK = (74, 20, 8, 10)
CLOSE = (84, 20, 7, 7)
SLOT = (94, 20, 18, 18)
CELLS = ['button', 'button_hover', 'button_down', 'button_off', 'button_primary', 'button_primary_hover',
         'card', 'card_hover', 'card_on', 'well', 'pane', 'tab', 'tooltip', 'chip', 'keycap', 'well_focus']
CELL, PITCH, CELLS_Y, BORDER = 22, 24, 54, 3


def cell_at(i):
    return (i % 5) * PITCH, CELLS_Y + (i // 5) * PITCH


# ------------------------------------------------------------------ components: 8x8 character grids
# Rows and columns 0-2 are the corner and edge, 3-4 the middle (stretched), 5-7 the far edge.
# o outline, H top highlight, L lit side, F face, S shaded side, . transparent

BUTTON = """
.oooooo.
oHHHHHHo
oLFFFFSo
oLFFFFSo
oLFFFFSo
oLFFFFSo
oSSSSSSo
.oooooo.
"""
BUTTON_DOWN = """
.oooooo.
oSSSSSSo
oSFFFFLo
oSFFFFLo
oSFFFFLo
oSFFFFLo
oFFFFFFo
.oooooo.
"""
BUTTON_OFF = """
.oooooo.
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
.oooooo.
"""
# a raised card: one light line at the top, one shade at the foot, no ornament
CARD = """
.oooooo.
oHHHHHHo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oSSSSSSo
.oooooo.
"""
# a recessed well: a 1px inner shadow at the top and left, a 1px lip below and right, no ornament
WELL = """
.SSSSSS.
SssssssH
SsFFFFFH
SsFFFFFH
SsFFFFFH
SsFFFFFH
SFFFFFFH
.HHHHHH.
"""
# the pane a tab strip opens: same face as the selected tab
PANE = """
.oooooo.
oHHHHHHo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
.oooooo.
"""
# the selected tab: an accent line on top, no bottom edge, so it runs into its pane
TAB = """
.oooooo.
oAAAAAAo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
"""
TOOLTIP = """
.oooooo.
oMMMMMMo
oMFFFFMo
oMFFFFMo
oMFFFFMo
oMFFFFMo
oMMMMMMo
.oooooo.
"""
CHIP = """
..oooo..
.oFFFFo.
oFFFFFFo
oFFFFFFo
oFFFFFFo
oFFFFFFo
.oFFFFo.
..oooo..
"""
KEYCAP = """
.oooooo.
oHHHHHHo
oFFFFFFo
oFFFFFFo
oFFFFFFo
oSSSSSSo
oSSSSSSo
.oooooo.
"""


def roles(k, kind):
    s = k
    if kind == 'button':
        return BUTTON, dict(o=s['outline'], H=s['light'], L=mix(s['body'], s['light'], .5), F=s['body'], S=s['dark'])
    if kind == 'button_hover':
        return BUTTON, dict(o=s['metal'], H=mix(s['light'], s['metalDark'], .7), L=s['light'], F=mix(s['body'], s['light'], .55), S=s['body'])
    if kind == 'button_down':
        return BUTTON_DOWN, dict(o=s['outline'], S=s['dark'], L=s['body'], F=mix(s['body'], s['dark'], .55))
    if kind == 'button_off':
        return BUTTON_OFF, dict(o=mix(s['surface'], s['body'], .9), F=mix(s['surface'], s['card'], .6))
    if kind == 'button_primary':
        return BUTTON, dict(o=s['metalDark'], H=mix(s['jewelDark'], s['jewel'], .75), L=mix(s['jewelDark'], s['jewel'], .3),
                            F=s['jewelDark'], S=mix(s['jewelDark'], s['outline'], .5))
    if kind == 'button_primary_hover':
        return BUTTON, dict(o=s['metalLight'], H=mix(s['jewel'], s['jewelLight'], .25), L=mix(s['jewelDark'], s['jewel'], .65),
                            F=mix(s['jewelDark'], s['jewel'], .4), S=s['jewelDark'])
    if kind == 'card':
        return CARD, dict(o=s['well'], H=s['cardTop'], F=s['card'], S=mix(s['card'], s['well'], .5))
    if kind == 'card_hover':
        return CARD, dict(o=s['well'], H=mix(s['cardTop'], s['metalDark'], .5), F=mix(s['card'], s['cardTop'], .45), S=s['card'])
    if kind == 'card_on':
        return CARD, dict(o=s['metal'], H=mix(s['cardTop'], s['metalDark'], .7), F=mix(s['card'], s['cardTop'], .6), S=s['card'])
    if kind == 'well':
        return WELL, dict(S=mix(s['well'], s['outline'], .65), s=mix(s['well'], s['outline'], .3), F=s['well'], H=s['card'])
    if kind == 'well_focus':
        return WELL, dict(S=s['metalDark'], s=mix(s['well'], s['outline'], .3), F=s['well'], H=s['metalDark'])
    if kind == 'pane':
        return PANE, dict(o=s['well'], H=s['cardTop'], F=s['card'])
    if kind == 'tab':
        return TAB, dict(o=s['well'], A=s['metalLight'], F=s['card'])
    if kind == 'tooltip':
        return TOOLTIP, dict(o=s['outline'], M=s['metalDark'], F=mix(s['well'], s['outline'], .25))
    if kind == 'chip':
        return CHIP, dict(o=s['cardTop'], F=mix(s['well'], s['card'], .5))
    if kind == 'keycap':
        return KEYCAP, dict(o=s['outline'], H=s['cardTop'], F=s['card'], S=mix(s['card'], s['outline'], .5))
    raise KeyError(kind)


def rows(text):
    return [r for r in text.strip('\n').split('\n')]


def paint(grid, key):
    g = rows(grid)
    w = max(len(r) for r in g)
    im = Image.new('RGBA', (w, len(g)))
    for y, r in enumerate(g):
        for x, ch in enumerate(r):
            if ch not in '. ':
                im.putpixel((x, y), key[ch])
    return im


def stretch(im, size):
    """An 8x8 component grid to a size x size cell: the two middle rows and columns repeat."""
    def src(i):
        if i < BORDER:
            return i
        if i >= size - BORDER:
            return 8 - (size - i)
        return BORDER + (i - BORDER) % 2
    out = Image.new('RGBA', (size, size))
    for y in range(size):
        for x in range(size):
            out.putpixel((x, y), im.getpixel((src(x), src(y))))
    return out


# ------------------------------------------------------------------ the window: the only ornate element
# The edge profile from the outside in, for the lit (top, left) and shaded (bottom, right) sides. Depth 0..9.
# o outline, L leather light, B leather body, D leather dark, R rule, r rule shaded, q groove, l groove lip, s inner shadow, S surface

PROFILE = {
    'mortal':   ('oLBBDRsSSS', 'oDBBDrSSSS'),
    'vampire':  ('oLBBDRsSSS', 'oDBBDrSSSS'),
    'werewolf': ('oLBBBqlsSS', 'oDBBBqlSSS'),
    'hunter':   ('oLBBDRsSSS', 'oDBBDrSSSS'),
}

# Top-left corner motif, laid over the profile ('.' keeps the profile, ' ' is transparent). Mirrored into the other three corners.
# H metal light, M metal, m metal dark, J jewel, x outline
CORNER = {
    # a four-point star on the turn of the rule
    'mortal': """
  ........
 .........
..........
.....H....
.....M....
...HMxMmm.
.....M....
.....m....
.....m....
..........
""",
    # a bookbinder's fleuron: a brass diamond on the turn of the thin rule, a dot of leather shadow in its heart
    'vampire': """
  ........
 .........
.....x....
....xHx...
...xHMMx..
..xHMxMmx.
...xMMmx..
....xmx...
.....x....
..........
""",
    # a square-cut chip of moon silver let into the carved groove
    'werewolf': """
   .......
  ........
 .........
...xxxxx..
...xHHHMx.
...xHxxMx.
...xHxxmx.
...xMMmmx.
....xxxx..
..........
""",
    # an aged brass corner plate with two rivets
    'hunter': """
  ........
 HHHHHHHHm
.HMMMMMMm.
.HMxMmmm..
.HMMmm....
.HMmmRRRRR
.HMm.R....
.HxM.R....
.HMm.R....
.mm..R....
""",
}

# the small mark on the middle of the top edge: a single ruby, a crescent, a rivet, a star
CREST_ART = {
    'mortal': """
.............
.....xxx.....
....xxHxx....
..xxxMJMxxx..
.xHMMJjJMMmx.
..xxxMdMxxx..
....xxmxx....
.....xxx.....
.............
""",
    'vampire': """
....xxxxx....
...xHHHMmx...
..xHxxxxxmx..
.xHxJjJJdxmx.
.xMxJJJJdxmx.
..xMxJddxmx..
...xMxdxmx...
....xMMmx....
.....xxx.....
""",
    'werewolf': """
.....xxxx....
...xxHHMMx...
..xHHMxxx....
..xHMx...JJ..
.xHMMx...Jj..
..xHMx.......
..xHMMxxxx...
...xxMMmmx...
.....xxxx....
""",
    'hunter': """
....xxxxx....
..xxHHHMMxx..
.xHHMxxxMMmx.
.xHMxJjJxMmx.
.xMMxJJJxmmx.
.xMMxdJdxmmx.
.xMmMxxxmmmx.
..xxmmmmmxx..
....xxxxx....
""",
}

MOTIF_ART = {
    'mortal': """
....M....
..MMJMM..
.mMJjJMm.
..MMJMM..
....m....
""",
    'vampire': """
....x....
..xMHMx..
.MHJjJMm.
..xMdMx..
....x....
""",
    'werewolf': """
...HHM...
..HMx....
..HM.....
..HMx....
...MMm...
""",
    'hunter': """
..xMMMx..
.xHHxxmx.
.MHxJxmm.
.xMxxmmx.
..xmmmx..
""",
}

# The grain of the window face: hand-placed marks on a 32x32 tile. + is the light step, - the dark one.
GRAIN = {
    # sparse dust
    'mortal': [(3, 4, '+'), (19, 2, '-'), (11, 11, '-'), (27, 14, '+'), (6, 21, '-'), (16, 26, '+'), (25, 28, '-')],
    # tooled leather: short paired flecks on the diagonal
    'vampire': [(2, 3, '+'), (3, 2, '+'), (10, 8, '-'), (11, 7, '-'), (21, 4, '+'), (27, 11, '-'), (28, 10, '-'), (15, 15, '+'), (16, 14, '+'),
                (5, 19, '-'), (6, 18, '-'), (24, 21, '+'), (25, 20, '+'), (12, 25, '-'), (30, 28, '+'), (2, 29, '+'), (19, 30, '-')],
    # slate: flat speckle and two short cleavage lines
    'werewolf': [(4, 3, '+'), (5, 3, '+'), (6, 3, '+'), (7, 4, '+'), (19, 6, '-'), (27, 2, '+'), (12, 12, '-'), (13, 12, '-'), (2, 16, '+'),
                 (22, 18, '+'), (23, 18, '+'), (24, 17, '+'), (25, 17, '+'), (9, 23, '-'), (17, 27, '+'), (29, 25, '-'), (30, 25, '-'), (4, 29, '-')],
    # walnut: long horizontal streaks
    'hunter': [(x, 3, '+') for x in range(2, 11)] + [(x, 4, '+') for x in range(11, 14)] + [(x, 9, '-') for x in range(17, 29)] +
              [(x, 15, '-') for x in range(0, 7)] + [(x, 14, '-') for x in range(29, 32)] + [(x, 20, '+') for x in range(12, 24)] +
              [(x, 26, '-') for x in range(5, 17)] + [(x, 29, '+') for x in range(21, 30)],
}


def window_roles(s):
    return dict(o=s['outline'], L=s['light'], B=s['body'], D=s['dark'], R=s['metal'], r=s['metalDark'], q=s['dark'], l=mix(s['body'], s['light'], .6),
                s=s['grainDark'], S=s['surface'], H=s['metalLight'], M=s['metal'], m=s['metalDark'], x=s['outline'], J=s['jewel'])


def window(name, s):
    _, _, size, b = WINDOW
    key = window_roles(s)
    lit, shade = PROFILE[name]
    im = Image.new('RGBA', (size, size))
    for y in range(size):
        for x in range(size):
            dt, dl, db, dr = y, x, size - 1 - y, size - 1 - x
            d = min(dt, dl, db, dr)
            if d >= b:
                im.putpixel((x, y), s['surface'])
                continue
            side_lit = d == dt or (d == dl and d != db)
            im.putpixel((x, y), key[(lit if side_lit else shade)[d]])
    for gx, gy, c in GRAIN[name]:
        im.putpixel((b + gx, b + gy), s['grainLight'] if c == '+' else s['grainDark'])
    corner = rows(CORNER[name])
    assert len(corner) == b and all(len(r) <= b for r in corner), name
    for y, row in enumerate(corner):
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            for X, Y in ((x, y), (size - 1 - x, y), (x, size - 1 - y), (size - 1 - x, size - 1 - y)):
                k = ch
                # light comes from the top left: the far corners take one step darker metal
                if (X > size // 2 or Y > size // 2) and ch in 'HM':
                    k = 'M' if ch == 'H' else ('M' if (X <= size // 2 or Y <= size // 2) else 'm')
                im.putpixel((X, Y), (0, 0, 0, 0) if ch == ' ' else key[k])
    return im


def small(text, s, size):
    key = dict(x=s['outline'], H=s['metalLight'], M=s['metal'], m=s['metalDark'], J=s['jewel'], j=s['jewelLight'], d=s['jewelDark'])
    im = paint(text, key)
    assert im.size[0] <= size[0] and im.size[1] <= size[1], (im.size, size)
    return im


# ------------------------------------------------------------------ glyphs

CHECK_OFF_ART = """
.SSSSSSS.
SFFFFFFFH
SFFFFFFFH
SFFFFFFFH
SFFFFFFFH
SFFFFFFFH
SFFFFFFFH
SFFFFFFFH
.HHHHHHH.
"""
CHECK_ON_ART = """
.SSSSSSS.
SFFFFFFFH
SFFFFFFAH
SFFFFFAaH
SAFFFAaFH
SaAFAaFFH
SFaAaFFFH
SFFaFFFFH
.HHHHHHH.
"""
LOCK_ART = """
..mMMm..
.mM..Mm.
.M....M.
.M....M.
HHHHHHMm
HMMxxMMm
HMMxxMMm
HMMMxMMm
MMMMMMmm
.mmmmmm.
"""
CLOSE_ART = """
H.....M
.H...M.
..H.M..
...M...
..M.m..
.M...m.
M.....m
"""


def slot(s):
    im = Image.new('RGBA', (18, 18), s['well'])
    dark, lip = mix(s['well'], s['outline'], .7), mix(s['cardTop'], s['light'], .6)
    for i in range(18):
        im.putpixel((i, 0), dark)
        im.putpixel((0, i), dark)
    for i in range(1, 18):
        im.putpixel((i, 17), lip)
        im.putpixel((17, i), lip)
    return im


def sheet(name, s):
    out = Image.new('RGBA', SHEET)
    out.paste(window(name, s), (WINDOW[0], WINDOW[1]))
    out.paste(small(CREST_ART[name], s, CREST[2:]), CREST[:2])
    out.paste(small(MOTIF_ART[name], s, MOTIF[2:]), MOTIF[:2])
    box = dict(S=mix(s['well'], s['outline'], .65), F=s['well'], H=s['cardTop'], A=s['metalLight'], a=s['metal'])
    out.paste(paint(CHECK_OFF_ART, box), CHECK_OFF[:2])
    out.paste(paint(CHECK_ON_ART, box), CHECK_ON[:2])
    glyph = dict(H=s['metalLight'], M=s['metal'], m=s['metalDark'], x=s['outline'])
    out.paste(paint(LOCK_ART, glyph), LOCK[:2])
    out.paste(paint(CLOSE_ART, glyph), CLOSE[:2])
    out.paste(slot(s), SLOT[:2])
    for i, kind in enumerate(CELLS):
        grid, key = roles(s, kind)
        out.paste(stretch(paint(grid, key), CELL), cell_at(i))
    return out


# ------------------------------------------------------------------ review

def nine(sh, u, v, size, b, w, h):
    """UiKit's nine-slice, for the style sheet and the mock."""
    out = Image.new('RGBA', (w, h))
    c = size - 2 * b

    def tile(x, y, tw, th):
        return sh.crop((u + x, v + y, u + x + tw, v + y + th))
    for dx, sx, cw in ((0, 0, b), (w - b, size - b, b)):
        for dy, sy, ch in ((0, 0, b), (h - b, size - b, b)):
            out.paste(tile(sx, sy, cw, ch), (dx, dy))
    for xx in range(b, w - b, c):
        ww = min(c, w - b - xx)
        out.paste(tile(b, 0, ww, b), (xx, 0))
        out.paste(tile(b, size - b, ww, b), (xx, h - b))
    for yy in range(b, h - b, c):
        hh = min(c, h - b - yy)
        out.paste(tile(0, b, b, hh), (0, yy))
        out.paste(tile(size - b, b, b, hh), (w - b, yy))
        for xx in range(b, w - b, c):
            out.paste(tile(b, b, min(c, w - b - xx), hh), (xx, yy))
    return out


def part(sh, kind, w, h):
    u, v = cell_at(CELLS.index(kind))
    return nine(sh, u, v, CELL, BORDER, w, h)


def win(sh, w, h, crest=True):
    u, v, size, b = WINDOW
    out = nine(sh, u, v, size, b, w, h)
    if crest:
        cu, cv, cw, ch = CREST
        out.alpha_composite(sh.crop((cu, cv, cu + cw, cv + ch)), ((w - cw) // 2, 0))
    return out


def icon(sh, part_):
    u, v, w, h = part_
    return sh.crop((u, v, u + w, v + h))


class Font:
    """The game's bitmap font from the patched jar when present."""

    def __init__(self):
        import io
        import zipfile
        self.sheet = None
        for jar in (ROOT / 'build/moddev/artifacts').glob('*merged.jar'):
            with zipfile.ZipFile(jar) as z:
                self.sheet = Image.open(io.BytesIO(z.read('assets/minecraft/textures/font/ascii.png'))).convert('RGBA')
            break
        self.w = {}
        if self.sheet:
            for code in range(128):
                cx, cy = (code % 16) * 8, (code // 16) * 8
                last = 0
                for x in range(8):
                    if any(self.sheet.getpixel((cx + x, cy + y))[3] for y in range(8)):
                        last = x + 1
                self.w[code] = last + 1 if code != 32 else 4

    def width(self, t):
        return sum(self.w.get(ord(c), 6) for c in t) if self.sheet else 6 * len(t)

    def draw(self, im, x, y, t, color):
        if not self.sheet:
            from PIL import ImageDraw
            ImageDraw.Draw(im).text((x, y - 2), t, fill=color)
            return
        for c in t:
            code = ord(c) if ord(c) < 128 else 63
            gx, gy = (code % 16) * 8, (code // 16) * 8
            for j in range(8):
                for i in range(8):
                    if self.sheet.getpixel((gx + i, gy + j))[3] and 0 <= x + i < im.width and 0 <= y + j < im.height:
                        im.putpixel((x + i, y + j), color)
            x += self.w.get(code, 6)


def style_panel(font, name, s):
    """Every component in every state on this material's window."""
    sh = sheet(name, s)
    W, H = 250, 236
    im = win(sh, W, H)

    def text(x, y, t, c='text'):
        font.draw(im, x, y, t, s[c])

    def place(p, x, y):
        im.alpha_composite(p, (x, y))
    text(14, 12, name.upper() + ' window', 'bright')
    d = icon(sh, MOTIF)
    for x in range(14, W - 14):
        im.putpixel((x, 24), mix(s['surface'], s['metalDark'], .8))
    place(d, (W - d.width) // 2, 22)
    # buttons
    x, y = 12, 32
    for kind, label, col in (('button', 'Button', 'text'), ('button_hover', 'Hover', 'bright'), ('button_down', 'Down', 'muted'),
                             ('button_off', 'Off', 'faint'), ('button_primary', 'Primary', 'bright')):
        w = 44
        place(part(sh, kind, w, 16), x, y)
        text(x + (w - font.width(label)) // 2, y + 4, label, col)
        x += w + 2
    # tabs and pane
    y = 54
    place(part(sh, 'pane', 226, 58), 12, y + 14)
    place(part(sh, 'tab', 48, 15), 14, y)
    text(14 + 9, y + 4, 'Sheet', 'bright')
    text(14 + 56, y + 4, 'Doctrine', 'muted')
    text(14 + 112, y + 4, 'Glyphs', 'muted')
    # rows on the pane: no border, a wash and a 2px bar
    wash = Image.new('RGBA', (100, 12), s['metalLight'][:3] + (34,))
    place(wash, 18, y + 33)
    for i in range(12):
        im.putpixel((18, y + 33 + i), s['metalLight'])
        im.putpixel((19, y + 33 + i), s['metal'])
    text(24, y + 21, 'List row', 'text')
    text(24, y + 35, 'Selected row', 'bright')
    text(24, y + 49, 'Hover row', 'text')
    place(part(sh, 'well', 104, 44), 128, y + 22)
    text(133, y + 27, 'Well: recessed', 'muted')
    place(part(sh, 'well', 94, 6), 133, y + 40)
    for i in range(62):
        for j in range(4):
            im.putpixel((134 + i, y + 41 + j), s['metalLight'] if j == 0 else s['metal'])
    place(part(sh, 'well_focus', 94, 14), 133, y + 49)
    text(137, y + 52, 'Search', 'faint')
    # cards
    y = 134
    for i, (kind, label) in enumerate((('card', 'Card'), ('card_hover', 'Hover'), ('card_on', 'Chosen'))):
        place(part(sh, kind, 72, 36), 12 + i * 77, y)
        text(19 + i * 77, y + 7, label, 'bright')
        text(19 + i * 77, y + 20, 'Body text', 'muted')
    # chips, keycaps, checks, slots, tooltip
    y = 176
    x = 12
    for label in ('40 energy', '12s'):
        w = font.width(label) + 10
        place(part(sh, 'chip', w, 13), x, y)
        text(x + 5, y + 3, label, 'text')
        x += w + 4
    for k in ('K', 'R', 'Esc'):
        w = max(10, font.width(k) + 5)
        place(part(sh, 'keycap', w, 11), x, y + 1)
        text(x + 3, y + 2, k, 'muted')
        x += w + 3
    for p in (CHECK_OFF, CHECK_ON, LOCK, CLOSE):
        place(icon(sh, p), x + 2, y + 2)
        x += p[2] + 6
    y = 194
    for i in range(3):
        place(icon(sh, SLOT), 12 + i * 18, y)
    place(part(sh, 'tooltip', 112, 26), 74, y - 2)
    text(80, y + 2, 'Tooltip title', 'bright')
    text(80, y + 12, 'and a second line', 'muted')
    for i, c in enumerate(('text', 'bright', 'muted', 'faint', 'metalLight')):
        text(12 + i * 46, 220, 'Aa ' + c.replace('metalLight', 'gold').replace('bright', 'hi'), c)
    return im


def style_sheet(path, scale=4):
    font, all_ = Font(), skins()
    panels = [style_panel(font, n, s) for n, s in all_.items()]
    W, H = panels[0].size
    out = Image.new('RGBA', (W * 2 + 24, H * 2 + 24), (58, 76, 58, 255))
    for i, p in enumerate(panels):
        out.alpha_composite(p, (8 + (i % 2) * (W + 8), 8 + (i // 2) * (H + 8)))
    out = out.resize((out.width * scale, out.height * scale), Image.NEAREST)
    out.convert('RGB').quantize(colors=200, dither=Image.Dither.NONE).save(path, optimize=True)


def mock(path, name='vampire', scale=3):
    """One real screen (the Path sheet) composed from the kit, to judge the hierarchy before converting code."""
    font, s = Font(), skins()[name]
    sh = sheet(name, s)
    W, H = 420, 250
    im = Image.new('RGBA', (W, H), (16, 10, 16, 255))

    def place(p, x, y):
        im.alpha_composite(p, (x, y))

    def text(x, y, t, c='text'):
        font.draw(im, x, y, t, s[c])
    place(win(sh, W - 12, H - 12), 6, 6)
    text(18, 17, 'The Path', 'bright')
    text(W - 20 - font.width('Renown 1500'), 17, 'Renown 1500', 'metalLight')
    place(part(sh, 'pane', W - 32, H - 58), 16, 44)
    x = 18
    for i, t in enumerate(('Sheet', 'Doctrine', 'Glyphs', 'Feats', 'Torment')):
        w = font.width(t) + 16
        if i == 0:
            place(part(sh, 'tab', w, 17), x, 29)
        text(x + 8, 33, t, 'bright' if i == 0 else 'muted')
        x += w + 2
    text(26, 54, 'Renown rank', 'metalLight')
    text(26, 68, 'Voivode', 'bright')
    text(180 - font.width('2140 earned'), 68, '2140 earned', 'muted')
    place(part(sh, 'well', 154, 6), 26, 80)
    for i in range(96):
        for j in range(4):
            im.putpixel((27 + i, 81 + j), s['metalLight'] if j == 0 else s['metal'])
    text(26, 90, '360 more for Elder', 'muted')
    text(26, 110, 'Your numbers', 'metalLight')
    for i, (n, v) in enumerate((('Power Level', '4,210'), ('Health', '46'), ('Damage a hit', '14.2'), ('Speed', '118%'), ('Blows turned', '37%'))):
        y = 124 + i * 12
        text(26, y, n, 'muted')
        text(180 - font.width(v), y, v, 'text')
    text(202, 54, 'Resonance', 'metalLight')
    for i, n in enumerate(('Blood', 'Hunt', 'Shadow', 'Warding')):
        y = 68 + i * 13
        text(202, y, n, 'text')
        for k in range(3):
            place(icon(sh, CHECK_ON if k < 3 - i else CHECK_OFF), 262 + k * 11, y - 1)
        text(300, y, '+4% health', 'muted')
    place(part(sh, 'card', 196, 46), 202, 126)
    text(210, 133, 'Sworn: Red Thirst', 'bright')
    text(210, 145, '+12% lifesteal', 'muted')
    text(210, 157, '-6% armour', 'muted')
    place(part(sh, 'button_primary', 84, 18), 314, 180)
    text(314 + (84 - font.width('Respec')) // 2, 185, 'Respec', 'bright')
    place(part(sh, 'button', 84, 18), 224, 180)
    text(224 + (84 - font.width('Wear title')) // 2, 185, 'Wear title', 'text')
    im.resize((W * scale, H * scale), Image.NEAREST).convert('RGB').save(path)


# ------------------------------------------------------------------ tooltips: the sprites of the vanilla tooltip renderer

TIP, TIP_B = 32, 13      # 9 pixels of empty margin (the renderer's), then the component's own 3 pixel border


def tooltip_sprites(s):
    back, frame = Image.new('RGBA', (TIP, TIP)), Image.new('RGBA', (TIP, TIP))
    lo, hi = 8, TIP - 9
    fill = mix(s['well'], s['outline'], .25)
    for y in range(lo, hi + 1):
        for x in range(lo, hi + 1):
            corner = x in (lo, hi) and y in (lo, hi)
            if corner:
                continue
            d = min(x - lo, y - lo, hi - x, hi - y)
            if d == 0:
                frame.putpixel((x, y), s['outline'])
            elif d == 1:
                frame.putpixel((x, y), s['metalDark'])
            back.putpixel((x, y), fill)
    return back, frame


# ------------------------------------------------------------------ Blood Web nodes: one quiet ring per state, the same geometry for all

def line_hues():
    src = (ROOT / 'src/main/java/br/noctis/Bloodline.java').read_text(encoding='utf-8')
    found = re.findall(r'new Line\("(\w+)",\s*"[^"]*",\s*"[^"]*",\s*0x([0-9a-fA-F]{6})', src)
    assert len(found) == 13, found
    return [(k, (int(h[0:2], 16), int(h[2:4], 16), int(h[4:], 16), 255)) for k, h in found]


def node(size, state, s, round_=False, accent=None, crown=False):
    """state 0 locked, 1 open, 2 taken. Outline, a lit rim two pixels wide, an inner line, a flat well."""
    im = Image.new('RGBA', (size, size))
    r = size / 2 - (2 if crown else .5)
    c = (size - 1) / 2
    cut = size // 4

    def depth(x, y):
        if round_:
            return int(r - ((x - c) ** 2 + (y - c) ** 2) ** .5 + .5) if (x - c) ** 2 + (y - c) ** 2 <= r * r else -1
        ex, ey = min(x, size - 1 - x), min(y, size - 1 - y)
        d = min(ex, ey, ex + ey - cut)
        return d
    rim_hi, rim_lo = {0: (s['cardTop'], s['card']), 1: (s['metal'], s['metalDark']), 2: (s['metalLight'], s['metal'])}[state]
    floor = s['well']
    if state == 2:
        floor = mix(s['well'], accent or s['jewelDark'], .35)
    inner = {0: s['well'], 1: accent or s['outline'], 2: accent or s['jewel']}[state]
    wide = 2 if size >= 26 else 1
    for y in range(size):
        for x in range(size):
            d = depth(x, y)
            if d < 0:
                continue
            if d == 0:
                col = s['outline']
            elif d <= wide:
                col = rim_hi if (x - c) + (y - c) < 0 else rim_lo
            elif d == wide + 1:
                col = inner
            else:
                col = floor
            im.putpixel((x, y), col)
    if crown:   # the keystone wears four small studs
        m = size // 2 - 1
        for px, py in ((m, 0), (m, size - 3), (0, m), (size - 3, m)):
            for y in range(3):
                for x in range(3):
                    edge = (x in (0, 2)) and (y in (0, 2))
                    if not edge:
                        im.putpixel((px + x, py + y), s['outline'])
            im.putpixel((px + 1, py + 1), rim_hi)
    return im


def seals(s, size, accent=None):
    out = Image.new('RGBA', (size * 3, size))
    for state in range(3):
        out.paste(node(size, state, s, accent=accent), (state * size, 0))
    return out


def web_outputs(all_):
    out = {}
    pacts = [all_['vampire'], all_['werewolf'], all_['hunter']]
    for p, s in enumerate(pacts, 1):
        frames = Image.new('RGBA', (102, 80))
        for state in range(3):
            frames.paste(node(20, state, s, round_=True), (state * 20, 0))
            frames.paste(node(26, state, s, round_=True), (state * 26, 20))
            frames.paste(node(34, state, s, round_=True, crown=True), (state * 34, 46))
        out[f'web/frames_{p}'] = frames
        out[f'web/seal_{p}'] = seals(s, 34)
        out[f'web/talent_{p}'] = seals(s, 20)
    hues = line_hues()
    for size, name in ((34, 'seal_lines'), (20, 'talent_lines')):
        sheet_ = Image.new('RGBA', (size * 3, size * len(hues)))
        for i, (key, hue) in enumerate(hues):
            pact = 1 if key == 'bjorn' else i // 4
            sheet_.paste(seals(pacts[pact], size, hue), (0, i * size))
        out[f'web/{name}'] = sheet_
    return out


def outputs():
    all_ = skins()
    out = {f'ui/{n}': sheet(n, s) for n, s in all_.items()}
    for n, s in all_.items():
        out[f'sprites/tooltip/{n}_background'], out[f'sprites/tooltip/{n}_frame'] = tooltip_sprites(s)
    out.update(web_outputs(all_))
    out['portraits'] = ui_portraits.sheet()
    return out


def main():
    check = '--check' in sys.argv
    bad = []
    for name, im in outputs().items():
        path = GUI / (name + '.png')
        if check:
            if not path.exists() or Image.open(path).convert('RGBA').tobytes() != im.convert('RGBA').tobytes():
                bad.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            im.save(path)
            if name.startswith('sprites/'):
                meta = ('{"gui":{"scaling":{"type":"nine_slice","width":%d,"height":%d,"border":%d%s}}}\n'
                        % (TIP, TIP, TIP_B, ',"stretch_inner":true' if name.endswith('_frame') else ''))
                path.with_name(path.name + '.mcmeta').write_text(meta, encoding='utf-8', newline='\n')
    if check:
        if bad:
            print('ui_kit: stale', bad)
            sys.exit(1)
        print('ui_kit: sheets match')
        return
    if '--sheet' in sys.argv:
        style_sheet(ROOT / 'docs/gallery/ui3-stylesheet.png')
    if '--mock' in sys.argv:
        mock(Path(sys.argv[sys.argv.index('--mock') + 1]))
    print('ui_kit: wrote', len(outputs()), 'sheets')


if __name__ == '__main__':
    main()
