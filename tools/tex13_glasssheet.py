"""Round thirteen glass sheet: translucent faces judged the way they are seen, over a ground.

Per row  before (8x) | now (8x) | vanilla (8x, up to three) | now 3x3 over stone bricks | vanilla 3x3 over stone bricks | now 1:1 over dark.
The 8x tiles sit on a split ground (mid grey above, dark stone below) so alpha shows; the 3x3 walls are a pane of the face laid over vanilla stone bricks.

    python tools/tex13_glasssheet.py OUT.png [--ref GITREF] [--dir DIR] [--cols N] name:vanilla[+vanilla2] ...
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
GREY = (112, 112, 118, 255)
DARK = (24, 22, 28, 255)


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


def split_ground(im, bricks):
    """grey upper half, bricks lower half: shows how much of the ground goes through the face."""
    g = Image.new("RGBA", (16, 16), GREY)
    g.paste(bricks.crop((0, 8, 16, 16)), (0, 8))
    g.alpha_composite(im)
    return g


def wall(im, bricks, s=3):
    w = Image.new("RGBA", (48, 48))
    for i in range(3):
        for j in range(3):
            w.alpha_composite(bricks, (i * 16, j * 16))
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

    bricks = van("stone_bricks")
    rows = []
    for r in rest:
        n, _, v = r.partition(":")
        rows.append((n, (v or "glass").split("+")))
    nv = max(len(v) for _, v in rows)
    cols = (1 if ref else 0) + 1
    W = 4 + cols * 134 + nv * 134 + 150 + 150 + 40
    H = len(rows) * 152 + 6
    sheet = Image.new("RGBA", (W, H), (30, 30, 34, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (n, vs) in enumerate(rows):
        y = i * 152 + 4
        dr.text((4, y), n + ("   before | now" if ref else "   now") + "   | vanilla: " + " ".join(vs) + "   | x3 over bricks: now, vanilla", fill=(255, 255, 255, 255))
        x = 4
        if ref:
            sheet.alpha_composite(split_ground(ours(n, ref), bricks).resize((128, 128), Image.NEAREST), (x, y + 14)); x += 134
        now = ours(n, None, d)
        sheet.alpha_composite(split_ground(now, bricks).resize((128, 128), Image.NEAREST), (x, y + 14)); x += 134
        for v in vs:
            sheet.alpha_composite(split_ground(van(v), bricks).resize((128, 128), Image.NEAREST), (x, y + 14)); x += 134
        x += (nv - len(vs)) * 134
        sheet.alpha_composite(wall(now, bricks), (x, y + 14)); x += 150
        sheet.alpha_composite(wall(van(vs[0]), bricks), (x, y + 14)); x += 150
        one = Image.new("RGBA", (32, 32), DARK)
        one.alpha_composite(now, (0, 0)); one.alpha_composite(now, (16, 0)); one.alpha_composite(now, (0, 16)); one.alpha_composite(now, (16, 16))
        sheet.alpha_composite(one, (x, y + 14))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
