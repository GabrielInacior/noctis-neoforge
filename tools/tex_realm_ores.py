"""Ores of the two realms (20/12/2026, docs/ORES.md): drawn faces for the Gehena and Limiar ore families.

    python tools/tex_realm_ores.py                 write textures/block/<ore>.png (+ _glow, _s, _glow_s for the lit ones, + _on for redstone)
    python tools/tex_realm_ores.py --sheet OUT.png [VANILLA_DIR]   comparison sheet: per ore the vanilla twin and ours at 8x, both on a 3x3 wall

Why a new generator and not another form in tex_ore.py: tex_ore.py gives each mineral a SHAPE but lays it out with a seeded random
placement, so two realms' coal or gold are the same stamp on another rock.  Here each ore has its own SCRIPT (a function below) that
grows ragged clusters with a seeded generator (`Canvas.scatter`), separated by at least one host pixel, wrapped around the tile edges
so a cluster that leaves on the right comes back on the left (no two faces of a wall show a clean copy of one motif on a grid), and then
dresses them in that mineral's own way: embers in the crevices between coal lumps, crimson drips under copper nodules, plates joined by a
blood seam, a gold wire with nuggets, round clots, night tiles with star pins, cut shards, faceted gems; in the Limiar rime caps on
coal, scale flakes with an orange core, iron lumps with ghost wisps, arrowhead nuggets with ice spikes, a moon crescent with a pale rim,
tiles and rhombs hung on a silver root, prisms in glass cracks, frost ledges with frozen drips, moon slivers and a sun star.

Shading of body cells (light from the top left, vanilla's rule): no neighbour above or to the left -> light, none below or to the right
-> dark, else mid; a one-pixel piece is light; a seeded share of the cells takes another tone (the speckle vanilla ores have).  A pixel
under a piece takes a shadow (host x 0.72).  Palette keys listed in `glow` also go to the full-bright overlay (`<ore>_glow.png`, drawn by
the model's second element, like veinrock); everything else is lit by the world.  The redstone ores also get `<ore>_on.png` and
`<ore>_on_glow.png` for `lit=true`: the same clots one step brighter, a red halo on the rock around them and EVERY ore pixel on the
glow layer (vanilla's lit redstone ore is brighter and emissive the same way).

Host rock: the live `abyssal_slate.png` / `gloamstone.png`, rolled by a different offset per ore so no two ores show the same crack, then
sown with seeded light and dark specks and short strata dashes (vanilla's host stone is busy too), and dressed with `stain` (crimson seep
and dark crack in Gehena; rime, moss and dark crack in the Limiar).  Run after every generator that writes those two hosts (generate.py
runs it last among the textures).
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'
HOSTS = {'gehena': 'abyssal_slate', 'limiar': 'gloamstone'}
GAIN = {'gehena': 1.3, 'limiar': 1.0}
STAIN = {'gehena': {'r': ('#8a1830', .5), 'k': ('#0a0810', .55)}, 'limiar': {'f': ('#e6f0fc', .36), 'g': ('#5a8c78', .38), 'k': ('#161a2c', .5)}}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (-1, -1), (1, -1), (-1, 1))


def hx(c):
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def W(c):
    return (c[0] % 16, c[1] % 16)


# ---------------------------------------------------------------------------- shapes (cells, unwrapped)
def blob(R, x, y, n, wide=1.0, tall=1.0, compact=1.5):
    """A ragged cluster of n cells grown from (x, y): each step adds a cell next to the cluster, chosen at random with a weight that grows with how many
    cells it already touches (`compact`: higher is rounder) and favours growing along x (wide) or y (tall)."""
    cells = {(x, y)}
    guard = 0
    while len(cells) < n and guard < 800:
        guard += 1
        cand = {}
        for (cx, cy) in sorted(cells):
            for dx, dy in N4:
                c = (cx + dx, cy + dy)
                if c not in cells:
                    cand[c] = cand.get(c, 0) + (wide if dx else tall)
        keys = sorted(cand)
        cells.add(R.choices(keys, [cand[k] ** compact for k in keys])[0])
    return cells


def rect(x, y, w, h, shear=0):
    return {(x + i + shear * j, y + j) for j in range(h) for i in range(w)}


def crescent(cx, cy, r_out, ox, oy, r_in):
    """The cells of a moon sliver: inside the outer circle, outside the circle shifted by (ox, oy)."""
    return {(x, y) for y in range(-4, 20) for x in range(-4, 20)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r_out ** 2 and (x - cx - ox) ** 2 + (y - cy - oy) ** 2 > r_in ** 2}


def ascii_cells(rows_, x0, y0):
    return {(x0 + i, y0 + j): ch for j, row in enumerate(rows_) for i, ch in enumerate(row) if ch != '.'}


def poly(R, x0, y0, x1, y1, wobble=1, step=3):
    """A wandering line from (x0, y0) to (x1, y1): knots every `step` cells pushed sideways by up to `wobble`, 4-connected walk between them."""
    n = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) / step))
    pts = [(x0, y0)]
    for i in range(1, n):
        t = i / n
        pts.append((round(x0 + (x1 - x0) * t + R.uniform(-wobble, wobble)), round(y0 + (y1 - y0) * t + R.uniform(-wobble, wobble))))
    pts.append((x1, y1))
    out = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        m = max(abs(bx - ax), abs(by - ay), 1)
        for t in range(m + 1):
            c = (round(ax + (bx - ax) * t / m), round(ay + (by - ay) * t / m))
            if not out or out[-1] != c:
                out.append(c)
    return out


# ---------------------------------------------------------------------------- the canvas a script draws on
class Canvas:
    def __init__(self, R):
        self.R = R
        self.px = {}        # wrapped (x, y) -> palette key
        self.stain = {}     # wrapped (x, y) -> stain key (host dressing)
        self.groups = []

    # -- painting
    def body(self, cells, style='lump', noise=.12):
        cells = {W(c) for c in cells}
        for (x, y) in cells:
            if len(cells) == 1:
                k = 'h'
            elif style == 'flat':
                k = 'm'
            else:
                up, lf, dn, rt = ((x, (y - 1) % 16) in cells, ((x - 1) % 16, y) in cells, (x, (y + 1) % 16) in cells, ((x + 1) % 16, y) in cells)
                lit, dark = not up or not lf, not dn or not rt
                k = 'm' if lit == dark else 'h' if lit else 'd'
                if self.R.random() < noise:
                    k = self.R.choice('hmmd')
            self.px[(x, y)] = k
        self.groups.append(cells)
        return cells

    def put(self, cells, key, over=False):
        items = cells.items() if isinstance(cells, dict) else ((c, key) for c in cells)
        for c, k in items:
            c = W(c)
            if over or c not in self.px:
                self.px[c] = k

    def raw(self, rows_, x0, y0):
        cells = ascii_cells(rows_, x0, y0)
        for c, k in cells.items():
            self.px[W(c)] = k
        self.groups.append({W(c) for c in cells})
        return self.groups[-1]

    # -- placement
    def free(self, cells, gap, ignore=None):
        """True when no pixel within `gap` (square distance) of the cells is already ore; pixels of palette key `ignore` do not count, but the cells may not sit on them."""
        occ = self.px
        for (x, y) in cells:
            if W((x, y)) in occ:
                return False
            for dy in range(-gap, gap + 1):
                for dx in range(-gap, gap + 1):
                    k = occ.get(W((x + dx, y + dy)))
                    if k is not None and k != ignore:
                        return False
        return True

    def scatter(self, makers, wide=1.0, tall=1.0, style='lump', gap=1, noise=.12, touch=None, tries=90, compact=1.5):
        """Place each maker (a cell count, or f(R, x, y) -> cells) at a random spot of the tile with `gap` free pixels around it; `touch` = a palette key
        the piece must stand against (8-neighbour).  Returns the cell sets that were placed."""
        placed = []
        for m in makers:
            for _ in range(tries):
                x, y = self.R.randrange(16), self.R.randrange(16)
                cells = {W(c) for c in (blob(self.R, x, y, m, wide, tall, compact) if isinstance(m, int) else m(self.R, x, y))}
                if not self.free(cells, gap, touch):
                    continue
                if touch and not any(self.px.get(W((cx + dx, cy + dy))) == touch for (cx, cy) in cells for dx, dy in N8):
                    continue
                placed.append(self.body(cells, style, noise))
                break
        return placed

    # -- queries
    def host_next_to(self, cells, offsets=N4):
        out = []
        for (x, y) in sorted(cells):
            for dx, dy in offsets:
                c = W((x + dx, y + dy))
                if c not in self.px and c not in out:
                    out.append(c)
        return out

    def gaps(self, min_n=2):
        """Host pixels with at least `min_n` ore pixels in their four neighbours: the crevices between pieces."""
        return [(x, y) for y in range(16) for x in range(16) if (x, y) not in self.px and sum(W((x + dx, y + dy)) in self.px for dx, dy in N4) >= min_n]

    def bottom_edge(self, cells):
        return sorted((x, y) for (x, y) in cells if W((x, y + 1)) not in cells)

    def top_edge(self, cells):
        return sorted((x, y) for (x, y) in cells if W((x, y - 1)) not in cells)

    def seep(self, key, n):
        """n host pixels next to ore (the host dressing: seep, rime, moss, crack)."""
        spots = [c for c in self.host_next_to(set(self.px), N8) if c not in self.stain]
        self.R.shuffle(spots)
        for c in spots[:n]:
            self.stain[c] = key

    def line(self, pts, key, over=False):
        self.put({W(p): key for p in pts}, key, over)


# ---------------------------------------------------------------------------- the faces
SPEC = {}


def spec(name, realm, seed, pal, glow, roll=(0, 0), speck=22, dashes=3, flip=False, shadow=True, lit=None):
    def deco(fn):
        SPEC[name] = dict(realm=realm, seed=seed, pal=pal, glow=set(glow), roll=roll, speck=speck, dashes=dashes, flip=flip, shadow=shadow, fn=fn, lit=lit)
        return fn
    return deco


def drip(C, x, y, keys, length):
    """A run hanging below (x, y) on free pixels, keys in order (the last repeats)."""
    for i in range(length):
        c = W((x, y + 1 + i))
        if c in C.px:
            break
        C.px[c] = keys[min(i, len(keys) - 1)]


def plate(R, x, y):
    w, h, s = R.choice((4, 5, 5, 6, 7)), R.choice((2, 3, 3)), R.choice((0, 0, 1, -1))
    cells = rect(x, y, w, h, s)
    if R.random() < .6:
        cells.discard(R.choice(((x, y), (x + w - 1 + s * (h - 1), y + h - 1))))
    return cells


def tile(R, x, y):
    w, h = R.choice((1, 2, 2, 3, 3, 4)), R.choice((1, 1, 2, 2))
    return rect(x, y, w, h, R.choice((0, 0, 1)))


# ============================== GEHENA ==============================
# coal: lumps of charcoal, ember in every crevice between them
@spec('abyssal_coal_ore', 'gehena', 7, dict(h='#cbc6e6', m='#7c7898', d='#33303f', e='#ff6a22', E='#ffc255'), 'eE', roll=(3, 6))
def _(C):
    C.scatter([14, 11, 9, 7, 5, 4, 3, 2], wide=1.25, noise=.26, compact=2.2)
    for c in C.gaps(2):
        if C.R.random() < .7:
            C.px[c] = 'E' if C.R.random() < .25 else 'e'
    for c in C.R.sample(C.host_next_to(set(C.px), N8), 3):
        C.px.setdefault(c, 'e')
    C.seep('k', 5)


# copper: nodules; crimson runs hang from their undersides, never from the middle
@spec('abyssal_copper_ore', 'gehena', 21, dict(h='#ffb27a', m='#d3703a', d='#74301a', b='#9a1226', B='#e8344c'), '', roll=(9, 2))
def _(C):
    groups = C.scatter([12, 10, 8, 7, 5, 4, 2, 1], noise=.22, compact=2.0)
    for g in C.R.sample(groups[:5], 4):
        x, y = C.R.choice(C.bottom_edge(g))
        drip(C, x, y, 'bbB', C.R.choice((2, 3, 4)))
    C.seep('r', 3)
    C.seep('k', 1)


# iron: plates of different sizes joined by a blood seam
@spec('abyssal_iron_ore', 'gehena', 4, dict(h='#f6dcc6', m='#c8967a', d='#74483e', b='#8c1428', B='#d8304a'), '', roll=(12, 9))
def _(C):
    pl = C.scatter([plate, plate, plate, plate, 4, 2], noise=.2)
    for g in C.R.sample(pl[:3], 2):                  # a blood seam leaves two of the plates, short, never joining everything
        x, y = C.R.choice(C.bottom_edge(g))
        pts = poly(C.R, x, y + 1, x + C.R.choice((-2, -1, 1, 2)), y + C.R.choice((4, 5)), 1, 2)
        C.line(pts, 'b')
        C.px[W(pts[len(pts) // 2])] = 'B'
    C.seep('r', 2)
    C.seep('k', 2)


# gold: a wavering wire that crosses the face, two nuggets and motes
@spec('abyssal_gold_ore', 'gehena', 16, dict(h='#fff6b0', m='#f2c230', d='#8c5a10', G='#ffffff'), 'hG', roll=(5, 11))
def _(C):
    y0 = C.R.randrange(4, 12)
    C.line(poly(C.R, 0, y0, 16, y0, 2, 2), 'm')
    for c in sorted(C.px):
        r = C.R.random()
        C.px[c] = 'h' if r < .22 else 'd' if r < .38 else 'm'
    C.line(poly(C.R, 7, y0, 11, y0 + C.R.choice((-5, 5)), 1, 2), 'm')
    nug = C.scatter([9, 7, 5], noise=.1, gap=1, compact=2.2)
    for g in nug:
        C.px[C.R.choice(sorted(g))] = 'G'
    C.line(poly(C.R, 3, y0 + C.R.choice((-4, 4)), 15, y0 + C.R.choice((-7, 7)), 2, 2), 'd')
    C.scatter([2, 1, 1, 1, 1, 1], gap=1)
    C.seep('k', 3)
    C.seep('r', 2)


# redstone: round blood clots of every size
@spec('abyssal_redstone_ore', 'gehena', 6, dict(h='#ff9a88', m='#d4203a', d='#6a0c1e', g='#ffd2c0'), 'hg', roll=(6, 4), lit=True)
def _(C):
    cl = C.scatter([12, 9, 7, 6, 4, 3, 2, 1, 1], noise=.1, compact=2.6)
    for g in cl[:3]:
        C.px[min(g, key=lambda c: (c[1], c[0]))] = 'g'
    C.seep('r', 4)


# lapis: night tiles under a few star pins
@spec('abyssal_lapis_ore', 'gehena', 3, dict(h='#92a8ff', m='#3c58cc', d='#1a2674', w='#ffffff', s='#c8d2ff'), 'ws', roll=(2, 8))
def _(C):
    tl = C.scatter([tile] * 12 + [6, 5], noise=.1)
    for g in C.R.sample(tl, 4):
        x, y = max(g, key=lambda c: (c[0], -c[1]))
        for c, k in (((x + 1, y - 1), 'w'), ((x + 2, y - 2), 's')):
            if W(c) not in C.px and C.R.random() < .85:
                C.px[W(c)] = k
    C.seep('k', 3)
    C.seep('r', 1)


# diamond: cut shards, each its own angle, chips between them
SHARDS = (
    ('..h.', '.hhm', '.hmm', 'hhmd', 'hmmd', '.mdd', '..d.'),
    ('.hh.', 'hhmm', 'hmmd', '.mdd', '..d.'),
    ('h.', 'hh', 'hm', 'mm', 'md', '.d'),
    ('.h..', 'hhm.', 'hmmd', '.mdd', '..d.'),
    ('hh.', 'hmm', '.md', '.dd'))


def shard(R, x, y):
    rows_ = list(R.choice(SHARDS))
    if R.random() < .5:
        rows_ = [r[::-1].translate(str.maketrans('hd', 'dh')) for r in rows_]
    return ascii_cells(rows_, x, y)


@spec('abyssal_diamond_ore', 'gehena', 34, dict(h='#c4faf2', m='#4adccf', d='#12788a', w='#ffffff'), 'hw', roll=(10, 1))
def _(C):
    for _i in range(70):
        if len(C.groups) >= 5:
            break
        x, y = C.R.randrange(16), C.R.randrange(16)
        cells = shard(C.R, x, y)
        if C.free({W(c) for c in cells}, 1):
            for c, k in cells.items():
                C.px[W(c)] = k
            C.groups.append({W(c) for c in cells})
    C.scatter([2, 1, 1, 1, 1], style='lump')
    for g in C.groups[:3]:
        C.px[W(min(g, key=lambda c: (c[1], c[0])))] = 'w'
    C.seep('k', 3)
    C.seep('r', 3)


# emerald: cut octagons, one split by the tile edge, a crimson crack between them
OCT = ('..hhhh..', '.hhhhmm.', 'hhwhmmmd', 'hhhmmmmd', 'hmmmmmdd', 'hmmmmddd', '.mmdddd.', '..dddd..')
OCT2 = ('.hhhh.', 'hhhmmd', 'hhmmmd', 'hmmmdd', 'hmmddd', '.dddd.')
OCT3 = ('.hh.', 'hmmd', 'hmdd', '.dd.')


@spec('abyssal_emerald_ore', 'gehena', 12, dict(h='#c8ffcc', m='#1fb25a', d='#0a5c30', w='#ffffff', c='#b01632'), 'hw', roll=(7, 12))
def _(C):
    C.raw(OCT, 8, -3)
    C.raw(OCT2, 2, 6)
    C.raw(OCT3, 11, 10)
    C.raw(('hm', 'md'), 0, 2)
    C.raw(('h', ), 14, 14)
    C.line(poly(C.R, 10, 6, 7, 8, 0, 2) + poly(C.R, 7, 8, 5, 9, 0, 2), 'c')
    C.seep('k', 4)
    C.seep('r', 2)


# ============================== LIMIAR ==============================
# coal: lumps in a rime cap
@spec('gloam_coal_ore', 'limiar', 11, dict(h='#8c92ae', m='#2c3042', d='#12141f', w='#f2f8ff', f='#b4c8e2'), '', roll=(5, 3))
def _(C):
    groups = C.scatter([14, 11, 9, 7, 5, 4, 3, 2], wide=1.2, noise=.2, compact=2.0)
    for g in groups[:5]:
        for (x, y) in C.top_edge(g):
            if C.R.random() < .75:
                C.px[(x, y)] = 'w' if C.R.random() < .5 else 'f'
    C.seep('f', 3)
    C.seep('g', 2)


# copper: scale flakes, a bare orange core showing through
@spec('gloam_copper_ore', 'limiar', 26, dict(h='#86e8bc', m='#2fa48c', d='#126258', o='#e68a46', O='#ffc482'), '', roll=(11, 7))
def _(C):
    def flake(R, x, y):
        return rect(x, y, R.choice((3, 4, 4, 5)), R.choice((1, 2, 2)), R.choice((0, 1, -1)))
    fl = C.scatter([flake] * 11 + [2, 1, 1], noise=.2)
    for g in C.R.sample(fl[:6], 4):
        c = C.R.choice(sorted(g))
        C.px[c] = 'o'
        n = W((c[0] + 1, c[1]))
        if n in g:
            C.px[n] = 'O'
    C.seep('g', 3)
    C.seep('f', 1)


# spirit iron: ragged iron lumps with ghost wisps rising from them
@spec('spirit_iron_ore', 'limiar', 5, dict(h='#fff0e6', m='#d4aa98', d='#80605a', g='#c6f6ff', k='#4a3438'), 'g', roll=(2, 13))
def _(C):
    lumps = C.scatter([16, 12, 10, 7, 5, 3, 2, 2], wide=1.3, noise=.34, compact=2.0)
    for g in lumps[:6]:                            # dark ore flecks inside the big lumps, like vanilla iron
        for c in C.R.sample(sorted(g), min(2, len(g) // 4)):
            C.px[c] = 'k'
    for g in C.R.sample(lumps[:5], 3):
        x, y = C.R.choice(C.top_edge(g))
        px = x
        for i in range(C.R.choice((2, 3, 3))):
            if W((px, y - 1 - i)) in C.px:
                break
            C.px[W((px, y - 1 - i))] = 'g'
            if C.R.random() < .4:
                px += C.R.choice((-1, 1))
    C.seep('f', 4)
    C.seep('k', 1)


# frostgold: faceted nuggets, ice spikes standing at their feet
@spec('frostgold_ore', 'limiar', 18, dict(h='#fff2a8', m='#eab834', d='#8a5a14', i='#e2f8ff', I='#8ed2f0'), '', roll=(8, 6))
def _(C):
    ng = C.scatter([14, 11, 9, 7, 5, 4, 3, 2], wide=1.15, noise=.16, compact=2.0)
    for g in C.R.sample(ng[:4], 3):
        x, y = C.R.choice(C.bottom_edge(g))
        for i, k in enumerate('iI'[::C.R.choice((1, -1))] * 2):
            c = W((x + C.R.choice((-1, 1)), y + 1 - i))
            if c not in C.px and C.R.random() < .9:
                C.px[c] = k
    for g in ng[:3]:
        C.px[W(min(g, key=lambda c: (c[1], c[0])))] = 'i'
    C.seep('f', 3)
    C.seep('g', 1)


# moonlit redstone: crescents of red with a lit blue rim, strays of every size
@spec('moonlit_redstone_ore', 'limiar', 9, dict(h='#ff9c96', m='#d82a42', d='#6c1024', l='#a8d0ff', L='#e8f4ff'), 'lL', roll=(13, 4), lit=True)
def _(C):
    C.body(crescent(4.2, 5.2, 4.3, 2.3, -.5, 3.5), noise=.1)
    C.body(crescent(11.6, 11.8, 3.5, -.4, 1.9, 2.9), noise=.1)
    C.body(crescent(13.8, 2.4, 2.4, -1.3, 1.0, 1.9), noise=.1)
    for (cx, cy, r) in ((6.5, 4.7, 3.5), (11.2, 13.7, 2.9), (12.5, 3.4, 1.9)):     # moonlight in the bite of each crescent, one pixel deep and broken
        rim = [(x, y) for y in range(-3, 20) for x in range(-3, 20) if W((x, y)) not in C.px and ((x - cx) ** 2 + (y - cy) ** 2) ** .5 < r
               and any(W((x + dx, y + dy)) in C.px for dx, dy in N4)]
        for i, c in enumerate(rim):
            if C.R.random() < .55:
                C.px[W(c)] = 'L' if i % 4 == 0 else 'l'
    C.scatter([4, 3, 2, 1, 1], noise=.1)
    C.seep('f', 3)
    C.seep('k', 1)


def root_path(R, x0, y0, x1, y1):
    return poly(R, x0, y0, x1, y1, 1.4, 2)


# silverroot lapis: tiles clinging to a branching silver root that runs slantwise
@spec('silverroot_lapis_ore', 'limiar', 14, dict(h='#9ab8ff', m='#3e60cc', d='#1c2e7c', r='#e2ecf0', R='#a0b6c2'), 'r', roll=(4, 10))
def _(C):
    trunk = root_path(C.R, 3, -1, 12, 17)
    C.line(trunk, 'r')
    C.line(root_path(C.R, *trunk[2 * len(trunk) // 3], 0, trunk[2 * len(trunk) // 3][1] + 2), 'r')
    for i, c in enumerate([c for c, k in C.px.items() if k == 'r']):
        if i % 3 != 0:
            C.px[c] = 'R'
    C.scatter([7, 6, 6, 5, 5, 4, 4, 3], noise=.1, touch='r', gap=1, compact=2.0)
    C.scatter([4, 3], noise=.1)
    C.seep('f', 3)
    C.seep('g', 2)


# silverroot diamond: rhombs wrapped by a root with a curl
def rhomb(R, x, y):
    n = R.choice((1, 2, 2))
    out = set()
    for r in range(-n, n + 1):
        w = n - abs(r)
        out |= {(x + i, y + r + n) for i in range(-w, w + 1)}
    return out


@spec('silverroot_diamond_ore', 'limiar', 22, dict(h='#f2ffff', m='#56e6e6', d='#1a88a0', r='#d4dee6', R='#98acba', w='#ffffff'), 'hw', roll=(7, 3))
def _(C):
    arc = root_path(C.R, 0, 13, 16, 11) + root_path(C.R, 6, 12, 5, 6) + root_path(C.R, 5, 6, 9, 4)
    C.line(arc, 'r')
    for i, c in enumerate([c for c, k in C.px.items() if k == 'r']):
        if i % 3 != 0:
            C.px[c] = 'R'
    C.scatter([9, 7], touch='r', noise=.06, compact=2.4, gap=1)
    C.scatter([8, 6, 5, 4, 3, 2, 1, 1], noise=.06, compact=2.2, gap=1, tries=200)
    for g in C.groups[:3]:
        C.px[W(min(g, key=lambda c: (c[1], c[0])))] = 'w'
    C.seep('f', 2)
    C.seep('k', 2)


# cliff emerald: standing prisms of different heights in cracked glass
PRISM = ('..hh..', '.hhhm.', 'hhhmmd', 'hhmmmd', 'hhmmmd', 'hmmmdd', 'hmmmdd', '.mmddd', '..dd..')
PRISM2 = ('.hh.', 'hhmd', 'hmmd', 'hmmd', 'hmdd', 'hmdd', '.dd.')
PRISM3 = ('.h.', 'hmd', 'hmd', '.d.')


@spec('cliff_emerald_ore', 'limiar', 3, dict(h='#ccffd0', m='#2ec86a', d='#0e7a3e', q='#eaf6ff', Q='#a8c4de', w='#ffffff'), 'h', roll=(3, 9))
def _(C):
    C.raw(PRISM2, 10, 8)
    C.raw(PRISM3, 3, 3)
    C.raw(PRISM3, 6, 13)
    C.raw(PRISM3, 14, 1)
    C.scatter([5, 3, 2, 2], noise=.06, compact=2.0)
    C.px[(4, 3)] = 'w'
    for pts, k in ((poly(C.R, 10, 15, 6, 17, 1, 2), 'Q'), (poly(C.R, 15, 6, 12, 1, 1, 2), 'Q'), (poly(C.R, 13, 14, 16, 11, 1, 2), 'Q')):
        C.line(pts, k)
    C.seep('f', 2)
    C.seep('g', 1)


# gloam bloodstone: frost ledges with frozen blood hanging in drips
@spec('gloam_bloodstone_ore', 'limiar', 8, dict(h='#ffc2b2', m='#c42c46', d='#520e20', f='#eaf4ff', F='#b2c8e2'), '', roll=(6, 8), shadow=False)
def _(C):
    for y, x0, ln in ((1, 0, 6), (6, 7, 8), (11, 2, 5), (14, 10, 4)):
        x0 = (x0 + C.R.randrange(-1, 2)) % 16
        ledge = [(x0 + i, y) for i in range(ln)]
        C.put({c: 'f' for c in ledge}, 'f')
        C.px[W(ledge[0])] = 'F'
        C.px[W(ledge[-1])] = 'F'
        for (x, yy) in C.R.sample(ledge, max(2, ln // 2 - 1)):
            L = C.R.choice((2, 3, 4, 5)) if yy < 12 else 1
            for i in range(L):
                c = W((x, yy + 1 + i))
                if c in C.px:
                    break
                C.px[c] = 'h' if i == 0 else 'm' if i < L - 1 else 'd'
    C.seep('k', 2)
    C.seep('f', 2)


# moonsteel: moon slivers, each its own size and horns turned another way
@spec('gloam_moonsteel_ore', 'limiar', 1, dict(h='#effdff', m='#5ea8da', d='#1c3a68', w='#ffffff'), 'w', roll=(1, 5))
def _(C):
    for cells in (crescent(4.6, 4.4, 4.2, 0, 2.2, 3.5), crescent(12.4, 6.4, 3.4, -2.1, .3, 2.8), crescent(5.4, 12.6, 3.6, 2.1, -.3, 3.0),
                  crescent(12.8, 13.6, 2.4, 0, -1.5, 1.9)):
        g = C.body(cells, noise=.05)
        for c in g:
            if sum(W((c[0] + dx, c[1] + dy)) in g for dx, dy in N4) <= 1:
                C.px[c] = 'w'
    C.scatter([1, 1, 1], noise=0)
    C.seep('f', 2)
    C.seep('g', 1)


# sunstone: a bright star with long uneven rays, two small suns and strays
@spec('gloam_sunstone_ore', 'limiar', 13, dict(h='#fffbd0', m='#ffd460', d='#b86018', w='#ffffff', a='#ffeaa0'), 'hwa', roll=(12, 2))
def _(C):
    cx, cy = 5, 10
    arms = {(1, 0): 6, (-1, 0): 2, (0, -1): 6, (0, 1): 3}
    for (dx, dy), ln in arms.items():
        for i in range(1, ln + 1):
            C.px[W((cx + dx * i, cy + dy * i))] = 'a' if i == ln else 'm'
    for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
        C.px[W((cx + dx, cy + dy))] = 'm' if (dx, dy) != (1, 1) else 'h'
    for i in (2, 3):                                  # one slanting ray, the star is not a plus sign
        C.px[W((cx + i, cy - i))] = 'm' if i == 2 else 'a'
    C.px[(cx, cy)] = 'w'
    for (sx, sy, ln) in ((13, 4, 2), (1, 2, 1)):
        for dx, dy in N4:
            for i in range(1, ln + 1):
                if (dx, dy) == (0, 1) and ln == 2:
                    continue
                C.px[W((sx + dx * i, sy + dy * i))] = 'm' if i < ln else 'a'
        C.px[(sx, sy)] = 'w' if ln > 1 else 'h'
    for c in ((14, 13), (10, 14), (9, 7)):
        C.px[c] = 'a'
    C.px[(2, 14)] = 'h'
    C.seep('f', 2)
    C.seep('k', 2)


NAMES = list(SPEC)


# ---------------------------------------------------------------------------- the engine
def host_pixels(s):
    h = np.asarray(Image.open(BLOCK / (HOSTS[s['realm']] + '.png')).convert('RGB'), float)
    h = np.roll(h, s['roll'], axis=(1, 0))
    if s['flip']:
        h = h[:, ::-1]
    return np.clip(h * GAIN[s['realm']], 0, 255)


def sow(img, R, speck, dashes, taken):
    """Seeded light and dark specks and a few strata dashes on the host rock, on free pixels only."""
    for _ in range(speck):
        x, y = R.randrange(16), R.randrange(16)
        if (x, y) not in taken:
            img[y, x] *= R.choice((.8, .86, 1.16, 1.24))
    for _ in range(dashes):
        x, y, ln = R.randrange(16), R.randrange(16), R.choice((3, 4, 5))
        f = R.choice((.82, 1.14))
        for i in range(ln):
            if ((x + i) % 16, y) not in taken:
                img[y, (x + i) % 16] *= f


def draw(name):
    s = SPEC[name]
    C = Canvas(random.Random(s['seed'] * 7919 + 13))
    s['fn'](C)
    return C


UP = {'d': 'm', 'm': 'h', 'h': 'g', 'g': 'g', 'l': 'L', 'L': 'L'}


def render(name, lit=False):
    s = SPEC[name]
    C = draw(name)
    pal = {k: hx(v) for k, v in s['pal'].items()}
    img = host_pixels(s)
    sow(img, random.Random(s['seed'] * 104729 + 5), s['speck'], s['dashes'], set(C.px))
    for (x, y), k in C.stain.items():
        if (x, y) in C.px:
            continue
        col, a = STAIN[s['realm']][k]
        img[y, x] = img[y, x] * (1 - a) + hx(col) * a
    if s['shadow']:
        for (x, y) in list(C.px):
            if W((x, y + 1)) not in C.px:
                img[(y + 1) % 16, x] *= .72
    if lit:
        halo = hx('#ff3a2a')  # tint of the rock around a lit ore
        for (x, y) in list(C.px):
            for dx, dy in N8:
                c = W((x + dx, y + dy))
                if c not in C.px:
                    img[c[1], c[0]] = img[c[1], c[0]] * .68 + halo * .32
    glow = np.zeros((16, 16, 4), np.uint8)
    for (x, y), k in C.px.items():
        kk = UP.get(k, k) if lit else k
        if kk not in pal:
            kk = k
        img[y, x] = pal[kk]
        if lit or k in s['glow']:
            glow[y, x] = (*[int(round(v)) for v in pal[kk]], 255)
    return np.clip(np.rint(img), 0, 255).astype(np.uint8), glow


def companions(glow):
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    gs = np.zeros((16, 16, 4), np.uint8)
    em = glow[..., 3] > 0
    s[..., 3] = np.where(em, 255, 0)
    gs[em] = (120, 10, 0, 255)
    return s, gs


def save_set(stem, rgb, glow):
    Image.fromarray(rgb).convert('RGB').save(BLOCK / f'{stem}.png')
    s, gs = companions(glow)
    Image.fromarray(s).save(BLOCK / f'{stem}_s.png')
    gp = BLOCK / f'{stem}_glow.png'
    if glow[..., 3].any():
        Image.fromarray(glow).save(gp)
        Image.fromarray(gs).save(BLOCK / f'{stem}_glow_s.png')
    else:
        for p in (gp, BLOCK / f'{stem}_glow_s.png'):
            if p.exists():
                p.unlink()


def write(names=None):
    n = 0
    for name in NAMES:
        if names and name not in names:
            continue
        rgb, glow = render(name)
        save_set(name, rgb, glow)
        if SPEC[name]['lit']:
            rgb, glow = render(name, lit=True)
            save_set(name + '_on', rgb, glow)
        n += 1
    return n


def has_glow(name):
    return bool(SPEC[name]['glow'])


VANILLA_OF = {'abyssal_coal_ore': 'deepslate_coal_ore', 'abyssal_copper_ore': 'deepslate_copper_ore', 'abyssal_iron_ore': 'deepslate_iron_ore',
              'abyssal_gold_ore': 'deepslate_gold_ore', 'abyssal_redstone_ore': 'deepslate_redstone_ore', 'abyssal_lapis_ore': 'deepslate_lapis_ore',
              'abyssal_diamond_ore': 'deepslate_diamond_ore', 'abyssal_emerald_ore': 'deepslate_emerald_ore',
              'gloam_coal_ore': 'coal_ore', 'gloam_copper_ore': 'copper_ore', 'spirit_iron_ore': 'iron_ore', 'frostgold_ore': 'gold_ore',
              'moonlit_redstone_ore': 'redstone_ore', 'silverroot_lapis_ore': 'lapis_ore', 'silverroot_diamond_ore': 'diamond_ore',
              'cliff_emerald_ore': 'emerald_ore', 'gloam_bloodstone_ore': 'bloodstone_ore', 'gloam_moonsteel_ore': 'moonsteel_ore',
              'gloam_sunstone_ore': 'sunstone_ore'}


def wall(img, n=3):
    w = Image.new('RGB', (16 * n, 16 * n))
    for a in range(n):
        for b in range(n):
            w.paste(img, (a * 16, b * 16))
    return w


def sheet(out, vanilla_dir, names=None, lit=False):
    """One row per ore, left to right: the vanilla twin at 8x, ours at 8x, a 3x3 wall of the vanilla twin at 4x, a 3x3 wall of ours at 4x, the glow layer at 4x
    with the 1:1 strips (vanilla over ours) under it.  The twin of a Noctis pact mineral is the Overworld ore of the same name (the mod's own texture)."""
    names = [n for n in NAMES if not names or n in names]
    Z, ZW = 8, 4
    cell = 16 * Z + 6
    wcell = 48 * ZW + 6
    row_h = 16 * Z + 22
    cols = 2
    rows_ = (len(names) + cols - 1) // cols
    colw = 2 * cell + 2 * wcell + 16 * ZW + 14
    im = Image.new('RGB', (cols * colw, rows_ * row_h), (24, 24, 28))
    d = ImageDraw.Draw(im)
    for i, name in enumerate(names):
        col, row = divmod(i, rows_)
        ox, oy = col * colw, row * row_h
        van = Path(vanilla_dir) / (VANILLA_OF.get(name, 'stone') + '.png')
        if not van.exists():
            van = BLOCK / (VANILLA_OF.get(name, 'stone') + '.png')
        v = Image.open(van).convert('RGB') if van.exists() else Image.new('RGB', (16, 16))
        rgb, glow = render(name, lit)
        ours = Image.fromarray(rgb)
        d.text((ox, oy + 2), f'{name} vs {VANILLA_OF.get(name, "stone")}' + ('  (lit)' if lit else ''), fill=(230, 230, 230))
        x = ox
        for t in (v, ours):
            im.paste(t.resize((16 * Z, 16 * Z), 0), (x, oy + 16))
            x += cell
        for t in (v, ours):
            im.paste(wall(t).resize((48 * ZW, 48 * ZW), 0), (x, oy + 16))
            x += wcell
        g = Image.new('RGB', (16, 16))
        g.paste(Image.fromarray(glow), (0, 0), Image.fromarray(glow))
        im.paste(g.resize((16 * ZW, 16 * ZW), 0), (x, oy + 16))
        for j, t in enumerate((v, ours)):
            strip = Image.new('RGB', (96, 16))
            for k in range(3):
                strip.paste(t, (k * 16, 0))
            im.paste(strip, (x, oy + 16 + 16 * ZW + 6 + 20 * j))
    im.save(out)
    return im.size


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--sheet' in args:
        i = args.index('--sheet')
        rest = [a for a in args[i + 1:] if not a.startswith('-')]
        out, vd = rest[0], (rest[1] if len(rest) > 1 else 'vanilla_blocks')
        print(sheet(out, vd, rest[2:], '--lit' in args))
    elif '--list' in args:
        print('\n'.join(NAMES))
    else:
        print('tex_realm_ores:', write([a for a in args if not a.startswith('-')]), 'faces written')
