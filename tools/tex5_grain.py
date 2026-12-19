"""Stone grain for flat faces (round five, 19/12/2026): keeps the design (blocks, bands, mortar) and gives every region the mottle vanilla stone has.

Vanilla stone, andesite and deepslate are 6 to 8 tones whose clusters run in short horizontal dashes; the faces below were drawn as flat cells with
a hairline joint (`tones-`, `span-`, `contr-` in the comparative).  Each region receives a Markov field of three luminance levels, longer along the row
than down the column, with a cool shadow and a warm light (vanilla's hue slides the same way).  Sources are kept in tools/tex5_src/stone/ so the run is repeatable.

    python tools/tex5_grain.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SRC = Path(__file__).with_name("tex5_src") / "stone"
# name -> (step per level, jh, jv[, absolute step in 0..255 units: dark faces need it, a ratio on near-black does nothing]): the flatter the original, the stronger the grain
FACES = {
    "abyssal_slate": (0.10, 1.2, .8, 8), "abyssal_slate_top": (0.10, 1.1, 1.0, 8), "catacomb_slate": (0.12, 1.3, .8), "spirestone": (0.10, 1.2, .8, 6),
    "polished_nightstone": (0.10, 1.1, .9, 7), "decor_gloomstone": (0.10, 1.2, .8), "decor_marble": (0.08, 1.0, .9), "decor_granite": (0.11, 1.0, .9),
    "mirrorstone": (0.07, 1.0, .9), "howl_stone_bottom": (0.12, 1.2, .8),
}


def source(name):
    SRC.mkdir(parents=True, exist_ok=True)
    f = SRC / f"{name}.png"
    if not f.exists():
        Image.open(BLOCK / f"{name}.png").save(f)
    return np.asarray(Image.open(f).convert("RGB")).astype(float)


def build(name):
    step, jh, jv, *ab = FACES[name]
    ab = ab[0] if ab else 0
    a = source(name)
    seed = sum(map(ord, name)) * 11 + 5
    f = P.paint_fast([.28, .44, .28], jh, jv, seed, temp=1.5)
    amt = (np.arange(3) - 1.0)[f] * step * 1.6
    L = a.mean(axis=2, keepdims=True) / 255.0
    k = np.clip(0.6 + L * 0.6, 0.6, 1.15)  # dark faces get a gentler swing, so a deep joint stays a joint
    out = a * (1 + amt[..., None] * k) + ((np.arange(3) - 1.0)[f] * ab * 1.5)[..., None]
    out[..., 2] *= (1 - amt * 0.18)  # shadow tones lean cool, light tones warm
    out[..., 0] *= (1 + amt * 0.10)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or FACES:
        Image.fromarray(build(n)).save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
