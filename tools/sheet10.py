"""Review sheets, round ten: rows of icons (ours or vanilla's) at 1:1 and 8x on the inventory grey, labelled.

    python tools/sheet10.py OUT.png [--scale 6] row1 row2 ...      a row is  label=name,name,v:iron_sword,b:stone  (v: vanilla item, vb: vanilla block, b: our block)
"""
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_metric as TM

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "src/main/resources/assets/noctis/textures"
GREY = (139, 139, 139, 255)
_z = None


def load(ref):
    global _z
    if ref.startswith(("v:", "vb:")):
        if _z is None:
            _z = zipfile.ZipFile(TM.vanilla_jar())
        kind, n = ref.split(":", 1)
        p = f"assets/minecraft/textures/{'item' if kind == 'v' else 'block'}/{n}.png"
        return Image.open(io.BytesIO(_z.read(p))).convert("RGBA")
    kind, n = (ref.split(":", 1) + [None])[:2] if ref.startswith("b:") else ("i", ref)
    p = TEX / ("block" if ref.startswith("b:") else "item") / ((n if n else ref) + ".png")
    return Image.open(p).convert("RGBA")


def sheet(rows, out, scale=6, cols=None, eight=True):
    cell = 16 * scale + 8
    lab = 150
    w = lab + max(len(r[1]) for r in rows) * cell
    h = len(rows) * (cell + 6) + 6
    im = Image.new("RGBA", (w, h), (40, 40, 48, 255))
    d = ImageDraw.Draw(im)
    for ri, (label, refs) in enumerate(rows):
        y = 6 + ri * (cell + 6)
        d.text((4, y + cell // 2 - 5), label[:24], fill=(230, 230, 230, 255))
        for ci, ref in enumerate(refs):
            x = lab + ci * cell
            try:
                s = load(ref)
            except Exception:
                continue
            s = s.crop((0, 0, 16, 16))
            bg = Image.new("RGBA", (16 * scale + 4, 16 * scale + 4), GREY)
            bg.alpha_composite(s.resize((16 * scale, 16 * scale), Image.NEAREST), (2, 2))
            im.alpha_composite(bg, (x, y))
            d.text((x + 2, y + 16 * scale + 5), ref.split(":")[-1][:int(cell / 6)], fill=(200, 200, 200, 255)) if False else None
    im.convert("RGB").save(out)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = a.pop(0)
    sc = 6
    if "--scale" in a:
        i = a.index("--scale")
        sc = int(a[i + 1])
        del a[i:i + 2]
    rows = []
    for r in a:
        lab, _, names = r.partition("=")
        rows.append((lab, names.split(",")))
    sheet(rows, out, sc)
