"""Furnished-density benchmark: the same numbers for our structures and for templates of other mods, read in place and never copied.

    python tools/structure_benchmark.py <label> <folder-with-nbt> [more folders] [--min-indoor N] [--top N]

Walks every .nbt under the folders (any mod, any version that stores gzip NBT templates), measures each template alone with the rules of
tools/emptiness.py (furnishing, decor, container and story-carrier names from tools/audit_interiors.py; since phase 7 the carriers are lecterns and bookshelves, signs are counted apart) and prints the aggregate over the
templates with at least --min-indoor roofed standing cells (default 600), then the richest rooms-per-template. Nothing is written to the repo.
Foreign jars are extracted by the caller into a scratch folder outside the repository (docs/STRUCTURE_BENCHMARK.md).
"""
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_interiors as AI  # noqa: E402
import emptiness as EM  # noqa: E402
import sgrid  # noqa: E402


def measure_file(p):
    size, pal, blocks = sgrid.load(p)
    sx, sy, sz = size
    names = [n.split(':')[-1] for n, _ in pal] + ['air']
    air_id = len(names) - 1
    g = np.full((sx, sy, sz), air_id, dtype=np.int32)
    for (x, y, z), s in blocks.items():
        if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz:
            g[x, y, z] = s
    isair = np.array([n in AI.AIR for n in names])
    thin = np.array([bool(AI.THIN.search(n)) or n in AI.AIR for n in names])
    A = isair[g]
    T = thin[g]
    solid = ~T
    free = T
    walk = np.zeros_like(solid)
    walk[:, 1:-2, :] = solid[:, :-3, :] & free[:, 1:-2, :] & free[:, 2:-1, :]
    cum = np.cumsum(solid[:, ::-1, :], axis=1)[:, ::-1, :]          # solid cells at or above y
    ceil = np.zeros_like(solid)
    for h in range(3, 14):
        up = np.zeros_like(solid)
        up[:, :-h, :] = solid[:, h:, :]
        ceil |= up
    indoor = walk & ceil
    n_in = int(indoor.sum())
    f = np.array([bool(EM.FURN.search(n)) for n in names])[g]
    d = np.array([bool(EM.DECOR.search(n)) for n in names])[g]
    c = np.array([bool(EM.CONT.search(n)) for n in names])[g]
    b = np.array([bool(EM.BOOKS.search(n)) for n in names])[g]
    sg = np.array([bool(EM.SIGNS.search(n)) for n in names])[g]
    lc = np.array([n == 'lectern' for n in names])[g]
    lamp = np.array([bool(re.search(r'(lantern|torch|candle|candelabr|brazier|chandelier|sconce|lamp|glowstone|shroomlight|sea_lantern|froglight)', n)) for n in names])[g]
    kinds = len({names[i] for i in np.unique(g[f])})
    dress = ndimage.maximum_filter((f | d | c | b).astype(np.uint8), size=(5, 4, 5)) > 0
    bare = int((indoor & ~dress).sum())
    # vertical variety: distinct block names in the roofed volume's slab of four layers above the floor
    return dict(name=p.name, indoor=n_in, furn=int(f.sum()), kinds=kinds, decor=int(d.sum()), cont=int(c.sum()), books=int(b.sum()), signs=int(sg.sum()), lects=int(lc.sum()), lamps=int(lamp.sum()), bare=bare,
                distinct=len({names[i] for i in np.unique(g) if not isair[i]}), size=size)


def main():
    args = sys.argv[1:]
    mi = int(args[args.index('--min-indoor') + 1]) if '--min-indoor' in args else 600
    top = int(args[args.index('--top') + 1]) if '--top' in args else 6
    vals = {args[i + 1] for i, a in enumerate(args) if a in ('--min-indoor', '--top')}
    pos = [a for a in args if not a.startswith('--') and a not in vals]
    label, folders = pos[0], [Path(a) for a in pos[1:]]
    rows = []
    for fo in folders:
        for p in ([fo] if fo.is_file() else sorted(fo.rglob('*.nbt'))):
            try:
                r = measure_file(p)
            except Exception as e:  # noqa: BLE001 - a foreign file that does not parse is skipped, counted below
                rows.append(None)
                continue
            if r:
                rows.append(r)
    bad = sum(1 for r in rows if r is None)
    rows = [r for r in rows if r]
    big = [r for r in rows if r['indoor'] >= mi]
    tot = lambda k: sum(r[k] for r in big)
    n = max(tot('indoor'), 1) / 1000
    print(f"{label}: {len(rows)} templates ({bad} unreadable), {len(big)} with >= {mi} indoor cells, indoor {tot('indoor')}")
    if big:
        print(f"  per 1000 indoor cells: furnishing {tot('furn')/n:.1f}  decor {tot('decor')/n:.1f}  containers {tot('cont')/n:.1f}  story carriers {tot('books')/n:.1f} (lecterns {tot('lects')/n:.1f}, signs apart {tot('signs')/n:.1f})  lights {tot('lamps')/n:.1f}  bare {100*tot('bare')/max(tot('indoor'),1):.1f}%")
        print(f"  distinct furnishing kinds per template: mean {np.mean([r['kinds'] for r in big]):.1f}, max {max(r['kinds'] for r in big)}; distinct blocks per template: mean {np.mean([r['distinct'] for r in big]):.0f}")
        for r in sorted(big, key=lambda r: -r['furn'] / max(r['indoor'], 1))[:top]:
            print(f"    {r['name'][:34]:34s} indoor {r['indoor']:6d} furn/k {1000*r['furn']/r['indoor']:6.1f} decor/k {1000*r['decor']/r['indoor']:6.1f} cont/k {1000*r['cont']/r['indoor']:5.1f} lights/k {1000*r['lamps']/r['indoor']:5.1f} kinds {r['kinds']:3d}")


if __name__ == '__main__':
    main()
