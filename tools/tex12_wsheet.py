"""Round twelve wood sheets: one row per texture at 12x next to its vanilla counterpart, plus 1:1 and a 3x3 wall of each.

    python tools/tex12_wsheet.py OUT.png [--dir DIR] [--scale N] name:vanilla [name:vanilla ...]       (vanilla may be '-' for none)
"""
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as TM

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def wall(im, n=3):
    w = Image.new("RGBA", (16 * n, 16 * n))
    for i in range(n):
        for j in range(n):
            w.alpha_composite(im, (i * 16, j * 16))
    return w


def main():
    a = sys.argv[1:]
    out = a[0]
    rest = a[1:]
    d = BLOCK
    sc = 12
    if "--dir" in rest:
        i = rest.index("--dir")
        d = Path(rest[i + 1])
        del rest[i:i + 2]
    if "--scale" in rest:
        i = rest.index("--scale")
        sc = int(rest[i + 1])
        del rest[i:i + 2]
    z = zipfile.ZipFile(TM.vanilla_jar())
    rows = []
    for r in rest:
        n, _, v = r.partition(":")
        o = Image.open(d / f"{n}.png").convert("RGBA").crop((0, 0, 16, 16))
        vi = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{v}.png"))).convert("RGBA").crop((0, 0, 16, 16)) if v and v != "-" else None
        rows.append((n, o, v, vi))
    cell = 16 * sc
    W = 4 + (cell + 6) * 2 + (48 * 3 + 8) * 2 + 4
    H = 4 + len(rows) * (cell + 18)
    sh = Image.new("RGBA", (W, H), (30, 30, 34, 255))
    dr = ImageDraw.Draw(sh)
    for i, (n, o, v, vi) in enumerate(rows):
        y = 4 + i * (cell + 18)
        dr.text((4, y), n, fill=(255, 255, 255, 255))
        dr.text((cell + 12, y), v if vi else "", fill=(200, 200, 120, 255))
        x = 4
        sh.alpha_composite(o.resize((cell, cell), Image.NEAREST), (x, y + 14))
        x += cell + 6
        if vi:
            sh.alpha_composite(vi.resize((cell, cell), Image.NEAREST), (x, y + 14))
        x += cell + 6
        sh.alpha_composite(wall(o).resize((144, 144), Image.NEAREST), (x, y + 14))
        sh.alpha_composite(o, (x, y + 14 + 150))
        x += 152
        if vi:
            sh.alpha_composite(wall(vi).resize((144, 144), Image.NEAREST), (x, y + 14))
            sh.alpha_composite(vi, (x, y + 14 + 150))
    sh.save(out)
    print(out, sh.size)


if __name__ == "__main__":
    main()
