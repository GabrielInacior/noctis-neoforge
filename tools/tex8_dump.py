"""Round eight helper: print an item icon as a grid of tone digits (0 darkest ... 9 lightest by luminance, '.' empty) plus the palette with hex values.

    python tools/tex8_dump.py v:iron_nugget o:silver_nugget ...      v: vanilla item, o: ours (textures/item), bv:/bo: block faces
"""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_sheet as S

ROOT = Path(__file__).resolve().parents[1]


def get(spec):
    z = S.jar()
    kind, _, n = spec.partition(":")
    if kind == "v":
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/item/{n}.png"))).convert("RGBA").crop((0, 0, 16, 16))
    if kind == "bv":
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{n}.png"))).convert("RGBA").crop((0, 0, 16, 16))
    if kind == "bo":
        return Image.open(ROOT / f"src/main/resources/assets/noctis/textures/block/{n}.png").convert("RGBA").crop((0, 0, 16, 16))
    return Image.open(ROOT / f"src/main/resources/assets/noctis/textures/item/{n}.png").convert("RGBA").crop((0, 0, 16, 16))


def dump(spec):
    a = np.asarray(get(spec))
    L = a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114
    op = a[..., 3] > 127
    print(spec, "area", int(op.sum()))
    print("    " + "".join(f"{x % 10}" for x in range(16)))
    for y in range(16):
        print(f"{y:2}  " + "".join("." if not op[y, x] else str(min(9, int(L[y, x] / 25.6))) for x in range(16)))


if __name__ == "__main__":
    for s in sys.argv[1:]:
        dump(s)
