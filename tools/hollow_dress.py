"""Floors, stairs, doors and rooms for the hollow towers of the single templates (generator-level rebuild done as an idempotent pass on the NBT).

Several singles were built as shells: a tower is a 30-block empty shaft with a cap on top (blood_cathedral), a gatehouse tower is a hollow box (seraph_gate),
a keep is four empty corner towers round a court (ember_bastion). This pass finds those shafts again in the finished template and builds them out:

  1. shaft = a group of columns that are enclosed air for 15 blocks or more, capped by a solid roof, 16 to 150 cells wide, with a wall round the rim;
  2. a floor slab every 7 blocks (a stair of 7 steps rises exactly one storey), the stair along a row of the shaft that is 7 cells long, flights alternating
     between the north and the south side, the slab left open over the stair's headroom;
  3. a doorway cut through the wall at the foot of the shaft where the outside has walkable ground;
  4. every storey is a room of the recipe list the structure gives for its shaft (rooms.RECIPES), furnished like a dungeon room;
  5. an optional chest in one of the rooms (a real chest with a loot table), where the list says so.

Skipped when a shaft is already floored (no run of 15 air cells is left), so it is safe to run twice. Called from tools/castle_dress.py before the lamps
are laid. `python tools/hollow_dress.py <id>` lists the shafts it finds without writing.
"""
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import rooms as R  # noqa: E402

STOREY = 7
# per structure: floor block, stair block, recipes for the storeys from the ground up (ground first), chest storey index (or None) and its loot table
PLANS = {
    'blood_cathedral': dict(floor='dark_oak_planks', stair='dark_oak_stairs', style='vesper', loot='noctis:blood_cathedral',
                            rooms=['watch_room', 'scriptorium', 'sacristy', 'ossuary_room', 'belfry'], chest=2),
    'ember_bastion': dict(floor='spruce_planks', stair='spruce_stairs', style='cinder', loot='noctis:ember_bastion',
                          rooms=['forge_hall', 'armory', 'treasury', 'watch_room'], chest=2),
    'seraph_gate': dict(floor='spruce_planks', stair='stone_brick_stairs', style='pale', loot='noctis:chests/seraph_gate',
                        rooms=['watch_room', 'armory', 'shrine', 'barracks', 'watch_room'], chest=1),
}


def find_shafts(t, size, min_h=15):
    """[dict(cells, ya, yb)] enclosed tall voids of the template (see the module doc)."""
    sx, sy, sz = size
    air = np.ones((sx, sy + 1, sz), bool)          # a cell the template does not list holds nothing (above the ground it is open air)
    for (x, y, zz), k in t.b.items():
        if 0 <= x < sx and 0 <= y < sy and 0 <= zz < sz:
            air[x, y, zz] = R.isair(k)
    solid = ~air
    runs = {}
    for x in range(sx):
        for z in range(sz):
            y = 1
            col = air[x, :, z]
            while y < sy:
                if col[y]:
                    y0 = y
                    while y < sy and col[y]:
                        y += 1
                    if y - y0 >= min_h and y < sy and solid[x, y, z]:
                        runs[(x, z)] = (y0, y - 1)
                else:
                    y += 1
    seen, shafts = set(), []
    for c in runs:
        if c in seen:
            continue
        ya, yb = runs[c]
        comp, stack = [], [c]
        seen.add(c)
        while stack:
            a = stack.pop()
            comp.append(a)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (a[0] + dx, a[1] + dz)
                if n in runs and n not in seen and abs(runs[n][0] - ya) <= 1 and abs(runs[n][1] - yb) <= 1:
                    seen.add(n)
                    stack.append(n)
        if not 16 <= len(comp) <= 150:
            continue
        cs = set(comp)
        mid = (ya + yb) // 2
        rim = [(x + dx, z + dz) for x, z in cs for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, z + dz) not in cs]
        if sum(1 for x, z in rim if not air[x, mid, z]) < 0.75 * len(rim):
            continue
        shafts.append(dict(cells=cs, ya=ya, yb=yb))
    return shafts


def lane(cells, north=True, length=STOREY):
    """x0, z of a row of the shaft with `length` cells in a row, on the north (smallest z) or south side; None when there is none."""
    rows = sorted({z for _, z in cells}, reverse=not north)
    for z in rows:
        xs = sorted(x for x, zz in cells if zz == z)
        for x0 in xs:
            if all((x0 + k, z) in cells for k in range(length)):
                return x0, z
    return None


def build(t, sh, plan, size, name):
    """Floors, stairs and rooms of one shaft. Returns (storeys, doors, chests) with chests as [(pos, state, loot)]."""
    cells, ya, yb = sh['cells'], sh['ya'], sh['yb']
    base = ya - 1
    floors = [base + STOREY * k for k in range(1, 20) if base + STOREY * k <= yb - 4]
    if not floors:
        return 0, 0, []
    fl, st = plan['floor'], plan['stair']
    chests = []
    flights = []
    for k in range(len(floors)):
        north = (k % 2 == 0)
        ln = lane(cells, north) or lane(cells, not north)
        flights.append(ln)
    for k, y in enumerate(floors):
        below = flights[k]                                    # the flight that arrives on this floor from the storey under it
        opening = set()
        if below:
            x0, z0 = below[0], below[1]
            opening = {(x0 + j, z0) for j in (3, 4, 5)}
        for x, z in cells:
            if (x, z) in opening:
                t.b[(x, y, z)] = 'air'
            else:
                t.b[(x, y, z)] = fl
        # the stair that climbs from the floor under this one to this one
    for k, ln in enumerate(flights):
        y0 = base + STOREY * k
        if not ln:
            continue
        x0, z0 = ln
        dirn = 'east' if (z0 == min(z for _, z in cells) or True) and k % 2 == 0 else 'west'
        # a flight along the north side runs east, one along the south side runs west
        xs = [x0 + j for j in range(STOREY)] if dirn == 'east' else [x0 + STOREY - 1 - j for j in range(STOREY)]
        for j, x in enumerate(xs):
            t.b[(x, y0 + 1 + j, z0)] = f'{st}|facing={dirn},half=bottom,shape=straight'
            for h in (1, 2):
                if y0 + 1 + j + h < y0 + STOREY:
                    t.b[(x, y0 + 1 + j + h, z0)] = 'air'
        # the flight leans on the slab it climbs from: the cell under the first step is floor already
    # doors
    doors = 0
    cx = sum(x for x, _ in cells) / len(cells)
    cz = sum(z for _, z in cells) / len(cells)
    perim = [(x + dx, z + dz, dx, dz, x, z) for x, z in cells for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, z + dz) not in cells]
    best = None
    for wx, wz, dx, dz, ix, iz in perim:
        ox, oz = wx + dx, wz + dz
        if R.isair(t.b.get((ox, base + 1, oz))) and R.isair(t.b.get((ox, base + 2, oz))) and R.SK.full_cube(t.b.get((ox, base, oz)) or 'air') and \
                R.is_wall(t.b.get((wx, base + 1, wz))) and R.is_wall(t.b.get((wx, base + 2, wz))):
            score = abs(wx - cx) + abs(wz - cz)
            if best is None or score > best[0]:
                best = (score, wx, wz)
    if best:
        _, wx, wz = best
        for yy in (base + 1, base + 2):
            t.b[(wx, yy, wz)] = 'air'
        doors = 1
    return len(floors), doors, chests


def furnish_rooms(t, sh, plan, name):
    """Recipe per storey (ground first); the stair lanes stay free."""
    cells, ya = sh['cells'], sh['ya']
    base = ya - 1
    xs = [x for x, _ in cells]
    zs = [z for _, z in cells]
    P = R.Plan(t, name, plan['style'])
    done = []
    storeys = [base] + [base + STOREY * k for k in range(1, 20) if base + STOREY * k <= sh['yb'] - 4]
    for i, y in enumerate(storeys):
        kind = plan['rooms'][min(i, len(plan['rooms']) - 1)]
        z = P.zone(min(xs), min(zs), max(xs), max(zs), y, kind, h=STOREY - 1, seed=min(xs) * 7 + min(zs) * 3 + y, listed=False)
        for (x, y2, zz), k in t.b.items():
            if x in range(min(xs) - 1, max(xs) + 2) and zz in range(min(zs) - 1, max(zs) + 2) and y < y2 <= y + STOREY and re.search(r'stairs', R.base(k)):
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        z.hard.add((x + dx, zz + dz))
        try:
            R.RECIPES[kind](z)
            z.finish()
            done.append((i, kind))
        except Exception as e:
            print('  room skipped', name, kind, type(e).__name__, e)
    return done


# ---------------------------------------------------------------- halls carved into a solid mass (the ziggurat of cinder_palace)
CARVES = {
    'cinder_palace': dict(
        floor_y=4, top=11, style='cinder', floor='polished_blackstone_bricks', loot='noctis:chests/cinder_palace',
        # (kind, x1, z1, x2, z2): rooms carved into the middle tier, 7 high over the floor at y 4; walls of one block stay between them
        rooms=[('feast_hall', 27, 40, 53, 55), ('corridor', 18, 36, 62, 38), ('throne_hall', 27, 17, 53, 34), ('kitchen', 18, 40, 25, 55),
               ('forge_hall', 55, 40, 62, 55), ('armory', 18, 17, 25, 34), ('barracks', 55, 17, 62, 34)],
        # doorways 3 wide, 3 high at the floor (x1, z1, x2, z2); the entrance runs south through the grand stair to the forecourt
        doors=[(39, 39, 41, 39), (21, 39, 23, 39), (57, 39, 59, 39), (39, 35, 41, 35), (21, 35, 23, 35), (57, 35, 59, 35), (39, 56, 41, 70)],
        chests=[(19, 26, 'east'), (30, 17, 'south')],
    ),
}


def carve(t, name):
    """Hollow rooms into the solid mass, cut the doorways, furnish each room. Idempotent: skipped when the first room already holds air."""
    c = CARVES.get(name)
    if not c:
        return ''
    fy, top = c['floor_y'], c['top']
    kind0, x1, z1, x2, z2 = c['rooms'][0]
    if R.isair(t.b.get(((x1 + x2) // 2, fy + 2, (z1 + z2) // 2))):
        return 'already carved'
    for kind, x1, z1, x2, z2 in c['rooms']:
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                t.b[(x, fy, z)] = c['floor']
                for y in range(fy + 1, top + 1):
                    t.b[(x, y, z)] = 'air'
    for x1, z1, x2, z2 in c['doors']:
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if not R.SK.full_cube(t.b.get((x, fy, z)) or 'air'):
                    t.b[(x, fy, z)] = c['floor']
                for y in range(fy + 1, fy + 4 if z <= 56 else fy + 5):
                    t.b[(x, y, z)] = 'air'
    P = R.Plan(t, name, c['style'])
    done = []
    for kind, x1, z1, x2, z2 in c['rooms']:
        z = P.zone(x1, z1, x2, z2, fy, 'antechamber' if kind == 'corridor' else kind, h=top - fy, seed=x1 * 5 + z1, listed=False)
        for dx1, dz1, dx2, dz2 in c['doors']:
            for x in range(dx1 - 1, dx2 + 2):
                for zz in range(dz1 - 1, dz2 + 2):
                    z.hard.add((x, zz))
        try:
            if kind == 'corridor':
                R.RECIPES['antechamber'](z, toward='east', lore=False)
            else:
                R.RECIPES[kind](z)
            z.finish()
            done.append(kind)
        except Exception as e:
            print('  carve room skipped', name, kind, type(e).__name__, e)
    tiles = getattr(t, 'hollow_tiles', {})
    for x, z, face in c['chests']:
        dx, dz = R.DIRS[face]
        if R.isair(t.b.get((x, fy + 1, z))) and R.is_wall(t.b.get((x - dx, fy + 1, z - dz))):
            t.b[(x, fy + 1, z)] = f'chest|facing={face},type=single'
            tiles[(x, fy + 1, z)] = c['loot']
    t.hollow_tiles = tiles
    return 'rooms=' + ','.join(done) + f' chests={len(tiles)}'


def apply(t, name, size):
    """Run the pass on the loaded template t (holes already stone); returns a summary string or '' when the id has no plan."""
    carved = carve(t, name)
    plan = PLANS.get(name)
    if not plan:
        return carved
    out = [carved] if carved else []
    for sh in find_shafts(t, size):
        nf, doors, _ = build(t, sh, plan, size, name)
        done = furnish_rooms(t, sh, plan, name) if nf else []
        out.append(f'shaft {min(x for x, _ in sh["cells"])},{min(z for _, z in sh["cells"])} floors={nf} door={doors} rooms={[k for _, k in done]}')
    return '; '.join(out)


if __name__ == '__main__':
    import gore_dressing as G
    from castle_dress import STRUCT
    for name in sys.argv[1:]:
        f, t = G.load(STRUCT / (name + '.nbt'), name)
        size = tuple(int(v) for v in f['size'])
        for sh in find_shafts(t, size):
            xs = [x for x, _ in sh['cells']]
            zs = [z for _, z in sh['cells']]
            print(name, 'shaft x%d-%d z%d-%d y%d-%d cells=%d' % (min(xs), max(xs), min(zs), max(zs), sh['ya'], sh['yb'], len(sh['cells'])))
