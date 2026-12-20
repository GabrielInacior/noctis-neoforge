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
    def scatter(s, z, items, n, seed=0):
        """Up to n small props from `items` (a Noctis prop name, ('v', state) with {f} for the facing, or ('banner', y)) along the walls of zone z."""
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
            n = 0
            for dx, dz in ((0, 0), (1, 0), (0, 1)):
                if rng.random() < .8 and z.put(x + dx, zz + dz, 'barrel|facing=up'):
                    n += 1
            if n:
                z.access.append((x - 1, zz, ('b', x, zz)))
            return n > 0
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

    def islands(s, z, kinds, pitch=4, inset=3, seed=0, limit=99):
        """Free-standing groups on a staggered grid, `inset` cells from the walls (the wall cells and the aisle beside them stay free)."""
        rng = random.Random(h3(z.x1, z.z1, z.y) + seed * 7)
        placed = 0
        x0, z0 = z.x1 + inset, z.z1 + inset
        for j, zz in enumerate(range(z0, z.z2 - inset + 1, pitch)):
            for i, x in enumerate(range(x0 + (2 if j % 2 else 0), z.x2 - inset + 1, pitch + 1)):
                if placed >= limit:
                    return placed
                kind = kinds[rng.randrange(len(kinds))]
                if s.island(z, kind, x, zz, rng):
                    placed += 1
                    z.items += 0
        return placed

    # ------------------------------------------------------------------ layers of small things
    LAYER_FLOOR = dict(
        living=[('candle', 4), ('minecraft:flower_pot', 2), ('noctis:brass_candlestick', 2), ('noctis:crypt_urn', 1), ('minecraft:decorated_pot', 2), ('minecraft:cobweb', 1)],
        service=[('noctis:street_sack_pile', 3), ('barrel|facing=up', 2), ('candle', 2), ('minecraft:hay_block|axis=y', 1), ('minecraft:composter|level=3', 1), ('minecraft:decorated_pot', 2)],
        crypt=[('noctis:scattered_bones', 4), ('noctis:skull_pile', 2), ('noctis:crypt_urn', 2), ('noctis:spilled_blood', 1), ('candle', 2), ('minecraft:cobweb', 3)],
        holy=[('candle', 5), ('noctis:brass_candlestick', 2), ('noctis:crypt_urn', 1), ('noctis:skull_candles', 1)],
        war=[('barrel|facing=up', 2), ('candle', 2), ('noctis:scattered_bones', 1), ('minecraft:grindstone|face=floor,facing=north', 1), ('minecraft:decorated_pot', 1)])
    FRAME_ITEMS = ['minecraft:clock', 'minecraft:compass', 'minecraft:book', 'minecraft:bone', 'minecraft:paper', 'minecraft:feather', 'minecraft:spyglass',
                   'minecraft:glass_bottle', 'minecraft:golden_apple', 'minecraft:map', 'minecraft:name_tag', 'minecraft:shield', 'minecraft:iron_sword', 'minecraft:bow']

    def layers(s, z, theme='living', density=.07, webs=True, frames=2, seed=0):
        """The last pass over a furnished room: small things on free floor cells that touch a wall or a piece (so they read as clutter, never as litter in
        the walking line), cobwebs in the ceiling corners and a few item frames on bare wall. Deterministic, reserved cells and door fronts are left alone."""
        rng = random.Random(h3(z.x1, z.z1, z.y) + 101 + seed)
        t = s.t
        table = s.LAYER_FLOOR.get(theme, s.LAYER_FLOOR['living'])
        cells = []
        for x in range(z.x1, z.x2 + 1):
            for zz in range(z.z1, z.z2 + 1):
                if (x, zz) in z.hard or not z.free(x, zz, 1):
                    continue
                touch = any(not isair(t.at(x + dx, z.y + 1, zz + dz)) or (x + dx, z.y, zz + dz) in z.plan.occ for dx, dz in DIRS.values())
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
        if webs:
            top = z.y + s.fh - 2
            for cx, cz in ((z.x1, z.z1), (z.x2, z.z1), (z.x1, z.z2), (z.x2, z.z2)):
                if rng.random() < .35 and isair(t.at(cx, top, cz)) and is_wall(t.at(cx, top + 1, cz)):
                    t.put(cx, top, cz, 'minecraft:cobweb')
                    n += 1
        placed = 0
        for d in ('north', 'south', 'west', 'east'):
            for i, (x, zz) in enumerate(z.edge(d, 0)):
                if placed >= frames:
                    break
                wx, wz = z.ahead(x, zz, d)
                if (x, zz) in z.hard or not is_wall(t.at(wx, z.y + 3, wz)) or not isair(t.at(x, z.y + 3, zz)) or not isair(t.at(x, z.y + 2, zz)) or not isair(t.at(x, z.y + 1, zz)):
                    continue
                if h3(x, z.y, zz) % 7 == 0 and s.frame(x, z.y + 3, zz, OPP[d], rng.choice(s.FRAME_ITEMS)):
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
