"""Believability audit sheets, round ten: every item icon of a family at 8x with its vanilla counterpart under it, name labelled.

    python tools/audit10.py OUTDIR family-substring [family-substring ...]        (families from docs/gallery/compare/report.csv)
Question for each pair: does it read as a physical object at 1:1 (handle, hilt, haft, grip, strap, clasp, bottle, scroll, tool)?
"""
import csv
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sheet10 as S

ROOT = Path(__file__).resolve().parents[1]
GREY = (139, 139, 139, 255)


def cell(ref, sc):
    try:
        im = S.load(ref).crop((0, 0, 16, 16))
    except Exception:
        im = Image.new("RGBA", (16, 16))
    bg = Image.new("RGBA", (16 * sc, 16 * sc), GREY)
    bg.alpha_composite(im.resize((16 * sc, 16 * sc), Image.NEAREST))
    return bg


def sheet(items, out, sc=8, cols=8):
    cw, ch = 16 * sc + 6, 2 * 16 * sc + 24
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGBA", (cols * cw, rows * ch), (40, 40, 48, 255))
    d = ImageDraw.Draw(im)
    for i, (name, cp) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * ch
        im.alpha_composite(cell(name, sc), (x + 3, y + 2))
        if cp:
            im.alpha_composite(cell("v:" + cp, sc), (x + 3, y + 16 * sc + 4))
        d.text((x + 4, y + 32 * sc + 8), name[:21], fill=(235, 235, 235, 255))
    im.convert("RGB").save(out)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in csv.DictReader(open(ROOT / "docs/gallery/compare/report.csv", encoding="utf8")) if r["kind"] == "item"]
    for fam in sys.argv[2:]:
        its = [(r["name"], r["counterpart"]) for r in rows if fam in r["family"]]
        for k in range(0, len(its), 24):
            p = out / f"{fam.split()[0].strip(',()')}-{k // 24}.png"
            sheet(its[k:k + 24], p)
            print(p, len(its[k:k + 24]))
