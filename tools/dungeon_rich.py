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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
import castle_kit as K  # noqa: E402
from rooms import OPP, isair, have  # noqa: E402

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


def run_spec(kit, z, spec, lore, pk):
    """One room: the spec is a dict (all keys optional), in this order of work:
    shelves=(sides, gap)  floor=(field, accent, step)  beams=True  walls=(seq, sides, pitch)  islands=(kinds, pitch, inset)  centre=kind
    chests=[table | (table, kwargs)]  sign=id  book=(title, author, id)  carpet=(colour, 'full'|'runner')  lights=pitch  big=True (chandelier)
    layers=theme  density=x  frames=n  webs=True  scatter=(items, n)"""
    P = z.P
    t = kit.t
    rect = (z.x1, z.z1, z.x2, z.z2)
    if spec.get('floor'):
        f, a, step = spec['floor']
        kit.floor(rect, z.y, f, a, step)
    if spec.get('beams'):
        kit.beams(rect, z.y)
    if spec.get('shelves'):
        sides, gap = spec['shelves']
        kit.shelf_wall(z, sides, 2, gap=gap)
    if spec.get('walls'):
        seq, sides, pitch = spec['walls']
        wall_bays(z, [pk.get(s, s) if isinstance(s, str) else s for s in seq], sides or ('north', 'south', 'west', 'east'), pitch)
    if spec.get('scatter'):
        items, n = spec['scatter']
        kit.scatter(z, [pk.get(i, i) if isinstance(i, str) else i for i in items if not isinstance(i, str) or ':' in i or have(pk.get(i, i)) or i in pk], n, seed=3)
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
    if spec.get('lights', 4):
        kit.lights(z, pitch=spec.get('lights', 4), big=spec.get('big', False))
    kit.layers(z, spec.get('layers', 'living'), density=spec.get('density', .07), webs=spec.get('webs', True), frames=spec.get('frames', 1), seed=K.h3(z.x1, z.y, z.z1) % 31)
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
        if callable(spec):
            spec(kit, z, lore)
        else:
            run_spec(kit, z, spec, lore, pk)
        zones.append(z)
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
    # a generator's wall decal (blood smear, cobweb) at head height may now sit above one of our chests: clear it, a chest needs its lid free
    for (x, y, zz), v in list(kit.t.tiles.items()):
        if str(v.get('id')) in ('minecraft:chest', 'minecraft:barrel'):
            above = kit.t.at(x, y + 1, zz)
            if above and any(k in above for k in ('blood_drip', 'cobweb', 'spilled_blood', 'dust')):
                kit.t.b[(x, y + 1, zz)] = 'air'
    return kit
