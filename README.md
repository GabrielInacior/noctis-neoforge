# Noctis

**A gothic vampire-masquerade RPG for Minecraft Java 26.1.2 • NeoForge 26.1.2.130 • 0.3.2 alpha**

![Blood Cathedral in a naturally generated Crimson Grove](docs/gallery/natural.png)

Noctis turns Minecraft into a gothic RPG about blood, packs and orders. You bind a **pact**, swear the **Oath** of one of thirteen bloodlines, grow a character through a single skill web, cross the Nether and the End with a Pilgrim Key and finally open the Crimson Gate into **Gehena**, the endless red-skied realm where vampires and werewolves rule.

> **Status: alpha.** Everything below exists in the code and the data, and the automated GameTest covers the core systems. Much of it has been seen in the game only through staged captures, and it has not had long play sessions. Expect rough edges, and read [the test evidence](docs/TESTING.md) for what is observed and what is still unproven.

## What is in it

- **Three pacts, thirteen bloodlines.** Vampire (Vesper, Strigoi, Lilin, Draugr), Werewolf (Frostfang, Moonhowl, Bloodmaw, Thornhide and the bear-and-viking Bjornheim Hold) and Hunter (Dawn Order, Gunwardens, Arcanum, Nightblades). Each has its own colour, armour, weapons, spells, forms, architecture, faction, elder and book.
- **The Blood Web.** One RPG hub for attributes, permanent boons, unique passives and active arts. Skills grow with use through **mastery**, and forms are skills of their own that lengthen with mastery until they never end.
- **A progression road.** Overworld, Nether, End and then Gehena, gated by Blood Level (cap 100) and by bosses, with the elders, kings and final bosses tuned to the late levels. The numbers are in [the balance notes](docs/BALANCE.md).
- **Gehena.** A custom dimension with a permanent blood-red sky and moon, 15 biomes of its own blocks, its own lava and blood, caves, mega-cities, fortresses and cathedrals. Humans are blinded by a dense mist there unless they carry a Veilglass Lens.
- **Gear that is yours.** Five tiers of armour and weapons per bloodline, smithed from the mod's own ores, with 3D armour layers, capes and held models. Gear belongs to its pact, so a vampire cannot wear a hunter's armour.
- **Alchemy, runes and accessories.** Potions and tinctures per pact, enchantments, sockets and the Runeforge, curios and sets, and gear that feeds your energy.
- **A living world.** Factions with ranks, quests and trades, around 70 structures including dungeons in every dimension, 60+ creatures and a dozen bosses with their own arenas, animation clips and sounds.
- **Furniture and decoration.** Coffins that let vampires sleep through the day, stained glass for each clan, chandeliers, pews, banners and hundreds of architecture blocks.
- **Eight languages.** English is the source text, with Brazilian Portuguese, Spanish, French, German, Italian, Russian, Simplified Chinese and Japanese. Newly added strings may fall back to English until translated.
- **JEI support** for the alchemy, ritual and press recipes (optional).

![The Hall of Oaths](docs/gallery/hall-0.3.png)

## Play

1. Install NeoForge 26.1.2.130 for Minecraft 26.1.2, then put `noctis-0.3.2.jar` in the instance's `mods` folder. Keep one copy, and use the same file on the client and the server. There is no published release yet: build the JAR from source (see below).
2. Start a **new world**. Back up older worlds first, and do not open a modded save without its dimension definitions.
3. Press **K** to open the Grimoire and follow its Journey. Choose a pact by crafting and using its relic, then swear an Oath at the Hall of Oaths. Without an Oath your blood has no school: no form, no powers and no web.
4. Controls (all rebindable under *Controls → Noctis*): **K** Grimoire, **J** Blood Web, **,** Art Library, **Z** quick arts, **R** quick wheel, **V** form, **F5** to see your form, **F** and **R** inside the web to fit and recentre.

| Pact | First relic | Survival |
|---|---|---|
| Vampire | Bowl + redstone dust + spider eye | Blood replaces hunger. Feed in shadow and avoid direct sun. |
| Werewolf | Bone + leather + amethyst shard | Fury and food are separate. Faster in darkness, medium mist in Gehena. |
| Hunter | Iron ingot + gold ingot + coal | Vanilla hearts and hunger, with a separate Focus gauge. |

![Gehena, Court of Thorns](docs/gallery/gehena.png)

## Project index

- [Gehena generation](docs/GEHENA.md): the census, biome climate, ground, spawns and structure spacing of the Gehena dimension.
- [The Compact: story and lore](docs/LORE.md), [what lives where](docs/WORLD_MAP.md) and [the Nemesis core build plan](docs/PLAN_NEMESIS_CORE.md): the design for the Elders' Tesserae, the three paths (kill, betray, befriend), Gehena for vampires and the Limiar for werewolves. Design only.
- [The Limiar](docs/LIMIAR.md): role, biomes, exclusive blocks, spirits, sparse structures and sky of the Threshold dimension.
- [Realms](docs/REALMS.md): the Limiar as the werewolves' country and Gehena as the vampires' world: audit, what changed, gallery, weak points and next steps.
- [Place names](docs/PLACE_NAMES.md): a proper name for every village, castle, camp, dungeon and ruin, fixed per world, in seven voices, with discovery titles, a Gazetteer book and the API the atlas reads.
- [Player guide](docs/PLAY.md): skills, rituals, tiers, bosses and travel.
- [Recipe index](docs/RECIPES.md) from the actual data pack, and [ores, the gear ladder, the obtainability audit and the pacing model](docs/PROGRESSION.md); numbers and before/after in [BALANCE](docs/BALANCE.md).
- [Powers and spells](docs/POWERS.md): the 15 innate powers, the 39 pact arts, the 156 bloodline arts, the damage method, combos and what happens with no target.
- [Plain gear](docs/GEAR.md): tools, metal armour, armour from monster drops, the missing metal items, alloys, tonics, shears and metal blocks, and the round-two layer (whetstones and edges, ammunition, field gear, brewing-stand potions, refined ore, charms), the survey, numbers and weak points.
- [Ores of the realms](docs/ORES.md): the Gehena and Limiar variants of every vanilla ore, drops, tiers, worldgen numbers.
- [Art effects](docs/ART_FX.md): the 90 own 3D props of the 13 bloodlines, the recipe of every art, mastery and allies.
- [Balance notes](docs/BALANCE.md): Blood Level curve, boss levels, energy sources.
- [Might: the power fantasy](docs/MIGHT.md): the turn jump, growth, the Power Level, the world rebalance and the spell hook.
- [Polish pass](docs/POLISH.md) and the [gaps audit](docs/GAPS.md).
- [Screenshot gallery](docs/GALLERY.md), which separates natural terrain generation from staged previews.
- [Title screen](docs/TITLE.md): the blood moon scene, its layers and costs.
- [Build and authoring tools](docs/TOOLS.md): Java, Python, Blockbench and preview runs.
- [Town interiors](docs/INTERIORS.md): the furnishing engine, its rules, the per-building checklist, stair direction, sealed voids and reachability (`tools/voidfill.py`).
- [Dungeon and structure interiors](docs/INTERIORS_STRUCTURES.md): the room engine for dungeons, the ranked list of the 59 structures outside the towns, audit before and after, the generator-level rebuilds of seraph_gate, ember_bastion, penitent_monastery, vesper_manor, blood_cathedral and cinder_palace, the eighth batch (reachability audit, cathedral crypt, manor wings, monastery drums, open-air singles) the ninth (thorn_court towers and houses, big timber villages, road camps, ritual pit, loot-tier check) and the tenth (rooms by function in thorn_court, vharn_citadel, fang_hold, hunter_village, vesper_city and the nyx_sanctum nave).
- [Block texture density](docs/BLOCK_TEXTURES.md): the vanilla-level pixel density pass and its metrics.
- [Item icon craft](docs/ICON_TEXTURES.md): swords with their own silhouettes, one armour silhouette per line, tier and piece, rings and belts, the icon metric and what is not done.
- [Compass and World Map (the Atlas)](docs/ATLAS.md): quest tracking, the compass, the 3D map, its cache and numbers, the Nemesis adapter.
- [Enemy skins (mobs 17)](docs/MOBS17.md): why the enemies read smooth, the ranked list with numbers, the painter, before and after in the game and what is still weak.
- [The Noctis Guide](docs/GUIDE.md): the in-game encyclopedia, its page format, pictures, translation and tests; [pictures still to capture](docs/GUIDE_SHOTS.md).
- [The people of the towns](docs/POPULATION.md): townsfolk, keepers, guards, routines, barks and what is remembered.
- [Performance: method, numbers, budgets](docs/PERFORMANCE.md): the cost harness, before and after tables, what is still slow.
- [Test evidence and remaining work](docs/TESTING.md) and the [release history](CHANGELOG.md).
- [Translations](docs/i18n-report.md), the shared [glossary](docs/GLOSSARY.md) and the [Brazilian Portuguese glossary and lint rules](docs/PTBR_GLOSSARY.md).
- [Development handoff, in Portuguese](CLAUDE.md) and the [coordination log](docs/COORDENACAO.md).

## Build

You need **JDK 25** (Java 26 fails with a bytecode error) and the checked-in Gradle wrapper. From the project root:

```
.\gradlew.bat build              # Windows; use ./gradlew elsewhere
.\gradlew.bat runGameTestServer  # run separately, never together with another Gradle
```

The JAR lands in `build/libs/noctis-0.3.2.jar`. Building uses the committed JSON, NBT and PNG files and does not need Python or Blockbench. The Python generators in `tools/` (Pillow and `nbtlib`) rebuild models, textures, structures and sounds, and read the Minecraft client JAR from your own Gradle cache. The preview client in `src/preview` is a development tool and never ships in the JAR.

## Credits and license

**Modpacks are welcome.** The [Noctis License](LICENSE) lets anyone put the unmodified mod in a modpack on any platform (reward programmes included), make add-ons, datapacks, resource packs, translations and compatibility mods ([what can be extended](docs/ADDONS.md)), and publish videos and screenshots. Everything else is reserved: no standalone reuploads and no forks passed off as Noctis. Credit is appreciated.

Where the art comes from, plainly:

- The code, models, sounds, structures and most textures were made for this project, much of it by generator scripts written with AI assistance.
- The 19 ores of Gehena and the Limiar **reuse Minecraft's own ore vein pixels** on the realm's rock (16 of them copy the vanilla vein, 3 use the mod's own Overworld vein). Those pixels are Mojang's and the Noctis License does not cover them. The generator reads them from your own Minecraft client JAR.
- **Some item icons are AI generated:** 107 non-equipment icons started as candidates from the OpenAI Images API and were cleaned onto the 16x16 grid by `tools/oai_icons.py` (the list is `tools/oai_picks.json`).

Minecraft is a trademark of Mojang Studios and Noctis is not affiliated with it. The files from the NeoForge MDK template keep their [original terms](TEMPLATE_LICENSE.txt).
