"""Room-by-room engine for castles, cathedrals, keeps, forts and the giant dungeons (the grammar of tools/furnish.py, for halls and dungeons).

Where furnish.py reads a town house and furnishes it, this module works on any template object that has the structures.T
interface (`.b` block dict, `.tiles`, `.put`, `.at`, `.ent`, `.r`): a dungeon still in memory (tools/dungeons.py calls
dungeon_dress.dress before it cuts the pieces) or a single template loaded from its NBT (tools/castle_dress.py).

A **Zone** is a floor rectangle at a floor level with a purpose (`kind`). Building it:

  1. the zone READS the shell: which cells are free floor, which touch a wall, which are windows, where the openings are.
     Openings reserve a hard path (the opening and the cell inside it) so a doorway can never be blocked;
  2. a recipe places pieces by rule (against a wall, in rows facing an altar, around a table, under a light). Every piece
     is validated (free cells, floor under it, not reserved) and registers the cell a player must be able to stand on to
     use it (the front of a chest, of an altar, of a lectern);
  3. `Zone.finish()` flood-fills the walkable floor from the openings; any piece whose access cell cannot be reached is
     UNDONE (its blocks are restored), so a recipe can never shut a room;
  4. the zone is recorded (kind, rectangle, furniture count) in tools/rooms_log/<structure>.json for audit_structures.py.

Recipes: throne_hall, feast_hall, armory, barracks, nave (pews, aisle runner, choir stalls), side_chapel, scriptorium, laboratory, kitchen,
cellar, cell_block, treasury, war_room, bedchamber, ossuary_room, shrine, antechamber, sacristy, baptistery, crossing, watch_room, gallery_hall.

Passes over a whole template (any rooms): `lamp_posts` (light so no walkable indoor cell stays at block light 0),
`settle_chests` (a chest never stands in the open: it moves to a wall cell with a free front), `orient_props` (back-to-wall
props turn their back to the wall), `spawner_dais` (a spawner gets a plinth and a cleared 5x5 base), `clear_doors`.
All random choices use the zone's own seeded stream.
"""
import json
import math
import random
import re
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as SK  # noqa: E402
import furnish as F  # noqa: E402
from structures import n, st, stairs, slab, candle  # noqa: E402
from nbtlib import Compound, String, Int  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / 'tools/rooms_log'
DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
LEFT = {'north': 'west', 'west': 'south', 'south': 'east', 'east': 'north'}
RIGHT = {v: k for k, v in LEFT.items()}
BS = ROOT / 'src/main/resources/assets/noctis/blockstates'
_props = {}


def props_of(name):
    """Property names of a Noctis block (read from its blockstate file)."""
    if name not in _props:
        p = BS / (name + '.json')
        out = set()
        if p.is_file():
            d = json.loads(p.read_text(encoding='utf-8'))
            for k in (d.get('variants') or {}):
                out |= {kv.split('=')[0] for kv in k.split(',') if '=' in kv}
            for m in d.get('multipart') or []:
                w = m.get('when') or {}
                for kk in w.get('OR', [w]) if isinstance(w, dict) else []:
                    out |= set(kk)
        _props[name] = out
    return _props[name]


def have(name):
    return (BS / (name + '.json')).is_file()


def B(name, facing='north', upper=False, lit=True, **kw):
    """State string of a Noctis block with exactly the properties it has; vanilla names pass through with kw."""
    if ':' in name or not have(name):
        return st(name.split(':')[-1], **({'facing': facing} if 'facing' in kw else {}), **{k: v for k, v in kw.items() if k != 'facing'}) if kw else name
    if name in F.kinds():
        return F.piece(name, facing, lit, upper)
    pr = props_of(name)
    d = {}
    if 'facing' in pr:
        d['facing'] = facing
    if 'half' in pr:
        d['half'] = 'upper' if upper else 'lower'
    if 'lit' in pr:
        d['lit'] = 'true' if lit else 'false'
    for k, v in kw.items():
        if k in pr:
            d[k] = str(v).lower() if isinstance(v, bool) else str(v)
    return n(name) + ('|' + ','.join(f'{k}={v}' for k, v in sorted(d.items())) if d else '')


def is_tall(name):
    return name in F.kinds() and F.kinds()[name].startswith('TALL')


def base(k):
    return F.base(k)


def isair(k):
    return k is None or base(k) in ('air', 'cave_air', 'void_air')


WINDOWISH = re.compile(r'(pane|glass|bars|stained|lancet|window|lattice)')
SOFT = re.compile(r'(carpet|rug|candle|cobweb|vine|skull_candles|bone_pile|scattered_bones|spilled_blood|blood_pool|blood_drip|moss$|fern|grass|flower|rubble|'
                  r'dust|petal|lichen|skeleton_remains|rib_bones|slumped|pressure_plate|string|snow$)')


ICE = re.compile(r'(packed_sorrow_ice|sorrow_ice|wailing_ice|packed_ice|blue_ice|^ice$)')   # solid blocks the cull test calls see-through


def is_wall(k):
    """A full block a piece can stand against (not glass, bars, a door or a plant)."""
    if k is None or isair(k):
        return False
    b = base(k)
    return not WINDOWISH.search(b) and not re.search(r'(_door$|trapdoor|leaves|_gate$|chain|ladder)', b) and (SK.full_cube(k) or ICE.search(b) is not None)


def is_window(k):
    return k is not None and bool(WINDOWISH.search(base(k)))


# ---------------------------------------------------------------- the palette of each architectural style
def pal(style):
    s = style
    P = dict(
        pew=s + '_pew_middle' if have(s + '_pew_middle') else 'chapel_pew', banner=s + '_banner' if have(s + '_banner') else 'vesper_banner',
        plinth=s + '_plinth' if have(s + '_plinth') else None, sconce=s + '_sconce' if have(s + '_sconce') else 'vesper_sconce',
        brazier=s + '_brazier' if have(s + '_brazier') else 'bloodfire_brazier', armchair=s + '_armchair' if have(s + '_armchair') else 'velvet_chair',
        desk=s + '_desk' if have(s + '_desk') else 'vesper_desk', bookcase=s + '_bookcase' if have(s + '_bookcase') else 'vesper_bookcase',
        chandelier=s + '_grand_chandelier' if have(s + '_grand_chandelier') else 'great_chandelier',
        carpet=s + '_carpet' if have(s + '_carpet') else 'vesper_carpet', coffin=s + '_coffin' if have(s + '_coffin') else 'vesper_coffin',
        lectern=s + '_reading_lectern' if have(s + '_reading_lectern') else 'vesper_reading_lectern',
        statue=dict(vesper='vesper_weeping_statue', pale='pale_angel_statue', penitent='penitent_monk_statue', frost='frost_wolf_statue').get(s, 'vesper_weeping_statue'),
        altar='bloodied_altar', candelabra='gothic_candelabra', throne='velvet_throne', table='dining_table', chair='velvet_chair',
        bed=s + '_canopy_bed' if have(s + '_canopy_bed') else None, wardrobe='vesper_wardrobe', bunk='dawn_bunk_bed',
        weapon_rack='weapon_rack', rifle_rack='dawn_rifle_rack', armour='dawn_armour_stand', dummy='dawn_training_dummy')
    return P


# ---------------------------------------------------------------- the plan of one template
class Plan:
    def __init__(s, t, sid, style='vesper', seed=None):
        s.t, s.sid, s.style = t, sid, style
        s.P = pal(style)
        s.zones = []
        s.hidden = []
        s.occ = set()
        s.rng = random.Random(seed if seed is not None else sum(map(ord, sid)) * 131)

    def zone(s, x1, z1, x2, z2, y, kind, style=None, h=None, seed=0, listed=True):
        z = Zone(s, x1, z1, x2, z2, y, kind, style, h, seed)
        s.zones.append(z)
        if not listed:
            s.zones.pop()
            s.hidden.append(z)
        return z

    def dump(s, extra=()):
        LOG.mkdir(exist_ok=True)
        rooms = [dict(kind=z.kind, x1=z.x1, z1=z.z1, x2=z.x2, z2=z.z2, y1=z.y, y2=z.y + z.h, pieces=z.items, asked=z.asked, undone=z.undone) for z in s.zones]
        rooms += list(extra)
        (LOG / (s.sid + '.json')).write_text(json.dumps({'rooms': rooms}, indent=1))


_UNDO_DEBUG = bool(__import__('os').environ.get('NOCTIS_ST_DEBUG'))


class Zone:
    def __init__(s, plan, x1, z1, x2, z2, y, kind, style=None, h=None, seed=0):
        s.plan, s.t = plan, plan.t
        s.x1, s.z1, s.x2, s.z2, s.y, s.kind = x1, z1, x2, z2, y, kind
        s.style = style or plan.style
        s.P = pal(s.style) if style else plan.P
        s.r = random.Random(seed if seed else plan.rng.random() * 1e9 + x1 * 7 + z1 * 13)
        s.reserved = set()
        s.hard = set()
        s.access = []          # (x, z, piece id) cells a player must reach
        s.pieces = {}          # id -> list of (pos, old key, old tile)
        s.entries = []         # inside cells next to an opening
        s.items = 0
        s.asked = 0
        s.undone = 0
        s.mask = None          # optional set of (x, z): a round room (tower) is a rectangle with a mask, cells outside it are never free
        s.h = h or s.measure_height()
        s.scan()

    # ---- reading the shell
    def measure_height(s):
        t = s.t
        cx, cz = (s.x1 + s.x2) // 2, (s.z1 + s.z2) // 2
        best = 0
        for x, z in ((cx, cz), (s.x1, s.z1), (s.x2, s.z2), (s.x1, s.z2), (s.x2, s.z1)):
            for k in range(2, 40):
                if is_wall(t.at(x, s.y + k, z)):
                    best = max(best, k)
                    break
        return best or 6

    def inside(s, x, z):
        return s.x1 <= x <= s.x2 and s.z1 <= z <= s.z2

    def cells(s):
        return [(x, z) for x in range(s.x1, s.x2 + 1) for z in range(s.z1, s.z2 + 1)]

    def ground(s, x, z):
        k = s.t.at(x, s.y, z)
        return k is not None and not isair(k) and not SOFT.search(base(k)) and not re.search(r'(water|lava|fire)', base(k)) and \
            (SK.full_cube(k) or ICE.search(base(k)) is not None or 'slab' in base(k) and 'type=top' in k or 'stairs' in base(k) and 'half=top' in k or re.search(r'(trapdoor|campfire)', base(k)) is None and False)

    def air2(s, x, z, h=2):
        return all(isair(s.t.at(x, s.y + k, z)) or SOFT.search(base(s.t.at(x, s.y + k, z)) or '') for k in range(1, h + 1))

    def free(s, x, z, h=1):
        """A cell a piece of height h may take: floor under it, air over it, not occupied or reserved."""
        if not s.inside(x, z) or (x, s.y, z) in s.plan.occ or (x, z) in s.hard or (s.mask is not None and (x, z) not in s.mask):
            return False
        t = s.t
        if not s.ground(x, z):
            return False
        for k in range(1, max(h, 1) + 1):
            c = t.at(x, s.y + k, z)
            if not (isair(c) or (k == 1 and SOFT.search(base(c) or ''))):
                return False
        return isair(t.at(x, s.y + max(h, 2), z)) or h >= 2 or True

    def walkable(s, x, z):
        return s.inside(x, z) and (s.mask is None or (x, z) in s.mask) and s.ground(x, z) and s.air2(x, z)

    def wall_dirs(s, x, z, h=1):
        """Directions whose neighbour is a wall over the whole height h (a piece may lean on it)."""
        out = []
        for d, (dx, dz) in DIRS.items():
            if all(is_wall(s.t.at(x + dx, s.y + k, z + dz)) for k in range(1, h + 1)):
                out.append(d)
        return out

    def window_dirs(s, x, z):
        return [d for d, (dx, dz) in DIRS.items() if any(is_window(s.t.at(x + dx, s.y + k, z + dz)) for k in (1, 2, 3))]

    def scan(s):
        """Find the openings. A run of up to 4 open boundary cells is a doorway (its cells and two cells inside it are kept clear);
        a longer open run is an open side (an arcade bay or a nave edge): no reservation, but its cells start the reachability fill."""
        t = s.t
        for d, (dx, dz) in DIRS.items():
            edge = s.edge(d, 0)
            flags = []
            for (x, z) in edge:
                ox, oz = x + dx, z + dz
                flags.append(not s.inside(ox, oz) and isair(t.at(ox, s.y + 1, oz)) and isair(t.at(ox, s.y + 2, oz)) and s.walkable(x, z))
            i = 0
            while i < len(edge):
                if not flags[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(edge) and flags[j + 1]:
                    j += 1
                run = edge[i:j + 1]
                for x, z in run:
                    s.entries.append((x, z, d))
                if len(run) <= 4:
                    for x, z in run:
                        for k in range(0, 3):
                            s.hard.add((x - dx * k, z - dz * k))
                i = j + 1

    # ---- placing
    def _mark(s, pid, pos):
        s.pieces.setdefault(pid, []).append((pos, s.t.b.get(pos), s.t.tiles.get(pos)))

    def put(s, x, z, key, h=1, access=None, upper=None, pid=None, dy=0):
        """Place key (and `upper` over it for tall pieces) on the free cell. access: the cell a player stands on to use it."""
        hh = 2 if upper else h
        if not s.free(x, z, hh):
            return False
        pid = pid or (x, z, key)
        t = s.t
        pos = (x, s.y + 1 + dy, z)
        s._mark(pid, pos)
        t.put(*pos, key)
        if upper:
            s._mark(pid, (x, s.y + 2 + dy, z))
            t.put(x, s.y + 2 + dy, z, upper)
        s.plan.occ.add((x, s.y, z))
        if access:
            s.access.append((access[0], access[1], pid))
        s.items += 1
        return True

    def piece(s, x, z, name, facing, access=None, lit=True):
        """A mod prop (tall pieces get both halves). A back-to-wall prop is refused unless a wall stands behind it over its whole height."""
        if BACK_TO_WALL.search(name) and facing in OPP:
            bx, bz = s.ahead(x, z, OPP[facing])
            if not all(is_wall(s.t.at(bx, s.y + k, bz)) for k in range(1, (2 if is_tall(name) else 1) + 1)):
                return False
        if is_tall(name):
            return s.put(x, z, B(name, facing, False, lit), upper=B(name, facing, True, lit), access=access)
        return s.put(x, z, B(name, facing, lit=lit), access=access)

    def ahead(s, x, z, d, k=1):
        dx, dz = DIRS[d]
        return x + dx * k, z + dz * k

    def at_wall(s, name, d, along, inset=0, lit=True, access=True, h=None):
        """Piece against the wall in direction d at index `along` of that edge; its front faces the room."""
        cells = s.edge(d, inset)
        if not (0 <= along < len(cells)):
            return False
        x, z = cells[along]
        f = OPP[d]
        return s.piece(x, z, name, f, access=s.ahead(x, z, f) if access else None, lit=lit)

    def edge(s, d, inset=0):
        """Cells along the edge on side d (the wall lies in direction d), ordered west to east or north to south."""
        if d == 'north':
            return [(x, s.z1 + inset) for x in range(s.x1, s.x2 + 1)]
        if d == 'south':
            return [(x, s.z2 - inset) for x in range(s.x1, s.x2 + 1)]
        if d == 'west':
            return [(s.x1 + inset, z) for z in range(s.z1, s.z2 + 1)]
        return [(s.x2 - inset, z) for z in range(s.z1, s.z2 + 1)]

    def center(s):
        """The middle of the room, moved to the freest spot near it when a spine, a column or a stair sits in the middle."""
        c = getattr(s, '_center', None)
        if c is None:
            gx, gz = (s.x1 + s.x2) // 2, (s.z1 + s.z2) // 2
            best = None
            for x in range(max(s.x1 + 2, gx - 6), min(s.x2 - 1, gx + 7)):
                for z in range(max(s.z1 + 2, gz - 6), min(s.z2 - 1, gz + 7)):
                    n = sum(1 for a in range(-3, 4) for b in range(-3, 4) if s.free(x + a, z + b, 1))
                    sc = (n, -abs(x - gx) - abs(z - gz))
                    if best is None or sc > best[0]:
                        best = (sc, x, z)
            c = s._center = (best[1], best[2]) if best else (gx, gz)
        return c

    def nest(s, rad=2):
        """Reserve a (2*rad+1) square of free walkable floor, as far from the openings as the room allows, for a spawner and its base."""
        best = None
        cx, cz = s.center()
        for x, z in s.cells():
            sq = [(x + a, z + b) for a in range(-rad, rad + 1) for b in range(-rad, rad + 1)]
            if not all(s.inside(a, b) and s.free(a, b, 2) for a, b in sq):
                continue
            far = min([abs(x - ex) + abs(z - ez) for ex, ez, _ in s.entries] or [9])
            score = (min(far, 6) // 3, abs(x - cx) + abs(z - cz))
            if best is None or score > best[0]:
                best = (score, x, z, sq)
        if best is None and rad > 1:
            return s.nest(rad - 1)
        if best is None:
            return None
        for a, b in best[3]:
            s.plan.occ.add((a, s.y, b))
        s.nest_at = (best[1], best[2])
        return s.nest_at

    def long_axis(s):
        """The axis the room runs along. Normally its longer side, but when only one pair of opposite sides stands against walls (a transept bay whose
        short ends open onto the next bay) the axis runs along that pair, so wall-bound furniture still finds its walls."""
        a = getattr(s, '_axis', None)
        if a is None:
            def cover(d):
                cells = s.edge(d, 0)
                hit = sum(1 for x, z in cells if is_wall(s.t.at(s.ahead(x, z, d)[0], s.y + 1, s.ahead(x, z, d)[1])) and is_wall(s.t.at(s.ahead(x, z, d)[0], s.y + 2, s.ahead(x, z, d)[1])))
                return hit / max(1, len(cells))
            ns = (cover('north') + cover('south')) / 2
            we = (cover('west') + cover('east')) / 2
            a = 'x' if (s.x2 - s.x1) >= (s.z2 - s.z1) else 'z'
            if ns >= .5 and we < .3:
                a = 'x'
            elif we >= .5 and ns < .3:
                a = 'z'
            s._axis = a
        return a

    def wall_slots(s, h=1, window_ok=True, gap=0):
        """(x, z, d): free cells against a wall (d = the wall's direction), in a seeded order."""
        out = []
        for x, z in s.cells():
            if not s.free(x, z, h):
                continue
            for d in s.wall_dirs(x, z, h):
                if not window_ok and d in s.window_dirs(x, z):
                    continue
                fx, fz = s.ahead(x, z, OPP[d])
                if s.inside(fx, fz) and s.walkable(fx, fz):
                    out.append((x, z, d))
                    break
        s.r.shuffle(out)
        return out

    def run(s, name, d, count, inset=0, start=None, step=1, tall=None, lit=True, skip=()):
        """A run of the same prop along edge d (a bookcase wall, a row of racks)."""
        cells = s.edge(d, inset)
        placed = 0
        i = start if start is not None else 1
        while i < len(cells) - 1 and placed < count:
            x, z = cells[i]
            if i not in skip and s.piece(x, z, name, OPP[d], access=s.ahead(x, z, OPP[d]), lit=lit):
                placed += 1
            i += step
        return placed

    def light_post(s, x, z, lantern_block=None):
        """A 2-high lamp post (a wall block with a lantern on it)."""
        wall = s.t_wall()
        if s.free(x, z, 2):
            return s.put(x, z, wall, h=2, upper=lantern_block or 'lantern|hanging=false')
        return False

    def t_wall(s):
        return {'pale': 'diorite_wall', 'frost': 'cobbled_deepslate_wall', 'dawn': 'stone_brick_wall', 'cinder': 'blackstone_wall',
                'penitent': 'stone_brick_wall'}.get(s.style, 'polished_blackstone_brick_wall')

    def carpet(s, cells, color=None, edge=False):
        c = color or {'vesper': 'red_carpet', 'thorn': 'purple_carpet', 'pale': 'white_carpet', 'frost': 'light_blue_carpet', 'dawn': 'orange_carpet', 'cinder': 'gray_carpet',
                      'penitent': 'brown_carpet', 'ashen': 'black_carpet'}.get(s.style, 'red_carpet')
        for x, z in cells:
            if s.inside(x, z) and s.ground(x, z) and isair(s.t.at(x, s.y + 1, z)) and (x, s.y, z) not in s.plan.occ:
                s.t.put(x, s.y + 1, z, c)

    # ---- validation
    def finish(s):
        """Flood fill from the openings; undo every piece whose access cell is unreachable. Returns the number undone."""
        s.asked = max(s.asked, s.items)
        if not s.access:
            return 0
        starts = [(x, z) for x, z, d in s.entries if s.walkable(x, z)]
        if not starts:   # an entry outside a round room's mask (the door or the ladder front): its walkable neighbours inside the room start the fill
            starts = [(x + dx, z + dz) for x, z, d in s.entries for dx, dz in DIRS.values() if s.walkable(x + dx, z + dz)]
        if not starts:
            starts = [max(s.cells(), key=lambda c: s.walkable(*c))]
        changed = True
        while changed:
            changed = False
            seen = set()
            dq = deque(c for c in starts if s.walkable(*c))
            seen.update(dq)
            while dq:
                x, z = dq.popleft()
                for dx, dz in DIRS.values():
                    c = (x + dx, z + dz)
                    if c not in seen and s.walkable(*c):
                        seen.add(c)
                        dq.append(c)
            for ax, az, pid in list(s.access):
                if (ax, az) not in seen and s.inside(ax, az) and s.ground(ax, az) and pid in s.pieces:
                    s.undo(pid)
                    changed = True
                    break
        return s.undone

    def undo(s, pid):
        if _UNDO_DEBUG and isinstance(pid, tuple) and pid and pid[0] == 'st':
            print('   undo station', pid, 'zone', s.kind, flush=True)
        for pos, old, tile in s.pieces.pop(pid, []):
            cur = s.t.tiles.get(pos)
            if cur is not None and str(cur.get('id')) in ('minecraft:chest', 'minecraft:barrel') and hasattr(s.t, 'stats'):
                s.t.stats['chests'] -= 1
            if old is None:
                s.t.b.pop(pos, None)
            else:
                s.t.b[pos] = old
            if tile is not None:
                s.t.tiles[pos] = tile
            else:
                s.t.tiles.pop(pos, None)
            s.plan.occ.discard((pos[0], s.y, pos[2]))
        s.access = [a for a in s.access if a[2] != pid]
        s.items -= 1
        s.undone += 1


def split_by_walls(t, x1, z1, x2, z2, y, min_cells=24):
    """Cut a room's inner rectangle along interior wall lines (a spine, a long partition): a row or a column of which 70 percent is wall over two
    layers is a line. Returns the rectangles on either side (the line itself excluded); a rectangle with no line in it comes back whole."""
    def wallish(x, z):
        return is_wall(t.at(x, y + 1, z)) and is_wall(t.at(x, y + 2, z))
    for z in range(z1 + 3, z2 - 2):
        if sum(1 for x in range(x1, x2 + 1) if wallish(x, z)) >= 0.7 * (x2 - x1 + 1):
            return split_by_walls(t, x1, z1, x2, z - 1, y, min_cells) + split_by_walls(t, x1, z + 1, x2, z2, y, min_cells)
    for x in range(x1 + 3, x2 - 2):
        if sum(1 for z in range(z1, z2 + 1) if wallish(x, z)) >= 0.7 * (z2 - z1 + 1):
            return split_by_walls(t, x1, z1, x - 1, z2, y, min_cells) + split_by_walls(t, x + 1, z1, x2, z2, y, min_cells)
    return [(x1, z1, x2, z2)] if (x2 - x1 + 1) * (z2 - z1 + 1) >= min_cells else []


def flatten_walls(t, x1, z1, x2, z2, y, h, depth=2):
    """Take the pilasters and buttresses off the inside of a room's walls so wall-bound furniture (bunks, racks, bookcases, cells) has a flat face:
    every full block within `depth` cells of the rectangle's edge that is joined to the perimeter wall through full blocks, from y+1 up to the ceiling,
    is removed (block entities are never touched). Free-standing columns in the middle of the room stay."""
    def solid(x, zz, yy):
        k = t.at(x, yy, zz)
        if k is None or isair(k) or (x, yy, zz) in t.tiles:
            return False
        b = base(k)
        return is_wall(k) or (SK.full_cube(k) is False and re.search(r'(ice|slate|stone|brick|bone|obsidian|purpur|basalt|tuff|nightstone|ivor|vein|marrow)', b) is not None
                              and not re.search(r'(slab|stairs|wall$|fence|pane|bars|door|lantern|candle|sconce|torch|brazier|rod|chain)', b) and not WINDOWISH.search(b))
    inside = lambda x, zz: x1 <= x <= x2 and z1 <= zz <= z2
    ring = set()
    for x in range(x1 - 1, x2 + 2):
        for zz in range(z1 - 1, z2 + 2):
            if not inside(x, zz) and solid(x, zz, y + 1):
                ring.add((x, zz))
    seen = set()
    dq = deque(ring)
    gone = 0
    while dq:
        x, zz = dq.popleft()
        for dx, dz in DIRS.values():
            c = (x + dx, zz + dz)
            if c in seen or not inside(*c):
                continue
            if min(c[0] - x1, x2 - c[0], c[1] - z1, z2 - c[1]) >= depth:
                continue
            if solid(c[0], c[1], y + 1) and solid(c[0], c[1], y + 2):
                seen.add(c)
                dq.append(c)
    for x, zz in seen:
        # a column that holds a flight of stairs (below the corbel layers) is a staircase wall, not a pilaster: it stays
        if any(t.at(x, yy, zz) and re.search(r'(stairs|ladder|_door$)', base(t.at(x, yy, zz))) for yy in range(y + 1, y + h - 2)):
            continue
        if any(t.at(x + dx, yy, zz + dz) and re.search(r'(stairs|ladder|_door$)', base(t.at(x + dx, yy, zz + dz))) for dx, dz in DIRS.values() for yy in range(y + 1, y + h - 2)):
            continue
        for yy in range(y + 1, y + h):
            if solid(x, zz, yy) or (t.at(x, yy, zz) and 'stairs' in base(t.at(x, yy, zz)) and (x, yy, zz) not in t.tiles):
                t.b[(x, yy, zz)] = 'air'
                gone += 1
    return gone


# ================================================================ furniture groups (used by the recipes)
def table_set(z, x, zz, axis, length, chairs=True, name=None, candles=True, cloth=None):
    """A long table from (x, zz) along axis with chairs on both long sides and a head chair at each end.
    All cells are checked first so a table is placed whole or not at all."""
    name = name or z.P['table']
    dx, dz = (1, 0) if axis == 'x' else (0, 1)
    cells = [(x + dx * i, zz + dz * i) for i in range(length)]
    if not all(z.free(a, b, 1) for a, b in cells):
        return False
    side_a = 'south' if axis == 'x' else 'east'
    side_b = OPP[side_a]
    chair_cells = []
    if chairs:
        for a, b in cells:
            for sd in (side_a, side_b):
                ca, cb = z.ahead(a, b, sd)
                if z.free(ca, cb, 1):
                    chair_cells.append((ca, cb, sd))
    for i, (a, b) in enumerate(cells):
        z.put(a, b, B(name, 'east' if axis == 'x' else 'south'), pid=('tbl', x, zz))
        if candles and i % 3 == 1 and isair(z.t.at(a, z.y + 2, b)):
            z.t.put(a, z.y + 2, b, candle('', 3, True))
    for ca, cb, sd in chair_cells:
        z.put(ca, cb, B(z.P['chair'], OPP[sd]), pid=('ch', ca, cb))
    return True


def bed_pair(z, x, zz, head, side=None):
    """A two-cell vanilla bed with its head against the wall in direction `head`. `side` = (dx, dz) puts the access cell beside the foot instead of beyond it
    (the beds of a barracks have a trunk at the foot, so the bed is entered from the lane between two beds)."""
    fx, fz = z.ahead(x, zz, OPP[head])
    if not (z.free(x, zz) and z.free(fx, fz)):
        return False
    col = {'vesper': 'red', 'thorn': 'purple', 'pale': 'white', 'frost': 'light_blue', 'dawn': 'orange', 'cinder': 'gray', 'penitent': 'brown', 'ashen': 'black'}.get(z.style, 'red')
    z.put(x, zz, st(col + '_bed', facing=OPP[head], part='head', occupied=False), pid=('bed', x, zz))
    z.put(fx, fz, st(col + '_bed', facing=OPP[head], part='foot', occupied=False), pid=('bed', x, zz), access=None)
    z.access.append(((fx + side[0], fz + side[1]) if side else z.ahead(fx, fz, OPP[head])) + (('bed', x, zz),))
    return True


def banner_wall(z, x, zz, d, y=3, name=None):
    """A banner hung on the wall cell's face: placed on the room side of the wall at height y over the floor."""
    name = name or z.P['banner']
    wx, wz = z.ahead(x, zz, d)
    if is_wall(z.t.at(wx, z.y + y, wz)) and isair(z.t.at(x, z.y + y, zz)) and isair(z.t.at(x, z.y + y - 1, zz)) and (x, zz) not in z.hard:
        z.t.put(x, z.y + y, zz, B(name, OPP[d]))
        return True
    return False


def hang_light(z, x, zz, drop=None, big=False):
    """A chain with a lantern (or a chandelier) hung from the ceiling over (x, zz)."""
    t = z.t
    top = None
    for k in range(3, z.h + 3):
        if is_wall(t.at(x, z.y + k, zz)):
            top = z.y + k
            break
    if top is None:
        return False
    if big and top - z.y >= 8:
        y = top - 1
        if all(isair(t.at(x, yy, zz)) for yy in range(top - 4, top)):
            for yy in range(top - 1, top - 4, -1):
                t.put(x, yy, zz, 'iron_chain|axis=y')
            t.put(x, top - 4, zz, B(z.P['chandelier'], 'north'))
            return True
        return False
    # z.y is the floor row, so a body stands in z.y+1 and z.y+2 and a hanging lantern (its body starts a sixteenth above the bottom of its cell) at z.y+2
    # stops a 1-wide passage and hits the head of a player walking under it: with room to spare it hangs at z.y+3 or higher (a space with less than that gets no hanging lamp)
    if top - z.y < 4:
        return False        # a 3-high space (a doorway, a low passage): the lamp would hang at head height, the lamp-post pass of dungeon_dress lights it instead
    drop = drop if drop is not None else max(min(top - z.y - 4, 3), 0)
    for yy in range(top - 1, top - 1 - max(drop, 0), -1):
        if not isair(t.at(x, yy, zz)):
            return False
    for yy in range(top - 1, top - 1 - max(drop, 0), -1):
        t.put(x, yy, zz, 'iron_chain|axis=y')
    t.put(x, top - 1 - max(drop, 0), zz, 'lantern|hanging=true' if z.style != 'penitent' else 'soul_lantern|hanging=true')
    return True


def bays(z, d, seq, pitch=3, start=1, skip=0):
    """Wall bays: along the edge in direction d, every `pitch` cells the next item of seq stands against the wall facing the room.
    An item is a Noctis prop name, ('v', state) for a vanilla state string, or ('banner',) for a wall banner. Returns the number placed."""
    cells = z.edge(d, 0)
    k = 0
    i = start
    f = OPP[d]
    while i < len(cells) - 1:
        x, zz = cells[i]
        it = seq[k % len(seq)]
        ok = False
        ax, az = z.ahead(x, zz, f)
        if isinstance(it, tuple) and it[0] == 'banner':
            ok = banner_wall(z, x, zz, d, it[1] if len(it) > 1 else 4)
            if ok:
                z.items += 1
        elif isinstance(it, tuple) and it[0] == 'v':
            ok = z.put(x, zz, it[1].replace('{f}', f), access=(ax, az))
        elif it:
            ok = z.piece(x, zz, it, f, access=(ax, az))
        if ok or it is None:
            k += 1
            i += pitch
        else:
            i += 1
            if i - start > 3 * pitch * len(seq) + len(cells):
                break
    return k


def floor_inlay(z, cells, block):
    """Replace floor blocks (not under furniture) with an accent block."""
    for x, zz in cells:
        if z.inside(x, zz) and z.ground(x, zz) and isair(z.t.at(x, z.y + 1, zz)) and (x, z.y, zz) not in z.plan.occ:
            z.t.put(x, z.y, zz, block)


# ================================================================ recipes
def throne_hall(z, toward='north', dais=3, hall_width=7):
    """Dais with the throne against the far wall, a carpet from the dais steps to the door, braziers and candelabra on the dais, guard statues and
    banners down the long walls between the piers, a line of hanging lights over the carpet."""
    t = z.t
    d = toward
    f = OPP[d]
    edge = z.edge(d, 0)
    cx, cz = edge[len(edge) // 2]
    dx, dz = DIRS[f]
    ox, oz = -dz, dx
    half = hall_width // 2
    for k in range(dais):
        for o in range(-half, half + 1):
            x, zz = cx + dx * k + ox * o, cz + dz * k + oz * o
            if z.inside(x, zz) and z.ground(x, zz) and z.free(x, zz, 1):
                if k == dais - 1:
                    t.put(x, z.y + 1, zz, stairs('polished_blackstone_brick', d, 'bottom'))
                else:
                    t.put(x, z.y + 1, zz, 'polished_blackstone_bricks')
                z.plan.occ.add((x, z.y, zz))
    z.y += 1                                         # the dais is the floor of the throne
    tx, tz = cx + dx, cz + dz
    tname = z.P['throne'] if have(z.P['throne']) else 'velvet_throne'
    z.piece(tx, tz, tname, f)
    for o in (-2, 2):
        z.piece(tx + ox * o, tz + oz * o, z.P['brazier'], f)
    for o in (-half + 1, half - 1):
        z.piece(cx + dx * max(dais - 3, 0) + ox * o, cz + dz * max(dais - 3, 0) + oz * o, z.P['candelabra'], f)
    z.y -= 1
    run = []
    k = dais
    while z.inside(cx + dx * k, cz + dz * k):
        run += [(cx + dx * k + ox * o, cz + dz * k + oz * o) for o in (-1, 0, 1)]
        k += 1
    z.carpet(run)
    for side in (LEFT[f], RIGHT[f]):
        bays(z, side, [('banner', 4), z.P['statue'], ('banner', 4), z.P['brazier']], pitch=3, start=dais + 1)
    for k in range(dais + 3, 80, 6):
        x, zz = cx + dx * k, cz + dz * k
        if not z.inside(x, zz):
            break
        hang_light(z, x, zz, big=z.h >= 9)
    z.asked += 14
    return z


def nave(z, altar_toward='north', pews=True, aisle=2, every=2, ruin=0.0):
    """Pews in rows on both sides of a central aisle, facing the altar; the aisle carpeted; a candelabrum at the aisle end of every fourth row."""
    d = altar_toward
    across_x = d in ('north', 'south')
    lo, hi = (z.z1, z.z2) if across_x else (z.x1, z.x2)
    mid = (z.x1 + z.x2) // 2 if across_x else (z.z1 + z.z2) // 2
    placed = 0
    rows = list(range(lo, hi + 1))
    for i, r in enumerate(rows):
        if i % every:
            continue
        for u in range(mid - (z.x2 - z.x1 if across_x else z.z2 - z.z1), mid + (z.x2 - z.x1 if across_x else z.z2 - z.z1) + 1):
            if abs(u - mid) <= aisle:
                continue
            c = (u, r) if across_x else (r, u)
            if ruin and z.r.random() < ruin:   # a ruined church: pews rotted away, a few left as heaps of bones
                if z.r.random() < .25 and z.free(*c, 1):
                    z.put(c[0], c[1], 'noctis:scattered_bones', pid=('rot', *c))
                continue
            if z.inside(*c) and z.put(c[0], c[1], B(z.P['pew'], d), pid=('pew', *c)):
                placed += 1
    z.carpet([((mid + o, r) if across_x else (r, mid + o)) for r in rows for o in range(-(aisle - 1), aisle)])
    for i, r in enumerate(rows):
        if i % (every * 4) == every:
            for sgn in (-1, 1):
                u = mid + sgn * (aisle + 0)
                c = (u, r) if across_x else (r, u)
                z.piece(c[0], c[1], z.P['candelabra'], d)
    z.asked += placed
    return placed


def altar_group(z, d, kneelers=True, at=None):
    """An altar against wall d (middle of the edge) with a candelabrum either side, a crucifix over it and a kneeler in front."""
    edge = z.edge(d, 0)
    x, zz = edge[len(edge) // 2] if at is None else at
    f = OPP[d]
    ok = z.piece(x, zz, z.P['altar'], f, access=z.ahead(x, zz, f))
    if ok:
        ox, oz = DIRS[LEFT[f]]
        for o in (-2, 2):
            z.piece(x + ox * o, zz + oz * o, z.P['candelabra'], f)
        wx, wz = z.ahead(x, zz, d)
        if is_wall(z.t.at(wx, z.y + 3, wz)) and isair(z.t.at(x, z.y + 3, zz)):
            z.t.put(x, z.y + 3, zz, B('wall_crucifix', f))
        if kneelers and have('penitent_kneeler'):
            ax, az = z.ahead(x, zz, f, 2)
            z.put(ax, az, B('penitent_kneeler', d), pid=('knl', ax, az))
        z.asked += 3
    return ok


def pew_block(z, altar, rows=(3, 5, 7), width=(2, 3, 4), mid=None):
    """Short pew rows facing the altar wall: rows at the given distances from it, `width` cells either side of the centre line."""
    along = z.edge(altar, 0)
    m = along[len(along) // 2] if mid is None else mid
    f = OPP[altar]
    placed = 0
    ox, oz = DIRS[LEFT[f]]
    for k in rows:
        for o in width:
            for sgn in (-1, 1):
                x, zz = z.ahead(*m, f, k)
                x, zz = x + ox * o * sgn, zz + oz * o * sgn
                if z.put(x, zz, B(z.P['pew'], altar), pid=('pew', x, zz)):
                    placed += 1
    z.asked += placed
    return placed


def side_chapel(z, altar='west', statue=True, tombs=True):
    """A bay chapel: altar group against one wall, statues either side, a carpet aisle, short pew rows facing the altar, candle racks, banners and
    tomb slabs along the side walls, a hanging lantern over the aisle."""
    f = OPP[altar]
    altar_group(z, altar)
    edge = z.edge(altar, 0)
    m = edge[len(edge) // 2]
    ox, oz = DIRS[LEFT[f]]
    if statue:
        for o in (-5, 5):
            x, zz = m[0] + ox * o, m[1] + oz * o
            z.piece(x, zz, z.P['statue'], f, access=z.ahead(x, zz, f))
    length = (z.x2 - z.x1) if altar in ('west', 'east') else (z.z2 - z.z1)
    run = [z.ahead(*m, f, k) for k in range(2, length + 1)]
    z.carpet([(x + ox * o, zz + oz * o) for x, zz in run for o in (-1, 0, 1)])
    pew_block(z, altar, rows=tuple(r for r in (4, 6, 8) if r < length - 1))
    for side in (LEFT[f], RIGHT[f]):
        bays(z, side, ['penitent_candle_rack' if have('penitent_candle_rack') else z.P['candelabra'], ('banner', 4), 'sarcophagus' if tombs else z.P['statue'],
                       ('banner', 4)], pitch=3, start=3)
    for k in (4, 8):
        x, zz = z.ahead(*m, f, k)
        hang_light(z, x, zz)
    z.asked += 10
    return z


def sacristy(z):
    """Vestry: wardrobes of vestments, desks with candles, a washing font, reliquary cabinets and bookcases along the walls, a long vestment table with benches, a rug."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    a, b = longs
    bays(z, a, [z.P['wardrobe'], z.P['desk'], 'reliquary', z.P['wardrobe'], 'holy_water_font'], pitch=2, start=1)
    bays(z, b, [z.P['bookcase'], z.P['bookcase'], z.P['desk'], 'reliquary', z.P['wardrobe']], pitch=2, start=1)
    cx, cz = z.center()
    table_set(z, cx - 2, cz, ax, 5, chairs=True)
    z.carpet([(cx + dx, cz + dz) for dx in range(-3, 4) for dz in range(-2, 3)], 'purple_carpet')
    for dx in (-4, 4):
        hang_light(z, cx + dx if ax == 'x' else cx, cz if ax == 'x' else cz + dx)
    z.asked += 12
    return z


def scriptorium(z):
    """Reading room: bookcases along two walls, scroll racks and globe on the third, two desk groups with armchairs and candles, a map table, a lectern."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], [z.P['bookcase'], z.P['bookcase'], 'library_scroll_rack'], pitch=1, start=1)
    bays(z, longs[1], [z.P['bookcase'], 'library_globe', z.P['bookcase'], z.P['bookcase'], 'library_alchemist_shelf'], pitch=1, start=1)
    cx, cz = z.center()
    for o in (-4, 4):
        x, zz = (cx + o, cz - 2) if ax == 'x' else (cx - 2, cz + o)
        if z.put(x, zz, B(z.P['desk'], 'south' if ax == 'x' else 'east'), pid=('desk', x, zz)):
            if isair(z.t.at(x, z.y + 2, zz)):
                z.t.put(x, z.y + 2, zz, candle('', 2, True))
            ax_, az_ = (x, zz + 1) if ax == 'x' else (x + 1, zz)
            z.put(ax_, az_, B(z.P['armchair'], 'north' if ax == 'x' else 'west'), pid=('arm', ax_, az_))
    z.piece(cx, cz + (2 if ax == 'x' else 0), 'library_map_table', 'north', access=(cx, cz + 3 if ax == 'x' else cz))
    z.piece(cx + (2 if ax != 'x' else 0), cz, z.P['lectern'], 'south', access=(cx, cz + 1))
    z.carpet([(cx + dx, cz + dz) for dx in range(-5, 6) for dz in range(-3, 4)], 'brown_carpet')
    for o in (-6, 0, 6):
        hang_light(z, cx + o if ax == 'x' else cx, cz if ax == 'x' else cz + o)
    z.asked += 14
    return z


def feast_hall(z, rows=2):
    """Long tables down the hall with chairs on both sides, a hearth in a short wall, banners and braziers on the long walls, hanging lights."""
    ax = z.long_axis()
    cx, cz = z.center()
    length = (z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1) - 8
    offs = [-3, 3] if rows == 2 else [0]
    for o in offs:
        x0, z0 = (z.x1 + 4, cz + o) if ax == 'x' else (cx + o, z.z1 + 4)
        table_set(z, x0, z0, ax, max(length, 4))
    near = 'west' if ax == 'x' else 'north'
    hx, hz = z.edge(near, 0)[len(z.edge(near, 0)) // 2]
    nm = {'vesper': 'vesper_fireplace', 'frost': 'frost_hearth', 'ashen': 'frost_hearth'}.get(z.style, 'cinder_forge_hearth')
    z.piece(hx, hz, nm, OPP[near], access=z.ahead(hx, hz, OPP[near]))
    for side in (('north', 'south') if ax == 'x' else ('west', 'east')):
        bays(z, side, [('banner', 4), z.P['brazier'], ('banner', 4), z.P['statue']], pitch=3, start=2)
    for k in range(4, (z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1) - 2, 6):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k, big=z.h >= 9)
    z.asked += 16
    return z


def armory(z):
    """Weapon racks and armour stands along the walls, an anvil and grindstone by a rack, a training dummy, banners, braziers at the door side."""
    P = z.P
    seq = [P['weapon_rack'], P['armour'], P['weapon_rack'], P['rifle_rack'] if z.style == 'dawn' else P['armour'], ('banner', 4)]
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, seq, pitch=2, start=1)
    cx, cz = z.center()
    if have('dawn_training_dummy'):
        z.piece(cx, cz, 'dawn_training_dummy', 'north', access=(cx, cz + 1))
    for x, zz, d in z.wall_slots(1)[:1]:
        z.put(x, zz, st('anvil', facing=LEFT[OPP[d]]), access=z.ahead(x, zz, OPP[d]))
    z.asked += 10
    return z


# who sleeps in the barracks of each dungeon, and how they live: the same hall of beds, tables and chairs in every dungeon was the audit's clone
# (bone_colosseum, glacial_catacombs, sunken_catacombs, witchfinder_spire and drowned_abbey all had 16-18 beds, 16 tables and 32-34 chairs in one hall)
#   bed      the block of the bed: None = the style's own bed with the head to the wall; a Noctis prop = a bunk or a cot placed as a piece
#   mess     tables and their length at one short end ('far' = away from the doors): None = no table at all (a dormitory)
#   end      the wall of that end's opposite short side carries these props (a rack, a barrel, a desk ...)
#   mid      what stands on the centre line of the sleeping part (a dummy, a brazier row), None = nothing
BARRACKS = dict(
    # phase 9: the 25-cell hall of the gladiators has a training ground down the middle (drill lines, a fire pit, a whetstone, a double rack) instead of a line of dummies
    # phase 10: the hall has a plan of its own (`layout`: station, across, along from the far wall, extra quarter turns): two drill lines at the far end with their benches, a rack row on each
    # side behind them, the fire pit the gladiators sit round in the middle, a whetstone and a wash line, and a rack or armour stand on the wall between each two beds (`gap`)
    bone_colosseum=dict(bed=None, mess=(1, 6), end=['weapon_rack', 'dawn_armour_stand', 'weapon_rack', ('v', 'barrel|facing=up')], mid=None, trunk=True,
                        gap=['weapon_rack', 'dawn_armour_stand'], yard=(-7, 7, 2, 8, 'sand'),
                        layout=[('drill', -4, 3, 0), ('drill', 4, 3, 0), ('rack_row', -5, 10, 0), ('rack_row', 5, 10, 0), ('fire_pit', 0, 14, 0),
                                ('whet', -7, 14, 0), ('wash', 5, 14, 0), ('arming', -5, 18, 0), ('arming', 5, 18, 0)],
                        lights=[(-4, 5), (4, 5), (-5, 10), (5, 10), (0, 14), (-5, 18), (5, 18)]),
    glacial_catacombs=dict(bed='frost_fur_pallet', mess=(1, 5), end=['frost_pelt_rack', 'frost_drying_rack', 'frost_pelt_rack'], hearth='frost_hearth', trunk=False),
    sunken_catacombs=dict(bed=None, mess=None, end=['street_crate_stack', ('v', 'barrel|facing=up'), 'street_sack_pile', 'vesper_wardrobe'], mid='skull_candles', trunk=True),
    witchfinder_spire=dict(bed='dawn_bunk_bed', mess=(2, 4), end=['dawn_rifle_rack', 'dawn_notice_board', 'weapon_rack', 'dawn_armour_stand'], trunk=False),
    drowned_abbey=dict(bed='penitent_monk_cot', mess=None, end=['penitent_candle_rack', 'dawn_bookcase', 'penitent_candle_rack'], mid=None, trunk=False),
    silver_mine=dict(bed=None, mess=(1, 5), end=['cinder_tool_wall', ('v', 'barrel|facing=up'), 'cinder_tool_wall'], trunk=True),
    gallows_fort=dict(bed='dawn_bunk_bed', mess=None, end=['weapon_rack', 'dawn_armour_stand', ('v', 'barrel|facing=up')], trunk=False),
)


def barracks(z, beds=None):
    """A dormitory: beds along the long walls, three cells apiece, the head to the wall and (where the dungeon keeps them) a trunk at the foot, with the way
    through the hall kept free down the middle. What else the hall holds is BARRACKS[dungeon]: a mess (one or two tables with the chairs facing them) at one
    short end only, weapon racks and barrels or a wall of the dungeon's own at the other, a dummy or a candle line on the centre line, hanging lanterns."""
    V = BARRACKS.get(z.plan.sid, {})
    ax = z.long_axis()
    sides = ('north', 'south') if ax == 'x' else ('west', 'east')
    span = (z.x2 - z.x1) if ax == 'x' else (z.z2 - z.z1)
    cross = (z.z2 - z.z1) if ax == 'x' else (z.x2 - z.x1)
    # the mess takes the short end that is farthest from the openings
    mess_n, mess_len = V.get('mess', (1, 6) if span >= 22 else None) or (0, 0)
    ends = ('west', 'east') if ax == 'x' else ('north', 'south')
    near = lambda e: sum(1 for ex, ez, d in z.entries if d == e)
    mess_end = ends[0] if near(ends[0]) <= near(ends[1]) else ends[1]
    other_end = OPP[mess_end]
    depth = (mess_len + 3) if mess_n else 0
    reserved = set()
    if mess_n:
        for x, zz in z.cells():
            u = {'west': x - z.x1, 'east': z.x2 - x, 'north': zz - z.z1, 'south': z.z2 - zz}[mess_end]
            if u < depth:
                reserved.add((x, z.y, zz))
    z.plan.occ |= reserved
    bed_name = V.get('bed')
    trunk_name = {'vesper': 'vesper_trunk', 'dawn': 'dawn_trunk', 'frost': 'frost_trunk'}.get(z.style, 'dawn_trunk')
    beds = beds or max(8, 2 * (span // 3))
    placed = 0
    bed_at = {d: [] for d in sides}
    for d in sides:
        e = z.edge(d, 0)
        i = 1
        while i < len(e) - 2 and placed < beds:
            x, zz = e[i]
            if bed_name and have(bed_name):
                ok = z.piece(x, zz, bed_name, OPP[d], access=z.ahead(x, zz, OPP[d]))
            elif z.style == 'dawn' and have('dawn_bunk_bed'):
                ok = z.piece(x, zz, 'dawn_bunk_bed', OPP[d], access=z.ahead(x, zz, OPP[d]))
            else:
                nx, nz = e[i + 1]
                ok = bed_pair(z, x, zz, d, side=(nx - x, nz - zz) if V.get('trunk', True) and have(trunk_name) else None)
                if ok and V.get('trunk', True) and have(trunk_name):
                    tx, tz = z.ahead(x, zz, OPP[d], 2)
                    z.piece(tx, tz, trunk_name, OPP[d], access=z.ahead(tx, tz, OPP[d]))
            if ok:
                placed += 1
                bed_at[d].append(i)
                i += 3
            else:
                i += 1
    z.plan.occ -= reserved
    gap = [g for g in (V.get('gap') or []) if have(g)]
    if gap:                                                  # phase 10: on the wall between two beds, what a soldier keeps at hand (a weapon rack, an armour stand)
        k = 0
        for d in sides:
            e = z.edge(d, 0)
            for i in bed_at[d]:
                if i + 1 < len(e) - 1:
                    gx, gz = e[i + 1]
                    if z.piece(gx, gz, gap[k % len(gap)], OPP[d], access=z.ahead(gx, gz, OPP[d])):
                        k += 1
    cx, cz = z.center()
    # the mess: tables run along the long axis in the reserved end, side by side, with chairs on both long sides and a chair at each head
    if mess_n:
        for k in range(mess_n):
            off = (k - (mess_n - 1) / 2) * 5
            if ax == 'x':
                x0 = z.x1 + 2 if mess_end == 'west' else z.x2 - 2 - (mess_len - 1)
                table_set(z, x0, int(round((z.z1 + z.z2) / 2 + off)), 'x', mess_len, chairs=True)
            else:
                z0 = z.z1 + 2 if mess_end == 'north' else z.z2 - 2 - (mess_len - 1)
                table_set(z, int(round((z.x1 + z.x2) / 2 + off)), z0, 'z', mess_len, chairs=True)
        if V.get('hearth') and have(V['hearth']):
            hx, hz = z.edge(mess_end, 0)[len(z.edge(mess_end, 0)) // 2]
            z.piece(hx, hz, V['hearth'], OPP[mess_end], access=z.ahead(hx, hz, OPP[mess_end]))
    elif V.get('hearth') and have(V['hearth']):
        hx, hz = z.edge(other_end, 0)[len(z.edge(other_end, 0)) // 2]
        z.piece(hx, hz, V['hearth'], OPP[other_end], access=z.ahead(hx, hz, OPP[other_end]))
    # the short wall opposite the mess: the dungeon's own props (racks and barrels for soldiers, shelves and candles for monks)
    end_seq = V.get('end') or [z.P['weapon_rack'], ('v', 'barrel|facing=up'), z.P['armour'] if have(z.P['armour']) else z.P['weapon_rack']]
    bays(z, other_end, [x for x in end_seq if isinstance(x, tuple) or have(x)], pitch=3, start=1)
    if V.get('layout'):
        # a hall with a plan: every station named with its place, measured from the middle of the far wall (across, along)
        import stations as ST
        ex, ez = z.edge(other_end, 0)[len(z.edge(other_end, 0)) // 2]
        base_rot = {'north': 0, 'south': 2, 'west': 3, 'east': 1}[other_end]
        if V.get('yard'):
            ua, ub, va, vb, blk = V['yard']
            fr = ST.rot_xy
            cells = []
            for u in range(ua, ub + 1):
                for v in range(va, vb + 1):
                    du, dv = fr(u, v, base_rot)
                    cells.append((ex + du, ez + dv))
            floor_inlay(z, cells, blk)
        for name, u, v, rr in V['layout']:
            du, dv = ST.rot_xy(u, v, base_rot)
            ST.place_at(z, name, ex + du, ez + dv, (base_rot + rr) % 4, search=1)
        for u, v in V.get('lights', []):
            du, dv = ST.rot_xy(u, v, base_rot)
            hang_light(z, ex + du, ez + dv)
    elif V.get('stations'):
        # the middle of a wide hall is its working floor (tools/stations.py): the strip between the beds' feet, clear of the mess end and of the end wall's bays
        lo0, hi0 = (z.x1, z.x2) if ax == 'x' else (z.z1, z.z2)
        at_start = mess_end in ('west', 'north')
        lo = lo0 + (depth if at_start else 2) + 3
        hi = hi0 - (2 if at_start else depth) - 3
        import stations as ST
        pu, pv = V.get('station_pitch', (8, 6))         # pu across the hall, pv along it
        if ax == 'x':
            ST.place(z, V['stations'], pitch=(pv, pu), inset=4, seed=3, xband=(lo, hi))
        else:
            ST.place(z, V['stations'], pitch=(pu, pv), inset=4, seed=3, band=(lo, hi))
    mid = V.get('mid')
    if mid and have(mid):
        n = 0
        for k in range(6, span - depth - 4, 5):
            x, zz = (z.x1 + k if mess_end == 'east' else z.x2 - k, cz) if ax == 'x' else (cx, z.z1 + k if mess_end == 'south' else z.z2 - k)
            if z.piece(x, zz, mid, 'north', access=(x, zz + 1)):
                n += 1
    for o in (-8, -3, 3, 8):
        hang_light(z, cx + o if ax == 'x' else cx, cz if ax == 'x' else cz + o)
    z.asked += placed + 6
    return z


def laboratory(z):
    """Alchemy laboratory: cauldrons, brewing stands, benches and jar shelves along the walls, a dissection table with a skeleton in the middle, a still on a fire."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], ['alchemists_bench', ('v', 'brewing_stand'), ('v', 'cauldron'), 'library_alchemist_shelf'], pitch=2, start=1)
    bays(z, longs[1], ['library_alchemist_shelf', ('v', 'brewing_stand'), 'druids_cauldron', ('v', 'brewing_stand')], pitch=2, start=1)
    cx, cz = z.center()
    if z.free(cx, cz, 1) and z.free(cx + 1, cz, 1):
        z.put(cx, cz, 'dark_oak_slab|type=top', pid=('dis', cx, cz))
        z.put(cx + 1, cz, 'dark_oak_slab|type=top', pid=('dis', cx, cz))
        z.t.put(cx, z.y + 2, cz, B('rib_bones', 'north')) if have('rib_bones') else None
        z.t.put(cx + 1, z.y + 2, cz, candle('green', 3, True))
    z.carpet([(cx + dx, cz + dz) for dx in range(-2, 4) for dz in range(-2, 3)], 'green_carpet')
    z.asked += 10
    return z


def kitchen(z):
    """Hearth, smokers and a cauldron in a wall, barrels and wine racks on another, a butcher's table with stools, hanging lanterns."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    hearth = 'cinder_forge_hearth' if z.style == 'cinder' else 'frost_hearth'
    bays(z, longs[0], [hearth, ('v', 'smoker|facing={f},lit=false'), ('v', 'barrel|facing=up'), ('v', 'cauldron')], pitch=2, start=1)
    bays(z, longs[1], ['wine_rack', ('v', 'barrel|facing=up'), 'street_crate_stack', ('v', 'barrel|facing=up')], pitch=2, start=1)
    cx, cz = z.center()
    table_set(z, cx - 1, cz, ax, 3, chairs=False)
    z.asked += 10
    return z


def cellar(z):
    """Barrels, wine racks and crates in bays against the walls with a central lane left open."""
    for d in ('north', 'south', 'west', 'east'):
        bays(z, d, ['wine_rack', ('v', 'barrel|facing=up'), 'street_crate_stack', ('v', 'barrel|facing=up'), 'street_barrel_stack'], pitch=2, start=1)
    z.asked += 10
    return z


def pedestal(z, x, zz, top, base='chiseled_polished_blackstone', access=None):
    """A one-block plinth with a display piece on it (a pile of gold, a relic): both cells are taken or neither."""
    if not (z.free(x, zz, 2)):
        return False
    z.put(x, zz, base, access=access, pid=('ped', x, zz))
    z.t.put(x, z.y + 2, zz, top)
    return True


def treasury(z, chests=3, tier=3):
    """The vault of a keep: a gold-inlaid floor, a stepped dais with a heap of treasure in the middle, display plinths down both long walls with
    candelabra between them, a runner from the door, braziers in the corners, a chandelier. The chests are added by the caller against the far wall."""
    t = z.t
    ax = z.long_axis()
    cx, cz = z.center()
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if z.free(cx + dx, cz + dz, 1) and max(abs(dx), abs(dz)) == 2:
                t.put(cx + dx, z.y + 1, cz + dz, stairs('polished_blackstone_brick', 'north' if dz == -2 else 'south' if dz == 2 else 'west' if dx == -2 else 'east', 'bottom')) \
                    if (cx + dx, cz + dz) not in z.hard else None
                z.plan.occ.add((cx + dx, z.y, cz + dz))
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if (cx + dx, cz + dz) not in z.hard and z.free(cx + dx, cz + dz, 1):
                t.put(cx + dx, z.y + 1, cz + dz, 'gold_block' if (dx, dz) == (0, 0) else 'polished_blackstone_bricks')
                z.plan.occ.add((cx + dx, z.y, cz + dz))
    t.put(cx, z.y + 2, cz, B('treasure_pile', 'north'))
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    for side in longs:
        e = z.edge(side, 0)
        f = OPP[side]
        for i in range(1, len(e) - 1, 2):
            x, zz = e[i]
            if i % 4 == 1:
                ax_, az_ = z.ahead(x, zz, f)
                pedestal(z, x, zz, B('treasure_pile', f), access=(ax_, az_))
            else:
                z.piece(x, zz, z.P['candelabra'], f)
    for x, zz in ((z.x1, z.z1), (z.x2, z.z1), (z.x1, z.z2), (z.x2, z.z2)):
        z.piece(x, zz, z.P['brazier'], 'north')
    z.carpet([(cx + dx, zz) for zz in range(z.z1, z.z2 + 1) for dx in (-1, 0, 1)] if ax == 'z' else [(x, cz + dz) for x in range(z.x1, z.x2 + 1) for dz in (-1, 0, 1)])
    hang_light(z, cx, cz - 4 if ax == 'z' else cz, big=z.h >= 9) if ax == 'z' else hang_light(z, cx - 4, cz, big=z.h >= 9)
    z.asked += 12
    return z


def war_room(z):
    """The map table in the middle with chairs round it and a carpet under, a long desk of dispatches with candles on one wall, weapon racks and
    banners of the host on the others, braziers either side of the table, a hearth at the head, hanging lights."""
    cx, cz = z.center()
    ax = z.long_axis()
    z.piece(cx, cz, 'library_map_table', 'north', access=(cx, cz + 1))
    for o in (-2, 2):
        z.piece(cx + o, cz, z.P['chair'], 'east' if o < 0 else 'west')
    z.piece(cx, cz - 2, z.P['chair'], 'south')
    z.piece(cx, cz + 2, z.P['chair'], 'north')
    for dx, dz in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        z.piece(cx + dx, cz + dz, z.P['brazier'], 'north')
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], [z.P['desk'], ('banner', 4), z.P['weapon_rack'], ('banner', 4), z.P['bookcase']], pitch=3, start=2)
    bays(z, longs[1], [z.P['weapon_rack'], ('banner', 4), z.P['armour'], ('banner', 4)], pitch=3, start=2)
    head = 'west' if ax == 'x' else 'north'
    e = z.edge(head, 0)
    nm = {'vesper': 'vesper_fireplace', 'frost': 'frost_hearth'}.get(z.style, 'cinder_forge_hearth')
    z.piece(*e[len(e) // 2], nm, OPP[head], access=z.ahead(*e[len(e) // 2], OPP[head]))
    z.carpet([(cx + dx, cz + dz) for dx in range(-3, 4) for dz in range(-3, 4)])
    for o in (-6, 6):
        hang_light(z, cx + o if ax == 'x' else cx, cz if ax == 'x' else cz + o, big=z.h >= 9)
    z.asked += 14
    return z


def bedchamber(z):
    """The lady's chamber: a canopy bed with its head to the wall, wardrobes either side, a hearth with armchairs before it, a dressing desk by the window
    wall, candelabra, a rug under the bed and a long runner, a hanging light."""
    placed = False
    for x, zz, d in z.wall_slots(1, window_ok=False):
        if z.P.get('bed') and have(z.P['bed']):
            placed = z.piece(x, zz, z.P['bed'], OPP[d], access=z.ahead(x, zz, OPP[d]))
        else:
            placed = bed_pair(z, x, zz, d)
        if placed:
            bed = (x, zz, d)
            break
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], [z.P['wardrobe'], 'vesper_fireplace' if z.style == 'vesper' else 'frost_hearth', z.P['wardrobe'], ('banner', 4)], pitch=3, start=1)
    bays(z, longs[1], [z.P['desk'], z.P['candelabra'], z.P['bookcase'], z.P['candelabra']], pitch=3, start=1)
    cx, cz = z.center()
    z.piece(cx - 2, cz, z.P['armchair'], 'east')
    z.piece(cx + 2, cz, z.P['armchair'], 'west')
    z.carpet([(cx + dx, cz + dz) for dx in range(-3, 4) for dz in range(-3, 4)], 'purple_carpet')
    hang_light(z, cx, cz, big=z.h >= 9)
    z.asked += 9
    return z


def ossuary_room(z):
    """Ossuary shelves of skulls along the walls, a mortuary slab with candles in the middle, bone piles in the corners."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, ['pale_ossuary_shelf', 'pale_ossuary_shelf', ('banner', 4)], pitch=1, start=1)
    cx, cz = z.center()
    if z.free(cx, cz, 1):
        z.put(cx, cz, B('pale_mortuary_slab', 'north'), pid=('slab', cx, cz))
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            z.piece(cx + dx, cz + dz, 'skull_candles', 'north')
    for x, zz in ((z.x1, z.z1), (z.x2, z.z2), (z.x1, z.z2), (z.x2, z.z1)):
        z.piece(x, zz, 'bone_pile', 'north')
    z.asked += 10
    return z


def shrine(z, altar='north'):
    """A shrine: altar group, carpet to the door, statues and candle racks along the walls."""
    altar_group(z, altar)
    f = OPP[altar]
    edge = z.edge(altar, 0)
    m = edge[len(edge) // 2]
    ox, oz = DIRS[LEFT[f]]
    length = (z.x2 - z.x1) if altar in ('west', 'east') else (z.z2 - z.z1)
    z.carpet([(z.ahead(*m, f, k)[0] + ox * o, z.ahead(*m, f, k)[1] + oz * o) for k in range(2, length + 1) for o in (-1, 0, 1)])
    for side in (LEFT[f], RIGHT[f]):
        bays(z, side, [z.P['statue'], 'penitent_candle_rack' if have('penitent_candle_rack') else z.P['candelabra'], ('banner', 4)], pitch=3, start=2)
    z.asked += 8
    return z


def baptistery(z):
    """The font on a stepped plinth in the middle with a ring of candelabra, benches and statues along the walls, banners."""
    cx, cz = z.center()
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2 and z.free(cx + dx, cz + dz, 1) and not (abs(dx) == 2 and abs(dz) == 2):
                z.t.put(cx + dx, z.y + 1, cz + dz, stairs('polished_andesite', 'north' if dz == -2 else 'south' if dz == 2 else 'west' if dx == -2 else 'east', 'bottom')) \
                    if (cx + dx, cz + dz) not in z.hard else None
                z.plan.occ.add((cx + dx, z.y, cz + dz))
    z.piece(cx, cz, 'holy_water_font', 'north', access=(cx, cz + 3))
    for dx, dz in ((3, 3), (-3, 3), (3, -3), (-3, -3)):
        z.piece(cx + dx, cz + dz, z.P['candelabra'], 'north')
    for side in ('west', 'east'):
        bays(z, side, [('v', 'spruce_stairs|facing={f},half=bottom'), z.P['statue'], ('banner', 4)], pitch=3, start=2)
    z.asked += 9
    return z


def belfry(z):
    """A bell-ringers' loft in a tower: a bench and candle racks against the side walls, a lectern for the bell book, banners; the ladder well and the
    chest the tower was built with (a cache of the ringers) stay as they are."""
    for side in ('west', 'east'):
        bays(z, side, [('v', 'spruce_stairs|facing={f},half=bottom'), 'penitent_candle_rack' if have('penitent_candle_rack') else z.P['candelabra'],
                       ('banner', 3), z.P['statue']], pitch=4, start=2)
    cx, cz = z.center()
    z.piece(cx, cz, z.P['lectern'], 'north', access=(cx, cz + 1))
    z.asked += 6
    return z


def foreman_office(z):
    """The foreman's office: a desk with two chairs facing the door, ledger shelves and a wardrobe of coats against the back wall, a map table of the
    levels, a stove, a lamp over the desk, a strongbox (the pay chest, placed by the caller)."""
    cx, cz = z.center()
    ax = z.long_axis()
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, [z.P['bookcase'], z.P['wardrobe'], ('v', 'barrel|facing=up'), 'library_scroll_rack' if have('library_scroll_rack') else z.P['bookcase']], pitch=3, start=1)
    z.piece(cx, cz, z.P['desk'], 'north', access=(cx, cz + 1))
    z.piece(cx, cz + 1, z.P['chair'], 'north', access=(cx, cz + 2))
    for o in (-2, 2):
        z.piece(cx + o, cz - 2 if False else cz + 2, z.P['chair'], 'north')
    mx, mz = (cx + 3, cz - 2) if ax == 'x' else (cx - 3, cz - 2)
    if have('library_map_table'):
        z.piece(mx, mz, 'library_map_table', 'north', access=(mx, mz + 1))
    hang_light(z, cx, cz)
    z.asked += 8
    return z


def orrery_room(z):
    """The orrery room: a sun of gold on a stepped plinth in the middle and planets of copper, lapis and amethyst hung from the ceiling on chains at
    three radii and different heights; a ring of lecterns at the walls with star-chart racks, a map table and benches. The floor under the planets is free."""
    t = z.t
    cx, cz = z.center()
    top = z.y + max(5, z.h - 1)
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if z.free(cx + dx, cz + dz, 1):
                t.put(cx + dx, z.y + 1, cz + dz, 'polished_blackstone_slab|type=bottom' if (dx or dz) else 'polished_blackstone')
                z.plan.occ.add((cx + dx, z.y, cz + dz))
    t.put(cx, z.y + 2, cz, 'gold_block')
    t.put(cx, z.y + 3, cz, 'end_rod|facing=up')
    planets = [(3, 'copper_block', 3), (3, 'lapis_block', 4), (5, 'amethyst_block', 3), (5, 'copper_block', 4), (7, 'amethyst_block', 4), (7, 'lapis_block', 3)]
    for k, (r_, blk, h) in enumerate(planets):
        a = k * 1.1 + r_ * .5
        x, zz = round(cx + math.cos(a) * r_), round(cz + math.sin(a) * r_)
        if not z.inside(x, zz) or (x, zz) in z.hard:
            continue
        py = z.y + h
        if not (isair(t.at(x, py, zz)) and all(isair(t.at(x, yy, zz)) for yy in range(py, top))):
            continue
        for yy in range(py + 1, top):
            t.put(x, yy, zz, 'iron_chain')
        t.put(x, py, zz, blk)
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, [z.P['lectern'], 'library_scroll_rack' if have('library_scroll_rack') else z.P['bookcase'], ('banner', 4)], pitch=4, start=2)
    hang_light(z, cx + 4, cz + 4)
    z.asked += 9
    return z


def star_library(z):
    """The star-chart library: bookcases and scroll racks along the walls, three map tables with chairs down the middle (charts of the sky), lecterns
    in the bays, a rich chest in the stacks."""
    cx, cz = z.center()
    ax = z.long_axis()
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, [z.P['bookcase'], z.P['bookcase'], 'library_scroll_rack' if have('library_scroll_rack') else z.P['bookcase'], z.P['lectern']], pitch=2, start=1)
    for o in (-6, 0, 6):
        x, zz = (cx + o, cz) if ax == 'x' else (cx, cz + o)
        if have('library_map_table'):
            z.piece(x, zz, 'library_map_table', 'north', access=(x, zz + 1))
        z.piece(x, zz - 1 if ax == 'x' else zz, z.P['chair'], 'south', access=(x, zz - 2)) if False else None
    hang_light(z, cx, cz)
    z.asked += 10
    return z


def watch_room(z):
    """A guard post: weapon racks, arrow barrels and braziers along the walls, a map table with two stools on the side of the room that faces the
    door, a bunk for the sentry against the back wall, a hanging lantern."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, [z.P['weapon_rack'], ('v', 'barrel|facing=up'), z.P['brazier'], z.P['armour'] if have(z.P['armour']) else z.P['weapon_rack']], pitch=3, start=1)
    cx, cz = z.center()
    z.piece(cx, cz, 'library_map_table', 'north', access=(cx, cz + 1))
    for o in (-2, 2):
        z.piece(cx + o, cz, z.P['chair'], 'east' if o < 0 else 'west')
    for x, zz, d in z.wall_slots(1)[:1]:
        bed_pair(z, x, zz, d)
    hang_light(z, cx, cz)
    z.asked += 8
    return z


def antechamber(z, toward='north', lore=True, extra=None):
    """The room before a boss: a long runner to the arena door, a series of banners with a statue and a brazier between each down both walls, a carved
    sealed-gate motif on the wall that faces the arena with a sigil in the floor before it, a chained lectern and a skull pike as the lore point, no chests."""
    t = z.t
    cx, cz = z.center()
    across = toward in ('north', 'south')
    if across:
        z.carpet([(cx + o, zz) for zz in range(z.z1, z.z2 + 1) for o in (-1, 0, 1)])
    else:
        z.carpet([(x, cz + o) for x in range(z.x1, z.x2 + 1) for o in (-1, 0, 1)])
    for side in (LEFT[toward], RIGHT[toward]):
        bays(z, side, [z.P['statue'], ('banner', 4), z.P['brazier'], ('banner', 4)], pitch=3, start=1)
    # the sealed gate: a framed relief 3 wide and 4 high on a solid stretch of wall, on the side facing the arena if it has one, else the nearest one
    done = False
    order = [toward] + [d for d in ('north', 'south', 'west', 'east') if d != toward]
    for gd in order:
        e = z.edge(gd, 0)
        px, pz = DIRS[LEFT[gd]]
        mid = len(e) // 2
        for off in sorted(range(-(len(e) // 2) + 3, len(e) // 2 - 2), key=abs):
            i = mid + off
            if not (2 <= i < len(e) - 2):
                continue
            x, zz = e[i]
            wx, wz = z.ahead(x, zz, gd)
            cells = [(wx + px * k, wz + pz * k, z.y + h) for k in (-1, 0, 1) for h in range(1, 5)]
            front = [(x + px * k, zz + pz * k) for k in (-1, 0, 1)]
            if all(is_wall(t.at(a_, y_, b_)) for a_, y_, b_ in [(c[0], c[2], c[1]) for c in cells]) and \
                    all(c not in z.hard and isair(t.at(c[0], z.y + 1, c[1])) and isair(t.at(c[0], z.y + 2, c[1])) and z.ground(*c) for c in front):
                for a_, b_, y_ in cells:
                    k = (a_ - wx) * px + (b_ - wz) * pz
                    edge = abs(k) == 1 or y_ in (z.y + 1, z.y + 4)
                    mid_row = y_ in (z.y + 2, z.y + 3) and k == 0
                    t.put(a_, y_, b_, 'crying_obsidian' if mid_row else 'chiseled_polished_blackstone' if edge else 'polished_blackstone')
                for k in (-1, 1):
                    z.piece(x + px * k * 2, zz + pz * k * 2, z.P['brazier'], OPP[gd])
                floor_inlay(z, [(x + px * k + DIRS[OPP[gd]][0], zz + pz * k + DIRS[OPP[gd]][1]) for k in (-1, 0, 1)], 'red_nether_bricks')
                for c in front:
                    z.plan.occ.add((c[0], z.y, c[1]))
                done = True
                break
        if done:
            break
    if extra:   # the dungeon's own furniture: two free-standing rows beside the runner (mortuary slabs in the asylum, tombs in an ice crypt), a light between each
        span = (z.z2 - z.z1) if across else (z.x2 - z.x1)
        for off in (-6, 6):
            for k in range(3, span - 3, 5):
                x, zz = (cx + off, z.z1 + k) if across else (z.x1 + k, cz + off)
                z.piece(x, zz, extra[0], 'north' if not across else 'east')
                z.piece(*((x, zz + 2) if across else (x + 2, zz)), extra[1] if len(extra) > 1 else z.P['candelabra'], 'north')
    if lore:
        placed = 0
        for x, zz, d in z.wall_slots(1, window_ok=False):
            if placed >= 2:
                break
            if (x, zz) in z.hard:
                continue
            if z.piece(x, zz, z.P['lectern'] if placed == 0 else 'skull_candles', OPP[d], access=z.ahead(x, zz, OPP[d]) if placed == 0 else None):
                placed += 1
    for k in range(4, (z.z2 - z.z1 if across else z.x2 - z.x1) - 3, 6):   # standing braziers flank the runner, so the way to the arena is lit
        for o in (-3, 3):
            z.piece(*((cx + o, z.z1 + k) if across else (z.x1 + k, cz + o)), z.P['brazier'], 'north')
    for k in range(3, (z.z2 - z.z1 if across else z.x2 - z.x1) - 2, 6):
        hang_light(z, cx if across else z.x1 + k, z.z1 + k if across else cz, big=z.h >= 9)
    z.asked += 10
    return z


def crossing(z):
    """Open floor under the crossing lantern: a founder's tomb on the axis with four candelabra and a floor sigil."""
    cx, cz = z.center()
    z.piece(cx, cz, 'sarcophagus', 'north', access=(cx, cz + 2))
    for dx, dz in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        z.piece(cx + dx, cz + dz, z.P['candelabra'], 'north')
    floor_inlay(z, [(cx + dx, cz + dz) for dx in range(-2, 3) for dz in range(-2, 3) if abs(dx) == 2 or abs(dz) == 2], 'red_nether_bricks')
    z.asked += 6
    return z


def forge_hall(z):
    """A foundry hall: forge hearths with bellows along one long wall, a row of anvil stands each with a quench cauldron beside it down the middle,
    ingot racks and tool walls on the other long wall, braziers at the ends, hanging lights."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    hearth = 'cinder_forge_hearth' if have('cinder_forge_hearth') else 'frost_hearth'
    bays(z, longs[0], [hearth, 'cinder_bellows' if have('cinder_bellows') else ('v', 'smoker|facing={f},lit=false'), hearth, z.P['weapon_rack']], pitch=3, start=1)
    bays(z, longs[1], ['cinder_ingot_rack' if have('cinder_ingot_rack') else z.P['weapon_rack'], ('v', 'barrel|facing=up'), 'street_crate_stack', 'cinder_ingot_rack' if have('cinder_ingot_rack') else z.P['weapon_rack']], pitch=3, start=1)
    cx, cz = z.center()
    n = 0
    span = (z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1)
    for k in range(-(span // 2) + 3, span // 2 - 2, 5):
        x, zz = (cx + k, cz) if ax == 'x' else (cx, cz + k)
        ok = z.piece(x, zz, 'cinder_anvil_stand' if have('cinder_anvil_stand') else 'weapon_rack', 'north', access=(x, zz + 1) if ax == 'x' else (x + 1, zz))
        if ok:
            n += 1
            qx, qz = (x + 1, zz) if ax == 'x' else (x, zz + 1)
            z.put(qx, qz, 'water_cauldron|level=3', pid=('quench', qx, qz))
    for x, zz in ((z.x1, z.z1), (z.x2, z.z1), (z.x1, z.z2), (z.x2, z.z2)):
        z.piece(x, zz, z.P['brazier'], 'north')
    for k in range(5, span - 3, 7):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k, big=z.h >= 9)
    z.asked += 10 + n
    return z


def quench_hall(z):
    """Quenching pits: a row of water-filled stone troughs down the middle with a grindstone and a rack at each end, wet-stone floor inlay, hearth and ingot
    racks on the walls, a bell for the shift change."""
    t = z.t
    ax = z.long_axis()
    cx, cz = z.center()
    span = (z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1)
    for k in range(-(span // 2) + 4, span // 2 - 3, 6):
        for o in (-1, 0, 1):
            x, zz = (cx + k + o, cz) if ax == 'x' else (cx, cz + k + o)
            if (x, zz) not in z.hard and z.free(x, zz, 1) and z.free(x, zz, 1):
                t.put(x, z.y, zz, 'polished_blackstone_bricks')
                t.put(x, z.y + 1, zz, 'water_cauldron|level=3')
                z.plan.occ.add((x, z.y, zz))
                z.items += 1
        gx, gz = (cx + k, cz + 2) if ax == 'x' else (cx + 2, cz + k)
        z.put(gx, gz, 'grindstone|face=floor,facing=north', pid=('gr', gx, gz))
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], ['cinder_forge_hearth' if have('cinder_forge_hearth') else 'frost_hearth', 'cinder_ingot_rack' if have('cinder_ingot_rack') else z.P['weapon_rack'], ('banner', 4)], pitch=3, start=1)
    bays(z, longs[1], [('v', 'barrel|facing=up'), z.P['brazier'], 'cinder_ingot_rack' if have('cinder_ingot_rack') else z.P['weapon_rack'], z.P['brazier']], pitch=3, start=1)
    for k in range(5, span - 3, 7):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k, big=z.h >= 9)
    z.asked += 10
    return z


def ore_store(z):
    """The ore and fuel store: crate stacks, sack piles and barrels in bays on every wall, a weighing table with a stool in the middle, a lane left open."""
    for d in ('north', 'south', 'west', 'east'):
        bays(z, d, ['street_crate_stack', 'street_sack_pile', ('v', 'barrel|facing=up'), 'street_crate_stack', ('v', 'barrel|facing=up')], pitch=2, start=1)
    cx, cz = z.center()
    ax = z.long_axis()
    table_set(z, cx - 1, cz, ax, 3, chairs=False)
    for dx, dz in ((-4, -3), (4, 3)):
        z.piece(cx + dx, cz + dz, z.P['brazier'], 'north')
    for o in (-6, 6):
        hang_light(z, cx + o if ax == 'x' else cx, cz if ax == 'x' else cz + o)
    z.asked += 10
    return z



def ward(z):
    """An infirmary ward: cots in pairs along both long walls with a stool between each pair, a nurses' desk with a chair and a medicine chest by the door
    end, a washing font, a rug down the middle, hanging lanterns. Restraint chains on the end wall."""
    ax = z.long_axis()
    sides = ('north', 'south') if ax == 'x' else ('west', 'east')
    n = 0
    for d in sides:
        e = z.edge(d, 0)
        i = 2
        while i < len(e) - 2:
            x, zz = e[i]
            if bed_pair(z, x, zz, d):
                n += 1
                sx, sz = z.ahead(*e[i], OPP[d], 2)
                i += 4
            else:
                i += 1
    cx, cz = z.center()
    head = 'west' if ax == 'x' else 'north'
    e = z.edge(head, 0)
    hx, hz = e[len(e) // 2]
    z.piece(hx, hz, z.P['desk'], OPP[head], access=z.ahead(hx, hz, OPP[head]))
    z.piece(*z.ahead(hx, hz, OPP[head]), z.P['chair'], head)
    z.piece(*e[min(len(e) - 2, len(e) // 2 + 3)], 'holy_water_font', OPP[head])
    z.carpet([(x, cz + o) for x in range(z.x1 + 2, z.x2 - 1) for o in (0,)] if ax == 'x' else [(cx + o, zz) for zz in range(z.z1 + 2, z.z2 - 1) for o in (0,)], 'white_carpet')
    for k in range(5, (z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1) - 3, 6):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k)
    z.asked += n + 4
    return z


def surgery(z):
    """A surgery: operating tables (mortuary slabs) under hanging lights in the middle with instrument benches beside them, jar shelves, cauldrons and
    brewing stands along the walls, a records desk, a basin."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], ['library_alchemist_shelf', ('v', 'brewing_stand'), 'alchemists_bench', ('v', 'cauldron')], pitch=2, start=1)
    bays(z, longs[1], [z.P['bookcase'], z.P['desk'], 'library_alchemist_shelf', ('v', 'brewing_stand')], pitch=3, start=1)
    cx, cz = z.center()
    span = (z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1)
    n = 0
    for k in range(-(span // 2) + 4, span // 2 - 3, 6):
        x, zz = (cx + k, cz) if ax == 'x' else (cx, cz + k)
        if z.piece(x, zz, 'pale_mortuary_slab' if have('pale_mortuary_slab') else 'torture_rack', 'north', access=(x, zz + 2) if ax == 'x' else (x + 2, zz)):
            n += 1
            for dx, dz in ((0, -1), (0, 1)) if ax == 'x' else ((-1, 0), (1, 0)):
                z.piece(x + dx, zz + dz, 'skull_candles', 'north')
            hang_light(z, x, zz)
    z.carpet([(cx + dx, cz + dz) for dx in range(-1, 2) for dz in range(-1, 2)], 'white_carpet') if n == 0 else None
    z.asked += 8 + n
    return z


STATION_ROOMS = {'restraint_room'}      # phase 10: the restraint room of the asylum is laid out with composed stations, not with a line of lone racks


def torture_chamber(z):
    """Racks and iron maidens in bays on the long walls with chained prisoners between them, a brazier with irons in the middle, an interrogator's
    table and chair by the door, blood pools beneath the racks."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    bays(z, longs[0], ['torture_rack', 'chained_skeleton', 'iron_maiden', 'chained_skeleton'], pitch=3, start=1)
    bays(z, longs[1], ['iron_maiden', 'torture_rack', 'chained_skeleton', 'torture_rack'], pitch=3, start=1)
    cx, cz = z.center()
    z.piece(cx, cz, z.P['brazier'], 'north')
    table_set(z, cx + 2, cz + 2, ax, 3, chairs=True)
    cross = (z.z2 - z.z1) if ax == 'x' else (z.x2 - z.x1)
    span = (z.x2 - z.x1) if ax == 'x' else (z.z2 - z.z1)
    if cross >= 14 and z.kind not in STATION_ROOMS:   # an inner line of instruments and blood stains between the bay rows and the middle (rooms with a station plan have stations there instead)
        for off in (-5, 5):
            for j, k in enumerate(range(3, span - 3, 5)):
                x, zz = (z.x1 + k, cz + off) if ax == 'x' else (cx + off, z.z1 + k)
                if z.put(x, zz, B(['torture_rack', 'iron_maiden', 'gibbet_cage'][j % 3] if have(['torture_rack', 'iron_maiden', 'gibbet_cage'][j % 3]) else 'torture_rack',
                                  'south' if ax == 'x' else 'east'), pid=('inst', x, zz)):
                    z.items += 1
                    for dx, dz in ((1, 0), (0, 1)):
                        if z.free(x + dx, zz + dz) and z.r.random() < .6:
                            z.put(x + dx, zz + dz, 'noctis:blood_pool', pid=('bp', x + dx, zz + dz))
    for k in range(5, span - 3, 6):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k)
    z.asked += 10
    return z



def crypt_hall(z):
    """A crypt: sarcophagi in niches down both long walls with a skull-candle between each, an altar with candelabra at the short end, a runner of
    carpet to it, urns by the door end, braziers at the corners, a hanging light, one opened tomb in the middle of the floor."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    for side in longs:
        bays(z, side, ['sarcophagus', 'skull_candles', 'sarcophagus', 'crypt_urn'], pitch=3, start=1)
    head = 'east' if ax == 'x' else 'south'
    altar_group(z, head, kneelers=False)
    cx, cz = z.center()
    cross = (z.z2 - z.z1) if ax == 'x' else (z.x2 - z.x1)
    if cross >= 14:   # a second, inner row of tombs with a candelabrum between each pair
        span = (z.x2 - z.x1) if ax == 'x' else (z.z2 - z.z1)
        for off in (-5, 5):
            for k in range(4, span - 4, 5):
                x, zz = (z.x1 + k, cz + off) if ax == 'x' else (cx + off, z.z1 + k)
                z.piece(x, zz, 'sarcophagus', 'north' if ax == 'z' else 'east')
                z.piece(*((x + 2, zz) if ax == 'x' else (x, zz + 2)), z.P['candelabra'], 'north')
    z.carpet([(x, cz + o) for x in range(z.x1, z.x2 + 1) for o in (0,)] if ax == 'x' else [(cx + o, zz) for zz in range(z.z1, z.z2 + 1) for o in (0,)], 'black_carpet')
    z.piece(cx, cz, 'open_sarcophagus' if have('open_sarcophagus') else 'sarcophagus', 'north', access=(cx, cz + 2))
    for x, zz in ((z.x1, z.z1), (z.x2, z.z2)):
        z.piece(x, zz, z.P['brazier'], 'north')
    span = (z.x2 - z.x1) if ax == 'x' else (z.z2 - z.z1)
    for k in range(5, span - 3, 8):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k)
    z.asked += 10
    return z


def ossuary_hall(z):
    """A bone hall: shelves of skulls and bones down every wall, free-standing rows of shelves with a lane between them in a big room, a mortuary slab
    ringed by skull candles, bone piles in the corners, a lantern or two."""
    ax = z.long_axis()
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, ['pale_ossuary_shelf', 'pale_ossuary_shelf', ('banner', 4), 'pale_ossuary_shelf'], pitch=1, start=1)
    cx, cz = z.center()
    if (z.x2 - z.x1) >= 14 and (z.z2 - z.z1) >= 14:
        for off in (-6, 6):
            for k in range(-(((z.z2 - z.z1) if ax == 'x' else (z.x2 - z.x1)) // 2) + 3, (((z.z2 - z.z1) if ax == 'x' else (z.x2 - z.x1)) // 2) - 2, 3):
                x, zz = (cx + k, cz + off) if ax == 'x' else (cx + off, cz + k)
                z.piece(x, zz, 'skull_pile' if have('skull_pile') else 'bone_pile', 'north')
    if z.free(cx, cz, 1):
        z.put(cx, cz, B('pale_mortuary_slab', 'north'), pid=('slab', cx, cz))
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            z.piece(cx + dx, cz + dz, 'skull_candles', 'north')
    for x, zz in ((z.x1, z.z1), (z.x2, z.z2), (z.x1, z.z2), (z.x2, z.z1)):
        z.piece(x, zz, 'bone_pile', 'north')
    hang_light(z, cx - 3, cz)
    z.asked += 10
    return z


def prison_block(z, depth=3, beasts=False):
    """A cell block: a corridor down the long axis with a row of 3x3 cells on each long wall behind iron bars. Every cell has a cot and a bucket and
    either a chained prisoner (locked, the iron door shut) or straw (broken open, the door ajar); partitions between cells; a guard desk with two chairs
    at the far end of the corridor, an iron maiden and a rack at the near end, a runner and hanging lanterns along the corridor. A cell is skipped
    where it would stand in front of an opening of the room."""
    t = z.t
    ax = z.long_axis()
    y = z.y
    top = y + max(3, z.h - 1)

    def at(i, w):
        return (i, w) if ax == 'x' else (w, i)
    a1, a2 = (z.x1, z.x2) if ax == 'x' else (z.z1, z.z2)
    w1, w2 = (z.z1, z.z2) if ax == 'x' else (z.x1, z.x2)
    n_cells = 0
    for side in (0, 1):
        back = w1 if side == 0 else w2
        step = 1 if side == 0 else -1
        bars_w = back + step * depth
        wall_d = ('north' if side == 0 else 'south') if ax == 'x' else ('west' if side == 0 else 'east')
        face = OPP[wall_d]
        ws = range(min(back, bars_w), max(back, bars_w) + 1)

        def valid(p0):
            rect = [at(i, w) for i in range(p0, p0 + 5) for w in ws]
            if any(c in z.hard or not z.inside(*c) or (c[0], y, c[1]) in z.plan.occ for c in rect):
                return False
            return all(isair(t.at(at(i, w)[0], y + 1, at(i, w)[1])) and isair(t.at(at(i, w)[0], y + 2, at(i, w)[1])) and z.ground(*at(i, w))
                       for i in range(p0 + 1, p0 + 4) for w in ws if w != bars_w)
        phase = max(range(4), key=lambda ph: sum(1 for q in range(a1 + ph, a2 - 3, 4) if valid(q)))
        for k, p0 in enumerate(q for q in range(a1 + phase, a2 - 3, 4) if valid(q)):
            for i in range(p0, p0 + 5):
                for w in ws:
                    if i in (p0, p0 + 4) or w == bars_w:
                        post = i in (p0, p0 + 4)
                        for yy in range(y + 1, top + 1):
                            t.put(at(i, w)[0], yy, at(i, w)[1], 'polished_blackstone_bricks' if post else 'iron_bars')
                        z.plan.occ.add((at(i, w)[0], y, at(i, w)[1]))
            for i in range(p0 + 1, p0 + 4):
                for j in range(depth):
                    c = at(i, back + step * j)
                    z.plan.occ.add((c[0], y, c[1]))
            broken = k % 3 == 2
            door = at(p0 + 2, bars_w)
            dl = dict(facing=wall_d, hinge='left', open=broken)
            t.put(door[0], y + 1, door[1], st('iron_door', half='lower', **dl))
            t.put(door[0], y + 2, door[1], st('iron_door', half='upper', **dl))
            hx, hz = at(p0 + 1, back)
            fx, fz = at(p0 + 1, back + step)
            if beasts:   # a beast pen: straw, gnawed bones and a feeding trough instead of a cot and a prisoner
                for q in (at(p0 + 1, back), at(p0 + 1, back + step), at(p0 + 2, back)):
                    if isair(t.at(q[0], y + 1, q[1])):
                        t.put(q[0], y + 1, q[1], 'hay_block|axis=x')
                bx, bz = at(p0 + 3, back)
                if isair(t.at(bx, y + 1, bz)):
                    t.put(bx, y + 1, bz, 'water_cauldron' if False else 'cauldron')
                    z.plan.occ.add((bx, y, bz))
                for q, nm in ((at(p0 + 3, back + step), 'noctis:bone_pile|facing=north'), (at(p0 + 2, back + step), 'noctis:scattered_bones')):
                    if isair(t.at(q[0], y + 1, q[1])):
                        t.put(q[0], y + 1, q[1], nm)
                n_cells += 1
                continue
            if isair(t.at(hx, y + 1, hz)) and isair(t.at(fx, y + 1, fz)):
                t.put(hx, y + 1, hz, st('gray_bed', facing=face, part='head', occupied=False))
                t.put(fx, y + 1, fz, st('gray_bed', facing=face, part='foot', occupied=False))
            cx, cz = at(p0 + 3, back)
            sx, sz = at(p0 + 3, back + step)
            if broken:
                t.put(cx, y + 1, cz, 'hay_block|axis=x')
                t.put(sx, y + 1, sz, 'hay_block|axis=x')
            else:
                if not z.piece(cx, cz, 'chained_skeleton', face):
                    t.put(cx, y + 1, cz, 'cauldron')
                    z.plan.occ.add((cx, y, cz))
                else:
                    t.put(sx, y + 1, sz, 'cauldron')
            n_cells += 1
    mid = (w1 + w2) // 2
    z.carpet([at(i, mid) for i in range(a1, a2 + 1)], 'gray_carpet')
    for i in range(a1 + 4, a2 - 3, 7):
        hang_light(z, *at(i, mid))
    far = a2 - 2
    for o in (-1, 1):
        z.piece(*at(far, mid + o * 2), z.P['chair'], 'west' if ax == 'x' else 'north')
    z.piece(*at(far, mid), z.P['table'], 'north')
    if beasts:   # the keeper's end: a table with a whip rack and stacked feed instead of the instruments
        for o in (-2, 2):
            z.piece(*at(a1 + 2, mid + o), 'hay_block|axis=x' if False else 'barrel|facing=up', 'north')
    else:
        for o, name in ((-2, 'iron_maiden'), (2, 'torture_rack')):
            z.put(*at(a1 + 2, mid + o), B(name, 'east' if ax == 'x' else 'south'))
    z.asked += 6 + n_cells
    return z


def ritual_chamber(z):
    """A ritual chamber: a rune ring and cross inlaid in the floor round a blood altar on a plinth in the middle, a ring of eight candelabra, skull candles
    and braziers on the diagonals, banners and statues and candle racks in the wall bays, a hanging light over the altar. The altar's front is reserved
    for the player."""
    t = z.t
    cx, cz = z.center()
    ring = []
    for x in range(cx - 6, cx + 7):
        for zz in range(cz - 6, cz + 7):
            d = math.hypot(x - cx, zz - cz)
            if 4.5 <= d <= 5.5 or (min(abs(x - cx), abs(zz - cz)) == 0 and 1 < d <= 5.5):
                ring.append((x, zz))
    floor_inlay(z, ring, n('crypt_rune_floor') if have('crypt_rune_floor') else 'red_nether_bricks')
    floor_inlay(z, [(cx + a, cz + b) for a in (-1, 0, 1) for b in (-1, 0, 1)], 'chiseled_polished_blackstone')
    z.piece(cx, cz, z.P['altar'], 'north', access=(cx, cz + 1))
    for k in range(8):
        a = k / 8 * math.tau
        x, zz = round(cx + math.cos(a) * 4), round(cz + math.sin(a) * 4)
        z.piece(x, zz, z.P['candelabra'] if k % 2 == 0 else 'skull_candles', 'north')
    for dx, dz in ((6, 6), (-6, 6), (6, -6), (-6, -6)):
        z.piece(cx + dx, cz + dz, z.P['brazier'], 'north')
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, [z.P['statue'], ('banner', 4), 'penitent_candle_rack', ('banner', 4)], pitch=4, start=2)
    hang_light(z, cx, cz + 2, big=z.h >= 8)
    z.asked += 14
    return z


def beast_pen(z):
    return prison_block(z, beasts=True)


RECIPES = dict(orrery_room=orrery_room, star_library=star_library, foreman_office=foreman_office, beast_pen=beast_pen, belfry=belfry, ritual_chamber=ritual_chamber, prison_block=prison_block, crypt_hall=crypt_hall, ossuary_hall=ossuary_hall, ward=ward, surgery=surgery, torture_chamber=torture_chamber, forge_hall=forge_hall, quench_hall=quench_hall, ore_store=ore_store, throne_hall=throne_hall, nave=nave, side_chapel=side_chapel, scriptorium=scriptorium, feast_hall=feast_hall, armory=armory, barracks=barracks,
               laboratory=laboratory, kitchen=kitchen, cellar=cellar, treasury=treasury, war_room=war_room, bedchamber=bedchamber, ossuary_room=ossuary_room,
               shrine=shrine, sacristy=sacristy, baptistery=baptistery, watch_room=watch_room, antechamber=antechamber, crossing=crossing)


# ================================================================ passes over a whole template
BACK_TO_WALL = re.compile(r'(weapon_rack|torture_rack|iron_maiden|wine_rack|cobwebbed_shelf|wardrobe|bookcase|library_alchemist_shelf|library_scroll_rack|ossuary_shelf|'
                          r'reliquary|fireplace|_hearth|forge_hearth|ingot_rack|tool_wall|trophy_wall|pelt_rack|drying_rack|rifle_rack|armour_stand|armor_stand|'
                          r'penitent_candle_rack|gibbet|bone_totem)')
DECOR = re.compile(r'(chair|stool|table|desk|pew|rack|bookshelf|bookcase|barrel|crate|candelabra|statue|shelf|(^|_)bed$|coffin|urn|pile|pot|cage|'
                   r'maiden|lectern|globe|brazier|altar|sarcophag|anvil|cauldron|bench|stall|banner|bones?$)')


def _unpack(k):
    name, _, pr = k.partition('|')
    return base(name), dict(kv.split('=', 1) for kv in pr.split(',') if '=' in kv)


def _setprop(k, **kw):
    name, _, pr = k.partition('|')
    d = dict(kv.split('=', 1) for kv in pr.split(',') if '=' in kv)
    d.update(kw)
    return name + '|' + ','.join(f'{a}={b}' for a, b in sorted(d.items()))


def settle_chests(t, plan=None, radius=9):
    """Every loot chest ends up against a wall with a free front, lid free, facing the room. A chest standing in the open, or one that is shut in
    (solid over the lid, no free neighbour), moves to the nearest wall cell of the same floor. Returns (kept, turned, moved, stuck)."""
    kept = turned = moved = stuck = 0
    chests = [p for p, v in t.tiles.items() if str(v.get('id')) == 'minecraft:chest' and base(t.b.get(p)) == 'chest']
    # a chest written into the floor layer itself (floor all round it, nothing under it) stands on the floor instead
    for (x, y, z) in sorted(chests):
        below = t.at(x, y - 1, z)
        sides = [t.at(x + dx, y, z + dz) for dx, dz in DIRS.values()]
        if not (below and SK.full_cube(below)) and sum(1 for b in sides if b and SK.full_cube(b)) >= 3 and isair(t.at(x, y + 1, z)):
            floor = next(b for b in sides if b and SK.full_cube(b))
            tile = t.tiles.pop((x, y, z))
            t.b[(x, y + 1, z)] = t.b[(x, y, z)]
            t.tiles[(x, y + 1, z)] = tile
            t.b[(x, y, z)] = floor
    chests = [p for p, v in t.tiles.items() if str(v.get('id')) == 'minecraft:chest' and base(t.b.get(p)) == 'chest']
    for (x, y, z) in sorted(chests):
        key = t.b[(x, y, z)]

        def state(px, pz):
            return (px, pz)

        def front_ok(px, pz, d):
            fx, fz = px + DIRS[OPP[d]][0], pz + DIRS[OPP[d]][1]
            return isair(t.at(fx, y, fz)) or SOFT.search(base(t.at(fx, y, fz)) or '')

        lid_free = isair(t.at(x, y + 1, z)) or SOFT.search(base(t.at(x, y + 1, z)) or '')
        walls = [d for d, (dx, dz) in DIRS.items() if is_wall(t.at(x + dx, y, z + dz))]
        good = [d for d in walls if front_ok(x, z, d)]
        if lid_free and good:
            want = OPP[good[0]]
            cur = _unpack(key)[1].get('facing')
            if cur in OPP and is_wall(t.at(x + DIRS[OPP[cur]][0], y, z + DIRS[OPP[cur]][1])) and front_ok(x, z, OPP[cur]):
                kept += 1
            else:
                t.b[(x, y, z)] = _setprop(key, facing=want)
                turned += 1
            continue
        # relocate
        best = None
        for r in range(1, radius + 1):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if max(abs(dx), abs(dz)) != r:
                        continue
                    px, pz = x + dx, z + dz
                    if (px, y, pz) in t.b and not (isair(t.at(px, y, pz)) or SOFT.search(base(t.at(px, y, pz)) or '')):
                        continue
                    if not isair(t.at(px, y + 1, pz)) or not isair(t.at(px, y + 2, pz)):
                        continue
                    below = t.at(px, y - 1, pz)
                    if not (below and SK.full_cube(below)):
                        continue
                    ws = [d for d, (ddx, ddz) in DIRS.items() if is_wall(t.at(px + ddx, y, pz + ddz)) and front_ok(px, pz, d)]
                    if not ws or (plan and any((px, pz) in zz.hard for zz in plan.zones)):
                        continue
                    # not in a doorway: both side cells must not both be open to a corridor (a wall cell must flank it)
                    if any(t.tiles.get((px + a, y, pz + b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b)):
                        continue
                    best = (px, pz, OPP[ws[0]])
                    break
                if best:
                    break
            if best:
                break
        if best:
            px, pz, f = best
            tile = t.tiles.pop((x, y, z))
            t.b[(x, y, z)] = 'air'
            t.b[(px, y, pz)] = _setprop(key, facing=f)
            t.tiles[(px, y, pz)] = tile
            moved += 1
        else:
            stuck += 1
    return kept, turned, moved, stuck


def orient_props(t):
    """Back-to-wall props (racks, wardrobes, maidens, shelves, hearths) whose back is not on a wall turn it to the wall next to them. Returns (fixed, loose)."""
    fixed = loose = 0
    for pos, key in list(t.b.items()):
        b, pr = _unpack(key)
        if 'facing' not in pr or not BACK_TO_WALL.search(b) or pr['facing'] not in OPP:
            continue
        x, y, z = pos
        cur = pr['facing']
        if is_wall(t.at(x + DIRS[OPP[cur]][0], y, z + DIRS[OPP[cur]][1])):
            continue
        cands = [d for d, (dx, dz) in DIRS.items() if is_wall(t.at(x + dx, y, z + dz)) and isair(t.at(x + DIRS[OPP[d]][0], y, z + DIRS[OPP[d]][1]))]
        if cands:
            t.b[pos] = _setprop(key, facing=OPP[cands[0]])
            fixed += 1
        else:
            loose += 1
    return fixed, loose


def spawner_dais(t, plan=None, trim='polished_blackstone_bricks', accent='chiseled_polished_blackstone'):
    """Every spawner stands on a 3x3 plinth with four candles; the 5x5 round it is cleared of furniture so mobs have a place to stand."""
    n_ = 0
    for (x, y, z), tile in list(t.tiles.items()):
        if str(tile.get('id')) != 'minecraft:mob_spawner':
            continue
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                for dy in (0, 1):
                    p = (x + dx, y + dy, z + dz)
                    k = t.b.get(p)
                    if k and p not in t.tiles and DECOR.search(base(k)) and not is_wall(k):
                        t.b[p] = 'air'
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                p = (x + dx, y - 1, z + dz)
                k = t.b.get(p)
                if k is None or isair(k) or SK.full_cube(k) or re.search(r'(slab|stairs|carpet)', base(k)):
                    if (dx, dz) != (0, 0) and abs(dx) + abs(dz) == 2:
                        t.b[p] = accent
                    else:
                        t.b[p] = trim
        for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            p = (x + dx, y, z + dz)
            if isair(t.at(*p)) and (t.at(x + dx, y - 1, z + dz) in (accent, trim)):
                t.b[p] = candle('', 3, True)
        n_ += 1
    return n_


# ---- light
_emit_cache = {}
LIGHT_EMIT = [(re.compile(r'(soul_lantern|soul_torch|soul_campfire|soul_fire)'), 10),
              (re.compile(r'((^|_)lantern$|sea_lantern|glowstone|shroomlight|froglight|jack_o_lantern|redstone_lamp|beacon|^lava$|campfire|^fire$|end_rod|torch|candelabra|'
                          r'chandelier|brazier|sconce|street_lamp|(^|_)lamp|lumin|radiant|glow_|lantern_fungus|ember|_hearth|forge_hearth|crying_obsidian|enchanting|conduit|^magma_block|'
                          r'blast_furnace|^furnace|^smoker)'), 14),
              (re.compile(r'candle'), 6)]
NOLIGHT = re.compile(r'(glass$|_glass$|pane|bars|leaves|^water|cobweb|vine|chain|ladder|rail|carpet|_rug|fence|sign|banner|button|plate|torch|lantern|candle|'
                     r'flower|grass|fern|sapling|mushroom|lichen|bloom|head|skull|lever|redstone|string|scaffolding|moss|petals|snow$|chandelier|brazier|candelabra|sconce)')


def _light_of(key):
    if key in _emit_cache:
        return _emit_cache[key]
    b, pr = _unpack(key)
    e = 0
    if not (pr.get('lit') == 'false'):
        for rx, v in LIGHT_EMIT:
            if rx.search(b):
                e = v
                break
        if e and b.startswith('candle') and not pr.get('lit') == 'true':
            e = 0
    opaque = not (isair(key) or NOLIGHT.search(b) or re.search(r'(slab|stairs|trapdoor|_door$)', b) or re.search(r'(pile|pot$|statue|altar|bed$|table|desk|chair|pew|rack|shelf|crate|barrel)', b))
    stand = bool(SK.full_cube(key)) if not isair(key) else False
    _emit_cache[key] = (e, opaque, stand, isair(key) or bool(SOFT.search(b)) or bool(re.search(r'(carpet|_rug|candle|pressure|banner|torch|lantern|vine|chain|sign|button|ladder|string|cobweb)', b)))
    return _emit_cache[key]


def light_arrays(t):
    import numpy as np
    xs = [p[0] for p in t.b]
    ys = [p[1] for p in t.b]
    zs = [p[2] for p in t.b]
    lo = (min(xs), min(ys), min(zs))
    hi = (max(xs), max(ys), max(zs))
    shape = (hi[0] - lo[0] + 1, hi[1] - lo[1] + 1, hi[2] - lo[2] + 1)
    ids = {}
    table = []
    g = np.full(shape, -1, dtype=np.int32)
    ground = getattr(t, 'G', 0)
    for (x, y, z), k in t.b.items():
        i = ids.get(k)
        if i is None:
            i = ids[k] = len(table)
            table.append(_light_of(k))
        g[x - lo[0], y - lo[1], z - lo[2]] = i
    table.append((0, False, False, True))
    air_i = len(table) - 1
    table.append((0, True, True, False))          # unwritten cell under the ground: the rock round the structure
    g = np.where(g < 0, air_i, g)
    rock = (g == air_i)
    gy = np.arange(shape[1])[None, :, None] + lo[1] <= ground
    g = np.where(rock & gy, air_i + 1, g)
    emit = np.array([a for a, b, c, d in table], dtype=np.int8)
    opaque = np.array([b for a, b, c, d in table], dtype=bool)
    stand = np.array([c for a, b, c, d in table], dtype=bool)
    free = np.array([d for a, b, c, d in table], dtype=bool)
    return lo, emit[g], ~opaque[g], stand[g], free[g]


def block_light(E, T):
    import numpy as np
    L = E.copy()
    for _ in range(15):
        src = np.where(T, L, 0).astype(np.int8)
        new = L.copy()
        for ax in range(3):
            for sh in (1, -1):
                r = np.roll(src, sh, axis=ax)
                sl = [slice(None)] * 3
                sl[ax] = 0 if sh == 1 else -1
                r[tuple(sl)] = 0
                new = np.maximum(new, r - 1)
        if (new == L).all():
            break
        L = new
    return L


def dark_cells(t):
    """(lo, L, walkable-indoor mask): cells a player stands in under a ceiling within 14 blocks."""
    import numpy as np
    lo, E, T, stand, free = light_arrays(t)
    solid = stand
    w = np.zeros_like(free)
    w[:, 1:-2, :] = free[:, 1:-2, :] & free[:, 2:-1, :] & solid[:, :-3, :]
    ceil = np.zeros_like(free)
    for h in range(2, 15):
        ceil[:, :-h, :] |= (~T[:, h:, :]) | solid[:, h:, :]
    return lo, block_light(E, T), w & ceil, E, T, stand, free


LAMP_WALL = {'vesper': 'polished_blackstone_brick_wall', 'dawn': 'stone_brick_wall', 'pale': 'diorite_wall', 'frost': 'cobbled_deepslate_wall', 'cinder': 'blackstone_wall',
             'penitent': 'stone_brick_wall'}


def lamp_posts(t, plan=None, style='vesper', soul=False, rounds=12, spacing=8, wall=None, no_choke=False, thr=1):
    """Light the walkable indoor cells that sit at block light 0. A post is a wall block with a lantern on it, stood in a cell that touches a wall
    (never in a doorway or on a zone's reserved path). Returns the number of posts placed and the dark cells left."""
    import numpy as np
    wall = wall or LAMP_WALL.get(style, 'polished_blackstone_brick_wall')
    lamp = 'soul_lantern|hanging=false' if soul else 'lantern|hanging=false'
    placed = 0
    reserved = set()
    if plan:
        for zz in plan.zones:
            reserved |= zz.hard
    left = 0
    for rnd in range(rounds):
        lo, L, ind, E, T, stand, free = dark_cells(t)
        dark = ind & (L < thr)
        pts = np.argwhere(dark)
        left = len(pts)
        if not left:
            break
        taken = []
        order = sorted(map(tuple, pts), key=lambda p: (p[1], p[0], p[2]))
        for (a, b, c) in order:
            if any(abs(a - p[0]) <= spacing and abs(c - p[2]) <= spacing and abs(b - p[1]) <= 3 for p in taken):
                continue
            # nearest cell with a wall beside it and two free cells over a floor
            best = None
            for r in range(0, 9):
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if max(abs(dx), abs(dz)) != r:
                            continue
                        pa, pc = a + dx, c + dz
                        if not (0 <= pa < L.shape[0] and 0 <= pc < L.shape[2]) or not ind[pa, b, pc] or L[pa, b, pc] >= thr and r > 0:
                            continue
                        wx, wz = pa + lo[0], pc + lo[2]
                        if (wx, wz) in reserved:
                            continue
                        if no_choke and 0 < pa < L.shape[0] - 1 and 0 < pc < L.shape[2] - 1 and ((not T[pa - 1, b, pc] and not T[pa + 1, b, pc]) or (not T[pa, b, pc - 1] and not T[pa, b, pc + 1])):
                            continue                                   # a doorway or a one-wide passage: a post would block it
                        if any(t.tiles.get((wx + i, b + lo[1], wz + j)) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                            continue
                        nb = sum(1 for ddx, ddz in DIRS.values() if 0 <= pa + ddx < L.shape[0] and 0 <= pc + ddz < L.shape[2] and stand[pa + ddx, b, pc + ddz] and not T[pa + ddx, b, pc + ddz] and 0 <= b < L.shape[1] and True)
                        if (nb >= 1 or rnd >= 3) and free[pa, b + 1, pc] and free[pa, b, pc]:
                            best = (wx, b + lo[1], wz)
                            break
                    if best:
                        break
                if best:
                    break
            if best:
                x, y, z = best
                if isair(t.at(x, y, z)) or SOFT.search(base(t.at(x, y, z)) or ''):
                    t.b[(x, y, z)] = wall
                    t.b[(x, y + 1, z)] = lamp
                    placed += 1
                    taken.append((a, b, c))
        if not taken and rnd >= 3:
            break
    return placed, left
