"""Round eleven kit (non-equipment items): a drawable 16x16 grid, painted with rect/px/line, then saved through tex8_lib.

    g = Grid();  g.rect(3, 1, 12, 14, "c");  g.px(3, 3, "M");  g.save("name", palette_dict)

Palettes are dicts of one-character keys to '#rrggbb' strings or tuples.  `sheet(rows, out)` writes a review sheet: each row is (label, [refs]) where a ref is
one of our icons or `v:vanilla_item` / `vb:vanilla_block` / `b:our_block`; every cell is shown at 8x on the inventory grey with a 1:1 copy beside it.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L
import sheet10 as S

ITEM = L.ITEM
GREY = (139, 139, 139, 255)


class Grid:
    def __init__(self):
        self.g = [["."] * 16 for _ in range(16)]

    def px(self, x, y, ch):
        if 0 <= x < 16 and 0 <= y < 16:
            self.g[y][x] = ch
        return self

    def rect(self, x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, ch)
        return self

    def frame(self, x0, y0, x1, y1, ch):
        for x in range(x0, x1 + 1):
            self.px(x, y0, ch)
            self.px(x, y1, ch)
        for y in range(y0, y1 + 1):
            self.px(x0, y, ch)
            self.px(x1, y, ch)
        return self

    def line(self, a, b, ch):
        import tex7_draw as D
        for x, y in D.line(a, b):
            self.px(x, y, ch)
        return self

    def put(self, x, y, rows):
        """Stamp ASCII rows (a space leaves the cell alone) with the top left at x, y."""
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != " ":
                    self.px(x + i, y + j, ch)
        return self

    def rows(self):
        return ["".join(r) for r in self.g]

    def save(self, name, pal, out=ITEM, outline=None, **kw):
        """outline=None draws the body as painted; outline=k adds the vanilla outside outline (see tex8_lib.outlined)."""
        if outline is None:
            L.save(name, self.rows(), pal, out)
        else:
            L.save_arr(name, L.outlined(self.rows(), pal, outline, **kw), out)


def cell(ref, sc):
    try:
        im = S.load(ref).crop((0, 0, 16, 16))
    except Exception:
        im = Image.new("RGBA", (16, 16))
    bg = Image.new("RGBA", (16 * sc, 16 * sc), GREY)
    bg.alpha_composite(im.resize((16 * sc, 16 * sc), Image.NEAREST))
    return bg, im


def sheet(rows, out, sc=8, label=True):
    """rows: [(label, [refs])].  Each cell: 8x image with the 1:1 icon pasted in the corner."""
    cw = 16 * sc + 6
    ch = 16 * sc + 6 + (12 if label else 0)
    cols = max(len(r[1]) for r in rows)
    im = Image.new("RGBA", (cols * cw, len(rows) * (ch + 14)), (40, 40, 48, 255))
    d = ImageDraw.Draw(im)
    for ri, (lab, refs) in enumerate(rows):
        y0 = ri * (ch + 14)
        d.text((3, y0 + 1), lab, fill=(255, 220, 120, 255))
        for ci, ref in enumerate(refs):
            big, small = cell(ref, sc)
            x = ci * cw
            im.alpha_composite(big, (x + 3, y0 + 12))
            tiny = Image.new("RGBA", (18, 18), GREY)
            tiny.alpha_composite(small, (1, 1))
            im.alpha_composite(tiny, (x + 3 + 16 * sc - 18, y0 + 12))
            if label:
                d.text((x + 4, y0 + 12 + 16 * sc + 1), ref.split(":")[-1][:22], fill=(230, 230, 230, 255))
    im.convert("RGB").save(out)
    return out
