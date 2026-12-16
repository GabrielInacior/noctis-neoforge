"""Light the rooms of the faction settlements: no furnished interior cell may stay under block light 8.

Runs after tools/towns.py, tools/city_dressing.py and tools/roof_dressing.py (the furniture of every pass is in place by then). For every piece
of a settlement it computes the block light of the template (tools/lightmap.py) and, while a standable cell next to furniture is darker than 8,
puts the nearest believable light source of the faction beside it, in this order of preference:

  1. a wall sconce at head height on plain wall (the style's own sconce, light 13),
  2. a lantern standing on a low piece of furniture (table, desk, barrel, chest, counter; light 15),
  3. a pendant lamp hung from the ceiling (light 15).

Nothing is placed in a doorway, a window, a stair or on a ladder, a source needs a free cell, and a room already lit is left alone, so the
pass is idempotent. Light from windows is not counted: monsters spawn in the dark of the night too.

    python tools/lighting.py                     light every settlement
    python tools/lighting.py vesper_town ...     only these settlements
    python tools/lighting.py --report            only count the dark cells, change nothing
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_interiors as A  # noqa: E402
import gore_dressing as GD  # noqa: E402
from lightmap import block_light, OPAQUE_NAME, NOT_OPAQUE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
import os  # noqa: E402
STRUCT = Path(os.environ.get('NOCTIS_STRUCT') or (ROOT / 'src/main/resources/data/noctis/structure'))
TARGET = 8
NEAR = 3                      # a cell this close (x, z) to furniture belongs to a furnished room
DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
TOPS = A.re.compile(r'(table|desk|barrel|(^|_)chest$|counter|hutch|trunk|shelf$|lectern|workbench|crafting|bookcase_low|settle|bench|coffin|pew_|kneeler|confessional|slab$|altar|font|rack)')


def families():
    """settlement id -> (deco family, lantern prop id) read from the generator's styles."""
    import towns as T
    out = {}
    for sid, spec in T.SPECS.items():
        S = spec['style']
        out[sid] = (S.deco, S.lantern_id)
    return out


def prop_state(name, facing='north'):
    return f'noctis:{name}|facing={facing}'


def emitters(deco):
    sc = deco + '_sconce'
    pe = deco + '_pendant'
    return sc, pe


def dark_cells(grid, names, props, light, radius=NEAR):
    M = A.masks(grid, names, props)
    furn = np.zeros(grid.shape, dtype=bool)
    for pid, n in enumerate(names):
        if A.FURN.search(n) and not A.HANG.search(n):
            furn |= (grid == pid)
    near = furn.copy()
    for ax in (0, 2):
        for sh in range(1, radius + 1):
            near |= np.roll(furn, sh, axis=ax) | np.roll(furn, -sh, axis=ax)
    # a cell two apart on the other axis too (a corner of the furniture)
    ext = near.copy()
    for sh in range(1, radius):
        ext |= np.roll(near, sh, axis=2) | np.roll(near, -sh, axis=2)
    return M, np.argwhere(M['interior'] & ~M['outdoor'] & ext & (light < TARGET))


def light_piece(path, deco, lantern, report=False, out=None):
    f, t = GD.load(path, path.stem)
    sx, sy, sz = t.sx, t.sy, t.sz
    sconce, pendant = emitters(deco)
    added = Counter()
    first = None
    for it in range(30):
        grid, names, props = A.from_blocks(t.b, (sx, sy, sz))
        light = block_light(grid, names, props)
        M, dark = dark_cells(grid, names, props, light)
        if first is None:
            first = len(dark)
        if report or not len(dark):
            break
        g = M['g']
        opaque = np.array([bool(OPAQUE_NAME.search(n)) and not NOT_OPAQUE.search(n) for n in names] + [False])[g]
        airish = M['airish'][g]
        thin = M['thin'][g]
        roofish = np.array([bool(re.search(r'(stairs|slab|shingle)', n)) for n in names] + [False])[g]
        interior = M['interior']
        top_ok = np.array([bool(TOPS.search(n)) and not A.HANG.search(n) and not A.re.search(r'(bookcase|wardrobe|clock|mirror|statue|standing)', n) for n in names] + [False])[g]
        handled = np.zeros(grid.shape, dtype=bool)
        ladm = np.array([n == 'ladder' for n in names] + [False])[g]           # a ladder cell is never a light cell
        for pid, n_ in enumerate(names):                                        # nor is the landing at the top of a staircase
            if A.STAIR.search(n_) and not re.search(r'(shingle|eave|ridge|gutter|roof)', n_) and props[pid].get('half') != 'top':
                dx_, dz_ = A.FACING.get(props[pid].get('facing', 'north'), (0, -1))
                for x_, y_, z_ in np.argwhere(grid == pid):
                    lx_, lz_ = x_ + dx_, z_ + dz_
                    if 0 <= lx_ < sx and 0 <= lz_ < sz and y_ + 1 < sy:
                        ladm[lx_, y_ + 1, lz_] = True
        placed_now = []
        pts = dark.astype(np.int32)
        for x, y, z in dark:
            if handled[x, y, z]:
                continue
            near = pts[(np.abs(pts[:, 1] - y) <= 3) & (np.abs(pts[:, 0] - x) <= 9) & (np.abs(pts[:, 2] - z) <= 9)]
            best = None

            def consider(kind, pos, state, radius, weight, extra=()):
                nonlocal best
                if ladm[pos]:
                    return
                d0 = abs(pos[0] - x) + abs(pos[1] - y) + abs(pos[2] - z)
                if d0 > radius:
                    return
                gain = int((np.abs(near - np.array(pos)).sum(axis=1) <= radius).sum()) * weight
                score = gain - d0 * .05
                if best is None or score > best[0]:
                    best = (score, pos, state, extra)
            for dx in range(-5, 6):
                for dz in range(-5, 6):
                    X, Z = x + dx, z + dz
                    if not (0 <= X < sx and 0 <= Z < sz):
                        continue
                    if any(p[0] == X and p[2] == Z and abs(p[1] - y) < 4 for p in placed_now):
                        continue
                    # 1. a sconce at head height on plain wall
                    if airish[X, y + 2, Z] and interior[X, y, Z]:
                        for d, (ax, az) in DIRS.items():
                            W = (X + ax, y + 2, Z + az)
                            if 0 <= W[0] < sx and 0 <= W[2] < sz and opaque[W] and opaque[W[0], y + 1, W[2]] and not (grid[X, y + 1, Z] >= 0 and 'door' in names[grid[X, y + 1, Z]]):
                                consider('sconce', (X, y + 2, Z), prop_state(sconce, OPP[d]), 5, 1.25)
                                break
                    # 2. a lantern on a low piece of furniture
                    if top_ok[X, y, Z] and airish[X, y + 1, Z]:
                        consider('lantern', (X, y + 1, Z), 'lantern|hanging=false', 7, 1.0)
                    # 2a. a lantern hung from a low roof or ceiling (stairs and slabs count as a ceiling)
                    if interior[X, y, Z] and airish[X, y + 1, Z] and airish[X, y, Z] and y + 2 < sy and (opaque[X, y + 2, Z] or roofish[X, y + 2, Z]):
                        consider('lantern', (X, y + 1, Z), 'lantern|hanging=true', 6, .9)
                    # 2b. a lantern standing on the floor against a wall (under a roof slope, where no sconce fits), never in a passage
                    if airish[X, y, Z] and interior[X, y, Z] and airish[X, y + 1, Z] and not thin[X, y, Z]:
                        nb = [(X + ax, Z + az) for ax, az in DIRS.values() if 0 <= X + ax < sx and 0 <= Z + az < sz]
                        walls_ = sum(1 for a, b in nb if opaque[a, y, b])
                        opens_ = sum(1 for a, b in nb if airish[a, y, b])
                        if walls_ >= 1 and opens_ >= 2 and not any(grid[a, y, b] >= 0 and 'door' in names[grid[a, y, b]] for a, b in nb):
                            consider('lantern', (X, y, Z), 'lantern|hanging=false', 6, .8)
                    # 3. a pendant under the ceiling
                    if interior[X, y, Z]:
                        for h in range(3, 44):
                            if y + h >= sy:
                                break
                            if opaque[X, y + h, Z] or roofish[X, y + h, Z]:
                                if airish[X, y + h - 1, Z] and h - 1 >= 3:
                                    if h - 1 <= 7:
                                        consider('pendant', (X, y + h - 1, Z), prop_state(pendant, 'north'), 7, 1.0)
                                    elif all(airish[X, y + k, Z] for k in range(4, h)):
                                        # a tall hall: the lamp hangs on a chain, four blocks over the floor
                                        consider('pendant', (X, y + 4, Z), prop_state(pendant, 'north'), 7, 1.0, [((X, y + k, Z), 'chain|axis=y') for k in range(5, h)])
                                break
                            if not airish[X, y + h, Z] and not thin[X, y + h, Z]:
                                break
            if best is None and airish[x, y, z] and airish[x, y + 1, z] and not ladm[x, y, z]:
                # nothing else fits (a tent, an open tower top): a lantern on the floor in a corner of the dark spot, never in a doorway
                nb = [(x + ax, z + az) for ax, az in DIRS.values() if 0 <= x + ax < sx and 0 <= z + az < sz]
                if not any(grid[a, y, b] >= 0 and 'door' in names[grid[a, y, b]] for a, b in nb):
                    best = (0, (x, y, z), 'lantern|hanging=false', ())
            if best is None:
                handled[x, y, z] = True
                continue
            _, pos, state, extra = best
            t.b[pos] = state
            for q, k in extra:
                t.b[q] = k
            placed_now.append(pos)
            added[state.split('|')[0].split(':')[-1]] += 1
            handled[max(0, x - 5):x + 6, max(0, y - 2):y + 4, max(0, z - 5):z + 6] = True
        if not placed_now:
            break
    remaining = None
    if not report and added:
        grid, names, props = A.from_blocks(t.b, (sx, sy, sz))
        remaining = len(dark_cells(grid, names, props, block_light(grid, names, props))[1])
        write(f, t, added, path if out is None else out)
    return first, remaining if remaining is not None else first, added


def write(f, t, added, path):
    """Write the new light sources into the NBT (palette entries on demand)."""
    import nbtlib as nb
    pal = f['palette']
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(GD.state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    for pos, k in t.b.items():
        b = by_pos.get(pos)
        if b is not None:
            cur = GD.state_key(pal[int(b['state'])])
            if cur == k:
                continue
            if 'nbt' in b:
                continue
        elif k in ('air', 'cave_air'):
            continue
        if k not in index:
            pal.append(GD.state_compound(k))
            index[k] = len(pal) - 1
        if b is None:
            b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = nb.Int(index[k])
    GD.save(f, path)


def job(a):
    path, deco, lantern, report = a
    return path, light_piece(path, deco, lantern, report)


def main():
    run([a for a in sys.argv[1:] if not a.startswith('--')], '--report' in sys.argv)


def run(args, report=False):
    fam = families()
    jobs = []
    for sid, (deco, lantern) in fam.items():
        if args and sid not in args:
            continue
        files = [STRUCT / (sid + '.nbt')] + sorted((STRUCT / 'towns' / sid).glob('*.nbt'))
        for p in files:
            if p.exists():
                jobs.append((p, deco, lantern, report))
    if 'wards' in args:       # the standalone ward pieces (tools/wards.py): vesper_*, frost_* and dawn_*
        for p in sorted((STRUCT / 'wards').glob('*.nbt')):
            fam_ = p.stem.split('_')[0]
            jobs.append((p, fam_, fam_ + '_lantern', report))
    tot_before = tot_after = 0
    added = Counter()
    from multiprocessing import Pool
    with Pool(min(10, len(jobs) or 1)) as pool:
        for path, (before, after, add) in pool.imap_unordered(job, jobs):
            tot_before += before
            tot_after += after
            added.update(add)
            rel = path.relative_to(STRUCT).as_posix()
            if before:
                print(f'{rel:52s} dark {before:>5d} -> {after:>5d}  {dict(add.most_common(3))}', flush=True)
    print(f'lighting: {len(jobs)} pieces, dark cells {tot_before} -> {tot_after}, added {sum(added.values())} {dict(added)}')


if __name__ == '__main__':
    main()
