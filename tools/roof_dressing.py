"""Upgrade the roofs of already-built templates to the tools/rooftop.py block family, in place.

Roof planes are found by shape, not by name: a bottom-half stair whose uphill neighbour (one block along its facing and one
up) or downhill neighbour is a stair of the same material and facing. Every such stair of a roof material (slate, shingle
wood or oxidised copper) becomes `<line>_shingle_stairs`; the lowest course becomes `<line>_eave_stairs` and gets a carved
bracket under the overhang; upside-down stairs under a roof stair (eaves and verges) follow; single ridge slabs become
`<line>_ridge_cap` with up-swept `<line>_ridge_end`s (and a weathervane on long ridges); a lone apex slab becomes a finial;
two-wide ridges become `<line>_ridge_half` pairs; core blocks under a ridge cap become shingle blocks.

Only palette entries and the cells it fills change. A template whose roofs were already converted has no vanilla roof
stairs left, so the script is idempotent and safe after a regeneration. Dungeons, Gehena and the other agents' templates
are not touched.

    python tools/roof_dressing.py                  all mapped templates
    python tools/roof_dressing.py vesper_town      only templates whose path contains the text
    python tools/roof_dressing.py --dry            count, write nothing
    python tools/roof_dressing.py --review         before/after renders into docs/gallery/roofs-0.3.png (with rooftop.py --review)
"""
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import nbtlib as nb

ROOT = Path(__file__).resolve().parents[1]
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
DIRS = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}

SLATE = {'deepslate_tile', 'deepslate_brick', 'polished_deepslate', 'cobbled_deepslate', 'blackstone', 'polished_blackstone',
         'polished_blackstone_brick'}
WOOD = {'spruce', 'dark_oak'}
COPPER = {'oxidized_cut_copper', 'weathered_cut_copper', 'exposed_cut_copper'}


def klass(base):
    return 'slate' if base in SLATE else 'wood' if base in WOOD else 'copper' if base in COPPER else None


# template -> {class: bloodline}. Keys match the file stem (or the town folder name for pieces under towns/).
PLAN = {
    'vesper_manor': dict(slate='vesper'), 'vesper_city': dict(slate='vesper'), 'blood_cathedral': dict(slate='vesper'),
    'vesper_town': dict(slate='vesper'), 'vesper_castle': dict(slate='vesper'),
    'arcanum_observatory': dict(copper='arcanum'), 'lilin_spire': dict(slate='lilin'), 'nightblade_hideout': dict(slate='nightblade'),
    'gunwarden_watchtower': dict(wood='gunwarden'), 'dawn_chapel': dict(copper='dawn'),
    'fang_hold': dict(slate='moonhowl', wood='frost'), 'frost_longhouse': dict(wood='frost', slate='moonhowl'),
    'frostfang_lodge': dict(wood='frost', slate='moonhowl'), 'hunter_village': dict(slate='dawn'),
    'dawn_bastion': dict(slate='dawn'),
}
WARD = {'vesper': dict(slate='vesper'), 'dawn': dict(slate='dawn'), 'frost': dict(slate='moonhowl', wood='frost')}


def targets():
    out = []
    for name, plan in PLAN.items():
        f = STRUCT / (name + '.nbt')
        if f.is_file():
            out.append((f, plan))
        folder = STRUCT / 'towns' / name
        if folder.is_dir():
            out += [(g, plan) for g in sorted(folder.glob('*.nbt'))]
    for f in sorted((STRUCT / 'wards').glob('*.nbt')):
        out.append((f, WARD[f.stem.split('_')[0]]))
    return out


def decode(path):
    t = nb.load(path)
    pal = []
    for c in t['palette']:
        props = {str(k): str(v) for k, v in c['Properties'].items()} if 'Properties' in c else {}
        pal.append((str(c['Name']).replace('minecraft:', '', 1) if str(c['Name']).startswith('minecraft:') else str(c['Name']), props))
    B = {}
    for b in t['blocks']:
        B[tuple(int(v) for v in b['pos'])] = pal[int(b['state'])]
    return t, B


def stair_base(name):
    return name[:-7] if name.endswith('_stairs') else None


def dress_blocks(B, size, plan, seed=0):
    """Returns {pos: (name, props)} of the cells to change."""
    out = {}

    def get(x, y, z):
        return B.get((x, y, z), ('air', {}))

    roofs = {}
    for (x, y, z), (name, pr) in B.items():
        base = stair_base(name)
        if not base or pr.get('half') != 'bottom' or klass(base) not in plan:
            continue
        dx, dz = DIRS[pr['facing']]
        # pitch 1 or 2: the next course is one or two blocks up
        near = [get(x + dx, y + dy, z + dz) for dy in (1, 2)] + [get(x - dx, y - dy, z - dz) for dy in (1, 2)]
        if any(n == name and p.get('facing') == pr['facing'] and p.get('half') == 'bottom' for n, p in near):
            roofs[(x, y, z)] = base
    # corners and short runs: bottom stairs of the same material touching a roof stair on the same level
    grew = True
    while grew:
        grew = False
        for (x, y, z), (name, pr) in B.items():
            if (x, y, z) in roofs:
                continue
            base = stair_base(name)
            if not base or pr.get('half') != 'bottom' or klass(base) not in plan:
                continue
            if any(roofs.get((x + dx, y, z + dz)) == base for dx, dz in DIRS.values()):
                roofs[(x, y, z)] = base
                grew = True
    if len(roofs) < 12:
        return out
    # top-half stairs directly under a roof stair: eave undersides and verges
    for (x, y, z), base in list(roofs.items()):
        n, pr = get(x, y - 1, z)
        if n == base + '_stairs' and pr.get('half') == 'top':
            roofs[(x, y - 1, z)] = base
    low = set()
    for (x, y, z), base in roofs.items():
        n, pr = B[(x, y, z)]
        if pr.get('half') != 'bottom':
            continue
        if not any(roofs.get((x + dx, y - dy, z + dz)) and B[(x + dx, y - dy, z + dz)][1].get('half') == 'bottom'
                   for dx in (-1, 0, 1) for dz in (-1, 0, 1) for dy in (1, 2)):
            low.add((x, y, z))
    for (x, y, z), base in roofs.items():
        n, pr = B[(x, y, z)]
        line = plan[klass(base)]
        kind = 'eave_stairs' if (x, y, z) in low else 'shingle_stairs'
        out[(x, y, z)] = (f'noctis:{line}_{kind}', dict(pr))
    # eave brackets on straight eaves
    for (x, y, z) in low:
        n, pr = B[(x, y, z)]
        if pr.get('shape', 'straight') != 'straight':
            continue
        fx, fz = DIRS[pr['facing']]
        base = roofs[(x, y, z)]
        line = plan[klass(base)]
        if get(x, y - 1, z)[0] in ('air', 'cave_air') and (x, y - 1, z) not in out:
            wall = get(x + fx, y - 1, z + fz)[0]
            if wall not in ('air', 'cave_air') and not wall.endswith(('_stairs', '_slab', '_fence', '_wall', 'glass_pane', 'door', 'trapdoor')):
                out[(x, y - 1, z)] = (f'noctis:{line}_eave_bracket', {'facing': OPP[pr['facing']]})
    # ridges
    def is_stair(p, f):
        r = roofs.get(p)
        return bool(r) and B[p][1].get('half') == 'bottom' and B[p][1].get('facing') == f

    ridges = {}
    for (x, y, z), (name, pr) in B.items():
        if not name.endswith('_slab') or pr.get('type') != 'bottom':
            continue
        base = name[:-5]
        if klass(base) not in plan:
            continue
        pairs = []
        for f, (dx, dz) in DIRS.items():
            if any(is_stair((x - dx, y - dy, z - dz), f) for dy in (1, 2)):
                pairs.append(f)
        axes = set()
        if 'north' in pairs and 'south' in pairs:
            axes.add('z')
        if 'east' in pairs and 'west' in pairs:
            axes.add('x')
        if len(axes) == 1:
            ridges[(x, y, z)] = (base, axes.pop())
        elif len(axes) == 2 or pairs:
            ridges[(x, y, z)] = (base, None)
    for (x, y, z), (base, axis) in ridges.items():
        line = plan[klass(base)]
        if axis is None:
            if sum(1 for dx, dz in DIRS.values() if (x + dx, y, z + dz) in ridges) == 0:
                out[(x, y, z)] = (f'noctis:{line}_finial', {'facing': 'north'})
            else:
                out[(x, y, z)] = (f'noctis:{line}_shingle_slab', {'type': 'bottom'})
            continue
        # wide ridge: another ridge slab beside it across the ridge line
        across = [(1, 0), (-1, 0)] if axis == 'z' else [(0, 1), (0, -1)]
        partner = [(dx, dz) for dx, dz in across if (x + dx, y, z + dz) in ridges]
        if partner:
            dx, dz = partner[0]
            outer = [nm for nm, v in DIRS.items() if v == (-dx, -dz)][0]
            out[(x, y, z)] = (f'noctis:{line}_ridge_half', {'facing': outer})
            continue
        along = [(0, -1), (0, 1)] if axis == 'z' else [(-1, 0), (1, 0)]
        names = ['north', 'south'] if axis == 'z' else ['west', 'east']
        open_ends = [nm for (dx, dz), nm in zip(along, names) if (x + dx, y, z + dz) not in ridges]
        if len(open_ends) == 1:
            out[(x, y, z)] = (f'noctis:{line}_ridge_end', {'facing': open_ends[0]})
        else:
            out[(x, y, z)] = (f'noctis:{line}_ridge_cap', {'facing': 'north' if axis == 'x' else 'east'})
    # core blocks under a cap, and weathervanes on long ridges
    for (x, y, z), (base, axis) in ridges.items():
        line = plan[klass(base)]
        n, pr = get(x, y - 1, z)
        names = {base, base + 's', base + '_planks', base + '_block'}
        if n in names:
            out[(x, y - 1, z)] = (f'noctis:{line}_shingle', {})
    # roof-skin blocks: spire ribs and hip lines made of full blocks touching two or more roof stairs on their level
    fams = {}
    for base in set(roofs.values()):
        for nm in (base, base + 's', base + '_planks', base + '_block'):
            fams[nm] = base
    for (x, y, z), (nm, pr) in B.items():
        base = fams.get(nm)
        if not base or (x, y, z) in out or klass(base) not in plan:
            continue
        touching = sum(1 for dx, dz in DIRS.values() if roofs.get((x + dx, y, z + dz)) == base)
        sky = any(get(x + dx, y + dy, z + dz)[0] in ('air', 'cave_air') for dx, dy, dz in ((0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)))
        if touching >= 2 and sky:
            out[(x, y, z)] = (f'noctis:{plan[klass(base)]}_shingle', {})
    caps = [p for p, (v, _) in ridges.items() if out.get(p, ('',))[0].endswith('_ridge_cap')]
    seen = set()
    for (x, y, z) in sorted(caps):
        if (x, y, z) in seen:
            continue
        axis = ridges[(x, y, z)][1]
        step = (1, 0) if axis == 'x' else (0, 1)
        run = [(x, y, z)]
        while (run[-1][0] + step[0], y, run[-1][2] + step[1]) in caps:
            run.append((run[-1][0] + step[0], y, run[-1][2] + step[1]))
        seen.update(run)
        if len(run) >= 9 and (hash((x, z, seed)) % 3 == 0):
            vx, vy, vz = run[len(run) // 2]
            if get(vx, vy + 1, vz)[0] in ('air', 'cave_air') and (vx, vy + 1, vz) not in out:
                line = plan[klass(ridges[(vx, vy, vz)][0])]
                out[(vx, vy + 1, vz)] = (f'noctis:{line}_weathervane', {'facing': 'north' if axis == 'x' else 'east'})
    return out


def write(t, B, changes, size):
    pal_idx = {}
    for i, c in enumerate(t['palette']):
        props = tuple(sorted((str(k), str(v)) for k, v in c['Properties'].items())) if 'Properties' in c else ()
        pal_idx[(str(c['Name']), props)] = i

    def index(name, props):
        full = name if ':' in name else 'minecraft:' + name
        key = (full, tuple(sorted(props.items())))
        if key not in pal_idx:
            comp = nb.Compound(Name=nb.String(full))
            if props:
                comp['Properties'] = nb.Compound({k: nb.String(v) for k, v in props.items()})
            t['palette'].append(comp)
            pal_idx[key] = len(t['palette']) - 1
        return pal_idx[key]

    sx, sy, sz = size
    by_pos = {tuple(int(v) for v in b['pos']): b for b in t['blocks']}
    for pos, (name, props) in changes.items():
        x, y, z = pos
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
            continue
        idx = index(name, props)
        if pos in by_pos:
            by_pos[pos]['state'] = nb.Int(idx)
        else:
            t['blocks'].append(nb.Compound(pos=nb.List[nb.Int]([nb.Int(x), nb.Int(y), nb.Int(z)]), state=nb.Int(idx)))


def dress(path, plan, dry=False):
    t, B = decode(path)
    size = tuple(int(v) for v in t['size'])
    changes = dress_blocks(B, size, plan, seed=len(path.name))
    if not changes:
        return Counter()
    kinds = Counter(v[0].split(':')[1].split('_', 1)[1] for v in changes.values())
    if not dry:
        write(t, B, changes, size)
        t.save(path, gzipped=True)
    return kinds


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    if '--review' in sys.argv:
        review(args)
        return
    total = Counter()
    for f, plan in targets():
        if args and not any(a in str(f) for a in args):
            continue
        k = dress(f, plan, dry)
        if k:
            print(f'{f.relative_to(STRUCT)}: ' + ', '.join(f'{n} {c}' for n, c in sorted(k.items())))
        total += k
    print('total:', dict(total))


# ---------------------------------------------------------------- review
SHOTS = [('vesper_manor', 'vesper_manor.nbt'), ('vesper_town', 'towns/vesper_town/manor.nbt'), ('dawn_bastion', 'towns/dawn_bastion/chapel.nbt'),
         ('frostfang_lodge', 'towns/frostfang_lodge/longhouses.nbt'), ('arcanum_observatory', 'arcanum_observatory.nbt'),
         ('nightblade_hideout', 'nightblade_hideout.nbt')]


def review(args):
    sys.path.insert(0, str(ROOT / 'tools'))
    import gore_dressing as G
    import structures as S
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype('arial.ttf', 18)
    tiles = []
    tmp = Path(tempfile.mkdtemp())
    for label, rel in SHOTS:
        if args and not any(a in label for a in args):
            continue
        cur = STRUCT / rel
        before = tmp / (label + '.nbt')
        res = subprocess.run(['git', 'show', 'HEAD:' + cur.relative_to(ROOT).as_posix()], cwd=ROOT, capture_output=True)
        before.write_bytes(res.stdout)
        ims = []
        for p in (before, cur):
            _, t = G.load(p, label)
            ymax = max(y for (_, y, _) in t.b) + 1
            ims.append(S.render(t, 0, scale=14 if t.sx < 60 else 10, skip_skirt=True))
        w = sum(i.width for i in ims) + 12
        h = max(i.height for i in ims) + 30
        tile = Image.new('RGB', (w, h), (14, 12, 18))
        d = ImageDraw.Draw(tile)
        x = 0
        for name, im in zip(('before', 'after'), ims):
            tile.paste(im, (x, 28))
            d.text((x + 6, 4), f'{label}  {name}', fill=(240, 225, 205), font=font)
            x += im.width + 12
        tiles.append(tile)
        print('review', label, flush=True)
    out = Path(tempfile.gettempdir()) / 'noctis-scratch' / 'roof_before_after'
    out.mkdir(exist_ok=True)
    for i, t in enumerate(tiles):
        t.save(out / f'{i}.png')


if __name__ == '__main__':
    main()
