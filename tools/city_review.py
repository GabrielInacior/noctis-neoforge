"""Before/after close-ups of the dressed settlements (used by city_dressing.py --review).

For every city the busiest street corner and the busiest room are cropped from the dressed template
and from the undressed one (git HEAD, or --before DIR), rendered with the textured renderer and put
side by side into docs/gallery/cities-unique-0.3.png.
"""
import subprocess
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S
import gore_dressing as GD
import city_dressing as E
import city_plans as PL

ROOT = E.ROOT
OUT = ROOT / 'docs/gallery/cities-unique-0.3.png'
ROWS = Path(__file__).resolve().parent / '__pycache__' / 'city_rows'
TITLES = {'vesper_town': 'Vesper Town', 'vesper_castle': 'Vesper Castle', 'frostfang_lodge': 'Frostfang Lodge', 'dawn_bastion': 'Dawn Bastion',
          'thorn_capital': 'Thorn Capital', 'pale_necropolis': 'Pale Necropolis', 'cinder_forge_city': 'Cinder Forge City', 'ashen_warcamp': 'Ashen Warcamp',
          'penitent_fortress': 'Penitent Fortress'}


def font(size):
    try:
        return ImageFont.truetype('arial.ttf', size)
    except Exception:
        return ImageFont.load_default()


def crop(t, cx, cz, r, y0, y1):
    c = S.T(t.id, 2 * r + 1, y1 - y0 + 1, 2 * r + 1, 0)
    for (x, y, z), k in t.b.items():
        if abs(x - cx) <= r and abs(z - cz) <= r and y0 <= y <= y1:
            c.b[(x - cx + r, y - y0, z - cz + r)] = k
    return c


def pieces_of(t):
    out = []
    for (x, y, z), k in t.b.items():
        n = E.base(k)
        if n.startswith('noctis:') and n[7:] in E.KINDS and 'rug_' not in n and not n.endswith('_carpet'):
            if '|' in k and 'half=upper' in k:
                continue
            out.append((x, y, z, n[7:]))
    return out


def hotspots(t, r=7):
    """(score, x, y, z, indoors) windows with the most distinct pieces, best first."""
    ps = pieces_of(t)
    if not ps:
        return []
    solid = {}

    def covered(x, y, z):
        key = (x, z)
        if key not in solid:
            solid[key] = sorted(yy for yy in range(t.sy) if (lambda k: k and E.base(k) not in E.AIR and S.full_cube(k))(t.b.get((x, yy, z))))
        return any(yy > y + 2 for yy in solid[key])
    cands = []
    for (x, y, z, n) in ps:
        near = [p for p in ps if abs(p[0] - x) <= r and abs(p[2] - z) <= r and abs(p[1] - y) <= 4]
        kinds = {p[3] for p in near}
        score = len(kinds) * 4 + len(near)
        cands.append((score, x, y, z, covered(x, y, z)))
    cands.sort(reverse=True)
    out = []
    for c in cands:
        if all(abs(c[1] - o[1]) > r or abs(c[3] - o[3]) > r for o in out):
            out.append(c)
    return out


def before_tmpl(city, name, folder):
    if folder:
        return Path(folder) / city / (('_mono_' + city + '.nbt') if name == 'mono' else name + '.nbt')
    rel = f'src/main/resources/data/noctis/structure/' + (f'{city}.nbt' if name == 'mono' else f'towns/{city}/{name}.nbt')
    data = subprocess.run(['git', 'show', f'HEAD:{rel}'], cwd=ROOT, capture_output=True, check=True).stdout
    p = Path(__file__).resolve().parent / '__pycache__' / f'_before_{city}_{name}.nbt'
    p.parent.mkdir(exist_ok=True)
    p.write_bytes(data)
    return p


def tile(label, before, after, cx, cz, y0, y1, r=7, scale=24):
    ims = []
    for t in (before, after):
        c = crop(t, cx, cz, r, y0, y1)
        ims.append(S.render(c, 0, scale=scale, skip_skirt=False, bg=(24, 22, 30)))
    w = sum(i.width for i in ims) + 10
    h = max(i.height for i in ims) + 30
    out = Image.new('RGB', (w, h), (14, 12, 18))
    d = ImageDraw.Draw(out)
    x = 0
    for name, im in zip(('before', 'after'), ims):
        out.paste(im, (x, 30))
        d.text((x + 6, 6), f'{label}  {name}', fill=(240, 225, 205), font=font(16))
        x += im.width + 10
    return out


def review(args):
    src = dressed = None
    args = list(args)
    if '--before' in args:
        i = args.index('--before')
        src = args[i + 1]
        del args[i:i + 2]
    if '--after' in args:
        i = args.index('--after')
        dressed = Path(args[i + 1])
        del args[i:i + 2]
    cities = args or list(PL.CITIES)
    rows = []
    for city in cities:
        names = ['mono'] + [p.stem for p in sorted((E.STRUCT / 'towns' / city).glob('*.nbt'))]
        best_out, best_in = None, None
        for name in names:
            if dressed:
                ap = dressed / city / (('_mono_' + city + '.nbt') if name == 'mono' else name + '.nbt')
            else:
                ap = E.STRUCT / (f'{city}.nbt' if name == 'mono' else f'towns/{city}/{name}.nbt')
            if not ap.exists():
                continue
            _, after = GD.load(ap, name)
            for h in hotspots(after)[:4]:
                if h[4] and (best_in is None or h[0] > best_in[0][0]):
                    best_in = (h, name, after)
                if not h[4] and (best_out is None or h[0] > best_out[0][0]):
                    best_out = (h, name, after)
        row = []
        for tag, best in (('street', best_out), ('room', best_in)):
            if not best:
                continue
            (score, x, y, z, indoors), name, after = best
            _, before = GD.load(before_tmpl(city, name, src), name)
            y0 = y - 1
            y1 = y + (4 if indoors else 6)
            row.append(tile(f'{TITLES[city]} / {name} ({tag})', before, after, x, z, y0, y1))
            print('review', city, name, tag, (x, y, z), score, flush=True)
        if row:
            w = sum(t.width for t in row) + 10 * len(row)
            im = Image.new('RGB', (w, max(t.height for t in row)), (8, 8, 12))
            x = 0
            for t in row:
                im.paste(t, (x, 0))
                x += t.width + 10
            ROWS.mkdir(exist_ok=True)
            im.save(ROWS / f'{city}.png')
    rows = [Image.open(ROWS / f'{c}.png') for c in PL.CITIES if (ROWS / f'{c}.png').exists()]
    if len(rows) < len(PL.CITIES):
        print('rows ready:', len(rows), 'of', len(PL.CITIES))
        return
    W = max(r.width for r in rows)
    H = sum(r.height + 10 for r in rows)
    sheet = Image.new('RGB', (W, H + 50), (8, 8, 12))
    ImageDraw.Draw(sheet).text((10, 10), 'Noctis 0.3 unique cities: the busiest street corner and room of every settlement, before (left) and after the salon pass (right)',
                               fill=(255, 210, 140), font=font(22))
    y = 50
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 10
    if max(sheet.size) > 7800:
        sheet.thumbnail((7800, 7800))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print('wrote', OUT, sheet.size)
