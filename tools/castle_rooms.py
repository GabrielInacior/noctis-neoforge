"""Round 10: rooms authored by function for the big singles (thorn_court, vharn_citadel, fang_hold, hunter_village, vesper_city, nyx_sanctum).

The generic pass (`single_rooms.py`) gives a room whatever recipe the family and the storey suggest. Here every room has a purpose chosen by the faction:
a table of zones (rect, floor y, recipe, label, optional chest table) per structure, furnished with the dungeon/castle recipes of `rooms.py` plus the
recipes below (rose gallery, ballroom, pack hall, trophy hall, hide workshop, stable, apothecary, blood cellar, foundry hall, crystal nave ...).

  * `strip` takes the earlier furniture out of the room first, so a repeated run and the old generic pass leave no double furnishing;
  * `keep_clear` keeps the approaches of stairs and ladders free;
  * a chest, when the zone names a loot table, is put against a wall with its front free and its loot table written through `t.hollow_tiles`
    (castle_dress writes the block entity); a spawner is listed in `t.room_spawners` with a plinth of its own (a 3 x 3 inlay, clear air round it);
  * `LABELS[name]` keeps the (rect, y, label) of every room for the labelled plan images (`tools/room_plan.py`).

Called from castle_dress.dress() in place of single_rooms.furnish for the names in `AUTHORED`.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import rooms as R  # noqa: E402
import single_rooms as SR  # noqa: E402
from rooms import bays, hang_light, table_set, OPP, LEFT, RIGHT, DIRS, B, have  # noqa: E402
from structures import st  # noqa: E402

LABELS = {}
STRIP = re.compile(SR.FURN.pattern + r'|(carpet|_rug|rug_)|banner|candle|sconce|hearth|fountain|planter|trellis|market_stall|pelt|drying|totem|trophy|harpsichord|piano|'
                   r'gramophone|mirror|globe|orrery|scroll|map_table|hay_block|alchemist|bunk|pallet|bedroll|cot$|pew|kneeler|gravestone|ossuary|mortuary')
KEEP = re.compile(r'(stairs|ladder|_door|trapdoor|glass|pane|bars|fence|wall$|_wall|chain|lantern)')


# ------------------------------------------------------------------ extra recipes
def _lights(z, step=6, big=False):
    cx, cz = z.center()
    ax = z.long_axis()
    n = (z.x2 - z.x1) if ax == 'x' else (z.z2 - z.z1)
    for k in range(3, n - 1, step):
        hang_light(z, z.x1 + k if ax == 'x' else cx, cz if ax == 'x' else z.z1 + k, big=big or z.h >= 9)


def rose_gallery(z):
    """A glasshouse gallery: rose planters and trellises along the walls, a fountain in the middle with benches round it, greenhouse cases between the
    windows, a runner of thorn carpet, hanging lights."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, ['thorn_rose_planter', 'thorn_rose_trellis', 'thorn_rose_planter', 'thorn_greenhouse_case'], pitch=2, start=1)
    cx, cz = z.center()
    z.piece(cx, cz, 'thorn_fountain' if have('thorn_fountain') else 'thorn_blood_fountain', 'north')
    for dx, dz, f in ((-2, 0, 'east'), (2, 0, 'west'), (0, -2, 'south'), (0, 2, 'north')):
        z.piece(cx + dx, cz + dz, 'street_park_bench', f)
    ax = z.long_axis()
    run = [(x, z.center()[1]) for x in range(z.x1, z.x2 + 1)] if ax == 'x' else [(z.center()[0], zz) for zz in range(z.z1, z.z2 + 1)]
    z.carpet(run, 'green_carpet')
    _lights(z, 5)
    z.asked += 14
    return z


def ballroom(z):
    """A ball: a checkered floor, a harpsichord and a piano at one short wall, armchairs and standing mirrors along the long walls with statues and banners
    between, a line of grand chandeliers down the middle."""
    ax = z.long_axis()
    cells = [(x, zz) for x, zz in z.cells() if z.ground(x, zz)]
    R.floor_inlay(z, [(x, zz) for x, zz in cells if (x + zz) % 2 == 0 and not (x, zz) in z.hard], 'polished_blackstone')
    near = 'west' if ax == 'x' else 'north'
    e = z.edge(near, 0)
    for i, nm in ((len(e) // 2 - 2, 'vesper_harpsichord'), (len(e) // 2 + 1, 'vesper_upright_piano')):
        if 0 <= i < len(e):
            x, zz = e[i]
            z.piece(x, zz, nm, OPP[near], access=z.ahead(x, zz, OPP[near]))
    for side in (('north', 'south') if ax == 'x' else ('west', 'east')):
        bays(z, side, ['vesper_standing_mirror', z.P['armchair'], z.P['statue'], ('banner', 4)], pitch=3, start=2)
    far = OPP[near]
    bays(z, far, [z.P['candelabra'], ('banner', 4)], pitch=3, start=1)
    _lights(z, 5, big=True)
    z.asked += 14
    return z


def pack_hall(z):
    """The wolves' long hall: a bone table down the middle with benches, a stew cauldron and a hearth at the head, pelt racks and totems along the walls."""
    ax = z.long_axis()
    cx, cz = z.center()
    length = max((z.x2 - z.x1 if ax == 'x' else z.z2 - z.z1) - 6, 4)
    x0, z0 = (z.x1 + 4, cz) if ax == 'x' else (cx, z.z1 + 4)
    table_set(z, x0, z0, ax, length, name='ashen_bone_table')
    near = 'west' if ax == 'x' else 'north'
    e = z.edge(near, 0)
    x, zz = e[len(e) // 2]
    z.piece(x, zz, 'frost_hearth', OPP[near], access=z.ahead(x, zz, OPP[near]))
    for k in (-2, 2):
        ex, ez = (x, zz + k) if ax == 'x' else (x + k, zz)
        z.piece(ex, ez, 'frost_stew_cauldron', OPP[near])
    for side in (('north', 'south') if ax == 'x' else ('west', 'east')):
        bays(z, side, ['frost_pelt_rack', ('banner', 4), 'frost_totem_pole', 'ashen_pelt_rack'], pitch=3, start=2)
    _lights(z, 6)
    z.asked += 14
    return z


def trophy_hall(z):
    """Trophy hall: trophy walls and wolf statues between pike banners along every wall, a rune stone in the middle, a pelt runner."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, ['ashen_trophy_wall', ('banner', 4), 'frost_wolf_statue', 'frost_pelt_rack'], pitch=2, start=1)
    cx, cz = z.center()
    z.piece(cx, cz, 'frost_rune_stone', 'north')
    ax = z.long_axis()
    z.carpet([(x, cz) for x in range(z.x1, z.x2 + 1)] if ax == 'x' else [(cx, zz) for zz in range(z.z1, z.z2 + 1)], 'brown_carpet')
    _lights(z, 5)
    z.asked += 10
    return z


def hide_workshop(z):
    """Hide workshop: drying racks and pelt racks on the walls, smoke racks, a tanning cauldron and barrels, a worktable of bone in the middle."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, ['frost_drying_rack', 'frost_pelt_rack', 'ashen_smoke_rack', ('v', 'barrel|facing=up')], pitch=2, start=1)
    cx, cz = z.center()
    z.piece(cx, cz, 'ashen_bone_table', 'east')
    z.put(cx + 2, cz, 'cauldron')
    _lights(z, 5)
    z.asked += 10
    return z


def stable(z):
    """Stable: stalls of fence with a hay bale at the back and a barrel of feed, a water trough, lanterns on the posts."""
    ax = z.long_axis()
    placed = 0
    if ax == 'x':
        for xx in range(z.x1 + 1, z.x2 - 1, 3):
            for zz in (z.z1, z.z2):
                inner = zz + (1 if zz == z.z1 else -1)
                if z.free(xx, zz, 1) and z.free(xx + 1, zz, 1):
                    z.put(xx, zz, 'hay_block'); z.put(xx + 1, zz, ('barrel|facing=up'))
                    z.put(xx + 2, inner, 'oak_fence') if z.free(xx + 2, inner, 1) else None
                    placed += 1
    else:
        for zz in range(z.z1 + 1, z.z2 - 1, 3):
            for xx in (z.x1, z.x2):
                inner = xx + (1 if xx == z.x1 else -1)
                if z.free(xx, zz, 1) and z.free(xx, zz + 1, 1):
                    z.put(xx, zz, 'hay_block'); z.put(xx, zz + 1, 'barrel|facing=up')
                    z.put(inner, zz + 2, 'oak_fence') if z.free(inner, zz + 2, 1) else None
                    placed += 1
    cx, cz = z.center()
    z.put(cx, cz, 'water_cauldron|level=3') if z.free(cx, cz, 1) else None
    _lights(z, 5)
    z.asked += placed
    return z


def apothecary(z):
    """Apothecary: alchemist shelves along the walls, the laboratory bench group, a scroll rack."""
    R.laboratory(z)
    bays(z, z.long_axis() == 'x' and 'north' or 'west', ['library_alchemist_shelf', 'library_scroll_rack'], pitch=2, start=1)
    return z


def library_hall(z):
    """A noble library: scriptorium group plus library walls and a globe."""
    R.scriptorium(z)
    cx, cz = z.center()
    z.piece(cx + 1, cz + 1, 'library_globe', 'north')
    return z


def blood_cellar(z):
    """Blood cellar: barrel stacks along the walls, standing coffins at the back (the court sleeps below), a bloody cauldron."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, ['street_barrel_stack', 'vesper_standing_coffin', 'street_barrel_stack'], pitch=2, start=1)
    cx, cz = z.center()
    z.put(cx, cz, 'cauldron') if z.free(cx, cz, 1) else None
    z.asked += 8
    return z


def foundry_hall(z):
    """Foundry hall of the citadel: the forge recipe (crucibles, anvils, ingot racks) with armoury racks on the walls."""
    R.forge_hall(z)
    return z


def guard_room(z):
    return R.watch_room(z)


def gallery(z):
    """A portrait gallery: statues on plinths and standing mirrors along the walls between banners, a runner down the middle, benches, lights."""
    for side in ('north', 'south', 'west', 'east'):
        bays(z, side, [z.P['statue'], 'vesper_standing_mirror', ('banner', 4), 'pale_angel_statue'], pitch=2, start=1)
    cx, cz = z.center()
    z.piece(cx, cz, 'street_park_bench', 'north')
    ax = z.long_axis()
    z.carpet([(x, cz) for x in range(z.x1, z.x2 + 1)] if ax == 'x' else [(cx, zz) for zz in range(z.z1, z.z2 + 1)])
    _lights(z, 5)
    z.asked += 10
    return z


RECIPES = dict(gallery=gallery, rose_gallery=rose_gallery, ballroom=ballroom, pack_hall=pack_hall, trophy_hall=trophy_hall, hide_workshop=hide_workshop, stable=stable,
               apothecary=apothecary, library_hall=library_hall, blood_cellar=blood_cellar, foundry_hall=foundry_hall, guard_room=guard_room)
R.RECIPES.update(RECIPES)


# ------------------------------------------------------------------ the machinery
def strip(t, rect, y, h=5, clean=False):
    """Take the earlier furniture of a room out (never a structural block, stair, door or window)."""
    x1, z1, x2, z2 = rect
    n = 0
    if clean:
        h = 3                                       # feet to head room only: the ceiling and the floor of the storey above are structure
    for x in range(x1, x2 + 1):
        for zz in range(z1, z2 + 1):
            for yy in range(y + 1, y + h + 1):
                k = t.b.get((x, yy, zz))
                if k and not R.isair(k) and (clean or STRIP.search(R.base(k))) and not KEEP.search(R.base(k)) and not R.is_wall(k) and (x, yy, zz) not in t.tiles \
                        and not re.search(r'(chest|barrel)', R.base(k)) and (x, yy, zz) not in getattr(t, 'hollow_tiles', {}):
                    t.b[(x, yy, zz)] = 'air'
                    t.tiles.pop((x, yy, zz), None)
                    n += 1
    return n


def keep_clear(t, z, rect, y):
    x1, z1, x2, z2 = rect
    # a doorway the zone scan misses (a gap in the wall holding a plant, a pool of blood, a door block): the cell and two cells inside it stay clear
    for d, (dx, dz) in DIRS.items():
        for (x, zz) in z.edge(d, 0):
            ox, oz = x + dx, zz + dz
            if all(not R.is_wall(t.b.get((ox, y + j, oz))) and not R.is_window(t.b.get((ox, y + j, oz))) for j in (1, 2)) and z.ground(x, zz) and not z.inside(ox, oz):
                for k in range(0, 3):
                    z.hard.add((x - dx * k, zz - dz * k))
    for x in range(x1 - 1, x2 + 2):
        for zz in range(z1 - 1, z2 + 2):
            for yy in range(y + 1, y + 4):
                k = t.b.get((x, yy, zz))
                if k and re.search(r'(stairs|ladder)', R.base(k)):
                    for dx in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            z.hard.add((x + dx, zz + dz))


def place_chest(t, z, table):
    """A chest against a wall of the room, front free, loot table `table` (a name under chests/)."""
    for x, zz, d in z.wall_slots(1, window_ok=False):
        f = OPP[d]
        fx, fz = z.ahead(x, zz, f)
        if (x, zz) in z.hard or not R.isair(t.b.get((fx, z.y + 1, fz))):
            continue
        t.b[(x, z.y + 1, zz)] = st('chest', facing=f, type='single')
        if not hasattr(t, 'hollow_tiles'):
            t.hollow_tiles = {}
        t.hollow_tiles[(x, z.y + 1, zz)] = 'noctis:chests/' + table
        z.plan.occ.add((x, z.y, zz))
        return (x, z.y + 1, zz)
    return None


def place_spawner(t, z, mob, plinth='chiseled_polished_blackstone'):
    """A spawner on a 3 x 3 plinth in a clear spot of the room (two blocks of air round it)."""
    best = None
    for hh in (2, 1):                                   # two blocks of air over the plinth, or one in a low cell
        for x, zz in z.cells():
            ok = all(z.free(x + a, zz + b, hh) and (x + a, zz + b) not in z.hard for a in (-1, 0, 1) for b in (-1, 0, 1))
            if ok:
                sc = -abs(x - (z.x1 + z.x2) // 2) - abs(zz - (z.z1 + z.z2) // 2)
                if best is None or sc > best[0]:
                    best = (sc, x, zz)
        if best:
            break
    if not best:
        return None
    _, x, zz = best
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            t.b[(x + a, z.y, zz + b)] = plinth
            z.plan.occ.add((x + a, z.y, zz + b))
    t.b[(x, z.y + 1, zz)] = 'spawner'
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        t.b[(x + a, z.y + 1, zz + b)] = 'polished_blackstone_brick_wall'
        t.b[(x + a, z.y + 2, zz + b)] = 'soul_lantern|hanging=false'
    if not hasattr(t, 'room_spawners'):
        t.room_spawners = []
    t.room_spawners.append(dict(pos=(x, z.y + 1, zz), mob=mob))
    return (x, z.y + 1, zz)


def fit(t, rect, y):
    """The largest rectangle of standing floor inside the rect (feet over the floor block y), so a zone never takes in a wall or a stair hole."""
    x1, z1, x2, z2 = rect
    cells = set()
    for x in range(x1, x2 + 1):
        for zz in range(z1, z2 + 1):
            k = t.b.get((x, y, zz))
            if k and not R.isair(k) and R.SK.full_cube(k) and not any(R.is_wall(t.b.get((x, y + j, zz))) or R.is_window(t.b.get((x, y + j, zz))) for j in (1, 2)):
                cells.add((x, zz))
    best = None
    for a in range(x1, x2 + 1):
        for b in range(a + 2, x2 + 1):
            for c in range(z1, z2 + 1):
                for d in range(c + 2, z2 + 1):
                    if all((x, zz) in cells for x in range(a, b + 1) for zz in range(c, d + 1)):
                        ar = (b - a + 1) * (d - c + 1)
                        if best is None or ar > best[0]:
                            best = (ar, (a, c, b, d))
    return best[1] if best else None


def furnish(t, name, style, zones):
    """Furnish the zones: [dict(rect, y, recipe, label, chest, spawner, style)]. Returns [(recipe, rect, y, pieces)]."""
    plan = R.Plan(t, name, style)
    LABELS[name] = []
    done = []
    for zn in zones:
        rect, y = tuple(zn['rect']), zn['y']
        strip(t, rect, y, clean=zn.get('clean', False))
        if zn.get('fit', True):
            r2 = fit(t, rect, y)
            if r2 is None:
                print('  room skipped (no floor):', zn['label'], rect, y)
                continue
            rect = r2
        x1, z1, x2, z2 = rect
        z = plan.zone(x1, z1, x2, z2, y, zn['recipe'], style=zn.get('style'), h=zn.get('h'), seed=x1 * 31 + z1 * 17 + y, listed=False)
        keep_clear(t, z, rect, y)
        for q in zn.get('hard', []):
            z.hard.add(tuple(q))
        extra = []
        # the chest and the spawner plinth are placed first, so the recipe furnishes round them and never buries them
        if zn.get('chest'):
            extra.append('chest' if place_chest(t, z, zn['chest']) else 'no chest slot')
        if zn.get('spawner'):
            extra.append('spawner' if place_spawner(t, z, zn['spawner']) else 'no spawner base')
        try:
            R.RECIPES[zn['recipe']](z)
            z.finish()
        except Exception as e:
            print('  room skipped', zn['label'], zn['recipe'], rect, type(e).__name__, e)
            continue
        LABELS[name].append(dict(rect=rect, y=y, label=zn['label'], recipe=zn['recipe'], items=z.items, extra=extra))
        done.append((zn['recipe'], rect, y, z.items))
    import json
    (Path(__file__).parent / 'rooms_log').mkdir(exist_ok=True)
    (Path(__file__).parent / 'rooms_log' / (name + '.labels.json')).write_text(json.dumps(LABELS[name], indent=1))
    return done
