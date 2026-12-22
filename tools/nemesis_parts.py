"""The composed bodies of the Nemesis system (docs/NEMESIS.md section 13).

Every visual claim of a Nemesis' description is a small "part": a list of boxes on named bones with its own place in one
atlas. NemesisLook.java picks the parts from the record, NemesisModel.java assembles them into one model. Original art,
hand-written and deterministic (the noise is a hash of the pixel), one texel per model unit like vanilla.

    python tools/nemesis_parts.py            writes assets/noctis/nemesis/parts.json and textures/entity/nemesis_parts(_glow).png

Model space is vanilla's: y grows downwards, the feet are at y 24, the front is -z, the body's right hand is at -x.
"""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/noctis'
W = H = 1024

# ------------------------------------------------------------------ colour

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mul(c, f):
    return tuple(max(0, min(255, int(round(v * f)))) for v in c)


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def noise(*key):
    return hashlib.blake2b(repr(key).encode(), digest_size=2).digest()[0] / 255.0


class Face:
    """One face of a box: a small canvas, painted by hand."""

    def __init__(self, w, h, name, seed):
        self.w, self.h, self.name, self.seed = w, h, name, seed
        self.img = Image.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0))
        self.glow = None

    def px(self, x, y, c, a=255):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.img.putpixel((x, y), (*c, a))

    def light(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if self.glow is None:
                self.glow = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
            self.glow.putpixel((x, y), (*c, 255))
            self.px(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.px(x, y, c)

    def clear(self, x0, y0, x1, y1):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if 0 <= x < self.w and 0 <= y < self.h:
                    self.img.putpixel((x, y), (0, 0, 0, 0))

    def material(self, c, grain=.10, shade=True):
        """The base of every surface: three tones of noise, light from above, a darker hem."""
        front = self.name in ('north', 'south')
        for y in range(self.h):
            for x in range(self.w):
                n = noise(self.seed, self.name, x, y)
                f = 1 + (grain if n > .72 else -grain if n < .28 else 0)
                if shade:
                    if self.name == 'top':
                        f *= 1.14
                    elif self.name == 'bottom':
                        f *= .66
                    else:
                        if y == 0 and self.h > 3:
                            f *= 1.10
                        if y == self.h - 1 and self.h > 3:
                            f *= .80
                        if not front:
                            f *= .86
                        elif self.w > 3 and x in (0, self.w - 1):
                            f *= .90
                self.px(x, y, mul(c, f))


class Box:
    def __init__(self, bone, x, y, z, w, h, d, paint, onto=None, flat=False):
        self.bone, self.x, self.y, self.z, self.w, self.h, self.d = bone, x, y, z, w, h, d
        self.paint, self.onto, self.flat = paint, onto, flat
        self.uv = (0, 0)


def solid(c, grain=.10, then=None):
    """A painter: a material, then an optional decoration(face)."""
    def paint(f):
        f.material(c, grain)
        if then:
            then(f)
    return paint


PARTS = {}


def part(name, boxes):
    assert name not in PARTS, name
    PARTS[name] = boxes


# ------------------------------------------------------------------ who they are

# id: (bloc, colour, second colour, metal of its trim)
FACTIONS = [
    (0, '#701a28', '#1d1418', '#b4975a'),  # vesper: crimson and black, old gold
    (1, '#8fb4c8', '#2c3a48', '#aab6bc'),  # frostfang: ice
    (2, '#d9cfae', '#7a5a22', '#d8a838'),  # dawn: white and gold
    (0, '#4e2a62', '#1e3322', '#8a9a62'),  # thorns: violet and hedge
    (0, '#9fb6d6', '#283450', '#dfe6ee'),  # pale: pale blue and silver
    (0, '#3a3334', '#a8481c', '#d0762c'),  # cinder: soot and ember
    (1, '#77767a', '#3b3a3e', '#8e8c90'),  # ashen: grey
    (2, '#7c6848', '#4a3c28', '#c8a840'),  # penitent: sackcloth and yellow cord
    (1, '#2f4a7a', '#54301c', '#9aa0a8'),  # bjorn: blue wool, iron
]
SKIN_V = ['#ecdcd6', '#e0d4dc', '#d2b4a8', '#b8949a']
SKIN_H = ['#d6a785', '#b9825c', '#8c5c40', '#e3bfa4']
FUR = ['#6e6a66', '#2c2a2e', '#7a5436', '#cfcac0', '#8a3f2a', '#aeb4bb', '#4a3a2c', '#9a8a6a']
HAIR = ['#17131a', '#3a2418', '#6b3f22', '#a8713a', '#d8c078', '#8a2a1c', '#9a979c', '#e4e1dc']
SASH = ['#7a1626', '#2b3a6b', '#bfb59a', '#4a5a2c', '#a5762a', '#53307a', '#1f5b5e', '#8a4a22', '#1a1618', '#56606b', '#5a1030', '#c79a2e']
BUILDS = [(7, 4, 3, 4), (8, 4, 4, 4), (10, 5, 5, 4)]  # torso width, torso depth, arm width, leg width

STEEL, IRON, DARK, SILVER, GOLD, BRONZE = rgb('#8d949c'), rgb('#565a62'), rgb('#2a2c31'), rgb('#cdd5dc'), rgb('#d2a83c'), rgb('#a9742f')
WOOD, BLOODWOOD, BONE, LEATHER, STONE, RUST = rgb('#6b4a2c'), rgb('#6e2a22'), rgb('#ddd3b8'), rgb('#5a3a24'), rgb('#6f6c68'), rgb('#7c4a30')
GLASS, CLOTH, BLOOD, FLAME = rgb('#1b1224'), rgb('#e6e1d2'), rgb('#8e1c1c'), rgb('#f08a2a')

# ------------------------------------------------------------------ garments (torso, arms, legs)


def torso_parts(fi, rank, b):
    bloc, c1, c2, trim = FACTIONS[fi]
    c1, c2, trim = rgb(c1), rgb(c2), rgb(trim)
    tw, td, aw, lw = BUILDS[b]
    x0 = -tw / 2
    z0 = -td / 2
    boxes = []

    def emblem(f, cx, cy):
        """The badge of the faction, five by five."""
        shapes = [
            ['..#..', '.###.', '#.#.#', '..#..', '.###.'],  # vesper: a candle drop
            ['#...#', '.#.#.', '..#..', '#.#.#', '#...#'],  # frostfang: fangs
            ['#.#.#', '.###.', '#####', '.###.', '#.#.#'],  # dawn: sun
            ['#..#.', '.##..', '..##.', '.#..#', '#....'],  # thorns: briar
            ['..#..', '.#.#.', '#.#.#', '.#.#.', '..#..'],  # pale: star
            ['..#..', '..##.', '.###.', '#####', '.###.'],  # cinder: flame
            ['.....', '#.#.#', '#####', '.###.', '..#..'],  # ashen: muzzle
            ['..#..', '#####', '..#..', '..#..', '..#..'],  # penitent: cross
            ['###..', '####.', '.##..', '..#..', '..#..'],  # bjorn: axe
        ]
        for y, row in enumerate(shapes[fi]):
            for x, ch in enumerate(row):
                if ch == '#':
                    f.px(cx - 2 + x, cy - 2 + y, trim)

    def chest_paint(f):
        w, h = f.w, f.h
        mid = w // 2
        front = f.name == 'north'
        if bloc == 0:  # the Houses: coats that get richer
            base = [mix(c2, rgb('#6a6066'), .3), c2, c2, mix(c2, c1, .35), mix(c2, c1, .6), c1][rank - 1]
            f.material(base)
            if front:
                if rank == 1:  # open torn shirt under a vest
                    f.rect(mid - 1, 0, mid + 1, 7, rgb('#c8c0b4'))
                    f.px(mid - 2, 0, rgb('#c8c0b4'))
                    for x in range(0, w, 2):
                        f.clear(x, h - 1, x + 1, h)
                else:
                    f.rect(mid - 1, 0, mid + 1, 4, CLOTH)  # cravat
                    f.px(mid - 1, 4, mul(CLOTH, .75))
                    for y in range(5, h - 2, 2):
                        f.px(mid, y, trim)  # buttons
                if rank >= 3:  # chain of office
                    for i in range(mid):
                        f.px(i, min(h - 1, 1 + i), GOLD if rank >= 4 else BRONZE)
                        f.px(w - 1 - i, min(h - 1, 1 + i), GOLD if rank >= 4 else BRONZE)
                if rank >= 4:  # frogging
                    for y in (5, 7, 9):
                        f.rect(mid - 3, y, mid + 3, y + 1, trim)
                if rank == 6:
                    f.px(mid - 1, h // 2, rgb('#c01838'))
                    f.px(mid, h // 2, rgb('#c01838'))
                emblem(f, 2, h - 5) if rank >= 2 else None
            elif f.name == 'south':
                if rank >= 2:
                    emblem(f, mid, 4)
                f.rect(mid, h - 4, mid + 1, h, mul(base, .6))
        elif bloc == 2:  # the Orders: cloth over steel
            gamb = rgb('#8a7a58') if fi == 2 else rgb('#6a5a40')
            if rank <= 1:
                f.material(gamb)
                for x in range(1, w, 2):
                    f.rect(x, 0, x + 1, h, mul(gamb, .8))
            elif rank == 3:  # brigandine with rivets
                f.material(mix(c2, LEATHER, .5))
                for y in range(1, h - 2, 2):
                    for x in range(1, w, 2):
                        f.px(x, y, SILVER)
            elif rank in (4, 6):  # breastplate
                f.material(SILVER if rank == 6 else STEEL, .05)
                if front or f.name == 'south':
                    f.rect(mid - 1, 1, mid, h - 2, mul(STEEL, 1.35))
                    f.rect(0, h - 3, w, h - 2, mul(STEEL, .6))
                    if rank == 6:
                        f.rect(0, 0, w, 1, GOLD)
                        f.rect(0, h - 3, w, h - 2, GOLD)
            elif rank == 5:  # the inquisitor's black buttoned coat
                f.material(rgb('#231f22'))
                if front:
                    f.rect(mid - 3, 0, mid - 1, h, mul(c1, .8))
                    for y in range(1, h - 1, 2):
                        f.px(mid + 1, y, GOLD)
            else:
                f.material(gamb)
            if rank in (2, 3, 4, 6) and (front or f.name == 'south'):  # tabard
                lo, hi = mid - 2, mid + 2
                f.rect(lo, 3 if rank >= 4 else 1, hi + (w % 2), h, c1)
                f.rect(lo, 3 if rank >= 4 else 1, lo + 1, h, trim)
                emblem(f, mid, 7)
            if front and rank in (1, 5):
                f.rect(w - 3, 2, w - 1, 4, trim)  # the badge
                f.px(w - 2, 3, mul(trim, .6))
            if fi == 7 and (front or f.name == 'south'):  # the penitent's cord over sackcloth
                for i in range(w):
                    f.px(i, 1 + i // 3, rgb('#c8a840'))
        else:  # the Packs: fur first, then what they strapped on it
            fur = mix(rgb('#8a8078'), c2, .25) if fi != 6 else rgb('#807e82')
            f.material(fur, .18)
            if front:
                f.rect(mid - 2, 0, mid + 2, 3, mul(fur, 1.25))  # chest ruff
                f.rect(mid - 1, 3, mid + 1, 4, mul(fur, 1.25))
            if rank >= 2:  # a strap
                for i in range(min(w, h)):
                    f.rect(i, i, i + 2, i + 1, LEATHER)
            if rank >= 3:  # jerkin of hide in the pack's colour
                f.rect(0, 3, w, h - 2, mix(LEATHER, c1, .35))
                if front:
                    f.rect(mid - 1, 3, mid + 1, 7, fur)
                    for y in (7, 8, 9):
                        f.px(mid - 1, y, BONE)
                        f.px(mid, y, mul(LEATHER, .6))
                    emblem(f, 2, h - 5)
                elif f.name == 'south':
                    emblem(f, mid, 6)
            if rank >= 4 and front:  # teeth on a cord
                for x in range(1, w - 1, 2):
                    f.px(x, 1 + abs(x - mid) // 3, BONE)
                    f.px(x, 2 + abs(x - mid) // 3, BONE)
            if rank >= 6:
                for y in range(4, 10, 2):
                    f.rect(1, y, w - 1, y + 1, BONE)
        if f.name not in ('top', 'bottom'):  # belt
            f.rect(0, h - 2, w, h - 1, LEATHER)
            f.px(mid - 1, h - 2, trim)
            f.px(mid, h - 2, trim)

    boxes.append(Box('body', x0, 0, z0, tw, 12, td, chest_paint))

    def arm_paint(f):
        h = f.h
        if bloc == 0:
            base = [mix(c2, rgb('#6a6066'), .3), c2, c2, mix(c2, c1, .35), mix(c2, c1, .6), c1][rank - 1]
            f.material(base)
            if f.name not in ('top', 'bottom'):
                f.rect(0, 8, f.w, 9, CLOTH if rank >= 2 else mul(base, .6))  # cuff
                f.rect(0, 9, f.w, h, rgb('#c4bcc2'))  # pale hand
                if rank >= 4:
                    f.rect(0, 7, f.w, 8, trim)
                for x in range(f.w):
                    f.px(x, h - 1, rgb('#8a7e88'))  # nails
            if f.name == 'bottom':
                f.material(rgb('#a89ea4'))
        elif bloc == 2:
            gamb = rgb('#8a7a58') if fi == 2 else rgb('#6a5a40')
            sleeve = rgb('#231f22') if rank == 5 else mix(c2, LEATHER, .5) if rank == 3 else gamb
            f.material(sleeve)
            if f.name not in ('top', 'bottom'):
                if rank >= 4 and rank != 5:
                    f.rect(0, 5, f.w, 9, SILVER if rank == 6 else STEEL)
                    f.rect(0, 6, f.w, 7, mul(STEEL, .6))
                f.rect(0, 9, f.w, h, LEATHER)  # glove
                f.rect(0, 9, f.w, 10, trim if rank >= 4 else mul(LEATHER, .7))
        else:
            fur = mix(rgb('#8a8078'), c2, .25) if fi != 6 else rgb('#807e82')
            f.material(fur, .18)
            if f.name not in ('top', 'bottom'):
                if rank >= 2:
                    f.rect(0, 6, f.w, 8, LEATHER)
                if rank >= 4:
                    f.rect(0, 6, f.w, 7, trim)
                f.rect(0, 10, f.w, h, mul(fur, .7))
                for x in range(0, f.w, 2):
                    f.px(x, h - 1, BONE)  # claws
            if f.name == 'bottom':
                f.material(mul(fur, .5))

    boxes.append(Box('armR', 1 - aw, -2, -2, aw, 12, 4, arm_paint))
    boxes.append(Box('armL', -1, -2, -2, aw, 12, 4, arm_paint))

    def leg_paint(f):
        h = f.h
        if bloc == 0:
            f.material(mix(c2, DARK, .4))
            if f.name not in ('top', 'bottom'):
                f.rect(0, 7, f.w, h, DARK)  # tall boots
                f.rect(0, 7, f.w, 8, trim if rank >= 4 else mul(DARK, 1.6))
                if rank >= 3:
                    f.px(1, 9, trim)
        elif bloc == 2:
            f.material(rgb('#3c342c') if rank != 5 else rgb('#231f22'))
            if f.name not in ('top', 'bottom'):
                f.rect(0, 8, f.w, h, LEATHER)
                if rank >= 4:
                    f.rect(0, 4, f.w, 8, STEEL if rank != 5 else mul(c1, .7))
                    f.rect(0, 5, f.w, 6, mul(STEEL, .6))
                f.rect(0, h - 1, f.w, h, DARK)
        else:
            fur = mix(rgb('#7a726a'), c2, .25) if fi != 6 else rgb('#747276')
            f.material(fur, .18)
            if f.name not in ('top', 'bottom'):
                f.rect(0, 0, f.w, 5, mix(LEATHER, c1, .25))  # breeches
                for x in range(f.w):
                    if noise(f.seed, 'hem', x) > .5:
                        f.px(x, 5, mix(LEATHER, c1, .25))
                if rank >= 3:
                    f.rect(0, 8, f.w, 9, LEATHER)
                for x in range(0, f.w, 2):
                    f.px(x, h - 1, BONE)

    boxes.append(Box('legR', -lw / 2, 0, -2, lw, 12, 4, leg_paint))
    boxes.append(Box('legL', -lw / 2, 0, -2, lw, 12, 4, leg_paint))

    # skirts, coat tails and cassocks: what tells a rank from across a square
    skirt = 0
    if bloc == 0 and rank >= 3:
        skirt = [0, 0, 5, 6, 8, 9][rank - 1]
    elif bloc == 2 and (fi == 7 or rank >= 5):
        skirt = 9
    elif bloc == 2 and rank >= 2:
        skirt = 4
    elif bloc == 1 and rank >= 3:
        skirt = 3
    if skirt:
        col = {0: mix(c2, c1, [0, 0, .1, .35, .6, 1][rank - 1]), 2: rgb('#6e5c3e') if fi == 7 else (rgb('#231f22') if rank == 5 else c1), 1: mix(LEATHER, c1, .3)}[bloc]

        def skirt_paint(f, col=col):
            f.material(col)
            if f.name not in ('top', 'bottom'):
                f.rect(0, f.h - 1, f.w, f.h, trim if rank >= 4 else mul(col, .65))
                if f.name == 'north':
                    f.clear(f.w // 2 - 1, 2, f.w // 2 + 1, f.h)
                if bloc == 1:
                    for x in range(0, f.w, 2):
                        f.clear(x, f.h - 1, x + 1, f.h)
            else:
                f.clear(0, 0, f.w, f.h)

        boxes.append(Box('body', x0 - .5, 11, z0 - .5, tw + 1, skirt, td + 1, skirt_paint))

    # shoulders and collars by rank
    if rank >= 4 or (bloc == 2 and rank == 3):
        if bloc == 0:
            col = rgb('#e8e4da') if rank >= 5 else mix(c1, c2, .3)

            def collar(f, col=col):
                f.material(col)
                if rank >= 5 and f.name != 'bottom':  # ermine tails
                    for x in range(1, f.w, 3):
                        f.px(x, 1, DARK)
            boxes.append(Box('body', x0 - 1, -1, z0 - .5, tw + 2, 3, td + 1, collar))

            def high(f):
                f.material(c1)
                f.rect(0, 0, f.w, 1, trim)
            boxes.append(Box('body', x0 + .5, -4, td / 2 - .5, tw - 1, 4, 1, high))
        elif bloc == 2:
            metal = SILVER if rank >= 6 else STEEL if rank >= 4 else IRON

            def pauldron(f, metal=metal):
                f.material(metal, .06)
                f.rect(0, f.h - 1, f.w, f.h, trim if rank >= 4 else mul(metal, .6))
                if f.name != 'bottom':
                    f.px(1, 1, mul(metal, 1.4))
            boxes.append(Box('armR', 1 - aw - .5, -3, -2.5, aw + 1, 4, 5, pauldron))
            if rank >= 4:
                boxes.append(Box('armL', -1.5, -3, -2.5, aw + 1, 4, 5, pauldron))
        else:
            pelt = [c1, mul(c1, .9), rgb('#d8d4cc')][rank - 4]

            def mantle(f, pelt=pelt):
                f.material(pelt, .22)
                if f.name not in ('top', 'bottom'):
                    for x in range(f.w):
                        if noise(f.seed, 'tuft', x, f.name) > .5:
                            f.clear(x, f.h - 1, x + 1, f.h)
            boxes.append(Box('body', x0 - 2, -2, z0 - .5, tw + 4, 4, td + 1, mantle))
    return boxes


# ------------------------------------------------------------------ heads

def head_parts():
    for bloc, key, skins in ((0, 'v', SKIN_V), (2, 'h', SKIN_H)):
        for s, sk in enumerate(skins):
            for face in range(4):
                for sex in 'mf':
                    part(f'head.{key}.{s}.{face}.{sex}', [human_head(bloc, rgb(sk), face, sex)])
    for i, fur in enumerate(FUR):
        for muzzle in range(3):
            part(f'head.w.{i}.{muzzle}', wolf_head(i, rgb(fur), muzzle))


def human_head(bloc, skin, face, sex):
    def paint(f):
        f.material(skin, .035)
        lip = mix(skin, rgb('#8a2430'), .55 if sex == 'f' else .25)
        brow = mul(skin, .45)
        white, iris = rgb('#ece6e0'), rgb('#c2182a') if bloc == 0 else [rgb('#3a5a8a'), rgb('#4a3018'), rgb('#3f6a3a'), rgb('#4a3018')][face]
        if f.name != 'north':
            return
        # eyes on row 4
        for x0, x1 in ((1, 2), (6, 5)):
            f.px(x0, 4, white)
            if bloc == 0:
                f.light(x1, 4, iris)
            else:
                f.px(x1, 4, iris)
        if sex == 'f':
            f.px(1, 3, mul(skin, .7)); f.px(2, 3, brow); f.px(5, 3, brow); f.px(6, 3, mul(skin, .7))
            f.px(0, 4, mul(skin, .6)); f.px(7, 4, mul(skin, .6))  # lashes
        else:
            f.rect(1, 3, 3, 4, brow); f.rect(5, 3, 7, 4, brow)
        f.px(3, 5, mul(skin, .84)); f.px(4, 5, mul(skin, .9))  # nose
        if face == 1:  # thin, sharp
            f.rect(3, 6, 5, 7, lip)
            f.px(0, 5, mul(skin, .8)); f.px(7, 5, mul(skin, .8))
        elif face == 2:  # hollow cheeks
            f.rect(2, 6, 6, 7, lip)
            for x in (0, 1, 6, 7):
                f.px(x, 5, mul(skin, .72))
            f.px(1, 6, mul(skin, .72)); f.px(6, 6, mul(skin, .72))
        elif face == 3:  # heavy brow, square jaw
            f.rect(1, 2, 7, 3, mul(skin, .85))
            f.rect(2, 6, 6, 7, mul(lip, .85))
            f.px(0, 7, mul(skin, .75)); f.px(7, 7, mul(skin, .75))
        else:
            f.rect(3, 6, 5, 7, lip)
            f.px(2, 6, mul(skin, .9)); f.px(5, 6, mul(skin, .9))
        if bloc == 0:
            f.px(3, 7, rgb('#f4f2ee')); f.px(4, 7, mul(skin, .7)) if face % 2 else None
            f.px(5 if face % 2 == 0 else 2, 7, rgb('#f4f2ee'))  # the fangs
    return Box('head', -4, -8, -4, 8, 8, 8, paint)


def wolf_head(i, fur, muzzle):
    eye = rgb('#9a9aa0') if i == 5 else rgb('#e8b02a') if i % 3 else rgb('#d8461e')

    def skull(f):
        f.material(fur, .18)
        if f.name == 'north':
            for x0, x1 in ((1, 2), (6, 5)):
                f.px(x0, 2, DARK); f.light(x1, 2, eye); f.light(x1, 3, mul(eye, .8)) if muzzle == 1 else None
            f.rect(1, 1, 3, 2, mul(fur, .55)); f.rect(5, 1, 7, 2, mul(fur, .55))
            f.rect(3, 0, 5, 3, mul(fur, 1.25))
        if f.name in ('west', 'east'):
            f.rect(0, 5, f.w, f.h, mul(fur, 1.2))

    mw, mh, md = [(4, 3, 4), (6, 3, 3), (3, 2, 6)][muzzle]

    def snout(f):
        f.material(mix(fur, rgb('#c8bfb0'), .25), .14)
        if f.name == 'north':
            f.rect(0, 0, f.w, 1, DARK)  # nose
            f.rect(0, f.h - 1, f.w, f.h, rgb('#3a1c1c'))
            f.px(0, f.h - 1, BONE); f.px(f.w - 1, f.h - 1, BONE)
        if f.name in ('west', 'east'):
            f.rect(0, f.h - 1, f.w, f.h, mul(fur, .5))
            for x in range(0, f.w, 2):
                f.px(x, f.h - 1, BONE)

    boxes = [Box('head', -4, -8, -3, 8, 7, 7, skull), Box('head', -mw / 2, -1 - mh - 1, -3 - md, mw, mh, md, snout),
             Box('jaw', -mw / 2 + .5, 0, -md, mw - 1, 1, md, solid(mix(fur, DARK, .4), .12))]

    def ear(f):
        f.material(mul(fur, .85), .15)
        if f.name == 'north':
            f.rect(f.w // 2 - 0, 1, f.w // 2 + 1, f.h, rgb('#8a5a5a'))

    for side in (-1, 1):
        x = -4 if side < 0 else 2
        if muzzle == 1:  # broad head, round ears
            boxes.append(Box('head', x, -10, -1, 2, 2, 1, ear))
        else:
            boxes.append(Box('head', x, -11, -1, 2, 3, 1, ear))
            boxes.append(Box('head', x + (0 if side < 0 else 1), -12, -1, 1, 1, 1, ear))
    return boxes


def hair_parts():
    for ci, col in enumerate(HAIR):
        c = rgb(col)

        def strands(f, c=c):
            f.material(c, .16)
            for x in range(f.w):
                if noise(f.seed, 'strand', x) > .66 and f.name != 'top':
                    f.rect(x, 0, x + 1, f.h, mul(c, .78))

        def cap(f, strands=strands):
            strands(f)
            if f.name == 'north':
                f.clear(0, 3, f.w, f.h)
                f.clear(2, 2, f.w - 2, 3)
            elif f.name in ('west', 'east'):
                for x in range(f.w):
                    front = x >= f.w - 3 if f.name == 'west' else x < 3
                    f.clear(x, 4 if front else 7, x + 1, f.h)
            elif f.name == 'bottom':
                f.clear(0, 0, f.w, f.h)

        def band(name, extra):
            part(f'hair.{name}.{ci}', [Box('head', -4.5, -8.5, -4.5, 9, 9, 9, cap)] + extra)

        band('cropped', [])
        band('swept', [Box('head', -4, -9.5, -2, 8, 1, 6, strands), Box('head', -3, -8, 4, 6, 5, 1, strands)])
        band('long', [Box('head', -4.5, -3, 2, 9, 9, 3, strands), Box('head', -5, -6, -1, 1, 8, 3, strands), Box('head', 4, -6, -1, 1, 8, 3, strands)])
        band('tail', [Box('head', -1, -7, 4, 2, 2, 2, strands), Box('head', -1.5, -6, 5.5, 3, 10, 2, strands)])
        band('braids', [Box('head', -5, -3, -3.5, 2, 10, 2, strands), Box('head', 3, -3, -3.5, 2, 10, 2, strands),
                        Box('head', -5, 4, -3.5, 2, 1, 2, solid(BRONZE)), Box('head', 3, 4, -3.5, 2, 1, 2, solid(BRONZE))])
        band('topknot', [Box('head', -1.5, -11, -1, 3, 3, 3, strands)])
        band('wild', [Box('head', -5, -9, -1, 2, 3, 3, strands), Box('head', 3, -10, -2, 2, 3, 3, strands),
                      Box('head', -2, -10, 1, 3, 2, 3, strands), Box('head', -4, -2, 3, 8, 4, 2, strands), Box('head', 4, -5, 1, 2, 4, 2, strands)])

        # a woman's locks fall in front of the shoulders, under any hat or hood
        part(f'hair.locks.{ci}', [Box('head', -5.2, -5, -4.9, 2, 9, 1, strands), Box('head', 3.2, -5, -4.9, 2, 9, 1, strands)])

        def stubble(f, c=c):
            if f.name in ('north', 'south'):
                for y in range(f.h):
                    for x in range(f.w):
                        if y >= f.h - 2 and not (2 <= x <= 5 and y == f.h - 2):
                            f.px(x, y, mul(c, .7), 90 + int(noise('stubble', x, y) * 50))

        part(f'beard.stubble.{ci}', [Box('head', -4, -4, -4.05, 8, 4, 0, stubble, flat=True)])
        part(f'beard.short.{ci}', [Box('head', -4, -1, -4.5, 8, 2, 2, strands), Box('head', -2, -3, -4.4, 4, 1, 1, strands)])
        part(f'beard.long.{ci}', [Box('head', -3, -1, -4.6, 6, 4, 2, strands), Box('head', -2, 3, -4.6, 4, 2, 1, strands), Box('head', -2, -3, -4.4, 4, 1, 1, strands)])
        part(f'beard.braided.{ci}', [Box('head', -3, -1, -4.6, 6, 2, 2, strands), Box('head', -1, 1, -4.6, 2, 5, 1, strands),
                                     Box('head', -1, 6, -4.6, 2, 1, 1, solid(BRONZE)), Box('head', -2, -3, -4.4, 4, 1, 1, strands)])
    for i, fur in enumerate(FUR):
        c = rgb(fur)

        def tuft(f, c=c):
            f.material(c, .22)

        part(f'tail.{i}', [Box('tail', -1.5, -1, 0, 3, 3, 7, tuft), Box('tail', -2, -1.5, 6, 4, 4, 5, tuft), Box('tail', -1, -.5, 11, 2, 2, 2, solid(mul(c, 1.3), .2))])
        part(f'mane.{i}', [Box('head', -5, -7, 0, 10, 8, 4, tuft), Box('body', -3, -1, 2, 6, 5, 2, tuft)])
        part(f'crest.{i}', [Box('head', -1, -11, -2, 2, 3, 7, tuft), Box('head', -1, -7, 4, 2, 6, 2, tuft)])
        part(f'ruff.{i}', [Box('head', -5.5, -4, -1, 2, 5, 4, tuft), Box('head', 3.5, -4, -1, 2, 5, 4, tuft)])


# ------------------------------------------------------------------ hats, hoods, masks

def hat_parts():
    for fi, (bloc, c1, c2, trim) in enumerate(FACTIONS):
        c1, c2, trim = rgb(c1), rgb(c2), rgb(trim)
        cloth = mul(mix(c1, c2, .7), .8)

        def hood(f, cloth=cloth, trim=trim):
            f.material(cloth)
            if f.name == 'north':
                f.clear(1, 2, f.w - 1, f.h)
                f.rect(1, 1, f.w - 1, 2, trim)
            elif f.name == 'bottom':
                f.clear(0, 0, f.w, f.h)

        part(f'hat.hood.{fi}', [Box('head', -5, -9, -4.8, 10, 10, 10, hood), Box('head', -2, -7, 5, 4, 5, 2, solid(cloth))])
    gold = lambda f: (f.material(GOLD, .12), [f.px(x, 0, mul(GOLD, 1.35)) for x in range(0, f.w, 2)])

    def crown(prongs, jewel):
        out = [Box('head', -4.5, -9, -4.5, 9, 2, 9, lambda f: (f.material(GOLD, .12), f.px(f.w // 2, 1, jewel) if f.name == 'north' else None,
                                                                f.clear(0, 0, f.w, f.h) if f.name in ('top', 'bottom') else None))]
        for x in prongs:
            out.append(Box('head', x, -11, -4.5, 1, 2, 1, gold))
            out.append(Box('head', x, -11, 3.5, 1, 2, 1, gold))
        return out

    part('hat.circlet', crown([-.5], rgb('#d02040'))[:1])
    part('hat.crown', crown([-4.5, -.5, 3.5], rgb('#d02040')))
    part('hat.stolen', [Box(b.bone, b.x + 1.2, b.y - .8, b.z, b.w, b.h, b.d, b.paint) for b in crown([-4.5, 3.5], rgb('#2a9a5a'))])
    black = rgb('#1f1c20')
    band = lambda f: (f.material(black), f.rect(0, f.h - 2, f.w, f.h - 1, rgb('#6a5030')), f.px(f.w // 2, f.h - 2, GOLD) if f.name == 'north' else None)
    part('hat.capotain', [Box('head', -6, -8.5, -6, 12, 1, 12, solid(black)), Box('head', -3.5, -14, -3.5, 7, 6, 7, band)])
    part('hat.widebrim', [Box('head', -7, -8, -7, 14, 1, 14, solid(black)), Box('head', -4, -12, -4, 8, 4, 8, band), Box('head', 3, -14, 0, 1, 4, 2, solid(rgb('#8a1c1c'), .2))])

    def sallet(f):
        f.material(STEEL, .06)
        if f.name == 'north':
            f.clear(1, 4, f.w - 1, f.h)
            f.rect(0, 3, f.w, 4, DARK)
        elif f.name in ('west', 'east'):
            f.rect(0, 3, f.w, 4, mul(STEEL, .6))
        elif f.name == 'bottom':
            f.clear(0, 0, f.w, f.h)

    part('hat.sallet', [Box('head', -4.8, -9, -4.8, 10, 7, 10, sallet), Box('head', -.5, -10.5, -3, 1, 2, 8, solid(STEEL)), Box('head', -3, -3, 4, 6, 2, 2, solid(STEEL))])

    def coif(f):
        f.material(IRON, .2)
        if f.name == 'north':
            f.clear(2, 3, f.w - 2, f.h - 1)
        elif f.name == 'bottom':
            f.clear(0, 0, f.w, f.h)

    part('hat.coif', [Box('head', -4.6, -8.6, -4.6, 9, 9, 9, coif)])
    mitre = lambda f: (f.material(CLOTH, .04), f.rect(f.w // 2 - 0, 0, f.w // 2 + 1, f.h, GOLD), f.rect(0, f.h - 1, f.w, f.h, GOLD))
    part('hat.mitre', [Box('head', -4.5, -10, -3, 9, 3, 6, mitre), Box('head', -3, -13, -2, 6, 3, 4, mitre), Box('head', -1.5, -15, -1, 3, 2, 2, mitre)])
    # the Packs: bone headdress, iron cap, pelt hood
    horn = solid(BONE, .08)
    part('hat.bones', [Box('head', -3, -9.5, -4, 6, 2, 3, horn), Box('head', -6, -10, -1, 2, 2, 2, horn), Box('head', -7, -14, -1, 2, 5, 2, horn),
                       Box('head', 4, -10, -1, 2, 2, 2, horn), Box('head', 5, -14, -1, 2, 5, 2, horn)])
    iron = lambda f: (f.material(IRON, .08), f.rect(0, f.h - 1, f.w, f.h, BRONZE), f.rect(f.w // 2, 0, f.w // 2 + 1, f.h, mul(IRON, 1.4)) if f.name in ('north', 'south', 'top') else None)
    part('hat.ironcap', [Box('head', -4.5, -10, -3.5, 9, 3, 8, iron), Box('head', -.5, -7, -4.5, 1, 4, 1, solid(IRON)),
                         Box('head', -6, -10, -1, 2, 2, 2, horn), Box('head', -7, -12, -1, 1, 3, 1, horn), Box('head', 4, -10, -1, 2, 2, 2, horn), Box('head', 6, -12, -1, 1, 3, 1, horn)])
    # the beaked mask of a plague doctor: over any face, human or wolf
    leather = rgb('#c9bc9a')

    def mask(f):
        f.material(leather, .08)
        if f.name == 'north':
            for x in (1, 5):
                f.rect(x, 2, x + 2, 4, DARK)
                f.light(x, 2, rgb('#7ac0d0'))
            f.rect(0, 0, f.w, 1, mul(leather, .7))

    def beak(f):
        f.material(mul(leather, .9), .08)
        if f.name in ('west', 'east'):
            f.rect(0, f.h // 2, f.w, f.h // 2 + 1, mul(leather, .55))

    part('mask.beak', [Box('head', -4.2, -7, -4.6, 8, 6, 1, mask), Box('head', -1.5, -4, -8, 3, 3, 4, beak), Box('head', -1, -3, -10, 2, 2, 2, beak), Box('head', -.5, -2, -11, 1, 2, 1, solid(DARK))])
    part('mask.beak.wolf', [Box('head', -4.2, -8, -3.6, 8, 4, 1, mask), Box('head', -2, -6, -10, 4, 3, 7, beak), Box('head', -1, -5, -13, 2, 3, 3, beak)])


# ------------------------------------------------------------------ weapons: the grip is at the origin, the tip is towards -y

def wrapped(f):
    f.material(LEATHER)
    for y in range(0, f.h, 2):
        f.rect(0, y, f.w, y + 1, mul(LEATHER, .65))


def blade(c, edge=1.35, rust=False, glint=None):
    def paint(f):
        f.material(c, .05)
        if f.name in ('west', 'east', 'north', 'south'):
            f.rect(0, 0, 1, f.h, mul(c, edge))
            if glint:
                for y in range(1, f.h, 3):
                    f.px(f.w - 1, y, glint)
        if rust:
            for y in range(f.h):
                for x in range(f.w):
                    if noise(f.seed, f.name, 'rust', x, y) > .62:
                        f.px(x, y, mul(RUST, .7 + noise(f.seed, x, y) * .6))
    return paint


def staff(c):
    def paint(f):
        f.material(c, .12)
        for y in range(3, f.h, 7):
            f.rect(0, y, f.w, y + 1, mul(c, .65))
    return paint


def B(x, y, z, w, h, d, paint):
    return Box('weapon', x, y, z, w, h, d, paint)


def chain(y, n, x=0, z=0):
    """Links hanging towards -y from y."""
    out = []
    for i in range(n):
        out.append(B(x - .5, y - 2 * i - 2, z - .5, 1, 2, 1, solid(IRON if i % 2 else STEEL)))
    return out


def weapon_parts():
    glass = blade(GLASS, 1.2, glint=rgb('#a070e0'))
    silver = blade(SILVER, 1.2)
    steel = blade(STEEL)
    grip = B(-.5, -2, -.5, 1, 5, 1, wrapped)

    def guard(c, w=3, d=3, y=-3):
        return B(-w / 2, y, -d / 2, w, 1, d, solid(c))

    def pommel(c, y=3):
        return B(-1, y, -1, 2, 2, 2, solid(c))

    W_ = {}
    # the Houses
    W_[(0, 0)] = [grip, guard(GOLD), B(-1.5, -5, -.5, 3, 2, 1, solid(GOLD)), pommel(GLASS), B(-.5, -20, -.5, 1, 17, 1, glass)]
    cane = staff(rgb('#2c1c18'))
    W_[(0, 1)] = [B(-.5, -13, -.5, 1, 17, 1, cane), pommel(SILVER, 4), B(-.5, -19, -.5, 1, 6, 1, steel), B(-.5, -20, -4.5, 1, 1, 5, steel), B(-.5, -19, -4.5, 1, 4, 1, steel)]
    W_[(0, 2)] = [B(-.5, -2, -.5, 1, 4, 1, wrapped), guard(SILVER, 1, 5), pommel(rgb('#8a1c2c'), 2), B(-.5, -11, -.5, 1, 8, 1, silver)]
    W_[(0, 3)] = [B(-.5, -20, -.5, 1, 32, 1, staff(BLOODWOOD)), B(-.5, -29, -2.5, 1, 9, 3, blade(STEEL)), B(-.5, -31, -1.5, 1, 2, 1, steel), B(-.5, -23, .5, 1, 2, 3, steel), guard(GOLD, 3, 3, -20), pommel(IRON, 11)]
    teeth = [B(-.5, -5 - 2 * i, -2.5, 1, 1, 1, blade(STEEL, 1.5)) for i in range(6)]
    W_[(0, 4)] = [grip, guard(IRON, 3, 5), pommel(IRON), B(-.5, -16, -1.5, 1, 13, 3, steel), B(-.5, -18, -.5, 1, 2, 3, steel)] + teeth
    W_[(0, 5)] = [B(-.5, -3, -.5, 1, 7, 1, wrapped), B(-3, -4, -.5, 6, 1, 1, solid(SILVER)), B(-3, -5, -.5, 1, 1, 1, solid(GOLD)), B(2, -5, -.5, 1, 1, 1, solid(GOLD)),
                  pommel(SILVER, 4), B(-.5, -24, -.5, 1, 20, 1, blade(SILVER, 1.2, glint=GOLD)), B(-1, -8, -1, 2, 2, 2, solid(SILVER))]
    thorn_ball = [B(-2, -17, -2, 4, 4, 4, solid(rgb('#2c3a24'), .2))]
    for dx, dy, dz, w, h, d in ((-4, -16, -.5, 2, 1, 1), (2, -16, -.5, 2, 1, 1), (-.5, -16, -4, 1, 1, 2), (-.5, -16, 2, 1, 1, 2), (-.5, -20, -.5, 1, 3, 1), (-3, -19, -.5, 1, 2, 1), (2, -19, -.5, 1, 2, 1), (-.5, -19, -3, 1, 2, 1), (-.5, -19, 2, 1, 2, 1)):
        thorn_ball.append(B(dx, dy, dz, w, h, d, solid(IRON)))
    W_[(0, 6)] = [B(-.5, -6, -.5, 1, 9, 1, staff(WOOD)), guard(IRON, 2, 2, -7), pommel(IRON)] + chain(-7, 3) + thorn_ball
    canopy = lambda f: (f.material(rgb('#5a1024')), [f.rect(x, 0, x + 1, f.h, rgb('#1d1418')) for x in range(0, f.w, 2)], f.rect(0, f.h - 1, f.w, f.h, CLOTH))
    W_[(0, 7)] = [B(-.5, -20, -.5, 1, 24, 1, staff(rgb('#2c1c18'))), B(-.5, 4, -.5, 1, 1, 3, solid(BONE)), B(-.5, 2, 1.5, 1, 2, 1, solid(BONE)),
                  B(-2, -15, -2, 4, 4, 4, canopy), B(-1.5, -19, -1.5, 3, 4, 3, canopy), B(-2.5, -11, -2.5, 5, 2, 5, canopy),
                  B(-1, -22, -1, 2, 2, 2, solid(GOLD)), B(-.5, -29, -.5, 1, 7, 1, silver), B(-.5, -25, -1.5, 1, 1, 3, silver)]
    W_[(0, 8)] = [B(-.5, -2, -.5, 1, 5, 1, solid(BONE)), B(-1, 3, -1, 2, 2, 2, solid(BONE)), B(-.5, -3, -.5, 1, 1, 2, solid(IRON)),
                  B(-.5, -11, -4.5, 1, 8, 6, blade(STEEL, 1.3)), B(-.5, -10, -5.5, 1, 6, 1, blade(SILVER)), B(-.5, -10, .5, 1, 1, 1, solid(DARK))]
    W_[(0, 9)] = [B(-.5, -2, -.5, 1, 5, 1, solid(CLOTH)), guard(GOLD, 1, 3), pommel(GOLD), B(-.5, -15, -1, 1, 12, 2, blade(SILVER, 1.25)), B(-.5, -17, -1, 1, 2, 1, silver),
                  B(-.5, 5, -1, 1, 5, 2, solid(rgb('#b01830')))]
    # the Packs
    def axe_head(y):
        return [B(-.5, y, -4.5, 1, 3, 4, blade(IRON, 1.5)), B(-.5, y + 4, -4.5, 1, 2, 4, blade(IRON, 1.5)), B(-.5, y + 3, -2.5, 1, 1, 2, solid(IRON)), B(-1, y + 1, -1, 2, 4, 2, solid(DARK)), B(-.5, y + 1, .5, 1, 2, 2, solid(IRON))]
    W_[(1, 0)] = [B(-.5, -11, -.5, 1, 15, 1, staff(WOOD)), B(-.5, -2, -.5, 1, 4, 1, wrapped)] + axe_head(-12)
    spikes = []
    for dx, dy, dz in ((-4, -19, -.5), (3, -19, -.5), (-4, -15, -.5), (3, -15, -.5), (-.5, -19, -4), (-.5, -19, 3), (-.5, -15, -4), (-.5, -15, 3), (-.5, -23, -.5)):
        spikes.append(B(dx, dy, dz, 1, 1, 1, solid(SILVER)))
    W_[(1, 1)] = [B(-1, -10, -1, 2, 14, 2, staff(WOOD)), B(-1.5, 4, -1.5, 3, 2, 3, solid(LEATHER)), B(-3, -22, -3, 6, 11, 6, staff(mul(WOOD, .8))), B(-2, -12, -2, 4, 3, 4, solid(mul(WOOD, .9))),
                  B(-3.5, -17, -3.5, 7, 1, 7, solid(IRON))] + spikes
    W_[(1, 2)] = [B(-.5, -22, -.5, 1, 34, 1, staff(BONE)), B(-.5, -30, -1.5, 1, 7, 3, blade(BONE, 1.15)), B(-.5, -32, -.5, 1, 2, 1, solid(BONE)), B(-.5, -24, -2.5, 1, 1, 1, solid(BONE)), B(-.5, -24, 1.5, 1, 1, 1, solid(BONE)),
                  B(-1, -23, -1, 2, 2, 2, solid(LEATHER)), B(-1, -3, -1, 2, 5, 2, wrapped), B(-1.5, -22, 1, 3, 5, 1, solid(rgb('#8a2a22'), .2))]
    W_[(1, 3)] = [B(-.5, -2, -.5, 1, 4, 1, wrapped)] + chain(-2, 7) + [B(-3, -22, -3, 6, 6, 6, solid(STONE, .2)), B(-3.5, -20, -3.5, 7, 1, 7, solid(IRON)), B(-2, -23, -2, 3, 1, 3, solid(STONE, .2))]
    oar = staff(rgb('#8a7458'))
    W_[(1, 4)] = [B(-.5, -14, -.5, 1, 22, 1, oar), B(-1, 8, -1, 2, 2, 2, solid(rgb('#8a7458'))), B(-.5, -23, -3.5, 1, 10, 7, staff(rgb('#7a6850'))),
                  B(-.5, -28, -3.5, 1, 5, 2, oar), B(-.5, -25, -1.5, 1, 2, 2, oar), B(-.5, -27, 1.5, 1, 4, 1, oar), B(-1, -17, -2, 2, 2, 2, solid(rgb('#b8b4a0'), .25)), B(-1, -21, 1, 2, 1, 1, solid(rgb('#b8b4a0'), .25))]
    W_[(1, 5)] = [B(-.5, -2, -.5, 1, 5, 1, solid(BONE)), guard(IRON, 1, 3), B(-.5, -9, -1.5, 1, 6, 3, steel), B(-.5, -11, -2.5, 1, 2, 3, steel), B(-.5, -10, -3.5, 1, 3, 1, steel), B(-1, 3, -1, 2, 1, 2, solid(IRON))]
    rusted = blade(IRON, 1.4, rust=True)
    W_[(1, 6)] = [B(-.5, -3, -.5, 1, 9, 1, wrapped), B(-.5, -4, -4, 1, 1, 8, solid(RUST, .25)), pommel(RUST, 6), B(-.5, -25, -1.5, 1, 21, 3, rusted), B(-.5, -27, -.5, 1, 2, 1, rusted)]
    claw = [Box('weapon', -2.5, -1, -2.5, 5, 3, 5, lambda f: (f.material(IRON, .15), f.rect(0, 1, f.w, 2, mul(IRON, .55)))),
            Box('weapon', -2.5, -4, -2.5, 5, 1, 5, solid(IRON, .2))]
    for dx in (-2.5, -.5, 1.5):
        claw.append(Box('weapon', dx, 2, -3, 1, 6, 1, blade(SILVER, 1.2)))
        claw.append(Box('weapon', dx, 7, -4, 1, 1, 1, blade(SILVER, 1.2)))
    W_[(1, 7)] = claw
    W_[(1, 8)] = [B(-.5, -3, -.5, 1, 8, 1, wrapped), B(-1, 5, -1, 2, 2, 2, solid(BONE)), B(-.5, -13, -2.5, 1, 10, 4, blade(STEEL, 1.35)), B(-.5, -20, -2, 1, 7, 3, blade(STEEL, 1.35)), B(-.5, -23, -.5, 1, 3, 2, steel), B(-.5, -12, 1.5, 1, 9, 1, solid(DARK))]
    rock = lambda f: (f.material(STONE, .22), [f.px(x, 0, rgb('#4a6a32')) for x in range(f.w) if noise(f.seed, 'moss', x) > .4])
    W_[(1, 9)] = [B(-.5, -16, -.5, 1, 21, 1, staff(WOOD)), B(-1, -2, -1, 2, 5, 2, wrapped), B(-4, -23, -3, 8, 7, 6, rock), B(-5, -21, -2, 1, 4, 4, rock), B(4, -22, -2, 1, 5, 4, rock), B(-3, -24, -2, 5, 1, 4, rock), B(-1, -23.5, -3.5, 2, 8, 7, solid(LEATHER))]
    # the Orders
    bell = lambda f: (f.material(BRONZE, .08), f.rect(0, f.h - 1, f.w, f.h, mul(BRONZE, 1.35)) if f.name != 'bottom' else f.rect(1, 1, f.w - 1, f.h - 1, DARK))
    W_[(2, 0)] = [B(-.5, -15, -.5, 1, 20, 1, staff(WOOD)), B(-1, -2, -1, 2, 5, 2, wrapped), B(-1, -24, -1, 2, 2, 2, solid(BRONZE)), B(-2.5, -22, -2.5, 5, 3, 5, bell), B(-3, -19, -3, 6, 2, 6, bell),
                  B(-4, -17, -4, 8, 2, 8, bell), B(-.5, -15, -.5, 1, 2, 1, solid(IRON))]

    def censer(f):
        f.material(BRONZE, .1)
        if f.name in ('north', 'south', 'west', 'east'):
            for x in range(1, f.w - 1, 2):
                f.light(x, f.h // 2, FLAME)

    W_[(2, 1)] = [B(-.5, -11, -.5, 1, 15, 1, staff(IRON)), B(-1, -2, -1, 2, 5, 2, wrapped), B(-2.5, -17, -2.5, 5, 5, 5, censer), B(-2, -19, -2, 4, 2, 4, solid(BRONZE)), B(-.5, -21, -.5, 1, 2, 1, solid(GOLD)),
                  B(-4, -15, -.5, 2, 1, 1, solid(IRON)), B(2, -15, -.5, 2, 1, 1, solid(IRON)), B(-.5, -15, -4, 1, 1, 2, solid(IRON)), B(-1.5, -12, -1.5, 3, 1, 3, solid(BRONZE))]
    W_[(2, 2)] = [B(-1, -9, -1, 2, 13, 2, staff(WOOD)), B(-.5, 1, -3, 1, 3, 2, wrapped), B(-7, -10, -.5, 14, 1, 1, staff(rgb('#3a2a1c'))), B(-7, -9, -.5, 1, 2, 1, solid(IRON)), B(6, -9, -.5, 1, 2, 1, solid(IRON)),
                  B(-6, -7, -.3, 12, 1, 0, lambda f: f.rect(0, 0, f.w, f.h, rgb('#d8d0c0'))), B(-1.5, -7, 1, 3, 6, 3, lambda f: (f.material(IRON), f.rect(0, 1, f.w, 2, GOLD), f.rect(0, 4, f.w, 5, GOLD))),
                  B(-.5, -12, -.5, 1, 3, 1, solid(SILVER))]
    wrap = lambda f: (f.material(CLOTH, .05), [f.rect(0, y, f.w, y + 1, mul(CLOTH, .72)) for y in range(1, f.h, 3)])
    W_[(2, 3)] = [B(-.5, -3, -.5, 1, 7, 1, wrapped), B(-3, -4, -.5, 6, 1, 1, solid(STEEL)), pommel(STEEL, 4), B(-.5, -19, -1.5, 1, 15, 3, wrap), B(-.5, -23, -1, 1, 4, 2, silver), B(-.5, -9, 1.5, 1, 7, 1, solid(CLOTH))]
    W_[(2, 4)] = [B(-.5, -20, -.5, 1, 31, 1, staff(WOOD)), B(-.5, -28, -2.5, 1, 8, 3, silver), B(-.5, -30, -4.5, 1, 3, 5, silver), B(-.5, -28, -5.5, 1, 4, 2, silver), B(-.5, -32, -.5, 1, 4, 1, silver), B(-.5, -24, .5, 1, 1, 3, silver), B(-1, -21, -1, 2, 2, 2, solid(IRON))]
    prayer = lambda f: (f.material(WOOD, .1), [f.rect(0, y, f.w, y + 1, rgb('#140c08')) for y in range(2, f.h) if noise('prayer', y) > .55])
    W_[(2, 5)] = [B(-.5, -23, -.5, 1, 35, 1, prayer), B(-.5, -29, -5.5, 1, 7, 5, blade(STEEL, 1.4)), B(-.5, -30, -4.5, 1, 1, 3, steel), B(-.5, -22, -4.5, 1, 1, 3, steel), B(-.5, -27, .5, 1, 2, 3, steel), B(-.5, -34, -.5, 1, 6, 1, silver), B(-1, -30, -1, 2, 9, 2, solid(IRON)), pommel(IRON, 11)]
    bells = []
    for x, z, n in ((-3, -1, 3), (0, 1, 4), (3, -1, 3)):
        bells += chain(-6, n, x, z)
        bells += [B(x - 1, -6 - 2 * n - 2, z - 1, 2, 2, 2, bell), B(x - 1.5, -6 - 2 * n - 3, z - 1.5, 3, 1, 3, bell)]
    W_[(2, 6)] = [B(-.5, -5, -.5, 1, 9, 1, staff(WOOD)), B(-3.5, -6, -1.5, 7, 1, 3, solid(BRONZE)), pommel(BRONZE, 4)] + bells
    pot = lambda f: (f.material(rgb('#8a4a2c'), .15), f.rect(0, 1, f.w, 2, DARK))

    def fire(f):
        for y in range(f.h):
            for x in range(f.w):
                if noise(f.seed, f.name, x, y) > .25:
                    f.light(x, y, rgb('#ffd060') if y > f.h // 2 else FLAME)

    pots = []
    for x in (-6, 3):
        pots += [B(x + 1, -23, -.5, 1, 3, 1, solid(IRON)), B(x, -20, -1.5, 3, 4, 3, pot), B(x, -26, -1.5, 3, 3, 3, fire)]
    W_[(2, 7)] = [B(-.5, -23, -.5, 1, 35, 1, staff(WOOD)), B(-5.5, -24, -.5, 11, 1, 1, solid(IRON)), B(-1, -2, -1, 2, 5, 2, wrapped), B(-.5, -27, -.5, 1, 3, 1, solid(IRON))] + pots
    stripes = lambda f: (f.material(CLOTH, .05), [f.px(x, y, rgb('#8a1c1c')) for y in range(f.h) for x in range(f.w) if (x + y) // 3 % 2])
    W_[(2, 8)] = [B(-1, -14, -1, 2, 26, 2, stripes), B(-3, -5, -3, 6, 2, 6, solid(STEEL, .06)), B(-2, -7, -2, 4, 2, 4, solid(STEEL, .06)), B(-.5, -30, -.5, 1, 16, 1, stripes), B(-1, -34, -1, 2, 4, 2, solid(STEEL)), B(-.5, -36, -.5, 1, 2, 1, silver),
                  B(-.5, -27, .5, 1, 5, 6, lambda f: (f.material(rgb('#d9cfae')), f.rect(0, 2, f.w, 3, GOLD))), B(-1.5, -1, -1.5, 3, 4, 3, wrapped)]
    rope = []
    for x, z, n in ((-2.5, -1, 13), (0, 1, 15), (2.5, -.5, 12)):
        rope.append(B(x - .5, -4 - n, z - .5, 1, n, 1, lambda f: (f.material(rgb('#b09a68'), .15), [f.rect(0, y, f.w, y + 1, rgb('#7a6840')) for y in range(0, f.h, 2)])))
        for k in range(3):
            rope += [B(x - 1.5, -5 - n + 4 * k, z - .5, 3, 1, 1, solid(STEEL)), B(x - .5, -5 - n + 4 * k, z - 1.5, 1, 1, 3, solid(IRON))]
    W_[(2, 9)] = [B(-.5, -4, -.5, 1, 8, 1, wrapped), B(-3, -5, -1.5, 6, 1, 3, solid(LEATHER)), pommel(IRON, 4)] + rope
    for (bloc, i), boxes in W_.items():
        part(f'weapon.{bloc}.{i}', boxes)


# ------------------------------------------------------------------ marks, honours and what it carries

def decal(bone, x, y, w, h, paint, side='front'):
    """A sheet one texel thin laid on the outermost face of a bone (the composer pushes it out)."""
    return Box(bone, x, y, 0, w, h, 0, paint, onto=side, flat=True)


def art(rows, colours):
    def paint(f):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in colours:
                    f.px(x, y, colours[ch])
    return paint


FLESH = {'r': rgb('#e8a49a'), 'R': rgb('#7a1c20'), 'd': rgb('#3a0c10'), 'k': rgb('#0e0a0c'), 'w': rgb('#e8e2d8'), 'b': rgb('#8a7a68'), 'l': rgb('#f4d0c0')}


def mark_parts():
    # the scars, at the place the description says
    part('scar.face', [decal('head', 0, -5, 4, 5, art(['r...', 'Rr..', '.Rr.', '..Rl', '...R'], FLESH))])
    part('scar.eye', [decal('head', -4, -8, 8, 6, art(['k.......', '.kk.....', '...kk...', '....kkkk', '.....kkk', '.....R..'], FLESH))])
    part('scar.brow', [decal('head', -3, -8, 4, 5, art(['...r', '..rR', '.rR.', 'rR..', 'R...'], FLESH))])
    part('scar.neck', [decal('head', -4, -2, 8, 2, art(['R.r.R.r.', '.d.R.d.R'], FLESH)), decal('body', -3, 0, 6, 1, art(['rR.rR.'], FLESH))])
    chest = art(['r.......', 'Rr......', 'dRl.....', '.dRr....', '..dRl.r.', '...dRr..', '....dRl.', '.r...dRr', '......dR'], FLESH)
    part('scar.chest', [decal('body', -4, 1, 8, 9, chest)])
    torn = art(['.....', 'ddddd', 'dRrRd', 'rllrR', 'dRRdd', '.d.d.', '.....', 'rR...', '.lrR.', '...rR'], FLESH)
    part('scar.arm', [decal('armR', -2.5, -1, 5, 10, torn), Box('armR', -3.2, 1, -2.2, 1, 6, 4, solid(rgb('#7a1c20'), .25))])
    wraps = lambda f: (f.material(rgb('#d8d0bc'), .1), [f.rect(0, y, f.w, y + 1, rgb('#a89c84')) for y in range(1, f.h, 2)], f.px(f.w // 2, f.h // 2, rgb('#8e1c1c')), f.px(f.w // 2 + 1, f.h // 2 + 1, rgb('#8e1c1c')))
    part('scar.hand', [Box('armL', -1.6, 6, -2.6, 5, 5, 5, wraps)])
    splint = lambda f: (f.material(rgb('#d8d0bc'), .1), [f.rect(0, y, f.w, y + 1, rgb('#8a7e68')) for y in range(0, f.h, 3)])
    part('scar.leg', [Box('legR', -2.6, 3, -2.6, 5, 6, 5, splint), Box('legR', -3.4, 1, -1, 1, 10, 2, staff(WOOD)), Box('legR', 2.4, 1, -1, 1, 10, 2, staff(WOOD))])
    # the sash, in its colour, from the left shoulder to the right hip, with a knot and a tail
    for i, col in enumerate(SASH):
        c = rgb(col)

        def across(f, c=c):
            for y in range(f.h):
                x = int(round((f.w - 3) * (1 - y / max(1, f.h - 1))))
                for k in range(3):
                    f.px(x + k, y, mul(c, [1.25, 1, .72][k]))

        part(f'sash.{i}', [decal('body', -4, 0, 8, 10, across), decal('body', -4, 0, 8, 10, across, 'back'),
                           Box('body', -4.6, 9, -3, 2, 2, 1, solid(c)), Box('body', -5.2, 10, -2.6, 2, 6, 1, lambda f, c=c: (f.material(c), f.rect(0, f.h - 1, f.w, f.h, GOLD)))])
    # the trophies: seven different things hanging from the belt
    def cord(c=LEATHER, n=2):
        return Box('body', -.5, 11, .3, 1, n, 1, solid(c))

    part('trophy.0', [cord(), Box('body', -1.5, 13, 0, 3, 3, 2, art_box(['...', 'k.k', '.k.'], BONE))])  # a skull
    part('trophy.1', [cord(), Box('body', -1, 13, 0, 2, 2, 1, solid(BONE, .1)), Box('body', -.5, 15, 0, 1, 3, 1, solid(BONE, .1))])  # a fang
    part('trophy.2', [cord(rgb('#a01830'), 3), Box('body', -1.5, 14, 0, 3, 3, 1, lambda f: (f.material(GOLD, .1), f.px(1, 1, rgb('#c01838'))))])  # a medal
    part('trophy.3', [cord(), Box('body', -1, 13, 0, 2, 6, 1, solid(rgb('#a8622c'), .3))])  # a lock of hair
    part('trophy.4', [cord(), Box('body', -1, 13, 0, 2, 7, 1, lambda f: (f.material(rgb('#e8e8f0'), .1), f.rect(0, f.h - 2, f.w, f.h, rgb('#2a3040'))))])  # a feather
    part('trophy.5', [cord(IRON), Box('body', -1.5, 13, 0, 3, 4, 1, lambda f: (f.material(SILVER, .1), f.rect(0, 1, f.w, 2, IRON), f.rect(0, 3, f.w, 4, IRON)))])  # a tag
    part('trophy.6', [cord(IRON, 1), Box('body', -1.5, 12, 0, 3, 3, 1, lambda f: (f.material(BRONZE, .1), f.clear(1, 1, 2, 2))), Box('body', -.5, 15, 0, 1, 4, 1, solid(BRONZE)), Box('body', .5, 17, 0, 1, 1, 1, solid(BRONZE))])  # a key
    # the brand: a burnt tally on the upper left arm and the chest, it glows
    def tally(f):
        for x in range(0, f.w, 2):
            f.light(x, 0, rgb('#ffb050'))
            f.light(x, 1, FLAME)
            f.light(x, 2, rgb('#c04a1a'))
        for x in range(f.w):
            f.px(x, 2 - x // 2, rgb('#e86a20'))

    part('brand', [decal('armL', -.5, 1, 4, 3, tally, 'left'), decal('body', 1, 6, 4, 3, tally)])
    # the plating of the counters it learned
    plate = lambda f: (f.material(rgb('#6a7280'), .08), f.rect(0, f.h - 1, f.w, f.h, DARK), f.rect(0, 0, f.w, 1, SILVER) if f.name != 'bottom' else None,
                       [f.px(x, f.h // 2, SILVER) for x in range(1, f.w - 1, 3)])
    part('plate.1', [Box('armR', -3.8, -3.8, -2.8, 6, 5, 6, plate)])
    part('plate.2', [Box('armR', -3.8, -3.8, -2.8, 6, 5, 6, plate), Box('body', -4.5, 1, -3.2, 9, 6, 1, plate)])
    part('plate.3', [Box('armR', -3.8, -3.8, -2.8, 6, 5, 6, plate), Box('body', -4.5, 1, -3.2, 9, 6, 1, plate), Box('armL', -2.2, -3.8, -2.8, 6, 5, 6, plate),
                     Box('body', -4.5, 1, 2.2, 9, 7, 1, plate), Box('legR', -2.6, 4, -2.8, 5, 4, 5, plate), Box('legL', -2.4, 4, -2.8, 5, 4, 5, plate)])
    # what the traits and the temper hang on a body
    part('item.keys', [Box('body', 2, 10, -3.4, 3, 3, 0, art(['.g.', 'g.g', '.g.'], {'g': BRONZE}), flat=True),
                       Box('body', 1.5, 12, -3.5, 1, 4, 1, solid(IRON)), Box('body', 3.5, 12, -3.5, 1, 5, 1, solid(BRONZE)), Box('body', 4.5, 15, -3.5, 1, 1, 1, solid(BRONZE))])
    part('item.purse', [Box('body', -5, 11, -3.6, 4, 4, 3, lambda f: (f.material(rgb('#7a5a2c'), .15), f.rect(0, 0, f.w, 1, DARK), f.px(f.w // 2, 2, GOLD))), Box('body', -4, 10, -3, 2, 1, 2, solid(LEATHER)),
                        Box('body', -3, 15, -3.2, 1, 1, 1, solid(SILVER))])
    part('item.bell', [Box('body', 3, 11, -3.4, 2, 1, 2, solid(BRONZE)), Box('body', 2.5, 12, -3.9, 3, 3, 3, solid(BRONZE, .1)), Box('body', 3.5, 15, -3, 1, 1, 1, solid(DARK))])

    def web(f):
        for y in range(f.h):
            for x in range(f.w):
                if x == y or x + y == f.w - 1 or y == f.h // 2 or x == f.w // 2:
                    f.px(x, y, rgb('#d8d8dc'), 220)

    part('item.wire', [Box('body', -4, 11, -3.5, 4, 4, 1, lambda f: (f.material(IRON, .2), f.clear(1, 1, f.w - 1, f.h - 1))), Box('body', 0, 11, -3.3, 5, 5, 0, web, flat=True)])
    part('item.book', [Box('body', 4, 10, -2, 2, 6, 4, lambda f: (f.material(rgb('#5a1c1c')), f.rect(0, 0, f.w, 1, GOLD), f.rect(0, f.h - 2, f.w, f.h - 1, CLOTH)))])

    def flame_box(f):
        for y in range(f.h):
            for x in range(f.w):
                if noise(f.seed, f.name, x, y) > .2:
                    f.light(x, y, rgb('#ffd060') if y >= f.h // 2 else FLAME)

    part('item.torch', [Box('body', 3.5, -6, 3, 1, 14, 1, staff(WOOD)), Box('body', 3, -8, 2.5, 2, 2, 2, solid(DARK)), Box('body', 2.5, -12, 2, 3, 4, 3, flame_box)])
    part('item.vial', [Box('body', -1, 11, -3.6, 2, 4, 2, lambda f: (f.material(rgb('#3a9a4a'), .1), f.rect(0, 0, f.w, 1, rgb('#d8e8e0')), f.light(0, 2, rgb('#8af07a')))), Box('body', -.5, 10, -3.2, 1, 1, 1, solid(WOOD))])
    coil = lambda f: (f.material(rgb('#b09a68'), .2), f.clear(1, 1, f.w - 1, f.h - 1) if f.name in ('west', 'east') else None)
    part('item.coil', [Box('body', -6, 9, -2.5, 2, 6, 5, coil), Box('body', -4.5, 11, -3.4, 1, 5, 1, staff(WOOD)), Box('body', -4.5, 10, -3.4, 1, 1, 1, solid(IRON))])
    paper = {'R': rgb('#a01c24'), 'p': rgb('#d8c48a'), 'i': rgb('#8a7040')}
    part('item.prayer', [decal('body', -3, 2, 2, 8, art(['RR', 'pp', 'ip', 'pp', 'pi', 'pp', 'ip', '.p'], paper)), decal('body', 2, 3, 2, 6, art(['RR', 'pp', 'pi', 'pp', 'ip', 'p.'], paper))])
    part('item.letters', [decal('body', 0, 4, 4, 3, art(['wwww', 'wkkw', 'wwRw'], FLESH))])
    part('item.drawing', [decal('body', -4, 8, 3, 3, art(['wwR', 'wkw', 'kwk'], FLESH))])
    part('item.moon', [decal('body', -2, 1, 4, 4, art(['.ww.', 'w...', 'w...', '.ww.'], FLESH))])
    part('item.ribbon', [Box('weapon', -1, 2, -1, 2, 1, 2, solid(rgb('#c8a030'))), Box('weapon', .2, 3, -.5, 1, 6, 1, solid(rgb('#c02838'), .15)), Box('weapon', -1.2, 3, .2, 1, 5, 1, solid(rgb('#e8e2d0'), .1))])
    part('item.wrap', [Box('weapon', -1, -12, -1, 2, 6, 2, lambda f: (f.material(CLOTH, .05), [f.rect(0, y, f.w, y + 1, mul(CLOTH, .72)) for y in range(1, f.h, 3)]))])
    part('item.gorget', [Box('body', -4.5, -1, -2.8, 9, 2, 5, lambda f: (f.material(IRON, .25), f.rect(0, f.h - 1, f.w, f.h, DARK)))])
    part('item.armband', [Box('armL', -1.5, 1, -2.5, 5, 2, 5, solid(rgb('#121014')))])
    part('item.ironfur', [Box('body', -4, 1, 2, 8, 8, 1, solid(rgb('#7a808a'), .3)), Box('body', -3, 0, 3, 1, 3, 1, solid(STEEL)), Box('body', 0, 1, 3, 1, 3, 1, solid(STEEL)), Box('body', 2, 0, 3, 1, 3, 1, solid(STEEL))])
    part('item.redjaw', [decal('head', -2, -3, 4, 3, art(['R..R', 'RwwR', '.R.R'], FLESH))])
    part('item.foam', [decal('head', -3, -2, 6, 3, art(['.w..w.', 'w.ww.w', '.w..w.'], {'w': rgb('#f0f4f4')}))])
    part('item.fangs', [Box('head', -2.6, -1, -4.4, 1, 3, 1, solid(BONE, .04)), Box('head', 1.6, -1, -4.4, 1, 3, 1, solid(BONE, .04))])
    part('item.warpaint', [decal('head', -4, -5, 8, 3, art(['R......R', 'RR....RR', '.RR..RR.'], FLESH))])
    part('item.rack', [Box('body', -5, -5, 3, 1, 12, 1, staff(WOOD)), Box('body', 4, -5, 3, 1, 12, 1, staff(WOOD)), Box('body', -5, -4, 3, 10, 1, 1, staff(WOOD)),
                       Box('body', -4, -3, 3, 2, 3, 2, art_box(['..', 'kk', '..'], BONE)), Box('body', 1, -3, 3, 1, 4, 1, solid(SILVER)), Box('body', 2.5, -3, 3, 1, 3, 1, solid(rgb('#6b3f22'), .3))])
    part('item.quiver', [Box('body', 0, 0, 2.2, 3, 9, 3, solid(LEATHER)), Box('body', .5, -3, 2.7, 1, 3, 1, solid(CLOTH)), Box('body', 1.5, -2, 3.7, 1, 2, 1, solid(rgb('#8a1c1c')))])
    for fi, (bloc, c1, c2, trim) in enumerate(FACTIONS):
        c1, c2, trim = rgb(c1), rgb(c2), rgb(trim)

        def banner(f, c1=c1, trim=trim):
            f.material(c1)
            if f.name in ('north', 'south'):
                f.rect(0, 0, f.w, 1, trim)
                f.rect(f.w // 2 - 1, 2, f.w // 2 + 1, f.h - 2, trim)
                f.rect(1, 4, f.w - 1, 6, trim)
                for x in range(0, f.w, 2):
                    f.clear(x, f.h - 1, x + 1, f.h)

        part(f'banner.{fi}', [Box('body', -.5, -16, 3.5, 1, 26, 1, staff(WOOD)), Box('body', -4, -16, 3.6, 8, 10, 0, banner, flat=True), Box('body', -1, -17, 3, 2, 1, 2, solid(GOLD))])

        for band, length in ((0, 13), (1, 19)):
            def cloak(f, c1=c1, c2=c2, trim=trim, band=band):
                f.material(mix(c1, c2, .25) if band else mix(c2, c1, .5))
                if f.name in ('south', 'north'):
                    for x in range(1, f.w, 3):
                        f.rect(x, 2, x + 1, f.h - 1, mul(mix(c1, c2, .4), .8))
                    f.rect(0, f.h - 1, f.w, f.h, trim)
                    if band:
                        f.rect(0, 0, 1, f.h, trim)
                        f.rect(f.w - 1, 0, f.w, f.h, trim)

            part(f'cape.{fi}.{band}', [Box('cape', -5, 0, 0, 10, length, 1, cloak), Box('body', -5, -.5, -2.6, 1, 2, 5, solid(trim)), Box('body', 4, -.5, -2.6, 1, 2, 5, solid(trim))])

    def patchwork(f):
        cols = [rgb('#4a2a32'), rgb('#3a4a34'), rgb('#6a5a3a'), rgb('#2a3450')]
        for y in range(f.h):
            for x in range(f.w):
                f.px(x, y, mul(cols[(x // 4 + 2 * (y // 5)) % 4], 1 + (noise(f.seed, x, y) - .5) * .2))
                if x % 4 == 0 and y % 2 == 0:
                    f.px(x, y, CLOTH)
        for x in range(0, f.w, 2):
            f.clear(x, f.h - 1, x + 1, f.h)

    part('cape.taken', [Box('cape', -5.5, 0, 0, 11, 18, 1, patchwork), Box('body', -2, -.8, -3.2, 4, 2, 1, solid(SILVER))])


def art_box(rows, base):
    def paint(f):
        f.material(base, .08)
        if f.name == 'north':
            for y, row in enumerate(rows):
                for x, ch in enumerate(row):
                    if ch == 'k':
                        f.px(x, y + (f.h - len(rows)) // 2, DARK)
    return paint


# ------------------------------------------------------------------ what each fighting style puts on a body

def kit_parts():
    for b, (tw, td, aw, lw) in enumerate(BUILDS):
        x0, z0 = -tw / 2, -td / 2
        steel = lambda f: (f.material(STEEL, .06), f.rect(0, f.h - 1, f.w, f.h, DARK), f.px(1, 1, SILVER))
        hide = lambda f: (f.material(LEATHER, .14), f.rect(0, 0, f.w, 1, mul(LEATHER, 1.4)))
        linen = lambda f: (f.material(rgb('#cfc4a8'), .1), [f.rect(0, y, f.w, y + 1, rgb('#94886c')) for y in range(1, f.h, 2)])
        # duellist: one steel gauntlet and a shoulder guard on the sword arm, a baldric
        part(f'kit.duellist.{b}', [Box('armR', 1 - aw - .7, -3, -2.6, aw + 1, 3, 5, steel), Box('armR', 1 - aw - .3, 6, -2.3, aw + 1, 4, 5, steel),
                                   decal('body', x0, 0, int(tw), 11, lambda f: [f.rect(int(y * (f.w - 2) / 10), y, int(y * (f.w - 2) / 10) + 2, y + 1, LEATHER) for y in range(f.h)])])
        # brawler: bound forearms and fists, a broad studded belt
        fists = [Box(a, x - .3, 5, -2.4, aw + 1, 5, 5, linen) for a, x in (('armR', 1 - aw), ('armL', -1))]
        part(f'kit.brawler.{b}', fists + [Box('body', x0 - .6, 8.5, z0 - .6, tw + 1, 3, td + 1, lambda f: (f.material(LEATHER), [f.px(x, 1, SILVER) for x in range(1, f.w, 2)]))])
        # ambusher: a dark cloth over the mouth and a short shoulder cape of the same
        shade = rgb('#26242c')
        veil = lambda f: (f.material(shade, .12), f.rect(0, 0, f.w, 1, mul(shade, 1.5)))
        part(f'kit.ambusher.{b}', [Box('head', -4.3, -3, -4.7, 9, 3, 1, veil), Box('body', x0 - 1.5, -.8, z0 - .8, tw + 3, 3, td + 2, veil), Box('body', x0 + 1, 2, z0 - .7, 2, 4, 1, veil)])
        # bulwark: everything it owns: two heavy shoulders, a slab over the chest, thigh plates, a shield on the off arm
        shield = lambda f: (f.material(WOOD, .1), f.rect(0, 0, f.w, 1, IRON), f.rect(0, f.h - 1, f.w, f.h, IRON), f.rect(0, 0, 1, f.h, IRON), f.rect(f.w - 1, 0, f.w, f.h, IRON), f.rect(f.w // 2 - 1, f.h // 2 - 2, f.w // 2 + 1, f.h // 2 + 2, STEEL))
        part(f'kit.bulwark.{b}', [Box('armR', 1 - aw - 1.2, -4, -3, aw + 2, 5, 6, steel), Box('armL', -.8 , -4, -3, aw + 2, 5, 6, steel),
                                  Box('body', x0 - .4, 2, z0 - 1, tw + 1, 6, 1, steel), Box('legR', -lw / 2 - .5, 0, -2.8, lw + 1, 5, 1, steel), Box('legL', -lw / 2 - .5, 0, -2.8, lw + 1, 5, 1, steel),
                                  Box('armL', aw - 1.4, 1, -4.5, 1, 14, 9, shield)])
        # skirmisher: a long scarf that trails behind
        scarf = lambda f: (f.material(rgb('#8a7a4a'), .12), [f.rect(0, y, f.w, y + 1, rgb('#5a4a2a')) for y in range(2, f.h, 4)])
        part(f'kit.skirmisher.{b}', [Box('body', -4.5, -1.2, z0 - .9, 9, 2, td + 2, scarf), Box('body', 1.5, -.5, td / 2 + .4, 2, 11, 1, scarf), Box('body', 2.5, 0, z0 - 1.1, 2, 6, 1, scarf),
                                     Box('legR', -lw / 2 - .2, 7, -2.3, lw, 2, 5, hide), Box('legL', -lw / 2 + .2, 7, -2.3, lw, 2, 5, hide)])
        # butcher: a stained apron over a heavy belly, a meat hook at the hip
        def apron(f):
            f.material(rgb('#b8a488'), .1)
            for y in range(f.h):
                for x in range(f.w):
                    if noise('blood', x // 2, y // 2) > .66:
                        f.px(x, y, mul(BLOOD, .8 + noise(x, y) * .4))
        part(f'kit.butcher.{b}', [Box('body', x0 + .5, 5, z0 - 1.2, tw - 1, 6, 1, apron), Box('body', x0 + .5, 11, z0 - 1.2, tw - 1, 8, 1, apron), Box('body', x0 + 1.5, 0, z0 - .4, 1, 5, 0, solid(LEATHER), flat=True),
                                  Box('body', x0 + tw - 2.5, 0, z0 - .4, 1, 5, 0, solid(LEATHER), flat=True), Box('body', tw / 2, 9, -1, 1, 5, 1, solid(IRON)), Box('body', tw / 2, 14, -2, 1, 1, 2, solid(STEEL))])


# ------------------------------------------------------------------ what the named voices of the story carry and wear

def voice_parts():
    def W_(name, boxes):
        part(f'prop.{name}', boxes)

    def glow_box(c, hot):
        def paint(f):
            f.material(c, .1)
            for y in range(1, f.h - 1):
                for x in range(1, f.w - 1):
                    f.light(x, y, hot if (x + y) % 3 else mix(hot, (255, 255, 255), .5))
        return paint

    book = lambda c: (lambda f: (f.material(c, .1), f.rect(0, 0, f.w, 1, GOLD), f.rect(0, f.h - 1, f.w, f.h, GOLD), f.px(f.w // 2, f.h // 2, GOLD)))
    W_('lantern', [B(-.5, -20, -.5, 1, 30, 1, staff(rgb('#3a2a1c'))), B(-.5, -21, -.5, 1, 1, 5, solid(IRON)), B(-.5, -20, 3, 1, 2, 1, solid(IRON)),
                   B(-1.5, -18, 2, 3, 1, 3, solid(IRON)), B(-2, -17, 1.5, 4, 5, 4, glow_box(IRON, rgb('#7af0d0'))), B(-1.5, -12, 2, 3, 1, 3, solid(IRON))])
    W_('staff', [B(-.5, -20, -.5, 1, 31, 1, staff(WOOD)), B(-1, -22, -1, 2, 2, 2, solid(BONE, .1))])
    W_('hammer', [B(-.5, -10, -.5, 1, 14, 1, staff(WOOD)), B(-1.5, -13, -2.5, 3, 4, 5, solid(IRON, .1))])
    W_('tally', [B(-.5, -12, -.5, 1, 15, 1, lambda f: (f.material(rgb('#c8a878'), .1), [f.rect(0, y, f.w, y + 1, DARK) for y in range(1, f.h, 2)])),
                 B(.5, -10, -.5, 1, 11, 1, lambda f: (f.material(rgb('#b09060'), .1), [f.rect(0, y, f.w, y + 1, DARK) for y in range(0, f.h, 3)]))])
    W_('bottle', [B(-1.5, -6, -1.5, 3, 6, 3, lambda f: (f.material(rgb('#6a1020'), .15), f.rect(0, 2, f.w, 4, rgb('#d8c8a0')))), B(-.5, -9, -.5, 1, 3, 1, solid(rgb('#3a4a30'))), B(-.5, -10, -.5, 1, 1, 1, solid(WOOD))])
    W_('flask', [B(-2, -5, -2, 4, 4, 4, glow_box(rgb('#8aa8a0'), rgb('#70e060'))), B(-.5, -8, -.5, 1, 3, 1, solid(rgb('#b8d0c8'))), B(-1, -9, -1, 2, 1, 2, solid(WOOD))])
    W_('tankard', [B(-2, -5, -2, 4, 5, 4, lambda f: (f.material(WOOD, .12), f.rect(0, 1, f.w, 2, IRON), f.rect(0, 4, f.w, 5, IRON))), B(-2, -6, -2, 4, 1, 4, solid(rgb('#f0ead8'), .08)), B(2, -4, -.5, 1, 3, 1, solid(IRON))])
    W_('cup', [B(-1.5, -4, -1.5, 3, 3, 3, solid(rgb('#e8e4e0'), .05)), B(-2.5, -1, -2.5, 5, 1, 5, solid(rgb('#e8e4e0'), .05)), B(1.5, -3, -.5, 1, 1, 1, solid(rgb('#c8c4c0')))])
    W_('candle', [B(-.5, -6, -.5, 1, 7, 1, solid(rgb('#e8d8a0'), .06)), B(-2, 0, -2, 4, 1, 4, solid(BRONZE)), B(-.5, -8, -.5, 1, 2, 1, lambda f: [f.light(0, y, rgb('#ffd060') if y else (255, 255, 220)) for y in range(f.h)])])
    W_('herbs', [B(-.5, -2, -.5, 1, 5, 1, solid(LEATHER)), B(-2, -8, -1.5, 4, 6, 3, solid(rgb('#5a7a34'), .35)), B(-1, -10, -.5, 2, 2, 1, solid(rgb('#b8a0d0'), .3))])
    W_('horn', [B(-1, -3, -1, 2, 4, 2, solid(BONE, .08)), B(-1.5, -7, -1.5, 3, 4, 3, solid(BONE, .08)), B(-2, -9, -2, 4, 2, 4, solid(BRONZE)), B(-.5, 1, -.5, 1, 3, 1, solid(BONE))])
    W_('slate', [B(-4, -9, -.5, 8, 9, 1, lambda f: (f.material(rgb('#3a5a70'), .08), [f.px(x, y, rgb('#d8f0ff')) for x in range(1, f.w - 1) for y in (2, 4, 6) if noise('rime', x, y) > .35]))])
    W_('bone', [B(-.5, -12, -.5, 1, 15, 1, solid(BONE, .08)), B(-2, -14, -1, 4, 3, 2, solid(BONE, .08)), B(-1.5, 2, -1, 3, 2, 2, solid(BONE, .08))])
    W_('book', [Box('weaponL', -3, -6, -1.5, 6, 7, 2, book(rgb('#5a1c24'))), Box('weaponL', -2.5, -5.5, .5, 5, 6, 1, solid(rgb('#e8dcc0'), .04))])
    W_('ashbook', [Box('weaponL', -3, -6, -1.5, 6, 7, 2, book(rgb('#3a3432'))), Box('weaponL', -2.5, -5.5, .5, 5, 6, 1, solid(rgb('#a8a09a'), .2))])
    # the tools of the ordinary people (TownLook)
    W_('pickaxe', [B(-.5, -13, -.5, 1, 18, 1, staff(WOOD)), B(-.5, -15, -5, 1, 2, 10, solid(IRON, .1)), B(-.5, -13, -5, 1, 2, 1, solid(STEEL)), B(-.5, -13, 4, 1, 2, 1, solid(STEEL))])
    W_('hoe', [B(-.5, -16, -.5, 1, 24, 1, staff(WOOD)), B(-.5, -17, -3.5, 1, 1, 4, solid(IRON, .1)), B(-1.5, -17, -4.5, 3, 3, 1, solid(IRON, .12))])
    W_('fork', [B(-.5, -14, -.5, 1, 22, 1, staff(WOOD)), B(-2, -15, -.5, 4, 1, 1, solid(IRON)), B(-2, -20, -.5, 1, 5, 1, solid(IRON)), B(-.5, -20, -.5, 1, 5, 1, solid(IRON)), B(1, -20, -.5, 1, 5, 1, solid(IRON))])
    straw = lambda f: (f.material(rgb('#b8914c'), .16), [f.rect(0, y, f.w, y + 1, rgb('#7a5a2a')) for y in range(1, f.h, 2)], f.rect(0, 0, f.w, 1, rgb('#d8b878')))
    W_('broom', [B(-.5, -10, -.5, 1, 22, 1, staff(WOOD)), B(-1.5, 12, -1, 3, 2, 2, solid(LEATHER)), B(-2.5, 14, -1.5, 5, 5, 3, straw)])
    W_('basket', [Box('weaponL', -3, 0, -3, 6, 4, 6, straw), Box('weaponL', -3, -3, -.5, 1, 3, 1, solid(LEATHER)), Box('weaponL', 2, -3, -.5, 1, 3, 1, solid(LEATHER)),
                  Box('weaponL', -3, -4, -.5, 6, 1, 1, solid(LEATHER)), Box('weaponL', -2, -1, -2, 4, 1, 4, solid(rgb('#8a2a24'), .35))])
    pail = lambda f: (f.material(WOOD, .12), f.rect(0, 0, f.w, 1, IRON), f.rect(0, f.h - 2, f.w, f.h - 1, IRON))
    for side, bone in (('bucket', 'weapon'), ('bucket.left', 'weaponL')):
        W_(side, [Box(bone, -2.5, 2, -2.5, 5, 5, 5, pail), Box(bone, -2, 2, -2, 4, 1, 4, solid(rgb('#4a7ab0'), .12)), Box(bone, -.5, -1, -.5, 1, 3, 1, solid(IRON))])
    # worn on the head and the body
    W_('spectacles', [decal('head', -3, -5, 6, 3, art(['gg..gg', 'g.gg.g', 'gg..gg'], {'g': GOLD}))])
    W_('wrinkles', [decal('head', -4, -7, 8, 7, art(['.d.dd.d.', '........', '........', 'd......d', '.d....d.', '........', '.d....d.'], {'d': rgb('#7a5a52')}))])
    W_('tired', [decal('head', -3, -3, 6, 1, art(['dd..dd'], {'d': rgb('#5a3a52')}))])
    W_('ash', [decal('head', -4, -4, 8, 4, art(['a.......', 'aa....a.', '.a...aaa', '......a.'], {'a': rgb('#2a2626')}))])
    W_('petals', [decal('head', -4, -6, 8, 6, art(['.......p', '......pP', 'p.......', 'Pp......', '.p....p.', '......Pp'], {'p': rgb('#e07898'), 'P': rgb('#a82858')}))])
    W_('thorns', [decal('body', -3, 2, 6, 4, art(['g..g..', '.gggg.', '.gRRg.', 'g.gg.g'], {'g': rgb('#6a8a3a'), 'R': rgb('#d0305a')}))])
    linen = lambda f: (f.material(CLOTH, .05), f.rect(0, f.h - 1, f.w, f.h, mul(CLOTH, .7)))
    W_('wimple', [Box('head', -4.6, -9, -4.6, 9, 3, 9, linen), Box('head', -5, -7, -1, 1, 9, 6, linen), Box('head', 4, -7, -1, 1, 9, 6, linen), Box('head', -4, -7, 4, 8, 9, 1, linen), Box('body', -4, -.5, -2.8, 8, 3, 1, linen)])
    W_('kerchief', [Box('head', -4.6, -9, -4.4, 9, 3, 9, linen), Box('head', -2, -7, 4.4, 4, 4, 1, linen)])
    shawl = lambda f: (f.material(rgb('#3a4458'), .14), f.rect(0, f.h - 1, f.w, f.h, rgb('#7af0d0')))
    W_('shawl', [Box('body', -6, -1, -3, 12, 4, 6, shawl), Box('body', -5, 3, -3.1, 3, 4, 1, shawl), Box('body', 2, 3, -3.1, 3, 4, 1, shawl)])
    W_('sack', [Box('body', -4, -2, 2.5, 8, 10, 5, lambda f: (f.material(rgb('#8a7450'), .22), f.rect(0, 2, f.w, 3, DARK))), Box('body', -3, -5, 3.5, 1, 4, 1, solid(BONE)), Box('body', 1, -4, 4, 2, 2, 2, solid(GOLD, .2)), Box('body', 2.5, -6, 3, 1, 5, 1, solid(SILVER))])
    for b, (tw, td, aw, lw) in enumerate(BUILDS):
        x0, z0 = -tw / 2, -td / 2

        def apron(c, tools):
            def paint(f):
                f.material(c, .12)
                f.rect(0, 0, f.w, 1, mul(c, .6))
                if tools and f.h > 5:
                    f.rect(1, 3, f.w - 1, 4, mul(c, .55))
                    for x in range(2, f.w - 1, 2):
                        f.rect(x, 1, x + 1, 4, IRON if x % 4 else BRONZE)
            return paint

        for name, c, tools in (('smith', LEATHER, True), ('apron', rgb('#c8b898'), False)):
            part(f'kit.{name}.{b}', [Box('body', x0 + .5, 4, z0 - 1.1, tw - 1, 7, 1, apron(c, tools)), Box('body', x0 + .5, 11, z0 - 1.1, tw - 1, 8, 1, apron(c, False)),
                                    Box('body', x0 + 1.5, 0, z0 - .4, 1, 4, 0, solid(LEATHER), flat=True), Box('body', x0 + tw - 2.5, 0, z0 - .4, 1, 4, 0, solid(LEATHER), flat=True)])
    # the ears a person of the Packs keeps in human shape
    for ci, col in enumerate(HAIR):
        c = rgb(col)

        def pelt(f, c=c):
            f.material(c, .18)
            if f.name == 'north' and f.w > 1:
                f.rect(1, 1, f.w, f.h, rgb('#9a6464'))

        part(f'ears.{ci}', [Box('head', -5, -10, -1.5, 2, 3, 1, pelt), Box('head', -5, -11, -1.5, 1, 1, 1, pelt), Box('head', 3, -10, -1.5, 2, 3, 1, pelt), Box('head', 4, -11, -1.5, 1, 1, 1, pelt)])


# ------------------------------------------------------------------ packing and writing

def footprint(b):
    w, h, d = int(b.w), int(b.h), int(b.d)
    return 2 * (w + d), d + h


def pack(boxes):
    order = sorted(range(len(boxes)), key=lambda i: (-footprint(boxes[i])[1], -footprint(boxes[i])[0], i))
    x = y = shelf = 0
    for i in order:
        fw, fh = footprint(boxes[i])
        if x + fw > W:
            x, y, shelf = 0, y + shelf, 0
        if y + fh > H:
            raise SystemExit('atlas full')
        boxes[i].uv = (x, y)
        x += fw
        shelf = max(shelf, fh)
    return y + shelf


def draw(b, seed, atlas, glow):
    w, h, d = int(b.w), int(b.h), int(b.d)
    u, v = b.uv
    faces = {}
    if d:
        faces.update(top=(u + d, v, w, d), bottom=(u + d + w, v, w, d), west=(u, v + d, d, h), east=(u + d + w, v + d, d, h))
    faces['north'] = (u + d, v + d, w, h)
    faces['south'] = (u + 2 * d + w, v + d, w, h)
    front = None
    for name, (x, y, fw, fh) in faces.items():
        if not fw or not fh:
            continue
        f = Face(fw, fh, name, seed)
        if d == 0 and name == 'south':  # a sheet shows the same thing from both sides
            atlas.paste(front.img.transpose(Image.FLIP_LEFT_RIGHT), (x, y))
            if front.glow:
                glow.paste(front.glow.transpose(Image.FLIP_LEFT_RIGHT), (x, y))
            continue
        b.paint(f)
        front = f if name == 'north' else front
        atlas.paste(f.img, (x, y))
        if f.glow:
            glow.paste(f.glow, (x, y))


def build():
    head_parts()
    hair_parts()
    hat_parts()
    weapon_parts()
    mark_parts()
    kit_parts()
    voice_parts()
    for fi in range(len(FACTIONS)):
        for rank in range(1, 7):
            for b in range(3):
                part(f'torso.{fi}.{rank}.{b}', torso_parts(fi, rank, b))
    # identical boxes (the same painter at the same size on the same part name) share nothing: every box has its own patch
    boxes, seeds = [], []
    for name, bs in PARTS.items():
        for i, b in enumerate(bs):
            boxes.append(b)
            # the two arms or legs of a garment get the same grain; builds of one garment too
            seeds.append((name.rsplit('.', 1)[0] if name.startswith('torso') else name, b.bone.rstrip('RL'), i if not name.startswith('torso') else 0))
    used = pack(boxes)
    atlas, glow = Image.new('RGBA', (W, H)), Image.new('RGBA', (W, H))
    for b, s in zip(boxes, seeds):
        draw(b, s, atlas, glow)
    parts = {}
    for name, bs in PARTS.items():
        parts[name] = [[b.bone, b.uv[0], b.uv[1], round(b.x, 2), round(b.y, 2), round(b.z, 2), int(b.w), int(b.h), int(b.d), b.onto or ''] for b in bs]
    return used, {'size': [W, H], 'parts': parts}, atlas, glow


def main():
    used, data, atlas, glow = build()
    out = ASSETS / 'nemesis'
    out.mkdir(parents=True, exist_ok=True)
    lines = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, separators=(",", ":"))}' for k, v in data['parts'].items())
    (out / 'parts.json').write_text('{\n "size": [%d, %d],\n "parts": {\n%s\n }\n}\n' % (W, H, lines), encoding='utf-8', newline='\n')
    atlas.save(ASSETS / 'textures/entity/nemesis_parts.png', optimize=True)
    glow.save(ASSETS / 'textures/entity/nemesis_parts_glow.png', optimize=True)
    print(f'{len(data["parts"])} parts, {sum(len(v) for v in data["parts"].values())} boxes, atlas rows used {used}/{H}')


if __name__ == '__main__':
    main()
