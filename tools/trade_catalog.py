"""Blocks, furniture, plants, ores and arms of the counters (docs/TRADE.md, "Departments and specialties").

Every block item of the mod is classified here by its name. What is not sold at all is listed in UNSOLD, with the reason, so that
nothing is left out by accident: `check` fails on an item that is neither on a shelf nor in that list."""
import re
import zlib
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis'
ITEMS = {p.stem for p in (ASSETS / 'items').glob('*.json')}
BLOCK_ITEMS = sorted(ITEMS & {p.stem for p in (ASSETS / 'blockstates').glob('*.json')})

# which house styles each faction's carpenters and masons work in (the name in front of the block)
STYLES = {'vesper': ('vesper',), 'frostfang': ('frost', 'thornhide'), 'dawn': ('dawn', 'nightblade'), 'thorns': ('lilin', 'thorn'),
          'pale': ('pale', 'strigoi'), 'cinder': ('cinder', 'draugr'), 'ashen': ('ashen', 'bloodmaw', 'moonhowl'),
          'penitent': ('penitent', 'arcanum', 'gunwarden'), 'bjorn': ('bjorn',)}

# what each house is known for: (department, resident role it stands behind)
SPECIALTY = {'vesper': ('furniture', 'scholar'), 'bjorn': ('build', 'merchant'), 'penitent': ('seeds', 'merchant'),
             'frostfang': ('hunt', 'merchant'), 'ashen': ('provisions', 'merchant'), 'dawn': ('arms', 'smith'),
             'cinder': ('mines', 'smith'), 'thorns': ('apothecary', 'alchemist'), 'pale': ('relics', 'noble')}

# progression gates: the drops of bosses, the keys and the metal of Gehena, and the Eternal blades made of the Primordial Core
GATE = re.compile(r'primordial_core|eclipse_shard|elder_heart|vesper_heart|fang_crown|dawn_sigil|thorn_diadem|hollow_eye|ashen_halo'
                  r'|seraph_feather|cinder_heart|void_eye|eternal_\w+_blade|gehenite_\w+|raw_gehenite\w*')

UNSOLD = [
    (r'.*_oath_altar|pact_altar|hall_return_stone', 'rites: an altar is earned, not bought'),
    (r'trophy_.*|treasure_pile|bounty_board', 'won, not bought'),
    (r'blood_(pool|splatter|drip)|spilled_blood|frozen_blood|ritual_circle|elder_litter|bloodrime', 'traces left by the world, not goods'),
    (r'sovereign_.*|seal_.*', 'belongs to a story'),
    (r'gehenite_(ore|block|bricks.*|ingot|nugget)|raw_gehenite.*', 'only Gehena gives it'),
]

ORE_PRICE = {'coal': 8, 'copper': 16, 'iron': 36, 'redstone': 16, 'lapis': 16, 'gold': 56, 'silver': 44, 'moonsteel': 64,
             'sunstone': 44, 'bloodstone': 44, 'hemolite': 24, 'diamond': 150, 'emerald': 44, 'cinder_opal': 64, 'royal_garnet': 64,
             'veil_silver': 64, 'mirror_silver': 40, 'spirit_quartz': 20, 'spirit_iron': 30, 'frostgold': 48, 'gehenite': 260,
             'cinnabar': 16, 'saltpetre': 16, 'iolite': 40, 'umbral_quartz': 40}
# a storage block is never cheaper than what it breaks back into
STORAGE = {'silver_block': 144, 'moonsteel_block': 216, 'bloodstone_block': 360, 'sunstone_block': 360, 'gehenite_block': 2160,
           'frostgold_block': 432, 'spirit_iron_block': 270, 'raw_silver_block': 330, 'raw_moonsteel_block': 486,
           'raw_frostgold_block': 360, 'raw_spirit_iron_block': 234, 'vermilion_block': 144, 'ember_coal_block': 72}
CRYSTAL_BLOCKS = 48

BUILD = re.compile(r'.*(_stairs|_slab|_wall|_bricks|_tiles|_planks|_log|_glass|_pane|_shingle|_fence|_fence_gate|_door|_trapdoor|_button|'
                   r'_pressure_plate|_masonry|_plating|_pillar|_plinth|_capital|_corbel|_eave_bracket|_gutter|_finial|_pinnacle|_ridge_cap|'
                   r'_ridge_end|_ridge_half|_weathervane|_crest|_inlay|_roof_cross|_tracery|_sand|_loam|_sod|_turf|_gravel|_snow|_slate|'
                   r'_sandstone|_basalt|_mud|_peat|_duff|_ivorite|_obsidian|_nightstone|_gloamstone|_rock|_lattice|_trim|_mosaic)$|'
                   r'gloamstone|hollowstone|ivorite|mirrorstone|rimeslate|rosestone|saltstone|spirestone|veinrock|cinderslate|'
                   r'dunesandstone|gravemire|nightstone|sorrow_ice|wailing_ice|night_road|bone_mass|flesh_block|fur_block|gloomglass|weeping_gloomglass')
PLANT = re.compile(r'.*(_leaves|leaf|_sapling|_fern|_bloom|_grass|_lily|_orchid|_thistle|_sage|_moss|_vine|_reed|_lichen|_litter|_mat|_tuft|'
                   r'_lotus|_flower|_root|_bramble|_stem|_fungus|_shroom|_stalk|_needles)$|^cap_.*|bloodbell|clotbloom|eyestalk|ghostroot|'
                   r'glow_caps|gravecap|moonlime|hang_moss|duskleaf|mistleaf|plumleaf|wisp_lily|wisp_reed|spire_thorn')
BIG = re.compile(r'.*(bed|throne|piano|harpsichord|organ|chandelier|cannon|fountain|confessional|wardrobe|statue|clock|orrery|sarcophagus|'
                 r'coffin|well|tent|hearth|fireplace|monolith|gramophone|angel|gargoyle|bench|forge|anvil|table|desk|bookcase|library).*')
SMALL = re.compile(r'.*(candle|votives|skull|bone|chalice|torch|lantern|lamp|sign|pendant|sconce|rug|carpet|runner|valance|curtain|'
                   r'bedroll|sack|crate|barrel|cap|urn|splinter|stake|pike).*')


def unsold(item):
    for pattern, why in UNSOLD:
        if re.fullmatch(pattern, item):
            return why
    return None


def classify(item):
    """(group, price per unit) of a block item, or None when it is not sold."""
    if unsold(item):
        return None
    if item.endswith('_ore'):
        for metal in sorted(ORE_PRICE, key=len, reverse=True):
            if metal in item:
                return 'ores', ORE_PRICE[metal]
        return 'ores', 40
    if item in STORAGE:
        return 'ores', STORAGE[item]
    if item.endswith('_crystal_block'):
        return 'ores', CRYSTAL_BLOCKS
    if BUILD.fullmatch(item):
        if item.endswith('_log'):
            return 'build', 4
        if 'glass' in item or item.endswith('_pane'):
            return 'build', 2.5
        if re.search(r'(crest|finial|pinnacle|weathervane|capital|corbel|bracket|cross|tracery|inlay|trim|mosaic|door)$', item):
            return 'build', 6
        return 'build', 1.5
    if PLANT.fullmatch(item):
        return 'plants', 14 if item.endswith('_sapling') else 3
    if re.search(r'(banner|shingle|brazier)', item):
        return 'furniture', 30
    if BIG.fullmatch(item):
        return 'furniture', 120
    if SMALL.fullmatch(item):
        return 'furniture', 18
    return 'furniture', 45


def slot(item, slots=4):
    """Which of the turns of a rotating shelf an item belongs to (1 to slots); stable between runs."""
    return 1 + zlib.crc32(item.encode()) % slots


def style_of(item):
    for faction, styles in STYLES.items():
        for s in styles:
            if item.startswith(s + '_') or item.startswith('stripped_' + s):
                return faction
    return None


# vanilla goods: item -> price per unit
V_BUILD = {'cobblestone': 1, 'stone': 1.2, 'stone_bricks': 1.5, 'deepslate_bricks': 2, 'polished_blackstone_bricks': 2.5, 'bricks': 8,
           'sandstone': 2, 'smooth_stone': 2, 'tuff_bricks': 2, 'mud_bricks': 2, 'oak_planks': 1, 'spruce_planks': 1, 'dark_oak_planks': 1,
           'spruce_log': 4, 'dark_oak_log': 4, 'glass': 2, 'white_wool': 5, 'terracotta': 4, 'gravel': 1, 'sand': 1, 'dirt': .8}
V_BUILD_BASIC = ('cobblestone', 'stone_bricks', 'oak_planks', 'spruce_log', 'glass')
V_PLANTS = {'wheat_seeds': 1, 'beetroot_seeds': 2, 'melon_seeds': 4, 'pumpkin_seeds': 4, 'torchflower_seeds': 30, 'pitcher_pod': 30,
            'oak_sapling': 8, 'spruce_sapling': 8, 'birch_sapling': 8, 'jungle_sapling': 12, 'acacia_sapling': 12, 'dark_oak_sapling': 12,
            'cherry_sapling': 16, 'mangrove_propagule': 12, 'pale_oak_sapling': 16, 'sugar_cane': 4, 'bamboo': 2, 'cactus': 4,
            'cocoa_beans': 5, 'nether_wart': 14, 'kelp': 2, 'bone_meal': 3}
V_PLANTS_BASIC = ('wheat_seeds', 'oak_sapling', 'bone_meal')
V_ORES = {'raw_iron': 30, 'raw_copper': 12, 'raw_gold': 50, 'redstone': 8, 'lapis_lazuli': 8, 'quartz': 8, 'amethyst_shard': 8,
          'netherite_scrap': 420, 'coal_ore': 10, 'iron_ore': 36, 'copper_ore': 16, 'gold_ore': 56, 'diamond_ore': 170, 'emerald_ore': 50,
          'redstone_ore': 18, 'lapis_ore': 18}

GEAR_PRICE = {'sword': 1.2, 'pickaxe': 1.4, 'axe': 1.3, 'shovel': .8, 'hoe': .8, 'helmet': 1, 'chestplate': 1.6, 'leggings': 1.4,
              'boots': .8}
