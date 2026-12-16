# Ores and the gear ladder • Noctis 0.3

> **Progression pass (16/12/2026).** Two generated reports live at the end of this page: the obtainability audit (`python tools/progression_audit.py --report`) and the pacing model (`python tools/pacing_sim.py --report`). Constants changed by the pass are recorded in [BALANCE.md](BALANCE.md). Status: **implemented and checked by script**; the feel of the fights and the climb still needs an in-game pass (see [TESTING](TESTING.md)).

Status legend: **implemented** (code and data exist, `compileJava` and `tools/check.py` pass), **pending** (not yet seen in game).
Everything on this page is implemented and pending an in-game check (see [TESTING](TESTING.md)).
Gallery: [ores-0.3.png](gallery/ores-0.3.png).

## The ladder

Every pact set (12 bloodlines × helmet, chestplate, leggings, boots, blade) climbs five tiers.
Only the first is crafted. Each later step is a smithing-table upgrade: template + previous piece + one material.
The smithing table copies every component of the base item. Runes (`noctis:runes`), enchantments, names and damage survive the upgrade. The socket count rises with the tier (1, 1, 2, 2, 3).

| Tier | How | Template | Material | Where it comes from |
|---|---|---|---|---|
| Initiate | Crafting table (unchanged): iron piece + clan mineral (+ bloodline reagent) | none | Bloodstone, Moonsteel or Sunstone | Overworld ores |
| Adept | Smithing | Pact Upgrade Template | the pact's mineral: Bloodstone (vampires), Moonsteel (werewolves), Sunstone (hunters) | Overworld ores |
| Ascendant | Smithing | Ascendant Upgrade Template | Vermilion Ingot = 4 Cinnabar + 1 Gold Ingot | Nether cinnabar |
| Exalted | Smithing | Exalted Upgrade Template | Gehenite Ingot (smelt Raw Gehenite, or the old alloy: garnet + veil silver + opal + netherite scrap + ichor → 2) | Gehena |
| Eternal | Smithing | Eternal Upgrade Template | Primordial Core | Hollow Seraph, Gehena traders |

A full set and blade costs five templates and five materials per step. Templates duplicate the way netherite templates do, so the first one is the only hard find:

| Template | First one | Duplicate (gives 2) |
|---|---|---|
| Pact | Crafted from scratch: 7 pact minerals + diamond + cobbled deepslate (`MDM / MCM / MMM`). 40% in every Overworld and Limiar clan chest. Trials (Gorged One, Fenrath, Kael) drop 2. | template + 3 pact minerals + cobbled deepslate (`.M. / MTM / .C.`) |
| Ascendant | 50% in Vharn's Citadel, the Vesper Blood Shrine, Hunter's Last Stand and bastion treasure chests; 12% in other bastion chests and Nether fortresses. Elders and Overworld Sovereigns drop 1, Vharn drops 2. | template + 7 cinnabar + blackstone |
| Exalted | 45% in Gehena chests (Thorn Court, Ivory Keep, Cinder Palace, Ashen Warren, Penitent Monastery, Sunken Cathedral, Seraph Gate); 25% in the Nyx Sanctum, Void Observatory and End city treasure. Nyx drops 1, the Gehena kings 2. | template + 7 Gehena gems (`#noctis:gehena_gems`) + abyssal slate |
| Eternal | The Hollow Seraph drops 2; 15% in the Seraph Gate. | template + 7 eclipse shards + gehenite ingot |

The old shapeless tier upgrades (240 recipes) are gone. Armory weapons and signature weapons keep their crafting recipes.

## Ores

All ores drop like vanilla: silk touch keeps the block, fortune multiplies the drop (`minecraft:ore_drops`). Gem ores give experience when mined; metal ores give it when smelted. Every ore and raw item smelts and blasts.

### Overworld (NeoForge biome modifiers in `data/noctis/neoforge/biome_modifier/ore_*.json`)

| Ore (stone / deepslate) | Drop | Placement | Tool |
|---|---|---|---|
| Silver | Raw Silver → Silver Ingot | every Overworld biome: 8 veins of 9 per chunk, trapezoid −56..56 | stone |
| Bloodstone | Bloodstone (gem) | dark forest, pale garden, swamps, mangroves, deep dark: 10 veins of 7, uniform −24..72; everywhere else 4 veins of 5, trapezoid −64..16 (deep caves) | iron |
| Moonsteel | Raw Moonsteel → Moonsteel | taiga, mountains, snowy plains, ice spikes, windswept hills: 12 veins of 9, trapezoid −16..192 (mountain cliffs); elsewhere 4 of 5 deep | stone |
| Sunstone | Sunstone (gem) | plains, sunflower plains, meadow, savannas, badlands, desert: 10 veins of 7, uniform 0..80; elsewhere 4 of 5 deep | iron |

Gems discard 20–50% of their cells when exposed to air, like diamonds. The Limiar keeps its own three features (they now place the deepslate twins too).
Silver uses: Silver Shot (2 silver nuggets + gunpowder → 8), Silver Brand (iron sword + 2 silver ingots), beacons, storage.

### Nether

| Ore | Drop | Placement | Tool |
|---|---|---|---|
| Cinnabar (netherrack) and Blackstone Cinnabar | 1–2 Cinnabar | every Nether biome: 12 veins of 8, 10 above bedrock to 10 below the roof; basalt deltas and soul sand valleys add 16 veins of 6 | stone |

### Gehena (`tools/gehena_world.py`, Noctis blocks only)

| Ore | Host rock | Biomes | Placement | Drop |
|---|---|---|---|---|
| Gehenite | abyssal slate | every biome with abyssal slate underneath (not the three all-cave biomes) | 5 veins of 4, trapezoid −64..8, 50% discarded on air | Raw Gehenite → Gehenite Ingot |
| Iolite (new, Ashen Pack) | rimeslate | Glacier of Sorrow | 12 veins of 6, 0..160 | Iolite |
| Saltpetre (new, Penitent Order) | saltstone | Salt of Ashes | 14 veins of 9, 0..160 | 2–4 Saltpetre (2 + coal → 3 gunpowder) |
| Royal Garnet, Veil Silver, Cinder Opal (0.3 house gems) | redrawn on abyssal slate | as before (the house of each biome) | 16 veins of 7, now −60..16 so they sit in the slate | the gem, now with fortune |
| Hemolite, Umbral Quartz | unchanged (`tools/flora.py`) | | | |

`#noctis:gehena_gems` (garnet, veil silver, opal, iolite, saltpetre, hemolite, umbral quartz) feeds the Exalted template duplication, so every Gehena region is worth mining.

## Contracts

- Java: `br.noctis.Ores` registers 10 ore blocks, 8 storage blocks, 10 materials and 4 `SmithingTemplateItem`s, and adds template drops to bosses with a `LivingDropsEvent` listener (no edits to Dread or Sovereigns). Ids are new; no 0.3 id changed.
- Data: `tools/ores.py` writes art, models, loot, tags (`c:` conventional tags included), recipes in `recipe/smithing/` and `recipe/smelting/`, Overworld and Nether features, and template loot as NeoForge global loot modifiers (`data/noctis/loot_modifiers/*_template_*.json`), which add a roll to chest tables without editing them.
- `tools/arsenal.py` no longer writes the tier upgrades. `tools/check.py` and `tools/recipe_index.py` understand smithing and cooking recipes.

<!-- AUDIT:BEGIN (generated by tools/progression_audit.py --report) -->

### Obtainability audit (generated by `tools/progression_audit.py --report`)

The audit reads 1393 recipes, 32 alchemy-station recipes, the loot tables of every chest and block, the creature drop table (`Spoils`), the boss, rite, trade, contract, estate and farming rules of the Java sources and the world generation (ores, plants, structures), then computes a fixpoint from an empty survival start. A source is only usable once all its inputs are reachable. Each item keeps its cheapest source and the gates that source needs (boss, level, dimension, structure, standing).

| Result | Count |
|---|---|
| Items defined (`assets/noctis/items`) | 1674 |
| Reachable in survival | 1568 |
| **Unreachable** | **0** |
| Creative-only on purpose (spawn eggs, oath altars, Ascension Sigil, hall return stone) | 106 |
| Reachable only by opening a random chest | 0 |
| Recipe cycles (all benign: storage block pairs, seed and crop loops, the blood loop) | 23 |

#### Stage table

Stages follow the Blood Level gates of `Noctis.java`. "New items" counts the items whose guaranteed route (no chest luck) first opens in that stage.

| Stage | Blood Level | Dimension | Gear tier worn | Gates | New items |
|---|---|---|---|---|---|
| Stage 1 - first night in the Overworld | 1+ | Overworld (Threshold, Hall) | Initiate (wall 1) | none: the first relic and the first night | 761 |
| Stage 2 - first oath and first rites | 2+ | Overworld, Threshold | Adept (wall 6) | Blood Level 2 oath at the altar, Blood Level 6 Trials, Blood Level 8 Stage II | 192 |
| Stage 3 - mid Overworld gear and the Nether | 18+ | Overworld, Nether | Ascendant (wall 18) | Blood Level 18 elders, Blood Level 28 Sovereigns of the Threshold (Stage III) | 129 |
| Stage 4 - the End and elite gear | 40+ | Nether, End | Exalted (wall 40) | Blood Level 40 Vharn (Rite of Cinders), Blood Level 50 Nyx (Rite of the Void) | 77 |
| Stage 5 - Gehena entry through the Crimson Gate | 55+ | Gehena | Exalted + Gehenite weapons (wall 55) | Blood Level 55 Crimson Gate (Pilgrim Key attuned by the Cinder Heart and the Void Eye) | 336 |
| Stage 6 - Gehena endgame, kings and the Seraph | 70+ | Gehena | Eternal (wall 70); Last Night and the primordial weapons (wall 70) | Blood Level 70 kings of Gehena, Blood Level 90 Hollow Seraph (Rite of Ascension) | 73 |

Items counted in Stage 1 are mostly decoration, blocks, crops, Initiate gear and the first tools. Stage 5 holds the Gehena blocks and plants (the dimension is the gate).

#### Key items by stage (guaranteed route, chest luck ignored)

| Stage | Item | First reachable by |
|---|---|---|
| 1 | `grimorio` | recipe/grimorio.json |
| 1 | `blood_vial` | feral_vampire 35% (Overworld) |
| 1 | `ichor` | Blood Press (redstone) / Blood Basin pulse |
| 1 | `bloodstone` | mine bloodstone_ore (overworld worldgen (ore_bloodstone)) |
| 1 | `moonsteel` | wild_werewolf 20% (Overworld) |
| 1 | `sunstone` | mine deepslate_sunstone_ore (overworld worldgen (ore_sunstone)) |
| 1 | `silver_ingot` | recipe/smelting/silver_ingot_from_blasting_deepslate_silver_ore.json |
| 1 | `initiate_vesper_helmet` | recipe/initiate_vesper_helmet.json |
| 1 | `initiate_frost_blade` | recipe/initiate_frost_blade.json |
| 1 | `initiate_dawn_chestplate` | recipe/initiate_dawn_chestplate.json |
| 1 | `blank_rune` | grave_knight 12% (Overworld) |
| 1 | `pilgrim_key` | recipe/pilgrim_key.json |
| 1 | `blood_press` | mine blood_press (structure fang_hold) |
| 1 | `blood_basin` | mine blood_basin (structure blood_citadel) |
| 2 | `pact_upgrade_template` | Trial: Gorged One; gates: Blood Level 6 Trial: Gorged One |
| 2 | `vesper_helmet` | Trial: Gorged One; gates: Blood Level 6 Trial: Gorged One |
| 2 | `frost_blade` | recipe/smithing/frost_blade.json; gates: Blood Level 6 Trial: Gorged One |
| 2 | `dawn_chestplate` | Trial: Kael; gates: Blood Level 6 Trial: Kael |
| 2 | `sanguine_scythe` | recipe/armory/sanguine_scythe.json |
| 2 | `bone_recurve` | recipe/armory/bone_recurve.json |
| 2 | `pepperbox_revolver` | Trial: Gorged One weapon drop; gates: Blood Level 6 Trial: Gorged One |
| 2 | `grave_charm` | recipe/grave_charm.json |
| 2 | `rune_aegis` | recipe/rune_aegis.json |
| 2 | `elixir` | recipe/elixir.json |
| 3 | `ascendant_upgrade_template` | Elder: Bjarnulf (Bjornheim lair); gates: Bjornheim mead hall lair |
| 3 | `ascendant_vesper_helmet` | recipe/smithing/ascendant_vesper_helmet.json; gates: Bjornheim mead hall lair, Blood Level 6 Trial: Gorged One |
| 3 | `ascendant_frost_blade` | Elder: Bjarnulf (Bjornheim lair); gates: Bjornheim mead hall lair |
| 3 | `ascendant_dawn_chestplate` | recipe/smithing/ascendant_dawn_chestplate.json; gates: Bjornheim mead hall lair, Blood Level 6 Trial: Kael |
| 3 | `elder_heart` | Elder: Bjarnulf (Bjornheim lair); gates: Bjornheim mead hall lair |
| 3 | `vermilion_ingot` | recipe/vermilion_ingot.json |
| 3 | `vesper_heart` | noble; gates: Blood Level 1, Faction trade tier 2 (standing 25) |
| 3 | `fang_crown` | noble; gates: Blood Level 1, Faction trade tier 2 (standing 25) |
| 3 | `dawn_sigil` | noble; gates: Blood Level 1, Faction trade tier 2 (standing 25) |
| 3 | `rune_sanguis` | recipe/rune_sanguis.json |
| 3 | `rune_lupus` | recipe/rune_lupus.json |
| 3 | `rune_sol` | recipe/rune_sol.json |
| 4 | `cinder_heart` | Vharn, Cinder Tyrant (Nether, Blood Level 40); gates: Blood Level 40 Vharn (Nether), Nether |
| 4 | `void_eye` | Nyx, Shepherd of the Void (End, Blood Level 50); gates: Blood Level 50 Nyx (End), End, Nether |
| 4 | `exalted_upgrade_template` | Nyx, Shepherd of the Void (End, Blood Level 50); gates: Blood Level 50 Nyx (End), End, Nether |
| 4 | `exalted_vesper_chestplate` | Vharn, Cinder Tyrant (Nether, Blood Level 40); gates: Blood Level 40 Vharn (Nether), Nether |
| 4 | `ember_core` | zealot_pyrebearer 35% (Overworld) |
| 4 | `ectoplasm` | wailing_spirit 55% (Overworld) |
| 4 | `ember_heart` | recipe/ember_heart.json; gates: Nether |
| 4 | `ghostlight_locket` | recipe/ghostlight_locket.json |
| 5 | `gehenite_ingot` | Elder: Bjarnulf (Bjornheim lair); gates: Bjornheim mead hall lair |
| 5 | `gehenite_block` | recipe/gehenite_block.json; gates: Bjornheim mead hall lair |
| 5 | `gehenite_reaper` | recipe/armory/gehenite_reaper.json; gates: Bjornheim mead hall lair |
| 5 | `gehenite_warbow` | recipe/armory/gehenite_warbow.json; gates: Bjornheim mead hall lair |
| 5 | `ember_pistol` | recipe/armory/ember_pistol.json; gates: Bjornheim mead hall lair, Limiar, Nether |
| 5 | `dragonmouth` | recipe/armory/dragonmouth.json; gates: Bjornheim mead hall lair, Limiar, Nether |
| 5 | `gehenite_bulwark` | recipe/armory/gehenite_bulwark.json; gates: Bjornheim mead hall lair |
| 5 | `gehenite_arbalest` | recipe/armory/gehenite_arbalest.json; gates: Bjornheim mead hall lair |
| 5 | `blood_bucket` | bucket on a blood lake; gates: Gehena blood lakes |
| 5 | `hellfire_bucket` | bucket on hellfire; gates: Gehena hellfire |
| 5 | `raw_gehenite` | mine gehenite_ore (gehena worldgen (gehena/gehenite_ore)); gates: Gehena |
| 6 | `thorn_diadem` | King of Gehena (thorn_diadem); gates: Blood Level 70 King, Gehena, Nether |
| 6 | `hollow_eye` | King of Gehena (hollow_eye); gates: Blood Level 70 King, Gehena, Nether |
| 6 | `ashen_halo` | King of Gehena (ashen_halo); gates: Blood Level 70 King, Gehena, Nether |
| 6 | `primordial_core` | Hollow Seraph (Gehena, Blood Level 90) rare drop; gates: Blood Level 90 Seraph (Gehena) |
| 6 | `eternal_upgrade_template` | Hollow Seraph (Gehena, Blood Level 90); gates: Bjornheim mead hall lair, Blood Level 90 Seraph (Gehena) |
| 6 | `eternal_vesper_blade` | Hollow Seraph (Gehena, Blood Level 90); gates: Bjornheim mead hall lair, Blood Level 90 Seraph (Gehena) |
| 6 | `last_night` | Hollow Seraph (Gehena, Blood Level 90); gates: Bjornheim mead hall lair, Blood Level 90 Seraph (Gehena) |
| 6 | `starfall_bow` | Nyx, Shepherd of the Void (End, Blood Level 50) weapon drop; gates: Blood Level 50 Nyx (End) |
| 6 | `eclipse_handcannon` | Nyx, Shepherd of the Void (End, Blood Level 50) weapon drop; gates: Blood Level 50 Nyx (End) |
| 6 | `eclipse_ward` | Nyx, Shepherd of the Void (End, Blood Level 50) weapon drop; gates: Blood Level 50 Nyx (End) |
| 6 | `seraph_feather` | Hollow Seraph (Gehena, Blood Level 90) rare drop; gates: Blood Level 90 Seraph (Gehena) |

#### Gear walls (Blood Level to wear or wield)

| Tier | Blood Level | First source |
|---|---|---|
| Initiate | 1 | crafted from iron and the pact mineral |
| Adept | 6 | Trial boss drops, smithing with the Pact Template (Trials, Blood Level 6) |
| Ascendant | 18 | elders and Sovereigns drop the Ascendant Template; Vermilion Ingot from Nether cinnabar |
| Exalted | 40 | Vharn and Nyx drop it; the Exalted Template needs a Gehenite Ingot |
| Eternal | 70 | the Hollow Seraph drops the Eternal Template and the Primordial Core |
| Armory, Gehenite tier | 55 | `dragonmouth`, `ember_pistol`, `gehenite_arbalest`, `gehenite_bulwark`, `gehenite_reaper`, `gehenite_warbow` |
| Armory, primordial tier | 70 | `eclipse_handcannon`, `eclipse_ward`, `last_night`, `starfall_bow` |

#### Sequence breaks (found earlier than the stage that matches their wall)

Random chests (structures of every stage) and trade tiers can hold gear above the wall of the structure. The Blood Level wall (`Exclusive.levelOf`) neutralises it: the piece is found early but cannot be worn or wielded until its tier opens. The chests live in generator-owned loot tables, so they are listed here and left alone.

| Source | Pieces found early |
|---|---|
| loot: chest in bjornheim_mead_hall | 50 (ascendant_bjorn_blade, ascendant_bjorn_boots, ascendant_bjorn_chestplate, ascendant_bjorn_helmet, ...) |
| loot: chest in drowned_abbey | 45 (arcanum_blade, arcanum_boots, arcanum_chestplate, arcanum_helmet, ...) |
| loot: chest in black_cathedral | 40 (ascendant_draugr_blade, ascendant_draugr_boots, ascendant_draugr_chestplate, ascendant_draugr_helmet, ...) |
| loot: chest in vesper_castle | 40 (eternal_draugr_blade, eternal_draugr_boots, eternal_draugr_chestplate, eternal_draugr_helmet, ...) |
| loot: chest in glacial_catacombs | 25 (eternal_bjorn_blade, eternal_bjorn_boots, eternal_bjorn_chestplate, eternal_bjorn_helmet, ...) |
| loot: chest in ivory_colossus | 20 (eternal_arcanum_blade, eternal_arcanum_boots, eternal_arcanum_chestplate, eternal_arcanum_helmet, ...) |
| loot: chest in dawn_bastion | 20 (exalted_arcanum_blade, exalted_arcanum_boots, exalted_arcanum_chestplate, exalted_arcanum_helmet, ...) |
| loot: chest in bone_basilica | 20 (exalted_bloodmaw_blade, exalted_bloodmaw_boots, exalted_bloodmaw_chestplate, exalted_bloodmaw_helmet, ...) |
| loot: chest in bjorn_longship | 5 (bjorn_blade, bjorn_boots, bjorn_chestplate, bjorn_helmet, ...) |
| recipe:crafting_shaped: recipe/armory/gehenite_arbalest.json | 1 (gehenite_arbalest) |
| recipe:crafting_shaped: recipe/armory/gehenite_bulwark.json | 1 (gehenite_bulwark) |
| recipe:crafting_shaped: recipe/armory/gehenite_reaper.json | 1 (gehenite_reaper) |
| recipe:crafting_shaped: recipe/armory/gehenite_warbow.json | 1 (gehenite_warbow) |
| recipe:crafting_shaped: recipe/armory/last_night.json | 1 (last_night) |

#### Dead ends

Items that are never an ingredient, an offering, a trade cost or a worn piece, and that Java never checks by name: 350, all terrain, plants, furniture and decoration dropped for building or flavour (for example `ash_sand`, `bone_pile`, the rugs and benches). No material, gear component or progression key is among them.

<details><summary>List</summary>

`abyssal_coal_ore`, `abyssal_diamond_ore`, `abyssal_gold_ore`, `abyssal_iron_ore`, `arcanum_eave_bracket`, `arcanum_ridge_end`, `arcanum_ridge_half`, `ash_fern`, `ashen_bone_table`, `ashen_bookcase`, `ashen_fur_bedroll`, `ashen_hanging_sign`, `ashen_market_stall`, `ashen_pelt_rack`, `ashen_rug_center`, `ashen_rug_corner`, `ashen_rug_edge`, `ashen_smoke_rack`, `ashen_street_lamp`, `bat_gargoyle`, `bjorn_armchair`, `bjorn_capital`, `bjorn_corbel`, `bjorn_curtain`, `bjorn_desk`, `bjorn_eave_bracket`, `bjorn_hutch`, `bjorn_pendant`, `bjorn_ridge_end`, `bjorn_ridge_half`, `bjorn_tent_ridge`, `blood_drip`, `blood_pool`, `blood_stalactite`, `blood_stalagmite`, `bloodbell`, `bloodied_altar`, `bloodmaw_eave_bracket`, `bloodmaw_ridge_end`, `bloodmaw_ridge_half`, `bone_campfire`, `bone_pile`, `bone_reed`, `bone_stalactite`, `bone_stalagmite`, `bone_throne`, `bone_totem`, `brass_candlestick`, `broken_column`, `carrion_sickle`, `chained_skeleton`, `chapel_pew`, `cinder_anvil_stand`, `cinder_bellows`, `cinder_bookcase`, `cinder_coal_bin`, `cinder_crucible`, `cinder_forge_hearth`, `cinder_hanging_sign`, `cinder_ingot_rack`, `cinder_market_stall`, `cinder_rail_lamp_stand`, `cinder_rug_center`, `cinder_rug_corner`, `cinder_rug_edge`, `cinder_sod`, `cinder_street_lamp`, `cobwebbed_shelf`, `crimson_fern`, `crimson_scythe`, `crypt_rune_floor`, `crypt_urn`, `dawn_ammunition_crates`, `dawn_armchair`, `dawn_armour_stand`, `dawn_bastion_cannon`, `dawn_bookcase`, `dawn_bunk_bed`, `dawn_capital`, `dawn_corbel`, `dawn_curtain`, `dawn_desk`, `dawn_eave_bracket`, `dawn_gunsmith_bench`, `dawn_hanging_sign`, `dawn_hutch`, `dawn_library_ladder`, `dawn_market_stall`, `dawn_notice_board`, `dawn_pendant`, `dawn_ridge_end`, `dawn_ridge_half`, `dawn_rifle_rack`, `dawn_rug_center`, `dawn_rug_corner`, `dawn_rug_edge`, `dawn_street_lamp`, `dawn_sun`, `dawn_tent_ridge`, `dawn_training_dummy`, `dawn_well`, `dining_table`, `draugr_eave_bracket`, `draugr_ridge_end`, `draugr_ridge_half`, `dune_candle`, `dune_sand`, `elixir`, `ember_coal_block`, `ember_crystal_block`, `ember_pact`, `eternal_crown`, `feverfew_tincture`, `flesh_growth`, `flesh_stalagmite`, `frost_armchair`, `frost_bookcase`, `frost_capital`, `frost_corbel`, `frost_curtain`, `frost_desk`, `frost_drying_rack`, `frost_eave_bracket`, `frost_fur_pallet`, `frost_hanging_sign`, `frost_hearth`, `frost_hide_tent`, `frost_hutch`, `frost_market_stall`, `frost_moon`, `frost_pelt_rack`, `frost_pendant`, `frost_ridge_end`, `frost_ridge_half`, `frost_rug_center`, `frost_rug_corner`, `frost_rug_edge`, `frost_rune_stone`, `frost_stew_cauldron`, `frost_street_lamp`, `frost_tent_ridge`, `frost_totem_pole`, `frost_well`, `frost_wolf_statue`, `fur_rug`, `ghost_bloom`, `ghostwood_sapling`, `ghoul_head_pike`, `gibbet_cage`, `gilded_nightstone`, `gilded_trim`, `gloam_loam`, `glow_caps`, `gothic_candelabra`, `grave_greatsword`, `grave_loam`, `grave_moss`, `gravemoss_sod`, `grotesque_statue`, `gunwarden_eave_bracket`, `gunwarden_ridge_end`, `gunwarden_ridge_half`, `heart_bloom`, `hemolite_ore`, `hemomancer_staff`, `hide_drum`, `holy_water_font`, `howl_stone`, `hunter_head_pike`, `hunting_spoils`, `ice_stalactite`, `ice_stalagmite`, `iron_crucifix`, `iron_maiden`, `library_alchemist_shelf`, `library_globe`, `library_map_table`, `library_orrery`, `library_scroll_rack`, `lilin_eave_bracket`, `lilin_ridge_end`, `lilin_ridge_half`, `log_bench`, `meat_hook`, `mirror_glass_pane`, `mirror_monolith`, `mirror_sand`, `mirror_silver_ore`, `mist_moss`, `moonclaw`, `moonhowl_eave_bracket`, `moonhowl_glaive`, `moonhowl_ridge_end`, `moonhowl_ridge_half`, `mourning_grass`, `mourning_lily`, `night_road`, `nightblade_eave_bracket`, `nightblade_ridge_end`, `nightblade_ridge_half`, `obsidian_stalactite`, `obsidian_stalagmite`, `open_sarcophagus`, `organ_pipes`, `pale_angel_statue`, `pale_arched_gravestone`, `pale_bookcase`, `pale_crystal_block`, `pale_gravel`, `pale_hanging_sign`, `pale_ivory_clock`, `pale_lantern_string`, `pale_market_stall`, `pale_ossuary_shelf`, `pale_reading_lectern`, `pale_reliquary_niche`, `pale_rug_center`, `pale_rug_corner`, `pale_rug_edge`, `pale_street_lamp`, `pale_thistle`, `pale_wall_mirror`, `penitent_bookcase`, `penitent_candle_rack`, `penitent_chained_lectern`, `penitent_confessional`, `penitent_cracked_gravestone`, `penitent_fountain`, `penitent_hanging_sign`, `penitent_kneeler`, `penitent_library_ladder`, `penitent_market_stall`, `penitent_monk_cot`, `penitent_monk_statue`, `penitent_rug_center`, `penitent_rug_corner`, `penitent_rug_edge`, `penitent_saffron_censer`, `penitent_sage`, `penitent_scriptorium_desk`, `penitent_street_lamp`, `penitent_well`, `polished_ashen_basalt`, `polished_nightstone`, `pyre`, `reliquary`, `ribcage`, `rime_bloom`, `rime_crystal_block`, `rime_icicle_vine`, `ripper_cleaver`, `ritual_circle`, `rose_oath`, `rosewater_vial`, `salt_crust_flower`, `sigil_tome`, `silver_flintlock`, `silverbloom`, `skull_candles`, `skull_pike`, `skull_pile`, `skull_spike`, `skullsplitter`, `slumped_skeleton`, `spire_thorn`, `spirit_lamp`, `spirit_pearl`, `spirit_quartz_ore`, `spiritstone`, `spiritwisp_block`, `stake_bundle`, `street_barrel_stack`, `street_crate_stack`, `street_park_bench`, `street_prisoner_cage`, `street_sack_pile`, `street_signpost`, `strigoi_eave_bracket`, `strigoi_ridge_end`, `strigoi_ridge_half`, `sun_lectern`, `thorn_blood_fountain`, `thorn_bookcase`, `thorn_fountain`, `thorn_greenhouse_case`, `thorn_hanging_sign`, `thorn_market_stall`, `thorn_reading_lectern`, `thorn_rose_planter`, `thorn_rose_trellis`, `thorn_rug_center`, `thorn_rug_corner`, `thorn_rug_edge`, `thorn_street_lamp`, `thornhide_eave_bracket`, `thornhide_ridge_end`, `thornhide_ridge_half`, `thornroot_staff`, `torture_rack`, `treasure_pile`, `twilight_sod`, `umbral_quartz_ore`, `vampire_head_pike`, `vanity_mirror`, `veinkelp_tuft`, `velvet_chair`, `velvet_throne`, `vesper_armchair`, `vesper_bookcase`, `vesper_canopy_bed`, `vesper_capital`, `vesper_corbel`, `vesper_cross_gravestone`, `vesper_curtain`, `vesper_desk`, `vesper_eave_bracket`, `vesper_fireplace`, `vesper_gramophone`, `vesper_grandfather_clock`, `vesper_hanging_sign`, `vesper_harpsichord`, `vesper_hutch`, `vesper_library_ladder`, `vesper_market_stall`, `vesper_notice_board`, `vesper_pendant`, `vesper_reading_lectern`, `vesper_ridge_end`, `vesper_ridge_half`, `vesper_rug_center`, `vesper_rug_corner`, `vesper_rug_edge`, `vesper_standing_mirror`, `vesper_street_lamp`, `vesper_tea_table`, `vesper_tent_ridge`, `vesper_tracery`, `vesper_upright_piano`, `vesper_wardrobe`, `vesper_weeping_statue`, `vesper_well`, `void_crystal_block`, `void_orchid`, `wall_crucifix`, `weapon_rack`, `werewolf_head_pike`, `wine_rack`, `wisp_lily`, `wisp_reed`, `wolf_skull_trophy`

</details>

#### Orphans the audit could not place (generator-owned, reported not edited)

`noctis:chests/dungeons/bone_colosseum_rich`, `noctis:chests/dungeons/ivory_colossus_common`, `noctis:chests/towns/apothecary_pale`, `noctis:chests/towns/library_cinder`, `noctis:chests/towns/library_pale`, `noctis:chests/towns/shop_vesper_castle`, `noctis:chests/towns/treasury_bjornheim`, `noctis:chests/towns/treasury_frostfang`, `noctis:cinder_palace`, `noctis:ivory_keep`, `noctis:scarlet_belfry`, `noctis:thorn_court`

<!-- AUDIT:END -->

<!-- PACING:BEGIN (generated by tools/pacing_sim.py) -->

### Pacing model (generated by `tools/pacing_sim.py`)

Constants are read from `Web.java` (`need`, `window`, `kill`), `Noctis.java` (gates), `Fiends.java`, `Dread.java` and `Sovereigns.java`. Assumptions: **6 kills per minute** of active play (travel, healing and looting included), the best paying dimension the player can reach, victims of average health (Overworld 28, Nether 25, End 40, Gehena outer lands 197, far lands 418, deepest caves 536), Web points split 35 percent into health and 35 percent into damage, gear one tier per boss wall (Initiate, Adept at 6, Ascendant at 18, Exalted at 40, Eternal at 70).

Experience to climb from level L to L+1 is `40 + 20 L + 7 L^2 / 5`. A kill pays half the victim health (at least 3) times the dimension window; a boss pays 0.8 of the level being climbed, and only the first time per player (repeat kills pay 5 percent of that); mobs from spawners, summons and boss adds pay 10 percent; more than 14 kills in a minute pay half and beyond twice that only 5 percent.

#### Time to each gate

| Stage | Gate | Level | XP so far | Kills so far | Play time |
|---|---|---|---|---|---|
| Stage 2 | First oath and Seal (altar at Blood Level 2) | 2 | 61 | 4 | 1 min |
| Stage 2 | Trials open (Blood Level 6) | 6 | 575 | 40 | 7 min |
| Stage 2 | Stage II awakening, a Trial won (Blood Level 8) | 8 | 1033 | 73 | 12 min |
| Stage 3 | Elder challenges (Blood Level 18) | 18 | 6232 | 438 | 1.2 h |
| Stage 3 | Sovereigns of the Threshold and Stage III (Blood Level 28) | 28 | 18331 | 1090 | 3.0 h |
| Stage 4 | Vharn, Rite of Cinders (Blood Level 40) | 40 | 45900 | 3111 | 8.6 h |
| Stage 4 | Nyx, Rite of the Void (Blood Level 50) | 50 | 83035 | 4198 | 11.7 h |
| Stage 5 | Crimson Gate and Gehena (Blood Level 55) | 55 | 107375 | 5130 | 14.2 h |
| Stage 6 | Kings of Gehena (Blood Level 70) | 70 | 207685 | 6884 | 19.1 h |
| Stage 6 | Hollow Seraph, Rite of Ascension (Blood Level 90) | 90 | 418175 | 9092 | 25.3 h |
| Cap | Level cap (Blood Level 100) | 100 | 562610 | 10440 | 29.0 h |

#### Kills and minutes per Blood Level (every fifth level, and the gate levels)

| Level | Hunting in | XP to next | XP per kill | Kills | Minutes | Cumulative |
|---|---|---|---|---|---|---|
| 1 | overworld | 61 | 14.2 | 4 | 0.7 | 1 min |
| 2 | overworld | 85 | 14.2 | 6 | 1.0 | 2 min |
| 6 | overworld | 210 | 14.2 | 15 | 2.5 | 9 min |
| 8 | overworld | 289 | 14.2 | 20 | 3.4 | 15 min |
| 11 | overworld | 429 | 14.2 | 30 | 5.0 | 29 min |
| 16 | overworld | 718 | 14.2 | 50 | 8.4 | 1.1 h |
| 18 | nether | 853 | 18.8 | 45 | 7.6 | 1.3 h |
| 21 | nether | 1077 | 18.8 | 57 | 9.6 | 1.8 h |
| 26 | nether | 1506 | 18.2 | 83 | 13.8 | 2.8 h |
| 28 | nether | 1697 | 17.1 | 99 | 16.5 | 3.3 h |
| 31 | nether | 2005 | 15.5 | 129 | 21.5 | 4.3 h |
| 36 | nether | 2574 | 12.9 | 200 | 33.4 | 6.6 h |
| 40 | end | 3080 | 40.0 | 77 | 12.8 | 8.9 h |
| 41 | end | 3213 | 38.9 | 83 | 13.8 | 9.1 h |
| 46 | end | 3922 | 33.1 | 118 | 19.7 | 10.5 h |
| 50 | end | 4540 | 28.6 | 159 | 26.5 | 12.1 h |
| 51 | end | 4701 | 27.4 | 171 | 28.6 | 12.6 h |
| 55 | gehena | 5375 | 39.5 | 136 | 22.7 | 14.6 h |
| 56 | gehena | 5550 | 39.5 | 141 | 23.4 | 15.0 h |
| 61 | gehena | 6469 | 39.5 | 164 | 27.3 | 17.2 h |
| 66 | gehena | 7458 | 83.6 | 89 | 14.9 | 18.3 h |
| 70 | gehena | 8300 | 83.6 | 99 | 16.5 | 19.4 h |
| 71 | gehena | 8517 | 83.6 | 102 | 17.0 | 19.7 h |
| 76 | gehena | 9646 | 83.6 | 115 | 19.2 | 21.2 h |
| 81 | gehena | 10845 | 107.2 | 101 | 16.9 | 22.8 h |
| 86 | gehena | 12114 | 107.2 | 113 | 18.8 | 24.3 h |
| 90 | gehena | 13180 | 107.2 | 123 | 20.5 | 25.6 h |
| 91 | gehena | 13453 | 107.2 | 125 | 20.9 | 25.9 h |
| 96 | gehena | 14862 | 107.2 | 139 | 23.1 | 27.8 h |
| 99 | gehena | 15741 | 107.2 | 147 | 24.5 | 29.0 h |

The whole road to level 100 takes about **29.0 h** of play at this rate; every level costs at least 2.9 minutes after level 6 and at most 44 minutes.

#### Boss fairness at the level each boss is made for

Player health is 20, plus 6 from three Elder Hearts from level 18, plus 2 per Web point put in health, times 1.5 for potions, golden apples, the Rite of Vigor, regeneration and lifesteal. Boss attacks are magic damage and ignore armour, so health, healing and dodging decide the fight. Fight time is boss health over the player damage per second (1.6 swings a second, 60 percent landing, times 1.5 for arts, runes and accessories). Survival time assumes one typical hit (8 times the damage multiplier) every four seconds, of which 50 percent land.

| Boss | Level | Health | Dmg x | Player HP | Typical hit | Heaviest hit | Fight (s) | Survive (s) | Margin |
|---|---|---|---|---|---|---|---|---|---|
| The Hollow Seraph | 90 | 4200 | 2.30 | 185 | 18.4 | 44.2 (36%) | 83 | 80 | x1.0 |
| Countess Maren, Elder of Vesper | 18 | 950 | 1.10 | 72 | 8.8 | 19.1 (40%) | 51 | 65 | x1.3 |
| Hrodulf, Alpha of Frostfang | 18 | 1050 | 1.00 | 72 | 8.0 | 19.1 (40%) | 56 | 72 | x1.3 |
| Grandmaster Aldric | 18 | 900 | 1.15 | 72 | 9.2 | 19.1 (40%) | 48 | 62 | x1.3 |
| The Gorged One | 8 | 480 | 0.90 | 47 | 7.2 | 12.5 (40%) | 36 | 52 | x1.4 |
| Fenrath the Feral | 8 | 440 | 0.95 | 47 | 7.6 | 12.5 (40%) | 33 | 49 | x1.5 |
| Witchfinder Kael | 8 | 420 | 0.90 | 47 | 7.2 | 12.5 (40%) | 32 | 52 | x1.6 |
| Vharn, the Cinder Tyrant | 40 | 2100 | 1.40 | 106 | 11.2 | 26.9 (38%) | 73 | 76 | x1.0 |
| Nyx, Shepherd of the Void | 50 | 2600 | 1.55 | 122 | 12.4 | 29.8 (37%) | 82 | 79 | x1.0 |
| Jarl Bjarnulf, Elder of Bjornheim | 18 | 1100 | 1.00 | 72 | 8.0 | 19.1 (40%) | 59 | 72 | x1.2 |
| Threshold Sovereign 1 | 28 | 820 | 2.20 | 87 | 13.2 | 19.8 (34%) | 38 | 53 | x1.4 |
| Threshold Sovereign 3 | 28 | 1060 | 2.20 | 87 | 13.2 | 19.8 (34%) | 50 | 53 | x1.1 |
| Gehena King 1 | 70 | 2800 | 2.60 | 153 | 15.6 | 23.4 (23%) | 64 | 79 | x1.2 |
| Gehena King 3 | 70 | 3200 | 2.60 | 153 | 15.6 | 23.4 (23%) | 73 | 79 | x1.1 |

Margin is survival time over fight time: below 1 the boss wins a straight trade, about 1.5 to 3 is an even fight that rewards dodging and potions, above 4 is a walkover.

#### First-kill experience of the bosses

| Boss | Level | First kill | Levels | Later kills |
|---|---|---|---|---|
| The Hollow Seraph | 90 | 10544 | 0.80 | 527 |
| Countess Maren, Elder of Vesper | 18 | 682 | 0.80 | 34 |
| Hrodulf, Alpha of Frostfang | 18 | 682 | 0.80 | 34 |
| Grandmaster Aldric | 18 | 682 | 0.80 | 34 |
| The Gorged One | 8 | 231 | 0.80 | 12 |
| Fenrath the Feral | 8 | 231 | 0.80 | 12 |
| Witchfinder Kael | 8 | 231 | 0.80 | 12 |
| Vharn, the Cinder Tyrant | 40 | 2464 | 0.80 | 123 |
| Nyx, Shepherd of the Void | 50 | 3632 | 0.80 | 182 |
| Jarl Bjarnulf, Elder of Bjornheim | 18 | 682 | 0.80 | 34 |
| Threshold Sovereign 1 | 28 | 1357 | 0.80 | 68 |
| Threshold Sovereign 3 | 28 | 1357 | 0.80 | 68 |
| Gehena King 1 | 70 | 6640 | 0.80 | 332 |
| Gehena King 3 | 70 | 6640 | 0.80 | 332 |

#### Exploit ceilings

| Level | Dimension | XP per kill | Minutes per level at 6 kills/min | At 30 kills/min (grinder) | At 120 kills/min (AFK farm) |
|---|---|---|---|---|---|
| 8 | overworld | 14.2 | 3.4 | 1.0 | 0.8 |
| 18 | nether | 18.8 | 7.6 | 2.2 | 1.8 |
| 28 | nether | 17.1 | 16.5 | 4.7 | 3.9 |
| 40 | end | 40.0 | 12.8 | 3.6 | 3.0 |
| 55 | gehena | 39.5 | 22.7 | 6.5 | 5.3 |
| 70 | gehena | 83.6 | 16.5 | 4.7 | 3.9 |
| 90 | gehena | 107.2 | 20.5 | 5.8 | 4.8 |

#### Rule checks

All pacing rules hold: the cap is a long campaign, no level flies past, no level is a wall, every boss is an even match at its level.

<!-- PACING:END -->
