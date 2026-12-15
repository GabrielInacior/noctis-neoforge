"""Court of Thorns creatures, second roster: thornlands, the weeping grove and the sanguine sea.

    briar_hound, rose_widow            thornlands
    willow_wretch, tear_moth           weeping grove
    drowned_sailor, gore_manta         sanguine sea

Build and review with tools/fiends2_common.py's CLI (see its docstring).
"""
from fiends2_common import *
from fiends2_common import add_pattern, main


def th_bark(m, f, i, j, A, C, s):
    """Furrowed bark: deep vertical grooves, knots, a lighter ridge between them; moss on top faces."""
    if f == 'bottom': return -.5, None
    d = 0
    k = (i + s) % 4
    if f in SIDES and C >= 4:
        d += (.55, .1, -1.3, -.3)[k]
        if hsh(i // 2, j // 3, s + 5) % 7 == 0 and j % 3 == 1: d -= 1.2
    if f == 'top' and m.o.get('moss') and hsh(i, j, s + 3) % 3 == 0: return 0, rgb(m.o['moss'])
    return d, None


def th_barnacle(m, f, i, j, A, C, s):
    """Waterlogged flesh crusted with barnacle rosettes and coral."""
    h = hsh(i // 2, j // 2, s + 21)
    if min(A, C) >= 3 and h % 6 == 0 and (i + j) % 2 == 0: return .9, rgb(m.o.get('crust', 'd8c8b0'))
    if min(A, C) >= 3 and h % 9 == 1: return 0, rgb(m.o.get('coral', 'b0202c'))
    return ((hsh(i, j, s) % 5) - 2) * .2, None


add_pattern('th_bark', th_bark, 'wood')
add_pattern('th_barnacle', th_barnacle, 'skin')


# ---------------------------------------------------------------- 1. Briar Hound

def briar_hound():
    r = Rig('fiend_briar_hound', 1310)
    hide = Mat('hide', 'a01c38', 'hide', grain=1.2)
    hided = Mat('hided', '6a1028', 'hide', grain=1.2)
    belly = Mat('belly', 'c85a68', 'skin')
    thorn = Mat('thorn', '2e1a1c', 'bone', ring=2)
    tip = Mat('tip', 'e8d8c0', 'bone', ring=2)
    petal = Mat('petal', 'd8304e', 'scallop', period=5)
    petald = Mat('petald', '8a1430', 'scallop', period=5)
    eye = Mat('eye', 'ff3a4a', 'glow')
    bud = Mat('bud', 'ff3a58', 'glow')
    sock, tooth, gum = '120408', 'f0ead8', '4a0a16'

    def spike(F): F.rect(0, 0, F.w, F.h, (tip, 0))
    r.bone('body', (0, 10, 4))
    r.box('body', hide, 0, 6.5, 4.5, 4, 4, 6)
    r.box('body', hided, 0, 6, 4.5, 3, 1, 5)
    for z in (3, 5, 7): r.box('body', thorn, 0, 10.5, z, 1, 2, 1, deco={'top': spike})
    r.bone('chest', (0, 10, 0), 'body')

    def ribs(F):
        for j in range(1, F.h - 1, 2):
            for i in range(1, F.w - 1): F.px(i, j, (hided, -1))
        F.rect(0, F.h - 1, F.w, 1, belly)
    r.box('chest', hide, 0, 5.5, -3, 5, 6, 6, deco={'left': ribs, 'right': ribs})
    for z in (-5, -2.5, 0): r.box('chest', thorn, 0, 11.5, z, 1, 3 if z < 0 else 2, 1, deco={'top': spike})
    r.bone('neck', (0, 10.5, -5.5), 'chest')
    r.box('neck', hide, 0, 9, -7, 3, 4, 3)
    r.box('neck', thorn, 0, 13, -7, 1, 2, 1, deco={'top': spike})
    r.bone('head', (0, 12, -8.5), 'neck')

    def mug(F):
        F.rect(0, 0, F.w, 1, (hided, -.4))
        F.px(0, 1, sock); F.px(1, 1, eye); F.px(2, 1, eye); F.px(3, 1, sock)
        F.px(0, 2, (hide, -1.2)); F.px(3, 2, (hide, -1.2))
    r.box('head', hide, 0, 9.5, -10, 4, 4, 4, deco={'front': mug})

    def snout(F):
        F.px(0, 0, '0a0306'); F.px(1, 0, '0a0306')
        for i in range(F.w): F.px(i, F.h - 1, tooth if i % 2 == 0 else gum)
    r.box('head', belly, 0, 9.5, -13.5, 2, 2, 3, deco={'front': snout, 'left': lambda F: [F.px(i, F.h - 1, tooth) for i in range(0, F.w, 2)],
                                                         'right': lambda F: [F.px(i, F.h - 1, tooth) for i in range(1, F.w, 2)]})
    for s in (-1, 1):
        r.box('head', thorn, s * 2.2, 8.5, -11.2, 1, 2, 1)
        r.box('head', thorn, s * 1.4, 9, -14.6, 1, 1, 1, deco={'bottom': spike})
    r.bone('jaw', (0, 10, -11), 'head')

    def jawtop(F):
        F.rect(0, 0, F.w, F.h, gum)
        for j in range(F.h): F.px(0, j, tooth if j % 2 else gum); F.px(F.w - 1, j, tooth if j % 2 else gum)
    r.box('jaw', hided, 0, 8.5, -13, 2, 1, 4, deco={'top': jawtop})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 1.6, 13.3, -9.5), 'head')
        r.box('ear' + k, petal, s * 1.9, 13.3, -9.5, 2, 3, 2, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, (petald, -.5))})
        r.box('ear' + k, petald, s * 1.9, 14.3, -9.5, 1, 2, 1)
        r.box('ear' + k, thorn, s * 2.5, 13.3, -8, 1, 1, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 2.3, 9, -4), 'chest')
        r.box('arm' + k, hide, s * 2.3, 4.5, -4, 2, 5, 2)
        r.box('arm' + k, thorn, s * 3.5, 7, -4, 1, 1, 2)
        r.bone('fore' + k, (s * 2.3, 4.6, -4), 'arm' + k)
        r.box('fore' + k, hided, s * 2.3, 1, -4, 2, 4, 2)
        r.bone('paw' + k, (s * 2.3, 1.2, -4), 'fore' + k)
        r.box('paw' + k, hided, s * 2.3, 0, -5, 2, 1, 4)
        for dx in (-.5, .5): r.box('paw' + k, tip, s * 2.3 + dx, 0, -7.5, 1, 1, 1)
        r.bone('leg' + k, (s * 2.4, 9, 5), 'body')
        r.box('leg' + k, hide, s * 2.6, 4.5, 5, 3, 5, 3)
        r.box('leg' + k, thorn, s * 4.3, 8, 5.5, 1, 2, 1, deco={'top': spike})
        r.bone('hock' + k, (s * 2.6, 4.6, 6), 'leg' + k)
        r.box('hock' + k, hided, s * 2.6, 1, 6.5, 2, 4, 2)
        r.bone('foot' + k, (s * 2.6, 1.2, 6.5), 'hock' + k)
        r.box('foot' + k, hided, s * 2.6, 0, 5.5, 2, 1, 4)
        for dx in (-.5, .5): r.box('foot' + k, tip, s * 2.6 + dx, 0, 3, 1, 1, 1)
    prev = 'body'
    for k, (n, piv, w) in enumerate([('tail', (0, 10, 7.5), 2), ('tail2', (0, 10, 10.5), 2), ('tail3', (0, 10, 13.5), 2)]):
        r.bone(n, piv, prev)
        r.box(n, hide if k < 2 else hided, 0, piv[1] - w, piv[2] + 1.5, w, w, 3)
        prev = n
    # a plume of thorns fans out of the tail tip
    for dx, h in ((-2, 2), (-1, 3), (0, 4), (1, 3), (2, 2)):
        r.box('tail3', thorn, dx, 9, 16.5, 1, h, 1, deco={'top': spike})
    r.box('tail3', bud, 0, 8, 16.5, 3, 1, 2)
    B = r.base
    B.update({'chest': (6, 0, 0), 'neck': (22, 0, 0), 'head': (-16, 0, 0), 'tail': (-26, 0, 0), 'tail2': (10, 0, 0), 'tail3': (22, 0, 0), 'jaw': (4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = (-4, 0, 0); B['leg' + k] = (-14, 0, 0); B['hock' + k] = (28, 0, 0); B['foot' + k] = (-14, 0, 0)
        B['ear' + k] = mirror(s, (-6, 0, 22))
    r.spring(['tail', 'tail2', 'tail3'], 2.2, .28, (1, 1, 0), 40)
    r.spring(['earL', 'earR'], 3.5, .25, (1, 0, 1), 25)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 22)
    tail = ['tail', 'tail2', 'tail3']
    loop(r, 'idle', 1.8, lambda t: merge(
        {'chest': (W(t, 1.4), 0, 0), 'neck': (W(t, -2, 1, .1), W(t, 8, 1, .3), 0), 'head': (W(t, 3, 2, .2), W(t, 8, 1, .5), W(t, 4, 1, .6)),
         'jaw': (pos(t, 8, 2, .1), 0, 0), 'body': (W(t, -.6), 0, 0), 'armL': (pos(t, 8, 1, .7) * (wave(t, 1, .7) > .6), 0, 0)},
        chainwave(tail, t, 9, 1, .14), sides('ear', (W(t, 7, 1, .8) * (wave(t, 1, .8) > .5), 0, W(t, 4, 3)))))

    def bound(t):
        p = {}
        for k, ph in (('L', 0), ('R', .08)):
            p['arm' + k] = (W(t, 44, 1, ph), 0, 0)
            p['fore' + k] = (pos(t, 44, 1, ph + .3), 0, 0)
            p['paw' + k] = (W(t, -18, 1, ph + .1), 0, 0)
            p['leg' + k] = (W(t, 40, 1, ph + .5), 0, 0)
            p['hock' + k] = (-pos(t, 36, 1, ph + .75), 0, 0)
            p['foot' + k] = (W(t, 14, 1, ph + .4), 0, 0)
        p['chest'] = (W(t, 5, 1, .1), 0, 0)
        p['body'] = (W(t, -6, 1, .1), 0, 0)
        p['neck'] = (W(t, -5, 1, .2), 0, 0)
        p['head'] = (W(t, 4, 1, .3), 0, 0)
        return merge(p, chainwave(tail, t, 11, 1, .15), {'tail': (-8, 0, 0)}, sides('ear', (W(t, 12, 1, .4), 0, 0)))
    loop(r, 'walk', .6, bound)
    coil = merge({'chest': (14, 0, 0), 'neck': (18, 0, 0), 'head': (-14, 0, 0), 'jaw': (40, 0, 0), 'tail': (-10, 0, 0)}, sides('arm', (-34, 0, 0)), sides('fore', (30, 0, 0)),
                 sides('leg', (24, 0, 0)), sides('hock', (-26, 0, 0)))
    pounce = merge({'chest': (-12, 0, 0), 'neck': (-6, 0, 0), 'head': (8, 0, 0), 'jaw': (-6, 0, 0), 'tail': (22, 0, 0)}, sides('arm', (-62, 0, 0)), sides('fore', (-12, 0, 0)),
                   sides('paw', (-30, 0, 0)), sides('leg', (36, 0, 0)), sides('hock', (-34, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.32, coil), (.52, pounce), (.72, merge(pounce, {'jaw': (6, 0, 0)})), (1, {})], .52)
    curl = merge({'chest': (30, 0, 0), 'neck': (26, 0, 0), 'head': (22, 0, 0), 'tail': (-30, 40, 0), 'tail2': (0, 40, 0), 'tail3': (0, 40, 0)}, sides('arm', (30, 0, 0)),
                 sides('fore', (-70, 0, 0)), sides('leg', (-44, 0, 0)), sides('hock', (70, 0, 0)))
    howl = merge({'chest': (-24, 0, 0), 'neck': (-30, 0, 0), 'head': (-28, 0, 0), 'jaw': (46, 0, 0), 'tail': (30, 0, 0)}, sides('arm', (-18, 0, 0)), sides('ear', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, curl), (.24, shake(curl, -5)), (.56, howl), (.78, shake(howl, 4, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 2. Rose Widow

def th_mesh(m, f, i, j, A, C, s):
    """Veil mesh: every other pixel is open so the face behind shows through; a solid hem."""
    if f in ('top', 'bottom'): return 0, None
    if A >= 3 and C >= 3 and 0 < i < A - 1 and 0 < j < C - 1 and not (i % 2 == 0 and j % 2 == 0): return None
    return (-.5 if j == C - 1 else .2 if (i + j) % 2 == 0 else 0), None


add_pattern('th_mesh', th_mesh, 'cloth')


def rose_widow():
    r = Rig('fiend_rose_widow', 1311)
    mourn = Mat('mourn', '241a2a', 'tatter', rag=3, stain='0a0610')
    mournd = Mat('mournd', '160e1a', 'tatter', rag=4)
    mesh = Mat('mesh', '120a16', 'th_mesh')
    petal = Mat('petal', 'b01a3c', 'scallop', period=5)
    petal2 = Mat('petal2', '7c1030', 'scallop', period=5)
    petal3 = Mat('petal3', 'e0405e', 'scallop', period=5)
    skin = Mat('skin', 'c4b8c8', 'skin')
    skind = Mat('skind', 'a094ac', 'skin')
    vine = Mat('vine', '2a3422', 'th_bark', moss='3e5a2a')
    thorn = Mat('thorn', '2e1a1c', 'bone', ring=2)
    tip = Mat('tip', 'e8d8c0', 'bone', ring=2)
    wood = Mat('wood', '3a1e1a', 'wood')
    leather = Mat('leather', '4a1428', 'leather')
    cord = Mat('cord', 'd8a0a8', 'cloth')
    bud = Mat('bud', 'ff3050', 'glow')
    eye = Mat('eye', 'ff2a4a', 'glow')
    sock, mouth = '12060c', '3a0814'

    def spike(F): F.rect(0, 0, F.w, F.h, (tip, 0))
    r.bone('body', (0, 15, 0))
    r.box('body', mournd, 0, 4, 0, 8, 11, 6)
    r.box('body', leather, 0, 14.5, 0, 7, 1, 5, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (petal3, 0)), F.px(F.w // 2, 0, bud))})
    for n, piv, tiers in [('skirtF', (0, 14, -3.5), [(0, 10, -3.8, 8, 5, 1, petal), (0, 5, -4.6, 11, 5, 1, petal2), (0, 0, -5.4, 13, 5, 1, petal3)]),
                          ('skirtB', (0, 14, 3.5), [(0, 10, 3.8, 8, 5, 1, petal), (0, 5, 4.6, 11, 5, 1, petal2), (0, 0, 5.4, 13, 5, 1, petal)])]:
        r.bone(n, piv, 'body')
        for x, y, z, w, h, d, m in tiers: r.box(n, m, x, y, z, w, h, d)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('skirt' + k, (s * 4, 14, 0), 'body')
        for x, y, w, h, d, m in [(4.8, 10, 1, 5, 6, petal2), (5.8, 5, 1, 5, 9, petal), (6.8, 0, 1, 5, 11, petal3)]:
            r.box('skirt' + k, m, s * x, y, 0, w, h, d)
    r.bone('chest', (0, 15.5, 0), 'body')

    def laces(F):
        c = F.w // 2
        for j in range(1, F.h - 1):
            F.px(c, j, (petal3, -.4))
            if j % 2 == 0: F.px(c - 1, j, petal2); F.px(c + 1, j, petal2)
        F.px(c, 0, skind)
    r.box('chest', leather, 0, 15.5, 0, 6, 8, 4, deco={'front': laces})
    r.box('chest', mourn, 0, 22.5, 0, 8, 2, 5)
    for x in (-3.5, 3.5): r.box('chest', petal3, x, 24, 0, 2, 1, 3)
    r.box('chest', petal2, 0, 20.5, 2.5, 8, 4, 1)
    r.bone('head', (0, 24, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (mournd, 0))
        F.px(1, 2, sock); F.px(4, 2, sock); F.px(1, 3, eye); F.px(4, 3, eye); F.px(2, 3, (skin, -1)); F.px(3, 3, (skin, -1))
        F.px(2, 5, mouth); F.px(3, 5, mouth); F.px(0, 4, (skind, -.8)); F.px(5, 4, (skind, -.8))
    r.box('head', skin, 0, 24, 0, 6, 6, 5, deco={'front': face})
    r.box('head', mesh, 0, 24, -3.3, 7, 6, 1)
    r.box('head', mourn, 0, 29.5, .3, 7, 2, 7)
    for s in (-1, 1): r.box('head', mournd, s * 3.4, 22, .5, 1, 8, 6)
    # rose crown: a bloom ringed by thorns
    r.box('head', petal3, 0, 31.5, 0, 3, 2, 3, deco={'top': lambda F: F.rect(1, 1, 1, 1, bud)})
    for x, z in ((-3, 0), (3, 0), (0, -3), (0, 3)): r.box('head', petal, x, 31, z, 2, 2, 2)
    for x, z in ((-3.5, -3), (3.5, -3), (-3.5, 3), (3.5, 3)): r.box('head', thorn, x, 31, z, 1, 3, 1, deco={'top': spike})
    r.bone('veilB', (0, 30, 3), 'head')
    r.box('veilB', mournd, 0, 17, 3.6, 7, 13, 1)
    r.bone('veilB2', (0, 17, 3.6), 'veilB')
    r.box('veilB2', mournd, 0, 8, 3.6, 8, 9, 1)
    arms(r, 4.5, 23, vine, vine, skind, 2, 6, 6, claws=(thorn, 3))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('arm' + k, thorn, s * 5.8, 19, 0, 1, 2, 1, deco={'top': spike})
        r.box('fore' + k, thorn, s * 5.8, 12, 0, 1, 2, 1, deco={'top': spike})
        r.box('arm' + k, petal3, s * 4.5, 22.5, 0, 3, 2, 3)
    # the bow: limbs along the hand's z axis so it stands upright when the arm is raised
    r.box('handL', wood, 4.5, 8.5, 0, 1, 3, 3)
    for sg in (-1, 1):
        r.box('handL', wood, 5.5, 9, sg * 3.5, 1, 2, 3)
        r.box('handL', wood, 6.5, 9, sg * 6, 1, 2, 2)
        r.box('handL', bud, 6.5, 9, sg * 7.5, 1, 2, 1)
    r.box('handL', cord, 3.5, 9.5, 0, 1, 1, 14)
    B = r.base
    B.update({'chest': (-3, 0, 0), 'head': (8, 0, 0), 'veilB': (-4, 0, 0), 'veilB2': (4, 0, 0), 'armL': (-40, 0, 10), 'foreL': (-30, 0, 0), 'armR': (-10, 0, -4),
              'foreR': (-50, 0, 0), 'handR': (-10, 0, 0)})
    r.spring(['skirtF', 'skirtB', 'skirtL', 'skirtR'], 1.7, .35, (1, 0, 1), 28)
    r.spring(['veilB', 'veilB2'], 1.8, .35, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 2.8, .35, (1, 0, 1), 18)

    def idle(t):
        sway = W(t, 1.5, 1, .1)
        return merge(breathe(t, .8, 7), {'body': (0, 0, sway), 'skirtF': (-W(t, 3, 1, .3), 0, 0), 'skirtB': (W(t, 3, 1, .3), 0, 0),
                                         'head': (W(t, 2, 2, .3), W(t, 6, 1, .5), 0)})
    loop(r, 'idle', 3., idle)

    def glide(t):
        return merge({'body': (W(t, 2.5, 2, .1), W(t, 6), W(t, 3)), 'chest': (W(t, -2, 2), W(t, -5), 0), 'head': (W(t, 2, 2, .2), W(t, -3), 0),
                      'skirtF': (-pos(t, 14, 2, .2), 0, 0), 'skirtB': (pos(t, 16, 2, .2), 0, 0),
                      'skirtL': (0, 0, -pos(t, 10, 2, .5)), 'skirtR': (0, 0, pos(t, 10, 2, .5)), 'armR': (W(t, 6, 1, .3), 0, 0), 'armL': (W(t, 3, 1, .3), 0, 0)})
    loop(r, 'walk', 1.3, glide)
    draw = merge({'chest': (4, -34, 0), 'head': (-4, 20, 0), 'armL': (-84, 0, 8), 'foreL': (-6, 0, 0), 'armR': (-60, 0, -52), 'foreR': (-120, 0, 0), 'handR': (-20, 0, 0),
                  'body': (0, 0, 0)})
    loose = merge({'chest': (-4, -26, 0), 'head': (-8, 16, 0), 'armL': (-86, 0, 8), 'foreL': (-4, 0, 0), 'armR': (-40, 0, -40), 'foreR': (-40, 0, 0),
                   'skirtB': (10, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.4, draw), (.54, loose), (.74, loose), (1, {})], .54)
    bow = merge({'chest': (24, 0, 0), 'head': (32, 0, 0), 'veilB': (18, 0, 0)}, sides('arm', (-20, 0, -6)), sides('fore', (-60, 0, 0)))
    rise = merge({'chest': (-14, 0, 0), 'head': (-22, 0, 0), 'armL': (-120, 0, 30), 'foreL': (-10, 0, 0), 'armR': (-150, 0, -40), 'foreR': (-20, 0, 0)})
    once(r, 'awaken', .7, [(0, bow), (.3, shake(bow, 3, 1)), (.6, rise), (.78, shake(rise, -3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Willow Wretch

def willow_wretch():
    r = Rig('fiend_willow_wretch', 1312)
    bark = Mat('bark', '5c4a3c', 'th_bark', grain=1.2)
    barkd = Mat('barkd', '3c2e28', 'th_bark', grain=1.2)
    barkl = Mat('barkl', '7a6450', 'th_bark', moss='5a7a42', grain=1.1)
    skin = Mat('skin', 'a8a090', 'skin', stain='2a2820')
    strand = Mat('strand', '566c3c', 'hair')
    strandd = Mat('strandd', '3a4a2a', 'hair')
    sap = Mat('sap', '8a1830', 'skin')
    moth = Mat('moth', 'c8b0ff', 'glow')
    eye = Mat('eye', 'd0b8ff', 'glow')
    tip = Mat('tip', 'd8ccb0', 'bone', ring=2)
    hollow, deep, tooth = '0c0812', '060308', 'd8ccb0'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3.8, 14, 0))
        r.box('leg' + k, bark, s * 3.8, 7, 0, 5, 7, 5)
        r.bone('shin' + k, (s * 3.8, 7.5, 0), 'leg' + k)
        r.box('shin' + k, barkd, s * 3.8, 1.5, 0, 4, 6, 4)
        r.box('shin' + k, barkl, s * 3.8, 0, -.5, 7, 2, 7)
        for dx in (-2.5, 0, 2.5): r.box('shin' + k, barkd, s * 3.8 + dx, 0, -5, 1, 1, 3)
        r.box('shin' + k, barkd, s * 3.8 + s * 3.8, 0, 3.5, 1, 1, 3)
    r.bone('body', (0, 14, 0))
    r.box('body', barkd, 0, 11, 0, 9, 5, 6)
    r.box('body', sap, 0, 12, -3.2, 3, 2, 1)
    r.bone('chest', (0, 16, 0), 'body')

    def hollowdeco(F):
        cx, cy = F.w / 2 - .5, F.h / 2 - .5
        for i in range(F.w):
            for j in range(F.h):
                dx, dy = (i - cx) / (F.w * .3), (j - cy) / (F.h * .4)
                d = dx * dx + dy * dy
                if d < 1: F.px(i, j, deep if d > .35 else hollow)
                elif d < 1.35: F.px(i, j, (barkd, -1.4))
        for i, j in ((4, 3), (5, 5), (7, 4), (6, 7), (4, 8), (8, 8), (3, 6)): F.px(i, j, moth) if i < F.w and j < F.h else None
        for i, j in ((5, 4), (6, 6), (7, 8)): F.px(i, j, (moth, -1.5)) if i < F.w and j < F.h else None

    def ribs(F):
        for j in range(2, F.h - 1, 3):
            for i in range(F.w): F.px(i, j, (barkd, -1.2))
    r.box('chest', bark, 0, 16, -.5, 12, 12, 8, deco={'front': hollowdeco, 'left': ribs, 'right': ribs})
    for s in (-1, 1):
        r.box('chest', barkl, s * 7.5, 23, -1, 4, 5, 6)
        r.box('chest', barkd, s * 7.5, 27.5, -1, 2, 3, 2)
        r.box('chest', barkd, s * 8.5, 30, -1, 1, 3, 1)
    r.box('chest', barkl, 0, 27, 2.5, 7, 4, 5)
    r.bone('head', (0, 27, -5), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (barkd, -.4))
        F.px(1, 1, (barkd, -1.5)); F.px(4, 1, (barkd, -1.5)); F.px(1, 2, eye); F.px(4, 2, eye); F.px(0, 2, (barkd, -1.5)); F.px(5, 2, (barkd, -1.5))
        F.px(2, 3, (skin, -1.4)); F.px(3, 3, (skin, -1.4))
        for i in range(F.w): F.px(i, F.h - 1, deep)
    r.box('head', skin, 0, 23, -8, 6, 7, 6, deco={'front': face, 'left': lambda F: F.px(1, 2, eye), 'right': lambda F: F.px(F.w - 2, 2, eye)})
    r.box('head', barkl, 0, 30, -7.5, 8, 2, 8)
    for s in (-1, 1):
        r.box('head', barkd, s * 2.5, 32, -7.5, 1, 4, 1)
        r.box('head', barkd, s * 3.5, 35, -7.5, 1, 3, 1)
        r.box('head', barkd, s * 4.5, 37, -7.5, 1, 2, 1)
        r.box('head', barkd, s * 2.5, 34, -8.5, 1, 1, 2)
    r.bone('jaw', (0, 25, -10), 'head')

    def mouth(F):
        F.rect(0, 0, F.w, F.h, deep)
        for i in range(0, F.w, 2): F.px(i, 0, tooth)
    r.box('jaw', skin, 0, 22, -11, 5, 2, 5, deco={'top': mouth, 'front': lambda F: [F.px(i, 0, tooth) for i in range(1, F.w, 2)]})
    # willow fringe over the brow and a long drape down the hunched back
    r.bone('fringe', (0, 30, -11.2), 'head')
    for x, L in ((-3, 10), (-1.5, 5), (1.5, 6), (3, 11)): r.box('fringe', strand, x, 30 - L, -11.2, 1, L, 1)
    r.bone('drapeL', (-4, 28, 4.5), 'chest')
    r.bone('drapeR', (4, 28, 4.5), 'chest')
    for n, xs in (('drapeL', (-6, -4, -2)), ('drapeR', (2, 4, 6))):
        for q, x in enumerate(xs):
            L = (15, 19, 13)[q] if n == 'drapeL' else (13, 20, 16)[q]
            r.box(n, strand if q % 2 == 0 else strandd, x, 28 - L, 4.5 + q % 2, 1, L, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 8.5, 27, -1), 'chest')
        r.box('arm' + k, bark, s * 8.5, 18, -1, 4, 9, 4)
        for y in (21, 24): r.box('arm' + k, strandd, s * 10.8, y, -1, 1, 3, 1)
        r.bone('fore' + k, (s * 8.5, 18.5, -1), 'arm' + k)
        r.box('fore' + k, barkd, s * 8.5, 8, -1, 4, 10, 4)
        r.box('fore' + k, strand, s * 10.8, 9, -1, 1, 8, 1)
        r.box('fore' + k, sap, s * 8.5, 14, -3.2, 2, 3, 1)
        r.bone('hand' + k, (s * 8.5, 8.5, -1), 'fore' + k)
        r.box('hand' + k, barkl, s * 8.5, 4.5, -1, 5, 4, 5)
        for dx in (-1.5, 0, 1.5): r.box('hand' + k, barkd, s * 8.5 + dx, 0, -3, 1, 4, 1)
        r.box('hand' + k, tip, s * 8.5 - 1.5, 0, -3, 1, 1, 1)
    # two moths circling the open chest
    for n, sg in (('mothA', 1), ('mothB', -1)):
        r.bone(n, (0, 21, -1), 'chest')
        r.box(n, moth, sg * 8, 20.5, -7, 3, 1, 2)
        r.box(n, moth, sg * 8, 21.5, -7.2, 1, 1, 1)
    B = r.base
    B.update({'chest': (16, 0, 0), 'head': (14, 0, 0), 'jaw': (12, 0, 0), 'fringe': (-12, 0, 0), 'drapeL': (14, 0, 0), 'drapeR': (14, 0, 0),
              'legL': (-8, 0, 0), 'legR': (-8, 0, 0), 'shinL': (14, 0, 0), 'shinR': (14, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-12, 0, 6)); B['fore' + k] = (-8, 0, 0); B['hand' + k] = (-6, 0, 0)
    r.spring(['fringe', 'drapeL', 'drapeR'], 1.6, .32, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 2.2, .35, (1, 0, 1), 20)
    r.spring(['jaw'], 2.8, .3, (1, 0, 0), 22)

    def orbit(t, sp=1):
        return {'mothA': (0, W(t, 1, 1) * 0 + 360 * t * sp, 0), 'mothB': (0, 360 * t * sp + 180, 0)}

    def idle(t):
        return merge(breathe(t, 1.3, 5), {'jaw': (pos(t, 6, 1, .3), 0, 0), 'head': (W(t, 2, 1), W(t, 8, 1, .4), 0), 'body': (0, 0, W(t, 1.5, 1, .1))},
                     sides('arm', (W(t, 3, 1, .2), 0, 0)), {'mothA': (0, 360 * t, 0), 'mothB': (0, 360 * t + 180, 0)})
    loop(r, 'idle', 3.0, idle)

    def lumber(t):
        p = stride(t, 18, .7, 22, 4)
        p['chest'] = (W(t, 3, 2, .1), W(t, 7), W(t, 4))
        p['body'] = (0, W(t, -6), W(t, 5))
        p['armL'] = (W(t, 14, 1, .5), 0, 0); p['armR'] = (W(t, -14, 1, .5), 0, 0)
        return merge(p, {'mothA': (0, 720 * t, 0), 'mothB': (0, 720 * t + 180, 0)}, {'jaw': (pos(t, 6, 2, .2), 0, 0)})
    loop(r, 'walk', 1.5, lumber)
    rear = merge({'chest': (-6, -16, 0), 'head': (-14, 0, 0), 'jaw': (30, 0, 0)}, sides('arm', (-128, 0, 20)), sides('fore', (-24, 0, 0)), sides('hand', (-14, 0, 0)))
    slam = merge({'chest': (26, 10, 0), 'head': (6, 0, 0), 'jaw': (0, 0, 0)}, sides('arm', (-18, 0, -8)), sides('fore', (-6, 0, 0)), sides('hand', (-10, 0, 0)))
    once(r, 'strike', .6, [(0, {}), (.36, rear), (.56, slam), (.76, slam), (1, {})], .56)
    curl = merge({'chest': (42, 0, 0), 'head': (26, 0, 0), 'fringe': (10, 0, 0)}, sides('arm', (20, 0, -4)), sides('fore', (-30, 0, 0)), sides('leg', (-30, 0, 0)), sides('shin', (50, 0, 0)))
    wail = merge({'chest': (6, 0, 0), 'head': (-30, 0, 0), 'jaw': (44, 0, 0)}, sides('arm', (-100, 0, 40)), sides('fore', (-14, 0, 0)))
    once(r, 'awaken', .8, [(0, curl), (.26, shake(curl, 4, 1)), (.6, wail), (.8, shake(wail, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 4. Tear Moth

def tear_moth():
    r = Rig('fiend_tear_moth', 1313)
    fur = Mat('fur', 'bcb0cc', 'fur', grain=.9)
    furd = Mat('furd', '8a7ca0', 'fur', grain=.9)
    wing = Mat('wing', '7a3458', 'membrane', grain=.9)
    wingd = Mat('wingd', '4e2040', 'membrane', grain=.9)
    rim = Mat('rim', 'd8a0b8', 'plain')
    leg = Mat('leg', '3a2a44', 'bone', ring=2)
    crim = Mat('crim', 'b0143c', 'skin')
    spot = Mat('spot', 'bfe6ff', 'glow')
    spotd = Mat('spotd', '8a9cff', 'glow')
    eye = Mat('eye', 'e0d0ff', 'glow')
    sock = '14081c'

    def tear(F):
        """A tear-drop eyespot: ringed, a bright drop inside and a dark pupil."""
        cx = F.w // 2 - (1 if F.w % 2 == 0 else 0)
        top = max(1, F.h // 2 - 3)
        shape = [(0, 0), (-1, 1), (0, 1), (1, 1), (-1, 2), (1, 2), (-2, 3), (-1, 3), (0, 3), (1, 3), (2, 3), (-1, 4), (0, 4), (1, 4)]
        for dx, dy in shape:
            x, y = cx + dx, top + dy
            F.px(x, y, spotd if (abs(dx) == 2 or dy in (0, 4) or (abs(dx) == 1 and dy in (1, 2))) else spot)
        F.px(cx, top + 3, sock); F.px(cx, top + 2, (spotd, -1))

    def fore(F):
        for i in range(F.w): F.px(i, 0, (rim, -.4))
        if F.w >= 6: tear(F)

    r.bone('hover', (0, 9, 40))
    r.bone('body', (0, 9, 0), 'hover')
    r.box('body', fur, 0, 5.5, 0, 4, 6, 4, deco={'front': lambda F: [F.px(i, j, (furd, -.8)) for i in (0, F.w - 1) for j in range(1, F.h - 1, 2)]})
    r.box('body', furd, 0, 10, 0, 5, 2, 5)
    r.bone('abd', (0, 6.5, 2), 'body')
    r.box('abd', fur, 0, 1, 3.5, 3, 6, 3, deco={'left': lambda F: [F.px(i, j, (furd, -1.4)) for i in range(F.w) for j in (1, 3)], 'right': lambda F: [F.px(i, j, (furd, -1.4)) for i in range(F.w) for j in (1, 3)]})
    r.box('abd', crim, 0, .5, 3.5, 1, 1, 1)
    r.bone('head', (0, 11.5, -1.5), 'body')

    def face(F):
        F.px(0, 1, eye); F.px(0, 2, (eye, -1)); F.px(F.w - 1, 1, eye); F.px(F.w - 1, 2, (eye, -1))
        F.px(1, 1, sock); F.px(2, 1, sock); F.px(1, 2, (fur, -.6)); F.px(2, 2, (fur, -.6)); F.px(1, 3, (fur, -1)); F.px(2, 3, (fur, -1))
    r.box('head', fur, 0, 10.5, -3.5, 4, 4, 3, deco={'front': face})
    r.box('head', crim, 0, 10.2, -6, 1, 1, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ant' + k, (s * 1.2, 14.5, -3), 'head')
        r.box('ant' + k, leg, s * 1.2, 14.5, -3, 1, 3, 1)
        r.box('ant' + k, furd, s * 2, 16.5, -3, 2, 1, 1)
        for i in range(3):
            r.bone('leg%d%s' % (i, k), (s * 1.4, 6.5, -1.5 + i * 1.8), 'body')
            r.box('leg%d%s' % (i, k), leg, s * 1.9, 2.5, -1.5 + i * 1.8, 1, 4, 1)
        a, b = 'wing' + k, 'wing' + k + '2'
        r.bone(a, (s * 2, 12, 0), 'body')
        r.box(a, wing, s * 5.5, 3, 0, 7, 9, 1, deco={'front': fore, 'back': fore})
        r.box(a, wingd, s * 2.5, 11.5, 0, 1, 1, 1)
        r.bone(b, (s * 9, 12, 0), a)
        r.box(b, wing, s * 11.5, 5, 0, 5, 7, 1, deco={'front': lambda F: (tear(F) if F.w >= 5 else None, [F.px(i, 0, (rim, -.4)) for i in range(F.w)]),
                                                       'back': lambda F: [F.px(i, 0, (rim, -.4)) for i in range(F.w)]})
        h, h2 = 'hind' + k, 'hind' + k + '2'
        r.bone(h, (s * 2, 8, 2), 'body')
        r.box(h, wingd, s * 4.5, 2, 2.6, 5, 6, 1, deco={'front': lambda F: [F.px(i, 0, (rim, -.8)) for i in range(F.w)]})
        r.bone(h2, (s * 4.5, 2.5, 2.6), h)
        r.box(h2, wingd, s * 5, -.5, 2.6, 2, 4, 1)
    B = r.base
    B.update({'head': (-6, 0, 0), 'body': (14, 0, 0), 'abd': (8, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, 14, 22)); B['wing' + k + '2'] = mirror(s, (0, 8, 10)); B['hind' + k] = mirror(s, (0, -10, 16))
        B['ant' + k] = mirror(s, (-14, 0, 22))
        for i in range(3): B['leg%d%s' % (i, k)] = (-18 + 8 * i, 0, mirror(s, (0, 0, 10))[2])
    r.spring(['wingL2', 'wingR2', 'hindL2', 'hindR2'], 3.5, .3, (0, 1, 1), 24)
    r.spring(['abd', 'antL', 'antR'] + ['leg%d%s' % (i, k) for i in range(3) for k in 'LR'], 3, .3, (1, 0, 1), 30)

    def flap(t, amp=1.):
        u = t % 1
        f = math.cos(math.pi * u / .45) if u < .45 else -math.cos(math.pi * (u - .45) / .55)
        p = {'hover': (-3 * f * amp, 0, 0), 'body': (2 * f * amp, 0, 0), 'abd': (-6 * f * amp, 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -6 * f * amp, 42 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 0, 16 * f * amp))
            p['hind' + k] = mirror(s, (0, 0, 30 * f * amp))
        return p
    loop(r, 'idle', .7, lambda t: merge(flap(t), {'head': (W(t, 3), W(t, 10, 1, .2), 0)}, sides('ant', (W(t, 6, 1, .3), 0, W(t, 6, 2, .2)))))
    loop(r, 'walk', .5, lambda t: merge(flap(t, 1.25), {'body': (20, 0, 0), 'head': (-14, 0, 0)}))
    rise = merge(flap(0, 1.3), {'body': (-26, 0, 0), 'head': (20, 0, 0), 'abd': (14, 0, 0)})
    dive = merge(flap(.45, 1.2), {'body': (48, 0, 0), 'head': (-34, 0, 0), 'abd': (-10, 0, 0)}, {'hover': (-12, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.32, rise), (.52, dive), (.72, dive), (1, {})], .52)
    folded = merge({'body': (-6, 0, 0)}, sides('wing', (0, -70, -50)), {'wingL2': (0, -40, -20), 'wingR2': (0, 40, 20)}, sides('hind', (0, 0, -30)))
    spread = merge(flap(.1, 1.4), {'body': (-10, 0, 0)})
    once(r, 'awaken', .7, [(0, folded), (.3, shake(folded, 4, 2)), (.58, spread), (.78, flap(.5, 1.2)), (1, {})])
    return r


# ---------------------------------------------------------------- 5. Drowned Sailor

def drowned_sailor():
    r = Rig('fiend_drowned_sailor', 1314)
    bloat = Mat('bloat', '7e8c78', 'th_barnacle', crust='d8c8b0', coral='b0202c', stain='2a3a30')
    bloatd = Mat('bloatd', '5e6c5c', 'th_barnacle', crust='cdbfa6', coral='8a1624')
    coat = Mat('coat', '6a5a34', 'leather', stain='2a2010')
    coatd = Mat('coatd', '4a3e26', 'tatter', rag=3, stain='1a1408')
    boot = Mat('boot', '241a1a', 'leather', grain=.6)
    gold = Mat('gold', 'b89038', 'gold')
    hat = Mat('hat', '1c1a2c', 'cloth', grain=.45)
    weed = Mat('weed', '4a2030', 'hair')
    weedg = Mat('weedg', '3a5036', 'hair')
    iron = Mat('iron', '6a3a2a', 'metal', stain='2a1208')
    chain = Mat('chain', '5a4a46', 'chain')
    coral = Mat('coral', 'c02a3a', 'ring', belly='e0506a')
    lamp = Mat('lamp', 'ff4a3a', 'glow')
    eye = Mat('eye', 'ffb0a0', 'glow')
    sock, mouth, tooth = '0c1410', '1a0a0e', 'd8cdb0'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.6, 12, 0))
        r.box('leg' + k, bloatd, s * 2.6, 6, 0, 4, 6, 4)
        r.bone('shin' + k, (s * 2.6, 6.5, 0), 'leg' + k)
        r.box('shin' + k, boot, s * 2.6, 0, 0, 4, 7, 4, deco={'front': lambda F: [F.px(i, 0, (bloat, 1.2)) for i in range(F.w)]})
        r.box('shin' + k, boot, s * 2.6, 0, -1.5, 4, 2, 7)
        r.box('shin' + k, coral, s * 3.8, 2, 1, 1, 3, 1)
    r.bone('body', (0, 12, 0))
    r.box('body', bloat, 0, 9.5, 0, 9, 4, 6)
    r.box('body', boot, 0, 12, 0, 10, 1, 7, deco={'front': lambda F: F.rect(F.w // 2 - 1, 0, 2, 1, gold)})
    for n, piv, bx in [('coatF', (0, 14, -3.3), (0, 4, -3.5, 9, 10, 1)), ('coatB', (0, 14, 3.3), (0, 3, 3.5, 9, 11, 1))]:
        r.bone(n, piv, 'body')
        r.box(n, coatd, *bx)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('coat' + k, (s * 4.7, 14, 0), 'body')
        r.box('coat' + k, coatd, s * 5, 5, 0, 1, 9, 5)
    r.bone('lantern', (4.5, 12, -4), 'body')
    r.box('lantern', iron, 4.5, 11, -4, 1, 1, 1)
    r.box('lantern', iron, 4.5, 10, -4, 3, 1, 3)
    r.box('lantern', lamp, 4.5, 6.5, -4, 3, 3.5 if False else 4, 3)
    r.box('lantern', iron, 4.5, 6, -4, 3, 1, 3)
    r.bone('chest', (0, 14, 0), 'body')

    def buttons(F):
        c = F.w // 2
        for j in range(1, F.h - 1, 2): F.px(c, j, gold)
        for i, j in ((1, 3), (F.w - 2, 6), (2, 7)): F.px(i, j, (bloat, .6))
        F.rect(0, 0, F.w, 1, (coatd, -.4))
    r.box('chest', coat, 0, 14, 0, 9, 9, 5, deco={'front': buttons})
    r.box('chest', coatd, 0, 21.5, 0, 11, 2, 6)
    for s in (-1, 1):
        r.box('chest', gold, s * 5.5, 22.5, 0, 3, 2, 4)
        r.box('chest', coral, s * 5.5, 24.5, 1, 2, 2, 2)
    r.bone('head', (0, 23, 0), 'chest')

    def face(F):
        F.rect(0, 0, F.w, 1, (bloatd, -.5))
        F.px(0, 2, (bloatd, -1.2)); F.px(F.w - 1, 2, (bloatd, -1.2))
        F.px(1, 2, sock); F.px(3, 2, sock); F.px(1, 3, eye); F.px(3, 3, eye); F.px(2, 3, (bloat, -1))
        F.rect(1, 5, 3, 1, mouth); F.px(1, 5, tooth); F.px(3, 5, tooth)
    r.box('head', bloat, 0, 23, 0, 5, 6, 5, deco={'front': face})
    r.box('head', coral, -2.7, 24, .5, 1, 2, 1)
    r.box('head', hat, 0, 29, 0, 6, 3, 6, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, gold)})
    r.box('head', hat, 0, 28.5, 0, 10, 1, 9)
    r.box('head', gold, 0, 29.5, -3.3, 3, 2, 1, deco={'front': lambda F: (F.px(1, 0, (hat, -1)), F.px(1, 1, (hat, -1)))})
    r.bone('weed', (0, 28, 2.5), 'head')
    for x, L in ((-3, 8), (-1.5, 11), (0, 9), (1.5, 12), (3, 7)): r.box('weed', weed if int(x * 2) % 2 == 0 else weedg, x, 28 - L, 3, 1, L, 1)
    r.bone('beard', (0, 24, -2.8), 'head')
    for x, L in ((-1.5, 4), (0, 6), (1.5, 4)): r.box('beard', weedg, x, 24 - L, -3, 1, L, 1)
    arms(r, 5.5, 22, coat, bloatd, bloat, 3, 6, 6, claws=(boot, 2))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('arm' + k, coral, s * 6.8, 19, 1.3, 1, 3, 1)
    # the anchor on a chain, swung from the right hand
    prev = 'handR'
    for q in range(2):
        n = 'chain%d' % (q + 1)
        top = 8 - q * 3
        r.bone(n, (-5.5, top + .5, 0), prev)
        r.box(n, chain, -5.5, top - 3, 0, 1, 3, 1)
        prev = n
    r.bone('anchor', (-5.5, 2, 0), prev)
    r.box('anchor', iron, -5.5, -6, 0, 2, 8, 2)
    r.box('anchor', iron, -5.5, -.5, 0, 6, 1, 1)
    r.box('anchor', iron, -5.5, -7, 0, 6, 1, 2)
    for sg in (-1, 1):
        r.box('anchor', iron, sg * 3 - 5.5, -6, 0, 1, 2, 2)
    r.box('anchor', coral, -5.5, -3.5, 1.4, 1, 3, 1)
    r.box('anchor', lamp, -5.5, -4.5, -1.2, 1, 1, 1)
    B = r.base
    B.update({'chest': (8, 0, 0), 'head': (10, 0, 0), 'body': (-3, 0, 0), 'weed': (6, 0, 0), 'beard': (-8, 0, 0), 'coatF': (-4, 0, 0), 'coatB': (6, 0, 0),
              'armR': (-40, 0, -24), 'foreR': (-72, 0, 0), 'handR': (-10, 0, 0), 'chain1': (122, 0, 22), 'armL': (-12, 0, 8), 'foreL': (-14, 0, 0), 'legL': (-4, 0, 0), 'shinL': (6, 0, 0),
              'legR': (-4, 0, 0), 'shinR': (6, 0, 0)})
    r.spring(['coatF', 'coatB', 'coatL', 'coatR', 'weed', 'beard'], 1.8, .35, (1, 0, 1), 35)
    r.spring(['chain1', 'chain2', 'anchor'], 1.7, .22, (1, 0, 1), 50)
    r.spring(['lantern', 'handL'], 2.2, .3, (1, 0, 1), 28)

    def idle(t):
        return merge(breathe(t, 1.3, 6), {'head': (W(t, 2), W(t, 8, 1, .3), W(t, 3, 1, .2)), 'body': (0, 0, W(t, 1.4, 1, .1))},
                     {'armR': (W(t, 5, 1, .2), 0, W(t, 3, 1, .4)), 'weed': (W(t, 3, 1, .5), 0, W(t, 4, 1, .1))})
    loop(r, 'idle', 3.0, idle)

    def wade(t):
        p = stride(t, 18, .6, 24, 5)
        p['chest'] = (W(t, 3, 2, .1), W(t, 8), W(t, 4))
        p['armR'] = (W(t, -10, 1, .5) - 0, 0, 0)
        p['body'] = (0, W(t, -5), W(t, 4))
        return p
    loop(r, 'walk', 1.2, wade)
    wind = merge({'chest': (-8, -48, 0), 'head': (-6, 30, 0), 'armR': (-172, 0, -10), 'foreR': (-30, 0, 0), 'armL': (-36, 0, 28), 'legL': (-16, 0, 0)},
                 {'chain1': (180, 0, 0), 'chain2': (-20, 0, 0)})
    whip = merge({'chest': (20, 40, 0), 'head': (-8, -26, 0), 'armR': (-62, 0, -4), 'foreR': (-10, 0, 0), 'armL': (14, 0, 22), 'legL': (-28, 0, 0), 'legR': (12, 0, 0), 'chain1': (-110, 0, -20)})
    once(r, 'strike', .6, [(0, {}), (.4, wind), (.56, whip), (.78, whip), (1, {})], .56)
    slump = merge({'chest': (34, 0, 0), 'head': (36, 0, 0), 'weed': (22, 0, 0)}, sides('arm', (12, 0, 0)), sides('fore', (-10, 0, 0)))
    rise = merge({'chest': (-14, 0, 0), 'head': (-30, 0, 0), 'armR': (-100, 0, -40), 'foreR': (-20, 0, 0), 'armL': (-80, 0, 40)})
    once(r, 'awaken', .8, [(0, slump), (.28, shake(slump, 4, 1)), (.6, rise), (.8, shake(rise, -3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 6. Gore Manta

def gore_manta():
    r = Rig('fiend_gore_manta', 1315)
    back = Mat('back', '4e0e20', 'hide', grain=1.0)
    backd = Mat('backd', '320814', 'hide', grain=1.0)
    belly = Mat('belly', 'c47a84', 'skin', grain=.8)
    thorn = Mat('thorn', '2e1a1c', 'bone', ring=2)
    tip = Mat('tip', 'e8d8c0', 'bone', ring=2)
    gill = Mat('gill', 'ff2a4a', 'glow')
    eye = Mat('eye', 'ff4a5a', 'glow')
    tooth, gum, deep = 'f0ead8', '5a0c1c', '1a0206'

    def underside(m, grad=True):
        def d(F):
            for i in range(F.w):
                for j in range(F.h): F.px(i, j, (belly, -.2 - .9 * (1 - j / max(1, F.h - 1)) * 0 - .6 * (i / max(1, F.w - 1))))
        return d

    def gills(F):
        for c in (1, F.w - 2):
            for j in range(2, F.h - 2, 2):
                F.px(c, j, gill)
                if c < F.w // 2: F.px(c + 1, j, (gill, -1.5))
                else: F.px(c - 1, j, (gill, -1.5))
        for i in range(F.w): F.px(i, 0, (belly, .5))

    def blotch(F):
        for i in range(F.w):
            for j in range(F.h):
                if hsh(i // 2, j // 2, 7) % 5 == 0: F.px(i, j, (backd, -.8), keep=True)

    r.bone('hover', (0, 10, 40))
    r.bone('body', (0, 10, 0), 'hover')

    def maw(F):
        F.rect(0, 0, F.w, F.h, back)
        F.rect(1, 2, F.w - 2, F.h - 3, deep)
        for i in range(1, F.w - 1): F.px(i, 2, tooth if i % 2 else gum)
        for i in range(2, F.w - 2): F.px(i, F.h - 1, tooth if i % 2 == 0 else gum)
        F.px(F.w // 2, 3, (gill, -2)); F.px(F.w // 2 - 1, 3, (gill, -2.5))
    r.box('body', back, 0, 7, 0, 10, 5, 14, deco={'front': maw, 'bottom': gills, 'top': blotch})
    r.box('body', backd, 0, 12, 0, 6, 1, 10)
    for z in (-2, 1, 4): r.box('body', thorn, 0, 13, z, 1, 2, 1, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, (tip, 0))})
    r.bone('head', (0, 9, -6), 'body')
    for s in (-1, 1): r.box('head', eye, s * 4.5, 10, -7.5, 1, 1, 1)
    r.bone('jaw', (0, 8, -7), 'head')

    def jawtop(F):
        F.rect(0, 0, F.w, F.h, gum)
        for i in range(0, F.w, 2): F.px(i, 0, tooth)
    r.box('jaw', belly, 0, 5.5, -10, 6, 2, 4, deco={'top': jawtop, 'front': lambda F: [F.px(i, 0, tooth) for i in range(1, F.w, 2)]})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('horn' + k, (s * 3.5, 9, -7), 'head')
        r.box('horn' + k, back, s * 3.5, 8.5, -10, 2, 1, 4)
        r.box('horn' + k, thorn, s * 3.5, 8.5, -12.5, 1, 1, 3)
        a, b, c = 'wing' + k, 'wing' + k + '2', 'wing' + k + '3'
        r.bone(a, (s * 5, 10, 0), 'body')
        r.box(a, back, s * 9, 9, 1, 8, 2, 14, deco={'bottom': underside(belly), 'top': blotch})
        r.bone(b, (s * 13, 10, 0), a)
        r.box(b, backd, s * 16, 9.4, 1.5, 6, 1, 10, deco={'bottom': underside(belly), 'top': blotch})
        r.bone(c, (s * 19, 10, 0), b)
        r.box(c, back, s * 21.5, 9.6, 1.5, 5, 1, 6, deco={'bottom': underside(belly)})
        r.box(c, thorn, s * 24.5, 9.6, 1.5, 1, 1, 2)
        r.box(a, gill, s * 9, 11, 7.2, 3, 1, 1) if False else None
    prev = 'body'
    segs = [('tail', (0, 9.5, 7), 2, 2, 5), ('tail2', (0, 9.5, 12), 2, 1, 5), ('tail3', (0, 9.5, 17), 1, 1, 5), ('tail4', (0, 9.5, 22), 1, 1, 5)]
    for k, (n, piv, w, h, d) in enumerate(segs):
        r.bone(n, piv, prev)
        r.box(n, backd if k else back, 0, piv[1] - h / 2 - .3, piv[2] + d / 2, w, h, d)
        prev = n
    r.box('tail4', tip, 0, 9, 27, 1, 1, 3)
    r.box('tail4', thorn, 0, 9.8, 26, 1, 1, 2)
    r.box('tail4', gill, 0, 8.4, 25.5, 1, 1, 1)
    B = r.base
    B.update({'body': (6, 0, 0), 'tail': (-6, 0, 0), 'jaw': (6, 0, 0), 'head': (-4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, 0, -8)); B['wing' + k + '2'] = mirror(s, (0, 0, -6)); B['wing' + k + '3'] = mirror(s, (0, 0, -4)); B['horn' + k] = mirror(s, (0, 14, 0))
    r.spring(['wingL2', 'wingR2', 'wingL3', 'wingR3'], 2.4, .3, (0, 1, 1), 22)
    r.spring(['tail', 'tail2', 'tail3', 'tail4'], 2, .28, (1, 1, 0), 40)
    r.spring(['jaw', 'hornL', 'hornR'], 3.2, .3, (1, 0, 1), 22)
    tail = ['tail', 'tail2', 'tail3', 'tail4']

    def undulate(t, amp=1., lag=.09):
        p = {'hover': (-3 * amp * wave(t, 1, .25), 0, 0), 'body': (1.5 * amp * wave(t, 1, .2), 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, 0, 20 * amp * wave(t, 1, 0)))
            p['wing' + k + '2'] = mirror(s, (0, 0, 16 * amp * wave(t, 1, -lag)))
            p['wing' + k + '3'] = mirror(s, (0, 0, 14 * amp * wave(t, 1, -2 * lag)))
        return p
    loop(r, 'idle', 1.6, lambda t: merge(undulate(t), chainwave(tail, t, 10, 1, .12), {'jaw': (pos(t, 8, 2, .1), 0, 0)}))
    loop(r, 'walk', 1.0, lambda t: merge(undulate(t, 1.5, .1), chainwave(tail, t, 12, 1, .14), {'body': (14, 0, 0), 'jaw': (pos(t, 10, 2, .1), 0, 0)}))
    rear = merge(undulate(.5, 1.6), {'body': (-22, 0, 0), 'jaw': (36, 0, 0), 'tail': (18, 0, 0)})
    dive = merge(undulate(.1, 1.2), {'body': (48, 0, 0), 'jaw': (-4, 0, 0), 'tail': (-20, 0, 0), 'hover': (-12, 0, 0)}, sides('wing', (0, 0, -40)))
    once(r, 'strike', .5, [(0, {}), (.32, rear), (.52, dive), (.72, merge(dive, {'jaw': (10, 0, 0)})), (1, {})], .52)
    fold = merge(sides('wing', (0, 0, -70)), sides('wing2', (0, 0, 0)) if False else {}, {'wingL2': (0, 0, -50), 'wingR2': (0, 0, 50), 'wingL3': (0, 0, -30), 'wingR3': (0, 0, 30),
                                                                                  'body': (20, 0, 0), 'jaw': (0, 0, 0)}, chainwave(tail, .0, 0))
    spread = merge(undulate(.25, 1.7), {'body': (-12, 0, 0), 'jaw': (40, 0, 0), 'tail': (20, 0, 0)})
    once(r, 'awaken', .7, [(0, fold), (.3, shake(fold, 4, 2)), (.58, spread), (.78, undulate(.75, 1.2)), (1, {})])
    return r


RIGS = [briar_hound, rose_widow, willow_wretch, tear_moth, drowned_sailor, gore_manta]
NAMES = ['Briar Hound', 'Rose Widow', 'Willow Wretch', 'Tear Moth', 'Drowned Sailor', 'Gore Manta']

if __name__ == '__main__':
    main(sys.modules[__name__])
