"""Icons, block textures, worn layers and effect icons of the second gear round (docs/GEAR.md section 7). Hand-written grids, deterministic, no vanilla
pixels are read at generation time (tools/gear_sheet.py reads them only to build review sheets).

    python tools/tex_gear2.py [--sheet FILE]

A grid is 16 rows of 16 characters. '.' is empty; every other character is a key of the palette of that item; the one pixel outline is added all round
by the code in a dark shade of the item ('O' in the palette). Shading follows the vanilla reading: a light upper left, a shaded lower right.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'
EFFECT = ROOT / 'src/main/resources/assets/noctis/textures/mob_effect'
EQ = ROOT / 'src/main/resources/assets/noctis/textures/entity/equipment'


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mixc(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ramp(*hexes):
    return [rgb(h) for h in hexes]


def grid(rows, pal, outline=True, size=16):
    """rows -> RGBA image. pal maps a character to a colour tuple or a hex; the key 'O' is the outline colour."""
    rows = [r.ljust(size, '.') for r in rows] + ['.' * size] * (size - len(rows))
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    cells = {}
    for y, row in enumerate(rows):
        assert len(row) <= size, (y, row)
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            c = pal[ch]
            cells[(x, y)] = rgb(c) if isinstance(c, str) else tuple(c)
    if outline and 'O' in pal:
        o = pal['O']
        o = rgb(o) if isinstance(o, str) else tuple(o)
        edge = {}
        for (x, y) in cells:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = (x + dx, y + dy)
                if nb not in cells and 0 <= nb[0] < size and 0 <= nb[1] < size:
                    edge[nb] = o
        cells.update(edge)
    for (x, y), c in cells.items():
        im.putpixel((x, y), c + (255,))
    return im


# ---------------------------------------------------------------- shared small palettes
STONE = dict(O='#2a2c34', a='#d8dae0', b='#b4b8c2', c='#8e939f', d='#6a707c', e='#4a4f5a')
WOOD = dict(w='#c49a68', x='#a8703c', y='#6a4220')


def pal(**kw):
    p = dict(STONE)
    p.update(kw)
    return p


# ---------------------------------------------------------------- whetstones: five shapes, so none is a recolour of another
def whet_spirit_iron():
    # a slab of grey stone with a pale green wrap tied round the middle
    return grid([
        "................", "................", "................", "......aaaaaaaa..", "....aabbbbbbbc..", "...abbbbbbbbbcd.", "..abbbGgbbbbccd.", "..abbbGgbbbccdd.",
        "..acccGgcccddee.", "..ccdcGgdddeee..", "..cddddGgdeee...", "...eeeeGgeee....", "................", "................", "................", "................"],
        pal(G='#bdeedd', g='#4a9884', O='#14302a'))


def whet_silver():
    # a fat block of pale stone with a bright silver inlay line along the top and dust specks
    return grid([
        "................", "................", "................", "....aaaaaaaaa...", "...aSSSSSSSSSb..", "..abbbbbbbbbbbc.", "..abbbbbbbbbbcd.", "..abbbbbbbbbccd.",
        "..acccccccccdd..", "..cddddddddddee.", "..cdeeeeeeeeee..", "...eeeeeeeee....", "................", "................", "................", "................"],
        pal(S='#ffffff', s='#dfe8f2', a='#e8eaf0', b='#c2c6d0', c='#9aa0ae', d='#767c8a', e='#565c6a', O='#232b3c'))


def whet_moonsteel():
    # a long bar with a crescent notch cut from the lit edge and a cold blue sheen
    return grid([
        "................", "................", "................", "........aaaaaaa.", "......aabbbbbbbc", "....aabbbbbbbbcd", "...abbbN.bbbbcdd", "..abbbNNbbbbcddd",
        "..abbbbNNbbcdde.", "..accccNccdddee.", "...cdddddddeee..", "....eeeeeeee....", "................", "................", "................", "................"],
        pal(a='#d6ecff', b='#8fb4e6', c='#5f86c4', d='#3e62a0', e='#2c4678', N='#f6fbff', O='#101c3c'))


def whet_sunstone():
    # a small grindstone wheel in gold stone with an iron hub and a pinch of glints
    return grid([
        "................", "................", "......aaaaaa....", "....aabbbbbbc...", "...abbbbbbbbbc..", "..abbbbhhbbbbc..", "..abbbhHHhbbcd..", "..abbbhHHhbbcd..",
        "..abbbbhhbbccd..", "...acbbbbbbcdd..", "....ccccccddd...", ".....dddddee....", "................", "................", "................", "................"],
        pal(a='#fff0b0', b='#f6c640', c='#d4941c', d='#a8681a', e='#7c4a12', h='#8e939f', H='#3a3e48', O='#4a2a08'))


def whet_vermilion():
    # a dark, fine-grained slab split by a glowing red seam; a lit top edge and a few embers
    return grid([
        "................", "................", "................", "....aaaaaaaa....", "..aabbbbbbbbc...", ".abbbbRrbbbbbcd.", ".abbbbbRrbbbbcd.", ".abbbbbbRRbbccd.",
        ".acccccccRrccdd.", ".cddddddddRrdde.", "..deeeeeeeeRee..", "...eeeeeeeeee...", "................", "................", "................", "................"],
        dict(a='#7a8090', b='#565c6c', c='#3e4352', d='#2c303c', e='#1e212a', R='#ff7a52', r='#c83a2e', O='#120a0c'))


# ---------------------------------------------------------------- kits
def armourers_kit():
    # a rolled leather case tied with a strap, a small hammer and a steel plate sticking out of it
    return grid([
        "................", "..........hhh...", ".........hmmm...", "........hmmmd...", "..lllll.hdd.....", ".lLLLLLl........", ".lLsssLlppp.....", ".lLsssLlpPPp....",
        ".lLLLLLlpPPp....", ".lLsssLllpPp....", ".lLsssLl.ppp....", ".lLLLLLl........", "..lllll.........", "................", "................", "................"],
        dict(O='#2a1a10', l='#c8a070', L='#9a6a3c', s='#5a3a1c', h='#e6edf6', m='#b4bccc', d='#6a748a', p='#e6edf6', P='#9aa6bc'))


def hidewrights_kit():
    # a curved bone needle threaded with sinew over a folded scrap of hide
    return grid([
        "................", "................", "........hhhh....", "......hhhhhh....", ".....hh.........", "....hh..........", "....hh...aaaa...", "....hh..abbbbc..",
        ".....h.abbbbbcd.", "......hhabbBBbcd", ".......hcbbbbcdd", "........cccccdd.", ".........dddd...", "................", "................", "................"],
        dict(O='#2a1c10', h='#efe6cc', a='#d2b48c', b='#a07a56', B='#76563c', c='#76563c', d='#4a3426'))


# ---------------------------------------------------------------- arrows: a shaft on the diagonal (u = x + y = 15), a head along it, three vane pairs at the tail
def arrow_img(head, c, out, gap=()):
    """head: {v: half_width} with v = x - y along the diagonal; pixels with |x + y - 15| <= half_width are the head (a lattice diagonal, so no checker).
    gap: the v values whose centre line is left open (the two horns of a crescent). c: hi/mid/lo head colours, s/S shaft, f/g vanes."""
    px = {}
    for x in range(2, 12):
        px[(x, 15 - x)] = c['s']
        px[(x + 1, 15 - x)] = c['S']
    for x in range(2, 6):
        for pos in ((x - 1, 15 - x), (x, 16 - x)):
            if 0 <= pos[0] < 16 and 0 <= pos[1] < 16:
                px[pos] = c['f']
    for x in (3, 4):
        for pos in ((x - 2, 15 - x), (x, 17 - x)):
            if 0 <= pos[0] < 16 and 0 <= pos[1] < 16:
                px[pos] = c['g']
    for y in range(16):
        for x in range(16):
            v, d = x - y, x + y - 15
            if v in head and abs(d) <= head[v]:
                if v in gap and abs(d) <= 1:
                    continue
                px[(x, y)] = c['hi'] if d < 0 else (c['mid'] if d == 0 else c['lo'])
    cells = set(px)
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + dx, y + dy)
            if nb not in cells and 0 <= nb[0] < 16 and 0 <= nb[1] < 16:
                px[nb] = out
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for (x, y), col in px.items():
        im.putpixel((x, y), tuple(col) + (255,))
    return im


def silver_arrow():
    # a long leaf-shaped silver head
    c = dict(hi=rgb('#ffffff'), mid=rgb('#dfe8f2'), lo=rgb('#8e9db6'), s=rgb('#c49a68'), S=rgb('#8a6238'), f=rgb('#f2f2f2'), g=rgb('#bcbcc4'))
    return arrow_img({15: 0, 14: 1, 13: 2, 12: 2, 11: 2, 10: 1, 9: 1, 8: 0}, c, rgb('#2a3244'))


def silver_bolt():
    # a short square-headed bolt: a blunt silver head, a stubby shaft, a leather vane
    c = dict(hi=rgb('#ffffff'), mid=rgb('#bcc9da'), lo=rgb('#8e9db6'), s=rgb('#c49a68'), S=rgb('#8a6238'), f=rgb('#7a4668'), g=rgb('#4e2c46'))
    return arrow_img({15: 1, 14: 2, 13: 2, 12: 3, 11: 3, 10: 2, 9: 1}, c, rgb('#2a3244'))


def sunstone_arrow():
    # a flame head with a split tip, orange fletching
    c = dict(hi=rgb('#ffe27a'), mid=rgb('#f0a020'), lo=rgb('#c77614'), s=rgb('#c49a68'), S=rgb('#8a6238'), f=rgb('#ffb040'), g=rgb('#e0602a'))
    return arrow_img({15: 0, 14: 1, 13: 2, 12: 3, 11: 2, 10: 2, 9: 1}, c, rgb('#4a2406'))


def moonsteel_arrow():
    # a crescent head: two horns that leave a gap between them, dark blue shaft, pale vanes
    c = dict(hi=rgb('#f0f8ff'), mid=rgb('#8fb4e6'), lo=rgb('#4a7fcb'), s=rgb('#44527e'), S=rgb('#2a3558'), f=rgb('#cfe8ff'), g=rgb('#8fb4e6'))
    return arrow_img({15: 1, 14: 2, 13: 3, 12: 3, 11: 2, 10: 1}, c, rgb('#14244a'), gap=(13, 12, 11))


# ---------------------------------------------------------------- bandages
def bandage():
    # a roll of linen seen end-on with a loose strip curling off the lower right, a faint red mark
    return grid([
        "................", "................", "....wwwwww......", "..wwWWWWWWww....", ".wWWWwwwwWWWw...", ".wWWwWWWWwWWw...", ".wWWwWrrWwWWw...", ".wWWwWWWWwWWw...",
        ".wWWWwwwwWWWw...", "..wwWWWWWWwwwww.", "....wwwwwwwWWWw.", "...........wwww.", "................", "................", "................", "................"],
        dict(O='#4a4458', w='#d8d2c6', W='#f6f2ea', r='#c83a4a'))


def hunters_dressing():
    # a folded pad on crossed linen straps with a silver stud and a green herb leaf
    return grid([
        "................", "................", ".wwW.......Wwww.", ".wWwW.....WwWWw.", "..wWwW...WwWWw..", "...wWwWWWWWWw...", "....wWpppppWw...", "....wWpGGGpWw...",
        "...wWwpGGGpwWw..", "..wWWwppSppwwWw.", ".wWWw.wpppw.wWWw", ".wWw..wwwww..wWw", "................", "................", "................", "................"],
        dict(O='#4a4458', w='#d8d2c6', W='#f6f2ea', p='#e8dfc4', G='#6aa05a', S='#dfe8f2'))


# ---------------------------------------------------------------- pouches
def hide_satchel():
    return grid([
        "................", "......ssss......", ".....s....s.....", "....ssssssss....", "...hhhhhhhhhh...", "..hBBBBBBBBBBh..", "..hBBBbbbbBBBh..", "..hBBbbbbbbBBh..",
        "..hBBbbKKbbBBh..", "..hBBBbKKbBBBh..", "..hBBBBBBBBBBh..", "..hdBBBBBBBBdh..", "...hdddddddddh..", "....hhhhhhhhh...", "................", "................"],
        dict(O='#2a1c10', s='#d9c89a', h='#d2b48c', B='#a07a56', b='#76563c', d='#4a3426', K='#e8c040'))


def batskin_quiver():
    # a tall tube with a flared mouth, a strap and the tail of arrows poking out
    return grid([
        "................", ".......F.F......", "......FfFfF.....", "......FfFfF.....", ".....mmmmmmm....", ".....mPPPPPm....", "....sPppppPPm...", "....sPppppPPm...",
        ".....sPppppPd...", ".....sPppppPd...", "......sPppPdd...", "......sPppPd....", ".......sPPdd....", ".......ddddd....", "................", "................"],
        dict(O='#140a14', F='#f2f2f2', f='#bcbcc4', m='#a8709a', P='#7a4668', p='#4e2c46', s='#d9a46c', d='#2c1628'))


def herb_pouch():
    # a round drawstring pouch in leather with a green sprig showing and a yellow flower
    return grid([
        "................", "......G..y......", ".....GgG.yY.....", "......gGyYy.....", ".....ccccc......", "....cLLLLLc.....", "...cLLLLLLLc....", "..cLLllllLLLc...",
        "..cLllllllLLc...", "..cLllllllLLd...", "..cLLllllLLdd...", "..cdLLLLLLddd...", "...cddddddd.....", "....ddddd.......", "................", "................"],
        dict(O='#2a1c10', G='#6aa05a', g='#3e7a3a', y='#f2d24a', Y='#d49a1a', c='#d2b48c', L='#a8764c', l='#8a5c38', d='#5a3a24'))


# ---------------------------------------------------------------- rope and the hook
def rope():
    # a coil: two turns of twisted fibre seen from the side, a loose end
    return grid([
        "................", "................", "....ffffff......", "..ffFFFFFFff....", ".fFFfffffFFf....", ".fFf.....fFf....", ".fFf.....fFf....", ".fFFf...fFFf....",
        "..fFFFfFFFff....", "...ffFFFFfff.ff.", "....ffffff..fFf.", "..........fFff..", "..........ffF...", "................", "................", "................"],
        dict(O='#4a3a24', F='#d8c08a', f='#a88858'))


def grappling_hook():
    # a three-pronged iron grapnel on a short length of chain and rope, drawn on the diagonal like a tool
    return grid([
        "................", "...........aa...", "..........aHha..", ".........aH.ha..", "........aH..aa..", ".......aHhaa....", "......aHhaa.....", ".....aHha.......",
        "...kaHha........", "..kK.aa.........", ".kKk............", "kRRk............", "RRkk............", "RR..............", "................", "................"],
        dict(O='#2a2c34', H='#eef1f6', h='#a9b0be', a='#6a707c', k='#8e939f', K='#d8dae0', R='#d8c08a'))


# ---------------------------------------------------------------- refined ore lumps: rock with metal veins and a bright polished face
def _lump(metal, hi, mid, lo, rock, out, spark):
    return grid([
        "................", "................", "......rrrr......", "....rrRRRRrr....", "...rRRmmhhRRr...", "..rRmmhhhmmRr...", "..rRmhhhhmmmr...", "..rRmmhhmmmlr...",
        "..rRRmmmmmllr...", "...rRRmmmllrr...", "....rrRRlrr.....", ".....rrrrr......", "................", "................", "................", "................"],
        dict(O=out, r=rock[0], R=rock[1], h=hi, m=mid, l=lo))


def purified(kind):
    cfg = {
        'silver': (('#ffffff', '#dfe8f2', '#8e9db6'), ('#6a7080', '#8a90a0'), '#232b3c'),
        'spirit_iron': (('#f4fff9', '#a5e6cf', '#4a9884'), ('#4a5558', '#6a7a7c'), '#142e28'),
        'frostgold': (('#fff6d0', '#f6e08a', '#b89440'), ('#6a6458', '#8a8472'), '#3e2e12'),
        'moonsteel': (('#f0f8ff', '#a8d4f6', '#4a7fcb'), ('#4a4e60', '#666b82'), '#101c3c'),
    }[kind]
    hi, mid, lo = cfg[0]
    im = _lump(kind, hi, mid, lo, cfg[1], cfg[2], None)
    # a sparkle that says it was purified, at a different place for each metal
    sp = {'silver': (10, 5), 'spirit_iron': (5, 5), 'frostgold': (11, 7), 'moonsteel': (4, 7)}[kind]
    for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
        x, y = sp[0] + dx, sp[1] + dy
        if im.getpixel((x, y))[3]:
            im.putpixel((x, y), (255, 255, 255, 255) if (dx, dy) == (0, 0) else rgb(hi) + (255,))
    return im


# ---------------------------------------------------------------- cooking
def raw_beast_meat():
    return grid([
        "................", "................", "....rrrrrrr.....", "..rrRRRRRRRrr...", ".rRRrrRRRwRRRr..", ".rRrRRRRRRRRRr..", ".rRRRRrRRRrRRr..", "..rRRRRRRRRRr...",
        "...rrRRRRRrr....", "....rrrrrr......", "................", "................", "................", "................", "................", "................"],
        dict(O='#3a0e12', r='#a8323c', R='#c8505a', w='#f0d8d0'))


def beast_jerky():
    # a dried strip, dark and twisted, with a coarse salt crust
    return grid([
        "................", "................", "................", "...........bbb..", ".........bbBBb..", ".......bbBBBBb..", "......bBBbBBb...", ".....bBBBbBBb...",
        "....bBBBBBbb....", "...bBBsBBbb.....", "..bBBBBBbb......", "..bBBsBbb.......", "...bbbb.........", "................", "................", "................"],
        dict(O='#241008', b='#6a3a28', B='#8e5238', s='#f2e8d8'))


def root_stew():
    return grid([
        "................", "................", "................", "...rrrrrrrrrr...", "..rSSSSSSSSSSr..", ".rSbbGGbbRRbbSr.", ".rSbRbbGgbbRbSr.", ".rSSSSSSSSSSSSr.",
        "..rBBBBBBBBBBr..", "..rBBBBBBBBBBr..", "...rBBBBBBBBr...", "....rrrrrrrr....", "................", "................", "................", "................"],
        dict(O='#2a1c10', r='#6a4a2c', S='#8a6a44', b='#d9a45a', G='#6aa05a', g='#3e7a3a', R='#b8683a', B='#5a3c22'))


# ---------------------------------------------------------------- charms (accessories)
def bone_ring():
    return grid([
        "................", "................", "......hhh.......", ".....hHHHh......", "....hH...Hh.....", "...hH.....Hh....", "...hH.....Hd....", "...hH.....Hd....",
        "....hH...Hd.....", ".....hdddd......", "................", "................", "................", "................", "................", "................"],
        dict(O='#2c261c', h='#f2ead2', H='#cfc3a0', d='#a89a78'))


def wolfhide_belt():
    return grid([
        "................", "................", "................", "................", "..BBBBBBBBBBBB..", ".BbbbbbbbbbbbbB.", ".BbggGGGGGGggbB.", ".BbgGKKKKKKGgbB.",
        ".BbggGGGGGGggbB.", ".BbbbbbbbbbbbbB.", "..BBBBBBBBBBBB..", "................", "................", "................", "................", "................"],
        dict(O='#241810', B='#76563c', b='#a07a56', g='#c8a070', G='#8c8472', K='#e8c040'))


def membrane_charm():
    return grid([
        "................", "......ss........", ".....s..s.......", ".....s..s.......", "......ss........", ".....mmmm.......", "..p.mPPPPm.p....", ".pPmPpppPPmPp...",
        ".pPPpPppPpPPp...", "..pPPPpPPPPp....", "...pPppPPpp.....", "....pp..pp......", "................", "................", "................", "................"],
        dict(O='#140a14', s='#d9a46c', m='#a8709a', P='#7a4668', p='#4e2c46'))


def shroud_pin():
    return grid([
        "................", "................", ".......hhh......", "......hHHHh.....", ".....hHbbbHh....", ".....hHbXbHh....", ".....hHbbbHd....", "......hHHHd.....",
        ".......hhd......", "......c.c.c.....", ".....c..c..c....", ".....c.c.c.c....", "................", "................", "................", "................"],
        dict(O='#161e2c', h='#eaf8ff', H='#aaf4ff', b='#8aa0bc', X='#ffffff', d='#4ab0c8', c='#aac0d8'))


def chitin_clasp():
    return grid([
        "................", "................", "....aaaaaaaa....", "...aBBBBBBBBa...", "..aBbbbbbbbbBa..", "..aBbXXXXXXbBa..", "..aBbXxxxxXbBa..", "..aBbbbbbbbbBa..",
        "...aBBBBBBBBa...", "....aaaaaaaa....", "................", "................", "................", "................", "................", "................"],
        dict(O='#14080c', a='#5a2430', B='#8e3a48', b='#cc6672', X='#ffe070', x='#e08a20'))


# ---------------------------------------------------------------- worn pieces: icons
def travelling_cloak():
    # a hooded travelling cloak hanging open at the front, clasp at the throat, ragged hem
    return grid([
        "................", ".....hhhhhh.....", "....hHHHHHHh....", "...hHHhhhhHHh...", "...hHhg..ghHh...", "..hHHhggggHHHh..", "..hHHcGggGcHHh..", "..hHHHhggHHHHd..",
        "..hHHHhggHHHdd..", ".hHHHHhggHHHHdd.", ".hHHHhHggHhHHdd.", ".hHHHhHggHhHHdd.", ".hHHhHHggHHhHdd.", ".hHhHHHggHHHhdd.", ".hdhdHd..dHdhdd.", "..d.d.d..d.d.d.."],
        dict(O='#2a1a10', h='#b08a62', H='#8c6a46', g='#5a3e28', c='#e8c040', G='#c49a28', d='#6a4a30'))


def wraith_mantle():
    # a pale, light mantle that thins to wisps at the hem
    return grid([
        "................", "....hhhhhhhh....", "...hMMMMMMMMh...", "..hMMmmmmmmMMh..", "..hMmm.cc.mmMh..", ".hMMmm.cc.mmMMh.", ".hMMMmmmmmmMMMd.", ".hMMMMmmmmMMMMd.",
        ".hMMMmMMMMmMMMd.", ".hMMmMMMMMMmMMd.", ".hMMmMMMMMMmMdd.", "..hMmMMmmMMmMd..", "..hdMm.MM.mMd...", "...d.m.dd.m.d...", "...d..d..d..d...", "................"],
        dict(O='#34506a', h='#e6f4ff', M='#b6d4ec', m='#88acd0', c='#4ab0c8', d='#6a8cb0'))


def miners_headlamp():
    # an iron cap with a brow band and a lamp on the front that throws a short beam
    return grid([
        "................", "................", "....hhhhhhh.....", "..hhHHHHHHHhh...", ".hHHHHHHHHHHHh..", ".hHHHHHHHHHHHd..", ".hHHHHHHHHHHHd..", ".hBBBBBBBBBBBd..",
        ".hdd.yyyy.ddd...", ".hd.yYYYYy.dd...", "....yYWWYy......", "....yYYYYy......", ".....yyyy.......", "................", "................", "................"],
        dict(O='#1c2030', h='#aab2c2', H='#7d8698', B='#4a5062', d='#3a4052', y='#6a5a28', Y='#ffd84a', W='#ffffff'))


# ---------------------------------------------------------------- worn layers (humanoid, 64x32): cloth with folds across body and arms; a lamp on a cap
def _cloth(img, box, hi, mid, lo, fold, trim=None, trim_rows=2):
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            col = mid
            k = (x * 7 + y // 3) % 5
            if k == 0:
                col = hi
            elif k == 3:
                col = lo
            if fold and (x - x0) % fold == 0:
                col = lo
            if trim and y >= y1 - trim_rows:
                col = trim[(x + y) % len(trim)]
            img.putpixel((x, y), rgb(col) + (255,))


def cloak_layer(hi, mid, lo, trim, clasp):
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    for box in ((16, 20, 40, 32), (40, 20, 56, 32)):
        _cloth(im, box, hi, mid, lo, 4, trim)
    for box in ((20, 16, 36, 20), (44, 16, 52, 20)):
        _cloth(im, box, hi, mid, lo, 0)
    for x, y in ((23, 21), (24, 21), (23, 22), (24, 22)):
        im.putpixel((x, y), rgb(clasp) + (255,))
    im.putpixel((23, 21), (255, 255, 255, 255))
    return im


def wraith_layer():
    im = cloak_layer('#e6f4ff', '#b6d4ec', '#88acd0', ['#6a8cb0', '#88acd0', '#b6d4ec'], '#4ab0c8')
    # the hem fades: every second pixel of the last rows is dropped
    for box in ((16, 28, 40, 32), (40, 28, 56, 32)):
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                if (x + y) % 2 == 0:
                    im.putpixel((x, y), (0, 0, 0, 0))
    return im


def travelling_layer():
    return cloak_layer('#b08a62', '#8c6a46', '#5a3e28', ['#5a3e28', '#6a4a30', '#8c6a46'], '#e8c040')


def headlamp_layer():
    im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    hi, mid, lo, band = rgb('#aab2c2'), rgb('#7d8698'), rgb('#4a5062'), rgb('#4a5062')
    # head: top 8..16 x 0..8, right 0..8 / front 8..16 / left 16..24 / back 24..32, rows 8..16
    for y in range(0, 8):
        for x in range(8, 16):
            im.putpixel((x, y), hi + (255,))
    for x0 in (0, 8, 16, 24):
        for y in range(8, 12):
            for x in range(x0, x0 + 8):
                im.putpixel((x, y), (mid if (x + y) % 3 else hi) + (255,))
        for x in range(x0, x0 + 8):
            im.putpixel((x, 12), band + (255,))
    # the lamp on the front face: a brass housing and a bright lens
    for x in range(10, 14):
        for y in range(13, 15):
            im.putpixel((x, y), rgb('#6a5a28') + (255,))
    for x in (11, 12):
        im.putpixel((x, 13), rgb('#ffd84a') + (255,))
        im.putpixel((x, 14), rgb('#ffffff') + (255,))
    return im


# ---------------------------------------------------------------- blocks: lantern (own UV layout of tools/gear2.py), ladder, forge bench
def lantern_tex(metal, glass, glass_hi, dark):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    m, mh, ml = rgb(metal[0]), rgb(metal[1]), rgb(metal[2])
    gl, gh = rgb(glass), rgb(glass_hi)
    for x in range(0, 8):
        for y in range(0, 2):
            im.putpixel((x, y), (mh if y == 0 else m) + (255,))
    for x in range(0, 6):
        for y in range(3, 10):
            c = gh if (x in (2, 3) and y in (5, 6, 7)) else gl
            if x == 0 or x == 5:
                c = mix_(gl, rgb(dark), .35)
            im.putpixel((x, y), c + (255,))
    for x in range(8, 16):
        for y in range(0, 8):
            edge = x in (8, 15) or y in (0, 7)
            im.putpixel((x, y), (ml if edge else (mh if (x + y) % 5 == 0 else m)) + (255,))
    for x in range(0, 6):
        for y in range(10, 16):
            c = gh if (x in (2, 3) and y in (12, 13)) else gl
            im.putpixel((x, y), c + (255,))
    for x in range(8, 12):
        for y in range(8, 16):
            im.putpixel((x, y), (ml if x == 11 else m) + (255,))
    return im


def mix_(a, b, t):
    return mixc(a, b, t)


def lantern_icon(metal, glass, glass_hi, dark):
    # the item: a hanging lantern seen from the front
    rows = [
        "................", ".......kk.......", "......k..k......", "......k..k......", ".....mmmmmm.....", "....mMMMMMMm....", ".....mmmmmm.....", ".....gGGGGg.....",
        ".....gGhhGg.....", ".....gGhhGg.....", ".....gGGGGg.....", ".....gGGGGg.....", ".....mmmmmm.....", "....mMMMMMMm....", ".....mmmmmm.....", "................"]
    return grid(rows, dict(O=dark, k=metal[2], m=metal[1], M=metal[0], g=glass_hi, G=glass, h='#ffffff'))


LANTERN_STYLE = {
    'silver_lantern': (('#c4cad8', '#eef1f6', '#7d8698'), '#ffe9a0', '#fffbe0', '#1c2434'),
    'moonsteel_lantern': (('#6a8cc8', '#a8c4f0', '#3e5aa0'), '#8fd0ff', '#e0f6ff', '#101c3c'),
    'sunstone_lantern': (('#e0a838', '#ffe27a', '#a8741a'), '#ffb040', '#fff0b0', '#3a2408'),
}


def rope_ladder_tex():
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    rope_a, rope_b, rung = rgb('#d8c08a'), rgb('#a88858'), rgb('#8a5c38')
    for y in range(16):
        for x in (2, 3, 12, 13):
            im.putpixel((x, y), (rope_a if (y // 2) % 2 == 0 else rope_b) + (255,))
    for y in (3, 4, 11, 12):
        for x in range(2, 14):
            im.putpixel((x, y), (rung if y in (3, 11) else rgb('#5a3a24')) + (255,))
    return im


def forge_bench_tex(part):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 255))
    stone = [rgb(h) for h in ('#9a9ea8', '#868a96', '#6e7280', '#565a66')]
    wood = [rgb(h) for h in ('#a8703c', '#8c5a2c', '#6a4220')]
    for y in range(16):
        for x in range(16):
            n = (x * 5 + y * 3 + (x ^ y)) % 7
            if part == 'top':
                c = stone[0] if n in (0,) else stone[1] if n < 4 else stone[2]
                if x in (0, 15) or y in (0, 15):
                    c = stone[3]
                # an iron plate with a groove and two rivets
                if 3 <= x <= 12 and 3 <= y <= 12:
                    c = rgb('#3e4252') if (x in (3, 12) or y in (3, 12)) else rgb('#555b6e') if (x + y) % 4 else rgb('#62697e')
                if (x, y) in ((4, 4), (11, 4), (4, 11), (11, 11)):
                    c = rgb('#d8dae0')
                if y == 7 or y == 8:
                    c = rgb('#2c303c') if 5 <= x <= 10 else c
            elif part == 'side':
                c = stone[0] if n == 0 else stone[1] if n < 4 else stone[2]
                if y < 4:
                    c = stone[3] if y == 3 else stone[1]
                if y >= 4:
                    c = wood[0] if (x % 5) else wood[2]
                    if y == 4 or y == 15:
                        c = wood[1]
                if 5 <= y <= 9 and 4 <= x <= 11:
                    c = rgb('#c4cad8') if (x, y) in ((6, 6), (9, 6)) else rgb('#3a3e4c')
            else:
                c = wood[1] if (x + y) % 3 else wood[2]
            im.putpixel((x, y), c + (255,))
    return im


# ---------------------------------------------------------------- effect icons (18x18 as vanilla): drawn from a 9x9 motif doubled? no: hand grids, 18 wide
def effect(rows, pal_):
    im = Image.new('RGBA', (18, 18), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x + 1, y + 1), rgb(pal_[ch]) + (255,))
    return im


def effects():
    E = {}
    E['shroud_step'] = effect([
        "................", "......hhhh......", ".....hHHHHh.....", "....hHhhhhHh....", "....hHh..hHh....", "....hHhhhhHh....", ".....hHHHHh.....", "....hHHHHHHh....",
        "...hHHhHHhHHh...", "...hHhhHHhhHh...", "...hhh.hh.hhh...", "..hh..h..h..hh..", "................", "................", "................", "................"],
        dict(h='#e6f4ff', H='#88acd0'))
    E['stoneskin'] = effect([
        "................", ".....hhhhhh.....", "....hHHHHHHh....", "...hHHhHHHHHh...", "...hHHHHHhHHh...", "...hHHHhHHHHd...", "...hHhHHHHHHd...", "...hHHHHHHhHd...",
        "...hHHhHHHHdd...", "....hHHHHHHd....", ".....hdddddd....", "................", "................", "................", "................", "................"],
        dict(h='#e6dcc0', H='#b8aa88', d='#7a6e54'))
    E['chitin_ward'] = effect([
        "................", ".....hhhhhh.....", "....hRRRRRRh....", "...hRrrRRrrRh...", "...hRRRRRRRRh...", "...hRrRRRRrRh...", "...hRRrrrrRRd...", "....hRRRRRRd....",
        ".....hRRRRd.....", "......hRRd......", ".......hd.......", "................", "................", "................", "................", "................"],
        dict(h='#e08a96', R='#a04050', r='#6a2030', d='#4a1420'))
    E['night_eyes'] = effect([
        "................", "................", "................", "....hhhhhhhh....", "..hhPPPPPPPPhh..", ".hPPPppWWppPPPh.", ".hPPPpWppWpPPPh.", ".hPPPpWppWpPPPh.",
        ".hPPPppWWppPPPh.", "..hhPPPPPPPPhh..", "....hhhhhhhh....", "................", "................", "................", "................", "................"],
        dict(h='#d8b8f8', P='#9a58d8', p='#5a2a8a', W='#ffffff'))
    E['wolf_sense'] = effect([
        "................", "...h......h.....", "..hHh....hHh....", "..hHHh..hHHh....", "..hHHHhhHHHh....", "..hHHHHHHHHh....", "..hHwHHHHwHh....", "..hHHHHHHHHh....",
        "...hHHhhHHh.....", "....hHKKHh......", ".....hKKh.......", "......hh........", "................", "................", "................", "................"],
        dict(h='#f0dcc0', H='#c8a070', w='#ffe070', K='#5a3a24'))
    E['hallowed'] = effect([
        "................", ".......hh.......", ".......hh.......", ".......hh.......", "...hhhhhhhhhh...", "...hhhhhhhhhh...", ".......hh.......", ".......hh.......",
        ".......hh.......", "..h....hh....h..", "................", "................", "................", "................", "................", "................"],
        dict(h='#ffffff'))
    return E


# ---------------------------------------------------------------- the registry of everything drawn here
ITEMS = {
    'spirit_iron_whetstone': whet_spirit_iron, 'silver_whetstone': whet_silver, 'moonsteel_whetstone': whet_moonsteel, 'sunstone_whetstone': whet_sunstone,
    'vermilion_whetstone': whet_vermilion, 'armourers_kit': armourers_kit, 'hidewrights_kit': hidewrights_kit,
    'silver_arrow': silver_arrow, 'silver_bolt': silver_bolt, 'sunstone_arrow': sunstone_arrow, 'moonsteel_arrow': moonsteel_arrow,
    'bandage': bandage, 'hunters_dressing': hunters_dressing, 'hide_satchel': hide_satchel, 'batskin_quiver': batskin_quiver, 'herb_pouch': herb_pouch,
    'rope': rope, 'grappling_hook': grappling_hook, 'raw_beast_meat': raw_beast_meat, 'beast_jerky': beast_jerky, 'root_stew': root_stew,
    'bone_ring': bone_ring, 'wolfhide_belt': wolfhide_belt, 'membrane_charm': membrane_charm, 'shroud_pin': shroud_pin, 'chitin_clasp': chitin_clasp,
}
for _k in ('silver', 'spirit_iron', 'frostgold', 'moonsteel'):
    ITEMS['purified_' + _k] = (lambda k=_k: purified(k))


WORN = {'travelling_cloak': travelling_cloak, 'wraith_mantle': wraith_mantle, 'miners_headlamp': miners_headlamp}


def build():
    out = {k: f() for k, f in ITEMS.items()}
    out.update({k: f() for k, f in WORN.items()})
    for k, (m, g, gh, d) in LANTERN_STYLE.items():
        out[k] = lantern_icon(m, g, gh, d)
    return out


def sheet(path, scale=8, cols=8):
    items = build()
    cell = 16 * scale + 8
    rows = (len(items) + cols - 1) // cols
    sh = Image.new('RGBA', (cell * cols, cell * rows), (68, 68, 78, 255))
    for i, (k, im) in enumerate(items.items()):
        sh.alpha_composite(im.resize((16 * scale, 16 * scale), Image.NEAREST), ((i % cols) * cell + 4, (i // cols) * cell + 4))
    sh.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet')
    a = ap.parse_args()
    ITEM.mkdir(parents=True, exist_ok=True)
    for k, im in build().items():
        im.save(ITEM / (k + '.png'))
    for k, im in {**{k: f() for k, f in WORN.items()}}.items():
        im.save(ITEM / (k + '.png'))
    for k, (m, g, gh, d) in LANTERN_STYLE.items():
        lantern_tex(m, g, gh, d).save(BLOCK / (k + '.png'))
        lantern_icon(m, g, gh, d).save(ITEM / (k + '.png'))
    rope_ladder_tex().save(BLOCK / 'rope_ladder.png')
    for part in ('top', 'side', 'bottom'):
        forge_bench_tex(part).save(BLOCK / f'forge_bench_{part}.png')
    EFFECT.mkdir(parents=True, exist_ok=True)
    for k, im in effects().items():
        im.save(EFFECT / (k + '.png'))
    cloak_layer_files = {'travelling_cloak': travelling_layer, 'wraith_mantle': wraith_layer, 'miners_headlamp': headlamp_layer}
    for k, f in cloak_layer_files.items():
        out = EQ / 'humanoid' / (k + '.png')
        out.parent.mkdir(parents=True, exist_ok=True)
        f().save(out)
    if a.sheet:
        sheet(a.sheet)
    print('wrote', len(ITEMS), 'icons')
