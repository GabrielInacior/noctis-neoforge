"""Fill the sealed voids of the faction settlements: roof cavities, hollow wall cores and spaces no door or stair leads to.

Runs LAST in the pipeline of a settlement (after towns.py, city_dressing.py, roof_dressing.py and lighting.py). A gable, a hip or a flat
deck leaves a cavity under the roof and a thick wall leaves a hollow core. Nobody can walk into it, but it is dark, so hostile mobs
spawn there, and it reads as an enclosed room to tools/audit_structures.py (unr%, unrFl). The pass finds the standing cells that the flood
fill of audit_structures.reach_map cannot reach (seeds: every open-sky standing cell and every standing cell on the edge of the template, which
is where a neighbouring jigsaw piece continues a wall walk, a stair or a street), groups them in clumps and fills the whole column of air
over each cell with the style's plank block. A clump that holds furniture, a chest, a bed or a light is NOT filled: it is a room that lost its
way in. Before the fill the pass tries to give such a room its way back: a body, a chained skeleton or a small piece of furniture
standing in a doorway, a corridor or a landing (the gore pass and the late dressing passes know nothing of walking) is removed when
it separates a reached cell from a lost one, and the flood fill is run again. What is still shut in afterwards is listed
(tools/voidfill.py <id> --list) as a bug of the generator.

    python tools/voidfill.py                     every settlement
    python tools/voidfill.py vesper_town ...     only these
    python tools/voidfill.py --list              only list, change nothing

The pass is idempotent: after it there is nothing left to fill.
"""
import re
import sys
from collections import Counter, deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_structures as AS  # noqa: E402
import gore_dressing as GD  # noqa: E402
import lighting as LG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HORIZ = AS.HORIZ
SETTLEMENTS = sorted(AS.SETTLEMENTS)
KEEP = AS.re.compile(r'(^|_)(chest|barrel|bed|table|desk|chair|armchair|shelf|bookcase|altar|statue|workbench|anvil|furnace|hearth|forge|coffin|spawner|loom|stove|crate|wardrobe|hutch|sofa|stool|lectern|piano)(_|$)')


def seeds_for(sc):
    stand, roofed, _ = AS.reach_map(sc, seeds=[])
    edge = np.zeros_like(stand)
    edge[0, :, :] = edge[-1, :, :] = True
    edge[:, :, 0] = edge[:, :, -1] = True
    sd = (stand & ~roofed) | (stand & edge)
    return [tuple(int(v) for v in c) for c in np.argwhere(sd)]


def clumps(lost):
    sx, sy, sz = lost.shape
    todo = {tuple(int(v) for v in c) for c in np.argwhere(lost)}
    out = []
    while todo:
        c = todo.pop()
        grp = [c]
        q = deque([c])
        while q:
            x, y, z = q.popleft()
            for dx, dz in HORIZ:
                for dy in (0, 1, -1):
                    n = (x + dx, y + dy, z + dz)
                    if n in todo:
                        todo.discard(n)
                        grp.append(n)
                        q.append(n)
        out.append(grp)
    return out


def analyse(rel):
    """(cells to fill, clumps kept because they hold furniture, unreachable containers) for one template."""
    sc = AS.Scene(rel)
    stand, roofed, seen = AS.reach_map(sc, seeds=seeds_for(sc))
    lost = stand & roofed & ~seen
    sx, sy, sz = sc.size
    solid = ~(sc.airish[sc.g]) & ~np.array([bool(AS.AI.THIN.search(n)) for n in sc.names] + [True])[sc.g] & ~sc.rock      # a cell the template never wrote is the world's own (air above the ground)
    thing = np.array([bool(KEEP.search(n)) for n in sc.names] + [False])[sc.g]
    fill, kept = set(), []
    for grp in clumps(lost):
        if len(grp) < 2:
            continue
        busy = False
        for x, y, z in grp:
            for yy in (y - 1, y, y + 1):
                for dx, dz in ((0, 0),) + tuple(HORIZ):
                    a, c = x + dx, z + dz
                    if 0 <= a < sx and 0 <= c < sz and 0 <= yy < sy and thing[a, yy, c]:
                        busy = True
        if busy:
            kept.append((len(grp),) + min(grp))
            continue
        for x, y, z in grp:
            yy = y
            while yy < sy and not solid[x, yy, z] and yy - y < 14:
                fill.add((x, yy, z))
                yy += 1
    chests = []
    for pos in sc.tiles:
        x, y, z = pos
        if not AS.CONTAINER.search(sc.name_at(x, y, z)):
            continue
        if not any(0 <= x + dx < sx and 0 <= z + dz < sz and 0 <= y + dy < sy and seen[x + dx, y + dy, z + dz] for dx, dz in HORIZ for dy in (0, -1, 1)):
            chests.append((sc.name_at(x, y, z), x, y, z))
    return fill, kept, chests, sc.origin


GORE_NAME = AS.re.compile(r'(skeleton|bone_pile|entrails|corpse|hanging_body|(^|_)cage($|_)|blood|gibbet|remains|shackle|manacle|noose|cobweb|gore|body)')
SMALL = AS.re.compile(r'(chair|armchair|stool|(^|_)table|(^|_)bench|settle|street_|sack|crate|(^|_)rack|dummy|pot$|flower|planter|brazier|globe|vase|urn|bucket|basket)')
KEEP_HARD = AS.re.compile(r'(door|stairs|slab|glass|pane|bars|fence|wall$|log|planks|brick|stone|ladder|chest|barrel|spawner|lectern|bed|bookcase|wardrobe|fireplace|hearth|forge|furnace)')


def blockers(sc, stand, seen, lost, level):
    """Cells to clear so that a lost clump touches a reached cell. level 0: gore only; level 1: also small furniture."""
    sx, sy, sz = sc.size
    names = sc.names + ['air']
    ok = np.zeros(len(names), bool)
    for i, n in enumerate(names):
        hard = bool(KEEP_HARD.search(n)) and not GORE_NAME.search(n)
        ok[i] = (not hard) and (bool(GORE_NAME.search(n)) or (level >= 1 and bool(SMALL.search(n))))
    g = sc.g
    tiles = set(sc.tiles)
    out = set()
    for x, y, z in (tuple(int(v) for v in c) for c in np.argwhere(lost)):
        for dx, dz in HORIZ:
            mx, mz = x + dx, z + dz
            ax, az = x + 2 * dx, z + 2 * dz
            if not (0 <= ax < sx and 0 <= az < sz):
                continue
            for dy in (0, 1, -1):
                ay = y + dy
                if not (0 <= ay < sy) or not seen[ax, ay, az]:
                    continue
                cells = [(mx, yy, mz) for yy in range(min(y, ay), min(y, ay) + 3) if 0 <= yy < sy]
                bad = [c for c in cells if sc.grid[c] >= 0 and not sc.rock[c] and not sc.airish[sc.grid[c]] and not AS.AI.THIN.search(sc.names[sc.grid[c]])]
                if bad and all(ok[sc.grid[c]] and c not in tiles for c in bad):
                    out.update(bad)
    # the cell beside a lost cell on the same side, when it is the blocker itself (a body lying on the way)
    for x, y, z in (tuple(int(v) for v in c) for c in np.argwhere(lost)):
        for dx, dz in HORIZ:
            mx, mz = x + dx, z + dz
            if not (0 <= mx < sx and 0 <= mz < sz):
                continue
            for dy in (0, 1):
                yy = y + dy
                if yy < sy and sc.grid[mx, yy, mz] >= 0 and ok[sc.grid[mx, yy, mz]] and (mx, yy, mz) not in tiles:
                    # the neighbour cell is a blocker only when a reached cell lies right behind it
                    ax, az = mx + dx, mz + dz
                    if 0 <= ax < sx and 0 <= az < sz and any(0 <= y + d < sy and seen[ax, y + d, az] for d in (-1, 0, 1)):
                        out.add((mx, yy, mz))
    return out


def unblock(path, rel, limit=4):
    """Clear gore and small furniture that shuts a furnished room in. Returns the number of blocks cleared."""
    cleared = 0
    for it in range(limit):
        sc = AS.Scene(rel)
        stand, roofed, seen = AS.reach_map(sc, seeds=seeds_for(sc))
        lost = stand & roofed & ~seen
        if not lost.any():
            break
        cells = blockers(sc, stand, seen, lost, 0 if it < 2 else 1)
        if not cells:
            break
        f, t = GD.load(path, path.stem)
        ox, oy, oz = sc.origin
        for x, y, z in cells:
            t.b[(x + ox, y + oy, z + oz)] = 'air'
        LG.write(f, t, {}, path)
        cleared += len(cells)
    return cleared


NOT_FULL = AS.re.compile(r'(stairs|slab|pane|bars|glass|door|trapdoor|fence|_wall|ladder|lantern|chain|sign|banner|torch|candle|carpet|rail|plate|button|bed|chair|table|desk|'
                         r'shelf|bookcase|chest|barrel|sconce|chandelier|vine|flower|pot|head|skull|rug|lever|air|water|lava|leaves|cobweb|moss|grass|fern|bush|bone|blood|'
                         r'skeleton|corpse|mirror|clock|curtain|tapestry|pillar|column|capital|plinth|statue|pew|stool|sofa|candelabra|bench|crate|sack|loom|stove|hearth|'
                         r'fireplace|cauldron|anvil|altar|coffin|window|shutter|lattice|gate|hanging|bracket|eave|ridge|shingle|finial|vane|brazier|globe|piano|spawner|jigsaw)')
DIRV = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPPF = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}


def ladder_links(sc, stand, seen, lost, busy_cells):
    """Candidate ladders joining a lost room cell to a reached floor straight below or above it: (score, x, y_low, y_up, z, facing)."""
    sx, sy, sz = sc.size
    names = sc.names + ['air']
    g = sc.g
    full = np.array([not NOT_FULL.search(n) for n in names])[g] & ~sc.rock     # a cell the template never wrote is air in the world: nothing to hang on
    tiles = set(sc.tiles)
    free = sc.airish[g] | np.array([bool(AS.AI.THIN.search(n)) and not re.search(r'(ladder)', n) for n in names])[g] | sc.rock
    out = []
    for x, y, z in busy_cells:
        for r_dy in range(-8, 9):
            ry = y + r_dy
            if abs(r_dy) < 3 or not (0 <= ry < sy) or not seen[x, ry, z] or not stand[x, ry, z]:
                continue
            lo, up = min(y, ry), max(y, ry)
            col = [(x, yy, z) for yy in range(lo + 1, up + 3)]
            # the cells between must be air, except at most two solid cells of the deck (never a tile entity)
            solid_cells = [c for c in col if c[1] < up + 1 and not free[c]]
            if len(solid_cells) > 2 or any(c in tiles or not full[c] for c in solid_cells):
                continue
            if any(not free[c] for c in col if c[1] >= up + 1):
                continue
            for f, (dx, dz) in DIRV.items():          # f: the way the ladder faces (toward the free cell); the wall is behind it
                bx, bz = x - dx, z - dz
                fx, fz = x + dx, z + dz
                if not (0 <= bx < sx and 0 <= bz < sz and 0 <= fx < sx and 0 <= fz < sz):
                    continue
                if not all(full[bx, yy, bz] for yy in range(lo, up + 2)):
                    continue
                # a free standing cell in front of the foot and of the top
                if not (free[fx, lo, fz] and free[fx, lo + 1, fz] and free[fx, up, fz] and free[fx, up + 1, fz]):
                    continue
                sc_ = 0
                for yy in (lo, up):
                    for ddx in range(-2, 3):
                        for ddz in range(-2, 3):
                            a_, b_ = fx + ddx, fz + ddz
                            if 0 <= a_ < sx and 0 <= b_ < sz and free[a_, yy, b_] and free[a_, yy + 1, b_]:
                                sc_ += 1
                out.append((sc_, x, lo, up, z, f))
    return out


def doorway_links(sc, stand, seen, busy_cells):
    """Candidate archways: a wall of one or two blocks between a lost room cell and a reached floor on the same level. (score, cells to clear)."""
    sx, sy, sz = sc.size
    names = sc.names + ['air']
    g = sc.g
    full = np.array([not NOT_FULL.search(n) for n in names])[g] & ~sc.rock
    tiles = set(sc.tiles)
    free = sc.airish[g] | sc.rock
    out = []
    for x, y, z in busy_cells:
        for f, (dx, dz) in DIRV.items():
            for thick in (1, 2):
                wall = [(x + dx * k, z + dz * k) for k in range(1, thick + 1)]
                ax, az = x + dx * (thick + 1), z + dz * (thick + 1)
                if not (0 <= ax < sx and 0 <= az < sz and all(0 <= a < sx and 0 <= b < sz for a, b in wall)):
                    continue
                if not (seen[ax, y, az] and stand[ax, y, az]):
                    continue
                ok = True
                for a, b in wall:
                    if not (full[a, y, b] and full[a, y + 1, b] and (a, y, b) not in tiles and (a, y + 1, b) not in tiles and full[a, y - 1, b]):
                        ok = False
                if not ok:
                    continue
                out.append((-thick, [(a, yy, b) for a, b in wall for yy in (y, y + 1)]))
    return out


def connect(path, rel, limit=12):
    """Give an enclosed, furnished room a ladder to the floor below or above it. Returns the number of ladders built."""
    built = 0
    thing_re = KEEP
    for it in range(limit):
        sc = AS.Scene(rel)
        stand, roofed, seen = AS.reach_map(sc, seeds=seeds_for(sc))
        lost = stand & roofed & ~seen
        if not lost.any():
            break
        sx, sy, sz = sc.size
        thing = np.array([bool(thing_re.search(n)) for n in sc.names] + [False])[sc.g]
        busy_groups = []
        for grp in clumps(lost):
            if len(grp) < 3:
                continue
            if any(thing[a, yy, c] for x, y, z in grp for yy in (y - 1, y, y + 1) for dx, dz in ((0, 0),) + tuple(HORIZ)
                   for a, c in ((x + dx, z + dz),) if 0 <= a < sx and 0 <= c < sz and 0 <= yy < sy):
                busy_groups.append(grp)
        if not busy_groups:
            break
        f, t = GD.load(path, path.stem)
        ox, oy, oz = sc.origin
        did = 0
        for grp in sorted(busy_groups, key=len, reverse=True):
            cands = ladder_links(sc, stand, seen, lost, grp)
            if cands:
                cands.sort(reverse=True)
                _, x, lo, up, z, fc = cands[0]
                for yy in range(lo, up + 1):
                    t.b[(x + ox, yy + oy, z + oz)] = 'ladder|facing=' + fc
                did += 1
                built += 1
                break                                   # one per pass: the reach changes after each
            doors = doorway_links(sc, stand, seen, grp)
            if doors:
                doors.sort(key=lambda d: d[0], reverse=True)
                for (a, yy, c) in doors[0][1]:
                    t.b[(a + ox, yy + oy, c + oz)] = 'air'
                did += 1
                built += 1
                break
        if not did:
            break
        LG.write(f, t, {}, path)
    return built


def backing(path, plank):
    """A ladder hangs on a block: where the cell behind a ladder is air or was never written (the cavity of a roof), it becomes the style's planks."""
    f, t = GD.load(path, path.stem)
    fixed = 0
    for pos, k in list(t.b.items()):
        if k.split('|')[0] != 'ladder':
            continue
        fc = 'north'
        for kv in k.partition('|')[2].split(','):
            if kv.startswith('facing='):
                fc = kv[7:]
        dx, dz = DIRV[fc]
        back = (pos[0] - dx, pos[1], pos[2] - dz)
        cur = t.b.get(back, 'air')
        if cur.split('|')[0] in ('air', 'cave_air') or AS.AI.THIN.search(cur.split('|')[0]):
            t.b[back] = plank
            fixed += 1
    return f, t, fixed


def fill_piece(a):
    path, plank, listing = a
    rel = path.relative_to(AS.S).as_posix()[:-4]
    if not listing:
        unblock(path, rel)
        connect(path, rel)
        unblock(path, rel)
    fill, kept, chests, origin = analyse(rel)
    total = len(fill)
    for _ in range(3):
        if not fill or listing:
            break
        f, t = GD.load(path, path.stem)
        ox, oy, oz = origin
        for x, y, z in fill:
            p = (x + ox, y + oy, z + oz)
            if t.b.get(p, 'air') in ('air', 'cave_air') or AS.AI.THIN.search(t.b.get(p, 'air').split('|')[0]):
                t.b[p] = plank
        LG.write(f, t, {}, path)
        fill, kept, chests, origin = analyse(rel)
        total += len(fill)
    f, t, nb_ = backing(path, plank)
    if nb_ and not listing:
        LG.write(f, t, {}, path)
    return rel, total, kept, chests


def style_planks():
    import towns as T
    return {sid: T.SPECS[sid]['style'].planks for sid in SETTLEMENTS if sid in T.SPECS}


def run(args, listing=False):
    planks = style_planks()
    jobs = []
    for sid in SETTLEMENTS:
        if args and sid not in args:
            continue
        files = [AS.S / (sid + '.nbt')] + sorted((AS.S / 'towns' / sid).glob('*.nbt'))
        jobs += [(p, planks[sid], listing) for p in files if p.exists()]
    from multiprocessing import Pool
    tot = kept_n = 0
    with Pool(min(10, len(jobs) or 1)) as pool:
        for rel, n, kept, chests in pool.imap_unordered(fill_piece, jobs):
            tot += n
            kept_n += len(kept)
            if kept or chests:
                print(f'{rel:50s} filled {n:>5d} cells, rooms with a thing in them left: {kept[:4]}, unreachable containers: {chests[:4]}', flush=True)
    print(f'voidfill: {len(jobs)} templates, {tot} cells {"to fill" if listing else "filled"}, {kept_n} furnished clumps left alone')


if __name__ == '__main__':
    run([a for a in sys.argv[1:] if not a.startswith('--')], '--list' in sys.argv)
