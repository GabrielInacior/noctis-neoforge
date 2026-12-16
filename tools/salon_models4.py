"""Cinder forges, Ashen pack halls, Penitent scriptoria and the street furniture every city shares."""
import math

import salon_kit as K
from salon_kit import ORDER, STY, M, piece, gen, tile, hsh, ramp_of, put, rgb, mixc, vnoise
from salon_models import PLANKS, NAME, shaped, free, WOOL, TRIM, LANTERN
from PIL import Image

W = 'minecraft:'


@gen('salon_ember')
def ember_tex():
    R = ['#1a0a06', '#3a120a', '#6a1c0c', '#a8340e', '#e0661a', '#ffb040']

    def f(x, y):
        n = vnoise(x, y, 5, 2.2)
        return R[min(5, 1 + int(n * 5))]
    return tile(f)


@gen('salon_tomb')
def tomb_tex():
    R = ['#2c2c32', '#44444c', '#5c5c66', '#767680', '#92929c']

    def f(x, y):
        n = vnoise(x, y, 11, 2.6)
        v = 1 + int(n * 3.4)
        if hsh(x, y, 4) > .985:
            v = 0
        return R[min(4, v)]
    return tile(f)


@gen('salon_moss')
def moss_tex():
    R = ['#1c3418', '#2a4a1e', '#3c6428', '#549034']

    def f(x, y):
        return R[min(3, int(vnoise(x, y, 17, 2.2) * 4))]
    return tile(f)


@gen('salon_plank_rough')
def rough_tex():
    def f(x, y):
        c = ['#3a2a1c', '#4e3a26', '#664c32', '#7a5c3c'][min(3, int(vnoise(x * 3, y, 23, 2) * 4))]
        return c if y % 5 else '#241810'
    return tile(f)


# ------------------------------------------------------------------ Cinder Pact
@piece('cinder_anvil_stand', 'Anvil Block', (2, 0, 1, 14, 16, 15), tool='pickaxe', ref='minecraft:block/anvil', style='cinder',
       recipe=shaped('III/ I /BBB', dict(I=W + 'iron_ingot', B='noctis:cinderslate'), 1))
def anvil_stand(m):
    m.b((3, 0, 3), (13, 6, 13), 'bark')
    m.b((2.6, 5.4, 2.6), (13.4, 6.6, 13.4), 'trim')
    m.b((4, 6.6, 5), (12, 9, 11), 'metal')
    m.b((5.4, 9, 5.4), (10.6, 11, 10.6), 'metal')
    m.b((2, 11, 4.4), (14, 14, 11.6), 'metal')
    m.b((.4, 12.2, 6), (2.4, 14, 10), 'metal')
    m.b((13.4, 12.4, 6.4), (15.6, 14, 9.6), 'metal', rot=('z', 0, (14, 13, 8)))
    m.b((2, 13.8, 4.4), (14, 14.2, 11.6), 'trim')
    m.b((10, 14.2, 7), (11.2, 14.8, 8.6), 'gilt')
    m.b((4, 14.2, 5.8), (5.6, 15.6, 6.4), 'metal')


@piece('cinder_forge_hearth', 'Cinderforge Hearth', (0, 0, 1, 16, 16, 16), kind='LIT', light=15, fx='FORGE', tool='pickaxe', ref='minecraft:block/furnace', style='cinder',
       recipe=shaped('SSS/SFS/SIS', dict(S='noctis:cinderslate', F=W + 'blast_furnace', I=W + 'iron_ingot'), 1))
def forge_hearth(m):
    m.b((0, 0, 1), (16, 4, 16), 'stone')
    m.b((0, 4, 5), (16, 8, 16), 'stone')
    m.b((1, 4, 2), (15, 5, 5.2), 'metal')
    m.b((2, 5, 2), (14, 6, 8), 'coal')
    m.b((0, 8, 6), (16, 9, 16), 'trim')
    m.b((3, 9, 9), (13, 16, 16), 'stone')
    m.b((0, 9, 12), (3, 16, 16), 'stone')
    m.b((13, 9, 12), (16, 16, 16), 'stone')
    m.b((5, 10, 8), (11, 14, 9), 'metal')
    m.b((5.4, 10.4, 7.4), (10.6, 13.6, 8), 'dim')
    for x in (1, 14):
        m.b((x, 0, 1), (x + 1, 8, 2), 'metal')
        m.b((x, 4.6, 1.4), (x + 1, 5.6, 5.4), 'trim')
    if m.lit:
        m.b((2, 5.4, 2.4), (14, 6.2, 7.6), 'lava', emit=15, shade=False, faces='u')
        m.fire((3, 5.6, 5), (13, 11, 5), 'ns')
        m.fire((4, 5.6, 2.6), (12, 9, 2.6), 'ns', emit=15)
        m.b((6, 10.4, 7.4), (10, 13, 7.5), 'lava', emit=15, shade=False, faces='n')
    m.b((.5, 7, 3), (2.4, 7.8, 5), 'metal')


@piece('cinder_ingot_rack', 'Ingot Rack', (0, 0, 8, 16, 16, 16), tool='pickaxe', ref='minecraft:block/iron_block', style='cinder',
       recipe=shaped('MMM/III/MMM', dict(M=W + 'iron_ingot', I='noctis:cinderslate'), 1) if False else shaped('MMM/III/PPP', dict(M=W + 'iron_ingot', I='noctis:cinderwood_planks', P='noctis:cinderwood_planks'), 1))
def ingot_rack(m):
    m.b((0, 0, 14.4), (16, 16, 16), 'boards')
    for x in (0, 14.6):
        m.b((x, 0, 8), (x + 1.4, 16, 16), 'wood')
    for y in (0, 5.4, 10.8):
        m.b((1.4, y, 8), (14.6, y + 1, 15), 'wood')
    for row, y in enumerate((1, 6.4, 11.8)):
        n = (5, 4, 3)[row]
        for i in range(n):
            x = 2 + i * 2.5
            m.b((x, y, 9), (x + 2.2, y + 1.4, 14), 'ingot')
            if row < 2:
                m.b((x + .3, y + 1.4, 9.4), (x + 1.9, y + 2.4, 13.6), 'ingot')
    m.b((10, 11.8, 9.4), (13.4, 14.4, 13.4), 'rough') if False else None
    m.b((1.4, 15, 8), (14.6, 16, 15), 'wood')


@piece('cinder_bellows', 'Great Bellows', (1, 0, 1, 15, 14, 15), ref='minecraft:block/furnace_side' if False else 'minecraft:block/barrel', style='cinder',
       recipe=shaped('LLL/PIP/PPP', dict(L=W + 'leather', P='noctis:cinderwood_planks', I=W + 'iron_ingot'), 1))
def bellows(m):
    m.b((2, 0, 2), (14, 3, 14), 'wood')
    m.b((2, 3, 2), (14, 4, 4), 'wood')
    m.b((2, 3, 12), (14, 4, 14), 'wood')
    for i, (z0, z1) in enumerate(((4, 6), (6, 8), (8, 10), (10, 12))):
        pass
    m.b((3, 4, 4), (13, 5.4, 12), 'pelt')
    m.b((3.6, 5.4, 4.6), (12.4, 7, 11.4), 'cloth')
    m.b((4.2, 7, 5.2), (11.8, 8.8, 10.8), 'pelt')
    m.b((4.8, 8.8, 5.8), (11.2, 10, 10.2), 'cloth')
    m.b((3, 10, 3), (13, 12, 13), 'wood', rot=('x', 6, (8, 10, 3)))
    m.b((7, 12, 7), (9, 14, 9), 'metal')
    m.b((6.4, 13, 6.4), (9.6, 14, 9.6), 'trim')
    m.b((7.2, 11, 12.4), (8.8, 11.8, 12.6), 'metal') if False else None
    m.b((6.8, 2.4, .4), (9.2, 4.2, 4), 'metal')
    m.b((6.2, 2, 0), (9.8, 4.6, 1.4), 'trim')
    m.b((13, 3, 6.6), (15, 11, 8.2), 'wood', rot=('z', 0, (14, 3, 7)))


@piece('cinder_coal_bin', 'Coal Bin', (1, 0, 1, 15, 12, 15), ref='minecraft:block/coal_block', style='cinder',
       recipe=shaped('P P/PCP/PPP', dict(P='noctis:cinderwood_planks', C=W + 'coal'), 1))
def coal_bin(m):
    m.b((1, 0, 1), (15, 2, 15), 'wood')
    m.b((1, 2, 1), (3, 10, 15), 'wood')
    m.b((13, 2, 1), (15, 10, 15), 'wood')
    m.b((3, 2, 1), (13, 10, 3), 'wood')
    m.b((3, 2, 13), (13, 6, 15), 'wood')
    m.b((.6, 5, .6), (15.4, 6, 15.4), 'metal')
    m.b((3, 2, 3), (13, 8, 13), 'coal')
    m.b((4, 8, 4), (12, 9.2, 12), 'coal')
    m.b((5.4, 9.2, 5.4), (9, 10.2, 9), 'coal')
    m.b((9.6, 9.2, 7.6), (11.6, 10.4, 10.2), 'coal')
    m.b((10, 2, 3), (14, 9, 4), 'metal', rot=('z', 0, (12, 5, 3.5))) if False else None
    m.b((7, 8, 3.8), (8, 12.6, 4.8), 'wood', rot=('x', 22.5, (7.5, 8, 4)))
    m.b((5.4, 12, 2.6), (9.6, 13, 6), 'metal', rot=('x', 22.5, (7.5, 8, 4)))


@piece('cinder_crucible', 'Smelting Crucible', (2, 0, 2, 14, 16, 14), kind='LIT', light=14, fx='FORGE', tool='pickaxe', ref='minecraft:block/cauldron', style='cinder',
       recipe=shaped('I I/ILI/SSS', dict(I=W + 'iron_ingot', L=W + 'lava_bucket', S='noctis:cinderslate'), 1))
def crucible(m):
    for x in (2.4, 11.6):
        for z in (2.4, 11.6):
            m.b((x, 0, z), (x + 2, 6, z + 2), 'metal')
    m.b((2, 6, 2), (14, 7, 14), 'stone')
    m.b((3.4, 7, 3.4), (12.6, 10, 12.6), 'metal')
    m.b((3, 10, 3), (13, 13, 13), 'metal')
    m.b((2.6, 12.6, 2.6), (13.4, 13.8, 13.4), 'trim')
    if m.lit:
        m.b((3.6, 13.4, 3.6), (12.4, 13.8, 12.4), 'lava', emit=15, shade=False, faces='u')
        m.b((4, 13.8, 4), (12, 13.9, 12), 'lava', emit=15, shade=False, faces='u')
    else:
        m.b((3.6, 13.4, 3.6), (12.4, 13.8, 12.4), 'coal', faces='u')
    m.b((.4, 10, 6.8), (3, 11.4, 9.2), 'metal')
    m.b((.2, 9, 6.4), (1.4, 12.4, 9.6), 'wood')
    m.b((13, 11, 6.8), (15.6, 12.4, 9.2), 'metal')
    m.b((6.4, 7, 2.2), (9.6, 9, 3.4), 'metal')
    m.b((7, 5, .6), (9, 7.6, 3), 'metal')
    m.b((3, 13.8, 5.4), (4.4, 15.4, 6.8), 'trim')
    m.b((11.6, 13.8, 9.4), (13, 16, 10.8), 'trim')


@piece('cinder_tool_wall', 'Smith Tool Wall', (0, 0, 13, 16, 16, 16), tool='pickaxe', ref='minecraft:block/barrel', style='cinder',
       recipe=shaped('SSS/ITH/SSS', dict(S='noctis:cinderwood_planks', I=W + 'iron_ingot', T=W + 'iron_pickaxe', H=W + 'iron_axe'), 1))
def tool_wall(m):
    m.b((0, 0, 14.6), (16, 16, 16), 'boards')
    m.b((0, 8, 14), (16, 9, 15), 'wood')
    m.b((0, 14.8, 14), (16, 15.8, 15), 'wood')
    # tongs
    for dx in (0, .8):
        m.b((2 + dx, 8.4, 13.6), (2.6 + dx, 14.6, 14), 'metal', rot=('z', 6 if dx else -6, (2.6, 14, 14)))
    m.b((1.6, 6, 13.6), (3.4, 8.6, 14), 'metal')
    # hammer
    m.b((6.6, 3, 13.4), (7.6, 13, 14.2), 'wood')
    m.b((5, 11.4, 13), (9.4, 13.8, 14.4), 'metal')
    m.b((9.4, 11.8, 13.4), (10.4, 13.4, 14), 'metal')
    # pincers + chisel
    m.b((11.4, 4, 13.6), (12.2, 13, 14.1), 'metal')
    m.b((11.1, 12.6, 13.4), (12.5, 14, 14.3), 'wood')
    m.b((13.2, 5, 13.6), (13.8, 13, 14.1), 'metal')
    m.b((12.8, 12.4, 13.4), (14.2, 13.6, 14.3), 'wood')
    m.b((3, 2, 13.6), (4, 6.6, 14.2), 'metal')
    m.b((2.6, 6.4, 13.4), (4.4, 7.4, 14.4), 'trim')
    m.b((9.4, 2, 13.4), (11, 3.6, 14.4), 'pale') if False else None


@piece('cinder_rail_lamp_stand', 'Furnace Brazier', (2, 0, 2, 14, 16, 14), kind='LIT', light=15, fx='FORGE', tool='pickaxe', ref='minecraft:block/campfire_fire' if False else 'minecraft:block/lantern', style='cinder',
       recipe=shaped(' C /IBI/ I ', dict(C=W + 'coal', I=W + 'iron_ingot', B=W + 'campfire'), 1))
def brazier(m):
    m.b((6.8, 0, 6.8), (9.2, 8, 9.2), 'metal')
    m.b((3, 0, 6.8), (13, 1.4, 9.2), 'metal')
    m.b((6.8, 0, 3), (9.2, 1.4, 13), 'metal')
    m.b((3, 8, 3), (13, 9.4, 13), 'trim')
    for x, z in ((2.4, 2.4), (12.4, 2.4), (2.4, 12.4), (12.4, 12.4)):
        m.b((x, 9.4, z), (x + 1.2, 12.4, z + 1.2), 'metal')
    m.b((2.4, 9.4, 2.4), (13.6, 10.4, 3.6), 'metal')
    m.b((2.4, 9.4, 12.4), (13.6, 10.4, 13.6), 'metal')
    m.b((3.6, 9.4, 3.6), (12.4, 11, 12.4), 'coal')
    if m.lit:
        m.fire((3.6, 10, 8), (12.4, 17, 8), 'ns')
        m.fire((8, 10, 3.6), (8, 17, 12.4), 'ew')
        m.b((4.2, 10.8, 4.2), (11.8, 11.2, 11.8), 'lava', emit=15, shade=False, faces='u')


# ------------------------------------------------------------------ Ashen Pack
@piece('ashen_trophy_wall', 'Hunt Trophy Wall', (0, 0, 12, 16, 16, 16), ref='minecraft:block/barrel', style='ashen',
       recipe=shaped('PSP/SKS/PSP', dict(P=W + 'bone', S=W + 'leather', K=W + 'skeleton_skull'), 1) if False else shaped('BBB/PSP/BBB', dict(B=W + 'bone', P='noctis:frostpine_planks', S=W + 'skeleton_skull'), 1))
def trophy_wall(m):
    m.b((0, 0, 14.4), (16, 16, 16), 'boards')
    m.b((1, 1, 13.6), (15, 2.2, 14.6), 'wood')
    m.b((1, 13.8, 13.6), (15, 15, 14.6), 'wood')
    m.b((1, 1, 13.6), (2.2, 15, 14.6), 'wood')
    m.b((13.8, 1, 13.6), (15, 15, 14.6), 'wood')
    m.b((3, 3, 13.4), (13, 12, 14.6), 'pelt')
    m.b((6, 5, 12.6), (10, 10, 13.6), 'pale')
    m.b((6.4, 4, 12.4), (9.6, 5.4, 13.4), 'pale')
    m.b((6.6, 7.4, 12.4), (7.6, 8.6, 12.7), 'dim')
    m.b((8.4, 7.4, 12.4), (9.4, 8.6, 12.7), 'dim')
    for sgn in (-1, 1):
        cx = 8 + sgn * 3
        m.b((cx - .7, 9, 12.8), (cx + .7, 11, 13.8), 'pale', rot=('z', 22.5 * -sgn, (8 + sgn * 2, 9.4, 13)))
        m.b((cx + sgn * 1.2 - .6, 11, 12.9), (cx + sgn * 1.2 + .6, 13.4, 13.7), 'pale', rot=('z', 22.5 * -sgn, (8 + sgn * 2, 9.4, 13)))
        m.b((cx + sgn * 1.9 - .5, 13, 13), (cx + sgn * 1.9 + .5, 14.6, 13.6), 'pale', rot=('z', 22.5 * -sgn, (8 + sgn * 2, 9.4, 13)))


@piece('ashen_bone_table', 'Bone Feast Table', (0, 0, 1, 16, 14, 15), ref='minecraft:block/barrel', style='ashen',
       recipe=shaped('PPP/B B/B B', dict(P='noctis:frostpine_planks', B=W + 'bone'), 1))
def bone_table(m):
    for x in (1, 13):
        for z in (2, 11):
            m.b((x, 0, z), (x + 2, 11, z + 2), 'wood')
            m.b((x - .6, 3, z - .6), (x + 2.6, 4, z + 2.6), 'pale')
    m.b((0, 11, 1), (16, 13, 15), 'boards')
    m.b((0, 13, 1), (16, 14, 2), 'pale')
    m.b((0, 13, 14), (16, 14, 15), 'pale')
    m.b((1, 11, 3), (15, 12, 4), 'pale') if False else None
    m.b((3, 13, 6), (8, 14.4, 11), 'rough')
    m.b((4, 14.4, 7), (7, 15.6, 10), 'meat') if False else None
    m.b((9, 13, 4), (11, 14.2, 7), 'pale', rot=('y', 22.5, (10, 13, 5.5)))
    m.b((11.4, 13, 8), (14.6, 13.8, 10), 'pale', rot=('y', -22.5, (13, 13, 9)))
    m.b((12.8, 13, 7.4), (14.4, 14.6, 9), 'pale')
    m.b((4.4, 14, 3), (6.4, 15, 4.6), 'pale') if False else None
    m.b((9.6, 13, 10.4), (11.6, 14, 12.4), 'rough')
    m.b((10, 14, 10.8), (11.2, 14.4, 12), 'cloth')


@piece('ashen_smoke_rack', 'Smoke Rack', (1, 0, 1, 15, 16, 15), light=5, fx='INCENSE', ref='minecraft:block/campfire', style='ashen',
       recipe=shaped('SSS/BCB/SSS', dict(S=W + 'stick', B=W + 'bone', C=W + 'campfire'), 1) if False else shaped('S S/SCS/BBB', dict(S=W + 'stick', B='noctis:frostpine_planks', C=W + 'campfire'), 1))
def smoke_rack(m):
    m.tex(meat='salon_meat')
    for x in (1.5, 13):
        for z in (1.5, 13):
            m.b((x, 0, z), (x + 1.5, 15, z + 1.5), 'wood')
    m.b((1, 14, 1.4), (15, 15.4, 2.8), 'wood')
    m.b((1, 14, 13.2), (15, 15.4, 14.6), 'wood')
    m.b((1, 9, 1.4), (15, 10, 2.8), 'wood')
    m.b((1, 9, 13.2), (15, 10, 14.6), 'wood')
    for z in (3, 6, 9, 12):
        m.b((1.5, 14.4, z), (14.5, 15.2, z + 1), 'wood')
    for x, h in ((3, 5), (6.5, 4), (10, 6)):
        m.b((x, 14.4 - h, 5.5), (x + 2, 14.4, 7.5), 'meat')
        m.b((x + .3, 14.4 - h - 1, 5.8), (x + 1.7, 14.4 - h, 7.2), 'meat')
    for x in (4.6, 8.6, 12):
        m.b((x, 7.4, 8.4), (x + 1.4, 11.2, 9.4), 'pelt')
        m.b((x + .2, 11.2, 8.6), (x + 1.2, 14.4, 9.2), 'meat')
    m.b((4, 0, 4), (12, 1.6, 12), 'coal')
    m.b((5.4, 1.6, 7), (10.6, 3, 9), 'wood')
    m.b((6, 3, 6.4), (10, 4, 9.4), 'pale')


@piece('ashen_fur_bedroll', 'Fur Bedroll', (1, 0, 1, 15, 4, 15), ref='minecraft:block/white_carpet', style='ashen',
       recipe=shaped('LLL/PPP', dict(L=W + 'leather', P=W + 'white_wool'), 1))
def bedroll(m):
    m.b((1, 0, 1), (15, 1, 15), 'pelt')
    m.b((1.4, 1, 3.2), (14.6, 3, 15), 'pelt')
    m.b((1.6, 3, 3.8), (14.4, 3.6, 14.6), 'pelt')
    m.b((2.4, 1, 1.4), (13.6, 3.4, 4), 'pelt')
    m.b((2.6, 3.4, 1.8), (13.4, 3.8, 3.8), 'paper') if False else None
    for x in (3, 7, 11):
        m.b((x, 3.6, 4.4), (x + 2, 3.8, 14), 'cloth')
    m.b((.4, 1, 5), (1.4, 2.4, 14), 'cloth')
    m.b((14.6, 1, 5), (15.6, 2.4, 14), 'cloth')


# ------------------------------------------------------------------ Penitent Order
@piece('penitent_scriptorium_desk', 'Scriptorium Desk', (0, 0, 2, 16, 16, 15), ref='minecraft:block/lectern' if False else 'minecraft:block/barrel', style='penitent',
       recipe=shaped('BQB/PPP/P P', dict(B=W + 'book', Q=W + 'feather', P='noctis:dunecypress_planks'), 1))
def scriptorium_desk(m):
    rot = ('x', 12, (8, 12, 3))
    m.b((0, 0, 3), (2, 12, 14), 'wood')
    m.b((14, 0, 3), (16, 12, 14), 'wood')
    m.b((2, 3, 12), (14, 11, 14), 'boards')
    m.b((2, 3, 3), (14, 4, 12), 'wood')
    m.b((0, 11, 2), (16, 13, 15), 'wood', rot=rot)
    m.b((0, 13, 14), (16, 15, 15.4), 'trim')
    m.b((1.5, 13, 5), (8, 13.4, 12), 'paper', rot=rot)
    m.b((2.6, 13.4, 6), (7, 13.6, 6.6), 'dim', rot=rot)
    m.b((2.6, 13.4, 7.4), (7.4, 13.6, 8), 'dim', rot=rot)
    m.b((2.6, 13.4, 8.8), (6, 13.6, 9.4), 'dim', rot=rot)
    m.b((9, 13, 4), (14.6, 14.4, 10), 'books', rot=rot, faces='nsewu', uv=dict(u=[0, 0, 8, 8]))
    m.b((12, 14.2, 10.6), (13, 17.6, 11.6), 'paper', rot=rot)
    m.b((12.2, 17.6, 10.8), (12.8, 18.2, 11.4), 'cloth')
    m.b((10, 14.4, 11.6), (11.4, 16, 13), 'trim', rot=rot)
    m.b((10.4, 15.6, 11.8), (11, 16.6, 12.4), 'glass', emit=15, shade=False)


@piece('penitent_chained_lectern', 'Chained Lectern', (1.5, 0, 2.4, 14.5, 14, 13), ref='minecraft:block/lectern' if False else 'minecraft:block/barrel', tool='pickaxe', style='penitent',
       recipe=shaped('CCC/BBB/ P ', dict(C=W + 'iron_chain', B=W + 'book', P='noctis:dunecypress_planks'), 1))
def chained_lectern(m):
    rot = ('x', 22.5, (8, 10.5, 8))
    m.b((4, 0, 4), (12, 2, 12), 'metal')
    m.b((6.4, 2, 6.4), (9.6, 10, 9.6), 'metal')
    m.b((5.4, 5, 5.4), (10.6, 6.4, 10.6), 'trim')
    m.b((1.5, 10, 3), (14.5, 11.5, 13), 'wood', rot=rot)
    m.b((1.5, 10, 2.4), (14.5, 12.6, 3.4), 'metal', rot=rot)
    m.b((2.5, 11.5, 4), (13.5, 11.8, 11.5), 'books', rot=rot, faces='u', uv=dict(u=[0, 0, 8, 8]))
    for x in (3, 12.6):
        m.b((x, 11.7, 4), (x + .4, 12.2, 11.5), 'chain', rot=rot)
    m.b((7.4, 11.6, 11), (8.6, 12.4, 14.2), 'chain', rot=rot)
    for z in (4, 6, 8, 10):
        m.b((1, 11.4, z), (2, 11.9, z + 1), 'chain', rot=rot)
    m.b((12.2, 10.2, 10), (14.2, 11.4, 12), 'trim')


@piece('penitent_saffron_censer', 'Hanging Censer', (4, 3, 4, 12, 16, 12), kind='LIT', light=11, fx='INCENSE', tool='pickaxe', ref='minecraft:block/lantern', style='penitent',
       recipe=shaped(' C /IBI/ I ', dict(C=W + 'iron_chain', I=W + 'iron_ingot', B=W + 'blaze_powder'), 1) if False else shaped(' C /GBG/ G ', dict(C=W + 'iron_chain', G=W + 'gold_ingot', B=W + 'blaze_powder'), 1))
def censer(m):
    m.b((7.6, 11, 7.6), (8.4, 16, 8.4), 'chain')
    m.b((6.4, 10, 6.4), (9.6, 11.2, 9.6), 'gilt')
    m.b((4.4, 9, 4.4), (11.6, 10, 11.6), 'gilt')
    m.b((3.6, 4, 3.6), (12.4, 9, 12.4), 'gilt')
    m.b((4.6, 3, 4.6), (11.4, 4, 11.4), 'gilt')
    m.b((6, 3.2, 6), (10, 3.6, 10), 'gilt')
    for x in (5, 8, 10.8):
        m.b((x, 5, 3.2), (x + 1.2, 8, 3.8), 'dim')
        m.b((x, 5, 12.2), (x + 1.2, 8, 12.8), 'dim')
        m.b((3.2, 5, x), (3.8, 8, x + 1.2), 'dim')
        m.b((12.2, 5, x), (12.8, 8, x + 1.2), 'dim')
    if m.lit:
        for x in (5, 8, 10.8):
            m.b((x, 5, 3.2), (x + 1.2, 8, 3.5), 'glass', emit=14, shade=False)
            m.b((x, 5, 12.5), (x + 1.2, 8, 12.8), 'glass', emit=14, shade=False)
            m.b((3.2, 5, x), (3.5, 8, x + 1.2), 'glass', emit=14, shade=False)
            m.b((12.5, 5, x), (12.8, 8, x + 1.2), 'glass', emit=14, shade=False)
        m.b((5, 5, 5), (11, 8, 11), 'glass', emit=15, shade=False)
    for x, z in ((3.6, 3.6), (11.6, 3.6), (3.6, 11.6), (11.6, 11.6)):
        m.b((x, 3.4, z), (x + .8, 4.6, z + .8), 'gilt')
    m.b((7.2, 9.6, 7.2), (8.8, 11, 8.8), 'gilt')


@piece('penitent_confessional', 'Confessional', (1, 0, 3, 15, 32, 15), kind='TALL', ref='minecraft:block/barrel', style='penitent',
       recipe=shaped('PPP/PGP/PDP', dict(P='noctis:dunecypress_planks', G=W + 'iron_bars', D=W + 'oak_door'), 1))
def confessional(m):
    m.b((1, 0, 3), (15, 3, 15), 'trim')
    m.b((1, 3, 3), (3, 28, 15), 'wood')
    m.b((13, 3, 3), (15, 28, 15), 'wood')
    m.b((3, 3, 13), (13, 28, 15), 'boards')
    m.b((3, 20, 3.4), (13, 21.6, 14), 'wood')
    m.b((3, 3, 3), (6.4, 20, 4.6), 'wood')
    m.b((9.6, 3, 3), (13, 20, 4.6), 'wood')
    m.b((6.4, 3, 3.6), (9.6, 20, 4.2), 'dim') if False else None
    m.b((2, 20, 2.6), (14, 22, 4.6), 'wood')
    m.b((3, 22, 4), (13, 28, 4.6), 'boards')
    m.b((4.6, 23, 3.4), (11.4, 27, 4), 'dim')
    for x in (5.4, 7.2, 9, 10.8):
        m.b((x, 23, 3.2), (x + .5, 27, 3.8), 'metal')
    m.b((.4, 28, 2.4), (15.6, 30, 15.4), 'trim')
    m.b((1.4, 30, 3.4), (14.6, 31, 14.4), 'wood')
    m.b((6, 31, 6), (10, 32, 12), 'gilt')
    m.b((6.6, 14, 2.6), (7.6, 15.6, 3.6), 'gilt')
    m.b((3.6, 4, 4.6), (12.4, 6, 12.4), 'cloth')


@piece('penitent_candle_rack', 'Votive Candle Rack', (1, 0, 3, 15, 16, 13), kind='LIT', light=13, fx='FLAME', ref='minecraft:block/white_carpet', style='penitent',
       recipe=shaped('CCC/IPI/PPP', dict(C=W + 'candle', I=W + 'iron_ingot', P='noctis:dunecypress_planks'), 1))
def candle_rack(m):
    m.b((1, 0, 3), (15, 3, 13), 'wood')
    m.b((6.8, 3, 7), (9.2, 8, 9), 'metal')
    for lvl, (w, d, y, n) in enumerate(((13, 9, 8, 6), (9, 6, 11.5, 4))):
        m.b((8 - w / 2, y, 8 - d / 2), (8 + w / 2, y + 1, 8 + d / 2), 'metal')
        m.b((8 - w / 2, y + 1, 8 - d / 2), (8 + w / 2, y + 1.6, 8 - d / 2 + .6), 'metal')
        m.b((8 - w / 2, y + 1, 8 + d / 2 - .6), (8 + w / 2, y + 1.6, 8 + d / 2), 'metal')
        for i in range(n):
            x = 8 - w / 2 + 1.4 + i * ((w - 2.8) / max(1, n - 1))
            for z in (8 - d / 4 - .5, 8 + d / 4 - .5):
                h = 2.4 + hsh(int(x), int(z), 5) * 1.6
                m.b((x - .6, y + 1, z), (x + .6, y + 1 + h, z + 1), 'paper')
                if m.lit:
                    m.b((x - .2, y + 1 + h, z + .3), (x + .2, y + 2.4 + h, z + .7), 'fire', emit=15, shade=False, faces='nsew')
    m.b((7.2, 14, 7.2), (8.8, 15, 8.8), 'gilt')
    m.b((7.4, 12.5, 7.4), (8.6, 14, 8.6), 'metal')


@piece('penitent_kneeler', 'Prayer Kneeler', (2, 0, 3, 14, 18, 13), seat=1, ref='minecraft:block/oak_stairs' if False else 'minecraft:block/barrel', style='penitent',
       recipe=shaped('P  /PWW/PPP', dict(P='noctis:dunecypress_planks', W=W + 'red_wool'), 1))
def kneeler(m):
    m.b((2, 0, 3), (4, 8, 13), 'wood')
    m.b((12, 0, 3), (14, 8, 13), 'wood')
    m.b((2, 6, 10), (14, 8, 12), 'boards') if False else None
    m.b((2, 8, 3), (14, 10, 13), 'wood')
    m.b((3, 10, 4), (13, 12, 12), 'cloth')
    m.b((2, 0, 11), (14, 3, 13), 'boards') if False else None
    m.b((2, 8, 11.4), (14, 18, 13), 'wood')
    m.b((3, 12, 11), (13, 13.4, 11.4), 'trim')
    m.b((3, 14, 11), (13, 15, 11.4), 'trim')


@piece('penitent_monk_cot', 'Monk Cot', (0, 0, 0, 16, 9, 16), ref='minecraft:block/white_bed' if False else 'minecraft:block/white_carpet', style='penitent',
       recipe=shaped('WWW/PPP', dict(W=W + 'white_wool', P='noctis:dunecypress_planks'), 1))
def monk_cot(m):
    for x in (0, 13.6):
        for z in (0, 13.6):
            m.b((x, 0, z), (x + 2.4, 4, z + 2.4), 'wood')
    m.b((0, 4, 0), (16, 6, 2), 'wood')
    m.b((0, 4, 14), (16, 6, 16), 'wood')
    m.b((0, 4, 2), (2, 5, 14), 'wood')
    m.b((14, 4, 2), (16, 5, 14), 'wood')
    m.b((2, 5, 2), (14, 6, 14), 'straw')
    m.b((2, 6, 2), (14, 7, 14), 'cloth')
    m.b((2, 7, 8), (14, 7.8, 14), 'cloth')
    m.b((3.6, 7, 2.6), (12.4, 8.4, 6.4), 'paper')
    m.b((0, 4, 0), (16, 9, 1.6), 'wood') if False else None
    m.b((0, 6, 14), (16, 9, 16), 'wood')


@piece('penitent_fountain', 'Cloister Fountain', (1, 0, 1, 15, 14, 15), fx='WATER', tool='pickaxe', ref='minecraft:block/cauldron', style='penitent',
       recipe=shaped('S S/SBS/SSS', dict(S='noctis:saltstone', B=W + 'water_bucket'), 1) if False else shaped('S S/SBS/SSS', dict(S='noctis:saltstone_bricks' if False else 'noctis:saltstone', B=W + 'water_bucket'), 1))
def cloister_fountain(m):
    m.tex(water='salon_water')
    m.b((1, 0, 1), (15, 3, 15), 'stone')
    m.b((.4, 3, .4), (15.6, 8, 2.4), 'stone')
    m.b((.4, 3, 13.6), (15.6, 8, 15.6), 'stone')
    m.b((.4, 3, 2.4), (2.4, 8, 13.6), 'stone')
    m.b((13.6, 3, 2.4), (15.6, 8, 13.6), 'stone')
    m.b((2.4, 6.4, 2.4), (13.6, 6.4, 13.6), 'water', faces='u', uv=dict(u=[0, 0, 16, 16]))
    m.b((6.4, 3, 6.4), (9.6, 10, 9.6), 'stone')
    m.b((5, 9, 5), (11, 11, 11), 'stone')
    m.b((5.6, 11, 5.6), (10.4, 11.4, 10.4), 'water', faces='u', uv=dict(u=[0, 0, 16, 16]))
    m.b((7.2, 11, 7.2), (8.8, 14, 8.8), 'gilt')
    for dx, dz in ((0, 2.6), (0, -2.6), (2.6, 0), (-2.6, 0)):
        m.b((7.7 + dx, 6.6, 7.7 + dz), (8.3 + dx, 11, 8.3 + dz), 'water', faces='nsew', uv={f: [6, 0, 10, 16] for f in 'nsew'})


# ------------------------------------------------------------------ the street
def well(m):
    k = m.k
    st, rf = 'stone', 'wood'
    m.b((1, 0, 1), (15, 9, 15), st)
    m.b((3, 6, 3), (13, 9.2, 13), 'dim')
    m.b((3, 8.8, 3), (13, 9.4, 13), 'water', faces='u', uv=dict(u=[0, 0, 16, 16])) if False else None
    m.b((.4, 9, .4), (15.6, 10, 15.6), 'trim')
    m.b((.8, 10, 2), (3, 13, 14), 'wood') if False else None
    for x in (1, 13):
        m.b((x, 10, 6.4), (x + 2, 26, 9.6), 'wood')
    m.b((1, 24, 6), (15, 26, 10), 'wood')
    if k in ('vesper', 'dawn'):
        m.b((3, 26, 6.4), (13, 28, 9.6), 'wood', rot=('z', 22.5, (3, 26, 8)))
        m.b((3, 26, 6.4), (13, 28, 9.6), 'wood', rot=('z', -22.5, (13, 26, 8)))
        m.b((6.4, 27.4, 6.4), (9.6, 29, 9.6), 'gilt')
    elif k == 'frost':
        m.b((4, 26, 6.4), (12, 28.6, 9.6), 'fur')
        m.b((6, 28.6, 6.4), (10, 30, 9.6), 'fur')
    else:
        m.b((3, 26, 6.4), (13, 27, 9.6), 'trim')
        m.b((5.4, 27, 6.8), (10.6, 30, 9.2), 'trim')
        m.b((7.4, 30, 7.4), (8.6, 31.6, 8.6), 'gilt')
    m.b((7.6, 12, 7.6), (8.4, 24, 8.4), 'chain')
    m.b((6, 11, 6), (10, 13, 10), 'wood')
    m.b((6.4, 13, 6.4), (9.6, 13.6, 9.6), 'dim')
    m.b((6.4, 20, 7.4), (9.6, 21, 8.6), 'trim')


for _k in ('vesper', 'frost', 'dawn', 'penitent'):
    piece(f'{_k}_well', f'{NAME[_k]} Well', (.4, 0, .4, 15.6, 32, 15.6), kind='TALL', tool='pickaxe', style=_k, ref='minecraft:block/cauldron',
          recipe=shaped('P P/SBS/SSS', dict(S=STY[_k]['stone_item'] if 'stone_item' in STY[_k] else W + 'cobblestone', P=STY[_k]['planks'], B=W + 'bucket'), 1))(well)


def notice(m):
    k = m.k
    for x in (1.5, 12.5):
        m.b((x, 0, 6.6), (x + 2, 26, 9.4), 'wood')
    m.b((.5, 24, 6), (15.5, 27, 10), 'wood')
    m.b((1, 27, 6.4), (15, 28.4, 9.6), 'trim')
    m.b((3.4, 7, 5.8), (12.6, 24, 6.6), 'boards')
    m.b((3.9, 7.5, 5.5), (12.1, 23.5, 5.8), 'cork')
    for x, y, w, h in ((4.6, 17, 3.4, 5), (8.8, 18.4, 2.8, 4.2), (5, 9.6, 2.6, 5.6), (8.4, 9, 3, 6.4)):
        m.b((x, y, 5.2), (x + w, y + h, 5.5), 'paper')
        m.b((x + w / 2 - .3, y + h - 1, 5.0), (x + w / 2 + .3, y + h - .4, 5.2), 'gilt')
    m.b((10, 9, 5), (11.6, 10.6, 5.2), 'cloth')
    if k == 'dawn':
        m.b((6, 14, 5.0), (10, 16, 5.2), 'cloth')


for _k in ('vesper', 'dawn'):
    piece(f'{_k}_notice_board', f'{NAME[_k]} Notice Board', (.5, 0, 5, 15.5, 30, 10), kind='TALL', style=_k, ref='minecraft:block/barrel',
          recipe=shaped('PPP/SPS/P P', dict(P=STY[_k]['planks'], S=W + 'paper'), 1))(notice)


def statue(m, kind):
    st = 'tomb' if False else 'stone'
    m.tex(tomb='salon_tomb', moss='salon_moss')
    m.b((2, 0, 2), (14, 4, 14), 'tomb')
    m.b((3, 4, 3), (13, 8, 13), 'tomb')
    m.b((2.6, 7.6, 2.6), (13.4, 8.6, 13.4), 'tomb')
    m.b((3, 0, 13), (6, 1.4, 14), 'moss')
    m.b((10, 3, 2.6), (13, 4.4, 4), 'moss')
    if kind == 'angel':
        m.b((5.4, 8.6, 5.4), (10.6, 22, 10.6), 'tomb')
        m.b((5, 10, 5), (11, 11, 11), 'tomb')
        m.b((4.8, 16, 5), (11.2, 17, 11), 'tomb')
        m.b((6, 22, 6), (10, 28, 10), 'tomb')
        m.b((5.6, 21.4, 5.6), (10.4, 22.4, 10.4), 'tomb')
        m.b((6.4, 24.6, 5.6), (7.4, 25.6, 6), 'dim')
        m.b((8.6, 24.6, 5.6), (9.6, 25.6, 6), 'dim')
        m.b((6.8, 28, 6.8), (9.2, 29, 9.2), 'gilt')
        for sgn in (-1, 1):
            cx = 8 + sgn * 6
            m.b((cx - 1, 15, 7.4), (cx + 1, 29, 9.4), 'tomb', rot=('z', 15 * sgn, (8 + sgn * 3, 15, 8)))
            m.b((cx - 1.6 + sgn, 18, 7.6), (cx + 1.6 + sgn, 26, 9.2), 'tomb', rot=('z', 15 * sgn, (8 + sgn * 3, 15, 8)))
        m.b((4.6, 15, 4.8), (6, 21, 6.6), 'tomb')
        m.b((10, 15, 4.8), (11.4, 21, 6.6), 'tomb')
        m.b((6.6, 15.6, 3.4), (9.4, 17.6, 5.2), 'gilt') if False else None
    elif kind == 'weeping':
        m.b((5.4, 8.6, 5.6), (10.6, 22, 10.4), 'tomb')
        m.b((5, 8.6, 5.2), (11, 10, 10.8), 'tomb')
        m.b((4.4, 8.6, 4.8), (11.6, 9.6, 11.2), 'tomb')
        m.b((5.8, 22, 5.8), (10.2, 27.6, 10.2), 'tomb')
        m.b((5.4, 25.8, 5.4), (10.6, 28, 10.6), 'tomb')
        m.b((5.2, 20, 5.4), (10.8, 22, 10.6), 'moss')
        m.b((3.6, 18, 4.6), (6.4, 23, 7.4), 'tomb')
        m.b((9.6, 18, 4.6), (12.4, 23, 7.4), 'tomb')
        m.b((6, 23.4, 4.8), (10, 26.4, 5.8), 'tomb')
        m.b((6.4, 22, 4.6), (7.4, 23, 5.2), 'dim')
        m.b((8.6, 22, 4.6), (9.6, 23, 5.2), 'dim')
        m.b((6.4, 10, 5.0), (7.4, 22, 5.5), 'tomb', rot=('x', 0, (7, 10, 5)))
    elif kind == 'wolf':
        m.b((4, 8.6, 3.5), (12, 17, 10), 'tomb')
        m.b((4.4, 8.6, 10), (11.6, 14, 13), 'tomb')
        m.b((3.6, 8.6, 4), (6, 16, 6), 'tomb')
        m.b((10, 8.6, 4), (12.4, 16, 6), 'tomb')
        m.b((5.4, 14.6, 1.6), (10.6, 22.6, 6.4), 'tomb')
        m.b((6.2, 18, -0.4), (9.8, 21, 2), 'tomb')
        m.b((7, 18.4, -0.8), (9, 19.6, 0), 'dim')
        m.b((5.6, 22.6, 2.4), (7, 25, 3.8), 'tomb')
        m.b((9, 22.6, 2.4), (10.4, 25, 3.8), 'tomb')
        m.b((7, 14, 12.6), (9, 15, 15), 'tomb')
        m.b((6, 17, 1.0), (10, 18, 1.4), 'dim') if False else None
    else:  # monk
        m.b((4.4, 8.6, 4.4), (11.6, 14, 11.6), 'tomb')
        m.b((5.4, 14, 5.4), (10.6, 20, 10.6), 'tomb')
        m.b((4.8, 16, 5.8), (11.2, 18, 10.2), 'tomb')
        m.b((6, 20, 6), (10, 25, 10), 'tomb')
        m.b((5.4, 21, 5.4), (10.6, 24.6, 10.6), 'tomb')
        m.b((6.6, 20.6, 5.4), (9.4, 23, 6), 'dim')
        m.b((6, 12, 3), (10, 15, 5.6), 'tomb')
        m.b((7, 14, 3.4), (9, 15.8, 4.4), 'gilt')


for _id, _nm, _k in (('vesper_weeping_statue', 'Weeping Lady Statue', 'weeping'), ('pale_angel_statue', 'Fallen Angel Statue', 'angel'),
                     ('frost_wolf_statue', 'Wolf Guardian Statue', 'wolf'), ('penitent_monk_statue', 'Kneeling Monk Statue', 'monk')):
    _s = _id.split('_')[0]
    piece(_id, _nm, (3.5, 0, 0, 12.5, 32, 14), kind='TALL', tool='pickaxe', style=_s, ref='minecraft:block/stone',
          recipe=shaped('SCS/SSS/SSS', dict(S=STY[_s]['stone_item'] if 'stone_item' in STY[_s] else W + 'stone_bricks', C=W + 'chiseled_stone_bricks'), 1))(lambda m, k=_k: statue(m, k))


def gravestone(m, kind):
    m.tex(tomb='salon_tomb', moss='salon_moss')
    m.b((2, 0, 3), (14, 1.6, 13), 'moss' if kind == 'cross' else 'tomb')
    if kind == 'cross':
        m.b((6.4, 1.6, 6.4), (9.6, 15, 9.6), 'tomb')
        m.b((3, 9, 6.6), (13, 12, 9.4), 'tomb')
        m.b((7.4, 15, 7.4), (8.6, 16, 8.6), 'tomb')
    elif kind == 'arch':
        m.b((4, 1.6, 6.4), (12, 12, 9.6), 'tomb')
        m.b((5, 12, 6.4), (11, 14, 9.6), 'tomb')
        m.b((6.4, 14, 6.4), (9.6, 15, 9.6), 'tomb')
        m.b((5.4, 5, 6.2), (10.6, 9, 6.4), 'dim')
        m.b((5, 1.6, 6.2), (6, 3, 6.4), 'moss')
    else:
        m.b((3.4, 1.6, 6.2), (7.2, 9, 9.8), 'tomb', rot=('z', 8, (5, 1.6, 8)))
        m.b((8.4, 1.6, 6.6), (12.6, 11.4, 9.4), 'tomb', rot=('z', -12, (10, 1.6, 8)))
        m.b((9, 9.6, 6.4), (12, 11.8, 9.6), 'moss') if False else None
        m.b((4.8, 5, 6), (6.8, 6, 6.2), 'dim')
    m.b((3.6, 0, 3.6), (4.6, 2.8, 4.6), 'moss')


for _id, _nm, _k in (('vesper_cross_gravestone', 'Cross Gravestone', 'cross'), ('pale_arched_gravestone', 'Arched Gravestone', 'arch'), ('penitent_cracked_gravestone', 'Cracked Gravestone', 'broken')):
    _s = _id.split('_')[0]
    piece(_id, _nm, (3, 0, 3, 13, 16, 13), tool='pickaxe', style=_s, ref='minecraft:block/stone',
          recipe=shaped(' S /SSS/SSS', dict(S=STY[_s]['stone_item'] if 'stone_item' in STY[_s] else W + 'stone_bricks'), 2))(lambda m, k=_k: gravestone(m, k))


@piece('street_prisoner_cage', 'Gibbet Cage', (2, 0, 2, 14, 16, 14), tool='pickaxe', ref='minecraft:block/iron_bars_post', style='vesper',
       recipe=shaped('III/IBI/III', dict(I=W + 'iron_bars' if False else W + 'iron_nugget', B=W + 'bone'), 1) if False else shaped('NNN/NBN/III', dict(N=W + 'iron_nugget', B=W + 'bone', I=W + 'iron_ingot'), 1))
def cage(m):
    m.b((2, 0, 2), (14, 1.4, 14), 'metal')
    m.b((2, 14.6, 2), (14, 16, 14), 'metal')
    for x in (2, 6, 9.4, 13):
        for z in (2, 13):
            m.b((x, 1.4, z), (x + 1, 14.6, z + 1), 'metal')
    for z in (6, 9.4):
        for x in (2, 13):
            m.b((x, 1.4, z), (x + 1, 14.6, z + 1), 'metal')
    for y in (4, 8.4, 12):
        m.b((1.6, y, 1.6), (14.4, y + .8, 2.6), 'metal')
        m.b((1.6, y, 13.4), (14.4, y + .8, 14.4), 'metal')
        m.b((1.6, y, 2.6), (2.6, y + .8, 13.4), 'metal')
        m.b((13.4, y, 2.6), (14.4, y + .8, 13.4), 'metal')
    m.b((6.6, 1.4, 6.6), (9.6, 4, 9.6), 'pale')
    m.b((5, 1.4, 10), (8.4, 2.2, 11.6), 'pale')
    m.b((7.4, 14.6, 7.4), (8.6, 16, 8.6), 'trim')


@piece('street_barrel_stack', 'Barrel Stack', (0, 0, 0, 16, 24, 16), kind='TALL', ref='minecraft:block/barrel', style='vesper',
       recipe=shaped('BB /BBB', dict(B=W + 'barrel'), 2) if False else shaped('BBB/BBB', dict(B=W + 'barrel'), 2))
def barrel_stack(m):
    def barrel(x0, z0, y0, h=11, w=8):
        m.b((x0 + 1, y0, z0 + 1), (x0 + w - 1, y0 + h, z0 + w - 1), 'wood')
        m.b((x0, y0 + 2, z0), (x0 + w, y0 + h - 2, z0 + w), 'wood')
        m.b((x0 - .2, y0 + 1.6, z0 - .2), (x0 + w + .2, y0 + 2.6, z0 + w + .2), 'metal')
        m.b((x0 - .2, y0 + h - 2.6, z0 - .2), (x0 + w + .2, y0 + h - 1.6, z0 + w + .2), 'metal')
        m.b((x0 + 1.5, y0 + h, z0 + 1.5), (x0 + w - 1.5, y0 + h + .2, z0 + w - 1.5), 'boards', faces='u')
    barrel(0, 0, 0)
    barrel(8, 0, 0)
    barrel(0, 8, 0)
    barrel(8, 8, 0)
    barrel(4, 4, 11.2, 11)


@piece('street_crate_stack', 'Crate Stack', (0, 0, 0, 16, 16, 16), ref='minecraft:block/barrel', style='vesper',
       recipe=shaped('PSP/SPS/PSP', dict(P='minecraft:oak_planks', S=W + 'stick'), 2))
def crate_stack(m):
    def crate(x0, z0, y0, s=8, rot=None):
        m.b((x0, y0, z0), (x0 + s, y0 + s, z0 + s), 'boards', rot=rot)
        for dy in (0, s - 1.2):
            m.b((x0 - .1, y0 + dy, z0 - .1), (x0 + s + .1, y0 + dy + 1.2, z0 + s + .1), 'wood', rot=rot)
        for dx in (0, s - 1.2):
            m.b((x0 + dx, y0, z0 - .2), (x0 + dx + 1.2, y0 + s, z0 + s + .2), 'wood', rot=rot)
    crate(0, 0, 0)
    crate(8, 0, 1)
    crate(.6, 8, 0)
    crate(8, 8.4, 0, 7.4)
    crate(2, 2.4, 8, 8, rot=('y', 22.5, (6, 8, 6.4)))
    crate(9, 6, 7.4, 7, rot=('y', -12, (12, 8, 9)))


@piece('street_sack_pile', 'Grain Sack Pile', (1, 0, 1, 15, 9, 15), ref='minecraft:block/hay_block', style='vesper',
       recipe=shaped('SSS/SSS', dict(S=W + 'wheat'), 2) if False else shaped('LLL/WWW', dict(L=W + 'leather', W=W + 'wheat'), 2))
def sack_pile(m):
    def sack(x, z, y, w, d, h, r=0):
        rot = ('y', r, (x + w / 2, y, z + d / 2)) if r else None
        m.b((x, y, z), (x + w, y + h - 1.4, z + d), 'paper', rot=rot)
        m.b((x + .6, y + h - 1.6, z + .6), (x + w - .6, y + h - .6, z + d - .6), 'paper', rot=rot)
        m.b((x + w / 2 - 1.2, y + h - .8, z + d / 2 - 1.2), (x + w / 2 + 1.2, y + h, z + d / 2 + 1.2), 'cloth', rot=rot)
        m.b((x - .1, y + h - 2.6, z - .1), (x + w + .1, y + h - 1.8, z + d + .1), 'cloth', rot=rot)
    sack(1, 1, 0, 7, 8, 5, 10)
    sack(8, 2, 0, 7, 8, 5.4, -14)
    sack(1.4, 9, 0, 8, 6, 4.6)
    sack(4, 3, 5, 7, 7, 4.2, 20)
    sack(10, 10, 0, 5, 5, 4)


@piece('street_signpost', 'Crossroads Signpost', (6, 0, 6, 10, 32, 10), kind='TALL', ref='minecraft:block/oak_fence' if False else 'minecraft:block/oak_planks', style='vesper',
       recipe=shaped(' P /PPP/ S ', dict(P=W + 'oak_planks', S=W + 'stick'), 1))
def signpost(m):
    m.b((6.6, 0, 6.6), (9.4, 28, 9.4), 'wood')
    m.b((5.6, 0, 5.6), (10.4, 2, 10.4), 'trim')
    m.b((7, 28, 7), (9, 30, 9), 'trim')
    m.b((7.4, 30, 7.4), (8.6, 32, 8.6), 'gilt')
    m.b((1.5, 21, 5.4), (14, 25.6, 6.4), 'boards')
    m.b((14, 22, 5.4), (15.6, 24.6, 6.4), 'boards')
    m.b((1.5, 21, 6.4), (14, 25.6, 6.6), 'trim') if False else None
    m.b((3, 22.4, 5.2), (11, 24.2, 5.4), 'dim')
    m.b((3, 14, 9.6), (14.6, 18.4, 10.6), 'boards', rot=('y', 0, (8, 14, 8)))
    m.b((1.4, 15, 9.6), (3, 17.4, 10.6), 'boards')
    m.b((4, 15.4, 10.6), (12, 17, 10.8), 'dim')


@piece('street_park_bench', 'Wrought Bench', (1, 0, 3, 15, 13, 13), seat=1, ref='minecraft:block/oak_stairs' if False else 'minecraft:block/oak_planks', style='vesper',
       recipe=shaped('PPP/PPP/I I', dict(P='noctis:mournwood_planks', I=W + 'iron_ingot'), 1))
def park_bench(m):
    for x in (1.6, 12.4):
        m.b((x, 0, 3.4), (x + 1.4, 8, 12.6), 'metal')
        m.b((x - .2, 7.4, 3.2), (x + 1.6, 8.6, 12.8), 'trim')
        m.b((x, 8, 11.4), (x + 1.4, 13, 12.6), 'metal')
        m.b((x - .3, 6, 3.4), (x + 1.7, 7, 5.2), 'trim')
    m.b((1, 8, 3), (15, 9.4, 10.4), 'wood')
    for z in (3.4, 6.2, 9):
        m.b((.8, 8.2, z), (15.2, 8.6, z + .4), 'trim') if False else None
    m.b((1, 9, 10.8), (15, 13, 12), 'wood')
    m.b((1.4, 11.2, 11.8), (14.6, 11.8, 12.4), 'trim')
    m.b((6.6, 9.6, 12), (9.4, 12.6, 12.4), 'gilt')
