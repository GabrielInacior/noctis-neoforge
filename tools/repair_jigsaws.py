"""Tiled dungeons (tools/dungeons.py): every child tile must still be reachable through its parent's jigsaw.

A later pass that rewrites a template can overwrite the parent side of a connector. Nothing fails then: the game simply never places
that tile, and every tile behind it (gallows_fort placed 11 of its 18, blood_citadel 14 of 17, bone_basilica 17 of 19; found by
tools/ground_probe.py). The child side still carries the connector's name and faces its parent, so the lost half can be rebuilt exactly:
it sits in the neighbouring tile, in the cell that touches the child's connector, and becomes the block that is there now.

    python tools/repair_jigsaws.py            repair every dungeon
    python tools/repair_jigsaws.py --check    exit 1 when a connector is missing (part of tools/check.py)
"""
import json
import math
import re
import sys
from pathlib import Path

import nbtlib
from nbtlib import Compound, Int, List, String

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'src/main/resources/data/noctis'
POOLS = DATA / 'worldgen/template_pool'
STEP = {'east': (0, 1), 'west': (0, -1), 'up': (1, 1), 'down': (1, -1), 'south': (2, 1), 'north': (2, -1)}
OPPOSITE = {'east': 'west', 'west': 'east', 'up': 'down', 'down': 'up', 'south': 'north', 'north': 'south'}


def locations(pool_file):
    return [e['element']['location'].split(':', 1)[1] for e in json.loads(pool_file.read_text(encoding='utf-8'))['elements']]


def connectors(f):
    pal = f['palette']
    for i, b in enumerate(f['blocks']):
        s = pal[int(b['state'])]
        if str(s['Name']) == 'minecraft:jigsaw':
            yield i, tuple(int(v) for v in b['pos']), str(s['Properties']['orientation']).split('_')[0], b['nbt']


def state_text(s):
    pr = s.get('Properties')
    return str(s['Name']) + ('[' + ','.join(f'{k}={v}' for k, v in pr.items()) + ']' if pr else '')


def palette_index(f, name, orientation):
    for i, s in enumerate(f['palette']):
        if str(s['Name']) == name and str(s.get('Properties', {}).get('orientation', '')) == orientation:
            return i
    f['palette'].append(Compound(Name=String(name), Properties=Compound(orientation=String(orientation))))
    return len(f['palette']) - 1


def dungeon(sid, check):
    files, tile_locs = {}, {}
    for pf in sorted((POOLS / 'dungeons' / sid).glob('*.json')):
        k = tuple(int(v) for v in re.fullmatch(r't(-?\d+)_(-?\d+)_(-?\d+)', pf.stem).groups())
        tile_locs[k] = locations(pf)
    start_locs = locations(POOLS / f'{sid}.json')
    for loc in start_locs + [l for v in tile_locs.values() for l in v]:
        files[loc] = nbtlib.load(DATA / 'structure' / f'{loc}.nbt')
    present = {str(n['target']) for f in files.values() for _, _, _, n in connectors(f)}
    missing = []
    for k, locs in tile_locs.items():
        f = files[locs[0]]
        for _, pos, front, n in connectors(f):
            name = str(n['name'])
            if str(n['pool']) != 'minecraft:empty' or name in present or not name.startswith(f'noctis:{sid}/c'):
                continue
            missing.append((k, pos, front, name))
    if check or not missing:
        return missing, files
    changed = set()
    for k, pos, front, name in missing:
        axis, sign = STEP[front]
        parent = list(k)
        parent[axis] += sign
        parent = tuple(parent)
        # the start tile is the one grid cell without a pool of its own
        locs = tile_locs.get(parent, start_locs)
        back = OPPOSITE[front]
        for loc in locs:
            f = files[loc]
            size = [int(v) for v in f['size']]
            at = list(pos)
            at[axis] = 0 if sign > 0 else size[axis] - 1
            entry = next((b for b in f['blocks'] if [int(v) for v in b['pos']] == at), None)
            final = state_text(f['palette'][int(entry['state'])]) if entry is not None else 'minecraft:air'
            if final.startswith('minecraft:jigsaw'):
                raise SystemExit(f'{sid}: two connectors on one cell in {loc} at {at}')
            if entry is None:
                entry = Compound(pos=List[Int](at), state=Int(0))
                f['blocks'].append(entry)
            ori = f'{back}_north' if back in ('up', 'down') else f'{back}_up'
            entry['state'] = Int(palette_index(f, 'minecraft:jigsaw', ori))
            entry['nbt'] = Compound(id=String('minecraft:jigsaw'), name=String(name.replace('/c', '/p', 1) if '/c' not in sid else name + 'p'), target=String(name),
                                    pool=String('noctis:dungeons/%s/t%d_%d_%d' % ((sid,) + k)), final_state=String(final),
                                    joint=String('aligned' if back in ('up', 'down') else 'rollable'), placement_priority=Int(0), selection_priority=Int(0))
            changed.add(loc)
    for loc in changed:
        files[loc].save(DATA / 'structure' / f'{loc}.nbt', gzipped=True)
    return missing, files


def reach(sid, files, check):
    """The structure's horizontal distance box must hold every tile whole, or the game drops the tiles outside it (tiles of negative
    grid index stick out left or north of the footprint: blood_citadel lost three of them, bone_basilica two)."""
    tiles = {}
    for pf in (POOLS / 'dungeons' / sid).glob('*.json'):
        k = tuple(int(v) for v in pf.stem[1:].split('_'))
        tiles[k] = [int(v) for v in files[locations(pf)[0]]['size']]
    tiles_start = [int(v) for v in files[locations(POOLS / f'{sid}.json')[0]]['size']]
    xs, zs = [k[0] for k in tiles], [k[2] for k in tiles]
    grid = {(x, y, z) for x in range(min(xs), max(xs) + 1) for y in range(0, max(k[1] for k in tiles) + 1) for z in range(min(zs), max(zs) + 1)}
    sizes_x = {k[0]: s[0] for k, s in tiles.items()}
    sizes_z = {k[2]: s[2] for k, s in tiles.items()}
    # the start tile: the bottom cell with no pool of its own next to the tiles its connectors name
    f = files[locations(POOLS / f'{sid}.json')[0]]
    start = None
    for _, _, front, n in connectors(f):
        pool = str(n['pool'])
        if pool != 'minecraft:empty':
            k = [int(v) for v in pool.rsplit('/t', 1)[1].split('_')]
            axis, sign = STEP[front]
            k[axis] -= sign
            start = tuple(k)
            break
    if start is None:
        return 0
    assert start in grid, (sid, start)
    sizes_x.setdefault(start[0], tiles_start[0])
    sizes_z.setdefault(start[2], tiles_start[2])
    full_x, full_z = max(sizes_x.values()), max(sizes_z.values())

    def span(i, sizes, full):
        lo = i * full
        return lo, lo + sizes[i]
    sx, sz = span(start[0], sizes_x, full_x), span(start[2], sizes_z, full_z)
    cx, cz = (sx[0] + sx[1] - 1) / 2, (sz[0] + sz[1] - 1) / 2
    need = 0
    for k in tiles:
        a, b = span(k[0], sizes_x, full_x), span(k[2], sizes_z, full_z)
        need = max(need, cx - a[0], a[1] - cx, cz - b[0], b[1] - cz)
    need = int(math.ceil(need)) + 2
    path = DATA / f'worldgen/structure/{sid}.json'
    d = json.loads(path.read_text(encoding='utf-8'))
    have = d['max_distance_from_center']
    have_h = have['horizontal'] if isinstance(have, dict) else have
    if have_h >= need:
        return 0
    limit = 128 if d.get('terrain_adaptation', 'none') == 'none' else 116
    assert need <= limit, (sid, need, limit)
    if not check:
        if isinstance(have, dict):
            have['horizontal'] = need
        else:
            d['max_distance_from_center'] = need
        path.write_text(json.dumps(d, indent=2), encoding='utf-8')
    print(f'{sid}: distance box {have_h}, needs {need}' + ('' if check else ' (written)'))
    return 1


def main():
    check = '--check' in sys.argv
    ids = [a for a in sys.argv[1:] if not a.startswith('-')] or sorted(p.name for p in (POOLS / 'dungeons').iterdir())
    bad = 0
    for sid in ids:
        missing, files = dungeon(sid, check)
        bad += reach(sid, files, check)
        if missing:
            bad += len(missing)
            print(f'{sid}: {len(missing)} connector(s) {"missing" if check else "rebuilt"}: ' + ', '.join('t%d_%d_%d' % m[0] for m in missing))
    print(f'{len(ids)} dungeons, {bad} connectors or distance boxes {"wrong" if check else "fixed"}')
    sys.exit(1 if check and bad else 0)


if __name__ == '__main__':
    main()
