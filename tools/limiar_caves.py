"""The caves of the Limiar (docs/LIMIAR.md, "Caves"): five cave biomes with their own rock, light, shapes, plants and creatures, as data.

Not run on its own: tools/limiar_world.py calls it at six points (surface rules, carvers, features, biomes, multi_noise table, names) and passes its own module
object `m`, so every helper (cond, seq, feature, flora, column, lake, ore ...) is the one the rest of the Limiar uses. The blocks it names are written by
tools/limiar_caves_blocks.py (rooted_loam, moonlime, silver_root, moon_crystal, moon_crystal_block) and the existing Limiar and wolf-country families; the
Java placed features are br.noctis.CaveWorks. No vanilla block is named but air, water and the ores the census already allows.

  Silverroot Hollows   wet, warm. The roots of the forest above come through a ceiling of rooted loam: silver roots hang in curtains, elderwood pillars hold the roof,
                       giant pale mushrooms, ferns, moss, fireflies. Green-teal air.
  Moonshaft Caverns    dry, mild to warm. Pale moonlime in strata, stalactites, bundles of moon crystal, glass veins, geodes, and shafts that open the roof to the sky so a
                       column of moonlight falls onto a patch of silver turf and flowers. Lilac-blue air.
  Mirror Grotto        mid humidity. Polished stone, sand like a mirror, still water in basins, glass icicles, fields of moon crystal and crystal geodes. Blue air.
  Mist Halls           flat and dry-to-mid. Wide low halls of old gloamstone under a pale heavy fog: rings of standing stones around a monolith, lamp posts, moss drifts.
  Bone Warrens         cold. Narrow winding tunnels in dry loam, nests of fur with pups' bones, bone piles, rune stones and wolf statues, a lit hearth now and then. The den of the pack.
  Gloam Caverns        the older quiet blue caves, kept where the country is flat and dry.

The cave biome is chosen by the climate of the column (the same at every depth under it), so a province is one cave biome from the top of its caves to the bottom, and carvers are
chosen per province too (the carver list of the biome at y 0 applies to the whole chunk).
"""
import json

NAMES = {'silverroot_hollows': ('Silverroot Hollows', 'Cavernas de Raiz de Prata'), 'moonshaft_caverns': ('Moonshaft Caverns', 'Cavernas dos Poços de Lua'),
         'mirror_grotto': ('Mirror Grotto', 'Gruta do Espelho'), 'mist_halls': ('Mist Halls', 'Salões de Névoa'), 'bone_warrens': ('Bone Warrens', 'Tocas de Ossos')}
CAVE_BIOMES = tuple(NAMES)
EXTRA_GROUND = ('rooted_loam', 'moonlime', 'moon_crystal_block')
EXTRA_ORE_HOST = ('moonlime', 'cobbled_gloamstone', 'polished_gloamstone')
STEPS = {}          # decoration step -> [feature names], filled by features()


def surface(m):
    """Surface rules of the cave biomes: the skin of the floor, the roof and the whole body of the rock."""
    B, seq, cond, biome, FLOOR, CEIL, noise, sdepth = m.B, m.seq, m.cond, m.biome, m.FLOOR, m.CEIL, m.noise, m.sdepth

    def rule(b, floor, ceil, bulk, under=None):
        parts = [cond(FLOOR, floor), cond(CEIL, ceil)]
        if under:
            parts.append(cond(sdepth(offset=2), under))
        parts.append(bulk)
        return cond(biome(b), seq(*parts))
    return [
        # roots through loam: a floor of root mat and deep moss with peat in hollows
        rule('silverroot_hollows', seq(cond(noise('surface', 0.3), B('deep_moss')), cond(noise('surface_secondary', -0.15, 0.2), B('gloam_peat')), cond(noise('patch', 0.1), B('mist_turf')), B('root_mat')),
             B('rooted_loam'), B('rooted_loam'), under=B('rooted_loam')),
        # pale limestone in strata: bare stone and gravel with turf in the lee
        rule('moonshaft_caverns', seq(cond(noise('surface', 0.45), B('pale_gravel')), cond(noise('surface_secondary', 0.2), B('silver_turf')), B('moonlime')),
             B('moonlime'), seq(cond(noise('calcite', 0.3), B('polished_gloamstone')), B('moonlime'))),
        # polished stone, mirror sand, gravel
        rule('mirror_grotto', seq(cond(noise('surface', -0.2), B('mirror_sand')), cond(noise('surface_secondary', 0.25), B('pale_gravel')), B('mirror_sand')),
             B('polished_gloamstone'), seq(cond(noise('calcite', 0.25), B('moonlime')), B('polished_gloamstone')), under=B('polished_gloamstone')),
        # old gloamstone, mist turf and moss drifts
        rule('mist_halls', seq(cond(noise('surface', 0.35), B('mist_turf')), cond(noise('surface_secondary', 0.0, 0.3), B('pale_gravel')), cond(noise('surface', -0.45), B('cobbled_gloamstone')), B('gloamstone')),
             B('gloamstone'), seq(cond(noise('calcite', 0.4), B('cobbled_gloamstone')), B('gloamstone'))),
        # dry loam, peat and seams of old bone
        rule('bone_warrens', seq(cond(noise('surface', 0.3), B('gloam_peat')), cond(noise('surface_secondary', 0.1), B('gloam_loam')), B('gloam_peat')),
             B('gloam_loam'), seq(cond(noise('packed_ice', 0.55), B('bone_mass', axis='y')), cond(noise('calcite', 0.3), B('cobbled_gloamstone')), B('gloam_loam'))),
    ]


def carvers(m):
    """New carvers: shapes the old caves lacked. Returns the carver table entries, and per cave biome its carver list."""
    cave, A = m.cave, lambda y: {'absolute': y}
    new = {
        'mist_hall': cave(0.05, A(30), A(125), (2.6, 3.8), (1.2, 1.8), (0.24, 0.42), (-0.35, -0.05)),          # wide, low, flat floors
        'warren': cave(0.55, A(50), A(150), (0.55, 0.85), (0.55, 0.85), (0.7, 1.0)),                             # many thin winding tunnels
        'chimney': cave(0.03, A(20), A(125), (0.8, 1.3), (2.2, 3.2), (1.6, 2.4)),                                # tall narrow shafts
        'mouth': cave(0.05, A(105), A(180), (1.0, 1.7), (0.8, 1.3), (0.5, 0.9)),                                  # near the surface: the entrances
    }
    base = ['cave', 'ravine', 'mouth']
    lists = {'gloam_caverns': ['cave', 'hall', 'ravine', 'mouth'],
             'silverroot_hollows': base + ['hall', 'chimney'],
             'moonshaft_caverns': base + ['hall', 'chimney'],
             'mirror_grotto': base + ['hall', 'hall'][:1],
             'mist_halls': base + ['mist_hall'],
             'bone_warrens': base + ['warren']}
    return new, lists


def features(m):
    """Register the configured and placed features; fills STEPS (step -> names)."""
    SP, WP, UI, simple, column, flora, lake, ore, hrange, scan, count, rarity = m.SP, m.WP, m.UI, m.simple, m.column, m.flora, m.lake, m.ore, m.hrange, m.scan, m.count, m.rarity
    SQUARE, BIOME, AIR, filt, state, all_of = m.SQUARE, m.BIOME, m.AIR, m.filt, m.state, m.all_of
    feature, CF = m.feature, m.CF
    SOLID = {'type': 'minecraft:solid'}
    STURDY_DOWN = {'type': 'minecraft:has_sturdy_face', 'direction': 'down'}
    YR = hrange({'absolute': -48}, {'absolute': 150})

    # A try starts at a random point of the column. LIFT moves it up through rock (up to 32 blocks) to the first air above, i.e. into the cave over it, so that a count means
    # "tries that land in a cave" and not "tries that happen to start in the air" (a cave is a few percent of the volume). Then it settles on the floor or the roof.
    LIFT = scan('up', {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:air'}, steps=32, allowed={'type': 'minecraft:true'})

    def floor(n):
        return [count(n), SQUARE, YR, LIFT, scan('down', SOLID), m.offset(0, 1), BIOME, filt(AIR)]

    def ceil(n):
        return [count(n), SQUARE, YR, LIFT, scan('up', STURDY_DOWN), m.offset(0, -1), BIOME, filt(AIR)]

    def patch_floor(spots, per, spread):
        return [count(spots), SQUARE, YR, LIFT, BIOME, count(per), m.offset(spread, 3), scan('down', SOLID), m.offset(0, 1), BIOME, filt(AIR)]

    def patch_ceil(spots, per, spread):
        return [count(spots), SQUARE, YR, LIFT, BIOME, count(per), m.offset(spread, 3), scan('up', STURDY_DOWN), m.offset(0, -1), BIOME, filt(AIR)]

    def add(step, name, cf, placement):
        feature(name, cf, placement)
        STEPS.setdefault(step, []).append(name)

    def wonder(n):
        return {'type': 'noctis:' + n, 'config': {}}

    def facing_pick(block, **extra):
        return m.facings(lambda f: simple(SP(block, facing=f, **extra)))

    def crystal(facing):
        return simple(SP('moon_crystal', facing=facing, waterlogged=False))

    # ---- set pieces (br.noctis.CaveWorks.piece, templates by tools/limiar_cave_pieces.py). First in the step: the plants and roots grow round them, not through them.
    add(7, 'piece_wolf_warren', wonder('piece_wolf_warren'), [rarity(3)] + floor(4))
    add(7, 'piece_spirit_spring', wonder('piece_spirit_spring'), [rarity(4)] + floor(4))
    add(7, 'piece_stone_hollow', wonder('piece_stone_hollow'), [rarity(4)] + floor(4))
    add(7, 'piece_hunter_camp', wonder('piece_hunter_camp'), [rarity(22)] + floor(4))

    # ---- Silverroot Hollows
    add(7, 'sr_roots', column([(UI(1, 6), SP('silver_root'))], direction='down'), ceil(220))
    add(7, 'sr_curtains', column([(UI(2, 4), SP('hang_moss'))], direction='down'), patch_ceil(8, 10, 3))
    add(7, 'sr_mushrooms', wonder('cave_mushroom'), floor(16))
    add(7, 'sr_pillars', wonder('root_pillar'), floor(12))
    add(7, 'sr_floor', flora(('moon_fern', 6), ('mist_moss', 5), ('glow_caps', 3), ('spirit_lantern', 1), ('silverbloom', 1)), patch_floor(16, 14, 4))
    add(1, 'sr_pools', lake(SP('water', level=0), SP('rooted_loam')), [rarity(4), SQUARE, hrange({'absolute': -48}, {'absolute': 140})] + m.UNDERGROUND)

    # ---- Moonshaft Caverns
    add(7, 'ms_shafts', wonder('moon_shaft'), floor(10))
    add(7, 'ms_crystal_floor', crystal('up'), patch_floor(10, 6, 3))
    add(7, 'ms_crystal_ceil', crystal('down'), patch_ceil(10, 6, 3))
    add(7, 'ms_stalactites', column([(UI(1, 6), SP('moonlime'))], direction='down', tip=True), ceil(90))
    add(7, 'ms_stalagmites', column([(UI(1, 4), SP('moonlime'))], direction='up', tip=True), floor(50))
    add(7, 'ms_flora', flora(('mist_moss', 4), ('moon_fern', 2), ('silverbloom', 1)), floor(40))
    add(6, 'ms_glass', {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': 9, 'targets': [
        {'state': state('mirror_glass'), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'noctis:limiar_ore_replaceables'}}]}},
        [count(26), SQUARE, hrange({'absolute': -40}, {'absolute': 150}), BIOME])

    # ---- Mirror Grotto
    add(1, 'mg_basins', lake(SP('water', level=0), SP('mirror_sand')), [rarity(3), SQUARE, hrange({'absolute': -48}, {'absolute': 140})] + m.UNDERGROUND)
    add(7, 'mg_crystal_floor', crystal('up'), patch_floor(14, 9, 3))
    add(7, 'mg_crystal_ceil', crystal('down'), patch_ceil(12, 8, 3))
    add(7, 'mg_icicles', column([(UI(1, 4), SP('mirror_glass'))], direction='down'), ceil(60))
    add(7, 'mg_spires', column([(UI(1, 3), SP('mirror_glass'))], direction='up'), floor(26))
    add(7, 'mg_floor', flora(('wisp_reed', 5), ('spirit_lantern', 2), ('mist_moss', 3), ('glow_caps', 1)), patch_floor(14, 12, 4))
    add(6, 'mg_glass', {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': 8, 'targets': [
        {'state': state('mirror_glass'), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'noctis:limiar_ore_replaceables'}}]}},
        [count(22), SQUARE, hrange({'absolute': -40}, {'absolute': 150}), BIOME])

    # ---- crystal geodes (both lit provinces): polished shell, moonlime, crystal block, glass, clusters
    def geode(alt, rar):
        c = {'type': 'minecraft:geode', 'config': {
            'blocks': {'alternate_inner_layer_provider': SP(alt), 'cannot_replace': '#minecraft:features_cannot_replace', 'filling_provider': SP('air'),
                       'inner_layer_provider': SP('moon_crystal_block'), 'invalid_blocks': '#minecraft:geode_invalid_blocks',
                       'inner_placements': [state('moon_crystal', facing='up', waterlogged=False)],
                       'middle_layer_provider': SP('moonlime'), 'outer_layer_provider': SP('polished_gloamstone')},
            'crack': {'base_crack_size': 2.0, 'crack_point_offset': 2, 'generate_crack_chance': 0.95},
            'distribution_points': {'type': 'minecraft:uniform', 'min_inclusive': 3, 'max_inclusive': 4},
            'invalid_blocks_threshold': 1,
            'layers': {'filling': 1.7, 'inner_layer': 2.2, 'middle_layer': 3.2, 'outer_layer': 4.2},
            'max_gen_offset': 16, 'min_gen_offset': -16, 'noise_multiplier': 0.05,
            'outer_wall_distance': {'type': 'minecraft:uniform', 'min_inclusive': 4, 'max_inclusive': 6},
            'placements_require_layer0_alternate': True,
            'point_offset': {'type': 'minecraft:uniform', 'min_inclusive': 1, 'max_inclusive': 2},
            'use_alternate_layer0_chance': 0.083, 'use_potential_placements_chance': 0.35}}
        return c
    add(3, 'ms_geodes', geode('mirror_glass', 5), [rarity(5), SQUARE, hrange({'absolute': -30}, {'absolute': 150}), BIOME])
    add(3, 'mg_geodes', geode('mirror_glass', 3), [rarity(3), SQUARE, hrange({'absolute': -30}, {'absolute': 150}), BIOME])

    # ---- Mist Halls
    add(7, 'mh_rings', wonder('standing_ring'), floor(10))
    add(7, 'mh_monoliths', simple(WP(*[(state('mirror_monolith', facing=f), 1) for f in ('north', 'east', 'south', 'west')])), [rarity(4)] + floor(2))
    add(7, 'mh_lamps', column([(UI(2, 3), SP('polished_gloamstone')), (1, SP('spirit_lamp'))], direction='up'), floor(8))
    add(7, 'mh_stalactites', column([(UI(2, 7), SP('cobbled_gloamstone'))], direction='down', tip=True), ceil(44))
    add(7, 'mh_stalagmites', column([(UI(2, 5), SP('cobbled_gloamstone'))], direction='up', tip=True), floor(16))
    add(7, 'mh_floor', flora(('mist_moss', 7), ('silverbloom', 2), ('wisp_reed', 2), ('glow_caps', 1), ('spirit_lantern', 1)), patch_floor(16, 14, 5))

    # ---- Bone Warrens
    add(7, 'bw_nests', wonder('warren_nest'), floor(14))
    add(7, 'bw_bones', facing_pick('bone_pile'), floor(24))
    add(7, 'bw_litter', flora(('scattered_bones', 8), ('skeleton_remains', 1), ('rib_bones', 1)), floor(36))
    add(7, 'bw_hearths', facing_pick('bone_campfire', lit=True), [rarity(8)] + floor(2))
    add(7, 'bw_runes', facing_pick('frost_rune_stone', lit=True), [rarity(3)] + floor(2))
    add(7, 'bw_statues', m.facings(lambda f: column([(1, SP('frost_wolf_statue', facing=f, half='lower')), (1, SP('frost_wolf_statue', facing=f, half='upper'))])), [rarity(8)] + floor(2))
    add(7, 'bw_vines', column([(UI(2, 5), SP('moon_vine'))], direction='down'), ceil(70))
    add(7, 'bw_lights', flora(('frost_lamp_shroom', 3), ('glow_caps', 4), ('spirit_lantern', 1), ('mist_moss', 3)), patch_floor(14, 8, 4))
    add(7, 'bw_stalactites', column([(UI(1, 4), SP('cobbled_gloamstone'))], direction='down', tip=True), ceil(40))
    return STEPS


def biomes(m):
    """The biome definitions (colour, fog, particles, sound, feature lists)."""
    biome_def, g, QUIET = m.biome_def, m.g, m.QUIET
    quiet = QUIET
    drip = dict(QUIET, additions={'sound': 'minecraft:ambient.warped_forest.additions', 'tick_chance': 0.004})
    deep = dict(QUIET, additions={'sound': 'minecraft:ambient.soul_sand_valley.additions', 'tick_chance': 0.003})
    carver_lists = m.CAVE_CARVERS
    common = ('pale_gravel_veins', 'loam_veins')
    biome_def('silverroot_hollows', temp=0.6, downfall=0.9, precip=False, sky='#1c3a3c', fog='#223f3a', water='#3f8a78', water_fog='#10342e', grass='#5e9a82', foliage='#6aaa88',
              feats=g('piece_spirit_spring', 'piece_hunter_camp', 'sr_roots', 'sr_curtains', 'sr_mushrooms', 'sr_pillars', 'sr_floor', 'sr_pools', 'cave_lanterns'),
              carvers=[m.L + c for c in carver_lists['silverroot_hollows']], parts=(('firefly', 0.016), ('glow', 0.004)), ambient='#6a9a86', fog_start=0, fog_end=64, sound=drip)
    biome_def('moonshaft_caverns', temp=0.4, downfall=0.2, precip=False, sky='#2a3480', fog='#3c4688', water='#5878c8', water_fog='#1c2c78', grass='#8090c8', foliage='#98a8d8',
              feats=g('piece_hunter_camp', 'ms_shafts', 'ms_crystal_floor', 'ms_crystal_ceil', 'ms_stalactites', 'ms_stalagmites', 'ms_flora', 'ms_glass', 'ms_geodes'),
              carvers=[m.L + c for c in carver_lists['moonshaft_caverns']], parts=(('end_rod', 0.0016), ('white_ash', 0.006)), ambient='#7a86c4', fog_start=0, fog_end=84, sound=quiet)
    biome_def('mirror_grotto', temp=0.5, downfall=0.5, precip=False, sky='#1c3470', fog='#2a5486', water='#4d9ad4', water_fog='#164c86', grass='#6aa0c0', foliage='#78b0cc',
              feats=g('piece_spirit_spring', 'piece_hunter_camp', 'mg_basins', 'mg_crystal_floor', 'mg_crystal_ceil', 'mg_icicles', 'mg_spires', 'mg_floor', 'mg_glass', 'mg_geodes', 'cave_lanterns'),
              carvers=[m.L + c for c in carver_lists['mirror_grotto']], parts=(('end_rod', 0.0022), ('glow', 0.003)), ambient='#5a86b6', fog_start=0, fog_end=64, sound=deep)
    biome_def('mist_halls', temp=0.45, downfall=0.6, precip=False, sky='#33447a', fog='#6c7aa0', water='#6a88b0', water_fog='#2c4468', grass='#80a0a8', foliage='#90b0b4',
              feats=g('piece_stone_hollow', 'piece_hunter_camp', 'mh_rings', 'mh_monoliths', 'mh_lamps', 'mh_stalactites', 'mh_stalagmites', 'mh_floor', 'cave_lamps'),
              carvers=[m.L + c for c in carver_lists['mist_halls']], parts=(('white_ash', 0.03), ('snowflake', 0.004)), ambient='#7e8ab4', fog_start=0, fog_end=36, sound=deep)
    biome_def('bone_warrens', temp=0.15, downfall=0.3, precip=False, sky='#2a2038', fog='#4a3c58', water='#4a5a88', water_fog='#1c2448', grass='#7a7088', foliage='#8a7c92',
              feats=g('piece_wolf_warren', 'piece_hunter_camp', 'bw_nests', 'bw_bones', 'bw_litter', 'bw_hearths', 'bw_runes', 'bw_statues', 'bw_vines', 'bw_lights', 'bw_stalactites'),
              carvers=[m.L + c for c in carver_lists['bone_warrens']], parts=(('snowflake', 0.008), ('white_ash', 0.006)), ambient='#9080a0', fog_start=0, fog_end=52, sound=quiet)


def table(m):
    """The multi_noise rows of the cave biomes: one cell of (temperature, humidity) each, the whole depth band below the surface."""
    T, H = m.T, m.H
    grid = [['bone_warrens', 'bone_warrens', 'mist_halls', 'moonshaft_caverns', 'moonshaft_caverns'],           # dry
            ['bone_warrens', 'mist_halls', 'mirror_grotto', 'mirror_grotto', 'moonshaft_caverns'],             # mid
            ['mirror_grotto', 'silverroot_hollows', 'silverroot_hollows', 'silverroot_hollows', 'silverroot_hollows']]   # wet
    rows = []
    for h in range(3):
        for t in range(5):
            b = grid[h][t]
            for e, er in enumerate(m.E):
                if h == 0 and t == 2 and e >= 1:
                    b = 'gloam_caverns'          # dry, mild, gentle country keeps the old quiet blue caves
                elif h == 0 and t == 2:
                    b = 'mist_halls'
                rows.append((b, [T[t], H[h], er]))
    out = []
    for b, (tr, hr, er) in m.merge([(b, r) for b, r in rows], 3):
        out.append({'biome': 'noctis:' + b, 'parameters': {'temperature': [tr[0], tr[1]], 'humidity': [hr[0], hr[1]], 'continentalness': [-1.2, 1.2], 'erosion': [er[0], er[1]],
                    'weirdness': [-1.0, 1.0], 'depth': [0.2, 1.1], 'offset': 0.0}})
    return out


def modifiers(m):
    """Biome modifiers: who lives down there."""
    spawns = {
        'silverroot_hollows': [('lantern_moth', 22, 3, 5), ('mist_weaver', 7, 1, 1), ('silver_stag', 3, 1, 1)],
        'moonshaft_caverns': [('lantern_moth', 10, 2, 4), ('mirror_double', 9, 1, 1)],
        'mirror_grotto': [('ferryman', 12, 1, 1), ('mirror_double', 12, 1, 1), ('mist_weaver', 8, 1, 1)],
        'mist_halls': [('grave_herald', 9, 1, 1), ('grave_knight', 6, 1, 1), ('mist_weaver', 14, 1, 1), ('crypt_archer', 6, 1, 2)],
        'bone_warrens': [('wild_werewolf', 16, 1, 3), ('scarred_werewolf', 10, 1, 2), ('young_werewolf', 14, 2, 4), ('packlord_werewolf', 1, 1, 1)],
    }
    d = m.D / 'neoforge/biome_modifier'
    d.mkdir(parents=True, exist_ok=True)
    keep = set()
    for b, lst in spawns.items():
        for mob, w, lo, hi in lst:
            name = f'limiar_cave_{b}_{mob}.json'
            keep.add(name)
            m.put(d / name, {'type': 'neoforge:add_spawns', 'biomes': ['noctis:' + b], 'spawners': {'type': 'noctis:' + mob, 'weight': w, 'minCount': lo, 'maxCount': hi}})
    for p in d.glob('limiar_cave_*.json'):
        if p.name not in keep:
            p.unlink()
