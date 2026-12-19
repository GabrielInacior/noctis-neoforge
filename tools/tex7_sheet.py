"""Round seven review sheets: a grid of icons at 8x on inventory grey, ours (from textures/item or --src DIR) and vanilla (client jar), each with its name,
plus a 1x strip.  Cells are `name` (ours), `v:name` (vanilla) or `b:name` (ours from the --before folder, for before/after rows).

    python tools/tex7_sheet.py OUT.png [--cols N] [--scale S] [--src DIR] [--before DIR] [--title T] cell cell ...
"""
import argparse
import io
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
GREY = (139, 139, 139, 255)
BSRC = None


def jar():
    return zipfile.ZipFile(sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))[-1])


BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def get(z, cell, src, before):
    # block cells: bv:name (vanilla block face), bo:name (ours, from --bsrc or textures/block), bt:name / btv:name are the same tiled 2x2
    if cell.startswith(("bv:", "bo:")):
        if cell.startswith("bv:"):
            try:
                t = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{cell[3:]}.png"))).convert("RGBA").crop((0, 0, 16, 16))
            except KeyError:
                t = Image.new("RGBA", (16, 16), (255, 0, 255, 255))
            return t, cell[3:]
        return Image.open(BSRC / f"{cell[3:]}.png").convert("RGBA").crop((0, 0, 16, 16)), cell[3:]
    if cell.startswith("v:"):
        try:
            return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/item/{cell[2:]}.png"))).convert("RGBA").crop((0, 0, 16, 16)), cell[2:]
        except KeyError:
            return Image.new("RGBA", (16, 16), (255, 0, 255, 255)), cell
    if cell.startswith("b:"):
        return Image.open(before / f"{cell[2:]}.png").convert("RGBA").crop((0, 0, 16, 16)), "was " + cell[2:]
    return Image.open(src / f"{cell}.png").convert("RGBA").crop((0, 0, 16, 16)), cell


def build(out, cells, cols=10, scale=8, src=ITEM, before=None, title=""):
    z = jar()
    pad, lab = 4, 12
    cw, chh = 16 * scale + pad, 16 * scale + lab + pad
    rows = (len(cells) + cols - 1) // cols
    W = cols * cw + pad
    H = 18 + rows * chh + (rows and 22) + 4
    im = Image.new("RGB", (W, H), (40, 40, 44))
    d = ImageDraw.Draw(im)
    d.text((pad, 3), title, fill=(255, 255, 255))
    ones = []
    for i, c in enumerate(cells):
        t, nm = get(z, c, Path(src), Path(before) if before else None)
        x, y = pad + (i % cols) * cw, 18 + (i // cols) * chh
        bg = Image.new("RGBA", (16, 16), GREY)
        bg.alpha_composite(t)
        im.paste(bg.resize((16 * scale, 16 * scale), Image.NEAREST).convert("RGB"), (x, y))
        d.text((x, y + 16 * scale + 1), nm[:int(cw / 6)], fill=(150, 220, 150) if c.startswith("v:") else (255, 255, 255))
        ones.append(bg.convert("RGB"))
    y = 18 + rows * chh + 2
    for i, t in enumerate(ones):
        x = pad + i * 17
        if x + 16 < W:
            im.paste(t, (x, y))
    im.save(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=10)
    ap.add_argument("--scale", type=int, default=8)
    ap.add_argument("--src", default=str(ITEM))
    ap.add_argument("--before")
    ap.add_argument("--title", default="")
    ap.add_argument("cells", nargs="+")
    ap.add_argument("--bsrc")
    a = ap.parse_args()
    BSRC = Path(a.bsrc) if a.bsrc else BLOCK
    build(a.out, a.cells, a.cols, a.scale, a.src, a.before, a.title)
