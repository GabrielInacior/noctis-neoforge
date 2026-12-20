"""Round seventeen stone (20/12/2026): bricks and tiles on the fine level engine of `tex17_lib` (soft steps, small clusters, a real mortar).

Beside vanilla stone_bricks and polished_blackstone_bricks the round 12 to 16 bricks read as coarse plates: seven tones 13 to 25 luminance apart, big flat
bodies, one decal per tile.  Each face below is drawn again from a level grid (vanilla's brick craft: a lit top row and left column, a body of one tone with
two to three pixel grain, a shade row, a mortar one to three levels under it) with its own bond, its own grain and its own sparse accent:

    layout (bond)            standard 8 rows | 5/5/6 | thin Roman 4 rows | big blocks 10/6 | stack bond | long and short
    accent (one per tile)    cut runes, moss tufts, ember in the mortar, rime on the top rows, gilt flecks, old blood in a joint, verdigris, mica ...

    python tools/tex17_stone.py [--out DIR] [name ...]

Writes 30 brick, tile and marble faces (see SPEC).  Run AFTER tex12_bricks.py, tex15_*.py, tex16_stone.py and everything else that writes the same names.
Deterministic (CRC32 of the name seeds numpy).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex17_lib as T

VAN = [(8, 0, [16]), (8, 8, [16])]
STD = [(8, 0, [8, 8]), (8, 4, [8, 8])]
C566 = [(5, 0, [8, 8]), (5, 4, [8, 8]), (6, 2, [8, 8])]
C656 = [(6, 0, [10, 6]), (5, 5, [6, 10]), (5, 0, [11, 5])]
THIN = [(4, 0, [6, 10]), (4, 7, [10, 6]), (4, 2, [8, 8]), (4, 5, [9, 7])]
BIG = [(10, 0, [10, 6]), (6, 5, [6, 10])]
LONG = [(5, 0, [16]), (5, 0, [5, 6, 5]), (6, 3, [10, 6])]
STACK = [(8, 0, [8, 8]), (8, 0, [8, 8])]
LS = [(5, 0, [11, 5]), (5, 6, [10, 6]), (6, 2, [9, 7])]
SPIRE = [(9, 0, [6, 5, 5]), (7, 3, [5, 5, 6])]
CRYPT = [(8, 0, [9, 7]), (8, 5, [7, 9])]
HOLLOW = [(4, 0, [16]), (6, 6, [8, 8]), (6, 0, [10, 6])]
BANDS = [(5, 0, [16]), (5, 8, [8, 8]), (6, 3, [16])]
# round 17b: layouts that are not three courses of brick (rect lists [(x, y, w, h)], every rect carries its own mortar row and joint column)
FLEMISH = T.course_rects([(5, 0, [8, 4, 4]), (5, 6, [8, 4, 4]), (6, 11, [8, 4, 4])])                       # stretchers and headers in one course
SMALL = T.course_rects([(4, 0, [6, 5, 5]), (4, 3, [5, 6, 5]), (4, 1, [6, 5, 5]), (4, 5, [5, 5, 6])])         # small ashlar, four thin courses of narrow blocks
L2 = T.course_rects([(8, 0, [11, 5]), (8, 6, [5, 11])])                                                      # large ashlar: two courses of two big blocks
STACKT = T.course_rects([(8, 0, [5, 6, 5]), (8, 0, [5, 6, 5])])                                              # tall stack bond: columns of upright blocks
BASKET = [(0, 0, 8, 4), (0, 4, 8, 4), (8, 0, 4, 8), (12, 0, 4, 8), (0, 8, 4, 8), (4, 8, 4, 8), (8, 8, 8, 4), (8, 12, 8, 4)]   # basketweave: pairs laid across and up
FLAG1 = [(0, 0, 7, 6), (7, 0, 9, 4), (7, 4, 5, 7), (12, 4, 4, 5), (0, 6, 4, 6), (4, 6, 3, 6), (12, 9, 4, 7), (0, 12, 7, 4), (7, 11, 5, 5)]   # crazy paving
FLAG2 = [(0, 0, 5, 9), (5, 0, 6, 5), (11, 0, 5, 7), (5, 5, 6, 6), (11, 7, 5, 5), (0, 9, 5, 7), (5, 11, 6, 5), (11, 12, 5, 4)]
COLS = [(0, 0, 4, 10), (0, 10, 4, 6), (4, 0, 4, 6), (4, 6, 4, 10), (8, 0, 4, 8), (8, 8, 4, 8), (12, 0, 4, 4), (12, 4, 4, 12)]   # standing slabs, four wide
STACK3 = T.course_rects([(5, 0, [8, 8]), (6, 0, [8, 8]), (5, 0, [8, 8])])                                               # tiles in stack bond, three rows of 5 / 6 / 5
COLS2 = [(0, 0, 5, 7), (0, 7, 5, 9), (5, 0, 6, 10), (5, 10, 6, 6), (11, 0, 5, 5), (11, 5, 5, 11)]                         # standing slabs, three wide (5, 6, 5)
THIN2 = T.course_rects([(4, 0, [9, 7]), (4, 4, [7, 9]), (4, 2, [8, 8]), (4, 7, [6, 10])])                     # four thin courses of mixed length
VES = T.course_rects([(6, 0, [7, 9]), (5, 4, [9, 7]), (5, 2, [6, 5, 5])])                                   # three courses, 7+9 / 9+7 / 6+5+5
MOSAIC = [(0, 0, 10, 10), (10, 0, 6, 5), (10, 5, 6, 5), (0, 10, 6, 6), (6, 10, 4, 6), (10, 10, 6, 6)]       # one big square among small ones


def dig(L, over, rng, kind, bid, name):
    pass


# ---- accents (each gets the level grid, the kind and brick id grids, the colour overlay and the rng) --------------------------------------


def a_none(rng, L, kind, bid, over):
    pass


def a_flecks(color, n=3, a=.9):
    def f(rng, L, kind, bid, over):
        k = 0
        while k < n:
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 0:
                over[(x, y)] = (color, a)
                k += 1
    return f


def a_mortar_glow(color, n=6, seed_row=None):
    """ember (or any colour) in a stretch of mortar: a run along one joint and a few lone pixels in the mortar rows."""
    def f(rng, L, kind, bid, over):
        cells = [(x, y) for y in range(16) for x in range(16) if kind[y, x] in (3, 4)]
        i = int(rng.integers(len(cells)))
        x, y = cells[i]
        for s in range(n):
            xx, yy = cells[(i + s) % len(cells)]
            if kind[yy, xx] in (3, 4):
                over[(xx, yy)] = (color, .85 if s % 3 else .55)
    return f


def a_moss(color, dark, n=3):
    """moss tufts that sit on the top of bricks (the lit row) and hang a pixel or two into the body."""
    def f(rng, L, kind, bid, over):
        placed = 0
        tries = 0
        while placed < n and tries < 60:
            tries += 1
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 1 and kind[(y + 1) % 16, x] == 0:
                for dx in range(int(rng.integers(1, 4))):
                    over[((x + dx) % 16, y)] = (color, .85)
                    if rng.random() < .6:
                        over[((x + dx) % 16, (y + 1) % 16)] = (dark, .7)
                placed += 1
    return f


def a_rime(color, n=5):
    """frost along the lit rows: some of them turn white for a run of three or four pixels."""
    def f(rng, L, kind, bid, over):
        placed, tries = 0, 0
        while placed < n and tries < 80:
            tries += 1
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 1 and kind[(y + 1) % 16, x] in (0, 1):
                for dx in range(int(rng.integers(2, 5))):
                    if kind[y, (x + dx) % 16] == 1:
                        over[((x + dx) % 16, y)] = (color, .8)
                placed += 1
    return f


def a_drip(color, n=2, length=4):
    """old blood: from a lit top row down through the body, fading, in n places."""
    def f(rng, L, kind, bid, over):
        placed, tries = 0, 0
        while placed < n and tries < 80:
            tries += 1
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 1 and y % 16 < 14:
                for i in range(int(rng.integers(2, length + 1))):
                    if kind[(y + i) % 16, x] in (0, 1, 2):
                        over[(x, (y + i) % 16)] = (color, .75 - .15 * i)
                placed += 1
    return f


def a_rune(rows, color=None, x=None, y=None, a=.9):
    def f(rng, L, kind, bid, over):
        xx = int(rng.integers(2, 10)) if x is None else x
        yy = int(rng.integers(1, 6)) if y is None else y
        cut = T.carve(L, xx, yy, rows)
        if color:
            for (cx, cy) in list(cut)[:1]:
                over[(cx, cy)] = (color, a)
    return f


def a_cracks(n=2, length=7):
    def f(rng, L, kind, bid, over):
        for _ in range(n):
            T.crack(rng, L, kind, int(rng.integers(16)), int(rng.integers(0, 6)), length)
    return f


def a_chips(n=3):
    """chipped corners: a lit pixel inside the top left corner of some bricks, a missing (mortar toned) corner on others."""
    def f(rng, L, kind, bid, over):
        k = 0
        while k < n:
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 0 and kind[(y - 1) % 16, x] == 1 and kind[y, (x - 1) % 16] == 1:
                L[y, x] -= 2
                L[(y - 1) % 16, x] -= 1
                k += 1
    return f


def a_both(*fs):
    def f(rng, L, kind, bid, over):
        for g in fs:
            g(rng, L, kind, bid, over)
    return f




def a_pits(n=5, k=-2):
    """pores: single dark pixels sunk into the body (coral, pumice, weathered stone)."""
    def f(rng, L, kind, bid, over):
        c = 0
        while c < n:
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 0:
                L[y, x] += k
                if rng.random() < .35 and kind[y, (x + 1) % 16] == 0:
                    L[y, (x + 1) % 16] += k + 1
                c += 1
    return f


def a_vein(color, a=.8, n=6):
    """a diagonal vein (colour) across two bricks: a walk down and right through body pixels."""
    def f(rng, L, kind, bid, over):
        x, y = int(rng.integers(2, 8)), int(rng.integers(0, 6))
        for i in range(n):
            if kind[y % 16, x % 16] in (0, 2):
                over[(x % 16, y % 16)] = (color, a if i % 3 else a * .6)
            y += 1
            if i % 2:
                x += 1
    return f


def a_rivets(n=3, hi=2, lo=-3):
    """iron rivets: a lit pixel with a shaded one under it, near the top left of a brick."""
    def f(rng, L, kind, bid, over):
        c = 0
        tries = 0
        while c < n and tries < 80:
            tries += 1
            x, y = int(rng.integers(16)), int(rng.integers(16))
            if kind[y, x] == 0 and kind[(y + 1) % 16, x] == 0 and kind[(y - 1) % 16, x] == 1 and kind[y, (x - 1) % 16] == 1:
                L[y, x] = hi + 1
                L[(y + 1) % 16, x] = lo
                c += 1
    return f


def a_strata(n=3, k=1):
    """sandstone strata: a few body rows a level lighter or darker for a long run."""
    def f(rng, L, kind, bid, over):
        for _ in range(n):
            y = int(rng.integers(16))
            x = int(rng.integers(16))
            d = int(rng.choice((-1, 1))) * k
            for i in range(int(rng.integers(5, 10))):
                if kind[y, (x + i) % 16] == 0:
                    L[y, (x + i) % 16] += d
    return f


def a_dents(rows, n=1):
    pass


# ---- marble and polished stone (smooth surfaces with their own structure) ----------------------------------------------------------------------


def cloud_levels(rng, lo=-2, hi=2, scale=3, octaves=3, jitter=.12):
    """Smooth cloud noise quantised to levels lo..hi (a tileable torus), with a little pixel jitter so steps are not contours."""
    n = T.torus_noise(rng, scale, octaves)
    n = n + (rng.random((16, 16)) - .5) * jitter
    q = np.floor((n - n.min()) / max(1e-6, n.max() - n.min() + 1e-6) * (hi - lo + 1)).astype(int) + lo
    return np.clip(q, lo, hi)


def vein(L, over, pts, dark, halo, color=None):
    """pts: list of (x, y) steps (not wrapped); the vein pixel sinks `dark` levels, its upper-left neighbour keeps the cloud and its lower-right gets a halo."""
    for (x, y) in pts:
        L[y % 16, x % 16] = dark
    for (x, y) in pts:
        for dx, dy in ((1, 0), (0, 1)):
            q = ((x + dx) % 16, (y + dy) % 16)
            if (x + dx, y + dy) not in pts:
                L[q[1], q[0]] = max(L[q[1], q[0]], halo)
    if color:
        for (x, y) in pts:
            over[(x % 16, y % 16)] = (color, .45)


def walk(rng, x, y, dx, dy, n, wob=.3):
    out = [(x, y)]
    for _ in range(n):
        if rng.random() < wob:
            if dx and not dy:
                y += int(rng.choice((-1, 1)))
            elif dy and not dx:
                x += int(rng.choice((-1, 1)))
            else:
                if rng.random() < .5:
                    x += dx
                else:
                    y += dy
        else:
            x += dx
            y += dy
        out.append((x, y))
    return out


def decor_marble():
    """grey-white marble: a calm cloud (seven fine levels) and one long vein that wraps the tile (a diagonal river that leaves at one edge and enters at the other, so on a wall it runs on
    from block to block instead of repeating as a motif), with one thin fork that stays inside the tile."""
    rng = T.rng_of("decor_marble")
    L = cloud_levels(rng, -3, 3, 3, 3)
    over = {}
    ph1, ph2 = rng.random() * 6.28, rng.random() * 6.28
    xs = [int(round(t + 2.0 * np.sin(2 * np.pi * t / 16 + ph1) + 1.0 * np.sin(4 * np.pi * t / 16 + ph2))) for t in range(16)]
    pts = []
    for t in range(16):
        x0 = xs[t - 1] if t else xs[-1] - 16
        step = 1 if xs[t] >= x0 else -1
        for x in range(x0 + step, xs[t] + step, step):
            pts.append((x, t))
    vein(L, over, pts, -7, 1)
    fx, fy = xs[5], 5
    vein(L, over, walk(rng, fx, fy, 1, 1, 6, .45)[1:], -5, 1)
    return T.render(L, T.Ramp("#dcdcdf", 5, cool=1.4, lo=.025, hi=.07), over)


# ---- spec: base colour, step (luminance per level), layout, bevel arguments, accent ----------------------------------------------------------

G = dict(mortar=-3, joint=-4, shade=-1, litl=2, lit=3, grain=.5, lens=(1, 3))


def S(base, courses, acc, step=9, **kw):
    d = dict(G)
    d.update(kw)
    d.update(base=base, courses=courses, acc=acc, step=step)
    return d


SPEC = {
    "strigoi_bricks": S("#716c68", VAN, a_both(a_chips(2), a_drip("#8a2432", 1, 4)), step=10, lit=3, litl=2, mortar=-3, joint=-4, grain=.55, shift=3),
    "dawn_bricks": S("#cfc4a6", LS, a_flecks("#d6ac48", 2, .6), lit=2, litl=2, mortar=-2, joint=-3, grain=.62),
    "arcanum_bricks": S("#c4b48a", SMALL, a_rune([".#.", "###", ".#.", ".#."], "#5cc0a4", a=.45), step=7, lit=2, litl=1, shade=-1, mortar=-2, joint=-3),
    "bjorn_bricks": S("#666d78", C656, a_both(a_moss("#6f8e5c", "#4a6a40", 2), a_cracks(1, 6))),
    "bloodmaw_bricks": S("#6a5a4d", FLEMISH, a_both(a_drip("#8a2020", 1, 4), a_flecks("#d8ceb4", 2, .6))),
    "cinderslate_bricks": S("#403c46", L2, a_mortar_glow("#c4601c", 5), step=9),
    "draugr_bricks": S("#566067", FLAG1, a_both(a_flecks("#b8ccc8", 2, .55), a_cracks(1, 6))),
    "dunesandstone_bricks": S("#c29a52", C566, a_both(a_strata(4), a_cracks(1, 5)), step=8, lit=2, litl=1, shade=-1, mortar=-2, joint=-3),
    "frost_bricks": S("#4a5c78", STACKT, a_rime("#dcecf8", 2), step=10, shift=2),
    "gloom_bricks": S("#3a2f42", BASKET, a_flecks("#8a6cb0", 2, .6), step=9),
    "gravemire_bricks": S("#2c362c", THIN, a_moss("#78a040", "#4c6c2c", 4), step=10),
    "gunwarden_bricks": S("#6a5c52", STD, a_both(a_rivets(2), a_flecks("#d88a38", 1, .7))),
    "lilin_bricks": S("#5a4e78", BIG, a_flecks("#b87ce0", 2, .6), step=9, shift=3),
    "moonhowl_bricks": S("#505572", COLS, a_flecks("#c0cef0", 3, .55), step=9),
    "nightblade_bricks": S("#46454f", THIN2, a_both(a_vein("#b03038", .8, 5), a_chips(2)), step=9),
    "saltstone_bricks": S("#aaa6a0", LONG, a_both(a_flecks("#ece8de", 3, .55), a_cracks(1, 5)), step=9, lit=2, litl=1, mortar=-2, joint=-3),
    "thornhide_bricks": S("#6a5e48", FLAG2, a_both(a_moss("#6f9a3a", "#557a2c", 3), a_cracks(1, 5))),
    "veinrock_bricks": S("#3a1c24", LS, a_vein("#c83830", .85, 7), step=9),
    "vesper_bricks": S("#5a1424", VES, a_flecks("#d8a040", 2, .6), step=9),
    "spirestone_bricks": S("#847c9c", SPIRE, a_cracks(2, 6), step=10),
    "catacomb_slate_bricks": S("#3c4852", COLS2, a_both(a_cracks(2, 7), a_chips(2)), step=9),
    "rimeslate_bricks": S("#4a5c72", THIN, a_rime("#cde2f0", 2), step=9),
    "mirrorstone_bricks": S("#a6b4ca", MOSAIC, a_flecks("#f4f8ff", 3, .55), step=9, lit=2, litl=2, mortar=-2, joint=-3, chamfer=1),
    "gloamstone_bricks": S("#6a7296", BANDS, a_both(a_cracks(1, 7), a_flecks("#98a8dc", 2, .55)), step=8, lit=2, litl=1, shade=-1, mortar=-2, joint=-3),
    "bloodcoral_rock_bricks": S("#8a4448", SMALL, a_pits(7), step=8, lit=2, litl=1, shade=-1, mortar=-2, joint=-3),
    "crypt_stone": S("#625a74", CRYPT, a_both(a_cracks(2, 6), a_chips(2)), step=9),
    "hollowstone_bricks": S("#788896", HOLLOW, a_pits(6), step=9),
    "ivorite_bricks": S("#d8cfb0", STD, a_cracks(1, 5), step=9),
    "frost_tiles": S("#6e8ea8", STACK3, a_rime("#e0f4ff", 2), step=10, lit=1, litl=1, mortar=-2, joint=-2, grain=.7, chamfer=1),
    "sun_tiles": S("#cdb384", STACK, a_rune([".#.", "###", ".#."], "#e8b838", 3, 2, a=.6), step=9, lit=1, litl=1, mortar=-2, joint=-3, grain=.62),
}


def build(name):
    s = SPEC[name]
    rng = T.rng_of(name)
    kw = {k: v for k, v in s.items() if k not in ("base", "step", "courses", "acc", "tint", "cool", "warm")}
    lay = s["courses"]
    L, kind, bid = (T.blocks if len(lay[0]) == 4 else T.bricks)(rng, lay, **kw)
    over = {}
    s["acc"](rng, L, kind, bid, over)
    LAST[name] = list(over)
    return T.render(L, T.Ramp(s["base"], s["step"], s.get("cool", 1.0), s.get("warm", 1.0)), over)


BUILDERS = {n: (lambda n=n: build(n)) for n in SPEC}
BUILDERS["decor_marble"] = decor_marble

EMIT = ("cinderslate_bricks", "veinrock_bricks")     # faces with a glow map: the accent pixels (ember in the mortar, the vein) are the emission
LAST = {}


def emission(name, out):
    """`<name>_s.png`: R 120, G 10, alpha = glow strength on the accent pixels (the same format tex12_bricks wrote)."""
    m = np.zeros((16, 16, 4), np.uint8)
    m[..., 0], m[..., 1] = 120, 10
    for i, (x, y) in enumerate(sorted(LAST[name])):
        m[y, x, 3] = 254 if i % 2 == 0 else 170
    T.Image.fromarray(m).save(Path(out) / f"{name}_s.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    out = T.BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(BUILDERS):
        T.save(BUILDERS[n](), out, n)
        if n in EMIT:
            emission(n, out)
