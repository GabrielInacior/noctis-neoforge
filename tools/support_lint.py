"""Support lint: things that float, hover or fall because of how Minecraft treats a block.

    python tools/support_lint.py                 # all templates -> run/lint/support.json
    python tools/support_lint.py vesper_town     # templates whose path contains the word
    python tools/support_lint.py --fix [--dry]

  hover      a prop in the cell above a bottom slab, a bottom stair or a trapdoor: the surface is lower than the cell floor, so the prop
             hangs half a block (or a quarter) above it. Torches, lanterns and candles also cannot stand there in survival and pop off.
  gravity    sand, gravel, concrete powder, an anvil or one of the mod's falling sands with air below it: it falls the moment the piece loads.
  pop        carpet, pressure plate, rail, door, plant, standing banner or sign with air below it: the game removes it on the first update.
"""
import json
import re
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sgrid  # noqa: E402
import prop_lint as P  # noqa: E402

ROOT = HERE.parent
S = P.S
OUT = ROOT / 'run/lint'

FALLING = re.compile(r'^(sand|red_sand|gravel|suspicious_sand|suspicious_gravel|anvil|chipped_anvil|damaged_anvil|dragon_egg|blood_sand|bone_sand|ash_sand|salt_sand|dune_sand|ember_gravel|pale_gravel|mirror_sand)$|_concrete_powder$')
# a block that looks the same from ten metres and does not fall
STEADY = {'sand': 'smooth_sandstone', 'red_sand': 'smooth_red_sandstone', 'gravel': 'tuff', 'suspicious_sand': 'smooth_sandstone', 'suspicious_gravel': 'tuff',
          'blood_sand': 'red_terracotta', 'bone_sand': 'smooth_sandstone', 'ash_sand': 'light_gray_concrete', 'salt_sand': 'calcite', 'dune_sand': 'smooth_sandstone',
          'ember_gravel': 'blackstone', 'pale_gravel': 'tuff', 'mirror_sand': 'calcite'}
POPS = re.compile(r'(^|_)(rail|powered_rail|detector_rail|activator_rail)$|(_carpet|_pressure_plate|redstone_wire|^snow$|_sapling$|^short_grass$|^tall_grass$|^fern$|^dead_bush$)$|^(dandelion|poppy|azure_bluet|cornflower|allium|oxeye_daisy|lily_of_the_valley|red_mushroom|brown_mushroom)$')
LOW_TOP = re.compile(r'(_slab|_stairs|_trapdoor)$')
# decoration standing in a cell: anything the prop lint knows about, plus the vanilla small stuff
SMALL = re.compile(r'(candle|lantern|torch|skull|_head$|flower_pot|^potted_|brewing_stand|^cake$|bone_pile|scattered_bones|rib_bones|skeleton|stake|pike|ribcage|brazier|candelabra|candlestick|campfire|pyre|totem|gravestone|lamp)')


def low_top(g, p):
    """Height of the walkable surface of the block at p, below 1.0 when it is a partial block; None when full or empty."""
    s = g.at(p)
    if s in (None, -1):
        return None
    n = g.names[s]
    pr = g.pal[s][1]
    if n.endswith('_slab') and pr.get('type') == 'bottom':
        return 0.5
    if n.endswith('_stairs') and pr.get('half') == 'bottom':
        return 0.5
    if n.endswith('_trapdoor') and pr.get('half') == 'bottom' and pr.get('open') != 'true':
        return 0.19
    return None


def check(g):
    out = []
    for p, s in g.b.items():
        n = g.names[s]
        x, y, z = p
        below = (x, y - 1, z)
        if FALLING.search(n):
            if g.at(below) is not None and not g.occupied(below):
                out.append((p, n, 'gravity', 'air below a falling block'))
            continue
        if SMALL.search(n) and not (n.endswith('_slab') or n.endswith('_stairs')) and 'wall' not in n:
            h = low_top(g, below)
            if h is not None:
                out.append((p, n, 'hover', f'sits above a surface at {h}'))
        if POPS.search(n) and 'wall' not in n and g.pal[s][1].get('half') != 'upper':
            if g.at(below) is not None and not g.occupied(below):
                out.append((p, n, 'pop', 'air below'))
    return out


def valid_blocks():
    import glob
    import zipfile
    names = set()
    for j in glob.glob(str(ROOT / 'build/moddev/artifacts/minecraft-patched-*-merged.jar')):
        for n in zipfile.ZipFile(j).namelist():
            if n.startswith('assets/minecraft/blockstates/') and n.endswith('.json'):
                names.add('minecraft:' + n.rsplit('/', 1)[1][:-5])
        break
    for f in (ROOT / 'src/main/resources/assets/noctis/blockstates').glob('*.json'):
        names.add('noctis:' + f.stem)
    return names


def full_block_of(stairs, valid):
    """The full block that a stair is cut from, when the game knows it."""
    ns, _, base = stairs.partition(':')
    base = base[:-len('_stairs')]
    for cand in (base, base + 's', base + '_planks', base + '_block', base.replace('_brick', '_bricks'), base.replace('_tile', '_tiles')):
        if ns + ':' + cand in valid:
            return ns + ':' + cand
    return None


def plan(g, found, valid):
    ops = []
    for p, n, kind, why in found:
        x, y, z = p
        if kind == 'gravity':
            to = STEADY.get(n)
            if to is None and n.endswith('_concrete_powder'):
                to = n.replace('_powder', '')
            if to:
                ops.append(('set', p, ('noctis:' if to in ('smooth_sandstone',) and False else 'minecraft:') + to, {}))
        elif kind == 'hover':
            q = (x, y - 1, z)
            s = g.at(q)
            nm = g.pal[s][0]
            pr = {a: str(b) for a, b in g.pal[s][1].items()}
            if nm.endswith('_slab'):
                pr['type'] = 'double'
                pr['waterlogged'] = 'false'
                ops.append(('set', q, nm, pr))
            elif nm.endswith('_stairs'):
                full = full_block_of(nm, valid)
                if full:
                    ops.append(('set', q, full, {}))
                else:
                    ops.append(('remove', p))
            else:
                ops.append(('remove', p))
        elif kind == 'pop':
            sidx = g.b[p]
            full_names = [g.pal[g.b[q]][0] for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)) if q in g.b and g.full(q)]
            carpetish = n.endswith(('_carpet', '_pressure_plate')) or n in ('snow', 'moss_carpet')
            up = (x, y + 1, z)
            # a carpet that stands where the floor should be (the floor block is missing under the rug): put the floor back and lay the carpet on it
            same = sum(1 for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)) if g.name(q) == n)
            if carpetish and full_names and len(full_names) + same >= 3 and g.at(up) is not None and not g.occupied(up):
                floor = max(set(full_names), key=full_names.count)
                ops.append(('put', up, g.pal[sidx][0], {a: str(b_) for a, b_ in g.pal[sidx][1].items()}))
                ops.append(('put', p, floor, {a: str(b_) for a, b_ in g.pal[g.b[next(q for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)) if q in g.b and g.pal[g.b[q]][0] == floor)]][1].items()}))
            else:
                ops.append(('remove', p))
    return ops


def fixone(args):
    path, valid = args
    size, pal, blocks = sgrid.load(path)
    g = P.sgrid_grid(size, pal, blocks)
    found = check(g)
    if not found:
        return str(path), 0, []
    return str(path), len(found), plan(g, found, valid)


def work(path):
    try:
        size, pal, blocks = sgrid.load(path)
    except Exception as e:  # noqa: BLE001
        return str(path), 'error ' + str(e), [], None
    g = P.sgrid_grid(size, pal, blocks)
    return str(Path(path).relative_to(S)).replace('\\', '/')[:-4], None, check(g), None


def main():
    args = sys.argv[1:]
    only = [a for a in args if not a.startswith('--')]
    files = sorted(S.rglob('*.nbt'))
    if only:
        files = [f for f in files if any(o in str(f).replace('\\', '/') for o in only)]
    OUT.mkdir(parents=True, exist_ok=True)
    per, kinds, names = {}, Counter(), Counter()
    with Pool(8) as pool:
        for rel, err, found, _ in pool.imap_unordered(work, files, chunksize=6):
            if found:
                per[rel] = [(list(p), n, k, w) for p, n, k, w in found]
                for _p, n, k, _w in found:
                    kinds[k] += 1
                    names[(k, n)] += 1
    if '--fix' in args:
        dry = '--dry' in args
        valid = valid_blocks()
        with Pool(6) as pool:
            rows = pool.map(fixone, [(f, valid) for f in files], chunksize=4)
        k2, total = Counter(), 0
        for path, nfound, ops in rows:
            for o in ops:
                k2[o[0]] += 1
            if ops and not dry:
                total += P.apply(Path(path), ops)
        print('ops', dict(k2), '(dry run)' if dry else f'applied {total}')
        return
    json.dump(per, open(OUT / 'support.json', 'w'), indent=1)
    print(len(files), 'templates;', dict(kinds), 'in', len(per), 'templates')
    for (k, n), c in names.most_common(40):
        print(f'  {c:6d} {k:8s} {n}')


if __name__ == '__main__':
    main()
