"""Loot tables of Countess Maren's castle: one themed table per room function, written to data/noctis/loot_table/chests/castle/. Vanilla items plus a few
Noctis materials the dungeon tables already hand out; nothing above the tier of the structure's own tables (crimson_castle_rich and _vault).
The three keys (tripwire hooks with custom data {noctis_key: id}) are what the locked chests of tools/castle_kit.py ask for.

    python tools/castle_loot.py
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'src/main/resources/data/noctis/loot_table/chests/castle'


def item(name, w, lo=1, hi=1):
    e = {'type': 'minecraft:item', 'name': name, 'weight': w}
    if hi > 1:
        e['functions'] = [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}}]
    return e


def key_entry(kid):
    return {'type': 'minecraft:item', 'name': 'minecraft:tripwire_hook', 'weight': 1, 'functions': [
        {'function': 'minecraft:set_custom_data', 'tag': '{noctis_key:"%s"}' % kid},
        {'function': 'minecraft:set_name', 'target': 'item_name', 'name': {'translate': 'noctis.misc.castle.key.' + kid}},
        {'function': 'minecraft:set_lore', 'mode': 'replace_all', 'lore': [{'translate': 'noctis.misc.castle.key.%s.lore' % kid, 'italic': True, 'color': 'gray'}]}]}


def pool(entries, lo, hi, bonus=0):
    p = {'rolls': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}, 'entries': entries}
    if bonus:
        p['bonus_rolls'] = bonus
    return p


G = 'noctis:royal_garnet'
TABLES = {
    'armoury': [pool([item('minecraft:iron_sword', 8), item('minecraft:iron_axe', 6), item('minecraft:bow', 8), item('minecraft:arrow', 14, 8, 20), item('minecraft:shield', 6),
                      item('minecraft:chainmail_helmet', 5), item('minecraft:chainmail_chestplate', 4), item('minecraft:chainmail_leggings', 5), item('minecraft:chainmail_boots', 5),
                      item('minecraft:crossbow', 4), item('minecraft:iron_chestplate', 3), item('minecraft:diamond_sword', 1)], 3, 5)],
    'larder': [pool([item('minecraft:bread', 14, 2, 6), item('minecraft:cooked_beef', 10, 2, 5), item('minecraft:apple', 10, 2, 5), item('minecraft:cooked_porkchop', 8, 2, 4),
                     item('minecraft:sweet_berries', 8, 3, 8), item('minecraft:pumpkin_pie', 5, 1, 3), item('minecraft:honey_bottle', 4, 1, 2), item('minecraft:golden_apple', 1)], 3, 6)],
    'library': [pool([item('minecraft:book', 14, 1, 3), item('minecraft:paper', 14, 3, 8), item('minecraft:writable_book', 6), item('minecraft:ink_sac', 8, 1, 3),
                      item('minecraft:lapis_lazuli', 8, 2, 6), item('minecraft:experience_bottle', 5, 1, 2), item('minecraft:map', 4), item('minecraft:compass', 4),
                      item('minecraft:name_tag', 3), item('minecraft:enchanted_book', 2)], 3, 5)],
    'chancery': [pool([item('minecraft:paper', 14, 3, 9), item('minecraft:ink_sac', 8, 1, 4), item('minecraft:gold_nugget', 10, 4, 12), item('minecraft:emerald', 6, 1, 3),
                       item('minecraft:book', 8), item('minecraft:gold_ingot', 6, 1, 3), item('minecraft:clock', 3), item('minecraft:name_tag', 3)], 3, 5)],
    'wardrobe': [pool([item('minecraft:leather_chestplate', 6), item('minecraft:leather_leggings', 6), item('minecraft:white_wool', 8, 2, 5), item('minecraft:red_dye', 8, 1, 3),
                       item('minecraft:string', 10, 2, 6), item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:golden_boots', 2), item('minecraft:amethyst_shard', 5, 1, 4),
                       item(G, 3, 1, 2)], 3, 5)],
    'apothecary': [pool([item('minecraft:spider_eye', 8, 1, 3), item('minecraft:glowstone_dust', 8, 2, 5), item('minecraft:redstone', 8, 2, 6), item('minecraft:nether_wart', 8, 2, 5),
                         item('minecraft:glass_bottle', 10, 2, 5), item('minecraft:golden_carrot', 5, 1, 3), item('minecraft:fermented_spider_eye', 5), item('minecraft:ghast_tear', 1)], 3, 5)],
    'treasury': [pool([item('minecraft:gold_ingot', 12, 3, 9), item('minecraft:emerald', 8, 2, 5), item(G, 8, 1, 4), item('minecraft:diamond', 3), item('minecraft:gold_block', 2),
                       item('minecraft:amethyst_shard', 8, 3, 9), item('minecraft:iron_ingot', 8, 2, 6), item('minecraft:enchanted_book', 2), item('minecraft:golden_apple', 1)], 4, 6)],
    'reliquary': [pool([item('minecraft:bone', 10, 2, 6), item('minecraft:gold_nugget', 8, 3, 8), item('minecraft:amethyst_shard', 8, 2, 6), item('minecraft:candle', 8, 2, 4),
                        item('minecraft:experience_bottle', 5, 1, 3), item(G, 4, 1, 2), item('minecraft:totem_of_undying', 1), item('minecraft:enchanted_book', 2)], 3, 5)],
    'cellar': [pool([item('minecraft:potion', 6), item('minecraft:honey_bottle', 6, 1, 3), item('minecraft:bread', 8, 2, 4), item('minecraft:glass_bottle', 8, 2, 6),
                     item('minecraft:apple', 6, 2, 4), item('minecraft:sweet_berries', 6, 3, 6), item('minecraft:gold_nugget', 4, 2, 6)], 3, 5)],
    'servants': [pool([item('minecraft:bread', 10, 1, 3), item('minecraft:stick', 8, 2, 6), item('minecraft:candle', 8, 1, 3), item('minecraft:string', 8, 1, 4), item('minecraft:coal', 8, 2, 5),
                       item('minecraft:iron_nugget', 6, 2, 6), item('minecraft:leather', 6, 1, 3), item('minecraft:book', 3), item('minecraft:gold_nugget', 3, 1, 4)], 2, 4)],
    'smithy': [pool([item('minecraft:iron_ingot', 12, 2, 6), item('minecraft:coal', 10, 3, 8), item('minecraft:iron_nugget', 8, 3, 9), item('minecraft:iron_pickaxe', 3), item('minecraft:iron_axe', 3),
                     item('minecraft:flint', 8, 2, 5), item('minecraft:diamond', 1), item('minecraft:anvil', 1)], 3, 5)],
    'stable': [pool([item('minecraft:hay_block', 10, 1, 3), item('minecraft:wheat', 10, 3, 8), item('minecraft:carrot', 8, 2, 5), item('minecraft:lead', 5), item('minecraft:saddle', 3),
                     item('minecraft:leather', 8, 1, 4), item('minecraft:iron_horse_armor', 1)], 2, 4)],
    'kennel': [pool([item('minecraft:bone', 14, 2, 7), item('minecraft:rotten_flesh', 10, 2, 6), item('minecraft:lead', 6), item('minecraft:cooked_beef', 5, 1, 3), item('minecraft:name_tag', 2)], 2, 4)],
    'crypt': [pool([item('minecraft:bone', 12, 2, 8), item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:rotten_flesh', 8, 2, 5), item('minecraft:amethyst_shard', 6, 2, 5),
                    item(G, 5, 1, 3), item('minecraft:experience_bottle', 4, 1, 2), item('minecraft:enchanted_book', 2), item('minecraft:golden_sword', 2)], 3, 5)],
    'cell': [pool([item('minecraft:bread', 8, 1, 2), item('minecraft:bone', 8, 1, 3), item('minecraft:iron_nugget', 8, 2, 5), item('minecraft:stick', 6, 1, 4), item('minecraft:paper', 5, 1, 3),
                   item('minecraft:string', 4, 1, 3)], 1, 3)],
    'gallery': [pool([item('minecraft:amethyst_shard', 10, 2, 6), item('minecraft:white_banner', 4), item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:book', 6), item('minecraft:clay_ball', 8, 3, 9),
                      item('minecraft:experience_bottle', 4, 1, 2), item(G, 3, 1, 2)], 2, 4)],
    'atelier': [pool([item('minecraft:clay_ball', 12, 4, 12), item('minecraft:bone_meal', 10, 3, 9), item('minecraft:honeycomb', 8, 1, 3), item('minecraft:white_dye', 8, 2, 5),
                      item('minecraft:paper', 8, 2, 6), item('minecraft:gold_nugget', 6, 2, 6), item('minecraft:amethyst_shard', 5, 2, 5)], 3, 5)],
    # towers and cistern
    'watch': [pool([item('minecraft:arrow', 14, 8, 24), item('minecraft:bow', 5), item('minecraft:iron_ingot', 8, 1, 4), item('minecraft:cooked_mutton', 8, 2, 4), item('minecraft:coal', 8, 2, 6),
                    item('minecraft:spyglass', 3), item('minecraft:iron_helmet', 3), item('minecraft:shield', 4), item('minecraft:torch', 8, 4, 10), item('minecraft:leather_boots', 4)], 3, 5)],
    'cistern_store': [pool([item('minecraft:glass_bottle', 10, 2, 6), item('minecraft:string', 8, 2, 6), item('minecraft:kelp', 6, 3, 8), item('minecraft:cod', 8, 2, 5), item('minecraft:salmon', 6, 1, 4),
                            item('minecraft:iron_nugget', 8, 3, 9), item('minecraft:soul_lantern', 3), item('minecraft:lantern', 5), item('minecraft:water_bucket', 2), item('minecraft:lead', 4)], 3, 5)],
    'diver': [pool([item('minecraft:gold_ingot', 10, 2, 6), item('minecraft:emerald', 8, 2, 5), item('minecraft:prismarine_shard', 8, 2, 6), item(G, 5, 1, 3), item('minecraft:nautilus_shell', 4),
                    item('minecraft:enchanted_book', 4), item('minecraft:diamond', 2), item('minecraft:heart_of_the_sea', 1), item('minecraft:trident', 1)], 3, 4)],
    # the two that hold keys: a guaranteed key and a little else
    'marshal': [pool([key_entry('treasury')], 1, 1), pool([item('minecraft:iron_sword', 4), item('minecraft:arrow', 10, 6, 16), item('minecraft:gold_ingot', 8, 2, 5), item('minecraft:cooked_beef', 8, 2, 4),
                                                          item('minecraft:iron_chestplate', 3), item('minecraft:diamond', 2)], 2, 4)],
    'cook_key': [pool([key_entry('cellar')], 1, 1), pool([item('minecraft:bread', 10, 2, 5), item('minecraft:cooked_porkchop', 8, 2, 4), item('minecraft:golden_carrot', 4, 1, 3)], 1, 3)],
    'crypt_key': [pool([key_entry('vault')], 1, 1), pool([item('minecraft:bone', 10, 3, 8), item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:enchanted_book', 2)], 1, 3)],
}


def main():
    D.mkdir(parents=True, exist_ok=True)
    for name, pools in TABLES.items():
        (D / (name + '.json')).write_text(json.dumps({'type': 'minecraft:chest', 'pools': pools}, indent=2), encoding='utf-8')
    print('wrote', len(TABLES), 'tables to', D)


if __name__ == '__main__':
    main()
