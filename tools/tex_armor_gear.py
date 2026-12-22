"""Armour of the plain gear layer (docs/GEAR.md): 11 sets, 44 inventory icons and 22 worn layers (humanoid and humanoid_leggings).

    python tools/tex_armor_gear.py [--icons DIR] [--layers DIR]

Six sets of ore metal (frostgold, silver, spirit iron, moonsteel, vermilion, gehenite) and five of what monsters leave behind (wolfhide, batskin,
wraithshroud, boneplate, chitin). Every set has its own helmet and chestplate drawing (own silhouette and ornament), its own palette and its own surface
pattern on the worn model. The icons reuse the half-map renderer of tools/gear_tiers.py (mirror, one light from the upper left, one pixel outline); the
worn layers are painted per face of the 64x32 UV layout by a small painter with a pattern per set. Deterministic, no vanilla pixels.
"""
import argparse
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_tiers as gt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / 'src/main/resources/assets/noctis/textures/item'
LAYERS = ROOT / 'src/main/resources/assets/noctis/textures/entity/equipment'

ORE = ['frostgold', 'silver', 'spirit_iron', 'moonsteel', 'sunstone', 'vermilion', 'gehenite', 'bloodstone', 'emerald', 'lapis']
MOB = ['wolfhide', 'batskin', 'shroud', 'boneplate', 'chitin']


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# ramp: a darkest .. d lightest; T light trim, t dark trim; X gem lit, x gem dark; K opening, k opening edge
PAL = {
    'frostgold': dict(a='#6e4614', b='#a8742a', c='#dca83e', d='#fbe08a', T='#e6f6ff', t='#6aa8e0', X='#bfe6ff', x='#4f88c0', out='#3a2408'),
    'silver': dict(a='#46546e', b='#7a8cae', c='#b4c6e0', d='#f4f8ff', T='#dfe8f2', t='#4e5e7e', X='#9fd0ff', x='#4a78b8', out='#1c2434'),
    'spirit_iron': dict(a='#2f6a5c', b='#4a9884', c='#7cd0b6', d='#c8f6e6', T='#f4fff9', t='#3a7c6c', X='#ffffff', x='#9ee8d2', out='#142e28'),
    'moonsteel': dict(a='#2f5296', b='#4a7fcb', c='#7ab4ea', d='#c4e4ff', T='#ffffff', t='#345aa0', X='#fff6c0', x='#e0b44a', out='#101c3c'),
    'sunstone': dict(a='#8c4a0c', b='#c77614', c='#f0a020', d='#ffd86a', T='#fff6c0', t='#e0602a', X='#ffffff', x='#ffe27a', out='#4a2406'),
    'vermilion': dict(a='#7c2422', b='#b03a2e', c='#e0563a', d='#fb9a60', T='#f0c450', t='#ba8228', X='#fff0a8', x='#d09030', out='#320e0e'),
    'gehenite': dict(a='#2c1a47', b='#4a2f7a', c='#6c459f', d='#9a6ad0', T='#ff9640', t='#c8462a', X='#ffd678', x='#ff9640', out='#0e0618'),
    'bloodstone': dict(a='#3c0c14', b='#7a1a26', c='#b83040', d='#f07a82', T='#e8c8c0', t='#4a1018', X='#ff8a96', x='#c0243a', out='#1a0408'),
    'emerald': dict(a='#0e5a2a', b='#1c9a48', c='#44d870', d='#b8ffd0', T='#f0fff4', t='#0e6a34', X='#ffffff', x='#8affb0', out='#05301a'),
    'lapis': dict(a='#14307a', b='#2a52c0', c='#4f7de6', d='#9ab8ff', T='#f0d060', t='#a8801c', X='#ffe27a', x='#c8a030', out='#0a1640'),
    'wolfhide': dict(a='#4a3426', b='#76563c', c='#a07a56', d='#d2b48c', T='#eadfc8', t='#8c8472', X='#e8c040', x='#a07820', out='#241810'),
    'batskin': dict(a='#2c1628', b='#4e2c46', c='#7a4668', d='#a8709a', T='#c8a0c0', t='#6a3a5e', X='#ff5a6a', x='#a01e3a', out='#140a14'),
    'shroud': dict(a='#3e4e66', b='#5e7490', c='#8aa0bc', d='#c8d8ea', T='#eaf8ff', t='#6a809c', X='#aaf4ff', x='#4ab0c8', out='#161e2c'),
    'boneplate': dict(a='#7c6e56', b='#a89a78', c='#cfc3a0', d='#f2ead2', T='#5a4d3a', t='#3a3226', X='#e8c040', x='#a07820', out='#2c261c'),
    'chitin': dict(a='#34121a', b='#5a2430', c='#8e3a48', d='#cc6672', T='#e8a050', t='#a05a28', X='#ffe070', x='#e08a20', out='#14080c'),
}


def mats(name):
    p = PAL[name]
    m = {k: rgb(p[k]) for k in 'abcdTtXx'}
    m['K'] = (14, 10, 18)
    m['k'] = gt.mix(m['a'], (10, 8, 14), .5)
    m['outline'] = rgb(p['out'])
    return m


# ---------------------------------------------------------------- half maps (letters: a..d body ramp, T/t trim, X/x gem, K opening)
HELMET = {
    'frostgold': ["...T", "..Td", ".bcd", "bcdd", "TTTT", "cKKK", "cKKK", "bKKK", ".b.."],
    'silver': ["..dd", ".bdd", "bcdd", "bccc", "TTTT", "cKKK", "cKkk", "bKKK", "aK.."],
    'spirit_iron': ["...d", "..cd", ".bcd", "bccd", "bTTT", "cKKK", "cKKK", "bKKK", "tb.."],
    'moonsteel': ["...T", "..dd", ".bdd", "bcdd", "bcXX", "TKKK", "cKKK", "bKKK", ".b.."],
    'sunstone': ["T..T", "dT.d", "bdTd", "bcdd", "tttt", "cKKK", "cKKK", "bKKK", ".b.."],
    'vermilion': ["..dd", ".bdd", "bcdd", "bcdd", "TTTT", "cKKK", "cKKK", "bKKK", "tt.."],
    'gehenite': ["T..d", "Tb.d", "tbdd", "bddc", "TTXX", "cKKK", "cKKK", "bKKK", "abK."],
    'bloodstone': ["..T.", ".dT.", "bdcd", "bcdd", "bcXx", "cKKK", "cKkk", "bKKK", ".b.."],
    'emerald': ["...d", "..dd", ".dcd", "dcXd", "bccb", "cKKK", "cKKK", "bKKK", ".bb."],
    'lapis': ["...d", ".bcd", "bcdd", "bccc", "tTTT", "bKKK", "bKKK", "bKKK", "t..."],
    'wolfhide': ["dc..", "dcbb", "bcdd", "bcdd", "TTTT", "cKKK", "cKKK", "TKKK", "T..."],
    'batskin': ["d...", "dd..", "bd.d", "bcdd", "bcdd", "cKKK", "cKKK", "bKKK", ".b.."],
    'shroud': ["...d", "..dd", "..cd", ".bcd", "bbcd", "bKKK", "bKKK", "bKKK", "bb.."],
    'boneplate': ["..dd", ".dcc", "dccc", "dcTT", "bKKK", "cKKK", "cTtT", "bbbb", "...."],
    'chitin': ["..dd", ".bdc", "bcdd", "bXXd", "bXKK", ".cKK", ".aKK", "..bb", "...."],
}
CHEST = {
    'frostgold': ["..dd..", "..dTb.", "cccdb.", "abcddd", ".adddc", "..dXXc", "..cXXc", "..cccc", "..TTTT", "..abbb", "...abb"],
    'silver': ["dddd..", "dTTcb.", "cdddcb", "abTddd", ".adddc", "..ddcc", "..cTTc", "..cccc", "..TTTT", "..abbb", "...abb"],
    'spirit_iron': ["......", ".dd...", ".dcb..", ".bcddT", "..addT", "..ddcT", "..cdcT", "..cccT", ".TTTTT", ".abbbb", ".abbbb"],
    'moonsteel': ["d.....", "dd..d.", "dccdb.", "abcddd", ".adTdc", "..TTcc", "..cTcc", "..cccc", "..TTTT", "..abbb", "...abb"],
    'sunstone': ["T.T...", "dTdTb.", "cccdb.", "abcddd", ".adddc", "..ddXX", "..cdXX", "..cccc", "..ttTT", "..abbb", "...abb"],
    'vermilion': ["dd....", "dccb..", "cccdb.", "abcddd", "TTTTTT", "..ddcc", "..cdcc", "..cccc", "TTTTTT", ".abbbb", ".abbbb"],
    'gehenite': ["T.d...", "dddb..", "cccdb.", "abcddd", ".addXc", "..ddXc", "..cdcc", "..cccc", "..TTtt", "..abbb", "...abb"],
    'bloodstone': ["ddd...", "dccb..", "dcccb.", "abcddd", "abdddc", "..XXXc", "..XXcc", "..cccc", "..tttt", "..abbb", "..aabb"],
    'emerald': ["..d...", ".dd...", "dccb..", "abcddd", ".XddXc", "..dXXc", "..cXcc", "..cccc", "..TTTT", "..abbb", "...abb"],
    'lapis': [".d....", "dccb..", "cccdb.", "abcddd", ".adddc", "..TTTT", "..cdcc", "..cccc", "..TTcc", "..abbb", ".abbbb"],
    'wolfhide': ["TTT...", "TdcT..", "cccdb.", "abTTTT", ".adddc", "..ddcc", "..cdcc", "..cccc", "..TTTT", "..abbb", "...abb"],
    'batskin': ["dd....", "dccb..", "cccdb.", "abcddd", "bbadcc", "bb.dcc", "b..cdc", "...ccc", "..TTTT", "..abbb", "...abb"],
    'shroud': ["..dd..", "ddcb..", "cccdb.", "abcddd", ".adddc", "..ddcc", "..cdcc", "..cbcc", "..cbcc", "..abab", "...a.b"],
    'boneplate': ["T.T...", "dTcb..", "cccdb.", "abTTTT", ".adddK", "..TTTT", "..cdcK", "..TTTT", "..cccK", "..abbb", "...abb"],
    'chitin': ["dd.d..", "ddcb..", "ccccb.", "abcddd", ".adddc", "..tttt", "..dcdc", "..tttt", "..ccTT", "..abbb", "...abb"],
}
LEGS = {
    'frostgold': ["TTTT", "ddcc", "dcbb", "dcb.", "cX..", "cb..", "cb..", "bb..", "tt..", "aa.."],
    'silver': ["TTTT", "dTcc", "dcbb", "dcb.", "TT..", "cb..", "cb..", "bb..", "TT..", "aa.."],
    'spirit_iron': ["TTTT", "ddcc", "dcbT", "dcb.", "cc..", "cbT.", "cb..", "bb..", "bt..", "aa.."],
    'moonsteel': ["TTTT", "ddcc", "dcbb", "TTb.", "dX..", "cb..", "cb..", "TT..", "db..", "ba.."],
    'sunstone': ["tttt", "ddcc", "dcbb", "dcb.", "cT..", "cb..", "cb..", "bb..", "tt..", "aa.."],
    'vermilion': ["TTTT", "ddcc", "dcbb", "dcb.", "TT..", "cb..", "cb..", "bb..", "TT..", "aa.."],
    'gehenite': ["TTtt", "dccc", "dcbb", "ddb.", "dX..", "cb..", "cb..", "cb..", "bb..", "ba.."],
    'bloodstone': ["tttt", "ddcc", "dcbb", "dXb.", "cX..", "cb..", "cb..", "bb..", "tt..", "aa.."],
    'emerald': ["TTTT", "ddcc", "dcXb", "dcb.", "cX..", "cb..", "cb..", "bb..", "TT..", "aa.."],
    'lapis': ["TTTT", "ddcc", "dcbb", "dcb.", "cc..", "cb..", "cb..", "bb..", "tt..", "aa.."],
    'wolfhide': ["TTTT", "ddcc", "dcbb", "dcb.", "cc..", "cb..", "cb..", "bbT.", "TTT.", "T.T."],
    'batskin': ["TTTT", "ddcc", "dcbb", "dcb.", "cc..", "cb..", "cb..", "bb..", "ba..", "a..."],
    'shroud': ["bbbb", "ddcc", "dcbb", "dcb.", "cc..", "cb..", "cb..", "bb..", "b.b.", "a..a"],
    'boneplate': ["TTTT", "ddcc", "dTTb", "dcb.", "cc..", "TTb.", "cb..", "bb..", "tt..", "aa.."],
    'chitin': ["tttt", "ddcc", "dcbb", "dcb.", "tt..", "cb..", "tt..", "bb..", "tt..", "aa.."],
}
BOOT = {
    'frostgold': ["..dd", "..dd", "..dc", "..cc", "..cb", ".ccb", "ccba", "tta."],
    'silver': ["..dd", "..dT", "..dc", "..cc", "..cb", ".ccb", "ccba", "bbaa"],
    'spirit_iron': ["..dd", "..dc", "..cc", "..cb", "..cb", ".ccb", "ccba", "tta."],
    'moonsteel': ["..dd", "..dc", "..cX", "..cb", "..cb", ".ccb", "ccba", "tba."],
    'sunstone': ["..dd", "..dT", "..dc", "..cc", "..cb", ".ccb", "ccba", "tta."],
    'vermilion': ["..dd", "..dc", "..Tc", "..cc", "..cb", ".ccb", "ccba", "Tta."],
    'gehenite': ["..dd", "..cX", "..cc", "..cb", "..cb", ".ccb", "ccba", "bbaa"],
    'bloodstone': ["..dd", "..dc", "..cX", "..cc", "..cb", ".ccb", "ccba", "tta."],
    'emerald': ["..dd", "..dX", "..dc", "..cc", "..cb", ".ccb", "ccba", "TTa."],
    'lapis': ["..dd", "..dc", "..cc", "..cb", "..tT", ".ccb", "ccba", "tta."],
    'wolfhide': ["..TT", "..TT", "..dc", "..cc", "..cb", ".ccb", "ccba", "tta."],
    'batskin': ["..dd", "..dc", "..cc", "..cb", ".ccb", ".ccb", "ccba", "ba.."],
    'shroud': ["..bb", "..bb", "..cb", "..cb", "..cb", ".cbb", "cbba", "b.ba"],
    'boneplate': ["..dd", "..Td", "..dc", "..cc", "..Tb", ".ccb", "ccba", "tta."],
    'chitin': ["..dd", "..tt", "..dc", "..cb", "..tt", ".ccb", "ccba", "tta."],
}


def icon(name, part):
    m = mats(name)
    if part == 'helmet':
        half = HELMET[name]
        return gt.render(half, m, 8, len(half), 4, 3)
    if part == 'chestplate':
        half = CHEST[name]
        return gt.render(half, m, 12, len(half), 2, 3)
    if part == 'leggings':
        half = LEGS[name]
        return gt.render(half, m, 8, len(half), 4, 3)
    return boots(name, m)


def boots(name, m):
    half = BOOT[name]
    rows = [list(r) + ['.', '.'] for r in half]
    for y in (6, 7):
        if not any(c != '.' for c in rows[y][:4]):
            continue
        if rows[y][3] == '.':
            rows[y][3] = gt._fill(rows[y], 3, 'a')
        rows[y][4] = 'a'
    cells = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                X = x + 2
                cells[(X, y + 4)] = m[ch]
                cells[(15 - X, y + 4)] = m[gt.step(gt.SHADE, ch, m)]
    full = dict(cells)
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells:
                full[n] = m['outline']
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for (x, y), col in full.items():
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), col + (255,))
    return im


# ---------------------------------------------------------------- worn layers: a painter over the 64x32 UV layout
def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


class Painter:
    def __init__(self, name):
        self.name = name
        p = PAL[name]
        self.ramp = [rgb(p[k]) for k in 'dcba']          # light .. shade
        self.tl, self.td = rgb(p['T']), rgb(p['t'])
        self.gl, self.gd = rgb(p['X']), rgb(p['x'])
        self.out = rgb(p['out'])
        self.rnd = random.Random(sum(map(ord, name)))
        self.noise = {}

    def n(self, x, y, k=0):
        key = (x, y, k)
        if key not in self.noise:
            self.noise[key] = random.Random(x * 73856093 ^ y * 19349663 ^ k * 83492791 ^ sum(map(ord, self.name))).random()
        return self.noise[key]

    # a tone index 0 (light) .. 3 (shade) for the base surface of this set at the cell (x, y) of a face of size (w, h)
    def tone(self, x, y, w, h, region):
        nm = self.name
        r = self.n(x, y)
        if nm == 'frostgold':
            # gold in hammered vertical bars, a frost of blue crystals gathered in clusters
            bar = x % 4
            if (x // 4 * 7 + y * 3) % 17 in (0, 1) and bar in (1, 2):
                return 'T' if (x + y) % 2 else 't'
            if bar == 0:
                return 0
            if bar == 3:
                return 2
            return 1 if r > .3 else 0
        if nm == 'silver':
            # overlapping scales: a lit rim, a body and a dark lap, each row shifted by half a scale
            sy = y % 3
            sx = (x + (y // 3 % 2) * 2) % 4
            if sy == 0:
                return 0
            if sy == 2:
                return 3 if sx in (0, 3) else 2
            return 1 if sx not in (0,) else 2
        if nm == 'spirit_iron':
            if x % 3 == 0:
                return 2
            if r < .06:
                return 'T'
            return 1 if x % 3 == 1 else 0
        if nm == 'moonsteel':
            row = y // 4
            px = (x + (row % 2) * 4) % 8
            py = y % 4
            if py == 3 or px == 7:
                return 2
            if py == 0:
                return 0
            return 1
        if nm == 'sunstone':
            k = (x + y) % 5
            if (x * 2 + y) % 11 == 0:
                return 'T'
            return 0 if k == 0 else (2 if k == 3 else 1)
        if nm == 'vermilion':
            if y % 8 == 0:
                return 'T'
            band = y % 8
            return 0 if band < 3 else (1 if band < 6 else 2)
        if nm == 'gehenite':
            px, py = x % 8, y % 6
            if px == 0 or py == 0:
                return 3
            if (x * 3 + y * 5) % 31 == 0:
                return 'T'
            if (x * 3 + y * 5) % 31 == 1:
                return 't'
            return 2 if r > .12 else 1
        if nm == 'bloodstone':
            # dark red slabs cut by bright veins and a few drops of blood
            if (x * 5 + y * 3) % 13 == 0:
                return 'T'
            vein = (x + 2 * y) % 9
            if vein == 0:
                return 0
            return 3 if (x // 3 + y // 3) % 2 else 2 if r > .15 else 1
        if nm == 'emerald':
            # cut facets: a lattice of small diamonds, bright at the centre of each, dark in the seams
            d = abs(x % 6 - 3) + abs(y % 6 - 3)
            if d <= 1:
                return 0
            return 1 if d == 2 else (2 if d == 3 else 3)
        if nm == 'lapis':
            # deep blue with specks of gold
            if r < .07:
                return 'T'
            if r < .12:
                return 't'
            return 1 if (x + y // 2) % 4 else 2 if r > .5 else 0
        if nm == 'wolfhide':
            k = (y + int(self.n(x, 0, 5) * 5)) % 5
            t = 1 if k < 3 else 2
            if r < .12:
                t = 0
            if y % 8 == 7:
                return 'T'
            return t
        if nm == 'batskin':
            d = (x + y) % 6
            if d == 0:
                return 3
            if d == 1:
                return 2
            return 1 if r > .3 else 2
        if nm == 'shroud':
            f = (x + int(2 * self.n(0, y // 6, 9))) % 6
            if f == 0:
                return 3
            if f in (1, 5):
                return 2
            return 1 if r > .25 else 0
        if nm == 'boneplate':
            k = y % 4
            if x % 8 == 0 and k != 0:
                return 3
            if k == 3:
                return 3
            if k == 2:
                return 2
            return 0 if k == 0 else 1
        if nm == 'chitin':
            v = (y + abs((x % 8) - 4)) % 5
            if v == 0:
                return 3
            if v == 1:
                return 2
            if v == 2 and x % 8 in (3, 4, 5):
                return 0
            return 1
        return 1
        return 1

    def col(self, v):
        if v == 'T':
            return self.tl
        if v == 't':
            return self.td
        if v == 'G':
            return self.gl
        if v == 'g':
            return self.gd
        return self.ramp[v]

    def face(self, im, x0, y0, w, h, region, opening=None, hem=False):
        """Paint one face rectangle with the set's pattern, a lit top left edge and a shaded lower right edge. `opening` is a predicate of the local
        (x, y) that clears the pixel (the face of a helmet); `hem` tears the lowest rows (a cloth that hangs)."""
        for j in range(h):
            for i in range(w):
                if opening and opening(i, j):
                    continue
                v = self.tone(x0 + i, y0 + j, w, h, region)
                c = self.col(v)
                # bevel on the face
                if j == 0 and v not in ('T', 't'):
                    c = mix(c, (255, 255, 255), .16)
                if i == 0 and v not in ('T', 't'):
                    c = mix(c, (255, 255, 255), .08)
                if j == h - 1:
                    c = mix(c, (0, 0, 0), .26)
                if i == w - 1:
                    c = mix(c, (0, 0, 0), .16)
                if hem and j >= h - 3:
                    r = self.n(x0 + i, y0 + j, 3)
                    if r < (.2, .45, .75)[j - (h - 3)]:
                        continue
                im.putpixel((x0 + i, y0 + j), c + (255,))

    def mark(self, im, x, y, w, h, rows, key):
        """Stamp a small motif (rows of letters, '.' skipped): T/t trim, G/g gem, 0..3 ramp tones."""
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == '.':
                    continue
                c = self.col(int(ch)) if ch.isdigit() else self.col(ch)
                im.putpixel((x + i, y + j), c + (255,))


def helmet_open(name):
    """The face opening of the front (8,8)-(15,15): local cells that stay clear. Vanilla leaves everything below row 4 clear but a nose guard."""
    if name in ('wolfhide', 'shroud', 'batskin'):
        return lambda i, j: j >= 5 or (j == 4 and 2 <= i <= 5)
    if name == 'boneplate':
        return lambda i, j: j >= 5 and not (j == 5 and i in (1, 6)) and not (j == 7 and i in (2, 3, 4, 5))
    if name == 'chitin':
        return lambda i, j: j >= 5 or (j == 4 and 3 <= i <= 4)
    if name == 'gehenite':
        return lambda i, j: (j == 3 and 1 <= i <= 2) or j >= 5 or (j == 4 and i in (1, 2, 5, 6))
    return lambda i, j: j >= 5 or (j == 4 and i in (1, 2, 5, 6) and j > 3) or (j == 3 and i in (2, 3) and name == 'silver')


def paint_humanoid(name):
    p = Painter(name)
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    cloth = name in ('shroud', 'batskin')
    # head: top, bottom, right, front, left, back
    p.face(im, 8, 0, 8, 8, 'head')
    p.face(im, 16, 0, 8, 8, 'head')
    p.face(im, 0, 8, 8, 8, 'head', opening=lambda i, j: j >= 6 and name in ('wolfhide', 'shroud', 'batskin', 'boneplate', 'chitin') and False, hem=cloth)
    p.face(im, 8, 8, 8, 8, 'head', opening=helmet_open(name))
    p.face(im, 16, 8, 8, 8, 'head', hem=cloth)
    p.face(im, 24, 8, 8, 8, 'head', hem=cloth)
    # brow trim across the front and sides of the helmet (rows 4..5) and a crest mark
    for x0 in (0, 8, 16, 24):
        for i in range(8):
            if name in ('frostgold', 'silver', 'vermilion', 'moonsteel', 'spirit_iron'):
                im.putpixel((x0 + i, 12), p.col('T') + (255,)) if x0 != 8 or not helmet_open(name)(i, 4) else None
    # body: top, bottom, right, front, left, back
    p.face(im, 20, 16, 8, 4, 'body')
    p.face(im, 28, 16, 8, 4, 'body')
    p.face(im, 16, 20, 4, 12, 'body')
    p.face(im, 20, 20, 8, 12, 'body', hem=cloth)
    p.face(im, 28, 20, 4, 12, 'body')
    p.face(im, 32, 20, 8, 12, 'body', hem=cloth)
    # arms (right; the left is mirrored by the model)
    p.face(im, 44, 16, 4, 4, 'arm')
    p.face(im, 48, 16, 4, 4, 'arm')
    p.face(im, 40, 20, 4, 12, 'arm', hem=cloth)
    p.face(im, 44, 20, 4, 12, 'arm', hem=cloth)
    p.face(im, 48, 20, 4, 12, 'arm', hem=cloth)
    p.face(im, 52, 20, 4, 12, 'arm', hem=cloth)
    # chest front motif
    motif = {
        'frostgold': ["..G..", ".GTG.", "GTTTG", ".GTG.", "..G.."], 'silver': ["T.T.T", ".TGT.", "TGGGT", ".TGT.", "T.T.T"],
        'spirit_iron': ["..T..", ".TGT.", "TGGGT", ".TGT.", "..T.."], 'moonsteel': [".TTT.", "T.G..", "T.G..", "T.G..", ".TTT."],
        'sunstone': ["..T..", "T.G.T", ".GGG.", "T.G.T", "..T.."], 'vermilion': ["TTTTT", "T.G.T", "TGGGT", "T.G.T", "TTTTT"], 'gehenite': ["g.T.g", ".gTg.", "gTGTg", ".gTg.", "g.T.g"],
        'bloodstone': ["T.G.T", ".GGG.", "..G..", ".T.T.", "..T.."], 'emerald': [".G.G.", "GGGGG", ".GGG.", "..G..", "..G.."], 'lapis': ["T...T", ".TGT.", "TGGGT", ".TGT.", "T...T"],
        'wolfhide': ["T.T.T", ".TTT.", "..T..", ".T.T.", "T...T"], 'batskin': ["T...T", "TT.TT", ".TGT.", "..T..", "..T.."],
        'shroud': ["..T..", ".T.T.", "T.G.T", ".T.T.", "..T.."], 'boneplate': ["TT.TT", ".TTT.", "TTTTT", ".TTT.", "TT.TT"],
        'chitin': ["T.G.T", ".TGT.", "..G..", ".TGT.", "T.G.T"],
    }[name]
    p.mark(im, 22, 22, 5, 5, motif, name)
    # boots: the lowest rows of the legs (right, front, left, back) and the sole
    p.face(im, 8, 16, 4, 4, 'foot')
    for x0 in (0, 4, 8, 12):
        p.face(im, x0, 26, 4, 6, 'foot', hem=cloth and False)
        for i in range(4):
            im.putpixel((x0 + i, 26), p.col('T') + (255,))
    return im


def paint_leggings(name):
    p = Painter(name)
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    cloth = name in ('shroud', 'batskin')
    # legs: top, bottom, right, front, left, back (the whole 12 rows; the cuff is the belt)
    p.face(im, 4, 16, 4, 4, 'leg')
    for x0 in (0, 4, 8, 12):
        p.face(im, x0, 20, 4, 12, 'leg', hem=cloth)
    # knee guards on the front
    knee = {'silver': ["TT", "TT"], 'boneplate': ["TT", "tT"], 'chitin': ["TG", "gT"], 'frostgold': ["TG", "GT"], 'moonsteel': ["TG", "TT"], 'emerald': ["GG", "gG"], 'bloodstone': ["GT", "tG"]}.get(name)
    if knee:
        for x0 in (4,):
            p.mark(im, x0 + 1, 25, 2, 2, knee, name)
    # waist: the lower five rows of the body, all four sides
    for x0, w in ((16, 4), (20, 8), (28, 4), (32, 8)):
        for j in range(27, 32):
            for i in range(w):
                v = p.tone(x0 + i, j, w, 5, 'waist')
                c = p.col(v)
                if j == 27:
                    c = p.col('T')
                im.putpixel((x0 + i, j), c + (255,))
    return im


def build():
    icons = {f'{n}_{p}': icon(n, p) for n in ORE + MOB for p in ('helmet', 'chestplate', 'leggings', 'boots')}
    layers = {n: (paint_humanoid(n), paint_leggings(n)) for n in ORE + MOB}
    return icons, layers


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--icons')
    ap.add_argument('--layers')
    a = ap.parse_args()
    icons, layers = build()
    io = Path(a.icons) if a.icons else ICONS
    lo = Path(a.layers) if a.layers else LAYERS
    io.mkdir(parents=True, exist_ok=True)
    (lo / 'humanoid').mkdir(parents=True, exist_ok=True)
    (lo / 'humanoid_leggings').mkdir(parents=True, exist_ok=True)
    for k, im in icons.items():
        im.save(io / (k + '.png'))
    for n, (h, l) in layers.items():
        h.save(lo / 'humanoid' / (n + '.png'))
        l.save(lo / 'humanoid_leggings' / (n + '.png'))
    print('wrote', len(icons), 'icons and', 2 * len(layers), 'layers')
