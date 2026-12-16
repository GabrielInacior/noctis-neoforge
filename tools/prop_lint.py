"""Floating-prop lint: lanterns, chandeliers, skeletons, stakes, pikes, sconces and the other small dressing that must hang from something,
stand on something or sit against a wall.

    python tools/prop_lint.py                    # report on every template -> run/lint/props.json
    python tools/prop_lint.py vesper_town        # templates whose path contains the word
    python tools/prop_lint.py --fix [--dry]      # lower, bridge with chains, or remove what floats
"""
import json
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sgrid  # noqa: E402

ROOT = HERE.parent
S = ROOT / 'src/main/resources/data/noctis/structure'
OUT = ROOT / 'run/lint'

HANG = re.compile(r'(chandelier|gibbet_cage|meat_hook|lantern_string|hanging_)')
WALL = re.compile(r'(chained_skeleton|sconce|wall_torch|wall_crucifix|trophy|wall_skull|_wall_head|ossuary_shelf|candle_rack)')
STAND = re.compile(r'(street_lamp|_lamp$|brazier|candelabra|candlestick|head_pike|skull_pike|_pike$|stake|skull_pile|skull_candles|scattered_bones|bone_pile|slumped_skeleton|skeleton_remains|skeleton_skull|ribcage|rib_bones|bone_totem|totem_pole|^pyre$|gravestone|bone_campfire|bone_stalagmite|bone_reed|warding_lantern|^candle$|_candle$|^torch$|_torch$|lantern$|campfire|cross$)')
# lanterns exist both standing and hanging: the `hanging` property decides
HORIZ = {'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}


def nm(name):
    return name.split(':', 1)[1] if ':' in name else name


def kind_of(name, props):
    if name in ('wall_torch', 'soul_wall_torch') or 'wall_skull' in name:
        return 'wall'
    if name in ('lantern', 'soul_lantern') or name.endswith('_lantern'):
        return 'hang' if props.get('hanging') == 'true' else 'stand'
    if name.endswith('_chain') or name == 'iron_chain' or name == 'chain':
        return 'chain'
    if HANG.search(name):
        return 'hang'
    if WALL.search(name):
        return 'wall'
    if STAND.search(name):
        return 'stand'
    return None


def check(g):
    """Returns [(pos, name, kind, why)] for props that hold on to nothing."""
    out = []
    for p, s in g.b.items():
        name = g.names[s]
        props = g.pal[s][1]
        k = kind_of(name, props)
        if k is None:
            continue
        x, y, z = p
        # a neighbour outside the piece is unknown (the next tile may hold the wall or floor): it never counts as a defect
        def occ(q):
            return g.at(q) is None or g.occupied(q)

        def full(q):
            return g.at(q) is None or g.full(q)

        if k == 'stand':
            if not occ((x, y - 1, z)):
                out.append((p, name, k, 'nothing underneath'))
        elif k == 'hang':
            if not occ((x, y + 1, z)):
                out.append((p, name, k, 'nothing above'))
        elif k == 'chain':
            axis = props.get('axis', 'y')
            ends = {'y': ((x, y + 1, z), (x, y - 1, z)), 'x': ((x + 1, y, z), (x - 1, y, z)), 'z': ((x, y, z + 1), (x, y, z - 1))}[axis]
            if not occ(ends[0]) and not occ(ends[1]):
                out.append((p, name, k, f'chain along {axis} holds nothing'))
        elif k == 'wall':
            # a wall prop may sit on a wall, a post, a shelf or the floor under it: only one with nothing on any side floats
            near = [(x + a, y + b, z + c) for a, b, c in HORIZ.values()]
            if not any(full(q) or occ(q) for q in near) and not occ((x, y + 1, z)) and not occ((x, y - 1, z)):
                out.append((p, name, k, 'nothing touches it'))
    return out


def work(path):
    try:
        size, pal, blocks = sgrid.load(path)
    except Exception as e:  # noqa: BLE001
        return str(path), 'error ' + str(e), []
    g = sgrid_grid(size, pal, blocks)
    return str(Path(path).relative_to(S)).replace('\\', '/')[:-4], None, check(g)


def sgrid_grid(size, pal, blocks):
    sys.path.insert(0, str(HERE))
    import structure_lint
    return structure_lint.Grid(size, pal, blocks)


HDIR = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
LIGHT_SCONCE = {'vesper': 'vesper', 'strigoi': 'vesper', 'lilin': 'vesper', 'draugr': 'vesper', 'nightblade': 'vesper', 'dawn': 'dawn', 'gunwarden': 'dawn',
                'arcanum': 'dawn', 'frost': 'frost', 'moonhowl': 'frost', 'thornhide': 'frost', 'bjorn': 'bjorn', 'bloodmaw': 'bjorn'}
LIGHTS = re.compile(r'(lantern|candle|torch|street_lamp|_lamp$)')


def wall_light(name, facing, valid):
    """A light that really hangs on a wall: a faction sconce, or the vanilla wall torch."""
    bare = name.split(':')[-1]
    pre = bare.split('_')[0]
    sc = LIGHT_SCONCE.get(pre)
    if sc and 'noctis:' + sc + '_sconce' in valid and 'candle' not in bare:
        return 'noctis:' + sc + '_sconce', {'facing': facing}
    if 'soul' in bare:
        return 'minecraft:soul_wall_torch', {'facing': facing}
    return 'minecraft:wall_torch', {'facing': facing}


def plan(g, found, valid=frozenset()):
    """Ops that put every floating prop back on something: lower, hang from a chain, bolt to the wall, or remove."""
    ops, taken = [], set()
    occ = g.occupied
    for p, name, k, why in found:
        x, y, z = p
        props = g.pal[g.b[p]][1]
        if 'half' in props or 'part' in props:
            continue
        bare = name.split(':')[-1]
        light = bool(LIGHTS.search(bare)) and 'brazier' not in bare
        wall = next((d for d, (a, c) in HDIR.items() if g.full((x + a, y, z + c))), None)   # the side a wall is on
        face = {'east': 'west', 'west': 'east', 'south': 'north', 'north': 'south'}.get(wall)

        def lower(max_gap, extra=None):
            for d in range(1, max_gap + 1):
                if occ((x, y - 1 - d, z)):
                    ops.append(('move', p, (x, y - d, z)) + ((extra,) if extra else ()))
                    return True
                if g.at((x, y - 1 - d, z)) is None:
                    return False
            return False

        def bridge(max_up):
            for e in range(2, max_up + 1):
                q = (x, y + e, z)
                if g.at(q) is None:
                    return False
                if occ(q):
                    for i in range(1, e):
                        ops.append(('chain', (x, y + i, z), 'y'))
                    return True
            return False

        if k == 'stand':
            gap = next((d for d in range(1, 12) if occ((x, y - 1 - d, z)) or g.at((x, y - 1 - d, z)) is None), 99)
            if gap <= 2 and lower(2):
                continue
            above_chain = g.name((x, y + 1, z)) in ('iron_chain', 'chain')
            soulish = any(w in bare for w in ('soul', 'frost', 'moonhowl', 'draugr', 'arcanum', 'spirit', 'thornhide', 'bloodmaw'))
            if light and above_chain and 'candle' not in bare:
                # already hung from a chain: a faction lantern model stands on its cell floor and would leave a gap, so it becomes the hanging lantern
                ops.append(('set', p, 'minecraft:soul_lantern' if soulish else 'minecraft:lantern', {'hanging': 'true', 'waterlogged': 'false'}))
            elif light and wall:
                nm, pr = wall_light(name, face, valid)
                ops.append(('set', p, nm, pr))
            elif light and 'candle' not in bare and bridge(6):
                ops.append(('set', p, 'minecraft:soul_lantern' if soulish else 'minecraft:lantern', {'hanging': 'true', 'waterlogged': 'false'}))
            elif gap <= 8 and lower(8):
                pass
            else:
                ops.append(('remove', p))
        elif k == 'hang':
            if bridge(8):
                continue
            if light and wall:
                nm, pr = wall_light(name, face, valid)
                ops.append(('set', p, nm, pr))
            elif not lower(4, 'false'):
                ops.append(('remove', p))
        elif k == 'chain':
            if p in taken:
                continue
            for ax, (a, b, c) in (('x', (1, 0, 0)), ('z', (0, 0, 1))):
                lo = hi = None
                for step in range(1, 13):
                    q = (x - a * step, y - b * step, z - c * step)
                    if g.at(q) is None:
                        break
                    if occ(q) and g.name(q) not in ('iron_chain', 'chain'):
                        lo = step
                        break
                for step in range(1, 13):
                    q = (x + a * step, y + b * step, z + c * step)
                    if g.at(q) is None:
                        break
                    if occ(q) and g.name(q) not in ('iron_chain', 'chain'):
                        hi = step
                        break
                if lo and hi:
                    for step in range(-lo + 1, hi):
                        q = (x + a * step, y + b * step, z + c * step)
                        taken.add(q)
                        ops.append(('axis', q, ax) if occ(q) else ('chain', q, ax))
                    break
            else:
                ops.append(('remove', p))
    return ops


def apply(path, ops):
    import nbtlib as nb
    import gore_dressing as GD
    f = nb.load(path)
    pal = f['palette']

    def key(c):
        pr = c.get('Properties')
        return str(c['Name']) + ('|' + ','.join(f'{k}={v}' for k, v in sorted(pr.items())) if pr else '')

    index = {}
    for i, c in enumerate(pal):
        index.setdefault(key(c), i)

    def state(name, props):
        k = name + ('|' + ','.join(f'{a}={b}' for a, b in sorted(props.items())) if props else '')
        if k not in index:
            c = nb.Compound(Name=nb.String(name))
            if props:
                c['Properties'] = nb.Compound({a: nb.String(b) for a, b in props.items()})
            pal.append(c)
            index[k] = len(pal) - 1
        return index[k]

    chain_name = next((str(c['Name']) for c in pal if str(c['Name']) in ('minecraft:iron_chain', 'minecraft:chain')), 'minecraft:iron_chain')
    by = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    air = {i for i, c in enumerate(pal) if str(c['Name']) in ('minecraft:air', 'minecraft:cave_air')}

    def put(pos, st, nbt_from=None):
        old = by.get(pos)
        if old is not None:
            old['state'] = nb.Int(st)
            return
        b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]), state=nb.Int(st))
        f['blocks'].append(b)
        by[pos] = b

    def drop(pos):
        b = by.pop(pos, None)
        if b is not None:
            f['blocks'].remove(b)

    n = 0
    for op in ops:
        if op[0] == 'remove':
            drop(op[1])
            n += 1
        elif op[0] == 'move':
            b = by.get(op[1])
            if b is None:
                continue
            c = pal[int(b['state'])]
            props = {a: str(v) for a, v in (c.get('Properties') or {}).items()}
            if len(op) > 3 and 'hanging' in props:
                props['hanging'] = op[3]
            st = state(str(c['Name']), props)
            drop(op[1])
            put(op[2], st)
            n += 1
        elif op[0] == 'chain':
            put(op[1], state(chain_name, {'axis': op[2], 'waterlogged': 'false'}))
            n += 1
        elif op[0] == 'put':     # ('put', pos, name, props): a block where there is none
            put(op[1], state(op[2], op[3]))
            n += 1
        elif op[0] == 'set':     # ('set', pos, name, props): swap the block state, keep a block entity if there is one
            b = by.get(op[1])
            if b is None:
                continue
            b['state'] = nb.Int(state(op[2], op[3]))
            n += 1
        elif op[0] == 'axis':
            b = by.get(op[1])
            if b is None:
                continue
            c = pal[int(b['state'])]
            props = {a: str(v) for a, v in (c.get('Properties') or {}).items()}
            props['axis'] = op[2]
            b['state'] = nb.Int(state(str(c['Name']), props))
            n += 1
    GD.save(f, path)
    return n


def fixone(args):
    path, valid = args
    size, pal, blocks = sgrid.load(path)
    g = sgrid_grid(size, pal, blocks)
    found = check(g)
    if not found:
        return str(path), 0, []
    return str(path), len(found), plan(g, found, valid)


def main():
    args = sys.argv[1:]
    only = [a for a in args if not a.startswith('--')]
    files = sorted(S.rglob('*.nbt'))
    if only:
        files = [f for f in files if any(o in str(f).replace('\\', '/') for o in only)]
    OUT.mkdir(parents=True, exist_ok=True)
    per, byname = {}, Counter()
    kinds = Counter()
    with Pool(8) as pool:
        for rel, err, found in pool.imap_unordered(work, files, chunksize=6):
            if found:
                per[rel] = [(list(p), n, k, w) for p, n, k, w in found]
                for _p, n, k, _w in found:
                    byname[n] += 1
                    kinds[k] += 1
    if '--fix' in args:
        dry = '--dry' in args
        total = 0
        with Pool(6) as pool:
            import support_lint
            valid = support_lint.valid_blocks()
            rows = pool.map(fixone, [(f, valid) for f in files], chunksize=4)
        kinds2 = Counter()
        for path, nfound, ops in rows:
            if not nfound:
                continue
            for o in ops:
                kinds2[o[0]] += 1
            if not dry:
                total += apply(Path(path), ops)
        print('ops', dict(kinds2), 'applied' if not dry else '(dry run)', total)
        return
    json.dump(per, open(OUT / 'props.json', 'w'), indent=1)
    print(len(files), 'templates;', sum(kinds.values()), 'floating props in', len(per), 'templates;', dict(kinds))
    for n, c in byname.most_common(40):
        print(f'  {c:5d} {n}')


if __name__ == '__main__':
    main()
