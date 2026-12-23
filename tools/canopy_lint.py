"""Canopy lint: tents, market stalls and awnings must close at the ridge and hang from something.

    python tools/canopy_lint.py                 # report on every template, exit 1 on any finding
    python tools/canopy_lint.py market          # templates whose path contains the word
    python tools/canopy_lint.py --fix           # raise a sunk ridge, turn a ridge laid across its roof

The tent blocks are slopes: `tent_roof` rises toward one side (facing north: +z), `tent_ridge` is a low gable that sits
one above the slopes on both sides of it. So a ridge on the same level as its slopes leaves a gutter open to the sky.
Checked: every slope is continued upward (slope or ridge) or leans on a wall; every ridge has a slope or wall under both
flanks; every pole stands on something; every group of canopy blocks touches a pole or a wall; no hung lamp, chandelier or lamp post floats free of what
should carry it.
"""
import functools
import json
import re
import sys
import zipfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sgrid  # noqa: E402

S = HERE.parent / 'src/main/resources/data/noctis/structure'
CANOPY = re.compile(r'_(tent_roof|tent_ridge|tent_pole|valance)$')
AIR = {'air', 'cave_air', 'structure_void', 'jigsaw'}
HIGH = {'north': (0, 0, 1), 'south': (0, 0, -1), 'east': (-1, 0, 0), 'west': (1, 0, 0)}
SIDES = {'north': ((0, 0, 1), (0, 0, -1)), 'south': ((0, 0, 1), (0, 0, -1)), 'east': ((1, 0, 0), (-1, 0, 0)), 'west': ((1, 0, 0), (-1, 0, 0))}
NEAR = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c]


def add(p, d, up=0):
    return (p[0] + d[0], p[1] + d[1] + up, p[2] + d[2])


class View:
    def __init__(self, size, pal, blocks):
        self.size = size
        self.kind, self.face = {}, {}
        for p, i in blocks.items():
            name = pal[i][0].split(':', 1)[-1]
            if name in AIR:
                continue
            m = CANOPY.search(name)
            self.kind[p] = m.group(1) if m else 'solid'
            self.face[p] = pal[i][1].get('facing', 'north')

    def inside(self, p):
        return all(0 <= p[i] < self.size[i] for i in range(3))

    def roofed(self, p):
        """a slope, a ridge, a wall, or past the edge of the piece (the neighbour is unknown)"""
        return not self.inside(p) or self.kind.get(p) in ('tent_roof', 'tent_ridge', 'solid')


def check(v):
    out = []
    for p, k in v.kind.items():
        if k == 'tent_roof':
            h = HIGH[v.face[p]]
            if not (v.roofed(add(p, h, 1)) or v.kind.get(add(p, h)) == 'solid' or v.kind.get(add(p, h)) == 'tent_roof' and HIGH[v.face[add(p, h)]] != h):
                out.append(('open-ridge', p))
        elif k == 'tent_ridge':
            if not all(v.roofed(add(p, d, -1)) or v.kind.get(add(p, d)) in ('solid', 'tent_ridge') for d in SIDES[v.face[p]]):
                out.append(('loose-ridge', p))
        elif k == 'tent_pole':
            if p[1] > 0 and v.kind.get(add(p, (0, -1, 0))) not in ('tent_pole', 'solid'):
                out.append(('floating-pole', p))
    seen = set()
    for p, k in v.kind.items():
        if k in ('solid', 'tent_pole') or p in seen:
            continue
        group, todo, held = [], [p], False
        seen.add(p)
        while todo:
            q = todo.pop()
            group.append(q)
            for d in NEAR:
                r = add(q, d)
                t = v.kind.get(r)
                if t in ('tent_pole', 'solid') or not v.inside(r):
                    held = True
                elif t and r not in seen:
                    seen.add(r)
                    todo.append(r)
        if not held:
            out.append(('hanging-canopy', group[0]))
    return out


HUNG = re.compile(r'(chain$|chandelier|pendant|lantern$|censer|^bell$)')
POST = re.compile(r'(_wall$|_fence$)')
LAMP = re.compile(r'(lantern|lamp)')


def names_of(pal, blocks):
    return {p: pal[i][0].split(':', 1)[-1] for p, i in blocks.items() if pal[i][0].split(':', 1)[-1] not in AIR}


def adrift(size, names):
    """Lamps and posts that nothing holds: groups (touching by face, edge or corner) away from the floor and the piece's faces,
    made only of chains and hung lamps, or of a post carrying a lamp. Returns [(why, cells)]."""
    seen, out = set(), []
    for p, n in names.items():
        if p in seen or not (HUNG.search(n) or POST.search(n)):
            continue
        group, todo, held = [p], [p], False
        seen.add(p)
        while todo and not held:
            q = todo.pop()
            if q[1] <= 1 or any(q[i] in (0, size[i] - 1) for i in range(3)):
                held = True
            for d in NEAR:
                r = add(q, d)
                m = names.get(r)
                if m is None or r in group:
                    continue
                if not (HUNG.search(m) or POST.search(m) or LAMP.search(m)) or len(group) > 24:
                    held = True
                    break
                group.append(r)
                todo.append(r)
        seen.update(group)
        if held:
            continue
        if all(HUNG.search(names[c]) for c in group):
            out.append(('hung-on-air', group))
        elif any(POST.search(names[c]) for c in group) and any(LAMP.search(names[c]) for c in group):
            out.append(('floating-lamp-post', group))
    return out


CLOTH = {'blue_wool', 'white_wool'}


def wool_stalls(names):
    """A stall roofed with cubes of cloth stepping down from a ridge: the cubes only meet at their edges, so the roof reads as
    loose slats with holes between. Returns [(ridge cell, the direction across the roof)]."""
    out = []
    for p, n in names.items():
        if n not in CLOTH:
            continue
        for d in ((0, 0, 1), (1, 0, 0)):
            flanks = [add(add(p, (d[0] * j, 0, d[2] * j)), (0, -abs(j), 0)) for j in (-2, -1, 1, 2)]
            if all(names.get(q) in CLOTH for q in flanks) and not any(names.get(add(q, (0, 1, 0))) in CLOTH for q in flanks) and names.get(add(p, (0, -1, 0))) in (None, 'iron_chain'):
                out.append((p, d))
    return out


def pitch(path):
    """Cloth cubes become the tent slopes and ridge of the Bjorn line."""
    import nbtlib
    size, pal, blocks = sgrid.load(path)
    found = wool_stalls(names_of(pal, blocks))
    if not found:
        return 0
    f = nbtlib.load(path)
    at = {tuple(int(c) for c in b['pos']): b for b in f['blocks']}
    states = f['palette']

    def state(name, face):
        for i, s in enumerate(states):
            if str(s['Name']) == name and str(s.get('Properties', {}).get('facing', '')) == face:
                return i
        states.append(nbtlib.Compound({'Name': nbtlib.String(name), 'Properties': nbtlib.Compound({'facing': nbtlib.String(face)})}))
        return len(states) - 1

    for p, d in found:
        for j in (-2, -1, 0, 1, 2):
            q = add(add(p, (d[0] * j, 0, d[2] * j)), (0, -abs(j), 0))
            if j == 0:
                i = state('noctis:bjorn_tent_ridge', 'north' if d[2] else 'east')
            else:
                face = ('north' if j < 0 else 'south') if d[2] else ('west' if j < 0 else 'east')
                i = state('noctis:bjorn_tent_roof', face)
            at[q]['state'] = nbtlib.Int(i)
    f.save(path, gzipped=True)
    return len(found)


# Names the game does not have. The templates carry the current data version, so nothing converts them and each one loads as air.
GONE = {'minecraft:chain': 'minecraft:iron_chain', 'minecraft:sandstone_bricks': 'minecraft:cut_sandstone'}


@functools.lru_cache(maxsize=None)
def known_blocks():
    """Every block with a blockstate file, the game's (from the jar the build unpacks) and ours; empty before the first build."""
    root = Path(__file__).resolve().parents[1]
    found = set()
    for jar in (root / 'build/moddev/artifacts').glob('minecraft-patched-*.jar'):
        with zipfile.ZipFile(jar) as z:
            found |= {'minecraft:' + n.rsplit('/', 1)[1][:-5] for n in z.namelist() if n.startswith('assets/minecraft/blockstates/')}
    if found:
        found |= {'noctis:' + p.stem for p in (root / 'src/main/resources/assets/noctis/blockstates').glob('*.json')}
    return frozenset(found)


def rename(path):
    import nbtlib
    _, pal, _ = sgrid.load(path)
    if not any(n in GONE for n, _ in pal):
        return 0
    f = nbtlib.load(path)
    for s in f['palette']:
        if str(s['Name']) in GONE:
            s['Name'] = nbtlib.String(GONE[str(s['Name'])])
    f.save(path, gzipped=True)
    return 1


def load(path):
    size, pal, blocks = sgrid.load(path)
    return View(size, pal, blocks), pal


def work(path):
    try:
        v, _ = load(path)
    except Exception as e:  # noqa: BLE001
        return path, [('unreadable ' + str(e), (0, 0, 0))]
    found = check(v) if any(k != 'solid' for k in v.kind.values()) else []
    size, pal, blocks = sgrid.load(path)
    known = known_blocks()
    found += [('unknown-block ' + n, min(blocks)) for n, _ in pal if n in GONE or known and n not in known]
    found += [('stray-snow', p) for p in stray_snow(pal, blocks)]
    names = names_of(pal, blocks)
    found += [(why, min(cells, key=lambda c: c[1])) for why, cells in adrift(size, names)]
    found += [('stepped-cloth', p) for p, _ in wool_stalls(names)]
    return path, found


def fix(path):
    """Raise a ridge that lies level with its slopes (with the lamp under it); turn a ridge that runs across its roof."""
    import nbtlib
    v, _ = load(path)
    lift, turn = [], {}
    for why, p in check(v):
        if why != 'loose-ridge':
            continue
        f = v.face[p]
        other = 'east' if f in ('north', 'south') else 'north'
        if all(v.kind.get(add(p, d, -1)) == 'tent_roof' for d in SIDES[other]):
            turn[p] = other
        elif all(v.kind.get(add(p, d)) == 'tent_roof' for d in SIDES[f]) and add(p, (0, 1, 0)) not in v.kind:
            lift.append(p)
    if not lift and not turn:
        return 0
    f = nbtlib.load(path)
    at = {tuple(int(c) for c in b['pos']): b for b in f['blocks']}
    states = f['palette']

    def state(name, props):
        for i, s in enumerate(states):
            if str(s['Name']) == name and {str(k): str(x) for k, x in s.get('Properties', {}).items()} == props:
                return i
        c = nbtlib.Compound({'Name': nbtlib.String(name)})
        if props:
            c['Properties'] = nbtlib.Compound({k: nbtlib.String(x) for k, x in props.items()})
        states.append(c)
        return len(states) - 1

    def move(p):
        up = add(p, (0, 1, 0))
        block = at.pop(p)
        if up in at:
            f['blocks'].remove(at[up])
        block['pos'] = nbtlib.List[nbtlib.Int]([nbtlib.Int(c) for c in up])
        at[up] = block
        air = nbtlib.Compound({'pos': nbtlib.List[nbtlib.Int]([nbtlib.Int(c) for c in p]), 'state': nbtlib.Int(state('minecraft:air', {}))})
        f['blocks'].append(air)
        at[p] = air

    for p in lift:
        move(p)
        below = add(p, (0, -1, 0))
        if below in at and 'pendant' in str(states[int(at[below]['state'])]['Name']):
            move(below)
    for p, face in turn.items():
        s = states[int(at[p]['state'])]
        at[p]['state'] = nbtlib.Int(state(str(s['Name']), {'facing': face}))
    f.save(path, gzipped=True)
    return len(lift) + len(turn)


def hang(path):
    """A hung lamp gets its chain up to the ceiling; a floating lamp post gets its foot. With nothing to reach, the thing goes."""
    import nbtlib
    size, pal, blocks = sgrid.load(path)
    names = names_of(pal, blocks)
    found = adrift(size, names)
    if not found:
        return 0
    f = nbtlib.load(path)
    at = {tuple(int(c) for c in b['pos']): b for b in f['blocks']}
    states = f['palette']

    def state(name, props):
        for i, s in enumerate(states):
            if str(s['Name']) == name and {str(k): str(x) for k, x in s.get('Properties', {}).items()} == props:
                return i
        c = nbtlib.Compound({'Name': nbtlib.String(name)})
        if props:
            c['Properties'] = nbtlib.Compound({k: nbtlib.String(x) for k, x in props.items()})
        states.append(c)
        return len(states) - 1

    def put(p, name, props):
        if p in at:
            at[p]['state'] = nbtlib.Int(state(name, props))
            at[p].pop('nbt', None)
        else:
            at[p] = nbtlib.Compound({'pos': nbtlib.List[nbtlib.Int]([nbtlib.Int(c) for c in p]), 'state': nbtlib.Int(state(name, props))})
            f['blocks'].append(at[p])

    for why, cells in found:
        down = why == 'floating-lamp-post'
        if down:
            end = min(cells, key=lambda c: c[1])
        else:
            end = max(cells, key=lambda c: c[1])
        gap, p, reached = [], add(end, (0, -1 if down else 1, 0)), False
        while 0 <= p[1] < size[1] and len(gap) < (6 if down else 20):
            if p in names:
                reached = True
                break
            gap.append(p)
            p = add(p, (0, -1 if down else 1, 0))
        if reached and down:
            post = states[int(at[min((c for c in cells if POST.search(names[c])), key=lambda c: c[1])]['state'])]
            for q in gap:
                put(q, str(post['Name']), {str(k): str(x) for k, x in post.get('Properties', {}).items()})
        elif reached:
            for q in gap:
                put(q, 'minecraft:iron_chain', {'axis': 'y', 'waterlogged': 'false'})
        else:
            for q in cells:
                put(q, 'minecraft:air', {})
    f.save(path, gzipped=True)
    return len(found)


def models(root=Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis/models/block'):
    """The pieces must meet in their geometry too: a slope climbs from the floor of its block to the floor of the next, and a ridge
    comes down to both its edges (a ridge drawn high leaves a slot of sky along every stall)."""
    bad = []
    for f in sorted(root.glob('*_tent_r*.json')):
        e = [(x['from'], x['to']) for x in json.loads(f.read_text(encoding='utf-8')).get('elements', [])]
        if f.stem.endswith('_tent_roof'):
            ok = any(a[1] <= 1 and a[2] <= 0 for a, b in e) and any(b[1] >= 17 and b[2] >= 16 for a, b in e)
        elif f.stem.endswith('_tent_ridge'):
            ok = any(a[1] <= 2 and a[2] <= 0 for a, b in e) and any(a[1] <= 2 and b[2] >= 16 for a, b in e)
        else:
            continue
        if not ok:
            bad.append(f.stem)
    return bad


# Snow. A layer survives on any collision box with a full top face, and our props are boxes: on a sloped tent roof it lay as flat white
# slabs in mid air. Every block of ours whose MODEL does not cover the top of its cell goes in minecraft:cannot_support_snow_layer (the
# game's own rule, used by the freeze pass, by snowfall and by rime_snow alike).
ASSETS = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis'
SNOW_TAG = ASSETS.parents[1] / 'data/minecraft/tags/block/cannot_support_snow_layer.json'
SNOWS = ('minecraft:snow', 'noctis:rime_snow')
SOLID_PARENTS = re.compile(r'block/(cube|leaves|slab_top|stairs|inner_stairs|outer_stairs|template_single_face|template_trapdoor_top|orientable)')


def covers_top(model, depth=0):
    """Does this model close the top of its cell (no hole at y 16)?"""
    ns, _, path = model.rpartition(':')
    if ns in ('', 'minecraft'):
        return bool(SOLID_PARENTS.search(path))
    m = json.loads((ASSETS / 'models' / (path + '.json')).read_text(encoding='utf-8'))
    if 'elements' not in m:
        return depth < 8 and 'parent' in m and covers_top(m['parent'], depth + 1)
    grid = set()
    for e in m['elements']:
        a, b = e['from'], e['to']
        if b[1] >= 15.9 and 'rotation' not in e:
            grid |= {(x, z) for x in range(16) for z in range(16) if a[0] <= x + .5 <= b[0] and a[2] <= z + .5 <= b[2]}
    return len(grid) == 256


@functools.lru_cache(maxsize=None)
def no_snow():
    out = []
    for f in sorted((ASSETS / 'blockstates').glob('*.json')):
        if f.stem.endswith(('_stairs', '_slab')) or f.stem == 'rime_snow':      # their collision shapes follow what is drawn
            continue
        state = json.loads(f.read_text(encoding='utf-8'))
        found = []
        for v in list(state.get('variants', {}).values()) + [part['apply'] for part in state.get('multipart', [])]:
            found += [x['model'] for x in (v if isinstance(v, list) else [v])]
        if not any(covers_top(m) for m in set(found)):
            out.append('noctis:' + f.stem)
    return tuple(out)


def snow_tag_missing():
    have = set(json.loads(SNOW_TAG.read_text(encoding='utf-8'))['values']) if SNOW_TAG.exists() else set()
    return [n for n in no_snow() if n not in have]


def write_snow_tag():
    SNOW_TAG.write_text(json.dumps({'replace': False, 'values': list(no_snow())}, indent=2) + '\n', encoding='utf-8')


def stray_snow(pal, blocks):
    """Snow layers baked into a template with nothing that can carry them underneath."""
    out = []
    for p, i in blocks.items():
        if pal[i][0] not in SNOWS or p[1] == 0:
            continue
        j = blocks.get((p[0], p[1] - 1, p[2]))
        below, props = pal[j] if j is not None else ('minecraft:air', {})
        if below in SNOWS:
            continue
        if below.endswith(('air', 'jigsaw')) or below in no_snow() or below.endswith('_slab') and props.get('type') == 'bottom' \
                or below.endswith('_stairs') and props.get('half') == 'bottom' or below.endswith(('_fence', '_wall', 'pane', 'chain', 'lantern', 'bars')):
            out.append(p)
    return out


def unsnow(path):
    import nbtlib
    size, pal, blocks = sgrid.load(path)
    found = set(stray_snow(pal, blocks))
    if not found:
        return 0
    f = nbtlib.load(path)
    f['blocks'] = nbtlib.List[nbtlib.Compound]([b for b in f['blocks'] if tuple(int(c) for c in b['pos']) not in found])
    f.save(path, gzipped=True)
    return len(found)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    files = [p for p in sorted(S.rglob('*.nbt')) if not args or any(a in p.as_posix() for a in args)]
    with Pool() as pool:
        results = [(p, f) for p, f in pool.map(work, files, chunksize=4) if f]
    if '--fix' in sys.argv:
        write_snow_tag()
        print(sum(unsnow(p) for p, _ in results), 'snow layers removed from templates')
        print(sum(rename(p) for p, _ in results), 'templates with renamed blocks')
        print(sum(pitch(p) for p, _ in results), 'slats of cloth roof pitched')
        print(sum(fix(p) for p, _ in results), 'ridges raised or turned')
        print(sum(hang(p) for p, _ in results), 'lamps and posts given their chain or foot (or removed)')
        with Pool() as pool:
            results = [(p, f) for p, f in pool.map(work, [p for p, _ in results], chunksize=4) if f]
    total = Counter()
    for p, found in results:
        c = Counter(w for w, _ in found)
        total += c
        print(p.relative_to(S).as_posix(), dict(c), 'e.g.', found[0][0], found[0][1])
    bad = models()
    for m in bad:
        print('model does not meet its neighbours:', m)
    missing = snow_tag_missing()
    if missing:
        bad += missing
        print('snow could lie in mid air on', len(missing), 'blocks missing from', SNOW_TAG.name, 'e.g.', missing[:4])
    print(f'{len(files)} templates; {dict(total)} in {len(results)} templates')
    sys.exit(1 if results or bad else 0)


if __name__ == '__main__':
    main()
