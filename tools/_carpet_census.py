import sys, re, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_lint as P
import sgrid

CARPET = re.compile(r'(carpet|blood_splatter|scattered_bones|skeleton_remains|spilled_blood|blood_pool|moss$|rime_snow$|^snow$|_pressure_plate|_rug$|^rug_)')


def cat(g, q):
    s = g.at(q)
    if s is None:
        return 'unknown'
    if s == -1:
        return 'AIR'
    n = g.names[s]
    pr = g.pal[s][1]
    if n in ('air', 'cave_air', 'void_air'):
        return 'AIR'
    if n in ('water', 'lava'):
        return n
    if n.endswith('_slab'):
        return 'slab:' + pr.get('type', '')
    if n.endswith('_stairs'):
        return 'stairs:' + pr.get('half', '')
    if CARPET.search(n):
        return 'carpet'
    return 'solid' if g.full(q) else 'other:' + n


def one(path):
    size, pal, b = sgrid.load(path)
    g = P.sgrid_grid(size, pal, b)
    c = collections.Counter()
    ex = {}
    for p, s in b.items():
        n = g.names[s]
        if not CARPET.search(n):
            continue
        x, y, z = p
        key = (re.sub(r'^(.*)_carpet$', r'*_carpet', n) if n.endswith('_carpet') else n, cat(g, (x, y - 1, z)))
        c[key] += 1
        ex.setdefault(key, (path.relative_to(P.S).as_posix(), p))
    return c, ex


if __name__ == '__main__':
    tot = collections.Counter()
    exs = {}
    with Pool(8) as pool:
        for c, ex in pool.imap_unordered(one, sorted(P.S.rglob('*.nbt')), chunksize=6):
            tot.update(c)
            for k, v in ex.items():
                exs.setdefault(k, v)
    for k, v in sorted(tot.items(), key=lambda x: -x[1])[:60]:
        print(v, k, exs[k])
