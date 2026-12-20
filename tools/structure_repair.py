"""Repair the defects structure_lint.py finds, in the existing templates (the generators are fixed separately).

    python tools/structure_repair.py --dry          # what would change, per kind
    python tools/structure_repair.py                # write the fixes
    python tools/structure_repair.py vesper_town    # only templates whose path contains the word

Fixes (each is exact and local; a template is rewritten only when something in it changes):
  bed_reversed      a bed whose head lies on the wrong side of its foot: both halves turn to face the right way
  furniture_wall    a seat or cabinet that looks into a wall: turned toward free air, with its back to the wall when there is one; when it has no free side at all
                    and the block in front is rubble the generator dropped (gravel, bones, a stray wall block in a corner heap), that block is removed

Run python tools/pane_fix.py afterwards if you also moved panes. Idempotent.
"""
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import structure_lint as L  # noqa: E402
import sgrid  # noqa: E402

DIRS = L.DIRS
OPP = L.OPP
RUBBLE = ('gravel', 'skeleton_remains', 'bone_pile', 'scattered_bones', 'mud_bricks', 'cobblestone', 'cracked_stone_bricks', 'coarse_dirt', 'packed_mud')


def plan(path):
    """[(pos, props-patch)] edits for one template, from the lint's own grid."""
    size, pal, blocks = sgrid.load(path)
    g = L.Grid(size, pal, blocks)
    edits = {}
    kinds = {'bed': 0, 'furn': 0}
    for p, s in blocks.items():
        n = g.names[s]
        pr = pal[s][1]
        x, y, z = p
        if n.endswith('_bed') and pr.get('part') == 'foot':
            f = pr.get('facing', 'north')
            dx, dz = DIRS[f]
            head = (x + dx, y, z + dz)
            if g.name(head) == n and g.props(head).get('part') == 'head':
                continue
            rev = (x - dx, y, z - dz)
            if g.name(rev) == n and g.props(rev).get('part') == 'head':
                edits[p] = {'facing': OPP[f]}
                edits[rev] = {'facing': OPP[f]}
                kinds['bed'] += 1
        if (L.SEAT.search(n) or L.FACING_FURN.search(n)) and pr.get('facing') in DIRS and p not in edits:
            f = pr['facing']
            dx, dz = DIRS[f]
            q = (x + dx, y, z + dz)
            if g.at(q) is None or not g.structural(q):
                continue
            best = None
            for d, (ax, az) in DIRS.items():
                front = (x + ax, y, z + az)
                back = (x - ax, y, z - az)
                if g.at(front) is None or not g.air(front):
                    continue
                score = (1 if g.structural(back) else 0) + (1 if g.air((front[0] + ax, y, front[2] + az)) else 0)
                if best is None or score > best[0]:
                    best = (score, d)
            if best:
                edits[p] = {'facing': best[1]}
                kinds['furn'] += 1
            elif g.name(q).split(':')[-1] in RUBBLE and g.name((q[0], q[1] - 1, q[2])) is not None and q not in edits:
                edits[q] = {'__block__': 'minecraft:air'}         # a rubble block in front of furniture with nowhere to turn: the heap loses that block
                kinds['furn'] += 1
    return path, edits, kinds


def write(path, edits):
    import nbtlib as nb
    import gore_dressing as GD
    f = nb.load(path)
    pal = f['palette']
    keys = []
    for c in pal:
        props = c.get('Properties')
        keys.append(str(c['Name']) + ('|' + ','.join(f'{k}={v}' for k, v in props.items()) if props else ''))
    index = {k: i for i, k in reversed(list(enumerate(keys)))}
    n = 0
    for b in f['blocks']:
        pos = tuple(int(v) for v in b['pos'])
        patch = edits.get(pos)
        if not patch:
            continue
        if patch.get('__block__'):
            if 'minecraft:air' not in index:
                pal.append(nb.Compound(Name=nb.String('minecraft:air')))
                index['minecraft:air'] = len(pal) - 1
            b['state'] = nb.Int(index['minecraft:air'])
            n += 1
            continue
        c = pal[int(b['state'])]
        name = str(c['Name'])
        props = dict(c.get('Properties') or {})
        new = {k: str(v) for k, v in props.items()}
        new.update(patch)
        key = name + '|' + ','.join(f'{k}={v}' for k, v in new.items())
        if key not in index:
            nc = nb.Compound(Name=nb.String(name))
            nc['Properties'] = nb.Compound({k: nb.String(v) for k, v in new.items()})
            pal.append(nc)
            index[key] = len(pal) - 1
        b['state'] = nb.Int(index[key])
        n += 1
    GD.save(f, path)
    return n


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    files = sorted(L.S.rglob('*.nbt'))
    if args:
        files = [f for f in files if any(a in f.as_posix() for a in args)]
    with Pool(6) as pool:
        rows = pool.map(plan, files, chunksize=4)
    tot = {'bed': 0, 'furn': 0}
    changed = 0
    for path, edits, kinds in rows:
        if not edits:
            continue
        for k in tot:
            tot[k] += kinds[k]
        changed += 1
        if not dry:
            write(path, edits)
    print(f'{changed} templates {"would change" if dry else "rewritten"}: {tot["bed"]} reversed beds, {tot["furn"]} seats/cabinets turned')


if __name__ == '__main__':
    main()
