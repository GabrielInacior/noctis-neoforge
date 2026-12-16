"""Hand-authored rigs for the summoned allies (see tools/minions.py, which calls build_all()).

    python tools/minion_models.py            rebuild the six authored allies (rigs, textures, glow maps)
    python tools/minion_models.py --sheet P  render the preview sheet of all 13 allies to P (needs numpy)

Same authoring stack as the werewolf forms: tools/bosses.py Rig and Mat (box UV on 256x256, shaded 4-6 tone
ramps, rotation-only bones), exported with the exporter of tools/forms.py into rigs/minion_<id>.json and
textures/entity/minion_<id>.png plus the _glow map. The clip contract is PactModel's: idle loops and carries the
base pose, walk is added on top of idle (weight = speed), strike is a one-shot over the attack animation and
awaken a one-shot over 0.7 s. No .bbmodel is kept: these rigs are generated, never edited in Blockbench.
"""
import base64, json, math, re, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as BS
from bosses import Mat, lit, mirror, merge, shake, W, pos, wave, chainwave, punch, rgb, shade
import forms as F

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/noctis'
M = F.M
pix = F.pix


# ================================================================ extra materials

def pat_wisp(m, f, i, j, A, C, s):
    """Ghost-stuff: an ordered dither eats the texture towards the bottom (or tip) of a part, so it fades into thin
    wisps without any single-pixel noise. o['fade'] = how far (0..1) the dissolve reaches into the face."""
    fade = m.o.get('fade', .5)
    if f == 'bottom': return None
    if f == 'top': return .8, None
    t = j / max(1, C - 1) if not m.o.get('axis') else i / max(1, A - 1)
    if m.o.get('up'): t = 1 - t
    t = (t - (1 - fade)) / fade if fade else 0
    if t > 0:
        bayer = ((i % 2) * 2 + (j % 2) * 1 + ((i // 2 + j // 2) % 2) * 0) % 4
        order = [0, 2, 3, 1][bayer]
        if (order + 1) / 4 <= t * 1.05: return None
    d = (.5 if j == 0 else 0) + (.4 if (i + j) % 4 == 0 else 0) - (.5 if i == A - 1 else 0)
    return d, None


def pat_stripe(m, f, i, j, A, C, s):
    """Wasp abdomen: bands of amber and black along the body (z), shaded like any other face."""
    band = m.o.get('band', 2)
    k = i if f in ('left', 'right') else j if f in ('top', 'bottom') else (i if m.o.get('front') else 0)
    on = (k // band) % 2 == 0
    lvl = BS.FACE_LVL[f] + (.7 if j == 0 and f in BS.SIDES else -.7 if j == C - 1 and f in BS.SIDES else 0) + (.3 if (i + j) % 3 == 0 else 0) - (.4 if not on and (i + j) % 2 else 0)
    return 0, shade(m.o['a'] if on else m.o['b'], lvl)


def pat_wing(m, f, i, j, A, C, s):
    """A wasp wing: a pale membrane, a darker leading edge, a vein, the far corner cut round."""
    if f not in ('top', 'bottom'): return -.8, None
    if i >= A - 1 and j >= C - 1: return None
    if i >= A - 2 and j >= C - 1 and A > 3: return None
    if j == 0: return -1.2, None
    if j == C // 2 and i % 3: return -.5, None
    return .5 - .5 * i / max(1, A - 1), None


def pat_vine(m, f, i, j, A, C, s):
    """Briar vine: a twist of light and dark along the length, thorns bright."""
    k = (i + j * 2 + s) % 5
    if m.o.get('thorn') and (i + j + s) % 7 == 0: return 1.8, None
    return (.9 if k == 0 else -.9 if k == 3 else 0), None


def pat_clay(m, f, i, j, A, C, s):
    """Fired clay: smooth, a faint horizontal throw line and warm/cool blotches, edges slightly chipped."""
    d = 0
    if f in BS.SIDES and C >= 4 and j % 5 == 3: d -= .35
    if BS.hsh(i // 2, j // 2, s) % 6 == 0: d -= .4
    elif BS.hsh(i // 2, j // 2, s) % 7 == 0: d += .35
    return d, None


BS.PATS.update(wisp=pat_wisp, stripe=pat_stripe, vine=pat_vine, clay=pat_clay, wing=pat_wing)
BS.KIND.update(wisp='skin', stripe='skin', vine='wood', clay='stone', wing='membrane')


def solidm(c, pat='skin', **o): return Mat('m' + c + pat + str(sorted(o.items())), c, pat, **o)


# ================================================================ export

def export(rig, name):
    """Save the rig as a Blockbench dict in a temp dir (bosses.Rig.save wants a path) and write the rig JSON and
    texture exactly the way forms.export does, plus the glow map."""
    with tempfile.TemporaryDirectory() as tmp:
        old = BS.BB, F.BB
        BS.BB = F.BB = Path(tmp)
        try:
            rig.save()
            F.export([name])
        finally:
            BS.BB, F.BB = old


def clips_ok(rig):
    for c in ('idle', 'walk', 'strike', 'awaken'): assert any(a['name'] == c for a in rig.anims), (rig.name, c)


def tilt(r, bone, rot):
    """Static rest pose of a bone (applied by the idle clip, which always plays)."""
    r.base[bone] = rot


loop, once = F.loop, F.once


# ================================================================ shared quadruped animation

def quad(r, A=1., stride=24, knee=30, walk_len=.8, bite=True, lunge=1., tail=('tail', 'tail2', 'tail3'), extra_idle=None, extra_walk=None):
    tail = [n for n in tail if n in r.bones]

    def legs(t, a, k):
        p = {}
        for s, o in (('L', 0), ('R', .5)):
            p['legF' + s] = (W(t, -a, 1, o), 0, 0)
            p['shinF' + s] = (pos(t, k, 1, o + .25), 0, 0)
            p['legB' + s] = (W(t, -a, 1, o + .5), 0, 0)
            p['shinB' + s] = (-pos(t, k * .8, 1, o + .75), 0, 0)
        return {b: v for b, v in p.items() if b in r.bones}

    def idle(t):
        p = merge({'chest': (1.6 * A * wave(t), 0, 0), 'body': (0, 0, W(t, .8, 1, .25)),
                   'head': (W(t, 2, 1, .1), W(t, 9, 1, .35), W(t, 2, 1, .6)), 'jaw': (pos(t, 7, 2, .1), 0, 0)}, chainwave(tail, t, 9, 1, .14),
                  F.sides('ear', (W(t, 8, 1, .7) * (wave(t, 1, .7) > .6), 0, 0)) if 'earL' in r.bones else {})
        if extra_idle: p = merge(p, extra_idle(t))
        return {b: v for b, v in p.items() if b in r.bones}

    def walk(t):
        p = merge(legs(t, stride * A, knee), {'body': (W(t, 2, 2), W(t, 3), 0), 'chest': (W(t, -2, 2, .1), W(t, -4), 0),
                                              'head': (W(t, 3, 2, .2), W(t, 4), 0), 'jaw': (8, 0, 0)}, chainwave(tail, t, 10, 1, .14))
        if extra_walk: p = merge(p, extra_walk(t))
        return {b: v for b, v in p.items() if b in r.bones}
    loop(r, 'idle', 2.4, idle)
    loop(r, 'walk', walk_len, walk)
    return legs


def strike_bite(r, k=1., extra_coil=None, extra_snap=None, ears=True):
    """Coil back, lunge and snap: the chest rears, the head drives forward with the jaw wide, the front paws rake."""
    coil = merge({'chest': (13 * k, 0, 0), 'head': (14 * k, 0, 0), 'jaw': (38, 0, 0), 'legFR': (-58, 0, 10), 'shinFR': (40, 0, 0), 'legBL': (-14, 0, 0), 'legBR': (-14, 0, 0)},
                 F.sides('ear', (-30, 0, 0)) if ears and 'earL' in r.bones else {}, extra_coil or {})
    snap = merge({'chest': (-9 * k, 0, 0), 'head': (-16 * k, 0, 0), 'jaw': (-6, 0, 0), 'legFR': (-22, 0, -14), 'legFL': (-34, 0, 0), 'legBL': (18, 0, 0), 'legBR': (18, 0, 0),
                  'body': (-4, 0, 0)}, F.sides('ear', (-24, 0, 0)) if ears and 'earL' in r.bones else {}, extra_snap or {})
    coil, snap = F.handed(coil), F.handed(snap)
    coil = {b: v for b, v in coil.items() if b in r.bones}
    snap = {b: v for b, v in snap.items() if b in r.bones}
    once(r, 'strike', .5, [(0, {}), (.3, coil), (.55, snap), (.75, snap), (1, {})], .55)


def awaken_howl(r, low=None, howl=None):
    low = low or merge({'chest': (16, 0, 0), 'head': (24, 0, 0), 'legBL': (-30, 0, 0), 'legBR': (-30, 0, 0), 'shinBL': (40, 0, 0), 'shinBR': (40, 0, 0)}, F.sides('ear', (-34, 0, 0)))
    howl = howl or merge({'body': (-30, 0, 0), 'chest': (-6, 0, 0), 'head': (-44, 0, 0), 'jaw': (40, 0, 0), 'legBL': (36, 0, 0), 'legBR': (36, 0, 0), 'shinBL': (28, 0, 0),
                          'shinBR': (28, 0, 0), 'legFL': (22, 0, 0), 'legFR': (22, 0, 0), 'tail': (36, 0, 0)}, F.sides('ear', (-30, 0, 0)))
    low = {b: v for b, v in low.items() if b in r.bones}
    howl = {b: v for b, v in howl.items() if b in r.bones}
    once(r, 'awaken', .7, [(0, low), (.26, shake(low, 4, 1)), (.55, howl), (.8, shake(howl, 3, 1)), (1, {})])


# ================================================================ FROST WOLF

def frost_wolf():
    r = F.FRig('minion_frost_wolf', 8101)
    fur = Mat('fur', 'd2e0ee', 'fur', grain=.55, stain='9db6d0', dirt='9db6d0')
    furd = Mat('furd', '8fa9c6', 'fur', shag=True, grain=.55, stain='6a86a8', dirt='6a86a8')
    furl = Mat('furl', 'f3f8fd', 'fur', shag=True, grain=.5, stain='bcd0e4', dirt='bcd0e4')
    under = Mat('under', '6b86a6', 'fur', grain=.8)
    nose = Mat('nose', '1a2432', 'leather')
    paw = Mat('paw', '9db4cc', 'fur', grain=.55, stain='6a86a8', dirt='6a86a8')
    claw = Mat('claw', '39455a', 'bone', ring=2)
    ice = Mat('ice', 'a8e6ff', 'ice')
    iced = Mat('iced', '5fb4e0', 'ice')
    steam = Mat('steam', 'cdf4ff', 'glow')
    steam2 = Mat('steam2', '8fdcff', 'glow')
    tooth, gum, eye = 'f1f0e6', '4a2a3a', 'c8f6ff'
    key = dict(f=(fur, 0), d=(furd, -.2), D=(furd, -1.4), l=(furl, 0), L=(furl, .8), e=lit(eye), E=lit('5fb4e0'), n=(nose, 0), K='101826', w=(ice, .5), i=(iced, 0))

    r.bone('base', (0, 10, 4))
    r.bone('body', (0, 12, 3), 'base')

    def rump(F_):
        for i in range(F_.w): F_.px(i, F_.h - 1, (furd, -.4))
        for j in range(F_.h): F_.px(F_.w // 2, j, (furd, -.3))
    r.box('body', fur, 0, 8, 5.5, 8, 9, 9, {'top': rump})
    r.box('body', furd, 0, 7, 6, 7, 2, 7)
    r.box('body', furl, 0, 14.5, 4, 6, 2, 6)                       # rump fluff
    r.bone('chest', (0, 13, 0), 'body')

    def chest_front(F_):
        cx = F_.w // 2
        for j in range(F_.h):
            k = min(F_.w // 2 - 1, 2 + j // 3)
            for i in range(cx - k, cx + k): F_.px(i, j, (furl, .4 - .2 * (j > F_.h - 4)))
        for i in range(F_.w): F_.px(i, F_.h - 1, (furd, -.8))
    r.box('chest', fur, 0, 6, -3.5, 11, 11, 9, {'front': chest_front})
    r.box('chest', furl, 0, 16, -3, 10, 3, 8)                      # shoulder hump
    r.box('chest', furd, 0, 17.5, -3, 9, 3, 6)
    r.box('chest', furl, 0, 7, -9.2, 11, 8, 4)                     # thick ruff under the chin
    r.box('chest', furl, 0, 10, -8, 13, 6, 5)
    # ice crystals along the spine, each on its own bone so they can lean
    spine = [('crysA', -.5, 19, -5, 4, -14), ('crysB', 1.5, 20, -2, 5, 10), ('crysC', -1, 19, 1.5, 4, -8), ('crysD', 1, 17.5, 5.5, 3, 12), ('crysE', 0, 15, 9, 3, -6)]
    for n, x, y, z, h, rz in spine:
        par = 'chest' if z < 1.8 else 'body'
        r.bone(n, (x, y, z), par)
        r.box(n, iced, x, y, z, 2, max(1, h // 2), 2)
        r.box(n, ice, x, y + h // 2, z, 1, h, 1)
        tilt(r, n, (rz * .3, 0, rz))
    r.bone('crysShL', (5.5, 15, -5), 'chest'); r.bone('crysShR', (-5.5, 15, -5), 'chest')
    for s, k in ((-1, 'R'), (1, 'L')):
        n = 'crysSh' + k
        r.box(n, iced, s * 5.5, 15, -5, 2, 2, 2)
        r.box(n, ice, s * 5.5, 17, -5, 1, 4, 1)
        tilt(r, n, (0, 0, -s * 24))
    # head: low and wide, a short heavy muzzle with frost on it
    r.bone('head', (0, 12, -10), 'chest')
    brow = ['dLLLLLd', 'KeLffLeK', 'ffffffff'[:7], 'dfffffd']
    r.box('head', fur, 0, 8, -12.5, 8, 7, 6, {'front': lambda F_: pix(F_, ['dLLffLLd', 'KeELLEeK', 'ffLLLLff', 'dfffffffd'[:8], 'ddffffdd'], key),
                                              'top': lambda F_: [F_.px(F_.w // 2, j, (furd, -.5)) for j in range(F_.h)]})
    r.box('head', furl, 0, 8.5, -18, 5, 4, 5, {'front': lambda F_: pix(F_, ['ddLLd', 'lwLwl', 'LLLLL', 'nnnnn'][:4], key),
                                               'top': lambda F_: (F_.rect(0, 0, F_.w, F_.h, (ice, .2)), [F_.px(i, j, (furl, .6)) for i in range(F_.w) for j in range(F_.h) if (i + j) % 3 == 0]),
                                               'left': lambda F_: F_.rect(0, F_.h - 1, F_.w, 1, (nose, 0)), 'right': lambda F_: F_.rect(0, F_.h - 1, F_.w, 1, (nose, 0))})
    r.box('head', nose, 0, 10.5, -20.8, 3, 2, 1)
    for s in (-1, 1): r.box('head', furd, s * 4.4, 8, -12, 1, 6, 5)  # cheek ruff
    r.box('head', furl, 0, 14.5, -13, 6, 2, 3)
    r.bone('jaw', (0, 9, -15), 'head')
    r.box('jaw', furl, 0, 7.5, -18.5, 4, 1, 5, {'top': lambda F_: (F_.rect(0, 0, F_.w, F_.h, gum), [F_.px(i, F_.h - 1, tooth) for i in range(F_.w)], F_.px(0, F_.h - 2, tooth), F_.px(F_.w - 1, F_.h - 2, tooth))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 3, 15, -11), 'head')
        r.box('ear' + k, furd, s * 3, 15, -11, 3, 3, 2, {'front': lambda F_: F_.rect(1, 1, 1, F_.h - 1, (M('7a5a6a'), .3))})
        r.box('ear' + k, furl, s * 3, 18, -11, 2, 1, 1)
    # breath: puffs of glowing steam ahead of the muzzle that drift up on their own bone
    r.bone('breath', (0, 8, -19), 'head')
    r.box('breath', steam, 0, 7, -23, 3, 2, 2)
    r.box('breath', steam2, 1.5, 9, -25.5, 2, 2, 2)
    r.box('breath', steam2, -1, 10.5, -28, 2, 1, 2)
    r.box('breath', steam, 2.5, 12, -29.5, 1, 1, 1)
    # legs: thick columns and big paws
    for s, k in ((-1, 'R'), (1, 'L')):
        x = s * 4.2
        r.bone('legF' + k, (x, 11, -3.5), 'chest')
        r.box('legF' + k, fur, x, 5, -3.5, 5, 6, 5)
        r.box('legF' + k, furd, x, 8.5, -3.5, 6, 2, 6)
        r.bone('shinF' + k, (x, 5.5, -3.5), 'legF' + k)
        r.box('shinF' + k, furd, x, 1.5, -3.5, 4, 4, 4)
        r.box('shinF' + k, paw, x, 0, -4.5, 5, 2, 7)
        for dx in (-1.5, 0, 1.5): r.box('shinF' + k, claw, x + dx, 0, -8.5, 1, 1, 2)
        r.bone('legB' + k, (s * 4, 11, 7), 'body')
        r.box('legB' + k, fur, s * 4.2, 5, 7, 5, 7, 6)
        r.box('legB' + k, furd, s * 4.2, 9.5, 7, 6, 2, 6)
        r.bone('shinB' + k, (s * 4.2, 6, 9), 'legB' + k)
        r.box('shinB' + k, furd, s * 4.2, 2.5, 9, 3, 4, 3)
        r.bone('pawB' + k, (s * 4.2, 3, 9), 'shinB' + k)
        r.box('pawB' + k, paw, s * 4.2, 0, 8, 5, 3, 6)
        for dx in (-1.5, 0, 1.5): r.box('pawB' + k, claw, s * 4.2 + dx, 0, 4.5, 1, 1, 2)
    # a short, heavy brush of a tail
    prev, z = 'body', 10
    for q, (n, w, d) in enumerate([('tail', 4, 4), ('tail2', 4, 4), ('tail3', 3, 3)]):
        r.bone(n, (0, 13.5, z), prev)
        r.box(n, furl if q else fur, 0, 13.5 - w / 2, z + d / 2, w, w, d, {'top': lambda F_: [F_.px(F_.w // 2, j, (furd, -.3)) for j in range(F_.h)]} if q == 0 else None)
        prev, z = n, z + d
    r.box('tail3', ice, 0, 12.5, z - 1, 1, 3, 1)
    B = r.base
    B.update({'head': (-6, 0, 0), 'tail': (-24, 0, 0), 'tail2': (8, 0, 0), 'tail3': (8, 0, 0), 'chest': (3, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['shinB' + k] = (24, 0, 0); B['pawB' + k] = (-24, 0, 0); B['ear' + k] = mirror(s, (-4, 0, -6))
    r.spring(['tail', 'tail2', 'tail3'], 1.7, .3, (1, 1, 0), 30)
    r.spring(['earL', 'earR', 'jaw'], 3.2, .28, (1, 0, 1), 20)
    r.spring(['breath'], 2.2, .3, (1, 0, 1), 20)
    quad(r, A=1.1, stride=22, knee=28, extra_idle=lambda t: {'breath': (W(t, 14, 1, .1), W(t, 10, 1, .3), 0), 'chest': (0, 0, 0)})
    strike_bite(r, 1.1)
    awaken_howl(r)
    clips_ok(r)
    return r


# ================================================================ SPIRIT WOLF

def spirit_wolf():
    r = F.FRig('minion_spirit_wolf', 8102)
    body = Mat('body', '86dcec', 'skin', grain=.7)
    bodyd = Mat('bodyd', '4aa6c6', 'skin', grain=.7)
    bodyl = Mat('bodyl', 'c4f6fb', 'skin', grain=.6)
    wisp = Mat('wisp', '7fd8ea', 'wisp', fade=.65)
    wisp2 = Mat('wisp2', '6cc6e0', 'wisp', fade=.9)
    wisp3 = Mat('wisp3', '5ab4d6', 'wisp', fade=.95)
    rib = Mat('rib', 'd8fbff', 'bone', ring=3)
    core = Mat('core', 'ffffff', 'glow')
    core2 = Mat('core2', '8cf0ff', 'glow')
    eye = Mat('eye', 'ffffff', 'glow')
    mote = Mat('mote', 'bff8ff', 'glow')
    nose = Mat('nose', '2a6a8a', 'skin')
    key = dict(f=(body, 0), d=(bodyd, 0), D=(bodyd, -1.2), l=(bodyl, .3), L=(bodyl, 1), e=lit('ffffff'), E=lit('9af4ff'), n=(nose, 0), K='143a5a')

    r.bone('base', (0, 15, 4))
    r.bone('body', (0, 17, 4), 'base')
    r.box('body', body, 0, 12, 6, 5, 6, 7, {'top': lambda F_: [F_.px(F_.w // 2, j, (bodyl, .6)) for j in range(F_.h)]})
    r.box('body', bodyd, 0, 12, 6, 3, 2, 6)
    r.bone('chest', (0, 18, -2), 'body')
    # the hollow chest: a spine bar, a keel, four pairs of ribs, a glowing core between them
    r.box('chest', bodyl, 0, 18.5, -3, 3, 2, 9)
    r.box('chest', bodyd, 0, 10.5, -3, 2, 1, 8)
    for z in (-6.5, -4, -1.5, 1):
        for s in (-1, 1):
            r.box('chest', rib, s * 3, 11, z, 1, 8, 1)
            r.box('chest', rib, s * 2.5, 18, z, 1, 1, 1)
            r.box('chest', rib, s * 2.5, 10.5, z, 1, 1, 1)
    r.box('chest', core2, 0, 12.5, -3.5, 4, 5, 4)
    r.box('chest', core, 0, 13.5, -3.5, 2, 3, 2)
    flame = Mat('flame', '9ae8f2', 'wisp', fade=.9, up=True)
    flame2 = Mat('flame2', 'c4f6fb', 'wisp', fade=.9, up=True)
    for q, (z, h) in enumerate(((-6, 5), (-3.5, 6), (-1, 5), (1.5, 4))):          # a ridge of cold flame along the shoulders
        r.box('chest', flame2 if q % 2 else flame, 0, 20.5, z, 2, h, 2)
    for z, h in ((5, 4), (8, 3)): r.box('body', flame, 0, 18, z, 2, h, 2)
    r.box('chest', flame, -3.5, 12, -7.5, 2, 5, 3)
    r.box('chest', flame, 3.5, 12, -7.5, 2, 5, 3)
    r.bone('head', (0, 19, -8), 'chest')
    r.box('head', body, 0, 15.5, -9.5, 5, 5, 5, {'front': lambda F_: pix(F_, ['dLLLd', 'lfffl', 'lfffl', 'dfffd'], key)})
    r.box('head', bodyl, 0, 16, -14.5, 3, 3, 5, {'front': lambda F_: pix(F_, ['ddd', 'lLl', 'nnn'], key), 'top': lambda F_: [F_.px(F_.w // 2, j, (body, -.4)) for j in range(F_.h)]})
    r.box('head', eye, -2.4, 18, -12.1, 1, 2, 1)
    r.box('head', eye, 2.4, 18, -12.1, 1, 2, 1)
    r.bone('jaw', (0, 16, -12), 'head')
    r.box('jaw', bodyd, 0, 14.5, -14.5, 3, 1, 5, {'top': lambda F_: (F_.rect(0, 0, F_.w, F_.h, (M('1a4a6a'), 0)), [F_.px(i, F_.h - 1, 'f4ffff') for i in (0, F_.w - 1)])})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2, 20.5, -9), 'head')
        r.box('ear' + k, wisp, s * 2, 20.5, -9, 2, 5, 1, {'front': lambda F_: F_.rect(0, 1, 1, F_.h - 2, lit('9af4ff'))})
        r.box('ear' + k, wisp2, s * 2, 25.5, -9, 1, 2, 1)
    # long thin legs that dissolve towards the paws, then a wisp where the paw would be
    for s, k in ((-1, 'R'), (1, 'L')):
        x = s * 2.4
        r.bone('legF' + k, (x, 17, -4), 'chest')
        r.box('legF' + k, body, x, 10, -4, 2, 7, 2)
        r.bone('shinF' + k, (x, 10.5, -4), 'legF' + k)
        r.box('shinF' + k, wisp, x, 3, -4, 2, 8, 2)
        r.box('shinF' + k, wisp2, x, 0, -4, 1, 3, 1)
        r.bone('legB' + k, (s * 2.4, 16, 8), 'body')
        r.box('legB' + k, body, s * 2.6, 9, 8, 3, 7, 3)
        r.bone('shinB' + k, (s * 2.6, 9.5, 9), 'legB' + k)
        r.box('shinB' + k, wisp, s * 2.6, 4, 9, 2, 6, 2)
        r.bone('pawB' + k, (s * 2.6, 4.5, 9), 'shinB' + k)
        r.box('pawB' + k, wisp2, s * 2.6, 0, 9, 1, 5, 1)
    # a trailing tail of seven wisp segments that thin out
    prev, z = 'body', 10
    specs = [(3, 3, 3, body), (3, 3, 3, wisp), (2, 2, 3, wisp), (2, 2, 3, wisp2), (2, 2, 3, wisp2), (1, 1, 3, wisp3), (1, 1, 3, wisp3)]
    for q, (w, h, d, m) in enumerate(specs):
        n = 'tail' + ('' if q == 0 else str(q + 1))
        r.bone(n, (0, 16, z), prev)
        r.box(n, m, 0, 16 - h / 2, z + d / 2, w, h, d)
        prev, z = n, z + d
    tails = ['tail'] + ['tail%d' % (q + 1) for q in range(1, 7)]
    # drifting motes around the body
    r.bone('motes', (0, 14, 2), 'base')
    for (x, y, z) in ((-6, 20, 3), (6, 10, -4), (-5, 7, 8), (5, 23, 6), (0, 26, -4), (-7, 14, -8)):
        r.box('motes', mote, x, y, z, 1, 1, 1)
    B = r.base
    B.update({'head': (-4, 0, 0), 'tail': (-26, 0, 0), 'tail2': (6, 0, 0), 'tail3': (8, 0, 0), 'tail4': (8, 0, 0), 'tail5': (8, 0, 0), 'tail6': (8, 0, 0), 'tail7': (8, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['shinB' + k] = (20, 0, 0); B['pawB' + k] = (-20, 0, 0); B['ear' + k] = mirror(s, (-10, 0, -10))
    r.spring(tails, 1.5, .28, (1, 1, 0), 38)
    r.spring(['earL', 'earR', 'jaw'], 3.4, .28, (1, 0, 1), 24)
    quad(r, A=1.2, stride=28, knee=34, tail=tuple(tails), extra_idle=lambda t: {'motes': (W(t, 6, 1, .2), 360 * t, W(t, 6, 1, .6))})
    strike_bite(r, 1.1)
    awaken_howl(r)
    clips_ok(r)
    return r


# ================================================================ RAVAGER WOLF

def ravager_wolf():
    r = F.FRig('minion_ravager_wolf', 8103)
    fur = Mat('fur', '7a3430', 'fur', grain=.4, stain='4a1a18', dirt='4a1a18')
    furd = Mat('furd', '4a1c1e', 'fur', shag=True, grain=.4, stain='2a0c0e', dirt='2a0c0e')
    furl = Mat('furl', 'a85448', 'fur', grain=.4, stain='4a1a18', dirt='4a1a18')
    iron = Mat('iron', '686c78', 'metal', stain='3a2a24', dirt='3a2a24')
    irond = Mat('irond', '3a3c46', 'metal', stain='24181a', dirt='24181a')
    spike = Mat('spike', '9a9eaa', 'metal')
    chain = Mat('chain', '8a8c98', 'chain')
    paint = Mat('paint', 'e0261c', 'plain')
    nose = Mat('nose', '160c0c', 'leather')
    tooth = Mat('tooth', 'ebe0c4', 'bone', ring=3)
    claw = Mat('claw', '221a1a', 'bone', ring=2)
    gum = '5a1418'
    key = dict(f=(fur, 0), d=(furd, -.2), D=(furd, -1.4), l=(furl, 0), L=(furl, .8), e=lit('ff4a24'), E=lit('b81808'), n=(nose, 0), K='0e0606',
               p=(paint, 0), P=(paint, -.8), s=M('d8aa98', 'skin'), t=(tooth, .4))
    r.bone('base', (0, 10, 4))
    r.bone('body', (0, 12, 3), 'base')
    r.box('body', fur, 0, 7, 6, 8, 9, 9, {'top': lambda F_: [F_.px(F_.w // 2, j, (furd, -.4)) for j in range(F_.h)],
                                        'left': lambda F_: [F_.px(i, j, (M('d8aa98', 'skin'), 0)) for i, j in ((1, 2), (2, 3), (3, 4), (4, 5))] + [F_.px(i, j, (paint, 0)) for i, j in ((5, 1), (6, 2), (7, 3), (8, 4))]})
    r.box('body', furd, 0, 6, 6, 7, 2, 7)
    r.box('body', iron, 0, 15.5, 5, 6, 1, 4)      # back plate
    for z in (3.5, 6.5, 9): r.box('body', spike, 0, 16.5, z, 1, 2, 1)
    r.bone('chest', (0, 13, 0), 'body')
    r.box('chest', fur, 0, 6, -3.5, 12, 12, 9, {'front': lambda F_: pix(F_, ['..........ff', 'ppp......ppp'][:0] or [], key)})
    r.box('chest', furd, 0, 16.5, -3, 11, 3, 8)
    r.box('chest', furl, 0, 7.5, -8.8, 8, 6, 3)
    r.box('chest', irond, 0, 11, -3.5, 13, 1, 4)           # harness strap
    for s in (-1, 1):
        r.box('chest', spike, s * 6.6, 10, -3.5, 1, 3, 1)
    # shoulder plates with a spike each
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('plate' + k, (s * 5.5, 17, -3.5), 'chest')
        r.box('plate' + k, iron, s * 6.5, 16.5, -3.5, 4, 2, 7)
        r.box('plate' + k, irond, s * 7.8, 14.5, -3.5, 2, 2, 5)
        r.box('plate' + k, spike, s * 6, 18.5, -5, 1, 3, 1)
        r.box('plate' + k, spike, s * 6, 18.5, -2, 1, 2, 1)
        tilt(r, 'plate' + k, (0, 0, s * 8))
    # head: heavy and wide with an underbite
    r.bone('head', (0, 12, -9), 'chest')

    def face(F_):
        pix(F_, ['dDffffDd', 'KeddddeK', 'fpffffpf', 'ffpffpff', 'dfffffff'[:8]], key)
        F_.px(0, 4, (paint, -.2)); F_.px(F_.w - 1, 4, (paint, -.2))
    r.box('head', fur, 0, 8, -11.5, 9, 8, 6, {'front': face, 'top': lambda F_: [F_.px(F_.w // 2, j, (paint, -.2)) for j in range(F_.h)]})
    scar = M('d8aa98', 'skin')
    r.box('head', furl, 0, 7.5, -17, 6, 4, 5, {'front': lambda F_: pix(F_, ['dddddd', 'lLllLl', 'nnnnnn', 'lt..tl'], key),
                                              'top': lambda F_: ([F_.px(F_.w // 2 - (j % 2), j, (scar, 0)) for j in range(1, F_.h - 1)] + [F_.px(i, 0, (paint, 0)) for i in range(F_.w)]),
                                              'left': lambda F_: [F_.px(i, 1, (scar, 0)) for i in range(1, 4)]})
    r.box('head', nose, 0, 10, -19.8, 4, 2, 1)
    for s in (-1, 1):
        r.box('head', furd, s * 5, 7.5, -11, 2, 6, 5)       # jowls
        r.box('head', tooth, s * 2.5, 7.5, -19, 1, 1, 1)     # upper fangs hang past the lip
    r.bone('jaw', (0, 8.5, -14), 'head')
    r.box('jaw', furd, 0, 6, -17, 6, 2, 6, {'top': lambda F_: (F_.rect(0, 0, F_.w, F_.h, (M(gum), 0)), [F_.px(i, F_.h - 1, (tooth, .4)) for i in range(F_.w)],
                                                                 F_.px(0, 0, (tooth, .6)), F_.px(F_.w - 1, 0, (tooth, .6)))})
    for s in (-1, 1): r.box('jaw', tooth, s * 2.5, 8, -19.5, 1, 2, 1)  # lower tusks
    # a spiked iron collar wrapped round the neck, a chain hanging off it and breaking
    r.bone('collar', (0, 10, -8.5), 'chest')
    r.box('collar', iron, 0, 6.5, -8.5, 10, 2, 5)
    r.box('collar', iron, 0, 11, -8.5, 10, 2, 5)
    for s in (-1, 1): r.box('collar', irond, s * 5, 8, -8.5, 1, 4, 5)
    r.box('collar', irond, 0, 8.5, -11.3, 3, 3, 1)           # buckle
    for (x, y, z) in ((-4, 13, -8.5), (0, 13, -8.5), (4, 13, -8.5), (-5.8, 9, -8.5), (5.8, 9, -8.5), (-3, 5.5, -9.5), (3, 5.5, -9.5)):
        r.box('collar', spike, x, y, z, 1, 2 if y > 8 else 1, 1)
    r.bone('chain', (-5, 8, -8), 'collar')
    for q in range(7):
        r.box('chain', chain, -5.8 - (q % 2) * .3, 8 - 1.6 * q, -8 + (q % 2) * .5, 1, 2, 1) if False else None
    for q in range(6):
        r.box('chain', chain, -6.2 + (q % 2) * .6 * 0, 8.5, -8 + q * 1.8, 1 + (q % 2), 1, 2 - (q % 2) * 1)
    r.bone('chain2', (-6, 8.5, 2.5), 'chain')
    for q in range(4): r.box('chain2', chain, -6.2, 8.5 - q * 0.4, 2.5 + q * 1.8, 1 + (q % 2), 1, 2 - (q % 2))
    r.box('chain2', irond, -6.2, 6.5, 9.5, 1, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 3.5, 15.5, -10), 'head')
        torn = s < 0
        r.box('ear' + k, furd, s * 3.5, 15.5, -10, 3, 2 if torn else 3, 2, {'front': lambda F_: F_.rect(1, 1, 1, F_.h - 1, (M('7a2a2a'), .3))})
        if not torn: r.box('ear' + k, furd, s * 3.5, 18.5, -10, 2, 1, 1)
        else: r.box('ear' + k, paint, s * 3.5, 17.5, -10, 3, 1, 1)
    # legs
    for s, k in ((-1, 'R'), (1, 'L')):
        x = s * 4.5
        r.bone('legF' + k, (x, 11, -3.5), 'chest')
        r.box('legF' + k, fur, x, 5, -3.5, 5, 6, 5)
        r.bone('shinF' + k, (x, 5.5, -3.5), 'legF' + k)
        r.box('shinF' + k, furd, x, 2, -3.5, 4, 4, 4)
        r.box('shinF' + k, iron, x, 3, -3.5, 5, 2, 5)             # bracer
        r.box('shinF' + k, spike, x + s * 2.6, 3.5, -3.5, 1, 1, 1)
        r.box('shinF' + k, furd, x, 0, -4.3, 5, 2, 6)
        for dx in (-1.5, 0, 1.5): r.box('shinF' + k, claw, x + dx, 0, -7.8, 1, 1, 2)
        r.bone('legB' + k, (s * 4.3, 11, 7), 'body')
        r.box('legB' + k, fur, s * 4.6, 5, 7, 5, 7, 6, {'front': lambda F_: [F_.px(i, 1, (paint, 0)) for i in range(F_.w)] + [F_.px(i, 3, (paint, -.4)) for i in range(F_.w)]})
        r.bone('shinB' + k, (s * 4.6, 6, 9), 'legB' + k)
        r.box('shinB' + k, furd, s * 4.6, 2.5, 9, 3, 4, 3)
        r.bone('pawB' + k, (s * 4.6, 3, 9), 'shinB' + k)
        r.box('pawB' + k, furd, s * 4.6, 0, 8, 5, 3, 6)
        for dx in (-1.5, 0, 1.5): r.box('pawB' + k, claw, s * 4.6 + dx, 0, 4.5, 1, 1, 2)
    prev, z = 'body', 10
    for q, (n, w, d) in enumerate([('tail', 4, 3), ('tail2', 3, 3)]):
        r.bone(n, (0, 13, z), prev)
        r.box(n, fur if q == 0 else furl, 0, 13 - w / 2, z + d / 2, w, w, d)
        prev, z = n, z + d
    r.box('tail', iron, 0, 11, 11.5, 5, 5, 1)
    r.box('tail2', spike, 0, 10.5, z + 1, 1, 1, 2)
    B = r.base
    B.update({'head': (-14, 0, 0), 'chest': (8, 0, 0), 'tail': (-14, 0, 0), 'tail2': (6, 0, 0), 'body': (-2, 0, 0), 'chain': (0, 14, 0), 'chain2': (0, 10, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['shinB' + k] = (26, 0, 0); B['pawB' + k] = (-26, 0, 0); B['ear' + k] = mirror(s, (-6, 0, -10))
    r.spring(['tail', 'tail2'], 1.8, .3, (1, 1, 0), 26)
    r.spring(['earL', 'earR', 'jaw'], 3.2, .28, (1, 0, 1), 20)
    r.spring(['chain', 'chain2'], 1.9, .18, (1, 1, 1), 40)
    quad(r, A=1.0, stride=20, knee=26, tail=('tail', 'tail2'), walk_len=.9,
         extra_idle=lambda t: {'chain': (W(t, 4, 1, .1), W(t, 6, 1, .3), W(t, 5, 1, .5))}, extra_walk=lambda t: {'chain': (W(t, 8, 2, .2), W(t, 10, 2), W(t, 6, 2, .4))})
    strike_bite(r, 1.2)
    awaken_howl(r)
    clips_ok(r)
    return r


# ================================================================ THORN STAG

def branch(r, parent, name, at, length, w, mat, rot, tip=None):
    """A bone with one straight box growing up its local y; the rest pose tilts it."""
    r.bone(name, at, parent)
    r.box(name, mat, at[0], at[1], at[2], w, length, w)
    tilt(r, name, rot)
    if tip: r.box(name, tip, at[0], at[1] + length - 1, at[2], 2, 2, 2) if False else None


def thorn_stag():
    r = F.FRig('minion_thorn_stag', 8104)
    bark = Mat('bark', '6a4a2c', 'wood', grain=1.1, stain='2a1a0c', dirt='2a1a0c')
    bark2 = Mat('bark2', '4a3220', 'wood', grain=1.1)
    barkl = Mat('barkl', '8a6a40', 'wood', grain=1.0)
    moss = Mat('moss', '58923a', 'fur', grain=.9, shag=True, stain='2a4a1a', dirt='2a4a1a')
    mossd = Mat('mossd', '3a6a2a', 'fur', grain=.9, stain='1a3a12', dirt='1a3a12')
    vine = Mat('vine', '3c7a2c', 'vine', thorn=True)
    vined = Mat('vined', '2a5a22', 'vine')
    thorn = Mat('thorn', 'e6d6a0', 'bone', ring=2)
    horn = Mat('horn', 'a8905c', 'bone', ring=3)
    horn2 = Mat('horn2', '7a6238', 'bone', ring=3)
    bud = Mat('bud', '46c428', 'glow')
    bud2 = Mat('bud2', '3aa820', 'glow')
    hoof = Mat('hoof', '241810', 'leather')
    leaf = Mat('leaf', '4a9a34', 'cloth', fold=.7)
    leafl = Mat('leafl', '8ac85a', 'cloth', fold=.7)
    eye = lit('b8ff7a')
    key = dict(f=(bark, 0), d=(bark2, 0), D=(bark2, -1.2), l=(barkl, 0), e=eye, K='0c1408', n=(hoof, 0), m=(mossd, 0))
    r.bone('base', (0, 10, 4))
    r.bone('body', (0, 15, 3), 'base')

    def flank(F_):
        for j in range(F_.h - 2, F_.h):
            for i in range(F_.w): F_.px(i, j, (barkl, -.2 - .3 * (j == F_.h - 1)))
    r.box('body', bark, 0, 11, 5, 7, 8, 8, {'left': flank, 'right': flank, 'top': lambda F_: [F_.px(F_.w // 2, j, (mossd, 0)) for j in range(F_.h)]})
    r.box('body', moss, 0, 18.5, 5, 6, 1, 7)
    r.box('body', mossd, -1, 19.2, 3, 3, 1, 3)
    r.bone('chest', (0, 16, -2), 'body')
    r.box('chest', bark, 0, 10.5, -3.5, 8, 9, 8, {'front': lambda F_: [F_.px(i, j, (barkl, .2)) for j in range(F_.h // 2, F_.h) for i in range(2, F_.w - 2)], 'left': flank, 'right': flank})
    r.box('chest', moss, 0, 19, -3.5, 7, 1, 6)
    r.box('chest', mossd, 1, 18.5, -5, 3, 1, 3)
    # briar bands round the barrel, thorns jutting: three thin rings that twist, bark showing between them
    for z, dy in ((-5.5, 0), (0, 1), (6, 0)):
        par = 'chest' if z < 0 else 'body'
        top, bot = 19 + dy * .5, 10.5 + dy
        r.box(par, vine, 0, top, z, 9, 1, 1)
        r.box(par, vined, 0, bot - 1, z, 9, 1, 1)
        for s_ in (-1, 1):
            r.box(par, vined, s_ * 4.5, bot, z + s_ * .5, 1, int(top - bot), 1)
            r.box(par, thorn, s_ * 5.5, top - 3, z, 1, 1, 1)
            r.box(par, thorn, s_ * 5.5, bot + 1, z, 1, 1, 1)
        r.box(par, thorn, 1.5, top + 1, z, 1, 1, 1)
    # neck: a tall column of bark wrapped in briar, a moss mane behind it
    r.bone('neck', (0, 17, -6), 'chest')
    r.box('neck', bark, 0, 17, -6, 5, 6, 5, {'front': lambda F_: [F_.px(i, j, (barkl, .1)) for j in range(1, F_.h - 1) for i in range(1, F_.w - 1)]})
    r.box('neck', bark2, 0, 23, -6, 4, 5, 4)
    r.box('neck', moss, 0, 19, -3, 3, 8, 2)
    for y in (18.5, 21, 23.5, 26):
        w = 6 if y < 22 else 5
        r.box('neck', vine, 0, y, -6, w, 1, w)
        r.box('neck', thorn, w / 2 + .5 * (y > 20), y, -6 + (y % 3 - 1), 1, 1, 1)
    r.bone('head', (0, 28, -6), 'neck')
    r.box('head', bark, 0, 26, -8, 4, 5, 5, {'front': lambda F_: pix(F_, ['dffd', 'eKKe'.replace('K', 'f'), 'ffff', 'dllf'], key) or [F_.px(0, 1, eye), F_.px(3, 1, eye)],
                                             'top': lambda F_: [F_.px(F_.w // 2, j, (mossd, 0)) for j in range(F_.h)]})
    r.box('head', barkl, 0, 25.5, -12.5, 3, 3, 5, {'front': lambda F_: pix(F_, ['fff', 'nnn', 'lll'], key), 'top': lambda F_: [F_.px(1, j, (bark, -.4)) for j in range(F_.h)]})
    r.box('head', hoof, 0, 26, -15.2, 3, 2, 1)
    r.box('head', vined, 0, 26.5, -10, 5, 1, 1)          # briar muzzle wrap
    r.box('head', thorn, 2.5, 27.5, -10, 1, 1, 1)
    r.bone('jaw', (0, 26, -10), 'head')
    r.box('jaw', bark2, 0, 24.5, -12.5, 2, 1, 4)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2.5, 29, -7), 'head')
        r.box('ear' + k, leaf, s * 4, 29, -7, 4, 1, 2, {'top': lambda F_: [F_.px(i, F_.h // 2, (leafl, .4)) for i in range(F_.w)]})
        tilt(r, 'ear' + k, mirror(s, (0, 0, -18)) if False else (0, 0, -s * 0 + 0))
    # the antler crown: a main beam leaning out, a brow tine, three branching tines, buds at the tips
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('antler' + k, (s * 1.5, 30, -7), 'head')
        r.box('antler' + k, horn, s * 1.5, 30, -7, 2, 5, 2)
        r.box('antler' + k, thorn, s * 2.6, 32, -7, 1, 1, 1)
        tilt(r, 'antler' + k, (0, 0, -s * 16))
        r.bone('beam2' + k, (s * 1.5, 35, -7), 'antler' + k)
        r.box('beam2' + k, horn, s * 1.5, 35, -7, 2, 4, 2)
        tilt(r, 'beam2' + k, (-6, 0, -s * 12))
        r.bone('beam3' + k, (s * 1.5, 39, -7), 'beam2' + k)
        r.box('beam3' + k, horn2, s * 1.5, 39, -7, 1, 3, 1)
        r.box('beam3' + k, bud, s * 1.5, 42, -7, 2, 2, 2)
        tilt(r, 'beam3' + k, (-10, 0, s * 8))
        r.bone('brow' + k, (s * 1.5, 31.5, -8), 'antler' + k)
        r.box('brow' + k, horn2, s * 1.5, 31.5, -8, 1, 4, 1)
        tilt(r, 'brow' + k, (-62, 0, 0))
        r.box('brow' + k, bud2, s * 1.5, 35.4, -8, 1, 1, 1)
        r.bone('tineA' + k, (s * 1.5, 36, -7), 'beam2' + k)
        r.box('tineA' + k, horn2, s * 1.5, 36, -7, 1, 4, 1)
        r.box('tineA' + k, bud2, s * 1.5, 40, -7, 1, 2, 1)
        tilt(r, 'tineA' + k, (0, 0, s * 48))
        r.bone('tineB' + k, (s * 1.5, 38, -7), 'beam2' + k)
        r.box('tineB' + k, horn2, s * 1.5, 38, -7, 1, 3, 1)
        r.box('tineB' + k, bud2, s * 1.5, 41, -7, 1, 1, 1)
        tilt(r, 'tineB' + k, (24, 0, -s * 40))
        r.bone('tineC' + k, (s * 1.5, 34, -7), 'antler' + k)
        r.box('tineC' + k, horn2, s * 1.5, 34, -7, 1, 3, 1)
        tilt(r, 'tineC' + k, (30, 0, s * 54))
    # legs: slender with hooves, briar at the knees
    for s, k in ((-1, 'R'), (1, 'L')):
        x = s * 2.7
        r.bone('legF' + k, (x, 11, -5), 'chest')
        r.box('legF' + k, bark, x, 6, -5, 3, 5, 3)
        r.bone('shinF' + k, (x, 6.5, -5), 'legF' + k)
        r.box('shinF' + k, bark2, x, 2, -5, 2, 5, 2)
        r.box('shinF' + k, vined, x, 5, -5, 3, 1, 3)
        r.box('shinF' + k, thorn, x + s * 1.8, 5.5, -5, 1, 1, 1)
        r.box('shinF' + k, hoof, x, 0, -5, 3, 2, 3)
        r.bone('legB' + k, (x, 12, 7), 'body')
        r.box('legB' + k, bark, x, 6, 7, 3, 7, 4)
        r.bone('shinB' + k, (x, 6.5, 8), 'legB' + k)
        r.box('shinB' + k, bark2, x, 3, 8, 2, 4, 2)
        r.box('shinB' + k, vined, x, 6, 8, 3, 1, 3)
        r.bone('pawB' + k, (x, 3, 8), 'shinB' + k)
        r.box('pawB' + k, bark2, x, 0, 8, 2, 3, 2)
        r.box('pawB' + k, hoof, x, 0, 8, 3, 2, 3)
    r.bone('tail', (0, 17.5, 9), 'body')
    r.box('tail', leaf, 0, 15, 10, 3, 4, 2, {'front': lambda F_: [F_.px(F_.w // 2, j, (leafl, .5)) for j in range(F_.h)]})
    r.box('tail', leafl, 0, 14, 10.5, 2, 2, 1)
    B = r.base
    B.update({'neck': (-34, 0, 0), 'head': (36, 0, 0), 'tail': (30, 0, 0), 'chest': (2, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['shinB' + k] = (22, 0, 0); B['pawB' + k] = (-22, 0, 0); B['ear' + k] = (0, 0, -s * 0)
    r.spring(['tail'], 2.2, .3, (1, 0, 1), 20)
    r.spring(['earL', 'earR'], 3.4, .28, (1, 0, 1), 20)
    r.spring(['antlerL', 'antlerR'], 3.0, .3, (1, 0, 1), 6)
    quad(r, A=.9, stride=24, knee=30, walk_len=.85, tail=(),
         extra_idle=lambda t: {'neck': (W(t, 2, 1, .1), W(t, 8, 1, .3), 0), 'tail': (W(t, 10, 2, .2), 0, 0)},
         extra_walk=lambda t: {'neck': (W(t, 3, 2, .3), W(t, 3), 0), 'tail': (W(t, 8, 2), 0, W(t, 6, 2, .25))})
    rear = {'chest': (-14, 0, 0), 'neck': (22, 0, 0), 'head': (-10, 0, 0), 'legFL': (-70, 0, 0), 'legFR': (-70, 0, 0), 'shinFL': (30, 0, 0), 'shinFR': (30, 0, 0),
            'legBL': (-8, 0, 0), 'legBR': (-8, 0, 0)}
    gore = {'chest': (14, 0, 0), 'neck': (-38, 0, 0), 'head': (-26, 0, 0), 'legFL': (-22, 0, 0), 'legFR': (-30, 0, 0), 'shinFL': (20, 0, 0), 'shinFR': (10, 0, 0),
            'legBL': (18, 0, 0), 'legBR': (18, 0, 0), 'body': (-4, 0, 0)}
    once(r, 'strike', .55, [(0, {}), (.3, rear), (.55, gore), (.75, gore), (1, {})], .55)
    awaken = {'chest': (-10, 0, 0), 'neck': (24, 0, 0), 'head': (-24, 0, 0), 'legFL': (30, 0, 0), 'legFR': (30, 0, 0)}
    once(r, 'awaken', .7, [(0, {'chest': (8, 0, 0), 'neck': (-20, 0, 0)}), (.5, awaken), (.8, shake(awaken, 3, 1)), (1, {})])
    clips_ok(r)
    return r


# ================================================================ WASP SWARM

def wasp_swarm():
    r = F.FRig('minion_wasp_swarm', 8105)
    black = Mat('black', '241c14', 'plain', grain=.7)
    amber = Mat('amber', 'eaa622', 'plain', grain=.7)
    fuzz = Mat('fuzz', 'c88a1a', 'fur', grain=.8, stain='5a3a0a', dirt='5a3a0a')
    abd = Mat('abd', 'x', 'stripe', a='f2b02a', b='241c14', band=2)
    wing = Mat('wing', 'e6ecdc', 'wing')
    sting = Mat('sting', 'ffb020', 'glow')
    eye = Mat('eye', 'ff5a18', 'glow')
    leg = Mat('leg', '3a2a1a', 'plain')
    r.bone('base', (0, 15, 0))
    queen = []

    def wasp(parent, name, cx, cy, cz, yaw, ph):
        """One wasp, about ten pixels long, facing -z, centred on (cx, cy, cz). Its bone is turned to fly along its orbit."""
        r.bone(name, (cx, cy, cz), parent)
        r.box(name, fuzz, cx, cy - 1.5, cz, 3, 3, 3, {'top': lambda F_: [F_.px(F_.w // 2, j, (black, 0)) for j in range(F_.h)]})   # thorax
        r.box(name, abd, cx, cy - 1.2, cz + 3.5, 2, 2, 4)                                                    # striped abdomen
        r.box(name, sting, cx, cy - .8, cz + 6, 1, 1, 1)                                                     # glowing stinger
        for sx in (-1, 1): r.box(name, leg, cx + sx * .8, cy - 3.2, cz, 1, 2, 1)
        r.box(name, black, cx, cy - 1.5, cz - 2.5, 2, 2, 2)
        for sx in (-1, 1):
            r.box(name, eye, cx + sx * 1, cy - .5, cz - 3.5, 1, 1, 1)
            r.box(name, black, cx + sx * .5, cy + .2, cz - 4.5, 1, 1, 1)                                     # antennae
        for sx, k in ((-1, 'R'), (1, 'L')):
            w = name + 'w' + k
            r.bone(w, (cx + sx * .5, cy, cz - .5), name)
            r.box(w, wing, cx + sx * 2.5, cy, cz, 4, 1, 3)
            tilt(r, w, (0, 0, -sx * 24))
            wings.append((w, sx, ph))
        tilt(r, name, (0, yaw, 0))
    wings, spins = [], []

    def ring(name, tilt_rot, radius, n, y0, dirn, ph0, yoff=0.):
        r.bone(name + 'T', (0, 15, 0), 'base')
        r.bone(name + 'S', (0, 15, 0), name + 'T')
        tilt(r, name + 'T', tilt_rot)
        spins.append((name, dirn))
        for q in range(n):
            th = 2 * math.pi * q / n + ph0
            x, z = radius * math.sin(th), radius * math.cos(th)
            yaw = math.degrees(math.atan2(-z, -x)) + (180 if dirn < 0 else 0)
            wasp(name + 'S', f'{name}{q}', x, 15 + y0 + 1.5 * math.sin(th * 2), z, yaw, q * .27 + ph0)
    ring('rA', (30, 0, 14), 10, 4, 0, 1, 0.)
    ring('rB', (-34, 0, -18), 12, 4, 0, -1, .8)
    ring('rC', (68, 0, 8), 7, 2, 0, 1, 1.9)
    # the queen hangs at the heart of the cloud: a slightly longer wasp that carries the head bone
    r.bone('body', (0, 15, 0), 'base')
    r.box('body', fuzz, 0, 13, 0, 4, 4, 4, {'top': lambda F_: [F_.px(F_.w // 2, j, (black, 0)) for j in range(F_.h)]})
    r.box('body', abd, 0, 13.5, 4.5, 3, 3, 5)
    r.box('body', sting, 0, 14, 8.5, 1, 1, 2)
    r.bone('head', (0, 15, -2), 'body')
    r.box('head', black, 0, 13.5, -4.5, 3, 3, 3)
    for sx in (-1, 1):
        r.box('head', eye, sx * 1.5, 14.5, -5.5, 1, 1, 1)
        r.box('head', black, sx * .8, 15, -7, 1, 1, 2)
    for sx, k in ((-1, 'R'), (1, 'L')):
        r.bone('qw' + k, (sx * .5, 15, -.5), 'body')
        r.box('qw' + k, wing, sx * 3.5, 15, 0, 6, 1, 4)
        tilt(r, 'qw' + k, (0, 0, -sx * 24))
        wings.append(('qw' + k, sx, 0.))
    LEN = 2.5

    def idle(t):
        p = {}
        for name, d in spins: p[name + 'S'] = (0, 360 * d * t, 0)
        for w, sx, ph in wings: p[w] = (0, 0, -sx * 36 * wave(t, 15, ph))
        p['body'] = (W(t, 3, 1, .1), 0, W(t, 3, 1, .4))
        p['head'] = (W(t, 5, 3), W(t, 8), 0)
        for n in ('rAT', 'rBT', 'rCT'): p[n] = (W(t, 4, 1, .3), 0, W(t, 4, 1, .7))
        p['base'] = (W(t, 3, 1, .5), 0, W(t, 3))
        return p
    loop(r, 'idle', LEN, idle)

    def walk(t):
        p = {'base': (-22, 0, 0), 'rAT': (W(t, 8, 2), 0, 0), 'rBT': (W(t, -8, 2, .3), 0, 0), 'rCT': (W(t, 10, 2, .6), 0, 0), 'body': (W(t, 6, 2), 0, 0), 'head': (-W(t, 4, 2), 0, 0)}
        return p
    loop(r, 'walk', .8, walk)
    dive = {'base': (-38, 0, 0), 'rAT': (-26, 0, 0), 'rBT': (-30, 0, 0), 'rCT': (-34, 0, 0), 'head': (20, 0, 0)}
    snap = {'base': (24, 0, 0), 'rAT': (22, 0, 0), 'rBT': (18, 0, 0), 'rCT': (-10, 0, 0), 'head': (-16, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.3, dive), (.55, snap), (.75, snap), (1, {})], .55)
    gather = {'rAT': (70, 0, 0), 'rBT': (-76, 0, 0), 'rCT': (40, 0, 0), 'base': (-10, 0, 0)}
    once(r, 'awaken', .7, [(0, gather), (.5, shake(gather, 4, 1)), (.85, {'base': (8, 0, 0)}), (1, {})])
    clips_ok(r)
    return r


# ================================================================ HOMUNCULUS

def homunculus():
    r = F.FRig('minion_homunculus', 8106)
    clay = Mat('clay', 'bf7c58', 'clay', grain=.8, stain='6a3a28', dirt='6a3a28')
    clayd = Mat('clayd', '8a5238', 'clay', grain=.8)
    claye = Mat('claye', 'd89a70', 'clay', grain=.7)
    brass = Mat('brass', 'd8a840', 'gold')
    brassd = Mat('brassd', '8a6420', 'gold')
    leather = Mat('leather', '5a3820', 'leather')
    leatherl = Mat('leatherl', '8a5a30', 'leather')
    glass = Mat('glass', '9fe8c8', 'glass')
    liquid = Mat('liquid', '36d060', 'glow')
    thread = '2a1a12'
    cork = Mat('cork', 'b08a58', 'wood')
    G = lit('c8ffb8')
    r.bone('base', (0, 5, 0))
    for s, k in ((-1, 'R'), (1, 'L')):
        x = s * 1.5
        r.bone('leg' + k, (x, 5, 0), 'base')
        r.box('leg' + k, clay, x, 2.5, 0, 2, 2, 2, {'front': lambda F_: F_.rect(0, F_.h - 1, F_.w, 1, thread)})
        r.bone('shin' + k, (x, 2.5, 0), 'leg' + k)
        r.box('shin' + k, claye, x, .5, 0, 2, 2, 2)
        r.box('shin' + k, brass, x, 2, 0, 3, 1, 3)
        r.box('shin' + k, leather, x, 0, -.5, 3, 1, 4)
    r.bone('body', (0, 5, 0), 'base')

    def torso(F_):
        cx = F_.w // 2
        for j in range(F_.h): F_.px(cx, j, thread) if j % 2 == 0 else None                       # the long stitched seam
        for j in range(1, F_.h, 2): F_.px(cx - 1, j, thread); F_.px(cx + 1, j, thread)
        pix(F_, ['..', ], {})
        F_.px(F_.w - 1, 0, (leatherl, 0)); F_.px(F_.w - 2, 1, (leatherl, 0)); F_.px(F_.w - 3, 2, (leatherl, 0)); F_.px(F_.w - 4, 3, (leatherl, 0))  # satchel strap
    r.box('body', clay, 0, 5, 0, 5, 5, 3, {'front': torso, 'back': lambda F_: [F_.px(F_.w // 2, j, thread) for j in range(0, F_.h, 2)]})
    r.box('body', brass, 0, 4.5, 0, 6, 1, 4)                                                            # belt
    r.box('body', glass, 0, 6.5, -1.6, 2, 2, 1)                                                          # chest vial
    r.box('body', liquid, 0, 6.8, -1.8, 1, 1, 1)
    r.bone('satchel', (-3, 6, 0), 'body')
    r.box('satchel', leather, -3.5, 3, 0, 2, 3, 4, {'front': lambda F_: F_.px(F_.w // 2, 0, (brass, 0))})
    r.box('satchel', leatherl, -3.5, 5.5, 0, 2, 1, 4)
    r.bone('head', (0, 10, 0), 'body')
    r.box('head', brass, 0, 10, 0, 4, 1, 4)                                                              # collar
    r.box('head', brassd, 0, 10, 0, 3, 1, 3) if False else None
    # the jar: a ring of glass, a green liquid with a painted floating brain, a brass lid and a cork
    def shell(F_):
        for i in range(1, F_.w - 1):
            for j in range(1, F_.h - 1): F_.px(i, j, None)
        for i, j in ((1, 1), (1, 2), (2, 1)): F_.px(i, j, (glass, 2.4))
    r.box('head', glass, 0, 11, 0, 8, 8, 8, {k: shell for k in ('front', 'back', 'left', 'right', 'top', 'bottom')})

    def liq(face):
        def f(F_):
            for j in range(F_.h):
                for i in range(F_.w):
                    F_.px(i, j, (liquid, -.4 + .35 * (j < 2) - .5 * (j >= F_.h - 2)))
            for i, j in ((1, 4), (4, 3), (3, 5), (4, 1)): F_.px(i, j, G)
            if face in ('front', 'left', 'right'):
                brain = ['.pP.', 'pPpP', '.pp.']
                key = {'p': (M('e8909c', 'skin'), 0), 'P': (M('f6b4bc', 'skin'), .3)}
                pix(F_, brain, key, 1, 2)
                F_.px(2, 4, (M('b0606c', 'skin'), 0))
        return f
    r.box('head', liquid, 0, 12, 0, 6, 6, 6, {k: liq(k) for k in ('front', 'back', 'left', 'right')})
    r.box('head', brass, 0, 19, 0, 8, 1, 8)
    r.box('head', cork, 0, 20, 0, 4, 1, 4)
    r.box('head', brassd, 0, 21, 0, 2, 1, 2)
    for s, k in ((-1, 'R'), (1, 'L')):
        x = s * 3.5
        r.bone('arm' + k, (x, 9.5, 0), 'body')
        r.box('arm' + k, clay, x, 6.5, 0, 2, 3, 2, {'front': lambda F_: F_.rect(0, 0, F_.w, 1, thread) if False else None})
        r.bone('fore' + k, (x, 6.5, 0), 'arm' + k)
        r.box('fore' + k, claye, x, 3.5, 0, 2, 3, 2)
        r.box('fore' + k, brass, x, 5.5, 0, 3, 1, 3)
        r.box('fore' + k, clayd, x, 2.5, 0, 2, 1, 2)
    B = r.base
    B.update({'head': (-3, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-8, 0, 12)); B['fore' + k] = (-24, 0, 0); B['leg' + k] = (6, 0, 0); B['shin' + k] = (10, 0, 0)
    r.spring(['satchel'], 2.2, .3, (1, 0, 1), 20)
    r.spring(['head'], 2.6, .22, (1, 0, 1), 12)
    loop(r, 'idle', 2.4, lambda t: {'base': (W(t, 5, 1, .2), 0, W(t, 4)), 'body': (W(t, 2, 1, .3), 0, W(t, 3, 1, .1)), 'head': (W(t, 5, 1, .5), W(t, 10, 1, .1), W(t, 5, 1, .3)),
                                    'legL': (W(t, 12, 1, .1), 0, 0), 'legR': (W(t, -12, 1, .1), 0, 0), 'shinL': (pos(t, 10), 0, 0), 'shinR': (pos(t, 10, 1, .5), 0, 0),
                                    'armL': (W(t, 8, 1, .4), 0, W(t, 6)), 'armR': (W(t, 8, 1, .9), 0, -W(t, 6)), 'satchel': (W(t, 10, 1, .6), 0, W(t, 8, 1, .2))})
    loop(r, 'walk', .8, lambda t: {'base': (-14, 0, 0), 'legL': (W(t, -34), 0, 0), 'legR': (W(t, 34), 0, 0), 'shinL': (pos(t, 36, 1, .25), 0, 0), 'shinR': (pos(t, 36, 1, .75), 0, 0),
                                   'armL': (W(t, 28), 0, 0), 'armR': (W(t, -28), 0, 0), 'head': (W(t, 5, 2, .2), W(t, 6), 0), 'body': (W(t, 3, 2), 0, 0)})
    coil = {'body': (12, 0, 0), 'head': (-14, 0, 0), 'armR': (-100, 0, 20), 'foreR': (-30, 0, 0), 'armL': (-30, 0, -10), 'legL': (-14, 0, 0), 'legR': (14, 0, 0)}
    hit = {'body': (-26, 0, 0), 'head': (20, 0, 0), 'armR': (-20, 0, 0), 'foreR': (-90, 0, 0), 'armL': (40, 0, 0), 'base': (-10, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.3, coil), (.55, hit), (.75, hit), (1, {})], .55)
    pop = {'body': (-16, 0, 0), 'head': (-22, 0, 0), 'armL': (-40, 0, -50), 'armR': (-40, 0, 50), 'foreL': (-20, 0, 0), 'foreR': (-20, 0, 0)}
    once(r, 'awaken', .7, [(0, {'body': (20, 0, 0), 'head': (24, 0, 0)}), (.5, pop), (.8, shake(pop, 4, 1)), (1, {})])
    clips_ok(r)
    return r


# ================================================================ the seven kept bodies: accessories added to the source rig

def recolour(tex, glow, col, k, glowcol):
    """Shift a source texture towards a palette colour (hue replaced, saturation blended) and retint its glow layer."""
    import colorsys
    px, gp = tex.load(), glow.load()
    r0, g0, b0 = (int(col[i:i + 2], 16) for i in (0, 2, 4))
    th, ts, tv = colorsys.rgb_to_hsv(r0 / 255, g0 / 255, b0 / 255)
    for y in range(tex.height):
        for x in range(tex.width):
            r, g, b, a = px[x, y]
            if a == 0: continue
            h, s_, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            h2 = th if k > .4 else h + (th - h) * k
            r2, g2, b2 = colorsys.hsv_to_rgb(h2 % 1, min(1, s_ * (1 - k) + ts * k), v * (1 - k * .15))
            px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), a)
    if glowcol:
        gc = tuple(int(glowcol[i:i + 2], 16) for i in (0, 2, 4))
        for y in range(glow.height):
            for x in range(glow.width):
                if gp[x, y][3] > 0: gp[x, y] = gc + (gp[x, y][3],)


class Patch:
    """Edits a copied rig in model space (the space tools/forms.py renders in: y grows downwards, the ground is y = 24, the
    front is -z). New boxes are painted with the same material painter as the authored rigs into free texture space; boxes of
    the source can be removed or dissolved into wisps. Rig and textures stay plain JSON and PNG."""

    def __init__(self, src, spec=None):
        import numpy as np
        self.np = np
        self.rig = json.loads((ASSETS / f'rigs/{src}.json').read_text())
        self.tex = Image.open(ASSETS / f'textures/entity/{src}.png').convert('RGBA')
        gp = ASSETS / f'textures/entity/{src}_glow.png'
        self.glow = Image.open(gp).convert('RGBA') if gp.exists() else Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        if spec: recolour(self.tex, self.glow, *spec)
        self.at = {'root': (0., 0., 0.)}
        for p_ in self.rig['parts']:
            a = self.at[p_['parent']]
            self.at[p_['name']] = tuple(a[i] + p_['pivot'][i] for i in range(3))
        self.used = (np.asarray(self.tex)[..., 3] > 0) | (np.asarray(self.glow)[..., 3] > 0)
        self.dummy = BS.Rig('patch', 1)
        self.dummy.glow = self.glow
        self.n = 0

    def remap(self, fn):
        """Recolour pixels of the source: fn(r, g, b) -> (r, g, b) or None to keep."""
        px = self.tex.load()
        for y in range(self.tex.height):
            for x in range(self.tex.width):
                r, g, b, a = px[x, y]
                if a:
                    c = fn(r, g, b)
                    if c: px[x, y] = tuple(c) + (a,)

    def part(self, name): return next(p_ for p_ in self.rig['parts'] if p_['name'] == name)

    def bone(self, name, parent, at):
        pa = self.at[parent]
        self.rig['parts'].append(dict(name=name, parent=parent, pivot=[at[i] - pa[i] for i in range(3)], boxes=[]))
        self.at[name] = tuple(at)

    def remove(self, bone, *idx):
        boxes = self.part(bone)['boxes']
        for i in sorted(idx, reverse=True): del boxes[i]

    def room(self, w, h):
        np = self.np
        m = self.used
        for y in range(0, 256 - h):
            for x in range(0, 256 - w):
                if not m[max(0, y - 1):y + h + 1, max(0, x - 1):x + w + 1].any(): return x, y
        raise AssertionError('texture full')

    def box(self, bone, mat, x, y, z, w, h, d, deco=None):
        """Corner (x, y, z) in model space, size (w, h, d) whole pixels."""
        assert all(isinstance(v, int) and v >= 1 for v in (w, h, d)), (bone, w, h, d)
        pv = self.at[bone]
        u, v = self.room(2 * (w + d), h + d)
        reg = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'left': (u, v + d, d, h), 'front': (u + d, v + d, w, h),
               'right': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}
        sp = dict(mat=mat, size=(w, h, d), frm=[x, y, z], deco=deco)
        self.dummy.paint(self.tex, reg, sp)
        self.used[v:v + h + d, u:u + 2 * (w + d)] = True
        self.part(bone)['boxes'].append([u, v, x - pv[0], y - pv[1], z - pv[2], w, h, d])

    def dissolve(self, bone, idx, fade=.6, keep_top=0):
        """Eat the lower part of a source box into wisps (ordered dither), leaving it standing at the top."""
        b = self.part(bone)['boxes'][idx]
        u, v, w, h, d = int(b[0]), int(b[1]), int(b[5]), int(b[6]), int(b[7])
        for (X, Y, A, C) in ((u, v + d, d, h), (u + d, v + d, w, h), (u + d + w, v + d, d, h), (u + 2 * d + w, v + d, w, h)):
            for j in range(C):
                t = (j / max(1, C - 1) - (1 - fade)) / fade
                if t <= 0: continue
                for i in range(A):
                    order = [0, 2, 3, 1][(i % 2) * 2 + (j % 2)]
                    if (order + 1) / 4 <= t * 1.05:
                        self.tex.putpixel((X + i, Y + j), (0, 0, 0, 0)); self.glow.putpixel((X + i, Y + j), (0, 0, 0, 0))
        for (X, Y, A, C) in ((u + d + w, v, w, d),):
            for j in range(C):
                for i in range(A): self.tex.putpixel((X + i, Y + j), (0, 0, 0, 0)); self.glow.putpixel((X + i, Y + j), (0, 0, 0, 0))

    def save(self, name):
        (ASSETS / f'rigs/{name}.json').write_text(json.dumps(self.rig))
        self.tex.save(ASSETS / f'textures/entity/{name}.png')
        self.glow.save(ASSETS / f'textures/entity/{name}_glow.png')


def mat(name, base, pat='plain', **o): return Mat(name, base, pat, **o)


def anim_tail(p, bone, clip_names=('idle', 'walk', 'strike', 'awaken')):
    pass


def patched_blood_guard(P):
    """Grave Knight -> Blood Guard: bat-wing crest and a blood gem on the helm, spiked pauldrons, a long cape and a kite shield."""
    crim = mat('crim', 'a01a2c', 'metal', stain='3a0a10', dirt='3a0a10')
    crimd = mat('crimd', '5a0e1a', 'metal')
    blk = mat('blk', '2a1218', 'metal')
    gold = mat('gold', 'd0a040', 'gold')
    cape = mat('cape', '7a0e1e', 'tatter', rag=4)
    gem = mat('gem', 'ff3a50', 'glow')
    P.remove('plume', 0)
    for s in (-1, 1):
        x = 3 if s > 0 else -4
        P.box('head', crimd, x, -10, -.5, 1, 6, 3)
        P.box('head', crim, x + s, -13, .5, 1, 4, 2)
        P.box('head', blk, x + 2 * s, -15, 1, 1, 3, 1)
        x = 6 if s > 0 else -7
        P.box('chest', blk, x, -3.5, -1, 1, 4, 1)
        P.box('chest', blk, x + (1 if s > 0 else -1), -2.5, 1.5, 1, 3, 1)
        P.box('chest', crimd, 3.5 if s > 0 else -9.5, 1.5, -3, 6, 1, 6)
    P.box('head', gem, -1, -5.5, -3.6, 2, 2, 1)
    P.box('head', gold, -3, -7.4, -3.4, 6, 1, 1)
    P.box('chest', cape, -4, 0, 2.6, 8, 17, 1)
    P.box('chest', gold, -4, 0, 2.5, 8, 1, 1)
    field = mat('field', 'b01c30', 'metal')
    rim = mat('rim', '2a1a1e', 'metal')

    def drop(F_):
        cx, cy = F_.w // 2, F_.h // 2 - 1
        for q, (dx, dy) in enumerate(((0, -2), (-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (0, 1))):
            F_.px(cx + dx, cy + dy, lit('ff4a5e') if q != 5 else lit('ffb0b8'))
        for i in range(1, F_.w - 1): F_.px(i, 1, (gold, 0))
    P.box('handL', rim, -9.2, 7, -5, 1, 13, 10)
    P.box('handL', field, -10.2, 8, -4, 1, 11, 8, {'right': drop, 'left': drop})


def patched_grave_thrall(P):
    """Plague Zombie -> Grave Thrall: a shroud-wrapped head, a noose, a linen binding and the shovel that dug the grave."""
    linen = mat('linen', 'cbbf9e', 'tatter', rag=3, stain='5a4a30', dirt='5a4a30')
    linend = mat('linend', '8a7a58', 'cloth')
    rope = mat('rope', '8a6a3a', 'wood')
    iron = mat('iron', '5a5e66', 'metal', stain='3a2a24', dirt='3a2a24')
    wood = mat('wood', '7a5230', 'wood')
    soil = mat('soil', '4a3220', 'stone')
    P.box('head', linen, -3.5, -3.4, -3.5, 7, 2, 7)
    P.box('head', linend, -3.5, -1.2, -3.5, 7, 1, 7)
    P.box('head', linen, -2.5, -4.4, -2.5, 5, 1, 5)
    P.box('chest', rope, -4.5, 1.2, -3, 9, 1, 6)
    P.box('chest', rope, 1, 2.2, -3.4, 1, 6, 1)
    P.box('chest', linen, -4.5, 5, -3, 9, 3, 6)
    P.box('chest', linend, -4.5, 8, -3, 9, 1, 6)
    P.box('handR', wood, 4.5, 6, -.5, 1, 16, 1)
    P.box('handR', iron, 3.5, 21, -1, 3, 5, 1)
    P.box('handR', iron, 3.5, 20, -1, 3, 1, 2) if False else None
    P.box('handR', soil, 4, 25.5, -1, 2, 1, 2)


def patched_drowned_choir(P):
    """Drowned Sailor -> Drowned Chorister: no hat, a crown of glowing coral, a barnacled bell where the anchor was."""
    coral = mat('coral', 'd8788a', 'stone', cell=4)
    coralg = mat('coralg', '7ae8e0', 'glow')
    brass = mat('brass', 'b89a48', 'gold')
    verd = mat('verd', '3a9a8a', 'gold')
    shell = mat('shell', 'e8dcc4', 'bone', ring=3)
    P.remove('head', 2, 3)
    for i, (x, h) in enumerate(((-3.5, 3), (-1.5, 5), (.5, 4), (2.5, 3))):
        P.box('head', coral, x, -5 - h, -2.5 + (i % 2), 1 + (i % 2), h, 1 + (i % 2))
        P.box('head', coralg, x, -6 - h, -2.5 + (i % 2), 1, 1, 1)
    P.box('head', coral, -3, -5.5, -3, 6, 1, 6)
    for s in (-1, 1): P.box('chest', shell, 5 if s > 0 else -7, -2, -2, 2, 2, 4)
    P.remove('anchor', *range(len(P.part('anchor')['boxes'])))
    P.box('anchor', verd, 4.5, 22, -2, 2, 1, 4)
    P.box('anchor', brass, 3.5, 23, -3, 4, 4, 6)
    P.box('anchor', verd, 3.5, 25, -3, 4, 1, 6) if False else None
    P.box('anchor', brass, 2.5, 27, -4, 6, 2, 8)
    P.box('anchor', coralg, 4.5, 29, -.5, 2, 2, 1)


def patched_draugr_archer(P):
    """Crypt Archer -> Draugr Archer: a fur mantle, ram horns, rune-lit bindings and a frost-rimed quiver."""
    fur = mat('fur', 'c4ccd8', 'fur', shag=True, grain=.8)
    furd = mat('furd', '7a8498', 'fur', grain=.8)
    horn = mat('horn', 'd8d0b8', 'bone', ring=3)
    rune = mat('rune', '8ac8ff', 'glow')
    P.box('chest', fur, -5, 0, -2.5, 10, 3, 5)
    P.box('chest', furd, -5.5, 1, -2.2, 11, 2, 4)
    for s in (-1, 1):
        P.box('chest', fur, 3.5 if s > 0 else -7.5, -1, -2, 4, 3, 4)
        x = 3 if s > 0 else -4
        P.box('head', horn, x, -6, -1, 1, 3, 2)
        P.box('head', horn, x + s, -8, -1, 1, 3, 2)
        P.box('head', horn, x + 2 * s, -9, -.5, 1, 2, 1)
    for i in range(3): P.box('chest', rune, -1.5 + i * 1.5 if False else -3 + i * 2, 4 + (i % 2), -2.2, 1, 1, 1)
    P.box('chest', furd, -3.5, 8.5, -2.2, 7, 1, 4)
    P.box('chest', rune, -.5, 8.5, -2.8, 1, 1, 1)


def patched_pine_bear(P):
    """Bjornheim werebear -> Pine Bear: a spruce mantle on its shoulders, moss on the crown, no woad, pine-cone fetishes."""
    pine = mat('pine', '1f5a30', 'fur', shag=True, grain=.8, stain='0c2414', dirt='0c2414')
    pinel = mat('pinel', '3a8a44', 'fur', shag=True, grain=.7)
    moss = mat('moss', '5a8a3a', 'fur', grain=.9)
    cone = mat('cone', '7a5230', 'bone', ring=2)
    snow = mat('snow', 'e8f0f4', 'fur', grain=.7)
    import colorsys

    def woad(r, g, b):
        # the blue war paint and sashes of the werebear become moss and lichen, so no trace of Bjornheim's woad is left
        if b > r + 25 and b > g:
            h, s_, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            r2, g2, b2 = colorsys.hsv_to_rgb(.27, min(1, s_ * .9), v * .9)
            return int(r2 * 255), int(g2 * 255), int(b2 * 255)
    P.remap(woad)
    P.box('chest', pine, -8.5, -12.5, -4, 17, 2, 10)
    P.box('chest', pine, -7, -14, -3.5, 14, 2, 9)
    P.box('chest', pinel, -5, -15.5, -3, 10, 2, 8)
    P.box('chest', snow, -3, -16.5, -2.5, 6, 1, 6)
    P.box('chest', pine, -8.5, -9.5, 3, 17, 3, 3)
    for s in (-1, 1):
        P.box('chest', pinel, 9 if s > 0 else -12, -12, -2, 3, 2, 5)
        P.box('chest', cone, 5 if s > 0 else -7, -6, -5.6, 2, 3, 2)
    P.box('head', moss, -3, -16.8, -7, 6, 2, 6)
    P.box('head', pinel, -2, -18, -6, 4, 1, 4)


def patched_angel_ward(P):
    """Dawn knight -> Radiant Ward: a ray crown, a sunburst tower shield and a spear of light."""
    gold = mat('gold', 'e0b850', 'gold')
    pearl = mat('pearl', 'f4f0e4', 'metal')
    ray = mat('ray', 'ffe27a', 'glow')
    for i, (x, h) in enumerate(((-3, 3), (-1.5, 4), (0, 5), (1.5, 4), (3, 3))):
        P.box('head', ray if i == 2 else gold, x - .5, -5 - h, -1, 1, h, 1)
    P.box('head', gold, -3.5, -5.4, -3.9, 7, 1, 1)
    field = mat('field', 'efe9d8', 'metal')

    def sun(F_):
        cx, cy = F_.w // 2, F_.h // 2
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)): F_.px(cx + dx, cy + dy, lit('ffe27a'))
        for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2), (0, -3), (0, 3), (-3, 0), (3, 0)): F_.px(cx + dx, cy + dy, (gold, 1))
    P.box('handL', gold, -10.2, 6, -5, 1, 14, 10)
    P.box('handL', field, -11.2, 7, -4, 1, 12, 8, {'left': sun, 'right': sun})
    # a sword of light held point up, bright enough to read against the wings
    P.box('handR', gold, 7, 11, -.5, 1, 4, 1)
    P.box('handR', gold, 5.5, 10, -1, 4, 1, 2)
    P.box('handR', ray, 6.5, -3, -.5, 2, 13, 1)
    P.box('handR', pearl, 7, -5, -.5, 1, 2, 1)


def patched_shadow_clone(P):
    """Nightblade -> Shadow Clone: a cracked mirror mask, legs and cloak dissolving into wisps, drifting shards of shadow."""
    glass = mat('mask', 'c8b8ff', 'glass')
    crack = mat('crack', '9a6aff', 'glow')
    wisp = mat('wisp', '3a2468', 'wisp', fade=.85)
    wispl = mat('wispl', '5a3a98', 'wisp', fade=.9)

    def mask(F_):
        for i, j in ((3, 1), (3, 2), (4, 3), (4, 4), (5, 4), (2, 5)): F_.px(i, j, lit('9a6aff'))
        for i in (2, 5): F_.px(i, 3, lit('ffffff'))
    P.box('head', glass, -3, -6.5, -4.5, 6, 6, 1, {'front': mask})
    for s in (-1, 1):
        P.box('chest', wisp, 4 if s > 0 else -7, 6, 1, 3, 12, 1)
        P.box('chest', wispl, 5 if s > 0 else -7.5, 16, 1.5, 2, 8, 1)
    P.box('chest', wisp, -2, 11, 2, 4, 14, 1)
    for bn in ('shinR', 'shinL'): P.dissolve(bn, 0, .75)
    for bn in ('tailFL', 'tailFR', 'tailBL', 'tailBR'): P.dissolve(bn, 0, .8)
    P.box('chest', crack, -9, -4, -1, 1, 1, 1)
    P.box('chest', crack, 8, 3, 2, 1, 1, 1)
    P.box('chest', crack, -8, 14, 0, 1, 1, 1)


PATCHED = dict(blood_guard=('fiend_grave_knight', patched_blood_guard, ('9a1428', .55, 'ff3048')),
               grave_thrall=('fiend_plague_zombie', patched_grave_thrall, ('8a9a9c', .5, None)),
               drowned_choir=('fiend_drowned_sailor', patched_drowned_choir, ('2a8a96', .35, '7ae8e0')),
               draugr_archer=('fiend_crypt_archer', patched_draugr_archer, ('4a5a8a', .45, '9ab8ff')),
               pine_bear=('form_bjorn_2', patched_pine_bear, None),
               angel_ward=('form_dawn_2', patched_angel_ward, None),
               shadow_clone=('form_nightblade_1', patched_shadow_clone, ('1a1230', .5, '9a6aff')))


# ================================================================ preview sheet

GREY = (122, 124, 128, 255)
KINDS_JAVA = ROOT / 'src/main/java/br/noctis/Minions.java'
ORDER = ['blood_guard', 'grave_thrall', 'drowned_choir', 'draugr_archer', 'frost_wolf', 'spirit_wolf', 'ravager_wolf', 'wasp_swarm', 'thorn_stag',
         'pine_bear', 'angel_ward', 'homunculus', 'shadow_clone']


def kinds():
    """id -> (name, hitbox w, h, model scale), read from Minions.java."""
    out = {}
    for m in re.finditer(r'new Kind\("(\w+)", "([^"]+)", "[^"]+", "[^"]+", \d+, \d+, [\d.]+, ([\d.]+)f, ([\d.]+)f, ([\d.]+),', KINDS_JAVA.read_text(encoding='utf8')):
        out[m.group(1)] = (m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5)))
    return out


def tile(img, S, box=None):
    return img


def view(mid, yaw, pitch, S, rot=None, k=1.):
    rig, tex, glow = F.load('minion_' + mid)
    return F.render(rig, tex, rot if rot is not None else F.pose(rig), yaw, pitch, S, glow=glow, night=1., k=k, size=(72, 62), ground=54)


def cropped(ims, pad=3, minh=0):
    """Crop a row of renders to one shared box (same vertical window, each cell as wide as its content)."""
    boxes = [im.getbbox() or (0, 0, 8, 8) for im in ims]
    top = max(0, min(b[1] for b in boxes) - pad)
    bot = min(ims[0].height, max(b[3] for b in boxes) + pad)
    return [im.crop((max(0, b[0] - pad), top, min(im.width, b[2] + pad), bot)) for im, b in zip(ims, boxes)]


def sheet(out, ids=None, S=8, strike=(.18, .4, .58, .8), rows_per=None):
    ids = ids or ORDER
    K = kinds()
    font = ImageFont.load_default(size=22)
    small = ImageFont.load_default(size=16)
    rows = []
    for mid in ids:
        rig, tex, glow = F.load('minion_' + mid)
        k = K[mid][3]
        fr = [view(mid, 0, 8, S, k=k), view(mid, -90, 6, S, k=k), view(mid, -38, 14, S, k=k)]
        strikes = [view(mid, -62, 10, S, F.pose(rig, 'strike', u), k) for u in strike]
        cells = cropped(fr + strikes)
        gap = 10
        W_ = sum(c.width for c in cells) + gap * (len(cells) + 1) + 190
        H_ = max(c.height for c in cells) + 2 * gap
        row = Image.new('RGBA', (W_, H_), GREY)
        d = ImageDraw.Draw(row)
        d.text((10, 10), K[mid][0], fill=(255, 255, 255, 255), font=font)
        d.text((10, 38), mid, fill=(30, 30, 34, 255), font=small)
        d.text((10, 60), 'hitbox %.2fx%.2f\nscale %.2f' % (K[mid][1], K[mid][2], k), fill=(30, 30, 34, 255), font=small)
        x = 190
        for c in cells:
            row.alpha_composite(c, (x, H_ - gap - c.height)); x += c.width + gap
        rows.append(row)
    W_ = max(r.width for r in rows)
    sheet_ = Image.new('RGBA', (W_, sum(r.height + 6 for r in rows)), (96, 98, 102, 255))
    y = 0
    for r in rows:
        sheet_.alpha_composite(r, (0, y)); y += r.height + 6
    sheet_.convert('RGB').save(out)
    return sheet_


def walk_strip(mid, out, S=6, n=8):
    rig, tex, glow = F.load('minion_' + mid)
    k = kinds()[mid][3]
    ims = [view(mid, -90, 6, S, F.pose_at(rig, 'walk', q / n), k) for q in range(n)]
    cells = cropped(ims)
    W_ = sum(c.width for c in cells) + 8 * (n + 1)
    img = Image.new('RGBA', (W_, max(c.height for c in cells) + 16), GREY)
    x = 8
    for c in cells:
        img.alpha_composite(c, (x, img.height - 8 - c.height)); x += c.width + 8
    img.convert('RGB').save(out)


BUILD = dict(frost_wolf=frost_wolf, spirit_wolf=spirit_wolf, ravager_wolf=ravager_wolf, thorn_stag=thorn_stag, wasp_swarm=wasp_swarm, homunculus=homunculus)


def build_all(only=None):
    for mid, fn in BUILD.items():
        if only and mid not in only: continue
        export(fn(), 'minion_' + mid)
    for mid, (src, fn, spec) in PATCHED.items():
        if only and mid not in only: continue
        P = Patch(src, spec)
        fn(P)
        P.save('minion_' + mid)
        print('minion', mid, '<-', src, '+', sum(len(p_['boxes']) for p_ in P.rig['parts']), 'boxes')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--sheet' in a:
        sheet(a[a.index('--sheet') + 1])
    else:
        build_all(a or None)
