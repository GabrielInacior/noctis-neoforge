"""The Seraph's Gate gatehouse, rebuilt with real interiors (called from structures.seraph_gate with the generator's own helpers).

Two seven-storey stair towers (x36-42 and x54-60, z75-82) stand either side of a vaulted gate passage (x43-53) holding the Crimson Gate and a raised
portcullis. A bridge of rooms spans the passage over the portal:

    y16-19   squad rooms (barracks) either side of the portcullis winch room (chains run down through the vault to the grille)
    y21-29   the gate chapel: a double-height hall under the rose window, altar on the south wall, pews facing it
    y31-34   the covered battlement: a roofed wall-walk with arrow slits, braziers and a map table, closed by a roof at y35

Each tower is a stack of 4-high rooms (`tower_build.shell`: a straight flight along a wall row per storey, the other rows free) with a door at the
same height as the bridge room beside it. Tower rooms: guardroom, armoury, bedchamber, barracks, sacristy, scriptorium, watch post.

`ZONES` lists every room for tools/single_zones.py (furnished after the NBT is loaded, like a dungeon room). This module is imported by both
structures.py (geometry) and single_zones.py (furnishing); it uses no structures.py import of its own.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tower_build as TB  # noqa: E402

CX, GZ1, GZ2 = 48, 75, 82
LEVELS = [0, 5, 10, 15, 20, 25, 30, 35]
TOWERS = ((36, False), (54, True))          # tx1, flip (tx2 = tx1 + 6)
A_KINDS = ['watch_room', 'armory', 'bedchamber', 'barracks', 'sacristy', 'scriptorium', 'watch_room']
B_KINDS = ['barracks', 'armory', 'bedchamber', 'shrine', 'sacristy', 'laboratory', 'watch_room']
BRIDGE = {'W': (43, 76, 45, 81), 'E': (51, 76, 53, 81), 'winch': (47, 76, 49, 81)}


def top(x):
    """First solid y of the passage vault at column x (air below it)."""
    d = abs(x - CX)
    return min(14, 8 + int(math.sqrt(max(0, 30 - d * d)) * 1.1))


class _Null:
    def put(self, *a):
        pass


def layouts():
    out = []
    for tx1, flip in TOWERS:
        out.append(TB.shell(_Null(), tx1 + 1, GZ1 + 1, tx1 + 5, GZ2 - 1, LEVELS, 'x', 'x', flip=flip))
    return out


def _door_cells(tx1):
    """Inside cells of the doorways of a tower: the passage door (east wall of the west tower, west wall of the east one) and the north door."""
    ix = tx1 + 5 if tx1 < CX else tx1 + 1
    return [(ix, 78), (ix + (-1 if tx1 < CX else 1), 78), (tx1 + 3, GZ1 + 1)]


def zones():
    z = []
    lays = layouts()
    for (tx1, flip), lay, kinds in zip(TOWERS, lays, (A_KINDS, B_KINDS)):
        extra = {lv: _door_cells(tx1)[:2] for lv in LEVELS[:-1]}
        extra[0] = _door_cells(tx1)[:2]
        z += lay.rooms(kinds, extra)
    # the bridge rooms (x1, z1, x2, z2, floor y, recipe, options)
    z += [(*BRIDGE['W'], 15, 'barracks', {'h': 4, 'hard': [(43, 78), (44, 78), (45, 78), (45, 79)]}),
          (*BRIDGE['E'], 15, 'barracks', {'h': 4, 'hard': [(53, 78), (52, 78), (51, 78), (51, 79)]}),
          (43, 76, 53, 81, 20, 'gate_chapel', {'h': 9, 'hard': [(43, 78), (44, 78), (53, 78), (52, 78)]}),
          (43, 76, 53, 81, 30, 'gate_walk', {'h': 4, 'hard': [(43, 78), (44, 78), (53, 78), (52, 78)]})]
    return z


def gate_chapel(z):
    """The gate chapel (x43-53, z76-81, 9 high under the rose window): a raised altar of the Dawn on the south wall flanked by angels, candelabra and
    braziers, a carpet aisle down the middle, two rows of pews either side facing the altar, banners and hanging lanterns."""
    import rooms as R
    P = z.P
    cx = 48
    z.piece(cx, 81, 'dawn_oath_altar', 'north', access=(cx, 80))
    for x in (46, 50):
        z.piece(x, 81, P['candelabra'], 'north')
    for x in (44, 52):
        z.piece(x, 81, 'pale_angel_statue', 'north', access=(x, 80))
    for zz in (80,):
        for x in (45, 51):
            z.piece(x, zz, P['brazier'], 'north')
    z.carpet([(x, zz) for zz in range(76, 81) for x in (cx - 1, cx, cx + 1)])
    for zz in (77, 79):
        for x in (44, 45, 46, 50, 51, 52):
            z.put(x, zz, R.B(P['pew'], 'south'), pid=('pew', x, zz))
    for side in ('west', 'east'):
        R.bays(z, side, [('banner', 5)], pitch=3, start=1)
    R.bays(z, 'north', [('banner', 5), None], pitch=2, start=1)
    for x, zz in ((46, 78), (50, 78), (48, 77)):
        R.hang_light(z, x, zz)
    z.asked += 12


def gate_walk(z):
    """The covered battlement: a guard post stretched along the walk, braziers between the arrow slits, a map table in the middle."""
    import rooms as R
    R.watch_room(z)
    R.bays(z, 'north', [z.P['brazier'], None], pitch=2, start=1)
    R.bays(z, 'south', [z.P['brazier'], None], pitch=2, start=2)


def register():
    """Add the gatehouse's own recipes to rooms.RECIPES (the single_zones pass calls them by name)."""
    import rooms as R
    if 'gate_chapel' in R.RECIPES:
        return
    R.RECIPES['gate_chapel'] = gate_chapel
    R.RECIPES['gate_walk'] = gate_walk


def build(t, G):
    """Build the gatehouse into t. G is the globals() of structures.py (its helpers: band, ring_trim, buttress, ...)."""
    n, stairs, retex, band, ring_trim = G['n'], G['stairs'], G['retex'], G['band'], G['ring_trim']
    buttress, pinnacle, corbel_ring, crimson_gate = G['buttress'], G['pinnacle'], G['corbel_ring'], G['crimson_gate']
    st, slab, L = G['st'], G['slab'], G['L']
    Dn = L['dawn']
    MB, IB = n('mirrorstone_bricks'), n('ivorite_bricks')
    MBs, IBs = n('mirrorstone_brick'), n('ivorite_brick')
    WISP, PO = n('spiritwisp_block'), n('profane_obsidian')
    WMIX = [(IB, 60), (n('ivorite'), 8), ('calcite', 6), (MB, 6)]
    gz1, gz2, cx = GZ1, GZ2, CX
    mid = 78
    # ---- the two towers
    for tx1, flip in TOWERS:
        tx2 = tx1 + 6
        west = tx1 < cx
        t.walls(tx1, 1, gz1, tx2, 36, gz2, IB)
        t.air(tx1 + 1, 1, gz1 + 1, tx2 - 1, 35, gz2 - 1)
        retex(t, (tx1, 1, gz1, tx2, 36, gz2), IB, WMIX)
        for y in (10, 20, 30, 36):
            band(t, tx1, gz1, tx2, gz2, y, MB)
            ring_trim(t, tx1, gz1, tx2, gz2, y, MBs, 'top')
        for x, z in [(tx1, gz1), (tx2, gz1), (tx1, gz2), (tx2, gz2)]:
            for o in (('north' if z == gz1 else 'south'), ('west' if x == tx1 else 'east')):
                buttress(t, x, z, o, 1, 30, MB, MBs, 3)
            pinnacle(t, x, 37, z, 'iron_bars', [WISP, 'lightning_rod'], 2, MB)
        # floors, stairs, the stair rows
        lay = TB.shell(t, tx1 + 1, gz1 + 1, tx1 + 5, gz2 - 1, LEVELS, 'birch_planks', MBs, flip=flip)
        t.fill(tx1 + 1, 36, gz1 + 1, tx2 - 1, 36, gz2 - 1, MB)
        # windows: a pointed slit at every storey, on the three outer faces
        for lv in LEVELS[:-1]:
            y = lv + 2
            t.lancet('x', gz1, tx1 + 3, y, 2, Dn.pane, 1, 'gold_block', -1)
            t.lancet('x', gz2, tx1 + 3, y, 2, Dn.pane, 1, 'gold_block', 1)
            t.lancet('z', tx1 if west else tx2, mid, y, 2, Dn.pane, 1, 'gold_block', -1 if west else 1)
        corbel_ring(t, tx1, gz1, tx2, gz2, 35, MBs)
        t.cone(tx1 + 3, 37, mid, 4.6, 18, MB, ['gold_block', 'iron_bars', 'lightning_rod'])
        t.put(tx1 + 3, 15, gz2 + 1, Dn.banner('south'))
        t.put(tx1 + 3, 15, gz1 - 1, Dn.banner('north'))
        # doors: the passage door at the foot (the north face stands against the top seating tier, so it has windows only), and one doorway to the bridge on every level that has a bridge room
        px = tx2 if west else tx1                       # the wall that faces the passage
        for lv in (0, 15, 20, 30):
            if lv == 0:
                t.door2(px, 1, mid, 'dark_oak', 'east' if west else 'west')
                continue
            for dy in (1, 2):
                t.put(px, lv + dy, mid, 'air')
            t.put(px, lv + 3, mid, stairs(MBs, 'west' if west else 'east', 'top'))
            for dz in (-1, 1):
                t.put(px, lv + 1, mid + dz, MB)
    # a chest in the armoury (west tower, level 5) and the scriptorium (east tower, level 25), against the outer wall
    t.chest(37, 6, 79, 'seraph_gate', 'east')
    t.chest(59, 26, 79, 'seraph_gate', 'west')
    # ---- the bridge over the passage: solid mass first, then the passage and the rooms are cut out of it
    for x in range(43, 54):
        for z in range(gz1, gz2 + 1):
            for y in range(top(x), 37):
                t.put(x, y, z, IB)
            t.air(x, 1, z, x, top(x) - 1, z)
    retex(t, (43, 1, gz1, 53, 36, gz2), IB, WMIX)
    # passage floor: a mirrored runner with a gold seam
    for x in range(43, 54):
        for z in range(gz1, gz2 + 1):
            t.put(x, 0, z, 'gold_block' if x == cx else MB if abs(x - cx) < 4 else IB)
    # rooms: squad rooms and the winch room
    t.air(43, 16, gz1 + 1, 53, 19, gz2 - 1)
    for x in (46, 50):
        t.fill(x, 16, gz1 + 1, x, 19, gz2 - 1, IB)
        for dy in (16, 17):
            t.put(x, dy, mid + 1, 'air')
        t.put(x, 18, mid + 1, stairs(MBs, 'east' if x == 46 else 'west', 'top'))
    # the gate chapel and the covered walk
    t.air(43, 21, gz1 + 1, 53, 29, gz2 - 1)
    t.air(43, 31, gz1 + 1, 53, 34, gz2 - 1)
    # the roof of the walk: a slab course and a hip roof between the two spires
    t.fill(43, 35, gz1, 53, 35, gz2, MB)
    t.hip(43, gz1, 53, gz2, 36, MBs, MB, 1, 0)
    # facade bands and the rose
    for y in (14, 20, 30, 35):
        for z in (gz1, gz2):
            for x in range(43, 54):
                t.put(x, y, z, MB)
    for z, out in ((gz1, -1), (gz2, 1)):
        for x in (44, 52):
            t.lancet('x', z, x, 17, 2, Dn.pane, 1, 'gold_block', out)         # squad room slits
        for x in (44, 46, 48, 50, 52):                                           # arrow slits of the covered walk
            for dy in (32, 33):
                t.put(x, dy, z, 'iron_bars')
    t.rose('x', gz2, cx, 26, 3.2, 'gold_block', lambda d, th: Dn.glass if d > 2 else 'yellow_stained_glass', WISP, 8)
    for x in (44, 48, 52):
        t.lancet('x', gz1, x, 22, 5, Dn.pane, 1, 'gold_block', -1)
    # the portcullis (raised: a grille hung from the vault with its tips off the ground), its chains run up into the winch room
    for z in (gz1 + 1, gz2 - 1):
        for x in range(44, 53):
            for y in range(6, top(x)):
                t.put(x, y, z, 'iron_bars')
            t.put(x, 5, z, 'pointed_dripstone|thickness=tip,vertical_direction=down')
        for y in range(top(cx), 19):
            t.put(cx, y, z, 'iron_chain')
        t.fill(47, 19, z, 49, 19, z, 'stripped_spruce_log|axis=x')
    t.put(48, 16, mid, 'grindstone|face=floor,facing=north')
    t.put(47, 17, mid - 1, 'lever|face=wall,facing=east,powered=false')
    t.put(49, 17, mid - 1, 'lever|face=wall,facing=west,powered=false')
    # crimson gate under the vault and obsidian relief on the plaza face
    crimson_gate(t, cx - 1, 2, mid, 'x', False, True, PO, n('saltstone_brick'))
    for y in range(1, 26):
        for x in (cx - 6, cx + 6):
            t.put(x, y, gz1 - 1, PO if t.r.random() < .8 else 'crying_obsidian')
    for x in range(cx - 5, cx + 6):
        t.put(x, top(x), gz1 - 1, PO)
        t.put(x, top(x) + 1, gz1 - 1, 'crying_obsidian' if t.r.random() < .5 else PO)
    for i in range(16):
        x, z = t.r.randint(cx - 7, cx + 7), t.r.randint(gz1 - 6, gz1 - 2)
        t.soft(x, 1, z, t.r.choice([PO, 'crying_obsidian', 'obsidian']))
    # hanging lanterns under the vault
    for x in (45, 51):
        for z in (mid - 1, mid + 2):
            t.put(x, top(x) - 1, z, 'lantern|hanging=true')
