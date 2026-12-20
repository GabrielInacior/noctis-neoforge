"""Round sixteen soft faces and a bench stone (20/12/2026): faces that were frames of tiles and now run across the block edge.

    salon_ashen_carpet   ash tweed: a herringbone twill of dull grey thread on charcoal, bands of 4 rows turning left and right (was square rings: a frame per 8 px)
    decor_violet         tufted violet velvet: a diamond quilt every 8 px with a button at each crossing and the sheen of the folds (was purple tiles in plaques)
    alchemists_bench_stone  polished slate: three soft tones in broad clouds and a hairline scratch, no slab joints (was four faint slabs with a bevelled edge)

    python tools/tex16_soft.py [--out DIR] [name ...]

Run AFTER tex14_cloth.py, decor.py and alchemy.py (same names, this wins).  Deterministic.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex14_cloth as C
import tex15_stone as S15
import tex12_kit as K
import tex16_lib as L


def ashen_carpet():
    c = C.Cloth("salon_ashen_carpet", "#46413b", "#948b7c")
    XS, YS = C.XS, C.YS
    band = (YS // 4) % 2
    d = np.where(band == 0, (XS + YS % 4), (XS - YS % 4)) % 8
    c.put(d < 3, c.th * .86)
    c.put(d == 0, c.lit * .9)
    c.put(d == 2, c.dk)
    return L.np.dstack([c.out(), np.full((16, 16), 255, np.uint8)]) if c.out().shape[2] == 3 else c.out()


def decor_violet():
    rp = L.ramp("#7a3fb0", k=1.15, cool=1.2, warm=.8)
    rng = np.random.default_rng(1631)
    T = np.full((16, 16), 4)
    y, x = np.mgrid[0:16, 0:16]
    # quilt diamonds: distance to the nearest diamond lattice line (period 8); the fold is dark, its upper left slope lit
    a, b = (x + y) % 8, (x - y) % 8
    fold = (a == 0) | (b == 0)
    T[fold] = 2
    T[((a == 1) | (b == 1)) & ~fold] = 5
    # buttons at the crossings (every 8 px, offset so they sit on the lattice nodes)
    for by in (0, 8):
        for bx in (0, 8):
            T[by, bx] = 1
            T[(by + 1) % 16, bx] = 6 if False else T[(by + 1) % 16, bx]
            T[by, (bx + 1) % 16] = 6
    for _ in range(26):
        px, py = int(rng.integers(0, 16)), int(rng.integers(0, 16))
        if T[py, px] == 4:
            T[py, px] = 3 if rng.random() < .5 else 5
    return L.to_img(T, rp)


def bench_stone():
    pal = K.ramp("#a4aebe", "#505a6c", "#e4ecf8", .9 * K.KB)
    f = S15.noise(211, 2) * .7 + S15.noise(212, 4) * .3
    T = S15.quant(f, [.25, .6, .88]) + 2
    img = S15.rgb(pal, T)
    for (x, y) in ((3, 11), (4, 11), (5, 12), (6, 12), (7, 13), (8, 13), (9, 14)):
        img[y, x] = pal[1]
    img[12, 3] = pal[5]
    img[13, 6] = pal[5]
    return L.np.dstack([S15.finish(img), np.full((16, 16), 255, np.uint8)])


BUILD = {"salon_ashen_carpet": ashen_carpet, "decor_violet": decor_violet, "alchemists_bench_stone": bench_stone}

if __name__ == "__main__":
    L.cli(BUILD)
