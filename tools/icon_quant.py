"""Palette discipline for generated icons (round four, 19/12/2026): merge near tones until an icon holds the number of colours a vanilla sprite does.

The comparative (tools/compare.py) found the 260 armour icons at 9 to 14 tones and 9 to 12 luminance steps where vanilla's armour has 6 to 7 tones
(`tones+` and `ramp+` on 35 of 65 chestplates, leggings and helmets).  The generators (gear_tiers.py and friends) paint a long ramp per material
and then a trim, an emblem and a glint on top; the sprite reads richer than vanilla's but not as vanilla.

    python tools/icon_quant.py [--limit N] [--dry] [pattern ...]

Merges the two closest colours (RGB distance weighted by the pixels they cover, so a one pixel glint is absorbed first and a body tone last)
until `limit` colours are left; a merged colour is the pixel-weighted mean, the pixel keeps its place, nothing moves.  Outline, silhouette, light
direction and emblem layout are therefore unchanged: only the number of steps.  Idempotent.  Run it after the generators of the armour
(gear_tiers.py): it is the last stage for the families it names.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
ARMOUR = r"_(helmet|chestplate|leggings|boots)$"


def quantise(a, limit):
    a = a.copy()
    op = a[..., 3] > 127
    cols, inv, cnt = np.unique(a[op][:, :3], axis=0, return_inverse=True, return_counts=True)
    cols = cols.astype(float)
    cnt = cnt.astype(float)
    groups = [[i] for i in range(len(cols))]
    cur = [cols[i].copy() for i in range(len(cols))]
    w = list(cnt)
    while len(cur) > limit:
        best = None
        for i in range(len(cur)):
            for j in range(i + 1, len(cur)):
                d = float(np.sum((cur[i] - cur[j]) ** 2)) * (w[i] * w[j]) / (w[i] + w[j])
                if best is None or d < best[0]:
                    best = (d, i, j)
        _, i, j = best
        cur[i] = (cur[i] * w[i] + cur[j] * w[j]) / (w[i] + w[j])
        w[i] += w[j]
        groups[i] += groups[j]
        del cur[j], w[j], groups[j]
    lut = {}
    for g, c in zip(groups, cur):
        for k in g:
            lut[k] = np.rint(c).astype(np.uint8)
    out = a[..., :3].reshape(-1, 3)
    idx = np.nonzero(op.ravel())[0]
    for n, p in enumerate(idx):
        out[p] = lut[int(inv.ravel()[n])]
    a[..., :3] = out.reshape(16, 16, 3)
    return a


def main():
    args = sys.argv[1:]
    limit = 8
    dry = "--dry" in args
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])
    pats = [x for x in args if not x.startswith("--") and not x.isdigit()] or [ARMOUR]
    n = 0
    for p in sorted(ITEM.glob("*.png")):
        if not any(re.search(r, p.stem) for r in pats) or p.stem.endswith("_s"):
            continue
        im = Image.open(p).convert("RGBA")
        if im.size != (16, 16):
            continue
        a = np.asarray(im)
        if len(np.unique(a[a[..., 3] > 127][:, :3], axis=0)) <= limit:
            continue
        q = quantise(a, limit)
        if not dry:
            Image.fromarray(q).save(p)
        n += 1
    print(f"icon_quant: {n} icons {'would change' if dry else 'changed'} (limit {limit} colours)")


if __name__ == "__main__":
    main()
