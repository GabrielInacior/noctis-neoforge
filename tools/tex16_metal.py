"""Round sixteen metals (20/12/2026): pressed metal that joins, instead of plates in frames.

Round 13 drew dawn, frost and arcanum court metal, gehenite, moonsteel, vermilion, silver and the decor metals as 2 x 2 or 3 x 3 grids of bevelled plates;
beside vanilla's gold, iron and copper blocks (a one pixel edge at the right and the bottom, the surface running on) they read as tiled plaques.  Each is now
one continuous surface with the only edge vanilla has (the right column and the bottom row one tone under the body) and a finish of its own:

    dawn_court_metal    hammered gold: rounded dimples, lit upper left and shaded lower right, no two alike (planished sheet)
    frost_court_metal   brushed steel in plates 8 rows high (a seam like iron's), frost ferns growing from the seams
    arcanum_court_metal brass sheet with a band of four teal runes between two engraved rules (a stripe, not a plaque)
    gehenite_block      violet stone-metal cut by two cracks that glow ember red and wrap the tile
    moonsteel_block     blue steel with soft diagonal sheen bands and three star glints
    vermilion_block     faceted cinnabar: eight crystal facets lit from the upper left
    silver_block        reeded silver: flutes of 4 px with a break in some and a tarnish shadow
    decor_gold          guilloche gold: a diamond lattice engraved every 8 px (fine line, lit lip)
    decor_brass         brass plate with a rivet seam: plates 8 rows high, a rivet every 4 px along the seam
    decor_silver        chased silver: brushed diagonal sheen in two cool tones
    decor_blackiron     tread plate: lozenge studs of black iron in alternating directions
    salon_copper        weathered copper: diagonal streaks with verdigris running down from the top

    python tools/tex16_metal.py [--out DIR] [name ...]

Run AFTER tex13_metal.py, decor.py and everything else that writes the same names.  Deterministic.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex16_lib as L

hexc = L.hexc


def edge(T):
    """Vanilla's only edge: the right column and the bottom row one tone under the body."""
    T[:, 15] = np.maximum(1, T[:, 15] - 1)
    T[15, :] = np.maximum(1, T[15, :] - 1)
    return T


def diag(period=16, slope=1):
    y, x = np.mgrid[0:16, 0:16]
    return ((x + slope * y) % period)


def sheen_bands(T, lo, hi, period=16, slope=1, widths=(3, 2), phase=0):
    d = (diag(period, slope) + phase) % period
    T[d < widths[0]] = np.minimum(6, T[d < widths[0]] + 1) if hi else T[d < widths[0]]
    return T


def sheen(rng, base=4, hi=3, lo=10, slope=1, speck=.08, hw=5, lw=4, glint=True):
    """Smooth diagonal sheen like vanilla's copper: a lit band (one tone over, two at its heart), a shaded band, sparse one pixel specks."""
    prof = [base] * 16
    for i in range(hw):
        prof[(hi + i - hw // 2) % 16] = base + 1
    if glint:
        prof[hi % 16] = base + 2
        prof[(hi + 1) % 16] = base + 2 if hw > 4 else base + 1
    for i in range(lw):
        prof[(lo + i - lw // 2) % 16] = base - 1
    T = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            T[y, x] = prof[(x + slope * y) % 16]
    for y in range(16):
        for x in range(16):
            if rng.random() < speck:
                T[y, x] = max(1, min(6, T[y, x] + (1 if rng.random() < .5 else -1)))
    return T


def noise_tone(rng, base, devs, lens=(1, 4), carry=.5):
    return L.grain_block(rng, 16, 16, base, devs, lens, carry)


# ---------------------------------------------------------------------------------------------------------------------------------- dawn_court_metal
def dawn_court_metal():
    rng = np.random.default_rng(1611)
    rp = L.ramp("#f8ca46", k=1.0, warm=1.0)
    T = sheen(rng, 4, hi=3, lo=11, speck=.0, hw=5, lw=3, glint=False)
    T = np.minimum(T, 6)
    # hammered: a 3 x 3 dimple in every cell of a jittered 4 x 4 grid (lit top and left, shaded bottom and right) over the soft sheen
    for cy in range(4):
        for cx in range(4):
            x0 = cx * 4 + int(rng.integers(0, 2))
            y0 = cy * 4 + int(rng.integers(0, 2))
            for j in range(3):
                for i in range(3):
                    x, y = (x0 + i) % 16, (y0 + j) % 16
                    b = T[y, x]
                    if (i == 0 and j < 2) or (j == 0 and i < 2):
                        T[y, x] = min(6, b + 2)
                    elif (i == 2 and j > 0) or (j == 2 and i > 0):
                        T[y, x] = max(2, b - 1)
    return L.to_img(edge(T), rp)


# ---------------------------------------------------------------------------------------------------------------------------------- frost_court_metal
def frost_court_metal():
    rng = np.random.default_rng(1612)
    rp = L.ramp("#90aac8", k=1.0, cool=1.2, warm=.3)
    T = np.zeros((16, 16), int)
    for y0 in (0, 8):
        T[y0] = 6
        for r in range(1, 7):
            T[y0 + r] = 5 if r < 4 else 4
        T[y0 + 7] = 2
    for _ in range(34):
        x, y = int(rng.integers(0, 16)), int(rng.integers(0, 16))
        if y % 8 not in (0, 7):
            n = int(rng.integers(2, 5))
            for i in range(n):
                T[y, (x + i) % 16] = max(3, min(5, T[y, (x + i) % 16] + (1 if rng.random() < .5 else -1)))
    col = {}
    frost = hexc("#eaf6ff")
    # frost ferns: a short diagonal stroke growing up and to the right from a seam, each with a side twig, different lengths
    for (x, y, n) in ((2, 6, 4), (10, 7, 3), (6, 14, 4), (13, 15, 3)):
        for i in range(n):
            col[((x + i) % 16, (y - i) % 16)] = (frost, .75 - .1 * i)
        col[((x + 1) % 16, (y - 2) % 16)] = (frost, .5)
        col[((x + 3) % 16, (y - 1) % 16)] = (frost, .45)
    for x in range(4, 11):
        col[(x, 8)] = (frost, .4)
    return L.to_img(edge(T), rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- arcanum_court_metal
RUNES = (("x.x", "x.x", "xxx", "x.x", "x.x"), ("xxx", "..x", ".x.", "x..", "xxx"), (".x.", "xxx", ".x.", ".x.", "xxx"), ("xx.", "x.x", "xx.", "x.x", "xx."))


def arcanum_court_metal():
    rng = np.random.default_rng(1613)
    rp = L.ramp("#d4b04e", k=1.05, warm=1.1)
    T = sheen(rng, 5, hi=4, lo=12, slope=1, speck=.04, hw=4, lw=3, glint=False)
    # engraved rules: a dark line over a lit one, above and below the band
    for (y, a) in ((3, 2), (4, 6), (11, 2), (12, 6)):
        T[y, :] = a
    col = {}
    teal = hexc("#3fc8a8")
    for r, rune in enumerate(RUNES):
        for j, row in enumerate(rune):
            for i, ch in enumerate(row):
                if ch == "x":
                    T[5 + j, r * 4 + i] = 2
                    col[(r * 4 + i, 5 + j)] = (teal, .85)
    for r, rune in enumerate(RUNES):
        for j, row in enumerate(rune):
            for i, ch in enumerate(row):
                if ch == "x" and (j + 1 >= 5 or rune[j + 1][i] != "x") and 5 + j + 1 <= 10:
                    if (r * 4 + i, 5 + j + 1) not in col:
                        T[5 + j + 1, r * 4 + i] = 6
    return L.to_img(edge(T), rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- gehenite_block
def walk(rng, x, y, n, dx, dy):
    pts = [(x, y)]
    for _ in range(n):
        if rng.random() < .55:
            x += dx
        else:
            y += dy
        pts.append((x % 16, y % 16))
    return pts


def gehenite_block():
    rng = np.random.default_rng(1614)
    rp = L.ramp("#6a4c8c", k=1.05, cool=1.2, warm=.6)
    T = sheen(rng, 4, hi=5, lo=12, slope=1, speck=.1, hw=6, lw=4, glint=False)
    col = {}
    ember, hot = hexc("#e04a44"), hexc("#ffb060")
    cracks = [walk(rng, 2, 1, 15, 1, 1)]
    for pts in cracks:
        for i, (x, y) in enumerate(pts):
            T[y, x] = 1
            col[(x, y)] = (ember, .9 if i % 4 else .55)
            if i % 6 == 3:
                col[(x, y)] = (hot, .8)
        for (x, y) in pts:
            if (x, (y + 1) % 16) not in col and T[(y + 1) % 16, x] != 1:
                T[(y + 1) % 16, x] = min(6, T[(y + 1) % 16, x] + 1)
    return L.to_img(edge(T), rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- moonsteel_block
def moonsteel_block():
    rng = np.random.default_rng(1615)
    rp = L.ramp("#5588b8", k=1.0, cool=1.1, warm=.4)
    T = sheen(rng, 4, hi=4, lo=11, slope=1, speck=.07, hw=5, lw=4)
    col = {}
    star = hexc("#eaffff")
    for (x, y) in ((4, 4), (12, 11)):
        col[(x, y)] = (star, .95)
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            col[((x + dx) % 16, (y + dy) % 16)] = (star, .38)
    return L.to_img(edge(T), rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- vermilion_block
def vermilion_block():
    """Polished cinnabar: a smooth diagonal sheen like copper's, cut by three straight crystal faces (a hairline dark crease, a lit lip beside it) that
    change the tone of the sheet by one step across the crease, so it reads as a polished mineral and not as cobbles."""
    rng = np.random.default_rng(1616)
    rp = L.ramp("#cc4a2a", k=1.35, warm=1.3)
    T = sheen(rng, 4, hi=4, lo=11, slope=1, speck=.0, hw=6, lw=5)
    # crystal faces: each crease is a straight run (steep, shallow, vertical); across it the sheet is one tone lighter on one side
    for (x0, y0, dx, dy, n) in ((2, 1, 1, 2, 7), (9, 6, 2, 1, 7), (13, 0, 0, 1, 9)):
        for i in range(n):
            x, y = (x0 + dx * i) % 16, (y0 + dy * i) % 16
            T[y, x] = 3
            T[y, (x + 1) % 16] = min(6, T[y, (x + 1) % 16] + 1)
    return L.to_img(edge(T), rp)


# ---------------------------------------------------------------------------------------------------------------------------------- silver_block
def silver_block():
    rng = np.random.default_rng(1617)
    rp = L.ramp("#c4ccdc", k=.9, cool=1.1, warm=.3)
    flute = (5, 4, 4, 3)
    T = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            T[y, x] = flute[x % 4]
    # a soft diagonal sheen over the flutes, and a tone lost in a few runs
    d = diag(16, 1)
    T[(d >= 4) & (d < 8)] = np.minimum(6, T[(d >= 4) & (d < 8)] + 1)
    for (x, y, n) in ((1, 2, 3), (6, 9, 4), (10, 4, 3), (13, 11, 3)):
        for i in range(n):
            T[(y + i) % 16, x] = max(2, T[(y + i) % 16, x] - 1)
    return L.to_img(edge(T), rp)


# ---------------------------------------------------------------------------------------------------------------------------------- decor_gold
def decor_gold():
    rng = np.random.default_rng(1618)
    rp = L.ramp("#f2c85a", k=.95, warm=1.1)
    T = sheen(rng, 5, hi=3, lo=11, slope=-1, speck=.05, hw=5, lw=3, glint=False)
    for y in range(16):
        for x in range(16):
            a, b = (x + y) % 8, (x - y) % 8
            if a == 0 or b == 0:
                T[y, x] = 4                    # engraved line, one tone under the sheet
    return L.to_img(edge(T), rp)


# ---------------------------------------------------------------------------------------------------------------------------------- decor_brass
def decor_brass():
    rng = np.random.default_rng(1619)
    rp = L.ramp("#d0a84c", k=1.0, warm=1.1)
    T = sheen(rng, 5, hi=5, lo=12, slope=1, speck=.05, hw=5, lw=4, glint=False)
    for y0 in (0, 8):
        T[y0] = 5
        T[y0 + 7] = 3
    # rivets: under each seam every 4 px, a dome (lit pixel over a shaded one), offset by 2 on the second seam
    for y0, o in ((0, 1), (8, 3)):
        for x in range(o, 16, 4):
            T[y0 + 1, x] = 6
            T[y0 + 2, x] = 3
    return L.to_img(edge(T), rp)


# ---------------------------------------------------------------------------------------------------------------------------------- decor_silver
def decor_silver():
    rng = np.random.default_rng(1620)
    rp = L.ramp("#b8c4d8", k=.95, cool=1.1, warm=.2)
    T = sheen(rng, 4, hi=3, lo=10, slope=-1, speck=.07, hw=5, lw=4)
    return L.to_img(edge(T), rp)


# ---------------------------------------------------------------------------------------------------------------------------------- decor_blackiron
def decor_blackiron():
    rng = np.random.default_rng(1621)
    rp = L.ramp("#565a70", k=1.3, cool=1.3, warm=.5)
    T = np.full((16, 16), 3)
    for cy in range(2):
        for cx in range(2):
            horiz = (cx + cy) % 2 == 0
            x0, y0 = cx * 8 + 1, cy * 8 + 1
            w, h = (5, 2) if horiz else (2, 5)
            for j in range(h):
                for i in range(w):
                    T[(y0 + j) % 16, (x0 + i) % 16] = 5 if (j == 0 or i == 0) else 4
            for j in range(h):
                T[(y0 + j) % 16, (x0 + w) % 16] = 2
            for i in range(w):
                T[(y0 + h) % 16, (x0 + i) % 16] = 2
            T[y0 % 16, x0 % 16] = 6
    for _ in range(12):
        x, y = int(rng.integers(0, 16)), int(rng.integers(0, 16))
        if T[y, x] == 3:
            T[y, x] = 4
    return L.to_img(T, rp)


# ---------------------------------------------------------------------------------------------------------------------------------- salon_copper
def salon_copper():
    rng = np.random.default_rng(1622)
    rp = L.ramp("#d4743f", k=1.1, warm=1.2)
    T = sheen(rng, 4, hi=3, lo=10, slope=1, speck=.07, hw=5, lw=4)
    col = {}
    verd = hexc("#4aa88c")
    for (x, n) in ((2, 4), (3, 2), (7, 6), (8, 3), (12, 5), (13, 2)):
        for i in range(n):
            col[((x + (1 if i == 3 else 0)) % 16, i)] = (verd, .78 - .13 * i)
    return L.to_img(edge(T), rp, col)


# ---------------------------------------------------------------------------------------------------------------------------------- hemomancy_gold
def hemomancy_gold():
    rng = np.random.default_rng(1623)
    rp = L.ramp("#f0b83c", k=1.1, warm=1.2)
    T = sheen(rng, 4, hi=9, lo=3, slope=-1, speck=.06, hw=4, lw=3)
    col = {}
    red = hexc("#b01830")
    # two drops of blood dried on the gold: a stain one pixel wide and two to three long, a darker pixel at the foot
    for (x, y, n) in ((4, 3, 3), (11, 9, 2)):
        for i in range(n):
            col[(x, y + i)] = (red, .8 - .15 * i)
        col[(x, y + n)] = (hexc("#701020"), .75)
    return L.to_img(edge(T), rp, col)


BUILD = {"hemomancy_gold": hemomancy_gold, "dawn_court_metal": dawn_court_metal, "frost_court_metal": frost_court_metal, "arcanum_court_metal": arcanum_court_metal,
         "gehenite_block": gehenite_block, "moonsteel_block": moonsteel_block, "vermilion_block": vermilion_block, "silver_block": silver_block,
         "decor_gold": decor_gold, "decor_brass": decor_brass, "decor_silver": decor_silver, "decor_blackiron": decor_blackiron, "salon_copper": salon_copper}

if __name__ == "__main__":
    L.cli(BUILD)
