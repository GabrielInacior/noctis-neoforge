"""Contact sheet of castlewalk screenshots.

    python tools/struct_sheet.py <out.png> <name> [<name> ...]       names without the 'showcase_castlewalk_' prefix and without '.png'
Reads run/screenshots/showcase_castlewalk_<name>.png, scales each to 640 px wide, labels it and tiles two per row. The sheet is saved as a palette PNG whose size is
held under MAX_KB (600): the colours are cut from 128 down to 24 and then the sheet is scaled down until it fits (a 1280 x 1200 true-colour sheet is about 2 MB).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'run' / 'screenshots'
import os
if os.environ.get('SHOTS'):
    SRC = Path(os.environ['SHOTS'])


def main(out, names):
    tiles = []
    for n in names:
        p = SRC / f'showcase_castlewalk_{n}.png'
        if not p.exists():
            print('missing', p.name)
            continue
        im = Image.open(p).convert('RGB')
        im = im.resize((640, round(im.height * 640 / im.width)), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 8 + 7 * len(n), 16), fill=(0, 0, 0))
        d.text((4, 2), n, fill=(255, 255, 255))
        tiles.append(im)
    if not tiles:
        return
    h = max(t.height for t in tiles)
    rows = (len(tiles) + 1) // 2
    sheet = Image.new('RGB', (1280, rows * h), (20, 20, 20))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 2) * 640, (i // 2) * h))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    save_small(sheet, out)
    print('wrote', out, len(tiles), 'tiles', Path(out).stat().st_size // 1024, 'KB')


MAX_KB = 600


def save_small(sheet, out):
    """Palette PNG under MAX_KB: fewer colours first (128, 96, 64, 48, 32, 24), then a smaller sheet (x0.9 per step)."""
    import io
    img = sheet
    while True:
        for n in (128, 96, 64, 48, 32, 24):
            q = img.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            buf = io.BytesIO()
            q.save(buf, 'PNG', optimize=True)
            if buf.tell() <= MAX_KB * 1024:
                Path(out).write_bytes(buf.getvalue())
                return
        img = img.resize((round(img.width * .9), round(img.height * .9)), Image.LANCZOS)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
