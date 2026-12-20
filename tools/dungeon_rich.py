"""Room enrichment for dungeon-class structures: the castle kit (tools/castle_kit.py) applied to the rooms a generator already built.

tools/dungeons.py builds the shell and a first layer of furniture per room kind. `enrich(t, P, name)` (registered in tools/dungeon_dress.ZONES) runs after
that: for every Room it reads a spec from the structure's profile (tools/rich_<structure>.py) and adds what the first layer never has: a field-and-accent floor,
beams, bookshelf walls, bays of themed props along the walls, free-standing sets, themed chests, a sign and a lectern book that say what the room was for,
layers of small things, hanging lights, item frames. The round towers go through tools/castle_towers.Tower. Everything is seeded, every piece has an access
cell and `Zone.finish()` undoes what a player could not reach, so a room is never shut.

A profile (tools/rich_*.py) is a module with:
    STYLE      rooms.py palette name ('dawn', 'vesper', 'pale', 'frost', ...)
    KINDS      room kind -> spec (see `run_spec`); a spec may be a function(kit, z, lore) for a hand-built room
    LORE       a dungeon_lore.Lore (signs and books of this structure)
    TOWERS     list of (name, cx, cz, y0, y1, toward, program) for the round towers
    extra(kit, P, lore)   optional: yards, set pieces, anything outside the rooms
"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
import castle_kit as K  # noqa: E402
from rooms import OPP, isair, have  # noqa: E402

OPP_DIRS = list(R.DIRS.items())
FURN_BLOCK = re.compile(r'(bookcase|bookshelf|shelf|rack|stand|hutch|cabinet|wardrobe|fireplace|hearth|statue|case|crate|barrel|banner|mirror|clock|desk|pew|bed|urn|niche|forge|furnace|anvil)')

CLEAR = re.compile(r'(table|dining|(^|_)slab$|rib_bones|bone_pile|_carpet|candle|desk|chair|(^|_)bench|stool|bookshelf|cauldron|brewing|shelf|hutch|bedroll|flower_pot|decorated_pot|skull|'
                   r'(^|_)bed$|rack|crate|barrel|urn|pedestal|anvil|grindstone|lectern|frame|sign|maiden|chained_skeleton|gibbet|prisoner_cage|mortuary|ribcage|holy_water)')
SKIP = {'flooded', 'puzzle', 'trap', 'collapsed', 'vault', 'hall', 'none', ''}


def wall_bays(z, seq, sides=('north', 'south', 'west', 'east'), pitch=2, start=1):
    n = 0
    seq = [s for s in seq if not isinstance(s, str) or ':' in s or have(s)]
    if not seq:
        return 0
    for d in sides:
        n += R.bays(z, d, seq, pitch=pitch, start=start)
    return n


def sign_at_door(kit, z, lore, sid, wood='dark_oak'):
    """The sign of a room: on the first free wall cell at head height, nearest to a doorway."""
    if not lore or sid not in lore.signs:
        return False
    keys = lore.sign_keys(sid)
    cells = []
    for d in ('north', 'south', 'west', 'east'):
        for x, zz in z.edge(d, 0):
            if (x, zz) in z.hard:
                continue
            near = min([abs(x - ex) + abs(zz - ez) for ex, ez, _ in z.entries] or [0])
            cells.append((near, x, zz, d))
    for near, x, zz, d in sorted(cells):
        if kit.sign(x, z.y + 3, zz, OPP[d], keys, wood):
            return True
    return False


def wall_notes(kit, z, lore, theme, n, wood='dark_oak', seed=0):
    """Small notices at eye height on free wall cells of the room (bed numbers, orders, warnings from lore.notes[theme]); at least 3 cells apart."""
    ids = lore.notes.get(theme) if lore else None
    if not ids or n <= 0:
        return 0
    rng = random.Random(K.h3(z.x1, z.y, z.z1) + 977 + seed)
    cells = []
    for x, zz in z.cells():
        if (x, zz) in z.hard or not isair(kit.t.at(x, z.y + 2, zz)):
            continue
        for d, (dx, dz) in OPP_DIRS:
            # a bare wall block behind the cell at eye height (furniture of one block may stand below the notice)
            k = kit.t.at(x + dx, z.y + 2, zz + dz)
            if k and R.is_wall(k) and not R.is_window(k) and FURN_BLOCK.search(R.base(k)) is None:
                cells.append((x, zz, {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}[d]))
    rng.shuffle(cells)
    placed, deck = [], []
    for x, zz, d in cells:
        if len(placed) >= n:
            break
        if any(abs(x - a) + abs(zz - b) < 3 for a, b in placed):
            continue
        if not deck:
            deck = list(ids)
            rng.shuffle(deck)
        sid = deck.pop()                   # every notice of a theme once before any is repeated in this room
        if kit.sign(x, z.y + 2, zz, d, lore.sign_keys(sid), wood):
            placed.append((x, zz))
    return len(placed)


def floor_notes(kit, z, lore, theme, n, wood='dark_oak', seed=0):
    """Standing placards (a sign on a post) on free floor cells that touch a wall or a piece, so a room whose walls are all furniture still says something:
    a bed number, a bay label, a warning. At least 4 cells apart, never in a door front or in the walking line (a cell touching a wall or a piece only)."""
    ids = lore.notes.get(theme) if lore else None
    if not ids or n <= 0:
        return 0
    rng = random.Random(K.h3(z.x1, z.y, z.z1) + 4177 + seed)
    t = kit.t
    cells = []
    for x, zz in z.cells():
        if (x, zz) in z.hard or not z.free(x, zz, 1):
            continue
        near = [(dx, dz) for dx, dz in R.DIRS.values() if not isair(t.at(x + dx, z.y + 1, zz + dz)) or (x + dx, z.y, zz + dz) in z.plan.occ]
        if near and isair(t.at(x, z.y + 2, zz)):
            cells.append((x, zz, near[0]))
    rng.shuffle(cells)
    placed, deck = [], []
    for x, zz, (dx, dz) in cells:
        if len(placed) >= n:
            break
        if any(abs(x - a) + abs(zz - b) < 4 for a, b in placed):
            continue
        if not deck:
            deck = list(ids)
            rng.shuffle(deck)
        sid = deck.pop()
        rot = {(0, -1): 0, (1, 0): 4, (0, 1): 8, (-1, 0): 12}[(dx, dz)]        # the placard faces away from what it stands against: 0 south, 4 west, 8 north, 12 east
        if kit.post_sign(x, z.y + 1, zz, rot, lore.sign_keys(sid), wood):
            z.plan.occ.add((x, z.y, zz))
            placed.append((x, zz))
    return len(placed)


def run_spec(kit, z, spec, lore, pk):
    """One room: the spec is a dict (all keys optional), in this order of work:
    shelves=(sides, gap)  floor=(field, accent, step)  beams=True  walls=(seq, sides, pitch)  islands=(kinds, pitch, inset)  centre=kind
    chests=[table | (table, kwargs)]  sign=id  book=(title, author, id)  carpet=(colour, 'full'|'runner')  lights=pitch  big=True (chandelier)
    layers=theme  density=x  frames=n  webs=True  scatter=(items, n)"""
    P = z.P
    t = kit.t
    rect = (z.x1, z.z1, z.x2, z.z2)
    if spec.get('clear'):
        # the generator's first layer (a dissection table, a few shelves) is taken away so the room is built by its own profile only; chests, spawners,
        # lights, chains and the wainscot stay
        for (x, zz) in z.cells():
            for y in range(z.y + 1, z.y + 4):
                k = t.at(x, y, zz)
                if k and not isair(k) and CLEAR.search(R.base(k)) and (x, y, zz) not in t.tiles:
                    t.b[(x, y, zz)] = 'air'
    if spec.get('floor'):
        f, a, step = spec['floor']
        kit.floor(rect, z.y, f, a, step)
    if spec.get('beams'):
        kit.beams(rect, z.y)
    if spec.get('shelves'):
        sides, gap = spec['shelves']
        kit.shelf_wall(z, sides, 2, gap=gap)
    if spec.get('islands') and 'bedroll' in spec['islands'][0]:
        # beds first: their heads need the long walls, the bays and hutches fill what is left of them
        kit.bed_rows(z, pitch=3)
        spec = dict(spec, islands=([k for k in spec['islands'][0] if k != 'bedroll'], spec['islands'][1], spec['islands'][2]))
    if spec.get('walls'):
        seq, sides, pitch = spec['walls']
        wall_bays(z, [pk.get(s, s) if isinstance(s, str) else s for s in seq], sides or ('north', 'south', 'west', 'east'), pitch)
    if spec.get('walls2'):
        seq, sides, pitch = spec['walls2']
        wall_bays(z, [pk.get(s, s) if isinstance(s, str) else s for s in seq], sides or ('north', 'south', 'west', 'east'), pitch)
    if spec.get('scatter'):
        items, n = spec['scatter']
        kit.scatter(z, [pk.get(i, i) if isinstance(i, str) else i for i in items if not isinstance(i, str) or ':' in i or have(pk.get(i, i)) or i in pk], n, seed=3,
                    function=K.FUNC_OF_KIND.get(spec.get('function') or z.kind, spec.get('function')))
    if spec.get('islands'):
        kinds, pitch, inset = spec['islands']
        kit.islands(z, kinds, pitch=pitch, inset=inset, seed=K.h3(z.x1, z.y, z.z1) % 97)
    if spec.get('centre'):
        cx, cz = z.center()
        rng = random.Random(K.h3(cx, z.y, cz))
        kit.island(z, spec['centre'], cx, cz, rng)
    for c in spec.get('chests', []):
        table, kw = (c, {}) if isinstance(c, str) else c
        kit.chest(z, table, near=kw.get('near') or (z.x2, z.z2), key=kw.get('key'), barrel=kw.get('barrel', False))
    if spec.get('book') and lore:
        title, author, bid = spec['book']
        cells = [(x, zz, f) for f in ('north', 'south', 'west', 'east') for x, zz in z.edge(OPP[f], 1)]
        random.Random(K.h3(z.x1, z.y, z.z1)).shuffle(cells)
        for x, zz, f in cells:
            if kit.lectern_in(z, x, zz, f, title, author, lore.book_keys(bid)):
                break
    if spec.get('carpet'):
        col, mode = spec['carpet']
        cx, cz = z.center()
        if mode == 'full':
            z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in range(z.z1 + 1, z.z2)], col)
        elif z.long_axis() == 'x':
            z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in (cz - 1, cz, cz + 1)], col)
        else:
            z.carpet([(x, zz) for zz in range(z.z1 + 1, z.z2) for x in (cx - 1, cx, cx + 1)], col)
    if spec.get('sign'):
        sign_at_door(kit, z, lore, spec['sign'], spec.get('wood', 'dark_oak'))
    if lore and lore.notes:
        area = (z.x2 - z.x1 - 1) * (z.z2 - z.z1 - 1)
        wall_notes(kit, z, lore, spec.get('layers', 'living'), spec.get('notes', min(lore.note_cap, area // lore.note_div)), spec.get('wood', 'dark_oak'))
        floor_notes(kit, z, lore, spec.get('layers', 'living'), spec.get('placards', area // lore.placard_div if area >= 60 else 0), spec.get('wood', 'dark_oak'))
    if spec.get('lights', 4):
        kit.lights(z, pitch=spec.get('lights', 4), big=spec.get('big', False))
    kit.layers(z, spec.get('layers', 'living'), density=spec.get('density', .07), webs=spec.get('webs', True), frames=spec.get('frames', 1), seed=K.h3(z.x1, z.y, z.z1) % 31,
               function=spec.get('function'))
    z.asked += spec.get('asked', 8)


def room_zone(kit, P, r, kind):
    x1, z1, x2, z2 = r.inner()
    z = kit.zone((x1, z1, x2, z2), r.y1, kind, h=max(3, r.y2 - r.y1))
    import dungeon_dress as DDR
    DDR.reserve_doors(z, kit.t, r)
    # a spawner gets a cleared 5 x 5 base after the rooms are dressed (rooms.spawner_dais): nothing of ours goes within 3 cells of it
    for (px, py, pz), v in kit.t.tiles.items():
        if str(v.get('id')) == 'minecraft:mob_spawner' and abs(py - r.y1) <= 4:
            for dx in range(-3, 4):
                for dz in range(-3, 4):
                    z.hard.add((px + dx, pz + dz))
    # cells a player cannot walk to from a doorway (an inner wall's far side, a sealed alcove) get nothing: the flood fill would only undo it
    starts = [(x, zz) for x, zz, d in z.entries if z.walkable(x, zz)]
    if starts:
        seen = set(starts)
        dq = list(starts)
        while dq:
            x, zz = dq.pop()
            for dx, dz in R.DIRS.values():
                c = (x + dx, zz + dz)
                if c not in seen and z.walkable(*c):
                    seen.add(c)
                    dq.append(c)
        for c in z.cells():
            if c not in seen:
                z.hard.add(c)
    return z


def thin_lights(t, gap):
    """Hanging lanterns were tiled on a grid by the generator, the kit and the chandelier pass together (the asylum had 943 and 2588 chains: a ceiling
    carpeted with lamps). Keep a lantern only when no kept one hangs within `gap` cells on the plane (and 3 levels): the chain above a removed lantern goes
    with it. The lamp-post pass that runs afterwards (dungeon_dress, LIGHT_MIN) puts a post wherever a cell is left too dark."""
    hung = sorted((k for k, v in t.b.items() if str(v).startswith(('lantern', 'soul_lantern', 'minecraft:lantern', 'minecraft:soul_lantern')) and 'hanging=true' in str(v)),
                  key=lambda p: (p[0] * 7 + p[2] * 13, p[1]))
    kept = []
    removed = 0
    for (x, y, z) in hung:
        if any(abs(x - a) + abs(z - c) < gap and abs(y - b) <= 3 for a, b, c in kept):
            t.b[(x, y, z)] = 'air'
            yy = y + 1
            while 'chain' in str(t.b.get((x, yy, z), '')):
                t.b[(x, yy, z)] = 'air'
                yy += 1
            removed += 1
        else:
            kept.append((x, y, z))
    return removed


def enrich(t, P, name):
    import importlib
    prof = importlib.import_module('rich_' + name)
    kit = K.Kit(t, P, style=prof.STYLE)
    kit.wall_mix = getattr(prof, 'WALL_MIX', kit.wall_mix)
    t.kit = kit
    lore = prof.LORE
    pk = P.P
    zones = []
    for r in sorted(getattr(t, 'rooms', []), key=lambda q: (q.y1, q.x1, q.z1)):
        kind = str(getattr(r, 'authored', None) or r.kind)
        if kind in SKIP:
            continue
        spec = prof.KINDS.get(f'{kind}@{r.x1},{r.z1},{r.y1}') or prof.KINDS.get(kind)
        if spec is None:
            continue
        z = room_zone(kit, P, r, kind)
        if isinstance(spec, dict) and spec.get('kind'):
            z.kind = spec['kind']         # the log says what the room IS (a bathhouse, a records room), not which generator slot it came from
        if callable(spec):
            spec(kit, z, lore)
        else:
            run_spec(kit, z, spec, lore, pk)
        zones.append(z)
        if isinstance(spec, dict) and spec.get('kind'):
            r.authored = spec['kind']     # phase 9: the generator slot is logged under the name of what the profile made of it (no 'torture_chamber' log next to a 'bathhouse' zone)
    towers = []
    if hasattr(prof, 'prepare'):
        prof.prepare(kit, P, lore)
    if getattr(prof, 'TOWERS', None):
        import castle_towers as T
        for tname, cx, cz, y0, y1, toward, prog in prof.TOWERS:
            tw = T.Tower(kit, tname, cx, cz, y0, y1, toward, P)
            tw.lore = lore
            tw.build()
            for i, z in enumerate(tw.zones):
                T.floor_plan(prog, tw, i, z)
            zones += tw.zones
            towers.append(tw)
    if hasattr(prof, 'extra'):
        zones += prof.extra(kit, P, lore) or []
    for z in zones:
        z.finish()
    kit.hang()
    kit.unshut()
    thin_lights(kit.t, getattr(prof, 'LANTERN_GAP', 5))
    # a generator's wall decal (blood smear, cobweb) at head height may now sit above one of our chests: clear it, a chest needs its lid free
    for (x, y, zz), v in list(kit.t.tiles.items()):
        if str(v.get('id')) in ('minecraft:chest', 'minecraft:barrel'):
            above = kit.t.at(x, y + 1, zz)
            if above and any(k in above for k in ('blood_drip', 'cobweb', 'spilled_blood', 'dust')):
                kit.t.b[(x, y + 1, zz)] = 'air'
    return kit
