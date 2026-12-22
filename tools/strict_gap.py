"""Where does the walk stop? (structures phase 12)

`strict_walk.py` says which containers a body cannot reach; this prints why. For every container it cannot reach it floods from the standing cells beside it (the pocket the
container lives in, with the same movement rules, bounded at 150 000 cells), then measures the straight-line gap between the pocket and the region that is reached from the
ground, and prints a small section through the closest pair of cells (`@` reached, `+` the pocket, `#` blocks, `.` free, `s` stairs, `_` slab, `D` door, `H` ladder, `C` chest,
`B` barrel). A gap of one or two blocks is a wall, a step or a prop in a passage; a large gap is a pocket with no way in at all (a sealed room, a stair that does not meet its
floor).

    python tools/strict_gap.py <id> [--ground N] [--secrets] [--max 12]
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strict_walk as SW


def pocket(w, x, y, z, limit=150_000):
    seeds = []
    for dx, dz in SW.DIRS:
        for dy in (-1, 0, 1):
            c = (x + dx, y + dy, z + dz)
            if w.inb(*c) and w.stand(*c):
                seeds.append(c)
    if w.inb(x, y + 1, z) and w.stand(x, y + 1, z):
        seeds.append((x, y + 1, z))
    if not seeds:
        return None
    return w._flood(limit, 3, seeds=seeds)


def glyph(w, seen, pk, x, y, z):
    n = w.names[w.g[x, y, z]]
    if seen[x, y, z]:
        return '@'
    if pk is not None and pk[x, y, z]:
        return '+'
    if n.endswith('chest'):
        return 'C'
    if n == 'barrel':
        return 'B'
    if 'stairs' in n:
        return 's'
    if 'door' in n or 'gate' in n:
        return 'D'
    if 'slab' in n:
        return '_'
    if n == 'ladder':
        return 'H'
    if w.kind[x, y, z] == 1:
        return '#'
    return '.' if n == 'air' else 'o'


def main(argv):
    sid = argv[0]
    ground = int(argv[argv.index('--ground') + 1]) if '--ground' in argv else None
    mx = int(argv[argv.index('--max') + 1]) if '--max' in argv else 12
    grid, pal = SW.load_stitched(sid) if SW.is_building(sid) else SW.load(SW.S / (sid + '.nbt'))
    w = SW.Walker(grid, pal, ground=ground or SW.ground_layer(sid), pad=6, fill=SW.is_building(sid) and SW.dim_of(sid) != 'end')
    w.sky_seed = SW.is_building(sid) and SW.dim_of(sid) == 'end'
    seen = w.flood(secret='--secrets' in argv)
    lost = [c for c in w.chests() if not w.reached(seen, *c[:3])]
    print(sid, 'containers', len(w.chests()), 'lost', len(lost))
    dist, idx = ndimage.distance_transform_edt(~seen, return_indices=True)
    done = set()
    shown = 0
    for x, y, z, n in lost:
        if (x, y, z) in done:
            continue
        pk = pocket(w, x, y, z)
        if pk is None:
            print('  %s (%d,%d,%d): no standing cell beside it' % (n, x - w.pad, y, z - w.pad))
            continue
        done.add((x, y, z))
        ids = np.argwhere(pk)
        d = dist[pk]
        k = int(np.argmin(d))
        a = tuple(int(v) for v in ids[k])
        b = tuple(int(v) for v in idx[:, a[0], a[1], a[2]])
        members = [c for c in lost if pk[c[0], c[1], c[2]] or any(w.inb(c[0] + dx, c[1] + dy, c[2] + dz) and pk[c[0] + dx, c[1] + dy, c[2] + dz] for dx, dz in SW.DIRS for dy in (-1, 0, 1))]
        done.update(c[:3] for c in members)
        print('  pocket of %d cells, %d containers (first %s at x%d y%d z%d), box x%d..%d y%d..%d z%d..%d; gap %.1f between pocket cell %s and reached cell %s' % (
            pk.sum(), len(members), n, x - w.pad, y, z - w.pad, ids[:, 0].min() - w.pad, ids[:, 0].max() - w.pad, ids[:, 1].min(), ids[:, 1].max(), ids[:, 2].min() - w.pad, ids[:, 2].max() - w.pad,
            float(d[k]), (a[0] - w.pad, a[1], a[2] - w.pad), (b[0] - w.pad, b[1], b[2] - w.pad)))
        shown += 1
        if shown <= mx and '--section' in argv:
            cx, cy, cz = (a[0] + b[0]) // 2, (a[1] + b[1]) // 2, (a[2] + b[2]) // 2
            R = 9
            ax = 'x' if abs(a[2] - b[2]) >= abs(a[0] - b[0]) else 'z'
            print('    section through (%d,%d,%d), horizontal axis %s' % (cx - w.pad, cy, cz - w.pad, 'z' if ax == 'x' else 'x'))
            for yy in range(min(cy + 6, w.sy - 1), max(cy - 6, 0) - 1, -1):
                row = ''
                for u in range(-R * 2, R * 2 + 1):
                    px, pz = (cx, cz + u) if ax == 'x' else (cx + u, cz)
                    row += glyph(w, seen, pk, px, yy, pz) if w.inb(px, yy, pz) else ' '
                print('    %3d %s' % (yy, row))
        if shown >= mx:
            break


if __name__ == '__main__':
    main(sys.argv[1:])
