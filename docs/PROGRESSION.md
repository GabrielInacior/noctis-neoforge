# Ores and the gear ladder • Noctis 0.3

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
