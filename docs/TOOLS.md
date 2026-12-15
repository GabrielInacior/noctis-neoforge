# Build and art tools

Use JDK 25 and Gradle Wrapper on Minecraft 26.1. Run `gradlew.bat clean build` without preview properties for distribution, followed by `gradlew.bat runGameTestServer`. Use `python tools/check.py build/libs/noctis-0.3.0.jar` for asset and package checks. Regenerate the recipe list with `python tools/recipe_index.py`.

Install Python dependencies with `python -m pip install -r tools/requirements.txt`. Edit original models under blockbench in Blockbench. Validate exported box counts and animation tracks with check.py. Inspect the matching rig and texture alongside the source before committing.

- `tools/web_windows.py` authors the three fixed stained-glass backgrounds under textures/gui/web.
- `tools/vistas.py` draws four 174 × 136 pixel landscapes from scratch for the vampire skill panels.
- `tools/finish_landmarks.py` reapplies the finishing pass after world2.py. It can run directly on checked-in NBT. It leaves settlement footprints, entity lists and loot containers intact.
- `tools/structures.py` authors the additional landmarks. `tools/gehena_world.py` handles the dimension. Review the output diff after running generators. A full regeneration is unnecessary for building the mod.
- `gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=menus` records menus. Omit the showcase property for the flat-world architecture run. The preview creates a separate development save and exits after the last shot. See [Testing](TESTING.md).
