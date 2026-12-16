"""Yards, towers, squares and cellars for the furnishing engine (tools/furnish.py, tools/furnish_civic.py).

The civic module furnishes the rooms of finished buildings. This one does the rest of a settlement: the outdoor props of squares, markets, gallows,
training yards and gate yards, the round tower floors of the strongholds, guard cells, cellars and the throne hall of a palace.

Outdoor placement works like the Room does indoors. Every cell is checked before a piece goes down (ground below, nothing in the way above, not
reserved, no door or gate within one cell, a free walking cell in front of anything a person has to reach) and a piece that cannot be placed
legally is skipped rather than forced. Seated pieces face the thing they are for (a bench faces the fountain, a rack faces the yard).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import furnish as FU  # noqa: E402
import furnish_civic as FC  # noqa: E402
from furnish import (Room, DIRS, OPP, LEFT, RIGHT, AIR, PLANTS, base, solid, has, piece, kit_of, place_ladder, arrive, hearth,  # noqa: E402
                     PROGRAMS)
from structures import n, st, prop, stairs, candle, slab  # noqa: E402

NOGROUND = {'water', 'lava', 'ice', 'powder_snow', 'kelp', 'seagrass'}


def face_to(x, z, tx, tz):
    """Cardinal direction from (x, z) toward (tx, tz) (the larger axis wins)."""
    dx, dz = tx - x, tz - z
    if abs(dx) > abs(dz):
        return 'east' if dx > 0 else 'west'
    return 'south' if dz > 0 else 'north'


class Out:
    """Outdoor placement on the ground level G + 1 of a template or view. `taken` holds the reserved (x, z) cells."""

    def __init__(s, t, S, keep=(), y=None):
        s.t, s.S = t, S
        s.G = t.G
        s.y = (t.G + 1) if y is None else y
        s.taken = set(keep)
        s.rnd = t.r
        s._car = None

    def carriageway(s):
        """Cells the audit counts as carriageway (street material that is not plaza paving, in a street-wide run): nothing is placed there.
        Only whole pieces are judged, as in the audit; a view over a lot has no streets of its own."""
        if s._car is None:
            s._car = set()
            t = s.t
            road = getattr(s.S, 'road', None)
            if type(t).__name__ != 'View' and road and hasattr(t, 'sx'):
                import numpy as np
                import audit_interiors as AU
                nm = lambda b: base(b)
                roads = {nm(b) for b, _ in road} if not isinstance(road, str) else {nm(road)}
                kerb = getattr(s.S, 'kerb', None)
                kerbs = {nm(kerb)} if kerb else set()
                rd = np.zeros((t.sx, t.sz), dtype=bool)
                kd = np.zeros((t.sx, t.sz), dtype=bool)
                for x in range(t.sx):
                    for z in range(t.sz):
                        b = base(t.b.get((x, s.y - 1, z)))
                        rd[x, z] = b in roads
                        kd[x, z] = b in kerbs
                for x, z in zip(*np.nonzero(AU.carriage_layer(rd, kd))):
                    s._car.add((int(x), int(z)))
        return s._car

    def blk(s, x, y, z):
        return s.t.b.get((x, y, z))

    def inside(s, x, z):
        try:
            return s.t.ok(x, s.y, z)
        except Exception:
            return True

    def ground_ok(s, x, z):
        g = s.blk(x, s.y - 1, z)
        if g is None:
            return False
        b = base(g)
        if b in AIR or b in NOGROUND or 'leaves' in b or PLANTS.search(b) or 'carpet' in b:
            return False
        return True

    def near_door(s, x, z, r=1):
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                for k in (0, 1):
                    b = base(s.blk(x + i, s.y + k, z + j))
                    if b.endswith('_door') or b.endswith('_gate'):
                        return True
        return False

    def free(s, x, z, h=1, door=True, road=False):
        if (x, z) in s.taken or not s.inside(x, z) or not s.ground_ok(x, z) or (not road and (x, z) in s.carriageway()):
            return False
        for dy in range(h):
            cur = s.blk(x, s.y + dy, z)
            if cur is not None and base(cur) not in AIR and not PLANTS.search(base(cur)):
                return False
        return not (door and s.near_door(x, z))

    def clear(s, x, z, f, depth=1, h=1):
        """The cells in front of (x, z) toward f are open ground a person can stand on."""
        dx, dz = DIRS[f]
        for k in range(1, depth + 1):
            X, Z = x + dx * k, z + dz * k
            if (X, Z) in s.taken or not s.ground_ok(X, Z):
                return False
            for dy in range(h):
                cur = s.blk(X, s.y + dy, Z)
                if cur is not None and base(cur) not in AIR and not PLANTS.search(base(cur)) and 'carpet' not in base(cur):
                    return False
        return True

    def put(s, x, z, states, claim=True):
        """states: one state string or a list of (dy, state)."""
        if isinstance(states, str):
            states = [(0, states)]
        for dy, state in states:
            s.t.put(x, s.y + dy, z, state)
        if claim:
            s.taken.add((x, z))

    def reserve(s, x1, z1, x2, z2):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                s.taken.add((x, z))

    def reserve_built(s, x1, z1, x2, z2, h=3):
        """Reserve every cell in the rectangle that already holds something above the ground."""
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for dy in range(h):
                    cur = s.blk(x, s.y + dy, z)
                    if cur is not None and base(cur) not in AIR and not PLANTS.search(base(cur)):
                        s.taken.add((x, z))
                        break

    def prop_at(s, x, z, role, f='south', h=1, door=True, depth=0):
        """Place a Noctis prop by name. Returns True when it stood."""
        if not has(role) or not s.free(x, z, h, door):
            return False
        if depth and not s.clear(x, z, f, depth):
            return False
        s.put(x, z, [(0, piece(role, f))] + ([(1, piece(role, f, True, True))] if FU.tall(role) else []))
        return True

    def scatter(s, cells, put, n_=1, gap=3, sort=None):
        """Try cells in order (shuffled unless sorted), keeping `gap` between pieces of one call. put(x, z) -> bool."""
        cells = list(cells)
        if sort is None:
            s.rnd.shuffle(cells)
        else:
            cells.sort(key=sort)
        done = []
        for x, z in cells:
            if len(done) >= n_:
                break
            if any(max(abs(x - a), abs(z - b)) < gap for a, b in done):
                continue
            if put(x, z):
                done.append((x, z))
        return done


# ================================================================ small outdoor pieces
def bench_state(S, f):
    """An outdoor seat turned to f: the park bench of the city styles, the carved log bench of the northern ones (Frostfang, Ashen, Bjornheim)."""
    if FU.FAMILY.get(S.id, 'vesper') in ('frost', 'ashen', 'bjorn') or not has('street_park_bench'):
        return prop('log_bench', f)
    return piece('street_park_bench', f)


def bench_at(O, x, z, f):
    """A seat facing f (toward what it is for), with its front free."""
    if not O.free(x, z) or not O.clear(x, z, f, 1):
        return False
    O.put(x, z, bench_state(O.S, f))
    return True


def bench_ring(O, cx, cz, r0, n_=4, start=None, skip=None):
    """n_ benches on a ring of radius r0 round (cx, cz), each facing the centre."""
    done = 0
    a0 = O.rnd.random() * math.tau if start is None else start
    for i in range(n_):
        a = a0 + i * math.tau / n_
        x, z = cx + round(math.cos(a) * r0), cz + round(math.sin(a) * r0)
        for ddx, ddz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            X, Z = x + ddx, z + ddz
            if skip and skip(X, Z):
                continue
            if bench_at(O, X, Z, face_to(X, Z, cx, cz)):
                done += 1
                break
    return done


def lamp_at(O, lamp, x, z, h=3):
    """A lamp post only on free ground, never within a cell of a door; reserved afterwards."""
    if not O.free(x, z, h + 1):
        return False
    lamp(O.t, x, O.y, z, O.S, h)
    O.taken.add((x, z))
    return True


def well(O, x, z, roofed=True):
    """A well on a 3 x 3 footing centred on (x, z): sunk water, a stone rim, four posts, a plank cover and a chain. Returns True when built."""
    S = O.S
    cells = [(x + i, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    if not all(O.free(a, b, 4) for a, b in cells):
        return False
    t, G = O.t, O.G
    for a, b in cells:
        t.put(a, G, b, S.stone)
        if (a, b) == (x, z):
            continue
        t.put(a, O.y, b, 'air')
    t.put(x, G, z, 'water')
    t.put(x, G - 1, z, S.stone)
    for a, b in cells:
        if (a, b) != (x, z):
            if abs(a - x) == 1 and abs(b - z) == 1:
                t.fill(a, O.y, b, a, O.y + 2, b, S.fence)
            else:
                t.put(a, O.y, b, slab(S.stone_s))
    if roofed:
        for a, b in cells:
            t.put(a, O.y + 3, b, slab(S.wood) if hasattr(S, 'wood') else slab(S.stone_s))
        t.put(x, O.y + 2, z, 'iron_chain')
        t.put(x, O.y + 1, z, 'iron_chain')
    for c in cells:
        O.taken.add(c)
    return True


# ================================================================ Bjornheim: storehouse, tower
def storehouse_interior(v, S, w, d, G, rank=2):
    """The stabbur loft: a granary of barrels, sacks, crates and a hutch against the walls, the stock chest with free air above, a lantern.
    The room is the plank floor at G + 3 (furniture level G + 4); the door is on local south and the ladder stands outside."""
    R = Room(v, S, 1, 1, w - 2, d - 2, G + 4, 'storeroom', rank, loot='house_' + S.id)
    PROGRAMS['storeroom'](R)
    R.lights('pendant', 8)
    return R


def tower_interior(v, S, w, G, rank=2):
    """The ground room of a Bjornheim watchtower: barrels, a weapon rack, a bench and the guards' chest; the ladder and the door stay free."""
    R = Room(v, S, 2, 2, w - 3, w - 3, G + 1, 'guardroom', rank, loot='armoury_' + S.id)
    K = R.kit
    R.wall_piece('barrel', lambda f: K.barrel(), 2, 1, 'any', window=True)
    FC.wall_deco(R, 'racks', lambda f: [(0, prop('weapon_rack', f))], 2, 1, 2)
    R.wall_piece('bench', lambda f: K.bench(f), 1, 1, 'any', window=True)
    R.chest('armoury_' + S.id)
    return R


# ================================================================ round tower floors (library tower, bastion tower)
def ring_cells(t, cx, cz, r0, r1):
    out = []
    R = int(r1) + 1
    for x in range(cx - R, cx + R + 1):
        for z in range(cz - R, cz + R + 1):
            d = math.hypot(x - cx, z - cz)
            if r0 < d <= r1:
                out.append((x, z, d))
    return out


def tower_floor(t, S, cx, cz, y, rad, kind, lad, rnd, fl=0):
    """Furnish a round floor disc at level y (the floor blocks are at y, furniture at y + 1) of radius rad. lad = (x, z) of the ladder cell:
    its access cell and the cells beside it stay open. kind: 'library' (shelves round the wall, a reading table and lectern in the middle)
    or 'armoury' (racks on the wall, barrels and crates against it, a bench and a table). Pieces stand on the floor, against the wall ring."""
    fam = kit_of(S).family
    K = kit_of(S)
    fy = y + 1
    lx, lz = lad
    keep = set()
    for i in range(-1, 2):
        for j in range(-1, 2):
            keep.add((lx + i, lz + j))

    def air(x, zz, h=1):
        for dy in range(h):
            if base(t.b.get((x, fy + dy, zz))) not in AIR and not PLANTS.search(base(t.b.get((x, fy + dy, zz)))):
                return False
        return base(t.b.get((x, y, zz))) not in AIR and (x, zz) not in keep

    wall = [(x, z, d) for x, z, d in ring_cells(t, cx, cz, rad - 1.5, rad) if air(x, z, 2)]
    # against-the-wall cells are the outer ring of free floor
    rnd.shuffle(wall)
    placed = []

    def far(x, z, g):
        return all(max(abs(x - a), abs(z - b)) >= g for a, b in placed)

    def mark(x, z):
        placed.append((x, z))
        keep.add((x, z))

    if kind == 'library':
        for x, z, d in sorted(wall, key=lambda c: math.atan2(c[1] - cz, c[0] - cx)):
            if (x + z) % 3 == 0:
                continue
            if air(x, z, 2):
                t.put(x, fy, z, 'bookshelf')
                t.put(x, fy + 1, z, 'bookshelf')
                keep.add((x, z))
        for x, z, d in wall:
            if (x, z) in keep or not far(x, z, 4):
                continue
            if (x + z) % 3 == 0 and air(x, z, 2):
                if has(fam + '_library_ladder') and False:
                    pass
                t.put(x, fy, z, candle('white' if S.clan != 2 else 'brown', 3, True))
                mark(x, z)
        # the reading group in the middle: a table with chairs, a lectern, the globe or runeforge
        mid = [(x, z) for x in range(cx - 1, cx + 2) for z in range(cz - 1, cz + 2) if air(x, z, 1)]
        if len(mid) >= 5:
            t.put(cx, fy, cz, n('runeforge') if fl % 2 else (S.table if getattr(S, 'table', None) else 'spruce_slab|type=top'))
            t.put(cx, fy + 1, cz, candle('white', 2, True)) if not fl % 2 else None
            keep.add((cx, cz))
            for dx, dz, f in ((0, -1, 'south'), (0, 1, 'north'), (-1, 0, 'east'), (1, 0, 'west')):
                x, z = cx + dx, cz + dz
                if air(x, z, 1) and (x, z) != (lx, lz) and rnd.random() < .6:
                    t.put(x, fy, z, S.chair if False else K.chair(f)[0][1])
                    keep.add((x, z))
    else:
        racks = 0
        for x, z, d in wall:
            if (x, z) in keep or not far(x, z, 3):
                continue
            f = face_to(x, z, cx, cz)
            if racks < 3:
                t.put(x, fy, z, prop('weapon_rack', f))
                racks += 1
            elif rnd.random() < .5:
                t.put(x, fy, z, st('barrel', facing='up'))
            else:
                states = K.crate(f) or K.barrel()
                for dy, state in states:
                    t.put(x, fy + dy, z, state)
            mark(x, z)
        mid = (cx, cz)
        if air(cx, cz, 1):
            t.put(cx, fy, cz, S.table if getattr(S, 'table', None) else 'spruce_slab|type=top')
            keep.add((cx, cz))
            for dx, dz, f in ((0, -1, 'south'), (0, 1, 'north'), (-1, 0, 'east'), (1, 0, 'west')):
                x, z = cx + dx, cz + dz
                if air(x, z, 1) and rnd.random() < .5:
                    t.put(x, fy, z, K.bench(f)[0][1])
                    keep.add((x, z))
    return placed


# ================================================================ training yard, gallows, gate yard, cellars
def training_props(t, S, x1, z1, x2, z2, lamp):
    """Weapon stands against the inside of the fence facing the yard, benches round the sparring ring facing it, a well in a corner, a bounty
    board by the gate and a lamp at each corner post. The hay targets and the dummies are built by the yard itself."""
    G = t.G
    O = Out(t, S, ())
    S = O.S
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    O.reserve(cx - 1, z1, cx + 1, z2)       # the gate aisle across the yard
    O.reserve_built(x1, z1, x2, z2, 4)
    # weapon stands against the side fences
    racks = []
    for x, f in ((x1 + 1, 'east'), (x2 - 1, 'west')):
        zs = [z for z in range(z1 + 3, z2 - 2, 3) if abs(z - cz) > 3]
        for z in zs:
            if O.prop_at(x, z, 'dawn_armour_stand' if has('dawn_armour_stand') and S.clan == 3 and len(racks) % 3 == 2 else 'weapon_rack', f, depth=1, door=False):
                racks.append((x, z))
    # benches facing the ring
    for dx, f in ((-5, 'east'), (5, 'west')):
        for dz in (-1, 1):
            bench_at(O, cx + dx, cz + dz, f)
    # a well in the corner furthest from the gate row, a notice board by the gate
    for wx, wz in ((x1 + 3, z2 - 3), (x2 - 3, z2 - 3), (x1 + 3, z1 + 4), (x2 - 3, z1 + 4)):
        if well(O, wx, wz):
            break
    for gx, gz, f in ((cx + 2, z2 - 1, 'north'), (cx - 2, z1 + 1, 'south')):
        if has('bounty_board') and O.free(gx, gz, 2):
            O.put(gx, gz, n('bounty_board') + '|facing=' + f) if False else O.put(gx, gz, n('bounty_board'))
            break
    for lx, lz in ((x1 + 1, z1 + 1), (x2 - 1, z1 + 1), (x1 + 1, z2 - 1), (x2 - 1, z2 - 1)):
        lamp_at(O, lamp, lx, lz, 2)
    return O


def gallows_props(t, S, x, z, lamp):
    """The crowd side of a gallows: rows of benches facing the stage, barrels of pitch by the stage, a bounty board and two lamps on the approach.
    The stage covers x - 3 .. x + 3, z - 2 .. z + 2 with steps to the south."""
    O = Out(t, S, ())
    O.reserve(x - 2, z + 3, x + 2, z + 5)       # the steps and the approach
    for dx in (-5, -3, 3, 5):
        bench_at(O, x + dx, z + 7, 'north')
    for dx in (-6, 6):
        bench_at(O, x + dx, z + 4, 'west' if dx > 0 else 'east')
    for dx in (-4, 4):
        if O.free(x + dx, z + 3, 1):
            O.put(x + dx, z + 3, st('barrel', facing='up'))
    if has('bounty_board') and O.free(x - 7, z + 2, 2):
        O.put(x - 7, z + 2, n('bounty_board'))
    for dx in (-4, 4):
        lamp_at(O, lamp, x + dx, z + 5, 3)
    return O


def gate_yard_props(t, S, stalls, lamp, c=24):
    """The barbican yard: a well in the middle of the square with benches facing it, a crate and barrel stack behind each stall, a signpost at the road."""
    O = Out(t, S, ())
    for (sx, sz) in stalls:
        O.reserve(sx - 4, sz - 2, sx + 4, sz + 3)       # the stall and the customers' row in front
    O.reserve_built(2, 2, 46, 44, 4)
    O.reserve(c - 2, 2, c + 2, 44)                      # the carriageway of the gate road
    cz = (stalls[0][1] + stalls[2][1]) // 2 if len(stalls) > 2 else 19
    return O


def monument(O, x, z, kind='obelisk'):
    """A square centre piece, 3 x 3: a stepped plinth with a column and capital. Returns True when built."""
    S = O.S
    cells = [(x + i, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    if not all(O.free(a, b, 5) for a, b in cells):
        return False
    t, y = O.t, O.y
    for a, b in cells:
        t.put(a, y, b, slab(S.stone_s))
        O.taken.add((a, b))
    t.put(x, y, z, S.stone)
    for k in range(1, 4):
        t.put(x, y + k, z, S.f('pillar') if has(S.deco + '_pillar') else S.trim)
    t.put(x, y + 4, z, S.f('capital') if has(S.deco + '_capital') else S.quoin)
    return True


# ================================================================ squares and markets
def stall_stock(O, sx, sz, w=7):
    """Stock stacked behind a stall (its back is the north side): barrels and crates against the back poles, never in the customers' row."""
    hw = w // 2
    wares = []
    for dx in (-hw + 1, hw - 1, 0):
        x, z = sx + dx, sz - 3
        if O.free(x, z, 1):
            if dx == 0 and has('street_crate_stack'):
                O.put(x, z, piece('street_crate_stack', 'south'))
            elif has('street_barrel_stack') and dx:
                O.put(x, z, piece('street_barrel_stack', 'south'))
            else:
                O.put(x, z, st('barrel', facing='up'))
            wares.append((x, z))
    return wares


def square_dress(t, S, lamp, cx, cz, stalls=(), centre='well', ring=4, benches=4, board=None, keep=(), rect=None, carts=True):
    """Dress a market or town square round its middle: the centre piece (a well by default, or whatever is already built there), benches on a ring
    facing it, stock behind every stall, a notice board at the edge and lamp posts on the kerb of the rect (x1, z1, x2, z2).
    Everything is checked against what is already built; nothing stands in a stall, a door or the way across."""
    O = Out(t, S, keep)
    for (sx, sz) in stalls:
        O.reserve(sx - 4, sz - 2, sx + 4, sz + 3)
    done = {}
    if centre == 'well':
        done['well'] = well(O, cx, cz)
    elif centre == 'monument':
        done['monument'] = monument(O, cx, cz)
    if benches:
        done['benches'] = bench_ring(O, cx, cz, ring, benches, start=math.pi / 4)
    for (sx, sz) in stalls:
        stall_stock(O, sx, sz)
    if carts and has('street_signpost'):
        spots_ = sorted(((abs(x + 4 - cx) + abs(z - cz), x, z) for x in range(3, 38, 3) for z in range(3, 44, 3) if 16 <= abs(x + 4 - cx) + abs(z - cz) <= 30))
        for _, x, z in spots_:                                   # a stable with its cart at the back of the square, open toward it
            if stable_cart(O, x, z, 'south' if z < cz else 'north'):
                done['stable'] = (x, z)
                break
    if rect and lamp:
        x1, z1, x2, z2 = rect
        step = 8
        for x in range(x1 + 2, x2, step):
            for z in (z1, z2):
                lamp_at(O, lamp, x, z)
    return done


# ================================================================ guard cells, cellars, throne hall
def guard_interior(t, S, x1, z1, x2, z2, y, keep=()):
    """A guard cell below a bastion: bunks against the walls, a table with stools on the side away from the spawner, weapon racks, barrels, a lantern.
    The spawner in the middle and the loot chest in the corner are already built; the Room reads them as blocked cells."""
    R = Room(t, S, x1 + 1, z1 + 1, x2 - 1, z2 - 1, y, 'guardroom', 2)
    K = R.kit
    R.reserve([(x1 + 2, z1 + 1), (x1 + 1, z1 + 2)])        # the loot chest in the corner keeps its lid and its access
    FC.bunks(R, limit=2)
    FC.wall_deco(R, 'racks', lambda f: [(0, prop('weapon_rack', f))], 2, 1, 3)
    R.wall_piece('barrel', lambda f: K.barrel(), 2, 1, 'any', window=True)
    mx, mz = (R.x1 + R.x2) / 2, (R.z1 + R.z2) / 2
    R.table_set('table', 1, 2, near=(mx + 2, mz + 2), ends=False, top=candle('white', 2, True))
    R.sconces(2)
    return R


def cellar_bays(t, S, x1, z1, x2, z2, yb, stair_keep, rnd):
    """The bays of an undercroft between its pillars (pillars every 4 from x1 + 3): along the two long walls the bays hold, in turn, stacked
    barrels and casks, a coffin with a candle, and an ossuary shelf with a skull pile (casks first in the living factions' cellars, coffins first in
    the tombs of Pale, Penitent and Thorn). The aisle down the middle and the foot of the stair stay clear: stair_keep is the set of (x, z) cells to leave."""
    O = Out(t, S, stair_keep, y=yb)
    fam = kit_of(S).family
    kinds = ['coffin', 'casks', 'shelf'] if fam in ('pale', 'penitent', 'thorn', 'ashen', 'cinder') else ['casks', 'shelf', 'coffin']
    k = rnd.randrange(3)
    for xa in range(x1 + 2, x2 - 3, 4):
        kind = kinds[k % 3]
        k += 1
        for z, f in ((z1 + 1, 'south'), (z2 - 1, 'north')):
            cells = [(xa, z), (xa + 1, z)]
            if not all(O.free(x, zz, 2, door=False) for x, zz in cells):
                continue
            if kind == 'casks':
                for x, zz in cells:
                    O.put(x, zz, [(0, st('barrel', facing='up'))] + ([(1, st('barrel', facing='up'))] if rnd.random() < .4 else []))
            elif kind == 'coffin':
                O.put(xa, z, n('coffin'))
                O.put(xa + 1, z, candle('black', 2, True))
            else:
                nm = 'pale_ossuary_shelf'
                if has(nm):
                    O.put(xa, z, [(0, piece(nm, f))] + ([(1, piece(nm, f, True, True))] if FU.tall(nm) else []))
                else:
                    O.put(xa, z, n('skeleton_remains'))
                O.put(xa + 1, z, n('skull_pile'))
    return O


def throne_hall(v, S, y0, a, b, cx, d):
    """The audience hall of a palace, between the side walls x = a and x = b: braziers on the dais, a pair of pillars flanking the carpet at the foot of the
    steps, benches for the court along both side walls between the candelabras (never in front of an opening to the wings)."""
    O = Out(v, S, y=y0)
    br = getattr(S, 'brazier', None)
    if br:
        for x in (a + 2, b - 2):
            v.put(x, y0 + 2, 2, br + '|lit=true')
    for x in (cx - 3, cx + 3):
        if not (x - 1 > a and x + 1 < b):
            continue
        if all(O.free(x, 5, 1, door=False) for _ in (0,)):
            for k in range(0, 6):
                v.put(x, y0 + k, 5, S.f('pillar') if has(S.deco + '_pillar') else S.trim)
            v.put(x, y0 + 6, 5, S.f('capital') if has(S.deco + '_capital') else S.quoin)
            O.taken.add((x, 5))
    if S.id == 'thorns' and has('thorn_rose_planter'):       # the Court of Thorns keeps its roses in the throne room too
        for z in (9, 13, 17):
            for x in (cx - 3, cx + 3):
                O.prop_at(x, z, 'thorn_rose_planter', 'south', door=False)
    for z in range(7, d - 4, 4):
        for x, f in ((a + 1, 'east'), (b - 1, 'west')):
            bench_at(O, x, z, f)
    return O


def forecourt(t, S, lamp, cx, cz, centre=None, ring=5, benches=4, bench_start=math.pi / 4):
    """The open ground in front of a palace or hall: a 5 x 5 stepped plinth (slab rim, full 3 x 3 top) carrying the faction's centre piece (a
    statue, fountain, crucible or the stone the people gather at), benches on a ring facing it. Everything is checked against what is built.
    Returns True when the plinth stood."""
    O = Out(t, S, ())
    cells = [(cx + i, cz + j) for i in range(-2, 3) for j in range(-2, 3)]
    ok = all(O.free(a, b, 3, door=False) for a, b in cells)
    if ok:
        for a, b in cells:
            rim = abs(a - cx) == 2 or abs(b - cz) == 2
            t.put(a, O.y, b, slab(S.stone_s) if rim else S.stone)
            O.taken.add((a, b))
        if centre and has(centre):
            t.put(cx, O.y + 1, cz, piece(centre, 'south'))
            if FU.tall(centre):
                t.put(cx, O.y + 2, cz, piece(centre, 'south', True, True))
        else:
            for k in range(1, 4):
                t.put(cx, O.y + k, cz, S.f('pillar') if has(S.deco + '_pillar') else S.trim)
            t.put(cx, O.y + 4, cz, S.quoin)
    if benches:
        bench_ring(O, cx, cz, ring, benches, start=bench_start)
    return ok


# ================================================================ signature plazas and street pieces (round four)
def sun_monument(t, S, lamp, cx, cz, drill=True):
    """Dawn: a sun obelisk on a stepped plinth (nine high, tapering, a golden disc with a glowing heart on top, four braziers at the corners) and,
    on both sides, a drill ground: a row of training dummies facing a weapon rack and an ammunition stack, a bench at each end."""
    O = Out(t, S, ())
    cells = [(cx + i, cz + j) for i in range(-3, 4) for j in range(-3, 4)]
    if not all(O.free(a, b, 11, door=False, road=True) for a, b in cells):
        return False
    y = O.y
    for a, b in cells:                                           # two broad steps
        rim = max(abs(a - cx), abs(b - cz)) == 3
        t.put(a, y, b, slab(S.stone_s) if rim else S.stone)
        O.taken.add((a, b))
    for a in range(cx - 2, cx + 3):
        for b in range(cz - 2, cz + 3):
            if max(abs(a - cx), abs(b - cz)) == 2:
                t.put(a, y + 1, b, slab(S.stone_s))
            else:
                t.put(a, y + 1, b, S.stone)
    for k in range(2, 5):                                        # the shaft: 3 x 3 for three blocks, then 1 x 1
        t.fill(cx - 1, y + k, cz - 1, cx + 1, y + k, cz + 1, S.quoin)
    t.fill(cx, y + 5, cz, cx, y + 9, cz, S.trim)
    t.put(cx, y + 10, cz, 'glowstone')
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):            # the disc: four gold blocks round the heart
        t.put(cx + dx, y + 10, cz + dz, 'gold_block')
    for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        if getattr(S, 'brazier', None):
            t.put(cx + dx, y + 2, cz + dz, st(S.brazier, lit='true'))
    if drill and has('dawn_training_dummy'):
        for side in (-1, 1):
            zr = cz + 4 if cz + 4 <= 44 else cz - 6                 # on the side of the monument with room, in front of the chapel or the keep
            for k in range(3):
                x = cx + side * (6 + k * 2)
                if O.free(x, zr, 2, door=False, road=True):
                    O.put(x, zr, [(0, piece('dawn_training_dummy', 'south' if zr > cz else 'north'))] + ([(1, piece('dawn_training_dummy', 'south', True, True))] if FU.tall('dawn_training_dummy') else []))
            x = cx + side * 6
            zb = zr + (2 if zr > cz else -2)
            if (x, zb) not in O.taken and O.free(x, zb, 1, door=False, road=True) and has('dawn_ammunition_crates'):
                O.put(x, zb, [(0, piece('dawn_ammunition_crates', 'south'))])
            bench_at(O, cx + side * 11, zr, 'west' if side > 0 else 'east')
    return True


def rose_court(t, S, lamp, cx, cz):
    """Thorn: a rose garden fountain. A round pool with the thorn fountain piece in the middle (or a pillar spout), a ring of rose planters,
    four rose arches (trellis pairs) over the four paths, benches between the arms facing the pool."""
    O = Out(t, S, ())
    cells = [(cx + i, cz + j) for i in range(-5, 6) for j in range(-5, 6) if i * i + j * j <= 30]
    if not all(O.free(a, b, 1, door=False) for a, b in cells):
        return False
    y = O.y
    for a, b in cells:
        d2 = (a - cx) ** 2 + (b - cz) ** 2
        O.taken.add((a, b))
        if d2 <= 5:
            t.put(a, O.G, b, S.stone)
            t.put(a, y - 0, b, 'water')
            t.put(a, O.G, b, 'water') if d2 <= 2 else None
        elif d2 <= 8:
            t.put(a, y, b, slab(S.stone_s))
        elif d2 <= 14 and has('thorn_rose_planter') and (a + b) % 2 == 0:
            t.put(a, y, b, piece('thorn_rose_planter', 'south'))
    if has('thorn_fountain'):
        t.put(cx, y, cz, piece('thorn_fountain', 'south'))
        if FU.tall('thorn_fountain'):
            t.put(cx, y + 1, cz, piece('thorn_fountain', 'south', True, True))
    else:
        t.fill(cx, y, cz, cx, y + 3, cz, S.trim)
        t.put(cx, y + 4, cz, S.light)
    for dx, dz in ((6, 0), (-6, 0), (0, 6), (0, -6)):
        rose_arch(O, cx + dx, cz + dz, 'x' if dz == 0 else 'z')
    for dx, dz in ((4, 4), (-4, 4), (4, -4), (-4, -4)):
        bench_at(O, cx + dx, cz + dz, face_to(cx + dx, cz + dz, cx, cz))
    return True


def rose_arch(O, x, z, axis='x'):
    """A rose arch over a path: two trellis posts three high with a trellis beam across, roses climbing. axis = direction of travel."""
    S, t, y = O.S, O.t, O.y
    a, b = ((x, z - 1), (x, z + 1)) if axis == 'x' else ((x - 1, z), (x + 1, z))
    if not (O.free(*a, 4, door=False, road=True) and O.free(*b, 4, door=False, road=True)):
        return False
    post = 'thorn_rose_trellis' if has('thorn_rose_trellis') else None
    for c in (a, b):
        for k in range(3):
            t.put(c[0], y + k, c[1], S.fence if not post else piece(post, 'south') if k == 0 else S.fence)
        O.taken.add(c)
    for k in range(-1, 2):
        X, Z = (x, z + k) if axis == 'x' else (x + k, z)
        t.put(X, y + 3, Z, S.fence if k else S.wood + '_slab' if False else S.fence)
        t.put(X, y + 4, Z, 'flowering_azalea_leaves|persistent=true')           # roses climbing over the beam
    return True


def frozen_court(t, S, lamp, cx, cz):
    """Frostfang: a frozen well and a totem. A round stone well rim with a sheet of blue ice for a lid and a pelt-draped frame, a totem pole,
    a fire pit with log benches round it, packed ice and snow in the ground, a drying rack to one side."""
    O = Out(t, S, ())
    cells = [(cx + i, cz + j) for i in range(-4, 5) for j in range(-4, 5) if i * i + j * j <= 18]
    if not all(O.free(a, b, 1, door=False) for a, b in cells):
        return False
    y = O.y
    for a, b in cells:
        O.taken.add((a, b))
        d2 = (a - cx) ** 2 + (b - cz) ** 2
        t.put(a, O.G, b, 'packed_ice' if d2 <= 9 and (a + b) % 3 else S.stone)
    if has('frost_well'):
        t.put(cx, y, cz, piece('frost_well', 'south'))
        if FU.tall('frost_well'):
            t.put(cx, y + 1, cz, piece('frost_well', 'south', True, True))
    else:
        well(O, cx, cz)
    tx, tz = cx + 6, cz
    if O.free(tx, tz, 3, door=False) and has('frost_totem_pole'):
        O.put(tx, tz, [(0, piece('frost_totem_pole', 'west'))] + ([(1, piece('frost_totem_pole', 'west', True, True))] if FU.tall('frost_totem_pole') else []))
    fx, fz = cx - 6, cz
    if O.free(fx, fz, 2, door=False):
        t.put(fx, O.G, fz, S.stone)
        t.put(fx, y, fz, st('campfire', lit=True, signal_fire=False))
        O.taken.add((fx, fz))
        for dx, dz in ((0, 2), (0, -2), (-2, 0)):
            bench_at(O, fx + dx, fz + dz, face_to(fx + dx, fz + dz, fx, fz))
    for dx, dz in ((0, 5), (0, -5)):
        O.prop_at(cx + dx, cz + dz, 'frost_drying_rack', 'south' if dz < 0 else 'north', door=False)
    return True


def stable_cart(O, x, z, f='south'):
    """A cart next to a stable on a 9 x 4 footing at (x, z) = west end. The stable is a three-sided lean-to of planks and fence three blocks
    high, open toward f, a slab roof, a hay block, a trough (a water cauldron) and a bell; the cart has a plank bed, a rail, a pole, two wheels
    (fence posts with a trapdoor hub) and a load of hay. Returns True when built."""
    S, t, y = O.S, O.t, O.y
    cells = [(x + i, z + j) for i in range(9) for j in range(4)]
    if not all(O.free(a, b, 4) for a, b in cells):
        return False
    back = z if f == 'south' else z + 3
    side = 1 if f == 'south' else -1
    for i in range(0, 5):                                       # the stable: x .. x+4
        t.put(x + i, y, back, S.planks)
        t.put(x + i, y + 1, back, S.planks)
        t.put(x + i, y + 2, back, S.planks)
    for k in (0, 1, 2):
        for xx in (x, x + 4):
            t.put(xx, y + k, back + side, S.fence if k < 2 else S.planks)
            t.put(xx, y + k, back + 2 * side, S.fence if k < 2 else S.planks)
    for i in range(0, 5):
        for j in range(3):
            t.put(x + i, y + 3, back + j * side, slab(S.wood) if hasattr(S, 'wood') else slab(S.stone_s))
    t.put(x + 1, y, back + side, 'hay_block|axis=y')
    t.put(x + 3, y, back + side, 'water_cauldron|level=3')
    t.put(x + 2, y + 1, back + side, 'lantern|hanging=false') if False else None
    for dx in range(0, 5):
        for j in range(3):
            O.taken.add((x + dx, back + j * side))
    cx0 = x + 6                                                # the cart: x+6 .. x+8 (bed 3 x 2), wheels at the long sides
    cz0 = z + (1 if f == 'south' else 1)
    for i in range(3):
        for j in range(2):
            t.put(cx0 + i, y + 1, cz0 + j, slab(S.wood) if hasattr(S, 'wood') else slab(S.stone_s))
            t.put(cx0 + i, y, cz0 + j, S.fence if i != 1 else 'air')          # the legs carry the bed, the wheels stand beside them
    for i in (0, 2):
        for j in (-1, 2):
            t.put(cx0 + i, y, cz0 + j, S.fence)
            t.put(cx0 + i, y + 1, cz0 + j, S.fence) if False else None
    t.put(cx0 + 1, y + 2, cz0, 'hay_block|axis=x')
    t.put(cx0 + 2, y + 2, cz0, 'hay_block|axis=x')
    t.put(cx0 - 1, y + 1, cz0, S.fence)                          # the shaft rests on the ground
    t.put(cx0 - 1, y, cz0, S.fence)
    for a, b in cells:
        O.taken.add((a, b))
    return True
