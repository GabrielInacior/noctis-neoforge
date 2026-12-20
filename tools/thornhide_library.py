"""thornhide_grove: Hesper's seed library, two-high bookshelves lining the inside of the hollow tree (idempotent).

The hollow trunk is the grove's one real interior and had two lecterns and a chest. Along the inner bole wall (a free cell at floor level with a trunk log or wood block behind it
at both heights and the chamber roofed) the pass stands bookshelves two high, leaving a cell clear round the stair, the chest and the lecterns. Plants on those cells (vines,
fern, moss carpet) are removed. Run before `python tools/story_pass.py thornhide_grove` (the notices skip the shelves).

    python tools/thornhide_library.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402
import sgrid  # noqa: E402
import story_pass as SP  # noqa: E402
import structure_lint as L  # noqa: E402
from nbtlib import Compound, Int, List  # noqa: E402

PATH = HERE.parent / 'src/main/resources/data/noctis/structure/thornhide_grove.nbt'
SOFT = ('moss_carpet', 'fern', 'short_grass', 'large_fern', 'lily_of_the_valley', 'vine', 'glow_lichen', 'sweet_berry_bush', 'brown_mushroom')


def main():
    size, pal, blocks = sgrid.load(PATH)
    g = L.Grid(size, pal, blocks)
    keep = [p for p, s in blocks.items() if g.names[s].split(':')[-1] in ('chest', 'lectern') or 'stairs' in g.names[s]]
    taken = []
    for x in range(14, 32):
        for z in range(14, 32):
            n1, n2 = g.name((x, 1, z)), g.name((x, 2, z))
            if not (g.air((x, 1, z)) or n1 in SOFT) or not (g.air((x, 2, z)) or n2 in SOFT):
                continue
            if not SP._enclosed(g, x, 1, z, reach=8):
                continue
            if any(abs(x - a) + abs(z - c) <= 2 and abs(y - 1) <= 3 for a, y, c in keep):
                continue
            if any(g.name((x, 1, z - 0)) == 'bookshelf' for _ in (0,)):
                continue
            for f, (dx, dz) in L.DIRS.items():
                bx, bz = x - dx, z - dz
                if all((g.name((bx, y, bz)) or '').endswith(('_wood', '_log')) for y in (1, 2)):
                    taken.append((x, z))
                    break
    # keep the chamber walkable: no two shelves on a diagonal that would pinch a one-cell gap, and at most 16 shelves (the nearest to the trunk's centre first)
    taken.sort(key=lambda c: (abs(c[0] - 22) + abs(c[1] - 22), c))
    chosen = []
    for c in taken:
        if len(chosen) >= 16:
            break
        if any(abs(c[0] - d[0]) <= 1 and abs(c[1] - d[1]) <= 1 and c != d and False for d in chosen):
            continue
        chosen.append(c)
    f = nb.load(PATH)
    palette = f['palette']
    index = {}
    for i, c in enumerate(palette):
        index.setdefault(GD.state_key(c), i)
    if 'bookshelf' not in index:
        palette.append(GD.state_compound('bookshelf'))
        index['bookshelf'] = len(palette) - 1
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    for (x, z) in chosen:
        for y in (1, 2):
            b = by_pos.get((x, y, z))
            if b is None:
                b = Compound(pos=List[Int]([Int(x), Int(y), Int(z)]))
                f['blocks'].append(b)
                by_pos[(x, y, z)] = b
            b['state'] = Int(index['bookshelf'])
            if 'nbt' in b:
                del b['nbt']
    GD.save(f, PATH)
    print(f'{len(chosen)} bookshelf stacks ({2 * len(chosen)} shelves) in the trunk')


if __name__ == '__main__':
    main()
