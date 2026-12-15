"""Hunters and skeletons of the Overworld, second roster: variants of the zealot hunter, crypt archer and grave knight.

    python tools/fiends2_hunters.py [id ...]   build and export
See tools/fiends2_common.py for --review, --size and --lineup.
"""
from fiends2_common import *
from fiends2_common import main, add_pattern

HU_SEED = 1370


def rel(r, pose, only=None):
    """Clips play on top of the idle base pose. Author the limbs as totals and subtract the base here."""
    out = {}
    for k, v in pose.items():
        b = r.base.get(k) if (only is None or k in only) else None
        out[k] = tuple(v[i] - (b[i] if b else 0) for i in range(3))
    return out


ARM = ('armL', 'armR', 'foreL', 'foreR', 'handL', 'handR')


# ---------------------------------------------------------------- 1. Zealot Marksman

def zealot_marksman():
    r = Rig('fiend_zealot_marksman', 1370)
    robe = Mat('robe', 'e6dec6', 'tatter', rag=3, stain='6a5030')
    robed = Mat('robed', 'bcae92', 'tatter', rag=4, stain='6a5030')
    coat = Mat('coat', '6a4628', 'leather')
    trou = Mat('trou', '3a342e', 'cloth')
    boot = Mat('boot', '2a221e', 'leather')
    skin = Mat('skin', 'c8a088', 'skin')
    gold = Mat('gold', 'd8a038', 'gold')
    hat = Mat('hat', 'e8e0c4', 'leather', stain='7a6040')
    hatd = Mat('hatd', 'c8bc9c', 'leather')
    sun = Mat('sun', 'ffc040', 'glow')
    scarf = Mat('scarf', 'b02a22', 'cloth', stain='3a0a0a')
    steel = Mat('steel', '6e6e78', 'metal')
    wood = Mat('wood', '6a4428', 'wood')
    brass = Mat('brass', 'b88a3a', 'gold')
    silver = Mat('silver', 'dde2ee', 'metal')
    glove = Mat('glove', '2a221e', 'leather')
    legs(r, 1.5, trou, trou, top=12, l1=6, foot=boot)
    r.bone('body', (0, 12, 0))
    r.box('body', trou, 0, 10.5, 0, 5, 3, 3)
    r.box('body', coat, 0, 12.5, 0, 6, 1, 4, deco={'front': lambda F: (F.px(F.w // 2, 0, gold), F.px(F.w // 2 - 1, 0, (gold, -1)), F.px(F.w // 2 + 1, 0, (gold, -1)))})

    def hem(F):
        for i in range(F.w): F.px(i, F.h - 2, (gold, -.4 if i % 2 else .3), keep=True)
        F.rect(0, 0, 1, F.h, (robe, -.8)); F.rect(F.w - 1, 0, 1, F.h, (robe, -.8))
    for n, x in (('coatFL', 1.5), ('coatFR', -1.5)):
        r.bone(n, (x, 13, -1.8), 'body')
        r.box(n, robe, x, 3, -2, 3, 10, 1, deco={'front': hem})
    r.bone('coatB', (0, 13, 1.8), 'body')
    r.box('coatB', robed, 0, 2, 2, 6, 11, 1, deco={'front': hem, 'back': hem})
    r.bone('chest', (0, 13.5, 0), 'body')

    def sunmark(F):
        c = F.w // 2
        F.rect(c - 1, 2, 2, 2, sun)
        for i, j in ((c - 2, 1), (c + 1, 1), (c - 2, 4), (c + 1, 4), (c - 2, 2), (c + 1, 3), (c, 1), (c - 1, 4), (c - 2, 3), (c + 1, 2), (c - 1, 1), (c, 4)): F.px(i, j, (sun, -1.2))
        F.rect(0, 0, 1, F.h, (robe, -.8)); F.rect(F.w - 1, 0, 1, F.h, (robe, -.8))
        for i in range(1, F.w - 1): F.px(i, F.h - 1, (gold, -.3 if i % 2 else .3))
    r.box('chest', coat, 0, 13.5, 0, 6, 9, 3)
    r.box('chest', robe, 0, 14, -.5, 6, 8, 4, deco={'front': sunmark})
    # bandolier of silver shot across the chest
    for q in range(6):
        r.box('chest', coat, 2.4 - q * 1, 21.5 - q * 1.15, -2.6, 1, 1, 1)
        if q % 2: r.box('chest', silver, 2.4 - q * 1, 21.5 - q * 1.15, -3.4, 1, 1, 1)
    r.box('chest', Mat('pouch', '4a3020', 'leather'), -2.6, 13.5, -2.6, 2, 2, 1)
    r.bone('neck', (0, 22, 0), 'chest')
    r.box('neck', scarf, 0, 21, 0, 8, 2, 5)
    r.bone('scarfT', (2.5, 22, 2.8), 'neck')
    r.box('scarfT', scarf, 2.5, 12, 3, 2, 10, 1)
    r.bone('scarfT2', (3.5, 14, 3), 'scarfT')
    r.box('scarfT2', scarf, 3, 8, 3.2, 2, 6, 1)
    r.bone('head', (0, 22.5, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (hat, -.6))
        F.px(1, 2, '2a1a14'); F.px(4, 2, '2a1a14'); F.px(1, 1, -1.2); F.px(4, 1, -1.2)
        F.px(4, 2, sun)  # monocle lens burning on one eye
        F.px(3, 2, (brass, 0)); F.px(5, 2, (brass, -1)); F.px(3, 1, (brass, -1)); F.px(4, 1, (brass, .5)); F.px(5, 1, (brass, -1)); F.px(4, 3, (brass, -1))
        F.px(2, 3, -1.2); F.rect(1, 4, 4, 2, (Mat('beard', '4a3a2c', 'hair'), 0)); F.px(2, 4, '2a1a14'); F.px(3, 4, '2a1a14')
        F.px(0, 3, (skin, -.8)); F.px(0, 4, (skin, -.8)); F.px(5, 3, (skin, -1))
    r.box('head', skin, 0, 22.5, 0, 6, 6, 6, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, 1, (hat, -.6)),
                                                   'right': lambda F: F.rect(0, 0, F.w, 1, (hat, -.6))})
    r.box('head', hat, 0, 28, 0, 14, 1, 14, deco={'top': lambda F: [F.px(i, j, -.8) for i in range(3, F.w - 3) for j in range(3, F.h - 3)]})
    for s in (-1, 1): r.box('head', hatd, s * 6.5, 29, 0, 1, 2, 10)
    r.box('head', hat, 0, 29, 0, 6, 5, 6, deco={s: (lambda F: (F.rect(0, 0, F.w, 1, (gold, -1)), F.px(F.w // 2, 0, (gold, 1)))) for s in SIDES})
    r.bone('plume', (2, 32, 3), 'head')
    r.box('plume', Mat('plume', 'f2eee0', 'cloth'), 2, 29, 3.5, 1, 6, 3)
    arms(r, 3.5, 22, coat, coat, glove, 2, 6, 6, d=2)
    r.bone('gun', (-3.5, 10.5, 0), 'handR')
    r.box('gun', wood, -3.5, 9, 0, 2, 7, 3)
    r.box('gun', Mat('lock', '2a2a2e', 'metal'), -3.5, 7, -1.6, 2, 3, 1)
    r.box('gun', wood, -3.5, 2, 0, 2, 7, 3)
    r.box('gun', steel, -3.5, -8, 0, 1, 11, 1, deco={'front': lambda F: [F.px(0, j, silver) for j in range(1, F.h, 3)]})
    r.box('gun', steel, -3.5, -9, 0, 2, 2, 2)
    for y in (4, -2): r.box('gun', brass, -3.5, y, 0, 2, 1, 3)
    r.box('gun', sun, -3.5, 5, -1.6, 1, 2, 1)
    r.box('gun', brass, -3.5, 14.5, 0, 2, 1, 4)
    B = r.base
    B.update({'armR': (-30, 0, -10), 'foreR': (-72, 0, 0), 'handR': (-30, 0, 0), 'armL': (-40, 0, 24), 'foreL': (-86, 0, 0), 'handL': (-6, 0, 0),
              'chest': (3, 0, 0), 'head': (-3, 0, 0)})
    r.spring(['coatFL', 'coatFR', 'coatB'], 1.8, .35, (1, 0, 1), 32)
    r.spring(['scarfT', 'scarfT2'], 2.2, .3, (1, 0, 1), 40)
    r.spring(['plume'], 2.8, .3, (1, 0, 1), 28)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 18)

    def watch(t):
        sweep = W(t, 12, 1, .1)
        return merge(breathe(t, .8, 7), {'head': (0, sweep, 0), 'scarfT': (W(t, 3, 2, .3), 0, W(t, 6, 1, .2)), 'gun': (W(t, 2, 1, .5), 0, 0),
                                         'plume': (0, 0, W(t, 5, 1, .1))})
    loop(r, 'idle', 2.6, watch)

    def walk(t):
        p = stride(t, 24, .25, 30, 4)
        for k in ('armL', 'armR', 'foreL', 'foreR'): p.pop(k, None)
        p['coatFL'] = (pos(t, 22, 1, .75), 0, 0); p['coatFR'] = (pos(t, 22, 1, .25), 0, 0)
        p['gun'] = (W(t, 3, 2, .1), 0, 0)
        return p
    loop(r, 'walk', 1.1, walk)
    aim = rel(r, {'armR': (-62, 12, -4), 'foreR': (-28, 0, 0), 'handR': (0, 0, 0), 'armL': (-66, 0, 8), 'foreL': (-40, 0, 0), 'handL': (0, 0, 0)}, ARM)
    aim.update({'chest': (0, -22, 0), 'head': (-4, 24, 0), 'legL': (-18, 0, 0), 'legR': (10, 0, 0), 'shinL': (8, 0, 0)})
    recoil = dict(aim)
    recoil.update(rel(r, {'handR': (-16, 0, 0)}, ARM))
    recoil.update({'chest': (-8, -20, 0), 'head': (-10, 22, 0), 'legR': (16, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, aim), (.54, recoil), (.76, recoil), (1, {})], .54)
    kneel = merge({'chest': (24, 0, 0), 'head': (26, 0, 0), 'legL': (-70, 0, 0), 'shinL': (80, 0, 0), 'legR': (-10, 0, 0)},
                  rel(r, {'armR': (-10, 0, -10), 'foreR': (-40, 0, 0), 'handR': (-24, 0, 0), 'armL': (-20, 0, 14), 'foreL': (-30, 0, 0)}, ARM))
    up = merge({'chest': (-8, 0, 0), 'head': (-12, 0, 0)}, rel(r, {'armR': (-80, 0, -10), 'foreR': (-60, 0, 0), 'handR': (-30, 0, 0), 'armL': (-60, 0, 24), 'foreL': (-60, 0, 0)}, ARM))
    once(r, 'awaken', .7, [(0, kneel), (.3, shake(kneel, 3, 1)), (.62, up), (1, {})])
    return r

# ---------------------------------------------------------------- 2. Zealot Pyre-Bearer

def zealot_pyrebearer():
    r = Rig('fiend_zealot_pyrebearer', 1371)
    plate = Mat('plate', 'b4ac98', 'metal', dirt='2a2018', stain='3a2a1e')
    plated = Mat('plated', '86806e', 'metal', dirt='2a2018')
    tabard = Mat('tabard', 'e4d6aa', 'tatter', rag=2, stain='3a2a18')
    tabd = Mat('tabd', 'b8a47a', 'tatter', rag=3, stain='2a1a10')
    gold = Mat('gold', 'd8a038', 'gold')
    sun = Mat('sun', 'ffb030', 'glow')
    leather = Mat('leather', '2e2420', 'leather')
    copper = Mat('copper', 'a8643a', 'metal', stain='3a5a3a')
    hose = Mat('hose', '1a1614', 'leather')
    iron = Mat('iron', '3a3a42', 'metal', stain='5a3018')
    wood = Mat('wood', '5a3e24', 'wood')
    ember = Mat('ember', 'ff6a1e', 'glow')
    flame = Mat('flame', 'ff9a1e', 'flame')
    glass = Mat('glass', 'ffcf70', 'glow')
    void = '0a0806'
    legs(r, 2.3, plated, plate, w=3, d=3, top=13, l1=6)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, plated, s * 2.3, 0, -.5, 3, 2, 4)
        r.box('shin' + k, plate, s * 2.3, 5, -2, 3, 3, 1)  # knee cop
        r.box('leg' + k, gold, s * 2.3, 5.2, -2, 1, 1, 1)
    r.bone('body', (0, 13, 0))
    r.box('body', leather, 0, 11, 0, 7, 3, 4)
    r.box('body', leather, 0, 13, 0, 8, 1, 5, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 1, gold), F.px(F.w // 2, 0, (gold, 1)))})

    def cross(F):
        c = F.w // 2
        for j in range(1, F.h - 1): F.px(c, j, sun); F.px(c - 1, j, (sun, -1.4)) if j in (3, 4) else None
        for i in range(1, F.w - 1): F.px(i, 3, sun)
        F.px(c, 3, (sun, 1.2))
        for j in range(F.h): F.px(0, j, (tabard, -.9)); F.px(F.w - 1, j, (tabard, -.9))
        for i in range(F.w): F.px(i, F.h - 1, (gold, .3 if i % 2 else -.4))
    for n, z, sg in (('tabF', -2.7, 1), ('tabB', 2.7, 0)):
        r.bone(n, (0, 13, z), 'body')
        r.box(n, tabard if sg else tabd, 0, 3, z, 6, 10, 1, deco={'front': cross} if sg else None)
    r.bone('chest', (0, 14, 0), 'body')

    def cuirass(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, 1)
        for i in range(1, F.w - 1):
            F.px(i, 1, (gold, -.4)); F.px(i, F.h - 3, (plated, -1))
        F.px(c - 1, F.h - 2, (plated, -.6)); F.px(c + 1, F.h - 2, (plated, -.6))
    r.box('chest', plate, 0, 14, 0, 9, 9, 5, deco={'front': cuirass})
    for s in (-1, 1):
        r.box('chest', plate, s * 6.2, 21, 0, 5, 3, 6, deco={'top': lambda F: [F.px(i, 0, gold) for i in range(F.w)]})
        r.box('chest', plated, s * 6.8, 19.5, 0, 5, 2, 7)
        r.box('chest', gold, s * 7.7, 22, 0, 1, 1, 2)
    # fuel tank on the back with a hose to the brazier
    r.box('chest', copper, 0, 14.5, 3.8, 5, 9, 3, deco={'back': lambda F: [F.px(i, 2, (gold, -.3)) or F.px(i, F.h - 3, (gold, -.3)) for i in range(F.w)]})
    r.box('chest', iron, 0, 23.5, 3.8, 2, 1, 2)
    for k, (x, y, z) in enumerate([(-1.5, 24, 3.3), (-3, 24, 1.6), (-5, 23.3, 0), (-7, 22, -1)]):
        r.box('chest', hose, x, y, z, 1, 1, 2 if k < 3 else 1)
    r.bone('head', (0, 23, 0), 'chest')

    def helm(F):
        c = F.w // 2
        F.rect(0, 3, F.w, 1, void)
        F.px(1, 3, sun); F.px(F.w - 2, 3, sun)
        for j in range(3, F.h - 1): F.px(c, j, void)
        F.px(c - 2, 5, void); F.px(c + 2, 5, void); F.px(c - 2, 6, void); F.px(c + 2, 6, void)
        F.rect(c - 1, 0, 3, 2, gold); F.px(c, 1, (sun, -.5)); F.px(c, 0, (gold, 1))
        for i in range(F.w): F.px(i, 2, (plated, -.6))
    r.box('head', plate, 0, 23, 0, 7, 8, 7, deco={'front': helm, 'left': lambda F: F.rect(0, 3, F.w, 1, void), 'right': lambda F: F.rect(0, 3, F.w, 1, void)})
    r.box('head', plated, 0, 31, 0, 5, 1, 5)
    r.box('head', gold, 0, 32, 0, 1, 2, 1)
    r.box('head', gold, 0, 24.5, -3.8, 1, 3, 1)
    arms(r, 5.5, 22, plated, plate, leather, 3, 6, 6, d=3)
    r.bone('lance', (-5.5, 10.5, 0), 'handR')
    r.box('lance', wood, -5.5, 1, 0, 1, 24, 1, deco={'left': lambda F: [F.px(0, j, (iron, 0)) for j in range(1, F.h, 6)],
                                                     'right': lambda F: [F.px(0, j, (iron, 0)) for j in range(1, F.h, 6)]})
    r.box('lance', iron, -5.5, -1, 0, 1, 2, 1)
    r.box('lance', gold, -5.5, 9, 0, 2, 1, 2)
    r.box('lance', iron, -5.5, 25, 0, 3, 1, 3)
    r.box('lance', iron, -5.5, 26, 0, 7, 2, 7, deco={'top': lambda F: [F.px(i, j, (iron, -1.2)) for i in range(1, F.w - 1) for j in range(1, F.h - 1)]})
    r.box('lance', ember, -5.5, 28, 0, 5, 1, 5)
    for sx in (-1, 1):
        for sz in (-1, 1): r.box('lance', iron, -5.5 + sx * 3, 28, sz * 3, 1, 4, 1)
    r.bone('flame', (-5.5, 28.5, 0), 'lance')
    r.box('flame', flame, -5.5, 28.5, 0, 5, 3, 5)
    r.box('flame', flame, -5.5, 31.5, 0, 3, 3, 3)
    r.box('flame', flame, -5, 34.5, -.5, 1, 2, 1)
    r.bone('flask', (5.5, 11, -1), 'handL')
    r.box('flask', copper, 5.5, 9, -1.5, 2, 1, 2)
    r.box('flask', glass, 5.5, 10, -1.5, 2, 3, 2)
    r.box('flask', copper, 5.5, 13, -1.5, 2, 1, 2)
    B = r.base
    B.update({'armR': (-8, 0, -6), 'foreR': (-18, 0, 0), 'armL': (-36, 0, 8), 'foreL': (-74, 0, 0), 'chest': (3, 0, 0), 'head': (-2, 0, 0), 'lance': (24, 0, 0)})
    B.update(sides('leg', (0, 0, 3)))
    r.spring(['tabF', 'tabB'], 1.6, .35, (1, 0, 1), 30)
    r.spring(['flame'], 3.4, .25, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 2.6, .35, (1, 0, 1), 16)

    def stoke(t):
        return merge(breathe(t, 1.1, 5), {'flame': (W(t, 9, 4), 0, W(t, 8, 3, .2)), 'lance': (W(t, 2, 1, .4), 0, W(t, 1.5, 1, .2)),
                                          'head': (0, W(t, 7, 1, .15), 0)})
    loop(r, 'idle', 2.8, stoke)

    def walk(t):
        p = stride(t, 17, .2, 20, 3)
        for k in ('armL', 'armR', 'foreL', 'foreR'): p.pop(k, None)
        p['flame'] = (10 + W(t, 8, 2), 0, W(t, 6, 1, .3))
        p['lance'] = (W(t, 4, 2), 0, 0)
        p['tabF'] = (pos(t, 12, 1, .5), 0, 0)
        return p
    loop(r, 'walk', 1.4, walk)
    wind = merge(rel(r, {'armR': (-34, 0, -6), 'foreR': (-40, 0, 0), 'armL': (-50, 0, 14), 'foreL': (-60, 0, 0)}, ARM), {'lance': (34 - 24, 0, 0), 'chest': (-10, -20, 0), 'head': (0, 14, 0), 'flame': (-30, 0, 0), 'legL': (-12, 0, 0)})
    thrust = merge(rel(r, {'armR': (6, 0, -4), 'foreR': (-30, 0, 0), 'armL': (-24, 0, 6), 'foreL': (-70, 0, 0)}, ARM),
                   {'lance': (112 - 24, 0, 0), 'chest': (14, 22, 0), 'head': (-6, -10, 0), 'flame': (46, 0, 0), 'legL': (-30, 0, 0), 'legR': (16, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, wind), (.54, thrust), (.76, thrust), (1, {})], .54)
    kneel = merge({'chest': (26, 0, 0), 'head': (30, 0, 0), 'legL': (-70, 0, 0), 'shinL': (78, 0, 0), 'lance': (-24, 0, 0)}, rel(r, {'armR': (-10, 0, -4), 'foreR': (-6, 0, 0)}, ARM))
    rise = merge({'chest': (-12, 0, 0), 'head': (-26, 0, 0), 'lance': (128 - 24, 0, 0), 'flame': (-20, 0, 0)}, rel(r, {'armR': (-118, 0, -10), 'foreR': (-10, 0, 0), 'armL': (-120, 0, 24), 'foreL': (-30, 0, 0)}, ARM))
    once(r, 'awaken', .7, [(0, kneel), (.3, shake(kneel, 3, 1)), (.62, rise), (.8, rise), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Crypt Arbalist

def crypt_arbalist():
    r = Rig('fiend_crypt_arbalist', 1372)
    bone = Mat('bone', 'd4ccb2', 'bone', ring=3, stain='6a5a3a')
    boned = Mat('boned', 'aea68c', 'bone', ring=2)
    rust = Mat('rust', '7a5640', 'metal', stain='7a3a18', dirt='4a2a14')
    rustd = Mat('rustd', '5a4030', 'metal', dirt='3a2010')
    hood = Mat('hood', '3a342c', 'tatter', rag=3)
    hoodd = Mat('hoodd', '2a2620', 'tatter', rag=4)
    wood = Mat('wood', '5a4028', 'wood')
    woodd = Mat('woodd', '3e2a18', 'wood')
    leather = Mat('leather', '4a3424', 'leather')
    iron = Mat('iron', '5e5e66', 'metal', stain='5a3018')
    feather = Mat('feather', 'c8c0b0', 'cloth')
    eye = Mat('eye', 'a4ffb8', 'glow')
    void = Mat('void', '0e0c0c', 'plain')
    sock, string = '0e0c0c', 'e0d8c8'
    legs(r, 2.2, bone, boned, w=2, d=2, top=13, l1=6, foot=boned)
    r.box('shinL', rust, 2.2, 1.5, -1.5, 2, 5, 1, deco={'front': lambda F: [F.px(0, 0, (rust, 1.5)), F.px(1, F.h - 1, (rust, 1.5))]})
    r.box('legR', rustd, -2.2, 3, -1.5, 2, 2, 1)
    r.bone('body', (0, 13, 0))
    r.box('body', bone, 0, 11, 0, 5, 2, 3)
    r.box('body', leather, 0, 12, 0, 7, 1, 4, deco={'front': lambda F: (F.px(F.w // 2, 0, (iron, 1)), F.px(F.w // 2 - 1, 0, (iron, 0)))})
    r.bone('loin', (0, 12, -2.2), 'body')
    r.box('loin', hoodd, 0, 5, -2.4, 4, 7, 1)
    r.bone('quiver', (-4.5, 13, 1.5), 'body')
    r.box('quiver', leather, -4.5, 6.5, 1.5, 3, 7, 3, deco={'front': lambda F: [F.px(i, 1, (iron, .6)) for i in range(F.w)]})
    for dx, h in ((-.8, 3), (.2, 4), (1.1, 2)):
        r.box('quiver', wood, -4.5 + dx, 13.5, 1.5, 1, h, 1)
        r.box('quiver', iron, -4.5 + dx, 13.5 + h, 1.5, 1, 1, 1)
        r.box('quiver', feather, -4.5 + dx, 13.5, 2.5, 1, 2, 1)
    r.bone('chest', (0, 14, 0), 'body')

    def ribs(F):
        for j in range(F.h):
            for i in range(F.w):
                if j % 2 == 0 or i in (0, F.w - 1) and j % 4 == 1: F.px(i, j, (bone, -.3 * (i in (0, F.w - 1)) - .4 * (j > F.h - 3)))
                else: F.px(i, j, None)
    r.box('chest', void, 0, 14.5, 0, 5, 7, 2)
    r.box('chest', bone, 0, 14, 0, 7, 8, 4, deco={'front': ribs, 'back': ribs, 'left': ribs, 'right': ribs, 'top': lambda F: None})
    r.box('chest', boned, 0, 14, 1.7, 1, 9, 1)
    r.box('chest', boned, 0, 15, -2.3, 1, 6, 1)
    r.box('chest', rust, 1.5, 15, -2.6, 4, 4, 1, deco={'front': lambda F: (F.px(0, 0, (rust, 1.6)), F.px(F.w - 1, 0, (rust, 1.6)), F.px(0, F.h - 1, (rustd, -.5)), F.rect(0, F.h - 2, F.w, 1, (rustd, 0)))})
    for q in range(5): r.box('chest', leather, 2.8 - q * 1.2, 21.3 - q * 1.4, -2.7, 1, 1, 1)
    r.box('chest', hoodd, 0, 21.2, 0, 11, 2, 6, deco={'bottom': lambda F: None})
    r.box('chest', bone, -4, 21, 0, 3, 1, 3)
    # rusted pauldron over a bone spur on the left shoulder
    r.box('chest', rust, 5, 21.5, 0, 6, 3, 6, deco={'top': lambda F: [F.px(i, 0, (rust, 1.4)) for i in range(F.w)]})
    r.box('chest', rustd, 5.5, 20.5, 0, 6, 1, 7)
    for dz in (-1.5, 1.5): r.box('chest', iron, 6, 24.5, dz, 1, 2, 1)
    r.box('chest', bone, 8.3, 21, 0, 1, 3, 1)
    r.bone('head', (0, 22, 0), 'chest')

    def skull(F):
        F.px(1, 1, sock); F.px(F.w - 2, 1, sock); F.px(1, 2, eye); F.px(F.w - 2, 2, eye); F.px(1, 3, sock) if False else None
        F.px(F.w // 2, 3, sock); F.px(F.w // 2 - 1, 3, (bone, -1)) if F.w > 4 else None
        for i in range(F.w): F.px(i, F.h - 1, string if i % 2 == 0 else sock)
    r.box('head', bone, 0, 22, 0, 6, 5, 5, deco={'front': skull, 'left': lambda F: F.px(1, 2, sock), 'right': lambda F: F.px(F.w - 2, 2, sock)})
    r.box('head', hood, 0, 21.5, 1, 8, 8, 7, deco={'front': lambda F: F.rect(1, 1, F.w - 2, F.h - 1, None), 'bottom': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, None)})
    r.box('head', hood, 0, 29.5, 2.5, 5, 2, 5)
    r.bone('hoodTail', (0, 28, 4.5), 'head')
    r.box('hoodTail', hood, 0, 19, 4.7, 6, 9, 1)
    r.bone('cloak', (0, 21, 3), 'chest')
    r.box('cloak', hoodd, 0, 6, 3.4, 8, 15, 1)
    arms(r, 4.5, 22, bone, boned, boned, 2, 6, 6, d=2)
    r.bone('xbow', (-4.5, 10.5, 0), 'handR')
    r.box('xbow', wood, -4.5, -3, 0, 2, 16, 3, deco={'left': lambda F: [F.px(i, F.h - 1, (woodd, -.5)) for i in range(F.w)]})
    r.box('xbow', iron, -4.5, 7, 0, 2, 2, 4)
    r.box('xbow', woodd, -4.5, -5, 0, 10, 2, 2, deco={'front': lambda F: [F.px(i, 0, (wood, 1)) for i in range(F.w)]})
    for sx in (-1, 1): r.box('xbow', woodd, -4.5 + sx * 4.5, -5, 0, 1, 4, 2)
    r.box('xbow', Mat('cord', 'e0d8c8', 'cloth'), -4.5, -1.5, 1, 8, 1, 1)
    r.box('xbow', iron, -4.5, -6, 0, 3, 1, 3)
    r.box('xbow', wood, -4.5, -3, -1.5, 1, 12, 1)
    r.box('xbow', iron, -4.5, -5, -1.5, 1, 2, 1)
    r.box('xbow', feather, -4.5, 7, -1.5, 1, 2, 1)
    B = r.base
    B.update({'chest': (9, 0, 0), 'head': (-7, 0, 0), 'quiver': (0, 0, -12), 'armR': (-26, 0, -8), 'foreR': (-68, 0, 0), 'handR': (0, 0, 0),
              'armL': (-40, 0, 16), 'foreL': (-70, 0, 0), 'legL': (-14, 0, 5), 'legR': (10, 0, -5), 'shinL': (14, 0, 0), 'shinR': (-8, 0, 0)})
    r.spring(['cloak', 'hoodTail', 'loin'], 1.8, .3, (1, 0, 1), 35)
    r.spring(['quiver'], 3, .35, (1, 0, 1), 12)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 16)
    loop(r, 'idle', 3, lambda t: merge(breathe(t, .9, 8), {'head': (0, 0, W(t, 4, 1, .6)), 'xbow': (W(t, 2, 1, .4), 0, 0)}))

    def walk(t):
        p = stride(t, 20, .2, 26, 4)
        for k in ('armL', 'armR', 'foreL', 'foreR', 'legL', 'legR'): p.pop(k, None)
        p['legL'] = (W(t, -20), 0, 0); p['legR'] = (W(t, 20), 0, 0)
        p['loin'] = (pos(t, 16, 1, .5), 0, 0)
        return p
    loop(r, 'walk', 1.2, walk)
    aim = merge(rel(r, {'armR': (-62, 10, -4), 'foreR': (-28, 0, 0), 'handR': (0, 0, 0), 'armL': (-72, 0, 12), 'foreL': (-30, 0, 0)}, ARM),
                {'chest': (-10, -16, 0), 'head': (-2, 16, 0), 'legL': (-6, 0, 0), 'legR': (6, 0, 0)})
    kick = dict(aim)
    kick.update(rel(r, {'handR': (-20, 0, 0)}, ARM))
    kick.update({'chest': (-16, -14, 0), 'head': (-8, 12, 0), 'quiver': (0, 0, 8)})
    once(r, 'strike', .5, [(0, {}), (.34, aim), (.54, kick), (.76, kick), (1, {})], .54)
    sit = merge({'chest': (28, 0, 0), 'head': (38, 0, 0), 'legL': (-56, 0, 0), 'shinL': (76, 0, 0), 'legR': (-56, 0, 0), 'shinR': (76, 0, 0)}, rel(r, {'armR': (-10, 0, -8), 'foreR': (-30, 0, 0), 'armL': (-20, 0, 16), 'foreL': (-30, 0, 0)}, ARM))
    once(r, 'awaken', .7, [(0, sit), (.3, shake(sit, 5, 1)), (.6, {'chest': (-14, 0, 0), 'head': (-14, 22, 0)}), (1, {})])
    return r


# ---------------------------------------------------------------- 4. Pyre Archer

def pat_hu_scorch(m, f, i, j, A, C, s):
    """Scorched cloth: tatter with embers only in the lower fifth and the odd spark above."""
    r = PATS['tatter'](m, f, i, j, A, C, s)
    if r is None: return None
    if f in SIDES and C >= 5:
        h = j / (C - 1)
        if h > .78 and (i + j + s) % 3 == 0: return 0, (lit('ff6a1e') if h > .9 else rgb('9a3010'))
        if (i * 5 + j * 7 + s) % 41 == 0: return 0, lit('ff8a2a')
    return r


add_pattern('hu_scorch', pat_hu_scorch, 'cloth')


def pyre_archer():
    r = Rig('fiend_pyre_archer', 1373)
    char = Mat('char', '8e7e6e', 'bone', ring=3, stain='221814', dirt='221814')
    chard = Mat('chard', '63554a', 'bone', ring=2, stain='140e0c')
    shroud = Mat('shroud', '3a302a', 'hu_scorch', rag=4)
    shroudd = Mat('shroudd', '2a2320', 'hu_scorch', rag=5)
    wood = Mat('wood', '4a2e1c', 'wood', stain='140e0c')
    leather = Mat('leather', '3a2a20', 'leather')
    ember = Mat('ember', 'ff6a1e', 'glow')
    hot = Mat('hot', 'ffc070', 'glow')
    flame = Mat('flame', 'ff8a1e', 'flame')
    string = Mat('string', 'cdb48c', 'cloth')
    sock = '0a0606'

    def cracks(F):
        for k in range(F.w * F.h // 14 + 1):
            i, j = (k * 5 + 1) % F.w, (k * 3 + 2) % F.h
            F.px(i, j, ember if k % 3 else hot)
    legs(r, 1.5, char, chard, w=1, d=1, top=12, l1=6)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('shin' + k, chard, s * 1.5, 0, -.5, 2, 1, 3)
    r.bone('body', (0, 12, 0))
    r.box('body', char, 0, 11, 0, 5, 2, 2)
    r.box('body', leather, 0, 12.5, 0, 6, 1, 3, deco={'front': lambda F: F.px(F.w // 2, 0, ember)})
    r.bone('loin', (0, 12, -1.6), 'body')
    r.box('loin', shroudd, 0, 6, -1.9, 4, 6, 1)
    r.bone('chest', (0, 13, 0), 'body')

    def ribs(F):
        for j in range(F.h):
            for i in range(F.w):
                if j % 2 == 0: F.px(i, j, (char, -.3 * (i in (0, F.w - 1))))
                else: F.px(i, j, None)
        F.px(1, 2, ember); F.px(F.w - 2, 4, ember)
    r.box('chest', Mat('core', 'ff5a14', 'glow'), 0, 15.5, 0, 3, 4, 1)
    r.box('chest', char, 0, 13, .5, 1, 9, 1)
    r.box('chest', char, 0, 13.5, 0, 6, 7, 3, deco={'front': ribs, 'back': ribs, 'left': ribs, 'right': ribs, 'top': lambda F: None})
    r.box('chest', shroud, 0, 20, 0, 9, 3, 5)
    r.bone('shroud', (0, 21, 2.5), 'chest')
    r.box('shroud', shroud, 0, 5, 3.2, 7, 16, 1)
    r.bone('shroud2', (0, 6, 3.2), 'shroud')
    r.box('shroud2', shroudd, 0, -1, 3.4, 6, 7, 1)
    r.bone('head', (0, 21.5, 0), 'chest')

    def skull(F):
        F.px(1, 1, sock); F.px(F.w - 2, 1, sock); F.px(1, 2, ember); F.px(F.w - 2, 2, ember)
        F.px(1, 1, (hot, 0)); F.px(F.w - 2, 1, (hot, 0))
        F.px(F.w // 2, 3, sock)
        for i in range(F.w): F.px(i, F.h - 1, 'd8c0a0' if i % 2 == 0 else sock)
        F.px(0, 0, (char, -1)); F.px(F.w - 1, 0, (char, -1)); F.px(3, 0, (chard, -1))
    r.box('head', char, 0, 21.5, 0, 5, 5, 5, deco={'front': skull, 'left': lambda F: (F.px(1, 2, sock), cracks(F)), 'right': lambda F: F.px(F.w - 2, 2, sock),
                                                    'top': cracks})
    r.bone('flameH', (0, 26.5, 0), 'head')
    r.box('flameH', flame, 0, 26.5, 0, 5, 1, 5)
    for x, z, h in ((-2, 0, 3), (0, -1, 4), (2, 0, 3), (0, 2, 3), (1, -2, 2)): r.box('flameH', flame, x, 27.5, z, 1, h, 1)
    arms(r, 3.5, 21, char, chard, chard, 1, 6, 6)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('flame' + k, (s * 3.5, 9.5, 0), 'hand' + k)
        r.box('flame' + k, flame, s * 3.5, 8, 0, 2, 2, 2)
        r.box('flame' + k, flame, s * 3.5, 10, 0, 1, 2, 1)
    # the flaming longbow, vertical in the hand frame; the arrow lies along z
    r.bone('bow', (3.5, 8.5, 0), 'handL')
    r.box('bow', leather, 3.5, 6, -1.4, 2, 4, 2)
    for y, h, z in ((10, 5, -2.2), (15, 4, -.8), (1, 5, -2.2), (-3, 4, -.8)): r.box('bow', wood, 3.5, y, z, 2, h, 2)
    r.box('bow', ember, 3.5, 12, -3.3, 1, 1, 1)
    r.box('bow', ember, 3.5, 3, -3.3, 1, 1, 1)
    r.box('bow', string, 3.5, -4, 1.6, 1, 23, 1)
    r.bone('bflameU', (3.5, 19, -.8), 'bow')
    r.box('bflameU', flame, 3.5, 19, -.8, 3, 3, 3)
    r.box('bflameU', flame, 3.5, 22, -.8, 1, 2, 1)
    r.bone('bflameD', (3.5, -4, -.8), 'bow')
    r.box('bflameD', flame, 3.5, -7, -.8, 3, 3, 3)
    r.box('bflameD', flame, 3.5, -9, -.8, 1, 2, 1)
    r.box('bow', wood, 3.5, 7.5, -3, 1, 1, 12)
    r.box('bow', flame, 3.5, 7, -6.5, 2, 2, 2)
    r.box('bow', flame, 3.5, 8, -8.5, 1, 1, 1)
    B = r.base
    B.update({'armL': (-30, 0, 10), 'foreL': (-40, 0, 0), 'bow': (60, 38, 0), 'armR': (-10, 0, -6), 'foreR': (-20, 0, 0), 'head': (6, 0, 0), 'chest': (6, 0, 0)})
    r.spring(['shroud', 'shroud2', 'loin'], 1.8, .3, (1, 0, 1), 38)
    r.spring(['flameH', 'flameL', 'flameR', 'bflameU', 'bflameD'], 3.4, .25, (1, 0, 1), 32)

    def smoulder(t):
        return merge(breathe(t, .8, 10), {'head': (0, 0, W(t, 5, 1, .6)), 'flameH': (W(t, 8, 4), 0, W(t, 7, 3, .2)), 'flameL': (W(t, 12, 3), 0, W(t, 8, 2)),
                                          'flameR': (W(t, 10, 3, .3), 0, W(t, 9, 2, .1)), 'bflameU': (W(t, 10, 4), 0, W(t, 7, 3)), 'bflameD': (W(t, 9, 4, .5), 0, 0)})
    loop(r, 'idle', 2.4, smoulder)
    loop(r, 'walk', 1.0, lambda t: merge(stride(t, 24, .4, 30, 4), {'flameH': (-12 + W(t, 8, 2), 0, 0), 'flameL': (-14, 0, 0), 'flameR': (-14, 0, 0)}))
    # armL + foreL total -92 with the bow turned +92 keeps it upright; armR draws the string to the cheek
    draw = merge(rel(r, {'armL': (-88, -14, 6), 'foreL': (-4, 0, 0), 'bow': (92, 8, 0), 'armR': (-84, 34, 4), 'foreR': (-112, 0, 0)}, ('armL', 'foreL', 'bow', 'armR', 'foreR')),
                 {'chest': (0, 28, 0), 'head': (-8, -26, 0), 'flameH': (-14, 0, 0), 'legL': (-12, 0, 0), 'legR': (8, 0, 0)})
    loose = dict(draw)
    loose.update(rel(r, {'armR': (-70, 14, 4), 'foreR': (-40, 0, 0)}, ('armR', 'foreR')))
    loose.update({'chest': (4, 22, 0), 'head': (-6, -20, 0), 'flameH': (-26, 0, 0), 'flameR': (30, 0, 0), 'bflameU': (-18, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, draw), (.54, loose), (.74, loose), (1, {})], .54)
    sit = merge({'chest': (30, 0, 0), 'head': (40, 0, 0), 'flameH': (20, 0, 0)}, sides('leg', (-60, 0, 0)), sides('shin', (80, 0, 0)), sides('arm', (20, 0, 0)))
    once(r, 'awaken', .7, [(0, sit), (.3, shake(sit, 6, 1)), (.6, {'chest': (-10, 0, 0), 'head': (-20, 20, 0), 'flameH': (-24, 0, 0), 'flameL': (-30, 0, 0), 'flameR': (-30, 0, 0)}), (1, {})])
    return r


# ---------------------------------------------------------------- 5. Grave Champion

def pits(m, n=1):
    """Deco for pitted plate: scattered dark pockmarks and a few rust streaks."""
    def f(F):
        for i in range(F.w):
            for j in range(F.h):
                h = hsh(i, j, n)
                if h % 13 == 0: F.px(i, j, (m, -1.6))
                elif h % 29 == 1: F.px(i, j, '7a3a18')
    return f


def grave_champion():
    r = Rig('fiend_grave_champion', 1374)
    rust = Mat('rust', '6e625a', 'metal', dirt='5a3018', stain='7a3a18')
    rustd = Mat('rustd', '4a4240', 'metal', dirt='5a3018')
    bone = Mat('bone', 'cfc6aa', 'bone', ring=3, stain='6a5a3a')
    boned = Mat('boned', 'a89f84', 'bone', ring=2)
    tab = Mat('tab', '5a1a20', 'tatter', rag=4, stain='1a0408')
    tabd = Mat('tabd', '3e1218', 'tatter', rag=5)
    leather = Mat('leather', '2e2420', 'leather')
    blade = Mat('blade', '8a8478', 'metal', stain='7a3a18')
    gold = Mat('gold', '8a7040', 'gold')
    core = Mat('core', 'ff5028', 'glow')
    eye = Mat('eye', 'ff4a2a', 'glow')
    void = '0a0808'
    legs(r, 2.8, rustd, rust, w=3, d=3, top=15, l1=7)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, rustd, s * 2.8, 0, -.5, 3, 2, 4)
        r.box('shin' + k, boned, s * 2.8, 7.2, -.5, 2, 1, 2)
        r.box('shin' + k, rust, s * 2.8, 6, -1.8, 3, 3, 1, deco={'front': pits(rust, 3)})
    r.bone('body', (0, 15, 0))
    r.box('body', boned, 0, 12, 0, 6, 3, 4)
    r.box('body', leather, 0, 15, 0, 9, 1, 6, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 1, gold), F.px(F.w // 2, 0, (gold, 1)))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('tass' + k, (s * 3.6, 15, -2.8), 'body')
        r.box('tass' + k, rust, s * 3.6, 8, -3, 3, 7, 1, deco={'front': pits(rust, 5)})
    r.bone('cloak', (0, 26, 3.4), 'body')
    r.box('cloak', tab, 0, 6, 3.8, 11, 20, 1)
    r.bone('cloak2', (0, 6, 3.8), 'cloak')
    r.box('cloak2', tabd, 0, -1, 4, 10, 7, 1)
    r.bone('chest', (0, 15, 0), 'body')

    def breast(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, (rust, 1))
        # an open cage over the burning core
        F.rect(2, 2, F.w - 4, 5, None)
        for i in (2, c, F.w - 3):
            for j in range(2, 7): F.px(i, j, (rust, .6))
        F.rect(1, F.h - 2, F.w - 2, 1, (rustd, -.6))
        pits(rust, 7)(F)
    r.box('chest', core, 0, 18, -1, 5, 5, 4)
    r.box('chest', boned, 0, 16, 1.5, 2, 9, 2)
    r.box('chest', rust, 0, 16, 0, 10, 9, 6, deco={'front': breast, 'back': pits(rust, 9), 'left': pits(rust, 2), 'right': pits(rust, 4)})
    for s in (-1, 1):
        r.box('chest', rust, s * 6.8, 24.5, 0, 6, 4, 8, deco={'top': pits(rust, 11), 'front': pits(rust, 12), 'left': pits(rust, 13), 'right': pits(rust, 14)})
        r.box('chest', rustd, s * 7.4, 23, 0, 6, 2, 9)
        r.box('chest', boned, s * 9, 27, 0, 1, 3, 1)
        r.box('chest', boned, s * 6, 28.5, 0, 1, 2, 1)
    r.box('chest', boned, 0, 25, 0, 4, 1, 4)
    r.bone('head', (0, 26, 0), 'chest')

    def visor(F):
        F.rect(0, 2, F.w, 1, void); F.px(1, 2, eye); F.px(F.w - 2, 2, eye)
        for j in range(3, F.h - 1): F.px(F.w // 2, j, void)
        for j in (4, 5): F.px(1, j, void); F.px(F.w - 2, j, void)
        F.rect(0, 0, F.w, 1, 1)
    r.box('head', rust, 0, 26, 0, 7, 8, 7, deco={'front': visor, 'top': pits(rust, 2), 'left': pits(rust, 15), 'right': pits(rust, 16)})
    r.box('head', rustd, 0, 34, 0, 3, 1, 7)
    # horns: base, bend, tip
    for s in (-1, 1):
        r.box('head', boned, s * 4.5, 30, 0, 2, 2, 2)
        r.box('head', bone, s * 5.8, 31.5, 0, 2, 3, 2)
        r.box('head', bone, s * 6.6, 34.5, 0, 1, 3, 1)
    arms(r, 6.8, 25, rustd, rust, leather, 3, 7, 7, d=3)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('arm' + k, boned, s * 6.8, 17.2, 0, 2, 1, 2)
    r.bone('sword', (-6.8, 11.5, 0), 'handR')
    r.box('sword', leather, -6.8, 5, 0, 1, 7, 1)
    r.box('sword', gold, -6.8, 3, 0, 2, 2, 2)
    r.box('sword', rustd, -6.8, 13, 0, 10, 2, 2, deco={'front': lambda F: [F.px(i, 0, (rust, 1)) for i in range(F.w)]})
    r.box('sword', rustd, -11.8, 12, 0, 1, 4, 2)
    r.box('sword', rustd, -1.8, 12, 0, 1, 4, 2)

    def notched(F):
        for j in range(F.h):
            F.px(0, j, 1.5); F.px(F.w - 1, j, -.8)
            if j % 6 == 2: F.px(F.w - 1, j, None) if F.w > 2 else None
            if j % 5 == 1: F.px(F.w - 2 if F.w > 2 else 0, j, '8a4a2a')
    r.box('sword', blade, -6.8, 15, 0, 3, 28, 1, deco={'front': lambda F: (F.rect(1, 0, 1, F.h, (blade, 1)), [F.px(0, j, (blade, -1)) for j in range(0, F.h, 5)] ), 'left': notched, 'right': notched})
    r.box('sword', blade, -6.8, 43, 0, 1, 1, 1)
    B = r.base
    B.update({'armR': (-10, 0, -6), 'foreR': (-50, 0, 0), 'sword': (68, 0, 0), 'armL': (-20, 0, 18), 'foreL': (-66, 0, 0), 'head': (8, 0, 0), 'chest': (6, 0, 0)})
    B.update(sides('leg', (0, 0, 2)))
    r.spring(['cloak', 'cloak2', 'tassL', 'tassR'], 1.5, .32, (1, 0, 1), 35)
    loop(r, 'idle', 3.4, lambda t: merge(breathe(t, 1.1, 5), {'sword': (W(t, 2.5, 1, .2), 0, 0), 'head': (0, W(t, 7, 1, .3), 0)}))

    def walk(t):
        p = stride(t, 20, .2, 24, 5)
        for k in ('armL', 'armR', 'foreL', 'foreR'): p.pop(k, None)
        p['sword'] = (W(t, 4, 2), 0, 0)
        p['tassL'] = (pos(t, 16, 1, .5), 0, 0); p['tassR'] = (pos(t, 16, 1, 0), 0, 0)
        return p
    loop(r, 'walk', 1.5, walk)
    # overhead cleave. Totals: arm chain, then the blade turned so its net lean is -40 (back) at the wind-up and +105 (down in front) at the hit.
    wind = merge(rel(r, {'armR': (-150, 0, -12), 'foreR': (-14, 0, 0), 'sword': (124, 0, 0), 'armL': (-148, 0, 28), 'foreL': (-30, 0, 0)}, ('armR', 'foreR', 'sword', 'armL', 'foreL')),
                 {'chest': (-18, -12, 0), 'head': (-10, 8, 0), 'legL': (-14, 0, 0), 'legR': (10, 0, 0)})
    hit = merge(rel(r, {'armR': (-48, 0, -4), 'foreR': (-18, 0, 0), 'sword': (171, 0, 0), 'armL': (-52, 0, 16), 'foreL': (-30, 0, 0)}, ('armR', 'foreR', 'sword', 'armL', 'foreL')),
                {'chest': (20, 12, 0), 'head': (-14, -8, 0), 'legL': (-30, 0, 0), 'legR': (22, 0, 0)})
    once(r, 'strike', .6, [(0, {}), (.36, wind), (.56, hit), (.78, hit), (1, {})], .56)
    kneel = merge({'chest': (26, 0, 0), 'head': (30, 0, 0), 'legL': (-70, 0, 0), 'shinL': (80, 0, 0)}, rel(r, {'armR': (-30, 0, -6), 'foreR': (-40, 0, 0), 'sword': (70, 0, 0)}, ('armR', 'foreR', 'sword')))
    rise = merge({'chest': (-14, 0, 0), 'head': (-22, 0, 0)}, rel(r, {'armR': (-150, 0, -14), 'foreR': (-14, 0, 0), 'sword': (164, 0, 0), 'armL': (-120, 0, 28), 'foreL': (-30, 0, 0)}, ('armR', 'foreR', 'sword', 'armL', 'foreL')))
    once(r, 'awaken', .8, [(0, kneel), (.3, shake(kneel, 3, 2)), (.62, rise), (.82, rise), (1, {})])
    return r


# ---------------------------------------------------------------- 6. Grave Herald

def grave_herald():
    r = Rig('fiend_grave_herald', 1375)
    bone = Mat('bone', 'd8d2ba', 'bone', ring=3, stain='6a5a3a')
    boned = Mat('boned', 'b0a88e', 'bone', ring=2)
    steel = Mat('steel', 'a4a8b2', 'metal', dirt='4a4038', stain='6a5a40')
    steeld = Mat('steeld', '767a86', 'metal', dirt='4a4038')
    tab = Mat('tab', '3a5278', 'tatter', rag=4, stain='101828')
    tabd = Mat('tabd', '2a3c5a', 'tatter', rag=5)
    cloth = Mat('cloth', 'd8dce8', 'tatter', rag=3, stain='6a5a40')
    leather = Mat('leather', '3a2c24', 'leather')
    brass = Mat('brass', 'a88a44', 'gold')
    wood = Mat('wood', '5a4028', 'wood')
    glyph = Mat('glyph', '9ad8ff', 'glow')
    eye = Mat('eye', 'c8f0ff', 'glow')
    void = '0a0c10'
    legs(r, 2, bone, boned, w=2, d=2, top=14, l1=7, foot=boned)
    for s, k in ((-1, 'R'), (1, 'L')): r.box('shin' + k, steeld, s * 2, 1, -1.5, 2, 5, 1, deco={'front': pits(steeld, 21)})
    r.bone('body', (0, 14, 0))
    r.box('body', bone, 0, 11.5, 0, 5, 3, 3)
    r.box('body', leather, 0, 13.5, 0, 7, 1, 4, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 1, brass))})
    for n, z, front in (('tabF', -2.4, 1), ('tabB', 2.4, 0)):
        r.bone(n, (0, 14, z), 'body')
        r.box(n, tab, 0, 3, z, 5, 11, 1, deco={'front': glyphmark} if False else None)
    r.bone('horn', (4.2, 13, -1.5), 'body')
    r.box('horn', bone, 4.8, 9, -1.5, 2, 3, 2)
    r.box('horn', brass, 4.8, 12, -1.5, 3, 1, 3)
    r.box('horn', bone, 5.4, 6, -1.5, 3, 3, 3)
    r.box('horn', bone, 6, 3, -1.5, 4, 3, 4, deco={'bottom': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, void)})
    r.box('horn', brass, 6, 5.5, -1.5, 5, 1, 5)
    r.bone('chest', (0, 14, 0), 'body')

    def ribs(F):
        for j in range(F.h):
            for i in range(F.w):
                if j % 2 == 0: F.px(i, j, (bone, -.3 * (i in (0, F.w - 1))))
                else: F.px(i, j, None)
    r.box('chest', Mat('inner', '0e1014', 'plain'), 0, 15, 0, 5, 6, 2)
    r.box('chest', bone, 0, 14.5, 0, 7, 8, 4, deco={'front': ribs, 'back': ribs, 'left': ribs, 'right': ribs, 'top': lambda F: None})
    r.box('chest', boned, 0, 14.5, 1.7, 1, 9, 1)

    def tabardmark(F):
        c = F.w // 2
        for j in range(1, F.h - 1): F.px(c, j, glyph) if j % 2 else None
        F.px(c - 1, 2, glyph); F.px(c + 1, 2, glyph); F.px(c - 2, 3, (glyph, -1.5)); F.px(c + 2, 3, (glyph, -1.5))
        for i in range(F.w): F.px(i, F.h - 1, (cloth, -.4 if i % 2 else .3))
    r.box('chest', tab, 0, 13.5, -2.4, 5, 9, 1, deco={'front': tabardmark})
    for q in range(5): r.box('chest', leather, 2.8 - q * 1.2, 21.2 - q * 1.3, -2.6, 1, 1, 1)
    r.box('chest', steel, 0, 21.5, 0, 9, 2, 6, deco={'top': pits(steel, 4)})
    r.box('chest', steel, -5.4, 21.8, 0, 5, 3, 6, deco={'top': lambda F: [F.px(i, 0, (steel, 1.4)) for i in range(F.w)], 'front': pits(steel, 6)})
    r.box('chest', steeld, -5.8, 20.8, 0, 5, 1, 7)
    r.box('chest', boned, 5, 21.3, 0, 3, 1, 3)
    r.bone('cape', (0, 22, 2.8), 'chest')
    r.box('cape', cloth, 0, 8, 3.2, 8, 14, 1)
    r.bone('head', (0, 23, 0), 'chest')

    def skull(F):
        F.px(1, 1, void); F.px(F.w - 2, 1, void); F.px(1, 2, eye); F.px(F.w - 2, 2, eye)
        F.px(F.w // 2, 3, void)
        for i in range(F.w): F.px(i, F.h - 1, 'e0d8c0' if i % 2 == 0 else void)
    r.box('head', bone, 0, 23, 0, 5, 5, 5, deco={'front': skull, 'left': lambda F: F.px(1, 2, void), 'right': lambda F: F.px(F.w - 2, 2, void)})

    def helmface(F):
        F.rect(1, F.h - 3, F.w - 2, 3, None)
        F.rect(0, 0, F.w, 1, (steel, 1.2))
        c = F.w // 2
        for j in range(F.h - 3): F.px(c, j, (steeld, -.4))
        F.px(0, F.h - 1, (steeld, -1)); F.px(F.w - 1, F.h - 1, (steeld, -1))
    r.box('head', steel, 0, 25.5, 0, 6, 4, 6, deco={'front': helmface, 'top': pits(steel, 3)})
    r.box('head', steeld, 0, 25, -3.3, 1, 3, 1)
    r.box('head', steel, 0, 29.5, 0, 1, 2, 6)
    r.box('head', brass, 0, 29.5, -3, 1, 1, 1)
    r.bone('crest', (0, 31, 2.6), 'head')
    r.box('crest', tab, 0, 24.5, 3, 2, 7, 4)
    r.box('crest', tabd, 0, 20.5, 3.2, 2, 4, 3)
    arms(r, 4.5, 22, bone, boned, boned, 2, 6, 6, d=2)
    # the banner pole
    r.bone('pole', (-4.5, 10.5, 0), 'handR')
    r.box('pole', wood, -4.5, -2, 0, 1, 46, 1, deco={'left': lambda F: [F.px(0, j, (brass, 0)) for j in range(2, F.h, 9)], 'right': lambda F: [F.px(0, j, (brass, 0)) for j in range(2, F.h, 9)]})
    r.box('pole', brass, -4.5, 8.5, 0, 2, 1, 2)
    r.box('pole', steel, -4.5, -4, 0, 1, 2, 1)
    r.box('pole', steeld, -4.5, 42.5, 0, 12, 1, 1)
    for sx in (-1, 1): r.box('pole', steeld, -4.5 + sx * 5.5, 41, 0, 1, 2, 1)
    r.box('pole', steel, -4.5, 44, 0, 2, 2, 2)
    r.box('pole', steeld, -4.5, 42.5, 2.5, 1, 1, 6)
    r.box('pole', glyph, -4.5, 46, 0, 1, 1, 1)
    r.box('pole', steel, -4.5, 47, 0, 1, 3, 1)

    def banner(F):
        c = F.w // 2
        for j in range(3, F.h - 3):
            if j % 3 != 0: F.px(c, j, glyph)
        F.px(c - 2, 5, glyph); F.px(c + 2, 5, glyph); F.px(c - 1, 6, glyph); F.px(c + 1, 6, glyph); F.px(c - 3, 4, (glyph, -1.5)); F.px(c + 3, 4, (glyph, -1.5))
        for i in range(F.w): F.px(i, 0, (brass, -.4 if i % 2 else .4))
    r.bone('banner', (-4.5, 42, 0), 'pole')
    r.box('banner', tab, -4.5, 27, 4.6, 10, 15, 1, deco={'front': banner, 'back': banner})
    r.bone('banner2', (-4.5, 27, 4.6), 'banner')
    r.box('banner2', tabd, -4.5, 18, 4.8, 8, 9, 1)
    B = r.base
    B.update({'armR': (-6, 0, -6), 'foreR': (-22, 0, 0), 'pole': (28, 0, 0), 'armL': (-18, 0, 16), 'foreL': (-60, 0, 0), 'head': (5, 0, 0), 'chest': (4, 0, 0)})
    r.spring(['banner', 'banner2', 'cape', 'crest', 'tabF', 'tabB'], 1.5, .3, (1, 0, 1), 38)
    r.spring(['horn'], 2.6, .3, (1, 0, 1), 20)

    def hold(t):
        return merge(breathe(t, 1, 7), {'banner': (W(t, 4, 1, .1), W(t, 9, 1, .3), W(t, 12, 1)), 'banner2': (W(t, 5, 1, .3), W(t, 8, 1, .5), W(t, 10, 1, .2)),
                                        'pole': (W(t, 1.5, 1, .2), 0, W(t, 1.2, 1, .6)), 'crest': (W(t, 5, 1, .4), 0, 0), 'head': (0, W(t, 9, 1, .15), 0)})
    loop(r, 'idle', 2.6, hold)

    def walk(t):
        p = stride(t, 22, .2, 26, 4)
        for k in ('armL', 'armR', 'foreL', 'foreR'): p.pop(k, None)
        p['pole'] = (W(t, 3, 2), 0, W(t, 2, 1))
        p['banner'] = (W(t, 8, 2, .3), W(t, 10, 1), W(t, 8, 2, .1))
        p['horn'] = (0, 0, W(t, 10, 2, .2))
        return p
    loop(r, 'walk', 1.2, walk)
    # strike: lift the pole and smash it forward and down. Pole upright at rest; net lean -30 at the wind-up, +100 at the hit.
    wind = merge(rel(r, {'armR': (-120, 0, -10), 'foreR': (-24, 0, 0), 'pole': (150 - 30, 0, 0), 'armL': (-100, 0, 22), 'foreL': (-40, 0, 0)}, ('armR', 'foreR', 'pole', 'armL', 'foreL')),
                 {'chest': (-14, -14, 0), 'head': (-8, 10, 0), 'legL': (-12, 0, 0)})
    smash = merge(rel(r, {'armR': (-46, 0, -6), 'foreR': (-14, 0, 0), 'pole': (160, 0, 0), 'armL': (-46, 0, 14), 'foreL': (-30, 0, 0)}, ('armR', 'foreR', 'pole', 'armL', 'foreL')),
                  {'chest': (18, 12, 0), 'head': (-12, -8, 0), 'legL': (-26, 0, 0), 'legR': (18, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, wind), (.54, smash), (.76, smash), (1, {})], .54)
    kneel = merge({'chest': (24, 0, 0), 'head': (28, 0, 0), 'legL': (-66, 0, 0), 'shinL': (76, 0, 0)}, rel(r, {'armR': (-20, 0, -6), 'foreR': (-30, 0, 0), 'pole': (50, 0, 0)}, ('armR', 'foreR', 'pole')))
    raise_ = merge({'chest': (-12, 0, 0), 'head': (-30, 0, 0), 'banner': (-14, 0, 0)}, rel(r, {'armR': (-160, 0, -8), 'foreR': (-14, 0, 0), 'pole': (174, 0, 0), 'armL': (-120, 0, 26), 'foreL': (-90, 0, 0)}, ('armR', 'foreR', 'pole', 'armL', 'foreL')))
    once(r, 'awaken', .8, [(0, kneel), (.3, shake(kneel, 3, 2)), (.6, raise_), (.84, raise_), (1, {})])
    return r


RIGS = [zealot_marksman, zealot_pyrebearer, crypt_arbalist, pyre_archer, grave_champion, grave_herald]
NAMES = ['Zealot Marksman', 'Zealot Pyre-Bearer', 'Crypt Arbalist', 'Pyre Archer', 'Grave Champion', 'Grave Herald']

if __name__ == '__main__':
    main(sys.modules[__name__])
