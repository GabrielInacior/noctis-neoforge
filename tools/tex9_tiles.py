"""Frost tiles, round nine (19/12/2026).  Run after finish_lamps.py.

The round-eight tiles were four flat bevelled squares: no mortar, no grain, no frost.  They are now four glazed ice-slate tiles with a dark 1 px
grout cross, a lit top-left bevel and shaded bottom-right bevel, a different tone per tile, fine grain, and frost: rime crystals creeping in
from the grout and bright flecks, so they read as frozen paving next to stone_bricks.

    python tools/tex9_tiles.py [--out DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def h(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


GROUT = h("#1e2c3e")
RAMP = [h(c) for c in ("#34506c", "#476a8c", "#5c82a4", "#7aa2c2", "#9cc2de", "#c8e2f2", "#f2faff")]


def hsh(x, y, s=0):
    n = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) % 100 / 100.0


def frost_tiles():
    img = np.zeros((16, 16, 3))
    tone = {(0, 0): 2, (0, 1): 1, (1, 0): 1, (1, 1): 2}
    for ty in (0, 1):
        for tx in (0, 1):
            x0, y0 = tx * 8, ty * 8
            base = tone[(ty, tx)]
            for y in range(8):
                for x in range(8):
                    g = hsh(x + x0, y + y0, 5)
                    t = base + (1 if g > .9 else (-1 if g < .1 else 0))
                    # tile body: grout on the top and left edge of each tile (one px), bevel inside it
                    if x == 0 or y == 0:
                        c = GROUT
                    elif x == 1 or y == 1:
                        c = RAMP[min(6, t + 1)]
                    elif x == 7 or y == 7:
                        c = RAMP[max(0, t - 1)]
                    else:
                        c = RAMP[max(0, min(6, t))]
                    img[y0 + y, x0 + x] = c
    # frost creeping in from the grout, different on every tile
    marks = [
        [(2, 2, 5), (3, 2, 4), (2, 3, 4)],
        [(11, 4, 5), (12, 4, 4), (12, 3, 4), (13, 2, 5)],
        [(3, 12, 4), (3, 11, 4), (4, 12, 5)],
        [(11, 11, 5), (12, 12, 5), (12, 11, 4)],
    ]
    for lst in marks:
        for x, y, k in lst:
            img[y, x] = RAMP[k]
    for x, y in ((12, 10), (12, 11), (13, 12)):
        img[y, x] = RAMP[0]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    frost_tiles().save(out / "frost_tiles.png")
