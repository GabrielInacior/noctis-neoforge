"""Gore pass for checked-in templates that must not be rebuilt.

The four 0.2 landmarks (hunter_village, vesper_city, fang_hold, blood_cathedral) come from world2.py,
finish_landmarks.py and city_details.py; the seven Gehena templates come from structures.py and are
then remapped by gehena_palette.py. This script loads their NBT, runs the same placement kit that
structures.py applies to the templates it builds (structures.GORE_PLAN / gore_dress) and writes back
only the cells it filled: palette entries are appended, block entities, entities and every other cell
are left as they were. A template that already holds gore blocks is skipped, so the script is safe to
run twice and after a regeneration.

    python tools/gore_dressing.py                 dress the eleven templates (skips dressed ones)
    python tools/gore_dressing.py fang_hold       only these
    python tools/gore_dressing.py --review [--before DIR]
        close-ups of every dressed template into docs/gallery/structures-gore-0.3.png, before (from
        DIR, default the templates at git HEAD) beside after (the working tree)
"""
import gzip
import io
import subprocess
import sys
from collections import Counter
from pathlib import Path

import nbtlib as nb
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S

ROOT = Path(__file__).resolve().parents[1]
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
OLD = ['hunter_village', 'vesper_city', 'fang_hold', 'blood_cathedral']
GEHENA = ['thorn_court', 'ivory_keep', 'cinder_palace', 'ashen_warren', 'penitent_monastery', 'sunken_cathedral', 'seraph_gate']
TARGETS = OLD + GEHENA
GORE = {'noctis:' + i for i in S.GORE_IDS}


def state_key(c):
    name = str(c['Name'])
    if name.startswith('minecraft:'):
        name = name[10:]
    props = c.get('Properties')
    if props:
        return name + '|' + ','.join(f'{k}={v}' for k, v in props.items())
    return name


def state_compound(k):
    name, _, props = k.partition('|')
    if ':' not in name:
        name = 'minecraft:' + name
    c = nb.Compound(Name=nb.String(name))
    if props:
        c['Properties'] = nb.Compound({a: nb.String(b) for a, b in (kv.split('=', 1) for kv in props.split(','))})
    return c


def ground_level(t):
    """Highest layer that is at least 80 percent solid: the template's ground."""
    best = 0
    cols = t.sx * t.sz
    for y in range(t.sy):
        n = sum(1 for x in range(t.sx) for z in range(t.sz) if (lambda k: k and k not in ('air', 'cave_air') and S.full_cube(k))(t.b.get((x, y, z))))
        if n >= .8 * cols:
            best = y
    return best


def load(path, name=None):
    """(nbt file, structures.T holding its blocks, ground level and entity markers)."""
    f = nb.load(path)
    sx, sy, sz = (int(v) for v in f['size'])
    t = S.T(name or path.stem, sx, sy, sz, 0)
    pal = [state_key(c) for c in f['palette']]
    for b in f['blocks']:
        t.b[tuple(int(v) for v in b['pos'])] = pal[int(b['state'])]
    t.G = ground_level(t)
    t.lairs = []
    for e in f.get('entities', []):
        x, y, z = (int(v) for v in e['blockPos'])
        tags = [str(v) for v in e.get('nbt', {}).get('Tags', [])]
        t.lairs.append(('lair' if any('lair' in v for v in tags) else 'post', x, y, z))
    return f, t


def save(f, path):
    buf = io.BytesIO()
    f.write(buf)
    path.write_bytes(gzip.compress(buf.getvalue(), mtime=0))


def dress(name):
    path = STRUCT / (name + '.nbt')
    f, t = load(path, name)
    if any(str(c['Name']) in GORE for c in f['palette']):
        print(f'{name:20s} already dressed, skipped')
        return []
    before = dict(t.b)
    placed = S.gore_dress(t, name)
    pal = f['palette']
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    count = 0
    for pos, k in t.b.items():
        if before.get(pos) == k:
            continue
        b = by_pos.get(pos)
        if b is not None and 'nbt' in b:
            continue   # never overwrite a block entity
        if k not in index:
            pal.append(state_compound(k))
            index[k] = len(pal) - 1
        if b is None:
            b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = nb.Int(index[k])
        count += 1
    errs = [e for e in S.validate(t) if 'noctis:' in str(e)]
    for e in errs[:10]:
        print('  INVALID', name, e)
    save(f, path)
    print(f'{name:20s} G={t.G:<3d} cells={count:<4d} {dict(Counter(p[3] for p in placed))}', flush=True)
    return placed


# ------------------------------------------------------------------ review
def before_file(name, folder):
    if folder:
        return Path(folder) / (name + '.nbt')
    rel = f'src/main/resources/data/noctis/structure/{name}.nbt'
    data = subprocess.run(['git', 'show', f'HEAD:{rel}'], cwd=ROOT, capture_output=True, check=True).stdout
    p = Path(__file__).resolve().parent / '__pycache__' / f'_before_{name}.nbt'
    p.parent.mkdir(exist_ok=True)
    p.write_bytes(data)
    return p


def crop(t, cx, cz, r, y0, y1):
    c = S.T(t.id, 2 * r + 1, y1 - y0 + 1, 2 * r + 1, 0)
    for (x, y, z), k in t.b.items():
        if abs(x - cx) <= r and abs(z - cz) <= r and y0 <= y <= y1:
            c.b[(x - cx + r, y - y0, z - cz + r)] = k
    return c


def clusters(t, k=2, r=6):
    """Up to k centres where the most sky-visible gore blocks gather, well apart."""
    pts = [(x, y, z) for (x, y, z), v in t.b.items() if v.split('|')[0] in GORE]
    def open_above(x, y, z):
        return not any((k := t.b.get((x, yy, z))) and k not in ('air', 'cave_air') and S.full_cube(k) for yy in range(y + 1, t.sy))
    seen = [p for p in pts if open_above(*p)]
    pts = seen or pts
    out = []
    for _ in range(k):
        best = None
        for x, y, z in pts:
            if any(abs(x - a) < r * 1.5 and abs(z - c) < r * 1.5 for a, _, c in out):
                continue
            n = sum(1 for a, b, c in pts if abs(a - x) <= r and abs(c - z) <= r)
            if best is None or n > best[0]:
                best = (n, (x, y, z))
        if best is None:
            break
        out.append(best[1])
    return out


def font(size):
    try:
        return ImageFont.truetype('arial.ttf', size)
    except Exception:
        return ImageFont.load_default()


def review(names, folder=None):
    tiles = []
    for name in names:
        after_path = STRUCT / (name + '.nbt')
        if not after_path.exists():
            continue
        _, after = load(after_path, name)
        _, before = load(before_file(name, folder), name)
        for i, (x, y, z) in enumerate(clusters(after)):
            r = 6
            y0 = max(0, y - 2)
            y1 = min(after.sy - 1, y + 7)
            ims = []
            for t in (before, after):
                c = crop(t, x, z, r, y0, y1)
                ims.append(S.render(c, 0, scale=24, skip_skirt=False, bg=(24, 22, 30)))
            w = sum(im.width for im in ims) + 12
            h = max(im.height for im in ims) + 30
            tile = Image.new('RGB', (w, h), (14, 12, 18))
            d = ImageDraw.Draw(tile)
            xx = 0
            for label, im in zip(('before', 'after'), ims):
                tile.paste(im, (xx, 28))
                d.text((xx + 6, 4), f'{name}  ({x}, {y}, {z})  {label}', fill=(240, 225, 205), font=font(17))
                xx += im.width + 12
            tiles.append(tile)
            print('review', name, (x, y, z), flush=True)
    if not tiles:
        return
    cols = 2
    W = max(t.width for t in tiles)
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    H = sum(max(t.height for t in row) + 10 for row in rows)
    sheet = Image.new('RGB', (W * cols + 10, H + 40), (8, 8, 12))
    ImageDraw.Draw(sheet).text((10, 8), 'Noctis 0.3 gore pass: structure close-ups, before and after (pikes, pyres, gibbets, racks, remains, blood)',
                               fill=(255, 210, 140), font=font(20))
    y = 40
    for row in rows:
        x = 0
        for t in row:
            sheet.paste(t, (x, y))
            x += W + 10
        y += max(t.height for t in row) + 10
    out = ROOT / 'docs/gallery/structures-gore-0.3.png'
    sheet.save(out)
    print('wrote', out, sheet.size)


def main():
    args = [a for a in sys.argv[1:]]
    folder = None
    if '--before' in args:
        i = args.index('--before')
        folder = args[i + 1]
        del args[i:i + 2]
    if '--review' in args:
        args.remove('--review')
        review(args or [n for n in S.GORE_PLAN], folder)
        return
    for name in args or TARGETS:
        dress(name)


if __name__ == '__main__':
    main()
