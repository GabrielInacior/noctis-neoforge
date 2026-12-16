"""The longhouse of Frostfang, the armouries of the Dawnwatch, the rose gardens of the Thorn Court and
the ossuaries of the Pale Dynasty: the pieces that make each of those cities look like itself.
"""
import math

import salon_kit as K
from salon_kit import ORDER, STY, M, piece, gen, tile, hsh, ramp_of, put, rgb, mixc, vnoise, grid
from salon_models import PLANKS, NAME, shaped, free, WOOL, TRIM, LANTERN
from PIL import Image

W = 'minecraft:'


@gen('salon_meat')
def meat():
    R = ['#3a0a10', '#6e1219', '#951c24', '#b83a3c', '#d66a62', '#f0a898']

    def f(x, y):
        n = vnoise(x * 2, y, 4, 2.4)
        v = 1 + int(n * 3.4)
        if (x + y // 2) % 5 == 0:
            v = 5
        return R[min(5, v)]
    return tile(f)


@gen('salon_totem')
def totem():
    wood = ['#2c1c10', '#4a3220', '#6a4a2e', '#8a6640', '#a98458']
    red, teal, white, ink = '#b8303a', '#2f9a94', '#ece4cc', '#140c08'
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            put(im, x, y, wood[2 + (1 if hsh(x, y, 3) > .6 else 0) - (1 if hsh(x, y, 7) > .86 else 0)])
    faces = {
        (0, 0): ['D......D', 'DD....DD', 'DRRDDRRD', 'DWDRRDWD', '.DRRRRD.', '..DWWD..', '..WDDW..', '...DD...'],
        (8, 0): ['.TTTTTT.', 'TTWWWWTT', 'TWDTTDWT', 'TWDTTDWT', 'TTTTTTTT', '.TT..TT.', '..DWWD..', '...DD...'],
        (0, 8): ['.RR..RR.', 'RRRRRRRR', 'RWDRRDWR', 'RRRRRRRR', 'RRDDDDRR', 'RRDWWDRR', '.RRDDRR.', '..RRRR..'],
        (8, 8): ['DD....DD', 'DDDDDDDD', 'DWDDDDWD', 'DDDWWDDD', '.DDWWDD.', '..DDDD..', '...DD...', '........'],
    }
    key = {'D': ink, 'R': red, 'T': teal, 'W': white}
    for (ox, oy), rows in faces.items():
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    put(im, ox + i, oy + j, key[ch])
    return im


@gen('salon_runeglow')
def runeglow():
    im = Image.new('RGBA', (16, 16))
    g = ['#2a6a9a', '#5ac0f0', '#bff0ff']
    glyphs = [((1, 1), (1, 6)), ((1, 1), (4, 3)), ((4, 3), (1, 5)), ((8, 1), (8, 6)), ((8, 3), (11, 1)), ((8, 4), (11, 2)), ((1, 9), (4, 14)), ((4, 9), (1, 14)),
              ((8, 9), (8, 14)), ((8, 9), (11, 11)), ((11, 11), (8, 12))]
    for p, q in glyphs:
        K.line(im, p, q, g[1])
    for p, q in glyphs[:5]:
        put(im, p[0], p[1], g[2])
    return im


@gen('salon_runedim')
def runedim():
    im = Image.new('RGBA', (16, 16))
    g = '#3a3a4a'
    glyphs = [((1, 1), (1, 6)), ((1, 1), (4, 3)), ((4, 3), (1, 5)), ((8, 1), (8, 6)), ((8, 3), (11, 1)), ((8, 4), (11, 2)), ((1, 9), (4, 14)), ((4, 9), (1, 14)),
              ((8, 9), (8, 14)), ((8, 9), (11, 11)), ((11, 11), (8, 12))]
    for p, q in glyphs:
        K.line(im, p, q, g)
    return im


# ------------------------------------------------------------------ Frostfang
@piece('frost_hide_tent', 'Hide Tent', (0, 0, 0, 16, 16, 16), ref='minecraft:block/white_wool', style='frost',
       recipe=shaped(' S /LLL/LLL', dict(S=W + 'stick', L='noctis:fur_block'), 1) if False else shaped('S S/LLL/LLL', dict(S=W + 'stick', L=W + 'leather'), 1))
def hide_tent(m):
    m.tex(hide='decor_hide')
    for i in range(8):
        y0, y1 = 2 * i, 2 * i + 2
        if i < 3:
            m.b((i, y0, 0), (5, y1, 16), 'hide')
            m.b((11, y0, 0), (16 - i, y1, 16), 'hide')
            m.b((5, y0, 2), (11, y1, 16), 'hide')
        else:
            m.b((i, y0, 0), (16 - i, y1, 16), 'hide')
    m.b((5, 0, 2), (11, 6, 2.2), 'dim')
    m.b((4.4, 0, .2), (5.2, 6.4, 1.2), 'pale')
    m.b((10.8, 0, .2), (11.6, 6.4, 1.2), 'pale')
    m.b((4.4, 6, .2), (11.6, 6.8, 1.2), 'pale')
    for y in (8, 10, 12):
        m.b((8 - (7 - y / 2 + 1) * .5, y, 0), (8 + (7 - y / 2 + 1) * .5, y + .8, .5), 'pelt')
    for ang, x in ((-22.5, 6.6), (22.5, 8.4)):
        m.b((x, 12, 1), (x + 1, 17, 2), 'wood', rot=('z', ang, (8, 14, 1.5)))
        m.b((x, 12, 14), (x + 1, 17, 15), 'wood', rot=('z', ang, (8, 14, 14.5)))
    m.b((6, 14, 8), (10, 16, 9), 'pale')


def hearth_stones(m):
    for a in range(12):
        ang = a / 12 * 2 * math.pi
        cx, cz = 8 + 6 * math.cos(ang), 8 + 6 * math.sin(ang)
        h = 2.2 + (a * 7 % 3) * .6
        m.b((cx - 1.5, 0, cz - 1.5), (cx + 1.5, h, cz + 1.5), 'rough')


@piece('frost_hearth', 'Longhouse Hearth', (0.5, 0, 0.5, 15.5, 6, 15.5), kind='LIT', light=13, fx='EMBER', tool='pickaxe', ref='minecraft:block/campfire', style='frost',
       recipe=shaped('SLS/LCL/SSS', dict(S=W + 'cobblestone', L=W + 'stick', C=W + 'charcoal'), 1))
def frost_hearth(m):
    hearth_stones(m)
    m.b((4, 0, 4), (12, 1, 12), 'coal')
    m.b((4, 1, 7), (12, 3, 9), 'wood')
    m.b((7, 1, 4), (9, 3, 12), 'wood')
    m.b((5, 3, 7.4), (11, 4.6, 8.6), 'wood', rot=('y', 45, (8, 3, 8)))
    if m.lit:
        m.fire((4, 1.2, 8), (12, 10, 8), 'ns')
        m.fire((8, 1.2, 4), (8, 10, 12), 'ew')
        m.b((5, 1, 5), (11, 1.4, 11), 'cloth', emit=15, shade=False) if False else None


@piece('frost_stew_cauldron', 'Hanging Cauldron', (1, 0, 1, 15, 16, 15), kind='LIT', light=12, fx='EMBER', tool='pickaxe', ref='minecraft:block/cauldron', style='frost',
       recipe=shaped('I I/ICI/SSS', dict(I=W + 'iron_ingot', C=W + 'cauldron', S=W + 'stick') if False else dict(I=W + 'iron_ingot', C=W + 'cauldron', S=W + 'stick'), 1))
def cauldron(m):
    for ang, ax, o in ((22.5, 'x', (8, 16, 8.5)), (-22.5, 'x', (8, 16, 8.5)), (22.5, 'z', (8.5, 16, 8))):
        if ax == 'x':
            m.b((7.5, 0, 8), (8.5, 16.5, 9), 'wood', rot=('x', ang, o))
        else:
            m.b((8, 0, 7.5), (9, 16.5, 8.5), 'wood', rot=('z', ang, o))
    m.b((6.8, 15, 6.8), (9.8, 16, 9.8), 'metal')
    m.b((8, 9, 8), (9, 15, 9), 'chain')
    m.b((4.5, 4, 4.5), (11.5, 9.4, 11.5), 'metal')
    m.b((5.5, 3, 5.5), (10.5, 4, 10.5), 'metal')
    m.b((4, 8.6, 4), (12, 9.6, 12), 'trim')
    m.b((5, 9.2, 5), (11, 9.5, 11), 'cork', faces='u')
    for x in (3.4, 11.6):
        m.b((x, 7, 7.6), (x + 1, 9, 8.4), 'metal')
    m.b((4, 0, 4), (12, .6, 12), 'coal')
    m.b((5, .6, 7.4), (11, 2, 8.6), 'wood')
    m.b((7.4, .6, 5), (8.6, 2, 11), 'wood')
    if m.lit:
        m.fire((5, .6, 8), (11, 3.8, 8), 'ns')
        m.fire((8, .6, 5), (8, 3.8, 11), 'ew')


@piece('frost_totem_pole', 'Carved Totem Pole', (3, 0, 3, 13, 32, 13), kind='TALL', fx='NONE', ref='minecraft:block/barrel', style='frost',
       recipe=shaped('LCL/LDL/LLL', dict(L='noctis:rimewood_log', C=W + 'carved_pumpkin', D=W + 'red_dye'), 1))
def totem_pole(m):
    m.tex(totem='salon_totem', bark='rimewood_log')
    m.b((3, 0, 3), (13, 5, 13), 'bark')
    m.b((4, 5, 4), (12, 6, 12), 'pale')
    for i, (u, v) in enumerate(((0, 0), (0, 8), (8, 0))):
        y0 = 6 + 8 * i
        m.b((4, y0, 4), (12, y0 + 8, 12), dict(n='totem', s='bark', e='bark', w='bark', u='bark', d='bark'), uv=dict(n=[u, v, u + 8, v + 8]))
    m.b((.4, 22, 6), (4, 28, 10), 'cloth', rot=('z', 22.5, (4, 25, 8)))
    m.b((12, 22, 6), (15.6, 28, 10), 'cloth', rot=('z', -22.5, (12, 25, 8)))
    m.b((.2, 22.5, 7), (4, 23.5, 9), 'pale', rot=('z', 22.5, (4, 25, 8)))
    m.b((12, 22.5, 7), (15.8, 23.5, 9), 'pale', rot=('z', -22.5, (12, 25, 8)))
    m.b((5, 30, 5), (11, 31, 11), 'pale')
    m.b((7, 31, 7), (9, 32, 9), 'cloth')
    for x in (4.2, 11.4):
        m.b((x, 14, 3.2), (x + .4, 20, 4), 'pale')


def pelt_rack(m):
    ash = m.k == 'ashen'
    frame = 'pale' if ash else 'wood'
    hide = 'pelt'
    for x in (.5, 14.5):
        m.b((x, 0, 5.5), (x + 1.5, 16, 7), frame)
    m.b((.5, 14, 5.2), (15.5, 15.5, 7.3), frame)
    m.b((.5, 2.4, 5.2), (15.5, 3.8, 7.3), frame)
    m.b((2.6, 3.8, 5.9), (13.4, 14, 6.2), hide)
    for x, y in ((2, 4), (2, 13), (14, 4), (14, 13), (8, 14.6)):
        m.b((x - .3, y - .3, 5.6), (x + .7, y + .7, 6.6), 'pale')
    m.b((3, 2, 6.2), (7, 4, 6.5), hide)
    m.b((9, 11, 7.4), (14, 14, 7.8), hide)
    for x in (9.4, 11.4, 13):
        m.b((x, 9, 7.4), (x + .8, 11, 7.8), hide)
    m.b((12.4, 3.8, 7.4), (14.8, 6, 7.8), hide)


for _k, _nm in (('frost', 'Pelt Rack'), ('ashen', 'Bone Pelt Rack')):
    piece(f'{_k}_pelt_rack', f'{NAME[_k]} {_nm}', (.5, 0, 5.2, 15.5, 16, 7.8), style=_k, ref='minecraft:block/barrel',
          recipe=shaped('SSS/LBL/S S', dict(S=W + 'stick' if _k == 'frost' else W + 'bone', L=W + 'leather', B='noctis:beast_pelt' if False else W + 'rabbit_hide'), 1))(pelt_rack)


@piece('frost_fur_pallet', 'Fur Pallet', (0, 0, 0, 16, 7, 16), ref='minecraft:block/white_carpet', style='frost',
       recipe=shaped('FFF/LLL', dict(F=W + 'white_wool', L='noctis:rimewood_planks'), 1))
def fur_pallet(m):
    m.b((0, 0, 0), (16, 3, 2), 'wood')
    m.b((0, 0, 14), (16, 3, 16), 'wood')
    m.b((0, 0, 2), (2, 2, 14), 'wood')
    m.b((14, 0, 2), (16, 2, 14), 'wood')
    m.b((1.5, 1, 2), (14.5, 4, 14), 'pelt')
    m.b((1.5, 4, 5), (14.5, 4.8, 14), 'pelt')
    m.b((2, 4, 2.4), (14, 6.6, 5.6), 'pelt')
    m.b((1.8, 5.2, 4.8), (14.2, 6, 5.6), 'pale') if False else None
    m.b((5, 4.8, 6), (11, 5, 12), 'cloth')
    for x in (3.5, 12):
        m.b((x, 4.8, 5.2), (x + .6, 5.4, 13.6), 'pale') if False else None


@piece('frost_drying_rack', 'Smoking Rack', (0, 0, 6, 16, 16, 10), fx='INCENSE', ref='minecraft:block/barrel', style='frost',
       recipe=shaped('SSS/F M/S S', dict(S=W + 'stick', F=W + 'cod', M=W + 'beef'), 1))
def drying_rack(m):
    m.tex(meat='salon_meat')
    for x in (.5, 14.5):
        m.b((x, 0, 6.5), (x + 1.5, 16, 8), 'wood')
    m.b((0, 14, 6.5), (16, 15.5, 8.3), 'wood')
    m.b((.5, 8.5, 6.8), (15.5, 9.5, 7.8), 'wood')
    for x, h in ((2.5, 6.5), (6.5, 5), (10.5, 6)):
        m.b((x, 14 - h, 6.9), (x + 1.8, 14, 7.5), 'trim')
        m.b((x + .3, 14 - h - 1.6, 6.9), (x + 1.5, 14 - h, 7.5), 'trim', rot=None)
        m.b((x + .2, 14 - h + 2, 7.5), (x + .7, 14 - h + 2.6, 7.9), 'dim')
    for x, h in ((4.6, 4), (8.6, 3), (12.6, 4.4)):
        m.b((x, 8.5 - h, 7), (x + 2, 8.5, 7.8), 'meat')
        m.b((x + .4, 8.5 - h - 1, 7.1), (x + 1.6, 8.5 - h, 7.7), 'meat')
    m.b((1, 0, 5.4), (15, .8, 10.6), 'coal')


@piece('frost_rune_stone', 'Rune Stone', (3, 0, 3, 13, 16, 13), kind='LIT', light=8, fx='SOUL', tool='pickaxe', ref='minecraft:block/stone', style='frost',
       recipe=shaped('SSS/SDS/SSS', dict(S=W + 'stone', D=W + 'lapis_lazuli'), 1))
def rune_stone(m):
    m.tex(rune='salon_runeglow', runedim='salon_runedim')
    m.b((3, 0, 3), (13, 5, 13), 'rough')
    m.b((4, 5, 4), (12.5, 11, 12), 'rough')
    m.b((5, 11, 5), (11.5, 16, 11.5), 'rough')
    key = 'rune' if m.lit else 'runedim'
    emit = 12 if m.lit else 0
    m.b((3.5, 0.5, 2.8), (12.5, 4.6, 3), key, 'n', uv=dict(n=[0, 0, 16, 16]), emit=emit, shade=not m.lit)
    m.b((4.5, 5.5, 3.8), (11.5, 10.6, 4), key, 'n', uv=dict(n=[0, 8, 16, 16]), emit=emit, shade=not m.lit)
    m.b((5.5, 11.4, 4.8), (10.5, 15.6, 5), key, 'n', uv=dict(n=[0, 0, 16, 8]), emit=emit, shade=not m.lit)


# ------------------------------------------------------------------ Dawnwatch
@piece('dawn_armour_stand', 'Knight Armour Stand', (2.5, 0, 3, 13.5, 32, 13), kind='TALL', tool='pickaxe', ref='minecraft:block/barrel', style='dawn',
       recipe=shaped('IHI/PCP/PSP', dict(I=W + 'iron_ingot', H=W + 'iron_helmet', P='noctis:dawn_bricks', C=W + 'iron_chestplate', S=W + 'stick') if False else dict(I=W + 'iron_ingot', H=W + 'iron_helmet', P=W + 'white_wool', C=W + 'iron_chestplate', S=W + 'stick'), 1))
def armour_stand(m):
    m.b((3, 0, 3), (13, 2, 13), 'wood')
    m.b((4, 2, 4), (12, 3, 12), 'trim')
    m.b((7.2, 3, 7.2), (8.8, 10, 8.8), 'metal')
    m.b((5, 5.5, 5.6), (11, 11, 10.4), 'cloth')
    m.b((5, 5.5, 5.4), (11, 6.5, 10.6), 'gilt')
    m.b((5, 10, 5.4), (11, 22, 10.6), 'metal')
    m.b((6, 12, 5.2), (10, 14, 5.4), 'trim')
    m.b((7.4, 14, 5.2), (8.6, 20, 5.45), 'gilt')
    m.b((6, 17.4, 5.2), (10, 18.6, 5.45), 'gilt')
    m.b((5, 10, 5.4), (11, 11, 10.6), 'trim')
    for x, a in ((2, 1), (11, -1)):
        m.b((x, 19.5, 5.6), (x + 3, 22.4, 10.4), 'metal')
        m.b((x + (.3 if a > 0 else -.3 + 0), 19, 5.4), (x + 3 + (0), 19.6, 10.6), 'trim') if False else None
        m.b((x + (0 if a > 0 else 0) + (.5 if a > 0 else .5), 13.5, 6.4), (x + 2.5 + (.5 if a > 0 else .5), 19.5, 9.6), 'metal')
        m.b((x + .8, 11.5, 6.2), (x + 2.8, 13.6, 9.8), 'trim')
    m.b((5.5, 22, 5.5), (10.5, 28, 10.5), 'metal')
    m.b((6.2, 24.6, 5.3), (9.8, 25.6, 5.5), 'dim')
    m.b((5.4, 27.6, 5.4), (10.6, 28.4, 10.6), 'trim')
    m.b((7.4, 28, 6.2), (8.6, 32, 10), 'cloth')
    m.b((7.6, 22.5, 5.2), (8.4, 24.4, 5.5), 'trim')


@piece('dawn_rifle_rack', 'Rifle Rack', (0, 2, 12, 16, 15, 16), ref='minecraft:block/barrel', style='dawn',
       recipe=shaped('SSS/PPP/SSS', dict(S=W + 'stick', P='noctis:dawn_bricks' if False else W + 'iron_ingot'), 1) if False else shaped('S S/BBB/S S', dict(S=W + 'stick', B=W + 'iron_ingot'), 1))
def rifle_rack(m):
    m.b((0, 0, 14), (16, 16, 16), 'boards')
    for y, flip in ((2.5, False), (7.5, True), (12.2, False)):
        x0, x1 = (1, 15) if not flip else (1, 15)
        m.b((x0, y, 12.5), (x1, y + .9, 13.4), 'metal')
        sx = 9.5 if not flip else 1
        m.b((sx, y - 1.1, 12.1), (sx + 5.5, y + 1.6, 13.8), 'wood')
        m.b((7 if not flip else 7, y - .2, 12.2), (9.5 if not flip else 9.5, y + 1.3, 13.7), 'trim')
        m.b((2.6, y - .4, 12.8), (3.6, y + .2, 13.6), 'gilt')
        for x in (3, 12):
            m.b((x, y - 1.6, 13.3), (x + 1, y + .1, 15), 'wood')
    m.b((12, 5, 11.6), (14, 7.2, 12.6), 'pale')
    m.b((13.4, 4, 11.6), (13.8, 5, 12.4), 'dim') if False else None


@piece('dawn_gunsmith_bench', "Gunsmith's Bench", (0, 0, 0, 16, 16, 16), tool='axe', ref='minecraft:block/barrel', style='dawn',
       recipe=shaped('IIB/PPP/P P', dict(I=W + 'iron_ingot', B=W + 'gunpowder', P='minecraft:oak_planks'), 1))
def gunsmith_bench(m):
    m.legs(.5, 15.5, 1, 11.5, 9, 2)
    m.b((0, 9, 0), (16, 11, 12), 'wood')
    m.b((1, 5.5, 2), (15, 6.5, 11), 'boards')
    m.b((0, 11, 13), (16, 16, 16), 'boards')
    m.b((13, 11, 1.5), (15.4, 15, 4.5), 'metal')
    m.b((13.6, 11, 4.5), (14.8, 14, 6.5), 'trim')
    m.b((2, 11.4, 3.2), (12.5, 12.4, 4.4), 'metal')
    m.b((10, 12.4, 2.8), (13, 13.6, 4.8), 'wood')
    m.b((1.5, 11, 5.5), (6, 14, 10), 'wood')
    m.b((1.2, 12, 5.2), (6.3, 12.6, 10.3), 'metal')
    m.b((6.6, 11, 6.2), (10.6, 12.2, 9), 'trim')
    m.b((2, 11, 6.2), (3.2, 12, 7.4), 'dim') if False else None
    for x, dx in ((7.2, 0), (11.4, 0)):
        m.b((x, 11, 7.6), (x + 1.8, 12.6, 9.4), 'metal')
    m.b((2.2, 11, 12.2), (3, 15, 12.8), 'wood')
    m.b((1.4, 14.4, 12.1), (3.8, 15.4, 13.1), 'metal')
    m.b((5, 12, 12.6), (6, 15.2, 12.9), 'metal')
    m.b((6, 13.4, 12.6), (9, 14.6, 12.9), 'metal')
    for x in (9.6, 12):
        m.b((x, 11.6, 12.4), (x + .8, 15.4, 12.9), 'trim')
    m.b((13.2, 11.6, 12.2), (14.8, 14.6, 12.9), 'wood')


@piece('dawn_bunk_bed', 'Barracks Bunk', (0, 0, 0, 16, 24, 16), kind='TALL', ref='minecraft:block/barrel', style='dawn',
       recipe=shaped('PWP/P P/PWP', dict(P='minecraft:oak_planks', W=W + 'white_wool'), 1))
def bunk_bed(m):
    for x in (0, 14):
        for z in (0, 14):
            m.b((x, 0, z), (x + 2, 25, z + 2), 'wood')
    for y in (3, 15):
        m.b((0, y, 2), (2, y + 2, 14), 'wood')
        m.b((14, y, 2), (16, y + 2, 14), 'wood')
        m.b((2, y + 1, 2), (14, y + 2.4, 14), 'boards')
        m.b((2, y + 2.4, 2.4), (14, y + 5, 13.6), 'cloth')
        m.b((3, y + 5, 10), (13, y + 6.6, 13.4), 'paper')
        m.b((2, y + 5, 2.4), (14, y + 5.5, 9.6), 'cloth')
    m.b((0, 22, 14), (16, 25, 16), 'trim') if False else None
    for y in (6, 10, 14, 19):
        m.b((3.5, y, .2), (12.5, y + 1, 1.2), 'boards')
    m.b((3, 6, .2), (4.4, 20, 1.2), 'wood')
    m.b((11.6, 6, .2), (13, 20, 1.2), 'wood')


@piece('dawn_training_dummy', 'Training Dummy', (2, 0, 3, 14, 30, 13), kind='TALL', ref='minecraft:block/hay_block', style='dawn',
       recipe=shaped(' H /SIS/ S ', dict(H=W + 'hay_block', S=W + 'stick', I=W + 'iron_ingot'), 1))
def training_dummy(m):
    m.b((3, 0, 3), (13, 1.6, 13), 'wood')
    m.b((7.2, 1.6, 7.2), (8.8, 26, 8.8), 'wood')
    m.b((1.5, 17, 7.2), (14.5, 19, 8.8), 'wood')
    m.b((.5, 16.6, 6.8), (2.6, 19.4, 9.2), 'straw')
    m.b((13.4, 16.6, 6.8), (15.5, 19.4, 9.2), 'straw')
    m.b((5, 9, 5.6), (11, 22, 10.4), 'straw')
    m.b((4.8, 14.4, 5.4), (11.2, 16, 10.6), 'cloth')
    m.b((4.8, 8.6, 5.4), (11.2, 9.6, 10.6), 'cloth')
    m.b((5.4, 22, 5.6), (10.6, 28, 10.4), 'paper')
    m.b((6.4, 24.4, 5.4), (7.4, 25.4, 5.6), 'dim')
    m.b((8.6, 24.4, 5.4), (9.6, 25.4, 5.6), 'dim')
    m.b((6.4, 22.8, 5.4), (9.6, 23.4, 5.6), 'dim')
    m.b((5.2, 27.6, 5.4), (10.8, 28.4, 10.6), 'straw')
    m.b((2.6, 11, 4.6), (6.6, 17.6, 5.4), 'metal', rot=('z', 22.5, (4.6, 14, 5)))
    m.b((3.6, 12.2, 4.4), (5.6, 16.4, 4.7), 'gilt', rot=('z', 22.5, (4.6, 14, 5)))
    m.b((9.2, 10, 3.6), (10, 19, 6), 'metal', rot=('x', -22.5, (9.6, 14, 6)))
    m.b((8.6, 18.4, 5.2), (10.6, 19, 6), 'trim') if False else None


@piece('dawn_ammunition_crates', 'Ammunition Crates', (1, 0, 1, 15, 16, 15), ref='minecraft:block/barrel', style='dawn',
       recipe=shaped('PBP/GGG/PBP', dict(P='minecraft:oak_planks', B=W + 'gunpowder', G=W + 'iron_ingot'), 1) if False else shaped('PBP/PGP/PPP', dict(P='minecraft:oak_planks', B=W + 'gunpowder', G=W + 'iron_ingot'), 1))
def ammo_crates(m):
    m.b((1, 0, 1), (15, 7, 15), 'wood')
    m.b((.8, 1, .8), (15.2, 2, 15.2), 'metal')
    m.b((.8, 5, .8), (15.2, 6, 15.2), 'metal')
    m.b((3.5, 2.4, .6), (12.5, 4.8, 1), 'paper')
    m.b((4.2, 3.2, .5), (6, 3.8, .65), 'dim') if False else None
    for x in (4.4, 6.4, 8.4, 10.4):
        m.b((x, 3, .4), (x + .6, 4.2, .6), 'dim')
    m.b((2, 7, 2), (11, 12.4, 10), 'wood')
    m.b((1.8, 7.8, 1.8), (11.2, 8.8, 10.2), 'metal')
    m.b((1.8, 11.2, 1.8), (11.2, 12.2, 10.2), 'metal')
    m.b((9, 7, 8.5), (15, 13, 14.5), 'wood')
    m.b((8.6, 8, 8.1), (15.4, 8.8, 14.9), 'metal')
    m.b((8.6, 11.4, 8.1), (15.4, 12.2, 14.9), 'metal')
    m.b((11.6, 13, 11.6), (12.4, 15, 12.4), 'cloth')
    m.b((3, 0, 10), (6, 1.4, 13), 'metal')
    m.b((6.4, 0, 11), (9.4, 1.4, 14), 'metal')
    m.b((4.6, 1.4, 10.8), (7.6, 2.8, 13.8), 'metal')


@piece('dawn_bastion_cannon', 'Bastion Cannon', (1, 0, 1, 15, 10, 16), tool='pickaxe', ref='minecraft:block/anvil' if False else 'minecraft:block/cauldron', style='dawn',
       recipe=shaped('III/PCP/P P', dict(I=W + 'iron_block', P='minecraft:oak_planks', C=W + 'gunpowder') if False else dict(I=W + 'iron_ingot', P='minecraft:oak_planks', C=W + 'gunpowder'), 1))
def cannon(m):
    # barrel on two cheeks, muzzle to the north
    m.b((6, 4, 10.5), (10, 8, 14.5), 'metal')
    m.b((6.4, 4.4, 4), (9.6, 7.6, 10.5), 'metal')
    m.b((5.8, 3.8, 1), (10.2, 8.2, 4), 'metal')
    m.b((5.4, 3.6, 3.6), (10.6, 8.4, 4.8), 'trim')
    m.b((5.4, 3.6, 9.6), (10.6, 8.4, 10.8), 'trim')
    m.b((6.8, 8, 12.4), (9.2, 8.8, 13.6), 'metal')
    m.b((7.2, 4.6, .6), (8.8, 7.4, 1), 'dim', faces='n')
    m.b((4.2, 2, 3), (5.8, 5.4, 14.5), 'wood')
    m.b((10.2, 2, 3), (11.8, 5.4, 14.5), 'wood')
    m.b((6.2, 1, 11), (9.8, 2.8, 16), 'wood')
    m.b((4.2, 3.4, 6.4), (11.8, 4.4, 8), 'metal')
    for x in (1.4, 12.6):
        # spoked wheel as an octagon
        m.b((x, 1, 4.4), (x + 2, 8, 9.6), 'wood')
        m.b((x, 2, 3.6), (x + 2, 7, 10.4), 'wood')
        m.b((x - .1, 3.6, 5.8), (x + 2.1, 5.4, 8.2), 'metal')
    m.b((3.4, 4.4, 6.4), (4.4, 5.2, 7.6), 'metal')
    m.b((11.6, 4.4, 6.4), (12.6, 5.2, 7.6), 'metal')
    m.b((12.6, 0, 13), (14.4, 1.8, 14.8), 'metal')
    m.b((14, 0, 12.2), (15.8, 1.8, 14), 'metal')
    m.b((13.3, 1.8, 13), (15.1, 3.6, 14.8), 'metal')


# ------------------------------------------------------------------ Thorn Court
def fountain(m, water, blood=False):
    m.tex(water=water)
    st = 'stone'
    m.b((1, 0, 1), (15, 2, 15), st)
    m.b((0, 2, 0), (16, 6, 2), st)
    m.b((0, 2, 14), (16, 6, 16), st)
    m.b((0, 2, 2), (2, 6, 14), st)
    m.b((14, 2, 2), (16, 6, 14), st)
    m.b((-0, 6, 0), (16, 7, 16), 'trim') if False else None
    m.b((2, 2, 2), (14, 3, 14), st)
    m.b((2, 4.6, 2), (14, 4.6, 14), 'water', faces='u', uv=dict(u=[0, 0, 16, 16]))
    m.b((6, 3, 6), (10, 14, 10), st)
    m.b((5, 12, 5), (11, 13, 11), 'trim')
    m.b((3, 14, 3), (13, 16, 13), st)
    m.b((3, 16, 3), (13, 17.4, 4.4), st)
    m.b((3, 16, 11.6), (13, 17.4, 13), st)
    m.b((3, 16, 4.4), (4.4, 17.4, 11.6), st)
    m.b((11.6, 16, 4.4), (13, 17.4, 11.6), st)
    m.b((4.4, 16.8, 4.4), (11.6, 16.8, 11.6), 'water', faces='u', uv=dict(u=[0, 0, 16, 16]))
    m.b((7, 16, 7), (9, 24, 9), st)
    m.b((6, 20, 6), (10, 21, 10), 'trim')
    m.b((5, 24, 5), (11, 25.4, 11), st)
    m.b((5, 25.4, 5), (11, 26.4, 6), st)
    m.b((5, 25.4, 10), (11, 26.4, 11), st)
    m.b((5, 25.4, 6), (6, 26.4, 10), st)
    m.b((10, 25.4, 6), (11, 26.4, 10), st)
    m.b((6, 26, 6), (10, 26, 10), 'water', faces='u', uv=dict(u=[0, 0, 16, 16]))
    m.b((7.4, 24, 7.4), (8.6, 28.6, 8.6), 'water', uv={f: [0, 0, 16, 16] for f in 'nsew'}, faces='nsew') if False else None
    # jets falling from the top bowl to the middle bowl
    for dx, dz in ((0, 3.4), (0, -3.4), (3.4, 0), (-3.4, 0)):
        x, z = 8 + dx, 8 + dz
        m.b((x - .5, 17, z - .5), (x + .5, 25.4, z + .5), 'water', faces='nsew', uv={f: [6, 0, 10, 16] for f in 'nsew'})
    for dx, dz in ((0, 5.6), (0, -5.6), (5.6, 0), (-5.6, 0)):
        x, z = 8 + dx, 8 + dz
        m.b((x - .4, 5, z - .4), (x + .4, 16, z + .4), 'water', faces='nsew', uv={f: [6, 0, 10, 16] for f in 'nsew'})
    if blood:
        for x in (2.2, 12.6):
            m.b((x, 6, 6), (x + 1.2, 9, 10), 'vine')
        m.b((7, 26.4, 7), (9, 28.6, 9), 'bloom')
    else:
        m.b((6.8, 26.4, 6.8), (9.2, 29, 9.2), 'bloom')
        m.b((7.6, 25.4, 7.6), (8.4, 27, 8.4), 'vine')


piece('thorn_fountain', 'Rose Fountain', (0, 0, 0, 16, 29, 16), kind='TALL', fx='WATER', tool='pickaxe', ref='minecraft:block/cauldron', style='thorn',
      recipe=shaped('SSS/BWB/SSS', dict(S='noctis:rosestone_bricks', B='noctis:bloodrose_petal', W=W + 'water_bucket'), 1))(lambda m: fountain(m, 'salon_water'))
piece('thorn_blood_fountain', 'Blood Fountain', (0, 0, 0, 16, 29, 16), kind='TALL', fx='BLOOD', tool='pickaxe', ref='minecraft:block/cauldron', style='thorn',
      recipe=shaped('SSS/BVB/SSS', dict(S='noctis:rosestone_bricks', B='noctis:blood_vial', V=W + 'bucket'), 1))(lambda m: fountain(m, 'salon_bloodwater', True))


@piece('thorn_rose_trellis', 'Rose Trellis', (.5, 0, 5.5, 15.5, 32, 10.5), kind='TALL', ref='minecraft:block/oak_fence' if False else 'minecraft:block/barrel', style='thorn',
       recipe=shaped('SPS/S S/SBS', dict(S=W + 'stick', P='noctis:bloodrose_petal', B=W + 'bone_meal'), 1))
def rose_trellis(m):
    for x in (.5, 13.5):
        m.b((x, 0, 6.5), (x + 2, 26, 9.5), 'wood')
    m.b((.5, 26, 6.5), (15.5, 28, 9.5), 'wood')
    m.b((2.5, 28, 6.5), (13.5, 29.6, 9.5), 'wood')
    m.b((5, 29.6, 6.5), (11, 31, 9.5), 'wood')
    for y in range(4, 28, 5):
        m.b((2.5, y, 7.6), (13.5, y + .8, 8.4), 'wood')
    for x in (5.2, 8.6, 11):
        m.b((x, 1, 7.6), (x + .8, 28, 8.4), 'wood')
    for (x0, y0, z0, w, h) in ((.2, 4, 5.4, 5, 7), (10.4, 6, 5.6, 5.4, 8), (.4, 14, 5.2, 4.6, 8), (10.6, 17, 5.4, 5, 7.6), (.8, 22, 5.2, 5.4, 6),
                               (9.8, 24, 5.4, 5.6, 5.6), (4.6, 27, 5.8, 6.8, 4.6), (2.4, 8.6, 5.8, 3.4, 4.4)):
        m.b((x0, y0, z0), (x0 + w, y0 + h, z0 + 5), 'bloom')


@piece('thorn_rose_planter', 'Rose Planter', (1, 0, 1, 15, 13, 15), ref='minecraft:block/flower_pot' if False else 'minecraft:block/barrel', tool='pickaxe', style='thorn',
       recipe=shaped('S S/SDS/SSS', dict(S='noctis:rosestone_bricks', D=W + 'dirt' if False else 'noctis:rose_loam'), 1))
def rose_planter(m):
    m.b((1, 0, 1), (15, 6, 15), 'stone')
    m.b((.6, 5, .6), (15.4, 6.4, 15.4), 'trim')
    m.b((2, 6, 2), (14, 6.2, 14), 'dim', faces='u')
    for (x0, y0, z0, w, h, d) in ((2.4, 6, 2.4, 6.6, 6, 6.4), (7, 6, 5.4, 6.8, 7, 7), (3.4, 6, 8.6, 6.2, 5, 5.6)):
        m.b((x0, y0, z0), (x0 + w, y0 + h, z0 + d), 'bloom')


@piece('thorn_greenhouse_case', 'Greenhouse Case', (0, 0, 4, 16, 16, 16), light=8, fx='MOTE', ref='minecraft:block/glass', style='thorn',
       recipe=shaped('PGP/GVG/PPP', dict(P='noctis:thornwood_planks', G=W + 'glass_pane', V=W + 'fern'), 1))
def greenhouse_case(m):
    m.b((0, 0, 4), (16, 2, 16), 'wood')
    m.b((0, 14, 4), (16, 16, 16), 'wood')
    for x in (0, 14.5):
        m.b((x, 2, 4), (x + 1.5, 14, 16), 'wood')
    m.b((1.5, 2, 14.5), (14.5, 14, 16), 'boards')
    m.b((1.5, 7, 6), (14.5, 8, 15), 'wood')
    m.b((1.5, 2, 4.6), (14.5, 14, 4.9), 'glassy', faces='ns', uv=dict(n=[0, 0, 16, 16], s=[0, 0, 16, 16]))
    m.b((7.4, 2, 4), (8.6, 14, 5), 'wood')
    for (x0, y0, w, h, key) in ((2, 2, 5.2, 4.6, 'bloom'), (9, 2, 5, 4.2, 'vine'), (2.4, 8, 4.4, 5, 'vine'), (9.4, 8, 4.6, 5.4, 'bloom')):
        m.b((x0, y0, 6.4), (x0 + w, y0 + h, 12.6), key)
    m.g((6.6, 11, 9), (9.4, 13.6, 12)) if False else m.b((6.6, 11, 8.6), (9.4, 13.6, 11.4), 'glass', emit=15, shade=False)
    m.b((6.2, 10.4, 8.2), (9.8, 11, 11.8), 'trim')


# ------------------------------------------------------------------ Pale Dynasty
@piece('pale_ossuary_shelf', 'Ossuary Shelf', (0, 0, 6, 16, 16, 16), light=5, fx='SOUL', ref='minecraft:block/bone_block', style='pale',
       recipe=shaped('BBB/SCS/BBB', dict(B=W + 'bone_block', S=W + 'skeleton_skull', C=W + 'candle'), 1))
def ossuary_shelf(m):
    m.b((0, 0, 6), (1.5, 16, 16), 'pale')
    m.b((14.5, 0, 6), (16, 16, 16), 'pale')
    m.b((1.5, 0, 14), (14.5, 16, 16), 'dim')
    for y in (0, 5.5, 10.5, 15):
        m.b((1.5, y, 6), (14.5, y + 1, 15), 'pale')
    for row, y in enumerate((1, 6.5, 11.5)):
        for i, x in enumerate((2.4, 6, 9.6)):
            if (row + i) % 3 == 1:
                m.b((x, y, 9), (x + 3.2, y + 1.2, 13), 'pale', rot=('y', 22.5 * (i - 1), (x + 1.6, y, 11)))
                m.b((x + .2, y + 1.2, 9.4), (x + 3, y + 2.4, 12.6), 'pale', rot=('y', 22.5 * (i - 1), (x + 1.6, y, 11)))
                continue
            m.b((x, y, 8.4), (x + 3.2, y + 3.2, 12.6), 'pale')
            m.b((x + .6, y + .4, 8.2), (x + 1.4, y + 1.2, 8.4), 'dim')
            m.b((x + 1.8, y + .4, 8.2), (x + 2.6, y + 1.2, 8.4), 'dim')
            m.b((x + 1.2, y + 1.6, 8.2), (x + 2, y + 2.2, 8.4), 'dim') if False else None
            m.b((x + .6, y + 2.4, 8.3), (x + 2.6, y + 2.8, 8.4), 'dim')
    for x, y in ((13, 1), (13, 6.5)):
        m.b((x, y, 8), (x + 1.2, y + 2.4, 9.2), 'paper')
        m.b((x + .4, y + 2.4, 8.4), (x + .8, y + 3, 8.8), 'glass', emit=15, shade=False)


@piece('pale_lantern_string', 'Lantern String', (0, 8, 6, 16, 16, 10), kind='LIT', light=12, fx='SOUL', ref='minecraft:block/lantern', style='pale', tool='axe',
       recipe=shaped('SSS/LLL', dict(S=W + 'string', L=LANTERN['pale']), 2))
def lantern_string(m):
    m.b((0, 14.6, 7.6), (16, 15.4, 8.4), 'dim')
    for x0, drop in ((1.5, 5), (6.5, 6.4), (11.5, 5.4)):
        y1 = 14.6 - 1.4
        m.b((x0 + 1.2, y1, 7.7), (x0 + 1.8, 14.6, 8.3), 'chain')
        y0 = y1 - drop
        m.b((x0 + .2, y1 - .8, 6.6), (x0 + 2.8, y1, 9.4), 'trim')
        m.g((x0 + .5, y0 + 1, 7), (x0 + 2.5, y1 - .8, 9))
        m.b((x0 + .2, y0, 6.6), (x0 + 2.8, y0 + 1, 9.4), 'trim')
        m.b((x0 + 1.3, y0 - 1.4, 7.7), (x0 + 1.7, y0, 8.3), 'cloth')


@piece('pale_wall_mirror', 'Arched Wall Mirror', (2, 0, 13, 14, 32, 16), kind='TALL', ref='minecraft:block/glass', style='pale',
       recipe=shaped('SSS/SGS/SSS', dict(S='noctis:bonewood_planks', G=W + 'glass_pane'), 1))
def wall_mirror(m):
    m.b((2, 0, 12), (14, 3, 16), 'pale')
    m.b((3, 3, 13), (13, 4, 16), 'trim')
    m.b((2.6, 3, 13), (4, 26, 16), 'pale')
    m.b((12, 3, 13), (13.4, 26, 16), 'pale')
    m.b((2.6, 26, 13), (13.4, 27.6, 16), 'pale')
    m.b((4, 27.6, 13.4), (12, 29, 16), 'pale')
    m.b((6, 29, 13.8), (10, 30.4, 16), 'pale')
    m.b((7.2, 30.4, 14.2), (8.8, 32, 16), 'trim')
    m.b((4, 4, 15), (12, 26, 15.4), 'mirror', uv=dict(n=[0, 0, 16, 16]), faces='n')
    m.b((5, 26, 15), (11, 27.4, 15.4), 'mirror', uv=dict(n=[3, 0, 13, 6]), faces='n')
    m.b((6.4, 28, 14.6), (9.6, 29.2, 15.6), 'dim')
    for x in (3.2, 11.6):
        m.b((x, 12, 12.6), (x + 1.2, 14, 13.2), 'trim')


@piece('pale_reliquary_niche', 'Reliquary Niche', (0, 0, 9, 16, 16, 16), light=7, fx='SOUL', ref='minecraft:block/chiseled_stone_bricks' if False else 'minecraft:block/bone_block', style='pale',
       recipe=shaped('PPP/PUP/PCP', dict(P='noctis:ivorite_bricks', U=W + 'decorated_pot', C=W + 'candle'), 1))
def reliquary_niche(m):
    m.b((0, 0, 9), (3, 16, 16), 'pale')
    m.b((13, 0, 9), (16, 16, 16), 'pale')
    m.b((3, 12, 9), (13, 16, 16), 'pale')
    m.b((3, 0, 9), (13, 3, 16), 'pale')
    m.b((3, 3, 14), (13, 12, 16), 'dim')
    m.b((6, 3, 11.4), (10, 4, 13.6), 'trim')
    m.b((5.4, 4, 11), (10.6, 7, 14), 'pale')
    m.b((6.4, 7, 11.8), (9.6, 9, 13.2), 'pale')
    m.b((5.8, 9, 11.4), (10.2, 9.8, 13.6), 'trim')
    m.b((7.4, 9.8, 12.2), (8.6, 10.8, 12.8), 'gilt')
    m.b((6.8, 5, 10.8), (9.2, 6, 11), 'gilt')
    for x in (3.8, 11.2):
        m.b((x, 3, 11.8), (x + 1, 7.4, 12.8), 'paper')
        m.b((x + .25, 7.4, 12.1), (x + .75, 8.4, 12.5), 'glass', emit=15, shade=False)
    m.b((5.4, 14, 8.6), (10.6, 15.4, 9.2), 'trim')


@piece('pale_mortuary_slab', 'Mortuary Slab', (0, 0, 0, 16, 12, 16), tool='pickaxe', ref='minecraft:block/smooth_stone_slab' if False else 'minecraft:block/bone_block', style='pale',
       recipe=shaped('SSS/PBP/P P', dict(S='noctis:ivorite_bricks', P=W + 'iron_ingot', B=W + 'white_wool'), 1))
def mortuary_slab(m):
    for x in (1, 13):
        for z in (1, 11.5):
            m.b((x, 0, z), (x + 2, 8, z + 3), 'pale')
    m.b((1, 3, 1), (15, 4, 15), 'metal')
    m.b((0, 8, 0), (16, 10, 16), 'pale')
    m.b((.6, 10, .6), (15.4, 10.6, 15.4), 'stone', faces='ud') if False else None
    m.b((0, 10, 0), (16, 11, 1.2), 'pale')
    m.b((0, 10, 14.8), (16, 11, 16), 'pale')
    m.b((0, 10, 1.2), (1.2, 11, 14.8), 'pale')
    m.b((14.8, 10, 1.2), (16, 11, 14.8), 'pale')
    m.b((4, 10, 10.5), (10, 12, 14.4), 'paper')
    m.b((3.6, 10, 5), (10.4, 11.6, 10.6), 'paper')
    m.b((4, 10, 1.6), (9.8, 11, 5.2), 'paper')
    m.b((4.2, 11.6, 6), (10, 11.9, 9), 'paper')
    m.b((8.8, 10.4, 1.4), (9.6, 11.2, 2.2), 'dim')
    m.b((11.4, 10, 3), (13.6, 10.3, 5.6), 'cloth')
