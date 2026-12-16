"""Labelled plan images of the authored rooms (round 10): `python tools/room_plan.py <id> <out.png> [--levels 0,5,10] [--box x1,z1,x2,z2] [--scale 10]`.
Reads the template and `tools/rooms_log/<id>.labels.json` (written by castle_rooms.furnish) and draws, for every floor block level asked, the floor with its
furniture colours and the room rectangles with their label; levels sit side by side. Read-only."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gore_dressing as G  # noqa: E402
import rooms as R  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TONES = [(255, 120, 120), (120, 200, 255), (255, 220, 120), (150, 255, 150), (220, 150, 255), (255, 170, 90)]


def col(t, x, y, z):
    k = t.b.get((x, y + 1, z))
    b = R.base(k) if k else None
    fl = t.b.get((x, y, z))
    fb = R.base(fl) if fl else None
    if k is None or R.isair(k):
        if fl is None:
            return (22, 20, 28)
        return (176, 164, 140) if not (fb and re.search(r'carpet|rug', fb)) else (140, 60, 60)
    if re.search(r'chest|barrel', b):
        return (235, 190, 40)
    if re.search(r'_door', b):
        return (150, 90, 40)
    if re.search(r'bed|cot|bunk|pallet|bedroll', b):
        return (210, 70, 80)
    if re.search(r'carpet|rug', b):
        return (140, 60, 60)
    if re.search(r'lantern|brazier|candle|torch|sconce|lamp|chandelier', b):
        return (255, 230, 120)
    if re.search(r'glass|pane|bars', b):
        return (130, 190, 210)
    if re.search(r'stairs', b):
        return (120, 115, 110)
    if re.search(r'ladder', b):
        return (160, 120, 60)
    if re.search(r'slab', b):
        return (150, 146, 140)
    if R.is_wall(k):
        return (60, 56, 66)
    if re.search(r'spawner', b):
        return (200, 40, 200)
    return (60, 150, 200)


def main():
    a = sys.argv[1:]
    name, out = a[0], a[1]
    opt = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2)}
    f, t = G.load(ROOT / 'src/main/resources/data/noctis/structure' / (name + '.nbt'), name)
    SX, SY, SZ = [int(v) for v in f['size']]
    labels = json.loads((ROOT / 'tools/rooms_log' / (name + '.labels.json')).read_text())
    levels = [int(v) for v in opt.get('--levels', '0').split(',')]
    x1, z1, x2, z2 = [int(v) for v in opt['--box'].split(',')] if '--box' in opt else (0, 0, SX - 1, SZ - 1)
    S = int(opt.get('--scale', 10))
    W, H = (x2 - x1 + 1) * S, (z2 - z1 + 1) * S
    im = Image.new('RGB', (W * len(levels) + 6 * (len(levels) - 1), H + 14), (20, 20, 26))
    d = ImageDraw.Draw(im)
    for li, y in enumerate(levels):
        ox = li * (W + 6)
        d.text((ox + 3, 1), 'floor y=%d' % y, fill=(230, 230, 230))
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                d.rectangle([ox + (x - x1) * S, 14 + (z - z1) * S, ox + (x - x1 + 1) * S - 1, 14 + (z - z1 + 1) * S - 1], fill=col(t, x, y, z))
        for i, lb in enumerate((l for l in labels if l['y'] == y)):
            rx1, rz1, rx2, rz2 = lb['rect']
            if rx2 < x1 or rx1 > x2 or rz2 < z1 or rz1 > z2:
                continue
            c = TONES[i % len(TONES)]
            d.rectangle([ox + (rx1 - x1) * S, 14 + (rz1 - z1) * S, ox + (rx2 - x1 + 1) * S - 1, 14 + (rz2 - z1 + 1) * S - 1], outline=c, width=2)
            d.text((ox + (rx1 - x1) * S + 3, 14 + (rz1 - z1) * S + 2), lb['label'][:14], fill=c)
    im.save(out)
    print(out, im.size)


if __name__ == '__main__':
    main()
