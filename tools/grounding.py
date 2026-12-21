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
DEFAULT = dict(max_fill=14, max_cut=12, max_wet=60, pad=6, depth=40, quantile=0.5)


def convertible(d):
    if d.get('type') == 'noctis:dry_jigsaw':  # retired type: same jigsaw fields, flooded-ground check now lives in `ground.dry`
        return d.get('step') == 'surface_structures' and isinstance(d.get('start_height'), dict) and 'absolute' in d['start_height']
    if d.get('type') != 'minecraft:jigsaw':
        return False
    return (d.get('terrain_adaptation') in BEARDS and d.get('project_start_to_heightmap') == 'WORLD_SURFACE_WG'
            and d.get('step') == 'surface_structures' and isinstance(d.get('start_height'), dict) and 'absolute' in d['start_height'])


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


def main():
    dry = '--dry' in sys.argv
    check = '--check' in sys.argv
    changed, rows, bad = 0, [], []
    for f in sorted(DIR.glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        if d.get('type') == 'noctis:grounded':
            g = dict(DEFAULT)
            g.update(LIMITS.get(f.stem, {}))
            g['layer'] = d['ground']['layer']
            if f.stem in DRY:
                g['dry'] = True
            if d['ground'] != g or d.get('terrain_adaptation') != 'none':
                d['ground'] = g
                d['terrain_adaptation'] = 'none'
                if not dry and not check:
                    f.write_text(json.dumps(d, indent=2), encoding='utf-8')
                changed += 1
            rows.append((f.stem, 'grounded', g['layer'], g['max_fill'], g['max_cut'], g['max_wet']))
            continue
        if convertible(d):
            bad.append(f.stem)
            nd = convert(d, f.stem)
            if not dry and not check:
                f.write_text(json.dumps(nd, indent=2), encoding='utf-8')
            changed += 1
            g = nd['ground']
            rows.append((f.stem, 'converted', g['layer'], g['max_fill'], g['max_cut'], g['max_wet']))
        elif d.get('terrain_adaptation') in BEARDS:
            rows.append((f.stem, 'beard kept (' + ('absolute height' if d.get('project_start_to_heightmap') is None else str(d.get('project_start_to_heightmap'))) + ')', 0, 0, 0, 0))
    for r in rows:
        print('%-24s %-34s layer %3d fill %2d cut %2d wet %2d' % r)
    print(len(rows), 'listed,', changed, 'changed')
    if check:
        if bad:
            print('FAIL: surface structures still on a terrain beard:', ', '.join(bad))
            sys.exit(1)
        print('ok: no surface structure uses a terrain beard')


if __name__ == '__main__':
    main()
