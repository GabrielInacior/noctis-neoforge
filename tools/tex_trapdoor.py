"""Trapdoors (texture round three, 19/12/2026): a framed panel instead of a flat sheet.

The eight wood trapdoors were the planks with a few holes and one tone.  Vanilla trapdoors are a bevelled frame around boards.  Here the
holes (the alpha mask each wood already has from tools/wood_art.py: its own silhouette) are kept, and the body is rebuilt: a dark outer
rim, a lit frame on the top and left, a shaded frame on the bottom and right, boards inside the frame (a horizontal-run sampler),
nail heads at the four corners, and a lip around each hole (lit on the side the light reaches, dark on the other).  The tones are the wood's own planks ramp
(read from `<wood>_planks.png`), so every wood keeps its hue slide.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
WOODS = "ghostwood thornwood mournwood bonewood dunecypress frostpine glasswillow cinderwood".split()


def lum(c):
    return c[0] * .299 + c[1] * .587 + c[2] * .114


def ramp_of(wood, n=6):
    a = np.asarray(Image.open(BLOCK / f"{wood}_planks.png").convert("RGB"))
    cols, cnt = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    cols = [tuple(int(v) for v in c) for c, k in zip(cols, cnt) if k >= 3]
    cols.sort(key=lum)
    if len(cols) > n:
        idx = np.linspace(0, len(cols) - 1, n).round().astype(int)
        cols = [cols[i] for i in idx]
    while len(cols) < n:
        cols.append(tuple(min(255, int(v * 1.1) + 4) for v in cols[-1]))
    return cols


def mask_of(wood):
    import wood_art
    res = wood_art.SPECS[f"{wood}_trapdoor"]()
    arr = np.asarray(res[0] if isinstance(res, tuple) else res)
    return arr[..., 3] < 255 if arr.shape[2] == 4 else np.zeros((16, 16), bool)


def make(wood, seed=None):
    hole = mask_of(wood)
    n = 6
    seed = seed if seed is not None else sum(map(ord, wood))
    tgt = np.zeros((16, 16))
    fx = {}
    for y in range(16):
        for x in range(16):
            b = min(x, y, 15 - x, 15 - y)
            lit = (x < y) if x != y else True  # upper-left half is lit
            if b == 0:
                fx[(x, y)] = 1
            elif b == 1:
                fx[(x, y)] = 4 if (x <= 1 or y <= 1) else 2
            elif b == 2:
                tgt[y, x] = 3.4 if (x == 2 or y == 2) else 2.6
            else:
                tgt[y, x] = 3.0
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        fx[(x, y)] = 5 if (x == 2 and y == 2) else 1
    k = P.paint_fast(n, 1.7, .35, seed, temp=1.0, bias=P.target_bias(tgt, 1.8, n), fixed=fx)
    rgb = P.colour(k, ramp_of(wood))
    out = np.concatenate([rgb, np.full((16, 16, 1), 255, np.uint8)], axis=2)
    for y in range(16):
        for x in range(16):
            if hole[y, x]:
                out[y, x, 3] = 0
                continue
            up, dn, lf, rt = hole[(y - 1) % 16, x], hole[(y + 1) % 16, x], hole[y, (x - 1) % 16], hole[y, (x + 1) % 16]
            if (dn or rt) and not (up or lf):
                out[y, x, :3] = P.hexrgb("#000000") if False else np.asarray(ramp_of(wood)[1], np.uint8)
            elif (up or lf) and not (dn or rt):
                out[y, x, :3] = np.asarray(ramp_of(wood)[4], np.uint8)
    return out


SPECS = {f"{w}_trapdoor": (lambda w=w: make(w)) for w in WOODS}
