"""Data of the plain gear layer (docs/GEAR.md): tools, armour, the missing metal items and the mob materials.

    python tools/gear.py            write everything (idempotent): item definitions, models, equipment assets, recipes, tags, loot of the
                                    four storage blocks, blockstates, block models and the English and Brazilian Portuguese names
    python tools/gear.py --doc      print the tables the documentation quotes

Source of truth for every number: the `new Mat(...)` and `new Armor(...)` lines of src/main/java/br/noctis/Gear.java. Art is drawn by
tools/tex_tools_gear.py (tools), tools/tex_armor_gear.py (armour icons and worn layers) and tools/tex_materials_gear.py (metal items, mob
materials, storage blocks). The Portuguese of the tooltip lines is merged by tools/i18n_gear_pt.py after tools/i18n.py.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
JAVA = ROOT / 'src/main/java/br/noctis/Gear.java'


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf-8')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def tables():
    src = JAVA.read_text(encoding='utf-8')
    mats = []
    for m in re.finditer(r'new Mat\("(\w+)", "([^"]+)", "(\w+)", (\d+), ([\d.]+)f, ([\d.]+)f, (\d+), ([\d.]+)f, (-?[\d.]+)f, (-?[\d.]+)f, (true|false), "(\w+)"\)', src):
        i, name, tier, dur, speed, bonus, ench, axe, aspd, hspd, fire, repair = m.groups()
        mats.append(dict(id=i, name=name, tier=tier, dur=int(dur), speed=float(speed), bonus=float(bonus), ench=int(ench), axe=float(axe),
                         aspd=float(aspd), hspd=float(hspd), fire=fire == 'true', repair=repair))
    arms = []
    for m in re.finditer(r'new Armor\("(\w+)", "([^"]+)", (true|false), (\d+), (\d+), (\d+), (\d+), (\d+), ([\d.]+)f, ([\d.]+)f, (\d+), (true|false), "(\w+)"\)', src):
        i, name, mob, dur, h, c, l, b, tough, kb, ench, fire, repair = m.groups()
        arms.append(dict(id=i, name=name, mob=mob == 'true', dur=int(dur), pts=[int(h), int(c), int(l), int(b)], tough=float(tough), kb=float(kb),
                         ench=int(ench), fire=fire == 'true', repair=repair))
    lists = {}
    for key in ('METAL_ITEMS', 'MOB_DROPS', 'BLOCKS', 'LAMPS'):
        m = re.search(r'static final String\[\] ' + key + r' = \{(.*?)\};', src, re.S)
        lists[key] = re.findall(r'"(\w+)"', m.group(1))
    return mats, arms, lists


MATS, ARMS, LISTS = tables()
EXTRAS_JAVA = ROOT / 'src/main/java/br/noctis/GearExtras.java'
_x = EXTRAS_JAVA.read_text(encoding='utf-8')
PLAIN = re.findall(r'"(\w+)"', re.search(r'static final String\[\] PLAIN = \{(.*?)\};', _x, re.S).group(1))
TONICS = [dict(id=a, effect=b, seconds=int(c), amp=int(d)) for a, b, c, d in re.findall(r'new Tonic\("(\w+)", "(\w+)", (\d+), (\d+)\)', _x)]
SHEARS = [dict(id=a, dur=int(b)) for a, b in re.findall(r'new Shears\("(\w+)", (\d+)\)', _x)]
CUBES = [dict(id=a, strength=float(b), tool=c == 'true', sound=d) for a, b, c, d in re.findall(r'new Cube\("(\w+)", ([\d.]+)f, (true|false), "(\w+)"\)', _x)]
TOOL_KINDS = ['pickaxe', 'axe', 'shovel', 'hoe']
PARTS = ['helmet', 'chestplate', 'leggings', 'boots']
METAL_ITEMS, MOB_DROPS, BLOCKS, LAMPS = LISTS['METAL_ITEMS'], LISTS['MOB_DROPS'], LISTS['BLOCKS'], LISTS['LAMPS']

# ---------------------------------------------------------------- names (English, Brazilian Portuguese)
MAT_PT = {'frostgold': 'Ouro-geada', 'silver': 'Prata', 'spirit_iron': 'Ferro-espírito', 'vermilion': 'Vermelhão', 'bloodstone': 'Pedra de Sangue',
          'moonsteel': 'Aço-lunar', 'sunstone': 'Pedra-solar', 'gehenite': 'Gehenita',
          'emerald': 'Esmeralda', 'lapis': 'Lápis-Lazúli', 'wolfhide': 'Pele de Lobo', 'batskin': 'Pele de Morcego', 'shroud': 'Mortalha Espectral', 'boneplate': 'Osso Laminado', 'chitin': 'Quitina'}
KIND_PT = {'pickaxe': 'Picareta', 'axe': 'Machado', 'shovel': 'Pá', 'hoe': 'Enxada'}
PART_PT = {'helmet': 'Capacete', 'chestplate': 'Peitoral', 'leggings': 'Calças', 'boots': 'Botas'}
PART_EN = {'helmet': 'Helmet', 'chestplate': 'Chestplate', 'leggings': 'Leggings', 'boots': 'Boots'}
METAL_NAMES = {
    'raw_spirit_iron': ('Raw Spirit Iron', 'Ferro-espírito Bruto'), 'spirit_iron_ingot': ('Spirit Iron Ingot', 'Lingote de Ferro-espírito'),
    'spirit_iron_nugget': ('Spirit Iron Nugget', 'Pepita de Ferro-espírito'), 'raw_frostgold': ('Raw Frostgold', 'Ouro-geada Bruto'),
    'frostgold_ingot': ('Frostgold Ingot', 'Lingote de Ouro-geada'), 'frostgold_nugget': ('Frostgold Nugget', 'Pepita de Ouro-geada'),
    'sunstone_shard': ('Sunstone Shard', 'Fragmento de Pedra-solar'),
    'vermilion_nugget': ('Vermilion Nugget', 'Pepita de Vermelhão'), 'gehenite_nugget': ('Gehenite Nugget', 'Pepita de Gehenita'),
    'werewolf_hide': ('Werewolf Hide', 'Couro de Lobisomem'), 'bat_membrane': ('Bat Membrane', 'Membrana de Morcego'),
    'wraith_shroud': ('Wraith Shroud', 'Mortalha de Espectro'), 'ossified_plate': ('Ossified Plate', 'Placa Ossificada'),
    'fiend_chitin': ('Fiend Chitin', 'Quitina Demoníaca'),
}
EXTRA_NAMES = {
    'silver_dust': ('Silver Dust', 'Pó de Prata'), 'moonsilver_ingot': ('Moonsilver Ingot', 'Lingote de Prata-lunar'), 'dawngold_ingot': ('Dawngold Ingot', 'Lingote de Ouro-alvorada'),
    'fleetfoot_tonic': ('Fleetfoot Tonic', 'Tônico do Pé Ligeiro'), 'nightsight_tonic': ('Nightsight Tonic', 'Tônico da Visão Noturna'),
    'wraith_draught': ('Wraith Draught', 'Beberagem do Espectro'), 'bonebinder_salve': ('Bonebinder Salve', 'Unguento Osso-firme'),
    'carapace_elixir': ('Carapace Elixir', 'Elixir da Carapaça'), 'sunlit_tonic': ('Sunlit Tonic', 'Tônico Solar'),
    'silver_shears': ('Silver Shears', 'Tesoura de Prata'), 'moonsilver_shears': ('Moonsilver Shears', 'Tesoura de Prata-lunar'),
    'silver_plating': ('Silver Plating', 'Placa de Prata'), 'moonsteel_tiles': ('Moonsteel Tiles', 'Ladrilhos de Aço-lunar'),
    'chiselled_moonsteel': ('Chiselled Moonsteel', 'Aço-lunar Cinzelado'), 'sunstone_bricks': ('Sunstone Bricks', 'Tijolos de Pedra-solar'),
    'chiselled_sunstone': ('Chiselled Sunstone', 'Pedra-solar Cinzelada'), 'frostgold_plating': ('Frostgold Plating', 'Placa de Ouro-geada'),
    'spirit_iron_lattice': ('Spirit Iron Lattice', 'Treliça de Ferro-espírito'), 'vermilion_tiles': ('Vermilion Tiles', 'Ladrilhos de Vermelhão'),
    'gehenite_bricks': ('Gehenite Bricks', 'Tijolos de Gehenita'), 'bone_plating': ('Bone Plating', 'Placa de Osso'),
    'hide_patchwork': ('Hide Patchwork', 'Retalhos de Couro'), 'chitin_mosaic': ('Chitin Mosaic', 'Mosaico de Quitina'),
}
BLOCK_NAMES = {
    'sunstone_lamp': ('Sunstone Lamp', 'Lâmpada de Pedra-solar'), 'moonsteel_lamp': ('Moonsteel Lamp', 'Lâmpada de Aço-lunar'),
    'spirit_iron_block': ('Block of Spirit Iron', 'Bloco de Ferro-espírito'), 'raw_spirit_iron_block': ('Block of Raw Spirit Iron', 'Bloco de Ferro-espírito Bruto'),
    'frostgold_block': ('Block of Frostgold', 'Bloco de Ouro-geada'), 'raw_frostgold_block': ('Block of Raw Frostgold', 'Bloco de Ouro-geada Bruto'),
}
# the metals that have an ingot and a nugget here, with the raw form when the ore drops one
METALS = {'spirit_iron': 'raw_spirit_iron', 'frostgold': 'raw_frostgold', 'vermilion': None, 'gehenite': None}
# what a mob set is bound with (the drop fills most of the pattern, the binder the rest)
BINDER = {'wolfhide': 'minecraft:leather', 'batskin': 'minecraft:string', 'shroud': 'noctis:ectoplasm', 'boneplate': 'minecraft:iron_nugget',
          'chitin': 'minecraft:slime_ball'}
# metals whose gear melts down to nuggets (vanilla does the same for iron and gold)
RECYCLE = ['silver', 'frostgold', 'spirit_iron', 'vermilion', 'moonsteel', 'sunstone']
# what a melted piece of gear gives back (a gem melts to shards, a metal to nuggets)
BITS = {'sunstone': 'sunstone_shard'}


def n(i):
    return 'noctis:' + i


def ref(i):
    """An ingredient that may be a vanilla item (the emerald and lapis sets are repaired with the gems themselves)."""
    return ('minecraft:' if i in ('emerald', 'lapis_lazuli') else 'noctis:') + i


def name_of(i):
    """English and Portuguese display names of a gear item id."""
    for m in MATS:
        for k in TOOL_KINDS:
            if i == f"{m['id']}_{k}":
                return f"{m['name']} {k.capitalize() if k != 'pickaxe' else 'Pickaxe'}", f"{KIND_PT[k]} de {MAT_PT[m['id']]}"
    for a in ARMS:
        for p in PARTS:
            if i == f"{a['id']}_{p}":
                return f"{a['name']} {PART_EN[p]}", f"{PART_PT[p]} de {MAT_PT[a['id']]}"
    raise KeyError(i)


def all_items():
    out = [f"{m['id']}_{k}" for m in MATS for k in TOOL_KINDS]
    out += [f"{a['id']}_{p}" for a in ARMS for p in PARTS]
    out += METAL_ITEMS + MOB_DROPS + PLAIN + [t['id'] for t in TONICS] + [t['id'] for t in SHEARS]
    return out


# ---------------------------------------------------------------- recipes
def shaped(result, pattern, key, count=1, category='equipment'):
    return {'type': 'minecraft:crafting_shaped', 'category': category, 'pattern': pattern, 'key': key, 'result': {'id': n(result), 'count': count}}


def shapeless(result, ings, count=1, category='misc'):
    return {'type': 'minecraft:crafting_shapeless', 'category': category, 'ingredients': ings, 'result': {'id': n(result), 'count': count}}


TOOL_PATTERNS = {'pickaxe': ['XXX', ' S ', ' S '], 'axe': ['XX', 'XS', ' S'], 'shovel': ['X', 'S', 'S'], 'hoe': ['XX', ' S', ' S']}
ARMOR_PATTERNS = {'helmet': ['XXX', 'X X'], 'chestplate': ['X X', 'XXX', 'XXX'], 'leggings': ['XXX', 'X X', 'X X'], 'boots': ['X X', 'X X']}
# mob sets: the drop D fills most cells, the binder B the rest (cheaper than a vanilla set: 18 drops, not 24)
MOB_PATTERNS = {'helmet': ['DDD', 'DBD'], 'chestplate': ['D D', 'DBD', 'DDD'], 'leggings': ['DDD', 'DBD', 'D D'], 'boots': ['D D', 'B B']}


def recipes():
    base = D / 'recipe/gear'
    for m in MATS:
        for k in TOOL_KINDS:
            i = f"{m['id']}_{k}"
            if m['id'] == 'gehenite':
                put(D / 'recipe/smithing' / f'{i}.json', {
                    'type': 'minecraft:smithing_transform', 'template': n('exalted_upgrade_template'), 'base': f'minecraft:netherite_{k}',
                    'addition': n('gehenite_ingot'), 'result': {'id': n(i)}})
            else:
                put(base / f'{i}.json', shaped(i, TOOL_PATTERNS[k], {'X': n(m['repair']), 'S': 'minecraft:stick'}))
    for a in ARMS:
        for p in PARTS:
            i = f"{a['id']}_{p}"
            if a['id'] == 'gehenite':
                put(D / 'recipe/smithing' / f'{i}.json', {
                    'type': 'minecraft:smithing_transform', 'template': n('exalted_upgrade_template'), 'base': f'minecraft:netherite_{p}',
                    'addition': n('gehenite_ingot'), 'result': {'id': n(i)}})
            elif a['mob']:
                put(base / f'{i}.json', shaped(i, MOB_PATTERNS[p], {'D': n(a['repair']), 'B': BINDER[a['id']]}))
            else:
                put(base / f'{i}.json', shaped(i, ARMOR_PATTERNS[p], {'X': ref(a['repair'])}))
    # nuggets, ingots, blocks, raw blocks
    for metal, raw in METALS.items():
        ing = n(f'{metal}_ingot')
        nug = n(f'{metal}_nugget')
        if raw:  # vermilion and gehenite already have their block recipes (recipe/vermilion_block.json, gehenite_block.json)
            put(base / f'{metal}_block.json', shapeless(f'{metal}_block', [ing] * 9, category='building'))
            put(base / f'{metal}_ingot_from_{metal}_block.json', shapeless(f'{metal}_ingot', [n(f'{metal}_block')], 9))
        put(base / f'{metal}_nugget_from_{metal}_ingot.json', shapeless(f'{metal}_nugget', [ing], 9))
        put(base / f'{metal}_ingot_from_nuggets.json', shapeless(f'{metal}_ingot', [nug] * 9))
        if raw:
            put(base / f'{raw}_block.json', shapeless(f'{raw}_block', [n(raw)] * 9, category='building'))
            put(base / f'{raw}_from_{raw}_block.json', shapeless(raw, [n(f'{raw}_block')], 9))
            for kind, cook in (('smelting', 200), ('blasting', 100)):
                put(D / 'recipe/smelting' / f'{metal}_ingot_from_{kind}_{raw}.json', {
                    'type': 'minecraft:' + kind, 'category': 'misc', 'cookingtime': cook, 'experience': .7, 'group': f'{metal}_ingot',
                    'ingredient': n(raw), 'result': {'id': n(f'{metal}_ingot')}})
            for kind, cook in (('smelting', 200), ('blasting', 100)):
                put(D / 'recipe/smelting' / f'{metal}_ingot_from_{kind}_{metal}_ore.json', {
                    'type': 'minecraft:' + kind, 'category': 'misc', 'cookingtime': cook, 'experience': .7 if metal == 'spirit_iron' else 1.0, 'group': f'{metal}_ingot',
                    'ingredient': n(f'{metal}_ore'), 'result': {'id': n(f'{metal}_ingot')}})
    # a bridge back to the vanilla metals, so the Threshold alone still supplies iron and gold to every recipe that asks for them
    for metal, plain in (('spirit_iron', 'iron_ingot'), ('frostgold', 'gold_ingot')):
        for kind, cook in (('smelting', 200), ('blasting', 100)):
            put(D / 'recipe/smelting' / f'{plain}_from_{kind}_{metal}_ingot.json', {
                'type': 'minecraft:' + kind, 'category': 'misc', 'cookingtime': cook, 'experience': 0.0, 'group': plain,
                'ingredient': n(f'{metal}_ingot'), 'result': {'id': 'minecraft:' + plain}})
    # old recipes of the two realm ores (they smelted to the plain metals) are gone
    for metal, plain in (('spirit_iron', 'iron_ingot'), ('frostgold', 'gold_ingot')):
        for kind in ('smelting', 'blasting'):
            old = D / 'recipe/smelting' / f'{plain}_from_{kind}_{metal}_ore.json'
            if old.exists():
                old.unlink()
    # gear melts down to nuggets (shards for a gem)
    for metal in RECYCLE:
        bit = BITS.get(metal, f'{metal}_nugget')
        for kind, cook in (('smelting', 200), ('blasting', 100)):
            put(D / 'recipe/smelting' / f'{bit}_from_{kind}_{metal}_gear.json', {
                'type': 'minecraft:' + kind, 'category': 'misc', 'cookingtime': cook, 'experience': 0.1, 'group': bit,
                'ingredient': f'#noctis:recycle_{metal}', 'result': {'id': n(bit)}})
    # the craft layer (docs/GEAR.md section 6)
    bottle = 'minecraft:glass_bottle'
    put(base / 'silver_dust.json', shapeless('silver_dust', [n('silver_ingot')], 2))
    put(base / 'moonsilver_ingot.json', shapeless('moonsilver_ingot', [n('moonsteel'), n('silver_ingot'), n('silver_dust')], 2))
    put(base / 'dawngold_ingot.json', shapeless('dawngold_ingot', [n('frostgold_ingot'), n('frostgold_ingot'), n('sunstone_shard'), n('sunstone_shard')], 2))
    for tid, ings in (('fleetfoot_tonic', [n('werewolf_hide'), 'minecraft:sugar']), ('nightsight_tonic', [n('bat_membrane'), 'minecraft:golden_carrot']),
                      ('wraith_draught', [n('wraith_shroud'), n('ectoplasm')]), ('bonebinder_salve', [n('ossified_plate'), 'minecraft:slime_ball']),
                      ('carapace_elixir', [n('fiend_chitin'), 'minecraft:redstone']), ('sunlit_tonic', [n('sunstone_shard'), n('dawngold_ingot')])):
        put(base / f'{tid}.json', shapeless(tid, [bottle] + ings))
    put(base / 'silver_shears.json', shaped('silver_shears', [' X', 'X '], {'X': n('silver_ingot')}))
    put(base / 'moonsilver_shears.json', shaped('moonsilver_shears', [' X', 'X '], {'X': n('moonsilver_ingot')}))
    cube_recipes = {
        'silver_plating': (['XX', 'XX'], 'silver_ingot', 4), 'moonsteel_tiles': (['XX', 'XX'], 'moonsteel', 4), 'chiselled_moonsteel': (['X', 'X'], 'moonsteel_tiles', 1),
        'sunstone_bricks': (['XX', 'XX'], 'sunstone_shard', 4), 'chiselled_sunstone': (['X', 'X'], 'sunstone_bricks', 1), 'frostgold_plating': (['XX', 'XX'], 'frostgold_ingot', 4),
        'spirit_iron_lattice': ([' X ', 'X X', ' X '], 'spirit_iron_ingot', 4), 'vermilion_tiles': (['XX', 'XX'], 'vermilion_ingot', 4),
        'gehenite_bricks': (['XX', 'XX'], 'gehenite_ingot', 4), 'bone_plating': (['XX', 'XX'], 'ossified_plate', 4), 'hide_patchwork': (['XX', 'XX'], 'werewolf_hide', 2),
        'chitin_mosaic': (['XX', 'XX'], 'fiend_chitin', 4)}
    for cid, (pat, ing, count) in cube_recipes.items():
        put(base / f'{cid}.json', shaped(cid, pat, {'X': n(ing)}, count, 'building'))
    # the sunstone gem and its shards (4 shards make a gem), and the two lamps
    put(base / 'sunstone_shard_from_sunstone.json', shapeless('sunstone_shard', [n('sunstone')], 4))
    put(base / 'sunstone_from_shards.json', shapeless('sunstone', [n('sunstone_shard')] * 4))
    put(base / 'sunstone_lamp.json', shaped('sunstone_lamp', [' S ', 'SGS', ' S '], {'S': n('sunstone_shard'), 'G': 'minecraft:glass'}, category='building'))
    put(base / 'moonsteel_lamp.json', shaped('moonsteel_lamp', [' S ', 'SGS', ' S '], {'S': n('moonsteel_nugget'), 'G': 'minecraft:glass'}, category='building'))


# ---------------------------------------------------------------- tags
def merge_tag(path, values, replace=False):
    j = read(path) if path.exists() else {'replace': False, 'values': []}
    for v in values:
        if v not in j['values']:
            j['values'].append(v)
    put(path, j)


def tags():
    T = RES / 'data'
    for m in MATS:
        inc = {'stone': ['#minecraft:incorrect_for_stone_tool'], 'iron': ['#minecraft:incorrect_for_iron_tool'], 'diamond': ['#minecraft:incorrect_for_diamond_tool'],
               'netherite': []}[m['tier']]
        put(T / f"noctis/tags/block/incorrect_for_{m['id']}_tool.json", {'values': inc})
        put(T / f"noctis/tags/item/{m['id']}_tool_materials.json", {'values': [n(m['repair'])]})
    for a in ARMS:
        put(T / f"noctis/tags/item/repairs_{a['id']}_armor.json", {'values': [ref(a['repair'])]})
    for kind, plural in (('pickaxe', 'pickaxes'), ('axe', 'axes'), ('shovel', 'shovels'), ('hoe', 'hoes')):
        merge_tag(T / f'minecraft/tags/item/{plural}.json', [n(f"{m['id']}_{kind}") for m in MATS])
    for part, tag in (('helmet', 'head_armor'), ('chestplate', 'chest_armor'), ('leggings', 'leg_armor'), ('boots', 'foot_armor')):
        merge_tag(T / f'minecraft/tags/item/{tag}.json', [n(f"{a['id']}_{part}") for a in ARMS])
    merge_tag(T / 'minecraft/tags/item/trimmable_armor.json', [n(f"{a['id']}_{p}") for a in ARMS for p in PARTS])
    merge_tag(T / 'minecraft/tags/item/freeze_immune_wearables.json', [n(f'frostgold_{p}') for p in PARTS])
    merge_tag(T / 'minecraft/tags/item/piglin_safe_armor.json', [n(f'frostgold_{p}') for p in PARTS])
    merge_tag(T / 'minecraft/tags/item/piglin_loved.json', [n('frostgold_ingot'), n('frostgold_block'), n('raw_frostgold'), n('raw_frostgold_block')])
    merge_tag(T / 'minecraft/tags/item/beacon_payment_items.json', [n('spirit_iron_ingot'), n('frostgold_ingot')])
    merge_tag(T / 'minecraft/tags/block/beacon_base_blocks.json', [n('spirit_iron_block'), n('frostgold_block')])
    merge_tag(T / 'minecraft/tags/block/mineable/pickaxe.json', [n(b) for b in BLOCKS])
    merge_tag(T / 'minecraft/tags/block/needs_stone_tool.json', [n(b) for b in BLOCKS])
    merge_tag(T / 'minecraft/tags/block/mineable/pickaxe.json', [n(c['id']) for c in CUBES if c['tool']])
    merge_tag(T / 'minecraft/tags/block/needs_stone_tool.json', [n(c['id']) for c in CUBES if c['tool']])
    merge_tag(T / 'c/tags/item/tools/shear.json', [n(t['id']) for t in SHEARS])
    for metal in RECYCLE:
        vals = [n(f"{metal}_{k}") for k in TOOL_KINDS] + [n(f"{metal}_{p}") for p in PARTS]
        put(T / f'noctis/tags/item/recycle_{metal}.json', {'values': vals})
    # conventional tags
    for metal in METALS:
        for kind, group in (('ingots', f'{metal}_ingot'), ('nuggets', f'{metal}_nugget')):
            put(T / f'c/tags/item/{kind}/{metal}.json', {'replace': False, 'values': [n(group)]})
    for metal, raw in METALS.items():
        if raw:
            put(T / f'c/tags/item/raw_materials/{metal}.json', {'replace': False, 'values': [n(raw)]})
            for kind in ('item', 'block'):
                put(T / f'c/tags/{kind}/storage_blocks/raw_{metal}.json', {'replace': False, 'values': [n(f'{raw}_block')]})
                put(T / f'c/tags/{kind}/storage_blocks/{metal}.json', {'replace': False, 'values': [n(f'{metal}_block')]})
    merge_tag(T / 'c/tags/item/ingots.json', ['#c:ingots/spirit_iron', '#c:ingots/frostgold'])
    merge_tag(T / 'c/tags/item/nuggets.json', ['#c:nuggets/spirit_iron', '#c:nuggets/frostgold', '#c:nuggets/vermilion', '#c:nuggets/gehenite'])
    merge_tag(T / 'c/tags/item/raw_materials.json', ['#c:raw_materials/spirit_iron', '#c:raw_materials/frostgold'])
    for kind in ('item', 'block'):
        merge_tag(T / f'c/tags/{kind}/storage_blocks.json', ['#c:storage_blocks/spirit_iron', '#c:storage_blocks/raw_spirit_iron', '#c:storage_blocks/frostgold',
                                                               '#c:storage_blocks/raw_frostgold'])


# ---------------------------------------------------------------- assets
def assets():
    for i in all_items():
        put(A / 'items' / f'{i}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:item/{i}'}})
        tool = any(i.endswith('_' + k) for k in TOOL_KINDS) or i.endswith('_shears')
        put(A / 'models/item' / f'{i}.json', {'parent': 'minecraft:item/handheld' if tool else 'minecraft:item/generated', 'textures': {'layer0': f'noctis:item/{i}'}})
    for a in ARMS:
        put(A / 'equipment' / f"{a['id']}.json", {'layers': {'humanoid': [{'texture': 'noctis:' + a['id']}], 'humanoid_leggings': [{'texture': 'noctis:' + a['id']}]}})
    for b in BLOCKS:
        put(A / 'blockstates' / f'{b}.json', {'variants': {'': {'model': f'noctis:block/{b}'}}})
        put(A / 'models/block' / f'{b}.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'noctis:block/{b}'}})
        put(A / 'items' / f'{b}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:block/{b}'}})
        put(D / 'loot_table/blocks' / f'{b}.json', {
            'type': 'minecraft:block', 'pools': [{'bonus_rolls': 0.0, 'rolls': 1.0, 'conditions': [{'condition': 'minecraft:survives_explosion'}],
                                                  'entries': [{'type': 'minecraft:item', 'name': n(b)}]}], 'random_sequence': f'noctis:blocks/{b}'})
    for b in LAMPS + [c['id'] for c in CUBES]:  # glowing cubes and decorative cubes: no tool needed, no tag
        put(A / 'blockstates' / f'{b}.json', {'variants': {'': {'model': f'noctis:block/{b}'}}})
        put(A / 'models/block' / f'{b}.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'noctis:block/{b}'}})
        put(A / 'items' / f'{b}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:block/{b}'}})
        put(D / 'loot_table/blocks' / f'{b}.json', {
            'type': 'minecraft:block', 'pools': [{'bonus_rolls': 0.0, 'rolls': 1.0, 'conditions': [{'condition': 'minecraft:survives_explosion'}],
                                                  'entries': [{'type': 'minecraft:item', 'name': n(b)}]}], 'random_sequence': f'noctis:blocks/{b}'})


def lang():
    names = {}
    for i in all_items():
        if i in EXTRA_NAMES:
            names[f'item.noctis.{i}'] = EXTRA_NAMES[i]
        elif i in METAL_NAMES or i in MOB_DROPS:
            names[f'item.noctis.{i}'] = METAL_NAMES[i]
        else:
            names[f'item.noctis.{i}'] = name_of(i)
    for b, v in BLOCK_NAMES.items():  # (both the storage blocks and the lamps)
        names[f'block.noctis.{b}'] = v
    for c in CUBES:
        names[f"block.noctis.{c['id']}"] = EXTRA_NAMES[c['id']]
    for k, code in enumerate(('en_us', 'pt_br')):
        p = A / 'lang' / f'{code}.json'
        d = json.loads(p.read_text(encoding='utf-8'))
        for key, v in names.items():
            d[key] = v[k]
        out = json.dumps(dict(sorted(d.items())), indent=2, ensure_ascii=False).replace('\n', '\r\n') + '\r\n'
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(out)


def doc():
    print('| Material | Mines as | Durability | Speed | Damage bonus | Enchant | Axe damage | Repair |')
    for m in MATS:
        print(f"| {m['name']} | {m['tier']} | {m['dur']} | {m['speed']} | {m['bonus']} | {m['ench']} | {m['axe']} | {m['repair']} |")
    print()
    print('| Set | Kind | Points | Toughness | Knockback | Durability factor | Enchant | Repair |')
    for a in ARMS:
        print(f"| {a['name']} | {'mob' if a['mob'] else 'ore'} | {'/'.join(map(str, a['pts']))} = {sum(a['pts'])} | {a['tough']} | {a['kb']} | {a['dur']} | {a['ench']} | {a['repair']} |")


def main():
    if '--doc' in sys.argv:
        doc()
        return
    assets()
    recipes()
    tags()
    lang()
    print('gear:', len(MATS), 'tool materials,', len(ARMS), 'armour sets,', len(METAL_ITEMS), 'metal items,', len(MOB_DROPS), 'mob materials,', len(BLOCKS), 'blocks')


if __name__ == '__main__':
    main()
