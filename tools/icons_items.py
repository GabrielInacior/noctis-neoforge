"""Final-stage redraw of the item icons the 0.3 audit found heavier or blobbier than vanilla.

  python tools/icons_items.py     (runs after tools/curios.py, see tools/generate.py)

Every sprite is judged against the vanilla sprite of its kind at 1x and 8x.  The three Codex books use
the tilted open-book footprint of vanilla's book family (lit cover edge upper left, hinge groove, page
block along the lower edge) with a faction cover, gold corners and a 3-px emblem; the ingots use the
slanted bar of iron_ingot and gold_ingot; the dusts are a small heap like glowstone_dust and gunpowder;
cinder_opal and eclipse_shard follow the compact footprints of emerald and echo_shard.  1px outline in
a darker tone of the material (never black), 3-5 tone ramps, light from the upper left, no stray pixels.

Sheet: docs/gallery/icons-books-gems-0.3.png (vanilla row on top, a silhouette row under each icon).
"""
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import ROOT, TEX, draw, ring  # noqa: E402
from icons_pass import Canvas  # noqa: E402

ITEM = TEX / 'item'


class Sprite:
    """A 16x16 grid of tone characters painted from Canvas masks, outlined and relit by atelier.draw."""

    def __init__(self, rows=None):
        self.g = [list(r) for r in rows] if rows else [['.'] * 16 for _ in range(16)]

    def fill(self, mask, ch):
        for x, y in mask:
            self.g[y][x] = ch
        return mask

    def bevel(self, mask, base, digits='012345', hi=1, lo=1):
        """Fill a mask with tone `base`: edge cells facing the light a tone up, the others a tone down."""
        for x, y in mask:
            up, left, down, right = ((x + i, y + j) in mask for i, j in ((0, -1), (-1, 0), (0, 1), (1, 0)))
            lit, dark = (not up) or (not left), (not down) or (not right)
            t = base + (hi if lit and not dark else -lo if dark and not lit else 0)
            self.g[y][x] = digits[max(1, min(5, t))]
        return mask

    def px(self, x, y, ch):
        if 0 <= x < 16 and 0 <= y < 16:
            self.g[y][x] = ch

    def image(self, *ramps):
        return draw(ring([''.join(r) for r in self.g], corners=False), *ramps)


# ---------------------------------------------------------------- books
# The footprint of vanilla's book, drawn in tone letters, translated to ours:
#   0 outline  1 hinge groove  2 cover shade  3 cover  4 cover light | b..f page tones (parchment)
VANILLA_BOOK = """
................
........aaa.....
......aabcda....
....aabccccca...
..aabcccecccca..
aabdcccccecccda.
abdcceccccecccea
aabccceccccceef.
aagbcccccceehgh.
ibjgbdcceehgghae
.ibjgbeehgghaeii
..ibjghgghaeii..
...ibjgheeii....
....ibeeii......
.....iii........
................""".strip('\n').split('\n')
# a 0, b 2, c 3, d 4, e 1 -> written below explicitly; f page-dark, g page-light, h page-mid, i 0, j page-top
TO_TONES = str.maketrans({'a': '0', 'b': '2', 'c': '3', 'd': '4', 'e': '1', 'f': 'b', 'g': 'e', 'h': 'd', 'i': '0', 'j': 'f'})

EMBLEMS = {   # 3x3, gold, painted on the cover just left of the hinge
    'sun': ['.E.', 'EFE', '.E.'],
    'wolf': ['E.E', 'EEE', '.E.'],
    'drop': ['.E.', 'EFE', '.E.'],
    'moon': ['EE.', 'E..', 'EE.'],
}
BOOKS = {
    'codex_dawn': ('sun', 'sun'),        # (emblem, cover ramp)
    'codex_frost': ('wolf', 'moon'),
    'codex_vesper': ('drop', 'crimson'),
}


def book(name):
    emblem, cover = BOOKS[name]
    s = Sprite([r.translate(TO_TONES) for r in VANILLA_BOOK])
    for j, row in enumerate(EMBLEMS[emblem]):
        for i, ch in enumerate(row):
            if ch != '.':
                s.px(6 + i, 5 + j, ch)
    if name == 'codex_vesper':          # a pair of fangs under the drop
        s.px(6, 8, 'D')
        s.px(8, 8, 'D')
    for x, y in ((2, 6), (3, 6)):       # gold corner on the lit spine edge
        s.px(x, y, 'E')
    return s.image(cover, 'parch', 'gold')


# ---------------------------------------------------------------- ingots
def ingot(top, mid, side, band=None):
    s = Sprite()
    C = Canvas
    s.bevel(C.poly([(1.5, 8), (4.5, 3.4), (14.6, 3.4), (11.6, 8)]), 4)
    s.fill(C.rect(2, 8, 12, 12), mid)
    s.fill(C.rect(2, 11, 12, 12), '2')
    s.fill(C.poly([(11.6, 8), (14.6, 3.4), (14.6, 7.6), (11.6, 12)]), side)
    for x in range(5, 14):
        s.px(x, 3, '5')
    s.px(1, 8, '4')
    for y in range(8, 12):
        s.px(2, y, '4')
    if band:
        for y in range(8, 12):
            s.px(6, y, band)
            s.px(7, y, band)
        s.px(8, 6, band)
        s.px(9, 6, band)
    return s


def silver_ingot():
    return ingot('silver', '3', '2').image('silver')


def gehenite_ingot():
    s = ingot('obsid', '3', '2')
    for x, y in ((4, 9), (5, 10), (7, 8), (8, 9), (9, 10), (10, 5), (12, 5)):
        s.px(x, y, 'e')
    s.px(6, 6, 'f')
    return s.image('blackiron', 'ichor')


def vermilion_ingot():
    s = ingot('crimson', '3', '2', band='E')
    return s.image('crimson', 'rust', 'gold')


# ---------------------------------------------------------------- dusts
def heap(mask_pts, base):
    s = Sprite()
    s.bevel(Canvas.poly(mask_pts), base)
    return s


HEAP = [(8, 3.6), (10.4, 6.6), (12.4, 9.6), (14.2, 12.2), (11, 13.8), (5, 13.8), (1.8, 12.2), (3.6, 9.6), (5.6, 6.6)]


def moon_dust():
    s = heap(HEAP, 3)
    for x, y in ((8, 4), (7, 5), (8, 5), (6, 7), (7, 7), (5, 9), (9, 8), (4, 11), (7, 10)):
        s.px(x, y, '5')
    for x, y in ((8, 9), (10, 10), (6, 12), (11, 12), (9, 13), (12, 12), (3, 12)):
        s.px(x, y, '2')
    for x, y in ((8, 7), (6, 10), (10, 8)):
        s.px(x, y, 'f')
    for x, y in ((7, 11), (11, 11)):
        s.px(x, y, 'e')
    s.px(8, 1, 'f')                 # a lifted mote
    s.px(8, 2, 'e')
    s.px(13, 5, 'e')
    return s.image('moon', 'silver')


def grave_dust():
    s = heap(HEAP, 3)
    for x, y in ((8, 4), (7, 5), (8, 5), (6, 7), (7, 7), (5, 9), (9, 8), (4, 11)):
        s.px(x, y, '4')
    for x, y in ((8, 9), (10, 10), (6, 12), (11, 12), (9, 13), (12, 12), (3, 12)):
        s.px(x, y, '2')
    for x, y in ((7, 8), (10, 7), (6, 11), (9, 11)):          # bone chips
        s.px(x, y, 'e')
    for x, y in ((8, 8), (10, 8), (7, 11)):
        s.px(x, y, 'd')
    s.px(11, 5, 'd')
    s.px(11, 4, 'c')
    return s.image('ash', 'bone')


# ---------------------------------------------------------------- gems
def cinder_opal():
    s = Sprite()
    C = Canvas
    s.bevel(C.disc(8, 8.6, 6.0, 4.6), 3)
    for x, y in ((4, 5), (5, 4), (6, 4), (7, 4), (4, 6)):
        s.px(x, y, '5')
    for x, y in ((11, 9), (10, 10), (9, 11), (12, 8)):
        s.px(x, y, '2')
    for x, y in ((9, 6), (6, 9), (10, 8), (5, 7), (8, 10)):       # cyan fire flecks
        s.px(x, y, 'd')
    for x, y in ((9, 5), (7, 8)):
        s.px(x, y, 'f')
    return s.image('opal', 'spirit')


def eclipse_shard():
    s = Sprite()
    C = Canvas
    shard = C.poly([(1.2, 1.2), (5, .8), (15, 10.8), (15, 15), (10.8, 14.6), (.8, 5)])
    s.bevel(shard, 3)
    s.fill(C.poly([(3.4, 3.6), (5, 3), (12.6, 11), (12, 12.6), (3.6, 5)]), '2')
    for x, y in ((2, 3), (3, 2), (4, 2), (5, 3), (6, 4), (7, 5), (8, 6)):     # the corona on the lit edge
        s.px(x, y, 'd')
    for x, y in ((3, 3), (4, 3)):
        s.px(x, y, 'f')
    for x, y in ((12, 12), (13, 12), (13, 13), (12, 13)):                     # a dark core at the base
        s.px(x, y, '1')
    s.px(10, 6, 'e')
    return s.image('ink', 'opal')


ICONS = dict(codex_dawn=lambda: book('codex_dawn'), codex_frost=lambda: book('codex_frost'),
             codex_vesper=lambda: book('codex_vesper'), silver_ingot=silver_ingot, gehenite_ingot=gehenite_ingot,
             vermilion_ingot=vermilion_ingot, moon_dust=moon_dust, grave_dust=grave_dust, cinder_opal=cinder_opal,
             eclipse_shard=eclipse_shard)


# ---------------------------------------------------------------- sheet
def vanilla_sprites(names):
    jar = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'
    out = []
    with zipfile.ZipFile(jar) as z:
        for n in names:
            out.append(Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/item/{n}.png'))).convert('RGBA'))
    return out


def gallery(done):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from ui import Font
    font = Font()
    van_books = ['book', 'enchanted_book', 'writable_book', 'knowledge_book']
    van_gems = ['iron_ingot', 'gold_ingot', 'copper_ingot', 'echo_shard', 'amethyst_shard', 'emerald', 'lapis_lazuli', 'glowstone_dust',
                'gunpowder', 'redstone', 'sugar', 'bone_meal']
    van = vanilla_sprites(van_books + van_gems)
    extra = [n for n in ('royal_garnet', 'ember_core', 'hollow_eye', 'void_eye', 'vesper_heart', 'cinder_heart', 'elder_heart', 'oath_vesper',
                         'oath_frost', 'oath_dawn') if (ITEM / f'{n}.png').is_file()]
    cell = 46
    cols = 14
    ours = list(done) + extra
    rows = 2 + (len(ours) + cols - 1) // cols * 1
    W, H = cols * cell + 8, 12 + 2 * 40 + 14 + ((len(ours) + cols - 1) // cols) * 58 + 20
    sheet = Image.new('RGBA', (W, H), (24, 18, 30, 255))
    SIL = (206, 204, 214, 255)

    def sil(im):
        o = Image.new('RGBA', (18, 18), SIL)
        for yy in range(16):
            for xx in range(16):
                if im.getpixel((xx, yy))[3]:
                    o.putpixel((xx + 1, yy + 1), (0, 0, 0, 255))
        return o

    def put(im, x, y, label):
        bg = Image.new('RGBA', (18, 18), (139, 139, 139, 255))        # the inventory slot colour
        bg.alpha_composite(im, (1, 1))
        sheet.alpha_composite(bg, (x + 9, y))
        sheet.alpha_composite(sil(im), (x + 9, y + 19))
        if label:
            font.draw(sheet, x + 1, y + 39, font.fit(label, cell - 2), '#a89aa4', False)

    y = 3
    font.draw(sheet, 4, y, 'Vanilla book, gem, ingot and dust sprites for scale (top), then the Noctis icons: icon on the slot colour, mask below', '#d3c1bf', False)
    y += 12
    for i, v in enumerate(van):
        put(v, 4 + (i % cols) * cell, y + (i // cols) * 40, None)
    y += ((len(van) + cols - 1) // cols) * 40 + 4
    for i, name in enumerate(ours):
        im = done[name] if name in done else Image.open(ITEM / f'{name}.png').convert('RGBA')
        put(im, 4 + (i % cols) * cell, y + (i // cols) * 58, name.replace('_', ' '))
    sheet = sheet.crop((0, 0, W, y + ((len(ours) + cols - 1) // cols) * 58 + 4))
    out = ROOT / 'docs/gallery/icons-books-gems-0.3.png'
    sheet.resize((sheet.width * 7, sheet.height * 7), Image.NEAREST).save(out)
    return out


def main():
    done = {}
    for name, fn in ICONS.items():
        im = fn()
        assert im.size == (16, 16)
        im.save(ITEM / f'{name}.png')
        done[name] = im
    print(len(done), 'icons redrawn;', gallery(done).name)


if __name__ == '__main__':
    main()
