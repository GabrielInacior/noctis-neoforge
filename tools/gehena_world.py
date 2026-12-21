"""Gehena world generation: noise settings, density functions, carvers, features, 15 biomes,
multi_noise biome table, GameTest preset entry, biome names and a top-down biome preview.

Run from the repository root:  python tools/gehena_world.py   (after tools/flora.py and tools/gehena_ground.py)
Writes only data/asset JSON (and docs/gallery/gehena-biomes-0.3.png). Idempotent.
Gehena carries no vanilla terrain: every block state written here is a Noctis block (blood is the only liquid;
there is no water at all, br.noctis.Blood), except air, lava (converted to hellfire at chunk load), bedrock and fire. The script fails if any other vanilla block or
any vanilla configured/placed feature reaches a Gehena biome. If the patched Minecraft jar exists under
build/moddev/artifacts, every referenced vanilla id (features, carvers, noises, density functions,
particles, sounds, entities, tags) is checked.
"""
from pathlib import Path
import json, re, sys, zipfile, itertools

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
D = RES / 'data/noctis'
W = D / 'worldgen'
A = RES / 'assets/noctis'
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.2.130-merged.jar'
G = 'noctis:gehena/'
WRITTEN = []
# The only vanilla block states allowed in Gehena terrain and features.
VANILLA_OK = {'air', 'cave_air', 'lava', 'bedrock', 'fire', 'soul_fire'}


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf8')
    WRITTEN.append(p)


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def mc(n):
    """Block ids default to the noctis namespace; the few allowed vanilla states keep minecraft."""
    return n if ':' in n else ('minecraft:' + n if n in VANILLA_OK else 'noctis:' + n)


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
#  * continents: lower frequency (bigger landmasses and seas) and shifted so oceans cover ~21% (was ~44% with a
#    -0.12 shift: with the sea, the Charnel Fields and the Thornlands the map was two thirds red; tools/gehena_census.py)
#  * jaggedness x1.7: sharper, taller peaks
#  * factor x0.85: the 3D noise gets more say, so cliffs and overhangs are more common
OW = re.compile(r'minecraft:overworld/(?!caves/)')
CONTINENT_SHIFT = 0.10   # ocean (continentalness < -0.19) covers 21% of the map
TEMPERATURE_SCALE = 0.8  # noise units per block; the Overworld's 0.25 gives temperature bands 4000 blocks wide
for name in ['continents', 'erosion', 'ridges', 'ridges_folded', 'offset', 'factor', 'jaggedness',
             'depth', 'sloped_cheese', 'base_3d_noise']:
    v = json.loads(OW.sub(G, json.dumps(V.json(f'worldgen/density_function/overworld/{name}.json'))))
    if name == 'continents':
        inner = v['argument']
        inner['xz_scale'] = 0.2
        v = {'type': 'minecraft:flat_cache', 'argument': {'type': 'minecraft:add', 'argument1': CONTINENT_SHIFT, 'argument2': inner}}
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
    return {'type': 'minecraft:noise_threshold', 'max_threshold': hi, 'min_threshold': lo, 'noise': 'minecraft:' + n}


def NOT(c):
    return {'type': 'minecraft:not', 'invert': c}


STEEP = {'type': 'minecraft:steep'}
FLOOR = sdepth()
UNDER = sdepth(add=True)
CEIL = sdepth(surface='ceiling')
DRY = water()
PILLAR = lambda n: B(n, axis='y')


def pools(lo, hi, threshold, fluid):
    """Swamp-style pools: the floor block between lo and hi becomes fluid where surface_swamp > threshold."""
    return AND(yabove(lo), NOT(yabove(hi)), noise('surface_swamp', threshold), fluid)


surface = [
    cond(biome('sanguine_sea'), seq(
        cond(CEIL, B('bloodcoral_rock')),
        cond(FLOOR, seq(
            cond(noise('surface', 0.55), B('ember_magma')),
            cond(noise('surface', -0.3, 0.0), B('bloodcoral_rock')),
            cond(noise('surface_secondary', 0.45), B('blood_mud')),
            B('blood_sand'))),
        cond(UNDER, seq(cond(noise('surface', -0.3, 0.0), B('bloodcoral_rock')), B('blood_sand'))))),
    cond(biome('thornlands'), seq(
        cond(FLOOR, seq(
            cond(STEEP, B('rosestone')),
            cond(DRY, seq(
                cond(noise('surface', 0.82), B('rosestone')),
                cond(noise('surface', 0.62), B('rose_loam')),
                cond(noise('surface', -0.95, -0.7), B('blood_sand')),
                B('thorn_sod'))),
            B('blood_mud'))),
        cond(UNDER, B('rose_loam')))),
    cond(biome('charnel_fields'), seq(
        cond(FLOOR, seq(
            cond(STEEP, PILLAR('bone_mass')),
            cond(DRY, seq(
                cond(noise('surface', 0.62), B('flesh_block')),
                cond(noise('surface', 0.48, 0.62), B('veined_flesh')),
                cond(noise('surface', -1.0, -0.62), B('bone_sand')),
                cond(noise('surface_secondary', 0.62), PILLAR('bone_mass')),
                cond(noise('surface_secondary', -0.15, 0.12), B('charnel_loam')),
                B('gore_sod'))),
            B('blood_mud'))),
        cond(UNDER, seq(cond(noise('surface', 0.48), B('flesh_block')), B('charnel_loam'))))),
    cond(biome('weeping_grove'), seq(
        cond(FLOOR, seq(
            pools(60, 63, 0.0, B('blood', level=0)),
            cond(STEEP, B('gravemire')),
            cond(DRY, seq(
                cond(noise('surface', -1.0, -0.88), B('gravemire')),
                cond(noise('surface', 0.35), B('blood_mud')),
                cond(noise('surface', -0.9, -0.5), B('grave_loam')),
                cond(noise('surface_secondary', -0.4, -0.05), B('gravemoss_sod')),
                B('crimson_moss'))),
            B('blood_mud'))),
        cond(UNDER, seq(cond(noise('surface', 0.3), B('blood_mud')), B('grave_loam'))))),
    cond(biome('ivory_wastes'), seq(   # a bone desert, soaked and clotted with blood
        cond(FLOOR, seq(
            cond(DRY, seq(
                cond(STEEP, B('stained_ivorite')),
                cond(noise('surface', 0.72), B('stained_ivorite')),
                cond(noise('surface', -1.0, -0.8), PILLAR('bone_mass')),
                cond(noise('surface_secondary', 0.1), B('blood_sand')),
                cond(noise('surface_secondary', -0.2, 0.1), B('stained_bone_sand')),
                cond(noise('powder_snow', 0.3, 0.62), B('veined_flesh')),
                cond(noise('surface_secondary', -0.45, -0.3), B('rust_sand')),
                B('stained_bone_sand'))),
            B('stained_ivorite'))),
        cond(UNDER, B('charnel_loam')))),
    cond(biome('mirror_lakes'), seq(
        cond(FLOOR, seq(
            pools(59, 63, -0.1, B('blood', level=0)),
            cond(DRY, seq(   # black glass shores and crimson moss around lakes that mirror a red sky
                cond(NOT(yabove(66)), B('polished_nightstone')),
                cond(STEEP, B('veinrock')),
                cond(noise('surface', 0.55), B('nightstone')),
                cond(noise('surface_secondary', 0.5), B('blood_mud')),
                cond(noise('surface', -0.9, -0.55), B('veined_flesh')),
                B('crimson_moss'))),
            cond(noise('surface', 0.45), B('nightstone')),
            cond(noise('surface', -1.0, -0.45), B('blood_mud')),
            B('polished_nightstone'))),
        cond(UNDER, seq(cond(NOT(yabove(66)), B('nightstone')), B('blood_mud'))))),
    cond(biome('ember_fen'), seq(
        cond(FLOOR, seq(
            pools(61, 63, 0.15, B('lava', level=0)),
            cond(DRY, seq(
                cond(noise('surface', 0.55), B('ember_magma')),
                cond(noise('surface', 0.25, 0.55), PILLAR('ashen_basalt')),
                cond(noise('surface', -0.15, 0.05), B('cinderslate')),
                cond(noise('surface', -1.0, -0.55), B('ember_gravel')),
                B('cinder_sod'))),
            cond(noise('surface', 0.0), B('ember_magma')),
            B('char_loam'))),
        cond(UNDER, seq(cond(noise('surface', 0.25), PILLAR('ashen_basalt')), B('char_loam'))))),
    cond(biome('obsidian_spires'), cond(FLOOR, seq(
        cond(noise('surface', 0.6), B('weeping_gloomglass')),
        cond(noise('surface', 0.1, 0.6), B('nightstone')),
        cond(noise('surface', -0.4, 0.1), PILLAR('ashen_basalt')),
        cond(noise('surface', -0.7, -0.4), B('spirestone')),
        B('gloomglass')))),
    cond(biome('glacier_of_sorrow'), seq(
        cond(FLOOR, seq(
            cond(DRY, seq(   # a frozen blood sea: plates of red ice, veins in the drifts, thawed clots
                cond(noise('packed_ice', 0.0, 0.2), B('frozen_blood')),
                cond(noise('ice', 0.0, 0.03), B('veined_flesh')),
                cond(STEEP, B('frozen_blood')),
                cond(noise('surface_secondary', 0.6), B('blood_mud')),
                cond(noise('surface_secondary', -0.7, -0.45), B('frozen_blood')),
                B('bloodrime'))),
            cond(noise('surface', 0.3), B('frozen_blood')),
            B('frozen_blood'))),
        cond(UNDER, B('bloodrime')),
        cond(sdepth(offset=6, add=True, rng=14), seq(cond(noise('ice', -0.04, 0.04), B('veined_flesh')), B('frozen_blood'))))),
    cond(biome('salt_of_ashes'), seq(
        cond(CEIL, B('rust_sandstone')),
        cond(FLOOR, seq(
            cond(DRY, seq(   # dried blood flats: clotted crust, ash, bone dust, and only a little salt left in the cracks
                cond(noise('surface', 0.55), B('char_loam')),
                cond(noise('surface', -1.0, -0.6), B('stained_bone_sand')),
                cond(noise('surface_secondary', 0.6), B('rust_sand')),
                cond(noise('surface_secondary', -0.6, -0.4), B('charnel_loam')),
                B('blood_sand'))),
            B('blood_sand'))),
        cond(UNDER, seq(cond(noise('surface', 0.35), B('char_loam')), B('rust_sandstone'))))),
    cond(biome('penitent_dunes'), seq(
        cond(CEIL, B('rust_sandstone')),
        cond(FLOOR, seq(cond(DRY, seq(cond(noise('surface', 0.7), B('rust_sandstone')), cond(noise('surface_secondary', 0.55), B('blood_sand')),
                                       cond(noise('surface_secondary', -0.65, -0.5), B('stained_bone_sand')), B('rust_sand'))), B('rust_sand'))),
        cond(UNDER, B('rust_sand')),
        cond(sdepth(add=True, rng=30), B('rust_sandstone')))),
]

underground = [
    cond(biome('vein_caverns'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.3), B('blood_mud')),
            cond(noise('surface', -0.2, 0.3), B('veinrock')),
            cond(noise('surface', -0.55, -0.2), B('rosestone')),
            B('bloodcoral_rock'))),
        cond(CEIL, seq(cond(noise('surface', 0.3), B('veined_flesh')), cond(noise('surface', -0.3, 0.3), B('veinrock')),
                       B('bloodcoral_rock'))))),
    cond(biome('flesh_maw'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.4), B('veined_flesh')),
            cond(noise('surface', -0.1, 0.4), B('flesh_block')),
            cond(noise('surface', -0.5, -0.1), B('blood_mud')),
            PILLAR('bone_mass'))),
        cond(CEIL, seq(cond(noise('surface', 0.45), B('pustule_block')), cond(noise('surface', 0.1, 0.45), B('veined_flesh')),
                       cond(noise('surface', -0.35, 0.1), B('flesh_block')), PILLAR('sinew_block'))))),
    cond(biome('hollow_deeps'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.55), B('pale_crystal_block')),
            cond(noise('surface', 0.1, 0.55), B('ivorite')),
            B('hollowstone'))),
        cond(CEIL, seq(cond(noise('surface', 0.4), B('ivorite')), B('hollowstone'))))),
    cond(biome('frozen_catacombs'), seq(
        cond(FLOOR, seq(
            cond(noise('surface', 0.45), B('wailing_ice')),
            cond(noise('surface', 0.0, 0.45), B('frozen_blood')),
            cond(noise('surface', -0.5, 0.0), B('bloodrime')),
            PILLAR('bone_mass'))),
        cond(CEIL, seq(cond(noise('surface', 0.2), B('frozen_blood')), B('catacomb_slate'))))),
]

# Every biome is carved from its own stone: the cave biomes through their whole volume, the surface
# biomes down to y 0 (where abyssal slate takes over through a short gradient, as deepslate does in the
# overworld). Veinrock glows, so the Vein Caverns keep abyssal slate in the mass and get veinrock as
# floor/ceiling skin and as seams. The Maw is flesh through and through; the Charnel Fields lie on a
# mass grave of abyssal slate laced with bone and flesh seams (features 'bone_seams', 'flesh_seams').
BIOME_STONE = {'thornlands': 'rosestone', 'weeping_grove': 'gravemire', 'sanguine_sea': 'bloodcoral_rock',
               'ivory_wastes': 'ivorite', 'mirror_lakes': 'nightstone', 'ember_fen': 'cinderslate', 'obsidian_spires': 'spirestone',
               'glacier_of_sorrow': 'rimeslate', 'salt_of_ashes': 'saltstone', 'penitent_dunes': 'rust_sandstone',
               'charnel_fields': 'abyssal_slate', 'vein_caverns': 'veinrock', 'flesh_maw': 'flesh_block', 'hollow_deeps': 'hollowstone',
               'frozen_catacombs': 'catacomb_slate'}
CAVE_BIOMES = ('vein_caverns', 'flesh_maw', 'hollow_deeps', 'frozen_catacombs')
DEEP_GRADIENT = {'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'absolute': 8}, 'random_name': 'noctis:gehena_deepslate',
                 'true_at_and_below': {'absolute': 0}}
SLATE = B('abyssal_slate', axis='y')
bulk = [cond(biome(b), B(BIOME_STONE[b])) for b in ('flesh_maw', 'hollow_deeps', 'frozen_catacombs')]
bulk.append(cond(NOT(DEEP_GRADIENT), seq(*[cond(biome(b), SLATE if st == 'abyssal_slate' else B(st)) for b, st in BIOME_STONE.items()
                                            if b not in CAVE_BIOMES])))

# Obsidian Spires: the whole rock mass above y=48 is banded like badlands, in gloomglass and ash.
BAND = ['spirestone', 'nightstone', 'gloomglass', 'ashen_basalt', 'spirestone', 'polished_nightstone', 'gloomglass',
        'weeping_gloomglass', 'spirestone', 'smooth_ashen_basalt', 'gloomglass', 'nightstone', 'gilded_nightstone',
        'ashen_basalt', 'gloomglass', 'spirestone', 'abyssal_slate', 'gloomglass']
bands, y, i = [], 320, 0
while y > 48:
    h = [1, 2, 3, 1, 4, 2, 1, 3][i % 8]
    y -= h
    n = BAND[(i * 7) % len(BAND)]
    bands.append(cond(yabove(y), PILLAR(n) if n in ('ashen_basalt', 'abyssal_slate') else B(n)))
    i += 1
spires = cond(biome('obsidian_spires'), cond(yabove(48), seq(*bands)))

surface_rule = seq(
    cond({'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'above_bottom': 5}, 'random_name': 'minecraft:bedrock_floor',
          'true_at_and_below': {'above_bottom': 0}}, B('bedrock')),
    cond({'type': 'minecraft:above_preliminary_surface'}, seq(*surface)),
    *underground,
    spires,
    cond({'type': 'minecraft:vertical_gradient', 'false_at_and_above': {'absolute': -36}, 'random_name': 'noctis:gehena_blackstone',
          'true_at_and_below': {'absolute': -56}}, PILLAR('ashen_basalt')),
    *bulk,
)

ns = V.json('worldgen/noise_settings/overworld.json')
ns = json.loads(OW.sub(G, json.dumps(ns)))
ns['default_block'] = state('abyssal_slate', axis='y')
ns['default_fluid'] = state('blood', level=0)  # aquifers and the sea fill with blood (br.noctis.Blood); Gehena has no water
ns['sea_level'] = 63
ns['aquifers_enabled'] = True
ns['ore_veins_enabled'] = False
from surface_balance import balance  # noqa: E402  (long strata sequences become trees, docs/PERFORMANCE.md)
ns['surface_rule'] = balance(surface_rule)
# Climate scale. Temperature has its first octave at -10, which at the Overworld's 0.25 means a wavelength of 4096 blocks:
# one temperature band (and so two or three biomes) fills the whole neighbourhood of the spawn. Doubling the scale gives
# bands of about 1000 blocks. Humidity is already at 512 to 1024 blocks; it keeps the Overworld scale.
ns['noise_router']['temperature']['xz_scale'] = TEMPERATURE_SCALE
put(W / 'noise_settings/gehena.json', ns)

# ---------------------------------------------------------------- block tags
GROUND = sorted(set(BIOME_STONE.values()) | {
    'thorn_sod', 'rose_loam', 'gravemoss_sod', 'grave_loam', 'pale_sod', 'pale_loam', 'glimmer_sod', 'silver_loam', 'cinder_sod', 'char_loam',
    'gore_sod', 'charnel_loam', 'blood_sand', 'bone_sand', 'ash_sand', 'salt_sand', 'dune_sand', 'ember_gravel', 'rime_snow_block',
    'bloodrime', 'frozen_blood', 'stained_bone_sand', 'rust_sand', 'crimson_moss', 'rust_sandstone', 'stained_ivorite', 'dunesandstone', 'mirrorstone',
    'sorrow_ice', 'packed_sorrow_ice', 'wailing_ice', 'abyssal_slate', 'cobbled_abyssal_slate', 'gloomglass', 'weeping_gloomglass',
    'ashen_basalt', 'polished_ashen_basalt', 'smooth_ashen_basalt', 'nightstone', 'polished_nightstone', 'gilded_nightstone',
    'ember_magma', 'blood_mud', 'pale_crystal_block', 'flesh_block', 'veined_flesh', 'pustule_block', 'sinew_block', 'bone_mass',
    'marrow_block', 'hemolite_ore', 'umbral_quartz_ore', 'abyssal_coal_ore', 'abyssal_iron_ore', 'abyssal_gold_ore', 'abyssal_diamond_ore',
    'gehenite_ore', 'iolite_ore', 'saltpetre_ore', 'royal_garnet_ore', 'veil_silver_ore', 'cinder_opal_ore'})
STONES = sorted(set(BIOME_STONE.values()) - {'flesh_block'} | {'abyssal_slate', 'nightstone', 'ashen_basalt', 'gloomglass'})
CARVE = '#noctis:gehena_carver_replaceables'
put(D / 'tags/block/gehena_carver_replaceables.json', {'replace': False, 'values': [mc(x) for x in GROUND]})
CAVE_GROUND = '#noctis:gehena_cave_ground'
put(D / 'tags/block/gehena_cave_ground.json', {'replace': False, 'values': [mc(x) for x in GROUND]})
# Ores (abyssal, gem and Gehena) form inside every Gehena stone; springs leak from the same rock.
ORE_HOST = '#noctis:gehena_ore_replaceables'
# The flesh maw is about a quarter of the underground and its rock is flesh_block: it hosts ore like every other Gehena rock (a first probe without it found 5 to 10 times less coal and iron under the maw).
put(D / 'tags/block/gehena_ore_replaceables.json', {'replace': False, 'values': [mc(x) for x in sorted(STONES + ['flesh_block'])]})
# Single-rock hosts for the ores whose texture is drawn on that rock (tools/ores.py).
for _tag, _rock in (('gehena_slate_ore_replaceables', 'abyssal_slate'), ('gehena_rime_ore_replaceables', 'rimeslate'),
                    ('gehena_salt_ore_replaceables', 'saltstone')):
    put(D / 'tags/block' / (_tag + '.json'), {'replace': False, 'values': [mc(_rock)]})
put(D / 'tags/block/gehena_stone.json', {'replace': False, 'values': [mc(x) for x in STONES + ['rime_snow_block', 'packed_sorrow_ice', 'bloodrime', 'frozen_blood']]})
_dor = RES / 'data/minecraft/tags/block/deepslate_ore_replaceables.json'
_v = read(_dor) if _dor.exists() else {'replace': False, 'values': []}
_v['values'] = list(dict.fromkeys(_v['values'] + [mc(x) for x in STONES]))
put(_dor, _v)
# Polar bears may spawn on the glacier's snow and ice (vanilla only allows this in frozen oceans).
put(RES / 'data/minecraft/tags/worldgen/biome/polar_bears_spawn_on_alternate_blocks.json',
    {'replace': False, 'values': ['noctis:glacier_of_sorrow']})
_pb = RES / 'data/minecraft/tags/block/polar_bears_spawnable_on_alternate.json'
_v = read(_pb) if _pb.exists() else {'replace': False, 'values': []}
_v['values'] = [x for x in dict.fromkeys(_v['values'] + ['noctis:rime_snow_block', 'noctis:packed_sorrow_ice']) if not x.startswith('minecraft:')]
put(_pb, _v)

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


# Cave biomes get wider halls (grotto, cathedral) so their crystal fields, curtains and pillars have room.
CARVERS = {
    'cavern': cave(0.2, {'above_bottom': 8}, {'absolute': 96}, (1.3, 2.6), (1.0, 1.8), (0.4, 1.1)),
    'grotto': cave(0.08, {'above_bottom': 10}, {'absolute': 8}, (2.6, 4.2), (1.6, 2.6), (0.6, 1.2), (-0.9, -0.2)),
    'cathedral': cave(0.035, {'absolute': -40}, {'absolute': 24}, (4.0, 6.0), (2.4, 3.4), (0.7, 1.1), (-0.95, -0.5)),
    'canyon': canyon(0.03, {'absolute': 10}, {'absolute': 72}, 4.0, 9.0, (0.9, 1.4)),
    'rift': canyon(0.012, {'absolute': -40}, {'absolute': 20}, 6.0, 12.0, (1.1, 1.8)),
}
for k, v in CARVERS.items():
    put(W / 'configured_carver/gehena' / (k + '.json'), v)
SURF_CARVERS = [G + 'cavern', G + 'canyon']
DEEP_CARVERS = [G + 'cavern', G + 'grotto', G + 'cathedral', G + 'canyon', G + 'rift']

# ---------------------------------------------------------------- features
AIR = {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:air'}
WATERP = {'type': 'minecraft:matching_fluids', 'fluids': 'noctis:blood'}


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


def disk(provider, radius, half, *targets):
    return {'type': 'minecraft:disk', 'config': {'half_height': half, 'radius': UI(*radius), 'state_provider': provider,
                                                 'target': blocks(*targets)}}


def patch(ground, veg, surface='floor', chance=0.5, radius=(3, 6), depth=1):
    return {'type': 'minecraft:vegetation_patch', 'config': {
        'depth': depth, 'extra_bottom_block_chance': 0.0, 'extra_edge_column_chance': 0.3, 'ground_state': ground,
        'replaceable': CAVE_GROUND, 'surface': surface, 'vegetation_chance': chance,
        'vegetation_feature': {'feature': veg, 'placement': []}, 'vertical_range': 5, 'xz_radius': UI(*radius)}}


def wonder(name):
    return {'type': 'noctis:' + name, 'config': {}}


count = lambda n: {'type': 'minecraft:count', 'count': n}
rarity = lambda n: {'type': 'minecraft:rarity_filter', 'chance': n}
SQUARE = {'type': 'minecraft:in_square'}
BIOME = {'type': 'minecraft:biome'}
hmap = lambda t: {'type': 'minecraft:heightmap', 'heightmap': t}
filt = lambda p: {'type': 'minecraft:block_predicate_filter', 'predicate': p}
survive = lambda s: filt({'type': 'minecraft:would_survive', 'state': s})
DRY_LAND = {'type': 'minecraft:surface_water_depth_filter', 'max_water_depth': 0}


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
UNDERGROUND = [{'type': 'minecraft:environment_scan', 'direction_of_search': 'down', 'max_steps': 32,
                'target_condition': all_of({'type': 'minecraft:not', 'predicate': AIR}, {'type': 'minecraft:inside_world_bounds', 'offset': [0, -5, 0]})},
               {'type': 'minecraft:surface_relative_threshold_filter', 'heightmap': 'OCEAN_FLOOR_WG', 'max_inclusive': -5}, BIOME]


def cluster(n, spread, base_rarity=None, heightmap='WORLD_SURFACE_WG', extra=None):
    """Patch placement: pick a spot, then scatter n tries around it, each snapped to the surface."""
    p = ([rarity(base_rarity)] if base_rarity else []) + [SQUARE, hmap(heightmap), BIOME, count(n), offset(spread), hmap(heightmap)]
    return p + [filt(extra or AIR)]


def on_surface(base_rarity=None, n=1):
    """Placement for a landmark: one try per chunk (or 1 in base_rarity chunks), on dry land."""
    return ([rarity(base_rarity)] if base_rarity else []) + [count(n), SQUARE, DRY_LAND, hmap('WORLD_SURFACE_WG'), BIOME]


CF, PF = {}, {}
configured_ref = {}


def feature(name, configured, placement):
    if configured is not None:
        CF[name] = configured
    # Surface features (anything placed by a heightmap) keep clear of chunks a structure touches,
    # so trees, spires and wonders never grow through the cities.
    # Cave decoration (lakes, pillars, spikes, crystal fields, geodes, springs) is not placed by a heightmap but cuts and fills just as much:
    # it too keeps clear of structure chunks. Ores and seams only replace rock and stay.
    ore_like = any(w in name for w in ('ore', 'seams', 'veins'))
    if (any(isinstance(m, dict) and m.get('type') == 'minecraft:heightmap' for m in placement) or not ore_like) \
            and not any(isinstance(m, dict) and m.get('type') == 'noctis:outside_structure' for m in placement):
        placement = [{'type': 'noctis:outside_structure'}] + list(placement)
    PF[name] = {'feature': (G + name) if configured is not None else configured_ref[name], 'placement': placement}


def use(name, cf, placement):
    """A second placement of an existing Gehena configured feature."""
    assert cf.startswith(G), cf
    configured_ref[name] = cf
    feature(name, None, placement)


def floor_probe(n):
    return all_of(AIR, {'type': 'minecraft:would_survive', 'state': state(n)})


# --- Wonders (br.noctis.Wonders): giant landmarks, each choosing its materials from the biome
for w in ('ribcage', 'floating_isle', 'crystal_spire', 'blood_fall', 'colossus_tree', 'lumen_cap', 'ice_column', 'thorn_arch',
          'rime_spike', 'flesh_pillar', 'fallen_bone', 'gothic_arch', 'gallows', 'dead_tree', 'blood_vein', 'skull_heap'):
    CF['wonder_' + w] = wonder(w)
use('ribcages', G + 'wonder_ribcage', on_surface(5))
use('ribcages_rare', G + 'wonder_ribcage', on_surface(18))
use('fallen_bones', G + 'wonder_fallen_bone', on_surface(4))
use('fallen_bones_rare', G + 'wonder_fallen_bone', on_surface(12))
use('floating_isles', G + 'wonder_floating_isle', on_surface(22))
use('crystal_spires', G + 'wonder_crystal_spire', on_surface(12))
use('blood_falls', G + 'wonder_blood_fall', on_surface(10))
use('colossus_trees', G + 'wonder_colossus_tree', on_surface(9))
use('colossus_trees_rare', G + 'wonder_colossus_tree', on_surface(24))
use('thorn_arches', G + 'wonder_thorn_arch', on_surface(8))
use('rime_spikes', G + 'wonder_rime_spike', on_surface(None, UI(0, 2)))
use('lumen_caps_grove', G + 'wonder_lumen_cap', [rarity(3), count(1), SQUARE, hmap('MOTION_BLOCKING_NO_LEAVES'), offset(0, 1), BIOME])
use('lumen_caps_cave', G + 'wonder_lumen_cap', [count(3)] + ON_FLOOR)
use('ice_columns', G + 'wonder_ice_column', [count(4)] + ON_FLOOR)
use('flesh_pillars', G + 'wonder_flesh_pillar', [count(5)] + ON_FLOOR)
use('flesh_pillars_rare', G + 'wonder_flesh_pillar', [count(1)] + ON_FLOOR)
# The vampires' dressing of every surface land (docs/REALMS.md): veins in the ground, ruined gothic arches, gallows, dead trees, heaps of skulls.
use('blood_veins', G + 'wonder_blood_vein', on_surface(3))
use('blood_veins_few', G + 'wonder_blood_vein', on_surface(7))
use('gothic_arches', G + 'wonder_gothic_arch', on_surface(11))
use('gothic_arches_rare', G + 'wonder_gothic_arch', on_surface(24))
use('gallows_rare', G + 'wonder_gallows', on_surface(20))
use('dead_trees', G + 'wonder_dead_tree', on_surface(2))
use('dead_trees_few', G + 'wonder_dead_tree', on_surface(5))
use('skull_heaps', G + 'wonder_skull_heap', on_surface(8))

# --- Sanguine Sea: flesh polyps with glowing pustule crowns, bloodcoral reefs, ember vents
feature('blood_growth', column([(UI(1, 4), SP('sinew_block', axis='y')), (WL((0, 2), (1, 2)), SP('pustule_block'))], allowed=WATERP),
        [count(5), SQUARE, hmap('OCEAN_FLOOR_WG'), BIOME, count(4), offset(4), hmap('OCEAN_FLOOR_WG'), filt(WATERP)])
feature('blood_reef', blob(state('bloodcoral_rock'), 'blood_sand', 'blood_mud', 'ember_magma', 'bloodcoral_rock'),
        [rarity(2), SQUARE, hmap('OCEAN_FLOOR_WG'), filt(WATERP), BIOME])
feature('sea_vents', disk(SP('ember_magma'), (1, 3), 1, 'blood_sand', 'blood_mud'),
        [count(3), SQUARE, hmap('OCEAN_FLOOR_WG'), filt(WATERP), BIOME])
# --- Thornlands
feature('thorn_meadow', simple(WP((state('thorn_bramble'), 3), (state('crimson_fern'), 3), (state('bloodbell'), 1))),
        [rarity(3), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(40), offset(7, 3, True), filt(floor_probe('thorn_bramble'))])
# --- Ivory Wastes / Salt of Ashes / Charnel Fields: bone in the ground
feature('bone_outcrop', blob(state('bone_mass', axis='y'), 'bone_sand', 'pale_sod', 'pale_loam', 'salt_sand', 'ash_sand', 'saltstone',
                             'ivorite', 'bone_mass', 'gore_sod', 'charnel_loam', 'stained_bone_sand', 'blood_sand', 'stained_ivorite'), [rarity(3), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
feature('bone_rib', column([(UI(2, 6), SP('bone_mass', axis='y')), (WL((0, 2), (1, 1)), SP('bone_stalagmite'))]), cluster(5, 3, 6))
feature('ivorite_boulder', blob(state('ivorite'), 'pale_sod', 'bone_sand', 'ivorite', 'pale_loam', 'stained_bone_sand', 'blood_sand'), [rarity(2), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
# --- Mirror Lakes
feature('mirror_boulder', blob(state('polished_nightstone'), 'crimson_moss', 'blood_mud', 'nightstone', 'polished_nightstone'), [count(1), SQUARE, hmap('MOTION_BLOCKING'), BIOME])


def geode(inner, alt, middle, outer, clusters, chance_crack=0.95):
    g = V.json('worldgen/configured_feature/amethyst_geode.json')
    b = g['config']['blocks']
    b['inner_layer_provider'] = SP(inner)
    b['alternate_inner_layer_provider'] = SP(alt)
    b['middle_layer_provider'] = SP(middle)
    b['outer_layer_provider'] = SP(outer, **({'axis': 'y'} if outer in ('abyssal_slate', 'bone_mass') else {}))
    b['inner_placements'] = [state(c, facing='up', waterlogged=False) for c in clusters]
    g['config']['crack']['generate_crack_chance'] = chance_crack
    return g


GEODE_AT = [rarity(14), SQUARE, hrange({'above_bottom': 6}, {'absolute': 40}), BIOME]
feature('mirror_geode', geode('pale_crystal_block', 'void_crystal_block', 'mirrorstone', 'abyssal_slate', ['pale_crystal', 'void_crystal']), GEODE_AT)
feature('hollow_geode', geode('pale_crystal_block', 'rime_crystal_block', 'ivorite', 'abyssal_slate', ['pale_crystal', 'rime_crystal']),
        [rarity(6), SQUARE, hrange({'above_bottom': 6}, {'absolute': 30}), BIOME])
feature('vein_geode', geode('vein_crystal_block', 'veined_flesh', 'veinrock', 'abyssal_slate', ['vein_crystal']),
        [rarity(7), SQUARE, hrange({'above_bottom': 6}, {'absolute': 40}), BIOME])
# A geode of teeth: marrow walls lined with fangs inside a shell of bone and flesh.
feature('fang_geode', geode('marrow_block', 'bone_mass', 'bone_mass', 'flesh_block', ['fang_cluster'], 0.6),
        [rarity(4), SQUARE, hrange({'above_bottom': 6}, {'absolute': 40}), BIOME])
# --- Ember Fen
feature('fen_lava_lake', lake(SP('lava', level=0), SP('ashen_basalt', axis='y')), [rarity(10), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
feature('fen_magma_disk', disk(SP('ember_magma'), (2, 4), 1, 'char_loam', 'cinder_sod', 'ashen_basalt', 'ember_gravel', 'cinderslate'),
        [count(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
_delta = V.json('worldgen/configured_feature/delta.json')
_delta['config']['rim'] = state('ember_magma')
feature('fen_delta', _delta, [{'type': 'minecraft:count_on_every_layer', 'count': 6}, BIOME])
feature('ashen_columns', column([(UI(1, 5, 'minecraft:biased_to_bottom'), SP('ashen_basalt', axis='y'))]), cluster(8, 3, 2, 'MOTION_BLOCKING'))
# --- Obsidian Spires
feature('obsidian_spike', column([(UI(2, 14, 'minecraft:biased_to_bottom'), WP((state('gloomglass'), 6), (state('weeping_gloomglass'), 1))),
                                  (WL((0, 1), (1, 1)), SP('nightstone'))]), cluster(10, 3, 2, 'MOTION_BLOCKING'))
feature('spire_shard', column([(UI(4, 22), WP((state('nightstone'), 5), (state('ashen_basalt', axis='y'), 3), (state('gilded_nightstone'), 1)))]),
        cluster(3, 2, 3))
# --- Glacier of Sorrow: rime cover, sorrow ice sheets on still water, packed ice patches
feature('ice_sheet', disk(SP('frozen_blood'), (2, 5), 0, 'blood'), [count(6), SQUARE, hmap('WORLD_SURFACE_WG'), offset(0, -1), BIOME])
feature('glacier_ice_patch', disk(SP('frozen_blood'), (2, 4), 1, 'bloodrime', 'rimeslate'), [count(2), SQUARE, hmap('WORLD_SURFACE_WG'), offset(0, -1), BIOME])
feature('rime_cover', simple(WP((state('rime_snow', layers=1), 5), (state('rime_snow', layers=2), 2), (state('rime_snow', layers=3), 1))),
        [count(48), SQUARE, hmap('MOTION_BLOCKING'), BIOME, filt(floor_probe('rime_snow'))])
# --- Salt of Ashes
feature('soul_fire', simple(SP('soul_fire')), [rarity(4), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(12), offset(5, 2, True),
                                               filt(all_of(AIR, blocks('ash_sand', offset=[0, -1, 0])))])
# --- Penitent Dunes
feature('ruin_pillar', column([(1, SP('rosestone_bricks')), (UI(1, 5), SP('rosestone')), (WL((0, 2), (1, 1)), SP('rosestone_brick_slab', type='bottom', waterlogged=False))]),
        [rarity(8), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(1, 4)), offset(6), hmap('WORLD_SURFACE_WG'),
         filt(all_of(AIR, blocks('rust_sand', 'rust_sandstone', offset=[0, -1, 0])))])
feature('amber_pillar', column([(UI(2, 7), SP('amber_masonry')), (WL((0, 2), (1, 1)), SP('rosestone_bricks'))]),
        [rarity(24), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(UI(2, 5)), offset(5), hmap('WORLD_SURFACE_WG'),
         filt(all_of(AIR, blocks('rust_sand', 'rust_sandstone', offset=[0, -1, 0])))])
# --- Lakes underground: blood in the vein caverns and the maw, ice in the catacombs, lava in the deep
feature('blood_lake', lake(SP('blood', level=0), SP('veinrock')), [rarity(2), SQUARE, hrange({'absolute': -54}, {'absolute': 40})] + UNDERGROUND)
feature('maw_blood_lake', lake(SP('blood', level=0), SP('flesh_block')), [count(2), SQUARE, hrange({'absolute': -54}, {'absolute': 40})] + UNDERGROUND)
feature('ice_lake', lake(SP('sorrow_ice'), SP('packed_sorrow_ice')), [rarity(3), SQUARE, hrange({'absolute': -54}, {'absolute': 40})] + UNDERGROUND)
feature('deep_lava_lake', lake(SP('lava', level=0), SP('abyssal_slate', axis='y')),
        [rarity(9), SQUARE, hrange({'absolute': 0}, {'below_top': 0})] + UNDERGROUND)
# --- Surface blood pools rimmed with blood mud (Thornlands, Charnel Fields)
feature('blood_pools', lake(SP('blood', level=0), SP('blood_mud')), [rarity(9), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
# --- Blood in every biome: a surface lake rimmed with the biome's own stone (about two per 100x100 blocks), a
# meandering stream (br.noctis.Blood.Brook) and, in the cave biomes that had none, underground lakes. The
# Sanguine Sea is blood already. Water does not exist in Gehena.
LAKE_RIM = {'thornlands': 'blood_mud', 'weeping_grove': 'blood_mud', 'charnel_fields': 'blood_mud', 'ivory_wastes': 'ivorite',
            'mirror_lakes': 'polished_nightstone', 'ember_fen': 'ashen_basalt', 'obsidian_spires': 'nightstone', 'glacier_of_sorrow': 'frozen_blood',
            'salt_of_ashes': 'blood_sand', 'penitent_dunes': 'rust_sandstone'}
LAKE_RARITY = {'mirror_lakes': 3, 'glacier_of_sorrow': 7, 'ivory_wastes': 9}   # lakes are the mirrors of the Mirror Lakes; the glacier is a frozen sea
DEEP_RIM = {'hollow_deeps': 'hollowstone', 'frozen_catacombs': 'catacomb_slate'}
BLOOD_FEATS = {}
CF['blood_stream'] = wonder('blood_stream')
for _b, _rim in LAKE_RIM.items():
    feature('blood_lake_' + _b, lake(SP('blood', level=0), SP(_rim)), [rarity(LAKE_RARITY.get(_b, 12)), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME])
    BLOOD_FEATS[_b] = ['blood_lake_' + _b, 'blood_stream']
for _b, _rim in DEEP_RIM.items():
    feature('deep_blood_lake_' + _b, lake(SP('blood', level=0), SP(_rim)), [rarity(3), SQUARE, hrange({'absolute': -54}, {'absolute': 40})] + UNDERGROUND)
    BLOOD_FEATS[_b] = ['deep_blood_lake_' + _b]
use('blood_stream', G + 'blood_stream', on_surface(7))
# --- Springs: blood and lava leak from Gehena rock only
for k, fluid in (('spring_blood', 'water'), ('spring_lava', 'lava')):
    c = V.json('worldgen/configured_feature/' + ('spring_water' if fluid == 'water' else 'spring_lava_overworld') + '.json')
    c['config']['valid_blocks'] = '#noctis:gehena_stone'
    if fluid == 'water':  # springs of blood: the fluid state of the source block (falling, so it runs from the wall)
        c['config']['state'] = {'Name': 'noctis:blood', 'Properties': {'falling': 'true'}}
    pl = V.json('worldgen/placed_feature/' + ('spring_water' if fluid == 'water' else 'spring_lava') + '.json')['placement']
    feature(k, c, pl)
# --- Vein Caverns: gore-sod floors, flesh ceilings, sinew strands, blood stalactites and stalagmites
CF['vein_cover'] = simple(WP((state('flesh_growth'), 5), (state('eyestalk'), 1), (state('clotbloom'), 2)))
feature('vein_floor_patch', patch(SP('gore_sod'), G + 'vein_cover', chance=0.55), [count(36)] + ON_FLOOR)
CF['sinew_strand'] = column([(UI(1, 6, 'minecraft:biased_to_bottom'), SP('sinew_vine'))], 'down')
feature('flesh_ceiling', patch(SP('veined_flesh'), G + 'sinew_strand', 'ceiling', 0.25), [count(20)] + ON_CEIL)
feature('heart_blooms', simple(SP('heart_bloom')), [count(10)] + ON_FLOOR + [filt(AIR)])
# --- Hollow Deeps: crystal fields, ivorite spires, ghost blooms, wisp lamps on the ceiling
CF['pale_growth'] = simple(WP((state('pale_crystal', facing='up', waterlogged=False), 3), (state('ghost_bloom'), 2), (state('wisp_lily'), 1)))
feature('pale_crystal_field', patch(SP('pale_crystal_block'), G + 'pale_growth', chance=0.35, radius=(3, 7)), [count(18)] + ON_FLOOR)
feature('ivorite_spike', column([(UI(1, 4), SP('ivorite')), (1, SP('bone_stalagmite'))]), [count(24)] + ON_FLOOR + [filt(AIR)])
feature('ghost_blooms', simple(SP('ghost_bloom')), [count(16)] + ON_FLOOR + [filt(AIR)])
feature('wisp_lamps', simple(SP('spiritwisp_block')), [count(6)] + ON_CEIL + [filt(AIR)])
# --- Frozen Catacombs
feature('ice_stalagmite', column([(UI(1, 5), SP('packed_sorrow_ice')), (WL((0, 2), (1, 1)), SP('wailing_ice'))]), [count(30)] + ON_FLOOR + [filt(AIR)])
feature('icicle', column([(UI(1, 4), SP('packed_sorrow_ice')), (1, SP('ice_stalactite'))], 'down'), [count(30)] + ON_CEIL + [filt(AIR)])
feature('crypt_pillar', column([(UI(3, 12), SP('frost_tiles'))]), [count(3)] + ON_FLOOR + [filt(AIR)])
feature('bone_pile', blob(state('bone_mass', axis='y'), 'packed_sorrow_ice', 'rime_snow_block', 'wailing_ice', 'bone_mass', 'catacomb_slate'),
        [count(2)] + ON_FLOOR)
CF['snow_layer'] = simple(SP('rime_snow', layers=1))
feature('snow_cover', patch(SP('rime_snow_block'), G + 'snow_layer', chance=0.5), [count(16)] + ON_FLOOR)
CF['rime_growth'] = simple(WP((state('rime_crystal', facing='up', waterlogged=False), 3), (state('frost_lichen'), 2), (state('rime_bloom'), 1)))
feature('rime_crystal_field', patch(SP('rime_crystal_block'), G + 'rime_growth', chance=0.35, radius=(2, 5)), [count(8)] + ON_FLOOR)
# --- The Maw: a cave of living flesh. Teeth rise from the floor and hang from the roof, pustules light it,
# sinew curtains hang to the floor, blood pools in the hollows and bone fields lie where it has fed.
CF['maw_growth'] = simple(WP((state('flesh_growth'), 4), (state('eyestalk'), 3), (state('clotbloom'), 1), (state('rib_bones'), 1)))
feature('maw_floor_patch', patch(SP('gore_sod'), G + 'maw_growth', chance=0.6, radius=(3, 7)), [count(40)] + ON_FLOOR)
feature('pustule_ceiling', patch(SP('pustule_block'), G + 'sinew_strand', 'ceiling', 0.3, radius=(2, 4)), [count(14)] + ON_CEIL)
feature('sinew_curtains', column([(UI(3, 10, 'minecraft:biased_to_bottom'), SP('sinew_vine'))], 'down'), [count(60)] + ON_CEIL + [filt(AIR)])
feature('fangs_floor', simple(SP('fang_cluster', facing='up', waterlogged=False)), [count(40)] + ON_FLOOR + [filt(AIR)])
feature('fangs_ceiling', simple(SP('fang_cluster', facing='down', waterlogged=False)), [count(40)] + ON_CEIL + [filt(AIR)])
CF['bone_scatter'] = simple(WP((state('scattered_bones'), 4), (state('skeleton_remains'), 2), (state('rib_bones'), 2), (state('blood_splatter'), 3)))
feature('bone_field', patch(SP('bone_mass', axis='y'), G + 'bone_scatter', chance=0.5, radius=(3, 6)), [count(6)] + ON_FLOOR)
# --- Seams of bone and flesh through the Charnel Fields' mass grave
feature('bone_seams', {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': 40, 'targets': [
    {'state': state('bone_mass', axis='y'), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': ORE_HOST[1:]}}]}},
        [count(8), SQUARE, hrange({'absolute': -60}, {'absolute': 120}), BIOME])
feature('flesh_seams', {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': 0.0, 'size': 30, 'targets': [
    {'state': state('flesh_block'), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': ORE_HOST[1:]}}]}},
        [count(5), SQUARE, hrange({'absolute': -20}, {'absolute': 120}), BIOME])
feature('flesh_mounds', blob(state('flesh_block'), 'gore_sod', 'charnel_loam', 'flesh_block', 'bone_sand'), [rarity(2), SQUARE, hmap('MOTION_BLOCKING'), BIOME])
feature('pustule_mounds', blob(state('pustule_block'), 'gore_sod', 'flesh_block', 'veined_flesh'), [rarity(5), SQUARE, hmap('MOTION_BLOCKING'), BIOME])

# ---------------------------------------------------------------- Gehena flora (blocks from tools/flora.py)
def LEAF(n):
    return state(n, distance=7, persistent=False, waterlogged=False)


KEEP_GROUND = {'type': 'minecraft:rule_based_state_provider', 'rules': []}  # trees never turn the ground to dirt
SIZE = {'type': 'minecraft:two_layers_feature_size', 'limit': 1, 'lower_size': 0, 'upper_size': 1}


def tree(wood, trunk, foliage, decorators=(), size=SIZE, leaves=None):
    return {'type': 'minecraft:tree', 'config': {
        'below_trunk_provider': KEEP_GROUND, 'decorators': list(decorators), 'foliage_placer': foliage,
        'foliage_provider': {'type': 'minecraft:simple_state_provider', 'state': LEAF(leaves or wood + '_leaves')}, 'ignore_vines': True,
        'minimum_size': size, 'trunk_placer': trunk,
        'trunk_provider': {'type': 'minecraft:simple_state_provider', 'state': state(wood + '_log', axis='y')}}}


def hang(block, prob, empty=1, xz=1, **props):
    """Decorator: a block hung under the canopy (vines, bulbs)."""
    return {'type': 'minecraft:attached_to_leaves', 'block_provider': SP(block, **props), 'directions': ['down'],
            'exclusion_radius_xz': xz, 'exclusion_radius_y': 0, 'probability': prob, 'required_empty_blocks': empty}


def trunk(kind, base, a, b, **extra):
    return {'type': 'minecraft:' + kind, 'base_height': base, 'height_rand_a': a, 'height_rand_b': b, **extra}


SOLID_BELOW = {'type': 'minecraft:solid', 'offset': [0, -1, 0]}


def trees_at(n, base_rarity=None, ground=None):
    """Tree placement: dry land only, on solid ground (or the listed ground blocks)."""
    below = blocks(*ground, offset=[0, -1, 0]) if ground else SOLID_BELOW
    return ([rarity(base_rarity)] if base_rarity else []) + [count(n), SQUARE, DRY_LAND, hmap('OCEAN_FLOOR'), BIOME, filt(all_of(AIR, below))]


# Thornlands: twisted forking thornwood with flat crimson crowns, blood vines and glowing bulbs underneath.
CF['thornwood'] = tree('thornwood', trunk('forking_trunk_placer', 4, 2, 2), {'type': 'minecraft:acacia_foliage_placer', 'offset': 0, 'radius': 2},
                       [hang('blood_vine', 0.12), hang('thornglow_bulb', 0.035, 2, 3)])
use('thornwood_trees', G + 'thornwood', trees_at(UI(0, 2)))
# Weeping Grove: broad two-trunk mournwoods and lone weepers, trailing grave moss and lantern fungi.
CF['mournwood_giant'] = tree('mournwood', trunk('dark_oak_trunk_placer', 6, 2, 1), {'type': 'minecraft:dark_oak_foliage_placer', 'offset': 0, 'radius': 0},
                             [hang('grave_moss', 0.35), hang('lantern_fungus', 0.02, 2, 3)],
                             size={'type': 'minecraft:three_layers_feature_size', 'limit': 1, 'lower_size': 0,
                                   'middle_size': 1, 'upper_limit': 1, 'upper_size': 2})
CF['mournwood'] = tree('mournwood', trunk('straight_trunk_placer', 5, 2, 1), {'type': 'minecraft:cherry_foliage_placer', 'corner_hole_chance': 0.3,
                       'hanging_leaves_chance': 0.6, 'hanging_leaves_extension_chance': 0.5, 'height': 4, 'offset': 0, 'radius': 3,
                       'wide_bottom_layer_hole_chance': 0.3}, [hang('grave_moss', 0.4)])
use('mournwood_giants', G + 'mournwood_giant', trees_at(UI(1, 3)))
use('mournwood_trees', G + 'mournwood', trees_at(UI(1, 3)))
# Ivory Wastes / Salt of Ashes: petrified bonewood, branched like antlers.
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
                         [hang('ghostroot', 0.22), hang('spiritwisp_block', 0.015, 2, 3)])
use('glasswillow_trees', G + 'glasswillow', trees_at(UI(0, 2)))
# Ember Fen: charred, bent cinderwood with a ragged crown of ash.
CF['cinderwood'] = tree('cinderwood', trunk('bending_trunk_placer', 5, 2, 0, bend_length={'type': 'minecraft:uniform', 'min_inclusive': 1, 'max_inclusive': 3},
                                            min_height_for_leaves=4),
                        {'type': 'minecraft:random_spread_foliage_placer', 'foliage_height': 2, 'leaf_placement_attempts': 30, 'offset': 0, 'radius': 2})
use('cinderwood_trees', G + 'cinderwood', trees_at(UI(0, 2)))
# Glacier of Sorrow: tall frostpines and giant frostpines on the snow at the glacier edges.
GLACIER_GROUND = ('bloodrime', 'frozen_blood', 'rimeslate', 'charnel_loam')
CF['frostpine'] = tree('frostpine', trunk('straight_trunk_placer', 8, 4, 2),
                       {'type': 'minecraft:spruce_foliage_placer', 'offset': UI(0, 1), 'radius': UI(2, 3), 'trunk_height': UI(2, 3)},
                       [hang('rime_icicle_vine', 0.1)], size={'type': 'minecraft:two_layers_feature_size', 'limit': 2, 'lower_size': 0, 'upper_size': 2})
CF['frostpine_giant'] = tree('frostpine', trunk('giant_trunk_placer', 14, 2, 10),
                             {'type': 'minecraft:mega_pine_foliage_placer', 'crown_height': UI(11, 15), 'offset': 0, 'radius': 0},
                             [hang('rime_icicle_vine', 0.12), hang('frost_lamp_shroom', 0.02, 2, 3)],
                             size={'type': 'minecraft:two_layers_feature_size', 'limit': 1, 'lower_size': 1, 'upper_size': 2})
use('frostpine_trees', G + 'frostpine', trees_at(UI(0, 2), ground=GLACIER_GROUND))
use('frostpine_giants', G + 'frostpine_giant', trees_at(1, 5, ground=GLACIER_GROUND))
# Penitent Dunes: slim dunecypress columns in small groves.
CF['dunecypress'] = tree('dunecypress', trunk('straight_trunk_placer', 7, 3, 1),
                         {'type': 'minecraft:pine_foliage_placer', 'height': UI(5, 7), 'offset': 1, 'radius': 1},
                         size={'type': 'minecraft:two_layers_feature_size', 'limit': 2, 'lower_size': 0, 'upper_size': 1})
use('dunecypress_groves', G + 'dunecypress', [rarity(4), SQUARE, hmap('OCEAN_FLOOR'), BIOME, count(UI(2, 4)), offset(4), hmap('OCEAN_FLOOR'),
                                                  filt(all_of(AIR, blocks('rust_sand', 'rust_sandstone', offset=[0, -1, 0])))])


def flora(*weighted):
    """Weighted mix of ground plants (noctis ids)."""
    return simple(WP(*[(state(n), w) for n, w in weighted]))


def ground_cluster(n, spread, base_rarity, probe, heightmap='MOTION_BLOCKING_NO_LEAVES'):
    return cluster(n, spread, base_rarity, heightmap, floor_probe(probe))


feature('thorn_flora', flora(('thorn_bramble', 2), ('crimson_fern', 3)), ground_cluster(14, 5, None, 'thorn_bramble'))
feature('grove_flora', flora(('mourning_lily', 3), ('gravecap', 2)), ground_cluster(12, 5, None, 'gravecap'))
feature('ivory_flora', flora(('bone_reed', 3), ('pale_thistle', 2)), ground_cluster(10, 6, 2, 'bone_reed'))
feature('shore_flora', flora(('veinkelp_tuft', 3), ('clotbloom', 1)), ground_cluster(10, 4, 2, 'veinkelp_tuft'))
feature('mirror_flora', flora(('mirror_lotus', 1),), ground_cluster(8, 4, 2, 'mirror_lotus'))
feature('fen_flora', flora(('ember_bloom', 2), ('ash_fern', 3)), ground_cluster(12, 5, None, 'ash_fern'))
feature('spire_flora', flora(('spire_thorn', 1),), ground_cluster(8, 4, 2, 'spire_thorn', 'WORLD_SURFACE_WG'))
feature('glacier_flora', flora(('frost_lichen', 1),), ground_cluster(10, 5, 2, 'frost_lichen'))
feature('salt_flora', flora(('salt_crust_flower', 1),), ground_cluster(8, 5, 2, 'salt_crust_flower'))
feature('dune_flora', flora(('penitent_sage', 3), ('dune_candle', 1)), ground_cluster(8, 6, 3, 'penitent_sage'))
feature('charnel_flora', flora(('flesh_growth', 4), ('eyestalk', 2), ('rib_bones', 2), ('marrowlight', 1)), ground_cluster(14, 5, None, 'flesh_growth'))
# --- Crimson growth of the pale lands: ferns, bells and clots where the ground is blood-soaked
feature('crimson_flora', flora(('crimson_fern', 4), ('bloodbell', 1), ('clotbloom', 1)), ground_cluster(10, 5, 2, 'crimson_fern'))
# Luminous plants: one per biome, so every biome reads at night.
feature('bloodbells', flora(('bloodbell', 1),), ground_cluster(8, 4, 2, 'bloodbell'))
feature('wisp_lilies', flora(('wisp_lily', 1),), ground_cluster(8, 4, 2, 'wisp_lily'))
feature('marrowlights', flora(('marrowlight', 1),), ground_cluster(7, 4, 2, 'marrowlight'))
feature('rime_blooms', flora(('rime_bloom', 1),), ground_cluster(7, 4, 2, 'rime_bloom'))
feature('void_orchids', flora(('void_orchid', 1),), ground_cluster(6, 4, 2, 'void_orchid', 'WORLD_SURFACE_WG'))
feature('salt_lanterns', flora(('salt_lantern', 1),), ground_cluster(6, 5, 2, 'salt_lantern'))
feature('eyestalk_patches', flora(('eyestalk', 1),), ground_cluster(6, 3, 2, 'eyestalk'))
feature('clotblooms_deep', flora(('clotbloom', 1),), [count(10)] + ON_FLOOR + [filt(floor_probe('clotbloom'))])
# Gore dressing: blood on the ground, bones and whole skeletons, skulls on spikes, bone spikes.
CF['gore_cover'] = simple(WP((state('blood_splatter'), 5), (state('scattered_bones'), 2), (state('skeleton_remains'), 1), (state('flesh_growth'), 2),
                             (state('rib_bones'), 1)))
CF['bone_cover'] = simple(WP((state('scattered_bones'), 4), (state('skeleton_remains'), 1), (state('rib_bones'), 2)))
use('gore_litter', G + 'gore_cover', cluster(8, 5, 3, 'MOTION_BLOCKING_NO_LEAVES', floor_probe('blood_splatter')))
use('gore_litter_heavy', G + 'gore_cover', cluster(10, 6, None, 'MOTION_BLOCKING_NO_LEAVES', floor_probe('blood_splatter')))
use('bone_litter', G + 'bone_cover', cluster(6, 5, 3, 'MOTION_BLOCKING_NO_LEAVES', floor_probe('scattered_bones')))
use('bone_litter_rare', G + 'bone_cover', cluster(4, 4, 8, 'MOTION_BLOCKING_NO_LEAVES', floor_probe('scattered_bones')))
feature('skull_spikes', simple(SP('skull_spike')), ground_cluster(4, 4, 6, 'skull_spike'))
use('skull_spikes_common', G + 'skull_spikes', ground_cluster(5, 5, 2, 'skull_spike'))
feature('bone_spikes', simple(SP('bone_stalagmite')), ground_cluster(6, 4, 3, 'bone_stalagmite'))
use('cave_bones', G + 'bone_cover', [count(10)] + ON_FLOOR + [filt(floor_probe('scattered_bones'))])
use('cave_gore', G + 'gore_cover', [count(14)] + ON_FLOOR + [filt(floor_probe('blood_splatter'))])


def hanging(block, lo, hi):
    return column([(UI(lo, hi, 'minecraft:biased_to_bottom'), SP(block))], 'down')


UNDER_LEAVES = [hrange({'absolute': 58}, {'absolute': 200}), scan('up', {'type': 'minecraft:matching_block_tag', 'tag': 'minecraft:leaves'}),
                offset(0, -1), BIOME]
feature('grave_moss_curtain', hanging('grave_moss', 2, 6), [count(50), SQUARE] + UNDER_LEAVES)
feature('ghostroot_strands', hanging('ghostroot', 1, 4), [count(24), SQUARE] + UNDER_LEAVES)
feature('blood_vine_ceiling', hanging('blood_vine', 2, 7), [count(36)] + ON_CEIL + [filt(AIR)])
feature('ghostroot_ceiling', hanging('ghostroot', 2, 9), [count(40)] + ON_CEIL + [filt(AIR)])
feature('rime_vine_ceiling', hanging('rime_icicle_vine', 1, 5), [count(28)] + ON_CEIL + [filt(AIR)])
feature('blood_stalactites', simple(SP('blood_stalactite')), [count(40)] + ON_CEIL + [filt(AIR)])
feature('bone_stalactites', simple(SP('bone_stalactite')), [count(24)] + ON_CEIL + [filt(AIR)])
feature('ice_stalactites', simple(SP('ice_stalactite')), [count(40)] + ON_CEIL + [filt(AIR)])
feature('blood_stalagmites', simple(SP('blood_stalagmite')), [count(36)] + ON_FLOOR + [filt(AIR)])
feature('bone_stalagmites', simple(SP('bone_stalagmite')), [count(30)] + ON_FLOOR + [filt(AIR)])
feature('ice_spikes_floor', simple(SP('ice_stalagmite')), [count(36)] + ON_FLOOR + [filt(AIR)])
feature('flesh_stalagmites', simple(SP('flesh_stalagmite')), [count(40)] + ON_FLOOR + [filt(AIR)])
# Spire overhangs: stalactites and void crystals under any ceiling between y 48 and 200.
SPIRE_CEIL = [SQUARE, hrange({'absolute': 48}, {'absolute': 200}), scan('up', {'type': 'minecraft:has_sturdy_face', 'direction': 'down'}),
              offset(0, -1), BIOME, filt(AIR)]
SPIRE_FLOOR = [SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, filt(all_of(AIR, blocks('gloomglass', 'weeping_gloomglass', 'nightstone', 'spirestone',
                                                                              'ashen_basalt', offset=[0, -1, 0])))]
feature('obsidian_stalactites', simple(SP('obsidian_stalactite')), [count(60)] + SPIRE_CEIL)
feature('obsidian_stalagmites', simple(SP('obsidian_stalagmite')), [count(8)] + SPIRE_FLOOR)


def crystal(n, facing):
    return simple(SP(n, facing=facing, waterlogged=False))


feature('vein_crystals', crystal('vein_crystal', 'up'), [count(30)] + ON_FLOOR + [filt(AIR)])
feature('vein_crystals_hanging', crystal('vein_crystal', 'down'), [count(20)] + ON_CEIL + [filt(AIR)])
feature('pale_crystals', crystal('pale_crystal', 'up'), [count(30)] + ON_FLOOR + [filt(AIR)])
feature('pale_crystals_hanging', crystal('pale_crystal', 'down'), [count(18)] + ON_CEIL + [filt(AIR)])
feature('rime_crystals', crystal('rime_crystal', 'up'), [count(24)] + ON_FLOOR + [filt(AIR)])
feature('rime_crystals_hanging', crystal('rime_crystal', 'down'), [count(18)] + ON_CEIL + [filt(AIR)])
feature('void_crystals', crystal('void_crystal', 'up'), [rarity(2), count(6)] + SPIRE_FLOOR)
feature('void_crystals_hanging', crystal('void_crystal', 'down'), [count(10)] + SPIRE_CEIL)
feature('ember_crystals', crystal('ember_crystal', 'up'), [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(4), offset(4), hmap('WORLD_SURFACE_WG'),
                                                          filt(all_of(AIR, blocks('ashen_basalt', 'ember_magma', 'cinderslate', 'nightstone',
                                                                                  'gloomglass', 'spirestone', 'cinder_sod', offset=[0, -1, 0])))])
feature('mirror_crystals', crystal('vein_crystal', 'up'), [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(5), offset(4), hmap('WORLD_SURFACE_WG'),
                                                           filt(all_of(AIR, blocks('nightstone', 'polished_nightstone', 'blood_mud', 'crimson_moss', offset=[0, -1, 0])))])
feature('glacier_crystals', crystal('vein_crystal', 'up'), [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(5), offset(4), hmap('WORLD_SURFACE_WG'),
                                                            filt(all_of(AIR, blocks('frozen_blood', 'bloodrime', 'rimeslate', offset=[0, -1, 0])))])
feature('vein_floor_flora', flora(('veinkelp_tuft', 1),), [count(20)] + ON_FLOOR + [filt(floor_probe('veinkelp_tuft'))])
feature('catacomb_lichen', flora(('frost_lichen', 1),), [count(20)] + ON_FLOOR + [filt(floor_probe('frost_lichen'))])


def ore(block, size, host=ORE_HOST, discard=0.0, **props):
    return {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': discard, 'size': size, 'targets': [
        {'state': state(block, **props), 'target': {'predicate_type': 'minecraft:tag_match', 'tag': host[1:]}}]}}


def trapezoid(lo, hi):
    return {'type': 'minecraft:height_range', 'height': {'type': 'minecraft:trapezoid', 'min_inclusive': lo, 'max_inclusive': hi}}


feature('hemolite_ore', ore('hemolite_ore', 6), [count(8), SQUARE, hrange({'absolute': -54}, {'absolute': 64}), BIOME])
feature('hemolite_ore_rich', ore('hemolite_ore', 8), [count(18), SQUARE, hrange({'absolute': -60}, {'absolute': 56}), BIOME])
feature('umbral_quartz_ore', ore('umbral_quartz_ore', 7), [count(14), SQUARE, hrange({'absolute': -60}, {'absolute': 40}), BIOME])
feature('umbral_quartz_spires', ore('umbral_quartz_ore', 5), [count(16), SQUARE, hrange({'absolute': 40}, {'absolute': 180}), BIOME])
feature('veinrock_seams', ore('veinrock', 40), [count(5), SQUARE, hrange({'absolute': -60}, {'absolute': 56}), BIOME])
# The ores of Gehena (docs/ORES.md, br.noctis.RealmOres): one variant of every vanilla family in abyssal slate. Veins per chunk, sizes and heights follow the
# vanilla tables (a vein of 17 coal, 9 iron, 8 diamond ...); the rarer metals keep a buried twin (never touching air) and the rare stones a large vein. They are
# richer per block (see the drop table) so the counts of copper and the diamonds are one step under vanilla. Emerald is only under the high biomes.
feature('abyssal_coal_ore', ore('abyssal_coal_ore', 17), [count(20), SQUARE, hrange({'absolute': 0}, {'absolute': 192}), BIOME])
feature('abyssal_copper_ore', ore('abyssal_copper_ore', 9), [count(14), SQUARE, trapezoid({'absolute': -16}, {'absolute': 112}), BIOME])
feature('abyssal_iron_ore', ore('abyssal_iron_ore', 9), [count(10), SQUARE, trapezoid({'absolute': -24}, {'absolute': 56}), BIOME])
feature('abyssal_iron_ore_small', ore('abyssal_iron_ore', 4), [count(10), SQUARE, hrange({'above_bottom': 0}, {'absolute': 72}), BIOME])
feature('abyssal_iron_ore_big', ore('abyssal_iron_ore', 26, discard=0.1), [rarity(6), SQUARE, hrange({'absolute': -48}, {'absolute': 16}), BIOME])
feature('abyssal_gold_ore', ore('abyssal_gold_ore', 9, discard=0.5), [count(4), SQUARE, trapezoid({'absolute': -64}, {'absolute': 32}), BIOME])
feature('abyssal_gold_ore_buried', ore('abyssal_gold_ore', 9, discard=1.0), [count(3), SQUARE, trapezoid({'absolute': -64}, {'absolute': -8}), BIOME])
feature('abyssal_redstone_ore', ore('abyssal_redstone_ore', 8), [count(8), SQUARE, trapezoid({'above_bottom': -32}, {'above_bottom': 32}), BIOME])
feature('abyssal_redstone_ore_deep', ore('abyssal_redstone_ore', 8), [count(4), SQUARE, hrange({'above_bottom': 0}, {'above_bottom': 15}), BIOME])
feature('abyssal_lapis_ore', ore('abyssal_lapis_ore', 7), [count(3), SQUARE, trapezoid({'absolute': -32}, {'absolute': 32}), BIOME])
feature('abyssal_lapis_ore_buried', ore('abyssal_lapis_ore', 7, discard=1.0), [count(4), SQUARE, hrange({'above_bottom': 0}, {'absolute': 64}), BIOME])
feature('abyssal_diamond_ore', ore('abyssal_diamond_ore', 8, discard=0.5), [count(7), SQUARE, trapezoid({'above_bottom': -80}, {'above_bottom': 80}), BIOME])
feature('abyssal_diamond_ore_large', ore('abyssal_diamond_ore', 12, discard=0.7), [rarity(9), SQUARE, trapezoid({'above_bottom': -80}, {'above_bottom': 80}), BIOME])
# Emerald hangs off the surface of the mountain biomes (2 to 10 blocks under it, two veins a chunk): vanilla's -16 to 480 range assumes a 1D biome map, but here the cave biomes own
# everything below the surface layer, so origins picked by height almost never fall in the mountain biome (a first probe found 3 blocks in 16 chunks of the highest spire).
feature('abyssal_emerald_ore', ore('abyssal_emerald_ore', 3), [count(2), SQUARE, hmap('OCEAN_FLOOR_WG'), offset(0, UI(-10, -2)), BIOME])
feature('ore_ember_gravel', ore('ember_gravel', 33), [count(10), SQUARE, hrange({'above_bottom': 0}, {'below_top': 0}), BIOME])
# Gear ladder ores (docs/PROGRESSION.md, blocks in br.noctis.Ores, art in tools/ores.py).
# Gehenite: the Exalted metal, deep in the abyssal slate under every biome that has it, like ancient debris but kinder.
feature('gehenite_ore', ore('gehenite_ore', 4, host='#noctis:gehena_slate_ore_replaceables', discard=0.5),
        [count(5), SQUARE, trapezoid({'absolute': -64}, {'absolute': 8}), BIOME])
# Iolite: the Ashen Pack's gem, violet prisms in the rimeslate of the Glacier of Sorrow.
feature('iolite_ore', ore('iolite_ore', 6, host='#noctis:gehena_rime_ore_replaceables'), [count(12), SQUARE, hrange({'absolute': 0}, {'absolute': 160}), BIOME])
# Saltpetre: the Penitent Order's mineral, crusts in the saltstone of the Salt of Ashes (gunpowder).
feature('saltpetre_ore', ore('saltpetre_ore', 9, host='#noctis:gehena_salt_ore_replaceables'), [count(14), SQUARE, hrange({'absolute': 0}, {'absolute': 160}), BIOME])
# The three house gems (Gehena.ORES): drawn on abyssal slate, so they keep below the slate line.
for _gem in ('royal_garnet', 'veil_silver', 'cinder_opal'):
    put(W / 'configured_feature' / (_gem + '_ore.json'), ore(_gem + '_ore', 7))
    put(W / 'placed_feature' / (_gem + '_ore.json'), {'feature': 'noctis:' + _gem + '_ore', 'placement': [
        count(16), SQUARE, hrange({'absolute': -60}, {'absolute': 16}), BIOME]})


# Biome lights: sparse glowing blocks, one kind per house.
def lamp(block, n, base_rarity, ground):
    return cluster(n, 3, base_rarity, 'MOTION_BLOCKING_NO_LEAVES', all_of(AIR, blocks(*ground, offset=[0, -1, 0])))


feature('lantern_fungi', simple(SP('lantern_fungus')), lamp('lantern_fungus', 2, 6, ('gravemoss_sod', 'crimson_moss', 'grave_loam', 'blood_mud', 'gravemire')))
feature('lantern_fungi_deep', simple(SP('lantern_fungus')), [count(6)] + ON_FLOOR + [filt(AIR)])
feature('frost_lamps', simple(SP('frost_lamp_shroom')), lamp('frost_lamp_shroom', 2, 8, ('bloodrime', 'rimeslate', 'frozen_blood')))
feature('frost_lamps_deep', simple(SP('frost_lamp_shroom')), [count(6)] + ON_FLOOR + [filt(AIR)])
feature('spirit_wisps', simple(SP('spiritwisp_block')), lamp('spiritwisp_block', 1, 7, ('crimson_moss', 'nightstone', 'ivorite', 'stained_bone_sand', 'bone_sand')))
feature('thornglow_lamps', simple(SP('thornglow_bulb')), lamp('thornglow_bulb', 1, 9, ('thorn_sod', 'rose_loam', 'rosestone')))
feature('ember_coals', simple(SP('ember_coal_block')),
        [rarity(2), SQUARE, hmap('WORLD_SURFACE_WG'), BIOME, count(3), offset(3), hmap('WORLD_SURFACE_WG'), offset(0, -1),
         filt(blocks('cinderslate', 'ashen_basalt', 'cinder_sod', 'char_loam'))])

for k, v in CF.items():
    put(W / 'configured_feature/gehena' / (k + '.json'), v)
for k, v in PF.items():
    put(W / 'placed_feature/gehena' / (k + '.json'), v)
# Features from earlier passes (vanilla mangroves, dripstone, froglights...) are removed, not left behind.
for kind, keep in (('configured_feature', CF), ('placed_feature', PF)):
    for p in (W / kind / 'gehena').glob('*.json'):
        if p.stem not in keep:
            p.unlink()

# Global order per generation step: every biome list is a subsequence, so no feature order cycle.
g = lambda *n: [G + x for x in n]
GEM_ORES = ['noctis:royal_garnet_ore', 'noctis:veil_silver_ore', 'noctis:cinder_opal_ore']
ABYSSAL = ['abyssal_coal_ore', 'abyssal_copper_ore', 'abyssal_iron_ore', 'abyssal_iron_ore_small', 'abyssal_iron_ore_big', 'abyssal_gold_ore', 'abyssal_gold_ore_buried',
           'abyssal_redstone_ore', 'abyssal_redstone_ore_deep', 'abyssal_lapis_ore', 'abyssal_lapis_ore_buried', 'abyssal_diamond_ore',
           'abyssal_diamond_ore_large', 'abyssal_emerald_ore']
STEPS = [
    [],  # 0 raw_generation
    g('deep_lava_lake', 'blood_lake', 'maw_blood_lake', 'ice_lake', 'fen_lava_lake', 'blood_pools'),
    g('mirror_geode', 'hollow_geode', 'vein_geode', 'fang_geode', 'blood_reef', 'sea_vents', 'bone_outcrop', 'mirror_boulder',
      'ivorite_boulder', 'fen_magma_disk', 'ice_sheet', 'glacier_ice_patch', 'flesh_mounds', 'pustule_mounds'),
    [],  # 3 underground structures
    g('ribcages', 'ribcages_rare', 'fallen_bones', 'fallen_bones_rare', 'floating_isles', 'crystal_spires', 'blood_falls', 'colossus_trees',
      'colossus_trees_rare', 'thorn_arches', 'rime_spikes', 'ruin_pillar', 'amber_pillar', 'obsidian_spike', 'spire_shard', 'bone_rib',
      'ashen_columns', 'blood_veins', 'blood_veins_few', 'gothic_arches', 'gothic_arches_rare', 'gallows_rare', 'dead_trees', 'dead_trees_few',
      'skull_heaps'),
    [],  # 5 strongholds
    [*g('ore_ember_gravel', *ABYSSAL),
     *GEM_ORES, *g('veinrock_seams', 'bone_seams', 'flesh_seams', 'hemolite_ore', 'hemolite_ore_rich', 'umbral_quartz_ore', 'umbral_quartz_spires',
                   'gehenite_ore', 'iolite_ore', 'saltpetre_ore')],
    g('lumen_caps_cave', 'ice_columns', 'flesh_pillars', 'flesh_pillars_rare', 'vein_floor_patch', 'flesh_ceiling', 'maw_floor_patch',
      'pustule_ceiling', 'bone_field', 'pale_crystal_field', 'rime_crystal_field', 'ivorite_spike', 'ice_stalagmite', 'icicle', 'crypt_pillar',
      'snow_cover', 'bone_pile', 'fen_delta', 'blood_stalactites', 'bone_stalactites', 'ice_stalactites', 'obsidian_stalactites',
      'blood_stalagmites', 'bone_stalagmites', 'ice_spikes_floor', 'flesh_stalagmites', 'fangs_floor', 'fangs_ceiling', 'sinew_curtains',
      'vein_crystals', 'vein_crystals_hanging', 'pale_crystals', 'pale_crystals_hanging', 'rime_crystals', 'rime_crystals_hanging',
      'void_crystals_hanging', 'blood_vine_ceiling', 'ghostroot_ceiling', 'rime_vine_ceiling', 'wisp_lamps', 'vein_floor_flora',
      'catacomb_lichen', 'clotblooms_deep', 'cave_bones', 'cave_gore', 'lantern_fungi_deep', 'frost_lamps_deep'),
    g('spring_blood', 'spring_lava'),
    g('blood_growth', 'thorn_meadow', 'lumen_caps_grove', 'thornwood_trees', 'mournwood_giants', 'mournwood_trees', 'bonewood_trees',
      'bonewood_dead', 'glasswillow_trees', 'cinderwood_trees', 'frostpine_giants', 'frostpine_trees', 'dunecypress_groves',
      'grave_moss_curtain', 'ghostroot_strands', 'thorn_flora', 'grove_flora', 'ivory_flora', 'shore_flora', 'mirror_flora', 'fen_flora',
      'spire_flora', 'glacier_flora', 'salt_flora', 'dune_flora', 'charnel_flora', 'bloodbells', 'wisp_lilies', 'marrowlights', 'rime_blooms',
      'void_orchids', 'salt_lanterns', 'eyestalk_patches', 'lantern_fungi', 'frost_lamps', 'spirit_wisps', 'thornglow_lamps', 'ember_coals',
      'void_crystals', 'ember_crystals', 'mirror_crystals', 'glacier_crystals', 'obsidian_stalagmites', 'soul_fire', 'gore_litter',
      'gore_litter_heavy', 'bone_litter', 'bone_litter_rare', 'skull_spikes', 'skull_spikes_common', 'bone_spikes', 'heart_blooms',
      'ghost_blooms', 'crimson_flora'),
    g('rime_cover'),
]
STEPS[1] += g(*[f for fs in BLOOD_FEATS.values() for f in fs if f != 'blood_stream'])
STEPS[2] = g('blood_stream') + STEPS[2]
ALL_FEATURES = [f for s in STEPS for f in s]
assert len(ALL_FEATURES) == len(set(ALL_FEATURES)), 'feature listed in two steps'
assert set(f[len(G):] for f in ALL_FEATURES if f.startswith(G)) == set(PF), set(PF) ^ set(f[len(G):] for f in ALL_FEATURES if f.startswith(G))
BASE = g('deep_lava_lake', 'spring_blood', 'spring_lava', 'ore_ember_gravel', *[x for x in ABYSSAL if x != 'abyssal_emerald_ore'], 'gehenite_ore')
GEM = {0: 'noctis:royal_garnet_ore', 1: 'noctis:veil_silver_ore', 2: 'noctis:cinder_opal_ore', 3: 'noctis:veil_silver_ore', 4: 'noctis:cinder_opal_ore'}


# ---------------------------------------------------------------- spawners
def mob(t, w, lo, hi):
    return {'type': t if ':' in t else 'minecraft:' + t, 'maxCount': hi, 'minCount': lo, 'weight': w}


def spawners(monster=(), creature=(), ambient=(), water_creature=(), water_ambient=(), underground_water=(), axolotls=()):
    return {'ambient': [mob(*m) for m in ambient], 'axolotls': [mob(*m) for m in axolotls], 'creature': [mob(*m) for m in creature],
            'misc': [], 'monster': [mob(*m) for m in monster],
            'underground_water_creature': [mob(*m) for m in underground_water],
            'water_ambient': [mob(*m) for m in water_ambient], 'water_creature': [mob(*m) for m in water_creature]}


GLOW = (('glow_squid', 10, 2, 4),)


# ---------------------------------------------------------------- biomes
def nether_ambience(k):
    return {'additions': {'sound': f'minecraft:ambient.{k}.additions', 'tick_chance': 0.0111}, 'loop': f'minecraft:ambient.{k}.loop',
            'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': f'minecraft:ambient.{k}.mood', 'tick_delay': 6000}}


CAVE_MOOD = {'mood': {'block_search_extent': 8, 'offset': 2.0, 'sound': 'minecraft:ambient.cave', 'tick_delay': 6000}}


def particles(*ps):
    return [{'particle': {'type': 'minecraft:' + p}, 'probability': pr} for p, pr in ps]


AMBIENCE = {**{b: 'ambient.gehena' for b in ('thornlands', 'weeping_grove', 'mirror_lakes', 'ivory_wastes', 'salt_of_ashes', 'penitent_dunes',
                                              'charnel_fields')},
            'sanguine_sea': 'ambient.blood_sea', 'glacier_of_sorrow': 'ambient.frost', 'frozen_catacombs': 'ambient.frost',
            'ember_fen': 'ambient.ember', 'obsidian_spires': 'ambient.ember', 'vein_caverns': 'ambient.caverns', 'hollow_deeps': 'ambient.caverns',
            'flesh_maw': 'ambient.caverns'}
_snd = read(A / 'sounds.json')
assert all(v in _snd for v in AMBIENCE.values()) and 'music.gehena' in _snd, 'missing Gehena sound events'
# Native Gehena monsters (br.noctis.Fiends): the dominant creature of their biomes.
NATIVES = {'thornlands': ['thorn_stalker', 'briar_hound', 'rose_widow'], 'weeping_grove': ['mourner', 'willow_wretch', 'tear_moth'],
           'sanguine_sea': ['blood_leech', 'drowned_sailor', 'gore_manta'], 'vein_caverns': ['blood_leech', 'vein_spinner', 'clot_golem'],
           'ivory_wastes': ['ivory_ghoul', 'ossuary_brute', 'bone_chorister'], 'mirror_lakes': ['glass_wraith', 'shard_dancer', 'glass_heron'],
           'hollow_deeps': ['glass_wraith', 'lantern_angler', 'echo_wretch'], 'ember_fen': ['cinder_imp', 'ember_toad', 'fen_wisp'],
           'obsidian_spires': ['spire_gargoyle', 'obsidian_sentinel', 'spire_harpy'], 'glacier_of_sorrow': ['frost_wight', 'rime_wraith', 'winter_hound'],
           'frozen_catacombs': ['frost_wight', 'rime_wraith', 'ice_ghoul', 'frozen_knight'], 'salt_of_ashes': ['ash_revenant', 'salt_husk', 'crystal_scorpion'],
           'penitent_dunes': ['dune_flagellant', 'dune_scarab', 'censer_monk'],
           'charnel_fields': ['ivory_ghoul', 'thorn_stalker', 'charnel_crow', 'pit_butcher'],
           'flesh_maw': ['blood_leech', 'gore_crawler', 'sinew_flayer']}
# (weight, min group, max group); the original ten keep 80 / 1-3. Pack animals and swarms come in fours, tanks and bosses of the biome alone.
NATIVE_SPAWN = {'briar_hound': (70, 2, 4), 'rose_widow': (35, 1, 2), 'willow_wretch': (30, 1, 1), 'tear_moth': (60, 2, 4), 'drowned_sailor': (50, 1, 2),
                'gore_manta': (30, 1, 2), 'ossuary_brute': (25, 1, 1), 'bone_chorister': (35, 1, 2), 'shard_dancer': (45, 1, 2), 'glass_heron': (35, 1, 2),
                'ember_toad': (60, 1, 2), 'fen_wisp': (50, 2, 3), 'obsidian_sentinel': (15, 1, 1), 'spire_harpy': (40, 1, 3), 'rime_wraith': (45, 1, 2),
                'winter_hound': (70, 2, 4), 'ice_ghoul': (50, 1, 3), 'frozen_knight': (25, 1, 1), 'salt_husk': (55, 1, 3), 'crystal_scorpion': (45, 1, 2),
                'dune_scarab': (65, 2, 4), 'censer_monk': (30, 1, 2), 'charnel_crow': (60, 2, 4), 'pit_butcher': (20, 1, 1), 'gore_crawler': (65, 1, 3),
                'sinew_flayer': (40, 1, 2), 'vein_spinner': (55, 1, 3), 'clot_golem': (20, 1, 1), 'lantern_angler': (40, 1, 2), 'echo_wretch': (45, 1, 2)}
NATIVE_NAMES = {'thorn_stalker': 'Thorn Stalker', 'mourner': 'Mourner', 'blood_leech': 'Blood Leech', 'ivory_ghoul': 'Ivory Ghoul',
                'glass_wraith': 'Glass Wraith', 'cinder_imp': 'Cinder Imp', 'spire_gargoyle': 'Spire Gargoyle', 'frost_wight': 'Frost Wight',
                'ash_revenant': 'Ash Revenant', 'dune_flagellant': 'Dune Flagellant', 'briar_hound': 'Briar Hound', 'rose_widow': 'Rose Widow',
                'willow_wretch': 'Willow Wretch', 'tear_moth': 'Tear Moth', 'drowned_sailor': 'Drowned Sailor', 'gore_manta': 'Gore Manta',
                'ossuary_brute': 'Ossuary Brute', 'bone_chorister': 'Bone Chorister', 'shard_dancer': 'Shard Dancer', 'glass_heron': 'Glass Heron',
                'ember_toad': 'Ember Toad', 'fen_wisp': 'Fen Wisp', 'obsidian_sentinel': 'Obsidian Sentinel', 'spire_harpy': 'Spire Harpy',
                'rime_wraith': 'Rime Wraith', 'winter_hound': 'Winter Hound', 'ice_ghoul': 'Ice Ghoul', 'frozen_knight': 'Frozen Knight',
                'salt_husk': 'Salt Husk', 'crystal_scorpion': 'Crystal Scorpion', 'dune_scarab': 'Dune Scarab', 'censer_monk': 'Censer Monk',
                'charnel_crow': 'Charnel Crow', 'pit_butcher': 'Pit Butcher', 'gore_crawler': 'Gore Crawler', 'sinew_flayer': 'Sinew Flayer',
                'vein_spinner': 'Vein Spinner', 'clot_golem': 'Clot Golem', 'lantern_angler': 'Lantern Angler', 'echo_wretch': 'Echo Wretch'}
assert all(n in NATIVE_NAMES for ns in NATIVES.values() for n in ns) and all(len(ns) >= 3 for ns in NATIVES.values()), 'every region needs three natives'
_fiends = (ROOT / 'src/main/java/br/noctis/Fiends.java').read_text(encoding='utf8')
assert all('"' + k + '"' in _fiends for k in NATIVE_NAMES), 'native monster ids out of sync with Fiends.java'
_all_fiends = set(re.findall(r'new Kind\("([a-z_]+)"', _fiends))
_gehena = (ROOT / 'src/main/java/br/noctis/Gehena.java').read_text(encoding='utf8')
# The fiends of the Overworld rosters (hp and damage are the Overworld base; Fiends.Fiend scales them to the Gehena tier of
# the biome on spawn) that haunt each biome next to its natives: (weight, min group, max group). The house of a biome decides
# the cast. Vampires (Court of Thorns, Pale Dynasty, Cinder Pact): feral vampires, bats, matriarchs, wailing spirits and the
# undead of their crypts. Werewolves (Ashen Pack): wild, young and scarred werewolves, the Packlord, wendigos, ghouls and
# the charnel dead. Hunters (Penitent Order): zealots, marksmen, pyre-bearers and pyre archers.
ECOLOGY = {
    'thornlands': {'feral_vampire': (30, 1, 2), 'feral_scout': (20, 1, 3), 'vampire_bat': (35, 2, 4), 'vampire_matriarch': (3, 1, 1)},
    'weeping_grove': {'ghoul': (30, 1, 3), 'swamp_ghoul': (25, 1, 2), 'wailing_spirit': (20, 1, 2), 'gravedigger': (8, 1, 1),
                      'bloated_corpse': (12, 1, 2)},
    'sanguine_sea': {'vampire_bat': (30, 2, 4), 'wailing_spirit': (15, 1, 2), 'bloated_corpse': (20, 1, 2)},
    'charnel_fields': {'ghoul': (35, 1, 3), 'vampire_bat': (35, 2, 4), 'feral_vampire': (20, 1, 2), 'feral_scout': (15, 1, 2), 'bloated_corpse': (15, 1, 2),
                       'plague_zombie': (25, 1, 3), 'grave_knight': (10, 1, 1), 'gravedigger': (8, 1, 1)},
    'ivory_wastes': {'crypt_archer': (30, 1, 2), 'crypt_arbalist': (12, 1, 1), 'grave_knight': (12, 1, 1), 'grave_herald': (8, 1, 1),
                     'feral_vampire': (15, 1, 2)},
    'mirror_lakes': {'wailing_spirit': (30, 1, 2), 'vampire_bat': (20, 2, 3), 'crypt_archer': (12, 1, 2), 'feral_vampire': (10, 1, 1)},
    'ember_fen': {'vampire_bat': (25, 3, 5), 'feral_vampire': (20, 1, 2), 'pyre_archer': (15, 1, 2), 'plague_hulk': (6, 1, 1)},
    'obsidian_spires': {'vampire_bat': (40, 3, 5), 'feral_vampire': (15, 1, 2), 'vampire_matriarch': (4, 1, 1), 'crypt_arbalist': (12, 1, 1),
                        'grave_champion': (3, 1, 1)},
    'glacier_of_sorrow': {'wendigo': (25, 1, 1), 'vampire_bat': (40, 2, 4), 'feral_vampire': (25, 1, 2), 'ghoul': (20, 1, 2), 'vampire_matriarch': (3, 1, 1)},
    'salt_of_ashes': {'feral_vampire': (30, 1, 2), 'feral_scout': (25, 1, 3), 'vampire_bat': (30, 2, 4), 'pyre_archer': (20, 1, 2),
                      'grave_herald': (8, 1, 1)},
    'penitent_dunes': {'feral_vampire': (30, 1, 2), 'feral_scout': (25, 1, 3), 'vampire_bat': (25, 2, 4), 'vampire_matriarch': (3, 1, 1), 'pyre_archer': (25, 1, 2),
                       'plague_doctor': (8, 1, 1)},
    'vein_caverns': {'vampire_bat': (60, 3, 5), 'feral_vampire': (20, 1, 2), 'feral_brute': (6, 1, 1), 'plague_zombie': (15, 1, 3)},
    'flesh_maw': {'bloated_corpse': (30, 1, 2), 'plague_zombie': (25, 1, 3), 'plague_hulk': (6, 1, 1), 'plague_doctor': (10, 1, 1)},
    'hollow_deeps': {'wailing_spirit': (30, 1, 2), 'grave_knight': (8, 1, 1), 'crypt_archer': (15, 1, 2), 'crypt_arbalist': (10, 1, 1),
                     'grave_herald': (6, 1, 1)},
    'frozen_catacombs': {'grave_knight': (15, 1, 1), 'grave_champion': (3, 1, 1), 'crypt_archer': (20, 1, 2), 'wailing_spirit': (15, 1, 2),
                         'wendigo': (10, 1, 1), 'vampire_bat': (20, 2, 3)},
}
_overworld_kinds = set(re.findall(r'new Kind\("([a-z_]+)", "[^"]*", "[^"]*", [^,]+, [^,]+, [^,]+, [^,]+, (?:true|false), [^,]+, Trick\.\w+, "overworld:', _fiends))
_hosted = {k for e in ECOLOGY.values() for k in e}
assert set(ECOLOGY) == set(NATIVES) and all(len(NATIVES[b]) + len(ECOLOGY[b]) >= 6 for b in NATIVES), 'every biome needs six kinds'
# The pacts' own creatures are homed elsewhere (docs/REALMS.md): the wolves in the Limiar (tools/realms.py), the zealots in the Overworld.
REHOMED = {'wild_werewolf', 'young_werewolf', 'scarred_werewolf', 'packlord_werewolf', 'zealot_hunter', 'zealot_marksman', 'zealot_pyrebearer'}
assert _overworld_kinds - REHOMED == _hosted, ('Overworld fiends no Gehena biome hosts', _overworld_kinds - REHOMED - _hosted, 'not Overworld fiends', _hosted - _overworld_kinds)
BIOMES = {}
sys.path.insert(0, str(ROOT / 'tools'))
from palette import HOUSES as _HOUSES  # read-only import of the canonical house colours
HOUSE = [_HOUSES[k] for k in ['court_of_thorns', 'pale_dynasty', 'cinder_pact', 'ashen_pack', 'penitent_order']]


def tint(base, target, k):
    a = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(target[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * k) for x, y in zip(a, b))


# How strongly each channel leans to the house colour. Fog carries the house most; sky stays dark.
# Gehena's sky is always blood red, in every region; a biome only shifts its depth and hue a little.
BLOOD_SKY, SKY_RED = '#780c10', 0.8
LEAN = {'sky': 0.18, 'fog': 0.4, 'water': 0.3, 'water_fog': 0.25, 'grass': 0.3, 'foliage': 0.4}
EXACT_WATER = {'sanguine_sea': '#5a0610', 'mirror_lakes': '#9fb7ff'}  # colours fixed by the design brief (mirror_lakes is now pulled to blood too)
BLOOD_WATER, BLOOD_FOG = '#7a0a1a', '#3a0208'
BLOOD_HAZE = '#6a1224'
HAZE = {'ivory_wastes': .8, 'mirror_lakes': .55, 'glacier_of_sorrow': .6, 'frozen_catacombs': .45, 'salt_of_ashes': .8, 'penitent_dunes': .7, 'hollow_deeps': .35, 'ember_fen': .25}


def biome_def(id, house, *, temp, downfall, precip, sky, fog, water, water_fog, grass, foliage, feats,
              carvers=SURF_CARVERS, parts=(), sound=None, track=None, fog_end=None, water_fog_end=None, extra=None, spawn_costs=None):
    assert f'Map.entry("{id}", {house})' in _gehena, f'Gehena.BIOMES must map {id} to house {house}'
    dom = HOUSE[house]['dominant']
    sky, fog, water_fog, grass, foliage = (tint(tint(sky, dom, LEAN['sky']), BLOOD_SKY, SKY_RED), tint(fog, dom, LEAN['fog']), tint(water_fog, dom, LEAN['water_fog']),
                                           tint(grass, dom, LEAN['grass']), tint(foliage, dom, LEAN['foliage']))
    # The cold and bleached lands (the Pale Dynasty's winter, the bone wastes, the salt and sun-scorched dunes) lie under the same blood-dusk as the rest:
    # their fog leans toward the blood haze so that no region of Gehena looks like another world (docs/REALMS.md).
    fog = tint(fog, BLOOD_HAZE, HAZE.get(id, 0))
    # Whatever its biome, the liquid of Gehena is blood: the water colours (fog under the surface, tint of
    # particles) lean hard to red, and only slightly to the house colour so every biome keeps its own value.
    water = tint(EXACT_WATER.get(id) or tint(water, dom, LEAN['water']), BLOOD_WATER, 0.8)
    water_fog = tint(water_fog, BLOOD_FOG, 0.8)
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
    amb['loop'] = 'noctis:region.' + id
    attrs['minecraft:audio/ambient_sounds'] = dict(sorted(amb.items()))
    attrs['minecraft:audio/background_music'] = {'default': {'max_delay': 24000, 'min_delay': 12000, 'sound': 'noctis:music.gehena'}}
    attrs.update(extra or {})
    # Gehena has no vanilla monster, animal, bat or sea creature: every spawn list but 'monster' is empty and the monster
    # list is the biome's own ecology (natives first, then the fiends of its house; see ECOLOGY).
    mobs = spawners()
    mobs['monster'] = ([mob('noctis:' + n, *NATIVE_SPAWN.get(n, (80, 1, 3))) for n in NATIVES[id]] +
                       [mob('noctis:' + n, *w) for n, w in ECOLOGY[id].items()])
    feats = list(feats) + [G + f for f in BLOOD_FEATS.get(id, []) if G + f not in feats]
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


# Gehena never freezes or snows vanilla blocks: cold biomes keep temperature >= 0.15 and no precipitation;
# their snowfall is the ambient snowflake particle and their cover is rime snow placed by features. Every
# other surface biome rains, and the rain is blood (custom weather renderer, see the dimension type below).
SURF_MONSTERS = (('spider', 60, 1, 3), ('zombie', 60, 2, 4), ('skeleton', 60, 2, 4), ('creeper', 40, 1, 2))
biome_def('thornlands', 0, temp=0.7, downfall=0.6, precip=True, sky='#2a0a26', fog='#6e1a3c', water='#6a0a24', water_fog='#2a0410',
          grass='#7a2a3c', foliage='#9e1e3a', parts=[('crimson_spore', 0.012), ('cherry_leaves', 0.0015)], sound=nether_ambience('crimson_forest'),
          feats=g('thorn_meadow', 'thornwood_trees', 'thorn_flora', 'bloodbells', 'thornglow_lamps', 'thorn_arches', 'blood_falls', 'floating_isles',
                  'colossus_trees_rare', 'blood_pools', 'gore_litter', 'skull_spikes', 'hemolite_ore', 'blood_veins_few', 'gothic_arches_rare', 'gallows_rare', 'dead_trees_few'))
biome_def('weeping_grove', 0, temp=0.8, downfall=0.9, precip=True, sky='#1a0f1c', fog='#3a2430', water='#3b2a22', water_fog='#1a120c',
          grass='#4a3a2a', foliage='#5a2030', fog_end=72, water_fog_end=32, parts=[('mycelium', 0.03), ('firefly', 0.004)],
          sound=nether_ambience('warped_forest'),
          feats=g('mournwood_giants', 'mournwood_trees', 'colossus_trees', 'lumen_caps_grove', 'grave_moss_curtain', 'grove_flora', 'wisp_lilies',
                  'lantern_fungi', 'bone_litter_rare', 'hemolite_ore', 'blood_veins_few', 'gothic_arches_rare', 'gallows_rare', 'dead_trees_few', 'crimson_flora'))
biome_def('sanguine_sea', 0, temp=0.5, downfall=0.5, precip=True, sky='#2a040c', fog='#5a0a16', water='#5a0610', water_fog='#3a0208',
          grass='#6a1a24', foliage='#8a1a2a', water_fog_end=24, parts=[('crimson_spore', 0.004), ('underwater', 0.02)], sound=nether_ambience('crimson_forest'),
          carvers=[G + 'cavern', G + 'canyon'],
          feats=g('blood_reef', 'sea_vents', 'blood_growth', 'shore_flora', 'gore_litter', 'hemolite_ore'))
biome_def('charnel_fields', 1, temp=0.9, downfall=0.4, precip=True, sky='#2a0a0e', fog='#5a2a26', water='#5a0a14', water_fog='#2a0408',
          grass='#6a2a2a', foliage='#7a2020', fog_end=112, parts=[('crimson_spore', 0.01), ('white_ash', 0.008), ('sculk_soul', 0.0006)],
          sound=nether_ambience('soul_sand_valley'),
          feats=g('ribcages', 'fallen_bones', 'blood_falls', 'floating_isles', 'blood_pools', 'flesh_mounds', 'pustule_mounds', 'bone_outcrop',
                  'bone_rib', 'bone_seams', 'flesh_seams', 'charnel_flora', 'marrowlights', 'eyestalk_patches', 'gore_litter_heavy', 'bone_litter',
                  'skull_spikes_common', 'bone_spikes', 'hemolite_ore', 'blood_veins_few', 'gothic_arches', 'gallows_rare', 'skull_heaps'))
biome_def('vein_caverns', 0, temp=0.9, downfall=0.5, precip=False, sky='#14030a', fog='#4a0812', water='#6a0814', water_fog='#3a0208',
          grass='#5a1020', foliage='#5a0a1a', water_fog_end=20, parts=[('crimson_spore', 0.02), ('falling_dripstone_lava', 0.003)], sound=nether_ambience('crimson_forest'),
          carvers=DEEP_CARVERS,
          extra={'minecraft:visual/default_dripstone_particle': {'type': 'minecraft:dripping_dripstone_lava'}},
          feats=g('blood_lake', 'vein_geode', 'flesh_pillars_rare', 'vein_floor_patch', 'flesh_ceiling', 'heart_blooms', 'veinrock_seams',
                  'hemolite_ore_rich', 'blood_stalactites', 'blood_stalagmites', 'vein_crystals', 'vein_crystals_hanging', 'blood_vine_ceiling',
                  'vein_floor_flora', 'clotblooms_deep', 'cave_gore', 'lumen_caps_cave'))
biome_def('flesh_maw', 0, temp=1.0, downfall=0.8, precip=False, sky='#1a0408', fog='#5a0c18', water='#7a0a18', water_fog='#4a0210',
          grass='#7a1828', foliage='#8a1426', fog_end=64, water_fog_end=16, parts=[('crimson_spore', 0.015), ('falling_honey', 0.002), ('sculk_charge_pop', 0.002)],
          sound=nether_ambience('crimson_forest'), carvers=DEEP_CARVERS,
          extra={'minecraft:visual/default_dripstone_particle': {'type': 'minecraft:dripping_honey'}},
          feats=g('maw_blood_lake', 'fang_geode', 'flesh_pillars', 'maw_floor_patch', 'pustule_ceiling', 'bone_field', 'sinew_curtains', 'fangs_floor',
                  'fangs_ceiling', 'flesh_stalagmites', 'bone_stalactites', 'clotblooms_deep', 'cave_bones', 'cave_gore', 'hemolite_ore_rich'))
biome_def('ivory_wastes', 1, temp=0.2, downfall=0.5, precip=True, sky='#1c1a34', fog='#8a86a8', water='#6c78b0', water_fog='#2a2a50',
          grass='#a07078', foliage='#b07880', parts=[('white_ash', 0.02), ('crimson_spore', 0.012)], sound=CAVE_MOOD,
          feats=g('bone_outcrop', 'bone_rib', 'ivorite_boulder', 'ribcages_rare', 'fallen_bones_rare', 'floating_isles', 'thornwood_trees',
                  'ivory_flora', 'marrowlights', 'spirit_wisps', 'bone_litter', 'blood_veins', 'gothic_arches', 'gallows_rare', 'dead_trees', 'skull_heaps', 'crimson_flora', 'gore_litter'))
biome_def('hollow_deeps', 1, temp=0.5, downfall=0.5, precip=False, sky='#09071a', fog='#1e1a48', water='#3a3a8a', water_fog='#14143a',
          grass='#5a6ab0', foliage='#7a8ac0', parts=[('glow', 0.006), ('end_rod', 0.0008)], sound=CAVE_MOOD, carvers=DEEP_CARVERS,
          feats=g('hollow_geode', 'pale_crystal_field', 'ivorite_spike', 'ghost_blooms', 'umbral_quartz_ore', 'pale_crystals',
                  'pale_crystals_hanging', 'ghostroot_ceiling', 'bone_stalactites', 'bone_stalagmites', 'wisp_lamps', 'lumen_caps_cave',
                  'lantern_fungi_deep', 'cave_bones'))
biome_def('mirror_lakes', 1, temp=0.4, downfall=0.7, precip=True, sky='#2a2c50', fog='#8c96c8', water='#9fb7ff', water_fog='#c8d4ff',
          grass='#8a9a9a', foliage='#a0b0c0', water_fog_end=160, parts=[('crimson_spore', 0.012), ('end_rod', 0.0008)], sound=CAVE_MOOD,
          feats=g('mirror_geode', 'mirror_boulder', 'glasswillow_trees', 'ghostroot_strands', 'colossus_trees_rare', 'floating_isles',
                  'crystal_spires', 'mirror_flora', 'mirror_crystals', 'spirit_wisps', 'blood_veins', 'gothic_arches', 'gallows_rare', 'dead_trees', 'crimson_flora', 'gore_litter'))
biome_def('ember_fen', 2, temp=1.5, downfall=0.0, precip=True, sky='#3c0c14', fog='#6a2a1a', water='#3a1a0a', water_fog='#2a0a00',
          grass='#5a4a2a', foliage='#6a3a1a', fog_end=96, parts=[('ash', 0.03), ('lava', 0.0012)], sound=nether_ambience('basalt_deltas'),
          feats=g('fen_lava_lake', 'fen_magma_disk', 'fen_delta', 'ashen_columns', 'crystal_spires', 'cinderwood_trees', 'fen_flora',
                  'ember_coals', 'ember_crystals', 'gothic_arches_rare', 'gallows_rare', 'blood_veins_few'))
biome_def('obsidian_spires', 2, temp=1.2, downfall=0.0, precip=True, sky='#14081e', fog='#2a1838', water='#2a1a3a', water_fog='#120a1e',
          grass='#3a2a4a', foliage='#4a2a5a', parts=[('falling_obsidian_tear', 0.004), ('flame', 0.0015)], sound=nether_ambience('nether_wastes'),
          feats=g('obsidian_spike', 'spire_shard', 'crystal_spires', 'floating_isles', 'spire_flora', 'void_orchids', 'obsidian_stalactites',
                  'obsidian_stalagmites', 'void_crystals', 'void_crystals_hanging', 'ember_crystals', 'umbral_quartz_ore', 'umbral_quartz_spires', 'abyssal_emerald_ore', 'gothic_arches_rare', 'gallows_rare'))
biome_def('glacier_of_sorrow', 1, temp=0.2, downfall=0.6, precip=False, sky='#1a2a44', fog='#6a8ab0', water='#3a5a9a', water_fog='#102040',
          grass='#80a0b0', foliage='#90b0c0', parts=[('snowflake', 0.03), ('crimson_spore', 0.01)], sound=CAVE_MOOD,
          feats=g('ice_sheet', 'glacier_ice_patch', 'rime_spikes', 'crystal_spires', 'glacier_crystals',
                  'bone_litter', 'iolite_ore', 'abyssal_emerald_ore', 'blood_veins', 'gothic_arches', 'gallows_rare',
                  'dead_trees', 'skull_heaps', 'crimson_flora', 'gore_litter'),
          extra={'minecraft:gameplay/snow_golem_melts': False})
biome_def('frozen_catacombs', 1, temp=0.2, downfall=0.5, precip=False, sky='#0a1020', fog='#203048', water='#2a4a7a', water_fog='#0a1a30',
          grass='#6a7a8a', foliage='#7a8a9a', parts=[('snowflake', 0.01), ('ash', 0.006)], sound=CAVE_MOOD, carvers=DEEP_CARVERS,
          feats=g('ice_lake', 'ice_columns', 'rime_crystal_field', 'ice_stalagmite', 'icicle', 'crypt_pillar', 'snow_cover', 'bone_pile',
                  'ice_stalactites', 'ice_spikes_floor', 'bone_stalactites', 'rime_crystals', 'rime_crystals_hanging', 'rime_vine_ceiling',
                  'frost_lamps_deep', 'catacomb_lichen', 'cave_bones'))
biome_def('salt_of_ashes', 2, temp=2.0, downfall=0.0, precip=False, sky='#2a2228', fog='#7a6e6a', water='#4a4a50', water_fog='#1e1e22',
          grass='#8a5048', foliage='#7a4440', fog_end=128, parts=[('white_ash', 0.06), ('wax_on', 0.0015)], sound=nether_ambience('soul_sand_valley'),
          feats=g('bone_outcrop', 'bone_rib', 'ribcages_rare', 'fallen_bones_rare', 'soul_fire', 'cinderwood_trees', 'salt_flora', 'salt_lanterns',
                  'bone_litter', 'bone_spikes', 'saltpetre_ore', 'blood_veins', 'gothic_arches', 'gallows_rare', 'dead_trees', 'skull_heaps', 'gore_litter'))
biome_def('penitent_dunes', 2, temp=2.0, downfall=0.0, precip=False, sky='#3a1e14', fog='#a0703a', water='#4a6a80', water_fog='#14202a',
          grass='#a06040', foliage='#904a38', parts=[('crimson_spore', 0.008), ('ash', 0.004)],
          feats=g('ruin_pillar', 'amber_pillar', 'fallen_bones_rare', 'thornwood_trees', 'dune_flora', 'bone_litter_rare', 'skull_spikes', 'blood_veins', 'gothic_arches', 'gallows_rare', 'dead_trees', 'skull_heaps', 'gore_litter'))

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
# Bands. The edges are quantiles of the real climate noise (tools/gehena_census.py, section a, prints them):
# the old ones came from the Overworld, whose humidity almost never leaves the middle band, so half of the biomes
# were nearly unreachable. Continentalness is the shifted Gehena value; terrain is ocean below -0.19.
T = [(-1.0, -0.48), (-0.48, -0.22), (-0.22, -0.02), (-0.02, 0.17), (0.17, 1.0)]    # frigid cold mild warm hot (10 22 23 19 26 %)
H = [(-1.0, -0.09), (-0.09, 0.11), (0.11, 1.0)]                                    # dry mid wet (thirds)
C = [(-1.2, -0.455), (-0.455, -0.19), (-0.19, 0.03), (0.03, 0.55), (0.55, 1.2)]    # deep ocean, ocean, coast, inland, far inland
E = [(-1.0, -0.2), (-0.2, 0.45), (0.45, 1.0)]                                      # mountainous, rolling, flat
Wr = [(-1.0, -0.05), (-0.05, 0.05), (0.05, 1.0)]                                   # weirdness: valley in the middle

# Land by temperature (rows, cold to hot) and humidity (columns, dry to wet). Neighbours along the temperature axis share
# a character: ice and bone, then the crimson woods, then the ash and dune deserts and the fen.
LAND = [['ivory_wastes', 'glacier_of_sorrow', 'glacier_of_sorrow'],
        ['ivory_wastes', 'ivory_wastes', 'mirror_lakes'],
        ['thornlands', 'thornlands', 'weeping_grove'],
        ['salt_of_ashes', 'charnel_fields', 'weeping_grove'],
        ['penitent_dunes', 'salt_of_ashes', 'ember_fen']]
VALLEY = ['glacier_of_sorrow', 'mirror_lakes', 'mirror_lakes', 'weeping_grove', 'ember_fen']      # river valleys, by temperature
PEAKS = ['glacier_of_sorrow', 'glacier_of_sorrow', None, 'charnel_fields', 'obsidian_spires']      # mountains, by temperature


def surface_biome(t, h, c, e, w):
    if c <= 1:
        return 'glacier_of_sorrow' if t == 0 else 'sanguine_sea'
    if w == 1 and c <= 3:  # river valleys and lakes
        return VALLEY[t]
    if e == 0 and (c >= 3 or t >= 3) and PEAKS[t]:  # mountain ranges (hot coasts get spires too)
        return PEAKS[t]
    if e == 2 and t in (1, 2) and h >= 1:  # flat, humid lowlands become lake country
        return 'mirror_lakes'
    return LAND[t][h]


CAVES_BY_CLIMATE = [['frozen_catacombs'] * 3, ['frozen_catacombs', 'frozen_catacombs', 'hollow_deeps'],
                    ['hollow_deeps', 'hollow_deeps', 'vein_caverns'], ['vein_caverns', 'flesh_maw', 'hollow_deeps'],
                    ['flesh_maw', 'flesh_maw', 'vein_caverns']]


def cave_biome(t, h):
    return CAVES_BY_CLIMATE[t][h]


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
# Rain falls red: NeoForge's custom weather attribute names the renderer br.noctis.BloodClient.BloodRain.
_dt = D / 'dimension_type/gehena.json'
_dtv = read(_dt)
_dtv['attributes']['neoforge:custom_weather_effects'] = 'noctis:blood_rain'
put(_dt, _dtv)
flat = ROOT / 'src/gametest/resources/data/minecraft/worldgen/world_preset/flat.json'
v = read(flat)
v['dimensions']['noctis:gehena'] = dim
put(flat, v)

# ---------------------------------------------------------------- lang (read-modify-write, add keys only)
NAMES = {'thornlands': 'Thornlands', 'weeping_grove': 'Weeping Grove', 'sanguine_sea': 'Sanguine Sea', 'vein_caverns': 'Vein Caverns',
         'ivory_wastes': 'Ivory Wastes', 'hollow_deeps': 'Hollow Deeps', 'mirror_lakes': 'Mirror Lakes', 'ember_fen': 'Ember Fen',
         'obsidian_spires': 'Obsidian Spires', 'glacier_of_sorrow': 'Glacier of Sorrow', 'frozen_catacombs': 'Frozen Catacombs',
         'salt_of_ashes': 'Salt of Ashes', 'penitent_dunes': 'Penitent Dunes', 'charnel_fields': 'Charnel Fields', 'flesh_maw': 'The Maw'}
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
wonders = set(re.findall(r'reg\("([a-z_]+)", Wonders::', (ROOT / 'src/main/java/br/noctis/Wonders.java').read_text(encoding='utf8')))
wonders |= set(re.findall(r'FEATURES\.register\("([a-z_]+)"', (ROOT / 'src/main/java/br/noctis/Blood.java').read_text(encoding='utf8')))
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
            errors.append('vanilla block in Gehena ' + n)
    elif path not in noctis_blocks:
        errors.append('block ' + n)


def walk(node, ctx=''):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == 'debug_settings':  # carver debug render states, never placed in the world
                continue
            if k == 'Name' and isinstance(v, str):
                check_block(v)
            elif k == 'noise' and isinstance(v, str):
                if not exists('worldgen/noise', v):
                    errors.append('noise ' + v)
            elif k == 'tag' and isinstance(v, str):
                if not exists('tags/block', v):
                    errors.append('tag ' + v)
            elif k == 'blocks' and not isinstance(v, dict):
                for b in ([v] if isinstance(v, str) else v):
                    check_block(b)
            elif k == 'feature' and isinstance(v, str):
                if not exists('worldgen/configured_feature', v):
                    errors.append('configured_feature ' + v)
            elif k in ('replaceable', 'valid_blocks') and isinstance(v, str) and v.startswith('#'):
                if not exists('tags/block', v[1:]):
                    errors.append('tag ' + v)
            elif k == 'type' and isinstance(v, str) and v.startswith('noctis:') and ctx == 'cf':
                v[7:] in wonders or errors.append('feature type ' + v)
            walk(v, ctx)
    elif isinstance(node, list):
        for x in node:
            walk(x, ctx)
    elif ctx == 'df' and isinstance(node, str) and re.fullmatch(r'(minecraft:overworld|noctis:gehena)/[a-z_/]+', node):
        if not exists('worldgen/density_function', node):
            errors.append('density_function ' + node)


walk(ns, 'df')
for v in CF.values():
    walk(v, 'cf')
for v in PF.values():
    walk(v)
for p in (D / 'tags/block').glob('gehena_*.json'):
    for t in read(p)['values']:
        check_block(t)
for k, b in BIOMES.items():
    for f in b['carvers']:
        exists('worldgen/configured_carver', f) or errors.append('carver ' + f)
    for step in b['features']:
        for f in step:
            exists('worldgen/placed_feature', f) or errors.append(f'{k}: placed_feature {f}')
            f.startswith('minecraft:') and errors.append(f'{k}: vanilla placed feature {f}')
            if f.startswith('noctis:') and not f.startswith(G):  # the gem ores: noctis features, checked for vanilla blocks too
                walk(read(D / 'worldgen/placed_feature' / (f[7:] + '.json')))
    a = b['attributes']
    for pt in a.get('minecraft:visual/ambient_particles', []):
        pt['particle']['type'][10:] in src_particles or errors.append('particle ' + pt['particle']['type'])
    s = json.dumps({x: a[x] for x in a if x.startswith('minecraft:audio')})
    for snd in re.findall(r'"minecraft:((?:ambient|music)[a-z_.]*)"', s):
        snd in src_sounds or errors.append('sound ' + snd)
    for cat in b['spawners'].values():
        for m in cat:
            ns_, eid = m['type'].split(':')
            (eid in src_entities if ns_ == 'minecraft' else eid in _all_fiends) or errors.append('entity ' + m['type'])
for p in (W / 'density_function/gehena').glob('*.json'):
    walk(read(p), 'df')
for c in CARVERS.values():
    walk(c)
if errors:
    sys.exit('Unresolved or forbidden ids:\n  ' + '\n  '.join(sorted(set(errors))))

# ---------------------------------------------------------------- preview
COLORS = {'sanguine_sea': (110, 8, 24), 'thornlands': (168, 44, 78), 'weeping_grove': (70, 48, 52), 'ivory_wastes': (226, 222, 210),
          'mirror_lakes': (150, 178, 255), 'ember_fen': (230, 96, 26), 'obsidian_spires': (52, 26, 70), 'glacier_of_sorrow': (120, 196, 232),
          'salt_of_ashes': (150, 144, 140), 'penitent_dunes': (222, 186, 92), 'charnel_fields': (120, 40, 36), 'vein_caverns': (150, 20, 40),
          'flesh_maw': (210, 90, 100), 'hollow_deeps': (110, 100, 210), 'frozen_catacombs': (80, 150, 200)}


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
    counts = {n: float((surf == i).mean()) for i, n in enumerate(names)}
    dcounts = {n: float((deep == i).mean()) for i, n in enumerate(names)}
    for i, n in enumerate(names):
        x = 10 + (i % 4) * 320
        y0 = size + 45 + (i // 4) * 26
        dr.rectangle((x, y0, x + 16, y0 + 16), fill=COLORS[n], outline=(255, 255, 255))
        share = counts[n] if n not in CAVE_BIOMES else dcounts[n]
        dr.text((x + 22, y0 + 3), f'{NAMES[n]}  {share * 100:.1f}%', fill=(230, 220, 230))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return counts, dcounts


counts, dcounts = preview(ROOT / 'docs/gallery/gehena-biomes-0.3.png')
print(f'{len(WRITTEN)} files written; {len(table)} biome entries ({len(surface_cells)} surface, {len(cave_cells)} cave); '
      f'{len(CF)} configured / {len(PF)} placed features; {len(CARVERS)} carvers.')
print('surface share (gallery map of the parameter grid, not the noise-weighted share: use tools/gehena_census.py a): ' + ', '.join(f'{k} {v * 100:.1f}%' for k, v in sorted(counts.items(), key=lambda x: -x[1]) if v))
print('underground share (same grid): ' + ', '.join(f'{k} {v * 100:.1f}%' for k, v in sorted(dcounts.items(), key=lambda x: -x[1]) if v))
