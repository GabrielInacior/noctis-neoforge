"""Spawn egg portraits in vanilla 26.1's style (Epic 3, see docs/ICON_TEXTURES.md).

Vanilla 26.1 spawn eggs are not speckled eggs any more: every egg is an oval (12 x 14, rows 1..14) holding a small portrait of
the creature (pig: pink egg, snout; creeper: green egg, face; witch: hat brim sticking out of the egg), a one pixel outline in
the darkest tone of whatever it surrounds (lighter on the upper left, darkest on the lower right), light from the upper left and
a few cells of the skin texture. Big creatures (ghast, slime, magma cube) use a wider 14 x 16 egg; ears, horns, hat brims and wings
stick out of the oval.

This module is the template: one egg mask, one tone ramp, one outline rule, and 14 portrait archetypes (a head or a
mask, drawn from a few primitives). SPEC gives every creature its archetype, its two identity colours, a glow colour and a few
options, so no two portraits are the same drawing; the skin texture cells are placed from a hash of the id.

    arch   ghoul skull hood helm hound bat wraith spider golem fish vamp folk boss ... (see ARCH)
    colours base (the egg), accent (the second material: hood trim, ears, collar), glow (eyes, lure, flame)
"""
import colorsys
import zlib

from PIL import Image

SPAN = {1: (6, 9), 2: (5, 10), 3: (4, 11), 4: (3, 12), 5: (3, 12), 6: (2, 13), 7: (2, 13), 8: (2, 13), 9: (2, 13), 10: (2, 13),
        11: (2, 13), 12: (3, 12), 13: (4, 11), 14: (5, 10)}
BIG = {0: (6, 9), 1: (5, 10), 2: (4, 11), 3: (3, 12), 4: (3, 12), 5: (2, 13), 6: (2, 13), 7: (1, 14), 8: (1, 14), 9: (1, 14),
       10: (1, 14), 11: (1, 14), 12: (1, 14), 13: (2, 13), 14: (3, 12), 15: (5, 10)}


def mask(span):
    return {(x, y) for y, (a, b) in span.items() for x in range(a, b + 1)}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hsv_shift(c, dv, ds=0.0):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    s = max(0, min(1, s + ds))
    v = max(0, min(1, v + dv))
    return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, s, v))


def vmul(c, k, ds=0.1):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, min(1, s + ds), v * k))


def ramp(c):
    """light, base, mid, dark, outline (lit side), outline (shade side).  Darker tones get more saturated, lighter ones less,
    as in vanilla's ramps (pig: ffb9b5 f19e98 e6716f c6615a a64b4b 914040)."""
    return dict(h=hsv_shift(c, .13, -.12), l=hsv_shift(c, .07, -.06), m=c, d=hsv_shift(c, -.11, .06),
                D=hsv_shift(c, -.22, .1), o=vmul(c, .52), O=vmul(c, .42))


class Grid:
    def __init__(self, span):
        self.span = span
        self.cells = {p: 'b' for p in mask(span)}

    def put(self, x, y, ch, extra=False):
        if (x, y) in self.cells or extra:
            self.cells[(x, y)] = ch

    def x(self, x, y, ch):  # a cell outside the oval (ear, horn, brim, wing)
        self.cells[(x, y)] = ch

    def rect(self, x0, y0, x1, y1, ch, extra=False):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, ch, extra)

    def both(self, x, y, ch, extra=False):  # mirrored on the 16 wide box (x and 15 - x)
        self.put(x, y, ch, extra)
        self.put(15 - x, y, ch, extra)

    def xr(self, x0, y0, x1, y1, ch):
        self.rect(x0, y0, x1, y1, ch, True)

    def xb(self, x, y, ch):
        self.both(x, y, ch, True)


# ---- archetypes: each draws on a Grid g with options set o ---------------------------------------------------------

def eyes(g, y=7, glow=False, wide=False, ch='e'):
    gx = 4 if wide else 5
    for x in (gx, gx + 1, 14 - gx, 15 - gx):
        g.put(x, y, ch)
    if glow:
        g.put(gx + 1, y, 'g')
        g.put(14 - gx, y, 'g')


def mouth(g, kind, y=10):
    if kind == 'flat':
        g.rect(5, y, 10, y, 'm')
    elif kind == 'fang':
        g.rect(5, y, 10, y, 'm')
        g.put(5, y + 1, 't')
        g.put(10, y + 1, 't')
    elif kind == 'gape':
        g.rect(6, y, 9, y + 1, 'm')
    elif kind == 'teeth':
        g.rect(5, y, 10, y + 1, 'm')
        for x in (5, 7, 9):
            g.put(x, y, 't')
        for x in (6, 8, 10):
            g.put(x, y + 1, 't')
    elif kind == 'stitch':
        g.rect(5, y, 10, y, 'm')
        for x in (6, 8):
            g.put(x, y - 1, 'D')
            g.put(x, y + 1, 'D')
    elif kind == 'sneer':
        g.rect(5, y, 9, y, 'm')
        g.put(10, y - 1, 'm')
        g.put(9, y + 1, 't')


def a_ghoul(g, o):
    """bare undead head: brow, two eyes, a nose, a mouth, a collar or a cap."""
    if 'hat' in o:
        g.rect(4, 2, 11, 3, 'a')
        g.rect(3, 4, 12, 4, 'a')
        g.xr(2, 4, 2, 4, 'a')
        g.xr(13, 4, 13, 4, 'a')
        g.rect(5, 1, 10, 1, 'a')
    if 'brow' in o:
        g.rect(4, 6, 11, 6, 'd')
    eyes(g, 7, 'glow' in o, 'wide' in o)
    g.put(7, 8, 'd')
    g.put(8, 8, 'd')
    mouth(g, o.get('mouth', 'flat'))
    if 'collar' in o:
        g.rect(3, 12, 12, 12, 'a')
        g.rect(4, 13, 11, 13, 'a')
    if 'moss' in o:
        g.rect(3, 4, 6, 4, 'a')
        g.rect(4, 3, 5, 3, 'a')
        g.rect(11, 12, 12, 12, 'a')
    if 'scar' in o:
        g.put(9, 5, 'd')
        g.put(10, 6, 'd')
        g.put(10, 8, 'd')
    if 'frost' in o:
        for x, y in ((4, 4), (5, 4), (4, 5), (11, 11), (12, 10), (10, 12)):
            g.put(x, y, 'h')
    if 'bloat' in o:
        g.rect(4, 11, 11, 13, 'a')
        for x, y in ((6, 12), (9, 11), (8, 13)):
            g.put(x, y, 'd')


def a_skull(g, o):
    """bone face: black sockets, a nose notch and a row of teeth; hood or helm on top."""
    top = o.get('top')
    if top == 'hood':
        g.rect(4, 1, 11, 4, 'a', True)
        g.rect(3, 4, 4, 9, 'a')
        g.rect(11, 4, 12, 9, 'a')
        g.rect(4, 5, 11, 5, 'a')
        g.rect(2, 6, 2, 11, 'a')
        g.rect(13, 6, 13, 11, 'a')
    elif top == 'helm':
        g.rect(3, 2, 12, 5, 'a')
        g.rect(4, 1, 11, 1, 'a')
        g.put(7, 6, 'a')
        g.put(8, 6, 'a')
        g.xr(7, 0, 8, 0, 'g' if 'glow' in o else 'a')
    elif top == 'crest':
        g.rect(6, 2, 9, 3, 'a')
        g.rect(7, 4, 8, 5, 'a')
    gl = 'glow' in o
    g.rect(5, 6, 6, 8, 'm')
    g.rect(9, 6, 10, 8, 'm')
    if gl:
        g.put(6, 7, 'g')
        g.put(9, 7, 'g')
    g.put(7, 9, 'm')
    g.put(8, 9, 'm')
    g.rect(5, 11, 10, 11, 'm')
    for x in (6, 8, 10):
        g.put(x, 11, 'w')
    g.rect(5, 12, 10, 12, 'w' if 'jaw' not in o else 'd')
    if 'band' in o:  # a quiver strap or a sash
        for i in range(10):
            g.put(3 + i, 3 + i, 'a')
            g.put(4 + i, 3 + i, 'a')
    if 'crack' in o:
        g.put(11, 4, 'd')
        g.put(10, 5, 'd')
        g.put(10, 4, 'd')


def a_hood(g, o):
    """hood or cowl: cloth over the top and the sides, a dark opening with eyes, a robe below."""
    cl = 'b'
    g.rect(2, 1, 13, 5, cl, False)
    g.rect(3, 4, 12, 4, cl)
    g.rect(4, 5, 11, 10, 'm')
    g.rect(5, 4, 10, 4, 'm')
    for y in (6, 7, 8):
        g.put(3, y, cl)
        g.put(12, y, cl)
    g.rect(4, 10, 11, 10, 'm')
    if 'glow' in o or True:
        g.put(5, 7, 'g')
        g.put(6, 7, 'g')
        g.put(9, 7, 'g')
        g.put(10, 7, 'g')
    if 'mask' in o:  # a pale mask in the opening
        g.rect(5, 5, 10, 9, 'w')
        g.rect(5, 7, 6, 7, 'm')
        g.rect(9, 7, 10, 7, 'm')
        g.put(7, 9, 'm')
        g.put(8, 9, 'm')
    if 'beak' in o:  # plague doctor
        g.rect(7, 8, 8, 10, 'a')
        g.xr(7, 11, 8, 12, 'a')
        g.xr(7, 13, 7, 13, 'a')
    # robe collar and a trim line in the accent
    g.rect(3, 11, 12, 11, 'b')
    g.rect(3, 12, 12, 13, 'a')
    g.rect(4, 13, 11, 13, 'a')
    if 'trim' in o:
        g.rect(7, 11, 8, 13, 'A')
    if 'rope' in o:
        g.rect(3, 12, 12, 12, 'A')
    if 'cross' in o:
        g.rect(7, 12, 8, 13, 'A')
        g.rect(6, 12, 9, 12, 'A')
    if 'twig' in o:  # branches in the hood and leaf strands
        for x, y in ((4, 0), (6, 0), (9, 0), (11, 0), (5, 1), (10, 1)):
            g.xr(x, y, x, y, 'A')
        for y in (6, 8, 9):
            g.put(3, y, 'A')
            g.put(12, y, 'A')
    if 'point' in o:  # a tall pointed hood
        g.xr(7, 0, 8, 0, cl)
    if 'flame' in o:
        g.xr(7, 0, 8, 0, 'g')
        g.put(7, 1, 'g')
        g.put(8, 1, 'g')
    if 'brim' in o:  # a hat brim sticking out of the oval
        g.xr(1, 4, 14, 4, 'a')
        g.rect(2, 3, 13, 3, 'a')
        g.rect(5, 2, 10, 2, 'a')
        g.rect(5, 1, 10, 1, 'a')


def a_helm(g, o):
    """closed helm: crest, a visor slit with a glow, cheek plates and a gorget."""
    g.rect(3, 3, 12, 11, 'b')
    g.rect(4, 7, 11, 7, 'm')
    if 'glow' in o:
        g.put(5, 7, 'g')
        g.put(6, 7, 'g')
        g.put(9, 7, 'g')
        g.put(10, 7, 'g')
    g.rect(4, 8, 4, 11, 'd')
    g.rect(11, 8, 11, 11, 'D')
    for y in (9, 10, 11):
        g.put(7, y, 'd')
        g.put(8, y, 'd')
    g.rect(6, 9, 9, 9, 'm') if 'breath' in o else None
    if 'cross' in o:
        g.rect(7, 4, 8, 11, 'a')
        g.rect(5, 7, 10, 7, 'a')
        g.put(7, 7, 'm')
        g.put(8, 7, 'm')
    if 'crest' in o:
        g.rect(7, 1, 8, 5, 'a')
        g.put(7, 0, 'a', True)
    if 'plume' in o:
        g.xr(8, 0, 9, 1, 'a')
        g.xr(10, 1, 11, 2, 'a')
    if 'horns' in o:
        for x, y in ((2, 3), (1, 2), (1, 1), (0, 0)):
            g.xr(x, y, x, y, 'a')
            g.xr(15 - x, y, 15 - x, y, 'a')
        g.xr(2, 2, 2, 2, 'a')
        g.xr(13, 2, 13, 2, 'a')
    if 'gorget' in o:
        g.rect(3, 12, 12, 13, 'a')
    if 'apron' in o:
        g.rect(4, 12, 11, 13, 'a')
        g.put(6, 12, 'D')
        g.put(9, 13, 'D')
    g.rect(4, 12, 11, 12, 'd') if 'gorget' not in o and 'apron' not in o else None


def a_hound(g, o):
    """wolf head: ears out of the oval, a lighter snout, a dark nose."""
    ear = 'a' if 'darkear' not in o else 'd'
    g.xr(2, 1, 3, 3, ear)
    g.xr(12, 1, 13, 3, ear)
    g.xr(2, 0, 2, 0, ear) if 'tall' in o else None
    g.xr(13, 0, 13, 0, ear) if 'tall' in o else None
    g.put(4, 3, ear)
    g.put(11, 3, ear)
    g.put(3, 4, 'd')
    g.put(12, 4, 'D')
    for x in (5, 6, 9, 10):
        g.put(x, 7, 'e')
    g.put(6, 7, 'g')
    g.put(9, 7, 'g')
    g.rect(5, 9, 10, 12, 'a')
    g.rect(6, 8, 9, 8, 'a')
    g.rect(7, 9, 8, 9, 'k')
    g.rect(5, 12, 10, 12, 'A') if 'jaw' not in o else None
    if 'fang' in o:
        g.put(6, 11, 't')
        g.put(9, 11, 't')
    else:
        g.rect(7, 11, 8, 11, 'm')
    if 'scar' in o:
        g.put(10, 4, 'm')
        g.put(10, 5, 'm')
        g.put(9, 6, 'm')
    if 'crown' in o:
        g.xr(5, 0, 5, 0, 'g')
        g.xr(7, 0, 8, 0, 'g')
        g.xr(10, 0, 10, 0, 'g')
        g.rect(5, 1, 10, 1, 'g')
    if 'thorn' in o:
        for x, y in ((4, 4), (11, 4), (3, 8), (12, 8)):
            g.put(x, y, 'g')
    if 'frost' in o:
        for x, y in ((4, 4), (5, 4), (4, 5)):
            g.put(x, y, 'h')
    if 'tuft' in o:
        g.rect(3, 6, 4, 8, 'A')
        g.rect(11, 6, 12, 8, 'A')


def a_bat(g, o):
    """wings spread out of the oval, small ears, a face with fangs."""
    w = 'a'
    for y, (x0, x1) in {4: (1, 2), 5: (0, 2), 6: (0, 2), 7: (0, 2), 8: (1, 2), 9: (2, 2), 10: (2, 2)}.items():
        for x in range(x0, x1 + 1):
            g.x(x, y, w)
            g.x(15 - x, y, w)
    g.put(3, 6, 'a')
    g.put(12, 6, 'a')
    for x, y in ((1, 5), (1, 7), (14, 5), (14, 7)):
        g.cells.pop((x, y), None) if 'scallop' in o else None
    g.xr(3, 1, 4, 2, 'd')
    g.xr(11, 1, 12, 2, 'd')
    g.put(5, 3, 'd')
    g.put(10, 3, 'd')
    for x in (5, 6, 9, 10):
        g.put(x, 7, 'e')
    g.put(6, 7, 'g')
    g.put(9, 7, 'g')
    g.rect(7, 8, 8, 9, 'd')
    g.put(7, 9, 'm')
    g.put(8, 9, 'm')
    g.put(6, 10, 't')
    g.put(9, 10, 't')
    g.rect(7, 10, 8, 10, 'm')
    if 'feather' in o:
        for y in (8, 10, 12):
            g.put(3, y, 'A')
            g.put(12, y, 'A')
        g.xr(2, 11, 2, 11, 'a')
        g.xr(13, 11, 13, 11, 'a')
    if 'beak' in o:
        g.rect(7, 8, 8, 10, 'g')
        g.put(7, 11, 'g')
        g.put(8, 11, 'g')


def a_wraith(g, o):
    """pale spirit: bright hollow eyes, a long open mouth, a ragged lower edge."""
    for y, xs in {2: (6, 9), 3: (5, 10)}.items():
        g.rect(xs[0], y, xs[1], y, 'l')
    g.rect(4, 6, 6, 8, 'm')
    g.rect(9, 6, 11, 8, 'm')
    g.rect(5, 7, 6, 7, 'g')
    g.rect(9, 7, 10, 7, 'g')
    g.rect(7, 10, 8, 12, 'm')
    for x, y in ((3, 13), (6, 13), (9, 13), (12, 13), (4, 12), (11, 12)):
        g.cells.pop((x, y), None) if 'ragged' in o else None
    if 'ragged' in o:
        g.put(5, 12, 'd')
        g.put(10, 12, 'd')
        g.put(7, 13, 'd')
        g.put(8, 13, 'd')
    g.rect(4, 10, 5, 12, 'a')
    g.rect(10, 10, 11, 12, 'a')
    if 'halo' in o:
        g.xr(5, 0, 10, 0, 'g')
    if 'crack' in o:
        g.put(8, 3, 'a')
        g.put(7, 4, 'a')
        g.put(8, 5, 'a')
    if 'hood' in o:
        g.rect(3, 4, 3, 9, 'a')
        g.rect(12, 4, 12, 9, 'a')
        g.rect(4, 3, 11, 3, 'a')


def a_spider(g, o):
    """arthropod: a row of eyes, fangs, legs out of the oval."""
    for y in (5, 6, 7, 8):
        for x in (2, 13):
            pass
    legs = ((2, 4), (1, 5), (1, 6), (1, 8), (1, 9), (2, 10), (2, 12))
    for x, y in legs:
        g.xb(x, y, 'a')
    g.xb(0, 6, 'D')
    g.xb(0, 9, 'D')
    n = o.get('eyes', 4)
    pos = {2: ((6, 6), (9, 6)), 4: ((5, 6), (6, 7), (9, 7), (10, 6)), 6: ((5, 5), (6, 5), (5, 7), (6, 8), (9, 5), (10, 5), (9, 7), (10, 8)),
           8: ((5, 5), (6, 6), (7, 5), (8, 5), (9, 6), (10, 5), (5, 8), (10, 8))}[n]
    for x, y in pos:
        g.put(x, y, 'g')
    g.rect(7, 8, 8, 9, 'd')
    g.rect(5, 10, 6, 12, 'a')
    g.rect(9, 10, 10, 12, 'a')
    g.rect(7, 10, 8, 11, 'm')
    if 'web' in o:
        g.rect(4, 3, 11, 3, 'A')
        for x in (5, 7, 8, 10):
            g.put(x, 2, 'A')
    if 'abdomen' in o:  # a mark on the back, a spinneret
        g.rect(7, 12, 8, 13, 'g')
    if 'stinger' in o:
        g.xr(7, 0, 8, 0, 'a')
        g.xr(8, 0, 9, 0, 'g')
        g.xr(7, 1, 7, 1, 'a')
        g.put(8, 1, 'a')
    if 'shell' in o:
        g.rect(4, 3, 11, 3, 'a')
        g.rect(7, 3, 8, 13, 'D')
    if 'legs2' in o:
        g.xb(0, 11, 'D')


def a_golem(g, o):
    """block head: a heavy brow, square glowing eyes, a grille mouth, cracks."""
    g.rect(3, 5, 12, 6, 'd')
    g.rect(4, 6, 11, 6, 'm')
    g.rect(5, 7, 6, 8, 'g')
    g.rect(9, 7, 10, 8, 'g')
    g.rect(5, 7, 5, 7, 'm') if 'hollow' in o else None
    g.rect(7, 8, 8, 9, 'd')
    g.rect(5, 11, 10, 12, 'm')
    for x in (6, 8, 10):
        g.rect(x - 1, 11, x - 1, 12, 'D')
    if 'core' in o:
        g.rect(7, 12, 8, 13, 'g')
    if 'crack' in o:
        for x, y in ((4, 3), (5, 4), (4, 4)):
            g.put(x, y, 'm')
        for x, y in ((11, 9), (12, 10), (11, 10)):
            g.put(x, y, 'm')
    if 'horns' in o:
        for x, y in ((2, 3), (2, 2), (1, 1), (1, 0)):
            g.xb(x, y, 'a')
    if 'moss' in o:
        g.rect(3, 4, 6, 4, 'a')
        g.rect(9, 3, 11, 3, 'a')
    if 'stitch' in o:
        for y in range(2, 14, 2):
            g.put(7, y, 'D')
            g.put(8, y, 'D')
    if 'vein' in o:
        for x, y in ((4, 9), (4, 10), (5, 10), (11, 9), (12, 9), (11, 10), (6, 3), (7, 3), (9, 4), (10, 4)):
            g.put(x, y, 'a')
    if 'pad' in o:  # shoulder plates sticking out
        g.xb(1, 8, 'a')
        g.xb(1, 9, 'a')
        g.xb(2, 7, 'a')
    if 'bulge' in o:
        g.rect(3, 9, 12, 13, 'a')
        g.rect(7, 9, 8, 9, 'd')


def a_fish(g, o):
    """aquatic or amphibian: side eyes, a wide mouth, fins or a lure."""
    kind = o.get('kind', 'fish')
    if kind == 'angler':
        g.xr(7, 0, 8, 0, 'g')
        g.xr(7, 1, 7, 1, 'D')
        g.put(8, 2, 'D')
        g.put(7, 2, 'D')
        for x in (4, 5):
            g.put(x, 6, 'e')
        g.put(5, 6, 'g')
        g.put(10, 6, 'g')
        g.put(11, 6, 'e')
        g.rect(4, 9, 11, 11, 'm')
        for x in (4, 6, 8, 10):
            g.put(x, 9, 't')
        for x in (5, 7, 9, 11):
            g.put(x, 11, 't')
        g.xr(2, 8, 2, 9, 'a')
        g.xr(13, 8, 13, 9, 'a')
    elif kind == 'manta':
        for y, xs in {5: (1, 2), 6: (0, 2), 7: (0, 2), 8: (0, 1), 9: (1, 2)}.items():
            for x in range(xs[0], xs[1] + 1):
                g.x(x, y, 'a')
                g.x(15 - x, y, 'a')
        g.xr(7, 14, 8, 15, 'a')
        for x in (5, 10):
            g.put(x, 6, 'e')
            g.put(x + 1 if x == 5 else x - 1, 6, 'e')
        g.put(6, 6, 'g')
        g.put(9, 6, 'g')
        g.rect(5, 9, 10, 10, 'm')
        for x in (5, 7, 9):
            g.put(x, 9, 't')
        g.rect(6, 11, 9, 12, 'a')
        g.put(7, 3, 'a')
        g.put(8, 3, 'a')
    elif kind == 'toad':
        g.rect(3, 3, 5, 5, 'a')
        g.rect(10, 3, 12, 5, 'a')
        g.put(4, 4, 'g')
        g.put(11, 4, 'g')
        g.put(4, 3, 'e')
        g.put(11, 3, 'e')
        g.rect(4, 8, 11, 8, 'm')
        g.rect(5, 9, 10, 10, 'd')
        for x, y in ((6, 11), (9, 12), (7, 12), (5, 5), (10, 6)):
            g.put(x, y, 'g')
        g.rect(7, 6, 8, 6, 'D')
    elif kind == 'leech':
        for y in (3, 12):
            g.rect(3, y, 12, y, 'd')
        g.rect(4, 4, 11, 11, 'm')
        g.rect(5, 3, 10, 3, 'm')
        g.rect(5, 12, 10, 12, 'm')
        for x, y in ((5, 4), (7, 4), (9, 4), (4, 6), (11, 6), (4, 9), (11, 9), (5, 11), (7, 11), (9, 11), (6, 4), (10, 11)):
            g.put(x, y, 't')
        g.rect(6, 6, 9, 9, 'a')
        g.rect(7, 7, 8, 8, 'g')
    elif kind == 'drown':
        pass


def a_vamp(g, o):
    """pale face under slicked hair, red eyes, fangs, a high collar."""
    g.rect(4, 2, 11, 3, 'a')
    g.rect(3, 4, 12, 5, 'a')
    g.rect(5, 6, 6, 6, 'a')
    g.rect(9, 6, 10, 6, 'a')
    g.put(7, 5, 'b')
    g.put(8, 5, 'b')
    g.put(7, 6, 'b')
    g.put(8, 6, 'b')
    g.put(3, 6, 'a')
    g.put(12, 6, 'a')
    g.put(3, 7, 'a')
    g.put(12, 7, 'a')
    g.put(3, 8, 'a')
    g.put(12, 8, 'a')
    for x in (5, 6, 9, 10):
        g.put(x, 7, 'e')
    g.put(6, 7, 'g')
    g.put(9, 7, 'g')
    g.put(7, 8, 'd')
    g.put(8, 8, 'd')
    g.rect(6, 10, 9, 10, 'm')
    g.put(6, 11, 't')
    g.put(9, 11, 't')
    g.rect(3, 12, 12, 13, 'a')
    g.rect(6, 12, 9, 12, 'b')
    g.rect(7, 13, 8, 13, 'm')
    if 'crown' in o:
        g.xr(4, 0, 4, 0, 'g')
        g.xr(7, 0, 8, 0, 'g')
        g.xr(11, 0, 11, 0, 'g')
        g.rect(4, 1, 11, 1, 'g')
    if 'feral' in o:
        g.rect(5, 12, 5, 12, 'm')
        g.rect(10, 12, 10, 12, 'm')
        g.put(4, 4, 'D')
        g.put(11, 4, 'D')
        g.put(9, 9, 'D')
    if 'thorn' in o:
        g.xr(3, 1, 3, 2, 'g')
        g.xr(12, 1, 12, 2, 'g')
        g.xr(2, 0, 2, 0, 'g')
        g.xr(13, 0, 13, 0, 'g')
    if 'veil' in o:
        g.rect(4, 8, 11, 12, 'A')
        g.put(5, 8, 'A')


def a_wisp(g, o):
    """a glowing orb on a dark egg."""
    g.rect(5, 4, 10, 9, 'g')
    g.rect(6, 3, 9, 3, 'g')
    g.rect(6, 10, 9, 10, 'g')
    g.rect(7, 5, 8, 8, 'A')
    g.rect(6, 6, 6, 7, 'A')
    g.rect(9, 6, 9, 7, 'A')
    g.put(6, 6, 'g')
    for x, y in ((3, 12), (12, 12), (8, 12), (5, 13), (10, 13)):
        g.put(x, y, 'a')
    g.put(7, 6, 'e')
    g.put(9, 6, 'e')
    g.put(7, 8, 'm')
    g.put(8, 8, 'm')


def a_beetle(g, o):
    """a scarab or crystal beetle: a horn, a split shell."""
    g.xr(7, 0, 8, 0, 'a')
    g.rect(7, 1, 8, 4, 'a')
    g.rect(4, 5, 11, 6, 'd')
    g.put(5, 6, 'g')
    g.put(10, 6, 'g')
    g.rect(7, 7, 8, 13, 'D')
    g.rect(3, 8, 6, 12, 'a')
    g.rect(9, 8, 12, 12, 'a')
    for x, y in ((4, 9), (5, 11), (10, 9), (11, 11)):
        g.put(x, y, 'A')
    g.xb(2, 5, 'D')
    g.xb(1, 8, 'D')
    g.xb(1, 11, 'D')


def a_crystal(g, o):
    """faceted crystal creature: a spire, facet lines, a bright core."""
    g.xr(7, 0, 8, 0, 'a')
    g.rect(7, 1, 8, 2, 'a')
    g.xr(4, 1, 4, 2, 'a')
    g.xr(11, 1, 11, 2, 'a')
    for i in range(6):
        g.put(3 + i, 3 + i, 'h')
        g.put(12 - i, 3 + i, 'D')
    g.rect(5, 6, 6, 7, 'm')
    g.rect(9, 6, 10, 7, 'm')
    g.put(6, 6, 'g')
    g.put(9, 6, 'g')
    g.rect(7, 9, 8, 11, 'A')
    g.put(7, 10, 'g')


def a_moth(g, o):
    """big patterned wings with an eye spot, antennae, a small body."""
    for y, xs in {2: (1, 3), 3: (0, 3), 4: (0, 2), 5: (0, 2), 6: (0, 2), 7: (0, 2), 8: (0, 2), 9: (1, 2), 10: (1, 3), 11: (2, 3)}.items():
        for x in range(xs[0], xs[1] + 1):
            g.x(x, y, 'a')
            g.x(15 - x, y, 'a')
    g.xb(2, 1, 'D')
    g.put(3, 5, 'g')
    g.put(12, 5, 'g')
    g.xb(1, 5, 'g')
    g.rect(6, 3, 9, 4, 'd')
    g.rect(7, 5, 8, 12, 'D')
    g.put(7, 5, 'g')
    g.put(8, 5, 'g')
    g.put(6, 4, 'e')
    g.put(9, 4, 'e')
    g.xr(6, 0, 6, 0, 'D')
    g.xr(9, 0, 9, 0, 'D')


def a_bird(g, o):
    """crow or harpy: a beak, a round eye, head feathers, wings folded at the sides."""
    g.rect(4, 4, 11, 5, 'd')
    for y in (7, 8, 9):
        g.xb(2, y, 'a')
        g.xb(1, y + 1, 'a') if y < 9 else None
    g.xb(1, 8, 'D')
    g.rect(5, 6, 6, 7, 'e')
    g.rect(9, 6, 10, 7, 'e')
    g.put(5, 6, 'g')
    g.put(10, 6, 'g')
    g.rect(7, 7, 8, 8, 'g')
    g.rect(7, 9, 8, 10, 'g')
    g.put(7, 11, 'g')
    if 'long' in o:
        g.rect(7, 11, 8, 12, 'g')
        g.put(7, 13, 'g')
    g.rect(4, 10, 6, 13, 'd')
    g.rect(9, 10, 11, 13, 'd')
    if 'crest' in o and 'long' in o:
        g.xr(5, 0, 6, 0, 'a')
        g.xr(8, 0, 10, 0, 'a')
        g.put(5, 1, 'A')
        g.put(10, 1, 'A')
        g.put(7, 1, 'A')
    elif 'crest' in o:
        g.xr(6, 0, 6, 1, 'a')
        g.xr(8, 0, 8, 0, 'a')
        g.xr(10, 1, 10, 1, 'a')


ARCH = dict(ghoul=a_ghoul, skull=a_skull, hood=a_hood, helm=a_helm, hound=a_hound, bat=a_bat, wraith=a_wraith, spider=a_spider,
            golem=a_golem, fish=a_fish, vamp=a_vamp, wisp=a_wisp, beetle=a_beetle, crystal=a_crystal, moth=a_moth, bird=a_bird)


def folk(g, o):
    """a villager-style face under the faction's headgear; the tunic in the faction colour below."""
    hat = o['hat']
    g.rect(3, 4, 12, 9, 's')  # skin
    g.rect(4, 3, 11, 3, 's')
    for x in (5, 6, 9, 10):
        g.put(x, 7, 'e')
    g.put(7, 8, 'S')
    g.put(8, 8, 'S')
    g.put(7, 9, 'S')
    g.put(8, 9, 'S')
    g.rect(6, 11, 9, 11, 'm') if False else None
    g.rect(3, 10, 12, 13, 'b')
    g.rect(4, 13, 11, 13, 'b')
    g.rect(6, 10, 9, 10, 'S')
    if 'beard' in o:
        g.rect(4, 9, 11, 10, 'a')
        g.rect(6, 9, 9, 9, 'S')
    g.put(6, 10, 'm') if 'beard' not in o else None
    g.put(9, 10, 'm') if 'beard' not in o else None
    g.rect(5, 10, 10, 10, 'S') if 'beard' not in o else None
    if hat == 'bat':  # Vesper: swept hair and a high collar with points
        g.rect(4, 2, 11, 3, 'a')
        g.rect(3, 4, 4, 5, 'a')
        g.rect(11, 4, 12, 5, 'a')
        g.xr(3, 1, 3, 2, 'a')
        g.xr(12, 1, 12, 2, 'a')
        g.rect(3, 10, 4, 11, 'a')
        g.rect(11, 10, 12, 11, 'a')
        g.rect(6, 11, 9, 13, 'a')
    elif hat == 'fur':  # Frostfang: a fur hood
        g.rect(4, 2, 11, 3, 'a')
        g.rect(3, 4, 12, 5, 'a')
        g.rect(3, 6, 3, 9, 'a')
        g.rect(12, 6, 12, 9, 'a')
        g.rect(3, 10, 12, 10, 'A')
        g.put(5, 4, 'A')
        g.put(9, 3, 'A')
    elif hat == 'sun':  # Dawn: a helm with a sun disc
        g.rect(3, 3, 12, 5, 'a')
        g.rect(4, 2, 11, 2, 'a')
        g.rect(7, 1, 8, 1, 'g')
        g.xr(7, 0, 8, 0, 'g')
        g.put(7, 4, 'g')
        g.put(8, 4, 'g')
        g.rect(3, 6, 3, 9, 'a')
        g.rect(12, 6, 12, 9, 'a')
    elif hat == 'thorn':  # Thorns: a crown of thorns
        g.rect(4, 3, 11, 3, 'a')
        for x in (4, 6, 9, 11):
            g.xr(x, 1, x, 2, 'a')
        g.rect(5, 2, 10, 2, 'D')
    elif hat == 'veil':  # Pale Dynasty: a long veil
        g.rect(3, 2, 12, 5, 'a')
        g.rect(3, 6, 4, 11, 'a')
        g.rect(11, 6, 12, 11, 'a')
        g.rect(6, 1, 9, 1, 'a')
    elif hat == 'horn':  # Cinder: curled horns
        g.rect(4, 3, 11, 3, 'D')
        for x, y in ((3, 3), (2, 2), (2, 1), (1, 0)):
            g.xb(x, y, 'a')
        g.rect(4, 2, 11, 2, 'D')
    elif hat == 'ears':  # Ashen: wolf ears and a pelt
        g.rect(4, 3, 11, 3, 'a')
        g.xr(2, 1, 3, 3, 'a')
        g.xr(12, 1, 13, 3, 'a')
        g.rect(3, 4, 12, 4, 'a')
    elif hat == 'cowl':  # Penitent: a cowl and a rope
        g.rect(3, 2, 12, 5, 'a')
        g.rect(3, 6, 3, 9, 'a')
        g.rect(12, 6, 12, 9, 'a')
        g.rect(6, 1, 9, 1, 'a')
        g.rect(3, 12, 12, 12, 'A')
    elif hat == 'horned':  # Bjornheim: a horned iron helm
        g.rect(3, 3, 12, 5, 'a')
        g.rect(4, 2, 11, 2, 'a')
        g.rect(7, 5, 8, 7, 'a')
        for x, y in ((2, 3), (1, 2), (1, 1), (1, 0)):
            g.xb(x, y, 'W')
        g.xb(2, 2, 'W')
        g.rect(3, 6, 3, 8, 'a')
        g.rect(12, 6, 12, 8, 'a')


def boss(g, o):
    """bosses: the big oval (14 x 16), a crown or a silhouette of their own."""
    k = o['k']
    cx = 7
    if k == 'seraph':  # a halo, a pale face of three eyes, hanging feathers
        g.xr(4, 0, 11, 0, 'g')
        g.put(5, 1, 'g')
        g.put(10, 1, 'g')
        g.rect(4, 3, 11, 3, 'a')
        g.rect(5, 4, 5, 5, 'a')
        g.rect(10, 4, 10, 5, 'a')
        g.rect(4, 6, 6, 7, 'm')
        g.rect(9, 6, 11, 7, 'm')
        g.put(5, 6, 'g')
        g.put(10, 6, 'g')
        g.rect(7, 9, 8, 10, 'm')
        g.put(7, 9, 'g')
        g.put(8, 9, 'g')
        for x in range(3, 13, 2):
            g.rect(x, 12, x, 14, 'a')
        g.rect(6, 12, 9, 12, 'a')
        g.rect(2, 8, 2, 11, 'a')
        g.rect(13, 8, 13, 11, 'a')
    elif k == 'maren':  # a vampire countess in a spiked crown
        a_vamp(g, dict(crown=1))
        g.rect(3, 13, 12, 14, 'a')
        g.rect(6, 13, 9, 13, 'g')
    elif k == 'hrodulf':
        a_hound(g, dict(crown=1, frost=1, tall=1, scar=1))
    elif k == 'aldric':  # a gold crested great helm
        a_helm(g, dict(crest=1, glow=1, cross=1, gorget=1))
        g.rect(3, 13, 12, 14, 'g')
    elif k == 'gorged':  # a vast maw
        g.rect(3, 3, 12, 4, 'd')
        g.rect(4, 5, 5, 6, 'e')
        g.rect(10, 5, 11, 6, 'e')
        g.put(5, 5, 'g')
        g.put(10, 5, 'g')
        g.rect(3, 8, 12, 12, 'm')
        for x in range(4, 12, 2):
            g.put(x, 8, 't')
            g.put(x + 1, 12, 't')
        g.rect(6, 9, 9, 11, 'a')
        g.rect(7, 10, 8, 10, 'g')
    elif k == 'fenrath':
        a_hound(g, dict(tall=1, fang=1, scar=1, tuft=1))
    elif k == 'kael':  # a witchfinder's hat over a pale mask, one eye lit
        a_hood(g, dict(brim=1, mask=1))
        g.put(10, 7, 'g')
        g.put(9, 7, 'g')
        g.rect(7, 12, 8, 13, 'A')
    elif k == 'vharn':  # a horned demon lord
        a_golem(g, dict(horns=1, core=1, vein=1))
        for x, y in ((2, 3), (1, 2), (0, 1), (0, 0)):
            g.xb(x, y, 'a')
    elif k == 'nyx':  # a hood with a crescent
        a_hood(g, dict(point=1))
        g.rect(7, 2, 8, 3, 'g')
        g.put(9, 3, 'g')
        g.put(9, 2, 'g')
        g.put(6, 3, 'g')
    elif k == 'rada':  # a kerchiefed crone over a hearthstone, roots reaching from the rim
        a_hood(g, dict(point=1))
        g.rect(6, 6, 9, 8, 'm')
        g.put(7, 7, 'g')
        g.put(8, 7, 'g')
        for x in (2, 5, 9, 12):
            g.rect(x, 12, x, 14, 'a')
        g.rect(3, 13, 12, 13, 'a')
    elif k == 'naamah':  # a veiled lector with a quill: a pale oval face under a verdigris veil
        a_vamp(g, dict(crown=0))
        g.rect(3, 3, 12, 3, 'a')
        g.rect(7, 5, 8, 6, 'g')
        g.rect(12, 8, 12, 14, 'A')
        g.put(13, 7, 'g')
    elif k == 'oona':  # a pale wolf skull hood with a blue lamp-flame under it
        a_hound(g, dict(crown=0, frost=1))
        g.rect(7, 12, 8, 13, 'g')
        g.put(7, 11, 'g')
    elif k == 'dagan':  # a gaunt wolf head, long muzzle, ribs showing below
        a_hound(g, dict(scar=1))
        g.rect(4, 13, 11, 13, 'A')
        g.rect(5, 14, 10, 14, 'A')
    elif k == 'hesper':  # a bark face crowned with leaves and a green shoot
        a_golem(g, dict())
        g.rect(4, 2, 11, 3, 'd')
        g.rect(6, 1, 9, 1, 'e')
        g.put(7, 9, 'g')
    elif k == 'dorcas':  # a wide hat brim sticking out of the egg, yellow wildflowers in the band, a star badge
        g.rect(3, 4, 12, 9, 's')
        g.rect(4, 3, 11, 3, 's')
        g.xr(0, 3, 15, 4, 'a')
        g.rect(4, 1, 11, 2, 'a')
        g.rect(4, 2, 11, 2, 'A')
        g.put(5, 2, 'g')
        g.put(8, 2, 'g')
        g.put(10, 2, 'g')
        for x in (5, 6, 9, 10):
            g.put(x, 7, 'e')
        g.rect(6, 9, 9, 9, 'S')
        g.rect(3, 10, 12, 14, 'a')
        g.put(5, 11, 'g')
        g.put(5, 12, 'g')
    elif k == 'quell':  # a scholar's cap, round teal spectacles, the first ring of the orrery behind his head
        g.xr(2, 0, 13, 0, 'g')
        g.xr(1, 1, 1, 6, 'g')
        g.xr(14, 1, 14, 6, 'g')
        g.rect(3, 4, 12, 9, 's')
        g.rect(4, 3, 11, 3, 's')
        g.rect(3, 2, 12, 3, 'a')
        g.rect(5, 1, 10, 1, 'a')
        g.rect(5, 6, 6, 7, 'g')
        g.rect(9, 6, 10, 7, 'g')
        g.put(7, 6, 'e')
        g.put(8, 6, 'e')
        g.rect(6, 9, 9, 9, 'S')
        g.rect(3, 10, 12, 14, 'a')
        g.rect(7, 10, 8, 14, 'A')
    elif k == 'lamb':  # a flat cap pulled low, a mild forgettable face, a silver whistle on a cord
        g.rect(3, 4, 12, 9, 's')
        g.rect(4, 3, 11, 3, 's')
        g.xr(3, 2, 12, 3, 'a')
        g.xr(2, 4, 13, 4, 'A')
        g.rect(4, 1, 11, 1, 'a')
        for x in (5, 6, 9, 10):
            g.put(x, 7, 'e')
        g.rect(6, 9, 9, 9, 'S')
        g.rect(3, 10, 12, 14, 'a')
        g.rect(7, 10, 8, 10, 'W')
        g.rect(7, 11, 8, 12, 'W')
        g.put(7, 11, 'g')
    elif k == 'steinar':  # an iron-banded judge's cap and a gavel
        a_helm(g, dict(gorget=1))
        g.rect(3, 4, 12, 4, 'A')
        g.rect(2, 11, 5, 12, 'a')
        g.rect(3, 12, 3, 14, 'A')
        g.put(7, 8, 'g')
        g.put(9, 8, 'g')
    elif k == 'bjarnulf':  # a horned jarl with a braided beard
        folk(g, dict(hat='horned', beard=1))
        g.rect(5, 11, 10, 13, 'a')
        g.rect(7, 12, 8, 13, 'A')


def paint(spec, ident, big=False):
    arch, base, accent, glow, o = spec
    g = Grid(BIG if big else SPAN)
    o = dict(o)
    if arch == 'folk':
        folk(g, o)
    elif arch == 'boss':
        boss(g, o)
    else:
        ARCH[arch](g, o)
    base, accent, glow = rgb(base), rgb(accent), rgb(glow)
    rb, ra = ramp(base), ramp(accent)
    skin = (222, 176, 142)
    pal = dict(b=rb, a=ra, d=ramp(rb['d']), D=ramp(rb['D']), l=ramp(rb['l']), h=ramp(rb['h']), A=ramp(ra['h']),
               g=ramp(glow), e=ramp(vmul(base, .3, .05)), m=ramp(vmul(base, .4, .05)), k=ramp((26, 22, 30)),
               w=ramp((228, 220, 198)), t=ramp((244, 240, 228)), W=ramp((205, 205, 212)), s=ramp(skin), S=ramp(hsv_shift(skin, -.16, .08)))
    seed = zlib.crc32(ident.encode())
    cells = g.cells
    # the egg's own skin texture: two short strokes of the next tone, placed from the id (vanilla's eggs keep a little of the
    # creature texture; no noise: strokes of two cells, never at the rim)
    r = seed
    for _ in range(9):
        r = (r * 1103515245 + 12345) & 0x7fffffff
        x, y = 3 + r % 9, 3 + (r >> 8) % 9
        for dx in (0, 1):
            if cells.get((x + dx, y)) == 'b' and all(cells.get((x + dx + i, y + j)) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                cells[(x + dx, y)] = 'd' if (r >> 16) & 1 else 'l'
    im = Image.new('RGBA', (16, 16))
    out = im.load()
    for (x, y), ch in cells.items():
        if not (0 <= x < 16 and 0 <= y < 16):
            continue
        p = pal[ch]
        edge = any((x + i, y + j) not in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        s = x + y - 15
        if edge:
            c = p['o'] if s <= 0 else p['O']
        elif ch in 'gtw':
            c = p['m'] if s < 5 else p['d']
            if ch == 'g' and s <= -3:
                c = p['l']
        else:
            c = p['h'] if s <= -7 else p['l'] if s <= -3 else p['D'] if s >= 8 else p['d'] if s >= 4 else p['m']
            if ch in 'emk':
                c = p['m'] if s < 5 else p['d']
        out[x, y] = tuple(c) + (255,)
    # light rim: the upper left of the lit side of the oval catches the light (vanilla: ffb9b5 clumps at the top left)
    for x, y in ((5, 3), (4, 4), (4, 5), (5, 4)):
        if cells.get((x, y)) == 'b' and (x, y) in cells and not any((x + i, y + j) not in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            out[x, y] = tuple(pal['b']['h']) + (255,)
    return im


# ---- the creatures: archetype, base, accent, glow, options ------------------------------------------------------------
#   the colours are the creature's own (its texture's two main tones, the mod's registered egg colour for the glow)
def S(arch, base, accent, gcol='#f0e8c0', **o):
    return (arch, base, accent, gcol, o)


SPEC = {
    'thorn_stalker': S('vamp', '#d8b8b8', '#6a1a30', '#ff7a8a', thorn=1),
    'mourner': S('hood', '#5a4a6a', '#9088a8', '#e6e0ff', trim=1),
    'blood_leech': S('fish', '#96202c', '#d05060', '#f0d8d0', kind='leech'),
    'ivory_ghoul': S('ghoul', '#e0d6bc', '#a89880', '#c8483c', glow=1, brow=1, mouth='teeth', collar=1),
    'glass_wraith': S('wraith', '#a8c8ec', '#6c90cc', '#f4fbff', crack=1),
    'cinder_imp': S('golem', '#4a3c3a', '#ff6a1e', '#ffb040', horns=1, core=1),
    'spire_gargoyle': S('golem', '#5c5078', '#9488b4', '#d8b8ff', horns=1, crack=1, pad=1),
    'frost_wight': S('ghoul', '#c4e4f4', '#7e90ac', '#7ae6ff', glow=1, frost=1, mouth='fang', brow=1),
    'ash_revenant': S('helm', '#8a8a9a', '#58585e', '#ff7a40', glow=1, plume=1),
    'dune_flagellant': S('hood', '#d8c8a8', '#a87a52', '#a85a3a', rope=1, mask=1),
    'feral_vampire': S('vamp', '#d6ced6', '#5c1228', '#ff3040', feral=1),
    'wild_werewolf': S('hound', '#6e5c4c', '#a08a70', '#ffb030', fang=1, tuft=1),
    'ghoul': S('ghoul', '#7a8a6a', '#50584c', '#d0e070', brow=1, mouth='stitch', collar=1),
    'vampire_bat': S('bat', '#4a2230', '#8a6a68', '#ff3a3a'),
    'zealot_hunter': S('hood', '#4a3c34', '#e0a040', '#ffd070', brim=1, trim=1),
    'wendigo': S('skull', '#9a9a8e', '#3a302e', '#cfe6ff', top='crest', glow=1, crack=1),
    'wailing_spirit': S('wraith', '#b4d8ec', '#7ea0c8', '#ffffff', ragged=1),
    'plague_zombie': S('ghoul', '#7a8a4a', '#48382c', '#e0f060', brow=1, glow=1, mouth='gape', hat=1),
    'bloated_corpse': S('ghoul', '#9aa070', '#686858', '#c8c880', bloat=1, mouth='gape'),
    'grave_knight': S('helm', '#5a5a6e', '#8a8076', '#b4c8ff', glow=1, gorget=1),
    'crypt_archer': S('skull', '#d8d0b4', '#6a4426', '#f0e0a0', top='hood', band=1),
    'briar_hound': S('hound', '#8e1c3c', '#c04c68', '#ffd060', thorn=1, fang=1),
    'rose_widow': S('spider', '#383038', '#e04058', '#ff5068', eyes=6, abdomen=1),
    'willow_wretch': S('hood', '#5a4a38', '#58783c', '#d0f090', twig=1, rope=1),
    'tear_moth': S('moth', '#8898f8', '#5a2c58', '#f4eaff'),
    'drowned_sailor': S('ghoul', '#4e7070', '#8c9c88', '#b0e8d8', hat=1, moss=1, mouth='sneer'),
    'gore_manta': S('fish', '#b87c84', '#5a1c2c', '#ffd8d0', kind='manta'),
    'ossuary_brute': S('skull', '#e0d8b8', '#a89e86', '#e8d890', top='helm', jaw=1),
    'bone_chorister': S('skull', '#ece4cc', '#b8b09c', '#f6efd8', top='hood', glow=1),
    'shard_dancer': S('crystal', '#b0cce8', '#7094cc', '#f4fbff'),
    'glass_heron': S('bird', '#bcd4ec', '#84a4cc', '#e8c060', crest=1, long=1),
    'ember_toad': S('fish', '#7a2c10', '#f86818', '#ffc040', kind='toad'),
    'fen_wisp': S('wisp', '#3a323c', '#9a8aa0', '#ffd860'),
    'obsidian_sentinel': S('golem', '#3a2c52', '#6c5c80', '#c080ff', core=1, crack=1),
    'spire_harpy': S('bird', '#40305c', '#8a4aa0', '#e8b050', crest=1),
    'rime_wraith': S('wraith', '#6c8cb4', '#b8d4ec', '#e0f8ff', hood=1),
    'winter_hound': S('hound', '#c4d0e4', '#8890ac', '#7ad0ff', frost=1, tall=1, darkear=1),
    'ice_ghoul': S('ghoul', '#6e84a4', '#bcd8ec', '#90e0ff', brow=1, frost=1, mouth='teeth'),
    'frozen_knight': S('helm', '#6c8cb8', '#d0ecfa', '#aef0ff', glow=1, crest=1, gorget=1),
    'salt_husk': S('ghoul', '#e0dcd2', '#54505a', '#503c44', brow=1, mouth='gape', scar=1),
    'crystal_scorpion': S('spider', '#bcae90', '#d4ccf0', '#f0e8ff', eyes=2, stinger=1, legs2=1),
    'dune_scarab': S('beetle', '#3c2c24', '#d8a828', '#fff0a0'),
    'censer_monk': S('hood', '#d8cfb4', '#d8a840', '#fff0b0', trim=1, mask=1),
    'charnel_crow': S('bird', '#2e2e3a', '#787078', '#e8c870'),
    'pit_butcher': S('helm', '#6e707e', '#8c2a30', '#ff5a3a', apron=1, glow=1),
    'gore_crawler': S('spider', '#601028', '#f84068', '#ffa0a0', eyes=8, shell=1),
    'sinew_flayer': S('golem', '#8a2030', '#c46464', '#ffa890', vein=1, stitch=1),
    'vein_spinner': S('spider', '#841a34', '#c08890', '#ffb0b8', eyes=4, web=1),
    'clot_golem': S('golem', '#5a0e20', '#a83a4c', '#ff6a78', bulge=1, core=1),
    'lantern_angler': S('fish', '#c4d0ea', '#8294bc', '#8ac0ff', kind='angler'),
    'echo_wretch': S('wraith', '#96a8c8', '#6c78a0', '#dfe8ff', hood=1, ragged=1),
    'feral_scout': S('hound', '#c8c0d4', '#5a4a52', '#ffb0a0', fang=1, darkear=1),
    'feral_brute': S('hound', '#6c2a34', '#b8a8a8', '#ff6a50', jaw=1, scar=1, fang=1),
    'vampire_matriarch': S('vamp', '#e0d6de', '#8c1c44', '#ff4a64', veil=1),
    'young_werewolf': S('hound', '#8c745c', '#c0a888', '#ffc860', tuft=1),
    'scarred_werewolf': S('hound', '#5c4c3e', '#8c7e6e', '#ffa040', scar=1, fang=1, darkear=1),
    'packlord_werewolf': S('hound', '#464458', '#b0a082', '#ffd060', crown=1, tall=1, fang=1),
    'gravedigger': S('ghoul', '#74865a', '#3c3024', '#d8e090', hat=1, mouth='flat', scar=1),
    'swamp_ghoul': S('ghoul', '#56804a', '#8cb054', '#e8f070', moss=1, mouth='gape', glow=1),
    'plague_doctor': S('hood', '#42382c', '#b8b88c', '#a0c848', beak=1, brim=1),
    'plague_hulk': S('golem', '#8c9660', '#4e5a3c', '#d8f060', bulge=1, stitch=1),
    'zealot_marksman': S('hood', '#c8c0a8', '#6c4426', '#f0c060', brim=1, trim=1),
    'zealot_pyrebearer': S('hood', '#98907e', '#ff8a30', '#ffcf60', flame=1, cross=1),
    'crypt_arbalist': S('skull', '#3e3430', '#dcd0b0', '#e8d890', top='helm', jaw=1),
    'pyre_archer': S('skull', '#3a322e', '#ff7a2a', '#ffc860', top='hood', glow=1),
    'grave_champion': S('helm', '#585870', '#a49474', '#c8d4ff', glow=1, plume=1, gorget=1),
    'grave_herald': S('hood', '#d6cdb2', '#34487a', '#b0bcf0', cross=1, trim=1),
    # bosses: the wide egg
    'hollow_seraph': S('boss', '#c8b890', '#eee6d4', '#8f58e8', k='seraph'),
    'countess_maren': S('boss', '#e0d2d6', '#6c1428', '#ffd060', k='maren'),
    'hrodulf': S('boss', '#4c4c5c', '#9a9aa8', '#7fd4ff', k='hrodulf'),
    'grandmaster_aldric': S('boss', '#38302c', '#ece4da', '#ffd84a', k='aldric'),
    'gorged_one': S('boss', '#78687e', '#a0185a', '#ffb0d0', k='gorged'),
    'fenrath': S('boss', '#3a2c2a', '#9a8e7c', '#9adfff', k='fenrath'),
    'kael': S('boss', '#3a3a42', '#26262c', '#ff8a1e', k='kael'),
    'vharn': S('boss', '#3c3030', '#d8a850', '#ff6a1e', k='vharn'),
    'nyx': S('boss', '#32284c', '#ece4b4', '#a888ff', k='nyx'),
    'jarl_bjarnulf': S('boss', '#38485c', '#a07030', '#3f7fd0', k='bjarnulf'),
    'baba_rada': S('boss', '#6a5a78', '#a89060', '#c4e87a', k='rada'),
    'mother_naamah': S('boss', '#3c6a62', '#d8c8a0', '#8ff0d4', k='naamah'),
    'steinar_unpaid': S('boss', '#4a4a52', '#b08850', '#ff7a30', k='steinar'),
    'oona_who_answers': S('boss', '#3a4a78', '#d8e2f4', '#a8d8ff', k='oona'),
    'dagan_the_lean': S('boss', '#6a4a38', '#e0d4b4', '#ffa84a', k='dagan'),
    'hesper_rootbound': S('boss', '#4a3a2a', '#3e7a3a', '#8aff6a', k='hesper'),
    'dorcas_reed': S('boss', '#6a5030', '#8a6a3c', '#ffd24a', k='dorcas'),
    'magister_quell': S('boss', '#2c5a58', '#c8c0a0', '#6ff0e0', k='quell'),
    'mister_lamb': S('boss', '#5a5a64', '#34343c', '#d8d8e8', k='lamb'),
}
# Folk (one egg per faction): the faction colour is the tunic, the headgear tells the factions apart
FOLK = {
    'vesper': S('folk', '#b0102a', '#2c1820', hat='bat'),
    'frostfang': S('folk', '#6cb8e0', '#dce8f2', hat='fur'),
    'dawn': S('folk', '#e0b838', '#d8d4c4', '#ffe070', hat='sun'),
    'thorns': S('folk', '#8a2050', '#3c5a2c', hat='thorn'),
    'pale': S('folk', '#bcc6dc', '#e4e8f2', hat='veil'),
    'cinder': S('folk', '#d85a24', '#3a2a28', hat='horn'),
    'ashen': S('folk', '#7c7c80', '#a8a49c', hat='ears'),
    'penitent': S('folk', '#c8a048', '#b8a888', hat='cowl'),
    'bjorn': S('folk', '#2f6bb8', '#6c4a30', hat='horned', beard=1),
}
BOSSES = {k for k, v in SPEC.items() if v[0] == 'boss'}
