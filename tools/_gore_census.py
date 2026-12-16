import sys, re, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop_lint as P
import sgrid

G = re.compile(r'(slumped_skeleton|skeleton_remains|ribcage|rib_bones|bone_pile|scattered_bones|skull_pile|sharpened_stake|stake_bundle|head_pike|skull_pike|skeleton_skull|gibbet_cage|meat_hook)')


def one(path):
    size, pal, b = sgrid.load(path)
    g = P.sgrid_grid(size, pal, b)
    c = collections.Counter()
    ex = {}
    for p, s in b.items():
        n = g.names[s]
        m = G.search(n)
        if not m:
            continue
        x, y, z = p
        below = g.name((x, y - 1, z)) or 'None'
        roofish = bool(re.search(r'(roof|shingle|tile|_stairs|_slab|ridge|thatch)', below))
        sky = g.sky(p)
        door = any((g.name((x + a, y, z + cc)) or '').endswith('_door') for a, cc in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        key = (m.group(1), 'roofish-support' if roofish else 'ground', 'outdoors' if sky else 'covered', 'NEXT-TO-DOOR' if door else '')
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
    for k, v in sorted(tot.items(), key=lambda x: -x[1])[:50]:
        print(v, k, exs[k])
