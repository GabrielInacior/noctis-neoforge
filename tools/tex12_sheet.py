"""Round twelve sheets: ours at 8x, ours tiled 3x3 as a wall (3x), the vanilla counterpart at 8x and tiled, and the 1:1 strip.

    python tools/tex12_sheet.py OUT.png [--ref GITREF] name:vanilla [name:vanilla ...]

With --ref the first column is the texture at that git revision (before) and the second is now.  Without it only now.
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
P = "src/main/resources/assets/noctis/textures/block/"


DIR = None
COMPACT = False


def ours(n, rev=None):
    if DIR and not rev:
        return Image.open(Path(DIR) / f"{n}.png").convert("RGBA").crop((0, 0, 16, 16))
    if rev:
        try:
            return Image.open(io.BytesIO(subprocess.check_output(["git", "show", f"{rev}:{P}{n}.png"], cwd=ROOT, stderr=subprocess.DEVNULL))).convert("RGBA").crop((0, 0, 16, 16))
        except subprocess.CalledProcessError:
            return Image.new("RGBA", (16, 16))
    return Image.open(ROOT / P / f"{n}.png").convert("RGBA").crop((0, 0, 16, 16))


def tile3(im, s):
    w = Image.new("RGBA", (48, 48))
    for i in range(3):
        for j in range(3):
            w.alpha_composite(im, (i * 16, j * 16))
    return w.resize((48 * s, 48 * s), Image.NEAREST)


def main():
    a = sys.argv[1:]
    out = a[0]
    rest = a[1:]
    ref = None
    global DIR, COMPACT
    if "--compact" in rest:
        rest.remove("--compact")
        COMPACT = True
    if "--dir" in rest:
        i = rest.index("--dir")
        DIR = rest[i + 1]
        del rest[i:i + 2]
    if "--ref" in rest:
        i = rest.index("--ref")
        ref = rest[i + 1]
        del rest[i:i + 2]
    z = zipfile.ZipFile(TM.vanilla_jar())

    def vanilla(n):
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{n}.png"))).convert("RGBA").crop((0, 0, 16, 16))

    rows = []
    for r in rest:
        n, _, v = r.partition(":")
        v = v or "stone_bricks"
        cols = ([("before", ours(n, ref))] if ref else []) + [("now", ours(n)), (v, vanilla(v))]
        rows.append((n, cols))
    ncol = max(len(c) for _, c in rows)
    ts = 2 if COMPACT else 3
    cw8, cw3 = 16 * 8 + 6, 48 * ts + 6
    rh = 16 * 8 + 18 if COMPACT else 16 * 9 + 34
    sheet = Image.new("RGBA", (ncol * (cw8 + cw3) + 8, len(rows) * rh + 4), (30, 30, 34, 255))
    d = ImageDraw.Draw(sheet)
    for i, (n, cols) in enumerate(rows):
        y = i * rh + 4
        d.text((4, y), n, fill=(255, 255, 255, 255))
        for j, (lab, im) in enumerate(cols):
            x = 4 + j * (cw8 + cw3)
            sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (x, y + 14))
            sheet.alpha_composite(tile3(im, ts), (x + cw8, y + 14))
            d.text((x + 2, y + 2 + 12 * 0), "", fill=(0, 0, 0, 0))
            d.text((x + 70, y), lab[:22], fill=(200, 200, 120, 255))
            sheet.alpha_composite(im, (x + cw8 + 144 - 16, y + 14 + 128 - 16 + 0)) if False else None
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
