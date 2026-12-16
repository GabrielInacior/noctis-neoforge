"""Authored rooms of the dungeons, one function per room, registered in dungeon_dress.OVERRIDE by (x1, z1, y1) of the generator's Room.

Each function builds a Zone from the room, runs recipes from rooms.py, places loot only where the room's purpose says so, gives a spawner a plinth
of its own (nest), and finishes (reachability check). The shell (walls, floors, stairs, doors, windows) is the generator's; nothing here moves it.
"""
import rooms as R
import dungeon_dress as DD
from dungeon_dress import zone_of, nest, put_nest, chest_here


def _room(kind, recipe, nest_mobs=None, chest=None, near=None, barrel=False, elite=False, **kw):
    """A room function: zone of `kind`, optional spawner base, the recipe, optional chest."""
    def fn(t, r, th):
        z = zone_of(t, r, kind)
        lay_floor(t, r.y1, (z.x1, z.z1, z.x2, z.z2), kind, th)
        if nest_mobs is not False:
            nest(z, t, th)
        R.RECIPES[recipe](z, **kw)
        if chest:
            chest_here(z, chest, near=near, barrel=barrel)
        z.finish()
        if nest_mobs is not False:
            put_nest(z, t, th, nest_mobs, elite=elite)
    fn.kind = kind
    return fn


FLOORS = {
    'forge_hall': ('blackstone', 'polished_blackstone'), 'quench_hall': ('deepslate_tiles', 'polished_deepslate'), 'smithy': ('blackstone', 'cobbled_deepslate'),
    'ore_store': ('cobbled_deepslate', 'blackstone'),   # kind -> (field, accent): the designed floor of an authored room (the generator's pattern is by its own kind)
    'throne_hall': ('polished_blackstone_bricks', 'red_nether_bricks'), 'feast_hall': ('dark_oak_planks', 'spruce_planks'),
    'war_room': ('deepslate_tiles', 'polished_deepslate'), 'scriptorium': ('dark_oak_planks', 'spruce_planks'),
    'bedchamber': ('spruce_planks', 'dark_oak_planks'), 'shrine': ('polished_andesite', 'chiseled_stone_bricks'),
    'treasury': ('polished_blackstone_bricks', 'gilded_blackstone'), 'armory': ('stone_bricks', 'cobblestone'),
    'gallery': ('polished_blackstone', 'polished_blackstone_bricks'), 'kitchen': ('bricks', 'packed_mud'), 'cellar': ('cobblestone', 'mossy_cobblestone'),
    'barracks': ('spruce_planks', 'stripped_spruce_log|axis=x'), 'laboratory': ('white_terracotta', 'black_terracotta'),
}


def lay_floor(t, y, box, kind, th):
    """The field-and-accent floor of `kind` on the rectangle (not under carpets, not on stair holes)."""
    if kind not in FLOORS:
        return
    a, b = FLOORS[kind]
    x1, z1, x2, z2 = box
    import structures as S_
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            cur = t.at(x, y, z)
            if not cur or not S_.full_cube(cur) or 'carpet' in (t.at(x, y + 1, z) or ''):
                continue
            u, v = x - x1, z - z1
            t.put(x, y, z, b if (u % 4 == 0 and v % 4 == 0) or (u % 4 == 2 and v % 4 == 2) else a)


def register(name, table):
    DD.OVERRIDE.setdefault(name, {}).update(table)


def partition(t, r, th, z_at=None, x_at=None, door=None, width=3):
    """A wall across the room (at row z_at or column x_at) with a doorway of `width` cells; returns the two inner rectangles as (x1, z1, x2, z2)."""
    import dungeons as D
    x1, z1, x2, z2 = r.inner()
    top = r.y2
    if z_at is not None:
        d0 = door if door is not None else (x1 + x2) // 2
        for x in range(x1, x2 + 1):
            for y in range(r.y1 + 1, top):
                gap = d0 - width // 2 <= x <= d0 + width // 2 and y <= r.y1 + 3
                t.put(x, y, z_at, 'air' if gap else D.pick(t, th['wall']))
        for x in range(d0 - width // 2, d0 + width // 2 + 1):
            t.put(x, r.y1 + 4, z_at, th['trim'])
        return (x1, z1, x2, z_at - 1), (x1, z_at + 1, x2, z2)
    d0 = door if door is not None else (z1 + z2) // 2
    for zz in range(z1, z2 + 1):
        for y in range(r.y1 + 1, top):
            gap = d0 - width // 2 <= zz <= d0 + width // 2 and y <= r.y1 + 3
            t.put(x_at, y, zz, 'air' if gap else D.pick(t, th['wall']))
    for zz in range(d0 - width // 2, d0 + width // 2 + 1):
        t.put(x_at, r.y1 + 4, zz, th['trim'])
    return (x1, z1, x_at - 1, z2), (x_at + 1, z1, x2, z2)


def sub(t, r, box, kind, recipe, nest_mobs=False, chest=None, near=None, barrel=False, elite=False, th=None, **kw):
    """A recipe on one rectangle of a room (after a partition)."""
    import dungeon_dress as DD_
    P = DD_.plan_of(t)
    z = P.zone(box[0], box[1], box[2], box[3], r.y1, kind, h=max(3, r.y2 - r.y1), seed=int(t.r.random() * 1e9), listed=False)
    DD_.reserve_doors(z, t, r)
    lay_floor(t, r.y1, box, kind, th)
    if nest_mobs is not False:
        nest(z, t, th)
    R.RECIPES[recipe](z, **kw)
    if chest:
        chest_here(z, chest, near=near, barrel=barrel)
    z.finish()
    if nest_mobs is not False:
        put_nest(z, t, th, nest_mobs or None, elite=elite)
    return z


def split_room(top_kind, top_recipe, bottom_kind, bottom_recipe, at, top_kw=None, bottom_kw=None, top_opts=None, bottom_opts=None, axis='z', door=None):
    """A room cut in two by a partition (at the row/column `at`): each half gets its own recipe."""
    top_kw, bottom_kw = top_kw or {}, bottom_kw or {}
    top_opts, bottom_opts = top_opts or {}, bottom_opts or {}

    def fn(t, r, th):
        a, b = partition(t, r, th, z_at=at if axis == 'z' else None, x_at=at if axis == 'x' else None, door=door)
        sub(t, r, a, top_kind, top_recipe, th=th, **top_opts, **top_kw)
        sub(t, r, b, bottom_kind, bottom_recipe, th=th, **bottom_opts, **bottom_kw)
    fn.kind = top_kind + '+' + bottom_kind
    return fn


def gallery(t, r, th):
    """The keep's first storey is a balcony ring round the boss hall: a balustrade on the drop, banners and braziers on the outer wall, benches to watch from."""
    z = zone_of(t, r, 'gallery')
    lay_floor(t, r.y1, (z.x1, z.z1, z.x2, z.z2), 'gallery', th)
    cells = {(x, zz) for x, zz in z.cells() if z.ground(x, zz)}
    rail = []
    for x, zz in cells:
        if any(z.inside(x + dx, zz + dz) and (x + dx, zz + dz) not in cells and R.isair(t.at(x + dx, z.y + 1, zz + dz)) and not R.is_wall(t.at(x + dx, z.y, zz + dz) or 'air')
               for dx, dz in R.DIRS.values()) and (x, zz) not in z.hard:
            rail.append((x, zz))
    for x, zz in rail:
        if R.isair(t.at(x, z.y + 1, zz)):
            t.put(x, z.y + 1, zz, th.get('rail', 'polished_blackstone_brick_wall'))
            z.plan.occ.add((x, z.y, zz))
    for side in ('north', 'south', 'west', 'east'):
        R.bays(z, side, [z.P['brazier'], ('banner', 4), z.P['statue'], ('banner', 4)], pitch=4, start=2)
    z.finish()


gallery.kind = 'gallery'


# ================================================================ crimson_castle (Countess Maren)
# keep: four storeys of 9 over the boss hall; the first storey is a gallery ring round the hall, the next two are split at x = 64.
# Stairs alternate: ground to F1 west, F1 to F2 east, F2 to F3 west.
register('crimson_castle', {
    (44, 32, 39): gallery,
    (64, 32, 39): gallery,
    # F2  y48: audience hall (west) and, east, the war room with the library behind a partition
    (44, 32, 48): _room('throne_hall', 'throne_hall', nest_mobs=False, toward='north', dais=3, hall_width=7),
    (64, 32, 48): split_room('war_room', 'war_room', 'scriptorium', 'scriptorium', at=57, top_opts=dict(chest=2), door=74),
    # F3  y57: the countess's bedchamber with her private chapel (west); the treasury and the armoury of the vault guard (east)
    (44, 32, 57): split_room('bedchamber', 'bedchamber', 'shrine', 'shrine', at=52, top_opts=dict(chest=3), bottom_kw=dict(altar='west'), door=54),
    (64, 32, 57): split_room('treasury', 'treasury', 'armory', 'armory', at=52, top_opts=dict(chest=3), bottom_opts=dict(nest_mobs=None, elite=True), door=74),
    # bailey, east building: armoury and the kitchen with its pantry below, the garrison's barracks above
    (80, 74, 30): split_room('armory', 'armory', 'kitchen', 'kitchen', at=87, top_opts=dict(chest=1, nest_mobs=None, elite=True), bottom_opts=dict(chest=1, barrel=True), door=90),
    (80, 74, 37): _room('barracks', 'barracks', chest=1, barrel=True),
})


# ================================================================ cinder_forge (the foundry under the Nether sky)
# ground storey y8: four foundry halls of 35x19; upper storey y17 above each
register('cinder_forge', {
    (14, 14, 8): _room('forge_hall', 'forge_hall', nest_mobs=None),
    (66, 14, 8): _room('quench_hall', 'quench_hall', nest_mobs=None),
    (14, 82, 8): _room('smithy', 'forge_hall', nest_mobs=None, chest=1),
    (66, 82, 8): _room('ore_store', 'ore_store', nest_mobs=None, chest=1, barrel=True),
    (14, 14, 17): _room('barracks', 'barracks', chest=1, barrel=True),
    (66, 14, 17): _room('scriptorium', 'scriptorium', nest_mobs=False, chest=2),
    (14, 82, 17): _room('prison', 'prison_block', nest_mobs=None, chest=1, barrel=True),   # the foundry's cells: slaves chained for the forges
    (66, 82, 17): _room('treasury', 'treasury', nest_mobs=False, chest=3),
})
DD.OVERRIDE['cinder_forge'] = {k: v for k, v in DD.OVERRIDE['cinder_forge'].items() if v}
