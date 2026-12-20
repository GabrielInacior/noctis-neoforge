"""Round thirteen planks (20/12/2026): nine Noctis planks without a repeating accent.

Round twelve gave every wood one loud mark (a pale thorn, a teal wisp, an ember, a rime cap).  A tile repeats every 16 blocks of wall, so a mark that
is brighter than the wood turns into wallpaper.  Vanilla's planks have no such mark: the variation is per board (tone, short runs, an end mark inside
the body) and everything is within two steps of the body tone.  This module keeps vanilla's craft (lit top row, body of three tones in short runs, one
dark joint row, end marks that never line up) and gives each species its own STRUCTURE and a quiet in-tone accent:

    bonewood   birch-clean four boards of four rows; a fine knot is a tone ring (two steps, never a bright spot); one marrow streak
    thornwood  irregular boards (3, 5, 4, 4 rows); two thorn knots drawn as dark base + one lit pixel of the same red; split end marks
    cinderwood irregular boards (4, 3, 5, 4); the joints are burnt through in places (a second dark row) and two dull embers sit inside the burn
    ghostwood  vertical staves of unequal width (3, 5, 2, 4, 2 px) with long fine grain; one stave carries a faint teal sheen (hue only, same lightness)
    frostpine  boards of 5, 6, 5 rows; rime is the lit top row turning pale blue in runs of different length on all boards, plus one in-tone pine knot
    dunecypress wide boards (5, 5, 6 rows) with a sun-bleached top row and wind checks one tone under the body
    glasswillow four boards whose joints step one pixel up for a run and down again (a bow, but only on two joints), glassy long lit runs
    mournwood  vertical staves of 3, 5, 4, 4 px; a darker streak in one stave and dark butt ends with no pale tail
    rimewood   driftwood boards (3, 5, 3, 5 rows), long grain scratches one tone under the body, two frost caps one tone over the lit row

Round 13b (20/12/2026): a critic judged ten of these not good (bonewood, thornwood, ghostwood, frostpine, mournwood, rimewood, decor_oak, decor_mahogany,
decor_sable, salon_plank_rough); the eye agreed.  The random-chain engine above still churned the body through three tones, which at 16 px reads as grain
noise and, turned on its side, as wallpaper stripes.  Those ten now use the CRISP engine (`engine="crisp"` in SPEC): every board is a PROFILE of rows
(lit, body, joint, bead, groove), each row is one base tone with sparse one-step runs (vanilla birch: 7 7 7 6 7 7 7 7, joint 5 5 5 6 5), end marks are two
body pixels one tone down with one lit pixel beside them, and the structure differs per wood:

    bonewood   birch-clean 4 x 4 boards with knuckle ends         thornwood   3, 5, 4, 4 boards, dark thorn spikes growing out of two joints
    ghostwood  vertical staves of 4 px with butt joints, each stave fades paler toward its butt     mournwood  diagonal planks, dark butt ends
    frostpine  boards of 5, 6, 5 rows whose lit rows are all frost  rimewood    driftwood 3, 5, 3, 5, one frost cap, one long split
    decor_oak  standing staves of 5, 6, 5 px, polished         decor_mahogany  beaded boards (lit bead, dark groove, two body rows)
    decor_sable  two wide lacquered boards (7 and 9 rows) with long fine grain      salon_plank_rough  wide split boards with chips and a hewn lit edge

    python tools/tex13_planks.py [--out DIR] [name ...]

Order: run AFTER density.py, finish_p5c/p5d, tex5_planks.py, tex12_planks.py and court.py (they write the same names).  Deterministic (seeded).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex5_planks as P5

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def runs(rng, n, tones, lens):
    """n tones in runs of lens[0]..lens[1], drawn from `tones` (a weighted list), never the same tone twice in a row when there is a choice."""
    out, last = [], None
    while len(out) < n:
        t = int(rng.choice(tones))
        if t == last and len(set(tones)) > 1:
            continue
        out += [t] * int(rng.integers(lens[0], lens[1] + 1))
        last = t
    return out[:n]


def board(rng, S, h, bo, ends, w=16):
    """One board as rows [lit, body ..., joint], sampled with the tone weights counted from vanilla (tex5_planks.ROW) and a chain that prefers short
    runs; `ends` are the x of the end marks (two or three darker pixels inside the body, the lit row dipping above them).  `bo` raises (+1) or sinks
    (-1) the body of one board by one tone for a stretch, never the whole board, so boards differ without banding."""
    stay = S.get("stay", .4)
    ROW = {k: list(v) for k, v in P5.ROW.items()}
    ROW.update(S.get("row", {}))
    rows = [P5.chain(rng, ROW["top"], w, stay)]
    for _ in range(h - 2):
        rows.append(P5.chain(rng, ROW["body"], w, stay))
    rows.append(P5.chain(rng, ROW["gap"], w, stay - .1))
    a = np.array(rows, int)
    if bo:
        x0 = int(rng.integers(0, w))
        for i in range(int(rng.integers(5, 9))):
            x = (x0 + i) % w
            for r in range(1, h - 1):
                a[r, x] = min(5, max(2, a[r, x] + bo))
    for x in ends:
        x %= w
        a[0, x] = min(a[0, x], 2)
        for r in range(1, h - 1):
            a[r, x] = S.get("endtone", (2, 3))[0 if r == 1 else 1]
        if h >= 4 and S.get("endjoint", True):
            a[h - 1, x] = 0
    return a


def layout(S, rng):
    hs = S["hs"]
    n = len(hs)
    ends = S["ends"]
    bos = S.get("bo", [0] * n)
    step = S.get("step")
    # joint j[b][x]: 0 or 1 pixel of lowering of the joint under board b (a bow); zero everywhere when the wood has none
    j = np.zeros((n, 16), int)
    if step:
        for b, (x0, ln) in step.items():
            for i in range(ln):
                j[b][(x0 + i) % 16] = 1
    boards = [board(rng, S, hs[b] + 1 + int(j[b].max()), bos[b], ends[b]) for b in range(n)]
    T = np.zeros((16, 16), int)
    for x in range(16):
        y = 0
        for b in range(n):
            h = hs[b] + j[b][x] - j[b - 1][x]
            rows = boards[b]
            # rows used in this column: lit row, the first h-2 body rows, the joint row (last row of the board array)
            idx = [0] + list(range(1, h - 1)) + [rows.shape[0] - 1]
            for r in idx:
                T[y % 16, x] = rows[r, x]
                y += 1
    return T


FACT = (0.50, 0.53, 0.60, 0.74, 0.86, 1.0, 1.07)  # counted on vanilla crimson/oak planks: three close dark joint tones, then body, then the lit row


def ramp7(S):
    """Seven tones; k scales the contrast (about 0.55 for birch and pale oak, 1.0 for oak, crimson and mangrove); a cool shadow and a warm light."""
    base, cool, warm, k = S["base"], S.get("cool", 1.0), S.get("warm", 1.0), S.get("k", 1.0)
    out = []
    for x in FACT:
        f = 1 + (x - 1) * k
        r, g, b = (base[0] * f, base[1] * f, base[2] * f)
        if f < 0.8:
            q = (0.8 - f) / 0.3
            r, b = r * (1 - 0.05 * q * cool), b * (1 + 0.14 * q * cool)
        elif f > 1.0:
            r, b = r * (1 + 0.03 * warm), b * (1 - 0.06 * warm)
        out.append(tuple(int(max(0, min(255, round(v)))) for v in (r, g, b)))
    return out


def put(T, x, y, v):
    T[y % 16, x % 16] = v


def tint(c, to, a):
    return tuple(int(round(c[i] * (1 - a) + to[i] * a)) for i in range(3))


# ------------------------------------------------------------------------------------------------------------------------ crisp engine (round 13b)
# row kind -> (base tone, [(deviant tone, share)]); tone indices into ramp7 (0 darkest .. 6 lightest)
CR = {"L": (6, [(5, .22)]), "b": (5, [(4, .2), (6, .07)]), "J": (2, [(1, .22), (3, .12)]), "G": (1, [(0, .2)]), "B": (6, [(5, .2)]), "d": (4, [(3, .2), (5, .1)])}


def crisp_row(rng, kind, w, S):
    base, devs = S.get("tones", {}).get(kind, CR[kind])
    gap = S.get("gap", (2, 6))
    out, q = [], sum(p for _, p in devs) * S.get("devk", 1.8)
    while len(out) < w:
        out += [base] * int(rng.integers(gap[0], gap[1] + 1))
        if rng.random() < q:
            r, acc, pick = rng.random() * sum(p for _, p in devs), 0, devs[0][0]
            for t, p in devs:
                acc += p
                if r <= acc:
                    pick = t
                    break
            out += [pick] * int(rng.integers(1, 4))
    return out[:w]


def crisp_board(rng, S, prof, ends, w=16):
    a = np.array([crisp_row(rng, k, w, S) for k in prof], int)
    body = [i for i, k in enumerate(prof) if k == "b"]
    for x in ends:
        x %= w
        for n, r in enumerate(body[:2]):
            a[r, x] = max(1, a[r, x] - S.get("endd", 1) - (n == 1 and S.get("endd2", 0)))
            if S.get("end2", False):
                a[r, (x + 1) % w] = a[r, x]
        if S.get("endlit", True) and body:
            a[body[0], (x + (3 if S.get("end2", False) else 1)) % w] = min(6, a[body[0], x] + S.get("endl", 2))
        if S.get("endjoint", False):
            a[-1, x] = max(0, a[-1, x] - 1)
    return a


def crisp_layout(S, rng):
    """Boards stacked along y (a board is a list of row letters); `fade` shifts the body tone along a board from its first end mark."""
    rows = []
    for prof, ends in S["boards"]:
        a = crisp_board(rng, S, prof, ends)
        f = S.get("fade")
        if f:
            e = ends[0]
            for x in range(16):
                t = (x - e) % 16
                d = f[0] if t < f[2] else (f[1] if t >= f[3] else 0)
                for r, k in enumerate(prof):
                    if k == "b":
                        a[r, x] = min(6, max(1, a[r, x] + d))
        rows.append(a)
    T = np.vstack(rows)
    assert T.shape[0] == 16, (T.shape, S["boards"])
    return T


def crisp_diag(S, rng):
    """Diagonal planks: pixel (x, y) is in band (x + y) % 16 // 4 at row p = (x + y) % 4 and runs along s = (x - y) % 16."""
    bands = [crisp_board(rng, S, prof, ends) for prof, ends in S["boards"]]
    T = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            d = (x + y) % 16
            T[y, x] = bands[d // 4][d % 4, (x - y) % 16]
    return T


def crisp(S, rng):
    T = crisp_diag(S, rng) if S.get("diag") else crisp_layout(S, rng)
    if S.get("post"):
        S["post"](T, S)
    return T


# ------------------------------------------------------------------------------------------------------------------------ accents
# Each takes (T, img, rp, S) on the horizontal canvas (T = tone grid, img = RGBA) and returns img.  Staves are drawn horizontally and turned afterwards.
def bone(T, img, rp, S):
    """Two fine knots: a 3 x 2 tone ring (one step under the body, a two step eye, nothing brighter than the lit row) and one marrow streak."""
    def knot(x, y):
        for dx in (0, 1, 2):
            for dy in (0, 1):
                t = T[(y + dy) % 16, (x + dx) % 16]
                img[(y + dy) % 16, (x + dx) % 16, :3] = rp[max(1, t - 1)]
        img[(y) % 16, (x + 1) % 16, :3] = rp[max(1, T[y % 16, (x + 1) % 16] - 2)]
    knot(9, 1)
    knot(3, 9)
    for i in range(6):  # marrow streak: one tone under the body, along a board
        x, y = 1 + i, 5
        img[y, x, :3] = rp[max(1, T[y, x] - 1)]
    return img


def thorn(T, img, rp, S):
    """Two thorn knots on the joints (rows 7 and 15): a dark base pair, a lit pixel of the same red above it and the lightest red of the ramp as the tip.
    Nothing is paler than the board's own lit row, so a wall shows red knots, not sparks."""
    for (x, yj) in ((3, 7), (12, 15)):
        for dx in (0, 1):
            img[yj, (x + dx) % 16, :3] = rp[0]
        img[yj - 1, x % 16, :3] = rp[5]
        img[yj - 2, x % 16, :3] = rp[6]
        img[yj - 1, (x + 1) % 16, :3] = rp[2]
    return img


def cinder(T, img, rp, S):
    """Burnt joints: where a joint is burnt through the row above it goes to the darkest tone for a run, and one dull ember (dim, ember, dim) sits in the longer burn."""
    for (x, y, n) in ((9, 3, 5), (2, 11, 3)):
        for i in range(n):
            img[y - 1, (x + i) % 16, :3] = rp[1]
            img[y, (x + i) % 16, :3] = rp[0]
    for i, c in enumerate(("#4a2016", "#7c3418", "#4a2016")):
        img[3, (10 + i) % 16, :3] = hexc(c)
    return img


def ghost(T, img, rp, S):
    """A faint sheen: four pixels of one stave (canvas row, turned later) lean teal at the same lightness."""
    for (x, y) in ((6, 6), (7, 6), (8, 6), (9, 6), (8, 7)):
        img[y, x, :3] = tint(tuple(img[y, x, :3]), hexc("#6ee0cc"), .16)
    return img


def frost(T, img, rp, S):
    """Rime: the lit top row turns pale blue in runs of different length on all three boards; one pine knot, in tone."""
    pale, pale2 = hexc("#bfd8e6"), hexc("#9dbdd2")
    for i in range(4):
        img[0, (9 + i) % 16, :3] = tint(rp[6], pale, .6) if i < 3 else pale2
    for i in range(3):
        img[11, (2 + i) % 16, :3] = tint(rp[6], pale, .55)
    for dx in (0, 1):
        for dy in (0, 1):
            t = T[(8 + dy) % 16, (4 + dx) % 16]
            img[(8 + dy) % 16, (4 + dx) % 16, :3] = rp[max(1, t - 2)]
    img[8, 4, :3] = rp[1]
    return img


def dune(T, img, rp, S):
    """Wind checks: long thin lines one tone under the body, one per board, ending in a dark pixel; no bright mark."""
    for (y, x0, n) in ((2, 1, 5), (8, 8, 4)):
        for i in range(n):
            x = (x0 + i) % 16
            img[y, x, :3] = rp[max(1, min(T[y, x], 3) - 1)]
    return img


def willow(T, img, rp, S):
    """Long glassy runs on the lit row: the willow's bark catches the light in six or seven pixels of the lightest tone."""
    for (x, y, n) in ((2, 0, 6),):
        for i in range(n):
            img[y, (x + i) % 16, :3] = tint(rp[6], (232, 255, 246), .2)
    return img


def mourn(T, img, rp, S):
    """A weeping streak: in one stave the body is one tone darker for a long run (canvas row, turned later); no pale tails."""
    for i in range(9):
        x, y = (3 + i) % 16, 7
        img[y, x, :3] = rp[max(1, T[y, x] - 1)]
        if i in (2, 3, 4, 5):
            img[y + 1, x, :3] = rp[max(1, T[y + 1, x] - 1)]
    return img


def rime(T, img, rp, S):
    """Driftwood scratches (long runs one tone under the body) and two frost caps one tone over the lit row."""
    for (y, x0, n) in ((2, 1, 7), (6, 7, 8), (12, 0, 6)):
        for i in range(n):
            x = (x0 + i) % 16
            img[y, x, :3] = rp[max(1, T[y, x] - 1)]
    for (x, y, n) in ((3, 0, 3), (10, 8, 2)):
        for i in range(n):
            img[y, (x + i) % 16, :3] = tint(rp[6], hexc("#e6f1f8"), .42)
    return img


def plain(T, img, rp, S):
    return img


# ------------------------------------------------------------------------------------------------------------------------ round 13b: tone-grid marks (post) and colour marks (motif)
def line(T, y, x0, n, tone):
    for i in range(n):
        T[y % 16, (x0 + i) % 16] = tone


def post_bone(T, S):
    """Marrow: two short slits, a dark pair one tone under the body with a lit pixel after it."""
    for (x, y) in ((1, 5), (9, 13)):
        line(T, y, x, 3, 3)


def post_thorn(T, S):
    """Two thorns grow out of joints into the board above: a dark base on the joint, a dark shaft, a darker tip, and the board's lit tone beside the shaft."""
    for (x, yj, h) in ((5, 11, 4),):
        # a triangle that narrows as it rises: width 5, 3, 1 (and 1), the left flank lit, the right flank shaded
        for i in range(h):
            half = max(0, (h - 1 - i) // 2 + (1 if i == 0 else 0)) if h > 3 else max(0, 1 - i)
            line(T, yj - i, x - half, 2 * half + 1, 0 if i < h - 1 else 1)
            if i:
                T[yj - i, x - half - 1] = 6 if i < h - 1 else T[yj - i, x - half - 1]
                T[yj - i, x + half + 1] = 3 if i < h - 1 else T[yj - i, x + half + 1]
    # a thorn knot in the wide board: a dark pair over a dark pixel, lit pixel on its upper left
    line(T, 5, 12, 2, 2)
    line(T, 6, 12, 1, 1)
    line(T, 4, 11, 1, 6)


def post_frost(T, S):
    """A pine knot: two tones under the body, two pixels wide, with a lit pixel to its right."""
    line(T, 7, 9, 2, 3)
    line(T, 8, 9, 2, 3)
    line(T, 7, 9, 1, 2)


def post_rime(T, S):
    """One long split, a thin line one tone under the body in the wide lower board."""
    line(T, 13, 3, 8, 4)
    line(T, 13, 11, 1, 3)


def post_oak(T, S):
    """Polish: one long lit run in the body of the wide stave (canvas row, turned later)."""
    line(T, 8, 3, 8, 6)


def post_sable(T, S):
    """Lacquer: each wide board carries two long fine grain lines, one tone under the body, never at the same height twice."""
    for (y, x, n) in ((2, 1, 9), (5, 8, 7), (10, 4, 10), (13, 0, 6)):
        line(T, y, x, n, 4)


def post_rough(T, S):
    """Hewn wood: two chips (a dark bar with a notch under it) and three hand-split lines, one per board."""
    for (x, y) in ((11, 2), (4, 13)):
        line(T, y, x, 3, 3)
        line(T, y + 1, x + 1, 1, 3)
    line(T, 3, 1, 6, 4)
    line(T, 8, 8, 5, 4)
    line(T, 12, 7, 6, 4)


def frostrows(T, img, rp, S):
    """Rime: every lit row is frost (pale blue, the lightest of the ramp pushed toward ice); body pixels stay wood.  A row, never a dash."""
    pale, pale2 = hexc("#bfd8e6"), hexc("#9dbdd2")
    y = 0
    for prof, _ in S["boards"]:
        for x in range(16):
            img[y, x, :3] = tint(rp[6], pale, .62) if T[y, x] == 6 else tint(rp[5], pale2, .45)
        y += len(prof)
    return img


def rimecap(T, img, rp, S):
    """One frost cap, four pixels on the lit row of the first wide board."""
    for i in range(4):
        img[3, (8 + i) % 16, :3] = tint(rp[6], hexc("#e6f1f8"), .5)
    return img


SPEC = {
    "cinderwood_planks": dict(base=(82, 62, 52), cool=.8, warm=1.0, k=1.1, hs=[4, 3, 5, 4], ends=[[6], [13], [2], [10]], bo=[0, 0, 0, 0], stay=.6, row=dict(body=[0, 0, .02, .3, .5, .18, 0]), motif=cinder, seed=133,
                              mix=[0, 0, 1, -1, 1, -1], bodylen=(1, 4), joint=[0, 1, 1, 0, 1], softend=True, echo=.35),
    "dunecypress_planks": dict(base=(208, 160, 110), cool=.7, warm=1.0, k=0.8, hs=[5, 5, 6], ends=[[10], [3], [13]], bo=[0, 0, 0], stay=.5, motif=dune, seed=135,
                               mix=[0, 0, 1, -1, 1, -1], bodylen=(1, 5), echo=.3),
    "glasswillow_planks": dict(base=(128, 198, 196), cool=.8, warm=.8, k=0.75, hs=[4, 4, 4, 4], ends=[[9], [2], [13], [6]], bo=[1, 0, 0, -1], motif=willow, seed=137,
                               mix=[0, 0, 1, -1, 1, -1], bodylen=(2, 6), joint=[1, 1, 2, 1, 2], softend=True, echo=.35, step={0: (3, 7), 2: (9, 6)}),
    # decor woods (Dawn oak, Vesper mahogany, Sable) and the rough salon plank: the same craft, no accent, boards lie and panels stand
    "decor_oak_boards": dict(base=(148, 98, 52), cool=1.0, warm=1.0, k=1.0, hs=[4, 4, 4, 4], ends=[[4], [11], [7], [1]], bo=[0, 1, 0, -1], stay=.5, motif=plain, seed=141),
    "decor_mahogany_boards": dict(base=(118, 50, 38), cool=1.2, warm=.8, k=1.0, hs=[5, 5, 6], ends=[[12], [5], [9]], bo=[1, 0, 0], stay=.5, motif=plain, seed=143),
    "bonewood_planks": dict(engine="crisp", base=(214, 202, 166), cool=-1.0, warm=.6, k=.6, seed=231, boards=[("LbbJ", [3]), ("LbbJ", [11]), ("LbbJ", [6]), ("LbbJ", [14])],
                            end2=True, endd=1, post=post_bone, motif=plain),
    "thornwood_planks": dict(engine="crisp", base=(124, 50, 54), cool=1.3, warm=.2, k=.85, seed=232, boards=[("LbJ", [12]), ("LbbbJ", [5, 13]), ("LbbJ", [9]), ("LbbJ", [2])],
                             post=post_thorn, motif=plain),
    "ghostwood_planks": dict(engine="crisp", base=(172, 168, 198), cool=.7, warm=.5, k=.6, seed=234, kind="v", boards=[("LbbbbJ", [7]), ("LbJ", [1]), ("LbbJ", [12]), ("LbJ", [4])],
                             fade=(-1, 1, 5, 11), motif=plain),
    "frostpine_planks": dict(engine="crisp", base=(104, 144, 172), cool=.9, warm=.6, k=.68, seed=236, boards=[("LbbbJ", [4]), ("LbbbbJ", [12]), ("LbbbJ", [8])],
                             tones={"L": (6, [(5, .08)])}, post=post_frost, motif=frostrows),
    "mournwood_planks": dict(engine="crisp", base=(116, 92, 148), cool=1.3, warm=.6, k=.9, seed=238, boards=[("LbbddJ", [3]), ("LbdJ", [10]), ("LbbddJ", [6])],
                             endlit=False, endd=2, motif=plain),
    "rimewood_planks": dict(engine="crisp", base=(168, 152, 132), cool=1.2, warm=.5, k=.62, seed=239, boards=[("LbJ", [3]), ("LbbbJ", [11]), ("LbJ", [6]), ("LbbbJ", [1])],
                            post=post_rime, motif=plain),
    "decor_oak": dict(engine="crisp", base=(140, 92, 48), cool=1.0, warm=1.0, k=.9, seed=242, kind="v", boards=[("LbbbJ", [9]), ("LbbbbJ", [3]), ("LbbbJ", [12])],
                      tones={"L": (6, [(5, .08)])}, devk=1.0, post=post_oak, motif=plain),
    "decor_mahogany": dict(engine="crisp", base=(110, 46, 36), cool=1.2, warm=.8, k=1.0, seed=244, boards=[("GBbbb", [12]), ("GBbbb", [5]), ("GBbbbb", [9])],
                           motif=plain),
    "decor_sable": dict(engine="crisp", base=(80, 58, 100), cool=1.3, warm=.9, k=1.3, seed=248, boards=[("LbbbbbJ", [9]), ("LbbbbbbbJ", [2])],
                        gap=(4, 9), devk=.5, post=post_sable, motif=plain),
    "salon_plank_rough": dict(engine="crisp", base=(142, 112, 78), cool=1.0, warm=.8, k=1.0, seed=247, boards=[("LbbbJ", [6]), ("LbbbJ", [10]), ("LbbbbJ", [3])],
                              tones={"L": (6, [(5, .22)])}, gap=(2, 5), devk=1.3, post=post_rough, motif=plain),
}


def wood(name):
    S = SPEC[name]
    rng = np.random.default_rng(S["seed"])
    T = crisp(S, rng) if S.get("engine") == "crisp" else layout(S, rng)
    rp = ramp7(S)
    img = np.zeros((16, 16, 4), np.uint8)
    for t in range(7):
        img[T == t] = rp[t] + (255,)
    img = S["motif"](T, img, rp, S)
    if S.get("kind", "h") == "v":
        img = np.transpose(img, (1, 0, 2)).copy()
    return img


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(SPEC):
        Image.fromarray(wood(n)).save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
