"""Same-mask audit (round ten): finds item icons whose alpha silhouette is (nearly) another icon's, i.e. one frame in two palettes.

    python tools/mask_audit.py [--iou 0.92] [--min 20] [--glob PATTERN] [--all]

Two icons are twins when the intersection over union of their alpha masks is at least --iou.  Prints the groups (connected components of the twin graph).
Exact twins (IoU 1.0) are always listed.  Icons with fewer than --min opaque pixels are skipped.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "src/main/resources/assets/noctis/textures/item"


def load(glob="*.png"):
    out = {}
    for p in sorted(TEX.glob(glob)):
        im = Image.open(p).convert("RGBA")
        if im.size != (16, 16):
            continue
        out[p.stem] = np.array(im)[:, :, 3] > 40
    return out


def groups(masks, thr, mn):
    names = [n for n, m in masks.items() if m.sum() >= mn]
    par = {n: n for n in names}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    best = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ma, mb = masks[a], masks[b]
            u = (ma | mb).sum()
            iou = (ma & mb).sum() / u if u else 0
            if iou >= thr:
                par[f(a)] = f(b)
                best[(a, b)] = iou
    comp = {}
    for n in names:
        comp.setdefault(f(n), []).append(n)
    return [sorted(v) for v in comp.values() if len(v) > 1], best


if __name__ == "__main__" and "--families" not in sys.argv:
    a = sys.argv[1:]
    thr = float(a[a.index("--iou") + 1]) if "--iou" in a else 0.92
    mn = int(a[a.index("--min") + 1]) if "--min" in a else 20
    glob = a[a.index("--glob") + 1] if "--glob" in a else "*.png"
    g, best = groups(load(glob), thr, mn)
    g.sort(key=lambda v: (-len(v), v[0]))
    print(f"{len(g)} twin groups at IoU >= {thr}, {sum(len(v) for v in g)} icons")
    for v in g:
        lo = min((best.get((x, y)) or best.get((y, x)) or 1) for x in v for y in v if x < y)
        print(f"[{len(v)}] min-pair-IoU~{lo:.2f}: " + ", ".join(v))


def distinct_by_family(masks, thr=0.92):
    """Per slot-and-tier (13 lines side by side) and per line (5 tiers side by side): members and how many different silhouettes (greedy, IoU < thr)."""
    import re
    rx = re.compile(r"^(initiate_|ascendant_|exalted_|eternal_)?(\w+?)_(helmet|chestplate|leggings|boots|blade)$")
    fam = {}
    for n in masks:
        k = rx.match(n)
        if k:
            fam.setdefault(("across lines", k.group(3), (k.group(1) or "adept_")[:-1]), []).append(n)
            fam.setdefault(("across tiers", k.group(3), k.group(2)), []).append(n)
    out = []
    for k in sorted(fam):
        reps = []
        for n in fam[k]:
            if not any((masks[n] & masks[r]).sum() / (masks[n] | masks[r]).sum() >= thr for r in reps):
                reps.append(n)
        out.append((k, len(fam[k]), len(reps)))
    return out


if "--families" in sys.argv:
    for k, n, d in distinct_by_family(load()):
        print(f"{k[0]:13s} {k[1]:10s} {k[2]:11s} {n} icons, {d} silhouettes")
