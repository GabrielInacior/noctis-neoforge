"""Worn layers of the armour beauty pass: composes the 64x32 `humanoid` and `humanoid_leggings` textures (and their emissive twins) from face designs.

A design is a function returning {face key: rows of zone letters}. Keys (size in pixels):
  head.front head.side head.back head.top (8x8)   hat.front hat.side hat.back hat.top (8x8; the shell 0.5 px proud that vanilla also builds around a worn helmet)
  body.front body.back (8x12)   body.side (4x12)   arm.outer arm.front arm.inner arm.back (4x12)   arm.top (4x4)
  boot.front boot.side boot.back (4x6)   boot.sole (4x4)
  (leggings layer) leg.front leg.side leg.back (4x7, the thigh to the knee)   waist.front waist.back (8x5)   waist.side (4x5)   leg.top (4x4)
`side` is the face of the character's right (u runs back to front); the left face is its mirror. See gear_armour_kit for the letters.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_armour_kit as K  # noqa: E402


def box(ox, oy, w, h, d):
    return dict(top=(ox + d, oy, w, d), bottom=(ox + d + w, oy, w, d), right=(ox, oy + d, d, h), front=(ox + d, oy + d, w, h), left=(ox + d + w, oy + d, d, h),
                back=(ox + 2 * d + w, oy + d, w, h))


HEAD, HAT = box(0, 0, 8, 8, 8), box(32, 0, 8, 8, 8)
BODY, ARM, LEG = box(16, 16, 8, 12, 4), box(40, 16, 4, 12, 4), box(0, 16, 4, 12, 4)


class Sheet:
    def __init__(self, pal, grain=0, form=True, seed=0):
        self.pal, self.grain, self.form, self.seed = pal, grain, form, seed
        self.im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
        self.glow = Image.new('RGBA', (64, 32), (0, 0, 0, 0))

    def put(self, face, rows, *, flip=False, dy=0, **kw):
        if not rows:
            return
        x0, y0, w, h = face
        if flip:
            rows = [r[::-1] for r in rows]
        kw.setdefault('grad', False)
        kw.setdefault('form', self.form)
        kw.setdefault('grain', self.grain)
        kw.setdefault('seed', self.seed + x0 * 7 + y0 * 13 + dy)
        cells = K.shade(rows, self.pal, wrap=True, **kw)
        for (x, y), (c, g) in cells.items():
            X, Y = x0 + x, y0 + y + dy
            self.im.putpixel((X, Y), tuple(c) + (255,))
            if g:
                self.glow.putpixel((X, Y), tuple(c) + (255,))


# Share (percent) of flat pixels that step a tone: hammered metal a little, hide and cloth more, cut gems hardly at all.
GRAIN = {'frostgold': 40, 'silver': 36, 'spirit_iron': 36, 'moonsteel': 36, 'sunstone': 36, 'vermilion': 30, 'gehenite': 40, 'lapis': 30, 'emerald': 24,
         'bloodstone': 36, 'wolfhide': 44, 'batskin': 40, 'shroud': 40, 'boneplate': 40, 'chitin': 32}


def paint(name, design):
    """Returns (humanoid, leggings, glow_humanoid, glow_leggings) images for the set `name` from its design dict."""
    pal = K.PAL[name]
    d = design
    hu, lg = Sheet(pal, GRAIN.get(name, 8), True, sum(map(ord, name))), Sheet(pal, GRAIN.get(name, 8), True, sum(map(ord, name)) + 5)
    # helmet: right, front, left, back, top of the head and of its proud shell
    for box_, key in ((HEAD, 'head'), (HAT, 'hat')):
        hu.put(box_['top'], d.get(key + '.top'))
        hu.put(box_['right'], d.get(key + '.side'))
        hu.put(box_['front'], d.get(key + '.front'))
        hu.put(box_['left'], d.get(key + '.side'), flip=True)
        hu.put(box_['back'], d.get(key + '.back'))
    # chest: body and the arm (the model mirrors the left arm)
    hu.put(BODY['top'], d.get('body.top'))
    hu.put(BODY['right'], d.get('body.side'))
    hu.put(BODY['front'], d.get('body.front'))
    hu.put(BODY['left'], d.get('body.side'), flip=True)
    hu.put(BODY['back'], d.get('body.back'))
    hu.put(ARM['top'], d.get('arm.top'))
    hu.put(ARM['bottom'], d.get('arm.bottom'))
    hu.put(ARM['right'], d.get('arm.outer'))
    hu.put(ARM['front'], d.get('arm.front'))
    hu.put(ARM['left'], d.get('arm.inner'))
    hu.put(ARM['back'], d.get('arm.back'))
    # boots: the lower six rows of the leg faces and the sole
    for face, key, flip in (('right', 'boot.side', False), ('front', 'boot.front', False), ('left', 'boot.side', True), ('back', 'boot.back', False)):
        hu.put(LEG[face], d.get(key), flip=flip, dy=6)
    hu.put(LEG['bottom'], d.get('boot.sole'))
    # leggings: the upper seven rows of the legs, the belt on the lower five rows of the body
    lg.put(LEG['top'], d.get('leg.top'))
    for face, key, flip in (('right', 'leg.side', False), ('front', 'leg.front', False), ('left', 'leg.side', True), ('back', 'leg.back', False)):
        lg.put(LEG[face], d.get(key), flip=flip)
    for face, key, flip in (('right', 'waist.side', False), ('front', 'waist.front', False), ('left', 'waist.side', True), ('back', 'waist.back', False)):
        lg.put(BODY[face], d.get(key), flip=flip, dy=7)
    return hu.im, lg.im, hu.glow, lg.glow


def layers_of(name):
    from gear_armour_designs import DESIGNS
    return paint(name, DESIGNS[name]())
