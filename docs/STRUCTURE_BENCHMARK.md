# Structure benchmark: how furnished are we next to other dungeon mods? (19/12/2026)

Owner request: compare our giant structures with the builds of well known structure mods, study the principles, never copy. This page is the measured comparison. **Observed** = measured by script on real files; **not done** = said so.

## Method

- Downloaded into a scratch folder outside the repository (Windows temp scratchpad): When Dungeons Arise 2.1.68 (Minecraft 1.21.1, NeoForge jar), Dungeons and Taverns 6.2.0 (datapack zip, Minecraft 26.3/26.4 line) and YUNG's Better Dungeons 6.1.1 (26.1.2 NeoForge jar). Not downloaded: Integrated Dungeons and Structures and Repurposed Structures (no build found under the Modrinth slugs tried), Ice and Fire and Dungeon Crawl (not attempted, budget). Nothing of theirs is in the repo, in our jar or in our build; only the numbers below are kept.
- `python tools/structure_benchmark.py <label> <folder or .nbt> ...` reads every template in place and applies the same name-based rules as `tools/emptiness.py` (furnishing, soft decor, containers, story carriers) to each template alone: roofed standing cells (floor, two free cells, ceiling within 13), counts per 1000 of those cells, lights, share of cells with nothing within a 5x4x5 box. Different block names are matched by the same regular expressions, so a mod that uses unusual blocks for furniture is under-counted; a mod that uses many bookshelves for walls is over-counted.
- Our row is `crimson_castle` (18 templates) before (commit 82b1d53b) and after this rework.

## Numbers (per 1000 indoor cells; templates with at least 60 indoor cells, largest-only rows in brackets)

| set | furnishing | soft decor | containers | story carriers | lights | bare share | distinct furnishing kinds per template (mean) |
|---|---|---|---|---|---|---|---|
| Noctis crimson_castle before | 23.6 | 90.4 | 1.5 | 2.7 | 45.5 | 51% | 5.2 |
| **Noctis crimson_castle after** | **77.5** | **135.3** | **7.1** | **14.6** | **58.8** | **45%** | **9.7** |
| When Dungeons Arise (877 templates) | 77.0 [94.0] | 123.4 [135.7] | 5.0 [3.0] | 75.4 [92.0] | 30.9 [22.2] | 69% [70%] | 1.9 [4.0] |
| Dungeons and Taverns (5226 templates) | 20.2 [23.5] | 147.7 [83.4] | 4.3 [2.6] | 12.2 [17.5] | 14.7 [15.4] | 70% [70%] | 0.8 [2.6] |
| YUNG's Better Dungeons (227 small pieces) | 10.8 | 78.0 | 10.8 | 0 | 0.4 | 91% | 0.2 |

Reading it honestly:

- Before the rework we sat at the level of Dungeons and Taverns for furnishing (about 24 per 1000 cells) and far under When Dungeons Arise. After it we match WDA on furnishing, pass it on containers, lights, variety of furniture and bare share, and are about level on soft decor.
- Our weak spot is story carriers: WDA counts about five times ours (bookshelf walls, signs). Our number counts lecterns, signs and bookshelves; the castle has 14.6 per 1000, WDA 75. More wall shelving and signs would close that, and it was not done.
- YUNG's pieces are small corridors and rooms that the mod fills with code (spawners, loot, random props at generation time), so a static template count says little about them. Dungeons and Taverns is built from many small roofed props over tiny rooms; its low furnishing figure reflects that most volumes are thin shells.
- The metric is name-based and static. It does not see lighting quality, silhouette, layout or how the pieces feel when walked. It was not a substitute for walking the structures; **no in-game walk of the other mods was done** (no 1.21.1 NeoForge instance was set up; budget). The contact sheets in `docs/gallery/struct-*` show only our castle.

## After the thirteenth batch (19/12/2026)

Same script (`tools/emptiness.py`, per 1000 indoor cells), the castle finished and two more giants furnished with the same kit:

| structure | furnishing | soft decor | containers | story carriers | bare share |
|---|---|---|---|---|---|
| crimson_castle | 90.7 | 188.7 | 8.6 | 20 | 24.4% |
| gallows_fort (was 36.4) | 83.5 | 271.2 | 16.6 | 17 | 26.1% |
| plague_asylum (was 35.0) | 106.8 | 393.3 | 6.2 | 28 | 8.3% |
| When Dungeons Arise | 77.0 | 123.4 | 5.0 | 75.4 | 69% |

We pass WDA on furnishing, soft decor and containers in all three; story carriers (signs, shelves, lecterns) are still about a quarter of WDA per cell; the bare share is far under WDA because our structures are single large buildings, not many small corridors. Details in docs/INTERIORS_STRUCTURES.md.

## Principles taken (and applied in `tools/castle_kit.py`)

1. Layers: big furniture, then small things (candles, pots, urns, bones, cobwebs, framed items) on cells that touch a wall or a piece, never in the walking line (`Kit.layers`).
2. A room has a job and proof of it: signs at the door, a lectern book that says what happened there, a chest with loot of that trade (`tools/castle_loot.py`), a guard post in the barracks.
3. Floors with a field and an accent, ceiling beams, hanging lights on a grid (`Kit.floor`, `Kit.beams`, `Kit.lights`), so no room is a flat box.
4. Set pieces per room type (high table and braziers in the hall, coffins and an empty alcove in the crypt, the gallery of casts with one empty frame) rather than the same scatter everywhere.
5. Secrets and gates: a locked chest keyed by an item found elsewhere, a cracked wall behind the crypt, a hidden study.

## Photographs (`tools/bench_scene.py`, preview scene `benchwalk`, `tools/bench_sheets.py`)

Same client, same flat world, same noon, same camera rules: a template is read from disk and placed, the camera stands in a corner of a room looking at its middle, 1280x800.

- Ours before and after use the same camera in the same spot (rooms of the castle kit; the before files come from commit 82b1d53b). Committed: `docs/gallery/struct-compare-ours-<room>.png` (hall, library, crypt, treasury, kitchen, cell, corridor, exterior).
- Four-column sheets and `struct-compare-overview.png` (ours before | ours after | When Dungeons Arise | Dungeons and Taverns) are written to `docs/gallery/benchmark-local/`, which is git-ignored because they contain other mods' work. The owner can open them locally.
- **Weak points, honestly.** (1) The after rooms are clearly fuller in the hall and library; the crypt, cell and treasury differ less, they are dark and the cell hall is still mostly a corridor of cages. (2) The other mods' pictures are unreliable: rooms were picked automatically from the biggest templates by what they contain, the camera is in a corner, and templates are placed alone, without the rest of their structure, their custom blocks (When Dungeons Arise uses its own) and entities (1.21.1 files are not run through the data fixer), so several of their shots are empty, dark or show a wall. Treat the numbers table above as the comparison and these shots as a rough look. A fair photo comparison needs rooms chosen by hand in each mod's own instance. (3) No natural-generation walk of the other mods was done.
