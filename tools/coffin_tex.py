"""Pixel art of the vampire coffins (tools/coffin.py): nine 16x16 textures for each of the five styles.

side    outer wall of the lying coffin; rows are heights, so the rim, body and plinth bands line up with the model
plank   the plain wall of the standing coffin and the foot of the lying one
trim    rim, plinth, crown moulding and hinges in the style's metal
lining  tufted padding on the floor and the inner walls
pillow  the pillow under the head
lidh    top of the lid over the head block (x and z are the model x and z)
lidf    top of the lid over the foot block
door_lo / door_hi   front of the standing coffin, lower and upper block
Light comes from the top left. Every material is a six step ramp, darks cool toward violet and lights warm
toward cream, like the vanilla hue shifted ramps. Uses Pillow only.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salon_kit import hsh, vnoise, tile, BLOCK  # noqa: E402
from atelier import RAMPS  # noqa: E402

IRON = ['#0e0f12', '#23262c', '#3a3d46', '#585c68', '#7c818e', '#a8adb8']
STYLES = ['pine', 'vesper', 'strigoi', 'lilin', 'draugr']
NAME = dict(pine='Pine', vesper='Vesper', strigoi='Strigoi', lilin='Lilin', draugr='Draugr')

P = {
    'pine': dict(
        wood=['#2a1d10', '#4d3820', '#6b4f2c', '#86643a', '#a07a48', '#bd9660'],
        trim=IRON,
        lin=['#3a3226', '#6b6048', '#8f8466', '#b3a885', '#cfc4a2', '#e6dcc0'],
        acc=IRON),
    'vesper': dict(
        wood=['#07040a', '#140a12', '#24121e', '#3a2030', '#5a3448', '#8a5a70'],
        trim=['#3a1a1a', '#7a3a34', '#b8665a', '#d98f7e', '#f0b8a0', '#ffe4d2'],
        lin=['#1c0408', '#3c0a14', '#640f20', '#8e1630', '#b82444', '#e04868'],
        acc=['#4a2c08', '#87591c', '#b6842a', '#e0b44a', '#f4d57a', '#fff0b0']),
    'strigoi': dict(
        wood=['#1c1f1a', '#343a30', '#4d5648', '#6b7762', '#8f9a84', '#b9c2ad'],
        trim=['#2a1608', '#5c3414', '#8c5a22', '#b88438', '#dcae58', '#f6d98c'],
        lin=['#0c1608', '#1e3012', '#33501c', '#4c7428', '#6a9a38', '#98c460'],
        acc=RAMPS['moss']),
    'lilin': dict(
        wood=['#120a24', '#241446', '#3a2070', '#5a32a0', '#7e52cc', '#b08cf0'],
        trim=['#1c2030', '#454c64', '#7a849c', '#aab3c8', '#d2d9ea', '#f4f7ff'],
        lin=['#1c0a2c', '#38144e', '#5a2078', '#7e32a0', '#a450c8', '#d088f0'],
        acc=['#1c2030', '#454c64', '#7a849c', '#aab3c8', '#d2d9ea', '#f4f7ff']),
    'draugr': dict(
        wood=['#4a4438', '#7a7260', '#a89f86', '#cfc5a8', '#e6dec6', '#f6f0dc'],
        trim=IRON,
        lin=['#14080a', '#2e100e', '#52180f', '#7a2214', '#a4361e', '#d05a30'],
        acc=IRON),
}

# lying profile: (z1, z2, x1, x2) in coffin pixels along the 32 pixel length, head first
SEG = [(0, 2, 3.5, 12.5), (2, 5, 2, 14), (5, 12, 1, 15), (12, 17, 2, 14), (17, 22, 3, 13), (22, 27, 4, 12), (27, 32, 4.5, 11.5)]
# standing profile: (y1, y2, x1, x2) of the door and body, foot first
STAND = [(2, 9, 4, 12), (9, 14, 3, 13), (14, 19, 2, 14), (19, 26, 1, 15), (26, 29, 3, 13)]


def hexw(z):
    for z1, z2, x1, x2 in SEG:
        if z1 <= z < z2:
            return x1, x2
    return None


def inside_lying(x, z):
    w = hexw(z)
    return bool(w) and w[0] <= x + .5 < w[1]


def inside_stand(x, y):
    for y1, y2, x1, x2 in STAND:
        if y1 <= y < y2:
            return x1 <= x + .5 < x2
    return False


def ix(R, i):
    return R[max(0, min(5, int(i)))]


# ------------------------------------------------------------------ material surfaces
def surface(s, x, y, vertical=False, seed=1):
    """One pixel of the style's main material. x and y are texture pixels."""
    W = P[s]['wood']
    n = vnoise(x * (.35 if not vertical else 1.7), y * (1.9 if not vertical else .3), seed, 1.0)
    h = hsh(x, y, seed + 5)
    if s == 'pine':
        v = 2.6 + n * 1.5 + (.5 if h > .93 else 0) - (.6 if h < .05 else 0)
        return ix(W, v)
    if s == 'vesper':
        v = 1.9 + n * .7
        d = (x + y) % 16
        if d in (7, 8):
            v += 1.6 if d == 7 else 1.0
        if h > .96:
            v += 1
        return ix(W, v)
    if s == 'strigoi':
        bx = (x + (4 if (y // 4) % 2 else 0)) % 8
        by = y % 4
        if by == 3 or bx == 7:
            return ix(W, 1)
        v = 3 + (n - .5) * 2.4 + (.9 if (by == 0 or bx == 0) else 0) - (.8 if (by == 2 and bx > 4) else 0)
        c = ix(W, v)
        m = vnoise(x * .8 + 3, y * .8 + 9, seed + 2, 1.0)
        if m > .66 - (y / 16.0) * .1:
            M = RAMPS['moss']
            c = ix(M, 1.6 + (m - .66) * 9 + (1 if h > .85 else 0))
        return c
    if s == 'lilin':
        v = 2.4 + n * .9 + (x + y) / 40.0
        d = (x * 2 + y) % 21
        if d == 3:
            v += 1.4
        elif d == 4:
            v += .7
        if h > .965:
            v += 1.2
        return ix(W, v)
    # draugr: slats of bone
    sx = x % 4
    v = 3.2 + (n - .5) * 1.8
    if sx == 0:
        v += 1.2
    elif sx == 3:
        v -= 1.5
    if hsh(x // 4, 1, seed) > .55 and y % 5 == 2 and sx in (1, 2):
        v -= 1.2
    if h > .94:
        v -= 1
    return ix(W, v)


def fill(s, vertical=False, seed=1):
    return lambda x, y: surface(s, x, y, vertical, seed)


# ------------------------------------------------------------------ bands and small marks
def rivet(im, x, y, R, lit=True):
    if 0 <= x < 16 and 0 <= y < 16:
        im[(x, y)] = R[4] if lit else R[1]
        if lit and 0 <= x + 1 < 16 and 0 <= y + 1 < 16:
            im[(x + 1, y + 1)] = R[1]


def new(fn=None):
    """A pixel map: dictionary of (x, y) -> colour over a base function."""
    return {}


def finish(base, over):
    def f(x, y):
        return over.get((x, y)) or base(x, y)
    return tile(f)


def cross(over, cx, y1, y2, ay, R, arm=3, width=2):
    """A latin cross: stem x cx..cx+width-1 from y1 to y2, arms at row ay reaching arm pixels each side."""
    for y in range(y1, y2 + 1):
        for k in range(width):
            over[(cx + k, y)] = R[4] if k == 0 else R[2] if k == width - 1 else R[3]
        over[(cx - 1, y)] = R[1]
        over[(cx + width, y)] = R[1]
    for x in range(cx - arm, cx + width + arm):
        for k in range(width):
            c = R[5] if (k == 0 and x < cx + 1) else R[4] if k == 0 else R[2]
            over[(x, ay + k)] = c
        over[(x, ay - 1)] = R[1]
        over[(x, ay + width)] = R[1]
    over[(cx - arm - 1, ay)] = R[1]
    over[(cx - arm - 1, ay + 1)] = R[1]
    over[(cx + width + arm, ay)] = R[1]
    over[(cx + width + arm, ay + 1)] = R[1]


def groove_cross(over, cx, y1, y2, ay, W, arm=3, width=2):
    """A cross cut into the wood: dark channel with a light lower edge."""
    for y in range(y1, y2 + 1):
        for k in range(width):
            over[(cx + k, y)] = W[1]
        over[(cx + width, y)] = W[4]
    for x in range(cx - arm, cx + width + arm):
        for k in range(width):
            over[(x, ay + k)] = W[1]
        over[(x, ay + width)] = W[4]
    over[(cx + width + arm, ay)] = W[4]


def border(over, test, R, ring=1, outer=None, inner=None):
    """Draw a trim ring along the edge of the region where test(x, y) holds. Pixels within `ring` of the outside."""
    for y in range(16):
        for x in range(16):
            if not test(x, y):
                continue
            d = 9
            for r in range(1, 5):
                if not (test(x - r, y) and test(x + r, y) and test(x, y - r) and test(x, y + r)):
                    d = r
                    break
            if d == 1:
                over[(x, y)] = outer or R[1]
            elif d <= 1 + ring:
                over[(x, y)] = R[4] if (x + y) % 5 else R[3]
            elif d == 2 + ring:
                over[(x, y)] = inner or R[2]


# ------------------------------------------------------------------ the nine textures
def side(s):
    p = P[s]
    W, T = p['wood'], p['trim']
    over = {}
    # rows 0..2 are never seen (above the wall); rows 14 and 15 are the plinth shadow
    for x in range(16):
        over[(x, 14)] = ix(W, 1)
        over[(x, 15)] = ix(W, 0)
    for x in range(16):
        over[(x, 13)] = ix(W, 1)
    if s == 'pine':
        for j in (6, 10):
            for x in range(16):
                over[(x, j)] = W[1]
                over[(x, j + 1)] = W[4] if (x * 3) % 7 else W[3]
        for j, sx in ((3, 5), (7, 11), (11, 3)):
            for y in range(j, j + 3 if j < 11 else 13):
                over[(sx, y)] = W[1]
        for x, y in ((1, 4), (14, 4), (1, 8), (14, 8), (1, 12), (14, 12)):
            over[(x, y)] = IRON[3]
            over[(x, y + 1)] = IRON[1]
    elif s == 'vesper':
        # inset gilt panel line and two rose gold handles
        for x in range(1, 15):
            over[(x, 4)] = T[3] if x % 2 else T[2]
            over[(x, 12)] = T[1]
        for y in range(5, 12):
            over[(1, y)] = T[3]
            over[(14, y)] = T[1]
        for hx in (3, 10):
            for k in range(3):
                over[(hx + k, 8)] = T[4] if k < 2 else T[3]
                over[(hx + k, 9)] = T[2] if k else T[3]
            over[(hx, 7)] = T[2]
            over[(hx + 2, 7)] = T[2]
            over[(hx + 1, 10)] = T[1]
    elif s == 'strigoi':
        # bronze ring handle and a trailing ivy sprig from the rim
        for dx, dy, c in ((0, 0, 4), (1, 0, 4), (2, 0, 3), (-1, 1, 3), (3, 1, 2), (-1, 2, 3), (3, 2, 1), (0, 3, 2), (1, 3, 2), (2, 3, 1)):
            over[(6 + dx, 6 + dy)] = T[c]
        over[(7, 5)] = T[5]
        over[(8, 5)] = T[3]
        IV = RAMPS['moss']
        for dx, dy in ((12, 3), (12, 4), (11, 5), (11, 6), (12, 7), (12, 8), (13, 9)):
            over[(dx, dy)] = IV[2]
        for dx, dy, c in ((10, 5, 4), (13, 5, 4), (10, 7, 3), (13, 7, 4), (11, 9, 4), (14, 10, 3), (13, 3, 4), (11, 3, 3)):
            over[(dx, dy)] = IV[c]
            over[(dx, dy + 1)] = IV[c - 1 if c > 1 else 1]
    elif s == 'lilin':
        for x in range(0, 16):
            over[(x, 4)] = T[3] if x % 4 else T[5]
        for x in range(16):
            over[(x, 12)] = T[1]
        runes = ['#.#.', '###.', '.##.', '#.##', '.#..', '###.']
        for k, r in enumerate(runes[:4]):
            pass
        glyphs = [
            ['.#.', '###', '.#.', '.#.', '#.#'],
            ['#.#', '###', '#.#', '.#.', '.#.'],
            ['###', '..#', '.#.', '#..', '###'],
            ['.#.', '#.#', '###', '#.#', '.#.']]
        for gi, g in enumerate(glyphs):
            ox = 1 + gi * 4
            for j, row in enumerate(g):
                for i, ch in enumerate(row):
                    if ch == '#':
                        over[(ox + i, 6 + j)] = T[4] if j < 2 else T[3]
    else:  # draugr: iron bands and a chain between them
        for yb in (4, 11):
            for x in range(16):
                over[(x, yb)] = T[4] if x % 2 else T[3]
                over[(x, yb + 1)] = T[2]
                over[(x, yb + 2)] = T[1]
            for x in (2, 7, 12):
                over[(x, yb)] = T[5]
                over[(x, yb + 1)] = T[1]
        for x in range(16):
            y = 8 + (1 if (x // 2) % 2 else 0)
            over[(x, y)] = T[4] if x % 2 == 0 else T[2]
            over[(x, y + 1)] = T[1] if x % 2 == 0 else T[3]
    return finish(fill(s, False, 3), over)


def plank(s):
    p = P[s]
    W, T = p['wood'], p['trim']
    over = {}
    if s == 'pine':
        for x in (4, 9, 14):
            for y in range(16):
                over[(x, y)] = W[1]
                over[(x + 1 if x < 15 else 0, y)] = W[4] if y % 3 else W[3]
        for y in (3, 12):
            for x in (2, 7, 12):
                over[(x, y)] = IRON[3]
                over[(x, y + 1)] = IRON[1]
    elif s == 'vesper':
        for y in range(16):
            over[(0, y)] = W[4]
            over[(15, y)] = W[0]
        over[(7, 3)] = T[3]
        over[(8, 3)] = T[2]
    elif s == 'strigoi':
        pass
    elif s == 'lilin':
        for y in range(16):
            over[(0, y)] = W[4]
            over[(15, y)] = W[1]
        for y in range(2, 14, 3):
            over[(7, y)] = T[4]
            over[(8, y)] = T[2]
    else:
        for y in (3, 4, 11, 12):
            for x in range(16):
                over[(x, y)] = T[4 if y in (3, 11) and x % 2 else 3] if y in (3, 11) else T[1]
        for x in (3, 11):
            over[(x, 3)] = T[5]
    return finish(fill(s, True, 5), over)


def trim(s):
    p = P[s]
    T = p['trim']
    over = {}
    for x in range(16):
        over[(x, 0)] = T[5] if x % 3 else T[4]
        over[(x, 1)] = T[4]
        over[(x, 14)] = T[1]
        over[(x, 15)] = T[0]
    if s == 'vesper':
        for x in range(1, 16, 4):          # a row of gilt pearls
            over[(x, 7)] = T[5]
            over[(x + 1, 7)] = T[4]
            over[(x, 8)] = T[3]
            over[(x + 1, 8)] = T[1]
    elif s == 'strigoi':
        for x in range(16):
            if hsh(x, 4, 9) > .55:         # verdigris bloom
                over[(x, 3)] = RAMPS['moss'][3]
                if hsh(x, 5, 9) > .5:
                    over[(x, 4)] = RAMPS['moss'][2]
    elif s == 'lilin':
        for x in range(0, 16, 4):          # a row of small silver lozenges
            for dx, dy in ((1, 0), (0, 1), (2, 1), (1, 2)):
                over[(x + dx, 6 + dy)] = T[4]
            over[(x + 1, 7)] = T[1]
    elif s == 'draugr':
        for x in range(1, 16, 5):
            over[(x, 7)] = T[5]
            over[(x + 1, 8)] = T[0]
            over[(x + 1, 7)] = T[3]
            over[(x, 8)] = T[2]
    else:
        for x in (3, 12):
            over[(x, 7)] = T[4]
            over[(x + 1, 8)] = T[1]
    return finish(lambda x, y: ix(T, 2.4 + vnoise(x * 1.3, y * .6, 11, 1.0) * 1.3 + (.6 if y in (2, 3) else 0)), over)


def lining(s):
    L = P[s]['lin']
    A = P[s]['acc']
    over = {}
    if s == 'pine':       # coarse burlap
        def base(x, y):
            v = 3 + (1 if (x + y) % 2 == 0 else -1) * .8 + (1 if (x // 2 + y // 2) % 2 else 0) * .5
            if hsh(x, y, 4) > .88:
                v -= 1
            return ix(L, v)
        return tile(base)

    def base(x, y):
        # tufted padding: puffs that brighten toward their top left, creases on the diagonals
        dx = (x + 2) % 8
        dy = (y + 2) % 8
        u = abs(dx - 4) + abs(dy - 4)
        v = 3.4 - u * .28 + (.5 if (dx < 4 and dy < 4) else 0)
        d1 = (x - y) % 8
        d2 = (x + y) % 8
        if d1 == 0 or d2 == 0:
            v = 1.4
        if s == 'draugr':
            v += (hsh(x, y, 8) - .5) * 1.4 - (.4 if y % 3 == 0 else 0)
        elif s == 'strigoi':
            v += (hsh(x, y, 6) - .5) * .8
        return ix(L, v)
    for cx in (2, 10):
        for cy in (2, 10):
            if s == 'draugr':
                continue
            over[(cx, cy)] = A[4] if s != 'lilin' else A[5]
            over[(cx + 1, cy + 1)] = A[1]
            over[(cx + 4, cy + 4)] = A[4] if s != 'lilin' else A[5]
            over[(cx + 5, cy + 5)] = A[1]
    if s == 'draugr':       # fur-lined: ragged pale tufts
        for y in range(16):
            for x in range(16):
                if hsh(x, y, 12) > .94:
                    over[(x, y)] = '#e6dcc0'
    return finish(base, over)


def pillow(s):
    L = P[s]['lin']
    A = P[s]['acc']
    over = {}

    def base(x, y):
        e = min(x, y, 15 - x, 15 - y)
        v = 3.6 + (.7 if (x < 8 and y < 8) else 0) - (.8 if e == 0 else -.3 if e > 2 else 0)
        v += (hsh(x, y, 3) - .5) * .5
        if s == 'pine':
            v += .4
        return ix(L if s != 'pine' else P['pine']['lin'], v + 0.6)
    for x in range(2, 14):
        over[(x, 2)] = A[3]
        over[(x, 13)] = A[1] if s != 'draugr' else '#c9bfa4'
    over[(8, 8)] = A[5]
    over[(8, 9)] = A[1]
    return finish(base, over)


def lid_panel(s, ox_z, vertical=False):
    """The surface of the lid with its border; ox_z is 0 for the head block and 16 for the foot block."""
    p = P[s]
    W, T = p['wood'], p['trim']
    over = {}

    def test(x, y):
        return inside_lying(x, y + ox_z)
    for y in range(16):
        for x in range(16):
            if not test(x, y):
                continue
            d = 9
            for r in range(1, 4):
                if not (test(x - r, y) and test(x + r, y) and test(x, y - r) and test(x, y + r)):
                    d = r
                    break
            if d == 1:
                over[(x, y)] = T[1]
            elif d == 2:
                over[(x, y)] = T[4] if (x + y) % 4 else T[5]
            elif d == 3:
                over[(x, y)] = W[1] if s != 'draugr' else '#7a7260'
    return W, T, over


def lidh(s):
    W, T, over = lid_panel(s, 0)
    A = P[s]['acc']
    if s == 'pine':
        groove_cross(over, 7, 3, 13, 6, W)
    elif s == 'vesper':
        cross(over, 7, 3, 13, 6, T)
        for dx, dy in ((-3, 5), (3, 5)):         # small gilt roses either side of the arms
            over[(8 + dx, 7 + dy - 4)] = T[4]
        over[(7, 14)] = A[4]
        over[(8, 14)] = A[2]
    elif s == 'strigoi':
        cross(over, 7, 3, 13, 6, T)
        M = RAMPS['moss']
        for dx, dy, c in ((5, 5, 3), (4, 6, 4), (10, 8, 3), (11, 7, 4), (6, 11, 4), (9, 12, 3), (10, 12, 4), (5, 9, 3)):
            over[(dx, dy)] = M[c]
            over[(dx + 1, dy)] = M[c - 1]
    elif s == 'lilin':
        cross(over, 7, 3, 13, 6, T)
        for dx, dy in ((5, 9), (4, 10), (4, 11), (5, 12), (6, 12)):    # crescent beside the stem
            over[(dx, dy)] = T[5] if dy < 12 else T[3]
        for dx, dy in ((10, 9), (11, 10), (11, 11), (10, 12), (9, 12)):
            over[(dx, dy)] = T[3] if dy > 10 else T[5]
    else:
        cross(over, 7, 3, 13, 6, T)
        for k in range(14):                       # chain binding wound around the lid
            x = 2 + k
            over[(x, 3 + (k * 7) % 11 // 2 + 7)] = T[3]
        for y in range(3, 14, 2):
            over[(6, y)] = T[5]
            over[(9, y)] = T[1]
    return finish(fill(s, False, 7), over)


def lidf(s):
    W, T, over = lid_panel(s, 16)
    A = P[s]['acc']
    sig = {
        'pine': ['..#..', '.###.', '..#..'],
        'vesper': ['#.#.#', '#####', '.###.', '..#..'],
        'strigoi': ['..#..', '.###.', '#####', '..#..'],
        'lilin': ['.###.', '#....', '#....', '.###.'],
        'draugr': ['#...#', '##.##', '#####', '.###.'],
    }[s]
    for j, row in enumerate(sig):
        for i, ch in enumerate(row):
            if ch == '#':
                over[(6 + i, 5 + j)] = (T if s != 'pine' else T)[4 if j == 0 else 3]
        over[(6 + len(row) - 1, 5 + j)] = over.get((6 + len(row) - 1, 5 + j))
    for y in (2, 13):
        over[(8, y)] = T[5]
        over[(8, y + 1)] = T[1]
    return finish(fill(s, False, 9), {k: v for k, v in over.items() if v})


def door(s, upper):
    """Front of the standing coffin; one texture per block. xw, yw are model coordinates."""
    p = P[s]
    W, T, A = p['wood'], p['trim'], p['acc']
    y0 = 16 if upper else 0
    over = {}

    def test(u, v):
        return inside_stand(15 - u, 15 - v + y0)
    for v in range(16):
        for u in range(16):
            if not test(u, v):
                continue
            d = 9
            for r in range(1, 4):
                if not (test(u - r, v) and test(u + r, v) and test(u, v - r) and test(u, v + r)):
                    d = r
                    break
            if d == 1:
                over[(u, v)] = T[1]
            elif d == 2:
                over[(u, v)] = T[4] if (u + v) % 4 else T[5]
            elif d == 3:
                over[(u, v)] = W[1] if s != 'draugr' else '#7a7260'
    if upper:
        # cross on the chest, y 19..26 => rows 12..5 of the upper block
        cx = 7
        if s == 'pine':
            groove_cross(over, cx, 3, 13, 6, W, arm=3)
        else:
            cross(over, cx, 3, 13, 6, T, arm=3)
            if s == 'vesper':
                over[(cx, 2)] = A[4]
                over[(cx + 1, 2)] = A[2]
            if s == 'strigoi':
                M = RAMPS['moss']
                for dx, dy, c in ((4, 8, 3), (5, 9, 4), (10, 9, 4), (11, 10, 3), (10, 5, 4), (5, 5, 3)):
                    over[(dx, dy)] = M[c]
            if s == 'lilin':
                for dx, dy in ((4, 10), (5, 11), (5, 12), (4, 13)):
                    over[(dx, dy)] = T[5]
                for dx, dy in ((11, 10), (10, 11), (10, 12), (11, 13)):
                    over[(dx, dy)] = T[3]
            if s == 'draugr':
                for k in range(12):
                    over[(2 + k, 4 + (k * 5) % 9)] = T[3]
    else:
        # name plate low on the door and two hinge straps
        for x in range(5, 11):
            over[(x, 5)] = T[4] if x < 10 else T[3]
            over[(x, 6)] = T[3] if x < 10 else T[2]
            over[(x, 7)] = T[1]
        for x in (6, 8, 9):
            over[(x, 5)] = W[1]
        if s == 'vesper':
            over[(7, 6)] = A[5]
            over[(8, 6)] = A[3]
        for y in (10, 14):
            for k in range(3):
                over[(14 - k, y)] = T[3 + (k == 0)]
                over[(14 - k, y + 1)] = T[1]
    base = fill(s, True, 13)
    return finish(base, over)


KINDS = dict(side=side, plank=plank, trim=trim, lining=lining, pillow=pillow, lidh=lidh, lidf=lidf,
             door_lo=lambda s: door(s, False), door_hi=lambda s: door(s, True))


def write_all():
    n = 0
    for s in STYLES:
        for k, fn in KINDS.items():
            fn(s).save(BLOCK / f'coffin_{s}_{k}.png')
            n += 1
    return n


if __name__ == '__main__':
    from PIL import Image
    write_all()
    sheet = Image.new('RGBA', (9 * 132, 5 * 132), (60, 60, 70, 255))
    for r, s in enumerate(STYLES):
        for c, k in enumerate(KINDS):
            im = Image.open(BLOCK / f'coffin_{s}_{k}.png').resize((128, 128), Image.NEAREST)
            sheet.paste(im, (c * 132 + 2, r * 132 + 2), im)
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else 'coffin_tex_sheet.png')
