"""Second roster, group 'spires': ivory_wastes, mirror_lakes, ember_fen and obsidian_spires creatures.

    python tools/fiends2_spires.py [id ...]        build and export (see tools/fiends2_common.py for review flags)

Ossuary Brute and Bone Chorister (Pale Dynasty bone), Shard Dancer and Glass Heron (mirror glass),
Ember Toad and Fen Wisp (Cinder Pact embers), Obsidian Sentinel and Spire Harpy (obsidian).
"""
from fiends2_common import *
from fiends2_common import main, add_pattern, build


def skull(F, eye, sock='140e0c', tooth='ece4cc', dark='2a1812'):
    """Front of a small skull box: brow, glowing sockets, nose, teeth."""
    w = F.w
    F.rect(0, 0, w, 1, .7)
    F.rect(0, 1, w, 1, -.5)
    F.px(0, 1, sock); F.px(w - 1, 1, sock)
    F.px(1, 1, sock); F.px(w - 2, 1, sock)
    F.px(1, 2, eye); F.px(w - 2, 2, eye)
    F.px(0, 2, -1.2); F.px(w - 1, 2, -1.2)
    F.px(w // 2, 2, sock)
    if F.h > 3:
        for i in range(w): F.px(i, 3, tooth if i % 2 == 0 else dark)


# ================================================================ Ossuary Brute

def ossuary_brute():
    r = Rig('fiend_ossuary_brute', 1330)
    bone = Mat('bone', 'e2d8bc', 'bone', ring=4, stain='7a5a34')
    boned = Mat('boned', 'b8aa88', 'bone', ring=3, stain='5a3e24')
    bonel = Mat('bonel', 'f0e8d2', 'bone', ring=3)
    rust = Mat('rust', '8a5230', 'metal', dirt='3a2010')
    eye = Mat('eye', 'ffb030', 'glow')
    ember = Mat('ember', 'ff8a2a', 'glow')
    sock, tooth, gum, gap = '140e0c', 'efe6cc', '3a1a14', '22140e'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 4.5, 17, 0))
        r.box('leg' + k, bone, s * 4.5, 10, 0, 4, 7, 4)
        r.box('leg' + k, rust, s * 4.5, 13, 0, 5, 1, 5)
        r.bone('shin' + k, (s * 4.5, 10, 0), 'leg' + k)
        r.box('shin' + k, boned, s * 4.5, 2, 0, 3, 8, 3)
        r.box('shin' + k, bonel, s * 4.5, 8.5, -2, 4, 3, 2, deco={'front': lambda F: (F.px(1, 1, sock), F.px(F.w - 2, 1, sock), F.px(F.w // 2, 2, sock))})
        r.box('shin' + k, bone, s * 4.5, 0, -1, 5, 2, 6)
        for dx in (-1.5, 0, 1.5): r.box('shin' + k, boned, s * 4.5 + dx, 0, -4.5, 1, 1, 2)
    r.bone('body', (0, 17, 0))
    r.box('body', boned, 0, 16, 0, 10, 5, 6)
    r.box('body', rust, 0, 17, -3.2, 6, 2, 1)
    for q in range(2): r.box('body', bonel, 0, 18 + q * 2, 3.5, 2, 2, 2)
    r.bone('chest', (0, 21, 0), 'body')

    def ribs(F):
        c = F.w // 2
        for j in range(F.h):
            for i in range(F.w):
                if j in (0, F.h - 1): continue
                if j % 3 == 1: F.px(i, j, (bone, -.5 * (i in (0, F.w - 1))))
                else: F.px(i, j, gap)
        for j in range(F.h): F.px(c, j, (bonel, .4)); F.px(c - 1, j, (bone, -.4)) if j % 3 != 1 else None
        for j in (2, 5, 8):
            if j < F.h - 1: F.px(c - 3, j, lit('ff9a2a')); F.px(c + 2, j, (lit('ff9a2a')))
        F.rect(0, 0, F.w, 1, .8)

    def ribs_side(F):
        for j in range(1, F.h - 1):
            for i in range(F.w): F.px(i, j, (bone, -.4) if j % 3 == 1 else gap)
        F.rect(0, 0, F.w, 1, .7)
    r.box('chest', bone, 0, 21, 0, 12, 11, 7, deco={'front': ribs, 'left': ribs_side, 'right': ribs_side})
    r.box('chest', boned, 0, 31, 0, 14, 2, 8)
    for q in range(7): r.box('chest', bonel if q % 2 else bone, 0, 21 + q * 1.5, 4.5, 2, 2, 2)
    r.box('chest', bonel, 0, 30.5, 5.5, 1, 2, 1)
    for q in range(0, 7, 2): r.box('chest', rust, 0, 22 + q * 1.5, 6.5, 1, 1, 1)
    # skull pauldron on the right, pelvis blade on the left
    r.box('chest', bone, -8.5, 29, 0, 6, 5, 6, deco={'front': lambda F: skull(F, eye, sock)})
    r.box('chest', rust, -8.5, 28, 0, 7, 1, 7)
    for dx in (-1.5, 1.5): r.box('chest', boned, -8.5 + dx, 34, 0, 1, 2, 1)
    r.box('chest', boned, 8.5, 29, 0, 5, 4, 7)
    r.box('chest', bonel, 8.5, 33, 0, 3, 2, 5)
    r.box('chest', rust, 8.5, 28, 0, 6, 1, 8)
    r.box('chest', boned, 9, 35, 0, 1, 2, 1)
    r.bone('head', (0, 32, -3), 'chest')
    r.box('head', bone, 0, 32, -4.5, 5, 5, 5, deco={'front': lambda F: skull(F, eye, sock)})
    r.box('head', bonel, 0, 36.5, -4.5, 6, 1, 3)
    for s in (-1, 1): r.box('head', rust, s * 2.2, 37, -3, 1, 2, 1)
    r.bone('jaw', (0, 33.5, -5.5), 'head')

    def jawtop(F):
        F.rect(0, 0, F.w, F.h, gum)
        for i in range(0, F.w, 2): F.px(i, 0, tooth); F.px(i, F.h - 1, tooth)
    r.box('jaw', boned, 0, 31, -6, 7, 2, 5, deco={'top': jawtop, 'front': lambda F: [F.px(i, 0, tooth) for i in range(0, F.w, 2)]})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 8.5, 30, 0), 'chest')
        r.box('arm' + k, bone, s * 8.5, 21, 0, 4, 9, 4)
        r.box('arm' + k, bonel, s * 8.5, 29, 0, 6, 2, 6)
        r.box('arm' + k, rust, s * 8.5, 24, 0, 5, 1, 5)
        r.bone('fore' + k, (s * 8.5, 21, 0), 'arm' + k)
        r.box('fore' + k, boned, s * 8.5, 12, 0, 5, 9, 5)
        r.box('fore' + k, rust, s * 8.5, 16, 0, 6, 1, 6)
        r.box('fore' + k, bonel, s * 8.5, 20, 0, 6, 1, 6)
        r.bone('hand' + k, (s * 8.5, 12.5, 0), 'fore' + k)
        r.box('hand' + k, bone, s * 8.5, 7, -.5, 6, 5, 6, deco={'front': lambda F: skull(F, eye, sock), 'bottom': lambda F: F.rect(0, 0, F.w, F.h, -1)})
        for dx in (-2, -.5, 1, 2.5): r.box('hand' + k, rust, s * 8.5 + dx * .9, 11.5, -4, 1, 1, 1)
    B = r.base
    B.update({'chest': (12, 0, 0), 'head': (-10, 0, 0), 'jaw': (6, 0, 0), 'legL': (-4, 0, 0), 'legR': (-4, 0, 0), 'shinL': (6, 0, 0), 'shinR': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-6, 0, 10)); B['fore' + k] = (-10, 0, 0); B['hand' + k] = (-8, 0, 0)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 22)
    r.spring(['handL', 'handR'], 2.2, .35, (1, 0, 1), 20)

    def idle(t):
        return merge(breathe(t, 1.4, 7), {'jaw': (pos(t, 9, 2, .1), 0, 0), 'chest': (W(t, 1.2, 1, .1), 0, 0)}, sides('arm', (W(t, 3, 1, .3), 0, W(t, 2, 1, .2))))
    loop(r, 'idle', 2.8, idle)
    loop(r, 'walk', 1.1, lambda t: merge(stride(t, 20, .9, 26, 4), {'chest': (W(t, 2, 2, .1), W(t, 6), W(t, 2, 1, .25)), 'head': (W(t, -2, 2, .3), W(t, -5), 0)},
                                            sides('fore', (pos(t, 16, 1, .3), 0, 0)), {'jaw': (pos(t, 8, 2), 0, 0)}))
    windup = merge(sides('arm', (-170, 0, 18)), sides('fore', (-20, 0, 0)), {'chest': (-18, 0, 0), 'head': (-8, 0, 0), 'jaw': (30, 0, 0), 'legL': (-12, 0, 0), 'legR': (10, 0, 0)})
    smash = merge(sides('arm', (-34, 0, 4)), sides('fore', (-26, 0, 0)), {'chest': (26, 0, 0), 'head': (10, 0, 0), 'jaw': (0, 0, 0), 'legL': (-30, 0, 0), 'legR': (14, 0, 0)})
    once(r, 'strike', .6, [(0, {}), (.36, windup), (.56, smash), (.76, smash), (1, {})], .56)
    heap = merge({'chest': (44, 0, 0), 'head': (34, 0, 0), 'jaw': (0, 0, 0)}, sides('arm', (30, 0, -4)), sides('leg', (-60, 0, 0)), sides('shin', (80, 0, 0)), {'body': (-10, 0, 0)})
    roar = merge({'chest': (-14, 0, 0), 'head': (-30, 0, 0), 'jaw': (42, 0, 0)}, sides('arm', (-60, 0, 62)), sides('fore', (-24, 0, 0)))
    once(r, 'awaken', .8, [(0, heap), (.25, shake(heap, 5, 1)), (.58, roar), (.78, shake(roar, 4, 2)), (1, {})])
    return r


# ================================================================ Bone Chorister

def bone_chorister():
    r = Rig('fiend_bone_chorister', 1331)
    robe = Mat('robe', 'dde1f4', 'tatter', rag=3, stain='8a8ab4', dirt='8a8ab0')
    robed = Mat('robed', 'a4aed6', 'tatter', rag=4, stain='5a5a8a', dirt='6a6a98')
    trim = Mat('trim', 'c89a40', 'gold')
    bone = Mat('bone', 'e8dec6', 'bone', ring=3, stain='8a7a58')
    boned = Mat('boned', 'bcb090', 'bone', ring=3)
    brass = Mat('brass', 'b89a52', 'gold')
    song = Mat('song', 'cfe0ff', 'glow')
    songd = Mat('songd', '8fb0ff', 'glow')
    void, sock = '12102a', '0c0a1c'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2, 10, 0))
        r.box('leg' + k, boned, s * 2, 5, 0, 2, 5, 2)
        r.bone('shin' + k, (s * 2, 5, 0), 'leg' + k)
        r.box('shin' + k, boned, s * 2, 0, 0, 1, 5, 1)
        r.box('shin' + k, bone, s * 2, 0, -1, 2, 1, 3)
    r.bone('body', (0, 15, 0))
    r.box('body', robe, 0, 9, 0, 7, 7, 5, deco={'front': lambda F: [F.px(F.w // 2, j, (trim, .2)) for j in range(F.h)]})
    for n, piv, bx in [('skirtF', (0, 11, -2.8), (0, 1, -3, 8, 10, 1)), ('skirtB', (0, 11, 2.8), (0, 0, 3, 8, 11, 1))]:
        r.bone(n, piv, 'body'); r.box(n, robed if n == 'skirtB' else robe, *bx)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('skirt' + k, (s * 3.5, 11, 0), 'body')
        r.box('skirt' + k, robed, s * 4, 2, 0, 1, 9, 5)
    r.bone('chest', (0, 15, 0), 'body')

    def cavity(F):
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, void)
        for j in range(1, F.h - 1, 3): F.px(F.w // 2, j, (songd, -1))
        F.px(1, 2, songd); F.px(F.w - 2, 4, (songd, -1))
    r.box('chest', bone, 0, 15, 0, 7, 8, 4, deco={'front': cavity, 'left': lambda F: [F.rect(0, j, F.w, 1, (boned, -.4)) for j in range(1, F.h, 3)]})
    r.box('chest', trim, 0, 22.5, 0, 9, 1, 5)
    for s in (-1, 1): r.box('chest', robe, s * 4.5, 20, 0, 2, 3, 5)
    heights = [4, 6, 8, 9, 8, 6, 4]
    for q, h in enumerate(heights):
        n = 'pipe%d' % q
        r.bone(n, ((q - 3) * 1.0, 15.5, -2.5), 'chest')

        def pipe(F, q=q):
            F.rect(0, 0, F.w, 1, (songd, 0)); F.px(0, 1, (songd, -1)) if F.h > 2 else None
        r.box(n, brass, (q - 3) * 1.0, 15.5, -2.5, 1, h, 1, deco={'front': pipe})
    r.bone('neck', (0, 23, 0), 'chest')
    r.box('neck', song, 0, 23, 0, 2, 3, 2)
    r.bone('head', (0, 26, 0), 'neck')

    def face(F):
        F.rect(0, 0, F.w, 1, .6)
        F.px(0, 1, sock); F.px(1, 1, sock); F.px(3, 1, sock); F.px(4, 1, sock); F.px(1, 2, songd); F.px(3, 2, songd); F.px(2, 2, sock)
        for i in (0, 4): F.px(i, 2, -1.2)
    r.box('head', bone, 0, 26, 0, 5, 5, 5, deco={'front': face})
    r.bone('jaw', (0, 27.5, -2), 'head')

    def mouth(F):
        F.rect(0, 0, F.w, F.h, '2a1030')
        for i in range(0, F.w, 2): F.px(i, 0, 'ece4cc')
        F.px(F.w // 2, 1, song)
    r.box('jaw', boned, 0, 25.5, -.8, 4, 2, 3, deco={'top': mouth, 'front': lambda F: F.px(1, 0, 'ece4cc')})
    r.box('head', trim, 0, 31, 0, 6, 1, 6)
    r.box('head', bone, 0, 32, 0, 5, 3, 5, deco={'front': lambda F: [F.px(F.w // 2, j, trim) for j in range(F.h)]})
    r.box('head', bone, 0, 35, 0, 4, 3, 4, deco={'front': lambda F: [F.px(F.w // 2, j, trim) for j in range(F.h)]})
    r.box('head', trim, 0, 38, 0, 2, 1, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('inf' + k, (s * 1.5, 32, 2.5), 'head')
        r.box('inf' + k, robe, s * 1.5, 22, 3, 2, 10, 1, deco={'front': lambda F: F.rect(0, F.h - 2, F.w, 1, trim)})
        r.bone('arm' + k, (s * 4.5, 22, 0), 'chest')
        r.box('arm' + k, bone, s * 4.7, 17, 0, 2, 5, 2)
        r.box('arm' + k, robe, s * 5.1, 17, 0, 4, 4, 4)
        r.bone('fore' + k, (s * 4.7, 17.5, 0), 'arm' + k)
        r.box('fore' + k, boned, s * 4.7, 11.5, 0, 2, 6, 2)
        r.box('fore' + k, robed, s * 4.7, 12, 0, 4, 3, 4)
        r.bone('hand' + k, (s * 4.7, 12, 0), 'fore' + k)
        r.box('hand' + k, bone, s * 4.7, 9, 0, 2, 3, 2)
        for dx in (-1, 0, 1): r.box('hand' + k, bone, s * 4.7 + dx, 5, -.2, 1, 4, 1)
    B = r.base
    B.update({'chest': (-4, 0, 0), 'head': (-14, 0, 0), 'jaw': (10, 0, 0), 'infL': (10, 0, 0), 'infR': (10, 0, 0), 'skirtB': (3, 0, 0), 'skirtF': (-3, 0, 0)})
    B.update(sides('skirt', (0, 0, 6)))
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-24, 0, 128)); B['fore' + k] = (-18, 0, 0); B['hand' + k] = (-14, 0, 0)
    r.spring(['infL', 'infR', 'skirtF', 'skirtB', 'skirtL', 'skirtR'], 1.8, .35, (1, 0, 1), 35)
    r.spring(['handL', 'handR'], 2.8, .35, (1, 0, 1), 22)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 25)
    pipes = ['pipe%d' % q for q in range(7)]

    def sing(t):
        v = pos(t, 1, 1, .05) ** .6
        p = {n: (W(t, 3, 3, q * .13), 0, W(t, 2, 2, q * .1)) for q, n in enumerate(pipes)}
        return merge(p, {'jaw': (v * 22, 0, 0), 'head': (W(t, 6, 1, .1) * v - 3, W(t, 6, 1, .4), 0), 'chest': (W(t, 2) - 1, 0, W(t, 1.5, 1, .3))},
                     sides('arm', (W(t, 8, 1, .2), 0, W(t, 9, 1, .1))), sides('fore', (W(t, 6, 1, .35), 0, 0)), sides('hand', (W(t, 10, 2), 0, 0)),
                     {'body': (0, 0, W(t, 1.5, 1, .25))})
    loop(r, 'idle', 3.0, sing)

    def glide(t):
        return merge({'legL': (W(t, -22), 0, 0), 'legR': (W(t, 22), 0, 0), 'shinL': (pos(t, 26, 1, .25), 0, 0), 'shinR': (pos(t, 26, 1, .75), 0, 0),
                      'body': (0, W(t, -4), W(t, 2, 1, .25)), 'chest': (W(t, 2, 2, .1), W(t, 6), 0), 'head': (W(t, -2, 2, .2), W(t, -4), 0)},
                     sides('arm', (W(t, 6, 1, .5), 0, W(t, 5, 2))), {n: (W(t, 3, 2, q * .1), 0, 0) for q, n in enumerate(pipes)})
    loop(r, 'walk', 1.2, glide)
    inhale = merge(sides('arm', (-168, 0, 52)), sides('fore', (-10, 0, 0)), {'chest': (-18, 0, 0), 'head': (-36, 0, 0), 'jaw': (4, 0, 0), 'body': (-4, 0, 0)})
    cry = merge(sides('arm', (-90, 0, -8)), sides('fore', (-50, 0, 0)), sides('hand', (-30, 0, 0)), {'chest': (18, 0, 0), 'head': (8, 0, 0), 'jaw': (44, 0, 0), 'body': (6, 0, 0)},
                {n: (0, 0, (q - 3) * 3) for q, n in enumerate(pipes)})
    once(r, 'strike', .55, [(0, {}), (.36, inhale), (.56, cry), (.76, cry), (1, {})], .56)
    kneel = merge({'chest': (36, 0, 0), 'head': (36, 0, 0), 'jaw': (0, 0, 0)}, sides('arm', (-50, 0, -22)), sides('fore', (-90, 0, 0)), sides('leg', (-44, 0, 0)), sides('shin', (60, 0, 0)))
    anthem = merge({'chest': (-20, 0, 0), 'head': (-46, 0, 0), 'jaw': (38, 0, 0)}, sides('arm', (-176, 0, 60)), sides('fore', (-8, 0, 0)))
    once(r, 'awaken', .8, [(0, kneel), (.28, shake(kneel, 4)), (.6, anthem), (.8, shake(anthem, 4, 2)), (1, {})])
    return r


# ================================================================ Shard Dancer

def shard_dancer():
    r = Rig('fiend_shard_dancer', 1332)
    glass = Mat('glass', 'a4c4ee', 'glass')
    glassl = Mat('glassl', 'd8ecff', 'glass')
    glassd = Mat('glassd', '6c8cc6', 'glass')
    eye = Mat('eye', 'bfe6ff', 'glow')
    core = Mat('core', 'f2fbff', 'glow')
    void = '0e1424'
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 1.8, 13, 0))
        r.box('leg' + k, glass, s * 1.8, 7, 0, 2, 6, 2)
        r.bone('shin' + k, (s * 1.8, 7, 0), 'leg' + k)
        r.box('shin' + k, glassl, s * 1.8, 2, 0, 2, 5, 2)
        r.box('shin' + k, glassd, s * 1.8, 0, -.5, 1, 2, 2)
        r.box('shin' + k, glassl, s * 1.8, 0, -2.5, 1, 1, 2)
    r.bone('body', (0, 13, 0))
    r.box('body', glassd, 0, 11, 0, 4, 3, 3)
    shards = [('F', 0, -2.6, 4, 1, -34, 0), ('B', 0, 2.6, 4, 1, 34, 0), ('L', 2.8, 0, 1, 4, 0, 34), ('R', -2.8, 0, 1, 4, 0, -34),
              ('FL', 2, -2, 2, 2, -22, 22), ('FR', -2, -2, 2, 2, -22, -22), ('BL', 2, 2, 2, 2, 22, 22), ('BR', -2, 2, 2, 2, 22, -22)]
    for q, (n, x, z, w, d, ax, az) in enumerate(shards):
        r.bone('tu' + n, (x, 13, z), 'body')
        r.box('tu' + n, glassl if q % 2 else glass, x, 8, z, w, 5, d)
    r.bone('chest', (0, 14, 0), 'body')

    def plate(F):
        c = F.w // 2
        for j in range(F.h): F.px(c, j, (glassl, 1.2 - .2 * j)) if j < F.h - 1 else None
        F.px(c, 2, core); F.px(c - 1, 3, (core, -1)); F.px(c, 3, core)
    r.box('chest', glass, 0, 14, 0, 5, 8, 4, deco={'front': plate})
    r.box('chest', glassd, 0, 14, 2.3, 5, 7, 1)
    for z, h in ((3.3, 6), (4.1, 4), (4.9, 3)): r.box('chest', glassl, 0, 17 - h / 2 + 4, z, 1, h, 1)
    for s in (-1, 1):
        r.box('chest', glassl, s * 3.4, 21, 0, 3, 2, 4)
        r.box('chest', glass, s * 4, 23, 0, 1, 3, 1)
        r.box('chest', glassd, s * 2.5, 23, 0, 1, 2, 1)
    r.bone('trail', (0, 20, 2.6), 'chest')
    r.box('trail', glass, 0, 13, 3, 3, 7, 1, deco={'front': lambda F: [F.px(i, F.h - 1 - [0, 2, 1][i % 3], None) for i in range(F.w)] if F.h > 3 else None})
    r.bone('trail2', (0, 13, 3), 'trail')
    r.box('trail2', glassl, 0, 6, 3, 2, 7, 1)
    r.bone('trail3', (0, 6, 3), 'trail2')
    r.box('trail3', glassd, 0, 1, 3, 1, 5, 1)
    r.bone('neck', (0, 22, 0), 'chest')
    r.box('neck', glassd, 0, 22, 0, 2, 2, 2)
    r.bone('head', (0, 23.5, 0), 'neck')

    def mask(F):
        F.rect(0, 0, F.w, F.h, (glassl, .4))
        F.rect(0, 2, F.w, 1, void)
        F.px(0, 2, eye); F.px(1, 2, (eye, 1)); F.px(2, 2, (eye, 1)); F.px(3, 2, eye)
        F.px(F.w // 2, 3, (glassd, -1)); F.px(F.w // 2, 4, (glassd, -1.6))
        F.px(0, 0, 2); F.px(F.w - 1, F.h - 1, -1.4)
    r.box('head', glassl, 0, 23, 0, 5, 5, 5, deco={'front': mask})
    for x, h, z in ((-1.5, 2, 0), (-.5, 4, .5), (.5, 3, 1), (1.5, 2, 0), (0, 2, -1.5)):
        r.box('head', glass if h > 2 else glassd, x, 28, z, 1, h, 1)
    r.bone('veil', (0, 27, 2.2), 'head')
    r.box('veil', glassl, 0, 19, 2.5, 3, 8, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4.5, 21.5, 0), 'chest')
        r.box('arm' + k, glass, s * 4.7, 16.5, 0, 2, 5, 2)
        r.bone('fore' + k, (s * 4.7, 16.8, 0), 'arm' + k)
        r.box('fore' + k, glassl, s * 4.7, 11.8, 0, 2, 5, 2)
        r.bone('hand' + k, (s * 4.7, 12, 0), 'fore' + k)
        for dx, h in ((-1, 3), (0, 4), (1, 3)): r.box('hand' + k, glass if dx else glassl, s * 4.7 + dx, 12 - h, -.3 + abs(dx) * .3, 1, h, 1)
        r.bone('rib' + k, (s * 4.7, 9, 0), 'hand' + k)
        r.box('rib' + k, glassd, s * 4.7, 4, .6, 2, 5, 1)
        r.bone('rib' + k + '2', (s * 4.7, 4, .6), 'rib' + k)
        r.box('rib' + k + '2', glassl, s * 4.7, -1, .6, 2, 5, 1)
        r.bone('rib' + k + '3', (s * 4.7, -1, .6), 'rib' + k + '2')
        r.box('rib' + k + '3', glass, s * 4.7, -4, .6, 1, 3, 1)
    B = r.base
    B.update({'chest': (6, 0, 0), 'head': (-8, 0, 6), 'body': (0, 0, 0), 'legL': (-6, 0, 0), 'legR': (6, 0, 0), 'shinL': (6, 0, 0), 'shinR': (10, 0, 0),
              'trail': (22, 0, 0), 'trail2': (14, 0, 0), 'veil': (16, 0, 0)})
    for q, (n, x, z, w, d, ax, az) in enumerate(shards): B['tu' + n] = (ax, 0, az)
    B['armR'] = (-24, 0, -128); B['foreR'] = (-10, 0, -20); B['handR'] = (-14, 0, 0)
    B['ribR'] = (14, 0, 130); B['ribR2'] = (12, 0, 0); B['ribR3'] = (12, 0, 0)
    B['armL'] = (-20, 0, 82); B['foreL'] = (-24, 0, 0); B['handL'] = (-10, 0, 0)
    B['ribL'] = (70, 0, -80); B['ribL2'] = (6, 0, 0); B['ribL3'] = (6, 0, 0)
    tu = ['tu' + q[0] for q in shards]
    r.spring(tu + ['trail', 'trail2', 'trail3', 'veil', 'ribL', 'ribL2', 'ribL3', 'ribR', 'ribR2', 'ribR3'], 1.9, .3, (1, 0, 1), 38)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 20)

    def sway(t):
        p = {'body': (W(t, 1.5, 1, .2), W(t, 5), W(t, 3, 1, .25)), 'chest': (W(t, 2), W(t, -4, 1, .1), W(t, 2, 1, .4)), 'head': (W(t, 2, 1, .3), W(t, 9, 1, .5), W(t, 4, 1, .2)),
             'legL': (W(t, 5, 1, .1), 0, 0), 'shinL': (pos(t, 8, 1, .3), 0, 0)}
        p.update({'armR': (W(t, 4, 1, .1), 0, W(t, 6, 1, .2)), 'armL': (W(t, 3, 1, .4), 0, W(t, 8, 1, .3)), 'foreL': (W(t, 5, 1, .5), 0, 0)})
        p.update({n: (W(t, 4, 2, q * .12), 0, W(t, 3, 1, q * .1)) for q, n in enumerate(tu)})
        return p
    loop(r, 'idle', 3.2, sway)

    def bourree(t):
        p = {'legL': (W(t, -26), 0, 0), 'legR': (W(t, 26), 0, 0), 'shinL': (pos(t, 36, 1, .25), 0, 0), 'shinR': (pos(t, 36, 1, .75), 0, 0),
             'body': (0, W(t, -8), W(t, 3, 1, .25)), 'chest': (W(t, 2, 2, .1), W(t, 10), 0), 'head': (W(t, -2, 2, .2), W(t, -8), 0)}
        p.update({n: (W(t, 7, 2, q * .1), 0, 0) for q, n in enumerate(tu)})
        p.update({'armR': (W(t, 6, 1, .5), 0, W(t, 6, 2)), 'armL': (W(t, -6, 1, .5), 0, W(t, 8, 2, .3))})
        return p
    loop(r, 'walk', .9, bourree)
    coil = merge({'body': (0, -60, 0), 'chest': (8, -40, 0), 'head': (-6, 40, 0)}, {'armR': (-80, 0, -100), 'armL': (-80, 0, 100), 'legL': (-50, 0, 0), 'shinL': (30, 0, 0)},
                 {'tu' + q[0]: (q[5] * -1.2, 0, q[6] * 1.5) for q in shards})
    lash = merge({'body': (0, 110, 0), 'chest': (14, 70, 0), 'head': (-6, -50, 0)}, {'armR': (-70, 0, 34), 'foreR': (-20, 0, 0), 'armL': (-50, 0, -30), 'legL': (34, 0, 0), 'legR': (-10, 0, 0)},
                 {'tu' + q[0]: (q[5] * .6, 0, q[6] * 1.8) for q in shards})
    once(r, 'strike', .6, [(0, {}), (.34, coil), (.56, lash), (.76, lash), (1, {})], .56)
    fold = merge({'chest': (30, 0, 0), 'head': (36, 0, 0), 'body': (0, 0, 0)}, {'armR': (-60, 0, -20), 'armL': (-60, 0, 20), 'foreR': (-110, 0, 0), 'foreL': (-110, 0, 0)},
                 sides('leg', (-40, 0, 0)), sides('shin', (60, 0, 0)), {'tu' + q[0]: (-q[5] * .6, 0, -q[6] * .8) for q in shards})
    burst = merge({'chest': (-22, 0, 0), 'head': (-34, 0, 0), 'body': (-6, 0, 0)}, {'armR': (-170, 0, -60), 'armL': (-170, 0, 60)}, {'tu' + q[0]: (q[5] * .8, 0, q[6] * 1.6) for q in shards})
    once(r, 'awaken', .8, [(0, fold), (.28, shake(fold, 5)), (.6, burst), (.78, shake(burst, 4, 2)), (1, {})])
    return r


# ================================================================ Glass Heron

def glass_heron():
    r = Rig('fiend_glass_heron', 1333)
    glass = Mat('glass', 'b4d0f0', 'glass')
    glassl = Mat('glassl', 'e2f0ff', 'glass')
    glassd = Mat('glassd', '7a9ccc', 'glass')
    beak = Mat('beak', '3a4258', 'metal')
    tipm = Mat('tipm', 'dfe8ff', 'bone', ring=2)
    eye = Mat('eye', 'bfe6ff', 'glow')
    b = 8
    r.bone('hover', (0, 14, 52))
    r.bone('body', (0, b + 2.5, 0), 'hover')
    r.box('body', glass, 0, b, 0, 5, 5, 9)
    r.box('body', glassl, 0, b + 1, -4.5, 4, 3, 2)
    r.box('body', glassd, 0, b - 1, 1, 3, 1, 6)
    for n, x, ang in (('tailC', 0, 0), ('tailL', 1.5, 0), ('tailR', -1.5, 0)):
        r.bone(n, (x, b + 3, 4.5), 'body')
        r.box(n, glassl if n == 'tailC' else glass, x, b + 2.5, 7.5, 2, 1, 6)
    for dz, w in ((-1.5, 5), (.5, 6)): r.box('body', glassl, 0, b + 4.8, dz, w, 1, 2)
    r.bone('neck', (0, b + 3, -4), 'body')
    r.box('neck', glass, 0, b + 3, -4, 3, 6, 3)
    r.bone('neck2', (0, b + 9, -4), 'neck')
    r.box('neck2', glassl, 0, b + 9, -4, 2, 6, 2)
    r.bone('neck3', (0, b + 15, -4), 'neck2')
    r.box('neck3', glass, 0, b + 15, -4, 2, 5, 2)
    r.bone('head', (0, b + 19, -4), 'neck3')

    def face(F):
        F.rect(0, 0, F.w, F.h, (glassl, .3))
        F.px(0, 1, '0e1424'); F.px(F.w - 1, 1, '0e1424')
    r.box('head', glassl, 0, b + 19, -4.5, 3, 3, 4, deco={'left': lambda F: (F.px(1, 1, eye), F.px(2, 1, (eye, 1))), 'right': lambda F: (F.px(F.w - 2, 1, eye), F.px(F.w - 3, 1, (eye, 1))),
                                                          'front': lambda F: (F.px(0, 0, 1.4), F.px(F.w - 1, 0, 1.4))})
    r.box('head', beak, 0, b + 20, -10, 2, 1, 7)
    r.bone('mand', (0, b + 20, -7), 'head')
    r.box('mand', glassd, 0, b + 19.2, -9.8, 1, 1, 6)
    r.box('head', tipm, 0, b + 20, -15, 1, 1, 3)
    r.bone('plume', (0, b + 22, -3), 'head')
    r.box('plume', glassl, 0, b + 21, -2.5, 1, 1, 5)
    r.box('plume', glass, 0, b + 19.5, 1.5, 1, 1, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 1.5, b + 1, 2), 'body')
        r.box('leg' + k, glassd, s * 1.5, b - 4, 2, 1, 5, 1)
        r.bone('shin' + k, (s * 1.5, b - 4, 2), 'leg' + k)
        r.box('shin' + k, glass, s * 1.5, b - 11, 2, 1, 7, 1)
        r.box('shin' + k, glassd, s * 1.5, b - 11, 2, 2, 1, 2)
        r.bone('foot' + k, (s * 1.5, b - 11, 2), 'shin' + k)
        for dx in (-1, 0, 1): r.box('foot' + k, glassl, s * 1.5 + dx, b - 12, 0, 1, 1, 3)
        r.box('foot' + k, glassl, s * 1.5, b - 12, 3, 1, 1, 2)
        r.bone('wing' + k, (s * 2.5, b + 4.6, -1), 'body')
        r.box('wing' + k, glass, s * 5.5, b + 4, -1.5, 6, 1, 2)
        r.box('wing' + k, glassl, s * 5.5, b + 4, 2, 6, 1, 5)
        r.bone('wing' + k + '2', (s * 8.5, b + 4.6, -1), 'wing' + k)
        r.box('wing' + k + '2', glass, s * 11.5, b + 4, -1.5, 6, 1, 2)
        for q, (dx, dd) in enumerate(((9.5, 6), (11.5, 7), (13.5, 7))):
            r.box('wing' + k + '2', glassl if q % 2 else glassd if q == 2 else glass, s * dx, b + 3.6, 2.5 + (dd - 5) / 2, 2, 1, dd)
        r.bone('wing' + k + '3', (s * 14.5, b + 4.6, -1), 'wing' + k + '2')
        r.box('wing' + k + '3', glass, s * 16.5, b + 4, -1.5, 5, 1, 2)
        for q, (dx, dd) in enumerate(((15.5, 9), (17.5, 10), (19.5, 8))):
            r.box('wing' + k + '3', glassl if q % 2 == 0 else glass, s * dx, b + 3.6, 3 + (dd - 6) / 2, 2, 1, dd)
    B = r.base
    B.update({'neck': (32, 0, 0), 'neck2': (-56, 0, 0), 'neck3': (36, 0, 0), 'head': (-8, 0, 0), 'mand': (4, 0, 0), 'plume': (10, 0, 0), 'body': (4, 0, 0),
              'tailL': (0, -16, 0), 'tailR': (0, 16, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (62, 0, 0); B['shin' + k] = (8, 0, 0); B['foot' + k] = (-30, 0, 0)
        B['wing' + k] = mirror(s, (0, 14, 22)); B['wing' + k + '2'] = mirror(s, (0, 8, 10)); B['wing' + k + '3'] = mirror(s, (0, 6, -8))
    r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2', 'tailL', 'tailR', 'tailC', 'plume'], 2.8, .3, (0, 1, 1), 24)
    r.spring(['legL', 'legR', 'shinL', 'shinR', 'footL', 'footR'], 2, .3, (1, 0, 0), 22)
    r.spring(['neck3', 'head', 'mand'], 3, .3, (1, 0, 0), 20)

    def beat(t, amp=1.):
        u = t % 1
        f = math.cos(math.pi * u / .4) if u < .4 else -math.cos(math.pi * (u - .4) / .6)
        p = {}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -5 * f * amp, 30 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 0, 16 * math.cos(math.pi * ((u - .08) % 1) / .5) * amp if ((u - .08) % 1) < .5 else -16 * amp))
            p['wing' + k + '3'] = mirror(s, (0, 0, 10 * math.cos(math.pi * ((u - .16) % 1) / .5) * amp if ((u - .16) % 1) < .5 else -10 * amp))
        p['hover'] = (-2.4 * f * amp, 0, 0)
        p['body'] = (1.5 * f * amp, 0, 0)
        return p

    def idle(t):
        return merge(beat(t), {'head': (W(t, 4, 2, .1), W(t, 12, 1, .3), W(t, 3, 1, .5)), 'neck2': (W(t, 3, 1, .2), 0, 0), 'legL': (W(t, 5, 1, .2), 0, 0), 'legR': (W(t, 5, 1, .3), 0, 0),
                              'mand': (pos(t, 8, 1, .6), 0, 0)})
    loop(r, 'idle', 1.5, idle)
    loop(r, 'walk', .9, lambda t: merge(beat(t, 1.25), {'body': (10, 0, 0), 'neck': (-8, 0, 0), 'legL': (14, 0, 0), 'legR': (14, 0, 0), 'head': (W(t, 3, 2), 0, 0)}))
    draw = merge({'neck': (-22, 0, 0), 'neck2': (-20, 0, 0), 'neck3': (-34, 0, 0), 'head': (-16, 0, 0), 'mand': (22, 0, 0), 'body': (-8, 0, 0)}, sides('wing', (0, 0, 50)),
                 {'wingL2': (0, 0, 14), 'wingR2': (0, 0, -14)})
    stab = merge({'neck': (-34, 0, 0), 'neck2': (50, 0, 0), 'neck3': (-30, 0, 0), 'head': (24, 0, 0), 'mand': (-4, 0, 0), 'body': (8, 0, 0)}, sides('wing', (0, 12, -26)))
    once(r, 'strike', .5, [(0, {}), (.34, draw), (.54, stab), (.74, stab), (1, {})], .54)
    tuck = merge({'neck': (50, 0, 0), 'neck2': (-80, 0, 0), 'neck3': (60, 0, 0), 'head': (20, 0, 0), 'body': (14, 0, 0)}, sides('wing', (0, -60, -14)), {'wingL2': (0, -50, 0), 'wingR2': (0, 50, 0)})
    cry = merge({'neck': (14, 0, 0), 'neck2': (-30, 0, 0), 'neck3': (-18, 0, 0), 'head': (-40, 0, 0), 'mand': (38, 0, 0), 'body': (-6, 0, 0)}, sides('wing', (0, 4, 64)),
                {'wingL2': (0, 0, 18), 'wingR2': (0, 0, -18)})
    once(r, 'awaken', .7, [(0, tuck), (.3, shake(tuck, 4)), (.58, cry), (.78, shake(cry, -4, 2)), (1, {})])
    return r


# ================================================================ Ember Toad

def ember_toad():
    r = Rig('fiend_ember_toad', 1334)
    skin = Mat('skin', '6a3226', 'charred', cell=5, hot=.8)
    skind = Mat('skind', '4a2420', 'charred', cell=4, hot=.6)
    belly = Mat('belly', 'a8622e', 'hide')
    wart = Mat('wart', 'ff7a1e', 'glow')
    sac = Mat('sac', 'ff8a2a', 'glow')
    tongue = Mat('tongue', 'd0384a', 'skin')
    eye = Mat('eye', 'ffcc3a', 'glow')
    toe = Mat('toe', '2e1a18', 'bone', ring=2)
    gum, void = '3a0e10', '1a0808'
    Y = 3
    r.bone('body', (0, Y + 6, 2))
    r.box('body', skin, 0, Y + 3, 2, 12, 8, 11)
    r.box('body', belly, 0, Y + 2.5, 1, 9, 1, 8)
    r.box('body', skind, 0, Y + 11, 3, 10, 1, 8)
    for q, (x, z) in enumerate(((-3, 0), (2.5, 1.5), (-1, 4), (3.5, 5.5), (-3.5, 6), (0, 7.5))):
        r.box('body', wart, x, Y + 12 + (q % 2) * .5, z, 1, 1, 1)
    for s in (-1, 1): r.box('body', skind, s * 5.6, Y + 7, 5, 1, 3, 3)
    r.bone('head', (0, Y + 6, -3.5), 'body')

    def mouthline(F):
        for i in range(F.w): F.px(i, F.h - 1, gum)
        F.px(0, F.h - 2, -1); F.px(F.w - 1, F.h - 2, -1)
    r.box('head', skin, 0, Y + 5, -7.5, 10, 6, 8, deco={'front': mouthline, 'top': lambda F: (F.px(2, 2, wart), F.px(F.w - 3, 3, wart), F.px(F.w // 2, 1, (wart, -1)))})
    r.box('head', skind, 0, Y + 11, -5, 4, 1, 4)
    for s in (-1, 1):
        def eyeball(F, s=s):
            F.rect(0, 0, F.w, F.h, eye)
            F.px(F.w // 2, 1, void); F.px(F.w // 2, 2, void)
        r.box('head', eye, s * 3.4, Y + 11, -4.5, 3, 3, 3, deco={'front': eyeball, 'left': lambda F: F.px(1, 1, void), 'right': lambda F: F.px(1, 1, void)})
        r.box('head', skind, s * 3.4, Y + 10.5, -4.5, 4, 1, 4)
        r.box('head', wart, s * 1.2, Y + 10.5, -10.5, 1, 1, 1)
    r.bone('jaw', (0, Y + 6, -3.5), 'head')

    def jawtop(F):
        F.rect(0, 0, F.w, F.h, gum)
        F.rect(1, 1, F.w - 2, F.h - 2, '5a1418')
    r.box('jaw', skind, 0, Y + 3.5, -7, 9, 2, 7, deco={'top': jawtop, 'front': lambda F: [F.px(i, 0, (belly, .4)) for i in range(F.w)]})
    r.bone('sac', (0, Y + 5, -9), 'jaw')

    def sacface(F):
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, (sac, 1.2 - .5 * j - .4 * (i in (0, F.w - 1))))
    r.box('sac', sac, 0, Y + .5, -8.5, 6, 3, 4, deco={'front': sacface, 'bottom': sacface})
    r.bone('tongue', (0, Y + 5.2, -9.5), 'jaw')
    r.box('tongue', tongue, 0, Y + 5, -12, 2, 1, 3)
    r.bone('tongue2', (0, Y + 5, -12), 'tongue')
    r.box('tongue2', tongue, 0, Y + 5, -15, 2, 1, 3)
    r.bone('tongue3', (0, Y + 5, -15), 'tongue2')
    r.box('tongue3', tongue, 0, Y + 5, -18, 3, 1, 3, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, (tongue, 1.4))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4.5, Y + 6, -3.5), 'body')
        r.box('arm' + k, skin, s * 4.8, Y - 1, -3.5, 2, 7, 2)
        r.bone('hand' + k, (s * 4.8, Y - .5, -3.5), 'arm' + k)
        r.box('hand' + k, skind, s * 4.8, Y - 3, -4.5, 4, 2, 4)
        for dx in (-1.2, 0, 1.2): r.box('hand' + k, toe, s * 4.8 + dx, Y - 3, -7, 1, 1, 2)
        r.bone('leg' + k, (s * 5.5, Y + 7, 6), 'body')
        r.box('leg' + k, skin, s * 6, Y + 1, 6, 4, 6, 5)
        r.box('leg' + k, wart, s * 8.2, Y + 6, 7, 1, 1, 1)
        r.bone('shin' + k, (s * 6, Y + 1.5, 7), 'leg' + k)
        r.box('shin' + k, skind, s * 6, Y - 4, 8, 3, 5, 3)
        r.bone('foot' + k, (s * 6, Y - 3.5, 8), 'shin' + k)
        r.box('foot' + k, skind, s * 6, Y - 5, 5.5, 5, 1, 6)
        for dx in (-1.8, 0, 1.8): r.box('foot' + k, toe, s * 6 + dx, Y - 5, 1.5, 1, 1, 2)
    B = r.base
    B.update({'body': (-6, 0, 0), 'head': (8, 0, 0), 'jaw': (4, 0, 0), 'tongue': (30, 0, 0), 'tongue2': (-150, 0, 0), 'tongue3': (150, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = mirror(s, (-55, 0, 12)); B['shin' + k] = (95, 0, 0); B['foot' + k] = (-40, 0, 0)
        B['arm' + k] = (4, 0, 0); B['hand' + k] = (10, 0, 0)
    r.spring(['jaw', 'sac'], 3.2, .3, (1, 0, 0), 22)
    r.spring(['tongue', 'tongue2', 'tongue3'], 3, .3, (1, 0, 0), 25)

    def croak(t):
        v = pos(t, 1, 1, .1) ** 1.5
        return {'body': (W(t, 1.5, 2, .1), 0, W(t, 1, 1, .3)), 'head': (W(t, 2, 2) - v * 3, W(t, 5, 1, .4), 0), 'jaw': (pos(t, 5, 2, .2) + v * 10, 0, 0),
                'sac': (v * 24, 0, 0), 'tongue': (W(t, 6, 2, .3), 0, 0), 'armL': (W(t, 3, 1, .3), 0, 0), 'armR': (W(t, 3, 1, .6), 0, 0)}
    loop(r, 'idle', 2.2, croak)

    def hop(t):
        u = pos(t, 1, 1)
        return {'body': (-12 * u + W(t, 3, 2), 0, 0), 'head': (4 * u, 0, 0), 'legL': (-30 * u, 0, 0), 'legR': (-30 * u, 0, 0), 'shinL': (-36 * u, 0, 0), 'shinR': (-36 * u, 0, 0),
                'armL': (-30 * pos(t, 1, 1, .4), 0, 0), 'armR': (-30 * pos(t, 1, 1, .4), 0, 0), 'sac': (10 * pos(t, 1, 2), 0, 0)}
    loop(r, 'walk', .8, hop)
    squat = merge({'body': (12, 0, 0), 'head': (-8, 0, 0), 'jaw': (0, 0, 0), 'sac': (20, 0, 0)}, sides('leg', (14, 0, 0)), sides('shin', (14, 0, 0)), sides('arm', (10, 0, 0)))
    lash = merge({'body': (-18, 0, 0), 'head': (-12, 0, 0), 'jaw': (36, 0, 0), 'tongue': (-30, 0, 0), 'tongue2': (150, 0, 0), 'tongue3': (-150, 0, 0), 'sac': (-10, 0, 0)},
                 sides('leg', (-20, 0, 0)), sides('arm', (-26, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.32, squat), (.52, lash), (.72, lash), (1, {})], .52)
    flat = merge({'body': (16, 0, 0), 'head': (20, 0, 0), 'sac': (0, 0, 0)}, sides('leg', (20, 0, 0)), sides('shin', (24, 0, 0)))
    bellow = merge({'body': (-16, 0, 0), 'head': (-24, 0, 0), 'jaw': (40, 0, 0), 'sac': (34, 0, 0)}, sides('arm', (-26, 0, 0)))
    once(r, 'awaken', .7, [(0, flat), (.3, shake(flat, 4, 2)), (.58, bellow), (.78, shake(bellow, 4, 2)), (1, {})])
    return r


# ================================================================ Fen Wisp

def fen_wisp():
    r = Rig('fiend_fen_wisp', 1335)
    iron = Mat('iron', '3a3238', 'cage')
    irond = Mat('irond', '262026', 'metal')
    rust = Mat('rust', '7a4a2a', 'metal', dirt='3a2010')
    flame = Mat('flame', 'ff9a1e', 'flame')
    ember = Mat('ember', 'ff6a1e', 'glow')
    hot = Mat('hot', 'ffe27a', 'glow')
    skull = Mat('skullf', 'ffe8b0', 'bone', ring=2, emit=True)
    void = '2a0e06'
    r.bone('hover', (0, 12, 40))
    r.bone('body', (0, 9, 0), 'hover')
    r.box('body', irond, 0, 2, 0, 7, 1, 7)
    r.box('body', iron, 0, 3, 0, 7, 9, 7)
    r.box('body', irond, 0, 12, 0, 8, 1, 8)
    r.box('body', rust, 0, 13, 0, 4, 1, 4)
    r.box('body', rust, 0, 14, 0, 1, 2, 1)
    for dx, dz in ((-3.2, -3.2), (3.2, -3.2), (-3.2, 3.2), (3.2, 3.2)): r.box('body', irond, dx, 2, dz, 1, 10, 1)
    r.box('body', flame, 0, 4, 0, 5, 7, 5)
    r.box('body', hot, 0, 5, 0, 3, 3, 3)

    def sk(F):
        F.rect(0, 0, F.w, F.h, (skull, 0))
        F.px(0, 1, void); F.px(F.w - 1, 1, void); F.px(F.w // 2, 2, void) if F.h > 2 else None
        F.px(0, 1, '4a1608'); F.px(F.w - 1, 1, '4a1608')
    r.bone('head', (0, 7, 0), 'body')
    r.box('head', skull, 0, 6, 0, 3, 3, 3, deco={'front': sk, 'back': lambda F: F.rect(0, 0, F.w, F.h, (skull, -.6)), 'left': lambda F: F.px(1, 1, '4a1608'), 'right': lambda F: F.px(1, 1, '4a1608')})
    r.bone('ring', (0, 14, 0), 'body')
    r.box('ring', iron, 0, 16, 0, 3, 1, 1)
    r.box('ring', iron, 0, 16, 0, 1, 1, 3)
    r.box('ring', rust, 0, 17, 0, 1, 1, 1)
    r.bone('flare', (0, 13, 0), 'body')
    r.box('flare', flame, 0, 13, 0, 3, 3, 3)
    r.box('flare', ember, .5, 16, 0, 1, 2, 1)
    prev = 'body'
    for n, y, w, h in (('tail', 3, 4, 3), ('tail2', .5, 3, 3), ('tail3', -2, 2, 3)):
        r.bone(n, (0, y + 3, 2), 'body' if n == 'tail' else prev)
        r.box(n, flame if n != 'tail3' else ember, 0, y, 2, w, h, w)
        prev = n
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 4, 8, 0), 'body')
        r.box('arm' + k, ember, s * 5.5, 5, 0, 2, 3, 2)
        r.bone('wisp' + k, (s * 5.5, 5, 0), 'arm' + k)
        r.box('wisp' + k, flame, s * 6, 2, 0, 1, 3, 1)
        r.box('wisp' + k, hot, s * 6, 1, 0, 1, 1, 1)
    B = r.base
    B.update({'body': (8, 0, 0), 'tail': (30, 0, 0), 'tail2': (26, 0, 0), 'tail3': (20, 0, 0), 'flare': (0, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (0, 0, 20)); B['wisp' + k] = mirror(s, (0, 0, 14))
    r.spring(['tail', 'tail2', 'tail3', 'flare', 'wispL', 'wispR', 'ring'], 2.6, .3, (1, 1, 1), 35)

    def flick(t):
        return {'hover': (W(t, 2.4), 0, W(t, 1.5, 1, .2)), 'body': (W(t, 3, 2), W(t, 12, 1, .5), W(t, 4, 1, .3)), 'flare': (W(t, 10, 5), 0, W(t, 12, 3, .2)),
                'head': (0, 40 * W(t, 1, 1), 0), 'ring': (0, 0, W(t, 6, 2, .2)), 'tail': (W(t, 8, 2), W(t, 12, 1, .3), 0), 'tail2': (W(t, 10, 2, .15), W(t, 14, 1, .4), 0),
                'wispL': (W(t, 14, 4), 0, W(t, 12, 3)), 'wispR': (W(t, 14, 4, .3), 0, W(t, -12, 3))}
    loop(r, 'idle', 1.4, flick)
    loop(r, 'walk', .8, lambda t: merge(flick(t), {'body': (14 + W(t, 3, 2), 0, 0), 'tail': (14, 0, 0), 'hover': (W(t, 3, 2), 0, 0)}))
    cock = {'body': (-22, 0, 0), 'ring': (-14, 0, 0), 'flare': (-20, 0, 0), 'armL': (-90, 0, 30), 'armR': (-90, 0, -30), 'tail': (-14, 0, 0)}
    spit = {'body': (24, 0, 0), 'ring': (10, 0, 0), 'flare': (30, 0, 0), 'armL': (-110, 0, -4), 'armR': (-110, 0, 4), 'wispL': (-40, 0, 0), 'wispR': (-40, 0, 0), 'tail': (22, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.34, cock), (.54, spit), (.74, spit), (1, {})], .54)
    dim = {'body': (30, 0, 0), 'flare': (60, 0, 0), 'armL': (30, 0, 0), 'armR': (30, 0, 0), 'tail': (40, 0, 0), 'hover': (14, 0, 0)}
    blaze = {'body': (-20, 0, 0), 'ring': (-20, 0, 0), 'flare': (-30, 0, 0), 'armL': (0, 0, 70), 'armR': (0, 0, -70), 'wispL': (0, 0, 40), 'wispR': (0, 0, -40), 'hover': (-12, 0, 0)}
    once(r, 'awaken', .7, [(0, dim), (.3, shake(dim, 6, 1)), (.56, blaze), (.76, shake(blaze, 5, 2)), (1, {})])
    return r


# ================================================================ Obsidian Sentinel

def obsidian_sentinel():
    r = Rig('fiend_obsidian_sentinel', 1336)
    obs = Mat('obs', '2e2640', 'glass')
    obsd = Mat('obsd', '1c1628', 'glass')
    slab = Mat('slab', '4a4058', 'charred', cell=6, hot=.55)
    slabd = Mat('slabd', '362e44', 'charred', cell=5, hot=.4)
    crys = Mat('crys', '9a56e0', 'glass')
    crysd = Mat('crysd', '6a34a8', 'glass')
    core = Mat('core', 'ff8a2a', 'glow')
    hotc = Mat('hotc', 'ffd070', 'glow')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 5.5, 17, 0))
        r.box('leg' + k, slab, s * 5.5, 10, 0, 6, 7, 6)
        r.box('leg' + k, obs, s * 5.5, 14, -3.5, 4, 2, 1)
        r.bone('shin' + k, (s * 5.5, 10, 0), 'leg' + k)
        r.box('shin' + k, slabd, s * 5.5, 2, 0, 7, 8, 7)
        r.box('shin' + k, obs, s * 5.5, 5, -4, 3, 3, 1)
        r.box('shin' + k, slab, s * 5.5, 0, -1, 8, 2, 9)
    r.bone('body', (0, 17, 0))
    r.box('body', slabd, 0, 17, 0, 12, 5, 8)
    r.box('body', obs, 0, 16, 0, 8, 2, 6)
    r.bone('chest', (0, 22, 0), 'body')
    r.box('chest', slab, 0, 22, 0, 16, 13, 9)
    r.box('chest', obsd, 0, 22, 5.2, 12, 12, 2)
    for q, (x, h) in enumerate(((-4.5, 5), (-1.5, 7), (1.5, 6), (4.5, 4))):
        r.box('chest', crys if q % 2 else crysd, x, 30 + (7 - h) * .3, 7.2, 2, h, 2)
    r.box('chest', obs, 0, 35, 0, 14, 1, 8)
    r.bone('core', (0, 29, -4.6), 'chest')
    r.box('core', obs, 0, 31.5, -5, 6, 1, 2)
    r.box('core', obs, 0, 25.5, -5, 6, 1, 2)
    for s in (-1, 1): r.box('core', obs, s * 3, 26.5, -5, 1, 5, 2)
    r.box('core', core, 0, 26.5, -5, 4, 5, 2, deco={'front': lambda F: (F.rect(1, 1, 2, 3, hotc), F.px(1, 0, (core, 1.5)), F.px(2, F.h - 1, (core, -1)))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('chest', slabd, s * 10.8, 31, 0, 8, 6, 8)
        r.box('chest', obs, s * 10.8, 37, 0, 6, 1, 6)
        r.box('chest', crys, s * 10.8, 38, 0, 3, 4, 3)
        r.box('chest', crysd, s * 11.8, 38, 2, 2, 5, 2)
        r.box('chest', crys, s * 9.3, 38, -2, 2, 3, 2)
    r.bone('head', (0, 35, -1), 'chest')

    def face(F):
        F.rect(0, 0, F.w, F.h, (obsd, .4))
        F.rect(0, 2, F.w, 1, '0a0610')
        F.px(1, 2, core); F.px(2, 2, hotc); F.px(F.w - 2, 2, core); F.px(F.w - 3, 2, hotc)
        for i in range(1, F.w - 1): F.px(i, 4, (obs, -1.2) if i % 2 else (slab, -.5))
        F.px(0, 0, 2); F.px(F.w - 1, 0, 2)
    r.box('head', obs, 0, 35, -2, 6, 6, 6, deco={'front': face, 'left': lambda F: F.px(1, 2, (core, -1)), 'right': lambda F: F.px(F.w - 2, 2, (core, -1))})
    r.box('head', slabd, 0, 41, -1.5, 6, 1, 5)
    for q, h in enumerate((3, 4, 2)): r.box('head', crys if q % 2 == 0 else crysd, (q - 1) * 1.6, 42, -1 - q * .5, 1, h, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 10.8, 35, 0), 'chest')
        r.box('arm' + k, slab, s * 10.8, 26, 0, 6, 10, 6)
        r.box('arm' + k, obs, s * 13.9, 29, 0, 1, 4, 3)
        r.bone('fore' + k, (s * 10.8, 26.5, 0), 'arm' + k)
        r.box('fore' + k, slabd, s * 10.8, 17, 0, 7, 9, 7)
        r.box('fore' + k, obs, s * 10.8, 24.5, -4, 5, 1, 1)
        r.bone('hand' + k, (s * 10.8, 17.5, 0), 'fore' + k)
        r.box('hand' + k, slab, s * 10.8, 10, 0, 8, 7, 8, deco={'front': lambda F: (F.rect(0, F.h - 2, F.w, 1, (obs, -1)), [F.px(i, F.h - 1, (slabd, -1)) for i in range(0, F.w, 2)])})
        for dx in (-2.5, 0, 2.5): r.box('hand' + k, obs, s * 10.8 + dx, 12, -4.5, 2, 3, 1)
    B = r.base
    B.update({'chest': (10, 0, 0), 'head': (-6, 0, 0), 'legL': (-4, 0, 0), 'legR': (-4, 0, 0), 'shinL': (6, 0, 0), 'shinR': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-4, 0, 8)); B['fore' + k] = (-12, 0, 0); B['hand' + k] = (-6, 0, 0)
    r.spring(['handL', 'handR'], 1.8, .4, (1, 0, 1), 14)
    r.spring(['head'], 2.4, .4, (1, 0, 1), 10)

    def idle(t):
        return merge({'chest': (W(t, 1.2), 0, W(t, .8, 1, .3)), 'head': (W(t, 1.5, 1, .2), W(t, 6, 1, .5), 0), 'core': (0, 0, W(t, 6, 3))}, sides('arm', (W(t, 2, 1, .3), 0, W(t, 1.5, 1, .1))),
                     {'body': (0, 0, W(t, .8, 1, .25))})
    loop(r, 'idle', 3.4, idle)
    loop(r, 'walk', 1.4, lambda t: merge(stride(t, 16, .8, 18, 3), {'chest': (W(t, 2, 2, .1), W(t, 5), W(t, 2, 1, .25)), 'head': (W(t, -1.5, 2, .3), W(t, -4), 0)},
                                            sides('fore', (pos(t, 10, 1, .3), 0, 0)), {'core': (0, 0, W(t, 5, 2))}))
    up = merge(sides('arm', (-176, 0, 14)), sides('fore', (-10, 0, 0)), {'chest': (-20, 0, 0), 'head': (-10, 0, 0), 'legL': (-8, 0, 0), 'legR': (8, 0, 0)})
    slam = merge(sides('arm', (-30, 0, 4)), sides('fore', (-30, 0, 0)), {'chest': (30, 0, 0), 'head': (12, 0, 0), 'legL': (-26, 0, 0), 'legR': (14, 0, 0)})
    once(r, 'strike', .65, [(0, {}), (.4, up), (.58, slam), (.78, slam), (1, {})], .58)
    dormant = merge({'chest': (40, 0, 0), 'head': (36, 0, 0)}, sides('arm', (24, 0, 6)), sides('leg', (-50, 0, 0)), sides('shin', (70, 0, 0)), {'body': (-8, 0, 0)})
    wake = merge({'chest': (-8, 0, 0), 'head': (-24, 0, 0)}, sides('arm', (-40, 0, 70)), sides('fore', (-30, 0, 0)), {'core': (0, 0, 0)})
    once(r, 'awaken', .9, [(0, dormant), (.3, shake(dormant, 3, 1)), (.62, wake), (.82, shake(wake, 3, 2)), (1, {})])
    return r


# ================================================================ Spire Harpy

def spire_harpy():
    r = Rig('fiend_spire_harpy', 1337)
    skin = Mat('skin', '8e869c', 'skin')
    feat = Mat('feat', '2e2638', 'scallop', period=5)
    featd = Mat('featd', '1e1828', 'scallop', period=5)
    rag = Mat('rag', '5e2030', 'tatter', rag=3)
    memb = Mat('memb', '3a2c48', 'membrane')
    obs = Mat('obs', '26202e', 'glass')
    tal = Mat('tal', 'b8aec8', 'bone', ring=2)
    beak = Mat('beak', '1a1620', 'glass')
    eye = Mat('eye', 'ff7a2a', 'glow')
    throat = Mat('throat', 'ff5a1a', 'glow')
    r.bone('hover', (0, 14, 52))
    r.bone('body', (0, 10, 2), 'hover')
    r.box('body', feat, 0, 11, 2, 5, 3, 4)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.2, 11, 2), 'body')
        r.box('leg' + k, feat, s * 2.2, 7, 2, 2, 4, 2)
        r.bone('shin' + k, (s * 2.2, 7, 2), 'leg' + k)
        r.box('shin' + k, tal, s * 2.2, 1.5, 2, 1, 5, 1)
        r.bone('foot' + k, (s * 2.2, 1.5, 2), 'shin' + k)
        for dx in (-1.6, 0, 1.6):
            r.box('foot' + k, obs, s * 2.2 + dx, 0, 0, 1, 1, 4)
            r.box('foot' + k, tal, s * 2.2 + dx, 0, -1.5, 1, 1, 1)
        r.box('foot' + k, obs, s * 2.2, 0, 3.5, 1, 1, 2)
    for n, x, ry in (('tailC', 0, 0), ('tailL', 1.5, 0), ('tailR', -1.5, 0)):
        r.bone(n, (x, 12, 4), 'body')
        r.box(n, featd if n == 'tailC' else feat, x, 9, 7, 1, 1 + (n == 'tailC'), 6)
    r.bone('chest', (0, 14, 2), 'body')

    def wrap(F):
        for i in range(F.w):
            for j in range(F.h):
                if (i + j) % 4 == 0: F.px(i, j, (rag, .6))
        F.px(F.w // 2, 0, (skin, -.6))
    r.box('chest', skin, 0, 14, 2, 5, 7, 4, deco={'front': wrap})
    r.box('chest', rag, 0, 14, 2, 6, 4, 5)
    r.box('chest', feat, 0, 19, 2, 7, 2, 5)
    for s in (-1, 1):
        r.box('chest', featd, s * 3.5, 20, 2.5, 2, 2, 4)
        r.box('chest', obs, s * 3.8, 22, 3, 1, 3, 1)
    r.bone('skirtF', (0, 14, -.4), 'chest')
    r.box('skirtF', rag, 0, 8, -.6, 5, 6, 1, deco={'front': lambda F: [F.px(i, F.h - 1 - (i % 3), None) for i in range(F.w)]})
    r.bone('skirtB', (0, 14, 4.4), 'chest')
    r.box('skirtB', rag, 0, 7, 4.8, 5, 7, 1, deco={'front': lambda F: [F.px(i, F.h - 1 - (i % 3), None) for i in range(F.w)]})
    r.bone('neck', (0, 21, 2), 'chest')
    r.box('neck', throat, 0, 21, 2, 2, 2, 2)
    r.bone('head', (0, 23, 2), 'neck')

    def face(F):
        F.rect(0, 0, F.w, 1, (obs, .8))
        F.px(0, 1, '120c18'); F.px(1, 1, eye); F.px(3, 1, eye); F.px(4, 1, '120c18'); F.px(2, 1, (skin, -1.5))
        F.px(1, 2, (eye, -1)); F.px(3, 2, (eye, -1)); F.px(0, 2, -1)
    r.box('head', skin, 0, 23, 2, 5, 5, 5, deco={'front': face, 'left': lambda F: F.rect(0, 0, F.w, 2, (obs, 0)), 'right': lambda F: F.rect(0, 0, F.w, 2, (obs, 0))})
    r.box('head', beak, 0, 25, -2.5, 3, 2, 5, deco={'front': lambda F: (F.px(0, 0, (beak, -1)), F.px(F.w - 1, 0, (beak, -1)))})
    r.box('head', obs, 0, 25.5, -7.5, 1, 1, 3)
    r.bone('jaw', (0, 25, 0), 'head')

    def mouth(F):
        F.rect(0, 0, F.w, F.h, throat)
        F.px(0, F.h - 1, (throat, 1.4))
    r.box('jaw', beak, 0, 23.5, -2.5, 2, 1, 5, deco={'top': mouth})
    for q, (z, h) in enumerate(((3.5, 5), (5, 4), (6.5, 3), (7.8, 2))):
        r.box('head', obs if q % 2 else feat, 0, 25 + (q == 0), z, 1, h, 1)
    r.bone('crest', (0, 28, 4), 'head')
    r.box('crest', feat, 0, 24, 8.5, 1, 1, 5)
    for s, k in ((-1, 'R'), (1, 'L')):
        a, b2, c = 'wing' + k, 'wing' + k + '2', 'wing' + k + '3'
        r.bone(a, (s * 2.5, 20, 3), 'chest')
        r.box(a, obs, s * 6, 19, 3, 7, 2, 2)
        r.box(a, memb, s * 6, 10, 3, 7, 9, 1)
        r.box(a, feat, s * 3.5, 21, 3, 3, 1, 4)
        r.bone(b2, (s * 9.5, 20, 3), a)
        r.box(b2, obs, s * 14, 19.5, 3, 9, 1, 1)
        r.box(b2, memb, s * 14, 8, 3, 9, 11, 1)
        for q in range(3): r.box(b2, obs, s * (11.5 + q * 2.6), 8 + q, 3.2, 1, 11 - q, 1)
        r.bone(c, (s * 18.5, 20, 3), b2)
        r.box(c, obs, s * 22, 19.5, 3, 7, 1, 1)
        r.box(c, memb, s * 21.5, 11, 3, 6, 8, 1)
        r.box(c, tal, s * 25.8, 18.5, 3, 1, 2, 1)
        r.box(c, obs, s * 21, 12, 3.2, 1, 8, 1)
        r.box(c, tal, s * 22.5, 18, 3, 1, 1, 1)
    B = r.base
    B.update({'chest': (14, 0, 0), 'head': (-12, 0, 0), 'jaw': (6, 0, 0), 'tailC': (26, 0, 0), 'tailL': (26, -14, 0), 'tailR': (26, 14, 0), 'skirtF': (-12, 0, 0), 'skirtB': (14, 0, 0), 'crest': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (34, 0, 0); B['shin' + k] = (14, 0, 0); B['foot' + k] = (-24, 0, 0)
        B['wing' + k] = mirror(s, (0, 24, 20)); B['wing' + k + '2'] = mirror(s, (0, 18, 10)); B['wing' + k + '3'] = mirror(s, (0, 12, -14))
    r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2'], 3.2, .3, (0, 1, 1), 26)
    r.spring(['tailC', 'tailL', 'tailR', 'skirtF', 'skirtB', 'crest'], 2.2, .32, (1, 0, 1), 32)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 22)
    r.spring(['legL', 'legR', 'shinL', 'shinR'], 2, .3, (1, 0, 0), 18)

    def beat(t, amp=1.):
        u = t % 1
        f = math.cos(math.pi * u / .4) if u < .4 else -math.cos(math.pi * (u - .4) / .6)
        p = {}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -8 * f * amp, 32 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 0, 20 * math.cos(math.pi * ((u - .08) % 1) / .5) * amp if ((u - .08) % 1) < .5 else -20 * amp))
            p['wing' + k + '3'] = mirror(s, (0, 0, 12 * math.cos(math.pi * ((u - .16) % 1) / .5) * amp if ((u - .16) % 1) < .5 else -12 * amp))
        p['hover'] = (-2.8 * f * amp, 0, 0)
        p['chest'] = (2.5 * f * amp, 0, 0)
        return p

    def idle(t):
        return merge(beat(t), {'head': (W(t, 3), W(t, 14, 1, .3), W(t, 4, 1, .1)), 'jaw': (pos(t, 10, 2, .1), 0, 0), 'legL': (W(t, 6, 1, .2), 0, 0), 'legR': (W(t, 6, 1, .35), 0, 0)})
    loop(r, 'idle', 1.3, idle)
    loop(r, 'walk', .8, lambda t: merge(beat(t, 1.3), {'body': (16, 0, 0), 'head': (-14, 0, 0), 'legL': (28, 0, 0), 'legR': (28, 0, 0), 'jaw': (pos(t, 6, 1), 0, 0)}))
    kick = merge({'chest': (-14, 0, 0), 'head': (-10, 0, 0), 'jaw': (24, 0, 0), 'body': (-14, 0, 0)}, sides('wing', (0, -12, 60)), sides('leg', (-18, 0, 0)), sides('shin', (-20, 0, 0)))
    rake = merge({'chest': (18, 0, 0), 'head': (-8, 0, 0), 'jaw': (8, 0, 0), 'body': (10, 0, 0)}, sides('wing', (0, 12, -30)), sides('leg', (-72, 0, 0)), sides('shin', (-26, 0, 0)), sides('foot', (30, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, kick), (.54, rake), (.74, rake), (1, {})], .54)
    wrapw = merge({'chest': (26, 0, 0), 'head': (30, 0, 0), 'body': (6, 0, 0)}, sides('wing', (0, -66, -10)), {'wingL2': (0, -50, 0), 'wingR2': (0, 50, 0)}, sides('leg', (30, 0, 0)))
    scream = merge({'chest': (-28, 0, 0), 'head': (-44, 0, 0), 'jaw': (42, 0, 0), 'body': (-10, 0, 0)}, sides('wing', (0, 6, 66)), {'wingL2': (0, 0, 18), 'wingR2': (0, 0, -18)})
    once(r, 'awaken', .7, [(0, wrapw), (.3, shake(wrapw, 4)), (.58, scream), (.78, shake(scream, -4, 2)), (1, {})])
    return r


RIGS = [ossuary_brute, bone_chorister, shard_dancer, glass_heron, ember_toad, fen_wisp, obsidian_sentinel, spire_harpy]
NAMES = ['Ossuary Brute', 'Bone Chorister', 'Shard Dancer', 'Glass Heron', 'Ember Toad', 'Fen Wisp', 'Obsidian Sentinel', 'Spire Harpy']

if __name__ == '__main__':
    main(sys.modules[__name__])
