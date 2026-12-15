"""Author the faction townsfolk rigs (npc_<faction>_<role> and the npc_<faction> fallback) as Blockbench projects.

    python tools/townsfolk.py                    writes blockbench/npc_*.bbmodel, exports them (same code as
                                                 blockbench/export.py, restricted to npc_*) and the eye / vial glow maps
    python tools/townsfolk.py vesper_noble ...   only those rigs
    python tools/townsfolk.py --render DIR [..]  review sheets: views, every clip, true size next to a villager
    python tools/townsfolk.py --gallery          docs/gallery/townsfolk-0.3.png (needs the 26.1 client jar for the
                                                 vanilla villager and vindicator; the jar is read, never copied)

Reuses the material painter of tools/bosses.py and the renderer of tools/forms.py (imported, not modified).
DenizenRenderer draws these at scale 1 with PactModel: box UV on 256x256, rotation-only bones, dense linear keys.

People of the pact, not monsters: player-sized (feet at 0, crown of the head at 31), legs 12, torso 10, head 8.
  vampires       pale skin, red eyes (emissive), tailcoats or robes and the high collar of the dynasties
  werewolf folk  tanned skin, wolf ears, a bushy tail, fur mantles and trims, pale glowing eyes
  hunters        Victorian greatcoats and hats (Dawn Order) or sand robes and hoods (Penitent Order), plain eyes
Roles carry one readable prop each: merchant pack and coin purse, smith apron and hammer, alchemist goggles and
glowing vials, scholar spectacles and an open book, noble cape, crown and cane or staff.

Clips (PactModel.setupAnim): idle carries the base pose (held props), walk adds a stride on top, strike is the
role gesture (it only plays on attackTime) and awaken is the greeting played in the first 0.7 s after spawning.
"""
import base64, json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as BS
import forms as FM
from bosses import Mat, lit, mirror, sides, merge, W, pos, wave, SIDES
from forms import FRig, pix, M, loop, once

ROOT = Path(__file__).resolve().parents[1]
BB = ROOT / 'blockbench'
ASSETS = ROOT / 'src/main/resources/assets/noctis'
ROLES = ['merchant', 'smith', 'alchemist', 'scholar', 'noble']
CLIPS = ['idle', 'walk', 'strike', 'awaken']

# ================================================================ factions
# kind: v vampire, w werewolf folk, h hunter. garb: the faction's everyday dress.
FAC = dict(
    vesper=dict(name='House Vesper', kind='v', garb='tail', skin='dcd0d6', eye='ff3048', white='f2dade', hair='1c1018',
                coat='2c1219', inner='b51a32', trim='e3b04b', shirt='ece4d8', trou='1e141c', boot='1a0e12', metal='e3b04b',
                gem='d01830', mouth='5a1020', collar='5e0e1e'),
    frostfang=dict(name='Frostfang', kind='w', garb='fur', skin='c8987a', eye='7fe0ff', white='eef6fa', hair='c8d2de',
                   fur='e4ecf4', furd='8698b0', coat='3c5270', inner='2c3d55', trim='5fc6ff', shirt='c8b89a', trou='4a3a2c',
                   boot='3e2c20', metal='c8d4e0', gem='5fc6ff', mouth='6a3030'),
    dawn=dict(name='Dawn Order', kind='h', garb='great', skin='d6a888', iris='3e6a96', white='f4f0e8', hair='7a4a22',
              coat='e4d8bc', inner='7a5230', trim='f5c542', shirt='f4eee0', trou='3e3228', boot='5a3a1e', metal='d8a838',
              gem='f5c542', mouth='8a4a3a', hat='3a2a1c'),
    thorns=dict(name='Court of Thorns', kind='v', garb='tail', skin='e4d4d8', eye='ff2a5a', white='f2dade', hair='5a1418',
                coat='1a3524', inner='b0143c', trim='c8a070', shirt='e8dcd0', trou='121c16', boot='100c0e', metal='c8a070',
                gem='e0204c', mouth='5a1020', collar='0e2216', thorn='2a1a1e', leaf='2e6a34'),
    pale=dict(name='Pale Dynasty', kind='v', garb='robe', skin='eeeaf0', eye='ff4a6a', white='f6eef2', hair='c4cadc',
              coat='e4dcc8', inner='7894e0', trim='c8d4ee', shirt='f8f6f0', trou='b8b4b0', boot='7a8098', metal='d0dcf0',
              gem='9fb7ff', mouth='7a3a4a', collar='c8d4ee'),
    cinder=dict(name='Cinder Pact', kind='v', garb='tail', skin='b8aeac', eye='ff8a2a', white='e8d8cc', hair='161212',
                coat='2c2624', inner='e8601a', trim='ff8a2a', shirt='4a3e38', trou='1e1818', boot='0e0a0a', metal='5e5854',
                gem='ff7a1e', mouth='3a1410', collar='2a201c'),
    ashen=dict(name='Ashen Pack', kind='w', garb='fur', skin='c8b8aa', eye='bfe6ff', white='eef2f4', hair='7a7e86',
               fur='aeb2ba', furd='5c6068', coat='54565e', inner='3c3e44', trim='8a8f99', shirt='8a8478', trou='302e2e',
               boot='2a2626', metal='d8ccb0', gem='bfe6ff', mouth='5a3030', rag=True),
    penitent=dict(name='Penitent Order', kind='h', garb='hood', skin='c89670', iris='3a2a1a', white='f0e8dc', hair='4a3020',
                  coat='d6c298', inner='e0a428', trim='e8b840', shirt='e8dcc0', trou='a08a64', boot='6a4a2a', metal='c89a3a',
                  gem='e0b040', mouth='7a4a34'),
)
FACTIONS = list(FAC)
# Who is a woman: a mix in every faction so the five people of a town never read as clones.
FEM = {('vesper', 'alchemist'), ('vesper', 'noble'), ('frostfang', 'merchant'), ('frostfang', 'scholar'), ('dawn', 'alchemist'),
       ('dawn', 'merchant'), ('thorns', 'merchant'), ('thorns', 'noble'), ('pale', 'scholar'), ('pale', 'noble'), ('cinder', 'alchemist'),
       ('cinder', 'merchant'), ('ashen', 'alchemist'), ('ashen', 'noble'), ('penitent', 'scholar'), ('penitent', 'alchemist')}
# Grey hair for the old ones.
OLD = {('vesper', 'scholar'), ('frostfang', 'noble'), ('dawn', 'scholar'), ('thorns', 'scholar'), ('cinder', 'scholar'),
       ('ashen', 'scholar'), ('penitent', 'noble'), ('frostfang', 'smith')}
BEARD = {('frostfang', 'smith'), ('frostfang', 'noble'), ('dawn', 'smith'), ('dawn', 'scholar'), ('ashen', 'smith'), ('ashen', 'scholar'),
         ('penitent', 'smith'), ('penitent', 'noble'), ('cinder', 'smith'), ('dawn', 'noble')}
MOUSTACHE = {('vesper', 'merchant'), ('thorns', 'smith'), ('pale', 'merchant'), ('frostfang', 'alchemist')}


def C(f, k): return f[k]


# ---- variants: every role exists in three looks, 0 the original, 1 and 2 two more people of the
# same trade (a different body, age, hair, beard and dress colour), so a market never repeats a face.
VAR = 0  # the variant being built; the painting code reads it


def _hsl(h, dh=0.0, dl=0.0, ds=0.0):
    import colorsys
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, l, ss = colorsys.rgb_to_hls(r, g, b)
    hh = (hh + dh / 360.0) % 1.0
    l = max(0.04, min(.96, l + dl))
    ss = max(0.0, min(1.0, ss + ds))
    r, g, b = colorsys.hls_to_rgb(hh, l, ss)
    return '%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))


HAIR = ['1c1410', '3a2418', '6a3a20', '8a5a30', 'b88a50', 'd8c088', '8a2a1a', '2a2230', 'c8c8d0']


def variant_look(f, var, seed):
    """A copy of a faction's palette for variant 1 or 2: hair, dress and skin shift a little, the
    faction's identity (trim, metal, eyes, gem) stays."""
    if not var:
        return f
    g = dict(f)
    rnd = __import__('random').Random(seed * 31 + var)
    g['hair'] = rnd.choice(HAIR) if f['kind'] != 'w' or var == 2 else _hsl(f['hair'], 0, .12)
    sign = 1 if var == 1 else -1
    for k, dh, dl in (('coat', 16, .05), ('inner', -20, .03), ('shirt', 0, -.04), ('trou', 8, .03)):
        if k in g:
            g[k] = _hsl(g[k], sign * dh, sign * dl)
    if 'skin' in g:
        g['skin'] = _hsl(g['skin'], 0, sign * .05)
    if 'fur' in g and var == 2:
        g['fur'], g['furd'] = g['furd'], g['fur']
    return g


# ================================================================ body

HY = 23          # neck: head from 23 to 31
TOP = 12         # hips


def build(fid, role, var=0):
    global VAR
    VAR = var
    seed = 7000 + 50 * FACTIONS.index(fid) + (ROLES.index(role) + 1 if role else 0)
    f = variant_look(FAC[fid], var, seed)
    kind, garb = f['kind'], f['garb']
    name = (f'npc_{fid}_{role}' if role else f'npc_{fid}') + (f'_{var}' if var else '')
    r = FRig(name, seed + 977 * var)
    # variant 1 flips who presents as a woman, variant 2 flips who is old and how broad they stand
    fem = ((fid, role) in FEM) ^ (var == 1)
    old = ((fid, role) in OLD) ^ (var == 2)
    burly = ((role == 'smith' or kind == 'w') and not fem) ^ (var == 2 and role != 'smith')
    aw = 4 if burly else 3
    ax = 4 + aw / 2
    robe = garb in ('robe', 'hood') or role == 'scholar'
    # ---- materials
    skin = Mat('skin', f['skin'], 'skin', grain=.7)
    hairc = 'b8b4b8' if old else f['hair']
    if old and kind == 'v': hairc = 'd8d4dc'
    hair = Mat('hair', hairc, 'hair', grain=.35)
    pat = 'tatter' if f.get('rag') else 'dune' if garb == 'hood' else 'cloth'
    coat = Mat('coat', f['coat'], pat, rag=2, period=4, stain='2a2218', grain=.75)
    inner = Mat('inner', f['inner'], 'cloth', grain=.7)
    trim = Mat('trim', f['trim'], 'cloth', grain=.6)
    shirt = Mat('shirt', f['shirt'] if role != 'smith' else {'v': 'cfc4b8', 'w': 'c4b496', 'h': 'd4c8b0'}[kind], 'cloth', grain=.6)
    trou = Mat('trou', f['trou'], 'cloth', grain=.55)
    boot = Mat('boot', f['boot'], 'leather', grain=.7)
    metal = Mat('metal', f['metal'], 'gold' if f['metal'] in ('e3b04b', 'd8a838', 'c8a070', 'c89a3a') else 'metal')
    leather = Mat('leather', '5a3a24' if kind != 'v' else '2a1a18', 'leather', grain=.7)
    gemc = f['gem']
    fur = Mat('fur', f.get('fur', 'd8d0c0'), 'fur', shag=True, grain=.8)
    furd = Mat('furd', f.get('furd', '8a7a6a'), 'fur', grain=.8)
    eye = lit(f['eye']) if kind in 'vw' else (M(f['iris']), 0)
    cloth = Mat('sleeve', f['coat'], 'cloth', grain=.75)
    torso_m = shirt if role == 'smith' else coat if pat == 'cloth' else cloth
    sleeve_m = shirt if role == 'smith' else cloth
    fore_m = skin if role == 'smith' else cloth
    hand_m = Mat('glove', '3a2418', 'leather') if role == 'smith' else skin
    # ---- legs
    r.bone('base', (0, TOP, 0))
    FM.legs2(r, 2, TOP, 6, trou, trou, w=4, d=4, foot=boot, parent='base')
    for s, k in ((-1, 'R'), (1, 'L')):
        # boots reach the knee; werewolf folk wrap them in fur, hunters lace them
        r.box('shin' + k, boot, s * 2, 2, 0, 4, 4, 4, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (boot, .9)),
                                                                                 [F.px(1 + (j % 2), j, (boot, -1.2)) for j in range(1, F.h)] if kind == 'h' else None)})
        if kind == 'w': r.box('shin' + k, fur, s * 2, 5, 0, 5, 2, 5)
        if garb == 'hood':
            for j in (1, 3): r.box('shin' + k, Mat('wrap', 'c8b48a', 'cloth'), s * 2, j, 0, 5, 1, 5)
    # ---- body
    r.bone('body', (0, TOP, 0), 'base')
    r.box('body', trou, 0, TOP - 1.5, 0, 8, 3, 4)
    r.bone('chest', (0, TOP + 1, 0), 'body')

    def torso_front(F):
        paint_front(F, f, role, fem, dict(coat=coat, inner=inner, trim=trim, shirt=shirt, metal=metal, leather=leather, skin=skin, fur=fur))

    def torso_back(F):
        c = F.w // 2
        if role != 'smith':
            for j in range(F.h): F.px(c - 1 + (j > 6), j, (torso_m, -.9))
        if role == 'merchant': return
        if garb == 'great': F.rect(0, F.h - 2, F.w, 1, (leather, 0))
    r.box('chest', torso_m, 0, TOP + 1, 0, 8, 10, 4, deco={'front': torso_front, 'back': torso_back})
    # ---- belt
    belt_c = Mat('belt', '3a2216' if kind != 'v' else '1a1014', 'leather')
    if garb == 'hood':
        rope = Mat('rope', 'b8985a', 'wood')
        r.box('body', rope, 0, TOP, 0, 9, 1, 5, deco={'front': lambda F: (F.px(F.w // 2, 0, (rope, -1)), F.px(F.w // 2 + 1, 0, (rope, 1)))})
        r.bone('cord', (1.5, TOP, -2.6), 'body')
        r.box('cord', rope, 1.5, TOP - 5, -2.7, 1, 5, 1, deco={'front': lambda F: [F.px(0, j, (rope, -.8 if j % 2 else .6)) for j in range(F.h)]})
        r.box('cord', Mat('knot', 'a8884a', 'wood'), 1.5, TOP - 6, -2.7, 1, 1, 1)
    elif garb != 'robe':
        r.box('body', belt_c, 0, TOP, 0, 9, 1, 5, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 1, (metal, .8)), F.px(F.w // 2, 0, (metal, -.6)))})
    else:
        sash = Mat('sash', f['inner'], 'cloth')
        r.box('body', sash, 0, TOP, 0, 9, 1, 5, deco={'front': lambda F: F.rect(F.w // 2 - 1, 0, 2, 1, (metal, .8))})
        r.bone('sash', (2, TOP, -2.6), 'body')
        r.box('sash', sash, 2, TOP - 5, -2.7, 2, 5, 1, deco={'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, (metal, 0)), F.px(0, 0, (sash, .8)))})
    # ---- skirts: tails, flaps, robes, kilts
    springs = []
    capes = []
    flaps = {}
    if robe:
        rc = coat if garb in ('robe', 'hood') else Mat('gown', f['coat'], 'cloth')
        for n, z, w in (('robeF', -2.5, 8), ('robeB', 2.5, 8)):
            r.bone(n, (0, TOP + .5, z), 'body')

            def hem(F, n=n):
                F.rect(0, F.h - 1, F.w, 1, (trim, -.2) if garb != 'hood' else (coat, -1.2), keep=True)
                if n == 'robeF' and garb != 'hood':
                    F.rect(F.w // 2 - 1, 0, 2, F.h - 1, (inner, 0), keep=True)
                    for j in range(1, F.h - 1, 3): F.px(F.w // 2 - 1, j, (metal, .6))
                if n == 'robeF' and garb == 'hood': F.rect(F.w // 2 - 1, 0, 3, F.h, (inner, -.2), keep=True)
            r.box(n, rc, 0, 1, z, w, TOP - .5, 1, deco={'front' if z < 0 else 'back': hem})
            springs.append(n)
        flaps = dict(robeF=-1, robeB=1)
        for s, k in ((-1, 'R'), (1, 'L')):
            n = 'robe' + k
            r.bone(n, (s * 4.3, TOP + .5, 0), 'body')
            r.box(n, rc, s * 4.3, 1, 0, 1, TOP - .5, 4, deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, (rc, -1.2), keep=True)) for sd in ('left', 'right')})
            springs.append(n)
    elif garb == 'tail' and role != 'smith':
        for s, k in ((-1, 'R'), (1, 'L')):
            n = 'tail' + k
            r.bone(n, (s * 2, TOP + 1, 2.4), 'body')
            r.box(n, coat, s * 2.1, 4, 2.5, 4, 9, 1, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, (inner, -.6)),
                                                           'back': lambda F, s=s: (F.rect(0 if s > 0 else F.w - 1, 0, 1, F.h, (coat, -1)),
                                                                                   F.rect(0, F.h - 1, F.w, 1, (coat, -1.4)))})
            springs.append(n)
    elif garb == 'great' and role != 'smith':
        for s, k in ((-1, 'R'), (1, 'L')):
            n = 'tail' + k
            r.bone(n, (s * 2, TOP + 1, 2.4), 'body')
            r.box(n, coat, s * 2.1, 3, 2.5, 4, 10, 1, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, (inner, -.2)),
                                                            'back': lambda F: (F.rect(0, F.h - 1, F.w, 1, (trim, -.3)), F.rect(0, F.h - 2, F.w, 1, (coat, -.8)))})
            n2 = 'flap' + k
            r.bone(n2, (s * 2.5, TOP + 1, -2.4), 'body')
            r.box(n2, coat, s * 2.6, 3, -2.5, 3, 10, 1, deco={'front': lambda F, s=s: (F.rect(F.w - 1 if s > 0 else 0, 0, 1, F.h, (trim, 0)),
                                                                                       F.rect(0, F.h - 1, F.w, 1, (trim, -.3)))})
            springs += [n, n2]
            flaps[n2] = 'leg' + k
    elif garb == 'fur' and role != 'smith':
        for n, z in (('kiltF', -2.5), ('kiltB', 2.5)):
            r.bone(n, (0, TOP + .5, z), 'body')
            r.box(n, coat, 0, 7, z, 8, 5, 1, deco={'front' if z < 0 else 'back': lambda F: (F.rect(0, F.h - 1, F.w, 1, (furd, .3)),
                                                                                        [F.px(i, F.h - 2, (furd, -.3)) for i in range(0, F.w, 2)])})
            springs.append(n)
        flaps = dict(kiltF=-1, kiltB=1)
    # ---- werewolf folk: tail
    if kind == 'w':
        prev = 'body'
        for q, (n, w, d) in enumerate([('tail', 3, 4), ('tail2', 4, 4), ('tail3', 3, 3)]):
            z = 2.5 + 3.6 * q
            r.bone(n, (0, TOP + .5 - 1.6 * q, z), prev)
            m = fur if q == 2 else furd
            r.box(n, m, 0, TOP - 1 - 1.6 * q - w / 2, z + d / 2, w, w, d)
            prev = n
        springs += ['tail', 'tail2', 'tail3']
    # ---- head
    r.bone('head', (0, HY, 0), 'chest')
    head_paint(r, f, fid, role, fem, old, dict(skin=skin, hair=hair, eye=eye, fur=fur, furd=furd, coat=coat, inner=inner, trim=trim,
                                               metal=metal))
    # ---- arms
    FM.arms2(r, ax, HY, sleeve_m, fore_m, hand_m, aw, 5, 5, d=aw, parent='chest', hand=2)
    for s, k in ((-1, 'R'), (1, 'L')):
        if role == 'smith':
            # rolled sleeves and leather gauntlet cuffs
            r.box('arm' + k, shirt, s * ax, HY - 6, 0, aw + 1, 2, aw + 1, deco={sd: (lambda F: [F.px(i, 0, (shirt, .7)) for i in range(F.w)]) for sd in SIDES})
            r.box('fore' + k, Mat('cuff', '4a2e1c', 'leather'), s * ax, HY - 12, 0, aw + 1, 2, aw + 1)
        else:
            cuff = fur if kind == 'w' else trim if garb in ('great', 'robe') else shirt
            r.box('fore' + k, cuff, s * ax, HY - 11, 0, aw + 1, 1 + (kind == 'w'), aw + 1,
                  deco={sd: (lambda F: [F.px(i, F.h - 1, (cuff, -.8)) for i in range(0, F.w, 2)]) for sd in SIDES} if cuff is shirt else None)
    # ---- garb over the shoulders
    if garb == 'tail' and role not in ('smith',):
        # the high collar of the vampire dynasties, standing behind the head
        col = Mat('collar', f['collar'], 'cloth')
        hi = 7 if role == 'noble' else 5
        r.box('chest', col, 0, HY - 1, 4.5, 12 if role == 'noble' else 10, hi, 1,
              deco={'front': lambda F: (F.rect(0, 0, F.w, F.h, (inner, -.4)), [F.px(i, 0, (trim, .2)) for i in range(F.w)]),
                    'back': lambda F: (F.rect(0, 0, F.w, 1, (col, .8)), F.rect(0, 0, 1, F.h, (col, -1)), F.rect(F.w - 1, 0, 1, F.h, (col, -1)))})
        for s in (-1, 1): r.box('chest', col, s * 4.5, HY - 1, 2.5, 1, hi - 1, 3)
        if fid == 'thorns':
            th = Mat('thorn', f['thorn'], 'bone', ring=2)
            for x in (-5, -2, 1, 4): r.box('chest', th, x + .5, HY + hi - 1, 4.5, 1, 1 + (x in (-2, 1)), 1)
    if garb == 'robe' and role not in ('smith',):
        col = Mat('collar', f['collar'], 'metal')
        r.box('chest', col, 0, HY - 1, 4.5, 12, 7, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, F.h, (inner, -.2)),
                                                                                [F.px(i, 0, (col, 1)) for i in range(F.w)]),
                                                            'back': lambda F: [F.px(i, j, (col, 1.2)) for i in range(1, F.w - 1, 2) for j in range(1, F.h - 1, 2)]})
        for s in (-1, 1): r.box('chest', col, s * 4.5, HY - 1, 2.5, 1, 5, 3)
    if garb == 'great' and role not in ('smith',):
        # Inverness capelet over the shoulders, a sun brooch at the throat
        cap = Mat('capelet', f['coat'], 'cloth')
        r.box('chest', cap, 0, HY - 4, .5, 2 * ax + aw + 1, 4, 6, deco={sd: (lambda F: (F.rect(0, F.h - 1, F.w, 1, (trim, -.2)), F.rect(0, F.h - 2, F.w, 1, (cap, -.9)))) for sd in SIDES})
        r.box('chest', metal, 0, HY - 2, -2.6, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, (metal, 1.4)), F.px(1, 1, (metal, -1)), F.px(1, 0, (Mat('g', f['gem'], 'gold'), .6)))})
    if garb == 'fur' and role not in ('smith',):
        r.box('chest', fur, 0, HY - 3, .3, 2 * ax + aw - 1, 4, 6)
        r.box('chest', Mat('toggle', f['metal'], 'bone', ring=2), 0, HY - 3, -3, 1, 2, 1)
    if garb == 'hood':
        # a short shoulder cape in saffron under the hood
        cap = Mat('mozz', f['inner'], 'cloth')
        r.box('chest', cap, 0, HY - 3, .4, 2 * ax + aw - 1, 3, 6, deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, (cap, -1.2))) for sd in SIDES})
    # ---- role props
    props(r, f, fid, role, fem, ax, aw, dict(coat=coat, inner=inner, trim=trim, shirt=shirt, metal=metal, leather=leather, skin=skin, fur=fur,
                                            furd=furd, hair=hair), springs, capes)
    animate(r, f, role, fem, ax, springs, capes, flaps)
    return r


# ================================================================ torso fronts

def paint_front(F, f, role, fem, m):
    """The 8x10 front of the torso: the faction's dress, then what the role adds over it."""
    garb, c = f['garb'], F.w // 2
    coat, inner, trim, shirt, metal, leather, skin = (m[k] for k in ('coat', 'inner', 'trim', 'shirt', 'metal', 'leather', 'skin'))
    gem = (M(f['gem'], 'gold'), .3)
    if role == 'smith':
        # shirt open at the throat; the apron is a box over it
        F.rect(c - 1, 0, 2, 2, (skin, 0)); F.px(c - 1, 2, (skin, -.8))
        return
    if garb == 'tail':
        F.rect(2, 0, 4, F.h, (inner, 0))
        for j in range(F.h): F.px(2, j, (inner, .7)); F.px(5, j, (inner, -.9))
        F.rect(3, 0, 2, 3, (shirt, .5)); F.px(3, 2, (shirt, -.5)); F.px(4, 2, (shirt, -.9)); F.px(3, 3, (shirt, -.3))
        F.px(4, 1, gem)
        for j in (5, 7): F.px(3, j, (metal, 1)); F.px(4, j, (inner, -1.4))
        for j in range(0, 5): F.px(1, j, (coat, 1.1 - .2 * j))
        for j in range(0, 5): F.px(6, j, (coat, .4 - .2 * j))
        F.px(2, F.h - 1, (coat, -.6)); F.px(5, F.h - 1, (coat, -.6))
        if f is FAC['thorns']:
            F.px(1, 2, (M('e0204c', 'cloth'), .2)); F.px(1, 3, (M(f['leaf'], 'cloth'), 0)); F.px(0, 2, (M('e0204c', 'cloth'), -.8))
        if f is FAC['cinder']:
            for j in range(3, F.h): F.px(1, j, (inner, -.4 if j % 2 else .3))
    elif garb == 'fur':
        F.rect(c - 1, 0, 2, 3, (skin, -.2)); F.px(c - 1, 1, (leather, 0)); F.px(c, 2, (leather, 0))
        for q in range(F.h):
            i = 1 + int(q * .7)
            if i < F.w: F.px(i, q, (leather, .3 - .1 * q)); F.px(i - 1, q, (leather, -.8))
        F.px(4, 5, (M(f['metal'], 'bone'), .8))
    elif garb == 'great':
        F.rect(2, 0, 4, F.h, (inner, 0))
        for j in range(F.h): F.px(2, j, (inner, .7)); F.px(5, j, (inner, -.9))
        F.rect(3, 0, 2, 2, (shirt, .6)); F.px(3, 2, (shirt, -.4)); F.px(4, 2, (shirt, -.4))
        for j in (3, 5, 7): F.px(3, j, (metal, 1)); F.px(4, j, (metal, -.3))
        F.rect(0, 0, 1, F.h, (trim, -.4)); F.rect(F.w - 1, 0, 1, F.h, (trim, -.4))
        F.rect(0, F.h - 2, F.w, 1, (leather, 0)); F.px(c, F.h - 2, (metal, 1))
    elif garb == 'robe':
        F.rect(c - 1, 0, 2, F.h, (inner, 0)); F.px(c - 1, 0, (metal, 1)); F.px(c, 0, (metal, .2))
        for j in range(2, F.h, 2): F.px(c - 1, j, (inner, .8))
        F.rect(1, 0, 1, F.h, (trim, .3)); F.rect(F.w - 2, 0, 1, F.h, (trim, -.3))
        F.px(c, 2, gem); F.px(c - 1, 2, (metal, .4))
    elif garb == 'hood':
        F.rect(2, 0, 4, F.h, (inner, 0))
        for j in range(F.h): F.px(2, j, (inner, .6)); F.px(5, j, (inner, -.8))
        # the sun of the Order stitched on the scapular
        sun = (M('8a4a12', 'cloth'), 0)
        F.px(3, 2, sun); F.px(4, 2, sun); F.px(3, 3, sun); F.px(4, 3, sun)
        for i, j in ((2, 1), (5, 1), (2, 4), (5, 4), (3, 0), (4, 5)): F.px(i, j, (inner, -1.2))
    # role overlays
    if role == 'merchant':
        for j in range(0, 7): F.px(1, j, (leather, .4 - .1 * j)); F.px(F.w - 2, j, (leather, .1 - .1 * j))
        F.px(1, 3, (metal, .8)); F.px(F.w - 2, 3, (metal, .6))
    if role == 'noble':
        # a sash in the house colour and an order on a chain
        for q in range(F.h):
            i = F.w - 2 - int(q * .75)
            if 0 <= i < F.w - 1:
                F.px(i, q, (M(f['inner'] if garb != 'tail' else f['trim'], 'cloth'), .5)); F.px(i + 1, q, (M(f['inner'] if garb != 'tail' else f['trim'], 'cloth'), -.4))
        F.px(c - 2, 4, (metal, 1.2)); F.px(c - 2, 5, gem)
    if role == 'alchemist':
        for q in range(F.h - 1):
            i = 1 + int(q * .7)
            if i < F.w: F.px(i, q, (leather, .2))
    if role == 'scholar' and garb not in ('robe',):
        # a scholar's stole in the faction trim
        for j in range(F.h): F.px(1, j, (trim, .3 - .1 * (j % 3))); F.px(F.w - 2, j, (trim, -.2 - .1 * (j % 3)))


# ================================================================ heads

def head_paint(r, f, fid, role, fem, old, m):
    kind, garb = f['kind'], f['garb']
    skin, hair, eye, fur, furd = m['skin'], m['hair'], m['eye'], m['fur'], m['furd']
    beard = (((fid, role) in BEARD) ^ (VAR == 2)) and not fem
    stache = (((fid, role) in MOUSTACHE) ^ (VAR == 1)) and not fem
    specs = role == 'scholar'
    hood = garb == 'hood'
    key = dict(H=hair, h=(hair, .9), j=(hair, -1.2), s=skin, b=(skin, .7), d=(skin, -.9), D=(skin, -2.2), n=(skin, -1.4),
               W=(M(f['white'], 'plain'), .2), e=eye, m=(M(f['mouth'], 'skin'), 0), l=(M(f['mouth'], 'skin'), .9), f=(M('f4efe2', 'bone'), .6),
               B=(hair, -.3), Y=(hair, .4), F=(fur, 0), G=(m['metal'], .6), g=(M('d8eef8', 'glass'), 1.2), k=(skin, -1.8),
               a=(M('5a5a60', 'skin'), 0), r=(M('c86a6a', 'skin'), -.2))
    if kind == 'v': key['n'] = (skin, -.9); key['d'] = (skin, -.6)
    # rows: hair, hair, forehead, brows, eyes, nose, mouth, chin
    if fem:
        rows = ['HHHHHHHH', 'HHhHHhHH', 'HhssssHH', 'HsDssDsH', 'HWessWeH' if False else 'HWesseWH', 'Hssnsss H'.replace(' ', ''), 'Hssllss H'.replace(' ', ''), 'Hdssssd H'.replace(' ', '')]
        rows[5] = 'HsssnssH'; rows[6] = 'HsslmssH' if kind != 'v' else 'HsflmfsH'; rows[7] = 'HdssssdH'
        if kind == 'v': rows[6] = 'HssfmfsH'
    else:
        rows = ['HHHHHHHH', 'HhHHHHhH', 'HssssssH', 'sBBssBBs', 'sWesseWs', 'ssdnndss', 'sssmmsss', 'dssssssd']
        if kind == 'v':
            rows[0], rows[1], rows[2] = 'HHHHHHHH', 'HhHHHHhH', 'HsHHHHsH'      # widow's peak
            rows[6] = 'ssfmmfss'
        if kind == 'w':
            rows[3], rows[4], rows[5], rows[6], rows[7] = 'jBBssBBj', 'FWesseWF', 'Fsdnnds F'.replace(' ', ''), 'FssmmssF', 'FFdssdFF'
        if stache: rows[6] = 'sBBmmBBs' if kind != 'v' else 'sBfmmfBs'
        if beard:
            rows[5] = 'BsdnndsB'; rows[6] = 'BBBmmBBB'; rows[7] = 'BBBBBBBB'
    if old and not fem and role == 'scholar':
        rows[0], rows[1] = 'ssbbbbss', 'Hssssss H'.replace(' ', '')
        if kind == 'v': rows[2] = 'HssssssH'
    if specs:
        rows[3] = rows[3][0] + 'GGssGG' + rows[3][7]
        rows[4] = rows[4][0] + 'geGGeg' + rows[4][7]
    if hood:
        rows[0] = rows[1] = 'kkkkkkkk'
        rows[2] = 'kddddddk'
    if fid == 'ashen' and not fem:
        rows[2] = rows[2][:5] + 'aa' + rows[2][7]     # ash smeared across the brow
    if fid == 'ashen' and fem:
        rows[5] = 'HsasnasH'
    if fid == 'cinder':
        rows[7] = rows[7][:2] + 'a' + rows[7][3:]

    def front(F): pix(F, rows, key)

    long = fem and not hood
    side_rows = 8 if long else (3 if kind != 'w' else 4)

    def side(F, flip):
        F.rect(0, 0, F.w, side_rows, (hair, 0))
        if old and not fem and role == 'scholar': F.rect(0, 0, F.w, 2, (skin, .2))
        if not long:
            for i in range(F.w): F.px(i, side_rows, (hair, -.6) if i % 2 else None, keep=False) if i % 3 == 0 else None
            # ear
            F.px(5 if not flip else 2, 4, (skin, -.8)); F.px(5 if not flip else 2, 5, (skin, -1.2))
            if kind == 'w': F.rect(0, side_rows, 2 if not flip else 0, 0, fur)
            if beard: F.rect(0 if not flip else 4, 5, 4, 3, (hair, -.3))
        else:
            for j in range(F.h): F.px(j % 3, j, (hair, .7))

    def back(F):
        F.rect(0, 0, F.w, F.h if (long or kind == 'w' or old) else 6, (hair, 0))
        for i in range(0, F.w, 2): F.px(i, 1, (hair, .8))
        if not long and kind != 'w': F.rect(0, 6, F.w, 2, (skin, -.4))

    def top(F):
        if old and not fem and role == 'scholar':
            F.rect(0, 0, F.w, F.h, (skin, .4)); F.rect(0, F.h - 2, F.w, 2, (hair, 0)); F.rect(0, 0, 1, F.h, (hair, 0)); F.rect(F.w - 1, 0, 1, F.h, (hair, 0))
            F.px(3, 3, (skin, 1)); F.px(2, 4, (skin, -.5))
            return
        F.rect(0, 0, F.w, F.h, (hair, 0))
        for j in range(F.h): F.px(F.w // 2 - (j % 2), j, (hair, -1))
    deco = {'front': front, 'left': lambda F: side(F, False), 'right': lambda F: side(F, True), 'back': back, 'top': top}
    if hood:
        deco = {'front': front}
    r.box('head', skin, 0, HY, 0, 8, 8, 8, deco=deco)
    if hood:
        hood_box(r, f, fid, role, m)
        return
    # volume: a 1px cap of hair on top, hair over the back, and the styles
    bald = old and not fem and role == 'scholar'
    if not bald and not (role == 'noble' and fid in ('dawn',)) and not (role == 'merchant' and fid in ('vesper', 'dawn', 'cinder')):
        r.box('head', hair, 0, HY + 8, .5, 8, 1, 7, deco={'top': lambda F: [F.px(i, j, (hair, .7)) for i in range(F.w) for j in range(F.h) if (i + 2 * j) % 5 == 0]})
    if kind == 'v' and not fem:
        r.box('head', hair, 0, HY + 4, 4.5, 8, 5, 1)
    if long:
        r.bone('hairB', (0, HY + 6, 4.5), 'head')
        r.box('hairB', hair, 0, HY - 6, 4.5, 8, 12, 1, deco={'back': lambda F: [F.px(i, j, (hair, .8 if (i + j // 3) % 3 == 0 else -.6)) for i in range(F.w) for j in range(F.h) if (i * 3 + j) % 4 == 0],
                                                            'front': lambda F: F.rect(0, 0, F.w, F.h, (hair, -1.6))})
        for s in (-1, 1): r.box('head', hair, s * 4.5, HY + 1, 1.5, 1, 7, 5)
        if fid in ('frostfang', 'ashen'):
            # braids over the shoulders
            for s, k in ((-1, 'R'), (1, 'L')):
                r.bone('braid' + k, (s * 3.5, HY + 2, -3.5), 'head')
                r.box('braid' + k, hair, s * 3.5, HY - 5, -4.2, 1, 7, 1, deco={'front': lambda F: [F.px(0, j, (hair, .8 if j % 2 else -.8)) for j in range(F.h)]})
                r.box('braid' + k, Mat('bead', f['gem'] if fid == 'frostfang' else 'd8ccb0', 'bone'), s * 3.5, HY - 6, -4.2, 1, 1, 1)
        if role == 'alchemist' or (fid == 'dawn' and role == 'merchant'):
            r.box('head', hair, 0, HY + 6, 5, 3, 3, 2)          # a bun
    elif kind == 'w':
        # shaggy hair spilling over the nape
        r.box('head', hair, 0, HY - 1, 4.5, 8, 6, 1, deco={'back': lambda F: [F.px(i, F.h - 1, None) for i in range(1, F.w, 2)]})
    if kind == 'w':
        for s, k in ((-1, 'R'), (1, 'L')):
            n = 'ear' + k
            r.bone(n, (s * 2.5, HY + 8, .5), 'head')
            r.box(n, furd, s * 2.5, HY + 8, .5, 3, 2, 2, deco={'front': lambda F: (F.px(1, 0, (M('d89a9a', 'skin'), 0)), F.px(1, 1, (M('c88a8a', 'skin'), -.6)))})
            r.box(n, furd, s * 2.5 + s * .5, HY + 10, .5, 2, 1, 1, deco={sd: (lambda F: F.rect(0, 0, F.w, F.h, (furd, -1.2))) for sd in SIDES})
    headwear(r, f, fid, role, fem, m)


def hood_box(r, f, fid, role, m):
    """The Penitent hood: a cowl around the head with the face in its shadow, a point falling back."""
    coat, inner, metal = m['coat'], m['inner'], m['metal']
    hood = Mat('hood', f['coat'], 'cloth')

    def front(F):
        for i in range(F.w):
            for j in range(F.h):
                if 1 <= i <= F.w - 2 and j >= 2: F.px(i, j, None)
        for j in range(2, F.h): F.px(1, j, (hood, -1.4)); F.px(F.w - 2, j, (hood, -1.6))
        F.rect(1, 1, F.w - 2, 1, (hood, -.8))
        if role == 'noble':
            F.rect(F.w // 2 - 1, 0, 2, 1, (metal, .8))
    r.box('head', hood, 0, HY - .5, 0, 10, 9, 10, deco={'front': front, 'bottom': lambda F: F.rect(0, 0, F.w, F.h, None),
                                                       'back': lambda F: [F.px(F.w // 2, j, (hood, -1)) for j in range(F.h)]})
    r.bone('hood', (0, HY + 8, 3), 'head')
    if role == 'noble':
        # the tall mitre hood of a Grandmaster with the saffron sun
        r.box('hood', hood, 0, HY + 8.5, .5, 8, 3, 8, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, F.h, (inner, .2)))})
        r.box('hood', hood, 0, HY + 11.5, .5, 6, 3, 6, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, F.h, (inner, .2)))})
        r.box('hood', Mat('sunh', f['trim'], 'gold'), 0, HY + 14.5, .5, 2, 2, 2)
        for s in (-1, 1): r.box('hood', Mat('sunh', f['trim'], 'gold'), s * 1.5, HY + 13, -2.6, 1, 1, 1)
        r.box('hood', Mat('sunh', f['trim'], 'gold'), 0, HY + 13.5, -2.6, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, (M(f['trim'], 'gold'), 1.2)), F.px(1, 1, (M('8a4a12', 'gold'), 0)))})
    else:
        r.box('hood', hood, 0, HY + 7.5, 4, 6, 2, 4)
        r.box('hood', hood, 0, HY + 6, 6.5, 4, 2, 3)
        r.box('hood', hood, 0, HY + 4.5, 8, 2, 2, 2)
    if role == 'alchemist':
        goggles(r, f, 'head', HY + 7.5, z=-5, wide=10)
    if role == 'scholar':
        pass


def goggles(r, f, bone, y, z=-4.5, wide=9):
    brass = Mat('brass', 'b88a3a', 'gold')
    strap = Mat('strap', '3a2418', 'leather')
    r.box(bone, strap, 0, y - .5, .2, wide, 1, wide - .4 if wide > 9 else 9)
    for s in (-1, 1):
        r.box(bone, brass, s * 2, y - 1, z, 3, 3, 1, deco={'front': lambda F: (F.px(1, 1, (M('8ad0c8', 'glass'), 1.4)), F.px(0, 0, (brass, 1.4)),
                                                                                F.px(2, 2, (brass, -1.2)))})


def headwear(r, f, fid, role, fem, m):
    metal, trim, inner, hair = m['metal'], m['trim'], m['inner'], m['hair']
    hatc = f.get('hat', '1a1214')
    top = HY + 8
    if role == 'alchemist':
        goggles(r, f, 'head', top - 1)
    if role == 'scholar':
        # a quill behind the ear
        q = Mat('quill', 'f0ece0', 'bone', ring=3)
        r.box('head', q, -4.5, top - 4, 1, 1, 4, 1, deco={'left': lambda F: (F.px(0, 0, (q, 1)), F.px(0, F.h - 1, (M('2a2a30'), 0)))})
    if role == 'merchant':
        if fid in ('vesper', 'cinder'):
            hat = Mat('hat', '1a1214' if fid == 'vesper' else '2a2420', 'leather')
            r.box('head', hat, 0, top, 0, 10, 1, 10, deco={'bottom': lambda F: F.rect(0, 0, F.w, F.h, (hat, -1.4))})
            band = (Mat('band', f['inner'], 'cloth'), 0)
            r.box('head', hat, 0, top + 1, .3, 7, 4 if fid == 'vesper' else 2, 7,
                  deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, band)) for sd in SIDES})
            if fid == 'cinder': r.box('head', hat, 0, top - 1, -4.5, 9, 1, 2)       # the peak of a flat cap
        if fid == 'dawn':
            hat = Mat('hat', '4a3424', 'leather')
            r.box('head', hat, 0, top, 0, 10, 1, 10)
            r.box('head', hat, 0, top + 1, 0, 8, 3, 8, deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, (M('c8a050', 'cloth'), 0))) for sd in SIDES})
            r.box('head', Mat('flower', 'f5c542', 'cloth'), 3.5, top + 1, -3.5, 1, 1, 1)
        if fid == 'pale':
            r.box('head', Mat('circ', f['metal'], 'metal'), 0, top - 2, 0, 9, 1, 9)
        if fid == 'thorns':
            # a rose in the hair
            r.box('head', Mat('rose', 'd0183c', 'cloth'), -3.5, top - 1, -4, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, (M('ff6a80', 'cloth'), 0)), F.px(1, 1, (M('6a0818', 'cloth'), 0)))})
            r.box('head', Mat('leaf', f['leaf'], 'cloth'), -4.5, top - 2, -4, 1, 1, 1)
        if fid == 'frostfang':
            r.box('head', Mat('band', '5fc6ff', 'cloth'), 0, top - 2, 0, 9, 1, 9)
        if fid == 'ashen':
            r.box('head', Mat('band', 'd8ccb0', 'bone', ring=2), 0, top - 2, 0, 9, 1, 9)
    if role == 'noble':
        if fid == 'vesper':
            # a countess's gold tiara with a blood ruby
            g = Mat('tiara', f['metal'], 'gold')
            r.box('head', g, 0, top - 1, -.5, 9, 1, 8)
            r.box('head', g, 0, top, -4.5, 5, 1, 1)
            r.box('head', g, 0, top + 1, -4.5, 3, 1, 1)
            r.box('head', Mat('ruby', 'd01830', 'glass'), 0, top + 2, -4.5, 1, 1, 1)
        if fid == 'thorns':
            # the briar crown: black thorns twined with roses
            th = Mat('thorn', f['thorn'], 'bone', ring=2)
            r.box('head', th, 0, top, 0, 9, 1, 9)
            for (x, z, h) in ((-4, -4, 3), (-1.5, -4, 2), (1.5, -4, 3), (4, -4, 2), (-4, 4, 2), (4, 4, 3), (0, 4, 2), (-4, 0, 2), (4, 0, 2)):
                r.box('head', th, x, top + 1, z, 1, h, 1)
            for x in (-2.5, 2.5): r.box('head', Mat('rose', 'd0183c', 'cloth'), x, top + .5, -4.6, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, (M('ff6a80', 'cloth'), 0)), F.px(1, 1, (M('6a0818', 'cloth'), 0)))})
        if fid == 'pale':
            # a tall silver crown of spires
            sv = Mat('silver', f['metal'], 'metal')
            r.box('head', sv, 0, top, 0, 9, 2, 9, deco={sd: (lambda F: [F.px(i, 1, (M('9fb7ff', 'glass'), .4)) for i in range(1, F.w, 3)]) for sd in SIDES})
            for (x, z, h) in ((0, -4, 5), (-3, -4, 3), (3, -4, 3), (-4, 0, 3), (4, 0, 3), (0, 4, 4)):
                r.box('head', sv, x, top + 2, z, 1, h, 1)
            r.box('head', Mat('opal', 'cfe0ff', 'glass'), 0, top + 2, -4.6, 1, 2, 1)
        if fid == 'cinder':
            ir = Mat('iron', '3a3430', 'metal')
            r.box('head', ir, 0, top, 0, 9, 2, 9, deco={sd: (lambda F: [F.px(i, 1, (M('ff7a1e', 'gold'), .2)) for i in range(1, F.w, 4)]) for sd in SIDES})
            for (x, z) in ((-4, -4), (0, -4), (4, -4), (-4, 4), (4, 4), (0, 4)): r.box('head', ir, x, top + 2, z, 1, 2, 1)
            for x in (-2, 2): r.box('head', ir, x, top + 2, -4, 1, 1, 1)
        if fid == 'frostfang':
            # the Packlord's circlet of fangs and a moonstone
            bn = Mat('fang', 'efe8d4', 'bone', ring=2)
            r.box('head', Mat('circ', f['metal'], 'metal'), 0, top - 1.5, 0, 9, 1, 9)
            for x in (-3, -1, 1, 3): r.box('head', bn, x, top - .5, -4.5, 1, 2 if x in (-1, 1) else 1, 1)
            r.box('head', Mat('moon', '9fe6ff', 'glass'), 0, top - 1.5, -4.6, 1, 1, 1)
        if fid == 'ashen':
            bn = Mat('antler', 'd8ccb0', 'bone', ring=2)
            r.box('head', bn, 0, top, 0, 9, 1, 9)
            for s in (-1, 1):
                r.box('head', bn, s * 3.5, top + 1, -1, 1, 3, 1); r.box('head', bn, s * 4.5, top + 3, -1, 2, 1, 1)
                r.box('head', bn, s * 5.5, top + 4, -1, 1, 2, 1)
        if fid == 'dawn':
            # a captain's bicorne with a gold cockade and a white plume
            hat = Mat('hat', '1e1a1a', 'leather')
            r.box('head', hat, 0, top, 0, 9, 2, 9, deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, (M('d8a838', 'gold'), .3))})
            r.box('head', hat, 0, top + 2, 0, 14, 3, 4, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (M('d8a838', 'gold'), .6)), F.px(F.w // 2, 1, (M('f5c542', 'gold'), 1)))})
            r.box('head', Mat('plume', 'f4f0e8', 'fur', grain=.5), 2, top + 4, 1, 2, 3, 2)
    if role == 'smith' and fid in ('cinder', 'vesper', 'pale', 'thorns'):
        # a smith's bandana
        b = Mat('band', f['inner'], 'cloth')
        r.box('head', b, 0, top - 2, 0, 9, 2, 9, deco={'back': lambda F: F.rect(F.w // 2, F.h - 1, 1, 1, (b, -1))})
        r.box('head', b, 0, top - 4, 4.6, 2, 2, 1)
    if role is None and fid == 'dawn':
        # the hunter's wide brimmed hat
        hat = Mat('hat', f['hat'], 'leather')
        r.box('head', hat, 0, top, 0, 13, 1, 13, deco={'top': lambda F: [F.px(i, j, (hat, -.8)) for i in range(3, F.w - 3) for j in range(3, F.h - 3)]})
        r.box('head', hat, 0, top + 1, 0, 8, 3, 8, deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, (M(f['trim'], 'gold'), -.2))) for sd in SIDES})
    if role is None and fid == 'cinder':
        r.box('head', Mat('band', f['inner'], 'cloth'), 0, top - 2, 0, 9, 1, 9)


# ================================================================ props

def props(r, f, fid, role, fem, ax, aw, m, springs, capes):
    coat, inner, trim, metal, leather, shirt, hair = (m[k] for k in ('coat', 'inner', 'trim', 'metal', 'leather', 'shirt', 'hair'))
    fur = m['fur']
    kind, garb = f['kind'], f['garb']
    if role == 'merchant':
        # a tall pack on the back: bedroll on top, a lantern and a pot hanging off it, a coin purse on the belt
        pack = Mat('pack', '6a4a2e' if kind != 'v' else '3a2420', 'leather')
        canvas = Mat('canvas', 'b8a47a' if kind != 'v' else f['inner'], 'cloth')
        r.box('chest', pack, 0, TOP + 1, 4, 8, 12, 4, deco={'back': lambda F: (F.rect(1, 1, F.w - 2, 3, (canvas, 0)), F.rect(1, 4, F.w - 2, 1, (pack, -1)),
                                                                              F.px(F.w // 2, 2, (metal, 1)), F.rect(1, F.h - 3, F.w - 2, 2, (pack, .5)))})
        roll = Mat('roll', {'v': '6a5a4e', 'w': '8a7a5a', 'h': '9a8462'}[kind], 'cloth')
        r.box('chest', roll, 0, TOP + 13, 4, 12, 3, 3, deco={sd: (lambda F: [F.px(i, j, (roll, .8 if (i // 2) % 2 else -.5)) for i in range(F.w) for j in range(F.h)]) for sd in ('front', 'back')})
        r.bone('pot', (4.5, TOP + 9, 4), 'chest')
        r.box('pot', Mat('pot', '4a4a52', 'metal'), 4.5, TOP + 4, 4, 2, 3, 3, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, (M('1a1a20'), 0))})
        r.box('pot', leather, 4.5, TOP + 7, 4, 1, 2, 1)
        r.box('chest', Mat('ladle', '7a5432', 'wood'), -4.5, TOP + 6, 4.5, 1, 9, 1)
        r.bone('purse', (-3, TOP, -2.6), 'body')
        pouch = Mat('pouch', '7a4a2a' if kind != 'v' else '4a1a22', 'leather')
        r.box('purse', pouch, -3, TOP - 3, -2.9, 2, 3, 2, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (metal, .6)), F.px(1, 2, (pouch, -1)))})
        r.box('purse', Mat('coin', 'f0c040', 'gold'), -2.5, TOP - 1, -3.6, 1, 1, 1)
        springs += ['purse', 'pot']
        # a gold coin between the fingers of the right hand
        r.box('handR', Mat('coin', 'f0c040', 'gold'), -ax, HY - 13, -1.4, 1, 1, 1)
    if role == 'smith':
        apron = Mat('apron', '5a3a26' if kind != 'v' else '3a2220', 'leather', stain='2a1a10', grain=.7)
        r.box('chest', apron, 0, TOP + 1, -2.5, 7, 8, 1, deco={'front': lambda F: (F.rect(1, 3, 3, 2, (apron, -1)), F.rect(1, 3, 3, 1, (apron, .6)),
                                                                                  F.px(0, 0, (metal, 1)), F.px(F.w - 1, 0, (metal, 1)))})
        for s in (-1, 1): r.box('chest', apron, s * 2.5, TOP + 9, -2.3, 1, 2, 1)
        r.bone('apron', (0, TOP + .5, -2.6), 'body')
        r.box('apron', apron, 0, 2, -2.6, 7, TOP - 1.5, 1, deco={'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, (apron, -1.2)), F.px(2, 3, (M('2a1a10'), 0)),
                                                                                    F.px(4, 6, (M('d8a040', 'gold'), 0)))})
        springs.append('apron')
        # the hammer in the right hand: an ash handle with an iron head hanging by the leg
        r.bone('hammer', (-ax, HY - 11.5, 0), 'handR')
        wood = Mat('haft', '7a5432', 'wood')
        iron = Mat('ironh', '5a5a64', 'metal')
        r.box('hammer', wood, -ax, HY - 18, 0, 1, 8, 1)
        r.box('hammer', iron, -ax, HY - 20, 0, 2, 3, 5, deco={'front': lambda F: F.rect(0, 0, F.w, 1, (iron, 1.2)),
                                                              'right': lambda F: (F.rect(0, 0, 1, F.h, (iron, 1.4)), F.rect(F.w - 1, 0, 1, F.h, (iron, -1.4)))})
        if fid == 'cinder':
            r.box('hammer', Mat('hot', 'ff7a1e', 'gold'), -ax, HY - 20, -2.6, 2, 3, 1)
    if role == 'alchemist':
        # a bandolier of glowing vials and a flask held up in the right hand
        hues = {'v': ['ff3048', 'b04aff', 'ff3048', '62ff9a'], 'w': ['7fe0ff', '9cff5a', 'ffd04a', '7fe0ff'], 'h': ['ffe07a', '62ffd0', 'ff8a2a', 'ffe07a']}[kind]
        if fid == 'cinder': hues = ['ff8a2a', 'ffd04a', 'ff5a1e', 'ff8a2a']
        if fid == 'pale': hues = ['cfe0ff', 'ff4a6a', 'cfe0ff', 'b08aff']
        glass = Mat('glass', 'd8e8f0', 'glass')
        for q, hue in enumerate(hues):
            x, y = -2.5 + 1.6 * q, HY - 2.5 - 1.6 * q
            r.box('chest', glass, x, y - 1, -2.6, 1, 2, 1, deco={'front': lambda F, hue=hue: (F.px(0, 1, lit(hue)), F.px(0, 0, (glass, .8))),
                                                                 'left': lambda F, hue=hue: F.px(0, 1, lit(hue)), 'right': lambda F, hue=hue: F.px(0, 1, lit(hue))})
            r.box('chest', Mat('cork', '8a6a4a', 'wood'), x, y + 1, -2.6, 1, 1, 1)
        r.bone('flask', (-ax, HY - 11, 0), 'handR')
        liquid = hues[0]
        r.box('flask', glass, -ax, HY - 13.5, 0, 1, 2, 1)
        r.box('flask', glass, -ax, HY - 16.5, 0, 3, 3, 3, deco={sd: (lambda F: (F.rect(0, 1, F.w, 2, lit(liquid)), F.px(0, 1, lit(BS.shade(liquid, 1.5))),
                                                                              F.px(F.w - 1, 2, lit(BS.shade(liquid, -1))), F.px(0, 0, (glass, 1.4))))
                                                               for sd in SIDES})
        r.box('flask', Mat('cork', '8a6a4a', 'wood'), -ax, HY - 11.5, 0, 1, 1, 1)
        # a stained work coat for those who wear none
        if garb in ('fur',):
            r.bone('smockF', (0, TOP + .5, -2.6), 'body')
            r.box('smockF', Mat('smock', 'b8ac94', 'cloth', stain='5a7a3a'), 0, 4, -2.7, 7, TOP - 3.5, 1)
            springs.append('smockF')
    if role == 'scholar':
        # an open book held at the chest in both hands
        r.bone('book', (0, TOP + 5, -2.5), 'chest')
        cover = Mat('cover', {'v': '5a1020', 'w': '3c5270', 'h': '5a3a1e'}[kind] if fid not in ('pale', 'thorns', 'cinder') else
                    {'pale': '8aa6f0', 'thorns': '1a3524', 'cinder': '2a201c'}[fid], 'leather')
        page = Mat('page', 'efe6cc', 'plain')

        def pages(F):
            F.rect(0, 0, F.w, F.h, (page, .3))
            F.rect(F.w // 2, 0, 1, F.h, (page, -1.4))
            for j in range(1, F.h - 1):
                for i in list(range(1, F.w // 2 - 1)) + list(range(F.w // 2 + 2, F.w - 1)):
                    if (i + j * 3) % 5 != 0 and j % 1 == 0: F.px(i, j, (M('6a5a4a'), 0) if (i + j) % 3 else (page, -.4))
            F.px(1, 1, (M('b01a30'), 0)) if kind == 'v' else None
        r.box('book', cover, 0, TOP + 4, -6, 9, 1, 6, deco={'bottom': lambda F: (F.rect(1, 1, F.w - 2, F.h - 2, (metal, -.2)), F.rect(2, 2, F.w - 4, F.h - 4, (cover, 0)))})
        r.box('book', page, 0, TOP + 5, -6, 8, 1, 5, deco={'top': pages, 'front': lambda F: [F.px(i, 0, (page, -.8 if i % 2 else .2)) for i in range(F.w)]})
        r.box('book', Mat('ribbon', 'b01a30' if kind != 'h' else 'e0b040', 'cloth'), .5, TOP + 2, -8.6, 1, 2, 1)
        # a scroll case at the hip
        r.box('body', Mat('case', '6a4a2a' if kind != 'v' else '2a1418', 'leather'), 4.6, TOP - 6, 1, 1, 6, 2,
              deco={'right': lambda F: (F.rect(0, 0, F.w, 1, (metal, .8)), F.rect(0, F.h - 1, F.w, 1, (metal, .3)))})
    if role == 'noble':
        # a cape from the shoulders, lined in the house colour
        capec = Mat('cape', {'tail': f['collar'] if 'collar' in f else f['coat'], 'robe': f['inner'], 'great': '1e2a4a', 'fur': f['coat'], 'hood': f['inner']}[garb],
                    'tatter' if f.get('rag') else 'cloth', rag=3)
        if fid == 'thorns': capec = Mat('cape', '0e2216', 'cloth')
        if fid == 'vesper': capec = Mat('cape', '6a0e1e', 'cloth')
        if fid == 'cinder': capec = Mat('cape', '1a1412', 'cloth')
        lining = (M(f['inner'] if garb != 'robe' else f['coat'], 'cloth'), -.2)
        if fid == 'cinder': lining = (M('e8601a', 'cloth'), -.3)
        for s, k in ((-1, 'R'), (1, 'L')):
            n = 'cape' + k
            r.bone(n, (s * 2.5, HY - .5, 2.4), 'chest')
            r.box(n, capec, s * 2.75, 2, 2.6, 5, HY - 2.5, 1, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, lining, keep=True),
                                                                   'back': lambda F, s=s: (F.rect(0, 0, F.w, 1, (capec, .9)),
                                                                                           [F.px(0 if s > 0 else F.w - 1, j, (capec, -1)) for j in range(F.h)])})
            capes.append(n)
        springs += capes
        # the mantle on the shoulders
        mant = fur if garb == 'fur' else Mat('mantle', f['trim'] if garb != 'hood' else f['inner'], 'gold' if garb in ('tail', 'great') else 'cloth')
        if fid == 'frostfang': mant = Mat('pelt', 'e4ecf4', 'fur', shag=True)
        r.box('chest', mant, 0, HY - 1.5, 1.6, 2 * ax + aw, 2, 3)
        if fid == 'frostfang':
            # the Packlord wears the head of a great wolf on his shoulder
            r.box('chest', Mat('pelt', 'e4ecf4', 'fur', shag=True), -ax, HY + .5, .8, aw + 2, 3, 5,
                  deco={'front': lambda F: (F.px(1, 1, (M('1e2a38'), 0)), F.px(F.w - 2, 1, (M('1e2a38'), 0)))})
            r.box('chest', Mat('snout', 'c8d4e0', 'fur'), -ax, HY + .5, -2.6, 3, 2, 2, deco={'front': lambda F: F.px(1, 0, (M('1e2a38'), 0))})
        # staffs for packs and orders, a cane for the courts, a sabre at the captain's hip
        if fid in ('frostfang', 'ashen', 'penitent', 'pale'):
            r.bone('staff', (-ax, HY - 11.5, 0), 'handR')
            shaft = Mat('shaft', {'frostfang': 'c8d4e0', 'ashen': 'd8ccb0', 'penitent': '8a6a3a', 'pale': 'd0dcf0'}[fid],
                        'bone' if fid in ('frostfang', 'ashen') else 'wood' if fid == 'penitent' else 'metal', ring=3)
            r.box('staff', shaft, -ax, 1, 0, 1, 19, 1)
            if fid == 'penitent':
                sun = Mat('sun', f['trim'], 'gold')
                r.box('staff', sun, -ax, 20, 0, 1, 4, 1)
                r.box('staff', sun, -ax, 22, 0, 3, 1, 1)
                FM.ring(r, 'staff', sun, -ax, 22.5, 0, 2.2, 'xy', step=10)
            elif fid == 'pale':
                r.box('staff', Mat('opal', 'cfe0ff', 'glass'), -ax, 20, 0, 2, 3, 2)
                r.box('staff', shaft, -ax, 19.5, 0, 3, 1, 1)
            else:
                skull = Mat('skull', 'efe8d4', 'bone')
                r.box('staff', skull, -ax, 20, -.5, 3, 3, 4, deco={'front': lambda F: (F.px(0, 1, (M('1a1a20'), 0)), F.px(2, 1, (M('1a1a20'), 0)))})
                r.box('staff', skull, -ax, 20, -3, 2, 2, 1)
                r.box('staff', Mat('tuft', f['fur'], 'fur', shag=True), -ax, 17, 0, 2, 3, 2)
        elif fid == 'dawn':
            sh = Mat('sheath', '2a1e16', 'leather')
            r.bone('sabre', (4.6, TOP + .5, 0), 'body')
            r.box('sabre', sh, 4.8, 3, 1.5, 1, 9, 2, deco={'right': lambda F: (F.rect(0, F.h - 1, F.w, 1, (metal, .6)), F.rect(0, 0, F.w, 1, (metal, .3)))})
            r.box('sabre', metal, 4.8, 12, .5, 1, 2, 3)
            springs.append('sabre')
        else:
            r.bone('cane', (-ax, HY - 11.5, 0), 'handR')
            cane = Mat('cane', '1a1214' if fid != 'cinder' else '2a2420', 'wood')
            r.box('cane', cane, -ax, 1, 0, 1, 10, 1)
            r.box('cane', metal, -ax, .5, 0, 1, 1, 1)
            r.box('cane', metal, -ax, HY - 10, 0, 2, 2, 2, deco={'front': lambda F: F.px(0, 0, (M(f['gem'], 'glass'), .6))})


# ================================================================ animation

def animate(r, f, role, fem, ax, springs, capes, flaps):
    B = r.base
    has = lambda n: n in r.bones
    kind = f['kind']
    # held poses, carried by idle
    pose = merge(sides('arm', (2, 0, 5)), sides('fore', (-10, 0, 0)))
    look = 7
    if role == 'merchant':
        pose = merge(sides('arm', (-4, 0, 6)), sides('fore', (-36, 0, 0)), {'chest': (-2, 0, 0), 'purse': (0, 0, 0)})
    if role == 'smith':
        pose = merge({'armR': (-6, 0, -4), 'foreR': (-14, 0, 0), 'armL': (4, 0, 6), 'foreL': (-12, 0, 0), 'chest': (3, 0, 0)}, {'hammer': (14, 0, 0)})
    if role == 'alchemist':
        pose = {'armR': (-26, 0, -6), 'foreR': (-62, 0, 0), 'flask': (84, 0, 0), 'armL': (0, 0, 6), 'foreL': (-30, 0, 10), 'head': (10, -12, 0)}
    if role == 'scholar':
        pose = merge(sides('arm', (-10, 0, 4)), sides('fore', (-72, 0, 0)), {'book': (-34, 0, 0), 'head': (22, 0, 0), 'chest': (4, 0, 0)})
        look = 4
    if role == 'noble':
        pose = {'armR': (-10, 0, -4), 'foreR': (-10, 0, 0), 'armL': (4, 0, 8), 'foreL': (-18, 0, 0), 'head': (-5, 0, 0), 'chest': (-3, 0, 0)}
        for n in ('staff', 'cane'):
            if has(n): pose[n] = (20, 0, 0)
    for s, k in ((-1, 'R'), (1, 'L')):
        if has('ear' + k): pose['ear' + k] = mirror(s, (-4, 0, -8))
        if has('braid' + k): pose['braid' + k] = (6, 0, 0)
    if has('tail'): pose.update({'tail': (-46, 0, 0), 'tail2': (20, 0, 0), 'tail3': (14, 0, 0)})
    for n in capes: pose[n] = (5, 0, 0)
    for n in ('tailL', 'tailR'):
        if has(n): pose[n] = (4, 0, 0)
    B.update({k: v for k, v in pose.items() if has(k)})
    held = {'merchant': 'LR', 'smith': '', 'alchemist': 'R', 'scholar': 'LR', 'noble': 'R'}.get(role, '')
    sp = [n for n in springs if has(n)]
    if sp: r.spring([n for n in sp if n.startswith(('tail', 'cape', 'robe', 'flap', 'kilt', 'apron', 'smock', 'sash', 'cord', 'sabre')) and n not in ('tail2', 'tail3')]
                    + [n for n in ('tail2', 'tail3') if has(n)], 1.8, .33, (1, 0, 1), 30)
    small = [n for n in ('purse', 'pot', 'earL', 'earR', 'braidL', 'braidR', 'hairB', 'hood') if has(n)]
    if small: r.spring(small, 3, .3, (1, 0, 1), 24)

    def idle(t):
        p = BS.life(.8, look)(t)
        if role == 'merchant':
            p = merge(p, {'foreL': (pos(t, 5, 3, .1), 0, 0), 'foreR': (pos(t, 4, 3, .6), 0, 0)})
        if role == 'smith':
            p = merge(p, {'armR': (W(t, 3, 1, .2), 0, 0), 'chest': (W(t, 1.2), 0, 0)})
        if role == 'alchemist':
            p = merge(p, {'handR': (0, 0, W(t, 14, 2)), 'flask': (0, 0, W(t, -10, 2, .1)), 'head': (W(t, 3, 1, .3), 0, 0)})
        if role == 'scholar':
            p = merge(p, {'head': (W(t, 3, 2, .2), W(t, 7, 1, .1) - 4, 0), 'foreR': (pos(t, -10, 1, .7), 0, pos(t, 8, 1, .7)), 'book': (W(t, 2, 1), 0, 0)})
        if role == 'noble':
            p = merge(p, {'head': (0, W(t, 9, 1, .3), 0), 'chest': (-W(t, 1, 1), 0, 0)})
        if has('tail'): p = merge(p, FM.chainwave(['tail', 'tail2', 'tail3'], t, 12, 1, .14))
        for s, k in ((-1, 'R'), (1, 'L')):
            if has('ear' + k): p['ear' + k] = (W(t, 10, 1, .7) * (wave(t, 1, .7) > .55), 0, 0)
        return p
    loop(r, 'idle', 3.0, idle)

    def walk(t):
        p = BS.stride(t, 26, .55, 24, 3)
        for k in held:
            p['arm' + k] = tuple(v * .15 for v in p['arm' + k])
        for n, side in flaps.items():
            if not has(n): continue
            if isinstance(side, str): p[n] = (p[side][0] * .8, 0, 0)
            else:
                p[n] = (-abs(W(t, 26)) * .75 if side < 0 else abs(W(t, 26)) * .5, 0, 0)
        for s, k in ((-1, 'R'), (1, 'L')):
            if has('robe' + k): p['robe' + k] = mirror(s, (0, 0, abs(W(t, 4))))
        if has('tail'): p = merge(p, FM.chainwave(['tail', 'tail2', 'tail3'], t, 14, 1, .14), {'tail': (10, 0, 0)})
        for n in capes: p[n] = (12 + W(t, 4, 2), 0, 0)
        if role == 'scholar': p['head'] = (p['head'][0] - 10, p['head'][1], 0)
        return p
    loop(r, 'walk', 1.0, walk)

    # strike: the role's gesture
    if role == 'merchant':
        a = {'armR': (-40, 0, -6), 'foreR': (-40, 0, 0), 'chest': (4, 6, 0)}
        b = {'armR': (-78, 10, -4), 'foreR': (-12, 0, 0), 'handR': (0, 0, 0), 'chest': (8, -12, 0), 'head': (10, 4, 0)}
        keys = [(0, {}), (.3, a), (.55, b), (.8, b), (1, {})]
    elif role == 'smith':
        a = {'armR': (-168, 0, -10), 'foreR': (-24, 0, 0), 'chest': (-10, -16, 0), 'head': (-6, 8, 0), 'hammer': (-10, 0, 0), 'armL': (-20, 0, 10)}
        b = {'armR': (-44, 0, 0), 'foreR': (-30, 0, 0), 'chest': (18, 10, 0), 'head': (12, -6, 0), 'hammer': (-20, 0, 0), 'armL': (-10, 0, 6)}
        keys = [(0, {}), (.34, a), (.56, b), (.76, b), (1, {})]
    elif role == 'alchemist':
        a = {'armR': (-140, 0, -10), 'foreR': (-20, 0, 0), 'head': (-24, 0, 0), 'flask': (-50, 0, 0)}
        b = {'armR': (-150, 0, -4), 'foreR': (-24, 0, 0), 'handR': (0, 0, 24), 'head': (-28, 6, 0), 'flask': (-60, 0, 20)}
        c = {'armR': (-150, 0, -4), 'foreR': (-24, 0, 0), 'handR': (0, 0, -24), 'head': (-28, -6, 0), 'flask': (-60, 0, -20)}
        keys = [(0, {}), (.3, a), (.45, b), (.6, c), (.75, b), (1, {})]
    elif role == 'scholar':
        a = {'armR': (-150, 0, -14), 'foreR': (52, 0, 0), 'head': (-30, 0, 0), 'chest': (-6, 0, 0)}
        b = {'armR': (-140, 0, -12), 'foreR': (40, 0, 0), 'head': (-26, 8, 0), 'chest': (-4, 0, 0)}
        keys = [(0, {}), (.28, a), (.5, b), (.72, a), (1, {})]
    elif role == 'noble':
        a = {'armL': (-60, 0, 20), 'foreL': (-40, 0, 0), 'chest': (0, 10, 0), 'head': (0, 8, 0)}
        b = {'armL': (-88, -30, 54), 'foreL': (-6, 0, 0), 'chest': (-4, -18, 0), 'head': (-4, -22, 0)}
        keys = [(0, {}), (.3, a), (.56, b), (.8, b), (1, {})]
    else:
        a = {'armR': (-150, 0, -24), 'foreR': (-30, 0, 0)}
        b = {'armR': (-160, 0, -8), 'foreR': (-40, 0, 0), 'head': (0, 6, 0)}
        keys = [(0, {}), (.3, a), (.5, b), (.7, a), (1, {})]
    once(r, 'strike', .6, keys, .56)

    # awaken: the greeting in the first moments after the denizen appears
    if role in ('noble', 'scholar'):
        bow = {'body': (30, 0, 0), 'head': (14, 0, 0), 'armL': (-46, 0, 16), 'foreL': (-70, 0, 0)}
        if role == 'scholar': bow = {'body': (22, 0, 0), 'head': (10, 0, 0), 'armR': (-20, 0, -6), 'foreR': (-50, 0, 0)}
        keys = [(0, {}), (.3, bow), (.6, merge(bow, {'body': (6, 0, 0)})), (1, {})]
    elif role == 'smith':
        up = {'armR': (-175, 0, -8), 'foreR': (-10, 0, 0), 'head': (-10, 0, 0), 'chest': (-6, 0, 0)}
        keys = [(0, {}), (.3, up), (.6, merge(up, {'armR': (8, 0, 0)})), (1, {})]
    else:
        arm = 'R' if role != 'alchemist' else 'L'
        s = -1 if arm == 'R' else 1
        w1 = {'arm' + arm: mirror(s, (-160, 0, 30)), 'fore' + arm: (-20, 0, 0), 'head': (-6, 6 * s, 0)}
        w2 = {'arm' + arm: mirror(s, (-160, 0, 8)), 'fore' + arm: (-36, 0, 0), 'head': (-6, 6 * s, 0)}
        keys = [(0, {}), (.22, w1), (.4, w2), (.58, w1), (.76, w2), (1, {})]
    once(r, 'awaken', .7, keys)


# ================================================================ export, review and gallery

def export(names):
    """blockbench/export.py, restricted to the townsfolk rigs (identical output)."""
    for name in names:
        d = json.loads((BB / (name + '.bbmodel')).read_text(encoding='utf-8'))
        t = d['textures'][0]
        p = ASSETS / 'textures/entity' / f'{name}.png'
        p.write_bytes(base64.b64decode(t['source'].split(',')[1]))
        cubes = {c['uuid']: c for c in d['elements']}
        groups = {c['uuid']: c for c in d.get('groups', [])}
        parts, clips = [], []

        def add(node, parent, origin):
            g = groups.get(node['uuid'], node); x, y, z = g['origin']; boxes = []
            parts.append(dict(name=g['name'], parent=parent, pivot=[origin[0] - x, origin[1] - y, z - origin[2]], boxes=boxes))
            for child in node['children']:
                if isinstance(child, dict): add(child, g['name'], [x, y, z]); continue
                c = cubes[child]; a, b, e = c['from']; X, Y, Z = c['to']
                boxes.append([*c['uv_offset'], x - X, y - Y, e - z, X - a, Y - b, Z - e])
        for g in d['outliner']: add(g, 'root', [0, 24, 0])
        for a in d['animations']:
            for k, track in a['animators'].items():
                keys = sorted([[v['time']] + [float(v['data_points'][0][axis]) for axis in 'xyz'] for v in track['keyframes'] if v['channel'] == 'rotation'])
                if keys: clips.append(dict(bone=track['name'], clip=a['name'], duration=a['length'], keys=keys))
        (ASSETS / 'rigs' / f'{name}.json').write_text(json.dumps(dict(parts=parts, tracks=clips)), encoding='utf-8')


def names_all():
    return ([f'npc_{fid}_{role}' + (f'_{v}' if v else '') for fid in FACTIONS for role in ROLES for v in (0, 1, 2)]
            + [f'npc_{fid}' for fid in FACTIONS])


def parse(name):
    """-> (faction, role, variant)"""
    rest, var = name[4:], 0
    if rest[-2:] in ('_1', '_2'):
        rest, var = rest[:-2], int(rest[-1])
    for role in ROLES:
        if rest.endswith('_' + role): return rest[:-len(role) - 1], role, var
    return rest, None, var


# -- vanilla references for scale (read from the client jar, never written to the repo)
JAR = Path.home() / 'AppData/Roaming/PrismLauncher/libraries/com/mojang/minecraft/26.1/minecraft-26.1-client.jar'


def vanilla(kind='villager'):
    """A villager or a vindicator for the renderer: model parts in vanilla coordinates, 64x64 skin on a 256 canvas."""
    import zipfile, io
    if not JAR.exists(): return None
    with zipfile.ZipFile(JAR) as z:
        def img(p): return Image.open(io.BytesIO(z.read('assets/minecraft/textures/entity/' + p))).convert('RGBA')
        if kind == 'villager':
            skin = img('villager/villager.png'); skin.alpha_composite(img('villager/type/plains.png'))
        else:
            skin = img('illager/vindicator.png')
    tex = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    tex.paste(skin, (0, 0))
    parts = [dict(name='head', parent='root', pivot=[0, 0, 0], boxes=[[0, 0, -4, -10, -4, 8, 10, 8]]),
             dict(name='nose', parent='head', pivot=[0, -2, 0], boxes=[[24, 0, -1, -1, -6, 2, 4, 2]]),
             dict(name='jacket', parent='root', pivot=[0, 0, 0], boxes=[[0, 38, -4, 0, -3, 8, 20, 6]]),
             dict(name='body', parent='root', pivot=[0, 0, 0], boxes=[[16, 20, -4, 0, -3, 8, 12, 6]]),
             dict(name='arms', parent='root', pivot=[0, 3, -1], boxes=[[44, 22, -8, -2, -2, 4, 8, 4], [44, 22, 4, -2, -2, 4, 8, 4], [40, 38, -4, 2, -2, 8, 4, 4]]),
             dict(name='legR', parent='root', pivot=[-2, 12, 0], boxes=[[0, 22, -2, 0, -2, 4, 12, 4]]),
             dict(name='legL', parent='root', pivot=[2, 12, 0], boxes=[[0, 22, -2, 0, -2, 4, 12, 4]])]
    return dict(parts=parts, tracks=[]), tex, {'arms': (-42.97, 0, 0)}


def load(name):
    rig = json.loads((ASSETS / 'rigs' / (name + '.json')).read_text(encoding='utf-8'))
    tex = Image.open(ASSETS / 'textures/entity' / (name + '.png')).convert('RGBA')
    gp = ASSETS / 'textures/entity' / (name + '_glow.png')
    return rig, tex, (Image.open(gp).convert('RGBA') if gp.exists() else None)


def pose_at(rig, clip, u):
    return FM.pose_at(rig, clip, u)


def review(out, names):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    vil = vanilla()
    for name in names:
        rig, tex, glow = load(name)
        S = 5
        views = [FM.render(rig, tex, pose_at(rig, 'idle', .2), y, p, S, glow=glow, size=(60, 48), ground=44) for y, p in ((0, 6), (-35, 12), (90, 4), (180, 8))]
        views.append(FM.render(rig, tex, pose_at(rig, 'idle', .2), -35, 12, S, glow=glow, night=.3, size=(60, 48), ground=44))
        ims = []
        if vil: ims.append(FM.render(vil[0], vil[1], vil[2], -30, 10, 2, k=.9375, size=(60, 48), ground=44))
        ims.append(FM.render(rig, tex, pose_at(rig, 'idle', .2), -30, 10, 2, glow=glow, size=(60, 48), ground=44))
        ims.append(FM.render(STEVE_MIN, FM.STEVE_TEX, {}, -30, 10, 2, k=.9375, size=(60, 48), ground=44))
        small = FM.framed(ims)
        rows = [[FM.label(FM.bgfill(v, S), t) for v, t in zip(views, ['front', '3/4', 'side', 'back', 'night'])] + [FM.label(small, 'villager / npc / player')]]
        for c in CLIPS:
            fr = []
            for q in range(8):
                u = q / 8 if c in ('idle', 'walk') else q / 7
                fr.append(FM.render(rig, tex, pose_at(rig, c, u), -35, 10, 3, glow=glow, size=(60, 48), ground=44))
            rows.append([FM.label(FM.bgfill(FM.framed(fr), 3), c)])
        FM.grid(rows).convert('RGB').save(out / (name + '.png'))
        print('rendered', name)


STEVE_MIN = FM.STEVE


def gallery():
    """docs/gallery/townsfolk-0.3.png: every faction in a band, all roles at true size next to a vanilla villager and
    vindicator, then enlarged from the front and the back."""
    out = ROOT / 'docs/gallery'
    font = ImageFont.load_default(size=13)
    small = ImageFont.load_default(size=11)
    vil, vin = vanilla('villager'), vanilla('vindicator')
    rows = []
    for fid in FACTIONS:
        names = [f'npc_{fid}_{r}' for r in ROLES] + [f'npc_{fid}']
        loaded = [load(n) for n in names]
        # true size: one model pixel to one image pixel, then the same at 2x, vanilla first
        tiles = []
        for S in (1, 2):
            ims = []
            for v in (vil, vin):
                if v: ims.append(FM.render(v[0], v[1], v[2], -30, 10, S, k=.9375, size=(30, 44), ground=40))
            for rig, tex, glow in loaded:
                ims.append(FM.render(rig, tex, pose_at(rig, 'idle', .25), -30, 10, S, glow=glow, size=(30, 44), ground=40))
            tiles.append(FM.bgfill(FM.framed(ims, gap=3 * S), S))
        big_f, big_b = [], []
        for rig, tex, glow in loaded:
            big_f.append(FM.render(rig, tex, pose_at(rig, 'idle', .25), -28, 10, 5, glow=glow, size=(36, 44), ground=40))
            big_b.append(FM.render(rig, tex, pose_at(rig, 'idle', .25), 152, 10, 5, glow=glow, size=(36, 44), ground=40))
        front, back = FM.bgfill(FM.framed(big_f, gap=8), 5), FM.bgfill(FM.framed(big_b, gap=8), 5)
        lab = Image.new('RGBA', (150, front.height), (26, 20, 32, 255))
        d = ImageDraw.Draw(lab)
        d.text((8, 10), FAC[fid]['name'], fill=(236, 222, 196, 255), font=font)
        kind = {'v': 'vampires', 'w': 'werewolf folk', 'h': 'hunters'}[FAC[fid]['kind']]
        d.text((8, 28), kind, fill=(150, 140, 160, 255), font=small)
        d.text((8, 46), 'merchant  smith\nalchemist  scholar\nnoble  townsfolk', fill=(150, 140, 160, 255), font=small)
        y = 100
        for t, cap in zip(tiles, ('1x with villager,\nvindicator', '2x')):
            d.text((8, y), cap, fill=(120, 112, 130, 255), font=small)
            y += 30
        strip = FM.grid([[tiles[0], tiles[1]]], gap=4)
        rows.append([lab, front, back])
        rows.append([Image.new('RGBA', (150, strip.height), (26, 20, 32, 255)), strip])
    FM.grid(rows, 4).convert('RGB').save(out / 'townsfolk-0.3.png')
    print('gallery written', out / 'townsfolk-0.3.png')


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--render' in args:
        k = args.index('--render')
        sel = args[k + 2:]
        review(args[k + 1], [n for n in names_all() if not sel or any(n == 'npc_' + a or n == a for a in sel)])
    elif '--gallery' in args:
        gallery()
    else:
        done = []
        for n in names_all():
            if args and not any(n == 'npc_' + a or n == a for a in args): continue
            fid, role, var = parse(n)
            rig = build(fid, role, var)
            for c in CLIPS: assert any(a['name'] == c for a in rig.anims), (n, c)
            rig.save()
            done.append(n)
        export(done)
