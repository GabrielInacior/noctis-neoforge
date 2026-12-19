"""Contact sheets from the benchwalk screenshots (run/screenshots/showcase_benchwalk_<set>__<room>.png).

    python tools/bench_sheets.py [screenshots-dir]

Per room type one sheet: ours before | ours after | When Dungeons Arise | Dungeons and Taverns, each 640x400 with a label, and an overview of every type.
The sheets that contain other mods' pictures go to docs/gallery/benchmark-local/ (ignored by git); `struct-compare-ours-<room>.png` (our two columns
only) go to docs/gallery/ and into git.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'run/screenshots'
GAL = ROOT / 'docs/gallery'
LOC = GAL / 'benchmark-local'
SETS = [('ours_before', 'Noctis before'), ('ours_after', 'Noctis after'), ('wda', 'When Dungeons Arise'), ('dat', 'Dungeons and Taverns')]
ROOMS = ['hall', 'library', 'crypt', 'treasury', 'kitchen', 'cell', 'corridor', 'exterior']
W, H = 640, 400


def font(n):
    for f in ('arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def shot(s, room):
    p = SRC / f'showcase_benchwalk_{s}__{room}.png'
    if not p.exists() and room == 'exterior':
        c = sorted(SRC.glob(f'showcase_benchwalk_{s}__exterior*'))
        p = c[0] if c else p
    return p if p.exists() else None


def tile(s, label, room, d, y0):
    p = shot(s, room)
    d.text((6, y0 + 4), f'{label}', fill=(235, 220, 200), font=font(20))
    if not p:
        d.rectangle((0, y0 + 30, W - 1, y0 + 30 + H - 1), fill=(30, 30, 34))
        d.text((20, y0 + 30 + H // 2), 'no matching room found in the templates', fill=(200, 160, 160), font=font(20))
        return None
    return Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)


def sheet(room, sets, out):
    cols = 2
    rows = (len(sets) + 1) // 2
    im = Image.new('RGB', (W * cols, rows * (H + 30) + 34), (18, 16, 20))
    d = ImageDraw.Draw(im)
    d.text((8, 6), room, fill=(255, 240, 220), font=font(22))
    for i, (s, label) in enumerate(sets):
        x, y = (i % cols) * W, 34 + (i // cols) * (H + 30)
        t = tile(s, label, room, ImageDraw.Draw(im), y) if False else None
        p = shot(s, room)
        d.text((x + 6, y + 4), label + (f'  ({p.stem.split("__", 1)[1]})' if p and room == 'exterior' else ''), fill=(235, 220, 200), font=font(18))
        if p:
            im.paste(Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS), (x, y + 30))
        else:
            d.rectangle((x, y + 30, x + W - 1, y + 30 + H - 1), fill=(30, 30, 34))
            d.text((x + 20, y + 30 + H // 2), 'no matching room found in the templates', fill=(200, 160, 160), font=font(18))
    im.save(out)


def main():
    LOC.mkdir(parents=True, exist_ok=True)
    for room in ROOMS:
        sheet(room, SETS, LOC / f'struct-compare-{room}.png')
        sheet(room, SETS[:2], GAL / f'struct-compare-ours-{room}.png')
    # overview: one row per room, four thumbnails
    tw, th = 320, 200
    im = Image.new('RGB', (tw * 4 + 90, (th + 4) * len(ROOMS) + 30), (18, 16, 20))
    d = ImageDraw.Draw(im)
    for j, (_, label) in enumerate(SETS):
        d.text((90 + j * tw + 4, 4), label, fill=(235, 220, 200), font=font(16))
    for i, room in enumerate(ROOMS):
        y = 30 + i * (th + 4)
        d.text((4, y + th // 2), room, fill=(255, 240, 220), font=font(16))
        for j, (s, _) in enumerate(SETS):
            p = shot(s, room)
            if p:
                im.paste(Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS), (90 + j * tw, y))
            else:
                d.rectangle((90 + j * tw, y, 90 + j * tw + tw - 1, y + th - 1), fill=(30, 30, 34))
                d.text((98 + j * tw, y + th // 2), 'none found', fill=(200, 160, 160), font=font(14))
    im.save(LOC / 'struct-compare-overview.png')
    print('sheets in', LOC, 'and', GAL)


if __name__ == '__main__':
    main()
