"""Penitent Monastery, rebuilt as a place you can walk through: called from structures.penitent_monastery() right before the Gehena restyle.

The first version was a walled box: the gate led to a blank wall, the cloister had no door, the sixteen cells were sealed boxes and the church could only be
reached from the cloister. This module adds the missing circulation and the rooms around the cloister (all of it is restyled to dune sandstone afterwards):

    gate road      gravel from the south gate (x34-38) straight through a vaulted passage in the south range to the cloister's south arch.
    south range    x24-49, z60-67: scriptorium (west), the passage, the library with the archive chest (east), one gabled roof.
    cloister       arches cut through the ring wall: south (gate), north (church), north-west (chapter house lane), north-east (bell tower lane), one door
                   from every cell.
    cells          sixteen monk cells (x12-19 and x54-61), cot, kneeler, candle rack and desk, a window on the outer wall, a gabled roof over each block.
    chapter house  x6-21, z8-22: stone benches round three walls, the abbot's chair on a step, a chained lectern.
    refectory      x5-22, z60-67 (west of the south range): refectory with a reader's pulpit and the kitchen.
    infirmary      x51-67, z60-67: infirmary ward and the abbot's lodging (bed, desk, wardrobe, chest).
    ossuary        x58-67, z8-22: the relic crypt (it cannot be sunk below the template floor, so it is a low vaulted house) behind a shrine antechamber.
    bell tower     the campanile gets real floors: six flights of stairs (tower_build), a door to the east lane, and the bell under the belfry roof.
    west door      the church gets a lay door in its west wall, on the lane from the chapter house.

Rooms are listed in zones() for tools/single_zones.py (furnished after generation with the recipes registered by register()).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tower_build as TB  # noqa: E402

CX = 36                                              # the gate axis
CELLS_W, CELLS_E = 12, 54                            # x of the west and east cell blocks (8 wide)
CELL_ZS = list(range(25, 54, 4))                     # 8 cells per side, z .. z+4
BELL = (49, 8)                                       # outer corner of the campanile (7x7)
LEVELS = [0, 5, 10, 15, 20, 25, 30, 35]
CHAPTER = (6, 8, 21, 22)
OSSUARY = (58, 8, 67, 22)
RANGE = (24, 60, 49, 67)
REFECT = (5, 60, 22, 67)
INFIRM = (51, 60, 67, 67)
LOOT = 'penitent_monastery'


def zones():
    out = []
    for z0 in CELL_ZS:
        for x0 in (CELLS_W, CELLS_E):
            out.append((x0 + 1, z0 + 1, x0 + 6, z0 + 3, 0, 'mon_cell', {'h': 5}))
    out += [(27, 7, 46, 23, 0, 'mon_church', {'h': 13}), (7, 9, 20, 21, 0, 'mon_chapter', {'h': 7}),
            (25, 61, 32, 66, 0, 'mon_scriptorium', {'h': 6}), (40, 61, 48, 66, 0, 'mon_library', {'h': 6}),
            (6, 61, 15, 66, 0, 'mon_refectory', {'h': 6}), (17, 61, 21, 66, 0, 'kitchen', {'h': 6}),
            (52, 61, 59, 66, 0, 'mon_infirmary', {'h': 6}), (61, 61, 66, 66, 0, 'mon_lodging', {'h': 6}),
            (59, 9, 66, 16, 0, 'mon_ossuary', {'h': 6}), (59, 18, 66, 21, 0, 'shrine', {'h': 6})]
    out += bell_layout().rooms(['watch_room', None, 'bedchamber', None, 'scriptorium', None, 'belfry'], {})
    return out


class _Null:
    def put(self, *a):
        pass


def bell_layout():
    bx, bz = BELL
    return TB.shell(_Null(), bx + 1, bz + 1, bx + 5, bz + 5, LEVELS, 'x', 'x')


def register():
    import rooms as R
    from rooms import bays, hang_light, table_set, B, OPP

    def pen(z):
        z.P.update(desk='penitent_scriptorium_desk', lectern='penitent_chained_lectern', bookcase='penitent_bookcase', statue='penitent_monk_statue',
                   armchair='velvet_chair', altar='bloodied_altar', candelabra='brass_candlestick')
        return z

    def cell(z):
        """Cot against the back wall, a kneeler and candle rack by the window wall, a desk with a candle; the door side stays clear."""
        outer = 'west' if z.x2 < 36 else 'east'
        a = 1 if outer == 'west' else 3
        z.at_wall('penitent_monk_cot', outer, 1)
        z.at_wall(pen(z).P['desk'], 'north', a)
        z.at_wall('penitent_candle_rack', 'north', a + 1)
        z.at_wall('penitent_kneeler', 'south', a)
        z.at_wall('penitent_saffron_censer', 'south', a + 1)
        z.asked += 4
        return z

    def chapter(z):
        """Stone benches round the west, north and south walls (facing in), the abbot's chair on a step against the east wall with a chained lectern, candle racks."""
        pen(z)
        for d in ('north', 'south', 'west'):
            for i, (x, zz) in enumerate(z.edge(d, 0)):
                if 1 < i < len(z.edge(d, 0)) - 2 and i % 3 != 0 and z.free(x, zz, 1):
                    z.put(x, zz, R.stairs('stone_brick', OPP[d], 'bottom'), pid=('bench', x, zz))
        cx, cz = z.center()
        ex = z.x2
        for k in (-1, 0, 1):
            if z.free(ex - 1, cz + k, 1):
                z.put(ex - 1, cz + k, 'smooth_sandstone_slab|type=bottom', pid=('step', ex, cz + k))
        z.piece(ex, cz, B(z.P['armchair'], 'west').split('|')[0], 'west', access=(ex - 2, cz))
        z.piece(ex, cz - 2, 'penitent_chained_lectern', 'west', access=(ex - 1, cz - 2))
        z.piece(ex, cz + 2, 'penitent_candle_rack', 'west', access=(ex - 1, cz + 2))
        z.carpet([(x, cz + k) for x in range(z.x1 + 1, ex - 1) for k in (-1, 0, 1)], 'brown_carpet')
        for x in (z.x1 + 3, z.x1 + 8):
            hang_light(z, x, cz)
        z.asked += 12
        return z

    def refectory(z):
        """One long table down the room with benches, a reader's pulpit at the west end, candle racks and banners on the long walls."""
        pen(z)
        cx, cz = z.center()
        table_set(z, z.x1 + 2, cz, 'x', z.x2 - z.x1 - 4, chairs=True, name='dining_table')
        z.piece(z.x1, cz, 'penitent_chained_lectern', 'east', access=(z.x1 + 1, cz))
        bays(z, 'north', [('banner', 4), 'penitent_candle_rack', ('banner', 4)], pitch=3, start=2)
        bays(z, 'south', ['penitent_candle_rack', ('banner', 4), 'penitent_monk_statue'], pitch=3, start=2)
        for x in (z.x1 + 3, z.x1 + 7):
            hang_light(z, x, cz)
        z.asked += 8
        return z

    def scriptorium(z):
        """Bookcases on the north and west walls, a row of desks under the south windows each with an armchair, a chained lectern in the middle, hanging lights."""
        pen(z)
        bays(z, 'north', [z.P['bookcase'], z.P['bookcase'], 'library_scroll_rack'], pitch=1, start=1)
        bays(z, 'west', [z.P['bookcase'], 'library_globe', z.P['bookcase']], pitch=1, start=1)
        for x in range(z.x1 + 2, z.x2 - 2, 2):
            if z.put(x, z.z2, B(z.P['desk'], 'north'), pid=('desk', x, z.z2)):
                if R.isair(z.t.at(x, z.y + 2, z.z2)):
                    z.t.put(x, z.y + 2, z.z2, R.candle('', 2, True))
                z.put(x, z.z2 - 1, B(z.P['armchair'], 'south'), pid=('arm', x, z.z2 - 1))
        cx, cz = z.center()
        z.piece(cx, cz - 1, 'penitent_chained_lectern', 'west', access=(cx + 1, cz - 1))
        z.carpet([(x, cz + k) for x in range(z.x1 + 1, z.x2) for k in (0, 1)], 'brown_carpet')
        for x in (z.x1 + 2, z.x1 + 5):
            hang_light(z, x, cz)
        z.asked += 10
        return z

    def library(z):
        """Bookcase walls with a ladder, two reading desks with armchairs, a lectern; the archive chest in the east wall niche."""
        pen(z)
        for d in ('north', 'south'):
            bays(z, d, ['penitent_library_wall', 'penitent_bookcase', 'penitent_library_wall'], pitch=1, start=1)
        z.at_wall('penitent_library_ladder', 'west', 2)
        cx, cz = z.center()
        for o in (-2, 2):
            x = cx + o
            if z.put(x, cz, B(z.P['desk'], 'south'), pid=('desk', x, cz)):
                z.put(x, cz + 1, B(z.P['armchair'], 'north'), pid=('arm', x, cz + 1))
        z.carpet([(x, cz + k) for x in range(z.x1 + 1, z.x2) for k in (-1, 0, 1)], 'brown_carpet')
        for x in (cx - 3, cx + 3):
            hang_light(z, x, cz)
        z.asked += 8
        return z

    def infirmary(z):
        R.ward(pen(z))
        return z

    def lodging(z):
        R.bedchamber(pen(z))
        return z

    def ossuary(z):
        R.ossuary_hall(pen(z))
        return z

    def church(z):
        """What the pew rows leave: organ pipes on the chancel wall, confessionals and candle racks along both side walls, censers at the altar rail."""
        pen(z)
        for x in (z.x1 + 1, z.x1 + 3, z.x2 - 3, z.x2 - 1):
            z.piece(x, z.z1, 'organ_pipes', 'south', access=(x, z.z1 + 1))
        for d in ('west', 'east'):
            for i in (6, 11):
                z.at_wall('penitent_confessional', d, i)
            for i in (3, 9, 14):
                z.at_wall('penitent_candle_rack', d, i)
        for x in (z.x1 + 9, z.x2 - 9):
            z.piece(x, z.z1 + 3, 'penitent_saffron_censer', 'south', access=(x, z.z1 + 4))
        z.asked += 12
        return z

    for k, v in dict(mon_church=church, mon_cell=cell, mon_chapter=chapter, mon_refectory=refectory, mon_scriptorium=scriptorium, mon_library=library, mon_infirmary=infirmary,
                     mon_lodging=lodging, mon_ossuary=ossuary).items():
        R.RECIPES[k] = v


def build(t, g):
    stairs, prop, n, gothic_hall, curtain = g['stairs'], g['prop'], g['n'], g['gothic_hall'], g['curtain']
    SS, CS, SM = 'sandstone', 'cut_sandstone', 'smooth_sandstone'
    Dn = g['L']['dawn']

    def gravel(x1, z1, x2, z2):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                t.put(x, 0, z, 'gravel' if (x * 7 + z * 3) % 5 else 'coarse_dirt')
        t.air(x1, 1, z1, x2, 3, z2)

    def hall(x1, z1, x2, z2, h, floor=SM, axis='x'):
        gothic_hall(t, x1, z1, x2, z2, 1, h, SS, CS, Dn.pane, 'smooth_sandstone', SM, axis, 1, None, floor)

    def door(x1, z1, x2, z2, y2=3):
        t.air(x1, 1, z1, x2, y2, z2)

    # ---- roads
    gravel(5, 68, 67, 68)                                  # the lane inside the south wall
    gravel(5, 58, 67, 59)                                  # the lane between the cloister and the south buildings
    gravel(34, 60, 38, 67)                                 # the gate road through the south range
    gravel(14, 23, 25, 23)                                 # chapter house lane
    gravel(23, 8, 25, 23)                                  # lane along the west side of the church
    gravel(51, 23, 63, 23)                                 # lane under the north-east range
    gravel(51, 15, 52, 22)
    gravel(56, 11, 57, 22)                                 # lane to the bell tower door
    # ---- cloister arches
    door(35, 57, 38, 57, 4)                                # south arch
    door(22, 24, 23, 24, 3)                                # north-west arch
    door(51, 24, 52, 24, 3)                                # north-east arch
    # ---- the church's lay door on the west lane
    t.air(26, 1, 16, 26, 3, 17)
    # ---- the cells: two gabled blocks, each cell with a door into the cloister walk and a window on the outer wall
    for x0 in (CELLS_W, CELLS_E):
        west = x0 < 36
        t.air(x0, 1, 25, x0 + 7, 8, 57)
        for z in CELL_ZS:
            t.walls(x0, 1, z, x0 + 7, 5, z + 4, SS)
            t.fill(x0 + 1, 0, z + 1, x0 + 6, 0, z + 3, SM)
        t.fill(x0, 6, 25, x0 + 7, 6, 57, SM)
        for z in CELL_ZS:
            wx = x0 if west else x0 + 7
            t.air(wx, 2, z + 2, wx, 3, z + 2)
            t.put(wx, 2, z + 2, Dn.pane); t.put(wx, 3, z + 2, Dn.pane)       # outer window (2 high)
            dx = (x0 + 7, x0 + 8) if west else (x0 - 1, x0)
            t.air(dx[0], 1, z + 2, dx[1], 2, z + 2)                           # door through the cell wall and the cloister ring wall
        t.gable(x0, 25, x0 + 7, 57, 7, 'z', 'smooth_sandstone', SM, 1, 1, SS, Dn.pane)
    # ---- the chapter house
    hall(CHAPTER[0], CHAPTER[1], CHAPTER[2], CHAPTER[3], 7, CS)
    door(14, 22, 15, 22, 4)
    # ---- the south range: scriptorium | gate passage | library
    hall(*RANGE, 7, SM)
    t.fill(33, 1, 60, 33, 7, 67, SS)
    t.fill(39, 1, 60, 39, 7, 67, SS)
    door(33, 63, 33, 64, 3)
    door(39, 63, 39, 64, 3)
    door(34, 60, 38, 60, 5)
    door(34, 67, 38, 67, 5)
    t.chest(48, 1, 64, LOOT, 'west')                                         # the library's archive chest in the east wall
    # ---- refectory | kitchen
    hall(*REFECT, 6, SM)
    t.fill(16, 1, 60, 16, 6, 67, SS)
    door(16, 63, 16, 64, 3)
    door(14, 60, 15, 60, 3)
    door(19, 60, 19, 61, 2)
    # ---- infirmary | the abbot's lodging
    hall(*INFIRM, 6, SM)
    t.fill(60, 1, 60, 60, 6, 67, SS)
    door(60, 63, 60, 64, 3)
    door(55, 60, 56, 60, 3)
    door(63, 60, 64, 60, 3)
    t.chest(66, 1, 64, LOOT, 'west')                                         # the abbot's strongbox in his lodging
    # ---- ossuary house and its antechamber
    hall(*OSSUARY, 6, SM)
    t.fill(59, 1, 17, 66, 6, 17, SS)
    door(62, 22, 63, 22, 3)
    door(62, 17, 63, 17, 3)
    t.chest(62, 1, 9, LOOT, 'south')                                         # the relic chest at the far wall of the ossuary
    # ---- the bell tower: floors, stairs, a door in the east face, the bell under the belfry roof
    bx, bz = BELL
    t.air(bx + 1, 1, bz + 1, bx + 5, 36, bz + 5)
    TB.shell(t, bx + 1, bz + 1, bx + 5, bz + 5, LEVELS, SM, 'sandstone')
    t.air(bx + 6, 1, 11, bx + 6, 2, 11)
    t.put(bx + 3, 34, bz + 3, 'bell|attachment=ceiling,facing=north')
    for y in (3, 8, 13, 18, 23, 28):
        t.lancet('z', bx, bz + 3, y, 2, Dn.pane, 1, None, -1)
    drums(t, g)
    return t


# ---------------------------------------------------------------- the four corner drums of the curtain wall (round 8)
DRUMS = {
    # name: (centre, ground room, upper room)
    'nw': ((3, 3), 'storeroom', 'grain_loft'),
    'ne': ((70, 3), 'bell_rope', 'ringers_rest'),
    'sw': ((3, 70), 'penance', 'confessional_loft'),
    'se': ((70, 70), 'guard', 'lookout'),
}
YARD = (36, 36)
DIRS4 = ((1, 0, 'east'), (-1, 0, 'west'), (0, 1, 'south'), (0, -1, 'north'))


def _isair(c):
    return c is None or c == 'air' or c.startswith('air')


def drums(t, g):
    """Every corner drum of the curtain wall becomes rooms: a storeroom with a grain loft, the bell-rope room with the ringers' rest, a penance cell with a
    confessional loft, a guard room under the lookout. Each has a door onto the cloister yard, a ladder through the floor slab (y5) to the upper room
    (y6..10), and its lights; the lookout also has arrow slits on all four sides."""
    import rooms as R
    from structures import door
    out = []
    for key, ((cx, cz), low, up) in DRUMS.items():
        cells = set()
        stack = [(cx, cz)]
        while stack:                                                   # the inside of the drum at y2: air within 3 cells of the centre
            x, z = stack.pop()
            if (x, z) in cells or not _isair(t.b.get((x, 2, z))) or (x - cx) ** 2 + (z - cz) ** 2 > 9:
                continue
            cells.add((x, z))
            stack += [(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]
        if len(cells) < 9:
            continue
        # the door: a wall cell of the ring with drum air on one side and open yard (air above a floor) on the other, nearest the yard
        best = None
        for (x, z) in cells:
            for dx, dz, f in DIRS4:
                if (x + dx, z + dz) in cells:
                    continue
                for k in (1, 2, 3):                                    # a wall one to three cells thick
                    o = (x + (k + 1) * dx, z + (k + 1) * dz)
                    if _isair(t.b.get((o[0], 2, o[1]))) and _isair(t.b.get((o[0], 3, o[1]))) and t.b.get((o[0], 0, o[1])) not in (None, 'air') \
                            and all(not _isair(t.b.get((x + j * dx, 2, z + j * dz))) for j in range(1, k + 1)):
                        d = (o[0] - YARD[0]) ** 2 + (o[1] - YARD[1]) ** 2 + 30 * k
                        if best is None or d < best[0]:
                            best = (d, (x, z), (x + k * dx, z + k * dz), f, k)
                        break
        if best is None:
            print('  drum without a door', key)
            continue
        _, inner, w, face, thick = best
        for (x_, z_) in cells:                                         # the drum's inside is air, listed (an unlisted cell would take the terrain's block)
            for y_ in range(1, 16):
                if t.b.get((x_, y_, z_)) is None:
                    t.b[(x_, y_, z_)] = 'air'
        print('  drum', key, 'door', w, face, 'through', thick, 'inner', inner)
        ex, ez = {'east': 1, 'west': -1}.get(face, 0), {'south': 1, 'north': -1}.get(face, 0)
        for j in (1, 2):                                               # the yard in front of the door: listed air, never terrain
            for y_ in (1, 2, 3):
                if t.b.get((w[0] + ex * j, y_, w[1] + ez * j)) is None:
                    t.b[(w[0] + ex * j, y_, w[1] + ez * j)] = 'air'
        for j in range(1, thick + 1):
            for y in (1, 2, 3):
                t.b[(inner[0] + {'east': 1, 'west': -1}.get(face, 0) * j, y, inner[1] + {'south': 1, 'north': -1}.get(face, 0) * j)] = 'air'
        t.b[(w[0], 1, w[1])] = door('spruce', face, 'lower')
        t.b[(w[0], 2, w[1])] = door('spruce', face, 'upper')
        ring = sorted(c for c in cells if any((c[0] + dx, c[1] + dz) not in cells for dx, dz, _ in DIRS4))
        keep = {inner} | {(inner[0] + dx, inner[1] + dz) for dx, dz, _ in DIRS4}        # the cells before the door stay clear
        # the ladder cell: a wall-side cell far from the door
        far = max((c for c in ring if c not in keep), key=lambda c: (c[0] - inner[0]) ** 2 + (c[1] - inner[1]) ** 2)
        lf = next((f for dx, dz, f in DIRS4 if (far[0] - dx, far[1] - dz) not in cells and (far[0] + dx, far[1] + dz) in cells), 'north')   # faces away from its wall
        away = {'east': 'west', 'west': 'east', 'south': 'north', 'north': 'south'}
        lface = lf
        for y in range(1, 7):
            t.b[(far[0], y, far[1])] = f'ladder|facing={lface}'
        t.b[(far[0], 5, far[1])] = f'ladder|facing={lface}'
        keep.add(far)
        keep |= {(far[0] + {'east': 1, 'west': -1}.get(lface, 0), far[1] + {'south': 1, 'north': -1}.get(lface, 0))}      # the cell in front of the ladder
        free = [c for c in ring if c not in keep]

        def put_wall(c, name_, ycell=1, facing=None):
            # place a prop against the wall on cell c, facing the room
            for dx, dz, f in DIRS4:
                if (c[0] + dx, c[1] + dz) not in cells:
                    face = away[f] if facing is None else facing
                    t.b[(c[0], ycell, c[1])] = R.B(name_, face) if R.have(name_) else name_
                    return True
            return False

        def lamp(cx_, cz_, y_top):
            for y in (y_top, y_top - 1):
                t.b[(cx_, y, cz_)] = 'iron_chain|axis=y'
            t.b[(cx_, y_top - 2, cz_)] = 'soul_lantern|hanging=true'

        # ground room
        items = {
            'storeroom': ['wine_rack', 'street_crate_stack', 'barrel|facing=up', 'street_barrel_stack', 'wine_rack', 'barrel|facing=up', 'street_crate_stack'],
            'bell_rope': ['penitent_candle_rack', 'bench', 'penitent_candle_rack', 'bench'],
            'penance': ['penitent_monk_cot', 'penitent_kneeler', 'penitent_candle_rack', 'skull_candles', 'penitent_kneeler'],
            'guard': ['weapon_rack', 'street_crate_stack', 'weapon_rack', 'barrel|facing=up'],
        }[low]
        step = max(1, len(free) // (len(items) + 1))
        for i, nm in enumerate(items):
            c = free[(i * step + 1) % len(free)]
            if nm == 'bench':
                for dx, dz, f in DIRS4:
                    if (c[0] + dx, c[1] + dz) not in cells:
                        t.b[(c[0], 1, c[1])] = f'spruce_stairs|facing={away[f]},half=bottom'
                        break
            elif '|' in nm:
                t.b[(c[0], 1, c[1])] = nm if 'facing=up' in nm else nm
            else:
                put_wall(c, nm)
        if low == 'bell_rope':                                       # the rope: a chain from the floor above down to a wooden handle, a bell on its plinth
            for y in range(3, 6):
                t.b[(cx, y, cz)] = 'iron_chain|axis=y'
            t.b[(cx, 2, cz)] = 'dark_oak_fence'
            t.b[(cx, 5, cz)] = 'iron_chain|axis=y'
            t.b[(cx, 1, cz)] = 'chiseled_polished_blackstone'
            t.b[(cx, 2, cz)] = R.B('bloodbell', 'north') if R.have('bloodbell') else 'bell|attachment=floor,facing=north'
            for y in (3, 4):
                t.b[(cx, y, cz)] = 'iron_chain|axis=y'
        elif low == 'penance':
            far2 = free[len(free) // 2]
            for y in (3, 4):                                         # manacles on the wall
                for dx, dz, f in DIRS4:
                    if (far2[0] + dx, far2[1] + dz) not in cells:
                        t.b[(far2[0], y, far2[1])] = 'iron_chain|axis=y'
                        break
            t.b[(cx, 1, cz)] = 'black_carpet'
        elif low == 'storeroom':
            t.b[(cx, 1, cz)] = R.B('street_crate_stack', 'north') if R.have('street_crate_stack') else 'barrel|facing=up'
        elif low == 'guard':
            t.b[(cx, 1, cz)] = 'dark_oak_slab|type=bottom'
            t.b[(cx, 2, cz)] = 'candle|candles=3,lit=true' if False else 'air'
        lamp(cx, cz, 4)
        # the floor slab and the upper room
        for c in cells:
            if c != far:
                pass
        t.b[(far[0], 5, far[1])] = f'ladder|facing={lface}'
        up_items = {
            'grain_loft': ['street_crate_stack', 'barrel|facing=up', 'street_crate_stack', 'street_barrel_stack', 'barrel|facing=up'],
            'ringers_rest': ['bench', 'penitent_candle_rack', 'bench', 'penitent_candle_rack'],
            'confessional_loft': ['penitent_kneeler', 'penitent_candle_rack', 'penitent_kneeler', 'skull_candles'],
            'lookout': ['bench', 'weapon_rack', 'bench'],
        }[up]
        for i, nm in enumerate(up_items):
            c = free[(i * step + 2) % len(free)]
            if c == far:
                continue
            if nm == 'bench':
                for dx, dz, f in DIRS4:
                    if (c[0] + dx, c[1] + dz) not in cells:
                        t.b[(c[0], 6, c[1])] = f'spruce_stairs|facing={away[f]},half=bottom'
                        break
            elif '|' in nm:
                t.b[(c[0], 6, c[1])] = nm
            else:
                put_wall(c, nm, 6)
        lamp(cx, cz, 10)
        if up == 'lookout':                                            # arrow slits on the four sides at y8..9
            for dx, dz, f in DIRS4:
                for k in range(2, 6):
                    p = (cx + dx * k, cz + dz * k)
                    if not _isair(t.b.get((p[0], 8, p[1]))):
                        t.b[(p[0], 8, p[1])] = 'iron_bars'
                        t.b[(p[0], 9, p[1])] = 'iron_bars'
                        break
        out.append((key, low, up, len(cells)))
    return out
