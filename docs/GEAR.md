# Plain gear: tools, metal armour and armour from monsters (wt/gear, 21/12/2026)

The owner's request: the mod had weapons and bloodline armour but no tools of its own (no shovel, pickaxe, axe, hoe), no armour from the ores, no armour from what monsters drop and some missing items for the ores (nuggets, raw lumps, blocks). This page is the survey that was done first, the design, every number, and what is and is not verified. Files: `src/main/java/br/noctis/Gear.java` (the tables and the hooks), `tools/gear.py` (data generator), `tools/tex_tools_gear.py`, `tools/tex_armor_gear.py`, `tools/tex_materials_gear.py` (art), `tools/gear_sheet.py` (review sheets), `tools/gear_check.py` (static check, part of `tools/check.py`), `src/gametest/java/br/noctis/GearTest.java` (inside the required `pactos` test), `tools/guide_src/72_gear_plain.txt` (four Guide pages), `tools/i18n_gear_pt.py` (Portuguese of the tooltip lines).

Status marks used below: **implemented** (in the repository and checked by a test or a script), **observed** (measured by running something), **inferred** (reasoned from code or numbers, not run), **to test** (needs a play session).

## 1. Survey (what existed before this branch)

**Materials.** Overworld: `raw_silver`, `silver_ingot`, `silver_nugget`, `silver_block`, `raw_silver_block` (all with recipes), silver ore and its deepslate twin; `raw_moonsteel`, `moonsteel` (the ingot is the item `moonsteel`), `moonsteel_nugget`, blocks; `bloodstone` and `sunstone` gems and blocks. Nether and Gehena: `cinnabar`, `vermilion_ingot` (4 cinnabar and a gold ingot), `vermilion_block` but **no nugget**; `raw_gehenite`, `gehenite_ingot`, `gehenite_block` but **no nugget**. The two realm metals had **no item of their own**: the 19 realm ores (`RealmOres.java`, `tools/realm_ores.py`) dropped vanilla items. `spirit_iron_ore` gave raw iron and a 12 percent moonsteel nugget, `frostgold_ore` raw gold, 1 to 2 gold nuggets and an 18 percent silver nugget; abyssal and gloam ores drop the vanilla raw items or gems of their vanilla twin (the owner's direction: a vanilla vein in a new host rock).

**Mobs and loot.** Creature drops are the Java table `Spoils.TABLE` (`t("creature", "item:chance", ...)`, called from `Fiends.die`), with a guaranteed trophy per creature (`Spoils.MATERIALS`: vampire fang, beast pelt, grave dust, ectoplasm, rime heart, cursed bone, ember core, zealot's sigil) that `Trinkets` turns into amulets. Bosses drop through `Dread.java`. `Ores.spoils` shows the `LivingDropsEvent` pattern for extra drops of vanilla mobs. There was no armour made of drops.

**Bloodline gear (not touched).** 12 bloodlines of four armour pieces at five tiers (Initiate, Adept, Ascendant, Exalted, Eternal) with a blade each, crossbows, runes and pact walls (`Armory`, `Exclusive`, `Foundry`). Defense by tier: Initiate 15, Adept 20, Ascendant 24, Exalted 28, Eternal 32 points; toughness 0, 2, 3, 4.5, 6 (`Foundry.DEFENSE`, [BALANCE.md](BALANCE.md)). `Might.artGear` and `GearEnergy` give the bloodline gear its power; plain vanilla stats do not enter the Might curve (a hit is Power Level times the art; plain tool damage is the vanilla attribute).

**Creative tabs.** `CreativeTabs.of()` sorts automatically: equippables to Armour, items with a weapon component (every tool) to Arsenal, names that match its `MATERIAL` pattern to Materials. The five new drop items are added to that pattern.

## 2. What was added

Counts: **8 tool materials x 4 tools = 32 tools; 12 armour sets x 4 = 48 pieces (7 ore sets, 5 monster sets); 9 metal items (raw, ingot, nugget of spirit iron and frostgold, the vermilion and gehenite nuggets, the sunstone shard); 5 monster materials; 4 storage blocks and 2 lamps; 94 registered items (94 item icons) and 6 blocks (6 block textures), plus 24 worn layers; and the craft layer of section 2.5: 11 items (3 plain, 6 tonics, 2 shears) and 12 decorative blocks. In all: 105 items and 18 blocks, 123 new registered things.**

### 2.1 Metal items (**implemented**)

| Item | Source |
|---|---|
| `raw_spirit_iron`, `raw_frostgold` | the two realm ores now drop them (`tools/realm_ores.py` `DROPS`; the extras stay: 12 percent moonsteel nugget; 1 to 2 frostgold nuggets and 18 percent silver nugget) |
| `spirit_iron_ingot`, `frostgold_ingot` | smelt or blast the raw lump or the ore (200 and 100 ticks, experience 0.7 and 1.0) |
| `*_nugget` (spirit iron, frostgold, vermilion, gehenite) | 9 from an ingot, 9 make the ingot back; gear of silver, frostgold, spirit iron and vermilion melts to a nugget |
| `spirit_iron_block`, `frostgold_block`, `raw_*_block` | 9 ingots or 9 raw lumps and the reverse recipes; they mine like iron ore blocks (pickaxe, needs a stone pickaxe) |

Vermilion and gehenite already had blocks and recipes. The vanilla iron and gold ingots stay reachable: spirit iron and frostgold ingots blast back into `iron_ingot` and `gold_ingot` (`recipe/smelting/iron_ingot_from_*_spirit_iron_ingot.json`), because Noctis recipes, caravans and the Order's trade use the vanilla ingot (BALANCE.md, "Ores and the economy"). The four old realm-ore smelting files (`iron_ingot_from_*_spirit_iron_ore`, `gold_ingot_from_*_frostgold_ore`) were deleted. The abyssal and gloam ores keep vanilla drops on purpose (see 1).

Tags (**implemented**): `c:ingots/*`, `c:nuggets/*`, `c:raw_materials/*`, `c:storage_blocks/*` for spirit iron, frostgold (and the vermilion and gehenite nuggets); `minecraft:beacon_payment_items` and `beacon_base_blocks` get the new ingots and blocks; frostgold counts as gold for piglins (`piglin_loved`, `piglin_safe_armor`).

### 2.2 Tools (**implemented**, numbers **inferred** to be balanced, **to test** in play)

Vanilla pattern: stick and ingot or gem, `minecraft:pickaxes/axes/shovels/hoes` tags (so enchanting, silk touch, the mining loot tags and the repair logic treat them as tools), a `ToolMaterial` with `noctis:incorrect_for_<material>_tool` (a tag that references the vanilla tier tag it matches; for netherite tier the tag is empty). The gehenite tools are made by smithing (Exalted template, the netherite tool, a gehenite ingot), as vanilla netherite is.

| Material | Mines like | Durability | Speed | Damage bonus | Enchant | Axe damage / speed | Repair | Habit |
|---|---|---|---|---|---|---|---|---|
| Frostgold | stone | 110 | 10.5 | 0.5 | 26 | 6.5 / -3.1 | frostgold ingot | none (the fast, fragile one) |
| Silver | iron | 200 | 6.5 | 1.5 | 22 | 7.5 / -3.1 | silver ingot | x1.25 damage to vampires, werewolves and the undead |
| Spirit Iron | iron | 420 | 6.5 | 2 | 14 | 8 / -3.1 | spirit iron ingot | none |
| Vermilion | diamond | 1250 | 8.5 | 3 | 18 | 8.5 / -3 | vermilion ingot | digs 30 percent faster in the Nether |
| Bloodstone | diamond | 1200 | 7.5 | 3.5 | 14 | 9 / -3 | bloodstone | a hit heals 1 health, once a second |
| Moonsteel | diamond | 1400 | 8 | 3 | 16 | 8.5 / -3 | moonsteel | digs 25 percent faster at night and in the Threshold; strikes 15 percent harder under the open night sky (or in the Threshold) |
| Sunstone | diamond | 1300 | 8.5 | 2.5 | 18 | 8 / -3 | sunstone | digs 25 percent faster in daylight with open sky; a strike sets an undead target alight for 3 seconds |
| Gehenite | netherite | 3200 | 11 | 5 | 18 | 11 / -3 | gehenite ingot | fireproof (survives fire and lava) |

Vanilla for comparison: gold 32 / 12 / 0 / 22, stone 131 / 4 / 1 / 5, iron 250 / 6 / 2 / 14, diamond 1561 / 8 / 3 / 10, netherite 2031 / 9 / 4 / 15, copper 190 / 5 / 1 / 13. Frostgold is a gold-speed tool with stone-tier mining and a longer life than gold; silver is a short-lived iron-tier tool (its job is the silver habit); the four gems and vermilion are diamond-tier with less durability than diamond and a small habit each; gehenite is above netherite in every column. Axe damage and speed follow the vanilla totals (wood 6, stone 8, iron 8, diamond 8, netherite 9 at -3.2 to -3.0). The habits are small on purpose (25 to 30 percent on a situation, never a flat multiplier) and none of them touches a Power Level, a Might multiplier or a bloodline art: plain tools do not enter the Might curve (`tools/might_sim.py --check` is unchanged).

Mining tiers are checked by `GearTest` against real blocks (**observed**): every pickaxe mines stone and iron ore; frostgold does not open diamond ore; silver and spirit iron open diamond ore and not obsidian; the diamond tier and gehenite open obsidian and ancient debris.

### 2.2b Moonsteel and sunstone (owner's note, 21/12/2026)

The owner pointed at moonsteel and sunstone as the materials with many possibilities, so both got the whole treatment, not a token tool. Each has: the material itself (moonsteel: raw lump, ingot item `moonsteel`, nugget, block and raw block already existed; sunstone: the gem and its block existed, **new `sunstone_shard`**: one gem breaks into four shards, four make a gem, melted sunstone gear gives shards), four tools (diamond tier), a full armour set (**new sunstone set**, 20 points), melt-down of its gear to nuggets or shards, a **lamp block** (**new** `sunstone_lamp`, light 15, four shards around a glass pane; `moonsteel_lamp`, light 12, four nuggets around a glass pane) and an identity:

| | Moonsteel (night, the Threshold, lightness) | Sunstone (day, fire, light) |
|---|---|---|
| Tools | dig 25 percent faster at night and in the Threshold; hit 15 percent harder under the open night sky | dig 25 percent faster in daylight with open sky; a hit sets an undead target alight (3 s) |
| Armour pieces | sneak speed +0.05 each (+0.2 the set, the vanilla sneak base is 0.3) | burn time -20 percent each (-80 percent the set) |
| Full set | Speed I (ambient, no particles) while it is night under the open sky, or in the Threshold | an undead attacker that strikes you burns for 4 s |
| Block | moonsteel lamp, light 12, cold blue core | sunstone lamp, light 15, amber core |

Safety against the Might curve: none of these changes an art, a Web value or a Power Level; the damage hook is x1.15 in one condition (silver is x1.25 in a condition), the fire hooks are 3 and 4 seconds of vanilla fire (about 3 to 4 hearts of fire damage at most on a target that stays in it, and the undead mostly burn in daylight anyway), the speed hook is the vanilla Speed I effect. **Not done** (cheap in principle, deferred): an own smithing template or trim material for either, a held-item glow (needs dynamic lights, which vanilla lacks), a silent-step attribute (vanilla 26.1 has none), the same full treatment for bloodstone, silverroot diamond and lapis, cliff emerald and the abyssal ores. Bloodstone already has tools and a tool habit; its armour, shard and lamp would follow the same pattern in `Gear.java` and `tools/gear.py` (one table row each plus art).

### 2.3 Armour (**implemented**; balance **inferred**, **to test**)

Equipment assets for 26.1.2 (`assets/noctis/equipment/<set>.json`, layers `humanoid` and `humanoid_leggings`, textures `entity/equipment/humanoid/<set>.png` and `humanoid_leggings/<set>.png`, 64x32 each), all in `minecraft:trimmable_armor` (a trim shows on the worn model; the inventory icon does not draw the trim overlay, since the icons have no trim palette: **inferred**, to test), enchantable through `head_armor`, `chest_armor`, `leg_armor`, `foot_armor`, repaired on an anvil with the set's own material (`noctis:repairs_<set>_armor`).

| Set | Pieces H/C/L/B | Total | Toughness | Knockback | Dura. factor | Enchant | Made from | Trait |
|---|---|---|---|---|---|---|---|---|
| Frostgold | 2/5/4/1 | 12 | 0 | 0 | 12 | 26 | frostgold ingot | powder snow does not freeze; piglins accept it |
| Silver | 2/5/5/2 | 14 | 0 | 0 | 14 | 22 | silver ingot | each piece: 4 percent less damage from vampires and werewolves |
| Spirit Iron | 3/6/5/3 | 17 | 0.5 | 0 | 20 | 14 | spirit iron ingot | none |
| Moonsteel | 3/7/6/3 | 19 | 1.5 | 0 | 30 | 16 | moonsteel | sneak speed +0.05 a piece; full set: Speed I under the open night sky |
| Sunstone | 3/8/6/3 | 20 | 2 | 0 | 33 | 18 | sunstone | burn time 20 percent shorter a piece; full set: an undead attacker catches fire for 4 seconds |
| Vermilion | 4/8/7/3 | 22 | 2.5 | 0.05 | 36 | 18 | vermilion ingot | burn time 12.5 percent shorter per piece |
| Gehenite | 5/9/8/4 | 26 | 4 | 0.1 | 46 | 18 | smithing: Exalted template, netherite piece, gehenite ingot | fireproof |
| Wolfhide | 2/5/4/2 | 13 | 0 | 0 | 18 | 16 | 18 werewolf hide, leather | sneak speed +10 percent |
| Batskin | 2/4/4/2 | 12 | 0 | 0 | 14 | 22 | bat membrane, string | jump +0.04, falls hurt 10 percent less |
| Wraithshroud | 1/4/3/1 | 9 | 1 | 0 | 12 | 26 | wraith shroud, ectoplasm | safe fall +1; full set: sneak while falling gives Slow Falling |
| Boneplate | 3/6/5/3 | 17 | 1 | 0.05 | 24 | 8 | ossified plate, iron nugget | full set: 15 percent less damage from the undead |
| Chitin | 4/8/7/3 | 22 | 2.5 | 0.05 | 38 | 12 | fiend chitin, slime ball | boots: +0.25 step height; legs: movement efficiency; full set clears Poison |

Where it sits in the tier table ([BALANCE.md](BALANCE.md)): the ore sets climb 12, 14, 17, 19, 20, 22, 26 (vanilla: iron 15, diamond 20, netherite 20, copper 12). Plain gehenite (26, toughness 4) is deliberately between Ascendant (24) and Exalted (28, 4.5): it costs a smithing template of the Exalted rank. It stays under the bloodline sets of its tier in everything except plain protection: no rune sockets, no pact wall, no energy from gear, no set bonus tied to a pact. `GearTest` asserts that plain gehenite never exceeds 28 points. Boss damage is magic and ignores armour (BALANCE.md), so plain protection helps against the mobs of the dimension, not the boss arithmetic of `PROGRESSION.md`.

Passive hooks (all in `Gear.java`, all small, all wrapped for `Perf` timing: `ItemAttributeModifierEvent`, `LivingIncomingDamageEvent`, `LivingDamageEvent.Post`, `PlayerEvent.BreakSpeed`, `ItemTooltipEvent`, `LivingDropsEvent` and a player tick every 10 ticks that only does work for a worn full set). The attribute passives are real item attribute modifiers (visible in the tooltip). The damage hooks are pure functions (`toolMultiplier`, `wardMultiplier`) tested by `GearTest`.

### 2.4 Monster materials and drops (**implemented**; rates **inferred**, **to test**)

| Material | Creatures (Spoils table), chance in percent | Vanilla mobs (player kills only) | Bosses (guaranteed) |
|---|---|---|---|
| Werewolf Hide | wild werewolf 45, young 35, scarred 60, packlord 100, briar hound 35, winter hound 40, thorn stalker 25, wendigo 25 | none | Fenrath 3; Hrodulf, Bjarnulf, Oona, Dagan, Hesper 5 |
| Bat Membrane | vampire bat 55, feral vampire 20, scout 20, brute 25, matriarch 70, spire harpy 35, gore manta 35, tear moth 40, lantern moth 40, charnel crow 25 | bat 20 | Gorged One 3; Maren, Rada, Naamah 5 |
| Wraith Shroud | wailing spirit 40, mourner 35, glass wraith 40, rime wraith 45, ferryman 50, mirror double 30, willow wretch 30, echo wretch 30, fen wisp 20, grave herald 30, bone chorister 30, frost wight 25, ash revenant 25 | phantom 30, vex 30 | Nyx 6, Seraph 8 |
| Ossified Plate | ghoul 35, ivory ghoul 40, ice ghoul 40, swamp ghoul 35, plague hulk 45, ossuary brute 60, grave knight 35, grave champion 50, frozen knight 40, pit butcher 30, gravedigger 20, drowned sailor 20 | none | Steinar 6 |
| Fiend Chitin | crystal scorpion 50, dune scarab 55, vein spinner 45, gore crawler 45, rose widow 40, salt husk 25, obsidian sentinel 25, clot golem 20, lantern angler 25, sinew flayer 20 | spider 18; cave spider, silverfish, endermite 10 | Vharn 6 |

`Spoils.drop` gained **looting**: the chance of every entry rises by 7 points per level (player kills only, as before) and the monster materials add `nextInt(looting + 1)` extra. This also applies to the old table entries; it is a behaviour change of every Spoils drop (**to test**). The tables stay in Java next to the trophies and are not a data loot table (the creature roster, the guaranteed trophy and the amulet logic live there; a data table would have forked the system). The five materials are not amulet materials (`Trinkets` iterates `Spoils.MATERIALS`, which they are not in; `GearTest` asserts it).

### 2.5 The craft layer: alloys, tonics, shears, metal blocks (owner's addition, 21/12/2026, **implemented**, numbers **inferred**, **to test**)

Code: `GearExtras.java` (three tables the generator reads: `PLAIN`, `TONICS`, `SHEARS`, `CUBES`). Art: `tools/tex_extras_gear.py` (11 icons, 12 block textures, hand-written grids and pattern functions; each tonic has its own container shape and each block its own pattern). Recipes are written by `tools/gear.py` into `data/noctis/recipe/gear/`. Everything is a crafting-table recipe (no brewing stand: the potion machinery is the bloodline alchemy of another branch).

| Item | Recipe | Result and role |
|---|---|---|
| Silver Dust | 1 silver ingot | 2 dust; feeds moonsilver |
| Moonsilver Ingot (alloy) | moonsteel + silver ingot + silver dust | 2 ingots; pale alloy of the night; shears |
| Dawngold Ingot (alloy) | 2 frostgold ingots + 2 sunstone shards | 2 ingots; warm alloy of the day; the Sunlit Tonic |
| Silver Shears | 2 silver ingots | 260 uses (vanilla 238); in `c:tools/shear` |
| Moonsilver Shears | 2 moonsilver ingots | 700 uses; in `c:tools/shear` |
| Fleetfoot Tonic | bottle + werewolf hide + sugar | Speed I, 90 s |
| Nightsight Tonic | bottle + bat membrane + golden carrot | Night Vision, 180 s |
| Wraith Draught | bottle + wraith shroud + ectoplasm | Slow Falling, 60 s |
| Bonebinder Salve | bottle + ossified plate + slime ball | Resistance I, 45 s |
| Carapace Elixir | bottle + fiend chitin + redstone | Haste I, 60 s |
| Sunlit Tonic | bottle + sunstone shard + dawngold ingot | Fire Resistance, 120 s |
| Silver Plating, Frostgold Plating, Vermilion Tiles | 4 ingots | decor, pickaxe |
| Moonsteel Tiles, Chiselled Moonsteel | 4 moonsteel; 2 tiles stacked | decor, pickaxe |
| Sunstone Bricks, Chiselled Sunstone | 4 shards; 2 bricks stacked | decor, pickaxe |
| Spirit Iron Lattice | 4 ingots in a ring | decor, pickaxe |
| Gehenite Bricks | 4 gehenite ingots | decor, pickaxe (hardness 4) |
| Bone Plating, Chitin Mosaic | 4 plates; 4 chitin | decor, pickaxe |
| Hide Patchwork | 2 hide makes 2 | decor, no tool needed |

Tonic balance: one vanilla effect each, amplifier 0 (Speed, Haste, Resistance: level I), 45 to 180 seconds, stack 16, nothing that changes damage dealt by an art or a Web value, so they sit under a vanilla potion of the same name and do not move the Might curve. The drops are common (bats, spiders, wolves), so a tonic costs a few kills; the mob-drop sinks are therefore new uses for materials that were otherwise only armour. `GearTest` checks one consume effect each, distinct effects, the safe range, stack size 16 and the recipes.

**Not done in round one, done in round two (section 2.6):** whetstones and weapon edges, silver and other arrows and bolts, hide satchels and quivers, rope and a grappling hook, a travelling cloak and a wraith mantle, a miner's headlamp, charms for the Accessories system, brewing-stand potions, cooking items, quenched weapons. **Done in round three (section 2.7):** a Moon Farglass (not a true spyglass: `Player.isScoping` is hard-coded, so it has its own zoom), boss trophies (blocks without an entity), two trim patterns with smithing templates, a waterskin (the stack's damage counts the swallows).

### 2.6 Round two: edges, ammunition, field gear, potions, refined ore (wt/gear2, 21/12/2026, **implemented**, numbers **inferred**, **to test**)

Code: `GearKit.java` (tables `EDGES`, `WHETS`, `AMMO`, `WEARS`, `LANTERNS`, `KITS`, `BANDAGES`, `POUCHES`, `TOOLS2`, `REFINED`, `FOOD`, `BREWS`; registration, hooks and pure helpers). Data and names: `tools/gear2.py` (reads those tables with regular expressions; writes item definitions, models, equipment assets, block states and models, loot, recipes, tags, and English and Portuguese names, effect names and the four forms of every potion). Art: `tools/tex_gear2.py` (hand-written grids for 30 icons, worn layers, three lanterns, a ladder, a bench, six effect icons), `tools/tex_armor_gear.py` (three more sets). Portuguese for the tooltips: `tools/i18n_gear2_pt.py`. Guide: `tools/guide_src/73_gear_round2.txt` (four pages) and the armour page of `72_gear_plain.txt`.

**Rules kept.** No bloodline sword, armour or crossbow was touched or recoloured; `Might`, the Blood Web and every art are unchanged; every effect is a few percent or a vanilla effect for a few minutes; everything is outside the Power Level curve like round one.

| Group | Items (ids) | How it works |
|---|---|---|
| Whetstones (5) | `spirit_iron_whetstone` keen +10%, `silver_whetstone` silvered +25% on vampires, werewolves and undead, `moonsteel_whetstone` moonlit +20% at night or in the Threshold, `sunstone_whetstone` sunlit +15% in open-sky daylight and ignites the undead, `vermilion_whetstone` searing +8% and 2 s of fire | Use with the weapon in the other hand. The edge is `{kind, until}` in the weapon's `custom_data` under `noctis_edge`; 150 to 300 s; the stone rests 20 s and loses one use. Only vanilla weapons and plain-gear tools take an edge (`GearKit.sharpenable`), never an Armory or bloodline blade. Expiry is a game-time comparison, so it is deterministic and survives relog |
| Quenching (2 edges) | Holy Water potion (blessed +20%, 300 s), `blood_vial` (bloodied: a hit heals up to half a heart, 180 s) | Sneak and use with a weapon in the other hand; the bottle comes back empty. Works at the bench too |
| `forge_bench` (block) | smooth stone, iron, silver dust | Use with an edge giver in one hand and a weapon in the other: the edge lasts twice as long, the stone loses nothing, one tenth of the blade is mended. No GUI, no block entity |
| Ammunition (4) | `silver_arrow` +30%, `silver_bolt` +40% (both vs vampires, werewolves, undead), `sunstone_arrow` +10% and 4 s of fire, `moonsteel_arrow` +20% at night | `ArrowItem` in `minecraft:arrows`, so a bow and the two real `CrossbowItem`s of the Armory accept them by vanilla rules. The bonus is applied in `LivingIncomingDamageEvent` from the arrow's origin stack. `repeating_crossbow` (a custom gun that takes exactly `minecraft:arrow`) was not touched |
| Bandages (2) | `bandage` (regeneration 8 s, cures Bleeding), `hunters_dressing` (stronger, also cures Poison and Silver Poison) | Consumable, 1.6 s, stack 16 |
| Repair kits (2) | `armourers_kit` (metal and gem sets, headlamp), `hidewrights_kit` (hide, bone, shroud, chitin, cloaks) | Mends 25% of every worn fitting piece; 4 uses. Bloodline armour is not touched |
| Pouches (3) | `hide_satchel` (anything), `batskin_quiver` (arrows only), `herb_pouch` (herbs, flowers, mushrooms) | `BundleItem` subclasses that refuse other items in the two click overrides; tags `noctis:quiver_ammo`, `noctis:pouch_herbs` |
| Rope, `rope_ladder`, `grappling_hook` | string; rope and sticks; iron, chain, rope | The hook traces 24 blocks and sets the player's velocity toward the hit (`GearKit.pull`, capped at 1.5 blocks a tick), resets fall distance, 2 s rest, 120 uses. The ladder is a `LadderBlock` in `minecraft:climbable` |
| Worn (3) | `travelling_cloak` (freeze-immune, sneak speed), `wraith_mantle` (safe fall, slow falling while sneaking in the air, invisibility while sneaking in the dark), `miners_headlamp` (Night Vision where the light is below 7; wears slowly) | Real equipment assets (humanoid layer only), repair tags, `ItemAttributeModifierEvent` for the attributes, a twice-a-second tick |
| Lanterns (3 blocks) | `silver_lantern` (15), `moonsteel_lantern` (13), `sunstone_lantern` (15) | `LanternBlock`, own model and texture, hanging or standing |
| Refined ore (4) | `purified_silver`, `_spirit_iron`, `_frostgold`, `_moonsteel` | raw ore + silver dust; smelting or blasting gives **2 ingots** (net half an ingot per pinch of dust) |
| Cooking (3) | `raw_beast_meat` (35% from the werewolf creatures and hounds of `Spoils`), `beast_jerky` (furnace, smoker, campfire), `root_stew` (bowl, ghostroot, potato, gravecap; leaves the bowl) | Plain food |
| Charms (5) | `bone_ring`, `wolfhide_belt`, `membrane_charm`, `shroud_pin`, `chitin_clasp` | Rows of the existing `Accessories` table (levels 8 and 18, any soul); no new mechanics, the save format is untouched |
| Armour (3 sets, 12 pieces) | `lapis` 13 points (breath and underwater mining), `emerald` 16 (+0.5 luck per piece), `bloodstone` 21 (full set removes Bleeding) | Inside the BALANCE tier table: lapis between frostgold and silver, emerald between silver and spirit iron, bloodstone between sunstone and vermilion; `GearTest` asserts the order |
| Potions (6 + long forms) | Shroud Step (wraith shroud), Stoneskin (ossified plate), Chitin Ward (fiend chitin), Night Eyes (bat membrane), Wolf Sense (werewolf hide), Holy Water (silver dust on Water) | Awkward Potion + the drop; redstone for the long form; splash, lingering and tipped arrows come with them. Effects are `MobEffect`s in `Brews.EFFECTS` (attributes and a periodic tick); Night Eyes and Wolf Sense make creatures glow, Hallowed hurts vampires, werewolves and the undead 2 a second and cleanses everyone else |

Balance limits, all asserted in `GearTest`: edges 8 to 25% and 150 to 300 s; ammunition 10 to 40%; potions at most 8 minutes; kits 25% and four uses; the bench 10% mend.

**Counts.** 33 items (5 whetstones, 4 ammunition, 2 bandages, 2 kits, 3 worn, 3 pouches, rope, hook, 4 refined lumps, 3 food, 5 charms), 5 blocks (3 lanterns, ladder, bench), 12 armour pieces in 3 sets, 11 potion entries (5 with long forms, Holy Water without) and 6 effects: 67 registered entries, with 7 edges on top. Counting items, blocks and armour pieces alone it is 50, below the 60 to 100 asked for; items that were not safe to do were left out (section 2.5 lists them).

### 2.7 Round three: real capes, waterskin, Moon Farglass, boss trophies, trim patterns (wt/polish-gear, 22/12/2026, **implemented**, numbers **inferred**, **to test**)

Code: `GearCraft.java` (waterskin, Farglass, trophies, trim table, registration, tooltips), `FarglassClient.java` (zoom and scope overlay, client only), `Mantle.java` (capes). Data and names: `tools/gear3.py`. Art: `tools/tex_gear3.py` (icons, trophy sheets, scope, trim patterns) and the cape section of `tools/tex_gear2.py`.

**Cloaks are capes now (the chest slot decision).** The travelling cloak and the wraith mantle stay `humanoid` equipment in the **chest** slot, like the elytra, and their worn layer is reduced to what sits on the shoulders (fur collar, cords, clasp, arm caps; the wraith mantle a torn pale collar). The hanging cloth is drawn by the existing `Mantle` layer with the vanilla `PlayerCapeModel`, so it uses the vanilla cape animation (lean while walking, flap while falling, sway) with its own 64x32 texture under `textures/entity/cape/` (the wraith mantle is translucent). `Mantle.OnStand` draws the same cape on an armour stand at the vanilla rest angle. **Why not a back slot:** the `Accessories` system is gated to bound souls and has nine fixed slots, and a new GUI slot would touch every inventory screen; a third equipment slot does not exist in 26.1.2. **Consequence, by design:** a worn cloak takes the place of a chestplate, so the wearer chooses between a body armour and a cloak (the same trade the elytra makes). Looked at: `docs/gallery/gear3_capes.png` (player walking, third person, back and front; **observed**), `gear3_stands.png` (stands).

**Waterskin** (`waterskin`, leather, string, glass bottle). Three swallows. The stack's own damage is the number of swallows drunk (`durability(3)`), so the vanilla bar and an item model that switches on `minecraft:damage` (`range_dispatch`, thresholds 1, 2, 3) show how full it is; it never breaks. A swallow (24 ticks, drink animation) puts out fire and clears Hunger and Nausea and gives one point of food. Use while looking at a still water source within 4.5 blocks (`ClipContext.Fluid.SOURCE_ONLY`) to fill it. Creative players do not use swallows up.

**Moon Farglass** (`moon_farglass`, amethyst shard, moonsteel, silver ingot). **Finding:** `Player.isScoping()` is `getUseItem().is(Items.SPYGLASS)` and NeoForge 26.1.2.130 does not patch it, so no data component or item model can make another item scope. The Farglass therefore extends `SpyglassItem` (spyglass arm pose, 1200 tick use, sounds) and the client adds a `ViewportEvent.ComputeFov` zoom (x0.2 with easing; the vanilla spyglass is x0.1) and a GUI layer with its own moon lens ring (`textures/misc/moon_lens.png`). On the server, while it is raised, every ten ticks hostile `Monster`s within 48 blocks and 9 degrees of the look glow, and at night or in light below 7 the user gets Night Vision. **Not done:** the mouse sensitivity is not lowered while zooming, and the vanilla hand overlay is not suppressed.

**Boss trophies (7 blocks).** `trophy_wolf`, `trophy_fang`, `trophy_hunter`, `trophy_draugr`, `trophy_cinder`, `trophy_void`, `trophy_seraph`: one per family, each with its own emblem and its own 3D figure (a plinth with a wolf skull, a bat with wings, two crossed spears, an axe head, a cinder cluster, a star eye, a feather). No block entity, no tick: a `HorizontalDirectionalBlock` with `FACING` and a boolean `wall`; placed against the side of a block it becomes a wall plaque, on top of one a floor trophy (`canSurvive` follows the support rule; it does not float over air). Each Dread boss kind (0 to 18, every kind exactly once, asserted) drops its family's trophy as an extra drop when it dies (`LivingDropsEvent`). Mined with a pickaxe; no crafting recipe (the only source is the boss). Shown in `docs/gallery/gear3_trophies.png`.

**Trim patterns and templates (2).** `crescent` and `talon` (metal and monster sets) are data-driven: `data/noctis/trim_pattern/<id>.json`, the `armor_trims` atlas (a paletted permutation of our 64x32 grey patterns with the vanilla material palettes) and two `SmithingTemplateItem`s (`crescent_armor_trim_smithing_template` from paper, moonsteel, a silver ingot and lapis; `talon_armor_trim_smithing_template` from paper, two werewolf hides and fiend chitin). Each has a `smithing_trim` recipe and a duplication recipe. They work on any `#minecraft:trimmable_armor`, including the plain sets. **Not done:** the trim does not show on the item icon of our armour (the vanilla item icon trim layers are not used by our item definitions), only on the worn model.

**Counts.** 4 items (waterskin, Farglass, 2 templates), 3 extra waterskin models, 7 blocks, 2 trim patterns.

## 3. Art (**implemented**; compared and iterated, see section 5)

All of it is written by deterministic generators: `tools/tex_materials_gear.py` (13 icons, 4 block textures: the ingot bar of `item17_ingots.py` with an own ramp and mark per metal; lumps; five monster materials drawn on their own grids), `tools/tex_tools_gear.py` (32 icons: a shared diagonal handle with an own wood, wrap, collar and pommel per material, 32 head masks of 4 kinds x 8 shapes, shading derived from the mask in the vanilla way, 1 pixel outline), `tools/tex_armor_gear.py` (44 icons reusing the half-map renderer of `tools/gear_tiers.py`, 22 worn layers painted per UV face with a surface pattern per set). No vanilla pixel is read at generation time; vanilla sprites are only read by `tools/gear_sheet.py` to build the review sheets.

### 3.1 Armour art pass (wt/armour-art, 22/12/2026; **implemented**, observed on armour stands and on a simulated player in the preview client)

All 15 plain-gear armour sets (7 ore, lapis, emerald, bloodstone, 5 monster) x 4 pieces were redrawn and given a 3D silhouette. Item ids, names, stats, recipes and equipment assets are unchanged; only textures, new rig and glow assets and one client-only render layer changed. Sheets: `docs/gallery/armour-art-icons-{ore,gem,mob}.png` (60 icons at 8x beside vanilla iron, diamond, netherite), `armour-art-worn-*.png` (flat worn layers), `armour-art-compare-*.png` (before and after, icons and worn), `armour-art-ingame-*.png` (armour stands, front, back and side, next to vanilla), `armour-art-cave-glow.png` (dark room).

**How it is built.** `tools/gear_armour_kit.py` holds one 5-tone ramp triple per set (with a hue shift, a 1 px outline tone) and one shader (light from the top left, bevel highlights, clustered half-step grain, a left-right form shade); `gear_armour_pat.py` the patterns (lames, scales, lamellar, facets, plates, folds, carapace, fur, membrane); `gear_armour_worn.py` and `gear_armour_designs.py` the worn layers (an ASCII design per set, one grid per face, the vanilla UV boxes), `gear_armour_icons.py` the icons (half-map designs, mirrored). `tools/tex_armor_gear.py` writes them all. `tools/gear_armour_rigs.py` builds the relief: for each piece a small rig (`rigs/armor_<set>_<piece>.json`, plus `blockbench/armor_*.bbmodel` and a skin, and a `_glow.png` where the set glows) with the regalia kit, the same mechanism the bloodline armours use, drawn by `ArmourGlow` on players and armour stands. The flat layer stays the base, so a renderer without the extra layer (or a mob wearing the armour) still shows a complete set.

**Glow.** `ArmourGlow` is a client-only render layer. It draws (1) `textures/entity/equipment/humanoid_glow/<set>.png` and `humanoid_leggings_glow/<set>.png` (11 sets) with the emissive `eyes` type on a copy of the armour mesh inflated by 0.15 px, and (2) the rig, with its own `_glow.png`. The inflation is needed: at 0.02 the glow lost the depth test against the armour and stayed dark.

| Set | Silhouette (3D relief) | Motif and palette (flat) | Glows |
|---|---|---|---|
| frostgold | tiered golden crown with pale blue spikes, golden pauldrons with blue enamel caps, blue sash | warm gold, pale-blue enamel, snowflake studs | no |
| silver | closed barbute with a crest, fluted pauldrons, wolf-bane sigil | cool silver-blue filigree, violet sigil gem | no (sigil bright) |
| spirit iron | three tall wisp spikes, layered ghost plates, rune spine | teal-grey layered plates with bright teal rune lines | rune lines, cuffs |
| moonsteel | crescent halo over a star circlet, moon pauldrons | dark blue steel, silver edges, gold crescent | crescent, star, gems |
| sunstone | ray halo, sun disc on the chest, layered sodes | gold-orange, bright cream rays | rays, disc, toes |
| vermilion | kabuto with a gold maedate crest, wide layered sode, shikoro | red lacquer, gold borders and lacing | no |
| gehenite | long horns, spiked pauldrons, jagged rim | blackened plates, ember veins | veins, eye slit, horn tips, buckle |
| lapis | flat-top helm with gold crown band, gold-edged pauldrons | deep blue, gold flecks, scale mail | no |
| emerald | spiked crystal crown, faceted pauldrons | faceted green, gold trim, pale gem | no |
| bloodstone | spiked iron crown, spiked pauldrons, cabochon gems | dark iron, crimson cabochons | no |
| wolfhide | pointed wolf ears, fur mantle, claws, tail | brown hide, pale fur, straps | no |
| batskin | ears, antennae, membrane wings, webbed pauldrons | dark violet membrane, red eyes | eyes, gem |
| wraithshroud | deep hood and drape, torn hem | pale blue-grey rags, ectoplasm | eyes, heart, hem |
| boneplate | tusks, horns, lamellar plates | bone lamellae lashed with leather | no |
| chitin | antennae, mandibles, dorsal plates, overlapping segments | magenta carapace with teal sheen | eyes |

**Remaining limits (candid).** Lapis is the plainest set: deep blue with gold, but its chest has no big focal motif. The moonsteel crescent reads as a thin white ribbon from the front. The chitin eyes are two bright amber blocks, striking in the dark, garish in daylight. Frostgold and sunstone hat-shell bands look like headbands at some angles. The shroud hood hangs like hair from behind. The `.replace` and `[:0] or` leftovers in `gear_armour_designs.py` strings are harmless (output checked) but untidy. The extra rigs and the glow layer are **not observed** with a held item in the off hand, the elytra, a swimming or crouching pose, other mods' armour layers, or the vanilla trim overlay on top of the 3D relief. A mob wearing the armour shows only the flat layers. The glow needs no shader pack but is untested with one. Cost: one extra mesh draw per worn glowing piece and one rig draw per worn piece (535 cubes in all sets together; at most about 45 per piece).

## 4. What is weak or unverified (candid)

- Worn model: the 22 layers were **observed** on armour stands in the preview client (front and back, daylight: `docs/gallery/gear_worn_*.png`), not on a moving player; arms with a held item, the elytra and a player's own skin layer were not looked at. The boneplate set reads as banded bone more than as plates, the wraithshroud hem tears only on the lowest three rows.
- Round two: the cloak, mantle and headlamp worn layers and the three new sets were **observed** only on armour stands (`docs/gallery/gear2_worn_*.png`, if present), not on a moving player; (the cloak and mantle now hang as capes, see 2.7); the grappling hook, the pouches' restriction in the creative inventory, the edge expiry in real time, the brewed potions' glow effects and the forge bench were **not** played, only unit-tested. Round three redrew the silver whetstone (a slab with a worn hollow and silver dust), the spirit-iron whetstone (a bound diagonal bar with rune chips), the rope (a twisted coil with a whipped end) and the hidewright's kit (a pelt scrap with a seam and a bone needle); the hidewright's kit is still the weakest at 1x, it reads as a scrap of leather more than as a kit. The boneplate worn layer is still a banded bone.
- Chestplate icons share one wing silhouette across several sets (frostgold, silver, spirit iron, moonsteel, vermilion, gehenite); helmets differ, chests mostly by ornament. Wraithshroud and boneplate chests read as cousins of iron.
- The tool head masks of eight materials are distinct; round two redrew the silver (bearded), spirit iron (double-bit) and moonsteel (crescent fan) axes, which read better, the spirit iron one is still chunky at 1x. Silver and frostgold armour were re-ramped (cool steel against warm gold) and given different chest shapes.
- Round three: **not played** in a real session beyond the preview scenes: the waterskin refill and swallow animation, the Farglass zoom (FOV easing and the overlay were only compiled, not looked at in game), the glowing of monsters, a boss actually dropping a trophy (the mapping is asserted, the drop is not), the smithing table flow with the two templates and the trim colours on the worn model. The Farglass keeps the vanilla mouse speed. A cloak replaces the chestplate. Trophy figures are small and dark at 1x.
- Trim overlays do not show on the icon, only on the worn model (inferred).
- Balance numbers are not simulated against `PROGRESSION.md` (plain gear is outside the Might curve by design); the habits and the looting change are **to test**.
- The vanilla iron and gold ingots are reachable from the Threshold only through the refine-back recipe now; any mod pack that expected `iron_ingot` straight from spirit iron ore needs the second smelting step.
- Only English and Portuguese are translated (the other six languages fall back to English, as for most of the mod).

## 5. How it was checked

`python tools/gear.py` (data, idempotent), `python tools/gear_check.py` (static: every item has definition, model, 16x16 icon, both names, recipe; armour has equipment asset and two 64x32 layers and a repair tag; tags and recipe ingredients resolve; drops are sourced; no id collides with a bloodline prefix), `GearTest` in the required GameTest (registration, durability, mining tiers, stat ordering, recipes, drops, hooks), `tools/ore_check.py` (realm ore loot changes), `tools/guide_check.py`, `tools/i18n_check.py`, `tools/check.py`. Review sheets (the extras sheet is `gear_extras.png`, made by `python tools/gear_sheet.py extras OUT.png`; new next to vanilla at 6x, and at 1x on the right) are in `docs/gallery/gear_materials.png`, `gear_tools.png`, `gear_armour.png`, `gear_mobs.png`, `gear_layers.png`, made by `python tools/gear_sheet.py materials|tools|armour|mobs|layers OUT.png`. The worn view is `src/preview/java/br/noctis/GearShowcase.java` (`./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=plaingear`, shots `run/showcase_gear_{ore,mob}_{front,back}.png`, copied to `docs/gallery/gear_worn_*.png`; preview classes are never in the jar).

![Worn ore sets, front](gallery/gear_worn_ore_front.png)
![Worn ore sets, back](gallery/gear_worn_ore_back.png)
![Worn monster sets, front](gallery/gear_worn_mob_front.png)
![Worn monster sets, back](gallery/gear_worn_mob_back.png)
![Tools next to vanilla](gallery/gear_tools.png)
![Armour icons next to vanilla](gallery/gear_armour.png)
![Monster armour icons](gallery/gear_mobs.png)
![Materials next to vanilla](gallery/gear_materials.png)

![Alloys, tonics, shears and blocks next to vanilla](gallery/gear_extras.png)
![Round two next to vanilla](gallery/gear_round2.png)

## Tempering (22/12/2026)

`Temper.java`, `tools/temper_gen.py`. Three Temper Cores, crafted from the matching upgrade template, realm ingots and a boss drop, work a plain tool or armour piece on the anvil (3, 6, 10 levels), keeping name, enchantments and wear. Stages in order. Per stage an armour piece gains +1 armour, +0.5 toughness and +1 health; a tool +1 attack damage. Stage II opens one rune socket, III a second. Stored as `noctis_temper` in the item's custom data. **Outside the might_sim gear table**: the simulator does not model tempered gear (a full tempered set at III is +12 health and +6 toughness over the plain set; armour is capped at 30).

| Core | Recipe |
|---|---|
| Ascendant | Ascendant template, 4 frostgold ingots, 4 spirit iron ingots |
| Exalted | Exalted template, 2 vermilion ingots, 2 cinder hearts |
| Eternal | Eternal template, 4 gehenite ingots, 4 void eyes |
