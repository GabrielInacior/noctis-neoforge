# Building a structure yourself and giving it to the mod

You can build in the game and hand the result to Noctis. The mod closes the glass, registers the structure and spaces it like the others.

1. **Build** it in a creative world (any version of the game that runs the mod). Use the blocks of the mod and vanilla blocks.
2. **Save it with a Structure Block.** Place a Structure Block (`/give @s structure_block`), set the mode to **Save**, give it a name without spaces (for example `my_chapel`), use **Detect** or set the size and the offset to cover the build with one empty row around it, then press **Save**. The game limit by hand is 48 x 48 x 48 blocks. Tick *Include entities* if you placed armour stands, paintings or item frames.
3. **Find the file.** `saves/<your world>/generated/minecraft/structures/my_chapel.nbt` (the folder is named after what you typed before a colon; with no colon it is `minecraft`). Copy it out of the save; never edit a personal save in place.
4. **Import it**, from the project folder:

   ```
   python tools/import_structure.py path/to/my_chapel.nbt my_chapel --biomes "#minecraft:is_forest" --spacing 40 --separation 20
   ```

   Use `--check` first to see a report and write nothing. The report lists blocks that are not in the game, spawners with no mob set (they would spawn pigs), and chests with no items and no loot table.
5. **Check it**: `python tools/check.py`, then a GameTest run, then walk through it with the preview client.

What the tool does for you: it closes every glass pane and iron bar against the walls around it (jigsaw pieces keep exactly the connections saved in the file), writes `data/noctis/structure/<id>.nbt`, and writes the jigsaw structure, the template pool and a structure set that uses the mod's own spacing rules (`noctis:spread`, which also applies the player's rarity setting).

What it leaves to you:
- **Chest loot.** A chest saved with items keeps them. For loot that varies, put a loot table on the chest: `/data merge block x y z {LootTable:"noctis:chests/room_library"}` before saving (the tables are in `data/noctis/loot_table/chests`).
- **Spawners.** Set the mob on the spawner before saving, so it is stored.
- **Other dimensions.** The registration is for the Overworld surface. For the Nether, the End, Gehena or the Limiar, or an underground structure, copy a neighbour in `worldgen/structure` and edit its biomes and start height by hand.
- **Structures larger than 48.** Build the parts as separate saves and tell me; joining pieces into one jigsaw needs a layout file.

## Retouching the structures that already exist

Every structure of the mod can be opened in one creative world, edited by hand, and written back into the templates.

1. `python tools/retouch_layout.py` lays all 279 structures out in rows (75 single structures, 21 dungeons assembled from their tiles, 168 settlement pieces and 36 wards) and writes `run/retouch/layout.json` and [RETOUCH_MAP.md](RETOUCH_MAP.md), the table with the corner coordinates of each one.
2. `./gradlew runClient -PnoctisPreview -PnoctisShowcase=retouch -PnoctisWorld=Noctis_Retouch` opens a flat creative world, places everything (a few minutes), floats a name tag at the north-west corner of each structure, saves, copies the untouched region files to `run/retouch/pristine` and leaves the game open. Teleport with `/tp @s x y z` using the map.
3. Edit with any block, including the mod's own. **Stay inside the footprint of each structure** (the size is in the map): blocks outside it are not read back. Do not break or move the jigsaw connectors of a dungeon; they appear as the block they turn into when the structure generates, and they are kept as they are.
4. Close the game, then `python tools/retouch_apply.py` shows what changed, structure by structure. `python tools/retouch_apply.py --apply [--only a,b]` writes the changes into `src/main/resources/data/noctis/structure/`.
5. Run `python tools/pane_fix.py` (closes any pane you moved) and `python tools/check.py`.

What is not carried back: entities, jigsaw connectors and the room variants of a dungeon (`v/*.nbt`). The generators in `tools/` still produce the old shape when they run again, so apply the edits last, or tell Claude which structures you touched.
