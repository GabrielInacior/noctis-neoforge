"""Round seventeen woods (20/12/2026): planks on the fine level engine (`tex17_lib`), each wood with its own bond, grain and accent.

Vanilla oak planks, read pixel by pixel: four boards four rows high; row 0 lit (+2 levels of about 9 luminance), rows 1 and 2 a body that moves between three
tones in runs of two to six pixels, row 3 a dark gap (-5 levels, itself in two or three tones); the board end is one dark pixel in the lit row and a one tone
dip in the body.  Rounds 13 to 16 kept the structure but quantised the tones to seven coarse steps (13 to 25 luminance), so the boards read flat or noisy
beside vanilla (`tones-`, `step-`, `cl+` in compare.py).  Each wood now has the same grain density and its own structure:

    decor_oak            dark stained oak: four boards, brass nail heads at both ends of two boards
    decor_oak_boards     two wide boards of eight rows with a bead (groove) down the middle and nails
    salon_plank_rough    rough sawn: boards 3, 5, 4, 4 rows, heavy cross grain, diagonal saw marks, two knots and a split
    bonewood_planks      bone ivory: knuckle bulges at the board ends (lit pair over a dark pit) and marrow pores
    cinderwood_planks    charred slabs 5, 5, 6 rows; the embers are soft (alpha 0.3 to 0.95, faded ends, a spill on the row above), not flat patches
    dunecypress_planks   horizontal boards, sand scoured: pale dust in the lit side, wear pits and one knot
    frostpine_planks     boards 5, 6, 5: rime on three runs of the lit rows and two drops of frost in the grain
    ghostwood_planks     staves 5, 6, 5: long vertical streaks, hollow knotholes
    glasswillow_planks   thin slats 3, 3, 3, 3, 4: translucent teal heartwood, a short bright streak along each slat at a different place
    mournwood_planks     staves of 4: drooping grain (drip lines hanging from the lit end)
    rimewood_planks      driftwood 3, 5, 3, 5: checks (short dark splits) and rime on the board ends
    thornwood_planks     boards 5, 6, 5: thorn spines rising out of the gaps
    crypt_wood           coffin boards 8 rows with iron nails and a long crack

    python tools/tex17_wood.py [--out DIR] [name ...]

Run AFTER tex16_wood.py, tex15_planks.py, tex13_planks.py, tex12_planks.py and everything else that writes the same names.  Deterministic.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex17_lib as T


def planks(rng, heights, gap=-4, lit=2, var=.5, endmark=True, shade=-1, toprow=0, grain=.56, lens=(1, 3), carry=.25):
    """Horizontal boards on a level grid. Returns (levels, kind, board id, board x end marks); kind 0 body, 1 lit row, 2 gap row, 3 end mark."""
    g = grain / 2
    nm = T.runs_noise(rng, 16, 16, spread=(g, 1 - grain, g), lens=lens, carry=carry, shift=1)
    nd = T.runs_noise(rng, 16, 16, spread=(g * 1.45, 1 - grain, g * .55), lens=lens, carry=carry, shift=1)
    nl = T.runs_noise(rng, 16, 16, spread=(g * .55, 1 - grain, g * 1.45), lens=lens, carry=carry, shift=1)
    L = np.zeros((16, 16), int)
    kind = np.zeros((16, 16), int)
    bid = np.zeros((16, 16), int)
    ends = []
    y0 = 0
    for k, h in enumerate(heights):
        drift = int(rng.choice((-1, 0, 0, 1), p=[var / 2, (1 - var) / 2, (1 - var) / 2, var / 2]))
        n = nd if drift < 0 else (nl if drift > 0 else nm)
        xe = int(rng.integers(2, 14))
        ends.append((xe, y0, h))
        for ly in range(h):
            y = (y0 + ly) % 16
            bid[y, :] = k + 1
            for x in range(16):
                v = n[y, x]
                if ly == 0:
                    L[y, x] = lit + (-1 if (v < 0 and x % 3 == 0) else 0) + toprow
                    kind[y, x] = 1
                elif ly == h - 1:
                    L[y, x] = gap + (1 if v > 0 else (-2 if v < 0 else 0))
                    kind[y, x] = 2
                else:
                    vv = v
                    L[y, x] = int(np.clip(vv + (shade if (ly == h - 2 and h > 3 and vv >= 0) else 0), -1, 1))
        if endmark:
            L[y0 % 16, xe] = lit - 3
            kind[y0 % 16, xe] = 3
            for ly in range(1, h - 1):
                L[(y0 + ly) % 16, xe] = min(L[(y0 + ly) % 16, xe], -1)
        y0 += h
    return L, kind, bid, ends


def knot(L, x, y, core=-4, ring=-1):
    L[y % 16, x % 16] = core
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        L[(y + dy) % 16, (x + dx) % 16] = min(L[(y + dy) % 16, (x + dx) % 16], ring)


def nails(L, over, pts, color="#c8b070"):
    for (x, y) in pts:
        L[y % 16, x % 16] = 3
        over[(x % 16, y % 16)] = (color, .65)
        L[(y + 1) % 16, x % 16] = min(L[(y + 1) % 16, x % 16], -2)


def rime(over, kind, color="#e8f4ff", runs=4, rng=None, a=.8):
    done = 0
    while done < runs:
        x, y = int(rng.integers(16)), int(rng.integers(16))
        if kind[y, x] == 1:
            for dx in range(int(rng.integers(3, 7))):
                if kind[y, (x + dx) % 16] == 1:
                    over[((x + dx) % 16, y)] = (color, a)
            done += 1


def finish(L, kind, base, step, over, vertical=False, **rk):
    over = {k: (c, 1.0) for k, (c, a) in over.items()}      # flat accents, one colour each (vanilla's accents are flat too)
    return T.render(L, T.Ramp(base, step, **rk), over, vertical=vertical)


# ---------------------------------------------------------------------------------------------------------------------- the woods


def decor_oak():
    r = T.rng_of("decor_oak")
    L, kind, bid, ends = planks(r, [4, 4, 4, 4])
    over = {}
    nails(L, over, [(2, 1), (13, 9)], "#a88e5a")
    return finish(L, kind, "#7a5230", 9, over)


def decor_oak_boards():
    r = T.rng_of("decor_oak_boards")
    L, kind, bid, ends = planks(r, [8, 8], shade=-1)
    over = {}
    for y0 in (0, 8):                      # a bead down the middle of each board: a dark groove with a lit lip under it
        for x in range(16):
            L[(y0 + 4) % 16, x] = min(L[(y0 + 4) % 16, x], -3)
            L[(y0 + 5) % 16, x] = max(L[(y0 + 5) % 16, x], 1)
            kind[(y0 + 4) % 16, x] = 2
    nails(L, over, [(1, 2), (14, 10)], "#a08850")
    return finish(L, kind, "#74482a", 9, over)


def salon_plank_rough():
    r = T.rng_of("salon_plank_rough")
    L, kind, bid, ends = planks(r, [3, 5, 4, 4], var=.6)
    over = {}
    for (x, y) in ((3, 5), (4, 6), (5, 7)):          # a saw mark, diagonal, crossing the grain
        L[y, x] -= 1
    for (x, y) in ((10, 11), (11, 12), (12, 13)):
        L[y, x] -= 1
    knot(L, 11, 4)
    knot(L, 4, 12)
    for i in range(5):                               # a split along the grain
        L[10, 6 + i] = min(L[10, 6 + i], -3)
    return finish(L, kind, "#7a5c3c", 10, over)


def bonewood_planks():
    r = T.rng_of("bonewood_planks")
    L, kind, bid, ends = planks(r, [4, 4, 4, 4], lit=2)
    over = {}
    for (xe, y0, h) in ends:                         # a knuckle at the end of each board: a lit pair over a dark pit
        L[(y0 + 1) % 16, xe] = 3
        L[(y0 + 1) % 16, (xe + 1) % 16] = 2
        L[(y0 + 2) % 16, xe] = -3
    for _ in range(4):
        x, y = int(r.integers(16)), int(r.integers(16))
        if kind[y, x] == 0:
            L[y, x] -= 2
    return finish(L, kind, "#c6ba97", 11, over, warm=1.3)


def cinderwood_planks():
    r = T.rng_of("cinderwood_planks")
    L, kind, bid, ends = planks(r, [5, 5, 6], lit=2, lens=(1, 2), carry=0.0)
    over = {}
    glow = "#b85a22"
    for (y, x0, n) in ((4, 3, 4), (9, 9, 3)):         # a hot seam in two gap rows: the heart burns and both ends fade into the char
        for i in range(n):
            over[(x0 + i, y)] = (glow, .35 if i in (0, n - 1) else .8)
    for y in range(10, 14):                          # a char crack that glows only at its head
        L[y, 5] = -4
    over[(5, 13)] = (glow, .6)
    for x in (12, 13):                               # flaking char: two pixels lifted a level
        L[2, x] += 1
    return T.render(L, T.Ramp("#4a362c", 9), over)


def dunecypress_planks():
    r = T.rng_of("dunecypress_planks")
    L, kind, bid, ends = planks(r, [4, 4, 4, 4])
    over = {}
    for x, y in ((3, 1), (4, 1), (5, 1), (9, 5), (10, 5), (2, 13), (3, 13), (4, 13)):   # sand lodged in the lit side
        L[y, x] = 2
    for x, y in ((12, 2), (6, 6), (11, 10), (1, 7)):
        L[y, x] -= 2
    for x, y in ((8, 9), (9, 9), (14, 14)):         # scoured pits: the soft grain wears away first
        L[y, x] -= 2
    knot(L, 7, 10)
    return finish(L, kind, "#b4895c", 10, over)


def frostpine_planks():
    r = T.rng_of("frostpine_planks")
    L, kind, bid, ends = planks(r, [5, 6, 5])
    over = {}
    rime(over, kind, "#c0d6e6", 3, r, 1)
    for (x, y) in ((11, 5), (4, 13)):                                  # a drop of frost lodged in the grain
        if kind[y, x] == 0:
            L[y, x] += 3
    return finish(L, kind, "#5f849e", 10, over)


def ghostwood_planks():
    r = T.rng_of("ghostwood_planks")
    # standing staves: lay out as boards on the transposed tile so the lit side runs down the left of each stave
    L, kind, bid, ends = planks(r, [5, 6, 5])
    over = {}
    knot(L, 4, 2)
    knot(L, 11, 8)
    return finish(L, kind, "#9894b0", 10, over, vertical=True, cool=1.3)


def glasswillow_planks():
    r = T.rng_of("glasswillow_planks")
    L, kind, bid, ends = planks(r, [3, 3, 3, 3, 4], lit=2, endmark=True)
    over = {}
    y0 = 0
    for k, (h, gx) in enumerate(zip((3, 3, 3, 3, 4), (3, 10, 6, 13, 1))):       # glassy slats: a short bright streak along each lit row, at a different place on every slat
        for i in range(3):
            L[y0 % 16, (gx + i) % 16] = 4 - (i == 2)
        if k % 2 == 0:
            L[(y0 + 1) % 16, (gx + 1) % 16] += 1
        y0 += h
    return finish(L, kind, "#6faba9", 10, over)


def mournwood_planks():
    r = T.rng_of("mournwood_planks")
    L, kind, bid, ends = planks(r, [4, 4, 4, 4])
    over = {}
    for (x, y, n) in ((2, 1, 3), (7, 2, 2), (12, 1, 3), (5, 9, 3), (10, 10, 2), (14, 9, 3)):   # drooping grain: drips of the dark tone hanging from the board end
        for i in range(n):
            if kind[(y + i) % 16, x] == 0:
                L[(y + i) % 16, x] -= 2 - (i > 1)
    return finish(L, kind, "#6a4d8b", 10, over, vertical=True)


def rimewood_planks():
    r = T.rng_of("rimewood_planks")
    L, kind, bid, ends = planks(r, [3, 5, 3, 5], lit=1)
    over = {}
    for (x, y, n) in ((2, 4, 4), (9, 10, 3), (4, 14, 3), (11, 1, 3)):             # checks: short dark splits along the grain
        for i in range(n):
            if kind[y % 16, (x + i) % 16] == 0:
                L[y % 16, (x + i) % 16] -= 2
    for (xe, y0, h) in ends[1::2]:                   # rime on the board ends of every second board only, two pixels deep
        for dy in range(1, min(h - 1, 3)):
            over[((xe + 1) % 16, (y0 + dy) % 16)] = ("#b4bec8", 1)
    return finish(L, kind, "#858e98", 9, over)


def thornwood_planks():
    r = T.rng_of("thornwood_planks")
    L, kind, bid, ends = planks(r, [5, 6, 5])
    over = {}
    for (x, y) in ((3, 4), (11, 10), (7, 15)):       # a thorn: a dark spike rising from the gap row into the board above, with a pale tip
        L[y % 16, x] = -6
        L[(y - 1) % 16, x] = -4
        L[(y - 2) % 16, x] = -2
        over[(x % 16, (y - 2) % 16)] = ("#b88a78", 1)
    return finish(L, kind, "#7a2e34", 10, over)


def crypt_wood():
    r = T.rng_of("crypt_wood")
    L, kind, bid, ends = planks(r, [8, 8], shade=-1)
    over = {}
    for y0 in (2, 10):                                # two iron straps across the coffin boards: lit top, dark bottom, a rivet at each end
        for x in range(16):
            over[(x, y0)] = ("#8c8e96", 1)
            over[(x, y0 + 1)] = ("#6a6c74", 1)
            over[(x, y0 + 2)] = ("#44464e", 1)
        for x in (1, 14):
            over[(x, y0 + 1)] = ("#aeb0b8", 1)
    for i in range(6):                                # a long crack running down between the straps
        L[(4 + i) % 16, (7 + i // 3) % 16] = -3
    for (x, y) in ((6, 7), (6, 15)):
        L[y, x] = -3
    return finish(L, kind, "#725232", 9, over)


BUILDERS = {n: globals()[n] for n in (
    "decor_oak", "decor_oak_boards", "salon_plank_rough", "bonewood_planks", "cinderwood_planks", "dunecypress_planks", "frostpine_planks",
    "ghostwood_planks", "glasswillow_planks", "mournwood_planks", "rimewood_planks", "thornwood_planks", "crypt_wood")}

if __name__ == "__main__":
    T.cli(BUILDERS)
