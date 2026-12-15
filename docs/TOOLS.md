# Build and art tools

Use JDK 25 and Gradle Wrapper on Minecraft 26.1. Run `gradlew.bat clean build` without preview properties for distribution, followed by `gradlew.bat runGameTestServer`. Use `python tools/check.py build/libs/noctis-0.3.0.jar` for asset and package checks. Regenerate the recipe list with `python tools/recipe_index.py`.

Install Python dependencies with `python -m pip install -r tools/requirements.txt`. Edit original models under blockbench in Blockbench. Validate exported box counts and animation tracks with check.py. Inspect the matching rig and texture alongside the source before committing.

- `tools/web_windows.py` authors the three fixed stained-glass backgrounds under textures/gui/web.
- `tools/vistas.py` draws four 174 × 136 pixel landscapes from scratch for the vampire skill panels.
- `tools/finish_landmarks.py` reapplies the finishing pass after world2.py. It can run directly on checked-in NBT. It leaves settlement footprints, entity lists and loot containers intact.
- `tools/gore.py` draws the gore blocks of `Gore.java` (textures, animated pact flames, models, blockstates, loot, recipes under `recipe/gore`, tags, names); `--review` writes `docs/gallery/gore-0.3.png`.
- `tools/gore_dressing.py` runs after `tools/structures.py`. It applies the structures gore kit (`GORE_PLAN`) to the four 0.2 landmarks and the seven Gehena templates in place and skips templates already dressed. `--review --before DIR` writes the before/after close-ups.
- `tools/structures.py` authors the additional landmarks. `tools/gehena_world.py` handles the dimension. `tools/gehena_ground.py` (after flora) draws the Gehena ground, flesh and gore blocks; `--review DIR` writes comparison sheets and `docs/gallery/gehena-blocks-0.3.png`. `tools/gehena_palette.py` runs last and remaps vanilla blocks in the Gehena templates. Review the output diff after running generators. A full regeneration is unnecessary for building the mod.
- `tools/crypt.py` draws the furnishing blocks of `Crypt.java` (textures, models, blockstates, loot, names; tags and recipes only once `Crypt.init()` is wired); `--review` writes `docs/gallery/crypt-0.3.png`.
- `tools/dungeons.py` (after `tools/towns.py`, before `tools/gore_dressing.py`) builds the 20 giant structures, cuts each into jigsaw pieces of at most 48 blocks, writes pools, structure JSON with `max_distance_from_center` checked against the 128 limit, biome tags, tiered loot and the giant structure sets. `python tools/dungeons.py <id> ...` rebuilds only those ids; renders go to the scratchpad (`NOCTIS_DUNGEON_SCRATCH`) and the gallery `docs/gallery/dungeons-0.3.png` is refreshed from them (`--no-gallery` skips it).
- `gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=menus` records menus. Omit the showcase property for the flat-world architecture run. The preview creates a separate development save and exits after the last shot. See [Testing](TESTING.md).

`python tools/ores.py` writes ores, materials, templates, the smithing ladder, Overworld and Nether ore features and template loot ([PROGRESSION](PROGRESSION.md)); `--gallery` refreshes `docs/gallery/ores-0.3.png`. Run `python tools/gehena_world.py` after it.
