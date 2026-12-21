# Ores of the realms

Status: implemented 20/12/2026 on branch `wt/ores`; data and textures checked by `tools/ore_check.py` and the `OreTest` GameTest. Nothing here has been played yet: textures were judged on sheets, drops only by loot-table tests, rarity by a generation probe (see TESTING).

Owner request: "variations of gold, diamond, iron and the like in Gehena and in the Limiar, I mean ores". Every vanilla ore family now has a Gehena variant (abyssal slate) and a Limiar variant (gloamstone), with its own drops and numbers. Texture rule (owner, 20/12/2026): "for the ores use the same texture of the ore, for example gold, just change the stone in the background", so every face is the vanilla ore vein, pixel for pixel, on the realm rock (see "Textures" below). Vanilla ores are no longer placed in either realm. Properties live in `RealmOres.java` (single source), data in `tools/realm_ores.py`, textures in `tools/tex_realm_ores2.py`, placement in `tools/gehena_world.py` and `tools/limiar_world.py`.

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
| Abyssal Copper Ore (`abyssal_copper_ore`) | gehena | 5.0 / 6.0 | iron | 0 | 0-0 | 3-5 raw copper | no |
| Abyssal Iron Ore (`abyssal_iron_ore`) | gehena | 5.0 / 6.0 | iron | 0 | 0-1 | 1-2 raw iron | no |
| Abyssal Gold Ore (`abyssal_gold_ore`) | gehena | 5.0 / 6.0 | diamond | 2 | 0-2 | raw gold; 2-5 gold nugget always | yes |
| Abyssal Redstone Ore (`abyssal_redstone_ore`) | gehena | 5.0 / 6.0 | diamond | 2 (lit 9) | 2-6 | 5-7 redstone | yes |
| Abyssal Lapis Ore (`abyssal_lapis_ore`) | gehena | 5.0 / 6.0 | iron | 1 | 3-7 | 6-11 lapis lazuli | yes |
| Abyssal Diamond Ore (`abyssal_diamond_ore`) | gehena | 5.5 / 6.0 | diamond | 3 | 5-9 | diamond; umbral quartz 10% (Fortune III 22%) | yes |
| Abyssal Emerald Ore (`abyssal_emerald_ore`) | gehena | 5.5 / 6.0 | diamond | 2 | 5-9 | 1-2 emerald | yes |
| Gloam Coal Ore (`gloam_coal_ore`) | limiar | 3.5 / 5.0 | wood | 0 | 0-2 | coal; silver nugget 10% (Fortune III 19%) | no |
| Gloam Copper Ore (`gloam_copper_ore`) | limiar | 3.5 / 5.0 | stone | 0 | 0-0 | 2-5 raw copper | no |
| Spirit Iron Ore (`spirit_iron_ore`) | limiar | 3.5 / 5.0 | stone | 2 | 0-0 | raw spirit iron (item `raw_spirit_iron`); moonsteel nugget 12% (Fortune III 21%) | yes |
| Frostgold Ore (`frostgold_ore`) | limiar | 3.5 / 5.0 | iron | 0 | 0-1 | raw frostgold (item `raw_frostgold`); 1-2 frostgold nugget always; silver nugget 18% (Fortune III 30%) | no |
| Moonlit Redstone Ore (`moonlit_redstone_ore`) | limiar | 3.5 / 5.0 | iron | 2 (lit 9) | 1-5 | 4-6 redstone; glowstone dust 10% (Fortune III 22%) | yes |
| Silverroot Lapis Ore (`silverroot_lapis_ore`) | limiar | 3.5 / 5.0 | stone | 1 | 2-5 | 5-9 lapis lazuli; amethyst shard 12% (Fortune III 24%) | yes |
| Silverroot Diamond Ore (`silverroot_diamond_ore`) | limiar | 4.0 / 5.0 | iron | 3 | 3-7 | diamond; spirit quartz 15% (Fortune III 27%) | yes |
| Cliff Emerald Ore (`cliff_emerald_ore`) | limiar | 4.0 / 5.0 | iron | 1 | 4-8 | emerald; mirror silver 10% (Fortune III 22%) | yes |
| Gloam Bloodstone Ore (`gloam_bloodstone_ore`) | limiar | 3.5 / 5.0 | iron | 4 | 3-7 | bloodstone | no |
| Gloam Moonsteel Ore (`gloam_moonsteel_ore`) | limiar | 3.5 / 5.0 | stone | 4 | 0-0 | raw moonsteel | yes |
| Gloam Sunstone Ore (`gloam_sunstone_ore`) | limiar | 3.5 / 5.0 | iron | 4 | 3-7 | sunstone | yes |

Mining tool: `wood` means any pickaxe, otherwise the named tier or better (`needs_<tier>_tool` tags). All are in `mineable/pickaxe` (`requiresCorrectToolForDrops`). Silk Touch keeps the block. Every ore smelts and blasts (`recipe/smelting`).

## Textures: the vanilla vein on the realm rock

Every face is made by `python tools/tex_realm_ores2.py` (no drawing, deterministic): the vanilla ore face is read from the Minecraft client jar (the `deepslate_` family for Gehena, the stone family for the Limiar; the three pact minerals use the mod's own Overworld faces), the vein pixels are found (colour saturation above the rock for every ore but coal, whose dark lumps are found by luminance on the stone face and reused on the deepslate face), their exact vanilla colours are kept and the rock pixels around the vein that vanilla darkens are darkened by the same ratio. The background is the unrolled, untouched `abyssal_slate.png` (Gehena) or `gloamstone.png` (Limiar), so the ore tile is the rock beside it with a vein in it. The glow layer (13 ores) is the brightest 45 percent of the vein pixels; the lit redstone faces (`_on`) are the same vein one step brighter with a red tint on the rock around it and every vein pixel on the glow layer. Legibility pass (21/12/2026): the coal of Gehena (deepslate coal is almost as dark as the slate) keeps the vanilla lump pattern, but the rock on the four sides of each lump is lifted by 60 percent and on its corners by 20 percent with a cool tint, the light pixels of the lumps become cool steel, and three amber ember specks (the same pixels are its glow layer) sit in the lumps; the vein pixels that differ from the rock by delta E 20 or more rose from 8 to 39 and the median edge contrast is 31.7, vanilla's own deepslate coal being 24.4. Spirit iron, gloam copper, silverroot lapis, moonsteel and silverroot diamond keep every vein pixel and darken the shadow ring round it (`TUNE`) so that they stand off the blue-grey gloamstone (median edge contrast 45, 44 and 57; vanilla's own twins on stone 21, 27 and 65). `tools/ore_check.py` now fails a realm ore whose vein has fewer than 36 such pixels. Sheets: `docs/gallery/ores-realms-legibility-2026-12-21.png` (all 19 against the vanilla twin) and `ores-realms-before-after-2026-12-21.png`. Sheet: `docs/gallery/ores-realms-0.3.png` (vanilla twin | ours | ours among eight tiles of its rock | 3 x 3 wall | glow pass).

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
| `abyssal_emerald_ore` | abyssal_emerald_ore | 2 | 3 | 0.0 | under the surface: 2 to 10 blocks |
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
| `cliff_emerald_ore` | cliff_emerald_ore | 2 | 3 | 0.0 | under the surface: 2 to 10 blocks |
| `gloam_bloodstone_ore` | gloam_bloodstone_ore | 10 | 7 | 0.0 | uniform -54 to 48 |
| `gloam_moonsteel_ore` | gloam_moonsteel_ore | 10 | 7 | 0.0 | uniform -54 to 48 |
| `gloam_sunstone_ore` | gloam_sunstone_ore | 10 | 7 | 0.0 | uniform -54 to 48 |

Emerald is limited to mountain-like biomes (Gehena: Obsidian Spires, Glacier of Sorrow; Limiar: Glass Cliffs, Shrine Downs), like vanilla, and its veins are placed from the surface heightmap (2 to 10 blocks under it) because the cave biomes own everything under the surface layer: placed by height, as vanilla does, a probe found 3 blocks in 16 chunks of the highest spire and none under the highest cliff; every other ore is in every biome of its realm, including the cave biomes. No feature of this list is in an Overworld or Nether biome or modifier (`tools/ore_check.py` fails on a leak).


## Host rock (which blocks an ore vein may replace)

- Gehena (`gehena_ore_replaceables`): `abyssal_slate`, `ashen_basalt`, `bloodcoral_rock`, `catacomb_slate`, `cinderslate`, `flesh_block`, `gloomglass`, `gravemire`, `hollowstone`, `ivorite`, `nightstone`, `rimeslate`, `rosestone`, `rust_sandstone`, `saltstone`, `spirestone`, `veinrock`. Every rock of every Gehena biome hosts ore, including `flesh_block`, the rock of the flesh maw (27 percent of the underground by volume): a first version left it out and a probe found 5 to 10 times less coal, iron and copper under the maw.
- Limiar (`limiar_ore_replaceables`): `gloamstone`, `moonlime`, `cobbled_gloamstone`, `polished_gloamstone`, `rooted_loam`. `rooted_loam` is the whole mass of the Silverroot Hollows, so a province of them has ore. `gloam_loam` (the topsoil of every surface and the bulk of the Bone Warrens) is NOT a host, so no ore speckles a hillside; the Warrens keep only their cobbled-stone strata (about a fifth of the volume) as host: they are the poorest Limiar cave on purpose.
- Single-rock hosts of the older gear-ladder ores (`gehena_slate_ore_replaceables`, `gehena_rime_ore_replaceables`, `gehena_salt_ore_replaceables`) are unchanged.

## What the ores feed (economy and gear)

The realm brain (`Economy.java`, `Realm`, `Parties`) never reads an ore item: it simulates five abstract goods per settlement and day (food, blood, steel, silver, relics). The goods turn into items in exactly two places, and the realm ores feed the same items: a robbed caravan (`Parties.robbed`) drops iron ingots for steel, silver ingots for silver and the faction's gem for relics; the truce trade (`Peace.good`) asks the Order for iron ingots. So no ore changes the supply of steel or silver in the simulation (`tools/brain_sim.py` is unchanged by this branch: see docs/BALANCE.md); what the ores change is the player's own route to the same items.

| Realm ore | Item | Where the item goes (existing recipes, none added) |
|---|---|---|
| Abyssal Iron | raw iron, smelts to the vanilla iron ingot | the iron ingot every Noctis recipe, caravan and the Order's trade already use; vanilla tools and armour |
| Spirit Iron | raw spirit iron, smelts to the spirit iron ingot (wt/gear, [GEAR.md](GEAR.md)) | spirit iron tools and armour, blocks, nuggets; the ingot blasts back to a vanilla iron ingot (`iron_ingot_from_*_spirit_iron_ingot`), so the iron route of the economy is unchanged |
| Frostgold | raw frostgold, smelts to the frostgold ingot; 1 to 2 frostgold nuggets | frostgold tools and armour, blocks, nuggets; the ingot blasts back to a vanilla gold ingot |
| Gloam Coal (10%), Frostgold (18%) | silver nugget | 9 nuggets make a Silver Ingot (`silver_ingot_from_nuggets`): Silver Brand, silver shot, silver rings. Far less than the Overworld silver ore (72 raw silver per chunk), so the realms are a supplement, not a shortcut |
| Spirit Iron (12%), Gloam Moonsteel | moonsteel nugget, raw moonsteel | 9 nuggets make Moonsteel (`moonsteel_from_nuggets`): werewolf Initiate and Adept gear, the same tier as the Overworld ore |
| Abyssal Diamond (10%) | umbral quartz | the older Gehena quartz: masonry, clasps, the Exalted template duplication (counts as one of the seven Gehena gems) |
| Silverroot Diamond (15%) | spirit quartz | each Bloodmaw Initiate piece needs one, spirit lamps need four: the dedicated Spirit Quartz Ore stays the main source |
| Abyssal Coal (12%) | saltpetre | gunpowder (`gunpowder_from_saltpetre`), the same item as the Salt of Ashes ore |
| Cliff Emerald (10%) | mirror silver | mirror glass (Limiar) |
| Gloam Bloodstone, Moonsteel, Sunstone | the three pact minerals | the same items as the Overworld ores, so a pact's Initiate and Adept gear can be made from the Limiar alone |

Choices made on review: Gehena copper pays 3 to 5 raw (it was 4 to 7) and Gloam copper 2 to 5 (it was 3 to 6), so the best case with Fortune III is the vanilla 20 raw per block (it was 28); the spirit quartz bonus on Limiar diamond is 15 percent of one (it was 25 percent of one or two), so diamonds no longer substitute for the quartz ore. Nothing was added to the forge, Foundry or smithing recipes: there is no 'realm ingot' item, and creating one would mean new tiers of gear, which docs/PROGRESSION.md does not have.


## Generation probe (OreTest, real chunk generation)

`OreTest` generates real chunks and reads every block. Default run: windows of 4 x 4 chunks, at most 15 s each, six windows (about 30 s in all): Gehena (chunk 40,40, flesh maw underground), Limiar (40,40), then the highest peak found in each realm (a search over a 64-block grid within 3000 blocks; no chunk is generated by the search) where emerald is asserted. `NOCTIS_ORE_RADIUS=4` makes the first two and the third region 8 x 8 chunks (64 chunks, about 20 s each). Nothing of the sort was seen outside its realm and no vanilla ore appeared in any window.

Ore blocks in 64 chunks (8 x 8), Gehena. "Before" is the first version of this table (flesh maw rock hosted no ore); "after" is with `flesh_block` in `gehena_ore_replaceables`:

| Ore | Gehena A (chunk 40,40, flesh maw) before | after | Gehena (-46,46) |
|---|---|---|---|
| Abyssal Coal | 1837 | 8845 | 6147 |
| Abyssal Copper | 847 | 3889 | 2938 |
| Abyssal Iron | 591 | 5290 | 4036 |
| Abyssal Gold | 433 | 2034 | 1832 |
| Abyssal Redstone | 1688 | 1999 | 1738 |
| Abyssal Lapis | 267 | 1669 | 1214 |
| Abyssal Diamond | 374 | 890 | 767 |

Gehena A also holds hemolite 4861, royal garnet 3613, gehenite 20 and saltpetre 7; window (-46,46) holds veil silver 3311.

Limiar, 64 chunks (40,40): Gloam Coal 9613 (before 9634), Gloam Copper 4022 (4035), Spirit Iron 5587 (5591), Frostgold 2668, Moonlit Redstone 2151, Silverroot Lapis 1561, Silverroot Diamond 975, Gloam Bloodstone 2821, Gloam Moonsteel 2758, Gloam Sunstone 2815, spirit quartz 2539, mirror silver 1585. The rock there is mostly moonlime, so the rooted loam and cobbled strata added to `limiar_ore_replaceables` change the counts by a handful only.

Default windows (16 chunks) as asserted by the test, final data:

| Window | Coal | Copper | Iron | Gold | Redstone | Lapis | Diamond | Emerald |
|---|---|---|---|---|---|---|---|---|
| Gehena (40,40) flesh maw | 2455 | 1051 | 1340 | 558 | 569 | 476 | 277 | 0 (not a mountain) |
| Gehena peak (Obsidian Spires, surface y 172) | 4583 | 1177 | 920 | 406 | 428 | 273 | 178 | 8 [y 137..167] |
| Limiar (40,40) | 2470 | 1132 | 1375 | 678 | 536 | 412 | 294 | 0 (not a mountain) |
| Limiar peak (Glass Cliffs, surface y 243) | 5238 | 1274 | 1339 | 650 | 598 | 386 | 257 | 15 [y 187..244] |

(Limiar iron is Spirit Iron, gold is Frostgold, redstone is Moonlit Redstone, lapis is Silverroot Lapis, diamond is Silverroot Diamond; the Limiar windows also hold bloodstone, moonsteel and sunstone 636 to 721 each, mirror silver 366 to 408 and spirit quartz 654 to 899.)

Reading the probe:

- Emerald was NOT generated by the first version (3 blocks in 16 chunks of the highest Gehena spire, none under the highest Limiar cliff): the cave biomes own everything under the surface layer, so a vein origin drawn from a height range almost never lands in a mountain biome column. The emerald features now start from the surface heightmap and move 2 to 10 blocks down, two veins a chunk in the four mountain biomes. Now seen: 8 and 15 blocks in 16 chunks of the highest peaks (about 0.5 to 1 a chunk). That is rare by design (vanilla emerald is rarer than diamond) but it is a count of two peak windows only; not seen in play.
- Gehena rock is not one stone: the flesh maw cave biome is `flesh_block` (27 percent of the underground by the census grid), which first hosted no ore and left coal, iron and copper 5 to 10 times scarcer there. `flesh_block` is now a host (a fleshy ore wall is the look of the realm), so the maw has about as many ores as the other caves.
- Limiar hosts everything on moonlime and gloamstone; counts follow the nominal vein sizes (coal 150 blocks per chunk, iron 87). The Bone Warrens keep a poor host (about one fifth cobbled strata) and `gloam_loam` is deliberately not a host (topsoil: it would speckle hillsides).
- Heights follow the feature JSON: deep ores stay under their feature ranges (diamond, redstone and lapis at or under y 13 to 22 origins, gold up to y 32); coal is at y -3 and above (a vein spreads a few blocks from its origin at y 0).
- The terrain tops out near y 70 outside mountains, so the upper part of the coal, copper and iron ranges (to 192 and 112) only matters under mountains, as in vanilla.

