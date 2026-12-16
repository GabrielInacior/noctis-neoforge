import sys, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_lint as P
import sgrid


def one(path):
    size, pal, b = sgrid.load(path)
    g = P.sgrid_grid(size, pal, b)
    c = collections.Counter()
    for p, name, k, why in P.check(g):
        x, y, z = p
        if k == 'stand':
            gap = next((d for d in range(1, 30) if g.occupied((x, y - 1 - d, z)) or g.at((x, y - 1 - d, z)) is None), None)
            c[('stand', gap if gap is not None and gap <= 8 else 'none')] += 1
        elif k == 'hang':
            gap = next((e for e in range(1, 30) if g.occupied((x, y + e, z)) or g.at((x, y + e, z)) is None), None)
            c[('hang', gap if gap is not None and gap <= 9 else 'none')] += 1
        else:
            c[(k, '-')] += 1
    return c


if __name__ == '__main__':
    tot = collections.Counter()
    with Pool(8) as pool:
        for c in pool.imap_unordered(one, sorted(P.S.rglob('*.nbt')), chunksize=6):
            tot.update(c)
    for k, v in sorted(tot.items(), key=lambda x: (x[0][0], str(x[0][1]))): print(k, v)
