"""Bjornheim Hold: the flat worn armour layers (textures/entity/equipment/humanoid and humanoid_leggings).

tools/arsenal.py calls worn(tier) for the `bjorn` set only, so no other line changes by a single byte. The flat layer is what a
player wears under the 3D parts of tools/regalia.py (the bear-skull helm, the pauldrons, the fur mantle), so it carries the
colour and the surface: pelt, mail, plate, rune plates, carved oak, and leaves the 3D parts the silhouette.

    Initiate   hide and pelt: a bear-pelt cowl, a hide tunic under a fur collar, wrapped trousers, fur-topped boots
    Adept      mail: a steel cap with a nasal bar and a mail aventail, a mail hauberk, a heavy fur collar
    Ascendant  plate: a bear-skull helm, bronze-edged steel plate, a woad tabard, studded tassets
    Exalted    blackened metal with bronze and glowing woad rune plates (fire resistant dark metal)
    Eternal    carved oak and gold, a great fur mantle, radiant woad runes

Pillow only. Light from the top left, a lit top and left edge on every face, no pure black.
"""
from PIL import Image

from bjorn_decor import BRONZE, DARK_OAK, OAK, WOAD, hsh

# ---- materials: six ramps, 0 darkest .. 5 highlight
HIDE = ['#1d120b', '#3a2416', '#5a3a22', '#7b5434', '#a07548', '#c79a68']
FUR = ['#1d130c', '#3a2819', '#5a412a', '#7e5f3f', '#a58360', '#d0b48c']                  # brown bear
PALE_FUR = ['#3a2a18', '#6a4f2e', '#98744a', '#c29c68', '#e2c690', '#f8e8c0']             # the Eternal mantle: honey
STEEL = ['#1a1e28', '#363c4c', '#5c6578', '#8891a6', '#b6bfd0', '#e8edf7']
PLATE = ['#1a1d2a', '#383e54', '#5f6a8a', '#8a97b8', '#b6c3de', '#eaf0fb']
DARK_METAL = ['#07080e', '#12141f', '#212638', '#343c56', '#4e5878', '#7683a4']
BONE = ['#2e261c', '#5b4d38', '#8d7b5c', '#bcab85', '#e2d5b0', '#fffbe6']
GLOW = ['#10315e', '#1f5aa8', '#3f8ee6', '#7cc4ff', '#b4e4ff', '#ffffff']
GOLD = ['#3c2207', '#6d4311', '#a86c1a', '#dd9d2a', '#f7d257', '#fff8be']


def px(im, x, y, col):
    if col is None:
        im.putpixel((x, y), (0, 0, 0, 0))
    else:
        c = col.lstrip('#')
        im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))


def rects(u, v, w, h, d):
    return dict(top=(u + d, v, w, d), bottom=(u + d + w, v, w, d), right=(u, v + d, d, h),
                front=(u + d, v + d, w, h), left=(u + d + w, v + d, d, h), back=(u + d + w + d, v + d, w, h))


HEAD, TORSO, ARM, LEG = rects(0, 0, 8, 8, 8), rects(16, 16, 8, 12, 4), rects(40, 16, 4, 12, 4), rects(0, 16, 4, 12, 4)
SIDES = ('right', 'front', 'left', 'back')


def bevel(im, rect, mat, rows=None, base=3):
    """A bevelled panel: lit top and left edge, shaded bottom and right, one highlight corner."""
    x, y, w, h = rect
    r0, r1 = rows or (0, h)
    for j in range(r0, r1):
        for i in range(w):
            lv = base
            if j == r0 or i == 0: lv = base + 1
            if j == r1 - 1 or i == w - 1: lv = base - 1
            if j == r0 and i == 0: lv = base + 2
            if j == r1 - 1 and i == w - 1: lv = base - 2
            px(im, x + i, y + j, mat[max(0, min(5, lv))])


def fur(im, rect, mat, rows=None, seed=0, ragged=False, fringe=0):
    """Pelt: tufts of three tones and dark gaps; a ragged lower edge when asked."""
    x, y, w, h = rect
    r0, r1 = rows or (0, h)
    for j in range(r0, r1):
        for i in range(w):
            n = hsh(i + 3 * (j // 2), j, seed + 11)
            lv = (4, 3, 3, 2, 3, 4, 2, 3)[(i + j // 2 * 3 + seed) % 8]
            if n < 14: lv -= 1
            if n > 88: lv += 1
            if j == r0: lv = max(lv, 3) + (i % 2 == 0)
            if ragged and j >= r1 - 1 and (i + seed) % 2: continue
            px(im, x + i, y + j, mat[max(0, min(5, lv))])
    if fringe:
        for i in range(w):
            if (i + seed) % 2 == 0: px(im, x + i, y + r1, mat[2])


def mail(im, rect, mat, rows=None):
    x, y, w, h = rect
    r0, r1 = rows or (0, h)
    for j in range(r0, r1):
        for i in range(w):
            lv = 3 if (i + j) % 2 == 0 else 2
            if j == r0: lv += 1
            if i == 0 and j > r0: lv += 1
            px(im, x + i, y + j, mat[lv])


def hband(im, rect, row, mat, lv=3, edge=True):
    x, y, w, h = rect
    for i in range(w):
        px(im, x + i, y + row, mat[lv + 1 if i == 0 else lv])
        if edge and row + 1 < h: px(im, x + i, y + row + 1, mat[1])


def rivets(im, rect, rows, cols, mat):
    x, y, w, h = rect
    for j in rows:
        for i in cols:
            px(im, x + i, y + j, mat[5])
            if j + 1 < h: px(im, x + i, y + j + 1, mat[1])


def worn(tier):
    """(humanoid layer, humanoid_leggings layer) of the Bjornheim Hold at one tier (0 Initiate .. 4 Eternal)."""
    body = (HIDE, STEEL, PLATE, DARK_METAL, DARK_OAK)[tier]
    pelt = PALE_FUR if tier == 4 else FUR
    trim = (BRONZE, BRONZE, BRONZE, BRONZE, GOLD)[tier]
    one, two = Image.new('RGBA', (64, 32)), Image.new('RGBA', (64, 32))

    # ------------------------------------------------------------------ helmet
    fx, fy, fw, fh = HEAD['front']
    for name in ('top',) + SIDES:
        r = HEAD[name]
        x, y, w, h = r
        if tier == 0:                                        # the pelt cowl
            fur(one, r, pelt, seed=1)
            continue
        if tier == 1:                                        # a steel cap, mail below the brow
            bevel(one, r, STEEL, rows=(0, 4 if name != 'top' else h))
            if name != 'top':
                mail(one, r, STEEL, rows=(4, 8) if name != 'front' else (7, 8))
            continue
        if tier == 2:                                        # a bone dome, steel cheek guards and mail
            bevel(one, r, BONE, rows=(0, 5 if name != 'top' else h))
            if name in ('left', 'right'):
                bevel(one, r, PLATE, rows=(5, 8))
            elif name == 'back':
                mail(one, r, STEEL, rows=(5, 8))
            continue
        if tier == 3:                                        # blackened metal, a bronze brow band
            bevel(one, r, DARK_METAL, rows=(0, 5 if name != 'top' else h), base=3)
            if name in ('left', 'right'):
                bevel(one, r, DARK_METAL, rows=(5, 8), base=2)
            elif name == 'back':
                mail(one, r, DARK_METAL, rows=(5, 8))
            continue
        bevel(one, r, DARK_OAK, rows=(0, 5 if name != 'top' else h), base=3)    # carved oak and gold
        if name in ('left', 'right', 'back'):
            fur(one, r, pelt, rows=(5, 8), seed=3, ragged=True)
    # ears (the 3D rig adds the round ears; the flat layer marks them on the top face)
    tx, ty = HEAD['top'][:2]
    for i, j in ((0, 0), (1, 0), (0, 1), (6, 0), (7, 0), (7, 1)):
        px(one, tx + i, ty + j, (pelt if tier in (0, 4) else BONE if tier == 2 else body)[4 if i < 4 else 3])
    # the face: an open window under the brow
    if tier == 0:
        for j in range(3, 8):
            for i in range(1, 7): px(one, fx + i, fy + j, None)
        for i in (1, 6): px(one, fx + i, fy + 3, BONE[5])           # fangs on the rim of the cowl's mouth
        for i in range(8): px(one, fx + i, fy + 2, pelt[4 if i % 2 else 3])
        for i in range(8): px(one, fx + i, fy + 1, pelt[3])
    elif tier == 1:
        for j in range(4, 7):
            for i in range(1, 7): px(one, fx + i, fy + j, None)
        for j in range(3, 7):
            px(one, fx + 3, fy + j, STEEL[4]); px(one, fx + 4, fy + j, STEEL[3])     # the nasal bar
        hband(one, HEAD['front'], 3, BRONZE, 3, edge=False)
        for i in range(8): px(one, fx + i, fy + 7, STEEL[3 if i % 2 else 2])
        px(one, fx + 0, fy + 4, pelt[3]); px(one, fx + 0, fy + 5, pelt[2]); px(one, fx + 7, fy + 4, pelt[3]); px(one, fx + 7, fy + 5, pelt[2])
    elif tier == 2:                                      # the skull: brow ridge, eye sockets showing the wearer's eyes, a muzzle bridge
        for i in range(8): px(one, fx + i, fy + 3, BONE[2 if i % 2 else 3])
        for j in range(4, 8):
            for i in range(1, 7): px(one, fx + i, fy + j, None)
        for j in range(3, 6):
            px(one, fx + 3, fy + j, BONE[4]); px(one, fx + 4, fy + j, BONE[3])       # the nose ridge
        px(one, fx + 3, fy + 6, BONE[5]); px(one, fx + 4, fy + 6, BONE[1])               # the nose
        for i in (1, 6): px(one, fx + i, fy + 2, BONE[1])                                # the socket hollows over the eyes
    elif tier == 3:
        for i in range(8): px(one, fx + i, fy + 2, BRONZE[4 if i < 4 else 3])
        for j in range(3, 8):
            for i in range(1, 7): px(one, fx + i, fy + j, None)
        for i in (1, 2, 5, 6): px(one, fx + i, fy + 3, GLOW[4 if i in (1, 5) else 3])    # runed eye slits
        for j in range(3, 7): px(one, fx + 3, fy + j, BRONZE[4]); px(one, fx + 4, fy + j, BRONZE[3])
    else:
        for i in range(8): px(one, fx + i, fy + 2, GOLD[4 if i < 4 else 3])
        for i in (3, 4): px(one, fx + i, fy + 1, GLOW[5 if i == 3 else 4])
        for j in range(3, 8):
            for i in range(1, 7): px(one, fx + i, fy + j, None)
        for i in (1, 2, 5, 6): px(one, fx + i, fy + 3, GOLD[4 if i in (1, 5) else 3])
        for j in range(3, 6): px(one, fx + 3, fy + j, GOLD[4]); px(one, fx + 4, fy + j, GOLD[3])

    # ------------------------------------------------------------------ chestplate: torso
    for name in SIDES:
        r = TORSO[name]
        if tier == 0: bevel(one, r, HIDE)
        elif tier == 1: mail(one, r, STEEL)
        elif tier == 2: bevel(one, r, PLATE)
        elif tier == 3: bevel(one, r, DARK_METAL)
        else: bevel(one, r, DARK_OAK)
    bx, by = TORSO['front'][:2]
    kx, ky = TORSO['back'][:2]
    if tier == 0:                                            # crossed straps and a buckled belt
        for k in range(8):
            px(one, bx + k, by + 1 + k, HIDE[1]); px(one, bx + 7 - k, by + 1 + k, HIDE[1])
        for k in range(1, 4):
            px(one, bx + k, by + k, HIDE[5])
        hband(one, TORSO['front'], 9, BRONZE, 3)
        px(one, bx + 3, by + 9, BRONZE[5]); px(one, bx + 4, by + 9, BRONZE[4])
    elif tier == 1:                                          # leather straps over the mail
        for j in range(2, 9):
            px(one, bx + 1, by + j, HIDE[3]); px(one, bx + 6, by + j, HIDE[2])
        hband(one, TORSO['front'], 9, BRONZE, 3)
        px(one, bx + 3, by + 9, BRONZE[5]); px(one, bx + 4, by + 9, BRONZE[4])
    elif tier == 2:                                          # bronze-edged plate on a woad tabard
        for j in range(3, 12):
            px(one, bx + 3, by + j, WOAD[4]); px(one, bx + 4, by + j, WOAD[3])
            px(one, kx + 3, ky + j, WOAD[3]); px(one, kx + 4, ky + j, WOAD[2])
        for i in range(8):
            px(one, bx + i, by + 8, BRONZE[4 if i == 0 else 3])
            px(one, bx + i, by + 9, BRONZE[1])
        rivets(one, TORSO['front'], (2, 5), (1, 6), BRONZE)
    elif tier == 3:                                          # bronze plates and a glowing rune
        for j in (2, 5, 8):
            hband(one, TORSO['front'], j, BRONZE, 3, edge=False)
        for i, j in ((2, 3), (5, 3), (3, 4), (4, 4), (3, 5), (4, 5), (3, 6), (4, 6)):
            px(one, bx + i, by + j, GLOW[4 if i < 4 else 3])
        for j in range(3, 12):
            px(one, kx + 3, ky + j, WOAD[2]); px(one, kx + 4, ky + j, WOAD[1])
    else:                                                    # oak with gold bands and a radiant rune
        for j in (2, 8):
            hband(one, TORSO['front'], j, GOLD, 3, edge=False)
        for i, j in ((2, 3), (5, 3), (3, 4), (4, 4), (3, 5), (4, 5), (3, 6), (4, 6)):
            px(one, bx + i, by + j, GLOW[5 if i < 4 else 4])
        for x0, y0 in ((bx, by), (kx, ky)):
            px(one, x0 + 3, y0 + 9, GOLD[5]); px(one, x0 + 4, y0 + 9, GOLD[4])
    # the collar: fur on the neck row of the torso faces
    for name in SIDES:
        fur(one, TORSO[name], pelt, rows=(0, 1 if tier == 0 else 2), seed=5 + tier, ragged=tier >= 1)
    face_top = TORSO['top']
    bevel(one, face_top, body if tier != 1 else STEEL)
    if tier >= 1:
        fur(one, face_top, pelt, seed=9)

    # ------------------------------------------------------------------ chestplate: arms
    for name in ('top',) + SIDES:
        r = ARM[name]
        x, y, w, h = r
        if name == 'top':
            if tier == 0: bevel(one, r, HIDE)
            elif tier == 1: mail(one, r, STEEL)
            elif tier == 2: bevel(one, r, PLATE)
            elif tier == 3: bevel(one, r, BRONZE)
            else: fur(one, r, pelt, seed=2)
            continue
        if tier == 0:
            bevel(one, r, HIDE, rows=(0, 10)); fur(one, r, FUR, rows=(0, 2), seed=4, ragged=True)
            hband(one, r, 9, HIDE, 1, edge=False)
            for i in range(w): px(one, x + i, y + 8, HIDE[1] if i % 2 else BRONZE[3])
        elif tier == 1:
            mail(one, r, STEEL, rows=(0, 10)); fur(one, r, FUR, rows=(0, 2), seed=4, ragged=True)
            hband(one, r, 9, BRONZE, 3, edge=False)
        elif tier == 2:
            bevel(one, r, STEEL, rows=(0, 10)); bevel(one, r, PLATE, rows=(0, 4))
            hband(one, r, 3, BRONZE, 3, edge=False); hband(one, r, 9, BRONZE, 3, edge=False)
            px(one, x + 1, y + 1, BRONZE[5])
        elif tier == 3:
            bevel(one, r, DARK_METAL, rows=(0, 10)); bevel(one, r, BRONZE, rows=(0, 4), base=3)
            hband(one, r, 4, DARK_METAL, 2, edge=False); hband(one, r, 9, BRONZE, 3, edge=False)
            px(one, x + 1, y + 1, GLOW[4]); px(one, x + 2, y + 2, GLOW[3])
            for j in range(5, 9): px(one, x + 1, y + j, GLOW[3 if j % 2 else 2])
        else:
            bevel(one, r, DARK_OAK, rows=(0, 10)); fur(one, r, PALE_FUR, rows=(0, 5), seed=6, ragged=True)
            hband(one, r, 5, GOLD, 3, edge=False); hband(one, r, 9, GOLD, 3, edge=False)
            for j in range(6, 9): px(one, x + 1, y + j, GLOW[4 if j % 2 else 3])

    # ------------------------------------------------------------------ boots (first layer, lower legs)
    for name in SIDES:
        r = LEG[name]
        x, y, w, h = r
        if tier == 0:
            bevel(one, r, HIDE, rows=(6, 12)); fur(one, r, FUR, rows=(6, 8), seed=7, ragged=True)
            for i in range(w): px(one, x + i, y + 9, HIDE[1 if i % 2 else 5])
        elif tier == 1:
            bevel(one, r, STEEL, rows=(6, 12)); fur(one, r, FUR, rows=(6, 7), seed=7, ragged=True)
            hband(one, r, 9, BRONZE, 3, edge=False)
        elif tier == 2:
            bevel(one, r, PLATE, rows=(6, 12)); hband(one, r, 6, BRONZE, 3, edge=False)
            if name == 'front': px(one, x + 1, y + 8, BRONZE[5]); px(one, x + 2, y + 8, BRONZE[3])
        elif tier == 3:
            bevel(one, r, DARK_METAL, rows=(6, 12)); hband(one, r, 6, BRONZE, 3, edge=False)
            if name == 'front': px(one, x + 1, y + 8, GLOW[4]); px(one, x + 2, y + 9, GLOW[3])
        else:
            bevel(one, r, DARK_OAK, rows=(6, 12)); fur(one, r, PALE_FUR, rows=(6, 8), seed=7, ragged=True)
            hband(one, r, 9, GOLD, 3, edge=False)
            if name == 'front': px(one, x + 1, y + 10, GLOW[4])
        for i in range(w): px(one, x + i, y + 11, (HIDE, STEEL, PLATE, DARK_METAL, DARK_OAK)[tier][1])

    # ------------------------------------------------------------------ leggings: hips, legs
    for name in SIDES:
        r = TORSO[name]
        if tier == 0: bevel(two, r, HIDE, rows=(7, 12))
        elif tier == 1: mail(two, r, STEEL, rows=(7, 12))
        elif tier == 2: bevel(two, r, PLATE, rows=(7, 12))
        elif tier == 3: bevel(two, r, DARK_METAL, rows=(7, 12))
        else: bevel(two, r, DARK_OAK, rows=(7, 12))
        hband(two, r, 7, (BRONZE, BRONZE, BRONZE, BRONZE, GOLD)[tier], 3, edge=True)
    bx, by = TORSO['front'][:2]
    px(two, bx + 3, by + 7, trim[5]); px(two, bx + 4, by + 7, trim[4])
    for name in SIDES:
        r = LEG[name]
        x, y, w, h = r
        if tier == 0:
            bevel(two, r, HIDE, rows=(0, 10))
            for j in (2, 4, 6):
                for i in range(w): px(two, x + i, y + j, HIDE[1])
        elif tier == 1:
            mail(two, r, STEEL, rows=(0, 10))
        elif tier == 2:
            bevel(two, r, PLATE, rows=(0, 10)); hband(two, r, 5, BRONZE, 3, edge=False)
            if name == 'front': px(two, x + 1, y + 4, BRONZE[5]); px(two, x + 2, y + 4, BRONZE[3])
        elif tier == 3:
            bevel(two, r, DARK_METAL, rows=(0, 10)); hband(two, r, 9, BRONZE, 3, edge=False)
            if name == 'front':
                for j in range(2, 6): px(two, x + 1, y + j, GLOW[4 if j % 2 else 3])
        else:
            bevel(two, r, DARK_OAK, rows=(0, 10)); hband(two, r, 9, GOLD, 3, edge=False)
            fur(two, r, PALE_FUR, rows=(0, 2), seed=8, ragged=True)
            if name == 'front':
                for j in range(3, 7): px(two, x + 1, y + j, GLOW[4 if j % 2 else 3])
    # a fur kilt over the thighs: the leggings layer carries it from Adept up
    if tier >= 1:
        for name in SIDES:
            x, y, w, h = LEG[name]
            fur(two, (x, y, w, h), pelt, rows=(0, 2), seed=12, ragged=True)
    return one, two
