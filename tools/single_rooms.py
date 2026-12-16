"""Room finder and room-by-room furnishing for the single-piece structures (castles, cathedrals, keeps, abbeys, towers ...).

The dungeons know their rooms because their generator built them. The 38 singles were written as free-hand block code, so their rooms have to be
found again in the finished template:

  1. every standing cell (floor under it, three free cells over it, a roof within 24 blocks) is marked; flood fill on one floor level groups them
     into regions (arches join neighbouring rooms, a region of more than 1400 cells is a hall already authored by its generator and is left alone);
  2. a region is cut into its largest clear rectangles (4 wide at least, 20 cells at least): the rooms;
  3. a room that already has furniture (one piece per 40 cells) is kept; a bare one gets a recipe from tools/rooms.py chosen by the structure's
     family (castle, church, tower ...), the storey (cellar, ground, upper, top) and the size (hall, mid, closet);
  4. the recipes only place props and light; chests are never added (the loot of the singles is where the generator put it).

Recipes are the same ones the dungeons use, so the furniture grammar is shared. Idempotent: a furnished room is skipped on the second run.
Called from tools/castle_dress.py; `python tools/single_rooms.py <id>` prints the room list without writing anything.
"""
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
import rooms as R  # noqa: E402

FURN = re.compile(r'(chair|armchair|stool|(^|_)bench|settle|(^|_)pew|throne|sofa|couch|(^|_)table|desk|(^|_)bed($|_)|barrel|wardrobe|(^|_)shelf|bookcase|bookshelf|'
                  r'cabinet|crate|lectern|piano|coffin|sarcophag|fireplace|cauldron|anvil|statue|(^|_)rack|mirror|clock|brazier|altar|hutch|bedroll|(^|_)cot$|'
                  r'chest$|candelabra|reliquary|plinth|maiden|treasure_pile|crypt_urn|ossuary_shelf|font$|brewing_stand|furnace|smoker|grindstone|dummy|armour_stand)')

# structure -> family; the family says which recipes its rooms take (big, mid, small) on each kind of storey
FAMILY = {
    'blood_cathedral': 'church', 'dawn_chapel': 'church', 'sunken_cathedral': 'church', 'capela': 'church', 'penitent_monastery': 'church',
    'scarlet_belfry': 'tower', 'lilin_spire': 'tower', 'arcanum_observatory': 'tower', 'gunwarden_watchtower': 'tower', 'seraph_gate': 'tower',
    'vesper_manor': 'manor', 'vesper_city': 'manor', 'thorn_court': 'manor', 'lantern_hospice': 'manor', 'hunter_village': 'manor',
    'ivory_keep': 'castle', 'vharn_citadel': 'castle', 'nyx_sanctum': 'church', 'void_observatory': 'tower', 'vesper_blood_shrine': 'church', 'cinder_palace': 'castle', 'ember_bastion': 'castle', 'fang_hold': 'castle',
}
# the singles the pass is allowed to furnish (checked one by one in plan and isometric views; the open galleries of the cathedrals and the ring yards of the
# fortresses are not rooms the finder understands, so those are left to their generators)
APPLY = {'dawn_chapel', 'fang_hold', 'ivory_keep', 'nyx_sanctum', 'scarlet_belfry', 'thorn_court', 'vesper_city', 'vharn_citadel', 'void_observatory', 'vesper_blood_shrine'}
ROLES = {   # family -> storey -> [(min area, recipe), ...] tried in order, the first whose area fits and that the structure has not used up wins
    'castle': {'cellar': ['cellar', 'ossuary_room', 'armory'], 'ground': ['feast_hall', 'barracks', 'armory', 'kitchen', 'war_room', 'watch_room'],
               'upper': ['bedchamber', 'scriptorium', 'war_room', 'barracks', 'laboratory'], 'top': ['throne_hall', 'war_room', 'bedchamber', 'treasury']},
    'church': {'cellar': ['ossuary_hall', 'cellar', 'ossuary_room'], 'ground': ['side_chapel', 'sacristy', 'baptistery', 'scriptorium', 'shrine'],
               'upper': ['scriptorium', 'sacristy', 'bedchamber', 'shrine'], 'top': ['belfry', 'scriptorium', 'shrine']},
    'tower': {'cellar': ['cellar', 'armory'], 'ground': ['watch_room', 'armory', 'barracks', 'kitchen'], 'upper': ['bedchamber', 'scriptorium', 'laboratory', 'war_room'],
              'top': ['war_room', 'belfry', 'laboratory', 'scriptorium']},
    'manor': {'cellar': ['cellar', 'kitchen'], 'ground': ['feast_hall', 'kitchen', 'scriptorium', 'bedchamber'], 'upper': ['bedchamber', 'scriptorium', 'bedchamber', 'laboratory'],
              'top': ['bedchamber', 'scriptorium', 'war_room']},
}
SMALL = ['bedchamber', 'sacristy', 'shrine', 'watch_room', 'cellar']   # what a closet (under 36 cells) may take
BIG_ONLY = {'feast_hall', 'throne_hall', 'barracks', 'armory', 'nave', 'ward'}   # recipes that need a hall


def regions(t, size):
    """[(y_floor, cells set, enclosed)] : the open volume of every level (everything that is not a wall block over a full floor, furniture included),
    grouped 4-connected; `enclosed` is true when at least 85 percent of the cells round the region are wall, door or window (a yard or a terrace is not)."""
    sx, sy, sz = size
    solid = np.zeros((sx, sy, sz), bool)
    full = np.ones((sx, sy, sz), bool)
    airc = np.ones((sx, sy, sz), bool)       # a cell that is empty air (an unlisted cell counts as terrain: not air)
    airc[:] = False
    for (x, y, z), k in t.b.items():
        if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz:
            solid[x, y, z] = R.is_wall(k)
            full[x, y, z] = R.SK.full_cube(k) or ('slab' in k and 'type=top' in k)
            airc[x, y, z] = R.isair(k)
    stand = np.zeros((sx, sy, sz), bool)
    stand[:, 1:sy - 3, :] = ~solid[:, 1:sy - 3, :] & ~solid[:, 2:sy - 2, :] & ~solid[:, 3:sy - 1, :] & full[:, 0:sy - 4, :] & ~airc[:, 0:sy - 4, :]
    csum = np.cumsum(solid[:, ::-1, :], axis=1)[:, ::-1, :]
    up = np.zeros((sx, sy, sz), bool)
    for y in range(sy - 3):
        hi = min(sy - 1, y + 24)
        up[:, y, :] = (csum[:, y + 3, :] - (csum[:, hi + 1, :] if hi + 1 < sy else 0)) > 0
    stand &= up
    out = []
    for y in range(1, sy - 3):
        layer = stand[:, y, :]
        if not layer.any():
            continue
        lab, n = ndimage.label(layer)
        for i in range(1, n + 1):
            mask = lab == i
            if mask.sum() < 20:
                continue
            cells = {(int(a), int(b)) for a, b in zip(*np.where(mask))}
            ring = ndimage.binary_dilation(mask) & ~mask
            open_ = sum(1 for a, b in zip(*np.where(ring)) if airc[a, y + 1, b] or not (solid[a, y + 1, b] or (a, y + 1, b) in t.b))
            out.append((y - 1, cells, open_ <= 0.15 * max(1, int(ring.sum()))))
    return out, solid


def rectangles(cells, limit=4):
    """Largest clear rectangles of a cell set, greedily: [(x1, z1, x2, z2)]."""
    cells = set(cells)
    out = []
    for _ in range(limit):
        if len(cells) < 20:
            break
        xs = [c[0] for c in cells]
        zs = [c[1] for c in cells]
        x0, z0 = min(xs), min(zs)
        W, H = max(xs) - x0 + 1, max(zs) - z0 + 1
        grid = np.zeros((W, H), bool)
        for x, z in cells:
            grid[x - x0, z - z0] = True
        best = (0, None)
        heights = np.zeros(H, int)
        for i in range(W):
            heights = np.where(grid[i], heights + 1, 0)
            # largest rectangle in the histogram over z whose bottom row is x = i (width counted back along x): use the transposed scan
        # simple O(W*H*W) scan: fine for the few hundred cells of a room
        for i in range(W):
            run = np.ones(H, bool)
            for j in range(i, W):
                run &= grid[j]
                # longest run of True in `run` along z
                k = 0
                start = 0
                for z in range(H + 1):
                    if z < H and run[z]:
                        if k == 0:
                            start = z
                        k += 1
                    else:
                        if k:
                            area = k * (j - i + 1)
                            if k >= 4 and (j - i + 1) >= 4 and area > best[0]:
                                best = (area, (x0 + i, z0 + start, x0 + j, z0 + start + k - 1))
                        k = 0
        if best[1] is None or best[0] < 20:
            break
        x1, z1, x2, z2 = best[1]
        out.append(best[1])
        cells -= {(x, z) for x in range(x1 - 1, x2 + 2) for z in range(z1 - 1, z2 + 2)}   # leave a wall line between two rooms of one region
    return out


def storey(y, ground, top):
    if y < ground - 1:
        return 'cellar'
    if y <= ground + 1:
        return 'ground'
    return 'top' if y >= top - 3 else 'upper'


def furniture_in(t, rect, y):
    x1, z1, x2, z2 = rect
    n = 0
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for yy in (y + 1, y + 2):
                k = t.b.get((x, yy, z))
                if k and FURN.search(R.base(k)) and not re.search(r'(wall_|hanging|sconce|lantern)', R.base(k)):
                    n += 1
    return n


def find(t, size, name):
    """Rooms of the template: [dict(y, rect, area, furniture, bare, storey)] sorted by storey and size."""
    regs, solid = regions(t, size)
    ground = getattr(t, 'G', 0)
    ys = [y for y, _, _ in regs] or [0]
    top = max(ys)
    rooms = []
    for y, cells, closed in regs:
        if len(cells) > 1400 or not closed:
            continue
        for rect in rectangles(cells):
            x1, z1, x2, z2 = rect
            area = (x2 - x1 + 1) * (z2 - z1 + 1)
            f = furniture_in(t, rect, y)
            rooms.append(dict(y=y, rect=rect, area=area, furniture=f, bare=f < max(2, area // 40), storey=storey(y, ground, top)))
    rooms.sort(key=lambda r: (r['y'], -r['area']))
    return rooms


def furnish(t, size, name, style, max_rooms=14):
    """Furnish the bare rooms of the template in place (t.b); returns the list of (storey, recipe, rect) done."""
    fam = FAMILY.get(name, 'castle')
    rooms = [r for r in find(t, size, name) if r['bare']]
    plan = R.Plan(t, name, style)
    used = {}
    done = []
    for r in sorted(rooms, key=lambda r: -r['area'])[:max_rooms]:
        pool = ROLES[fam][r['storey']]
        choice = None
        for kind in sorted(pool, key=lambda k: used.get(k, 0)):
            if kind in BIG_ONLY and r['area'] < 80:
                continue
            if r['area'] < 36 and kind not in SMALL:
                continue
            choice = kind
            break
        if choice is None:
            choice = next((k for k in SMALL), None)
        if choice is None:
            continue
        x1, z1, x2, z2 = r['rect']
        z = plan.zone(x1, z1, x2, z2, r['y'], choice, h=max(3, 6), seed=x1 * 31 + z1 * 17 + r['y'], listed=False)
        # stairs and ladders keep their approaches clear
        for x in range(x1 - 1, x2 + 2):
            for zz in range(z1 - 1, z2 + 2):
                for yy in range(r['y'] + 1, r['y'] + 4):
                    k = t.b.get((x, yy, zz))
                    if k and re.search(r'(stairs|ladder)', R.base(k)):
                        for dx in (-1, 0, 1):
                            for dz in (-1, 0, 1):
                                z.hard.add((x + dx, zz + dz))
        try:
            R.RECIPES[choice](z)
            z.finish()
        except Exception as e:   # a recipe that does not fit a room leaves it as it was
            print('  skipped', choice, r['rect'], type(e).__name__, e)
            continue
        used[choice] = used.get(choice, 0) + 1
        done.append((r['storey'], choice, r['rect'], r['y']))
    return done


if __name__ == '__main__':
    import gore_dressing as G
    from castle_dress import STRUCT
    for name in sys.argv[1:]:
        f, t = G.load(STRUCT / (name + '.nbt'), name)
        size = tuple(int(v) for v in f['size'])
        rs = find(t, size, name)
        print(name, size, 'ground', t.G, len(rs), 'rooms', sum(r['bare'] for r in rs), 'bare')
        for r in rs:
            print('  %-7s y=%-3d %-24s area=%-4d furniture=%-3d %s' % (r['storey'], r['y'], r['rect'], r['area'], r['furniture'], 'BARE' if r['bare'] else ''))
