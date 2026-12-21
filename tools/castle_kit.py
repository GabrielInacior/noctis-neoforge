"""Room kit for castle-class structures (docs/INTERIORS_STRUCTURES.md, "The castle kit").

The generators in tools/dungeons.py build the shell of a castle: curtain wall, towers, keep storeys with their floors and stairs. A shell with a few
recipes in it reads as empty (tools/emptiness.py measures it). This module turns a big storey into the rooms of a household:

  Kit.partition   walls between rooms, cut from a list of rectangles (a room is a rectangle; whatever lies between the rectangles becomes wall)
  Kit.opening     a doorway in a wall cell (air first, so rooms.Zone sees the entry), Kit.hang later puts the door in it (oak, iron, arch, gate)
  Kit.floor       a field-and-accent floor on a rectangle; Kit.beams ceiling beams; Kit.zone a rooms.Zone on a finished rectangle
  Kit.lore        signs and lectern books whose text is a translation key (tools/castle_lore.py holds English and Portuguese)
  Kit.frame       an item frame on a wall (the gallery of casts)
  Kit.chest       a loot chest from data/noctis/loot_table/chests/castle/<table>.json, optionally locked to a named key (the vanilla `lock` component)
  Kit.scatter     clutter: small props along the walls of a zone until a density target is reached

Everything is deterministic (positions hash, the zones are seeded by the plan), so the variants of a template tile agree where tiles meet.
Supports obey tools/support_lint.py: props stand on full blocks, hanging things hang from a full block above.
"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
import structures as S  # noqa: E402
from structures import st, stairs, candle  # noqa: E402
from nbtlib import Compound, String, List, Byte, Int, Double, Float  # noqa: E402

DIRS, OPP, isair, is_wall, B, have = R.DIRS, R.OPP, R.isair, R.is_wall, R.B, R.have
FACING_ID = {'down': 0, 'up': 1, 'north': 2, 'south': 3, 'west': 4, 'east': 5}


def h3(x, y, z):
    return ((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) & 0x7fffffff


def pick_at(mix, x, y, z):
    total = sum(w for _, w in mix)
    v = h3(x, y, z) % total
    for k, w in mix:
        if v < w:
            return k
        v -= w
    return mix[-1][0]


FURN_NAME = re.compile(r'(rack|stand|shelf|bookcase|hutch|crate|cabinet|desk|table|chair|bench|_bed|pew|stack|pile|wardrobe|cupboard|dresser|stove|bin|barrel|lantern)$')


# ---------------------------------------------------------------------------------------------------------------------------------------------------
# Function-keyed sets (docs/INTERIORS_STRUCTURES.md, "coherence"): what a room is FOR decides which small things, wall pieces and framed items it may hold.
# A flower pot belongs in a bedchamber or a conservatory, never in a laboratory, a cell or a crypt; a map in a frame belongs in a war room or a library, never in a kitchen.
FUNC_OF_KIND = dict(
    ward='ward', surgery='surgery', laboratory='lab', lab='lab', pharmacy='lab', barracks='barracks', refectory='dining', feast_hall='dining', dining='dining', kitchen='kitchen',
    larder='kitchen', cellar='kitchen', scriptorium='library', library='library', star_library='library', orrery_room='library', study='library', foreman_office='library',
    war_room='war_room', map_room='war_room', watch_room='guard', guard_hall='guard', armory='armory', armoury='armory', forge_hall='forge', quench_hall='forge', ore_store='store',
    crypt_hall='crypt', crypt='crypt', ossuary_hall='crypt', ossuary_room='crypt', prison_block='prison', cell_hall='prison', beast_pen='prison', torture_chamber='torture',
    ritual_chamber='ritual', treasury='treasury', vault='treasury', strongroom='treasury', antechamber='hall', throne_hall='hall', nave='chapel', side_chapel='chapel', chapel='chapel',
    shrine='chapel', sacristy='chapel', baptistery='chapel', reliquary='chapel', oratory='chapel', crossing='chapel', bedchamber='bedchamber', dressing_room='bedchamber',
    dormitory='sleeping', sleeping='sleeping', infirmary='ward', atelier='lab', courtyard='yard', yard='yard', gallery='gallery', chancery='library', counting_house='library',
    hoard_vault='hoard', marshal='war_room', great_hall='hall', stair_hall='hall', landing='hall', cache='treasury', sewing_room='bedchamber', kennel='prison')

# floor litter: (block, weight). `candle` expands to a random candle cluster.
FUNC_LAYERS = dict(
    bedchamber=[('candle', 4), ('minecraft:flower_pot', 2), ('noctis:brass_candlestick', 2), ('minecraft:decorated_pot', 1)],
    sleeping=[('candle', 3), ('noctis:street_sack_pile', 1)],
    ward=[('candle', 1), ('noctis:street_sack_pile', 2)],
    surgery=[('candle', 2), ('noctis:scattered_bones', 1), ('noctis:spilled_blood', 1)],
    lab=[('candle', 3), ('minecraft:decorated_pot', 2), ('noctis:scattered_bones', 1)],
    barracks=[('barrel|facing=up', 2), ('candle', 1), ('noctis:street_sack_pile', 1)],
    dining=[('candle', 4), ('minecraft:decorated_pot', 1)],
    kitchen=[('noctis:street_sack_pile', 3), ('barrel|facing=up', 2), ('minecraft:hay_block|axis=y', 1), ('minecraft:composter|level=3', 1), ('minecraft:decorated_pot', 2)],
    library=[('candle', 5), ('minecraft:cobweb', 1)],
    war_room=[('candle', 3), ('barrel|facing=up', 1)],
    guard=[('barrel|facing=up', 2), ('candle', 1), ('minecraft:grindstone|face=floor,facing=north', 1)],
    armory=[('barrel|facing=up', 2), ('candle', 1), ('minecraft:grindstone|face=floor,facing=north', 2)],
    forge=[('barrel|facing=up', 2), ('minecraft:cauldron', 1), ('minecraft:grindstone|face=floor,facing=north', 1)],
    store=[('noctis:street_sack_pile', 3), ('barrel|facing=up', 2), ('minecraft:hay_block|axis=y', 1)],
    crypt=[('noctis:scattered_bones', 4), ('noctis:skull_pile', 2), ('noctis:crypt_urn', 2), ('noctis:spilled_blood', 1), ('candle', 2), ('minecraft:cobweb', 3)],
    prison=[('noctis:scattered_bones', 3), ('noctis:spilled_blood', 1), ('minecraft:hay_block|axis=y', 2), ('minecraft:cobweb', 2)],
    torture=[('noctis:scattered_bones', 3), ('noctis:spilled_blood', 3), ('minecraft:cauldron', 1), ('minecraft:cobweb', 1)],
    ritual=[('candle', 4), ('noctis:skull_candles', 2), ('noctis:scattered_bones', 1), ('noctis:spilled_blood', 1)],
    treasury=[('candle', 3), ('noctis:crypt_urn', 1), ('minecraft:cobweb', 1)],
    chapel=[('candle', 5), ('noctis:brass_candlestick', 2), ('noctis:skull_candles', 1)],
    hall=[('candle', 3), ('noctis:brass_candlestick', 1)],
    gallery=[('candle', 3)],
    yard=[('noctis:street_sack_pile', 2), ('barrel|facing=up', 2), ('minecraft:hay_block|axis=y', 1)],
    hoard=[('noctis:scattered_bones', 3), ('noctis:skull_pile', 2), ('noctis:bone_pile', 1), ('candle', 1)],
    den=[('noctis:scattered_bones', 3), ('noctis:bone_pile', 2), ('minecraft:hay_block|axis=y', 2), ('candle', 1)],
    pool=[('candle', 5), ('noctis:skull_candles', 2), ('noctis:crypt_urn', 1)])
# the older theme names (rich profiles say layers='crypt' without naming a function): the same tables minus the things that never belonged to the theme
THEME_FUNC = dict(living='hall', service='store', crypt='crypt', holy='chapel', war='guard')
# cobwebs gather where a room is abandoned or dusty, not where people still work
WEBBY = {'hoard', 'crypt', 'prison', 'torture', 'library', 'treasury', 'ritual', 'store', 'lab', 'hall'}

# what may hang in an item frame in each kind of room (a frame with nothing that suits the room is not placed at all)
FUNC_FRAMES = dict(
    library=['minecraft:book', 'minecraft:paper', 'minecraft:feather', 'minecraft:map', 'minecraft:compass', 'minecraft:clock'],
    war_room=['minecraft:map', 'minecraft:compass', 'minecraft:spyglass', 'minecraft:paper', 'minecraft:clock'],
    guard=['minecraft:shield', 'minecraft:iron_sword', 'minecraft:bow', 'minecraft:map', 'minecraft:spyglass'],
    armory=['minecraft:shield', 'minecraft:iron_sword', 'minecraft:bow', 'minecraft:iron_axe', 'minecraft:crossbow'],
    barracks=['minecraft:shield', 'minecraft:iron_sword', 'minecraft:bow', 'minecraft:clock'],
    forge=['minecraft:iron_pickaxe', 'minecraft:iron_axe', 'minecraft:shears', 'minecraft:flint_and_steel', 'minecraft:iron_ingot'],
    kitchen=['minecraft:bread', 'minecraft:apple', 'minecraft:cooked_beef', 'minecraft:baked_potato', 'minecraft:cooked_chicken'],
    lab=['minecraft:glass_bottle', 'minecraft:spider_eye', 'minecraft:fermented_spider_eye', 'minecraft:book', 'minecraft:paper'],
    surgery=['minecraft:shears', 'minecraft:glass_bottle', 'minecraft:spider_eye', 'minecraft:paper'],
    ward=['minecraft:clock', 'minecraft:paper', 'minecraft:glass_bottle'],
    chapel=['minecraft:book', 'minecraft:candle', 'minecraft:glass_bottle', 'minecraft:gold_nugget'],
    crypt=['minecraft:bone', 'minecraft:skeleton_skull', 'minecraft:paper'],
    prison=['minecraft:tripwire_hook', 'minecraft:paper', 'minecraft:name_tag', 'minecraft:iron_nugget'],
    torture=['minecraft:tripwire_hook', 'minecraft:paper', 'minecraft:shears', 'minecraft:iron_nugget'],
    treasury=['minecraft:gold_ingot', 'minecraft:emerald', 'minecraft:clock', 'minecraft:compass', 'minecraft:name_tag'],
    bedchamber=['minecraft:clock', 'minecraft:book', 'minecraft:feather', 'minecraft:glass_bottle'],
    dining=['minecraft:bread', 'minecraft:apple', 'minecraft:clock'],
    hall=['minecraft:clock', 'minecraft:compass', 'minecraft:map'],
    hoard=['minecraft:iron_sword', 'minecraft:shield', 'minecraft:compass', 'minecraft:clock', 'minecraft:spyglass'])

# the names a function allows in a wall scatter (an item that does not match is dropped)
FUNC_ALLOW = dict(
    lab=re.compile(r'(brewing|cauldron|alchemist|bench|decorated_pot|scroll|shelf|font|hutch|candle)'),
    ward=re.compile(r'(hutch|font|scroll|barrel|candle|mirror|settle)'),
    surgery=re.compile(r'(brewing|cauldron|alchemist|bench|shelf|scroll|font|candle|mirror)'),
    bedchamber=re.compile(r'(flower_pot|decorated_pot|candlestick|candle|mirror|clock|wardrobe|hutch|trunk)'),
    kitchen=re.compile(r'(barrel|smoker|cauldron|crate|sack|decorated_pot|wine_rack|hutch)'),
    crypt=re.compile(r'(urn|bones|skull|candle|ossuary|coffin|sarcophag|reliquary|gravestone|banner)'),
    prison=re.compile(r'(cage|bone|barrel|chain|pike|iron_maiden|rack|cauldron|skull)'),
    torture=re.compile(r'(rack|maiden|cage|pike|cauldron|anvil|bone|barrel|skull|blood)'),
    forge=re.compile(r'(anvil|grindstone|barrel|cauldron|ingot|bellows|hearth|crate|tool_wall)'),
    armory=re.compile(r'(rack|armour|armor|weapon|grindstone|anvil|barrel|crate|banner|dummy)'),
    guard=re.compile(r'(rack|armour|armor|weapon|grindstone|barrel|crate|banner|dummy|notice|map)'),
    barracks=re.compile(r'(rack|armour|armor|weapon|barrel|crate|banner|trunk|hutch|bench|settle)'),
    library=re.compile(r'(book|scroll|globe|desk|lectern|candle|map|alchemist|shelf)'),
    chapel=re.compile(r'(candle|candlestick|statue|banner|reliquary|font|crucifix|votive|kneeler|urn|niche)'),
    store=re.compile(r'(barrel|crate|sack|trunk|hutch|wine|decorated_pot|shelf|rack)'),
    treasury=re.compile(r'(trunk|chest|plinth|hutch|armour|armor|weapon|urn|candle|banner)'),
    hoard=re.compile(r'(trunk|chest|plinth|hutch|armour|armor|weapon|skull|bone|treasure)'))


def item_name(it):
    """The block name an item of a scatter list stands for (a prop name, a ('v', state) pair or a ('banner', y))."""
    if isinstance(it, tuple):
        return 'banner' if it[0] == 'banner' else str(it[1])
    return str(it or '')


# kinds of `Kit.islands` and where they stand in a room
SEAT_KINDS = {'table', 'long_table', 'desk', 'sofa'}
WALL_KINDS = {'bench', 'crates', 'barrels', 'cage', 'coffin', 'grave', 'ossuary', 'anvil', 'cauldron', 'statue', 'brazier', 'candelabra', 'plinth', 'lamp'}
CENTRE_PROPS = re.compile(r'(mortuary_slab|training_dummy|well$|stake)')


class Kit:
    def __init__(s, t, plan, fh=9, style='vesper'):
        s.t, s.plan, s.fh, s.style = t, plan, fh, style
        s.wall_mix = [('noctis:gloom_bricks', 5), ('polished_blackstone_bricks', 3), ('cracked_polished_blackstone_bricks', 2)]
        s.rooms_made = []            # (kind, x1, z1, x2, z2, y) of every zone this kit made: tools/emptiness.py and the log read it
        s.pending_doors = []
        s.lore_n = 0

    # ------------------------------------------------------------------ shell
    def inroom(s, rects, x, z):
        return any(a <= x <= c and b <= z <= d for a, b, c, d in rects)

    def partition(s, fy, region, rects, skip=(), timber=True, mix=None, height=None):
        """Wall every cell of `region` (x1, z1, x2, z2) that is in none of `rects`, from the floor at fy to just under the ceiling. Cells where the floor
        is missing (a stairwell) and cells in `skip` stay open. A plinth course at the bottom and a dark oak beam course at the top."""
        x1, z1, x2, z2 = region
        t = s.t
        mix = mix or s.wall_mix
        top = fy + (height or s.fh) - 1
        cells = set()
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if s.inroom(rects, x, z) or (x, z) in skip or isair(t.at(x, fy, z)):
                    continue
                cells.add((x, z))
        for x, z in cells:
            for y in range(fy + 1, top + 1):
                if y == fy + 1:
                    k = 'polished_blackstone'
                elif y == top and timber:
                    ax = 'x' if ((x - 1, z) in cells or (x + 1, z) in cells) and not ((x, z - 1) in cells or (x, z + 1) in cells) else 'z'
                    k = 'stripped_dark_oak_log|axis=' + ax
                else:
                    k = pick_at(mix, x, y, z)
                t.put(x, y, z, k)
        return cells

    def floor(s, rect, fy, field, accent=None, step=4):
        x1, z1, x2, z2 = rect
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                cur = s.t.at(x, fy, z)
                if not cur or not S.full_cube(cur) or 'carpet' in (s.t.at(x, fy + 1, z) or ''):
                    continue
                u, v = x - x1, z - z1
                k = field
                if accent and ((u % step == 0 and v % step == 0) or (u % step == step // 2 and v % step == step // 2)):
                    k = accent
                s.t.put(x, fy, z, k)

    def beams(s, rect, fy, every=4, mat='dark_oak_log', axis=None):
        """Ceiling beams across the short side of the rectangle, one course under the ceiling. A beam never replaces anything but air."""
        x1, z1, x2, z2 = rect
        y = fy + s.fh - 1
        along_x = (x2 - x1) >= (z2 - z1)
        if axis:
            along_x = axis == 'x'
        rng = range(x1 + 1, x2, every) if along_x else range(z1 + 1, z2, every)
        for u in rng:
            cells = [(u, z) for z in range(z1, z2 + 1)] if along_x else [(x, u) for x in range(x1, x2 + 1)]
            for x, z in cells:
                if isair(s.t.at(x, y, z)) and is_wall(s.t.at(x, y + 1, z)):
                    s.t.put(x, y, z, mat + '|axis=' + ('z' if along_x else 'x'))

    # ------------------------------------------------------------------ doors
    def opening(s, x, z, fy, axis, width=1, h=3, kind='oak', **kw):
        """Cut air through the wall at (x, z); `axis` is the direction the wall runs along ('x': the doorway is passed along z). The door block itself is
        queued and put in by hang() after the rooms are furnished, so the zones find the entries."""
        cells = [(x + (i if axis == 'x' else 0), z + (i if axis == 'z' else 0)) for i in range(width)]
        for cx, cz in cells:
            for y in range(fy + 1, fy + 1 + h):
                s.t.put(cx, y, cz, 'air')
        s.pending_doors.append((cells, fy, axis, kind, kw))
        return cells

    def hang(s):
        """Put the queued doors in. oak: dark oak door pair; iron: iron door with a button each side (a locked one has no button: a lever elsewhere);
        gate: iron bars; arch and none: leave the opening as cut."""
        t = s.t
        for cells, fy, axis, kind, kw in s.pending_doors:
            face = 'north' if axis == 'x' else 'west'
            for i, (x, z) in enumerate(cells):
                hinge = 'left' if i % 2 == 0 else 'right'
                if kind in ('oak', 'iron'):
                    mat = 'dark_oak' if kind == 'oak' else 'iron'
                    t.put(x, fy + 1, z, S.door(mat, face, 'lower', hinge))
                    t.put(x, fy + 2, z, S.door(mat, face, 'upper', hinge))
                    if kind == 'iron' and not kw.get('locked'):
                        bx, bz = (x + 1, z) if axis == 'x' else (x, z + 1)
                        for dx, dz, f in ((0, -1, 'north'), (0, 1, 'south')) if axis == 'x' else ((-1, 0, 'west'), (1, 0, 'east')):
                            px, pz = bx + dx, bz + dz
                            if isair(t.at(px, fy + 2, pz)) and is_wall(t.at(bx, fy + 2, bz)):
                                t.put(px, fy + 2, pz, st('stone_button', face='wall', facing=f, powered=False))
                elif kind == 'gate':
                    for y in range(fy + 1, fy + 4):
                        t.put(x, y, z, 'iron_bars')
        s.pending_doors = []

    # ------------------------------------------------------------------ zones
    def zone(s, rect, fy, kind, h=None):
        z = s.plan.zone(*rect, fy, kind, h=h)
        s.rooms_made.append((kind, *rect, fy))
        # the front of every door block already standing in the rectangle (cell doors) is reserved, so no furniture can wall it up
        x1, z1, x2, z2 = rect
        for x in range(x1 - 1, x2 + 2):
            for zz in range(z1 - 1, z2 + 2):
                k = s.t.at(x, fy + 1, zz) or ''
                if '_door' in k and 'half=lower' in k:
                    for dx, dz in DIRS.values():
                        z.hard.add((x + dx, zz + dz))
                        z.hard.add((x + 2 * dx, zz + 2 * dz))
        return z

    # ------------------------------------------------------------------ lore, frames, chests
    def _msg(s, key):
        return Compound(translate=String(key))

    def sign(s, x, y, z, facing, keys, wood='dark_oak', glow=False):
        """A wall sign on the air cell (x, y, z) whose back is a full block; each key is a translation key (or '' for a blank line)."""
        dx, dz = DIRS[facing]
        if not isair(s.t.at(x, y, z)) or not S.full_cube(s.t.at(x - dx, y, z - dz) or 'air'):
            return False
        s.t.put(x, y, z, f'{wood}_wall_sign|facing={facing}')
        lines = [s._msg(k) if k else Compound(text=String('')) for k in (list(keys) + ['', '', '', ''])[:4]]
        blank = [Compound(text=String('')) for _ in range(4)]
        s.t.tiles[(x, y, z)] = Compound(id=String('minecraft:sign'), is_waxed=Byte(1),
                                        front_text=Compound(messages=List[Compound](lines), color=String('white'), has_glowing_text=Byte(1 if glow else 0)),
                                        back_text=Compound(messages=List[Compound](blank), color=String('black'), has_glowing_text=Byte(0)))
        s.lore_n += 1
        return True

    def post_sign(s, x, y, z, rot, keys, wood='dark_oak', glow=False):
        """A standing sign on the full block below the air cell (x, y, z); rot is the vanilla rotation 0..15 (0 faces south). Each key is a translation key."""
        if not isair(s.t.at(x, y, z)) or not S.full_cube(s.t.at(x, y - 1, z) or 'air'):
            return False
        s.t.put(x, y, z, f'{wood}_sign|rotation={rot}')
        lines = [s._msg(k) if k else Compound(text=String('')) for k in (list(keys) + ['', '', '', ''])[:4]]
        blank = [Compound(text=String('')) for _ in range(4)]
        s.t.tiles[(x, y, z)] = Compound(id=String('minecraft:sign'), is_waxed=Byte(1),
                                        front_text=Compound(messages=List[Compound](lines), color=String('white'), has_glowing_text=Byte(1 if glow else 0)),
                                        back_text=Compound(messages=List[Compound](blank), color=String('black'), has_glowing_text=Byte(0)))
        s.lore_n += 1
        return True

    def lectern(s, x, y, z, facing, title, author, page_keys):
        """A lectern (on a full block) with a written book open on it. title and author are plain strings; every page is a translation key."""
        if not isair(s.t.at(x, y, z)) or not S.full_cube(s.t.at(x, y - 1, z) or 'air'):
            return False
        s.t.put(x, y, z, st('lectern', facing=facing))
        pages = List[Compound]([Compound(raw=s._msg(k)) for k in page_keys])
        book = Compound(id=String('minecraft:written_book'), count=Int(1), components=Compound(**{
            'minecraft:written_book_content': Compound(title=Compound(raw=String(title)), author=String(author), pages=pages)}))
        s.t.tiles[(x, y, z)] = Compound(id=String('minecraft:lectern'), Book=book, Page=Int(0))
        s.lore_n += 1
        return True

    def lectern_in(s, zone, x, z, facing, title, author, page_keys):
        """A lectern on the floor of zone `zone` at cell (x, z), if the cell is free; marks the cell taken."""
        if not zone.free(x, z, 1):
            return False
        if s.lectern(x, zone.y + 1, z, facing, title, author, page_keys):
            zone.plan.occ.add((x, zone.y, z))
            zone.items += 1
            return True
        return False

    def frame(s, x, y, z, facing, item=None, fixed=True):
        """An item frame on the air cell (x, y, z) hanging on the full block behind it; item None leaves it empty (the empty frame of the gallery)."""
        dx, dz = DIRS[facing]
        if not isair(s.t.at(x, y, z)) or not S.full_cube(s.t.at(x - dx, y, z - dz) or 'air'):
            return False
        nbt = Compound(id=String('minecraft:item_frame'), Facing=Byte(FACING_ID[facing]), ItemRotation=Byte(0), Fixed=Byte(1 if fixed else 0),
                       Invulnerable=Byte(1 if fixed else 0), ItemDropChance=Float(1.0))
        if item:
            nbt['Item'] = Compound(id=String(item), count=Int(1))
        s.t.ent.append(Compound(pos=List[Double]([x + .5, float(y), z + .5]), blockPos=List[Int]([x, y, z]), nbt=nbt))
        return True

    def chest(s, z, table, key=None, near=None, barrel=False, trapped=None):
        """A loot chest in the best wall slot of zone z (nearest to `near`); `key` locks it to the named key item (vanilla `lock` component: the key
        is the item whose custom data is {noctis_key: key}); `trapped` puts a trap beside it: 'arrow' (pressure plate and dispenser) or 'spawner'."""
        slots = z.wall_slots(1, window_ok=False)
        if near:
            slots.sort(key=lambda a: abs(a[0] - near[0]) + abs(a[1] - near[1]))
        for x, zz, d in slots:
            f = OPP[d]
            ax, az = z.ahead(x, zz, f)
            if (ax, az) in z.hard:
                continue
            if z.put(x, zz, 'barrel|facing=up' if barrel else 'chest|facing=%s,type=single' % f, access=(ax, az), pid=('chest', x, zz)):
                s.t.chest(x, z.y + 1, zz, table if '/' in table else 'castle/' + table, f, barrel=barrel)
                if hasattr(s.t, 'stats'):
                    s.t.stats['chests'] += 1
                if key:
                    s.t.tiles[(x, z.y + 1, zz)]['lock'] = Compound(items=List[String]([String('minecraft:tripwire_hook')]), components=Compound(**{
                        'minecraft:custom_data': Compound(noctis_key=String(key))}))
                return (x, zz, f)
        return None

    # ------------------------------------------------------------------ walls of books
    CHISEL = 'chiseled_bookshelf|facing={f},slot_0_occupied=true,slot_1_occupied=true,slot_2_occupied=false,slot_3_occupied=true,slot_4_occupied=true,slot_5_occupied=true'

    def shelf_wall(s, z, sides, height=2, gap=5, skip=(), inset=0):
        """A wall of bookshelves along the sides of zone z, `height` high (vanilla bookshelves, a chiseled one at eye level every third cell), with a free cell
        every `gap` cells so a lamp, a sign or a door can stand there. Cells in z.hard (doors, stairs) and in `skip` stay open. Returns the shelf count."""
        n = 0
        for d in sides:
            f = OPP[d]
            for i, (x, zz) in enumerate(z.edge(d, inset)):
                if (x, zz) in z.hard or (x, zz) in skip or (gap and i % gap == gap - 1):
                    continue
                wx, wz = z.ahead(x, zz, d, 1 + inset * 0)
                if not z.free(x, zz, height):
                    continue
                if not all(R.is_wall(s.t.at(wx, z.y + k, wz)) for k in range(1, height + 1)):
                    continue
                ax, az = z.ahead(x, zz, f)
                low = s.CHISEL.replace('{f}', f) if i % 3 == 1 else 'bookshelf'
                if z.put(x, zz, low, upper='bookshelf' if height >= 2 else None, access=(ax, az)):
                    n += height
        return n

    def ladder(s, x, y0, y1, zz, facing):
        for y in range(y0, y1 + 1):
            s.t.put(x, y, zz, st('ladder', facing=facing))

    # ------------------------------------------------------------------ clutter
    def scatter(s, z, items, n, seed=0, function=None):
        """Up to n small props from `items` (a Noctis prop name, ('v', state) with {f} for the facing, or ('banner', y)) along the walls of zone z.
        With `function` (a key of FUNC_ALLOW) an item that does not belong in that room is dropped before anything is placed: a flower pot never reaches a laboratory."""
        if function is not None:
            allow = FUNC_ALLOW.get(function)
            items = [it for it in items if allow is None or allow.search(item_name(it))]
            if not items:
                return 0
        rng = random.Random(h3(z.x1, z.z1, z.y) + seed)
        slots = z.wall_slots(1, window_ok=False)
        rng.shuffle(slots)
        placed = 0
        for x, zz, d in slots:
            if placed >= n:
                break
            it = items[rng.randrange(len(items))]
            f = OPP[d]
            ax, az = z.ahead(x, zz, f)
            if (ax, az) in z.hard:
                continue
            ok = False
            if isinstance(it, tuple) and it[0] == 'v':
                ok = z.put(x, zz, it[1].replace('{f}', f), access=(ax, az))
            elif isinstance(it, tuple) and it[0] == 'banner':
                ok = R.banner_wall(z, x, zz, d, it[1] if len(it) > 1 else 4)
                if ok:
                    z.items += 1
            elif it:
                ok = z.piece(x, zz, it, f, access=(ax, az))
            placed += 1 if ok else 0
        return placed

    # ------------------------------------------------------------------ islands: furniture that stands free in a room
    def island(s, z, kind, x, zz, rng):
        """One free-standing group centred on (x, zz). Returns True when something was placed. Every piece has an access cell, so z.finish() can undo what a
        pathless pocket would trap."""
        P = z.P
        a = rng.choice(('x', 'z'))
        if kind == 'table':
            return R.table_set(z, x, zz, a, rng.choice((2, 3)), chairs=True)
        if kind == 'long_table':
            return R.table_set(z, x, zz, a, rng.choice((4, 5, 6)), chairs=True)
        if kind == 'desk':
            f = rng.choice(list(DIRS))
            ok = z.piece(x, zz, P['desk'], f, access=z.ahead(x, zz, f))
            if ok:
                cx, cz = z.ahead(x, zz, OPP[f])
                z.piece(cx, cz, P['armchair'], f, access=z.ahead(cx, cz, OPP[f]))
                if isair(z.t.at(x, z.y + 2, zz)):
                    z.t.put(x, z.y + 2, zz, candle('', 2, True))
            return ok
        if kind == 'sofa':
            ok = z.piece(x, zz, P['armchair'], 'east', access=(x - 1, zz))
            ok2 = z.piece(x + 2, zz, P['armchair'], 'west', access=(x + 3, zz))
            if ok or ok2:
                z.put(x + 1, zz, B('vesper_tea_table', 'north') if have('vesper_tea_table') else 'dark_oak_slab|type=top', pid=('tea', x, zz))
            return ok or ok2
        if kind == 'plinth':
            return R.pedestal(z, x, zz, B('treasure_pile', 'north') if have('treasure_pile') else candle('', 3, True), access=(x, zz + 1)) if z.free(x, zz, 2) else False
        if kind == 'statue':
            f = rng.choice(list(DIRS))
            return z.piece(x, zz, P['statue'], f, access=z.ahead(x, zz, f))
        if kind == 'brazier':
            return z.piece(x, zz, P['brazier'], 'north')
        if kind == 'candelabra':
            return z.piece(x, zz, P['candelabra'], 'north')
        if kind == 'lamp':
            return z.light_post(x, zz)
        if kind == 'stacks':       # a library stack: two vanilla bookshelves high, one on the other
            if z.free(x, zz, 2):
                z.put(x, zz, 'bookshelf', upper='bookshelf', access=(x, zz + 1))
                if z.free(x + 1, zz, 2) and rng.random() < .8:
                    z.put(x + 1, zz, 'bookshelf', upper='bookshelf', access=(x + 1, zz + 1))
                return True
            return False
        if kind == 'barrels':
            if not (z.free(x, zz, 1) and z.free(x + 1, zz, 1)):
                return False
            z.put(x, zz, 'barrel|facing=up')
            z.put(x + 1, zz, 'barrel|facing=up')
            if z.free(x, zz + 1, 1) and rng.random() < .5:
                z.put(x, zz + 1, 'barrel|facing=up')
            z.access.append((x - 1, zz, ('b', x, zz)))
            return True
        if kind == 'crates':
            n = 0
            for dx, dz in ((0, 0), (1, 0)):
                n += 1 if z.piece(x + dx, zz + dz, rng.choice(('street_crate_stack', 'street_sack_pile')), 'north', access=(x + dx, zz + 1)) else 0
            return n > 0
        if kind == 'bench':
            return z.piece(x, zz, 'vesper_settle' if have('vesper_settle') else P['chair'], rng.choice(list(DIRS)), access=(x, zz + 1))
        if kind == 'anvil':
            return z.put(x, zz, st('anvil', facing=rng.choice(list(DIRS))), access=(x, zz + 1))
        if kind == 'cauldron':
            return z.put(x, zz, 'cauldron', access=(x, zz + 1))
        if kind in ('coffin', 'grave', 'cage', 'ossuary'):
            name = dict(coffin='vesper_standing_coffin', grave='vesper_cross_gravestone', cage='street_prisoner_cage', ossuary='pale_ossuary_shelf')[kind]
            if not have(name):
                return False
            f = rng.choice(list(DIRS))
            return z.piece(x, zz, name, f, access=z.ahead(x, zz, f))
        if kind == 'bedroll':
            return R.bed_pair(z, x, zz, rng.choice(list(DIRS)))
        if kind.startswith('prop:'):          # any Noctis prop by name, facing at random
            name = kind[5:]
            if not have(name):
                return False
            f = rng.choice(list(DIRS))
            return z.piece(x, zz, name, f, access=z.ahead(x, zz, f))
        return False

    # ------------------------------------------------------------------ rows and bays (the replacement of the random island lattice)
    TRUNK = dict(vesper='vesper_trunk', dawn='dawn_trunk', frost='frost_trunk', bjorn='bjorn_trunk', pale='dawn_trunk', penitent='dawn_trunk', cinder='dawn_trunk',
                 thorn='vesper_trunk', ashen='frost_trunk')
    HUTCH = dict(vesper='vesper_hutch', dawn='dawn_hutch', frost='frost_hutch', pale='dawn_hutch', penitent='dawn_hutch', cinder='dawn_hutch', thorn='vesper_hutch', ashen='frost_hutch')

    def _wall_behind(s, z, x, zz, d):
        wx, wz = z.ahead(x, zz, d)
        return R.is_wall(s.t.at(wx, z.y + 1, wz)) and R.is_wall(s.t.at(wx, z.y + 2, wz))

    def bed_rows(s, z, mid=None, pitch=3, trunk=True, bedside=True, end_gap=2, limit=999, heads=None):
        """A sleeping hall laid out the way a ward or a dormitory is: the beds stand in rows along the long walls with their heads to the wall, every second gap
        between two beds holds a bedside hutch against the wall (the other gap is the lane to the bed), a trunk stands at the foot of each bed, and when the
        room is wide enough one more strip of beds runs down the middle head to head, with trunks at both outer feet and an aisle each side. Every bed has a
        lane cell as its access. Returns the number of beds."""
        t = s.t
        ax = z.long_axis()
        sides = heads or (('north', 'south') if ax == 'x' else ('west', 'east'))
        cross = (z.z2 - z.z1 + 1) if ax == 'x' else (z.x2 - z.x1 + 1)
        if mid is None:
            mid = cross >= 16
        trunk_name = s.TRUNK.get(z.style, 'dawn_trunk')
        hutch_name = s.HUTCH.get(z.style, 'dawn_hutch')
        n = 0
        col = {'vesper': 'red', 'thorn': 'purple', 'pale': 'white', 'frost': 'light_blue', 'dawn': 'orange', 'cinder': 'gray', 'penitent': 'brown', 'ashen': 'black'}.get(z.style, 'red')

        def bed(x, zz, head, lane, need_wall):
            f = OPP[head]
            fx, fz = z.ahead(x, zz, f)
            if need_wall and not s._wall_behind(z, x, zz, head):
                return False
            if not (z.free(x, zz) and z.free(fx, fz)):
                return False
            tx, tz = z.ahead(fx, fz, f)
            has_trunk = trunk and have(trunk_name) and z.free(tx, tz) and (tx, tz) not in z.hard
            # the lane beside the bed (the cell next to its foot, along the row) is where the bed is reached from
            lx, lz = fx + lane[0], fz + lane[1]
            if not (z.free(lx, lz) or (lx, lz) in z.hard):
                return False
            z.put(x, zz, st(col + '_bed', facing=f, part='head', occupied=False), pid=('bed', x, zz))
            z.put(fx, fz, st(col + '_bed', facing=f, part='foot', occupied=False), pid=('bed', x, zz), access=(lx, lz))
            if has_trunk:
                z.piece(tx, tz, trunk_name, f, access=z.ahead(tx, tz, f))
            return True

        for d in sides:
            e = z.edge(d, 0)
            lane = (1, 0) if ax == 'x' else (0, 1)
            i, k = end_gap, 0
            while i < len(e) - end_gap and n < limit:
                x, zz = e[i]
                if (x, zz) in z.hard:
                    i += 1
                    continue
                if bed(x, zz, d, lane, True):
                    n += 1
                    k += 1
                    if bedside and pitch >= 3 and k % 2 == 1 and i + 1 < len(e) - end_gap:
                        hx, hz = e[i + 1]
                        if have(hutch_name) and z.free(hx, hz) and (hx, hz) not in z.hard and s._wall_behind(z, hx, hz, d):
                            z.piece(hx, hz, hutch_name, OPP[d], access=z.ahead(hx, hz, OPP[d]))
                    i += pitch
                else:
                    i += 1
        if mid:
            cc = ((z.z1 + z.z2) // 2) if ax == 'x' else ((z.x1 + z.x2) // 2)
            lane = (1, 0) if ax == 'x' else (0, 1)
            lo, hi = (z.x1, z.x2) if ax == 'x' else (z.z1, z.z2)
            i, k = lo + end_gap, 0
            while i <= hi - end_gap and n < limit:
                # two beds head to head: the first has its head at cc (foot toward the first long wall), the second at cc + 1 (foot toward the other)
                if ax == 'x':
                    cells = [((i, cc), sides[1]), ((i, cc + 1), sides[0])]
                else:
                    cells = [((cc, i), sides[1]), ((cc + 1, i), sides[0])]
                got = 0
                for (x, zz), head in cells:
                    if bed(x, zz, head, lane, False):
                        got += 1
                n += got
                i += pitch if got else 1
        return n

    def seat_rows(s, z, kinds, pitch=4, inset=3, limit=8, rng=None):
        """Table groups (a table with the chairs round it facing it, a desk with its armchair, two armchairs over a tea table) on an aligned grid down the middle of
        the room, one group every `pitch + 3` cells along the long axis, the rows `5` apart across it."""
        rng = rng or random.Random(h3(z.x1, z.z1, z.y))
        ax = z.long_axis()
        lo, hi = (z.x1 + inset, z.x2 - inset) if ax == 'x' else (z.z1 + inset, z.z2 - inset)
        c1, c2 = (z.z1 + inset, z.z2 - inset) if ax == 'x' else (z.x1 + inset, z.x2 - inset)
        rows = max(1, (c2 - c1 + 1) // 5)
        mid = (c1 + c2) // 2
        offs = [mid + (j - (rows - 1) / 2) * 5 for j in range(rows)]
        n, k = 0, 0
        step = 3 + pitch
        for u in range(lo, hi + 1, step):
            for o in offs:
                if n >= limit:
                    return n
                kind = kinds[k % len(kinds)]
                k += 1
                x, zz = (u, int(o)) if ax == 'x' else (int(o), u)
                if kind in ('table', 'long_table'):
                    ok = R.table_set(z, x, zz, ax, 3 if kind == 'table' else 5, chairs=True)
                elif kind == 'desk':
                    ok = s.island(z, 'desk', x, zz, rng)
                else:
                    ok = s.island(z, 'sofa', x, zz, rng)
                n += 1 if ok else 0
        return n

    def stack_rows(s, z, pitch=3, inset=2, limit=99):
        """Library stacks: rows of two-high bookshelves across the room, an aisle between rows and a gap in the middle of every row."""
        ax = z.long_axis()
        lo, hi = (z.x1 + inset, z.x2 - inset) if ax == 'x' else (z.z1 + inset, z.z2 - inset)
        c1, c2 = (z.z1 + inset, z.z2 - inset) if ax == 'x' else (z.x1 + inset, z.x2 - inset)
        mid = (c1 + c2) // 2
        n = 0
        for u in range(lo, hi + 1, pitch + 1):
            for c in range(c1, c2 + 1):
                if abs(c - mid) <= 1 or n >= limit:
                    continue
                x, zz = (u, c) if ax == 'x' else (c, u)
                if z.free(x, zz, 2) and z.put(x, zz, 'bookshelf', upper='bookshelf', access=(x + (0 if ax == 'x' else 1), zz + (1 if ax == 'x' else 0))):
                    n += 1
        return n

    def wall_line(s, z, kinds, pitch=3, inset=0, limit=99, rng=None, sides=None):
        """Free-standing pieces that stand against the walls in an even rhythm: every `pitch` cells along each long wall (then the short ones) the next kind of
        `kinds` in turn, facing the room. A cell that is taken or in a doorway is skipped, the rhythm continues."""
        rng = rng or random.Random(h3(z.x1, z.z1, z.y))
        ax = z.long_axis()
        order = sides or (('north', 'south', 'west', 'east') if ax == 'x' else ('west', 'east', 'north', 'south'))
        n, k = 0, 0
        for d in order:
            e = z.edge(d, inset)
            i = 1 + (h3(z.x1, z.z1, ord(d[0])) % pitch)
            while i < len(e) - 1 and n < limit:
                x, zz = e[i]
                kind = kinds[k % len(kinds)]
                if s._wall_kind(z, kind, x, zz, d, rng):
                    n += 1
                    k += 1
                    i += pitch
                else:
                    i += 1
        return n

    def _wall_kind(s, z, kind, x, zz, d, rng):
        f = OPP[d]
        P = z.P
        if not z.free(x, zz, 1) or (x, zz) in z.hard or not s._wall_behind(z, x, zz, d):
            return False
        acc = z.ahead(x, zz, f)
        if kind == 'bench':
            return z.piece(x, zz, 'vesper_settle' if have('vesper_settle') else P['chair'], f, access=acc)
        if kind == 'crates':
            return z.piece(x, zz, rng.choice(('street_crate_stack', 'street_sack_pile')), f, access=acc)
        if kind == 'barrels':
            return z.put(x, zz, 'barrel|facing=up', access=acc)
        if kind == 'anvil':
            return z.put(x, zz, st('anvil', facing=R.LEFT[f]), access=acc)
        if kind == 'cauldron':
            return z.put(x, zz, 'cauldron', access=acc)
        if kind == 'brazier':
            return z.piece(x, zz, P['brazier'], 'north', access=acc)
        if kind == 'candelabra':
            return z.piece(x, zz, P['candelabra'], 'north', access=acc)
        if kind == 'statue':
            return z.piece(x, zz, P['statue'], f, access=acc)
        if kind == 'lamp':
            return z.light_post(x, zz)
        if kind == 'plinth':
            return R.pedestal(z, x, zz, B('treasure_pile', 'north') if have('treasure_pile') else candle('', 3, True), access=acc) if z.free(x, zz, 2) else False
        if kind in ('coffin', 'grave', 'cage', 'ossuary'):
            name = dict(coffin='vesper_standing_coffin', grave='vesper_cross_gravestone', cage='street_prisoner_cage', ossuary='pale_ossuary_shelf')[kind]
            return have(name) and z.piece(x, zz, name, f, access=acc)
        if kind.startswith('prop:'):
            name = kind[5:]
            return have(name) and z.piece(x, zz, name, f, access=acc)
        return False

    def centre_line(s, z, name, pitch=4, flank=None, inset=3, limit=99):
        """One prop in a straight line down the middle of the room (operating tables, a row of stakes, training dummies), every `pitch` cells, each with the
        `flank` prop on both sides along the line when given (skull candles by a slab)."""
        ax = z.long_axis()
        cx, cz = z.center()
        lo, hi = (z.x1 + inset, z.x2 - inset) if ax == 'x' else (z.z1 + inset, z.z2 - inset)
        n = 0
        for u in range(lo, hi + 1, pitch):
            if n >= limit:
                break
            x, zz = (u, cz) if ax == 'x' else (cx, u)
            if z.piece(x, zz, name, 'north', access=(x, zz + 2) if ax == 'x' else (x + 2, zz)):
                n += 1
                if flank:
                    for dx, dz in ((0, -1), (0, 1)) if ax == 'x' else ((-1, 0), (1, 0)):
                        z.piece(x + dx, zz + dz, flank, 'north')
        return n

    def open_air(s, z):
        """A yard or a forecourt: fewer than a third of the cells of its rim have a wall behind them."""
        hit = tot = 0
        for d in ('north', 'south', 'west', 'east'):
            for x, zz in z.edge(d, 0):
                tot += 1
                hit += 1 if s._wall_behind(z, x, zz, d) else 0
        return tot > 0 and hit < tot / 3

    def _open_rows(s, z, uniq, pitch, inset, limit, rng):
        """The same kinds in a yard: aligned rows, one kind to a row, every piece in a row facing the same way and the rows facing each other (a training yard,
        a market row), never a lattice of random facings."""
        class Fixed(random.Random):
            def __init__(self, f, *a):
                super().__init__(*a)
                self.f = f

            def choice(self, seq):
                seq = list(seq)
                if self.f in seq:
                    return self.f
                if 'x' in seq:
                    return 'x'
                return seq[0]
        n = 0
        for j, zz in enumerate(range(z.z1 + inset, z.z2 - inset + 1, pitch)):
            kind = uniq[j % len(uniq)]
            fr = Fixed('north' if j % 2 == 0 else 'south', j)
            for x in range(z.x1 + inset, z.x2 - inset + 1, pitch + 1):
                if n >= limit:
                    return n
                if s._run(z, kind, x, zz, 'north' if j % 2 == 0 else 'south', fr):
                    n += 1
        return n

    def _run(s, z, kind, x, zz, f, rng):
        """One short run of a kind in a yard: pieces side by side so that nothing stands alone (three settles in a line facing the same way, three barrels, a pair of
        crate stacks, an anvil with its quenching cauldron), instead of one lone prop in the open. Falls back to the single group for the other kinds."""
        P = z.P
        if kind == 'bench':
            n = sum(1 for dx in range(3) if z.piece(x + dx, zz, 'vesper_settle' if have('vesper_settle') else P['chair'], f, access=z.ahead(x + dx, zz, f)))
            return n > 0
        if kind == 'barrels':
            if z.free(x, zz, 1) and z.free(x + 1, zz, 1) and z.free(x + 2, zz, 1):
                for dx in range(3):
                    z.put(x + dx, zz, 'barrel|facing=up', access=z.ahead(x + dx, zz, f))
                return True
            return False
        if kind == 'anvil':
            if z.free(x, zz, 1) and z.free(x + 1, zz, 1):
                z.put(x, zz, st('anvil', facing=R.LEFT[f]), access=z.ahead(x, zz, f))
                z.put(x + 1, zz, 'cauldron', access=z.ahead(x + 1, zz, f))
                return True
            return False
        return s.island(z, kind, x, zz, rng)

    def stations(s, z, names, pitch=(6, 5), inset=3, seed=0, limit=99, band=None):
        """Composed work stations (rack with brazier and table, cage block, surgical table with lamp, drill line, fire pit ...) on an aligned lattice in the
        middle of the room: tools/stations.py. Returns the number placed."""
        import stations as ST
        return ST.place(z, names, pitch=pitch, inset=inset, seed=seed, limit=limit, band=band)

    def islands(s, z, kinds, pitch=4, inset=3, seed=0, limit=99):
        """What used to be a staggered lattice of random groups is now a layout with rules, by what each kind IS: beds in rows with their heads to the long walls
        (bed_rows), tables and desks in an aligned grid with the chairs facing them (seat_rows), library stacks in rows (stack_rows), single props down the middle
        line (centre_line: slabs, dummies, stakes), and everything else in an even rhythm against the walls (wall_line). `pitch` is the spacing, `inset` the
        distance of a seat group from the wall. Returns the number of pieces and groups placed."""
        rng = random.Random(h3(z.x1, z.z1, z.y) + seed * 7)
        uniq = list(dict.fromkeys(kinds))
        placed = 0
        sts = [k[8:] for k in uniq if k.startswith('station:')]
        ats = [k[3:] for k in uniq if k.startswith('at:')]                # phase 10: 'at:<station>:<fx>:<fz>:<rot>' puts a station at a fraction of the room (0..1 across x and z)
        uniq = [k for k in uniq if not k.startswith('station:') and not k.startswith('at:')]
        if s.open_air(z):
            return s._open_rows(z, uniq, pitch, inset, limit, rng)
        if sts:           # phase 9: composed work stations in the middle band of the room (tools/stations.py)
            placed += s.stations(z, sts, seed=seed)
        if ats:
            import stations as ST
            for a in ats:
                nm, fx, fz, rr = a.split(':')
                if ST.place_at(z, nm, z.x1 + int(round(float(fx) * (z.x2 - z.x1))), z.z1 + int(round(float(fz) * (z.z2 - z.z1))), int(rr), search=2):
                    placed += 1
        if 'bedroll' in uniq:
            placed += s.bed_rows(z, pitch=3, limit=limit)
        seats = [k for k in uniq if k in SEAT_KINDS]
        if seats:
            placed += s.seat_rows(z, seats, pitch=pitch, inset=inset, limit=max(2, len(z.cells()) // 60), rng=rng)
        if 'stacks' in uniq:
            placed += s.stack_rows(z, pitch=max(2, pitch - 1), inset=max(2, inset - 1), limit=limit)
        centre = [k[5:] for k in uniq if k.startswith('prop:') and CENTRE_PROPS.search(k[5:]) and have(k[5:])]
        for name in centre:
            placed += s.centre_line(z, name, pitch=pitch + 1, flank='skull_candles' if 'slab' in name and have('skull_candles') else None, inset=inset, limit=limit)
        wallk = [k for k in uniq if (k in WALL_KINDS or k.startswith('prop:')) and k[5:] not in centre]
        if wallk:
            placed += s.wall_line(z, wallk, pitch=max(3, pitch), limit=max(4, min(limit, len(z.cells()) // 14)), rng=rng)
        return placed

    # ------------------------------------------------------------------ layers of small things
    # theme names of the older profiles keep working: the theme picks the function whose litter fits it (FUNC_LAYERS), never the old fixed lists with pots and webs for all
    def layers(s, z, theme='living', density=.07, webs=True, frames=2, seed=0, function=None):
        """The last pass over a furnished room: small things on free floor cells that touch a wall or a piece (so they read as clutter, never as litter in the
        walking line), cobwebs in the ceiling corners of rooms that are dusty or abandoned, and a few item frames on bare wall holding something that suits the room.
        `function` (a key of FUNC_LAYERS, or a recipe kind through FUNC_OF_KIND) says what the room is for; without one the theme decides. Deterministic, reserved cells and
        door fronts are left alone."""
        func = FUNC_OF_KIND.get(function, function) if function else None
        if func not in FUNC_LAYERS:
            func = FUNC_OF_KIND.get(getattr(z, 'kind', None), None)
        if func not in FUNC_LAYERS:
            func = THEME_FUNC.get(theme, 'hall')
        rng = random.Random(h3(z.x1, z.z1, z.y) + 101 + seed)
        t = s.t
        table = [(k, w) for k, w in FUNC_LAYERS[func] if k != 'minecraft:cobweb']
        cells = []
        for x in range(z.x1, z.x2 + 1):
            for zz in range(z.z1, z.z2 + 1):
                if (x, zz) in z.hard or not z.free(x, zz, 1):
                    continue
                touch = any((not isair(t.at(x + dx, z.y + 1, zz + dz)) and 'carpet' not in (t.at(x + dx, z.y + 1, zz + dz) or '')) or (x + dx, z.y, zz + dz) in z.plan.occ
                            for dx, dz in DIRS.values())
                if touch and isair(t.at(x, z.y + 2, zz)):
                    cells.append((x, zz))
        rng.shuffle(cells)
        want = max(2, int(len(cells) * density * 3))
        n = 0
        for x, zz in cells[:want]:
            keys, ws = zip(*table)
            k = rng.choices(keys, ws)[0]
            if k == 'candle':
                k = candle('', rng.randint(1, 4), True)
            if z.put(x, zz, k, pid=('lay', x, zz)):
                n += 1
        if webs and func in WEBBY:
            top = z.y + s.fh - 2
            for cx, cz in ((z.x1, z.z1), (z.x2, z.z1), (z.x1, z.z2), (z.x2, z.z2)):
                if rng.random() < .35 and isair(t.at(cx, top, cz)) and is_wall(t.at(cx, top + 1, cz)):
                    t.put(cx, top, cz, 'minecraft:cobweb')
                    n += 1
        placed = 0
        items = FUNC_FRAMES.get(func, [])
        if items:
            for d in ('north', 'south', 'west', 'east'):
                for i, (x, zz) in enumerate(z.edge(d, 0)):
                    if placed >= frames:
                        break
                    wx, wz = z.ahead(x, zz, d)
                    if (x, zz) in z.hard or not is_wall(t.at(wx, z.y + 3, wz)) or not isair(t.at(x, z.y + 3, zz)) or not isair(t.at(x, z.y + 2, zz)) or not isair(t.at(x, z.y + 1, zz)):
                        continue
                    if h3(x, z.y, zz) % 7 == 0 and s.frame(x, z.y + 3, zz, OPP[d], items[(placed + h3(x, z.y, zz)) % len(items)]):
                        placed += 1
        return n + placed

    def rug(s, z, cx, cz, w, d, color):
        z.carpet([(cx + dx, cz + dz) for dx in range(-(w // 2), w // 2 + 1) for dz in range(-(d // 2), d // 2 + 1)], color)

    def lights(s, z, pitch=5, big=False):
        """Hanging lanterns (or a chandelier) on a grid inside the zone."""
        n = 0
        for x in range(z.x1 + 2, z.x2 - 1, pitch):
            for zz in range(z.z1 + 2, z.z2 - 1, pitch):
                if R.hang_light(z, x, zz, big=big):
                    n += 1
        return n

    # ------------------------------------------------------------------ a last look at the containers
    def unshut(s):
        """A chest or barrel whose four neighbours are all taken (a later rack or crate stood next to it) cannot be opened: the first neighbour that is a
        piece of furniture (not a wall) is removed. Found by tools/walk_check.py. Returns the number of containers freed."""
        t = s.t
        n = 0
        passable = lambda k: isair(k) or (k is not None and 'carpet' in k)
        spots = {p for p, v in t.tiles.items() if str(v.get('id')) in ('minecraft:chest', 'minecraft:barrel')}
        spots |= {p for p, k in t.b.items() if k.split('|')[0].split(':')[-1] in ('chest', 'barrel')}
        for (x, y, z) in sorted(spots):
            nbrs = [(x + dx, z + dz) for dx, dz in DIRS.values()]
            def roomy(a, b):
                # an air cell with floor that opens into at least four such cells (a one-cell pocket between racks is not a way in)
                seen_, todo = {(a, b)}, [(a, b)]
                while todo and len(seen_) < 4:
                    p_, q_ = todo.pop()
                    for dx, dz in DIRS.values():
                        c = (p_ + dx, q_ + dz)
                        if c not in seen_ and c != (x, z) and passable(t.at(c[0], y, c[1])) and S.full_cube(t.at(c[0], y - 1, c[1]) or 'air'):
                            seen_.add(c)
                            todo.append(c)
                return len(seen_) >= 4

            if any(passable(t.at(a, y, b)) and S.full_cube(t.at(a, y - 1, b) or 'air') and roomy(a, b) for a, b in nbrs):
                continue
            for a, b in nbrs:
                k = t.at(a, y, b)
                if k and (a, y, b) not in t.tiles and (not R.is_wall(k) or FURN_NAME.search(R.base(k))) and not isair(k) and 'door' not in k and 'window' not in k and 'bars' not in k and 'pane' not in k:
                    t.put(a, y, b, 'air')
                    for yy in range(y + 1, y + 4):          # the rest of a stack (a second bookshelf, the upper half of a tall piece) must not be left floating
                        up = t.at(a, yy, b)
                        if up and not isair(up) and (R.base(k) == R.base(up) or R.is_tall(R.base(up)) or FURN_NAME.search(R.base(up))):
                            t.put(a, yy, b, 'air')
                        else:
                            break
                    n += 1
                    if S.full_cube(t.at(a, y - 1, b) or 'air') and roomy(a, b):
                        break
            else:
                # still shut in after taking the furniture round it away: a plain barrel (a decorative one, no loot) goes, a loot container stays
                if (x, y, z) not in t.tiles and (x, y, z) in t.b and not any(passable(t.at(a, y, b)) and S.full_cube(t.at(a, y - 1, b) or 'air') for a, b in nbrs):
                    t.b[(x, y, z)] = 'air'
        return n
