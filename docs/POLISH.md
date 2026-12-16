# Polish pass: enchantments, runes, accessories, brews, vanilla hooks (0.3.2)

Everything here was added in one pass to close the gaps listed in [GAPS.md](GAPS.md). Status words used below: **implemented** (code and data exist, compile, load in the server GameTest), **observed** (seen in an offline render or capture), **to test** (needs a real client or world). Nothing in this page has been played yet.

All names, descriptions and screen texts are English in the code and translated through `T.n` and `T.tr` (Brazilian Portuguese is complete for this pass). Numbers below are read from the code and data, not from memory.

## Blood Level ladder used by every system

Trials 6 and 8, Elders 18, Stage III 28, Vharn 40, Nyx 50, Gehena gate 55, Gehena kings 70, Seraph 90, cap 100 ([BALANCE.md](BALANCE.md)). Accessories, brews and Anvil levels use the same steps (8, 18, 28, 40, 50, 55, 70). Creative players ignore every gate.

## 1. Enchantments (implemented)

Nineteen enchantments in `data/noctis/enchantment/*.json`, so datapacks may change the numbers that vanilla effect components carry. The rest run in `Enchants.java`. A school enchantment is **25% stronger** for a bound soul of that pact. Descriptions are the real in-game text.

| Name | School | Max | Effect |
|---|---|---|---|
| Beast Hide | Wild | 3 | Worn: +0.5 armor and 5% knockback resistance per level. |
| Bloodbound | Blood | 2 | Held: more attack damage, paid for in maximum health. |
| Bloodletting | Blood | 3 | Melee hits cause Bleeding. |
| Garlic Ward | Hunt | 3 | Worn: vampires hit you for 4% less per level and suffer Garlic Burn. |
| Gravebound | Shared | 3 | Deals extra damage to the undead and may reap Grave Dust from them. |
| Hearthfire | Shared | 3 | Worn: reduces fire damage. Three pieces at level III also quench the vampire sun. |
| Hollow Point | Hunt | 3 | Projectiles deal 12% more damage per level to lightly armored targets. |
| Hunter's Mark | Hunt | 3 | Hits mark the target as Glowing. Marked targets take 6% more damage per level. |
| Moonlit | Wild | 3 | Deals 1.5 extra damage per level at night. |
| Nightwatch | Shared | 1 | Worn on the head: night vision after dark. |
| Pack Hunter | Wild | 3 | Deals 0.75 extra damage per level for each ally within 8 blocks, up to four. |
| Quickdraw | Hunt | 3 | Crossbows charge faster. Guns recover 12% faster per level. |
| Ricochet | Hunt | 2 | Projectiles have a 30% chance per level to bounce to a nearby foe for half damage. |
| Sanguine Edge | Blood | 3 | Heals you for 5% of the damage you deal, per level. |
| Silver Bane | Hunt | 5 | Deals 2 extra damage per level to vampires and werewolves. From level III their wounds fester with Silver Poison. |
| Silver Load | Hunt | 3 | Projectiles deal 25% more damage per level to vampires and werewolves and inflict Silver Poison. |
| Thorned Skin | Blood | 3 | Worn: attackers may start Bleeding. |
| Umbral Edge | Shared | 3 | Deals 20% more damage per level from behind, and 10% more while sneaking. |
| Veil | Blood | 3 | Worn: each level cuts the Exposure you gain by a fifth. |

Where they come from:

- **Sanguine Anvil** (see below). The only guaranteed source.
- **Librarian trades** at levels 3 and 5 sell the shared ones (`#noctis:tradeable`), and the four shared ones also join `in_enchanting_table`.
- **Loot.** Books from `#noctis:in_dungeon_loot` are in the injected chest tables of every tier.
- **Exclusivity.** `silver_bane` and `gravebound` exclude the vanilla damage enchantments, `hearthfire` excludes Fire Protection, `quickdraw` excludes Quick Charge, `thorned_skin` excludes Thorns, `silver_load` and `hollow_point` exclude each other.
- **Vanilla compatibility fix.** Noctis armour and blades were missing from the vanilla `head_armor`, `chest_armor`, `leg_armor`, `foot_armor`, `swords` and `enchantable/*` tags and could take no Protection, Unbreaking or Mending. They do now. Guns are enchantable (enchantability 1, tag `noctis:enchantable/gun`).

## 2. Sanguine Anvil (implemented, UI to test)

A new block (`sanguine_anvil`, anvil shape, retinted vanilla anvil texture). Right-click opens a three-slot menu: item, Blood Vials, Ichor. The right side lists every Noctis enchantment that fits the item and does not clash with what it already carries, six per page. Level L costs **2L Blood Vials and L Ichor** and needs Blood Level **8, 18, 28, 40, 50** for levels I to V. A refusal line says exactly what is missing. Server and screen call the same `offers()` and `refusal()` methods. Advancement: Blood on the Anvil.

## 3. Runes and the Runeforge (implemented, UI to test)

33 runes: 15 originals, 6 new general ones (Venom, Stag, Tide, Feather, Gloam, Brand) and 12 **clan runes**, one per bloodline (Claret, Miasma, Hex, Barrow, Hoarfrost, Lunar, Frenzy, Briar, Aurora, Powder, Sigil, Shade). A clan rune only fits gear of its own pact and bloodline.

| Quality | Strength | How to get it |
|---|---|---|
| Cracked | x0.5 | Overworld chests and dungeons (tier 1 loot) |
| Plain | x1 | Crafted, found in the Overworld and Nether, or merged from three Cracked (free) |
| Flawless | x1.5 | Nether and End loot, or three Plain and an Ichor |
| Radiant | x2 | End and Gehena loot, or three Flawless and an Ichor |

Sockets by tier: Initiate 1, Adept 1, Ascendant 2, Exalted 2, Eternal 3. One rune of each kind per item. The Runeforge menu has a gear slot, three rune slots and an Ichor slot, and buttons for **Set rune**, **Out** (takes a rune back for one Ichor) and **Swap** per socket, and **Merge three**. Every button shows what it will do and what it will cost before you click, using the same `plan()` the server runs. Tooltips show quality and strength; the item model changes with the quality (four textures per rune); gear with Radiant runes shows the glint.

## 4. Accessories (implemented, worn visuals and screen to test)

No Curios-style slot API was used (none verified for NeoForge 26.1 in this pass, and the project avoids external gameplay libraries). The mod has its own container, nine slots stored in the player data (`acc0` to `acc8`) and a synced attachment for rendering.

Slots: two amulets, two rings, two charms, belt, cloak pin, relic. **Use** an accessory to attune it into the first free slot of its kind (or return the oldest), **sneak and use** or press **Y** to open the Accessories screen, where detaching returns the very item. Each piece has a Blood Level and sometimes a pact; the screen and tooltip say why a piece is refused. Pieces cannot be worn twice.

| Piece | Slot | Blood Level | Pact | Set | Effect |
|---|---|---|---|---|---|
| Sanguine Signet | Ring | 8 | Vampire | sanguine | +3% lifesteal, +1 armor. |
| Crimson Cincture | Belt | 18 | Vampire | sanguine | +2 hearts, +10% knockback resistance. |
| Bloodrose Clasp | Cloak pin | 18 | Vampire | sanguine | +10% energy gain; Exposure rises 15% slower. |
| Vein Charm | Charm | 28 | Vampire | sanguine | Kills restore 4 energy; +10 energy capacity. |
| Howler's Band | Ring | 8 | Werewolf | wildwood | +4% attack speed, +3% speed. |
| Pelt Girdle | Belt | 18 | Werewolf | wildwood | +2 armor, +15% knockback resistance. |
| Moon-Tooth Brooch | Cloak pin | 18 | Werewolf | wildwood | +8% damage and +5% speed at night. |
| Packmate Charm | Charm | 28 | Werewolf | wildwood | Kills grant Speed for 3s; +1 heart. |
| Silver Seal Ring | Ring | 8 | Hunter | warden | +8% damage to vampires and werewolves, +0.5 damage. |
| Bandolier Belt | Belt | 18 | Hunter | warden | +8% projectile damage; arts cost 4% less. |
| Sunburst Pin | Cloak pin | 18 | Hunter | warden | Take 8% less from the undead; fire resistance. |
| Hunter's Token | Charm | 28 | Hunter | warden | +1 luck; kills may drop a Blood Vial. |
| Garlic Charm | Charm | 8 | any | - | Take 10% less from vampires; they burn when they strike you. |
| Wolfsbane Sachet | Charm | 8 | any | - | Take 10% less from werewolves; your blows slow them. |
| Vermilion Band | Ring | 28 | any | - | +1 damage, fire resistance. |
| Blaze Sash | Belt | 28 | any | - | +1 armor, your blows ignite, fire resistance. |
| Wither Rose Pin | Cloak pin | 28 | any | - | Take 10% less from the undead; your blows wither. |
| Cinder Charm | Charm | 40 | any | - | Kills heal 2 HP; fire resistance. |
| Eclipse Reliquary | Relic | 50 | any | - | Arts cost 10% less; +20 energy capacity, +10% energy gain. |
| Nyx's Tear | Relic | 50 | any | - | 8% chance to slip a blow; night vision. |
| Garnet Signet | Ring | 55 | any | gehena | +4% lifesteal, +2 hearts. |
| Veil Silver Ring | Ring | 55 | any | gehena | 6% chance to slip a blow, +4% speed. |
| Cinder Opal Band | Ring | 55 | any | gehena | +1.5 damage, your blows ignite, fire resistance. |
| Iolite Ring | Ring | 55 | any | gehena | +1 armor, your blows chill, immune to freezing. |
| Gehenite Girdle | Belt | 55 | any | gehena | +4 armor, +2 toughness, +20% knockback resistance. |
| Umbral Quartz Clasp | Cloak pin | 55 | any | gehena | Arts cost 6% less, +8% energy gain. |
| King's Signet | Ring | 70 | any | - | +2 damage, +5% lifesteal, +3 hearts. |

Sets (2 and 4 pieces worn together):

| Set | Pieces | 2 pieces | 4 pieces |
|---|---|---|---|
| Sanguine Regalia | Signet, Cincture, Clasp, Vein Charm | +3% lifesteal | Lifesteal doubles below 30% health; +2 hearts |
| Wildwood Fetters | Band, Girdle, Brooch, Packmate Charm | +1 armor, +3% speed | +10% damage at night, +1 damage |
| Dawnwarden Kit | Seal Ring, Bandolier, Sunburst Pin, Token | +4% projectile damage | +10% damage to vampires and werewolves, +1 luck |
| Gehena Court | six Gehena pieces | +2 hearts | +2 armor, +1 damage |

The twelve original amulets keep their effects (code in `Trinkets.java`) and gained a slot kind and a Blood Level. Worn pieces appear on the character through the `Dressing` layer: a pendant on the chest, a belt, a cloak pin on the shoulder, a charm on the hip, a ring on the right hand and a reliquary on the back, each tinted with the piece's own colour (models `acc_*` generated by `tools/accessory_rigs.py`; hidden while transformed). **To test:** how the models sit over each armour set.

## 5. Alchemy and afflictions (implemented, to test in game)

New afflictions:

| Affliction | Effect | Comes from | Cure |
|---|---|---|---|
| Bleeding | Damage over time | Bloodletting, Thorned Skin, the cursed-bone brew | Antivenom Vial |
| Silver Poison | Damage over time and no healing for vampires and werewolves | The Silver Brand, Silver Bane III, Silver Load, silver dust bombs, its brew | Antivenom Vial |
| Garlic Burn | Damage over time for vampires | Eating garlic as a vampire, garlic braids, Garlic Ward, Garlic Charm, the Garlic Flask | Rosewater Vial |
| Blood Fever | Halves healing and energy gain | Nightshade eaten by a vampire, plague-bearers, its brew | Feverfew Tincture |
| Moon Madness | Pulses of nausea | Moon dust bombs and the Wolfsbane Flask on werewolves, its brew | Feverfew Tincture |

Each has a status effect icon, a potion, a splash, a lingering and a tipped arrow form.

Vanilla brewing: every Noctis potion is brewable in a vanilla brewing stand from an Awkward Potion, with **long** (redstone) and **strong** (glowstone) variants where they make sense, and every one follows through splash, lingering and tipped arrows. Consumables are gated by Blood Level: first brews 8, Eclipse/Sigil/Moon draughts 18, Mist/Bear/Stormheart 28, Sire's Vintage 40, Void Oil 50, **Royal Vintage, Elder's Draught and Eternal Decoction 55**. The Alchemist's Satchel carries nine bottles. The Cauldron of Blood stores up to three vials (comparator output, four visual levels). Advancements: Apothecary of Night, Counter-Poison, elder brews.

## 6. Vanilla integration (implemented, loaded by the server GameTest, to test in a real world)

- **Villagers.** Farmer 2 to 5 (buys garlic and nightshade, sells wolfsbane and mandrake seeds), cleric 2 to 5 (blank rune, rosewater, antivenom, Aegis and Vitae runes, feverfew, garlic charm), weaponsmith 2, 3 and 5 (silver shot, silver ingots, an enchanted silver brand), leatherworker 4 (beast hide jerkin), librarian 3 and 5 (Noctis books), cartographer 3 (a map to the nearest dungeon, structure tag `noctis:on_dungeon_maps`), wandering trader (satchel, blank rune, moonpetal seeds, Feather and Stag runes).
- **Loot.** Global loot modifiers add tables to the dungeon chests (`rich` and `vault`) and to vanilla chests, one tier per dimension: 1 Overworld (mineshafts, pyramids, strongholds, mansions, ancient cities, trial chambers), 2 Nether (bastions, fortresses, ruined portals), 3 End (end cities, the Void Observatory, Nyx Sanctum), 4 Gehena. Runes, books, accessories of fitting level, blank runes, cures and ichor; rune quality rises with the tier.
- **Advancements.** The missing ones (`oath`, `keystone`, `gehena`, `gate`, `contract`, `alchemy`) now exist. New: a road line `road_level_8` to `road_level_100` and one line per pact (signet, set, elder brew).
- **Tags.** Item, block and entity tags for vanilla armour, swords, enchantables, Noctis undead in `minecraft:undead` and `sensitive_to_smite`, silver, garlic wards, accessory kinds, runes, cures, alchemy ingredients.

## Files

Java: `Brews`, `Enchants`, `Runes`, `Accessories`, `Forge`, `Polish` (entry), `PolishClient` (screens and key), `PolishJei`; edits to `Trinkets`, `Exclusive`, `Veil`, `Alchemy`, `Armory`, `Dressing`, `Codex`, `NoctisJei`. Generators: `tools/gaps.py` (reads the Java tables as the source of truth), `tools/gaps_art.py`, `tools/accessory_rigs.py`. Tests: `PolishTest.java`, called from `PactTest.run`.
