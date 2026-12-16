"""Builds the in-game contact sheets of the pact effects: python tools/art_fx_pact_sheet.py <pact 1|2|3> [crop]

Reads run/screenshots/showcase_artcommon_<pact>_<kind>_<id>_<a|b>.png (preview scene `artcommon`) and writes
docs/gallery/artfx-common-<vampire|werewolf|hunter>.png; with `part=N` env it writes parts of 12 shots for viewing.
"""
import sys, glob, os
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {1: 'vampire', 2: 'werewolf', 3: 'hunter'}
pact = int(sys.argv[1])
shots = sorted(glob.glob(f'{ROOT}/run/screenshots/showcase_artcommon_{pact}_*_a.png'), key=os.path.getmtime)
W = 320
cells = []
for a in shots:
    name = os.path.basename(a)[len('showcase_artcommon_'):-6]
    for suffix in ('a', 'b'):
        p = a[:-5] + suffix + '.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGB')
        w, h = im.size
        # keep the middle of the frame: the caster and the zombies
        im = im.crop((int(w * .2), int(h * .12), int(w * .8), int(h * .88)))
        im = im.resize((W, int(W * im.size[1] / im.size[0])))
        cells.append((name + ' ' + suffix, im))
cols = 6
part = int(os.environ.get('PART', '0'))
per = int(os.environ.get('PER', '0')) or len(cells)
cells = cells[part * per:(part + 1) * per] if per else cells
rows = (len(cells) + cols - 1) // cols
ch = cells[0][1].size[1]
sheet = Image.new('RGB', (cols * W, rows * ch), (10, 10, 14))
d = ImageDraw.Draw(sheet)
for i, (n, im) in enumerate(cells):
    x, y = (i % cols) * W, (i // cols) * ch
    sheet.paste(im, (x, y))
    d.rectangle((x, y, x + len(n) * 6 + 6, y + 12), fill=(0, 0, 0))
    d.text((x + 3, y + 1), n, fill=(255, 255, 255))
out = os.environ.get('OUT') or f'{ROOT}/docs/gallery/artfx-common-{NAMES[pact]}.png'
sheet.save(out)
print(out, sheet.size, len(cells))
