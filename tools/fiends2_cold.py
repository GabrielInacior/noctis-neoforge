"""Cold and dune creatures of Gehena: Rime Wraith, Winter Hound, Ice Ghoul, Frozen Knight (glacier_of_sorrow,
frozen_catacombs: Ashen Pack grey and ice cyan) and Salt Husk, Crystal Scorpion, Dune Scarab, Censer Monk
(salt_of_ashes, penitent_dunes: Penitent Order gold, salt white and sand).

    python tools/fiends2_cold.py [id ...]                 build and export
    python tools/fiends2_cold.py --review DIR [id ...]    review sheets
"""
from fiends2_common import *
from fiends2_common import main, add_pattern  # defined after the module's __all__ snapshot


# ---------------------------------------------------------------- 1. Rime Wraith

def rime_wraith():
    r = Rig('fiend_rime_wraith', 1340)
    robe = Mat('rrobe', '6c84a2', 'tatter', rag=4, stain='1c2638')
    robed = Mat('rrobed', '44587a', 'tatter', rag=5, stain='121a28')
    mist = Mat('rmist', 'a6bfdc', 'tatter', rag=6, stain='4a5e7c')
    rime = Mat('rrime', 'd6f0ff', 'ice')
    icy = Mat('ricy', '9cd8f4', 'ice')
    skin = Mat('rskin', 'a4b4c8', 'skin')
    eye = Mat('reye', 'cffaff', 'glow')
    core = Mat('rcore', '7fe0ff', 'glow')
    void = '0a1220'
    r.bone('hover', (0, 16, 48))
    r.bone('body', (0, 15, 0), 'hover')
    r.box('body', robed, 0, 12.5, 0, 10, 3, 6)
    wisps = [(-3.5, -.5, 4, 2, 0), (0, -1.5, 3, 2, 1), (3.5, -.5, 4, 2, 2), (-1.5, 2, 4, 2, 3), (1.5, 2, 4, 2, 4)]
    for q, (x, z, w, d, _) in enumerate(wisps):
        a, b, c = 'wisp%d' % q, 'wisp%db' % q, 'wisp%dc' % q
        m = mist if q % 2 else robe
        r.bone(a, (x, 13, z), 'body')
        r.box(a, m, x, 7, z, w, 6, d)
        r.bone(b, (x, 7.5, z), a)
        r.box(b, mist if q % 2 == 0 else robed, x, 1.5, z, w, 6, d)
        r.bone(c, (x, 2, z), b)
        r.box(c, mist, x, -1, z, w - 1, 3, 1)
    r.bone('chest', (0, 16, 0), 'body')

    def front(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, (robed, -.8 if j % 2 else -.3))
        F.rect(2, 2, 4, 4, void)
        for i, j in ((2, 2), (5, 2), (2, 5), (5, 5)): F.px(i, j, (robed, -1.4))
        F.rect(3, 3, 2, 2, core)
        F.px(3, 3, (core, 1.4)); F.px(4, 4, (core, -1))
        for i in (0, 1, 6, 7): F.px(i, 2, (rime, -.6)); F.px(i, 5, (rime, -.9))
    r.box('chest', robe, 0, 15.5, 0, 8, 10, 5, deco={'front': front})
    r.box('chest', robed, 0, 24, 0, 12, 2, 7, deco={'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i + 2 * j) % 3 == 0],
                                                    'front': lambda F: F.rect(0, F.h - 1, F.w, 1, rime)})
    for s in (-1, 1):
        r.box('chest', rime, s * 5.5, 26, 0, 1, 4, 1)
        r.box('chest', rime, s * 6, 26, 2, 1, 3, 1)
        r.box('chest', rime, s * 4.5, 26, -2, 1, 2, 1)
    r.bone('cloakB', (0, 25, 2.8), 'chest')
    r.box('cloakB', robed, 0, 10, 3.3, 8, 15, 1)
    r.bone('cloakB2', (0, 10, 3.3), 'cloakB')
    r.box('cloakB2', mist, 0, 1, 3.3, 6, 9, 1)
    r.bone('head', (0, 26, 0), 'chest')

    def cowl(F):
        F.rect(0, 0, F.w, 1, rime)
        F.rect(1, 1, 1, F.h - 1, (robed, -.4)); F.rect(F.w - 2, 1, 1, F.h - 1, (robed, -.8))
        F.rect(2, 1, 4, 5, void)
        F.px(2, 1, (robed, -1)); F.px(5, 1, (robed, -1))
        F.px(2, 3, eye); F.px(5, 3, eye); F.px(3, 3, (eye, -1.6)); F.px(4, 3, (eye, -1.6))
        F.px(2, 2, (eye, -2.6)); F.px(5, 2, (eye, -2.6))
        F.px(3, 5, '1a2a40'); F.px(4, 5, '1a2a40')
    r.box('head', robe, 0, 25.5, -.2, 8, 7, 8, deco={'front': cowl, 'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i * 3 + j * 5) % 11 == 0]})
    r.box('head', rime, 0, 30, -.2, 9, 1, 9)
    for x, z, h in ((-3, -4, 3), (0, -4, 5), (3, -4, 3), (-4.5, -1, 3), (4.5, -1, 3), (-4.5, 2, 4), (4.5, 2, 4), (-2, 4, 3), (2, 4, 3)):
        r.box('head', rime, x, 31, z, 1, h, 1)
    for x, h in ((-2, 3), (0, 4), (2, 3)): r.box('head', icy, x, 22.5 + (3 - h) * .5, -3.7, 1, h, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5.5, 24.5, 0), 'chest')
        r.box('arm' + k, robe, s * 5.8, 16.5, 0, 3, 8, 3)
        r.bone('fore' + k, (s * 5.8, 17, 0), 'arm' + k)
        r.box('fore' + k, robed, s * 5.8, 11, 0, 4, 6, 4)
        r.box('fore' + k, skin, s * 5.8, 7.5, 0, 2, 4, 2)
        r.bone('hand' + k, (s * 5.8, 8, 0), 'fore' + k)
        r.box('hand' + k, skin, s * 5.8, 6, 0, 3, 2, 2)
        for dx, h, z in ((-1, 5, -.5), (0, 6, -.5), (1, 5, -.5)): r.box('hand' + k, icy if dx else rime, s * 5.8 + dx, 6 - h, z, 1, h, 1)
        r.box('hand' + k, icy, s * 5.8 + s * 2, 4, -.5, 1, 3, 1)
        r.bone('drape' + k, (s * 6.8, 24, 1.2), 'chest')
        r.box('drape' + k, robed, s * 7.3, 10, 1.4, 1, 14, 4)
    B = r.base
    B.update({'body': (8, 0, 0), 'chest': (6, 0, 0), 'head': (-8, 0, 0), 'cloakB': (10, 0, 0), 'cloakB2': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-20, 0, 14))
        B['fore' + k] = (-24, 0, 0)
        B['hand' + k] = (-10, 0, 0)
        B['drape' + k] = mirror(s, (12, 0, 10))
    for q, (x, z, *_) in enumerate(wisps):
        B['wisp%d' % q] = (30 + (8 if z > 0 else 0), 0, x * 4)
        B['wisp%db' % q] = (26, 0, x * 2)
        B['wisp%dc' % q] = (22, 0, 0)
    ws = [n + s for n in ('wisp%d' % q for q in range(5)) for s in ('', 'b', 'c')]
    r.spring(ws + ['cloakB', 'cloakB2'], 1.5, .3, (1, 0, 1), 40)
    r.spring(['drapeL', 'drapeR', 'handL', 'handR'], 2.2, .35, (1, 0, 1), 28)
    tops = ['wisp%d' % q for q in range(5)]

    def drift(t):
        p = {'hover': (W(t, 2.6), 0, 0), 'body': (W(t, 2, 1, .1), W(t, 3, 1, .4), W(t, 2.5, 1, .25)), 'chest': (W(t, 1.8, 1, .15), 0, 0),
             'head': (W(t, 3, 1, .25), W(t, 12, 1, .55), W(t, 3, 1, .35))}
        p.update(sides('arm', (W(t, 5, 1, .3), 0, W(t, 6, 1, .1))))
        p.update(sides('fore', (W(t, 6, 1, .5), 0, 0)))
        for q, a in enumerate(tops):
            p[a] = (W(t, 7, 1, -q * .13), 0, W(t, 5, 1, -q * .09))
            p[a + 'b'] = (W(t, 9, 1, -q * .13 - .2), 0, W(t, 6, 1, -q * .09 - .15))
            p[a + 'c'] = (W(t, 12, 1, -q * .13 - .4), 0, W(t, 8, 1, -q * .09 - .3))
        return p
    loop(r, 'idle', 3.2, drift)

    def glide(t):
        p = {'hover': (W(t, 2.2, 2), 0, 0), 'body': (14, W(t, 3), W(t, 2, 1, .25)), 'chest': (6, 0, 0), 'head': (-14 + W(t, 2, 2, .2), 0, 0)}
        p.update(sides('arm', (-18 + W(t, 8, 1, .2), 0, 20)))
        p.update(sides('fore', (-30 + W(t, 8, 1, .4), 0, 0)))
        for q, a in enumerate(tops):
            p[a] = (22 + W(t, 8, 2, -q * .1), 0, W(t, 6, 1, -q * .1))
            p[a + 'b'] = (14 + W(t, 8, 2, -q * .1 - .2), 0, 0)
            p[a + 'c'] = (10 + W(t, 10, 2, -q * .1 - .4), 0, 0)
        return p
    loop(r, 'walk', 1.2, glide)
    spread = merge(sides('arm', (-142, 0, 58)), sides('fore', (-26, 0, 0)), sides('hand', (-30, 0, 0)), {'chest': (-16, 0, 0), 'head': (-14, 0, 0), 'body': (-8, 0, 0)},
                   {a: (18, 0, 0) for a in tops})
    rake = merge(sides('arm', (-56, 0, -30)), sides('fore', (-28, 0, 0)), sides('hand', (-34, 0, 0)), {'chest': (16, 0, 0), 'head': (-6, 0, 0), 'body': (14, 0, 0)},
                 {a: (-12, 0, 0) for a in tops})
    once(r, 'strike', .5, [(0, {}), (.34, spread), (.54, rake), (.74, rake), (1, {})], .54)
    shroud = merge(sides('arm', (-70, 0, -64)), sides('fore', (-100, 0, 0)), {'chest': (22, 0, 0), 'head': (28, 0, 0), 'body': (12, 0, 0)},
                   {a: (-24, 0, 0) for a in tops})
    keen = merge(sides('arm', (-34, 0, 88)), sides('fore', (-16, 0, 0)), {'chest': (-24, 0, 0), 'head': (-34, 0, 0), 'body': (-10, 0, 0)},
                 {a: (30, 0, 0) for a in tops})
    once(r, 'awaken', .7, [(0, shroud), (.26, shake(shroud, 3, 2)), (.58, keen), (.78, shake(keen, -3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 2. Winter Hound

def winter_hound():
    r = Rig('fiend_winter_hound', 1341)
    fur = Mat('wfur', '9fb2c8', 'fur', shag=True, dirt='46566e', grain=1.2)
    furd = Mat('wfurd', '6c809c', 'fur', shag=True, grain=1.2)
    furl = Mat('wfurl', 'e2eef8', 'fur', grain=1.0)
    rime = Mat('wrime', 'dff4ff', 'ice')
    icy = Mat('wicy', '9ad8f6', 'ice')
    nose = Mat('wnose', '1a2430', 'leather')
    eye = Mat('weye', 'a8f6ff', 'glow')
    breath = Mat('wbreath', '7fe0ff', 'glow')
    tooth, gum = 'f2fbff', '2a3a52'
    r.bone('body', (0, 12, 3))
    r.box('body', fur, 0, 9, 2.5, 6, 6, 7, deco={'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i * 5 + j * 3) % 7 == 0]})
    r.box('body', furl, 0, 8.5, 2, 4, 1, 5)
    for z, h in ((.5, 3), (3, 3), (5.5, 2)): r.box('body', icy, 0, 15, z, 1, h, 1)
    r.bone('chest', (0, 12, -2.5), 'body')

    def ruff(F):
        for i in range(F.w):
            for j in range(F.h):
                if (i + j) % 3 == 0: F.px(i, j, (furl, .3))
    r.box('chest', fur, 0, 8, -5, 7, 8, 7, deco={'front': lambda F: (ruff(F), F.rect(2, 2, 3, 4, (furl, 0)))})
    r.box('chest', furl, 0, 14.5, -5.5, 9, 2, 8, deco={'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i + j) % 3 == 0]})
    for z, h in ((-7.5, 4), (-4.5, 4), (-2, 3)): r.box('chest', icy, 0, 16, z, 1, h, 1)
    for s in (-1, 1): r.box('chest', icy, s * 4.8, 12, -6.5, 1, 3, 1)
    r.bone('neck', (0, 15, -8.5), 'chest')
    r.box('neck', fur, 0, 11.5, -10.5, 4, 5, 4)
    r.bone('head', (0, 15.5, -12), 'neck')

    def face(F):
        F.rect(0, 0, F.w, 1, (furd, .2))
        F.px(0, 1, (furd, -.8)); F.px(F.w - 1, 1, (furd, -.8))
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye); F.px(0, 2, (furd, -1.6)); F.px(F.w - 1, 2, (furd, -1.6))
        F.rect(1, 3, F.w - 2, 2, (furl, 0))
    r.box('head', fur, 0, 13.5, -14.5, 5, 5, 5, deco={'front': face})
    r.box('head', furl, 0, 13.5, -19, 3, 3, 5, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, nose), F.px(1, 0, '0a1018'), F.rect(0, F.h - 1, F.w, 1, tooth)),
                                                    'top': lambda F: [F.px(F.w // 2, j, (furd, -.6)) for j in range(F.h)]})
    r.box('head', nose, 0, 16, -21.8, 2, 1, 1)
    r.box('head', breath, 0, 14.5, -21.8, 1, 1, 1)
    for s in (-1, 1):
        r.box('head', icy, s * 1.2, 11.5, -20, 1, 2, 1)
        r.box('head', icy, s * 2.2, 17, -12, 1, 3, 1)
        r.bone('ear' + ('R' if s < 0 else 'L'), (s * 2, 18.5, -13), 'head')
        r.box('ear' + ('R' if s < 0 else 'L'), furd, s * 2, 18.5, -13, 2, 4, 1, deco={'front': lambda F: (F.rect(0, 1, F.w, F.h - 1, '9ac0d8'), F.px(0, 0, None))})
    r.bone('jaw', (0, 14, -16), 'head')

    def jawtop(F):
        F.rect(0, 0, F.w, F.h, gum)
        F.px(F.w // 2, F.h // 2, breath)
        for j in range(F.h): F.px(0, j, tooth if j % 2 else gum); F.px(F.w - 1, j, tooth if j % 2 else gum)
    r.box('jaw', furl, 0, 12.5, -19, 3, 1, 5, deco={'top': jawtop, 'left': lambda F: [F.px(i, 0, tooth) for i in range(0, F.w, 2)],
                                                    'right': lambda F: [F.px(i, 0, tooth) for i in range(1, F.w, 2)]})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 2.5, 11, -5), 'chest')
        r.box('arm' + k, fur, s * 2.6, 5, -5, 3, 6, 3)
        r.bone('fore' + k, (s * 2.6, 5.5, -5), 'arm' + k)
        r.box('fore' + k, furd, s * 2.6, 1, -5, 2, 5, 2)
        r.box('fore' + k, furl, s * 2.6, 0, -5.8, 3, 1, 4)
        for dx in (-1, 1): r.box('fore' + k, icy, s * 2.6 + dx, 0, -8.3, 1, 1, 1)
        r.bone('leg' + k, (s * 2.5, 12, 5), 'body')
        r.box('leg' + k, fur, s * 2.8, 6, 5, 3, 6, 4)
        r.bone('hock' + k, (s * 2.8, 6.5, 6.5), 'leg' + k)
        r.box('hock' + k, furd, s * 2.8, 1.5, 6.8, 2, 5, 2)
        r.bone('foot' + k, (s * 2.8, 2, 6.8), 'hock' + k)
        r.box('foot' + k, furl, s * 2.8, 0, 5.2, 3, 2, 4)
        for dx in (-1, 1): r.box('foot' + k, icy, s * 2.8 + dx, 0, 2.7, 1, 1, 1)
    r.bone('tail', (0, 14, 7), 'body')
    r.box('tail', fur, 0, 12.5, 9.5, 4, 4, 5)
    r.bone('tail2', (0, 14.5, 12), 'tail')
    r.box('tail2', furl, 0, 12.5, 14.5, 5, 5, 5, deco={'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i * 3 + j) % 4 == 0]})
    r.bone('tail3', (0, 14, 17), 'tail2')
    r.box('tail3', icy, 0, 13, 19, 3, 3, 4)
    B = r.base
    B.update({'chest': (-2, 0, 0), 'neck': (-16, 0, 0), 'head': (8, 0, 0), 'jaw': (4, 0, 0), 'tail': (-8, 0, 0), 'tail2': (-4, 0, 0), 'tail3': (16, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = (-6, 0, 0)
        B['leg' + k] = (-22, 0, 0)
        B['hock' + k] = (42, 0, 0)
        B['foot' + k] = (-20, 0, 0)
        B['ear' + k] = mirror(s, (-8, 0, 12))
    r.spring(['tail', 'tail2', 'tail3'], 1.8, .3, (1, 1, 0), 35)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 22)
    r.spring(['earL', 'earR'], 3.5, .25, (1, 0, 1), 25)
    tail = ['tail', 'tail2', 'tail3']
    loop(r, 'idle', 2.2, lambda t: merge(
        {'chest': (W(t, 1.4), 0, 0), 'neck': (W(t, 1.5, 1, .1), W(t, 8, 1, .3), 0), 'head': (W(t, 3, 2, .2), W(t, 6, 1, .45), W(t, 3, 1, .6)),
         'jaw': (pos(t, 8, 2, .1), 0, 0), 'body': (W(t, -.8), 0, 0)}, chainwave(tail, t, 7, 1, .13),
        sides('ear', (W(t, 7, 1, .7) * (wave(t, 1, .7) > .5), 0, 0))))

    def trot(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            o = .5 - ph
            p['arm' + k] = (W(t, 32, 1, ph), 0, 0)
            p['fore' + k] = (pos(t, 40, 1, ph + .25), 0, 0)
            p['leg' + k] = (W(t, 28, 1, o), 0, 0)
            p['hock' + k] = (-pos(t, 30, 1, o - .25), 0, 0)
            p['foot' + k] = (W(t, -12, 1, o + .2), 0, 0)
        p['chest'] = (W(t, 2.5, 2, .1), 0, W(t, 3))
        p['body'] = (W(t, -2, 2), 0, W(t, -3))
        p['neck'] = (W(t, -4, 2, .2), 0, 0)
        p['head'] = (W(t, 4, 2, .3), 0, 0)
        return merge(p, chainwave(tail, t, 9, 1, .15), {'tail': (-6, 0, 0)})
    loop(r, 'walk', .64, trot)
    rear = {'chest': (-12, 0, 0), 'neck': (-24, 0, 0), 'head': (-12, 0, 0), 'jaw': (42, 0, 0), 'armL': (-38, 0, 0), 'foreL': (36, 0, 0), 'armR': (-18, 0, 0),
            'legL': (-14, 0, 0), 'legR': (-14, 0, 0), 'hockL': (16, 0, 0), 'hockR': (16, 0, 0), 'tail': (14, 0, 0)}
    bite = {'chest': (10, 0, 0), 'neck': (16, 0, 0), 'head': (10, 0, 0), 'jaw': (-4, 0, 0), 'armL': (-16, 0, 0), 'armR': (-44, 0, 0),
            'legL': (20, 0, 0), 'legR': (12, 0, 0), 'tail': (-14, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.32, rear), (.5, bite), (.72, merge(bite, {'jaw': (8, 0, 0)})), (1, {})], .5)
    crouch = merge({'chest': (20, 0, 0), 'neck': (22, 0, 0), 'head': (16, 0, 0)}, sides('arm', (30, 0, -10)), sides('fore', (-60, 0, 0)), sides('leg', (-44, 0, 0)),
                   sides('hock', (64, 0, 0)), {'tail': (-30, 28, 0), 'tail2': (0, 30, 0)})
    howl = {'chest': (-22, 0, 0), 'neck': (-34, 0, 0), 'head': (-26, 0, 0), 'jaw': (40, 0, 0), 'tail': (26, 0, 0)}
    once(r, 'awaken', .7, [(0, crouch), (.24, shake(crouch, -5, 1)), (.58, howl), (.78, shake(howl, 3, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Ice Ghoul

def ice_ghoul():
    r = Rig('fiend_ice_ghoul', 1342)
    skin = Mat('gskin', '8099b0', 'skin', stain='2a3a52', dirt='2a3a52')
    skind = Mat('gskind', '5c7088', 'skin', dirt='1c2a40')
    shroud = Mat('gshroud', 'aab6c4', 'tatter', rag=4, stain='4a5a72')
    shroudd = Mat('gshroudd', '7a8aa0', 'tatter', rag=5, stain='34445c')
    rib = Mat('grib', 'c4ecff', 'ice')
    icy = Mat('gicy', '8cd0f0', 'ice')
    claw = Mat('gclaw', 'e6f6ff', 'ice')
    eye = Mat('geye', 'b8f6ff', 'glow')
    void, gum = '0c1624', '1a2a42'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.6, 10, 1.5))
        r.box('leg' + k, skind, s * 2.6, 5, 1.5, 3, 5, 3)
        r.bone('shin' + k, (s * 2.6, 5.5, 1.5), 'leg' + k)
        r.box('shin' + k, skind, s * 2.6, 1, 1.5, 2, 5, 2)
        r.box('shin' + k, skind, s * 2.6, 0, .5, 3, 1, 4)
        for dx in (-1, 1): r.box('shin' + k, claw, s * 2.6 + dx, 0, -2, 1, 1, 1)
    r.bone('body', (0, 10, 1))
    r.box('body', skind, 0, 8.5, 1, 6, 3, 4)
    r.box('body', shroudd, 0, 5.5, -1.2, 5, 5, 1)
    r.bone('chest', (0, 11.5, 1), 'body')

    def ribs(F):
        c = F.w // 2
        for j in range(1, F.h - 1):
            for i in range(F.w):
                F.px(i, j, (skind, -1.2) if j % 2 == 0 else (rib, -.4 * (i in (0, F.w - 1))))
        for j in range(F.h): F.px(c, j, (rib, .3))
        F.rect(0, 0, F.w, 1, (skin, .5))
    r.box('chest', skin, 0, 11.5, 1, 7, 8, 5, deco={'front': ribs})
    r.box('chest', skind, 0, 19, .5, 9, 2, 6)
    for s in (-1, 1):
        r.box('chest', skind, s * 4.8, 17.5, .5, 3, 3, 4)
        for q, (y, h) in enumerate(((13, 1), (15.5, 1), (18, 1))):
            r.box('chest', icy, s * 2.4 + s * q * .4, y, 3.6, 1, h, 3)
            r.box('chest', rib, s * 2.4 + s * q * .4, y, 6, 1, 3 + q, 1)
    for z, h in ((-.5, 4), (1.5, 6), (3.5, 5)): r.box('chest', rib, 0, 21, z, 1, h, 1)
    r.bone('shroud', (0, 20.5, 3.3), 'chest')
    r.box('shroud', shroud, 0, 8.5, 3.6, 8, 12, 1)
    r.bone('shroud2', (0, 8.5, 3.6), 'shroud')
    r.box('shroud2', shroudd, 0, 1, 3.6, 6, 7, 1)
    r.bone('head', (0, 20, -.5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (skind, .4))
        F.px(0, 1, void); F.px(F.w - 1, 1, void)
        F.rect(0, 2, 2, 1, void); F.rect(F.w - 2, 2, 2, 1, void)
        F.px(1, 2, eye); F.px(F.w - 2, 2, eye); F.px(0, 2, (eye, -2)); F.px(F.w - 1, 2, (eye, -2))
        F.px(2, 2, (skind, -1.2)); F.px(2, 3, (skind, -1.6))
        F.px(0, 3, (skind, -.8)); F.px(F.w - 1, 3, (skind, -.8))
    r.box('head', skin, 0, 20, -2, 5, 4, 5, deco={'front': face, 'top': lambda F: [F.px(i, j, rib) for i in range(F.w) for j in range(F.h) if (i + 2 * j) % 4 == 0]})
    r.box('head', shroud, 0, 24, 0, 6, 1, 6)
    r.box('head', shroudd, 0, 21, 2.8, 5, 4, 1)
    for x, h in ((-2, 2), (0, 3), (2, 2)): r.box('head', rib, x, 25, -1 + (x == 0), 1, h, 1)
    r.bone('jaw', (0, 20.5, -3), 'head')

    def teeth(F):
        F.rect(0, 0, F.w, F.h, gum)
        for i in range(F.w): F.px(i, 0, claw if i % 2 == 0 else gum)
    r.box('jaw', skind, 0, 17.5, -2.5, 4, 3, 4, deco={'top': teeth, 'front': lambda F: [F.px(i, 0, claw) for i in range(0, F.w, 2)]})
    for x in (-1.5, 1.5): r.box('jaw', claw, x, 20, -4.2, 1, 2, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4.8, 19, .5), 'chest')
        r.box('arm' + k, skin, s * 5, 12.5, .5, 3, 7, 3)
        r.bone('fore' + k, (s * 5, 13, .5), 'arm' + k)
        r.box('fore' + k, skind, s * 5, 6, .5, 2, 7, 2, deco={'front': lambda F: [F.px(0, j, rib) for j in range(1, F.h, 3)]})
        r.box('fore' + k, shroudd, s * 5, 8.5, .5, 4, 4, 4)
        r.bone('hand' + k, (s * 5, 6.5, .5), 'fore' + k)
        r.box('hand' + k, skind, s * 5, 4, .5, 3, 2, 2)
        for dx, ln in ((-1, 3), (0, 4), (1, 3)): r.box('hand' + k, claw, s * 5 + dx, 4 - ln, -.5 + abs(dx) * .3, 1, ln, 1)
        r.box('hand' + k, claw, s * 5 - s * 2, 2, -.2, 1, 2, 1)
    B = r.base
    B.update({'body': (8, 0, 0), 'chest': (34, 0, 0), 'head': (-38, 0, 0), 'jaw': (10, 0, 0), 'shroud': (6, 0, 0), 'shroud2': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-52, 0, 0)
        B['shin' + k] = (76, 0, 0)
        B['arm' + k] = mirror(s, (-30, 0, 8))
        B['fore' + k] = (-16, 0, 0)
        B['hand' + k] = (-16, 0, 0)
    r.spring(['shroud', 'shroud2'], 1.7, .32, (1, 0, 1), 35)
    r.spring(['jaw'], 3.2, .3, (1, 0, 0), 25)
    r.spring(['handL', 'handR'], 2.6, .35, (1, 0, 1), 18)

    def pant(t):
        jerk = W(t, 1, 10) * (wave(t, 1, .62) > .8)
        return merge({'chest': (W(t, 2.5), W(t, 2, 1, .3), 0), 'head': (W(t, 3, 2, .1) + jerk * 4, W(t, 9, 1, .4) + jerk * 8, W(t, 3, 1, .2)),
                      'jaw': (pos(t, 10, 2, .1), 0, 0), 'body': (W(t, -1), 0, W(t, 1.5, 1, .2))}, sides('arm', (W(t, 3, 1, .2), 0, W(t, 2, 1, .4))),
                     sides('hand', (W(t, 8, 2, .1), 0, 0)))
    loop(r, 'idle', 2.2, pant)

    def lope(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            p['arm' + k] = (W(t, 34, 1, ph + .25), 0, 0)
            p['fore' + k] = (-pos(t, 24, 1, ph + .75) - 6, 0, 0)
            p['leg' + k] = (W(t, 22, 1, ph), 0, 0)
            p['shin' + k] = (pos(t, 28, 1, ph + .25), 0, 0)
        p['chest'] = (W(t, 3, 2, .1), W(t, 8), W(t, 4))
        p['head'] = (W(t, -3, 2, .2), W(t, -8), 0)
        p['body'] = (W(t, 2, 2), W(t, -5), W(t, 3))
        return merge(p, sides('hand', (W(t, 10, 2, .3), 0, 0)))
    loop(r, 'walk', .8, lope)
    rear = merge(sides('arm', (-150, 0, 28)), sides('fore', (-30, 0, 0)), sides('hand', (-30, 0, 0)), {'chest': (-16, 0, 0), 'head': (-12, 0, 0), 'jaw': (40, 0, 0),
                                                                                                    'body': (-6, 0, 0)}, sides('leg', (-20, 0, 0)))
    slam = merge(sides('arm', (-40, 0, -8)), sides('fore', (-10, 0, 0)), sides('hand', (-40, 0, 0)), {'chest': (42, 0, 0), 'head': (-30, 0, 0), 'jaw': (-2, 0, 0),
                                                                                                      'body': (14, 0, 0)}, sides('leg', (-62, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, rear), (.54, slam), (.74, slam), (1, {})], .54)
    ball = merge({'chest': (58, 0, 0), 'head': (-10, 0, 0), 'body': (16, 0, 0)}, sides('arm', (30, 0, -26)), sides('fore', (-90, 0, 0)), sides('leg', (-80, 0, 0)),
                 sides('shin', (100, 0, 0)))
    scream = merge({'chest': (4, 0, 0), 'head': (-34, 0, 0), 'jaw': (44, 0, 0)}, sides('arm', (-110, 0, 50)), sides('fore', (-30, 0, 0)), sides('hand', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, ball), (.26, shake(ball, 4, 1)), (.6, scream), (.78, shake(scream, 4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 4. Frozen Knight

def frozen_knight():
    r = Rig('fiend_frozen_knight', 1343)
    plate = Mat('kplate', '5f7592', 'metal')
    plated = Mat('kplated', '3a4b66', 'metal')
    rime = Mat('krime', 'cfeafa', 'ice')
    shell = Mat('kshell', '8fcdf0', 'ice')
    cape = Mat('kcape', '2c3a54', 'tatter', rag=4, stain='101a2c')
    leather = Mat('kleather', '2a2c3a', 'leather')
    blade = Mat('kblade', 'a4e0ff', 'ice')
    rune = Mat('krune', '9adfff', 'glow')
    slit = Mat('kslit', 'caf8ff', 'glow')
    void = '0a1220'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3, 16, 0))
        r.box('leg' + k, plated, s * 3, 9, 0, 4, 7, 4)
        r.box('leg' + k, shell, s * 3, 10.5, -2.4, 5, 4, 1)
        r.bone('shin' + k, (s * 3, 9.5, 0), 'leg' + k)
        r.box('shin' + k, plate, s * 3, 1.5, 0, 4, 8, 4, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, rime), F.rect(1, 2, 2, 1, rime))})
        r.box('shin' + k, plated, s * 3, 0, -.8, 4, 2, 6)
    r.bone('body', (0, 16, 0))
    r.box('body', plated, 0, 13.5, 0, 9, 3, 5)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('tasset' + k, (s * 3, 15, -2.2), 'body')
        r.box('tasset' + k, plate, s * 3, 9, -2.8, 4, 6, 1, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, rime)})
    r.bone('chest', (0, 17, 0), 'body')

    def cuirass(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, 1.2 if j % 2 else .6); F.px(c - 1, j, -.8)
        F.rect(0, 0, F.w, 1, rime)
        for i in (1, 2, F.w - 3, F.w - 2): F.px(i, 1, rime) if i % 2 else None
        F.px(c - 1, 4, rune); F.px(c, 4, rune); F.px(c - 1, 5, (rune, -1)); F.px(c, 5, (rune, -1)); F.px(c - 1, 6, (rune, -2)); F.px(c, 6, (rune, -2))
        F.rect(0, F.h - 3, F.w, 1, (plated, -.6))
    r.box('chest', plate, 0, 17, 0, 10, 9, 6, deco={'front': cuirass, 'back': lambda F: [F.px(F.w // 2, j, 1.2) for j in range(F.h)]})
    r.box('chest', plated, 0, 25.5, 0, 8, 2, 6)
    for s in (-1, 1):
        r.box('chest', plate, s * 7, 23, 0, 5, 4, 7, deco={'top': lambda F: [F.px(i, j, rime) for i in range(F.w) for j in range(F.h) if (i + j) % 2 == 0]})
        r.box('chest', shell, s * 7.5, 27, 0, 4, 3, 4)
        r.box('chest', shell, s * 8, 30, .5, 2, 3, 2)
        r.box('chest', rime, s * 6, 27, 2, 1, 4, 1)
    for x, h, z in ((-3, 6, 3.5), (0, 9, 4), (3, 6, 3.5), (-1.5, 4, 4.5), (1.5, 5, 4.5)): r.box('chest', shell, x, 25, z, 2, h, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('cape' + k, (s * 2.8, 25, 3), 'chest')
        r.box('cape' + k, cape, s * 2.8, 12.5, 4.4, 5, 12, 1, deco={'back': lambda F: F.rect(0, F.h - 1, F.w, 1, rime)})
        r.bone('cape' + k + '2', (s * 2.8, 12.5, 4.4), 'cape' + k)
        r.box('cape' + k + '2', cape, s * 3, 2, 4.4, 6, 11, 1, deco={'back': lambda F: [F.px(i, F.h - 1 - (i % 2), rime) for i in range(F.w)]})
    r.bone('head', (0, 26, 0), 'chest')

    def helm(F):
        F.rect(0, 0, F.w, 1, rime)
        F.rect(0, 3, F.w, 1, void)
        for i in range(1, F.w - 1): F.px(i, 3, slit if i in (1, 2, F.w - 3, F.w - 2) else (slit, -2))
        F.px(0, 4, (plated, -1)); F.px(F.w - 1, 4, (plated, -1))
        for j in range(5, F.h - 1, 2): F.px(F.w // 2 - 1, j, void); F.px(F.w // 2, j, void)
        F.px(F.w // 2, 1, rime)
    r.box('head', plate, 0, 26, 0, 6, 8, 6, deco={'front': helm, 'top': lambda F: F.rect(0, 0, F.w, F.h, rime)})
    r.box('head', plated, 0, 33, 0, 7, 1, 7)
    r.box('head', shell, 0, 34, 0, 2, 4, 6)
    for z, h in ((-2.5, 2), (2.5, 3)): r.box('head', rime, 0, 38, z, 2, h, 1)
    r.box('head', rime, 0, 37, 0, 1, 5, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 7, 25, 0), 'chest')
        r.box('arm' + k, plated, s * 7.2, 19, 0, 4, 6, 4)
        r.bone('fore' + k, (s * 7.2, 19.5, 0), 'arm' + k)
        r.box('fore' + k, plate, s * 7.2, 13.5, 0, 4, 6, 4, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, rime)})
        r.box('fore' + k, shell, s * 7.2, 17.5, -2.6, 3, 2, 1)
        r.bone('hand' + k, (s * 7.2, 14, 0), 'fore' + k)
        r.box('hand' + k, leather, s * 7.2, 11, 0, 3, 3, 3)
    # greatsword: hangs below the hand at rest; the base pose swings it out in front
    r.bone('sword', (-7.2, 12.5, 0), 'handR')
    r.box('sword', leather, -7.2, 11, 0, 1, 4, 1)
    r.box('sword', rime, -7.2, 15, 0, 2, 1, 2)
    r.box('sword', plated, -7.2, 9, 0, 1, 2, 9, deco={'left': lambda F: F.px(F.w // 2, 0, rune)})
    r.box('sword', shell, -7.2, 8, -4, 1, 3, 1)
    r.box('sword', shell, -7.2, 8, 4, 1, 3, 1)

    def fuller(F):
        for j in range(F.h):
            F.px(0, j, 2.2); F.px(F.w - 1, j, -.6)
            if 1 < j < F.h - 3: F.px(F.w // 2, j, (rune, -1) if j % 3 else rune)
    r.box('sword', blade, -7.2, -15, 0, 2, 24, 4, deco={'left': fuller, 'right': fuller})
    r.box('sword', rime, -7.2, -17, 0, 2, 2, 2)
    r.box('sword', shell, -7.2 + 1.6, -6, 1.5, 1, 3, 1)
    r.box('sword', shell, -7.2 - 1.6, -10, -1.5, 1, 3, 1)
    # tower shield: a plate below the left hand; the base pose lifts it to face forward
    r.bone('shield', (7.2, 12.5, 0), 'handL')

    def face(F):
        c = F.w // 2
        for i in range(F.w):
            for j in range(F.h):
                if i in (0, F.w - 1) or j in (0, F.h - 1): F.px(i, j, (plated, .4))
        for j in range(2, F.h - 2): F.px(c, j, (rune, -1 if j % 2 else -.2)); F.px(c - 1, j, (shell, -.6))
        for i in range(2, F.w - 2): F.px(i, F.h // 2, (rune, -1))
        F.rect(c - 1, F.h // 2 - 1, 2, 2, rune)
    r.box('shield', shell, 7.2, 8.5, 0, 9, 2, 18, deco={'bottom': face, 'top': lambda F: F.rect(0, 0, F.w, F.h, (plated, -.4))})
    r.box('shield', plated, 7.2, 8, 0, 11, 1, 2)
    r.box('shield', plated, 7.2, 8, 9, 9, 1, 1)
    r.box('shield', plated, 7.2, 8, -9, 9, 1, 1)
    B = r.base
    B.update({'chest': (2, 0, 0), 'head': (-2, 0, 0), 'armR': (-18, 0, -10), 'foreR': (-50, 0, 0), 'handR': (-8, 0, 0), 'armL': (-14, 0, 8), 'foreL': (-76, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['cape' + k] = mirror(s, (4, 0, 5)); B['cape' + k + '2'] = mirror(s, (3, 0, 2))
    r.spring(['capeL', 'capeR', 'capeL2', 'capeR2', 'tassetL', 'tassetR'], 1.3, .4, (1, 0, 1), 28)
    r.spring(['sword'], 2.4, .4, (1, 0, 1), 12)

    def stand(t):
        return merge({'chest': (W(t, 1.5), W(t, 2, 1, .3), 0), 'head': (W(t, -1.2, 1, .1), W(t, 8, 1, .4), W(t, 1.5, 1, .2)), 'body': (0, 0, W(t, 1, 1, .25)),
                      'sword': (W(t, 2.5, 1, .2), 0, 0), 'foreL': (W(t, 2, 1, .3), 0, 0)}, sides('cape', (W(t, 3, 1, .2), 0, W(t, 2, 1, .5))))
    loop(r, 'idle', 3.4, stand)

    def march(t):
        return merge({'legL': (W(t, -22), 0, 0), 'legR': (W(t, 22), 0, 0), 'shinL': (pos(t, 28, 1, .25), 0, 0), 'shinR': (pos(t, 28, 1, .75), 0, 0),
                      'armL': (W(t, 6), 0, 0), 'armR': (W(t, -10), 0, 0), 'chest': (3 + W(t, 2, 2, .1), W(t, 6), 0), 'head': (W(t, -2, 2, .2), W(t, -5), 0),
                      'tassetL': (pos(t, 18, 1, .5), 0, 0), 'tassetR': (pos(t, 18, 1, 0), 0, 0), 'body': (0, W(t, -4), W(t, 2, 1, .25))},
                     sides('cape', (12, 0, 0)))
    loop(r, 'walk', 1.4, march)
    over = {'armR': (-168, 0, -14), 'foreR': (30, 0, 0), 'handR': (-20, 0, 0), 'armL': (-30, 0, 20), 'chest': (-16, -16, 0), 'head': (-10, 8, 0), 'legL': (-16, 0, 0)}
    cleave = {'armR': (-30, 0, -4), 'foreR': (-14, 0, 0), 'armL': (-60, 0, 10), 'chest': (18, 18, 0), 'head': (-14, -8, 0), 'legR': (-26, 0, 0), 'legL': (22, 0, 0),
              'shinL': (10, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.36, over), (.56, cleave), (.76, cleave), (1, {})], .56)
    kneel = merge({'chest': (22, 0, 0), 'head': (28, 0, 0), 'armR': (10, 0, -6), 'foreR': (-20, 0, 0)}, sides('leg', (-50, 0, 0)), sides('shin', (70, 0, 0)))
    rise = merge({'chest': (-12, 0, 0), 'head': (-22, 0, 0), 'armR': (-60, 0, -20), 'foreR': (-30, 0, 0), 'armL': (-40, 0, 30)})
    once(r, 'awaken', .7, [(0, kneel), (.22, shake(kneel, 3, 2)), (.38, shake(kneel, -3, 2)), (.64, rise), (1, {})])
    return r


# ---------------------------------------------------------------- 5. Salt Husk

def pat_cd_salt(m, f, i, j, A, C, s):
    """Salt crust: pale blotches split by cracks that show the grey ash underneath, sparse bright grains."""
    if f == 'bottom': return -.5, None
    if min(A, C) >= 3:
        g = vgap(i, j, s, m.o.get('cell', 4))
        if g < .5: return -1.6, rgb(m.o.get('ash', '58545a'))
        if g < .85: return -.9, None
    blot = hsh(i // 2, j // 2, s) % 7
    d = -.5 if blot == 0 else .5 if blot == 1 else 0
    if hsh(i, j, s + 5) % 19 == 0: d += 1.2
    return d, None


add_pattern('cd_salt', pat_cd_salt, 'stone')


def salt_husk():
    r = Rig('fiend_salt_husk', 1344)
    salt = Mat('hsalt', 'f0eadc', 'cd_salt', cell=4)
    saltd = Mat('hsaltd', 'cbc4b2', 'cd_salt', cell=5)
    ash = Mat('hash', '6c686e', 'skin', stain='2a2628')
    ashd = Mat('hashd', '4a464c', 'skin')
    crystal = Mat('hcrystal', 'f6eee6', 'glass')
    crystalp = Mat('hcrystalp', 'e8c8c4', 'glass')
    rag = Mat('hrag', '5a4c3c', 'tatter', rag=3)
    eye = Mat('heye', 'ffe07a', 'glow')
    void, tooth = '120c0c', 'e8e0cc'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.2, 13, 0))
        r.box('leg' + k, saltd, s * 2.2, 6, 0, 3, 7, 3)
        r.bone('shin' + k, (s * 2.2, 7, 0), 'leg' + k)
        r.box('shin' + k, ashd, s * 2.2, 1, 0, 2, 6, 2)
        r.box('shin' + k, saltd, s * 2.2, 0, -.8, 3, 1, 4)
    r.bone('body', (0, 13, 0))
    r.box('body', ashd, 0, 11, 0, 6, 3, 4)
    r.box('body', rag, 0, 6, -1.8, 4, 6, 1)
    r.bone('chest', (0, 14, 0), 'body')

    def torso(F):
        c = F.w // 2
        for j in range(3, F.h - 1, 2):
            F.rect(1, j, F.w - 2, 1, (ashd, -1.1))
            F.rect(c - 2, j, 4, 1, (saltd, -.2))
        F.rect(1, 2, F.w - 2, 1, (ashd, -.4))
    r.box('chest', salt, 0, 14, 0, 8, 9, 5, deco={'front': torso})
    r.box('chest', saltd, 0, 22.5, .5, 11, 2, 6)
    for s in (-1, 1):
        r.box('chest', salt, s * 6.5, 21, .5, 5, 4, 6)
        r.box('chest', crystal, s * 6.5, 25, 1, 2, 5, 2)
        r.box('chest', crystalp, s * 8, 24, -.5, 2, 3, 2)
    for x, z, h in ((-2.5, 3.5, 5), (0, 4, 8), (2.5, 3.5, 6), (0, 5.5, 3)):
        r.box('chest', crystal if h > 4 else crystalp, x, 17 + (h < 5) * 3, z, 2, h, 2)
    r.bone('head', (0, 23, -1.5), 'chest')

    def face(F):
        F.rect(0, 0, 3, 2, salt)
        F.rect(0, 2, F.w, 1, void); F.rect(1, 3, 3, 3, void); F.rect(1, 1, 1, 2, void); F.rect(3, 1, 1, 2, void)
        F.px(1, 2, eye); F.px(3, 2, (eye, -1.4)); F.px(1, 1, (eye, -2.4)); F.px(3, 1, (eye, -2.4))
        F.px(0, 1, (ashd, -.6)); F.px(F.w - 1, 1, ashd); F.px(F.w - 1, 2, void)
        F.px(0, 3, (salt, -.4)); F.px(0, 4, (saltd, -.3)); F.px(F.w - 1, 3, (ashd, -1))
        F.px(1, 3, tooth); F.px(3, 3, tooth); F.px(2, 5, '3a2a24')
    r.box('head', ash, 0, 23, -1.5, 5, 5, 5, deco={'front': face})
    r.box('head', salt, 1, 28, -1, 5, 2, 6)
    r.box('head', crystal, -1.5, 29, .5, 2, 4, 2)
    r.box('head', crystalp, 1.5, 29, 1.5, 1, 3, 1)
    r.bone('jaw', (0, 24, -3.5), 'head')
    r.box('jaw', ashd, 0, 21.5, -2.5, 3, 2, 4, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, void), [F.px(i, 0, tooth) for i in range(0, F.w, 2)])})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5.5, 22, 0), 'chest')
        r.box('arm' + k, salt, s * 5.8, 15, 0, 3, 7, 3)
        r.bone('fore' + k, (s * 5.8, 15.5, 0), 'arm' + k)
        r.box('fore' + k, ash, s * 5.8, 8.5, 0, 3, 7, 3, deco={'front': lambda F: [F.px(1, j, (saltd, -.4)) for j in range(0, F.h, 3)]})
        r.box('fore' + k, crystal, s * 7.4, 12, 0, 1, 4, 1)
        r.box('fore' + k, crystalp, s * 7.8, 11, 1, 1, 2, 1)
        r.bone('hand' + k, (s * 5.8, 9, 0), 'fore' + k)
        r.box('hand' + k, saltd, s * 5.8, 6.5, 0, 3, 2, 3)
        for dx, ln in ((-1, 3), (0, 4), (1, 3)): r.box('hand' + k, ashd, s * 5.8 + dx, 6.5 - ln, -.5, 1, ln, 1)
    B = r.base
    B.update({'chest': (28, 0, 0), 'head': (-26, 0, 8), 'jaw': (18, 0, 0), 'legL': (-10, 0, 0), 'legR': (-6, 0, 0), 'shinL': (14, 0, 0), 'shinR': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-14, 0, 8)); B['fore' + k] = (-22, 0, 0); B['hand' + k] = (-16, 0, 0)
    r.spring(['jaw'], 2.8, .3, (1, 0, 0), 25)
    r.spring(['handL', 'handR'], 2.4, .35, (1, 0, 1), 20)

    def sway(t):
        return merge(breathe(t, 1.3, 7), {'jaw': (pos(t, 9, 1, .1), 0, 0), 'head': (0, 0, W(t, 3, 1, .3))}, sides('hand', (W(t, 8, 2, .1), 0, 0)))
    loop(r, 'idle', 2.6, sway)
    loop(r, 'walk', 1.2, lambda t: merge(stride(t, 22, .6, 26, 5), {'jaw': (pos(t, 8, 2), 0, 0)}, sides('hand', (W(t, 8, 2), 0, 0))))
    lift = merge(sides('arm', (-150, 0, 22)), sides('fore', (-30, 0, 0)), sides('hand', (-16, 0, 0)), {'chest': (-6, 0, 0), 'head': (-10, 0, 0), 'jaw': (42, 0, 0), 'legL': (-12, 0, 0)})
    smash = merge(sides('arm', (-46, 0, -6)), sides('fore', (-10, 0, 0)), sides('hand', (-34, 0, 0)), {'chest': (44, 0, 0), 'head': (-24, 0, 0), 'jaw': (4, 0, 0),
                                                                                                     'legL': (-26, 0, 0), 'legR': (14, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.36, lift), (.56, smash), (.76, smash), (1, {})], .56)
    slump = merge({'chest': (52, 0, 0), 'head': (24, 0, 0), 'jaw': (0, 0, 0)}, sides('arm', (30, 0, -14)), sides('fore', (-30, 0, 0)), sides('leg', (-50, 0, 0)), sides('shin', (68, 0, 0)))
    gasp = merge({'chest': (-18, 0, 0), 'head': (-44, 0, 0), 'jaw': (48, 0, 0)}, sides('arm', (-66, 0, 54)), sides('fore', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, slump), (.28, shake(slump, 5, 1)), (.6, gasp), (.8, shake(gasp, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 6. Crystal Scorpion

def crystal_scorpion():
    r = Rig('fiend_crystal_scorpion', 1345)
    chit = Mat('schit', 'a89878', 'hide', stain='3a2c1c')
    chitd = Mat('schitd', '6e6048', 'hide')
    ring = Mat('sring', '8a7a5c', 'ring')
    salt = Mat('ssalt', 'f2ecdc', 'glass')
    saltp = Mat('ssaltp', 'e8cfc4', 'glass')
    eye = Mat('seye', 'ffd060', 'glow')
    venom = Mat('svenom', 'ffd060', 'glow')
    r.bone('body', (0, 8, 0))

    def shell(F):
        for i in range(F.w):
            for j in range(F.h):
                if i == F.w // 2: F.px(i, j, (chitd, -.8))
        F.rect(0, 0, F.w, 1, (chit, .6))
    r.box('body', chit, 0, 5, 0, 9, 4, 9, deco={'top': shell})
    r.box('body', chitd, 0, 4, 0, 7, 1, 7)
    for x, z, h in ((-2.5, 1, 3), (0, -.5, 5), (2.5, 1.5, 3), (0, 3, 3), (-2, -2.5, 2)): r.box('body', salt if h > 2 else saltp, x, 9, z, 2, h, 2)
    r.bone('head', (0, 8.5, -4.5), 'body')

    def eyes(F):
        F.rect(0, 0, F.w, 1, (chitd, -.4))
        F.px(0, 1, eye); F.px(F.w - 1, 1, eye); F.px(1, 1, (eye, -1.8)); F.px(F.w - 2, 1, (eye, -1.8))
        F.rect(1, 2, F.w - 2, 1, (chitd, -1.4))
    r.box('head', chit, 0, 5.5, -6.5, 6, 3, 4, deco={'front': eyes})
    for s in (-1, 1): r.box('head', chitd, s * 1.2, 4, -9, 1, 2, 2)
    r.bone('abd', (0, 8, 4.5), 'body')
    r.box('abd', ring, 0, 5, 7.5, 7, 4, 6)
    r.bone('abd2', (0, 8, 10), 'abd')
    r.box('abd2', ring, 0, 5.5, 12.5, 5, 3, 5)
    legsets = [(-3.5, 14), (-1, 4), (1.5, -6), (4, -16)]
    for i, (z, yaw) in enumerate(legsets):
        for s, k in ((-1, 'R'), (1, 'L')):
            a, b = 'leg%s%d' % (k, i), 'leg%s%db' % (k, i)
            r.bone(a, (s * 4, 7.5, z), 'body')
            r.box(a, chit, s * 7, 7, z, 6, 2, 2)
            r.bone(b, (s * 10, 7.5, z), a)
            r.box(b, chitd, s * 10, 0, z, 2, 8, 2)
            r.box(b, chit, s * 10, 0, z - .8, 3, 1, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 3, 7.5, -4), 'body')
        r.box('arm' + k, chit, s * 3.5, 6.5, -7.5, 2, 3, 6)
        r.bone('claw' + k, (s * 3.5, 8, -10.5), 'arm' + k)
        r.box('claw' + k, chit, s * 4.5, 5.5, -13, 4, 3, 5, deco={'top': lambda F: [F.px(i, 0, (chitd, -.6)) for i in range(F.w)]})
        r.box('claw' + k, chitd, s * 2.8, 5.5, -12.5, 1, 3, 4)
        r.box('claw' + k, salt, s * 5.5, 8.5, -12.5, 2, 3, 2)
        r.bone('pinch' + k, (s * 3.5, 7, -15), 'claw' + k)
        r.box('pinch' + k, chit, s * 3.2, 5.5, -17, 2, 3, 4, deco={'front': lambda F: F.rect(0, 0, F.w, 1, salt)})
        r.box('pinch' + k, salt, s * 3.2, 5.8, -19.5, 1, 2, 1)
    prev = 'abd2'
    segs = [('tail', (0, 8.5, 14.5), 4, 4, 5), ('tail2', (0, 9, 19), 4, 4, 5), ('tail3', (0, 9, 23), 3, 3, 5), ('tail4', (0, 9, 27), 3, 3, 4)]
    for q, (n, piv, w, h, d) in enumerate(segs):
        r.bone(n, piv, prev)
        r.box(n, ring if q % 2 == 0 else chit, 0, piv[1] - h / 2 - .5, piv[2] + d / 2, w, h, d)
        prev = n
    r.bone('sting', (0, 8.5, 31), 'tail4')
    r.box('sting', venom, 0, 6.5, 32.5, 3, 3, 3)
    r.box('sting', salt, 0, 6.5, 34.5, 1, 2, 2)
    B = r.base
    B.update({'head': (6, 0, 0), 'abd': (-8, 0, 0), 'abd2': (-8, 0, 0), 'tail': (52, 0, 0), 'tail2': (62, 0, 0), 'tail3': (50, 0, 0), 'tail4': (40, 0, 0), 'sting': (24, 0, 0)})
    for i, (z, yaw) in enumerate(legsets):
        for s, k in ((-1, 'R'), (1, 'L')):
            B['leg%s%d' % (k, i)] = mirror(s, (0, yaw, 14))
            B['leg%s%db' % (k, i)] = mirror(s, (0, 0, -14))
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (4, 8, 0)); B['claw' + k] = mirror(s, (0, -6, 0)); B['pinch' + k] = mirror(s, (0, -14, 0))
    r.spring(['tail', 'tail2', 'tail3', 'tail4', 'sting'], 2.4, .3, (1, 0, 1), 24)
    r.spring(['pinchL', 'pinchR'], 3.2, .3, (0, 1, 0), 20)
    tail = ['tail', 'tail2', 'tail3', 'tail4', 'sting']
    legnames = ['leg%s%d' % (k, i) for i in range(4) for k in 'LR']

    def idle(t):
        p = {'body': (W(t, .8, 2), 0, W(t, 1, 1, .3)), 'head': (0, W(t, 6, 1, .3), 0), 'tail': (W(t, 4, 1, .1), 0, 0), 'tail2': (W(t, 5, 1, .2), 0, 0),
             'tail3': (W(t, 5, 1, .3), 0, 0), 'tail4': (W(t, 6, 1, .4), 0, 0)}
        p.update(sides('pinch', (0, W(t, 12, 2, .1), 0)))
        p.update(sides('claw', (0, W(t, 5, 1, .4), 0)))
        for i in range(4):
            for s, k in ((-1, 'R'), (1, 'L')):
                p['leg%s%d' % (k, i)] = (0, W(t, 3, 1, i * .17), 0)
        return p
    loop(r, 'idle', 2.4, idle)

    def skitter(t):
        p = {'body': (0, W(t, 3, 2), W(t, 1.5, 4)), 'tail': (W(t, 5, 2, .1), 0, 0), 'tail2': (W(t, 6, 2, .2), 0, 0), 'tail3': (W(t, 6, 2, .3), 0, 0)}
        for i, (z, yaw) in enumerate(legsets):
            for s, k in ((-1, 'R'), (1, 'L')):
                ph = ((i % 2) * .5 + (0 if k == 'L' else .5)) % 1
                p['leg%s%d' % (k, i)] = mirror(s, (0, W(t, 20, 2, ph), pos(t, 16, 2, ph + .25)))
        p.update(sides('claw', (0, W(t, 5, 2, .5), 0)))
        return p
    loop(r, 'walk', .6, skitter)
    wind = merge(sides('arm', (0, 18, 0)), sides('claw', (0, 30, 0)), sides('pinch', (0, 34, 0)), {'tail': (-10, 0, 0), 'tail2': (-18, 0, 0), 'tail3': (-14, 0, 0), 'tail4': (-10, 0, 0),
                                                                                                    'body': (-6, 0, 0), 'head': (-8, 0, 0)})
    hit = merge(sides('arm', (0, -14, 0)), sides('claw', (0, -16, 0)), sides('pinch', (0, -26, 0)), {'tail': (14, 0, 0), 'tail2': (10, 0, 0), 'tail3': (8, 0, 0), 'tail4': (18, 0, 0),
                                                                                                     'sting': (22, 0, 0), 'body': (6, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.34, wind), (.54, hit), (.74, hit), (1, {})], .54)
    tuck = merge(sides('arm', (0, -30, 0)), sides('claw', (0, -30, 0)), sides('pinch', (0, -20, 0)), {'tail': (-30, 0, 0), 'tail2': (-30, 0, 0), 'tail3': (-30, 0, 0), 'body': (4, 0, 0)},
                 {n: mirror(1 if n[3] == 'L' else -1, (0, 0, -26)) for n in legnames})
    flare = merge(sides('arm', (0, 28, 0)), sides('claw', (0, 40, 0)), sides('pinch', (0, 36, 0)), {'tail': (18, 0, 0), 'tail2': (12, 0, 0), 'tail3': (10, 0, 0), 'body': (-10, 0, 0),
                                                                                                    'head': (-12, 0, 0)})
    once(r, 'awaken', .7, [(0, tuck), (.26, shake(tuck, 4, 1)), (.58, flare), (.78, shake(flare, 3, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 7. Dune Scarab

def dune_scarab():
    r = Rig('fiend_dune_scarab', 1346)
    gold = Mat('agold', 'd2a23a', 'gold')
    goldd = Mat('agoldd', '8f6420', 'gold')
    chit = Mat('achit', '3c2c20', 'hide', stain='140c08')
    wing = Mat('awing', 'e8c870', 'membrane')
    sun = Mat('asun', 'ffd860', 'glow')
    eye = Mat('aeye', 'ffe890', 'glow')
    r.bone('body', (0, 7, 0))
    r.box('body', chit, 0, 4, 1, 9, 3, 13)
    r.bone('prono', (0, 7, -2.5), 'body')

    def glyph(F):
        c, m = F.w // 2, F.h // 2
        F.rect(c - 1, m - 1, 2, 2, sun)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
            if 0 <= c + dx - (dx > 0) < F.w and 0 <= m + dy - (dy > 0) < F.h: F.px(c + dx - (dx > 0), m + dy - (dy > 0), (sun, -1.2))
    r.box('prono', gold, 0, 7, -3.5, 8, 4, 6, deco={'top': glyph, 'front': lambda F: F.rect(0, 0, F.w, 1, (gold, 1))})
    r.box('prono', goldd, 0, 6.5, -6.8, 6, 3, 1)
    r.bone('head', (0, 8, -6.5), 'prono')

    def eyes(F):
        F.rect(0, 0, F.w, F.h, (chit, .3))
        F.px(0, 1, eye); F.px(F.w - 1, 1, eye)
    r.box('head', chit, 0, 5.5, -8.5, 5, 3, 3, deco={'front': eyes, 'left': lambda F: F.px(0, 1, eye), 'right': lambda F: F.px(F.w - 1, 1, eye)})
    r.box('head', gold, 0, 8.5, -10, 2, 2, 5)
    r.box('head', gold, 0, 9.5, -13.5, 2, 4, 1)
    for s in (-1, 1): r.box('prono', gold, s * 4.5, 9, -5, 1, 3, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('mand' + k, (s * 2, 6.5, -9.5), 'head')
        r.box('mand' + k, goldd, s * 2.5, 5.5, -12, 1, 2, 5)
        r.box('mand' + k, gold, s * 1.8, 5.8, -14.8, 1, 1, 2)
        r.bone('elytra' + k, (s * 5, 9.8, 4), 'body')

        def seam(F, s=s):
            for j in range(F.h): F.px(F.w - 1 if s > 0 else 0, j, (goldd, -1))
            F.px(1, 2, sun); F.px(3, 5, sun); F.px(2, 7, (sun, -1)); F.px(F.w - 2, 4, (sun, -1.4))
            for j in range(0, F.h, 3): F.px(F.w // 2, j, (goldd, -.4))
        r.box('elytra' + k, gold, s * 2.5, 7, 4, 5, 3, 10, deco={'top': seam})
        r.box('elytra' + k, goldd, s * 2.5, 6.5, 9, 4, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('wing' + k, (s * 1.5, 8.5, 3), 'body')
        r.box('wing' + k, wing, s * 4, 8, 4, 5, 1, 10)
    r.box('body', gold, 0, 7, 3, 7, 1, 8, deco={'top': lambda F: [F.px(i, j, (sun, -.8 if j % 3 else 0)) for i in (1, F.w - 2) for j in range(1, F.h - 1, 2)]})
    legsets = [(-4.5, 22, 3), (0, 0, 2), (4.5, -22, 2)]
    for i, (z, yaw, w) in enumerate(legsets):
        for s, k in ((-1, 'R'), (1, 'L')):
            a, b = 'leg%s%d' % (k, i), 'leg%s%db' % (k, i)
            r.bone(a, (s * 4.5, 6, z), 'body')
            r.box(a, chit if i else goldd, s * 6.8, 5.5, z, 5, 2, w)
            r.bone(b, (s * 9, 6.5, z), a)
            r.box(b, goldd if i == 0 else chit, s * 9, 0, z, 2, 6, w if i == 0 else 2)
            r.box(b, chit, s * 9, 0, z - 1, 3, 1, 3)
            if i == 0:
                for dz in (-1, 1): r.box(b, gold, s * 9, 0, z + dz * 1.2, 1, 2, 1)
    B = r.base
    B.update({'head': (4, 0, 0)})
    for i, (z, yaw, w) in enumerate(legsets):
        for s, k in ((-1, 'R'), (1, 'L')):
            B['leg%s%d' % (k, i)] = mirror(s, (0, yaw * .5, 14))
            B['leg%s%db' % (k, i)] = mirror(s, (0, 0, -14))
    for s, k in ((-1, 'R'), (1, 'L')):
        B['mand' + k] = mirror(s, (0, 10, 0))
        B['wing' + k] = mirror(s, (0, 78, 0))
    r.spring(['mandL', 'mandR'], 3.4, .28, (0, 1, 0), 20)
    legnames = ['leg%s%d' % (k, i) for i in range(3) for k in 'LR']

    def idle(t):
        p = {'body': (W(t, .8, 2), 0, W(t, 1, 1, .3)), 'head': (W(t, 4, 1, .2), W(t, 8, 1, .5), 0)}
        p.update(sides('mand', (0, pos(t, 10, 2, .1) - 4, 0)))
        p.update(sides('elytra', (0, 0, pos(t, 3, 1, .3))))
        for i in range(3):
            for s, k in ((-1, 'R'), (1, 'L')): p['leg%s%d' % (k, i)] = (0, W(t, 3, 1, i * .2), 0)
        return p
    loop(r, 'idle', 2.2, idle)

    def scuttle(t):
        p = {'body': (0, W(t, 3, 2), W(t, 1.5, 4)), 'head': (0, W(t, 5, 2, .3), 0)}
        for i, (z, yaw, w) in enumerate(legsets):
            for s, k in ((-1, 'R'), (1, 'L')):
                ph = ((i % 2) * .5 + (0 if k == 'L' else .5)) % 1
                p['leg%s%d' % (k, i)] = mirror(s, (0, W(t, 24, 2, ph), pos(t, 18, 2, ph + .25)))
        p.update(sides('mand', (0, W(t, 6, 2), 0)))
        return p
    loop(r, 'walk', .55, scuttle)
    rear = merge({'body': (-22, 0, 0), 'head': (-14, 0, 0)}, sides('mand', (0, 36, 0)), sides('elytra', (0, 0, 32)), sides('wing', (0, -52, 0)))
    ram = merge({'body': (12, 0, 0), 'head': (8, 0, 0)}, sides('mand', (0, -22, 0)), sides('elytra', (0, 0, 6)))
    once(r, 'strike', .5, [(0, {}), (.34, rear), (.54, ram), (.74, ram), (1, {})], .54)
    huddle = merge({'body': (6, 0, 0), 'head': (16, 0, 0)}, sides('mand', (0, -26, 0)), sides('wing', (0, 0, 0)),
                   {n: mirror(1 if n[3] == 'L' else -1, (0, 0, -22)) for n in legnames})
    flare = merge({'body': (-18, 0, 0), 'head': (-24, 0, 0)}, sides('mand', (0, 38, 0)), sides('elytra', (0, 0, 56)), sides('wing', (0, -62, 0)))
    once(r, 'awaken', .7, [(0, huddle), (.28, shake(huddle, 3, 1)), (.58, flare), (.78, shake(flare, 3, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 8. Censer Monk

def censer_monk():
    r = Rig('fiend_censer_monk', 1347)
    robe = Mat('mrobe', 'd6ccb4', 'tatter', rag=3, stain='6a5a3c')
    robed = Mat('mrobed', 'a89a7c', 'tatter', rag=4, stain='4a3c28')
    hood = Mat('mhood', '8a7a5c', 'tatter', rag=2, stain='3a2e1c')
    gold = Mat('mgold', 'd8a838', 'gold')
    cage = Mat('mcage', 'd8a838', 'cage')
    skin = Mat('mskin', 'c8a888', 'skin')
    rope = Mat('mrope', '8a6a3a', 'wood')
    chain = Mat('mchain', '8a8478', 'chain')
    ember = Mat('member', 'ff9a2a', 'glow')
    sun = Mat('msun', 'ffd860', 'glow')
    void = '120c08'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 1.8, 13, 0))
        r.box('leg' + k, robed, s * 1.8, 7, 0, 3, 6, 3)
        r.bone('shin' + k, (s * 1.8, 7.5, 0), 'leg' + k)
        r.box('shin' + k, robed, s * 1.8, 3, 0, 3, 4, 3)
        r.box('shin' + k, skin, s * 1.8, .5, 0, 2, 3, 2)
        r.box('shin' + k, skin, s * 1.8, 0, -.8, 3, 1, 4)
    r.bone('body', (0, 13, 0))
    r.box('body', robe, 0, 11.5, 0, 7, 3, 5)
    r.box('body', rope, 0, 11.5, 0, 8, 1, 6, deco={'front': lambda F: [F.px(i, 0, (rope, .6 if i % 2 else -.6)) for i in range(F.w)]})
    for n, piv, bx in [('skirtF', (0, 12.5, -2.8), (0, 2, -3.2, 8, 11, 1)), ('skirtB', (0, 12.5, 2.8), (0, 2, 3.2, 8, 11, 1))]:
        r.bone(n, piv, 'body')
        r.box(n, robe, *bx, deco={'front': lambda F: F.rect(0, F.h - 2, F.w, 1, (gold, -.2)), 'back': lambda F: F.rect(0, F.h - 2, F.w, 1, (gold, -.2))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('skirt' + k, (s * 3.5, 12.5, 0), 'body')
        r.box('skirt' + k, robed, s * 4.2, 2.5, 0, 1, 10, 5)
    r.bone('rope', (0, 12.5, -3), 'body')
    r.box('rope', rope, 0, 6.5, -3.4, 1, 6, 1)
    r.box('rope', gold, 0, 5, -3.4, 2, 2, 1)
    r.bone('bell', (3.8, 12.5, -3), 'body')

    def belltex(F):
        F.rect(0, 0, F.w, 1, (gold, 1)); F.rect(0, F.h - 1, F.w, 1, (gold, -.8))
    r.box('bell', gold, 3.8, 8.5, -3.4, 3, 3, 3, deco={'front': belltex})
    r.box('bell', robed, 3.8, 11.5, -3.4, 1, 1, 1)
    r.bone('chest', (0, 14, 0), 'body')

    def front(F):
        c = F.w // 2
        for j in range(F.h): F.px(c - 1, j, (robed, -.5)); F.px(c, j, (robed, -.5))
        F.rect(0, 0, F.w, 1, (gold, .3))
    r.box('chest', robe, 0, 14, 0, 7, 9, 5, deco={'front': front})
    r.box('chest', gold, 0, 22.5, 0, 10, 1, 6, deco={'top': lambda F: [F.px(i, j, (gold, .8)) for i in range(F.w) for j in range(F.h) if (i + j) % 2 == 0]})
    r.box('chest', robed, 0, 23.5, 0, 11, 2, 7)
    for n, z, tag in (('scapF', -3.2, 'front'), ('scapB', 3.2, 'back')):
        r.bone(n, (0, 22, z), 'chest')

        def emblem(F, tag=tag):
            c = F.w // 2
            F.rect(0, 0, F.w, 1, gold); F.rect(0, F.h - 1, F.w, 1, gold)
            if tag == 'front':
                F.rect(c - 1, 2, 2, 2, sun); F.px(c - 2, 3, (sun, -1)); F.px(c + 1, 3, (sun, -1)); F.px(c - 1, 1, (sun, -1.4)); F.px(c, 4, (sun, -1.4))
            for j in range(5, F.h - 2): F.px(0, j, (gold, -.3)); F.px(F.w - 1, j, (gold, -.3))
        r.box(n, robe, 0, 6, z + (-.4 if z < 0 else .4), 5, 16, 1, deco={'front': emblem, 'back': emblem})
    r.bone('head', (0, 23, 0), 'chest')

    def cowl(F):
        F.rect(0, 0, F.w, 1, (hood, .5))
        for j in range(1, F.h): F.px(0, j, (gold, .2)); F.px(F.w - 1, j, (gold, -.4))
        F.rect(1, 1, F.w - 2, F.h - 1, void)
        F.px(1, 3, (hood, -1)); F.px(F.w - 2, 3, (hood, -1))
        F.px(2, 3, sun); F.px(F.w - 3, 3, sun); F.px(3, 3, (sun, -2)); F.px(F.w - 4, 3, (sun, -2))
        for i in range(2, F.w - 2): F.px(i, 5, gold if i % 2 else (gold, -1.4))
        F.rect(1, 1, F.w - 2, 1, (hood, -1.4))
    r.box('head', hood, 0, 23, -.2, 7, 8, 7, deco={'front': cowl})
    r.box('head', hood, 0, 31, .3, 5, 3, 5)
    r.box('head', hood, 0, 34, .8, 3, 2, 3)
    r.bone('hoodB', (0, 31, 3), 'head')
    r.box('hoodB', hood, 0, 20, 3.4, 6, 11, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4.8, 22, 0), 'chest')
        r.box('arm' + k, robe, s * 5, 15, 0, 3, 7, 3)
        r.bone('fore' + k, (s * 5, 15.5, 0), 'arm' + k)
        r.box('fore' + k, robe, s * 5, 8.5, 0, 4, 7, 4, deco={'front': lambda F: F.rect(0, F.h - 2, F.w, 1, gold)})
        r.bone('hand' + k, (s * 5, 9, 0), 'fore' + k)
        r.box('hand' + k, skin, s * 5, 7, 0, 2, 2, 2)
    # censer on a chain in the right hand
    r.bone('chain1', (-5, 7.5, 0), 'handR')
    r.box('chain1', chain, -5, 3.5, 0, 1, 4, 1)
    r.bone('chain2', (-5, 3.5, 0), 'chain1')
    r.box('chain2', chain, -5, -.5, 0, 1, 4, 1)
    r.bone('chain3', (-5, -.5, 0), 'chain2')
    r.box('chain3', chain, -5, -4.5, 0, 1, 4, 1)
    r.bone('censer', (-5, -4.5, 0), 'chain3')
    r.box('censer', gold, -5, -6.5, 0, 3, 1, 3)
    r.box('censer', cage, -5, -10.5, 0, 5, 4, 5)
    r.box('censer', ember, -5, -9.5, 0, 3, 2, 3)
    r.box('censer', gold, -5, -11.5, 0, 3, 1, 3)
    for dx in (-1, 1): r.box('censer', gold, -5 + dx * 2.5, -10.5, 0, 1, 4, 1)
    # handbell in the left hand
    r.bone('handbell', (5, 8, 0), 'handL')
    r.box('handbell', rope, 5, 8, 0, 1, 3, 1)
    r.box('handbell', gold, 5, 3, 0, 4, 5, 4, deco={'front': belltex, 'back': belltex})
    r.box('handbell', gold, 5, 2, 0, 5, 1, 5)
    r.bone('clapper', (5, 3.5, 0), 'handbell')
    r.box('clapper', rope, 5, 1, 0, 1, 3, 1)
    B = r.base
    B.update({'chest': (4, 0, 0), 'head': (-4, 0, 0), 'hoodB': (8, 0, 0), 'armR': (-44, 0, -12), 'foreR': (-52, 0, 0), 'handR': (6, 0, 0),
              'armL': (-40, 0, 18), 'foreL': (-70, 0, 0), 'handL': (-20, 0, 0), 'skirtB': (4, 0, 0), 'scapB': (3, 0, 0),
              'chain1': (84, 0, 0), 'chain2': (8, 0, 0), 'chain3': (6, 0, 0), 'handbell': (124, 0, 0), 'clapper': (10, 0, 0)})
    r.spring(['skirtF', 'skirtB', 'skirtL', 'skirtR', 'hoodB', 'scapF', 'scapB'], 1.8, .35, (1, 0, 1), 32)
    r.spring(['chain1', 'chain2', 'chain3', 'censer'], 1.6, .22, (1, 0, 1), 55)
    r.spring(['bell', 'rope', 'clapper'], 2.8, .3, (1, 0, 1), 30)
    swing = ['chain1', 'chain2', 'chain3', 'censer']

    def sway(t):
        p = {'chest': (W(t, 1.5), W(t, 2, 1, .3), W(t, 1.2, 1, .2)), 'head': (W(t, -1.5, 1, .1), W(t, 9, 1, .45), W(t, 2, 1, .2)), 'body': (0, 0, W(t, 1, 1, .25)),
             'handbell': (W(t, 4, 3, .1), 0, W(t, 3, 3, .3)), 'bell': (W(t, 6, 2, .1), 0, W(t, 4, 2))}
        p.update({'scapF': (W(t, 3, 1, .2), 0, 0), 'scapB': (W(t, 3, 1, .45), 0, 0)})
        return merge(p, chainwave(swing, t, 8, 0, .1, 1, .2), chainwave(swing, t, 6, 2, .1, 1, .1))
    loop(r, 'idle', 3.0, sway)

    def pace(t):
        p = stride(t, 20, .3, 22, 4)
        p['armR'] = (W(t, 6, 1, .5), 0, 0); p['armL'] = (W(t, -6, 1, .5), 0, 0)
        p['foreR'] = (W(t, 4, 2, .2), 0, 0)
        p['handbell'] = (W(t, 8, 2, .3), 0, W(t, 6, 2))
        p['bell'] = (W(t, 14, 2, .1), 0, W(t, 6, 2))
        return merge(p, chainwave(swing, t, 14, 0, .1, 1, .2), chainwave(swing, t, 8, 2, .1, 2, .1), {'scapF': (W(t, 10, 1), 0, 0), 'scapB': (W(t, 10, 1, .3), 0, 0)})
    loop(r, 'walk', 1.2, pace)
    back = merge({'armR': (-30, 0, -40), 'foreR': (-110, 0, 0), 'chest': (-12, -22, 0), 'head': (-8, 12, 0), 'legL': (-12, 0, 0), 'armL': (-90, 0, 26), 'foreL': (-30, 0, 0)},
                 {n: (-34, 0, 0) for n in swing})
    out = merge({'armR': (-70, 0, 6), 'foreR': (-24, 0, 0), 'chest': (14, 22, 0), 'head': (-10, -12, 0), 'legR': (-22, 0, 0), 'legL': (16, 0, 0), 'armL': (-30, 0, 16)},
                {n: (20, 0, 0) for n in swing})
    once(r, 'strike', .5, [(0, {}), (.36, back), (.56, out), (.76, out), (1, {})], .56)
    bow = merge({'chest': (26, 0, 0), 'head': (32, 0, 0), 'armR': (-20, 0, -10), 'foreR': (-24, 0, 0), 'armL': (-18, 0, 14), 'foreL': (-40, 0, 0)}, sides('leg', (-28, 0, 0)), sides('shin', (48, 0, 0)))
    praise = merge({'chest': (-14, 0, 0), 'head': (-30, 0, 0), 'armR': (-146, 0, -30), 'foreR': (-20, 0, 0), 'armL': (-146, 0, 30), 'foreL': (-20, 0, 0)})
    once(r, 'awaken', .7, [(0, bow), (.24, shake(bow, 3, 2)), (.4, shake(bow, -3, 2)), (.66, praise), (1, {})])
    return r


# ---- END RIGS

RIGS = [rime_wraith, winter_hound, ice_ghoul, frozen_knight, salt_husk, crystal_scorpion, dune_scarab, censer_monk]
NAMES = ['Rime Wraith', 'Winter Hound', 'Ice Ghoul', 'Frozen Knight', 'Salt Husk', 'Crystal Scorpion', 'Dune Scarab', 'Censer Monk']

if __name__ == '__main__':
    main(sys.modules[__name__])
