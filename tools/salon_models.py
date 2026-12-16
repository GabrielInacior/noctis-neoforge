"""Models of the pieces every city has in its own style: library walls, tall bookcases, street lamps,
carpets, round rugs, market stalls and hanging signs. Each builder draws a model facing north (front
at z 0); tall pieces are drawn 32 pixels high and split by salon_kit.split_tall.
"""
import salon_kit as K
from salon_kit import ORDER, STY, M, piece, tohex, mixc

PLANKS = {k: STY[k]['planks'] for k in ORDER}
WOOL = dict(vesper='minecraft:red_wool', frost='minecraft:light_blue_wool', dawn='minecraft:white_wool', thorn='minecraft:magenta_wool',
            pale='minecraft:light_gray_wool', cinder='minecraft:orange_wool', ashen='minecraft:gray_wool', penitent='minecraft:yellow_wool')
TRIM = dict(vesper='minecraft:gold_nugget', frost='minecraft:string', dawn='minecraft:gold_nugget', thorn='noctis:bloodrose_petal',
            pale='noctis:silver_nugget', cinder='minecraft:copper_ingot', ashen='minecraft:bone_meal', penitent='minecraft:gold_nugget')
LANTERN = dict(vesper='noctis:vesper_lantern', frost='noctis:frost_lantern', dawn='noctis:dawn_lantern', thorn='noctis:lilin_lantern',
               pale='noctis:moonhowl_lantern', cinder='noctis:draugr_lantern', ashen='noctis:bloodmaw_lantern', penitent='noctis:gunwarden_lantern')
NAME = dict(vesper='Vesper', frost='Frostfang', dawn='Dawnwatch', thorn='Thorn Court', pale='Pale Dynasty', cinder='Cinder Pact', ashen='Ashen Pack', penitent='Penitent')
TOOL = dict(vesper='axe')


def shaped(pattern, key, n=1):
    return (pattern.split('/'), key, n)


def free(*ings, n=1):
    return (None, list(ings), n)


# ------------------------------------------------------------------ library walls
def lib_flourish(m):
    k = m.k
    if k == 'vesper':
        for i in range(5):
            m.b((3 + 2 * i, 13, .5), (4 + 2 * i, 14, 1.5), 'gilt')
        m.b((7, 14.6, 0), (9, 15.8, .6), 'gilt')
    elif k == 'frost':
        for x in (4, 7.5, 11):
            m.b((x, 14.4, 0), (x + 1.2, 15.6, .8), 'pale')
        for y in (4, 8, 12):
            m.b((.3, y, 0), (1.7, y + 1.2, .6), 'pale')
            m.b((14.3, y, 0), (15.7, y + 1.2, .6), 'pale')
    elif k == 'dawn':
        m.b((7.2, 14.2, 0), (8.8, 15.9, .6), 'gilt')
        m.b((6, 15, 0), (10, 16, .6), 'gilt')
        for x in (3, 5, 10, 12):
            m.b((x, 13, 1), (x + 1, 14, 1.8), 'trim')
    elif k == 'thorn':
        for x, h in ((2, 3), (5, 2), (9, 3), (12, 2)):
            m.b((x, 14 - h, .4), (x + 1.4, 14, 1.2), 'vine')
        m.b((7, 14.4, 0), (9, 15.6, .8), 'cloth')
    elif k == 'pale':
        m.b((6.5, 14.2, 0), (9.5, 15.9, 1.1), 'pale')
        for x in (7, 8.4):
            m.b((x, 14.8, 0), (x + .7, 15.5, .2), 'dim')
        m.b((7.5, 13.6, 0), (8.5, 14.2, .8), 'pale')
    elif k == 'cinder':
        for x in (3, 5, 7, 9, 11, 13):
            m.b((x, 14.5, 0), (x + 1, 15.5, .6), 'trim')
        for y in (3, 7, 11):
            m.b((.5, y, 0), (1.5, y + 1, .5), 'trim')
            m.b((14.5, y, 0), (15.5, y + 1, .5), 'trim')
    elif k == 'ashen':
        for x, w in ((2, 3), (6, 4), (11, 3)):
            m.b((x, 11.5, 1.2), (x + w, 14, 1.9), 'fur')
        m.b((7, 14.5, 0), (9, 15.5, .6), 'pale')
    elif k == 'penitent':
        for x in (2, 12):
            m.b((x, 14.2, 0), (x + 2, 15.8, 1.5), 'paper')
            m.b((x - .3, 14, .2), (x, 16, 1.3), 'trim')
            m.b((x + 2, 14, .2), (x + 2.3, 16, 1.3), 'trim')


def lib_wall(m):
    m.b((0, 0, 2), (16, 16, 16), dict(n='books', s='boards', e='boards', w='boards', u='boards', d='boards'))
    for x in (0, 14):
        m.b((x, 2, .5), (x + 2, 14, 2), 'wood')
        m.b((x, 0, 0), (x + 2, 2, 2), 'boards')
        m.b((x, 14, 0), (x + 2, 16, 2), 'trim')
    m.b((2, 14, 0), (14, 16, 2), 'wood')
    m.b((2, 0, 0), (14, 2, 2), 'boards')
    lib_flourish(m)


for _k in ORDER:
    piece(f'{_k}_library_wall', f'{NAME[_k]} Library Wall', (0, 0, 0, 16, 16, 16), style=_k, ref='minecraft:block/bookshelf',
          recipe=shaped('PPP/BBB/PPP', dict(P=PLANKS[_k], B='minecraft:book'), 2))(lib_wall)


# ------------------------------------------------------------------ tall bookcases
def bookcase(m):
    k = m.k
    m.b((0, 0, 5), (16, 3, 16), 'boards')
    m.b((0, 3, 5), (2, 28, 16), 'wood')
    m.b((14, 3, 5), (16, 28, 16), 'wood')
    m.b((2, 3, 14), (14, 28, 16), 'boards')
    for i in range(5):
        y = 3 + 6 * i
        m.b((2, y, 6), (14, y + 1, 15), 'wood')
        if i < 4:
            row = (2, 2, 14, 7) if i % 2 == 0 else (2, 8, 14, 13)
            flip = i % 3 == 1
            m.b((2.5, y + 1, 7), (13.5, y + 6, 14), dict(n='books', s='boards', e='boards', w='boards', u='wood', d='wood'),
                uv=dict(n=[row[0] + (12 if flip else 0), row[1], row[2] + (-12 if flip else 0) if False else row[2], row[3]]))
    # crown, one per style
    m.b((0, 28, 4), (16, 30, 16), 'trim')
    m.b((1, 30, 5), (15, 32, 16), 'wood')
    if k == 'vesper':
        m.b((6, 30, 4), (10, 32, 5), 'gilt')
        m.b((7, 31.5, 4), (9, 32, 5), 'gilt')
        for x in (2, 12):
            m.b((x, 28.2, 3), (x + 2, 29.2, 4), 'gilt')
    elif k == 'frost':
        for x in (3, 7, 11):
            m.b((x, 30, 4), (x + 2, 31.5, 5), 'pale')
    elif k == 'dawn':
        m.b((7, 30, 4), (9, 32, 5), 'gilt')
        m.b((5.5, 31, 4), (10.5, 32, 5), 'gilt')
    elif k == 'thorn':
        for x in (2, 5, 9, 12):
            m.b((x, 29, 3.5), (x + 1.4, 32, 4.6), 'vine')
        m.b((7, 30, 4), (9, 32, 5), 'cloth')
    elif k == 'pale':
        m.b((6, 30, 4), (10, 32, 5), 'pale')
        for x in (7, 8.5):
            m.b((x, 30.8, 3.8), (x + .8, 31.5, 4.1), 'dim')
    elif k == 'cinder':
        for x in (2, 5, 8, 11, 14):
            m.b((x - .5, 30.5, 4), (x + .5, 31.5, 4.6), 'trim')
    elif k == 'ashen':
        m.b((2, 26, 4), (7, 30, 5), 'fur')
        m.b((9, 27, 4), (14, 30, 5), 'fur')
    elif k == 'penitent':
        for x in (3, 11):
            m.b((x, 30, 4), (x + 2, 32, 5), 'paper')
        m.b((6, 30.5, 4), (10, 31.5, 4.6), 'trim')


for _k in ORDER:
    piece(f'{_k}_bookcase', f'{NAME[_k]} Bookcase', (0, 0, 5, 16, 32, 16), kind='TALL', style=_k, ref='minecraft:block/bookshelf',
          recipe=shaped('PBP/PBP/PPP', dict(P=PLANKS[_k], B='minecraft:book'), 1))(bookcase)


# ------------------------------------------------------------------ street lamps: eight silhouettes
def lamp_vesper(m):
    m.b((5, 0, 5), (11, 2, 11), 'stone')
    m.b((6, 2, 6), (10, 4, 10), 'metal')
    m.b((6.5, 4, 6.5), (9.5, 5, 9.5), 'trim')
    m.b((7, 5, 7), (9, 22, 9), 'metal')
    for y in (9, 15):
        m.b((6.5, y, 6.5), (9.5, y + 1, 9.5), 'trim')
    m.b((3.5, 19, 7.5), (12.5, 20, 8.5), 'metal')
    for x in (3, 12):
        m.b((x, 18.6, 7.2), (x + 1, 20.4, 8.8), 'trim')
    for s, x in ((1, 9), (-1, 4)):
        m.b((x, 12, 7.5), (x + 3, 13, 8.5), 'metal')
        m.b((x + (2 if s > 0 else 0), 13, 7.5), (x + (3 if s > 0 else 1), 15, 8.5), 'metal')
    m.b((5.5, 22, 5.5), (10.5, 23.5, 10.5), 'trim')
    m.g((6, 23.5, 6), (10, 29, 10))
    for x in (5.5, 9.5):
        for z in (5.5, 9.5):
            m.b((x, 23.5, z), (x + 1, 29, z + 1), 'metal')
    m.b((5, 29, 5), (11, 30, 11), 'metal')
    m.b((6, 30, 6), (10, 31, 10), 'metal')
    m.b((7.3, 31, 7.3), (8.7, 32, 8.7), 'trim')


def lamp_frost(m):
    m.b((5.5, 0, 5.5), (10.5, 2, 10.5), 'stone')
    m.b((6.5, 2, 6.5), (9.5, 25, 9.5), 'wood')
    for y in (4, 13):
        m.b((6, y, 6), (10, y + 2.5, 10), 'fur')
    m.b((3, 25, 7), (13, 27, 9), 'wood')
    for x, a in ((6.5, -22.5), (8.5, 22.5)):
        m.b((x, 27, 7.5), (x + 1, 31.5, 8.5), 'pale', rot=('z', a, (x + .5, 27, 8)))
    for x in (3.5, 11.5):
        m.b((x, 20, 7.6), (x + 1, 25, 8.4), 'chain')
        m.b((x - 1, 19, 6.5), (x + 2, 20, 9.5), 'trim')
        m.g((x - .5, 13.5, 7), (x + 1.5, 19, 9))
        m.b((x - 1, 12.5, 6.5), (x + 2, 13.5, 9.5), 'trim')
        m.b((x - .6, 13, 6.4), (x - .1, 19, 6.9), 'trim') if False else None


def lamp_dawn(m):
    m.b((5, 0, 5), (11, 3, 11), 'stone')
    m.b((6, 3, 6), (10, 5, 10), 'stone')
    m.b((7, 5, 7), (9, 27, 9), 'metal')
    for y in (8, 14, 20):
        m.b((6.5, y, 6.5), (9.5, y + 1, 9.5), 'trim')
    m.b((9, 25, 7.5), (14, 26.5, 8.5), 'metal')
    m.b((9.5, 21, 7.5), (12, 22.2, 8.5), 'metal', rot=('z', -45, (9.5, 25, 8)))
    m.b((11, 22, 7.6), (12, 25, 8.4), 'chain')
    m.b((10, 21, 6), (14, 22, 10), 'gilt')
    m.g((10.5, 15.5, 6.5), (13.5, 21, 9.5))
    m.b((10, 14.5, 6), (14, 15.5, 10), 'gilt')
    for x in (10, 13):
        for z in (6, 9):
            m.b((x, 15.5, z), (x + 1, 21, z + 1), 'metal')
    m.b((7.5, 27, 7.5), (8.5, 31, 8.5), 'gilt')
    m.b((6, 29, 7.5), (10, 30, 8.5), 'gilt')


def lamp_thorn(m):
    m.b((5, 0, 5), (11, 2, 11), 'stone')
    for i, (y0, y1, dx) in enumerate(((2, 8, 0), (8, 14, .6), (14, 20, 0), (20, 24, -.5))):
        m.b((7 + dx, y0, 7), (9 + dx, y1, 9), 'metal')
    for y, a, side in ((4, 45, 0), (7, -45, 1), (11, 45, 1), (15, -45, 0), (18, 45, 0), (22, -45, 1)):
        x = 9 if side else 6
        m.b((x, y, 7.5), (x + 2, y + 1, 8.5), 'metal', rot=('z', a, (x + 1, y, 8)))
    m.b((5.5, 24, 5.5), (10.5, 25, 10.5), 'trim')
    m.g((6.2, 25, 6.2), (9.8, 29.5, 9.8))
    for a, (f, t) in (('z', ((4.8, 24.5, 7.4), (6.2, 30, 8.6))), ('z', ((9.8, 24.5, 7.4), (11.2, 30, 8.6)))):
        ang = -22.5 if f[0] < 6 else 22.5
        m.b(f, t, 'cloth', rot=('z', ang, (f[0] + .7, 24.5, 8)))
    for ang, (f, t) in ((22.5, ((7.4, 24.5, 4.8), (8.6, 30, 6.2))), (-22.5, ((7.4, 24.5, 9.8), (8.6, 30, 11.2)))):
        m.b(f, t, 'cloth', rot=('x', ang, (8, 24.5, f[2] + .7)))
    m.b((7, 29.5, 7), (9, 32, 9), 'cloth')


def lamp_pale(m):
    m.b((5, 0, 5), (11, 3, 11), 'pale')
    m.b((6, 3, 6), (10, 4, 10), 'trim')
    m.b((6.5, 4, 6.5), (9.5, 22, 9.5), 'pale')
    for x in (6.2, 9.1):
        m.b((x, 5, 6.2), (x + .7, 21, 6.6), 'stone')
    m.b((5.5, 22, 5.5), (10.5, 24, 10.5), 'pale')
    m.b((5, 24, 5), (11, 25, 11), 'trim')
    for ang, x in ((-22.5, 5.8), (22.5, 9.2)):
        m.b((x, 25, 7.5), (x + 1, 30.5, 8.5), 'trim', rot=('z', ang, (x + .5, 25, 8)))
    m.g((6.5, 26, 6.5), (9.5, 29.5, 9.5))
    m.b((7.2, 29.5, 7.2), (8.8, 31, 8.8), 'trim')


def lamp_cinder(m):
    m.b((4, 0, 4), (12, 2, 12), 'metal')
    for x in (4.5, 10.5):
        for z in (4.5, 10.5):
            m.b((x, 2, z), (x + 1, 3, z + 1), 'trim')
    m.b((6, 2, 6), (10, 22, 10), 'metal')
    for y in (6, 12, 18):
        m.b((5.5, y, 5.5), (10.5, y + 1.2, 10.5), 'metal')
        for x in (6.5, 8.5):
            m.b((x, y + .2, 5.2), (x + 1, y + .9, 5.5), 'trim')
    m.b((10, 3, 7), (11.5, 19, 9), 'trim')
    m.b((10.5, 8, 6.5), (12, 11, 9.5), 'metal')
    m.b((10, 19, 7), (11.5, 21, 9), 'trim')
    m.b((5, 22, 5), (11, 23, 11), 'metal')
    m.g((6, 23, 6), (10, 28, 10))
    for x in (5, 10):
        for z in (5, 10):
            m.b((x, 23, z), (x + 1, 28, z + 1), 'metal')
    m.b((4, 28, 4), (12, 29.2, 12), 'trim')
    m.b((5.5, 29.2, 5.5), (10.5, 30.6, 10.5), 'trim')
    m.b((7, 30.6, 7), (9, 32, 9), 'trim')


def lamp_ashen(m):
    m.b((6, 0, 6), (10, 2, 10), 'pale')
    m.b((7.2, 2, 7.2), (8.8, 20, 8.8), 'pale')
    for y in (5, 10, 15):
        m.b((6.4, y, 6.4), (9.6, y + 2, 9.6), 'pale')
        m.b((6, y + .5, 7.4), (10, y + 1.5, 8.6), 'pale')
    for ang, x in ((22.5, 3.5), (-22.5, 11.5)):
        m.b((x, 15, 7.6), (x + 1, 21, 8.4), 'pale', rot=('z', ang, (x + .5, 15, 8)))
    m.b((4.5, 21, 4.5), (11.5, 27.5, 11.5), 'pale')
    m.b((5.5, 20, 5.5), (10.5, 21, 10.5), 'pale')
    m.b((5.5, 27.5, 5.5), (10.5, 28.5, 10.5), 'pale')
    m.g((5.4, 23.4, 4.3), (7.4, 25.6, 4.5), 'n')
    m.g((8.6, 23.4, 4.3), (10.6, 25.6, 4.5), 'n')
    m.b((7.4, 21.4, 4.3), (8.6, 23.2, 4.7), 'dim')
    for x in (5.8, 7.2, 8.6):
        m.b((x, 20.2, 5.4), (x + 1, 21, 5.8), 'metal')
    m.g((5.6, 21.5, 5.6), (10.4, 27, 10.4), 'nsew') if False else None
    for x, a in ((4.5, -22.5), (10.5, 22.5)):
        m.b((x, 27.5, 6), (x + 1, 31, 7), 'pale', rot=('z', a, (x + .5, 27.5, 6.5)))


def lamp_penitent(m):
    m.b((6, 0, 6), (10, 2, 10), 'wood')
    m.b((7, 2, 7), (9, 26, 9), 'wood')
    m.b((2, 22, 7), (14, 24, 9), 'wood')
    for x, a in ((3.5, 45), (11.5, -45)):
        m.b((x, 18.5, 7.5), (x + 1, 23, 8.5), 'wood', rot=('z', -a, (x + .5, 23, 8)))
    for x in (3, 12):
        m.b((x - .2, 19.2, 7.6), (x + .8, 22, 8.4), 'chain')
        m.b((x - 1, 18.2, 6.5), (x + 2, 19.2, 9.5), 'trim')
        m.g((x - .5, 12.5, 7), (x + 1.5, 18.2, 9))
        m.b((x - 1, 11.6, 6.5), (x + 2, 12.6, 9.5), 'trim')
    m.b((7.1, 12, 7.6), (8.9, 22, 8.4), 'cloth') if False else None
    m.b((6.5, 14, 6.9), (9.5, 22, 7.1), 'cloth')
    m.b((6.5, 12, 6.9), (8, 14, 7.1), 'cloth')
    m.b((8, 13, 6.9), (9.5, 14, 7.1), 'cloth')
    m.b((7.4, 26, 7.5), (8.6, 31, 8.5), 'trim')
    m.b((6, 28, 7.5), (10, 29, 8.5), 'trim')


LAMPS = dict(vesper=lamp_vesper, frost=lamp_frost, dawn=lamp_dawn, thorn=lamp_thorn, pale=lamp_pale, cinder=lamp_cinder, ashen=lamp_ashen, penitent=lamp_penitent)
LAMP_NAME = dict(vesper='Gas Lamp Post', frost='Horn Lantern Post', dawn='Bracket Lamp Post', thorn='Rose Lamp Post', pale='Ghostlight Pillar',
                 cinder='Rail Lamp', ashen='Bone Lamp Post', penitent='Saffron Lantern Post')
LAMP_BOX = dict(vesper=(5, 0, 5, 11, 32, 11), frost=(3, 0, 5.5, 13, 32, 10.5), dawn=(5, 0, 5, 14, 32, 11), thorn=(4.8, 0, 4.8, 11.2, 32, 11.2),
                pale=(5, 0, 5, 11, 32, 11), cinder=(4, 0, 4, 12, 32, 12), ashen=(4.5, 0, 4.5, 11.5, 32, 11.5), penitent=(2, 0, 6, 14, 32, 10))
LAMP_FX = dict(vesper='NONE', frost='SOUL', dawn='NONE', thorn='ROSE', pale='SOUL', cinder='EMBER', ashen='SOUL', penitent='INCENSE')
for _k in ORDER:
    piece(f'{_k}_street_lamp', f'{NAME[_k]} {LAMP_NAME[_k]}', tuple(int(v) if v == int(v) else v for v in LAMP_BOX[_k]), kind='TALL_LIT', light=15, fx=LAMP_FX[_k],
          style=_k, tool='pickaxe', ref='minecraft:block/lantern',
          recipe=shaped('L/I/I', dict(L=LANTERN[_k], I=STY[_k]['ingot']), 2))(LAMPS[_k])


# ------------------------------------------------------------------ carpets and round rugs
def carpet(m):
    m.b((0, 0, 0), (16, 1, 16), dict(u='carpet', d='carpet', n='carpet', s='carpet', e='carpet', w='carpet'))


def rug_part(part):
    def build(m):
        m.tex(rug=f'salon_{m.k}_rug_{part}')
        m.b((0, .1, 0), (16, .1, 16), dict(u='rug', d='rug'), uv=dict(u=[0, 0, 16, 16], d=[0, 16, 16, 0]), faces='ud')
    return build


for _k in ORDER:
    wool = WOOL[_k]
    t = TRIM[_k]
    piece(f'{_k}_carpet', f'{NAME[_k]} {K.CARPET_KIND[_k].title()} Carpet', (0, 0, 0, 16, 1, 16), style=_k, flat=f'salon_{_k}_carpet', ref='minecraft:block/white_carpet',
          recipe=shaped('WWW/AAA', dict(W=wool, A=t), 6))(carpet)
    for part, title, rec in (('center', 'Round Rug Centre', free(wool, wool, wool)), ('edge', 'Round Rug Edge', free(wool, wool, t, n=4)),
                             ('corner', 'Round Rug Corner', free(wool, t, t, n=4))):
        piece(f'{_k}_rug_{part}', f'{NAME[_k]} {title}', (0, 0, 0, 16, 1, 16), style=_k, flat=f'salon_{_k}_rug_{part}', ref='minecraft:block/white_carpet', recipe=rec)(rug_part(part))


# ------------------------------------------------------------------ market stalls
def stall_frame(m, dark='wood'):
    for x in (0, 14.5):
        for z in (1, 13.5):
            m.b((x, 0, z), (x + 1.5, 15, z + 1.5), 'wood')
    m.b((.5, 0, 3), (15.5, 8, 10), 'boards')
    m.b((0, 8, 2), (16, 9.5, 11), 'wood')
    m.b((1, 9.5, 12.5), (15, 11, 15), 'boards')
    # slanted awning with scalloped valance
    m.b((0, 15, 1), (16, 16, 16), dict(u='awning', n='awning', s='awning', e='awning', w='awning', d='awning'))
    m.b((0, 13, 0), (16, 14.5, 1.2), 'awning')
    for i in range(4):
        m.b((i * 4, 11.8, 0), (i * 4 + 4, 13, 1.2), 'awning', uv=dict(n=[i * 4, 11, i * 4 + 4, 13]))
        m.b((i * 4 + 1, 11, 0), (i * 4 + 3, 11.8, 1.2), 'awning')
    m.b((0, 14.5, 0), (16, 15, 1.2), 'trim')


def stall_wares(m):
    k = m.k
    if k == 'vesper':
        for i, x in enumerate((2.5, 5.5, 8.5)):
            m.b((x, 9.5, 5), (x + 2, 11 + i % 2, 7), 'vials', faces='nsew', uv=dict(n=[i * 4, 0, i * 4 + 4, 16], s=[i * 4, 0, i * 4 + 4, 16], e=[i * 4, 0, i * 4 + 4, 16], w=[i * 4, 0, i * 4 + 4, 16]))
            m.b((x + .5, 11 + i % 2, 5.5), (x + 1.5, 12 + i % 2, 6.5), 'trim')
        m.b((11, 9.5, 4), (14, 11.5, 8), 'cloth')
        m.b((11.5, 11.5, 4.5), (13.5, 12, 7.5), 'cloth')
    elif k == 'frost':
        m.b((2, 9.5, 4), (9, 10.5, 9), 'fur')
        m.b((3, 10.5, 5), (8, 11.5, 8), 'fur')
        for x in (10.5, 12.5):
            m.b((x, 9.5, 4), (x + 1.4, 10.8, 9), 'pale')
        for x in (3, 6, 9, 12):
            m.b((x, 5, 3.4), (x + 1, 8, 3.8), 'pale', rot=None)
    elif k == 'dawn':
        m.b((2, 9.5, 4), (7, 11, 8), 'wood')
        for i in range(4):
            m.b((2.5 + i * 1.1, 11, 5), (3.1 + i * 1.1, 14, 6), 'metal')
        m.b((9, 9.5, 5), (14, 10.5, 7), 'metal')
        m.b((9.6, 10.5, 5.4), (13.4, 11.5, 6.6), 'gilt')
        m.b((10, 9.5, 8), (13, 11, 11), 'wood')
    elif k == 'thorn':
        for x in (2, 8):
            m.b((x, 9.5, 4), (x + 5, 12, 9), 'wood')
            m.b((x + .5, 12, 4.5), (x + 4.5, 14, 8.5), 'bloom')
    elif k == 'pale':
        for x in (2.5, 6, 9.5):
            m.b((x, 9.5, 4.5), (x + 2.6, 12, 7.1), 'pale')
            m.b((x + .5, 10, 4.3), (x + 1, 10.6, 4.5), 'dim')
            m.b((x + 1.7, 10, 4.3), (x + 2.2, 10.6, 4.5), 'dim')
        m.b((12.5, 9.5, 4), (14.5, 14, 6), 'vials', uv=dict(n=[0, 0, 4, 16], s=[0, 0, 4, 16], e=[0, 0, 4, 16], w=[0, 0, 4, 16]))
    elif k == 'cinder':
        for i, y in enumerate((9.5, 10.5, 11.5)):
            m.b((2 + i * .6, y, 4.5), (8 + i * .6, y + 1, 8), 'ingot', uv=dict(n=[0, 0, 16, 8], u=[0, 0, 16, 8], s=[0, 0, 16, 8]))
        m.b((10, 9.5, 4), (14, 11.5, 8), 'coal')
        m.b((9.5, 9.5, 9), (14.5, 10.4, 10.5), 'metal')
    elif k == 'ashen':
        m.b((2, 9.5, 4), (9, 10.5, 9), 'pelt')
        m.b((3, 10.5, 5), (8, 11.5, 8), 'pelt')
        for x in (10, 12.5):
            m.b((x, 9.5, 5), (x + 2, 12, 7), 'pale')
        for x in (3, 7, 11):
            m.b((x, 5, 2.6), (x + 2, 9, 3), 'pelt')
    elif k == 'penitent':
        for x in (2, 6):
            m.b((x, 9.5, 4.5), (x + 3, 11.5, 8), 'wood')
            m.b((x + .5, 11.5, 5), (x + 2.5, 12.5, 7.5), 'paper')
        for x in (10.5, 12.5):
            m.b((x, 9.5, 5), (x + 1.2, 12.5, 6.2), 'paper')
            m.b((x + .5, 12.5, 5.4), (x + .7, 13.2, 5.8), 'trim')


def stall(m):
    m.tex(ingot='salon_ingot', coal='salon_coal', vials='salon_vials', vine='salon_vine', bloom='salon_bloom', pelt='salon_pelt')
    stall_frame(m)
    stall_wares(m)


for _k in ORDER:
    piece(f'{_k}_market_stall', f'{NAME[_k]} Market Stall', (0, 0, 0, 16, 16, 16), style=_k, ref='minecraft:block/barrel',
          recipe=shaped('WWW/PPP/S S', dict(W=WOOL[_k], P=PLANKS[_k], S='minecraft:stick'), 1))(stall)


# ------------------------------------------------------------------ hanging signs
def hanging_sign(m):
    m.b((7.2, 13, 2), (8.8, 14.5, 16), 'metal')
    m.b((7.4, 11, 2.6), (8.6, 13, 3.4), 'chain') if False else None
    for z in (3, 13):
        m.b((7.6, 11, z), (8.4, 13, z + .8), 'chain')
    m.b((7, 3, 2), (9, 11, 14), dict(n='boards', s='boards', e='sign', w='sign', u='boards', d='boards'), uv=dict(e=[16, 0, 0, 16], w=[0, 0, 16, 16]))
    m.b((6.6, 2.6, 1.6), (9.4, 3, 14.4), 'trim')
    m.b((6.6, 11, 1.6), (9.4, 11.4, 14.4), 'trim')
    m.b((6.9, 3, 14), (9.1, 11, 14.4), 'trim')
    m.b((6.9, 3, 1.6), (9.1, 11, 2), 'trim')
    m.b((6.8, 13, 15), (9.2, 15, 16), 'metal')


for _k in ORDER:
    piece(f'{_k}_hanging_sign', f'{NAME[_k]} Hanging Sign', (6.6, 2.6, 1.6, 9.4, 15, 16), style=_k, tool='pickaxe', ref='minecraft:block/lantern',
          recipe=shaped('I  /PPP/PPP', dict(I=STY[_k]['ingot'], P=PLANKS[_k]), 2))(hanging_sign)
