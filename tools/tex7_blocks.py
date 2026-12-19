"""Block faces, round seven (19/12/2026): drawn by hand, next to vanilla.

crypt_stone: the old face was flat stone bricks with heavy near-black mortar and almost no shading (owner: "bad by eye").  Vanilla's stone_bricks is two
courses of two bricks, each brick a lit top and left edge, a darker bottom and right edge, a body of two or three close tones in coherent clusters, a
chip or a crack here and there, mortar that is a plain darker step of the stone (not black).  This face is that construction in the crypt's cold violet
grey: courses of eight rows offset by half a brick, a body grained by a three-level Markov field, a one-pixel bevel on every brick, two hairline cracks and
four chips, mortar one step darker than the shade edge.  crypt_slab (plain dressed stone for the lids) keeps its own bevelled grain; it is measured against
plain stone.

    python tools/tex7_blocks.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def bricks(body, lit, shade, mortar, cracks=(), chips=(), seed=1, courses=2, joints=((7, 15), (3, 11)), grain=.05, hl=None):
    """body: three tones (dark, mid, light); lit and shade the bevel tones; mortar the joint tone; cracks [(x,y),...] drawn in the shade tone;
    chips [(x, y, 'l' or 'd')]."""
    a = np.zeros((16, 16, 3))
    f = P.paint_fast([.3, .42, .28], 1.1, 0.8, seed, temp=1.6)  # coherent clusters, a little longer along the course
    bt = [hexrgb(c) for c in body]
    h = 16 // courses
    for y in range(16):
        for x in range(16):
            a[y, x] = bt[f[y, x]]
    for ci in range(courses):
        y0, y1 = ci * h, ci * h + h - 1  # the last row of a course is mortar
        jx = joints[ci % len(joints)]
        for y in range(y0, y1 + 1):
            for x in range(16):
                if y == y1 or x in jx:
                    a[y, x] = hexrgb(mortar)
        # bevel of each brick: lit top row and left column, shaded bottom row and right column
        xs = sorted(set([-1] + [j for j in jx]))
        edges = []
        prev = jx[-1] - 16
        for j in sorted(jx):
            edges.append((prev + 1, j - 1))
            prev = j
        for (xa, xb) in edges:
            for x in range(xa, xb + 1):
                xx = x % 16
                if y0 < y1:
                    a[y0, xx] = hexrgb(lit)
                    a[y1 - 1, xx] = hexrgb(shade)
            for y in range(y0, y1):
                a[y, xa % 16] = hexrgb(lit) if y > y0 else hexrgb(lit)
                a[y, xb % 16] = hexrgb(shade)
            a[y0, xa % 16] = hexrgb(hl or lit) * 1.0
            a[y1 - 1, xb % 16] = hexrgb(shade) * .85
    for (x, y) in cracks:
        if 0 <= x < 15 and 0 <= y < 15:
            a[y, x] = hexrgb(shade) * .8
    for (x, y, k) in chips:
        x, y = min(max(x, 1), 14), min(max(y, 1), 14)
        a[y, x] = hexrgb(lit) * 1.12 if k == "l" else hexrgb(shade) * .8
    return np.clip(np.rint(a), 0, 255).astype(np.uint8)


def crypt_stone():
    return bricks(["#5c5866", "#625e6c", "#68647a"], "#726d80", "#504c5c", "#46424f",
                  cracks=[(10, 2), (11, 3), (11, 4), (12, 5), (4, 10), (5, 11), (5, 12), (6, 13)],
                  chips=[(2, 5, "d"), (13, 1, "l"), (14, 13, "d")], seed=41, hl="#7c7690")


SRC = Path(__file__).with_name("tex7_src")


def crypt_slab():
    """Dressed stone for lids and plinths: the old fine grain (kept in tex7_src) with a three-level mottle added, longer along the row, cool shadow, warm light."""
    SRC.mkdir(exist_ok=True)
    f = SRC / "crypt_slab.png"
    if not f.exists():
        Image.open(BLOCK / "crypt_slab.png").save(f)
    a = np.asarray(Image.open(f).convert("RGB")).astype(float)
    m = P.paint_fast([.3, .4, .3], 2.0, 1.4, 77, temp=1.5)
    amt = (np.arange(3) - 1.0)[m] * .11
    out = a * (1 + amt[..., None])
    out[..., 2] *= 1 - amt * .12
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


FACES = {"crypt_stone": crypt_stone, "crypt_slab": crypt_slab}

SPECS = {n: (lambda f=f: (f(), None)) for n, f in FACES.items()}

if __name__ == "__main__":
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n, f in FACES.items():
        if not a or n in a:
            Image.fromarray(f()).save(out / f"{n}.png")
