"""Marks of the 72 fiends (mobs 17).  Two layers:

  AUTO   a family painter: every large face of every box gets one or two marks chosen by the material (wounds on flesh, rivets and
         scratches on plate, tally and stains on cloth, cracks on bone and stone, frost on ice) with the colours and the kind of wound of
         the creature's own theme (THEME).  Choice and position hash from the rig, so every fiend differs and two runs agree.
  HAND   marks written by hand for the creatures that carry a story or a signature (a banner, a brand, a trophy, a face).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosses import lit, KIND
import mob17_paint as P
import mob17_lib as L

h2 = P.h2
M = P.MARKS

# id -> (wound kind, wound colour, spatter colour, glyph).  wound kinds: gash, rot, burn, puncture
THEME = {
    'thorn_stalker': ('gash', '7a0f1a', '3a0a12', 'tree'), 'mourner': ('rot', '3a3050', '2a2038', 'drop'), 'blood_leech': ('gash', '7a0f1a', '5a0a14', 'drop'),
    'ivory_ghoul': ('rot', '8a7a50', '6a5a38', 'skull'), 'glass_wraith': ('gash', '6a8ad8', 'b8d0ff', 'eye'), 'cinder_imp': ('burn', 'c8601e', '2a1a14', 'sun'),
    'spire_gargoyle': ('gash', '3a2a5a', '8a7a9a', 'wing'), 'frost_wight': ('gash', '5a8ab8', 'd8f0ff', 'star'), 'ash_revenant': ('burn', '8a8f99', '2a2628', 'x'),
    'dune_flagellant': ('gash', '7a2a1a', 'b8946a', 'cross'), 'feral_vampire': ('gash', '7a0f1a', '3a0a12', 'fang'), 'wild_werewolf': ('gash', '6a1a1a', '2a1a12', 'paw'),
    'ghoul': ('rot', '3a4a28', '2a2a1a', 'skull'), 'vampire_bat': ('gash', '7a0f1a', '2a0a10', 'fang'), 'zealot_hunter': ('burn', 'c8601e', '2a1a14', 'sun'),
    'wendigo': ('gash', '5a8ab8', 'd8f0ff', 'skull'), 'wailing_spirit': ('rot', '5a7a9a', 'd8f0ff', 'drop'), 'plague_zombie': ('rot', '5a6a2a', '2a3010', 'skull'),
    'bloated_corpse': ('rot', '5a6a2a', '2a3010', 'drop'), 'grave_knight': ('gash', '5a1a1e', '3a2a20', 'cross'), 'crypt_archer': ('rot', '6a5a40', '3a3028', 'skull'),
    'briar_hound': ('gash', '7a0f1a', '3a0a12', 'tree'), 'rose_widow': ('gash', '9a1a3a', '5a0a1a', 'tree'), 'willow_wretch': ('rot', '3a4a2a', '2a3020', 'tree'),
    'tear_moth': ('rot', '6a5a8a', 'd8d0f0', 'drop'), 'drowned_sailor': ('rot', '3a5a5a', '8a9a9a', 'x'), 'gore_manta': ('gash', '7a0f1a', '5a0a14', 'wing'),
    'gore_crawler': ('gash', '8a1a28', '5a0a14', 'drop'), 'sinew_flayer': ('gash', '9a2a3a', '5a0a14', 'x'), 'vein_spinner': ('gash', '7a0f1a', '3a0a12', 'eye'),
    'clot_golem': ('gash', '7a0f1a', '3a0a12', 'drop'), 'charnel_crow': ('gash', '5a1018', '2a1a1c', 'skull'), 'pit_butcher': ('gash', '7a0f1a', '3a0a12', 'x'),
    'lantern_angler': ('gash', '5a8ad8', 'b8d0ff', 'eye'), 'echo_wretch': ('rot', '5a6a8a', 'b8c8e8', 'ring'), 'ossuary_brute': ('rot', '8a7a50', '6a5a38', 'skull'),
    'bone_chorister': ('rot', '8a7a50', '6a5a38', 'crescent'), 'shard_dancer': ('gash', '6a8ad8', 'e8f0ff', 'diamond'), 'glass_heron': ('gash', '6a8ad8', 'e8f0ff', 'eye'),
    'ember_toad': ('burn', 'c8601e', '2a1a14', 'sun'), 'fen_wisp': ('burn', 'c8801e', '5a3a14', 'sun'), 'obsidian_sentinel': ('burn', 'c8601e', '1a1620', 'gate'),
    'spire_harpy': ('gash', '6a2a8a', '2a1a3a', 'wing'), 'rime_wraith': ('gash', '5a8ab8', 'f0faff', 'star'), 'winter_hound': ('gash', '5a8ab8', 'f0faff', 'paw'),
    'ice_ghoul': ('rot', '4a6a8a', 'e0f4ff', 'skull'), 'frozen_knight': ('gash', '5a8ab8', 'f0faff', 'cross'), 'salt_husk': ('rot', '8a7a6a', 'f0ece8', 'x'),
    'crystal_scorpion': ('gash', '8a7ad8', 'f0eaff', 'diamond'), 'dune_scarab': ('gash', '8a6a1a', 'e8c860', 'diamond'), 'censer_monk': ('burn', 'c8901e', 'e8c860', 'ring'),
    'feral_scout': ('gash', '7a0f1a', '3a0a12', 'fang'), 'feral_brute': ('gash', '7a0f1a', '3a0a12', 'fang'), 'vampire_matriarch': ('gash', '7a0f1a', '3a0a12', 'drop'),
    'young_werewolf': ('gash', '6a1a1a', '2a1a12', 'paw'), 'scarred_werewolf': ('gash', '6a1a1a', '2a1a12', 'paw'), 'packlord_werewolf': ('gash', '6a1a1a', '2a1a12', 'paw'),
    'gravedigger': ('rot', '4a3a22', '3a2a1a', 'x'), 'swamp_ghoul': ('rot', '3a5a28', '2a3a20', 'skull'), 'plague_doctor': ('rot', '5a6a2a', '2a3010', 'cross'),
    'plague_hulk': ('rot', '5a6a2a', '2a3010', 'drop'), 'zealot_marksman': ('burn', 'c8601e', '2a1a14', 'sun'), 'zealot_pyrebearer': ('burn', 'c8601e', '2a1a14', 'sun'),
    'crypt_arbalist': ('rot', '6a5a40', '3a3028', 'cross'), 'pyre_archer': ('burn', 'c8601e', '2a1a14', 'sun'), 'grave_champion': ('gash', '5a1a1e', '3a2a20', 'cross'),
    'grave_herald': ('rot', '5a6a8a', '3a4058', 'ring'), 'mirror_double': ('gash', '6a8ad8', 'e8f0ff', 'diamond'), 'ferryman': ('rot', '3a4a6a', '8a9ac0', 'ring'),
    'mist_weaver': ('rot', '5a6a8a', 'e0e8f4', 'eye'), 'lantern_moth': ('rot', '5a8a6a', 'c8f4d8', 'eye'), 'silver_stag': ('gash', '6a8ad8', 'e8f0ff', 'crescent'),
}
SKIP = ('glow', 'void', 'flame')


def _kind(m):
    return m.o.get('kind') or KIND.get(m.pat, 'skin')


def hexc(c):
    return '%02x%02x%02x' % tuple(int(x) for x in c)


def tone(m, lvl):
    """A tone of the material's own ramp, so a mark never leaves the palette of the part it sits on."""
    from bosses import shade
    return hexc(shade(m.base, lvl))


def signature(sp, f, F, k, wk, wc, gl, m):
    """The mark of the creature on its chest: a brand or tattoo on flesh, a device on cloth, plate, stone or bone, and a wound or crack on the back."""
    if sp['bone'] not in ('chest', 'body') or sp.get('nth') != 0 or f not in ('front', 'back'): return
    A, C = F.w, F.h
    if A < 8 or C < 8: return
    dark, light = tone(m, -2.8), tone(m, 2.6)
    skinlike = k in ('skin', 'flesh', 'hide', 'ring', 'fur', 'hair', 'membrane')
    if f == 'front':
        if skinlike: L.glyph(F, gl, .5, .42, tone(m, -1.6), 1)                                       # tattoo / brand, a shade darker than the hide
        else: L.glyph(F, gl, .5, .4, light, 1, edge=dark)                                              # device, lit from the top left
    else:
        if skinlike: L.wound(F, .3 + .4 * h2(A, C, 7), .5, 1.3, wk, col=wc)
        else: L.crack(F, .3 + .4 * h2(A, C, 9), 0, 9, dark, drift=(.1, 1), branch=True)


def auto(name, sp, f, F):
    """The family painter (see the module docstring).  Only fiends (rig names fiend_*).  Every mark is a tone of the part's own
    material (scratches lighter, stains darker) and only skin, flesh and fur take the creature's wound colour."""
    if not name.startswith('fiend_') or f == 'bottom': return
    m = sp['mat']
    if m.emit or m.pat in SKIP: return
    A, C = F.w, F.h
    if A * C < 20 or min(A, C) < 3: return
    key = name[6:]
    wk, wc, sc, gl = THEME.get(key, ('gash', '5a1018', '3a2a2a', 'cross'))
    k = _kind(m)
    signature(sp, f, F, k, wk, wc, gl, m)
    seed = int(sp['frm'][0] * 3 + sp['frm'][1] * 7 + sp['frm'][2] * 5) + {'front': 1, 'back': 2, 'left': 3, 'right': 4, 'top': 5}[f] * 31
    big = A * C >= 48
    if h2(seed, A * 7 + C, F.salt) > (.7 if big else .35): return
    pick = int(h2(seed, 3, F.salt + 1) * 100)
    u = .2 + .6 * h2(seed, 5, F.salt)
    v = .2 + .55 * h2(seed, 6, F.salt)
    dark, light, mid = tone(m, -2.6), tone(m, 2.2), tone(m, -1.2)
    if k in ('skin', 'flesh', 'hide', 'ring'):
        if pick < 30: L.wound(F, u, v, 1.0 + .5 * big, wk, col=wc, tag=seed)
        elif pick < 55 and A >= 4: L.scar(F, (u * .6, v * .5), (u * .6 + .3, v * .5 + .35), c=light, edge=dark, amp=.3, tag=seed)
        elif pick < 72 and big: L.bite(F, u, v, wc, 1.6)
        elif pick < 86 and f in ('front', 'back') and A >= 5: L.stitches(F, (.5, .15), (.5, .85), dark, 2, 1)
        else: L.spatter(F, dark, 5 + 3 * big, (0, 0, 1, 1), 1, seed)
    elif k == 'cloth':
        if pick < 30 and big: L.patch(F, u * .6, v * .6, 2.2, 2, mid, dark)
        elif pick < 62: L.crease(F, .35 + .3 * h2(seed, 8, F.salt))
        elif pick < 80 and f in ('front', 'back') and A >= 5: L.stitches(F, (.5, .05), (.5, .95), dark, 3, 1)
        else: L.spatter(F, dark, 6 + 3 * big, (0, .3, 1, 1), 1, seed)
    elif k in ('fur', 'hair'):
        if pick < 45 and big: L.scar(F, (u * .5, v * .4), (u * .5 + .25, v * .4 + .35), c=light, edge=dark, amp=.3, tag=seed)
        elif pick < 70 and big: L.claws(F, u * .6, v * .4, 3, 4 + 2 * big, dark, 1.0, .3, seed)
        else: L.spatter(F, dark, 5, (0, 0, 1, 1), 1, seed)
    elif k == 'leather':
        if pick < 40 and A >= 4: L.rivets(F, v, 2, light, dark, 1)
        elif pick < 75: L.crease(F, .3 + .4 * h2(seed, 8, F.salt))
        else: L.claws(F, u * .5, v * .4, 2, 4, dark, 1.0, .3, seed)
    elif k in ('metal', 'chain', 'cage', 'gold', 'magma'):
        if pick < 40 and A >= 5: L.rivets(F, .15 + .6 * h2(seed, 9, F.salt), 3, light, dark, 1)
        elif pick < 80: L.wobbly(F, (u * .5, v * .3), (u * .5 + .35, v * .3 + .4), light, .25, 1, seed)
        else: L.spatter(F, dark, 5, (0, .3, 1, 1), 1, seed)
    elif k == 'bone':
        if pick < 60: L.crack(F, u, 0, 5 + 2 * big, dark, drift=(.1, 1), tag=seed)
        else: L.spatter(F, mid, 5, (0, 0, 1, 1), 1, seed)
    elif k == 'stone':
        L.crack(F, u, 0, 6, dark, drift=(.15, 1), tag=seed)
    elif k in ('glass', 'porcelain'):
        if pick < 60: L.crack(F, u, 0, 6, light, drift=(.2, 1), tag=seed, branch=True)
    elif k == 'membrane':
        L.crack(F, u, 0, 5, dark, drift=(.1, 1), tag=seed)


P.AUTO.append(auto)



def mark(rig, bone, nth, faces=None):
    def deco(fn):
        M.setdefault('fiend_' + rig, []).append((bone, nth, faces, fn))
        return fn
    return deco


# ---- the flat families first: each gets structure, not noise ----------------------------------------------------------------------
# Ghoul: a starved corpse eater.  Ribs and hip bones through grey-green skin, a face with sunk eyes and a ruined jaw.
@mark('ghoul', 'head', 0, ('front',))
def _(F, f):
    L.shadeband(F, 'h', 0, .8, -.9)                                                                    # brow ridge shadow
    for u in (.22, .78):                                                                               # one lit texel per eye in a sunk dark socket
        L.dot(F, u, .2, '2a3020'); L.dot(F, u, .42, lit('f4e840')); L.dot(F, u, .62, '3a4430')
    L.wobbly(F, (.2, .64), (.8, .64), '4a5a3c', .2, 1, 3)


@mark('ghoul', 'chest', 0, ('front',))
def _(F, f):
    for k in range(4): L.wobbly(F, (.12, .22 + .17 * k), (.88, .26 + .17 * k), '4c5840', .3, 1, k)      # ribs
    L.wound(F, .72, .7, 1.0, 'rot', col='3a4a22')


@mark('ghoul', 'chest', 0, ('back',))
def _(F, f):
    for k in range(6): L.dot(F, .5, .1 + .14 * k, '4c5840')                                            # the spine
    L.crack(F, .25, .2, 8, '3a4a30', drift=(.2, 1))


# Mourner: a veiled widow.  Lace hem, a tear-streaked face behind the veil, grey hands.
@mark('mourner', 'head', 0, ('front',))
def _(F, f):
    L.shadeband(F, 'h', 0, .7, -.7)
    L.eyes(F, .25, .75, .46, lit('e4f4ff'), '140c1c', w=1, h=1.4)
    for u in (.25, .75): L.line(F, (u, .68), (u, .92), 'c8c0e0')                                       # tear tracks, the only bright thing on her
    L.mouth(F, .5, .85, 1.4, '3a2034', teeth=None)


@mark('mourner', 'skirtF', 0, ('front', 'back'))
def _(F, f):
    L.hem(F, 1, '2a2234', '6a5a82', 2, 'dots')                                                         # lace
    L.crease(F, .4); L.crease(F, .7)
    L.spatter(F, '8a7a9a', 8, (0, 0, 1, .5), 1, 5)                                                     # grave-dust


# Lantern moth: powdered wings with veins and eyespots, a fur collar.
@mark('lantern_moth', 'wingR', 0, ('front', 'back'))
def _(F, f):
    for k in range(5): L.wobbly(F, (.08, .5), (.95, .06 + .2 * k), '7a8ab8', .25, 1, k)               # veins from the root
    L.glyph(F, 'ring', .62, .5, '4a5a98', 1); L.glyph(F, 'eye', .62, .5, lit('eef8ff'), 1)
    L.spatter(F, 'f4f8ff', 26, (0, 0, 1, 1), 1, 4); L.hem(F, 1, '2e3470', '6a7ab8', 2, 'zig')


@mark('lantern_moth', 'wingR2', 0, ('front', 'back'))
def _(F, f):
    for k in range(4): L.wobbly(F, (.08, .5), (.95, .1 + .26 * k), '6a7ab0', .25, 1, k + 7)
    L.glyph(F, 'ring', .6, .5, '3a4a88', 1); L.spatter(F, 'f4f8ff', 18, (0, 0, 1, 1), 1, 9)


@mark('lantern_moth', 'body', 0, ('front',))
def _(F, f):
    L.spatter(F, 'f4f2ff', 14, (0, 0, 1, 1), 1, 6); L.crease(F, .5)


# Mirror double: a shattered glass man.  Fracture fans, a bright diagonal sheen, a worn silver frame.
@mark('mirror_double', 'chest', 0, ('front', 'back'))
def _(F, f):
    L.crack(F, .3, .25, 10, 'f4f4ff', drift=(.5, 1), branch=True); L.crack(F, .75, 0, 8, '3a3870', drift=(-.4, 1), branch=True)
    L.line(F, (.0, .9), (.55, .0), 'f0f0ff'); L.line(F, (.12, 1.0), (.66, .12), 'd0d0f8')              # sheen


@mark('mirror_double', 'head', 0, ('front',))
def _(F, f):
    L.crack(F, .5, 0, 9, '2a2850', drift=(.2, 1), branch=True); L.line(F, (.1, .95), (.5, .1), 'f0f0ff')
    L.eyes(F, .3, .7, .5, lit('f8f8ff'), pupil='3a3870', w=2.0, h=1.6)


@mark('mirror_double', 'head', 0, ('back', 'left', 'right'))
def _(F, f):
    L.crack(F, .4, 0, 8, '2a2850', drift=(.3, 1), branch=True); L.line(F, (.0, .9), (.6, .0), 'e8e8ff')


# Charnel crow: a carrion bird with a bare skull face, shabby shroud scrap tied to its leg.
@mark('charnel_crow', 'head', 0, ('front',))
def _(F, f):
    L.crack(F, .5, .0, 5, '5a5040', drift=(0, 1))
    L.eyes(F, .3, .7, .45, '12080a', pupil=None, w=1.8, h=1.8); L.dot(F, .3, .45, lit('d83030')); L.dot(F, .7, .45, lit('d83030'))


@mark('charnel_crow', 'body', 0, ('top', 'left', 'right', 'front', 'back'))
def _(F, f):
    for k in range(6): L.wobbly(F, (.1 + .15 * k, .05), (.18 + .15 * k, .95), '4a4a60', .3, 1, k)      # feather rows
    L.spatter(F, '8a2028', 6, (0, 0, 1, 1), 1, 6)                                                       # carrion blood on the breast
