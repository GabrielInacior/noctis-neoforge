"""Loot tables for the rooms of round 10 (castle_plans.py names them in `chest=`): armoury (weapon tiers), library (books, scrolls), apothecary, larder,
treasury. Vanilla items plus a few Noctis materials already used by the structure tables; no gear above the rank of the structures that use them.
`python tools/room_loot.py` writes data/noctis/loot_table/chests/room_*.json."""
import json
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'src/main/resources/data/noctis/loot_table/chests'


def item(name, w, lo=1, hi=1):
    e = {'type': 'minecraft:item', 'name': name, 'weight': w}
    if hi > 1:
        e['functions'] = [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}}]
    return e


TABLES = {
    'room_armoury': ('uniform', 3, 5, [item('minecraft:iron_sword', 8), item('minecraft:iron_axe', 6), item('minecraft:bow', 8), item('minecraft:arrow', 14, 6, 16),
                                       item('minecraft:shield', 6), item('minecraft:chainmail_helmet', 5), item('minecraft:chainmail_chestplate', 4),
                                       item('minecraft:chainmail_leggings', 5), item('minecraft:chainmail_boots', 5), item('minecraft:iron_ingot', 10, 2, 6),
                                       item('minecraft:crossbow', 4), item('minecraft:diamond_sword', 1), item('minecraft:iron_chestplate', 2)]),
    'room_library': ('uniform', 3, 5, [item('minecraft:book', 14, 1, 3), item('minecraft:paper', 14, 3, 8), item('minecraft:writable_book', 6), item('minecraft:ink_sac', 8, 1, 3),
                                       item('minecraft:lapis_lazuli', 8, 2, 6), item('minecraft:experience_bottle', 5, 1, 2), item('minecraft:map', 4),
                                       item('minecraft:compass', 4), item('minecraft:name_tag', 3), item('minecraft:enchanted_book', 1)]),
    'room_apothecary': ('uniform', 3, 5, [item('minecraft:spider_eye', 8, 1, 3), item('minecraft:glowstone_dust', 8, 2, 5), item('minecraft:redstone', 8, 2, 6),
                                          item('minecraft:nether_wart', 8, 2, 5), item('minecraft:blaze_powder', 6, 1, 3), item('minecraft:glass_bottle', 10, 2, 5),
                                          item('minecraft:golden_carrot', 5, 1, 3), item('minecraft:fermented_spider_eye', 5), item('minecraft:ghast_tear', 1)]),
    'room_larder': ('uniform', 3, 6, [item('minecraft:bread', 14, 2, 6), item('minecraft:cooked_beef', 10, 2, 5), item('minecraft:apple', 10, 2, 5),
                                      item('minecraft:cooked_porkchop', 8, 2, 4), item('minecraft:sweet_berries', 8, 3, 8), item('minecraft:pumpkin_pie', 5, 1, 3),
                                      item('minecraft:cake', 2), item('minecraft:golden_apple', 1), item('minecraft:honey_bottle', 4, 1, 2)]),
    'room_treasury': ('uniform', 3, 5, [item('minecraft:gold_ingot', 12, 3, 9), item('minecraft:emerald', 8, 2, 5), item('noctis:royal_garnet', 8, 1, 4),
                                        item('minecraft:diamond', 3), item('minecraft:gold_block', 2), item('minecraft:amethyst_shard', 8, 3, 9), item('minecraft:iron_ingot', 8, 2, 6)]),
}


def main():
    for name, (_, lo, hi, entries) in TABLES.items():
        d = {'type': 'minecraft:chest', 'pools': [{'rolls': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}, 'entries': entries}]}
        (D / (name + '.json')).write_text(json.dumps(d, indent=2), encoding='utf-8')
        print('wrote', name, len(entries), 'entries')


if __name__ == '__main__':
    main()
