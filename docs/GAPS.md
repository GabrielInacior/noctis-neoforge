# Generic gaps audit (0.3.2, polish pass)

Goal: bring the parts every big content mod has (enchantments, runes and sockets, accessories, potions, vanilla hooks) to the standard of Cataclysm, Ice and Fire and Vampire: The Masquerade. This page lists what the audit found and where each finding was closed. The systems are described in [POLISH.md](POLISH.md).

Legend: **Found** = observed in the code or data before the pass. **Closed** = implemented, compiles and is covered by the GameTest where noted. Nothing here has been played in a client yet (see [TESTING.md](TESTING.md)).

## Findings

| # | Area | Found | Closed by |
|---|---|---|---|
| 1 | Enchantments | The mod registered no enchantments at all and no Noctis gear could take Protection, Unbreaking or Mending because the armour and blades were missing from the vanilla item tags (`head_armor`, `chest_armor`, `leg_armor`, `foot_armor`, `swords`, `enchantable/*`). Guns were not enchantable. | 19 data-driven enchantments, the tag set, `Armory` guns `.enchantable(1)` |
| 2 | Undead | Noctis undead (ghouls, wights and the rest) were not in `minecraft:undead` or `sensitive_to_smite`, so Smite, the Dawn knight bonus, necrophage oil and Gravebound did not see them. | `tools/gaps.py` entity tags (optional entries) |
| 3 | Runes | 15 runes, one quality, no clan identity, the Runeforge was a right-click with no preview and no way to take a rune back out. | 33 runes, four qualities, Runeforge menu, Sanguine rules |
| 4 | Accessories | 12 amulets with 2 to 4 slots, no screen, no worn visual, no Blood Level gating, no sets and no ring, belt, pin, charm or relic. | Accessories system, 9 slots, 27 pieces, 4 sets |
| 5 | Alchemy | No afflictions with cures, consumables ignored the Blood Level, no vanilla brewing stand support, no tipped arrows, no long or strong variants. | `Brews.java` |
| 6 | Advancements | The Java awarded `oath`, `keystone`, `gehena`, `gate`, `contract` and `alchemy` but no such advancement file existed. The tree had no road line. | 30+ advancement files, `road_level_*` chain |
| 7 | Trades | No villager trade, no cartographer map, no wandering trader offer for any Noctis item. | `villager_trade` JSON and tags |
| 8 | Loot | No Noctis item in any vanilla chest, bastion, end city or ancient city. | Global loot modifiers, four tiers |
| 9 | Language | `tipped_arrow` and `lingering_potion` keys missing for Noctis potions. | Generated lang keys |
| 10 | Exploits | Repair ingredient of Noctis armour is the vanilla base material (iron, diamond, netherite): allowed on purpose. Clan runes could be socketed into any gear of the pact. Garlic, wolfsbane, nightshade, mandrake and moonpetal are all reachable from seeds, so no herb is a dead end. 110 items without recipe or loot are only spawn eggs, oath altars and `spiritstone` (intentional). | Clan runes now also check the bloodline of the gear |

## Decisions

- **Curios-style API.** Noctis does not depend on a third-party slot API: none was verified for NeoForge 26.1 in this pass and the brief asked for no external gameplay libraries. The mod ships its own accessory container instead (see POLISH.md). If a slot API appears later the nine slots map one to one to its identifiers (`ring` x2, `necklace` x2, `charm` x2, `belt`, `brooch`, `curio`).
- **No save migration.** Rune entries, accessory storage and the amulet keys changed shape freely, as the project decision of 15/12/2026 allows.
- **Enchantments are not a second progression.** Every Noctis enchantment either belongs to one pact school (and is stronger for that pact) or is shared. The Sanguine Anvil gates their level by Blood Level.

## Still open

- Worn accessory models (`acc_*` rigs through the `Dressing` layer) are generated and wired but have never been rendered in a client. Check how they sit over each armour set.
- JEI shows notes for the new stations, accessories and satchel, and brews appear in the existing alchemy categories. There is no dedicated JEI category for Anvil offers or rune merges yet.
- The Codex has a new chapter (The Craft); the screen widths of its long entries are unchecked.
- Villager trade, loot and brewing data parse and load in the server GameTest; none of it has been exercised in a real world.
