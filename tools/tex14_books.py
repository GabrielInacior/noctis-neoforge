"""Round fourteen, library walls that join (20/12/2026).

The eight salon_*_books faces had a dark gap column at each side (books started at x = 1 or 2 and stopped at x = 14), so a row of bookcases was a
row of cabinets with dark uprights between them; vanilla's bookshelf runs its books on across the block edge.  This keeps the shelf boards (rows 0, 1,
7, 13, 14, 15) of the face that is there, with their wood, and lays the two rows of spines again with the salon_kit rules so that they fill all 16
columns and the last spine closes exactly at the edge: the pattern is cyclic.

    python tools/tex14_books.py [--out DIR]
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salon_kit as K

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def relay(k, cur):
    S = K.STY[k]
    pal = S['books']
    im = cur.copy()
    back = cur.getpixel((0, 3))
    for (y0, y1) in ((2, 6), (8, 12)):
        for y in range(y0, y1 + 1):
            for x in range(16):
                im.putpixel((x, y), back)
    for row, (y0, y1) in enumerate(((2, 6), (8, 12))):
        x = 0
        while x < 16:
            w = 1 + int(K.hsh(x, row, 3 + len(k)) * 2.6)
            if x + w > 16 or 16 - (x + w) == 1:       # never leave a one pixel gap at the end
                w = 16 - x
            h = (y1 - y0 + 1) - (0 if K.hsh(x, row, 8) > .22 else 1)
            c = pal[int(K.hsh(x, row, 5 + len(k)) * len(pal))]
            r = K.ramp_of(c)
            top = y1 - h + 1
            for xx in range(x, x + w):
                for yy in range(top, y1 + 1):
                    col = r[4] if xx == x else r[2] if xx == x + w - 1 and w > 1 else r[3]
                    if w == 1:
                        col = r[3]
                    if yy == top:
                        col = r[5] if xx == x else r[4]
                    K.put(im, xx, yy, col)
                if w >= 2 and xx == x + (w - 1) // 2:
                    for yy in (top + 1, y1 - 1):
                        if yy < y1:
                            K.put(im, xx, yy, K.ramp_of(S['cloth2'])[4])
            x += w
    return im


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    for k in K.ORDER:
        cur = Image.open(BLOCK / f"salon_{k}_books.png").convert("RGBA")
        relay(k, cur).save(out / f"salon_{k}_books.png")
