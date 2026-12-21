"""Limiar world generation: noise settings, density functions, carvers, features, nine biomes, the multi_noise table,
the dimension JSON, the GameTest preset entry and biome names.

Run from the repository root:  python tools/limiar_world.py   (after tools/limiar_blocks.py and tools/gehena_world.py)
Writes data/asset JSON only. Idempotent. See docs/LIMIAR.md for the role of the dimension and tools/limiar_census.py for the proof.

The Limiar is the twilight borderland, not a copy of the Overworld and not a pale Gehena: its own noise settings (gentle, readable
ground with lakes and a few cliffs), its own stone (gloamstone, nothing vanilla below the surface either), its own biomes and
features. No Overworld or Gehena biome, no vanilla ground block and no vanilla mob list can reach it: the script fails if one does.
The Overworld creatures that used to spawn here are gone from every biome; the Limiar's own spirits come from biome modifiers bound to
the tag noctis:is_limiar (br.noctis.Fiends, data/noctis/neoforge/biome_modifier/limiar_*.json).
"""
from pathlib import Path
import itertools
import json
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
D = RES / 'data/noctis'
W = D / 'worldgen'
A = RES / 'assets/noctis'
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.2.130-merged.jar'
L = 'noctis:limiar/'
WRITTEN = []
# Vanilla block states the Limiar may place: air, the sea and the springs, and bedrock. No vanilla ore: the ores are the realm's own (RealmOres).
VANILLA_OK = {'air', 'cave_air', 'water', 'lava', 'bedrock'}


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf8')
    WRITTEN.append(p)


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def mc(n):
    return n if ':' in n else ('minecraft:' + n if n in VANILLA_OK else 'noctis:' + n)


def state(n, **props):
    s = {'Name': mc(n)}
    if props:
        s['Properties'] = {k: (str(v).lower() if isinstance(v, bool) else str(v)) for k, v in props.items()}
    return s


class Vanilla:
    def __init__(self):
        self.z = zipfile.ZipFile(JAR) if JAR.exists() else None
        self.names = set(self.z.namelist()) if self.z else set()

    def json(self, path):
        return json.loads(self.z.read('data/minecraft/' + path).decode())

    def has(self, kind, rid):
        return f'data/minecraft/{kind}/{rid}.json' in self.names

    def src(self, cls):
        return self.z.read(cls).decode()


V = Vanilla()
if not V.z:
    sys.exit('Minecraft jar not found at ' + str(JAR) + ' (run a Gradle build once to create it).')

# ---------------------------------------------------------------- density functions
# Copy of the overworld terrain functions under noctis:limiar/*, made gentle:
#  * continents: the Gehena frequency (big landmasses) shifted so lakes and seas cover about 15% (tools/limiar_census.py)
#  * offset: pulled toward sea level (x0.55 around the base height): ocean floors rise to lakes 10 to 30 blocks deep, hills and
#    mountains are lower, so the cliffs of the Glass Cliffs stand about 40 blocks over the land instead of 120
#  * jaggedness x0.3: no needle peaks; factor x1.3: the 3D noise has less say, so no overhangs and floating rock
OW = re.compile(r'minecraft:overworld/(?!caves/)')
CONTINENT_SHIFT = 0.2
OFFSET_K = 0.82   # was 0.55 (round 1): the ranges and tors of a wolf country need real height
TEMPERATURE_SCALE = 0.8
LAKE_FLOOR = -0.5 - 0.07
ISLAND_HEIGHT = 0.125
ISLAND_SEED = 0.3
RANGE_BOOST = 1.5   # was 0.8: ridges and cliffs stand tall over the moor
for name in ['continents', 'erosion', 'ridges', 'ridges_folded', 'offset', 'factor', 'jaggedness', 'depth', 'sloped_cheese', 'base_3d_noise']:
    v = json.loads(OW.sub(L, json.dumps(V.json(f'worldgen/density_function/overworld/{name}.json'))))
    if name == 'continents':
        inner = v['argument']
        inner['xz_scale'] = 0.2
        v = {'type': 'minecraft:flat_cache', 'argument': {'type': 'minecraft:add', 'argument1': CONTINENT_SHIFT, 'argument2': inner}}
    if name == 'offset':
        v = {'type': 'minecraft:add', 'argument1': round(-0.5 * (1 - OFFSET_K), 4), 'argument2': {'type': 'minecraft:mul', 'argument1': OFFSET_K, 'argument2': v}}
        # The lakes are shallow plains of mirror-water: nothing is deeper than about 9 blocks, and where a slow noise is high the floor
        # rises into low islands of sand a few blocks over the water (offset 0.0078 per block).
        v = {'type': 'minecraft:max', 'argument1': v, 'argument2': LAKE_FLOOR}
        bump = {'type': 'minecraft:mul', 'argument1': ISLAND_HEIGHT, 'argument2': {'type': 'minecraft:clamp', 'min': 0.0, 'max': 1.0, 'input': {
            'type': 'minecraft:mul', 'argument1': 4.0, 'argument2': {'type': 'minecraft:add', 'argument1': -ISLAND_SEED,
            'argument2': {'type': 'minecraft:noise', 'noise': 'minecraft:surface', 'xz_scale': 0.55, 'y_scale': 0.0}}}}}
        v = {'type': 'minecraft:range_choice', 'input': v, 'min_inclusive': -2.0, 'max_exclusive': -0.5, 'when_in_range': {'type': 'minecraft:add', 'argument1': v, 'argument2': bump},
             'when_out_of_range': v}
        # Ranges rise 1.8x over the land above +15 blocks (continuous at that line), so the Glass Cliffs stand tall while the heath stays low.
        v = {'type': 'minecraft:add', 'argument1': v, 'argument2': {'type': 'minecraft:mul', 'argument1': RANGE_BOOST, 'argument2': {
            'type': 'minecraft:max', 'argument1': {'type': 'minecraft:add', 'argument1': v, 'argument2': 0.38}, 'argument2': 0.0}}}
    if name == 'jaggedness':
        v = {'type': 'minecraft:mul', 'argument1': 0.6, 'argument2': v}   # was 0.3: crags, not terraces
    if name == 'factor':
        v = {'type': 'minecraft:mul', 'argument1': 1.2, 'argument2': v}
    put(W / 'density_function/limiar' / (name + '.json'), v)

# ---------------------------------------------------------------- surface rules
INF = 1.7976931348623157e308


def B(n, **p):
    return {'type': 'minecraft:block', 'result_state': state(n, **p)}


def seq(*r):
    return {'type': 'minecraft:sequence', 'sequence': list(r)}


def cond(c, then):
    return {'type': 'minecraft:condition', 'if_true': c, 'then_run': then}


def biome(*ids):
    return {'type': 'minecraft:biome', 'biome_is': ['noctis:' + i for i in ids]}


def sdepth(offset=0, add=False, rng=0, surface='floor'):
    return {'type': 'minecraft:stone_depth', 'add_surface_depth': add, 'offset': offset, 'secondary_depth_range': rng, 'surface_type': surface}


def water(offset=-1, mult=0, add=False):
    return {'type': 'minecraft:water', 'add_stone_depth': add, 'offset': offset, 'surface_depth_multiplier': mult}


def yabove(y, mult=0, add=False):
    return {'type': 'minecraft:y_above', 'add_stone_depth': add, 'anchor': {'absolute': y}, 'surface_depth_multiplier': mult}


def noise(n, lo, hi=INF):
    return {'type': 'minecraft:noise_threshold', 'max_threshold': hi, 'min_threshold': lo, 'noise': 'minecraft:' + n}


def NOT(c):
    return {'type': 'minecraft:not', 'invert': c}


def AND(*cs_then):
    *cs, then = cs_then
    for c in reversed(cs):
        then = cond(c, then)
    return then


STEEP = {'type': 'minecraft:steep'}
FLOOR = sdepth()
UNDER = sdepth(add=True)
CEIL = sdepth(surface='ceiling')
DRY = water()


def pools(lo, hi, threshold, fluid):
    """Swamp-style pools: the floor block between lo and hi becomes the fluid where surface_swamp > threshold."""
    return AND(yabove(lo), NOT(yabove(hi)), noise('surface_swamp', threshold), fluid)


WATER = B('water', level=0)
# Each surface biome: a dry top, what lies under it, and what lies on the bed of a lake. Rock shows on steep slopes.
SODS = ('twilight_sod', 'silver_turf', 'heather_turf', 'silverwood_duff', 'gloam_peat', 'elder_litter', 'needle_mat', 'root_mat', 'thorn_litter', 'mist_turf', 'deep_moss')
SURFACE_BIOMES = ('pale_heath', 'shrine_downs', 'silverwood', 'gloam_marsh', 'wraith_moors', 'glass_cliffs', 'spirit_fen', 'mirror_shallows',
                  'moon_pinewood', 'fang_thicket', 'rootfall', 'mist_grove')
# One ground cover per landscape, so a screenshot tells the biomes apart before any feature shows: silver turf on the open heath, twilight sod on
# the downs (with worn gravel paths and plazas of polished stone), dark duff under the silverwood, black peat in the marsh, heather on the moors,
# bare banded stone on the cliffs, loam and sod round the fen pools, sand and gravel in the shallows.
surface = [
    cond(biome('pale_heath'), seq(
        cond(FLOOR, seq(
            AND(STEEP, yabove(92), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.84), B('pale_gravel')),   # was 0.6: whole plains of gravel; now only small bald patches
                cond(noise('surface', 0.62, 0.84), B('gloam_loam')),   # a worn brown rim round each patch
                cond(noise('surface_secondary', 0.45), B('twilight_sod')),   # green dells
                cond(noise('surface_secondary', -1.0, -0.55), B('heather_turf')),   # a few patches of bloom
                B('silverwood_duff'))),
            B('mirror_sand'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('shrine_downs'), seq(
        cond(FLOOR, seq(
            AND(STEEP, yabove(92), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', -1.0, -0.8), B('pale_gravel')),   # worn paths of gravel between the shrines
                cond(noise('surface_secondary', 0.62), B('polished_gloamstone')),   # old paving
                cond(noise('surface', 0.3, 0.55), B('silverwood_duff')),
                B('twilight_sod'))),
            B('mirror_sand'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('silverwood'), seq(   # Elder Wood: a floor of fallen amber leaves, moss drifts in the hollows, duff where the roots break the litter, a few clearings
        cond(FLOOR, seq(
            AND(STEEP, yabove(92), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.72), B('twilight_sod')),   # clearings
                cond(noise('surface_secondary', 0.38), B('deep_moss')),
                cond(noise('surface_secondary', -1.0, -0.5), B('silverwood_duff')),
                B('elder_litter'))),
            B('gloam_loam'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('gloam_marsh'), seq(
        cond(FLOOR, seq(
            pools(60, 63, 0.0, WATER),
            cond(DRY, seq(
                cond(noise('surface', 0.6), B('gloam_loam')),
                B('gloam_peat'))),
            B('gloam_peat'))),
        cond(UNDER, B('gloam_peat')))),
    cond(biome('wraith_moors'), seq(   # heather and duff on the slopes; bare stone only on the crags and in thin outcrops, not whole hillsides
        cond(FLOOR, seq(
            AND(STEEP, yabove(84), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.82), B('gloamstone')),
                cond(noise('surface', -1.0, -0.85), B('pale_gravel')),
                cond(noise('surface_secondary', 0.55), B('twilight_sod')),
                cond(noise('surface_secondary', -0.05), B('heather_turf')),
                B('silverwood_duff'))),
            B('pale_gravel'))),
        cond(UNDER, seq(cond(noise('surface', 0.6), B('gloamstone')), B('gloam_loam'))))),
    cond(biome('moon_pinewood'), seq(   # a mat of silver needles, pale turf in the glades, bare loam in thin patches, gravel only on the crags
        cond(FLOOR, seq(
            AND(STEEP, yabove(96), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.78), B('silver_turf')),
                cond(noise('surface_secondary', 0.5), B('deep_moss')),
                cond(noise('surface_secondary', -1.0, -0.55), B('gloam_loam')),
                B('needle_mat'))),
            B('gloam_loam'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('fang_thicket'), seq(   # black earth, spines and dried leaves: nothing grows under the thorns but the thorns
        cond(FLOOR, seq(
            AND(STEEP, yabove(96), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.45), B('gloam_peat')),
                cond(noise('surface_secondary', 0.55), B('gloam_loam')),
                B('thorn_litter'))),
            B('gloam_peat'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('rootfall'), seq(   # a floor of a web of old roots, moss in the folds, loam between, stone only in the ravines
        cond(FLOOR, seq(
            AND(STEEP, yabove(92), B('gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.66), B('deep_moss')),
                cond(noise('surface_secondary', 0.4), B('gloam_loam')),
                B('root_mat'))),
            B('gloam_loam'))),
        cond(UNDER, seq(cond(noise('surface', 0.7), B('gloamstone')), B('gloam_loam'))))),
    cond(biome('mist_grove'), seq(   # wet pale grass, moss and peat round the pools
        cond(FLOOR, seq(
            pools(60, 63, 0.45, WATER),
            cond(DRY, seq(
                cond(noise('surface', 0.5), B('gloam_peat')),
                cond(noise('surface_secondary', -0.1), B('deep_moss')),
                B('mist_turf'))),
            B('gloam_peat'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('glass_cliffs'), seq(
        cond(FLOOR, seq(
            cond(STEEP, B('polished_gloamstone')),
            cond(DRY, seq(
                cond(noise('surface', 0.45), B('mirror_sand')),
                cond(noise('surface', -0.2, 0.3), B('pale_gravel')),
                AND(yabove(104), noise('surface_secondary', -0.2), B('silver_turf')),   # the snow of the high crags
                cond(noise('surface_secondary', 0.1), B('heather_turf')),
                B('polished_gloamstone'))),
            B('mirror_sand'))),
        cond(UNDER, B('polished_gloamstone')))),
    cond(biome('spirit_fen'), seq(
        cond(FLOOR, seq(
            pools(60, 63, -0.25, WATER),
            cond(DRY, seq(
                cond(noise('surface', 0.3), B('twilight_sod')),
                B('gloam_loam'))),
            B('gloam_loam'))),
        cond(UNDER, B('gloam_loam')))),
    cond(biome('mirror_shallows'), seq(
        cond(FLOOR, seq(
            cond(DRY, seq(cond(noise('surface', 0.5), B('pale_gravel')), B('mirror_sand'))),
            cond(noise('surface', 0.5), B('pale_gravel')),
            B('mirror_sand'))),
        cond(UNDER, B('mirror_sand')))),
]
# The mass of the Glass Cliffs is banded in gloamstone and polished gloamstone above y 74, so the cliffs read as strata.
bands, y, i = [], 200, 0
while y > 74:
    h = [2, 1, 3, 1, 2, 4, 1][i % 7]
    y -= h
    bands.append(cond(yabove(y), B(['polished_gloamstone', 'polished_gloamstone', 'gloamstone', 'polished_gloamstone', 'cobbled_gloamstone', 'polished_gloamstone'][i % 6])))
    i += 1
strata = cond(biome('glass_cliffs'), cond(yabove(74), seq(*bands)))
import limiar_caves as LC  # noqa: E402  (the five cave biomes: docs/LIMIAR.md, "Caves")
M = sys.modules[__name__]
underground = [
    cond(biome('gloam_caverns'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.5), B('pale_gravel')),
            cond(noise('surface', -0.4, 0.1), B('gloam_loam')),
            B('gloamstone'))),
        cond(CEIL, B('gloamstone')))),
    *LC.surface(M),
]
surface_rule = seq(
    cond({'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'above_bottom': 5}, 'random_name': 'minecraft:bedrock_floor',
          'true_at_and_below': {'above_bottom': 0}}, B('bedrock')),
    cond({'type': 'minecraft:above_preliminary_surface'}, seq(*surface)),
    *underground,
    strata,
)

ns = V.json('worldgen/noise_settings/overworld.json')
ns = json.loads(OW.sub(L, json.dumps(ns)))
ns['default_block'] = state('gloamstone')
ns['default_fluid'] = state('water', level=0)
ns['sea_level'] = 63
ns['aquifers_enabled'] = True
ns['ore_veins_enabled'] = False      # vanilla veins are raw ore, tuff and granite
# No accidental water below the surface: with the floodedness of an aquifer at -1 its level is 'way below', so a cave is air wherever it is. Seas and lakes still flood the caves within
# 12 blocks of their floor (that case does not read the noise); every pool in a cave is a designed one (CaveWorks.pool), see docs/LIMIAR.md.
ns['noise_router']['fluid_level_floodedness'] = -1.0
from surface_balance import balance  # noqa: E402  (long strata sequences become trees, docs/PERFORMANCE.md)
ns['surface_rule'] = balance(surface_rule)
ns['noise_router']['temperature']['xz_scale'] = TEMPERATURE_SCALE
put(W / 'noise_settings/limiar.json', ns)

# ---------------------------------------------------------------- block tags
GROUND = [*SODS, 'gloam_loam', 'pale_gravel', 'mirror_sand', 'gloamstone', 'cobbled_gloamstone', 'polished_gloamstone', 'gloamstone_bricks',
          'spirit_quartz_ore', 'mirror_silver_ore', 'gloam_coal_ore', 'spirit_iron_ore', 'gloam_copper_ore', 'frostgold_ore', 'moonlit_redstone_ore',
          'silverroot_lapis_ore', 'silverroot_diamond_ore', 'cliff_emerald_ore', 'gloam_bloodstone_ore', 'gloam_moonsteel_ore', 'gloam_sunstone_ore',
          *LC.EXTRA_GROUND]
CARVE = '#noctis:limiar_carver_replaceables'
put(D / 'tags/block/limiar_carver_replaceables.json', {'replace': False, 'values': [mc(x) for x in GROUND]})
put(D / 'tags/block/limiar_ground.json', {'replace': False, 'values': [{'id': 'noctis:' + x, 'required': False} for x in (*SODS, 'gloam_loam', 'pale_gravel', 'mirror_sand', 'gloamstone', 'polished_gloamstone', *LC.EXTRA_GROUND)]})
ORE_HOST = '#noctis:limiar_ore_replaceables'
put(D / 'tags/block/limiar_ore_replaceables.json', {'replace': False, 'values': ['noctis:gloamstone', *['noctis:' + x for x in LC.EXTRA_ORE_HOST]]})

# ---------------------------------------------------------------- carvers
DEBUG = V.json('worldgen/configured_carver/cave.json')['config']['debug_settings']


def U(lo, hi, t='minecraft:uniform'):
    return {'type': t, 'min_inclusive': lo, 'max_exclusive': hi}


def cave(prob, ylo, yhi, hr, vr, ys, floor=(-1.0, -0.4)):
    return {'type': 'minecraft:cave', 'config': {
        'debug_settings': DEBUG, 'floor_level': U(*floor), 'horizontal_radius_multiplier': U(*hr), 'lava_level': {'above_bottom': 8},
        'probability': prob, 'replaceable': CARVE, 'vertical_radius_multiplier': U(*vr),
        'y': {'type': 'minecraft:uniform', 'min_inclusive': ylo, 'max_inclusive': yhi}, 'yScale': U(*ys)}}


def canyon(prob, ylo, yhi, yscale, thick, hfac):
    c = V.json('worldgen/configured_carver/canyon.json')
    cfg = c['config']
    cfg['probability'] = prob
    cfg['replaceable'] = CARVE
    cfg['y'] = {'type': 'minecraft:uniform', 'min_inclusive': ylo, 'max_inclusive': yhi}
    cfg['yScale'] = yscale
    cfg['shape']['thickness'] = {'type': 'minecraft:trapezoid', 'min': 0.0, 'max': thick, 'plateau': 3.0}
    cfg['shape']['horizontal_radius_factor'] = U(*hfac)
    return c


# Quiet caves: fewer and rounder than the Overworld's, a few deep halls, one rare ravine.
CARVERS = {
    'cave': cave(0.1, {'above_bottom': 8}, {'absolute': 90}, (1.0, 2.0), (0.8, 1.4), (0.5, 1.1)),
    'hall': cave(0.03, {'absolute': -40}, {'absolute': 20}, (3.0, 5.0), (1.8, 2.6), (0.7, 1.1), (-0.9, -0.4)),
    'ravine': canyon(0.02, {'absolute': 40}, {'absolute': 100}, 3.0, 5.0, (0.8, 1.2)),   # was 0.008 from y 10: ravines that cut the surface, not only the rock below
}
CARVERS['cave'] = cave(0.1, {'above_bottom': 8}, {'absolute': 130}, (1.0, 2.0), (0.8, 1.4), (0.5, 1.1))   # the caves reach the high ground: a Limiar surface is ~170
CARVERS['ravine'] = canyon(0.02, {'absolute': 40}, {'absolute': 150}, 3.0, 5.0, (0.8, 1.2))
_new, CAVE_CARVERS = LC.carvers(M)
CARVERS.update(_new)
for k, v in CARVERS.items():
    put(W / 'configured_carver/limiar' / (k + '.json'), v)
SURF_CARVERS = [L + 'cave', L + 'ravine']
DEEP_CARVERS = [L + 'cave', L + 'hall', L + 'ravine']

# ---------------------------------------------------------------- features
AIR = {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:air'}


def SP(n, **p):
    return {'type': 'minecraft:simple_state_provider', 'state': state(n, **p)}


def WP(*entries):
    return {'type': 'minecraft:weighted_state_provider', 'entries': [{'data': s, 'weight': w} for s, w in entries]}


def UI(lo, hi, t='minecraft:uniform'):
    return {'type': t, 'min_inclusive': lo, 'max_inclusive': hi}


def blocks(*names, offset=None):
    p = {'type': 'minecraft:matching_blocks', 'blocks': [mc(n) for n in names]}
    if offset:
        p['offset'] = offset
    return p


def all_of(*ps):
    return {'type': 'minecraft:all_of', 'predicates': list(ps)}


def column(layers, direction='up', allowed=AIR, tip=False):
    return {'type': 'minecraft:block_column', 'config': {'allowed_placement': allowed, 'direction': direction,
            'layers': [{'height': h, 'provider': p} for h, p in layers], 'prioritize_tip': tip}}


def simple(provider):
    return {'type': 'minecraft:simple_block', 'config': {'to_place': provider}}


def blob(st, *on):
    return {'type': 'minecraft:block_blob', 'config': {'can_place_on': blocks(*on), 'state': st}}


def lake(fluid, barrier):
    return {'type': 'minecraft:lake', 'config': {'barrier': barrier, 'fluid': fluid}}


def disk(provider, radius, half, *targets):
    return {'type': 'minecraft:disk', 'config': {'half_height': half, 'radius': UI(*radius), 'state_provider': provider, 'target': blocks(*targets)}}


count = lambda n: {'type': 'minecraft:count', 'count': n}
rarity = lambda n: {'type': 'minecraft:rarity_filter', 'chance': n}
SQUARE = {'type': 'minecraft:in_square'}
BIOME = {'type': 'minecraft:biome'}
hmap = lambda t: {'type': 'minecraft:heightmap', 'heightmap': t}
filt = lambda p: {'type': 'minecraft:block_predicate_filter', 'predicate': p}
DRY_LAND = {'type': 'minecraft:surface_water_depth_filter', 'max_water_depth': 0}


def offset(xz, y=0):
    trap = lambda r: {'type': 'minecraft:trapezoid', 'min': -r, 'max': r, 'plateau': 0} if r else 0
    return {'type': 'minecraft:random_offset', 'xz_spread': trap(xz), 'y_spread': y}


def hrange(lo, hi):
    return {'type': 'minecraft:height_range', 'height': {'type': 'minecraft:uniform', 'min_inclusive': lo, 'max_inclusive': hi}}


def trapezoid(lo, hi):
    return {'type': 'minecraft:height_range', 'height': {'type': 'minecraft:trapezoid', 'min_inclusive': lo, 'max_inclusive': hi}}


def scan(direction, target, steps=12, allowed=AIR):
    return {'type': 'minecraft:environment_scan', 'allowed_search_condition': allowed, 'direction_of_search': direction, 'max_steps': steps, 'target_condition': target}


CAVE_Y = hrange({'above_bottom': 0}, {'absolute': 72})
ON_FLOOR = [SQUARE, CAVE_Y, scan('down', {'type': 'minecraft:solid'}), offset(0, 1), BIOME]
ON_CEIL = [SQUARE, CAVE_Y, scan('up', {'type': 'minecraft:has_sturdy_face', 'direction': 'down'}), offset(0, -1), BIOME]
UNDERGROUND = [{'type': 'minecraft:environment_scan', 'direction_of_search': 'down', 'max_steps': 32,
                'target_condition': all_of({'type': 'minecraft:not', 'predicate': AIR}, {'type': 'minecraft:inside_world_bounds', 'offset': [0, -5, 0]})},
               {'type': 'minecraft:surface_relative_threshold_filter', 'heightmap': 'OCEAN_FLOOR_WG', 'max_inclusive': -5}, BIOME]
SODS = ('twilight_sod', 'silver_turf', 'heather_turf', 'silverwood_duff', 'gloam_peat', 'elder_litter', 'needle_mat', 'root_mat', 'thorn_litter', 'mist_turf', 'deep_moss')
SOFT = SODS + ('gloam_loam',)
SOLID_BELOW = {'type': 'minecraft:solid', 'offset': [0, -1, 0]}


def cluster(n, spread, base_rarity=None, heightmap='MOTION_BLOCKING_NO_LEAVES', extra=None):
    """Patch placement: pick a spot, then scatter n tries around it, each snapped to the surface."""
    p = ([rarity(base_rarity)] if base_rarity else []) + [SQUARE, hmap(heightmap), BIOME, count(n), offset(spread), hmap(heightmap)]
    return p + [filt(extra or AIR)]


def probe(n, *ground):
    """The plant can stand here (would survive) and, if ground is given, on one of those blocks."""
    ps = [AIR, {'type': 'minecraft:would_survive', 'state': state(n)}]
    if ground:
        ps.append(blocks(*ground, offset=[0, -1, 0]))
    return all_of(*ps)


CF, PF = {}, {}
configured_ref = {}


def feature(name, configured, placement):
    if configured is not None:
        CF[name] = configured
    # Surface features keep clear of chunks a structure touches (noctis:outside_structure): no tree grows through a shrine.
    ore_like = any(w in name for w in ('ore', 'veins'))
    if (any(isinstance(m, dict) and m.get('type') == 'minecraft:heightmap' for m in placement) or not ore_like) \
            and not any(isinstance(m, dict) and m.get('type') == 'noctis:outside_structure' for m in placement):
        placement = [{'type': 'noctis:outside_structure'}] + list(placement)
    PF[name] = {'feature': (L + name) if configured is not None else configured_ref[name], 'placement': placement}


def use(name, cf, placement):
    assert cf.startswith(L), cf
    configured_ref[name] = cf
    feature(name, None, placement)


def flora(*weighted):
    return simple(WP(*[(state(n), w) for n, w in weighted]))


def ground_cluster(plant, n, spread, base_rarity, *ground, heightmap='MOTION_BLOCKING_NO_LEAVES'):
    return cluster(n, spread, base_rarity, heightmap, probe(plant, *ground))


# --- Trees. Ghostwood grows from its sapling (br.noctis.Limiar.TREE) and in the wild. Nothing turns the ground into dirt.
def LEAF(n):
    return state(n, distance=7, persistent=False, waterlogged=False)


KEEP_GROUND = {'type': 'minecraft:rule_based_state_provider', 'rules': []}
SIZE = {'type': 'minecraft:two_layers_feature_size', 'limit': 1, 'lower_size': 0, 'upper_size': 1}


def tree(trunk, foliage, size=SIZE, decorators=(), leaf='ghostwood_leaves', log='ghostwood_log'):
    return {'type': 'minecraft:tree', 'config': {
        'below_trunk_provider': KEEP_GROUND, 'decorators': list(decorators), 'foliage_placer': foliage,
        'foliage_provider': {'type': 'minecraft:simple_state_provider', 'state': LEAF(leaf)}, 'ignore_vines': True,
        'minimum_size': size, 'trunk_placer': trunk,
        'trunk_provider': {'type': 'minecraft:simple_state_provider', 'state': state(log, axis='y')}}}


def trunk(kind, base, a, b, **extra):
    return {'type': 'minecraft:' + kind, 'base_height': base, 'height_rand_a': a, 'height_rand_b': b, **extra}


def trees_at(n, base_rarity=None, ground=SOFT):
    below = blocks(*ground, offset=[0, -1, 0])
    return ([rarity(base_rarity)] if base_rarity else []) + [count(n), SQUARE, DRY_LAND, hmap('OCEAN_FLOOR'), BIOME, filt(all_of(AIR, below))]


# the tree a sapling grows (and the common tree of the Pale Heath): slim trunk, a round pale crown
CF['ghostwood_tree'] = tree(trunk('straight_trunk_placer', 5, 2, 1), {'type': 'minecraft:blob_foliage_placer', 'height': 3, 'offset': 0, 'radius': 2})
# the Silverwood: tall trunks with a layered conical crown
CF['ghostwood_tall'] = tree(trunk('straight_trunk_placer', 8, 3, 2), {'type': 'minecraft:spruce_foliage_placer', 'offset': {'type': 'minecraft:uniform', 'min_inclusive': 0, 'max_inclusive': 1},
                                                                    'radius': {'type': 'minecraft:uniform', 'min_inclusive': 2, 'max_inclusive': 3},
                                                                    'trunk_height': {'type': 'minecraft:uniform', 'min_inclusive': 1, 'max_inclusive': 2}},
                            size={'type': 'minecraft:two_layers_feature_size', 'limit': 2, 'lower_size': 0, 'upper_size': 2})
# the marsh: willows, a bent trunk and a drooping crown
CF['ghostwood_willow'] = tree(trunk('cherry_trunk_placer', 6, 1, 0, branch_count={'type': 'minecraft:weighted_list', 'distribution': [{'data': 2, 'weight': 2}, {'data': 3, 'weight': 1}]},
                                    branch_end_offset_from_top={'type': 'minecraft:uniform', 'min_inclusive': -1, 'max_inclusive': 0},
                                    branch_horizontal_length={'type': 'minecraft:uniform', 'min_inclusive': 2, 'max_inclusive': 3},
                                    branch_start_offset_from_top={'min_inclusive': -4, 'max_inclusive': -3}),
                              {'type': 'minecraft:cherry_foliage_placer', 'corner_hole_chance': 0.25, 'hanging_leaves_chance': 0.75, 'hanging_leaves_extension_chance': 0.7,
                               'height': 4, 'offset': 0, 'radius': 3, 'wide_bottom_layer_hole_chance': 0.2})
# the moors: a leaning bare snag with three tufts of leaves
CF['ghostwood_snag'] = tree(trunk('bending_trunk_placer', 4, 2, 0, bend_length={'type': 'minecraft:uniform', 'min_inclusive': 1, 'max_inclusive': 3}, min_height_for_leaves=3),
                            {'type': 'minecraft:random_spread_foliage_placer', 'foliage_height': 2, 'leaf_placement_attempts': 5, 'offset': 0, 'radius': 2})
# the Elder Wood: giants with a four-block trunk and a broad pine crown, older than the packs that hunt under them
CF['ghostwood_elder'] = tree(trunk('giant_trunk_placer', 16, 4, 8), {'type': 'minecraft:mega_pine_foliage_placer', 'crown_height': UI(7, 11), 'offset': 0, 'radius': UI(3, 4)},
                             size={'type': 'minecraft:two_layers_feature_size', 'limit': 1, 'lower_size': 1, 'upper_size': 2})
# the young trees of the forests wear the leaves of their forest (br.noctis.Forest.LEAF_SETS): amber in the Elder Wood, silver needles in the pines
CF['young_amber'] = tree(trunk('straight_trunk_placer', 5, 2, 1), {'type': 'minecraft:blob_foliage_placer', 'height': 3, 'offset': 0, 'radius': 2}, leaf='amberwood_leaves', log='elderwood_log')
CF['young_silver'] = tree(trunk('straight_trunk_placer', 7, 3, 2), {'type': 'minecraft:spruce_foliage_placer', 'offset': {'type': 'minecraft:uniform', 'min_inclusive': 0, 'max_inclusive': 1},
                                                                  'radius': {'type': 'minecraft:uniform', 'min_inclusive': 2, 'max_inclusive': 3},
                                                                  'trunk_height': {'type': 'minecraft:uniform', 'min_inclusive': 1, 'max_inclusive': 2}},
                          size={'type': 'minecraft:two_layers_feature_size', 'limit': 2, 'lower_size': 0, 'upper_size': 2}, leaf='silver_needles')
use('heath_trees', L + 'ghostwood_tree', trees_at(1, 5))
use('elder_giants', L + 'ghostwood_elder', trees_at(UI(1, 2), None, SOFT))
use('elder_trees', L + 'ghostwood_tall', trees_at(UI(9, 14)))
use('moor_pines', L + 'ghostwood_tall', trees_at(1, 3, (*SOFT, 'pale_gravel')))
use('silverwood_trees', L + 'ghostwood_tall', trees_at(UI(5, 8)))
use('silverwood_young', L + 'young_amber', trees_at(UI(1, 3)))
use('pinewood_young', L + 'young_silver', trees_at(UI(2, 4)))
use('marsh_willows', L + 'ghostwood_willow', trees_at(UI(1, 2), None, SOFT))
use('fen_willows', L + 'ghostwood_willow', trees_at(1, 2, SOFT))
use('moor_snags', L + 'ghostwood_snag', trees_at(1, 2, (*SOFT, 'pale_gravel')))
use('downs_trees', L + 'ghostwood_tree', trees_at(1, 12))

# --- Plants and ground cover
feature('heath_flora', flora(('silverbloom', 3), ('wisp_reed', 1)), ground_cluster('silverbloom', 12, 6, 2, *SOFT))
feature('downs_flora', flora(('silverbloom', 3), ('mist_moss', 2)), ground_cluster('silverbloom', 14, 6, None, 'twilight_sod', 'silver_turf'))
feature('wood_flora', flora(('silverbloom', 2), ('glow_caps', 2), ('mist_moss', 3)), ground_cluster('silverbloom', 16, 5, None, *SOFT))
feature('marsh_flora', flora(('wisp_reed', 4), ('mist_moss', 3), ('silverbloom', 1)), ground_cluster('wisp_reed', 18, 5, None, *SOFT))
feature('moor_flora', flora(('mist_moss', 2), ('silverbloom', 1)), ground_cluster('silverbloom', 8, 6, 2, *SOFT))
feature('fen_flora', flora(('spirit_lantern', 2), ('wisp_reed', 3), ('glow_caps', 2), ('mist_moss', 2)), ground_cluster('wisp_reed', 18, 5, None, *SOFT))
feature('shore_reeds', flora(('wisp_reed', 1),), ground_cluster('wisp_reed', 12, 4, 2, 'mirror_sand', 'gloam_loam', 'pale_gravel'))
feature('cliff_flora', flora(('silverbloom', 1),), ground_cluster('silverbloom', 6, 5, 3, 'silver_turf', 'pale_gravel', 'mirror_sand'))
# luminous plants: one lantern and one cap in the biomes that need to read at night
feature('lantern_flowers', flora(('spirit_lantern', 1),), ground_cluster('spirit_lantern', 6, 4, 3, *SOFT))
feature('glow_cap_rings', flora(('glow_caps', 1),), ground_cluster('glow_caps', 8, 3, 3, *SOFT))
# sapling cover under the trees, so the forest renews itself in the player's eyes
feature('saplings', flora(('ghostwood_sapling', 1),), ground_cluster('ghostwood_sapling', 3, 6, 4, *SOFT))

# --- Mirror pools: still water with a rim of mirror sand, like a mirror laid on the ground
feature('mirror_pools', lake(SP('water', level=0), SP('mirror_sand')), [rarity(5), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
feature('marsh_pools', lake(SP('water', level=0), SP('gloam_loam')), [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
feature('deep_pools', lake(SP('water', level=0), SP('gloamstone')), [rarity(4), SQUARE, hrange({'absolute': -54}, {'absolute': 40})] + UNDERGROUND)
# gravel and loam patches in the shallows and on the shore
feature('shore_gravel', disk(SP('pale_gravel'), (2, 5), 1, 'mirror_sand', *SOFT), [rarity(2), SQUARE, hmap('OCEAN_FLOOR_WG'), BIOME])
feature('shore_loam', disk(SP('gloam_loam'), (2, 4), 1, 'mirror_sand', 'pale_gravel'), [rarity(3), SQUARE, hmap('OCEAN_FLOOR_WG'), BIOME])

# --- Standing things: the stones and lights of an old, abandoned liturgy
feature('standing_stones', column([(UI(2, 4), SP('cobbled_gloamstone')), (1, SP('polished_gloamstone'))]),
        [rarity(7), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 3)), offset(4), hmap('WORLD_SURFACE_WG'), filt(all_of(AIR, blocks(*SOFT, 'pale_gravel', offset=[0, -1, 0])))])
feature('lamp_posts', column([(UI(2, 3), SP('polished_gloamstone')), (1, SP('spirit_lamp'))]),
        [rarity(22), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks(*SOFT, 'pale_gravel', offset=[0, -1, 0])))])
feature('mirror_monoliths', simple(WP(*[(state('mirror_monolith', facing=f), 1) for f in ('north', 'east', 'south', 'west')])),
        [rarity(11), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks(*SOFT, 'pale_gravel', 'mirror_sand', offset=[0, -1, 0])))])
feature('gloam_boulders', blob(state('cobbled_gloamstone'), *SOFT, 'pale_gravel', 'gloamstone'), [rarity(5), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
feature('cliff_boulders', blob(state('polished_gloamstone'), 'pale_gravel', 'gloamstone', 'mirror_sand'), [rarity(4), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
feature('glass_shards', column([(UI(1, 2), SP('mirror_glass'))]),
        [rarity(18), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks('mirror_sand', 'pale_gravel', 'gloamstone', offset=[0, -1, 0])))])

# --- The signature of each landscape (the plain ones above are shared; these only exist where they are named)
SOFTISH = (*SOFT, 'pale_gravel')
# Pale Heath: the old stones stand close, alone and in twos
feature('heath_stones', column([(UI(2, 4), SP('cobbled_gloamstone')), (1, SP('polished_gloamstone'))]),
        [rarity(3), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 2)), offset(5), hmap('WORLD_SURFACE_WG'), filt(all_of(AIR, blocks(*SOFTISH, offset=[0, -1, 0])))])
feature('heath_pools', lake(SP('water', level=0), SP('mirror_sand')), [rarity(14), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
# Shrine Downs: gates (a Java feature, br.noctis.LimiarArch), lamp posts along the paths and dressed stones
CF['shrine_arch'] = {'type': 'noctis:limiar_arch', 'config': {}}
feature('shrine_arches', CF['shrine_arch'], [rarity(7), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
feature('shrine_lamps', column([(UI(2, 3), SP('polished_gloamstone')), (1, SP('spirit_lamp'))]),
        [rarity(9), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks(*SOFTISH, offset=[0, -1, 0])))])
feature('shrine_plinths', blob(state('polished_gloamstone'), *SOFTISH), [rarity(6), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
# Wraith Moors: cairns of cobbled stone, thin and tall
feature('moor_cairns', column([(UI(2, 3), SP('cobbled_gloamstone')), (1, SP('cobbled_gloamstone_wall')), (1, SP('cobbled_gloamstone_slab'))]),
        [rarity(3), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 3)), offset(6), hmap('WORLD_SURFACE_WG'), filt(all_of(AIR, blocks(*SOFTISH, 'gloamstone', offset=[0, -1, 0])))])
# Gloam Marsh: roots and fallen ghostwood
feature('marsh_logs', simple(WP((state('ghostwood_log', axis='x'), 1), (state('ghostwood_log', axis='z'), 1), (state('stripped_ghostwood_log', axis='x'), 1))),
        ground_cluster('wisp_reed', 5, 4, 2, 'gloam_peat', 'gloam_loam'))
# Spirit Fen: lanterns on stalks of ghostwood fence
feature('fen_stalks', column([(UI(2, 4), SP('ghostwood_fence')), (1, SP('spirit_lamp'))]),
        [rarity(5), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 2)), offset(5), hmap('WORLD_SURFACE_WG'), filt(all_of(AIR, blocks(*SOFT, offset=[0, -1, 0])))])
# Glass Cliffs: veins of mirror glass in the cliff faces
feature('glass_veins', {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': 7, 'targets': [
    {'state': state('mirror_glass'), 'target': {'predicate_type': 'minecraft:block_match', 'block': 'noctis:polished_gloamstone'}},
    {'state': state('mirror_glass'), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'noctis:limiar_ore_replaceables'}}]}},
        [count(34), SQUARE, hrange({'absolute': 60}, {'absolute': 170}), BIOME])
# Mirror Shallows: shards of glass and stones on the sand islands, and nothing else
feature('shallows_glass', column([(UI(1, 3), SP('mirror_glass'))]),
        [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 2)), offset(5), hmap('WORLD_SURFACE_WG'), filt(all_of(AIR, blocks('mirror_sand', 'pale_gravel', offset=[0, -1, 0])))])
feature('shallows_stones', column([(UI(1, 2), SP('cobbled_gloamstone')), (1, SP('polished_gloamstone_slab'))]),
        [rarity(6), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks('mirror_sand', 'pale_gravel', offset=[0, -1, 0])))])

# --- The wolf country: the marks the packs leave (totems, moon runes, kill cairns, bone litter). Blocks of the Frostfang and Bjornheim families.
def facings(make):
    """A random_selector over the four facings of a decor block; make(facing) is the configured feature."""
    fs = ('north', 'east', 'south', 'west')
    return {'type': 'minecraft:random_selector', 'config': {
        'features': [{'chance': c, 'feature': {'feature': make(f), 'placement': []}} for f, c in zip(fs[:3], (0.25, 1 / 3, 0.5))],
        'default': {'feature': make(fs[3]), 'placement': []}}}


def ground_at(rar, *ground, extra=()):
    return [rarity(rar), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, *extra, filt(all_of(AIR, blocks(*ground, offset=[0, -1, 0])))]


PACK_GROUND = (*SOFT, 'pale_gravel', 'gloamstone')
feature('wolf_totems', facings(lambda f: column([(1, SP('frost_totem_pole', facing=f, half='lower')), (1, SP('frost_totem_pole', facing=f, half='upper'))])),
        ground_at(16, *PACK_GROUND))
feature('wolf_statues', facings(lambda f: column([(1, SP('frost_wolf_statue', facing=f, half='lower')), (1, SP('frost_wolf_statue', facing=f, half='upper'))])),
        ground_at(26, *PACK_GROUND))
feature('rune_stones', facings(lambda f: simple(SP('frost_rune_stone', facing=f, lit=True))),
        ground_at(5, *PACK_GROUND, extra=(count(UI(1, 2)), offset(6), hmap('WORLD_SURFACE_WG'))))
feature('kill_cairns', column([(UI(1, 2), SP('cobbled_gloamstone')), (1, SP('bone_pile', facing='north'))]),
        ground_at(7, *PACK_GROUND, extra=(count(UI(1, 2)), offset(6), hmap('WORLD_SURFACE_WG'))))
feature('bone_litter', facings(lambda f: simple(SP('bone_pile', facing=f))), ground_at(2, *PACK_GROUND, extra=(count(UI(1, 3)), offset(7), hmap('WORLD_SURFACE_WG'))))
feature('wild_hearths', facings(lambda f: simple(SP('bone_campfire', facing=f, lit=True))), ground_at(34, *SOFT))
feature('fallen_elders', simple(WP((state('ghostwood_log', axis='x'), 1), (state('ghostwood_log', axis='z'), 1), (state('stripped_ghostwood_log', axis='x'), 1))),
        ground_cluster('glow_caps', 4, 5, 2, *SOFT))

# --- Shape and signs of the wolf country (docs/REALMS.md): tors (br.noctis.Wonders), pack trails, lone ancient trees, fields of moon flowers
for _w in ('tor', 'pack_trail', 'elder_giant', 'elder_tree', 'moon_pine', 'rootfall_tree', 'thorn_tree', 'mist_willow', 'fallen_giant', 'root_stump',
           'giant_mushroom', 'trunk_den', 'walk_giants', 'root_cave', 'forest_brook'):
    CF['wonder_' + _w] = {'type': 'noctis:' + _w, 'config': {}}


def on_surface(rar, n=1):
    return ([rarity(rar)] if rar else []) + [count(n), SQUARE, DRY_LAND, hmap('WORLD_SURFACE_WG'), BIOME]


use('tors', L + 'wonder_tor', on_surface(4))
use('tors_few', L + 'wonder_tor', on_surface(11))
use('pack_trails', L + 'wonder_pack_trail', on_surface(3))
use('pack_trails_few', L + 'wonder_pack_trail', on_surface(7))
use('lone_elders', L + 'ghostwood_elder', trees_at(1, 16, SOFT))
# the forests (br.noctis.Forest). Counts are per chunk; a giant writes thousands of blocks, so they are rationed: about one per two chunks in the Elder Wood.
use('giants_dense', L + 'wonder_elder_giant', on_surface(2))
use('giants_some', L + 'wonder_elder_giant', on_surface(5))
use('giants_few', L + 'wonder_elder_giant', on_surface(13))
use('elder_trees_big', L + 'wonder_elder_tree', on_surface(None, UI(2, 4)))
use('elder_trees_some', L + 'wonder_elder_tree', on_surface(3))
use('pines_dense', L + 'wonder_moon_pine', on_surface(None, UI(7, 11)))
use('pines_some', L + 'wonder_moon_pine', on_surface(None, UI(2, 4)))
use('pines_few', L + 'wonder_moon_pine', on_surface(3))
use('rootfall_trees', L + 'wonder_rootfall_tree', on_surface(None, UI(1, 3)))
use('rootfall_few', L + 'wonder_rootfall_tree', on_surface(7))
use('thorn_trees_dense', L + 'wonder_thorn_tree', on_surface(None, UI(9, 14)))
use('thorn_trees_some', L + 'wonder_thorn_tree', on_surface(None, UI(1, 3)))
use('willows_dense', L + 'wonder_mist_willow', on_surface(None, UI(2, 4)))
use('willows_few', L + 'wonder_mist_willow', on_surface(4))
use('fallen_giants', L + 'wonder_fallen_giant', on_surface(4))
use('fallen_giants_few', L + 'wonder_fallen_giant', on_surface(10))
use('root_stumps', L + 'wonder_root_stump', on_surface(None, UI(1, 2)))
use('root_stumps_few', L + 'wonder_root_stump', on_surface(5))
# forest works (br.noctis.ForestWorks): giant mushrooms, walkways between two giants, trunk dens, root caves, brooks
use('mushrooms_many', L + 'wonder_giant_mushroom', on_surface(None, UI(2, 4)))
use('mushrooms_some', L + 'wonder_giant_mushroom', on_surface(None, UI(1, 2)))
use('mushrooms_few', L + 'wonder_giant_mushroom', on_surface(3))
use('walk_giants', L + 'wonder_walk_giants', on_surface(11))
use('walk_giants_few', L + 'wonder_walk_giants', on_surface(20))
use('trunk_dens', L + 'wonder_trunk_den', on_surface(13))
use('trunk_dens_few', L + 'wonder_trunk_den', on_surface(24))
use('root_caves', L + 'wonder_root_cave', on_surface(12))
use('root_caves_few', L + 'wonder_root_cave', on_surface(22))
use('brooks', L + 'wonder_forest_brook', on_surface(6))
use('brooks_few', L + 'wonder_forest_brook', on_surface(11))


def patches(k, plant, n, spread, *mix):
    """k patches per chunk of n plants each (several scatter placements of the same cluster)."""
    return [count(k), SQUARE, hmap('MOTION_BLOCKING_NO_LEAVES'), BIOME, count(n), offset(spread), hmap('MOTION_BLOCKING_NO_LEAVES'), filt(probe(plant, *SOFT))]


feature('forest_ferns', flora(('moon_fern', 6), ('mist_moss', 3), ('glow_caps', 1), ('silverbloom', 1)), patches(UI(2, 3), 'moon_fern', 16, 6))
feature('forest_ferns_light', flora(('moon_fern', 5), ('mist_moss', 3), ('silverbloom', 1)), patches(1, 'moon_fern', 14, 6))
feature('thicket_undergrowth', flora(('wisp_reed', 3), ('moon_fern', 3), ('glow_caps', 1)), patches(UI(2, 4), 'wisp_reed', 16, 5))
feature('forest_lights', flora(('spirit_lantern', 2), ('glow_caps', 3)), patches(1, 'glow_caps', 7, 5))
feature('moonflower_fields', flora(('spirit_lantern', 2), ('silverbloom', 5)), ground_cluster('spirit_lantern', 20, 5, 3, *SOFT))

# --- Caves: glow caps and lanterns on the floor, moss in drifts, a few pearls of quartz in the ceiling
feature('cave_caps', flora(('glow_caps', 1),), [count(14)] + ON_FLOOR + [filt(probe('glow_caps'))])
feature('cave_lanterns', flora(('spirit_lantern', 1),), [count(8)] + ON_FLOOR + [filt(probe('spirit_lantern'))])
feature('cave_moss', flora(('mist_moss', 1),), [count(22)] + ON_FLOOR + [filt(probe('mist_moss'))])
feature('cave_reeds', flora(('wisp_reed', 1),), [count(10)] + ON_FLOOR + [filt(probe('wisp_reed'))])
feature('cave_lamps', simple(SP('spirit_lamp')), [count(1), SQUARE, hrange({'absolute': -50}, {'absolute': 40}), scan('up', {'type': 'minecraft:has_sturdy_face', 'direction': 'down'}),
                                                  offset(0, -1), BIOME, filt(AIR)])


# --- Ores. Gloamstone only; the ordinary ores keep the vanilla sizes and heights.
def ore(block, size, host=ORE_HOST, discard=0.0, **props):
    return {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': discard, 'size': size, 'targets': [
        {'state': state(block, **props), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': host[1:]}}]}}


feature('spirit_quartz_ore', ore('spirit_quartz_ore', 7), [count(9), SQUARE, hrange({'absolute': -50}, {'absolute': 90}), BIOME])
feature('spirit_quartz_rich', ore('spirit_quartz_ore', 9, discard=0.2), [count(3), SQUARE, trapezoid({'absolute': 20}, {'absolute': 140}), BIOME])
feature('mirror_silver_ore', ore('mirror_silver_ore', 6), [count(7), SQUARE, trapezoid({'absolute': -40}, {'absolute': 80}), BIOME])
feature('pale_gravel_veins', ore('pale_gravel', 33), [count(8), SQUARE, hrange({'above_bottom': 0}, {'absolute': 120}), BIOME])
feature('loam_veins', ore('gloam_loam', 33), [count(6), SQUARE, hrange({'above_bottom': 0}, {'absolute': 100}), BIOME])
# The ores of the Limiar (docs/ORES.md, br.noctis.RealmOres): one variant of every vanilla family in gloamstone, and the three pact minerals redrawn for its rock.
# Counts, sizes and heights follow the vanilla tables; the rarer metals keep a buried twin (never touching air), iron and diamond a large vein.
# Emerald is only under the high biomes, as in vanilla.
feature('gloam_coal_ore', ore('gloam_coal_ore', 17), [count(18), SQUARE, hrange({'absolute': 0}, {'absolute': 160}), BIOME])
feature('spirit_iron_ore', ore('spirit_iron_ore', 9), [count(10), SQUARE, trapezoid({'absolute': -24}, {'absolute': 56}), BIOME])
feature('spirit_iron_ore_small', ore('spirit_iron_ore', 4), [count(8), SQUARE, hrange({'above_bottom': 0}, {'absolute': 72}), BIOME])
feature('spirit_iron_ore_big', ore('spirit_iron_ore', 26, discard=0.1), [rarity(6), SQUARE, hrange({'absolute': -48}, {'absolute': 16}), BIOME])
feature('gloam_copper_ore', ore('gloam_copper_ore', 10), [count(12), SQUARE, trapezoid({'absolute': -16}, {'absolute': 112}), BIOME])
feature('frostgold_ore', ore('frostgold_ore', 9, discard=0.5), [count(4), SQUARE, trapezoid({'absolute': -64}, {'absolute': 32}), BIOME])
feature('frostgold_ore_buried', ore('frostgold_ore', 9, discard=1.0), [count(3), SQUARE, trapezoid({'absolute': -64}, {'absolute': -8}), BIOME])
feature('moonlit_redstone_ore', ore('moonlit_redstone_ore', 8), [count(8), SQUARE, trapezoid({'above_bottom': -32}, {'above_bottom': 32}), BIOME])
feature('moonlit_redstone_ore_deep', ore('moonlit_redstone_ore', 8), [count(4), SQUARE, hrange({'above_bottom': 0}, {'above_bottom': 15}), BIOME])
feature('silverroot_lapis_ore', ore('silverroot_lapis_ore', 7), [count(2), SQUARE, trapezoid({'absolute': -32}, {'absolute': 32}), BIOME])
feature('silverroot_lapis_ore_buried', ore('silverroot_lapis_ore', 7, discard=1.0), [count(4), SQUARE, hrange({'above_bottom': 0}, {'absolute': 64}), BIOME])
feature('silverroot_diamond_ore', ore('silverroot_diamond_ore', 8, discard=0.5), [count(7), SQUARE, trapezoid({'above_bottom': -80}, {'above_bottom': 80}), BIOME])
feature('silverroot_diamond_ore_large', ore('silverroot_diamond_ore', 12, discard=0.7), [rarity(9), SQUARE, trapezoid({'above_bottom': -80}, {'above_bottom': 80}), BIOME])
# Emerald hangs off the surface of the mountain biomes (2 to 10 blocks under it, two veins a chunk): the cave biomes own everything below the surface layer, so origins picked by
# height (vanilla's -16 to 480) almost never fall in the mountain biome (a first probe found none in 16 chunks of the highest cliff).
feature('cliff_emerald_ore', ore('cliff_emerald_ore', 3), [count(2), SQUARE, hmap('OCEAN_FLOOR_WG'), offset(0, UI(-10, -2)), BIOME])
# the three clan minerals (Ores.MINERAL) are found here, in the rite stone of the borderland
for _m in ('bloodstone', 'moonsteel', 'sunstone'):
    feature('gloam_' + _m + '_ore', ore('gloam_' + _m + '_ore', 7), [count(10), SQUARE, hrange({'absolute': -54}, {'absolute': 48}), BIOME])

LC_STEPS = LC.features(M)   # the cave features join CF and PF before they are written
for k, v in CF.items():
    put(W / 'configured_feature/limiar' / (k + '.json'), v)
for k, v in PF.items():
    put(W / 'placed_feature/limiar' / (k + '.json'), v)
for kind, keep in (('configured_feature', CF), ('placed_feature', PF)):
    for p in (W / kind / 'limiar').glob('*.json'):
        if p.stem not in keep:
            p.unlink()

LIMIAR_ORES = ['gloam_coal_ore', 'spirit_iron_ore', 'spirit_iron_ore_small', 'spirit_iron_ore_big', 'gloam_copper_ore', 'frostgold_ore', 'frostgold_ore_buried',
                'moonlit_redstone_ore', 'moonlit_redstone_ore_deep', 'silverroot_lapis_ore', 'silverroot_lapis_ore_buried', 'silverroot_diamond_ore',
                'silverroot_diamond_ore_large', 'cliff_emerald_ore']
g = lambda *n: [L + x for x in n]
STEPS = [
    [],  # 0 raw_generation
    g('mirror_pools', 'marsh_pools', 'deep_pools'),
    g('gloam_boulders', 'cliff_boulders', 'shore_gravel', 'shore_loam', 'shrine_plinths', 'heath_pools'),
    [],  # 3 underground structures
    g('standing_stones', 'lamp_posts', 'mirror_monoliths', 'glass_shards', 'heath_stones', 'shrine_arches', 'shrine_lamps', 'moor_cairns', 'fen_stalks', 'shallows_glass', 'shallows_stones',
      'wolf_totems', 'wolf_statues', 'rune_stones', 'kill_cairns', 'bone_litter', 'wild_hearths', 'tors', 'tors_few', 'pack_trails', 'pack_trails_few'),
    [],  # 5 strongholds
    g('pale_gravel_veins', 'loam_veins', *LIMIAR_ORES, 'spirit_quartz_ore', 'spirit_quartz_rich', 'mirror_silver_ore', 'gloam_bloodstone_ore', 'gloam_moonsteel_ore', 'gloam_sunstone_ore', 'glass_veins'),
    g('cave_moss', 'cave_caps', 'cave_lanterns', 'cave_reeds', 'cave_lamps'),
    [],  # 8 fluid springs
    g('heath_trees', 'silverwood_trees', 'silverwood_young', 'marsh_willows', 'fen_willows', 'moor_snags', 'downs_trees', 'saplings',
      'elder_giants', 'elder_trees', 'moor_pines', 'fallen_elders', 'heath_flora', 'downs_flora', 'wood_flora', 'marsh_flora', 'moor_flora', 'fen_flora', 'shore_reeds', 'cliff_flora', 'lantern_flowers', 'glow_cap_rings', 'marsh_logs', 'lone_elders', 'moonflower_fields',
      'giants_dense', 'giants_some', 'giants_few', 'elder_trees_big', 'elder_trees_some', 'pines_dense', 'pines_some', 'pines_few', 'rootfall_trees', 'rootfall_few',
      'thorn_trees_dense', 'thorn_trees_some', 'willows_dense', 'willows_few', 'fallen_giants', 'fallen_giants_few', 'root_stumps', 'root_stumps_few',
      'forest_ferns', 'forest_ferns_light', 'thicket_undergrowth', 'forest_lights',
      'pinewood_young', 'mushrooms_many', 'mushrooms_some', 'mushrooms_few', 'walk_giants', 'walk_giants_few', 'trunk_dens', 'trunk_dens_few', 'root_caves', 'root_caves_few', 'brooks', 'brooks_few'),
    [],  # 10 top layer
]
for _i, _names in LC_STEPS.items():
    STEPS[_i].extend(L + n for n in _names)
ALL_FEATURES = [f for s in STEPS for f in s]
assert len(ALL_FEATURES) == len(set(ALL_FEATURES)), 'feature listed in two steps'
assert {f[len(L):] for f in ALL_FEATURES} == set(PF), set(PF) ^ {f[len(L):] for f in ALL_FEATURES}

BASE = g('pale_gravel_veins', 'loam_veins', *[x for x in LIMIAR_ORES if x != 'cliff_emerald_ore'],
         'spirit_quartz_ore', 'spirit_quartz_rich', 'mirror_silver_ore', 'gloam_bloodstone_ore', 'gloam_moonsteel_ore', 'gloam_sunstone_ore')

# ---------------------------------------------------------------- biomes
BIOMES = {}


def spawners():
    """Empty on purpose: no Overworld creature, no bat, no fish. The spirits come from biome modifiers on #noctis:is_limiar."""
    return {c: [] for c in ('ambient', 'axolotls', 'creature', 'misc', 'monster', 'underground_water_creature', 'water_ambient', 'water_creature')}


def particles(*ps):
    return [{'particle': {'type': 'minecraft:' + p}, 'probability': pr} for p, pr in ps]


SOUL_MOOD = {'additions': {'sound': 'minecraft:ambient.soul_sand_valley.additions', 'tick_chance': 0.0111}, 'loop': 'minecraft:ambient.soul_sand_valley.loop',
             'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': 'minecraft:ambient.soul_sand_valley.mood', 'tick_delay': 6000}}
QUIET = {'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': 'minecraft:ambient.cave', 'tick_delay': 6000}}
MUSIC = {'default': {'max_delay': 24000, 'min_delay': 12000, 'sound': 'minecraft:music.overworld.frozen_peaks'}}


def biome_def(id, *, temp, downfall, precip, sky, fog, water, water_fog, grass, foliage, feats, carvers=SURF_CARVERS, parts=(), sound=None, fog_end=None, fog_start=0.0, water_fog_end=None, ambient=None):
    attrs = {'minecraft:visual/sky_color': sky, 'minecraft:visual/fog_color': fog, 'minecraft:visual/water_fog_color': water_fog}
    if ambient:
        attrs['minecraft:visual/ambient_light_color'] = ambient
    if fog_end:
        attrs['minecraft:visual/fog_start_distance'] = float(fog_start)
        attrs['minecraft:visual/fog_end_distance'] = float(fog_end)
    if water_fog_end:
        attrs['minecraft:visual/water_fog_end_distance'] = float(water_fog_end)
    if parts:
        attrs['minecraft:visual/ambient_particles'] = particles(*parts)
    attrs['minecraft:audio/ambient_sounds'] = dict(sorted((sound or QUIET).items()))
    attrs['minecraft:audio/background_music'] = MUSIC
    wanted = set(BASE) | set(feats)
    assert wanted <= set(ALL_FEATURES), (id, wanted - set(ALL_FEATURES))
    BIOMES[id] = {
        'attributes': dict(sorted(attrs.items())),
        'carvers': list(carvers),
        'downfall': downfall,
        'effects': {'foliage_color': foliage, 'grass_color': grass, 'water_color': water},
        'features': [[f for f in step if f in wanted] for step in STEPS],
        'has_precipitation': precip,
        'spawn_costs': {},
        'spawners': spawners(),
        'temperature': temp,
    }


# A moonlit wolf country (docs/REALMS.md): deep night-blue air, cold steel fog that thickens in the forest and the fen, wind in every open biome.
WIND = {'additions': {'sound': 'minecraft:ambient.soul_sand_valley.additions', 'tick_chance': 0.004}, 'loop': 'noctis:ambient.frost',
        'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': 'minecraft:ambient.cave', 'tick_delay': 6000}}
WOODS = dict(SOUL_MOOD, loop='noctis:ambient.frost')
biome_def('pale_heath', temp=0.5, downfall=0.4, precip=False, sky='#161f58', fog='#46598c', water='#3d5ca8', water_fog='#141f58', grass='#6f8f98', foliage='#7fa4a8',
          feats=g('heath_pools', 'gloam_boulders', 'heath_trees', 'moor_pines', 'heath_flora', 'lantern_flowers', 'saplings', 'mirror_monoliths', 'heath_stones',
                  'wolf_totems', 'rune_stones', 'kill_cairns', 'bone_litter', 'wild_hearths', 'tors_few', 'pack_trails', 'lone_elders', 'moonflower_fields', 'pines_few', 'giants_few'),
          parts=(('white_ash', 0.014), ('firefly', 0.002)), fog_start=36, fog_end=200, sound=WIND)
biome_def('shrine_downs', temp=0.45, downfall=0.35, precip=False, sky='#1a2060', fog='#515a92', water='#3f58b0', water_fog='#18246c', grass='#74a0ae', foliage='#86aebb',
          feats=g('gloam_boulders', 'shrine_plinths', 'standing_stones', 'shrine_lamps', 'shrine_arches', 'mirror_monoliths', 'downs_trees', 'moor_pines', 'downs_flora',
                  'lantern_flowers', 'shore_gravel', 'wolf_statues', 'rune_stones', 'kill_cairns', 'wild_hearths', 'tors_few', 'pack_trails_few', 'lone_elders', 'moonflower_fields', 'pines_few', 'elder_trees_some', 'cliff_emerald_ore'),
          parts=(('white_ash', 0.008), ('end_rod', 0.0008)), fog_start=34, fog_end=190, sound=WIND)
# Each forest has its own air (docs/REALMS.md 2d): Elder Wood a warm smoke with golden fireflies, Moonlit Pinewood a cold silver with falling flakes, Rootfall Hollow a violet haze with
# drifting portal motes, Fang Thicket a bruised red dusk with spores, Mist Grove a close pale fog.
biome_def('silverwood', temp=0.5, downfall=0.7, precip=True, sky='#161c44', fog='#4a4246', water='#3c6a60', water_fog='#14282a', grass='#8a7a3a', foliage='#a8862a',
          feats=g('giants_dense', 'elder_trees_big', 'silverwood_young', 'fallen_giants', 'root_stumps', 'forest_ferns', 'forest_lights', 'wood_flora',
                  'glow_cap_rings', 'saplings', 'gloam_boulders', 'rune_stones', 'kill_cairns', 'bone_litter', 'wild_hearths', 'tors_few', 'pack_trails_few', 'moonflower_fields',
                  'mushrooms_few', 'walk_giants', 'trunk_dens', 'root_caves_few', 'brooks'),
          parts=(('firefly', 0.016), ('white_ash', 0.004), ('glow', 0.002)), ambient='#4a3c4c', fog_start=4, fog_end=72, sound=WOODS)
biome_def('moon_pinewood', temp=0.3, downfall=0.6, precip=True, sky='#12185e', fog='#4c6ca4', water='#3a5ca4', water_fog='#10244c', grass='#7a98b8', foliage='#9ab6d4',
          feats=g('pines_dense', 'giants_few', 'elder_trees_some', 'pinewood_young', 'forest_ferns_light', 'forest_lights', 'wood_flora', 'gloam_boulders', 'fallen_giants_few',
                  'rune_stones', 'kill_cairns', 'bone_litter', 'wild_hearths', 'tors_few', 'pack_trails_few', 'moonflower_fields', 'saplings',
                  'mushrooms_few', 'walk_giants_few', 'trunk_dens_few', 'root_caves_few', 'brooks_few'),
          parts=(('snowflake', 0.02), ('white_ash', 0.006), ('firefly', 0.003)), ambient='#3a5a98', fog_start=6, fog_end=96, sound=WOODS)
biome_def('fang_thicket', temp=0.4, downfall=0.5, precip=True, sky='#1c1040', fog='#43263c', water='#5c2e4c', water_fog='#260c26', grass='#6a2a3a', foliage='#8a2a3a',
          feats=g('thorn_trees_dense', 'pines_some', 'giants_few', 'thicket_undergrowth', 'root_stumps_few', 'fallen_giants_few', 'forest_lights', 'bone_litter', 'kill_cairns',
                  'rune_stones', 'wolf_totems', 'wild_hearths', 'pack_trails_few', 'marsh_logs',
                  'mushrooms_some', 'trunk_dens_few', 'root_caves', 'brooks_few'),
          parts=(('crimson_spore', 0.012), ('soul', 0.0015), ('firefly', 0.002)), ambient='#4a2a50', fog_start=2, fog_end=48, sound=SOUL_MOOD)
biome_def('rootfall', temp=0.55, downfall=0.8, precip=True, sky='#1a1458', fog='#3c2e72', water='#4c3c98', water_fog='#1c1452', grass='#6a4aa0', foliage='#7e58b4',
          feats=g('rootfall_trees', 'giants_some', 'elder_trees_some', 'root_stumps', 'fallen_giants', 'forest_ferns', 'forest_lights', 'glow_cap_rings', 'saplings',
                  'rune_stones', 'kill_cairns', 'bone_litter', 'wild_hearths', 'pack_trails_few', 'moonflower_fields', 'gloam_boulders',
                  'mushrooms_many', 'walk_giants', 'trunk_dens_few', 'root_caves', 'brooks_few'),
          parts=(('portal', 0.012), ('glow', 0.004), ('firefly', 0.006)), ambient='#3c2c80', fog_start=3, fog_end=60, sound=WOODS)
biome_def('mist_grove', temp=0.6, downfall=0.9, precip=True, sky='#26346a', fog='#92a4bc', water='#5a8cac', water_fog='#1c4258', grass='#8ab0a8', foliage='#a8c8c0',
          feats=g('willows_dense', 'pines_some', 'elder_trees_some', 'giants_few', 'forest_ferns', 'forest_lights', 'marsh_pools', 'shore_loam', 'marsh_flora', 'glow_cap_rings',
                  'lantern_flowers', 'fallen_giants_few', 'bone_litter', 'standing_stones', 'saplings',
                  'mushrooms_some', 'walk_giants_few', 'trunk_dens_few', 'brooks'),
          parts=(('white_ash', 0.012), ('firefly', 0.012), ('glow', 0.003)), ambient='#5a6a94', fog_start=0, fog_end=40, water_fog_end=30, sound=SOUL_MOOD)
biome_def('gloam_marsh', temp=0.6, downfall=0.9, precip=True, sky='#1a2250', fog='#34485c', water='#2a5262', water_fog='#0e2630', grass='#5d8a8a', foliage='#6aa09a',
          feats=g('marsh_pools', 'shore_loam', 'marsh_willows', 'marsh_flora', 'marsh_logs', 'glow_cap_rings', 'standing_stones', 'bone_litter', 'tors_few', 'pack_trails_few', 'moonflower_fields', 'willows_few', 'fallen_giants_few'),
          parts=(('firefly', 0.008), ('white_ash', 0.008)), fog_start=10, fog_end=88, water_fog_end=26, sound=SOUL_MOOD)
biome_def('wraith_moors', temp=0.3, downfall=0.5, precip=True, sky='#1b1f52', fog='#4b4a7c', water='#4c5a9c', water_fog='#1e1c54', grass='#7a8fa0', foliage='#8aa2a8',
          feats=g('gloam_boulders', 'moor_snags', 'moor_pines', 'moor_flora', 'moor_cairns', 'shore_gravel', 'wolf_totems', 'wolf_statues', 'rune_stones', 'kill_cairns',
                  'bone_litter', 'wild_hearths', 'tors', 'pack_trails', 'lone_elders', 'moonflower_fields'),
          parts=(('white_ash', 0.022), ('soul', 0.0008)), fog_start=26, fog_end=160, sound=WIND)
biome_def('glass_cliffs', temp=0.4, downfall=0.3, precip=False, sky='#161f58', fog='#33447e', water='#406ec8', water_fog='#1c3680', grass='#80a8b0', foliage='#90b6b8',
          feats=g('cliff_boulders', 'glass_shards', 'glass_veins', 'cliff_flora', 'mirror_monoliths', 'shore_gravel', 'wolf_totems', 'rune_stones', 'kill_cairns', 'tors', 'pack_trails_few', 'cliff_emerald_ore'),
          parts=(('white_ash', 0.012), ('end_rod', 0.001)), fog_start=40, fog_end=190, sound=WIND)
biome_def('spirit_fen', temp=0.65, downfall=0.95, precip=True, sky='#16264a', fog='#2a5862', water='#2b7a80', water_fog='#0c3238', grass='#4f9a90', foliage='#5eb0a2',
          feats=g('marsh_pools', 'shore_loam', 'fen_willows', 'fen_flora', 'fen_stalks', 'lantern_flowers', 'glow_cap_rings'),
          parts=(('glow', 0.004), ('soul', 0.0015), ('firefly', 0.006)), fog_start=8, fog_end=86, water_fog_end=22, sound=SOUL_MOOD)
biome_def('mirror_shallows', temp=0.5, downfall=0.5, precip=False, sky='#1c2668', fog='#5c68b0', water='#8090e6', water_fog='#3a4898', grass='#78a0ae', foliage='#88b0b8',
          feats=g('shore_gravel', 'shore_reeds', 'shallows_glass', 'shallows_stones', 'mirror_monoliths'),
          parts=(('white_ash', 0.008),), fog_start=48, fog_end=230, water_fog_end=60, sound=WIND)
biome_def('gloam_caverns', temp=0.5, downfall=0.5, precip=False, sky='#2b3070', fog='#3a4078', water='#3d5a9a', water_fog='#14224e', grass='#5e8890', foliage='#6a9a9c',
          feats=g('cave_moss', 'cave_caps', 'cave_lanterns', 'cave_reeds', 'cave_lamps'), carvers=[L + c for c in CAVE_CARVERS['gloam_caverns']], sound=QUIET)
LC.biomes(M)
LC.modifiers(M)
for k, b in BIOMES.items():
    put(W / 'biome' / (k + '.json'), b)

# ---------------------------------------------------------------- multi_noise table
# Climate axes as in tools/gehena_world.py (same boxes). Lakes and seas (continentalness < -0.19) are the Mirror Shallows; the
# climate of a point picks the land: cold dry uplands are moors, wet flats marsh and fen, wet cool lowland forest, open mid country
# heath and downs, and every range of mountains becomes the Glass Cliffs.
T = [(-1.0, -0.48), (-0.48, -0.22), (-0.22, -0.02), (-0.02, 0.17), (0.17, 1.0)]
H = [(-1.0, -0.09), (-0.09, 0.11), (0.11, 1.0)]
C = [(-1.2, -0.455), (-0.455, -0.19), (-0.19, 0.03), (0.03, 0.55), (0.55, 1.2)]
E = [(-1.0, -0.2), (-0.2, 0.45), (0.45, 1.0)]
Wr = [(-1.0, -0.05), (-0.05, 0.05), (0.05, 1.0)]

LAND = [['wraith_moors', 'wraith_moors', 'silverwood'],
        ['wraith_moors', 'pale_heath', 'silverwood'],
        ['pale_heath', 'shrine_downs', 'silverwood'],
        ['shrine_downs', 'shrine_downs', 'silverwood'],
        ['shrine_downs', 'pale_heath', 'spirit_fen']]
VALLEY = ['mist_grove', 'gloam_marsh', 'mist_grove', 'spirit_fen', 'spirit_fen']


def surface_biome(t, h, c, e, w):
    """The forests cover most of the realm (docs/REALMS.md): Elder Wood (giants, rolling wet land), Moonlit Pinewood (cold slopes), Fang Thicket (flat, mild),
    Rootfall (rugged wet lowlands) and Mist Grove (flat wet). Heath, downs, moors, marsh, fen and cliffs are what is left in the dry, high and drowned places."""
    if c <= 1:
        return 'mirror_shallows'
    if w == 1 and c <= 3:                      # river valleys
        return VALLEY[t]
    if e == 0 and c >= 4 and h <= 1:           # mountain ranges, only the dry high ones
        return 'glass_cliffs'
    if e == 2:                                  # flat country
        if h == 2:
            return 'spirit_fen' if t >= 3 else 'gloam_marsh' if t == 1 and c <= 2 else 'mist_grove'
        if h == 1:
            return 'mist_grove' if t >= 2 else 'fang_thicket'
        return 'pale_heath' if t <= 2 else 'fang_thicket'
    if e == 1:                                  # rolling country
        if h == 2:
            return 'silverwood' if t >= 2 else 'moon_pinewood'
        if h == 1:
            return 'moon_pinewood' if t <= 1 else 'silverwood'
        return 'shrine_downs' if t in (2, 3) else 'wraith_moors' if t == 0 else 'moon_pinewood'
    # rugged country
    if h == 2:
        return 'rootfall' if t >= 2 else 'moon_pinewood'
    if h == 1:
        return 'rootfall' if t >= 2 else 'silverwood' if t == 1 else 'moon_pinewood'
    return 'wraith_moors' if t <= 1 else 'fang_thicket' if t >= 3 else 'glass_cliffs'


def merge(cells, axes):
    cells = [(b, list(r)) for b, r in cells]
    changed = True
    while changed:
        changed = False
        for ax in range(axes):
            groups = {}
            for b, r in cells:
                key = (b, tuple(tuple(x) for i, x in enumerate(r) if i != ax))
                groups.setdefault(key, []).append(r)
            out = []
            for (b, _), rs in groups.items():
                rs.sort(key=lambda r: r[ax][0])
                cur = rs[0]
                for r in rs[1:]:
                    if abs(r[ax][0] - cur[ax][1]) < 1e-9:
                        cur = cur[:ax] + [(cur[ax][0], r[ax][1])] + cur[ax + 1:]
                        changed = True
                    else:
                        out.append((b, cur))
                        cur = r
                out.append((b, cur))
            cells = out
    return cells


surface_cells = merge([(surface_biome(t, h, c, e, w), [T[t], H[h], C[c], E[e], Wr[w]])
                       for t, h, c, e, w in itertools.product(range(5), range(3), range(5), range(3), range(3))], 5)


def P(r):
    return r[0] if r[0] == r[1] else [r[0], r[1]]


ORDER = list(BIOMES)
table = []
for b, (t, h, c, e, w) in sorted(surface_cells, key=lambda x: (ORDER.index(x[0]), x[1])):
    table.append({'biome': 'noctis:' + b, 'parameters': {'temperature': P(t), 'humidity': P(h), 'continentalness': P(c), 'erosion': P(e),
                  'weirdness': P(w), 'depth': 0.0, 'offset': 0.0}})
table.extend(LC.table(M))
assert {e['biome'][7:] for e in table} == set(BIOMES), set(BIOMES) - {e['biome'][7:] for e in table}

dim = read(D / 'dimension/limiar.json')
dim['type'] = 'noctis:evershade'
dim['generator'] = {'type': 'minecraft:noise', 'settings': 'noctis:limiar', 'biome_source': {'type': 'minecraft:multi_noise', 'biomes': table}}
put(D / 'dimension/limiar.json', dim)
flat = ROOT / 'src/gametest/resources/data/minecraft/worldgen/world_preset/flat.json'
v = read(flat)
v['dimensions']['noctis:limiar'] = dim
put(flat, v)

# The sky of the dimension type (permanent blue-violet dusk). tools/twilight.py still writes an older, crimson version of this file on a full run;
# this script runs after it, so the Limiar's values are pinned here. The sun sits far below the horizon (the vanilla sun is a white square in the
# sky otherwise; SkyClient draws the pale moon), the sunset wash is faint so that it does not tint every biome the same lavender.
sky = read(D / 'dimension_type/evershade.json')
sky['attributes'].update({
    'minecraft:visual/ambient_light_color': '#303d70', 'minecraft:visual/cloud_color': '#8a90bccc', 'minecraft:visual/cloud_height': 171.0,
    'minecraft:visual/fog_color': '#3a4a82', 'minecraft:visual/sky_color': '#161f58', 'minecraft:visual/sun_angle': 160.0,
    'minecraft:visual/moon_angle': 180.0, 'minecraft:visual/star_angle': 42.0, 'minecraft:visual/star_brightness': 1.0,
    'minecraft:visual/sunrise_sunset_color': '#2a8a78d0', 'minecraft:visual/sky_light_color': '#a4b8f0', 'minecraft:visual/sky_light_factor': 0.62})
put(D / 'dimension_type/evershade.json', sky)

# ---------------------------------------------------------------- retire the six biomes the Limiar had before (tools/world2.py rewrites them
# on every full run; this script runs after it, so they never survive into the build)
RETIRED = ('bosque_rubro', 'vale_lunar', 'ashen_moor', 'gilded_hollow', 'vein_hollows', 'moon_grotto')
for _b in RETIRED:
    for _p in (W / 'biome' / (_b + '.json'), W / 'configured_carver' / (_b + '.json')):
        if _p.exists():
            _p.unlink()
for _loc in ('en_us', 'pt_br'):
    _p = A / 'lang' / (_loc + '.json')
    _lang = read(_p)
    _drop = [k for k in _lang if k in {f'biome.noctis.{b}' for b in RETIRED}]
    if _drop:
        for k in _drop:
            del _lang[k]
        _p.write_text(json.dumps(_lang, indent=2, ensure_ascii=False) + '\n', encoding='utf8')

# ---------------------------------------------------------------- the tag
tag = D / 'tags/worldgen/biome/is_limiar.json'
put(tag, {'replace': False, 'values': ['noctis:' + b for b in BIOMES]})

# ---------------------------------------------------------------- lang (read-modify-write, add or fix these keys only)
NAMES = {'pale_heath': ('Moon Heath', 'Charneca da Lua'), 'shrine_downs': ('Standing Downs', 'Colinas dos Menires'), 'silverwood': ('Elder Wood', 'Mata Ancestral'),
         'gloam_marsh': ('Gloam Marsh', 'Pântano Sombrio'), 'wraith_moors': ('Howling Moors', 'Brejos Uivantes'), 'glass_cliffs': ('Fang Cliffs', 'Penhascos das Presas'),
         'spirit_fen': ('Spirit Fen', 'Charco dos Espíritos'), 'moon_pinewood': ('Moonlit Pinewood', 'Pinhal Lunar'), 'fang_thicket': ('Fang Thicket', 'Matagal das Presas'),
         'rootfall': ('Rootfall Hollow', 'Vale das Raízes'), 'mist_grove': ('Mist Grove', 'Bosque de Névoa'), 'mirror_shallows': ('Mirror Shallows', 'Rasos do Espelho'), 'gloam_caverns': ('Gloam Caverns', 'Cavernas Sombrias'), **LC.NAMES}
for i, loc in enumerate(['en_us', 'pt_br']):
    p = A / 'lang' / (loc + '.json')
    lang = read(p)
    added = {f'biome.noctis.{k}': n[i] for k, n in NAMES.items() if lang.get(f'biome.noctis.{k}') != n[i]}
    if added:
        lang.update(added)
        p.write_text(json.dumps(lang, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
        WRITTEN.append(p)

# ---------------------------------------------------------------- validation against the vanilla jar
_bsrc = V.src('net/minecraft/world/level/block/Blocks.java')
src_blocks = {n.lower() for n in re.findall(r'public static final Block ([A-Z0-9_]+)\s*=', _bsrc)}
src_particles = set(re.findall(r'register\("([a-z_]+)"', V.src('net/minecraft/core/particles/ParticleTypes.java')))
src_sounds = set(re.findall(r'"((?:ambient|music)[a-z_.]*)"', V.src('net/minecraft/sounds/SoundEvents.java')))
noctis_blocks = {p.stem for p in (A / 'blockstates').glob('*.json')}
errors = []


def exists(kind, rid):
    ns_, path = rid.split(':')
    if ns_ == 'minecraft':
        return V.has(kind, path)
    return (RES / 'data' / ns_ / kind / (path + '.json')).exists()


def check_block(n):
    ns_, path = n.split(':')
    if ns_ == 'minecraft':
        if path not in src_blocks:
            errors.append('block ' + n)
        elif path not in VANILLA_OK:
            errors.append('vanilla block in the Limiar ' + n)
    elif path not in noctis_blocks:
        errors.append('block ' + n)


def walk(node, ctx=''):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == 'debug_settings':
                continue
            if k == 'Name' and isinstance(v, str):
                check_block(v)
            elif k == 'noise' and isinstance(v, str):
                exists('worldgen/noise', v) or errors.append('noise ' + v)
            elif k == 'tag' and isinstance(v, str):
                exists('tags/block', v) or errors.append('tag ' + v)
            elif k == 'blocks' and not isinstance(v, dict):
                for b in ([v] if isinstance(v, str) else v):
                    check_block(b)
            elif k == 'feature' and isinstance(v, str):
                exists('worldgen/configured_feature', v) or errors.append('configured_feature ' + v)
            elif k in ('replaceable', 'valid_blocks') and isinstance(v, str) and v.startswith('#'):
                exists('tags/block', v[1:]) or errors.append('tag ' + v)
            walk(v, ctx)
    elif isinstance(node, list):
        for x in node:
            walk(x, ctx)
    elif ctx == 'df' and isinstance(node, str) and re.fullmatch(r'(minecraft:overworld|noctis:limiar)/[a-z_/]+', node):
        exists('worldgen/density_function', node) or errors.append('density_function ' + node)


walk(ns, 'df')
for v_ in CF.values():
    walk(v_, 'cf')
for v_ in PF.values():
    walk(v_)
for p in ('limiar_carver_replaceables', 'limiar_ore_replaceables'):
    for t in read(D / 'tags/block' / (p + '.json'))['values']:
        check_block(t)
for k, b in BIOMES.items():
    for f in b['carvers']:
        exists('worldgen/configured_carver', f) or errors.append('carver ' + f)
    for step in b['features']:
        for f in step:
            exists('worldgen/placed_feature', f) or errors.append(f'{k}: placed_feature {f}')
    a = b['attributes']
    for pt in a.get('minecraft:visual/ambient_particles', []):
        pt['particle']['type'][10:] in src_particles or errors.append('particle ' + pt['particle']['type'])
    s = json.dumps({x: a[x] for x in a if x.startswith('minecraft:audio')})
    for snd in re.findall(r'"minecraft:((?:ambient|music)[a-z_.]*)"', s):
        snd in src_sounds or errors.append('sound ' + snd)
    if any(b['spawners'].values()):
        errors.append(k + ': spawner lists must be empty')
for p in (W / 'density_function/limiar').glob('*.json'):
    walk(read(p), 'df')
for c in CARVERS.values():
    walk(c)
if errors:
    sys.exit('Unresolved or forbidden ids:\n  ' + '\n  '.join(sorted(set(errors))))

sys.path.insert(0, str(Path(__file__).resolve().parent))
import limiar_lang  # noqa: E402
limiar_lang.apply()
print(f'{len(WRITTEN)} files written; {len(table)} biome entries ({len(surface_cells)} surface); {len(CF)} configured / {len(PF)} placed features; {len(CARVERS)} carvers.')
