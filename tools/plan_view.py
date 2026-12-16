"""Floor plans of a structure template: every storey drawn top-down, furniture lettered, for room-by-room review.

    python tools/plan_view.py vesper_town                      # every storey of the structure
    python tools/plan_view.py towns/vesper_town/t0_0_1 --y 12  # one template, one level
    python tools/plan_view.py hunter_village --out C:/tmp/plans

Each storey shows what stands at floor level (walls dark, windows pale blue, doors brown, stairs and ladders
arrowed, furniture lettered); where nothing stands, the floor material beneath is shown dimmed, so rugs and
paving read. Output: one PNG per template and storey, cells 10 px wide with a 1-block grid every 8 cells.
"""
from pathlib import Path
import re, sys
import numpy as np
import nbtlib
from PIL import Image, ImageDraw

import os
S = Path(os.environ.get('NOCTIS_STRUCT') or (Path(__file__).resolve().parents[1] / 'src/main/resources/data/noctis/structure'))
CELL = 10
import os
CELL = int(os.environ.get('CELL', CELL))

CATS = [  # (regex, colour, letter), first match wins
    (r'(_door$|_gate$)', (150, 100, 50), 'D'),
    (r'(pane|glass$|_glass|window|stained)', (150, 205, 240), ''),
    (r'ladder', (230, 190, 90), 'H'),
    (r'_stairs$', (200, 160, 90), '^'),
    (r'(^|_)bed$|canopy_bed|bunk_bed|coffin', (200, 60, 70), 'B'),
    (r'(chair|armchair|stool|(^|_)bench|settle|pew|throne|sofa|couch|bedroll|pallet|cot$)', (70, 150, 200), 'C'),
    (r'((^|_)table|desk|lectern|counter|workbench|bench$)', (170, 120, 60), 'T'),
    (r'((^|_)chest($|_)|barrel|crate|trunk|hutch|wardrobe|cabinet|strongbox|sack)', (230, 200, 60), 'K'),
    (r'(shelf|bookcase|bookshelf|library_wall)', (120, 80, 150), 'S'),
    (r'(lantern|lamp|candle|chandelier|pendant|brazier|torch|sconce|campfire|furnace)', (255, 210, 120), 'L'),
    (r'(_rug|rug_|_carpet)', (170, 60, 90), ''),
    (r'(altar|(^|_)font($|_)|statue|mannequin|anvil|cauldron|piano|harpsichord|gramophone|clock|mirror|(^|_)rack|(^|_)racks?$|crucifix|(^|_)loom($|_)|brewing|fireplace|hearth|stove|smoker|grindstone|forge|kneeler|confessional|globe|orrery|fountain|(^|_)well$|(^|_)sign)', (200, 120, 200), 'F'),
    (r'(spawner)', (255, 60, 255), 'M'),
    (r'(flower|grass|fern|plant|bush|vine|leaves|moss|petals|bloom)', (80, 150, 70), ''),
]
CATS = [(re.compile(a), b, c) for a, b, c in CATS]
AIR = {'air', 'cave_air', 'void_air', 'structure_void'}


def load(path):
    d = nbtlib.load(path)
    sx, sy, sz = (int(v) for v in d['size'])
    names = [str(p['Name']).split(':', 1)[1] for p in d['palette']]
    props = [dict((str(k), str(v)) for k, v in (p['Properties'].items() if 'Properties' in p else [])) for p in d['palette']]
    grid = np.full((sx, sy, sz), -1, dtype=np.int32)
    for b in d['blocks']:
        x, y, z = (int(v) for v in b['pos'])
        if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz:
            grid[x, y, z] = int(b['state'])
    return grid, names, props


def hexc(n):
    h = sum(ord(c) * (i + 3) for i, c in enumerate(n)) & 0xFFFFFF
    return (60 + (h & 0xFF) % 70, 60 + ((h >> 8) & 0xFF) % 70, 60 + ((h >> 16) & 0xFF) % 70)


def categorize(n):
    for rx, col, letter in CATS:
        if rx.search(n):
            return col, letter
    return None, ''


def storeys(grid, names):
    """Heights where a floor lies: many cells solid with two free cells above."""
    sx, sy, sz = grid.shape
    air = np.array([n in AIR for n in names] + [True])
    g = np.where(grid < 0, len(names), grid)
    free = air[g]
    out = []
    for y in range(sy - 3):
        floor = (~free[:, y, :]) & free[:, y + 1, :] & free[:, y + 2, :]
        out.append(int(floor.sum()))
    ys = []
    for y, c in enumerate(out):
        if c >= max(12, 0.04 * sx * sz) and (not ys or y - ys[-1] >= 3):
            ys.append(y)
    return ys


def render(path, y, out, crop=None):
    grid, names, props = load(path)
    render_grid(grid, names, props, y, out, crop)


def render_grid(grid, names, props, y, out, crop=None):
    """Draw one storey of arrays (see audit_interiors.from_blocks for an in-memory template)."""
    sx, sy, sz = grid.shape
    img = Image.new('RGB', (sx * CELL + 1, sz * CELL + 1), (20, 20, 24))
    d = ImageDraw.Draw(img)
    for x in range(sx):
        for z in range(sz):
            sid = grid[x, y + 1, z] if y + 1 < sy else -1
            below = grid[x, y, z]
            n = names[sid] if sid >= 0 else 'air'
            col, letter = categorize(n)
            if n in AIR or sid < 0:
                bn = names[below] if below >= 0 else 'air'
                bc, bl = categorize(bn)
                col = tuple(int(v * .55) for v in (bc or hexc(bn))) if bn not in AIR else (12, 12, 16)
                letter = ''
            elif col is None:
                col = hexc(n) if not re.search(r'(slab|plate|button)', n) else tuple(int(v * .6) for v in hexc(n))
                head = grid[x, y + 2, z] if y + 2 < sy else -1
                if head >= 0 and names[head] not in AIR:
                    col = (44, 44, 54)  # a wall: two blocks tall
            x0, y0 = x * CELL, z * CELL
            d.rectangle([x0, y0, x0 + CELL - 1, y0 + CELL - 1], fill=col)
            if letter:
                d.text((x0 + 2, y0 - 1), letter, fill=(0, 0, 0) if letter not in 'DBC' else (255, 255, 255))
            if letter == '^' and sid >= 0:
                f = props[sid].get('facing', 'north')
                dx, dz = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}[f]
                d.line([x0 + 5, y0 + 5, x0 + 5 + 4 * dx, y0 + 5 + 4 * dz], fill=(0, 0, 0), width=2)
    for k in range(0, sx + 1, 8):
        d.line([k * CELL, 0, k * CELL, sz * CELL], fill=(0, 0, 0))
    for k in range(0, sz + 1, 8):
        d.line([0, k * CELL, sx * CELL, k * CELL], fill=(0, 0, 0))
    for k in range(0, sx, 8):
        d.text((k * CELL + 2, 1), str(k), fill=(255, 255, 255))
    for k in range(8, sz, 8):
        d.text((2, k * CELL + 1), str(k), fill=(255, 255, 255))
    if crop:
        x1, z1, x2, z2 = crop
        img = img.crop((max(0, x1) * CELL, max(0, z1) * CELL, min(sx, x2 + 1) * CELL + 1, min(sz, z2 + 1) * CELL + 1))
    img.save(out)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    outdir = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else Path('plans')
    ylevel = int(sys.argv[sys.argv.index('--y') + 1]) if '--y' in sys.argv else None
    crop = tuple(int(v) for v in sys.argv[sys.argv.index('--crop') + 1].split(',')) if '--crop' in sys.argv else None
    args = [a for a in args if a not in (str(outdir), str(ylevel), sys.argv[sys.argv.index('--crop') + 1] if crop else None)]
    outdir.mkdir(parents=True, exist_ok=True)
    made = []
    for name in args:
        p = S / (name + '.nbt')
        files = [p] if p.exists() else sorted((S / name).rglob('*.nbt'))
        for f in files:
            grid, names, props = load(f)
            ys = [ylevel] if ylevel is not None else storeys(grid, names)
            for y in ys:
                out = outdir / f"{f.relative_to(S).with_suffix('').as_posix().replace('/', '__')}_y{y}.png"
                render(f, y, out, crop)
                made.append(str(out))
    print('\n'.join(made))


if __name__ == '__main__':
    main()


def ascii_grid(grid, names, props, y, crop=None):
    """One storey as text: # wall, w window, D door, . floor, ~ hole, R rug, letters as in the images (B bed, C chair, T table, K storage,
    S shelf, L light, F other furniture), H ladder, < > ^ v stairs (rising direction), + fence or bars, ? other block."""
    sx, sy, sz = grid.shape
    x1, z1, x2, z2 = crop or (0, 0, sx - 1, sz - 1)
    rows = []
    arrows = {'north': '^', 'south': 'v', 'west': '<', 'east': '>'}
    for z in range(z1, z2 + 1):
        row = []
        for x in range(x1, x2 + 1):
            sid = grid[x, y + 1, z] if y + 1 < sy else -1
            n = names[sid] if sid >= 0 else 'air'
            below = names[grid[x, y, z]] if grid[x, y, z] >= 0 else 'air'
            head = names[grid[x, y + 2, z]] if y + 2 < sy and grid[x, y + 2, z] >= 0 else 'air'
            col, letter = categorize(n)
            if n in AIR:
                row.append('~' if below in AIR else ('R' if re.search(r'(carpet|rug)', below) else '.'))
            elif letter == '^':
                row.append(arrows[props[sid].get('facing', 'north')])
            elif letter == 'D':
                row.append('D')
            elif letter:
                row.append(letter)
            elif col and col == (150, 205, 240):
                row.append('w')
            elif re.search(r'(fence|bars|rail)', n):
                row.append('+')
            elif re.search(r'(carpet|rug)', n):
                row.append('R')
            elif head not in AIR:
                row.append('#')
            else:
                row.append('?')
        rows.append(''.join(row))
    return '\n'.join(f'{z1 + i:3d} ' + r for i, r in enumerate(rows)) + '\n    ' + ''.join(str((x1 + i) % 10) for i in range(x2 - x1 + 1))
