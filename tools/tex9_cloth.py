"""Rug corners and edges, round nine (19/12/2026): the pure black outside of a round rug becomes transparent.

salon_*_rug_corner and salon_*_rug_edge are quarter and half pieces of a round rug.  Their models already use the cutout render type, but the pixels outside
the circle were opaque black, so every corner laid a black square on the floor.  A flood fill from the border turns the connected pure black (0, 0, 0) into
alpha 0; black pixels enclosed by the pattern are left alone.

    python tools/tex9_cloth.py [--out DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def clear(im):
    a = np.asarray(im.convert("RGBA")).copy()
    black = (a[..., :3].sum(axis=2) == 0) & (a[..., 3] > 0)
    seen = np.zeros(black.shape, bool)
    stack = [(y, x) for y in range(16) for x in range(16) if (y in (0, 15) or x in (0, 15)) and black[y, x]]
    while stack:
        y, x = stack.pop()
        if seen[y, x] or not black[y, x]:
            continue
        seen[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= y + dy < 16 and 0 <= x + dx < 16:
                stack.append((y + dy, x + dx))
    a[seen] = (0, 0, 0, 0)
    return Image.fromarray(a, "RGBA"), int(seen.sum())


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(BLOCK.glob("salon_*_rug_corner.png")) + sorted(BLOCK.glob("salon_*_rug_edge.png")):
        im, k = clear(Image.open(p))
        if k:
            im.save(out / p.name)
            n += 1
    print(n, "rug textures cleared")
