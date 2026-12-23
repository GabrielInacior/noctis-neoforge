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
    'ashen_warren': (44, 24),
    'bjorn_longship': (38, 14),
    'bjornheim_mead_hall': (58, 24),
    'bloodmaw_camp': (64, 26),
    'citadels': (26, 14),
    'dawn_chapel': (70, 29),
    'depths_overworld': (83, 42),
    'dominions': (56, 26),  # was 83 / 38: frostfang_lodge was not found within 14 km on one of three seeds
    'draugr_barrow': (58, 19),
    'dynasties': (48, 30),
    'frost_longhouse': (64, 26),
    'gehena_cities': (70, 44),
    'giants_end': (48, 24),
    'giants_gehena': (64, 40),
    'giants_nether': (58, 29),
    'giants_overworld': (70, 35),
    'gunwarden_watchtower': (58, 19),
    'hunters_last_stand': (38, 13),
    'lantern_hospice': (58, 24),
    # The Limiar (docs/LIMIAR.md): sparse and quiet. Cells per 100 x 100 chunks: 0.61, 1.29 and 1.09 before the biome test.
    'limiar_dais': (108, 72),
    'limiar_sanctuaries': (66, 42),
    'limiar_sites': (84, 56),
    'lilin_spire': (58, 19),
    'moonhowl_circle': (54, 19),
    'nightblade_hideout': (54, 19),
    'nyx_sanctum': (45, 19),
    'penitent_monastery': (44, 24),
    'sanctuaries': (22, 11),   # was 16 / 8 while the Limiar held them; now Overworld-only (winter_lodge, scarlet_belfry, ember_bastion)
    'seraph_gate': (72, 44),
    'strigoi_crypt': (64, 26),
    'sunken_cathedral': (56, 34),
    'thornhide_grove': (58, 19),
    'velvet_caravan': (58, 24),
    # the vampire seats live in the dark woods only: their own small set, or the biome test leaves next to none
    'vesper_dominion': (34, 14),
    'vesper_blood_shrine': (42, 13),
    'vesper_manor': (70, 29),
    'vharn_citadel': (54, 22),
    'void_observatory': (29, 10),
    'winter_moot': (58, 24),
    'witchfinder_pyre': (64, 26),
}
# Gehena: a strict ranking, from the sets that matter most to the ones that matter least. Every set keeps clear of all the
# sets above it (`exclusions`, br.noctis.Spread), so no two Gehena structures stand closer than 12 chunks, and 16 chunks
# from a megacity. The radius is in chunks and includes the footprint of the bigger structure (a city reaches ~7 chunks).
# Order, radius: megacities and fortresses, giant dungeons, court seats, hunter gates, sunken cathedral. (The warren and the monastery left
# Gehena in the realms pass: the warren is the Limiar's, the monastery the Overworld's; tools/realms.py ranks the Limiar holds.)
# The ranking must stay acyclic. velvet_caravan is shared with the Overworld, so it keeps its own exclusion zone too; a set
# that exists only in Gehena is not part of the Overworld's generator state, so these exclusions cost the Overworld nothing.
GEHENA_RANK = [('gehena_cities', 14), ('giants_gehena', 13), ('seraph_gate', 12),
               ('sunken_cathedral', 12), ('dynasties', 12), ('velvet_caravan', 12)]
# The Limiar: the Sovereign dais outranks the Seal sites (vigil_chapel, moon_circle), which outrank the ferry landings, shrines and ruins. Every set keeps
# 12 chunks (14 from the dais) clear of all the sets above it, so no two Limiar structures stand closer than 12 chunks. These sets exist only in the
# Limiar's generator state, so the exclusions cost the Overworld nothing.
LIMIAR_RANK = [('limiar_dais', 14), ('limiar_sanctuaries', 12), ('limiar_sites', 12)]
# Overworld sets that moved out of the Limiar also keep clear of the towns of `dominions` (a vanilla exclusion_zone holds one set only).
# (Superseded by OVERWORLD_RANK below, which holds the dominions exclusion for every set.)
# The Overworld: the same ranking idea, with the vanilla village, outpost, temple and portal sets on top (their JSON is not ours to edit, so every
# Noctis set keeps clear of them). A measured census (tools/GenScan, 2472 starts over 520x520 chunks) found 172 piece overlaps and 442 box
# overlaps before this table: Ember Bastions inside villages, a Black Cathedral on a catacomb, a Hunter Village on a Witchfinder Pyre.
# Each entry is (set, half the footprint in chunks, from the census: the 90th percentile of the measured bounding boxes). Two sets keep ra + rb chunks apart (capped at 14); a set keeps clear of every set listed
# before it. Underground sets (depths_overworld) only keep clear of what stands over them. The ranking must stay acyclic.
VANILLA_OVERWORLD = [('minecraft:villages', 5), ('minecraft:pillager_outposts', 3), ('minecraft:woodland_mansions', 4), ('minecraft:trail_ruins', 3),
                     ('minecraft:desert_pyramids', 1), ('minecraft:jungle_temples', 1), ('minecraft:ruined_portals', 1)]
OVERWORLD_RANK = [('giants_overworld', 5), ('dominions', 6), ('vesper_dominion', 5), ('citadels', 4), ('depths_overworld', 5), ('sanctuaries', 3),
                  ('bloodmaw_camp', 2), ('witchfinder_pyre', 3), ('gunwarden_watchtower', 2), ('dawn_chapel', 2), ('bjornheim_mead_hall', 5),
                  ('vesper_manor', 2), ('lantern_hospice', 2), ('strigoi_crypt', 2), ('frost_longhouse', 2), ('winter_moot', 2),
                  ('penitent_monastery', 3), ('nightblade_hideout', 2), ('draugr_barrow', 2), ('lilin_spire', 2),
                  ('arcanum_observatory', 3), ('bjorn_longship', 2), ('velvet_caravan', 2)]
UNDERGROUND = {'depths_overworld'}
# these vanilla sets have no dark forest: their candidate chunks would only thin out vesper_dominion for nothing
NEVER_IN_DARK_WOODS = {'minecraft:villages', 'minecraft:pillager_outposts', 'minecraft:desert_pyramids', 'minecraft:jungle_temples'}
SHARED = {'velvet_caravan'}  # also stands in Gehena, where the vanilla sets are not part of the world: no vanilla exclusions for it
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
    gehena_exclusions()
    limiar_exclusions()
    overworld_exclusions()
    acyclic()
    print(len(list(SETS.glob('*.json'))), 'structure sets set to noctis:spread')


def acyclic():
    """A loop of exclusion zones recurses until the server's stack is gone (dungeons.py writes one for the giant sets: run this after it)."""
    g = {}
    for f in SETS.glob('*.json'):
        p = json.loads(f.read_text(encoding='utf-8'))['placement']
        zones = p.get('exclusions', []) + ([p['exclusion_zone']] if 'exclusion_zone' in p else [])
        g['noctis:' + f.stem] = [z['other_set'] for z in zones]

    def walk(n, path):
        assert n not in path, 'exclusion zones loop: ' + ' -> '.join(path[path.index(n):] + [n])
        for m in g.get(n, []):
            walk(m, path + [n])

    for n in g:
        walk(n, [])


def gehena_exclusions():
    for i, (name, radius) in enumerate(GEHENA_RANK):
        f = SETS / (name + '.json')
        d = json.loads(f.read_text(encoding='utf-8'))
        p = d['placement']
        if name != 'velvet_caravan':
            p.pop('exclusion_zone', None)
        p.pop('exclusions', None)
        if i:
            p['exclusions'] = [{'other_set': 'noctis:' + other, 'chunk_count': min(16, max(radius, r))} for other, r in GEHENA_RANK[:i]]
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')


def limiar_exclusions():
    for i, (name, radius) in enumerate(LIMIAR_RANK):
        f = SETS / (name + '.json')
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding='utf-8'))
        p = d['placement']
        p.pop('exclusion_zone', None)
        p.pop('exclusions', None)
        if i:
            p['exclusions'] = [{'other_set': 'noctis:' + other, 'chunk_count': min(16, max(radius, r))} for other, r in LIMIAR_RANK[:i]]
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')


def overworld_exclusions():
    ranked = {n for n, _ in OVERWORLD_RANK}
    for i, (name, radius) in enumerate(OVERWORLD_RANK):
        f = SETS / (name + '.json')
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding='utf-8'))
        p = d['placement']
        p.pop('exclusion_zone', None)
        # keep what is not ours to rebuild: the Gehena exclusions of velvet_caravan
        keep = [e for e in p.get('exclusions', []) if e['other_set'].startswith('noctis:') and e['other_set'][len('noctis:'):] not in ranked]
        out = []
        if name not in UNDERGROUND and name not in SHARED:
            out += [{'other_set': other, 'chunk_count': min(14, max(5, radius + r))} for other, r in VANILLA_OVERWORLD
                    if not (name == 'vesper_dominion' and other in NEVER_IN_DARK_WOODS)]
        for other, r in OVERWORLD_RANK[:i]:
            if other in UNDERGROUND or (name in UNDERGROUND and other not in ('giants_overworld', 'dominions', 'vesper_dominion', 'citadels')):
                continue
            out.append({'other_set': 'noctis:' + other, 'chunk_count': min(14, max(5, radius + r))})
        p['exclusions'] = keep + out
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
