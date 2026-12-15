# Noctis

**A gothic RPG for Minecraft Java 26.1 • NeoForge 26.1.0.19-beta • 0.3.0 alpha**

![Blood Cathedral in a naturally generated Crimson Grove](docs/gallery/natural.png)

Choose a pact, hunt monsters for renown and decide how to spend sixteen points across twenty skills. Enter the Threshold to reach the twilight settlements. Carry the Pilgrim Key through the Nether and the End to challenge the ancient courts of Gehena.

Twelve bloodlines share three pacts. The Blood Web adds 169 nodes including twelve permanent boons. Press **J** for the web, **F** inside it to fit the map, **R** to recenter and **L** in the world for the Art Library. [Read the integration notes in Portuguese](docs/COORDENACAO.md).

![Vesper Grimoire](docs/gallery/showcase_menu_vesper.png)

## Play

1. Install the matching NeoForge version and place the [release JAR](https://github.com/GabrielInacior/noctis-neoforge/releases/tag/v0.3.0-alpha) in the instance's mods directory. Keep one copy. Clients and servers need the same version. No external gameplay libraries are required.
2. Start a new world for the full generation changes. Back up older saves before upgrading. Do not open a modded save without its dimension definitions.
3. Press **K** to open the Grimoire and follow **Journey**. Choose a pact on the Pact page by crafting and using the corresponding relic. The Creative inventory has a **Noctis** tab.
4. Use **R** for the quick wheel, **1–5** while it is open, **V** to transform and **F5** to see your form. These bindings are configurable in Minecraft Controls.

| Pact | First relic | Survival |
|---|---|---|
| Vampire | Bowl + redstone dust + spider eye | Blood replaces the hunger icons. Feed in shadow and avoid direct sun. |
| Werewolf | Bone + leather + amethyst shard | Fury and food have separate rows. Gain speed in darkness. |
| Hunter | Iron ingot + gold ingot + coal | Vanilla hearts and hunger, with a separate Focus gauge. |

![Gehena, Court of Thorns](docs/gallery/gehena.png)

## Project index

- [Player guide](docs/PLAY.md) covers skills, rituals, tiers, bosses and travel.
- [Complete recipe index](docs/RECIPES.md) lists shaped and shapeless recipes from the actual data pack.
- [Ores and the gear ladder](docs/PROGRESSION.md) explains where every ore spawns and how gear climbs from Initiate to Eternal at the smithing table.
- [Screenshot gallery](docs/GALLERY.md) distinguishes terrain generation from staged previews.
- [Build and authoring tools](docs/TOOLS.md) describes Java, Python, Blockbench and preview runs.
- [Test evidence and remaining work](docs/TESTING.md) describes the scope of the alpha.
- [Development handoff in Portuguese](CLAUDE.md) outlines safe parallel work and data contracts.
- [Release history](CHANGELOG.md) records changes.

## Build

Use a JDK 25 installation and the checked-in wrapper. From the project root on Windows run `.\gradlew.bat clean build` and then `.\gradlew.bat runGameTestServer` separately. Output goes to `build/libs/noctis-0.3.0.jar`.

The source includes original Blockbench projects, generated assets and the generation scripts. The NeoForge MDK template retains its [original terms](TEMPLATE_LICENSE.txt). The mod metadata declares All Rights Reserved for the original project.

