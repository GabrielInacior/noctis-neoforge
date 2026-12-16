"""A real staircase between two floors of a finished template (a post pass for houses and halls whose floors were built without a way up).

`add_flight(t, ...)` cuts a straight flight of S steps (S = the height between the two floor blocks) from a ground-floor run to a hole in the floor above:

    step k (0..S-1)   stair block at (x0 + dx*k, y_floor + 1 + k), facing back toward the start; the top step sits at slab level
    hole              the floor above is opened over the head room of the last two steps (k = S-3 and S-2) and railed on the open sides
    width             1..3 cells side by side; with a carpet runner on the middle row of a wide flight

`find_flights(t, ...)` lists the runs where a flight fits (floor under all run cells below, room above and at the top, no wall in the way; furniture and
carpets count as clearable), nearest to a preferred point first. `apply(t, name)` runs the table FLIGHTS below. Idempotent: a floor that already has a hole
over the run is left alone. Rooms keep their own furniture; whatever stood on the cells of the flight is removed.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import rooms as R  # noqa: E402

SOFT = re.compile(r'(carpet|rug|candle|lantern|banner|chair|stool|table|desk|(^|_)bench|pew|shelf|bookcase|rack|stand|crate|barrel|pot|plant|statue|brazier|chandelier|'
                  r'chain|vine|bone|skeleton|blood|spilled|pool|drip|candelabra|plinth|reliquary|font|kneeler|lectern|sofa|couch|piano|clock|mirror|wardrobe|bed|cot|bunk|'
                  r'cobweb|web|sconce|torch|rod|hanging|sign)')
DIRS = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
OPP = {'east': 'west', 'west': 'east', 'south': 'north', 'north': 'south'}


def clearable(k):
    return k is None or R.isair(k) or bool(SOFT.search(R.base(k)))


def solid(k):
    return k is not None and not R.isair(k) and not SOFT.search(R.base(k)) and not re.search(r'(_door|glass|pane|bars|fence|trapdoor)', R.base(k))


def run_cells(x, z, d, S, w):
    dx, dz = DIRS[d]
    ox, oz = -dz, dx
    return [[(x + dx * j + ox * o, z + dz * j + oz * o) for o in range(w)] for j in range(S + 2)]      # rows j = 0..S+1 (S+1 is the landing)


def fits(t, x, z, d, S, w, y0, bbox=None):
    """y0 = the floor block of the lower storey; the upper floor block is y0 + S. Rows j = 0..S+1: the flight (0..S-1), then two cells of upper floor to step off on."""
    rows = run_cells(x, z, d, S, w)
    up = y0 + S
    for j, row in enumerate(rows):
        for cx, cz in row:
            if bbox and not (bbox[0] <= cx <= bbox[2] and bbox[1] <= cz <= bbox[3]):
                return False
            if j < S:
                if not solid(t.b.get((cx, y0, cz))):
                    return False                                    # floor under the flight
                lo = range(y0 + 1, up)                              # the lower storey's head room under the upper floor
                for y in lo:
                    if not clearable(t.b.get((cx, y, cz))):
                        return False
            if j >= S - 3:
                if not (solid(t.b.get((cx, up, cz))) or clearable(t.b.get((cx, up, cz)))):
                    return False                                    # the upper floor slab over the head room (removed) or the top step's cell
                if R.base(t.b.get((cx, up, cz))) in ('stone', 'bedrock'):
                    return False
                for y in (up + 1, up + 2):
                    if not clearable(t.b.get((cx, y, cz))):
                        return False
            if j >= S and not solid(t.b.get((cx, up, cz))):
                return False                                        # something to step off on
    return True


def find_flights(t, S, w, y0, prefer, bbox=None, dirs=('east', 'west', 'south', 'north'), limit=6):
    xs = [p[0] for p in t.b]
    zs = [p[2] for p in t.b]
    out = []
    for x in range(min(xs), max(xs) + 1):
        for z in range(min(zs), max(zs) + 1):
            for d in dirs:
                if fits(t, x, z, d, S, w, y0, bbox):
                    mid = run_cells(x, z, d, S, w)[S // 2][w // 2]
                    out.append((abs(mid[0] - prefer[0]) + abs(mid[1] - prefer[1]), x, z, d))
    out.sort()
    return out[:limit]


def add_flight(t, x, z, d, S, w, y0, stair, rail, runner=None):
    rows = run_cells(x, z, d, S, w)
    face = d                                        # a stair faces the way it climbs (the tall back is on the far side)
    for j, row in enumerate(rows):
        for cx, cz in row:
            for y in range(y0 + 1, y0 + S + 3):
                if clearable(t.b.get((cx, y, cz))):
                    t.b[(cx, y, cz)] = 'air'
    for j in range(S):
        for cx, cz in rows[j]:
            t.b[(cx, y0 + 1 + j, cz)] = f'{stair}_stairs|facing={face},half=bottom,shape=straight'
            if j < S - 1:
                for yy in range(y0 + 1, y0 + 1 + j):
                    pass
    for j in (S - 3, S - 2):                         # the hole in the upper floor over the head room
        for cx, cz in rows[j]:
            t.b[(cx, y0 + S, cz)] = 'air'
    for j in (S - 1,):
        for cx, cz in rows[j]:
            t.b[(cx, y0 + S, cz)] = f'{stair}_stairs|facing={face},half=bottom,shape=straight'
    # rails on the upper floor round the hole: the sides of the flight over the hole rows, and the end across the hole's start
    for j in (S - 3, S - 2):
        for o, (cx, cz) in enumerate(rows[j]):
            dx, dz = DIRS[d]
            ox, oz = -dz, dx
            for side in (-1, 1):
                if o in (0, w - 1):
                    px, pz = cx + ox * side, cz + oz * side
                    if (side == -1 and o == 0) or (side == 1 and o == w - 1):
                        if solid(t.b.get((px, y0 + S, pz))) or clearable(t.b.get((px, y0 + S, pz))):
                            if clearable(t.b.get((px, y0 + S + 1, pz))) and not solid(t.b.get((px, y0 + S + 1, pz))) or R.isair(t.b.get((px, y0 + S + 1, pz))):
                                t.b[(px, y0 + S + 1, pz)] = rail
    for cx, cz in rows[S - 3]:                       # the rail across the start of the hole (where the flight is still below the floor)
        dx, dz = DIRS[d]
        px, pz = cx - dx, cz - dz
        if solid(t.b.get((px, y0 + S, pz))):
            t.b[(px, y0 + S + 1, pz)] = rail
    if runner:
        mid = w // 2
        for j in range(S + 2):
            cx, cz = rows[j][mid]
            if j >= S:
                continue
    return rows


# ---------------------------------------------------------------- doors between rooms
from collections import deque  # noqa: E402

_PASS = re.compile(r'(carpet|candle|lantern|banner|rug|torch|button|lever|sign|pressure|rod|_door|fence_gate|trapdoor|grass|fern|flower|bush|vine|plant|kelp|sage|crust|bone|blood|spilled|pool|drip)')
_NOPASS = re.compile(r'(fence|wall$|bars|pane|chain)')


class Walk:
    """Walkability of a template held in t.b (unlisted cells are open air above the first layer)."""

    def __init__(self, t, size):
        self.t, self.size = t, size

    def k(self, x, y, z):
        return self.t.b.get((x, y, z))

    def passable(self, x, y, z):
        c = self.k(x, y, z)
        if c is None or R.isair(c):
            return True
        b = R.base(c)
        if _NOPASS.search(b) and 'gate' not in b:
            return False
        return bool(_PASS.search(b))

    def floor(self, x, y, z):
        c = self.k(x, y - 1, z)
        if c is None and y - 1 == 0:
            return True                                             # the terrain under the template's first layer
        if c is None or R.isair(c):
            return False
        return not re.search(r'(carpet|candle|lantern|banner|torch|button|lever|sign|rod|chain|bars|pane)', R.base(c))

    def ladder(self, x, y, z):
        c = self.k(x, y, z)
        return bool(c) and R.base(c) == 'ladder'

    def stand(self, x, y, z):
        sx, sy, sz = self.size
        if 0 <= x < sx and 0 <= z < sz and 1 <= y < sy - 2 and self.ladder(x, y, z):
            return True                                              # a ladder cell is a place to be (climbing)
        return 0 <= x < sx and 0 <= z < sz and 1 <= y < sy - 2 and self.passable(x, y, z) and self.passable(x, y + 1, z) and self.floor(x, y, z)

    def stairlike(self, x, y, z):
        c = self.k(x, y, z)
        return bool(c) and bool(re.search(r'(stairs|slab)', R.base(c)))

    def reach(self, start):
        seen = {start}
        q = deque([start])
        while q:
            x, y, z = q.popleft()
            c1 = self.k(x, y - 1, z)
            if c1 and 'trapdoor' in R.base(c1) and self.ladder(x, y - 2, z) and (x, y - 2, z) not in seen:      # a hatch in the floor over a ladder
                seen.add((x, y - 2, z))
                q.append((x, y - 2, z))
            if self.ladder(x, y, z):                                  # climb: up or down a ladder column, off at the top onto the floor beside it
                for dy in (1, -1):
                    n = (x, y + dy, z)
                    if n not in seen and (self.ladder(*n) or self.stand(*n)):
                        seen.add(n)
                        q.append(n)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dy in (0, 1, -1):
                    n = (x + dx, y + dy, z + dz)
                    if n in seen or not self.stand(*n):
                        continue
                    if self.ladder(*n) and dy != 0 and not self.ladder(x, y, z):
                        continue
                    if dy == 1 and not (self.stairlike(x + dx, y, z + dz) or self.passable(x, y + 2, z)):
                        continue                                    # a full block up needs a jump: head room over the cell you leave
                    seen.add(n)
                    q.append(n)
        return seen

    def roofed(self, x, y, z):
        return any(solid(self.k(x, yy, z)) for yy in range(y + 3, y + 34))


def connect_rooms(t, size, start, door_mat, min_cells=6, max_cuts=40, bbox=None, entrance=None, outside_boxes=()):
    """Cut a door through a one-block wall wherever a walled-off room (a group of at least `min_cells` floor cells) lies behind a wall from a reached cell, both
    sides indoors. Rooms already reached are left alone. Returns the list of (x, y, z, facing)."""
    from structures import door
    W = Walk(t, size)
    cuts = []
    for _ in range(max_cuts):
        seen = W.reach(start)
        # unreached floor cells indoors, grouped by level and 4-neighbour contact
        cand = {}
        for x in range(size[0]):
            for z in range(size[2]):
                for y in range(1, size[1] - 2):
                    if (x, y, z) in seen or not W.stand(x, y, z) or not W.roofed(x, y, z):
                        continue
                    if bbox and not (bbox[0] <= x <= bbox[2] and bbox[1] <= z <= bbox[3]):
                        continue
                    cand[(x, y, z)] = None
        comp, groups = {}, []
        for c in cand:
            if comp.get(c) is not None:
                continue
            gid = len(groups)
            grp = [c]
            comp[c] = gid
            q = deque([c])
            while q:
                x, y, z = q.popleft()
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    n = (x + dx, y, z + dz)
                    if n in cand and comp.get(n) is None:
                        comp[n] = gid
                        grp.append(n)
                        q.append(n)
            groups.append(grp)
        best = None
        indoors = any(W.roofed(*c) for c in seen)
        for grp in groups:
            if len(grp) < min_cells:
                continue
            gx = sum(p[0] for p in grp) / len(grp)
            gz = sum(p[2] for p in grp) / len(grp)
            for (x, y, z) in grp:
                for d, (dx, dz) in DIRS.items():
                    for thick in (1, 2):
                        w1 = (x + dx, y, z + dz)
                        a = (x + (thick + 1) * dx, y, z + (thick + 1) * dz)
                        outside_ok = (entrance is not None and not indoors) or any(bx[0] <= gx <= bx[2] and bx[1] <= gz <= bx[3] for bx in outside_boxes)
                        trim = None
                        if a not in seen and outside_ok and W.passable(*a) and W.floor(*a) and R.base(t.b.get((a[0], y + 1, a[2])) or '').endswith('_slab') and \
                                any((a[0] + ex, y, a[2] + ez) in seen for ex, ez in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                            trim = (a[0], y + 1, a[2])                  # a trim slab over the lawn beside the wall: the cut removes it
                        if (a not in seen and trim is None) or not (W.roofed(*a) or outside_ok):
                            continue
                        wall = [(x + dx * i, y, z + dz * i) for i in range(1, thick + 1)]
                        kw = R.base(t.b.get(w1) or '')
                        rail = thick == 1 and bool(re.search(r'(fence$|_wall$)', kw)) and R.isair(t.b.get((w1[0], y + 1, w1[2])))
                        if not rail and not all(solid(t.b.get(c)) and solid(t.b.get((c[0], y + 1, c[2]))) for c in wall):
                            continue
                        sx_, sz_ = -dz, dx
                        side_ok = rail or all(solid(t.b.get((c[0] + sx_ * o, y, c[2] + sz_ * o))) for c in wall for o in (-1, 1))
                        if not side_ok:
                            continue
                        score = (len(grp), -thick, -(abs(x - gx) + abs(z - gz)))
                        if outside_ok and entrance is not None and not indoors:
                            score = (-(abs(w1[0] - entrance[0]) + abs(w1[2] - entrance[1])), len(grp), -thick)
                        if best is None or score > best[0]:
                            best = (score, w1, d, (x, y, z), a, rail, wall, trim)
                        break
        if not best:
            break
        _, w1, d, b, a, rail, wall, trim = best
        if trim:
            t.b[trim] = 'air'
        x, y, z = w1
        if rail:
            t.b[(x, y, z)] = 'air'                                  # a gap in the balustrade
            cuts.append((x, y, z, 'gap'))
            continue
        for extra in wall[1:]:
            t.b[extra] = 'air'
            t.b[(extra[0], extra[1] + 1, extra[2])] = 'air'
        t.b[(x, y, z)] = door(door_mat, d, 'lower')
        t.b[(x, y + 1, z)] = door(door_mat, d, 'upper')
        cuts.append((x, y, z, d))
    return cuts


FLIGHTS = {
    # name: [dict(S, w, y0 (lower floor block), prefer point, stair block, rail, bbox)]
    'vesper_manor': [dict(S=6, w=3, y0=14, prefer=(24, 24), stair='polished_blackstone_brick', rail='dark_oak_fence', bbox=(5, 9, 40, 30)),
                     dict(S=6, w=2, y0=20, prefer=(24, 20), stair='polished_blackstone_brick', rail='dark_oak_fence', bbox=(6, 9, 40, 30))],
}
# ---------------------------------------------------------------- tower interiors (tower_build.shell on an existing hollow tower)
TOWERS = {
    # name: tower specs: rect = interior (x1, z1, x2, z2), levels = floor blocks (the last is the roof deck), kinds = recipe per storey, door = (x of the outer wall, row, outward direction)
    'blood_cathedral': dict(floor='dark_oak_planks', stair='dark_oak', rail='dark_oak_fence', towers=[
        dict(rect=(11, 5, 17, 11), levels=[0, 7, 14, 21, 28], kinds=['watch_room', 'scriptorium', 'sacristy', 'bell_loft'], door=(10, 8, 'west'), flip=False),
        dict(rect=(35, 5, 41, 11), levels=[0, 7, 14, 21, 28], kinds=['sacristy', 'laboratory', 'bedchamber', 'bell_loft'], door=(42, 8, 'east'), flip=True),
        dict(rect=(11, 42, 17, 48), levels=[0, 7, 14, 21], kinds=['shrine', 'ossuary_room', 'scriptorium'], door=(10, 45, 'west'), flip=False),
        dict(rect=(35, 42, 41, 48), levels=[0, 7, 14, 21], kinds=['shrine', 'laboratory', 'watch_room'], door=(42, 45, 'east'), flip=True)]),
}


def rebuild_towers(t, name):
    """Clear every listed tower's inside and build it again with tower_build.shell (slabs, one flight per storey, fenced holes) and a door at the foot."""
    spec = TOWERS.get(name)
    if not spec:
        return 0
    import tower_build as TB
    from structures import door
    n = 0
    for tw in spec['towers']:
        x1, z1, x2, z2 = tw['rect']
        lv = tw['levels']
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for y in range(1, lv[-1] + 1):
                    t.b[(x, y, z)] = 'air'
        TB.shell(t, x1, z1, x2, z2, lv, spec['floor'], spec['stair'], spec['rail'], flip=tw['flip'], door_row=tw['door'][1])
        dx, row, out = tw['door']
        ox = -1 if out == 'west' else 1
        for y in (1, 2):
            t.b[(dx, y, row)] = 'air'
        t.b[(dx, 3, row)] = 'air' if t.b.get((dx, 3, row)) is None else t.b[(dx, 3, row)]
        t.b[(dx, 1, row)] = door('dark_oak', 'east' if out == 'east' else 'west', 'lower')
        t.b[(dx, 2, row)] = door('dark_oak', 'east' if out == 'east' else 'west', 'upper')
        if R.base(t.b.get((dx + ox, 2, row)) or '').endswith('_slab'):
            t.b[(dx + ox, 2, row)] = 'air'                          # a trim slab over the lawn outside the door
        n += 1
    return n


class _Null:
    def put(self, *a):
        pass


def register():
    def bell_loft(z):
        """The ringers' loft: the bell hangs from the roof deck over the middle of the room, ringers' benches and candle racks on the sides, a lectern for the bell book."""
        R.belfry(z)
        cx, cz = z.center()
        z.t.put(cx, z.y + 6, cz, 'bell|attachment=ceiling,facing=north')
        z.t.put(cx, z.y + 5, cz, 'iron_chain') if False else None
        return z
    R.RECIPES['bell_loft'] = bell_loft


def tower_zones(name):
    register()
    import tower_build as TB
    spec = TOWERS.get(name)
    out = []
    for tw in spec['towers'] if spec else []:
        x1, z1, x2, z2 = tw['rect']
        lay = TB.shell(_Null(), x1, z1, x2, z2, tw['levels'], 'x', 'x', flip=tw['flip'], door_row=tw['door'][1])
        out += lay.rooms(tw['kinds'], {0: [(x, tw['door'][1]) for x in range(x1, x2 + 1)]})
    return out


# doors cut between walled-off rooms: start cell (a floor cell just inside the front door), door block, bbox of the cut region (x1, z1, x2, z2)
CONNECT = {
    'blood_cathedral': dict(start=(18, 1, 2), door='dark_oak', bbox=(10, 4, 42, 49), entrance=(18, 7), min_cells=6, max_cuts=30, outside_boxes=[(11, 5, 17, 11), (35, 5, 41, 11), (11, 42, 17, 48), (35, 42, 41, 48)]),
    'vesper_manor': dict(start=(24, 15, 47), door='dark_oak', bbox=(5, 4, 45, 32), min_cells=4, max_cuts=60),
    'fang_hold': dict(start=(30, 1, 26), door='spruce', bbox=(0, 0, 64, 64), min_cells=8, max_cuts=14,
                  outside_boxes=[(55, 27, 63, 35), (1, 27, 9, 35)]),
    'hunter_village': dict(start=(54, 1, 30), door='spruce', bbox=(0, 0, 64, 64), min_cells=8, max_cuts=8),
    'vesper_city': dict(start=(40, 1, 40), door='dark_oak', bbox=(0, 0, 64, 64), min_cells=8, max_cuts=10,
                    outside_boxes=[(35, 46, 45, 56)]),
    'thorn_court': dict(start=(30, 2, 36), door='dark_oak', bbox=(0, 0, 87, 87), min_cells=10, max_cuts=24,
                        outside_boxes=[(0, 0, 8, 8), (79, 0, 87, 8), (0, 79, 8, 87), (79, 79, 87, 87)]),
}


def flip_reversed(t):
    """Earlier passes laid flights with the stairs turned the wrong way (facing = the way DOWN the flight, but a Minecraft stair faces the way it climbs: its
    tall back is on the far side). A bottom stair whose next step up lies BEHIND it (one higher, in the direction opposite to its facing) belongs to such a
    flight: turn every stair of the chain around. Idempotent: a corrected flight has no such chain. Returns the number of stairs turned."""
    def key(c):
        return bool(c) and '_stairs|' in c and 'half=bottom' in c and 'facing=' in c
    def face(c):
        return re.search(r'facing=(\w+)', c).group(1)
    flip = set()
    for (x, y, z), k in t.b.items():
        if not key(k):
            continue
        f = face(k)
        dx, dz = DIRS[f]
        up = t.b.get((x - dx, y + 1, z - dz))
        fw = t.b.get((x + dx, y + 1, z + dz))
        if not (key(up) and face(up) == f) or (key(fw) and face(fw) == f):
            continue
        chain = [(x, y, z)]                       # the lowest step of a chain that climbs backwards
        while True:
            cx, cy, cz = chain[-1]
            nxt = (cx - dx, cy + 1, cz - dz)
            c = t.b.get(nxt)
            if key(c) and face(c) == f:
                chain.append(nxt)
            else:
                break
        if len(chain) >= 3:                       # a flight, not a pair of eave stairs
            flip.update(chain)
    for q in flip:
        k = t.b[q]
        t.b[q] = re.sub(r'facing=(\w+)', lambda m: 'facing=' + OPP[m.group(1)], k, count=1)
    return len(flip)


def has_flight(t, stair, y0, S, bb):
    for (x, y, z), k in t.b.items():
        if y != y0 + 1 or not (bb[0] <= x <= bb[2] and bb[1] <= z <= bb[3]) or not k or not k.startswith(stair + '_stairs|'):
            continue
        face = re.search(r'facing=(\w+)', k).group(1)
        dx, dz = DIRS[face]
        if all((t.b.get((x + dx * j, y + j, z + dz * j)) or '').startswith(stair + '_stairs|') for j in range(S)):
            return True
    return False


# one flight per storey wherever a floor of planks lies a storey above another, inside each box (x1, z1, x2, z2): thorn_court's townhouses
AUTO = {
    'thorn_court': dict(S=5, stair='polished_blackstone_brick', rail='dark_oak_fence', top=21, boxes=[
        (10, 10, 17, 16), (21, 10, 27, 17), (61, 10, 67, 16), (71, 10, 79, 17), (10, 21, 16, 28), (75, 21, 81, 28),
        (10, 59, 17, 65), (21, 61, 27, 67), (61, 61, 67, 67), (72, 59, 79, 66), (10, 75, 18, 81), (67, 75, 74, 81)]),
}


AUTO.update({
    # the timber houses of the world2-built villages: boxes are the rooms found unreachable by the audit (storeys at y0 + 5 each)
    'fang_hold': dict(S=5, stair='spruce', rail='spruce_fence', top=21, boxes=[
        (25, 47, 39, 57), (6, 45, 16, 53), (27, 7, 37, 15), (6, 8, 14, 16), (49, 45, 57, 53), (50, 8, 58, 16), (55, 27, 63, 35), (1, 27, 9, 35)]),
    'hunter_village': dict(S=5, stair='spruce', rail='spruce_fence', top=21, boxes=[
        (19, 48, 27, 56), (5, 29, 13, 37), (17, 5, 27, 13), (46, 49, 54, 55), (5, 9, 11, 15), (50, 10, 56, 16), (52, 32, 56, 36)]),
    'vesper_city': dict(S=5, stair='dark_oak', rail='dark_oak_fence', top=21, boxes=[
        (5, 25, 13, 35), (47, 49, 57, 57), (49, 28, 59, 36), (38, 6, 48, 14), (5, 49, 15, 57), (22, 49, 30, 57), (5, 6, 13, 14), (20, 6, 28, 12),
        (35, 46, 45, 56), (54, 7, 58, 15)]),
})


def auto_specs(t, name):
    spec = AUTO.get(name)
    out = []
    if not spec:
        return out
    S = spec['S']
    for (x1, z1, x2, z2) in spec['boxes']:
        for y0 in range(0, spec['top'], S):
            cells = [(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)]
            lo = sum(1 for x, z in cells if solid(t.b.get((x, y0, z)))) / len(cells)
            hi = sum(1 for x, z in cells if solid(t.b.get((x, y0 + S, z)))) / len(cells)
            if lo >= .5 and hi >= .5:
                out.append(dict(S=S, w=1, y0=y0, prefer=((x1 + x2) // 2, (z1 + z2) // 2), stair=spec['stair'], rail=spec['rail'], bbox=(x1, z1, x2, z2)))
    return out


# round towers: a spiral stair of `stair` around the middle, ring radius r, from the floor y0 up to the last step y1 (the step before the top floor), and
# the template-edge cells of a tower that the box cuts in half sealed with `wall` (the wall ring of a corner tower runs outside the template)
SPIRALS = {
    'thorn_court': [
        dict(stair='polished_blackstone_brick', r=2.5, y0=1, y1=22, wall='noctis:rosestone_bricks', seal=5.6, top=26,
             towers=[(4, 4), (83, 4), (4, 83), (83, 83)]),
        # the four round towers of the palace: 5 x 5 inside, a floor every six blocks above the hall floor (y1); the north pair is 36 high, the south pair 30
        dict(stair='polished_blackstone_brick', r=1.8, y0=2, y1=29, seal=0, towers=[(32, 22), (56, 22)]),
        dict(stair='polished_blackstone_brick', r=1.8, y0=2, y1=23, seal=0, towers=[(32, 50), (56, 50)])],
    # the four corner towers of the citadel: 7 x 7 inside, floors at y2, y7, y13 and y19
    'vharn_citadel': [dict(stair='polished_blackstone_brick', r=2.4, y0=3, y1=21, seal=0, towers=[(4, 4), (59, 4), (4, 59), (59, 59)])],
    # the three-storey turret at the north-east corner of the manor: floors at y14, y20 and y26, 5 x 5 inside
    'vesper_manor': [dict(stair='polished_blackstone_brick', r=1.8, y0=15, y1=26, seal=0, towers=[(40, 9)])],
}


def spiral_stair(t, cx, cz, r, y0, y1, stair):
    """A spiral stair on the ring of radius r about (cx, cz): the cells ordered by angle, one step up per cell, a corner cell inserted where two
    neighbours touch only diagonally, three blocks of head room. A stair faces the way it climbs."""
    import math
    cells = sorted((math.atan2(z - cz, x - cx), x, z) for x in range(cx - 5, cx + 6) for z in range(cz - 5, cz + 6)
                   if abs(math.hypot(x - cx, z - cz) - r) <= .55)
    ring = [(x, z) for _, x, z in cells]
    path = []
    for i, c in enumerate(ring):
        path.append(c)
        nx = ring[(i + 1) % len(ring)]
        if abs(nx[0] - c[0]) + abs(nx[1] - c[1]) == 2:
            path.append((nx[0], c[1]) if (nx[0], c[1]) not in ring else (c[0], nx[1]))
    i, y = 0, y0
    while y <= y1:
        x, z = path[i % len(path)]
        nx, nz = path[(i + 1) % len(path)]
        f = 'east' if nx > x else 'west' if nx < x else 'south' if nz > z else 'north'
        t.b[(x, y, z)] = f'{stair}_stairs|facing={f},half=bottom,shape=straight'
        if y > y0:
            t.b[(x, y - 1, z)] = t.b.get((x, y - 1, z)) if solid(t.b.get((x, y - 1, z))) else 'polished_blackstone_bricks'
        for h in range(1, 4):
            t.b[(x, y + h, z)] = 'air'
        y += 1
        i += 1
    return i


def seal_and_spiral(t, name):
    n = 0
    for spec in SPIRALS.get(name, []):
        for cx, cz in spec['towers']:
            if spec.get('seal'):
                # the cells on the template edge inside the tower radius that are open air: the wall that should stand there lies outside the box
                for x in range(max(0, cx - 6), cx + 7):
                    for z in range(max(0, cz - 6), cz + 7):
                        if (x in (0, 87) or z in (0, 87)) and ((x - cx) ** 2 + (z - cz) ** 2) ** .5 <= spec['seal']:
                            for y in range(1, spec['top'] + 1):
                                v = t.b.get((x, y, z))
                                if v is None or R.isair(v):
                                    t.b[(x, y, z)] = spec['wall']
            spiral_stair(t, cx, cz, spec['r'], spec['y0'], spec['y1'], spec['stair'])
            # furniture whose floor the stair cut away is taken out with its other half (a bed, a coffin)
            PROP = re.compile(r'(bed|coffin|table|desk|shelf|chest|barrel|stool|bench|chair|throne|rack|lectern|loom|anvil|cauldron)')
            for _ in range(2):
                for (x, y, z), k in list(t.b.items()):
                    if abs(x - cx) > 5 or abs(z - cz) > 5 or y < spec['y0'] or not k or R.isair(k) or not PROP.search(R.base(k)):
                        continue
                    below = t.b.get((x, y - 1, z))
                    if below is None or R.isair(below):
                        t.b[(x, y, z)] = 'air'
            n += 1
    return n


def apply(t, name):
    done = []
    for spec in list(FLIGHTS.get(name, [])) + auto_specs(t, name):
        S, w, y0 = spec['S'], spec['w'], spec['y0']
        bb = spec.get('bbox') or (-999, -999, 999, 999)
        if has_flight(t, spec['stair'], y0, S, bb):
            continue                                                # already built: a rising run of S stairs starts on the lower floor
        # already done: a stair block of this flight's stair base over the hall
        c = find_flights(t, S, w, y0, spec['prefer'], spec.get('bbox'))
        if not c:
            c = find_flights(t, S, 2, y0, spec['prefer'], spec.get('bbox'))
            w = 2
        if not c:
            c = find_flights(t, S, 1, y0, spec['prefer'], spec.get('bbox'))
            w = 1
        if not c:
            print('  flight: no run fits for', name, spec)
            continue
        _, x, z, d = c[0]
        add_flight(t, x, z, d, S, w, y0, spec['stair'], spec['rail'])
        done.append((x, z, d, w))
    return done


# air boxes (x1, y1, z1, x2, y2, z2) and rail blocks ((x1, y1, z1, x2, y2, z2), block): openings a generator left shut
OPEN = {
    # the grand ramp of the palace runs inside the podium: a doorway through its front wall (z54) at the plateau and a hole in the hall floor (y24) over the last steps
    'cinder_palace': dict(air=[(36, 16, 54, 42, 18, 54), (36, 24, 46, 42, 24, 47), (36, 25, 46, 42, 26, 48)],
                          rails=[((35, 25, 46, 35, 25, 47), 'iron_bars'), ((43, 25, 46, 43, 25, 47), 'iron_bars'), ((36, 25, 48, 42, 25, 48), 'iron_bars')]),
}


def open_boxes(t, name):
    spec = OPEN.get(name)
    if not spec:
        return 0
    n = 0
    for x1, y1, z1, x2, y2, z2 in spec['air']:
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    if t.b.get((x, y, z)) is not None and (R.isair(t.b[(x, y, z)]) or solid(t.b[(x, y, z)]) or SOFT.search(R.base(t.b[(x, y, z)]))):
                        t.b[(x, y, z)] = 'air'
                        n += 1
    for (x1, y1, z1, x2, y2, z2), blk in spec['rails']:
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    t.b[(x, y, z)] = blk
    return n


# doors cut by hand through a one-block wall: (x, y of the lower half, z, the way it faces, door material)
CUTS = {
    'vesper_manor': [(31, 22, 12, 'east', 'dark_oak'),          # the north-east bedchamber off the landing
                     (37, 22, 10, 'east', 'dark_oak'), (38, 22, 10, 'east', None)],   # the turret room off the bedchamber (a door and a bare arch through the two-thick wall)
    # the nave had no way in from the narthex: the two outer ones are doors, the middle one an arch
    # the great hall of the court had no door in its end walls: a pair of doors on the long axis, a step up to each (the hall floor is one block above the yard)
    # the four corner towers of the citadel: a door in the wall facing the court
    'vharn_citadel': [(8, 3, 5, 'east', 'dark_oak'), (55, 3, 5, 'west', 'dark_oak'), (8, 3, 58, 'east', 'dark_oak'), (55, 3, 58, 'west', 'dark_oak')],
    'thorn_court': [(23, 2, 36, 'west', 'dark_oak', 'east'), (65, 2, 36, 'east', 'dark_oak', 'west'),
                    # the four corner towers of the curtain wall: a door through the two-thick tower wall onto the yard
                    (9, 1, 6, 'east', 'spruce'), (8, 1, 6, 'east', None), (78, 1, 6, 'west', 'spruce'), (79, 1, 6, 'west', None),
                    (9, 1, 81, 'east', 'spruce'), (8, 1, 81, 'east', None), (78, 1, 81, 'west', 'spruce'), (79, 1, 81, 'west', None)],
    'dawn_chapel': [(21, 11, 34, 'north', 'spruce'), (22, 11, 34, 'north', None), (23, 11, 34, 'north', 'spruce')],
}


SOFTY = re.compile(r'(leaves|flower|fern|bramble|bloodrose|lily|bush|vine|roots|sprouts|grass|mushroom|azalea|orchid|tulip|allium|bulb|moss_carpet)')


def clear_doorways(t):
    """A hedge, a rose bed or a bramble in front of a door closes it (the rose-garden hedges of thorn_court stood in the doorways of the houses):
    clear plants and leaves from the two cells at either side of every door, at body height. Returns the number of cells cleared."""
    n = 0
    for (x, y, z), k in list(t.b.items()):
        if not k or '_door|' not in k or 'half=lower' not in k:
            continue
        m = re.search(r'facing=(\w+)', k)
        if not m or m.group(1) not in DIRS:
            continue
        dx, dz = DIRS[m.group(1)]
        for sg in (-1, 1):
            for j in range(1, 8):
                for yy in (y, y + 1):
                    c = (x + sg * dx * j, yy, z + sg * dz * j)
                    v = t.b.get(c)
                    if v is None and 0 <= c[0] < 10 ** 3 and t.b.get((c[0], y - 1, c[2])) not in (None, 'air'):
                        t.b[c] = 'air'                                      # listed air: an unlisted cell beside a door reads as ground to the audit
                    elif v and not R.isair(v) and (SOFTY.search(R.base(v)) or (j <= 3 and R.base(v) == 'stone')):
                        t.b[c] = 'air'                                      # a mound of rough stone against a door is cut back to a path
                        n += 1
    # the same for a bare doorway: a two-high gap in a wall line (solid on both sides at body height) at any storey
    solidwall = lambda c: bool(c) and not R.isair(c) and not SOFTY.search(R.base(c))
    for (x, y, z), k in list(t.b.items()):
        if y < 1 or not (R.isair(k) or k is None) or not R.isair(t.b.get((x, y + 1, z)) or 'air'):
            continue
        for ax, (dx, dz) in (('x', (1, 0)), ('z', (0, 1))):
            if solidwall(t.b.get((x + dx, y, z + dz))) and solidwall(t.b.get((x - dx, y, z - dz))) \
                    and solidwall(t.b.get((x + dx, y + 1, z + dz))) and solidwall(t.b.get((x - dx, y + 1, z - dz))):
                px, pz = dz, dx                                     # across the wall line
                for sg in (-1, 1):
                    for j in (1, 2):
                        for yy in (y, y + 1):
                            c = (x + sg * px * j, yy, z + sg * pz * j)
                            v = t.b.get(c)
                            if v and not R.isair(v) and SOFTY.search(R.base(v)):
                                t.b[c] = 'air'
                                n += 1
    return n


def add_sills(t, stair='stone_brick'):
    """A door whose outer cell has no floor at its own level but ground one block lower (a door cut at the floor height of a room onto the yard) gets a
    step: a stair on the cell outside, climbing toward the door, with the plants above it cleared. Both sides are tried. Returns the number of steps."""
    n = 0
    OPP_ = {'east': 'west', 'west': 'east', 'north': 'south', 'south': 'north'}
    for (x, y, z), k in list(t.b.items()):
        if not k or '_door|' not in k or 'half=lower' not in k or y < 2:
            continue
        m = re.search(r'facing=(\w+)', k)
        if not m or m.group(1) not in DIRS:
            continue
        dx, dz = DIRS[m.group(1)]
        for sg in (-1, 1):
            c = (x + sg * dx, y, z + sg * dz)
            below, below2 = t.b.get((c[0], y - 1, c[2])), t.b.get((c[0], y - 2, c[2]))
            here, up = t.b.get(c), t.b.get((c[0], y + 1, c[2]))
            if not (here is None or R.isair(here) or SOFTY.search(R.base(here))) or not (up is None or R.isair(up) or SOFTY.search(R.base(up))):
                continue
            nofloor = below is None or R.isair(below) or bool(SOFTY.search(R.base(below)))
            if not nofloor or below2 is None or R.isair(below2):
                continue
            # which way does the step climb: toward the door
            f = 'east' if sg * dx < 0 else 'west' if sg * dx > 0 else 'south' if sg * dz < 0 else 'north'
            t.b[c] = 'air'
            t.b[(c[0], y + 1, c[2])] = 'air'
            t.b[(c[0], y - 1, c[2])] = f'{stair}_stairs|facing={f},half=bottom,shape=straight'
            n += 1
    return n


def manual_cuts(t, name):
    from structures import door
    n = 0
    for cut in CUTS.get(name, []):
        x, y, z, face, mat = cut[:5]
        if len(cut) > 5:                                                  # a step up from the yard to the door: a stair on the outside cell, climbing toward it
            ox = {'west': -1, 'east': 1}.get(face, 0)
            oz = {'north': -1, 'south': 1}.get(face, 0)
            t.b[(x + ox, y - 1, z + oz)] = f'stone_brick_stairs|facing={cut[5]},half=bottom,shape=straight'
            for yy in (y, y + 1, y + 2):
                t.b[(x + ox, yy, z + oz)] = 'air'
                if t.b.get((x - ox, yy, z - oz)) not in (None, 'air') and yy < y + 2:
                    t.b[(x - ox, yy, z - oz)] = 'air'                         # whatever stood just inside the door (a lectern, a chair) is moved out of the way
        for yy in (y, y + 1):
            t.b[(x, yy, z)] = 'air'
            for j in (1, 2):                                                  # furniture just inside the doorway is moved out of the way
                ix, iz = x - {'west': -1, 'east': 1}.get(face, 0) * j, z - {'north': -1, 'south': 1}.get(face, 0) * j
                kk = t.b.get((ix, yy, iz))
                ox_, oz_ = x + {'west': -1, 'east': 1}.get(face, 0) * j, z + {'north': -1, 'south': 1}.get(face, 0) * j
                if t.b.get((ox_, yy, oz_)) is None:
                    t.b[(ox_, yy, oz_)] = 'air'                               # listed air outside: an unlisted cell may read as ground to the audit
                if kk and not R.isair(kk) and not solid(kk) and not re.search(r'(_door|glass|pane|bars)', R.base(kk)):
                    t.b[(ix, yy, iz)] = 'air'
        if mat:
            t.b[(x, y, z)] = door(mat, face, 'lower')
            t.b[(x, y + 1, z)] = door(mat, face, 'upper')
        n += 1
    return n


def apply_doors(t, name, size):
    open_boxes(t, name)
    rebuild_towers(t, name)
    seal_and_spiral(t, name)
    manual_cuts(t, name)
    spec = CONNECT.get(name)
    if not spec:
        return []
    return connect_rooms(t, size, spec['start'], spec['door'], bbox=spec.get('bbox'), entrance=spec.get('entrance'), min_cells=spec.get('min_cells', 6), max_cuts=spec.get('max_cuts', 40), outside_boxes=spec.get('outside_boxes', ()))


if __name__ == '__main__':
    import gore_dressing as G
    nm = sys.argv[1]
    f, t = G.load(Path(__file__).parent.parent / 'src/main/resources/data/noctis/structure' / (nm + '.nbt'), nm)
    for spec in FLIGHTS.get(nm, []):
        for w in (3, 2, 1):
            print(w, find_flights(t, spec['S'], w, spec['y0'], spec['prefer'], spec.get('bbox')))
