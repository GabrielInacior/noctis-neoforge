"""Structure rarity, in one place: the spacing and separation (in chunks) of every Noctis structure
set and the placement type that applies the player's settings (config/noctis-common.toml).

The numbers are about 1.6 times the first-pass values, so Noctis structures are rarer and further
apart than before: roughly as rare as vanilla temples, villages and outposts together. Generators
write their own structure sets, so this runs after them (see tools/generate.py) and is safe to run
twice. Players can scale all of it with `structureSpacing` and `structureChance` in the config.

    python tools/spacing.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETS = ROOT / 'src/main/resources/data/noctis/worldgen/structure_set'
# structure set -> (spacing, separation) in chunks
TABLE = {
    'arcanum_observatory': (61, 22),
    'ashen_warren': (35, 14),
    'bjorn_longship': (38, 14),
    'bjornheim_mead_hall': (58, 24),
    'bloodmaw_camp': (64, 26),
    'citadels': (26, 14),
    'dawn_chapel': (70, 29),
    'depths_overworld': (83, 42),
    'dominions': (83, 38),
    'draugr_barrow': (58, 19),
    'dynasties': (26, 14),
    'frost_longhouse': (64, 26),
    'gehena_cities': (102, 51),
    'giants_end': (48, 24),
    'giants_gehena': (51, 26),
    'giants_nether': (58, 29),
    'giants_overworld': (70, 35),
    'gunwarden_watchtower': (58, 19),
    'hunters_last_stand': (38, 13),
    'lantern_hospice': (58, 24),
    'lilin_spire': (58, 19),
    'moonhowl_circle': (54, 19),
    'nightblade_hideout': (54, 19),
    'nyx_sanctum': (45, 19),
    'penitent_monastery': (35, 14),
    'sanctuaries': (16, 8),
    'seraph_gate': (70, 32),
    'strigoi_crypt': (64, 26),
    'sunken_cathedral': (38, 16),
    'thornhide_grove': (58, 19),
    'velvet_caravan': (58, 24),
    'vesper_blood_shrine': (42, 13),
    'vesper_manor': (70, 29),
    'vharn_citadel': (54, 22),
    'void_observatory': (29, 10),
    'winter_moot': (58, 24),
    'witchfinder_pyre': (64, 26),
}
# Sets that did not exist when the table was written get the same 1.6x treatment, once, from their own numbers.
FACTOR = 1.6


def main():
    for f in sorted(SETS.glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        p = d['placement']
        if f.stem in TABLE:
            p['spacing'], p['separation'] = TABLE[f.stem]
        elif p.get('type') != 'noctis:spread':
            p['spacing'] = round(p['spacing'] * FACTOR)
            p['separation'] = min(round(p['separation'] * FACTOR), p['spacing'] - 4)
            print('new set scaled:', f.stem, p['spacing'], p['separation'])
        p['type'] = 'noctis:spread'
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')
    print(len(list(SETS.glob('*.json'))), 'structure sets set to noctis:spread')


if __name__ == '__main__':
    main()
