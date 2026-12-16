"""Pass 6 review sheets (epic 2): walls of our faces next to the closest vanilla block, tiled the same way.

    python tools/sheets6.py OUT.png ours[:vanilla] ours[:vanilla] ... [--src DIR] [--n 6] [--scale 3] [--cols 2] [--title TEXT]

Each cell: our NxN wall at SCALE, the vanilla wall at SCALE, then both as 1x thumbnails (what a player sees at a distance).
A name without ":vanilla" uses the VANILLA table of density_sheets.py or `stone`. `--src DIR` reads ours from a scratch folder
(`finish_blocks.py --out DIR`), default the resources. Faces with alpha are shown on inventory grey.
"""
import argparse
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
GREY = (139, 139, 139, 255)

try:
    from density_sheets import VANILLA
except Exception:  # pragma: no cover
    VANILLA = {}


def jar():
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    return zipfile.ZipFile(cands[-1])


# vanilla leaves are grey in the jar and tinted by the biome; a typical foliage tint makes them comparable with ours
TINT = {"oak_leaves": (72, 181, 24), "dark_oak_leaves": (72, 181, 24), "birch_leaves": (128, 167, 85), "spruce_leaves": (97, 153, 97),
        "jungle_leaves": (48, 187, 11), "grass_block_top": (121, 192, 90), "short_grass": (121, 192, 90), "mangrove_leaves": (145, 191, 57)}


def vanilla_tile(z, name):
    im = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{name}.png"))).convert("RGBA")
    im = im.crop((0, 0, 16, 16))
    if name in TINT:
        a = np.array(im).astype(float)
        a[..., :3] = a[..., :3] * np.array(TINT[name]) / 255
        im = Image.fromarray(a.astype(np.uint8))
    return im


def tile_of(path):
    return Image.open(path).convert("RGBA").crop((0, 0, 16, 16))


def wall(tile, n, scale, bgc=GREY):
    im = Image.new("RGBA", (16 * n, 16 * n))
    for y in range(n):
        for x in range(n):
            im.paste(tile, (16 * x, 16 * y))
    bg = Image.new("RGBA", im.size, bgc)
    bg.alpha_composite(im)
    return bg.resize((im.width * scale, im.height * scale), Image.NEAREST).convert("RGB")


def build(out, pairs, src, n=6, scale=3, cols=2, title=""):
    z = jar()
    pad = 6
    w = 16 * n * scale
    w1 = 16 * n
    cell_w = 2 * w + 3 * pad + w1 + 4
    cell_h = w + 20
    rows = (len(pairs) + cols - 1) // cols
    im = Image.new("RGB", (cols * cell_w + pad, rows * cell_h + pad + 14), (40, 40, 44))
    d = ImageDraw.Draw(im)
    if title:
        d.text((pad, 2), title, fill=(255, 255, 255))
    for i, (o, v) in enumerate(pairs):
        x0 = pad + (i % cols) * cell_w
        y0 = 14 + pad + (i // cols) * cell_h
        t = tile_of(src / f"{o}.png")
        vt = vanilla_tile(z, v)
        bgc = (24, 32, 24, 255) if o.endswith("_leaves") else GREY
        im.paste(wall(t, n, scale, bgc), (x0, y0))
        im.paste(wall(vt, n, scale, bgc), (x0 + w + pad, y0))
        im.paste(wall(t, n, 1, bgc), (x0 + 2 * w + 2 * pad, y0))
        im.paste(wall(vt, n, 1, bgc), (x0 + 2 * w + 2 * pad, y0 + w1 + 4))
        d.text((x0, y0 + w + 3), f"{o}  |  vanilla {v}", fill=(255, 255, 255))
    im.save(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--src", type=Path, default=BLOCK)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    pairs = []
    for s in a.names:
        o, _, v = s.partition(":")
        pairs.append((o, v or VANILLA.get(o, "stone")))
    build(a.out, pairs, a.src, a.n, a.scale, a.cols, a.title)
