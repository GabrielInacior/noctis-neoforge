"""Second roster, kin group: Overworld variants of the Feral Vampire and the Wild Werewolf.

    feral_scout, feral_brute, vampire_matriarch      (vampire family)
    young_werewolf, scarred_werewolf, packlord_werewolf  (werewolf family)

See tools/fiends2_common.py for the command line (build, --review, --size, --lineup).
"""
import sys
from fiends2_common import *
from fiends2_common import main, build, review, lineup, extent, add_pattern, export_rig


# ---------------------------------------------------------------- shared limb builders


def dleg(r, x, top, th, hk, mt, mh, claw, tw, td, hw, fw, fd, paw, nclaw=3, z0=1, parent=None):
    """Digitigrade wolf leg: thigh, hock and foot with an oversized paw. The foot ends on the ground (y 0)."""
    bottom = top - th - hk + 1
    for s, k in ((-1, 'R'), (1, 'L')):
        X = s * (x + .2)
        r.bone('leg' + k, (s * x, top, z0), parent)
        r.box('leg' + k, mt, X, top - th, z0 - 1, tw, th, td)
        r.bone('hock' + k, (X, top - th + .5, z0 + 1), 'leg' + k)
        r.box('hock' + k, mh, X, bottom, z0 + 1.5, hw, hk, hw)
        r.bone('foot' + k, (X, bottom + .5, z0 + 2), 'hock' + k)
        r.box('foot' + k, mh, X, 0, z0 + .5, fw, int(bottom) + 1, fd)
        r.box('foot' + k, mh, X, 0, z0 - 1.5, paw, 1, paw)
        step = paw / nclaw
        for n in range(nclaw):
            r.box('foot' + k, claw, X - paw / 2 + step * (n + .5) if nclaw > 1 else X, 0, z0 - 1.5 - paw / 2 - .5, 1, 1, 1)


def wtail(r, mats, base_y, base_z, w, d, n=3, parent='body'):
    """A tail of n segments hanging behind the hips; returns the bone names."""
    names = []
    prev = parent
    for k in range(n):
        name = 'tail' if k == 0 else 'tail%d' % (k + 1)
        ww = max(1, w - (1 if k >= n - 1 and w > 2 else 0) - (1 if k >= n - 2 and w > 4 else 0))
        z = base_z + k * d
        r.bone(name, (0, base_y, z), prev)
        r.box(name, mats[min(k, len(mats) - 1)], 0, base_y - ww / 2, z + d / 2, ww, ww, d)
        names.append(name)
        prev = name
    return names


def eyes_two(F, eye, a, b, y):
    F.px(a, y, eye)
    F.px(b, y, eye)


# ================================================================ vampires
# ---------------------------------------------------------------- K1. Feral Scout

def feral_scout():
    r = Rig('fiend_feral_scout', 1351)
    skin = Mat('skin', 'c8c4d0', 'skin', stain='3a1a22')
    skind = Mat('skind', '8a8698', 'skin')
    cloak = Mat('cloak', '54404a', 'tatter', rag=4, stain='1c0a10')
    cloakd = Mat('cloakd', '3a2a34', 'tatter', rag=5)
    trou = Mat('trou', '2c2428', 'tatter', rag=3)
    wrap = Mat('wrap', '6a5444', 'leather', stain='2a1008')
    claw = Mat('claw', 'd8ccc0', 'bone', ring=2)
    eye = Mat('eye', 'ff2030', 'glow')
    fang, mouth, blood, shadow = 'f4f0e8', '2a0408', '7a0a18', '120a10'
    legs(r, 1.6, trou, skind, w=2, d=2, top=11, l1=5, foot=Mat('foot', 'a8a4b4', 'skin'))
    for s, k in ((-1, 'R'), (1, 'L')):
        for dx in (-.5, .5): r.box('shin' + k, claw, s * 1.6 + dx, 0, -2.5, 1, 1, 1)
        r.box('shin' + k, wrap, s * 1.6, 2.5, 0, 3, 1, 3)
    r.bone('body', (0, 11, 0))
    r.box('body', trou, 0, 9.5, 0, 5, 3, 3)
    r.box('body', wrap, 0, 11.5, 0, 6, 1, 4)
    r.bone('chest', (0, 12, 0), 'body')

    def ribs(F):
        c = F.w // 2
        for j in range(1, F.h - 1, 2):
            for i in range(F.w):
                if i != c: F.px(i, j, (skind, -1.2))
        F.rect(c, 0, 1, F.h, -.4)
    r.box('chest', skin, 0, 12, 0, 5, 8, 3, deco={'front': ribs})
    r.box('chest', cloak, 0, 18.5, .4, 8, 3, 5)
    r.bone('cloakB', (0, 21, 2.5), 'chest')
    r.box('cloakB', cloak, 0, 8, 3, 7, 13, 1)
    r.bone('cloakB2', (0, 8, 3), 'cloakB')
    r.box('cloakB2', cloakd, 0, 2, 3, 6, 6, 1)
    r.bone('head', (0, 20.5, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (cloakd, -1.5))
        F.px(0, 1, (skind, -1.2)); F.px(4, 1, (skind, -1.2)); F.px(2, 1, (skind, -1.6))
        F.px(1, 1, eye); F.px(3, 1, eye)
        F.px(2, 2, (skind, -1.2)); F.px(0, 2, (skind, -1.4)); F.px(4, 2, (skind, -1.4))
        F.rect(1, 3, 3, 1, mouth); F.px(1, 3, fang); F.px(3, 3, fang)
        F.px(1, 4, fang); F.px(3, 4, fang); F.px(2, 4, blood); F.px(0, 4, (skind, -.8)); F.px(4, 4, (skind, -.8))
    r.box('head', skin, 0, 20.5, 0, 5, 5, 5, deco={'front': face})
    r.box('head', cloakd, 0, 25.5, .5, 7, 2, 7)
    r.box('head', cloakd, 0, 20.5, 3, 7, 7, 1)
    r.box('head', cloakd, 0, 25.5, -3, 7, 1, 1)
    for s in (-1, 1): r.box('head', cloak, s * 3, 20.5, .5, 1, 6, 6)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2, 26.5, 0), 'head')
        r.box('ear' + k, skind, s * 2.5, 26.5, 0, 3, 5, 1, deco={'front': lambda F: (F.rect(0, 1, F.w, F.h - 1, (skind, -1.2)), F.px(0, 0, None) if F.w > 1 else None)})
    arms(r, 4.5, 19.5, cloak, skin, skind, 2, 7, 7, claws=(claw, 4))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('fore' + k, wrap, s * 4.5, 8.5, 0, 3, 2, 3)
        r.box('arm' + k, cloak, s * 4.7, 13, 0, 3, 3, 3)
    B = r.base
    B.update({'chest': (32, 0, 0), 'head': (-34, 0, 4), 'legL': (-26, 0, 0), 'legR': (-22, 0, 0), 'shinL': (38, 0, 0), 'shinR': (34, 0, 0),
              'cloakB': (8, 0, 0), 'cloakB2': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-14, 0, 8)); B['fore' + k] = (-34, 0, 0); B['hand' + k] = (-20, 0, 0); B['ear' + k] = mirror(s, (-6, 0, -22))
    r.spring(['cloakB', 'cloakB2'], 1.8, .32, (1, 0, 1), 35)
    r.spring(['earL', 'earR'], 3.8, .25, (1, 0, 1), 28)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 22)

    def sniff(t):
        jerk = W(t, 1, 12) * (wave(t, 1, .55) > .8)
        flick = max(0., wave(t, 3, .1)) * (wave(t, 1, .3) > .5)
        return merge(breathe(t, 1.6, 9), {'head': (jerk * 5 + W(t, 3, 3), jerk * 12, jerk * 8), 'chest': (W(t, 1.5, 3), 0, 0)},
                     sides('ear', (0, 0, flick * 14)), sides('hand', (W(t, 12, 2, .1), 0, 0)), {'body': (0, 0, W(t, 1.5, 1, .2))})
    loop(r, 'idle', 2.0, sniff)
    loop(r, 'walk', .6, lambda t: merge(stride(t, 34, .8, 38, 7), sides('hand', (W(t, 10, 2), 0, 0)),
                                        {'chest': (W(t, 3, 2, .1), W(t, 10), W(t, 4)), 'cloakB': (W(t, 10, 2, .3), 0, 0)}))
    coil = merge({'chest': (14, 0, 0), 'head': (-10, 0, 0), 'legL': (-18, 0, 0), 'legR': (-18, 0, 0)}, sides('arm', (44, 0, -6)), sides('fore', (-26, 0, 0)),
                 sides('shin', (24, 0, 0)))
    pounce = merge({'chest': (-22, 0, 0), 'head': (10, 0, 0), 'legL': (20, 0, 0), 'legR': (14, 0, 0), 'shinL': (-30, 0, 0), 'shinR': (-26, 0, 0)},
                   sides('arm', (-78, 0, -22)), sides('fore', (24, 0, 0)), sides('hand', (16, 0, 0)))
    rake = merge(pounce, {'chest': (-6, 0, 0)}, sides('arm', (22, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, coil), (.54, pounce), (.72, rake), (1, {})], .54)
    crouch = merge({'chest': (10, 0, 0), 'head': (16, 0, 0)}, sides('arm', (14, 0, -10)), sides('leg', (-16, 0, 0)), sides('shin', (30, 0, 0)))
    hiss = merge({'chest': (-26, 0, 0), 'head': (-34, 0, 0), 'cloakB': (22, 0, 0)}, sides('arm', (-62, 0, 54)), sides('hand', (-24, 0, 0)), sides('ear', (-8, 0, -30)))
    once(r, 'awaken', .7, [(0, crouch), (.28, shake(crouch, 4, 1)), (.58, hiss), (.78, shake(hiss, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- K2. Feral Brute

def feral_brute():
    r = Rig('fiend_feral_brute', 1352)
    skin = Mat('skin', 'b8a8a8', 'skin', stain='3a1418')
    skind = Mat('skind', '8e7e84', 'skin', stain='2a0c10')
    coat = Mat('coat', '4a1a26', 'tatter', rag=3, stain='1a0408')
    coatd = Mat('coatd', '2e121c', 'tatter', rag=4)
    trou = Mat('trou', '2a2024', 'cloth')
    leather = Mat('leather', '5a3a24', 'leather', stain='2a1008')
    apron = Mat('apron', '8a7058', 'leather', stain='4a0a10', dirt='2a0808')
    iron = Mat('iron', '5a5a68', 'metal')
    chain = Mat('chain', '6a6a78', 'chain')
    gold = Mat('gold', 'c89a40', 'gold')
    tusk = Mat('tusk', 'e8dcc4', 'bone', ring=3)
    claw = Mat('claw', 'd8ccc0', 'bone', ring=2)
    eye = Mat('eye', 'ff2a1a', 'glow')
    fang, mouth, blood, scar = 'f4f0e8', '2a0408', '7a0a18', 'd8c0b8'
    boot = Mat('boot', '1e1618', 'leather')
    legs(r, 2.8, trou, trou, w=4, d=4, top=13, l1=6, foot=boot)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, boot, s * 2.8, 1, -.5, 5, 4, 5)
        r.box('leg' + k, coatd, s * 3.2, 8, 0, 5, 5, 5)
    r.bone('body', (0, 13, 0))
    r.box('body', trou, 0, 11, 0, 10, 3, 6)
    r.box('body', leather, 0, 13.5, 0, 11, 2, 7, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, F.h, (gold, .4)), F.px(F.w // 2 - 1, 0, (gold, 1.6)))})
    r.bone('coatB', (0, 15, 3.5), 'body')
    r.box('coatB', coat, 0, 1, 4, 10, 14, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('coat' + k, (s * 5.5, 15, 0), 'body')
        r.box('coat' + k, coatd, s * 6, 4, 0, 1, 11, 6)
    r.bone('apron', (0, 15, -3.8), 'body')

    def apron_front(F):
        for j in range(F.h):
            for i in range(F.w):
                if (i * 3 + j * 5) % 17 == 0: F.px(i, j, (apron, -1.8))
        for i, j in ((2, 2), (3, 3), (4, 3), (5, 6), (2, 7), (3, 7), (6, 8)): F.px(i, j, '6a0a14')
    r.box('apron', apron, 0, 3.5, -4.3, 8, 11, 1, deco={'front': apron_front})
    r.bone('chest', (0, 14, 0), 'body')

    def straps(F):
        w, h = F.w, F.h
        for j in range(h):
            F.px(j * w // h, j, (leather, .4)); F.px(w - 1 - j * w // h, j, (leather, -.2))
        F.px(w // 2, h // 2, (gold, 1.6)); F.px(w // 2 - 1, h // 2, (gold, .6))
        for j in range(1, h, 3): F.px(w - 2, j, (chain, 1))
        for i, j in ((1, 4), (2, 5), (4, 8), (w - 3, 9)): F.px(i, j, '5a0a14')
    r.box('chest', coat, 0, 14, 0, 12, 11, 7, deco={'front': straps})
    r.box('chest', coatd, 0, 24, 0, 14, 2, 8)
    for s in (-1, 1):
        r.box('chest', iron, s * 7.5, 25.5, 0, 5, 2, 7)
        for dx in (-1.5, 1.5): r.box('chest', iron, s * 7.5 + dx, 27.5, 0, 1, 2, 1)
    r.bone('head', (0, 26.5, -2.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (skind, -1.2))
        F.px(1, 1, eye); F.px(4, 1, eye); F.px(0, 1, (skind, -1.4)); F.px(5, 1, (skind, -1.4)); F.px(2, 1, (skind, -1.8)); F.px(3, 1, (skind, -1.8))
        F.px(2, 2, (skind, -1.2)); F.px(3, 2, (skind, -.6)); F.px(0, 2, (skind, -1)); F.px(5, 2, (skind, -1))
        F.px(1, 3, fang); F.px(4, 3, fang); F.rect(2, 3, 2, 1, mouth)
        F.px(0, 3, (skind, -.8)); F.px(5, 3, (skind, -.8))
        F.px(1, 4, fang); F.px(4, 4, fang)
        F.px(3, 1, scar); F.px(4, 2, scar)

    def skull_top(F):
        for k in range(F.w): F.px(k, F.h // 2 + (k % 2), scar) if k % 2 == 0 else None
        F.px(1, 1, scar); F.px(2, 2, scar); F.px(3, 3, scar)
    r.box('head', skin, 0, 27.5, -2.5, 6, 5, 6, deco={'front': face, 'top': skull_top})
    for s in (-1, 1): r.box('head', skind, s * 3.5, 29, -2.5, 1, 2, 2)
    r.box('head', skind, 0, 32.5, -2.5, 6, 1, 6)
    r.bone('jaw', (0, 27.5, -5), 'head')

    def jawfront(F):
        F.rect(0, 0, F.w, F.h, (skind, -.4))
        F.rect(1, 0, F.w - 2, 1, mouth)
        F.px(1, F.h - 1, (skind, -1.2)); F.px(F.w - 2, F.h - 1, (skind, -1.2))
    r.box('jaw', skin, 0, 25.5, -3.5, 6, 2, 5, deco={'front': jawfront})
    for s in (-1, 1): r.box('jaw', tusk, s * 2, 27.5, -5.5, 1, 3, 1)
    r.bone('chain', (4.5, 15, -4.3), 'body')
    r.box('chain', chain, 4.5, 6, -4.3, 1, 9, 1)
    r.box('chain', iron, 4.5, 4.5, -4.3, 2, 2, 2)
    arms(r, 7.6, 25, coat, skin, skind, 4, 7, 7, claws=(claw, 3))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('fore' + k, iron, s * 7.6, 12.5, 0, 5, 3, 5)
        r.box('fore' + k, leather, s * 7.6, 17, 0, 5, 1, 5)
        r.box('arm' + k, coatd, s * 7.8, 12.5, 0, 5, 3, 5)
    B = r.base
    B.update({'chest': (16, 0, 0), 'head': (-14, 0, 0), 'legL': (-6, 0, 0), 'legR': (-4, 0, 0), 'shinL': (10, 0, 0), 'shinR': (8, 0, 0), 'jaw': (6, 0, 0),
              'coatB': (4, 0, 0), 'apron': (-4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-12, 0, 10)); B['fore' + k] = (-30, 0, 0); B['hand' + k] = (-14, 0, 0)
    r.spring(['coatB', 'coatL', 'coatR', 'apron'], 1.6, .35, (1, 0, 1), 28)
    r.spring(['chain'], 2.2, .22, (1, 0, 1), 40)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 20)
    r.spring(['handL', 'handR'], 2.4, .4, (1, 0, 1), 18)

    def heave(t):
        sh = max(0., wave(t, 1, .15)) ** 2
        return merge(breathe(t, 1.9, 7), {'chest': (W(t, 1.6, 1), W(t, 3, 1, .3), 0), 'head': (W(t, 2, 1, .4) - sh * 3, W(t, 8, 1, .6), W(t, 3, 1, .2)),
                                          'jaw': (pos(t, 8, 2, .1) + sh * 6, 0, 0), 'body': (0, 0, W(t, 2, 1, .25))},
                     sides('arm', (W(t, 3, 1, .3), 0, W(t, 2, 1, .5))), sides('fore', (W(t, -4, 1, .5), 0, 0)))
    loop(r, 'idle', 2.8, heave)
    loop(r, 'walk', 1.1, lambda t: merge(stride(t, 22, .55, 26, 7), sides('hand', (W(t, 6, 2), 0, 0)),
                                         {'chest': (W(t, 3, 2, .1) + 2, W(t, 9), W(t, 5)), 'body': (0, W(t, -6), W(t, 3, 1, .25)),
                                          'head': (W(t, -3, 2, .3), W(t, -8), 0)}))
    up = merge(sides('arm', (-168, 0, 22)), sides('fore', (-22, 0, 0)), sides('hand', (-18, 0, 0)), {'chest': (-24, 0, 0), 'head': (-12, 0, 0), 'jaw': (30, 0, 0),
                                                                                                        'legL': (-12, 0, 0), 'legR': (-12, 0, 0)})
    slam = merge(sides('arm', (-22, 0, 0)), sides('fore', (-18, 0, 0)), sides('hand', (-20, 0, 0)), {'chest': (22, 0, 0), 'head': (8, 0, 0), 'jaw': (-4, 0, 0),
                                                                                                         'legL': (10, 0, 0), 'legR': (10, 0, 0)})
    once(r, 'strike', .55, [(0, {}), (.4, up), (.56, slam), (.76, slam), (1, {})], .56)
    sag = merge({'chest': (30, 0, 0), 'head': (36, 0, 0)}, sides('arm', (16, 0, -6)), sides('leg', (-10, 0, 0)))
    beat = merge(sides('arm', (-48, 0, -34)), sides('fore', (-80, 0, 0)), {'chest': (-18, 0, 0), 'head': (-14, 0, 0), 'jaw': (10, 0, 0)})
    roar = merge(sides('arm', (-30, 0, 44)), sides('fore', (-18, 0, 0)), {'chest': (-30, 0, 0), 'head': (-38, 0, 0), 'jaw': (44, 0, 0)})
    once(r, 'awaken', .8, [(0, sag), (.25, shake(sag, 4, 1)), (.45, beat), (.55, merge(beat, sides('arm', (6, 0, 0)))), (.7, roar), (.86, shake(roar, 3, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- K3. Vampire Matriarch

def vampire_matriarch():
    r = Rig('fiend_vampire_matriarch', 1353)
    skin = Mat('skin', 'dcd4de', 'skin', stain='6a1a2a')
    skind = Mat('skind', 'b8aec0', 'skin')
    gown = Mat('gown', '5c1230', 'cloth', fold=1.2, stain='1a0410')
    gownd = Mat('gownd', '3c0a22', 'scallop', period=5, stain='12020a')
    velvet = Mat('velvet', '2e0a1c', 'cloth', fold=1.4)
    wing = Mat('wing', '4a0e2a', 'membrane')
    spar = Mat('spar', 'd8ccc0', 'bone', ring=3)
    gold = Mat('gold', 'd8a840', 'gold')
    hair = Mat('hair', 'ece8f0', 'hair', grain=1.2)
    lace = Mat('lace', 'ece4ec', 'lace')
    nail = Mat('nail', 'e8dcd0', 'bone', ring=2)
    slip = Mat('slip', '1a1014', 'leather')
    eye = Mat('eye', 'ff1830', 'glow')
    gem = Mat('gem', 'ff3048', 'glow')
    blood = Mat('blood', 'd01c38', 'glow')
    fang, lips, shadow = 'f6f2ec', '6a1428', '1a0a14'
    legs(r, 1.5, velvet, velvet, w=2, d=2, top=14, l1=7, foot=slip)
    r.bone('body', (0, 14, 0))
    r.box('body', gown, 0, 12, 0, 8, 5, 5)
    r.box('body', gold, 0, 14.5, 0, 8, 1, 5, deco={'front': lambda F: (F.px(F.w // 2, 0, (gem, 1)), F.px(F.w // 2 - 1, 0, (gold, 1.6)))})
    for n, piv, bx in (('skirtF', (0, 14, -3), (0, 1, -3.5, 10, 13, 1)), ('skirtB', (0, 14, 3), (0, 1, 3.5, 10, 13, 1))):
        r.bone(n, piv, 'body')

        def trim(F, front=n == 'skirtF'):
            F.rect(0, F.h - 2, F.w, 1, (gold, .3))
            if front:
                for j in range(0, F.h - 3, 2): F.px(F.w // 2, j, (gold, 1)); F.px(F.w // 2 - 1, j + 1, (gold, .2))
        r.box(n, gownd, *bx, deco={'front': trim, 'back': trim})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('skirt' + k, (s * 4.5, 14, 0), 'body')
        r.box('skirt' + k, gownd, s * 4.5, 1, 0, 1, 13, 6)
    r.bone('train', (0, 13, 3.5), 'body')
    r.box('train', velvet, 0, 1, 4.5, 8, 12, 1, deco={'back': lambda F: F.rect(0, F.h - 2, F.w, 1, (gold, .3))})
    r.bone('train2', (0, 1.5, 4.5), 'train')
    r.box('train2', gownd, 0, .5, 6.5, 7, 1, 5)
    r.bone('chest', (0, 16, 0), 'body')

    def bodice(F):
        c = F.w // 2
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, (gown, .5 * (j % 2 == 0) - .2)) if 1 <= j <= F.h - 3 and abs(i - c) >= 1 else None
        for j in range(1, F.h - 2):
            F.px(c, j, (gold, 1.0 if j % 2 else .2))
            if j % 2: F.px(c - 1, j, (gold, .4)); F.px(c + 1, j, (gold, .4))
        for i in range(2, F.w - 2): F.px(i, 0, skin)
        F.px(c, 1, skin); F.px(c, 3, (gem, 1))
        F.px(0, 0, (gownd, 0)); F.px(F.w - 1, 0, (gownd, 0))
    r.box('chest', gown, 0, 16, 0, 7, 9, 4, deco={'front': bodice})
    r.box('chest', velvet, 0, 24, 0, 9, 1, 5)
    r.box('chest', skin, 0, 25, 0, 3, 1, 3)
    r.box('chest', velvet, 0, 25, 3, 9, 6, 1, deco={'back': lambda F: F.rect(0, 0, F.w, 1, (gold, .3))})
    for s in (-1, 1): r.box('chest', velvet, s * 4, 25, 1.5, 1, 5, 3)
    r.bone('head', (0, 26, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (hair, -.4))
        F.px(0, 1, (hair, -.6)); F.px(4, 1, (hair, -.6))
        F.px(1, 2, eye); F.px(3, 2, eye); F.px(0, 2, (skind, -1)); F.px(4, 2, (skind, -1)); F.px(2, 1, (skind, .6))
        F.px(1, 1, (skind, -1.6)); F.px(3, 1, (skind, -1.6))
        F.px(2, 3, (skind, -.8)); F.px(0, 3, (skind, -.4)); F.px(4, 3, (skind, -.4))
        F.rect(1, 4, 3, 1, lips); F.px(1, 4, fang); F.px(3, 4, fang)
        F.px(2, 5, (skind, -.6)); F.px(1, 5, (skind, .2)); F.px(3, 5, (skind, .2))
    r.box('head', skin, 0, 26, 0, 5, 6, 5, deco={'front': face})
    r.box('head', hair, 0, 32, .3, 7, 1, 7)
    for s in (-1, 1): r.box('head', hair, s * 3, 27, .3, 1, 6, 6)
    r.box('head', gold, 0, 33, -.2, 6, 1, 6, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, (gold, .5)), 'front': lambda F: F.px(F.w // 2, 0, (gem, 2))})
    for x, h in ((-2, 2), (0, 3), (2, 2)): r.box('head', gold, x, 34, -2.4, 1, h, 1)
    r.bone('hairB', (0, 32, 3.5), 'head')
    r.box('hairB', hair, 0, 20, 4, 7, 12, 1)
    r.bone('hairB2', (0, 20, 4), 'hairB')
    r.box('hairB2', hair, 0, 10, 4, 6, 10, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('wing' + k, (s * 3.5, 25, 5.5), 'chest')
        r.box('wing' + k, wing, s * 7.5, 10, 5.5, 8, 15, 1)
        r.box('wing' + k, spar, s * 7.5, 24, 5.5, 8, 1, 1)
        r.bone('wing2' + k, (s * 11.5, 25, 5.5), 'wing' + k)
        r.box('wing2' + k, wing, s * 14.5, 14, 5.5, 6, 11, 1)
        r.box('wing2' + k, spar, s * 14.5, 24, 5.5, 6, 1, 1)
        r.bone('wing3' + k, (s * 17.5, 25, 5.5), 'wing2' + k)
        r.box('wing3' + k, wing, s * 20, 18, 5.5, 5, 7, 1)
        r.box('wing3' + k, spar, s * 20, 24, 5.5, 5, 1, 1)
        r.box('wing3' + k, spar, s * 22.5, 19, 5.5, 1, 5, 1)
    arms(r, 4.5, 24.5, velvet, skin, skind, 2, 6, 6, claws=(nail, 3))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('fore' + k, lace, s * 4.5, 13.2, 0, 4, 3, 4)
        r.box('arm' + k, gown, s * 4.5, 21.5, 0, 3, 3, 3)
    r.box('handR', gold, -4.5, 11, 2, 1, 1, 2)
    r.box('handR', gold, -4.5, 10.5, 4, 3, 3, 2, deco={'back': lambda F: (F.rect(0, 0, F.w, F.h, (gold, 1)), F.rect(1, 1, F.w - 2, F.h - 2, (blood, 1))),
                                                       'front': lambda F: F.rect(0, 0, F.w, F.h, (gold, -.4))})
    B = r.base
    B.update({'chest': (6, 0, 0), 'head': (-6, 0, 0), 'train': (12, 0, 0), 'train2': (-8, 0, 0), 'hairB': (6, 0, 0), 'hairB2': (4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, 28, 6)); B['wing2' + k] = mirror(s, (0, 18, 8)); B['wing3' + k] = mirror(s, (0, 14, 6))
    B.update({'armR': (-46, 0, -12), 'foreR': (-62, 0, 0), 'handR': (6, 0, 0),
              'armL': (-14, 0, 124), 'foreL': (-44, 0, 0), 'handL': (-16, 0, 0)})
    r.spring(['skirtF', 'skirtB', 'skirtL', 'skirtR'], 1.7, .35, (1, 0, 1), 28)
    r.spring(['train', 'train2'], 1.5, .3, (1, 0, 0), 30)
    r.spring(['hairB', 'hairB2'], 1.8, .32, (1, 0, 1), 18)
    r.spring(['wing2L', 'wing2R', 'wing3L', 'wing3R'], 2.2, .3, (0, 1, 1), 22)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 20)

    def regal(t):
        return merge(breathe(t, .8, 5), sides('wing', (0, W(t, 3, 1, .1), 0)), sides('wing2', (0, W(t, 5, 1, .3), 0)), sides('wing3', (0, W(t, 6, 1, .5), 0)),
                     {'train': (W(t, 3, 1, .3), 0, 0), 'handL': (W(t, 10, 2, .1), 0, W(t, 6, 2, .4)), 'armL': (W(t, 3, 1, .3), 0, W(t, 3, 1, .6))})
    loop(r, 'idle', 3.0, regal)
    loop(r, 'walk', 1.2, lambda t: merge(stride(t, 14, .15, 16, 2.5), {'body': (0, W(t, -3), W(t, 1.5, 1, .25)), 'chest': (W(t, 1.5, 2, .1), W(t, 3), 0)},
                                         sides('wing', (0, W(t, 4, 2, .2), 0)), sides('wing2', (0, W(t, 7, 2, .4), 0)), {'train': (pos(t, 6, 1, .2), 0, 0)}))
    cock = merge({'chest': (-10, 12, 0), 'head': (-8, 0, 0), 'armL': (-52, 0, 8), 'foreL': (-30, 0, 0), 'handL': (24, 0, 0)}, sides('wing', (0, 16, 0)), sides('wing2', (0, 16, 0)))
    rake = merge({'chest': (18, -22, 0), 'head': (-10, 14, 0), 'armL': (-24, 0, -48), 'foreL': (-12, 0, 0), 'handL': (-40, 0, 0)},
                 sides('wing', (0, -14, 0)), sides('wing2', (0, -18, 0)), sides('wing3', (0, -12, 0)), {'legL': (-14, 0, 0), 'legR': (8, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, cock), (.54, rake), (.74, rake), (1, {})], .54)
    low = merge({'chest': (14, 0, 0), 'head': (18, 0, 0), 'armR': (30, 0, 0), 'armL': (30, 0, -10)}, sides('wing', (0, -22, 0)), sides('wing2', (0, -22, 0)))
    rise = merge({'chest': (-10, 0, 0), 'head': (-20, 0, 0), 'armR': (-30, 0, -40), 'armL': (-10, 0, 66), 'foreL': (-6, 0, 0)}, sides('wing', (0, 22, 0)),
                 sides('wing2', (0, 20, 0)), sides('wing3', (0, 18, 0)))
    once(r, 'awaken', .8, [(0, low), (.28, shake(low, 3, 1)), (.6, rise), (.8, shake(rise, 3, 2)), (1, {})])
    return r


# ================================================================ werewolves
# ---------------------------------------------------------------- K4. Young Werewolf

def young_werewolf():
    r = Rig('fiend_young_werewolf', 1354)
    fur = Mat('fur', '8c7a62', 'fur', shag=True, dirt='2a2018', grain=1.1)
    furd = Mat('furd', '5e4e3c', 'fur', shag=True, grain=1.1)
    furl = Mat('furl', 'b8a88c', 'fur', grain=1.1)
    skin = Mat('skin', 'b89a86', 'skin')
    rag = Mat('rag', '7a6a58', 'tatter', rag=3, stain='3a2a20')
    claw = Mat('claw', '2a2420', 'bone', ring=2)
    nose = Mat('nose', '181414', 'leather')
    eye = Mat('eye', 'ffd040', 'glow')
    tooth, gum = 'efe8d4', '5a1420'
    dleg(r, 3, 15, 6, 6, fur, furd, claw, 3, 4, 2, 2, 2, 4)
    r.bone('body', (0, 15, 1))
    r.box('body', fur, 0, 14, 1, 6, 3, 5)
    wt = wtail(r, [fur, furd, furl], 16, 3.5, 2, 4, 3)
    r.bone('chest', (0, 16.5, 1), 'body')

    def belly(F):
        c = F.w // 2
        for j in range(1, F.h):
            k = max(1, 2 - j // 3)
            for i in range(c - k, c + k): F.px(i, j, (furl, -.3 * (j > 4)))
        for i, j in ((0, 2), (F.w - 1, 4), (1, 5)): F.px(i, j, (skin, 0))

    def patch(F):
        for i, j in ((1, 1), (2, 1), (1, 2), (F.w - 3, 4), (F.w - 2, 4), (F.w - 2, 5)): F.px(i, j, (skin, -.4))
    r.box('chest', fur, 0, 16.5, -.5, 7, 8, 5, deco={'front': belly, 'left': patch, 'right': patch})
    r.box('chest', rag, 0, 17.5, -.5, 8, 4, 6, deco={'front': lambda F: [F.px(i, F.h - 1, None) for i in range(1, F.w, 2)]})
    r.box('chest', furd, 0, 22.5, 0, 9, 3, 6)
    r.bone('head', (0, 24.5, -3), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.4))
        F.px(1, 2, eye); F.px(3, 2, eye); F.px(0, 2, (furd, -1.4)); F.px(4, 2, (furd, -1.4)); F.px(2, 1, (furd, -1.6))
        F.rect(1, 3, 3, 2, (furl, 0))
    r.box('head', fur, 0, 24, -5, 5, 5, 5, deco={'front': face})
    r.box('head', furd, 0, 20, -3.5, 5, 6, 4)
    r.box('head', furl, 0, 24, -8.5, 3, 2, 3, deco={'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, tooth), F.px(1, F.h - 1, gum))})
    r.box('head', nose, 0, 25.5, -10.3, 2, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2, 28.5, -4), 'head')
        r.box('ear' + k, furd, s * 2.2, 28.5, -4, 2, 5, 1, deco={'front': lambda F: (F.rect(0, 1, F.w, F.h - 1, '7a5a50'), F.px(0, 0, None) if F.w > 1 else None)})
    r.bone('jaw', (0, 24, -6.5), 'head')
    r.box('jaw', furl, 0, 23, -8.5, 3, 1, 3, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, gum), [F.px(i, 0, tooth) for i in range(0, F.w, 2)])})
    arms(r, 5, 23.5, furd, fur, furd, 3, 8, 8, 3, claws=(claw, 4))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('arm' + k, rag, s * 5, 17, 0, 4, 3, 4)
        r.box('fore' + k, skin, s * 5, 10.2, 0, 3, 1, 3)
    B = r.base
    B.update({'chest': (14, 0, 0), 'head': (-14, 0, 0), 'tail': (-24, 0, 0), 'tail2': (-8, 0, 0), 'jaw': (8, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-20, 0, 0); B['hock' + k] = (38, 0, 0); B['foot' + k] = (-18, 0, 0)
        B['arm' + k] = mirror(s, (-24, 0, 10)); B['fore' + k] = (-22, 0, 0); B['hand' + k] = (-12, 0, 0); B['ear' + k] = mirror(s, (-8, 0, 18))
    r.spring(wt, 2.2, .28, (1, 1, 0), 38)
    r.spring(['earL', 'earR'], 4, .25, (1, 0, 1), 28)
    r.spring(['jaw'], 4, .3, (1, 0, 0), 22)
    r.spring(['handL', 'handR'], 2.8, .35, (1, 0, 1), 20)
    loop(r, 'idle', 1.8, lambda t: merge(breathe(t, 2, 8), {'jaw': (pos(t, 10, 2, .1), 0, 0)}, chainwave(wt, t, 11, 1, .14),
                                         sides('ear', (W(t, 12, 1, .7) * (wave(t, 1, .7) > .55), 0, W(t, 6, 2, .2))), {'head': (W(t, 3, 2, .2), W(t, 12, 1, .35), W(t, 5, 1, .55))}))

    def lope(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            p['leg' + k] = (W(t, 38, 1, ph), 0, 0)
            p['hock' + k] = (-pos(t, 36, 1, ph + .25), 0, 0)
            p['foot' + k] = (W(t, -12, 1, ph + .1), 0, 0)
            p['arm' + k] = (W(t, -36, 1, ph), 0, 0)
            p['fore' + k] = (-pos(t, 24, 1, ph + .25), 0, 0)
        return merge(p, {'chest': (7 + W(t, 5, 2, .1), W(t, 7), W(t, 3)), 'head': (-7 + W(t, -4, 2, .2), W(t, -7), 0), 'body': (0, W(t, -5), W(t, 3, 1, .25))},
                     chainwave(wt, t, 13, 1, .13), {'tail': (14, 0, 0)}, sides('ear', (W(t, 8, 2, .1), 0, 0)))
    loop(r, 'walk', .55, lope)
    rear = merge({'chest': (-12, -16, 0), 'head': (12, 12, 0), 'jaw': (30, 0, 0), 'armR': (-150, 0, -22), 'foreR': (-16, 0, 0), 'armL': (-36, 0, 22)},
                 sides('leg', (-12, 0, 0)), sides('hock', (14, 0, 0)))
    snap = merge({'chest': (10, 22, 0), 'head': (-4, -16, 0), 'jaw': (-8, 0, 0), 'armR': (-24, 0, 22), 'foreR': (-8, 0, 0), 'armL': (14, 0, 10)},
                 {'legL': (-34, 0, 0), 'legR': (14, 0, 0)})
    once(r, 'strike', .45, [(0, {}), (.3, rear), (.5, snap), (.72, snap), (1, {})], .5)
    hunch = merge({'chest': (24, 0, 0), 'head': (28, 0, 0)}, sides('arm', (18, 0, -10)), sides('leg', (-24, 0, 0)), sides('hock', (34, 0, 0)))
    yip = merge({'chest': (-24, 0, 0), 'head': (-40, 0, 0), 'jaw': (38, 0, 0), 'tail': (30, 0, 0)}, sides('arm', (-36, 0, 36)), sides('ear', (-26, 0, 0)))
    once(r, 'awaken', .65, [(0, hunch), (.3, shake(hunch, 4, 1)), (.58, yip), (.8, shake(yip, 4, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- K5. Scarred Werewolf

def scarred_werewolf():
    r = Rig('fiend_scarred_werewolf', 1355)
    fur = Mat('fur', '6e645c', 'fur', shag=True, dirt='1e1814', grain=1.0)
    furd = Mat('furd', '4c4440', 'fur', shag=True, grain=1.0)
    furl = Mat('furl', 'a8a49c', 'fur', grain=1.1)
    gray = Mat('gray', '8a8680', 'fur', shag=True, grain=1.1)
    iron = Mat('iron', '5a5a68', 'metal')
    chain = Mat('chain', '6c6c7a', 'chain')
    claw = Mat('claw', '2a2420', 'bone', ring=2)
    nose = Mat('nose', '181414', 'leather')
    eye = Mat('eye', 'ffb020', 'glow')
    tooth, gum, scar, scard = 'efe8d4', '5a1420', 'd0b8a8', '7a4a44'
    dleg(r, 4.4, 22, 9, 9, fur, furd, claw, 6, 7, 4, 4, 4, 6, nclaw=4)
    r.bone('body', (0, 22, 1))
    r.box('body', fur, 0, 20, 1, 9, 4, 8)
    wt = wtail(r, [fur, furd, furd, furl], 22, 6, 4, 5, 3)
    r.bone('chest', (0, 24, 1), 'body')

    def belly(F):
        c = F.w // 2
        for j in range(1, F.h):
            k = max(1, 4 - j // 3)
            for i in range(c - k, c + k): F.px(i, j, (furl, -.4 * (j > 5)))
        for k in range(5):
            F.px(2 + k, 1 + k, scar); F.px(3 + k, 1 + k, scard)
            F.px(5 + k, k, scar); F.px(6 + k, k, scard)
    r.box('chest', fur, 0, 24, 0, 12, 12, 9, deco={'front': belly})
    r.box('chest', furd, 0, 34, .5, 16, 5, 10, deco={'top': lambda F: [F.px(i, j, (gray, 0)) for i in range(2, F.w - 2) for j in range(F.h) if (i + j) % 3 == 0]})
    r.bone('head', (0, 39, -4), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.4))
        F.px(1, 2, eye); F.px(0, 2, (furd, -1.4)); F.px(5, 2, (furd, -1.4)); F.px(2, 1, (furd, -1.6)); F.px(3, 1, (furd, -1.6))
        F.px(4, 2, (furd, -1.8)); F.px(5, 1, (furd, -1.2))
        for k in range(5): F.px(2 + k // 2 + (k > 2), k, scar) if k < F.h else None
        F.rect(1, 3, 4, 3, (gray, 0))
    r.box('head', fur, 0, 37, -7.5, 7, 7, 7, deco={'front': face, 'left': lambda F: [F.px(i, 2 + i % 2, scar) for i in range(1, F.w - 1)]})

    def muzzle_front(F):
        F.rect(0, 0, F.w, F.h, (gray, 0))
        F.rect(0, F.h - 1, F.w, 1, tooth); F.px(1, F.h - 1, gum); F.px(3, F.h - 1, gum); F.px(F.w - 1, F.h - 1, None)
        F.px(0, 0, scar)
    r.box('head', furd, 0, 32, -5.5, 6, 7, 6)
    r.box('head', gray, 0, 37, -13.5, 5, 4, 5, deco={'front': muzzle_front, 'top': lambda F: [F.px(F.w // 2, j, (furd, -1)) for j in range(F.h)]})
    r.box('head', nose, 0, 40.5, -16.3, 3, 1, 1)
    r.box('head', fur, -3.6, 36.5, -7, 1, 5, 4)
    r.box('head', fur, 3.6, 36.5, -7, 1, 5, 4)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2.5, 44, -5), 'head')
        r.box('ear' + k, furd, s * 2.5, 44, -5, 2, 5, 1, deco={'front': lambda F, k=k: (F.rect(0, 1, F.w, F.h - 1, '5a403c'), F.px(0, 0, None) if k == 'R' else F.px(F.w - 1, 0, None), F.px(0, 1, None) if k == 'R' else None)})
    r.bone('jaw', (0, 37.5, -9), 'head')
    r.box('jaw', gray, 0, 35.5, -13, 5, 2, 5, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, gum), [F.px(0, j, tooth) for j in range(0, F.h, 2)], [F.px(F.w - 1, j, tooth) for j in range(1, F.h, 2)])})
    r.box('head', iron, 0, 37, -7.5, 9, 2, 9)
    r.box('head', iron, 0, 37.5, -12.5, 3, 1, 1)
    r.bone('chain', (-4.8, 38, -6.5), 'head')
    r.box('chain', chain, -4.8, 30, -6.5, 1, 8, 1)
    r.box('chain', chain, -4.8, 29, -6, 1, 1, 2)
    arms(r, 9.5, 37, fur, furd, furd, 5, 11, 11, 5, claws=(claw, 5))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('fore' + k, iron, s * 9.5, 19.5, 0, 6, 2, 6)
        r.box('hand' + k, furd, s * 9.5, 12.5, 0, 6, 3, 6)
    B = r.base
    B.update({'chest': (15, 0, 0), 'head': (-15, 0, 0), 'tail': (-22, 0, 0), 'tail2': (-8, 0, 0), 'jaw': (10, 0, 0), 'chain': (-8, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-18, 0, 0); B['hock' + k] = (36, 0, 0); B['foot' + k] = (-16, 0, 0)
        B['arm' + k] = mirror(s, (-14, 0, 10)); B['fore' + k] = (-18, 0, 0); B['hand' + k] = (-10, 0, 0); B['ear' + k] = mirror(s, (-10, 0, 16))
    r.spring(wt, 1.7, .3, (1, 1, 0), 32)
    r.spring(['earL', 'earR'], 3.5, .25, (1, 0, 1), 25)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 22)
    r.spring(['chain'], 2, .2, (1, 0, 1), 40)
    r.spring(['handL', 'handR'], 2.4, .35, (1, 0, 1), 18)
    loop(r, 'idle', 2.6, lambda t: merge(breathe(t, 2.2, 6), {'jaw': (pos(t, 9, 1, .1), 0, 0), 'head': (W(t, 3, 2, .2), W(t, 12, 1, .4), 0)}, chainwave(wt, t, 7, 1, .14),
                                         sides('ear', (W(t, 8, 1, .7) * (wave(t, 1, .7) > .6), 0, 0))))

    def lumber(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            p['leg' + k] = (W(t, 28, 1, ph), 0, 0)
            p['hock' + k] = (-pos(t, 28, 1, ph + .25), 0, 0)
            p['arm' + k] = (W(t, -28, 1, ph), 0, 0)
        return merge(p, {'chest': (6 + W(t, 3, 2, .1), W(t, 8), W(t, 3)), 'head': (-6 + W(t, -3, 2, .2), W(t, -8), 0), 'body': (0, W(t, -5), W(t, 2, 1, .25))},
                     chainwave(wt, t, 9, 1, .15), {'tail': (14, 0, 0)})
    loop(r, 'walk', .9, lumber)
    rear = merge({'chest': (-14, -22, 0), 'head': (10, 14, 0), 'jaw': (34, 0, 0), 'armR': (-160, 0, -26), 'foreR': (-18, 0, 0), 'armL': (-44, 0, 26)},
                 sides('leg', (-14, 0, 0)), sides('hock', (16, 0, 0)))
    maul = merge({'chest': (6, 26, 0), 'head': (-6, -20, 0), 'jaw': (-6, 0, 0), 'armR': (-26, 0, 26), 'foreR': (-10, 0, 0), 'armL': (10, 0, 10)},
                 {'legL': (-34, 0, 0), 'legR': (12, 0, 0)})
    once(r, 'strike', .55, [(0, {}), (.34, rear), (.54, maul), (.74, maul), (1, {})], .54)
    hunch = merge({'chest': (26, 0, 0), 'head': (30, 0, 0)}, sides('arm', (22, 0, -10)), sides('leg', (-30, 0, 0)), sides('hock', (40, 0, 0)))
    howl = merge({'chest': (-24, 0, 0), 'head': (-46, 0, 0), 'jaw': (42, 0, 0), 'tail': (28, 0, 0)}, sides('arm', (-40, 0, 40)), sides('ear', (-28, 0, 0)))
    once(r, 'awaken', .75, [(0, hunch), (.3, shake(hunch, 4, 1)), (.58, howl), (.8, shake(howl, 4, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- K6. Packlord

def packlord_werewolf():
    r = Rig('fiend_packlord_werewolf', 1356)
    fur = Mat('fur', '625e6c', 'fur', shag=True, dirt='16121a', grain=1.0)
    furd = Mat('furd', '423e4e', 'fur', shag=True, grain=1.0)
    furl = Mat('furl', 'b8b4c0', 'fur', grain=1.1)
    mane = Mat('mane', '8c88a0', 'fur', shag=True, grain=1.2)
    maned = Mat('maned', '5c586c', 'fur', shag=True, grain=1.2)
    bone = Mat('bone', 'e4dcc8', 'bone', ring=3)
    boned = Mat('boned', 'b8a888', 'bone', ring=4)
    cord = Mat('cord', '5a3a24', 'leather')
    claw = Mat('claw', 'd8d0c0', 'bone', ring=2)
    nose = Mat('nose', '181414', 'leather')
    eye = Mat('eye', 'ff5030', 'glow')
    tooth, gum = 'efe8d4', '5a1420'
    paint, white = 'a01820', 'e8e4f0'
    dleg(r, 5.6, 28, 12, 12, fur, furd, boned, 7, 8, 6, 6, 5, 7, nclaw=4)
    r.bone('body', (0, 28, 1))
    r.box('body', fur, 0, 25, 1, 12, 6, 9)
    wt = wtail(r, [fur, furd, furd, mane], 28, 6.5, 5, 6, 4)
    r.bone('chest', (0, 30, 1), 'body')

    def belly(F):
        c = F.w // 2
        for j in range(1, F.h):
            k = max(2, 5 - j // 3)
            for i in range(c - k, c + k): F.px(i, j, (furl, -.4 * (j > 6)))
        for j in range(2, F.h - 2, 3):
            F.px(2, j, paint); F.px(3, j + 1, paint); F.px(F.w - 3, j, white); F.px(F.w - 4, j + 1, white)
    r.box('chest', fur, 0, 30, 0, 16, 14, 11, deco={'front': belly})
    r.box('chest', furd, 0, 42, .5, 19, 5, 12)
    r.box('chest', mane, 0, 44, -3, 21, 5, 8)
    r.box('chest', maned, 0, 36, -4, 18, 6, 6)
    for x in (-8, -4, 0, 4, 8): r.box('chest', mane, x, 37, -7.5, 3, 3, 2)
    r.box('chest', cord, 0, 37, -6, 14, 1, 1)
    for x, h in ((-6, 4), (-4, 5), (-2, 4), (0, 5), (2, 4), (4, 5), (6, 4)): r.box('chest', bone, x, 37 - h, -6, 1, h, 1)
    r.box('chest', bone, 0, 32, -6.5, 3, 3, 1, deco={'front': lambda F: (F.px(0, 1, (boned, -1.8)), F.px(2, 1, (boned, -1.8)), F.px(1, 2, (boned, -1)))})
    r.bone('head', (0, 49, -5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 2, (furd, -.4))
        F.px(1, 2, eye); F.px(6, 2, eye); F.px(0, 2, (furd, -1.4)); F.px(7, 2, (furd, -1.4)); F.px(3, 1, (furd, -1.6)); F.px(4, 1, (furd, -1.6))
        F.rect(2, 3, 4, 3, (furl, 0))
        for i in (0, 1): F.px(i, 4, paint); F.px(F.w - 1 - i, 4, paint)
        for j in range(5, 8): F.px(1, j, white); F.px(F.w - 2, j, white)
        F.px(3, 0, paint); F.px(4, 0, paint)
    r.box('head', fur, 0, 46, -9, 8, 8, 8, deco={'front': face})
    r.box('head', furd, 0, 40, -6, 8, 7, 7)
    r.box('head', furl, 0, 46, -14.5, 5, 4, 5, deco={'top': lambda F: [F.px(F.w // 2, j, (furd, -1)) for j in range(F.h)],
                                                     'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, tooth), F.px(1, F.h - 1, gum), F.px(3, F.h - 1, gum))})
    r.box('head', nose, 0, 49.5, -17.3, 3, 1, 1)
    for s in (-1, 1):
        r.box('head', mane, s * 4.6, 45, -8, 1, 6, 5)
    r.box('head', maned, 0, 45.5, -5.2, 10, 4, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 3.4, 53, -7), 'head')
        r.box('ear' + k, furd, s * 3.6, 53, -7, 2, 5, 1, deco={'front': lambda F: (F.rect(0, 1, F.w, F.h - 1, '6a4a58'), F.px(0, 0, None) if F.w > 1 else None)})
        r.box('head', bone, s * 2, 54, -10, 2, 3, 2)
        r.box('head', bone, s * 3.5, 57, -10, 1, 5, 1)
        r.box('head', bone, s * 4.5, 61, -10, 1, 5, 1)
        r.box('head', bone, s * 5.5, 65, -10, 1, 4, 1)
        r.box('head', bone, s * 6.5, 61, -10, 1, 4, 1)
        r.box('head', bone, s * 2.5, 61, -10, 1, 4, 1)
        r.box('head', bone, s * 3, 66, -10, 1, 1, 1)
    r.bone('jaw', (0, 47, -10), 'head')
    r.box('jaw', furl, 0, 45, -14, 5, 2, 6, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, gum), [F.px(i, 0, tooth) for i in range(F.w)],
                                                                     [F.px(0, j, tooth) for j in range(0, F.h, 2)], [F.px(F.w - 1, j, tooth) for j in range(1, F.h, 2)])})
    arms(r, 12.5, 44, fur, furd, furd, 6, 14, 14, 6, claws=(claw, 5))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('fore' + k, bone, s * 12.5, 21.5, 0, 7, 1, 7)
        r.box('fore' + k, cord, s * 12.5, 23.5, 0, 7, 1, 7)
        r.box('arm' + k, boned, s * 12.5, 37, 0, 7, 1, 7)
        r.box('hand' + k, furd, s * 12.5, 13.5, 0, 7, 3, 7)
    B = r.base
    B.update({'chest': (14, 0, 0), 'head': (-14, 0, 0), 'tail': (-22, 0, 0), 'tail2': (-8, 0, 0), 'jaw': (8, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-17, 0, 0); B['hock' + k] = (34, 0, 0); B['foot' + k] = (-15, 0, 0)
        B['arm' + k] = mirror(s, (-12, 0, 12)); B['fore' + k] = (-18, 0, 0); B['hand' + k] = (-10, 0, 0); B['ear' + k] = mirror(s, (-8, 0, 16))
    r.spring(wt, 1.6, .3, (1, 1, 0), 32)
    r.spring(['earL', 'earR'], 3.2, .25, (1, 0, 1), 25)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 22)
    r.spring(['handL', 'handR'], 2.2, .35, (1, 0, 1), 16)
    loop(r, 'idle', 3.0, lambda t: merge(breathe(t, 2.4, 6), {'jaw': (pos(t, 9, 1, .1), 0, 0), 'head': (W(t, 3, 2, .2), W(t, 10, 1, .4), 0)}, chainwave(wt, t, 6, 1, .13),
                                         sides('ear', (W(t, 8, 1, .7) * (wave(t, 1, .7) > .6), 0, 0))))

    def stalk(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            p['leg' + k] = (W(t, 26, 1, ph), 0, 0)
            p['hock' + k] = (-pos(t, 26, 1, ph + .25), 0, 0)
            p['arm' + k] = (W(t, -26, 1, ph), 0, 0)
        return merge(p, {'chest': (5 + W(t, 3, 2, .1), W(t, 7), W(t, 3)), 'head': (-5 + W(t, -3, 2, .2), W(t, -7), 0), 'body': (0, W(t, -4), W(t, 2, 1, .25))},
                     chainwave(wt, t, 8, 1, .15), {'tail': (12, 0, 0)})
    loop(r, 'walk', 1.0, stalk)
    rear = merge({'chest': (-14, -22, 0), 'head': (10, 14, 0), 'jaw': (36, 0, 0), 'armR': (-168, 0, -26), 'foreR': (-18, 0, 0), 'armL': (-48, 0, 28)},
                 sides('leg', (-14, 0, 0)), sides('hock', (16, 0, 0)))
    maul = merge({'chest': (8, 26, 0), 'head': (-6, -20, 0), 'jaw': (-6, 0, 0), 'armR': (-24, 0, 26), 'foreR': (-10, 0, 0), 'armL': (10, 0, 10)},
                 {'legL': (-32, 0, 0), 'legR': (12, 0, 0)})
    once(r, 'strike', .6, [(0, {}), (.34, rear), (.54, maul), (.74, maul), (1, {})], .54)
    crouch = merge({'chest': (30, 0, 0), 'head': (34, 0, 0)}, sides('arm', (20, 0, -10)), sides('leg', (-28, 0, 0)), sides('hock', (38, 0, 0)))
    howl = merge({'chest': (-36, 0, 0), 'head': (-56, 0, 0), 'jaw': (46, 0, 0), 'tail': (32, 0, 0)}, sides('arm', (-56, 0, 52)), sides('fore', (-12, 0, 0)), sides('ear', (-30, 0, 0)))
    once(r, 'awaken', .9, [(0, crouch), (.28, shake(crouch, 4, 1)), (.55, howl), (.8, shake(howl, 4, 1)), (1, {})])
    return r


RIGS = [feral_scout, feral_brute, vampire_matriarch, young_werewolf, scarred_werewolf, packlord_werewolf]
NAMES = ['Feral Scout', 'Feral Brute', 'Vampire Matriarch', 'Young Werewolf', 'Scarred Werewolf', 'Packlord']

if __name__ == '__main__':
    main(sys.modules[__name__])
