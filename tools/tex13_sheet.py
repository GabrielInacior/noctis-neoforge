"""Round thirteen sheet: per row  before (8x) | now (8x) | vanilla counterpart (8x) | now x3 wall | vanilla x3 wall, all on a mid-grey ground so
cutouts read as objects.   python tools/tex13_sheet.py OUT.png [--ref GITREF] [--dir DIR] name:vanilla [name:vanilla ...]
A vanilla part may list several names joined by + (they are placed side by side in the vanilla column)."""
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
BG = (104, 104, 112, 255)


def ours(n, rev=None, d=None):
    if rev:
        try:
            raw = subprocess.check_output(["git", "show", f"{rev}:{P}{n}.png"], cwd=ROOT, stderr=subprocess.DEVNULL)
            return Image.open(io.BytesIO(raw)).convert("RGBA").crop((0, 0, 16, 16))
        except subprocess.CalledProcessError:
            return Image.new("RGBA", (16, 16))
    f = (Path(d) if d else ROOT / P) / f"{n}.png"
    if not f.exists():
        f = ROOT / P / f"{n}.png"
    return Image.open(f).convert("RGBA").crop((0, 0, 16, 16))


def on(im):
    b = Image.new("RGBA", im.size, BG)
    b.alpha_composite(im)
    return b


def tile3(im, s):
    w = Image.new("RGBA", (48, 48), BG)
    for i in range(3):
        for j in range(3):
            w.alpha_composite(im, (i * 16, j * 16))
    return w.resize((48 * s, 48 * s), Image.NEAREST)


def main():
    a = sys.argv[1:]
    out, rest, ref, d = a[0], a[1:], None, None
    if "--dir" in rest:
        i = rest.index("--dir"); d = rest[i + 1]; del rest[i:i + 2]
    if "--ref" in rest:
        i = rest.index("--ref"); ref = rest[i + 1]; del rest[i:i + 2]
    z = zipfile.ZipFile(TM.vanilla_jar())

    def van(n):
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{n}.png"))).convert("RGBA").crop((0, 0, 16, 16))

    rows = []
    for r in rest:
        n, _, v = r.partition(":")
        rows.append((n, (v or "stone_bricks").split("+")))
    nv = max(len(v) for _, v in rows)
    cols = (1 if ref else 0) + 1
    W = 4 + cols * 134 + nv * 134 + 2 * 150 + 8
    H = len(rows) * 152 + 6
    sheet = Image.new("RGBA", (W, H), (30, 30, 34, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (n, vs) in enumerate(rows):
        y = i * 152 + 4
        dr.text((4, y), n + ("   before | now" if ref else "   now") + "   | vanilla: " + " ".join(vs) + "   | x3 wall", fill=(255, 255, 255, 255))
        x = 4
        if ref:
            sheet.alpha_composite(on(ours(n, ref)).resize((128, 128), Image.NEAREST), (x, y + 14)); x += 134
        now = ours(n, None, d)
        sheet.alpha_composite(on(now).resize((128, 128), Image.NEAREST), (x, y + 14)); x += 134
        for v in vs:
            sheet.alpha_composite(on(van(v)).resize((128, 128), Image.NEAREST), (x, y + 14)); x += 134
        x += (nv - len(vs)) * 134
        sheet.alpha_composite(tile3(now, 3), (x, y + 14)); x += 150
        sheet.alpha_composite(tile3(van(vs[0]), 3), (x, y + 14))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
