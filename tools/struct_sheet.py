"""Contact sheet of castlewalk screenshots.

    python tools/struct_sheet.py <out.png> <name> [<name> ...]       names without the 'showcase_castlewalk_' prefix and without '.png'
Reads run/screenshots/showcase_castlewalk_<name>.png, scales each to 640 px wide, labels it and tiles two per row.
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
    sheet.save(out)
    print('wrote', out, len(tiles), 'tiles')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
