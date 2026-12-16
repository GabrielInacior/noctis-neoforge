"""Icon review sheets (epic 3): vanilla row on top, ours below, a black silhouette strip at the bottom, and a 1x strip on inventory grey.

    python tools/icon_sheets.py OUT.png --vanilla v1 v2 ... --ours a b c ... [--src DIR] [--scale 6] [--cols N] [--title TEXT]

`--vanilla` names are item textures of the merged dev jar, `--ours` names are textures/item (or --src DIR). Ours wrap into rows of
`--cols`; each row of ours is followed by its black silhouettes. The vanilla row is repeated at the top only once.
"""
import argparse
import io
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
GREY = (139, 139, 139, 255)


def jar():
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    return zipfile.ZipFile(cands[-1])


def vanilla(z, name):
    try:
        im = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/item/{name}.png"))).convert("RGBA")
    except KeyError:
        im = Image.new("RGBA", (16, 16), (255, 0, 255, 255))
    return im.crop((0, 0, 16, 16))


def ours(src, name):
    try:
        im = Image.open(src / f"{name}.png").convert("RGBA")
    except FileNotFoundError:
        im = Image.new("RGBA", (16, 16), (255, 0, 255, 255))
    return im.crop((0, 0, 16, 16))


def on_grey(t, s):
    bg = Image.new("RGBA", (16, 16), GREY)
    bg.alpha_composite(t)
    return bg.resize((16 * s, 16 * s), Image.NEAREST).convert("RGB")


def silhouette(t, s):
    bg = Image.new("RGBA", (16, 16), (235, 235, 235, 255))
    px = t.load()
    sil = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    sp = sil.load()
    for y in range(16):
        for x in range(16):
            if px[x, y][3] > 0:
                sp[x, y] = (0, 0, 0, 255)
    bg.alpha_composite(sil)
    return bg.resize((16 * s, 16 * s), Image.NEAREST).convert("RGB")


def build(out, vans, names, src, scale, cols, title):
    z = jar()
    pad = 4
    cell = 16 * scale + pad
    n = max(len(vans), min(cols, len(names)) if names else 0)
    rows_o = (len(names) + cols - 1) // cols
    H = 18 + cell + rows_o * (2 * cell + 14) + 18 + 16 + pad
    W = max(n, cols) * cell + pad + 16 * 3
    im = Image.new("RGB", (W, H), (40, 40, 44))
    d = ImageDraw.Draw(im)
    d.text((pad, 3), title or "vanilla row, then ours (colour, black silhouette)", fill=(255, 255, 255))
    y = 18
    for i, v in enumerate(vans):
        im.paste(on_grey(vanilla(z, v), scale), (pad + i * cell, y))
    y += cell
    for r in range(rows_o):
        chunk = names[r * cols:(r + 1) * cols]
        for i, nm in enumerate(chunk):
            t = ours(src, nm)
            im.paste(on_grey(t, scale), (pad + i * cell, y))
            im.paste(silhouette(t, scale), (pad + i * cell, y + cell))
            d.text((pad + i * cell, y + 2 * cell - 2), nm[:int(cell / 6)], fill=(255, 255, 255))
        y += 2 * cell + 14
    # 1x strip: vanilla then ours on inventory grey
    x = pad
    for t in [vanilla(z, v) for v in vans] + [ours(src, nm) for nm in names]:
        if x + 16 > W:
            break
        bg = Image.new("RGBA", (16, 16), GREY)
        bg.alpha_composite(t)
        im.paste(bg.convert("RGB"), (x, y))
        x += 17
    im.save(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--vanilla", nargs="*", default=[])
    ap.add_argument("--ours", nargs="*", default=[])
    ap.add_argument("--src", type=Path, default=ITEM)
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--cols", type=int, default=10)
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    build(a.out, a.vanilla, a.ours, a.src, a.scale, a.cols, a.title)
