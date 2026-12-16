"""Round 8 additions to open-air singles. Each function is called from the end of its generator in structures.py (before `return t`) and only adds
cells: it never touches the arena geometry or the boss lair.

  bloodmaw(t, g)     four corner lookouts on the palisade (ladder up, platform, brazier and banner), cauldrons at the cook fires with spits, hide racks,
                     and the warlord's hidden cache under his tent (a trapdoor in the floor, a ladder, a short tunnel, a vault with a chest)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from structures import st, stairs, slab, prop, n  # noqa: E402


def _free(t, x, y, z):
    c = t.b.get((x, y, z))
    return c is None or c == 'air'


def bloodmaw(t, g):
    G = 6
    B = g['L']['bloodmaw']
    # ---- lookouts on the four corners of the palisade
    for cx, cz, side in ((2, 2, 'south'), (45, 2, 'south'), (2, 45, 'north'), (45, 45, 'north')):
        dz = 1 if side == 'south' else -1
        t.air(cx - 1, G + 1, cz - 1, cx + 1, G + 9, cz + 1)
        for x, z in ((cx - 1, cz - 1), (cx + 1, cz - 1), (cx - 1, cz + 1), (cx + 1, cz + 1)):
            t.fill(x, G + 1, z, x, G + 6, z, 'stripped_acacia_log')
        t.fill(cx, G + 1, cz, cx, G + 6, cz, 'stripped_acacia_log')                       # the mast the ladder hangs on
        for x in range(cx - 1, cx + 2):
            for z in range(cz - 1, cz + 2):
                t.put(x, G + 6, z, 'acacia_planks')
        t.put(cx, G + 6, cz + dz, 'air')                                                      # the hatch
        for y in range(G + 1, G + 7):
            t.put(cx, y, cz + dz, f'ladder|facing={side}')
        for x in range(cx - 1, cx + 2):
            for z in range(cz - 1, cz + 2):
                if (x in (cx - 1, cx + 1) or z in (cz - 1, cz + 1)) and (x, z) != (cx, cz + dz):
                    t.put(x, G + 7, z, 'acacia_fence')
        t.put(cx, G + 7, cz, 'campfire|lit=true')
        t.put(cx - 1, G + 8, cz - dz, B.banner('south'))
        for x, z in ((cx - 1, cz - 1), (cx + 1, cz - 1), (cx - 1, cz + 1), (cx + 1, cz + 1)):
            t.put(x, G + 8, z, 'pointed_dripstone|thickness=tip,vertical_direction=up')
    # ---- cook fires: a cauldron and a spit with the meat, a chopping block
    for fx, fz in ((10, 24), (37, 28)):
        s = 1 if fx < 20 else -1
        for dz in (-1, 1):
            if _free(t, fx, G + 1, fz + dz):
                t.put(fx, G + 1, fz + dz, 'acacia_fence')
        t.put(fx, G + 2, fz - 1, 'acacia_fence') if _free(t, fx, G + 2, fz - 1) else None
        t.put(fx, G + 2, fz + 1, 'acacia_fence') if _free(t, fx, G + 2, fz + 1) else None
        t.put(fx + s * 3, G + 1, fz - 1, 'cauldron')
        t.put(fx + s * 3, G + 1, fz + 1, 'barrel|facing=up')
        t.put(fx + s * 4, G + 1, fz, 'smoker|facing=' + ('west' if s > 0 else 'east') + ',lit=true')
    # ---- hide racks: two posts and a rail with a stretched hide, in a row on the south-west
    for x1, z1 in ((20, 38), (14, 36)):
        for z in range(z1, z1 + 4, 3):
            if all(_free(t, x1 + k, G + 1, z) for k in range(5)):
                for k in (0, 4):
                    t.fill(x1 + k, G + 1, z, x1 + k, G + 3, z, 'acacia_fence')
                for k in range(1, 4):
                    t.put(x1 + k, G + 3, z, 'acacia_fence|east=true,west=true' if False else 'acacia_slab|type=top')
                    t.put(x1 + k, G + 2, z, 'orange_carpet' if False else 'brown_wool' if k % 2 else 'orange_wool')
    # ---- the hidden cache under the warlord's tent
    # hatch in the tent floor at (28, 5), ladder shaft down, tunnel west to a vault x19..25, z4..8, y2..4 (floor block y1)
    t.air(28, 2, 5, 28, G - 1, 5)
    for y in range(2, G):
        t.put(28, y, 5, 'ladder|facing=west')
    t.fill(29, 1, 4, 29, G, 6, 'red_sandstone')
    t.put(28, G, 5, 'spruce_trapdoor|facing=north,half=bottom,open=false')
    t.put(28, 1, 5, 'cut_red_sandstone')
    t.air(26, 2, 5, 27, 4, 5)
    t.fill(26, 1, 5, 27, 1, 5, 'cut_red_sandstone')
    t.room(18, 1, 3, 25, 5, 9, 'red_sandstone', 'cut_red_sandstone', 'red_sandstone')
    t.air(19, 2, 4, 24, 4, 8)
    t.air(25, 2, 5, 25, 4, 5)
    for z in range(4, 9):
        t.put(19, 2, z, n('fur_block'))                                  # a heap of pelts to sleep on, where the warlord keeps his own counsel
    t.chest(24, 2, 6, 'bloodmaw_camp', 'west')
    t.put(24, 2, 4, 'barrel|facing=up')
    t.put(24, 2, 8, 'barrel|facing=up')
    t.put(21, 2, 4, B.lantern('south'))
    t.put(21, 2, 8, B.lantern('north'))
    t.put(22, 4, 6, 'iron_chain|axis=y')
    t.put(22, 3, 6, 'lantern|hanging=true')
    t.put(29, 2, 5, 'skeleton_skull|rotation=4')
    # the hint: a skull pile and a hide drum beside the hatch in the tent
    t.put(29, G + 1, 4, 'skeleton_skull|rotation=12')
    t.put(29, G + 1, 6, 'bone_block')
    t.put(27, G + 1, 5, 'air')
    t.put(28, G + 1, 5, 'air')


def longship(t, g, info, cz):
    """The beached drakkar gets a boarding gangway amidships (stairs from the sand up and over the rail, a chute of stairs down into the hull), rails
    and lanterns on it, crates and a lantern at the hold, a stern canopy with a bunk and a second chest, and a defined base under every spawner."""
    G = g['G'] if 'G' in g else 6
    mast_x = info['mast'][0]
    gx = mast_x - 5                                  # the gangway leaves the sand on the landward (low z) side, two blocks wide
    # the climb: from the seabed at z1 up to the rail at z9 (the gunwale's height is read from the hull), then down into the hull z10..z12
    yg = max(y for y in range(8, 24) if 'stripped_dark_oak_log' in str(t.at(gx, y, 9)))
    levels = [(z, yg - (9 - z), 'south') for z in range(1, 10)] + [(10, yg - 2, 'north'), (11, yg - 3, 'north'), (12, yg - 4, 'north')]
    for z, y, f in levels:
        for x in (gx, gx + 1):
            for yy in range(y + 1, y + 4):
                t.put(x, yy, z, 'air')
            t.put(x, y, z, f'spruce_stairs|facing={f},half=bottom,shape=straight')
            if f == 'south' and z <= 7:                                   # pilings under the climb
                for yy in range(y - 1, 6, -1):
                    if t.at(x, yy, z) in (None, 'air'):
                        t.put(x, yy, z, 'stripped_spruce_log|axis=y')
    for z, y, f in levels:
        if z <= 8:
            for x in (gx - 1, gx + 2):                                    # rails and their posts
                t.put(x, y + 1, z, 'spruce_fence')
                if z % 2 == 1:
                    for yy in range(y, 6, -1):
                        if t.at(x, yy, z) in (None, 'air'):
                            t.put(x, yy, z, 'spruce_fence')
    for x in (gx - 1, gx + 2):
        t.put(x, 9, 1, 'spruce_fence'); t.put(x, 10, 1, 'lantern|hanging=false')
    # a centre aisle through the thwarts (benches) so the crew's hold can be walked from bow to stern
    for x in range(5, 40):
        for z in (cz - 1, cz, cz + 1):
            for y in range(9, 16):
                if 'spruce_slab' in str(t.at(x, y, z)) and 'type=top' in str(t.at(x, y, z)):
                    t.put(x, y, z, 'air')
    # the hold: crates, rope coils and a hanging lantern by the loot chest
    cx = info['mast'][0] + 8
    for dz in (-2, 2):
        t.put(cx - 2, 11, cz + dz, 'barrel|facing=up')
    t.put(cx + 2, 11, cz - 1, 'hay_block')
    t.put(cx + 1, 11, cz + 1, 'barrel|facing=up')
    t.put(cx, 14, cz, 'iron_chain|axis=y')
    t.put(cx, 13, cz, 'lantern|hanging=true')
    # a base under each spawner: cleared air to the sides and a plank plinth
    for (x, y, z), tile in list(t.tiles.items()):
        if 'spawner' in str(tile.get('id', '')):
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if (dx, dz) != (0, 0):
                        for yy in (y, y + 1):
                            if t.at(x + dx, yy, z + dz) not in (None, 'air') and 'plank' not in str(t.at(x + dx, yy, z + dz)) and 'slab' not in str(t.at(x + dx, yy, z + dz)):
                                t.put(x + dx, yy, z + dz, 'air')
                        t.put(x + dx, y - 1, z + dz, 'dark_oak_slab|type=bottom')
            t.put(x, y - 1, z, 'chiseled_stone_bricks')


def trunk_stair(t, cx, cz, top):
    """A spiral stair inside the hollow trunk: the ring of cells at radius 2.6 ordered by angle, one step up per cell (a flat landing where two
    neighbours in the order touch only at a corner), 3 blocks of head room, hugging the inner wall; it ends on the canopy platform at y=top."""
    import math
    cells = []
    for x in range(cx - 4, cx + 5):
        for z in range(cz - 4, cz + 5):
            if abs(math.hypot(x - cx, z - cz) - 2.6) <= .55:
                cells.append((math.atan2(z - cz, x - cx), x, z))
    cells.sort()
    ring = [(x, z) for _, x, z in cells]
    # walk it from the south (the door side) counter-clockwise, inserting corner cells where two neighbours are diagonal
    start = min(range(len(ring)), key=lambda i: (ring[i][0] - cx) ** 2 + (ring[i][1] - (cz + 3)) ** 2)
    ring = ring[start:] + ring[:start]
    path = []
    for i, c in enumerate(ring):
        path.append(c)
        n_ = ring[(i + 1) % len(ring)]
        if abs(n_[0] - c[0]) + abs(n_[1] - c[1]) == 2:
            path.append((n_[0], c[1]) if (n_[0], c[1]) not in ring else (c[0], n_[1]))
    del _EXIT[:]
    y = 1
    i = 0
    flats = {path[j] for j in range(len(path)) if j and abs(path[j][0] - path[j - 1][0]) + abs(path[j][1] - path[j - 1][1]) == 1 and path[j] not in ring}
    while y <= top - 1:
        x, z = path[i % len(path)]
        nx, nz = path[(i + 1) % len(path)]
        dx, dz = nx - x, nz - z
        f = 'east' if dx > 0 else 'west' if dx < 0 else 'south' if dz > 0 else 'north'
        t.put(x, y, z, f'dark_oak_stairs|facing={f},half=bottom,shape=straight')
        t.put(x, y - 1, z, 'stripped_dark_oak_wood') if y > 1 else None
        for h in range(1, 4):
            t.put(x, y + h, z, 'air')
        _EXIT.append((x, z, y))
        y += 1
        i += 1


_EXIT = []


def trunk_exit(t, top):
    """Opens the canopy platform above the last steps of the trunk stair (called after the platform and its branches are built)."""
    for x, z, y in _EXIT:
        if y >= top - 4:
            for h in range(1, 4):
                t.put(x, y + h, z, 'air')
    del _EXIT[:]
