"""Data of the second round of the plain gear layer (docs/GEAR.md section 7): edges, kits, ammunition, bandages, cloaks, pouches, rope, lanterns, the forge
bench, cooking, refined ore, charms and the brewing-stand potions.

    python tools/gear2.py            write everything (idempotent): item definitions, models, equipment assets, block states and models, loot, recipes, tags,
                                     and the English and Brazilian Portuguese names (items, blocks, effects, the four forms of every potion)
    python tools/gear2.py --list     print every registered id of this round, one per line

Source of truth for the numbers and ids: the tables of src/main/java/br/noctis/GearKit.java (read with regular expressions) and the three new armour
rows of Gear.java (written by tools/gear.py). Art: tools/tex_gear2.py. The tooltip lines are English in the Java source and merged into Portuguese
by tools/i18n_gear2_pt.py.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
JAVA = (ROOT / 'src/main/java/br/noctis/GearKit.java').read_text(encoding='utf-8')


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf-8')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def strs(key):
    m = re.search(r'static final String\[\] ' + key + r' = \{(.*?)\};', JAVA, re.S)
    return re.findall(r'"(\w+)"', m.group(1))


EDGES = [dict(kind=a, name=b, pct=int(c), sec=int(d)) for a, b, c, d in re.findall(r'new Edge\("(\w+)", T\.n\("([^"]+)"\), (\d+), (\d+)\)', JAVA)]
WHETS = [dict(id=a, edge=b, dur=int(c)) for a, b, c in re.findall(r'new Whet\("(\w+)", "(\w+)", (\d+)\)', JAVA)]
AMMO = [dict(id=a, kind=b, pct=int(c)) for a, b, c in re.findall(r'new Ammo\("(\w+)", "(\w+)", (\d+)\)', JAVA)]
WEARS = [dict(id=a, slot=b, pts=int(c), tough=float(d), dur=int(e), ench=int(f), repair=g)
         for a, b, c, d, e, f, g in re.findall(r'new Wear\("(\w+)", "(\w+)", (\d+), ([\d.]+)f, (\d+), (\d+), "(\w+)"\)', JAVA)]
LANTERNS = [dict(id=a, light=int(b)) for a, b in re.findall(r'new Lantern\("(\w+)", (\d+)\)', JAVA)]
BREWS = [dict(id=a, ing=b, sec=int(c), long=int(d)) for a, b, c, d in re.findall(r'new Brew2\("(\w+)", "(\w+)", (\d+), (\d+)\)', JAVA)]
KITS, BANDAGES, TOOLS2, REFINED, FOOD, BLOCKS2 = (strs(k) for k in ('KITS', 'BANDAGES', 'TOOLS2', 'REFINED', 'FOOD', 'BLOCKS2'))
POUCHES = re.findall(r'\{"(\w+)", "(\w*)"\}', re.search(r'POUCHES = \{(.*?)\};', JAVA, re.S).group(0))
CHARMS = ['bone_ring', 'wolfhide_belt', 'membrane_charm', 'shroud_pin', 'chitin_clasp']
CHARM_CAT = {'bone_ring': 'ring', 'wolfhide_belt': 'belt', 'membrane_charm': 'charm', 'shroud_pin': 'pin', 'chitin_clasp': 'pin'}
VANILLA = {'emerald', 'lapis_lazuli'}

NAMES = {
    # whetstones
    'spirit_iron_whetstone': ('Spirit Iron Whetstone', 'Pedra de Amolar de Ferro-Espírito'), 'silver_whetstone': ('Silver Whetstone', 'Pedra de Amolar de Prata'),
    'moonsteel_whetstone': ('Moonsteel Whetstone', 'Pedra de Amolar de Aço-lunar'), 'sunstone_whetstone': ('Sunstone Whetstone', 'Pedra de Amolar de Pedra-solar'),
    'vermilion_whetstone': ('Vermilion Whetstone', 'Pedra de Amolar de Vermelhão'),
    'armourers_kit': ("Armourer's Kit", 'Kit do Armeiro'), 'hidewrights_kit': ("Hidewright's Kit", 'Kit do Peleiro'),
    'silver_arrow': ('Silver Arrow', 'Flecha de Prata'), 'silver_bolt': ('Silver Bolt', 'Virote de Prata'),
    'sunstone_arrow': ('Sunstone Arrow', 'Flecha de Pedra-solar'), 'moonsteel_arrow': ('Moonsteel Arrow', 'Flecha de Aço-lunar'),
    'bandage': ('Linen Bandage', 'Bandagem de Linho'), 'hunters_dressing': ("Hunter's Dressing", 'Curativo do Caçador'),
    'travelling_cloak': ('Travelling Cloak', 'Capa de Viajante'), 'wraith_mantle': ('Wraith Mantle', 'Manto Espectral'), 'miners_headlamp': ("Miner's Headlamp", 'Capacete de Mineiro com Lamparina'),
    'hide_satchel': ('Hide Satchel', 'Alforje de Couro'), 'batskin_quiver': ('Batskin Quiver', 'Aljava de Pele de Morcego'), 'herb_pouch': ('Herb Pouch', 'Bolsa de Ervas'),
    'rope': ('Rope', 'Corda'), 'grappling_hook': ('Grappling Hook', 'Gancho de Escalada'),
    'purified_silver': ('Purified Silver', 'Prata Purificada'), 'purified_spirit_iron': ('Purified Spirit Iron', 'Ferro-Espírito Purificado'),
    'purified_frostgold': ('Purified Frostgold', 'Ouro-Geada Purificado'), 'purified_moonsteel': ('Purified Moonsteel', 'Aço-lunar Purificado'),
    'raw_beast_meat': ('Raw Beast Meat', 'Carne Bruta de Fera'), 'beast_jerky': ('Beast Jerky', 'Charque de Fera'), 'root_stew': ('Root Stew', 'Ensopado de Raízes'),
    'bone_ring': ('Bone Ring', 'Anel de Osso'), 'wolfhide_belt': ('Wolfhide Belt', 'Cinto de Pele de Lobo'), 'membrane_charm': ('Membrane Charm', 'Amuleto de Membrana'),
    'shroud_pin': ('Shroud Pin', 'Broche de Mortalha'), 'chitin_clasp': ('Chitin Clasp', 'Fecho de Quitina'),
}
BLOCK_NAMES = {
    'silver_lantern': ('Silver Lantern', 'Lanterna de Prata'), 'moonsteel_lantern': ('Moonsteel Lantern', 'Lanterna de Aço-lunar'), 'sunstone_lantern': ('Sunstone Lantern', 'Lanterna de Pedra-solar'),
    'rope_ladder': ('Rope Ladder', 'Escada de Corda'), 'forge_bench': ('Forge Bench', 'Bancada de Forja'),
}
POTION_NAMES = {  # id: (english, portuguese) of the thing the potion is "of"
    'shroud_step': ('Shroud Step', 'Passo Espectral'), 'stoneskin': ('Stoneskin', 'Pele de Pedra'), 'chitin_ward': ('Chitin Ward', 'Guarda de Quitina'),
    'night_eyes': ('Night Eyes', 'Olhos da Noite'), 'wolf_sense': ('Wolf Sense', 'Faro de Lobo'), 'holy_water': ('Holy Water', 'Água Benta'),
}
EFFECT_NAMES = dict(POTION_NAMES, holy_water=('Hallowed', 'Consagração'))
EFFECT_ID = {'holy_water': 'hallowed'}
FORMS = [('potion', 'Potion of %s', 'Poção de %s'), ('splash_potion', 'Splash Potion of %s', 'Poção Arremessável de %s'),
         ('lingering_potion', 'Lingering Potion of %s', 'Poção Persistente de %s'), ('tipped_arrow', 'Arrow of %s', 'Flecha de %s')]

HANDHELD = {'grappling_hook'}


def n(i):
    return 'noctis:' + i


def ref(i):
    return ('minecraft:' if i in VANILLA else 'noctis:') + i


def all_items():
    return ([w['id'] for w in WHETS] + KITS + [a['id'] for a in AMMO] + BANDAGES + [w['id'] for w in WEARS] + [p[0] for p in POUCHES] + TOOLS2 + REFINED + FOOD + CHARMS)


def all_blocks():
    return [l['id'] for l in LANTERNS] + BLOCKS2


def shaped(result, pattern, key, count=1, category='equipment'):
    return {'type': 'minecraft:crafting_shaped', 'category': category, 'pattern': pattern, 'key': key, 'result': {'id': n(result), 'count': count}}


def shapeless(result, ings, count=1, category='misc'):
    return {'type': 'minecraft:crafting_shapeless', 'category': category, 'ingredients': ings, 'result': {'id': n(result), 'count': count}}


def cooking(kind, ing, result, secs, xp, count=1, group=None):
    j = {'type': 'minecraft:' + kind, 'category': 'food' if kind in ('smoking', 'campfire_cooking') else 'misc', 'cookingtime': secs, 'experience': xp, 'ingredient': ing,
         'result': {'id': result, 'count': count}}
    if group:
        j['group'] = group
    return j


def recipes():
    g = D / 'recipe/gear'
    stone = 'minecraft:stone'
    for w, ings in (('spirit_iron_whetstone', [n('spirit_iron_ingot'), 'minecraft:flint', stone]), ('silver_whetstone', [n('silver_ingot'), n('silver_dust'), stone]),
                    ('moonsteel_whetstone', [n('moonsteel'), 'minecraft:flint', stone]), ('sunstone_whetstone', [n('sunstone_shard'), n('sunstone_shard'), stone]),
                    ('vermilion_whetstone', [n('vermilion_nugget'), n('vermilion_nugget'), 'minecraft:flint', stone])):
        put(g / f'{w}.json', shapeless(w, ings, 1, 'equipment'))
    put(g / 'armourers_kit.json', shapeless('armourers_kit', ['minecraft:leather', 'minecraft:iron_ingot', 'minecraft:string', n('moonsteel_nugget')], 1, 'equipment'))
    put(g / 'hidewrights_kit.json', shapeless('hidewrights_kit', ['minecraft:leather', n('werewolf_hide'), n('bat_membrane'), 'minecraft:string'], 1, 'equipment'))
    for aid, head, fletch in (('silver_arrow', 'silver_nugget', 'minecraft:feather'), ('silver_bolt', 'silver_nugget', n('bat_membrane')),
                              ('sunstone_arrow', 'sunstone_shard', 'minecraft:feather'), ('moonsteel_arrow', 'moonsteel_nugget', 'minecraft:feather')):
        put(g / f'{aid}.json', shaped(aid, ['H', 'S', 'F'], {'H': n(head), 'S': 'minecraft:stick', 'F': fletch}, 4))
    put(g / 'bandage.json', shapeless('bandage', ['minecraft:white_wool', 'minecraft:string'], 2))
    put(g / 'hunters_dressing.json', shapeless('hunters_dressing', [n('bandage'), n('silver_dust'), n('bat_membrane')]))
    put(g / 'travelling_cloak.json', shaped('travelling_cloak', ['DLD', 'DDD', 'D D'], {'D': n('werewolf_hide'), 'L': 'minecraft:leather'}))
    put(g / 'wraith_mantle.json', shaped('wraith_mantle', ['DED', 'DDD', 'D D'], {'D': n('wraith_shroud'), 'E': n('ectoplasm')}))
    put(g / 'miners_headlamp.json', shaped('miners_headlamp', ['III', 'ILI'], {'I': 'minecraft:iron_ingot', 'L': n('moonsteel_lamp')}))
    put(g / 'hide_satchel.json', shaped('hide_satchel', [' S ', 'H H', 'HHH'], {'S': 'minecraft:string', 'H': n('werewolf_hide')}))
    put(g / 'batskin_quiver.json', shaped('batskin_quiver', [' S ', 'M M', 'MMM'], {'S': 'minecraft:string', 'M': n('bat_membrane')}))
    put(g / 'herb_pouch.json', shaped('herb_pouch', [' S ', 'L L', 'LLL'], {'S': 'minecraft:string', 'L': 'minecraft:leather'}))
    put(g / 'rope.json', shaped('rope', ['SS', 'SS'], {'S': 'minecraft:string'}, 2, 'misc'))
    put(g / 'rope_ladder.json', shaped('rope_ladder', ['R R', 'RSR', 'R R'], {'R': n('rope'), 'S': 'minecraft:stick'}, 3, 'building'))
    put(g / 'grappling_hook.json', shaped('grappling_hook', [' II', ' IC', 'R  '], {'I': 'minecraft:iron_ingot', 'C': 'minecraft:iron_chain', 'R': n('rope')}))
    for lid, nug, centre in (('silver_lantern', 'silver_nugget', 'minecraft:torch'), ('moonsteel_lantern', 'moonsteel_nugget', n('moonsteel_lamp')),
                             ('sunstone_lantern', 'sunstone_shard', 'minecraft:torch')):
        put(g / f'{lid}.json', shaped(lid, ['NNN', 'NCN', 'NNN'], {'N': n(nug), 'C': centre}, 1, 'building'))
    put(g / 'forge_bench.json', shaped('forge_bench', ['SSS', 'IFI', 'I I'], {'S': 'minecraft:smooth_stone', 'I': 'minecraft:iron_ingot', 'F': n('silver_dust')}, 1, 'building'))
    for pid, raw, ingot in (('purified_silver', 'raw_silver', 'silver_ingot'), ('purified_spirit_iron', 'raw_spirit_iron', 'spirit_iron_ingot'),
                            ('purified_frostgold', 'raw_frostgold', 'frostgold_ingot'), ('purified_moonsteel', 'raw_moonsteel', 'moonsteel')):
        put(g / f'{pid}.json', shapeless(pid, [n(raw), n('silver_dust')]))
        for kind, secs in (('smelting', 200), ('blasting', 100)):
            put(D / 'recipe/smelting' / f'{ingot}_from_{kind}_{pid}.json', cooking(kind, n(pid), n(ingot), secs, 1.0, 2, ingot + '_refined'))
    put(g / 'root_stew.json', shapeless('root_stew', ['minecraft:bowl', n('ghostroot'), 'minecraft:potato', n('gravecap')]))
    for kind, secs in (('smelting', 200), ('smoking', 100), ('campfire_cooking', 600)):
        put(D / 'recipe/smelting' / f'beast_jerky_from_{kind}_raw_beast_meat.json', cooking(kind, n('raw_beast_meat'), n('beast_jerky'), secs, .35, 1, 'beast_jerky'))
    put(g / 'bone_ring.json', shapeless('bone_ring', [n('ossified_plate')] * 2 + ['minecraft:string', 'minecraft:iron_nugget']))
    put(g / 'wolfhide_belt.json', shapeless('wolfhide_belt', [n('werewolf_hide')] * 3 + ['minecraft:iron_nugget']))
    put(g / 'membrane_charm.json', shapeless('membrane_charm', [n('bat_membrane')] * 2 + ['minecraft:string', 'minecraft:gold_nugget']))
    put(g / 'shroud_pin.json', shapeless('shroud_pin', [n('wraith_shroud')] * 2 + ['minecraft:iron_nugget', n('ectoplasm')]))
    put(g / 'chitin_clasp.json', shapeless('chitin_clasp', [n('fiend_chitin')] * 2 + ['minecraft:slime_ball', 'minecraft:gold_nugget']))


def merge_tag(path, values):
    j = read(path) if path.exists() else {'replace': False, 'values': []}
    for v in values:
        if v not in j['values']:
            j['values'].append(v)
    put(path, j)


def tags():
    T = RES / 'data'
    merge_tag(T / 'minecraft/tags/item/arrows.json', [n(a['id']) for a in AMMO])
    merge_tag(T / 'minecraft/tags/block/climbable.json', [n('rope_ladder')])
    merge_tag(T / 'minecraft/tags/block/mineable/pickaxe.json', [n('forge_bench')] + [n(l['id']) for l in LANTERNS])
    merge_tag(T / 'minecraft/tags/block/needs_stone_tool.json', [n('forge_bench')])
    merge_tag(T / 'minecraft/tags/block/mineable/axe.json', [n('rope_ladder')])
    merge_tag(T / 'minecraft/tags/item/freeze_immune_wearables.json', [n('travelling_cloak')])
    merge_tag(T / 'minecraft/tags/item/chest_armor.json', [n('travelling_cloak'), n('wraith_mantle')])
    merge_tag(T / 'minecraft/tags/item/head_armor.json', [n('miners_headlamp')])
    merge_tag(T / 'minecraft/tags/item/trimmable_armor.json', [n(w['id']) for w in WEARS])
    put(D / 'tags/item/quiver_ammo.json', {'values': ['#minecraft:arrows']})
    put(D / 'tags/item/pouch_herbs.json', {'values': [n(h) for h in ('garlic', 'wolfsbane', 'nightshade', 'mandrake', 'moonpetal', 'bloodrose_petal', 'ghostroot', 'gravecap', 'ghost_bloom')
                                                    if (A / 'items' / f'{h}.json').exists()] + ['minecraft:dandelion', 'minecraft:poppy', 'minecraft:blue_orchid', 'minecraft:allium',
                                                                                                 'minecraft:azure_bluet', 'minecraft:oxeye_daisy', 'minecraft:cornflower', 'minecraft:lily_of_the_valley',
                                                                                                 'minecraft:red_mushroom', 'minecraft:brown_mushroom', 'minecraft:fern']})
    for w in WEARS:
        put(D / f"tags/item/repairs_{w['id']}_armor.json", {'values': [n(w['repair'])]})
    for cid in CHARMS:
        merge_tag(D / f'tags/item/accessory/{CHARM_CAT[cid]}.json', [n(cid)])


def assets():
    for i in all_items():
        put(A / 'items' / f'{i}.json', {'model': {'type': 'minecraft:model', 'model': f'noctis:item/{i}'}})
        put(A / 'models/item' / f'{i}.json', {'parent': 'minecraft:item/handheld' if i in HANDHELD else 'minecraft:item/generated', 'textures': {'layer0': f'noctis:item/{i}'}})
    for w in WEARS:
        put(A / 'equipment' / f"{w['id']}.json", {'layers': {'humanoid': [{'texture': 'noctis:' + w['id']}]}})
    for l in LANTERNS:
        put(A / 'items' / f"{l['id']}.json", {'model': {'type': 'minecraft:model', 'model': f"noctis:item/{l['id']}"}})
        put(A / 'models/item' / f"{l['id']}.json", {'parent': 'minecraft:item/generated', 'textures': {'layer0': f"noctis:item/{l['id']}"}})
        put(A / 'blockstates' / f"{l['id']}.json", {'variants': {'hanging=false': {'model': f"noctis:block/{l['id']}"}, 'hanging=true': {'model': f"noctis:block/{l['id']}_hanging"}}})
        for suffix, up in (('', 0), ('_hanging', 1)):
            put(A / 'models/block' / f"{l['id']}{suffix}.json", lantern_model(l['id'], up))
        loot(l['id'])
    # rope ladder: the vanilla ladder shape, an own texture
    put(A / 'blockstates/rope_ladder.json', {'variants': {f'facing={f}': {'model': 'noctis:block/rope_ladder', **({'y': y} if y else {})}
                                                          for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}})
    put(A / 'models/block/rope_ladder.json', {'parent': 'minecraft:block/ladder', 'render_type': 'minecraft:cutout',
                                              'textures': {'particle': 'noctis:block/rope_ladder', 'texture': 'noctis:block/rope_ladder'}})
    put(A / 'items/rope_ladder.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:item/rope_ladder'}})
    put(A / 'models/item/rope_ladder.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:block/rope_ladder'}})
    loot('rope_ladder')
    put(A / 'blockstates/forge_bench.json', {'variants': {'': {'model': 'noctis:block/forge_bench'}}})
    put(A / 'models/block/forge_bench.json', {'parent': 'minecraft:block/cube_bottom_top',
                                              'textures': {'top': 'noctis:block/forge_bench_top', 'side': 'noctis:block/forge_bench_side', 'bottom': 'noctis:block/forge_bench_bottom'}})
    put(A / 'items/forge_bench.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:block/forge_bench'}})
    loot('forge_bench')


def loot(b):
    put(D / 'loot_table/blocks' / f'{b}.json', {
        'type': 'minecraft:block', 'pools': [{'bonus_rolls': 0.0, 'rolls': 1.0, 'conditions': [{'condition': 'minecraft:survives_explosion'}],
                                              'entries': [{'type': 'minecraft:item', 'name': n(b)}]}], 'random_sequence': f'noctis:blocks/{b}'})


def box(frm, to, side, cap):
    """A cuboid whose four sides map to one texture region and top and bottom to another (uv in 16ths)."""
    f = {}
    for d in ('north', 'south', 'east', 'west'):
        f[d] = {'uv': side, 'texture': '#all'}
    f['up'] = {'uv': cap, 'texture': '#all'}
    f['down'] = {'uv': cap, 'texture': '#all'}
    return {'from': frm, 'to': to, 'faces': f}


def lantern_model(i, hanging):
    """Own lantern: a metal foot, a lit glass body, a metal cap and a bail. Texture regions: foot and cap sides (0,0)-(8,3), glass (0,4)-(8,11),
    top and bottom (8,0)-(16,8), bail (8,8)-(16,16)."""
    y = hanging * -1 / 16 * 0
    els = [box([4, 0 - hanging, 4], [12, 2 - hanging, 12], [0, 0, 8, 2], [8, 0, 16, 8]),
           box([5, 2 - hanging, 5], [11, 9 - hanging, 11], [0, 4, 6, 11], [8, 0, 14, 6]),
           box([4, 9 - hanging, 4], [12, 11 - hanging, 12], [0, 0, 8, 2], [8, 0, 16, 8]),
           box([7, 11 - hanging, 7], [9, 14 - hanging + (2 if hanging else 0), 9], [8, 8, 10, 14], [10, 8, 12, 10])]
    if hanging:
        els[3]['to'][1] = 16
    return {'render_type': 'minecraft:cutout', 'textures': {'all': f'noctis:block/{i}', 'particle': f'noctis:block/{i}'}, 'elements': els}


def lang():
    names = {}
    for i in all_items():
        names[f'item.noctis.{i}'] = NAMES[i]
    for b, v in BLOCK_NAMES.items():
        names[f'block.noctis.{b}'] = v
    for k, (en, pt) in EFFECT_NAMES.items():
        names[f'effect.noctis.{EFFECT_ID.get(k, k)}'] = (en, pt)
    for k, (en, pt) in POTION_NAMES.items():
        for form, fen, fpt in FORMS:
            names[f'item.minecraft.{form}.effect.{k}'] = (fen % en, fpt % pt)
    for code_i, code in enumerate(('en_us', 'pt_br')):
        p = A / 'lang' / f'{code}.json'
        d = json.loads(p.read_text(encoding='utf-8'))
        for key, v in names.items():
            d[key] = v[code_i]
        out = json.dumps(dict(sorted(d.items())), indent=2, ensure_ascii=False).replace('\n', '\r\n') + '\r\n'
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(out)


def main():
    if '--list' in sys.argv:
        print('\n'.join(all_items() + all_blocks()))
        return
    assets()
    recipes()
    tags()
    lang()
    print('gear2:', len(all_items()), 'items,', len(all_blocks()), 'blocks,', len(BREWS), 'potions,', len(EDGES), 'edges')


if __name__ == '__main__':
    main()
