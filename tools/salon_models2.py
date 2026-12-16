"""Vesper's salon (pianos, clocks, beds, fireplace) and the library furniture every learned house shares
(lecterns, ladders, globe, orrery, scroll racks, alchemist shelves, map table).
"""
import math

import salon_kit as K
from salon_kit import ORDER, STY, M, piece, gen, tile, hsh, ramp_of, put, rgb, mixc
from salon_models import PLANKS, NAME, shaped, free, WOOL, TRIM
from PIL import Image


# ------------------------------------------------------------------ textures
@gen('salon_keys')
def keys_tex():
    W = ['#6e6a60', '#9a9587', '#c0bba9', '#e8e2d0', '#fbf8ee']
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            gap = x % 2 == 1 and y > 3
            c = W[3] if y > 1 else W[1]
            if y < 4:
                c = W[2] if x % 2 == 0 else W[1]
            elif gap:
                c = W[0]
            elif x % 2 == 0:
                c = W[4] if y in (4, 5) else W[3]
            put(im, x, y, c)
    return im


@gen('salon_dial')
def dial_tex():
    I = ['#6e6250', '#a3967c', '#cdc2a6', '#ece4cc', '#fffdf2']
    im = Image.new('RGBA', (16, 16), rgb('#00000000'))
    cx, cy = 3.5, 3.5
    for y in range(8):
        for x in range(8):
            d = math.hypot(x - cx, y - cy)
            if d <= 4.4:
                put(im, x, y, I[3] if d < 3.9 else I[0])
            else:
                put(im, x, y, I[1])
    for x, y in ((3, 0), (4, 0), (0, 3), (0, 4), (7, 3), (7, 4), (3, 7), (4, 7)):
        put(im, x, y, '#2a2018')
    for x, y in ((3, 3), (4, 3), (4, 2), (3, 4)):
        put(im, x, y, '#2a2018')
    for x, y in ((5, 5), (5, 4)):
        put(im, x, y, '#2a2018')
    return im


@gen('salon_record')
def record_tex():
    def f(x, y):
        d = math.hypot(x - 7.5, y - 7.5)
        if d < 2.2:
            return '#c0182f' if d > 1 else '#1a1a1a'
        return '#1c1c24' if int(d) % 3 else '#2e2e38'
    return tile(f)


@gen('salon_water')
def water_tex():
    frames = []
    W = ['#0c2a44', '#16496e', '#2272a0', '#3ea0cc', '#7cd0ee', '#d0f4ff']
    for f in range(8):
        def px(x, y, f=f):
            v = math.sin((x + y * .6) * .9 + f * .785) + math.sin((x * .5 - y) * .7 - f * .785)
            return W[2 + (1 if v > .6 else 0) + (1 if v > 1.4 else 0) - (1 if v < -1.0 else 0)]
        frames.append(tile(px))
    out = Image.new('RGBA', (16, 16 * 8))
    for i, fr in enumerate(frames):
        out.paste(fr, (0, i * 16))
    return out


@gen('salon_bloodwater')
def blood_tex():
    frames = []
    W = ['#1a0306', '#38060c', '#5c0b13', '#84101b', '#ab1a24', '#d23a38']

    def one(f):
        def px(x, y):
            v = math.sin((x + y * .6) * .9 + f * .785) + math.sin((x * .5 - y) * .7 - f * .785)
            return W[2 + (1 if v > .7 else 0) + (1 if v > 1.5 else 0) - (1 if v < -1.0 else 0)]
        return tile(px)
    out = Image.new('RGBA', (16, 16 * 8))
    for i in range(8):
        out.paste(one(i), (0, i * 16))
    return out


# ------------------------------------------------------------------ Vesper's salon
def piano_keys(m, x0, x1, y, z0, z1):
    m.b((x0, y, z0), (x1, y + .6, z1), dict(u='keys', n='keys', s='keys', e='keys', w='keys', d='keys'), uv=dict(u=[0, 0, 16, 16], n=[0, 2, 16, 4]))
    n = int((x1 - x0) / 2)
    for i in range(n):
        if i % 7 in (2, 6):
            continue
        m.b((x0 + 1.4 + i * 2, y + .6, z0 + 2), (x0 + 2.6 + i * 2, y + 1.6, z1), 'dim')


@piece('vesper_upright_piano', 'Upright Piano', (0, 0, 4, 16, 16, 16), light=4, fx='KEYS', ref='minecraft:block/jukebox',
       recipe=shaped('PPP/BNB/PIP', dict(P='noctis:mournwood_planks', B='minecraft:black_dye', N='minecraft:note_block', I='minecraft:iron_ingot'), 1), style='vesper')
def upright_piano(m):
    m.tex(keys='salon_keys', dial='salon_dial')
    m.b((0, 0, 9), (2, 8, 16), 'wood')
    m.b((14, 0, 9), (16, 8, 16), 'wood')
    m.b((2, 0, 14), (14, 8, 16), 'boards')
    m.b((2, 3, 9), (14, 4, 14), 'boards')
    m.b((2, 4, 9), (14, 7, 10.5), 'boards')
    for x in (3, 7.4, 11.8):
        m.b((x, 4.6, 8.8), (x + 1.2, 6.4, 9), 'trim')
    m.b((0, 7, 4), (16, 8, 10), 'wood')
    piano_keys(m, 1.5, 14.5, 8, 4.5, 9)
    m.b((0, 8, 9), (16, 15, 16), 'wood')
    m.b((1, 9, 8.6), (15, 14, 9), 'boards')
    m.b((0, 14, 8), (16, 16, 16), 'wood')
    m.b((.5, 14.2, 7.5), (15.5, 15, 8), 'gilt')
    m.b((3.5, 10, 7), (12.5, 13.4, 7.8), 'paper', rot=('x', -22.5, (8, 10, 8)))
    m.b((3.5, 9.6, 6.4), (12.5, 10.4, 8.2), 'trim')
    for x in (1.2, 13.2):
        m.b((x, 10.5, 5.5), (x + 1.6, 11.3, 8), 'trim')
        m.b((x + .3, 11.3, 6), (x + 1.3, 14, 7), 'paper')
        m.b((x + .4, 14, 6.2), (x + 1.2, 15.4, 6.8), 'gilt', emit=15, shade=False)
    for x in (6.2, 8, 9.8):
        m.b((x, 0, 6), (x + 1.2, 1, 9), 'trim')


@piece('vesper_harpsichord', 'Harpsichord', (0, 0, 1, 16, 16, 16), fx='KEYS', ref='minecraft:block/jukebox',
       recipe=shaped('PPP/NGN/S S', dict(P='noctis:mournwood_planks', N='minecraft:note_block', G='minecraft:gold_ingot', S='minecraft:stick'), 1), style='vesper')
def harpsichord(m):
    m.tex(keys='salon_keys')
    for x in (1.5, 13):
        for z in (3, 12):
            m.b((x, 0, z), (x + 1.5, 9, z + 1.5), 'wood')
            m.b((x - .3, 5, z - .3), (x + 1.8, 5.8, z + 1.8), 'trim')
    m.b((1, 8, 2.5), (15, 9, 13.5), 'boards')
    m.b((0, 9, 1), (16, 12, 15.5), 'wood')
    m.b((.5, 11, 1), (15.5, 12.5, 2), 'gilt')
    m.b((2, 11.9, 6), (14, 12.2, 15), 'paper')
    for x in (4, 7, 10, 13):
        m.b((x, 12.2, 7), (x + .4, 12.4, 14.6), 'trim')
    piano_keys(m, 2, 14, 12, 1.5, 6)
    m.b((1, 12, 6), (15, 15, 7), 'wood')
    m.b((1.5, 12.5, 6.1), (14.5, 14.5, 6.4), 'cloth')
    m.b((0, 12, 15), (16, 13, 16), 'wood')
    # raised lid on its stick
    m.b((0, 12.5, 15), (16, 13.5, 28 / 2 + 1.5), 'boards', rot=('x', -45, (8, 12.5, 15)), faces='nsewud')
    m.b((1, 13.5, 8), (15, 13.7, 14.5), 'cloth', rot=('x', -45, (8, 12.5, 15)), faces='d') if False else None
    m.b((14, 12, 9), (15, 16, 10), 'trim')


def clock_body(m, glass_dark=True):
    m.tex(dial='salon_dial')
    m.b((3, 0, 4), (13, 5, 12), 'wood')
    m.b((2.5, 4.5, 3.5), (13.5, 6, 12.5), 'trim')
    m.b((4, 6, 5), (12, 20, 11), 'wood')
    m.b((5, 8, 4.4), (11, 18, 5), 'boards')
    m.b((5.4, 8.4, 4.2), (10.6, 17.6, 4.5), 'dim')
    m.b((7.7, 9, 4.1), (8.3, 15.5, 4.4), 'trim')
    m.b((6.5, 8.6, 4), (9.5, 11.4, 4.4), 'gilt')
    m.b((3, 20, 4), (13, 27, 12), 'wood')
    m.b((4, 20.6, 3.6), (12, 26.6, 4.05), 'dial', uv=dict(n=[0, 0, 8, 8]), faces='n')
    for x in (3, 11.5):
        m.b((x, 20, 3.4), (x + 1.5, 27, 4.4), 'trim')
    m.b((2.5, 27, 3.5), (13.5, 28.5, 12.5), 'trim')
    m.b((4, 28.5, 5), (12, 30, 11), 'wood')
    m.b((7.4, 30, 7.4), (8.6, 32, 8.6), 'gilt')


for _k, _nm in (('vesper', 'Grandfather Clock'), ('pale', 'Ivory Clock')):
    piece(f'{_k}_{"grandfather_clock" if _k == "vesper" else "ivory_clock"}', f'{NAME[_k]} {_nm}', (3, 0, 4, 13, 32, 12), kind='TALL', fx='CHIME', style=_k, ref='minecraft:block/bell_floor' if False else 'minecraft:block/barrel',
          recipe=shaped('PGP/PCP/PPP', dict(P=PLANKS[_k], G='minecraft:glass_pane', C='minecraft:clock'), 1))(clock_body)


@piece('vesper_canopy_bed', 'Canopy Bed', (0, 0, 0, 16, 32, 16), kind='TALL', ref='minecraft:block/barrel',
       recipe=shaped('WWW/PBP/P P', dict(W='minecraft:red_wool', P='noctis:mournwood_planks', B='minecraft:red_bed'), 1), style='vesper')
def canopy_bed(m):
    for x in (0, 14):
        for z in (0, 14):
            m.b((x, 0, z), (x + 2, 30, z + 2), 'wood')
            m.b((x - .3, 29, z - .3), (x + 2.3, 30, z + 2.3), 'trim')
            m.b((x + .4, 30, z + .4), (x + 1.6, 31.6, z + 1.6), 'gilt')
    m.b((0, 3, 14), (16, 18, 16), 'boards')
    m.b((0, 3, 0), (16, 8, 2), 'boards')
    m.b((2, 3, 2), (14, 5, 14), 'wood')
    m.b((.5, 5, 2), (15.5, 9, 14), 'cloth')
    m.b((2, 9, 11), (14, 11.5, 14), 'paper')
    m.b((1, 9, 2.5), (15, 10, 10.5), 'cloth')
    m.b((1, 9, 2.5), (15, 9.4, 4), 'cloth') if False else None
    m.b((0, 29, 0), (16, 30, 16), 'wood')
    m.b((.4, 30, .4), (15.6, 30.6, 15.6), 'cloth')
    for x in (1.5, 12.5):
        m.b((x, 12, .3), (x + 2.2, 29, 1.2), 'cloth')
        m.b((x + .3, 8, .5), (x + 1.9, 12, 1.2), 'cloth')
        m.b((x, 12, 14.8), (x + 2.2, 29, 15.7), 'cloth')
    m.b((1.8, 15, 14.5), (14.2, 29, 15.4), 'cloth')


@piece('vesper_wardrobe', 'Wardrobe', (1, 0, 4, 15, 32, 16), kind='TALL', ref='minecraft:block/barrel',
       recipe=shaped('PMP/PCP/PPP', dict(P='noctis:mournwood_planks', M='minecraft:glass_pane', C='minecraft:chest'), 1), style='vesper')
def wardrobe(m):
    m.b((1, 2, 4), (15, 28, 16), 'wood')
    for x in (1, 13):
        m.b((x, 0, 4), (x + 2, 2, 6), 'boards')
        m.b((x, 0, 14), (x + 2, 2, 16), 'boards')
    m.b((1, 0.5, 6), (15, 2, 14), 'boards')
    for x in (2, 8.2):
        m.b((x, 3, 3.4), (x + 5.8, 26, 4), 'boards')
        m.b((x + 1, 5, 3.1), (x + 4.8, 14, 3.5), 'wood')
        m.b((x + 1, 16, 3.1), (x + 4.8, 24, 3.5), 'wood')
    m.b((3.4, 6, 3), (7.6, 13, 3.4), 'mirror', uv=dict(n=[0, 0, 16, 16]), faces='n') if False else None
    m.b((9.4, 6, 2.95), (13.4, 13, 3.15), 'mirror', uv=dict(n=[0, 0, 16, 16]), faces='n')
    m.b((9.2, 5.8, 3), (13.6, 13.2, 3.2), 'gilt') if False else None
    for x in (6.8, 8.6):
        m.b((x, 13, 2.8), (x + .8, 17, 3.4), 'trim')
    m.b((0, 28, 3), (16, 29.5, 16), 'trim')
    m.b((.5, 29.5, 4), (15.5, 31, 16), 'wood')
    m.b((5, 31, 6), (11, 32, 14), 'gilt')
    m.b((7, 30, 3.6), (9, 31, 4.2), 'gilt')


@piece('vesper_fireplace', 'Marble Fireplace', (0, 0, 2, 16, 16, 16), kind='LIT', light=14, fx='FLAME', tool='pickaxe', ref='minecraft:block/furnace' if False else 'minecraft:block/campfire',
       recipe=shaped('SSS/SCS/SSS', dict(S='noctis:gloom_bricks', C='minecraft:campfire'), 1), style='vesper')
def fireplace(m):
    m.b((0, 0, 2), (3, 13, 16), 'stone')
    m.b((13, 0, 2), (16, 13, 16), 'stone')
    m.b((3, 0, 14), (13, 10, 16), 'dim')
    m.b((3, 0, 2), (13, 1, 14), 'stone')
    m.b((0, 10, 2), (16, 13, 16), 'stone')
    m.b((3, 9.4, 3), (13, 10, 6), 'trim')
    m.b((-0, 13, 1), (16, 15, 16), 'wood')
    m.b((0.5, 15, 1.5), (15.5, 16, 15), 'trim') if False else None
    m.b((1.5, 15, 4), (3, 16, 5.5), 'gilt')
    m.b((13, 15, 4), (14.5, 16, 5.5), 'gilt')
    for x in (3.5, 12):
        m.b((x, 1, 3), (x + 1.2, 8, 4.2), 'metal')
        m.b((x - .2, 7.6, 2.8), (x + 1.4, 8.6, 4.4), 'trim')
    m.b((4.5, 1, 5), (11.5, 2, 6), 'metal')
    m.b((5, 1, 8), (11, 3, 10), 'dark' if False else 'wood')
    m.b((6, 3, 8.5), (10, 4.5, 9.5), 'wood') if False else None
    m.b((4, 1, 11), (12, 2.4, 13), 'metal')
    if m.lit:
        m.fire((3.4, 1.6, 7), (12.6, 9.6, 7), 'ns')
        m.fire((3.4, 1.6, 11.6), (12.6, 9.6, 11.6), 'ns')
        m.fire((8, 1.6, 6), (8, 8, 13), 'ew')
        m.b((5.4, 1, 8.2), (10.6, 2.2, 9.8), 'trim', emit=14, shade=False)
    else:
        m.b((5.4, 1, 8.2), (10.6, 2.2, 9.8), 'dim')


@piece('vesper_standing_mirror', 'Cheval Mirror', (2, 0, 6, 14, 30, 10), kind='TALL', ref='minecraft:block/glass',
       recipe=shaped('GGG/GMG/PIP', dict(G='minecraft:gold_nugget', M='minecraft:glass_pane', P='noctis:mournwood_planks', I='minecraft:iron_ingot'), 1), style='vesper')
def cheval(m):
    m.b((1, 0, 5), (3, 2, 11), 'wood')
    m.b((13, 0, 5), (15, 2, 11), 'wood')
    m.b((1, 1, 7), (15, 2.4, 9), 'wood')
    m.b((2, 2, 7), (4, 28, 9), 'wood')
    m.b((12, 2, 7), (14, 28, 9), 'wood')
    m.b((4, 4, 7.2), (12, 5.4, 8.8), 'trim')
    m.b((4, 5.4, 7.4), (12, 26, 8.6), 'wood')
    m.b((4.6, 6, 7.1), (11.4, 25.4, 7.4), 'mirror', uv=dict(n=[0, 0, 16, 16]), faces='n')
    m.b((4.6, 6, 8.6), (11.4, 25.4, 8.9), 'mirror', uv=dict(s=[16, 0, 0, 16]), faces='s')
    m.b((3, 26, 6.8), (13, 28, 9.2), 'trim')
    m.b((6, 28, 7.4), (10, 29.5, 8.6), 'gilt')
    m.b((7.4, 29.5, 7.4), (8.6, 30.6, 8.6), 'gilt')
    for x in (1.5, 12.5):
        m.b((x, 27.5, 7), (x + 2, 29, 9), 'gilt')


@piece('vesper_gramophone', 'Gramophone', (2, 0, 2, 14, 16, 14), fx='KEYS', ref='minecraft:block/jukebox',
       recipe=shaped('GGG/PJP/PPP', dict(G='minecraft:gold_ingot', J='minecraft:jukebox', P='noctis:mournwood_planks'), 1), style='vesper')
def gramophone(m):
    m.tex(record='salon_record')
    m.b((3, 0, 3), (13, 7, 13), 'wood')
    m.b((4, 1, 2.6), (12, 6, 3), 'boards')
    m.b((2.5, 7, 2.5), (13.5, 8, 13.5), 'boards')
    m.b((4, 8, 4), (11, 8.6, 11), 'record', faces='ud', uv=dict(u=[0, 0, 16, 16], d=[0, 0, 16, 16]))
    m.b((4.4, 8.6, 4.4), (10.6, 8.7, 10.6), 'record', faces='u')
    m.b((10.5, 8, 4), (11.5, 9.5, 5.5), 'trim')
    m.b((5, 9, 4.8), (11, 9.8, 5.4), 'trim', rot=('y', 22.5, (11, 9, 5)))
    m.b((13, 3, 7), (15, 4, 8), 'trim')
    m.b((14.6, 3, 7), (15.6, 5.6, 8), 'trim')
    m.b((7, 8.6, 7), (9, 11, 9), 'trim')
    for i in range(6):
        w = 1.4 + i * 1.3
        zc = 9.2 - i * 1.5
        yc = 11.6 + i * .5
        m.b((8 - w / 2, yc - w / 2, zc - .9), (8 + w / 2, yc + w / 2, zc + .9), 'gilt')
    m.b((4.4, 10.5, 1.6), (11.6, 17.7, 1.8), 'dim', faces='n')


@piece('vesper_tea_table', 'Tea Table', (3, 0, 3, 13, 13, 13), ref='minecraft:block/barrel',
       recipe=shaped('PPP/ T /SSS', dict(P='noctis:mournwood_planks', T='minecraft:honey_bottle', S='minecraft:stick') if False else dict(P='noctis:mournwood_planks', T='minecraft:flower_pot', S='minecraft:stick'), 1), style='vesper')
def tea_table(m):
    m.b((5.5, 0, 5.5), (10.5, 1.5, 10.5), 'wood')
    m.b((7, 1.5, 7), (9, 9, 9), 'wood')
    m.b((6.4, 4, 6.4), (9.6, 5, 9.6), 'trim')
    m.b((3, 9, 5), (13, 10.5, 11), 'boards')
    m.b((5, 9, 3), (11, 10.5, 13), 'boards')
    m.b((4, 10.5, 4.5), (12, 10.7, 11.5), 'paper')
    m.b((6, 10.7, 6), (9, 13, 9), 'pale')
    m.b((7, 13, 7), (8, 13.8, 8), 'pale')
    m.b((9, 11.4, 7.2), (10.6, 12.2, 8.2), 'pale')
    m.b((5, 11.2, 7.2), (6, 12.6, 8.2), 'pale')
    for x, z in ((10, 9.6), (4.4, 9.6)):
        m.b((x, 10.7, z), (x + 1.6, 11.9, z + 1.6), 'pale')
        m.b((x + .3, 11.8, z + .3), (x + 1.3, 11.9, z + 1.3), 'dim')


# ------------------------------------------------------------------ libraries
def lectern(m):
    k = m.k
    rot = ('x', 22.5, (8, 10.5, 8))
    m.b((4, 0, 4), (12, 2, 12), 'boards')
    m.b((5, 2, 5), (11, 3, 11), 'wood')
    m.b((7, 3, 7), (9, 10, 9), 'wood')
    m.b((6, 5, 6), (10, 6, 10), 'trim')
    m.b((1.5, 10, 3), (14.5, 11.5, 13), 'wood', rot=rot)
    m.b((1.5, 10, 2.4), (14.5, 12.5, 3.4), 'trim', rot=rot)
    m.b((2.5, 11.5, 4), (7.8, 11.8, 11.5), 'paper', rot=rot)
    m.b((8.2, 11.5, 4), (13.5, 11.8, 11.5), 'paper', rot=rot)
    m.b((7.8, 11.4, 4), (8.2, 12, 11.5), 'cloth', rot=rot)
    for z in (5.5, 7.2, 8.9):
        m.b((3, 11.8, z), (7.2, 11.9, z + .5), 'dim', rot=rot)
        m.b((8.8, 11.8, z), (13, 11.9, z + .5), 'dim', rot=rot)
    m.b((8.4, 11.5, 11), (9, 11.9, 14.2), 'cloth', rot=rot)
    if k == 'thorn':
        m.b((2, 10, 12.4), (14, 11.6, 13.2), 'vine', rot=rot)
    elif k == 'pale':
        m.b((6.5, 10.2, 2.3), (9.5, 12, 3), 'pale', rot=rot)


for _k, _w in (('vesper', 'noctis:mournwood_planks'), ('thorn', 'noctis:thornwood_planks'), ('pale', 'noctis:bonewood_planks')):
    piece(f'{_k}_reading_lectern', f'{NAME[_k]} Reading Lectern', (1.5, 0, 2.4, 14.5, 13, 13), style=_k, ref='minecraft:block/lectern' if False else 'minecraft:block/barrel',
          recipe=shaped('BBB/ P /PPP', dict(B='minecraft:book', P=_w), 1))(lectern)


def ladder(m):
    k = m.k
    m.b((0, 29.5, 14.6), (16, 31, 16), 'trim')
    m.b((0, 28.5, 14.2), (16, 29.5, 16), 'metal')
    for x in (3, 11):
        m.b((x, 0, 12), (x + 2, 30, 14), 'wood')
        m.b((x - .5, 26, 13.6), (x + 2.5, 31, 14.6), 'metal')
        m.b((x - .4, 27, 14.4), (x + 2.4, 28, 16), 'trim') if False else None
    for y in range(2, 28, 4):
        m.b((5, y, 12.4), (11, y + 1.2, 13.6), 'boards')
    for x in (3.5, 11.5):
        m.b((x, 0, 11.4), (x + 1, .8, 12.4), 'trim')


for _k in ('vesper', 'dawn', 'penitent'):
    piece(f'{_k}_library_ladder', f'{NAME[_k]} Library Ladder', (3, 0, 11.4, 14, 32, 16), kind='TALL', style=_k, ref='minecraft:block/ladder' if False else 'minecraft:block/barrel',
          recipe=shaped('S S/SPS/S S', dict(S='minecraft:stick', P=STY[_k]['planks']), 2) if False else shaped('S S/IPI/S S', dict(S='minecraft:stick', P=STY[_k]['planks'], I='minecraft:gold_nugget'), 1))(ladder)


@piece('library_globe', 'Terrestrial Globe', (3, 0, 3, 13, 16, 13), ref='minecraft:block/barrel',
       recipe=shaped(' G /GCG/PPP', dict(G='minecraft:gold_nugget', C='minecraft:compass', P='noctis:mournwood_planks'), 1), style='vesper')
def globe(m):
    r = ('z', 22.5, (8, 8, 8))
    m.b((3, 0, 3), (13, 1.6, 13), 'wood')
    m.b((6, 1.6, 6), (10, 2.4, 10), 'trim')
    m.b((3, 4, 3), (13, 5, 13), 'globe', rot=r) if False else None
    for (f, t) in (((3, 5, 5), (13, 11, 11)), ((5, 5, 3), (11, 11, 13)), ((3.8, 5, 3.8), (12.2, 11, 12.2)), ((5, 4, 5), (11, 12, 11))):
        m.b(f, t, 'globe', rot=r)
    m.b((7.6, 2.6, 2.4), (8.4, 13.6, 3.2), 'trim', rot=r)
    m.b((7.6, 2.6, 12.8), (8.4, 13.6, 13.6), 'trim', rot=r)
    m.b((7.6, 13, 2.4), (8.4, 13.8, 13.6), 'trim', rot=r)
    m.b((7.6, 2.4, 2.4), (8.4, 3.2, 13.6), 'trim', rot=r)
    m.b((7.2, 13.8, 7.2), (8.8, 15.4, 8.8), 'gilt', rot=r)
    m.b((6, 2.4, 6), (10, 3.2, 10), 'trim')


@piece('library_orrery', 'Brass Orrery', (3, 0, 3, 13, 16, 13), light=9, fx='MOTE', tool='pickaxe', ref='minecraft:block/beacon' if False else 'minecraft:block/lantern',
       recipe=shaped('GIG/IBI/PPP', dict(G='minecraft:gold_ingot', I='minecraft:iron_nugget', B='minecraft:glowstone', P='noctis:mournwood_planks'), 1), style='vesper')
def orrery(m):
    m.tex(glow='salon_vesper_glass')
    m.b((3, 0, 3), (13, 2, 13), 'wood')
    m.b((2.6, 2, 2.6), (13.4, 3, 13.4), 'trim')
    m.b((7, 3, 7), (9, 5, 9), 'trim')
    m.b((6.4, 5, 6.4), (9.6, 8.6, 9.6), 'glass', emit=15, shade=False)
    for ang, ax in ((0, 'h'), (0, 'x'), (0, 'z')):
        pass
    c = 7.2
    m.b((2.8, 9.2, 2.8), (13.2, 9.8, 3.4), 'trim')
    m.b((2.8, 9.2, 12.6), (13.2, 9.8, 13.2), 'trim')
    m.b((2.8, 9.2, 3.4), (3.4, 9.8, 12.6), 'trim')
    m.b((12.6, 9.2, 3.4), (13.2, 9.8, 12.6), 'trim')
    m.b((7.7, 3.2, 2.2), (8.3, 15.6, 2.8), 'gilt')
    m.b((7.7, 3.2, 13.2), (8.3, 15.6, 13.8), 'gilt')
    m.b((7.7, 15, 2.2), (8.3, 15.6, 13.8), 'gilt')
    m.b((2.2, 3.2, 7.7), (2.8, 15.6, 8.3), 'gilt')
    m.b((13.2, 3.2, 7.7), (13.8, 15.6, 8.3), 'gilt')
    m.b((2.2, 15, 7.7), (13.8, 15.6, 8.3), 'gilt')
    m.b((8, 6.6, 7.6), (12.6, 7.2, 8.4), 'trim')
    m.b((12, 6, 7.2), (13.6, 7.6, 8.8), 'globe')
    m.b((3.4, 8, 7.6), (8, 8.6, 8.4), 'trim')
    m.b((2.4, 7.6, 7.2), (3.8, 9, 8.6), 'cloth')
    m.b((7.6, 11, 3.4), (8.4, 11.6, 8), 'trim')
    m.b((7.2, 10.6, 2.6), (8.8, 12, 4), 'gilt')


@piece('library_scroll_rack', 'Scroll Rack', (0, 0, 9, 16, 16, 16), ref='minecraft:block/barrel',
       recipe=shaped('PPP/PSP/PPP', dict(P='noctis:mournwood_planks', S='minecraft:paper'), 1), style='vesper')
def scroll_rack(m):
    m.b((0, 0, 14), (16, 16, 16), 'boards')
    for x in (0, 5, 10, 15):
        m.b((x, 0, 9.5), (x + 1, 16, 16), 'wood')
    for y in (0, 5, 10, 15):
        m.b((0, y, 9.5), (16, y + 1, 16), 'wood')
    cells = {(0, 0): 'a', (1, 0): 'b', (2, 0): 'a', (0, 1): 'b', (1, 1): None, (2, 1): 'a', (0, 2): None, (1, 2): 'a', (2, 2): 'b'}
    for (i, j), kind in cells.items():
        x0, y0 = 1 + i * 5 + (.2 if i else 0), 1 + j * 5 + .2
        if kind:
            m.b((x0, y0, 7.5 if kind == 'a' else 9.8), (x0 + 3.6, y0 + 3.6, 14), 'paper')
            m.b((x0 + .2, y0 + 1.4, 7.4 if kind == 'a' else 9.7), (x0 + 3.4, y0 + 2.2, 7.7 if kind == 'a' else 10), 'cloth')


@piece('library_alchemist_shelf', "Alchemist's Shelf", (0, 0, 6, 16, 16, 16), light=7, fx='MOTE', ref='minecraft:block/brewing_stand' if False else 'minecraft:block/barrel',
       recipe=shaped('PPP/VBV/PPP', dict(P='noctis:mournwood_planks', V='minecraft:glass_bottle', B='noctis:blood_vial'), 1), style='vesper')
def alchemist_shelf(m):
    m.b((0, 0, 6), (1.5, 16, 16), 'wood')
    m.b((14.5, 0, 6), (16, 16, 16), 'wood')
    m.b((1.5, 0, 14), (14.5, 16, 16), 'boards')
    for y in (0, 5.5, 10.5, 15):
        m.b((1.5, y, 6), (14.5, y + 1, 15), 'wood')
    for i, (x, h, w) in enumerate(((2.6, 3.4, 2), (5.4, 2.6, 2.4), (8.6, 3.8, 2), (11.6, 3, 2.2))):
        c = (i % 4) * 4
        m.b((x, 1, 8.4), (x + w, 1 + h, 8.4 + w), 'vials', faces='nsew', uv={f: [c, 0, c + 4, 16] for f in 'nsew'}, emit=10)
        m.b((x + .4, 1 + h, 8.8), (x + w - .4, 2 + h, 8.4 + w - .4), 'trim')
    for i, (x, h) in enumerate(((2.8, 3), (6.4, 2.4), (10, 3.4))):
        c = ((i + 1) % 4) * 4
        m.b((x, 6.5, 8.6), (x + 2.2, 6.5 + h, 10.8), 'vials', faces='nsew', uv={f: [c, 0, c + 4, 16] for f in 'nsew'}, emit=10)
    m.b((11, 6.5, 8.5), (13.6, 8.5, 11), 'metal')
    m.b((11.4, 8.5, 8.9), (13.2, 8.8, 10.6), 'dim')
    m.b((3, 11.5, 8.5), (5, 14, 11), 'pale')
    m.b((3.4, 12, 8.2), (3.9, 12.6, 8.6), 'dim')
    m.b((4.1, 12, 8.2), (4.6, 12.6, 8.6), 'dim')
    for x in (7, 9, 11.5):
        m.b((x, 11.5, 9), (x + 1.6, 15, 10.6), 'vine')


@piece('library_map_table', 'Cartographer Table', (0, 0, 0, 16, 16, 16), ref='minecraft:block/cartography_table_top' if False else 'minecraft:block/barrel',
       recipe=shaped('MCM/PPP/P P', dict(M='minecraft:map', C='minecraft:compass', P='noctis:mournwood_planks'), 1), style='vesper')
def map_table(m):
    m.legs(.5, 15.5, .5, 15.5, 12, 2)
    m.b((0, 12, 0), (16, 14, 16), 'wood')
    m.b((1, 14, 1), (15, 14.2, 15), 'map', faces='u', uv=dict(u=[0, 0, 16, 16]))
    m.b((.5, 14, .5), (15.5, 14.6, 1), 'trim')
    m.b((.5, 14, 15), (15.5, 14.6, 15.5), 'trim')
    m.b((.5, 14, 1), (1, 14.6, 15), 'trim')
    m.b((15, 14, 1), (15.5, 14.6, 15), 'trim')
    for x, z, c in ((4, 5, 'cloth'), (9.5, 4, 'cloth'), (11, 9, 'cloth')):
        m.b((x, 14.2, z), (x + 1, 16, z + 1), 'cloth')
    m.b((4, 14.2, 10), (6.4, 14.8, 12.4), 'trim')
    m.b((4.2, 14.8, 10.2), (6.2, 15, 12.2), 'dim')
    m.b((12, 14, 12), (13.4, 15.4, 13.4), 'paper')
    m.b((12.5, 15.4, 12.5), (12.9, 16, 12.9), 'gilt', emit=15, shade=False)
