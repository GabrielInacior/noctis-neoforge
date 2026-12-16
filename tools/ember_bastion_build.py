"""Ember Bastion, rebuilt as a real fortress (the Dawn Order's forward keep): `python tools/ember_bastion_build.py` writes structure/ember_bastion.nbt.

The old template (a timbered hall and two tiny towers inside a fence, built by the minified `site()` in world2.py) is replaced here. world2.py still writes
the structure's worldgen JSON, template pool, loot table and the 'sanctuaries' structure set; this builder only rewrites the NBT (generate.py runs it right
after structures.py, so it wins over world2's template). 41 x 41 blocks, 38 high, one piece (well under the 128-block jigsaw limit).

    towers       four 9x9 corner towers, 7x7 inside, four storeys of 7 (a straight flight per storey, tower_build.shell): forge tower (NW), armoury tower
                 (NE), ember vault tower (SW: iron door, treasury), watch tower (SE). Doors to the court at the foot, to the wall-walk at level 7.
    curtain wall 4 thick, walk 2 wide at y7 with merlons and an inner parapet, gate in the south wall (x18-22) with a portcullis and murder holes.
    keep         north side (x11-29, z5-22): great hall below (dais and throne at the north end, tables and hearth), a stair up the east wall to a gallery
                 corridor with four chambers (war room, bedchamber, scriptorium, guest chamber), hip roof.
    court        barracks wing (west) with a mess and a dormitory, an open smithy with the forge pit (east), a well and a practice yard, archery butts.

Rooms are listed in ZONES for tools/single_zones.py (furnished after the NBT is loaded, with the same recipes as a dungeon room).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tower_build as TB  # noqa: E402

N, SY = 41, 40
LEVELS = [0, 7, 14, 21, 28]
TOWERS = {'NW': (1, 1), 'NE': (31, 1), 'SW': (1, 31), 'SE': (31, 31)}
KINDS = {'NW': ['forge_hall', 'ore_store', 'laboratory', 'watch_room'],
         'NE': ['armory', 'barracks', 'bedchamber', 'watch_room'],
         'SW': ['treasury', 'bedchamber', 'war_room', 'watch_room'],
         'SE': ['barracks', 'kitchen', 'shrine', 'watch_room']}
KEEP = (11, 5, 29, 22)                       # outer box of the keep
UP_Y = 9                                     # the slab of the gallery floor
STAIR_X = 28                                 # the flight along the east wall of the hall, z21 -> z13
LOOT = 'noctis:ember_bastion'


class _Null:
    def put(self, *a):
        pass


def tower_rows(name):
    """(door row to the court at the foot, door row to the north/south curtain walk, door column to the east/west curtain walk)."""
    x0, z0 = TOWERS[name]
    north, west = z0 == 1, x0 == 1
    return (z0 + 5 if north else z0 + 3, z0 + 2 if north else z0 + 6, x0 + 2 if west else x0 + 6)


def layout(name):
    x0, z0 = TOWERS[name]
    return TB.shell(_Null(), x0 + 1, z0 + 1, x0 + 7, z0 + 7, LEVELS, 'x', 'x')


def tower_door_cells(name):
    """Inside cells a room has to keep free: the court door at the foot, the walk doors at level 7 and the walks to them."""
    x0, z0 = TOWERS[name]
    rowB, rowA, colC = tower_rows(name)
    return {0: [(x, rowB) for x in range(x0 + 1, x0 + 8)],
            7: [(x, rowA) for x in range(x0 + 1, x0 + 8)] + [(colC, z) for z in range(z0 + 1, z0 + 8)]}


BARRACKS = (11, 25, 17, 34)                  # outer box of the barracks wing
SMITHY = (23, 24, 35, 30)                    # outer box of the smithy
PIT = (27, 25, 31, 29)                       # ring of the forge pit


def zones():
    out = []
    for name in TOWERS:
        out += layout(name).rooms(KINDS[name], tower_door_cells(name))
    stair = [(STAIR_X, z) for z in range(13, 22)] + [(STAIR_X - 1, z) for z in range(15, 22)]
    out += [(12, 6, 28, 10, 0, 'ember_dais', {'h': 7, 'hard': stair}),
            (12, 11, 28, 21, 0, 'ember_hall', {'h': 7, 'hard': stair + [(x, z) for x in (19, 20, 21) for z in (19, 20, 21)]})]
    out += [(12, 12, 28, 14, UP_Y, 'ember_gallery', {'h': 6, 'hard': [(STAIR_X, 13), (STAIR_X - 1, 13), (STAIR_X, 12), (STAIR_X, 14), (STAIR_X - 1, 14)]}),
            (12, 6, 19, 10, UP_Y, 'war_room', {'h': 6, 'hard': [(16, 10), (17, 10), (16, 9)]}),
            (21, 6, 28, 10, UP_Y, 'bedchamber', {'h': 6, 'hard': [(24, 10), (25, 10), (24, 9)]}),
            (12, 16, 19, 21, UP_Y, 'scriptorium', {'h': 6, 'hard': [(16, 16), (17, 16), (16, 17)]}),
            (21, 16, 27, 21, UP_Y, 'bedchamber', {'h': 6, 'hard': [(24, 16), (25, 16), (24, 17)]})]
    out += [(12, 26, 16, 28, 0, 'kitchen', {'h': 4, 'hard': [(14, 26), (14, 27), (14, 28), (13, 28), (15, 28)]}),
            (12, 30, 16, 33, 0, 'barracks', {'h': 4, 'hard': [(14, 30), (14, 31), (13, 30), (15, 30)]}),
            (24, 25, 34, 29, 0, 'ember_smithy', {'h': 6, 'hard': [(x, z) for x in range(27, 32) for z in range(25, 30)] + [(x, 25) for x in range(24, 35)]})]
    return out


def register():
    """The bastion's own recipes (rooms.RECIPES): the throne dais, the feasting floor and the gallery."""
    import rooms as R
    if 'ember_hall' in R.RECIPES:
        return

    def gallery(z):
        z.carpet([(x, 13) for x in range(z.x1, z.x2 + 1)])
        R.bays(z, 'north', [('banner', 4), z.P['brazier'], ('banner', 4), z.P['statue']], pitch=3, start=1)
        R.bays(z, 'south', [('banner', 4), z.P['brazier']], pitch=3, start=2)
        for x in (16, 24):
            R.hang_light(z, x, 13)

    def smithy(z):
        """The open smithy round the forge pit: coal bins, ingot racks and crucibles along the back wall, an anvil and bellows on each side wall."""
        R.bays(z, 'south', ['cinder_coal_bin', 'cinder_ingot_rack', 'cinder_crucible', 'cinder_coal_bin', 'cinder_ingot_rack'], pitch=2, start=0)
        R.bays(z, 'west', ['cinder_anvil_stand', 'cinder_bellows', 'cinder_ingot_rack'], pitch=2, start=1)
        R.bays(z, 'east', ['cinder_anvil_stand', 'cinder_crucible', 'cinder_bellows'], pitch=2, start=1)
        for x in (25, 33):
            R.hang_light(z, x, 27)

    R.RECIPES['ember_smithy'] = smithy
    R.RECIPES['ember_dais'] = R.throne_hall
    R.RECIPES['ember_hall'] = R.feast_hall
    R.RECIPES['ember_gallery'] = gallery


def build():
    import structures as SK
    from structures import n, st, stairs, T
    from nbtlib import Compound, String
    Dn = SK.L['dawn']
    t = T('ember_bastion', N, SY, N, 0, 8266)
    r = t.r
    WALL = [('tuff_bricks', 6), ('deepslate_bricks', 3), ('stone_bricks', 2), ('cracked_deepslate_bricks', 1), ('polished_andesite', 1)]
    ks, ws = [a for a, _ in WALL], [b for _, b in WALL]

    def wall(x=0, y=0, z=0):
        return r.choices(ks, ws)[0]

    TRIM, BEAM, PLANK, FLOOR, GLASS, BB = 'polished_blackstone_brick', 'dark_oak_log', 'dark_oak_planks', 'spruce_planks', 'orange_stained_glass_pane', 'polished_blackstone_bricks'
    PW = 'polished_blackstone_brick_wall'
    t.trim, t.jamb = TRIM, BB

    def loot_chest(x, y, z, facing, barrel=False):
        if barrel:
            t.put(x, y, z, st('barrel', facing='up'))
            t.tiles[(x, y, z)] = Compound(id=String('minecraft:barrel'), LootTable=String(LOOT))
        else:
            t.put(x, y, z, st('chest', facing=facing, type='single'))
            t.tiles[(x, y, z)] = Compound(id=String('minecraft:chest'), LootTable=String(LOOT))

    t.air(0, 1, 0, N - 1, SY - 2, N - 1)                           # the whole box is cleared: trees and hills on the site never poke into the court
    # ---- ground: flagstones, a paved road from the gate to the keep door
    for x in range(N):
        for z in range(N):
            t.put(x, 0, z, r.choice(['stone_bricks', 'cobblestone', 'polished_andesite', 'cracked_stone_bricks', 'gravel']))
    for z in range(23, 41):
        for x in range(18, 23):
            t.put(x, 0, z, 'polished_andesite' if x != 20 else BB)
    # ---- curtain walls: 4 thick, walk at y7, outer merlons, inner parapet
    def curtain(x1, z1, x2, z2, outer, inner, along):
        """along: 'x' for a wall running east-west (outer/inner are z), 'z' for one running north-south (outer/inner are x)."""
        t.fill(x1, 1, z1, x2, 7, z2, wall)
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                u, v = (z, x) if along == 'x' else (x, z)
                if u == outer:
                    t.put(x, 8, z, wall)
                    if v % 2 == 0:
                        t.put(x, 9, z, wall)
                elif u == inner:
                    t.put(x, 8, z, PW)
                else:
                    t.put(x, 7, z, 'stone_bricks' if r.random() < .8 else 'smooth_stone')
    curtain(10, 1, 30, 4, 1, 4, 'x')
    curtain(10, 36, 30, 39, 39, 36, 'x')
    curtain(1, 10, 4, 30, 1, 4, 'z')
    curtain(36, 10, 39, 30, 39, 36, 'z')
    # ---- the gate: an arch through the south wall, a raised portcullis, murder holes, pilasters
    for x in range(18, 23):
        t.air(x, 1, 36, x, 5, 39)
        for z in range(36, 40):
            t.put(x, 6, z, BB if z in (36, 39) else wall)
    for z in range(36, 40):
        for x in (17, 23):
            t.fill(x, 1, z, x, 7, z, BB)
    for x in range(18, 23):
        t.put(x, 5, 37, 'iron_bars')
        t.put(x, 4, 37, 'iron_bars')
        t.put(x, 3, 37, 'pointed_dripstone|thickness=tip,vertical_direction=down')
    for x in (19, 21):
        t.put(x, 5, 38, 'lantern|hanging=true')
    t.put(20, 5, 38, 'iron_bars')
    t.put(18, 5, 38, 'iron_bars'); t.put(22, 5, 38, 'iron_bars')
    for x in (17, 23):
        t.fill(x, 8, 39, x, 11, 39, BB)
        t.put(x, 12, 39, 'lantern|hanging=false')
    # ---- the four towers
    def tower(name):
        x0, z0 = TOWERS[name]
        x1, z1, x2, z2 = x0, z0, x0 + 8, z0 + 8
        west, north = x0 == 1, z0 == 1
        t.walls(x1, 1, z1, x2, 29, z2, wall)
        t.air(x1 + 1, 1, z1 + 1, x2 - 1, 28, z2 - 1)
        for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
            t.fill(x, 1, z, x, 29, z, BEAM)
        for y in (7, 14, 21):
            SK.band(t, x1, z1, x2, z2, y, BB)
        TB.shell(t, x0 + 1, z0 + 1, x0 + 7, z0 + 7, LEVELS, FLOOR, 'spruce')
        for x in range(x1, x2 + 1):                                  # the parapet course: alternate merlons
            for z in range(z1, z2 + 1):
                if (x in (x1, x2) or z in (z1, z2)) and (x + z) % 2 == 0:
                    t.put(x, 29, z, 'air')
        t.fill(x1 + 1, 28, z1 + 1, x2 - 1, 28, z2 - 1, FLOOR)         # the roof deck (also the ceiling of the top room)
        SK.corbel_ring(t, x1, z1, x2, z2, 27, TRIM)
        top = t.hip(x1, z1, x2, z2, 30, 'dark_oak', PLANK, 1, 1)
        t.put(x1 + 4, top, z1 + 4, PW)
        t.put(x1 + 4, top + 1, z1 + 4, 'lightning_rod')
        for lv in LEVELS[:-1]:
            y = lv + 3
            o = 1 if lv else 0                                         # no sills at ground level: they would stand in the lane beside the wall
            t.lancet('x', z1, x1 + 4, y, 3, GLASS, 1, None, -o)
            t.lancet('x', z2, x1 + 4, y, 3, GLASS, 1, None, o)
            t.lancet('z', x1, z1 + 4, y, 3, GLASS, 1, None, -o)
            t.lancet('z', x2, z1 + 4, y, 3, GLASS, 1, None, o)
        rowB, rowA, colC = tower_rows(name)
        wx = x2 if west else x1                                      # the wall that faces the court and the north / south curtain
        t.door2(wx, 1, rowB, 'dark_oak', 'east' if west else 'west')
        t.put(wx, 3, rowB, BB)
        for dy in (8, 9):
            t.put(wx, dy, rowA, 'air')
        t.put(wx, 10, rowA, stairs(TRIM, 'west' if west else 'east', 'top'))
        zw = z2 if north else z1                                     # the wall that faces the east / west curtain
        for dy in (8, 9):
            t.put(colC, dy, zw, 'air')
        t.put(colC, 10, zw, stairs(TRIM, 'north' if north else 'south', 'top'))
    for name in TOWERS:
        tower(name)
    # the vault door: iron, facing the court
    t.door2(9, 1, 34, 'iron', 'east')
    loot_chest(8, 1, 36, 'west')
    loot_chest(8, 1, 32, 'west')
    loot_chest(8, 8, 6, 'west')                                       # the forge tower's ore store
    # ---- the keep
    kx1, kz1, kx2, kz2 = KEEP
    t.fill(kx1, 1, kz1, kx2, 17, kz2, wall)
    t.air(kx1 + 1, 1, kz1 + 1, kx2 - 1, 16, kz2 - 1)
    for x in (kx1, 17, 23, kx2):                                     # pilasters on the south face and sides
        t.fill(x, 1, kz2 + 1, x, 16, kz2 + 1, BEAM) if x in (kx1, kx2) else None
        t.fill(x, 1, kz2, x, 17, kz2, BEAM)
    for z in (kz1 + 6, kz1 + 11):
        for x in (kx1, kx2):
            t.fill(x, 1, z, x, 17, z, BEAM)
    for y in (UP_Y, 17):
        SK.band(t, kx1, kz1, kx2, kz2, y, BB)
    for x in range(kx1 + 1, kx2):
        for z in range(kz1 + 1, kz2):
            t.put(x, 0, z, r.choice(['polished_andesite', 'stone_bricks', 'polished_blackstone_bricks']))
            t.put(x, UP_Y, z, FLOOR)
            t.put(x, 17, z, PLANK)
    for x, z in ((14, 12), (14, 18), (26, 12), (26, 18)):            # hall pillars up to the gallery floor (clear of the table rows)
        t.fill(x, 1, z, x, UP_Y - 1, z, BEAM)
        t.put(x, 1, z, BB)
        t.put(x, UP_Y - 1, z, BB)
    # the flight along the east wall: nine steps, z21 -> z13, head room left open over z15 and z14
    for j in range(9):
        t.put(STAIR_X, 1 + j, 21 - j, st('spruce_stairs', facing='north', half='bottom'))
    for z in (14, 15):
        t.air(STAIR_X, UP_Y, z, STAIR_X, UP_Y, z)
    # partition walls of the gallery floor: z11 and z15, x20 (north and south chambers), doorways into the corridor
    for z in (11, 15):
        t.fill(kx1 + 1, UP_Y + 1, z, kx2 - 1, 16, z, wall)
        for x in (16, 24):
            t.air(x, UP_Y + 1, z, x + 1, UP_Y + 2, z)
    for za, zb in ((6, 10), (16, 21)):
        t.fill(20, UP_Y + 1, za, 20, 16, zb, wall)
    t.fill(STAIR_X, UP_Y + 1, 16, STAIR_X, 16, 21, wall)             # the stair's own column is a wall for the chamber beside it
    t.put(STAIR_X - 1, UP_Y + 1, 14, 'spruce_fence')                  # rail on the corridor side of the opening
    # entrance on the south face: a porch with pillars, double door
    for x in (19, 20, 21):
        t.air(x, 1, kz2, x, 3, kz2)
    t.door2(20, 1, kz2, 'dark_oak', 'south')
    for x in (19, 21):
        t.put(x, 4, kz2, stairs(TRIM, 'south', 'top'))
    t.put(20, 4, kz2, BB)
    for x in (18, 22):
        t.fill(x, 1, kz2 + 1, x, 4, kz2 + 1, 'quartz_pillar')
        t.put(x, 5, kz2 + 1, 'lantern|hanging=false')
    for x in (14, 17, 23, 26):
        t.lancet('x', kz2, x, 3, 4, GLASS, 1, None, 0)         # no sill at ground level: the lanes beside the keep are one block wide
        t.lancet('x', kz2, x, UP_Y + 3, 3, GLASS, 1, None, 1)
    for z in (9, 17):
        t.lancet('z', kx1, z, 3, 4, GLASS, 1, None, 0)
        t.lancet('z', kx2, z, 3, 4, GLASS, 1, None, 0)
    for z in (8, 18):
        t.lancet('z', kx1, z, UP_Y + 3, 3, GLASS, 1, None, -1)
        t.lancet('z', kx2, z, UP_Y + 3, 3, GLASS, 1, None, 1)
    SK.corbel_ring(t, kx1, kz1, kx2, kz2, 17, TRIM)
    t.hip(kx1, kz1, kx2, kz2, 18, 'dark_oak', PLANK, 1, 1)
    loot_chest(28, UP_Y + 1, 8, 'west')                               # the castellan's chest in the bedchamber
    loot_chest(12, 1, 20, 'east', barrel=True)                        # a barrel of stores in the hall
    # ---- barracks wing: a mess at the front, a dormitory behind
    bx1, bz1, bx2, bz2 = BARRACKS
    t.walls(bx1, 1, bz1, bx2, 5, bz2, wall)
    t.air(bx1 + 1, 1, bz1 + 1, bx2 - 1, 4, bz2 - 1)
    t.fill(bx1 + 1, 5, bz1 + 1, bx2 - 1, 5, bz2 - 1, PLANK)
    t.fill(bx1 + 1, 1, 29, bx2 - 1, 4, 29, wall)
    t.air(14, 1, 29, 14, 3, 29)
    for x, z in ((bx1, bz1), (bx2, bz1), (bx1, bz2), (bx2, bz2), (bx1, 29), (bx2, 29)):
        t.fill(x, 1, z, x, 5, z, BEAM)
    t.door2(14, 1, bz1, 'dark_oak', 'north')
    t.put(14, 3, bz1, BB)
    t.hip(bx1, bz1, bx2, bz2, 6, 'dark_oak', PLANK, 1, 1)
    for z in (27, 31):
        t.lancet('z', bx1, z, 2, 2, GLASS, 1, None, -1)
        t.lancet('z', bx2, z, 2, 2, GLASS, 1, None, 1)
    # ---- the smithy: an open-fronted shed over the forge pit
    sx1, sz1, sx2, sz2 = SMITHY
    t.fill(sx1, 1, sz2, sx2, 6, sz2, wall)
    t.fill(sx1, 1, sz1 + 1, sx1, 6, sz2, wall)
    t.fill(sx2, 1, sz1 + 1, sx2, 6, sz2, wall)
    t.air(sx1 + 1, 1, sz1, sx2 - 1, 6, sz2 - 1)
    for x in (26, 32):                                              # posts of the open front, clear of the pit's frontage (x27-31)
        t.fill(x, 1, sz1, x, 6, sz1, BEAM)
    t.fill(sx1, 6, sz1, sx2, 6, sz1, BEAM)
    t.fill(sx1 + 1, 6, sz1 + 1, sx2 - 1, 6, sz2 - 1, PLANK)
    t.hip(sx1, sz1, sx2, sz2, 7, 'dark_oak', PLANK, 1, 1)
    px1, pz1, px2, pz2 = PIT
    for x in range(px1, px2 + 1):
        for z in range(pz1, pz2 + 1):
            ring = x in (px1, px2) or z in (pz1, pz2)
            t.put(x, 1, z, BB if ring else 'air')
            if not ring:
                t.put(x, 0, z, 'magma_block')
    for x, z in ((px1, pz1), (px2, pz1), (px1, pz2), (px2, pz2)):
        t.fill(x, 2, z, x, 4, z, PW)
    t.fill(px1 + 1, 5, pz1 + 1, px2 - 1, 5, pz2 - 1, 'iron_bars')       # a hood
    # ---- the well and the practice yard on the west strip, archery butts on the east strip
    for x in range(6, 9):
        for z in range(25, 28):
            t.put(x, 1, z, BB if (x, z) != (7, 26) else 'air')
    t.put(7, 0, 26, 'water')
    for x, z in ((6, 25), (8, 25), (6, 27), (8, 27)):
        t.fill(x, 2, z, x, 3, z, PW)
    t.fill(6, 4, 25, 8, 4, 27, 'dark_oak_slab|type=bottom')
    for z in (14, 17, 20):
        t.put(6, 1, z, 'hay_block')
    for z in (8, 12, 16, 20):
        t.put(34, 1, z, 'hay_block')
        t.put(34, 2, z, 'target')
    # lamp posts along the road and the yards
    for x, z in ((17, 35), (23, 35), (9, 12), (9, 20), (31, 12), (31, 20)):
        t.fill(x, 1, z, x, 3, z, PW)
        t.put(x, 4, z, 'lantern|hanging=false')
    return t


def main():
    import structures as SK
    t = build()
    size, count = t.save()
    errs = SK.validate(t)
    for e in errs[:30]:
        print('  INVALID ember_bastion', e)
    print('ember_bastion', size, count)


if __name__ == '__main__':
    main()
