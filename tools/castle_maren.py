"""The interior of Countess Maren's castle (crimson_castle): the program that turns the empty shell into a household.

tools/dungeons.py builds the shell (crag, curtain wall, keep of four storeys over the throne hall, chapel and east range in the bailey, the dungeon under the
crag). `dress(t, P)` is registered in tools/dungeon_dress.ZONES and runs after the shell, before the lamp, chest and orientation passes. Rooms are rectangles on
the floor of a storey; `Kit.partition` walls whatever lies between them. The reusable parts are in tools/castle_kit.py; the text in tools/castle_lore.py; the
loot in tools/castle_loot.py. Layout (template coordinates, G = 30, storeys of 9: floors y 30 / 39 / 48 / 57):

  F1  y39  the Long Gallery round the throne hall: casts of faces in item frames and one empty frame
  F2  y48  west: stair hall, chancery, great hall.  east: stair hall, war room, library, map room, hidden study
  F3  y57  west: stair landing, mask atelier, dressing room, oratory, Maren's bedchamber.  east: marshal's quarters, counting house, strongroom, treasury
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
import castle_kit as K  # noqa: E402
import castle_lore as L  # noqa: E402
from rooms import B, isair, OPP, DIRS, have  # noqa: E402
from structures import st, candle  # noqa: E402

G = 30
FH = 9
IX1, IZ1, IX2, IZ2 = 45, 33, 83, 65          # inside the keep walls
BANNER = ('banner', 4)
BARREL = ('v', 'barrel|facing=up')
HEADS = ['minecraft:player_head', 'minecraft:skeleton_skull', 'minecraft:zombie_head', 'minecraft:player_head', 'minecraft:wither_skeleton_skull', 'minecraft:piglin_head']


def walls(kit, z, seq, sides=('north', 'south', 'west', 'east'), pitch=2, start=1):
    n = 0
    for d in sides:
        n += R.bays(z, d, seq, pitch=pitch, start=start)
    return n


def sign_at_door(kit, z, sid, wood='dark_oak'):
    """The sign of a room, on the inside face of the wall next to its first doorway (or the first free wall cell at head height)."""
    if sid not in L.SIGNS:
        return False
    keys = L.sign_keys(sid)
    for d in ('north', 'south', 'west', 'east'):
        for x, zz in z.edge(d, 0):
            if (x, zz) in z.hard:
                continue
            if kit.sign(x, z.y + 3, zz, OPP[d], keys, wood):
                return True
    return False


# ============================================================ F1: the Long Gallery
def gallery(kit, zs):
    """Casts of faces: item frames with heads at two heights on every stretch of outer wall between the windows, banners and candelabra between them, benches
    before the rail, runners along the strips. The empty frame hangs at the west end of the north strip with its sign under it."""
    n = 0
    t = kit.t
    fy = 39
    for z in zs:
        P = z.P
        for d in ('north', 'south', 'west', 'east'):
            cells = z.edge(d, 0)
            f = OPP[d]
            for i, (x, zz) in enumerate(cells):
                wx, wz = z.ahead(x, zz, d)
                if not R.is_wall(t.at(wx, fy + 2, wz)) or not isair(t.at(x, fy + 2, zz)) or (x, zz) in z.hard:
                    continue
                if i % 2 == 0:
                    if kit.frame(x, fy + 2, zz, f, HEADS[(x * 3 + zz * 5) % len(HEADS)]):
                        n += 1
                    if i % 4 == 0 and kit.frame(x, fy + 4, zz, f, HEADS[(x * 7 + zz * 2) % len(HEADS)]):
                        n += 1
    return n


def furnish_gallery(kit, z, name):
    P = z.P
    long_ax = z.long_axis()
    seq = [P['candelabra'], 'vesper_settle' if have('vesper_settle') else P['chair'], P['statue'], 'vesper_standing_mirror', P['candelabra'], 'pale_wall_mirror', P['brazier']]
    walls(kit, z, seq, sides=('north', 'south') if long_ax == 'x' else ('west', 'east'), pitch=2)
    kit.islands(z, ['bench', 'statue', 'candelabra', 'desk'], pitch=3, inset=2, seed=1)
    cx, cz = z.center()
    if long_ax == 'x':
        z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in (cz - 1, cz, cz + 1)], 'red_carpet')
    else:
        z.carpet([(x, zz) for zz in range(z.z1 + 1, z.z2) for x in (cx - 1, cx, cx + 1)], 'red_carpet')
    kit.lights(z, pitch=5)
    z.asked += 8


# ============================================================ F2 west: stair hall, chancery, great hall
def stair_hall(kit, z, sid='stair'):
    P = z.P
    walls(kit, z, [P['statue'], BANNER, P['brazier'], BANNER], sides=('east', 'west'), pitch=3)
    kit.islands(z, ['statue', 'brazier', 'bench'], pitch=3, inset=1, seed=2)
    z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in range(z.z2 - 3, z.z2 + 1)], 'red_carpet')
    kit.lights(z, pitch=4)
    sign_at_door(kit, z, sid)
    z.asked += 6


def chancery(kit, z):
    P = z.P
    kit.shelf_wall(z, ['north'], 2, gap=6)
    R.RECIPES['scriptorium'](z)
    walls(kit, z, [P['bookcase'], 'library_scroll_rack', P['desk'], BARREL], sides=('south', 'west', 'east'), pitch=1)
    kit.islands(z, ['desk', 'stacks', 'crates'], pitch=4, inset=3, seed=3)
    kit.chest(z, 'chancery', near=(z.x2, z.z1))
    kit.lectern_in(z, z.x1 + 2, z.z1 + 1, 'south', "The Steward's Ledger", 'Osric Vane', L.book_keys('ledger'))
    sign_at_door(kit, z, 'chancery')
    z.asked += 6


def great_hall(kit, z):
    P = z.P
    R.RECIPES['feast_hall'](z, rows=2)
    # the high end: a throne and its court under the east wall
    cz = (z.z1 + z.z2) // 2
    z.piece(z.x2, cz, P['throne'], 'west', access=(z.x2 - 1, cz))
    for dz in (-3, 3):
        z.piece(z.x2, cz + dz, P['statue'], 'west', access=(z.x2 - 1, cz + dz))
    for dz in (-6, -1, 1, 6):
        z.piece(z.x2, cz + dz, P['brazier'], 'west')
    z.carpet([(x, zz) for x in range(z.x2 - 5, z.x2) for zz in range(cz - 2, cz + 3)], 'red_carpet')
    walls(kit, z, [P['statue'], BANNER, 'vesper_hutch', BANNER, P['candelabra'], 'vesper_grandfather_clock'], sides=('north', 'south'), pitch=2, start=2)
    kit.islands(z, ['bench', 'candelabra', 'barrels', 'statue', 'brazier'], pitch=4, inset=3, seed=4)
    kit.chest(z, 'cellar', near=(z.x1, z.z2), barrel=True)
    sign_at_door(kit, z, 'great_hall')
    z.asked += 10


# ============================================================ F2 east: war room, library, map room, hidden study
def war_room(kit, z):
    P = z.P
    R.RECIPES['war_room'](z)
    walls(kit, z, [P['weapon_rack'], P['armour'], BANNER, BARREL, P['desk'], 'library_scroll_rack'], pitch=2)
    kit.islands(z, ['table', 'crates', 'candelabra', 'statue'], pitch=4, inset=3, seed=5)
    kit.lectern_in(z, z.x2 - 1, z.z2 - 1, 'north', "The Marshal's Orders", 'Marshal Caius Vell', L.book_keys('orders'))
    kit.chest(z, 'armoury', near=(z.x2, z.z1))
    sign_at_door(kit, z, 'war_room')
    z.asked += 8


def library(kit, z):
    P = z.P
    kit.shelf_wall(z, ['north', 'south'], 2, gap=6)
    R.RECIPES['scriptorium'](z)
    walls(kit, z, [P['bookcase'], P['bookcase'], 'library_scroll_rack', P['bookcase'], 'library_globe', 'vesper_library_ladder'], sides=('west', 'east'), pitch=1)
    kit.islands(z, ['stacks', 'stacks', 'desk', 'sofa'], pitch=3, inset=3, seed=6)
    kit.chest(z, 'library', near=(z.x1, z.z1))
    sign_at_door(kit, z, 'library')
    z.asked += 10


def map_room(kit, z):
    P = z.P
    z.hard |= {(74, 62), (73, 62)}         # the foot of the hidden door into the study
    kit.shelf_wall(z, ['south'], 2, gap=5)
    walls(kit, z, ['library_scroll_rack', P['bookcase'], 'library_globe', P['desk']], sides=('north', 'west', 'east'), pitch=1)
    kit.islands(z, ['desk', 'stacks'], pitch=3, inset=2, seed=7)
    if have('library_map_table'):
        cx, cz = z.center()
        z.piece(cx, cz, 'library_map_table', 'north', access=(cx, cz + 1))
    kit.lights(z, pitch=4)
    sign_at_door(kit, z, 'cartography')
    z.asked += 4


def study(kit, z):
    P = z.P
    # the study has no door: a pick opens two blocks of cracked brick in the wall it shares with the map room (the steward's ledger says where)
    for dy in (1, 2):
        kit.t.put(75, z.y + dy, 62, 'cracked_polished_blackstone_bricks')
    z.hard |= {(76, 62), (77, 62)}
    cx, cz = z.center()
    z.entries.append((77, 62, 'west'))
    kit.shelf_wall(z, ['north', 'west'], 2, gap=5)
    walls(kit, z, [P['bookcase'], P['candelabra'], P['bookcase'], 'library_alchemist_shelf', P['armchair']], sides=('south', 'east'), pitch=2)
    kit.islands(z, ['desk'], pitch=4, inset=3, seed=8)
    kit.chest(z, 'reliquary', near=(z.x2, z.z2))
    kit.lectern_in(z, z.x1 + 1, z.z2 - 1, 'east', "The Sitting Book", 'Countess Maren', L.book_keys('sittings'))
    z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in range(z.z1 + 1, z.z2)], 'purple_carpet')
    kit.lights(z, pitch=4)
    z.asked += 6


# ============================================================ F3 west: the Countess's wing
def landing(kit, z):
    P = z.P
    walls(kit, z, [P['statue'], P['candelabra'], BANNER, 'vesper_standing_mirror'], sides=('east', 'west'), pitch=2)
    kit.islands(z, ['brazier', 'bench', 'statue'], pitch=3, inset=1, seed=9)
    z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in range(z.z2 - 3, z.z2 + 1)], 'purple_carpet')
    kit.lights(z, pitch=4)
    sign_at_door(kit, z, 'landing')
    z.asked += 4


def atelier(kit, z):
    P = z.P
    walls(kit, z, ['pale_ossuary_shelf', 'pale_reliquary_niche', P['bookcase'], BARREL, 'pale_wall_mirror', 'vesper_standing_mirror'], pitch=1)
    R.RECIPES['laboratory'](z)
    kit.islands(z, ['table', 'desk', 'cauldron', 'crates', 'statue'], pitch=4, inset=3, seed=10)
    kit.chest(z, 'atelier', near=(z.x1, z.z2))
    kit.lectern_in(z, z.x2 - 1, z.z1 + 1, 'south', 'Atelier Notes', 'Ines Marrow', L.book_keys('nurse'))
    sign_at_door(kit, z, 'atelier')
    z.asked += 10


def dressing_room(kit, z):
    P = z.P
    walls(kit, z, [P['wardrobe'], 'vesper_standing_mirror', P['wardrobe'], 'vesper_hutch'], pitch=1)
    kit.islands(z, ['sofa', 'candelabra', 'bench'], pitch=3, inset=2, seed=11)
    kit.chest(z, 'wardrobe', near=(z.x1, z.z1))
    z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in range(z.z1 + 1, z.z2)], 'red_carpet')
    kit.lights(z, pitch=4)
    sign_at_door(kit, z, 'dressing')
    z.asked += 6


def oratory(kit, z):
    """A private oratory: an altar under the west wall with candles, kneelers facing it, a candle rack, a confessional lattice and a weeping statue."""
    P = z.P
    R.altar_group(z, 'west')
    walls(kit, z, ['penitent_candle_rack', P['candelabra'], 'penitent_chained_lectern', P['statue'], BANNER], sides=('north', 'south'), pitch=1)
    cx, cz = z.center()
    for dz in (-1, 1):
        z.piece(cx + 1, cz + dz, 'penitent_kneeler', 'west', access=(cx + 2, cz + dz))
    z.piece(z.x2, cz, 'vesper_weeping_statue', 'west', access=(z.x2 - 1, cz))
    z.carpet([(x, zz) for x in range(z.x1 + 1, z.x2) for zz in range(z.z1 + 1, z.z2)], 'purple_carpet')
    kit.lights(z, pitch=4)
    sign_at_door(kit, z, 'oratory')
    z.asked += 3


def bedchamber(kit, z):
    P = z.P
    R.RECIPES['bedchamber'](z)
    walls(kit, z, [P['wardrobe'], P['candelabra'], 'vesper_harpsichord', 'vesper_hutch', 'vesper_grandfather_clock', BANNER], sides=('north', 'south', 'east'), pitch=2)
    kit.islands(z, ['sofa', 'candelabra', 'statue', 'bench'], pitch=4, inset=3, seed=13)
    kit.chest(z, 'wardrobe', near=(z.x2, z.z2))
    sign_at_door(kit, z, 'bedchamber')
    z.asked += 8


# ============================================================ F3 east: marshal, steward, strongroom, treasury
def marshal(kit, z):
    P = z.P
    R.RECIPES['barracks'](z, beds=2)
    walls(kit, z, [P['weapon_rack'], P['armour'], BANNER, BARREL, P['desk'], 'vesper_fireplace'], pitch=2)
    kit.islands(z, ['table', 'crates', 'anvil', 'bench'], pitch=4, inset=3, seed=14)
    kit.chest(z, 'marshal', near=(z.x1, z.z1))
    sign_at_door(kit, z, 'marshal')
    kit.t.post(z.x1 + 3, z.y + 1, z.z1 + 3, 'vesper')
    z.asked += 6


def counting_house(kit, z):
    P = z.P
    kit.shelf_wall(z, ['west'], 2, gap=5)
    walls(kit, z, [P['desk'], P['bookcase'], 'street_crate_stack', BARREL, P['bookcase']], sides=('east',), pitch=2)
    kit.islands(z, ['desk'], pitch=5, inset=2, seed=15)
    kit.chest(z, 'chancery', near=(z.x2, z.z1))
    sign_at_door(kit, z, 'counting_house')
    kit.lights(z, pitch=4)
    z.asked += 4


def strongroom(kit, z):
    P = z.P
    R.RECIPES['watch_room'](z)
    walls(kit, z, [P['weapon_rack'], P['armour'], BANNER], pitch=2)
    sign_at_door(kit, z, 'strongroom')
    z.asked += 3


def treasury(kit, z):
    P = z.P
    R.RECIPES['treasury'](z)
    kit.islands(z, ['plinth', 'candelabra', 'statue'], pitch=4, inset=3, seed=16)
    kit.chest(z, 'treasury', key='treasury', near=(z.x2, z.z1))
    kit.chest(z, 'treasury', key='treasury', near=(z.x1, z.z1))
    kit.chest(z, 'treasury', key='treasury', near=(z.x2, z.z2))
    sign_at_door(kit, z, 'treasury')
    z.asked += 6


# ============================================================ bailey: chapel
def chapel_nave(kit, z):
    P = z.P
    far = z.z2
    z.z2 = far - 5                     # pews fill the nave; the last five rows are the chancel
    R.RECIPES['nave'](z, altar_toward='south')
    z.z2 = far
    R.altar_group(z, 'south')
    walls(kit, z, [P['statue'], BANNER, 'penitent_candle_rack', BANNER], sides=('west', 'east'), pitch=3, start=2)
    kit.lectern_in(z, z.x2 - 1, z.z1 + 1, 'south', "The Chaplain's Sermons", 'Brother Anselm', L.book_keys('sermon'))
    kit.chest(z, 'reliquary', near=(z.x1, z.z2 - 1))
    sign_at_door(kit, z, 'chapel')
    z.asked += 10


def sacristy(kit, z):
    P = z.P
    R.RECIPES['sacristy'](z)
    walls(kit, z, [P['wardrobe'], 'penitent_candle_rack', P['bookcase'], 'penitent_confessional'], pitch=2)
    kit.chest(z, 'wardrobe', near=(z.x1, z.z1))
    z.asked += 6


def reliquary(kit, z):
    P = z.P
    R.RECIPES['shrine'](z, altar='south')
    walls(kit, z, ['pale_reliquary_niche', P['candelabra'], 'penitent_candle_rack'], pitch=2)
    kit.chest(z, 'reliquary', near=(z.x2, z.z1))
    z.asked += 6


# ============================================================ bailey: east range (barbican guard, armoury, kitchen, barracks, servants)
def guard_hall(kit, z):
    P = z.P
    walls(kit, z, [P['weapon_rack'], P['armour'], BANNER, BARREL, 'vesper_fireplace', P['weapon_rack']], pitch=2)
    kit.islands(z, ['table', 'bench', 'brazier', 'barrels', 'anvil', 'crates'], pitch=3, inset=2, seed=20)
    kit.t.post(z.x1 + 2, z.y + 1, z.z2 - 2, 'vesper')
    sign_at_door(kit, z, 'guard_hall')
    kit.lights(z, pitch=4)
    z.asked += 8


def armoury(kit, z):
    P = z.P
    R.RECIPES['armory'](z)
    walls(kit, z, [P['weapon_rack'], P['armour'], BANNER, P['weapon_rack']], pitch=1)
    kit.islands(z, ['anvil', 'crates', 'table'], pitch=4, inset=2, seed=21)
    kit.chest(z, 'armoury', near=(z.x2, z.z1))
    kit.chest(z, 'smithy', near=(z.x1, z.z2))
    kit.lectern_in(z, z.x1 + 1, z.z1 + 1, 'south', "The Smith's Tally", 'Brenna Ashfall', L.book_keys('smith'))
    sign_at_door(kit, z, 'armoury')
    z.asked += 8


def kitchen(kit, z):
    P = z.P
    R.RECIPES['kitchen'](z)
    walls(kit, z, ['vesper_hutch', BARREL, P['cauldron'] if 'cauldron' in P else 'cauldron', 'street_crate_stack'], pitch=2)
    kit.islands(z, ['table', 'barrels', 'crates', 'cauldron'], pitch=4, inset=2, seed=22)
    kit.chest(z, 'larder', near=(z.x2, z.z1), barrel=True)
    kit.chest(z, 'cook_key', near=(z.x1, z.z2), barrel=True)
    kit.lectern_in(z, z.x2 - 1, z.z2 - 1, 'north', "The Cook's Book", 'Mother Hesk', L.book_keys('cook'))
    sign_at_door(kit, z, 'kitchen')
    z.asked += 8


def larder(kit, z):
    P = z.P
    # a larder keeps and cures food: wine racks and a salting cauldron by the barrels and crates (it read as a treasury of boxes)
    walls(kit, z, [BARREL, 'wine_rack', 'street_sack_pile', BARREL, 'vesper_hutch', 'wine_rack'], pitch=2)
    kit.islands(z, ['cauldron', 'barrels', 'crates', 'barrels'], pitch=3, inset=1, seed=23)
    kit.chest(z, 'larder', near=(z.x1, z.z1), barrel=True)
    kit.chest(z, 'cellar', near=(z.x2, z.z2), barrel=True)
    sign_at_door(kit, z, 'larder')
    z.asked += 6


def barracks(kit, z):
    P = z.P
    R.RECIPES['barracks'](z, beds=6)
    walls(kit, z, [P['weapon_rack'], P['armour'], BARREL], pitch=2)
    kit.chest(z, 'servants', near=(z.x2, z.z1))
    sign_at_door(kit, z, 'barracks')
    z.asked += 6


def stair_room(kit, z):
    P = z.P
    walls(kit, z, [P['statue'], BANNER, P['brazier']], sides=('east',), pitch=3, start=1)
    kit.islands(z, ['brazier', 'bench'], pitch=3, inset=1, seed=24)
    kit.lights(z, pitch=4)
    z.asked += 3


def dormitory(kit, z):
    P = z.P
    R.RECIPES['barracks'](z, beds=8)
    walls(kit, z, [P['wardrobe'], 'vesper_hutch', BARREL], pitch=2)
    kit.chest(z, 'servants', near=(z.x2, z.z2))
    sign_at_door(kit, z, 'dormitory')
    z.asked += 6


def sewing_room(kit, z):
    P = z.P
    kit.shelf_wall(z, ['west'], 2, gap=4)
    walls(kit, z, [P['wardrobe'], 'vesper_standing_mirror', P['bookcase'], 'street_sack_pile'], pitch=1)
    kit.islands(z, ['table', 'desk', 'sofa', 'crates'], pitch=3, inset=2, seed=25)
    kit.chest(z, 'wardrobe', near=(z.x1, z.z2))
    kit.lights(z, pitch=4)
    sign_at_door(kit, z, 'sewing')
    z.asked += 6


def infirmary(kit, z):
    P = z.P
    R.RECIPES['ward'](z)
    walls(kit, z, ['library_alchemist_shelf', P['bookcase'], P['wardrobe']], pitch=2)
    kit.chest(z, 'apothecary', near=(z.x2, z.z1))
    kit.lectern_in(z, z.x1 + 1, z.z1 + 1, 'south', 'Atelier Notes', 'Ines Marrow', L.book_keys('nurse'))
    sign_at_door(kit, z, 'infirmary')
    z.asked += 6


# ============================================================ the bailey courtyard
def courtyard(kit, z):
    """The yard between chapel and range: stalls, wagons' crates, a well, benches, a gibbet cage, braziers, a notice board, training posts."""
    P = z.P
    kit.islands(z, ['crates', 'barrels', 'bench', 'brazier', 'cage', 'statue', 'candelabra', 'anvil'], pitch=3, inset=1, seed=40)
    z.asked += 2



def carve(kit, x1, z1, x2, z2, fy, h=6, floor='polished_blackstone_bricks'):
    """A room cut into the rock: air inside, a stone floor, the rock itself for walls and ceiling."""
    t = kit.t
    for x in range(x1, x2 + 1):
        for zz in range(z1, z2 + 1):
            t.put(x, fy, zz, floor)
            for y in range(fy + 1, fy + 1 + h):
                t.put(x, y, zz, 'air')
            t.put(x, fy + 1 + h, zz, 'stone')
    for x in range(x1 - 1, x2 + 2):
        for zz in range(z1 - 1, z2 + 2):
            if not (x1 <= x <= x2 and z1 <= zz <= z2):
                for y in range(fy + 1, fy + 1 + h):
                    if isair(t.at(x, y, zz)) and t.at(x, y, zz) is None:
                        t.put(x, y, zz, 'stone_bricks')


def cell_hall(kit, z):
    P = z.P
    R.RECIPES['prison_block'](z)
    # the cells, the guard desk and the instruments are the recipe's; the rest of the hall is a waiting row: transit cages and the jailer's benches along the walls
    # (it had seven anvils, thirteen cauldrons and a lattice of crates in a room with seven cells)
    kit.islands(z, ['cage', 'bench'], pitch=5, inset=2, seed=31)
    # phase 9: the middle of the hall (between the two rows of cells) is the jailer's working floor: where the prisoners wait in transit cages, the jailer's post
    # with its lamp, the interrogation table and the irons, in two aligned rows that face each other
    kit.stations(z, ['cage_block', 'jailer', 'interrogation', 'irons', 'cage_block', 'jailer'], pitch=(6, 4), inset=3, seed=31, band=(z.z1 + 7, z.z2 - 7))
    kit.chest(z, 'cell', near=(z.x1, z.z2))
    kit.lectern_in(z, z.x2 - 1, z.z1 + 1, 'south', "The Jailer's Log", 'Tobias Grim', L.book_keys('jailer'))
    z.asked += 8


def crypt(kit, z):
    P = z.P
    z.hard |= {(65, z.z2), (65, z.z2 - 1), (65, z.z2 - 2)}
    R.RECIPES['crypt_hall'](z)
    for x in (51, 54, 57, 59, 71, 74, 77, 80):
        z.piece(x, z.z2, 'vesper_standing_coffin', 'north', access=(x, z.z2 - 1))
    for x in (63, 67):
        z.piece(x, z.z2, P['candelabra'], 'north')
    kit.islands(z, ['coffin', 'grave', 'statue', 'candelabra', 'ossuary', 'brazier'], pitch=3, inset=2, seed=30)
    kit.chest(z, 'crypt', near=(z.x1, z.z1))
    kit.chest(z, 'crypt_key', near=(z.x2, z.z2))
    z.asked += 8


def vault(kit, z):
    R.RECIPES['treasury'](z)
    kit.islands(z, ['plinth', 'statue', 'candelabra', 'crates', 'brazier'], pitch=3, inset=2, seed=32)
    kit.chest(z, 'treasury', key='vault', near=(z.x1, z.z1))
    kit.chest(z, 'treasury', key='vault', near=(z.x2, z.z2))
    z.asked += 4


def secret_cache(kit, z):
    """The cache behind the crypt: lit by one candelabrum, a reliquary, a plaster cast on a stand (the one Maren could not finish)."""
    P = z.P
    walls(kit, z, ['pale_reliquary_niche', P['candelabra']], pitch=2)
    cx, cz = z.center()
    z.piece(cx, cz, P['statue'], 'south', access=(cx, cz + 1))
    kit.chest(z, 'gallery', key='vault', near=(z.x1, z.z1))
    kit.chest(z, 'reliquary', near=(z.x2, z.z1))
    kit.lectern_in(z, z.x2 - 1, z.z2 - 1, 'north', 'Observations', 'Lysander Crowe', L.book_keys('astronomer'))
    z.asked += 6


THEME = dict(crypt='crypt', cell_hall='crypt', cache='crypt', vault='holy', kitchen='service', larder='service', barracks='war', armoury='war', guard_hall='war',
             war_room='war', marshal='war', strongroom='war', dormitory='service', courtyard='service', nave='holy', sacristy='holy', reliquary='holy', oratory='holy')
NOTE_CAP, NOTE_AREA = 18, 13           # notes per room: area // 13, at most 18 (tools/dungeon_rich.wall_notes)
DENSITY = dict(courtyard=.05, nave=.03, crypt=.05, cell_hall=.06, gallery=.04, great_hall=.05)


def layer(kit, z, kind):
    import dungeon_rich as DR
    theme = THEME.get(kind, 'living')
    if kind not in ('courtyard', 'gallery'):
        DR.wall_notes(kit, z, L, theme, max(2, min(NOTE_CAP, len(z.cells()) // NOTE_AREA)), 'dark_oak' if theme != 'holy' else 'spruce', seed=z.x1 + z.z1)
        DR.floor_notes(kit, z, L, theme, (len(z.cells()) // 30 if len(z.cells()) >= 60 else 0), 'dark_oak' if theme != 'holy' else 'spruce', seed=z.x1 + z.z1)
    return kit.layers(z, THEME.get(kind, 'living'), density=DENSITY.get(kind, .08), frames=1 if kind in ('courtyard',) else 2, function=kind)


# ============================================================ the program
KEEP = {
    48: dict(rooms=[
        ('stair_hall', (45, 33, 48, 44), lambda k, z: stair_hall(k, z, 'stair')), ('chancery', (50, 33, 63, 44), chancery), ('great_hall', (45, 46, 63, 65), great_hall),
        ('stair_hall', (79, 33, 83, 44), lambda k, z: stair_hall(k, z, 'stair_down')), ('war_room', (65, 33, 77, 44), war_room), ('library', (65, 46, 83, 58), library),
        ('map_room', (65, 60, 74, 65), map_room), ('study', (76, 60, 83, 65), study)],
        doors=[(49, 41, 'z', 1, 'oak'), (47, 45, 'x', 2, 'oak'), (56, 45, 'x', 2, 'oak'), (64, 38, 'z', 1, 'oak'), (64, 48, 'z', 3, 'arch'),
               (78, 40, 'z', 1, 'oak'), (81, 45, 'x', 2, 'oak'), (70, 45, 'x', 2, 'oak'), (69, 59, 'x', 2, 'oak')]),
    57: dict(rooms=[
        ('landing', (45, 33, 48, 44), landing), ('atelier', (50, 33, 63, 44), atelier), ('dressing_room', (45, 46, 49, 56), dressing_room),
        ('oratory', (45, 58, 49, 62), oratory), ('bedchamber', (51, 46, 63, 65), bedchamber),
        ('marshal', (65, 33, 77, 44), marshal), ('counting_house', (79, 33, 83, 44), counting_house), ('strongroom', (65, 46, 83, 49), strongroom),
        ('treasury', (65, 51, 83, 65), treasury)],
        doors=[(49, 40, 'z', 1, 'oak'), (47, 45, 'x', 2, 'oak'), (50, 52, 'z', 1, 'oak'), (47, 57, 'x', 1, 'oak'), (56, 45, 'x', 2, 'oak'),
               (64, 48, 'z', 3, 'arch'), (70, 45, 'x', 2, 'oak'), (81, 45, 'x', 2, 'oak'), (74, 50, 'x', 2, 'iron')]),
}
CHAPEL = dict(region=(29, 75, 49, 99), fy=30, fh=12, rooms=[
    ('nave', (29, 75, 49, 91), chapel_nave), ('sacristy', (29, 93, 38, 99), sacristy), ('reliquary', (40, 93, 49, 99), reliquary)],
    doors=[(33, 92, 'x', 2, 'oak'), (44, 92, 'x', 2, 'oak'), (39, 96, 'z', 1, 'oak')])
EAST0 = dict(region=(81, 75, 99, 99), fy=30, fh=7, rooms=[
    ('stair_room', (81, 75, 84, 83), stair_room), ('guard_hall', (86, 75, 99, 83), guard_hall), ('armoury', (81, 85, 90, 92), armoury),
    ('kitchen', (92, 85, 99, 92), kitchen), ('barracks', (81, 94, 90, 99), barracks), ('larder', (92, 94, 99, 99), larder)],
    doors=[(85, 79, 'z', 1, 'oak'), (83, 84, 'x', 2, 'oak'), (87, 84, 'x', 2, 'oak'), (96, 84, 'x', 2, 'oak'), (91, 88, 'z', 1, 'oak'),
           (85, 93, 'x', 2, 'oak'), (95, 93, 'x', 2, 'oak'), (91, 96, 'z', 1, 'oak')])
EAST1 = dict(region=(81, 75, 99, 99), fy=37, fh=7, rooms=[
    ('stair_room', (81, 75, 84, 84), stair_room), ('dormitory', (86, 75, 99, 84), dormitory), ('sewing_room', (81, 86, 90, 99), sewing_room),
    ('infirmary', (92, 86, 99, 99), infirmary)],
    doors=[(85, 79, 'z', 1, 'oak'), (87, 85, 'x', 2, 'oak'), (83, 85, 'x', 2, 'oak'), (91, 92, 'z', 1, 'oak')])
DY = 12
CELLS = dict(region=(31, 31, 61, 55), fy=DY, fh=9, rooms=[('cell_hall', (31, 31, 61, 55), cell_hall)], doors=[])
CRYPT = dict(region=(41, 67, 89, 89), fy=DY, fh=9, rooms=[('crypt', (41, 67, 89, 89), crypt)], doors=[])
VAULT = dict(region=(97, 67, 111, 89), fy=DY, fh=9, rooms=[('vault', (97, 67, 111, 89), vault)], doors=[])


def build_block(kit, spec):
    old = kit.fh
    kit.fh = spec['fh']
    fy = spec['fy']
    kit.partition(fy, spec['region'], [r for _, r, _ in spec['rooms']], height=spec['fh'])
    for dx, dz, axis, w, kind in spec['doors']:
        kit.opening(dx, dz, fy, axis, w, h=3, kind=kind)
    zones = []
    for kind, rect, fn in spec['rooms']:
        if len(spec['rooms']) > 1:
            kit.floor(rect, fy, 'polished_blackstone_bricks', 'polished_blackstone', 4)
            kit.beams(rect, fy)
        z = kit.zone(rect, fy, kind)
        fn(kit, z)
        layer(kit, z, kind)
        zones.append(z)
    kit.fh = old
    return zones


FLOORS = {'library': 'dark_oak', 'study': 'dark_oak', 'bedchamber': 'dark_oak', 'great_hall': 'dark_oak', 'dressing_room': 'dark_oak', 'chancery': 'spruce',
          'counting_house': 'spruce', 'marshal': 'spruce', 'atelier': 'stone'}


def build_floor(kit, fy, spec):
    rects = [r for _, r, _ in spec['rooms']]
    kit.partition(fy, (IX1, IZ1, IX2, IZ2), rects)
    for dx, dz, axis, w, kind in spec['doors']:
        kit.opening(dx, dz, fy, axis, w, kind=kind)
    zones = []
    for kind, rect, fn in spec['rooms']:
        fl = FLOORS.get(kind)
        if fl in ('dark_oak', 'spruce'):
            kit.floor(rect, fy, fl + '_planks', 'spruce_planks' if fl == 'dark_oak' else 'dark_oak_planks', 4)
        elif fl == 'stone':
            kit.floor(rect, fy, 'stone_bricks', 'polished_andesite', 4)
        else:
            kit.floor(rect, fy, 'polished_blackstone_bricks', 'polished_blackstone', 4)
        kit.beams(rect, fy)
        z = kit.zone(rect, fy, kind)
        fn(kit, z)
        layer(kit, z, kind)
        zones.append(z)
    return zones


def keep_gallery(kit, P):
    fy = 39
    rects = [(45, 33, 83, 38), (45, 60, 83, 65), (45, 39, 53, 59), (75, 39, 83, 59)]
    zones = []
    # the keep's middle wall (x 64) splits the gallery in two: an arched way through each strip (walk_check.py found the east half cut off)
    kit.opening(64, 34, fy, 'z', 3, h=4, kind='arch')
    kit.opening(64, 61, fy, 'z', 3, h=4, kind='arch')
    for r, name in zip(rects, ('north', 'south', 'west', 'east')):
        kit.beams(r, fy)
        z = kit.zone(r, fy, 'gallery')
        zones.append(z)
    n = gallery(kit, zones)
    for z, name in zip(zones, ('north', 'south', 'west', 'east')):
        furnish_gallery(kit, z, name)
        layer(kit, z, 'gallery')
    # the empty frame, at the west end of the north strip
    kit.frame(47, fy + 3, 33, 'south', None)
    kit.sign(47, fy + 2, 33, 'south', L.sign_keys('empty_frame'), 'dark_oak')
    return zones, n


def secret(kit):
    """The hidden cache: cut into the rock south of the crypt, sealed with one block of cracked stone bricks that a pick opens; the jailer's log says where."""
    carve(kit, 60, 93, 70, 98, DY, 6)
    for dz in (1, 2):
        for dy in (1, 2):
            kit.t.put(65, DY + dy, 90 + dz, 'air')
    for dy in (1, 2):
        kit.t.put(65, DY + dy, 90, 'cracked_stone_bricks')
    kit.floor((60, 93, 70, 98), DY, 'polished_blackstone_bricks', 'gilded_blackstone', 4)
    z = kit.zone((60, 93, 70, 98), DY, 'cache', h=6)
    secret_cache(kit, z)
    layer(kit, z, 'cache')
    return [z]


def keep_circulation(kit):
    """The keep's way up and in, which the shell never finished (found by tools/walk_check.py, 19/12/2026): the first three steps of each of the three
    storey flights (x 45-46 at y 30 and y 48, x 82-83 at y 39) were swallowed by a corner tower of the keep, and the foot of the flight stood inside the
    tower, shut behind its two-block ring. The steps are laid again through the ring, a two-block doorway joins the stair hall to the foot of the
    flight, and the throne hall's south wall gets the gate it was always supposed to have (boss arena, 5 wide)."""
    t = kit.t
    S = K.S
    sb = 'polished_blackstone'
    for fy, sx, ring in ((30, 45, (47, 48)), (39, 82, (80, 81)), (48, 45, (47, 48))):
        for k in range(0, 4):
            for w in (0, 1):
                x, y, z = sx + w, fy + 1 + k, 34 + k
                t.put(x, y, z, S.stairs(sb, 'south'))
                if k:
                    t.put(x, fy + k, z, 'polished_blackstone')
                for hh in range(1, 4):
                    t.put(x, y + hh, z, 'air')
        for x in ring:
            for y in range(fy + 1, fy + 4):
                t.put(x, y, 34, 'air')
        for w in (0, 1):            # the foot of the flight has a landing behind it (the audit, and a player turning back, must not step into the tower's hollow)
            if t.at(sx + w, fy, 33) in (None, 'air'):
                t.put(sx + w, fy, 33, sb)
    # the stair hut over the way down to the crypt stood against the curtain wall with its only door (south) opening into the wall: a second door in its
    # east wall, onto the bailey
    for z in range(98, 101):
        for y in range(G + 1, G + 5):
            t.put(61, y, z, 'air')
    for z in (97, 101):
        for y in range(G + 1, G + 5):
            t.put(61, y, z, 'polished_blackstone_bricks')
    # the throne hall gate: south wall of the arena
    for x in range(62, 67):
        for y in range(G + 1, G + 6):
            t.put(x, y, 63, 'air')
    for x in (61, 67):
        for y in range(G + 1, G + 6):
            t.put(x, y, 63, 'polished_blackstone_bricks' if y < G + 5 else 'noctis:gloom_bricks')
    for x in range(62, 67):
        t.put(x, G + 6, 63, 'chiseled_polished_blackstone' if x in (62, 66) else 'polished_blackstone_bricks')


def dress(t, P):
    kit = K.Kit(t, P)
    keep_circulation(kit)
    zones = []
    gz, n_frames = keep_gallery(kit, P)
    zones += gz
    for fy, spec in KEEP.items():
        zones += build_floor(kit, fy, spec)
    for spec in (CHAPEL, EAST0, EAST1, CELLS, CRYPT, VAULT):
        zones += build_block(kit, spec)
    zones += secret(kit)
    import castle_towers as T
    tz, towers = T.dress_towers(kit, P)
    zones += tz
    zones += T.dress_cistern(kit, P)
    for rect in ((52, 69, 58, 92), (70, 69, 78, 92), (70, 93, 78, 104)):
        z = kit.zone(rect, G, 'courtyard', h=8)
        courtyard(kit, z)
        layer(kit, z, 'courtyard')
        zones.append(z)
    for z in zones:
        z.finish()
    kit.hang()
    kit.unshut()
    t.kit = kit
    kit.frames = n_frames
