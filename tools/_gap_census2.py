import sys, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_lint as P
import sgrid

H = ((1, 0), (-1, 0), (0, 1), (0, -1))


def one(path):
    size, pal, b = sgrid.load(path)
    g = P.sgrid_grid(size, pal, b)
    c = collections.Counter()
    ex = {}
    for p, name, k, why in P.check(g):
        if k != 'stand':
            continue
        x, y, z = p
        gap = next((d for d in range(1, 30) if g.occupied((x, y - 1 - d, z)) or g.at((x, y - 1 - d, z)) is None), 99)
        if gap <= 2:
            continue
        wall = any(g.full((x + a, y, z + b)) for a, b in H)
        ceil = next((e for e in range(1, 7) if g.full((x, y + e, z))), None)
        # a post nearby: a fence/wall/chain column at a horizontal neighbour reaching the floor
        key = ('gap3-8' if gap <= 8 else 'gap>8', 'wall-adjacent' if wall else 'free', 'ceiling<=6' if ceil else 'no ceiling')
        c[key] += 1
        ex.setdefault(key, (path.relative_to(P.S).as_posix(), p, name))
    return c, ex


if __name__ == '__main__':
    tot = collections.Counter()
    exs = {}
    with Pool(8) as pool:
        for c, ex in pool.imap_unordered(one, sorted(P.S.rglob('*.nbt')), chunksize=6):
            tot.update(c)
            for k, v in ex.items():
                exs.setdefault(k, v)
    for k, v in sorted(tot.items(), key=lambda x: -x[1]): print(v, k, exs[k])
