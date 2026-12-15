"""Gehena world generation: noise settings, density functions, carvers, features, 13 biomes,
multi_noise biome table, GameTest preset entry, biome names and a top-down biome preview.

Run from the repository root:  python tools/gehena_world.py
Writes only data/asset JSON (and docs/gallery/gehena-biomes-0.3.png). Idempotent.
If the patched Minecraft jar exists under build/moddev/artifacts, every referenced vanilla id
(blocks, features, carvers, noises, density functions, particles, sounds, entities, tags) is checked.
"""
from pathlib import Path
import json, re, sys, zipfile, itertools

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
D = RES / 'data/noctis'
W = D / 'worldgen'
A = RES / 'assets/noctis'
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'
G = 'noctis:gehena/'
WRITTEN = []


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf8')
    WRITTEN.append(p)


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def mc(n):
    return n if ':' in n else 'minecraft:' + n


def state(n, **props):
    s = {'Name': mc(n)}
    if props:
        s['Properties'] = {k: (str(v).lower() if isinstance(v, bool) else str(v)) for k, v in props.items()}
    return s


# ---------------------------------------------------------------- vanilla access (read-only)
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
# Copy of the overworld terrain functions under noctis:gehena/*, with three changes:
#  * continents: lower frequency (bigger landmasses and seas) and shifted down so oceans cover ~45%
#  * jaggedness x1.7: sharper, taller peaks
#  * factor x0.85: the 3D noise gets more say, so cliffs and overhangs are more common
OW = re.compile(r'minecraft:overworld/(?!caves/)')
for name in ['continents', 'erosion', 'ridges', 'ridges_folded', 'offset', 'factor', 'jaggedness',
             'depth', 'sloped_cheese', 'base_3d_noise']:
    v = json.loads(OW.sub(G, json.dumps(V.json(f'worldgen/density_function/overworld/{name}.json'))))
    if name == 'continents':
        inner = v['argument']
        inner['xz_scale'] = 0.2
        v = {'type': 'minecraft:flat_cache', 'argument': {'type': 'minecraft:add', 'argument1': -0.12, 'argument2': inner}}
    if name == 'jaggedness':
        v = {'type': 'minecraft:mul', 'argument1': 1.7, 'argument2': v}
    if name == 'factor':
        v = {'type': 'minecraft:mul', 'argument1': 0.85, 'argument2': v}
    put(W / 'density_function/gehena' / (name + '.json'), v)

# ---------------------------------------------------------------- surface rules
INF = 1.7976931348623157e308


def B(n, **p):
    return {'type': 'minecraft:block', 'result_state': state(n, **p)}


def seq(*r):
    return {'type': 'minecraft:sequence', 'sequence': list(r)}


def cond(c, then):
    return {'type': 'minecraft:condition', 'if_true': c, 'then_run': then}


def AND(*cs_then):
    *cs, then = cs_then
    for c in reversed(cs):
        then = cond(c, then)
    return then


def biome(*ids):
    return {'type': 'minecraft:biome', 'biome_is': ['noctis:' + i for i in ids]}


def sdepth(offset=0, add=False, rng=0, surface='floor'):
    return {'type': 'minecraft:stone_depth', 'add_surface_depth': add, 'offset': offset,
            'secondary_depth_range': rng, 'surface_type': surface}


def water(offset=-1, mult=0, add=False):
    return {'type': 'minecraft:water', 'add_stone_depth': add, 'offset': offset, 'surface_depth_multiplier': mult}


def yabove(y, mult=0, add=False):
    return {'type': 'minecraft:y_above', 'add_stone_depth': add, 'anchor': {'absolute': y}, 'surface_depth_multiplier': mult}


def noise(n, lo, hi=INF):
    return {'type': 'minecraft:noise_threshold', 'max_threshold': hi, 'min_threshold': lo, 'noise': mc(n)}


def NOT(c):
    return {'type': 'minecraft:not', 'invert': c}


STEEP = {'type': 'minecraft:steep'}
FLOOR = sdepth()
UNDER = sdepth(add=True)
CEIL = sdepth(surface='ceiling')
DRY = water()


def pools(lo, hi, threshold, fluid):
    """Swamp-style pools: the floor block between lo and hi becomes fluid where surface_swamp > threshold."""
    return AND(yabove(lo), NOT(yabove(hi)), noise('surface_swamp', threshold), fluid)


surface = [
    cond(biome('sanguine_sea'), seq(
        cond(CEIL, B('noctis:bloodcoral_rock')),
        cond(FLOOR, seq(
            cond(noise('surface', 0.55), B('magma_block')),
            cond(noise('surface', -0.3, 0.0), B('noctis:bloodcoral_rock')),
            cond(noise('surface_secondary', 0.45), B('crimson_nylium')),
            B('red_sand'))),
        cond(UNDER, seq(cond(noise('surface', -0.3, 0.0), B('noctis:bloodcoral_rock')), B('red_sandstone'))))),
    cond(biome('thornlands'), seq(
        cond(FLOOR, seq(
            cond(STEEP, B('noctis:rosestone')),
            cond(DRY, seq(
                cond(noise('surface', 0.82), B('noctis:rosestone')),
                cond(noise('surface', 0.62), B('podzol', snowy=False)),
                cond(noise('surface', -0.95, -0.65), B('coarse_dirt')),
                B('grass_block', snowy=False))),
            B('mud'))),
        cond(UNDER, B('dirt')))),
    cond(biome('weeping_grove'), seq(
        cond(FLOOR, seq(
            pools(60, 63, 0.0, B('water', level=0)),
            cond(STEEP, B('noctis:gravemire')),
            cond(DRY, seq(
                cond(noise('surface', -1.0, -0.88), B('noctis:gravemire')),
                cond(noise('surface', 0.35), B('mud')),
                cond(noise('surface', -0.9, -0.5), B('podzol', snowy=False)),
                B('grass_block', snowy=False))),
            B('mud'))),
        cond(UNDER, seq(cond(noise('surface', 0.3), B('mud')), B('dirt'))))),
    cond(biome('ivory_wastes'), seq(
        cond(FLOOR, seq(
            cond(DRY, seq(
                cond(noise('powder_snow', 0.45, 0.58), B('powder_snow')),
                cond(STEEP, B('noctis:ivorite')),
                cond(noise('surface', 0.5), B('noctis:ivorite')),
                cond(noise('surface', -1.0, -0.62), B('bone_block', axis='y')),
                cond(noise('surface_secondary', -0.25, 0.25), B('grass_block', snowy=True)),
                B('snow_block'))),
            B('noctis:ivorite'))),
        cond(UNDER, seq(cond(noise('surface_secondary', -0.25, 0.25), B('dirt')), B('noctis:ivorite'))))),
    cond(biome('mirror_lakes'), seq(
        cond(FLOOR, seq(
            pools(59, 63, -0.1, B('water', level=0)),
            cond(DRY, seq(
                cond(NOT(yabove(66)), B('noctis:mirrorstone')),
                cond(STEEP, B('noctis:mirrorstone')),
                cond(noise('surface', 0.55), B('noctis:mirrorstone')),
                cond(noise('surface_secondary', 0.5), B('pale_moss_block')),
                B('grass_block', snowy=False))),
            cond(noise('surface', 0.45), B('amethyst_block')),
            cond(noise('surface', -1.0, -0.45), B('clay')),
            B('noctis:mirrorstone'))),
        cond(UNDER, seq(cond(NOT(yabove(66)), B('noctis:mirrorstone')), B('dirt'))))),
    cond(biome('ember_fen'), seq(
        cond(FLOOR, seq(
            pools(61, 63, 0.15, B('lava', level=0)),
            cond(DRY, seq(
                cond(noise('surface', 0.55), B('magma_block')),
                cond(noise('surface', 0.1, 0.55), B('basalt', axis='y')),
                cond(noise('surface', -0.5, -0.1), B('mud')),
                cond(noise('surface', -1.0, -0.5), B('coarse_dirt')),
                B('noctis:cinderslate'))),
            cond(noise('surface', 0.0), B('magma_block')),
            B('mud'))),
        cond(UNDER, seq(cond(noise('surface', 0.1), B('basalt', axis='y')), B('noctis:cinderslate'))))),
    cond(biome('obsidian_spires'), cond(FLOOR, seq(
        cond(noise('surface', 0.6), B('crying_obsidian')),
        cond(noise('surface', 0.1, 0.6), B('blackstone')),
        cond(noise('surface', -0.4, 0.1), B('basalt', axis='y')),
        cond(noise('surface', -0.7, -0.4), B('noctis:spirestone')),
        B('obsidian')))),
    cond(biome('glacier_of_sorrow'), seq(
        cond(FLOOR, seq(
            cond(DRY, seq(
                cond(noise('packed_ice', 0.0, 0.2), B('packed_ice')),
                cond(noise('ice', 0.0, 0.025), B('blue_ice')),
                cond(noise('powder_snow', 0.35, 0.6), B('powder_snow')),
                cond(STEEP, B('packed_ice')),
                B('snow_block'))),
            cond(noise('surface', 0.3), B('packed_ice')),
            B('noctis:rimeslate'))),
        cond(UNDER, B('snow_block')),
        cond(sdepth(offset=6, add=True, rng=14), seq(cond(noise('ice', -0.04, 0.04), B('blue_ice')), B('packed_ice'))))),
    cond(biome('salt_of_ashes'), seq(
        cond(CEIL, B('noctis:saltstone')),
        cond(FLOOR, seq(
            cond(DRY, seq(
                cond(noise('surface', 0.6), B('soul_soil')),
                cond(noise('surface', 0.35, 0.6), B('soul_sand')),
                cond(noise('surface', -1.0, -0.55), B('noctis:saltstone')),
                cond(noise('surface_secondary', 0.55), B('bone_block', axis='y')),
                cond(noise('surface_secondary', -0.2, 0.15), B('light_gray_terracotta')),
                B('light_gray_concrete_powder'))),
            B('gravel'))),
        cond(UNDER, seq(cond(noise('surface', 0.35), B('soul_soil')), B('noctis:saltstone'))))),
    cond(biome('penitent_dunes'), seq(
        cond(CEIL, B('noctis:dunesandstone')),
        cond(FLOOR, seq(cond(DRY, seq(cond(noise('surface', 0.7), B('noctis:dunesandstone')), B('sand'))), B('sand'))),
        cond(UNDER, B('sand')),
        cond(sdepth(add=True, rng=30), B('noctis:dunesandstone')))),
]

underground = [
    cond(biome('vein_caverns'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.25), B('crimson_nylium')),
            cond(noise('surface', -0.2, 0.25), B('noctis:veinrock')),
            cond(noise('surface', -0.55, -0.2), B('netherrack')),
            B('dripstone_block'))),
        cond(CEIL, seq(cond(noise('surface', 0.3), B('nether_wart_block')), cond(noise('surface', -0.3, 0.3), B('noctis:veinrock')),
                       B('dripstone_block'))))),
    cond(biome('hollow_deeps'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.55), B('amethyst_block')),
            cond(noise('surface', 0.1, 0.55), B('calcite')),
            B('noctis:hollowstone'))),
        cond(CEIL, seq(cond(noise('surface', 0.4), B('calcite')), B('noctis:hollowstone'))))),
    cond(biome('frozen_catacombs'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.45), B('blue_ice')),
            cond(noise('surface', 0.0, 0.45), B('packed_ice')),
            cond(noise('surface', -0.5, 0.0), B('snow_block')),
            B('bone_block', axis='y'))),
        cond(CEIL, seq(cond(noise('surface', 0.2), B('packed_ice')), B('noctis:catacomb_slate'))))),
]

# Every biome is carved from its own stone: the cave biomes through their whole volume, the surface
# biomes down to y 0 (where deepslate takes over through a short gradient, as in the overworld).
# Veinrock glows, so the Vein Caverns keep deepslate in the mass and get veinrock as floor/ceiling
# skin and as seams (feature 'veinrock_seams').
BIOME_STONE = {'thornlands': 'rosestone', 'weeping_grove': 'gravemire', 'sanguine_sea': 'bloodcoral_rock',
               'ivory_wastes': 'ivorite', 'mirror_lakes': 'mirrorstone', 'ember_fen': 'cinderslate', 'obsidian_spires': 'spirestone',
               'glacier_of_sorrow': 'rimeslate', 'salt_of_ashes': 'saltstone', 'penitent_dunes': 'dunesandstone',
               'vein_caverns': 'veinrock', 'hollow_deeps': 'hollowstone', 'frozen_catacombs': 'catacomb_slate'}
DEEP_GRADIENT = {'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'absolute': 8}, 'random_name': 'noctis:gehena_deepslate',
                 'true_at_and_below': {'absolute': 0}}
bulk = [cond(biome(b), B('noctis:' + BIOME_STONE[b])) for b in ('hollow_deeps', 'frozen_catacombs')]
bulk.append(cond(NOT(DEEP_GRADIENT), seq(*[cond(biome(b), B('noctis:' + st)) for b, st in BIOME_STONE.items()
                                            if b not in ('vein_caverns', 'hollow_deeps', 'frozen_catacombs')])))

# Obsidian Spires: the whole rock mass above y=48 is banded like badlands, in obsidian tones.
BAND = ['noctis:spirestone', 'blackstone', 'obsidian', 'basalt', 'noctis:spirestone', 'polished_blackstone', 'obsidian',
        'crying_obsidian', 'noctis:spirestone', 'smooth_basalt', 'obsidian', 'blackstone', 'gilded_blackstone',
        'basalt', 'obsidian', 'noctis:spirestone', 'tuff', 'obsidian']
bands, y, i = [], 320, 0
while y > 48:
    h = [1, 2, 3, 1, 4, 2, 1, 3][i % 8]
    y -= h
    n = BAND[(i * 7) % len(BAND)]
    bands.append(cond(yabove(y), B(n, axis='y') if n == 'basalt' else B(n)))
    i += 1
spires = cond(biome('obsidian_spires'), cond(yabove(48), seq(*bands)))

surface_rule = seq(
    cond({'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'above_bottom': 5}, 'random_name': 'minecraft:bedrock_floor',
          'true_at_and_below': {'above_bottom': 0}}, B('bedrock')),
    cond({'type': 'minecraft:above_preliminary_surface'}, seq(*surface)),
    *underground,
    spires,
    cond({'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'absolute': -36}, 'random_name': 'noctis:gehena_blackstone',
          'true_at_and_below': {'absolute': -56}}, B('blackstone')),
    *bulk,
)

ns = V.json('worldgen/noise_settings/overworld.json')
ns = json.loads(OW.sub(G, json.dumps(ns)))
ns['default_block'] = state('deepslate', axis='y')
ns['default_fluid'] = state('water', level=0)
ns['sea_level'] = 63
ns['aquifers_enabled'] = True
ns['ore_veins_enabled'] = False
ns['surface_rule'] = surface_rule
put(W / 'noise_settings/gehena.json', ns)

# ---------------------------------------------------------------- block tags
CARVE = '#noctis:gehena_carver_replaceables'
put(D / 'tags/block/gehena_carver_replaceables.json', {'replace': False, 'values': [
    '#minecraft:overworld_carver_replaceables', 'minecraft:blackstone', 'minecraft:basalt', 'minecraft:smooth_basalt',
    'minecraft:magma_block', 'minecraft:soul_sand', 'minecraft:soul_soil', 'minecraft:bone_block', 'minecraft:ice',
    'minecraft:blue_ice', 'minecraft:mud', 'minecraft:crimson_nylium', 'minecraft:netherrack', 'minecraft:smooth_sandstone',
    'minecraft:light_gray_concrete_powder', 'minecraft:obsidian', 'minecraft:crying_obsidian', 'minecraft:dripstone_block',
    'minecraft:amethyst_block', 'minecraft:polished_blackstone', 'minecraft:gilded_blackstone', 'minecraft:pale_moss_block',
    *['noctis:' + x for x in BIOME_STONE.values()], 'noctis:hemolite_ore', 'noctis:umbral_quartz_ore']})
CAVE_GROUND = '#noctis:gehena_cave_ground'
put(D / 'tags/block/gehena_cave_ground.json', {'replace': False, 'values': [
    '#minecraft:base_stone_overworld', '#minecraft:dirt', 'minecraft:netherrack', 'minecraft:red_terracotta',
    'minecraft:dripstone_block', 'minecraft:calcite', 'minecraft:blackstone', 'minecraft:smooth_basalt',
    'minecraft:packed_ice', 'minecraft:snow_block', 'minecraft:bone_block', 'minecraft:gravel', 'minecraft:crimson_nylium',
    *['noctis:' + x for x in BIOME_STONE.values()]]})
# Ores (vanilla, gem and Gehena) form inside every Gehena stone.
ORE_HOST = '#noctis:gehena_ore_replaceables'
put(D / 'tags/block/gehena_ore_replaceables.json', {'replace': False, 'values': [
    '#minecraft:stone_ore_replaceables', '#minecraft:deepslate_ore_replaceables', 'minecraft:blackstone', 'minecraft:basalt']})
_dor = RES / 'data/minecraft/tags/block/deepslate_ore_replaceables.json'
_v = read(_dor) if _dor.exists() else {'replace': False, 'values': []}
_v['values'] = list(dict.fromkeys(_v['values'] + ['noctis:' + x for x in BIOME_STONE.values()]))
put(_dor, _v)
# Polar bears may spawn on the glacier's snow and ice (vanilla only allows this in frozen oceans).
put(RES / 'data/minecraft/tags/worldgen/biome/polar_bears_spawn_on_alternate_blocks.json',
    {'replace': False, 'values': ['noctis:glacier_of_sorrow']})
put(RES / 'data/minecraft/tags/block/polar_bears_spawnable_on_alternate.json',
    {'replace': False, 'values': ['minecraft:snow_block', 'minecraft:packed_ice']})

# ---------------------------------------------------------------- carvers
DEBUG = V.json('worldgen/configured_carver/cave.json')['config']['debug_settings']


def U(lo, hi, t='minecraft:uniform'):
    return {'type': t, 'min_inclusive': lo, 'max_exclusive': hi}


def cave(prob, ylo, yhi, hr, vr, ys, floor=(-1.0, -0.4)):
    return {'type': 'minecraft:cave', 'config': {
        'debug_settings': DEBUG, 'floor_level': U(*floor), 'horizontal_radius_multiplier': U(*hr),
        'lava_level': {'above_bottom': 8}, 'probability': prob, 'replaceable': CARVE,
        'vertical_radius_multiplier': U(*vr),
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


CARVERS = {
    'cavern': cave(0.2, {'above_bottom': 8}, {'absolute': 96}, (1.3, 2.6), (1.0, 1.8), (0.4, 1.1)),
    'grotto': cave(0.06, {'above_bottom': 10}, {'absolute': 8}, (2.6, 4.2), (1.6, 2.6), (0.6, 1.2), (-0.9, -0.2)),
    'canyon': canyon(0.03, {'absolute': 10}, {'absolute': 72}, 4.0, 9.0, (0.9, 1.4)),
    'rift': canyon(0.012, {'absolute': -40}, {'absolute': 20}, 6.0, 12.0, (1.1, 1.8)),
}
for k, v in CARVERS.items():
    put(W / 'configured_carver/gehena' / (k + '.json'), v)
SURF_CARVERS = [G + 'cavern', G + 'canyon']
DEEP_CARVERS = [G + 'cavern', G + 'grotto', G + 'canyon', G + 'rift']

# ---------------------------------------------------------------- features
AIR = {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:air'}
WATERP = {'type': 'minecraft:matching_fluids', 'fluids': 'minecraft:water'}


def SP(n, **p):
    return {'type': 'minecraft:simple_state_provider', 'state': state(n, **p)}


def WP(*entries):
    return {'type': 'minecraft:weighted_state_provider', 'entries': [{'data': s, 'weight': w} for s, w in entries]}


def UI(lo, hi, t='minecraft:uniform'):
    return {'type': t, 'min_inclusive': lo, 'max_inclusive': hi}


def WL(*pairs):
    return {'type': 'minecraft:weighted_list', 'distribution': [{'data': d, 'weight': w} for d, w in pairs]}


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


def patch(ground, veg, surface='floor', chance=0.5, radius=(3, 6)):
    return {'type': 'minecraft:vegetation_patch', 'config': {
        'depth': 1, 'extra_bottom_block_chance': 0.0, 'extra_edge_column_chance': 0.3, 'ground_state': ground,
        'replaceable': CAVE_GROUND, 'surface': surface, 'vegetation_chance': chance,
        'vegetation_feature': {'feature': veg, 'placement': []}, 'vertical_range': 5, 'xz_radius': UI(*radius)}}


count = lambda n: {'type': 'minecraft:count', 'count': n}
rarity = lambda n: {'type': 'minecraft:rarity_filter', 'chance': n}
SQUARE = {'type': 'minecraft:in_square'}
BIOME = {'type': 'minecraft:biome'}
hmap = lambda t: {'type': 'minecraft:heightmap', 'heightmap': t}
filt = lambda p: {'type': 'minecraft:block_predicate_filter', 'predicate': p}
survive = lambda s: filt({'type': 'minecraft:would_survive', 'state': s})


def offset(xz, y=0, ytrap=False):
    trap = lambda r: {'type': 'minecraft:trapezoid', 'min': -r, 'max': r, 'plateau': 0} if r else 0
    return {'type': 'minecraft:random_offset', 'xz_spread': trap(xz), 'y_spread': trap(y) if ytrap else y}


def hrange(lo, hi):
    return {'type': 'minecraft:height_range', 'height': {'type': 'minecraft:uniform', 'min_inclusive': lo, 'max_inclusive': hi}}


def scan(direction, target, steps=12):
    return {'type': 'minecraft:environment_scan', 'allowed_search_condition': AIR, 'direction_of_search': direction,
            'max_steps': steps, 'target_condition': target}


CAVE_Y = hrange({'above_bottom': 0}, {'absolute': 72})
ON_FLOOR = [SQUARE, CAVE_Y, scan('down', {'type': 'minecraft:solid'}), offset(0, 1), BIOME]
ON_CEIL = [SQUARE, CAVE_Y, scan('up', {'type': 'minecraft:has_sturdy_face', 'direction': 'down'}), offset(0, -1), BIOME]


def cluster(n, spread, base_rarity=None, heightmap='WORLD_SURFACE_WG', extra=None):
    """Patch placement: pick a spot, then scatter n tries around it, each snapped to the surface."""
    p = ([rarity(base_rarity)] if base_rarity else []) + [SQUARE, hmap(heightmap), BIOME, count(n), offset(spread), hmap(heightmap)]
    return p + [filt(extra or AIR)]


CF, PF = {}, {}


def feature(name, configured, placement):
    if configured is not None:
        CF[name] = configured
    PF[name] = {'feature': (G + name) if configured is not None else configured_ref[name], 'placement': placement}


configured_ref = {}


def use(name, vanilla_cf, placement):
    configured_ref[name] = vanilla_cf
    feature(name, None, placement)


# Blood sea
feature('blood_growth', column([(UI(1, 4), SP('nether_wart_block')), (WL((0, 3), (1, 1)), SP('shroomlight'))], allowed=WATERP),
        [count(5), SQUARE, hmap('OCEAN_FLOOR_WG'), BIOME, count(4), offset(4), hmap('OCEAN_FLOOR_WG'), filt(WATERP)])
feature('blood_reef', blob(state('noctis:bloodcoral_rock'), 'red_sand', 'red_sandstone', 'red_terracotta', 'magma_block', 'crimson_nylium'),
        [rarity(2), SQUARE, hmap('OCEAN_FLOOR_WG'), filt(WATERP), BIOME])
# Thornlands
feature('rose_field', simple(WP((state('rose_bush', half='lower'), 3), (state('poppy'), 2), (state('red_tulip'), 1))),
        [rarity(3), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(40), offset(7, 3, True), filt(AIR)])
# Weeping Grove
use('mangroves', 'minecraft:mangrove', [count(2), SQUARE, {'type': 'minecraft:surface_water_depth_filter', 'max_water_depth': 3},
    hmap('OCEAN_FLOOR'), BIOME, survive(state('mangrove_propagule', age=0, hanging=False, stage=0, waterlogged=False))])
feature('weeping_curtain', column([(UI(0, 5, 'minecraft:biased_to_bottom'), SP('weeping_vines_plant')), (1, SP('weeping_vines', age=25))], 'down', tip=True),
        [count(60), SQUARE, hrange({'absolute': 60}, {'absolute': 150}), scan('up', {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:leaves'}),
         offset(0, -1), BIOME])
feature('hanging_moss', column([(UI(0, 3), SP('pale_hanging_moss', tip=False)), (1, SP('pale_hanging_moss', tip=True))], 'down', tip=True),
        [count(40), SQUARE, hrange({'absolute': 60}, {'absolute': 150}), scan('up', {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:leaves'}),
         offset(0, -1), BIOME])
# Ivory Wastes / Salt of Ashes
feature('bone_outcrop', blob(state('bone_block', axis='y'), 'snow_block', 'calcite', 'grass_block', 'light_gray_concrete_powder',
        'light_gray_terracotta', 'soul_soil', 'smooth_sandstone', 'bone_block'), [rarity(3), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
feature('bone_rib', column([(UI(2, 6), SP('bone_block', axis='y'))]), cluster(5, 3, 6))
use('surface_fossil', 'minecraft:fossil_coal', [rarity(14), SQUARE, hmap('OCEAN_FLOOR_WG'), offset(0, -4), BIOME])
# Mirror Lakes
use('pale_trees', 'minecraft:pale_oak', [rarity(5), SQUARE, {'type': 'minecraft:surface_water_depth_filter', 'max_water_depth': 0},
    hmap('OCEAN_FLOOR'), BIOME, survive(state('pale_oak_sapling', stage=0))])
use('mirror_geode', 'minecraft:amethyst_geode', [rarity(6), SQUARE, hrange({'absolute': 20}, {'absolute': 58}), BIOME])
feature('calcite_boulder', blob(state('noctis:mirrorstone'), 'grass_block', 'noctis:mirrorstone', 'pale_moss_block', 'snow_block'),
        [count(1), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
feature('ivorite_boulder', blob(state('noctis:ivorite'), 'snow_block', 'noctis:ivorite', 'grass_block', 'bone_block'),
        [rarity(2), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
# Ember Fen
feature('fen_lava_lake', lake(SP('lava', level=0), SP('basalt', axis='y')), [rarity(10), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
feature('fen_magma_disk', {'type': 'minecraft:disk', 'config': {'half_height': 1, 'radius': UI(2, 4), 'state_provider': SP('magma_block'),
        'target': blocks('mud', 'coarse_dirt', 'smooth_basalt', 'basalt')}}, [count(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
use('fen_delta', 'minecraft:delta', [{'type': 'minecraft:count_on_every_layer', 'count': 6}, BIOME])
use('fen_basalt_columns', 'minecraft:small_basalt_columns', [{'type': 'minecraft:count_on_every_layer', 'count': 2}, BIOME])
# Obsidian Spires
feature('obsidian_spike', column([(UI(2, 14, 'minecraft:biased_to_bottom'), WP((state('obsidian'), 6), (state('crying_obsidian'), 1))),
                                  (WL((0, 1), (1, 1)), SP('blackstone'))]), cluster(10, 3, 2, 'MOTION_BLOCKING'))
feature('spire_shard', column([(UI(4, 22), WP((state('blackstone'), 5), (state('basalt', axis='y'), 3), (state('gilded_blackstone'), 1)))]),
        cluster(3, 2, 3))
# Glacier
# (vanilla ice_spike, ice_patch, icebergs, blue_ice, freeze_top_layer)
# Salt of Ashes
use('soul_fire', 'minecraft:patch_soul_fire', [rarity(4), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(12), offset(5, 2, True),
    filt(all_of(AIR, blocks('soul_soil', 'soul_sand', offset=[0, -1, 0])))])
# Penitent Dunes
feature('ruin_pillar', column([(1, SP('chiseled_sandstone')), (UI(1, 5), SP('cut_sandstone')), (WL((0, 2), (1, 1)), SP('chiseled_sandstone'))]),
        [rarity(8), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 4)), offset(6), hmap('WORLD_SURFACE_WG'),
         filt(all_of(AIR, blocks('sand', 'sandstone', offset=[0, -1, 0])))])
feature('amber_pillar', column([(UI(2, 7), SP('noctis:amber_masonry')), (WL((0, 2), (1, 1)), SP('chiseled_sandstone'))]),
        [rarity(24), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(2, 5)), offset(5), hmap('WORLD_SURFACE_WG'),
         filt(all_of(AIR, blocks('sand', 'sandstone', offset=[0, -1, 0])))])
# Vein Caverns
feature('blood_lake', lake(SP('water', level=0), SP('noctis:veinrock')),
        [rarity(2), SQUARE, hrange({'absolute': -54}, {'absolute': 40}),
         {'type': 'minecraft:environment_scan', 'direction_of_search': 'down', 'max_steps': 32,
          'target_condition': all_of({'type': 'minecraft:not', 'predicate': AIR}, {'type': 'minecraft:inside_world_bounds', 'offset': [0, -5, 0]})},
         {'type': 'minecraft:surface_relative_threshold_filter', 'heightmap': 'OCEAN_FLOOR_WG', 'max_inclusive': -5}, BIOME])
CF['crimson_cover'] = simple(WP((state('crimson_roots'), 6), (state('crimson_fungus'), 2)))
feature('crimson_patch', patch(SP('crimson_nylium'), G + 'crimson_cover', chance=0.6), [count(40)] + ON_FLOOR)
feature('wart_ceiling', patch(SP('nether_wart_block'), 'minecraft:weeping_vines', 'ceiling', 0.2), [count(24)] + ON_CEIL)
use('red_mushrooms', 'minecraft:red_mushroom', [count(24)] + ON_FLOOR + [filt(AIR)])
use('huge_red_mushrooms', 'minecraft:huge_red_mushroom', [count(3)] + ON_FLOOR)
use('dripstone_cluster', 'minecraft:dripstone_cluster', [count(UI(8, 20)), SQUARE, CAVE_Y, BIOME])
use('pointed_dripstone', 'minecraft:pointed_dripstone', [count(40), SQUARE, CAVE_Y, count(UI(1, 4)),
    {'type': 'minecraft:random_offset', 'xz_spread': {'type': 'minecraft:clamped_normal', 'mean': 0.0, 'deviation': 3.0, 'min_inclusive': -10, 'max_inclusive': 10},
     'y_spread': {'type': 'minecraft:clamped_normal', 'mean': 0.0, 'deviation': 0.6, 'min_inclusive': -2, 'max_inclusive': 2}}, BIOME])
feature('heart_blooms', simple(SP('noctis:heart_bloom')), [count(10)] + ON_FLOOR + [filt(AIR)])
# Hollow Deeps
use('hollow_geode', 'minecraft:amethyst_geode', [rarity(8), SQUARE, hrange({'above_bottom': 6}, {'absolute': 30}), BIOME])
CF['amethyst_growth'] = simple(WP((state('amethyst_cluster', facing='up', waterlogged=False), 1),
                                  (state('large_amethyst_bud', facing='up', waterlogged=False), 2),
                                  (state('medium_amethyst_bud', facing='up', waterlogged=False), 2)))
feature('amethyst_patch', patch(SP('calcite'), G + 'amethyst_growth', chance=0.25), [count(24)] + ON_FLOOR)
feature('calcite_spike', column([(UI(1, 4), SP('calcite'))]), [count(30)] + ON_FLOOR + [filt(AIR)])
feature('ghost_blooms', simple(SP('noctis:ghost_bloom')), [count(16)] + ON_FLOOR + [filt(AIR)])
feature('froglights', simple(SP('pearlescent_froglight', axis='y')), [count(6)] + ON_CEIL + [filt(AIR)])
# Frozen Catacombs
feature('ice_lake', lake(SP('ice'), SP('packed_ice')),
        [rarity(3), SQUARE, hrange({'absolute': -54}, {'absolute': 40}),
         {'type': 'minecraft:environment_scan', 'direction_of_search': 'down', 'max_steps': 32,
          'target_condition': all_of({'type': 'minecraft:not', 'predicate': AIR}, {'type': 'minecraft:inside_world_bounds', 'offset': [0, -5, 0]})},
         {'type': 'minecraft:surface_relative_threshold_filter', 'heightmap': 'OCEAN_FLOOR_WG', 'max_inclusive': -5}, BIOME])
feature('ice_stalagmite', column([(UI(1, 5), SP('packed_ice')), (WL((0, 2), (1, 1)), SP('blue_ice'))]), [count(30)] + ON_FLOOR + [filt(AIR)])
feature('icicle', column([(UI(1, 4), SP('packed_ice'))], 'down'), [count(30)] + ON_CEIL + [filt(AIR)])
feature('crypt_pillar', column([(UI(3, 12), SP('noctis:frost_tiles'))]), [count(3)] + ON_FLOOR + [filt(AIR)])
feature('bone_pile', blob(state('bone_block', axis='y'), 'packed_ice', 'snow_block', 'blue_ice', 'bone_block', 'deepslate'), [count(2)] + ON_FLOOR)
CF['snow_layer'] = simple(SP('snow', layers=1))
feature('snow_cover', patch(SP('snow_block'), G + 'snow_layer', chance=0.5), [count(16)] + ON_FLOOR)

# ---------------------------------------------------------------- Gehena flora (blocks from tools/flora.py)
def LEAF(n):
    return state('noctis:' + n, distance=7, persistent=False, waterlogged=False)


KEEP_GROUND = {'type': 'minecraft:rule_based_state_provider', 'rules': []}  # trees never turn the ground to dirt
SIZE = {'type': 'minecraft:two_layers_feature_size', 'limit': 1, 'lower_size': 0, 'upper_size': 1}


def tree(wood, trunk, foliage, decorators=(), size=SIZE, leaves=None):
    return {'type': 'minecraft:tree', 'config': {
        'below_trunk_provider': KEEP_GROUND, 'decorators': list(decorators), 'foliage_placer': foliage,
        'foliage_provider': {'type': 'minecraft:simple_state_provider', 'state': LEAF(leaves or wood + '_leaves')}, 'ignore_vines': True,
        'minimum_size': size, 'trunk_placer': trunk,
        'trunk_provider': {'type': 'minecraft:simple_state_provider', 'state': state('noctis:' + wood + '_log', axis='y')}}}


def hang(block, prob, empty=1, xz=1, **props):
    """Decorator: a block hung under the canopy (vines, bulbs)."""
    return {'type': 'minecraft:attached_to_leaves', 'block_provider': SP('noctis:' + block, **props), 'directions': ['down'],
            'exclusion_radius_xz': xz, 'exclusion_radius_y': 0, 'probability': prob, 'required_empty_blocks': empty}


def trunk(kind, base, a, b, **extra):
    return {'type': 'minecraft:' + kind, 'base_height': base, 'height_rand_a': a, 'height_rand_b': b, **extra}


SOLID_BELOW = {'type': 'minecraft:solid', 'offset': [0, -1, 0]}


def trees_at(n, base_rarity=None, ground=None):
    """Tree placement: dry land only, on solid ground (or the listed ground blocks)."""
    below = blocks(*ground, offset=[0, -1, 0]) if ground else SOLID_BELOW
    return ([rarity(base_rarity)] if base_rarity else []) + [count(n), SQUARE, {'type': 'minecraft:surface_water_depth_filter', 'max_water_depth': 0},
                                                         hmap('OCEAN_FLOOR'), BIOME, filt(all_of(AIR, below))]


# Thornlands: twisted forking thornwood with flat crimson crowns, blood vines and glowing bulbs underneath.
CF['thornwood'] = tree('thornwood', trunk('forking_trunk_placer', 4, 2, 2), {'type': 'minecraft:acacia_foliage_placer', 'offset': 0, 'radius': 2},
                       [hang('blood_vine', 0.12), hang('thornglow_bulb', 0.025, 2, 3)])
use('thornwood_trees', G + 'thornwood', trees_at(UI(0, 2)))
# Weeping Grove: broad two-trunk mournwoods and lone weepers, both trailing grave moss.
CF['mournwood_giant'] = tree('mournwood', trunk('dark_oak_trunk_placer', 6, 2, 1), {'type': 'minecraft:dark_oak_foliage_placer', 'offset': 0, 'radius': 0},
                             [hang('grave_moss', 0.35)], size={'type': 'minecraft:three_layers_feature_size', 'limit': 1, 'lower_size': 0,
                                                              'middle_size': 1, 'upper_limit': 1, 'upper_size': 2})
CF['mournwood'] = tree('mournwood', trunk('straight_trunk_placer', 5, 2, 1), {'type': 'minecraft:cherry_foliage_placer', 'corner_hole_chance': 0.3,
                       'hanging_leaves_chance': 0.6, 'hanging_leaves_extension_chance': 0.5, 'height': 4, 'offset': 0, 'radius': 3,
                       'wide_bottom_layer_hole_chance': 0.3}, [hang('grave_moss', 0.4)])
use('mournwood_giants', G + 'mournwood_giant', trees_at(UI(1, 3)))
use('mournwood_trees', G + 'mournwood', trees_at(UI(1, 3)))
# Ivory Wastes / Salt of Ashes: petrified bonewood, branched like antlers, with a few ivory tufts.
CF['bonewood'] = tree('bonewood', trunk('cherry_trunk_placer', 5, 2, 0, branch_count={'type': 'minecraft:weighted_list', 'distribution': [
                          {'data': 1, 'weight': 1}, {'data': 2, 'weight': 2}, {'data': 3, 'weight': 1}]},
                          branch_end_offset_from_top={'type': 'minecraft:uniform', 'min_inclusive': -1, 'max_inclusive': 0},
                          branch_horizontal_length={'type': 'minecraft:uniform', 'min_inclusive': 2, 'max_inclusive': 3},
                          branch_start_offset_from_top={'min_inclusive': -4, 'max_inclusive': -2}),
                      {'type': 'minecraft:random_spread_foliage_placer', 'foliage_height': 2, 'leaf_placement_attempts': 10, 'offset': 0, 'radius': 2})
use('bonewood_trees', G + 'bonewood', trees_at(1, 3))
use('bonewood_dead', G + 'bonewood', trees_at(1, 9))
# Mirror Lakes: glasswillows, weeping cherry-shaped crowns, glowing ghostroot strands.
CF['glasswillow'] = tree('glasswillow', trunk('cherry_trunk_placer', 6, 1, 0, branch_count={'type': 'minecraft:weighted_list', 'distribution': [
                             {'data': 2, 'weight': 2}, {'data': 3, 'weight': 1}]},
                             branch_end_offset_from_top={'type': 'minecraft:uniform', 'min_inclusive': -1, 'max_inclusive': 0},
                             branch_horizontal_length={'type': 'minecraft:uniform', 'min_inclusive': 2, 'max_inclusive': 3},
                             branch_start_offset_from_top={'min_inclusive': -4, 'max_inclusive': -3}),
                         {'type': 'minecraft:cherry_foliage_placer', 'corner_hole_chance': 0.25, 'hanging_leaves_chance': 0.75,
                          'hanging_leaves_extension_chance': 0.7, 'height': 4, 'offset': 0, 'radius': 3, 'wide_bottom_layer_hole_chance': 0.2},
                         [hang('ghostroot', 0.22)])
use('glasswillow_trees', G + 'glasswillow', trees_at(UI(0, 2)))
# Ember Fen: charred, bent cinderwood with a ragged crown of ash.
CF['cinderwood'] = tree('cinderwood', trunk('bending_trunk_placer', 5, 2, 0, bend_length={'type': 'minecraft:uniform', 'min_inclusive': 1, 'max_inclusive': 3},
                                            min_height_for_leaves=4),
                        {'type': 'minecraft:random_spread_foliage_placer', 'foliage_height': 2, 'leaf_placement_attempts': 30, 'offset': 0, 'radius': 2})
use('cinderwood_trees', G + 'cinderwood', trees_at(UI(0, 2)))
# Glacier of Sorrow: tall frostpines and giant frostpines on the snow at the glacier edges.
GLACIER_GROUND = ('snow_block', 'grass_block', 'noctis:rimeslate', 'dirt', 'podzol')
CF['frostpine'] = tree('frostpine', trunk('straight_trunk_placer', 8, 4, 2),
                       {'type': 'minecraft:spruce_foliage_placer', 'offset': UI(0, 1), 'radius': UI(2, 3), 'trunk_height': UI(2, 3)},
                       [hang('rime_icicle_vine', 0.1)], size={'type': 'minecraft:two_layers_feature_size', 'limit': 2, 'lower_size': 0, 'upper_size': 2})
CF['frostpine_giant'] = tree('frostpine', trunk('giant_trunk_placer', 14, 2, 10),
                             {'type': 'minecraft:mega_pine_foliage_placer', 'crown_height': UI(11, 15), 'offset': 0, 'radius': 0},
                             [hang('rime_icicle_vine', 0.12)], size={'type': 'minecraft:two_layers_feature_size', 'limit': 1, 'lower_size': 1, 'upper_size': 2})
use('frostpine_trees', G + 'frostpine', trees_at(UI(0, 2), ground=GLACIER_GROUND))
use('frostpine_giants', G + 'frostpine_giant', trees_at(1, 5, ground=GLACIER_GROUND))
# Penitent Dunes: slim dunecypress columns in small groves.
CF['dunecypress'] = tree('dunecypress', trunk('straight_trunk_placer', 7, 3, 1),
                         {'type': 'minecraft:pine_foliage_placer', 'height': UI(5, 7), 'offset': 1, 'radius': 1},
                         size={'type': 'minecraft:two_layers_feature_size', 'limit': 2, 'lower_size': 0, 'upper_size': 1})
use('dunecypress_groves', G + 'dunecypress', [rarity(4), SQUARE, hmap('OCEAN_FLOOR'), BIOME, count(UI(2, 4)), offset(4), hmap('OCEAN_FLOOR'),
                                                  filt(all_of(AIR, blocks('sand', 'noctis:dunesandstone', 'red_sand', offset=[0, -1, 0])))])


def flora(*weighted):
    """Weighted mix of ground plants (noctis ids)."""
    return simple(WP(*[(state('noctis:' + n), w) for n, w in weighted]))


def ground_cluster(n, spread, base_rarity, probe, heightmap='MOTION_BLOCKING_NO_LEAVES'):
    return cluster(n, spread, base_rarity, heightmap, all_of(AIR, {'type': 'minecraft:would_survive', 'state': state('noctis:' + probe)}))


feature('thorn_flora', flora(('thorn_bramble', 2), ('crimson_fern', 3)), ground_cluster(14, 5, None, 'thorn_bramble'))
feature('grove_flora', flora(('mourning_lily', 3), ('gravecap', 2)), ground_cluster(12, 5, None, 'gravecap'))
feature('ivory_flora', flora(('bone_reed', 3), ('pale_thistle', 2)), ground_cluster(10, 6, 2, 'bone_reed'))
feature('shore_flora', flora(('veinkelp_tuft', 1),), ground_cluster(10, 4, 2, 'veinkelp_tuft'))
feature('mirror_flora', flora(('mirror_lotus', 1),), ground_cluster(8, 4, 2, 'mirror_lotus'))
feature('fen_flora', flora(('ember_bloom', 2), ('ash_fern', 3)), ground_cluster(12, 5, None, 'ash_fern'))
feature('spire_flora', flora(('spire_thorn', 1),), ground_cluster(8, 4, 2, 'spire_thorn', 'WORLD_SURFACE_WG'))
feature('glacier_flora', flora(('frost_lichen', 1),), ground_cluster(10, 5, 2, 'frost_lichen'))
feature('salt_flora', flora(('salt_crust_flower', 1),), ground_cluster(8, 5, 2, 'salt_crust_flower'))
feature('dune_flora', flora(('penitent_sage', 3), ('dune_candle', 1)), ground_cluster(8, 6, 3, 'penitent_sage'))


def hanging(block, lo, hi):
    return column([(UI(lo, hi), SP('noctis:' + block))], 'down')


UNDER_LEAVES = [hrange({'absolute': 58}, {'absolute': 200}), scan('up', {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:leaves'}),
                offset(0, -1), BIOME]
feature('grave_moss_curtain', hanging('grave_moss', 2, 6), [count(50), SQUARE] + UNDER_LEAVES)
feature('ghostroot_strands', hanging('ghostroot', 1, 4), [count(24), SQUARE] + UNDER_LEAVES)
feature('blood_vine_ceiling', hanging('blood_vine', 1, 5), [count(30)] + ON_CEIL + [filt(AIR)])
feature('ghostroot_ceiling', hanging('ghostroot', 2, 6), [count(30)] + ON_CEIL + [filt(AIR)])
feature('rime_vine_ceiling', hanging('rime_icicle_vine', 1, 4), [count(24)] + ON_CEIL + [filt(AIR)])
feature('blood_stalactites', simple(SP('noctis:blood_stalactite')), [count(40)] + ON_CEIL + [filt(AIR)])
feature('bone_stalactites', simple(SP('noctis:bone_stalactite')), [count(24)] + ON_CEIL + [filt(AIR)])
feature('ice_stalactites', simple(SP('noctis:ice_stalactite')), [count(40)] + ON_CEIL + [filt(AIR)])
# Spire overhangs: stalactites and void crystals under any ceiling between y 48 and 200.
SPIRE_CEIL = [SQUARE, hrange({'absolute': 48}, {'absolute': 200}), scan('up', {'type': 'minecraft:has_sturdy_face', 'direction': 'down'}),
              offset(0, -1), BIOME, filt(AIR)]
SPIRE_FLOOR = [SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks('obsidian', 'crying_obsidian', 'blackstone', 'noctis:spirestone',
                                                                              'basalt', offset=[0, -1, 0])))]
feature('obsidian_stalactites', simple(SP('noctis:obsidian_stalactite')), [count(60)] + SPIRE_CEIL)


def crystal(n, facing):
    return simple(SP('noctis:' + n, facing=facing, waterlogged=False))


feature('vein_crystals', crystal('vein_crystal', 'up'), [count(24)] + ON_FLOOR + [filt(AIR)])
feature('vein_crystals_hanging', crystal('vein_crystal', 'down'), [count(16)] + ON_CEIL + [filt(AIR)])
feature('pale_crystals', crystal('pale_crystal', 'up'), [count(24)] + ON_FLOOR + [filt(AIR)])
feature('pale_crystals_hanging', crystal('pale_crystal', 'down'), [count(12)] + ON_CEIL + [filt(AIR)])
feature('rime_crystals', crystal('rime_crystal', 'up'), [count(20)] + ON_FLOOR + [filt(AIR)])
feature('rime_crystals_hanging', crystal('rime_crystal', 'down'), [count(14)] + ON_CEIL + [filt(AIR)])
feature('void_crystals', crystal('void_crystal', 'up'), [rarity(2), count(6)] + SPIRE_FLOOR)
feature('void_crystals_hanging', crystal('void_crystal', 'down'), [count(10)] + SPIRE_CEIL)
feature('ember_crystals', crystal('ember_crystal', 'up'), [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(4), offset(4), hmap('WORLD_SURFACE_WG'),
                                                          filt(all_of(AIR, blocks('basalt', 'magma_block', 'noctis:cinderslate', 'blackstone',
                                                                                  'obsidian', 'noctis:spirestone', offset=[0, -1, 0])))])
feature('vein_floor_flora', flora(('veinkelp_tuft', 1),), [count(20)] + ON_FLOOR + [filt(all_of(AIR, {'type': 'minecraft:would_survive', 'state': state('noctis:veinkelp_tuft')}))])
feature('catacomb_lichen', flora(('frost_lichen', 1),), [count(20)] + ON_FLOOR + [filt(all_of(AIR, {'type': 'minecraft:would_survive', 'state': state('noctis:frost_lichen')}))])


def ore(block, size, host=ORE_HOST):
    return {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': size, 'targets': [
        {'state': state('noctis:' + block), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': host[1:]}}]}}


feature('hemolite_ore', ore('hemolite_ore', 6), [count(8), SQUARE, hrange({'absolute': -54}, {'absolute': 64}), BIOME])
feature('hemolite_ore_rich', ore('hemolite_ore', 8), [count(18), SQUARE, hrange({'absolute': -60}, {'absolute': 56}), BIOME])
feature('umbral_quartz_ore', ore('umbral_quartz_ore', 7), [count(14), SQUARE, hrange({'absolute': -60}, {'absolute': 40}), BIOME])
feature('umbral_quartz_spires', ore('umbral_quartz_ore', 5), [count(16), SQUARE, hrange({'absolute': 40}, {'absolute': 180}), BIOME])
feature('veinrock_seams', ore('veinrock', 40), [count(5), SQUARE, hrange({'absolute': -60}, {'absolute': 56}), BIOME])


# Biome lights: sparse glowing blocks, one kind per house.
def lamp(block, n, base_rarity, ground):
    return cluster(n, 3, base_rarity, 'MOTION_BLOCKING_NO_LEAVES', all_of(AIR, blocks(*ground, offset=[0, -1, 0])))


feature('lantern_fungi', simple(SP('noctis:lantern_fungus')), lamp('lantern_fungus', 2, 6, ('grass_block', 'mud', 'podzol', 'noctis:gravemire')))
feature('lantern_fungi_deep', simple(SP('noctis:lantern_fungus')), [count(4)] + ON_FLOOR + [filt(AIR)])
feature('frost_lamps', simple(SP('noctis:frost_lamp_shroom')), lamp('frost_lamp_shroom', 2, 8, ('snow_block', 'noctis:rimeslate', 'packed_ice')))
feature('frost_lamps_deep', simple(SP('noctis:frost_lamp_shroom')), [count(4)] + ON_FLOOR + [filt(AIR)])
feature('spirit_wisps', simple(SP('noctis:spiritwisp_block')), lamp('spiritwisp_block', 1, 7, ('grass_block', 'noctis:mirrorstone', 'noctis:ivorite',
                                                                                              'snow_block', 'pale_moss_block')))
feature('ember_coals', simple(SP('noctis:ember_coal_block')),
        [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(3), offset(3), hmap('WORLD_SURFACE_WG'), offset(0, -1),
         filt(blocks('noctis:cinderslate', 'basalt', 'coarse_dirt', 'mud'))])

for k, v in CF.items():
    put(W / 'configured_feature/gehena' / (k + '.json'), v)
for k, v in PF.items():
    put(W / 'placed_feature/gehena' / (k + '.json'), v)

# Global order per generation step: every biome list is a subsequence, so no feature order cycle.
g = lambda *n: [G + x for x in n]
STEPS = [
    [],  # 0 raw_generation
    ['minecraft:lake_lava_underground', *g('blood_lake', 'ice_lake', 'fen_lava_lake')],
    ['minecraft:amethyst_geode', *g('mirror_geode', 'hollow_geode'), 'minecraft:iceberg_packed', 'minecraft:iceberg_blue',
     *g('blood_reef', 'bone_outcrop', 'calcite_boulder', 'ivorite_boulder', 'fen_magma_disk')],
    ['minecraft:monster_room', 'minecraft:monster_room_deep', 'minecraft:fossil_upper', 'minecraft:fossil_lower', G + 'surface_fossil'],
    ['minecraft:desert_well', 'minecraft:ice_spike', 'minecraft:ice_patch', 'minecraft:blue_ice',
     *g('ruin_pillar', 'amber_pillar', 'obsidian_spike', 'spire_shard', 'bone_rib')],
    [],  # 5 strongholds
    ['minecraft:ore_gravel', 'minecraft:ore_tuff', 'minecraft:ore_andesite_lower', 'minecraft:ore_coal_lower', 'minecraft:ore_iron_middle',
     'minecraft:ore_iron_small', 'minecraft:ore_gold', 'minecraft:ore_redstone', 'minecraft:ore_lapis', 'minecraft:ore_diamond',
     'minecraft:ore_copper', 'minecraft:underwater_magma', 'noctis:royal_garnet_ore', 'noctis:veil_silver_ore', 'noctis:cinder_opal_ore',
     *g('veinrock_seams', 'hemolite_ore', 'hemolite_ore_rich', 'umbral_quartz_ore', 'umbral_quartz_spires')],
    [*g('dripstone_cluster', 'pointed_dripstone', 'crimson_patch', 'wart_ceiling', 'amethyst_patch', 'calcite_spike', 'ice_stalagmite',
        'icicle', 'crypt_pillar', 'snow_cover', 'bone_pile', 'fen_delta', 'fen_basalt_columns',
        'blood_stalactites', 'bone_stalactites', 'ice_stalactites', 'obsidian_stalactites', 'vein_crystals', 'vein_crystals_hanging',
        'pale_crystals', 'pale_crystals_hanging', 'rime_crystals', 'rime_crystals_hanging', 'void_crystals_hanging',
        'blood_vine_ceiling', 'ghostroot_ceiling', 'rime_vine_ceiling', 'vein_floor_flora', 'catacomb_lichen', 'lantern_fungi_deep',
        'frost_lamps_deep')],
    ['minecraft:spring_water', 'minecraft:spring_lava'],
    [*g('blood_growth', 'rose_field'), 'minecraft:patch_berry_common', 'minecraft:patch_dead_bush', 'minecraft:dark_forest_vegetation',
     G + 'mangroves', 'noctis:evershade',
     *g('thornwood_trees', 'mournwood_giants', 'mournwood_trees', 'bonewood_trees', 'bonewood_dead', 'glasswillow_trees', 'cinderwood_trees',
        'frostpine_giants', 'frostpine_trees', 'dunecypress_groves'),
     G + 'pale_trees', 'minecraft:pale_moss_patch', *g('weeping_curtain', 'hanging_moss', 'grave_moss_curtain', 'ghostroot_strands'),
     'minecraft:vines', 'minecraft:patch_waterlily', 'minecraft:brown_mushroom_swamp', 'minecraft:patch_cactus_desert',
     'minecraft:patch_dry_grass_desert',
     *g('thorn_flora', 'grove_flora', 'ivory_flora', 'shore_flora', 'mirror_flora', 'fen_flora', 'spire_flora', 'glacier_flora', 'salt_flora',
        'dune_flora', 'lantern_fungi', 'frost_lamps', 'spirit_wisps', 'ember_coals', 'void_crystals', 'ember_crystals'),
     G + 'soul_fire', 'minecraft:glow_lichen',
     *g('red_mushrooms', 'huge_red_mushrooms', 'heart_blooms', 'ghost_blooms', 'froglights')],
    ['minecraft:freeze_top_layer'],
]
ALL_FEATURES = [f for s in STEPS for f in s]
assert len(ALL_FEATURES) == len(set(ALL_FEATURES)), 'feature listed in two steps'
ORES = ['minecraft:ore_gravel', 'minecraft:ore_tuff', 'minecraft:ore_andesite_lower', 'minecraft:ore_coal_lower', 'minecraft:ore_iron_middle',
        'minecraft:ore_iron_small', 'minecraft:ore_gold', 'minecraft:ore_redstone', 'minecraft:ore_lapis', 'minecraft:ore_diamond', 'minecraft:ore_copper']
BASE = ['minecraft:lake_lava_underground', 'minecraft:amethyst_geode', 'minecraft:monster_room', 'minecraft:monster_room_deep',
        'minecraft:spring_water', 'minecraft:spring_lava', 'minecraft:freeze_top_layer', *ORES]
GEM = {0: 'noctis:royal_garnet_ore', 1: 'noctis:veil_silver_ore', 2: 'noctis:cinder_opal_ore', 3: 'noctis:veil_silver_ore', 4: 'noctis:cinder_opal_ore'}

# ---------------------------------------------------------------- spawners
def mob(t, w, lo, hi):
    return {'type': mc(t), 'maxCount': hi, 'minCount': lo, 'weight': w}


def spawners(monster=(), creature=(), ambient=(('bat', 10, 4, 8),), water_creature=(), water_ambient=(), underground_water=(), axolotls=()):
    return {'ambient': [mob(*m) for m in ambient], 'axolotls': [mob(*m) for m in axolotls], 'creature': [mob(*m) for m in creature],
            'misc': [], 'monster': [mob(*m) for m in monster],
            'underground_water_creature': [mob(*m) for m in underground_water],
            'water_ambient': [mob(*m) for m in water_ambient], 'water_creature': [mob(*m) for m in water_creature]}


GLOW = (('glow_squid', 10, 2, 4),)

# ---------------------------------------------------------------- biomes
def music(s, lo=12000, hi=24000):
    return {'default': {'max_delay': hi, 'min_delay': lo, 'sound': 'minecraft:' + s}}


def nether_ambience(k):
    return {'additions': {'sound': f'minecraft:ambient.{k}.additions', 'tick_chance': 0.0111}, 'loop': f'minecraft:ambient.{k}.loop',
            'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': f'minecraft:ambient.{k}.mood', 'tick_delay': 6000}}


CAVE_MOOD = {'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': 'minecraft:ambient.cave', 'tick_delay': 6000}}


def particles(*ps):
    return [{'particle': {'type': mc(p)}, 'probability': pr} for p, pr in ps]


AMBIENCE = {**{b: 'ambient.gehena' for b in ('thornlands', 'weeping_grove', 'mirror_lakes', 'ivory_wastes', 'salt_of_ashes', 'penitent_dunes')},
            'sanguine_sea': 'ambient.blood_sea', 'glacier_of_sorrow': 'ambient.frost', 'frozen_catacombs': 'ambient.frost',
            'ember_fen': 'ambient.ember', 'obsidian_spires': 'ambient.ember', 'vein_caverns': 'ambient.caverns', 'hollow_deeps': 'ambient.caverns'}
_snd = read(A / 'sounds.json')
assert all(v in _snd for v in AMBIENCE.values()) and 'music.gehena' in _snd, 'missing Gehena sound events'
# Native Gehena monsters (br.noctis.Fiends): the dominant creature of their biomes.
NATIVES = {'thornlands': ['thorn_stalker'], 'weeping_grove': ['mourner'], 'sanguine_sea': ['blood_leech'], 'vein_caverns': ['blood_leech'],
           'ivory_wastes': ['ivory_ghoul'], 'mirror_lakes': ['glass_wraith'], 'hollow_deeps': ['glass_wraith'], 'ember_fen': ['cinder_imp'],
           'obsidian_spires': ['spire_gargoyle'], 'glacier_of_sorrow': ['frost_wight'], 'frozen_catacombs': ['frost_wight'],
           'salt_of_ashes': ['ash_revenant'], 'penitent_dunes': ['dune_flagellant']}
NATIVE_NAMES = {'thorn_stalker': 'Thorn Stalker', 'mourner': 'Mourner', 'blood_leech': 'Blood Leech', 'ivory_ghoul': 'Ivory Ghoul',
                'glass_wraith': 'Glass Wraith', 'cinder_imp': 'Cinder Imp', 'spire_gargoyle': 'Spire Gargoyle', 'frost_wight': 'Frost Wight',
                'ash_revenant': 'Ash Revenant', 'dune_flagellant': 'Dune Flagellant'}
_fiends = (ROOT / 'src/main/java/br/noctis/Fiends.java').read_text(encoding='utf8')
assert all('"' + k + '"' in _fiends for k in NATIVE_NAMES), 'native monster ids out of sync with Fiends.java'
BIOMES = {}
sys.path.insert(0, str(ROOT / 'tools'))
from palette import HOUSES as _HOUSES  # read-only import of the canonical house colours
HOUSE = [_HOUSES[k] for k in ['court_of_thorns', 'pale_dynasty', 'cinder_pact', 'ashen_pack', 'penitent_order']]


def tint(base, target, k):
    a = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(target[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * k) for x, y in zip(a, b))


# How strongly each channel leans to the house colour. Fog carries the house most; sky stays dark.
LEAN = {'sky': 0.18, 'fog': 0.4, 'water': 0.3, 'water_fog': 0.25, 'grass': 0.3, 'foliage': 0.4}
EXACT_WATER = {'sanguine_sea': '#5a0610', 'mirror_lakes': '#9fb7ff'}  # colours fixed by the design brief


def biome_def(id, house, *, temp, downfall, precip, sky, fog, water, water_fog, grass, foliage, feats, mobs,
              carvers=SURF_CARVERS, parts=(), sound=None, track=None, fog_end=None, water_fog_end=None, extra=None, spawn_costs=None):
    dom = HOUSE[house]['dominant']
    sky, fog, water_fog, grass, foliage = (tint(sky, dom, LEAN['sky']), tint(fog, dom, LEAN['fog']), tint(water_fog, dom, LEAN['water_fog']),
                                           tint(grass, dom, LEAN['grass']), tint(foliage, dom, LEAN['foliage']))
    water = EXACT_WATER.get(id) or tint(water, dom, LEAN['water'])
    attrs = {'minecraft:visual/sky_color': sky, 'minecraft:visual/fog_color': fog, 'minecraft:visual/water_fog_color': water_fog}
    if fog_end:
        attrs['minecraft:visual/fog_start_distance'] = 0.0
        attrs['minecraft:visual/fog_end_distance'] = float(fog_end)
    if water_fog_end:
        attrs['minecraft:visual/water_fog_end_distance'] = float(water_fog_end)
    if parts:
        attrs['minecraft:visual/ambient_particles'] = particles(*parts)
    # Gehena's own ambience (assets/noctis/sounds.json): a loop per region; vanilla mood and additions stay underneath.
    amb = dict(sound or CAVE_MOOD)
    amb['loop'] = 'noctis:' + AMBIENCE[id]
    attrs['minecraft:audio/ambient_sounds'] = dict(sorted(amb.items()))
    attrs['minecraft:audio/background_music'] = {'default': {'max_delay': 24000, 'min_delay': 12000, 'sound': 'noctis:music.gehena'}}
    attrs.update(extra or {})
    mobs = dict(mobs)
    vanilla = [dict(m, weight=max(1, m['weight'] // 2)) for m in mobs['monster']]  # natives outnumber the vanilla roster
    mobs['monster'] = [mob('noctis:' + n, 80, 1, 3) for n in NATIVES[id]] + vanilla
    wanted = set(BASE) | set(feats) | {GEM[house]}
    unknown = wanted - set(ALL_FEATURES)
    assert not unknown, (id, unknown)
    b = {
        'attributes': dict(sorted(attrs.items())),
        'carvers': list(carvers),
        'downfall': downfall,
        'effects': {'foliage_color': foliage, 'grass_color': grass, 'water_color': water},
        'features': [[f for f in step if f in wanted] for step in STEPS],
        'has_precipitation': precip,
        'spawn_costs': spawn_costs or {},
        'spawners': mobs,
        'temperature': temp,
    }
    BIOMES[id] = b


SURF_MONSTERS = (('spider', 60, 1, 3), ('zombie', 60, 2, 4), ('skeleton', 60, 2, 4), ('creeper', 40, 1, 2))
biome_def('thornlands', 0, temp=0.7, downfall=0.6, precip=True, sky='#2a0a26', fog='#6e1a3c', water='#6a0a24', water_fog='#2a0410',
          grass='#7a2a3c', foliage='#9e1e3a', parts=[('crimson_spore', 0.012)], sound=nether_ambience('crimson_forest'),
          track='music.nether.crimson_forest',
          feats=[G + 'rose_field', 'minecraft:patch_berry_common', 'minecraft:patch_dead_bush', 'noctis:evershade', G + 'thornwood_trees',
                 G + 'thorn_flora', G + 'hemolite_ore'],
          mobs=spawners(SURF_MONSTERS + (('witch', 8, 1, 1), ('enderman', 10, 1, 2)), creature=(('fox', 8, 2, 3), ('rabbit', 4, 2, 3))))
biome_def('weeping_grove', 0, temp=0.8, downfall=0.9, precip=True, sky='#1a0f1c', fog='#3a2430', water='#3b2a22', water_fog='#1a120c',
          grass='#4a3a2a', foliage='#5a2030', fog_end=72, water_fog_end=32, parts=[('mycelium', 0.03), ('crimson_spore', 0.003)],
          sound=nether_ambience('warped_forest'), track='music.overworld.swamp',
          feats=['noctis:evershade', G + 'mournwood_giants', G + 'mournwood_trees', G + 'grave_moss_curtain', G + 'grove_flora',
                 G + 'lantern_fungi', 'minecraft:patch_waterlily', 'minecraft:brown_mushroom_swamp', G + 'hemolite_ore'],
          mobs=spawners((('bogged', 40, 1, 3), ('witch', 20, 1, 1), ('slime', 50, 1, 3), ('zombie', 50, 2, 4), ('spider', 50, 1, 3),
                         ('drowned', 10, 1, 2)), creature=(('frog', 10, 2, 5),)))
biome_def('sanguine_sea', 0, temp=0.5, downfall=0.5, precip=True, sky='#2a040c', fog='#5a0a16', water='#5a0610', water_fog='#3a0208',
          grass='#6a1a24', foliage='#8a1a2a', water_fog_end=24, parts=[('crimson_spore', 0.004), ('underwater', 0.02)], sound=nether_ambience('crimson_forest'),
          track='music.nether.crimson_forest', carvers=[G + 'cavern', G + 'canyon'],
          feats=[G + 'blood_reef', G + 'blood_growth', 'minecraft:underwater_magma', G + 'shore_flora', G + 'hemolite_ore'],
          mobs=spawners((('drowned', 60, 1, 3), ('guardian', 6, 1, 2), ('zombie', 10, 1, 2), ('skeleton', 10, 1, 2)),
                        water_creature=(('squid', 4, 1, 4),), water_ambient=(('salmon', 10, 1, 5),), underground_water=GLOW))
biome_def('vein_caverns', 0, temp=0.9, downfall=0.5, precip=False, sky='#14030a', fog='#4a0812', water='#6a0814', water_fog='#3a0208',
          grass='#5a1020', foliage='#5a0a1a', water_fog_end=20, parts=[('crimson_spore', 0.02), ('falling_dripstone_lava', 0.003)], sound=nether_ambience('crimson_forest'),
          track='music.overworld.dripstone_caves', carvers=DEEP_CARVERS,
          extra={'minecraft:visual/default_dripstone_particle': {'type': 'minecraft:dripping_dripstone_lava'}},
          feats=[G + 'blood_lake', G + 'dripstone_cluster', G + 'crimson_patch', G + 'wart_ceiling',
                 G + 'red_mushrooms', G + 'huge_red_mushrooms', G + 'heart_blooms', G + 'veinrock_seams', G + 'hemolite_ore_rich',
                 G + 'blood_stalactites', G + 'vein_crystals', G + 'vein_crystals_hanging', G + 'blood_vine_ceiling', G + 'vein_floor_flora'],
          mobs=spawners((('spider', 60, 1, 3), ('cave_spider', 60, 1, 3), ('zombie', 40, 2, 4), ('skeleton', 40, 2, 4),
                         ('creeper', 30, 1, 2), ('slime', 20, 1, 3)), underground_water=GLOW))
biome_def('ivory_wastes', 1, temp=-0.5, downfall=0.5, precip=True, sky='#1c1a34', fog='#8a86a8', water='#6c78b0', water_fog='#2a2a50',
          grass='#a8b0b8', foliage='#c0c8d0', parts=[('white_ash', 0.02), ('snowflake', 0.006)], sound=CAVE_MOOD,
          track='music.overworld.snowy_slopes',
          feats=[G + 'bone_outcrop', 'minecraft:fossil_upper', G + 'surface_fossil', G + 'bone_rib', G + 'ivorite_boulder', 'noctis:evershade',
                 G + 'bonewood_trees', G + 'ivory_flora', G + 'spirit_wisps'],
          mobs=spawners((('stray', 80, 2, 4), ('skeleton', 40, 1, 3), ('zombie', 40, 2, 4), ('spider', 40, 1, 2), ('enderman', 10, 1, 2)),
                        creature=(('rabbit', 8, 2, 3), ('fox', 6, 1, 2))))
biome_def('hollow_deeps', 1, temp=0.5, downfall=0.5, precip=False, sky='#09071a', fog='#1e1a48', water='#3a3a8a', water_fog='#14143a',
          grass='#5a6ab0', foliage='#7a8ac0', parts=[('glow', 0.006)], sound=CAVE_MOOD, track='music.overworld.deep_dark',
          carvers=DEEP_CARVERS,
          feats=[G + 'hollow_geode', G + 'calcite_spike', 'minecraft:glow_lichen', G + 'ghost_blooms', G + 'umbral_quartz_ore',
                 G + 'pale_crystals', G + 'pale_crystals_hanging', G + 'ghostroot_ceiling', G + 'bone_stalactites', G + 'lantern_fungi_deep'],
          mobs=spawners((('spider', 40, 1, 2), ('cave_spider', 40, 1, 3), ('skeleton', 60, 2, 4), ('enderman', 20, 1, 2), ('zombie', 40, 2, 4)),
                        underground_water=GLOW, axolotls=(('axolotl', 10, 2, 4),)))
biome_def('mirror_lakes', 1, temp=0.4, downfall=0.7, precip=True, sky='#2a2c50', fog='#8c96c8', water='#9fb7ff', water_fog='#c8d4ff',
          grass='#8a9a9a', foliage='#a0b0c0', water_fog_end=160, parts=[('end_rod', 0.0015)], sound=CAVE_MOOD,
          track='music.overworld.grove', spawn_costs={'minecraft:enderman': {'charge': 1.0, 'energy_budget': 0.12}},
          feats=[G + 'mirror_geode', G + 'calcite_boulder', G + 'glasswillow_trees', G + 'ghostroot_strands', 'minecraft:pale_moss_patch',
                 'minecraft:patch_waterlily', G + 'mirror_flora', G + 'spirit_wisps'],
          mobs=spawners((('enderman', 50, 1, 4), ('skeleton', 40, 1, 3), ('zombie', 40, 2, 4), ('spider', 30, 1, 2), ('witch', 5, 1, 1)),
                        water_creature=(('squid', 2, 1, 2),)))
biome_def('ember_fen', 2, temp=1.5, downfall=0.0, precip=False, sky='#3c0c14', fog='#6a2a1a', water='#3a1a0a', water_fog='#2a0a00',
          grass='#5a4a2a', foliage='#6a3a1a', fog_end=96, parts=[('ash', 0.03), ('lava', 0.0012)], sound=nether_ambience('basalt_deltas'),
          track='music.nether.basalt_deltas',
          feats=[G + 'fen_lava_lake', G + 'fen_magma_disk', G + 'fen_delta', G + 'fen_basalt_columns', 'minecraft:patch_dead_bush',
                 G + 'cinderwood_trees', G + 'fen_flora', G + 'ember_coals', G + 'ember_crystals'],
          mobs=spawners((('magma_cube', 80, 2, 4), ('blaze', 10, 1, 2), ('slime', 30, 1, 3), ('zombie', 30, 2, 4), ('skeleton', 30, 1, 3)),
                        creature=(('strider', 20, 1, 2),)))
biome_def('obsidian_spires', 2, temp=1.2, downfall=0.0, precip=False, sky='#14081e', fog='#2a1838', water='#2a1a3a', water_fog='#120a1e',
          grass='#3a2a4a', foliage='#4a2a5a', parts=[('falling_obsidian_tear', 0.004), ('flame', 0.0015)], sound=nether_ambience('nether_wastes'),
          track='music.nether.nether_wastes',
          feats=[G + 'obsidian_spike', G + 'spire_shard', G + 'spire_flora', G + 'obsidian_stalactites', G + 'void_crystals',
                 G + 'void_crystals_hanging', G + 'ember_crystals', G + 'umbral_quartz_ore', G + 'umbral_quartz_spires'],
          mobs=spawners((('wither_skeleton', 50, 1, 3), ('blaze', 30, 1, 2), ('enderman', 30, 1, 2), ('skeleton', 40, 1, 3), ('ghast', 4, 1, 1))))
biome_def('glacier_of_sorrow', 3, temp=-0.8, downfall=0.6, precip=True, sky='#1a2a44', fog='#6a8ab0', water='#3a5a9a', water_fog='#102040',
          grass='#80a0b0', foliage='#90b0c0', parts=[('snowflake', 0.03)], sound=CAVE_MOOD, track='music.overworld.frozen_peaks',
          feats=['minecraft:iceberg_packed', 'minecraft:iceberg_blue', 'minecraft:ice_spike', 'minecraft:ice_patch', 'minecraft:blue_ice',
                 G + 'frostpine_giants', G + 'frostpine_trees', G + 'glacier_flora', G + 'frost_lamps'],
          extra={'minecraft:gameplay/snow_golem_melts': False},
          mobs=spawners((('stray', 80, 2, 4), ('zombie', 40, 2, 4), ('skeleton', 30, 1, 3), ('spider', 30, 1, 2)),
                        creature=(('polar_bear', 10, 1, 2), ('goat', 8, 1, 3), ('wolf', 6, 2, 4), ('rabbit', 4, 2, 3), ('fox', 4, 1, 2)),
                        water_creature=(('squid', 2, 1, 2),)))
biome_def('frozen_catacombs', 3, temp=-0.5, downfall=0.5, precip=False, sky='#0a1020', fog='#203048', water='#2a4a7a', water_fog='#0a1a30',
          grass='#6a7a8a', foliage='#7a8a9a', parts=[('snowflake', 0.01), ('ash', 0.006)], sound=CAVE_MOOD, track='music.overworld.frozen_peaks',
          carvers=DEEP_CARVERS,
          feats=[G + 'ice_lake', G + 'ice_stalagmite', G + 'icicle', G + 'crypt_pillar', G + 'snow_cover', G + 'bone_pile', 'minecraft:fossil_lower',
                 G + 'ice_stalactites', G + 'bone_stalactites', G + 'rime_crystals', G + 'rime_crystals_hanging', G + 'rime_vine_ceiling',
                 G + 'frost_lamps_deep', G + 'catacomb_lichen'],
          mobs=spawners((('stray', 80, 2, 4), ('skeleton', 60, 2, 4), ('zombie', 40, 2, 4), ('spider', 30, 1, 2), ('cave_spider', 30, 1, 3)),
                        underground_water=GLOW))
biome_def('salt_of_ashes', 4, temp=2.0, downfall=0.0, precip=False, sky='#2a2228', fog='#7a6e6a', water='#4a4a50', water_fog='#1e1e22',
          grass='#8a8070', foliage='#7a7060', fog_end=128, parts=[('white_ash', 0.06), ('wax_on', 0.0015)], sound=nether_ambience('soul_sand_valley'),
          track='music.nether.soul_sand_valley',
          feats=[G + 'bone_outcrop', 'minecraft:fossil_upper', 'minecraft:fossil_lower', G + 'surface_fossil', G + 'bone_rib',
                 'minecraft:patch_dead_bush', G + 'soul_fire', G + 'bonewood_dead', G + 'salt_flora'],
          mobs=spawners((('husk', 80, 2, 4), ('parched', 40, 1, 3), ('skeleton', 40, 1, 3), ('spider', 20, 1, 2))))
biome_def('penitent_dunes', 4, temp=2.0, downfall=0.0, precip=False, sky='#3a1e14', fog='#a0703a', water='#4a6a80', water_fog='#14202a',
          grass='#b09a50', foliage='#a08a40', parts=[('wax_on', 0.006)], track='music.overworld.desert',
          feats=['minecraft:desert_well', 'minecraft:fossil_upper', G + 'ruin_pillar', G + 'amber_pillar',
                 'minecraft:patch_dead_bush', 'minecraft:patch_dry_grass_desert', G + 'dunecypress_groves', G + 'dune_flora'],
          mobs=spawners((('husk', 80, 2, 4), ('parched', 30, 1, 2), ('spider', 40, 1, 2), ('zombie', 20, 1, 3), ('creeper', 30, 1, 2),
                         ('skeleton', 30, 1, 2)), creature=(('rabbit', 4, 2, 3), ('camel', 1, 1, 1))))

for k, b in BIOMES.items():
    put(W / 'biome' / (k + '.json'), b)
# Every biome must be unique: colours, particle mix, feature list and monster roster.
def _sig(b, what):
    a = b['attributes']
    return {'colours': (a['minecraft:visual/sky_color'], a['minecraft:visual/fog_color'], b['effects']['water_color'], b['effects']['foliage_color']),
            'particles': json.dumps(sorted(x['particle']['type'] for x in a.get('minecraft:visual/ambient_particles', []))),
            'fog': a['minecraft:visual/fog_color'], 'foliage': b['effects']['foliage_color'], 'water': b['effects']['water_color'],
            'features': json.dumps([f for st in b['features'] for f in st if f not in BASE and not f.endswith('_ore')]),
            'monsters': json.dumps(sorted(m['type'] for m in b['spawners']['monster']))}[what]
for what in ['colours', 'fog', 'foliage', 'water', 'particles', 'features', 'monsters']:
    seen = {}
    for k, b in BIOMES.items():
        sg = _sig(b, what)
        assert sg not in seen, f'{k} shares its {what} with {seen[sg]}'
        seen[sg] = k

# ---------------------------------------------------------------- biome placement
# Bands (continentalness is the shifted Gehena value; terrain is ocean below -0.19).
T = [(-1.0, -0.55), (-0.55, -0.2), (-0.2, 0.15), (0.15, 0.45), (0.45, 1.0)]       # frigid cold mild warm hot
H = [(-1.0, -0.25), (-0.25, 0.3), (0.3, 1.0)]                                      # dry mid wet
C = [(-1.2, -0.455), (-0.455, -0.19), (-0.19, 0.03), (0.03, 0.55), (0.55, 1.2)]    # deep ocean, ocean, coast, inland, far inland
E = [(-1.0, -0.3), (-0.3, 0.45), (0.45, 1.0)]                                  # mountainous, rolling, flat
Wr = [(-1.0, -0.05), (-0.05, 0.05), (0.05, 1.0)]                                   # weirdness: valley in the middle


def surface_biome(t, h, c, e, w):
    if c <= 1:
        return 'glacier_of_sorrow' if t == 0 else 'sanguine_sea'
    if w == 1 and c <= 3:  # river valleys and lakes
        return ['glacier_of_sorrow', 'mirror_lakes', 'mirror_lakes', 'weeping_grove', 'ember_fen'][t]
    if e == 0 and (c >= 3 or t >= 3):  # mountain ranges (hot coasts get spires too)
        return ['glacier_of_sorrow', 'glacier_of_sorrow', 'ivory_wastes', 'obsidian_spires', 'obsidian_spires'][t]
    if e == 2 and t in (1, 2) and h >= 1:  # flat, humid lowlands become lake country
        return 'mirror_lakes'
    if e == 2 and t >= 3 and h >= 1:  # hot, flat, humid lowlands are volcanic marsh
        return 'ember_fen'
    return [['glacier_of_sorrow'] * 3,
            ['ivory_wastes', 'ivory_wastes', 'mirror_lakes'],
            ['thornlands', 'thornlands', 'weeping_grove'],
            ['salt_of_ashes', 'thornlands', 'weeping_grove'],
            ['penitent_dunes', 'penitent_dunes', 'ember_fen']][t][h]


def cave_biome(t, h):
    if t <= 1:
        return 'frozen_catacombs'
    return [['vein_caverns', 'hollow_deeps', 'hollow_deeps'],
            ['vein_caverns', 'vein_caverns', 'hollow_deeps'],
            ['vein_caverns', 'vein_caverns', 'hollow_deeps']][t - 2][h]


def merge(cells, axes):
    """Merge adjacent boxes with the same biome along each axis until stable."""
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
cave_cells = merge([(cave_biome(t, h), [T[t], H[h]]) for t, h in itertools.product(range(5), range(3))], 2)


def P(r):
    return r[0] if r[0] == r[1] else [r[0], r[1]]


ORDER = list(BIOMES)
table = []
for b, (t, h, c, e, w) in sorted(surface_cells, key=lambda x: (ORDER.index(x[0]), x[1])):
    table.append({'biome': 'noctis:' + b, 'parameters': {'temperature': P(t), 'humidity': P(h), 'continentalness': P(c), 'erosion': P(e),
                  'weirdness': P(w), 'depth': 0.0, 'offset': 0.0}})
for b, (t, h) in sorted(cave_cells, key=lambda x: (ORDER.index(x[0]), x[1])):
    table.append({'biome': 'noctis:' + b, 'parameters': {'temperature': P(t), 'humidity': P(h), 'continentalness': [-1.2, 1.2],
                  'erosion': [-1.0, 1.0], 'weirdness': [-1.0, 1.0], 'depth': [0.2, 1.1], 'offset': 0.0}})
assert {e['biome'][7:] for e in table} == set(BIOMES), set(BIOMES) - {e['biome'][7:] for e in table}

dim = read(D / 'dimension/gehena.json')
dim['generator'] = {'type': 'minecraft:noise', 'settings': 'noctis:gehena',
                    'biome_source': {'type': 'minecraft:multi_noise', 'biomes': table}}
put(D / 'dimension/gehena.json', dim)
flat = ROOT / 'src/gametest/resources/data/minecraft/worldgen/world_preset/flat.json'
v = read(flat)
v['dimensions']['noctis:gehena'] = dim
put(flat, v)

# ---------------------------------------------------------------- lang (read-modify-write, add keys only)
NAMES = {'thornlands': 'Thornlands', 'weeping_grove': 'Weeping Grove', 'sanguine_sea': 'Sanguine Sea', 'vein_caverns': 'Vein Caverns',
         'ivory_wastes': 'Ivory Wastes', 'hollow_deeps': 'Hollow Deeps', 'mirror_lakes': 'Mirror Lakes', 'ember_fen': 'Ember Fen',
         'obsidian_spires': 'Obsidian Spires', 'glacier_of_sorrow': 'Glacier of Sorrow', 'frozen_catacombs': 'Frozen Catacombs',
         'salt_of_ashes': 'Salt of Ashes', 'penitent_dunes': 'Penitent Dunes'}
for l in ['en_us', 'pt_br']:
    p = A / 'lang' / (l + '.json')
    lang = read(p)
    added = {f'biome.noctis.{k}': n for k, n in NAMES.items() if f'biome.noctis.{k}' not in lang}
    added.update({f'entity.noctis.{k}': n for k, n in NATIVE_NAMES.items() if f'entity.noctis.{k}' not in lang})
    if added:
        lang.update(added)
        p.write_text(json.dumps(lang, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
        WRITTEN.append(p)

# ---------------------------------------------------------------- validation against the vanilla jar
_bsrc = V.src('net/minecraft/world/level/block/Blocks.java')
src_blocks = {n.lower() for n in re.findall(r'public static final Block ([A-Z0-9_]+)\s*=', _bsrc)}
src_particles = set(re.findall(r'register\("([a-z_]+)"', V.src('net/minecraft/core/particles/ParticleTypes.java')))
src_sounds = set(re.findall(r'"((?:ambient|music)[a-z_.]*)"', V.src('net/minecraft/sounds/SoundEvents.java')))
src_entities = set(re.findall(r'register\(\s*"([a-z_]+)"', V.src('net/minecraft/world/entity/EntityType.java')))
noctis_blocks = {p.stem for p in (A / 'blockstates').glob('*.json')}
errors = []


def exists(kind, rid):
    ns_, path = rid.split(':')
    if ns_ == 'minecraft':
        return V.has(kind, path)
    return (RES / 'data' / ns_ / kind / (path + '.json')).exists()


def check_block(n):
    ns_, path = n.split(':')
    ok = path in src_blocks if ns_ == 'minecraft' else path in noctis_blocks
    if not ok:
        errors.append('block ' + n)


def walk(node, ctx=''):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == 'Name' and isinstance(v, str):
                check_block(v)
            elif k == 'noise' and isinstance(v, str):
                if not exists('worldgen/noise', v):
                    errors.append('noise ' + v)
            elif k == 'tag' and isinstance(v, str):
                if not exists('tags/block', v):
                    errors.append('tag ' + v)
            elif k == 'blocks':
                for b in ([v] if isinstance(v, str) else v):
                    check_block(b)
            elif k == 'feature' and isinstance(v, str):
                if not exists('worldgen/configured_feature', v):
                    errors.append('configured_feature ' + v)
            elif k == 'replaceable' and isinstance(v, str) and v.startswith('#'):
                if not exists('tags/block', v[1:]):
                    errors.append('tag ' + v)
            walk(v, ctx)
    elif isinstance(node, list):
        for x in node:
            walk(x, ctx)
    elif ctx == 'df' and isinstance(node, str) and re.fullmatch(r'(minecraft:overworld|noctis:gehena)/[a-z_/]+', node):
        if not exists('worldgen/density_function', node):
            errors.append('density_function ' + node)


walk(ns, 'df')
for v in CF.values():
    walk(v)
for v in PF.values():
    walk(v)
for p in (D / 'tags/block').glob('gehena_*.json'):
    for t in read(p)['values']:
        (exists('tags/block', t[1:]) if t.startswith('#') else check_block(t) or True) or errors.append('tag ' + t)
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
    for cat in b['spawners'].values():
        for m in cat:
            ns_, eid = m['type'].split(':')
            (eid in src_entities if ns_ == 'minecraft' else eid in NATIVE_NAMES) or errors.append('entity ' + m['type'])
for p in (W / 'density_function/gehena').glob('*.json'):
    walk(read(p), 'df')
for c in CARVERS.values():
    walk(c)
if errors:
    sys.exit('Unresolved ids:\n  ' + '\n  '.join(sorted(set(errors))))

# ---------------------------------------------------------------- preview
COLORS = {'sanguine_sea': (110, 8, 24), 'thornlands': (168, 44, 78), 'weeping_grove': (70, 48, 52), 'ivory_wastes': (226, 222, 210),
          'mirror_lakes': (150, 178, 255), 'ember_fen': (230, 96, 26), 'obsidian_spires': (52, 26, 70), 'glacier_of_sorrow': (120, 196, 232),
          'salt_of_ashes': (150, 144, 140), 'penitent_dunes': (222, 186, 92), 'vein_caverns': (150, 20, 40), 'hollow_deeps': (110, 100, 210),
          'frozen_catacombs': (80, 150, 200)}


def preview(path, size=640, blocks_per_px=16, seed=11):
    import numpy as np
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(seed)

    def value_noise(period_blocks):
        cell = period_blocks / blocks_per_px
        n = int(size / cell) + 3
        lat = rng.standard_normal((n, n))
        ox, oy = rng.random(2)
        coords = np.arange(size) / cell + ox
        i0 = np.floor(coords).astype(int)
        f = coords - i0
        f = f * f * (3 - 2 * f)
        a = lat[np.ix_(i0, i0)]
        b = lat[np.ix_(i0 + 1, i0)]
        c_ = lat[np.ix_(i0, i0 + 1)]
        d = lat[np.ix_(i0 + 1, i0 + 1)]
        fx, fy = f[:, None], f[None, :]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c_ * (1 - fx) + d * fx) * fy

    def octaves(first_period, amps, sigma, shift=0.0):
        total = sum(value_noise(first_period / 2 ** i) * a * 0.5 ** i for i, a in enumerate(amps) if a)
        total = (total - total.mean()) / total.std()
        return np.clip(total * sigma + shift, -1.2, 1.2)

    # Periods and octave amplitudes follow the vanilla noise parameters (xz_scale 0.25, continents 0.2).
    temp = octaves(4096, [1.5, 0, 1], 0.43)
    hum = octaves(1024, [1, 1], 0.43)
    cont = octaves(2560, [1, 1, 2, 2, 2, 1, 1, 1, 1], 0.43, -0.12)
    ero = octaves(2048, [1, 1, 0, 1, 1], 0.43)
    weird = octaves(512, [1, 2, 1], 0.5)

    def classify(points, depth):
        best = np.full(points[0].shape, np.inf)
        out = np.zeros(points[0].shape, dtype=int)
        names = list(COLORS)
        for e in table:
            p = e['parameters']
            dist = np.zeros_like(best)
            for key, val in zip(['temperature', 'humidity', 'continentalness', 'erosion', 'weirdness'], points):
                r = p[key] if isinstance(p[key], list) else [p[key], p[key]]
                dist += np.maximum(0, np.maximum(r[0] - val, val - r[1])) ** 2
            r = p['depth'] if isinstance(p['depth'], list) else [p['depth'], p['depth']]
            dist += max(0, r[0] - depth, depth - r[1]) ** 2
            better = dist < best
            best = np.where(better, dist, best)
            out = np.where(better, names.index(e['biome'][7:]), out)
        return out, names

    pts = [temp, hum, cont, ero, weird]
    surf, names = classify(pts, 0.0)
    deep, _ = classify(pts, 0.5)
    pal = np.array([COLORS[n] for n in names], dtype=np.uint8)
    legend_h = 150
    img = Image.new('RGB', (size * 2 + 30, size + legend_h + 40), (16, 10, 20))
    img.paste(Image.fromarray(pal[surf].transpose(1, 0, 2)), (10, 30))
    img.paste(Image.fromarray(pal[deep].transpose(1, 0, 2)), (size + 20, 30))
    dr = ImageDraw.Draw(img)
    km = size * blocks_per_px
    dr.text((10, 10), f'Gehena surface (depth 0), {km}x{km} blocks, value-noise approximation', fill=(230, 220, 230))
    dr.text((size + 20, 10), 'Underground (depth 0.5)', fill=(230, 220, 230))
    counts = {n: 0 for n in names}
    for arr in (surf,):
        for i, n in enumerate(names):
            counts[n] = float((arr == i).mean())
    dcounts = {n: float((deep == i).mean()) for i, n in enumerate(names)}
    for i, n in enumerate(names):
        x = 10 + (i % 4) * 320
        y0 = size + 45 + (i // 4) * 26
        dr.rectangle((x, y0, x + 16, y0 + 16), fill=COLORS[n], outline=(255, 255, 255))
        share = counts[n] if n not in ('vein_caverns', 'hollow_deeps', 'frozen_catacombs') else dcounts[n]
        dr.text((x + 22, y0 + 3), f'{NAMES[n]}  {share * 100:.1f}%', fill=(230, 220, 230))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return counts, dcounts


counts, dcounts = preview(ROOT / 'docs/gallery/gehena-biomes-0.3.png')
print(f'{len(WRITTEN)} files written; {len(table)} biome entries ({len(surface_cells)} surface, {len(cave_cells)} cave); '
      f'{len(CF)} configured / {len(PF)} placed features; {len(CARVERS)} carvers.')
print('surface share: ' + ', '.join(f'{k} {v * 100:.1f}%' for k, v in sorted(counts.items(), key=lambda x: -x[1]) if v))
print('underground share: ' + ', '.join(f'{k} {v * 100:.1f}%' for k, v in sorted(dcounts.items(), key=lambda x: -x[1]) if v))
