"""Furnishing engine for the faction settlements: rooms are READ from the finished shell, then furnished by rules.

tools/towns.py builds the architecture (walls, windows, doors, stairs); this module decides what stands inside.
A Room is a rectangle of floor at a given level. When it is created it reads the blocks already there:

  - which cells are free floor (supported, air above), which carry something already;
  - for every cell on the rim, what lies behind it: wall, window (a tall piece must never stand in front of
    one), door or doorway (its inside cells are reserved so a door can never be blocked), low wall, object;
  - ladders and stairs, with the cells a player needs to step on and off them.

Every piece is then placed by a rule (against a wall, in a corner, around a table, under the light, at the
foot of a bed...) and validated before it is written: the cells must be free, supported and not reserved, the
piece must have an open access cell, and the walkable floor that remains must still connect every door, every
ladder and every access cell (a flood fill). A piece that cannot be placed legally is skipped, never forced.

Purposes (what a room is for) are recipes over those rules: bedroom, living room, dining room, kitchen, study,
nursery, storeroom, attic, workshop, shop floor, armoury, chapel nook, hall, barracks and so on. Ranks 1..5 give
poor houses plain pieces (bunks, benches, barrels) and rich ones fine pieces (canopy beds, mirrors, pianos,
clocks, tea tables). Every faction furnishes from its own kit (Kit): Vesper velvet and clockwork, Frostfang
pelts and hearths, Dawnwatch bunks and racks, Thorn roses, Pale ivory and mirrors, Cinder forges, Ashen
trophies, Penitent cots and candles, Bjornheim carved wood.

All random choices use the view's seeded generator (v.r), so two houses of one type differ in layout but never
in rule validity. Coordinates are the view's local ones; the View rotates everything on the way out.
"""
import re
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as SK  # noqa: E402
from structures import n, st, prop, stairs, candle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
LEFT = {'north': 'west', 'west': 'south', 'south': 'east', 'east': 'north'}
RIGHT = {v: k for k, v in LEFT.items()}
AIR = {'air', 'cave_air', 'void_air', 'structure_void'}
PLANTS = re.compile(r'(short_grass|tall_grass|fern|dandelion|poppy|flower|rose|tulip|daisy|bluet|lily|allium|orchid|sapling|bush|crop|'
                    r'mushroom|fungus|roots|sprouts|dead_bush|lichen|bloom|thistle|reed|sage|bramble|garlic|candle_|moss_carpet|petals|snow$)')
WALKABLE = re.compile(r'(_carpet|_rug|rug_center|rug_edge|rug_corner|_runner|runner$|fur_rug|pressure_plate|_button$|cobweb|string)')
WINDOW = re.compile(r'(pane|glass|iron_bars|stained|window|lattice)')
DOOR = re.compile(r'(_door$|_gate$)')
UNSUPPORTED = re.compile(r'(^lava( |$)|^water( |$)|carpet|rug|pane|bars|ladder|rail|lantern|torch|candle|trapdoor|button|plate|slab\|type=top|fence$|wall$|_wall$|chain|vine|banner|sign|sconce)')
SALON_JAVA = ROOT / 'src/main/java/br/noctis/SalonPieces.java'

_kinds = {}
LOG = []   # (room, role, why) of pieces that could not be placed, for the reports
ROOMS = []   # every Room created while DEBUG is on, for the review tools
DEBUG = False


def kinds():
    """Salon piece id -> PROP | LIT | TALL | TALL_LIT (read from the generated catalogue)."""
    if not _kinds:
        for m in re.finditer(r'Salon\.add\("(\w+)", Salon\.Kind\.(\w+)', SALON_JAVA.read_text(encoding='utf-8')):
            _kinds[m.group(1)] = m.group(2)
        for s_ in ('pine', 'vesper', 'strigoi', 'lilin', 'draugr'):
            _kinds[s_ + '_standing_coffin'] = 'TALL_COFFIN'
    return _kinds


def base(k):
    if k is None:
        return 'air'
    nm = k.split('|')[0]
    return nm.split(':', 1)[1] if ':' in nm else nm


_solid_cache = {}


def solid(k):
    """A full opaque cube: a wall something can stand against."""
    if k is None:
        return False
    r = _solid_cache.get(k)
    if r is None:
        b = base(k)
        r = b not in AIR and not WINDOW.search(b) and SK.full_cube(k)
        _solid_cache[k] = r
    return r


def has(name):
    return bool(SK.A.blockstate('noctis:' + name))


def piece(name, facing='north', lit=True, upper=False):
    """State string of a Noctis prop with exactly the properties it has (half for tall pieces, lit for lit ones)."""
    kd = kinds().get(name, 'PROP')
    p = {'facing': facing}
    if kd.startswith('TALL'):
        p['half'] = 'upper' if upper else 'lower'
    if kd.endswith('LIT') or kd == 'LIT':
        p['lit'] = 'true' if lit else 'false'
    if 'COFFIN' in kd:
        p['occupied'] = 'false'
    return n(name) + '|' + ','.join(f'{k}={v}' for k, v in sorted(p.items()))


def tall(name):
    return kinds().get(name, 'PROP').startswith('TALL')


# ================================================================ the faction kits
FAMILY = {'vesper': 'vesper', 'vesper_castle': 'vesper', 'frostfang': 'frost', 'frostfang_hold': 'frost', 'dawn': 'dawn', 'dawn_citadel': 'dawn',
          'hunters_keep': 'dawn', 'thorns': 'thorn', 'pale': 'pale', 'cinder': 'cinder', 'ashen': 'ashen', 'penitent': 'penitent', 'bjornheim': 'bjorn'}
# the Salon prefix of the common pieces (bookcase, library wall, carpet, street lamp, stall) of each family
PREFIX = {'vesper': 'vesper', 'frost': 'frost', 'dawn': 'dawn', 'thorn': 'thorn', 'pale': 'pale', 'cinder': 'cinder', 'ashen': 'ashen',
          'penitent': 'penitent', 'bjorn': 'frost'}


class Kit:
    """The furniture of one style, by role. Every method returns the list of (dy, state) a piece is made of for a facing
    (the direction its front looks, into the room), or None when the family has no such piece."""

    def __init__(s, S):
        s.S = S
        s.family = FAMILY.get(S.id, 'vesper')
        s.pre = PREFIX[s.family]
        s.vesperline = s.family in ('vesper', 'thorn', 'pale', 'cinder')

    # -- plumbing
    def _one(s, name, f='north', lit=True):
        if not has(name):
            return None
        return [(0, piece(name, f, lit))] + ([(1, piece(name, f, lit, True))] if tall(name) else [])

    def first(s, *names, f='north', lit=True):
        for nm in names:
            r = s._one(nm, f, lit)
            if r:
                return r
        return None

    def deco(s, role, f='north'):
        """A piece of the style's decor family (vesper_desk, frost_hutch, dawn_trunk...), then the generic fallbacks."""
        return s.first(s.S.deco + '_' + role, 'vesper_' + role, 'frost_' + role, f=f)

    @staticmethod
    def vanilla(state):
        return [(0, state)]

    # -- seating and tables
    def chair(s, f):
        return [(0, prop(s.S.chair, f))]

    def armchair(s, f):
        return s.first(s.S.deco + '_armchair', 'vesper_armchair', f=f) or s.chair(f)

    def bench(s, f):
        if s.family == 'bjorn' and has('bjorn_settle'):
            return [(0, piece('bjorn_settle', f))]
        if s.family in ('frost', 'ashen', 'bjorn'):
            return [(0, prop('log_bench', f))]
        return s.first(s.S.deco + '_settle', 'vesper_settle', f=f)

    def stool(s, f):
        return s.bench(f) if s.family in ('frost', 'ashen', 'bjorn') else s.chair(f)

    def table_state(s, f='north'):
        t = s.S.table
        if 'dining_table' in t:
            return n('dining_table') + '|facing=' + f
        return t

    def desk(s, f):
        return s.first('bjorn_desk', f=f) if s.family == 'bjorn' and has('bjorn_desk') else s.first(s.S.deco + '_desk', 'vesper_desk', f=f)

    def tea(s, f):
        return s.first('vesper_tea_table', f=f) if s.vesperline else None

    # -- storage
    def trunk(s, f):
        return s.first('bjorn_trunk' if s.family == 'bjorn' else s.S.deco + '_trunk', 'vesper_trunk', f=f)

    def hutch(s, f):
        return s.first('bjorn_hutch' if s.family == 'bjorn' else s.S.deco + '_hutch', 'vesper_hutch', f=f)

    def wardrobe(s, f):
        return s.first('vesper_wardrobe', f=f) if s.vesperline else (s.hutch(f))

    def barrel(s, f='up'):
        return [(0, st('barrel', facing='up'))]

    def crate(s, f='north'):
        return s.first('street_crate_stack', f=f)

    def sacks(s, f='north'):
        return s.first('street_sack_pile', f=f)

    def bookcase(s, f):
        return s.first(s.pre + '_bookcase', 'vesper_bookcase', f=f)

    def shelf_low(s, f):
        return s.hutch(f)

    # -- decor
    def clock(s, f):
        return s.first('pale_ivory_clock' if s.family == 'pale' else 'vesper_grandfather_clock', f=f) if s.vesperline else None

    def mirror(s, f):
        if s.family == 'pale':
            return s.first('pale_wall_mirror', f=f)
        return s.first('vesper_standing_mirror', f=f) if s.vesperline else None

    def vanity(s, f):
        return [(0, prop('vanity_mirror', f))] if s.vesperline and has('vanity_mirror') else None

    def candelabra(s):
        return [(0, s.S.candelabra)] if s.S.candelabra else None

    def lantern_floor(s, f='north'):
        return [(0, s.S.lan(f))]

    def bed(s, rank):
        """('bed', color) vanilla two-cell bed; ('one', states) a single-cell bed piece."""
        f = s.family
        if f == 'frost' and rank <= 2:
            return ('one', s.first('frost_fur_pallet'))
        if f == 'ashen':
            return ('one', s.first('ashen_fur_bedroll')) if rank <= 3 else ('bed', s.S.bed)
        if f == 'penitent' and rank <= 3:
            return ('one', s.first('penitent_monk_cot'))
        if f == 'dawn' and rank <= 1:
            return ('one', s.first('dawn_bunk_bed'))
        if f in ('vesper', 'thorn', 'pale') and rank >= 4 and has('vesper_canopy_bed'):
            return ('one', s.first('vesper_canopy_bed'))
        return ('bed', s.S.bed)


def kit_of(S):
    k = getattr(S, '_kit', None)
    if k is None:
        k = S._kit = Kit(S)
    return k


# ================================================================ the room
# Rooms furnished here are written next to the structures (tools/furnished/<settlement>.json) so the later passes (city_dressing) leave them alone.
REGISTRY = {}   # root template id -> [(x1, y, z1, x2, z2)] in template coordinates


def root_of(v):
    """The template a (possibly nested) View draws into, and a function mapping view coordinates to its coordinates."""
    chain = []
    while hasattr(v, 'g') and hasattr(v, 't') and v.t is not v:
        chain.append(v)
        v = v.t
        if not hasattr(v, 'g') or not hasattr(v, 'rot'):
            break
    return v, chain


def register(v, x1, z1, x2, z2, y):
    root, chain = root_of(v)
    pts = []
    for (x, z) in ((x1, z1), (x2, z2)):
        p = (x, y, z)
        for w in chain:
            p = w.g(*p)
        pts.append(p)
    (ax, ay, az), (bx, _, bz) = pts
    REGISTRY.setdefault(root.id, []).append((min(ax, bx), ay, min(az, bz), max(ax, bx), max(az, bz)))


def dump(sid, pieces, roads=(), kerbs=()):
    """Write the registered rooms of a settlement. pieces: {template id: stem used by the structure file}. roads: block names of its
    carriageways (the audit tells a street from a kerb by them)."""
    import json
    out = {'_road': sorted(roads), '_kerb': sorted(kerbs)}
    for tid, stem in pieces.items():
        if tid in REGISTRY:
            out[stem] = REGISTRY[tid]
    d = Path(__file__).resolve().parent / 'furnished'
    d.mkdir(exist_ok=True)
    (d / (sid + '.json')).write_text(json.dumps(out, separators=(',', ':')), encoding='utf8')


class Room:
    """A rectangle of floor read from the shell, with placement rules. y is the furniture level (the floor block is at y - 1)."""

    def __init__(s, v, S, x1, z1, x2, z2, y, purpose='room', rank=2, loot=None, name=''):
        s.v, s.S, s.kit = v, S, kit_of(S)
        s.x1, s.z1, s.x2, s.z2, s.y = x1, z1, x2, z2, y
        s.purpose, s.rank, s.loot_table, s.name = purpose, rank, loot, name or purpose
        s.r = v.r
        s.cells = [(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)]
        s.cellset = set(s.cells)
        s.used = {}                # cell -> what stands there (our pieces)
        s.hard = set()             # cells nothing may stand on (door paths, stair landings)
        s.soft = set()             # cells only walkable decor (rugs) may cover (beside door paths)
        s.targets = []             # sets of cells of which at least one must stay reachable
        s.sources = []             # cells a player enters the room by
        s.exits = []               # (cell, dir, kind) openings in the rim
        s.wallk = {}               # (cell, dir) -> wall | window | low | door | open | obj
        s.placed = []              # (role, [cells])
        s.facing = {}              # cell -> facing of the piece standing there
        s.centre_override = None
        s.scan()
        register(v, x1, z1, x2, z2, y)
        if DEBUG:
            ROOMS.append(s)

    # ---- reading the shell
    def get(s, x, y, z):
        return s.v.b.get((x, y, z))

    def scan(s):
        v, y = s.v, s.y
        s.ground, s.lowfree, s.highfree, s.head, s.static = {}, {}, {}, {}, set()
        for c in s.cells:
            x, z = c
            k0, k1, kb = s.get(x, y, z), s.get(x, y + 1, z), s.get(x, y - 1, z)
            s.ground[c] = kb is not None and base(kb) not in AIR and not UNSUPPORTED.search(kb.replace('|', ' |'))
            if kb is not None and base(kb).endswith('_slab') or (kb and base(kb).endswith('_stairs')):
                s.ground[c] = True
            s.lowfree[c] = base(k0) in AIR or bool(WALKABLE.search(base(k0))) or bool(PLANTS.search(base(k0)))
            s.highfree[c] = base(k1) in AIR
            h = 0
            while h < 12 and base(s.get(x, y + h, z)) in AIR:
                h += 1
            s.head[c] = h
            if not s.lowfree[c]:
                s.static.add(c)
        for c in s.cells:
            x, z = c
            for d, (dx, dz) in DIRS.items():
                nb = (x + dx, z + dz)
                if nb in s.cellset:
                    s.wallk[(c, d)] = 'in'
                    continue
                b0, b1, b2 = s.get(nb[0], y, nb[1]), s.get(nb[0], y + 1, nb[1]), s.get(nb[0], y + 2, nb[1])
                n0, n1, n2 = base(b0), base(b1), base(b2)
                if DOOR.search(n0) or DOOR.search(n1):
                    kd = 'door'
                elif n0 in AIR and n1 in AIR:
                    kd = 'open'
                elif solid(b0):
                    if WINDOW.search(n1) or WINDOW.search(n2):
                        kd = 'window'
                    elif solid(b1) and (solid(b2) or n2 in AIR):
                        kd = 'wall'
                    elif n1 in AIR:
                        kd = 'low'
                    else:
                        kd = 'wall'
                elif WINDOW.search(n0):
                    kd = 'window'
                else:
                    kd = 'obj'
                s.wallk[(c, d)] = kd
                if kd in ('door', 'open'):
                    s.exits.append((c, d, kd))
        for c, d, kd in s.exits:
            f = OPP[d]
            fx, fz = DIRS[f]
            c1 = (c[0] + fx, c[1] + fz)
            s.hard.add(c)
            if c1 in s.cellset:
                s.hard.add(c1)
            px, pz = DIRS[LEFT[d]]
            for cc in (c, c1):
                for sg in (1, -1):
                    side = (cc[0] + px * sg, cc[1] + pz * sg)
                    if side in s.cellset:
                        s.soft.add(side)
            s.sources.append(c)
        # ladders and stairs in or beside the room keep their access cells free
        for c in s.cells:
            for dy in (0, 1):
                k = s.get(c[0], y + dy, c[1])
                if k and base(k) == 'ladder':
                    f = dict(kv.split('=') for kv in k.split('|')[1].split(',')).get('facing', 'south') if '|' in k else 'south'
                    fx, fz = DIRS[f]
                    s.hard.add(c)
                    front = (c[0] + fx, c[1] + fz)
                    if front in s.cellset:
                        s.hard.add(front)
                        s.sources.append(front)
                    for dd in DIRS.values():
                        side = (c[0] + dd[0], c[1] + dd[1])
                        if side in s.cellset:
                            s.soft.add(side)
        s.blocked_static = {c for c in s.cells if c in s.static}

    def reserve(s, cells, hard=True):
        for c in cells:
            if c in s.cellset:
                (s.hard if hard else s.soft).add(c)

    def add_source(s, c):
        s.sources.append(c)

    # ---- queries
    def inside(s, c):
        return c in s.cellset

    def free1(s, c):
        if not (c in s.cellset and s.ground.get(c) and s.lowfree.get(c) and c not in s.used and c not in s.hard):
            return False
        # another Room (a trade corner in a hall, a gallery over a nave) may have built here since this one was read
        k0 = s.get(c[0], s.y, c[1])
        return k0 is None or base(k0) in AIR or bool(WALKABLE.search(base(k0))) or bool(PLANTS.search(base(k0)))

    def free(s, c, h=1, soft_ok=False):
        if not s.free1(c):
            return False
        if not soft_ok and c in s.soft:
            return False
        if h >= 2 and not (s.highfree[c] and s.head[c] >= h and base(s.get(c[0], s.y + 1, c[1])) in AIR):
            return False
        return True

    def walk(s, c):
        return c in s.cellset and s.ground.get(c) and s.lowfree.get(c) and s.highfree.get(c) and c not in s.used

    def sides(s, c, kinds_=('wall',)):
        return [d for d in DIRS if s.wallk.get((c, d)) in kinds_]

    def centre(s):
        if s.centre_override:
            return s.centre_override
        fr = [c for c in s.cells if s.ground.get(c) and s.lowfree.get(c)]
        if not fr:
            return ((s.x1 + s.x2) / 2, (s.z1 + s.z2) / 2)
        return (sum(c[0] for c in fr) / len(fr), sum(c[1] for c in fr) / len(fr))

    def door_dist(s, c):
        if not s.exits:
            return 9
        return min(abs(c[0] - e[0][0]) + abs(c[1] - e[0][1]) for e in s.exits)

    def step(s, c, d, k=1):
        return (c[0] + DIRS[d][0] * k, c[1] + DIRS[d][1] * k)

    # ---- connectivity
    def reach_ok(s, extra=(), targets=()):
        extra = set(extra)
        srcs = [c for c in s.sources if s.walk(c) or c in extra]
        if not s.sources:
            return True
        start = next((c for c in s.sources if s.walk(c) and c not in extra), None)
        if start is None:
            return False
        seen = {start}
        q = deque([start])
        while q:
            c = q.popleft()
            for dx, dz in DIRS.values():
                nb = (c[0] + dx, c[1] + dz)
                if nb in seen or nb in extra or not s.walk(nb):
                    continue
                seen.add(nb)
                q.append(nb)
        for c in s.sources:
            if s.walk(c) and c not in extra and c not in seen:
                return False
        for t in list(s.targets) + list(targets):
            if t and not (t & seen):
                return False
        return True

    def neighbours(s, cells):
        out = set()
        for c in cells:
            for dx, dz in DIRS.values():
                nb = (c[0] + dx, c[1] + dz)
                if nb in s.cellset and nb not in cells:
                    out.add(nb)
        return out

    # ---- writing
    def put_cells(s, role, parts, block=True, access=True, loot=None):
        """parts: [(cell, [(dy, state), ...])]. Writes them and marks the cells used."""
        cells = [c for c, _ in parts]
        for c, states in parts:
            for dy, state in states:
                s.v.put(c[0], s.y + dy, c[1], state)
            if block:
                s.used[c] = role
        if access and block:
            nb = {c for c in s.neighbours(set(cells)) if s.walk(c) or c in s.sources}
            if nb:
                s.targets.append(nb)
        s.placed.append((role, cells))
        return cells

    def commit_ok(s, cells, access=True):
        """Would the walkable floor still connect everything if these cells were taken?"""
        tg = []
        if access:
            nb = {c for c in s.neighbours(set(cells)) if s.walk(c) and c not in cells}
            if not nb and s.sources:
                return False
            tg = [nb]
        return s.reach_ok(extra=cells, targets=tg)

    # ---- generic wall placement
    def wall_piece(s, role, make, n_=1, h=1, mode='any', window=None, front=1, near=None, far=None, prefer=None, avoid=(), corner=0.0,
                   soft_ok=False, gap=0, walls=('wall',), access=True, score=None):
        """Put make(facing) against a wall: back to the wall, front into the room, with `front` free cells before it.
        mode: any | mid (middle of its wall) | corner. window: may it stand before a window (default: only low pieces).
        near / far: a cell to be close to / far from. prefer: wall directions that score better. Returns the cells placed."""
        if window is None:
            window = h == 1
        made = []
        wk = tuple(walls) + (('window',) if window else ())
        if window and 'low' not in wk:
            wk = wk + ('low',) if h == 1 else wk
        for _ in range(n_):
            cands = []
            for c in s.cells:
                if not s.free(c, h, soft_ok):
                    continue
                for d in DIRS:
                    if s.wallk.get((c, d)) not in wk:
                        continue
                    f = OPP[d]
                    fr = [s.step(c, f, i) for i in range(1, front + 1)]
                    if not all(s.walk(x) and x not in s.hard or (x in s.cellset and s.walk(x)) for x in fr):
                        continue
                    if any(not s.walk(x) for x in fr):
                        continue
                    if gap and any(abs(c[0] - m[0]) + abs(c[1] - m[1]) <= gap for m in made):
                        continue
                    sc = s.r.random() * .6
                    cx, cz = s.centre()
                    if mode == 'mid':
                        along = c[0] if d in ('north', 'south') else c[1]
                        mid = (s.x1 + s.x2) / 2 if d in ('north', 'south') else (s.z1 + s.z2) / 2
                        sc += abs(along - mid)
                    if mode == 'corner':
                        sc += 0 if len([k for k in DIRS if s.wallk.get((c, k)) in ('wall', 'window')]) >= 2 else 50
                    sc -= corner * (len([k for k in DIRS if s.wallk.get((c, k)) in ('wall',)]) - 1)
                    if near:
                        sc += (abs(c[0] - near[0]) + abs(c[1] - near[1])) * 1.2
                    if far:
                        sc -= (abs(c[0] - far[0]) + abs(c[1] - far[1])) * 1.2
                    if prefer and d in prefer:
                        sc -= 4
                    if d in avoid:
                        sc += 30
                    if score:
                        sc += score(c, f)
                    cands.append((sc, c, f))
            cands.sort(key=lambda t: t[0])
            done = False
            if not cands:
                LOG.append((s.name, role, 'no candidate'))
            for sc, c, f in cands:
                if sc >= 1e5:
                    break                      # a hard veto from the caller's score
                states = make(f)
                if not states:
                    return made
                if not s.commit_ok([c], access):
                    continue
                s.put_cells(role, [(c, states)], access=access)
                s.facing[c] = f
                made.append(c)
                done = True
                break
            if not done:
                if cands:
                    LOG.append((s.name, role, f'{len(cands)} candidates, none connected'))
                break
        return made

    def wall_run(s, role, make, n_=3, h=1, window=False, walls=('wall',), front=1, align=None, min_len=2, face_door=False):
        """A row of up to n_ pieces side by side along the longest clear wall (bookcases, kitchen counters, racks)."""
        best = None
        for d in DIRS:
            f = OPP[d]
            ax = (1, 0) if d in ('north', 'south') else (0, 1)
            lines = {}
            for c in s.cells:
                if not s.free(c, h):
                    continue
                kd = s.wallk.get((c, d))
                if kd not in walls and not (window and kd in ('window', 'low')):
                    continue
                if not all(s.walk(s.step(c, f, i)) for i in range(1, front + 1)):
                    continue
                key = c[1] if ax == (1, 0) else c[0]
                lines.setdefault(key, []).append(c[0] if ax == (1, 0) else c[1])
            for key, us in lines.items():
                us.sort()
                run = []
                for u in us + [10 ** 6]:
                    if run and u == run[-1] + 1:
                        run.append(u)
                        continue
                    if run and len(run) >= min_len:
                        score = len(run) + s.r.random() * .5
                        if align and d in align:
                            score += 1.5
                        if best is None or score > best[0]:
                            best = (score, d, key, run[:])
                    run = [u]
        if not best:
            return []
        _, d, key, run = best
        f = OPP[d]
        take = min(n_, len(run))
        off = (len(run) - take) // 2 if s.r.random() < .5 else 0
        run = run[off:off + take]
        cells = [((u, key) if d in ('north', 'south') else (key, u)) for u in run]
        # never leave a pocket: try the whole run, then shorter ones
        while cells and not s.commit_ok(cells, access=True):
            cells = cells[:-1]
        if len(cells) < min_len and min_len > 1:
            return []
        makes = make if isinstance(make, (list, tuple)) else None
        s.put_cells(role, [(c, (makes[i % len(makes)] if makes else make)(f)) for i, c in enumerate(cells)])
        for c in cells:
            s.facing[c] = f
        return cells

    # ---- standing pieces
    def free_piece(s, role, make, near=None, depth=1, access=True, h=1, face=None):
        """A piece standing on its own on the floor (anvil, tea table, planter) near a cell, not touching a wall when depth >= 1."""
        cx, cz = near or s.centre()
        cands = []
        for c in s.cells:
            if not s.free(c, h):
                continue
            touching = sum(1 for d in DIRS if s.wallk.get((c, d)) in ('wall', 'window'))
            if depth and touching:
                continue
            cands.append((abs(c[0] - cx) + abs(c[1] - cz) + s.r.random() * .8, c))
        cands.sort(key=lambda t: t[0])
        for _, c in cands:
            if not s.commit_ok([c], access):
                continue
            f = face or s.r.choice(list(DIRS))
            states = make(f)
            if not states:
                return None
            s.put_cells(role, [(c, states)], access=access)
            s.facing[c] = f
            return c
        return None

    # ---- table with chairs
    def table_set(s, role='table', length=2, seats=4, near=None, axis=None, top=None, chair=None, ends=True, wallside=False, rug=None):
        """A table of `length` cells along an axis with chairs on its long sides (and the ends), standing in the free floor with
        walking space around. top: optional piece on the middle of the table (a candle). Returns (table cells, chair cells)."""
        cx, cz = near or s.centre()
        cands = []
        for ax in ((axis,) if axis else ('x', 'z')):
            for c in s.cells:
                tc = [(c[0] + i, c[1]) if ax == 'x' else (c[0], c[1] + i) for i in range(length)]
                if not all(s.free(t, 1) for t in tc):
                    continue
                cf, cb = ('north', 'south') if ax == 'x' else ('west', 'east')
                chairs = []
                for t in tc:
                    for side in (cf, cb):
                        cc = s.step(t, side)
                        if s.free(cc, 1):
                            chairs.append((cc, OPP[side]))
                if ends:
                    for end, off in ((OPP['east'] if ax == 'x' else OPP['south'], -1), ('east' if ax == 'x' else 'south', length)):
                        e = (tc[0][0] + off, tc[0][1]) if ax == 'x' else (tc[0][0], tc[0][1] + off)
                        if s.free(e, 1):
                            chairs.append((e, 'east' if (ax == 'x' and off == -1) else 'west' if ax == 'x' else 'south' if off == -1 else 'north'))
                if len(chairs) < min(seats, 2):
                    continue
                mid = ((tc[0][0] + tc[-1][0]) / 2, (tc[0][1] + tc[-1][1]) / 2)
                # margin: no table cell touches a wall (a table pushed to a wall cannot be sat at on that side)
                touching = sum(1 for t in tc for d in DIRS if s.wallk.get((t, d)) in ('wall', 'window'))
                sc = abs(mid[0] - cx) + abs(mid[1] - cz) + touching * 1.5 - min(len(chairs), seats) * 1.2 + s.r.random() * .8
                cands.append((sc, tc, chairs, ax))
        cands.sort(key=lambda t: t[0])
        for sc, tc, chairs, ax in cands:
            # pick the chairs: balanced on both sides first
            s.r.shuffle(chairs)
            chairs.sort(key=lambda t: (t[1] in ('east', 'west') and ax == 'x') or (t[1] in ('north', 'south') and ax == 'z'))
            chosen = chairs[:seats]
            cells = tc + [c for c, _ in chosen]
            # chair cells in front of a window on a tall piece are no problem; but a chair must not seal a pocket
            if not s.commit_ok(cells, access=False):
                continue
            fa = 'north' if ax == 'x' else 'west'
            s.put_cells(role, [(t, [(0, s.kit.table_state(fa))]) for t in tc], access=False)
            for c, f in chosen:
                s.put_cells('chair', [(c, (chair or s.kit.chair)(f))], access=False)
            if top:
                mid = tc[len(tc) // 2]
                s.v.put(mid[0], s.y + 1, mid[1], top)
            return tc, [c for c, _ in chosen]
        return None

    # ---- beds
    def bed(s, rank=None, far_door=True, mirror=False):
        """A bed with its head against a wall, the foot toward the room, a free side to get in, never in a door path.
        Returns the cells (head first) or None."""
        kind, val = s.kit.bed(rank if rank is not None else s.rank)
        cands = []
        for c in s.cells:
            for d in DIRS:
                wk = s.wallk.get((c, d))
                if wk not in ('wall',) and not (kind == 'one' and wk in ('window', 'low')):
                    continue
                f = OPP[d]
                cells = [c] if kind == 'one' else [c, s.step(c, f)]
                if not all(s.free(x, 1) for x in cells):
                    continue
                if kind == 'bed' and not s.free(cells[1], 1):
                    continue
                # a window behind the head is fine for a bed, a door beside it is not
                foot = cells[-1]
                sides = [s.step(x, LEFT[d]) for x in cells] + [s.step(x, RIGHT[d]) for x in cells]
                walkable = [x for x in sides if s.walk(x)]
                if not walkable and not s.walk(s.step(foot, f)):
                    continue
                sc = s.r.random()
                if far_door and s.exits:
                    sc -= min(s.door_dist(c), 8) * .7
                # snug in a corner: wall at the side as well
                sc -= .8 * sum(1 for x in (s.step(cells[0], LEFT[d]), s.step(cells[0], RIGHT[d])) if x not in s.cellset or s.wallk.get((cells[0], LEFT[d])) == 'wall' and False)
                cx, cz = s.centre()
                cands.append((sc, cells, d, f))
        cands.sort(key=lambda t: t[0])
        for sc, cells, d, f in cands:
            if not s.commit_ok(cells, access=True):
                continue
            if kind == 'one':
                s.put_cells('bed', [(cells[0], val if val else s.kit.vanilla(s.S.bed + '_bed|facing=' + d + ',part=foot'))])
            else:
                head, foot = cells[0], cells[1]
                s.put_cells('bed', [(foot, [(0, f'{val}_bed|facing={d},part=foot')]), (head, [(0, f'{val}_bed|facing={d},part=head')])])
            return cells, d
        return None

    # ---- rugs and light
    def rug(s, w=3, d=2, around=None, colors=None, soft_ok=True, border=True):
        """Carpet on the biggest free rectangle (at most w x d, at least 2 x 2) nearest `around` (default the room centre)."""
        ax, az = around or s.centre()
        c1, c2 = colors or (s.S.carpet, s.S.carpet2)
        best = None
        for (ww, dd) in ((w, d), (d, w), (w - 1, d), (d, w - 1), (w, d - 1), (2, 2)):
            if ww < 2 or dd < 2:
                continue
            for x in range(s.x1, s.x2 - ww + 2):
                for z in range(s.z1, s.z2 - dd + 2):
                    cells = [(x + i, z + j) for i in range(ww) for j in range(dd)]
                    if not all(s.ground.get(c) and s.lowfree.get(c) and c not in s.used and c not in s.hard for c in cells):
                        continue
                    if any(base(s.get(c[0], s.y, c[1])) not in AIR for c in cells):
                        continue
                    sc = abs(x + (ww - 1) / 2 - ax) + abs(z + (dd - 1) / 2 - az) - ww * dd * 1.4 + s.r.random() * .3
                    if best is None or sc < best[0]:
                        best = (sc, cells, ww, dd, x, z)
            if best:
                break
        if not best:
            return None
        _, cells, ww, dd, x0, z0 = best
        for c in cells:
            edge = c[0] in (x0, x0 + ww - 1) or c[1] in (z0, z0 + dd - 1)
            s.v.put(c[0], s.y, c[1], f'{c2 if edge and border and ww > 2 and dd > 2 else c1}_carpet')
        s.placed.append(('rug', cells))
        return cells

    @property
    def area(s):
        return len(s.cells)

    def big(s, n=48):
        return len(s.cells) >= n

    def lights(s, kind='chandelier', per=6):
        """One light per `per` cells along the long axis of a big room (a single one in a small room)."""
        wx, wz = s.x2 - s.x1 + 1, s.z2 - s.z1 + 1
        k = max(1, round(max(wx, wz) / per))
        out = []
        for i in range(k):
            f = (i + .5) / k
            at = (s.x1 + (wx - 1) * (f if wx >= wz else .5), s.z1 + (wz - 1) * (f if wz > wx else .5))
            c = s.light(kind, at=at)
            if c:
                out.append(c)
        return out

    def light(s, kind='chandelier', at=None, chain=None):
        """A chandelier hung from the ceiling over `at` (default the middle of the room)."""
        cx, cz = at or s.centre()
        best = None
        for c in s.cells:
            if not (s.ground.get(c) or c in s.used):
                continue
            hc = s.head[c]
            if hc < 3 or c in s.hard:
                continue
            sc = abs(c[0] - cx) + abs(c[1] - cz) + (0 if c not in s.used else 5)
            if best is None or sc < best[0]:
                best = (sc, c, hc)
        if not best:
            return None
        _, c, hc = best
        top = s.y + hc - 1
        piece_ = s.S.chandelier if kind == 'chandelier' else s.S.f('pendant')
        chain = (hc - 4) if chain is None else chain
        if chain > 0:
            s.v.chandelier(c[0], top, c[1], piece_, chain)
        else:
            s.v.put(c[0], top, c[1], piece_)
        return c

    def sconces(s, n_=2, near=None, y_off=2):
        """Wall lights at head height on plain wall, beside doors first."""
        made = []
        spots = []
        for c in s.cells:
            if c in s.used and s.used[c] not in ('rug',) or c not in s.cellset:
                continue
            if not (s.ground.get(c) and s.lowfree.get(c)):
                continue
            for d in DIRS:
                if s.wallk.get((c, d)) != 'wall':
                    continue
                nb = s.step(c, d)
                if not (solid(s.get(nb[0], s.y + y_off, nb[1]))):
                    continue
                if not (base(s.get(c[0], s.y + y_off, c[1])) in AIR):
                    continue
                dist = s.door_dist(c) if near is None else abs(c[0] - near[0]) + abs(c[1] - near[1])
                spots.append((abs(dist - 2) + s.r.random() * .5, c, OPP[d]))
        spots.sort(key=lambda t: t[0])
        for _, c, f in spots:
            if len(made) >= n_:
                break
            if any(abs(c[0] - m[0]) + abs(c[1] - m[1]) < 3 for m in made):
                continue
            s.v.put(c[0], s.y + y_off, c[1], s.S.f('sconce', f))
            made.append(c)
        return made

    def npc_spot(s, near=None):
        cx, cz = near or s.centre()
        best = None
        for c in s.cells:
            if not s.walk(c) or c in s.hard:
                continue
            sc = abs(c[0] - cx) + abs(c[1] - cz)
            if best is None or sc < best[0]:
                best = (sc, c)
        return best[1] if best else None

    # ---- loot
    def chest(s, table=None, h=1, near=None, barrel=False, role='chest'):
        """A loot chest against a wall with the lid free and a free cell in front. Returns its cell."""
        table = table or s.loot_table
        if not table:
            return None
        out = []

        def mk(f):
            return [(0, 'chest|facing=' + f + ',type=single')]
        cells = s.wall_piece(role, lambda f: mk(f), 1, 2, 'any', False, 1, near, access=True, walls=('wall',),
                             score=lambda c, f: (0 if s.highfree.get(c) else 1e6))        # the lid must be able to open
        if not cells:
            return None
        c = cells[0]
        s.v.loot(c[0], s.y, c[1], table, s.facing.get(c, 'north'), barrel)
        return c


# ================================================================ fixtures that need more than one cell
def hearth(R, convert=True, big=None, only=None, at_x=None):
    only = only or getattr(R, 'hearth_only', None)
    at_x = at_x if at_x is not None else getattr(R, 'hearth_x', None)
    """A fireplace against a wall: two cheeks and a fire (or one fireplace block) with the chimney breast up to the ceiling, the cell in
    front kept open. A window behind it is walled up. Returns (cells, wall direction, breast cells) or None."""
    S, v, y = R.S, R.v, R.y
    K = R.kit
    one = K.vesperline and R.rank >= 3 and has('vesper_fireplace') if big is None else not big
    wk = ('wall', 'window') if convert else ('wall',)
    cands = []
    for c in R.cells:
        for d in DIRS:
            if only and d not in only:
                continue
            if at_x is not None and (c[0] != at_x if d in ('north', 'south') else c[1] != at_x):
                continue
            if R.wallk.get((c, d)) not in wk:
                continue
            f, lf = OPP[d], LEFT[d]
            cs = [c] if one else [R.step(c, lf), c, R.step(c, RIGHT[d])]
            if not all(R.free(x, 2) and R.head[x] >= 4 and R.wallk.get((x, d)) in wk for x in cs):
                continue
            if not R.walk(R.step(c, f)) or c in R.hard:
                continue
            along = c[0] if d in ('north', 'south') else c[1]
            mid = (R.x1 + R.x2) / 2 if d in ('north', 'south') else (R.z1 + R.z2) / 2
            win = sum(1 for x in cs if R.wallk.get((x, d)) == 'window')
            cx, cz = R.centre()
            sc = abs(along - mid) * .8 + win * 3 + R.r.random() * .5
            sc -= min(R.door_dist(c), 6) * .4
            cands.append((sc, c, d, cs))
    cands.sort(key=lambda t: t[0])
    for sc, c, d, cs in cands:
        f = OPP[d]
        if not R.commit_ok(cs, access=False) or not R.commit_ok(cs + [R.step(c, f)], access=False) and False:
            continue
        fronts = [R.step(x, f) for x in cs]
        # the fire must keep one reachable front cell
        if not any(R.walk(x) for x in fronts):
            continue
        for x in cs:
            if R.wallk.get((x, d)) == 'window':
                nb = R.step(x, d)
                for yy in range(y, y + 4):
                    v.put(nb[0], yy, nb[1], S.wallk(R.r))
        if one:
            v.put(c[0], y, c[1], piece('vesper_fireplace', f, True))
            for yy in range(y + 1, y + R.head[c]):
                v.put(c[0], yy, c[1], S.trim)
            R.put_cells('hearth', [(c, [])], access=True)
            R.facing[c] = f
            for sd in (LEFT[d], RIGHT[d]):
                x = R.step(c, sd)
                if R.free(x, 1) and R.commit_ok([x], access=False) and K.candelabra():
                    R.put_cells('hearth', [(x, K.candelabra())], access=False)
        else:
            cheeks = [cs[0], cs[2]]
            for x in cheeks:
                v.put(x[0], y, x[1], S.trim)
                v.put(x[0], y + 1, x[1], stairs(S.trim_s, d, 'top'))
                v.put(x[0], y + 2, x[1], candle('red' if S.clan == 1 else 'white' if S.clan == 3 else 'brown', 2, True))
            v.put(c[0], y, c[1], 'campfire|lit=true,signal_fire=false' if not S.gehena else n('bone_campfire') + '|lit=true')
            for yy in range(y + 1, y + R.head[c]):
                v.put(c[0], yy, c[1], S.trim)
            R.put_cells('hearth', [(x, []) for x in cs], access=False)
            for x in cs:
                R.facing[x] = f
        R.targets.append({x for x in fronts if R.walk(x)})
        return cs, d
    return None


def flue(v, S, x, z, y, y_end):
    """The chimney breast continued through the upper floors (and slabs) to y_end."""
    for yy in range(y, y_end + 1):
        v.put(x, yy, z, S.trim)


class Flight:
    """A straight stair between two floors 5 apart along z in column col: 5 steps over a solid riser, a two-cell well in the upper slab
    with a rail, headroom kept. Built BEFORE the rooms so the rooms read it."""

    def __init__(s, v, S, col, z0, dz, y, side):
        s.col, s.z0, s.dz, s.y, s.side = col, z0, dz, y, side
        s.steps = [(col, z0 + k * dz, y + k) for k in range(5)]
        s.top = (col, z0 + 4 * dz)
        s.landing = (col, z0 + 5 * dz)
        s.entry = (col, z0 - dz)
        s.well = [(col, z0 + 2 * dz), (col, z0 + 3 * dz)]
        s.rails = [((col + side, z0 + 2 * dz)), ((col + side, z0 + 3 * dz)), (col, z0 + dz)]
        face = 'south' if dz > 0 else 'north'
        for k, (x, z, yy) in enumerate(s.steps):
            v.put(x, yy, z, stairs(S.wood, face))
            for h in range(yy - 1, y - 1, -1):
                v.put(x, h, z, S.planks)
            for h in range(1, 4):
                if yy + h != y + 4 or k >= 3:
                    v.put(x, yy + h, z, 'air') if k < 4 else None
        lx, lz = s.landing
        for h in range(5, 9):                      # wall decoration of the shell (pilasters, hoods) must not sit on the way off the stair
            for (x, z) in ((lx, lz), (lx + side, lz)):
                k = v.b.get((x, y + h, z))
                if k and 'stairs' in k and k.split('|')[0].endswith('_stairs') and 'half=top' in k:
                    v.put(x, y + h, z, 'air')
        for (x, z) in s.well:
            v.put(x, y + 4, z, 'air')
            for h in (5, 6):
                v.put(x, y + h, z, 'air')
        s.v, s.S = v, S

    def rail(s):
        for (x, z) in s.rails:
            k = s.v.b.get((x, s.y + 5, z))
            if k is None or base(k) in AIR:
                s.v.put(x, s.y + 5, z, s.S.fence)

    def upper_cells(s):
        """Cells of the upper floor the flight uses: top step, landing, rail cells."""
        return [s.top, s.landing]


# ================================================================ purposes
def _top(R, states, c):
    """A small object on top of a piece (candle, flower pot, lantern)."""
    R.v.put(c[0], R.y + 1, c[1], states)


def _topper(R, c, kind='candle'):
    """Candle or pot on top of a low full-topped piece at c, only when the cell above is free."""
    if not (R.highfree.get(c)):
        return
    if kind == 'candle':
        R.v.put(c[0], R.y + 1, c[1], candle(R.r.choice(['', 'white', 'red', 'black']) if R.S.clan == 1 else '', R.r.randint(1, 3), True))
    elif kind == 'pot':
        R.v.put(c[0], R.y + 1, c[1], R.r.choice(['flower_pot', 'decorated_pot|facing=' + R.facing.get(c, 'north')]))
    elif kind == 'lantern':
        R.v.put(c[0], R.y + 1, c[1], 'lantern|hanging=false' if not R.S.gehena else R.S.lan())


def nightstand(R, bedcells, d):
    """A small table beside the head of the bed, with a candle on it."""
    head = bedcells[0]
    K = R.kit
    opts = []
    for sd in (LEFT[d], RIGHT[d]):
        c = R.step(head, sd)
        if R.free(c, 1) and R.wallk.get((c, d)) in ('wall', 'window', 'low'):
            opts.append(c)
    R.r.shuffle(opts)
    for c in opts:
        f = OPP[d]
        if not R.commit_ok([c], access=False):
            continue
        st_ = K.hutch(f) if K.family in ('vesper', 'thorn', 'pale') and False else [(0, st('barrel', facing='up'))]
        if K.family in ('vesper', 'thorn', 'pale', 'cinder') and R.rank >= 3 and K.tea(f):
            st_ = K.tea(f)
        R.put_cells('nightstand', [(c, st_)], access=False)
        R.facing[c] = f
        if 'barrel' in st_[0][1]:
            _topper(R, c, 'candle')
        else:
            R.v.put(c[0], R.y + 1, c[1], candle('', 2, True))
        return c
    return None


def sconce_pair(R, n_=2):
    return R.sconces(n_)


def seat_group_hearth(R, hc, d, armchairs=2, table=True):
    """Armchairs either side of a low table in front of a fireplace, facing it. Returns the cells."""
    K = R.kit
    f = OPP[d]
    mid = R.step(hc, f, 2)
    if not R.inside(mid):
        return []
    made = []
    if table and K.tea(f) and R.free(mid, 1) and R.commit_ok([mid], access=False):
        R.put_cells('table', [(mid, K.tea(f))], access=False)
        _topper(R, mid, 'candle')
        made.append(mid)
    elif table and R.free(mid, 1) and R.commit_ok([mid], access=False) and R.S.table.endswith('type=top') or table and 'dining_table' in R.S.table and False:
        pass
    for sd in (LEFT[d], RIGHT[d]):
        c = R.step(mid, sd)
        if len(made) >= armchairs + (1 if table else 0):
            break
        if R.free(c, 1) and R.commit_ok([c], access=False):
            face = d      # toward the fire
            R.put_cells('chair', [(c, K.armchair(face))], access=False)
            made.append(c)
    return made


def living(R):
    """Parlour: fireplace, a seating group in front of it, a settle on the far wall, bookcase, clock, rug, light."""
    K, rk, fam = R.kit, R.rank, R.kit.family
    h = hearth(R)
    if h:
        hcs, d = h
        hc = hcs[len(hcs) // 2]
        seat_group_hearth(R, hc, d, 2, True)
        R.centre_override = R.step(hc, OPP[d], 2)
    if rk >= 2:
        R.wall_piece('settle', lambda f: K.bench(f), 1, 1, 'mid', far=None, window=True, front=1,
                     prefer=(OPP[h[1]],) if h else None)
    if rk >= 3:
        R.wall_run('bookcase', lambda f: K.bookcase(f), 2, 2, window=False, min_len=1)
    if fam in ('vesper', 'thorn', 'pale') and rk >= 3:
        if K.clock(OPP['north']):
            R.wall_piece('clock', lambda f: K.clock(f), 1, 2, 'corner', corner=1.0)
        if rk >= 4:
            R.wall_piece('mirror', lambda f: K.mirror(f), 1, 2, 'any')
    if fam == 'vesper' and rk >= 4 and has('vesper_upright_piano'):
        R.wall_piece('piano', lambda f: K.first('vesper_upright_piano', f=f), 1, 1, 'mid', window=True)
    if fam == 'thorn' and has('thorn_rose_planter'):
        R.wall_piece('planter', lambda f: K.first('thorn_rose_planter', f=f), 1, 1, 'any', window=True)
    if fam == 'pale' and has('pale_reliquary_niche'):
        R.wall_piece('niche', lambda f: K.first('pale_reliquary_niche', f=f), 1, 1, 'any', window=True)
    if fam in ('frost', 'ashen', 'bjorn'):
        R.wall_piece('pelts', lambda f: K.first('frost_pelt_rack' if fam != 'ashen' else 'ashen_pelt_rack', f=f), 1, 1, 'any', window=True)
        if has('frost_drying_rack') and rk >= 2:
            R.wall_piece('rack', lambda f: K.first('frost_drying_rack', f=f), 1, 1, 'any', window=True)
    if fam == 'dawn':
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f), 1, 2, 'corner')
        if rk >= 3:
            R.wall_piece('rifles', lambda f: K.first('dawn_rifle_rack', f=f), 1, 1, 'any', window=True)
    if fam == 'cinder':
        R.wall_piece('coal', lambda f: K.first('cinder_coal_bin', f=f), 1, 1, 'any', window=True)
    if fam == 'penitent':
        R.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 1, 1, 'any', window=True)
        R.wall_piece('kneeler', lambda f: K.first('penitent_kneeler', f=f), 1, 1, 'any', window=True)
    if rk >= 2:
        R.wall_piece('hutch', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    if R.big():
        far = (R.x2 + R.x1 - R.centre()[0], R.z2 + R.z1 - R.centre()[1])
        R.table_set('tea', 1, 2, near=far, ends=False, top=candle('', 2, True))
        R.wall_run('bookcase2', lambda f: K.bookcase(f), 3, 2, window=False, min_len=2)
    R.rug(3, 3 if rk >= 3 else 2, around=R.centre())
    if rk >= 3:
        R.lights('chandelier', 7)
    else:
        R.light('pendant')
    R.sconces(2)


def dining(R):
    """Dining room; a hall of state in a big room: hearth at one end, a long table with chairs on both sides and the ends, sideboards, shelves."""
    K, rk = R.kit, R.rank
    big = R.big()
    long_axis = max(R.x2 - R.x1, R.z2 - R.z1) + 1
    if big:
        h = hearth(R, big=True)
        if h:
            hcs, d = h
    long_ = min(9, max(2, long_axis - 5)) if big else (3 if rk >= 3 and (R.x2 - R.x1 >= 4 or R.z2 - R.z1 >= 4) else 2)
    t = R.table_set('table', long_, 2 * long_ + 2 if big else (6 if rk >= 3 else 4), top=candle('', 3, True))
    R.wall_piece('sideboard', lambda f: K.hutch(f), 2 if big else 1, 1, 'mid', window=True)
    if rk >= 3:
        R.wall_run('shelf', lambda f: K.bookcase(f) if K.family not in ('frost', 'ashen', 'bjorn') else K.hutch(f), 2, 2, window=False, min_len=2)
    if big:
        R.wall_piece('candelabra', lambda f: K.candelabra() or [], 2, 1, 'any', window=True, access=False)
        R.wall_piece('settle', lambda f: K.bench(f), 1, 1, 'mid', window=True)
    R.rug(3, 2 if not big else 4)
    if t:
        R.light('chandelier' if rk >= 3 else 'pendant', at=(sum(c[0] for c in t[0]) / len(t[0]), sum(c[1] for c in t[0]) / len(t[0])))
        if big:
            R.lights('chandelier', 7)
    else:
        R.light('chandelier' if rk >= 3 else 'pendant')
    R.sconces(2)


def kitchen(R):
    """Counter run along a wall (stove, cauldron, barrel, work table), a work table, pantry pieces and sacks."""
    K, rk = R.kit, R.rank
    S = R.S
    stove = lambda f: [(0, st('smoker', facing=f, lit=False))]
    furn = lambda f: [(0, st('furnace', facing=f, lit=False))]
    caul = lambda f: [(0, 'water_cauldron|level=3')]
    table = lambda f: [(0, 'crafting_table')]
    barrel = lambda f: [(0, st('barrel', facing='up'))]
    run = [stove, caul, table, barrel] if rk >= 2 else [furn, barrel, table]
    R.wall_run('counter', run, 4, 1, window=True, min_len=2)
    if R.free(R.centre() and (int(R.centre()[0]), int(R.centre()[1])), 1):
        pass
    R.table_set('worktable', 1, 2, ends=False, chair=K.stool)
    R.wall_piece('pantry', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    for _ in range(2 if rk >= 2 else 1):
        R.wall_piece('sacks', lambda f: K.sacks(f) or K.barrel(), 1, 1, 'any', window=True)
    if R.loot_table and rk >= 2:
        R.chest(R.loot_table)
    R.light('pendant')
    R.sconces(1)


def bedroom(R):
    K, rk, fam = R.kit, R.rank, R.kit.family
    b = R.bed()
    if b:
        cells, d = b
        if rk >= 2:
            nightstand(R, cells, d)
        if rk >= 4:
            # a pair of nightstands and a second, smaller bed for a child or a maid only in the biggest rooms
            pass
    if rk >= 3:
        R.wall_piece('wardrobe', lambda f: K.wardrobe(f), 1, 2, 'corner', corner=0.5)
    else:
        R.wall_piece('chest', lambda f: K.trunk(f), 1, 1, 'any', window=True)
    if rk >= 3 and K.vanity(OPP['north']):
        R.wall_piece('vanity', lambda f: K.vanity(f), 1, 1, 'any', window=True)
    if rk >= 4 and K.mirror('north'):
        R.wall_piece('mirror', lambda f: K.mirror(f), 1, 2, 'any')
    if rk >= 4 and K.clock('north') and R.r.random() < .6:
        R.wall_piece('clock', lambda f: K.clock(f), 1, 2, 'corner')
    if fam in ('frost', 'ashen', 'bjorn'):
        R.wall_piece('pelts', lambda f: K.first('frost_pelt_rack' if fam != 'ashen' else 'ashen_pelt_rack', f=f), 1, 1, 'any', window=True)
    if fam == 'dawn':
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f), 1, 2, 'corner')
    if fam == 'penitent':
        R.wall_piece('kneeler', lambda f: K.first('penitent_kneeler', f=f), 1, 1, 'any', window=True)
        R.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 1, 1, 'any', window=True)
    if rk >= 4:
        R.wall_piece('armchair', lambda f: K.armchair(f), 1, 1, 'any', window=True, prefer=None)
    if R.big():
        far = (R.x2 + R.x1 - R.centre()[0], R.z2 + R.z1 - R.centre()[1])
        R.table_set('tea', 1, 2, near=far, ends=False, top=candle('', 2, True))
        R.wall_piece('wardrobe2', lambda f: K.wardrobe(f), 1, 2, 'any')
        if K.clock('north'):
            R.wall_piece('clock2', lambda f: K.clock(f), 1, 2, 'corner')
    if R.loot_table:
        R.chest(R.loot_table, near=R.step(b[0][0], OPP[b[1]], 2) if b else None)
    R.rug(2, 3 if rk >= 3 else 2, around=(R.step(b[0][-1], OPP[b[1]], 1) if b else None))
    if rk >= 3:
        R.light('chandelier' if rk >= 4 else 'pendant')
    R.sconces(1)


def study(R):
    K, rk = R.kit, R.rank
    d = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'mid', window=True, front=2)
    if d:
        c = d[0]
        f = R.facing[c]
        cc = R.step(c, f)
        if R.free(cc, 1) and R.commit_ok([cc], access=False):
            R.put_cells('chair', [(cc, K.chair(OPP[f]))], access=False)
        _topper(R, c, 'candle')
    R.wall_run('bookcase', lambda f: K.bookcase(f), (9 if R.big() else 3) if rk >= 3 else 2, 2, window=False, min_len=2)
    if rk >= 3 and K.family in ('vesper', 'thorn', 'pale') and has('vesper_reading_lectern'):
        R.wall_piece('lectern', lambda f: K.first(K.pre + '_reading_lectern', 'vesper_reading_lectern', f=f), 1, 1, 'any', window=True)
    else:
        R.wall_piece('lectern', lambda f: [(0, st('lectern', facing=f))], 1, 1, 'any', window=True)
    if rk >= 3 and has('library_globe'):
        R.wall_piece('globe', lambda f: K.first('library_globe', f=f), 1, 1, 'any', window=True)
    if K.family == 'penitent' and has('penitent_scriptorium_desk'):
        R.wall_piece('scriptorium', lambda f: K.first('penitent_scriptorium_desk', f=f), 1, 1, 'any', window=True)
    if R.loot_table:
        R.chest(R.loot_table)
    if R.big():
        R.table_set('reading', 2, 4, ends=False, top=candle('', 3, True))
        R.wall_run('bookcase2', lambda f: K.bookcase(f), 8, 2, window=False, min_len=2)
        R.wall_piece('map', lambda f: K.first('library_map_table', f=f) if has('library_map_table') else [], 1, 1, 'any', window=True)
    R.rug(2, 2)
    R.lights('pendant' if rk < 3 else 'chandelier', 7)
    R.sconces(1)


def nursery(R):
    K, rk = R.kit, R.rank
    R.bed(rank=1 if rk < 3 else 2)
    R.wall_piece('toys', lambda f: K.trunk(f), 1, 1, 'any', window=True)
    R.wall_piece('shelf', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    R.table_set('table', 1, 2, ends=False, chair=K.stool)
    R.rug(2, 2)
    R.light('pendant')


def storeroom(R):
    K, rk = R.kit, R.rank
    n_ = 3 + rk
    for i in range(n_):
        pick = R.r.choice(('barrel', 'barrel', 'crate', 'sacks', 'trunk'))
        mk = {'barrel': lambda f: K.barrel(), 'crate': lambda f: K.crate(f) or K.barrel(), 'sacks': lambda f: K.sacks(f) or K.barrel(),
              'trunk': lambda f: K.trunk(f) or K.barrel()}[pick]
        R.wall_piece(pick, mk, 1, 1, 'any', window=True, gap=0)
    R.wall_piece('shelf', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    if R.loot_table:
        R.chest(R.loot_table)
    R.light('pendant')


def attic(R):
    K, rk = R.kit, R.rank
    storeroom(R)
    if R.r.random() < .5:
        corner = R.wall_piece('web', lambda f: [(0, 'cobweb' if not R.S.gehena else candle('black', 2, False))], 1, 1, 'corner', window=True, access=False)


def servants(R):
    K = R.kit
    R.bed(rank=1)
    R.bed(rank=1)
    R.wall_piece('chest', lambda f: K.trunk(f), 1, 1, 'any', window=True)
    R.wall_piece('barrel', lambda f: K.barrel(), 1, 1, 'any', window=True)
    R.light('pendant')


PROGRAMS = {'living': living, 'dining': dining, 'kitchen': kitchen, 'bedroom': bedroom, 'study': study, 'nursery': nursery,
            'storeroom': storeroom, 'attic': attic, 'servants': servants}


def furnish(R, purpose=None):
    """Furnish the room by its purpose; returns the Room."""
    (PROGRAMS[purpose or R.purpose])(R)
    return R


def hall_room(R):
    """Ground floor of a small house: fireplace with a seating group, a dining table, a kitchen run, a settle, a lamp."""
    K, rk = R.kit, R.rank
    h = hearth(R)
    if h:
        hcs, d = h
        hc = hcs[len(hcs) // 2]
        seat_group_hearth(R, hc, d, 2, True)
    R.wall_run('counter', [lambda f: [(0, st('smoker', facing=f, lit=False))], lambda f: [(0, 'water_cauldron|level=3')],
                           lambda f: [(0, 'crafting_table')], lambda f: [(0, st('barrel', facing='up'))]], 3, 1, window=True, min_len=2)
    R.table_set('table', 2, 4, top=candle('', 3, True))
    R.wall_piece('hutch', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    R.wall_piece('sacks', lambda f: K.sacks(f) or K.barrel(), 1, 1, 'any', window=True)
    if R.loot_table:
        R.chest(R.loot_table)
    R.rug(3, 2)
    R.light('pendant' if rk < 3 else 'chandelier')
    R.sconces(2)


PROGRAMS['hall'] = hall_room


# ================================================================ shops
SHOP_TABLE = {'merchant': 'shop', 'smith': 'armoury', 'alchemist': 'apothecary', 'scholar': 'library'}


def shopfront(F, role, K, rk):
    """The customers' half of a shop: wares on the side walls, a display table in the middle, a bench, a runner from the door, lamps."""
    S, r = F.S, F.r
    wares = {'merchant': lambda f: [(0, S.f('wares', f))], 'smith': lambda f: [(0, prop('weapon_rack', f))],
             'alchemist': lambda f: K.hutch(f) or [(0, S.f('wares', f))], 'scholar': lambda f: K.bookcase(f)}[role]
    h = 2 if role == 'scholar' else 1
    F.wall_run('display', wares, 4, h, window=(role != 'scholar'), min_len=2)
    F.free_piece('stand', lambda f: [(0, K.table_state(f))], near=F.centre(), depth=1)
    F.wall_piece('crates', lambda f: K.crate(f) or K.barrel(), 2, 1, 'any', window=True)
    F.wall_piece('bench', lambda f: K.bench(f) or K.barrel(), 1, 1, 'any', window=True)
    F.rug(2, 3, colors=(S.carpet2, S.carpet))
    F.sconces(2)


def shop_floor(v, S, w, e, y0, role, rank, rk, du, stair_col, flights=()):
    """Ground floor of a shop house: a counter across the room 3 cells behind the front wall with a gap at the end away from the
    stairs, the wares of the trade behind it on the walls, the keeper's marker, the loot where the stock is kept."""
    K = kit_of(S)
    zc = e - 3
    gap_x = (w - 2) if stair_col == 1 else 1
    xs = [x for x in range(2, w - 2)]
    for x in xs:
        v.put(x, y0, zc, S.f('desk', 'south'))
    v.put(xs[0], y0 + 1, zc, candle('', 3, True))
    if role == 'smith':
        pass
    table = SHOP_TABLE[role] + '_' + S.id
    R = Room(v, S, 1, 1, w - 2, zc - 1, y0, 'shop', rk, loot=table)
    gapc = (gap_x, zc - 1)
    # the keeper walks out through the gap beside the counter
    R.add_source(gapc)
    R.reserve([gapc, (gap_x, zc)], hard=True)
    r = v.r
    R.chest(table, barrel=(role in ('merchant', 'alchemist')))     # the stock is kept in the back: placed first so the room cannot crowd it out
    if role == 'merchant':
        R.wall_run('wares', lambda f: [(0, S.f('wares', f))], 4, 1, window=True, min_len=2)
        R.wall_run('stock', [lambda f: [(0, st('barrel', facing='up'))], lambda f: K.crate(f) or K.barrel(), lambda f: K.sacks(f) or K.barrel()], 3, 1,
                   window=True, min_len=1)
        R.wall_piece('trunk', lambda f: K.trunk(f), 1, 1, 'any', window=True)
    elif role == 'smith':
        R.wall_run('forge', [lambda f: [(0, st('blast_furnace', facing=f, lit=True))], lambda f: [(0, 'lava_cauldron')],
                             lambda f: [(0, 'smithing_table')]], 3, 1, window=False, min_len=3)
        R.free_piece('anvil', lambda f: [(0, st('anvil', facing=r.choice(['east', 'west'])))], near=(R.centre()[0], zc - 2), depth=0)
        R.wall_piece('grindstone', lambda f: [(0, st('grindstone', face='floor', facing=f))], 1, 1, 'any', window=True)
        R.wall_piece('rack', lambda f: [(0, prop('weapon_rack', f))], 2, 1, 'any', window=True)
        R.wall_piece('water', lambda f: [(0, 'water_cauldron|level=3')], 1, 1, 'any', window=True)
        if K.family == 'cinder':
            R.wall_piece('coal', lambda f: K.first('cinder_coal_bin', f=f), 1, 1, 'any', window=True)
    elif role == 'alchemist':
        bench = {1: n('hemomancy_table'), 2: n('druids_cauldron'), 3: prop('holy_water_font', 'south')}[S.clan]
        R.wall_run('brew', [lambda f: [(0, 'brewing_stand')], lambda f: [(0, bench)], lambda f: [(0, 'water_cauldron|level=3')],
                            lambda f: [(0, n('alchemists_bench'))]], 4, 1, window=True, min_len=3)
        for c in list(R.placed[-1][1]) if R.placed else []:
            pass
        R.wall_piece('shelf', lambda f: K.first('library_alchemist_shelf', f=f) if has('library_alchemist_shelf') else K.hutch(f), 1, 1, 'any', window=True)
        R.wall_piece('pots', lambda f: [(0, 'flower_pot')], 2, 1, 'any', window=True, access=False)
    elif role == 'scholar':
        R.wall_run('books', lambda f: K.bookcase(f), 4, 2, window=False, min_len=2)
        R.wall_piece('lectern', lambda f: [(0, st('lectern', facing=f))], 1, 1, 'any', window=True)
        R.wall_piece('runes', lambda f: [(0, n('runeforge'))], 1, 1, 'any', window=True)
        R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'any', window=True)
    # more of the trade: a second run of storage on another wall and a working table where the room is deep enough
    R.wall_run('stock2', [lambda f: K.barrel(), lambda f: K.crate(f) or K.barrel(), lambda f: K.sacks(f) or K.barrel()], 3, 1, window=True, min_len=2)
    if role in ('scholar', 'alchemist', 'merchant') and R.z2 - R.z1 >= 3:
        R.table_set('worktable', 2, 2, ends=False, top=candle('', 2, True))
    R.light('pendant' if rk < 3 else 'chandelier')
    c = R.npc_spot(near=((w - 1) / 2, zc - 1))
    if c:
        v.npc(c[0], y0, c[1], S.faction, role, rank)
    # customers' side: a lantern by the door and a bench or crate against a wall
    F = Room(v, S, 1, zc + 1, w - 2, e - 1, y0, 'shopfront', rk)
    reserve_flights(F, flights, 0)
    shopfront(F, role, K, rk)
    return R


# ================================================================ the terraced house
BASE_RANK = {'vesper': 3, 'vesper_castle': 3, 'thorns': 3, 'pale': 3, 'dawn': 2, 'dawn_citadel': 2, 'hunters_keep': 2, 'cinder': 2, 'frostfang': 2,
             'frostfang_hold': 2, 'ashen': 1, 'penitent': 2, 'bjornheim': 2}


def reserve_flights(R, flights, f):
    """Keep the cells a flight uses at floor f clear: its entry and the way off its top."""
    for i, fl in enumerate(flights):
        if i == f:                       # a flight leaves this floor here
            R.reserve([fl.entry, (fl.entry[0] + fl.side, fl.entry[1])], hard=True)
            R.add_source(fl.entry)
        if i == f - 1:                   # a flight arrives here
            top = fl.top
            cells = [top, (top[0] + fl.side, top[1])]
            if R.inside(fl.landing):
                cells.append(fl.landing)
            R.reserve(cells, hard=True)
            R.add_source(top)
            R.add_source((top[0] + fl.side, top[1]))


def house_plan(floors, shop, rk):
    """Purpose of every floor of a terraced house by rank: the poor live in one hall over bedrooms, the rich have a dining room, a
    parlour, bedrooms and a study."""
    if shop:
        base = ['shop', 'hall' if rk <= 2 else 'living', 'bedroom', 'bedroom' if rk <= 3 else 'study']
    elif rk <= 2:
        base = ['hall', 'bedroom', 'bedroom', 'nursery']
    else:
        base = ['dining', 'living', 'bedroom', 'study']
        if floors == 2:
            base = ['hall', 'bedroom']
    base = base + ['bedroom'] * max(0, floors - len(base))
    return base[:floors]


def place_ladder(R, to_y, upper=None):
    """A ladder up through the slab at to_y - 1 against a plain wall, its front cell kept clear. upper: the Room above, whose cell over the
    ladder must have head room and whose front cell must be walkable. Returns (cell, facing) or None."""
    cands = []
    for c in R.cells:
        if not (R.free(c, 1) and R.highfree.get(c) and R.head[c] >= 4):
            continue
        for d in DIRS:
            if R.wallk.get((c, d)) != 'wall':
                continue
            fr = R.step(c, OPP[d])
            if not R.walk(fr):
                continue
            if upper is not None:
                uf = upper.step(c, OPP[d])
                if not (upper.inside(c) and upper.head.get(c, 0) >= 3 and upper.wallk.get((c, d)) == 'wall' and upper.walk(uf)):
                    continue
            cands.append((R.door_dist(c) * -0.3 + R.r.random() * 3 + (2 if R.wallk.get((c, OPP[d])) == 'window' else 0), c, d))
    cands.sort(key=lambda t: t[0])
    for _, c, d in cands:
        if not R.commit_ok([c], access=True):
            continue
        f = OPP[d]
        for yy in range(R.y, to_y):
            R.v.put(c[0], yy, c[1], st('ladder', facing=f))
        R.put_cells('ladder', [(c, [])], access=True)
        R.facing[c] = f
        R.reserve([R.step(c, f)])
        return c, f
    return None


def arrive(R, lad):
    """A ladder from below comes up through this room's floor at lad = (cell, facing): keep the cell in front of it free and reachable."""
    if not lad:
        return
    c, f = lad
    fr = R.step(c, f)
    R.reserve([c, fr], hard=True)
    R.add_source(fr)


def townhouse(v, S, w, e, y0, floors, top, shop, rank, mirror, du):
    """Stairs, rooms and loot of a terraced house whose shell is built (walls, windows, door, floor slabs). Returns
    {'rank', 'hearth': (x, z, y) or None, 'ladder': (cell, facing, y) up to the attic or None}."""
    r = v.r
    K = kit_of(S)
    rk = max(1, min(5, BASE_RANK.get(S.id, 2) + (rank - 2) + (1 if w >= 8 else 0) + r.choice((-1, 0, 0, 1))))
    zA, zB = e - 1, 1
    rows = zA - zB + 1
    flights = []
    stair_col = None
    east = du > (w - 1) / 2
    if w - 2 >= 5 and rows >= 7 and floors >= 2:
        # a two-column stair core beside the door's side wall: flights alternate between its columns, each arriving beside the next one's foot
        for f in range(floors - 1):
            col = (w - 2 - f % 2) if east else (1 + f % 2)
            side = -1 if east else 1
            z0, dz = (zA - 1, -1) if f % 2 == 0 else (zB + 1, 1)
            flights.append(Flight(v, S, col, z0, dz, y0 + 5 * f, side))
        stair_col = flights[0].col if flights else None
        for fl in flights:
            fl.rail()
    plan = house_plan(floors, shop, rk)
    hx = (2 if east else w - 3) if flights else (w - 1) // 2
    out = {'rank': rk, 'hearth': None, 'ladder': None, 'flights': flights, 'rk': rk}
    came = None                       # ladder that arrives on this floor from the one below
    for f in range(floors):
        yf = y0 + 5 * f
        purpose = plan[f]
        need_ladder = (not flights and f < floors - 1) or f == floors - 1
        up = None
        if purpose == 'shop':
            shop_floor(v, S, w, e, yf, shop, rank, rk, du, stair_col if stair_col else 1, flights)
            if need_ladder and not flights:        # after the counter and the wares: the ladder takes a wall cell that is still reachable
                up = place_ladder(Room(v, S, 1, 1, w - 2, e - 1, yf, 'shop', rk), yf + 5)
            came = up
            continue
        loot = 'house_' + S.id if purpose in ('bedroom', 'study', 'hall', 'living') else None
        R = Room(v, S, 1, 1, w - 2, e - 1, yf, purpose, rk, loot=loot)
        reserve_flights(R, flights, f)
        arrive(R, came)
        if flights:
            R.hearth_only, R.hearth_x = ('north',), hx
        if need_ladder:
            up = place_ladder(R, yf + 5)
            if f == floors - 1:
                out['ladder'] = up
        PROGRAMS[purpose](R)
        came = up
        if out['hearth'] is None:
            for role, cells in R.placed:
                if role == 'hearth':
                    c = cells[len(cells) // 2]
                    out['hearth'] = (c[0], c[1], yf)
                    flue(v, S, c[0], c[1], yf + max(R.head[c], 4), top)
                    break
    return out


def attic_room(v, S, w, e, top, rk, rank, ladder=None):
    """The loft under the roof (call after the roof is built): storage, or a maid's bed in the bigger houses."""
    R = Room(v, S, 1, 1, w - 2, e - 1, top + 1, 'attic', rk, loot='house_' + S.id)
    arrive(R, ladder)
    PROGRAMS['servants' if rk >= 4 and v.r.random() < .5 else 'attic'](R)
    return R


# ================================================================ the manor
def foyer(R):
    """Entrance hall of a manor: a runner down the middle, benches and a hutch against the walls, a clock, a mirror, a chandelier and the grand stair kept clear."""
    K, rk, fam = R.kit, R.rank, R.kit.family
    cx = (R.x1 + R.x2) // 2
    for z in range(R.z1, R.z2 + 1):
        c = (cx, z)
        if R.free(c, 1) and c not in R.hard and R.walk(c) and base(R.get(cx, R.y, z) or 'air') in AIR:
            R.v.put(cx, R.y, z, R.S.f('runner', 'north'))
    R.wall_piece('bench', lambda f: K.bench(f), 2, 1, 'mid', window=True)
    R.wall_piece('hutch', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    if K.clock('north'):
        R.wall_piece('clock', lambda f: K.clock(f), 1, 2, 'corner', corner=1.0)
    if K.mirror('north'):
        R.wall_piece('mirror', lambda f: K.mirror(f), 1, 2, 'any')
    if fam == 'dawn':
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f), 2, 2, 'any')
    if fam == 'thorn' and has('thorn_rose_planter'):
        R.wall_piece('planter', lambda f: K.first('thorn_rose_planter', f=f), 2, 1, 'any', window=True)
    if fam == 'pale' and has('pale_reliquary_niche'):
        R.wall_piece('niche', lambda f: K.first('pale_reliquary_niche', f=f), 1, 1, 'any', window=True)
    if fam == 'penitent':
        R.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 2, 1, 'any', window=True)
    R.lights('chandelier', 6)
    R.sconces(2)


def audience(R, lord, treasury, S_throne=True):
    """The lord's chamber: a seat against the far wall between banners, a desk with a chair in front of it, a rug, treasury chests at the corners, the lord."""
    K, rk, fam, S, v = R.kit, R.rank, R.kit.family, R.S, R.v
    cx = (R.x1 + R.x2) // 2
    far = R.z1
    seat = (cx, far)
    if R.free(seat, 2) and R.commit_ok([seat], access=False):
        st_ = prop('velvet_throne', 'south') if S.clan == 1 else S.f('armchair', 'south')
        R.put_cells('throne', [(seat, [(0, st_)])], access=False)
        R.facing[seat] = 'south'
        for dx in (-2, 2):
            c = (cx + dx, far)
            if R.inside(c) and R.wallk.get((c, 'north')) == 'wall' and R.highfree.get(c) and R.free(c, 1) and R.commit_ok([c], access=False):
                R.put_cells('banner', [(c, [(0, S.ban('south'))])], access=False)
    d = (cx, far + 2)
    if R.free(d, 1) and R.commit_ok([d], access=True):
        R.put_cells('desk', [(d, K.desk('north'))], access=True)
        R.facing[d] = 'north'
        _topper(R, d, 'candle')
        cc = (cx, far + 3)
        if R.free(cc, 1) and R.commit_ok([cc], access=False):
            R.put_cells('chair', [(cc, K.chair('north'))], access=False)
    for x in (R.x1, R.x2):
        c = (x, far)
        if R.free(c, 2) and R.wallk.get((c, 'north')) == 'wall' and R.commit_ok([c], access=True):
            R.put_cells('treasury', [(c, [(0, 'chest|facing=south,type=single')])], access=True)
            R.facing[c] = 'south'
            R.v.loot(c[0], R.y, c[1], treasury, 'south')
    R.wall_run('shelf', lambda f: K.bookcase(f), 2, 2, window=False, min_len=2)
    R.rug(R.x2 - R.x1 - 1 if R.x2 - R.x1 >= 4 else 3, 4, around=(cx, far + 3))
    if lord:
        c = R.npc_spot(near=(cx, far + 4))
        if c:
            v.npc(c[0], R.y, c[1], S.faction, lord[0], lord[1])
    R.light('chandelier')
    R.sconces(2)


def gallery(R):
    """Landing gallery between the bedrooms: runner, settles under the windows, plants, clock, a mirror and a chandelier."""
    K, rk = R.kit, R.rank
    cx = (R.x1 + R.x2) // 2
    for z in range(R.z1, R.z2 + 1):
        c = (cx, z)
        if R.free(c, 1) and c not in R.hard and R.walk(c) and base(R.get(cx, R.y, z) or 'air') in AIR:
            R.v.put(cx, R.y, z, R.S.f('runner', 'north'))
    R.wall_piece('settle', lambda f: K.bench(f), 2, 1, 'mid', window=True)
    if K.clock('north'):
        R.wall_piece('clock', lambda f: K.clock(f), 1, 2, 'corner', corner=1.0)
    R.wall_piece('plant', lambda f: [(0, 'potted_fern')], 2, 1, 'any', window=True, access=False)
    R.lights('chandelier', 6)
    R.sconces(2)


PROGRAMS['foyer'] = foyer
PROGRAMS['gallery'] = gallery


def manor_interior(v, S, w, e, y0, floors, top, pa, pb, cx, rank, lord, treasury, extra):
    """Rooms of a manor whose shell and partitions are built: ground floor dining room, entrance hall with the grand stair and library; the
    lord's chamber over the hall; bedrooms; galleries above. Flights of stairs climb along the sides of the hall."""
    r = v.r
    K = kit_of(S)
    rk = max(3, min(5, BASE_RANK.get(S.id, 3) + (rank - 3)))
    hall_w = pb - pa - 1
    flights = []
    if hall_w >= 5 and e - 1 >= 7 and floors >= 2:
        west = r.random() < .5
        for f in range(floors - 1):
            col = (pa + 1 + f % 2) if west else (pb - 1 - f % 2)
            side = 1 if west else -1
            z0, dz = (e - 2, -1) if f % 2 == 0 else (2, 1)
            flights.append(Flight(v, S, col, z0, dz, y0 + 5 * f, side))
        for fl in flights:
            fl.rail()
    ladders = not flights
    bays = ((1, pa - 1), (pa + 1, pb - 1), (pb + 1, w - 2))
    out = {'hearths': []}
    for f in range(floors):
        yf = y0 + 5 * f
        if f == 0:
            plan = ['dining', 'foyer', 'study']
        elif f == 1:
            plan = ['bedroom', 'audience', 'bedroom']
        else:
            plan = [r.choice(('bedroom', 'bedroom', 'nursery', 'study')), 'gallery', 'bedroom']
        for i, ((a, b), purpose) in enumerate(zip(bays, plan)):
            loot = 'house_' + S.id if purpose in ('bedroom', 'study', 'dining') else None
            R = Room(v, S, a, 1, b, e - 1, yf, purpose, rk, loot=loot)
            if i == 1:
                reserve_flights(R, flights, f)
            if ladders and i == 2 and f < floors - 1:
                place_ladder(R, yf + 5)
            if purpose == 'audience':
                audience(R, (lord, rank) if f == 1 and lord else None, treasury + '_' + S.id)
            elif purpose == 'study' and f == 0:
                study(R)
                if extra:
                    c = R.npc_spot()
                    if c:
                        v.npc(c[0], yf, c[1], S.faction, extra[0], max(2, rank - 1))
            else:
                PROGRAMS[purpose](R)
            for role, cells in R.placed:
                if role == 'hearth' and len(out['hearths']) < 2 and not any(abs(c[0] - h[0]) + abs(c[1] - h[1]) < 3 for c in [cells[len(cells) // 2]] for h in out['hearths']):
                    c = cells[len(cells) // 2]
                    out['hearths'].append((c[0], c[1], yf))
                    flue(v, S, c[0], c[1], yf + max(R.head[c], 4), top)      # the stack rises through the rooms above before they are furnished
    return out


# ================================================================ the palace wings
def palace_wings(v, S, w, d, y0, floors, top, a, b, rank, wm):
    """The two wings of a palace beside the throne hall: each storey is a suite of rooms in a row along the wing, separated by walls with
    doorways, entered from a stair hall at the front where flights of stairs climb floor by floor. Returns {'hearths': [...]}"""
    r = v.r
    K = kit_of(S)
    rk = 5 if rank >= 5 else max(3, rank)
    out = {'hearths': []}
    zA = d - 2
    # row boundaries: a front stair hall 8 deep, then rooms of 7..9 rows, never on a window row (every third from 2)
    cuts = []
    z = zA - 8
    while z - 6 >= 2:
        zz = z
        while zz % 3 == 2:
            zz -= 1
        cuts.append(zz)
        z = zz - r.randint(7, 9)
    ranges = []
    top_z = zA
    for zz in cuts:
        ranges.append((zz + 1, top_z))
        top_z = zz - 1
    ranges.append((1, top_z))                     # the last room at the back
    wings = (('w', 1, a - 1, 1), ('e', b + 1, w - 2, -1))
    flights = {}
    for name, x1, x2, side in wings:
        fl = []
        if floors >= 2:
            for f in range(floors - 1):
                col = (x1 + 4 + f % 2) if side == 1 else (x2 - 4 - f % 2)     # beside the corner tower, not inside it
                z0, dz = (zA - 1, -1) if f % 2 == 0 else (ranges[0][0] + 1, 1)
                fl.append(Flight(v, S, col, z0, dz, y0 + 5 * f, side))
            for q in fl:
                q.rail()
        flights[name] = fl
    for f in range(floors):
        yf = y0 + 5 * f
        for name, x1, x2, side in wings:
            # partitions with a two-wide doorway, alternating between the outer and the inner end
            for i, zz in enumerate(cuts):
                v.fill(x1, yf, zz, x2, yf + 3, zz, wm)
                dx = x1 + 1 if (i + (name == 'e')) % 2 == 0 else x2 - 2
                v.air(dx, yf, zz, dx + 1, yf + 2, zz)
                v.put(dx, yf + 3, zz, S.trim)
                v.put(dx + 1, yf + 3, zz, S.trim)
            if f == 0:
                plan = ['gallery'] + (['kitchen', 'dining', 'storeroom'] if name == 'w' else ['living', 'study', 'chapel'])
            elif f == 1:
                plan = ['gallery', 'bedroom', 'bedroom', 'study'] if name == 'w' else ['gallery', 'living', 'bedroom', 'bedroom']
            else:
                plan = ['gallery'] + [r.choice(('bedroom', 'bedroom', 'servants', 'nursery')) for _ in ranges[1:]]
            for i, (z1, z2) in enumerate(ranges):
                purpose = plan[i] if i < len(plan) else 'bedroom'
                loot = 'house_' + S.id if purpose in ('bedroom', 'study', 'dining') else None
                R = Room(v, S, x1, z1, x2, z2, yf, purpose, rk, loot=loot)
                if i == 0:
                    reserve_flights(R, flights[name], f)
                if purpose == 'chapel':
                    PROGRAMS['study'](R)
                else:
                    PROGRAMS[purpose](R)
                if f == 0 and purpose in ('dining', 'study'):
                    c = R.npc_spot()
                    if c:
                        v.npc(c[0], yf, c[1], S.faction, 'merchant' if purpose == 'dining' else 'alchemist', rank - 1)
                for role, cells in R.placed:
                    if role == 'hearth' and len(out['hearths']) < 8:
                        c = cells[len(cells) // 2]
                        if not any(abs(c[0] - h[0]) + abs(c[1] - h[1]) < 3 and h[2] == yf for h in out['hearths']):
                            out['hearths'].append((c[0], c[1], yf))
                            flue(v, S, c[0], c[1], yf + max(R.head[c], 4), top)
    return out



# ================================================================ the cabin
def cottage(R):
    """One-room dwelling: a table with seats, a kitchen run, a hutch, sacks, a rug and a lamp; the hearth is part of the shell."""
    K, rk = R.kit, R.rank
    R.table_set('table', 2, 4 if R.big(30) else 2, top=candle('', 2, True))
    R.wall_run('counter', [lambda f: [(0, st('smoker', facing=f, lit=False))], lambda f: [(0, 'water_cauldron|level=3')],
                           lambda f: [(0, 'crafting_table')], lambda f: [(0, st('barrel', facing='up'))]], 3, 1, window=True, min_len=2)
    R.wall_piece('hutch', lambda f: K.hutch(f), 1, 1, 'any', window=True)
    R.wall_piece('sacks', lambda f: K.sacks(f) or K.barrel(), 1, 1, 'any', window=True)
    R.wall_piece('bench', lambda f: K.bench(f), 1, 1, 'mid', window=True)
    if R.loot_table:
        R.chest(R.loot_table)
    R.rug(2, 2)
    R.light('pendant')
    R.sconces(1)


PROGRAMS['cottage'] = cottage


def cabin_interior(v, S, w, e, G, role, rank):
    """A cabin whose logs, hearth and roof are built: the ladder first, then the ground room (a shop floor when it keeps a trade, a cottage
    otherwise) and the sleeping loft under the roof."""
    rk = max(1, min(3, BASE_RANK.get(S.id, 2) + (rank - 2) - 1))
    y0 = G + 1
    ground = Room(v, S, 1, 1, w - 2, e - 1, y0, 'cottage', rk, loot='house_' + S.id)
    if role:
        shop_floor(v, S, w, e, y0, role, rank, rk, w // 2, 1, ())
    else:
        PROGRAMS['cottage'](ground)
    # the ladder to the loft goes on a wall that is still reachable, where the loft has head room above it
    loft = Room(v, S, 1, 1, w - 2, e - 1, G + 6, 'bedroom', rk, loot='house_' + S.id)
    lad = place_ladder(Room(v, S, 1, 1, w - 2, e - 1, y0, 'cottage', rk), G + 6, upper=loft)
    arrive(loft, lad)
    PROGRAMS['bedroom'](loft)
