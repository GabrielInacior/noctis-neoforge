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

Constants are read from `Web.java` (`need`, `window`, `kill`), `Noctis.java` (gates), `Fiends.java`, `Dread.java` and `Sovereigns.java`. Assumptions: **6 kills per minute** of active play (travel, healing and looting included), the best paying dimension the player can reach, victims of average health (Overworld 28, Nether 25, End 40, Gehena outer lands 216, far lands 418, deepest caves 536), Web points split 35 percent into health and 35 percent into damage, gear one tier per boss wall (Initiate, Adept at 6, Ascendant at 18, Exalted at 40, Eternal at 70).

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
| Stage 6 | Kings of Gehena (Blood Level 70) | 70 | 207685 | 6791 | 18.9 h |
| Stage 6 | Hollow Seraph, Rite of Ascension (Blood Level 90) | 90 | 418175 | 9000 | 25.0 h |
| Cap | Level cap (Blood Level 100) | 100 | 562610 | 10347 | 28.7 h |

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
| 55 | gehena | 5375 | 43.3 | 124 | 20.7 | 14.6 h |
| 56 | gehena | 5550 | 43.3 | 128 | 21.4 | 15.0 h |
| 61 | gehena | 6469 | 43.3 | 149 | 24.9 | 16.9 h |
| 66 | gehena | 7458 | 83.6 | 89 | 14.9 | 18.1 h |
| 70 | gehena | 8300 | 83.6 | 99 | 16.5 | 19.1 h |
| 71 | gehena | 8517 | 83.6 | 102 | 17.0 | 19.4 h |
| 76 | gehena | 9646 | 83.6 | 115 | 19.2 | 20.9 h |
| 81 | gehena | 10845 | 107.2 | 101 | 16.9 | 22.5 h |
| 86 | gehena | 12114 | 107.2 | 113 | 18.8 | 24.0 h |
| 90 | gehena | 13180 | 107.2 | 123 | 20.5 | 25.3 h |
| 91 | gehena | 13453 | 107.2 | 125 | 20.9 | 25.7 h |
| 96 | gehena | 14862 | 107.2 | 139 | 23.1 | 27.5 h |
| 99 | gehena | 15741 | 107.2 | 147 | 24.5 | 28.7 h |

The whole road to level 100 takes about **28.7 h** of play at this rate; every level costs at least 2.9 minutes after level 6 and at most 44 minutes.

#### Boss fairness at the level each boss is made for

The player is the Might model of docs/MIGHT.md (`tools/might_sim.py`): health, armour and ward of the pact at that Blood Level (the average of the three pacts, Bruiser Web), the gear of the level, times 1.5 for potions, golden apples, the Rite of Vigor and healing. Boss attacks are magic damage and ignore armour, so health, ward, healing and dodging decide the fight. Fight time is boss health over the player damage per second (swings of the pact, 60 percent landing, times 1.5 for arts, runes and accessories). Survival time assumes one typical hit (8 times the damage multiplier) every four seconds, of which 50 percent land, against the player health and ward.

| Boss | Level | Health | Dmg x | Player HP | Typical hit | Heaviest hit | Fight (s) | Survive (s) | Margin |
|---|---|---|---|---|---|---|---|---|---|
| The Hollow Seraph | 90 | 58750 | 1.21 | 183 | 9.7 | 23.2 (19%) | 120 | 189 | x1.6 |
| Countess Maren, Elder of Vesper | 18 | 5900 | 0.75 | 84 | 6.0 | 14.4 (26%) | 87 | 126 | x1.4 |
| Hrodulf, Alpha of Frostfang | 18 | 5800 | 0.75 | 84 | 6.0 | 14.4 (26%) | 86 | 126 | x1.5 |
| Grandmaster Aldric | 18 | 5700 | 0.75 | 84 | 6.0 | 14.4 (26%) | 84 | 126 | x1.5 |
| The Gorged One | 8 | 2450 | 0.75 | 60 | 6.0 | 14.4 (36%) | 62 | 88 | x1.4 |
| Fenrath the Feral | 8 | 2500 | 0.75 | 60 | 6.0 | 14.4 (36%) | 64 | 88 | x1.4 |
| Witchfinder Kael | 8 | 2400 | 0.75 | 60 | 6.0 | 14.4 (36%) | 61 | 88 | x1.4 |
| Vharn, the Cinder Tyrant | 40 | 22050 | 0.75 | 122 | 6.0 | 14.4 (18%) | 125 | 188 | x1.5 |
| Nyx, Shepherd of the Void | 50 | 26950 | 0.82 | 131 | 6.6 | 15.7 (18%) | 125 | 188 | x1.5 |
| Jarl Bjarnulf, Elder of Bjornheim | 18 | 5700 | 0.75 | 84 | 6.0 | 14.4 (26%) | 84 | 126 | x1.5 |
| Baba Rada, Elder of the Strigoi | 55 | 19650 | 1.29 | 137 | 10.3 | 24.8 (27%) | 86 | 126 | x1.5 |
| Mother Naamah, Elder of the Lilin | 62 | 22700 | 1.37 | 144 | 11.0 | 26.3 (27%) | 89 | 126 | x1.4 |
| Steinar Unpaid, Elder of the Draugr | 70 | 25150 | 1.50 | 156 | 12.0 | 28.8 (28%) | 82 | 126 | x1.5 |
| Oona Who Answers, Elder of the Moonhowl | 32 | 9700 | 1.00 | 110 | 8.0 | 19.2 (26%) | 88 | 126 | x1.4 |
| Dagan the Lean, Elder of the Bloodmaw | 45 | 16550 | 1.16 | 125 | 9.3 | 22.3 (27%) | 85 | 126 | x1.5 |
| Hesper Rootbound, Elder of the Thornhide | 60 | 20750 | 1.33 | 140 | 10.6 | 25.5 (27%) | 83 | 126 | x1.5 |
| Marshal Dorcas Reed, Elder of the Gunwardens | 35 | 10600 | 1.02 | 112 | 8.2 | 19.6 (26%) | 86 | 126 | x1.5 |
| Magister Quell, Elder of the Arcanum | 50 | 18950 | 1.22 | 131 | 9.8 | 23.4 (27%) | 88 | 127 | x1.4 |
| Mister Lamb, Elder of the Nightblades | 65 | 23350 | 1.42 | 148 | 11.4 | 27.3 (28%) | 89 | 126 | x1.4 |
| Threshold Sovereign 1 | 28 | 8800 | 1.30 | 107 | 7.8 | 11.7 (16%) | 88 | 125 | x1.4 |
| Threshold Sovereign 3 | 28 | 8900 | 1.30 | 107 | 7.8 | 11.7 (16%) | 89 | 125 | x1.4 |
| Gehena King 1 | 70 | 40600 | 1.35 | 156 | 8.1 | 12.2 (12%) | 132 | 187 | x1.4 |
| Gehena King 3 | 70 | 41000 | 1.35 | 156 | 8.1 | 12.2 (12%) | 133 | 187 | x1.4 |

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
| Baba Rada, Elder of the Strigoi | 55 | 4300 | 0.80 | 215 |
| Mother Naamah, Elder of the Lilin | 62 | 5328 | 0.80 | 266 |
| Steinar Unpaid, Elder of the Draugr | 70 | 6640 | 0.80 | 332 |
| Oona Who Answers, Elder of the Moonhowl | 32 | 1690 | 0.80 | 85 |
| Dagan the Lean, Elder of the Bloodmaw | 45 | 3020 | 0.80 | 151 |
| Hesper Rootbound, Elder of the Thornhide | 60 | 5024 | 0.80 | 251 |
| Marshal Dorcas Reed, Elder of the Gunwardens | 35 | 1964 | 0.80 | 98 |
| Magister Quell, Elder of the Arcanum | 50 | 3632 | 0.80 | 182 |
| Mister Lamb, Elder of the Nightblades | 65 | 5804 | 0.80 | 290 |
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
| 55 | gehena | 43.3 | 20.7 | 5.9 | 4.8 |
| 70 | gehena | 83.6 | 16.5 | 4.7 | 3.9 |
| 90 | gehena | 107.2 | 20.5 | 5.8 | 4.8 |

#### Rule checks

All pacing rules hold: the cap is a long campaign, no level flies past, no level is a wall, every boss is an even match at its level.

<!-- PACING:END -->

## Blood Web audit, before (20/12/2026, branch wt/rpg)

Status: **implemented and run** (the data comes from the real Java through the required GameTest; nothing here is a hand mirror). It describes the Web of commit `78d330cd`, before the level-curve redesign recorded further down this page. The raw dump of that web is kept in [data/web_audit_before.json](data/web_audit_before.json) so the numbers can be rechecked without the old code.

How to reproduce: `NOCTIS_WEB_AUDIT=build/web_audit.json ./gradlew.bat runGameTestServer --console=plain`, then `python tools/web_audit.py build/web_audit.json` (add `--nodes` for the per-node table). The flags are explained at the top of `tools/web_audit.py`.

What the numbers say, in plain words:

- **The web is open at level 1.** 176 of the 188 gated nodes have gate 1 (gate-open column of the points table), so a level 1 character with enough points could walk to a keystone: 120 nodes at ring 4 or deeper have no gate, and the 6 keystones open at gate 1. Only the 20 core nodes carry a level, and they carry it in the middle of the map.
- **The gates that exist sit in the wrong place.** The core ring holds nodes of gate 1, 3, 8, 10, 14, 20 and 25 at the same radius, and every spoke is entered through two of those nodes (read from the links of `Web.core`). No spoke can be entered at level 1: Vitality opens at level 3, Precision at 8, Might, Arcana and Guard at 10, Shadow at 20. A new player sees six spokes and can walk none of them.
- **Gates are monotonic only by accident.** 168 nodes have a gate below the gate of the road that leads to them. The lone gates on the core also make 11 nodes within three links of the Origin ask for level 6 or more.
- **Arts do not sit by level.** The 25 arts of a build go to the spoke of their style and to depth by their rank inside that spoke, so a level 18 art sits at ring 9.8 (a depth the reference curve worth level 53) and a level 30 art at ring 11.6 (worth 74). The rank correlation between the level of an art and the depth of its seal is 0.67 to 0.80, never 1.
- **Every build leaves 5 of 30 seals empty** and draws them like the others.
- **Points.** 154 points at level 100 for 212 takeable nodes: 71 percent of the web at the cap, so the full web is never reachable and nobody can plan for it either.

<!-- WEBAUDIT-BEFORE:BEGIN (generated by tools/web_audit.py) -->

Generated by `tools/web_audit.py` from the real Java data (`WebAuditDump`, GameTest). 218 nodes, 212 takeable by a character that has sworn an Oath (the rest are empty seals of other builds).

#### Contradictions found (before)

| Flag | Count | Meaning | Examples |
|---|---|---|---|
| MONO | 168 | gate lower than the road to the node | #1 minor gate 1 but its road needs 3; #2 minor gate 1 but its road needs 3 |
| EARLY_LOCK | 11 | gate 6+ within three links of the Origin | #178 talent gate 25 at depth 3; #179 talent gate 10 at depth 2 |
| GATELESS | 120 | ring 4 or deeper with gate 1 | #4 notable Thick Blood ring 4.0 gate 1; #5 minor ring 5.0 gate 1 |
| BUDGET | 96 | points to reach exceed points earned at the gate level: the budget, not the gate, decides | #7 minor needs 9 points but level 3 earns 8; #8 notable Ancient Heart needs 10 points but level 3 earns 8 |
| ART_DEPTH | 187 | seal ring is worth a level more than 12 away from the art, or the road to the seal is over 4 levels above the art | 1/vesper art masquerade level 18 sits at ring 9.8 (worth level 53), road needs 18; 1/vesper art exsanguinate level 30 sits at ring 11.6 (worth level 74), road needs 30 |
| ART_RANK | 12 | arts do not sit deeper as their level rises (rank correlation under 0.8) | 1/vesper rank correlation 0.70; 1/strigoi rank correlation 0.70 |
| DEAD_END | 0 | plain minor node that leads nowhere |  |
| UNREACHABLE | 0 | no walk from the Origin, or opens above the cap |  |
| WASTE | 14 | empty seals and unspendable or missing points | 1/vesper: 5 empty art seals; 1/strigoi: 5 empty art seals |
| KEYSTONE | 6 | keystone opening before level 60 or before its road is affordable | #11 keystone Undying Blood gate 1, affordable from level 6; #31 keystone Executioner gate 1, affordable from level 6 |

#### Nodes by ring

| Ring | Nodes | Kinds | Gate (min / median / max) | Road gate (max) | Points to reach (min) |
|---|---|---|---|---|---|
| 0 | 20 | 16 talent, 4 active | 1 / 10 / 25 | 25 | 1 |
| 1 | 12 | 12 minor | 1 / 1 / 1 | 3 | 3 |
| 2 | 18 | 12 minor, 6 notable | 1 / 1 / 1 | 3 | 4 |
| 3 | 24 | 18 minor, 6 art | 1 / 1 / 1 | 3 | 5 |
| 4 | 18 | 12 notable, 6 minor | 1 / 1 / 1 | 3 | 6 |
| 5 | 18 | 12 minor, 6 art | 1 / 1 / 1 | 3 | 7 |
| 6 | 18 | 18 minor | 1 / 1 / 1 | 3 | 8 |
| 7 | 14 | 12 minor, 2 art | 1 / 1 / 1 | 3 | 9 |
| 8 | 22 | 12 notable, 6 minor, 4 art | 1 / 1 / 1 | 3 | 10 |
| 9 | 18 | 18 minor | 1 / 1 / 1 | 3 | 11 |
| 10 | 24 | 12 boon, 6 minor, 6 art | 1 / 1 / 1 | 3 | 12 |
| 11 | 6 | 6 keystone | 1 / 1 / 1 | 3 | 13 |
| 12 | 6 | 6 art | 1 / 1 / 1 | 3 | 13 |

#### Nodes by kind

| Kind | Nodes | Gate range | Ring range | Depth range (links from the Origin) |
|---|---|---|---|---|
| minor | 120 | 1 to 1 | 1.0 to 10.0 | 3 to 12 |
| notable | 30 | 1 to 1 | 2.1 to 8.0 | 6 to 12 |
| keystone | 6 | 1 to 1 | 11.0 to 11.0 | 13 to 13 |
| boon | 12 | 1 to 1 | 10.4 to 10.4 | 12 to 12 |
| talent | 16 | 1 to 25 | 0.0 to 0.0 | 1 to 3 |
| active | 4 | 3 to 20 | 0.0 to 0.0 | 2 to 2 |
| art | 30 | 1 to 1 | 3.2 to 11.6 | 6 to 13 |

#### Points against the web

| Blood Level | Points earned | Of the web (takeable nodes) | New points this level | Gate-open nodes |
|---|---|---|---|---|
| 1 | 5 | 2% | +5 | 176 of 188 |
| 2 | 7 | 3% | +2 | 176 of 188 |
| 3 | 8 | 4% | +1 | 177 of 188 |
| 5 | 11 | 5% | +3 | 177 of 188 |
| 8 | 16 | 7% | +5 | 178 of 188 |
| 10 | 19 | 9% | +3 | 182 of 188 |
| 15 | 26 | 12% | +7 | 183 of 188 |
| 18 | 31 | 14% | +5 | 183 of 188 |
| 20 | 34 | 16% | +3 | 184 of 188 |
| 25 | 41 | 19% | +7 | 188 of 188 |
| 28 | 46 | 21% | +5 | 188 of 188 |
| 30 | 49 | 22% | +3 | 188 of 188 |
| 40 | 64 | 29% | +15 | 188 of 188 |
| 50 | 79 | 36% | +15 | 188 of 188 |
| 55 | 86 | 39% | +7 | 188 of 188 |
| 60 | 94 | 43% | +8 | 188 of 188 |
| 70 | 109 | 50% | +15 | 188 of 188 |
| 80 | 124 | 57% | +15 | 188 of 188 |
| 90 | 139 | 64% | +15 | 188 of 188 |
| 100 | 154 | 71% | +15 | 188 of 188 |

#### Arts against their seals

| Build | Arts | Empty seals | Rank correlation (level against road) |
|---|---|---|---|
| 1 / vesper | 25 | 5 | 0.70 |
| 1 / strigoi | 25 | 5 | 0.70 |
| 1 / lilin | 25 | 5 | 0.75 |
| 1 / draugr | 25 | 5 | 0.67 |
| 2 / frost | 25 | 5 | 0.73 |
| 2 / moonhowl | 25 | 5 | 0.76 |
| 2 / bloodmaw | 25 | 5 | 0.71 |
| 2 / thornhide | 25 | 5 | 0.76 |
| 2 / bjorn | 25 | 5 | 0.78 |
| 3 / dawn | 25 | 5 | 0.76 |
| 3 / gunwarden | 25 | 5 | 0.77 |
| 3 / arcanum | 25 | 5 | 0.77 |
| 3 / nightblade | 25 | 5 | 0.80 |

<details><summary>Every node</summary>

| # | Kind | Name | Spoke | Ring | Depth | Points to reach | Gate | Road gate | Links |
|---|---|---|---|---|---|---|---|---|---|
| 0 | origin | Origin |  | 0.0 | 0 | 0 | 1 | 1 | 8 |
| 1 | minor |  | Vitality | 1.0 | 3 | 3 | 1 | 3 | 3 |
| 2 | minor |  | Vitality | 2.0 | 4 | 4 | 1 | 3 | 3 |
| 3 | minor |  | Vitality | 3.0 | 5 | 5 | 1 | 3 | 4 |
| 4 | notable | Thick Blood | Vitality | 4.0 | 6 | 6 | 1 | 3 | 2 |
| 5 | minor |  | Vitality | 5.0 | 7 | 7 | 1 | 3 | 3 |
| 6 | minor |  | Vitality | 6.0 | 8 | 8 | 1 | 3 | 4 |
| 7 | minor |  | Vitality | 7.0 | 9 | 9 | 1 | 3 | 3 |
| 8 | notable | Ancient Heart | Vitality | 8.0 | 10 | 10 | 1 | 3 | 2 |
| 9 | minor |  | Vitality | 9.0 | 11 | 11 | 1 | 3 | 6 |
| 10 | minor |  | Vitality | 10.0 | 12 | 12 | 1 | 3 | 2 |
| 11 | keystone | Undying Blood | Vitality | 11.0 | 13 | 13 | 1 | 3 | 1 |
| 12 | minor |  | Vitality | 2.1 | 5 | 5 | 1 | 3 | 2 |
| 13 | minor |  | Vitality | 1.3 | 6 | 6 | 1 | 3 | 2 |
| 14 | notable | Iron Veins | Vitality | 2.1 | 7 | 7 | 1 | 3 | 1 |
| 15 | minor |  | Vitality | 4.9 | 8 | 8 | 1 | 3 | 2 |
| 16 | minor |  | Vitality | 4.5 | 9 | 9 | 1 | 3 | 2 |
| 17 | notable | Deathless | Vitality | 4.1 | 10 | 10 | 1 | 3 | 1 |
| 18 | minor |  | Vitality | 7.3 | 10 | 10 | 1 | 3 | 2 |
| 19 | minor |  | Vitality | 7.6 | 11 | 11 | 1 | 3 | 2 |
| 20 | notable | Red Harvest | Vitality | 7.9 | 12 | 12 | 1 | 3 | 1 |
| 21 | minor |  | Might | 1.0 | 3 | 3 | 1 | 3 | 3 |
| 22 | minor |  | Might | 2.0 | 4 | 4 | 1 | 3 | 3 |
| 23 | minor |  | Might | 3.0 | 5 | 5 | 1 | 3 | 5 |
| 24 | notable | Brutality | Might | 4.0 | 6 | 6 | 1 | 3 | 2 |
| 25 | minor |  | Might | 5.0 | 7 | 7 | 1 | 3 | 3 |
| 26 | minor |  | Might | 6.0 | 8 | 8 | 1 | 3 | 4 |
| 27 | minor |  | Might | 7.0 | 9 | 9 | 1 | 3 | 3 |
| 28 | notable | Butcher's Rhythm | Might | 8.0 | 10 | 10 | 1 | 3 | 2 |
| 29 | minor |  | Might | 9.0 | 11 | 11 | 1 | 3 | 6 |
| 30 | minor |  | Might | 10.0 | 12 | 12 | 1 | 3 | 2 |
| 31 | keystone | Executioner | Might | 11.0 | 13 | 13 | 1 | 3 | 1 |
| 32 | minor |  | Might | 2.1 | 5 | 5 | 1 | 3 | 2 |
| 33 | minor |  | Might | 1.2 | 6 | 6 | 1 | 3 | 2 |
| 34 | notable | Heavy Hand | Might | 2.1 | 7 | 7 | 1 | 3 | 1 |
| 35 | minor |  | Might | 4.9 | 8 | 8 | 1 | 3 | 2 |
| 36 | minor |  | Might | 4.5 | 9 | 9 | 1 | 3 | 2 |
| 37 | notable | Bloodlust | Might | 4.1 | 10 | 10 | 1 | 3 | 1 |
| 38 | minor |  | Might | 7.3 | 10 | 10 | 1 | 3 | 2 |
| 39 | minor |  | Might | 7.7 | 11 | 11 | 1 | 3 | 2 |
| 40 | notable | Cleaver | Might | 7.9 | 12 | 12 | 1 | 3 | 1 |
| 41 | minor |  | Precision | 1.0 | 3 | 3 | 1 | 3 | 3 |
| 42 | minor |  | Precision | 2.0 | 4 | 4 | 1 | 3 | 3 |
| 43 | minor |  | Precision | 3.0 | 5 | 5 | 1 | 3 | 4 |
| 44 | notable | Steady Aim | Precision | 4.0 | 6 | 6 | 1 | 3 | 2 |
| 45 | minor |  | Precision | 5.0 | 7 | 7 | 1 | 3 | 3 |
| 46 | minor |  | Precision | 6.0 | 8 | 8 | 1 | 3 | 4 |
| 47 | minor |  | Precision | 7.0 | 9 | 9 | 1 | 3 | 3 |
| 48 | notable | Eagle Eye | Precision | 8.0 | 10 | 10 | 1 | 3 | 2 |
| 49 | minor |  | Precision | 9.0 | 11 | 11 | 1 | 3 | 6 |
| 50 | minor |  | Precision | 10.0 | 12 | 12 | 1 | 3 | 2 |
| 51 | keystone | Deadeye | Precision | 11.0 | 13 | 13 | 1 | 3 | 1 |
| 52 | minor |  | Precision | 2.1 | 5 | 5 | 1 | 3 | 2 |
| 53 | minor |  | Precision | 1.3 | 6 | 6 | 1 | 3 | 2 |
| 54 | notable | Silver Rain | Precision | 2.1 | 7 | 7 | 1 | 3 | 1 |
| 55 | minor |  | Precision | 4.9 | 8 | 8 | 1 | 3 | 2 |
| 56 | minor |  | Precision | 4.5 | 9 | 9 | 1 | 3 | 2 |
| 57 | notable | Long Shadow | Precision | 4.1 | 10 | 10 | 1 | 3 | 1 |
| 58 | minor |  | Precision | 7.3 | 10 | 10 | 1 | 3 | 2 |
| 59 | minor |  | Precision | 7.7 | 11 | 11 | 1 | 3 | 2 |
| 60 | notable | Killshot | Precision | 7.9 | 12 | 12 | 1 | 3 | 1 |
| 61 | minor |  | Arcana | 1.0 | 3 | 3 | 1 | 3 | 3 |
| 62 | minor |  | Arcana | 2.0 | 4 | 4 | 1 | 3 | 3 |
| 63 | minor |  | Arcana | 3.0 | 5 | 5 | 1 | 3 | 4 |
| 64 | notable | Sanguine Font | Arcana | 4.0 | 6 | 6 | 1 | 3 | 2 |
| 65 | minor |  | Arcana | 5.0 | 7 | 7 | 1 | 3 | 3 |
| 66 | minor |  | Arcana | 6.0 | 8 | 8 | 1 | 3 | 4 |
| 67 | minor |  | Arcana | 7.0 | 9 | 9 | 1 | 3 | 3 |
| 68 | notable | Old Words | Arcana | 8.0 | 10 | 10 | 1 | 3 | 2 |
| 69 | minor |  | Arcana | 9.0 | 11 | 11 | 1 | 3 | 6 |
| 70 | minor |  | Arcana | 10.0 | 12 | 12 | 1 | 3 | 2 |
| 71 | keystone | Overflow | Arcana | 11.0 | 13 | 13 | 1 | 3 | 1 |
| 72 | minor |  | Arcana | 2.1 | 5 | 5 | 1 | 3 | 2 |
| 73 | minor |  | Arcana | 1.3 | 6 | 6 | 1 | 3 | 2 |
| 74 | notable | Deep Well | Arcana | 2.1 | 7 | 7 | 1 | 3 | 1 |
| 75 | minor |  | Arcana | 4.9 | 8 | 8 | 1 | 3 | 2 |
| 76 | minor |  | Arcana | 4.5 | 9 | 9 | 1 | 3 | 2 |
| 77 | notable | Black Litany | Arcana | 4.1 | 10 | 10 | 1 | 3 | 1 |
| 78 | minor |  | Arcana | 7.3 | 10 | 10 | 1 | 3 | 2 |
| 79 | minor |  | Arcana | 7.6 | 11 | 11 | 1 | 3 | 2 |
| 80 | notable | Hex Weaver | Arcana | 7.9 | 12 | 12 | 1 | 3 | 1 |
| 81 | minor |  | Guard | 1.0 | 3 | 3 | 1 | 3 | 3 |
| 82 | minor |  | Guard | 2.0 | 4 | 4 | 1 | 3 | 3 |
| 83 | minor |  | Guard | 3.0 | 5 | 5 | 1 | 3 | 5 |
| 84 | notable | Bulwark | Guard | 4.0 | 6 | 6 | 1 | 3 | 2 |
| 85 | minor |  | Guard | 5.0 | 7 | 7 | 1 | 3 | 3 |
| 86 | minor |  | Guard | 6.0 | 8 | 8 | 1 | 3 | 4 |
| 87 | minor |  | Guard | 7.0 | 9 | 9 | 1 | 3 | 3 |
| 88 | notable | Ward of Iron | Guard | 8.0 | 10 | 10 | 1 | 3 | 2 |
| 89 | minor |  | Guard | 9.0 | 11 | 11 | 1 | 3 | 6 |
| 90 | minor |  | Guard | 10.0 | 12 | 12 | 1 | 3 | 2 |
| 91 | keystone | Iron Covenant | Guard | 11.0 | 13 | 13 | 1 | 3 | 1 |
| 92 | minor |  | Guard | 2.1 | 5 | 5 | 1 | 3 | 2 |
| 93 | minor |  | Guard | 1.2 | 6 | 6 | 1 | 3 | 2 |
| 94 | notable | Stone Skin | Guard | 2.1 | 7 | 7 | 1 | 3 | 1 |
| 95 | minor |  | Guard | 4.9 | 8 | 8 | 1 | 3 | 2 |
| 96 | minor |  | Guard | 4.5 | 9 | 9 | 1 | 3 | 2 |
| 97 | notable | Unyielding | Guard | 4.1 | 10 | 10 | 1 | 3 | 1 |
| 98 | minor |  | Guard | 7.3 | 10 | 10 | 1 | 3 | 2 |
| 99 | minor |  | Guard | 7.7 | 11 | 11 | 1 | 3 | 2 |
| 100 | notable | Rampart | Guard | 7.9 | 12 | 12 | 1 | 3 | 1 |
| 101 | minor |  | Shadow | 1.0 | 3 | 3 | 1 | 3 | 3 |
| 102 | minor |  | Shadow | 2.0 | 4 | 4 | 1 | 3 | 3 |
| 103 | minor |  | Shadow | 3.0 | 5 | 5 | 1 | 3 | 4 |
| 104 | notable | Night Runner | Shadow | 4.0 | 6 | 6 | 1 | 3 | 2 |
| 105 | minor |  | Shadow | 5.0 | 7 | 7 | 1 | 3 | 3 |
| 106 | minor |  | Shadow | 6.0 | 8 | 8 | 1 | 3 | 4 |
| 107 | minor |  | Shadow | 7.0 | 9 | 9 | 1 | 3 | 3 |
| 108 | notable | Leech | Shadow | 8.0 | 10 | 10 | 1 | 3 | 2 |
| 109 | minor |  | Shadow | 9.0 | 11 | 11 | 1 | 3 | 6 |
| 110 | minor |  | Shadow | 10.0 | 12 | 12 | 1 | 3 | 2 |
| 111 | keystone | Bloodrush | Shadow | 11.0 | 13 | 13 | 1 | 3 | 1 |
| 112 | minor |  | Shadow | 2.1 | 5 | 5 | 1 | 3 | 2 |
| 113 | minor |  | Shadow | 1.3 | 6 | 6 | 1 | 3 | 2 |
| 114 | notable | Swift Death | Shadow | 2.1 | 7 | 7 | 1 | 3 | 1 |
| 115 | minor |  | Shadow | 4.9 | 8 | 8 | 1 | 3 | 2 |
| 116 | minor |  | Shadow | 4.5 | 9 | 9 | 1 | 3 | 2 |
| 117 | notable | Gloaming | Shadow | 4.1 | 10 | 10 | 1 | 3 | 1 |
| 118 | minor |  | Shadow | 7.3 | 10 | 10 | 1 | 3 | 2 |
| 119 | minor |  | Shadow | 7.7 | 11 | 11 | 1 | 3 | 2 |
| 120 | notable | Quickening | Shadow | 7.9 | 12 | 12 | 1 | 3 | 1 |
| 121 | boon | Undying Pulse | Vitality | 10.4 | 12 | 12 | 1 | 3 | 1 |
| 122 | boon | Lifeblood | Vitality | 10.4 | 12 | 12 | 1 | 3 | 2 |
| 123 | boon | Iron Sinew | Might | 10.4 | 12 | 12 | 1 | 3 | 1 |
| 124 | boon | Inner Beast | Might | 10.4 | 12 | 12 | 1 | 3 | 2 |
| 125 | boon | Night Eyes | Precision | 10.4 | 12 | 12 | 1 | 3 | 1 |
| 126 | boon | Quick Hands | Precision | 10.4 | 12 | 12 | 1 | 3 | 2 |
| 127 | boon | Sun's Denial | Arcana | 10.4 | 12 | 12 | 1 | 3 | 1 |
| 128 | boon | Deep Lungs | Arcana | 10.4 | 12 | 12 | 1 | 3 | 2 |
| 129 | boon | Ward | Guard | 10.4 | 12 | 12 | 1 | 3 | 1 |
| 130 | boon | Unburnt | Guard | 10.4 | 12 | 12 | 1 | 3 | 2 |
| 131 | boon | Fleet | Shadow | 10.4 | 12 | 12 | 1 | 3 | 1 |
| 132 | boon | Light Step | Shadow | 10.4 | 12 | 12 | 1 | 3 | 2 |
| 133 | minor |  | Vitality | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 134 | minor |  | Might | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 135 | minor |  | Vitality | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 136 | minor |  | Might | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 137 | minor |  | Vitality | 9.0 | 12 | 12 | 1 | 3 | 2 |
| 138 | minor |  | Might | 9.0 | 12 | 12 | 1 | 3 | 3 |
| 139 | minor |  | Might | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 140 | minor |  | Precision | 3.0 | 6 | 6 | 1 | 3 | 3 |
| 141 | minor |  | Might | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 142 | minor |  | Precision | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 143 | minor |  | Might | 9.0 | 12 | 12 | 1 | 3 | 2 |
| 144 | minor |  | Precision | 9.0 | 12 | 12 | 1 | 3 | 3 |
| 145 | minor |  | Precision | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 146 | minor |  | Arcana | 3.0 | 6 | 6 | 1 | 3 | 3 |
| 147 | minor |  | Precision | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 148 | minor |  | Arcana | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 149 | minor |  | Precision | 9.0 | 12 | 12 | 1 | 3 | 2 |
| 150 | minor |  | Arcana | 9.0 | 12 | 12 | 1 | 3 | 3 |
| 151 | minor |  | Arcana | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 152 | minor |  | Guard | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 153 | minor |  | Arcana | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 154 | minor |  | Guard | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 155 | minor |  | Arcana | 9.0 | 12 | 12 | 1 | 3 | 2 |
| 156 | minor |  | Guard | 9.0 | 12 | 12 | 1 | 3 | 3 |
| 157 | minor |  | Guard | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 158 | minor |  | Shadow | 3.0 | 6 | 6 | 1 | 3 | 3 |
| 159 | minor |  | Guard | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 160 | minor |  | Shadow | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 161 | minor |  | Guard | 9.0 | 12 | 12 | 1 | 3 | 2 |
| 162 | minor |  | Shadow | 9.0 | 12 | 12 | 1 | 3 | 3 |
| 163 | minor |  | Shadow | 3.0 | 6 | 6 | 1 | 3 | 2 |
| 164 | minor |  | Vitality | 3.0 | 6 | 6 | 1 | 3 | 3 |
| 165 | minor |  | Shadow | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 166 | minor |  | Vitality | 6.0 | 9 | 9 | 1 | 3 | 3 |
| 167 | minor |  | Shadow | 9.0 | 12 | 12 | 1 | 3 | 2 |
| 168 | minor |  | Vitality | 9.0 | 12 | 12 | 1 | 3 | 3 |
| 169 | talent | talent 0 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 170 | talent | talent 1 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 171 | talent | talent 2 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 172 | talent | talent 3 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 173 | talent | talent 4 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 174 | talent | talent 5 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 175 | talent | talent 6 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 176 | talent | talent 7 |  | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 177 | active | talent 8 |  | 0.0 | 2 | 2 | 3 | 3 | 3 |
| 178 | talent | talent 16 |  | 0.0 | 3 | 3 | 25 | 25 | 2 |
| 179 | talent | talent 12 |  | 0.0 | 2 | 2 | 10 | 10 | 2 |
| 180 | active | talent 9 |  | 0.0 | 2 | 2 | 8 | 8 | 3 |
| 181 | talent | talent 17 |  | 0.0 | 3 | 3 | 25 | 25 | 2 |
| 182 | talent | talent 13 |  | 0.0 | 2 | 2 | 10 | 10 | 2 |
| 183 | active | talent 10 |  | 0.0 | 2 | 2 | 14 | 14 | 3 |
| 184 | talent | talent 18 |  | 0.0 | 3 | 3 | 25 | 25 | 2 |
| 185 | talent | talent 14 |  | 0.0 | 2 | 2 | 10 | 10 | 2 |
| 186 | active | talent 11 |  | 0.0 | 2 | 2 | 20 | 20 | 3 |
| 187 | talent | talent 19 |  | 0.0 | 3 | 3 | 25 | 25 | 2 |
| 188 | talent | talent 15 |  | 0.0 | 2 | 2 | 10 | 10 | 2 |
| 189 | art | slot 0 | Vitality | 3.2 | 7 | 7 | 1 | 3 | 1 |
| 190 | art | slot 1 | Vitality | 4.8 | 10 | 10 | 1 | 3 | 1 |
| 191 | art | slot 2 | Vitality | 7.5 | 10 | 10 | 1 | 3 | 1 |
| 192 | art | slot 3 | Vitality | 9.8 | 13 | 13 | 1 | 3 | 1 |
| 193 | art | slot 4 | Vitality | 11.6 | 13 | 13 | 1 | 3 | 1 |
| 194 | art | slot 5 | Might | 3.2 | 6 | 6 | 1 | 3 | 1 |
| 195 | art | slot 6 | Might | 4.8 | 10 | 10 | 1 | 3 | 1 |
| 196 | art | slot 7 | Might | 7.5 | 10 | 10 | 1 | 3 | 1 |
| 197 | art | slot 8 | Might | 9.8 | 13 | 13 | 1 | 3 | 1 |
| 198 | art | slot 9 | Might | 11.6 | 13 | 13 | 1 | 3 | 1 |
| 199 | art | slot 10 | Precision | 3.2 | 7 | 7 | 1 | 3 | 1 |
| 200 | art | slot 11 | Precision | 4.8 | 10 | 10 | 1 | 3 | 1 |
| 201 | art | slot 12 | Precision | 7.5 | 10 | 10 | 1 | 3 | 1 |
| 202 | art | slot 13 | Precision | 9.8 | 13 | 13 | 1 | 3 | 1 |
| 203 | art | slot 14 | Precision | 11.6 | 13 | 13 | 1 | 3 | 1 |
| 204 | art | slot 15 | Arcana | 3.2 | 7 | 7 | 1 | 3 | 1 |
| 205 | art | slot 16 | Arcana | 4.8 | 10 | 10 | 1 | 3 | 1 |
| 206 | art | slot 17 | Arcana | 7.5 | 10 | 10 | 1 | 3 | 1 |
| 207 | art | slot 18 | Arcana | 9.8 | 13 | 13 | 1 | 3 | 1 |
| 208 | art | slot 19 | Arcana | 11.6 | 13 | 13 | 1 | 3 | 1 |
| 209 | art | slot 20 | Guard | 3.2 | 6 | 6 | 1 | 3 | 1 |
| 210 | art | slot 21 | Guard | 4.8 | 10 | 10 | 1 | 3 | 1 |
| 211 | art | slot 22 | Guard | 7.5 | 10 | 10 | 1 | 3 | 1 |
| 212 | art | slot 23 | Guard | 9.8 | 13 | 13 | 1 | 3 | 1 |
| 213 | art | slot 24 | Guard | 11.6 | 13 | 13 | 1 | 3 | 1 |
| 214 | art | slot 25 | Shadow | 3.2 | 7 | 7 | 1 | 3 | 1 |
| 215 | art | slot 26 | Shadow | 4.8 | 10 | 10 | 1 | 3 | 1 |
| 216 | art | slot 27 | Shadow | 7.5 | 10 | 10 | 1 | 3 | 1 |
| 217 | art | slot 28 | Shadow | 9.8 | 13 | 13 | 1 | 3 | 1 |
| 218 | art | slot 29 | Shadow | 11.6 | 13 | 13 | 1 | 3 | 1 |

</details>

<!-- WEBAUDIT-BEFORE:END -->

## The level curve of the web (20/12/2026, branch wt/rpg)

The web is now data (`tools/web_layout.py` writes `data/noctis/web/layout.json`, `Web.java` reads it) and the gate of every node is a function of its ring and kind, not a table: `gate = max(1, floor(0.55 * ring^2 + 0.5))`, plus 2 for a notable. Arts keep the Blood Level of the art they hold. A node also asks for the nodes named in `Web.REQ` (talents with two parents, a third power needs the first, an upgrade needs its power). Every spoke starts with a free-standing hub node at ring 0, level 1, joined to the Origin, so a level 1 character can walk into any of the six spokes; the pact talents live in one wedge of the core and the four innate powers stand on four spokes at the ring that matches their level.

| Tier | Rings | Blood Levels | What is there | Stage |
|---|---|---|---|---|
| 0 Origin and core | hubs, talents | 1 to 12 | the six hubs, the first pact talents (T0 and T2 at level 1), the first power at level 3 | Overworld, first oath |
| 1 | 1 to 3 | 1 to 6 | first minors, the first art seals (level 3), the first notable (level 6) | Overworld |
| 2 | 4 to 7 | 9 to 30 | notables, the seals of levels 9, 18 and 28, powers 2 to 4, upgrades | Overworld, Nether |
| 3 | 8 to 10 | 35 to 55 | the second notable of every spoke, the level 41 seals, the 12 boons | End, Gehena doors |
| 4 | 11 | 67 | the six keystones | Gehena |

Points: `earned(L) = 4 + 2 L + L / 5` (6 at level 1, 224 at the cap), stat values scaled by 0.7 so that the total power at a level is the old economy within 2 percent. A build can take 218 nodes (225 minus the Origin, the five empty seals and the free innate form), so the whole web is reachable only near the cap: 50 percent of it at level 50, 71 percent at level 70, all of it at level 100. The generated block below prints points per level against the nodes that are open at that level.

Measured after (GameTest dump, 13 builds): MONO 0, GATELESS 0 (before 120), BUDGET 0 (96), KEYSTONE 0 (6), ART_RANK 0 (12), DEAD_END 0, UNREACHABLE 0. EARLY_LOCK 3: the two general talents G12 and G13 ask level 8 at three links from the Origin, inside the core wedge, named in the tooltip. ART_DEPTH 26 and WASTE 14 remain, and are honest limits: the outermost seal ring is worth level 41 and holds the arts of level 45, 50 and 60 (the forms), whose own level gates them; and every build has five seals with no art (a bloodline holds 25 arts for 30 seals).

<!-- WEBAUDIT-AFTER:BEGIN (generated by tools/web_audit.py) -->

Generated by `tools/web_audit.py` from the real Java data (`WebAuditDump`, GameTest). 224 nodes, 218 takeable by a character that has sworn an Oath (the rest are empty seals of other builds).

#### Contradictions found (after)

| Flag | Count | Meaning | Examples |
|---|---|---|---|
| MONO | 0 | gate lower than the road to the node |  |
| EARLY_LOCK | 3 | gate 8+ within three links of the Origin | #146 talent gate 8 at depth 3; #147 talent gate 8 at depth 3 |
| GATELESS | 0 | ring 4 or deeper with gate 1 |  |
| BUDGET | 0 | points to reach exceed points earned at the gate level: the budget, not the gate, decides |  |
| ART_DEPTH | 26 | seal ring is worth a level more than 12 away from the art, or the road to the seal is over 4 levels above the art | 1/vesper art endless_night level 60 sits at ring 8.6 (worth level 41), road needs 60; 1/vesper art ancient_form level 60 sits at ring 8.6 (worth level 41), road needs 60 |
| ART_RANK | 0 | arts do not sit deeper as their level rises (rank correlation under 0.8) |  |
| DEAD_END | 0 | plain minor node that leads nowhere |  |
| UNREACHABLE | 0 | no walk from the Origin, or opens above the cap |  |
| WASTE | 14 | empty seals and unspendable or missing points | 1/vesper: 5 empty art seals; 1/strigoi: 5 empty art seals |
| KEYSTONE | 0 | keystone opening before level 60 or before its road is affordable |  |

#### Nodes by ring

| Ring | Nodes | Kinds | Gate (min / median / max) | Road gate (max) | Points to reach (min) |
|---|---|---|---|---|---|
| 0 | 6 | 6 minor | 1 / 1 / 1 | 1 | 1 |
| 1 | 8 | 6 minor, 2 talent | 1 / 1 / 1 | 1 | 1 |
| 2 | 27 | 18 minor, 6 art, 2 talent, 1 active | 1 / 3 / 3 | 3 | 2 |
| 3 | 27 | 18 minor, 6 notable, 3 talent | 5 / 5 / 6 | 6 | 2 |
| 4 | 15 | 6 notable, 6 art, 2 talent, 1 active | 1 / 8 / 11 | 11 | 3 |
| 5 | 23 | 18 minor, 3 talent, 2 active | 12 / 15 / 16 | 16 | 3 |
| 6 | 32 | 18 minor, 6 notable, 6 art, 2 active | 1 / 20 / 20 | 20 | 6 |
| 7 | 26 | 18 minor, 6 art, 2 active | 1 / 29 / 30 | 30 | 7 |
| 8 | 12 | 12 notable | 34 / 37 / 37 | 37 | 9 |
| 9 | 24 | 18 minor, 6 art | 1 / 45 / 45 | 45 | 10 |
| 10 | 18 | 12 boon, 6 minor | 55 / 55 / 55 | 55 | 11 |
| 11 | 6 | 6 keystone | 67 / 67 / 67 | 67 | 12 |

#### Nodes by kind

| Kind | Nodes | Gate range | Ring range | Depth range (links from the Origin) |
|---|---|---|---|---|
| minor | 126 | 1 to 55 | 0.0 to 10.0 | 1 to 11 |
| notable | 30 | 6 to 37 | 2.6 to 8.0 | 5 to 11 |
| keystone | 6 | 67 to 67 | 11.0 to 11.0 | 12 to 12 |
| boon | 12 | 55 to 55 | 10.0 to 10.0 | 11 to 11 |
| talent | 12 | 1 to 12 | 1.4 to 4.7 | 1 to 4 |
| active | 8 | 3 to 30 | 2.3 to 7.4 | 4 to 9 |
| art | 30 | 1 to 1 | 2.3 to 8.6 | 4 to 10 |

#### Points against the web

| Blood Level | Points earned | Of the web (takeable nodes) | New points this level | Gate-open nodes |
|---|---|---|---|---|
| 1 | 6 | 3% | +6 | 14 of 194 |
| 2 | 8 | 4% | +2 | 20 of 194 |
| 3 | 10 | 4% | +2 | 35 of 194 |
| 5 | 15 | 7% | +5 | 54 of 194 |
| 8 | 21 | 9% | +6 | 65 of 194 |
| 10 | 26 | 12% | +5 | 65 of 194 |
| 15 | 37 | 17% | +11 | 88 of 194 |
| 18 | 43 | 19% | +6 | 95 of 194 |
| 20 | 48 | 21% | +5 | 120 of 194 |
| 25 | 59 | 26% | +11 | 121 of 194 |
| 28 | 65 | 29% | +6 | 127 of 194 |
| 30 | 70 | 31% | +5 | 140 of 194 |
| 40 | 92 | 41% | +22 | 152 of 194 |
| 50 | 114 | 51% | +22 | 170 of 194 |
| 55 | 125 | 56% | +11 | 188 of 194 |
| 60 | 136 | 61% | +11 | 188 of 194 |
| 70 | 158 | 71% | +22 | 194 of 194 |
| 80 | 180 | 80% | +22 | 194 of 194 |
| 90 | 202 | 90% | +22 | 194 of 194 |
| 100 | 224 | 100% | +22 | 194 of 194 |

#### Arts against their seals

| Build | Arts | Empty seals | Rank correlation (level against road) |
|---|---|---|---|
| 1 / vesper | 25 | 5 | 1.00 |
| 1 / strigoi | 25 | 5 | 1.00 |
| 1 / lilin | 25 | 5 | 1.00 |
| 1 / draugr | 25 | 5 | 1.00 |
| 2 / frost | 25 | 5 | 1.00 |
| 2 / moonhowl | 25 | 5 | 1.00 |
| 2 / bloodmaw | 25 | 5 | 1.00 |
| 2 / thornhide | 25 | 5 | 1.00 |
| 2 / bjorn | 25 | 5 | 1.00 |
| 3 / dawn | 25 | 5 | 1.00 |
| 3 / gunwarden | 25 | 5 | 1.00 |
| 3 / arcanum | 25 | 5 | 1.00 |
| 3 / nightblade | 25 | 5 | 1.00 |

<details><summary>Every node</summary>

| # | Kind | Name | Spoke | Ring | Depth | Points to reach | Gate | Road gate | Links |
|---|---|---|---|---|---|---|---|---|---|
| 0 | origin | Origin |  | 0.0 | 0 | 0 | 1 | 1 | 8 |
| 1 | minor |  | Vitality | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 2 | minor |  | Vitality | 1.0 | 2 | 2 | 1 | 1 | 2 |
| 3 | minor |  | Vitality | 2.0 | 3 | 3 | 2 | 2 | 4 |
| 4 | minor |  | Vitality | 3.0 | 4 | 4 | 5 | 5 | 5 |
| 5 | notable | Thick Blood | Vitality | 4.0 | 5 | 5 | 11 | 11 | 2 |
| 6 | minor |  | Vitality | 5.0 | 6 | 6 | 14 | 14 | 4 |
| 7 | minor |  | Vitality | 6.0 | 7 | 7 | 20 | 20 | 4 |
| 8 | minor |  | Vitality | 7.0 | 8 | 8 | 27 | 27 | 4 |
| 9 | notable | Ancient Heart | Vitality | 8.0 | 9 | 9 | 37 | 37 | 2 |
| 10 | minor |  | Vitality | 9.0 | 10 | 10 | 45 | 45 | 6 |
| 11 | minor |  | Vitality | 10.0 | 11 | 11 | 55 | 55 | 2 |
| 12 | keystone | Undying Blood | Vitality | 11.0 | 12 | 12 | 67 | 67 | 1 |
| 13 | minor |  | Might | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 14 | minor |  | Might | 1.0 | 2 | 2 | 1 | 1 | 2 |
| 15 | minor |  | Might | 2.0 | 3 | 3 | 2 | 2 | 4 |
| 16 | minor |  | Might | 3.0 | 4 | 4 | 5 | 5 | 5 |
| 17 | notable | Brutality | Might | 4.0 | 5 | 5 | 11 | 11 | 2 |
| 18 | minor |  | Might | 5.0 | 6 | 6 | 14 | 14 | 4 |
| 19 | minor |  | Might | 6.0 | 7 | 7 | 20 | 20 | 4 |
| 20 | minor |  | Might | 7.0 | 8 | 8 | 27 | 27 | 3 |
| 21 | notable | Butcher's Rhythm | Might | 8.0 | 9 | 9 | 37 | 37 | 2 |
| 22 | minor |  | Might | 9.0 | 10 | 10 | 45 | 45 | 6 |
| 23 | minor |  | Might | 10.0 | 11 | 11 | 55 | 55 | 2 |
| 24 | keystone | Executioner | Might | 11.0 | 12 | 12 | 67 | 67 | 1 |
| 25 | minor |  | Precision | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 26 | minor |  | Precision | 1.0 | 2 | 2 | 1 | 1 | 2 |
| 27 | minor |  | Precision | 2.0 | 3 | 3 | 2 | 2 | 4 |
| 28 | minor |  | Precision | 3.0 | 4 | 4 | 5 | 5 | 5 |
| 29 | notable | Steady Aim | Precision | 4.0 | 5 | 5 | 11 | 11 | 2 |
| 30 | minor |  | Precision | 5.0 | 6 | 6 | 14 | 14 | 4 |
| 31 | minor |  | Precision | 6.0 | 7 | 7 | 20 | 20 | 4 |
| 32 | minor |  | Precision | 7.0 | 8 | 8 | 27 | 27 | 4 |
| 33 | notable | Eagle Eye | Precision | 8.0 | 9 | 9 | 37 | 37 | 2 |
| 34 | minor |  | Precision | 9.0 | 10 | 10 | 45 | 45 | 6 |
| 35 | minor |  | Precision | 10.0 | 11 | 11 | 55 | 55 | 2 |
| 36 | keystone | Deadeye | Precision | 11.0 | 12 | 12 | 67 | 67 | 1 |
| 37 | minor |  | Arcana | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 38 | minor |  | Arcana | 1.0 | 2 | 2 | 1 | 1 | 2 |
| 39 | minor |  | Arcana | 2.0 | 3 | 3 | 2 | 2 | 4 |
| 40 | minor |  | Arcana | 3.0 | 4 | 4 | 5 | 5 | 6 |
| 41 | notable | Sanguine Font | Arcana | 4.0 | 5 | 5 | 11 | 11 | 2 |
| 42 | minor |  | Arcana | 5.0 | 6 | 6 | 14 | 14 | 4 |
| 43 | minor |  | Arcana | 6.0 | 7 | 7 | 20 | 20 | 4 |
| 44 | minor |  | Arcana | 7.0 | 8 | 8 | 27 | 27 | 4 |
| 45 | notable | Old Words | Arcana | 8.0 | 9 | 9 | 37 | 37 | 2 |
| 46 | minor |  | Arcana | 9.0 | 10 | 10 | 45 | 45 | 6 |
| 47 | minor |  | Arcana | 10.0 | 11 | 11 | 55 | 55 | 2 |
| 48 | keystone | Overflow | Arcana | 11.0 | 12 | 12 | 67 | 67 | 1 |
| 49 | minor |  | Guard | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 50 | minor |  | Guard | 1.0 | 2 | 2 | 1 | 1 | 2 |
| 51 | minor |  | Guard | 2.0 | 3 | 3 | 2 | 2 | 4 |
| 52 | minor |  | Guard | 3.0 | 4 | 4 | 5 | 5 | 5 |
| 53 | notable | Bulwark | Guard | 4.0 | 5 | 5 | 11 | 11 | 3 |
| 54 | minor |  | Guard | 5.0 | 6 | 6 | 14 | 14 | 3 |
| 55 | minor |  | Guard | 6.0 | 7 | 7 | 20 | 20 | 4 |
| 56 | minor |  | Guard | 7.0 | 8 | 8 | 27 | 27 | 4 |
| 57 | notable | Ward of Iron | Guard | 8.0 | 9 | 9 | 37 | 37 | 2 |
| 58 | minor |  | Guard | 9.0 | 10 | 10 | 45 | 45 | 6 |
| 59 | minor |  | Guard | 10.0 | 11 | 11 | 55 | 55 | 2 |
| 60 | keystone | Iron Covenant | Guard | 11.0 | 12 | 12 | 67 | 67 | 1 |
| 61 | minor |  | Shadow | 0.0 | 1 | 1 | 1 | 1 | 2 |
| 62 | minor |  | Shadow | 1.0 | 2 | 2 | 1 | 1 | 2 |
| 63 | minor |  | Shadow | 2.0 | 3 | 3 | 2 | 2 | 4 |
| 64 | minor |  | Shadow | 3.0 | 4 | 4 | 5 | 5 | 5 |
| 65 | notable | Night Runner | Shadow | 4.0 | 5 | 5 | 11 | 11 | 2 |
| 66 | minor |  | Shadow | 5.0 | 6 | 6 | 14 | 14 | 4 |
| 67 | minor |  | Shadow | 6.0 | 7 | 7 | 20 | 20 | 4 |
| 68 | minor |  | Shadow | 7.0 | 8 | 8 | 27 | 27 | 4 |
| 69 | notable | Leech | Shadow | 8.0 | 9 | 9 | 37 | 37 | 2 |
| 70 | minor |  | Shadow | 9.0 | 10 | 10 | 45 | 45 | 6 |
| 71 | minor |  | Shadow | 10.0 | 11 | 11 | 55 | 55 | 2 |
| 72 | keystone | Bloodrush | Shadow | 11.0 | 12 | 12 | 67 | 67 | 1 |
| 73 | minor |  | Vitality | 2.2 | 4 | 4 | 3 | 3 | 2 |
| 74 | minor |  | Vitality | 2.4 | 5 | 5 | 3 | 3 | 2 |
| 75 | notable | Iron Veins | Vitality | 2.6 | 6 | 6 | 6 | 6 | 1 |
| 76 | minor |  | Vitality | 5.2 | 7 | 7 | 15 | 15 | 2 |
| 77 | minor |  | Vitality | 5.4 | 8 | 8 | 16 | 16 | 2 |
| 78 | notable | Deathless | Vitality | 5.6 | 9 | 9 | 19 | 19 | 1 |
| 79 | minor |  | Vitality | 7.2 | 9 | 9 | 29 | 29 | 3 |
| 80 | minor |  | Vitality | 7.4 | 10 | 10 | 30 | 30 | 2 |
| 81 | notable | Red Harvest | Vitality | 7.6 | 11 | 11 | 34 | 34 | 1 |
| 82 | minor |  | Might | 2.2 | 4 | 4 | 3 | 3 | 2 |
| 83 | minor |  | Might | 2.4 | 5 | 5 | 3 | 3 | 2 |
| 84 | notable | Heavy Hand | Might | 2.6 | 6 | 6 | 6 | 6 | 1 |
| 85 | minor |  | Might | 5.2 | 7 | 7 | 15 | 15 | 3 |
| 86 | minor |  | Might | 5.4 | 8 | 8 | 16 | 16 | 2 |
| 87 | notable | Bloodlust | Might | 5.6 | 9 | 9 | 19 | 19 | 1 |
| 88 | minor |  | Might | 7.2 | 9 | 9 | 29 | 29 | 3 |
| 89 | minor |  | Might | 7.4 | 10 | 10 | 30 | 30 | 2 |
| 90 | notable | Cleaver | Might | 7.6 | 11 | 11 | 34 | 34 | 1 |
| 91 | minor |  | Precision | 2.2 | 4 | 4 | 3 | 3 | 2 |
| 92 | minor |  | Precision | 2.4 | 5 | 5 | 3 | 3 | 2 |
| 93 | notable | Silver Rain | Precision | 2.6 | 6 | 6 | 6 | 6 | 1 |
| 94 | minor |  | Precision | 5.2 | 7 | 7 | 15 | 15 | 2 |
| 95 | minor |  | Precision | 5.4 | 8 | 8 | 16 | 16 | 2 |
| 96 | notable | Long Shadow | Precision | 5.6 | 9 | 9 | 19 | 19 | 1 |
| 97 | minor |  | Precision | 7.2 | 9 | 9 | 29 | 29 | 3 |
| 98 | minor |  | Precision | 7.4 | 10 | 10 | 30 | 30 | 2 |
| 99 | notable | Killshot | Precision | 7.6 | 11 | 11 | 34 | 34 | 1 |
| 100 | minor |  | Arcana | 2.2 | 4 | 4 | 3 | 3 | 2 |
| 101 | minor |  | Arcana | 2.4 | 5 | 5 | 3 | 3 | 2 |
| 102 | notable | Deep Well | Arcana | 2.6 | 6 | 6 | 6 | 6 | 1 |
| 103 | minor |  | Arcana | 5.2 | 7 | 7 | 15 | 15 | 2 |
| 104 | minor |  | Arcana | 5.4 | 8 | 8 | 16 | 16 | 2 |
| 105 | notable | Black Litany | Arcana | 5.6 | 9 | 9 | 19 | 19 | 1 |
| 106 | minor |  | Arcana | 7.2 | 9 | 9 | 29 | 29 | 3 |
| 107 | minor |  | Arcana | 7.4 | 10 | 10 | 30 | 30 | 2 |
| 108 | notable | Hex Weaver | Arcana | 7.6 | 11 | 11 | 34 | 34 | 1 |
| 109 | minor |  | Guard | 2.2 | 4 | 4 | 3 | 3 | 2 |
| 110 | minor |  | Guard | 2.4 | 5 | 5 | 3 | 3 | 2 |
| 111 | notable | Stone Skin | Guard | 2.6 | 6 | 6 | 6 | 6 | 1 |
| 112 | minor |  | Guard | 5.2 | 7 | 7 | 15 | 15 | 3 |
| 113 | minor |  | Guard | 5.4 | 8 | 8 | 16 | 16 | 2 |
| 114 | notable | Unyielding | Guard | 5.6 | 9 | 9 | 19 | 19 | 1 |
| 115 | minor |  | Guard | 7.2 | 9 | 9 | 29 | 29 | 3 |
| 116 | minor |  | Guard | 7.4 | 10 | 10 | 30 | 30 | 2 |
| 117 | notable | Rampart | Guard | 7.6 | 11 | 11 | 34 | 34 | 1 |
| 118 | minor |  | Shadow | 2.2 | 4 | 4 | 3 | 3 | 3 |
| 119 | minor |  | Shadow | 2.4 | 5 | 5 | 3 | 3 | 2 |
| 120 | notable | Swift Death | Shadow | 2.6 | 6 | 6 | 6 | 6 | 1 |
| 121 | minor |  | Shadow | 5.2 | 7 | 7 | 15 | 15 | 2 |
| 122 | minor |  | Shadow | 5.4 | 8 | 8 | 16 | 16 | 2 |
| 123 | notable | Gloaming | Shadow | 5.6 | 9 | 9 | 19 | 19 | 1 |
| 124 | minor |  | Shadow | 7.2 | 9 | 9 | 29 | 29 | 3 |
| 125 | minor |  | Shadow | 7.4 | 10 | 10 | 30 | 30 | 2 |
| 126 | notable | Quickening | Shadow | 7.6 | 11 | 11 | 34 | 34 | 1 |
| 127 | boon | Undying Pulse | Vitality | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 128 | boon | Lifeblood | Vitality | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 129 | boon | Iron Sinew | Might | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 130 | boon | Inner Beast | Might | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 131 | boon | Night Eyes | Precision | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 132 | boon | Quick Hands | Precision | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 133 | boon | Sun's Denial | Arcana | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 134 | boon | Deep Lungs | Arcana | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 135 | boon | Ward | Guard | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 136 | boon | Unburnt | Guard | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 137 | boon | Fleet | Shadow | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 138 | boon | Light Step | Shadow | 10.0 | 11 | 11 | 55 | 55 | 1 |
| 139 | talent | talent 0 |  | 1.4 | 1 | 1 | 1 | 1 | 3 |
| 140 | talent | talent 2 |  | 1.4 | 1 | 1 | 1 | 1 | 3 |
| 141 | talent | talent 1 |  | 2.3 | 2 | 2 | 3 | 3 | 3 |
| 142 | talent | talent 3 |  | 2.3 | 2 | 2 | 3 | 3 | 3 |
| 143 | talent | talent 6 |  | 3.0 | 2 | 2 | 5 | 5 | 3 |
| 144 | talent | talent 4 |  | 3.3 | 3 | 3 | 6 | 6 | 2 |
| 145 | talent | talent 5 |  | 3.3 | 3 | 3 | 6 | 6 | 1 |
| 146 | talent | talent 12 |  | 3.8 | 3 | 3 | 8 | 8 | 2 |
| 147 | talent | talent 13 |  | 3.8 | 3 | 3 | 8 | 8 | 2 |
| 148 | talent | talent 7 |  | 4.7 | 3 | 3 | 12 | 12 | 2 |
| 149 | talent | talent 14 |  | 4.7 | 4 | 4 | 12 | 12 | 1 |
| 150 | talent | talent 15 |  | 4.7 | 4 | 4 | 12 | 12 | 1 |
| 151 | minor |  | Vitality | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 152 | minor |  | Might | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 153 | minor |  | Vitality | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 154 | minor |  | Might | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 155 | minor |  | Vitality | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 156 | minor |  | Might | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 157 | minor |  | Might | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 158 | minor |  | Precision | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 159 | minor |  | Might | 6.0 | 8 | 8 | 20 | 20 | 3 |
| 160 | minor |  | Precision | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 161 | minor |  | Might | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 162 | minor |  | Precision | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 163 | minor |  | Precision | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 164 | minor |  | Arcana | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 165 | minor |  | Precision | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 166 | minor |  | Arcana | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 167 | minor |  | Precision | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 168 | minor |  | Arcana | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 169 | minor |  | Arcana | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 170 | minor |  | Guard | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 171 | minor |  | Arcana | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 172 | minor |  | Guard | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 173 | minor |  | Arcana | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 174 | minor |  | Guard | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 175 | minor |  | Guard | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 176 | minor |  | Shadow | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 177 | minor |  | Guard | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 178 | minor |  | Shadow | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 179 | minor |  | Guard | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 180 | minor |  | Shadow | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 181 | minor |  | Shadow | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 182 | minor |  | Vitality | 3.0 | 5 | 5 | 5 | 5 | 2 |
| 183 | minor |  | Shadow | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 184 | minor |  | Vitality | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 185 | minor |  | Shadow | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 186 | minor |  | Vitality | 9.0 | 11 | 11 | 45 | 45 | 2 |
| 187 | active | talent 8 |  | 2.3 | 4 | 4 | 3 | 3 | 2 |
| 188 | active | talent 16 |  | 4.7 | 5 | 5 | 12 | 12 | 1 |
| 189 | active | talent 9 |  | 3.8 | 5 | 5 | 8 | 8 | 2 |
| 190 | active | talent 17 |  | 5.7 | 6 | 6 | 18 | 18 | 1 |
| 191 | active | talent 10 |  | 5.0 | 6 | 6 | 14 | 14 | 2 |
| 192 | active | talent 18 |  | 6.6 | 7 | 7 | 24 | 24 | 1 |
| 193 | active | talent 11 |  | 6.0 | 8 | 8 | 20 | 20 | 2 |
| 194 | active | talent 19 |  | 7.4 | 9 | 9 | 30 | 30 | 1 |
| 195 | art | slot 0 | Vitality | 2.3 | 4 | 4 | 1 | 2 | 1 |
| 196 | art | slot 5 | Might | 2.3 | 4 | 4 | 1 | 2 | 1 |
| 197 | art | slot 10 | Precision | 2.3 | 4 | 4 | 1 | 2 | 1 |
| 198 | art | slot 15 | Arcana | 2.3 | 4 | 4 | 1 | 2 | 1 |
| 199 | art | slot 20 | Guard | 2.3 | 4 | 4 | 1 | 2 | 1 |
| 200 | art | slot 25 | Shadow | 2.3 | 5 | 5 | 1 | 3 | 1 |
| 201 | art | slot 1 | Vitality | 4.0 | 5 | 5 | 1 | 5 | 1 |
| 202 | art | slot 6 | Might | 4.0 | 5 | 5 | 1 | 5 | 1 |
| 203 | art | slot 11 | Precision | 4.0 | 5 | 5 | 1 | 5 | 1 |
| 204 | art | slot 16 | Arcana | 4.0 | 5 | 5 | 1 | 5 | 1 |
| 205 | art | slot 21 | Guard | 4.0 | 5 | 5 | 1 | 5 | 1 |
| 206 | art | slot 26 | Shadow | 4.0 | 5 | 5 | 1 | 5 | 1 |
| 207 | art | slot 2 | Vitality | 5.7 | 7 | 7 | 1 | 14 | 1 |
| 208 | art | slot 7 | Might | 5.7 | 7 | 7 | 1 | 14 | 1 |
| 209 | art | slot 12 | Precision | 5.7 | 7 | 7 | 1 | 14 | 1 |
| 210 | art | slot 17 | Arcana | 5.7 | 7 | 7 | 1 | 14 | 1 |
| 211 | art | slot 22 | Guard | 5.7 | 8 | 8 | 1 | 15 | 1 |
| 212 | art | slot 27 | Shadow | 5.7 | 7 | 7 | 1 | 14 | 1 |
| 213 | art | slot 3 | Vitality | 7.1 | 9 | 9 | 1 | 27 | 1 |
| 214 | art | slot 8 | Might | 7.1 | 9 | 9 | 1 | 20 | 1 |
| 215 | art | slot 13 | Precision | 7.1 | 9 | 9 | 1 | 27 | 1 |
| 216 | art | slot 18 | Arcana | 7.1 | 9 | 9 | 1 | 27 | 1 |
| 217 | art | slot 23 | Guard | 7.1 | 9 | 9 | 1 | 27 | 1 |
| 218 | art | slot 28 | Shadow | 7.1 | 9 | 9 | 1 | 27 | 1 |
| 219 | art | slot 4 | Vitality | 8.6 | 10 | 10 | 1 | 29 | 1 |
| 220 | art | slot 9 | Might | 8.6 | 10 | 10 | 1 | 29 | 1 |
| 221 | art | slot 14 | Precision | 8.6 | 10 | 10 | 1 | 29 | 1 |
| 222 | art | slot 19 | Arcana | 8.6 | 10 | 10 | 1 | 29 | 1 |
| 223 | art | slot 24 | Guard | 8.6 | 10 | 10 | 1 | 29 | 1 |
| 224 | art | slot 29 | Shadow | 8.6 | 10 | 10 | 1 | 29 | 1 |

</details>

<!-- WEBAUDIT-AFTER:END -->

## Depth round: the 30 hour path, and the layer on top of the Web (22/12/2026, branch wt/rpg2)

Implemented, simulated and unit-tested; not yet played by a person (see docs/TESTING.md "Depth round"). Status words below: **implemented** (in the code and the tests), **simulated** (tools/prog_sim.py, tools/rpg_sim.py), **inferred** (a model reading, not seen in the game), **to test** (needs a person).

### Audit: what the road looked like before the layer (simulated, tools/rpg_sim.py --depth)

Pacing from tools/pacing_sim.py (six kills a minute, the best paying dimension): Blood Level 28 at 3.0 h, 40 at 8.6 h, 50 at 11.7 h, 55 at 14.2 h, 70 at 18.9 h, 90 at 25.0 h, 100 at 28.7 h.

| Finding | Numbers before the layer | Cause |
|---|---|---|
| Dead zones (no new verb for over 1.5 h, identical for the three pacts) | L35 to 40 (3.1 h), L45 to 50 (1.8 h), L50 to 55 (2.6 h), L55 to 60 (1.8 h), **L70 to 90 (6.1 h)** | gates and bosses cluster at 18, 28, 40, 50, 55, 70, 90; the last art opens at level 60, so nothing new for the player from 60 to 100 |
| Spikes | 16 new verbs at level 55 (Gehena opens with its gear, boss and gate), 8 at level 18, 6 at 67 | the same clustering |
| Gear tiers that skip each other | Ascendant (L18) to Exalted (L40): 7.4 h; Exalted to Eternal (L70): 10.2 h; plain gear has no wall and tops out at gehenite (26 armour) under Exalted (28) | tiers are walls of Blood Level, plain sets are side steps |
| Choices that do not matter late | the point bank is 0 all the way to the cap; the share of the open Web taken goes 38% (hour 1), 82% (hour 22), 100% (hour 28); a Bruiser and a Caster share 23% of their nodes at L10, 42% at L30, 69% at L50, 85% at L70, 100% at L100 | 224 points for 219 takeable nodes: at the cap everything is taken, builds converge |
| Dominated builds | **Bruiser** is beaten on fight time and margin by Hybrid 9 times; Dodger 10; Tank 22; Caster 2 (stage boss of the level, L10 to L100) | the vanilla armour cap of 30 wastes Guard past about level 30, boss blows are magic and ignore armour, and Arcana boosts Hybrid on top of Might |
| The three pacts at one level | werewolf Power Level 10 to 14% above vampire and hunter (L10: 5638 vs 4966 and 4828; L100: 34024 vs 32182 and 31974) | the werewolf takes raw damage, the others take lifesteal and ward the rating counts less |
| Boss margins | inside docs/BALANCE.md (vampire 1.22 to 1.33, werewolf 1.35 to 1.55, hunter 1.22 to 1.36) | unchanged by this round (checked by `might_sim.py --check`) |

### What the layer is (implemented)

Source of the numbers: `tools/prog_data.py` writes `data/noctis/progression/{doctrines,glyphs,feats,meta}.json` and the 158 `noctis.prog.*` lines of en_us and pt_br; the game reads them through `ProgData`; `tools/prog_sim.py` and `tools/rpg_sim.py` read the same files. State: one compound `noctis.pg` in the player's persistent data (survives death, relog, clone). Screen: the **Path** (key U, fifth tab of the menus). Payloads: `ProgressNet.State` and `ProgressNet.Act` in the Ledger registrar, registrar string `'20'`.

| Piece | What it does | Bounds |
|---|---|---|
| **Renown** (currency) | paid for the first kill of each boss (12 + level/4), repeat bosses 2, a Nemesis 3, an Elite 1, every fifth level 2, a flawless boss or Nemesis 5, feats; multiplied by the Torment tier. Spent on respecs, on changing a doctrine, on rebinding a glyph, on taking a Paragon point back | cap 999,999; spending never lowers the **rank** (lifetime total) |
| **Ranks** | Unknown, Whispered, Known, Feared, Legend, Mythic at 0, 40, 150, 450, 1,200, 3,000 lifetime Renown; a title in the rank colour before the player's name; ranks 3 and 5 pay a Web point | |
| **Doctrines** | per pact, three tiers (Blood Level 38, 52, 78) of three oaths: 27 in all; each gives and takes in the stats of the Web (a vampire may take speed and crits and lose armour); first pick of a tier is free, a change costs 40, 90, 160 Renown | stat-only (no new verbs); a take stops at zero; Web.stat adds it |
| **Respec cost** | free up to Blood Level 10, then 6 + level Renown; a free token every 20 levels (at most 3) pays one | cooldown unchanged |
| **Glyphs** | what mastery writes into an art: mastery rank 2 opens one slot, rank 5 a second; nine glyphs (pierce, arc, burst, embers, siphon for attacks; surge, quicken, focus, ward for anything); a rebind costs 3 Renown a mastery rank | rider hits go through `Spellcraft.hit` (so power, friend filter, per target ceilings and the hits a second backstop apply) and never trigger a glyph; one ember field per player, 24 in the world, walked every 10 ticks only when not empty |
| **Resonance** | each art in a loadout slot, each Calling of tier 2 or 3 and each pair of worn plain-gear pieces of a spoke gives that spoke a point; the best two spokes with 2, 3 or 4 points pay a small stat | recomputed once a second per player; plain gear sets are tagged to a spoke in `meta.json` |
| **Feats and titles** | 37 data-driven feats (kills, bosses, flawless boss or Nemesis, Gehena in one day, streaks, dimensions, tiers, mastery, glyphs, doctrines, resonance, Paragon, Torment); each pays Renown, eight pay a Web point, 24 give a title | at most 10 Web points from feats and ranks together (`bonusPointCap`), checked by a test |
| **Torment** | from level 55, tiers I to X (a tier opens when a boss or Nemesis falls in the tier below; five levels lift the ceiling): monsters +15% health, bosses +10%, blows taken +5%, Elites +2 points of chance, Renown and Paragon +15% each tier | the **lowest** Torment among the bound players near a spot rules the foes there, so a friend cannot be hurt by a harder tier than they chose |
| **Paragon** | at the level cap all experience becomes ranks (20,000 + 600 a rank); each rank is a point for six tracks of ten ranks (health 0.5, damage 0.8, crit damage 1.6, art power 1.2, armour 0.3, speed 0.4 a rank) | 60 ranks of points at most; never passes the Web's own totals by more than the ceilings simulated below |
| **Power spike** | every tenth Blood Level and every Power Level tier: a title cue, a rising chord, a ring of light, and a chat line with what grew (Power Level, health, damage a hit, speed); the Path screen keeps the Power Level of each tenth level as bars | one burst, no tick effect |

### Calibration (simulated, tools/prog_sim.py, part of `might_sim.py --check`)

Every doctrine option, the Paragon ceiling, the resonance ceiling and Torment run through the same `Player` and `boss_fight` as the bands of docs/BALANCE.md, for the three pacts and the five builds:

- one option moves a boss margin by x0.80 to x1.30 at most; three options (27 sets, five builds) by x0.65 to x1.65;
- no option is beaten by a sibling of its tier for every build, and each is the best at margin, speed or both for at least one build (this took several passes: the first draft let two tank options give regeneration 0.6 to 1.0 a second, x3 to x4 on the margin of a build with no regeneration; it is now 0.1 to 0.15 a second);
- Paragon at its ceiling plus resonance at its ceiling: x1.20 (Bruiser) to x1.26 (Caster) on the margin at level 100;
- Torment X at level 100: the strongest build keeps margins x0.57 (vampire), x0.60 (werewolf), x0.58 (hunter) against the stage boss, with fights of 290 to 330 s; Torment IV is about x1.0. Every tier is harder than the one below.

Boss margins at Torment 0 and with no layer pick are unchanged (`might_sim.py --check` exits 0 with the vampire 1.22 to 1.33, werewolf 1.35 to 1.55 and hunter 1.22 to 1.36 bands).

### After: what the layer fixed, and what it did not (simulated)

- Dead zones: the longest gap without a new verb fell from 6.1 h (L70 to 90) to 3.7 h (L90 to 100), and the count from five to seven shorter ones (all at most 2.4 h except the last). Doctrine tiers sit at 38, 52 and 78 on purpose, inside the old gaps. **Still open**: L90 to 100 (3.7 h): nothing but numbers; the genuine cure is content (a boss or an art) and not mine to add here.
- Choices that matter late: at the cap the Web is still 100% taken, but a character now carries three doctrines that exclude each other, two glyph slots per art, a Torment tier and a spec of Paragon points: the 27 doctrine sets differ by up to x1.5 on a boss margin, so two level 100 vampires are not the same character. **Still open**: respeccing the Web itself stays a cooldown plus Renown, and a 224 point Web is still a full Web.
- Dominated builds: the doctrines are balanced against each other, not the Web's Bruiser/Hybrid gap, which is a property of the Web (armour cap and magic blows). **Still open**: Bruiser is beaten by Hybrid at L10 to L60 in every pact. A fix needs a change to the Guard spoke (turn armour past 30 into toughness or ward) and is left to the owner of the Web; the Bruiser doctrines (Sanguine Tyrant, Bloodmoon Frenzy, Primal Apex, Hand of the Order) narrow it by 5 to 14%.
- Gear tiers: Resonance gives plain sets a reason to be worn (two pieces of a set count a point). **Still open**: the 7.4 h and 10.2 h gaps between Ascendant, Exalted and Eternal are untouched: no upgrade path from plain gear to bloodline tiers and no plain-gear sockets were built in this round.
- The three pacts: doctrines are per pact and differ in kind (vampire trades health and armour for speed, lifesteal and art power; werewolf trades speed and attack speed for health and regeneration; hunter trades health for reach, criticals and cooldown), but the 10 to 14% gap in Power Level between the werewolf and the others is as it was.

<!-- DEPTH:BEGIN (generated by tools/rpg_sim.py --depth) -->
#### The 30 hour path, hour by hour (with the progression layer)

A player who fights six kills a minute in the best paying dimension (tools/pacing_sim.py), takes the cheapest open node of any spoke, and learns the arts of the vampire pact as they open. Points are earned (`4 + 2L + L/5`); open nodes are the nodes whose gate is passed; the bank is the points no open node can take.

| Hour | Blood Level | Points earned | Open nodes (no seals) | Arts open (vampire, vesper) | Bank | Share of the open web taken |
|---|---|---|---|---|---|---|
| 1 | 16 | 39 | 94 | 8 | 0 | 38% |
| 2 | 23 | 54 | 120 | 12 | 0 | 41% |
| 3 | 27 | 63 | 127 | 14 | 0 | 45% |
| 4 | 31 | 72 | 140 | 16 | 0 | 46% |
| 6 | 35 | 81 | 146 | 18 | 0 | 49% |
| 8 | 39 | 89 | 152 | 18 | 0 | 52% |
| 10 | 45 | 103 | 170 | 21 | 0 | 54% |
| 12 | 50 | 114 | 170 | 23 | 0 | 59% |
| 14 | 54 | 122 | 170 | 23 | 0 | 63% |
| 16 | 59 | 133 | 188 | 23 | 0 | 63% |
| 18 | 66 | 149 | 188 | 25 | 0 | 70% |
| 20 | 73 | 164 | 194 | 25 | 0 | 75% |
| 22 | 80 | 180 | 194 | 25 | 0 | 82% |
| 24 | 86 | 193 | 194 | 25 | 0 | 88% |
| 26 | 92 | 206 | 194 | 25 | 0 | 94% |
| 28 | 98 | 219 | 194 | 25 | 0 | 100% |
| 30 | 100 | 224 | 194 | 25 | 5 | 100% |

#### Dead zones: no new verb for more than 1.5 hours

A verb is something the player can do that it could not: a gate, a boss, a gear tier, an art, a keystone or boon, and (with the layer) a doctrine, a Torment tier, a power spike. More nodes of the same kind are numbers, not verbs.

| Pact | From level (hour) | To level (hour) | Hours with nothing new |
|---|---|---|---|
| Vampire | 35 (5.6 h) | 38 (7.2 h) | 1.7 |
| Vampire | 45 (9.9 h) | 50 (11.7 h) | 1.8 |
| Vampire | 52 (12.6 h) | 55 (14.2 h) | 1.7 |
| Vampire | 55 (14.2 h) | 60 (16.1 h) | 1.8 |
| Vampire | 70 (18.9 h) | 78 (21.3 h) | 2.4 |
| Vampire | 85 (23.4 h) | 90 (25.0 h) | 1.6 |
| Vampire | 90 (25.0 h) | 100 (28.7 h) | 3.7 |
| Werewolf | 35 (5.6 h) | 38 (7.2 h) | 1.7 |
| Werewolf | 45 (9.9 h) | 50 (11.7 h) | 1.8 |
| Werewolf | 52 (12.6 h) | 55 (14.2 h) | 1.7 |
| Werewolf | 55 (14.2 h) | 60 (16.1 h) | 1.8 |
| Werewolf | 70 (18.9 h) | 78 (21.3 h) | 2.4 |
| Werewolf | 85 (23.4 h) | 90 (25.0 h) | 1.6 |
| Werewolf | 90 (25.0 h) | 100 (28.7 h) | 3.7 |
| Hunter | 35 (5.6 h) | 38 (7.2 h) | 1.7 |
| Hunter | 45 (9.9 h) | 50 (11.7 h) | 1.8 |
| Hunter | 52 (12.6 h) | 55 (14.2 h) | 1.7 |
| Hunter | 55 (14.2 h) | 60 (16.1 h) | 1.8 |
| Hunter | 70 (18.9 h) | 78 (21.3 h) | 2.4 |
| Hunter | 85 (23.4 h) | 90 (25.0 h) | 1.6 |
| Hunter | 90 (25.0 h) | 100 (28.7 h) | 3.7 |

Spikes (most new verbs at one level, vampire): level 55 (14.2 h): 16, level 18 (1.2 h): 8, level 70 (18.9 h): 7, level 67 (18.1 h): 6.

#### Choices that matter, and builds that do not

| Blood Level | 10 | 30 | 50 | 70 | 100 |
|---|---|---|---|---|---|
| Nodes a Bruiser (Might, Guard) and a Caster (Arcana, Vitality) share | 23% | 42% | 69% | 85% | 100% |

Builds beaten at once on fight time and margin by another build of the same pact (stage boss of the level): **Bruiser** 9 times (Vampire L10 by Hybrid, Werewolf L10 by Hybrid, Hunter L10 by Hybrid, ...); **Dodger** 10 times (Vampire L10 by Caster, Werewolf L10 by Caster, Werewolf L10 by Hybrid, ...); **Tank** 22 times (Vampire L10 by Caster, Werewolf L10 by Caster, Hunter L10 by Caster, ...); **Caster** 2 times (Vampire L60 by Hybrid, Werewolf L60 by Hybrid).

#### The three pacts, same level, same Web (Bruiser)

| Level | Pact | Power Level | Health | Hit | Swings/s | Armour | Ward | Lifesteal | Regen/s | Verbs of its own |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | Vampire | 4966 | 40 | 18.8 | 2.04 | 26.6 | 7% | 5% | 0.3 | night strength, lifesteal, speed |
| 10 | Werewolf | 5638 | 42 | 25.4 | 1.90 | 27.7 | 8% | 0% | 0.6 | rage below half health, claws, regeneration |
| 10 | Hunter | 4828 | 39 | 18.0 | 1.99 | 29.6 | 15% | 0% | 0.3 | reach, criticals, thick skin against the two kinds |
| 30 | Vampire | 10345 | 72 | 40.3 | 2.24 | 30.0 | 9% | 8% | 0.7 | night strength, lifesteal, speed |
| 30 | Werewolf | 11388 | 74 | 52.0 | 2.09 | 30.0 | 10% | 2% | 1.2 | rage below half health, claws, regeneration |
| 30 | Hunter | 10133 | 70 | 37.8 | 2.19 | 30.0 | 19% | 2% | 0.6 | reach, criticals, thick skin against the two kinds |
| 60 | Vampire | 18509 | 94 | 68.5 | 2.55 | 30.0 | 13% | 14% | 1.4 | night strength, lifesteal, speed |
| 60 | Werewolf | 20050 | 96 | 85.7 | 2.40 | 30.0 | 13% | 7% | 2.2 | rage below half health, claws, regeneration |
| 60 | Hunter | 18247 | 90 | 63.2 | 2.51 | 30.0 | 23% | 7% | 1.3 | reach, criticals, thick skin against the two kinds |
| 100 | Vampire | 32182 | 128 | 104.4 | 2.62 | 30.0 | 18% | 21% | 2.2 | night strength, lifesteal, speed |
| 100 | Werewolf | 34024 | 130 | 127.2 | 2.44 | 30.0 | 17% | 12% | 3.4 | rage below half health, claws, regeneration |
| 100 | Hunter | 31974 | 121 | 95.0 | 2.57 | 30.0 | 30% | 12% | 2.0 | reach, criticals, thick skin against the two kinds |

#### Gear tiers against the road

| Wall (Blood Level) | Hour | Tier | Armour points | Hours since the previous tier |
|---|---|---|---|---|
| 1 | 0.0 | Initiate | 15 | 0.0 |
| 6 | 0.1 | Adept | 20 | 0.1 |
| 18 | 1.2 | Ascendant | 24 | 1.1 |
| 40 | 8.6 | Exalted | 28 | 7.4 |
| 70 | 18.9 | Eternal | 32 | 10.2 |

Plain gear has no wall: Frostgold 12, Silver 14, Spirit Iron 17, Moonsteel 19, Sunstone 20, Vermilion 22, Gehenite 26 armour points. It sits under the bloodline tier of the same era (the sums are in docs/GEAR.md), so it is a stepping stone and a socket carrier, never a skip: the first plain set above a tier is Gehenite (26, Blood Level 55 at the earliest), under Exalted (28, wall 40).

<!-- DEPTH:END -->

## Verbs, Guard spoke, Capstone Trials, tempering and grafts (22/12/2026, branch wt/verbs)

Status: implemented, unit-tested in the game test server and simulated. **Not played by a person**; every number below is a simulator's or a design choice until it is.

### Verbs (tiers II and III)

Data: `tools/verb_data.py` -> `doctrines.json` (`verb`), run by `Verbs.java`. A doctrine that carries a verb keeps half of its old numbers (`VERB_STATS` in `tools/prog_data.py`). Damage numbers are base units multiplied by the art power, like an art's. The full list with trigger and text is the guide page `verbs`.

| Pact | Tier II | Tier III |
|---|---|---|
| Vampire | Execute (execution), Retort (counter), Thrall (summon on kill) | Crimson Tide (kill chain), Night Step (dodge), Resonant Blood (on art) |
| Werewolf | Frenzy (kill stacks), Moonwell (stance), Storm Howl (on art) | Apex Pounce (dodge leap), Refuse Death (counter), Call of the Pack (summon) |
| Hunter | Marked Quarry (execution mark), Riposte (sneak counter), Trip Charge (dodge) | Order (alternating blade and shot), Vigil (stance), Trap Field (on art) |

A "dodge" is a sneak tapped while sprinting. No verb scans the world each tick: one flag read per bound player for the dodge, a position check every 5 ticks for stances, everything else from events.

### Verb and glyph calibration (simulated, `python tools/verb_sim.py`, part of `might_sim.py --check`)

- One verb moves a boss margin by x1.00 to x1.29 (band x0.99 to x1.40); a tier II and tier III pair by x1.00 to x1.59 (band up to x1.60). Kill-triggered verbs are worth nothing on a lone boss by design.
- On a pack each verb is worth +8% to +82% of the weapon's output (rough model: four bodies an area, one death every 3 s).
- The USE table of the simulator (how often a dodge or stance is really used) is an assumption.
- Glyphs: on a boss one glyph is at most x1.09 total output, the two best x1.17. On a pack the spreading glyphs add +50% to +80% of an art. Changed numbers: Piercing 60% -> 50%, Arc 40% -> 35%, Burst 30% -> 25%, Embers 12% -> 5% a tick, Surge 25% -> 15% refund, Focus 15% -> 20% cost.

### Signature mechanic: three proposals, one built

1. **Nemesis Grafting** (built): take one trait of a slain Nemesis, strength and weakness both; its clan smells it.
2. Blood Debt: the damage a Nemesis dealt to you is stored and paid back at the next meeting. Rejected: a number nobody sees, and it rewards losing.
3. Battle scars in the world: fights leave ground that both sides later use. Rejected for now: needs world writes and a worldgen-safe cleanup, a poor fit for the budget.

See [NEMESIS](NEMESIS.md) "Grafts".

Captures (preview client, `-PnoctisShowcase=verbs`, staged characters on a flat world): [Crimson Tide](gallery/verbs-crimson-tide.png), [Storm Howl](gallery/verbs-storm-howl.png), [Trap Field](gallery/verbs-trap-field.png), [Mirror of Thirst](gallery/verbs-trial-1.png), [Moon Alpha](gallery/verbs-trial-2.png), [Warden of Ash](gallery/verbs-trial-3.png), [Dawn Judgement](gallery/verbs-dawn-judgement.png), [Red Eclipse](gallery/verbs-red-eclipse.png).

### Capstone Trials (the level 90 to 100 stretch)

`Capstones.java` and `Ultimate.java`. Ranks I, II, III open at 90, 95, 100; a champion (a scaled Fiend, health = the character's own sustained damage x 70, 90 or 110 s) in a ring of 16, with a marked-ground slam and one mechanic per pact. Rank I grants the Ultimate Art (Red Eclipse, Primal Moon, Dawn Judgement), II charges 30% faster, III adds duration or a wave. **Not simulated and not played**: the fight length is set from the damage formula, the difficulty (slam 20% to 32% of health) is a guess. The added play time (three fights with failures, then an ultimate to learn) has not been measured; it does not by itself close the 3.7 h gap of the audit.
## Oblivion (22/12/2026, branch wt/fixes1)

The Elixir of Oblivion ends a character. It clears the pact, bloodline, Blood Level and Blood XP, the Web, learned arts and their mastery, the wheel, the seal, victories, key attunement, any form, and the whole layer on top of the Web (Renown, doctrines, glyphs, feats and their Web points, titles, Paragon, Torment). What the world remembers about the person stays: clan standing, the Compact's bonds, Nemeses, story and dialogue flags, places. Feats can be earned again, which gives nothing extra because what they paid was cleared too. Elder Hearts already absorbed are kept, as before.
