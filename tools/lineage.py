"""Client and data resources for the twelve bloodlines in br.noctis.Bloodline.

Run from the project root: python tools/lineage.py [--review DIR]. Writes the twelve Oath sprites,
the nine new signature weapons with their socket overlays, Silver Shot, the Blunderbuss, the Cinder
Heart and the Void Eye, their recipes (exactly as the Codex lists them), English names, and the
twelve Grimoire menu backgrounds textures/gui/book_<id>.png (316x226, same panel geometry as the
pact books made by tools/paint.py). Lang files are read, merged and written back. Pillow only.

Weapons are drawn from shapes on a 16x16 canvas: every filled pixel is shaded by its exposure
(lit where the shape faces up or left, shaded where it faces down or right), then outlined with a
tinted 4-connected outline by atelier.draw, so curves get the same banding as vanilla tools.
"""
import json
import math
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, RES, TEX, draw, mix, ramp, rgb, ring, save
from bjorn_decor import BRONZE, DARK_OAK, FIRE, KNOT7, OAK, WOAD     # the clan's shared materials (hall kit)

A = RES / 'assets/noctis'
D = RES / 'data/noctis'
JAVA = Path(__file__).resolve().parents[1] / 'src/main/java/br/noctis/Bloodline.java'


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2))


def no(x):
    return 'noctis:' + x


# ------------------------------------------------------------------ bloodlines (parsed from Java)
def lines():
    import re
    src = JAVA.read_text()
    out = []
    for m in re.finditer(r'new Line\("(\w+)", "([^"]+)", "([^"]+)", 0x([0-9a-f]+), "(\w+)", "([^"]+)"', src):
        out.append(dict(id=m.group(1), name=m.group(2), motto=m.group(3), hue='#' + m.group(4), weapon=m.group(5), weapon_name=m.group(6)))
    reagents = re.search(r'REAGENT = \{(.*?)\};', src, re.S).group(1)
    for l, r in zip(out, re.findall(r'"([\w:]+)"', reagents)):
        l['reagent'] = r
    assert len(out) == len(PACT_LINES_ORDER), len(out)
    return out


# Werewolves are lines 4-7 and 12 (Bloodline.BY_PACT); the other pacts own four lines each.
PACT_LINES_ORDER = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn',
                    'gunwarden', 'arcanum', 'nightblade', 'bjorn']
PACT_OF = {l: (1 if l == 'bjorn' else i // 4) for i, l in enumerate(PACT_LINES_ORDER)}   # 0 vampire, 1 werewolf, 2 hunter
LINES = lines()
OATH_NAMES = {
    'vesper': 'Oath of House Vesper', 'strigoi': 'Oath of the Strigoi Brood', 'lilin': 'Oath of the Lilin Coven',
    'draugr': 'Oath of the Draugr Host', 'frost': 'Oath of Frostfang', 'moonhowl': 'Oath of the Moonhowl Pack',
    'bloodmaw': 'Oath of the Bloodmaw', 'thornhide': 'Oath of the Thornhide Circle', 'dawn': 'Oath of the Dawn Order',
    'gunwarden': 'Oath of the Gunwardens', 'arcanum': 'Oath of the Arcanum', 'nightblade': 'Oath of the Nightblades',
    'bjorn': 'Oath of Bjornheim Hold',
}
MINERAL = ['noctis:bloodstone', 'noctis:moonsteel', 'noctis:sunstone']
TROPHY = ['noctis:vesper_heart', 'noctis:fang_crown', 'noctis:dawn_sigil']
OLD = {'crimson_scythe', 'moonclaw', 'sunlance'}


# ------------------------------------------------------------------ shape canvas
class Canvas:
    """Material per pixel; key is the ramp slot character set ('0'..'5', 'a'..'f', 'A'..'F', 'u'..'z')."""
    KEYS = ['012345', 'abcdef', 'ABCDEF', 'uvwxyz']

    def __init__(self):
        self.m = [[None] * 16 for _ in range(16)]
        self.fixed = {}

    def set(self, x, y, mat):
        x, y = int(x), int(y)
        if 0 <= x < 16 and 0 <= y < 16:
            self.m[y][x] = mat

    def clear(self, x, y):
        self.set(x, y, None)
        self.fixed.pop((int(x), int(y)), None)

    def fix(self, x, y, mat, level):
        """Pin a pixel to one tone, bypassing the automatic shading."""
        self.set(x, y, mat)
        self.fixed[(x, y)] = level

    def line(self, x0, y0, x1, y1, mat, width=1.0):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for y in range(16):
                for x in range(16):
                    if math.hypot(x + .5 - (cx + .5), y + .5 - (cy + .5)) <= width / 2:
                        self.set(x, y, mat)

    def pixels(self, pts, mat):
        for x, y in pts:
            self.set(x, y, mat)

    def disc(self, cx, cy, r, mat):
        for y in range(16):
            for x in range(16):
                if math.hypot(x + .5 - cx, y + .5 - cy) <= r:
                    self.set(x, y, mat)

    def poly(self, pts, mat):
        for y in range(16):
            for x in range(16):
                if inside(x + .5, y + .5, pts):
                    self.set(x, y, mat)

    def arc(self, cx, cy, r0, r1, a0, a1, mat, taper=0.0):
        """Annulus sector, angles in degrees with 0 to the right and 90 up. taper thins the band
        toward a1 by raising the inner radius."""
        for y in range(16):
            for x in range(16):
                dx, dy = x + .5 - cx, -(y + .5 - cy)
                a = math.degrees(math.atan2(dy, dx))
                while a < a0:
                    a += 360
                if a > a1:
                    continue
                t = (a - a0) / (a1 - a0)
                if r0 + taper * t <= math.hypot(dx, dy) <= r1:
                    self.set(x, y, mat)

    def render(self, *ramps, outline=True, corners=False, spec=None):
        """Shade by exposure and draw. spec optionally marks extra highlight pixels."""
        def filled(x, y, mat=None):
            if not (0 <= x < 16 and 0 <= y < 16) or self.m[y][x] is None:
                return False
            return mat is None or self.m[y][x] == mat
        rows = []
        for y in range(16):
            r = ''
            for x in range(16):
                mat = self.m[y][x]
                if mat is None:
                    r += '.'
                    continue
                keys = self.KEYS[mat]
                if (x, y) in self.fixed:
                    r += keys[self.fixed[(x, y)]]
                    continue
                up, left = filled(x, y - 1, mat), filled(x - 1, y, mat)
                down, right = filled(x, y + 1, mat), filled(x + 1, y, mat)
                lit = (not up) + (not left)
                dark = (not down) + (not right)
                if lit and not dark:
                    lv = 5 if lit == 2 else 4
                elif dark and not lit:
                    lv = 1 if dark == 2 else 2
                elif lit and dark:
                    lv = 4 if (not up) and (not left) else 3 if not up or not left else 2
                    if lit > dark:
                        lv = 4
                    elif dark > lit:
                        lv = 2
                else:
                    lv = 3
                r += keys[lv]
            rows.append(r)
        if outline:
            rows = ring(rows, corners=corners)
        return draw(rows, *ramps)


def inside(x, y, pts):
    c = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def grid_img(rows, *ramps, relight=True):
    return draw(rows, *ramps, relight=relight)


# ------------------------------------------------------------------ signature weapons
BONE = RAMPS['bone']
VIOLET = ['#12081f', '#2a1240', '#4a2070', '#7038a4', '#9c60d0', '#d0a0ff']
ENDSTONE = ['#2e2c1c', '#5e5c40', '#999772', '#c9c79a', '#e6e4b8', '#fffee0']


def carrion_sickle():
    """Strigoi: a corroded crescent on a bone grip, a bat-wing guard."""
    c = Canvas()
    c.arc(7.6, 7.2, 3.6, 6.4, -30, 172, 0, taper=2.0)
    c.line(2, 13, 9, 7, 1, 1.5)
    c.pixels([(9, 8), (10, 7), (8, 6), (10, 9), (7, 7)], 2)                  # bat-wing guard
    c.pixels([(1, 14), (2, 14), (1, 13)], 2)                                 # pommel
    for x, y in [(4, 11), (6, 9)]:
        c.fix(x, y, 3, 2)                                                    # leather wraps
    im = c.render('rot', 'bone', 'obsid', 'leather')
    return im


def hemomancer_staff():
    c = Canvas()
    c.line(1.5, 14.5, 10, 6, 0, 1.6)
    c.arc(11.5, 4.5, 2.6, 4.0, -70, 200, 1)
    c.disc(11.5, 4.5, 2.2, 2)
    c.pixels([(9, 7), (10, 6), (8, 8)], 3)
    return c.render('sable', VIOLET, 'garnet', 'gold')


def grave_greatsword():
    """Draugr: a broad barrow blade with ember runes, black iron guard, skull pommel."""
    c = Canvas()
    c.poly([(4.5, 9.5), (13, 1), (15.2, 1.2), (15, 3), (6.5, 11.5)], 0)
    c.line(2.6, 7.6, 8.4, 13.4, 2, 1.5)
    c.line(1.5, 14.5, 4.5, 11.5, 2, 1.3)
    c.disc(1.6, 14.4, 1.4, 1)
    for i in range(5):
        c.fix(7 + i, 8 - i, 3, 4 if i % 2 else 3)
    return c.render('pewter', 'bone', 'blackiron', RAMPS['blood'])


def moonhowl_glaive():
    """Moonhowl: a broad, curved moon-silver glaive on a night-blue haft with a fur tassel."""
    c = Canvas()
    c.line(1.5, 14.5, 9, 7, 1, 1.5)
    c.poly([(8.4, 7.4), (8.6, 5.2), (10.2, 2.8), (12.6, 1.0), (15.7, .3), (14.9, 3.0), (13.2, 5.6), (11.2, 7.6), (9.8, 8.6)], 0)
    c.pixels([(13, 6), (14, 7)], 0)
    c.pixels([(7, 9), (6, 10), (7, 10), (6, 11)], 2)
    c.pixels([(9, 8), (8, 8)], 3)
    return c.render('silver', 'nightblue', 'fur', 'moon')


def ripper_cleaver():
    c = Canvas()
    c.poly([(6, 8), (11, 1.5), (15.5, 5.5), (10.5, 12)], 0)
    c.line(1.5, 14.5, 7.5, 9, 1, 1.6)
    c.clear(12, 4)
    for x, y in [(15, 6), (14, 8), (13, 9), (12, 11)]:
        c.clear(x, y)
    for x, y in [(11, 10), (12, 9), (13, 7)]:
        c.fix(x, y, 2, 3)
    return c.render('iron', 'bone', 'blood', 'leather')


def thornroot_staff():
    c = Canvas()
    c.line(1.5, 14.5, 10, 6, 0, 1.6)
    c.arc(11, 5, 2.2, 3.6, -40, 230, 0)
    c.disc(11, 5, 1.8, 1)
    for x, y in [(4, 10), (7, 9), (6, 7), (9, 4)]:
        c.set(x, y, 0)
    c.pixels([(13, 9), (14, 8), (14, 9)], 2)
    return c.render('bark', 'venom', 'moss', 'gold')


def silver_flintlock():
    c = Canvas()
    c.poly([(5, 4.5), (15.5, 4.5), (15.5, 6.5), (5, 6.5)], 0)        # barrel
    c.poly([(3, 4.5), (8, 4.5), (8, 8), (6.5, 9), (4.5, 13.5), (1, 13.5), (1, 11), (3.5, 8)], 1)   # stock and grip
    c.pixels([(4, 3), (5, 3), (4, 2)], 0)                             # hammer
    c.pixels([(6, 9), (7, 9), (7, 10), (6, 10)], 2)
    c.pixels([(1, 13), (2, 13), (3, 13), (1, 12)], 2)
    return c.render('silver', 'wood', 'brass', 'gold')


def sigil_tome():
    """Arcanum: a teal-bound grimoire, gilt corners and a glowing sigil ring on the cover."""
    c = Canvas()
    c.poly([(2, 1.5), (13, 1.5), (13, 14), (2, 14)], 0)          # cover
    c.poly([(13, 2.5), (14.5, 2.5), (14.5, 14.5), (13, 14.5)], 1)  # page block
    c.poly([(2, 1.5), (3.5, 1.5), (3.5, 14), (2, 14)], 2)        # gilt spine
    for x, y in [(12, 2), (11, 2), (12, 3), (12, 13), (11, 13), (12, 12)]:
        c.set(x, y, 2)
    im = c.render('teal', 'parch', 'gold', 'spirit')
    sig = ['..zyz..', '.y...y.', 'z..x..z', 'y.xwx.y', 'z..x..z', '.y...y.', '..zyz..']
    sp = RAMPS['spirit']
    tone = dict(w=sp[5], x=sp[4], y=sp[4], z=sp[3])
    for j, r in enumerate(sig):
        for i, k in enumerate(r):
            if k != '.':
                im.putpixel((5 + i, 4 + j), rgb(tone[k]))
    for y in range(3, 14):
        if y % 2:
            im.putpixel((13, y), rgb(RAMPS['parch'][2]))
    return im


def twin_kukris():
    """Nightblades: two crossed kukris, forward-bent blades on sable grips with brass bolsters."""
    c = Canvas()

    def knife(blade, grip, flip):
        f = (lambda x: 15.99 - x) if flip else (lambda x: x)
        c.poly([(f(4.5), 10.5), (f(8), 6), (f(11), 3), (f(14.5), .8), (f(14.2), 2.5), (f(12.5), 5.5), (f(9.5), 9), (f(6.5), 11.5)], blade)
        c.line(f(1.5), 14.5, f(4.5), 11.5, grip, 1.4)
        c.pixels([(int(f(4.5)), 11), (int(f(5.5)), 11)], 2)
    knife(3, 1, True)
    knife(0, 1, False)
    return c.render('steel', 'sable', 'brass', 'pewter')


WEAPONS = dict(skullsplitter=lambda: greataxe(5), carrion_sickle=carrion_sickle, hemomancer_staff=hemomancer_staff, grave_greatsword=grave_greatsword,
               moonhowl_glaive=moonhowl_glaive, ripper_cleaver=ripper_cleaver, thornroot_staff=thornroot_staff,
               silver_flintlock=silver_flintlock, sigil_tome=sigil_tome, twin_kukris=twin_kukris)


# ------------------------------------------------------------------ Bjornheim greataxes
# Drawn on the diagonal of vanilla's axe icons inside their footprint (x 2-14, y 1-14 with the outline): a
# long haft from the bottom-left corner, a bearded head on its upper end whose edge faces down-right, a
# bronze spike over the head, a woad-blue tassel under it. The head is drawn in (a, b) space, a = x + y
# across the haft and b = x - y along it, so its horn and beard stay square to the haft.
def _ab(poly, dy=-1):
    return [((a + b) / 2, (a - b) / 2 + dy) for a, b in poly]


#          poll end        neck           horn            edge top        edge middle    edge foot       beard tip       beard hook     neck foot      poll foot
AXE_HEADS = {
    0: [(13.0, 5.2), (15.4, 6.6), (18.4, 7.6), (20.4, 6.2), (21.0, 3.8), (20.0, 0.8), (18.4, -0.8), (16.6, 0.6), (14.6, 1.6), (13.0, 2.6)],
    1: [(12.0, 6.0), (15.0, 7.5), (18.5, 9.0), (21.0, 7.0), (22.0, 4.0), (21.2, 0.5), (19.0, -2.5), (17.5, -0.5), (15.0, 1.5), (12.0, 2.0)],
    2: [(12.0, 6.0), (15.0, 7.5), (18.5, 9.0), (21.0, 7.0), (22.0, 4.0), (21.4, 0.0), (19.8, -3.6), (17.8, -1.0), (15.0, 1.5), (12.0, 2.0)],
    3: [(11.4, 6.6), (14.6, 8.0), (18.4, 9.8), (21.0, 7.2), (22.0, 4.0), (21.4, 0.0), (19.8, -3.6), (17.6, -0.8), (15.0, 1.5), (12.0, 2.0)],
    4: [(11.6, 6.6), (14.6, 8.2), (18.4, 9.8), (21.0, 7.4), (22.3, 4.0), (21.6, -0.2), (20.2, -4.2), (17.8, -1.0), (15.0, 1.2), (11.6, 1.6)],
    5: [(11.0, 6.6), (14.6, 8.0), (18.4, 9.8), (21.2, 7.6), (22.4, 4.2), (21.6, 0.2), (19.4, -3.4), (17.2, -0.8), (14.8, 1.0), (11.4, 1.0)],   # Skullsplitter
}
# the heads above are drawn large; pull them in toward the neck so the haft stays the longest part of the icon, as in vanilla's axes
AXE_HEADS_BIG = AXE_HEADS      # tools/held.py stands these full-size heads up for the 3D model
AXE_HEADS = {t: [(11.0 + (a - 11.0) * .8, 3.0 + (b - 3.0) * .85) for a, b in p] for t, p in AXE_HEADS.items()}
#             head steel  trim
AXE_TIERS = [('pewter', 'iron'), ('iron', 'brass'), ('silver', 'gold'), ('blackiron', 'gold'), ('snow', 'gold'), ('charcoal', 'bone')]
ALGIZ = [(10, 5), (10, 6), (10, 7), (9, 4), (11, 4)]           # the Algiz rune: a stem with two raised arms


def tone(ramp, lv):
    return rgb(ramp[lv])


def greataxe(tier):
    """tier 0-4: Initiate to Eternal; 5: Skullsplitter (blackened steel, a skull in the head, a glowing split)."""
    head, trim = AXE_TIERS[tier]
    c = Canvas()
    c.line(3.2, 13.2, 11.5, 4.0, 1, 1.0)
    c.poly(_ab(AXE_HEADS[tier]), 0)
    c.pixels([(12, 3), (13, 2)] if tier else [(12, 3)], 2)   # spike
    c.pixels([(3, 13)], 2)                                  # pommel cap
    c.pixels([(7, 9), (6, 10)], 2)                          # socket collar under the head
    if tier >= 1:
        c.pixels([(4, 12)], 2)                              # a bronze ring at the grip's foot
    c.pixels([(7, 10), (7, 11)], 3)                         # woad tassel, hanging from the collar
    if tier >= 2:                                           # a bronze rim along the edge of the bit
        for y in range(16):
            for x in range(15):
                if c.m[y][x] == 0 and c.m[y][x + 1] is None and x >= 11 and y >= 3:
                    c.fix(x, y, 2, 4 if y < 6 else 3)
    im = c.render(head, OAK, trim, WOAD)
    if tier in (2, 3, 4):
        ramp = FIRE if tier == 4 else WOAD
        for (x, y), lv in zip(ALGIZ, (4, 5, 4, 4, 4) if tier > 2 else (3, 3, 3, 3, 3)):
            im.putpixel((x, y), tone(ramp, lv))
    if tier == 5:
        bone = RAMPS['bone']
        skull = ['.bbb.', 'bbbbb', 'b0b0b', 'bbbbb', '.b.b.']
        for j, r in enumerate(skull):
            for i, k in enumerate(r):
                if k != '.':
                    im.putpixel((8 + i, 4 + j), tone(bone, 0 if k == '0' else 4 if (i + j) < 4 else 3))
        for (x, y), lv in zip([(10, 3), (10, 4), (10, 5), (10, 6), (10, 7), (11, 8)], (4, 5, 5, 5, 4, 4)):
            im.putpixel((x, y), tone(WOAD, lv))
    return im


# ------------------------------------------------------------------ other items
def silver_shot():
    c = Canvas()
    for cx, cy in [(5, 11), (11, 11.5), (8, 6.5)]:
        c.disc(cx, cy, 2.6, 0)
    im = c.render('silver', outline=True)
    for x, y in [(4, 9), (10, 10), (7, 5)]:
        im.putpixel((x, y), (255, 255, 255, 255))
    return im


def blunderbuss():
    """A flared brass blunderbuss on a walnut stock, iron lock and muzzle rim."""
    c = Canvas()
    c.line(5, 11, 11, 5, 0, 2.0)                                         # barrel
    c.poly([(9.8, 4.6), (11.6, 1.0), (15.2, 4.6), (11.6, 6.4)], 0)       # flaring bell
    c.line(11.8, .6, 15.6, 4.4, 2, 1.3)                                  # muzzle rim
    c.poly([(.5, 13), (3.5, 9.5), (8, 9), (5.5, 12), (3.5, 15.5), (.5, 15.5)], 1)  # stock
    c.pixels([(6, 11), (7, 11), (7, 12)], 2)
    for i in (1, 3):
        c.fix(6 + i, 9 - i, 3, 4)
    return c.render('brass', 'wood', 'iron', 'gold')


def cinder_heart():
    """Vharn's heart: obsidian with molten cracks and smoking vessel stubs."""
    c = Canvas()
    for y in range(16):
        for x in range(16):
            X, Y = (x + .5 - 8) / 6.6, -(y + .5 - 9.2) / 6.2
            if (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3 <= 0:
                c.set(x, y, 0)
    c.pixels([(6, 1), (6, 2), (7, 2), (10, 0), (10, 1), (11, 1), (10, 2)], 0)
    im = c.render('obsid')
    opal = RAMPS['opal']
    crack = [(8, 4, 5), (8, 5, 4), (7, 6, 4), (7, 7, 3), (6, 8, 3), (5, 9, 2), (8, 7, 4), (9, 8, 3), (10, 9, 3), (11, 9, 2),
             (9, 10, 3), (9, 11, 2), (8, 12, 2), (4, 6, 3), (5, 7, 2), (11, 5, 3), (12, 6, 2)]
    for x, y, lv in crack:
        im.putpixel((x, y), rgb(opal[min(5, lv + 1)]))
    for x, y in [(6, 1), (10, 0)]:
        im.putpixel((x, y), rgb(opal[4]))
    return im


def void_eye():
    """Nyx's eye: a violet iris with a slit pupil, set in pale End stone."""
    c = Canvas()
    c.poly([(.5, 8), (4, 4), (8, 2.5), (12, 4), (15.5, 8), (12, 12), (8, 13.5), (4, 12)], 1)
    c.disc(8, 8, 3.8, 0)
    im = c.render(VIOLET, ENDSTONE)
    for y in range(5, 11):
        im.putpixel((8, y), rgb('#05030a'))
        if 6 <= y <= 9:
            im.putpixel((7, y), rgb('#120a20'))
    im.putpixel((6, 6), (255, 255, 255, 255))
    im.putpixel((6, 7), rgb(VIOLET[5]))
    return im


MISC = dict(silver_shot=silver_shot, blunderbuss=blunderbuss, cinder_heart=cinder_heart, void_eye=void_eye)


# ------------------------------------------------------------------ oaths
from palette import LINES as PALETTE


def hexmix(a, b, t):
    p, q = rgb(a), rgb(b)
    return '#%02x%02x%02x' % tuple(round(p[i] + (q[i] - p[i]) * t) for i in range(3))


def shades(c, at=3):
    """Six-step ramp around one colour (placed at level at): darker steps cool toward violet-black,
    lighter steps warm toward cream, like the vanilla hue-shifted ramps (same as tools/decor.py)."""
    out = []
    for lv in range(6):
        d = lv - at
        if d < 0:
            out.append(hexmix(c, '#0a0610', min(.92, -d * .28)))
        elif d > 0:
            out.append(hexmix(c, '#fff6e6', min(.85, d * .3)))
        else:
            out.append(c)
    return out


def _emblems():
    """The 7x7 emblems of tools/decor.py, read from its source so this generator does not import (and
    depend on the state of) the whole decor module. Bjornheim falls back to a rune knot drawn here."""
    import ast
    tree = ast.parse((Path(__file__).resolve().parent / 'decor.py').read_text(encoding='utf8'))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == 'EMBLEM' for t in node.targets):
            for k, v in zip(node.value.keys, node.value.values):
                try:
                    out[ast.literal_eval(k)] = ast.literal_eval(v)
                except ValueError:      # an entry built by code (not a literal): skip it
                    pass
    out.setdefault('bjorn', list(KNOT7))        # the rune knot of the Bjornheim kit (tools/bjorn_decor.py)
    return out


EMBLEM = _emblems()


def stamp(im, emblem, x0, y0, light, dark=None):
    for j, r in enumerate(emblem):
        for i, k in enumerate(r):
            if k == '#':
                im.putpixel((x0 + i, y0 + j), rgb(light if (dark is None or i + j < 6) else dark))


def oath(line):
    pal = PALETTE[line]
    dom, acc = shades(pal['dominant']), shades(pal['accent'])
    pact = PACT_OF[line]
    c = Canvas()
    if pact == 0:     # vampire: a sealed parchment scroll, rolled at both ends
        c.poly([(3, 3), (12, 3), (12, 12), (3, 12)], 0)
        c.poly([(1.5, 1), (13.5, 1), (13.5, 3.5), (1.5, 3.5)], 1)
        c.poly([(1.5, 11.5), (13.5, 11.5), (13.5, 14), (1.5, 14)], 1)
        c.poly([(9, 13), (10.5, 13), (10, 15.5), (9, 15.5)], 3)
        c.poly([(11.5, 13), (13, 13), (13.5, 15.5), (12.5, 15.5)], 3)
        c.disc(11, 11.5, 3.6, 2)
        for y in (5, 7, 9):
            for x in range(4, 11 if y < 9 else 8):
                c.fix(x, y, 0, 2)
        im = c.render('parch', 'parch', dom, shades(pal['dominant'], 4))
        glyph = dict(vesper=['#.#', '###', '###'], strigoi=['#.#', '###', '.#.'], lilin=['.##', '#..', '.##'],
                     draugr=['###', '#.#', '.#.'])[line]
        stamp(im, glyph, 10, 10, acc[4])
        for x, y in [(1, 2), (13, 2), (1, 12), (13, 12)]:
            im.putpixel((x, y), rgb(RAMPS['sable'][3]))
    elif line == 'bjorn':   # a round oak token under a bronze rim on a rawhide cord, the rune knot in woad
        c.disc(8.5, 9.5, 6.3, 1)
        c.disc(8.5, 9.5, 4.9, 0)
        c.arc(8.5, 3.5, 1.4, 2.6, -20, 200, 3)
        im = c.render(['#0e0704', '#170d07', '#1d1009', '#2a190e', '#3d2813', '#523620'], BRONZE, dom, 'leather')
        stamp(im, EMBLEM[line], 5, 6, WOAD[5], WOAD[4])
    elif pact == 1:   # werewolf: a bone token on a rawhide cord, painted with the pack sign
        c.disc(8, 9.5, 6.2, 0)
        c.arc(8, 3.5, 1.4, 2.6, -20, 200, 3)
        im = c.render('bone', 'bone', dom, 'leather')
        stamp(im, EMBLEM[line], 5, 6, dom[3], dom[2])
    else:             # hunter: a folded writ under a large wax seal and ribbon
        c.poly([(1, 3), (15, 3), (15, 12), (1, 12)], 0)
        for i in range(7):
            c.fix(1 + i, 3 + i * 9 // 14 + i // 2, 0, 2)
            c.fix(14 - i, 3 + i * 9 // 14 + i // 2, 0, 2)
        c.poly([(6, 11), (7.5, 11), (6.5, 15.5), (5, 15.5)], 3)
        c.poly([(8.5, 11), (10, 11), (11, 15.5), (9.5, 15.5)], 3)
        c.disc(8, 8.5, 4.1, 2)
        im = c.render('parch', 'parch', dom, shades(pal['dominant'], 4))
        stamp(im, EMBLEM[line], 5, 5, acc[5] if line != 'dawn' else '#fff8d0', acc[4] if line != 'dawn' else '#ffe890')
    return im


# ------------------------------------------------------------------ data
SOCKETS = {
    'carrion_sickle': [(9, 7), (1, 13), (7, 1)],
    'hemomancer_staff': [(11, 4), (8, 8), (3, 12)],
    'grave_greatsword': [(4, 10), (1, 13), (12, 2)],
    'moonhowl_glaive': [(9, 6), (6, 9), (12, 2)],
    'ripper_cleaver': [(11, 3), (6, 9), (2, 13)],
    'thornroot_staff': [(10, 4), (6, 8), (3, 12)],
    'silver_flintlock': [(6, 5), (2, 12), (11, 5)],
    'sigil_tome': [(7, 7), (2, 2), (2, 12)],
    'twin_kukris': [(4, 11), (11, 11), (7, 6)],
    'skullsplitter': [(11, 6), (9, 7), (5, 11)],
}


def mask(x, y):
    im = Image.new('RGBA', (16, 16))
    im.putpixel((x, y), (255, 255, 255, 255))
    im.putpixel((x + 1, y), (190, 190, 190, 255))
    im.putpixel((x, y + 1), (150, 150, 150, 255))
    return im


def item(id, im, handheld=False, sockets=None):
    save('item', id, im)
    parent = 'minecraft:item/handheld' if handheld else 'minecraft:item/generated'
    put(A / 'models/item' / (id + '.json'), dict(parent=parent, textures=dict(layer0=no('item/' + id))))
    base = dict(type='minecraft:model', model=no('item/' + id))
    if not sockets:
        put(A / 'items' / (id + '.json'), dict(model=base))
        return
    models = [base]
    for i, (x, y) in enumerate(sockets):
        name = f'socket_{id}_{i}'
        save('item', name, mask(x, y))
        put(A / 'models/item' / (name + '_held.json'), dict(parent=parent, textures=dict(layer0=no('item/' + name))))
        models.append(dict(
            type='minecraft:condition', property='minecraft:custom_model_data', index=i,
            on_true=dict(type='minecraft:model', model=no(f'item/{name}_held'),
                         tints=[dict(type='minecraft:custom_model_data', index=i, default=-1)]),
            on_false=dict(type='minecraft:empty')))
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:composite', models=models)))


def recipe(id, ingredients, count=1):
    put(D / 'recipe' / (id + '.json'), dict(
        type='minecraft:crafting_shapeless', category='misc' if id.startswith('oath') else 'equipment',
        ingredients=ingredients, result=dict(id=no(id), count=count)))


def write():
    lang = {}
    out = {}
    for k, l in enumerate(LINES):
        pact = PACT_OF[l['id']]
        id = 'oath_' + l['id']
        out[id] = oath(l['id'])
        item(id, out[id])
        lang['item.noctis.' + id] = OATH_NAMES[l['id']]
        recipe(id, ['minecraft:paper', MINERAL[pact], l['reagent']])
        w = l['weapon']
        if w in OLD:
            continue
        assert w in WEAPONS, w
        out[w] = WEAPONS[w]()
        item(w, out[w], handheld=True, sockets=SOCKETS[w])
        lang['item.noctis.' + w] = l['weapon_name']
        recipe(w, [no(l['id'] + '_blade'), TROPHY[pact], 'noctis:ichor', MINERAL[pact], MINERAL[pact]])
    for id, f in MISC.items():
        out[id] = f()
        item(id, out[id], handheld=id == 'blunderbuss')
    lang.update({'item.noctis.silver_shot': 'Silver Shot', 'item.noctis.blunderbuss': 'Blunderbuss',
                 'item.noctis.cinder_heart': 'Cinder Heart', 'item.noctis.void_eye': 'Void Eye'})
    recipe('silver_shot', ['minecraft:iron_nugget', 'minecraft:iron_nugget', 'minecraft:gunpowder', 'minecraft:quartz'], 8)
    recipe('blunderbuss', ['minecraft:iron_ingot', 'minecraft:iron_ingot', 'minecraft:oak_planks', 'minecraft:gunpowder', 'noctis:sunstone'])
    for l in ('en_us', 'pt_br'):
        p = A / 'lang' / (l + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        d.update(lang)
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf8')
    return out


# ------------------------------------------------------------------ Grimoire books
# Geometry of tools/paint.py: header y6..27, tabs y30..46, left panel x10..188 y48..190, right
# panel x194..305 y48..190, footer y191..212, 5px ornate border. The skill tree is drawn over the
# left panel, so each scene keeps its middle (x40..160, y60..180) dark and low in contrast.
PX0, PY0, PW, PH = 11, 49, 177, 141


def C(h, a=255):
    return rgb(h)[:3] + (a,)


def darkest(pal):
    """The bloodline's darker material colour: its second colour, unless that is a pale stone."""
    r, g, b = rgb(pal['second'])[:3]
    return pal['second'] if .3 * r + .59 * g + .11 * b < 90 else hexmix(pal['dominant'], '#000000', .7)


def scene(line, pal):
    """Left panel illustration, panel-local coordinates (177x141)."""
    dom, sec, acc, lit = pal['dominant'], darkest(pal), pal['accent'], pal['light']
    sky_top = hexmix('#07060c', dom, .18)
    sky_low = hexmix('#0c0a12', dom, .42)
    sil = hexmix('#050408', sec, .35)
    im = Image.new('RGBA', (PW, PH))
    d = ImageDraw.Draw(im)
    for y in range(PH):
        t = y / (PH - 1)
        d.line([(0, y), (PW, y)], fill=C(hexmix(sky_top, sky_low, t ** 1.4)))
    rng = random.Random(line)
    for _ in range(70):        # stars, sparse and dim
        x, y = rng.randrange(PW), rng.randrange(70)
        d.point((x, y), fill=C(hexmix(sky_top, acc, rng.choice((.25, .4, .6)))))
    moon = hexmix(lit, '#ffffff', .25)

    def disc(x, y, r, c):
        d.ellipse((x - r, y - r, x + r, y + r), fill=C(c))

    def tri(x, y, w, h, c):
        d.polygon([(x - w, y), (x + w, y), (x, y - h)], fill=C(c))

    def ground(h, c=sil, wav=3, f=.05):
        d.polygon([(0, PH)] + [(x, PH - h - wav * math.sin(x * f + len(line))) for x in range(0, PW + 1, 4)] + [(PW, PH)], fill=C(c))

    if line == 'vesper':
        disc(152, 22, 15, moon); disc(146, 18, 15, hexmix(sky_top, dom, .1)) if False else None
        disc(152, 22, 15, hexmix(moon, dom, .25))
        for x, w, h in [(8, 10, 70), (30, 14, 46), (60, 22, 40), (96, 16, 58), (124, 22, 38), (160, 12, 64)]:
            d.rectangle((x - w, PH - h, x + w, PH), fill=C(sil))
            tri(x, PH - h, w + 2, w + 6, sil)
            for wy in range(PH - h + 6, PH - 4, 9):
                for wx in range(x - w + 4, x + w - 2, 7):
                    if rng.random() < .35:
                        d.rectangle((wx, wy, wx + 1, wy + 3), fill=C(hexmix(sil, dom, .7)))
    elif line == 'strigoi':
        disc(26, 22, 13, hexmix(lit, '#d0e0b0', .4))
        ground(16)
        d.rectangle((70, PH - 46, 110, PH - 14), fill=C(sil))
        tri(90, PH - 46, 26, 22, sil)
        d.rectangle((86, PH - 34, 94, PH - 14), fill=C(hexmix(sil, dom, .45)))
        for x in (20, 40, 130, 150, 166):
            d.rectangle((x, PH - 30, x + 2, PH - 14), fill=C(sil)); d.rectangle((x - 3, PH - 26, x + 5, PH - 24), fill=C(sil))
        for _ in range(14):
            x, y = rng.randrange(10, 170), rng.randrange(8, 60)
            if 40 < x < 150 and y > 30:
                continue
            c = C(hexmix(sky_top, '#000000', .3))
            d.line([(x - 4, y - 2), (x - 1, y), (x, y - 1), (x + 1, y), (x + 4, y - 2)], fill=c)
    elif line == 'lilin':
        disc(30, 24, 14, moon); disc(36, 20, 13, sky_top)
        ground(12)
        d.ellipse((40, PH - 26, 136, PH - 10), outline=C(hexmix(sil, dom, .6)))
        for i in range(9):
            a = i / 9 * 2 * math.pi
            x, y = 88 + 44 * math.cos(a), PH - 18 + 7 * math.sin(a)
            d.rectangle((x - 2, y - 10, x + 2, y), fill=C(sil))
            d.point((x, y - 12), fill=C(hexmix(lit, '#ffffff', .2)))
        for x in (10, 166):
            d.line([(x, PH), (x, PH - 70)], fill=C(sil), width=3)
            for k in range(4):
                d.line([(x, PH - 30 - k * 10), (x + (12 if x < 80 else -12), PH - 42 - k * 10)], fill=C(sil))
    elif line == 'draugr':
        for y in range(40):
            d.line([(0, PH - 40 + y), (PW, PH - 40 + y)], fill=C(hexmix(sky_low, lit, .12 * (y / 40))))
        disc(150, 26, 12, hexmix(lit, dom, .4))
        d.ellipse((30, PH - 40, 150, PH + 30), fill=C(sil))
        for x, h, tilt in [(50, 26, -3), (70, 32, 2), (100, 30, -2), (125, 24, 3)]:
            top = (x + tilt, PH - 40 - h + 10)
            d.line([(x, PH - 30), top], fill=C(hexmix(sil, acc, .25)), width=2)
            d.line([(x - 4, PH - 36 - h // 3), (x + 4, PH - 36 - h // 3)], fill=C(hexmix(sil, acc, .25)), width=1)
        ground(6)
    elif line == 'frost':
        disc(150, 24, 12, moon)
        for _ in range(40):
            x, y = rng.randrange(PW), rng.randrange(PH)
            d.point((x, y), fill=C(hexmix(sky_top, '#ffffff', .35)))
        ground(10, hexmix(sil, '#cfe2ef', .15))
        for x, h in [(10, 60), (28, 44), (46, 36), (132, 38), (150, 52), (168, 66), (90, 26)]:
            for k in range(4):
                tri(x, PH - 8 - k * h // 5, h // 4 - k * 2, h // 3, sil)
                d.line([(x - h // 4 + k * 2, PH - 8 - k * h // 5), (x - 2, PH - 8 - k * h // 5 - 3)], fill=C(hexmix(sil, '#ffffff', .35)))
    elif line == 'moonhowl':
        disc(140, 30, 24, hexmix(moon, '#ffffff', .2))
        disc(132, 24, 4, hexmix(moon, sec, .2)); disc(148, 38, 3, hexmix(moon, sec, .2))
        d.polygon([(0, PH), (0, PH - 30), (40, PH - 52), (80, PH - 38), (120, PH - 20), (PW, PH - 14), (PW, PH)], fill=C(sil))
        # wolf howling on the crest
        d.polygon([(30, PH - 48), (34, PH - 58), (38, PH - 60), (42, PH - 72), (44, PH - 68), (44, PH - 60), (50, PH - 52)], fill=C(sil))
    elif line == 'bloodmaw':
        for y in range(PH):
            d.line([(0, y), (PW, y)], fill=C(hexmix(hexmix('#120404', dom, .25), hexmix('#200806', dom, .6), (y / PH) ** 2)))
        disc(30, 26, 14, hexmix(lit, '#ffe0c0', .3))
        ground(10)
        for x, h in [(16, 60), (60, 40), (118, 46), (160, 56)]:
            d.rectangle((x - 3, PH - h, x + 3, PH), fill=C(sil))
            d.ellipse((x - 7, PH - h - 10, x + 7, PH - h + 2), fill=C(hexmix(sil, acc, .3)))
            d.line([(x - 10, PH - h + 12), (x + 10, PH - h + 12)], fill=C(hexmix(sil, acc, .25)), width=2)
    elif line == 'thornhide':
        ground(14, hexmix(sil, dom, .15))
        for x in (14, 44, 130, 162):
            d.line([(x, PH), (x, PH - 90)], fill=C(sil), width=5)
            for k in range(5):
                s = 1 if k % 2 else -1
                y = PH - 40 - k * 11
                d.line([(x, y), (x + s * 14, y - 10), (x + s * 18, y - 20)], fill=C(sil), width=2)
        d.polygon([(86, PH - 14), (88, PH - 36), (100, PH - 36), (104, PH - 14)], fill=C(sil))
        d.line([(90, PH - 38), (84, PH - 52), (78, PH - 56)], fill=C(sil), width=2)
        d.line([(98, PH - 38), (104, PH - 52), (110, PH - 56)], fill=C(sil), width=2)
        for _ in range(20):
            x, y = rng.randrange(PW), rng.randrange(PH - 40, PH - 10)
            d.point((x, y), fill=C(hexmix(sil, lit, .5)))
    elif line == 'dawn':
        for y in range(PH):
            d.line([(0, y), (PW, y)], fill=C(hexmix('#1a1206', hexmix('#2a1a08', dom, .4), (y / PH) ** 1.5)))
        for k in range(12):
            a = math.pi + k / 11 * math.pi
            d.line([(88, PH - 20), (88 + 200 * math.cos(a), PH - 20 + 200 * math.sin(a))], fill=C(hexmix('#2a1c0a', dom, .35)), width=3)
        ground(14)
        d.rectangle((70, PH - 50, 106, PH - 14), fill=C(sil))
        tri(88, PH - 50, 20, 20, sil)
        d.rectangle((86, PH - 84, 90, PH - 70), fill=C(sil)); d.rectangle((82, PH - 80, 94, PH - 77), fill=C(sil))
        d.rectangle((84, PH - 40, 92, PH - 26), fill=C(hexmix(sil, dom, .55)))
    elif line == 'gunwarden':
        for y in range(PH):
            d.line([(0, y), (PW, y)], fill=C(hexmix(hexmix('#0e0a10', sec, .3), hexmix('#2a1408', dom, .55), (y / PH) ** 1.8)))
        disc(150, PH - 30, 16, hexmix(lit, dom, .2))
        ground(12)
        d.rectangle((14, PH - 96, 36, PH), fill=C(sil))
        d.rectangle((8, PH - 104, 42, PH - 96), fill=C(sil))
        for x in range(8, 44, 6):
            d.rectangle((x, PH - 110, x + 3, PH - 104), fill=C(sil))
        d.rectangle((22, PH - 88, 26, PH - 80), fill=C(hexmix(sil, lit, .6)))
        for x in range(46, PW, 5):
            d.polygon([(x, PH), (x, PH - 24), (x + 2, PH - 28), (x + 4, PH - 24), (x + 4, PH)], fill=C(sil))
    elif line == 'arcanum':
        stars = [(20, 14), (34, 30), (52, 20), (66, 34), (130, 12), (146, 26), (162, 18), (150, 44)]
        for a, b in [(0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (5, 7)]:
            d.line([stars[a], stars[b]], fill=C(hexmix(sky_top, dom, .45)))
        for x, y in stars:
            d.point((x, y), fill=C(lit)); d.point((x + 1, y), fill=C(hexmix(lit, sky_top, .4)))
        ground(10)
        d.rectangle((110, PH - 40, 160, PH), fill=C(sil))
        d.pieslice((110, PH - 66, 160, PH - 16), 180, 360, fill=C(sil))
        d.line([(134, PH - 50), (154, PH - 74)], fill=C(sil), width=5)
        d.rectangle((20, PH - 30, 40, PH), fill=C(sil))
    elif line == 'nightblade':
        disc(150, 24, 14, moon); disc(144, 19, 13, sky_top)
        x = 0
        while x < PW:
            w, h = rng.randrange(16, 30), rng.randrange(24, 50)
            d.rectangle((x, PH - h, x + w, PH), fill=C(sil))
            d.polygon([(x - 2, PH - h), (x + w // 2, PH - h - 10), (x + w + 2, PH - h)], fill=C(sil))
            if rng.random() < .6:
                d.rectangle((x + 4, PH - h - 14, x + 8, PH - h), fill=C(sil))
            if rng.random() < .5:
                d.rectangle((x + w // 2, PH - h + 10, x + w // 2 + 2, PH - h + 13), fill=C(hexmix(sil, lit, .55)))
            x += w + 2
    elif line == 'bjorn':        # a fjord night: aurora, pines and a bear on the left, a longhouse gable on the right
        for k, (y0, amp, ph) in enumerate([(24, 10, 0.0), (38, 8, 1.3), (52, 6, 2.1)]):    # aurora ribbons in woad blue
            pts = [(x, y0 + amp * math.sin(x * .035 + ph) + 5 * math.sin(x * .09 + k)) for x in range(0, PW + 1, 3)]
            for dy, t in ((0, .26), (2, .18), (4, .1)):
                d.line([(x, y + dy) for x, y in pts], fill=C(hexmix(sky_low, '#7fb4f0', t)), width=3)
        disc(30, 22, 11, hexmix(moon, '#e8f0ff', .35))
        disc(30, 22, 17, hexmix(sky_top, '#9cc4f8', .06)) if False else None
        for r, t in ((24, .05), (19, .09), (15, .14)):                  # moon glow
            d.ellipse((30 - r, 22 - r, 30 + r, 22 + r), fill=C(hexmix(sky_top, '#9cc4f8', t)))
        disc(30, 22, 11, hexmix(moon, '#e8f0ff', .35))
        d.polygon([(0, PH - 44), (26, PH - 66), (50, PH - 50), (80, PH - 72), (112, PH - 48), (140, PH - 62), (PW, PH - 44), (PW, PH), (0, PH)], fill=C(hexmix(sky_low, dom, .5)))
        wy = PH - 22
        d.rectangle((0, wy, PW, PH), fill=C(hexmix(sky_low, '#000000', .35)))        # the fjord
        for k in range(0, PW, 6):
            d.line([(k + 2, wy + 3 + (k * 7) % 15), (k + 6, wy + 3 + (k * 7) % 15)], fill=C(hexmix(sky_low, moon, .2)))
        for k in range(6):
            d.line([(104 - 6 + k % 2, wy + 2 + k * 3), (104 + 6 - k % 2, wy + 2 + k * 3)], fill=C(hexmix(sky_low, moon, .3 - k * .03)))
        d.polygon([(0, wy), (10, wy - 6), (60, wy - 3), (110, wy - 5), (PW, wy - 8), (PW, wy)], fill=C(sil))     # shore
        # left: a bear sitting on a rock, its head raised to the moon, lit on the upper edge by it
        bx, by = 14, wy - 6
        shape = lambda o, c: (
            d.polygon([(bx - 12 + o, by + 2 + o), (bx - 8 + o, by - 4 + o), (bx + 10 + o, by - 4 + o), (bx + 14 + o, by + 2 + o)], fill=C(c)),
            d.ellipse((bx - 10 + o, by - 24 + o, bx + 8 + o, by - 3 + o), fill=C(c)),
            d.ellipse((bx - 1 + o, by - 34 + o, bx + 13 + o, by - 20 + o), fill=C(c)),
            d.polygon([(bx + 11 + o, by - 30 + o), (bx + 19 + o, by - 31 + o), (bx + 12 + o, by - 24 + o)], fill=C(c)),
            d.ellipse((bx + o, by - 38 + o, bx + 5 + o, by - 33 + o), fill=C(c)),
            d.ellipse((bx + 8 + o, by - 38 + o, bx + 13 + o, by - 33 + o), fill=C(c)))
        shape(-1, hexmix(sil, '#9cc4f8', .62))
        shape(-2, hexmix(sil, '#9cc4f8', .38))
        shape(0, hexmix(sil, dom, .12))
        d.point((bx + 9, by - 29), fill=C(hexmix(lit, '#fff2c8', .3)))
        for x, h in ((3, 48), (150, 40), (176, 58)):                    # pines at the edges
            for k in range(5):
                tri(x, wy - 6 - (4 - k) * h // 6 + h // 6, 4 + k * 3, h // 4, sil)
        # right: the longhouse gable with crossed dragon-prow beams, a lit door, a banner on a pole
        gx = 160
        d.rectangle((gx - 16, wy - 26, gx + 16, wy - 4), fill=C(sil))
        d.polygon([(gx - 20, wy - 24), (gx, wy - 54), (gx + 20, wy - 24)], fill=C(sil))
        for s in (-1, 1):
            d.line([(gx - s * 3, wy - 50), (gx + s * 17, wy - 62)], fill=C(sil), width=2)                                # crossed prow beams
            d.polygon([(gx + s * 17, wy - 62), (gx + s * 22, wy - 63), (gx + s * 20, wy - 58), (gx + s * 17, wy - 58)], fill=C(sil))
            d.point((gx + s * 20, wy - 62), fill=C(hexmix(sil, lit, .9)))
        d.rectangle((gx - 4, wy - 17, gx + 4, wy - 4), fill=C(hexmix(lit, '#fff2c8', .25)))
        d.rectangle((gx - 12, wy - 22, gx - 9, wy - 18), fill=C(hexmix(sil, lit, .55)))
        d.rectangle((gx + 9, wy - 22, gx + 12, wy - 18), fill=C(hexmix(sil, lit, .55)))
        d.line([(gx - 28, wy - 4), (gx - 28, wy - 40)], fill=C(sil), width=1)
        d.polygon([(gx - 27, wy - 40), (gx - 17, wy - 37), (gx - 27, wy - 32)], fill=C(hexmix(sil, dom, .7)))
        d.rectangle((gx - 34, wy - 14, gx - 31, wy - 4), fill=C(sil))                                                   # a runestone
        d.point((gx - 33, wy - 11), fill=C(hexmix(sil, dom, .9)))
    # keep the skill tree area quiet: pull its colours toward the sky tone
    calm = rgb(hexmix(sky_top, sky_low, .5))
    for y in range(PH):
        for x in range(PW):
            gx, gy = x + PX0, y + PY0
            k = min(gx - 40, 160 - gx, gy - 60, 180 - gy)
            if k <= 0:
                continue
            t = .58 * min(1, k / 30) ** 1.5
            c = im.getpixel((x, y))
            im.putpixel((x, y), tuple(round(c[i] + (calm[i] - c[i]) * t) for i in range(3)) + (255,))
    return im


def book(line):
    pal = PALETTE[line]
    dom, acc, lit = pal['dominant'], pal['accent'], pal['light']
    ink = hexmix('#0d0b14', darkest(pal), .25)
    gold = hexmix(acc, dom, .15)
    hi = hexmix(acc, '#ffffff', .5)
    mut = hexmix(dom, '#1a1018', .45)
    ln = hexmix(dom, '#120c16', .72)
    im = Image.new('RGBA', (316, 226), C(ink))
    d = ImageDraw.Draw(im)
    rng = random.Random('book' + line)
    for _ in range(3500):
        x, y = rng.randrange(316), rng.randrange(226)
        d.rectangle((x, y, x + rng.randrange(0, 3), y), fill=C(hexmix(ink, dom, rng.choice((.06, .1, .14)))))
    if line == 'bjorn':        # carved oak: long grain and plank seams instead of speckle
        for _ in range(260):
            x, y = rng.randrange(316), rng.randrange(226)
            d.line([(x, y), (x + rng.randrange(6, 30), y)], fill=C(hexmix(ink, '#7b4d29', rng.choice((.1, .16, .22)))))
        for y in (74 + 0, 118, 160, 205):
            d.line([(0, y), (315, y)], fill=C(hexmix(ink, '#000000', .35)))
    im.paste(scene(line, pal), (PX0, PY0))
    d.rectangle((10, 20, 190, 48), fill=C(ink))
    d.rectangle((10, 191, 193, 211), fill=C(ink))
    d.rectangle((10, 48, 188, 190), outline=C(mut))
    d.rectangle((11, 49, 187, 189), outline=C(ln))
    d.rectangle((194, 48, 305, 190), fill=C(hexmix('#130f18', darkest(pal), .3)))
    d.rectangle((194, 48, 305, 190), outline=C(mut))
    d.rectangle((195, 49, 304, 189), outline=C(ln))

    def diamond(x, y, r, c):
        d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=C(c))
    for x, w in ((10, 179), (194, 112)):
        d.line([(x + 1, 48), (x + w - 2, 48)], fill=C(gold))
        d.line([(x + 1, 190), (x + w - 2, 190)], fill=C(gold))
        for xx in (x + 1, x + w - 2):
            for yy in (48, 190):
                diamond(xx, yy, 2, gold)
                d.point((xx, yy), fill=C(hi))
    d.line([(11, 27), (304, 27)], fill=C(mut))
    for x in (13, 302, 157):
        diamond(x, 27, 2, gold)
    if line == 'bjorn':          # a rope-and-knot band under the header
        for x in range(20, 296, 4):
            if abs(x - 157) > 6:
                d.point((x, 26), fill=C(hexmix(gold, ink, .3)))
                d.point((x + 2, 28), fill=C(hexmix(dom, ink, .2)))
    # header emblem, doubled
    em = EMBLEM[line]
    diamond(28, 17, 10, ink)
    for j, r in enumerate(em):
        for i, k in enumerate(r):
            if k == '#':
                d.rectangle((21 + i * 2, 10 + j * 2, 22 + i * 2, 11 + j * 2), fill=C(dom if i + j > 4 else (acc if line == 'bjorn' else lit)))
    # border: nested frames in the bloodline's tones
    for j, c in enumerate([ink, mut, gold, hexmix(ink, dom, .3), ln]):
        d.rectangle((j, j, 315 - j, 225 - j), outline=C(c))
    for a in (0, 1):
        for b in (0, 1):
            X, Y = 315 * a, 225 * b
            s, t = 1 - 2 * a, 1 - 2 * b
            for j in range(12):
                d.point((X + s * (4 + j), Y + t * (15 - j)), fill=C(gold))
                d.point((X + s * (5 + j), Y + t * (15 - j)), fill=C(mut))
            diamond(X + s * 6, Y + t * 6, 5, ink)
            diamond(X + s * 6, Y + t * 6, 4, gold)
            for jj, r in enumerate(em):    # emblem in the corner jewel, 7x7 at 1x
                for ii, k in enumerate(r):
                    if k == '#' and abs(ii - 3) + abs(jj - 3) <= 3:
                        d.point((X + s * 6 + ii - 3, Y + t * 6 + jj - 3), fill=C(dom))
            d.point((X + s * 5, Y + t * 4), fill=C(hi))
    return im


def gallery(items, books, path):
    """Oaths, weapons (with socket spots marked beside them), misc items at 1x/4x on the slot grey,
    then the twelve books at half size."""
    cell, scale = 96, 4
    names = sorted(items, key=lambda n: (0 if n.startswith('oath') else 1 if n in SOCKETS else 2))
    cols = 12
    rows = (len(names) + cols - 1) // cols
    bw, bh = 316 // 2, 226 // 2
    W = max(cols * cell, 6 * (bw + 8)) + 16
    H = 30 + rows * (cell + 20) + 30 + 3 * (bh + 22) + 10
    out = Image.new('RGBA', (W, H), (40, 36, 44, 255))
    d = ImageDraw.Draw(out)
    d.text((10, 10), 'Bloodline items: 4x and 1x on the inventory grey (#8b8b8b)', fill=(255, 210, 140))
    for i, n in enumerate(names):
        x0, y0 = 8 + (i % cols) * cell, 30 + (i // cols) * (cell + 20)
        d.rectangle((x0, y0, x0 + 64 + 4 + 20, y0 + 67), fill=(139, 139, 139))
        out.alpha_composite(items[n].resize((64, 64), Image.NEAREST), (x0 + 2, y0 + 2))
        out.alpha_composite(items[n], (x0 + 70, y0 + 4))
        if n in SOCKETS:
            m = items[n].copy()
            for x, y in SOCKETS[n]:
                for p in ((x, y), (x + 1, y), (x, y + 1)):
                    m.putpixel(p, (255, 60, 255, 255))
            out.alpha_composite(m, (x0 + 70, y0 + 24))
        d.text((x0, y0 + 70), n[:16], fill=(230, 222, 205))
    y = 30 + rows * (cell + 20) + 6
    d.text((10, y), 'Grimoire books (half size)', fill=(255, 210, 140))
    y += 22
    for i, (n, b) in enumerate(books.items()):
        x0, y0 = 8 + (i % 6) * (bw + 8), y + (i // 6) * (bh + 22)
        out.alpha_composite(b.resize((bw, bh), Image.LANCZOS), (x0, y0))
        d.text((x0, y0 + bh + 3), 'book_' + n, fill=(230, 222, 205))
    out = out.crop((0, 0, W, y + ((len(books) + 5) // 6) * (bh + 22) + 6))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def main():
    items = write()
    books = {}
    for l in LINES:
        b = book(l['id'])
        p = TEX / 'gui' / ('book_' + l['id'] + '.png')
        p.parent.mkdir(parents=True, exist_ok=True)
        b.save(p)
        books[l['id']] = b
    if '--review' in sys.argv:
        gallery(items, books, Path(sys.argv[sys.argv.index('--review') + 1]))
    print(f'lineage ok: {len(items)} items, {len(books)} books')


if __name__ == '__main__':
    main()
