"""Second roster, flesh group: the Court of Thorns' viscera horrors (flesh_maw, vein_caverns), the Ashen Pack's
charnel fields and the Pale Dynasty's hollow deeps.

    python tools/fiends2_flesh.py [id ...]                 build and export
    python tools/fiends2_flesh.py --review DIR [id ...]    review sheets
"""
from fiends2_common import *
from fiends2_common import main, add_pattern, extent


# ---------------------------------------------------------------- shared leg builder for the arthropods


def leg_pose(s, yaw, lift):
    """Pose for a leg of side s: yaw swings it about the vertical, lift raises the elbow (positive = up)."""
    return mirror(s, (0, yaw, lift))


def jointed_legs(r, spec, upper, lower, foot, hook, parent='body', shin=12, w=2, x0=4.5, hips=False):
    """spec: [(index, z, reach, y)] per pair. Three bones per leg: leg<k><i> (out and up), shin<k><i> (down), foot<k><i> (hook).
    Returns the bone names grouped per leg for the gait."""
    names = []
    for i, z, reach, y in spec:
        for s, k in ((-1, 'R'), (1, 'L')):
            a, b, c = 'leg%s%d' % (k, i), 'shin%s%d' % (k, i), 'foot%s%d' % (k, i)
            if hips:
                r.bone('hip%s%d' % (k, i), (s * x0, y, z), parent)
            r.bone(a, (s * x0, y, z), 'hip%s%d' % (k, i) if hips else parent)
            r.box(a, upper, s * (x0 + reach / 2), y - w / 2 - .5 if w == 1 else y - 1, z, reach, w, w)
            r.bone(b, (s * (x0 + reach), y - .5, z), a)
            r.box(b, lower, s * (x0 + reach), y - .5 - shin, z, w, shin, w)
            r.bone(c, (s * (x0 + reach), y - .5 - shin + 1, z), b)
            r.box(c, hook, s * (x0 + reach), y - .5 - shin - 1, z - 1.5, 1, 2, 3)
            names.append((i, k, s, a, b, c))
    return names


# ---------------------------------------------------------------- 1. Gore Crawler


def gore_crawler():
    r = Rig('fiend_gore_crawler', 1321)
    hide = Mat('hide', '8c1a2e', 'hide')
    hided = Mat('hided', '5a0e20', 'hide')
    muscle = Mat('muscle', 'b02a3c', 'ring')
    bone = Mat('bone', 'e2d4b6', 'bone', ring=3)
    hook = Mat('hook', '2c1c1e', 'bone', ring=2)
    sac = Mat('sac', 'ff2a5a', 'glow')
    eye = Mat('eye', 'ff5a6a', 'glow')
    tooth, gum, deep = 'f2ead6', '7a1426', '1a0408'
    r.bone('body', (0, 8, 0))
    r.box('body', hide, 0, 4, 1, 10, 6, 12)
    r.box('body', hided, 0, 2.5, 1, 7, 2, 10)
    # exposed rib cage over the back, the sac glowing between the hoops
    r.bone('sac', (0, 10, 2), 'body')
    r.box('sac', sac, 0, 10, 2.5, 6, 2, 8)
    r.box('sac', sac, 0, 12, 2.5, 4, 1, 4)
    for z in (-1.5, .5, 2.5, 4.5, 6.5):
        r.box('body', bone, 0, 12, z, 8, 1, 1)
        for s in (-1, 1): r.box('body', bone, s * 4.5, 6, z, 1, 7, 1)
    r.box('body', bone, 0, 13, 2.5, 1, 1, 9)
    r.bone('chest', (0, 8, -5), 'body')

    def fibres(F):
        for j in range(F.h):
            for i in range(0, F.w, 2): F.px(i, j, (muscle, -.8 if j % 2 else .4))
        F.px(F.w // 2, 1, eye)
    r.box('chest', muscle, 0, 4, -8.5, 8, 6, 6, deco={'top': fibres})
    r.box('chest', hided, 0, 3, -8, 6, 1, 4)
    r.bone('head', (0, 8, -11), 'chest')

    def face(F):
        F.rect(0, 0, F.w, F.h, (hided, 0))
        for i in (0, 3, 6): F.px(i, 0, eye)
        F.px(1, 1, eye); F.px(F.w - 2, 1, eye)
        F.rect(1, 2, F.w - 2, 2, deep)
        for i in range(1, F.w - 1, 2): F.px(i, 2, tooth); F.px(i, 3, tooth) if i % 4 == 1 else None
    r.box('head', hide, 0, 4.5, -13.5, 8, 4, 5, deco={'front': face})
    r.box('head', bone, 0, 8.5, -13, 4, 1, 3)
    for s in (-1, 1): r.box('head', bone, s * 3.5, 8.5, -11.5, 1, 2, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('jaw' + k, (s * 2.5, 6, -15.5), 'head')

        def inner(F):
            for j in range(F.h): F.px(j % F.w if F.w > 2 else 0, j, tooth) if False else None
            for i in range(F.w): F.px(i, 0, tooth if i % 2 == 0 else gum)
        r.box('jaw' + k, bone, s * 2.5, 5, -18, 2, 2, 5, deco={'front': inner})
        r.box('jaw' + k, hook, s * 2.5, 4, -20, 1, 2, 1)
    legs6 = jointed_legs(r, [(1, -5, 7, 8), (2, 0, 8, 8), (3, 5, 7, 8)], hide, hided, hook, hook)
    B = r.base
    for i, k, s, a, b, c in legs6:
        yaw = {1: 38, 2: 0, 3: -34}[i]
        B[a] = leg_pose(s, yaw, 32); B[b] = leg_pose(s, 0, -46); B[c] = leg_pose(s, 0, 14)
    B.update({'chest': (-6, 0, 0), 'jawL': (0, 14, 0), 'jawR': (0, -14, 0)})
    r.spring(['sac'], 2.4, .3, (1, 0, 1), 14)
    r.spring(['jawL', 'jawR'], 3.5, .3, (0, 1, 0), 25)
    gait = {(1, 'L'): 0, (2, 'L'): .5, (3, 'L'): 0, (1, 'R'): .5, (2, 'R'): 0, (3, 'R'): .5}

    def idle(t):
        p = {'body': (W(t, 1.2), 0, W(t, 1, 1, .2)), 'chest': (W(t, 3, 1, .3), W(t, 8, 1, .5), 0), 'sac': (W(t, 6, 2), 0, W(t, 4, 2, .3)),
             'head': (W(t, 3, 2, .1), W(t, 6, 1, .6), 0)}
        p.update({'jawL': (0, pos(t, 10, 2, .1), 0), 'jawR': (0, -pos(t, 10, 2, .1), 0)})
        for i, k, s, a, b, c in legs6:
            if i != 2: p[a] = mirror(s, (0, W(t, 3, 1, .2 * i), W(t, 3, 2, .1 * i + (k == 'R'))))
        return p
    loop(r, 'idle', 1.8, idle)

    def skitter(t):
        p = {'body': (W(t, 1.5, 4), W(t, 4, 2), W(t, 3, 2)), 'chest': (0, W(t, -4, 2), 0), 'sac': (W(t, 8, 4), 0, 0)}
        for i, k, s, a, b, c in legs6:
            ph = gait[(i, k)]
            sw = W(t, 24, 2, ph)
            lift = pos(t, 28, 2, ph + .25)
            p[a] = leg_pose(s, sw, lift)
            p[b] = leg_pose(s, 0, -lift * 1.3)
            p[c] = leg_pose(s, 0, -lift * .4)
        p.update({'jawL': (0, pos(t, 8, 4), 0), 'jawR': (0, -pos(t, 8, 4), 0)})
        return p
    loop(r, 'walk', .5, skitter)
    rear = {'body': (-16, 0, 0), 'chest': (-10, 0, 0), 'head': (-10, 0, 0), 'jawL': (0, 40, 0), 'jawR': (0, -40, 0), 'sac': (-10, 0, 0)}
    for i, k, s, a, b, c in legs6:
        if i == 1: rear[a] = leg_pose(s, 62, 55); rear[b] = leg_pose(s, 0, -50)
        else: rear[a] = leg_pose(s, {2: 12, 3: -6}[i], 20); rear[b] = leg_pose(s, 0, -30)
    bite = {'body': (5, 0, 0), 'chest': (10, 0, 0), 'head': (8, 0, 0), 'jawL': (0, -8, 0), 'jawR': (0, 8, 0)}
    for i, k, s, a, b, c in legs6:
        if i == 1: bite[a] = leg_pose(s, 12, 10); bite[b] = leg_pose(s, 0, -20)
    once(r, 'strike', .5, [(0, {}), (.34, rear), (.54, bite), (.74, bite), (1, {})], .54)
    curl = {'body': (4, 0, 0), 'chest': (10, 0, 0), 'head': (14, 0, 0)}
    for i, k, s, a, b, c in legs6: curl[a] = leg_pose(s, 0, 70); curl[b] = leg_pose(s, 0, -120); curl[c] = leg_pose(s, 0, 60)
    roar = merge({'body': (-16, 0, 0), 'chest': (-14, 0, 0), 'head': (-20, 0, 0), 'jawL': (0, 44, 0), 'jawR': (0, -44, 0), 'sac': (-14, 0, 0)},
                 {a: leg_pose(s, 20 if i == 1 else 0, 50) for i, k, s, a, b, c in legs6})
    once(r, 'awaken', .7, [(0, curl), (.26, shake(curl, 4, 1)), (.58, roar), (.78, shake(roar, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 2. Sinew Flayer


def sinew_flayer():
    r = Rig('fiend_sinew_flayer', 1322)
    flesh = Mat('flesh', '9a2236', 'hide')
    fleshd = Mat('fleshd', '641024', 'hide')
    sinew = Mat('sinew', 'c9a08a', 'hide', grain=1.2)
    bone = Mat('bone', 'e4d6ba', 'bone', ring=3)
    skin = Mat('skin', 'c4aaa0', 'skin', stain='4a1018')
    thread = Mat('thread', '2a1618', 'cloth')
    hook = Mat('hook', '3a2a2c', 'bone', ring=2)
    vein = Mat('vein', 'ff2a5a', 'glow')
    eye = Mat('eye', 'ff4a5a', 'glow')
    gap, deep = '1a0408', '2a0610'

    def veins(F, off=0):
        for j in range(1, F.h - 1):
            i = (off + (j // 2) * 2 + (j % 2)) % max(1, F.w)
            if j % 3 != 2: F.px(i, j, (vein, -1 if j % 2 else 0))

    def ribs(F):
        c = F.w // 2
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, (fleshd, -.4))
        for j in range(1, F.h - 1, 2):
            for i in range(1, F.w - 1): F.px(i, j, (bone, -.3 * (i in (1, F.w - 2))))
        for j in range(F.h): F.px(c, j, (bone, .4))
        F.px(1, 3, vein); F.px(F.w - 2, 5, vein)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 2.2, 15, 0))
        r.box('leg' + k, flesh, s * 2.2, 8, -.5, 3, 7, 3, deco={'front': lambda F: veins(F, 1)})
        r.bone('shin' + k, (s * 2.2, 8.5, .5), 'leg' + k)
        r.box('shin' + k, fleshd, s * 2.2, 2, 1, 2, 7, 2)
        r.box('shin' + k, bone, s * 2.2, 0, -.5, 2, 2, 5)
        r.box('shin' + k, hook, s * 2.2, 0, -3.5, 1, 1, 2)
    r.bone('body', (0, 15, 0))
    r.box('body', fleshd, 0, 13, .5, 6, 4, 4)
    r.box('body', thread, 0, 14, -1.6, 6, 1, 1)
    for x in (-2, 0, 2): r.box('body', sinew, x, 8, -1.8, 1, 6, 1)
    r.bone('chest', (0, 17, 1), 'body')
    r.box('chest', flesh, 0, 17, 1, 7, 9, 5, deco={'front': ribs, 'back': lambda F: veins(F, 2)})
    for z in range(5): r.box('chest', bone, 0, 18 + z * 2, 4.2 + (z % 2) * .5, 1, 1, 1)
    for s in (-1, 1):
        r.box('chest', bone, s * 4.5, 24, 1, 3, 2, 3)
        r.box('chest', hook, s * 5, 26, 1.5, 1, 2, 1)
    r.bone('neck', (0, 26, 0), 'chest')
    r.box('neck', fleshd, 0, 26, -.5, 3, 2, 3)
    r.bone('head', (0, 27, -1), 'neck')

    def mask(F):
        F.rect(0, 0, F.w, F.h, (skin, 0))
        F.rect(0, 0, F.w, 1, (fleshd, 0))
        F.px(1, 2, eye); F.px(3, 2, eye); F.px(0, 2, gap); F.px(4, 2, gap); F.px(2, 3, (skin, -1.4))
        for i in range(F.w): F.px(i, 4, thread if i % 2 == 0 else (skin, -.8))
        for j in (3, 5): F.px(0, j, (thread, 0)); F.px(F.w - 1, j, (thread, 0))
        F.px(2, 5, '4a1018')
    r.box('head', skin, 0, 27, -1.5, 5, 6, 5, deco={'front': mask, 'left': lambda F: [F.px(i, 3, thread) for i in range(0, F.w, 2)],
                                                    'right': lambda F: [F.px(i, 3, thread) for i in range(1, F.w, 2)]})
    r.box('head', flesh, 0, 32, -1, 5, 1, 5)
    for x, z in ((-1.5, -1), (1.5, 0)): r.box('head', sinew, x, 33, z, 1, 2, 1)
    r.bone('flap', (0, 32, 1.5), 'head')
    r.box('flap', skin, 0, 26.5, 1.8, 5, 6, 1)
    for s in (-1, 1): r.box('head', bone, s * 3, 29, -1.5, 1, 2, 1)
    tips = []
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5, 25, 1), 'chest')
        r.box('arm' + k, flesh, s * 5, 17, 1, 2, 8, 3, deco={'front': lambda F: veins(F, 0), 'back': lambda F: veins(F, 1)})
        r.bone('fore' + k, (s * 5, 17.5, 1), 'arm' + k)
        r.box('fore' + k, fleshd, s * 5, 10, 1, 2, 7, 2, deco={'front': lambda F: [F.px(0, j, sinew) for j in range(1, F.h, 2)]})
        r.bone('hand' + k, (s * 5, 10.5, 1), 'fore' + k)
        r.box('hand' + k, sinew, s * 5, 8, 1, 3, 3, 2)
        for dx in (-1, 0, 1): r.box('hand' + k, hook, s * 5 + dx, 5, .5, 1, 3, 1)
        prev = 'hand' + k
        for q, (ln, w) in enumerate(((3, 1), (3, 1), (3, 1))):
            n = 'tend%s%d' % (k, q + 1)
            top = 8 - sum(l for l, _ in ((3, 1), (3, 1), (3, 1))[:q])
            r.bone(n, (s * 5, top, 1.5), prev)
            r.box(n, sinew if q % 2 == 0 else fleshd, s * 5, top - ln, 1.5, w, ln, 1)
            prev = n
            tips.append(n)
        r.box(prev, hook, s * 5, top - ln - 1, 1, 1, 1, 3)
        r.box(prev, hook, s * 5, top - ln - 2, 2.5, 1, 2, 1)
    B = r.base
    B.update({'body': (8, 0, 0), 'chest': (16, 0, 0), 'neck': (14, 0, 0), 'head': (-30, 0, 0), 'flap': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-10, 0, 0); B['shin' + k] = (22, 0, 0)
        B['arm' + k] = mirror(s, (-16, 0, 8)); B['fore' + k] = (-26, 0, 0); B['hand' + k] = (-12, 0, 0)
        B['tend%s1' % k] = (14, 0, 0); B['tend%s2' % k] = (12, 0, 0); B['tend%s3' % k] = (10, 0, 0)
    r.spring(tips + ['flap'], 2.2, .3, (1, 0, 1), 45)
    r.spring(['handL', 'handR'], 3, .35, (1, 0, 1), 20)
    ten = lambda k: ['tend%s%d' % (k, q) for q in (1, 2, 3)]

    def idle(t):
        p = merge(breathe(t, 1.3, 9), {'chest': (W(t, 1.5, 2), W(t, 4), 0), 'flap': (W(t, 6, 2, .2), 0, W(t, 4, 1, .3))})
        for k, ph in (('L', 0), ('R', .35)):
            p = merge(p, chainwave(ten(k), t, 6, 0, .12, 1, .2), {n: (0, 0, W(t, 5, 1, ph + .1 * i)) for i, n in enumerate(ten(k))})
        return p
    loop(r, 'idle', 2.6, idle)

    def stalk(t):
        p = stride(t, 22, .55, 30, 5)
        for k, ph in (('L', .25), ('R', .75)):
            p = merge(p, chainwave(ten(k), t, 10, 0, .14, 1, .2))
        return merge(p, {'chest': (W(t, 3, 2, .1), 0, 0)})
    loop(r, 'walk', .95, stalk)
    reach = {'chest': (-6, 18, 0), 'head': (8, -10, 0), 'armL': (-150, 0, 40), 'foreL': (-30, 0, 0), 'handL': (20, 0, 0), 'armR': (-150, 0, -40), 'foreR': (-30, 0, 0),
             'legL': (-20, 0, 0), 'legR': (12, 0, 0)}
    reach.update({'tendL1': (-30, 0, 0), 'tendL2': (-20, 0, 0), 'tendR1': (-30, 0, 0), 'tendR2': (-20, 0, 0)})
    lash = {'chest': (26, -22, 0), 'head': (-14, 14, 0), 'armL': (-50, 0, -10), 'foreL': (-10, 0, 0), 'handL': (-20, 0, 0), 'armR': (-62, 0, 12), 'foreR': (-24, 0, 0),
            'legL': (-30, 0, 0), 'legR': (16, 0, 0), 'tendL1': (40, 0, 0), 'tendL2': (30, 0, 0), 'tendR1': (40, 0, 0), 'tendR2': (30, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.34, reach), (.54, lash), (.74, lash), (1, {})], .54)
    huddle = merge({'chest': (26, 0, 0), 'head': (26, 0, 0), 'body': (10, 0, 0)}, sides('arm', (-10, 0, -34)), sides('fore', (-50, 0, 0)), sides('leg', (-30, 0, 0)), sides('shin', (46, 0, 0)))
    scream = merge({'chest': (-16, 0, 0), 'head': (-44, 0, 0), 'body': (-4, 0, 0)}, sides('arm', (-160, 0, 50)), sides('fore', (-10, 0, 0)), sides('hand', (-20, 0, 0)))
    once(r, 'awaken', .7, [(0, huddle), (.26, shake(huddle, 5)), (.58, scream), (.78, shake(scream, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Vein Spinner


def vein_spinner():
    r = Rig('fiend_vein_spinner', 1323)
    wet = Mat('wet', '8a1c34', 'hide')
    wetd = Mat('wetd', '5c1024', 'hide')
    sinew = Mat('sinew', 'b4687a', 'hide', grain=1.2)
    bone = Mat('bone', 'e2d4b6', 'bone', ring=3)
    fang = Mat('fang', 'f0e6cc', 'bone', ring=2)
    hook = Mat('hook', '2a1a1c', 'bone', ring=2)
    thread = Mat('thread', 'f0a0b4', 'plain', emit=True)
    vein = Mat('vein', 'ff2a5a', 'glow')
    eye = Mat('eye', 'ff6a7a', 'glow')
    gap = '1a0408'
    r.bone('body', (0, 10, -3))
    r.box('body', wet, 0, 6, -5.5, 7, 5, 10)
    r.box('body', wetd, 0, 4.5, -5.5, 5, 2, 8)
    r.box('body', sinew, 0, 11, -6, 5, 1, 6)

    def hourglass(F):
        c = F.w // 2
        for j in range(F.h):
            k = abs(j - F.h // 2)
            for i in range(c - 1 - k // 3, c + 1 + k // 3): F.px(i, j, (bone, -.3))
        for j in range(0, F.h, 2): F.px(0, j, vein); F.px(F.w - 1, j + 1, vein)
    r.bone('abdomen', (0, 8, -1), 'body')
    r.box('abdomen', wet, 0, 4, 3.5, 8, 6, 9, deco={'top': hourglass, 'back': lambda F: [F.px(F.w // 2, j, vein) for j in range(0, F.h, 2)]})
    r.box('abdomen', wet, 0, 10, 4, 6, 2, 7, deco={'top': hourglass})
    r.box('abdomen', wetd, 0, 3, 3.5, 6, 1, 7)
    r.box('abdomen', bone, 0, 12, 3, 1, 1, 4)
    r.bone('spin', (0, 7, 8), 'abdomen')
    r.box('spin', sinew, 0, 5, 9.5, 4, 4, 3, deco={'back': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, vein)})
    thr = []
    for q, dx in enumerate((-1.5, 0, 1.5)):
        prev = 'spin'
        for n in range(3):
            b = 'thr%d_%d' % (q, n)
            r.bone(b, (dx, 7, 11 + n * 5), prev)
            r.box(b, thread, dx, 6.5, 11 + n * 5, 1, 1, 5)
            prev = b
            thr.append(b)
    r.bone('head', (0, 9, -10.5), 'body')

    def face(F):
        F.rect(0, 0, F.w, F.h, (wetd, 0))
        F.px(1, 0, eye); F.px(3, 0, eye); F.px(F.w - 2, 0, eye)
        F.px(0, 1, eye); F.px(2, 1, (eye, -1)); F.px(F.w - 1, 1, eye); F.px(F.w - 3, 1, (eye, -1))
        F.rect(1, 2, F.w - 2, 2, gap)
    r.box('head', wet, 0, 6, -12.5, 7, 4, 3, deco={'front': face})
    r.box('head', bone, 0, 10, -12, 3, 1, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('fang' + k, (s * 1.5, 7, -14), 'head')
        r.box('fang' + k, sinew, s * 1.5, 5, -14.5, 2, 2, 2)
        r.box('fang' + k, fang, s * 1.5, 2, -14, 1, 3, 1)
        r.box('fang' + k, fang, s * 1.5, 2, -14.5, 1, 1, 1)
        r.bone('palp' + k, (s * 3.5, 7, -13), 'head')
        r.box('palp' + k, sinew, s * 3.8, 4, -14, 1, 3, 2)
    zs = {1: -10, 2: -7.5, 3: -5, 4: -2.5}
    legs8 = jointed_legs(r, [(i, z, 10, 9) for i, z in zs.items()], sinew, wetd, hook, hook, shin=13, w=1, x0=3.5, hips=True)
    for i, k, s, a, b, c in legs8: r.box('hip%s%d' % (k, i), wet, s * 4, 8, zs[i], 2, 2, 2)
    yaws = {1: 55, 2: 22, 3: -18, 4: -52}

    def put(d, i, k, s, yaw, lift, knee, foot=None):
        d['hip%s%d' % (k, i)] = mirror(s, (0, yaw, 0))
        d['leg%s%d' % (k, i)] = leg_pose(s, 0, lift)
        d['shin%s%d' % (k, i)] = leg_pose(s, 0, knee)
        if foot is not None: d['foot%s%d' % (k, i)] = leg_pose(s, 0, foot)
    B = r.base
    for i, k, s, a, b, c in legs8: put(B, i, k, s, yaws[i], 30, -46, 14)
    B.update({'abdomen': (-6, 0, 0), 'head': (8, 0, 0), 'spin': (4, 0, 0), 'fangL': (0, 12, 0), 'fangR': (0, -12, 0)})
    for q in range(3):
        for n in range(3): B['thr%d_%d' % (q, n)] = (-12, 0, 0)
    r.spring(['abdomen'], 2.2, .3, (1, 0, 1), 12)
    r.spring(thr, 1.8, .25, (1, 0, 1), 50)
    r.spring(['fangL', 'fangR', 'palpL', 'palpR'], 3.5, .3, (1, 1, 0), 22)
    gait = {(1, 'L'): 0, (2, 'L'): .5, (3, 'L'): 0, (4, 'L'): .5, (1, 'R'): .5, (2, 'R'): 0, (3, 'R'): .5, (4, 'R'): 0}
    tw = lambda t, amp, c=1: [chainwave(['thr%d_%d' % (q, n) for n in range(3)], t, amp, 0, .16, c, .3) for q in range(3)]

    def idle(t):
        p = {'body': (W(t, 1.2), W(t, 3, 1, .4), 0), 'abdomen': (W(t, 3, 1, .2), 0, W(t, 3, 1, .5)), 'head': (W(t, 3, 2, .1), W(t, 8, 1, .6), 0),
             'fangL': (pos(t, 8, 2, .1), 0, 0), 'fangR': (pos(t, 8, 2, .1), 0, 0), 'palpL': (W(t, 12, 2, .1), 0, 0), 'palpR': (W(t, 12, 2, .6), 0, 0)}
        for i, k, s, a, b, c in legs8:
            if i in (1, 4): p['leg%s%d' % (k, i)] = leg_pose(s, 0, W(t, 5, 2, .1 * i + (k == 'R') * .5))
        return merge(p, *tw(t, 4))
    loop(r, 'idle', 2.0, idle)

    def scuttle(t):
        p = {'body': (W(t, 1.5, 4), W(t, 3, 2), W(t, 2, 2)), 'abdomen': (W(t, 5, 2, .2), 0, W(t, 4, 2, .5))}
        for i, k, s, a, b, c in legs8:
            ph = gait[(i, k)]
            lift = pos(t, 26, 2, ph + .25)
            put(p, i, k, s, W(t, 20, 2, ph), lift, -lift * 1.2, -lift * .3)
        return merge(p, *tw(t, 5, 2))
    loop(r, 'walk', .55, scuttle)
    rear = {'body': (-16, 0, 0), 'head': (-8, 0, 0), 'abdomen': (-24, 0, 0), 'spin': (-20, 0, 0), 'fangL': (-30, 26, 0), 'fangR': (-30, -26, 0)}
    spit = {'body': (8, 0, 0), 'head': (10, 0, 0), 'abdomen': (30, 0, 0), 'spin': (30, 0, 0), 'fangL': (14, -22, 0), 'fangR': (14, 22, 0)}
    curl = {'body': (6, 0, 0), 'head': (16, 0, 0), 'abdomen': (30, 0, 0)}
    roar = {'body': (-12, 0, 0), 'head': (-18, 0, 0), 'abdomen': (-24, 0, 0), 'fangL': (-28, 30, 0), 'fangR': (-28, -30, 0)}
    for i, k, s, a, b, c in legs8:
        if i == 1: put(rear, i, k, s, 70, 72, -30); put(spit, i, k, s, 22, 30, -34)
        elif i == 2: put(rear, i, k, s, 40, 52, -26); put(spit, i, k, s, 16, 30, -34)
        else: put(rear, i, k, s, yaws[i], 16, -16)
        put(curl, i, k, s, yaws[i] * .3, 70, -120, 60)
        put(roar, i, k, s, yaws[i] * (1.3 if i < 3 else .6), 56 if i < 3 else 20, -50 if i < 3 else -24)
    once(r, 'strike', .5, [(0, {}), (.34, rear), (.54, spit), (.74, spit), (1, {})], .54)
    once(r, 'awaken', .7, [(0, curl), (.26, shake(curl, 4, 1)), (.58, roar), (.78, shake(roar, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 4. Clot Golem


def fl_clot(m, f, i, j, A, C, s):
    """Congealed blood: glossy blotches with bright specular flecks, dark crust cracks, drips streaking down the sides."""
    if f == 'bottom': return -.8, None
    blot = hsh(i // 3 + 7 * (j // 3), j // 3, s) % 7
    d = -.8 if blot == 0 else .5 if blot == 1 else -.2 if blot == 2 else 0
    if blot == 1 and i % 3 == 0 and j % 3 == 0: return 1.8, None
    if min(A, C) >= 4 and vgap(i, j, s + 3, 5) < .45: return -1.9, None
    if f in SIDES and i % 4 == (s % 4) and j > C // 2: d -= .7
    return d, None


add_pattern('fl_clot', fl_clot, 'flesh')


def clot_golem():
    r = Rig('fiend_clot_golem', 1324)
    clot = Mat('clot', '7a1022', 'fl_clot', grain=.9)
    clotd = Mat('clotd', '4c0a18', 'fl_clot', grain=.9)
    clotl = Mat('clotl', 'a82038', 'fl_clot', grain=.9)
    bone = Mat('bone', 'e0d2b2', 'bone', ring=3)
    boned = Mat('boned', 'b0a082', 'bone', ring=3)
    heart = Mat('heart', 'ff2a5a', 'glow')
    eye = Mat('eye', 'ff5a6a', 'glow')
    cav, gap, tooth = '1c050c', '120208', 'efe4cc'

    def skull(F):
        F.px(1, 1, gap); F.px(F.w - 2, 1, gap); F.px(F.w // 2, F.h - 2, (boned, -1.2))
        for i in range(1, F.w - 1, 2): F.px(i, F.h - 1, gap)

    def cavity(F):
        c = F.w // 2
        F.rect(0, 0, F.w, F.h, cav)
        F.rect(0, 0, F.w, 1, (clotd, 0)); F.rect(0, F.h - 1, F.w, 1, (clotd, 0))
        for j in range(1, F.h - 1): F.px(0, j, (bone, -.4 if j % 2 else .3)); F.px(F.w - 1, j, (bone, -.4 if j % 2 else .3))
        for j in (2, 5): F.rect(1, j, F.w - 2, 1, (bone, -.5))
        for (i, j) in ((c - 1, 3), (c, 3), (c - 2, 4), (c - 1, 4), (c, 4), (c + 1, 4), (c - 1, 5), (c, 5)): F.px(i, j, heart)
        F.px(c - 1, 3, (heart, 1.2)); F.px(c, 6, (heart, -1)); F.px(c - 3, 4, (heart, -2)); F.px(c + 2, 4, (heart, -2))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 5, 12, 0))
        r.box('leg' + k, clotd, s * 5, 3, 0, 7, 9, 7)
        r.box('leg' + k, clot, s * 5, 0, -1, 8, 3, 9)
        r.box('leg' + k, bone, s * 5, 5, -4, 2, 2, 1)
    r.bone('body', (0, 12, 0))
    r.box('body', clotd, 0, 10, 0, 14, 5, 11)
    for x in (-5, 2): r.box('body', clot, x, 9, -5.5, 3, 2, 2)
    r.bone('chest', (0, 15, 0), 'body')
    r.box('chest', clot, 0, 15, 0, 17, 12, 12)
    r.box('chest', clotl, 0, 20, -6.5, 11, 8, 1, deco={'front': cavity})
    r.box('chest', clotd, 0, 18, 6.5, 13, 8, 1)
    r.box('chest', clot, 0, 27, 2, 13, 5, 9)
    r.box('chest', clotd, 0, 31, 3, 9, 3, 7)
    for x, y, z, w in ((-4, 30, 6.5, 3), (3, 32, 7, 3), (0, 25, 6.8, 3)):
        r.box('chest', bone, x, y, z, w, 3, 3, deco={'front': skull, 'back': skull, 'left': skull, 'right': skull})
    for i, (x, y, z) in enumerate(((-8, 24, -3), (8.5, 26, -2), (-8.5, 18, 3), (9, 20, 4))): r.box('chest', bone, x, y, z, 1, 4 + i % 2, 1)
    for s in (-1, 1):
        r.box('chest', clotl, s * 7, 25, -1, 5, 5, 6)
        for q in range(2): r.box('chest', bone, s * (6 + q * 2), 30, -2 + q, 1, 3 - q, 1)
    r.bone('head', (0, 31, -3), 'chest')

    def face(F):
        F.rect(0, 0, F.w, F.h, (boned, 0))
        F.px(1, 1, gap); F.px(F.w - 2, 1, gap); F.px(1, 1, eye); F.px(F.w - 2, 1, eye)
        F.px(0, 1, gap); F.px(F.w - 1, 1, gap); F.px(F.w // 2, 2, gap)
        for i in range(F.w): F.px(i, F.h - 1, tooth if i % 2 == 0 else gap)
    r.box('head', clotd, 0, 31, -3, 7, 6, 6, deco={'front': face})
    r.box('head', clot, 0, 36, -3, 7, 1, 6)
    for s in (-1, 1): r.box('head', bone, s * 3.5, 33, -3, 1, 3, 1)
    r.bone('jaw', (0, 32, -5), 'head')
    r.box('jaw', boned, 0, 30, -5.5, 5, 2, 4, deco={'top': lambda F: [F.px(i, 0, tooth) for i in range(0, F.w, 2)]})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 11.5, 29, 0), 'chest')
        r.box('arm' + k, clot, s * 11.5, 17, 0, 6, 13, 6)
        r.box('arm' + k, clotl, s * 11.5, 28, 0, 8, 3, 8)
        r.box('arm' + k, bone, s * 14.8, 24, -1, 1, 5, 1)
        r.bone('fore' + k, (s * 11.5, 17.5, 0), 'arm' + k)
        r.box('fore' + k, clotd, s * 11.5, 7, 0, 7, 11, 7)
        r.bone('fist' + k, (s * 11.5, 7.5, 0), 'fore' + k)
        r.box('fist' + k, clot, s * 11.5, 0, -.5, 9, 8, 9)
        r.box('fist' + k, clotl, s * 11.5, 6, -.5, 7, 2, 7)
        for dx in (-3, 0, 3): r.box('fist' + k, bone, s * 11.5 + dx, 1, -5.5, 2, 3, 1)
        for n, (dx, dz, ln) in enumerate(((-3, 2, 4), (2, -2, 3))):
            r.bone('drip%s%d' % (k, n), (s * 11.5 + dx, 6, dz), 'fist' + k)
            r.box('drip%s%d' % (k, n), clotl, s * 11.5 + dx, 2 - ln + 4, dz, 1, ln, 1)
    drips = ['drip%s%d' % (k, n) for k in 'LR' for n in (0, 1)]
    B = r.base
    B.update({'body': (6, 0, 0), 'chest': (14, 0, 0), 'head': (-4, 0, 0), 'jaw': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-10, 0, 6)); B['fore' + k] = (-14, 0, 0); B['fist' + k] = (6, 0, 0)
        B['leg' + k] = (-6, 0, 0)
    r.spring(drips, 2.6, .3, (1, 0, 1), 30)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 20)
    r.spring(['fistL', 'fistR'], 2.4, .35, (1, 0, 1), 22)
    loop(r, 'idle', 3.0, lambda t: merge(breathe(t, 1.5, 6), {'chest': (W(t, 2.5), W(t, 3, 1, .4), 0), 'jaw': (pos(t, 8, 2, .1), 0, 0)},
                                         sides('arm', (W(t, 3, 1, .2), 0, W(t, 2, 1, .4))), {n: (W(t, 8, 1, i * .2), 0, 0) for i, n in enumerate(drips)}))

    def lumber(t):
        p = stride(t, 14, .5, 18, 5)
        p.pop('shinL'); p.pop('shinR')
        p['chest'] = (W(t, 3, 2, .1), W(t, 8), W(t, -4))
        p['body'] = (0, W(t, -4), W(t, 4, 1, .25))
        p['head'] = (W(t, -3, 2, .2), W(t, -6), 0)
        p['armL'] = (W(t, 16, 1, .5), 0, 4)
        p['armR'] = (W(t, -16, 1, .5), 0, -4)
        p['foreL'] = (pos(t, 12, 1, .75), 0, 0)
        p['foreR'] = (pos(t, 12, 1, .25), 0, 0)
        return p
    loop(r, 'walk', 1.3, lumber)
    up = merge(sides('arm', (-168, 0, 16)), sides('fore', (-20, 0, 0)), sides('fist', (-30, 0, 0)), {'chest': (-18, 0, 0), 'head': (-14, 0, 0), 'jaw': (30, 0, 0), 'body': (-4, 0, 0)})
    slam = merge(sides('arm', (-44, 0, 6)), sides('fore', (-30, 0, 0)), sides('fist', (20, 0, 0)), {'chest': (22, 0, 0), 'head': (10, 0, 0), 'jaw': (-4, 0, 0), 'body': (8, 0, 0)})
    once(r, 'strike', .6, [(0, {}), (.36, up), (.55, slam), (.74, slam), (1, {})], .55)
    slump = merge({'chest': (34, 0, 0), 'head': (30, 0, 0), 'body': (14, 0, 0)}, sides('arm', (6, 0, 4)), sides('fore', (-6, 0, 0)))
    rise = merge({'chest': (-14, 0, 0), 'head': (-34, 0, 0), 'jaw': (40, 0, 0), 'body': (-4, 0, 0)}, sides('arm', (-110, 0, 40)), sides('fore', (-24, 0, 0)))
    once(r, 'awaken', .8, [(0, slump), (.26, shake(slump, 3, 1)), (.58, rise), (.78, shake(rise, -3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 5. Charnel Crow


def charnel_crow():
    r = Rig('fiend_charnel_crow', 1325)
    plume = Mat('plume', '34343e', 'fur', grain=1.2)
    plumed = Mat('plumed', '22222b', 'fur', grain=1.2)
    plumel = Mat('plumel', '55566a', 'fur', grain=1.0)
    skull = Mat('skull', 'd8d2c0', 'bone', ring=3)
    beak = Mat('beak', '2a2630', 'bone', ring=2)
    shroud = Mat('shroud', '8a8f99', 'tatter', rag=4, stain='2a2430')
    claw = Mat('claw', '3a343a', 'bone', ring=2)
    eye = Mat('eye', 'bfe6ff', 'glow')
    sock = '12101a'
    r.bone('hover', (0, 10, 34))
    r.bone('body', (0, 9, 0), 'hover')
    r.box('body', plume, 0, 6, .5, 6, 5, 10)
    r.box('body', plumed, 0, 5, 1, 4, 1, 7)
    r.box('body', plumel, 0, 11, 0, 4, 1, 5)
    r.bone('tail', (0, 8, 5), 'body')
    for n, (dx, ln, yy) in enumerate(((-2, 6, 0), (0, 8, 1), (2, 6, 0))):
        r.box('tail', plumed if n != 1 else plume, dx, 7 + yy - 1, 5 + ln / 2, 2, 1, ln)
    r.bone('scrap', (0, 7, 1), 'body')
    r.box('scrap', shroud, 0, 1, 0, 4, 6, 1)
    r.box('scrap', shroud, 1, 2, 3, 3, 5, 1)
    r.bone('neck', (0, 10, -4), 'body')
    r.box('neck', plume, 0, 9, -5, 4, 3, 3)
    for s in (-1, 1): r.box('neck', plumel, s * 2.5, 9, -4.5, 1, 3, 2)
    r.bone('head', (0, 11, -6), 'neck')

    def face(F):
        F.rect(0, 0, F.w, F.h, (skull, 0))
        F.px(0, 1, sock); F.px(1, 1, eye); F.px(F.w - 2, 1, eye); F.px(F.w - 1, 1, sock)
        F.px(0, 2, sock); F.px(F.w - 1, 2, sock); F.px(1, 2, (skull, -1.6)); F.px(F.w - 2, 2, (skull, -1.6))
        F.px(F.w // 2 - 1, 3, (skull, -1.3)); F.px(F.w // 2, 3, (skull, -1.3))
    r.box('head', skull, 0, 10, -8, 4, 4, 4, deco={'front': face, 'top': lambda F: [F.px(i, 0, (skull, -.8)) for i in range(0, F.w, 2)]})
    r.box('head', beak, 0, 10, -11.5, 2, 2, 4)
    r.box('head', beak, 0, 9.5, -12.5, 1, 2, 1)
    r.box('head', plumed, 0, 14, -7, 3, 1, 3)
    r.bone('jaw', (0, 10.5, -8), 'head')
    r.box('jaw', beak, 0, 9.5, -11, 2, 1, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('foot' + k, (s * 1.5, 6, 1), 'body')
        r.box('foot' + k, claw, s * 1.5, 2.5, 1, 1, 4, 1)
        for dx in (-1, 0, 1): r.box('foot' + k, claw, s * 1.5 + dx * .9, 1, -.5, 1, 2, 1)
        a, b, c = 'wing' + k, 'wing' + k + '2', 'wing' + k + '3'
        r.bone(a, (s * 2.5, 11, 0), 'body')
        r.box(a, plume, s * 5.5, 10, 0, 6, 2, 6)
        for n in range(3): r.box(a, plumed, s * (4 + n * 2), 10, 4.5 + n * .5, 2, 1, 3 + n)
        r.bone(b, (s * 8.5, 11, 0), a)
        r.box(b, plume, s * 12, 10.5, .5, 7, 1, 6)
        for n, ln in enumerate((8, 9, 8, 7)): r.box(b, plumed if n % 2 else plume, s * (9.5 + n * 2), 10.5, 3.5 + ln / 2, 2, 1, ln)
        r.bone(c, (s * 15.5, 11, 0), b)
        for n, (ln, dz) in enumerate(((8, 0), (10, -1), (9, -2))): r.box(c, plumed if n != 1 else plume, s * (17 + n * 2), 10.5, dz + ln / 2 + 1, 2, 1, ln)
        r.box(c, plumel, s * 17, 10.5, -1.5, 3, 1, 2)
    B = r.base
    B.update({'head': (-6, 0, 0), 'body': (8, 0, 0), 'tail': (-10, 0, 0), 'neck': (12, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, 14, 14)); B['wing' + k + '2'] = mirror(s, (0, 12, 8)); B['wing' + k + '3'] = mirror(s, (0, 0, -12))
        B['foot' + k] = (-24, 0, 0)
    r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2'], 3.6, .3, (0, 1, 1), 24)
    r.spring(['scrap', 'tail'], 2.6, .3, (1, 0, 1), 35)
    r.spring(['jaw'], 3.5, .3, (1, 0, 0), 22)

    def flap(t, amp=1.):
        u = t % 1
        f = math.cos(math.pi * u / .4) if u < .4 else -math.cos(math.pi * (u - .4) / .6)
        p = {'hover': (-2.6 * f * amp, 0, 0), 'body': (2 * f * amp, 0, 0), 'tail': (-3 * f * amp, 0, 0), 'head': (-2 * f * amp, 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -7 * f * amp, 34 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 0, 20 * f * amp))
            p['wing' + k + '3'] = mirror(s, (0, 0, 14 * math.cos(math.pi * ((u - .1) % 1)) * amp * .5))
        return p
    loop(r, 'idle', .8, lambda t: merge(flap(t, .9), {'head': (0, W(t, 12), 0), 'jaw': (pos(t, 8, 2, .2), 0, 0)}))
    loop(r, 'walk', .55, lambda t: merge(flap(t, 1.2), {'body': (22, 0, 0), 'head': (-16, 0, 0), 'neck': (6, 0, 0)}))
    rise = merge(flap(0., 1.3), {'body': (-18, 0, 0), 'head': (16, 0, 0), 'jaw': (30, 0, 0)})
    dive = merge(flap(.4, 1.1), {'body': (46, 0, 0), 'head': (-34, 0, 0), 'jaw': (36, 0, 0)}, sides('foot', (-80, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.32, rise), (.52, dive), (.72, merge(dive, {'jaw': (-6, 0, 0)})), (1, {})], .52)
    hang = merge({'body': (150, 0, 0), 'head': (-30, 0, 0)}, sides('wing', (0, -80, -34)), {'wingL2': (0, -64, 0), 'wingR2': (0, 64, 0)})
    caw = merge(flap(.1, 1.3), {'body': (-14, 0, 0), 'head': (-30, 0, 0), 'jaw': (44, 0, 0)})
    once(r, 'awaken', .7, [(0, hang), (.3, hang), (.55, caw), (.75, merge(flap(.5, 1.2), {'jaw': (30, 0, 0)})), (1, {})])
    return r


# ---------------------------------------------------------------- 6. Pit Butcher


def pit_butcher():
    r = Rig('fiend_pit_butcher', 1326)
    flesh = Mat('flesh', '8f939b', 'skin', stain='4a1018')
    fleshd = Mat('fleshd', '6a6e78', 'skin', stain='4a1018')
    apron = Mat('apron', '6a4a34', 'leather', stain='3a0810', dirt='2a0a0c')
    sack = Mat('sack', 'b49a74', 'tatter', rag=2, stain='5a1a14')
    sackd = Mat('sackd', '8a7452', 'tatter', rag=2)
    boot = Mat('boot', '2a2024', 'leather')
    steel = Mat('steel', '9aa0aa', 'metal', stain='5a0c14')
    steeld = Mat('steeld', '5a606c', 'metal')
    chain = Mat('chain', '70767f', 'chain')
    thread = Mat('thread', '241a1c', 'cloth')
    eye = Mat('eye', 'bfe6ff', 'glow')
    hole, blood = '0c0a0e', '7a0a18'
    bloodm = Mat('bloodm', '7a0a18', 'plain')

    def hood(F):
        F.rect(0, 0, F.w, F.h, (sack, 0))
        F.rect(1, 2, 2, 2, hole); F.rect(F.w - 3, 2, 2, 2, hole)
        F.px(2, 3, eye); F.px(F.w - 3, 3, eye)
        for i in range(0, F.w, 2): F.px(i, 6, thread)
        for j in range(5, 8): F.px(F.w // 2, j, thread)
        F.px(0, 4, blood); F.px(0, 5, blood); F.px(F.w - 1, 1, blood)

    def apron_f(F):
        for j in range(F.h):
            for i in range(F.w):
                if hsh(i, j, 5) % 13 == 0: F.px(i, j, blood)
        for i in (1, 3, 5, 8):
            for j in range(F.h - 5 + i % 3, F.h): F.px(i, j, (bloodm, -.6 * (j % 2)))
        for i in range(F.w): F.px(i, 0, (thread, 0))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 4, 13, 0))
        r.box('leg' + k, fleshd, s * 4, 7, 0, 5, 6, 5)
        r.bone('shin' + k, (s * 4, 7, 0), 'leg' + k)
        r.box('shin' + k, boot, s * 4, 2, 0, 6, 5, 6)
        r.box('shin' + k, boot, s * 4, 0, -1, 6, 2, 8)
    r.bone('body', (0, 14, 0))
    r.box('body', fleshd, 0, 12, 0, 11, 4, 8)
    r.box('body', thread, 0, 13.5, -.2, 13, 1, 9)
    r.box('body', fleshd, 0, 14, 0, 13, 8, 10)
    r.box('body', apron, 0, 8, -5.5, 10, 12, 1, deco={'front': apron_f})
    r.box('body', apron, 0, 8, -5.8, 10, 1, 1)
    for n, x in enumerate((-5, -1, 4)):
        r.bone('bhook%d' % n, (x, 13, -5.5), 'body')
        r.box('bhook%d' % n, steeld, x, 8, -5.8, 1, 5, 1)
        r.box('bhook%d' % n, steeld, x, 7, -6.5, 1, 1, 2)
    r.bone('chest', (0, 22, 0), 'body')
    r.box('chest', flesh, 0, 22, 0, 15, 9, 10)
    r.box('chest', apron, 0, 24, -5.5, 9, 6, 1)
    r.box('chest', fleshd, 0, 29, 1, 17, 3, 9)
    r.bone('head', (0, 31, -1), 'chest')
    r.box('head', sack, 0, 31, -1, 8, 8, 8, deco={'front': hood, 'left': lambda F: [F.px(i, 5, thread) for i in range(0, F.w, 2)],
                                                  'right': lambda F: [F.px(i, 5, thread) for i in range(1, F.w, 2)]})
    r.box('head', sackd, 0, 39, 0, 4, 2, 4)
    r.box('head', sackd, 2, 41, .5, 2, 1, 2)
    r.bone('knot', (0, 39, 2), 'head')
    r.box('knot', sackd, 0, 36, 4, 3, 4, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 9.5, 30, 0), 'chest')
        r.box('arm' + k, flesh, s * 9.5, 21, 0, 5, 10, 5)
        r.box('arm' + k, apron, s * 9.5, 28, 0, 6, 2, 6)
        r.bone('fore' + k, (s * 9.5, 21.5, 0), 'arm' + k)
        r.box('fore' + k, fleshd, s * 9.5, 14, 0, 5, 8, 5)
        r.box('fore' + k, apron, s * 9.5, 14, 0, 6, 2, 6)
        r.bone('hand' + k, (s * 9.5, 14.5, 0), 'fore' + k)
        r.box('hand' + k, flesh, s * 9.5, 10, 0, 4, 4, 4)
    # right hand: cleaver
    r.bone('cleaver', (-9.5, 11, 0), 'handR')
    r.box('cleaver', apron, -9.5, 9, 0, 1, 5, 1)
    r.box('cleaver', steel, -9.5, 0, -2, 1, 9, 7, deco={'left': lambda F: [F.px(i, F.h - 1, (steel, 1.6)) for i in range(F.w)],
                                                          'right': lambda F: [F.px(i, F.h - 1, (steel, 1.6)) for i in range(F.w)]})
    r.box('cleaver', steeld, -9.5, 8, -2, 1, 1, 7)
    # left hand: meat hook on a chain
    prev = 'handL'
    for n in range(3):
        b = 'chain%d' % n
        r.bone(b, (9.5, 11 - n * 4, 0), prev)
        r.box(b, chain, 9.5, 7 - n * 4, 0, 1, 4, 1)
        prev = b
    r.box(prev, steel, 9.5, -2, 0, 1, 4, 1)
    r.box(prev, steel, 9.5, -3, 1, 1, 1, 3)
    r.box(prev, steel, 9.5, -2, 3, 1, 2, 1)
    chainb = ['chain0', 'chain1', 'chain2']
    B = r.base
    B.update({'body': (4, 0, 0), 'chest': (10, 0, 0), 'head': (-10, 0, 0), 'knot': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-14, 0, 10)); B['fore' + k] = (-24, 0, 0); B['hand' + k] = (-6, 0, 0)
    B['cleaver'] = (-20, 0, 0)
    r.spring(chainb + ['bhook0', 'bhook1', 'bhook2'], 2.2, .3, (1, 0, 1), 40)
    r.spring(['knot'], 2.6, .3, (1, 0, 1), 30)
    r.spring(['cleaver'], 3, .35, (1, 0, 1), 12)
    hk = lambda t, a: {n: (W(t, a, 1, i * .12), 0, W(t, a * .6, 1, .3 + i * .1)) for i, n in enumerate(chainb)}
    loop(r, 'idle', 3.0, lambda t: merge(breathe(t, 1.6, 6), {'chest': (W(t, 2.5), W(t, 3, 1, .4), 0), 'body': (W(t, 1), 0, 0)},
                                         sides('arm', (W(t, 3, 1, .2), 0, 0)), hk(t, 5),
                                         {'bhook%d' % n: (W(t, 5, 1, n * .2), 0, W(t, 4, 1, n * .3)) for n in range(3)}))

    def heavy(t):
        p = stride(t, 18, .55, 22, 5)
        p['body'] = (0, W(t, -5), W(t, 5, 1, .25))
        p['chest'] = (W(t, 3, 2, .1), W(t, 8), W(t, -4))
        p['head'] = (W(t, -3, 2, .2), W(t, -7), 0)
        return merge(p, hk(t, 10), {'knot': (W(t, 8, 2), 0, 0), 'bhook0': (W(t, 12, 2), 0, 0), 'bhook1': (W(t, 12, 2, .3), 0, 0), 'bhook2': (W(t, 12, 2, .6), 0, 0)})
    loop(r, 'walk', 1.0, heavy)
    wind = {'chest': (-16, 16, 0), 'head': (-8, -10, 0), 'body': (-6, 0, 0), 'armR': (-175, 0, -14), 'foreR': (-40, 0, 0), 'handR': (-20, 0, 0), 'cleaver': (-20, 0, 0),
            'armL': (-50, 0, 30), 'foreL': (-30, 0, 0), 'legL': (-12, 0, 0), 'legR': (10, 0, 0), 'chain0': (-30, 0, 0)}
    chop = {'chest': (26, -18, 0), 'head': (12, 10, 0), 'body': (10, 0, 0), 'armR': (-50, 0, 6), 'foreR': (-20, 0, 0), 'handR': (20, 0, 0), 'cleaver': (50, 0, 0),
            'armL': (-80, 0, -20), 'foreL': (-20, 0, 0), 'legL': (-24, 0, 0), 'legR': (16, 0, 0), 'chain0': (30, 0, 0), 'chain1': (30, 0, 0)}
    once(r, 'strike', .6, [(0, {}), (.4, wind), (.56, chop), (.76, chop), (1, {})], .56)
    slump = merge({'chest': (30, 0, 0), 'head': (36, 0, 0), 'body': (10, 0, 0)}, sides('arm', (6, 0, 6)), sides('fore', (-10, 0, 0)))
    roar = merge({'chest': (-16, 0, 0), 'head': (-28, 0, 0), 'body': (-6, 0, 0), 'armR': (-150, 0, -30), 'foreR': (-30, 0, 0), 'armL': (-70, 0, 40), 'foreL': (-40, 0, 0)})
    once(r, 'awaken', .8, [(0, slump), (.26, shake(slump, 3, 1)), (.58, roar), (.78, shake(roar, -3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 7. Lantern Angler


def fl_pale(m, f, i, j, A, C, s):
    """Translucent deep-water flesh: faint ribs and organ shadows seen through pale skin, photophore flecks."""
    if f == 'bottom': return -.5, None
    k = j if f in ('top', 'left', 'right') and False else i
    d = 0
    if f in SIDES and C >= 4 and (i + s) % 4 == 0: d -= .8
    if hsh(i // 2, j // 2, s) % 7 == 0: d -= .6
    if hsh(i, j, s + 1) % 67 == 0: return 0, lit('9fc0ff')
    if f == 'top' and i % 3 == 1: d -= .5
    return d, None


add_pattern('fl_pale', fl_pale, 'skin')


def lantern_angler():
    r = Rig('fiend_lantern_angler', 1327)
    pale = Mat('pale', 'cddcf4', 'fl_pale', grain=.7)
    paled = Mat('paled', '98acd2', 'fl_pale', grain=.7)
    fin = Mat('fin', '9fb4e0', 'membrane')
    ray = Mat('ray', 'dce8ff', 'bone', ring=2)
    tooth = Mat('tooth', 'f4f8ff', 'bone', ring=2)
    stalk = Mat('stalk', '5a6a90', 'hide')
    lure = Mat('lure', 'cfe6ff', 'glow')
    lured = Mat('lured', '8fb4ff', 'glow')
    eye = Mat('eye', 'e8f4ff', 'glow')
    deep, gum = '0e1226', '3a2a52'
    r.bone('hover', (0, 12, 34))
    r.bone('body', (0, 11, 3), 'hover')
    r.box('body', pale, 0, 6, 3, 10, 10, 11)
    r.box('body', paled, 0, 5, 3, 7, 1, 9)
    r.box('body', pale, 0, 8, 10, 8, 6, 2)
    r.bone('dorsal', (0, 16, 3), 'body')
    r.box('dorsal', fin, 0, 16, 5, 1, 5, 8)
    for z in (2, 5, 8): r.box('dorsal', ray, 0, 16, z, 1, 6, 1)
    r.bone('tail', (0, 12, 10), 'body')
    r.box('tail', pale, 0, 8, 12, 5, 7, 5)
    r.bone('tail2', (0, 12, 15), 'tail')
    r.box('tail2', paled, 0, 9, 16.5, 3, 5, 3)
    r.box('tail2', fin, 0, 5, 19, 1, 12, 5)
    for dy in (6, 9, 12): r.box('tail2', ray, 0, dy, 19.5, 1, 1, 5)
    # head: gaping jaw with needle teeth
    r.bone('head', (0, 12, -3), 'body')

    def mouth(F):
        F.rect(0, 0, F.w, F.h, deep)
        F.rect(0, 0, F.w, 1, (pale, 0))
        for i in range(0, F.w, 2): F.px(i, 1, tooth); F.px(i, 2, tooth) if i % 4 == 0 else None
    r.box('head', pale, 0, 8, -9, 10, 5, 7, deco={'front': mouth})
    r.box('head', paled, 0, 12, -8, 8, 2, 5)
    for s in (-1, 1):
        r.box('head', eye, s * 5.2, 10, -6, 1, 2, 2)
        for n in range(4): r.box('head', tooth, s * 4.5, 6, -11 + n * 1.5, 1, 2, 1)
    for n in range(4): r.box('head', tooth, -1.5 + n, 6, -10.5, 1, 2, 1)
    r.bone('jaw', (0, 8, -4), 'head')
    r.box('jaw', paled, 0, 4, -8, 9, 3, 9, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, deep), [F.px(i, 0, tooth) for i in range(F.w)], [F.px(i, F.h - 1, tooth) for i in range(F.w)])})
    for s in (-1, 1):
        for n in range(4): r.box('jaw', tooth, s * 4, 7, -11.5 + n * 2, 1, 3, 1)
    for n in range(3): r.box('jaw', tooth, -1 + n, 7, -12.5, 1, 3, 1)
    # the lure
    prev, base = 'head', (0, 13, -7)
    segs = [(0, 15, -6), (0, 19, -7), (0, 22, -10)]
    for n in range(3):
        b = 'stalk%d' % n
        r.bone(b, (0, 13 + n * 4, -6 - n * 1.5), prev)
        r.box(b, stalk, 0, 13 + n * 4, -6 - n * 1.5, 1, 5, 1)
        prev = b
    r.bone('lure', (0, 24, -9), 'stalk2')
    r.box('lure', lure, 0, 22, -10.5, 3, 3, 3)
    r.box('lure', lured, 0, 25, -10, 1, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('fin' + k, (s * 5, 10, 2), 'body')
        r.box('fin' + k, fin, s * 8.5, 9.5, 2.5, 6, 1, 6)
        r.box('fin' + k, ray, s * 8, 10, 2, 5, 1, 1)
        r.box('fin' + k, ray, s * 8, 10, 4.5, 5, 1, 1)
        r.bone('fin2' + k, (s * 5, 6, 8), 'body')
        r.box('fin2' + k, fin, s * 7, 6, 9, 3, 1, 4)
    B = r.base
    B.update({'head': (6, 0, 0), 'jaw': (8, 0, 0), 'dorsal': (0, 0, 0), 'tail': (4, 0, 0), 'stalk0': (-18, 0, 0), 'stalk1': (-28, 0, 0), 'stalk2': (-34, 0, 0), 'lure': (30, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')): B['fin' + k] = mirror(s, (0, 0, 10)); B['fin2' + k] = mirror(s, (0, 0, 14))
    r.spring(['stalk0', 'stalk1', 'stalk2', 'lure'], 2.0, .25, (1, 0, 1), 40)
    r.spring(['tail', 'tail2', 'dorsal'], 1.8, .3, (1, 1, 0), 30)
    r.spring(['jaw'], 3, .3, (1, 0, 0), 25)

    def swim(t, a=1., sp=1):
        p = {'hover': (W(t, 3 * a, sp), 0, 0), 'body': (W(t, 3 * a, sp, .25), W(t, 5 * a, sp, .1), 0), 'tail': (0, W(t, 14 * a, sp, -.15), 0), 'tail2': (0, W(t, 22 * a, sp, -.3), 0),
             'dorsal': (0, W(t, 6 * a, sp, -.1), W(t, 4 * a, sp))}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['fin' + k] = mirror(s, (0, W(t, 6 * a, sp, .2), W(t, 24 * a, sp, .1)))
            p['fin2' + k] = mirror(s, (0, 0, W(t, 14 * a, sp, .35)))
        return p
    loop(r, 'idle', 2.4, lambda t: merge(swim(t), {'head': (W(t, 3, 1, .2), W(t, 8, 1, .5), 0), 'jaw': (pos(t, 10, 2, .1), 0, 0),
                                                    'stalk0': (W(t, 6, 1, .1), W(t, 6, 1, .4), 0), 'stalk1': (W(t, 8, 1, .2), W(t, 8, 1, .5), 0)}))
    loop(r, 'walk', .7, lambda t: merge(swim(t, 1.4, 2), {'body': (14, 0, 0), 'head': (-8, 0, 0), 'jaw': (pos(t, 8, 2), 0, 0)}))
    rear = {'hover': (-8, 0, 0), 'body': (-14, 0, 0), 'head': (-8, 0, 0), 'jaw': (44, 0, 0), 'tail': (16, 0, 0), 'stalk0': (24, 0, 0), 'stalk1': (30, 0, 0)}
    rear.update(sides('fin', (0, 0, 46)))
    snap = {'hover': (6, 0, 0), 'body': (14, 0, 0), 'head': (8, 0, 0), 'jaw': (-14, 0, 0), 'tail': (-10, 0, 0), 'stalk0': (-24, 0, 0), 'stalk1': (-20, 0, 0)}
    snap.update(sides('fin', (0, 0, -6)))
    once(r, 'strike', .5, [(0, {}), (.34, rear), (.54, snap), (.74, merge(snap, {'jaw': (10, 0, 0)})), (1, {})], .54)
    curl = {'body': (6, 0, 0), 'tail': (0, 50, 0), 'tail2': (0, 55, 0), 'head': (12, 0, 0), 'jaw': (0, 0, 0), 'stalk0': (40, 0, 0), 'stalk1': (30, 0, 0)}
    open_ = {'body': (-12, 0, 0), 'head': (-16, 0, 0), 'jaw': (50, 0, 0), 'tail': (10, 0, 0), 'stalk0': (-30, 0, 0), 'stalk1': (-22, 0, 0)}
    open_.update(sides('fin', (0, 0, 50)))
    once(r, 'awaken', .7, [(0, curl), (.26, shake(curl, 5, 1)), (.58, open_), (.78, shake(open_, -4, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 8. Echo Wretch


def echo_wretch():
    r = Rig('fiend_echo_wretch', 1328)
    skin = Mat('skin', 'c6d2e8', 'skin', stain='5a6a90', dirt='5a6a90')
    skind = Mat('skind', '9aabcc', 'skin', stain='4a5a80')
    ear = Mat('ear', 'b4c4e4', 'membrane')
    eard = Mat('eard', '8498c4', 'membrane')
    claw = Mat('claw', '3a4058', 'bone', ring=2)
    bone = Mat('bone', 'e8eef8', 'bone', ring=3)
    vein = Mat('vein', '8fb4ff', 'glow')
    sacm = Mat('sacm', 'a8c0f0', 'skin')
    gap, deep, tooth = '161a30', '0c1022', 'eef4ff'

    def veins(F, off=0):
        for j in range(1, F.h - 1):
            i = (off + j * 2 // 3) % max(1, F.w)
            if j % 3 != 1: F.px(i, j, (vein, -1 if j % 2 else .2))

    def ribs(F):
        for j in range(1, F.h - 1, 2):
            for i in range(1, F.w - 1): F.px(i, j, (skind, -.8))
        F.px(1, 2, vein); F.px(F.w - 2, 4, vein); F.px(F.w // 2, 6, vein)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * 3, 14, 1))
        r.box('leg' + k, skin, s * 3, 8, .5, 3, 6, 4)
        r.bone('shin' + k, (s * 3, 8.5, 2), 'leg' + k)
        r.box('shin' + k, skind, s * 3, 2, 2.5, 2, 6, 3)
        r.box('shin' + k, skind, s * 3, 0, 1, 3, 2, 6)
        for dx in (-1, 1): r.box('shin' + k, claw, s * 3 + dx, 0, -2.5, 1, 1, 1)
    r.bone('body', (0, 14, 2))
    r.box('body', skind, 0, 11, 2, 7, 5, 5)
    r.box('body', ear, 0, 7, -.8, 5, 6, 1)
    r.bone('chest', (0, 16, 2), 'body')
    r.box('chest', skin, 0, 16, 1, 9, 9, 6, deco={'front': ribs, 'back': lambda F: veins(F, 1)})
    for n in range(5): r.box('chest', bone, 0, 17 + n * 1.7, 4.5 + (n % 2) * .5, 1, 1, 1)
    r.box('chest', skind, 0, 24, 1.5, 11, 2, 7)
    r.bone('head', (0, 25, -3), 'chest')

    def face(F):
        F.rect(0, 0, F.w, F.h, (skin, 0))
        F.rect(0, 0, F.w, 1, (skind, 0))
        F.px(1, 2, (skind, -1.2)); F.px(F.w - 2, 2, (skind, -1.2))
        F.px(0, 2, (skind, -.6)); F.px(F.w - 1, 2, (skind, -.6))
        F.px(F.w // 2 - 1, 3, gap); F.px(F.w // 2, 3, gap)
        for i in (1, 4): F.px(i, 1, vein)
        F.px(2, 1, (vein, -1)); F.px(3, 1, (vein, -1))
    r.box('head', skin, 0, 25, -3, 6, 5, 6, deco={'front': face, 'top': lambda F: [F.px(F.w // 2, j, vein) for j in range(F.h)]})
    for s in (-1, 1): r.box('head', skind, s * 2.5, 30, -2, 1, 1, 3)
    r.bone('jaw', (0, 26, -5), 'head')

    def gape(F):
        F.rect(0, 0, F.w, F.h, deep)
        for i in range(0, F.w, 2): F.px(i, 0, tooth)
    r.box('jaw', skind, 0, 23, -4.5, 6, 3, 5, deco={'top': gape, 'front': lambda F: [F.px(i, 0, tooth) for i in range(0, F.w, 2)]})
    r.box('jaw', bone, 0, 22, -7, 4, 1, 1)
    r.bone('sac', (0, 24, -5), 'jaw')
    r.box('sac', sacm, 0, 19, -5, 5, 4, 3, deco={'front': lambda F: veins(F, 1), 'left': lambda F: veins(F, 0), 'right': lambda F: veins(F, 2)})
    for s, k in ((-1, 'R'), (1, 'L')):
        for n, (z, dy, lh) in enumerate(((-5, 0, 6), (-2.5, 1, 7), (0, 0, 6), (2.5, -1, 5))):
            b = 'ear%s%d' % (k, n)
            r.bone(b, (s * 3, 27, z), 'head')
            def flap(F):
                for j in range(F.h):
                    for i in range(F.w):
                        c = min(i, F.w - 1 - i)
                        if (F.h - 1 - j) + c < 2: F.px(i, j, None)
                for i in range(1, F.w - 1, 2): F.px(i, 1 + (i % 2), vein)
            r.box(b, ear if n % 2 == 0 else eard, s * 6.5, 26.5 + dy, z, 7, lh + 2, 1, deco={'front': flap, 'back': flap})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 5.5, 24, 1), 'chest')
        r.box('arm' + k, skin, s * 5.5, 14, 1, 3, 10, 3, deco={'front': lambda F: veins(F, 0), 'back': lambda F: veins(F, 1)})
        r.box('arm' + k, skind, s * 5.5, 22, 1, 4, 3, 4)
        r.bone('fore' + k, (s * 5.5, 14.5, 1), 'arm' + k)
        r.box('fore' + k, skind, s * 5.5, 3, 1, 3, 12, 3, deco={'front': lambda F: [F.px(0, j, (vein, -1)) for j in range(1, F.h, 3)]})
        r.bone('hand' + k, (s * 5.5, 3.5, 1), 'fore' + k)
        r.box('hand' + k, skin, s * 5.5, 0, .5, 4, 4, 4)
        for dx in (-1.5, 0, 1.5):
            r.box('hand' + k, claw, s * 5.5 + dx, 0, -2.5, 1, 2, 3)
            r.box('hand' + k, claw, s * 5.5 + dx, -1, -3, 1, 1, 1)
    B = r.base
    B.update({'body': (12, 0, 0), 'chest': (22, 0, 0), 'head': (-14, 0, 0), 'jaw': (6, 0, 0), 'sac': (-4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-26, 0, 0); B['shin' + k] = (44, 0, 0)
        B['arm' + k] = mirror(s, (-8, 0, 8)); B['fore' + k] = (-4, 0, 0); B['hand' + k] = (10, 0, 0)
        for n, f in enumerate((-30, -10, 14, 32)): B['ear%s%d' % (k, n)] = mirror(s, (0, f * 1.2, 6))
    ears = ['ear%s%d' % (k, n) for k in 'LR' for n in range(4)]
    r.spring(ears, 3.4, .25, (0, 1, 1), 22)
    r.spring(['jaw', 'sac'], 3, .3, (1, 0, 0), 20)
    r.spring(['handL', 'handR'], 2.8, .35, (1, 0, 1), 18)

    def listen(t):
        tw = wave(t, 1, .55) > .7
        p = merge(breathe(t, 1.6, 8), {'chest': (W(t, 2), W(t, 4, 1, .3), 0), 'sac': (-pos(t, 14, 2, .1), 0, 0), 'jaw': (pos(t, 5, 2, .3), 0, 0)}, sides('arm', (W(t, 3, 1, .2), 0, 0)))
        for k in 'LR':
            for n in range(4): p['ear%s%d' % (k, n)] = mirror(1 if k == 'L' else -1, (0, W(t, 5, 2, .15 * n), W(t, 4 + 6 * tw, 3, .1 * n)))
        return p
    loop(r, 'idle', 2.6, listen)

    def knuckle(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            o = .5 - ph
            p['arm' + k] = (W(t, -34, 1, ph) - 4, 0, 0)
            p['fore' + k] = (-pos(t, 24, 1, ph + .25), 0, 0)
            p['leg' + k] = (W(t, 24, 1, o), 0, 0)
            p['shin' + k] = (pos(t, 36, 1, o - .25), 0, 0)
        p.update({'body': (W(t, -3, 2), W(t, -5), W(t, 4, 1, .25)), 'chest': (W(t, 3, 2, .1), W(t, 7), 0), 'head': (W(t, -4, 2, .2), W(t, -5), 0),
                  'sac': (W(t, 8, 2), 0, 0)})
        for k in 'LR':
            for n in range(4): p['ear%s%d' % (k, n)] = mirror(1 if k == 'L' else -1, (0, W(t, 10, 2, .1 * n), W(t, 8, 2, .1 * n)))
        return p
    loop(r, 'walk', .7, knuckle)
    rear = merge({'body': (-8, 0, 0), 'chest': (-20, 0, 0), 'head': (-14, 0, 0), 'jaw': (40, 0, 0), 'sac': (-30, 0, 0)}, sides('arm', (-160, 0, 40)), sides('fore', (-30, 0, 0)), sides('hand', (30, 0, 0)),
                 sides('leg', (-12, 0, 0)))
    flare = {f'ear{k}{n}': mirror(1 if k == 'L' else -1, (0, (-30, -10, 14, 32)[n] * 1.5, 40)) for k in 'LR' for n in range(4)}
    slam = merge({'body': (10, 0, 0), 'chest': (20, 0, 0), 'head': (8, 0, 0), 'jaw': (-8, 0, 0)}, sides('arm', (-40, 0, 10)), sides('fore', (-30, 0, 0)), sides('hand', (-20, 0, 0)))
    once(r, 'strike', .5, [(0, {}), (.34, merge(rear, flare)), (.54, slam), (.74, slam), (1, {})], .54)
    huddle = merge({'chest': (30, 0, 0), 'head': (20, 0, 0), 'body': (16, 0, 0)}, sides('arm', (10, 0, -30)), sides('fore', (-60, 0, 0)), sides('leg', (-40, 0, 0)), sides('shin', (60, 0, 0)),
                   {f'ear{k}{n}': mirror(1 if k == 'L' else -1, (0, 0, -30)) for k in 'LR' for n in range(4)})
    scream = merge({'chest': (-16, 0, 0), 'head': (-36, 0, 0), 'jaw': (46, 0, 0), 'sac': (-36, 0, 0)}, sides('arm', (-120, 0, 50)), sides('fore', (-20, 0, 0)), flare)
    once(r, 'awaken', .7, [(0, huddle), (.26, shake(huddle, 5)), (.58, scream), (.78, shake(scream, -4, 2)), (1, {})])
    return r


#@@NEXT@@

RIGS = [gore_crawler, sinew_flayer, vein_spinner, clot_golem, charnel_crow, pit_butcher, lantern_angler, echo_wretch]
NAMES = ["Gore Crawler", "Sinew Flayer", "Vein Spinner", "Clot Golem", "Charnel Crow", "Pit Butcher", "Lantern Angler", "Echo Wretch"]

if __name__ == '__main__':
    main(sys.modules[__name__])
