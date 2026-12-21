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
# rooted_loam is the whole mass of the Silverroot Hollows (without it a province of them would have no ore at all); gloam_loam is the topsoil of every surface and the Bone Warrens' bulk, so it is NOT a host (ore would speckle hillsides)
EXTRA_ORE_HOST = ('moonlime', 'cobbled_gloamstone', 'polished_gloamstone', 'rooted_loam')
STEPS = {}          # decoration step -> [feature names], filled by features()


def surface(m):
    """Surface rules of the cave biomes: the skin of the floor, the roof and the whole body of the rock."""
    B, seq, cond, biome, FLOOR, CEIL, noise, sdepth = m.B, m.seq, m.cond, m.biome, m.FLOOR, m.CEIL, m.noise, m.sdepth

    def strata(blocks, heights, lo=-60, hi=200, **axis):
        """The mass of the rock in bands (a few blocks each), highest first, so a wall reads as layered stone and not as one tone."""
        bands, y, i = [], hi, 0
        while y > lo:
            y -= heights[i % len(heights)]
            n = blocks[i % len(blocks)]
            bands.append(cond(m.yabove(y), B(n, **(axis if n == 'bone_mass' else {}))))
            i += 1
        return seq(*bands, B(blocks[0], **(axis if blocks[0] == 'bone_mass' else {})))

    def rule(b, floor, ceil, bulk, under=None):
        parts = [cond(FLOOR, floor), cond(CEIL, ceil)]
        if under:
            parts.append(cond(sdepth(offset=2), under))
        parts.append(bulk)
        return cond(biome(b), seq(*parts))
    return [
        # roots through loam: a floor of root mat and deep moss with peat in hollows; the roof of root mat and loam in patches; the mass of loam with peat pockets
        rule('silverroot_hollows', seq(cond(noise('surface', 0.25), B('deep_moss')), cond(noise('surface_secondary', -0.15, 0.2), B('gloam_peat')), cond(noise('patch', 0.1), B('mist_turf')), B('root_mat')),
             seq(cond(noise('calcite', 0.1), B('root_mat')), B('rooted_loam')), seq(cond(noise('packed_ice', 0.45), B('gloam_peat')), strata(['rooted_loam', 'rooted_loam', 'gloam_loam', 'rooted_loam', 'root_mat'], [4, 2, 5, 1, 3, 2])), under=B('rooted_loam')),
        # pale limestone in strata: bare stone, gravel, turf in the lee and polished patches; a roof of limestone with dressed patches
        rule('moonshaft_caverns', seq(cond(noise('surface', 0.4), B('pale_gravel')), cond(noise('surface_secondary', 0.15), B('silver_turf')), cond(noise('patch', 0.2), B('polished_gloamstone')), B('moonlime')),
             seq(cond(noise('calcite', 0.2), B('polished_gloamstone')), B('moonlime')), strata(['moonlime', 'moonlime', 'polished_gloamstone', 'moonlime', 'moonlime', 'gloamstone'], [3, 2, 1, 4, 2, 1])),
        # polished stone, mirror sand, gravel; a roof of polished stone with limestone patches
        rule('mirror_grotto', seq(cond(noise('surface', -0.2), B('mirror_sand')), cond(noise('surface_secondary', 0.25), B('pale_gravel')), cond(noise('patch', 0.25), B('moonlime')), B('mirror_sand')),
             seq(cond(noise('calcite', 0.15), B('moonlime')), B('polished_gloamstone')), strata(['polished_gloamstone', 'polished_gloamstone', 'moonlime', 'polished_gloamstone', 'gloamstone'], [4, 2, 1, 3, 1]), under=B('polished_gloamstone')),
        # old gloamstone, mist turf and moss drifts, rubble
        rule('mist_halls', seq(cond(noise('surface', 0.3), B('mist_turf')), cond(noise('surface_secondary', 0.0, 0.3), B('pale_gravel')), cond(noise('surface', -0.4), B('cobbled_gloamstone')), B('gloamstone')),
             seq(cond(noise('calcite', 0.3), B('cobbled_gloamstone')), B('gloamstone')), strata(['gloamstone', 'gloamstone', 'cobbled_gloamstone', 'gloamstone', 'gloam_loam'], [3, 4, 1, 2, 1])),
        # dry loam, peat and seams of old bone
        rule('bone_warrens', seq(cond(noise('surface', 0.3), B('gloam_peat')), cond(noise('surface_secondary', 0.1), B('gloam_loam')), B('gloam_peat')),
             seq(cond(noise('calcite', 0.2), B('cobbled_gloamstone')), B('gloam_loam')), seq(cond(noise('packed_ice', 0.6), B('bone_mass', axis='y')), strata(['gloam_loam', 'gloam_loam', 'cobbled_gloamstone', 'bone_mass', 'gloam_loam'], [4, 2, 1, 1, 3], axis='y'))),
    ]


def carvers(m):
    """New carvers: shapes the old caves lacked. Returns the carver table entries, and per cave biome its carver list."""
    cave, A = m.cave, lambda y: {'absolute': y}
    new = {
        'mist_hall': cave(0.05, A(30), A(125), (2.6, 3.8), (1.2, 1.8), (0.24, 0.42), (-0.35, -0.05)),          # wide, low, flat floors
        'warren': cave(0.55, A(50), A(150), (0.55, 0.85), (0.55, 0.85), (0.7, 1.0)),                             # many thin winding tunnels
        'chimney': cave(0.03, A(20), A(125), (0.8, 1.3), (2.2, 3.2), (1.6, 2.4)),                                # tall narrow shafts
        'mouth': cave(0.05, A(105), A(180), (1.0, 1.7), (0.8, 1.3), (0.5, 0.9)),                                  # near the surface: the entrances
        'grotto': cave(0.045, A(25), A(110), (2.2, 3.4), (1.5, 2.4), (0.55, 1.0), (-0.9, -0.3)),                    # high-roofed rooms with room for spires, pools and arches
    }
    base = ['cave', 'ravine', 'mouth']
    lists = {'gloam_caverns': ['cave', 'hall', 'ravine', 'mouth'],
             'silverroot_hollows': base + ['hall', 'chimney', 'grotto'],
             'moonshaft_caverns': base + ['hall', 'chimney', 'grotto'],
             'mirror_grotto': base + ['hall', 'grotto'],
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

    HOSTS = ('rooted_loam', 'gloam_loam', 'moonlime', 'gloamstone', 'cobbled_gloamstone', 'polished_gloamstone')
    m.put(m.D / 'tags/block/limiar_glow_hosts.json', {'replace': False, 'values': ['noctis:' + h for h in HOSTS]})

    def glow(block, size, n, **p):
        """Veins of a glowing block inside the wall: only where the rock is open to a cave do they show, and then they are the wall's own lamps (docs/LIMIAR.md)."""
        return ({'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': size, 'targets': [
            {'state': state(block, **p), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'noctis:limiar_glow_hosts'}}]}},
            [count(n), SQUARE, hrange({'absolute': -40}, {'absolute': 80}), BIOME])

    def facing_pick(block, **extra):
        return m.facings(lambda f: simple(SP(block, facing=f, **extra)))

    def crystal(facing):
        return simple(SP('moon_crystal', facing=facing, waterlogged=False))

    # ---- set pieces (br.noctis.CaveWorks.piece, templates by tools/limiar_cave_pieces.py). First in the step: the plants and roots grow round them, not through them.
    add(7, 'piece_wolf_warren', wonder('piece_wolf_warren'), [rarity(2)] + floor(18))
    add(7, 'piece_spirit_spring', wonder('piece_spirit_spring'), [rarity(4)] + floor(6))
    add(7, 'piece_stone_hollow', wonder('piece_stone_hollow'), [rarity(4)] + floor(6))
    add(7, 'piece_hunter_camp', wonder('piece_hunter_camp'), [rarity(22)] + floor(4))
    add(7, 'piece_moon_shrine', wonder('piece_moon_shrine'), [rarity(5)] + floor(8))
    add(7, 'piece_hunter_mine', wonder('piece_hunter_mine'), [rarity(9)] + floor(8))
    add(7, 'piece_spirit_hollow', wonder('piece_spirit_hollow'), [rarity(5)] + floor(8))

    # ---- Silverroot Hollows: roots of the forest above, hung with beads that are lamps (light 8), pillars, curtains, groves of pale mushrooms, mossy pools, root arches
    add(7, 'sr_roots', column([(UI(1, 6), SP('silver_root'))], direction='down'), ceil(300))
    add(7, 'sr_curtains', column([(UI(2, 4), SP('hang_moss'))], direction='down'), patch_ceil(8, 10, 3))
    add(7, 'sr_sheets', wonder('root_curtain'), ceil(36))
    add(7, 'sr_mushrooms', wonder('cave_mushroom'), floor(34))
    add(7, 'sr_groves', wonder('mushroom_grove'), floor(40))
    add(7, 'sr_pillars', wonder('root_pillar'), floor(14))
    add(7, 'sr_arches', wonder('cave_arch'), floor(14))
    add(7, 'sr_floor', flora(('moon_fern', 6), ('mist_moss', 5), ('glow_caps', 4), ('spirit_lantern', 2), ('silverbloom', 2)), patch_floor(18, 14, 4))
    add(7, 'sr_pools', wonder('cave_pool'), floor(18))
    add(7, 'sr_spires_floor', wonder('spire_floor'), floor(40))
    add(7, 'sr_spires_ceil', wonder('spire_ceil'), ceil(70))
    add(6, 'sr_glow_pale', *glow('cap_pale', 5, 60))
    add(6, 'sr_glow_dusk', *glow('cap_dusk', 4, 16))
    add(10, 'sr_mouths', wonder('moon_shaft'), [rarity(2)] + floor(6))

    # ---- Moonshaft Caverns: lilac limestone, moon crystal mounds and drips, spires and columns, pools, a natural bridge of stone, and the shafts of light
    add(10, 'ms_shafts', wonder('moon_shaft'), [rarity(2)] + floor(8))
    add(7, 'ms_crystal_floor', crystal('up'), patch_floor(28, 6, 3))
    add(7, 'ms_crystal_ceil', crystal('down'), patch_ceil(28, 6, 3))
    add(7, 'ms_mounds', wonder('crystal_mound'), floor(55))
    add(7, 'ms_drips', wonder('crystal_drip'), ceil(55))
    add(7, 'ms_spires_floor', wonder('spire_floor'), floor(60))
    add(7, 'ms_spires_ceil', wonder('spire_ceil'), ceil(90))
    add(7, 'ms_stalactites', column([(UI(1, 6), SP('moonlime'))], direction='down', tip=True), ceil(60))
    add(7, 'ms_stalagmites', column([(UI(1, 4), SP('moonlime'))], direction='up', tip=True), floor(30))
    add(7, 'ms_arches', wonder('cave_arch'), floor(12))
    add(7, 'ms_pools', wonder('cave_pool'), floor(10))
    add(7, 'ms_sheets', wonder('root_curtain'), ceil(5))
    add(6, 'ms_glow', *glow('moon_crystal_block', 7, 110))
    add(7, 'ms_flora', flora(('mist_moss', 4), ('moon_fern', 2), ('silverbloom', 2), ('glow_caps', 1)), floor(50))
    add(6, 'ms_glass', {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': 9, 'targets': [
        {'state': state('mirror_glass'), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'noctis:limiar_ore_replaceables'}}]}},
        [count(26), SQUARE, hrange({'absolute': -40}, {'absolute': 150}), BIOME])

    # ---- Mirror Grotto: broad pools of still water, crystal mounds, glass-tipped spires, an arch of polished stone with a lamp on its crown
    add(7, 'mg_pools', wonder('cave_pool'), floor(30))
    add(7, 'mg_mounds', wonder('crystal_mound'), floor(50))
    add(7, 'mg_drips', wonder('crystal_drip'), ceil(50))
    add(7, 'mg_crystal_floor', crystal('up'), patch_floor(24, 9, 3))
    add(7, 'mg_crystal_ceil', crystal('down'), patch_ceil(22, 8, 3))
    add(7, 'mg_icicles', column([(UI(1, 4), SP('mirror_glass'))], direction='down'), ceil(60))
    add(7, 'mg_spires', column([(UI(1, 3), SP('mirror_glass'))], direction='up'), floor(26))
    add(7, 'mg_rock_floor', wonder('spire_floor'), floor(40))
    add(7, 'mg_rock_ceil', wonder('spire_ceil'), ceil(60))
    add(7, 'mg_arches', wonder('cave_arch'), floor(10))
    add(7, 'mg_floor', flora(('wisp_reed', 5), ('spirit_lantern', 3), ('mist_moss', 3), ('glow_caps', 2)), patch_floor(16, 12, 4))
    add(6, 'mg_glow', *glow('moon_crystal_block', 6, 90))
    add(10, 'mg_mouths', wonder('moon_shaft'), [rarity(3)] + floor(6))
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

    # ---- Mist Halls: old gloamstone under a heavy fog, rings of standing stones, lintel arches with a lamp on the crown, dark pools with reeds, moss curtains, lamps
    add(7, 'mh_rings', wonder('standing_ring'), floor(10))
    add(7, 'mh_monoliths', simple(WP(*[(state('mirror_monolith', facing=f), 1) for f in ('north', 'east', 'south', 'west')])), [rarity(3)] + floor(3))
    add(7, 'mh_lamps', column([(UI(2, 3), SP('polished_gloamstone')), (1, SP('spirit_lamp'))], direction='up'), floor(90))
    add(7, 'mh_spires_floor', wonder('spire_floor'), floor(50))
    add(7, 'mh_spires_ceil', wonder('spire_ceil'), ceil(70))
    add(7, 'mh_stalactites', column([(UI(2, 7), SP('cobbled_gloamstone'))], direction='down', tip=True), ceil(44))
    add(7, 'mh_stalagmites', column([(UI(2, 5), SP('cobbled_gloamstone'))], direction='up', tip=True), floor(16))
    add(7, 'mh_arches', wonder('cave_arch'), floor(14))
    add(7, 'mh_pools', wonder('cave_pool'), floor(12))
    add(7, 'mh_sheets', wonder('root_curtain'), ceil(24))
    add(7, 'mh_groves', wonder('mushroom_grove'), floor(24))
    add(7, 'mh_mounds', wonder('crystal_mound'), floor(36))
    add(7, 'mh_drips', wonder('crystal_drip'), ceil(36))
    add(7, 'mh_floor', flora(('mist_moss', 7), ('silverbloom', 2), ('wisp_reed', 2), ('glow_caps', 3), ('spirit_lantern', 3)), patch_floor(30, 14, 5))
    add(6, 'mh_glow', *glow('moon_crystal_block', 5, 200))
    add(10, 'mh_mouths', wonder('moon_shaft'), [rarity(3)] + floor(6))

    # ---- Bone Warrens: nests, bones, hearths, runes, wolf statues, moon vines in curtains, glow caps for light
    add(7, 'bw_nests', wonder('warren_nest'), floor(14))
    add(7, 'bw_bones', facing_pick('bone_pile'), floor(24))
    add(7, 'bw_litter', flora(('scattered_bones', 8), ('skeleton_remains', 1), ('rib_bones', 1)), floor(36))
    add(7, 'bw_hearths', facing_pick('bone_campfire', lit=True), [rarity(3)] + floor(3))
    add(7, 'bw_runes', facing_pick('frost_rune_stone', lit=True), [rarity(2)] + floor(3))
    add(7, 'bw_statues', m.facings(lambda f: column([(1, SP('frost_wolf_statue', facing=f, half='lower')), (1, SP('frost_wolf_statue', facing=f, half='upper'))])), [rarity(6)] + floor(3))
    add(7, 'bw_vines', column([(UI(2, 5), SP('moon_vine'))], direction='down'), ceil(80))
    add(7, 'bw_sheets', wonder('root_curtain'), ceil(26))
    add(7, 'bw_groves', wonder('mushroom_grove'), floor(34))
    add(7, 'bw_lights', flora(('frost_lamp_shroom', 4), ('glow_caps', 5), ('spirit_lantern', 2), ('mist_moss', 3)), patch_floor(30, 9, 4))
    add(7, 'bw_spires_floor', wonder('spire_floor'), floor(40))
    add(7, 'bw_spires_ceil', wonder('spire_ceil'), ceil(60))
    add(7, 'bw_stalactites', column([(UI(1, 4), SP('cobbled_gloamstone'))], direction='down', tip=True), ceil(40))
    add(6, 'bw_glow', *glow('frost_lamp_shroom', 3, 170))
    add(10, 'bw_mouths', wonder('moon_shaft'), [rarity(3)] + floor(6))
    return STEPS


def biomes(m):
    """The biome definitions (colour, fog, particles, sound, feature lists)."""
    biome_def, g, QUIET = m.biome_def, m.g, m.QUIET
    quiet = QUIET
    drip = dict(QUIET, additions={'sound': 'minecraft:ambient.warped_forest.additions', 'tick_chance': 0.004})
    deep = dict(QUIET, additions={'sound': 'minecraft:ambient.soul_sand_valley.additions', 'tick_chance': 0.003})
    carver_lists = m.CAVE_CARVERS
    common = ('pale_gravel_veins', 'loam_veins')
    biome_def('silverroot_hollows', temp=0.6, downfall=0.9, precip=False, sky='#1c3a3c', fog='#2a4e48', water='#3f8a78', water_fog='#10342e', grass='#5e9a82', foliage='#6aaa88',
              feats=g('piece_spirit_spring', 'piece_spirit_hollow', 'piece_hunter_camp', 'piece_hunter_mine', 'sr_roots', 'sr_curtains', 'sr_sheets', 'sr_mushrooms', 'sr_groves', 'sr_pillars', 'sr_arches',
                      'sr_glow_pale', 'sr_glow_dusk', 'sr_floor', 'sr_pools', 'sr_spires_floor', 'sr_spires_ceil', 'sr_mouths', 'cave_lanterns'),
              carvers=[m.L + c for c in carver_lists['silverroot_hollows']], parts=(('firefly', 0.02), ('glow', 0.006), ('spore_blossom_air', 0.004)), ambient='#7aaa96', fog_start=0, fog_end=70, sound=drip)
    biome_def('moonshaft_caverns', temp=0.4, downfall=0.2, precip=False, sky='#2a3480', fog='#4a5498', water='#5878c8', water_fog='#1c2c78', grass='#8090c8', foliage='#98a8d8',
              feats=g('piece_moon_shrine', 'piece_hunter_camp', 'piece_hunter_mine', 'ms_shafts', 'ms_crystal_floor', 'ms_crystal_ceil', 'ms_mounds', 'ms_drips', 'ms_spires_floor', 'ms_spires_ceil',
                      'ms_glow', 'ms_stalactites', 'ms_stalagmites', 'ms_arches', 'ms_pools', 'ms_sheets', 'ms_flora', 'ms_glass', 'ms_geodes'),
              carvers=[m.L + c for c in carver_lists['moonshaft_caverns']], parts=(('end_rod', 0.003), ('white_ash', 0.01)), ambient='#8a96d6', fog_start=0, fog_end=60, sound=quiet)
    biome_def('mirror_grotto', temp=0.5, downfall=0.5, precip=False, sky='#1c3470', fog='#2a5486', water='#4d9ad4', water_fog='#164c86', grass='#6aa0c0', foliage='#78b0cc',
              feats=g('piece_spirit_spring', 'piece_moon_shrine', 'piece_hunter_camp', 'mg_pools', 'mg_mounds', 'mg_drips', 'mg_crystal_floor', 'mg_crystal_ceil', 'mg_icicles', 'mg_spires', 'mg_rock_floor',
                      'mg_rock_ceil', 'mg_arches', 'mg_glow', 'mg_floor', 'mg_mouths', 'mg_glass', 'mg_geodes', 'cave_lanterns'),
              carvers=[m.L + c for c in carver_lists['mirror_grotto']], parts=(('end_rod', 0.003), ('glow', 0.004)), ambient='#6a96c6', fog_start=0, fog_end=60, sound=deep)
    biome_def('mist_halls', temp=0.45, downfall=0.6, precip=False, sky='#33447a', fog='#7a88b0', water='#6a88b0', water_fog='#2c4468', grass='#80a0a8', foliage='#90b0b4',
              feats=g('piece_stone_hollow', 'piece_moon_shrine', 'piece_hunter_camp', 'piece_hunter_mine', 'mh_rings', 'mh_monoliths', 'mh_lamps', 'mh_spires_floor', 'mh_spires_ceil', 'mh_stalactites',
                      'mh_stalagmites', 'mh_arches', 'mh_glow', 'mh_pools', 'mh_sheets', 'mh_groves', 'mh_mounds', 'mh_drips', 'mh_floor', 'mh_mouths', 'cave_lamps'),
              carvers=[m.L + c for c in carver_lists['mist_halls']], parts=(('white_ash', 0.04), ('snowflake', 0.006), ('end_rod', 0.001)), ambient='#8e9ac4', fog_start=0, fog_end=34, sound=deep)
    biome_def('bone_warrens', temp=0.15, downfall=0.3, precip=False, sky='#2a2038', fog='#54446a', water='#4a5a88', water_fog='#1c2448', grass='#7a7088', foliage='#8a7c92',
              feats=g('piece_wolf_warren', 'piece_hunter_camp', 'piece_hunter_mine', 'bw_nests', 'bw_bones', 'bw_litter', 'bw_hearths', 'bw_runes', 'bw_statues', 'bw_vines', 'bw_sheets', 'bw_groves',
                      'bw_lights', 'bw_glow', 'bw_spires_floor', 'bw_spires_ceil', 'bw_stalactites', 'bw_mouths'),
              carvers=[m.L + c for c in carver_lists['bone_warrens']], parts=(('snowflake', 0.01), ('white_ash', 0.008), ('soul', 0.0012)), ambient='#a090b4', fog_start=0, fog_end=52, sound=quiet)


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
