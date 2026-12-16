"""Block pass 5 (epic 2, 16/12/2026), part 1: bricks, planks, logs and roof trims drawn by construction, the vanilla way.

The pass-4 faces were clean but periodic: an accent every course, the same cut every eight pixels, one trim profile repeated every four.
Vanilla's bricks are not random either, they are *laid*: bricks of unequal length, a light top and left bevel, a shadow bottom and right,
one or two deliberately darker stones that never sit where the tile edge would repeat them, and mortar in two tones. Here:

  bricks5   level map (integers on a seven step ramp) per brick: base step that never repeats its left or upper neighbour, bevel, a
            soft diagonal shade or light patch of at least three pixels, two darker stones far from each other, one or two chipped
            corners, mortar in two tones. An accent hook may add (rarely) a glowing crack, returns the emission list.
  planks5   boards of unequal height, per board tone, a light top row and a dark lower row, grain as long continuous lines, end joints
            at a different x in every board, nail pairs by the joints.
  log5      vertical bark: continuous ridges and furrows of unequal width (never an even stripe), a lit side on each ridge.
  trim5     a roof beam with a lit top, a shaded lower row and a hanging profile of unequal teeth that differs per faction.

Everything is deterministic (seed = CRC32 of the name) and tiles. No noise layer, no isolated pixels (`tidy`).
"""
import numpy as np

import masonry
from finish_lib import S, hexrgb, ramp, rng_for, to_u8

SPECS = {}
EMBER = ["#7a2a0c", "#b8400c", "#f47a1e", "#ffb04a"]
REDV = ["#6c1020", "#a81a2e", "#e63448", "#ff7a86"]


def reg(name, fn):
    SPECS[name] = fn


def R(base, k=0.075, steps=(-3, -2, -1, 0, 1, 2, 3), warm=0.0):
    return ramp(hexrgb(base) if isinstance(base, str) else base, steps, k, warm)


def tidy(L, body, passes=2):
    """Level map L: a body pixel with no 4-neighbour of its own level takes the level most of its neighbours have."""
    L = L.copy()
    for _ in range(passes):
        for y in range(S):
            for x in range(S):
                if not body[y, x]:
                    continue
                nb = [((y - 1) % S, x), ((y + 1) % S, x), (y, (x - 1) % S), (y, (x + 1) % S)]
                if any(L[p] == L[y, x] for p in nb):
                    continue
                vals = [L[p] for p in nb if body[p]]
                if vals:
                    v, c = np.unique(vals, return_counts=True)
                    L[y, x] = v[c.argmax()] if c.max() > 1 else int(np.median(vals))
    return L


def farthest(rng, cells, n, first=None):
    """n cell centres (cx, cy) spread over the torus as far from each other as possible (never one beside another)."""
    if not cells:
        return []
    pick = [first if first is not None else int(rng.integers(len(cells)))]
    while len(pick) < min(n, len(cells)):
        best, bd = None, -1
        for i, c in enumerate(cells):
            if i in pick:
                continue
            d = min(min(abs(c[0] - cells[j][0]), S - abs(c[0] - cells[j][0])) ** 2 + min(abs(c[1] - cells[j][1]), S - abs(c[1] - cells[j][1])) ** 2 for j in pick)
            d += rng.random() * 0.5
            if d > bd:
                best, bd = i, d
        pick.append(best)
    return pick


# ------------------------------------------------------------------------------------------------------------------ bricks
def lay_courses(courses):
    """[(height, [cuts])] -> bricks: dict(x0, x1 (exclusive, may exceed S), y0, h, c (course index))."""
    out = []
    y = 0
    for ci, (h, cuts) in enumerate(courses):
        cuts = sorted(cuts)
        for i, x0 in enumerate(cuts):
            x1 = cuts[(i + 1) % len(cuts)] + (S if i + 1 == len(cuts) else 0)
            out.append(dict(x0=x0, x1=x1, y0=y, h=h, c=ci, id=len(out)))
        y += h
    assert y == S, (courses, y)
    return out


def bricks5(name, body, mortar, courses, dark=2, chips=1, accent=None, k=0.075, base_w=(0.18, 0.46, 0.24, 0.12), shade=0.55, patch=0.35,
            bevel=1, mortar_gap=34.0, warm=0.0, mortar_v=1.0):
    rng = rng_for(name)
    pal = R(body, k, warm=warm)  # 0..6, base 3
    bodyc = hexrgb(body) if isinstance(body, str) else np.asarray(body, float)
    mc = hexrgb(mortar) if isinstance(mortar, str) else np.asarray(mortar, float)
    # mortar never further than `mortar_gap` luminance from the brick: vanilla's brickwork passes the repetition rule because of this
    mc = masonry.soften(mc, bodyc, mortar_gap)
    m_h = mc
    m_v = np.clip(mc * (1.10 if mortar_v else 1.0) + 3, 0, 255)
    bricks = lay_courses(courses)
    L = np.full((S, S), -1, int)  # -1 horizontal mortar, -2 vertical mortar, >= 0 ramp step of a brick pixel
    owner = np.full((S, S), -1, int)
    delta = {}
    order = sorted(bricks, key=lambda b: (b["c"], b["x0"]))
    deltas = [-1, 0, 1, 2]
    for b in order:
        left = [delta.get(o["id"]) for o in bricks if o["c"] == b["c"] and o["x1"] % S == b["x0"] % S]
        above = [delta.get(o["id"]) for o in bricks if (o["c"] == (b["c"] - 1) % len(courses)) and (o["x0"] <= b["x0"] % S + 1 < o["x1"] or o["x0"] <= b["x0"] % S + 1 + S < o["x1"])]
        w = np.array(base_w, float)
        for i, dl in enumerate(deltas):
            if dl in left or dl in above:
                w[i] *= 0.12
        delta[b["id"]] = int(rng.choice(deltas, p=w / w.sum()))
    # the deliberately darker stones, far apart
    cents = [(((b["x0"] + b["x1"]) / 2) % S, b["y0"] + b["h"] / 2) for b in bricks]
    wide = [i for i, b in enumerate(bricks) if b["x1"] - b["x0"] >= 5]
    for j in farthest(rng, [cents[i] for i in wide], dark):
        delta[bricks[wide[j]]["id"]] = -2
    bodymask = np.zeros((S, S), bool)
    for b in bricks:
        base = 3 + delta[b["id"]]
        bw = b["x1"] - b["x0"] - 1
        bh = b["h"] - 1
        sh_kind = rng.random()
        for j in range(bh):
            for i in range(bw):
                v = base
                if bevel and bh >= 3 and bw >= 4:
                    if j == 0:
                        v += 1
                    if i == 0:
                        v += 1 if j > 0 else 0
                    if j == bh - 1:
                        v -= 1
                    if i == bw - 1 and j > 0:
                        v -= 1
                if sh_kind < shade and bw >= 5 and bh >= 3 and i + j >= bw // 2 + bh - 1 and 0 < j < bh - 1 and 0 < i < bw - 1:
                    v -= 1  # a soft diagonal shade in the lower right
                y, x = (b["y0"] + j) % S, (b["x0"] + i) % S
                L[y, x] = int(np.clip(v, 0, 6))
                owner[y, x] = b["id"]
                bodymask[y, x] = True
        if sh_kind > 1 - patch and bw >= 5 and bh >= 4:  # a light patch near the top, three px
            px = b["x0"] + 1 + int(rng.integers(0, bw - 3))
            for (dx, dy) in ((0, 1), (1, 1), (1, 0)):
                y, x = (b["y0"] + dy) % S, (px + dx) % S
                if bodymask[y, x]:
                    L[y, x] = min(6, L[y, x] + 1)
        # mortar columns / rows
        for j in range(b["h"]):
            y = (b["y0"] + j) % S
            if j == b["h"] - 1:
                for i in range(bw + 1):
                    L[y, (b["x0"] + i) % S] = -1
            else:
                L[y, (b["x0"] + bw) % S] = -2
    # chips: a corner of a wide brick gives way to mortar (two pixels, an L never a speckle)
    big = [b for b in bricks if b["x1"] - b["x0"] >= 6 and b["h"] >= 4 and delta[b["id"]] != -2]
    for j in farthest(rng, [(((b["x0"] + b["x1"]) / 2) % S, b["y0"]) for b in big], chips):
        b = big[j]
        bw, bh = b["x1"] - b["x0"] - 1, b["h"] - 1
        cx = b["x0"] + (0 if rng.random() < 0.5 else bw - 1)
        dx = 1 if cx == b["x0"] else -1
        cy = b["y0"] + (bh - 1 if rng.random() < 0.6 else 0)
        for (ox, oy) in ((0, 0), (dx, 0), (0, -1 if cy > b["y0"] else 1)):
            y, x = (cy + oy) % S, (cx + ox) % S
            if bodymask[y, x]:
                L[y, x] = -1
                bodymask[y, x] = False
    L = tidy(L, L >= 0)
    img = np.zeros((S, S, 3))
    for y in range(S):
        for x in range(S):
            v = L[y, x]
            img[y, x] = m_h if v == -1 else (m_v if v == -2 else pal[v])
    # a darker mortar line right under a brick reads as depth
    sh = m_h * 0.84
    for y in range(S):
        for x in range(S):
            if L[y, x] == -1 and L[(y - 1) % S, x] >= 0 and (x + y) % 3 != 2:
                img[y, x] = sh
    emit = []
    if accent:
        emit = accent(img, bricks, delta, rng, pal, L) or []
    return (to_u8(img), emit) if emit else to_u8(img)


def ember_spots(rng, cand, n=2, min_dy=5, min_dx=4):
    """Pick up to n ember cells from cand [(x, y)]: never two in the same row (at least min_dy rows apart, wrapping), at least min_dx
    columns apart, so a wall of repeated tiles does not show a square lattice (each tile has a different offset pair)."""
    cand = list(cand)
    if not cand:
        return []
    out = [cand[int(rng.integers(len(cand)))]]
    while len(out) < n:
        ok = [c for c in cand if all(min(abs(c[1] - o[1]), S - abs(c[1] - o[1])) >= min_dy and min(abs(c[0] - o[0]), S - abs(c[0] - o[0])) >= min_dx for o in out)]
        if not ok:
            break
        out.append(ok[int(rng.integers(len(ok)))])
    return out


def ember_px(img, spots, cols):
    """One glowing pixel per spot (the first is the hot one); returns the emission list. At most two per tile by construction."""
    c = [hexrgb(h) if isinstance(h, str) else np.asarray(h, float) for h in cols]
    emit = []
    for i, (x, y) in enumerate(spots[:2]):
        col = (c[1] * 0.5 + c[2] * 0.5) if i == 0 else c[1] * 0.9
        img[y % S, x % S] = col
        emit.append((x % S, y % S, col, 254 if i == 0 else 170))
    return emit


def dark_cells(img, frac=0.4):
    lum = np.asarray(img, float).sum(axis=2)
    cut = np.quantile(lum, frac)
    return [(x, y) for y in range(S) for x in range(S) if lum[y, x] <= cut]


def crack_accent(cols, kind="crack", where=2, glow=True):
    """Two single glowing pixels set into the horizontal mortar joints, in different courses and far apart (no shared row)."""

    def acc(img, bricks, delta, rng, pal, L=None):
        cand = [(x, y) for y in range(S) for x in range(2, S - 2) if L is not None and L[y, x] == -1 and L[y, x - 1] == -1 and L[y, x + 1] == -1]
        if len(cand) < 4:
            cand = dark_cells(img)
        return ember_px(img, ember_spots(rng, cand, where), cols)
    return acc


# ------------------------------------------------------------------------------------------------------------------ planks
def planks5(name, base, boards, joints, grain=3, nails=True, k=0.07, knots=0, warm=0.0, gap=None, hi=True, vary=(0.2, 0.45, 0.25, 0.1)):
    """boards: heights summing to 16 (the last pixel row of each is the gap); joints: x of the butt joint of each board (or None);
    grain = long continuous lines per tile, nails = pair of dots at each joint."""
    rng = rng_for(name)
    pal = R(base, k, warm=warm)
    gapc = pal[1] * 0.9 if gap is None else (hexrgb(gap) if isinstance(gap, str) else np.asarray(gap, float))
    H = sum(boards)
    L = np.zeros((H, S), int)
    GAP = -1
    prev = None
    y = 0
    for bi, h in enumerate(boards):
        d = int(rng.choice([-1, 0, 1, 2], p=np.array(vary) / sum(vary)))
        if d == prev:
            d = [-1, 0, 1, 2][(d + 2) % 4]
        prev = d
        jx = joints[bi % len(joints)]
        for j in range(h):
            for x in range(S):
                if j == h - 1:
                    L[(y + j) % H, x] = GAP
                    continue
                v = 3 + d
                if hi and j == 0:
                    v += 1
                if j == h - 2 and h >= 4:
                    v -= 1
                # the board on the other side of the joint is another piece of wood
                seg = 0 if jx is None else int(((x - jx) % S) < 8)
                v += (1 if (seg and d < 2 and bi % 2 == 0) else (-1 if seg and d > -1 else 0)) if jx is not None else 0
                L[(y + j) % H, x] = int(np.clip(v, 0, 6))
            if jx is not None and j < h - 1:
                L[(y + j) % H, jx % S] = GAP - 1  # butt joint: a dark line
        # grain lines: long continuous runs along the board
        n = grain // len(boards) + (1 if bi < grain % len(boards) else 0)
        for g in range(n):
            if h < 3:
                break
            yy = y + 1 + int(rng.integers(0, max(1, h - 3)))
            x0 = int(rng.integers(0, S))
            ln = int(rng.integers(5, 10))
            for i in range(ln):
                xx = (x0 + i) % S
                if L[yy % H, xx] >= 0:
                    L[yy % H, xx] = max(0, L[yy % H, xx] - 1)
        y += h
    for kn in range(knots):
        bi = int(rng.integers(len(boards)))
        by = sum(boards[:bi])
        if boards[bi] >= 4:
            x = int(rng.integers(2, S - 3))
            for (dx, dy, v) in ((0, 1, 1), (1, 1, 0), (0, 2, 2), (1, 2, 1), (-1, 1, 2), (2, 1, 2)):
                yy, xx = (by + dy) % H, (x + dx) % S
                if L[yy, xx] >= 0:
                    L[yy, xx] = v
    img = np.zeros((H, S, 3))
    for y in range(H):
        for x in range(S):
            v = L[y, x]
            img[y, x] = gapc if v == -1 else (gapc * 0.9 if v == -2 else pal[v])
    if nails:
        y = 0
        for bi, h in enumerate(boards):
            jx = joints[bi % len(joints)]
            if jx is not None and h >= 3:
                for dx in (-2, 2):
                    yy, xx = (y + 1) % H, (jx + dx) % S
                    img[yy, xx] = pal[0] * 0.9
            y += h
    return img


# ------------------------------------------------------------------------------------------------------------------ logs
def bark5(name, base, widths, k=0.08, furrow=1, breaks=3, warm=0.0, crack=None):
    """Vertical bark: columns (ridges) of the given widths (summing to 16), each of its own tone with a lit left pixel, furrows between
    them 1 px dark, a few breaks (a ridge shifts one tone for 3 to 6 rows). `crack` = (colour, n) draws glowing cracks (returns emit)."""
    rng = rng_for(name)
    pal = R(base, k, warm=warm)
    L = np.zeros((S, S), int)
    x = int(rng.integers(0, S))
    cols = []
    tone_prev = None
    for w in widths:
        t = int(rng.choice([-1, 0, 1, 2], p=[0.25, 0.35, 0.28, 0.12]))
        if t == tone_prev:
            t = (t + 2) % 4 - 1
        tone_prev = t
        cols.append((x, w, t))
        x += w
    for (x0, w, t) in cols:
        for i in range(w):
            for y in range(S):
                v = 3 + t
                if i == 0 and w >= 3:
                    v += 1
                if i == w - 1 and w >= 2:
                    v = 3 + t - 2 if furrow else v - 1
                L[y, (x0 + i) % S] = int(np.clip(v, 0, 6))
    for _ in range(breaks):
        c = cols[int(rng.integers(len(cols)))]
        y0 = int(rng.integers(0, S))
        ln = int(rng.integers(3, 7))
        for y in range(y0, y0 + ln):
            for i in range(c[1] - (1 if furrow else 0)):
                xx = (c[0] + i) % S
                L[y % S, xx] = int(np.clip(L[y % S, xx] + (1 if rng.random() < 0.5 else -1) * 0 + (-1 if c[2] > 0 else 1), 0, 6))
    img = pal[L]
    return img, L, cols


# ------------------------------------------------------------------------------------------------------------------ roof trims
TRIM_BASE = {"vesper": "#5a3a48", "strigoi": "#4c4a36", "lilin": "#5a4480", "draugr": "#625448", "frost": "#7488a0", "moonhowl": "#58628a",
             "bloodmaw": "#7a4228", "thornhide": "#6a5a30", "dawn": "#cfa650", "gunwarden": "#5c4c42", "arcanum": "#2f6a72", "nightblade": "#3c3c60",
             "bjorn": "#7a4e2c"}
# profile = list of (x0, width, depth) hanging teeth, irregular so no sub-lattice exists; kind picks the board's own detail.
TRIM = {
    "vesper": dict(prof=[(0, 5, 3), (5, 3, 2), (8, 5, 4), (13, 3, 2)], round_=True, board="beam"),
    "strigoi": dict(prof=[(1, 3, 4), (5, 2, 3), (9, 4, 5), (14, 2, 2)], round_=False, board="rot"),
    "lilin": dict(prof=[(0, 6, 3), (6, 4, 4), (10, 6, 2)], round_=True, board="rune"),
    "draugr": dict(prof=[(1, 2, 2), (4, 2, 3), (7, 2, 2), (11, 3, 3), (15, 1, 1)], round_=False, board="bone"),
    "frost": dict(prof=[(0, 2, 3), (3, 2, 5), (6, 1, 2), (8, 3, 4), (12, 2, 6), (15, 1, 2)], round_=False, board="rime"),
    "moonhowl": dict(prof=[(2, 5, 2), (8, 5, 2), (13, 2, 1)], round_=True, board="claws"),
    "bloodmaw": dict(prof=[(0, 4, 2), (6, 3, 4), (11, 5, 3)], round_=False, board="gouge"),
    "thornhide": dict(prof=[(1, 3, 5), (6, 2, 3), (10, 3, 6), (14, 2, 2)], round_=False, board="vine"),
    "dawn": dict(prof=[(0, 16, 2)], round_=False, board="cove"),
    "gunwarden": dict(prof=[(0, 7, 1), (9, 7, 1)], round_=False, board="rivet"),
    "arcanum": dict(prof=[(0, 4, 3), (4, 6, 5), (10, 6, 3)], round_=True, board="rune2"),
    "nightblade": dict(prof=[(0, 3, 4), (4, 4, 3), (9, 3, 5), (13, 3, 3)], round_=False, board="slash"),
    "bjorn": dict(prof=[(0, 4, 3), (5, 4, 3), (11, 5, 3)], round_=False, board="knot"),
}


def trim5(name):
    f = name.split("_")[0]
    spec = TRIM[f]
    rng = rng_for(name)
    pal = R(TRIM_BASE[f], 0.08)
    gap = masonry.soften(hexrgb(TRIM_BASE[f]) * 0.45, hexrgb(TRIM_BASE[f]), 40.0)
    top = 10
    j1, j2 = int(rng.integers(2, 7)), int(rng.integers(9, 14))
    board = planks5(name + "_b", TRIM_BASE[f], (5, 5), (j1, j2), grain=3, nails=True, k=0.065, gap=gap, vary=(0.3, 0.5, 0.2, 0.0))
    L = np.full((top, S), -1, int)  # detail levels carved over the board, -1 = leave
    kind = spec["board"]
    if kind == "rune":  # a short carved rune line, not a lattice
        x = int(rng.integers(1, 9))
        for (dx, dy) in ((0, 3), (1, 4), (2, 3), (3, 4), (4, 3)):
            L[dy, x + dx] = 1
    elif kind == "rune2":
        x = int(rng.integers(1, 7))
        for dx in range(6):
            L[4, x + dx] = 5 if dx in (0, 5) else 1
        L[3, x + 2] = L[3, x + 3] = 1
    elif kind == "bone":
        for x in (2, 8, 12):
            for dy in (3, 4):
                L[dy, x] = 5
                L[dy, x + 1] = 1
    elif kind == "claws":
        for sx in (2, 9):
            for i in range(4):
                L[2 + i, sx + i // 2] = 1
    elif kind == "gouge":
        for sx in (1, 6, 12):
            for i in range(5):
                L[2 + i // 2 + (1 if i > 3 else 0), (sx + i) % S] = 1 if i % 2 == 0 else 2
    elif kind == "vine":
        for x in range(S):
            L[4, x] = 4 if x % 3 else 5
            L[5, (x + 1) % S] = 1 if (x % 5) < 2 else L[5, (x + 1) % S]
    elif kind == "rivet":
        for x in (2, 8, 13):
            L[3, x], L[4, x] = 5, 1
    elif kind == "slash":
        for i in range(7):
            L[1 + i // 2 + (0 if i < 7 else 0), 3 + i] = 1
    elif kind == "knot":
        L[3, 5] = L[3, 6] = 1
        L[4, 4] = L[4, 7] = 1
        L[4, 5] = L[4, 6] = 5
        L[5, 5] = L[5, 6] = 1
    elif kind == "rot":
        for (x, y) in ((3, 3), (4, 4), (4, 5), (10, 2), (11, 3), (11, 4), (12, 4)):
            L[y, x] = 1
    elif kind == "rime":
        for x in (1, 7, 12):
            L[3, x] = L[3, x + 1] = 5
    full = np.tile(gap, (S, S, 1)).astype(float)
    full[:top] = board
    for y in range(top):
        for x in range(S):
            if L[y, x] >= 0:
                full[y, x] = pal[int(np.clip(L[y, x], 0, 6))]
    # hanging profile
    for (x0, w, d) in spec["prof"]:
        for i in range(w):
            x = (x0 + i) % S
            depth = d
            if spec["round_"] and w >= 3:
                c = (w - 1) / 2
                depth = max(1, int(round(d * (1 - (abs(i - c) / (c + 0.8)) ** 2))))
            elif kind in ("rime", "thornhide") or f in ("strigoi", "frost", "thornhide", "nightblade", "draugr"):
                c = (w - 1) / 2
                depth = max(1, int(round(d * (1 - abs(i - c) / (c + 1.0)))))
            for dy in range(depth):
                v = 3 if dy < depth - 1 else 1
                if i == 0 and w > 1:
                    v += 1
                if i == w - 1 and w > 1:
                    v -= 1
                full[(top + dy) % S, x] = pal[int(np.clip(v, 0, 6))]
    return to_u8(full)


for _f in TRIM:
    reg(f"{_f}_roof_trim", (lambda n=f"{_f}_roof_trim": trim5(n)))


# ------------------------------------------------------------------------------------------------------------------ brick faces
def _emit_bricks(name, body, mortar, courses, cols, kind, **kw):
    return bricks5(name, body, mortar, courses, accent=crack_accent(cols, kind), **kw)


reg("cinderslate_bricks", lambda: _emit_bricks("cinderslate_bricks", "#2c282e", "#16131a", [(5, [0, 6, 11]), (6, [3, 9, 14]), (5, [1, 8])], EMBER, "crack", k=0.135, base_w=(0.2, 0.5, 0.22, 0.08)))
reg("veinrock_bricks", lambda: _emit_bricks("veinrock_bricks", "#4a2026", "#240e12", [(4, [2, 8, 13]), (6, [0, 7, 12]), (6, [4, 10])], REDV, "line", dark=3, k=0.15, base_w=(0.2, 0.5, 0.22, 0.08)))
reg("rosestone_bricks", lambda: bricks5("rosestone_bricks", "#a07080", "#6a4450", [(4, [0, 8]), (4, [3, 11]), (4, [1, 6, 12]), (4, [5, 13])], dark=2, chips=2))
