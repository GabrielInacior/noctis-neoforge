"""Labelled comparison sheets: ours before (a git revision), ours after (working tree), vanilla (the dev jar), at 1:1 and zoomed.

    python tools/tex_sheet.py OUT.png --title "Ghostwood" --before-rev 6ec4f0af --rows "planks=ghostwood_planks|oak_planks|spruce_planks" ...

Each --rows spec is `label=ours_name|vanilla_name|vanilla_name`.  Per row the sheet shows BEFORE and AFTER at 8x, the vanilla references
at 8x, then a 1x strip (the real in-game size, 4 tiles) and a 3x2 wall at 3x.  Transparent pixels are drawn over the inventory grey.
"""
import argparse
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as M

ROOT = M.ROOT
REL = "src/main/resources/assets/noctis/textures/block/"
BG = (139, 139, 139)


def before(rev, name):
    r = subprocess.run(["git", "show", f"{rev}:{REL}{name}.png"], cwd=ROOT, capture_output=True)
    if r.returncode:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert("RGBA").crop((0, 0, 16, 16))


def after(name, src=None):
    p = Path(src or M.OURS) / f"{name}.png"
    return Image.open(p).convert("RGBA").crop((0, 0, 16, 16)) if p.exists() else None


_van = None


def vanilla(name):
    global _van
    if _van is None:
        import zipfile
        _van = zipfile.ZipFile(M.vanilla_jar())
    try:
        return Image.open(io.BytesIO(_van.read(f"assets/minecraft/textures/block/{name}.png"))).convert("RGBA").crop((0, 0, 16, 16))
    except KeyError:
        return None


def flat(im, scale, tile=1):
    t = Image.new("RGBA", (16 * tile, 16 * tile), BG + (255,))
    for j in range(tile):
        for i in range(tile):
            t.alpha_composite(im, (16 * i, 16 * j))
    return t.resize((16 * tile * scale, 16 * tile * scale), Image.NEAREST).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--before-rev", default="HEAD")
    ap.add_argument("--src", help="ours from this directory instead of the block texture folder")
    ap.add_argument("--rows", nargs="+", required=True)
    ap.add_argument("--scale", type=int, default=6)
    a = ap.parse_args()
    S = a.scale
    cells = []
    for spec in a.rows:
        label, rest = spec.split("=", 1)
        names = rest.split("|")
        ours, *vans = names
        cells.append((label, ours, vans))
    nv = max(len(v) for _, _, v in cells)
    pad = 6
    cw = 16 * S + pad
    labw = 0
    wall = 16 * 3 * 2
    # columns: BEFORE, AFTER, vanilla..., then 1x strip (4 tiles = 64 px) x3 scale, wall
    ncols = 2 + nv
    W = ncols * cw + 16 * 4 * 3 + pad * 2 + 16 * 2 * 3 * 1 + 30
    rowh = 16 * S + 24
    H = 30 + rowh * len(cells)
    img = Image.new("RGB", (W, H), (40, 40, 44))
    d = ImageDraw.Draw(img)
    d.text((6, 4), a.title, fill=(255, 255, 255))
    heads = ["BEFORE", "AFTER"] + [f"vanilla" for _ in range(nv)] + ["after 1x x4", "wall"]
    for i, h in enumerate(heads[:ncols]):
        d.text((pad + i * cw, 16), h, fill=(200, 200, 120))
    x1 = ncols * cw
    d.text((x1, 16), "after 3x", fill=(200, 200, 120))
    d.text((x1 + 16 * 4 * 3 + pad, 16), "before 3x", fill=(200, 200, 120))
    y = 30
    for label, ours, vans in cells:
        b = before(a.before_rev, ours)
        n = after(ours, a.src)
        d.text((pad, y), f"{label}  {ours}", fill=(255, 255, 255))
        yy = y + 11
        for i, im in enumerate([b, n]):
            if im is not None:
                img.paste(flat(im, S), (pad + i * cw, yy))
        for i, vn in enumerate(vans):
            im = vanilla(vn)
            if im is not None:
                img.paste(flat(im, S), (pad + (2 + i) * cw, yy))
                d.text((pad + (2 + i) * cw, y), vn[:22], fill=(180, 180, 180))
        if n is not None:
            img.paste(flat(n, 3, 4), (x1, yy))
        if b is not None:
            img.paste(flat(b, 3, 4), (x1 + 16 * 4 * 3 + pad, yy))
        y += rowh
    img.save(a.out)


if __name__ == "__main__":
    main()
