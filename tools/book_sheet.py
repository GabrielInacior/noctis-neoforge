"""Contact sheet of book screens (phase 7b): the book panel cropped out of each screenshot, one row a book (title page, two content pages).

    python tools/book_sheet.py <out.png> <name> [<name> ...]       name = `<id>_<volume>` (without the _pN); SHOTS=dir for the folder (default run/screenshots)

Reads `showcase_castlewalk_book_<name>_p1.png`, `_p2`, `_p3`, crops the 1280 x 800 screen to the book (x 405..855, y 8..552), puts the three side by side with the structure/volume label
above, stacks the rows, and saves a palette PNG of at most 600 KB (colours 32, scaled down until it fits).
"""
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SHOTS = Path(os.environ.get('SHOTS', ROOT / 'run/screenshots'))
CROP = (405, 8, 855, 552)
MAX_KB = 600


def main():
    out = Path(sys.argv[1])
    names = sys.argv[2:]
    w, h = CROP[2] - CROP[0], CROP[3] - CROP[1]
    pad, head = 6, 22
    sheet = Image.new('RGB', (3 * w + 4 * pad, len(names) * (h + head + pad) + pad), (20, 18, 24))
    d = ImageDraw.Draw(sheet)
    for r, n in enumerate(names):
        y = pad + r * (h + head + pad)
        d.text((pad + 2, y + 4), n.replace('_', ' / ', 1), fill=(220, 200, 160))
        for c in range(3):
            im = Image.open(SHOTS / f'showcase_castlewalk_book_{n}_p{c + 1}.png').convert('RGB').crop(CROP)
            sheet.paste(im, (pad + c * (w + pad), y + head))
    for colors in (48, 32, 24):
        s = sheet
        while True:
            q = s.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            q.save(out, optimize=True)
            if out.stat().st_size <= MAX_KB * 1024 or s.width < 700:
                break
            s = s.resize((int(s.width * 0.9), int(s.height * 0.9)), Image.LANCZOS)
        if out.stat().st_size <= MAX_KB * 1024:
            break
    print(out, out.stat().st_size // 1024, 'KB', q.size)


if __name__ == '__main__':
    main()
