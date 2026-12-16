"""Fixes for the structural defects structure_lint reports, only where the repair is obvious and local.

    python tools/solid_repair.py [word] [--dry]

  floater        a solid block with no neighbour at all: removed
  wall_gap       a 1x1 hole in a wall: filled with the wall's own block
  door_open_side a door floating beside an opening: the opening is walled up with the wall's block; a door with no wall anywhere is removed
  bed_orphan     half a bed: removed
Run it before every structure commit, then structure_lint.py to see what is left.
"""
import re
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prop_lint as P  # noqa: E402
import sgrid  # noqa: E402
import structure_lint as L  # noqa: E402

KEEP = re.compile(r'(chest|barrel|spawner|trapped|shulker|furnace|smoker|blast|brewing|lectern|jukebox|beacon|sign|banner|head|skull|command)')
NOTE = re.compile(r'open at \((-?\d+), (-?\d+), (-?\d+)\)')
UP = (0, 1, 0)


def most_common_full(g, cells):
    names = [g.pal[g.b[q]][0] for q in cells if q in g.b and g.structural(q)]
    return max(set(names), key=names.count) if names else None


def plan(path):
    size, pal, blocks = sgrid.load(path)
    g = L.Grid(size, pal, blocks)
    res = L.lint(path)
    ops = []
    touched = set()

    def op(o, key):
        if key not in touched:
            touched.add(key)
            ops.append(o)

    for p, note in res.get('floater', []):
        if not KEEP.search(g.names[g.b[p]]):
            op(('remove', p), p)
    for p, note in res.get('wall_gap', []):
        x, y, z = p
        best, bn = None, 0
        for cells in ([(x + a, y + b, z) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)],
                      [(x, y + b, z + c) for c in (-1, 0, 1) for b in (-1, 0, 1) if (c, b) != (0, 0)]):
            n = sum(1 for q in cells if g.structural(q))
            if n > bn:
                best, bn = cells, n
        if best and bn >= 8:
            name = most_common_full(g, best)
            if name:
                op(('put', p, name, {}), p)
    for p, note in res.get('door_open_side', []):
        m = NOTE.search(note)
        if not m:
            continue
        q = tuple(int(v) for v in m.groups())
        d = (q[0] - p[0], 0, q[2] - p[2])
        far = (q[0] + d[0], q[1], q[2] + d[2])
        other = (p[0] - d[0], p[1], p[2] - d[2])
        name = None
        for ring in ((far, (far[0], far[1] + 1, far[2]), (q[0], q[1] - 1, q[2])), (other, (other[0], other[1] + 1, other[2]))):
            name = most_common_full(g, ring)
            if name:
                break
        if name:
            for yy in (0, 1):
                c = (q[0], q[1] + yy, q[2])
                if g.at(c) is not None and not g.occupied(c):
                    op(('put', c, name, {}), c)
        else:
            for yy in (0, 1):
                c = (p[0], p[1] + yy, p[2])
                if c in g.b and g.names[g.b[c]].endswith('_door'):
                    op(('remove', c), c)
    for p, note in res.get('bed_orphan', []):
        op(('remove', p), p)
    return str(path), ops


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    files = sorted(L.S.rglob('*.nbt'))
    if args:
        files = [f for f in files if any(a in f.as_posix() for a in args)]
    with Pool(6) as pool:
        rows = pool.map(plan, files, chunksize=4)
    k, n = Counter(), 0
    for path, ops in rows:
        for o in ops:
            k[o[0]] += 1
        if ops and '--dry' not in sys.argv:
            n += P.apply(Path(path), ops)
    print('ops', dict(k), '(dry run)' if '--dry' in sys.argv else f'applied {n}')


if __name__ == '__main__':
    main()
