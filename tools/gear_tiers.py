"""Armour icons, drawn tier by tier: 12 bloodlines x 5 tiers x helmet, chestplate, leggings, boots.

Every piece is hand-drawn as a half map (the left half, outer edge first) and mirrored, so the two sides always match. The
outline is added by the code around the fill (a dark shade of the material, like vanilla's), and every piece stays inside the
vanilla footprint (helmet 10x9, chestplate 14x13, leggings 10x12, boots 14x10).

Letters
  a b c d   body: dark, mid, light, highlight          T t u   trim: mid, dark, light
  P p       cape: mid, dark                            X x     gem: glow, dark
  K k       opening / inner cloth: near-black, mid     .       empty
Each tier changes the silhouette, the material and the ornament, so a row of five reads as a progression at 1x:
  0 Initiate  leather and cloth      1 Adept     riveted steel       2 Ascendant  painted plate, gilt, plume, cape stub
  3 Exalted   blackened, horned      4 Eternal   ivory and gold, crowned, winged, radiant
The bloodline gives the colours (tools/palette.py) and a small emblem on the helmet brow and the chest.
"""
import os
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from palette import LINES  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / 'src/main/resources/assets/noctis/textures/item'
TIERS = ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_']
LINE_IDS = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade',
            'bjorn']
PAL = dict(LINES)
PAL['frost'] = LINES['frost']


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lum(c):
    return (.3 * c[0] + .59 * c[1] + .11 * c[2]) / 255


def lift(c, floor):
    """Raise a colour that is too dark to read."""
    while lum(c) < floor:
        c = mix(c, (255, 255, 255), .12)
    return c


def ramp(base):
    base = tuple(base)
    return dict(
        O=mix(base, (8, 6, 12), .84), a=mix(base, (8, 6, 12), .38), b=base,
        c=mix(base, (255, 250, 240), .26), d=mix(base, (255, 252, 245), .62))


def materials(line, tier):
    p = PAL[line]
    D, S, A, L = rgb(p['dominant']), rgb(p['second']), rgb(p['accent']), rgb(p['light'])
    steel, leather, gold, ivory = rgb('#a3a6b0'), rgb('#7b5434'), rgb('#e0b44a'), rgb('#efe2b4')
    D = lift(D, .30)
    if tier == 0:
        body, trim, gem, cape = mix(leather, D, .3), D, L, D
    elif tier == 1:
        body, trim, gem, cape = mix(steel, D, .2), D, L, D
    elif tier == 2:
        body, trim, gem, cape = mix(rgb('#6c6f7b'), D, .66), lift(A, .45) if lum(A) < .45 else A, L, D
    elif tier == 3:
        body, trim, gem, cape = lift(mix(rgb('#2c2c38'), D, .22), .16), D, L, mix(D, (10, 8, 14), .35)
    else:
        body, trim, gem, cape = mix(ivory, D, .3), gold, L, mix(D, (255, 255, 255), .12)
    if tier == 2 and line in ('dawn', 'gunwarden'):
        trim = rgb('#7a4a1a') if line == 'dawn' else rgb('#d9d2c0')
    m = {}
    for k, v in ramp(body).items():
        m[k] = v
    for k, v in ramp(trim).items():
        m[{'a': 't', 'b': 'T', 'c': 'u'}.get(k, '_' + k)] = v
    for k, v in ramp(cape).items():
        m[{'a': 'p', 'b': 'P'}.get(k, '__' + k)] = v
    m['X'] = mix(gem, (255, 255, 255), .14)
    m['x'] = mix(gem, (10, 6, 16), .45)
    m['K'] = (14, 10, 18)
    m['k'] = mix(body, (10, 8, 14), .7)
    m['outline'] = m['O']
    return m


# ---------------------------------------------------------------- half maps (outer edge first)
# The silhouettes follow vanilla's iron pieces (two pauldrons and a neck notch, a four-pixel face opening, two-pixel legs with
# a gap, a boot that widens toward the toe) and each tier changes the ornament inside the same footprint.
# Rows start at y3 for helmets (crest rows above the dome), y3 for chestplates, y3 for leggings, y4 for boots.
HELMET = [
    # 0 Initiate: leather coif with jaw flaps
    ['....', '.bcc', 'bccc', 'cbbb', 'bbKK', 'bKKK', 'bKKK', 'abKK', 'a...'],
    # 1 Adept: vanilla steel sallet
    ['....', '.bcc', 'bddd', 'cddc', 'TcKK', 'TKKK', 'cKKK', 'bKKK', '....'],
    # 2 Ascendant: plume on a crest, a gilt brow band, cheek guards
    ['..TT', '.bcT', 'bddT', 'cddc', 'uuuu', 'cKKK', 'cKKK', 'bKKK', 'acK.'],
    # 3 Exalted: horns, a spike, a gem on the brow
    ['t..d', 'tb.c', 'tbdd', 'bddc', 'TTXX', 'cKKK', 'cKKK', 'bKKK', 'abK.'],
    # 4 Eternal: crown points over a short dome, a gem, long cheek guards
    ['u.u.', 'uTuT', 'TTTT', 'cddd', 'cbbb', 'uXXu', 'cKKK', 'bKKK', 'acK.'],
]
CHEST = [
    # 0 tunic: small shoulder straps, lacing, belt
    ['..cb..', '.cbbb.', 'cbbbbb', 'bbbbbb', '.bbbbb', '..bbtt', '..bbtt', '..TTTT', '..bbbb', '..abbb', '...abb'],
    # 1 vanilla steel plate
    ['ddc...', 'dccb..', 'cccdb.', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '..abbb', '...abb'],
    # 2 painted plate: gilt-edged pauldrons, gilt belt, cape stub at the sides
    ['uTTb..', 'dccbb.', 'cccdbb', 'Pbcddd', 'Padddc', 'P.ddcc', 'p.cdcc', 'p.cccc', 'p.TTTT', '..abbb', '...abb'],
    # 3 blackened plate: spiked pauldrons, a gem on the chest, dark cape
    ['dc....', 'dTcb..', 'TTcdb.', 'pbcddd', 'padddc', 'p.ddcc', 'p.cdcc', 'p.cccc', 'p.TTTT', '..abbb', '...abb'],
    # 4 ivory and gold: flared wings, a radiant chest, a long bright cape
    ['uuc...', 'uTcb..', 'TTcdb.', 'PTcddd', 'Pbdddc', 'P.ddcc', 'P.cdcc', 'p.cccc', 'p.TTTT', 'p.abbb', '..pabb'],
]
LEGS = [
    # 0 cloth trousers, wraps
    ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'tT..', 'bb..', 'bb..', 'tT..'],
    # 1 vanilla steel
    ['TTTT', 'ddcc', 'dcbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'bb..', 'tt..', 'aa..'],
    # 2 tassets and a gilt hem
    ['TTTT', 'dTcc', 'dTbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'TT..', 'ba..', 'aa..'],
    # 3 blackened faulds, a gem at the knee, spiked cuffs
    ['TTTT', 'dccc', 'dcbb', 'TTb.', 'dX..', 'cb..', 'cb..', 'TT..', 'db..', 'ba..'],
    # 4 a flowing front panel between the legs, gilt hem, radiant knees
    ['uTTT', 'dccc', 'dcbb', 'dcbP', 'cXbP', 'cbbP', 'cbb.', 'uTb.', 'bab.', 'aa..'],
]
BOOT = [
    # 0 wrapped cloth shoes
    ['..cc', '..cc', '..tT', '..cb', '..cb', '.ccb', 'cbba', 'tT..'],
    # 1 vanilla iron
    ['..dd', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'tta.'],
    # 2 cuffed, with a gilt band
    ['..TT', '..dc', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'bba.'],
    # 3 greaves with a gem and a spike at the heel
    ['..dd', '..cX', '..cc', '..cb', '..cb', '.ccb', 'ccba', 'bbaa'],
    # 4 gilded greaves, a wing at the ankle
    ['..uT', '..dc', '..cX', '..TT', '..cb', '.ccb', 'ccba', 'uTa.'],
]

# ---------------------------------------------------------------- emblems, one per bloodline: half maps, centre column last
EMBLEM = {  # 2 columns x 3 rows, drawn in the gem colour on the brow (tier 2+) and the chest (tier 3+)
    'vesper': ['X.', 'XX', '.X'],      # bat wing
    'strigoi': ['.X', 'XX', '.X'],     # eye
    'lilin': ['.X', 'X.', '.X'],       # rune
    'draugr': ['XX', 'X.', 'XX'],      # skull
    'frost': ['.X', 'XX', '.X'],       # flake
    'moonhowl': ['XX', 'X.', '.X'],    # crescent
    'bloodmaw': ['X.', '.X', 'X.'],    # claw
    'thornhide': ['.X', 'X.', 'XX'],   # leaf
    'dawn': ['X.', '.X', 'XX'],        # ray
    'gunwarden': ['XX', 'X.', 'XX'],   # cog
    'arcanum': ['.X', 'XX', 'X.'],     # star
    'nightblade': ['.X', '.X', 'XX'],  # dagger
    'bjorn': ['X.', '.X', '.X'],       # the Algiz rune (the maps below are hand-drawn and do not stamp it)
}

# ---------------------------------------------------------------- Bjornheim Hold: its own silhouettes
# The twelve older lines share one set of half maps and differ by colour. The Hold is the Norse exception and wears its own
# drawings: a bear-pelt cowl with round ears, a steel cap with a nasal bar and a mail collar, a bear-skull helm, a bronze skull
# helm with woad runes, an oak-and-gold bear helm. Chest, legs and boots follow: pelt collars, mail, studded plate, rune
# plates, a carved oak mantle. Same footprints as vanilla iron.
#   a b c d   the main material (hide, mail, plate, blackened metal, carved oak): dark, mid, light, highlight
#   f g h i   fur: dark, mid, light, highlight         m n o   bone: dark, mid, light
#   T t u     bronze or gold: mid, dark, light          p P w   woad cloth: dark, mid, light
#   X x       rune glow: light, dark                    K k     opening / inner cloth
BJORN = {
    'helmet': [
        # 0 Initiate: a bear-pelt cowl, round ears, bone fangs on the rim of the face opening, fur flaps
        ['.gh.', '.ghh', 'fhhi', 'fghg', 'fgoK', 'fgKK', 'fgKK', 'fgKK', 'fg..'],
        # 1 Adept: a steel cap with a nasal bar, a bronze brow band, fur cheeks, a mail aventail
        ['....', '.bcd', 'bcdd', 'bTTT', 'gKKT', 'gKKT', 'gKKT', 'kckc', 'ckc.'],
        # 2 Ascendant: the bear-skull helm, ears at the corners, dark sockets, a nose ridge, steel cheek guards
        ['on..', '.nmo', 'nnoo', 'nKno', 'nnoo', 'TcKo', 'cbKn', 'bkKm', 'ak..'],
        # 3 Exalted: a blackened skull with a bronze crest, glowing woad eyes
        ['tb.T', '.bcT', 'bcdb', 'TTTT', 'bXdd', 'cbKT', 'cbKT', 'bkKT', 'ak..'],
        # 4 Eternal: a golden bear crown over an oak skull, long fur ruffs
        ['uT.u', 'TbcT', 'bccb', 'TTXX', 'bccb', 'gcKb', 'hgKb', 'ghKb', 'fg..'],
    ],
    'chestplate': [
        # 0 hide tunic, a small fur collar in the neck, crossed straps, a bronze belt
        ['hcc...', 'bccb..', 'cbbbb.', 'bababb', '.babbb', '..bab.', '..bbab', '..tTTu', '..bbbb', '..abbb', '...abb'],
        # 1 mail, a heavy fur collar, a bronze belt
        ['ddcghh', 'dccbgh', 'cbcbgh', 'bcbcbh', '.cbcbc', '..bcbc', '..cbcb', '..TTTu', '..cbcb', '..abbb', '...abb'],
        # 2 plate, a bronze edge, a small fur collar, woad cape stubs
        ['uTc...', 'dccb..', 'cccdb.', 'Pbcddd', 'Padddc', 'P.ddcc', 'p.cdcc', 'p.cccc', 'p.TTTu', '..abbb', '...abb'],
        # 3 bronze and blackened plate, round bronze pauldrons, a rune plate, a woad cape
        ['uTT...', 'TuTb..', 'uTTdb.', 'pbcddd', 'padddc', 'p.ddXX', 'p.cdXX', 'p.cccc', 'p.TTTu', '..abbb', '...abb'],
        # 4 carved oak and gold, a great fur mantle, a radiant rune
        ['ghhghi', 'hggihh', 'ghTTgh', 'PgcdgT', 'Pbdddc', 'P.ddXX', 'P.cdXX', 'p.cccc', 'p.TTTu', 'p.abbb', '..pabb'],
    ],
    'leggings': [
        # 0 hide trousers, leg wraps
        ['tTTt', 'bbbb', 'bbbb', 'bbb.', 'ba..', 'bb..', 'ba..', 'bb..', 'gh..', 'gf..'],
        # 1 mail chausses under a mail skirt
        ['TTTT', 'cbcb', 'bcbc', 'cbc.', 'bc..', 'cb..', 'bc..', 'cb..', 'tt..', 'aa..'],
        # 2 plate tassets, a bronze hem
        ['TTTT', 'dTcc', 'dTbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'TT..', 'ba..', 'aa..'],
        # 3 blackened faulds, rune plates
        ['TTTT', 'dccc', 'dcbb', 'TXb.', 'dX..', 'cb..', 'cb..', 'TT..', 'db..', 'ba..'],
        # 4 carved oak faulds and a fur apron
        ['uTTT', 'dccc', 'dcbb', 'dcbP', 'cXbP', 'cbbP', 'cbb.', 'uTb.', 'bab.', 'aa..'],
    ],
    'boots': [
        # 0 fur-topped hide boots
        ['..gh', '..hg', '..tT', '..cb', '..cb', '.ccb', 'cbba', 'tT..'],
        # 1 iron-shod boots
        ['..dd', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'tta.'],
        # 2 cuffed, a bronze band
        ['..TT', '..dc', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'bba.'],
        # 3 greaves with a rune
        ['..dd', '..cX', '..cc', '..cb', '..cb', '.ccb', 'ccba', 'bbaa'],
        # 4 gilded greaves
        ['..uT', '..dc', '..cX', '..TT', '..cb', '.ccb', 'ccba', 'uTa.'],
    ],
}


def bjorn_materials(tier):
    """Letters of the Bjornheim Hold's maps, tier by tier."""
    ramps = {
        0: dict(body=('#2c1a10', '#4f3220', '#7b5434', '#a67a4c'), trim=('#5a3a1a', '#a8763a', '#d29e56'), out='#1c120c'),
        1: dict(body=('#3f4452', '#6f7585', '#a3a9b8', '#dde1ea'), trim=('#5e3a1a', '#b08a4a', '#dcb870'), out='#1a1814'),
        2: dict(body=('#444b60', '#7482a2', '#aebbd6', '#eef2fa'), trim=('#6a481c', '#d9b36a', '#f6e2a0'), out='#181620'),
        3: dict(body=('#10121a', '#232838', '#3a4258', '#5d6986'), trim=('#6e4318', '#c98f3c', '#f2c66e'), out='#080a14'),
        4: dict(body=('#2a190d', '#4a3524', '#74532f', '#a07a46'), trim=('#8a5f18', '#e0b44a', '#fce08c'), out='#1a0e06'),
    }[tier]
    fur = {0: ('#2a1a10', '#4a3322', '#6f5236', '#9a7b54'), 1: ('#2a1a10', '#4a3322', '#6f5236', '#9a7b54'),
           2: ('#33210f', '#59402a', '#836040', '#b08c60'), 3: ('#23160e', '#3e2a1c', '#5e4430', '#826448'),
           4: ('#5a4126', '#8a6a40', '#bd9a62', '#ecd39a')}[tier]
    glow = ('#8fd0ff', '#2a64b8') if tier < 4 else ('#b4e4ff', '#2f6bb8')
    m = {}
    for k, c in zip('abcd', ramps['body']): m[k] = rgb(c)
    for k, c in zip('fghi', fur): m[k] = rgb(c)
    for k, c in zip('tTu', ramps['trim']): m[k] = rgb(c)
    for k, c in zip('mno', ('#6d5f48', '#b3a47f', '#eee3c3')): m[k] = rgb(c)
    for k, c in zip('pPw', ('#14305e', '#2f6bb8', '#6aa2e2')): m[k] = rgb(c)
    m['X'], m['x'] = rgb(glow[0]), rgb(glow[1])
    m['K'], m['k'] = (14, 10, 18), mix(m['a'], (10, 8, 14), .5)
    m['outline'] = rgb(ramps['out'])
    return m


def mirror(rows, pad=0):
    return [r + r[::-1] for r in rows]


def render(half, mats, w, h, ox, oy):
    """Mirror a half map, add the outline and place it on a 16x16 canvas at (ox, oy) of the first fill pixel."""
    full = mirror(half)
    cells = {}
    for y, row in enumerate(full):
        for x, ch in enumerate(row):
            if ch != '.':
                cells[(x, y)] = mats[ch]
    out = {}
    for (x, y), col in cells.items():
        out[(x, y)] = col
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells:
                out[n] = mats['outline']
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for (x, y), col in out.items():
        X, Y = x + ox, y + oy
        if 0 <= X < 16 and 0 <= Y < 16:
            im.putpixel((X, Y), col + (255,))
    return im


def with_emblem(half, line, mats, at_row, tier, min_tier):
    """Stamp the bloodline emblem on the centre columns of a half map."""
    if tier < min_tier:
        return half
    em = EMBLEM[line]
    half = [list(r) for r in half]
    for dy, er in enumerate(em):
        y = at_row + dy
        if y >= len(half):
            continue
        for dx, ch in enumerate(er):
            x = len(half[y]) - 2 + dx
            if ch == 'X' and 0 <= x < len(half[y]) and half[y][x] not in ('.', 'K'):
                half[y][x] = 'X'
    return [''.join(r) for r in half]


def helmet(line, tier):
    if line == 'bjorn':
        return render(BJORN['helmet'][tier], bjorn_materials(tier), 8, 9, 4, 3)
    m = materials(line, tier)
    half = HELMET[tier]
    brow = {0: None, 1: None, 2: 6, 3: 6, 4: 6}[tier]
    # the brow row already carries the band; the emblem sits on the dome above it
    if tier >= 2:
        half = with_emblem(half, line, m, 3 if tier != 3 else 3, tier, 2)
    return render(half, m, 8, len(half), 4, 3)


def chest(line, tier):
    if line == 'bjorn':
        return render(BJORN['chestplate'][tier], bjorn_materials(tier), 12, 11, 2, 3)
    m = materials(line, tier)
    half = with_emblem(CHEST[tier], line, m, 3, tier, 3)
    return render(half, m, 12, len(half), 2, 3)


def legs(line, tier):
    if line == 'bjorn':
        return render(BJORN['leggings'][tier], bjorn_materials(tier), 8, 10, 4, 3)
    m = materials(line, tier)
    return render(LEGS[tier], m, 8, len(LEGS[tier]), 4, 3)


def boots(line, tier):
    m = bjorn_materials(tier) if line == 'bjorn' else materials(line, tier)
    half = BJORN['boots'][tier] if line == 'bjorn' else BOOT[tier]
    # one boot, outer edge first: draw the left boot from the half map, and the right boot mirrored
    left = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    cells = {}
    for y, row in enumerate(half):
        for x, ch in enumerate(row):
            if ch != '.':
                cells[(x, y)] = m[ch]
    out = dict(cells)
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells:
                out[n] = m['outline']
    for (x, y), col in out.items():
        X, Y = x + 2, y + 4
        if 0 <= X < 16 and 0 <= Y < 16:
            left.putpixel((X, Y), col + (255,))
            R = 15 - X
            if 0 <= R < 16:
                left.putpixel((R, Y), col + (255,))
    return left


MAKE = {'helmet': helmet, 'chestplate': chest, 'leggings': legs, 'boots': boots}


def socket_spots(images):
    """Three rune-socket spots whose 2x2 corner is opaque, not outline and not an opening in every tier's drawing."""
    def solid(im, x, y):
        p = im.getpixel((x, y))
        return p[3] and sum(p[:3]) > 90
    spots = [(abs(x - 7.5) + abs(y - 7.5), x, y) for y in range(15) for x in range(15)
             if all(solid(im, i, j) for im in images for i, j in ((x, y), (x + 1, y), (x, y + 1)))]
    for gap in (4, 3, 2, 1):
        chosen = []
        for _, x, y in sorted(spots):
            if all(abs(x - a) + abs(y - b) >= gap for a, b in chosen):
                chosen.append((x, y))
            if len(chosen) == 3:
                return chosen
    raise ValueError('no socket room')


def write_sockets(line, piece, images, out):
    """The socket overlays (white, light grey, grey) of one piece, placed on its final drawings (the Hold's pieces only: the older
    lines keep the overlays tools/regalia.py placed on their earlier drawings)."""
    for i, (x, y) in enumerate(socket_spots(images)):
        m = Image.new('RGBA', (16, 16))
        m.putpixel((x, y), (255, 255, 255, 255))
        m.putpixel((x + 1, y), (190, 190, 190, 255))
        m.putpixel((x, y + 1), (150, 150, 150, 255))
        m.save(Path(out) / f'socket_{line}_{piece}_{i}.png')


def main(only=None, out=None):
    out = Path(out) if out else OUT
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for line in LINE_IDS:
        if only and line not in only:
            continue
        made = {piece: [] for piece in MAKE}
        for tier in range(5):
            for piece, fn in MAKE.items():
                im = fn(line, tier)
                im.save(out / f'{TIERS[tier]}{line}_{piece}.png')
                made[piece].append(im)
                n += 1
        if line == 'bjorn':
            for piece, images in made.items():
                write_sockets(line, piece, images, out)
    print('armour icons', n)


def sheet(lines, path, out, scale=8):
    parts = ['helmet', 'chestplate', 'leggings', 'boots']
    cell = 16 * scale + 4
    im = Image.new('RGBA', (cell * 20 + 40, cell * len(lines)), (58, 54, 68, 255))
    for r, line in enumerate(lines):
        for pi, part in enumerate(parts):
            for t in range(5):
                a = Image.open(Path(out) / f'{TIERS[t]}{line}_{part}.png').convert('RGBA').resize((16 * scale, 16 * scale), Image.NEAREST)
                im.paste(a, ((pi * 5 + t) * cell + pi * 10, r * cell), a)
    im.convert('RGB').save(path)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = None
    for a in sys.argv[1:]:
        if a.startswith('--out='):
            out = a[6:]
    main(args or None, out)
    for a in sys.argv[1:]:
        if a.startswith('--sheet='):
            sheet(args or LINE_IDS, a[8:], out or OUT)
