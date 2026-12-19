"""Faction roofs (texture round three, 19/12/2026): 13 x (shingle, shingle_top, shingle_butt) redrawn so that no 4 px sub-period survives.

Round two left the old art (a scalloped tile every 4 px, one accent tile per 16 px) and added one tone step.  Here a roof face is built as a
real roof is: courses of tiles, the upper course OVERLAPS the lower one with a tail (round, pointed, square or ragged), every course has
its own random joint positions (no two courses share a joint within 2 px, widths vary inside a band, so the 16 px face has no inner
period), each tile has its own tone (a replaced tile is lighter or darker by a step), its lower edge is lit and the row beneath it is the cast
shadow, the sides are lit left and shaded right.  The body is sampled with tex_paint.paint_fast around that target.  Shapes differ per
faction (pantile scales, shakes, fish scales, clay slabs, ice shards, riveted plates, spikes, slate, thatch, rough stone), not only the colour.

    python tools/tex_roof.py --search     choose the layout seed (by eye on the sheet) and the sampler seed (by metric)
Seeds in tools/tex_roof_seeds.json: {name: [layout seed, sampler seed]}.
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

SEEDS_FILE = Path(__file__).with_name("tex_roof_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}


def joints(rng, wmin, wmax, prev):
    """Tile widths (sum 16) whose joints keep at least 2 px (cyclic) from the joints of the course above."""
    for _ in range(400):
        ws, tot = [], 0
        while tot < 16:
            w = int(rng.integers(wmin, wmax + 1))
            if 16 - tot - w < wmin:
                w = 16 - tot
            ws.append(w)
            tot += w
        if ws[-1] < wmin or sum(ws) != 16:
            continue
        pos, x = [], 0
        for w in ws:
            pos.append(x)
            x += w
        off = int(rng.integers(0, 16))
        pos = [(p + off) % 16 for p in pos]
        if all(min((p - q) % 16, (q - p) % 16) >= 2 for p in pos for q in prev):
            return sorted(pos)
    return sorted(prev + [(p + 5) % 16 for p in prev])[:3]


def ext_of(shape, i, w, tail, tile_rng):
    """Rows by which a tile's lower edge reaches past its course, at column i of w."""
    if shape in ("slab", "stack"):
        e = 0 if (i == 0 or i == w - 1) else 1
        if shape == "stack":
            e = 1 if tile_rng.random() < .5 else 0
        return e
    if shape == "scale":
        return int(round(tail * np.sin(np.pi * (i + .5) / w)))
    if shape == "point":
        return int(round(tail * (1 - abs(2 * (i + .5) / w - 1)) + .2))
    if shape == "shake":
        return 0
    return 0  # plate, plank


def build(spec, lay, sd):
    shape, courses, wmin, wmax, tail = spec["shape"], spec["courses"], spec["wmin"], spec["wmax"], spec.get("tail", 1)
    rng = np.random.default_rng(lay)
    n = 6
    base = 3.2
    tgt = np.full((16, 16), base)
    owner = -np.ones((16, 16), int)
    course_of = -np.ones((16, 16), int)
    fx = {}
    tiles = []
    prev, y0 = [], 0
    ys = []
    for c, h in enumerate(courses):
        ys.append(y0)
        y0 += h
    cj = []
    for c, h in enumerate(courses):
        pos = joints(rng, wmin, wmax, prev if prev else [0])
        cj.append(pos)
        prev = pos

    def draw_course(c, tails_only=False):
        h, y0 = courses[c], ys[c]
        pos = cj[c]
        for k, x0 in enumerate(pos):
            nx = pos[(k + 1) % len(pos)]
            w = (nx - x0) % 16 or 16
            tid = len(tiles)
            trng = np.random.default_rng(lay * 131 + tid * 17 + c)
            jit = rng.normal(0, spec.get("jitter", .7))
            tl = h
            if shape == "shake":
                tl = h + int(trng.integers(-1, 2))
            tiles.append((c, x0, w))
            for i in range(w):
                e = ext_of(shape, i, w, tail, trng)
                H = tl + e
                for j in range(H):
                    if tails_only and j < h:
                        continue
                    x, y = (x0 + i) % 16, (y0 + j) % 16
                    owner[y, x] = tid
                    course_of[y, x] = c
                    t = base + jit
                    if i == 0:
                        t += .6
                    if i == w - 1:
                        t -= .5
                    if j == H - 1:
                        t += .9
                        if shape in ("scale", "point"):
                            fx[(x, y)] = 5 if (x + 2 * y) % 3 else 4
                    if j == H - 2 and H > 3:
                        t -= .5
                    if shape in ("slab", "shake", "plate", "plank", "stack") and i == 0 and j < H - 1:
                        fx[(x, y)] = 1
                    elif (x, y) in fx and not (j == H - 1 and shape in ("scale", "point")):
                        del fx[(x, y)]
                    tgt[y, x] = t
                    if shape == "plate" and j == 1 and (i == 1 or i == w - 2):
                        fx[(x, y)] = 5

    for c in range(len(courses) - 1, -1, -1):
        draw_course(c)
    draw_course(len(courses) - 1, tails_only=True)
    # the row under the lower edge of a tile is the cast shadow
    for y in range(16):
        for x in range(16):
            a = owner[(y - 1) % 16, x]
            if a >= 0 and a != owner[y, x] and tiles[a][0] != tiles[owner[y, x]][0]:
                tgt[y, x] -= 1.6
                fx[(x, y)] = 0 if (x * 7 + y * 3) % 5 else 1
    # a damaged tile: a chipped corner shows the dark underlay
    if spec.get("chip", True):
        for _ in range(2):
            tid = int(rng.integers(len(tiles)))
            c, x0, w = tiles[tid]
            yy = (ys[c] + courses[c] - 2) % 16
            xx = (x0 + w - 1) % 16
            if owner[yy, xx] == tid:
                fx[(xx, yy)] = 1
    return P.paint_fast(n, spec.get("jh", .85), spec.get("jv", .5), sd, temp=spec.get("temp", 1.2), bias=P.target_bias(tgt, spec.get("w", 2.0), n), fixed=fx)


def thatch(spec, lay, sd):
    """Straw laid in bound courses: diagonal strands inside each course, a dark binding row between courses, three ties."""
    rng = np.random.default_rng(lay)
    n = 6
    tgt = np.zeros((16, 16))
    fx = {}
    y0 = 0
    for h in spec["courses"]:
        slope = rng.choice([-1, 1]) * rng.uniform(.35, .7)
        ph = rng.uniform(0, 6)
        for y in range(y0, y0 + h - 1):
            for x in range(16):
                tgt[y, x] = 3.3 + 1.0 * np.sin(2 * np.pi * (x + slope * (y - y0) * 4) / 3.6 + ph) * .9 + (.6 if y == y0 else 0)
        for x in range(16):
            tgt[y0 + h - 1, x] = 1.2
            fx[(x, y0 + h - 1)] = 1 if (x + int(ph)) % 5 else 0
        for t in range(2):
            tx = int(rng.integers(0, 16))
            fx[(tx, y0 + h - 1)] = 0
            tgt[y0 + h - 2, tx] = 1.4
        y0 += h
    return P.paint_fast(n, .35, 1.1, sd, temp=1.5, bias=P.target_bias(tgt, 1.4, n), fixed=fx)


# name: spec.  courses, widths band (wmin, wmax), tail, shape.  `top` and `butt` derive from the same material at another scale.
M = {}


def add(f, body, keys, shape, courses, wmin, wmax, tail=1, **kw):
    M[f] = dict(body=body, keys=keys, shape=shape, courses=courses, wmin=wmin, wmax=wmax, tail=tail, **kw)


add("dawn", 172, ("#8a5e1a", "#d2a84c", "#fbe08a"), "scale", [4, 4, 4, 4], 5, 7, 2)
add("bjorn", 94, ("#2a1608", "#7e4e2c", "#b88050"), "shake", [5, 5, 6], 3, 5, jitter=.9)
add("arcanum", 92, ("#08222a", "#22666e", "#58b4b8"), "scale", [4, 4, 4, 4], 4, 5, 2)
add("bloodmaw", 104, ("#40180c", "#a05632", "#d89068"), "plank", [4, 4, 4, 4], 7, 10, 0)
add("frost", 142, ("#4a6078", "#7b95b0", "#d4e8f8"), "point", [4, 4, 4, 4], 5, 7, 1)
add("gunwarden", 120, ("#3a4658", "#6c7c92", "#a8b8cc"), "plate", [5, 5, 6], 6, 10, 0, jitter=.5)
add("lilin", 92, ("#1c1238", "#5a46a0", "#a08ae0"), "point", [4, 4, 4, 4], 4, 5, 2)
add("moonhowl", 100, ("#1c2440", "#535d86", "#a0aad8"), "shake", [4, 4, 4, 4], 4, 6, jitter=.9)
add("nightblade", 66, ("#080812", "#34345a", "#6c6ca0"), "point", [4, 4, 4, 4], 3, 4, 2)
add("strigoi", 88, ("#142414", "#44623e", "#8ab87a"), "scale", [4, 4, 4, 4], 4, 6, 1)
add("thornhide", 118, ("#3a300c", "#8a7a34", "#d4c070"), "thatch", [5, 5, 6], 4, 6)
add("vesper", 96, ("#1a1620", "#5a5468", "#a89cbc"), "slab", [4, 4, 4, 4], 4, 6, 1)
add("draugr", 90, ("#1c1a16", "#4a473f", "#8a8578"), "stack", [5, 5, 6], 5, 9, 1, jitter=1.0)

VAR = {"": None, "_top": [8, 8], "_butt": [5, 5, 6]}


def spec_of(f, var):
    sp = dict(M[f])
    if var == "_top":
        sp["courses"] = [8, 8]
        sp["wmin"], sp["wmax"] = sp["wmin"] + 2, sp["wmax"] + 3
        sp["tail"] = sp["tail"] + (1 if sp["shape"] in ("scale", "point") else 0)
        sp["chip"] = False
    elif var == "_butt":
        sp["courses"] = [5, 5, 6]
        sp["jitter"] = sp.get("jitter", .7) * 1.1
    return sp


def lums(b):
    d = min(44, .5 * b)  # body tones 10 to 12 apart (soft steps), one wide step down to the shade
    return [int(b - d), int(b - .48 * d), int(b - min(11, .25 * d)), int(b), int(b + min(11, .14 * b)), int(b + min(23, .3 * b))]


def make(f, var, lay=None, sd=None):
    key = f"{f}_shingle{var}"
    sp = spec_of(f, var)
    ls = SEEDS.get(key, [1, 1])
    lay = ls[0] if lay is None else lay
    sd = ls[1] if sd is None else sd
    pl = S.pal(lums(sp["body"]), *sp["keys"], sat=1.2)
    k = thatch(sp, lay, sd) if sp["shape"] == "thatch" else build(sp, lay, sd)
    return P.colour(k, pl)


def search(names=None, count=12):
    out = dict(SEEDS)
    for f in M:
        for var in VAR:
            key = f"{f}_shingle{var}"
            if names and key not in names:
                continue
            b0 = zlib.crc32(key.encode()) % 900
            lay = b0 % 97 + 1
            sp = spec_of(f, var)
            pl = S.pal(lums(sp["body"]), *sp["keys"], sat=1.2)
            mk = (lambda sd, sp=sp, lay=lay: thatch(sp, lay, sd) if sp["shape"] == "thatch" else build(sp, lay, sd))
            s, sd, _ = S.best_seed(mk, range(b0, b0 + count), pl)
            out[key] = [lay, sd]
            print(f"{key:26s} layout {lay} seed {sd} score {s:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))


# ----------------------------------------------------------------------------------------------------------------- roof trims
# Fringe length per column under the two boards (rows 13 to 15): every faction hangs something different from its eave.
FRINGE = {
    "dawn": [2, 2, 0, 0, 2, 2, 0, 0, 2, 2, 0, 2, 2, 0, 0, 0],            # gold dentils
    "bjorn": [0, 1, 2, 3, 2, 1, 0, 0, 1, 2, 2, 1, 0, 1, 2, 1],           # carved teeth
    "arcanum": [1, 2, 2, 1, 0, 1, 2, 3, 2, 1, 0, 1, 2, 2, 1, 0],         # scallops
    "bloodmaw": [0, 0, 3, 0, 0, 1, 0, 0, 0, 3, 0, 0, 2, 0, 0, 1],        # blood drips
    "frost": [0, 2, 3, 1, 0, 0, 1, 3, 3, 1, 0, 2, 0, 0, 3, 1],           # icicles
    "gunwarden": [1] * 16,                                              # a flat riveted lip
    "lilin": [1, 2, 1, 0, 1, 2, 2, 1, 0, 0, 1, 2, 1, 0, 1, 1],           # petals
    "moonhowl": [0, 1, 2, 2, 1, 0, 0, 1, 2, 3, 2, 1, 0, 0, 1, 1],        # crescents
    "nightblade": [0, 3, 0, 0, 2, 0, 0, 3, 0, 0, 0, 2, 0, 0, 3, 0],      # spikes
    "strigoi": [1, 0, 2, 1, 0, 0, 3, 1, 0, 2, 0, 1, 1, 0, 2, 0],         # moss
    "thornhide": [1, 2, 3, 2, 1, 3, 2, 0, 2, 3, 1, 2, 3, 2, 1, 2],       # thatch tassels
    "vesper": [0, 1, 2, 1, 0, 2, 1, 0, 0, 1, 2, 1, 0, 2, 1, 0],          # bat wings
    "draugr": [2, 2, 0, 2, 2, 0, 0, 3, 3, 0, 2, 0, 3, 3, 0, 0],          # bone teeth
}
FRINGE_COL = {"bloodmaw": 4, "strigoi": 4, "frost": 5}  # fringe drawn in a lighter tone (icicles, moss, blood)


def trim_levels(f, lay, sd):
    rng = np.random.default_rng(lay)
    n = 6
    tgt = np.zeros((16, 16))
    fx = {}
    ja, jb = int(rng.integers(3, 12)), int(rng.integers(3, 12))
    while abs(ja - jb) < 4:
        jb = int(rng.integers(3, 12))
    for y in range(16):
        for x in range(16):
            if y < 4:
                tgt[y, x] = 3.3 + (.9 if y == 0 else 0) - (.7 if y == 3 else 0)
            elif y == 4 or y == 10:
                fx[(x, y)] = 0 if (x + y) % 3 else 1
            elif y < 10:
                tgt[y, x] = 3.0 + (.9 if y == 5 else 0) - (.7 if y == 9 else 0)
            elif y < 12:
                tgt[y, x] = 2.4 + .6
    for y in range(0, 4):
        fx[(ja, y)] = 1
    for y in range(5, 10):
        fx[(jb, y)] = 1
    for (x, y) in ((ja - 3, 2), (ja + 3, 2), (jb - 3, 7), (jb + 3, 7), (2, 11), (9, 11)):
        fx[(x % 16, y)] = 5
    L = FRINGE[f]
    for x in range(16):
        for j in range(4):
            y = 12 + j
            ln = L[x] + (1 if L[x] else 0)
            if j < ln:
                fx[(x, y)] = FRINGE_COL.get(f, 4) if j < ln - 1 else 2
            else:
                fx[(x, y)] = 0 if j == ln else 1
    return P.paint_fast(n, 1.7, .4, sd, temp=1.0, bias=P.target_bias(tgt, 2.0, n), fixed=fx)


def make_trim(f):
    key = f"{f}_roof_trim"
    ls = SEEDS.get(key, [1, 1])
    sp = M[f]
    pl = S.pal(lums(int(sp["body"] * .95)), *sp["keys"], sat=1.2)
    return P.colour(trim_levels(f, ls[0], ls[1]), pl)


NAMES = [f"{f}_shingle{v}" for f in M for v in VAR] + [f"{f}_roof_trim" for f in M]
SPECS = {f"{f}_shingle{v}": (lambda f=f, v=v: make(f, v)) for f in M for v in VAR}
SPECS.update({f"{f}_roof_trim": (lambda f=f: make_trim(f)) for f in M})

def search_trims(count=14):
    out = dict(SEEDS)
    for f in M:
        key = f"{f}_roof_trim"
        b0 = zlib.crc32(key.encode()) % 900
        lay = b0 % 97 + 1
        pl = S.pal(lums(int(M[f]["body"] * .95)), *M[f]["keys"], sat=1.2)
        sc, sd, _ = S.best_seed(lambda sd, f=f, lay=lay: trim_levels(f, lay, sd), range(b0, b0 + count), pl)
        out[key] = [lay, sd]
        print(f"{key:26s} layout {lay} seed {sd} score {sc:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--search":
        search(set(a[1:]) or None)
    elif a and a[0] == "--search-trims":
        search_trims()
