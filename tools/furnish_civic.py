"""Civic and workplace interiors for the furnishing engine (tools/furnish.py): barracks, halls (chapel, opera, moot, guild, salon), forges,
foundry, tents, cloister cells, mausoleum, clock tower, longhouses and the Bjornheim buildings.

Every function takes a finished shell (walls, windows, doors, floors) and furnishes it room by room with the same rules as the houses: cells are
read from the template, nothing may stand in a door path, in front of a window (when tall) or on a stair, every piece is validated and skipped
rather than forced, and each faction furnishes from its own kit. Wall-hung pieces (racks, trophies, banners) go on plain wall at head height.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import furnish as FU  # noqa: E402
from furnish import (Room, DIRS, OPP, LEFT, RIGHT, AIR, base, solid, has, piece, kit_of, place_ladder, arrive, hearth, flue,  # noqa: E402
                     _topper, nightstand, PROGRAMS)
from structures import n, st, prop, stairs, candle, slab  # noqa: E402


# ================================================================ helpers on top of the Room
def wall_deco(R, role, make, n_=1, y_off=2, gap=3, walls=('wall',), near=None, far=None, only=None, avoid=()):
    """Hang pieces on plain wall at head height: the cell is a room cell touching the wall, the wall block behind is solid at that height,
    the piece's own cell is air. Pieces keep `gap` cells apart. make(facing) -> [(dy, state)]. Returns the cells used."""
    cands = []
    taken = getattr(R, 'deco', None)
    if taken is None:
        taken = R.deco = {}
    for c in R.cells:
        if not (R.ground.get(c) or c in R.used):
            continue
        if only is not None and c not in only:
            continue
        for d in DIRS:
            if d in avoid or R.wallk.get((c, d)) not in walls:
                continue
            if base(R.get(c[0], R.y + y_off, c[1])) not in AIR or (c, y_off) in taken:
                continue
            wc = R.step(c, d)
            if not solid(R.get(wc[0], R.y + y_off, wc[1])):
                continue
            sc = R.r.random() * .5
            if near:
                sc += (abs(c[0] - near[0]) + abs(c[1] - near[1])) * 1.1
            if far:
                sc -= (abs(c[0] - far[0]) + abs(c[1] - far[1])) * 1.1
            cands.append((sc, c, d))
    cands.sort(key=lambda t: t[0])
    made = []
    for sc, c, d in cands:
        if len(made) >= n_:
            break
        if any(abs(c[0] - m[0]) + abs(c[1] - m[1]) < gap for m in made):
            continue
        if any(abs(c[0] - m[0]) + abs(c[1] - m[1]) < 2 for (m, yo) in taken if yo == y_off):
            continue
        states = make(OPP[d])
        if not states:
            return made
        for dy, state in states:
            R.v.put(c[0], R.y + y_off + dy, c[1], state)
        taken[(c, y_off)] = role
        made.append(c)
    return made


def wall_line(R, d, kinds=('wall',)):
    """Cells touching the wall in direction d, ordered along it."""
    cs = [c for c in R.cells if R.wallk.get((c, d)) in kinds]
    cs.sort(key=lambda c: (c[1], c[0]) if d in ('north', 'south') else (c[0], c[1]))
    return cs


def bed_kind(R):
    """What a bunk is made of in this faction: ('one', states) a one-cell piece or ('bed', colour) the vanilla two-cell bed."""
    K, fam = R.kit, R.kit.family
    for f_, nm in (('dawn', 'dawn_bunk_bed'), ('penitent', 'penitent_monk_cot'), ('ashen', 'ashen_fur_bedroll'), ('frost', 'frost_fur_pallet'),
                   ('bjorn', 'frost_fur_pallet')):
        if fam == f_ and has(nm):
            return ('one', nm)
    return ('bed', R.S.bed)


def put_bed(R, c, d, kind, val):
    """One bunk with its head on the wall in direction d at c (cells head first) or None."""
    f = OPP[d]
    if kind == 'one':
        cells = [c]
    else:
        cells = [c, R.step(c, f)]
    if not all(R.free(x, 1) for x in cells):
        return None
    if not R.commit_ok(cells, access=True):
        return None
    if kind == 'one':
        sts = R.kit._one(val, f)
        if not sts:
            return None
        R.put_cells('bed', [(c, sts)])
        R.facing[c] = f
    else:
        foot, head = cells[1], cells[0]
        R.put_cells('bed', [(foot, [(0, f'{val}_bed|facing={d},part=foot')]), (head, [(0, f'{val}_bed|facing={d},part=head')])])
    return cells


def bunks(R, pitch=2, locker=True, walls=None, limit=99, window_ok=True, gap_piece=None):
    """Rows of bunks, heads to the long walls, a footlocker at the foot, a small piece in the gap between two. Returns the head cells."""
    K, S = R.kit, R.S
    kind, val = bed_kind(R)
    wx, wz = R.x2 - R.x1, R.z2 - R.z1
    dirs = walls or (('west', 'east') if wz >= wx else ('north', 'south'))
    heads = []
    for d in dirs:
        f = OPP[d]
        kinds_ = ('wall', 'window') if window_ok else ('wall',)
        last = None
        for c in wall_line(R, d, kinds_):
            if len(heads) >= limit:
                break
            along = c[1] if d in ('west', 'east') else c[0]
            if last is not None and along < last + pitch:
                continue
            cells = put_bed(R, c, d, kind, val)
            if not cells:
                continue
            last = along
            heads.append(c)
            foot = cells[-1]
            if locker and R.x2 - R.x1 >= 6 and R.z2 - R.z1 >= 6:
                lk = R.step(foot, f)
                if R.free(lk, 1) and R.commit_ok([lk], access=False):
                    sts = K.trunk(f) or K.barrel()
                    R.put_cells('footlocker', [(lk, sts)], access=False)
                    R.facing[lk] = f
        # the gap between two bunks along the wall
        if gap_piece:
            for c in wall_line(R, d, ('wall', 'window')):
                if R.free(c, 1) and R.commit_ok([c], access=True):
                    sts = gap_piece(f)
                    if sts:
                        R.put_cells('stand', [(c, sts)])
                        R.facing[c] = f
    return heads


def runner(R, axis='z', col=None, kind='runner'):
    """A runner carpet down the middle of a room where the floor is free."""
    pc = R.S.f(kind, 'north')
    if axis == 'z':
        col = col if col is not None else (R.x1 + R.x2) // 2
        cells = [(col, z) for z in range(R.z1, R.z2 + 1)]
    else:
        col = col if col is not None else (R.z1 + R.z2) // 2
        cells = [(x, col) for x in range(R.x1, R.x2 + 1)]
    for c in cells:
        if R.ground.get(c) and R.lowfree.get(c) and c not in R.used and base(R.get(c[0], R.y, c[1]) or 'air') in AIR:
            R.v.put(c[0], R.y, c[1], pc)


def rank_of(S, rank, lo=1, hi=5, shift=0):
    return max(lo, min(hi, FU.BASE_RANK.get(S.id, 2) + (rank - 2) + shift))


# ================================================================ barracks
def barracks_floor(R, ground=False, top=False):
    """A dormitory: bunks in rows along both long walls with footlockers, racks above them, a table with benches in the aisle, a sergeant's
    desk by the door on the ground floor, the armoury chests and banners; lit by chandeliers and sconces."""
    K, S, fam, rk = R.kit, R.S, R.kit.family, R.rank
    gap = None
    if fam == 'penitent':
        gap = lambda f: K.first('penitent_candle_rack', f=f)
    elif fam == 'dawn':
        gap = lambda f: K.first('dawn_ammunition_crates', f=f) if R.r.random() < .5 else K.trunk(f)
    elif fam in ('ashen', 'frost'):
        gap = lambda f: K.first('ashen_pelt_rack' if fam == 'ashen' else 'frost_pelt_rack', f=f)
    else:
        gap = lambda f: K.trunk(f)
    if ground:
        sd = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'mid', window=True, front=2, near=(R.centre()[0], R.z2), prefer=('north',) if False else None)
        if sd:
            c = sd[0]
            cc = R.step(c, R.facing[c])
            if R.free(cc, 1) and R.commit_ok([cc], access=False):
                R.put_cells('chair', [(cc, K.chair(OPP[R.facing[c]]))], access=False)
            _topper(R, c, 'candle')
        for _ in range(2):
            R.chest('armoury_' + S.id, near=(R.centre()[0], R.z1))
    bunks(R, 2, True, gap_piece=None)
    # racks over the bunks and the free walls
    rack = (lambda f: K.first('dawn_rifle_rack', f=f)) if fam == 'dawn' else (lambda f: [(0, prop('weapon_rack', f))])
    wall_deco(R, 'rack', rack, 4 if R.big() else 2, 2, 3)
    if fam == 'dawn':
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f), 2, 2, 'corner')
        R.wall_piece('ammo', lambda f: K.first('dawn_ammunition_crates', f=f), 1, 1, 'any', window=True)
    elif fam == 'penitent':
        R.wall_piece('kneeler', lambda f: K.first('penitent_kneeler', f=f), 2, 1, 'any', window=True)
        R.wall_piece('lectern', lambda f: K.first('penitent_chained_lectern', f=f), 1, 1, 'any', window=True)
        R.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 2, 1, 'any', window=True)
    else:
        R.wall_piece('barrel', lambda f: K.barrel(), 2, 1, 'any', window=True)
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f) if has('dawn_armour_stand') else None, 1, 2, 'corner')
    # a table with benches in the aisle where the room is wide enough
    if R.x2 - R.x1 >= 8 or R.z2 - R.z1 >= 8:
        R.table_set('mess', 3, 6, top=candle('', 3, True), chair=K.stool)
    runner(R, 'z' if R.z2 - R.z1 >= R.x2 - R.x1 else 'x')
    R.lights('chandelier' if rk >= 2 else 'pendant', 6)
    R.sconces(2)


def barracks_role(R, role, ground=False):
    """Phase 9: a barracks floor that is NOT a dormitory like the others. The four 18-bed rooms of the castle wing and the four of the bastions were clones; a garrison has
    a duty room, a mess, officers' quarters, a quartermaster's armoury, an infirmary and the recruits' dormitory, and each reads differently:
        guard       the duty watch: six cots, the sergeant's desk with its chair, the armoury chests, weapon racks and a table where the watch eats standing
        mess        the refectory: two long tables with benches, a hearth, barrels and sacks of the cook, a cauldron
        officers    four beds each with its own bedside piece, a desk and chair, a wardrobe, a map table, a runner
        armoury     no beds: weapon racks and armour stands round the walls, ammunition crates, a bench, dummies on the floor, the quartermaster's desk
        infirmary   white-carpeted: six beds with a bedside hutch, alchemist shelves, a cauldron of hot water, a dressing table
        stores      the provisions: barrels, crates and sacks round the walls, the keeper's desk, two stacks in the aisle
        recruits    a long dormitory: bunks every third cell with a trunk at each foot and nothing else on the floor but the runner"""
    K, S, fam, rk = R.kit, R.S, R.kit.family, R.rank
    rack = (lambda f: K.first('dawn_rifle_rack', f=f)) if fam == 'dawn' else (lambda f: [(0, prop('weapon_rack', f))])
    big = R.x2 - R.x1 >= 8 or R.z2 - R.z1 >= 8
    if role == 'guard':
        sd = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'mid', window=True, front=2, near=(R.centre()[0], R.z2))
        if sd:
            c = sd[0]
            cc = R.step(c, R.facing[c])
            if R.free(cc, 1) and R.commit_ok([cc], access=False):
                R.put_cells('chair', [(cc, K.chair(OPP[R.facing[c]]))], access=False)
            _topper(R, c, 'candle')
        for _ in range(2):
            R.chest('armoury_' + S.id, near=(R.centre()[0], R.z1))
        bunks(R, 3, True, limit=6, gap_piece=None)
        wall_deco(R, 'rack', rack, 4, 2, 3)
        R.wall_piece('barrel', lambda f: K.barrel(), 2, 1, 'any', window=True)
        if big:
            R.table_set('mess', 3, 6, top=candle('', 3, True), chair=K.stool)
    elif role == 'mess':
        for _ in range(2):
            R.table_set('mess', 5 if big else 3, 8, top=candle('', 3, True), chair=K.stool, axis='x' if R.x2 - R.x1 >= R.z2 - R.z1 else 'z')
        try:
            hearth(R)
        except Exception:
            pass
        R.wall_piece('barrel', lambda f: K.barrel(), 3, 1, 'any', window=True)
        R.wall_piece('sacks', lambda f: K.sacks(f), 2, 1, 'any', window=True)
        R.wall_piece('pot', lambda f: [(0, st('cauldron'))], 1, 1, 'any', window=True)
        R.wall_piece('hutch', lambda f: K.hutch(f), 2, 1, 'any', window=True)
    elif role == 'officers':
        bunks(R, 4, True, limit=4, gap_piece=lambda f: K.hutch(f))
        for _ in range(2):
            sd = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'any', window=True, front=2)
            if sd:
                c = sd[0]
                cc = R.step(c, R.facing[c])
                if R.free(cc, 1) and R.commit_ok([cc], access=False):
                    R.put_cells('chair', [(cc, K.armchair(OPP[R.facing[c]]))], access=False)
                _topper(R, c, 'candle')
        R.wall_piece('wardrobe', lambda f: K.wardrobe(f), 2, 2, 'any', window=False)
        R.wall_piece('bookcase', lambda f: K.bookcase(f), 1, 2, 'any', window=False)
        if has('library_map_table'):
            R.free_piece('map', lambda f: K.first('library_map_table', f=f), depth=1)
        wall_deco(R, 'rack', rack, 1, 2, 3)
    elif role == 'armoury':
        wall_deco(R, 'rack', rack, 8 if big else 4, 2, 2)
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f) if has('dawn_armour_stand') else None, 4, 2, 'any', window=False)
        R.wall_piece('ammo', lambda f: K.first('dawn_ammunition_crates', f=f) if has('dawn_ammunition_crates') else K.crate(f), 3, 1, 'any', window=True)
        R.wall_piece('bench', lambda f: K.first('dawn_gunsmith_bench', f=f) if has('dawn_gunsmith_bench') else K.desk(f), 2, 1, 'any', window=True)
        sd = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'mid', window=True, front=2, near=(R.centre()[0], R.z2))
        if sd:
            c = sd[0]
            cc = R.step(c, R.facing[c])
            if R.free(cc, 1) and R.commit_ok([cc], access=False):
                R.put_cells('chair', [(cc, K.chair(OPP[R.facing[c]]))], access=False)
        for _ in range(3):
            R.chest('armoury_' + S.id, near=(R.centre()[0], R.z1))
        if big and has('dawn_training_dummy'):
            for _ in range(2):
                R.free_piece('dummy', lambda f: K.first('dawn_training_dummy', f=f), depth=1, h=2)
    elif role == 'infirmary':
        bunks(R, 3, False, limit=6, gap_piece=lambda f: K.hutch(f))
        R.wall_piece('shelf', lambda f: K.first('library_alchemist_shelf', f=f), 2, 1, 'any', window=False)
        R.wall_piece('pot', lambda f: [(0, st('cauldron'))], 1, 1, 'any', window=True)
        R.wall_piece('mirror', lambda f: K.mirror(f), 1, 2, 'any', window=False)
        if big:
            R.table_set('dressings', 2, 3, top=candle('white', 2, True), chair=K.stool)
        R.wall_piece('barrel', lambda f: K.barrel(), 1, 1, 'any', window=True)
        runner(R, 'z' if R.z2 - R.z1 >= R.x2 - R.x1 else 'x', kind='runner')
    elif role == 'stores':
        R.wall_piece('barrel', lambda f: K.barrel(), 4, 1, 'any', window=True)
        R.wall_piece('crate', lambda f: K.crate(f), 3, 1, 'any', window=True)
        R.wall_piece('sacks', lambda f: K.sacks(f), 3, 1, 'any', window=True)
        R.wall_piece('hutch', lambda f: K.hutch(f), 2, 1, 'any', window=True)
        sd = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'mid', window=True, front=2, near=(R.centre()[0], R.z2))
        if sd:
            c = sd[0]
            cc = R.step(c, R.facing[c])
            if R.free(cc, 1) and R.commit_ok([cc], access=False):
                R.put_cells('chair', [(cc, K.chair(OPP[R.facing[c]]))], access=False)
            _topper(R, c, 'candle')
        for _ in range(2):
            R.chest('armoury_' + S.id, near=(R.centre()[0], R.z1))
        if big:
            for _ in range(2):
                R.free_piece('stack', lambda f: K.crate(f), depth=1)
    elif role == 'recruits':
        bunks(R, 3, True, gap_piece=lambda f: K.first('dawn_hutch', f=f) if has('dawn_hutch') else K.trunk(f))
        wall_deco(R, 'rack', rack, 2, 2, 4)
        R.wall_piece('barrel', lambda f: K.barrel(), 1, 1, 'any', window=True)
    else:
        raise ValueError(role)
    runner(R, 'z' if R.z2 - R.z1 >= R.x2 - R.x1 else 'x')
    R.lights('chandelier' if rk >= 2 else 'pendant', 6)
    R.sconces(2)


def barracks_interior(v, S, w, d, y0, floors, rank, roles=None):
    """Rooms of a barracks whose shell is built: ladders up the back wall, a mess and armoury on the ground floor, dormitories above.
    `roles` (phase 9) names what each floor is (barracks_role); without it every floor is the same dormitory."""
    rk = rank_of(S, rank, 1, 4)
    cx = w // 2
    rooms = []
    for f in range(floors):
        rooms.append(Room(v, S, 1, 1, w - 2, d - 2, y0 + 5 * f, 'barracks', rk))
    ladders = []
    for f in range(floors - 1):
        ladders.append(place_ladder(rooms[f], y0 + 5 * (f + 1), upper=rooms[f + 1]))
    for f in range(1, floors):
        arrive(rooms[f], ladders[f - 1])
    for f in range(floors):
        if roles and f < len(roles) and roles[f]:
            barracks_role(rooms[f], roles[f], ground=(f == 0))
        else:
            barracks_floor(rooms[f], ground=(f == 0))
    # the keeper of the armoury
    R0 = rooms[0]
    c = R0.npc_spot(near=(cx, d - 4))
    if c:
        v.npc(c[0], y0, c[1], S.faction, 'smith', rank)
    return rooms


# ================================================================ halls
def ladder_up(v, x, z, y1, y2, facing):
    for y in range(y1, y2 + 1):
        v.put(x, y, z, st('ladder', facing=facing))


def pew_rows(R, xs, zs, f='north', role='pew'):
    """Rows of pews over the x range xs for each z in zs, each row left to right facing f. A row that cannot be placed whole is skipped."""
    done = 0
    for z in zs:
        cells = [(x, z) for x in xs]
        if not cells or not all(R.free(c, 1) for c in cells):
            continue
        if not R.commit_ok(cells, access=False):
            continue
        parts = []
        for i, c in enumerate(cells):
            k = 'pew_middle' if len(cells) == 1 else 'pew_left' if i == 0 else 'pew_right' if i == len(cells) - 1 else 'pew_middle'
            parts.append((c, [(0, R.S.f(k, f))]))
        R.put_cells(role, parts, access=False)
        for c in cells:
            R.facing[c] = f
        done += 1
    return done


def sanctuary_piece(R):
    """The faction's holy object for the altar: a pact altar, an iron crucifix or a bone totem."""
    S = R.S
    if S.clan == 1:
        return [(0, n('pact_altar'))]
    if S.clan == 3:
        oath = kit_of(S).first('dawn_oath_altar', f='south') if kit_of(S).family == 'dawn' and has('dawn_oath_altar') else None
        return oath or [(0, prop('iron_crucifix', 'south'))]
    return [(0, prop('bone_totem', 'south'))]


def sun_chancel(v, S, ch, K, cx, cd, yi, h):
    """The Dawn chancel: a sun disc of gold with a glowing heart and eight rays on the wall above the altar, the oath altar in front of it,
    two choir stalls facing each other along the side walls, a candelabra beside each stall and the banners of the order."""
    top = yi + h - 3
    ccy = min(yi + 5, top - 2)                     # the centre of the disc, two blocks below the tie beams
    z = 1
    if ccy - 3 > yi + 1:
        cells = {}
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                d2 = dx * dx + dy * dy
                if d2 <= 1:
                    cells[(dx, dy)] = 'glowstone'
                elif d2 <= 5:
                    cells[(dx, dy)] = 'gold_block'
                elif (abs(dx) in (0, 3) and abs(dy) in (0, 3)) and abs(dx) + abs(dy) == 3:
                    cells[(dx, dy)] = 'gold_block'            # the four long rays
                elif abs(dx) == abs(dy) and abs(dx) == 2:
                    cells[(dx, dy)] = 'chiseled_quartz_block'  # the four short diagonal rays
        for (dx, dy), blk in cells.items():
            X, Y = cx + dx, ccy + dy
            if 1 <= X <= v.w - 2 and base(v.b.get((X, Y, z)) or 'air') in AIR:
                v.put(X, Y, z, blk)
    # choir stalls: two benches facing each other, deep in the chancel
    for x, f in ((2, 'east'), (v.w - 3, 'west')):
        for zz in (2, 3):
            c = (x, zz)
            if zz < cd and ch.free(c, 1) and ch.commit_ok([c], access=False):
                ch.put_cells('stall', [(c, K.bench(f) if K.bench(f) else K.chair(f))], access=False)
        c = (x, 1)
        if ch.free(c, 1) and K.candelabra():
            ch.put_cells('candelabra', [(c, K.candelabra())], access=False)



def hall_chapel(v, S, w, d, h, rank, roles, y0):
    """Nave and chancel: a raised chancel with the altar between candelabras, a lectern, three steps; pews in two blocks with a central aisle
    and a side aisle against each wall; a font and candle racks in the narthex by the door; the faction's shrine pieces along the aisles."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 3, 5)
    cx = w // 2
    yi = y0
    cd = 4 if d >= 20 else 3                       # chancel depth
    v.fill(1, yi, 1, w - 2, yi, cd, S.stone)       # the raised floor
    for x in range(cx - 1, cx + 2):
        v.put(x, yi, cd + 1, stairs(S.stone_s, 'north'))
    ch = Room(v, S, 1, 1, w - 2, cd, yi + 1, 'chapel', rk)
    # the altar stands at the far wall between two candelabras, the lectern in front of the steps
    alt = (cx, 1)
    if ch.free(alt, 1) and ch.wallk.get((alt, 'north')) == 'wall':
        ch.put_cells('altar', [(alt, sanctuary_piece(ch))], access=False)
        for dx in (-2, 2):
            c = (cx + dx, 1)
            if ch.free(c, 1) and K.candelabra():
                ch.put_cells('candelabra', [(c, K.candelabra())], access=False)
    if fam == 'dawn':
        sun_chancel(v, S, ch, K, cx, cd, yi, h)
    lec = (cx, cd)
    if ch.free(lec, 1):
        ch.put_cells('lectern', [(lec, [(0, prop('sun_lectern', 'south'))] if S.clan == 3 and has('sun_lectern') else [(0, st('lectern', facing='south'))])], access=False)
    ch.wall_piece('banner', lambda f: [(0, S.ban(f))], 2, 1, 'any', window=True, access=False, walls=('wall',))
    c = ch.npc_spot(near=(cx, 2))
    if c:
        v.npc(c[0], yi + 1, c[1], S.faction, 'scholar', rank)
    ch.lights('chandelier', 8)
    # the nave
    R = Room(v, S, 1, cd + 2, w - 2, d - 2, yi, 'chapel', rk)
    side = 1
    left, right = (2, cx - 1), (cx + 1, w - 3)
    zs = range(cd + 3, d - 5, 2)
    pew_rows(R, range(left[0], left[1] + 1), zs)
    pew_rows(R, range(right[0], right[1] + 1), zs)
    runner(R, 'z', cx)
    if fam == 'penitent':
        for _ in range(3):
            R.wall_piece('confessional', lambda f: K.first('penitent_confessional', f=f), 1, 2, 'any', gap=4)
        R.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 4, 1, 'any', window=True, gap=3)
        R.wall_piece('statue', lambda f: K.first('penitent_monk_statue', f=f), 2, 2, 'any', gap=5)
        R.wall_piece('censer', lambda f: K.first('penitent_saffron_censer', f=f), 2, 1, 'any', window=True)
        R.wall_piece('kneeler', lambda f: K.first('penitent_kneeler', f=f), 3, 1, 'any', window=True)
    elif fam == 'pale':
        R.wall_piece('niche', lambda f: K.first('pale_reliquary_niche', f=f), 4, 1, 'any', window=True, gap=3)
        R.wall_piece('statue', lambda f: K.first('pale_angel_statue', f=f), 2, 2, 'any', gap=6)
        R.wall_piece('candelabra', lambda f: K.candelabra() or [], 3, 1, 'any', window=True, access=False)
    elif fam == 'dawn':
        R.wall_piece('font', lambda f: [(0, prop('holy_water_font', f))], 1, 1, 'any', window=True, near=(cx - 3, d - 2))
        R.wall_piece('armour', lambda f: K.first('dawn_armour_stand', f=f), 2, 2, 'any', gap=5)
        R.wall_piece('rack', lambda f: K.first('dawn_rifle_rack', f=f), 2, 1, 'any', window=False)
        R.wall_piece('candle', lambda f: K.candelabra() or [], 3, 1, 'any', window=True, access=False)
    elif fam in ('frost', 'bjorn', 'ashen'):
        R.wall_piece('totem', lambda f: K.first('frost_totem_pole', f=f), 2, 2, 'any', gap=5)
        R.wall_piece('brazier', lambda f: [(0, st(S.brazier, lit='true'))] if getattr(S, 'brazier', None) else [], 2, 1, 'any', window=True, access=False)
        R.wall_piece('pelts', lambda f: K.first('frost_pelt_rack', f=f), 2, 1, 'any', window=True)
    else:
        R.wall_piece('statue', lambda f: K.first('vesper_weeping_statue', f=f), 2, 2, 'any', gap=5)
        R.wall_piece('candelabra', lambda f: K.candelabra() or [], 3, 1, 'any', window=True, access=False)
        R.wall_piece('bench', lambda f: K.bench(f), 2, 1, 'mid', window=True)
    R.wall_piece('bench', lambda f: K.bench(f), 2, 1, 'mid', window=True, near=(cx, d - 2))
    R.lights('chandelier', 7)
    R.sconces(4)
    for i, role in enumerate(roles):
        c = R.npc_spot(near=(2 + i * 2, d - 3))
        if c:
            v.npc(c[0], yi, c[1], S.faction, role, rank - 1)
    return [ch, R]


def hall_opera(v, S, w, d, h, rank, roles, y0):
    """Opera house: a stage one step high with wing curtains, a valance and an orchestra; stalls in two blocks with side aisles; two side
    galleries with a ladder each, armchairs along the wall and a rail on the nave side."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 3, 5)
    cx = w // 2
    yi = y0
    sd = 5                                          # stage rows 1..5
    v.fill(1, yi, 1, w - 2, yi, sd, S.planks)       # stage floor, one step above the hall
    for x in range(cx - 2, cx + 3):
        v.put(x, yi, sd + 1, stairs(S.wood, 'north'))
    for x in (1, 2, w - 3, w - 2):
        v.put(x, yi + 1, sd, S.f('curtain', 'south'))
        v.put(x, yi + 2, sd, S.f('curtain', 'south'))
    for x in range(1, w - 1):
        v.put(x, yi + 5, sd, S.f('valance', 'south'))
    # galleries over the side aisles, a ladder each
    gz1, gz2 = sd + 3, d - 3
    for x in (1, 2, 3, w - 4, w - 3, w - 2):
        for z in range(gz1, gz2 + 1):
            v.put(x, yi + 5, z, S.floor)
    for x in (3, w - 4):
        for z in range(gz1, gz2 + 1):
            v.put(x, yi + 6, z, S.rail)
    lw, le = (1, gz2), (w - 2, gz2)
    ladder_up(v, 1, gz2, yi, yi + 5, 'east')
    ladder_up(v, w - 2, gz2, yi, yi + 5, 'west')
    # the stage
    st_ = Room(v, S, 1, 1, w - 2, sd, yi + 1, 'stage', rk)
    inst = K.first('vesper_harpsichord', f='south') if has('vesper_harpsichord') and fam in ('vesper', 'thorn', 'pale', 'cinder') else None
    if inst:
        pc = (cx, 2)
        if st_.free(pc, 1):
            st_.put_cells('instrument', [(pc, K.first('vesper_harpsichord', f='south'))], access=False)
    else:
        pc = (cx, 2)
        if st_.free(pc, 1):
            st_.put_cells('instrument', [(pc, [(0, 'note_block')])], access=False)
    for dx in (-3, 3):
        c = (cx + dx, 3)
        if st_.free(c, 1) and K.candelabra():
            st_.put_cells('candelabra', [(c, K.candelabra())], access=False)
    c = st_.npc_spot(near=(cx, 4))
    if c:
        v.npc(c[0], yi + 1, c[1], S.faction, 'scholar', rank)
    st_.lights('chandelier', 8)
    # stalls
    R = Room(v, S, 1, sd + 2, w - 2, d - 2, yi, 'stalls', rk)
    pew_rows(R, range(5, cx), range(sd + 4, d - 4, 2))
    pew_rows(R, range(cx + 1, w - 5), range(sd + 4, d - 4, 2))
    runner(R, 'z', cx)
    R.wall_piece('bench', lambda f: K.bench(f), 4, 1, 'any', window=True, gap=3)
    R.wall_piece('plant', lambda f: [(0, 'potted_fern')], 2, 1, 'any', window=True, access=False)
    if fam in ('vesper', 'thorn', 'pale', 'cinder'):
        R.wall_piece('clock', lambda f: K.clock(f), 1, 2, 'corner')
    R.lights('chandelier', 7)
    R.sconces(4)
    # galleries
    out = [st_, R]
    for x1, x2, lad in ((1, 2, lw), (w - 3, w - 2, le)):
        G_ = Room(v, S, x1, gz1, x2, gz2, yi + 6, 'gallery', rk)
        arrive(G_, ((lad[0], lad[1]), 'east' if lad[0] == 1 else 'west'))
        wall_deco(G_, 'banner', lambda f: [(0, S.ban(f))], 2, 1, 4)
        # seats along the wall, facing the stage across the rail
        cells = [c for c in G_.cells if G_.wallk.get((c, 'west' if x1 == 1 else 'east')) == 'wall' and G_.free(c, 1) and c not in G_.hard]
        cells.sort(key=lambda c: c[1])
        last = -9
        for c in cells:
            if c[1] < last + 2:
                continue
            f = 'east' if x1 == 1 else 'west'
            if G_.commit_ok([c], access=False):
                G_.put_cells('seat', [(c, K.armchair(f))], access=False)
                last = c[1]
        G_.light('pendant')
        out.append(G_)
    for i, role in enumerate(roles):
        c = R.npc_spot(near=(cx - 2 + i * 2, d - 3))
        if c:
            v.npc(c[0], yi, c[1], S.faction, role, rank - 1)
    return out


def hall_refectory(v, S, w, d, h, rank, roles, y0):
    """The refectory of a monastic order: a pulpit on a step at the north wall between two candelabras, two long tables with benches either
    side of the central aisle, a kitchen in the south-west corner (stove, cauldron, work table, pantry, sacks) and the cook's table, a chest
    of the order's stores, lectern-lit sconces on the walls."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 2, 4)
    cx = w // 2
    yi = y0
    v.fill(1, yi, 1, w - 2, yi, 2, S.stone)
    for x in range(cx - 1, cx + 2):
        v.put(x, yi, 3, stairs(S.stone_s, 'north'))
    da = Room(v, S, 1, 1, w - 2, 2, yi + 1, 'pulpit', rk)
    pul = (cx, 1)
    if da.free(pul, 1):
        da.put_cells('pulpit', [(pul, K.first('penitent_chained_lectern', f='south') if has('penitent_chained_lectern') and fam == 'penitent' else [(0, st('lectern', facing='south'))])], access=False)
    for dx in (-2, 2):
        c = (cx + dx, 1)
        if da.free(c, 1) and K.candelabra():
            da.put_cells('candelabra', [(c, K.candelabra())], access=False)
    da.wall_piece('banner', lambda f: [(0, S.ban(f))], 2, 1, 'any', window=True, access=False, walls=('wall',))
    da.lights('chandelier', 8)
    R = Room(v, S, 1, 4, w - 2, d - 2, yi, 'refectory', rk, loot='house_' + S.id)
    # the kitchen first, in the corner away from the door (the door is on the middle of the south wall)
    kx2 = max(2, cx - 3)
    K_ = Room(v, S, 1, d - 7, kx2, d - 2, yi, 'kitchen', rk, loot='house_' + S.id)
    PROGRAMS['kitchen'](K_)
    for side in (-1, 1):
        ax = cx + side * 3
        cells = [(ax, z) for z in range(R.z1 + 1, d - 8 if side < 0 else R.z2 - 1)]
        ok = [c for c in cells if R.free(c, 1)]
        if len(ok) >= 3 and R.commit_ok(ok, access=False):
            R.put_cells('table', [(c, [(0, K.table_state('north'))]) for c in ok], access=False)
            for i, c in enumerate(ok):
                if i % 3 == 1:
                    _topper(R, c, 'candle')
            for c in ok:
                for sx, f in ((-1, 'east'), (1, 'west')):
                    cc = (c[0] + sx, c[1])
                    if R.free(cc, 1) and R.commit_ok([cc], access=False):
                        R.put_cells('bench', [(cc, K.bench(f))], access=False)
    runner(R, 'z', cx)
    if fam == 'penitent':
        R.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 3, 1, 'any', window=True, gap=3)
        R.wall_piece('statue', lambda f: K.first('penitent_monk_statue', f=f), 2, 2, 'any', gap=6)
    R.wall_piece('bench', lambda f: K.bench(f), 2, 1, 'any', window=True)
    R.lights('chandelier', 6)
    R.sconces(4)
    for i, role in enumerate(roles):
        c = R.npc_spot(near=(2 + i * 2, d - 3))
        if c:
            v.npc(c[0], yi, c[1], S.faction, role, rank - 1)
    return [da, R, K_]



def hall_moot(v, S, w, d, h, kind, rank, roles, y0, hearths=True):
    """Moot or guild hall: a dais with the high seat between banners at the far end, two long tables with benches either side of the central
    aisle, a hearth on each long wall, benches and trophies between the windows; the guild adds bounty boards and counters."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 3, 5)
    cx = w // 2
    yi = y0
    dd = 3
    v.fill(1, yi, 1, w - 2, yi, dd, S.planks)
    for x in range(cx - 1, cx + 2):
        v.put(x, yi, dd + 1, stairs(S.wood, 'north'))
    da = Room(v, S, 1, 1, w - 2, dd, yi + 1, 'dais', rk)
    seat = (cx, 1)
    if da.free(seat, 1):
        st_ = [(0, prop('velvet_throne', 'south'))] if S.clan == 1 and has('velvet_throne') else K.armchair('south')
        da.put_cells('seat', [(seat, st_)], access=False)
        da.facing[seat] = 'south'
    for dx in (-2, 2):
        c = (cx + dx, 1)
        if da.free(c, 1):
            da.put_cells('banner', [(c, [(0, S.ban('south'))])], access=False)
    if fam in ('frost', 'ashen', 'bjorn'):
        for dx in (-1, 1):
            c = (cx + dx, 1)
            if da.free(c, 1):
                da.put_cells('totem', [(c, [(0, prop('bone_totem', 'south'))])], access=False)
        for dx in (-3, 3):
            c = (cx + dx, 2)
            if da.free(c, 1):
                da.put_cells('drum', [(c, [(0, prop('hide_drum', 'south'))])], access=False)
    for tb in ('treasury',):
        for x in (1, w - 2):
            c = (x, 2)
            if da.free(c, 1) and da.wallk.get((c, 'west' if x == 1 else 'east')) == 'wall' and da.commit_ok([c], access=True):
                da.put_cells('treasury', [(c, [(0, 'chest|facing=south,type=single')])], access=True)
                v.loot(c[0], yi + 1, c[1], 'treasury_' + S.id, 'south')
    c = da.npc_spot(near=(cx, dd))
    if c:
        v.npc(c[0], yi + 1, c[1], S.faction, 'noble', rank)
    da.lights('chandelier', 8)
    # the hall
    R = Room(v, S, 1, dd + 2, w - 2, d - 2, yi, kind, rk)
    # hearths in the middle of both long walls
    if hearths:
        R.hearth_only = ('west',)
        hearth(R, big=True)
        R.hearth_only = ('east',)
        hearth(R, big=True)
    long_z = R.z2 - R.z1 - 3
    for side in (-1, 1):
        ax = cx + side * 3
        cells = [(ax, z) for z in range(R.z1 + 2, R.z2 - 2)]
        ok = [c for c in cells if R.free(c, 1)]
        if len(ok) >= 3 and R.commit_ok(ok, access=False):
            tb = K.table_state('north') if kind != 'guild' else K.table_state('north')
            R.put_cells('table', [(c, [(0, tb)]) for c in ok], access=False)
            for i, c in enumerate(ok):
                if i % 3 == 1:
                    _topper(R, c, 'candle')
            for c in ok:
                for sx, f in ((-1, 'east'), (1, 'west')):
                    cc = (c[0] + sx, c[1])
                    if R.free(cc, 1) and R.commit_ok([cc], access=False):
                        R.put_cells('bench', [(cc, K.bench(f) if (c[1] + side) % 2 else K.chair(f))], access=False)
    if fam == 'bjorn' and kind != 'guild':
        # the mead hall: a long fire pit down the middle between the two tables (a campfire every third cell on a stone bed), mead barrels on
        # the long walls, and the skald's bench at the end of the dais
        for i, z in enumerate(range(R.z1 + 2, R.z2 - 1)):
            c = (cx, z)
            if R.free(c, 1) and R.commit_ok([c], access=False):
                R.put_cells('firepit', [(c, [(0, st('campfire', lit=True, signal_fire=False) if i % 3 == 1 else slab('stone_brick', 'bottom'))])], access=False)
        for sd in ('west', 'east'):
            R.wall_run('mead', lambda f: [(0, st('barrel', facing='up'))], 3, 1, window=True, min_len=2, align=(sd,))
        for dx in (-5, 5):
            c = (cx + dx, 2)
            if da.free(c, 1):
                da.put_cells('skald', [(c, K.armchair('south') if dx < 0 else K.bench('south'))], access=False)
                da.facing[c] = 'south'
        c = (cx - 4, 1) if da.free((cx - 4, 1), 1) else None
        if c and has('bjorn_votives'):
            da.put_cells('votives', [(c, [(0, prop('bjorn_votives', 'south'))])], access=False)
    else:
        runner(R, 'z', cx)
    if kind == 'guild':
        for x in (1, w - 2):
            R.wall_piece('board', lambda f: [(0, n('bounty_board'))], 1, 1, 'mid', window=False, access=True)
        R.wall_run('counter', [lambda f: K.desk(f), lambda f: [(0, st('barrel', facing='up'))]], 4, 1, window=True, min_len=2)
        R.wall_piece('shelf', lambda f: K.bookcase(f), 2, 2, 'any', window=False)
    else:
        R.wall_piece('weapons', lambda f: [(0, prop('weapon_rack', f))], 2, 1, 'any', window=False)
    wall_deco(R, 'trophy', lambda f: [(0, prop(R.r.choice(['wolf_skull_trophy', 'hunting_spoils', 'weapon_rack']), f))] if fam in ('frost', 'ashen', 'bjorn') else [(0, S.ban(f))],
              4, 2, 4)
    R.wall_piece('bench', lambda f: K.bench(f), 2, 1, 'any', window=True)
    R.lights('chandelier', 6)
    R.sconces(4)
    for i, role in enumerate(roles):
        c = R.npc_spot(near=(2 + i * 2, d - 3))
        if c:
            v.npc(c[0], yi, c[1], S.faction, role, rank - 1)
    return [da, R]


def hall_salon(v, S, w, d, h, rank, roles, y0):
    """Salon: a low stage with the host's armchair at the far end, a bar along one wall with stools, table groups with armchairs round candles,
    an instrument, shelves and a chandelier; the middle of the hall stays open for the door."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 3, 5)
    cx = w // 2
    yi = y0
    dd = 3
    v.fill(1, yi, 1, w - 2, yi, dd, S.planks)
    for x in range(cx - 1, cx + 2):
        v.put(x, yi, dd + 1, stairs(S.wood, 'north'))
    da = Room(v, S, 1, 1, w - 2, dd, yi + 1, 'dais', rk)
    seat = (cx, 1)
    if da.free(seat, 1):
        da.put_cells('seat', [(seat, [(0, prop('velvet_throne', 'south'))] if S.clan == 1 and has('velvet_throne') else K.armchair('south'))], access=False)
    for dx in (-2, 2):
        c = (cx + dx, 1)
        if da.free(c, 1):
            da.put_cells('banner', [(c, [(0, S.ban('south'))])], access=False)
    for x in (cx - 3, cx + 3):
        c = (x, 2)
        if da.free(c, 1) and K.candelabra():
            da.put_cells('candelabra', [(c, K.candelabra())], access=False)
    c = da.npc_spot(near=(cx, 3))
    if c:
        v.npc(c[0], yi + 1, c[1], S.faction, 'noble', rank)
    da.lights('pendant', 8)
    R = Room(v, S, 1, dd + 2, w - 2, d - 2, yi, 'salon', rk)
    R.hearth_only = ('west',) if R.r.random() < .5 else ('east',)
    hearth(R, big=True)
    # the bar: a counter run along one long wall with stools in front, bottles behind
    bar = R.wall_run('bar', [lambda f: K.desk(f), lambda f: [(0, st('barrel', facing='up'))]], 7, 1, window=True, min_len=3)
    if bar:
        d0 = R.facing[bar[0]]
        for c in bar:
            f = R.facing[c]
            s_ = R.step(c, f)
            if R.free(s_, 1) and R.commit_ok([s_], access=False) and (c[0] + c[1]) % 2 == 0:
                R.put_cells('stool', [(s_, K.stool(OPP[f]))], access=False)
    # table groups
    mx, mz = (R.x1 + R.x2) / 2, (R.z1 + R.z2) / 2
    for dx, dz in ((-4, -3), (4, -3), (-4, 3), (4, 3), (0, 0)) if R.big() else ((0, 0),):
        R.table_set('table', 1, 2, near=(mx + dx, mz + dz), ends=False, top=candle('red' if S.clan == 1 else '', 3, True), chair=K.armchair)
    if fam == 'vesper' and has('vesper_upright_piano'):
        R.wall_piece('piano', lambda f: K.first('vesper_upright_piano', f=f), 1, 1, 'any', window=True)
    elif has('vesper_gramophone') and fam in ('vesper', 'thorn', 'pale', 'cinder'):
        R.wall_piece('gramophone', lambda f: K.first('vesper_gramophone', f=f), 1, 1, 'any', window=True)
    else:
        R.wall_piece('drum', lambda f: [(0, prop('hide_drum', f))] if has('hide_drum') else [], 1, 1, 'any', window=True)
    R.wall_piece('jukebox', lambda f: [(0, 'jukebox')], 1, 1, 'any', window=True, access=False)
    if fam in ('vesper', 'thorn'):                 # the tea salon: low tea tables with their own cups between the armchair groups
        for _ in range(2):
            R.free_piece('tea', lambda f: K.tea(f), near=(mx, mz), depth=1)
    R.wall_run('shelf', lambda f: K.bookcase(f), 3, 2, window=False, min_len=2)
    R.rug(5, 3)
    R.lights('chandelier', 6)
    R.sconces(4)
    for i, role in enumerate(roles):
        c = R.npc_spot(near=(2 + i * 2, d - 3))
        if c:
            v.npc(c[0], yi, c[1], S.faction, role, rank - 1)
    return [da, R]


def hall_interior(v, S, w, d, h, kind, rank, roles, y0):
    """Dispatch on the hall kind (chapel, opera, moot, guild, salon)."""
    fn = {'chapel': hall_chapel, 'opera': hall_opera, 'salon': hall_salon, 'refectory': hall_refectory}.get(kind)
    if fn:
        return fn(v, S, w, d, h, rank, roles, y0)
    return hall_moot(v, S, w, d, h, kind, rank, roles, y0)


# ================================================================ trades in halls and longhouses
def trade(R, role, rank):
    """A trade corner in a hall: the wares of the trade on the walls, a working table, the stock chest, the keeper."""
    S, K, r = R.S, R.kit, R.r
    table = FU.SHOP_TABLE[role] + '_' + S.id
    R.chest(table, barrel=(role in ('merchant', 'alchemist')))
    if role == 'merchant':
        R.wall_run('wares', lambda f: [(0, S.f('wares', f))], 4, 1, window=True, min_len=2)
        R.wall_run('stock', [lambda f: [(0, st('barrel', facing='up'))], lambda f: K.crate(f) or K.barrel(), lambda f: K.sacks(f) or K.barrel()], 3, 1, window=True, min_len=1)
        R.wall_piece('trunk', lambda f: K.trunk(f), 1, 1, 'any', window=True)
    elif role == 'smith':
        R.wall_run('forge', [lambda f: [(0, st('blast_furnace', facing=f, lit=True))], lambda f: [(0, 'lava_cauldron')], lambda f: [(0, 'smithing_table')]], 3, 1, window=False, min_len=3)
        R.free_piece('anvil', lambda f: [(0, st('anvil', facing=r.choice(['east', 'west'])))], depth=0)
        R.wall_piece('grindstone', lambda f: [(0, st('grindstone', face='floor', facing=f))], 1, 1, 'any', window=True)
        R.wall_piece('water', lambda f: [(0, 'water_cauldron|level=3')], 1, 1, 'any', window=True)
        wall_deco(R, 'rack', lambda f: [(0, prop('weapon_rack', f))], 3, 2, 3)
    elif role == 'alchemist':
        bench = {1: n('hemomancy_table'), 2: n('druids_cauldron'), 3: prop('holy_water_font', 'south')}[S.clan]
        R.wall_run('brew', [lambda f: [(0, 'brewing_stand')], lambda f: [(0, bench)], lambda f: [(0, 'water_cauldron|level=3')], lambda f: [(0, n('alchemists_bench'))]], 4, 1, window=True, min_len=3)
        R.wall_piece('pots', lambda f: [(0, 'flower_pot')], 2, 1, 'any', window=True, access=False)
    elif role == 'scholar':
        R.wall_run('books', lambda f: K.bookcase(f), 4, 2, window=False, min_len=2)
        R.wall_piece('lectern', lambda f: [(0, st('lectern', facing=f))], 1, 1, 'any', window=True)
        R.wall_piece('runes', lambda f: [(0, n('runeforge'))], 1, 1, 'any', window=True)
        R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'any', window=True)
    if role in ('scholar', 'alchemist', 'merchant') and R.z2 - R.z1 >= 3:
        R.table_set('worktable', 2, 2, ends=False, top=candle('', 2, True))
    c = R.npc_spot()
    if c:
        R.v.npc(c[0], R.y, c[1], S.faction, role, rank)


# ================================================================ longhouses
def longhouse_interior(v, S, w, d, G, wh, moot, rank, role, bj=False, beds=True, table='house'):
    """Inside a log longhouse whose walls, roof and long central hearth are built. The hearth strip down the middle stays open; along the walls
    run benches, between the windows hang the weapons and trophies; the sleeping end has bunks with screens between them and footlockers; the
    door end keeps the stores; a table and a stew pot stand by the fire. A moot hall has a dais with the high seat instead of beds."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 1, 4)
    cx = w // 2
    y = G + 1
    if moot:
        return hall_moot(v, S, w, d, wh, 'moot', rank, (), y, hearths=False)
    R = Room(v, S, 1, 1, w - 2, d - 2, y, 'longhouse', rk, loot=table + '_' + S.id)
    if role:
        # the north end is the workshop or shop, the family sleeps along the south side
        sub = Room(v, S, 1, 1, w - 2, 5, y, 'trade', rk)
        trade(sub, role, rank)
        sub.lights('pendant', 8)
    else:
        if beds:
            screen = (lambda f: K.first(S.deco + '_screen', f=f)) if has(S.deco + '_screen') else None
            bunks(R, 2, True, walls=('north',), gap_piece=screen, limit=7 if w >= 9 else 4)
    # benches along the long walls, the weapon wall, the stores by the door
    R.wall_run('bench', lambda f: K.bench(f), 7, 1, window=True, min_len=3, align=('west',))
    R.wall_run('bench2', lambda f: K.bench(f), 7, 1, window=True, min_len=3, align=('east',))
    rackset = ['weapon_rack', 'wolf_skull_trophy', 'hunting_spoils']
    wall_deco(R, 'weapons', lambda f: [(0, prop(R.r.choice(rackset), f))], 6, 2, 3)
    if has('frost_pelt_rack'):
        R.wall_piece('pelts', lambda f: K.first('ashen_pelt_rack' if fam == 'ashen' else 'frost_pelt_rack', f=f), 2, 1, 'any', window=True, near=(cx, 2))
    zc = d // 2
    R.table_set('table', 2, 4, near=(cx - 3, zc + 2), axis='z', top=candle('', 3, True), chair=K.stool)
    stew = K.first('frost_stew_cauldron', f='south') if has('frost_stew_cauldron') else None
    if stew:
        R.free_piece('stew', lambda f: K.first('frost_stew_cauldron', f=f), near=(cx + 2, zc), depth=0)
    R.wall_piece('drying', lambda f: K.first('frost_drying_rack', f=f), 1, 1, 'any', window=True, near=(1, d - 3)) if has('frost_drying_rack') else None
    for pick in ('barrel', 'crate', 'sacks', 'barrel', 'trunk'):
        mk = {'barrel': lambda f: K.barrel(), 'crate': lambda f: K.crate(f) or K.barrel(), 'sacks': lambda f: K.sacks(f) or K.barrel(), 'trunk': lambda f: K.trunk(f) or K.barrel()}[pick]
        R.wall_piece(pick, mk, 1, 1, 'any', window=True, near=(cx, d - 2))
    R.chest(table + '_' + S.id, near=(1, 2))
    R.sconces(4)
    return R


# ================================================================ forges
def forge_interior(v, S, x1, z1, x2, z2, y, rank, role=None, hearth_front=None, big=False):
    """A smithy: an anvil standing free in front of the hearth with the quench trough beside it, the work run along a wall (smithing table,
    blast furnace, grindstone), coal and tools against the walls, racks of weapons on the wall, a bench, the armoury chest; the smith."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 1, 4)
    R = Room(v, S, x1, z1, x2, z2, y, 'forge', rk, loot='armoury_' + S.id)
    r = R.r
    R.chest('armoury_' + S.id)
    near = hearth_front or (R.x1 + 2, R.z1 + 3)
    a = R.free_piece('anvil', lambda f: [(0, st('anvil', facing=r.choice(['east', 'west'])))], near=near, depth=0)
    if a:
        # the quench trough beside the anvil
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (a[0] + dx, a[1] + dz)
            if R.free(c, 1) and R.commit_ok([c], access=False):
                R.put_cells('quench', [(c, [(0, 'water_cauldron|level=3')])], access=False)
                break
    R.wall_run('workbench', [lambda f: [(0, 'smithing_table')], lambda f: [(0, st('blast_furnace', facing=f, lit=True))], lambda f: [(0, st('grindstone', face='floor', facing=f))]],
               3, 1, window=False, min_len=2)
    if fam == 'cinder':
        R.wall_piece('coal', lambda f: K.first('cinder_coal_bin', f=f), 2, 1, 'any', window=True)
        R.wall_piece('ingots', lambda f: K.first('cinder_ingot_rack', f=f), 2, 1, 'any', window=True)
        R.wall_piece('tools', lambda f: K.first('cinder_tool_wall', f=f), 2, 1, 'any', window=False)
        R.wall_piece('bellows', lambda f: K.first('cinder_bellows', f=f), 1, 1, 'any', window=True)
    else:
        R.wall_piece('coal', lambda f: [(0, 'coal_block')], 2, 1, 'any', window=True, access=False)
        R.wall_piece('barrel', lambda f: K.barrel(), 1, 1, 'any', window=True)
    wall_deco(R, 'racks', lambda f: [(0, prop('weapon_rack', f))], 4 if big else 2, 2, 3)
    if fam == 'dawn':
        R.wall_piece('bench', lambda f: K.first('dawn_gunsmith_bench', f=f) or K.bench(f), 1, 1, 'any', window=True)
    R.wall_piece('bench', lambda f: K.bench(f), 1, 1, 'any', window=True)
    R.sconces(2)
    c = R.npc_spot(near=a)
    if c:
        v.npc(c[0], y, c[1], S.faction, role or 'smith', rank)
    return R


def foundry_interior(v, S, w, d, y0, rank):
    """The Cinder foundry floor: a foreman's desk with a ledger by the door, coal bins, ingot racks, tool walls and barrels along the side walls,
    racks and the armoury chests; the crucible stations and the lava channel are built, the aisles beside the channel stay open."""
    K = kit_of(S)
    rk = rank_of(S, rank, 2, 4)
    R = Room(v, S, 1, 1, w - 2, d - 2, y0, 'foundry', rk, loot='armoury_' + S.id)
    cx = w // 2
    for _ in range(2):
        R.chest('armoury_' + S.id)
    dk = R.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'any', window=True, front=2, near=(2, d - 3))
    if dk:
        c = dk[0]
        cc = R.step(c, R.facing[c])
        if R.free(cc, 1) and R.commit_ok([cc], access=False):
            R.put_cells('chair', [(cc, K.chair(OPP[R.facing[c]]))], access=False)
        _topper(R, c, 'candle')
    R.wall_piece('lectern', lambda f: [(0, st('lectern', facing=f))], 1, 1, 'any', window=True, near=(2, d - 3))
    for role_, name, nn in (('coal', 'cinder_coal_bin', 4), ('ingots', 'cinder_ingot_rack', 4), ('tools', 'cinder_tool_wall', 3), ('bellows', 'cinder_bellows', 2), ('anvilstand', 'cinder_anvil_stand', 2)):
        if has(name):
            R.wall_piece(role_, lambda f, name=name: K.first(name, f=f), nn, 1, 'any', window=False if role_ == 'tools' else True, gap=3)
    wall_deco(R, 'racks', lambda f: [(0, prop('weapon_rack', f))], 6, 2, 4)
    R.wall_piece('barrel', lambda f: K.barrel(), 4, 1, 'any', window=True)
    R.wall_piece('water', lambda f: [(0, 'water_cauldron|level=3')], 2, 1, 'any', window=True)
    R.wall_piece('bench', lambda f: K.bench(f), 4, 1, 'mid', window=True)
    R.sconces(4)
    return R


# ================================================================ tents
def tent_interior(v, S, w, d, G, role, rank, chief):
    """Inside a hide tent: bedrolls along both low sides with their heads to the cloth, the aisle down the middle kept open between the two
    entrances, a brazier and a table with stools, trunks and spoils; a chief's tent has the high seat between totems and the treasury."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 1, 3)
    cx = w // 2
    y = G + 1
    R = Room(v, S, 1, 1, w - 2, d - 2, y, 'tent', rk, loot=('treasury_' if chief else 'house_') + S.id)
    R.hard.clear()
    R.soft.clear()
    R.sources = [(cx, 1), (cx, d - 2)]
    R.exits = []
    for z in range(1, d - 1):
        R.hard.add((cx, z))
    kind, val = bed_kind(R)
    if chief:
        seat = (cx, 1)
        if R.free(seat, 2):
            R.put_cells('throne', [(seat, K.armchair('south'))], access=False)
            for dx in (-1, 1):
                c = (cx + dx, 1)
                if R.free(c, 1):
                    R.put_cells('totem', [(c, [(0, prop('bone_totem', 'south'))])], access=False)
    # bedrolls: heads to the cloth on both sides
    for x, d_ in ((1, 'west'), (w - 2, 'east')):
        for z in range(2 if chief else 1, d - 1, 2):
            put_bed(R, (x, z), d_, kind, val)
    # a brazier in the middle, a table with stools beside it for a trade tent or the chief's council
    bz = (cx, d // 2 + (1 if chief else 0))
    if R.free(bz, 1) or True:
        R.v.put(bz[0], y, bz[1], st(S.brazier, lit='true'))
        R.used[bz] = 'brazier'
        R.hard.discard(bz)
    if role or chief:
        R.table_set('table', 2, 4, near=(cx + 2, d // 2 + 2), axis='z', top=candle('', 3, True), chair=K.stool)
    R.wall_piece('trunk', lambda f: K.trunk(f), 1, 1, 'any', window=True, access=False)
    for c in [(x, z) for x in (2, w - 3) for z in range(1, d - 1)]:
        if R.free(c, 1) and R.r.random() < .12:
            R.put_cells('spoils', [(c, [(0, prop('hunting_spoils', 'east' if c[0] < cx else 'west'))])], access=False)
            break
    for x in (2, w - 3):
        c = (x, d - 2)
        if R.free(c, 1) and has('hide_drum') and R.r.random() < .5:
            R.put_cells('drum', [(c, [(0, prop('hide_drum', 'north'))])], access=False)
    if chief:
        for x in (2, w - 3):
            c = (x, 2)
            if R.free(c, 1) and R.commit_ok([c], access=True):
                R.put_cells('treasury', [(c, [(0, 'chest|facing=' + ('east' if x == 2 else 'west') + ',type=single')])], access=True)
                v.loot(c[0], y, c[1], 'treasury_' + S.id, 'east' if x == 2 else 'west')
                break
    else:
        R.chest(('house_' if not role else FU.SHOP_TABLE.get(role, 'house') + '_') + S.id)
    c = R.npc_spot(near=(cx + 1, d - 3))
    if c and (role or chief):
        v.npc(c[0], y, c[1], S.faction, 'noble' if chief else role, rank)
    # light: the brazier lights the tent; a lantern on the table or a post when the room is big
    return R


# ================================================================ cloister
def cloister_interior(t, S, x1, z1, x2, z2, rank):
    """Monks' cells in the upper ring (a balustrade on the court side, single cots against the outer wall with a candle and a chest between,
    the scriptorium and the library on the south side), and in the walks below benches, candle racks, shrines and statues between the
    arches. The ladder in the north-west corner arrives in the north cells."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 2, 4)
    G = t.G
    ix1, iz1, ix2, iz2 = x1 + 4, z1 + 4, x2 - 4, z2 - 4
    # balustrade on the court side of the upper ring
    for x in range(ix1 - 1, ix2 + 2):
        for z in (iz1 - 1, iz2 + 1):
            t.put(x, G + 6, z, S.rail)
    for z in range(iz1 - 1, iz2 + 2):
        for x in (ix1 - 1, ix2 + 1):
            t.put(x, G + 6, z, S.rail)
    # ring strips, 2 deep beside the outer wall (the third row is the balustrade)
    strips = [('n', x1 + 1, z1 + 1, x2 - 1, z1 + 2), ('s', x1 + 1, z2 - 2, x2 - 1, z2 - 1), ('w', x1 + 1, z1 + 3, x1 + 2, z2 - 3), ('e', x2 - 2, z1 + 3, x2 - 1, z2 - 3)]
    rooms = {}
    for name, a, b, c, d_ in strips:
        rooms[name] = Room(t, S, a, b, c, d_, G + 6, 'cells', rk, loot='library_' + S.id)
    arrive(rooms['n'], ((x1 + 1, z1 + 1), 'south'))
    for name in ('n', 'w', 'e'):
        R = rooms[name]
        outward = {'n': 'north', 'w': 'west', 'e': 'east'}[name]
        kind, val = bed_kind(R)
        last = -9
        for c in wall_line(R, outward, ('wall', 'window')):
            along = c[0] if name == 'n' else c[1]
            if along < last + 2:
                continue
            if kind == 'one':
                cells = put_bed(R, c, outward, kind, val)
            else:
                cells = put_bed(R, c, outward, kind, val) if False else None
                # a bed along the wall: head at c, foot beside it
                f = LEFT[outward] if name == 'n' else RIGHT[outward]
                foot = R.step(c, f)
                if R.free(c, 1) and R.free(foot, 1) and R.commit_ok([c, foot], access=True):
                    R.put_cells('bed', [(foot, [(0, f'{val}_bed|facing={f},part=foot')]), (c, [(0, f'{val}_bed|facing={f},part=head')])])
                    cells = [c, foot]
            if cells:
                last = along + (1 if len(cells) > 1 else 0)
                nxt = R.step(cells[-1], LEFT[outward] if name == 'n' else RIGHT[outward])
                if R.free(nxt, 1) and R.commit_ok([nxt], access=False):
                    R.put_cells('candle', [(nxt, K.trunk(OPP[outward]) or K.barrel())], access=False)
                    _topper(R, nxt, 'candle')
        wall_deco(R, 'banner', lambda f: [(0, S.ban(f))], 2, 2, 5)
        R.sconces(1)
    # the scriptorium and the library along the south side
    Rs = rooms['s']
    Rs.wall_run('books', lambda f: K.bookcase(f), 6, 2, window=False, min_len=2)
    for x in range(x1 + 3, x2 - 2, 4):
        c = (x, z2 - 1)
        if Rs.free(c, 1) and Rs.commit_ok([c], access=True):
            Rs.put_cells('desk', [(c, K.first('penitent_scriptorium_desk', f='north') if has('penitent_scriptorium_desk') and fam == 'penitent' else K.desk('north'))], access=True)
            Rs.facing[c] = 'north'
            _topper(Rs, c, 'candle')
            cc = (x, z2 - 2)
            if Rs.free(cc, 1) and Rs.commit_ok([cc], access=False):
                Rs.put_cells('chair', [(cc, K.chair('south'))], access=False)
    Rs.chest('library_' + S.id)
    Rs.wall_piece('lectern', lambda f: K.first('penitent_chained_lectern', f=f) if fam == 'penitent' else [(0, st('lectern', facing=f))], 1, 1, 'any', window=True)
    c = Rs.npc_spot(near=((x1 + x2) // 2, z2 - 2))
    if c:
        t.npc(c[0], G + 6, c[1], S.faction, 'scholar', rank)
    Rs.lights('pendant', 8)
    for name in ('n', 'w', 'e'):
        rooms[name].lights('pendant', 8)
    # the walks below: along the outer wall
    walks = [('n', x1 + 1, z1 + 1, x2 - 1, z1 + 2), ('s', x1 + 1, z2 - 2, x2 - 1, z2 - 1), ('w', x1 + 1, z1 + 3, x1 + 2, z2 - 3), ('e', x2 - 2, z1 + 3, x2 - 1, z2 - 3)]
    for name, a, b, c, d_ in walks:
        W = Room(t, S, a, b, c, d_, G + 1, 'walk', rk)
        outward = {'n': 'north', 's': 'south', 'w': 'west', 'e': 'east'}[name]
        if fam == 'penitent':
            W.wall_piece('statue', lambda f: K.first('penitent_monk_statue', f=f), 2, 2, 'any', gap=6)
            W.wall_piece('candles', lambda f: K.first('penitent_candle_rack', f=f), 2, 1, 'any', window=True, gap=4)
            W.wall_piece('kneeler', lambda f: K.first('penitent_kneeler', f=f), 2, 1, 'any', window=True)
        W.wall_piece('bench', lambda f: K.bench(f), 3, 1, 'any', window=True, gap=4)
        W.wall_piece('plant', lambda f: [(0, 'potted_fern')], 1, 1, 'any', window=True, access=False)
        W.lights('pendant', 8)
    return rooms


# ================================================================ mausoleum
def mausoleum_interior(v, S, w, d, y0, rank, role):
    """The tomb hall below (coffins along both walls with candles, an altar or reliquary niche at the far end between candelabras, a kneeler) and
    the keeper's room above (bed, desk, hearth-less light; the ladder between them)."""
    K, fam = kit_of(S), kit_of(S).family
    rk = rank_of(S, rank, 1, 4)
    e = d - 4
    cx = w // 2
    low = Room(v, S, 1, 1, w - 2, e - 1, y0, 'tomb', rk)
    up = Room(v, S, 1, 1, w - 2, e - 1, y0 + 5, 'bedroom', rk, loot=('house_' if not role else FU.SHOP_TABLE.get(role, 'house') + '_') + S.id)
    lad = place_ladder(low, y0 + 5, upper=up)
    arrive(up, lad)
    coffin = 'sarcophagus' if has('sarcophagus') and fam in ('pale', 'thorn') else 'coffin'
    last = {}
    for d_ in ('west', 'east'):
        lastz = -9
        for c in wall_line(low, d_, ('wall',)):
            if c[1] < lastz + 3 or c[1] < 3:
                continue
            if low.free(c, 1) and low.commit_ok([c], access=True):
                low.put_cells('coffin', [(c, [(0, n(coffin) + ('|facing=' + OPP[d_] if coffin == 'sarcophagus' else ''))])], access=True)
                low.facing[c] = OPP[d_]
                low.v.put(c[0], y0 + 1, c[1], candle('white', 2, True))
                lastz = c[1]
    # the altar at the far wall
    alt = (cx, 1)
    if low.free(alt, 1) and low.wallk.get((alt, 'north')) == 'wall':
        piece_ = K.first('pale_reliquary_niche', f='south') if fam == 'pale' and has('pale_reliquary_niche') else [(0, n('pact_altar'))] if S.clan == 1 else [(0, prop('iron_crucifix', 'south'))] if S.clan == 3 else [(0, prop('bone_totem', 'south'))]
        low.put_cells('altar', [(alt, piece_)], access=False)
        for dx in (-1, 1):
            c = (cx + dx, 1)
            if low.free(c, 1) and K.candelabra():
                low.put_cells('candelabra', [(c, K.candelabra())], access=False)
    if fam == 'pale':                              # the embalming hall: mortuary slabs in the middle of the tomb, an ossuary shelf and a reading lectern for the keepers
        for _ in range(2):
            low.free_piece('slab', lambda f: K.first('pale_mortuary_slab', f=f), near=(cx, e // 2 + 1), depth=1)
        low.wall_piece('ossuary', lambda f: K.first('pale_ossuary_shelf', f=f), 2, 2, 'any', gap=3)
        low.wall_piece('lectern', lambda f: K.first('pale_reading_lectern', f=f), 1, 1, 'any', window=True)
    low.wall_piece('kneeler', lambda f: K.first('penitent_kneeler', f=f) if has('penitent_kneeler') and fam == 'penitent' else K.bench(f), 1, 1, 'any', window=True, near=(cx, 3))
    low.lights('pendant', 8)
    low.sconces(2)
    c = low.npc_spot(near=(cx, e - 3))
    if c and role:
        v.npc(c[0], y0, c[1], S.faction, role, rank)
    PROGRAMS['bedroom'](up)
    return low, up


# ================================================================ clock tower
def clocktower_interior(v, S, x, z, G, h):
    """The shaft of a clock tower (3 x 3 inside): floors every six blocks with a hatch in alternating corners and a ladder between them, a
    keeper's desk and a barrel by the door, a workroom with clocks and a globe, and under the faces the mechanism: an orrery on the
    middle, weights on chains, gear wheels of grindstones on the walls. Every storey has a light."""
    K = kit_of(S)
    r = v.r
    floors = [G + 6, G + 12, G + 18]
    corners = [((x - 1, z - 1), 'south'), ((x + 1, z + 1), 'north'), ((x - 1, z - 1), 'south')]
    # slabs with a hatch where the ladder passes, the ladders themselves
    prev = G + 1
    for k, yf in enumerate(floors):
        (lx, lz), lf = corners[k]
        for xx in range(x - 1, x + 2):
            for zz in range(z - 1, z + 2):
                if (xx, zz) != (lx, lz):
                    v.put(xx, yf, zz, S.floor)
        for yy in range(prev, yf + 1):
            v.put(lx, yy, lz, st('ladder', facing=lf))
        prev = yf + 1
    # the last ladder goes up under the faces
    (lx, lz), lf = ((x + 1, z + 1), 'north')
    for yy in range(floors[-1] + 1, floors[-1] + 6):
        v.put(lx, yy, lz, st('ladder', facing=lf))
    levels = [G + 1] + [yf + 1 for yf in floors]
    # ground: the keeper's desk and a barrel
    R0 = Room(v, S, x - 1, z - 1, x + 1, z + 1, G + 1, 'clock', 2)
    R0.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'any', window=True, front=1)
    R0.wall_piece('barrel', lambda f: K.barrel(), 1, 1, 'any', window=True)
    R0.sconces(1)
    R1 = Room(v, S, x - 1, z - 1, x + 1, z + 1, floors[0] + 1, 'clock', 2)
    arrive(R1, ((x - 1, z - 1), 'south'))
    if K.clock('north'):
        R1.wall_piece('clock', lambda f: K.clock(f), 2, 2, 'corner')
    R1.wall_piece('desk', lambda f: K.desk(f), 1, 1, 'any', window=True)
    R1.sconces(1)
    R2 = Room(v, S, x - 1, z - 1, x + 1, z + 1, floors[1] + 1, 'clock', 2)
    arrive(R2, ((x + 1, z + 1), 'north'))
    if has('library_globe'):
        R2.wall_piece('globe', lambda f: K.first('library_globe', f=f), 1, 1, 'any', window=True)
    R2.wall_piece('shelf', lambda f: K.bookcase(f), 1, 2, 'any', window=False)
    R2.sconces(1)
    # the mechanism room
    y3 = floors[2] + 1
    R3 = Room(v, S, x - 1, z - 1, x + 1, z + 1, y3, 'clock', 2)
    arrive(R3, ((x - 1, z - 1), 'south'))
    c = (x, z)
    if R3.free(c, 1):
        piece_ = K.first('library_orrery', f='north') if has('library_orrery') else [(0, 'enchanting_table')]
        R3.put_cells('orrery', [(c, piece_)], access=False)
    for dx, dz in ((-1, 1), (1, -1)):
        cc = (x + dx, z + dz)
        if R3.free(cc, 1):
            R3.put_cells('bellows', [(cc, K.first('cinder_bellows', f='north') if has('cinder_bellows') else [(0, 'grindstone|face=floor,facing=north')])], access=False)
    for k in range(3):                                           # weights on chains from the hoist
        for yy in range(y3 + 3, y3 + 6):
            v.put(x + 1, yy, z - 1, 'iron_chain')
        v.put(x + 1, y3 + 2, z - 1, 'copper_block')
    for f_, (dx, dz) in {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}.items():
        gx, gz = x + dx, z + dz
        if v.b.get((gx, y3 + 2, gz)) in (None, 'air') and v.b.get((x + dx * 2, y3 + 2, z + dz * 2)) not in (None, 'air'):
            v.put(gx, y3 + 2, gz, st('grindstone', face='wall', facing=OPP[f_]))
    v.chandelier(x, y3 + 6, z, S.lan(), 1)
    R3.sconces(1)
    return R0, R1, R2, R3


# ================================================================ the keep
def stacks(R, cols, z_from, z_to, gap_at=None):
    """Free-standing library stacks: back-to-back pairs of bookcases in columns, an opening in the middle of each to cross."""
    K = R.kit
    n_ = 0
    for x in cols:
        for z in range(z_from, z_to + 1):
            if gap_at is not None and abs(z - gap_at) <= 1:
                continue
            a, b = (x, z), (x + 1, z)
            if R.free(a, 2) and R.free(b, 2) and R.commit_ok([a, b], access=False):
                R.put_cells('stack', [(a, K.bookcase('west')), (b, K.bookcase('east'))], access=False)
                n_ += 1
    return n_


def keep_interior(v, S, G, rank, w=27):
    """Five storeys of a donjon: the great hall on the ground floor (dais, high seat, two long tables, the hearths are built), the records and the
    treasury over it, bunks and suites above, a council room at the top. The ladder in the south-east corner climbs through all of them."""
    K = kit_of(S)
    rk = rank_of(S, rank, 3, 5)
    cx = w // 2
    out = []
    for f in range(5):
        y = G + 2 + 5 * f
        if f == 0:
            out += hall_moot(v, S, w, w, 12, 'moot' if S.clan == 2 else 'guild', rank, ('smith', 'scholar'), y, hearths=False)
            continue
        R = Room(v, S, 1, 1, w - 2, w - 2, y, 'keep', rk, loot='treasury_' + S.id)
        arrive(R, ((w - 2, w - 2), 'north'))
        if f == 1:
            for _ in range(4):
                R.wall_run('books', lambda f_: K.bookcase(f_), 12, 2, window=False, min_len=2)
            stacks(R, (7, 17), 4, w - 5, gap_at=cx)
            for _ in range(2):
                R.chest('treasury_' + S.id)
            R.table_set('reading', 3, 6, near=(cx, cx), top=candle('', 3, True))
            R.wall_piece('desk', lambda f_: K.desk(f_), 2, 1, 'any', window=True, front=2)
            R.wall_piece('lectern', lambda f_: [(0, st('lectern', facing=f_))], 2, 1, 'any', window=True)
            if has('library_map_table'):
                R.free_piece('map', lambda f_: K.first('library_map_table', f=f_), near=(cx, cx), depth=1)
        elif f in (2, 3):
            bunks(R, 3, True, gap_piece=lambda f_: K.trunk(f_))
            h = hearth(R, big=True)
            R.wall_piece('wardrobe', lambda f_: K.wardrobe(f_), 2, 2, 'any', gap=4)
            for dx, dz in ((0, 0), (-6, 4), (6, 4), (0, -6)):
                R.table_set('table', 2, 4, near=(cx + dx, cx + dz), top=candle('', 3, True))
            R.rug(5, 3)
        else:
            for _ in range(3):
                R.wall_run('books', lambda f_: K.bookcase(f_), 8, 2, window=False, min_len=2)
            R.table_set('council', 4, 8, near=(cx, cx), top=candle('', 3, True))
            R.chest('treasury_' + S.id)
            R.wall_piece('mirror', lambda f_: K.mirror(f_) or [], 1, 2, 'any')
            R.rug(7, 4)
        R.lights('chandelier', 7)
        R.sconces(4)
        out.append(R)
    return out


def stave_extras(v, S, G, rank):
    """Between the stave columns of the nave: candle stands and a rune stone by the wall, benches in the side aisles, the font by the door."""
    K = kit_of(S)
    R = Room(v, S, 3, 7, 11, 18, G + 1, 'chapel', 3)
    R.wall_piece('votives', lambda f: [(0, S.f('votives', f))], 3, 1, 'any', window=True, gap=3, access=False)
    R.wall_piece('rune', lambda f: K.first('frost_rune_stone', f=f) if has('frost_rune_stone') else [], 1, 2, 'any', gap=4)
    R.wall_piece('bench', lambda f: K.bench(f), 4, 1, 'any', window=True, gap=3)
    R.sconces(2)


# ================================================================ Frostfang smokehouse
def smokehouse_interior(v, S, w, e, G, rank):
    """The smokehouse floor: the fire pit stands in the middle under the smoke hole; smokers, drying racks and salt barrels along the walls, the
    winter store chest and a bench by the door. Walls and door come from the shell."""
    K = kit_of(S)
    R = Room(v, S, 1, 1, w - 2, e - 1, G + 1, 'smokehouse', rank_of(S, rank, 1, 3), loot='house_' + S.id)
    R.wall_piece('smoker', lambda f: [(0, st('smoker', facing=f, lit='false'))], 3, 1, 'any', window=True, gap=2)
    R.wall_piece('rack', lambda f: K.first('frost_drying_rack', f=f), 4, 1, 'any', window=False, gap=2)
    R.wall_piece('pelts', lambda f: K.first('frost_pelt_rack', f=f), 1, 1, 'any', window=True)
    R.wall_piece('barrel', lambda f: K.barrel(), 3, 1, 'any', window=True)
    R.chest('house_' + S.id)
    R.wall_piece('bench', lambda f: K.bench(f), 1, 1, 'any', window=True, near=(w // 2, e - 2))
    R.sconces(2)
    return R
