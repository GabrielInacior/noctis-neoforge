"""Before/after close-ups of the redressed structures (used by redress.py --review).

For each structure the rooms that received the most pieces are cropped with their ceiling cut away, drawn
before and after with the textured renderer and put side by side with a caption that says what the room is
and why it holds what it holds. Writes docs/gallery/redress-0.3.png (or --out FILE) for the structures named on
the command line (all planned ones by default).
"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S  # noqa: E402
import city_dressing as E  # noqa: E402
import redress as R  # noqa: E402
import redress_plans as RP  # noqa: E402

OUT = E.ROOT / 'docs/gallery/redress-0.3.png'
WHY = {
    'chapel': 'chapel: the pews were there; added aisle carpet, a lectern at the head, candle racks, saints in the corners',
    'crypt': 'crypt: coffins in rows with the foot to the wall and a free cell beside each, standing coffins in niches, bones on shelves',
    'bedroom': 'bedchamber: the lying coffin foot to the wall, wardrobe, mirror and hearth where the occupants dress',
    'guest': 'guest room: a canopy bed with a wardrobe and a mirror',
    'dormitory': 'dormitory: beds in a row along the walls, racks for what the sleepers carry',
    'library': 'library: bookcase rows along the walls, globe and map table in the middle, ladders and lecterns',
    'study': 'study: a map table, shelves, a globe and the alchemist shelf',
    'observatory': 'observatory: orrery under the dome, globe, charts and scroll racks',
    'forge': 'forge: hearth and bellows on the wall, anvils in the middle, ingots and tools within reach',
    'armoury': 'armoury: armour stands and racks along the walls, a bench in the middle',
    'kitchen': 'kitchen: cauldron in the middle, barrels, crates and sacks on the walls, racks for drying',
    'store': 'store: barrels, crates and sacks against the walls, nothing in the middle',
    'alchemy': 'alchemy: shelves of vials, a crucible in the middle',
    'prison': 'prison: cages on the walls, a slab in the middle, the tools on the wall',
    'hall': 'hall: the signature pieces of the house along the walls, seating and a rug in the middle',
    'music': 'music room: piano, harpsichord and gramophone on the walls, tea tables on the rug',
    'shrine': 'shrine: candle racks, a statue and a kneeler',
    'den': 'lodge: hearth in the middle, pelts, bedding, drying racks and a totem',
    'watch': 'guard room: bunks, rifle racks and armour stands',
    'mortuary': 'mortuary: slabs in the middle, ossuary shelves, reliquary niches, standing coffins',
}


def font(size):
    try:
        return ImageFont.truetype('arial.ttf', size)
    except Exception:
        return ImageFont.load_default()


def crop(t, x0, x1, z0, z1, y0, y1):
    c = S.T(t.id, x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1, 0)
    for (x, y, z), k in t.b.items():
        if x0 <= x <= x1 and z0 <= z <= z1 and y0 <= y <= y1:
            c.b[(x - x0, y - y0, z - z0)] = k
    return c


WIN = 15
SCALE = 16
COLS = 3


def window(room, ctx, size=None):
    size = size or WIN
    pts = [(p[0], p[2]) for p in ctx.placed if p in room.cells]
    cx, cz = (int(round(sum(a for a, _ in pts) / len(pts))), int(round(sum(b for _, b in pts) / len(pts)))) if pts else (int(round(room.cx)), int(round(room.cz)))
    r = size // 2
    x0, x1 = max(0, cx - r), min(ctx.sx - 1, cx + r)
    z0, z1 = max(0, cz - r), min(ctx.sz - 1, cz + r)
    return x0, x1, z0, z1


def pieces_in(ctx, room):
    n = Counter()
    for pos, k in ctx.placed.items():
        if pos in room.cells or (pos[1] == room.y and (pos[0], pos[1], pos[2]) in room.cells):
            b = E.base(k)
            if b.startswith('noctis:') and 'rug_' not in b and not b.endswith('_carpet') and 'half=upper' not in k and 'part=head' not in k:
                n[b[7:]] += 1
    return n


def tile(ctx, room, before_b, title, why='', scale=None):
    scale = scale or SCALE
    x0, x1, z0, z1 = window(room, ctx)
    y0 = room.y - 1
    y1 = room.y + max(2, min(room.clear, 8)) - 1
    ims = []
    for b in (before_b, ctx.t.b | ctx.placed):
        t = S.T('x', ctx.sx, ctx.sy, ctx.sz, 0)
        t.b = b
        ims.append(S.render(crop(t, x0, x1, z0, z1, y0, y1), 0, scale=scale, skip_skirt=False, bg=(24, 22, 30)))
    w = sum(i.width for i in ims) + 8
    h = max(i.height for i in ims) + 62
    out = Image.new('RGB', (w, h), (14, 12, 18))
    d = ImageDraw.Draw(out)
    d.text((6, 4), title, fill=(255, 215, 150), font=font(15))
    d.text((6, 24), why, fill=(215, 205, 190), font=font(12))
    x = 0
    for name, im in zip(('before', 'after'), ims):
        out.paste(im, (x, 58))
        d.text((x + 6, 44), name, fill=(170, 160, 150), font=font(12))
        x += im.width + 8
    return out


def one(args):
    key, rel, plan, src, per = args
    path = (Path(src) / rel) if src else (R.STRUCT / rel)
    f, t = E.GD.load(path, path.stem)
    if E.dressed(f):
        return key, []
    before = dict(t.b)
    ctx = R.Deep(f, t, path.stem, key, plan)
    log = R.dress_ctx(ctx, plan)
    scored = []
    for room, role, name in log:
        pc = pieces_in(ctx, room)
        scored.append((sum(pc.values()), room, name or role, pc))
    scored.sort(key=lambda s: -s[0])
    seen, out = set(), []
    for n, room, name, pc in scored:
        if n < 3 or name in seen:
            continue
        seen.add(name)
        top = ', '.join(f'{k.replace("_", " ")} x{v}' if v > 1 else k.replace('_', ' ') for k, v in pc.most_common(5))
        why = WHY.get(name, name)
        if name == 'bedroom' and not any('coffin' in k for k in pc):
            why = 'sleeping quarters: beds against the walls with the storage and light of the household that sleeps here'
        cap = f'{key}  /  {name}'
        out.append((cap, top, tile(ctx, room, before, cap, why)))
        if len(out) >= per:
            break
    return key, out


def review(args, src=None):
    out = OUT
    per = 2
    if '--out' in args:
        i = args.index('--out')
        out = Path(args[i + 1])
        del args[i:i + 2]
    if '--per' in args:
        i = args.index('--per')
        per = int(args[i + 1])
        del args[i:i + 2]
    if '--scale' in args:
        i = args.index('--scale')
        globals()['SCALE'] = int(args[i + 1])
        del args[i:i + 2]
    if '--cols' in args:
        i = args.index('--cols')
        globals()['COLS'] = int(args[i + 1])
        del args[i:i + 2]
    plans = RP.plans()
    if not args:
        args = [k for k in plans if not k.startswith('wards/')] + ['wards/vesper_forge', 'wards/frost_archive', 'wards/dawn_seat0', 'wards/vesper_distillery']
        per = 1
    work = [(key, rel, plan, src, per) for key, (rel, plan) in plans.items() if key in args]
    from multiprocessing import Pool
    with Pool(min(10, len(work))) as pool:
        res = dict(pool.imap_unordered(one, work))
    rows = []
    for key in [w[0] for w in work]:
        for cap, top, im in res.get(key, []):
            rows.append((cap, top, im))
    if not rows:
        print('nothing to show')
        return
    cols = COLS
    cw = max(r[2].width for r in rows)
    ch = max(r[2].height for r in rows) + 24
    sheet = Image.new('RGB', (cols * (cw + 10) + 10, ((len(rows) + cols - 1) // cols) * (ch + 10) + 60), (8, 8, 12))
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), 'Noctis 0.3 redress: rooms of the existing structures before (left) and after (right) the pass, ceiling cut away', fill=(255, 210, 140), font=font(22))
    for i, (cap, top, im) in enumerate(rows):
        x, y = 10 + (i % cols) * (cw + 10), 50 + (i // cols) * (ch + 10)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + im.height + 2), top, fill=(170, 160, 150), font=font(12))
    if max(sheet.size) > 7800:
        sheet.thumbnail((7800, 7800))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print('wrote', out, sheet.size, len(rows), 'rooms')
