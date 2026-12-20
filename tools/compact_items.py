"""Items of the Compact (docs/LORE.md, docs/PLAN_NEMESIS_CORE.md): the Trial Writ now, the Tesserae in Phase 1.

    python tools/compact_items.py [--sheet out.png]

Writes textures, item definitions, models and the en_us and pt_br names. Safe to regenerate.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import draw, save, sheet, RES

A = RES / 'assets/noctis'
LANG = A / 'lang'

class Canvas:
    """A 16x16 character grid with rectangles, ellipses and an automatic outline ('0')."""

    def __init__(self):
        self.g = [['.'] * 16 for _ in range(16)]

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.g[y][x] = c
        return self

    def put(self, x, y, c):
        self.g[y][x] = c
        return self

    def disc(self, cx, cy, r, c):
        for y in range(16):
            for x in range(16):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.g[y][x] = c
        return self

    def outline(self):
        out = [row[:] for row in self.g]
        for y in range(16):
            for x in range(16):
                if self.g[y][x] != '.':
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16 and self.g[ny][nx] not in '.0':
                        out[y][x] = '0'
        self.g = out
        return self

    def rows(self):
        return [''.join(r) for r in self.g]


def ellipse(c, cx, cy, rx, ry, k):
    for y in range(16):
        for x in range(16):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                c.put(x, y, k)
    return c


def heirloom_vesper():
    """Maren's hand glass: a gilt oval frame round a silvered glass that holds one red glint, and a short handle with a garnet."""
    c = Canvas()
    ellipse(c, 6.5, 6, 5.2, 5.6, '3')
    ellipse(c, 6.5, 6, 4.2, 4.6, '5')
    ellipse(c, 6.5, 6, 3.6, 4.0, 'd')
    for x, y in ((4, 3), (5, 3), (4, 4), (3, 5), (4, 5)):
        c.put(x, y, 'f')
    for x, y in ((5, 4), (6, 3), (3, 6)):
        c.put(x, y, 'e')
    for x, y in ((8, 7), (9, 7), (8, 8), (7, 9), (8, 9), (9, 8)):
        c.put(x, y, 'B')
    c.put(9, 8, 'C').put(8, 8, 'C')
    for x, y in ((10, 10), (11, 11), (12, 12)):
        c.put(x, y, '3').put(x + 1, y, '2').put(x, y + 1, '4')
    c.put(13, 13, 'D').put(14, 13, 'C').put(13, 14, 'C').put(14, 14, 'B').put(13, 13, 'E')
    return c.outline().rows()


def heirloom_strigoi():
    """Rada's soup spoon: dark kitchen wood worn pale at the bowl, a cellar-root grown round the handle."""
    c = Canvas()
    ellipse(c, 4.2, 11.2, 3.4, 2.7, '3')
    ellipse(c, 4.2, 11.4, 2.5, 1.8, '2')
    for x, y in ((3, 10), (4, 10), (5, 10)):
        c.put(x, y, '1')
    c.put(5, 12, '4').put(3, 12, '4').put(6, 11, '4')
    for i in range(8):
        x, y = 6 + i, 9 - i
        c.put(x, y, '3').put(x + 1, y, '4').put(x, y + 1, '2')
    c.put(13, 1, '4').put(14, 1, '4').put(14, 2, '3')
    for x, y in ((7, 8), (9, 6), (11, 4), (12, 5), (10, 7)):
        c.put(x, y, 'd')
    for x, y in ((8, 7), (10, 5), (12, 3)):
        c.put(x, y, 'e')
    c.put(9, 5, 'f').put(11, 3, 'f').put(8, 6, 'c')
    return c.outline().rows()


def heirloom_lilin():
    """Naamah's last page: a loose leaf with a ring of written marks, one gap in it, and in the gap a single gold stroke."""
    c = Canvas()
    c.rect(3, 1, 12, 14, '4').rect(3, 1, 3, 14, '5').rect(12, 3, 12, 14, '3').rect(3, 14, 12, 14, '2')
    for x, y in ((10, 1), (11, 1), (12, 1), (12, 2), (11, 2), (12, 3)):
        c.put(x, y, '.')
    c.put(10, 2, '2').put(11, 3, '2').put(10, 3, '3')
    for x, y in ((6, 4), (7, 4), (8, 4), (9, 5), (9, 6), (9, 7), (8, 9), (7, 9), (6, 9), (5, 8), (5, 7), (5, 6), (5, 5)):
        c.put(x, y, 'b')
    for x, y in ((6, 4), (9, 7), (6, 9), (5, 6)):
        c.put(x, y, 'c')
    c.put(9, 8, 'A').put(8, 8, 'B').put(9, 9, 'C').put(10, 10, 'D')
    for x in (5, 6, 7, 8, 9, 10):
        c.put(x, 12, '2')
    c.put(5, 11, '3').put(8, 11, '3')
    return c.outline().rows()


def heirloom_draugr():
    """Steinar's grey horseshoe: the shoe of the horse he gave away, nail-holed, with a loose chain link through the toe."""
    c = Canvas()
    for y in range(2, 14):
        for x in range(2, 14):
            d = ((x - 7.5) / 5.6) ** 2 + ((y - 7) / 5.6) ** 2
            e = ((x - 7.5) / 3.0) ** 2 + ((y - 7) / 3.4) ** 2
            if d <= 1 and e >= 1 and not (y >= 9 and 5 <= x <= 10):
                c.put(x, y, '3')
    for x, y in ((3, 6), (3, 7), (4, 5), (5, 4), (6, 3), (7, 3), (8, 3)):
        c.put(x, y, '5')
    for x, y in ((12, 7), (12, 8), (11, 10), (11, 11), (4, 11), (4, 10), (3, 10), (3, 11)):
        c.put(x, y, '2')
    for x, y in ((4, 8), (11, 6), (6, 4), (9, 4), (12, 9), (3, 9)):
        c.put(x, y, '0')
    c.rect(6, 0, 9, 1, 'c').put(7, 0, '.').put(8, 0, '.').rect(7, 2, 8, 2, 'e')
    return c.outline().rows()


def frost_face(c):
    """Hrodulf: a cairn of three flat stones, the top one laid flat side down, and one snow crystal above it."""
    c.rect(4, 9, 11, 10, 'c').rect(4, 9, 11, 9, 'e').rect(5, 7, 10, 8, 'd').rect(5, 7, 10, 7, 'e').rect(6, 5, 9, 6, 'c').rect(6, 5, 9, 5, 'f')
    c.put(7, 3, 'f').put(7, 2, 'e').put(7, 4, 'e').put(6, 3, 'e').put(8, 3, 'e').put(10, 11, 'a')


def moonhowl_face(c):
    """Oona: a lamp in a ring, and the crescent of the moon it answers."""
    for x, y in ((6, 4), (7, 4), (8, 4), (9, 4), (5, 5), (10, 5), (4, 6), (11, 6), (4, 7), (11, 7), (5, 8), (10, 8), (6, 9), (7, 9), (8, 9), (9, 9)):
        c.put(x, y, 'c')
    for x, y in ((7, 5), (8, 5), (6, 6), (6, 7), (7, 8), (8, 8)):
        c.put(x, y, 'f')
    c.put(8, 6, 'e').put(9, 7, 'a')
    c.rect(6, 10, 9, 10, 'd').put(7, 11, 'c').put(8, 11, 'c')


def bloodmaw_face(c):
    """Dagan: an empty bowl and a knife laid across it."""
    for x0, x1, y in ((4, 11, 7), (5, 10, 8), (5, 10, 9), (6, 9, 10)):
        c.rect(x0, y, x1, y, 'd')
    c.rect(4, 7, 11, 7, 'f').rect(6, 9, 9, 9, 'b')
    for i in range(5):
        c.put(5 + i * 1, 11 - i * 2 if 11 - i * 2 >= 3 else 3, 'f')
    c.put(10, 4, 'e').put(11, 3, 'f')


def thornhide_face(c):
    """Hesper: a root bent into a ring, one thorn, and a green shoot in the ring."""
    for x, y in ((6, 4), (7, 4), (8, 4), (9, 4), (5, 5), (10, 5), (4, 6), (11, 6), (4, 7), (11, 7), (4, 8), (11, 8), (5, 9), (10, 9), (6, 10), (7, 10), (8, 10), (9, 10)):
        c.put(x, y, 'c')
    c.put(12, 6, 'f').put(13, 5, 'f').put(3, 8, 'e')
    c.rect(7, 7, 8, 9, 'e').put(6, 6, 'f').put(9, 6, 'f').put(7, 6, 'e').put(8, 6, 'e')


def bjorn_face(c):
    """Bjarnulf: the paw of the bear under the hall, pad and four toes, and the claws."""
    c.rect(6, 8, 9, 10, 'e').rect(5, 9, 10, 9, 'e').rect(7, 10, 8, 11, 'd').rect(6, 8, 9, 8, 'f')
    for x, y in ((4, 6), (6, 5), (9, 5), (11, 6)):
        c.rect(x, y, x + 1, y + 1, 'e').put(x, y, 'f')
    for x, y in ((4, 4), (6, 3), (9, 3), (11, 4)):
        c.put(x, y, 'c')


def heirloom_frost():
    """Eyvind's scarf: a thick knitted scarf of grey-blue wool, tied loose, with the fringe of both ends hanging."""
    c = Canvas()
    c.rect(3, 3, 12, 6, '3').rect(3, 3, 12, 3, '5').rect(3, 6, 12, 6, '2')
    for x in (4, 6, 8, 10):
        c.put(x, 4, '4').put(x + 1, 5, '4')
    c.rect(3, 7, 6, 12, '3').rect(3, 7, 3, 12, '4').rect(6, 8, 6, 12, '2')
    c.rect(8, 7, 11, 11, '3').rect(8, 7, 8, 11, '4').rect(11, 8, 11, 11, '2')
    for y in (9, 11):
        c.rect(4, y, 6, y, '5')
    for x in (3, 4, 5, 6):
        c.put(x, 13, '2')
    for x in (8, 9, 10, 11):
        c.put(x, 12, '2')
    c.put(3, 14, '1').put(5, 14, '1').put(9, 13, '1').put(11, 13, '1')
    c.put(10, 9, 'c').put(9, 10, 'c')
    return c.outline().rows()


def heirloom_moonhowl():
    """Ysolt's lamp: a small clay lamp with a spout and a thin blue flame, the lullaby's first word scratched on the belly."""
    c = Canvas()
    ellipse(c, 7, 11, 5, 3, '3')
    ellipse(c, 7, 10.5, 4, 2, '4')
    c.rect(11, 9, 14, 10, '3').rect(12, 8, 14, 8, '4')
    c.rect(4, 9, 10, 9, '5')
    c.rect(3, 13, 11, 13, '2')
    for x, y in ((5, 11), (6, 12), (8, 11), (9, 12)):
        c.put(x, y, '1')
    c.put(14, 6, 'c').put(14, 5, 'd').put(14, 4, 'e').put(13, 6, 'b').put(15, 6, 'b').put(14, 3, 'f')
    return c.outline().rows()


def heirloom_bloodmaw():
    """Dagan's second bowl: a small turned wooden bowl, worn smooth, with a single red thread of a stain in it."""
    c = Canvas()
    ellipse(c, 8, 9, 6.2, 3.8, '3')
    ellipse(c, 8, 8, 5.2, 2.6, '1')
    ellipse(c, 8, 8.4, 4.4, 2, '2')
    c.rect(5, 13, 11, 13, '2').rect(6, 12, 10, 12, '3')
    c.rect(3, 7, 4, 7, '5').rect(12, 7, 13, 7, '5').rect(5, 6, 6, 6, '5')
    for x, y in ((6, 8), (7, 9), (8, 9), (9, 8)):
        c.put(x, y, 'c')
    c.put(8, 8, 'd')
    return c.outline().rows()


def heirloom_thornhide():
    """Hesper's water-jar: a small round clay jar with a lip and a green shoot standing in it, two leaves and a thorn."""
    c = Canvas()
    ellipse(c, 8, 11, 4.8, 3.6, '3')
    c.rect(5, 7, 10, 8, '3').rect(5, 7, 10, 7, '5').rect(5, 8, 10, 8, '2')
    c.rect(5, 12, 10, 14, '2')
    for x, y in ((6, 10), (9, 12), (10, 10)):
        c.put(x, y, '4')
    c.rect(8, 3, 8, 7, 'c').put(7, 4, 'd').put(6, 4, 'e').put(7, 3, 'e').put(9, 5, 'd').put(10, 5, 'e').put(10, 6, 'f').put(8, 2, 'f')
    c.put(9, 3, 'f')
    return c.outline().rows()


def heirloom_bjorn():
    """Bjarnulf's drinking horn: a curved horn stood mouth up, a gold rim and a gold tip, a dark mead line inside."""
    c = Canvas()
    rows = ((9, 14), (9, 14), (9, 13), (8, 12), (7, 11), (5, 10), (4, 8), (3, 6), (2, 4), (2, 3), (3, 3))
    for i, (x0, x1) in enumerate(rows):
        y = 2 + i
        c.rect(x0, y, x1, y, '4').put(x0, y, '5').put(x1, y, '2')
    c.rect(9, 2, 14, 3, 'd').rect(9, 2, 14, 2, 'f').rect(9, 3, 14, 3, 'c')
    c.rect(10, 4, 13, 4, '1')
    c.rect(7, 7, 11, 7, '3')
    c.put(3, 12, 'd').put(3, 13, 'e')
    c.put(5, 9, '5').put(6, 8, '5').put(8, 6, '5')
    return c.outline().rows()


def writ():
    """A rolled summons with a wax seal. Parchment is ramp one, wax ramp two."""
    c = Canvas()
    c.rect(3, 2, 12, 12, '4').rect(3, 2, 3, 12, '5').rect(12, 2, 12, 12, '3').rect(3, 12, 12, 12, '2')
    c.rect(2, 1, 13, 3, '5').rect(2, 3, 13, 3, '3').rect(13, 1, 13, 3, '2')   # the top roll
    c.rect(2, 11, 13, 13, '4').rect(2, 11, 13, 11, '5').rect(2, 13, 13, 13, '2')  # the bottom roll
    for y, w in ((5, 6), (7, 7), (9, 5)):  # three lines of writing
        c.rect(5, y, 5 + w - 1, y, '2')
    c.disc(10, 11, 2.3, 'd').put(9, 10, 'e').put(10, 10, 'e').put(11, 12, 'c').put(10, 12, 'c').put(9, 11, 'f')
    return c.outline().rows()


def tessera_vesper():
    """A tessera is one tile of the broken mosaic of the Hall. Vesper's is a chamfered crimson tile with a gold chalice, cracked
    from corner to corner (the break is the point: the Corona is broken, and each piece is one of its tiles)."""
    c = Canvas()
    c.rect(2, 2, 13, 13, '3')
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.put(x, y, '.')
    c.rect(3, 2, 12, 2, '5').rect(2, 3, 2, 12, '4').rect(3, 13, 12, 13, '1').rect(13, 3, 13, 12, '1')   # the bevel
    c.rect(4, 4, 11, 11, '2')                                                                                   # the field
    # the chalice: bowl, stem, foot
    for x0, x1, y in ((5, 10, 5), (5, 10, 6), (6, 9, 7), (7, 8, 8)):
        c.rect(x0, y, x1, y, 'd')
    c.rect(5, 5, 10, 5, 'e').put(7, 6, 'f').put(8, 6, 'e')
    c.rect(7, 9, 8, 9, 'c').rect(6, 10, 9, 10, 'd').rect(6, 10, 9, 10, 'd')
    c.rect(6, 10, 9, 10, 'c').put(7, 10, 'd').put(8, 10, 'd')
    # the crack, corner to corner, with a lit edge
    for i, (x, y) in enumerate(((3, 11), (4, 10), (5, 11), (6, 12), (11, 4), (12, 3))):
        pass
    for x, y in ((3, 12), (4, 11), (4, 10), (5, 9), (11, 6), (11, 5), (12, 4), (12, 3)):
        c.put(x, y, '0')
    return c.outline().rows()


def tile(face):
    """The chamfered tile the three Tesserae of Gehena share (the Corona is one mosaic) and the glyph that is theirs alone."""
    c = Canvas()
    c.rect(2, 2, 13, 13, '3')
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.put(x, y, '.')
    c.rect(3, 2, 12, 2, '5').rect(2, 3, 2, 12, '4').rect(3, 13, 12, 13, '1').rect(13, 3, 13, 12, '1')
    c.rect(4, 4, 11, 11, '2')
    face(c)
    for x, y in ((3, 12), (4, 11), (4, 10), (5, 9), (11, 6), (11, 5), (12, 4), (12, 3)):
        c.put(x, y, '0')
    return c.outline().rows()


def strigoi_face(c):
    """Baba Rada: a hatch in the floor with a root coming up through it, and a sickle's edge."""
    c.rect(5, 8, 10, 10, 'c').rect(5, 8, 10, 8, 'e').rect(5, 10, 10, 10, 'c').put(7, 9, 'd').put(8, 9, 'd')
    for x, y in ((7, 7), (8, 6), (8, 5), (9, 5), (7, 5), (6, 4)):
        c.put(x, y, 'e')
    c.put(10, 6, 'f').put(10, 7, 'e')


def lilin_face(c):
    """Mother Naamah: a quill laid across a ring of written marks."""
    for x, y in ((6, 5), (7, 5), (8, 5), (9, 5), (5, 6), (10, 6), (5, 7), (10, 7), (5, 8), (10, 8), (6, 9), (7, 9), (8, 9), (9, 9)):
        c.put(x, y, 'c')
    for i in range(5):
        c.put(5 + i, 10 - i, 'e')
    c.put(10, 5, 'f').put(9, 6, 'f').put(5, 10, 'd')


def draugr_face(c):
    """Steinar Unpaid: three links of a chain around a gavel."""
    c.rect(5, 5, 7, 6, 'c').put(6, 5, '2').rect(8, 7, 10, 8, 'c').put(9, 7, '2').rect(5, 9, 7, 10, 'c').put(6, 9, '2')
    c.put(7, 6, 'e').put(8, 8, 'e').put(7, 9, 'e').put(10, 6, 'f')


def dawn_face(c):
    """Aldric: an open book, and above it one small sun that is read twice (a second, fainter sun under the first)."""
    c.rect(4, 8, 7, 11, 'c').rect(8, 8, 11, 11, 'd').rect(7, 8, 8, 11, 'b').rect(4, 8, 11, 8, 'e')
    for y in (9, 10):
        c.rect(5, y, 6, y, 'f').rect(9, y, 10, y, 'f')
    c.rect(7, 3, 8, 4, 'f').put(6, 3, 'e').put(9, 3, 'e').put(7, 2, 'e').put(8, 2, 'e').put(7, 5, 'e').put(8, 5, 'e')
    c.put(10, 6, 'a').put(5, 6, 'a')


def gunwarden_face(c):
    """Dorcas: a star of six points and a single round bullet at its heart; one right shot."""
    for x, y in ((7, 3), (8, 3), (7, 4), (8, 4), (6, 5), (9, 5), (4, 6), (11, 6), (5, 7), (10, 7), (5, 9), (10, 9), (4, 10), (11, 10), (6, 8), (9, 8)):
        c.put(x, y, 'c')
    c.rect(6, 6, 9, 9, 'd').rect(7, 5, 8, 10, 'd').rect(7, 6, 8, 9, 'f').put(7, 6, 'e')
    c.put(7, 11, 'c').put(8, 11, 'c')


def arcanum_face(c):
    """Quell: three crossed rings and a bright point at the middle; the examiner's orrery."""
    for x, y in ((6, 4), (7, 4), (8, 4), (9, 4), (5, 5), (10, 5), (4, 6), (11, 6), (4, 7), (11, 7), (5, 8), (10, 8), (6, 9), (7, 9), (8, 9), (9, 9)):
        c.put(x, y, 'c')
    for y in range(3, 11):
        if y not in (6, 7): c.put(7, y, 'd')
    for x in range(4, 12):
        if x not in (7, 8): c.put(x, 7, 'd')
    c.rect(7, 6, 8, 7, 'f').put(7, 6, 'e')


def nightblade_face(c):
    """Lamb: a curved short knife laid across a whistle, and nothing else on the tile; it is a quiet tile."""
    for i in range(6):
        c.put(4 + i, 10 - i, 'e')
    c.put(9, 5, 'f').put(10, 4, 'f').put(5, 10, 'd').put(4, 11, 'c')
    c.rect(7, 9, 10, 10, 'c').put(11, 10, 'c').put(11, 9, 'd').put(8, 9, 'f').put(9, 9, 'f')


def heirloom_dawn():
    """Alys Marrable's letter: a folded sheet closed with a seal of gold wax, and across the front two gold ticks, one under the other."""
    c = Canvas()
    c.rect(2, 3, 13, 12, '4').rect(2, 3, 13, 3, '5').rect(2, 12, 13, 12, '2').rect(13, 3, 13, 12, '3').rect(2, 3, 2, 12, '5')
    for i in range(6):
        c.put(3 + i, 4 + i // 2 * 1, '3')
        c.put(12 - i, 4 + i // 2 * 1, '3')
    c.put(7, 7, 'e').put(8, 7, 'e').put(7, 8, 'd').put(8, 8, 'd').put(6, 7, 'f').put(9, 8, 'c')
    c.put(4, 10, 'd').put(5, 10, 'd').put(6, 10, 'd').put(4, 11, 'c').put(5, 11, 'c').put(6, 11, 'c')
    return c.outline().rows()


def heirloom_gunwarden():
    """Dorcas's silver ball on its chain: a round silver bead the size of a thumb, a loop of chain and the ring it hangs from."""
    c = Canvas()
    c.disc(8, 10, 3.8, '4').disc(8, 10, 3.0, '5')
    c.put(6, 8, 'f').put(7, 8, 'f').put(6, 9, 'e').put(10, 12, '2').put(9, 13, '2').put(8, 13, '3')
    for x, y in ((8, 6), (8, 5), (9, 4), (8, 3), (7, 2), (8, 1)):
        c.put(x, y, 'c')
    c.rect(7, 0, 9, 0, 'd').put(6, 1, 'd').put(10, 1, 'd')
    return c.outline().rows()


def heirloom_arcanum():
    """Quell's exam slate: a small dark slate in a wooden frame with a chalk circle drawn on it and the question mark left open."""
    c = Canvas()
    c.rect(2, 2, 13, 13, '3').rect(2, 2, 13, 2, '5').rect(2, 2, 2, 13, '4').rect(13, 3, 13, 13, '2').rect(2, 13, 13, 13, '1')
    c.rect(3, 3, 12, 12, '1')
    for x, y in ((6, 5), (7, 5), (8, 5), (9, 5), (5, 6), (10, 6), (5, 7), (10, 7), (5, 8), (10, 8), (6, 9), (7, 9), (8, 9), (9, 9)):
        c.put(x, y, 'f')
    c.put(7, 6, 'e').put(8, 6, 'e').put(8, 7, 'e').put(7, 8, 'e').put(7, 11, 'e').put(12, 12, 'c')
    return c.outline().rows()


def heirloom_nightblade():
    """Lamb's whistle: a plain tin whistle on a loop of grey cord, one bright note-mark beside it that nobody else could hear."""
    c = Canvas()
    for x, y in ((4, 1), (3, 2), (3, 3), (4, 4), (5, 4), (11, 1), (12, 2), (12, 3), (11, 4), (10, 4)):
        c.put(x, y, '3')
    c.rect(4, 6, 11, 9, '4').rect(4, 6, 11, 6, '5').rect(4, 9, 11, 9, '2').rect(11, 6, 12, 8, '3').put(5, 7, '1').put(6, 7, '1').put(8, 7, '2')
    c.put(5, 5, '3').put(6, 5, '3').put(4, 5, '3')
    c.put(13, 11, 'd').put(14, 10, 'e').put(14, 11, 'e').put(13, 12, 'c').put(14, 13, 'c')
    return c.outline().rows()


def cellar_key():
    """The key to Baba Rada's cellar: an iron bow with a root grown through it, a long shaft and two wards."""
    c = Canvas()
    for x, y in ((3, 3), (4, 3), (5, 3), (2, 4), (6, 4), (2, 5), (6, 5), (3, 6), (4, 6), (5, 6)):
        c.put(x, y, '4')
    c.rect(6, 6, 7, 7, '3').rect(7, 7, 13, 8, '3').rect(7, 7, 13, 7, '5').rect(7, 8, 13, 8, '2')
    c.rect(11, 9, 12, 11, '3').rect(13, 9, 13, 10, '3').rect(9, 9, 9, 10, '3')
    for x, y in ((3, 4), (4, 5), (4, 7), (5, 8), (6, 9), (5, 10)):
        c.put(x, y, 'e')
    c.put(5, 7, 'd').put(6, 10, 'd')
    return c.outline().rows()


def verdant_seal():
    """Mother Naamah's seal: a round of thorn-green wax with a quill pressed into it, on a loop of cord."""
    c = Canvas()
    c.disc(8, 8, 5.4, 'd').disc(8, 8, 4.4, 'c')
    c.rect(4, 4, 5, 6, 'e').put(5, 5, 'f')
    for x, y in ((6, 6), (7, 7), (8, 8), (9, 9), (10, 10)):
        c.put(x, y, '2').put(x + 1, y - 1, '4')
    c.put(5, 10, '3').put(4, 11, '3')
    c.rect(7, 1, 8, 3, '4').put(7, 1, '5')
    return c.outline().rows()


def unpaid_writ():
    """Steinar's writ of debt: a long strip of paper with a red line through the sum and a chain link as its seal."""
    c = Canvas()
    c.rect(4, 1, 11, 14, '4').rect(4, 1, 4, 14, '5').rect(11, 1, 11, 14, '3').rect(4, 14, 11, 14, '2')
    for y in (3, 5, 7):
        c.rect(6, y, 9, y, '2')
    c.rect(5, 9, 10, 9, 'd').put(5, 9, 'e')
    c.rect(6, 11, 7, 12, 'c').rect(8, 12, 9, 13, 'c').put(7, 11, 'e').put(9, 12, 'e')
    return c.outline().rows()


ITEMS = {
    'trial_writ': ('Trial Writ', 'Escrito da Prova'),
    'tessera_vesper': ('Tessera of Vesper', 'Tessera de Vesper'),
    'tessera_strigoi': ('Tessera of the Strigoi', 'Tessera dos Strigoi'),
    'tessera_lilin': ('Tessera of the Lilin', 'Tessera dos Lilin'),
    'tessera_draugr': ('Tessera of the Draugr', 'Tessera dos Draugr'),
    'cellar_key': ("Rada's Cellar Key", 'Chave do Por\u00e3o de Rada'),
    'verdant_seal': ("Naamah's Verdant Seal", 'Selo Verdejante de Naamah'),
    'unpaid_writ': ("Steinar's Unpaid Writ", 'Escrito Impago de Steinar'),
    'heirloom_vesper': ("Maren's Hand Glass", 'Espelho de M\u00e3o de Maren'),
    'heirloom_strigoi': ("Rada's Spoon", 'Colher de Rada'),
    'heirloom_lilin': ("Naamah's Last Page", '\u00daltima P\u00e1gina de Naamah'),
    'heirloom_draugr': ("Steinar's Grey Horseshoe", 'Ferradura Cinzenta de Steinar'),
    'tessera_frost': ('Tessera of Frostfang', 'Tessera de Frostfang'),
    'tessera_moonhowl': ('Tessera of the Moonhowl', 'Tessera dos Moonhowl'),
    'tessera_bloodmaw': ('Tessera of the Bloodmaw', 'Tessera dos Bloodmaw'),
    'tessera_thornhide': ('Tessera of the Thornhide', 'Tessera dos Thornhide'),
    'tessera_bjorn': ('Tessera of the Bjorn', 'Tessera dos Bjorn'),
    'heirloom_frost': ("Eyvind's Scarf", 'Lenço do Eyvind'),
    'heirloom_moonhowl': ("Ysolt's Lamp", 'Lamparina de Ysolt'),
    'heirloom_bloodmaw': ("Dagan's Second Bowl", 'A Segunda Tigela de Dagan'),
    'heirloom_thornhide': ("Hesper's Water Jar", 'Jarra d\'\u00c1gua de Hesper'),
    'heirloom_bjorn': ("Bjarnulf's Horn", 'Corno de Bjarnulf'),
    'tessera_dawn': ('Tessera of the Dawn Order', 'Tessera da Ordem da Alvorada'),
    'tessera_gunwarden': ('Tessera of the Gunwardens', 'Tessera dos Gunwardens'),
    'tessera_arcanum': ('Tessera of the Arcanum', 'Tessera do Arcanum'),
    'tessera_nightblade': ('Tessera of the Nightblades', 'Tessera dos Nightblades'),
    'heirloom_dawn': ("Alys Marrable's Letter", 'Carta de Alys Marrable'),
    'heirloom_gunwarden': ("Dorcas's Silver Ball", 'Bola de Prata de Dorcas'),
    'heirloom_arcanum': ("Quell's Exam Slate", 'Lousa de Prova de Quell'),
    'heirloom_nightblade': ("Lamb's Whistle", 'Apito de Lamb'),
}


def item(id, en, pt):
    (A / 'models/item').mkdir(parents=True, exist_ok=True)
    (A / 'items').mkdir(parents=True, exist_ok=True)
    (A / 'models/item' / (id + '.json')).write_text(json.dumps({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + id}}))
    (A / 'items' / (id + '.json')).write_text(json.dumps({'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + id}}))
    for code, text in (('en_us', en), ('pt_br', pt)):
        p = LANG / (code + '.json')
        d = json.loads(p.read_text(encoding='utf-8'))
        d['item.noctis.' + id] = text
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def main():
    images = {'trial_writ': draw(writ(), 'parch', 'blood'), 'tessera_vesper': draw(tessera_vesper(), 'crimson', 'gold'),
              'tessera_strigoi': draw(tile(strigoi_face), 'rot', 'moss'), 'tessera_lilin': draw(tile(lilin_face), 'violet', 'garnet'),
              'tessera_draugr': draw(tile(draugr_face), 'pewter', 'steel'),
              'cellar_key': draw(cellar_key(), 'iron', 'moss'), 'verdant_seal': draw(verdant_seal(), 'garnet', 'moss'),
              'unpaid_writ': draw(unpaid_writ(), 'parch', 'opal'),
              'heirloom_vesper': draw(heirloom_vesper(), 'gold', 'glass', 'crimson'),
              'heirloom_strigoi': draw(heirloom_strigoi(), 'wood', 'moss'),
              'heirloom_lilin': draw(heirloom_lilin(), 'parch', 'violet', 'gold'),
              'heirloom_draugr': draw(heirloom_draugr(), 'steel', 'pewter'),
              'tessera_frost': draw(tile(frost_face), 'rime', 'silver'), 'tessera_moonhowl': draw(tile(moonhowl_face), 'nightblue', 'silver'),
              'tessera_bloodmaw': draw(tile(bloodmaw_face), 'oxblood', 'bone'), 'tessera_thornhide': draw(tile(thornhide_face), 'bark', 'moss'),
              'tessera_bjorn': draw(tile(bjorn_face), 'copper', 'bone'),
              'heirloom_frost': draw(heirloom_frost(), 'moon', 'snow'), 'heirloom_moonhowl': draw(heirloom_moonhowl(), 'tan', 'moon'),
              'heirloom_bloodmaw': draw(heirloom_bloodmaw(), 'wood', 'rust'), 'heirloom_thornhide': draw(heirloom_thornhide(), 'tan', 'moss'),
              'heirloom_bjorn': draw(heirloom_bjorn(), 'bone', 'gold'),
              'tessera_dawn': draw(tile(dawn_face), 'gold', 'parch'), 'tessera_gunwarden': draw(tile(gunwarden_face), 'steel', 'silver'),
              'tessera_arcanum': draw(tile(arcanum_face), 'nightblue', 'moss'), 'tessera_nightblade': draw(tile(nightblade_face), 'pewter', 'silver'),
              'heirloom_dawn': draw(heirloom_dawn(), 'parch', 'gold'), 'heirloom_gunwarden': draw(heirloom_gunwarden(), 'steel', 'silver'),
              'heirloom_arcanum': draw(heirloom_arcanum(), 'wood', 'bone'), 'heirloom_nightblade': draw(heirloom_nightblade(), 'pewter', 'moon')}
    for id, im in images.items():
        save('item', id, im)
        item(id, *ITEMS[id])
    if '--sheet' in sys.argv:
        sheet(list(images.values()), sys.argv[sys.argv.index('--sheet') + 1], columns=8)
    print(len(images), 'items')


if __name__ == '__main__':
    main()
