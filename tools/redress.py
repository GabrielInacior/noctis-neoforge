"""Redress pass: every structure that has rooms gets furniture chosen by what the room is for.

tools/city_dressing.py furnishes the nine faction settlements. This pass covers the rest of the templates
(castles, cathedrals, manors, crypts, lodges, forts, the Gehena mega-cities, the wards and the dungeon
pieces). It loads each NBT, finds its rooms on every floor, decides what each room is from the blocks the
generator already put there (bookshelves make a library, beds a bedchamber, pews a chapel, furnaces a forge,
cell bars a prison, ...) and furnishes it from tools/redress_plans.py with the Salon pieces and the vampire
coffins. Rules every piece obeys:

  - only free floor cells; block entities, jigsaws, doorways and the cells in front of doors stay clear
  - pieces stand with their back to a wall and their front to the room; nothing blocks an access cell
  - a lying coffin needs two free cells in a line and a free cell beside it so a player can stand next to it
  - a piece is never placed where the ceiling is lower than the piece plus one block of headroom
  - at most one piece per nine floor cells in a room (at least three, at most twenty), bookcase rows excepted
  - deterministic: the random stream is seeded with the template name, never with random.random()
  - idempotent: a template that already holds a Salon or coffin block is skipped

    python tools/redress.py                       dress every planned template (skips dressed ones)
    python tools/redress.py vesper_manor ...      only these
    python tools/redress.py --src DIR --out DIR   read pristine files from DIR (flat, by relative name), write to OUT
    python tools/redress.py --audit [names]       list rooms, roles and programmes without writing anything
    python tools/redress.py --review              before/after close-ups into docs/gallery/redress-0.3.png
"""
import re
import sys
import zlib
import random
from collections import Counter, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S  # noqa: E402
import city_dressing as E  # noqa: E402
import redress_plans as RP  # noqa: E402

ROOT = E.ROOT
STRUCT = E.STRUCT
DIRS, OPP = E.DIRS, E.OPP
CEIL = 48           # how far above a floor a roof still makes it a room
FEATURES = [
    ('bed', r'(^|_)bed$|bunk_bed|canopy_bed|fur_pallet|fur_bedroll|monk_cot'),
    ('shelf', r'bookshelf|cobwebbed_shelf|library_wall|_bookcase$'),
    ('lectern', r'lectern'),
    ('pew', r'pew'),
    ('altar', r'altar'),
    ('chest', r'^(chest|trapped_chest|barrel)$|crate|sack_pile'),
    ('forge', r'furnace|anvil|smithing_table|grindstone|forge|crucible|bellows'),
    ('brew', r'brewing_stand|cauldron|alchemist'),
    ('kitchen', r'smoker|campfire|crafting_table|composter|stew|fletching_table|cartography'),
    ('weapon', r'weapon_rack|armor_stand|rifle_rack|armour_stand'),
    ('bars', r'iron_bars|prisoner_cage'),
    ('tomb', r'coffin|crypt_urn|skull|bone_block|ribcage|scattered_bones|bone_pile|sarcophag|mortuary|ossuary'),
    ('table', r'dining|tea_table|(^|_)table$|bone_table'),
    ('banner', r'banner'),
    ('candle', r'candle|candelabra|sconce'),
    ('hay', r'hay_block|straw|bedroll|pelt'),
    ('instrument', r'noteblock|jukebox|piano|harpsichord'),
]


# ------------------------------------------------------------------ analysis
class Deep(E.Ctx):
    """A template whose rooms may be on any floor: standing cells are found at every height and a cell is
    indoors when a roof or ceiling lies within CEIL blocks above it."""

    def __init__(self, f, t, name, city, plan, seed=None):
        self.min_area = plan.get('min_area', 16)
        self.clear = {}
        self.keep = set()
        self.room_count = 0
        self.counting = True
        super().__init__(f, t, name, city, plan)
        self.rnd = random.Random(zlib.crc32((seed or (city + '/' + name)).encode()))

    def carpet(self, x, y, z):
        k = self.key(x, y, z) if (0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz) else None
        n = E.base(k)
        return n.endswith('_carpet') or n in ('snow',)

    def compute_stand(self):
        g = self.surface
        self.stand = {}
        for x in range(self.sx):
            for z in range(self.sz):
                for y in range(1, self.sy - 2):
                    if not self.solid(x, y - 1, z):
                        continue
                    if not ((self.free(x, y, z) or self.carpet(x, y, z)) and self.air(x, y + 1, z)):
                        continue
                    ceil = None
                    for yy in range(y + 2, min(self.sy, y + CEIL)):
                        if self.roofy(x, yy, z):
                            ceil = yy
                            break
                    if ceil is not None:
                        self.stand[(x, y, z)] = 'in'
                        self.clear[(x, y, z)] = ceil - y
                    elif y <= g + 3:
                        self.stand[(x, y, z)] = 'out'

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
            if len(cells) < self.min_area:
                continue
            for part in self.split(cells):
                members = set(part)
                bound = open_sides = 0
                for (x, y, z) in part:
                    for dx, dz in DIRS.values():
                        n = (x + dx, y, z + dz)
                        if n in members or n in self.gaps:
                            continue
                        bound += 1
                        if self.air(n[0], y, n[2]) and self.air(n[0], y + 1, n[2]):
                            open_sides += 1
                if open_sides > 3 and open_sides > .25 * bound:
                    continue          # a porch or balcony under a roof, not a room
                r = E.Room(self, part)
                r.clear = sorted(self.clear.get(c, 9) for c in part)[len(part) // 10]
                r.role = self.classify(r)
                rooms.append(r)
        rooms.sort(key=lambda r: -r.area)
        return rooms

    def split(self, cells):
        """Cut a connected floor into rooms where it narrows (doorways and corridors up to two wide): the cells
        with a full 3 x 3 neighbourhood form cores, every cell joins the nearest core."""
        if len(cells) < 70:
            return [cells] if len(cells) >= self.min_area else []
        members = set(cells)
        core = {c for c in cells if all((c[0] + i, c[1], c[2] + j) in members for i in (-1, 0, 1) for j in (-1, 0, 1))}
        comps, seen = [], set()
        for c in core:
            if c in seen:
                continue
            q = deque([c])
            seen.add(c)
            comp = []
            while q:
                x, y, z = q.popleft()
                comp.append((x, y, z))
                for dx, dz in DIRS.values():
                    n = (x + dx, y, z + dz)
                    if n in core and n not in seen:
                        seen.add(n)
                        q.append(n)
            if len(comp) >= 4:
                comps.append(comp)
        if len(comps) <= 1:
            return [cells]
        owner = {}
        q = deque()
        for i, comp in enumerate(comps):
            for c in comp:
                owner[c] = i
                q.append(c)
        while q:
            x, y, z = q.popleft()
            for dx, dz in DIRS.values():
                n = (x + dx, y, z + dz)
                if n in members and n not in owner:
                    owner[n] = owner[(x, y, z)]
                    q.append(n)
        parts = [[] for _ in comps]
        for c, i in owner.items():
            parts[i].append(c)
        return [p for p in parts if len(p) >= self.min_area]

    def features(self, room):
        pos = set()
        for (x, y, z) in room.cells:
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for dy in range(0, 4):
                        pos.add((x + dx, y + dy, z + dz))
        c = Counter()
        for p in pos:
            k = self.t.b.get(p)
            if k is None:
                continue
            n = E.base(k)
            if n in E.AIR:
                continue
            for name, rx in FEATURES:
                if re.search(rx, n):
                    c[name] += 1
        return c

    def classify(self, room):
        """What the room is for, from the blocks the generator put in and around it."""
        f = self.features(room)
        room.feat = f
        a = room.area
        if f['pew'] >= 6 or f['altar']:
            return 'chapel'
        if f['bars'] >= 8 and f['bed'] < 2:
            return 'prison'
        if f['tomb'] >= 8:
            return 'crypt'
        if f['shelf'] >= 10 or (f['shelf'] >= 5 and f['lectern']):
            return 'library'
        if f['forge'] >= 3:
            return 'forge'
        if f['brew'] >= 2:
            return 'alchemy'
        if f['bed'] >= 4:
            return 'dormitory'
        if f['bed'] >= 1:
            return 'bedroom'
        if f['weapon'] >= 3:
            return 'armoury'
        if f['kitchen'] >= 3 and f['chest'] >= 1:
            return 'kitchen'
        if f['chest'] >= 6:
            return 'store'
        if f['shelf'] >= 3:
            return 'study'
        if f['instrument']:
            return 'music'
        return None

    # ---- placement rules the town engine did not have
    def ok_cell(self, x, y, z, tall=False, need_safe=True):
        if (x, y, z) in self.keep:
            return False
        if not super().ok_cell(x, y, z, tall, need_safe):
            return False
        if (x, y, z) in self.clear and self.clear[(x, y, z)] < (3 if tall else 2):
            return False
        return True

    def put(self, *a, **k):
        super().put(*a, **k)
        if self.counting:
            self.room_count += 1


# ------------------------------------------------------------------ coffins
PERP = {'north': ((1, 0), (-1, 0)), 'south': ((1, 0), (-1, 0)), 'east': ((0, 1), (0, -1)), 'west': ((0, 1), (0, -1))}


def standable(ctx, room, c):
    x, y, z = c
    return (c in room.cells and c not in ctx.lock and c not in ctx.fixed and ctx.free(x, y, z) and ctx.free(x, y + 1, z)
            and ctx.clear.get(c, 99) >= 3 and c not in ctx.keep)


def put_coffin(ctx, x, y, z, bid, d):
    """Foot at (x, y, z), head one cell toward d, as a vanilla bed: facing runs from the foot to the head."""
    dx, dz = DIRS[d]
    ctx.placed[(x, y, z)] = E.block_state(bid, d, part='foot')
    ctx.placed[(x + dx, y, z + dz)] = E.block_state(bid, d, part='head')
    for c in ((x, y, z), (x + dx, y, z + dz)):
        ctx.lock.add(c)
    ctx.stats[bid] += 1
    if ctx.counting:
        ctx.room_count += 1


def place_coffins(ctx, room, bid, n=1, mode='foot_wall', spacing=2):
    """Lying coffins. foot_wall: the foot against a wall and the head toward the room (a bedchamber, a mortuary
    row); free: anywhere with room to walk around. Always two cells in a line plus a free cell beside."""
    cands = []
    for (x, y, z) in room.cells:
        for d, (dx, dz) in DIRS.items():
            f, h = (x, y, z), (x + dx, y, z + dz)
            if h not in room.cells or not (ctx.ok_cell(*f) and ctx.ok_cell(*h)):
                continue
            if mode == 'foot_wall' and not (ctx.solid(x - dx, y, z - dz) and not ctx.free(x - dx, y + 1, z - dz)):
                continue
            if mode == 'free' and room.depth(f) < 2:
                continue
            access = []
            for (px, pz) in PERP[d]:
                for base_ in (f, h):
                    c = (base_[0] + px, y, base_[2] + pz)
                    if standable(ctx, room, c):
                        access.append(c)
            beyond = (x + 2 * dx, y, z + 2 * dz)
            if mode == 'foot_wall' and not (standable(ctx, room, beyond) or access):
                continue
            if not access:
                continue
            line = (d, x if d in ('east', 'west') else z) if mode == 'foot_wall' else None
            cands.append((ctx.rnd.random(), x, y, z, d, access, line))
    if not cands:
        return 0
    if mode == 'foot_wall':
        # rows: group by wall line and take the longest, then the rest
        groups = {}
        for c in cands:
            groups.setdefault((c[4], c[1] if c[4] in ('east', 'west') else c[3]), []).append(c)
        order = sorted(groups.values(), key=lambda g: (-len(g), g[0][0]))
        cands = [c for g in order for c in sorted(g, key=lambda c: (c[3] if c[4] in ('east', 'west') else c[1]))]
    else:
        cands.sort()
    chosen = []
    for _, x, y, z, d, access, line in cands:
        if len(chosen) >= n:
            break
        dx, dz = DIRS[d]
        cells = [(x, z), (x + dx, z + dz)]
        if any(max(abs(a - b), abs(c - e)) < spacing for (a, c) in cells for (b, e) in chosen):
            continue
        acc = [a for a in access if a not in ctx.lock]
        if not acc or not (ctx.ok_cell(x, y, z) and ctx.ok_cell(x + dx, y, z + dz)):
            continue
        # a coffin may share its access cell with its neighbour, never lose it
        put_coffin(ctx, x, y, z, bid, d)
        ctx.keep.add(acc[0])
        chosen += cells
    return len(chosen) // 2


def place_niche(ctx, room, bid, n=2, spacing=2):
    """Tall pieces in wall niches: a cell walled on three sides with the room in front; else against a wall."""
    cands = []
    for c in room.cells:
        x, y, z = c
        if not ctx.ok_cell(x, y, z, True):
            continue
        for d, (dx, dz) in DIRS.items():
            f = OPP[d]
            if not (ctx.solid(x + dx, y, z + dz) and not ctx.free(x + dx, y + 1, z + dz)):
                continue
            if not ctx.front_clear(x, y, z, f, 2):
                continue
            sides = sum(1 for (px, pz) in PERP[d] if ctx.solid(x + px, y, z + pz) and not ctx.free(x + px, y + 1, z + pz))
            cands.append((-sides, ctx.rnd.random(), x, y, z, f))
    cands.sort()
    done, chosen = 0, []
    for _, _, x, y, z, f in cands:
        if done >= n:
            break
        if any(max(abs(x - a), abs(z - c)) < spacing for a, c in chosen) or not ctx.ok_cell(x, y, z, True):
            continue
        ctx.put(x, y, z, bid, f)
        chosen.append((x, z))
        done += 1
    return done


# ------------------------------------------------------------------ interpreter
def cap_of(room):
    return max(3, min(20, room.area // 9))


def fmt(plan, s):
    return s.replace('{s}', plan['style']).replace('{c}', plan.get('coffin', 'pine'))


def run_room(ctx, room, ops, plan):
    ctx.room_count = 0
    cap = cap_of(room)
    m = 1.0 if room.area < 80 else min(2.2, room.area / 80)
    for op in ops:
        kind = op[0]
        if kind in ('rug', 'runner'):
            ctx.counting = False
            (E.place_rug(ctx, room, plan['style']) if kind == 'rug' else E.place_runner(ctx, room, fmt(plan, op[1]), op[2]))
            ctx.counting = True
            continue
        if kind == 'run':
            ctx.counting = False
            E.place_run(ctx, room, fmt(plan, op[1]), op[2])
            ctx.counting = True
            continue
        if '{c}' in op[1] and not plan.get('coffin'):
            continue
        n = op[2]
        n = max(1, round(n * m)) if n > 0 else 0
        n = min(n, max(0, cap - ctx.room_count))
        if n <= 0:
            continue
        bid = fmt(plan, op[1])
        if kind == 'wall':
            E.place_wall(ctx, room, bid, n, op[3])
        elif kind == 'free':
            E.place_free(ctx, room, bid, n, near=op[3])
        elif kind == 'hang':
            E.place_hang(ctx, room, bid, n)
        elif kind == 'coffin':
            place_coffins(ctx, room, bid, n, op[3] if len(op) > 3 else 'foot_wall')
        elif kind == 'niche':
            place_niche(ctx, room, bid, n)


def programme_for(plan, room, rank):
    role = room.role
    progs = plan['roles']
    if role in progs:
        return role, progs[role]
    d = plan.get('default') or []
    if not d:
        return None, []
    return d[rank % len(d)], progs.get(d[rank % len(d)], [])


def level_of(ctx, room):
    """under: below the street; ground: on it; upper: the floors above."""
    d = room.y - ctx.surface
    return 'under' if d < -2 else 'ground' if d <= 3 else 'upper'


def dress_ctx(ctx, plan):
    """Run the plan; returns [(room, role, programme_name)] for the audit and the review.
    A room whose blocks say what it is gets that programme. A bare room takes the next programme of its level
    (under the street, on it, above it), the biggest first, so the ground floor holds the public rooms and the
    upper floors the private ones; bare rooms under 24 floor cells are left empty."""
    log = []
    rooms = sorted(ctx.rooms, key=lambda r: -r.area)[:plan.get('max_rooms', 60)]
    count = Counter()
    for room in rooms:
        role = room.role if room.role not in plan.get('ban', ()) else None
        name = role if role in plan['roles'] else None
        lv = level_of(ctx, room)
        if name is None and room.area >= 24:
            lst = plan.get(lv) or plan.get('default') or []
            if lst:
                name = lst[count[lv] % len(lst)]
                count[lv] += 1
        ops = plan['roles'].get(name, [])
        room.programme = name
        log.append((room, role, name))
        if ops:
            run_room(ctx, room, ops, plan)
    if plan.get('outdoor'):
        E.PL.run_outdoor(E, ctx, plan['outdoor'])
    if plan.get('swap', True):
        E.swap_blocks(ctx, plan)
    return log


def dress_file(path, key, plan, out=None, audit=False):
    f, t = E.GD.load(path, path.stem)
    if E.dressed(f):
        return None
    ctx = Deep(f, t, path.stem, key, plan)
    log = dress_ctx(ctx, plan)
    if audit:
        return ctx, log
    t2 = S.T(t.id, t.sx, t.sy, t.sz, 0)
    t2.b = dict(ctx.placed)
    errs = [e for e in S.validate(t2) if 'noctis:' in str(e)]
    for e in errs[:5]:
        print('  INVALID', key, e)
    n = E.apply(f, ctx)
    E.GD.save(f, out or path)
    return n, ctx.stats


def jobs(only):
    out = []
    for key, (rel, plan) in RP.plans().items():
        if only and key not in only and rel not in only:
            continue
        p = STRUCT / rel
        if p.exists():
            out.append((p, key, plan, rel))
    return out


def job(a):
    p, key, plan, rel, src, out, audit = a
    path = Path(src) / rel if src else p
    if not path.exists():
        return key, rel, None
    dst = None
    if out:
        dst = Path(out) / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
    r = dress_file(path, key, plan, dst, audit)
    if audit and r:
        ctx, log = r
        return key, rel, [(rm.area, rm.y, rm.clear, role, name, dict(rm.feat.most_common(4))) for rm, role, name in log]
    return key, rel, r


def main():
    args = sys.argv[1:]
    if '--review' in args:
        import redress_review
        args.remove('--review')
        src = None
        if '--src' in args:
            i = args.index('--src')
            src = args[i + 1]
            del args[i:i + 2]
        redress_review.review(args, src)
        return
    src = out = None
    for flag in ('--src', '--out'):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            del args[i:i + 2]
            if flag == '--src':
                src = v
            else:
                out = v
    audit = '--audit' in args
    if audit:
        args.remove('--audit')
    RP.check_ids(E)
    work = [(p, key, plan, rel, src, out, audit) for p, key, plan, rel in jobs(set(args))]
    from multiprocessing import Pool
    total = Counter()
    pieces = 0
    with Pool(min(12, len(work) or 1)) as pool:
        for key, rel, r in pool.imap_unordered(job, work):
            if r is None:
                print(f'{rel:40s} already dressed or missing, skipped')
                continue
            if audit:
                print(f'{rel}')
                for row in r:
                    print('   area=%-4d y=%-3d clear=%-2d role=%-10s programme=%-10s %s' % row)
                continue
            n, stats = r
            total.update(stats)
            pieces += 1
            print(f'{rel:40s} cells={n:<4d} {sum(stats.values()):>4d} pieces  {dict(stats.most_common(4))}', flush=True)
    if not audit:
        print(f'redress: {pieces} templates, {sum(total.values())} pieces, {len(total)} different')


if __name__ == '__main__':
    main()
