"""Labelled contact sheet of capture screenshots (docs/gallery), JPEG kept under a size limit.

    python tools/cave_sheet.py OUT.jpg [--cols 3] [--tile 480x300] [--max-kb 590] [--title TEXT] IMG[=LABEL] ...

Each IMG is a path (a glob is expanded); the label defaults to the file name without the `showcase_caves_` prefix. Tiles are cropped to the tile aspect from the centre, never stretched.
The title goes in a bar above the grid. The quality is lowered step by step until the file is under --max-kb.
"""
import argparse
import glob
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('imgs', nargs='+')
    ap.add_argument('--cols', type=int, default=3)
    ap.add_argument('--tile', default='480x300')
    ap.add_argument('--max-kb', type=int, default=590)
    ap.add_argument('--title', default='')
    a = ap.parse_args()
    tw, th = map(int, a.tile.split('x'))
    items = []
    for spec in a.imgs:
        path, _, label = spec.partition('=')
        for f in sorted(glob.glob(path)) or [path]:
            items.append((f, label or Path(f).stem.replace('showcase_caves_', '')))
    if not items:
        sys.exit('no images')
    rows = (len(items) + a.cols - 1) // a.cols
    bar = 22 if a.title else 0
    sheet = Image.new('RGB', (a.cols * tw, rows * th + bar), (10, 10, 14))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype('arial.ttf', 12)
    except OSError:
        font = ImageFont.load_default()
    if a.title:
        d.text((6, 4), a.title, fill=(235, 235, 245), font=font)
    for k, (f, label) in enumerate(items):
        try:
            im = Image.open(f).convert('RGB')
        except OSError:
            continue
        s = max(tw / im.width, th / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        l, t = (im.width - tw) // 2, (im.height - th) // 2
        im = im.crop((l, t, l + tw, t + th))
        x, y = (k % a.cols) * tw, (k // a.cols) * th + bar
        sheet.paste(im, (x, y))
        d.rectangle((x, y, x + 8 + 7 * len(label), y + 16), fill=(0, 0, 0))
        d.text((x + 3, y + 2), label, fill=(255, 235, 90), font=font)
    for q in range(92, 30, -6):
        buf = io.BytesIO()
        sheet.save(buf, 'JPEG', quality=q, optimize=True)
        if buf.tell() <= a.max_kb * 1024:
            break
    Path(a.out).write_bytes(buf.getvalue())
    print(f'{a.out}: {sheet.width}x{sheet.height}, {buf.tell() // 1024} KB, quality {q}, {len(items)} tiles')


if __name__ == '__main__':
    main()
