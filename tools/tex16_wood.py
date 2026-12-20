"""Round sixteen woods (20/12/2026): the planks round 15 still left weak, drawn on one grain engine that has vanilla's density.

Round 15 kept the quiet crisp boards of round 13b and the owner (and a second look next to oak, spruce and dark oak) found them too flat: vanilla's planks carry
four to five tones in every board in streaks of one to four pixels that continue from row to row.  The engine here (`tex16_lib.grain_block`) draws exactly
that, and each wood keeps its OWN structure on top of it:

    ghostwood        standing staves of 5, 6, 5 px (pale lilac, each a tone off its neighbour), a butt joint at a different height in every stave and a hollow
                     knothole in two of them (a dark core, a pale rim): it reads as old weathered fence-wood, not marble
    decor_oak        two wide boards of eight rows with CATHEDRAL grain, flat sawn: nested arches of one darker tone rising across each board (no knots)
    decor_mahogany   ribbon figure: the fine grain of three boards is modulated by a slow diagonal light and dark band (the chatoyance of quarter sawn mahogany),
                     lit bevel, dark groove, butts that never line up
    thornwood        boards 3, 5, 4, 4: serrated joints (dark teeth up into the board above) and two dark thorn spines per tile, richer streaks than round 15
    frostpine        boards 5, 6, 5: every lit row is frosted in a continuous band that thickens to two rows in places, pine streaks stay blue
    rimewood         driftwood 3, 5, 3, 5: grey streaks with checks, rime whitening the board ends

    python tools/tex16_wood.py [--out DIR] [name ...]

Order: run AFTER tex15_planks.py (same names, this wins).  Deterministic (seeded).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex16_lib as L

hexc = L.hexc


def board(rng, h, base, lit=6, joint=2, devs=None, lens=(1, 4), carry=.45, litdev=.22, jdev=.3):
    """Rows of one board: lit row, h-2 body rows of streaks around `base`, joint row."""
    devs = devs or ((-1, .3), (1, .24), (2, .03))
    a = np.zeros((h, 16), int)
    a[0] = L.runs_row(rng, 16, lit, ((-1, litdev),), (2, 5))
    if h > 2:
        a[1:h - 1] = L.grain_block(rng, h - 2, 16, base, devs, lens, carry)
    a[h - 1] = L.runs_row(rng, 16, joint, ((-1, jdev), (1, .15)), (2, 5))
    return a


def stack(boards):
    T = np.vstack(boards)
    assert T.shape == (16, 16), T.shape
    return T


# ---------------------------------------------------------------------------------------------------------------------------------- ghostwood
def ghostwood():
    rng = np.random.default_rng(1601)
    rp = L.ramp("#aca8c6", k=.78, cool=.6, warm=.4)
    # staves drawn as rows, turned on their side at the end
    hs, off = (5, 6, 5), (0, 1, -1)
    boards = []
    for h, o in zip(hs, off):
        b = board(rng, h, 4 + o, lit=5 + max(o, 0), joint=2, litdev=.3, devs=((-1, .32), (1, .22), (2, .03)))
        boards.append(b)
    T = stack(boards)
    col = {}
    # butt joints: a dark pair across one stave at a different height in each (in the row canvas: a column pair), the board end marks
    for (x, y0, h) in ((11, 0, 5), (4, 5, 6), (8, 11, 5)):
        for r in range(1, h - 1):
            T[(y0 + r) % 16, x] = 1
            T[(y0 + r) % 16, (x + 1) % 16] = 3 if r != 1 else 2
        T[y0 % 16, (x + 1) % 16] = 4
    # knotholes: a hollow with a pale rim, grain parting round it; board 2 (6 rows) and board 3
    KN = ((".444.", "31013", ".444."), (".34.", "2012", ".33."))
    for (x, y, k) in ((1, 6, 0), (3, 12, 1)):
        for j, row in enumerate(KN[k]):
            for i, ch in enumerate(row):
                if ch != ".":
                    T[(y + j) % 16, (x + i) % 16] = int(ch)
    # grain parting round the first knot
    for (x, y) in ((0, 6), (0, 8), (6, 7), (7, 7)):
        T[y, x % 16] = max(3, T[y, x % 16] - 1)
    return L.to_img(T, rp, col, vertical=True)


# ---------------------------------------------------------------------------------------------------------------------------------- decor_oak
def decor_oak():
    rng = np.random.default_rng(1602)
    rp = L.ramp("#8c5c30", k=.95, cool=1.0, warm=1.0)
    b1, b2 = board(rng, 8, 4, joint=2, lens=(2, 5)), board(rng, 8, 4, joint=2, lens=(2, 5))
    T = stack([b1, b2])
    # cathedral grain: nested arches, apex up, each one tone under the body, drawn as y = apex + (x - cx)^2 / s with gaps so it stays grain
    for (cx, apex0, y0, h) in ((6, 1, 0, 8), (11, 2, 8, 8)):
        for ring, s in enumerate((9.0, 4.5)):
            for x in range(16):
                dx = ((x - cx + 8) % 16) - 8
                if abs(dx) > 7:
                    continue
                y = y0 + 1 + 2 * ring + int(round(dx * dx / s))
                if y0 + 1 <= y <= y0 + h - 2 and (x + 2 * ring) % 4 != 0 and T[y % 16, x] >= 4:
                    T[y % 16, x] = 3
    # the apex of each arch is lit: the heart of the board
    T[1 + 1, 6] = 5
    T[8 + 2, 11] = 5
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- decor_mahogany
def decor_mahogany():
    rng = np.random.default_rng(1603)
    rp = L.ramp("#6a2c22", k=1.25, cool=.8, warm=1.4)
    boards = []
    for h, bx in ((5, 12), (5, 4), (6, 9)):
        b = board(rng, h, 4, lit=6, joint=1, lens=(2, 6), carry=.55, devs=((-1, .26), (1, .24)), jdev=.4)
        boards.append(b)
    T = stack(boards)
    # ribbon figure: a diagonal band (period 16) lifts the body one tone, the opposite phase sinks it one tone
    y = 0
    for h in (5, 5, 6):
        for r in range(1, h - 1):
            for x in range(16):
                ph = ((x + 3 * (y + r)) % 16)
                if ph < 5:
                    T[y + r, x] = min(6, T[y + r, x] + 1)
                elif 8 <= ph < 13:
                    T[y + r, x] = max(2, T[y + r, x] - 1)
        y += h
    # butts: a dark pair, never beside the same x in the next board
    y = 0
    for (h, bx) in ((5, 12), (5, 4), (6, 9)):
        T[y + 1, bx] = 2
        T[y + 2, bx] = 3
        T[y + 1, (bx + 1) % 16] = 3
        y += h
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- thornwood
def thornwood():
    rng = np.random.default_rng(1604)
    rp = L.ramp("#7c3236", k=.95, cool=1.3, warm=.2)
    boards = [board(rng, h, 4, joint=2, lens=(1, 4)) for h in (3, 5, 4, 4)]
    T = stack(boards)
    # serrated joints: from the joint row the teeth climb one or two pixels into the board above (dark, then one dark-ish), all at different x
    y = 0
    for bi, h in enumerate((3, 5, 4, 4)):
        yj = y + h - 1
        for x in range(16):
            if (x * 5 + bi * 3) % 7 in (0, 3):
                T[(yj - 1) % 16, x] = 2
                if (x * 3 + bi) % 4 == 0 and h > 3:
                    T[(yj - 2) % 16, x] = 3
        y += h
    # two thorn spines: a dark spike one pixel wide growing out of a joint and bending (3 or 4 pixels), different directions
    for path in (((12, 9), (12, 8), (13, 7), (13, 6)), ((4, 4), (3, 3), (3, 2))):
        for i, (x, yy) in enumerate(path):
            T[yy % 16, x % 16] = 1 if i < len(path) - 1 else 3
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- frostpine
def frostpine():
    rng = np.random.default_rng(1605)
    rp = L.ramp("#6890ac", k=.8, cool=.9, warm=.6)
    boards = [board(rng, h, 4, joint=2, lens=(1, 4), litdev=.05) for h in (5, 6, 5)]
    T = stack(boards)
    col = {}
    frost = hexc("#dcecf6")
    # frost: every lit row is pale, and in runs it thickens to a second row; the second row is paler where the first is a pixel wider
    y = 0
    for bi, h in enumerate((5, 6, 5)):
        for x in range(16):
            col[(x, y)] = (frost, .55)
        x0 = (6 * bi + 2) % 16
        for i in range(7 - bi):
            x = (x0 + i) % 16
            col[(x, y + 1)] = (frost, .4 if i % 2 else .5)
        # one drip of frost hanging into the body at the end of the run
        col[((x0 + 3) % 16, y + 2)] = (frost, .28)
        y += h
    return L.to_img(T, rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- rimewood
def rimewood():
    rng = np.random.default_rng(1606)
    rp = L.ramp("#96a0ac", k=.72, cool=1.3, warm=.2)
    hs = (3, 5, 3, 5)
    boards = [board(rng, h, 4, joint=2, lens=(2, 6), carry=.5) for h in hs]
    T = stack(boards)
    col = {}
    rime = hexc("#e6f0fa")
    # checks: hairlines that wander across a board a tone under, each continuing the last one's row
    y = 0
    for bi, (h, x0, n) in enumerate(zip(hs, (3, 9, 2, 6), (6, 7, 5, 9))):
        if h >= 5:
            for i in range(n):
                T[(y + 2 + (1 if i > n // 2 else 0)) % 16, (x0 + i) % 16] = 2
        y += h
    # rime whitening each board end: a run of pale on the lit row and the row under it, shifting from board to board
    y = 0
    for bi, (h, e) in enumerate(zip(hs, (12, 4, 9, 1))):
        for i in range(3):
            col[((e + i) % 16, y)] = (rime, .42)
        col[((e + 1) % 16, y + 1)] = (rime, .26)
        y += h
    return L.to_img(T, rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- salon_plank_rough
def salon_plank_rough():
    rng = np.random.default_rng(1609)
    rp = L.ramp("#8e6c46", k=1.05, cool=1.0, warm=.8)
    hs = (6, 5, 5)
    T = stack([board(rng, h, 4, joint=2, lens=(1, 3), carry=.5, devs=((-1, .3), (1, .24), (2, .04)), litdev=.3, jdev=.4) for h in hs])
    # hewn, not planed: two joints wander a pixel for a run (the lit row of the board under follows), adze cuts of two pixels one tone under the body
    for (yj, x0, n) in ((5, 2, 5), (15, 9, 6)):
        for i in range(n):
            x = (x0 + i) % 16
            T[yj, x], T[yj - 1, x] = T[yj - 1, x], T[yj, x]
    for (x, y) in ((1, 2), (10, 3), (5, 8), (11, 11), (3, 13)):
        T[y, x] = 3
        T[(y + 1) % 16, (x + 1) % 16] = 3
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- bonewood
def bonewood():
    rng = np.random.default_rng(1610)
    rp = L.ramp("#dccfa8", k=.78, cool=-1.0, warm=.6)
    hs = (3, 4, 4, 5)
    T = stack([board(rng, h, 4, joint=2, lens=(2, 6), carry=.5, litdev=.2) for h in hs])
    y = 0
    # every bone ends in a knuckle: a dark notch in the joint and a pale swell two pixels wide on the joint row beside it; marrow: one fine slit
    for (h, x) in zip(hs, (3, 9, 14, 6)):
        yj = y + h - 1
        T[yj, (x - 1) % 16] = 0
        T[yj, x] = 5
        T[yj, (x + 1) % 16] = 5
        T[y, x] = 6
        if h >= 4:
            T[y + 2, (x + 5) % 16] = 2
            T[y + 2, (x + 6) % 16] = 2
        y += h
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- mournwood
def mournwood():
    rng = np.random.default_rng(1611)
    rp = L.ramp("#7e5ca4", k=.95, cool=1.3, warm=.6)
    T = stack([board(rng, 4, 4, joint=2, lens=(1, 4), carry=.5, litdev=.15) for _ in range(4)])
    # weeping: stains hang from the lit edge of every board into its body, one tone under, different lengths, never aligned between boards
    for (y, xs) in ((0, ((2, 2), (10, 3))), (4, ((6, 1), (13, 2))), (8, ((1, 2), (8, 3), (14, 1))), (12, ((4, 2), (11, 2)))):
        for (x, n) in xs:
            for i in range(min(n, 2)):
                T[y + 1 + i, x] = 2 if i else 3
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- the plain boards of the two decor woods
def decor_oak_boards():
    """Four boards of four rows in the oak of decor_oak (honey, warm), grain in runs that continue, butts that never line up, no knot."""
    rng = np.random.default_rng(1607)
    rp = L.ramp("#8c5c30", k=.95, cool=1.0, warm=1.0)
    T = stack([board(rng, 4, 4, joint=2, lens=(2, 6), carry=.55) for _ in range(4)])
    for (x, y) in ((12, 0), (4, 4), (9, 8), (1, 12)):
        T[y + 1, x] = 3
        T[y + 2, x] = 2
        T[y + 1, (x + 1) % 16] = 3
    return L.to_img(T, rp)


def decor_mahogany_boards():
    """Four boards of four rows in the red of decor_mahogany with its ribbon figure (a slow diagonal band lifting and sinking the body)."""
    rng = np.random.default_rng(1608)
    rp = L.ramp("#6a2c22", k=1.25, cool=.8, warm=1.4)
    T = stack([board(rng, 4, 4, joint=1, lens=(2, 6), carry=.55, devs=((-1, .26), (1, .24)), jdev=.4) for _ in range(4)])
    for y in range(16):
        if y % 4 in (1, 2):
            for x in range(16):
                ph = (x + 3 * y) % 16
                if ph < 5:
                    T[y, x] = min(6, T[y, x] + 1)
                elif 8 <= ph < 13:
                    T[y, x] = max(2, T[y, x] - 1)
    for (x, y) in ((12, 0), (4, 4), (9, 8), (1, 12)):
        T[y + 1, x] = 2
        T[y + 2, x] = 3
    return L.to_img(T, rp)


BUILD = {"salon_plank_rough": salon_plank_rough, "bonewood_planks": bonewood, "mournwood_planks": mournwood, "decor_oak_boards": decor_oak_boards, "decor_mahogany_boards": decor_mahogany_boards, "ghostwood_planks": ghostwood, "decor_oak": decor_oak, "decor_mahogany": decor_mahogany, "thornwood_planks": thornwood,
         "frostpine_planks": frostpine, "rimewood_planks": rimewood}

if __name__ == "__main__":
    L.cli(BUILD)
