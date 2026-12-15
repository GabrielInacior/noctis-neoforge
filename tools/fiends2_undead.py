"""Undead variants of the Overworld families: Gravedigger and Swamp Ghoul (ghouls), Plague Doctor and Plague Hulk (plague dead).

    python tools/fiends2_undead.py [id ...]
    python tools/fiends2_undead.py --review DIR [id ...]
    python tools/fiends2_undead.py --size [id ...]
    python tools/fiends2_undead.py --lineup PNG [id ...]

Same contract as tools/bosses.py: box UV on 256x256, bone pivots only, linear baked keys; the idle clip carries each
rig's base pose. Seeds 1360-1369.
"""
from fiends2_common import *
from fiends2_common import main, add_pattern


# ---------------------------------------------------------------- 1. Gravedigger

def gravedigger():
    r = Rig('fiend_gravedigger', 1361)
    skin = Mat('skin', '8c9486', 'skin', stain='3a3428', dirt='3a2e20')
    skind = Mat('skind', '687064', 'skin', dirt='3a2e20')
    coat = Mat('coat', '55452f', 'tatter', rag=3, stain='241a12', dirt='2a2016')
    coatd = Mat('coatd', '382c1e', 'tatter', rag=4, stain='1a120c')
    trou = Mat('trou', '2e2a26', 'cloth', dirt='3a2a1a', stain='4a3a22')
    boot = Mat('boot', '2c2118', 'leather', dirt='5a4326', stain='5a4326')
    hat = Mat('hat', '2f2a22', 'leather', stain='4a5a28', dirt='3a3a24')
    band = Mat('band', '7a6a3a', 'leather')
    wood = Mat('wood', '7a5a34', 'wood')
    iron = Mat('iron', '70747a', 'metal', stain='4a3020')
    lamp = Mat('lamp', 'a0ff6a', 'glow')
    claw = Mat('claw', '2a2a20', 'bone', ring=2)
    eye = Mat('eye', 'a8ff5a', 'glow')
    tooth, mouth = 'd8d0a8', '1a0a0c'
    legs(r, 2.2, trou, trou, w=3, d=3, top=11, l1=5)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, boot, s * 2.2, 0, -.5, 4, 4, 5)
        r.box('shin' + k, boot, s * 2.2, 4, 0, 4, 1, 4)
    r.bone('body', (0, 11, 0))
    r.box('body', trou, 0, 9.5, .5, 7, 3, 4)
    r.box('body', coat, 0, 5.5, .5, 8, 6, 6)
    r.bone('coatB', (0, 12, 3.6), 'body')
    r.box('coatB', coatd, 0, 2, 4, 7, 10, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('flap' + k, (s * 3, 12, -2.4), 'body')
        r.box('flap' + k, coat, s * 2.4, 3, -2.6, 3, 9, 1, deco={'front': lambda F, s=s: [F.px(F.w - 1 if s > 0 else 0, j, band) for j in range(1, F.h - 3, 3)]})
    r.bone('chest', (0, 12, .5), 'body')

    def patchwork(F):
        F.rect(1, 1, 3, 3, (coatd, .3)); F.rect(1, 1, 3, 1, (band, -.5))
        for i in range(1, 4): F.px(i, 4, (band, -.2) if i % 2 else (coat, -1))
        for j in range(5, F.h - 1, 2): F.px(F.w // 2, j, (band, .4)); F.px(F.w // 2, j + 1, (band, -.8))

    def hump(F):
        for j in range(F.h):
            for i in range(F.w):
                if (i + j) % 3 == 0: F.px(i, j, (coatd, -.8))
    r.box('chest', coat, 0, 12, .5, 7, 8, 5, deco={'front': patchwork})
    r.box('chest', coat, 0, 19.5, .5, 9, 2, 6, deco={'top': lambda F: [F.px(i, j, (coatd, -.6)) for i in range(F.w) for j in range(F.h) if (i * 3 + j) % 5 == 0]})
    r.box('chest', coatd, 0, 15, 3.2, 6, 5, 3, deco={'back': hump})
    r.bone('head', (0, 19.5, -1.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, -1.4)
        F.px(1, 1, eye); F.px(F.w - 2, 1, eye); F.px(0, 1, -1.6); F.px(F.w - 1, 1, -1.6); F.px(2, 1, -.8)
        F.px(2, 2, -1.4); F.px(0, 2, -.6); F.px(F.w - 1, 2, -.6)
        F.rect(0, 3, F.w, 2, mouth)
        for i in range(F.w): F.px(i, 3, tooth if i % 2 == 0 else mouth)
        F.px(1, 4, tooth); F.px(3, 4, '3a2a22')
    r.box('head', skin, 0, 18.5, -3.5, 5, 5, 5, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, 1, -1.3), 'right': lambda F: F.rect(0, 0, F.w, 1, -1.3)})
    r.bone('hat', (0, 23, -2.5), 'head')
    r.box('hat', hat, 0, 23, -3, 11, 1, 11, deco={'top': lambda F: [F.px(i, j, (hat, -.7)) for i in range(F.w) for j in range(F.h) if (i * 2 + j * 3) % 7 == 0]})
    r.box('hat', hat, 0, 24, -3, 6, 4, 6, deco={'front': lambda F: F.px(2, 1, (hat, -1.2)), 'top': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, (hat, -.8))})
    r.box('hat', band, 0, 24, -3, 7, 1, 7, deco={'front': lambda F: F.px(F.w // 2, 0, (iron, 1.5))})
    r.bone('jaw', (0, 19, -2), 'head')
    r.box('jaw', skind, 0, 17, -4, 4, 2, 4, deco={'front': lambda F: [F.px(i, 0, tooth if i % 2 else mouth) for i in range(F.w)], 'top': lambda F: F.rect(0, 0, F.w, F.h, mouth)})
    arms(r, 5, 19.5, coat, coatd, skind, 3, 7, 7, claws=(claw, 3))
    for s, k in ((-1, 'R'), (1, 'L')): r.box('fore' + k, boot, s * 5, 3.5 + 2.5, 0, 4, 2, 4)
    # shovel in the right hand: blade down, grip near the shoulder
    r.box('handR', wood, -5, 4, -2, 1, 18, 1)
    r.box('handR', boot, -5, 21, -2, 3, 1, 1)
    r.box('handR', boot, -5, 8, -2, 1, 1, 1)
    r.box('handR', iron, -5, -2, -2, 4, 6, 1, deco={'front': lambda F: (F.rect(1, 1, F.w - 2, F.h - 2, (iron, -.6)), F.px(1, 1, (iron, 1)), F.rect(1, F.h - 2, F.w - 2, 1, (boot, 1)))})
    # lantern on a hook in the left hand
    r.bone('lantern', (5, 3.5, 0), 'handL')
    r.box('lantern', iron, 5, 1, 0, 1, 3, 1)
    r.box('lantern', iron, 5, -1, 0, 2, 1, 2)

    def pane(F):
        F.rect(0, 0, F.w, F.h, iron)
        F.rect(1, 1, F.w - 2, F.h - 2, lamp)
        F.px(1, 1, (lamp, 2)); F.px(F.w - 2, F.h - 2, (lamp, -1))
    r.box('lantern', iron, 5, -6, 0, 4, 5, 4, deco={'front': pane, 'back': pane, 'left': pane, 'right': pane})
    r.box('lantern', iron, 5, -7, 0, 2, 1, 2)
    B = r.base
    B.update({'chest': (38, 0, 0), 'head': (-44, 0, 0), 'jaw': (14, 0, 0), 'legL': (-24, 0, 0), 'legR': (-20, 0, 0), 'shinL': (30, 0, 0), 'shinR': (26, 0, 0),
              'body': (8, 0, 0), 'hat': (4, 0, 0)})
    B['armR'] = (-34, 0, -6); B['foreR'] = (-20, 0, 0); B['handR'] = (-12, 0, 0)
    B['armL'] = (-30, 0, 10); B['foreL'] = (-62, 0, 0); B['handL'] = (22, 0, 0); B['lantern'] = (66, 0, 0)
    r.spring(['coatB', 'flapL', 'flapR'], 1.8, .32, (1, 0, 1), 35)
    r.spring(['hat'], 2.4, .3, (1, 0, 1), 12)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 20)
    r.spring(['lantern'], 1.9, .22, (1, 0, 1), 40)
    r.spring(['handL'], 2.6, .35, (1, 0, 1), 15)

    def idle(t):
        sniff = pos(t, 1, 1, .5)
        return merge(breathe(t, 1.5, 9), {'jaw': (pos(t, 8, 2, .2), 0, 0), 'hat': (W(t, 2, 1, .4), 0, W(t, 2, 1, .2))},
                     {'armR': (W(t, 3, 1, .3), 0, 0), 'chest': (W(t, 1, 3, .1) * sniff, 0, 0)})
    loop(r, 'idle', 2.2, idle)

    def trudge(t):
        p = stride(t, 20, .15, 26, 4)
        p['armR'] = (W(t, 8, 1, .5), 0, 0)
        p['foreR'] = (pos(t, 8, 1, .75), 0, 0)
        p['chest'] = (W(t, 3, 2, .1), W(t, 6), W(t, 3))
        return merge(p, {'armL': (W(t, -6, 1, .5), 0, 0), 'hat': (W(t, 3, 2, .3), 0, 0)})
    loop(r, 'walk', 1.0, trudge)
    wind = {'armR': (-132, 0, -14), 'foreR': (-14, 0, 0), 'handR': (-10, 0, 0), 'chest': (-30, 0, 0), 'head': (22, 0, 0), 'armL': (-30, 0, 18),
            'legL': (-14, 0, 0), 'legR': (10, 0, 0), 'jaw': (14, 0, 0)}
    chop = {'armR': (-28, 0, -4), 'foreR': (-8, 0, 0), 'handR': (6, 0, 0), 'chest': (22, 0, 0), 'head': (-12, 0, 0), 'armL': (10, 0, 6),
            'legL': (-30, 0, 0), 'legR': (14, 0, 0), 'jaw': (-6, 0, 0)}
    once(r, 'strike', .55, [(0, {}), (.36, wind), (.56, chop), (.76, chop), (1, {})], .56)
    dig = {'chest': (42, 0, 0), 'head': (-4, 0, 0), 'armR': (-20, 0, 0), 'armL': (-30, 0, 0), 'legL': (-26, 0, 0), 'legR': (-26, 0, 0), 'shinL': (40, 0, 0), 'shinR': (40, 0, 0)}
    jab = merge(dig, {'armR': (-62, 0, -10), 'chest': (52, 0, 0)})
    rise = {'chest': (-18, 0, 0), 'head': (-22, 0, 0), 'armR': (-50, 0, -4), 'jaw': (30, 0, 0), 'hat': (-10, 0, 0)}
    once(r, 'awaken', .8, [(0, dig), (.16, jab), (.3, dig), (.44, jab), (.6, rise), (.78, shake(rise, 3, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 2. Swamp Ghoul

def swamp_ghoul():
    r = Rig('fiend_swamp_ghoul', 1362)
    skin = Mat('skin', '6f8e4e', 'skin', stain='2a3a1a', dirt='2a3a22')
    skind = Mat('skind', '4e6a3a', 'skin', dirt='1e2e1a')
    belly = Mat('belly', 'a6b078', 'skin', stain='4a5a2a')
    weed = Mat('weed', '5a5428', 'tatter', rag=4, stain='2a4a1a')
    weedd = Mat('weedd', '3e3a1e', 'tatter', rag=4, stain='2a3a18')
    moss = Mat('moss', '2e5a2c', 'hair')
    reed = Mat('reed', '8a9a44', 'wood')
    reedd = Mat('reedd', '5e7430', 'wood')
    pad = Mat('pad', '3e7a34', 'leather', grain=.8)
    web = Mat('web', '8aa860', 'membrane')
    nail = Mat('nail', '2a3022', 'bone', ring=2)
    leech = Mat('leech', '4a1020', 'ring', belly='8a3a48')
    eye = Mat('eye', 'ffe040', 'glow')
    tooth, mouth = 'd8d8a8', '1a1a10'
    legs(r, 1.6, skind, skind, w=2, d=2, top=14, l1=7)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, web, s * 1.6, 0, -2, 4, 1, 4)
        for dx in (-1.5, 1.5): r.box('shin' + k, nail, s * 1.6 + dx, 0, -3.4, 1, 1, 1)
        r.box('shin' + k, skind, s * 1.6, 1, -.5, 3, 1, 3)
        r.box('leg' + k, moss, s * 1.6, 7, 0, 3, 3, 3)
        r.box('shin' + k, moss, s * 1.6, 4, 0, 3, 2, 3)
    r.bone('body', (0, 14, 0))
    r.box('body', skind, 0, 12.5, 0, 5, 3, 3)
    for n, piv, bx in [('hemF', (0, 13, -1.8), (0, 4, -2.1, 5, 10, 1)), ('hemB', (0, 13, 1.8), (0, 3, 2.1, 6, 11, 1))]:
        r.bone(n, piv, 'body')
        r.box(n, weed, *bx)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('hem' + k, (s * 2.6, 13, 0), 'body')
        r.box('hem' + k, weedd, s * 2.9, 5, 0, 1, 8, 3)
    r.bone('chest', (0, 15, 0), 'body')

    def ribs(F):
        c = F.w // 2
        for j in range(1, F.h - 2, 2):
            for i in range(F.w):
                if i != c: F.px(i, j, (skind, -1.2))
        F.rect(c, 0, 1, F.h, (belly, .3))

    def gills(F):
        for j in range(0, F.h, 2):
            for i in range(F.w):
                if i % 2 == 0: F.px(i, j, (skind, -1.4))
    r.box('chest', skin, 0, 15, 0, 6, 9, 4, deco={'front': ribs, 'left': gills, 'right': gills})
    r.box('chest', belly, 0, 15, -.6, 4, 5, 3, deco={'front': lambda F: [F.px(i, j, (belly, -.7 if j % 2 else .4)) for i in range(F.w) for j in range(F.h)]})
    r.box('chest', skind, 0, 23, .3, 8, 1, 5)
    # reed cloak and shoulder tufts
    r.bone('reedsB', (0, 23, 2.8), 'chest')
    for x, h, top in ((-3, 13, 0), (-1.5, 16, 1), (0, 14, 0), (1.5, 17, 1), (3, 12, 0)):
        r.box('reedsB', reed if top else reedd, x, 23 - h, 3, 1, h, 1)
    for x, h in ((-3.5, 5), (2.5, 7), (-1.5, 4)):
        r.box('chest', reedd, x, 23.5, 2, 1, h, 1)
    r.bone('head', (0, 24, -.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (skind, -.4))
        F.px(0, 1, eye); F.px(1, 1, eye); F.px(0, 2, (eye, -.8)); F.px(1, 2, (skind, -1.4)); F.px(F.w - 1, 1, eye); F.px(F.w - 2, 1, eye); F.px(F.w - 1, 2, (eye, -.8)); F.px(F.w - 2, 2, (skind, -1.4)); F.px(2, 1, (skind, -1.2))
        F.px(2, 2, (skind, -1.8))
        F.rect(0, 3, F.w, 2, mouth)
        for i in range(F.w): F.px(i, 3, tooth if i % 2 == 0 else mouth)
        F.px(0, 4, tooth); F.px(F.w - 1, 4, tooth)
    r.box('head', skin, 0, 24, -1.5, 5, 5, 5, deco={'front': face, 'left': lambda F: [F.px(0, j, (skind, -1.3)) for j in range(1, F.h - 1, 2)], 'right': lambda F: [F.px(F.w - 1, j, (skind, -1.3)) for j in range(1, F.h - 1, 2)]})
    r.box('head', pad, 0, 29, -1.5, 6, 1, 6, deco={'top': lambda F: (F.rect(0, 0, 1, 2, None) if False else [F.px(F.w // 2, j, (pad, -1.2)) for j in range(F.h // 2)])})
    r.box('head', Mat('bloom', 'e890b8', 'skin'), 1, 30, -1, 2, 1, 2)
    r.box('head', Mat('bloomc', 'ffe080', 'skin'), 1.5, 30.5, -.5, 1, 1, 1)
    for s in (-1, 1):
        r.box('head', leech, s * 2, 21, -1.2, 1, 3, 1)
    r.box('head', leech, 1, 22.5, 1.4, 1, 2, 1)
    r.bone('jaw', (0, 24.5, -1.5), 'head')
    r.box('jaw', skind, 0, 22.5, -3.5, 4, 2, 4, deco={'front': lambda F: [F.px(i, 0, tooth if i % 2 else mouth) for i in range(F.w)], 'top': lambda F: F.rect(0, 0, F.w, F.h, mouth)})
    r.bone('moss', (0, 28.5, 1), 'head')
    r.box('moss', moss, 0, 20, 1.5, 6, 8, 1)
    r.box('moss', moss, 0, 17, 1.5, 4, 3, 1)
    for s in (-1, 1): r.box('moss', moss, s * 3, 21, -1, 1, 7, 3)
    arms(r, 4, 23, skin, skind, skind, 2, 9, 9, d=2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('arm' + k, weedd, s * 4, 20, 0, 3, 3, 3)
        for dx in (-1, 0, 1):
            r.box('hand' + k, skind, s * 4 + dx, 1, -.5, 1, 4, 1)
            r.box('hand' + k, nail, s * 4 + dx, -1, -.5, 1, 2, 1)
        r.box('hand' + k, web, s * 4, 1, .5, 3, 3, 1)
    B = r.base
    B.update({'chest': (36, 0, 0), 'head': (-40, 0, 0), 'jaw': (12, 0, 0), 'legL': (-14, 0, 0), 'legR': (-10, 0, 0), 'shinL': (20, 0, 0), 'shinR': (16, 0, 0),
              'reedsB': (14, 0, 0), 'moss': (12, 0, 0), 'hemB': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-44, 0, 12)); B['fore' + k] = (-30, 0, 0); B['hand' + k] = (-16, 0, 0)
    r.spring(['reedsB', 'moss', 'hemF', 'hemB', 'hemL', 'hemR'], 1.7, .3, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 2.6, .3, (1, 0, 1), 28)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 22)

    def idle(t):
        sway = W(t, 1, 1, .1)
        return merge(breathe(t, 1.6, 10), {'jaw': (pos(t, 9, 2, .2), 0, 0), 'chest': (0, sway * 2.5, 0), 'head': (0, 0, W(t, 3, 1, .5))},
                     sides('hand', (W(t, 12, 2, .1), 0, 0)), sides('fore', (W(t, 5, 1, .3), 0, 0)))
    loop(r, 'idle', 2.6, idle)

    def wade(t):
        p = stride(t, 18, .3, 30, 5)
        return merge(p, sides('hand', (W(t, 10, 2, .1), 0, 0)), {'reedsB': (W(t, 5, 2, .2), 0, 0), 'chest': (0, W(t, 7), W(t, 3))})
    loop(r, 'walk', 1.2, wade)
    lunge = merge(sides('arm', (-110, 0, 24)), sides('fore', (-30, 0, 0)), sides('hand', (24, 0, 0)), {'chest': (-22, 0, 0), 'head': (10, 0, 0), 'jaw': (40, 0, 0), 'legL': (-16, 0, 0)})
    grab = merge(sides('arm', (-62, 0, -18)), sides('fore', (-18, 0, 0)), sides('hand', (-32, 0, 0)), {'chest': (22, 0, 0), 'head': (-14, 0, 0), 'jaw': (-6, 0, 0),
                                                                                                            'legL': (-30, 0, 0), 'legR': (14, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, lunge), (.54, grab), (.74, grab), (1, {})], .54)
    sunk = merge({'chest': (50, 0, 0), 'head': (24, 0, 0), 'jaw': (0, 0, 0)}, sides('arm', (30, 0, 0)), sides('fore', (20, 0, 0)), sides('leg', (-30, 0, 0)), sides('shin', (46, 0, 0)))
    rear = merge({'chest': (-24, 0, 0), 'head': (-30, 0, 0), 'jaw': (44, 0, 0)}, sides('arm', (-70, 0, 44)), sides('hand', (30, 0, 0)))
    once(r, 'awaken', .8, [(0, sunk), (.22, shake(sunk, 5, 1)), (.58, rear), (.78, shake(rear, 4, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Plague Doctor

def plague_doctor():
    r = Rig('fiend_plague_doctor', 1363)
    coat = Mat('coat', '3c362e', 'leather', stain='5a8a22', dirt='3a3a1a')
    coatd = Mat('coatd', '27231f', 'leather', stain='4a7a1c')
    mask = Mat('mask', '6a5236', 'leather', stain='2a3a14', dirt='3a2a16')
    maskd = Mat('maskd', '4a3826', 'leather')
    brass = Mat('brass', 'b08a3a', 'gold')
    glove = Mat('glove', '1c1a1a', 'leather')
    hat = Mat('hat', '221f1d', 'leather', stain='3a5a1a')
    band = Mat('band', '5a1a1a', 'leather')
    wood = Mat('wood', '3a2a1c', 'wood')
    iron = Mat('iron', '5a5e62', 'metal', stain='3a2a14')
    shirt = Mat('shirt', '9a9478', 'tatter', rag=2, stain='4a5a1a')
    boot = Mat('boot', '1e1a18', 'leather')
    lens = Mat('lens', '9aff5a', 'glow')
    fume = Mat('fume', '84c84a', 'glow')
    legs(r, 1.6, coatd, boot, w=2, d=2, top=14, l1=6)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('shin' + k, boot, s * 1.6, 0, -.5, 3, 2, 4)
    r.bone('body', (0, 14, 0))
    r.box('body', coatd, 0, 12.5, 0, 6, 3, 4)
    r.box('body', brass, 0, 13.5, 0, 7, 1, 5, deco={'front': lambda F: F.px(F.w // 2, 0, (brass, 2))})
    r.bone('coatB', (0, 14, 2.4), 'body')
    r.box('coatB', coat, 0, 1, 2.7, 7, 13, 1, deco={'back': lambda F: [F.px(F.w // 2, j, (coatd, -.8)) for j in range(F.h)]})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('coat' + k, (s * 3.3, 14, 0), 'body')
        r.box('coat' + k, coat, s * 3.7, 2, 0, 1, 12, 5, deco={'left': lambda F: [F.px(i, F.h - 2, (coatd, -1)) for i in range(F.w)]})
        r.bone('lap' + k, (s * 2, 14, -2.4), 'body')
        r.box('lap' + k, coatd, s * 1.6, 3, -2.7, 3, 11, 1, deco={'front': lambda F, s=s: [F.px(F.w - 1 if s > 0 else 0, j, brass) for j in range(1, F.h - 1, 3)]})
    r.bone('chest', (0, 14.5, 0), 'body')

    def buttons(F):
        c = F.w // 2
        for j in range(1, F.h - 1, 3):
            F.px(c, j, (brass, 1.5)); F.px(c - 1, j + 1, (coat, -1.2))
        for j in (2, 6): F.px(1, j, (coat, -.6))
    r.box('chest', coat, 0, 14.5, 0, 7, 9, 4, deco={'front': buttons})
    r.box('chest', coat, 0, 22.5, .2, 9, 2, 5, deco={'top': lambda F: [F.px(i, j, (coatd, -.8)) for i in range(F.w) for j in range(F.h) if (i + 2 * j) % 5 == 0]})
    r.box('chest', shirt, 0, 22, -1.8, 3, 2, 1)
    r.bone('hoodB', (0, 25, 2.5), 'chest')
    r.box('hoodB', coatd, 0, 18, 2.9, 5, 7, 1)
    r.bone('head', (0, 24, 0), 'chest')

    def mask_face(F):
        F.rect(0, 0, F.w, 1, (maskd, -.4))
        for a in (0, 4):
            F.px(a, 2, brass); F.px(a + 1, 2, brass); F.px(a, 3, lens); F.px(a + 1, 3, (lens, -1)); F.px(a, 1, (brass, -.5)); F.px(a + 1, 1, (maskd, -1))
            F.px(a, 4, (brass, -1)); F.px(a + 1, 4, brass)
            F.px(a, 3, (lens, 1.4))
        F.px(2, 3, (mask, -1)); F.px(3, 3, (mask, -1))
        F.px(2, 1, (maskd, -1.4)); F.px(3, 1, (maskd, -1.4))
    r.box('head', mask, 0, 24, 0, 6, 6, 5, deco={'front': mask_face, 'left': lambda F: [F.px(i, 3, (maskd, -1)) for i in range(F.w)], 'right': lambda F: [F.px(i, 3, (maskd, -1)) for i in range(F.w)]})
    r.bone('beak', (0, 26, -2.5), 'head')
    r.box('beak', mask, 0, 23.5, -5.5, 3, 4, 3, deco={'front': lambda F: (F.px(F.w // 2, F.h - 1, (maskd, -1.6)), F.px(0, 0, (mask, 1)))})
    r.box('beak', maskd, 0, 22.5, -8, 2, 3, 3, deco={'front': lambda F: F.px(0, F.h - 1, (maskd, -1.4))})
    r.box('beak', maskd, 0, 21, -9.5, 2, 2, 2)
    r.box('beak', maskd, 0, 20, -10, 1, 2, 1)
    r.bone('hat', (0, 29.5, 0), 'head')
    r.box('hat', hat, 0, 29.5, 0, 12, 1, 12, deco={'top': lambda F: [F.px(i, j, (hat, -.8)) for i in range(F.w) for j in range(F.h) if (i * 3 + j) % 7 == 0]})
    r.box('hat', hat, 0, 30.5, 0, 7, 4, 7, deco={'top': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, (hat, -.6))})
    r.box('hat', band, 0, 30.5, 0, 8, 1, 8, deco={'front': lambda F: F.rect(F.w // 2 - 1, 0, 2, 1, brass)})
    arms(r, 4.6, 23, coat, coatd, glove, 2, 6, 6, d=3)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('fore' + k, glove, s * 4.6, 11.5, 0, 3, 3, 3)
    # cane in the right hand
    r.box('handR', wood, -4.6, -9, 0, 1, 19, 1)
    r.box('handR', brass, -4.6, 9.5, 0, 3, 2, 3, deco={'top': lambda F: F.px(1, 1, (brass, 2))})
    # censer on a chain in the left hand
    r.bone('censer', (4.6, 5, 0), 'handL')
    r.box('censer', iron, 4.6, 0, 0, 1, 5, 1)
    r.box('censer', iron, 4.6, -4, 0, 5, 4, 5)

    def vents(F):
        F.rect(0, 0, F.w, F.h, iron)
        for i in range(1, F.w - 1, 2): F.rect(i, 1, 1, F.h - 2, fume)
    r.box('censer', iron, 4.6, -3, 0, 4, 3, 4, deco={'front': vents, 'back': vents, 'left': vents, 'right': vents})
    r.box('censer', iron, 4.6, -5, 0, 3, 1, 3)
    r.bone('fume1', (4.6, 0, 0), 'censer')
    r.box('fume1', fume, 4.6, 0, 0, 2, 2, 2)
    r.bone('fume2', (4.6, 2, 0), 'fume1')
    r.box('fume2', fume, 5, 2, .5, 2, 2, 2)
    r.bone('fume3', (5, 4, .5), 'fume2')
    r.box('fume3', fume, 4.4, 4, 0, 1, 1, 1)
    B = r.base
    B.update({'chest': (10, 0, 0), 'head': (-14, 0, 0), 'legL': (-6, 0, 0), 'legR': (-4, 0, 0), 'shinL': (6, 0, 0), 'shinR': (5, 0, 0), 'beak': (6, 0, 0), 'hat': (4, 0, 0)})
    B['armR'] = (-30, 0, -10); B['foreR'] = (-30, 0, 0); B['handR'] = (-14, 0, 0)
    B['armL'] = (-14, 0, 14); B['foreL'] = (-54, 0, 0); B['handL'] = (4, 0, 0); B['censer'] = (60, 0, 0)
    r.spring(['coatB', 'coatL', 'coatR', 'lapL', 'lapR', 'hoodB'], 1.7, .32, (1, 0, 1), 32)
    r.spring(['hat'], 2.4, .3, (1, 0, 1), 10)
    r.spring(['censer'], 1.7, .2, (1, 0, 1), 45)
    r.spring(['fume1', 'fume2', 'fume3'], 2.2, .25, (1, 0, 1), 40)
    r.spring(['handL', 'handR'], 2.8, .35, (1, 0, 1), 15)

    def idle(t):
        peer = W(t, 1, 1, .2)
        return merge(breathe(t, 1.2, 10), {'head': (W(t, -2, 2, .3), W(t, 18, 1, .1), 0), 'beak': (pos(t, 4, 2, .5), 0, 0), 'censer': (W(t, 4, 1, .6), 0, W(t, 6, 1, .1)),
                                          'fume1': (W(t, 10, 2), 0, W(t, 12, 1, .3)), 'fume2': (W(t, 14, 2, .2), 0, W(t, 14, 1, .5))}, {'armL': (peer * 2, 0, 0)})
    loop(r, 'idle', 2.6, idle)

    def stalk(t):
        p = stride(t, 17, .25, 22, 4)
        p['armR'] = (W(t, -9, 1, .5) * .5, 0, 0)
        p['armL'] = (W(t, 5, 1, .5), 0, 0)
        return merge(p, {'chest': (W(t, 2, 2, .1), W(t, 5), 0), 'head': (W(t, -2, 2, .2), W(t, -4), 0), 'beak': (0, 0, 0)})
    loop(r, 'walk', 1.1, stalk)
    cast = {'armL': (-120, 0, 36), 'foreL': (-30, 0, 0), 'handL': (-20, 0, 0), 'armR': (-40, 0, -20), 'foreR': (-40, 0, 0), 'chest': (-16, 0, 0), 'head': (-12, 0, 0), 'legL': (-12, 0, 0),
            'beak': (-6, 0, 0)}
    fling = {'armL': (-35, 0, 6), 'foreL': (-12, 0, 0), 'handL': (-30, 0, 0), 'armR': (-100, 0, -20), 'foreR': (-6, 0, 0), 'chest': (20, 0, 0), 'head': (6, 0, 0), 'legL': (-24, 0, 0), 'legR': (10, 0, 0)}
    once(r, 'strike', .6, [(0, {}), (.36, cast), (.56, fling), (.76, fling), (1, {})], .56)
    bow = {'chest': (34, 0, 0), 'head': (12, 0, 0), 'armL': (-40, 0, 6), 'armR': (-40, 0, -6), 'foreL': (-30, 0, 0), 'foreR': (-30, 0, 0), 'legL': (-26, 0, 0), 'legR': (-22, 0, 0), 'shinL': (40, 0, 0), 'shinR': (36, 0, 0)}
    reveal = {'chest': (-18, 0, 0), 'head': (-30, 0, 0), 'armL': (-90, 0, 50), 'armR': (-40, 0, -30), 'foreL': (-20, 0, 0)}
    once(r, 'awaken', .8, [(0, bow), (.3, shake(bow, 3, 1)), (.6, reveal), (.8, shake(reveal, 3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 4. Plague Hulk

def plague_hulk():
    r = Rig('fiend_plague_hulk', 1364)
    skin = Mat('skin', '8c9462', 'skin', stain='4a4a1e', dirt='3a3a20')
    skind = Mat('skind', '5e6a42', 'skin', dirt='2a2e1a')
    bloat = Mat('bloat', 'a2a678', 'skin', stain='6a5a30')
    wrap = Mat('wrap', '9c8e6c', 'tatter', rag=3, stain='5a4a20', dirt='4a3a1a')
    wrapd = Mat('wrapd', '5e5240', 'tatter', rag=4, stain='3a3018')
    boil = Mat('boil', 'd2d66a', 'skin')
    pus = Mat('pus', 'd8ff60', 'glow')
    rust = Mat('rust', '8a4a24', 'metal', stain='4a2010', dirt='3a2010')
    chain = Mat('chain', '5a5a5e', 'chain')
    bell = Mat('bell', 'a8742e', 'gold', stain='4a5a30')
    eye = Mat('eye', 'e8ff60', 'glow')
    claw = Mat('claw', '2a2a20', 'bone', ring=2)
    mouth, tooth = '1c0c0c', 'c8c090'
    SH = 30
    legs(r, 4.5, wrapd, skind, w=5, d=5, top=14, l1=7)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, skind, s * 4.5, 0, -1, 6, 2, 7)
        for dx in (-1.8, 0, 1.8): r.box('shin' + k, claw, s * 4.5 + dx, 0, -4.5, 1, 1, 1)
        r.box('leg' + k, wrap, s * 4.5, 8, 0, 6, 2, 6)
    r.bone('body', (0, 14, 0))
    r.box('body', wrapd, 0, 12, 0, 12, 4, 8)
    r.bone('belly', (0, 18, -1), 'body')

    def sag(F):
        c, m = F.w // 2, F.h // 2
        for i in range(F.w):
            for j in range(F.h):
                if abs(i - c) + abs(j - m) in (6, 7) and (i + j) % 3 == 0: F.px(i, j, (bloat, -1.8))
        for j in range(1, F.h - 1, 3): F.px(1, j, 1.2); F.px(F.w - 2, j + 1, 1)
        F.px(c, m, (bloat, -2)); F.px(c, m + 1, (bloat, -1.5))
        for j in range(2, F.h - 2, 4): F.px(c - 2, j, (skind, -1)); F.px(c - 1, j + 1, (skind, -1.4))
        for a, b in ((c - 4, m - 3), (c + 3, m + 2)):
            F.rect(a - 1, b - 1, 4, 4, (skind, -1.6)); F.rect(a, b, 2, 2, pus); F.px(a, b, (pus, 1.5)); F.px(a + 1, b + 1, (pus, -.6))

    def boil_face(F):
        F.rect(0, 0, F.w, F.h, (boil, .3))
        F.rect(F.w // 2, F.h // 2, 1, 1, pus)
        F.px(0, 0, (boil, 1.5)); F.px(F.w - 1, F.h - 1, (boil, -1.6))
    belly_boils = {k: boil_face for k in ('front', 'left', 'right', 'back', 'top')}
    r.box('belly', bloat, 0, 7, -2, 16, 13, 12, deco={'front': sag, 'left': sag, 'right': sag})
    r.box('belly', bloat, 0, 4, -2.5, 12, 3, 10, deco={'front': sag})
    r.box('belly', wrap, 0, 11, -2, 17, 2, 13)
    for x, y, z in ((-4, 15, -8.6), (4.5, 9, -8.6), (-1, 8, -8.6)): r.box('belly', boil, x, y, z, 2, 2, 2, deco=belly_boils)
    for s in (-1, 1): r.box('belly', boil, s * 8.4, 13, -2, 2, 2, 2, deco=belly_boils)
    r.bone('tailF', (3, 12, -8.8), 'belly')
    r.box('tailF', wrapd, 3, 3, -8.9, 2, 9, 1)
    r.bone('tailF2', (-5, 11, -8.8), 'belly')
    r.box('tailF2', wrap, -5, 5, -8.9, 2, 6, 1)
    r.bone('chest', (0, 19, 2), 'body')

    def chest_boils(F):
        for i, j in ((2, 2), (8, 4), (5, 8), (11, 1), (3, 9)):
            if i < F.w - 1 and j < F.h - 1:
                F.px(i, j, (boil, 1)); F.px(i + 1, j, (boil, .2)); F.px(i, j + 1, (boil, -1.2))
        F.px(5, 4, pus); F.px(9, 7, pus)
    r.box('chest', skin, 0, 18, 2, 14, 12, 9, deco={'front': chest_boils, 'back': chest_boils, 'right': chest_boils})
    r.box('chest', wrap, 0, 23, 2, 15, 3, 10, deco={'front': lambda F: [F.px(i, j, (wrapd, -1)) for i in range(0, F.w, 3) for j in range(F.h)]})
    r.box('chest', skind, 0, 27, 4.5, 8, 5, 5, deco={'back': chest_boils})
    for x, y, z in ((-5, 27, -3.2), (5.5, 20, -3.2)): r.box('chest', boil, x, y, z, 2, 2, 2, deco=belly_boils)
    r.box('chest', boil, 5, 31, 3, 3, 2, 3, deco=belly_boils)
    r.bone('tailC', (-3, 23, -2.7), 'chest')
    r.box('tailC', wrap, -3, 12, -2.8, 2, 11, 1)
    r.bone('head', (0, SH + 1.5, -2), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (skind, -.5))
        F.rect(0, 1, 3, 2, wrap); F.px(1, 2, (wrapd, -.5)); F.px(F.w - 2, 1, eye); F.px(F.w - 2, 2, (eye, -.5)); F.px(F.w - 1, 1, (skind, -1.5))
        F.rect(0, F.h - 2, F.w, 2, mouth)
        for i in range(F.w): F.px(i, F.h - 2, tooth if i % 2 == 0 else mouth)
    r.box('head', skin, 0, SH + 1.5, -4.5, 6, 5, 5, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, 1, -1), 'right': lambda F: F.rect(0, 0, F.w, 1, -1)})
    r.box('head', wrap, 0, SH + 4, -4.5, 7, 2, 6)
    r.bone('jaw', (0, SH + 2, -3.5), 'head')
    r.box('jaw', skind, 0, SH - .5, -6, 5, 2, 4, deco={'front': lambda F: [F.px(i, 0, tooth if i % 2 else mouth) for i in range(F.w)], 'top': lambda F: F.rect(0, 0, F.w, F.h, mouth)})
    r.bone('rag', (0, SH + 6, -1), 'head')
    r.box('rag', wrapd, 0, SH - 3, -.8, 6, 9, 1)
    for s, k, w, l1, l2, hw in ((1, 'L', 5, 8, 8, 5), (-1, 'R', 8, 9, 9, 9)):
        x = s * (9.5 if k == 'L' else 11)
        r.bone('arm' + k, (x, SH, 2), 'chest')
        r.box('arm' + k, skin, x, SH - l1, 2, w, l1, w, deco={'front': chest_boils, 'back': chest_boils} if k == 'R' else None)
        r.box('arm' + k, wrap, x, SH - l1, 2, w + 1, 3, w + 1)
        r.bone('fore' + k, (x, SH - l1 + .5, 2), 'arm' + k)
        r.box('fore' + k, skind, x, SH - l1 - l2, 2, w, l2, w, deco={'front': chest_boils} if k == 'R' else None)
        r.box('fore' + k, wrap, x, SH - l1 - 5, 2, w + 1, 4, w + 1)
        r.bone('hand' + k, (x, SH - l1 - l2 + .5, 2), 'fore' + k)
        hh = int(hw / 2) + 2
        r.box('hand' + k, skind, x, SH - l1 - l2 - hh + .5, 2, hw, hh, hw)
        for dx in ([-1.5, 0, 1.5] if k == 'L' else [-3, -1, 1, 3]): r.box('hand' + k, claw, x + dx, SH - l1 - l2 - hh - 1.5, 2 - hw / 2 + .5, 1, 2, 1)
    hy = SH - 18 - 6 + .5 - 1.5
    r.bone('chain1', (-11, hy + 3, 2), 'handR')
    r.box('chain1', chain, -11, hy - .5, 2, 1, 3, 1)
    r.bone('bell', (-11, hy - .5, 2), 'chain1')

    def bellface(F):
        F.rect(0, 0, F.w, F.h, rust)
        for j in range(1, F.h - 1, 3): F.rect(0, j, F.w, 1, (rust, -1.2))
        F.px(1, 1, (bell, 1)); F.px(F.w - 2, F.h - 2, (bell, -.4)); F.px(F.w // 2, 0, (bell, .8))
    r.box('bell', rust, -11, hy - 6.5, 2, 8, 6, 8, deco={'front': bellface, 'back': bellface, 'left': bellface, 'right': bellface})
    r.box('bell', bell, -11, hy - 7.5, 2, 10, 1, 10)
    r.box('bell', rust, -11, hy - .5, 2, 3, 1, 3)
    r.box('bell', chain, -11, hy - 9.5, 2, 1, 2, 1)
    B = r.base
    B.update({'chest': (20, 0, 0), 'head': (-24, 0, 0), 'jaw': (14, 0, 0), 'belly': (-8, 0, 0), 'body': (6, 0, 0), 'legL': (-12, 0, 0), 'legR': (-8, 0, 0),
              'shinL': (16, 0, 0), 'shinR': (12, 0, 0)})
    B['armL'] = (-24, 0, 12); B['foreL'] = (-24, 0, 0); B['handL'] = (-10, 0, 0)
    B['armR'] = (-6, 0, -10); B['foreR'] = (-10, 0, 0); B['handR'] = (-8, 0, 0); B['chain1'] = (24, 0, 0)
    r.spring(['belly'], 2, .14, (1, 0, 1), 16)
    r.spring(['rag', 'tailF', 'tailF2', 'tailC'], 1.7, .3, (1, 0, 1), 30)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 22)
    r.spring(['chain1', 'bell'], 1.5, .22, (1, 0, 1), 40)
    r.spring(['handL', 'handR'], 2.2, .28, (1, 0, 1), 18)

    def idle(t):
        return merge(breathe(t, 2.4, 6), {'belly': (W(t, 4), 0, W(t, 2, 2, .2)), 'jaw': (pos(t, 7, 1, .2), 0, 0), 'head': (0, 0, W(t, 5, 1, .4)), 'bell': (W(t, 3, 1, .5), 0, W(t, 5, 1, .2))})
    loop(r, 'idle', 3.0, idle)

    def lumber(t):
        p = stride(t, 15, .35, 18, 5)
        p['body'] = (0, W(t, -6), W(t, 7))
        return merge(p, {'belly': (W(t, 6, 2, .1), 0, W(t, 3)), 'armR': (W(t, 8, 1, .5) * .5, 0, 0), 'bell': (W(t, 8, 2, .25), 0, 0), 'chest': (W(t, 2, 2, .1), W(t, 8), W(t, 4))})
    loop(r, 'walk', 1.5, lumber)
    heave = {'chest': (-18, 0, 0), 'head': (-14, 0, 0), 'armR': (-150, 0, -14), 'foreR': (-20, 0, 0), 'armL': (-60, 0, 20), 'belly': (-8, 0, 0), 'body': (-4, 0, 0), 'jaw': (24, 0, 0)}
    slam = {'chest': (30, 0, 0), 'head': (12, 0, 0), 'armR': (-36, 0, -6), 'foreR': (-8, 0, 0), 'armL': (-20, 0, 10), 'belly': (12, 0, 0), 'body': (8, 0, 0), 'legL': (-22, 0, 0), 'legR': (10, 0, 0), 'jaw': (-6, 0, 0)}
    once(r, 'strike', .6, [(0, {}), (.4, heave), (.58, slam), (.78, slam), (1, {})], .58)
    slump = {'chest': (44, 0, 0), 'head': (24, 0, 0), 'armL': (30, 0, 6), 'armR': (24, 0, -6), 'belly': (12, 0, 0), 'legL': (-16, 0, 0), 'legR': (-16, 0, 0), 'shinL': (26, 0, 0), 'shinR': (26, 0, 0)}
    roar = {'chest': (-24, 0, 0), 'head': (-34, 0, 0), 'jaw': (40, 0, 0), 'armR': (-60, 0, -30), 'armL': (-70, 0, 36), 'belly': (-12, 0, 0)}
    once(r, 'awaken', .9, [(0, slump), (.3, shake(slump, 4, 2)), (.62, roar), (.82, shake(roar, 3, 1)), (1, {})])
    return r


RIGS = [gravedigger, swamp_ghoul, plague_doctor, plague_hulk]
NAMES = ['Gravedigger', 'Swamp Ghoul', 'Plague Doctor', 'Plague Hulk']

if __name__ == '__main__':
    main(sys.modules[__name__])
