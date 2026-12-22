# Add-ons, datapacks and resource packs

What can be extended or changed today, checked against the code on 22/12/2026. The permission to do it is in [LICENSE](../LICENSE). Nothing here has been
tried with a published add-on: it follows from how each file is loaded.

## Datapacks (namespace `noctis`, or your own)

The game loads these through its normal data pack system, so a pack can override Noctis's files or add its own:

| What | Where | Notes |
|---|---|---|
| Crafting, cooking, smithing and stonecutting recipes | `data/<ns>/recipe/` | Ship your own recipe unlock advancement with a new recipe. The in-game Guide keeps showing Noctis's original recipe: it reads the JAR, not your pack. |
| Advancements | `data/<ns>/advancement/` | Noctis awards its own ones by id from code; you may change how they look. |
| Loot tables | `data/noctis/loot_table/` | Block drops, chests and injected pools. Boss rewards are code and do not use loot tables. |
| Global loot modifiers | NeoForge `loot_modifiers` | |
| Where creatures spawn | `data/<ns>/neoforge/biome_modifier/` | Override `data/noctis/neoforge/biome_modifier/spawn_<kind>.json` with `{"type": "neoforge:none"}` to stop a kind, or add your own `neoforge:add_spawns`. The Overworld light rules and the gentle start still apply. |
| Structures | `data/<ns>/structure/`, `worldgen/structure`, `structure_set`, `template_pool`, `processor_list` | The structure type `noctis:grounded` and the placement type `noctis:spread` are available to your own structures. |
| Boss lairs in a structure | an armour stand in your template | Tags `noctis_lair` and `noctis_lair_<number>` wake the Noctis boss of that number (the order of `Dread.KINDS`, which may change between versions). |
| Biomes, features, carvers, noise, dimensions | `data/noctis/worldgen/`, `dimension/`, `dimension_type/` | Changing the realms in an existing world can leave seams. |
| Enchantments, damage types, trim patterns, villager trades | the matching `data/noctis/` folders | Some effects of an enchantment are coded by its id. |
| Tags | `data/noctis/tags/` | Read by the game: `block/limiar_ground` (where Limiar creatures spawn), `block/incorrect_for_<material>_tool`, `item/mistward` (items that hold the mist off), `item/<material>_tool_materials`, `item/repairs_<set>_armor`, `item/quiver_ammo`, `item/pouch_herbs`, and whatever the recipes and enchantment files refer to. The `entity_type` tags are not read by the mod. |

## Resource packs

Textures, block and item models, blockstates, item definitions, equipment assets, sounds and `sounds.json`, post effects and language files are loaded the
normal way and can be overridden. A new language only needs `assets/noctis/lang/<code>.json`; dialogue, quests, story and guide text are ordinary language
keys.

## Not extensible by a pack

These are read straight from the JAR, so a pack cannot change them:

- the creature, boss and prop rigs (`assets/noctis/rigs/`; their textures can be changed);
- the structure and layout of the dialogue, quest text variants, story, Guide pages, Nemesis lines and grammar, place-name lexicon, progression tables
  (doctrines, glyphs, feats) and the Blood Web layout. The words themselves can be translated or reworded through language keys.

Bloodlines, arts, bosses, creatures, factions, brews and rites are written in Java. There is no registry for adding more of them.

## Compatibility mods

Noctis registers ordinary blocks, items, entity types, effects and potions under `noctis:`, and posts or honours the usual NeoForge events. It has **no stable
Java API**: its classes are internal (package private) and change without notice, saved data included, until a first public release.
