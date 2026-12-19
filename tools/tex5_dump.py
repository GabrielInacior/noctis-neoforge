"""Prints a texture as a letter grid with a legend (round five helper): python tools/tex5_dump.py vanilla:bone_block_side | block:bone_mass | item:foo"""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as TM

ROOT = Path(__file__).resolve().parents[1]
for spec in sys.argv[1:]:
    src, _, n = spec.partition(":")
    if src == "vanilla":
        z = zipfile.ZipFile(TM.vanilla_jar())
        kind = "item" if n.endswith(("_helmet", "_sword", "_ingot", "_boots", "_chestplate", "_leggings", "_pickaxe", "_axe", "bow", "book", "potion", "sherd", "template")) else "block"
        im = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{kind}/{n}.png")))
    else:
        im = Image.open(ROOT / f"src/main/resources/assets/noctis/textures/{src}/{n}.png")
    a = np.asarray(im.convert("RGBA"))[:16]
    cols = {}
    print(spec)
    for y in range(16):
        r = ""
        for x in range(16):
            if a[y, x, 3] < 128:
                r += "."
                continue
            c = tuple(int(v) for v in a[y, x, :3])
            if c not in cols:
                cols[c] = (chr(65 + len(cols)) if len(cols) < 26 else chr(97 + len(cols) - 26))
            r += cols[c]
        print(r)
    print(" ".join(f"{k}=#{c[0]:02x}{c[1]:02x}{c[2]:02x}" for c, k in cols.items()))
