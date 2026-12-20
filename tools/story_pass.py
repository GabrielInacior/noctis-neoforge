"""The story pass for single templates: what the walls of a finished building say.

    python tools/story_pass.py vesper_manor [thorn_court ...]      # (re)hang the notices and lecterns of tools/rich_<id>.py

A single template (a manor, a cathedral, a court, a palace) is dressed by castle_dress.py room by room, but its rooms carry little text. This pass reads the
finished template, finds every standing cell with a continuous wall behind it, decides what the room is for from the furniture round it (beds, shelves, altars, tables,
weapons, coffins, chests), and hangs a notice from the profile's pool for that purpose, at eye height, four or more cells from the last one on the same storey. A few written
books stand on lecterns against walls near the matching furniture. The profile is tools/rich_<id>.py: `LORE` (a dungeon_lore.Lore whose `notes` map a purpose to sign ids),
and `STORY = dict(notes=N, books=[(book id, purpose)], wood='dark_oak', gap=4, seed=0, posts=False)`; `shelves=N` (two-high bookshelf stacks against free walls), `organic=True` (a hollow tree: moss, grass and dirt floors count where the cell is enclosed by walls on three sides and roofed), `flooded=True` (a drowned structure: blood counts as air, no roof needed), `ymax` (highest standing cell), `book_boxes={book id: box}`; `posts=True` (or `'inside'`: only in enclosed rooms, for towers) also stands signs on the ground beside posts, tent poles and logs
(open camps and groves have no walls to hang a notice on).

Idempotent: every earlier sign or lectern whose text keys start with `noctis.misc.<id>.` is removed first. Nothing but air cells and the profile's own earlier blocks are touched;
the chests, doors, stairs and furniture stay where they are. Run after castle_dress.py (castle_dress calls it at the end for a structure that has a profile).
"""
import importlib
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gore_dressing as GD  # noqa: E402
import sgrid  # noqa: E402
import structure_lint as L  # noqa: E402
from nbtlib import Byte, Compound, Int, List, String  # noqa: E402

STRUCT = HERE.parent / 'src/main/resources/data/noctis/structure'
DIRS = L.DIRS
OPP = L.OPP
PURPOSE = {
    'sleep': re.compile(r'(_bed|cot|hammock|canopy_bed|bedroll)'),
    'study': re.compile(r'(bookshelf|bookcase|lectern|desk|library|globe|scroll|orrery|map_table)'),
    'holy': re.compile(r'(altar|pew|candelabra|crucifix|holy_water|font|kneeler|statue|reliquary|saffron|votive|censer)'),
    'store': re.compile(r'(^|:)(chest|barrel)|crate|sack|wardrobe|hutch|trunk|wares|stall'),
    'war': re.compile(r'(weapon|armor|anvil|grindstone|smithing|blast_furnace|fletching|target|banner|sword|spear)'),
    'crypt': re.compile(r'(coffin|sarcophagus|skull|bone|gravestone|ossuary|urn|mortuary)'),
    'feast': re.compile(r'(table|chair|settle|stool|fireplace|campfire|smoker|cauldron|brazier|harpsichord|piano|tea)'),
}
GENERAL = ('war', 'feast', 'study', 'store')            # purposes whose notices read well in a room with no furniture of its own
OUTDOOR_FLOOR = re.compile(r'^(grass_block|dirt|podzol|coarse_dirt|rooted_dirt|mud|moss_block|gravel|sand|red_sand|mycelium|snow|snow_block|.*_leaves)$')
SOLIDISH = re.compile(r'(glass|pane|bars|door|trapdoor|fence|gate|ladder|vine|lantern|chain|banner|sign|torch|candle|carpet)')


SHELF_FILE = HERE / 'story_shelves.json'      # {structure id: [[x, y, z], ...]}: the cells of the bookshelves this pass placed, so a rerun removes them first


def _connected(cells, allowed):
    """True when every cell of `cells` reaches the others through `allowed` (4-neighbour steps)."""
    cells = list(cells)
    seen, todo = {cells[0]}, [cells[0]]
    while todo:
        a, b = todo.pop()
        for n in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if n in allowed and n not in seen:
                seen.add(n)
                todo.append(n)
    return all(c in seen for c in cells)


def _shelf_cells(sid):
    import json
    return json.loads(SHELF_FILE.read_text(encoding='utf-8')).get(sid, []) if SHELF_FILE.exists() else []


def _save_shelf_cells(sid, cells):
    import json
    if not cells and not SHELF_FILE.exists():
        return
    d = json.loads(SHELF_FILE.read_text(encoding='utf-8')) if SHELF_FILE.exists() else {}
    if cells:
        d[sid] = [list(c) for c in cells]
    else:
        d.pop(sid, None)
    SHELF_FILE.write_text(json.dumps(d, indent=1, sort_keys=True) + '\n', encoding='utf-8')


def profile(sid):
    try:
        return importlib.import_module('rich_' + sid)
    except ModuleNotFoundError:
        return None


def _texts(c):
    """Every translation key or plain string in a sign / lectern block entity (cheap: repr)."""
    return repr(c)


def strip_old(f, prefix):
    """Remove the profile's earlier signs and lecterns (block entity text keys start with prefix). Returns the count."""
    pal = f['palette']
    air = None
    for i, c in enumerate(pal):
        if str(c['Name']) == 'minecraft:air':
            air = i
            break
    if air is None:
        pal.append(Compound(Name=String('minecraft:air')))
        air = len(pal) - 1
    n = 0
    for b in f['blocks']:
        nbt = b.get('nbt')
        if nbt is not None and str(nbt.get('id', '')) in ('minecraft:sign', 'minecraft:lectern') and prefix in _texts(nbt):
            b['state'] = Int(air)
            del b['nbt']
            n += 1
    return n


def msg(key):
    return Compound(translate=String(key))


def sign_nbt(keys):
    lines = [msg(k) if k else Compound(text=String('')) for k in (list(keys) + ['', '', '', ''])[:4]]
    blank = [Compound(text=String('')) for _ in range(4)]
    return Compound(id=String('minecraft:sign'), is_waxed=Byte(1),
                    front_text=Compound(messages=List[Compound](lines), color=String('white'), has_glowing_text=Byte(0)),
                    back_text=Compound(messages=List[Compound](blank), color=String('black'), has_glowing_text=Byte(0)))


def lectern_nbt(title, author, keys):
    pages = List[Compound]([Compound(raw=msg(k)) for k in keys])
    book = Compound(id=String('minecraft:written_book'), count=Int(1), components=Compound(**{
        'minecraft:written_book_content': Compound(title=Compound(raw=String(title)), author=String(author), pages=pages)}))
    return Compound(id=String('minecraft:lectern'), Book=book, Page=Int(0))


WALLISH = re.compile(r'(bricks?|stone|planks|_log|_wood|andesite|deepslate|blackstone|basalt|granite|diorite|tuff|terracotta|concrete|obsidian|quartz|sandstone|prismarine|mud|plaster|mournwood|bonewood|marble|ivory|masonry|ashlar|rock|wool|slate|(^|_)ice$)')
NOTWALL = re.compile(r'(glass|pane|stairs|slab|_wall$|door|fence|gate|bookcase|bookshelf|chest|barrel|sign|banner|lantern|torch|candle|carpet|stand$|lectern|trapdoor|ladder|bars|vine|leaves|plant)')


def wallblock(g, p):
    """A wall or floor cube: a stone, brick, plank or log block (the lint's own `structural` misreads `cracked` as `rack` and `rosestone` as a flower)."""
    n = g.name(p)
    if n is None:
        return False
    return bool(WALLISH.search(n) and not NOTWALL.search(n)) or (g.structural(p) and not NOTWALL.search(n))


def roofish(g, p):
    """Something overhead that makes a cell indoors: a wall cube, or the stairs, slabs, tent roofs and leaves a pitched roof, a tent or a grove canopy is made of."""
    n = g.name(p)
    return wallblock(g, p) or (n is not None and bool(re.search(r'(_stairs|_slab|tent_roof|_leaves)$', n)))


FLOODED = False                       # STORY flooded=True: a drowned structure, the fluid counts as the air a visitor swims through


def airy(g, p):
    """Air, or (in a drowned structure) the blood a visitor swims through."""
    return g.air(p) or (FLOODED and g.name(p) == 'blood')


def passable(g, p):
    """Air, or a carpet / rug lying on the floor: a cell a player stands in."""
    n = g.name(p)
    return airy(g, p) or (n is not None and n.endswith('carpet'))


def analyse(g, sx, sy, sz, organic=False):
    """(purpose map {(x, y, z): purpose}, standing cells with a wall behind: [(x, y, z, facing)])."""
    furn = {k: [] for k in PURPOSE}
    for p, s in g.b.items():
        n = g.names[s]
        for k, rx in PURPOSE.items():
            if rx.search(n):
                furn[k].append(p)
                break
    cells = []
    for x in range(1, sx - 1):
        for z in range(1, sz - 1):
            for y in range(1, sy - 5):
                fl = g.name((x, y - 1, z))
                floor_ok = fl is not None and (wallblock(g, (x, y - 1, z)) or fl.endswith('_slab') or (organic and bool(OUTDOOR_FLOOR.search(fl)) and not fl.endswith('leaves') and _enclosed(g, x, y, z, reach=6)))
                if not passable(g, (x, y, z)) or not floor_ok or (fl and OUTDOOR_FLOOR.search(fl) and not organic):
                    continue
                if not (airy(g, (x, y + 1, z)) and airy(g, (x, y + 2, z))):
                    continue
                # covered: a full block within 9 cells above (indoors)
                if not FLOODED and not any(roofish(g, (x, y + k, z)) for k in range(3, 10)):
                    continue
                for f, (dx, dz) in DIRS.items():
                    bx, bz = x - dx, z - dz
                    if not (wallblock(g, (bx, y, bz)) and wallblock(g, (bx, y + 1, bz))):
                        continue
                    fx, fz = x + dx, z + dz
                    ffl = g.name((fx, y - 1, fz)) or ''
                    if not (passable(g, (fx, y, fz)) and (wallblock(g, (fx, y - 1, fz)) or ffl.endswith('_slab') or (organic and bool(OUTDOOR_FLOOR.search(ffl)) and not ffl.endswith('leaves')))):
                        continue
                    ok = True                            # a notice beside a doorway frame is fine: the block behind it is a wall cube at both heights
                    if ok:
                        cells.append((x, y, z, f))
    return furn, cells


POSTISH = re.compile(r'(fence|tent_pole|_log$|_wood$|(^|_)wall$|lantern$|chain)')
ROT = {'south': 0, 'west': 4, 'north': 8, 'east': 12}


def _enclosed(g, x, y, z, reach=11):
    """A wall cube within `reach` cells at head height in at least three of the four compass directions, and a roof above (a room, not a yard or a parapet)."""
    n = 0
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if any(wallblock(g, (x + dx * k, y + 1, z + dz * k)) for k in range(1, reach + 1)):
            n += 1
    return n >= 3 and any(wallblock(g, (x, y + k, z)) for k in range(3, 8))


def post_cells(g, sx, sy, sz, inside=False):
    """Open camps have no walls to hang a notice on. A standing sign works there: a free cell on a solid floor, under a roof, tent or canopy within 9 cells, beside a post
    (fence, tent pole, log, wall) and facing the open side. Returns [(x, y, z, rotation)]."""
    out = []
    for x in range(1, sx - 1):
        for z in range(1, sz - 1):
            for y in range(1, sy - 5):
                if not g.air((x, y, z)):
                    continue
                fl = g.name((x, y - 1, z))
                if fl is None or not g.full((x, y - 1, z)) or fl.endswith('leaves') or fl.endswith('carpet'):
                    continue
                if inside and (OUTDOOR_FLOOR.search(fl) or fl in ('gravel', 'coarse_dirt') or not _enclosed(g, x, y, z)):
                    continue                                       # a tower or hall: no signs on the grass outside or on a parapet
                if not (g.air((x, y + 1, z)) and g.air((x, y + 2, z))):
                    continue
                if not any(roofish(g, (x, y + k, z)) for k in range(3, 10)):
                    continue
                for f, (dx, dz) in DIRS.items():
                    pn = g.name((x - dx, y, z - dz))
                    if pn is None or not (POSTISH.search(pn) or wallblock(g, (x - dx, y, z - dz))):
                        continue
                    if g.air((x + dx, y, z + dz)) and g.air((x + dx, y + 1, z + dz)):
                        out.append((x, y, z, ROT[f]))
                        break
    return out


def purpose_at(furn, x, y, z, r=7, g=None):
    """The purpose of the room a notice hangs in: the furniture counted is the furniture the walker can reach from the sign's cell without crossing a wall (a flood fill over the
    walkable cells of that floor and the one above, within r cells), not everything inside a diamond (phase 7: the old radius read through walls, so a corridor took the pool of
    the room beyond it). Without a grid it falls back to the old radius."""
    reach = None
    if g is not None:
        reach, todo = {(x, z)}, [(x, z)]
        while todo:
            a, c = todo.pop()
            for da, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (a + da, c + dc)
                if n in reach or abs(n[0] - x) + abs(n[1] - z) > r:
                    continue
                if passable(g, (n[0], y, n[1])) or passable(g, (n[0], y + 1, n[1])):
                    reach.add(n)
                    todo.append(n)
    best, bn = 'hall', 0
    for k, pts in furn.items():
        if reach is None:
            n = sum(1 for (a, b, c) in pts if abs(a - x) + abs(c - z) <= r and abs(b - y) <= 3)
        else:
            n = sum(1 for (a, b, c) in pts if abs(b - y) <= 3 and any((a + da, c + dc) in reach for da, dc in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))))
        if n > bn:
            best, bn = k, n
    return best


def apply(sid, quiet=False):
    prof = profile(sid)
    if prof is None or not hasattr(prof, 'STORY'):
        return None
    st = prof.STORY
    global FLOODED
    FLOODED = bool(st.get('flooded'))
    lore = prof.LORE
    path = STRUCT / (sid + '.nbt')
    import nbtlib as nb
    f = nb.load(path)
    removed = strip_old(f, lore.prefix)
    old_shelves = {tuple(c) for c in _shelf_cells(sid)}
    if old_shelves:                                                 # the bookshelves of the last run (tracked in story_shelves.json) go back to air
        air_i = next(i for i, c in enumerate(f['palette']) if str(c['Name']) == 'minecraft:air')
        shelf_i = next((i for i, c in enumerate(f['palette']) if str(c['Name']) == 'minecraft:bookshelf'), None)
        for b in f['blocks']:
            if tuple(int(v) for v in b['pos']) in old_shelves and shelf_i is not None and int(b['state']) == shelf_i:
                b['state'] = Int(air_i)
    GD.save(f, path)
    size, pal, blocks = sgrid.load(path)
    sx, sy, sz = size
    g = L.Grid(size, pal, blocks)
    furn, cells = analyse(g, sx, sy, sz, organic=bool(st.get('organic')))
    # only where a player can walk: the audit's own reachability fill (steps, stairs, ladders) from the open-sky ground
    ymax = st.get('ymax')                                         # a drowned nave: notices only where a visitor reads them (floor level)
    if ymax is not None:
        cells = [c for c in cells if c[1] <= ymax]
    n_all = len(cells)
    try:
        import audit_structures as AS
        _stand, _roofed, seen = AS.reach_map(AS.Scene(sid))
        if int(seen.sum()) >= 20:
            cells = [c for c in cells if bool(seen[c[0], c[1], c[2]])]
    except Exception as e:                                    # the audit is optional: without it every wall cell counts
        print('  reachability skipped:', type(e).__name__, e)
    posts = []
    if st.get('posts'):
        posts = post_cells(g, sx, sy, sz, inside=st.get('posts') == 'inside')
        try:
            if int(seen.sum()) >= 20:
                posts = [c for c in posts if bool(seen[c[0], c[1], c[2]])]
        except NameError:
            pass
    rng = random.Random(st.get('seed', 0) + sum(map(ord, sid)))
    rng.shuffle(cells)
    rng.shuffle(posts)
    gap = st.get('gap', 4)
    wood = st.get('wood', 'dark_oak')
    placed, taken = [], set()
    where = {}
    want = st.get('notes', 40)
    books = list(st.get('books', []))
    edits = []                       # (pos, state key props, nbt)
    # lecterns first: against a wall, near the furniture of their purpose
    for bid, want_purpose in books:
        title, author, _ = lore.books[bid]
        box = st.get('book_boxes', {}).get(bid)                 # a book that must stand in one room: (x1, y1, z1, x2, y2, z2)
        for x, y, z, fc in cells:
            if (x, y, z) in taken or purpose_at(furn, x, y, z) != want_purpose:
                continue
            if box and not (box[0] <= x <= box[3] and box[1] <= y <= box[4] and box[2] <= z <= box[5]):
                continue
            if not (airy(g, (x + 1, y, z)) or airy(g, (x - 1, y, z)) or airy(g, (x, y, z + 1)) or airy(g, (x, y, z - 1))):
                continue
            taken.add((x, y, z))
            taken.add((x, y + 1, z))
            edits.append(((x, y, z), ('minecraft:lectern', {'facing': fc, 'has_book': 'true', 'powered': 'false'}), lectern_nbt(title, author, lore.book_keys(bid))))
            placed.append((x, y, z))
            break
    # bookshelf stacks (`shelves=N` in STORY): two-high shelves against a wall in a room that has none, never beside a door, stair, ladder or chest and never in a narrow place,
    # at least four cells apart; a stack is a story carrier like a sign (the benchmark counts bookshelves)
    nshelf, shelves = st.get('shelves', 0), []
    BLOCKERS = re.compile(r'(door|stairs|ladder|trapdoor|chest|barrel|gate|furnace|lectern|sign)')
    for x, y, z, fc in cells:
        if len(shelves) >= nshelf:
            break
        if (x, y, z) in taken or any(abs(x - a) + abs(z - c) < 3 and abs(y - b) <= 3 for a, b, c in shelves + placed):
            continue
        if not (airy(g, (x, y + 1, z)) and airy(g, (x, y + 2, z))):
            continue
        near = [g.name((x + dx, y + dy, z + dz)) or '' for dx in (-1, 0, 1) for dz in (-1, 0, 1) for dy in (0, 1)]
        if any(BLOCKERS.search(n) for n in near):
            continue
        win = {(a, b) for a in range(x - 3, x + 4) for b in range(z - 3, z + 4) if passable(g, (a, y, b)) and passable(g, (a, y + 1, b))}
        ring = [c for c in win if max(abs(c[0] - x), abs(c[1] - z)) == 1 and c != (x, z)]
        rest = {c for c in win if c != (x, z)}
        if len(ring) < 3 or not _connected(ring, rest):
            continue                                                   # a shelf that would cut the walkable cells round it into two parts (a passage, a landing) stays out
        shelves.append((x, y, z))
        taken.add((x, y, z))
        taken.add((x, y + 1, z))
        edits.append(((x, y, z), ('minecraft:bookshelf', {}), None))
        edits.append(((x, y + 1, z), ('minecraft:bookshelf', {}), None))
    nsign = 0
    for kind, lst in (('wall', cells), ('post', posts)):
        for x, y, z, fc in lst:
            if nsign >= want:
                break
            if (x, y, z) in taken or (x, y + 1, z) in taken:
                continue
            if any(abs(x - a) + abs(z - c) < gap and abs(y - b) <= 3 for a, b, c in placed):
                continue
            purpose = purpose_at(furn, x, y, z)
            ids = list(lore.notes.get(purpose) or lore.notes.get('hall') or next(iter(lore.notes.values())))
            ids += [i for i in lore.notes.get('hall', ()) if i not in ids]          # the building's general voice is always in the pool of a room
            # the least used text of the pool that does not already hang within 14 cells (the same notice twice in one room reads as a mistake); ties are shuffled
            near = [c for c in ids if not any(abs(x - a) + abs(z - d) < 14 and abs(y - b) <= 3 for a, b, d in where.get(c, ()))]
            near = near or ids
            low = min(len(where.get(c, ())) for c in near)
            sid_ = rng.choice([c for c in near if len(where.get(c, ())) == low])
            where.setdefault(sid_, []).append((x, y, z))
            placed.append((x, y, z))
            taken.add((x, y, z))
            if kind == 'wall':
                edits.append(((x, y + 1, z), (f'minecraft:{wood}_wall_sign', {'facing': fc, 'waterlogged': 'false'}), sign_nbt(lore.sign_keys(sid_))))
            else:
                taken.add((x, y + 1, z))
                edits.append(((x, y, z), (f'minecraft:{wood}_sign', {'rotation': str(fc), 'waterlogged': 'false'}), sign_nbt(lore.sign_keys(sid_))))
            nsign += 1
    _save_shelf_cells(sid, [(x, y + k, z) for x, y, z in shelves for k in (0, 1)])
    f = nb.load(path)
    palette = f['palette']
    index = {}
    for i, c in enumerate(palette):
        index.setdefault(GD.state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    for pos, (name, props), nbt in edits:
        key = name.replace('minecraft:', '') + (('|' + ','.join(f'{k}={v}' for k, v in props.items())) if props else '')
        if key not in index:
            palette.append(GD.state_compound(key))
            index[key] = len(palette) - 1
        b = by_pos.get(pos)
        if b is None:
            b = Compound(pos=List[Int]([Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = Int(index[key])
        if nbt is not None:
            b['nbt'] = nbt
        elif 'nbt' in b:
            del b['nbt']
    GD.save(f, path)
    if not quiet:
        print(f'{sid:22s} removed {removed:3d} earlier, hung {nsign} notices, {len(books)} lecterns and {len(shelves)} shelf stacks ({len(cells)} of {n_all} wall cells reachable)')
    try:                                                           # phase 7: the notices become labels and books (tools/book_pass.py); the pass is idempotent
        import book_pass
        book_pass.apply(sid, quiet=quiet)
    except ImportError as e:
        print('  book pass skipped:', e)
    return nsign


def main():
    for sid in sys.argv[1:] or []:
        apply(sid)


if __name__ == '__main__':
    main()
