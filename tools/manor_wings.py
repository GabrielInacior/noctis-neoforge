"""Vesper manor, round 8: the servants' wing, the conservatory and the wine cellar.

Called from structures.vesper_manor() after the main house is built (before the trees go in). Everything is built into the generator's T:

  servants' wing   a low house on the south-east lawn (x30..44, z35..45): kitchen with a hearth and a butcher's table, a pantry with the household's
                   chest, a servants' dormitory; a covered walk joins it to a door cut in the south wall of the house, a second door opens on the lawn
  conservatory     a glasshouse on the south-west lawn (x3..15, z34..46): a fountain in a ring of paths, beds of ferns, azaleas and roses, benches, hung
                   lanterns, a door on the way to the chapel
  wine cellar      the south-east corner of the great crypt hall (x31..40, z33..44, y2..12) walled off with an arch: racks, casks and a locked chest
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
from structures import st, stairs, slab, prop, door, n  # noqa: E402

B = R.B
WALL = n('vesper_bricks')
POST = 'dark_oak_log'
PANE = n('vesper_stained_glass_pane')


def ring(t, x1, z1, x2, z2, y1, y2, k):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                for y in range(y1, y2 + 1):
                    t.put(x, y, z, k)


def zone(plan, t, rect, y, kind, h=4, seed=1, hard=()):
    x1, z1, x2, z2 = rect
    z = plan.zone(x1, z1, x2, z2, y, kind, h=h, seed=seed, listed=False)
    for q in hard:
        z.hard.add(tuple(q))
    try:
        R.RECIPES[kind](z)
        z.finish()
    except Exception as e:
        print('  manor zone skipped', kind, rect, type(e).__name__, e)
    return z


def kitchen_v(z):
    """The servants' kitchen: the great fireplace and a row of casks on the west wall, a larder wall of racks and crates opposite, a butcher's table
    with stools in the middle, a cauldron by the hearth."""
    ax = z.long_axis()
    longs = ('north', 'south') if ax == 'x' else ('west', 'east')
    R.bays(z, longs[0], ['vesper_fireplace', ('v', 'smoker|facing={f},lit=false'), ('v', 'barrel|facing=up'), ('v', 'cauldron')], pitch=3, start=1)
    R.bays(z, longs[1], ['wine_rack', ('v', 'barrel|facing=up'), 'street_crate_stack', ('v', 'barrel|facing=up')], pitch=2, start=1)
    cx, cz = z.center()
    R.table_set(z, cx - 1, cz, ax, 3, chairs=False)
    R.hang_light(z, cx, cz)
    z.asked += 10
    return z


R.RECIPES['servants_kitchen'] = kitchen_v


# ---------------------------------------------------------------- servants' wing
WING = (30, 35, 44, 45)       # outer walls
SPLIT_X = 38                  # wall between the kitchen and the rest
SPLIT_Z = 40                  # wall between the pantry and the dormitory (x39..43)


def wing(t, G):
    x1, z1, x2, z2 = WING
    y = G
    t.air(x1 - 2, y + 1, z1 - 4, x2 + 2, y + 14, z2 + 2)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            t.put(x, y, z, 'dark_oak_planks' if (x + z) % 3 else 'spruce_planks')
    ring(t, x1, z1, x2, z2, y + 1, y + 4, WALL)
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        t.fill(x, y + 1, z, x, y + 5, z, POST)
    for x in range(x1 + 4, x2, 4):
        t.fill(x, y + 1, z1, x, y + 4, z1, POST)
        t.fill(x, y + 1, z2, x, y + 4, z2, POST)
    for z in range(z1 + 4, z2, 4):
        t.fill(x1, y + 1, z, x1, y + 4, z, POST)
        t.fill(x2, y + 1, z, x2, y + 4, z, POST)
    for x in range(x1 + 2, x2 - 1, 4):                       # windows
        for z in (z1, z2):
            t.put(x, y + 2, z, PANE)
            t.put(x, y + 3, z, PANE)
    for z in range(z1 + 2, z2 - 1, 4):
        for x in (x1, x2):
            t.put(x, y + 2, z, PANE)
            t.put(x, y + 3, z, PANE)
    for x in range(x1 + 1, x2):                               # plinth course
        t.put(x, y + 1, z1, 'polished_blackstone_bricks')
        t.put(x, y + 1, z2, 'polished_blackstone_bricks')
    for z in range(z1 + 1, z2):
        for xx in (x1, x2):
            t.put(xx, y + 1, z, 'polished_blackstone_bricks')
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            for yy in range(y + 1, y + 5):
                t.put(x, yy, z, 'air')
    t.gable(x1, z1, x2, z2, y + 5, 'x', 'deepslate_tile', 'deepslate_tiles', 1, 1, 'deepslate_bricks', PANE, 'iron_bars')
    # partitions: kitchen | pantry and dormitory
    for z in range(z1 + 1, z2):
        for yy in range(y + 1, y + 5):
            t.put(SPLIT_X, yy, z, WALL)
    for z in (38, 39):
        for yy in (y + 1, y + 2, y + 3):
            t.put(SPLIT_X, yy, z, 'air')
        t.put(SPLIT_X, y + 4, z, 'dark_oak_planks')
    for x in range(SPLIT_X + 1, x2):
        for yy in range(y + 1, y + 5):
            t.put(x, yy, SPLIT_Z, WALL)
    for yy in (y + 1, y + 2):
        t.put(41, yy, SPLIT_Z, 'air')
    t.door2(41, y + 1, SPLIT_Z, 'dark_oak', 'north')
    # the doors: north (the covered walk) and east side onto the lawn
    cx = 34
    for yy in (y + 1, y + 2):
        t.put(cx, yy, z1, 'air')
    t.door2(cx, y + 1, z1, 'dark_oak', 'north')
    for yy in (y + 1, y + 2):
        t.put(x2, yy, 38, 'air')
    t.door2(x2, y + 1, 38, 'dark_oak', 'east')
    t.put(x2 + 1, y + 1, 36, 'polished_blackstone_wall')
    t.put(x2 + 1, y + 2, 36, 'soul_lantern|hanging=false')
    return (x1 + 1, z1 + 1, SPLIT_X - 1, z2 - 1), (SPLIT_X + 1, z1 + 1, x2 - 1, SPLIT_Z - 1), (SPLIT_X + 1, SPLIT_Z + 1, x2 - 1, z2 - 1)


def walk(t, G, from_z=31, to_z=35, x=34):
    """The covered walk from the south door of the house to the wing: gravel, two low walls, a slab roof, a lantern; a door is cut in the house wall
    where the room behind it is free."""
    y = G
    for z in range(from_z + 1, to_z):
        t.put(x, y, z, 'gravel')
        for xx in (x - 1, x + 1):
            t.fill(xx, y + 1, z, xx, y + 3, z, 'polished_blackstone_bricks' if z % 2 else 'deepslate_bricks')
            t.put(xx, y, z, 'polished_blackstone_bricks')
        for yy in (y + 1, y + 2, y + 3):
            t.put(x, yy, z, 'air')
        t.put(x, y + 4, z, 'dark_oak_slab|type=bottom')
        t.put(x - 1, y + 4, z, 'dark_oak_slab|type=bottom')
        t.put(x + 1, y + 4, z, 'dark_oak_slab|type=bottom')
        if z == (from_z + to_z) // 2:
            t.put(x, y + 3, z, 'lantern|hanging=true')
            t.put(x, y + 4, z, 'dark_oak_trapdoor|facing=north,half=top,open=false')
    for yy in (y + 1, y + 2):
        t.put(x, yy, from_z, 'air')
    t.door2(x, y + 1, from_z, 'dark_oak', 'north')


# ---------------------------------------------------------------- conservatory
CONS = (3, 34, 15, 46)


def conservatory(t, G):
    x1, z1, x2, z2 = CONS
    y = G
    t.air(x1 - 2, y + 1, z1 - 2, x2 + 2, y + 14, z2 + 2)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            t.put(x, y, z, 'mossy_stone_bricks' if (x + z) % 4 else 'cobblestone')
    # low brick wall with a glass frame: posts every three cells
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                post = (x - x1) % 3 == 0 and (z - z1) % 3 == 0 or (x in (x1, x2) and (z - z1) % 3 == 0) or (z in (z1, z2) and (x - x1) % 3 == 0)
                t.put(x, y + 1, z, 'polished_blackstone_bricks')
                for yy in (y + 2, y + 3, y + 4):
                    t.put(x, yy, z, 'polished_blackstone' if post else 'glass_pane')
                t.put(x, y + 5, z, 'polished_blackstone_bricks')
    # glass roof: pitched along x, glass stepped up to an iron ridge
    mid = (z1 + z2) // 2
    for x in range(x1, x2 + 1):
        for k in range(0, (z2 - z1) // 2 + 1):
            for zz in (z1 + k, z2 - k):
                if zz == mid and (z2 - z1) % 2 == 0:
                    t.put(x, y + 6 + k, zz, 'iron_bars' if x % 3 else 'polished_blackstone')
                else:
                    t.put(x, y + 6 + k, zz, 'glass' if (x - x1) % 3 else 'polished_blackstone_wall' if False else 'glass')
    # interior left open
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            for yy in range(y + 1, y + 6):
                t.put(x, yy, z, 'air')
    # paths and beds
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            if abs(x - cx) <= 0 or abs(z - cz) <= 0:
                t.put(x, y, z, 'gravel')
            else:
                t.put(x, y, z, 'moss_block' if (x * 7 + z * 3) % 5 else 'podzol')
    # fountain: a 3x3 basin with a spout, ring of stairs
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2:
                t.put(cx + dx, y + 1, cz + dz, stairs('stone_brick', 'north' if dz == -2 else 'south' if dz == 2 else 'west' if dx == -2 else 'east', 'bottom'))
            elif max(abs(dx), abs(dz)) <= 1:
                t.put(cx + dx, y, cz + dz, 'water')
                t.put(cx + dx, y + 1, cz + dz, 'air')
    t.put(cx, y + 1, cz, 'polished_blackstone_wall')
    t.put(cx, y + 2, cz, 'polished_blackstone_wall')
    t.put(cx, y + 3, cz, 'lantern|hanging=false')
    # plants
    import random
    rr = random.Random(23)
    flora = ['fern', 'large_fern|half=lower', 'azalea', 'flowering_azalea', 'rose_bush|half=lower', 'lily_of_the_valley', 'short_grass', 'brown_mushroom', 'dead_bush']
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            if t.b.get((x, y, z)) in ('moss_block', 'podzol') and rr.random() < .55 and max(abs(x - cx), abs(z - cz)) >= 3:
                k = rr.choice(flora)
                if k == 'large_fern|half=lower':
                    t.put(x, y + 1, z, k)
                    t.put(x, y + 2, z, 'large_fern|half=upper')
                elif k == 'rose_bush|half=lower':
                    t.put(x, y + 1, z, k)
                    t.put(x, y + 2, z, 'rose_bush|half=upper')
                else:
                    t.put(x, y + 1, z, k)
    # benches facing the fountain, hung lanterns, a door on the east wall (towards the chapel) and one on the north (towards the house)
    for dx, dz, f in ((-3, 0, 'east'), (3, 0, 'west')):
        t.put(cx + dx, y + 1, cz + dz, stairs('dark_oak', f, 'bottom'))
        t.put(cx + dx * 2 // 1 if False else cx + dx, y + 1, cz + dz + 1, 'dark_oak_slab|type=bottom') if False else None
    for xx in (x1 + 3, cx, x2 - 3):
        t.put(xx, y + 5, mid, 'iron_chain|axis=y')
        t.put(xx, y + 4, mid, 'lantern|hanging=true')
    for z in (cz,):
        for xx, face in ((x2, 'east'),):
            for yy in (y + 1, y + 2, y + 3, y + 4):
                t.put(xx, yy, z, 'air')
            t.door2(xx, y + 1, z, 'dark_oak', face)
    for x in range(x2 + 1, x2 + 6):                                      # a short path to the chapel's way
        t.put(x, y, cz, 'gravel')


# ---------------------------------------------------------------- wine cellar in the crypt hall
CELLAR = (31, 33, 40, 44)


def wine_cellar(t, plan):
    x1, z1, x2, z2 = CELLAR
    for x in range(x1 - 1, x2 + 2):                                        # walls round the cellar: west x30 and north z32
        for yy in range(2, 13):
            t.put(x, yy, z1 - 1, 'deepslate_bricks')
    for z in range(z1 - 1, z2 + 1):
        for yy in range(2, 13):
            t.put(x1 - 1, yy, z, 'deepslate_bricks')
    for z in (38,):                                                        # an arch with a door (the cells in front of it stay free on both sides)
        for yy in (2, 3, 4):
            t.put(x1 - 1, yy, z, 'air')
        t.put(x1 - 1, 5, z, 'chiseled_deepslate')
        for zz in (z - 1, z + 1):
            t.put(x1 - 1, 5, zz, 'chiseled_deepslate')
    t.door2(x1 - 1, 2, 38, 'spruce', 'east')
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            t.put(x, 1, z, 'polished_deepslate' if (x + z) % 2 else 'deepslate_tiles')
    zone(plan, t, CELLAR, 1, 'cellar', h=6, seed=9, hard=[(x1, 38), (x1 + 1, 38), (x1 + 2, 38)])
    t.chest(x2, 2, z1 + 1, 'vesper_manor', 'west')
    for x in (33, 37):
        t.put(x, 11, 38, 'iron_chain|axis=y')
        t.put(x, 10, 38, 'lantern|hanging=true')


def build(t, g):
    G = t.G if hasattr(t, 'G') else 14
    plan = R.Plan(t, 'vesper_manor_wings', 'vesper')
    kitchen, pantry, dorm = wing(t, G)
    walk(t, G)
    zone(plan, t, kitchen, G, 'servants_kitchen', h=4, seed=3, hard=[(34, 36), (34, 37), (37, 38), (37, 39)])
    zone(plan, t, pantry, G, 'cellar', h=4, seed=4, hard=[(39, 38), (39, 39), (41, 39)])
    t.chest(43, G + 1, 36, 'vesper_manor', 'south')
    zone(plan, t, dorm, G, 'barracks', h=4, seed=5, hard=[(41, 41), (41, 42)])
    conservatory(t, G)
    wine_cellar(t, plan)
