"""Realms pass (docs/REALMS.md): who lives where. The Limiar is the werewolves' homeland, Gehena the vampires'.

    python tools/realms.py

Runs after tools/limiar_world.py, tools/gehena_world.py, tools/towns.py and tools/spacing.py (it only rewrites data they own, so it is the last word
and is idempotent):

* the werewolf packs that walk the Limiar (biome modifiers `limiar_pack_*`);
* where the wolf and hunter holds stand (biome tags `has_structure/*`) and the Limiar's wolf structure sets with their exclusions.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'src/main/resources/data/noctis'


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf8')


# ---------------------------------------------------------------- 1. werewolf packs in the Limiar
PACKS = {
    'young_werewolf': (['pale_heath', 'shrine_downs', 'wraith_moors', 'silverwood', 'moon_pinewood', 'fang_thicket', 'rootfall', 'mist_grove'], 14, 2, 4),
    'wild_werewolf': (['silverwood', 'wraith_moors', 'glass_cliffs', 'moon_pinewood', 'fang_thicket', 'rootfall'], 10, 1, 2),
    'scarred_werewolf': (['wraith_moors', 'glass_cliffs', 'silverwood', 'fang_thicket', 'rootfall'], 5, 1, 1),
    'packlord_werewolf': (['wraith_moors', 'silverwood', 'fang_thicket', 'rootfall'], 1, 1, 1),
}


def packs():
    for kind, (biomes, w, lo, hi) in PACKS.items():
        put(D / 'neoforge/biome_modifier' / f'limiar_pack_{kind}.json', {
            'type': 'neoforge:add_spawns', 'biomes': ['noctis:' + b for b in biomes],
            'spawners': {'type': 'noctis:' + kind, 'weight': w, 'minCount': lo, 'maxCount': hi}})


# ---------------------------------------------------------------- 2. where the holds stand
S = D / 'worldgen/structure_set'
TAGS = D / 'tags/worldgen/biome/has_structure'
LIMIAR_HOLDS = {   # structure -> Limiar biomes. Oona, Hesper and Dagan sit in the borderland; the Ashen warcamp is the pack hold
    'moonhowl_circle': ['pale_heath', 'shrine_downs', 'moon_pinewood'],
    'thornhide_grove': ['silverwood', 'rootfall', 'mist_grove'],
    'ashen_warren': ['wraith_moors', 'glass_cliffs', 'fang_thicket'],
    'ashen_warcamp': ['wraith_moors', 'pale_heath', 'glass_cliffs', 'fang_thicket'],
}
OVERWORLD_PENITENT = ['badlands', 'eroded_badlands', 'wooded_badlands', 'desert', 'savanna', 'savanna_plateau']
# The Limiar's order (tools/spacing.py keeps dais, sanctuaries and sites; the rest is ranked here). Radius in chunks, 12 minimum clear of every set above.
LIMIAR_RANK = [('limiar_dais', 14), ('limiar_sanctuaries', 12), ('limiar_sites', 12), ('ashen_warcamp', 13), ('ashen_warren', 12), ('moonhowl_circle', 12),
               ('thornhide_grove', 12), ('limiar_packs', 10)]
LIMIAR_SPACING = {'ashen_warcamp': (96, 60, 51740010), 'ashen_warren': (80, 48, None), 'moonhowl_circle': (72, 44, None), 'thornhide_grove': (72, 44, None),
                  'limiar_packs': (52, 30, None)}


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


EXTRA_SPAWNS = {   # the other Limiar kinds follow the forests too (file -> forests added)
    'limiar_lantern_moth_silverwood': ['mist_grove', 'rootfall'], 'limiar_silver_stag': ['moon_pinewood', 'mist_grove'],
    'limiar_mirror_double_heath': ['fang_thicket'], 'limiar_mist_weaver_marsh': ['mist_grove']}


def forest_spawns():
    for f, extra in EXTRA_SPAWNS.items():
        p = D / 'neoforge/biome_modifier' / (f + '.json')
        d = read(p)
        d['biomes'] = list(dict.fromkeys(d['biomes'] + ['noctis:' + b for b in extra]))
        put(p, d)


def holds():
    for name, biomes in LIMIAR_HOLDS.items():
        put(TAGS / (name + '.json'), {'values': [{'id': 'noctis:' + b, 'required': False} for b in biomes]})
    # the warcamp leaves Gehena's cities and has a set of its own
    gc = S / 'gehena_cities.json'
    d = read(gc)
    d['structures'] = [m for m in d['structures'] if m['structure'] not in ('noctis:ashen_warcamp', 'noctis:penitent_fortress')]
    gc.write_text(json.dumps(d, indent=2), encoding='utf-8')
    put(S / 'ashen_warcamp.json', {'structures': [{'structure': 'noctis:ashen_warcamp', 'weight': 1}],
                                   'placement': {'type': 'noctis:spread', 'spacing': 96, 'separation': 60, 'salt': 51740010}})
    for name, (sp, sep, _) in LIMIAR_SPACING.items():
        f = S / (name + '.json')
        d = read(f)
        d['placement'].update({'type': 'noctis:spread', 'spacing': sp, 'separation': sep})
        d['placement'].pop('exclusion_zone', None)
        i = [n for n, _ in LIMIAR_RANK].index(name)
        d['placement']['exclusions'] = [{'other_set': 'noctis:' + o, 'chunk_count': min(16, max(r, rr))} for o, rr in LIMIAR_RANK[:i] for r in [dict(LIMIAR_RANK)[name]]]
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')
    # Gehena's ranking no longer names the warren; Gehena keeps clear of nothing it does not hold
    for f in ('seraph_gate', 'sunken_cathedral', 'dynasties', 'velvet_caravan', 'giants_gehena'):
        g = S / (f + '.json')
        if not g.exists():
            continue
        d = read(g)
        ex = d['placement'].get('exclusions')
        if ex:
            d['placement']['exclusions'] = [e for e in ex if e['other_set'] not in ('noctis:ashen_warren', 'noctis:penitent_monastery')]
            if not d['placement']['exclusions']:
                del d['placement']['exclusions']
            g.write_text(json.dumps(d, indent=2), encoding='utf-8')
    # the Penitent Order is the Overworld's: the monastery stands in its dry lands
    put(TAGS / 'penitent_monastery.json', {'values': [{'id': 'minecraft:' + b, 'required': False} for b in OVERWORLD_PENITENT]})
    f = S / 'penitent_monastery.json'
    d = read(f)
    d['placement'].update({'type': 'noctis:spread', 'spacing': 72, 'separation': 40})
    d['placement'].pop('exclusions', None)
    f.write_text(json.dumps(d, indent=2), encoding='utf-8')


DRY = ['pack_camp', 'moon_shrine', 'wolf_den', 'moonhowl_circle', 'thornhide_grove', 'ashen_warren', 'ashen_warcamp', 'penitent_monastery',
       'blood_ossuary', 'blood_font', 'vampire_graveyard']


# The round pads of the wolf structures (tools/limiar_wolves.py: layer = G, radius = the mask of t.terrain). DryJigsaw shapes the ground round them.
PADS = {'pack_camp': dict(layer=3, radius=13.6, top='noctis:gloam_loam', body='noctis:gloam_loam', deep='noctis:gloamstone'),
        'moon_shrine': dict(layer=3, radius=12.4, top='noctis:silverwood_duff', body='noctis:gloam_loam', deep='noctis:gloamstone'),
        'wolf_den': dict(layer=3, radius=13.0, top='noctis:silverwood_duff', body='noctis:gloam_loam', deep='noctis:gloamstone')}


def dry():
    """These structures never start over water or blood: type `noctis:dry_jigsaw` (DryJigsaw.java) is a jigsaw with a flooded-ground check."""
    for n in DRY:
        f = D / 'worldgen/structure' / (n + '.json')
        d = read(f)
        if d['type'] == 'minecraft:jigsaw':
            d['type'] = 'noctis:dry_jigsaw'
        if n in PADS:
            d['pad'] = dict(margin=14, slope=0.8, max_drop=12, **PADS[n])
            d['terrain_adaptation'] = 'none'   # the beard would hang slabs of terrain under the pad; DryJigsaw's PadPiece shapes the ground instead
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')


def ruins():
    """The vampire ruins rank last in Gehena: 12 chunks clear of every other Gehena set (tools/spacing.py ranks the rest)."""
    f = S / 'gehena_ruins.json'
    d = read(f)
    d['placement'].update({'spacing': 48, 'separation': 28})
    d['placement']['exclusions'] = [{'other_set': 'noctis:' + o, 'chunk_count': r} for o, r in
                                    [('gehena_cities', 14), ('giants_gehena', 13), ('seraph_gate', 12), ('sunken_cathedral', 12), ('dynasties', 12), ('velvet_caravan', 12)]]
    f.write_text(json.dumps(d, indent=2), encoding='utf-8')


def main():
    packs()
    forest_spawns()
    holds()
    ruins()
    dry()
    print('realms pass done')


if __name__ == '__main__':
    main()
