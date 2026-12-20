"""Round thirteen wall sheet: per row the texture at 10x, a 5x5 wall at 4x, the vanilla counterpart's 10x and 5x5 wall at 4x.

    python tools/tex13_wall.py OUT.png [--dir DIR] name:vanilla [name:vanilla ...]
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


def wall(im, n=5):
    w = Image.new("RGBA", (16 * n, 16 * n))
    for i in range(n):
        for j in range(n):
            w.alpha_composite(im, (i * 16, j * 16))
    return w


def main():
    a = sys.argv[1:]
    out, rest, d = a[0], a[1:], BLOCK
    if "--dir" in rest:
        i = rest.index("--dir")
        d = Path(rest[i + 1])
        del rest[i:i + 2]
    z = zipfile.ZipFile(TM.vanilla_jar())
    S1, S2 = 10, 4
    rowh = 16 * S2 * 5 + 16
    W = 4 + (160 + 6 + 320 + 14) * 2
    sh = Image.new("RGBA", (W, 4 + len(rest) * rowh), (30, 30, 34, 255))
    dr = ImageDraw.Draw(sh)
    for i, r in enumerate(rest):
        n, _, v = r.partition(":")
        o = Image.open(d / f"{n}.png").convert("RGBA").crop((0, 0, 16, 16))
        vi = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{v}.png"))).convert("RGBA").crop((0, 0, 16, 16))
        y = 4 + i * rowh
        dr.text((4, y), n, fill=(255, 255, 255, 255))
        dr.text((160 + 6 + 320 + 14 + 4, y), v, fill=(200, 200, 120, 255))
        x = 4
        for im in (o, vi):
            sh.alpha_composite(im.resize((160, 160), Image.NEAREST), (x, y + 14))
            sh.alpha_composite(wall(im).resize((320, 320), Image.NEAREST), (x + 166, y + 14))
            x += 160 + 6 + 320 + 14
    sh.save(out)
    print(out, sh.size)


if __name__ == "__main__":
    main()
