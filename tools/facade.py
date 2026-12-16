"""Facade pass: gives long plain exterior walls the rhythm of real architecture.

    python tools/facade.py [word] [--dry]

For every flat exterior wall run (a stretch of one material, at least 4 high, with open sky on the outside) it adds
pilasters: a column one block proud of the wall, a flared base and an overhanging capital, both stairs of the wall's own
material. Placement rules (every one of them is a guard, a pilaster that breaks one is simply not built):
  - the cell in front of the wall, the cell two out (for the base and the capital) and the ground under the shaft must exist
    inside the piece and be free, so nothing is ever cut off at a piece border or merged with a neighbour;
  - nothing but plain wall blocks may stand behind the pilaster: doors, windows, signs, banners, lanterns and trapdoors
    make the column off limits, and so do its two neighbours (a pilaster never crowds an opening);
  - the stairs must exist in the game for that material;
  - runs of 3 to 7 plain columns get one pilaster in the middle, longer runs one every 5 columns with a 2 column margin,
    so the rhythm is symmetric and no pilaster touches a corner.
Run structure_lint / prop_lint / support_lint afterwards: a stair is never left under a prop.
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
import support_lint as S  # noqa: E402

DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
SKIP = re.compile(r'(glass|door|trapdoor|sign|banner|lantern|candle|torch|chain|bars|window|pane|fence|wall$|_wall|bed|chest|barrel|vine|ladder|skull|head|button|plate|rail|carpet|sconce|frame|lectern|bookshelf|stained)')
GOOD = re.compile(r'(brick|stone|masonry|granite|andesite|diorite|tuff|slate|blackstone|deepslate|sandstone|quartz|prismarine|basalt|plank|log|wood|shingle|marble|ashlar|rosestone|ivory|bone|obsidian)')
MIN_H = 4


def stairs_of(full, valid):
    ns, _, b = full.partition(':')
    for c in (b + '_stairs', b.rstrip('s') + '_stairs', b.replace('_bricks', '_brick') + '_stairs', b.replace('_tiles', '_tile') + '_stairs', b.replace('_planks', '') + '_stairs'):
        if ns + ':' + c in valid:
            return ns + ':' + c
    return None


def wall_runs(g, d, ax):
    """Yield (line, pos_list, y0, y1) groups: columns along one wall plane that share the same vertical span."""
    dx, dz = DIRS[d]
    sx, sy, sz = g.size
    along = (1, 0) if dx == 0 else (0, 1)   # step along the wall
    lines = range(sz) if dx == 0 else range(sx)
    span = range(sx) if dx == 0 else range(sz)
    for ln in lines:
        cols = {}
        for t in span:
            x, z = (t, ln) if dx == 0 else (ln, t)
            run = None
            y = 1
            best = None
            while y < sy:
                w = (x, y, z)
                o = (x + dx, y, z + dz)
                if g.structural(w) and g.air(o) and g.sky(o):
                    y0 = y
                    while y < sy and g.structural((x, y, z)) and g.air((x + dx, y, z + dz)) and g.sky((x + dx, y, z + dz)):
                        y += 1
                    if y - y0 >= MIN_H and (best is None or y - y0 > best[1] - best[0]):
                        best = (y0, y - 1)
                else:
                    y += 1
            cols[t] = best
        t = 0
        keys = sorted(cols)
        i = 0
        while i < len(keys):
            t = keys[i]
            if cols[t] is None:
                i += 1
                continue
            j = i
            while j + 1 < len(keys) and keys[j + 1] == keys[j] + 1 and cols[keys[j + 1]] == cols[t]:
                j += 1
            yield ln, [k for k in keys[i:j + 1]], cols[t][0], cols[t][1]
            i = j + 1


PLAIN = re.compile(r'^(stone|dirt|cobblestone|gravel|sand|grass_block|netherrack|deepslate|tuff|andesite|diorite|granite|coarse_dirt|podzol|mud|clay|snow_block|ice|packed_ice|blue_ice|obsidian|bedrock|terracotta|moss_block|calcite|dripstone_block|basalt)$')


def trim_of(g, wall, valid):
    """The contrast block of this piece: the commonest worked-stone block it already uses that is not the wall itself."""
    cnt = Counter()
    for s in g.b.values():
        n = g.names[s]
        if n in ('air', 'cave_air', 'void_air') or n.endswith(('_stairs', '_slab', '_wall', '_fence', '_trapdoor', '_door')):
            continue
        if GOOD.search(n) and not SKIP.search(n) and not PLAIN.match(n) and not re.search(r'(log|plank|wood|shingle|leaves)', n):
            cnt[g.pal[s][0]] += 1
    for name, c in cnt.most_common(8):
        if name != wall and c >= 40 and stairs_of(name, valid):
            return name
    return None


def plan(g, valid):
    ops = []
    used = set()
    for d in DIRS:
        dx, dz = DIRS[d]
        for ln, ts, y0, y1 in wall_runs(g, d, None):
            def cell(t, y, out=0):
                x, z = (t, ln) if dx == 0 else (ln, t)
                return (x + dx * out, y, z + dz * out)
            # plain columns: every wall cell in the span is the same plain structural block, nothing leans on it
            plain = []
            for t in ts:
                names = {g.names[g.b[cell(t, y)]] for y in range(y0, y1 + 1)}
                ok = len(names) <= 2 and all(GOOD.search(n) and not SKIP.search(n) for n in names)
                ok = ok and all(g.air(cell(t, y, 1)) for y in range(y0, y1 + 1))
                if ok:
                    # nothing in front, two cells out the base and capital need room
                    for y in (y0, y1):
                        if g.at(cell(t, y, 2)) is None or not g.air(cell(t, y, 2)):
                            ok = False
                    # ground under the shaft must exist
                    if not g.occupied(cell(t, y0 - 1, 1)) and g.at(cell(t, y0 - 1, 1)) is not None:
                        ok = False
                plain.append(ok)
            # maximal runs of plain columns
            i = 0
            while i < len(ts):
                if not plain[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(ts) and plain[j + 1]:
                    j += 1
                n = j - i + 1
                picks = []
                if 3 <= n <= 7 and n % 2 == 1:
                    picks = [i + n // 2]
                elif n >= 8:
                    k = i + 2
                    while k <= j - 2:
                        picks.append(k)
                        k += 5
                for k in picks:
                    t = ts[k]
                    full = g.pal[g.b[cell(t, y0)]][0]
                    trim = trim_of(g, full, valid)
                    if not trim:
                        continue
                    st = stairs_of(trim, valid)
                    if not st:
                        continue
                    sites = []
                    for y in range(y0, y1 + 1):
                        sites.append(cell(t, y, 1))
                    sites.append(cell(t, y0, 2))
                    sites.append(cell(t, y1, 2))
                    if any(s in used for s in sites):
                        continue
                    used.update(sites)
                    toward = OPP[d]
                    for y in range(y0, y1):
                        ops.append(('put', cell(t, y, 1), trim, {}))
                    ops.append(('put', cell(t, y1, 1), st, {'facing': toward, 'half': 'top', 'shape': 'straight', 'waterlogged': 'false'}))
                    ops.append(('put', cell(t, y0, 2), st, {'facing': toward, 'half': 'bottom', 'shape': 'straight', 'waterlogged': 'false'}))
                i = j + 1
    return ops


def one(args):
    path, valid = args
    size, pal, blocks = sgrid.load(path)
    g = L.Grid(size, pal, blocks)
    return str(path), plan(g, valid)


def main():
    words = [a for a in sys.argv[1:] if not a.startswith('--')]
    files = sorted(L.S.rglob('*.nbt'))
    if words:
        files = [f for f in files if any(w in f.as_posix() for w in words)]
    valid = S.valid_blocks()
    with Pool(6) as pool:
        rows = pool.map(one, [(f, valid) for f in files], chunksize=4)
    k, n, per = Counter(), 0, []
    for path, ops in rows:
        if ops:
            per.append((len(ops), Path(path).relative_to(L.S).as_posix()))
        for o in ops:
            k[o[0]] += 1
        if ops and '--dry' not in sys.argv:
            n += P.apply(Path(path), ops)
    per.sort(reverse=True)
    print('ops', dict(k), '(dry run)' if '--dry' in sys.argv else f'applied {n}', '|', len(per), 'templates')
    for c, p in per[:25]:
        print(f'  {c:5d} {p}')


if __name__ == '__main__':
    main()
