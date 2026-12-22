"""The commerce data of Noctis (docs/TRADE.md): what every item is worth and what every shop sells and buys.

Writes src/main/resources/data/noctis/trade/trade.json, which Market reads. Run it after changing any table here.
`--check` fails when the file on disk is stale or a table names an item that does not exist.

Money is counted in silver pennies (1 crown = 100, 1 regal = 10000).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trade_catalog as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/data/noctis/trade/trade.json'
ITEMS = {p.stem for p in (ROOT / 'src/main/resources/assets/noctis/items').glob('*.json')}

# ---------------------------------------------------------------- values
# item: (buy base, sell base, group). The sell base is what a shop calls the thing worth when it buys; it is
# lower than the buy base for everything that can be crafted out of bought goods.
V = {}


def val(group, buy, sell=None, *items):
    for it in items:
        V[it] = (buy, buy if sell is None else sell, group)


def m(*names):
    return ['minecraft:' + n for n in names]


# herbs and seeds
val('herbs', 1.2, 1.0, 'garlic')
val('herbs', 3, 2.5, 'wolfsbane', 'moonpetal')
val('herbs', 2.4, 2, 'nightshade')
val('herbs', 4, 3.5, 'mandrake', 'bloodrose_petal', 'silverbloom')
val('seeds', 6, 1, 'wolfsbane_seeds', 'nightshade_seeds')
val('seeds', 8, 1, 'moonpetal_seeds', 'bloodrose_seeds')
val('seeds', 10, 2, 'mandrake_seeds')
# food
val('food', 2, 1, *m('wheat', 'carrot', 'potato', 'sweet_berries'))
val('food', 3, 1.5, *m('apple', 'glow_berries', 'honeycomb'))
val('food', 6, 3, *m('bread', 'baked_potato', 'cooked_cod', 'beef', 'porkchop'))
val('food', 9, 4, *m('cooked_beef', 'cooked_porkchop', 'honey_bottle'))
val('food', 12, 4, 'beast_jerky', 'root_stew')
# hides and odds
val('hides', 6, 4, *m('leather'))
val('hides', 3, 1.5, *m('string', 'bone', 'feather'))
val('misc', 5, 2.5, *m('gunpowder', 'spider_eye', 'arrow'))
val('misc', 1.5, .6, *m('paper', 'rotten_flesh'))
val('misc', 9, 3, *m('book'))
val('misc', 3, 1, *m('oak_log', 'vine', 'moss_block', 'glass_bottle'))
val('misc', 22, 10, *m('ender_pearl'))
val('misc', 14, 7, *m('phantom_membrane', 'blaze_powder'))
val('misc', 12, 4, *m('fire_charge'))
val('misc', 8, 4, *m('glowstone_dust', 'redstone', 'quartz', 'lapis_lazuli', 'amethyst_shard'))
val('misc', 100, 20, *m('golden_apple'))
# metals
val('metals', 2, 1.4, *m('iron_nugget'))
val('metals', 14, 9, *m('iron_ingot'))
val('metals', 5, 3, *m('copper_ingot', 'coal', 'charcoal'))
val('metals', 24, 14, *m('gold_ingot'))
val('metals', 16, 11, 'silver_ingot')
val('metals', 2, 1.2, 'silver_nugget')
# raw metal costs more than its ingot: a purifier doubles it, and a cheap raw lump would price every ingot down
val('metals', 36, 8, 'raw_silver')
val('metals', 24, 16, 'moonsteel')
val('metals', 54, 12, 'raw_moonsteel')
val('metals', 240, 110, 'gehenite_ingot')
val('metals', 8, 4, 'silver_dust')
# gems
val('gems', 40, 24, 'bloodstone', 'sunstone')
val('gems', 130, 60, *m('diamond'))
val('gems', 36, 18, *m('emerald'))
val('gems', 60, 36, 'royal_garnet', 'veil_silver', 'cinder_opal')
val('gems', 10, 6, 'hemolite', 'spirit_quartz')
val('gems', 30, 18, 'spirit_pearl', 'mirror_silver')
# what the night's creatures leave behind
val('spoils', 14, 10, 'vampire_fang')
val('spoils', 12, 8, 'beast_pelt')
val('spoils', 8, 5, 'grave_dust', 'cursed_bone')
val('spoils', 12, 8, 'ectoplasm')
val('spoils', 30, 18, 'rime_heart')
val('spoils', 16, 10, 'ember_core')
val('spoils', 18, 12, 'zealot_sigil')
val('spoils', 10, 6, 'blood_vial')
# a Blood Press turns one vial into one measure of Ichor, so Ichor is never worth more to a buyer than the vial
val('spoils', 30, 10, 'ichor')
val('relics', 600, 200, 'primordial_core')
val('relics', 200, 80, 'eclipse_shard')
val('relics', 480, 160, 'elder_heart')
# runes
val('runes', 40, 6, 'blank_rune')
RUNES = ['vitae', 'fang', 'aegis', 'gale', 'leech', 'ember', 'rime', 'thorn', 'umbra', 'haste', 'ward', 'fortune', 'claret', 'tide',
         'brand', 'briar', 'shade', 'gloam', 'barrow', 'hoarfrost', 'frenzy', 'sigil', 'powder', 'hex', 'lunar', 'aurora', 'stag',
         'feather', 'venom', 'miasma', 'sanguis', 'lupus', 'sol']
for i, r in enumerate(RUNES):
    val('runes', 260 if r in ('sanguis', 'lupus', 'sol') else 160 + 20 * (i % 3), 50, 'rune_' + r)
# brews, charms and supplies
val('brews', 90, 28, 'vintage_noble', 'beast_draught', 'mender_decoction')
val('brews', 140, 36, 'vintage_eclipse', 'moon_draught', 'vampire_oil', 'wildheart_salve')
val('brews', 200, 44, 'vintage_mist', 'barkskin_salve', 'beast_oil', 'garlic_decoction', 'owlsight_decoction')
val('brews', 260, 48, 'sigil_mist', 'sigil_bats', 'rootstone', 'silver_dust_bomb', 'stormheart_decoction', 'necrophage_oil')
val('brews', 320, 60, 'spiritstone', 'dancing_star', 'moon_dust', 'samum', 'void_oil', 'vintage_sire')
val('brews', 600, 100, 'elder_draught', 'royal_vintage', 'wraith_draught')
val('supplies', 14, 2, 'bandage')
val('supplies', 30, 4, 'rope', 'rope_ladder')
val('supplies', 90, 8, 'grappling_hook', 'herb_pouch', 'travelling_cloak')
val('supplies', 60, 6, 'silver_whetstone', 'moonsteel_whetstone', 'sunstone_whetstone', 'vermilion_whetstone', 'spirit_iron_whetstone')
val('supplies', 100, 12, 'armourers_kit', 'hidewrights_kit', 'bonebinder_salve')
val('supplies', 24, 2, 'garlic_flask', 'wolfsbane_flask', 'wolfsbane_sachet')
val('ammo', 5, 1, 'silver_arrow', 'silver_bolt', 'silver_shot')
val('ammo', 9, 1.5, 'moonsteel_arrow', 'sunstone_arrow')
# charms
val('charms', 240, 40, 'garlic_charm', 'fang_pendant', 'bone_ring', 'silver_seal_ring', 'pelt_girdle', 'bone_ward')
val('charms', 420, 70, 'veil_silver_ring', 'umbral_quartz_clasp', 'zealots_seal', 'rimeheart_amulet')
val('relics', 320, 0, 'vesper_heart', 'fang_crown', 'dawn_sigil')

# ---------------------------------------------------------------- the bloodlines
# line: (pact, signature weapon)
LINES = {'vesper': (1, 'crimson_scythe'), 'strigoi': (1, 'carrion_sickle'), 'lilin': (1, 'hemomancer_staff'), 'draugr': (1, 'grave_greatsword'),
         'frost': (2, 'moonclaw'), 'moonhowl': (2, 'moonhowl_glaive'), 'bloodmaw': (2, 'ripper_cleaver'), 'thornhide': (2, 'thornroot_staff'),
         'bjorn': (2, 'skullsplitter'), 'dawn': (3, 'sunlance'), 'gunwarden': (3, 'silver_flintlock'), 'arcanum': (3, 'sigil_tome'),
         'nightblade': (3, 'twin_kukris')}
PIECES = ('helmet', 'chestplate', 'leggings', 'boots')
PIECE_PRICE = {'helmet': 1.0, 'chestplate': 1.6, 'leggings': 1.4, 'boots': .8}
TIER_PRICE = {'initiate_': 80, '': 220, 'ascendant_': 560}
for line, (pact, weapon) in LINES.items():
    for prefix, base in TIER_PRICE.items():
        for piece in PIECES + ('blade',):
            it = prefix + line + '_' + piece
            price = base * PIECE_PRICE.get(piece, 1.2)
            val('gear', round(price), round(price * .5), it)
    val('gear', 1200, 500, 'exalted_' + line + '_blade')
    val('gear', 2600, 900, 'eternal_' + line + '_blade')
    val('gear', 420, 160, weapon)
    val('gear', 300, 0, 'oath_' + line)
    val('deco', 40, 6, line + '_lantern')
val('gear', 160, 60, 'sanguine_scythe', 'bone_recurve', 'pepperbox_revolver')
val('gear', 400, 160, 'gehenite_reaper', 'gehenite_warbow', 'ember_pistol')
val('gear', 900, 300, 'last_night', 'starfall_bow', 'eclipse_handcannon')
val('gear', 70, 25, *m('iron_axe'))
val('deco', 30, 2, 'codex_vesper', 'codex_frost', 'codex_dawn')
for faction_book in ('garlic_braid',):
    val('deco', 20, 4, faction_book)

# ---------------------------------------------------------------- shops
# A ware: (item, bundle, stock, restock, every days, tier, blood level, extra cost item, extra count, pact)
SHOPS = {}


def w(item, n=1, stock=4, restock=None, every=1, tier=1, level=1, cost=None, cn=0, pact=0, rot=0, spec=False):
    return dict(item=item, n=n, stock=stock, restock=stock if restock is None else restock, every=every, tier=tier, level=level,
                **({'cost': cost, 'costCount': cn} if cost else {}), **({'pact': pact} if pact else {}),
                **({'rot': rot} if rot else {}), **({'spec': True} if spec else {}))


def shop(key, wares, wants, favour=(), taboo=()):
    SHOPS[key] = dict(wares=wares, wants=list(wants), favour=list(favour), taboo=list(taboo))


def gear_of(line, pieces=PIECES + ('blade',), tiers=(('initiate_', 1, 1), ('', 2, 1))):
    pact = LINES[line][0]
    out = []
    for prefix, tier, level in tiers:
        for piece in pieces:
            out.append(w(prefix + line + '_' + piece, 1, 1, 1, 2, tier, level, pact=pact))
    return out


def signature(line, tier=2):
    pact, weapon = LINES[line]
    return w(weapon, 1, 1, 1, 3, tier, 6, pact=pact)


def oath(line, tier=2):
    return w('oath_' + line, 1, 1, 1, 3, tier, 1, pact=LINES[line][0])


def smith_shop(line, orphan, extra):
    """The smith of a house: its bloodline's sets, its blades and its signature weapon; an orphan line it looks after."""
    out = gear_of(line) + [signature(line)]
    out += gear_of(line, tiers=(('ascendant_', 3, 18),))
    out += [w('exalted_' + line + '_blade', 1, 1, 1, 5, 3, 40, pact=LINES[line][0])]
    if orphan:
        out += gear_of(orphan, tiers=(('initiate_', 2, 1),)) + [signature(orphan, 3)]
    return out + extra


def brews(*names, tier=1, level=1, stock=6, restock=2):
    return [w(n, 1, stock, restock, 1, tier + i // 2, level) for i, n in enumerate(names)]


def runes(*names, tier=2):
    return [w('rune_' + n, 1, 2, 1, 2, min(4, tier + i // 2), 1, 'blank_rune', 1) for i, n in enumerate(names)]


HERB_WANTS = ('herbs', 'food', 'hides', 'seeds', 'misc')

FACTIONS = ['vesper', 'frostfang', 'dawn', 'thorns', 'pale', 'cinder', 'ashen', 'penitent', 'bjorn']
# faction -> (patron line, orphan line it also outfits, what it likes, what it will not touch)
HOUSE = {
    'vesper': ('vesper', None, ('blood_vial', 'bloodrose_petal'), ('garlic', 'silver_ingot', 'silver_nugget', 'raw_silver')),
    'frostfang': ('frost', 'thornhide', ('beast_pelt', 'rime_heart'), ('silver_ingot', 'silver_nugget', 'raw_silver')),
    'dawn': ('dawn', 'nightblade', ('silver_ingot', 'vampire_fang'), ('blood_vial', 'ichor')),
    'thorns': ('lilin', None, ('hemolite', 'bloodrose_petal'), ('garlic', 'silver_ingot', 'silver_nugget', 'raw_silver')),
    'pale': ('strigoi', None, ('grave_dust', 'ectoplasm'), ('garlic', 'silver_ingot', 'silver_nugget', 'raw_silver')),
    'cinder': ('draugr', None, ('ember_core', 'cursed_bone'), ('garlic', 'silver_ingot', 'silver_nugget', 'raw_silver')),
    'ashen': ('bloodmaw', 'moonhowl', ('spirit_pearl', 'cursed_bone'), ('silver_ingot', 'silver_nugget', 'raw_silver')),
    'penitent': ('arcanum', 'gunwarden', ('zealot_sigil', 'silver_ingot'), ('blood_vial', 'ichor')),
    'bjorn': ('bjorn', None, ('beast_pelt', 'minecraft:honeycomb'), ('silver_ingot', 'silver_nugget', 'raw_silver')),
}

# provisioners: the staples of the house and what only it sells
MERCHANT = {
    'vesper': [w('blood_vial', 2, 12, 6), w('bloodrose_seeds', 3, 8, 4), w('nightshade_seeds', 3, 8, 4), w('ichor', 2, 6, 3, 1, 2),
               w('bloodstone', 2, 4, 2, 1, 2), w('vesper_lantern', 1, 4, 2, 2, 2), w('royal_vintage', 1, 1, 1, 4, 4, 55)],
    'frostfang': [w('minecraft:cooked_beef', 4, 12, 8), w('minecraft:cooked_cod', 4, 12, 8), w('beast_jerky', 2, 8, 4), w('wolfsbane_seeds', 3, 8, 4),
                  w('moonsteel', 1, 8, 4, 1, 2), w('beast_pelt', 2, 6, 3, 1, 2), w('frost_lantern', 1, 4, 2, 2, 2), w('wolfsbane_flask', 1, 4, 2, 1, 3)],
    'dawn': [w('garlic', 8, 16, 8), w('minecraft:bread', 4, 16, 8), w('bandage', 3, 8, 4), w('silver_ingot', 1, 8, 4, 1, 2), w('sunstone', 2, 4, 2, 1, 2),
             w('dawn_lantern', 1, 4, 2, 2, 2), w('garlic_flask', 2, 6, 3, 1, 2), w('garlic_braid', 1, 6, 3, 2)],
    'thorns': [w('blood_vial', 2, 10, 5), w('bloodrose_petal', 4, 10, 5), w('hemolite', 4, 8, 4), w('mandrake_seeds', 2, 6, 3),
               w('royal_garnet', 2, 4, 2, 1, 2), w('lilin_lantern', 1, 4, 2, 2, 2), w('ichor', 2, 6, 3, 1, 2)],
    'pale': [w('blood_vial', 2, 8, 4), w('grave_dust', 3, 8, 4), w('minecraft:paper', 8, 8, 4), w('veil_silver', 2, 4, 2, 1, 2),
             w('ectoplasm', 2, 6, 3, 1, 2), w('strigoi_lantern', 1, 4, 2, 2, 2)],
    'cinder': [w('blood_vial', 2, 8, 4), w('minecraft:coal', 8, 12, 8), w('minecraft:blaze_powder', 2, 6, 3), w('ember_core', 2, 6, 3, 1, 2),
               w('cinder_opal', 2, 4, 2, 1, 2), w('draugr_lantern', 1, 4, 2, 2, 2), w('minecraft:fire_charge', 4, 6, 3, 1, 2)],
    'ashen': [w('minecraft:beef', 6, 12, 8), w('minecraft:bone', 6, 12, 8), w('beast_jerky', 2, 6, 3), w('spirit_quartz', 3, 8, 4),
              w('spirit_pearl', 1, 4, 2, 1, 2), w('bloodmaw_lantern', 1, 4, 2, 2, 2), w('moonpetal_seeds', 3, 8, 4)],
    'penitent': [w('minecraft:bread', 4, 14, 8), w('garlic', 8, 12, 8), w('silver_dust', 4, 8, 4), w('silver_shot', 16, 10, 5),
                 w('bandage', 3, 8, 4, 1, 2), w('arcanum_lantern', 1, 4, 2, 2, 2), w('cinder_opal', 2, 3, 1, 2, 3)],
    'bjorn': [w('minecraft:honey_bottle', 3, 12, 8), w('root_stew', 2, 8, 4), w('beast_pelt', 2, 8, 4, 1, 2), w('moonsteel', 1, 8, 4),
              w('minecraft:cooked_porkchop', 4, 10, 6), w('bjorn_lantern', 1, 4, 2, 2, 2), w('wolfsbane', 4, 8, 4, 1, 2)],
}

# smiths: extra beyond the house's sets
SMITH_EXTRA = {
    'vesper': [w('sanguine_scythe', 1, 1, 1, 3, 2, 1, pact=1), w('gehenite_reaper', 1, 1, 1, 6, 3, 55, 'gehenite_ingot', 2, 1),
               w('last_night', 1, 1, 1, 10, 4, 70, 'primordial_core', 1, 1), w('silver_whetstone', 1, 4, 2, 2)],
    'frostfang': [w('bone_recurve', 1, 1, 1, 3, 2, 1, pact=2), w('gehenite_warbow', 1, 1, 1, 6, 3, 55, 'gehenite_ingot', 2, 2),
                  w('starfall_bow', 1, 1, 1, 10, 4, 70, 'primordial_core', 1, 2), w('moonsteel_arrow', 8, 6, 3), w('moonsteel_whetstone', 1, 4, 2, 2, 2)],
    'dawn': [w('pepperbox_revolver', 1, 1, 1, 3, 2, 1, pact=3), w('ember_pistol', 1, 1, 1, 6, 3, 55, 'gehenite_ingot', 2, 3),
             w('eclipse_handcannon', 1, 1, 1, 10, 4, 70, 'primordial_core', 1, 3), w('silver_bolt', 8, 8, 4), w('sunstone_whetstone', 1, 4, 2, 2)],
    'thorns': [w('vermilion_whetstone', 1, 4, 2, 2), w('minecraft:iron_ingot', 3, 8, 4)],
    'pale': [w('armourers_kit', 1, 3, 1, 1, 2), w('spirit_iron_whetstone', 1, 4, 2, 2), w('minecraft:iron_ingot', 3, 8, 4)],
    'cinder': [w('vermilion_whetstone', 1, 5, 2, 2), w('gehenite_ingot', 1, 2, 1, 3, 3, 55), w('minecraft:iron_ingot', 4, 10, 5)],
    'ashen': [w('hidewrights_kit', 1, 3, 1, 1, 2), w('moonsteel', 1, 6, 3), w('silver_arrow', 8, 6, 3)],
    'penitent': [w('silver_arrow', 8, 8, 4), w('silver_shot', 16, 10, 5), w('silver_whetstone', 1, 4, 2, 2)],
    'bjorn': [w('minecraft:iron_axe', 1, 3, 2, 2), w('moonsteel_arrow', 8, 6, 3), w('moonsteel_whetstone', 1, 4, 2, 2)],
}

# apothecaries
ALCHEMY = {
    'vesper': brews('vintage_noble', 'vintage_eclipse', 'vintage_mist', 'sigil_mist') + [w('vintage_sire', 1, 2, 1, 3, 4, 28), w('nightshade', 4, 8, 4)],
    'thorns': brews('sigil_bats', 'sigil_mist', 'vintage_mist') + [w('elder_draught', 1, 1, 1, 6, 4, 55), w('bloodrose_petal', 4, 10, 5)],
    'pale': brews('vintage_eclipse', 'vintage_noble', 'void_oil') + [w('wraith_draught', 1, 1, 1, 5, 3, 28), w('mandrake', 4, 8, 4)],
    'cinder': brews('dancing_star', 'vintage_noble', 'sigil_bats') + [w('blood_vial', 4, 8, 4), w('minecraft:glowstone_dust', 4, 8, 4)],
    'frostfang': brews('beast_draught', 'moon_draught', 'barkskin_salve', 'rootstone') + [w('wolfsbane', 4, 8, 4), w('moonpetal', 4, 8, 4)],
    'ashen': brews('beast_draught', 'wildheart_salve', 'spiritstone') + [w('bonebinder_salve', 1, 4, 2, 1, 2), w('mandrake', 4, 8, 4)],
    'bjorn': brews('barkskin_salve', 'beast_draught') + [w('minecraft:honeycomb', 6, 10, 5), w('minecraft:honey_bottle', 3, 10, 5),
                                                        w('bandage', 3, 8, 4)],
    'dawn': brews('mender_decoction', 'vampire_oil', 'beast_oil', 'silver_dust_bomb') + [w('garlic_decoction', 1, 4, 2, 1, 2), w('garlic', 8, 16, 8)],
    'penitent': brews('owlsight_decoction', 'necrophage_oil', 'moon_dust', 'samum') + [w('stormheart_decoction', 1, 3, 1, 2, 3, 18),
                                                                                  w('moonpetal', 4, 8, 4)],
}

# scholars: books, blank runes, oaths, runes of the house
SCHOLAR = {
    'vesper': ['codex_vesper', ('claret', 'vitae', 'leech', 'umbra', 'thorn', 'sanguis')],
    'thorns': ['codex_vesper', ('briar', 'thorn', 'hex', 'venom', 'haste', 'sanguis')],
    'pale': ['codex_vesper', ('shade', 'gloam', 'barrow', 'miasma', 'ward', 'sanguis')],
    'cinder': ['codex_vesper', ('ember', 'brand', 'fang', 'powder', 'fortune', 'sanguis')],
    'frostfang': ['codex_frost', ('rime', 'hoarfrost', 'aurora', 'fang', 'gale', 'lupus')],
    'ashen': ['codex_frost', ('frenzy', 'tide', 'fang', 'stag', 'leech', 'lupus')],
    'bjorn': ['codex_frost', ('aegis', 'ward', 'stag', 'haste', 'gale', 'lupus')],
    'dawn': ['codex_dawn', ('ember', 'ward', 'aegis', 'lunar', 'fortune', 'sol')],
    'penitent': ['codex_dawn', ('sigil', 'powder', 'hex', 'vitae', 'ward', 'sol')],
}

# relic brokers (the nobles)
BROKER = {
    'vesper': ['vesper_heart', 'bone_ring', 'veil_silver_ring', 'royal_garnet'],
    'thorns': ['vesper_heart', 'umbral_quartz_clasp', 'royal_garnet', 'mirror_silver'],
    'pale': ['vesper_heart', 'veil_silver_ring', 'veil_silver', 'ectoplasm'],
    'cinder': ['vesper_heart', 'bone_ward', 'cinder_opal', 'ember_core'],
    'frostfang': ['fang_crown', 'rimeheart_amulet', 'rime_heart', 'moonsteel'],
    'ashen': ['fang_crown', 'fang_pendant', 'spirit_pearl', 'beast_pelt'],
    'bjorn': ['fang_crown', 'pelt_girdle', 'rime_heart', 'moonsteel'],
    'dawn': ['dawn_sigil', 'silver_seal_ring', 'sunstone', 'garlic_charm'],
    'penitent': ['dawn_sigil', 'zealots_seal', 'zealot_sigil', 'garlic_charm'],
}

# the fence buys everything that has a price; the black market sells these (every house's own goods, smuggled)
for f in FACTIONS:
    line, orphan, favour, taboo = HOUSE[f]
    shop(f + '/merchant', [x for x in MERCHANT[f] if x['stock']], ('food', 'herbs', 'hides', 'seeds', 'misc'), favour, taboo)
    shop(f + '/smith', [x for x in smith_shop(line, orphan, SMITH_EXTRA[f]) if x['stock']], ('metals', 'gear', 'ammo'), favour, taboo)
    shop(f + '/alchemist', ALCHEMY[f], ('herbs', 'spoils', 'brews', 'seeds'), favour, taboo)
    book, rs = SCHOLAR[f]
    wares = [w(book, 1, 3, 1), w('blank_rune', 2, 8, 4)] + [w('oath_' + line, 1, 1, 1, 3, 2, pact=LINES[line][0])]
    if orphan:
        wares.append(oath(orphan, 3))
    wares += runes(*rs)
    shop(f + '/scholar', wares, ('runes', 'misc', 'charms', 'supplies', 'deco'), favour, taboo)
    noble = [w(BROKER[f][0], 1, 1, 1, 7, 2), w(BROKER[f][1], 1, 1, 1, 7, 3), w(BROKER[f][2], 1, 4, 2, 2, 2), w(BROKER[f][3], 1, 4, 2, 2, 2),
             w('elder_heart', 1, 1, 1, 10, 3, 28), w('primordial_core', 1, 1, 1, 14, 4, 70, 'eclipse_shard', 1),
             w('eternal_' + line + '_blade', 1, 1, 1, 14, 4, 70, 'eclipse_shard', 2, LINES[line][0])]
    shop(f + '/noble', noble, ('gems', 'spoils', 'relics', 'charms'), favour, taboo)

# ---------------------------------------------------------------- departments: blocks, furniture, gardens, mines, arms
ROLE_INDEX = {}


def price(group, item, buy):
    if item not in V:
        val(group, buy, round(buy * .25, 2), item)


for it in C.BLOCK_ITEMS:
    c = C.classify(it)
    if c:
        price({'plants': 'seeds', 'furniture': 'deco'}.get(c[0], c[0]), it, c[1])
for it, buy in C.V_BUILD.items():
    price('build', 'minecraft:' + it, buy)
for it, buy in C.V_PLANTS.items():
    price('seeds', 'minecraft:' + it, buy)
for it, buy in C.V_ORES.items():
    price('ores', 'minecraft:' + it, buy)
for it in sorted(C.ITEMS):
    if it.endswith('_sapling'):
        price('seeds', it, 14)
    elif it.endswith('_seeds'):
        price('seeds', it, 8)
    elif it.startswith('raw_') or it.endswith('_ingot'):
        price('metals', it, 24)

# the plain arms of docs/GEAR.md, read from the tables that make them
GEAR_JAVA = (ROOT / 'src/main/java/br/noctis/Gear.java').read_text(encoding='utf8')
MAT_PRICE = {'frostgold': 60, 'silver': 80, 'spirit_iron': 140, 'vermilion': 320, 'bloodstone': 260, 'moonsteel': 240,
             'sunstone': 250, 'gehenite': 900, 'emerald': 200, 'lapis': 90}
MAT_TIER = {'gehenite': (3, 55), 'vermilion': (3, 28), 'bloodstone': (2, 14), 'moonsteel': (2, 14), 'sunstone': (2, 14)}
for it, buy in (('bow', 40), ('crossbow', 60), ('shield', 50)):
    price('gear', 'minecraft:' + it, buy)
GENERIC = []  # (item, tier, level)
for kind, parts in (('Mat', ('sword', 'pickaxe', 'axe', 'shovel', 'hoe')), ('Armor', ('helmet', 'chestplate', 'leggings', 'boots'))):
    for mat in re.findall(r'new %s\("([a-z_]+)"' % kind, GEAR_JAVA):
        for part in parts:
            it = mat + '_' + part
            if it in C.ITEMS:
                price('gear', it, round(MAT_PRICE.get(mat, 220) * C.GEAR_PRICE[part]))
                GENERIC.append((it, *MAT_TIER.get(mat, (1, 1))))


def shelve(faction, role, wares):
    """Adds wares to a resident's counter; one already there is only marked as the house's own trade."""
    have = {x['item']: x for x in SHOPS[faction + '/' + role]['wares']}
    for x in wares:
        old = have.get(x['item'])
        if old is None:
            SHOPS[faction + '/' + role]['wares'].append(x)
            have[x['item']] = x
        elif x.get('spec'):
            old['spec'] = True


def block_wares(faction, group):
    return [it for it in C.BLOCK_ITEMS if (C.classify(it) or ('',))[0] == group]


def tiers_of(item):
    if 'gehenite' in item:
        return 3, 55
    if re.search(r'diamond|netherite|vermilion|veil_silver|royal_garnet|cinder_opal', item):
        return 2, 18
    return 1, 1


for f in FACTIONS:
    dept, role = C.SPECIALTY[f]
    # what every house carries of its own: a few blocks and pieces in its style, and the plainest of everything
    for group, at, n, stock, most in (('build', 'merchant', 16, 4, 8), ('furniture', 'scholar', 1, 2, 6), ('plants', 'merchant', 3, 4, 4)):
        own = [it for it in block_wares(f, group) if C.style_of(it) == f]
        own.sort(key=lambda it: (C.slot(it, 97), it))
        shelve(f, at, [w(it, n, stock, max(1, stock // 2), 1) for it in own[:most]])
    shelve(f, 'merchant', [w('minecraft:' + it, 16, 6, 3) for it in C.V_BUILD_BASIC])
    shelve(f, 'merchant', [w('minecraft:' + it, 4, 8, 4) for it in C.V_PLANTS_BASIC])
    shelve(f, 'smith', [w('minecraft:coal', 8, 6, 3), w('minecraft:iron_ingot', 3, 6, 3), w('minecraft:copper_ingot', 4, 6, 3)])

    if dept == 'build':
        shelve(f, role, [w(it, 16, 10, 5, 1, rot=0 if C.style_of(it) == f else C.slot(it), spec=True) for it in block_wares(f, 'build')])
        shelve(f, role, [w('minecraft:' + it, 16, 12, 8, spec=True) for it in C.V_BUILD])
        SHOPS[f + '/' + role]['wants'].append('build')
    elif dept == 'furniture':
        shelve(f, role, [w(it, 1, 4, 2, 1, rot=0 if C.style_of(it) == f else C.slot(it), spec=True) for it in block_wares(f, 'furniture')])
    elif dept == 'seeds':
        shelve(f, role, [w(it, 3, 12, 6, 1, rot=0 if C.style_of(it) in (f, None) else C.slot(it), spec=True) for it in block_wares(f, 'plants')])
        shelve(f, role, [w('minecraft:' + it, 4, 12, 8, spec=True) for it in C.V_PLANTS])
        shelve(f, role, [w(it, 3, 10, 5, spec=True) for it in ('wolfsbane_seeds', 'nightshade_seeds', 'moonpetal_seeds', 'bloodrose_seeds',
                                                               'mandrake_seeds')])
    elif dept == 'mines':
        ores = block_wares(f, 'ores') + ['minecraft:' + x for x in C.V_ORES] + ['silver_ingot', 'raw_silver', 'moonsteel', 'raw_moonsteel',
                'silver_dust', 'gehenite_ingot', 'bloodstone', 'sunstone', 'hemolite', 'spirit_quartz', 'spirit_pearl', 'royal_garnet',
                'veil_silver', 'cinder_opal', 'mirror_silver', 'minecraft:coal', 'minecraft:charcoal', 'minecraft:copper_ingot',
                'minecraft:iron_ingot', 'minecraft:gold_ingot', 'minecraft:diamond', 'minecraft:emerald']
        shelve(f, role, [w(it, 4 if V[it][0] <= 16 else 1, 8, 4, 1, *tiers_of(it), spec=True) for it in ores if it in V])
    elif dept == 'arms':
        shelve(f, role, [w(it, 1, 2, 1, 2, tier, level, spec=True) for it, tier, level in GENERIC])
        shelve(f, role, [w(it, 16, 12, 6, spec=True) for it in ('minecraft:arrow', 'silver_arrow', 'silver_bolt', 'silver_shot')])
        shelve(f, role, [w(it, 1, 3, 1, 2, spec=True) for it in ('minecraft:bow', 'minecraft:crossbow', 'minecraft:shield')])
    elif dept == 'hunt':
        hides = [it for it in ('minecraft:leather', 'minecraft:string', 'minecraft:bone', 'minecraft:feather', 'beast_pelt', 'rime_heart',
                               'werewolf_hide', 'bat_membrane', 'wraith_shroud', 'ossified_plate', 'fiend_chitin', 'vampire_fang') if it in V or it in C.ITEMS]
        for it in hides:
            price('hides', it, 12)
        shelve(f, role, [w(it, 4 if V[it][0] <= 8 else 1, 12, 6, spec=True) for it in hides])
        shelve(f, role, [w(it, 1, 3, 1, 2, spec=True) for it in ('minecraft:bow', 'bone_recurve', 'frost_pelt_rack', 'hunting_spoils', 'fur_rug',
                                                                 'fur_block') if it in V or it.startswith('minecraft:')])
        shelve(f, role, [w(it, 8, 8, 4, spec=True) for it in ('minecraft:arrow', 'moonsteel_arrow', 'beast_jerky')])
        # what is made of the hunt: the coats and plates of the night's creatures
        shelve(f, role, [w(it, 1, 2, 1, 2, 2, spec=True) for it, _, _ in GENERIC if it.split('_')[0] in ('wolfhide', 'batskin', 'shroud', 'boneplate', 'chitin')])
    elif dept == 'provisions':
        food = sorted(it for it, v in V.items() if v[2] in ('food', 'supplies'))
        shelve(f, role, [w(it, 4 if V[it][0] <= 12 else 1, 10, 5, spec=True) for it in food])
    elif dept == 'apothecary':
        brewed = sorted(it for it, v in V.items() if v[2] in ('brews', 'herbs'))
        shelve(f, role, [w(it, 4 if V[it][0] <= 8 else 1, 6, 3, 1, spec=True) for it in brewed])
    elif dept == 'relics':
        curios = sorted(it for it, v in V.items() if v[2] in ('charms', 'runes'))
        shelve(f, role, [w(it, 1, 2, 1, 2, 2 if V[it][0] > 300 else 1, **({'cost': 'blank_rune', 'cn': 1} if it.startswith('rune_') and it != 'blank_rune' else {}), spec=True) for it in curios])

# ---------------------------------------------------------------- the thinner counters
# Every noble keeps a case of gems and a few charms of its own; Frostfang's hunters carry what the hunt brings in and needs.
CASE_GEMS = ['royal_garnet', 'veil_silver', 'cinder_opal', 'hemolite', 'minecraft:emerald', 'minecraft:lapis_lazuli', 'minecraft:amethyst_shard',
             'minecraft:diamond']
price('gems', 'minecraft:lapis_lazuli', 16)
price('gems', 'minecraft:amethyst_shard', 14)
CHARMS = sorted(it for it, v in V.items() if v[2] == 'charms' and not C.GATE.fullmatch(it))
for n, f in enumerate(FACTIONS):
    gems = [CASE_GEMS[(n + i) % len(CASE_GEMS)] for i in range(4)]
    shelve(f, 'noble', [w(it, 1, 4, 2, 2) for it in gems])
    case = sorted(CHARMS, key=lambda it: C.slot(f + it, 997))[:6]
    shelve(f, 'noble', [w(it, 1, 1, 1, 3, 2 if V[it][0] > 300 else 1) for it in case])
HUNT = {'minecraft:rabbit_hide': 6, 'minecraft:rabbit_foot': 30, 'minecraft:beef': 8, 'minecraft:porkchop': 8, 'minecraft:mutton': 8,
        'minecraft:chicken': 6, 'minecraft:rabbit': 8, 'minecraft:egg': 4, 'minecraft:ink_sac': 6, 'minecraft:lead': 40, 'minecraft:saddle': 200,
        'minecraft:leather_helmet': 40, 'minecraft:leather_chestplate': 60, 'minecraft:leather_leggings': 52, 'minecraft:leather_boots': 34,
        'minecraft:spectral_arrow': 8}
for it, buy in HUNT.items():
    price('hides', it, buy)
shelve('frostfang', 'merchant', [w(it, 4 if V[it][0] <= 8 else 1, 8, 4, spec=True) for it in HUNT])
shelve('frostfang', 'merchant', [w(it, 1, 4, 2, 1, spec=True) for it in ('grave_dust', 'cursed_bone', 'ectoplasm', 'ember_core', 'rope',
                                                                      'grappling_hook', 'travelling_cloak', 'hidewrights_kit', 'wolfsbane_flask')])

# what no counter has must be listed as not sold, with its reason
LISTED = {x['item'] for s in SHOPS.values() for x in s['wares']}
MISSING = [it for it in C.BLOCK_ITEMS if it not in LISTED and not C.unsold(it)]
ORPHAN_SEEDS = [it for it in C.ITEMS if (it.endswith('_seeds') or it.endswith('_sapling') or it.endswith('_ore')) and it not in LISTED and not C.unsold(it)]
assert not MISSING and not ORPHAN_SEEDS, ('neither sold nor listed as unsold', MISSING[:20], ORPHAN_SEEDS)

ALL_GROUPS = sorted({g for _, _, g in V.values()})
shop('fence', [], ALL_GROUPS)
# the black market: the pool it draws four wares a night from
BLACK = [w('blood_vial', 4, 4), w('ichor', 4, 3), w('moonsteel', 4, 3), w('silver_ingot', 6, 3), w('gehenite_ingot', 1, 1),
         w('vintage_mist', 1, 2), w('sigil_mist', 2, 2), w('eclipse_shard', 1, 1, level=40), w('rune_sanguis', 1, 1), w('rune_lupus', 1, 1),
         w('rune_sol', 1, 1), w('spirit_pearl', 3, 2), w('royal_garnet', 2, 2), w('veil_silver', 2, 2), w('cinder_opal', 2, 2),
         w('stormheart_decoction', 1, 2), w('zealot_sigil', 2, 2), w('rime_heart', 2, 2), w('elder_heart', 1, 1, level=55)]
for line, (pact, weapon) in LINES.items():
    BLACK.append(w(weapon, 1, 1, level=14, pact=pact))
shop('black', BLACK, ())

# What only a boss or a realm gives is on no counter. Work in Gehenite may be forged for coins and the metal the customer
# brought back; an Eternal blade is the Primordial Core's own work and is not sold at all.
for s in SHOPS.values():
    s['wares'] = [x for x in s['wares'] if not C.GATE.fullmatch(x['item'])
                  or (x['item'].startswith('gehenite_') and C.GATE.fullmatch(x.get('cost', '')))]


def build():
    bad = []
    for key, s in SHOPS.items():
        for x in s['wares']:
            for it in [x['item'], x.get('cost')]:
                if it is None:
                    continue
                if not it.startswith('minecraft:') and it not in ITEMS:
                    bad.append((key, it))
                if it == x['item'] and it not in V:
                    bad.append((key, it + ' has no value'))
    for it in V:
        if not it.startswith('minecraft:') and it not in ITEMS:
            bad.append(('values', it))
    if bad:
        raise SystemExit('trade_data: unknown items %s' % sorted(set(bad)))
    return json.dumps({'values': {k: list(v) for k, v in sorted(V.items())}, 'shops': SHOPS}, indent=1, sort_keys=True) + '\n'


if __name__ == '__main__':
    text = build()
    if '--check' in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding='utf8') != text:
            raise SystemExit('trade_data: trade.json is stale, run python tools/trade_data.py')
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding='utf8', newline='\n')
    print('trade: %d values, %d shops. OK' % (len(V), len(SHOPS)))
