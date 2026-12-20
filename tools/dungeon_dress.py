"""Room-by-room dressing of the giant dungeons (tools/dungeons.py calls `dress` on the designed template, before it is cut into jigsaw pieces).

The dungeon generators build the shells (halls, aisles, towers, crypts) and a first layer of decoration by kind. This module
adds what those leave empty or random: above-ground halls, aisles, chapels and transepts get a purpose and a recipe from
tools/rooms.py; then four passes run over the whole template for every dungeon:

  settle_chests   a loot chest moves from the open floor to a wall cell with a free front (never in the middle of a room)
  orient_props    back-to-wall props (racks, wardrobes, maidens, banners...) turn their back to the nearest wall
  spawner_dais    every spawner gets a small plinth and a cleared base so mobs have a place to stand
  lamp_posts      light, so no walkable indoor cell is left at block light 0 (see rooms.lamp_posts)

Per-structure zone tables live in ZONES; each function receives the template and a rooms.Plan. Everything is seeded by the structure
id, so the three jigsaw variants of a dungeon get identical dressing in the parts they share.

    python tools/dungeon_dress.py black_cathedral     build the dungeon in memory, dress it, write the plan images (no files in src/)
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
from rooms import B, isair, is_wall, base, DIRS, OPP, LEFT, RIGHT  # noqa: E402
import structures as SK  # noqa: E402
from structures import n, st, stairs, candle  # noqa: E402
from nbtlib import Compound, String  # noqa: E402

STYLE = {'black_cathedral': 'vesper', 'crimson_castle': 'vesper', 'blood_citadel': 'vesper', 'witchfinder_spire': 'dawn', 'gallows_fort': 'dawn', 'bone_colosseum': 'vesper'}
THEME_STYLE = {'catacomb': 'vesper', 'cathedral': 'vesper', 'vampire': 'vesper', 'hunter': 'dawn', 'asylum': 'pale', 'abbey': 'penitent', 'mine': 'dawn', 'den': 'frost',
               'fort': 'dawn', 'colosseum': 'frost', 'blood': 'vesper', 'bone': 'pale', 'forge': 'cinder', 'void': 'pale', 'flesh': 'vesper', 'ivory': 'pale', 'glacial': 'frost'}


# ---------------------------------------------------------------- helpers shared by the zone tables
def kill_loot(t, x1, y1, z1, x2, y2, z2):
    """Remove loot chests in a box (they are re-placed by the room recipes)."""
    for pos in [p for p, v in t.tiles.items() if x1 <= p[0] <= x2 and y1 <= p[1] <= y2 and z1 <= p[2] <= z2 and str(v.get('id')) in ('minecraft:chest', 'minecraft:barrel')]:
        t.b[pos] = 'air'
        del t.tiles[pos]
        if hasattr(t, 'stats'):
            t.stats['chests'] -= 1


def swap(t, x1, y1, z1, x2, y2, z2, names, to='air'):
    for pos in [p for p, v in t.b.items() if x1 <= p[0] <= x2 and y1 <= p[1] <= y2 and z1 <= p[2] <= z2 and base(v) in names]:
        t.b[pos] = to


def chest_here(z, tier=2, near=None, barrel=False):
    """A loot chest in the best wall slot of the zone (nearest to `near` if given); returns True when placed."""
    slots = z.wall_slots(1, window_ok=False)
    if near:
        slots.sort(key=lambda s: abs(s[0] - near[0]) + abs(s[1] - near[1]))
    for x, zz, d in slots:
        f = OPP[d]
        ax, az = z.ahead(x, zz, f)
        if (ax, az) in z.hard:
            continue
        if z.put(x, zz, 'barrel|facing=up' if barrel else 'chest|facing=%s,type=single' % f, access=(ax, az), pid=('chest', x, zz)):
            if hasattr(z.t, 'loot'):
                z.t.loot(x, z.y + 1, zz, tier, f, barrel=barrel)
            else:
                z.t.chest(x, z.y + 1, zz, z.plan.loot, f)
            return True
    return False


def unseal_spawners(t, style):
    """A spawner with no air round it (it was written inside solid blocks or inside the rock the template leaves unwritten) gets a 3x3x3 pocket of air
    on a small plinth, so mobs have somewhere to appear. Block entities and jigsaws are never overwritten."""
    n = 0
    for (x, y, zz), v in list(t.tiles.items()):
        if str(v.get('id')) != 'minecraft:mob_spawner':
            continue
        open_n = sum(1 for dx, dz in R.DIRS.values() if R.isair(t.at(x + dx, y, zz + dz)))
        if open_n or R.isair(t.at(x, y + 1, zz)):
            continue
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for dy in range(0, 3):
                    if (dx, dy, dz) != (0, 0, 0) and (x + dx, y + dy, zz + dz) not in t.tiles:
                        t.b[(x + dx, y + dy, zz + dz)] = 'air'
                if (x + dx, y - 1, zz + dz) not in t.tiles and not (dx == 0 and dz == 0):
                    t.b[(x + dx, y - 1, zz + dz)] = 'polished_blackstone_bricks'
        t.b[(x, y - 1, zz)] = t.b.get((x, y - 1, zz)) or 'chiseled_polished_blackstone'
        for dx, dz in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            t.b[(x + dx, y, zz + dz)] = 'candle|candles=3,lit=true,waterlogged=false'
        n += 1
    return n


def reserve_spawners(t, plan, box):
    """Mark the 5x5 round each spawner in the box as taken so no recipe furnishes it."""
    for (x, y, zz), v in t.tiles.items():
        if str(v.get('id')) == 'minecraft:mob_spawner' and box[0] <= x <= box[2] and box[1] <= zz <= box[3]:
            for a in range(x - 2, x + 3):
                for b in range(zz - 2, zz + 3):
                    plan.occ.add((a, y - 1, b))


def run_recipe(z, recipe, **kw):
    R.RECIPES[recipe](z, **kw)
    z.finish()
    return z


# ================================================================ black cathedral
def black_cathedral(t, P):
    """Rooms (floor G = 24, stand level 25):
    nave south       pews in rows facing the altar, aisle runner, aisle-end candelabra, lectern at the crossing end
    chancel (nave N) choir stalls facing the aisle, lectern at the sanctuary steps (the dais and altar stay as built)
    crossing         a founder's tomb with four candelabra under the lantern
    west aisle N     vestry (sacristy): vestments, desk, font, reliquary cabinet, rich chest       -> z 41..56
                     Chapel of the Veil: altar against the outer wall, statue, kneelers, pews     -> z 58..73
    east aisle N     chapter library (scriptorium) with a cache chest                              -> z 41..56
                     reliquary chapel: altar, relics, rich chest                                   -> z 58..73
    west aisle S     baptistery with the holy font                                                 -> z 95..116
    east aisle S     confessionals and a bell-ringers' bench                                       -> z 95..116
    west transept    Chapel of Bones: ossuary shelves and an altar at the end wall
    east transept    reliquary chapel (altar at the end wall) and a second vestry
    """
    G = 24
    y = G
    kill_loot(t, 15, G + 1, 41, 89, G + 1, 121)
    # old pews face away from the altar: take them out and lay the nave again
    swap(t, 43, G + 1, 96, 61, G + 1, 121, ('chapel_pew',))
    reserve_spawners(t, P, (15, 41, 89, 121))
    zones = []
    # ---- nave south (congregation)
    z = P.zone(44, 96, 60, 120, y, 'nave')
    R.nave(z, 'north', aisle=2)
    # lectern/pulpit on the crossing side of the aisle
    z.piece(49, 96, 'sun_lectern' if R.have('sun_lectern') else z.P['lectern'], 'south', access=(49, 97))
    z.finish()
    # ---- sanctuary: the apse dais built by the generator (altar, two candelabra, the bishop's bone throne behind it). Recorded as a room so the audit knows it
    z = P.zone(46, 38, 58, 50, y + 2, 'sanctuary', h=6)
    for q in ((52, 39), (52, 42), (49, 42), (55, 42)):
        z.hard.add(q)
    z.items += 4
    z.finish()
    # ---- chancel: choir stalls along the walls facing the aisle
    z = P.zone(44, 53, 60, 73, y, 'choir')
    for zz in range(55, 72):
        if zz % 4 == 1:
            continue
        z.put(44, zz, B(z.P['pew'], 'east'), pid=('stall', 44, zz))
        z.put(60, zz, B(z.P['pew'], 'west'), pid=('stall', 60, zz))
    for zz in (56, 66):
        z.put(45, zz, B(z.P['candelabra'], 'east'), pid=('c', 45, zz))
        z.put(59, zz, B(z.P['candelabra'], 'west'), pid=('c', 59, zz))
    z.carpet([(x, zz) for x in (51, 52, 53) for zz in range(52, 74)])
    z.items += 4
    z.finish()
    # ---- crossing
    z = P.zone(46, 78, 58, 90, y, 'crossing')
    R.crossing(z)
    z.finish()
    # ---- west aisle north
    z = P.zone(29, 41, 41, 56, y, 'sacristy')
    run_recipe(z, 'sacristy')
    chest_here(z, 3, near=(29, 48))
    z.finish()
    z = P.zone(29, 58, 41, 73, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='west')
    # ---- east aisle north
    z = P.zone(63, 41, 75, 56, y, 'scriptorium')
    run_recipe(z, 'scriptorium')
    chest_here(z, 2, near=(75, 50))
    z.finish()
    z = P.zone(63, 58, 75, 73, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='east')
    chest_here(z, 2, near=(75, 65))
    z.finish()
    # ---- aisles south
    z = P.zone(29, 95, 41, 116, y, 'baptistery')
    run_recipe(z, 'baptistery')
    z = P.zone(63, 95, 75, 116, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='east', statue=True)
    # ---- bell towers: two belfry floors each (the tower's own cache chest stays)
    for bx1, bx2 in ((28, 40), (64, 76)):
        for fy in (35, 47):
            z = P.zone(bx1, 120, bx2, 131, fy, 'belfry')
            run_recipe(z, 'belfry')
    # ---- transept
    z = P.zone(16, 76, 29, 92, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='west')
    z = P.zone(30, 76, 41, 92, y, 'ossuary_room')
    run_recipe(z, 'ossuary_room')
    chest_here(z, 2, near=(30, 84))
    z.finish()
    z = P.zone(76, 76, 88, 92, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='east', statue=True)
    z = P.zone(63, 76, 75, 92, y, 'sacristy')
    run_recipe(z, 'sacristy')


def strip_bays(P, box, y, d, seq, pitch=3, start=1):
    """A side strip of a nave (between the pews and the wall): wall bays of seq against the wall in direction d."""
    z = P.zone(box[0], box[1], box[2], box[3], y, 'aisle')
    R.bays(z, d, seq, pitch=pitch, start=start)
    z.asked += 4
    z.finish()
    return z


def bone_basilica(t, P):
    """Cross-shaped basilica, floor G = 20. South nave: pews facing the throne; north chancel: choir stalls along a carpeted way to the bone throne;
    crossing: a founder's tomb; west transept: a chapel of the bones and an ossuary; east transept: a scriptorium and a reliquary chapel;
    soul-fire aisles with ossuary niches, banners and braziers down both long walls."""
    G = 20
    y = G
    kill_loot(t, 11, G + 1, 21, 93, G + 1, 103)
    swap(t, 36, G + 1, 76, 68, G + 1, 102, ('chapel_pew',))
    reserve_spawners(t, P, (11, 21, 93, 103))
    z = P.zone(41, 76, 63, 102, y, 'nave')
    R.nave(z, 'north', aisle=2)
    z.piece(51, 76, z.P['lectern'], 'south', access=(51, 77))
    z.finish()
    seq = ['pale_ossuary_shelf', ('banner', 4), z.P['brazier'], ('banner', 4)]
    for box, d in (((35, 76, 39, 102), 'west'), ((65, 76, 69, 102), 'east'), ((35, 32, 39, 51), 'west'), ((65, 32, 69, 51), 'east')):
        strip_bays(P, box, y, d, seq, pitch=3)
    # chancel: choir stalls, a runner, candelabra
    z = P.zone(40, 32, 64, 51, y, 'choir')
    for zz in range(33, 51):
        if zz % 4 == 1:
            continue
        z.put(40, zz, B(z.P['pew'], 'east'), pid=('stall', 40, zz))
        z.put(64, zz, B(z.P['pew'], 'west'), pid=('stall', 64, zz))
    for zz in (36, 46):
        z.put(41, zz, B(z.P['candelabra'], 'east'), pid=('c', 41, zz))
        z.put(63, zz, B(z.P['candelabra'], 'west'), pid=('c', 63, zz))
    z.carpet([(x, zz) for x in (51, 52, 53) for zz in range(31, 53)], 'black_carpet')
    z.items += 4
    z.finish()
    # the sanctuary flanks of the throne
    for box, d in (((35, 22, 45, 31), 'west'), ((59, 22, 69, 31), 'east')):
        strip_bays(P, box, y, d, [('banner', 5), z.P['brazier'], 'pale_ossuary_shelf'], pitch=3)
    # crossing
    z = P.zone(35, 53, 69, 71, y, 'crossing')
    R.crossing(z)
    z.finish()
    # west transept
    z = P.zone(12, 53, 22, 71, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='west')
    z = P.zone(23, 53, 34, 71, y, 'ossuary_room')
    run_recipe(z, 'ossuary_room')
    chest_here(z, 2, near=(30, 62))
    z.finish()
    # east transept
    z = P.zone(70, 53, 81, 71, y, 'sacristy')
    run_recipe(z, 'sacristy')
    chest_here(z, 2, near=(78, 62))
    z.finish()
    z = P.zone(82, 53, 92, 71, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='east')
    chest_here(z, 3, near=(90, 62))
    z.finish()


def void_cathedral(t, P):
    """Cross-shaped cathedral on a void island, floor G = 30. South nave (the entrance): pews facing the crossing, a runner, a lectern, statues and
    banners down both walls; north nave: the approach to Nyx (antechamber: banner and statue series, a sealed-gate relief, braziers, a lectern and
    a skull-candle shrine); the crossing is the boss arena and is left alone; west transept: a chapel of the void and a scriptorium; east
    transept: a vestry and a reliquary chapel."""
    G = 30
    y = G
    kill_loot(t, 17, G + 1, 23, 95, G + 1, 99)
    reserve_spawners(t, P, (17, 23, 95, 99))
    z = P.zone(45, 73, 67, 99, y, 'nave')
    R.nave(z, 'north', aisle=2)
    z.piece(56, 73, z.P['lectern'], 'south', access=(56, 74))
    z.finish()
    seq = [z.P['statue'], ('banner', 5), z.P['brazier'], ('banner', 5)]
    for box, d in (((41, 73, 44, 99), 'west'), ((68, 73, 71, 99), 'east')):
        strip_bays(P, box, y, d, seq, pitch=4)
    z = P.zone(41, 23, 71, 49, y, 'antechamber')
    R.antechamber(z, toward='south')
    z.finish()
    z = P.zone(17, 51, 27, 71, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='west')
    chest_here(z, 3, near=(19, 56))
    z.finish()
    z = P.zone(28, 51, 40, 71, y, 'scriptorium')
    run_recipe(z, 'scriptorium')
    chest_here(z, 2, near=(37, 60))
    z.finish()
    z = P.zone(72, 51, 83, 71, y, 'sacristy')
    run_recipe(z, 'sacristy')
    chest_here(z, 2, near=(80, 62))
    z.finish()
    z = P.zone(84, 51, 95, 71, y, 'side_chapel')
    run_recipe(z, 'side_chapel', altar='east')
    chest_here(z, 3, near=(93, 66))
    z.finish()


def drowned_abbey(t, P):
    """The roofless abbey church (floor G = 14): a nave of rotted pews facing the east end, an aisle runner, a lectern; a chancel with the altar, candelabra and
    a statue; the four arcaded walks of the flooded cloister with monk statues, benches, candle racks and banners down the walls. The chapter house and
    dormitory block and the sunken crypt below are built from the room kinds."""
    G = 14
    y = G
    kill_loot(t, 19, G + 1, 21, 73, G + 1, 37)
    reserve_spawners(t, P, (19, 21, 73, 37))
    z = P.zone(21, 22, 62, 36, y, 'nave')
    R.nave(z, 'east', aisle=2, ruin=.4)
    z.piece(21, 29, z.P['lectern'], 'east', access=(22, 29)) if False else None
    z.finish()
    z = P.zone(63, 22, 73, 36, y, 'chancel')
    R.altar_group(z, 'east')
    for zz in (24, 34):
        z.piece(66, zz, z.P['statue'], 'east')
        z.piece(72, zz, z.P['candelabra'], 'west')
    z.carpet([(x, zz) for x in range(63, 73) for zz in (28, 29, 30)], 'green_carpet')
    chest_here(z, 3, near=(72, 24))
    z.finish()
    seq = ['penitent_monk_statue', 'street_park_bench', 'penitent_candle_rack', ('banner', 3)]
    for box, d in (((23, 45, 61, 48), 'north'), ((23, 80, 61, 83), 'south'), ((23, 49, 26, 79), 'west'), ((58, 49, 61, 79), 'east')):
        strip_bays(P, box, y, d, seq, pitch=4)


def ivory_colossus(t, P):
    """The four spawners that were sealed in the solid plinth of the colossus get real rooms: a 7x7 bone-warden chamber carved into each corner of the
    plinth's base tier (three high, floor on the ground), a 3-wide passage out to the plinth's outer face, the spawner on its plinth in the middle,
    ossuary niches and candles round it and a keeper's chest in two of them. The arena, the halls and the statue are not touched."""
    G = 22
    n = 0
    for k, (sx, sz) in enumerate(((30, 30), (84, 30), (30, 96), (84, 96))):
        face = 16 if sx < 56 else 96
        step = -1 if sx < 56 else 1
        for x in range(sx - 3, sx + 4):
            for zz in range(sz - 3, sz + 4):
                for y in range(G + 1, G + 4):
                    if not (x == sx and zz == sz and y == G + 1):
                        t.b[(x, y, zz)] = 'air'
        for x in range(min(face, sx), max(face, sx) + 1):
            for zz in range(sz - 1, sz + 2):
                for y in range(G + 1, G + 4):
                    t.b[(x, y, zz)] = 'air'
                t.b[(x, G, zz)] = t.b.get((x, G, zz)) or 'polished_andesite'
        z = P.zone(sx - 3, sz - 3, sx + 3, sz + 3, G, 'ossuary_room', h=4, seed=77 + k)
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                z.hard.add((sx + dx, sz + dz))
        R.RECIPES['ossuary_room'](z)
        if k % 2 == 0:
            chest_here(z, 2, near=(sx, sz))
        z.finish()
        n += 1
    # the stair inside the statue starts in mid-air: a landing of ivorite bricks under its foot, so the climb can be entered
    for zz in range(52, 55):
        for x in (52, 53):
            if R.isair(t.at(x, 58, zz)):
                t.b[(x, 58, zz)] = 'noctis:ivorite_bricks'
    return n


# ================================================================ recipes plugged into the dungeon room kinds
def plan_of(t):
    """The template's Plan (created on first use; the dungeon room decorators call this while the shell is being built)."""
    if getattr(t, '_plan', None) is None:
        key = (t.th or {}).get('key') if getattr(t, 'th', None) else None
        style = STYLE.get(t.id) or THEME_STYLE.get(key, 'vesper')
        t._plan = R.Plan(t, t.id, style)
        t._plan.loot = f'dungeons/{t.id}_rich'
    return t._plan


def zone_of(t, r, kind, shrink=None):
    """A Zone on the inside of a dungeon Room r; `shrink` = (x2, z2) override for rooms that lose a strip (a false wall)."""
    P = plan_of(t)
    x1, z1, x2, z2 = r.inner()
    if shrink:
        x2, z2 = shrink
    z = P.zone(x1, z1, x2, z2, r.y1, kind, h=max(3, r.y2 - r.y1), seed=int(t.r.random() * 1e9), listed=False)
    reserve_doors(z, t, r)
    return z


def reserve_doors(z, t, r):
    """Stairs and passages the shell was built with stay clear, and so do the arrival cells of the stair coming up from the room below."""
    cells = list(getattr(r, 'doors', []))
    for q in getattr(t, 'rooms', []):
        if q is not r and abs(q.y2 - r.y1) <= 1 and q.x1 < r.x2 and q.x2 > r.x1 and q.z1 < r.z2 and q.z2 > r.z1:
            cells += list(getattr(q, 'doors', []))
    for a, b in cells:
        for da in (-1, 0, 1):
            for db in (-1, 0, 1):
                z.hard.add((a + da, b + db))


def nest(z, t, th, mobs=None, count=3, near=5, elite=False):
    """A spawner on a defined dais: reserved before the recipe runs, placed after it."""
    return z.nest(2)


def put_nest(z, t, th, mobs=None, count=3, near=5, elite=False):
    at = getattr(z, 'nest_at', None)
    if at:
        mobs = mobs or (th.get('elite', th['mobs']) if elite else th['mobs'])
        t.spawn(at[0], z.y + 1, at[1], mobs, count=1 if elite else count, near=2 if elite else near)


def deco_hall_x(t, r, th):
    x1, z1, x2, z2 = r.inner()
    if (x2 - x1) < 9 or (z2 - z1) < 9:
        return D_old['hall'](t, r, th)
    z = zone_of(t, r, 'feast_hall')
    nest(z, t, th)
    R.feast_hall(z, rows=2 if (min(x2 - x1, z2 - z1) >= 13) else 1)
    z.finish()
    put_nest(z, t, th)


def deco_barracks_x(t, r, th):
    z = zone_of(t, r, 'barracks')
    nest(z, t, th)
    R.RECIPES[KIND_RECIPE.get((t.id, 'barracks'), 'barracks')](z)
    chest_here(z, 1, barrel=True)
    z.finish()
    put_nest(z, t, th)


def deco_kitchen_x(t, r, th):
    z = zone_of(t, r, 'kitchen')
    nest(z, t, th)
    R.kitchen(z)
    chest_here(z, 1, barrel=True)
    z.finish()
    put_nest(z, t, th)


def deco_lab_x(t, r, th):
    z = zone_of(t, r, 'laboratory')
    nest(z, t, th)
    R.RECIPES[KIND_RECIPE.get((t.id, 'lab'), 'laboratory')](z)
    chest_here(z, 2)
    z.finish()
    put_nest(z, t, th, ['minecraft:witch', 'plague_zombie'])


def deco_chapel_x(t, r, th):
    x1, z1, x2, z2 = r.inner()
    alongx = (x2 - x1) >= (z2 - z1)
    z = zone_of(t, r, 'chapel')
    nest(z, t, th)
    altar = 'east' if alongx else 'south'
    R.altar_group(z, altar)
    R.pew_block(z, altar, rows=tuple(range(4, (x2 - x1 if alongx else z2 - z1) - 3, 2)), width=(2, 3, 4) if min(x2 - x1, z2 - z1) >= 11 else (2, 3))
    cx, cz = z.center()
    z.carpet([(x, cz + o) for x in range(z.x1, z.x2 + 1) for o in (-1, 0, 1)] if alongx else [(cx + o, zz) for zz in range(z.z1, z.z2 + 1) for o in (-1, 0, 1)])
    for side in (('north', 'south') if alongx else ('west', 'east')):
        R.bays(z, side, ['penitent_candle_rack' if R.have('penitent_candle_rack') else z.P['candelabra'], ('banner', 4), z.P['statue'], ('banner', 4)], pitch=3, start=2)
    chest_here(z, 2, near=z.edge(altar, 0)[0])
    z.finish()
    put_nest(z, t, th)


def deco_guard_x(t, r, th):
    z = zone_of(t, r, 'armory')
    nest(z, t, th)
    R.armory(z)
    chest_here(z, 1)
    z.finish()
    put_nest(z, t, th, elite=True)


LIB_RECIPE = {'astral_observatory': 'star_library'}   # dungeon -> recipe of its library rooms (default: scriptorium)


def deco_library_x(t, r, th):
    """The library keeps its false bookcase and cache (dungeons.false_wall); the reading room is furnished on the open side."""
    import dungeons as D
    x1, z1, x2, z2 = r.inner()
    secret = D.false_wall(t, r, th, 3) if t.r.random() < .6 else False
    shrink = None
    if secret:
        alongx = (x2 - x1) >= (z2 - z1)
        shrink = (x2 - 4, z2) if alongx else (x2, z2 - 4)
    rec = LIB_RECIPE.get(t.id, 'scriptorium')
    z = zone_of(t, r, rec, shrink)
    nest(z, t, th)
    R.RECIPES[rec](z)
    z.finish()
    put_nest(z, t, th)


D_old = {}
KIND_RECIPE = {}   # (dungeon id, room kind) -> recipe replacing the default of that kind (none yet: asylum wards need the centre spine respected)


def _generic(kind, default, nest_mobs=None, chest=None, barrel=False, elite=False, **kw):
    def fn(t, r, th):
        name = KIND_RECIPE.get((t.id, kind), default)
        z = zone_of(t, r, name)
        nest(z, t, th)
        R.RECIPES[name](z, **kw)
        if chest:
            chest_here(z, chest, barrel=barrel)
        z.finish()
        put_nest(z, t, th, nest_mobs, elite=elite)
    return fn
OVERRIDE = {}          # dungeon id -> {(x1, z1, y1) of a Room: fn(t, r, th)}: the room is authored, not decorated


def author(t, r, th):
    """Called from dungeons.furnish_room: a room named in OVERRIDE is built by its own function. Returns True when it did."""
    fn = OVERRIDE.get(t.id, {}).get((r.x1, r.z1, r.y1))
    if fn is None:
        return False
    fn(t, r, th)
    r.authored = getattr(fn, 'kind', 'authored')
    return True


def install(DECO):
    """Replace the random room decorators of the kinds that have a recipe (called from tools/dungeons.py after DECO is built)."""
    for kind, fn in dict(hall=deco_hall_x, chapel=deco_chapel_x, library=deco_library_x).items():
        D_old[kind] = DECO[kind]
        DECO[kind] = fn
    import dungeon_auto
    dungeon_auto.install(DECO)


import castle_maren  # noqa: E402
import dungeon_rich  # noqa: E402
ZONES = dict(crimson_castle=castle_maren.dress, gallows_fort=lambda t, P: dungeon_rich.enrich(t, P, 'gallows_fort'), plague_asylum=lambda t, P: dungeon_rich.enrich(t, P, 'plague_asylum'), werewolf_den=lambda t, P: __import__('rich_werewolf_den').dress(t, P), blood_citadel=lambda t, P: dungeon_rich.enrich(t, P, 'blood_citadel'), black_cathedral=lambda t, P: (black_cathedral(t, P), __import__('rich_black_cathedral').post(t, P)), bone_basilica=bone_basilica, void_cathedral=void_cathedral, drowned_abbey=drowned_abbey, ivory_colossus=ivory_colossus)
import dungeon_rooms  # noqa: E402,F401  registers the authored rooms in OVERRIDE
LIGHT_MIN = {'crimson_castle': 6, 'gallows_fort': 5, 'plague_asylum': 5, 'werewolf_den': 5, 'blood_citadel': 5, 'black_cathedral': 5}      # structures whose rooms must reach this block light everywhere (the rest only avoid level 0)
SOUL = {'catacomb', 'asylum', 'flesh', 'void', 'glacial'}
FURN = re.compile(r'(chair|armchair|stool|(^|_)bench|settle|(^|_)pew|throne|sofa|couch|(^|_)table|desk|(^|_)bed($|_)|barrel|wardrobe|(^|_)shelf|bookcase|bookshelf|'
                  r'cabinet|crate|lectern|piano|coffin|sarcophag|fireplace|cauldron|anvil|statue|(^|_)rack|mirror|clock|brazier|altar|hutch|bedroll|(^|_)cot$|'
                  r'chest$|candelabra|reliquary|plinth|maiden|treasure_pile|crypt_urn|ossuary_shelf|font$|brewing_stand|furnace|smoker|grindstone)')


def record(t, P, name):
    """Write tools/rooms_log/<name>.json: every room the generator built (t.rooms) plus the zones of this module, with furniture counts."""
    import numpy as np
    pts = np.array([p for p, k in t.b.items() if FURN.search(base(k)) and not re.search(r'(wall_|hanging)', base(k))] or [(-9999, 0, 0)])
    extra = []
    for r in getattr(t, 'rooms', []):
        kind = str(r.kind)
        m = (pts[:, 0] >= r.x1) & (pts[:, 0] <= r.x2) & (pts[:, 2] >= r.z1) & (pts[:, 2] <= r.z2) & (pts[:, 1] >= r.y1) & (pts[:, 1] <= r.y2)
        area = (r.x2 - r.x1 - 1) * (r.z2 - r.z1 - 1)
        asked = 1 if kind in ('flooded', 'trap', 'puzzle', 'collapsed', 'hall') else max(2, area // 25)
        if getattr(r, 'authored', None):
            asked = 0
        kind = getattr(r, 'authored', None) or kind
        extra.append(dict(kind=kind, x1=r.x1, z1=r.z1, x2=r.x2, z2=r.z2, y1=r.y1, y2=r.y2, pieces=int(m.sum()), asked=asked, undone=0))
    P.dump(extra)
    return len(extra)


def dress(t, name):
    """Entry point from tools/dungeons.make (the template is still whole, in template coordinates)."""
    import dungeons as D
    key = (t.th or {}).get('key') if getattr(t, 'th', None) else None
    style = STYLE.get(name) or THEME_STYLE.get(key, 'vesper')
    P = R.Plan(t, name, style)
    P.loot = f'dungeons/{name}_rich'
    fn = ZONES.get(name)
    if fn:
        fn(t, P)
    # braziers hanging in the air (a generator wrote them one or two layers above the floor): stand them on the floor below
    for (x, y, z), k in list(t.b.items()):
        if 'brazier' in k.split('|')[0] and R.isair(t.at(x, y - 1, z)) and (x, y, z) not in t.tiles:
            for d in range(2, 8):
                b = t.at(x, y - d, z)
                if b and not R.isair(b) and R.SK.full_cube(b):
                    t.b[(x, y, z)] = 'air'
                    t.b[(x, y - d + 1, z)] = k
                    break
    # nothing stands in front of or behind a door
    for (x, y, zz), k in list(t.b.items()):
        if k.split('|')[0].endswith('iron_door') and 'half=lower' in k:
            for dx, dz in R.DIRS.values():
                c = t.at(x + dx, y, zz + dz)
                if c and R.DECOR.search(R.base(c)) is not None or c and re.search(r'(bone_pile|scattered_bones|skull|blood_pool|spilled_blood|blood_drip|rubble|cobweb|dust)', c):
                    if not R.is_wall(c):
                        t.b[(x + dx, y, zz + dz)] = 'air'
    # a ladder whose lowest rung stands in the floor layer (its front is floor): that rung becomes wall again, the foot starts one rung up
    for (x, y, zz), k in list(t.b.items()):
        if k.split('|')[0] == 'ladder' and 'ladder' not in (t.at(x, y - 1, zz) or ''):
            face = R._unpack(k)[1].get('facing', 'north')
            dx, dz = R.DIRS.get(face, (0, -1))
            front, back = t.at(x + dx, y, zz + dz), t.at(x - dx, y, zz - dz)
            if front and R.SK.full_cube(front) and back and R.SK.full_cube(back) and 'ladder' in (t.at(x, y + 1, zz) or ''):
                t.b[(x, y, zz)] = back
    unsealed = unseal_spawners(t, style)
    chests = R.settle_chests(t, P)
    # a chest's front is never littered: bone piles, blood and rubble stood there come off
    for (x, y, zz), v in list(t.tiles.items()):
        k = t.b.get((x, y, zz), '')
        if str(v.get('id')) == 'minecraft:chest' and R.base(k) == 'chest':
            d = R._unpack(k)[1].get('facing')
            if d in R.DIRS:
                fx, fz = x + R.DIRS[d][0], zz + R.DIRS[d][1]
                c = t.at(fx, y, fz)
                if c and re.search(r'(bone_pile|scattered_bones|skull|blood_pool|spilled_blood|blood_drip|rubble|cobweb|dust)', c):
                    t.b[(fx, y, fz)] = 'air'
    props = R.orient_props(t)
    spawn = R.spawner_dais(t, P)
    lamps = R.lamp_posts(t, P, style, soul=key in SOUL, thr=LIGHT_MIN.get(name, 1), spacing=6 if LIGHT_MIN.get(name, 1) > 1 else 8)
    if getattr(t, 'kit', None) is not None:
        t.kit.unshut()                 # a lamp post or a turned prop may have shut a container in again (tools/walk_check.py)
    import spring_proof
    spring_proof.apply(t, 'cave' if name == 'werewolf_den' else 'brick')     # no vanilla water or lava spring may start in our walls (tools/spring_proof.py)
    n_rooms = record(t, P, name) if D.CTX.get('v', 0) == 0 else 0
    t.dress_stats = dict(chests=chests, props=props, spawners=spawn, lamps=lamps, rooms=n_rooms, zones=len(P.zones))
    return P


if __name__ == '__main__':
    import os
    import dungeons as D
    from PIL import Image
    import audit_interiors as AI
    import plan_view as PV
    names = [a for a in sys.argv[1:] if not a.startswith('-') and not a.isdigit() and ',' not in a]
    out = Path(os.environ.get('NOCTIS_SCRATCH', 'build/dress'))
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        t = D.make(name)
        print(name, getattr(t, 'dress_stats', None))
        ymax = max(p[1] for p in t.b) + 1
        grid, nm, pr = AI.from_blocks(t.b, (t.sx, ymax, t.sz))
        for y in sorted({int(a) for a in sys.argv if a.isdigit()}):
            PV.CELL = 8
            PV.render_grid(grid, nm, pr, y, out / f'{name}_y{y}.png')
        for k, a in enumerate(a for a in sys.argv if re.fullmatch(r'\d+,\d+,\d+,\d+,\d+,\d+', a)):
            x1, y1, z1, x2, y2, z2 = (int(v) for v in a.split(','))
            c = SK.T(name, x2 - x1 + 1, y2 - y1 + 1, z2 - z1 + 1, 0)
            for (x, y, z), v in t.b.items():
                if x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2:
                    c.b[(x - x1, y - y1, z - z1)] = v
            rot = int(os.environ.get('ROT', '0'))
            SK.render(c, rot, scale=int(os.environ.get('SCALE', '22')), skip_skirt=False, bg=(24, 22, 30)).save(out / f'{name}_view{k}.png')
        print('wrote', out)
