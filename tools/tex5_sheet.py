"""Before / after / vanilla sheets for the round-five hand work (19/12/2026).

    python tools/tex5_sheet.py OUT.png block|item REF name[:vanilla,vanilla] ...

Each row: the texture at git REF (before), the texture now (after), then the named vanilla sprites, at 8x on the inventory grey for icons and
plain for blocks, followed by the 1:1 strip.  A row without a vanilla list uses the comparative's counterpart from compare_roles.
"""
import io
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as TM

ROOT = Path(__file__).resolve().parents[1]
S = 8
GREY = (139, 139, 139, 255)


def main():
    out, kind, ref = sys.argv[1:4]
    rows = sys.argv[4:]
    z = zipfile.ZipFile(TM.vanilla_jar())
    sub = "block" if kind == "block" else "item"

    def vanilla(n):
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{sub}/{n}.png"))).convert("RGBA").crop((0, 0, 16, 16))

    def ours(n, rev):
        p = f"src/main/resources/assets/noctis/textures/{sub}/{n}.png"
        if rev:
            try:
                return Image.open(io.BytesIO(subprocess.check_output(["git", "show", f"{rev}:{p}"], cwd=ROOT, stderr=subprocess.DEVNULL))).convert("RGBA").crop((0, 0, 16, 16))
            except subprocess.CalledProcessError:
                return Image.new("RGBA", (16, 16))
        return Image.open(ROOT / p).convert("RGBA").crop((0, 0, 16, 16))

    cells = []
    for r in rows:
        n, _, v = r.partition(":")
        vs = v.split(",") if v else ["stone"]
        cells.append((n, [ours(n, ref), ours(n, None)] + [vanilla(x) for x in vs], ["before", "now"] + vs))
    ncol = max(len(c[1]) for c in cells)
    cw = 16 * S + 8
    sheet = Image.new("RGBA", (ncol * cw + 8, len(cells) * (16 * S + 34) + 4), (30, 30, 34, 255))
    d = ImageDraw.Draw(sheet)
    for i, (n, ims, labs) in enumerate(cells):
        y = i * (16 * S + 34) + 4
        d.text((6, y), n, fill=(255, 255, 255, 255))
        for j, (im, lab) in enumerate(zip(ims, labs)):
            x = 4 + j * cw
            bg = Image.new("RGBA", (16 * S, 16 * S), GREY if kind == "item" else (0, 0, 0, 255))
            bg.alpha_composite(im.resize((16 * S, 16 * S), Image.NEAREST))
            sheet.alpha_composite(bg, (x, y + 12))
            tile = Image.new("RGBA", (16, 16), GREY if kind == "item" else (0, 0, 0, 255))
            tile.alpha_composite(im)
            sheet.alpha_composite(tile, (x, y + 12 + 16 * S + 2))
            d.text((x + 20, y + 12 + 16 * S + 4), lab[:18], fill=(200, 200, 200, 255))
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
