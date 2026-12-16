"""Salon pass for the faction settlements: every city is furnished with its own blocks.

tools/towns.py builds each settlement from 49 x 49 pieces (structure/towns/<id>/*.nbt) and writes the first
core variant to structure/<id>.nbt. This script loads those templates, finds the rooms and streets, and
fills them from the Salon catalogue (tools/salon.py) following a programme per city (tools/city_plans.py):
Vesper has pianos, libraries and gas lamps; Frostfang hide tents and hearths; the Dawnwatch armouries and
bunks; the Thorn Court fountains and rose gardens; the Pale Dynasty ossuaries and lantern strings; the
Cinder Pact forges; the Ashen Pack trophy halls; the Penitent Order scriptoria and cloisters.

Only free floor cells are filled: block entities, jigsaws, doorways and the cells in front of doors are
left alone, a piece always stands with its back to a wall and its front to the room, and carpets or
bookshelves already in the template are swapped for the city's own. A template that already holds Salon
blocks is skipped, so the script is idempotent and safe to run after a regeneration.

    python tools/city_dressing.py                  dress every settlement piece (skips dressed ones)
    python tools/city_dressing.py vesper_town ...  only these settlements
    python tools/city_dressing.py --src DIR --out DIR   read pristine pieces from DIR, write to OUT (dry run)
    python tools/city_dressing.py --review         before/after close-ups into docs/gallery/cities-unique-0.3.png
"""
import gzip
import io
import random
import re
import subprocess
import sys
import zlib
from collections import Counter, deque
from pathlib import Path

import nbtlib as nb

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S
import gore_dressing as GD
import city_plans as PL

ROOT = Path(__file__).resolve().parents[1]
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
JAVA = ROOT / 'src/main/java/br/noctis/SalonPieces.java'
DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
RIGHT = {'north': 'east', 'east': 'south', 'south': 'west', 'west': 'north'}
AIR = ('air', 'cave_air', 'void_air')
PLANTS = ('short_grass', 'fern', 'dandelion', 'poppy', 'lily_of_the_valley', 'dead_bush', 'cornflower', 'azure_bluet', 'oxeye_daisy', 'red_tulip', 'allium')


def salon_kinds():
    """id -> kind (PROP, LIT, TALL, TALL_LIT) read from the generated catalogue."""
    out = {}
    for m in re.finditer(r'Salon\.add\("(\w+)", Salon\.Kind\.(\w+)', JAVA.read_text(encoding='utf-8')):
        out[m.group(1)] = m.group(2)
    return out


KINDS = salon_kinds()
COFFIN_STYLES = ('pine', 'vesper', 'strigoi', 'lilin', 'draugr')
for _s in COFFIN_STYLES:       # tools/coffin.py: a lying coffin is two blocks (part foot, head), a standing one is tall
    KINDS[_s + '_coffin'] = 'COFFIN'
    KINDS[_s + '_standing_coffin'] = 'TALL_COFFIN'
SALON = {'noctis:' + k for k in KINDS}


def block_state(bid, facing='north', half=None, lit=True, part='head'):
    """Blockstate string 'noctis:id|facing=..,half=..,lit=..' with exactly the properties the piece has."""
    kind = KINDS[bid]
    p = {'facing': facing}
    if kind.startswith('TALL'):
        p['half'] = half or 'lower'
    if kind.endswith('LIT') or kind == 'LIT':
        p['lit'] = 'true' if lit else 'false'
    if 'COFFIN' in kind:
        p['occupied'] = 'false'
        if kind == 'COFFIN':
            p['part'] = part
    return 'noctis:' + bid + '|' + ','.join(f'{k}={v}' for k, v in sorted(p.items()))


def base(k):
    if k is None:
        return 'air'
    n = k.split('|')[0]
    return n[10:] if n.startswith('minecraft:') else n


# ------------------------------------------------------------------ analysis
class Ctx:
    """One settlement piece: its blocks, the free floor, the rooms and the placement helpers."""

    def __init__(self, f, t, name, city, plan):
        self.f, self.t, self.name, self.city, self.plan = f, t, name, city, plan
        self.rnd = random.Random(zlib.crc32((city + '/' + name).encode()))
        self.sx, self.sy, self.sz = t.sx, t.sy, t.sz
        self.placed = {}            # (x,y,z) -> state string
        self.fixed = {}             # (x,y,z) of block entities / jigsaws
        self.solid_cache = {}
        self.stats = Counter()
        self.lock = set()           # (x, y, z) cells the pass must not use any more
        self.block_cells = set()
        for b in f['blocks']:
            if 'nbt' in b:
                self.fixed[tuple(int(v) for v in b['pos'])] = True
        self.surface = self.find_surface()
        self.analyse()

    # ---- cells
    def key(self, x, y, z):
        return self.placed.get((x, y, z)) or self.t.b.get((x, y, z))

    def solid(self, x, y, z):
        if not (0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz):
            return False
        k = self.key(x, y, z)
        if k is None:
            return False
        c = self.solid_cache.get(k)
        if c is None:
            c = base(k) not in AIR and S.full_cube(k)
            self.solid_cache[k] = c
        return c

    def roofy(self, x, y, z):
        """A block that makes the cell below it indoors: a full cube, stairs, slabs or roof pieces."""
        if self.solid(x, y, z):
            return True
        k = self.key(x, y, z) if 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz else None
        n = base(k)
        return n not in AIR and any(w in n for w in ('stairs', 'slab', 'shingle', 'eave', 'ridge', 'roof'))

    def air(self, x, y, z):
        if not (0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz):
            return False
        k = self.key(x, y, z)
        return k is None or base(k) in AIR

    def free(self, x, y, z):
        """Air or a small plant: a cell a piece may replace."""
        if not (0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz):
            return False
        k = self.key(x, y, z)
        return k is None or base(k) in AIR or base(k) in PLANTS

    def find_surface(self):
        """The street surface: the commonest height of the topmost solid block below the buildings."""
        c = Counter()
        g = self.t.G
        for x in range(0, self.sx, 2):
            for z in range(0, self.sz, 2):
                for y in range(min(g + 4, self.sy - 1), 0, -1):
                    if self.solid(x, y, z) and self.air(x, y + 1, z) and self.air(x, y + 2, z):
                        c[y] += 1
                        break
        return c.most_common(1)[0][0] if c else g

    def compute_stand(self):
        """(x, y, z) -> 'in' | 'out' for every cell a player can stand in near the street level."""
        g = self.surface
        self.stand = {}
        for x in range(self.sx):
            for z in range(self.sz):
                for y in range(g, min(self.sy - 3, g + 40)):
                    if not (self.solid(x, y, z) and self.free(x, y + 1, z) and self.air(x, y + 2, z)):
                        continue
                    ys = y + 1
                    covered = any(self.roofy(x, yy, z) for yy in range(ys + 2, min(self.sy, ys + 40)))
                    if covered:
                        self.stand[(x, ys, z)] = 'in'
                    elif ys <= g + 3:
                        self.stand[(x, ys, z)] = 'out'

    def analyse(self):
        """Standing cells, which of them are covered, doors and openings, rooms."""
        self.compute_stand()
        # doors, gaps in walls, stairs, ladders and jigsaws keep a clear zone around them
        self.danger = set()
        for (x, y, z), k in self.t.b.items():
            n = base(k)
            r = 0
            if 'door' in n or 'gate' in n:
                r = 2
            elif n == 'jigsaw':
                r = 3
            elif 'stairs' in n and 'shingle' not in n and 'eave' not in n:
                r = 1
            elif n == 'ladder':
                r = 1
            if r:
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        self.danger.add((x + dx, y, z + dz))
                        self.danger.add((x + dx, y - 1, z + dz))
        self.gaps = set()
        for (x, y, z) in self.stand:
            for ax, az in ((1, 0), (0, 1)):
                if self.solid(x - ax, y, z - az) and self.solid(x + ax, y, z + az) and self.solid(x - ax, y + 1, z - az) and self.solid(x + ax, y + 1, z + az) \
                        and self.free(x + az, y, z + ax) and self.free(x - az, y, z - ax):
                    self.gaps.add((x, y, z))
                    for dx in range(-2, 3):
                        for dz in range(-2, 3):
                            self.danger.add((x + dx, y, z + dz))
        self.rooms = self.find_rooms()

    def find_rooms(self):
        seen = set()
        rooms = []
        for c, kind in self.stand.items():
            if kind != 'in' or c in seen or c in self.gaps:
                continue
            q = deque([c])
            seen.add(c)
            cells = []
            while q:
                x, y, z = q.popleft()
                cells.append((x, y, z))
                for dx, dz in DIRS.values():
                    n = (x + dx, y, z + dz)
                    if n in seen or self.stand.get(n) != 'in' or n in self.gaps:
                        continue
                    seen.add(n)
                    q.append(n)
            if len(cells) < 20:
                continue
            members = set(cells)
            open_sides = 0
            for (x, y, z) in cells:
                for dx, dz in DIRS.values():
                    n = (x + dx, y, z + dz)
                    if n in members or n in self.gaps:
                        continue
                    if self.air(n[0], y, n[2]) and self.air(n[0], y + 1, n[2]):
                        open_sides += 1
            if open_sides > 3:
                continue          # a porch or balcony under a roof, not a room
            rooms.append(Room(self, cells))
        rooms.sort(key=lambda r: -r.area)
        return rooms

    # ---- placement
    def ok_cell(self, x, y, z, tall=False, need_safe=True):
        if (x, y, z) in self.lock or (x, y, z) in self.fixed:
            return False
        if not self.free(x, y, z):
            return False
        if tall and not self.air(x, y + 1, z):
            return False
        if need_safe and (x, y, z) in self.danger:
            return False
        return True

    def put(self, x, y, z, bid, facing='north', lit=True):
        kind = KINDS[bid]
        self.placed[(x, y, z)] = block_state(bid, facing, 'lower', lit)
        self.lock.add((x, y, z))
        if kind.startswith('TALL'):
            self.placed[(x, y + 1, z)] = block_state(bid, facing, 'upper', lit)
            self.lock.add((x, y + 1, z))
        self.stats[bid] += 1

    def front_clear(self, x, y, z, d, n=2):
        dx, dz = DIRS[d]
        return all(self.free(x + dx * i, y, z + dz * i) and self.free(x + dx * i, y + 1, z + dz * i) for i in range(1, n + 1))


class Room:
    def __init__(self, ctx, cells):
        self.ctx = ctx
        self.cells = set(cells)
        self.y = cells[0][1]
        self.area = len(cells)
        xs = [c[0] for c in cells]
        zs = [c[2] for c in cells]
        self.x0, self.x1, self.z0, self.z1 = min(xs), max(xs), min(zs), max(zs)
        self.w, self.d = self.x1 - self.x0 + 1, self.z1 - self.z0 + 1
        self.cx = sum(xs) / len(xs)
        self.cz = sum(zs) / len(zs)

    def wall_dirs(self, c, need=2):
        """Directions in which cell c has a wall (full height) with the room open in front."""
        x, y, z = c
        out = []
        for d, (dx, dz) in DIRS.items():
            if self.ctx.solid(x + dx, y, z + dz) and not self.ctx.free(x + dx, y + 1, z + dz):
                out.append(d)
        return out

    def depth(self, c):
        """Chebyshev distance to the nearest solid wall cell (capped at 4)."""
        x, y, z = c
        for r in range(1, 5):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if max(abs(dx), abs(dz)) == r and self.ctx.solid(x + dx, y, z + dz):
                        return r
        return 4


# ------------------------------------------------------------------ item modes
def pick(rnd, seq, n):
    seq = list(seq)
    rnd.shuffle(seq)
    return seq[:n]


def place_wall(ctx, room, bid, n=1, where='any', dy=0, spacing=3, avoid=(), tall=None, face_room=True):
    """Pieces with their back to a wall. where: any, mid (centre of the longest wall run), corner."""
    kind = KINDS[bid]
    is_tall = kind.startswith('TALL')
    cands = []
    for c in room.cells:
        x, y, z = c
        if not ctx.ok_cell(x, y + dy, z, is_tall):
            continue
        wd = room.wall_dirs(c)
        if where == 'corner':
            if len(wd) < 2 or not (set(wd) & {'north', 'south'}) or not (set(wd) & {'east', 'west'}):
                continue
        elif not wd:
            continue
        for d in wd if where != 'corner' else wd[:1]:
            f = OPP[d]
            if where != 'corner' and not ctx.front_clear(x, y + dy, z, f, 2 if dy == 0 else 1):
                continue
            score = ctx.rnd.random()
            if where == 'mid':
                # prefer the middle of the wall: distance to the room's span along that wall
                if d in ('north', 'south'):
                    score = abs(x - room.cx) + .1 * ctx.rnd.random()
                else:
                    score = abs(z - room.cz) + .1 * ctx.rnd.random()
            cands.append((score, x, y + dy, z, f))
    cands.sort()
    done = 0
    chosen = []
    for _, x, y, z, f in cands:
        if done >= n:
            break
        if any(max(abs(x - a), abs(z - c)) < spacing for a, _, c in chosen):
            continue
        if not ctx.ok_cell(x, y, z, is_tall):
            continue
        ctx.put(x, y, z, bid, f)
        chosen.append((x, y, z))
        done += 1
    return done


def place_run(ctx, room, bid, n=4, dy=0, min_len=3):
    """A row of pieces along one wall: the longest clear run."""
    is_tall = KINDS[bid].startswith('TALL')
    best = None
    for d in DIRS:
        ax = (1, 0) if d in ('north', 'south') else (0, 1)
        lines = {}
        for c in room.cells:
            x, y, z = c
            if d in room.wall_dirs(c) and ctx.ok_cell(x, y + dy, z, is_tall) and ctx.front_clear(x, y + dy, z, OPP[d], 2):
                lines.setdefault(z if ax == (1, 0) else x, []).append(x if ax == (1, 0) else z)
        for _, us in lines.items():
            us.sort()
            run = []
            for u in us:
                if run and u == run[-1] + 1:
                    run.append(u)
                else:
                    if run and (best is None or len(run) > best[0]):
                        best = (len(run), d, _, run[:])
                    run = [u]
            if run and (best is None or len(run) > best[0]):
                best = (len(run), d, _, run[:])
    if not best or best[0] < min_len:
        return 0
    _, d, line, run = best
    run = run[:n]
    off = (len(best[3]) - len(run)) // 2
    run = best[3][off:off + len(run)]
    for u in run:
        x, z = (u, line) if d in ('north', 'south') else (line, u)
        y = room.y + dy
        ctx.put(x, y, z, bid, OPP[d])
    return len(run)


def place_free(ctx, room, bid, n=1, min_depth=2, spacing=3, near='any', dy=0):
    """Pieces standing in the room, away from the walls: toward the centre by default."""
    is_tall = KINDS[bid].startswith('TALL')
    cands = []
    for c in room.cells:
        x, y, z = c
        if not ctx.ok_cell(x, y + dy, z, is_tall):
            continue
        if room.depth(c) < min_depth:
            continue
        dist = abs(x - room.cx) + abs(z - room.cz)
        score = dist + ctx.rnd.random() * 2.5 if near == 'center' else ctx.rnd.random()
        cands.append((score, x, y + dy, z))
    cands.sort()
    chosen = []
    for _, x, y, z in cands:
        if len(chosen) >= n:
            break
        if any(max(abs(x - a), abs(z - c)) < spacing for a, _, c in chosen):
            continue
        d = ctx.rnd.choice(list(DIRS))
        # face the room centre
        ddx, ddz = room.cx - x, room.cz - z
        if abs(ddx) > abs(ddz):
            d = 'east' if ddx > 0 else 'west'
        elif ddz:
            d = 'south' if ddz > 0 else 'north'
        ctx.put(x, y, z, bid, d)
        chosen.append((x, y, z))
    return len(chosen)


def place_hang(ctx, room, bid, n=1, spacing=5):
    """Hanging pieces (censers): a free cell with a ceiling right above it, 2 cells over the floor."""
    cands = []
    for c in room.cells:
        x, y, z = c
        for yy in (y + 2, y + 3):
            if ctx.solid(x, yy + 1, z) and ctx.air(x, yy, z) and ctx.air(x, yy - 1, z) and ctx.air(x, y, z) and room.depth(c) >= 2 and (x, yy, z) not in ctx.lock:
                cands.append((abs(x - room.cx) + abs(z - room.cz) + ctx.rnd.random(), x, yy, z))
                break
    cands.sort()
    chosen = []
    for _, x, y, z in cands:
        if len(chosen) >= n:
            break
        if any(max(abs(x - a), abs(z - c)) < spacing for a, _, c in chosen):
            continue
        ctx.put(x, y, z, bid, 'north')
        chosen.append((x, y, z))
    return len(chosen)


def place_rug(ctx, room, style_id, w=3, d=3):
    """A 3 x 3 round rug (centre, edges and corners) on the free 3 x 3 nearest the room centre."""
    best = None
    for (x, y, z) in room.cells:
        if not all((x + i, y, z + j) in room.cells and ctx.free(x + i, y, z + j) and (x + i, y, z + j) not in ctx.lock and (x + i, y, z + j) not in ctx.fixed
                   for i in range(3) for j in range(3)):
            continue
        s = abs(x + 1 - room.cx) + abs(z + 1 - room.cz)
        if best is None or s < best[0]:
            best = (s, x, y, z)
    if not best:
        return 0
    _, x0, y, z0 = best
    for i in range(3):
        for j in range(3):
            x, z = x0 + i, z0 + j
            if (i, j) == (1, 1):
                bid, f = style_id + '_rug_center', 'north'
            elif i == 1 or j == 1:
                bid = style_id + '_rug_edge'
                f = 'north' if j == 0 else 'south' if j == 2 else 'west' if i == 0 else 'east'
            else:
                bid = style_id + '_rug_corner'
                f = {(0, 0): 'north', (2, 0): 'east', (2, 2): 'south', (0, 2): 'west'}[(i, j)]
            ctx.placed[(x, y, z)] = block_state(bid, f)
            ctx.stats[bid] += 1
    for i in range(3):
        for j in range(3):
            ctx.lock.discard((x0 + i, y, z0 + j))
    return 1


def place_runner(ctx, room, bid, width=1, margin=1):
    """A runner of carpet down the long axis of a hall, through its middle."""
    if max(room.w, room.d) < 9 or min(room.w, room.d) < 5:
        return 0
    along_x = room.w >= room.d
    n = 0
    for (x, y, z) in room.cells:
        u, v = (x, z) if along_x else (z, x)
        c = room.cz if along_x else room.cx
        lo, hi = (room.x0, room.x1) if along_x else (room.z0, room.z1)
        if abs(v - round(c)) > (width - 1) // 2 or u < lo + margin or u > hi - margin:
            continue
        if not ctx.free(x, y, z) or (x, y, z) in ctx.fixed or (x, y, z) in ctx.danger and False:
            continue
        ctx.placed[(x, y, z)] = block_state(bid, 'east' if along_x else 'north')
        ctx.stats[bid] += 1
        n += 1
    return n


# ------------------------------------------------------------------ the street
def street_materials(city):
    import json
    p = Path(__file__).resolve().parent / 'furnished' / (city + '.json')
    try:
        d = json.loads(p.read_text(encoding='utf8'))
    except (OSError, ValueError):
        return set()
    return set(d.get('_road', []))      # the kerb material also paves paths in graveyards and fields, so it is not a street


def road_cells(ctx):
    """Exterior standing cells on the surface that belong to the street network (their floor material runs
    through the middle lines of the piece)."""
    mid = {base(ctx.key(24, y - 1, 24)) for (x, y, z), k in ctx.stand.items() if x == 24 and z == 24 and k == 'out'}
    axis = Counter()
    for (x, y, z), kind in ctx.stand.items():
        if kind == 'out' and (x in (23, 24, 25) or z in (23, 24, 25)):
            axis[base(ctx.key(x, y - 1, z))] += 1
    roadset = {n for n, c in axis.items() if c >= 18 and n not in ('dirt', 'grass_block', 'podzol', 'coarse_dirt')} | {n for n in mid if n not in ('dirt', 'grass_block')}
    # only the settlement's own street materials count (a field piece has no streets: its middle lines are sod)
    known = street_materials(ctx.city)
    if known:
        roadset = {n for n in roadset if n.split(':')[-1] in known}
    cells = [c for c, kind in ctx.stand.items() if kind == 'out' and base(ctx.key(c[0], c[1] - 1, c[2])) in roadset]
    return set(cells), roadset


def street_lamps(ctx, bid, spacing=8, margin=2, max_n=14):
    roads, roads_names = road_cells(ctx)
    existing = [(x, z) for (x, y, z), k in ctx.t.b.items() if y >= ctx.surface and re.search(r'lamp|lantern', base(k)) and y < ctx.surface + 6]
    cands = []
    for (x, y, z) in roads:
        if not (margin <= x < ctx.sx - margin and margin <= z < ctx.sz - margin):
            continue
        edge = any(((x + dx, y, z + dz) not in roads) for dx, dz in DIRS.values())
        if not edge or not ctx.ok_cell(x, y, z, True):
            continue
        # keep the carriageway open: need two road cells on the opposite side
        for d, (dx, dz) in DIRS.items():
            if (x + dx, y, z + dz) not in roads and (x - dx, y, z - dz) in roads and (x - 2 * dx, y, z - 2 * dz) in roads:
                along = z if dx else x                   # the street runs along z when its kerb is to the east or west
                ox, oz = x + dx, z + dz                  # the post stands beside the road, on the verge, never on the carriageway
                if along % 7 == 0 and ctx.ok_cell(ox, y, oz, True) and base(ctx.key(ox, y - 1, oz)) not in roads_names:
                    cands.append((ctx.rnd.random(), ox, y, oz, d))
                break
    cands.sort()
    chosen = []
    for _, x, y, z, d in cands:
        if any(max(abs(x - a), abs(z - c)) < 5 for a, c in [(a, c) for a, _, c, _d in chosen]):
            continue
        if any(abs(x - a) + abs(z - c) < 5 for a, c in existing):
            continue
        ctx.put(x, y, z, bid, d)
        chosen.append((x, y, z, d))
    return len(chosen)


def open_cells(ctx, min_open=1):
    """Exterior standing cells with free neighbours around them, for plaza pieces."""
    out = []
    for (x, y, z), kind in ctx.stand.items():
        if kind != 'out':
            continue
        n = sum(1 for i in range(-min_open, min_open + 1) for j in range(-min_open, min_open + 1) if ctx.stand.get((x + i, y, z + j)) == 'out')
        if n == (2 * min_open + 1) ** 2:
            out.append((x, y, z))
    return out


def carriageway(ctx):
    """Standing cells on the carriageway, by the same rule as the audit (`audit_interiors.carriage_layer`)."""
    import numpy as np
    import audit_interiors as AU
    try:
        d = street_materials_split(ctx.city)
    except Exception:
        return set()
    roads, kerbs = d
    if not roads:
        return set()
    out = set()
    y = ctx.surface + 1
    rd = np.zeros((ctx.sx, ctx.sz), dtype=bool)
    kd = np.zeros((ctx.sx, ctx.sz), dtype=bool)
    for x in range(ctx.sx):
        for z in range(ctx.sz):
            nm = base(ctx.key(x, y - 1, z)).split(':')[-1]
            rd[x, z] = nm in roads
            kd[x, z] = nm in kerbs
    lay = AU.carriage_layer(rd, kd)
    for x, z in zip(*np.nonzero(lay)):
        out.add((int(x), y, int(z)))
    return out


def street_materials_split(city):
    import json
    p = Path(__file__).resolve().parent / 'furnished' / (city + '.json')
    d = json.loads(p.read_text(encoding='utf8'))
    return set(d.get('_road', [])), set(d.get('_kerb', []))


def place_outdoor(ctx, bid, n=1, mode='open', near=(24, 24), spacing=5, min_open=1, floors=None, radius=None, rows=None):
    """Plaza pieces. mode: open (surrounded by free ground), centre (nearest the middle of the piece),
    wall (against a building front), edge (open cell next to a wall, facing away from it)."""
    is_tall = KINDS[bid].startswith('TALL')
    cands = []
    # street furniture never stands on the carriageway: stacks, boards and posts go against a building front, benches on the pavement
    roads, _ = road_cells(ctx)
    carr = carriageway(ctx)
    roads = roads | carr
    against_wall = bid.endswith(('barrel_stack', 'crate_stack', 'sack_pile', 'notice_board', 'signpost'))
    if against_wall and mode == 'open':
        mode = 'wall'
    ring = set(open_cells(ctx, min_open)) if mode in ('open', 'centre') else None
    for (x, y, z), kind in ctx.stand.items():
        if kind != 'out' or not ctx.ok_cell(x, y, z, is_tall):
            continue
        if (x, y, z) in carr:
            continue
        if (x, y, z) in roads:
            if against_wall or bid.endswith(('market_stall', 'park_bench')) or all((x + dx, y, z + dz) in roads for dx, dz in DIRS.values()):
                continue
        if floors and base(ctx.key(x, y - 1, z)) in floors:
            continue
        facing = 'south'
        if mode in ('open', 'centre'):
            if (x, y, z) not in ring:
                continue
            score = abs(x - near[0]) + abs(z - near[1]) if mode == 'centre' else ctx.rnd.random() * 40
            if radius and abs(x - near[0]) + abs(z - near[1]) > radius:
                continue
            ddx, ddz = near[0] - x, near[1] - z
            facing = ('east' if ddx > 0 else 'west') if abs(ddx) > abs(ddz) else ('south' if ddz > 0 else 'north')
        else:
            wd = [d for d, (dx, dz) in DIRS.items() if ctx.solid(x + dx, y, z + dz) and ctx.solid(x + dx, y + 1, z + dz)]
            if not wd:
                continue
            d = wd[0]
            facing = OPP[d]
            if not ctx.front_clear(x, y, z, facing, 2):
                continue
            score = ctx.rnd.random() + (0 if radius is None else abs(x - near[0]) + abs(z - near[1]))
        cands.append((score, x, y, z, facing))
    cands.sort()
    chosen = []
    for _, x, y, z, f in cands:
        if len(chosen) >= n:
            break
        if any(max(abs(x - a), abs(z - c)) < spacing for a, _, c, in [(a, b, c) for a, b, c, _ in chosen]):
            continue
        if not ctx.ok_cell(x, y, z, is_tall):
            continue
        ctx.put(x, y, z, bid, f)
        chosen.append((x, y, z, f))
    return len(chosen)


def place_span(ctx, bid, n=3, dy=4, max_gap=11, min_gap=4):
    """Pieces that run along x or z between two facing walls above a street (lantern strings)."""
    cands = []
    for (x, y, z), kind in ctx.stand.items():
        if kind != 'out' or y != ctx.surface + 1:
            continue
        yy = y + dy
        if not ctx.air(x, yy, z):
            continue
        # run east/west until a wall
        for axis, (dx, dz), f in ((0, (1, 0), 'north'), (1, (0, 1), 'east')):
            left = (x - dx, yy, z - dz)
            if ctx.solid(*left):
                gap = 0
                cx, cz = x, z
                while ctx.air(cx, yy, cz) and (cx, y, cz) not in ctx.danger and gap <= max_gap:
                    gap += 1
                    cx, cz = cx + dx, cz + dz
                if min_gap <= gap <= max_gap and ctx.solid(cx, yy, cz):
                    cands.append((ctx.rnd.random(), x, yy, z, gap, dx, dz, f))
    cands.sort()
    used = []
    done = 0
    for _, x, yy, z, gap, dx, dz, f in cands:
        if done >= n:
            break
        cells = [(x + dx * i, yy, z + dz * i) for i in range(gap)]
        if any(c in ctx.lock for c in cells) or any(max(abs(x - a), abs(z - c)) < 8 for a, c in used):
            continue
        for (cx, cy, cz) in cells:
            ctx.put(cx, cy, cz, bid, f)
        used.append((x, z))
        done += 1
    return done


def swap_blocks(ctx, plan):
    """Palette-level swaps: vanilla bookshelves become the city's library walls, carpets the city carpet."""
    style = plan['style']
    n = 0
    for pos, k in list(ctx.t.b.items()):
        if pos in ctx.fixed or pos in ctx.placed:
            continue
        b = base(k)
        x, y, z = pos
        if b == 'bookshelf':
            opts = [d for d, (dx, dz) in DIRS.items() if ctx.air(x + dx, y, z + dz) and (ctx.solid(x - dx, y, z - dz) or True)]
            if not opts:
                continue
            # face the room: the free side that opens onto the biggest free space
            d = max(opts, key=lambda d: sum(1 for i in range(1, 4) if ctx.air(x + DIRS[d][0] * i, y, z + DIRS[d][1] * i)))
            ctx.placed[pos] = block_state(style + '_library_wall', d)
            ctx.stats[style + '_library_wall'] += 1
            n += 1
        elif b.endswith('_carpet') and b.split('_carpet')[0] in PL.CARPET_COLOURS:
            ctx.placed[pos] = block_state(style + '_carpet', 'north')
            ctx.stats[style + '_carpet'] += 1
            n += 1
    return n


# ------------------------------------------------------------------ io
def load_piece(path):
    f, t = GD.load(path, path.stem)
    return f, t


OUTDOOR = re.compile(r'(street_lamp|park_bench|signpost|notice_board|market_stall|hanging_sign)$')


def dressed(f):
    """A piece is dressed once its streets carry Salon pieces (the rooms may hold some from tools/furnish.py already)."""
    return any(str(c['Name']) in SALON and OUTDOOR.search(str(c['Name'])) for c in f['palette'])


def furnished_rooms(city, name):
    """Rooms tools/furnish.py already furnished in this piece: [(x1, y, z1, x2, z2)]."""
    import json
    p = Path(__file__).resolve().parent / 'furnished' / (city + '.json')
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding='utf8')).get(name, [])


def apply(f, ctx):
    pal = f['palette']
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(GD.state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    count = 0
    for pos, k in ctx.placed.items():
        b = by_pos.get(pos)
        if b is not None and 'nbt' in b:
            continue
        if k not in index:
            pal.append(GD.state_compound(k))
            index[k] = len(pal) - 1
        if b is None:
            b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = nb.Int(index[k])
        count += 1
    return count


def dress_piece(path, city, plan, out=None):
    f, t = load_piece(path)
    if dressed(f):
        return None
    ctx = Ctx(f, t, path.stem, city, plan)
    ctx.engine_rooms = furnished_rooms(city, path.stem)
    PL.dress(ctx, path.stem, plan, sys.modules[__name__])
    swap_blocks(ctx, plan)
    t2 = S.T(t.id, t.sx, t.sy, t.sz, 0)
    t2.b = dict(ctx.placed)
    errs = [e for e in S.validate(t2) if 'noctis:' in str(e)]
    for e in errs[:5]:
        print('  INVALID', city, path.stem, e)
    n = apply(f, ctx)
    GD.save(f, out or path)
    return n, ctx.stats


def targets(only):
    out = []
    for city in PL.CITIES:
        if only and city not in only:
            continue
        out.append((city, STRUCT / (city + '.nbt'), 'mono'))
        for p in sorted((STRUCT / 'towns' / city).glob('*.nbt')):
            out.append((city, p, p.stem))
    return out


def main():
    args = sys.argv[1:]
    src = out = None
    if '--src' in args:
        i = args.index('--src')
        src = Path(args[i + 1])
        del args[i:i + 2]
    if '--out' in args:
        i = args.index('--out')
        out = Path(args[i + 1])
        del args[i:i + 2]
    if '--review' in args:
        import city_review
        args.remove('--review')
        city_review.review(args)
        return
    PL.check_ids(sys.modules[__name__])
    PL.check_ids(sys.modules[__name__])
    jobs = []
    for city, path, kind in targets(set(args)):
        if src:
            sp = src / city / (('_mono_' + path.name) if kind == 'mono' else path.name)
            if not sp.exists():
                continue
            dst = None
            if out:
                dst = out / city / (('_mono_' + path.name) if kind == 'mono' else path.name)
                dst.parent.mkdir(parents=True, exist_ok=True)
            jobs.append((sp, city, dst, path.stem))
        else:
            jobs.append((path, city, None, path.stem))
    total = Counter()
    pieces = 0
    from multiprocessing import Pool
    with Pool(min(12, len(jobs) or 1)) as pool:
        for city, name, r in pool.imap_unordered(job, jobs):
            if r is None:
                print(f'{city}/{name:18s} already dressed, skipped')
                continue
            n, stats = r
            total.update(stats)
            pieces += 1
            print(f'{city}/{name:18s} cells={n:<4d} {sum(stats.values()):>4d} pieces  {dict(stats.most_common(4))}', flush=True)
    print(f'city dressing: {pieces} pieces, {sum(total.values())} salon blocks, {len(total)} different')
    if not src and not out:
        import lighting      # every furnished room gets a believable light source where it is still dark (tools/lighting.py)
        lighting.run(args)
        import street_pass   # the last word on street furniture (after the light pass, which it reads; idempotent): tools/street_pass.py
        street_pass.run(args)


def job(a):
    path, city, dst, name = a
    return city, name, dress_piece(path, city, PL.CITIES[city], dst)


if __name__ == '__main__':
    main()
