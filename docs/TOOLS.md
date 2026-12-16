# Build and art tools

## 0.3.2 authoring order

- `decor.py` provides base decor. Follow with `court.py` and its heraldry helpers, `joinery.py` for HallPieces and 75 props, and `lancets.py` for connected glass. `glyphs.py` produces spell sprites. `eggs.py` reads Fiends, Dread, Eggs and Denizens and draws 84 original icons. Run it whenever the creature list changes.
- Only rebuild landmarks from their source when needed. After rebuilding original templates, run `finish_landmarks.py` on the fresh landmarks, then `city_details.py`. The latter accepts a template name such as `blood_cathedral`. Run `road_camps.py` for camps and `wards.py` last for the modular city pools. Do not run the legacy world generator over hand-finished NBT without reapplying the finishing passes.
- `python tools/dungeons.py ivory_colossus --no-gallery` rebuilds an individual dungeon. The emitter calls `arena_finish.py` for the 16 supported arenas. Use a fresh export to change profiles. Preserve DataVersion 4786, block entities, jigsaw connectors and the foundation beneath Y=1. Use `NOCTIS_DUNGEON_SCRATCH` to redirect intermediate renders.
- Run `python tools/check_architecture.py`, `python tools/check_dungeons.py`, `python tools/recipe_index.py` and the package check below. Preview scenes include `hall` with environment variable `NOCTIS_HALL_PACT` set to 1, 2 or 3, `arenas`, `abbey`, `wards` and `courts`. Launch with `gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=hall`. Never ship the preview classes.

Use JDK 25 and Gradle Wrapper on Minecraft 26.1. Run `gradlew.bat clean build` without preview properties for distribution, followed by `gradlew.bat runGameTestServer`. Use `python tools/check.py build/libs/noctis-0.3.2.jar` for asset and package checks. Regenerate the recipe list with `python tools/recipe_index.py`.

Install Python dependencies with `python -m pip install -r tools/requirements.txt`. Edit original models under blockbench in Blockbench. Validate exported box counts and animation tracks with check.py. Inspect the matching rig and texture alongside the source before committing.

- `tools/web_windows.py` authors the three fixed stained-glass backgrounds under textures/gui/web.
- `tools/vistas.py` draws four 174 × 136 pixel landscapes from scratch for the vampire skill panels.
- `tools/finish_landmarks.py` reapplies the finishing pass after world2.py. It can run directly on checked-in NBT. It leaves settlement footprints, entity lists and loot containers intact.
- `tools/gore.py` draws the gore blocks of `Gore.java` (textures, animated pact flames, models, blockstates, loot, recipes under `recipe/gore`, tags, names); `--review` writes `docs/gallery/gore-0.3.png`.
- `tools/gore_dressing.py` runs after `tools/structures.py`. It applies the structures gore kit (`GORE_PLAN`) to the four 0.2 landmarks and the seven Gehena templates in place and skips templates already dressed. `--review --before DIR` writes the before/after close-ups.
- `tools/structures.py` authors the additional landmarks. `tools/gehena_world.py` handles the dimension. `tools/gehena_ground.py` (after flora) draws the Gehena ground, flesh and gore blocks; `--review DIR` writes comparison sheets and `docs/gallery/gehena-blocks-0.3.png`. `tools/gehena_palette.py` runs last and remaps vanilla blocks in the Gehena templates. Review the output diff after running generators. A full regeneration is unnecessary for building the mod.
- `tools/rooftop.py` (after `decor.py` and `joinery.py`) draws the 11 roof blocks of each bloodline that `Rooftop.java` registers, redoes the tent models and the `frost_tiles` texture, and writes recipes, loot, tags and names; `--review` writes `docs/gallery/roofs-0.3.png` (run `roof_dressing.py --review` first for the before and after panels). `tools/roof_dressing.py` (after `chandelier_dressing.py`) converts the roofs of already-built templates in place and skips what is converted; `python tools/roof_dressing.py vesper_town --dry` counts without writing. `T.gable(..., line="vesper")` and `T.hip(..., line=...)` in `structures.py` build new roofs from the same family.
- `tools/crypt.py` draws the furnishing blocks of `Crypt.java` (textures, models, blockstates, loot, names; tags and recipes only once `Crypt.init()` is wired); `--review` writes `docs/gallery/crypt-0.3.png`.
- `tools/dungeons.py` (after `tools/towns.py`, before `tools/gore_dressing.py`) builds the 20 giant structures, cuts each into jigsaw pieces of at most 48 blocks, writes pools, structure JSON with `max_distance_from_center` checked against the 128 limit, biome tags, tiered loot and the giant structure sets. `python tools/dungeons.py <id> ...` rebuilds only those ids; renders go to the scratchpad (`NOCTIS_DUNGEON_SCRATCH`) and the gallery `docs/gallery/dungeons-0.3.png` is refreshed from them (`--no-gallery` skips it).
- `gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=menus` records menus. Omit the showcase property for the flat-world architecture run. The preview creates a separate development save and exits after the last shot. See [Testing](TESTING.md).

`python tools/ores.py` writes ores, materials, templates, the smithing ladder, Overworld and Nether ore features and template loot ([PROGRESSION](PROGRESSION.md)); `--gallery` refreshes `docs/gallery/ores-0.3.png`. Run `python tools/gehena_world.py` after it.

## Translations

- All player-visible text in Java goes through `T.tr("English", args...)` (common side, returns a translatable component with the English as fallback) or `TC.s("English", args...)` (client side, for screens that draw plain strings). `T.n("English")` only marks a table entry that a display site translates later. Keys are `noctis.t.<slug>.<hash>`, so the English text is the key's identity; art, bloodline, alchemy and UI tables use structured keys (`noctis.art.<id>.name`, `noctis.bl.<id>.motto`).
- `python tools/i18n.py` scans the Java sources and the tables, merges new English entries into `en_us.json` without touching other generators' keys, prunes stale `noctis.t.*` keys, validates placeholders and `§` codes in every language file, and rewrites `docs/i18n-report.md`. `--check` writes nothing and fails on errors; `tools/check.py` runs it. `tools/generate.py` runs it last.
- Translations live in `assets/noctis/lang/<code>.json` (`pt_br`, `es_es`, `fr_fr`, `de_de`, `it_it`, `ru_ru`, `zh_cn`, `ja_jp`). Terms are fixed in [GLOSSARY.md](GLOSSARY.md). Never translate by editing Java: change the English string, run `i18n.py`, then add the new keys to each language. Names the game logic matches by text (clan guards, Sovereigns, Gehena kings, thralls) stay English on purpose.

## Icon passes (0.3 silhouette pass)

`tools/icons_pass.py` (after `ui_lines.py`): sigils 20-24 per line, arts.png contrast lift, `docs/gallery/hud-icons-0.3.png`. `tools/icons_items.py` (after `curios.py`): books, ingots, dusts, opal, shard, `docs/gallery/icons-books-gems-0.3.png`. `tools/eggs.py`: all spawn eggs and `docs/gallery/eggs-0.3.png`. Both passes are idempotent and need the patched Minecraft jar only for the gallery sheets.


## Salons and city dressing

`python tools/salon.py [--review [ids]]` writes the 158 Salon blocks (textures, models, blockstates, items, recipes, loot, lang, tags, `SalonPieces.java`) and renders the catalogue to `docs/gallery/salon-0.3.png`. `python tools/city_dressing.py` furnishes the settlement templates in place after `chandelier_dressing.py`; `--src DIR --out DIR` is a dry run, `--review` renders `docs/gallery/cities-unique-0.3.png`. Programmes are in `tools/city_plans.py`.

## Coffins and the redress pass

- `python tools/coffin.py [--review]` writes the 10 coffin blocks (textures from `coffin_tex.py`, models, blockstates, items, loot, recipes, names, axe tag); `--review` renders `docs/gallery/coffins-0.3.png`. In `generate.py` after `salon.py`.
- `python tools/redress.py [names]` furnishes the templates listed in `redress_plans.py` in place (nbtlib); `--audit` prints rooms, roles and programmes without writing; `--src DIR --out DIR` dry run; `--review` renders `docs/gallery/redress-0.3.png` (run it before the real pass, it skips dressed templates). In `generate.py` after `city_dressing.py`. To add a structure, add a line in `plans()` with its style, coffin and the programmes for the ground, upper and under floors.

## Bjornheim Hold generators

- Armour and capes: `tools/bjorn_gear.py` (with `ores.py`, `regalia.py`, `armory.py`). Greataxes: `lineage.py`, `arsenal.py`, then `held.py` (held must follow armory and lineage); shield: `armory.py`.
- Decor, roofs, salon, chandelier, altar: `tools/bjorn_decor.py`, called by `decor.py`, `court.py`, `joinery.py`, `rooftop.py`, `chandeliers.py`, `hall.py` (run in that order). `joinery.py` rewrites `HallPieces.java` and has a `CLAN` map.
- Forms and wolves: `forms.py` (`--thaw`, `STRETCH` table), `traits.py`; NPCs: `townsfolk.py`, then `eggs.py` after any boss rig change.
- Dungeon and bosses: `tools/bjorn_hall.py` via `python tools/dungeons.py bjornheim_mead_hall --no-gallery`; `bosses.py` `Rig.reshape()`.
- Village and ship: `towns.py bjornheim_steading`, `structures.py bjorn_longship`; run with a manifest snapshot, a filtered run must not touch other towns.
- Sounds: `tools/sounds.py` (marked Bjornheim block; do not rerun `oath_audio.py`). Blood: `blood.py`, `gehena_world.py`, `gehena_palette.py`.
