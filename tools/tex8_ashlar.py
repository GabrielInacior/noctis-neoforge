"""Court ashlars, round eight (19/12/2026): thirteen faction walls, thirteen different masonry layouts.

Round seven looked at the thirteen next to stone_bricks and found flat plates (they all shared one running-bond layout in thirteen colours, which is exactly
what the owner forbids).  This pass keeps each faction's hue (read from the current texture) and gives each its own bond, drawn with vanilla's brick
technique (lit top row and left column, a slightly shaded right column and bottom row, a body of two or three close tones in coherent clusters, mortar one
step darker than the body, a chip or a crack here and there):

    arcanum    three courses, the middle one taller and carved with a rune in every block
    bjorn      polygonal rubble (hand-set seed points, Voronoi cells), no straight joints
    bloodmaw   crazy paving: a guillotine split into unequal slabs
    dawn       square marble tiles with a gold inlay on the diagonal
    draugr     two huge slabs per course and a fissure running through both
    frost      tall narrow blocks laid in a stack bond with different heights per column
    gunwarden  two courses divided by an iron strap with rivets, riveted corners on every block
    lilin      overlapping scales (a half-brick-offset lattice of rounded cells)
    moonhowl   vertical coursing: columns of blocks with joints at different heights, silver flecks
    nightblade diamond lattice of rotated tiles
    strigoi    Flemish bond: stretcher and header alternating in each course, blood-dark stains
    thornhide  coursed random rubble with moss on the tops and a root
    vesper     basket weave: pairs of horizontal and vertical blocks in a checkerboard

    python tools/tex8_ashlar.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SRC = Path(__file__).with_name("tex8_src")


def courses(rows):
    """rows: [(height, [widths summing to 16], offset)].  Returns labels (0 = mortar): each stone loses its last row and last column to mortar."""
    lab = np.zeros((16, 16), int)
    n, y = 1, 0
    for h, ws, off in rows:
        x = off
        for w in ws:
            for yy in range(y, y + h - 1):
                for xx in range(x, x + w - 1):
                    lab[yy % 16, xx % 16] = n
            n += 1
            x += w
        y += h
    return lab


def columns(cols):
    """The transpose of courses: cols = [(width, [heights], offset)]."""
    return courses(cols).T.copy()


def voronoi(seeds, gap=0.9):
    lab = np.zeros((16, 16), int)
    pts = np.array(seeds, float)
    for y in range(16):
        for x in range(16):
            d = []
            for (sx, sy) in pts:
                dx = min(abs(x + .5 - sx), 16 - abs(x + .5 - sx))
                dy = min(abs(y + .5 - sy), 16 - abs(y + .5 - sy))
                d.append(np.hypot(dx, dy))
            d = np.array(d)
            o = np.argsort(d)
            lab[y, x] = o[0] + 1 if d[o[1]] - d[o[0]] > gap else 0
    return lab


def guillotine(rects):
    lab = np.zeros((16, 16), int)
    for n, (x, y, w, h) in enumerate(rects, 1):
        for yy in range(y, y + h - 1):
            for xx in range(x, x + w - 1):
                lab[yy % 16, xx % 16] = n
    return lab


def diamonds(s=4, gap=1):
    lab = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            u, v = (x + y) % 16, (x - y) % 16
            if u % s < gap or v % s < gap:
                continue
            lab[y, x] = 1 + (u // s) * 4 + (v // s)
    return lab


def chevrons():
    """Two courses of arrowhead stones: bands of y + |x - 8|, a joint down the apex of the lower course and at the ends of the upper one."""
    lab = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            b = (y + abs(x - 8)) % 8
            if b in (0, 7):
                continue
            course = ((y + abs(x - 8)) // 8) % 2
            if (course == 0 and x in (8,)) or (course == 1 and x in (0, 15)):
                continue
            lab[y, x] = 1 + ((y + abs(x - 8)) // 8) % 2 * 2 + (x >= 8)
    return lab


def scales():
    """Rounded cells in a lattice whose odd rows sit half a cell over: distance to the nearest centre, the cell edge where two centres are equally near."""
    lab = np.zeros((16, 16), int)
    cw, ch = 16 / 3, 8
    cents = []
    for j in range(2):
        for i in range(3):
            cents.append(((i + .5 + .5 * j) * cw, (j + .5) * ch))
    for y in range(16):
        for x in range(16):
            d = []
            for (cx, cy) in cents:
                dx = min(abs(x + .5 - cx), 16 - abs(x + .5 - cx))
                dy = min(abs(y + .5 - cy), 16 - abs(y + .5 - cy))
                d.append(np.hypot(dx * 1.15, dy * .75))
            d = np.array(d)
            o = np.argsort(d)
            lab[y, x] = o[0] + 1 if d[o[1]] - d[o[0]] > .95 else 0
    return lab


def basket():
    lab = np.zeros((16, 16), int)
    n = 1
    for by in range(2):
        for bx in range(2):
            x0, y0 = bx * 8, by * 8
            horiz = (bx + by) % 2 == 0
            parts = [(x0, y0, 8, 4), (x0, y0 + 4, 8, 4)] if horiz else [(x0, y0, 4, 8), (x0 + 4, y0, 4, 8)]
            for (x, y, w, h) in parts:
                for yy in range(y, y + h - 1):
                    for xx in range(x, x + w - 1):
                        lab[yy, xx] = n
                n += 1
    return lab


# per face: label map, tone mix and decoration; colours are read from the current file when it is rebuilt for the first time
LAYOUTS = {
    "arcanum_court_ashlar": lambda: courses([(5, [8, 8], 0), (6, [5, 6, 5], 0), (5, [8, 8], 4)]),
    "bjorn_court_ashlar": lambda: voronoi([(2.5, 2.5), (8, 1.5), (13, 3), (5, 7.5), (11, 8), (1.5, 12), (7, 12.5), (13.5, 13)], .8),
    "bloodmaw_court_ashlar": lambda: guillotine([(0, 0, 9, 6), (9, 0, 7, 9), (0, 6, 5, 10), (5, 6, 4, 5), (5, 11, 11, 5), (9, 9, 7, 2)]),
    "dawn_court_ashlar": lambda: courses([(5, [5, 6, 5], 0), (6, [5, 6, 5], 0), (5, [5, 6, 5], 0)]),
    "draugr_court_ashlar": lambda: courses([(8, [10, 6], 0), (8, [6, 10], 0)]),
    "frost_court_ashlar": lambda: columns([(4, [9, 7], 0), (4, [6, 10], 0), (4, [10, 6], 0), (4, [7, 9], 0)]),
    "gunwarden_court_ashlar": lambda: courses([(8, [8, 8], 0), (8, [8, 8], 4)]),
    "lilin_court_ashlar": scales,
    "moonhowl_court_ashlar": lambda: columns([(5, [10, 6], 0), (6, [5, 6, 5], 0), (5, [6, 10], 0)]),
    "nightblade_court_ashlar": chevrons,
    "strigoi_court_ashlar": lambda: courses([(8, [6, 4, 6], 0), (8, [6, 4, 6], 8)]),
    "thornhide_court_ashlar": lambda: courses([(6, [9, 7], 0), (5, [4, 7, 5], 0), (5, [6, 10], 0)]),
    "vesper_court_ashlar": basket,
}


def hexrgb(h):
    if not isinstance(h, str):
        return np.asarray(h, float)
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def render(name, lab, seed, tones, decor=None):
    """tones: dict body (three hex, dark mid light), lit, shade, mortar."""
    f = P.paint_fast([.22, .3, .28, .2], .5, .45, seed, temp=1.5)
    body = [hexrgb(c) for c in tones["body"]]
    lit, shade, mortar = hexrgb(tones["lit"]), hexrgb(tones["shade"]), hexrgb(tones["mortar"])
    rng = np.random.default_rng(seed)
    size = {}
    for L in np.unique(lab):
        if L:
            ys, xs = np.nonzero(lab == L)
            size[L] = (xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)
    a = np.zeros((16, 16, 3))
    for y in range(16):
        for x in range(16):
            L = lab[y, x]
            if L == 0:
                a[y, x] = mortar
                continue
            a[y, x] = body[f[y, x]] * (1 + (rng.random() < .18) * rng.choice((-.035, .035)))  # fine speckle between the clusters
            w, h = size[L]
            up, lf = lab[(y - 1) % 16, x], lab[y, (x - 1) % 16]
            dn, rt = lab[(y + 1) % 16, x], lab[y, (x + 1) % 16]
            # light from the upper left: the top row of every stone is lit, the left column too when the stone is wide enough to carry it, the right
            # column and bottom row a step darker when the stone is big enough; small stones keep a plain body so they do not read as frames
            if up != L or (lf != L and w >= 5):
                a[y, x] = lit
            elif (dn != L and h >= 4) or (rt != L and w >= 5):
                a[y, x] = shade
    if decor:
        decor(a, lab, tones)
    return np.clip(np.rint(a), 0, 255).astype(np.uint8)


def put(a, x, y, col):
    a[y % 16, x % 16] = hexrgb(col) if isinstance(col, str) else col


def tones_from(name):
    """Read hue and value from the current texture: body = its 25th / 50th / 75th percentile colours by luminance."""
    f = SRC / f"{name}.png"
    if not f.exists():
        SRC.mkdir(exist_ok=True)
        Image.open(BLOCK / f"{name}.png").save(f)
    im = np.asarray(Image.open(f).convert("RGB")).reshape(-1, 3).astype(float)
    L = im @ (.299, .587, .114)
    o = np.argsort(L)
    n = len(o)
    p = lambda q: im[o[int(n * q)]]
    mid = p(.5)
    k = float(np.clip(1.5 * (1 - (mid @ (.299, .587, .114)) / 255), .55, 1))  # pale stones take a gentler bevel
    return {"body": [mid * .93, mid * .98, np.minimum(mid * 1.03, 255), np.minimum(mid * 1.08, 255)], "lit": np.minimum(mid * (1 + .18 * k) + 3 * k, 255), "shade": mid * (1 - .14 * k), "mortar": mid * (1 - .3 * k)}


# ---------------------------------------------------------------- decorations: each faction's own detail
RUNES = [["010", "111", "010", "010"], ["101", "111", "010", "010"], ["110", "101", "110", "100"]]


def d_arcanum(a, lab, t):
    """A carved rune in each of the three tall blocks of the middle course: a dark cut with a lit lower edge, so it reads as a groove."""
    for (x0, y0), rune in zip(((1, 6), (6, 6), (12, 6)), RUNES):
        cut = [(x0 + i, y0 + j) for j, row in enumerate(rune) for i, c in enumerate(row) if c == "1"]
        for (x, y) in cut:
            put(a, x, y, t["shade"] * .72)
        for (x, y) in cut:
            if (x, y + 1) not in cut and lab[(y + 1) % 16, x % 16]:
                put(a, x, y + 1, t["lit"])


def d_dawn(a, lab, t):
    gold, gl, gd = np.array([226, 186, 84]), np.array([255, 232, 140]), np.array([156, 112, 44])
    for (x, y, c) in [(7, 8, gl), (8, 7, gl), (8, 8, gold), (9, 8, gold), (8, 9, gold), (7, 9, gd), (9, 9, gd), (9, 7, gold), (7, 7, gold), (6, 8, gd), (10, 8, gd), (8, 6, gd), (8, 10, gd)]:
        put(a, x, y, c)
    for (x, y) in [(2, 2), (13, 2), (2, 13), (13, 13)]:
        put(a, x, y, gold)
        put(a, x - 1, y - 1, gl) if lab[y - 1, x - 1] else None


def d_draugr(a, lab, t):
    for (x, y) in [(3, 1), (4, 2), (4, 3), (5, 4), (5, 5), (4, 6), (11, 8), (12, 9), (12, 10), (13, 11), (12, 12), (12, 13), (13, 14)]:
        if lab[y, x]:
            put(a, x, y, t["mortar"] * .8)


def d_frost(a, lab, t):
    for (x, y) in [(2, 3), (7, 9), (10, 2), (13, 12), (5, 13)]:
        if lab[y, x]:
            put(a, x, y, np.minimum(t["lit"] * 1.12 + 14, 255))


def d_gunwarden(a, lab, t):
    iron, ironl, irond = np.array([98, 96, 102]), np.array([140, 138, 146]), np.array([62, 60, 66])
    for y in (7, 15):  # the strap replaces the mortar course: a lit top edge, the body, a dark underside, a rivet every four
        for x in range(16):
            a[y, x] = iron
            a[(y - 1) % 16, x] = ironl if lab[(y - 1) % 16, x] else a[(y - 1) % 16, x] * 0 + ironl
    for y in (7, 15):
        for x in (1, 5, 9, 13):
            a[y, x] = ironl * 1.05 if False else np.array([196, 194, 204])
            a[y, x + 1] = irond
    for (x, y) in [(1, 2), (6, 2), (9, 2), (14, 2), (1, 11), (6, 11), (9, 11), (14, 11)]:
        if lab[y, x]:
            put(a, x, y, np.array([176, 174, 184]))


def d_moonhowl(a, lab, t):
    for (x, y) in [(2, 3), (8, 2), (13, 9), (3, 12), (9, 8)]:
        if lab[y, x]:
            put(a, x, y, np.array([214, 224, 240]))
    for (x, y) in [(3, 3), (9, 2), (14, 9), (4, 12), (10, 8)]:
        if lab[y, x]:
            put(a, x, y, t["shade"] * .85)


def d_strigoi(a, lab, t):
    for (x, y) in [(2, 3), (2, 4), (9, 8), (10, 8), (10, 9), (13, 2), (6, 13)]:
        if lab[y, x]:
            put(a, x, y, np.array([84, 34, 40]))


def d_thornhide(a, lab, t):
    moss, mossl = np.array([88, 118, 52]), np.array([130, 164, 78])
    for (x, y) in [(2, 1), (3, 1), (9, 1), (10, 1), (11, 1), (4, 8), (5, 8), (10, 5), (1, 12), (2, 12)]:
        if lab[y, x]:
            put(a, x, y, moss if (x + y) % 2 else mossl)
    for (x, y) in [(13, 4), (13, 5), (14, 6), (14, 7), (13, 8), (12, 9)]:
        if lab[y, x]:
            put(a, x, y, np.array([74, 52, 34]))


def d_bjorn(a, lab, t):
    for (x, y) in [(7, 5), (8, 4), (4, 11), (12, 9)]:
        if lab[y, x]:
            put(a, x, y, t["shade"] * .8)


def d_nightblade(a, lab, t):
    """A pale steel glint on the apex of each arrowhead course and a dark under-edge."""
    for (cx, cy) in ((8, 1), (8, 9)):
        put(a, cx, cy, np.array([214, 224, 240]))
        put(a, cx - 1, cy + 1, np.array([150, 164, 188]))
        put(a, cx + 1, cy + 1, np.array([150, 164, 188]))


DECOR = {"nightblade_court_ashlar": d_nightblade, "arcanum_court_ashlar": d_arcanum, "dawn_court_ashlar": d_dawn, "draugr_court_ashlar": d_draugr, "frost_court_ashlar": d_frost,
         "gunwarden_court_ashlar": d_gunwarden, "moonhowl_court_ashlar": d_moonhowl, "strigoi_court_ashlar": d_strigoi, "thornhide_court_ashlar": d_thornhide,
         "bjorn_court_ashlar": d_bjorn}


def build():
    out = {}
    for i, (name, fn) in enumerate(LAYOUTS.items()):
        tn = tones_from(name)
        if name.startswith("nightblade"):
            tn = {k: ([c * 1.18 for c in v] if k == "body" else v * 1.18) for k, v in tn.items()}
        out[name] = render(name, fn(), 100 + i * 7, tn, DECOR.get(name))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n, im in build().items():
        if not a or n in a:
            Image.fromarray(im).save(out / f"{n}.png")
