"""Faction street dressing on finished settlement templates (called by tools/street_pass.py).

Everything here works on the finished piece through a `Site`: the free-cell tests of the street pass (solid ground, free air, not on the carriageway,
not under a roof, not at a door) and its record of the cells already taken. Nothing is placed unless every cell passes, so a prop never stands on
a road, in a doorway or on air. Each group is deterministic: the candidate order comes from a random generator seeded with the structure id and
the piece name, which keeps the street pass idempotent.

  facade   stock beside the building fronts, one kind after the other per faction (barrels and crates, drying racks and wood piles, hide racks,
           coal piles and ingot pallets, weapon stands, rose planters, candle racks, gravestones). The cells are on the pavement strip beside the
           wall, two cells away from every door, so a raised stoop in front of a door is no obstacle.
  yards    one feature per piece where a free ground of 7 x 7 exists: Dawn drill yard with an obelisk, Ashen fire pit with log seats and a totem,
           Frostfang drying yard with a sled, Cinder forge yard with slag bucket and anvil.
  squares  every core, market and park piece has a well or fountain and a notice board.
  boxes    flower boxes on the sills of upper windows that look onto a street.
"""
import random
import re
import zlib

import furnish as FU

D4 = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
PERP = {'north': (1, 0), 'south': (1, 0), 'west': (0, 1), 'east': (0, 1)}      # along the wall for a wall on that side

FACADE = {   # per settlement: the items that stand against building fronts, in the order they are used
    'vesper_town': ['barrels', 'crates', 'sacks', 'box_pots'],
    'vesper_castle': ['barrels', 'weapons', 'crates', 'sacks'],
    'frostfang_lodge': ['drying', 'woodpile', 'pelts', 'sled'],
    'bjornheim_steading': ['drying', 'woodpile', 'barrels', 'pelts'],
    'ashen_warcamp': ['hide_rack', 'smoke_rack', 'drum', 'totem'],
    'cinder_forge_city': ['coal_pile', 'ingots', 'coal_bin', 'slag', 'anvil'],
    'thorn_capital': ['rose_planter', 'crates', 'rose_planter'],
    'pale_necropolis': ['gravestone', 'lantern_post'],
    'penitent_fortress': ['candle_rack', 'crates', 'gravestone_cracked'],
    'dawn_bastion': ['weapons', 'armour', 'ammunition', 'rifles'],
}
NOTICE = {'vesper_town': 'vesper_notice_board', 'vesper_castle': 'vesper_notice_board', 'dawn_bastion': 'dawn_notice_board'}
WELL = {'vesper_town': 'vesper_well', 'vesper_castle': 'vesper_well', 'dawn_bastion': 'dawn_well', 'frostfang_lodge': 'frost_well',
        'bjornheim_steading': 'frost_well', 'penitent_fortress': 'penitent_well', 'thorn_capital': 'thorn_fountain'}
BOX = {   # the flower of the sill boxes per faction
    'vesper_town': ['potted_red_tulip', 'potted_poppy'], 'vesper_castle': ['potted_red_tulip', 'potted_poppy'],
    'frostfang_lodge': ['potted_spruce_sapling', 'potted_fern'], 'bjornheim_steading': ['potted_spruce_sapling', 'potted_cornflower'],
    'dawn_bastion': ['potted_azure_bluet', 'potted_dandelion'], 'thorn_capital': ['potted_poppy', 'potted_red_tulip', 'potted_pink_tulip'],
    'pale_necropolis': ['potted_lily_of_the_valley', 'potted_white_tulip'], 'penitent_fortress': ['potted_white_tulip', 'potted_azure_bluet'],
    'cinder_forge_city': ['potted_dead_bush', 'potted_crimson_roots'], 'ashen_warcamp': ['potted_dead_bush'],
}


def seed(sid, name):
    return random.Random(zlib.crc32((sid + '/' + name).encode()))


class Site:
    """What the items need from the street pass. Built by street_pass._fix."""

    def __init__(s, t, S, sid, py, ly, name, tests):
        s.t, s.S, s.sid, s.py, s.ly, s.name = t, S, sid, py, ly, name
        for k, v in tests.items():
            setattr(s, k, v)
        s.rnd = seed(sid, name)
        s.placed = []                      # (x, z) of everything this module put down, for spacing

    # -- placement primitives ------------------------------------------------------------------------------------------------------
    def put(s, x, y, z, state):
        s.t.b[(x, y, z)] = state

    def prop(s, x, z, nm, f, h=None):
        h = h or (2 if FU.tall(nm) else 1)
        if not FU.has(nm) or not s.open_cell(x, z, h):
            return False
        s.put(x, s.py, z, FU.piece(nm, f))
        if FU.tall(nm):
            s.put(x, s.py + 1, z, FU.piece(nm, f, True, True))
        s.taken.add((x, z))
        s.placed.append((x, z))
        return True

    def free_strip(s, x, z, wall, n, h=2):
        """n cells along the wall starting at (x, z), every one open and against the wall; returns them or None."""
        ax, az = PERP[wall]
        dx, dz = D4[wall]
        out = []
        for i in range(n):
            c = (x + ax * i, z + az * i)
            if not s.open_cell(c[0], c[1], h) or c in s.taken:
                return None
            wx, wz = c[0] + dx, c[1] + dz
            if s.name_at(wx, s.py, wz) in ('air', 'cave_air') or s.name_at(wx, s.py + 1, wz) in ('air', 'cave_air'):
                return None
            out.append(c)
        return out

    def far(s, x, z, r=5):
        return all(max(abs(x - a), abs(z - b)) >= r for a, b in s.placed)


# ======================================================================================== facade stock
def log_state(S, axis):
    import towns as T
    return T.lg(S.timber, axis)


def build_item(s, kind, x, z, wall):
    """One facade item with its anchor cell (x, z) against `wall`. Returns True when it stood."""
    S, py = s.S, s.py
    f = OPP[wall]
    simple = {'barrels': 'street_barrel_stack', 'crates': 'street_crate_stack', 'sacks': 'street_sack_pile', 'drying': 'frost_drying_rack',
              'pelts': 'frost_pelt_rack', 'hide_rack': 'ashen_pelt_rack', 'smoke_rack': 'ashen_smoke_rack', 'drum': 'hide_drum', 'totem': 'bone_totem',
              'coal_bin': 'cinder_coal_bin', 'anvil': 'cinder_anvil_stand', 'rose_planter': 'thorn_rose_planter', 'gravestone': 'pale_arched_gravestone',
              'ossuary': 'pale_ossuary_shelf', 'candle_rack': 'penitent_candle_rack', 'gravestone_cracked': 'penitent_cracked_gravestone',
              'weapons': 'weapon_rack', 'armour': 'dawn_armour_stand', 'ammunition': 'dawn_ammunition_crates', 'rifles': 'dawn_rifle_rack'}
    if kind in simple:
        nm = simple[kind]
        if kind == 'weapons' and s.sid == 'vesper_castle':
            nm = 'weapon_rack'
        return s.prop(x, z, nm, f)
    if kind == 'box_pots':
        return False
    strip = s.free_strip(x, z, wall, 2 if kind in ('woodpile', 'coal_pile', 'ingots') else 3 if kind == 'sled' else 1, 2)
    if not strip:
        return False
    ax, az = PERP[wall]
    axis = 'x' if ax else 'z'
    if kind == 'woodpile':                                          # two logs along the wall, a third on top of the first
        for c in strip:
            s.put(c[0], py, c[1], log_state(S, axis))
        s.put(strip[0][0], py + 1, strip[0][1], log_state(S, axis))
    elif kind == 'coal_pile':
        for c in strip:
            s.put(c[0], py, c[1], 'coal_block')
        s.put(strip[0][0], py + 1, strip[0][1], 'coal_block')
        s.put(strip[1][0], py + 1, strip[1][1], 'blackstone_slab|type=bottom')
    elif kind == 'ingots':                                          # a pallet: slabs under two stacks of iron
        import structures as ST
        for c in strip:
            s.put(c[0], py, c[1], ST.slab(S.wood))
        s.put(strip[0][0], py + 1, strip[0][1], 'iron_block')
        s.put(strip[1][0], py + 1, strip[1][1], 'raw_iron_block')
    elif kind == 'slag':
        s.put(x, py, z, 'lava_cauldron')
        strip = [(x, z)]
    elif kind == 'sled':
        import structures as ST
        for c in strip:
            s.put(c[0], py, c[1], ST.slab(S.wood, 'bottom'))
        s.put(strip[1][0], py + 1, strip[1][1], FU.piece('frost_fur_pallet', f) if FU.has('frost_fur_pallet') else 'white_wool')
        s.put(strip[2][0], py + 1, strip[2][1], S.fence)                     # the handle
    elif kind == 'lantern_post':
        s.put(x, py, z, S.fence)
        s.put(x, py + 1, z, S.fence)
        s.put(x, py + 2, z, 'lantern|hanging=false')
        strip = [(x, z)]
    else:
        return False
    for c in strip:
        s.taken.add(c)
    s.placed.append(strip[0])
    return True


def facade(s, stat):
    order = FACADE.get(s.sid, [])
    if not order:
        return
    cands = []
    for x in range(2, s.sx - 2):
        for z in range(2, s.sz - 2):
            if (x, z) in s.taken or not s.open_cell(x, z, 2) or s.near_door(x, z, 2):
                continue
            ws = s.wall_side(x, z)
            if ws:
                cands.append((x, z, ws[0]))
    s.rnd.shuffle(cands)
    quota = max(0, min(16, len(cands) // 14))
    n = 0
    for x, z, wall in cands:
        if n >= quota:
            break
        if (x, z) in s.taken or not s.far(x, z, 5):
            continue
        kind = order[n % len(order)]
        if kind == 'box_pots':
            kind = order[(n + 1) % len(order)]
        if build_item(s, kind, x, z, wall):
            n += 1
            stat['facade'] += 1


# ======================================================================================== yards
def free_square(s, size):
    """Centres of size x size blocks of open ground (every cell open, none on the carriageway)."""
    r = size // 2
    out = []
    for x in range(r + 1, s.sx - r - 1, 2):
        for z in range(r + 1, s.sz - r - 1, 2):
            if all(s.open_cell(x + i, z + j, 2) and (x + i, z + j) not in s.taken for i in range(-r, r + 1) for j in range(-r, r + 1)):
                out.append((x, z))
    return out


def yard(s, stat):
    kind = {'dawn_bastion': 'drill', 'ashen_warcamp': 'fire', 'frostfang_lodge': 'sleds', 'bjornheim_steading': 'sleds', 'cinder_forge_city': 'forge'}.get(s.sid)
    if not kind:
        return
    spots = free_square(s, 7)
    if not spots:
        return
    s.rnd.shuffle(spots)
    x, z = spots[0]
    S, py = s.S, s.py
    import structures as ST
    if kind == 'drill':                                     # a sun obelisk, a row of dummies facing it, weapon stands behind them
        for i in range(-1, 2):
            for j in range(-1, 2):
                s.put(x + i, py, z + j, ST.slab(S.stone_s) if (i or j) else S.stone)
        s.put(x, py + 1, z, 'quartz_pillar|axis=y')
        s.put(x, py + 2, z, 'quartz_pillar|axis=y')
        s.put(x, py + 3, z, 'quartz_pillar|axis=y')
        s.put(x, py + 4, z, 'gold_block')
        s.put(x, py + 5, z, 'glowstone')
        for i in (-3, 0, 3):
            s.prop(x + i, z + 3, 'dawn_training_dummy', 'north')
        s.prop(x - 2, z - 3, 'weapon_rack', 'south')
        s.prop(x + 2, z - 3, 'dawn_armour_stand', 'south')
        stat['drill_yard'] += 1
    elif kind == 'fire':                                    # a communal fire: stone ring, campfire, log seats round it, a totem
        for i in range(-1, 2):
            for j in range(-1, 2):
                if i or j:
                    s.put(x + i, py, z + j, ST.slab(S.stone_s))
        s.put(x, py, z, 'campfire|lit=true,facing=north')
        for (dx, dz, f) in ((-3, 0, 'east'), (3, 0, 'west'), (0, -3, 'south'), (0, 3, 'north')):
            s.prop(x + dx, z + dz, 'log_bench', f)
        s.prop(x + 3, z + 3, 'bone_totem', 'north')
        stat['fire_pit'] += 1
    elif kind == 'sleds':                                   # two sleds, a rack of drying fish between them and a pile of wood
        for dz in (-2, 2):
            for i in range(-1, 2):
                s.put(x + i, py, z + dz, ST.slab(S.wood, 'bottom'))
            s.put(x, py + 1, z + dz, FU.piece('frost_fur_pallet', 'north') if FU.has('frost_fur_pallet') else 'white_wool')
        s.prop(x, z, 'frost_drying_rack', 'north')
        for i in (-3, 3):
            s.put(x + i, py, z, log_state(S, 'x'))
            s.put(x + i, py + 1, z, log_state(S, 'x'))
        stat['sled_yard'] += 1
    elif kind == 'forge':                                   # coal and pallets round an anvil, a slag bucket
        s.prop(x, z, 'cinder_anvil_stand', 'south')
        for (dx, dz) in ((-3, -2), (3, -2)):
            s.put(x + dx, py, z + dz, 'coal_block')
            s.put(x + dx + 1, py, z + dz, 'coal_block')
            s.put(x + dx, py + 1, z + dz, 'coal_block')
        for dx in (-3, 3):
            s.put(x + dx, py, z + 2, ST.slab(S.wood))
            s.put(x + dx + 1, py, z + 2, ST.slab(S.wood))
            s.put(x + dx, py + 1, z + 2, 'iron_block')
            s.put(x + dx + 1, py + 1, z + 2, 'raw_iron_block')
        s.put(x + 2, py, z, 'lava_cauldron')
        stat['forge_yard'] += 1
    for i in range(-4, 5):
        for j in range(-4, 5):
            s.taken.add((x + i, z + j))
    s.placed.append((x, z))


# ======================================================================================== squares
def squares(s, stat):
    nm = s.name
    if not re.match(r'(core|market|park|plaza|square)', nm):
        return
    names = set(s.names)
    has_well = any(re.search(r'(^|_)(well|fountain)$|blood_fountain', n) for n in names)
    has_board = any(re.search(r'(notice_board|bounty_board)', n) for n in names)
    if has_well and has_board:
        return
    cx, cz = s.sx // 2, s.sz // 2
    if not has_well:
        piece = WELL.get(s.sid)
        spots = sorted(free_square(s, 5), key=lambda c: abs(c[0] - cx) + abs(c[1] - cz))
        if spots:
            x, z = spots[0]
            if piece and FU.has(piece):
                s.put(x, s.py, z, FU.piece(piece, 'south'))
                if FU.tall(piece):
                    s.put(x, s.py + 1, z, FU.piece(piece, 'south', True, True))
            else:
                _vanilla_well(s, x, z)
            for i in range(-2, 3):
                for j in range(-2, 3):
                    s.taken.add((x + i, z + j))
            s.placed.append((x, z))
            stat['well'] += 1
    if not has_board:
        board = NOTICE.get(s.sid, 'bounty_board')
        if FU.has(board):
            cands = []
            for x in range(2, s.sx - 2):
                for z in range(2, s.sz - 2):
                    if (x, z) not in s.taken and s.open_cell(x, z, 2) and not s.near_door(x, z, 2) and s.wall_side(x, z):
                        cands.append((abs(x - cx) + abs(z - cz), x, z))
            cands.sort()
            for _, x, z in cands:
                if s.prop(x, z, board, OPP[s.wall_side(x, z)[0]]):
                    stat['board'] += 1
                    break


def _vanilla_well(s, x, z):
    """A well for the factions without a well piece: a stone ring round water, two posts and a slab roof."""
    import structures as ST
    S, py = s.S, s.py
    for i in range(-1, 2):
        for j in range(-1, 2):
            s.put(x + i, py, z + j, S.stone if (i or j) else 'water')
    for dx in (-1, 1):
        s.put(x + dx, py + 1, z, S.fence)
        s.put(x + dx, py + 2, z, S.fence)
    for i in range(-1, 2):
        s.put(x + i, py + 3, z, ST.slab(S.wood))


# ======================================================================================== flower boxes
def boxes(s, stat):
    flowers = BOX.get(s.sid)
    if not flowers:
        return
    import structures as ST
    S = s.S
    sills = []
    for (x, y, z), k in sorted(s.t.b.items()):
        if y < s.py + 3 or y > s.py + 14 or not re.search(r'(glass_pane|_pane)', k.split('|')[0]):
            continue
        if re.search(r'(glass_pane|_pane)', s.t.b.get((x, y - 1, z), '')):
            continue                                                        # the sill is the lowest pane
        sills.append((x, y, z))
    s.rnd.shuffle(sills)
    n = 0
    for x, y, z in sills:
        if n >= 18:
            break
        for d, (dx, dz) in D4.items():
            ox, oz = x + dx, z + dz
            bx, bz = x - dx, z - dz
            if not (0 <= ox < s.sx and 0 <= oz < s.sz):
                continue
            if s.name_at(ox, y, oz) != 'air' or s.name_at(ox, y - 1, oz) != 'air' or s.name_at(ox, y + 1, oz) != 'air':
                continue
            if s.name_at(x, y - 1, z) in ('air', 'cave_air') or s.name_at(bx, y, bz) not in ('air', 'cave_air'):
                continue                                                    # the wall must be under the sill and the room behind the pane
            if not s.street_near(ox, oz):
                continue
            # the outside is the side open to the sky above the sill; the room behind the pane has a ceiling
            if any(s.solid_at(ox, y + k, oz) for k in range(1, 6)) or not any(s.solid_at(bx, y + k, bz) for k in range(1, 7)):
                continue
            # never over a door: a transom window above a doorway would put the box in the doorway
            if any(s.name_at(ox + i, y - k, oz + j).endswith(('_door', '_gate')) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in range(0, 5)):
                continue
            if any(max(abs(ox - a), abs(oz - b)) < 3 and abs(y - c) < 3 for a, b, c in s.boxes):
                continue
            s.put(ox, y - 1, oz, ST.slab(S.wood, 'top'))
            s.put(ox, y, oz, flowers[(ox + oz + y) % len(flowers)])
            s.boxes.append((ox, oz, y))
            n += 1
            stat['flower_box'] += 1
            break


def dress(s, stat):
    s.boxes = []
    yard(s, stat)
    facade(s, stat)
    squares(s, stat)
    boxes(s, stat)
