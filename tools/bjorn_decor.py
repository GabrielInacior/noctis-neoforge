"""Bjornheim Hold: the Norse hall kit (rune-carved oak, dressed grey stone, bronze, woad-blue cloth, hearth fire).

Painters and model builders for the generators that own the per-line kit. Each generator keeps its
loops and calls in here only for the `bjorn` line, so no other line changes by a single byte:

    decor.py        bricks, stained glass, lantern, banner      (bricks/glass/lantern_glass/banner, lantern model)
    court.py        ashlar, metal, wood, inlay, crest, fire     (brazier and pinnacle models)
    rooftop.py      shingle, stair top, butt, trim              (finial, ridge ornaments, vane, bracket, gutter)
    chandeliers.py  atlas and antler wheel
    hall.py         altar atlas and model

Textures are 16x16 grids from a hand-written 6-step ramp per material: light from the top left, a
tinted outline, no pure black, no stray pixels. Pillow only.
"""
import math

from PIL import Image

# ------------------------------------------------------------------ materials (0 darkest .. 5 highlight)
WOAD = ['#0b1a38', '#153a73', '#1f56a0', '#2f6bb8', '#5b94d8', '#a4c9f0']      # 3 is palette['dominant']
OAK = ['#1d1009', '#3a2213', '#5a361d', '#7b4d29', '#9c6838', '#bf8a50']
DARK_OAK = ['#120a06', '#2a190e', '#4a3524', '#664a31', '#82603f', '#a07c55']   # 2 is palette['second']
BRONZE = ['#2c1a0a', '#5a3a16', '#8d6228', '#c0903f', '#e8c068', '#fff0b8']
STONE = ['#25282e', '#3d4148', '#585d65', '#747a83', '#949aa3', '#b9bec6']
FIRE = ['#5a1604', '#b13a0a', '#ee7418', '#ffa94a', '#ffd479', '#fff6cf']       # 3 is palette['light']
LEAD = ['#17120f', '#2a1f18', '#3f2f24']


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a = rgb(a) if isinstance(a, str) else a
    b = rgb(b) if isinstance(b, str) else b
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hsh(x, y, s=0):
    """Small deterministic integer hash in 0..99 (no random module: stable across Python builds)."""
    n = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) % 100


class Canvas:
    def __init__(self, w=16, h=16, fill=None):
        self.im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        self.w, self.h = w, h
        if fill:
            for y in range(h):
                for x in range(w):
                    self.put(x, y, fill)

    def put(self, x, y, c, a=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            c = rgb(c) if isinstance(c, str) else c
            self.im.putpixel((x, y), tuple(c[:3]) + (a,))

    def get(self, x, y):
        return self.im.getpixel((x % self.w, y % self.h))


def grid(cv, x0, y0, rows, legend, a=255):
    for j, r in enumerate(rows):
        for i, k in enumerate(r):
            if k != '.':
                cv.put(x0 + i, y0 + j, legend[k], a)


# ------------------------------------------------------------------ the rune knot
# 7x7 emblem shared by banner, glass, hall MOTIF: a looped cross knot, symmetric both ways
KNOT7 = ['.##.##.', '#..#..#', '#.###.#', '.##.##.', '#.###.#', '#..#..#', '.##.##.']


KNOT8 = ['.##..##.', '#..##..#', '#.#..#.#', '.#.##.#.', '.#.##.#.', '#.#..#.#', '#..##..#', '.##..##.']
KNOT10 = ['.' * 10] + ['.' + r + '.' for r in KNOT8] + ['.' * 10]


def knot10():
    """10x10 field for the animated crest: the 8x8 looped knot with a 1 px margin, '1' = lit."""
    return [r.replace('#', '1').replace('.', '0') for r in KNOT10]


# ------------------------------------------------------------------ decor.py: bricks
def bricks():
    """Dressed grey stone, an oak beam course with bronze studs, and a woad-filled rune: a timber-and-stone wall."""
    cv = Canvas()
    # rows: 0-4 stone A, 5 bed joint, 6-9 oak beam, 10-14 stone B, 15 bed joint
    for y in range(16):
        if 6 <= y <= 9:
            continue
        course_a = y <= 5
        ly = y if course_a else y - 10
        off = 0 if course_a else 4
        for x in range(16):
            lx = (x + off) % 8
            if y in (5, 15):
                c = STONE[0] if y == 5 else STONE[1]
            elif lx == 7:
                c = STONE[1]
            else:
                lv = 3
                n = hsh(x, y, 3)
                if ly == 0 or lx == 0:
                    lv = 4
                elif ly == 4 or lx == 6:
                    lv = 2
                elif n < 18:
                    lv = 2
                elif n > 84:
                    lv = 4
                c = STONE[lv]
            cv.put(x, y, c)
    # the beam: lit top row, two grain rows, shadow row; planks run along x
    for y in range(6, 10):
        for x in range(16):
            g = hsh(x // 3, y, 9)
            lv = {6: 4, 7: 3, 8: 3, 9: 1}[y]
            if y in (7, 8) and g < 28:
                lv = 2
            if y == 7 and g > 80:
                lv = 4
            if (x + 3) % 8 == 0 and y in (7, 8):
                lv = 2
            cv.put(x, y, OAK[lv])
    for sx in (2, 10):                       # bronze studs: highlight, body, shade
        cv.put(sx, 7, BRONZE[5])
        cv.put(sx + 1, 7, BRONZE[4])
        cv.put(sx, 8, BRONZE[3])
        cv.put(sx + 1, 8, BRONZE[1])
    # woad-filled rune (Algiz) cut into the lower course
    for j, r in enumerate(['#.#', '#.#', '.#.', '.#.']):
        for i, k in enumerate(r):
            if k == '#':
                cv.put(6 + i, 10 + j, WOAD[2] if j < 2 else WOAD[3])
    cv.put(6, 10, WOAD[4])
    return cv.im


# ------------------------------------------------------------------ decor.py: stained glass
def glass():
    """Leaded woad glass: diamond quarries with glints round a hearth-amber medallion holding the knot."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                cv.put(x, y, LEAD[1])
                continue
            if (x + y) % 4 == 1 or (x - y) % 4 == 1:
                cv.put(x, y, LEAD[1] if (x + y) % 8 < 4 else LEAD[0])
                continue
            q = ((x + y) // 4 + (x - y) // 4) % 3
            lv = (2, 3, 2)[q]
            n = hsh(x, y, 5)
            if n < 10:
                lv += 1
            elif n > 94:
                lv -= 1
            cv.put(x, y, WOAD[lv], 175 + (25 if lv > 3 else 0))
    for i in range(1, 15):                    # bevel inside the frame: lit upper-left, shaded lower-right
        cv.put(i, 1, WOAD[4], 200)
        cv.put(1, i, WOAD[4], 200)
        cv.put(i, 14, WOAD[1], 210)
        cv.put(14, i, WOAD[1], 210)
    # medallion: bronze ring, amber glass, the knot cut in woad
    for y in range(2, 14):
        for x in range(2, 14):
            d = math.hypot(x - 7.5, y - 7.5)
            if d < 5.6:
                if d < 4.9:
                    cv.put(x, y, FIRE[4] if (x + y) < 12 else FIRE[3], 225)
                else:
                    cv.put(x, y, BRONZE[2] if (x + y) > 14 else BRONZE[4])
    for j, r in enumerate(KNOT7):
        for i, k in enumerate(r):
            if k == '#':
                cv.put(4 + i, 4 + j, WOAD[1] if (i + j) % 2 else WOAD[2])
    for x, y in ((3, 3), (4, 3), (3, 4)):     # the vanilla glass glint, upper left of the medallion ring
        pass
    cv.put(2, 2, WOAD[5], 235)
    cv.put(3, 3, WOAD[5], 235)
    cv.put(12, 12, WOAD[5], 235)
    cv.put(13, 13, WOAD[5], 235)
    return cv.im


def pane_edge():
    cv = Canvas(fill=LEAD[1])
    for y in range(16):
        cv.put(7, y, LEAD[2])
    return cv.im


# ------------------------------------------------------------------ decor.py: lantern glass
def lantern_glass():
    """Hearth flame. The 4x6 window the lantern shows is x 6..9, y 9..14; the rest is the same fire glow."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            d = math.hypot((x - 7.5) * 1.1, (y - 11.5) * .8)
            lv = 3 if d < 3 else 2
            cv.put(x, y, FIRE[lv])
    flame = ['.##.',
             '.##.',
             '####',
             '#**#',
             '#**#',
             '.##.']
    leg = {'#': FIRE[4], '*': FIRE[5]}
    for j, r in enumerate(flame):
        for i, k in enumerate(r):
            if k != '.':
                cv.put(6 + i, 9 + j, leg[k])
    cv.put(7, 9, FIRE[5])
    cv.put(8, 9, FIRE[4])
    for x in range(6, 10):                    # glowing embers on the log bed
        cv.put(x, 14, FIRE[1] if x % 2 else FIRE[2])
    for x in range(16):
        cv.put(x, 15, FIRE[1])
        cv.put(x, 0, FIRE[1])
    return cv.im


# ------------------------------------------------------------------ decor.py: banner
def banner():
    """Woad cloth hanging from an oak rod: bronze head band, rune knot, three tails. Cloth is x 3..12, y 0..14."""
    cv = Canvas()
    tails = {3: 14, 4: 14, 5: 12, 6: 11, 7: 14, 8: 14, 9: 11, 10: 12, 11: 14, 12: 14}
    for x in range(3, 13):
        for y in range(0, tails[x] + 1):
            lv = 3
            if (x - 3) % 3 == 0 and 2 < y < 12:
                lv = 4                       # lit fold
            elif x in (5, 9, 12) and y > 1:
                lv = 2                       # shadowed fold
            if x == 12:
                lv = 2
            if y == tails[x]:
                lv = 1                       # hem shadow
            cv.put(x, y, WOAD[lv])
    for x in range(3, 13):                   # bronze head band
        cv.put(x, 0, BRONZE[4] if x < 8 else BRONZE[3])
        cv.put(x, 1, BRONZE[2] if x < 12 else BRONZE[1])
    cv.put(3, 0, BRONZE[5])
    for y in range(2, 13):                   # bronze selvage on the left edge
        if y < tails[3]:
            cv.put(3, y, BRONZE[3] if y % 2 else BRONZE[2])
    for y in range(2, 13):
        if y < tails[12]:
            cv.put(12, y, BRONZE[1] if y % 2 else BRONZE[2])
    for j, r in enumerate(KNOT7):
        for i, k in enumerate(r):
            if k == '#':
                cv.put(4 + i, 3 + j, BRONZE[5] if i + j < 6 else BRONZE[4])
                if j < 6 and KNOT7[j + 1][i] == '.':
                    cv.put(4 + i, 4 + j, WOAD[1])      # soft shadow under each stroke
    for x in range(4, 12):                   # a bronze bar above the tails
        if x not in (5, 6, 9, 10):
            pass
    return cv.im


# ------------------------------------------------------------------ materials for models (decor_* textures)
def metal(r, sheen=8):
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            k = (x + y) % sheen
            cv.put(x, y, r[4 if k == 0 else 2 if k == sheen // 2 else 3])
    return cv.im


def bronze():
    """Hammered bronze: soft diagonal sheen and a few dimples."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            k = (x + y) % 8
            lv = 4 if k == 0 else 2 if k == 4 else 3
            n = hsh(x, y, 11)
            if n < 6:
                lv = 2
            elif n > 95:
                lv = 5
            cv.put(x, y, BRONZE[lv])
    return cv.im


# ------------------------------------------------------------------ decor.py: lantern model (frame = bronze, trim = oak)
def lantern_roof(E):
    """Roof of the standing lantern, above the top plate at y 8: oak steps, bronze cap and ring, gable horns."""
    return [E((4.5, 8, 4.5), (11.5, 9, 11.5), 'trim'),
            E((5.5, 9, 5.5), (10.5, 10, 10.5), 'trim'),
            E((6.5, 10, 6.5), (9.5, 11, 9.5), 'trim'),
            E((7, 11, 7), (9, 11.75, 9), 'frame'),
            E((7.5, 11.75, 7.5), (8.5, 12.75, 8.5), 'frame', 'nsewu'),
            E((4, 9, 7.5), (5, 11, 8.5), 'frame', 'nsewu'),             # gable horns, one at each end
            E((4.5, 11, 7.5), (5.5, 12, 8.5), 'frame', 'nsewu'),
            E((11, 9, 7.5), (12, 11, 8.5), 'frame', 'nsewu'),
            E((10.5, 11, 7.5), (11.5, 12, 8.5), 'frame', 'nsewu')]


# ------------------------------------------------------------------ court.py: textures (RGB, animated ones are 16 x 16*frames)
def _rgb(im):
    return im.convert('RGB')


def court_ashlar():
    """Dressed grey ashlar: 8x8 blocks in offset courses, chisel-lit top and left edges, a dark bed joint."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            course = y // 8
            lx = (x + (4 if course else 0)) % 8
            ly = y % 8
            n = hsh(x, y, 21)
            if ly == 7 or lx == 7:
                lv = 1 if ly == 7 else 2
            elif ly == 0 or lx == 0:
                lv = 4
            elif ly == 6 or lx == 6:
                lv = 2
            else:
                lv = 3
                if n < 14:
                    lv = 2
                elif n > 88:
                    lv = 4
            cv.put(x, y, STONE[lv])
    return _rgb(cv.im)


def court_metal():
    """Bronze plate with vertical beading every 8 px (same cadence as the other lines' metal)."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            lv = (3, 4, 3, 3, 2, 2, 1, 2)[x % 8]
            if hsh(x, y, 4) < 7:
                lv = max(1, lv - 1)
            cv.put(x, y, BRONZE[lv])
    return _rgb(cv.im)


def court_wood():
    """Oak boards running up: 4 px planks, dark gaps, long grain streaks."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            plank = x // 4
            lx = x % 4
            lv = 3 if lx in (1, 2) else 2
            if lx == 0:
                lv = 1
            elif lx == 1:
                lv = 4
            g = hsh(plank, y // 3, 17)
            if g < 30 and lx in (2, 3):
                lv = 2
            if hsh(x, y, 2) > 93:
                lv = 4
            cv.put(x, y, OAK[lv])
    return _rgb(cv.im)


def court_inlay():
    """Mosaic: an oak border, bronze fillets and a bronze-and-woad braid on a deep woad field; tiles in both directions."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            if y in (0, 1, 2, 13, 14, 15):
                top = y < 3
                row = y if top else 15 - y
                lv = (1, 4, 3)[row] if top else (1, 2, 3)[row]
                if row == 2 and hsh(x // 3, y, 8) < 25:
                    lv -= 1
                cv.put(x, y, OAK[lv])
            elif y in (3, 12):
                cv.put(x, y, BRONZE[4] if y == 3 else BRONZE[1])
            else:
                cv.put(x, y, WOAD[0] if y in (4, 11) else WOAD[1])

    # two 2 px strands crossing every 8 px; the one that is over at each crossing is drawn last, with a dark rim
    def draw(who, x, rim):
        s = math.sin(2 * math.pi * (x + .5) / 8)
        yc = 7.5 + (2.4 if who == 'a' else -2.4) * s
        ty = int(round(yc - 1))
        ramp = BRONZE if who == 'a' else WOAD
        lv = (4, 2) if who == 'a' else (5, 3)
        for k, y in enumerate((ty, ty + 1)):
            if 5 <= y <= 10:
                cv.put(x, y, ramp[lv[k]])
        if rim:
            for y in (ty - 1, ty + 2):
                if 5 <= y <= 10:
                    cv.put(x, y, ramp[0] if who == 'a' else WOAD[0])
    a_over = lambda x: (x % 8) in (0, 1, 2, 7)
    for x in range(16):
        draw('b' if a_over(x) else 'a', x, False)
    for x in range(16):
        draw('a' if a_over(x) else 'b', x, True)
    return _rgb(cv.im)


def court_fire(frames=8):
    """Hearth fire, 8 frames of rising tongues: white-gold at the base, orange body, ember-red tips."""
    out = Image.new('RGB', (16, 16 * frames))
    for f in range(frames):
        for y in range(16):
            for x in range(16):
                t = (15 - y) / 15.0                    # 0 at the bottom of the tile, 1 at the top
                wob = math.sin((x * 1.3) + f * math.pi / 4 + math.sin(y * .5 + f * .8) * 1.2)
                n = hsh(x, (y + 2 * f) % 16, 30) / 100.0
                v = t * .62 + (.5 - .5 * wob) * .28 + n * .22
                lv = 5 - min(5, int(v * 6.4))
                lv = max(0, min(5, lv))
                out.putpixel((x, f * 16 + y), rgb(FIRE[lv]))
    return out


def court_crest(frames=8):
    """Animated crest: oak and bronze frame round a woad field, the 10x10 knot glowing amber and sweeping brighter."""
    knot = knot10()
    out = Image.new('RGB', (16, 16 * frames))
    for f in range(frames):
        cv = Canvas()
        for y in range(16):
            for x in range(16):
                a, b = sorted((min(x, 15 - x), min(y, 15 - y)))
                if a == 0:
                    c = OAK[0]
                elif a == 1:
                    c = OAK[4] if x + y < 16 else OAK[2]
                elif a == 2:
                    c = BRONZE[4] if x + y < 16 else BRONZE[2]
                else:
                    c = WOAD[0] if (x + y) % 4 else WOAD[1]
                if a == b == 1:
                    c = BRONZE[5]
                cv.put(x, y, c)
        for j, r in enumerate(knot):
            for i, k in enumerate(r):
                if k == '1':
                    sweep = ((i + j + f * 2) % 16)
                    lv = 5 if sweep < 2 else 4 if sweep < 6 else 3
                    cv.put(3 + i, 3 + j, FIRE[lv])
                else:
                    near = any(0 <= i + dx < 10 and 0 <= j + dy < 10 and knot[j + dy][i + dx] == '1'
                               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    if near:
                        cv.put(3 + i, 3 + j, WOAD[2] if (i + j + f) % 3 else WOAD[1])
        out.paste(_rgb(cv.im), (0, f * 16))
    return out


# ------------------------------------------------------------------ court.py: models (box(a, b, key) -> element)
def brazier_elems(box):
    """A bronze fire bowl on four legs and an ashlar plate: lipped rim, up-turned horn handles, hearth flames."""
    e = []
    add = lambda a, b, k: e.append(box(a, b, k))
    add([3, 0, 3], [13, 1, 13], 'ashlar')
    for x, z in ((3.5, 3.5), (10.5, 3.5), (3.5, 10.5), (10.5, 10.5)):          # four legs
        add([x, 1, z], [x + 2, 4, z + 2], 'metal')
    add([6.5, 1, 6.5], [9.5, 5, 9.5], 'metal')                                    # stem
    add([4.5, 4, 4.5], [11.5, 5, 11.5], 'metal')
    add([4, 5, 4], [12, 6, 12], 'metal')
    add([3, 6, 3], [13, 7.5, 13], 'metal')
    add([2.5, 7.5, 2.5], [13.5, 9.5, 13.5], 'metal')
    add([1.5, 9.5, 1.5], [14.5, 11, 3], 'metal')                                  # rim walls
    add([1.5, 9.5, 13], [14.5, 11, 14.5], 'metal')
    add([1.5, 9.5, 3], [3, 11, 13], 'metal')
    add([13, 9.5, 3], [14.5, 11, 13], 'metal')
    add([.5, 10, 6.5], [1.5, 11, 9.5], 'wood')                                    # horn handles
    add([.5, 11, 7], [1.5, 13, 9], 'wood')
    add([14.5, 10, 6.5], [15.5, 11, 9.5], 'wood')
    add([14.5, 11, 7], [15.5, 13, 9], 'wood')
    add([3, 9.5, 3], [13, 10.5, 13], 'fire')                                      # embers
    for a, b in (([4, 10.5, 4], [8, 13.5, 8]), ([8, 10.5, 6], [12, 15, 10]), ([5, 10.5, 8.5], [8, 12.5, 12]),
                 ([9.5, 10.5, 4], [12, 12.5, 6.5]), ([6, 13.5, 5.5], [7.5, 15, 7]), ([9, 15, 7], [11, 16, 9])):
        add(a, b, 'fire')
    return e


def pinnacle_elems(box):
    """Stave-church spire: ashlar foot, bronze band, an oak shaft and two stepped oak roofs whose corners turn up like prows."""
    e = []
    add = lambda a, b, k: e.append(box(a, b, k))
    add([2, 0, 2], [14, 3, 14], 'ashlar')
    add([1.5, 3, 1.5], [14.5, 4, 14.5], 'metal')
    add([4, 4, 4], [12, 8, 12], 'wood')
    add([3, 8, 3], [13, 9, 13], 'wood')                                           # lower roof, up-turned corners
    for x, z in ((3, 3), (11.5, 3), (3, 11.5), (11.5, 11.5)):
        add([x - .25 if x < 8 else x, 9, z - .25 if z < 8 else z], [x + 1.75 if x < 8 else x + 1.75, 10.5, z + 1.75 if z < 8 else z + 1.75], 'wood')
    add([4.5, 9, 4.5], [11.5, 10, 11.5], 'wood')
    add([5, 10, 5], [11, 12, 11], 'wood')                                          # upper stage
    add([4.5, 12, 4.5], [11.5, 13, 11.5], 'wood')
    for x, z in ((4.5, 4.5), (10, 4.5), (4.5, 10), (10, 10)):
        add([x, 13, z], [x + 1.5, 14, z + 1.5], 'wood')
    add([6, 13, 6], [10, 14, 10], 'wood')
    add([7, 14, 7], [9, 15, 9], 'metal')
    add([7.5, 15, 7.5], [8.5, 16, 8.5], 'metal')
    return e


# ------------------------------------------------------------------ rooftop.py: textures
def roof_shingle():
    """Stave-church oak shingles: 4 px wide, rounded butts, half-offset courses; the lowest course is woad-painted."""
    cv = Canvas()
    for c in range(4):
        off = 2 if c % 2 else 0
        ramp = WOAD if c == 3 else OAK
        for ry in range(4):
            y = c * 4 + ry
            for x in range(16):
                k, lx = ((x + off) % 16) // 4, (x + off) % 4
                tone = (3, 3, 2, 3)[(k + c * 3) % 4]
                if ry == 0:
                    lv = 1                                    # shadow under the course above
                elif ry == 3:
                    lv = tone + 1                            # lit butt edge
                else:
                    lv = tone
                    if lx == 0:
                        lv = tone - 1                        # the split between two shingles
                    elif ry == 1 and lx == 1:
                        lv = tone + 1                        # one soft highlight per shingle, upper left
                if ry == 3 and lx in (0, 3):
                    lv = 1                                   # rounded butt corners show the course below
                cv.put(x, y, ramp[lv])
    for x, y in ((5, 5), (13, 9)):                            # a bronze nail in two shingles
        cv.put(x, y, BRONZE[4])
    return cv.im


def roof_butt():
    """Riser faces: two 8-row bands, lit butt edges on top, shadow below; the second band carries the woad paint."""
    cv = Canvas()
    for band in range(2):
        ramp = OAK if band == 0 else WOAD
        for y8 in range(8):
            y = band * 8 + y8
            for x in range(16):
                lx = (x + 4 * band) % 4
                if y8 == 0:
                    lv = 4 if lx in (1, 2) else 3
                elif y8 == 1:
                    lv = 3 if lx else 1
                elif y8 < 6:
                    lv = 2 if lx else 1
                else:
                    lv = 1
                if y8 in (2, 3) and hsh(x, y, 4) < 15:
                    lv = 1
                cv.put(x, y, ramp[lv])
    return cv.im


def roof_trim():
    """Carved oak: horizontal boards with grain, a dark gap every 4 rows and bronze studs."""
    cv = Canvas()
    for y in range(16):
        for x in range(16):
            t = (1, 2, 3, 3, 2, 3, 4, 2)[(y + (x // 8) * 3) % 8]
            if (x * 5 + y // 4) % 11 == 0:
                t += 1
            if y % 4 == 0:
                t = 0
            cv.put(x, y, OAK[t])
    for x, y in ((3, 3), (11, 3), (3, 11), (11, 11)):
        cv.put(x, y, BRONZE[5])
        cv.put(x + 1, y, BRONZE[3])
        cv.put(x, y + 1, BRONZE[2])
        cv.put(x + 1, y + 1, BRONZE[1])
    return cv.im


# 14 x 8 silhouette: Huginn, a raven in flight with wings raised (x across, y up, '#' filled)
RAVEN = ['..#.......#...', '.###.....###..', '.####...####..', '..###########.',
         '...##########.', '..####.#####..', '.###..........', '##............']


# ------------------------------------------------------------------ rooftop.py: block models (B(x0, y0, z0, x1, y1, z1, tex) -> element)
def _ridge_base(B):
    return [B(0, 0, 2, 16, 3, 14, 'sh'), B(0, 3, 3, 16, 6, 13, 'sh'), B(0, 6, 4, 16, 9, 12, 'trim'), B(0, 9, 6, 16, 10, 10, 'trim'),
            B(0, 0, 1.5, 16, 1.5, 2, 'trim'), B(0, 0, 14, 16, 1.5, 14.5, 'trim')]


def ridge_cap(B):
    """Ridge along x with a carved spine of four stepped fins, like the back of a dragon."""
    els = _ridge_base(B)
    for x in (.75, 4.75, 8.75, 12.75):
        els += [B(x, 10, 7.1, x + 2.5, 11.5, 8.9, 'trim'), B(x + .5, 11.5, 7.4, x + 2, 13, 8.6, 'trim'), B(x + 1, 13, 7.7, x + 1.5, 14.25, 8.3, 'trim')]
    return els


def ridge_half(B):
    els = [B(0, 0, 1, 16, 3, 16, 'sh'), B(0, 3, 4, 16, 6, 16, 'sh'), B(0, 6, 8, 16, 8.5, 16, 'trim'), B(0, 8.5, 12, 16, 10.5, 16, 'trim'),
           B(0, 0, .5, 16, 1.5, 1, 'trim'), B(0, 10.5, 14, 16, 11.5, 16, 'trim')]
    for x in (.75, 4.75, 8.75, 12.75):
        els += [B(x, 11.5, 14.5, x + 2.5, 13, 16, 'trim'), B(x + .5, 13, 15, x + 2, 14.25, 16, 'trim')]
    return els


def ridge_end(B):
    """Ridge along z ending at the north edge in a dragon head that rises and bites at the sky."""
    els = [B(4, 0, 4, 12, 3, 16, 'sh'), B(5, 3, 5, 11, 6, 16, 'sh'), B(6, 6, 6, 10, 9, 16, 'trim'), B(7, 9, 7, 9, 10, 16, 'trim')]
    els += [B(3.5, 0, 2, 12.5, 4, 4, 'trim'), B(4.5, 4, 3, 11.5, 7, 5, 'trim'), B(5.5, 7, 4, 10.5, 10, 6, 'trim')]
    els += [B(6.5, 10, 4.5, 9.5, 12, 7, 'trim'), B(7, 12, 3.5, 9, 14, 6, 'trim'),             # neck
            B(6.6, 13.5, 1, 9.4, 15.5, 4.2, 'trim'), B(7.1, 14.2, .3, 8.9, 15.2, 1.3, 'trim'),  # skull and snout
            B(7.3, 12.4, 1.6, 8.7, 13.5, 4.2, 'trim'), B(7.3, 12.2, 1.3, 8.7, 13, 2, 'sh'),     # open jaw with a tooth row
            B(6.8, 15.5, 4, 9.2, 16, 5.5, 'trim')]                                           # horn
    return els


def finial(B):
    """Dragon-prow gable finial: a post whose neck curves forward (north) into a head with an open mouth."""
    els = [B(4, 0, 4, 12, 2, 12, 'sh'), B(5, 2, 5, 11, 4, 11, 'trim'), B(6.5, 4, 6.5, 9.5, 7, 9.5, 'trim')]
    els += [B(7, 7, 7, 9, 10, 9, 'trim'), B(7, 9, 6.2, 9, 12, 8.4, 'trim'), B(7, 11, 5, 9, 13.5, 7.4, 'trim'),
            B(6.7, 12.8, 2.6, 9.3, 14.8, 6.2, 'trim'), B(7.2, 13.4, 1.2, 8.8, 14.4, 2.8, 'trim'),
            B(7.3, 11.6, 3.3, 8.7, 12.8, 6, 'trim'), B(7.3, 11.4, 2.4, 8.7, 12.2, 3.6, 'sh'),
            B(6.9, 14.8, 5.4, 9.1, 16, 6.6, 'trim'), B(7.2, 14, 7.2, 8.8, 15.6, 9, 'trim'), B(7.4, 12.5, 8.4, 8.6, 14, 9.8, 'sh')]
    return els


def eave_bracket(B):
    """Corbel carved as a bear head: wall plate and strut on the south side, round ears, a snout pointing north."""
    return [B(5, 11, 13, 11, 16, 16, 'trim'), B(6, 12, 9.5, 10, 15, 13, 'trim'), B(6.5, 11.5, 5.5, 9.5, 14.5, 9.5, 'trim'),
            B(6, 11, 2, 10, 14.5, 6, 'trim'), B(6.8, 11.6, .6, 9.2, 13.4, 2, 'trim'), B(7.2, 12.6, .2, 8.8, 13.2, .6, 'sh'),
            B(6.2, 14.5, 4, 7.6, 16, 5.6, 'trim'), B(8.4, 14.5, 4, 9.8, 16, 5.6, 'trim'),
            B(7, 7, 12, 9, 12, 15, 'trim'), B(7, 9, 9, 9, 12, 12, 'sh'), B(7.2, 5, 13, 8.8, 7, 15, 'trim')]


def gutter(B):
    """Hollowed timber trough on the north edge with a carved spout."""
    return [B(0, 9, 0, 16, 10, 5, 'trim'), B(0, 10, 0, 16, 13, 1, 'trim'), B(0, 10, 4, 16, 12, 5, 'trim'),
            B(1, 8, 1, 5, 9, 4, 'trim'), B(11, 8, 1, 15, 9, 4, 'trim'), B(0, 12, 5, 16, 16, 6, 'sh'),
            B(6.5, 6.5, 0, 9.5, 9, 3, 'trim'), B(7.2, 6, 0, 8.8, 6.5, 1.4, 'sh')]
