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
              'unpaid_writ': draw(unpaid_writ(), 'parch', 'opal')}
    for id, im in images.items():
        save('item', id, im)
        item(id, *ITEMS[id])
    if '--sheet' in sys.argv:
        sheet(list(images.values()), sys.argv[sys.argv.index('--sheet') + 1], columns=8)
    print(len(images), 'items')


if __name__ == '__main__':
    main()
