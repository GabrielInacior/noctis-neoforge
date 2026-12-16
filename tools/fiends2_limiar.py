"""The Limiar's own creatures (docs/LIMIAR.md): Mirror Double, Ferryman Wraith, Mist Weaver, Lantern Moth and Silver Stag.

    python tools/fiends2_limiar.py [id ...]
    python tools/fiends2_limiar.py --review DIR [id ...]
    python tools/fiends2_limiar.py --size [id ...]
    python tools/fiends2_limiar.py --lineup PNG [id ...]

Same contract as tools/bosses.py: box UV on 256x256, bone pivots only, linear baked keys; the idle clip carries each rig's
base pose. Palette: twilight blue, violet and silver with a pale green or white glow; nothing here is a recolour of another
rig. Seeds 1400-1409.
"""
import math, sys
from fiends2_common import *
from fiends2_common import main, add_pattern


# ---------------------------------------------------------------- 1. Mirror Double

def mirror_double():
    """A player-sized figure of looking glass: a head, a trunk, two arms and two legs in the exact proportions of the person it
    copies, each limb a different facet of silver-violet glass, a blank mirror for a face, a cracked mirror plate on the chest,
    shard spikes at the shoulders and back, one arm ending in a long shard blade and loose shards circling it."""
    r = Rig('fiend_mirror_double', 1400)
    glass = Mat('mglass', 'a8a8d8', 'glass')
    glassd = Mat('mglassd', '6a68a4', 'glass')
    glassl = Mat('mglassl', 'dedcf8', 'glass')
    frame = Mat('mframe', '2c2a52', 'metal')
    silver = Mat('msilver', 'a4a6c6', 'metal')
    core = Mat('mcore', 'f4f6ff', 'glow')
    void = '14122e'

    legs(r, 2, glassd, glass, w=4, d=4, top=12, l1=6, foot=frame)
    r.bone('body', (0, 12, 0))
    r.box('body', silver, 0, 11.4, 0, 9, 2, 5)                  # a belt of silver where the trunk meets the hips
    r.bone('chest', (0, 13, 0), 'body')

    def trunk(F):
        F.rect(0, 0, F.w, F.h, (glassd, .1))
        for k in range(F.h): F.px(F.w - 1 - k, k, (glassl, .2)) if 0 <= F.w - 1 - k < F.w else None      # one long reflection across the flank
    r.box('chest', glass, 0, 12, 0, 8, 12, 4, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, (glassd, .2)), 'left': trunk, 'right': trunk, 'back': trunk})

    def plate(F):                                       # the cracked mirror plate: a bright pane with a dark crack and one lost piece
        F.rect(0, 0, F.w, F.h, (glassl, .5))
        for k in range(F.h): F.px(k % F.w, k, (core, 0)) if k % 4 != 3 else None
        for x, y in ((4, 0), (3, 1), (3, 2), (2, 3), (3, 4), (4, 5), (4, 6), (5, 7), (5, 8)): F.px(x, y, void)
        for x, y in ((2, 3), (1, 4), (0, 4)): F.px(x, y, void)
        for x, y in ((5, 2), (6, 2), (6, 3)): F.px(x, y, void)
        for x, y in ((5, 6), (6, 6), (6, 7)): F.px(x, y, (glassd, -.6))
    r.box('chest', frame, 0, 13, -2.5, 8, 10, 1)
    r.box('chest', glassl, 0, 14, -3.5, 6, 8, 1, deco={'front': plate, 'back': lambda F: F.rect(0, 0, F.w, F.h, glassd)})
    r.box('chest', frame, 0, 22.5, 0, 12, 2, 6)         # shoulder yoke
    r.bone('head', (0, 24, 0), 'chest')

    def face(F):                                        # a blank mirror: bright diagonal, a crack running in from the left
        F.rect(0, 0, F.w, F.h, (glassl, .5))
        F.rect(0, 0, F.w, 1, (glass, -.4)); F.rect(0, 0, 1, F.h, (glass, -.4)); F.rect(F.w - 1, 0, 1, F.h, (glassd, -.2)); F.rect(0, F.h - 1, F.w, 1, (glassd, -.2))
        for k in range(1, F.h - 1): F.px(F.w - 1 - k, k, core)
        for x, y in ((1, 2), (2, 3), (2, 4), (3, 5)): F.px(x, y, void)
    side = lambda F: (F.rect(0, 0, F.w, F.h, glassd), F.rect(1, 1, F.w - 2, 1, (glass, .3)))
    r.box('head', glassd, 0, 24, 0, 8, 8, 8, deco={'front': face, 'left': side, 'right': side, 'back': lambda F: F.rect(0, 0, F.w, F.h, (glassd, -.3)), 'top': lambda F: F.rect(0, 0, F.w, F.h, (glass, .5))})
    for q, (x, h, z) in enumerate(((-2.5, 4, -2), (0, 6, 1.5), (2.5, 3, -.5), (-1, 3, 3))):    # a crown of shard tips instead of hair
        r.box('head', glassl if q % 2 else glass, x, 32, z, 1 + q % 2, h, 1)
    r.box('head', glassd, 4.6, 25, -4.5, 1, 5, 1)       # a slipped shard before the right cheek: the face does not quite sit where it should
    arms(r, 6, 24, glass, glassd, glassl, w=4, l1=6, l2=4, d=4)
    r.box('handR', glassl, -6, 0, 0, 2, 9, 2)           # the right hand ends in a long shard blade
    r.box('handR', glass, -6, -3, 0, 1, 3, 1)
    r.box('handR', frame, -6, 2, 0, 6, 1, 3)
    # shoulder spikes and back shards: bones pivoted on the body, tilted in the base pose
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('spike' + k, (s * 6, 24, 0), 'chest')
        r.box('spike' + k, glassl, s * 6, 24, 0, 2, 7, 2)
        r.box('spike' + k, glass, s * 6, 31, 0, 1, 3, 1)
    for q, (x, y, h) in enumerate(((-2, 22, 7), (2, 18, 9), (0, 14, 6))):
        r.bone('back%d' % q, (x, y, 2.5), 'chest')
        r.box('back%d' % q, glassl if q == 1 else glass, x, y, 3, 2, h, 2)
    r.bone('orbit', (0, 18, 0), 'body')
    for q in range(5):
        a = math.radians(q * 72 + 20)
        r.box('orbit', glassl if q % 2 else glass, round(10 * math.cos(a)), 12 + 4 * (q % 3), round(10 * math.sin(a)), 2 if q % 2 else 1, 4 - (q % 2), 1)
    B = r.base
    B.update({'chest': (2, 0, 0), 'head': (-2, 4, 0), 'armL': (-6, 0, 5), 'armR': (-8, 0, -5), 'foreL': (-8, 0, 0), 'foreR': (-10, 0, 0),
              'spikeL': (0, 0, 26), 'spikeR': (0, 0, -26), 'back0': (-34, 0, 0), 'back1': (-26, 0, 0), 'back2': (-38, 0, 0)})
    r.spring(['orbit'], 1.6, .3, (1, 0, 1), 20)

    def idle(t):
        p = breathe(t, 1.2, 8)
        p['orbit'] = (0, 360 * t, 0)
        return merge(p, {'head': (0, W(t, 6, 1, .3), 0), 'armR': (W(t, 4, 1, .1), 0, 0), 'handR': (W(t, 5), 0, 0)})
    loop(r, 'idle', 2.8, idle)

    def walk(t):
        p = stride(t, 24, .55, 26, 3)
        p['orbit'] = (0, 360 * t, 0)
        return p
    loop(r, 'walk', 1.0, walk)
    wind = {'armR': (-140, 0, -14), 'foreR': (-18, 0, 0), 'chest': (-18, 6, 0), 'head': (10, 0, 0), 'armL': (-30, 0, 14), 'legL': (-12, 0, 0), 'legR': (10, 0, 0)}
    cut = {'armR': (-30, 0, -4), 'foreR': (-8, 0, 0), 'chest': (20, -10, 0), 'head': (-10, 0, 0), 'armL': (14, 0, 6), 'legL': (-26, 0, 0), 'legR': (14, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.34, wind), (.54, cut), (.74, cut), (1, {})], .54)
    shard = {'chest': (14, 0, 0), 'head': (24, 0, 0), 'armL': (-30, 0, 20), 'armR': (-30, 0, -20), 'legL': (-34, 0, 0), 'legR': (-34, 0, 0), 'shinL': (50, 0, 0), 'shinR': (50, 0, 0)}
    rise = {'chest': (-12, 0, 0), 'head': (-16, 0, 0), 'armL': (-70, 0, 40), 'armR': (-70, 0, -40)}
    once(r, 'awaken', .8, [(0, shard), (.3, shake(shard, 3, 2)), (.6, rise), (.8, shake(rise, 3, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 2. Ferryman Wraith

def ferryman():
    """A tall hooded boatman in a sodden robe, long arms, a punting pole in one hand with a hanging lantern at its head, a
    coiled rope at the hip. There are no feet: the hem trails like the wet hull of a skiff."""
    r = Rig('fiend_ferryman', 1401)
    robe = Mat('frobe', '3c4a72', 'tatter', rag=5, stain='141a30')
    robed = Mat('frobed', '262e4e', 'tatter', rag=6, stain='0c1020')
    hem = Mat('fhem', '56688e', 'tatter', rag=6, stain='1c2640')
    hood = Mat('fhood', '30385a', 'cloth', grain=.5)
    bone = Mat('fbone', 'b8bcc8', 'bone', ring=2)
    wood = Mat('fwood', '5a4a40', 'wood')
    iron = Mat('firon', '565c70', 'metal', stain='20243a')
    rope = Mat('frope', '8a7a62', 'chain')
    lamp = Mat('flamp', 'b8f0ff', 'glow')
    eye = Mat('feye', 'a8f0ff', 'glow')
    void = '080c18'

    r.bone('body', (0, 12, 0))
    r.box('body', robed, 0, 0, 0, 9, 13, 6, deco={'front': lambda F: [F.px(i, j, (robe, .6)) for i in range(F.w) for j in range(F.h) if (i + j) % 5 == 0]})
    r.bone('hemA', (0, 6, 0), 'body')
    r.box('hemA', hem, 0, 0, 0, 12, 6, 9)
    r.bone('hemB', (0, 2, 0), 'hemA')
    r.box('hemB', hem, 0, -1, 0, 10, 3, 12)       # wet cloth drags on the ground
    r.box('body', robed, 0, 13, 0, 8, 2, 5)
    r.bone('chest', (0, 14, 0), 'body')
    r.box('chest', robe, 0, 13, 0, 7, 13, 4)
    r.box('chest', hood, 0, 24.5, 0, 12, 3, 6)    # broad shoulders
    r.box('chest', rope, -3.5, 13.5, -2.7, 3, 4, 2, deco={'front': lambda F: [F.px(i, j, (rope, -1.2)) for i in range(F.w) for j in range(F.h) if (i + j) % 2]})
    r.bone('head', (0, 26, 0), 'chest')

    def under_hood(F):
        F.rect(0, 0, F.w, F.h, void)
        F.px(1, 3, eye); F.px(F.w - 2, 3, eye)
    r.box('head', hood, 0, 25, 0, 8, 9, 8, deco={'front': under_hood, 'top': lambda F: F.rect(0, 0, F.w, F.h, (hood, .4))})
    r.box('head', hood, 0, 32.5, 1.5, 4, 3, 5)
    r.box('head', hood, 0, 34.5, 3.5, 2, 2, 3)     # the hood's drooping peak
    r.box('head', robed, 0, 25, 3, 9, 6, 3)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * 6.5, 24, 0), 'chest')
        r.box('arm' + k, robe, s * 6.5, 15, 0, 3, 9, 3)
        r.bone('fore' + k, (s * 6.5, 15.5, 0), 'arm' + k)
        r.box('fore' + k, robed if k == 'R' else bone, s * 6.5, 7, 0, 2, 9, 2)
        r.bone('hand' + k, (s * 6.5, 7.5, 0), 'fore' + k)
        r.box('hand' + k, bone, s * 6.5, 3.5, 0, 2, 4, 2)
        for dx in (-.5, .5): r.box('hand' + k, bone, s * 6.5 + dx, -3, -.5, 1, 6, 1)   # long grey fingers
    # the punting pole in the right hand, a hook at the head, a lantern on a short chain
    r.box('handR', wood, -6.5, 0, -3, 2, 40, 2)
    r.box('handR', iron, -7.5, 38, -3, 4, 2, 2)
    r.box('handR', iron, -9.5, 36, -3, 1, 3, 1)
    r.bone('lantern', (-9.5, 36, -3), 'handR')
    r.box('lantern', iron, -9.5, 32, -3, 1, 4, 1)

    def pane(F):
        F.rect(0, 0, F.w, F.h, iron)
        F.rect(1, 1, F.w - 2, F.h - 2, lamp)
    r.box('lantern', iron, -9.5, 26, -3, 4, 6, 4, deco={'front': pane, 'back': pane, 'left': pane, 'right': pane})
    r.box('lantern', iron, -9.5, 32, -3, 2, 1, 2)
    B = r.base
    B.update({'chest': (6, 0, 0), 'head': (-8, 0, 0), 'armR': (-14, 0, -6), 'foreR': (-14, 0, 0), 'armL': (-14, 0, 8), 'foreL': (-12, 0, 0), 'handR': (-2, 0, 0)})
    r.spring(['hemA', 'hemB'], 2, .32, (1, 0, 1), 18)
    r.spring(['lantern'], 1.6, .2, (1, 0, 1), 45)
    r.spring(['handL'], 2.6, .35, (1, 0, 1), 15)

    def idle(t):
        return {'body': (W(t, 1.2, 1, .1), 0, W(t, 2, 1, .3)), 'chest': (W(t, 1.5), 0, 0), 'head': (W(t, 2, 2, .2), W(t, 10, 1, .4), W(t, 2, 1, .6)),
                'armL': (W(t, 3, 1, .2), 0, 0), 'hemA': (W(t, 3, 1, .3), 0, W(t, 3, 1, .1))}
    loop(r, 'idle', 3.2, idle)

    def glide(t):   # it does not walk; it is poled forward, the whole robe leaning
        return {'body': (W(t, -6, 1, .2) - 6, 0, W(t, 3, 2)), 'chest': (W(t, 3, 2, .1), W(t, 6), 0), 'hemA': (W(t, 12, 1, .1), 0, W(t, 6, 2)),
                'hemB': (W(t, 18, 1, .3), 0, 0), 'armR': (W(t, 14, 1, .4), 0, 0), 'head': (W(t, -3, 2, .2), 0, 0), 'armL': (W(t, -10, 1, .5), 0, 0)}
    loop(r, 'walk', 1.4, glide)
    haul = {'armR': (-150, 0, -10), 'foreR': (-24, 0, 0), 'chest': (-16, 0, 0), 'head': (16, 0, 0), 'body': (-6, 0, 0), 'armL': (-60, 0, 16), 'foreL': (-30, 0, 0)}
    sweep = {'armR': (-56, 22, -6), 'foreR': (-10, 0, 0), 'chest': (24, -24, 0), 'head': (-10, 14, 0), 'body': (10, 0, 0), 'armL': (-24, 0, 30)}
    once(r, 'strike', .6, [(0, {}), (.4, haul), (.6, sweep), (.8, sweep), (1, {})], .6)
    sunk = {'body': (14, 0, 0), 'chest': (20, 0, 0), 'head': (24, 0, 0), 'armL': (20, 0, 4), 'armR': (-30, 0, -4)}
    rise = {'chest': (-12, 0, 0), 'head': (-26, 0, 0), 'armR': (-96, 0, -12), 'armL': (-40, 0, 30), 'hemA': (10, 0, 0)}
    once(r, 'awaken', .9, [(0, sunk), (.3, shake(sunk, 3, 2)), (.62, rise), (.82, shake(rise, 2, 1)), (1, {})])
    return r


# ---------------------------------------------------------------- 3. Mist Weaver

def mist_weaver():
    """A broad hooded weaver that never quite stands up: a bell of grey cloth on two skirt-legs, a hunched back carrying a loom
    hoop strung with silver thread, a deep hood with four eyes in the dark, a pair of long arms and four small weaving hands
    splayed from the ribs, and ribbons of mist that trail from the hem and the hoop. It is not a thin pole: it is a bulk of cloth."""
    r = Rig('fiend_mist_weaver', 1402)
    cloth = Mat('wcloth', '6c7896', 'tatter', rag=5, stain='1c2238')
    clothd = Mat('wclothd', '48526e', 'tatter', rag=6, stain='10162a')
    hem = Mat('whem', '8c98b8', 'scallop', period=5)
    veil = Mat('wveil', 'b8c4e0', 'scallop', period=5)
    veild = Mat('wveild', '98a6ca', 'scallop', period=5)
    hood = Mat('whood', '3a4466', 'cloth', fold=1)
    bark = Mat('wbark', '8c98b0', 'hide')
    barkd = Mat('wbarkd', '5c6884', 'hide')
    thread = Mat('wthread', 'cad6f2', 'hair')
    shell = Mat('wshell', '343c58', 'bone', ring=2)
    eye = Mat('weye', '58e8ff', 'glow')
    void = '080c1a'

    legs(r, 3, cloth, hem, w=5, d=8, top=13, l1=5)           # a skirt in two halves: it walks like a bell on the move
    r.bone('body', (0, 13, 0))
    r.box('body', clothd, 0, 12, 0, 12, 4, 9)
    r.bone('chest', (0, 15, 0), 'body')
    r.box('chest', cloth, 0, 14, 0, 11, 12, 8, deco={'front': lambda F: [F.px(F.w // 2, j, (clothd, -.8)) for j in range(F.h)]})
    r.box('chest', shell, 0, 25.5, 0, 15, 3, 9)              # a broad mantle over the shoulders
    r.box('chest', clothd, 0, 21, 4.5, 9, 9, 3)              # the hump at the back that carries the hoop
    r.bone('head', (0, 28, -1), 'chest')

    def under_hood(F):
        F.rect(0, 0, F.w, F.h, void)
        F.rect(0, 0, F.w, 1, (hood, -.2))
        for x, y in ((2, 3), (F.w - 3, 3), (3, 5), (F.w - 4, 5)): F.px(x, y, eye)
    r.box('head', hood, 0, 27, -1, 9, 9, 9, deco={'front': under_hood, 'top': lambda F: F.rect(0, 0, F.w, F.h, (hood, .5))})
    r.box('head', hood, 0, 34.5, 0, 6, 3, 6)                 # the cowl rises to a soft point
    r.box('head', hood, 0, 36, 1.5, 3, 4, 3)
    r.box('head', clothd, 0, 25, 2.5, 11, 6, 3)              # the cowl falls broad behind the neck
    # the loom hoop on the back: a ring of dark wood with silver thread crossing it
    r.bone('hoop', (0, 27, 7), 'chest')
    r.box('hoop', shell, -8, 18, 7, 1, 17, 1); r.box('hoop', shell, 8, 18, 7, 1, 17, 1)
    r.box('hoop', shell, 0, 34, 7, 15, 1, 1); r.box('hoop', shell, 0, 17, 7, 15, 1, 1)
    r.box('hoop', thread, 0, 18, 7, 1, 16, 1); r.box('hoop', thread, 0, 25.5, 7, 15, 1, 1)
    r.box('hoop', thread, -3.5, 19, 7, 1, 14, 1); r.box('hoop', thread, 3.5, 19, 7, 1, 14, 1)
    # two long main arms, then four small weaving hands splayed from the ribs
    arms(r, 8.5, 26, bark, barkd, shell, w=3, l1=7, l2=6, d=3)
    for s, k in ((-1, 'R'), (1, 'L')):
        for q, y in (('a', 24), ('b', 18)):
            n = 'w' + q + k
            r.bone(n, (s * 6, y, -2), 'chest')
            r.box(n, bark if q == 'a' else barkd, s * 7, y - 10, -2, 2, 10, 2)
            r.box(n, thread, s * 7, y - 17, -2, 1, 7, 1)
            r.box(n, shell, s * 7, y - 11, -2, 3, 1, 3)
        for dx, ln in ((-1, 7), (0, 5), (1, 6)): r.box('hand' + k, thread, s * 8.5 + dx, 11 - ln, 0, 1, ln, 1)
    # ribbons of mist trailing from the hem and the loom: broad, scalloped, springing in the walk
    for q, (x, z, ln, m) in enumerate(((-6, 5, 12, veil), (-2, 6, 15, veild), (2, 6, 13, veil), (6, 5, 11, veild), (-5, -6, 8, veild), (5, -6, 9, veil))):
        n = 'mist%d' % q
        r.bone(n, (x, 12, z), 'body')
        r.box(n, m, x, 12 - ln, z, 3, ln, 1)
    B = r.base
    B.update({'body': (4, 0, 0), 'chest': (10, 0, 0), 'head': (-12, 0, 0), 'armL': (-14, 0, 12), 'armR': (-14, 0, -12), 'foreL': (-22, 0, 0), 'foreR': (-22, 0, 0),
              'hoop': (-6, 0, 0), 'legL': (-4, 0, 0), 'legR': (-4, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wa' + k] = (-36, 0, s * 38)
        B['wb' + k] = (-24, 0, s * 55)
    for q in range(6): B['mist%d' % q] = (30 if q < 4 else -10, 0, 0)
    r.spring(['mist%d' % q for q in range(6)], 1.6, .3, (1, 0, 1), 30)
    r.spring(['waL', 'waR', 'wbL', 'wbR', 'handL', 'handR'], 2.6, .3, (1, 0, 1), 28)
    r.spring(['legL', 'legR'], 2.0, .4, (1, 0, 1), 12)

    def idle(t):
        p = {'chest': (W(t, 1.5), 0, 0), 'head': (W(t, 3, 1, .2), W(t, 9, 1, .4), 0), 'waL': (W(t, 14, 2, .1), 0, W(t, 6, 1, .2)), 'waR': (W(t, 14, 2, .6), 0, W(t, 6, 1, .7)),
             'wbL': (W(t, 12, 2, .3), 0, 0), 'wbR': (W(t, 12, 2, .8), 0, 0), 'hoop': (W(t, 3, 1, .1), 0, 0)}
        for q in range(6): p['mist%d' % q] = (W(t, 8, 1, q * .17), 0, W(t, 5, 1, q * .11))
        p.update(sides('arm', (W(t, 4, 1, .3), 0, W(t, 5, 1, .1))))
        return p
    loop(r, 'idle', 3.0, idle)

    def stalk(t):
        p = {'legL': (W(t, -16), 0, 0), 'legR': (W(t, 16), 0, 0), 'shinL': (pos(t, 18, 1, .25), 0, 0), 'shinR': (pos(t, 18, 1, .75), 0, 0),
             'body': (0, W(t, -4), W(t, 3, 1, .25)), 'chest': (W(t, 2, 2), W(t, 6), 0), 'head': (W(t, -2, 2, .2), W(t, -6), 0),
             'waL': (W(t, 26, 2, .1), 0, 0), 'waR': (W(t, 26, 2, .6), 0, 0), 'wbL': (W(t, 20, 2, .3), 0, 0), 'wbR': (W(t, 20, 2, .8), 0, 0), 'hoop': (W(t, 4, 2, .2), 0, 0)}
        for q in range(6): p['mist%d' % q] = (W(t, 14, 1, q * .13), 0, W(t, 6, 2, q * .1))
        p.update(sides('arm', (W(t, 12, 1, .4), 0, 4)))
        return p
    loop(r, 'walk', 1.2, stalk)
    gather = {'chest': (-12, 0, 0), 'head': (-14, 0, 0), 'armL': (-110, 0, 40), 'armR': (-110, 0, -40), 'foreL': (-20, 0, 0), 'foreR': (-20, 0, 0),
              'waL': (-60, 0, 20), 'waR': (-60, 0, -20), 'wbL': (-70, 0, 10), 'wbR': (-70, 0, -10)}
    cast = {'chest': (16, 0, 0), 'head': (14, 0, 0), 'armL': (-40, 0, 14), 'armR': (-40, 0, -14), 'foreL': (-10, 0, 0), 'foreR': (-10, 0, 0),
            'waL': (-10, 0, 0), 'waR': (-10, 0, 0), 'wbL': (-10, 0, 0), 'wbR': (-10, 0, 0)}
    once(r, 'strike', .6, [(0, {}), (.4, gather), (.6, cast), (.8, cast), (1, {})], .6)
    folded = {'chest': (18, 0, 0), 'head': (30, 0, 0), 'armL': (14, 0, 6), 'armR': (14, 0, -6), 'legL': (-30, 0, 0), 'legR': (-30, 0, 0), 'shinL': (50, 0, 0), 'shinR': (50, 0, 0)}
    unfurl = {'chest': (-10, 0, 0), 'head': (-12, 0, 0), 'armL': (-80, 0, 70), 'armR': (-80, 0, -70), 'waL': (-40, 0, 30), 'waR': (-40, 0, -30), 'wbL': (-40, 0, 30), 'wbR': (-40, 0, -30)}
    once(r, 'awaken', .9, [(0, folded), (.3, shake(folded, 3, 1)), (.62, unfurl), (.82, shake(unfurl, 3, 2)), (1, {})])
    return r


# ---------------------------------------------------------------- 4. Lantern Moth

def lantern_moth():
    """A big pale moth: broad rounded wings outlined in dark violet with a glowing eye on each, a furry thorax, a plumed head, and
    a swollen abdomen that hangs down like a lamp, a bright bulb on a stalk. It is meant to be read at ten blocks as a pale
    pair of wings above one point of light, the thing its flight follows through the silverwood."""
    r = Rig('fiend_lantern_moth', 1403)
    fur = Mat('mfur', 'dcd8f0', 'fur', grain=.9)
    furd = Mat('mfurd', 'a8a4cc', 'fur', grain=.9)
    wing = Mat('mwing', 'e2ecff', 'scallop', period=5, fold=0, kind='glass')
    wingd = Mat('mwingd', 'b0c2ee', 'scallop', period=5, fold=0, kind='glass')
    rim = Mat('mrim', '2e3470', 'plain')
    leg = Mat('mleg', '3a4264', 'bone', ring=2)
    lamp = Mat('mlamp', 'd4ffe0', 'glow')
    lampd = Mat('mlampd', '86f0b8', 'glow')
    eye = Mat('meye', 'f0fff8', 'glow')

    def edge(F):                                        # a dark outline all round the wing, the lower edge doubled
        for i in range(F.w): F.px(i, 0, rim); F.px(i, F.h - 1, rim)
        for j in range(F.h): F.px(0, j, rim) if j else None; F.px(F.w - 1, j, rim)
        for i in range(1, F.w - 1): F.px(i, F.h - 2, (rim, .8))

    def forewing(F):
        edge(F)
        cx, cy = F.w // 2, F.h // 2 - 1                  # a glowing eye with a dark ring
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if max(abs(dx), abs(dy)) == 2 and abs(dx) + abs(dy) < 4: F.px(cx + dx, cy + dy, rim)
                elif abs(dx) < 2 and abs(dy) < 2: F.px(cx + dx, cy + dy, lamp if (dx, dy) != (0, 0) else lampd)
        for j in range(2, F.h - 3, 3): F.px(1, j, wingd); F.px(2, j + 1, wingd)
        for i in range(2, F.w - 2, 3): F.px(i, F.h - 4, wingd)

    def hindwing(F):
        edge(F)
        for i in range(2, F.w - 2, 2): F.px(i, 2 + (i // 2) % 2, (wingd, .3))
        F.px(F.w // 2, F.h // 2, lampd); F.px(F.w // 2 - 1, F.h // 2, lamp)
    r.bone('hover', (0, 10, 40))
    r.bone('body', (0, 10, 0), 'hover')
    r.box('body', fur, 0, 5, 0, 6, 8, 6, deco={'front': lambda F: [F.px(i, j, (furd, -.6)) for i in range(F.w) for j in range(F.h) if (i + j) % 3 == 0]})
    r.box('body', furd, 0, 12, 0, 7, 2, 7)             # a ruff of fur at the collar
    r.bone('lampstalk', (0, 6, 2.5), 'body')
    r.box('lampstalk', furd, 0, 1, 3, 3, 5, 3)
    r.bone('bulb', (0, 2, 3), 'lampstalk')
    r.box('bulb', lamp, 0, -7, 3, 7, 9, 7, deco={'front': lambda F: (F.rect(0, 0, F.w, F.h, lamp), F.rect(0, F.h - 2, F.w, 2, lampd), F.rect(1, 1, 2, 2, (lamp, 1.6))),
                                                  'back': lambda F: F.rect(0, 0, F.w, F.h, lampd), 'left': lambda F: F.rect(0, 0, F.w, F.h, lampd), 'right': lambda F: F.rect(0, 0, F.w, F.h, lampd)})
    r.box('bulb', rim, 0, 2, 3, 5, 1, 5)
    r.bone('head', (0, 12.5, -3), 'body')
    r.box('head', fur, 0, 11.5, -5.5, 5, 5, 4, deco={'front': lambda F: (F.px(0, 1, eye), F.px(1, 1, eye), F.px(F.w - 1, 1, eye), F.px(F.w - 2, 1, eye), F.px(2, 3, '10182c'))})
    r.box('head', furd, 0, 11, -8, 1, 2, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ant' + k, (s * 1.5, 16.5, -4.5), 'head')
        r.box('ant' + k, leg, s * 1.5, 16.5, -4.5, 1, 4, 1)
        for q, w in enumerate((4, 3, 2, 1)): r.box('ant' + k, fur, s * (1.5 + (w + 1) / 2), 17.5 + q, -4.5, w, 1, 1)   # plumed
        a, b = 'wing' + k, 'wing' + k + '2'
        r.bone(a, (s * 3, 14, 0), 'body')
        r.box(a, wing, s * 10.5, 1, -1, 15, 17, 1, deco={'front': forewing, 'back': edge})
        r.bone(b, (s * 3, 8, 2), 'body')
        r.box(b, wingd, s * 8, -7, 2, 11, 13, 1, deco={'front': hindwing, 'back': edge})
        for i in range(3):
            r.bone('leg%d%s' % (i, k), (s * 2, 5.5, -2 + i * 2), 'body')
            r.box('leg%d%s' % (i, k), leg, s * 2.6, 0.5, -2 + i * 2, 1, 5, 1)
    B = r.base
    B.update({'head': (-6, 0, 0), 'body': (12, 0, 0), 'lampstalk': (10, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, 10, 24)); B['wing' + k + '2'] = mirror(s, (0, -6, 16)); B['ant' + k] = mirror(s, (-12, 0, 24))
    r.spring(['bulb', 'lampstalk'], 2.2, .25, (1, 0, 1), 30)
    r.spring(['wingL2', 'wingR2'], 3.2, .3, (0, 1, 1), 22)

    def flap(t, amp=1.):
        f = math.cos(2 * math.pi * t)
        p = {'hover': (-3 * f * amp, 0, 0), 'body': (2 * f * amp, 0, 0), 'bulb': (8 * f * amp, 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, -8 * f * amp, 36 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, 6 * f * amp, 24 * f * amp))
        return p
    loop(r, 'idle', .9, lambda t: merge(flap(t), {'head': (W(t, 3), W(t, 8, 1, .2), 0)}, sides('ant', (W(t, 6, 1, .3), 0, W(t, 6, 2, .2)))))
    loop(r, 'walk', .6, lambda t: merge(flap(t, 1.2), {'body': (18, 0, 0), 'head': (-12, 0, 0)}))
    rise = merge(flap(.0, 1.3), {'body': (-24, 0, 0), 'head': (18, 0, 0), 'bulb': (-20, 0, 0)})
    dive = merge(flap(.5, 1.2), {'body': (50, 0, 0), 'head': (-34, 0, 0), 'bulb': (30, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.32, rise), (.52, dive), (.72, dive), (1, {})], .52)
    folded = merge({'body': (-6, 0, 0)}, sides('wing', (0, -60, -60)))
    spread = merge(flap(.1, 1.4), {'body': (-10, 0, 0)})
    once(r, 'awaken', .7, [(0, folded), (.3, shake(folded, 4, 2)), (.58, spread), (.78, flap(.5, 1.2)), (1, {})])
    return r


# ---------------------------------------------------------------- 5. Silver Stag

def silver_stag():
    """A tall slender stag of moon-silver, with a pale crest at the throat, a scatter of cold lights along the flank like
    a small night sky, and a crown of branching antlers whose tines end in a soft glow. The hush of the Limiar, with legs."""
    r = Rig('fiend_silver_stag', 1404)
    fur = Mat('sfur', 'b4c0d8', 'fur', grain=.9)
    furd = Mat('sfurd', '7e8cae', 'fur', grain=.9)
    furl = Mat('sfurl', 'e8f0ff', 'fur', grain=.9)
    horn = Mat('shorn', 'd2d8ea', 'bone', ring=2)
    tip = Mat('stip', 'cfeaff', 'glow')
    hoof = Mat('shoof', '2a3250', 'stone')
    star = Mat('sstar', 'f4fbff', 'glow')
    eye = Mat('seye', 'cfeaff', 'glow')

    def flank(F):
        for i, j in ((1, 1), (3, 3), (5, 2), (7, 4), (9, 1), (2, 5), (11, 3), (6, 5)):
            if i < F.w and j < F.h: F.px(i, j, star)
    r.bone('body', (0, 17, 3))
    r.box('body', fur, 0, 12, 3, 6, 7, 12, deco={'left': flank, 'right': flank, 'top': lambda F: F.rect(1, 0, F.w - 2, F.h, (furd, .3))})
    r.box('body', furl, 0, 11.5, 2.5, 4, 1, 8)
    r.bone('chest', (0, 18, -3), 'body')
    r.box('chest', fur, 0, 11.5, -5, 7, 8, 7, deco={'front': lambda F: F.rect(2, 2, F.w - 4, F.h - 2, furl)})
    r.box('chest', furl, 0, 17, -5.5, 5, 2, 5)
    r.bone('neck', (0, 19, -7.5), 'chest')
    r.box('neck', fur, 0, 17, -9, 4, 9, 4)
    r.box('neck', furl, 0, 17.5, -11.2, 3, 7, 1)    # the pale crest at the throat
    r.bone('head', (0, 26, -10), 'neck')

    def face(F):
        F.rect(0, 0, F.w, 1, (furd, .1))
        F.px(0, 1, eye); F.px(F.w - 1, 1, eye)
        F.rect(1, 3, F.w - 2, 2, furl)
    r.box('head', fur, 0, 23.5, -12, 4, 5, 4, deco={'front': face})
    r.box('head', furl, 0, 23, -15, 3, 3, 3, deco={'front': lambda F: (F.px(1, 0, '10162a'), F.rect(0, F.h - 1, F.w, 1, furd))})
    r.box('head', hoof, 0, 24, -16.2, 2, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2, 28, -10), 'head')
        r.box('ear' + k, furd, s * 3, 27, -10.5, 1, 4, 2)
        # antlers: a main beam rising and sweeping back, three tines, glowing tips
        r.bone('horn' + k, (s * 1.5, 28.5, -10.5), 'head')
        r.box('horn' + k, horn, s * 1.8, 28.5, -10.5, 1, 6, 1)
        r.box('horn' + k, horn, s * 2.8, 34, -10, 1, 5, 1)
        r.box('horn' + k, horn, s * 3.8, 38, -9.5, 1, 4, 1)
        r.box('horn' + k, tip, s * 3.8, 42, -9.5, 1, 1, 1)
        r.box('horn' + k, horn, s * 4.6, 31, -10.5, 2, 1, 1)
        r.box('horn' + k, tip, s * 6.3, 31, -10.5, 1, 1, 1)
        r.box('horn' + k, horn, s * 5.4, 36, -9.5, 1, 4, 1)
        r.box('horn' + k, tip, s * 5.4, 40, -9.5, 1, 1, 1)
        r.box('horn' + k, horn, s * 2.8, 36, -8, 1, 1, 3)
        r.box('horn' + k, tip, s * 2.8, 36, -4.5, 1, 1, 1)
        r.bone('arm' + k, (s * 2.4, 17, -5), 'chest')
        r.box('arm' + k, fur, s * 2.6, 9, -5, 3, 8, 3)
        r.bone('fore' + k, (s * 2.6, 9.5, -5), 'arm' + k)
        r.box('fore' + k, furd, s * 2.6, 1.5, -5, 2, 8, 2)
        r.box('fore' + k, hoof, s * 2.6, 0, -5.3, 3, 2, 3)
        r.bone('leg' + k, (s * 2.4, 16, 8), 'body')
        r.box('leg' + k, fur, s * 2.6, 8, 8, 3, 8, 4)
        r.bone('hock' + k, (s * 2.6, 8.5, 9.5), 'leg' + k)
        r.box('hock' + k, furd, s * 2.6, 1.5, 9.8, 2, 8, 2)
        r.box('hock' + k, hoof, s * 2.6, 0, 9.5, 3, 2, 3)
    r.bone('tail', (0, 16, 10), 'body')
    r.box('tail', furl, 0, 14, 11, 2, 3, 2)
    B = r.base
    B.update({'chest': (-2, 0, 0), 'neck': (-14, 0, 0), 'head': (12, 0, 0), 'tail': (30, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = (-4, 0, 0); B['leg' + k] = (-14, 0, 0); B['hock' + k] = (28, 0, 0); B['ear' + k] = mirror(s, (-8, 0, 16))
    r.spring(['tail'], 2.4, .3, (1, 0, 1), 25)
    r.spring(['earL', 'earR'], 3.4, .25, (1, 0, 1), 22)
    r.spring(['hornL', 'hornR'], 3.0, .4, (1, 0, 1), 6)

    def idle(t):
        return merge({'chest': (W(t, 1.2), 0, 0), 'neck': (W(t, 2, 1, .1), W(t, 10, 1, .3), 0), 'head': (W(t, 3, 2, .2), W(t, 6, 1, .45), W(t, 2, 1, .6)), 'tail': (W(t, 8, 2, .3), 0, 0)},
                     sides('ear', (W(t, 8, 1, .7) * (wave(t, 1, .7) > .5), 0, 0)))
    loop(r, 'idle', 3.0, idle)

    def trot(t):
        p = {}
        for k, ph in (('L', 0), ('R', .5)):
            o = .5 - ph
            p['arm' + k] = (W(t, 30, 1, ph), 0, 0)
            p['fore' + k] = (pos(t, 42, 1, ph + .25), 0, 0)
            p['leg' + k] = (W(t, 26, 1, o), 0, 0)
            p['hock' + k] = (-pos(t, 30, 1, o - .25), 0, 0)
        p['chest'] = (W(t, 2, 2, .1), 0, W(t, 2))
        p['body'] = (W(t, -1.5, 2), 0, W(t, -2))
        p['neck'] = (W(t, -4, 2, .2), 0, 0)
        p['head'] = (W(t, 4, 2, .3), 0, 0)
        p['tail'] = (-20, 0, 0)
        return p
    loop(r, 'walk', .7, trot)
    rear = {'chest': (-14, 0, 0), 'neck': (-26, 0, 0), 'head': (-10, 0, 0), 'armL': (-46, 0, 0), 'armR': (-46, 0, 0), 'foreL': (40, 0, 0), 'foreR': (40, 0, 0),
            'legL': (-10, 0, 0), 'legR': (-10, 0, 0), 'hockL': (14, 0, 0), 'hockR': (14, 0, 0)}
    toss = {'chest': (8, 0, 0), 'neck': (22, 0, 0), 'head': (-28, 0, 0), 'armL': (-10, 0, 0), 'armR': (-10, 0, 0)}
    once(r, 'strike', .6, [(0, {}), (.34, rear), (.54, toss), (.76, toss), (1, {})], .54)
    kneel = merge({'chest': (24, 0, 0), 'neck': (24, 0, 0), 'head': (24, 0, 0)}, sides('arm', (30, 0, 0)), sides('fore', (-70, 0, 0)), sides('leg', (-40, 0, 0)), sides('hock', (60, 0, 0)))
    rise = {'chest': (-12, 0, 0), 'neck': (-30, 0, 0), 'head': (-14, 0, 0), 'armL': (-24, 0, 0), 'armR': (-24, 0, 0)}
    once(r, 'awaken', .9, [(0, kneel), (.3, shake(kneel, -3, 1)), (.64, rise), (.84, shake(rise, 2, 1)), (1, {})])
    return r


RIGS = [mirror_double, ferryman, mist_weaver, lantern_moth, silver_stag]
NAMES = ['Mirror Double', 'Ferryman Wraith', 'Mist Weaver', 'Lantern Moth', 'Silver Stag']

if __name__ == '__main__':
    main(sys.modules[__name__])
