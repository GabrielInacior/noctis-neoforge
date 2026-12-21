# Ores of the realms

Status: implemented 20/12/2026 on branch `wt/ores`; data and textures checked by `tools/ore_check.py` and the `OreTest` GameTest. Nothing here has been played yet: textures were judged on sheets, drops only by loot-table tests, rarity by a generation probe (see TESTING).

Owner request: "variations of gold, diamond, iron and the like in Gehena and in the Limiar, I mean ores". Every vanilla ore family now has a Gehena variant (abyssal slate) and a Limiar variant (gloamstone), with its own silhouette, host dressing, drops and numbers. Vanilla ores are no longer placed in either realm. Properties live in `RealmOres.java` (single source), data in `tools/realm_ores.py`, textures in `tools/tex_realm_ores.py`, placement in `tools/gehena_world.py` and `tools/limiar_world.py`.

## Coverage of the vanilla families

| Vanilla ore | Gehena | Limiar |
|---|---|---|
| Coal | Abyssal Coal Ore | Gloam Coal Ore |
| Copper | Abyssal Copper Ore | Gloam Copper Ore |
| Iron | Abyssal Iron Ore | Spirit Iron Ore |
| Gold | Abyssal Gold Ore | Frostgold Ore |
| Redstone | Abyssal Redstone Ore | Moonlit Redstone Ore |
| Lapis | Abyssal Lapis Ore | Silverroot Lapis Ore |
| Diamond | Abyssal Diamond Ore | Silverroot Diamond Ore |
| Emerald | Abyssal Emerald Ore | Cliff Emerald Ore |
| Nether quartz | Umbral Quartz Ore (older) | Spirit Quartz Ore (older) |
| Nether gold | covered by Abyssal Gold Ore (gold nuggets) | covered by Frostgold Ore (nugget bonus) |
| Ancient debris | Gehenite Ore (older) | none: the Limiar has no tier above Exalted |
| Pact minerals | in the Overworld and the Nether only | Gloam Bloodstone, Moonsteel and Sunstone Ore |

There is no deepslate-style deeper variant: Gehena and the Limiar each have ONE rock under the surface layer (abyssal slate, gloamstone), so there are no depth layers to split. Gehena ores are the deep ones by design (abyssal slate is Gehena's deepslate).

## Table

| Ore | Realm | Hardness | Tool | Light | XP | Drops (per block, Fortune applies to the first item) | Glow layer |
|---|---|---|---|---|---|---|---|
| Abyssal Coal Ore (`abyssal_coal_ore`) | gehena | 5.0 / 6.0 | stone | 2 | 1-4 | 2-3 coal; saltpetre 12% (Fortune III 21%) | yes |
| Abyssal Copper Ore (`abyssal_copper_ore`) | gehena | 5.0 / 6.0 | iron | 0 | 0-0 | 4-7 raw copper | no |
| Abyssal Iron Ore (`abyssal_iron_ore`) | gehena | 5.0 / 6.0 | iron | 0 | 0-1 | 1-2 raw iron | no |
| Abyssal Gold Ore (`abyssal_gold_ore`) | gehena | 5.0 / 6.0 | diamond | 2 | 0-2 | raw gold; 2-5 gold nugget always | yes |
| Abyssal Redstone Ore (`abyssal_redstone_ore`) | gehena | 5.0 / 6.0 | diamond | 2 (lit 9) | 2-6 | 5-7 redstone | yes |
| Abyssal Lapis Ore (`abyssal_lapis_ore`) | gehena | 5.0 / 6.0 | iron | 1 | 3-7 | 6-11 lapis lazuli | yes |
| Abyssal Diamond Ore (`abyssal_diamond_ore`) | gehena | 5.5 / 6.0 | diamond | 3 | 5-9 | diamond; umbral quartz 10% (Fortune III 22%) | yes |
| Abyssal Emerald Ore (`abyssal_emerald_ore`) | gehena | 5.5 / 6.0 | diamond | 2 | 5-9 | 1-2 emerald | yes |
| Gloam Coal Ore (`gloam_coal_ore`) | limiar | 3.5 / 5.0 | wood | 0 | 0-2 | coal; silver nugget 10% (Fortune III 19%) | no |
| Gloam Copper Ore (`gloam_copper_ore`) | limiar | 3.5 / 5.0 | stone | 0 | 0-0 | 3-6 raw copper | no |
| Spirit Iron Ore (`spirit_iron_ore`) | limiar | 3.5 / 5.0 | stone | 2 | 0-0 | raw iron; moonsteel nugget 12% (Fortune III 21%) | yes |
| Frostgold Ore (`frostgold_ore`) | limiar | 3.5 / 5.0 | iron | 0 | 0-1 | raw gold; 1-2 gold nugget always; silver nugget 18% (Fortune III 30%) | no |
| Moonlit Redstone Ore (`moonlit_redstone_ore`) | limiar | 3.5 / 5.0 | iron | 2 (lit 9) | 1-5 | 4-6 redstone; glowstone dust 10% (Fortune III 22%) | yes |
| Silverroot Lapis Ore (`silverroot_lapis_ore`) | limiar | 3.5 / 5.0 | stone | 1 | 2-5 | 5-9 lapis lazuli; amethyst shard 12% (Fortune III 24%) | yes |
| Silverroot Diamond Ore (`silverroot_diamond_ore`) | limiar | 4.0 / 5.0 | iron | 3 | 3-7 | diamond; 1-2 spirit quartz 25% (Fortune III 46%) | yes |
| Cliff Emerald Ore (`cliff_emerald_ore`) | limiar | 4.0 / 5.0 | iron | 1 | 4-8 | emerald; mirror silver 10% (Fortune III 22%) | yes |
| Gloam Bloodstone Ore (`gloam_bloodstone_ore`) | limiar | 3.5 / 5.0 | iron | 4 | 3-7 | bloodstone | no |
| Gloam Moonsteel Ore (`gloam_moonsteel_ore`) | limiar | 3.5 / 5.0 | stone | 4 | 0-0 | raw moonsteel | yes |
| Gloam Sunstone Ore (`gloam_sunstone_ore`) | limiar | 3.5 / 5.0 | iron | 4 | 3-7 | sunstone | yes |

Mining tool: `wood` means any pickaxe, otherwise the named tier or better (`needs_<tier>_tool` tags). All are in `mineable/pickaxe` (`requiresCorrectToolForDrops`). Silk Touch keeps the block. Every ore smelts and blasts (`recipe/smelting`).

## Worldgen (written by the realm generators)

Nominal blocks per chunk = veins x size x (1 - discard), before the vein is cut by air or caves. Heights are in blocks (the realms use `min_y` -64, height 384); `bottom+N` is relative to the world bottom.

| Ore | Feature | Veins per chunk | Size | Discard on air | Height |
|---|---|---|---|---|---|
| `abyssal_coal_ore` | abyssal_coal_ore | 20 | 17 | 0.0 | uniform 0 to 192 |
| `abyssal_copper_ore` | abyssal_copper_ore | 14 | 9 | 0.0 | trapezoid -16 to 112 |
| `abyssal_iron_ore` | abyssal_iron_ore | 10 | 9 | 0.0 | trapezoid -24 to 56 |
| `abyssal_iron_ore` | abyssal_iron_ore_big | 1 in 6 | 26 | 0.1 | uniform -48 to 16 |
| `abyssal_iron_ore` | abyssal_iron_ore_small | 10 | 4 | 0.0 | uniform bottom+0 to 72 |
| `abyssal_gold_ore` | abyssal_gold_ore | 4 | 9 | 0.5 | trapezoid -64 to 32 |
| `abyssal_gold_ore` | abyssal_gold_ore_buried | 3 | 9 | 1.0 | trapezoid -64 to -8 |
| `abyssal_redstone_ore` | abyssal_redstone_ore | 8 | 8 | 0.0 | trapezoid bottom-32 to bottom+32 |
| `abyssal_redstone_ore` | abyssal_redstone_ore_deep | 4 | 8 | 0.0 | uniform bottom+0 to bottom+15 |
| `abyssal_lapis_ore` | abyssal_lapis_ore | 3 | 7 | 0.0 | trapezoid -32 to 32 |
| `abyssal_lapis_ore` | abyssal_lapis_ore_buried | 4 | 7 | 1.0 | uniform bottom+0 to 64 |
| `abyssal_diamond_ore` | abyssal_diamond_ore | 7 | 8 | 0.5 | trapezoid bottom-80 to bottom+80 |
| `abyssal_diamond_ore` | abyssal_diamond_ore_large | 1 in 9 | 12 | 0.7 | trapezoid bottom-80 to bottom+80 |
| `abyssal_emerald_ore` | abyssal_emerald_ore | 6 | 3 | 0.0 | trapezoid -16 to 192 |
| `gloam_coal_ore` | gloam_coal_ore | 18 | 17 | 0.0 | uniform 0 to 160 |
| `gloam_copper_ore` | gloam_copper_ore | 12 | 10 | 0.0 | trapezoid -16 to 112 |
| `spirit_iron_ore` | spirit_iron_ore | 10 | 9 | 0.0 | trapezoid -24 to 56 |
| `spirit_iron_ore` | spirit_iron_ore_big | 1 in 6 | 26 | 0.1 | uniform -48 to 16 |
| `spirit_iron_ore` | spirit_iron_ore_small | 8 | 4 | 0.0 | uniform bottom+0 to 72 |
| `frostgold_ore` | frostgold_ore | 4 | 9 | 0.5 | trapezoid -64 to 32 |
| `frostgold_ore` | frostgold_ore_buried | 3 | 9 | 1.0 | trapezoid -64 to -8 |
| `moonlit_redstone_ore` | moonlit_redstone_ore | 8 | 8 | 0.0 | trapezoid bottom-32 to bottom+32 |
| `moonlit_redstone_ore` | moonlit_redstone_ore_deep | 4 | 8 | 0.0 | uniform bottom+0 to bottom+15 |
| `silverroot_lapis_ore` | silverroot_lapis_ore | 2 | 7 | 0.0 | trapezoid -32 to 32 |
| `silverroot_lapis_ore` | silverroot_lapis_ore_buried | 4 | 7 | 1.0 | uniform bottom+0 to 64 |
| `silverroot_diamond_ore` | silverroot_diamond_ore | 7 | 8 | 0.5 | trapezoid bottom-80 to bottom+80 |
| `silverroot_diamond_ore` | silverroot_diamond_ore_large | 1 in 9 | 12 | 0.7 | trapezoid bottom-80 to bottom+80 |
| `cliff_emerald_ore` | cliff_emerald_ore | 6 | 3 | 0.0 | trapezoid -16 to 192 |
| `gloam_bloodstone_ore` | gloam_bloodstone_ore | 10 | 7 | 0.0 | uniform -54 to 48 |
| `gloam_moonsteel_ore` | gloam_moonsteel_ore | 10 | 7 | 0.0 | uniform -54 to 48 |
| `gloam_sunstone_ore` | gloam_sunstone_ore | 10 | 7 | 0.0 | uniform -54 to 48 |

Emerald is limited to mountain-like biomes (Gehena: Obsidian Spires, Glacier of Sorrow; Limiar: Glass Cliffs, Shrine Downs), like vanilla; every other ore is in every biome of its realm, including the cave biomes. No feature of this list is in an Overworld or Nether biome or modifier (`tools/ore_check.py` fails on a leak).


## Generation probe (OreTest, real chunk generation)

Ore blocks found in 64 chunks (8 x 8) of real generation, per region; nothing of the sort was seen outside its realm and no vanilla ore appeared in any region of either realm.

| Ore | Gehena A (chunk 40,40, flesh maw underground) | Gehena B (-90,130, mountains) | Gehena C (150,-70) |
|---|---|---|---|
| Abyssal Coal | 1837 [0..76] | 15369 [-3..155] | 1973 [26..60] |
| Abyssal Copper | 847 [-7..76] | 4433 [-16..108] | 1115 [34..60] |
| Abyssal Iron | 591 [-63..71] | 3914 [-63..70] | 733 [-63..58] |
| Abyssal Gold | 433 [-63..18] | 992 [-63..22] | 325 [-63..-37] |
| Abyssal Redstone | 1688 [-63..-38] | 1392 [-63..-34] | 1305 [-63..-38] |
| Abyssal Lapis | 267 [-63..62] | 1133 [-63..63] | 224 [-63..58] |
| Abyssal Diamond | 374 [-63..-24] | 456 [-63..10] | 310 [-63..-38] |
| Abyssal Emerald | 0 | 0 | 0 |

| Ore | Limiar (chunk 40,40) |
|---|---|
| Gloam Coal | 9634 [-3..71] |
| Gloam Copper | 4035 [-18..75] |
| Spirit Iron | 5591 [-63..71] |
| Frostgold | 2668 [-62..25] |
| Moonlit Redstone | 2151 [-63..-33] |
| Silverroot Lapis | 1564 [-63..61] |
| Silverroot Diamond | 973 [-63..13] |
| Gloam Bloodstone, Moonsteel, Sunstone | 2826, 2762, 2815 [-57..48] |
| Cliff Emerald | 0 |

Reading the probe:

- Emerald was not found in any probed region: it only forms under four biomes (see above), none of which was in these 64-chunk windows. Its placement is proven by data (the feature is in those biome files and `ore_check.py` passes) but NOT yet seen generated. Treat as unverified.
- Gehena depends heavily on the rock under your feet. Region A sits over the flesh maw cave biome: its rock is `flesh_block`, which hosts no ore by design (`gehena_world.py` removes it from `STONES`), so coal, iron and copper are 5 to 10 times scarcer there (about 29 coal blocks per chunk against 240 in the mountains of region B, and 9 iron against 61). About a quarter of the Gehena underground is flesh maw. A player digging in it finds redstone, diamond and the other deep ores only in the basalt below -24. This is the main thing to watch in a first play: if it feels barren, add `flesh_block` to the ore host tag or give the flesh maw its own vein feature.
- The Limiar rock (moonlime, gloamstone) hosts everything, and counts follow the nominal vein sizes: coal 150 blocks per chunk, iron 87.
- Heights follow the feature JSON: deep ores (diamond, redstone, lapis, gold) stay at or under y 22; coal is at y -3 and above (a vein spreads a few blocks from its origin at y 0).
- The terrain tops out near y 70 outside mountains, so the upper part of the coal, copper and iron ranges (to 192 and 112) only matters under mountains, as in vanilla.

