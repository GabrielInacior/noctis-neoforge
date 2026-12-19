"""Role table for the Minecraft comparative (tools/compare.py): which vanilla texture is the counterpart of each Noctis block face and item icon.

A role is  (label, regex on OUR name, regex on the vanilla pool, [reference ids shown on the sheet])  and the first role whose regex matches our
name wins, so put narrow roles first.  The vanilla POOL (every vanilla face or sprite matching the pool regex) gives the distribution the metrics are
judged against (p10 to p90); the REFERENCES are the hand picked counterparts drawn next to ours on the sheet (the one whose mean colour is nearest
to ours is chosen, so a dark brick is shown against nether bricks and a pale one against stone bricks).

To extend: add a role above the catch-all at the end of BLOCKS or ITEMS, run `python tools/compare.py`, read docs/COMPARE_REPORT.md.
Vanilla textures are read from the Minecraft client jar for measurement and display only.
"""

WOOD_V = r"(oak|spruce|birch|jungle|acacia|dark_oak|mangrove|cherry|bamboo|crimson|warped|pale_oak)"
WOOD_O = r"(ghostwood|mournwood|glasswillow|bonewood|cinderwood|dunecypress|frostpine|thornwood|rimewood|sable)"

# ---------------------------------------------------------------------------------------------------------------------------------- blocks
BLOCKS = [
    # Round five (19/12/2026): the 13 grand chandelier textures are UV atlases (several model parts packed on one sheet, half of it empty), not block faces;
    # measured against a block they only produced noise.  They are not measured (NA), not counted as PASS.
    ("model atlas (not measured)", r"_grand_chandelier$", None, []),
    ("planks", r"_planks$|_hall_wood$", rf"^{WOOD_V}_planks$", ["oak_planks", "spruce_planks", "dark_oak_planks", "birch_planks", "crimson_planks"]),
    ("stripped logs", r"^stripped_.*_log(_top)?$", rf"^stripped_{WOOD_V}_(log|stem)(_top)?$", ["stripped_oak_log", "stripped_spruce_log", "stripped_dark_oak_log", "stripped_oak_log_top"]),
    ("log ends", r"_log_top$", rf"^{WOOD_V}_(log|stem)_top$", ["oak_log_top", "spruce_log_top", "dark_oak_log_top", "birch_log_top"]),
    ("log sides", r"_log$", rf"^{WOOD_V}_(log|stem)$", ["oak_log", "spruce_log", "dark_oak_log", "birch_log"]),
    ("doors", r"_door_(top|bottom)$", rf"^{WOOD_V}_door_(top|bottom)$", ["oak_door_bottom", "spruce_door_bottom", "dark_oak_door_bottom"]),
    ("trapdoors", r"_trapdoor$", rf"^{WOOD_V}_trapdoor$", ["oak_trapdoor", "spruce_trapdoor", "dark_oak_trapdoor"]),
    ("leaves", r"_leaves$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|mangrove|cherry|pale_oak|azalea|flowering_azalea)_leaves$", ["oak_leaves", "spruce_leaves", "azalea_leaves", "cherry_leaves"]),
    ("saplings, crops, plants", r"sapling|_crop_stage|flower|orchid|bloom|lily|reed|tuft|bramble|_vine$|_thorn$|kelp|rose|petal|wisp_|silverbloom|spire_thorn|mushroom|shroom|moss_carpet|_weed",
     r"^(oak_sapling|spruce_sapling|birch_sapling|cherry_sapling|dark_oak_sapling|azalea_side|poppy|dandelion|blue_orchid|allium|azure_bluet|cornflower|lily_of_the_valley|fern|short_grass|tall_grass_bottom|"
     r"wheat_stage[0-7]|carrots_stage[0-3]|potatoes_stage[0-3]|beetroots_stage[0-3]|sweet_berry_bush_stage[0-3]|vine|sugar_cane|red_mushroom|brown_mushroom|dead_bush|nether_sprouts|crimson_roots|warped_roots|glow_lichen|pink_petals|torchflower|pitcher_crop_bottom_stage_4|big_dripleaf_top|small_dripleaf_top|lily_pad|kelp|sea_pickle)$",
     ["oak_sapling", "poppy", "wheat_stage7", "fern", "sweet_berry_bush_stage3"]),
    ("ores", r"_ore$", r"^[a-z_]*_ore$", ["iron_ore", "deepslate_iron_ore", "gold_ore", "diamond_ore", "redstone_ore"]),
    ("cloth and rugs", r"cloth|carpet|(^|_)rug(_|$)|silk|canvas|awning|(^|_)tent(_|$)|fringe|(^|_)rope(_|$)|parchment|velvet|banner|binding|_curtain|salon_.*(sign|books|awning|carpet|rug)|hall_", r"^([a-z_]+_wool|[a-z_]+_carpet|white_wool|moss_carpet|bookshelf|hay_block_side)$",
     ["red_wool", "white_wool", "brown_wool", "gray_wool", "black_wool"]),
    ("lantern glass (glowing)", r"_lantern_glass$|^salon_.*_glass$", r"^(glowstone|sea_lantern|shroomlight|redstone_lamp_on|jack_o_lantern|ochre_froglight_(side|top)|verdant_froglight_(side|top)|pearlescent_froglight_(side|top)|magma|lantern|soul_lantern|beacon|respawn_anchor_top_on)$", ["glowstone", "sea_lantern", "shroomlight", "redstone_lamp_on", "ochre_froglight_side"]),
    ("glass and panes", r"glass|^mirror_glass|vanity_mirror|salon_mirror", r"^(glass|tinted_glass|[a-z_]+_stained_glass|glass_pane_top|[a-z_]+_stained_glass_pane_top|frosted_ice_0)$", ["glass", "tinted_glass", "red_stained_glass", "glass_pane_top"]),
    ("lamps and glowing blocks", r"lamp|lantern|candle|fungus|bulb|glow|brazier|torch|_fire$|court_fire|spiritwisp|pustule|beacon|warding|campfire|salt_lantern|ember",
     r"^(glowstone|sea_lantern|shroomlight|redstone_lamp_on|redstone_lamp|jack_o_lantern|magma|ochre_froglight_(side|top)|verdant_froglight_(side|top)|pearlescent_froglight_(side|top)|lantern|soul_lantern|candle|white_candle|red_candle|campfire_fire|soul_campfire_fire|torch|soul_torch|sculk_shrieker_top|beacon|respawn_anchor_top_on)$",
     ["glowstone", "sea_lantern", "shroomlight", "redstone_lamp_on", "ochre_froglight_side"]),
    ("crystals, quartz and gems", r"crystal|quartz|amethyst|opal|spiritstone|sunstone_block|ice_block|rime_block", r"^(amethyst_block|budding_amethyst|quartz_block_(side|top|bottom)|quartz_pillar|chiseled_quartz_block|smooth_quartz|diamond_block|emerald_block|lapis_block|prismarine|prismarine_bricks|dark_prismarine|calcite|sea_lantern|ice|packed_ice|blue_ice)$",
     ["amethyst_block", "quartz_block_side", "diamond_block", "ice", "calcite"]),
    ("metal and mineral blocks", r"(silver|moonsteel|vermilion|gehenite|sunstone|saltpetre|cinnabar|iolite)_block$|raw_\w+_block$|_court_metal$|decor_metal|anvil|_metal$|cauldron_(bottom|inner|side|top)",
     r"^(iron_block|gold_block|copper_block|diamond_block|netherite_block|raw_iron_block|raw_gold_block|raw_copper_block|emerald_block|lapis_block|redstone_block|coal_block|cut_copper|exposed_copper|weathered_copper|oxidized_copper|chiseled_copper)$",
     ["iron_block", "gold_block", "copper_block", "raw_iron_block", "netherite_block"]),
    ("roof shingles and trims", r"_shingle|_roof_trim", r"^(terracotta|[a-z_]+_terracotta|bricks|nether_bricks|red_nether_bricks|cut_copper|exposed_cut_copper|weathered_cut_copper|oxidized_cut_copper|dark_oak_planks|spruce_planks|stone_bricks|deepslate_tiles|mud_bricks)$",
     ["terracotta", "bricks", "cut_copper", "deepslate_tiles", "dark_oak_planks"]),
    # Round seven (owner's audit, 19/12/2026): the faction court inlays are patterned mosaic tiles, not bricks; vanilla's patterned tiles are the glazed terracottas.
    ("court inlays (mosaic tiles)", r"_court_inlay$", r"^[a-z_]+_glazed_terracotta$", ["white_glazed_terracotta", "yellow_glazed_terracotta", "light_blue_glazed_terracotta", "orange_glazed_terracotta", "cyan_glazed_terracotta", "purple_glazed_terracotta"]),
    # crypt_slab is a plain fine-grained stone with a light bevel (no brick pattern): its yardstick is plain stone, not tuff bricks.
    ("plain stone faces (slabs)", r"^crypt_slab$", r"^(stone|andesite|diorite|granite|smooth_stone|cobblestone|tuff|calcite|deepslate|cobbled_deepslate|blackstone|smooth_basalt)$", ["stone", "andesite", "smooth_stone", "deepslate", "tuff"]),
    ("bricks and ashlar", r"_bricks$|_ashlar$|crypt_stone|ossuary_wall|_tiles$|_slab$|_court_inlay", r"^(stone_bricks|mossy_stone_bricks|cracked_stone_bricks|bricks|deepslate_bricks|deepslate_tiles|nether_bricks|red_nether_bricks|mud_bricks|polished_blackstone_bricks|tuff_bricks|end_stone_bricks|prismarine_bricks|polished_deepslate|polished_andesite|smooth_stone)$",
     ["stone_bricks", "deepslate_bricks", "nether_bricks", "bricks", "polished_blackstone_bricks", "tuff_bricks"]),
    ("ice and snow", r"^(ice_|packed_sorrow|rime_snow|sorrow_ice|wailing_ice|snow)", r"^(ice|packed_ice|blue_ice|snow|powder_snow|frosted_ice_[0-3])$", ["ice", "packed_ice", "snow", "blue_ice"]),
    ("sand, soil and ground cover", r"sod|loam|turf|moss|duff|soil|dirt|gravel|sand|silt|mud|ash$|ashen_|lichen|grass|ground|clay|salt_crust|sand$|_crust",
     r"^(dirt|coarse_dirt|rooted_dirt|gravel|sand|red_sand|soul_sand|soul_soil|mud|packed_mud|clay|mycelium_(side|top)|podzol_(side|top)|grass_block_(side|top)|dirt_path_(side|top)|moss_block|farmland|suspicious_sand_0|suspicious_gravel_0|snow)$",
     ["dirt", "grass_block_side", "gravel", "sand", "soul_soil", "podzol_top"]),
    ("flesh, bone and organic", r"flesh|sinew|marrow|bone|vertebra|skull|rib_|veined|vein_|ossuary|remains|gehenite_ore", r"^(nether_wart_block|warped_wart_block|bone_block_(side|top)|sculk|sculk_catalyst_(side|top)|crimson_stem|brain_coral_block|bubble_coral_block|fire_coral_block|horn_coral_block|tube_coral_block|honeycomb_block|hay_block_(side|top)|slime_block|honey_block_(side|top)|netherrack|soul_sand)$",
     ["nether_wart_block", "bone_block_side", "sculk", "brain_coral_block", "netherrack"]),
    ("stone", r"(stone|slate|basalt|deepslate|veinrock|obsidian|gloam|rock|stalag|column|pillar|cobble|bedrock|chalk|marble|tuff|granite|spire)(_top|_side|_bottom)?$|_stone$|stone_",
     r"^(stone|cobblestone|andesite|diorite|granite|deepslate|cobbled_deepslate|tuff|smooth_basalt|basalt_(side|top)|blackstone|blackstone_top|calcite|sandstone|sandstone_top|red_sandstone|obsidian|crying_obsidian|polished_basalt_side|netherrack|end_stone|dripstone_block|mossy_cobblestone|reinforced_deepslate_side)$",
     ["stone", "deepslate", "andesite", "blackstone", "tuff", "obsidian"]),
    ("fluids", r"_still$|_blood$|^salon_water|decor_water|blood_overlay|hemomancy_blood|_flow$", r"^(water_still|water_flow|lava_still|lava_flow|water_overlay|honey_block_top|slime_block|magma)$", ["water_still", "lava_still", "lava_flow", "water_flow"]),
    ("wooden furniture", r"plank|boards|_wood$|decor_(oak|mahogany|sable|bark)|crypt_wood|coffin_[a-z]+_(side|door_hi|door_lo|lidf|lidh|trim)$|coffin_(side|end|top|bottom)|bench|pew|table|shelf|press|board|drum", rf"^({WOOD_V}_planks|crafting_table_(side|top|front)|barrel_(side|top)|bookshelf|chiseled_bookshelf_top|loom_(side|front)|lectern_(side|front)|fletching_table_(side|front)|cartography_table_(side[1-3]|top)|jukebox_(side|top)|note_block|composter_side)$", ["oak_planks", "crafting_table_side", "barrel_side", "bookshelf", "dark_oak_planks"]),
    ("metal decor", r"decor_(iron|gold|brass|bronze|steel|silver|blackiron|chain)|crypt_(iron|gold|spikes|pipe)|gore_iron|gilded|chandelier$|_chain|^gate|bars|spike", r"^(iron_block|gold_block|copper_block|cut_copper|chain|iron_bars|iron_trapdoor|anvil|anvil_top|cauldron_inner|hopper_outside|lantern|copper_grate|chiseled_copper|waxed_copper)$", ["iron_block", "gold_block", "copper_block", "iron_bars", "cut_copper"]),
    ("soft decor (fur, hide, lining)", r"lining|pillow|hide|fur_|_fur|fur$|decor_(teal|violet|wax|antler)|coffin_[a-z]+_pillow|spoils", r"^([a-z_]+_wool|[a-z_]+_carpet|hay_block_side|honeycomb_block|sponge|wet_sponge)$", ["red_wool", "brown_wool", "white_wool", "hay_block_side"]),
    ("furniture, signs and decor", r".", r"^(bookshelf|chiseled_bookshelf_[a-z_]+|crafting_table_(front|side|top)|lectern_(front|side|top|base)|loom_(front|side|top|bottom)|barrel_(side|top)|fletching_table_(front|side|top)|cartography_table_(side[1-3]|top)|smithing_table_(front|side|top)|jukebox_(side|top)|composter_(side|top)|blast_furnace_(front|side|top)|smoker_(front|side|top)|furnace_(front|side|top)|cauldron_(side|top)|grindstone_(side|round)|enchanting_table_(side|top)|brewing_stand|stonecutter_(side|top)|note_block|target_side|tnt_side|bee_nest_(side|front)|beehive_(side|front)|decorated_pot_side|vault_side_off|trial_spawner_side_inactive|crafter_(side|top|front)|copper_grate)$",
     ["bookshelf", "crafting_table_front", "lectern_front", "barrel_side", "smithing_table_front", "loom_front"]),
]

# ---------------------------------------------------------------------------------------------------------------------------------- items
HOES_AXES = r"^(wooden|stone|iron|golden|diamond|netherite|copper)_(hoe|axe)$"
AXES = r"^(wooden|stone|iron|golden|diamond|netherite|copper)_axe$|^mace$"
SPEARS = r"^(wooden|stone|iron|golden|diamond|netherite|copper)_spear$|^trident$"
RODS = r"^(stick|blaze_rod|breeze_rod|end_rod|fishing_rod|carrot_on_a_stick|warped_fungus_on_a_stick|bone|trident|(wooden|stone|iron|golden|diamond|netherite|copper)_spear)$"
# round seven: a bow's honest yardstick is the bow and the crossbow (nine sprites), not sixty tools; the same for guns (held, not edged)
BOWS = r"^(bow(_pulling_[0-2])?|crossbow_(standby|pulling_[0-2]|arrow|firework))$"
GUNS = r"^(crossbow_(standby|pulling_[0-2])|flint_and_steel|spyglass|mace|brush|shears|trident|fishing_rod|bow)$"
TOOLS = r"_(sword|axe|pickaxe|shovel|hoe|spear)$|^(bow(_pulling_[0-2])?|crossbow_(standby|pulling_[0-2])|trident|mace|fishing_rod|shears|flint_and_steel|brush|spyglass|blaze_rod|breeze_rod|stick|carrot_on_a_stick|warped_fungus_on_a_stick|lightning_rod|end_rod)$"
SW = r"^(wooden|stone|iron|golden|diamond|netherite|copper)_"
ARM = r"^(leather|chainmail|iron|golden|diamond|netherite|copper|turtle)_"
ITEMS = [
    ("sockets (no vanilla analogue)", r"^socket_|^held$", None, []),
    ("sword lines (65 blades)", r"_blade$|^silver_brand$|^grave_greatsword$|^twin_kukris$", TOOLS, ["iron_sword", "diamond_sword", "golden_sword", "stone_sword"]),
    ("helmets", r"_helmet$", ARM + r"(helmet|chestplate|leggings|boots)$", ["iron_helmet", "chainmail_helmet", "golden_helmet", "diamond_helmet"]),
    ("chestplates", r"_chestplate$", ARM + r"(helmet|chestplate|leggings|boots)$", ["iron_chestplate", "chainmail_chestplate", "golden_chestplate", "diamond_chestplate"]),
    ("leggings", r"_leggings$", ARM + r"(helmet|chestplate|leggings|boots)$", ["iron_leggings", "chainmail_leggings", "golden_leggings", "diamond_leggings"]),
    ("boots", r"_boots$", ARM + r"(helmet|chestplate|leggings|boots)$", ["iron_boots", "chainmail_boots", "golden_boots", "diamond_boots"]),
    ("scythes and sickles", r"scythe|reaper|sickle|^last_night$", HOES_AXES, ["iron_hoe", "diamond_hoe", "netherite_hoe", "golden_hoe", "stone_hoe"]),
    ("axes and cleavers", r"skullsplitter|ripper_cleaver", AXES, ["iron_axe", "diamond_axe", "netherite_axe", "stone_axe"]),
    ("polearms", r"glaive|sunlance", SPEARS, ["iron_spear", "stone_spear", "golden_spear", "trident", "diamond_spear"]),
    ("staves", r"_staff$", RODS, ["blaze_rod", "breeze_rod", "stick", "end_rod", "fishing_rod"]),
    ("crossbows", r"crossbow|arbalest", BOWS, ["crossbow_standby", "crossbow_pulling_1", "crossbow_pulling_2", "crossbow_arrow", "crossbow_firework"]),
    ("bows", r"bow(_pulling_\d)?$|recurve|longbow", BOWS, ["bow", "bow_pulling_1", "bow_pulling_2", "crossbow_standby"]),
    ("firearms", r"pistol|revolver|blunderbuss|double_barrel|handcannon|dragonmouth|flintlock", GUNS, ["crossbow_standby", "flint_and_steel", "spyglass", "mace", "brush"]),
    ("ammunition and bombs", r"arrow|_shot$|firework|dust_bomb", r"^(arrow|spectral_arrow|tipped_arrow_(base|head)|firework_rocket|firework_star|fire_charge|snowball|wind_charge|gunpowder)$", ["arrow", "spectral_arrow", "firework_rocket", "fire_charge"]),
    ("scrolls and papers", r"scroll|^oath_", r"^(paper|map|filled_map|name_tag|writable_book|written_book|firework_star|bordure_indented_banner_pattern|flower_banner_pattern|skull_banner_pattern|creeper_banner_pattern|mojang_banner_pattern|globe_banner_pattern|piglin_banner_pattern|flow_banner_pattern|guster_banner_pattern|field_masoned_banner_pattern)$", ["paper", "map", "filled_map", "skull_banner_pattern", "written_book"]),
    ("books and tomes", r"grimorio|tome|codex|^last_night$", r"^(book|enchanted_book|writable_book|written_book|knowledge_book)$", ["book", "enchanted_book", "written_book", "knowledge_book", "writable_book"]),
    ("spawn eggs", r"_spawn_egg$", r"_spawn_egg$", ["zombie_spawn_egg", "skeleton_spawn_egg", "wolf_spawn_egg", "bat_spawn_egg"]),
    # round eight: the runes are two kinds of object. Cut stones (a drop, a flame, a gem, a leaf, a tooth) are measured against vanilla's small gems; flat tablets
    # (a shield, an arch, a castle, a house, a cog, a hexagon) against the pottery sherds and smithing templates, which are carved flat tablets too.
    ("runes (cut stones)", r"^rune_(vitae|ember|sanguis|venom|stag|aurora|hoarfrost|lunar|leech|gale|feather|thorn|fang)(_cracked|_flawless|_radiant)?$", r"^(amethyst_shard|echo_shard|emerald|diamond|lapis_lazuli|quartz|prismarine_shard|prismarine_crystals|ghast_tear|heart_of_the_sea|ender_eye|nautilus_shell|disc_fragment_5)$", ["amethyst_shard", "echo_shard", "emerald", "diamond", "lapis_lazuli", "prismarine_shard"]),
    ("runes (tablets)", r"^rune_|^blank_rune$", r"_pottery_sherd$|_smithing_template$|^(disc_fragment_5|firework_star)$", ["angler_pottery_sherd", "brewer_pottery_sherd", "skull_pottery_sherd", "netherite_upgrade_smithing_template"]),
    ("upgrade templates", r"_upgrade_template$", r"_smithing_template$", ["netherite_upgrade_smithing_template", "armor_trim_smithing_template"]),
    ("buckets", r"bucket$", r"^([a-z_]+_)?bucket$", ["water_bucket", "lava_bucket", "milk_bucket", "powder_snow_bucket"]),
    # round seven: vanilla's potion, splash, lingering and empty bottle are glass outlines (their liquid is a tint layer added in game), so they are no yardstick for a filled vial; the filled bottles and the stews are.
    ("potions, oils and brews", r"vial|decoction|draught|flask|oil$|tincture|salve|elixir|ichor|vintage|rosewater|ink|^samum$", r"^(experience_bottle|honey_bottle|ominous_bottle|dragon_breath|beetroot_soup|mushroom_stew|rabbit_stew|suspicious_stew|ink_sac|glow_ink_sac)$", ["experience_bottle", "honey_bottle", "ominous_bottle", "dragon_breath", "mushroom_stew"]),
    ("herbs, seeds and plants", r"rose_oath|petal|seeds|garlic$|garlic_braid|mandrake|moonpetal|nightshade|wolfsbane$|^wolfsbane|sachet|herb", r"^(carrot|beetroot|wheat|wheat_seeds|pink_petals|feather|sweet_berries|glow_berries|melon_seeds|pumpkin_seeds|beetroot_seeds|torchflower_seeds|pitcher_pod|nether_wart|sugar|apple|poisonous_potato|bone_meal|spider_eye|fermented_spider_eye|rabbit_foot|glow_ink_sac)$", ["carrot", "beetroot", "wheat_seeds", "sweet_berries", "nether_wart"]),
    ("ingots, nuggets and raw metal", r"ingot|nugget|^raw_|^moonsteel$|silver_dust|^grave_dust|^moon_dust|^saltpetre|^veil_silver$|^mirror_silver$", r"^(iron_ingot|gold_ingot|copper_ingot|netherite_ingot|iron_nugget|gold_nugget|copper_nugget|raw_iron|raw_gold|raw_copper|netherite_scrap|coal|charcoal|redstone|glowstone_dust|gunpowder|sugar|blaze_powder|bone_meal|brick|nether_brick|resin_clump|clay_ball)$", ["iron_ingot", "gold_ingot", "copper_ingot", "raw_iron", "netherite_scrap", "gold_nugget"]),
    ("gems and crystals", r"^(?!iolite_ring|cinder_opal_band|moon_tooth_brooch|umbral_quartz_clasp|veilglass_lens|ashen_halo).*(bloodstone|cinnabar|iolite|hemolite|royal_garnet|sunstone|umbral_quartz|spiritstone|eclipse_shard|nyx_tear|cinder_opal|spirit_quartz|spirit_pearl|rootstone|ember_core|primordial_core|void_eye|hollow_eye|dancing_star|veilglass|ectoplasm|cursed_bone|vampire_fang|moonclaw|moon_tooth|seraph_feather|ashen_halo|cinder_heart|_heart$)",
     r"^(diamond|emerald|amethyst_shard|lapis_lazuli|echo_shard|quartz|prismarine_shard|prismarine_crystals|nether_star|ender_pearl|ender_eye|heart_of_the_sea|nautilus_shell|ghast_tear|blaze_rod|slime_ball|magma_cream|phantom_membrane|dragon_breath|glow_ink_sac|nether_wart)$",
     ["diamond", "emerald", "amethyst_shard", "echo_shard", "lapis_lazuli", "ghast_tear"]),
    ("block items (doors, altars, chandeliers)", r"_door$|grand_chandelier|oath_altar|blood_cauldron|weapon_rack", r"^(oak_door|spruce_door|iron_door|bell|lantern|soul_lantern|campfire|candle|flower_pot|painting|item_frame|glow_item_frame|armor_stand|cauldron|brewing_stand|bed|red_bed|oak_sign|oak_hanging_sign|hopper|repeater|comparator|jukebox|chain)$", ["oak_door", "lantern", "campfire", "brewing_stand", "cauldron", "bell"]),
    ("rings and bands", r"ring$|_band$|signet|^zealots_seal$|^zealot_sigil$", r"^(gold_nugget|copper_nugget|iron_nugget|gold_ingot|copper_ingot|iron_chain|copper_chain|heart_of_the_sea|ender_eye|clock_00|clock_12|compass_00|recovery_compass_00|bell|nether_star)$", ["gold_nugget", "copper_nugget", "iron_nugget", "iron_chain", "gold_ingot", "heart_of_the_sea"]),
    ("keys", r"key$", r"^(trial_key|ominous_trial_key|name_tag|lead|shears|brush|bell)$", ["trial_key", "ominous_trial_key", "name_tag", "lead"]),
    ("crowns, belts and torcs", r"crown|diadem|torc|girdle|sash|cincture|belt|^ashen_halo$", r"^(lead|saddle|iron_chain|copper_chain|golden_helmet|leather_helmet|chainmail_helmet|turtle_helmet|iron_helmet|elytra|bundle|string|leather)$", ["golden_helmet", "leather_helmet", "iron_chain", "lead", "saddle"]),
    ("totems, fetishes and wards", r"fetish|totem|bone_ward|pelt|hall_return_stone", r"^(totem_of_undying|goat_horn|bone|rabbit_foot|feather|armadillo_scute|turtle_scute|phantom_membrane|shulker_shell|rabbit_hide|leather|bone_meal|spider_eye|fermented_spider_eye|ghast_tear)$", ["totem_of_undying", "goat_horn", "bone", "rabbit_foot", "armadillo_scute", "turtle_scute"]),
    ("vessels, lanterns and mirrors", r"chalice|lantern$|reliquary|satchel|espelho|mirror|lens|^calice$|vesper_chalice", r"^(lantern|soul_lantern|copper_lantern|bell|spyglass|bundle|flower_pot|glass_bottle|bucket|brewing_stand|cauldron|campfire|goat_horn|honey_bottle|ominous_bottle|candle|end_crystal)$", ["lantern", "soul_lantern", "bell", "spyglass", "glass_bottle", "bundle"]),
    ("pendants, charms and brooches", r"^calice$|^medalha$|^presa$|^ember_pact$|^oath_|sigil|pendant|amulet|brooch|rosary|seal|charm|locket|clasp|_pin$|badge|token|stone$|shield|dawn_sun|moon$|^vesper_|^frost_moon|pearl|eye|moon_tooth", r"^(clock_00|clock_20|compass_00|recovery_compass_00|heart_of_the_sea|nautilus_shell|ender_eye|bell|name_tag|totem_of_undying|goat_horn|nether_star|echo_shard|amethyst_shard|ghast_tear|lead|firework_star|prismarine_crystals|disc_fragment_5)$", ["clock_00", "compass_00", "heart_of_the_sea", "nautilus_shell", "bell", "totem_of_undying", "ender_eye"]),
    ("other items", r".", r"^[a-z_0-9]+$", ["stick", "bone", "feather", "string", "leather"]),
]
