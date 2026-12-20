"""Keeps vanilla's spring features out of our rooms.

Minecraft's `spring_water` and `spring_lava` features (the fluid_springs step, which runs after structures) turn a block of stone, granite, diorite, andesite,
deepslate, tuff, calcite, dirt, snow, powder snow or packed ice into a fluid source when exactly one side of it is open and the rest is rock. The wall of a room
cut into the ground, or of a cave built in a template, is exactly that: in the client the caverns of the werewolf den poured water from their ceilings and the
underground treasury of the black cathedral showed a curtain of water (seed 26012026), none of it from the templates (the den's 83 water blocks are the moon pool).
`apply(t, style)` changes every such block next to open air to a block that is not on the list, so no spring can start there. `style` 'cave' gives
cobblestone and cobbled deepslate, 'brick' gives the brick or polished version of the block. Called from `dungeon_dress.dress` for every dungeon after the last pass.
"""
CAVE = {'stone': ('cobblestone', 'mossy_cobblestone'), 'andesite': ('cobblestone',), 'granite': ('cobblestone',), 'diorite': ('cobblestone',),
        'deepslate': ('cobbled_deepslate',), 'tuff': ('cobbled_deepslate', 'tuff_bricks'), 'calcite': ('cobblestone',), 'dirt': ('coarse_dirt',),
        'packed_ice': ('blue_ice',), 'snow_block': ('packed_ice',)}
BRICK = {'stone': ('stone_bricks',), 'andesite': ('polished_andesite',), 'granite': ('polished_granite',), 'diorite': ('polished_diorite',),
         'deepslate': ('deepslate_bricks',), 'tuff': ('tuff_bricks',), 'calcite': ('stone_bricks',), 'dirt': ('coarse_dirt',),
         'packed_ice': ('blue_ice',), 'snow_block': ('packed_ice',)}
SIDES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
AIR = ('air', 'cave_air')


def apply(t, style='brick'):
    table = CAVE if style == 'cave' else BRICK
    n = 0
    for (x, y, z), k in list(t.b.items()):
        alt = table.get(k)
        if not alt or (x, y, z) in t.tiles:
            continue
        for dx, dy, dz in SIDES:
            if t.b.get((x + dx, y + dy, z + dz)) in AIR:
                t.b[(x, y, z)] = alt[(x * 7 + y * 13 + z * 3) % len(alt)]
                n += 1
                break
    return n
