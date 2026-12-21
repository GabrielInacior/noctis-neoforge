"""Marks of the townsfolk (mobs 17): wear that tells the trade.  The NPC painters (tools/townsfolk.py) already draw each faction's dress and
face; this adds what a life of work leaves on cloth, leather and skin, in tones of the garment's own ramp: soot and burns on a smith,
stains in the faction's gem colour on an alchemist, ink on a scholar, a mended patch on a merchant, brocade on a noble."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mob17_paint as P
import mob17_lib as L
from mob17_marks_fiends import tone, hexc, _kind

h2 = P.h2
ROLE_WORDS = ('merchant', 'smith', 'alchemist', 'scholar', 'noble')
GEM = {}


def role_of(name):
    for r in ROLE_WORDS:
        if r in name: return r
    return None


def gem_of(name):
    import townsfolk as TF
    for fid, f in TF.FAC.items():
        if name.startswith('npc_' + fid): return f['gem'], f['trim']
    return 'a02030', 'd8b050'


def auto(name, sp, f, F):
    if not name.startswith('npc_') or f == 'bottom': return
    m = sp['mat']
    if m.emit or m.pat in ('glow', 'flame', 'void'): return
    A, C = F.w, F.h
    if A * C < 14 or min(A, C) < 2: return
    k = _kind(m)
    role = role_of(name)
    gem, trim = gem_of(name)
    seed = int(sp['frm'][0] * 3 + sp['frm'][1] * 7 + sp['frm'][2] * 5) + {'front': 1, 'back': 2, 'left': 3, 'right': 4, 'top': 5}[f] * 31
    front_torso = sp['bone'] in ('chest', 'body') and f == 'front'
    if h2(seed, A * 7 + C, F.salt) > (.75 if A * C >= 40 else .4): return
    pick = int(h2(seed, 3, F.salt + 1) * 100)
    u = .2 + .6 * h2(seed, 5, F.salt)
    v = .25 + .5 * h2(seed, 6, F.salt)
    dark, light, mid = tone(m, -2.4), tone(m, 2.0), tone(m, -1.1)
    if k in ('skin',):
        if sp['bone'] == 'head': return                                 # faces are drawn by hand in townsfolk.py
        if pick < 50 and role == 'smith': L.wound(F, u, v, .9, 'burn', col='8a3a24')
        elif pick < 60: L.scar(F, (u * .6, v * .5), (u * .6 + .25, v * .5 + .3), c=light, edge=mid, amp=.2, tag=seed)
        else: L.spatter(F, mid, 3, (0, 0, 1, 1), 1, seed)
    elif k == 'cloth':
        if front_torso:
            if role == 'smith': L.spatter(F, '1c1814', 9, (0, .3, 1, 1), 1, seed); return
            if role == 'alchemist': L.spatter(F, gem, 6, (0, .4, 1, 1), 1, seed); return
            if role == 'scholar': L.spatter(F, '1a2a5a', 5, (0, .3, 1, 1), 1, seed); return
            return
        if pick < 22 and A >= 4 and C >= 4: L.patch(F, u * .6, v * .6, 2, 2, mid, dark)
        elif pick < 52: L.crease(F, .3 + .4 * h2(seed, 8, F.salt))
        elif pick < 70 and A >= 5: L.stitches(F, (.5, .1), (.5, .9), dark, 3, 1)
        elif role == 'smith': L.spatter(F, '1c1814', 7, (0, .3, 1, 1), 1, seed)
        elif role == 'alchemist': L.spatter(F, gem, 4, (0, .4, 1, 1), 1, seed)
        else: L.spatter(F, dark, 6, (0, .3, 1, 1), 1, seed)
    elif k == 'leather':
        if pick < 35 and A >= 4: L.rivets(F, v, 3, light, dark, 1)
        elif pick < 70: L.crease(F, .3 + .4 * h2(seed, 8, F.salt))
        else: L.spatter(F, dark, 4, (0, .3, 1, 1), 1, seed)
    elif k in ('metal', 'gold', 'chain'):
        if pick < 60: L.wobbly(F, (u * .5, v * .3), (u * .5 + .3, v * .3 + .35), light, .2, 1, seed)
        else: L.spatter(F, dark, 4, (0, .3, 1, 1), 1, seed)
    elif k in ('fur', 'hair'):
        L.spatter(F, dark, 4, (0, 0, 1, 1), 1, seed)


P.AUTO.append(auto)
