"""Flesh and bone, round six (19/12/2026): the full-face faces that failed the comparative for being too noisy or too flat.

Vanilla's bone block side is four near tones (luminance steps of 2 to 4) in vertical bands, netherrack a handful of dark red clusters; both read as
material because the clusters are coherent and few.  Two moves, each keeping the face's own design and colours:

    soften  (too many tones, speckle: tones+ ramp+ span+ contr+)  the face is cut to k luminance levels, each level takes the mean colour of its
            pixels, and a pixel without a same-level 4-neighbour takes the commonest neighbour level (clusters only, no single pixels)
    grain   (too flat: tones- span- contr- hue-)                  a three level Markov mottle, longer along the row than down the column, with a
            cool shadow and a warm light, the way tex5_grain.py does it for stone

Sources are kept in tools/tex6_src/flesh/ so the run is repeatable.   python tools/tex6_flesh.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SRC = Path(__file__).with_name("tex6_src") / "flesh"
# name -> ("soften", levels, passes) or ("grain", step, jh, jv)
FACES = {
    "gore_flesh": ("soften", 6, 2), "gore_bone": ("soften", 7, 2), "gore_bone_charred": ("soften", 7, 2),
    "bone_mass": ("grain", .10, 1.1, 2.2), "bone_mass_top": ("grain", .10, 1.4, 1.0), "sinew_block_top": ("grain", .12, 2.0, .9),
}


def source(name):
    SRC.mkdir(parents=True, exist_ok=True)
    f = SRC / f"{name}.png"
    if not f.exists():
        Image.open(BLOCK / f"{name}.png").save(f)
    return np.asarray(Image.open(f).convert("RGB")).astype(float)


def lum(a):
    return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def soften(a, k, passes):
    L = lum(a)
    cuts = np.quantile(L, np.linspace(0, 1, k + 1)[1:-1])
    lv = np.digitize(L, cuts)
    for _ in range(passes):
        out = lv.copy()
        for y in range(16):
            for x in range(16):
                ns = [lv[(y + dy) % 16, (x + dx) % 16] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if lv[y, x] not in ns:
                    out[y, x] = max(set(ns), key=ns.count)
        lv = out
    res = np.zeros_like(a)
    for i in range(k):
        m = lv == i
        if m.any():
            res[m] = a[m].mean(axis=0)
    return res


def grain(a, step, jh, jv, seed):
    f = P.paint_fast([.28, .44, .28], jh, jv, seed, temp=1.5)
    amt = (np.arange(3) - 1.0)[f] * step * 1.6
    L = a.mean(axis=2, keepdims=True) / 255.0
    k = np.clip(0.6 + L * 0.6, 0.6, 1.15)
    out = a * (1 + amt[..., None] * k)
    out[..., 2] *= (1 - amt * 0.18)
    out[..., 0] *= (1 + amt * 0.10)
    return out


def build(name):
    kind, *p = FACES[name]
    a = source(name)
    out = soften(a, *p) if kind == "soften" else grain(a, *p, seed=sum(map(ord, name)) * 13 + 7)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def write_all(out, names=None):
    for n in names or FACES:
        Image.fromarray(build(n)).save(out / f"{n}.png")


SPECS = {n: (lambda n=n: (build(n), None)) for n in FACES}

if __name__ == "__main__":
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    write_all(out, a or None)
