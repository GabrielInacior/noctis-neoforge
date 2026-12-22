"""Grounding pass: turns every surface jigsaw structure that used vanilla terrain beards into a `noctis:grounded` structure.

Why: `beard_thin` and `beard_box` add terrain density in a kernel of 12 blocks round every rigid piece. Over a slope, a cliff or a
coast that density hangs in the air and shows as a slab of dirt and stone floating under the building (see docs/GENERATION.md).
`noctis:grounded` (src/main/java/br/noctis/Grounded.java) keeps the jigsaw but sets the floor from the ground under every piece,
refuses sites that are too steep or too wet, carves the hill and extends every column that rests on nothing down to the ground.

Run it after every generator that writes `worldgen/structure/*.json` (generate.py does, after spacing.py). Idempotent.

    python tools/grounding.py            convert and print the table
    python tools/grounding.py --check    exit 1 when a surface structure still uses a terrain beard (the validator)
    python tools/grounding.py --dry      print what would change

Not converted on purpose: structures with `terrain_adaptation: none` (buried by design, their template carries its own foundation),
structures placed at an absolute height (Nether, End, floating) and structures projected to the ocean floor.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'src/main/resources/data/noctis/worldgen/structure'
BEARDS = {'beard_thin', 'beard_box', 'bury', 'encapsulate'}
# per structure overrides of the survey limits: max_fill (pillar length under the template), max_cut (hill removed above the floor),
# max_wet (percent of sampled columns under water; the fill limit already bounds the piers a wet site needs), quantile (0 = floor at the lowest ground, 1 = at the highest)
LIMITS = {
    # small landmarks: a flat spot or nothing
    'capela': dict(max_fill=8, max_cut=8, max_wet=25), 'circulo': dict(max_fill=8, max_cut=8, max_wet=25),
    'moon_circle': dict(max_fill=8, max_cut=8, max_wet=25), 'mirror_shrine': dict(max_fill=8, max_cut=8, max_wet=25),
    'vigil_chapel': dict(max_fill=8, max_cut=8, max_wet=25), 'sovereign_dais': dict(max_fill=10, max_cut=10, max_wet=30),
    # towns and cities: wide footprints, streets laid on rigid pieces
    'vesper_town': dict(max_fill=14, max_cut=14), 'frostfang_lodge': dict(max_fill=14, max_cut=14), 'dawn_bastion': dict(max_fill=14, max_cut=14),
    'vesper_castle': dict(max_fill=14, max_cut=14), 'bjornheim_steading': dict(max_fill=14, max_cut=14),
    'thorn_capital': dict(max_fill=16, max_cut=14), 'pale_necropolis': dict(max_fill=16, max_cut=14), 'cinder_forge_city': dict(max_fill=16, max_cut=14),
    'ashen_warcamp': dict(max_fill=16, max_cut=14), 'penitent_fortress': dict(max_fill=16, max_cut=14),
    # giants with a baked crag or a deep foundation tolerate more fill under the template
    'crimson_castle': dict(max_fill=24, max_cut=24), 'black_cathedral': dict(max_fill=18, max_cut=14), 'plague_asylum': dict(max_fill=18, max_cut=14),
    'gallows_fort': dict(max_fill=22, max_cut=16), 'witchfinder_spire': dict(max_fill=22, max_cut=16), 'bone_colosseum': dict(max_fill=22, max_cut=16),
    # phase 9: a Gehena court beside a blood lake had its west rooms open onto the liquid (seed 26012026: 11 of 22 chests not reachable on foot); at most 15% of the sampled columns may be lake
    'thorn_court': dict(max_fill=14, max_cut=12, max_wet=15),
    'drowned_abbey': dict(max_fill=16, max_cut=12, max_wet=70), 'ivory_colossus': dict(max_fill=18, max_cut=14), 'flesh_labyrinth': dict(max_fill=18, max_cut=14),
}
# structures that must never start over a lake, a river or a blood pool: `ground.dry` refuses a start with a liquid column over the ground at the
# chunk centre or four points 11 blocks round it (this replaces the old `noctis:dry_jigsaw` type of the realms pass)
DRY = {'pack_camp', 'moon_shrine', 'wolf_den', 'moonhowl_circle', 'thornhide_grove', 'ashen_warren', 'ashen_warcamp', 'penitent_monastery',
       'blood_ossuary', 'blood_font', 'vampire_graveyard'}
# Surface jigsaws that never had a beard (`terrain_adaptation: none`) yet stand on the land: the single camps and halls and the dungeons whose
# entrance building is on the surface. Laid at the height of one point they floated on every slope (tools/ground_probe.py), so they are grounded too;
# the survey and the fill follow only the columns the templates build at floor level, so the depths below are left alone. ferry_landing and
# bjorn_longship are meant to stand in the water and keep their own projection.
PLAIN = {'bloodmaw_camp', 'dawn_chapel', 'draugr_barrow', 'frost_longhouse', 'nightblade_hideout', 'strigoi_crypt', 'vesper_manor', 'silver_mine',
         'werewolf_den', 'glacial_catacombs', 'sunken_catacombs'}
# Structures at an absolute height (Nether, End): never surveyed or moved, only given something to stand on (`ground.anchor`): piers through air
# and lava, a hanging crag over the End void. They also generate in the last decoration step, so basalt columns, deltas and the like cannot grow
# through their rooms afterwards.
ANCHOR = {'basalt_prison': 'minecraft:blackstone', 'blood_citadel': 'minecraft:blackstone', 'bone_basilica': 'minecraft:blackstone',
          'cinder_forge': 'minecraft:blackstone', 'hunters_last_stand': 'minecraft:blackstone', 'vesper_blood_shrine': 'minecraft:blackstone',
          'vharn_citadel': 'minecraft:blackstone', 'astral_observatory': 'minecraft:end_stone', 'end_ossuary': 'minecraft:end_stone',
          'nyx_sanctum': 'minecraft:end_stone', 'void_cathedral': 'minecraft:end_stone', 'void_observatory': 'minecraft:end_stone'}
# Every dry structure generates in the last decoration step: trees, ground disks and blobs, lakes, springs, dripstone and basalt columns all ran
# after `surface_structures` and grew through walls and rooms. Only the three that stand in water keep their step.
WET = {'sunken_cathedral', 'bjorn_longship', 'ferry_landing'}


# the walking level inside, in template layers above the bottom of the start piece (strict_walk: with a floor round the walls at this level
# every chest is reached, but for a few sealed rooms); the End ones also get a causeway to the nearest island
DOOR = {'basalt_prison': 9, 'blood_citadel': 9, 'bone_basilica': 21, 'cinder_forge': 9, 'hunters_last_stand': 1, 'vesper_blood_shrine': 1,
        'vharn_citadel': 4, 'astral_observatory': 41, 'end_ossuary': 49, 'nyx_sanctum': 14, 'void_cathedral': 31, 'void_observatory': 10}
BRIDGE = {'astral_observatory', 'end_ossuary', 'nyx_sanctum', 'void_cathedral', 'void_observatory'}


# [x, z, dx, dz] in the start template, where the outermost wall is not the way in (the observatory's dome door, between two islands)
GATE = {'astral_observatory': [18, 35, 0, 1]}


def anchored(d, name):
    g = dict(layer=0, depth=40 if d.get('start_height', {}).get('absolute', 0) < 30 else 32, fallback=ANCHOR[name], anchor=True, door=DOOR[name])
    if name in BRIDGE:
        g['bridge'] = True
    if name in GATE:
        g['gate'] = GATE[name]
    out = dict(d)
    out['type'] = 'noctis:grounded'
    out['terrain_adaptation'] = 'none'
    out['step'] = 'top_layer_modification'
    out['ground'] = g
    return out


DEFAULT = dict(max_fill=14, max_cut=12, max_wet=60, pad=6, depth=40, quantile=0.5)
# Surface structures that keep a vanilla beard on purpose (absolute height in the Nether, the End or the sea). `--check` fails on any other beard, so a generator
# that writes a plain `minecraft:jigsaw` for a surface settlement (tools/towns.py did, and vesper_castle lost its grounding in phase 9) cannot pass unnoticed.
BEARD_KEPT = {'basalt_prison', 'blood_citadel', 'bone_basilica', 'cinder_forge', 'hunters_last_stand', 'nyx_sanctum', 'sunken_cathedral',
              'vesper_blood_shrine', 'vharn_citadel', 'void_observatory'}


def convertible(d, name=''):
    if d.get('type') == 'noctis:dry_jigsaw':  # retired type: same jigsaw fields, flooded-ground check now lives in `ground.dry`
        return d.get('step') == 'surface_structures' and isinstance(d.get('start_height'), dict) and 'absolute' in d['start_height']
    if d.get('type') != 'minecraft:jigsaw':
        return False
    projected = d.get('project_start_to_heightmap') == 'WORLD_SURFACE_WG' and isinstance(d.get('start_height'), dict) and 'absolute' in d['start_height']
    if name in PLAIN:
        return projected
    return projected and d.get('terrain_adaptation') in BEARDS and d.get('step') == 'surface_structures'


def convert(d, name):
    layer = -int(d['start_height']['absolute'])
    out = dict(d)
    out['type'] = 'noctis:grounded'
    out['terrain_adaptation'] = 'none'
    g = dict(DEFAULT)
    g.update(LIMITS.get(name, {}))
    g['layer'] = max(0, layer)
    if name in DRY:
        g['dry'] = True
    out['ground'] = g
    return out


def ground_json(d, name):
    """The JSON a generator should write for a surface jigsaw: grounded with the limits of `name` and the water setting of tools/waterproof.py.
    Anything that is not a convertible surface jigsaw comes back unchanged (it only gets the waterproof field). tools/towns.py calls this when it writes a settlement."""
    out = anchored(d, name) if name in ANCHOR else convert(d, name) if convertible(d, name) else dict(d)
    if name not in WET:
        out['step'] = 'top_layer_modification'
    if name not in {'bjorn_longship', 'ferry_landing', 'drowned_abbey', 'sunken_cathedral'}:
        out['liquid_settings'] = 'ignore_waterlogging'
    return out


def main():
    dry = '--dry' in sys.argv
    check = '--check' in sys.argv
    changed, rows, bad = 0, [], []
    for f in sorted(DIR.glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        if f.stem not in WET:
            want = anchored(d, f.stem) if f.stem in ANCHOR else dict(d, step='top_layer_modification')
            if want != d:
                if check:
                    bad.append(f.stem + ' (not anchored or not generated last)')
                elif not dry:
                    f.write_text(json.dumps(want, indent=2), encoding='utf-8')
                d = want
                changed += 1
        if f.stem in ANCHOR:
            rows.append((f.stem, 'anchored ' + ANCHOR[f.stem], 0, 0, 0, 0))
            continue
        if d.get('type') == 'noctis:grounded':
            g = dict(DEFAULT)
            g.update(LIMITS.get(f.stem, {}))
            g['layer'] = d['ground']['layer']
            if f.stem in DRY:
                g['dry'] = True
            if d['ground'] != g or d.get('terrain_adaptation') != 'none':
                if check:
                    bad.append(f.stem + ' (ground limits differ from LIMITS)')
                d['ground'] = g
                d['terrain_adaptation'] = 'none'
                if not dry and not check:
                    f.write_text(json.dumps(d, indent=2), encoding='utf-8')
                changed += 1
            rows.append((f.stem, 'grounded', g['layer'], g['max_fill'], g['max_cut'], g['max_wet']))
            continue
        if convertible(d, f.stem):
            bad.append(f.stem)
            nd = convert(d, f.stem)
            if not dry and not check:
                f.write_text(json.dumps(nd, indent=2), encoding='utf-8')
            changed += 1
            g = nd['ground']
            rows.append((f.stem, 'converted', g['layer'], g['max_fill'], g['max_cut'], g['max_wet']))
        elif d.get('terrain_adaptation') in BEARDS:
            if f.stem not in BEARD_KEPT:
                bad.append(f.stem + ' (beard on a structure that is not in BEARD_KEPT)')
            rows.append((f.stem, 'beard kept (' + ('absolute height' if d.get('project_start_to_heightmap') is None else str(d.get('project_start_to_heightmap'))) + ')', 0, 0, 0, 0))
    for r in rows:
        print('%-24s %-34s layer %3d fill %2d cut %2d wet %2d' % r)
    print(len(rows), 'listed,', changed, 'changed')
    if check:
        if bad:
            print('FAIL: surface structures not grounded (run tools/grounding.py, or add the id to BEARD_KEPT):', ', '.join(bad))
            sys.exit(1)
        print('ok: no surface structure uses a terrain beard')


if __name__ == '__main__':
    main()
