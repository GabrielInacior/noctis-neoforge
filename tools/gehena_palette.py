"""Gehena structure palettes: remap the vanilla terrain and building blocks left in the seven Gehena
templates to the Noctis blocks of the biome each structure stands in.

Run from the repository root, LAST in tools/generate.py (after tools/structures.py writes the templates):
    python tools/gehena_palette.py
Edits src/main/resources/data/noctis/structure/<name>.nbt in place (gzip, mtime 0). Idempotent: a second
run finds nothing to change. Block properties (axis, facing, half, shape, type, layers, waterlogged...)
are kept when the target block has them. Functional and furnishing blocks (chests, lanterns, candles,
doors, chains, iron bars, glass, beds, carpets, wool, walls and fences without a Noctis twin, metal
blocks) are left alone; the script prints what it kept so the list can be reviewed.
"""
from collections import Counter
from pathlib import Path
import gzip
import io
import json
import re

import nbtlib as n

ROOT = Path(__file__).resolve().parents[1]
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
STATES = ROOT / 'src/main/resources/assets/noctis/blockstates'

# Biome kits: stone, masonry, soils, loose ground, mud, gravel and wood.
KITS = {
    'thornlands': dict(stone='rosestone', bricks='rosestone_bricks', sod='thorn_sod', loam='rose_loam', sand='blood_sand',
                       gravel='ember_gravel', mud='blood_mud', wood='thornwood', plant='crimson_fern'),
    'ivory_wastes': dict(stone='ivorite', bricks='ivorite_bricks', sod='pale_sod', loam='pale_loam', sand='bone_sand',
                         gravel='bone_sand', mud='silver_loam', wood='bonewood', plant='pale_thistle'),
    'ember_fen': dict(stone='cinderslate', bricks='cinderslate_bricks', sod='cinder_sod', loam='char_loam', sand='ember_gravel',
                      gravel='ember_gravel', mud='char_loam', wood='cinderwood', plant='ash_fern'),
    'glacier_of_sorrow': dict(stone='rimeslate', bricks='rimeslate_bricks', sod='rime_snow_block', loam='pale_loam', sand='bone_sand',
                              gravel='bone_sand', mud='pale_loam', wood='frostpine', plant='frost_lichen'),
    'penitent_dunes': dict(stone='dunesandstone', bricks='dunesandstone_bricks', sod='pale_sod', loam='pale_loam', sand='dune_sand',
                           gravel='salt_sand', mud='pale_loam', wood='dunecypress', plant='penitent_sage'),
    'sanguine_sea': dict(stone='bloodcoral_rock', bricks='bloodcoral_rock_bricks', sod='gore_sod', loam='charnel_loam', sand='blood_sand',
                         gravel='bone_sand', mud='blood_mud', wood='thornwood', plant='veinkelp_tuft'),
}
# Each structure takes the kit of the biome it is placed in (the first biome of its has_structure tag).
STRUCTURES = {'thorn_court': 'thornlands', 'ivory_keep': 'ivory_wastes', 'cinder_palace': 'ember_fen', 'ashen_warren': 'glacier_of_sorrow',
              'penitent_monastery': 'penitent_dunes', 'sunken_cathedral': 'sanguine_sea', 'seraph_gate': 'ivory_wastes'}

# Fixed replacements shared by every kit.
COMMON = {
    'obsidian': 'gloomglass', 'crying_obsidian': 'weeping_gloomglass', 'blackstone': 'nightstone', 'polished_blackstone': 'polished_nightstone',
    'gilded_blackstone': 'gilded_nightstone', 'polished_blackstone_bricks': 'polished_nightstone', 'cracked_polished_blackstone_bricks': 'nightstone',
    'chiseled_polished_blackstone': 'gilded_nightstone', 'basalt': 'ashen_basalt', 'polished_basalt': 'polished_ashen_basalt',
    'smooth_basalt': 'smooth_ashen_basalt', 'magma_block': 'ember_magma', 'deepslate': 'abyssal_slate', 'cobbled_deepslate': 'cobbled_abyssal_slate',
    'cobblestone': 'cobbled_abyssal_slate', 'mossy_cobblestone': 'cobbled_abyssal_slate', 'red_sand': 'blood_sand', 'mud': 'blood_mud',
    'soul_sand': 'ash_sand', 'soul_soil': 'ash_sand', 'white_concrete_powder': 'salt_sand', 'light_gray_concrete_powder': 'salt_sand',
    'snow_block': 'rime_snow_block', 'powder_snow': 'rime_snow_block', 'snow': 'rime_snow', 'ice': 'sorrow_ice', 'packed_ice': 'packed_sorrow_ice',
    'blue_ice': 'wailing_ice', 'bone_block': 'bone_mass', 'calcite': 'ivorite', 'quartz_pillar': 'ivorite', 'chiseled_quartz_block': 'ivorite_bricks',
    'quartz_block': 'ivorite_bricks', 'white_concrete': 'ivorite', 'amethyst_block': 'pale_crystal_block', 'shroomlight': 'vein_crystal_block',
    'sea_lantern': 'pale_crystal_block', 'nether_wart_block': 'flesh_block', 'sandstone': 'dunesandstone', 'smooth_sandstone': 'dunesandstone_bricks',
    'cut_sandstone': 'dunesandstone_bricks', 'chiseled_sandstone': 'dunesandstone_bricks', 'red_sandstone': 'bloodcoral_rock',
    'nether_sprouts': 'thorn_bramble', 'crimson_roots': 'crimson_fern', 'warped_roots': 'ash_fern', 'dead_bush': 'penitent_sage',
    'vine': 'grave_moss', 'fire_coral_block': 'bloodcoral_rock', 'brain_coral_block': 'bloodcoral_rock', 'tube_coral_block': 'bloodcoral_rock',
    'bubble_coral_block': 'bloodcoral_rock', 'horn_coral_block': 'bloodcoral_rock', 'pointed_dripstone': 'blood_stalactite',
}
# Underwater vegetation with no waterloggable Noctis twin becomes blood (Gehena has no water); floating pads become air.
TO_WATER = {'kelp', 'kelp_plant', 'seagrass', 'tall_seagrass', 'sea_pickle', 'fire_coral', 'brain_coral', 'tube_coral', 'bubble_coral', 'horn_coral',
            'fire_coral_fan', 'brain_coral_fan', 'tube_coral_fan', 'bubble_coral_fan', 'horn_coral_fan'}
TO_AIR = {'lily_pad'}
WOODS = ('oak', 'spruce', 'birch', 'jungle', 'acacia', 'dark_oak', 'mangrove', 'cherry', 'pale_oak', 'crimson', 'warped', 'bamboo')
STONELIKE = {'stone', 'tuff', 'andesite', 'granite', 'diorite', 'netherrack', 'end_stone', 'dripstone_block', 'terracotta'}
POLISHED = {'polished_andesite', 'polished_granite', 'polished_diorite', 'stone_bricks', 'mossy_stone_bricks', 'cracked_stone_bricks',
            'chiseled_stone_bricks', 'tuff_bricks', 'polished_tuff', 'chiseled_tuff', 'chiseled_tuff_bricks', 'red_nether_bricks',
            'chiseled_nether_bricks', 'nether_bricks', 'deepslate_bricks', 'deepslate_tiles', 'mud_bricks', 'bricks', 'prismarine_bricks'}
SODS = {'grass_block', 'podzol', 'mycelium', 'crimson_nylium', 'warped_nylium', 'moss_block', 'pale_moss_block'}
LOAMS = {'dirt', 'coarse_dirt', 'rooted_dirt', 'farmland', 'dirt_path'}


def target(name, kit):
    """Noctis id for a vanilla block id (without namespace) in a biome kit, or None to keep it."""
    k = KITS[kit]
    if name in COMMON:
        return COMMON[name]
    if name in TO_WATER:
        return 'noctis:blood'
    if name in TO_AIR:
        return 'minecraft:air'
    if name in STONELIKE:
        return k['stone']
    if name in POLISHED:
        return k['bricks']
    if name in SODS:
        return k['sod']
    if name in LOAMS:
        return k['loam']
    if name == 'sand':
        return k['sand']
    if name == 'gravel':
        return k['gravel']
    if name == 'clay':
        return k['mud']
    if name in ('short_grass', 'fern', 'tall_grass', 'large_fern'):
        return k['plant']
    m = re.fullmatch(r'(stone_brick|polished_blackstone_brick|nether_brick|red_nether_brick|sandstone|smooth_sandstone|cut_sandstone|'
                     r'polished_granite|polished_diorite|polished_andesite|tuff_brick|deepslate_brick|cobblestone|stone|mossy_stone_brick)_(stairs|slab)', name)
    if m:
        return k['bricks'].replace('_bricks', '_brick_') + m.group(2)
    for w in WOODS:
        for suffix, ours in (('_planks', '_planks'), ('_log', '_log'), ('_wood', '_log'), ('_stem', '_log'), ('_hyphae', '_log'),
                             ('_stairs', '_stairs'), ('_slab', '_slab'), ('_leaves', '_leaves')):
            if name == w + suffix or name == 'stripped_' + w + suffix:
                base = ('stripped_' if name.startswith('stripped_') and ours == '_log' else '') + k['wood'] + ours
                return base
    return None


def props_of(noctis_id):
    """Property names the target block supports, read from its blockstate variants (plus implicit ones)."""
    if noctis_id.startswith('minecraft:'):
        return set()
    if noctis_id == 'noctis:blood':
        return {'level'}
    p = STATES / (noctis_id + '.json')
    keys = set()
    if p.exists():
        for variant in json.loads(p.read_text(encoding='utf-8')).get('variants', {}):
            for kv in filter(None, variant.split(',')):
                keys.add(kv.split('=')[0])
    if noctis_id.endswith(('_stairs', '_slab')):
        keys.add('waterlogged')
    if noctis_id.endswith('_leaves'):
        keys |= {'distance', 'persistent', 'waterlogged'}
    return keys


def remap(name):
    path = STRUCT / (name + '.nbt')
    f = n.load(path)
    kit = STRUCTURES[name]
    palette = f['palette']
    used = Counter(int(b['state']) for b in f['blocks'])
    changed, kept = Counter(), Counter()
    for i, st in enumerate(palette):
        full = str(st['Name'])
        if 'Properties' in st and str(st['Properties'].get('waterlogged', '')) == 'true':  # blood cannot waterlog a block
            st['Properties']['waterlogged'] = n.String('false')
            changed['waterlogged -> dry'] += used[i]
        if full == 'minecraft:water':  # every water source and flow becomes blood, same level
            palette[i] = n.Compound(Name=n.String('noctis:blood'), Properties=n.Compound({'level': n.String(str(st.get('Properties', {}).get('level', '0')))}))
            changed['water -> blood'] += used[i]
            continue
        if not full.startswith('minecraft:'):
            continue
        vid = full[10:]
        new = target(vid, kit)
        if new is None:
            if vid not in ('air', 'lava', 'fire', 'cave_air', 'structure_void', 'jigsaw'):
                kept[vid] += used[i]
            continue
        nid = new if ':' in new else 'noctis:' + new
        allowed = props_of(new)
        props = {k: str(v) for k, v in st.get('Properties', {}).items() if k in allowed}
        if nid == 'noctis:blood':
            props = {'level': '0'}
        state = n.Compound(Name=n.String(nid))
        if props:
            state['Properties'] = n.Compound({k: n.String(v) for k, v in props.items()})
        palette[i] = state
        changed[f'{vid} -> {nid[7:] if nid.startswith("noctis:") else nid}'] += used[i]
    if changed:
        buf = io.BytesIO()
        f.write(buf)
        path.write_bytes(gzip.compress(buf.getvalue(), mtime=0))
    print(f'{name} ({kit}): {sum(changed.values())} blocks remapped in {len(changed)} kinds; kept vanilla: '
          + (', '.join(f'{k} {v}' for k, v in kept.most_common()) or 'none'))
    return changed


if __name__ == '__main__':
    for s in STRUCTURES:
        remap(s)
