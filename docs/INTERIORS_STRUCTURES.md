# Interiors outside the towns (Epic 1, part 2)

Status 16/12/2026. Method and engine for the **dungeons and single-piece structures**; the town buildings are in [INTERIORS](INTERIORS.md). Labels: **implemented** (code and NBT regenerated), **observed** (seen in plan or isometric renders and in the audit, not in the game), **inferred** (reasoned from rules), **to test** (needs a client run, see TESTING).

## What exists

59 structures outside the towns: 38 single templates (`structure/<id>.nbt`, written by `tools/structures.py`) and 21 dungeons (`structure/dungeons/<id>/`, jigsaw pieces, written by `tools/dungeons.py`). The 36 ward pieces under `structure/wards/` belong to the town system and were not reviewed. Hall.java was not touched.

Honest scope (third batch, 16/12/2026): **thirteen dungeons are authored room by room**: black_cathedral, crimson_castle, cinder_forge (second batch) and blood_citadel, bone_basilica, void_cathedral, glacial_catacombs, werewolf_den, witchfinder_spire, gallows_fort, plague_asylum, sunken_catacombs, drowned_abbey (third batch). Their underground rooms (crypt, ossuary, prison, treasury, vault, torture, ritual, forge) and the boss antechambers of the boss dungeons are built from recipes by `tools/dungeon_auto.py`. The other **eight dungeons** (bone_colosseum, silver_mine, basalt_prison, astral_observatory, end_ossuary, flesh_labyrinth, ivory_colossus, bjornheim_mead_hall) have the whole-template passes and the generic recipes only. The **38 singles** have light, orientation, chest settling and a few hand fixes; their rooms are the generators' own. The room-by-room status of each structure is in the table below and in "Third batch".

## Ranked list and status

Rank 1, bosses and main bases (player meets them first)

| Structure | Generator | Status |
|---|---|---|
| black_cathedral (dungeon, Overworld) | dungeons.py + dungeon_dress.py zones | **Room by room**: nave with 8 rows of pews facing the altar, aisle carpet, lectern; choir stalls and candelabra; crossing tomb; sacristy; side chapels with altar groups; scriptoria; baptistery; ossuary; shrine; chests only in sacristy, scriptoria, chapels, ossuary. 55 lamp posts, spawners on plinths. The old pews faced away from the altar (fixed). |
| crimson_castle (dungeon, Maren) | dungeons.py | Recipes for bailey chapel (pews, carpet) and barracks (beds, chest barrel), lamp posts on the keep floors, trapped-chest vault fixed (see below). Throne hall/keep rooms not authored. Arena untouched. |
| blood_citadel, bone_basilica, void_cathedral, glacial_catacombs, werewolf_den, witchfinder_spire, gallows_fort, plague_asylum, sunken_catacombs, drowned_abbey | dungeons.py, dungeon_dress.py, dungeon_auto.py, dungeon_caves.py | **Room by room** (third batch, see "Third batch"). |
| cinder_forge | dungeons.py, dungeon_rooms.py | Room by room (second batch); the south-west prison keeps the generator's decoration (since the third batch's `prison` recipe exists it could use it). |
| bone_colosseum, silver_mine, basalt_prison, astral_observatory, end_ossuary, flesh_labyrinth, ivory_colossus, bjornheim_mead_hall | dungeons.py | **Fourth batch: room by room (see below).** Earlier note: generic passes plus the recipes of the seven first kinds and, where they have the kinds, the auto recipes. astral_observatory: the four dead stairs are fixed (cornice and floor border no longer cover the stairwell). Not authored. |
| Hall of Oaths | Hall.java | Not touched (owner rule). |

Rank 2 to 4, singles (castle_dress.py: light and orientation only)

blood_cathedral, vesper_manor, vesper_city, thorn_court, ivory_keep, seraph_gate, vharn_citadel, nyx_sanctum, cinder_palace, dawn_chapel, penitent_monastery, scarlet_belfry, lilin_spire, ember_bastion, fang_hold, frost_longhouse, winter_lodge, winter_moot, gunwarden_watchtower, hunter_village, hunters_last_stand, lantern_hospice, nightblade_hideout, bloodmaw_camp, ashen_warren, velvet_caravan, draugr_barrow, strigoi_crypt, moonhowl_circle, thornhide_grove, witchfinder_pyre, vesper_blood_shrine, void_observatory, arcanum_observatory, capela, circulo, sunken_cathedral, bjorn_longship. Left with their original rooms. Their remaining faults (open-floor chests: frost_longhouse 3, gunwarden_watchtower 2, draugr_barrow 2, void_observatory 2, strigoi_crypt 2, ashen_warren 2; shut chests in seraph_gate and sunken_cathedral; floating pieces in arcanum_observatory 3) are in the audit table.

## Room-by-room method

A dungeon room is a `rooms.Zone`: a rectangle on one floor with a **kind** (purpose), read for its openings (a doorway keeps three free cells inward, an open side stays open). A recipe places pieces with an **access cell**; `Zone.finish()` flood-fills the floor from the doors and **undoes** every piece that cuts a route or whose access cell is unreachable. Wall furniture (bookcases, racks, thrones) needs a wall behind it over its full height. Loot logic: a chest goes only where the kind says so (sacristy, scriptorium, armory, barracks barrel, treasury, ossuary, boss antechamber), against a wall, front free, lid free, with the loot table the generator already used (`dungeons/<id>_{common,rich,vault}`); no new table was created.

| Kind | Recipe contents |
|---|---|
| nave / chapel | altar group (altar, candelabra, kneeler, statue), pews in rows facing the altar with a 2-wide aisle, aisle carpet, wall bays (candelabrum, banner, statue), lectern |
| side chapel, sacristy, baptistery | small altar group or font, vestment chest (sacristy), bays |
| scriptorium, library | reading desks with lecterns, bookcases against walls, a false bookcase and cache kept from the old generator |
| feast hall | long tables with benches in rows, hearth, trophies, banners, chandelier |
| barracks | bunks along the walls, footlockers, weapon rack, barrel |
| armory | racks, anvil, dummies, weapon chest |
| laboratory | cauldron and brewing benches, shelves, reagent chest |
| kitchen, cellar | hearth and tables, wine racks, barrels |
| ossuary, shrine | niches with skulls and candles, small altar, urn |
| treasury, vault | display plinths and a gold dais; chests with the vault table (tier 3) in the wall slots, nothing in the open (crimson_castle, the vaults of the third batch) |
| war room, bedchamber, throne hall | map table and banners; bed pair, wardrobe, private altar; dais, throne, long carpet, braziers (crimson_castle) |
| watch room | racks, arrow barrels, braziers, map table with two stools, sentry bunk (gallows_fort, plague_asylum) |
| ward, surgery, torture chamber | beds in rows with curtains; operating tables, instrument shelves; racks, iron maidens, blood pools (plague_asylum, gallows_fort, sunken_catacombs) |
| crypt hall, ossuary hall | sarcophagus bays (an inner double row when the room is 14 or more wide), altar, black carpet, an opened sarcophagus, braziers; ossuary shelves and skull heaps |
| prison block | 3x3 cells with iron bars and doors, a cot, a chained prisoner or hay, a cauldron; guard desk, iron maiden or rack at the end, runner, lanterns |
| ritual chamber | rune ring and cross inlaid in the floor, blood altar on a plinth, ring of eight candelabra and skull candles, braziers on the diagonals, statues and banners in the bays |
| antechamber | before a boss arena: a runner to the door, statue, banner and brazier bays, a sealed-gate relief (crying obsidian with brazier flanks), a lore lectern with skull candles, optional extra rows (mortuary slabs, sarcophagi) |
| belfry | bench, candle racks, banners, statue and lectern on a tower floor (black_cathedral's two bell towers) |
| cave recipes (`dungeon_caves.py`) | werewolf_den: midden (fire ring, log benches, hide drums, bone heaps), whelping den (pallets, mother's nest, hidden chest), larder (racks, cauldron, crates), moon pool (rune stones, moonfire braziers, wolf shrine), hoard (dais with treasure pile, four chests) |

Whole-template passes (all 21 dungeons): **settle_chests** (chest against a wall with free front and lid; a chest written into the floor layer is lifted onto it; trapped chests untouched), **orient_props** (wall props turned to the open side), **spawner_dais** (3x3 plinth, four candles, 5x5 cleared of furniture), **lamp_posts** (block-light flood fill; lantern posts against walls until no standing indoor cell is at light 0), braziers floating in the air stand on the floor.

Bug fixed in the generator, `deco_trap2` (vault trap rooms of crimson_castle, blood_citadel, cinder_forge): the dispenser sat **on the lid** of each trapped chest, so the chest could not be opened. It now stands beside the chest; a trapped chest powers every neighbour.

## Audit before and after

`python tools/audit_structures.py` (stitches the jigsaw pieces; counts: floating, blocked and shut chests, chests in open floor, chests without loot table, buried or floating spawners, dead stairs, blocked doors, blocked ladder feet; dark = standing indoor cells at block light 0).

| Finding | Before | After |
|---|---|---|
| floating pieces | 20 | 8 |
| blocked chest (solid over lid) | 23 | 7 |
| chest shut in | 38 | 10 |
| chest in open floor | 85 | 18 |
| chest without loot table | 0 | 0 |
| spawner buried | 4 | 5 |
| dead stairs | 9 | 6 |
| blocked doors | 9 | 9 |
| ladder foot blocked | 2 | 2 |
| **total (59 structures)** | **190** | **65** |
| dark indoor floor, 21 dungeons | 56.7% | 11.1% |
| dark indoor floor, 38 singles | 33.3% | 8.1% |

The 21 dungeons went from 142 findings to 25; the singles from 48 to 40 (only light and orientation were done there). Per dungeon (findings, dark %): black_cathedral 7 to 2 (67 to 16), crimson_castle 11 to 2 (67 to 12), blood_citadel 12 to 0 (72 to 8), werewolf_den 17 to 0, cinder_forge 11 to 0, plague_asylum 13 to 4 (58 to 21), astral_observatory 11 to 4, silver_mine 8 to 0, flesh_labyrinth 8 to 0, glacial_catacombs 9 to 0, ivory_colossus 8 to 5 (4 spawners sealed inside solid ivorite in the arena corners, left alone with the arena geometry). The `rmBare`, `rmNoFn`, `chDry`, `frnOut` columns are new checks (rooms recorded in `tools/rooms_log/`) and have no before value; `chDry` and `frnOut` only run for black_cathedral, the one template whose rooms are all authored.

Caveats (observed): the dark figure of the audit still counts tall hall volumes and stair cells at the edge of a lamp's reach; the engine's own count (standing, reachable cells) is 0 for 17 of the 21 dungeons. Lamp posts are lanterns on wall blocks; a hall lit only by them is brighter than before but plain. Remaining attic cells of the black_cathedral spire are unreachable.

## Images

`docs/gallery/interiors-<id>.png` (plan on the left, isometric sheets of the rooms on the right) for black_cathedral (plus `-nave`), crimson_castle, cinder_forge, blood_citadel, bone_basilica, void_cathedral, glacial_catacombs, werewolf_den, witchfinder_spire, gallows_fort, plague_asylum, sunken_catacombs and drowned_abbey.

## Not done (next)

See "Not done after the third batch" at the end of this page.

## Second batch (16/12/2026): authored rooms through `tools/dungeon_rooms.py`

Mechanism: `dungeons.furnish_room` asks `dungeon_dress.author()`; a room registered in `OVERRIDE` by (x1, z1, y1) is built by its own function (zone, recipe, loot only where the purpose says so, spawner on a plinth, reachability check) instead of the random `DECO` scatter. `split_room` cuts a hall in two with a partition and a doorway and gives each half its own recipe. A stair's arrival cells (from the room below) and every door cell are kept clear (`reserve_doors`). Floors are re-laid per authored kind (`FLOORS`).

| Structure | Rooms authored | Left as the generator made them |
|---|---|---|
| crimson_castle | keep storey 1: balcony ring round the boss hall (balustrade on the drop, banners, braziers); storey 2: audience hall with a dais, throne, carpet and chandeliers (west), war room with map table and the scriptorium (east); storey 3: the countess's bedchamber with her private chapel (west), treasury with display plinths and a gold dais plus the armoury of the vault guard (east); bailey east building: armoury and kitchen below, barracks above; bailey chapel (pews facing the altar). Boss hall untouched. | underground prison, cistern, crypt and trapped-chest vault; gate and barbican; no ballistae or tower interiors; no separate great hall (the boss hall is it) |
| cinder_forge | ground storey: foundry hall (hearths, bellows, anvil stands with quench cauldrons), quench hall (water troughs, grindstones), smithy, ore store; upper storey: workers' barracks, overseer's office (scriptorium), treasury (ingot vault with plinths) | the south-west prison above the smithy; boss arena and antechamber untouched |

New recipes in `rooms.py`: throne_hall (fixed: the throne was undone because its access cell sat on the dais), treasury (display plinths, dais), war_room, bedchamber (rewritten), forge_hall, quench_hall, ore_store; written but not used by any room yet: ward, surgery, torture_chamber (the asylum's central spine and the gallows fort's wainscot defeated the centre-based placement in the first test, so the mapping was removed). Treasury, war room, bedchamber and throne hall are now exercised by crimson_castle; watch_room is still not used.

Other changes: a door never has a bone pile or furniture in front of or behind it; a spawner sealed in solid blocks (ivory_colossus corners) gets a 3x3x3 air pocket on a plinth with candles (`unseal_spawners`; the pocket is still closed, mobs spawn inside the wall); chests written into a floor layer are lifted.

Not reached from the coordinator's list, honestly: blood_citadel, bone_basilica, void_cathedral, glacial_catacombs, werewolf_den, witchfinder_spire, gallows_fort, plague_asylum, sunken_catacombs, drowned_abbey and the 38 singles keep the first-batch state (generic recipes for seven kinds plus the whole-template passes); the underground deco rooms were not replaced; no boss antechamber was authored; the 4 dead stairs of astral_observatory and the blocked doors were not inspected one by one.

### black_cathedral nave arcade (coordinator question)

Verified in the stitched template (all 32 pieces plus the start piece), not in the game: the open arches between the nave pillars are intended (a 11-high pointed arcade, a pier every 4 blocks, from z 40 to 74 and 94 to 122; the north bays of the nave are solid wall). Behind each arcade stands a real aisle: an outer wall at x 27-29 and x 75-77 with lancets, end walls at z 118, a floor at y 24, and a gable roof (a one-block stair line, ridge about y 50), see `docs/gallery/interiors-black_cathedral-nave.png`. The committed pre-session NBT has the same shape. So the data does not explain sky and grass seen from inside the nave; the one defect found in the pieces is that 105 floor-level blocks of four `t2_0_*` pieces lie one block outside their declared size at the far east edge (x 108, y 25; they are dropped when placed, but they are outside the aisle). A tile that did not generate in that test is the remaining explanation (jigsaw depth 5 equals the declared size 5, so a missing tile cannot be excluded). Please repeat with `/place structure` at another position and look at F3 for the outer wall at the aisle side; if the outer wall is missing there, send the position and I will compare piece by piece.

### Audit after the second batch (all 59 structures, final code)

Findings 190 (before the work) to 59: floating 20 to 8, blocked chest 23 to 7, chest shut in 38 to 10, chest in open floor 85 to 18, buried spawner 4 to 2, dead stairs 9 to 6, blocked doors 9 to 6, blocked ladder foot 2 to 2, chests without loot table 0. Per structure now: crimson_castle 2 (the island chest of the cistern and the old prison), cinder_forge 1 (the old prison), black_cathedral 10 (mostly the new room checks), plague_asylum 12 (old rooms, `rmBare`), ivory_colossus 2. The numbers of the first batch (65) fell to 59 because of the door and stair-arrival clearing and the spawner pockets. Still open: the 2 buried spawners (ivory_colossus and one other, not located), 6 dead stairs (astral_observatory 4, others), 6 blocked doors, 18 chests in open floor and 10 shut in (mostly singles that castle_dress does not touch).


## Third batch (16/12/2026): ten more dungeons, antechambers, underground recipes, singles' chests

Labels as above: implemented (code and NBT regenerated), observed (renders and audit only, nothing was run in the game), to test (docs/TESTING.md 18 to 25).

New modules: `tools/dungeon_auto.py` (per-kind recipe installer, antechambers), `tools/dungeon_caves.py` (werewolf_den caverns), new recipes in `tools/rooms.py` (crypt_hall, ossuary_hall, prison_block, ritual_chamber, antechamber, belfry; barracks, watch_room and torture_chamber rewritten; `split_by_walls`, `flatten_walls`), zone tables for bone_basilica, void_cathedral and drowned_abbey in `tools/dungeon_dress.py`. Engine changes that matter: ice counts as floor and wall (the glacial floors were not recognised), `Zone.center()` and `long_axis()` look at the real free space and the walls (the asylum's central spine and the gallows fort's wainscot no longer defeat placement, so ward, surgery and torture_chamber work), `flatten_walls` removes pilasters where a recipe needs a flat wall but never a column that carries a stair, ladder or door.

| Structure | What was authored (all observed in renders and the audit) |
|---|---|
| blood_citadel | prison block, crypt hall, treasury, antechamber before the arena (sealed-gate relief, braziers, lore lectern); chests only in treasury, crypt and armory |
| bone_basilica | south nave with a lectern and ossuary shelves along the aisles, chancel with choir stalls and black carpet, sanctuary flanks, crossing, west transept (side chapel and ossuary room with a chest), east transept (sacristy with a chest, side chapel with a tier-3 chest) |
| void_cathedral | south nave pews, side strips, north nave as the antechamber, west transept (side chapel, scriptorium), east transept (sacristy, side chapel); one nest per room |
| glacial_catacombs | crypt halls with sarcophagus bays, ossuary, prison block, armory, antechamber with sarcophagi and urns |
| werewolf_den | five caverns: midden, whelping den, larder, moon pool, hoard (four chests on and around a dais); burrow tunnels stay open |
| witchfinder_spire | the tower's storeys dressed from the recipes, stairs and landings kept (flatten_walls protects their columns), antechamber before the arena |
| gallows_fort | watch room, forge hall, barracks, prison block with cells, torture chamber; the open yard is untouched (no antechamber: the arena door opens on the yard) |
| plague_asylum | wards (beds in rows, curtains), surgery, watch room, antechamber with mortuary slabs and skull candles; the central spine is an obstacle the zones go round |
| sunken_catacombs | pewed hall, crypt hall, ossuary hall, prison block, torture chamber, three ritual chambers (rune ring, altar, candelabra ring), antechamber at the arena tunnel (d_prison) |
| drowned_abbey | roofless nave with rotted pews facing the chancel (40 percent gone, a few left as heaps of bones), altar group in the chancel, four cloister walks with statue, bench, candle rack and banner bays, chapter house and dormitory block from the kinds, flooded reliquary whose chest now stands in a three-sided niche on the island |
| black_cathedral (revisited) | east transept rebuilt as a reliquary chapel and a vestry (it was nearly bare), two belfry floors in each bell tower recorded as rooms (the towers' own cache chests stay), the ladder rung buried in the floor layer removed |

Fixes in the generators (all dungeons): `wainscot` no longer puts the cornice over a stair flight or a doorway and `dress_room` no longer re-lays the floor border over a stair well (this was the cause of the dead stairs in astral_observatory); `emit()` sizes every piece to the blocks that were written (the 105 blocks of black_cathedral `t2_0_*` that lay one block outside the declared size are inside now; measured over all 615 pieces: 0 blocks out of bounds, no piece larger than 128); blood and bone decals in front of iron doors are cleared (the blocked doors).

Singles (`castle_dress.py`): chests settled (a chest in the open or shut in moves to the nearest wall cell and takes its block entity along; a template cell that is not listed counts as rock so no chest is moved into terrain; a chest still shut in rock gets a carved niche), four floating props got a plinth, two door approaches were cleared by hand (`FIXES`). The singles' rooms themselves were **not** authored: blood_cathedral, vesper_manor, vesper_city, thorn_court, ivory_keep, seraph_gate, vharn_citadel, nyx_sanctum, cinder_palace, dawn_chapel, penitent_monastery, scarlet_belfry, lilin_spire and ember_bastion keep their original rooms.

### Audit, first batch start to now (59 structures)

| Finding | Start | Now |
|---|---|---|
| floating pieces | 20 | 0 |
| blocked chest | 23 | 0 |
| chest shut in | 38 | 0 |
| chest in open floor | 85 | 1 |
| chest without loot table | 0 | 0 |
| chest outside every authored room (black_cathedral) | 0 | 0 |
| spawner buried | 4 | 2 |
| dead stairs | 9 | 1 |
| blocked doors | 9 | 0 |
| ladder foot blocked | 2 | 0 |
| room with fewer pieces than its recipe asked | 0 | 0 |
| furniture outside rooms (black_cathedral) | 0 | 1 |
| **total** | **190** | **5** |
| dark indoor floor, 21 dungeons | 56.7% | 11.3% |

The five findings left: bjorn_longship spawner (13,11,15) on the hull deck, gunwarden_watchtower chest (19,18,16) in a tower room that settle_chests could not move, black_cathedral `bone_throne` (the boss throne of the arena, left alone by rule), ivory_colossus spawner (84,23,30) and the stair at (57,62,53), both inside arena geometry that was to be left alone. Per dungeon (findings, dark %): astral_observatory 11 to 0 (64 to 5); basalt_prison 0 to 0 (47 to 0); bjornheim_mead_hall 3 to 0 (21 to 4); black_cathedral 7 to 1 (67 to 18); blood_citadel 12 to 0 (72 to 14); bone_basilica 2 to 0 (75 to 19); bone_colosseum 2 to 0 (54 to 6); cinder_forge 11 to 0 (18 to 9); crimson_castle 11 to 0 (67 to 14); drowned_abbey 2 to 0 (39 to 17); end_ossuary 5 to 0 (39 to 15); flesh_labyrinth 8 to 0 (62 to 0); gallows_fort 3 to 0 (59 to 6); glacial_catacombs 9 to 0 (58 to 13); ivory_colossus 8 to 2 (63 to 14); plague_asylum 13 to 0 (58 to 14); silver_mine 8 to 0 (78 to 0); sunken_catacombs 3 to 0 (54 to 13); void_cathedral 2 to 0 (67 to 27); werewolf_den 17 to 0 (38 to 0); witchfinder_spire 5 to 0 (53 to 17).

Honest reading of the numbers: the audit counts what it can see (floating, blocked, shut, open, buried, dead, dark). It cannot say that a room is beautiful, and a room with zero findings is not necessarily authored: eight dungeons have zero findings and are only generic. The dark figure still counts tall hall volumes and the edges of stair cells; the engine's own count of standing reachable dark cells is 0 for most dungeons. `room_bare` is only measured for rooms recorded by the zone engine.

### Not done after the third batch

- The eight dungeons listed above (bone_colosseum, silver_mine, basalt_prison, astral_observatory, end_ossuary, flesh_labyrinth, ivory_colossus, bjornheim_mead_hall) and the 38 singles' rooms (the rank-2 list is still open) are not authored; cinder_forge's south-west prison and crimson_castle's underground prison, cistern and crypt could now take the prison, crypt and treasury recipes.
- Antechambers exist for blood_citadel, void_cathedral, glacial_catacombs, witchfinder_spire, plague_asylum and sunken_catacombs. Not authored: gallows_fort (open yard), werewolf_den (the pool and hoard caverns take that role), the arena dungeons of the other factions. The "chest with the key item" the brief mentions was not made: no dungeon of this project uses a key item.
- Hints beside secret rooms and the puzzle, trap, collapsed and flooded kinds keep the generator's decoration.
- `check_dungeons.py` passes (21 dungeons, 348 reachable templates). `tools/check.py` stops in its bloodline-coverage step on afx_* rigs and textures of another change that is in progress (not touched by this work), so the final full check could not be shown green.
- Nothing was observed in the game. ivory_colossus's pocketed spawners still have no real room.


## Fourth batch (16/12/2026): the last eight dungeons, the five findings, bare rooms of the singles

Labels: implemented (code and NBT regenerated), observed (renders and the audit only, nothing run in the game), to test (docs/TESTING.md 26 to 35).

| Structure | What was authored |
|---|---|
| bone_colosseum | hypogeum: beast pens (`beast_pen`: hay, trough, bone piles, keeper's end with barrels), gladiator barracks, the armoury as ready-room antechamber (racks, dummies), treasury; the stands carry spectator boxes (`spectator_box`: carpet, parapet, two stair seats facing the arena, a chest behind) instead of loose chests. Palette fixed (vesper, no blue carpets). |
| silver_mine | four stope kinds through `dungeon_caves.stope()`: tool store, ore face, rest (beds, table, no spawner), collapse (pay chest behind the fall); minecart chests in the galleries; surface smelter shed (forge hall) and foreman's office (`foreman_office`). |
| basalt_prison | `dungeon_ring.ring_cells()`: iron doors in the bars, storey themes barracks, cells, cells, interrogation, wardens, cells, death row; every third cell broken open on hay with a spawner; chests only in the wardens' wing and death row. |
| astral_observatory | lens hall benches (grindstone, tinted glass, cartography table), `orrery_room` (gold sun on a plinth, hung planets on chains, ring of lecterns), `star_library` for the four island libraries (map tables, scroll racks). |
| end_ossuary | the cells became a ritual chamber, the library is a scriptorium, a real antechamber room sits between the spiral descent and the orrery arena (runner, statues, braziers, urns, skull candles); a chest front cleared of bone piles (fixes the one finding). |
| flesh_labyrinth | sinew strip along every passage on the way to the heart (BFS from the heart), dead ends as nest (bone eggs, brood spawner on a blood-mud base), organ chamber (flesh and sinew lump round a vein crystal, cache), larder (hooks, cauldron), throat trap; the four gates of the heart chamber are throats with teeth in the floor and roof. |
| ivory_colossus | `dungeon_dress.ivory_colossus`: the four corner spawners are carved into 7x7 chambers in the plinth's base tier (spawner plinth, ossuary niches, passage to the face, keeper's chest in two); the stair inside the statue gets a landing. Arena geometry untouched. |
| bjornheim_mead_hall | already authored by `tools/bjorn_hall.py` (two rows of long tables, hearth trench, skald dais under the bear skull, bunks and trophy wall, wings, rune vault, cellar, bear pit); reviewed in an isometric crop, no change. |
| witchfinder_spire, blood_citadel | antechambers enriched (gibbet cages with skull candles; blood basins with braziers beside the runner). |
| werewolf_den | each cavern also gets `lore()`: moon banners, braziers, a pelt rack, a howl-stone and a wolf-head pike (props only). |
| all dungeons | secret rooms (false wall): drag marks in the floor and a second skull candle lead to the cracked block. |

Singles (`tools/single_rooms.py`, called by `castle_dress.py`): bare rooms found again from the finished template and furnished with the dungeon recipes by family and storey. Applied to vharn_citadel (corner towers, three storeys each), ivory_keep, thorn_court, vesper_city, fang_hold, nyx_sanctum, dawn_chapel, void_observatory, scarlet_belfry and vesper_blood_shrine. For the other 28 singles the finder finds no bare enclosed room it can handle, or (blood_cathedral, vesper_manor, the cathedrals' galleries) finds regions it does not understand, so they keep what their generators built; the four chapels and camps are open-air by design.

### Audit, whole work (59 structures)

| Finding | Start | After third batch | Now |
|---|---|---|---|
| total findings | 190 | 5 | **0** |
| dungeons | 142 | 3 | 0 |
| singles | 48 | 2 | 0 |
| dark indoor floor, 21 dungeons | 56.7% | 11.3% | 11.1% |
| dark indoor floor, 38 singles | n/a | n/a | 6.1% |

The five findings left after the third batch: bjorn_longship spawner (moved into the hold, `castle_dress.MOVES`), gunwarden_watchtower chest (moved against the wall), black_cathedral `bone_throne` (a false positive: it is the bishop's throne behind the altar in the generator's apse, outside every recorded zone; the apse is now recorded as a `sanctuary` room), ivory_colossus spawner and dead stair (rooms carved around the pockets; landing under the stair). `tools/check.py` and `tools/check_dungeons.py` pass (21 dungeons, 348 reachable templates). Totals: 385 chests, 252 spawners.

### Not done after the fourth batch

- 28 of the 38 singles keep the rooms their generators built; the finder cannot read open galleries (blood_cathedral), ring yards and merged halls, and `APPLY` is a hand-picked list of ten.
- The puzzle, trap, collapsed and flooded kinds keep the generator's decoration (they carry their own mechanics); hints beside secret rooms are floor marks and a candle, no readable note.
- nyx_sanctum reads 54.9% dark by the audit's flood fill (51 indoor cells only); cinder_forge's south-west prison keeps its generator decoration.
- The dark figure counts tall hall volumes and stair edges, so it is conservative. A clean audit does not mean a room is beautiful: judge in the game (docs/TESTING.md).
- Regenerating the dungeons rewrites `loot_table/chests/dungeons/*.json` (the generator now includes the 13th bloodline's gear).
- Fixed on the way: `crypt_rune_floor` in the ritual ring and a vanilla block with a `noctis:` prefix in the rooms engine were written with the wrong namespace (found as INVALID by the generator, fixed, both dungeons regenerated).


## Fifth batch (16/12/2026): readable room kinds, hints as signs, cinder_forge prison, lilin_spire landings

Labels: implemented (code and NBT regenerated), observed (renders and the audit only, nothing run in the game), to test (docs/TESTING.md 36 to 39).

Dungeon kinds that kept the old decoration are now dressed with a tell and a payoff (`tools/dungeons.py`, `deco_puzzle`, `deco_trap2`, `deco_collapsed`, `deco_flooded`, `false_wall`):

| Kind | Clue / tell | Payoff |
|---|---|---|
| puzzle (The Choosing) | wall sign facing the four doors: "Four doors, four levers. Three doors bite. Gold crowns the true." (the gold block over the true lintel is the answer) | the true alcove holds the reward chest and a treasure pile; the others a spawner or an arrow plate |
| trap (gauntlet) | the floor under every pressure plate is cracked stone bricks, a fallen delver lies before the rift, a sign warns "Mind the cracked stones. The lava rises. One ledge one block wide." | chest at the far end of the lava rift and the spike pit |
| collapsed | sign: "The roof fell on the last of us. Our pay lies under the stone." beside the rubble mounds | the pay chest buried under the mound |
| flooded | sign above the water: "The abbey drowned with its crew. Their purse sank to the deep end." | a dive basin (3x3, four deep, kelp and sea pickles) with a waterlogged chest against its east wall; the room's own air above the water is the breathing space; the island offering niche and the drowned spawners stay |
| false wall (secret room) | drag marks (coarse dirt and gravel) in the floor, two skull candles and a sign: "A cold draught creeps from the stone. The dust is trodden here." | the cache behind the cracked block (chest, remains, treasure pile) |

Signs are real wall signs with a block entity: `front_text.messages` as four plain-string text components, waxed. A written book on a lectern was not used (it needs item components in the block entity that this exporter does not write). To test in the game: the text shows and reads (TESTING 36).

Other: cinder_forge's south-west upper hall is now a prison block (`prison_block`, a barrel and a chest); the flooded basin chest first stood in the basin's middle and the audit flagged it (chest in the open), so it moved against the basin wall; `structures.EXTRA_PROPS` accepts `facing` on wall signs (the validator did not know it).

Singles: `tools/single_zones.py` (new) is a hand table of rooms for templates the room finder cannot read, furnished with the same recipes (`castle_dress.py` calls it). First entry: lilin_spire, whose three landings (y 11, 21, 31) are now a study, an alchemy bench and an enchanting corner (lectern and bookcases, brewing stand and cauldron, enchanting table and shelves); the tower's chest stays on the first landing.

### What the 28 remaining singles actually are (honest finding)

Running the finder (`python tools/single_rooms.py <id>`) on every single shows that most of them have no enclosed room to furnish: they are open-air or ruined by design (bloodmaw_camp, circulo, moonhowl_circle, thornhide_grove, velvet_caravan, hunters_last_stand, witchfinder_pyre, winter_moot, draugr_barrow, bjorn_longship), stepped plinths with solid terraces and one open hall on top (cinder_palace, seraph_gate), a roofless cloister (penitent_monastery), a bastion of four small corner towers round an open court (ember_bastion), or hollow shaft towers without floors (the four towers of blood_cathedral are 30 blocks of empty shaft, lilin_spire's shaft). For these the generator would have to be rebuilt to give them floors and walls (hollow the plinths into halls, add floor slabs and stairs to the towers); a furnishing pass cannot invent rooms that are not there. vesper_manor already has a furnished ground floor, cellar rooms (224 and 126 cells with 11 to 23 pieces each) and an upper floor; blood_cathedral's nave is furnished (pews, carpet, altar, organ). Those two were reviewed and left as they are.

### Audit (59 structures)

0 findings after the fifth batch (see the table of the fourth batch; the five touched dungeons were audited again), `check.py` and `check_dungeons.py` pass.

### Not done after the fifth batch

- The generator-level rebuilds listed above (floors and stairs in the hollow towers of blood_cathedral, halls inside the plinths of cinder_palace and seraph_gate, the roofed rooms of ember_bastion), which would also change the structures' declared interiors and need the full generate.py run (not run: other agents' files).
- Signs, the cracked-tile tell and the dive basin are observed in the exported blocks only; nothing was seen in the game.


## Sixth batch (16/12/2026): shells rebuilt into buildings (`tools/hollow_dress.py`)

Labels: implemented (code and NBT regenerated, audit 0), observed (plan renders only), to test (docs/TESTING.md 40 to 42).

blood_cathedral and ember_bastion are built by `world2.py` (a minified site builder plus `finish_landmarks.py`), cinder_palace and seraph_gate by `structures.py`. Editing those generators in place would have meant re-running `world2.py` (which writes assets too), so the rebuild is an idempotent pass on the finished template, `tools/hollow_dress.py`, called by `castle_dress.py` before the lamps are laid (so it runs in `generate.py` at the same place as before). `tools/rebuild_single.sh <id>` re-runs the structure builder and every post pass for one id (only for ids built in structures.py).

| Structure | What the pass does | Status |
|---|---|---|
| blood_cathedral | finds the enclosed tall shafts of the corner towers, adds a floor slab every 7 blocks with 7-step stairs (north side, south side alternating, slab opened over the headroom), cuts a doorway at the foot, furnishes the storeys (watch room, scriptorium, sacristy, bone-organ loft recipe `ossuary_room`, belfry). Two of the four towers qualified (x11-17 z5-11 with three floors and a door, x35-41 z42-48 with two floors, no door found); the other two have openings the shaft test rejects. | partial: 2 of 4 towers |
| cinder_palace | the solid middle tier is hollowed into a ground storey of seven halls at floor y 4 (7 high, one-block walls between): feast hall (tables) and throne hall (dais, carpet, a chest behind the dais, loot table `chests/cinder_palace`), kitchen, foundry gallery, armoury, barracks, and a carpeted corridor with banners and braziers joining them; doorways 3 wide; the entrance runs south from the hall through the grand stair as a 3-wide gallery to the forecourt. | implemented, observed |
| seraph_gate, ember_bastion, penitent_monastery, vesper_manor | the shaft finder finds no tower to floor (the gatehouse boxes are open on top, ember_bastion's corner towers are 3x3 inside, too small for a 7-step flight, the cloister is roofless by design). Not rebuilt. | not done |

Honest limits: the service stair up to the throne terrace is not built (the carved storey is one floor); the two blood_cathedral towers that qualify have an L-shaped interior (an inner wall splits the tower) so their rooms are small; no theme spawners were added to the new rooms; the open-air singles (camps, circles, groves, pyre, moot, barrow, longship) were not enriched this round.

### Regeneration check (the unexplained failure)

The full dungeon regeneration was run once more, sequentially and with nothing else writing: `check_dungeons.py` passed afterwards (21 dungeons, 348 reachable templates), `check.py` passes, the audit reads 0 findings over 59 structures, and the log shows no INVALID block. The two earlier failures (sunken_catacombs, then void_cathedral) did not repeat, which fits another process writing the dungeon files at the same moment, though that was not proven.


## Seventh batch (16/12/2026): generator-level rebuilds, one structure at a time

Labels: implemented (code and NBT regenerated, `audit_structures.py` 0 findings, `check.py` and `check_dungeons.py` pass), observed (plan and isometric renders, walkability flood fill over the saved NBT: `tools/flight_dress.py` `Walk.reach`, a 1-block jump allowed), to test (docs/TESTING.md 43 to 54). Nothing was seen in the game.

| Structure | What was rebuilt | Result (flood fill from the entrance) |
|---|---|---|
| seraph_gate | `tools/seraph_gatehouse.py` replaces the gatehouse block of `structures.py`: eight storeys of 5 in each tower (`tools/tower_build.py` flights), a gate passage with a vault and a raised portcullis, a bridge level with two barracks and a winch room (drum, chains, two levers), a gate chapel with rose window, pews, altar and candelabra, a covered wall walk with arrow slits. The two apse chests were buried in the colosseum arcade: the apse is carved clear. | every level of both towers, the chapel, the walk, the winch room and the four chests are reached; 4 chests, 0 findings |
| ember_bastion | `tools/ember_bastion_build.py` (41 x 39 x 41, one piece; runs right after `structures.py`, so it replaces the template of `world2.py`): four 7 x 7 towers with four storeys each (forge tower, armoury tower, vault tower with an iron door and treasury, watch tower), curtain wall 4 thick with a wall walk and a gate with portcullis, a keep with great hall (dais, throne, long tables, hearth, nine-step stair to a gallery with four chambers), barracks wing, open smithy with a magma forge pit, well, butts. | 1,632 floor cells over 22 storeys; every zone reached except corner pockets behind furniture; 5 chests |
| penitent_monastery | `tools/monastery_build.py` (called from `structures.penitent_monastery`): the gate road runs through a vaulted passage in the new south range (scriptorium and library with the archive chest), a south arch, north-west and north-east arches and a door from each of the 16 cells (they were sealed boxes) open the cloister; cells (cot, kneeler, candle rack, desk, censer, outer window, gabled roof), chapter house, refectory with a pulpit and a kitchen, infirmary, abbot's lodging with a strongbox, ossuary house with a relic chest behind a shrine antechamber, a west door for the church, the campanile rebuilt with six flights and a bell under the belfry roof. The old avenue trees and the pre-existing `redress` plan were removed (they stood inside the new rooms). | 201 cells reached before, 3,378 after (31 storeys, the belfry included); 4 chests |
| vesper_manor | `tools/flight_dress.py`: a three-wide, six-step grand stair from the hall to the first floor (the upper floors had no way up at all: 447 floor cells, none reached), three doors or balustrade gaps cut by `connect_rooms`. | first floor 0 of 438 reached before, 287 of 441 after; the NE turret and the roof floors stay unreachable |
| blood_cathedral | `flight_dress.py`: three doors into the aisles, eight doors into the four towers (a trim slab over the lawn is removed where a door needs it), all four towers rebuilt with `tower_build.shell` (storeys of 7, watch room, scriptorium, sacristy, bell loft with a bell block under the roof deck; shrine, ossuary room, laboratory below), nave unchanged. | nave and aisles 1,323 of 1,325 reached (they were sealed from outside), the tower floors y8, y15, y22 reached; 2 loot barrels |
| cinder_palace | the grand ramp inside the podium had a wall across its foot and no hole at its head: a doorway and a floor opening with rails now join it to the throne hall. Two themed spawners: ash revenants (barracks), cinder imps (foundry gallery), each on a 3 x 3 plinth with four corner lanterns. | the top hall (543 of 543 floor cells) is reached; 2 spawners with a base |

### Method

`tools/tower_build.py` builds a tower interior (a flight along a wall row per storey, slabs, fenced holes, reserved cells) and returns the rooms for `single_zones`. `tools/flight_dress.py` is the post pass for finished templates: `Walk` (walkability and flood fill), `connect_rooms` (door through a one-block wall, balustrade gap, or two-block wall, to every walled-off room of at least 6 cells; an exterior door only for the listed tower boxes and the first entrance), `add_flight` (a straight flight with a hole and rails), `rebuild_towers`, `open_boxes`. `castle_dress.py` calls it before the zone furnishing. `rooms.lamp_posts(no_choke=True)` keeps lamp posts out of doorways and one-wide passages (used for the monastery: a post had blocked every cell door).

### Audit (59 structures)

0 findings (the audit does not look at reachability; the flood fill numbers above are from the helper scripts and are not part of `audit_structures.py`).

### Not done after the seventh batch

- The open-air singles (bloodmaw_camp, the circles and groves, caravan, pyre, moot, barrow, longship) were not touched: no tents, cook fires, quartermaster stall, hidden chests, burial chamber, ship cabin or hold. Reached last in the order and not started.
- blood_cathedral: the crypt level below the nave and the choir loft were not built; a structure cannot go below the template's first layer without moving the whole template, and the nave stayed as it was. The north gate is still closed; the entrance is the two aisle doors.
- penitent_monastery: no crypt for the same reason (the ossuary is a low house); the four corner towers of the wall are still empty 3 x 3 drums.
- vesper_manor: only the grand stair and the doors; the turret, servants' wing, conservatory and wine vault were not authored (the old crypt and the redress rooms stay).
- Several 1-cell pockets in the cells and chambers (behind a cot or a table) are not reached by the flood fill.


## Eighth batch (16/12/2026): reachability audit, crypt and wings, drums, open-air singles

Labels: implemented (code and NBT regenerated, `check.py` and `check_dungeons.py` pass), observed (renders and the flood fill of `audit_structures.py` / the helper scripts), inferred (nothing was run in the game), to test (docs/TESTING.md items 53 to 64).

### The audit now checks reachability

`python tools/audit_structures.py [ids]` adds `unr%` (indoor standing cells a flood fill from the ground cannot reach), `unrFl` (clumps of four cells or more), `unrCh` (chests with no reachable neighbour) and `stRev` (reversed stair chains). The fill uses the walking rule of `flight_dress.Walk` (steps of one block, stairs and slabs climb, ladders and floor hatches, head room). Indoor = roofed and walled within eight cells in at least three directions; leaves are never a floor; for singles unlisted cells count as open air and the seeds are the ground edge plus the best-populated open-sky level. Dungeons are stitched without a surface entrance, so their figure is only indicative (`--dungeon-reach`). The metric is heuristic: wall tops, roof decks and ledges still count as lost cells, so read the clump list, not only the percentage.

### Bug found: stairs turned the wrong way

A Minecraft stair faces the way it climbs. The flights of the seventh batch faced the way down, in five structures (60 stairs in blood_cathedral, 80 in ember_bastion, 88 in seraph_gate, 24 in penitent_monastery, 15 in vesper_manor). Fixed in the three generators and repaired in the NBTs by `flight_dress.flip_reversed`; the audit now reports 0 for all five. The town agent's settlements (bjornheim_steading, cinder_forge_city, pale_necropolis, thorn_capital, vesper_castle) show 12 to 32 chains each; they were not touched.

### Structures rebuilt or repaired

| Structure | What changed | Flood fill, before to after (`unr%`, `unrFl`, `unrCh`) |
|---|---|---|
| blood_cathedral | raised 10 blocks (`lift.py`, start_height -11); crypt under the nave (shaft, ossuary, sarcophagus hall, bone chapel with spawner, reliquary vault with iron door, hidden lever, two chests); north portal with rose window; choir loft and organ; pocket plugs | 35.9 to 29.7, 78 to 70, 0 to 0; crypt rooms 74/74, 176/176, 32/32, 36/36 cells reached |
| vesper_manor | servants' wing (kitchen, pantry, dormitory), conservatory, wine cellar, NE bedchamber and attic stair | 16.4 to 10.4, 32 to 21, 0 to 0; wing rooms 47/47, 14/14, 15/15, conservatory 82/82, cellar 83/83 |
| penitent_monastery | four corner drums made into rooms with doors, ladders and upper rooms | 22.6 to 19.7, 38 to 30, 0 to 0; the lower rooms are reached except one corner cell each, three of four upper rooms fully reached |
| bloodmaw_camp | lookouts, cook-fire cauldrons, hide racks, hidden cache with chest | 55 to 7.9, 9 to 0, 2 to 0 |
| bjorn_longship | gangway, thwart aisle, plinths under the spawners | 100 to 0.0, 5 to 0, 1 to 0 |
| thornhide_grove | real spiral stair to the canopy platform | 48 to 22.3, 23 to 20, 0 to 0 (the 245 and 389 cell canopy clumps are gone) |
| dawn_chapel | door from the narthex to the nave; undercroft stair reaches the floor | 74.7 to 20.3, 14 to 12, 3 to 0 |
| ivory_keep | first steps of the keep stair put back over the carpet | 62.9 to 18.8, 26 to 24, 1 to 0 |
| gunwarden_watchtower | gallery floors no longer seal the stair; hatch over the spiral head; planks before the gallery doors | 60.3 to 21.1, 8 to 4, 1 to 0 |
| lilin_spire | hatch at the head of the spiral | 58.0 to 26.2, 4 to 3, 0 to 0 |
| thorn_court | doors and steps at the ends of the great hall, door cuts to the chancels | 66.4 to 57.4, 164 to 158, 2 to 0 |
| ember_bastion, seraph_gate | only the stair flip | 24.5 and 21.7, unchanged |

The `before` figures come from the first version of the metric run at the start of this batch; seeds were refined afterwards, so the `unr%` columns are indicative, while the chest and clump counts and the cell figures per room are exact.

### Not done

- Not reached or not rebuilt: draugr_barrow (inspected: the rooms and four chests exist, 3 small clumps), velvet_caravan, witchfinder_pyre, winter_moot, circulo, the circles and the other open-air singles; vesper_city, vharn_citadel, fang_hold, hunter_village and nyx_sanctum were not investigated beyond the audit.
- thorn_court still has most of its upper floors, towers and houses unreachable; two door cuts open onto a one-block drop that the audit flags as blocked doors.
- vesper_manor: the turret interior and the roof floors are still unreachable; blood_cathedral: nave wall ledges and tower roof decks count as lost cells by design.
- The reach metric does not model drops, so a door onto a one-block drop shows as blocked.


## Ninth batch: towers and upper floors, big villages, road camps, pit and circle (16/12/2026)

Status words: **implemented** (written and regenerated), **observed** (seen in the isometric renders or the audit, not in game), **inferred** (reasoned from block data), **to test** (needs the client, see docs/TESTING.md items 65 to 76).

### New generic passes in `tools/flight_dress.py` (all run from `castle_dress.py`, all implemented, observed in the audit)

- `AUTO` / `auto_specs`: one straight flight per storey inside the boxes listed for a structure, wherever a floor lies a storey above another (thorn_court townhouses, fang_hold, hunter_village and vesper_city timber houses; storeys 5 apart).
- `SPIRALS` / `spiral_stair` / `seal_and_spiral`: a spiral stair round the middle of a round tower, head room cleared, the template-edge cells of the corner towers sealed (the curtain wall of thorn_court runs outside the box), furniture whose floor the stair cut away removed with its other half. Used for the four corner towers and four palace towers of thorn_court, the four corner towers of vharn_citadel and the NE turret of vesper_manor.
- `clear_doorways`: hedges, leaves, flowers and bramble beside a door are cleared (the rose-garden hedge of thorn_court stood in every house door); unlisted cells beside a door become explicit air; a mound of rough stone within three cells of a door is cut back to a path.
- `add_sills`: a door onto ground one block lower gets a stone brick stair on the outside cell, so the one-block-drop doors of thorn_court are now steps.
- `CONNECT` entries for fang_hold, hunter_village, vesper_city (door cuts between walled-off rooms, with `outside_boxes` for the two fang_hold corner towers and the vesper_city hall); `CUTS` for the vharn_citadel towers; `FIXES` in `castle_dress.py` for the throne dais of thorn_court (two steps instead of a stair standing on the carpet), the manor loft ladder and circulo.
- `castle_dress.py` now runs the doorway passes after the fill of unlisted cells is undone, so nothing re-closes a door.

### Flood-fill table (before to after: `unr%`, `unrFl`, `unrCh`; dBlk = blocked doors, float = floating props)

| Structure | Before | After | dBlk, float after |
|---|---|---|---|
| thorn_court | 57.4, 158, 0 (66.4, 164 at the start of round 8) | 20.8, 102, 0 | 0, 0 (was 2 blocked doors) |
| vesper_manor | 10.4, 21, 0 | 8.4, 17, 0 | 0, 0 |
| vharn_citadel | 44.0, 51, 0 | 28.6, 41, 0 | 1, 0 |
| fang_hold | 44.4, 35, 0 | 7.8, 18, 0 | 0, 0 |
| hunter_village | 37.8, 25, 0 | 6.8, 13, 0 | 0, 0 |
| vesper_city | 58.8, 62, 0 | 10.1, 27, 0 | 0, 0 |
| nyx_sanctum | 9.6, 5, 0 | unchanged (inspected, not rebuilt) | 0, 0 |
| draugr_barrow | 8.9, 3, 0 | 9.3, 2, 0 (the two left are sarcophagus lids) | 0, 0 |
| velvet_caravan | 0, 0, 0 | 0, 0, 0 (+1 intended hidden barrel flagged as shut) | 0, 0 |
| winter_moot, witchfinder_pyre, circulo, moonhowl_circle | 0 to 3.8, 0 | 0 to 3.8, 0 | 0, 0 |

Whole-set audit total: 607 findings (end of round 8) to 473 (59 structures); almost all that remain are `unrFl` clumps inside tall nave volumes, vault ribs and timber jetties (observed, the metric counts stair arches and jetty strips as floor), not missing stairs.

### What was built, structure by structure

- **thorn_court** (implemented, observed): the 12 townhouses have a flight per storey and their doors are free of hedges; the four corner towers of the curtain wall have a door onto the yard and a spiral stair through four storeys; the four round palace towers have spiral stairs; the throne dais has real steps; the doors of the corner and palace towers no longer open onto a one-block drop. Still unreached: jetty strips on the house fronts, the vault-rib rows of the nave and the top rim of the palace towers. The rooms keep their old furniture; no new room recipes were applied (the ladies' chambers, rose gallery and court hall named in the brief were NOT re-authored).
- **vesper_manor** (implemented, observed): spiral stair in the NE turret and a ladder from the upper hall to the loft under the ridge. Still unreached: roof ledges, wall-walk strips, a crypt pit.
- **vharn_citadel** (partly implemented, observed): spiral stair and a door in each of the four corner towers, the stair no longer leaves floating beds or coffins. One tower door is still flagged as blocked by the audit because the cell inside it is the first stair of the spiral; the keep top and its four corner turrets are still unreached.
- **fang_hold, hunter_village, vesper_city** (implemented, observed): flights per storey for every timber house, door cuts into the walled-off towers and the vesper_city hall. They were shells with upper floors and a hall nobody could enter. Furniture is the old furniture; plan images `interiors-fang_hold-upper.png` and `interiors-vesper_city-upper.png` show the first upper floor.
- **nyx_sanctum** (inspected only): a single 22 by 33 block high nave with galleries, two chests and four rooms from the dress pass; the 54.9 per cent dark figure is the empty tall volume (the engine counts 0 dark cells). Not rebuilt.
- **draugr_barrow** (implemented): decorated pots at the foot of every sarcophagus, burial niches along the dromos (plinths with pots and skulls and candles between the lantern posts), the east spawner moved off the sarcophagus row (it was buried under a lid). The barrow already had a dromos, a throne hall, two chambers of sarcophagi, four chests and two spawners.
- **velvet_caravan** (implemented, observed): two covered wagons with a tail-gate step, a barrel and a trunk of wares in the bed, a fortune-teller tent (reader's table, crystal ball, candles, curtain), two market stalls with striped awnings and a hidden stash (closed trapdoor in the court tent floor over a barrel, a votive on the nearby desk as the hint). `road_camps.py` now takes `CAMP_ONLY=<id>` and then rewrites only that template and leaves the worldgen JSON and loot tables as they are.
- **winter_moot** (implemented, observed): ring of bench stairs round the hearth (open toward the road), a speaker stone (lectern on a stepped stone dais between two braziers), six torch posts and four banner poles.
- **witchfinder_pyre** (implemented, observed): ritual pit with a ring wall, soul-fire campfires on the rim, a caged skeleton spawner on a plinth and the Order's cache chest on a step behind it (loot table `witchfinder_pyre`), three soul fires at the compass points of the square.
- **circulo** (implemented): calcite cross inlaid in the floor, four amethyst nodes with clusters round the offering barrel. **moonhowl_circle, capela, hunters_last_stand, vesper_blood_shrine**: inspected, already complete rooms or circles, untouched.

### blood_cathedral ground contact and loot tables (item 5, checked by reading the data, not in game)

- `worldgen/structure/blood_cathedral.json`: `start_height` -11, `project_start_to_heightmap` WORLD_SURFACE_WG, `terrain_adaptation` beard_box (the committed file had -1). The template is 53 x 62 x 53; layer y10 is the old ground layer, a full 2809-cell layer with the same content as before, so it still lands one block under the surface; the crypt box (783 cells) lies only at y0 to 9 inside x13 to 39, z13 to 41, and there are no listed blocks below y10 outside it. Ground contact is therefore preserved and beard_box carves the pad for the crypt; nothing floats or is buried. dawn_chapel (-11) and vesper_manor (-15) use the same pattern with terrain_adaptation none. To test with a seed on a slope and on the coast.
- The 24 rewritten `loot_table/chests/dungeons/*.json` files differ from the committed ones only by added `<bloodline>_bjorn_{helmet,chestplate,leggings,boots,blade}` (the thirteenth bloodline the committed tables lacked) at the tier the generator assigns by dimension (`DIMTIER`: overworld initiate/base/ascendant, nether base/ascendant/exalted, end ascendant/exalted/exalted, gehena exalted/eternal/eternal for common/rich/vault), plus `skullsplitter` in the werewolf-themed tables (bone_colosseum, glacial_catacombs, werewolf_den). That is the same rule the other twelve sets already followed, so no early structure gets Exalted or Eternal gear: Eternal only in the Gehena tables, Exalted only in Nether vaults, the End and Gehena, overworld vaults hold Ascendant. Churn is intentional. Open question for the owner: overworld vaults at Ascendant sit at the wall of docs/PROGRESSION.md (level 18); lower them to Base if the walls should hold harder.

### Not done in this batch

- thorn_court rooms with a purpose (court hall, ladies' chambers, rose gallery, watch-tower furniture) were not authored; only reachability, doors and steps.
- vharn_citadel keep top and turrets, nyx_sanctum, the remaining `unrFl` clumps listed above, hunters_last_stand, vesper_blood_shrine and capela.
- circulo and capela are built by `world2.py` (not run); the circulo change lives in `castle_dress.FIXES` and survives only while `castle_dress.py circulo` is re-run after `world2.py` and `finish_landmarks.py`.

## Tenth batch: rooms authored by function in the six big structures (16/12/2026)

Status words as above. Everything here is **implemented** (regenerated, audited, rendered) and **observed** in plan and isometric renders; nothing is **tested in game**.

### Engine

- `tools/castle_plans.py` (new): the hand zone tables of the six structures (`PLANS`, `AUTHORED`). A zone is a rectangle, the floor block it stands on, a recipe, a label and optionally a chest loot table and a spawner. `Z(rect, y, recipe, label, chest, spawner, hard=[...], clean=True, fit=False)`.
- `tools/castle_rooms.py` (new): `furnish()` strips the old generator clutter of a zone (never walls, chests, barrels, stairs or ladders), reserves doorway and stair cells, places the chest and the spawner plinth first so the recipe furnishes round them, runs the recipe from `rooms.RECIPES`, and writes the label list to `tools/rooms_log/<id>.labels.json`. New recipes registered into `rooms.RECIPES`: `rose_gallery`, `ballroom`, `pack_hall`, `trophy_hall`, `hide_workshop`, `stable`, `apothecary`, `library_hall`, `blood_cellar`, `foundry_hall`, `guard_room`, `gallery`.
- `castle_dress.py` calls it for the ids in `castle_plans.AUTHORED` (instead of `single_rooms.furnish`), after the flights and doors, so every room has its reachable entrance first.
- `tools/room_loot.py` (run once, new tables under `data/noctis/loot_table/chests/`): `room_armoury` (iron and chainmail tier with a rare diamond sword, no Exalted or Eternal gear), `room_library` (books, paper, scrolls, enchanted books), `room_apothecary` (potions, herbs, glass bottles), `room_larder` (food), `room_treasury` (gold, emeralds, royal garnet, a rare diamond).
- `tools/room_plan.py` (new): floor plan per level with furniture colours and the room labels; used for the images below.

### Rooms by structure (observed in the label logs)

| Structure | Rooms authored | Chests with logic | New spawners | Notes |
|---|---|---|---|---|
| thorn_court | 37 zones in the 12 townhouses (ground, first, second storey): kitchens, armouries, libraries, apothecaries, chapel, rose gallery, dining halls, salon, war and watch rooms, 17 ladies' chambers; ballroom in the palace south hall | armoury, library, apothecary, larder | none | upper floors split by flight holes get 4 to 8 items; the palace (x28 to 54) upper floors are still not reachable |
| vharn_citadel | keep hall split by two screen walls (4 high, hall keeps its height): war room, arsenal, barracks, forge pit, prison west; armoury, mess, vault east; three doors per wing; a ladder in each north alcove to the roof deck through the turret door | armoury x3, larder, treasury | none (the arena spawner is untouched; a guard spawner in the arsenal found no 3 x 3 base) | boss arena geometry untouched |
| fang_hold | 24 zones in 8 buildings: pack hall with long table and fire pit, trophy halls with pikes, hide workshops, beast pen, sleeping dens, armouries, feast hall, alpha's chamber, four lookouts | armoury, larder | none | |
| hunter_village | 20 zones: barracks, armoury, chapel, archive, silver forge, alchemy lab, stable, command post, workshop, quarters | armoury, forge, stable | none | alchemy lab found no free wall slot for its chest |
| vesper_city | 28 zones: mansions with dining rooms, libraries and bedchambers, ballroom in the grand hall (7 x 7 atrium), apothecary, gallery, blood cellar, kitchen house | library, apothecary, larder | none | the atrium balconies (y10, y19) are not reached |
| nyx_sanctum | direct placement in the nave: crystal pillars (obsidian foot, amethyst shaft, crying obsidian crown, end rod) on both sides, 10 void braziers (soul campfires on obsidian), soul lanterns along the aisle, a stepped boss platform with crying obsidian rim at the altar end, reliquary alcove round the west chest | the two existing chests | none | the nave is open to the End sky; the audit counts only 51 roofed cells, 28 of them dark ledges |

### Audit changes (`tools/audit_structures.py`)

- **`unreach_floor` now means rooms.** A clump of unreached standing cells is moved to a separate `rib_floor` list (not counted) when most of its cells do not stand on a full block, when the strip is one or two cells wide, or when the floor-level support of the cells averages 2.3 neighbours or less. That covers wall tops, parapets, pillar caps, vault ribs and ledges. The raw percentage column (`unr%`) is unchanged and still counts them, so it is the honest total.
- **Blocked doors:** a door is blocked only when one of its two cells in front cannot be stepped into. Slabs, stairs, carpet, wall tops and listed air count as passable. This removed the vharn_citadel false positive at (8, 3, 58).

### Audit before and after (the figures marked * are after the reclassification and are not comparable with the ninth batch)

| Structure | unr% before | unr% after | unrFl before | unrFl after | dark% before | dark% after | blocked doors | chests |
|---|---|---|---|---|---|---|---|---|
| thorn_court | 20.8 | 18.8 | 102 | 39* | 11.0 | 12.8 | 0 | 19 |
| vharn_citadel | 28.6 | 21.3 | 41 | 20* | 12.7 | 13.9 | 1 (false) to 0 | 11 |
| fang_hold | 7.8 | 8.5 | 18 | 0* | 0.2 | 0.3 | 0 | 10 |
| hunter_village | 6.8 | 7.0 | 13 | 0* | 2.4 | 1.8 | 0 | 10 |
| vesper_city | 10.1 | 12.1 | 27 | 4* | 0.1 | 0.4 | 0 | 15 |
| nyx_sanctum | 9.6 | 9.3 | 5 | 2* | n/a | 54.9 (28 of 51 roofed cells) | 0 | 2 |

With the reclassification switched off the same NBT gave 95 (thorn_court), 38 (vharn_citadel), 28 (vesper_city), 17 (fang_hold) and 12 (hunter_village), so the real change from the room work alone is small; the filter explains most of the drop.

### Images

`docs/gallery/interiors-thorn_court-rooms.png`, `interiors-vharn_citadel-rooms.png`, `interiors-fang_hold-rooms.png`, `interiors-hunter_village-rooms.png`, `interiors-vesper_city-rooms.png`, `interiors-nyx_sanctum-rooms.png` (labelled floor plans).

### Not done in this batch

- No new themed spawners: the recipes ask for a clear 3 x 3 base and the prison, barracks and arsenal of vharn_citadel have none after the furniture is laid out. The generators' existing spawners stay.
- thorn_court palace and the corner towers' upper floors, the vesper_city atrium balconies, the hunter_village alchemy-lab chest and the vharn_citadel boss arena dressing were left as they were.
- Furniture density on narrow upper floors is low (the rectangles are strips between flight holes).
- `python tools/check.py` stops on a missing `gloamstone_bricks_wall_inventory.json` model that belongs to the Gehena block work in progress, before it reaches the loot tables; the five new tables parse as JSON and use vanilla items plus `noctis:royal_garnet`. `check_dungeons.py` passes.

## Eleventh batch: ways in for every chest, spawner rooms, street lamps (17/12/2026)

Scope: Python and NBT only. Nothing was run in the game, no GameTest, no Gradle. Marks: **implemented** = written to the templates by the tools; **observed** = seen in the audit numbers or the plan images; **inferred** = derived from the data; **needs test** = to be walked in the game (list in `docs/TESTING.md`, "Interiors round 11").

### 1. Chests that no one could reach (towns)

`tools/town_access.py` (new, see TOOLS) takes every container the flood fill of `voidfill.analyse` cannot reach, finds its room and builds the way in that costs least: a style door in a plain wall, a straight flight, a ladder with plank pegs, or a ladder shaft through a floor. Every candidate is built, re-analysed and undone before the best is applied.

| Settlement | Unreachable containers before | after | Ways built (piece: kind) |
|---|---|---|---|
| Frostfang Lodge | 8 | 0 | cabins: flight; moot_hall and moot_hall_b: 2 flights and a ladder; ward_cabins_e and _w, ward_shrine_w: ladder each (the upper floors of the cabins had no stair) |
| Cinder Forge City | 9 | 0 | outer_shanties: 3 flights and 2 ladders; outer_fields, foundry (attic), ward_terraces_e: ladder each; ward_forge_e: flight |
| Vesper Castle | 8 | 0 | keep: ladder shaft from the keep floor to the undercroft (throne hall, 2 spawners), 2 doors into the undercroft; bastion_yard_e: a door in the south wall of the round tower (its five floors and the vault below had no entrance) |
| Ashen Warcamp | 6 | 0 | outer_fields: flight and ladder; annex_a and annex_b: 4 more (flights and ladders to the lofts) |
| Dawn Bastion | 2 | 0 | root and ward_grave_e: a door each |
| Thorn Capital | 2 | 0 | ward_garden_e and terraces: a ladder each |
| Penitent Fortress | 1 | 0 | outer_shanties: a flight |
| Pale Necropolis, Vesper Town, Bjornheim | 0 | 0 | not touched |

Implemented, observed: `voidfill.py --list` finds 0 unreachable containers in the ten settlements (was about 36). `audit_interiors.py`: floating, blocked chest, blocked door, dead stair, foot blocked, bad ladder, lost, road prop, lamp off, prop door, lamp cluster = 0 in all ten settlements. One ladder that hung on a hearth (frostfang moot_hall_b) was found by the audit and got a plank post; `repair_ladders` does this automatically now.

Hand-reading rules the tool follows: doors use the style's own door block and trim jambs and look toward the street when the room borders it; stairs use the wood of the building with a plank riser and a fence rail beside the hole; ladders hang on a full block (a post where there is none); furniture on the way is cleared only when it is soft (rugs, stools, crates, candles).

### 2. Palaces, atriums, citadel

| Structure | Result (audit `unrFl`, rooms that are not rock pockets) | What was built |
|---|---|---|
| thorn_court | 39 to 31 total, **0 real rooms left** (the other 31 are pockets of unlisted cells, see below) | palace hall y10 (39 cells): flight of 8; palace first floor y12 (25 cells): flight of 4; palace upper hall y18 to 24 (90 cells): flight of 4 from the floor below; two 7-cell upper rooms: flight and door |
| vesper_city | 4 to 2 | atrium ground door, atrium balcony y10: flight of 7. The y19 balcony (52 cells, 36 of them unlisted cells) and one 8-cell room remain |
| vharn_citadel | 20 to 13 | three flights to the tower rooms at y8 and y11, two doors at y23; three tower tops of 5 cells and the pockets remain |
| fang_hold, hunter_village | 0 to 0 | the audit already counted no unreachable room; the alchemy lab of hunter_village got the chest it lacked (`spawn_rooms.py`, loot room_apothecary, `chests` 10 to 11) |

Pockets of unlisted cells: the singles only list the blocks the generator wrote. A sealed hollow whose cells are all unlisted (31 in thorn_court, 10 in vharn_citadel, 1 in vesper_city) is counted by the audit but is not a built room: in the game it is whatever the terrain or the air was. `town_access.py --singles` skips them and says so; a door into one is refused because the audit calls it blocked (a first attempt made four such doors and they were removed). If the owner wants them as rooms the next step is to write them as air and give each a door; I did not, because most are 3 x 3 hollows inside columns.

### 3. Themed spawner rooms (new `tools/spawn_rooms.py`)

Each spawner stands on a 3 x 3 plinth of chiseled polished blackstone with four soul-lantern posts, inside a reached, roofed room with the loose furniture of a 5 x 5 patch cleared, with a kit of props that says why the mobs are there and a chest of its own with a `room_*` loot table (no tier above the structure's own; Overworld ones have no Exalted or Eternal gear). The room kind is read from the furniture around the patch; where nothing says more it is a crypt. Mobs: Noctis fiends of the structure's own biome, vanilla undead, Nether mobs in the Nether citadel, Enderman and wailing spirits in the End.

| Structure (biome) | Spawners before | after | Rooms (position of the spawner, kind, mobs) |
|---|---|---|---|
| thorn_court (Thornlands) | 0 | 3 | undercroft (39, 2, 38) and (49, 2, 34), tower (5, 24, 4): thorn stalker, mourner, blood leech |
| ivory_keep (Ivory Wastes) | 0 | 3 | barracks (42, 25, 33): ivory ghoul, mourner; chapels (43, 9, 42) and (33, 17, 43): glass wraith, frost wight |
| ashen_warren (Glacier of Sorrow) | 0 | 3 | barracks (10, 7, 10) frost wight, mourner; arsenal (27, 11, 5) frost wight, ivory ghoul; crypt (41, 11, 5) frost wight, mourner |
| penitent_monastery (Penitent Dunes) | 0 | 3 | prison (9, 2, 63) mourner, dune flagellant; chapel (43, 2, 63); crypt (52, 31, 12) with ivory ghoul |
| cinder_palace (Ember Fen) | 2 | 3 | forge (21, 17, 41): cinder imp, ash revenant |
| blood_cathedral (Overworld) | 1 | 2 | crypt (28, 2, 31): ghoul, plague zombie |
| ember_bastion (Overworld) | 0 | 1 | crypt (15, 11, 8): crypt archer, ghoul (only one clear patch exists) |
| vharn_citadel (Nether) | 1 | 2 | crypt (24, 4, 18): wither skeleton, grave knight (only three clear patches exist, one fitted) |
| nyx_sanctum (End) | 0 | 1 | crypt (24, 16, 28): Enderman, wailing spirit |
| sunken_cathedral | 0 | 0 | no clear patch: the nave is flooded; not forced |
| towns, streets, vesper_city, fang_hold, hunter_village | 0 | 0 | by rule: no spawner in a safe place |

Implemented, observed: `audit_structures.py` reports 0 buried, floating, blocked or shut chests and spawners in all nine structures after the pass; every spawner has a chest within ten blocks (`spawn` column: thorn_court 3, ivory_keep 3, ashen_warren 3, penitent_monastery 3, cinder_palace 3, blood_cathedral 2, vharn_citadel 2, ember_bastion 1, nyx_sanctum 1). Inferred: the spawner rules ignore light like the dungeons, so a lit room still spawns. Needs test: that the mobs spawn and the rooms read as intended (props are placed on the ring of the patch and were checked only in ASCII plans); that the plinth does not clash with the floor inlay of the room.

### 4. Street pass

The lamp-spacing step of `street_pass.py` only looked at the dominant street layer; the 10 remaining `lamp_gap` blocks (Penitent 6, Cinder 2, Thorn 1, Bjornheim 1) were on raised yards and terraces. It now runs on every layer the audit counts as a street. Result: `lamp_gap` 10 to 1 (Bjornheim ward_tower_e), `road_prop` 0, `lamp_off` 0. `dark` stays at 6 (Dawn 3, Thorn 3): stained-glass nooks of towers that the light model reads as lit (one nook of the Thorn garden ward replaced one of the Thorn shanties). `python tools/lighting.py` was rerun after the new doors and landings (added 5 lights).

### Images

`docs/gallery/interiors-<id>-round11.png` for ashen_warcamp, cinder_forge_city, dawn_bastion, frostfang_lodge, penitent_fortress, thorn_capital, vesper_castle (towns), thorn_court, vesper_city, vharn_citadel, ivory_keep, ashen_warren, penitent_monastery, cinder_palace, blood_cathedral, ember_bastion, nyx_sanctum, hunter_village (singles): before on the left, after on the right, only the area of the changed blocks, one row per storey.

### Not done, and why

- The 31 + 10 + 1 pockets of unlisted cells (see 2) and the three 5-cell tower tops of vharn_citadel and the 8-cell room of vesper_city: no candidate way in without breaking a wall that a ladder, flight or door cannot hang on.
- sunken_cathedral spawners; second and third spawners of ember_bastion, vharn_citadel and nyx_sanctum (no clear patch).
- The `rmBare` and `rmNoFn` counts of the spawner rooms were not measured (the structures have no room log).

## Twelfth batch: Countess Maren's castle as a household, and the castle kit (19/12/2026)

Owner complaint: giant structures that are empty, with no loot, no rooms, no content. One structure was rebuilt with great care: `crimson_castle` (Overworld, vampire clan, boss Countess Maren). The method is a kit, so the next castle can use it. It is **not** applied to any other structure.

### Measured (tools/emptiness.py crimson_castle, stitched grid of the 18 templates)

| | before | after |
|---|---|---|
| indoor cells | 17433 | 17153 |
| furnishing blocks per 1000 indoor cells | 24.3 | 82.1 |
| distinct furnishing kinds | 32 | 43 |
| soft decor per 1000 | 93.1 | 116.9 |
| containers per 1000 / chests with loot | 1.5 / 17 | 7.0 / 41 |
| story carriers (signs, lecterns, shelves) | not counted | 281 |
| bare share (no furnishing within 2 cells) | 47.9% | about 41% |
| recorded rooms | 13 | 46 |

The bare share stays high on purpose-built empties: the throne hall (the boss arena, untouched), the flooded cistern, the tower shafts and the ground ring round the arena.

### Pipeline

- `tools/dungeons.py crimson_castle()` still builds the shell (crag, curtain wall, towers, keep, bailey buildings, dungeon). The old `furnish()` calls and the `dungeon_rooms.register('crimson_castle')` block are gone.
- `tools/castle_maren.py dress(t, P)` is the hook (`dungeon_dress.ZONES['crimson_castle']`), run after the shell and before the lamp, chest and orientation passes. It lists rooms as rectangles per storey (`KEEP`, `CHAPEL`, `EAST0`, `EAST1`, the dungeon blocks), partitions walls between them, cuts doorways, floors, beams, furnishes each room with a function and hangs the doors last.
- `tools/castle_kit.py` is the reusable part: `Kit.partition` (walls from a rectangle list), `opening`/`hang` (doors queued so zones see the entries), `floor`, `beams`, `zone`, `islands` (free-standing groups on a staggered grid: tables, desks, sofas, coffins, cages, stacks of shelves), `scatter`, `sign`, `lectern`, `frame` (item frames), `chest` (loot table `castle/<name>`, optional vanilla `lock` component keyed to an item), `carve` lives in castle_maren. Everything is hash-seeded so the variants of a tile agree at the seams.
- Text: `tools/castle_lore.py` (English first, Portuguese beside it; 105 keys `noctis.misc.castle.*`, signs and book pages are translation keys). Loot: `tools/castle_loot.py` writes 20 tables under `data/noctis/loot_table/chests/castle/`. `generate.py` runs both before `dungeons.py`.
- Regenerate: `python tools/dungeons.py crimson_castle --no-gallery`, `python tools/chandelier_dressing.py crimson_castle`, then the lint order (prop, support, prop, solid_repair, structure_repair, structure_lint, check, check_dungeons, audit_structures), then `python tools/spacing.py` and `python tools/grounding.py` because dungeons.py rewrites the structure JSON.

### Rooms (template coordinates, floors y 30 / 39 / 48 / 57)

- Keep, first floor: the Long Gallery round the throne hall, item frames with heads at two heights (the casts of faces) and one empty frame with its sign ("Reserved for the last sitting"), benches, candelabra, runners.
- Keep, second floor: west stair hall, Chancery (ledgers, strongboxes), Great Hall (feast tables, high seat and braziers), east stair hall, War Room, Library, Map Room, hidden Study.
- Keep, third floor: the Countess's wing (landing, Atelier of Casts, dressing room, oratory, bedchamber) and the east wing (Marshal's quarters with a guard post, counting house, strongroom, Treasury with three locked chests; the Marshal's chest holds the treasury key).
- Bailey: chapel (nave with pews facing the altar, chancel, sacristy, reliquary), east range ground floor (guard hall with a guard post, armoury, kitchen, larder, barracks, stair), upper floor (dormitory, sewing room, infirmary), four courtyard strips of crates, barrels, benches, a cage, braziers.
- Under the crag: cell hall (cages, benches, anvil, jailer's log), crypt (coffins along the south wall, gravestones, ossuary shelves, an empty alcove), vault, and a hidden cache cut into the rock south of the crypt, sealed with two blocks of cracked stone bricks that a pick opens (the jailer's log hints at it).
- Done in the thirteenth batch (below): the four curtain towers, the barbican, the cistern walkways. Not done: a locked door with a lever (locks are on chests only, no redstone), the four keep corner towers (they overlap the keep).

### Rules the kit obeys

No prop stands on a bottom slab or stair, nothing hangs from air, door fronts are reserved (cell doors found in a rectangle are reserved automatically), every piece has an access cell and `Zone.finish()` undoes pieces no one can reach. `furniture_wall` and the lint order must be 0; the four `stair_floating` roof stairs at y 67 of the keep were already there.

## Thirteenth batch: the castle finished, one engine for the other giants (19/12/2026)

Owner: "put many decorations in the structures, really many, inspired by When Dungeons Arise and Dungeons and Taverns". The castle gets the parts it lacked and the kit becomes a generic engine, then Gallows Hill and the Plague Asylum are furnished with it, one commit each. Photographs: `docs/gallery/struct-castle-towers-cistern.png`, `struct-castle-contact-sheet2.png`, `struct-fort-contact-sheet.png`, `struct-asylum-contact-sheet.png`.

### Castle, what was added

- **Towers** (`tools/castle_towers.py`): `Tower` finds the floors of a round or boxy tower by scanning its centre column, builds a flood-filled mask per floor, puts a ladder on the rim opposite a doorway cut through the shell, seeds the zone entries at the ladder front and the door so the reachability pass works, and places props round the rim (every second cell, sorted by angle). Programs: watch (guard post, archers, beacon, lookout), observatory (lens, orrery), archive (masks), ossuary (bones), gate (guard room and winch). Curtain towers (22,22), (106,22), (22,106), (106,106) from y 31 to 57, barbican (57,108) and (71,108) to y 52. The four keep corner towers overlap the keep and are deliberately not dressed.
- **Cistern** (`dress_cistern`): a three block full-block causeway along x 84..86 and z 42..44, iron-bar rails two high on the water side, soul lanterns on chains every four blocks, four landings (sluice, stores, diver, lamp) with chests, lecterns and props.
- **Shelf walls** (`Kit.shelf_wall`): vanilla bookshelves two high with a chiseled bookshelf every third cell and a gap every few cells (chancery, library, map room, study, counting house, sewing room). `Kit.ladder`.
- **Hidden study**: reached through two blocks of cracked polished blackstone bricks at (75, y+1..2, 62) from the map room; a ledger page in the chancery says "the north wall of the map room has been mended twice". Break them with a pickaxe.
- **Lighting**: `dungeon_dress.LIGHT_MIN` raises the street-lamp threshold for the castle (block light 6, lamp spacing 6: 259 posts at 1, 469 at 6). Cobweb probability .6 to .35.
- **Bug found**: `street_sack_pile` was written without its namespace in a floor layer (generator printed INVALID); fixed.

### Engine (`tools/dungeon_rich.py`)

A generator in `dungeons.py` builds the shell and a first layer of furniture and records `t.rooms` (kind, rectangle, floor, authored recipe). `dungeon_dress.ZONES[id] = lambda t, P: dungeon_rich.enrich(t, P, id)` runs after that. For each room it builds a `Kit` zone, reserves the doorways, marks as `hard` every cell that cannot be walked to from a doorway (the far side of an inner wall, a sealed alcove) and every cell within 3 of a spawner, then applies the room's spec from the profile `tools/rich_<id>.py`. Spec keys, in order: `floor` (field, accent, step), `beams`, `shelves` (sides, gap), `walls` (bay sequence, sides, pitch), `scatter`, `islands` (kinds, pitch, inset), `centre`, `chests` (table or (table, kwargs)), `book` (title, author, id), `carpet`, `sign`, `lights`, `layers` (living, war, service, holy, crypt), `density`, `frames`. A prop name `prop:<name>` is any Noctis prop, a `('v', 'block|state')` tuple is a vanilla block. Specs can be keyed `kind@x,z,y` for one room of a repeated kind. `prepare(kit, P, lore)` runs before the towers (gatehouse floors), `extra(kit, P, lore)` after (yards). `Zone.finish()` undoes every piece without a path from a door, so no room is ever shut by furniture. Text: `tools/dungeon_lore.py` (`Lore(sid, signs, books, lines)`, English and pt_br, keys `noctis.misc.<sid>.*`, extracted by `tools/i18n_tables_rich.py`). Loot: a profile's `LOOT` dict is written by `tools/rich_loot.py` to `data/noctis/loot_table/chests/rich/<sid>/`. Regenerate with `bash tools/regen_structure.sh <id>...` (dungeons.py, chandeliers, prop and support lint, solid and structure repair, spacing, realms, grounding, lints, audit, check_dungeons; about 2 minutes per structure).

### Gallows Hill (gallows_fort; Dawn Order, Overworld)

Identity: spruce, stone bricks and iron, everything for use, never for comfort; lore is Grandmaster Aldric's "one innocent in 3,008 burnings" (docs/LORE.md). Rooms: barracks (rota book, armoury), quartermaster stores, forge hall (silverworks), the Archive of the Fires (ledger of the 3,008, the girl of eleven), chapel of the Dawn, the muster hall, laboratory (dispensary), watch room, prison block, interrogation hall. Towers: gunnery (powder store, marksmen), bell, witchfinder, silver vault; both gatehouses get two planked floors (guard room, winch, rifle rack). Yards: muster ground with training dummies, supply row, shooting range, south yard with a pike and notice boards. Loot: armoury, stores, silver, archive, chaplain, dispensary, watch, confiscated, witchfinder.

### Plague Asylum (plague_asylum; pale clan, Overworld)

Identity: pale tile, brick, enamel and iron bars; everything labelled and numbered; lore is Dr Aldous Pym's cold cure and Case Fourteen, the Gorged One locked below (docs/LORE.md). 18 roles by position: admissions, hydrotherapy, operating theatres (mortuary slabs, cauldrons), observation, fever and convalescent wards (bedrolls), isolation cells, records (shelf walls, desk, Case Fourteen), reception (the matron's keys), day room (carpet, sofas, clocks), chapel, pharmacy, library, restraint room, morgue (ossuary, coffins), strongroom (valuables table). Loot: ward, surgical, pharmacy, records, matron, chapel, morgue, valuables.

### Numbers (tools/emptiness.py, stitched templates)

| structure | furnishing per 1000 | kinds | soft decor | containers | loot chests | story carriers | bare share | rooms | score |
|---|---|---|---|---|---|---|---|---|---|
| crimson_castle before this batch | 82.1 | 43 | 117 | 7.0 | 41 | 281 | about 41% | 46 | 79.9 |
| crimson_castle after | 90.7 | 47 | 189 | 8.6 | 45 | 344 | 24.4% | 77 | 95.1 |
| gallows_fort before | 36.4 | n/a | n/a | n/a | n/a | n/a | 46.3% | 10 | 78.2 |
| gallows_fort after | 83.5 | 40 | 271 | 16.6 | 21 | 92 | 26.1% | 40 | 94.8 |
| plague_asylum before | 35.0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 83.1 |
| plague_asylum after | 106.8 | 35 | 393 | 6.2 | 44 | 455 | 8.3% | 42 | 98.3 |

Honest reading: furnishing and soft decor now sit at or above When Dungeons Arise (77 and 123 per 1000). Story carriers per 1000 indoor cells: castle 20, fort 17, asylum 28, WDA 75, so we still say less per cell with signs, shelves and lecterns than WDA. The asylum's 106.8 is high on purpose (wards are rows of beds) and the photographs show it as dense but readable; the 8.3% bare share means almost no breathing room. The numbers are static: they do not see light, silhouette or how a room feels.

### Seen in the game (natural world, seed 26012026, scene `castlewalk`, spectator camera, 99 + 50 + 42 cameras)

Castle: all four curtain towers and the barbican are lit and furnished on every floor, the study is reachable and holds a chest, shelves and a lectern; the cistern landings are small, dim and the least convincing part. Fort: barracks, forge hall, library, chapel, cells, interrogation hall are dense and lit (about 40 hanging lights per big room, some cobwebs at head height); the laboratory still shows the generator's banquet table and bone ribs (first layer, not ours). Asylum: every ward is full; the surgery and treatment rooms used banquet tables in the first photograph and were changed to mortuary slabs afterwards (not photographed again).

### Not done / not verified

Nobody played the structures: the treasury key opening the chests, loot rolling from a placed chest, guard posts spawning guards and the cracked walls breaking are verified only as data (GameTest `RichLootTest` rolls every table and tests the keys against the vanilla lock), not by walking. The generators' own lighting still leaves the cistern and tower stair shafts dim. Werewolf Den (cave-built, no room rectangles) needs a separate cave engine and was not touched. Vampire manors/cathedrals, Gehena keeps, hunter forts other than Gallows Hill remain at the older density (see the emptiness ranking). No "before" photographs of the fort and asylum exist; the numbers and the older `interiors-*.png` plan images are the only comparison.

## Fourteenth batch: story carriers, walk test, light, six structures (20/12/2026, branch wt/structures2)

Owner direction (20/12/2026): "structures must not lose to When Dungeons Arise, Dungeons and Taverns, YUNG's"; the gap measured after round 13 was story carriers (20, 17 and 28 per 1000 indoor cells against 75), light and reachability. This batch gives every touched structure its own identity (rooms, story, loot, one set piece), measured before and after with the same two tools, and a walk test that stops us claiming rooms nobody can reach. One structure per commit. Commits: castle (with the shared engine), gallows_fort, plague_asylum, werewolf_den, blood_citadel, black_cathedral.

### Engine and tools added in this batch

- `python tools/walk_check.py <id>... [--json out] [--verbose]` stitches the jigsaw pieces (`audit_structures.Scene`), opens the secret walls named in `SECRET` (cracked blocks a pickaxe breaks), floods the standing cells from `ENTRANCE` with the walking rule of the audit (steps of one block, stairs and slabs climb, doors, trapdoors and ladders pass, iron bars and fences stop) and fails when a named room (`NAMED`), any logged room or any chest, barrel or lectern has no reached cell beside it (water cells touching a reached cell count for swimmers). Coordinates are template coordinates; a grid that starts left of the start piece (blood_citadel) is shifted. `ROCK_OPEN` turns the audit's "unwritten cell under something solid is rock" model off for structures that stand on lava or open ground. It is a model of walking: no keys, no levers, no jumps over gaps, doors counted open.
- `Kit.unshut()` (`tools/castle_kit.py`): a chest, barrel or lectern with no standing cell beside it loses its furniture neighbours (not tile blocks, doors, windows or bars, and the stack above them); a plain barrel that stays shut is removed. Called after `kit.hang()` in `dungeon_rich.enrich` and again in `dungeon_dress.dress` after the lamp posts (a lamp post had shut containers in again).
- `Kit.post_sign()` (standing placards on a full block: a sign on a post, for caves and open halls), `dungeon_rich.wall_notes()` (scans every free wall cell of a zone, signs at least three cells apart, a deck of note ids so no room repeats a text) and `floor_notes()` (placards on free cells that touch a wall or a piece, four cells apart). Themes (`war`, `service`, `holy`, `crypt`, `living`) come from each profile's `Lore(..., notes={theme: [sign ids]})`; counts come from the zone area (`area // 12` wall notes, up to 22; `area // 30` placards from 60 cells).
- `dungeon_rich.thin_lights(t, gap)` with a profile's `LANTERN_GAP` removes hanging lanterns closer than `gap` cells (the asylum had hundreds); the spec keys `clear` (take away the generator's first furniture layer) and `walls2` (a second wall sequence) exist for rooms the generator dressed with the wrong things.
- Measuring: `python tools/structure_benchmark.py <label> <folder> [--min-indoor N]` (committed templates were extracted with `git archive HEAD <folder>` into a scratch directory outside the repository for the "before" numbers) and `python tools/emptiness.py <id>`.
- `tools/spring_proof.py`: rewrites wall and ceiling blocks that vanilla's fluid springs could turn into a fluid source. A precaution only; it was not the cause of the water in the den and the cathedral (that was waterlogging, see "Water in the rooms" below and `tools/waterproof.py`).
- `python tools/waterproof.py [--check]`: sets `liquid_settings: ignore_waterlogging` in every `worldgen/structure/*.json` except the aquatic ones (`AQUATIC` in the file). The field belongs to the structure JSON; on a pool element it is silently ignored. Idempotent; `generate.py` and `regen_structure.sh` run it after `grounding.py`, `check.py` runs `--check`.
- `PreviewWaterProbe` (preview only, `-PnoctisPreview`): server command `/waterprobe <structure_id> <x> <z>` (any block of the start chunk; `locate structure` gives it). Reports template air cells that hold water (source / flowing), the blocks holding water in the box (a `*` marks a cell the template does not write as air or water, so the world put the water there), water cells touching template air, and water by height. `forceload add` the area first, then stop and start the server and probe again: fluids tick late. Drive it with rcon (`enable-rcon`, `rcon.port`, `rcon.password` in `run/server.properties`).
- `CastleWalk` (preview only): lists the pieces of the found start (`NOCTIS PIECES n`) and, with `NOCTIS_WATER_PROBE=1`, prints every water block inside the piece boxes (`NW x y z S|F block`), to compare with a template.

### Crimson Castle (crimson_castle; Countess Maren, Overworld)

What changed: about thirty more notices (`tools/castle_lore.py`, themes war, service, holy, crypt, living) hung by `castle_maren.layer` on every room (`area // 13`, up to 18) plus standing placards in the big ones; the cistern landings are 9 x 7 with 2-wide bridges and three chain lamps each, and a 2-wide well of water at x 73..74, z 53 over the diver's cache pit so the cache can be reached swimming; defects found by the walk test: the keep's stair flights were swallowed by the corner-tower ring, the arena's south wall was solid (gate x 62..66, z 63 opened), the gallery strips were split (arches at (64, 34) and (64, 61)), the hut's east door (x 61, z 98..100) opened into a wall, and the foot of keep flight 3 had air behind it (landing at (45..46, 48, 33)).

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`) | 23.0 | 48.3 |
| furnishing / decor / containers per 1000 (benchmark) | 85.3 / 165.4 / 8.1 | 82.2 / 164.3 / 8.8 |
| lights per 1000 (benchmark) | 78.9 | 76.8 |
| bare share (benchmark) | 32.5% | 31.9% |
| `emptiness`: furnishing, kinds, carriers, bare, score | 90.7, 47, 344, 24.4%, 95.1 | 88.0, 46, 759, 23.7%, 95.3 |
| `walk_check`: rooms reached, named targets, containers lost | 85 problems | 77 / 77, 31 / 31, 0 of 177 |

Seen (client, seed 26012026, 12 cameras, `docs/gallery/struct-p3-castle-a.png`, `-b.png`): the great hall, library and treasury are lit and inhabited; the study is tight and furnished; the tower shows a sign, a ladder, lanterns and props; the arena gate opens onto the braziers of the arena; the four cistern landings are wide, checkered and lit but only three to five props each, the weakest rooms of the castle. The signs of the study showed their translation keys because `en_us.json` had not been regenerated at that moment; it is in this commit.

Not verified: the diver's cache by swimming; the treasury key; walking the keep stairs in play.

### Gallows Hill (gallows_fort), phase 3

What changed: laboratory rewritten (`clear`, polished andesite and stone brick floor, beams, `walls2` bays of alchemist shelves, hutches and holy-water fonts, islands of cauldrons, a desk, a bench and a lamp, two dispensary chests, a runner); 36 notices (n_duty ... n_pen: bell counts, carts, hangings at noon, "pay the hangman first", salt on the sill) merged into the war, service, holy, crypt and living themes; `yard_doors()` cuts four 2-wide doorways (x 24 and 88, z 22/23 and 89/90, y 23..25) and one in the library partition (x 44..45, z 38). `LANTERN_GAP` 5.

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`) | 22.0 | 37.5 |
| furnishing / decor / containers per 1000 (benchmark) | 65.6 / 263.2 / 10.2 | 62.2 / 183.5 / 9.9 |
| lights per 1000 (benchmark) | 95.5 | 69.0 |
| bare share (benchmark) | 24.7% | 28.0% |
| `emptiness`: furnishing, kinds, carriers, bare, score | 83.5, 40, 92, 26.1%, 94.8 | 77.8, 38, 200, 25.9%, 94.8 |
| `walk_check` | three corner towers, one library strip shut | 40 / 40 rooms, 28 / 28 named, 0 of 91 containers lost |

Soft decor fell on purpose (the hanging lanterns and cobwebs of the generator were thinned); the gap to 50 carriers per 1000 stays open for the stores, the yard and the towers, which still hold more props than words.

### Plague Asylum (plague_asylum), phase 3

What changed: 32 notices (n_bed ... n_shut: the toll, the door that was never locked, pills at six, hair, the bath, lullabies, the lime pit) in the service, crypt, living and holy themes; fewer hanging lanterns (`LANTERN_GAP` 6, measured lights per 1000 85.0 to 58.0); the exit hut's trench is floored (x 111..117, z 28) so the shaft to the drowned treasury is walkable.

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`) | 23.9 | 61.7 |
| furnishing / decor / containers per 1000 (benchmark) | 90.4 / 333.3 / 5.8 | 84.5 / 228.1 / 5.8 |
| lights per 1000 (benchmark) | 85.0 | 58.0 |
| bare share (benchmark) | 14.5% | 21.9% |
| `emptiness`: furnishing, kinds, carriers, bare, score | 106.8, 35, 455, 8.3%, 98.3 | 99.8, 35, 1187, 7.7%, 98.5 |
| `walk_check` | treasury, shaft and 8 chests shut off | 42 / 42 rooms, 23 / 23 named, 0 of 110 containers lost |
| `structure_lint` ceiling_hole / floor_hole / stair_floating / furniture_wall | 764 / 133 / 6 / 3 | 764 / 133 / 6 / 8 |

Seen (client, `docs/gallery/struct-p3-asylum.png`): the operating theatres have their mortuary slabs on tiles and read as theatres (slabs on tables, cauldrons, cobwebs), the wards are rows of beds with chairs and tea tables, the library has shelves, desks and a lectern; lanterns are still plentiful (about twenty in a view) but no longer a forest. The signs of the first theatre showed translation keys because `en_us.json` had not been regenerated at the time (merged in this commit).

`furniture_wall` 8 (the committed state had 3) sits in the variants t1_0_0 and t2_0_0 and the start piece: a chapel pew, a desk or a bookcase facing a wall or gravel. `structure_repair` leaves them. Open.

### Hrodulf's Den (werewolf_den), phase 3

The den has no rooms: five blob caverns (`t.caves`, now recorded by `dungeons.werewolf_den`) connected by tunnels, a hoard vault behind the throne cavern and a curtain wall at the mouth. The rich profile (`tools/rich_werewolf_den.py`) dresses each cavern by recipe instead of by room: the moot (tiers of rock seats, braziers, a throne place, pack notices), the whelping cavern (straw beds, Liv's cairn with a sign "Here lies Liv."), the larder (hanging meat, salting troughs, barrels, ribcages), the moon pool (a pool, bone rings, watch posts) and the hoard (heaps, racks, armour stands). Props stand on the rim of the cave, never in its centre; notices are standing placards (a sign on a post) because a cave has no wall to hang on; 10 per cave, one per pack text, five themes (moot, whelping, larder, pool, hoard) in the pack's voice (counts of the dead, who eats first, the moon calendar). Hrodulf's hoard vault gets a lectern, racks and eight notices. `LANTERN_GAP` 5, soul lanterns and braziers for light.

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`) | 0.0 | 16.1 |
| furnishing / decor / containers per 1000 (benchmark) | 16.7 / 71.3 / 2.9 | 31.4 / 135.6 / 4.0 |
| lights per 1000 (benchmark) | 39.5 | 74.7 |
| bare share (benchmark) | 51.4% | 33.5% |
| `emptiness`: indoor, furnishing, kinds, carriers, bare, rooms, score | 3988, 23.3, 13, 0, 41.2%, 0, 56.1 | 3990, 47.6, 18, 79, 20.3%, 6, 85.2 |

Seen (client, `docs/gallery/struct-p3-den.png`): props, braziers, bones and furs, cobwebs and the hanging meat of the larder read well from inside the caves. **Defect seen at first, now solved:** a sheet of water on the floors and waterfalls from the ceilings of the moot, whelping, larder and hoard caverns although the template has no water outside the pool cave. Cause and fix in "Water in the rooms" below; the earlier ruled-out list (missing tiles, springs, open template air) stands. The earlier probe saw only source blocks in cells the template does not write (a lake and the aquifer round it: true) and none in template air because it ran before the fluids had ticked; the water in the caves was flowing water that started in waterlogged blocks.

Not verified: the walk test (the burrow mouth is a cut in the ground pad; `walk_check werewolf_den` starts inside it because the model cannot jump the three block drop); carriers are 16.1 per 1000, far below 50: a cave of mostly empty volume needs props that point at the pack's story, not more signs; nobody played the den.

### Blood Citadel (blood_citadel), phase 3: "The Red Abbey"

Lore not in docs/LORE.md; invented to be consistent with it: an abbey of Lysenne's blood tithe, abandoned after a plague year. Each room carries its own story: barracks (Captain Vesna Kroll's orders, bunks counted by the watch), prison block and torture chamber (Warden Oswin Hale's bleeding rota: who gave how much, when), crypt hall (the sisters, Sister Imelda), treasury (Treasurer Halloran's tithe ledger), library (two levels; Sister Perpetua's plague year), chapel (Mother Agathe's red mass), armoury, antechamber (Abbess Lysenne's letter). Set piece: the bleeding hall of the prison block. 30 wall notes (b_*) and the loot tables `tithe`, `guard`, `donor`, `sisters`, `archive`, `chapel`, `bleeding`, `antechamber`. `LANTERN_GAP` 6.

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`) | 9.4 | 52.9 |
| furnishing / decor / containers per 1000 (benchmark) | 43.9 / 134.9 / 2.3 | 92.7 / 284.5 / 8.0 |
| lights per 1000 (benchmark) | 57.3 | 97.8 |
| bare share (benchmark) | 41.8% | 25.5% |
| `emptiness`: indoor, furnishing, kinds, containers, carriers, bare, rooms, score | 8169, 47.6, 28, 2.0, 93, 34.2%, 10, 78.2 | 8161, 92.1, 38, 6.9, 442, 19.3%, 20, 96.1 |
| `walk_check` | keep shut off (flights swallowed by the corner towers) | 20 / 20 rooms, 0 containers lost |

`walk_check` needs the entrance on the causeway over the lava moat (z 112 to 120) and `ROCK_OPEN` (the audit models an unwritten cell under something solid as rock, which walls in the porches of a structure that stands on open ground). The Nether's lava, fire and mob rules are not modelled.

Seen (client, Nether, seed 26012026, found at chunk 23,22, 10 cameras, `docs/gallery/struct-p3-citadel-a.png`, `-b.png`; `castlewalk` takes `NOCTIS_WALK_DIM=nether` for this): barracks with rows of red beds, tables and notices, a lit crypt hall with sarcophagi and chairs, a treasury of gold piles and chests, the torture chamber's red carpet with anvils and nether wart, the library with shelves, desks and a lectern, the chapel with pews and a checkered floor, the prison block with iron-bar cells, and the armoury, upper library and antechamber with chandeliers and brazier rows. Every room is lit; several cameras ended up against a prop or a spawner cage, so the sheets show props in the foreground more than whole rooms.

Not verified: the re-laid keep stairs by eye (not in a camera; the walk test passes), the exterior from the causeway, ghast and piglin interference, the lava moat in play.

### Black Cathedral (black_cathedral), phase 3: Saint Vesper the Unlit

Lore not in docs/LORE.md; invented to be consistent with it: the cathedral where the Quiet Rule (the Masquerade's first draft) was kept: confession is the feeding, the font is where the unlit are named, and the ossuary is the ledger of the ones who spoke. Rooms: sacristy (vestry notices, "One toll per confession. No more."), scriptorium (the copyists; Brother Anselm Reed), baptistery (the font, Deacon Corvin Pale), ossuary room and ossuary hall (Brother Tomas the Quiet), crypt hall, treasury, library, belfries in the twin towers, side chapel. Pieces by recipe from `rich_black_cathedral.KINDS`; chests per kind in `CHESTS`; 24 notes by wall and floor. `LANTERN_GAP` default.

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`) | 6.8 | 39.8 |
| furnishing / decor / containers per 1000 (benchmark) | 65.1 / 143.4 / 1.8 | 66.2 / 150.3 / 2.3 |
| lights per 1000 (benchmark) | 50.2 | 57.7 |
| bare share (benchmark) | 53.8% | 49.6% |
| `emptiness`: indoor, furnishing, kinds, containers, carriers, bare, rooms, score | 6393, 78.5, 22, 2.3, 70, 47.0%, 22, 80.1 | 6398, 79.7, 24, 3.0, 339, 38.0%, 22, 84.9 |
| `walk_check` | closed twin towers, library pocket | 22 / 22 rooms, 18 / 18 named, 0 containers lost |

Seen (client, natural world, seed 26012026, 26 cameras, `docs/gallery/struct-p3-cathedral-a.png`, `-b.png`): the nave with its red carpet and pews, the choir with its rose window and checkered floor, sacristy (a table with chairs, purple rug, notice signs), scriptorium (a long table, shelves, standing notices), baptistery (font and notices), ossuary room (a table of bones with notices), crypt and ossuary hall (a candle-lit chest, skull piles, dark and lit by hanging lanterns and candles), library (a desk and lectern, spruce floor), belfry (floor, signs, a bell stand), the facade from the front and the west side. **Defects seen:** the underground treasury showed a column of blue water inside the room (the same water as in the werewolf den, now solved, see "Water in the rooms"); the template has no water; `tools/spring_proof.py` did not remove it: re-photographed after the regeneration, gallery sheet `struct-p3-cathedral-b.png`); one camera ended inside a wall (dark frame, the camera, not the template); the interior stone-and-brick surfaces are flat and grey, the nave's side aisles are bare and carry the fewest props, which is what the 49.6% bare share and 39.8 carriers per 1000 say: this is still the weakest of the six interiors.

Not verified: the outer door and the way in from the porch (the walk test starts on the nave floor); the belfry towers by their new doorways in play; what puts water in the treasury.

## Fifteenth batch: story carriers to the target, one structure per commit (20/12/2026, branch wt/structures2)

Same owner direction as the fourteenth batch (carriers per 1000 indoor cells: Lost Castle 52, Moog 69, When Dungeons Arise 75). The benchmark is `python tools/structure_benchmark.py <id> src/main/resources/data/noctis/structure/dungeons/<id> --min-indoor 100`, run on the same folder before and after (it counts signs, lecterns, bookshelves and chiseled bookshelves; item frames, banners and named chests are not in that count, they are added for the eye). Commits in order: werewolf_den, gallows_fort, black_cathedral, then the rest of the list.

### Hrodulf's Den (werewolf_den), phase 4

The den's wealth is the pack's own record of itself. Nothing is for show but the Taken. What changed, by cavern:

- **moot:** a seat plaque at each of the twelve log benches (Marit eldest, Ingrun skald, Hild keeps the tally, Ulf has no vote, Fenja the quiet one), six vote stakes by the speaking post (frost 1: for nine, against three; war on the longhouse: Hrodulf no), a tag on each of the eight trophy skulls, three racks of rolled hides, two more lecterns (The Count of Howls, Hild; The Three Wars, Hrodulf), a named chest, message stones with item frames, six more notices.
- **whelping:** a name stake for each of nine pups (Aska first born, Bran bites boots, Hakon the smallest), the nursery rules (milk ledger, who bit Bran, count them in and out), three tokens at Liv's cairn (one flower a year, never two; Hrodulf lifts her cairn each spring, once), two lecterns (The Count of Teeth, Sigrid; The Story Each Night, Runa).
- **larder:** a tag on every hook, rack and cask ("Deer. Hung nine days.", "Elk. The good one. Ask Ingrun.", "Bear. Do not ask who."), the smoker labels (smoker three: do not open, Ingrun is in), The Tally of Meat, two named barrels (Cold Store, Ingrun's Salt).
- **moon pool:** a rune beside each of ten rune stones (the open door, the bitten hand, the wolf who turned back), eight offerings with names ("For Tove. Lost at the ford.", "For whoever is next."), The Pool's Last Answers (Oona) and What We Leave (Marit).
- **hoard (the Taken):** a plaque on every rack: Piotr Vane crossbow, Edda Wick iron axe, Josefa Quill silver shot lost at the pool; the kin's notices; What the Kin Ask; two named chests (Kept for Their Kin, Do Not Wear).
- **tunnels and vault:** twelve tunnel signs ("Two howls means turn back."), Hrodulf's own notes and a lectern (The Heap) in the vault.

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`, same command) | 18.5 | 58.6 |
| furnishing / decor / containers per 1000 (benchmark) | 36.7 / 143.8 / 4.5 | 44.1 / 140.2 / 4.3 |
| lights per 1000 (benchmark) | 73.6 | 72.8 |
| bare share (benchmark) | 33.7% | 30.8% |
| `emptiness`: furnishing, kinds, carriers, bare, score | 47.6, 18, 79, 20.3%, 85.2 | 54.9, 19, 256, 17.8%, 86.3 |
| `walk_check`: rooms reached, containers lost | 6 / 6, 1 of 38 (the moot chest in rock) | 6 / 6, 0 of 38 |

Seen (client, `docs/gallery/struct-p4-den-rooms-a.png`, `-b.png`, `-close-a.png`, `-close-b.png`): the signs, frames, racks, lecterns and chests read at arm's length and sit where the pack would put them; every cavern is flooded (the unexplained world water; another agent investigates), which hides floors in the wide views. Weak: the whelping cavern's beds are mostly under water in the photographs; the tunnel camera ended outside above the entry ramp.

Not verified: the named chests' title in the container screen (`components.minecraft:custom_name` with a translate component; the client log shows no error, nobody opened one); the stakes in play (they stand on cave floor, they do not block walking); the frames on the message stones survive a reload.

### Gallows Hill (gallows_fort), phase 4

The rooms stay as phase 3 built them (barracks, stores, silverworks, archive, chapel, muster hall, laboratory, watch room, cells, interrogation, four round towers and two gatehouses). This pass says more on their walls: `LORE.note_div = 8`, `note_cap = 30`, `placard_div = 20`, 24 new notices (`q_*` in `tools/rich_gallows_fort.py`: bunk 14, pay day, powder, stakes counted twice, scars shown to the quartermaster, the stove for the sick, the ledger closed at dusk, lime in the ditch, bread, silver shot counted when fired, ropes, prayers at dawn and dusk, nine vigil candles, the lectern book not to be borrowed, holy water blessed on Sundays, "Unwell? See Sister Veda. Not the cook.", keys on the watched hook, crying is not evidence, one bucket a prisoner, quills sharpened on Thursdays, dust the thousands first, originals burned, the map not to scale), and the tower floors take the profile's notices (a note per 10 cells, up to 8).

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (`structure_benchmark`, `--min-indoor 100`) | 39.4 | 72.1 |
| furnishing / decor / containers per 1000 (benchmark) | 81.8 / 202.3 / 12.9 | 80.6 / 202.3 / 13.4 |
| lights per 1000 (benchmark) | 82.9 | 82.2 |
| bare share (benchmark) | 29.0% | 27.3% |
| `emptiness`: furnishing, kinds, carriers, bare, score | 77.8, 38, 200, 25.9%, 94.8 | 76.6, 39, 345, 25.1%, 95.0 |
| `walk_check` | 40 / 40 rooms, 0 of 91 containers lost | 40 / 40, 28 / 28 named, 0 of 92 |

Seen (client, seed 26012026, fort at chunk -138,-193, 54 cameras, `docs/gallery/struct-p4-fort-a.png`, `-b.png`, `-c.png`): barracks with red runners, bunks, barrels and notices; the forge hall's sign and anvil stands; the laboratory's white runner, shelves and a standing placard ("The book on the lectern is not to be borrowed"); torture chamber with its red runner, hanging lanterns and standing placards ("Confess early. The line grows by noon."); tower notices ("Bunk 14: Pike. Snores. Do not wake.", "Duty roster on the left. Read it.", "Pay day is the first of the month. Not today."). **Weak:** the default cameras sit in a corner behind a prop in half the rooms (barracks, prison, chapel), three tower cameras ended outside the tower, the library and watch-room cameras ended outside the walls; the benchmark gain is signs, not new furniture, and notices repeat in the big rooms.

Also in this commit: the asylum's `furniture_wall` 8 to 0 (see CHANGELOG).

## Water in the rooms (20/12/2026, branch wt/water)

Owner report and a previous agent's unresolved finding: water sheets and waterfalls inside the werewolf den's caverns and a column of water in the black cathedral's treasury, in a natural world (seed 26012026), none of it in the templates. Labels: **proven** (experiment), **inferred**, **to test**.

**Root cause (proven).** `minecraft:jigsaw`, and `noctis:grounded` which reads the same fields, default to `liquid_settings: apply_waterlogging`. `StructureTemplate.placeInWorld` then reads the fluid of every world cell before it places a block there and, if the new block is waterloggable (stairs, slabs, walls, fences, chains, lanterns, candles, signs, chests, pots), waterlogs it from the old fluid and from neighbouring source cells. Below sea level the Overworld's aquifers flood the rock, and the den (placed 53 blocks below the surface) and the cathedral's crypts and treasury are carved into it. A waterlogged block is a source: after the first fluid tick it fills the air beside it, sheets on floors, columns where a chain or a dripstone hangs. Nothing in the templates changes, which is why template audits and a probe taken at generation time found nothing.

**Experiment.** A server-side probe (`PreviewWaterProbe`) loads a structure start, replays each piece's template with its rotation, and counts world water in cells the template writes as air. Control, seed 26012026, unchanged JSON: den 20 cells at generation, 1756 after a stop and start (93 sources, 1663 flowing), 72 waterlogged template blocks (cobbled deepslate walls 21, soul lanterns 16, candles 15, signs 9, stairs 5, pots, chains, a brazier); cathedral 7, then 447, with 31 waterlogged template blocks. First attempt (the key on the pool element, silently ignored): the numbers did not change. Second attempt (`liquid_settings` in the structure JSON): den 0 and 0 and no waterlogged template block, cathedral 0 and 0, in a fresh world, before and after a restart. The client cameras agree (gallery sheets).

**Not the cause (also tested).** Template air next to unwritten cells: 614 cells in the den (45 at the cavern tunnel mouths, the rest at the mouth, y 53 to 57) and 30718 in the cathedral (mostly open sky); with the fix none of them let water in, so they are a latent risk only. Vanilla springs (`spring_proof.py`) did not apply.

**Fix.** `tools/waterproof.py` writes `"liquid_settings": "ignore_waterlogging"` into 77 structure JSON files; `bjorn_longship`, `ferry_landing`, `drowned_abbey` and `sunken_cathedral` keep the default because they stand in rivers, swamps, marshes and the sea. The setting only stops the world's water being applied to the template's blocks; water the template writes (the den's moon pool, flooded rooms, waterlogged states in the NBT) is untouched. No template or pool file changed.

**Other structures with underground rooms** (the rich profiles): crimson_castle, gallows_fort, plague_asylum and witchfinder_spire had no water in their air but did carry waterlogged blocks from the world (asylum 45, colosseum 41); all are 0 now apart from what their NBT writes. blood_citadel stands in the Nether, which has no aquifers (not probed).

**Honest gaps.** The dry result is a server probe and two sets of client cameras, not play. The den's bounding box still counts about 52000 water blocks round the caves (the lake and aquifer it is cut into; 614 template air cells touch unwritten cells); sealing those with a stone shell is a possible further hardening and was not needed to make the rooms dry. A structure that already exists in an old world keeps its water. The dark region at the lower left of the den photographs is unloaded terrain around the structure in the capture scene, not a template fault.

### Black Cathedral (black_cathedral), phase 4

House Vesper's public church of Saint Vesper the Unlit, kept open so the pale can be seen to pray. Phase 3 gave it pews, a vestry, a scriptorium and a baptistery; the aisles and chapels stayed grey and open. This pass gives each chapel a saint, a litany on a lectern, tombs and booths, and labels the working rooms. Words: `tools/cathedral_tales.py`; placement: `tools/rich_black_cathedral.py` (`more`, `against`, `label`, `inlay`).

| room | now holds |
|---|---|
| seven side chapels | a dedication over the altar, a written litany on a lectern beside it, sarcophagi with inscriptions, confessional booths in the south ones, floor inlay |
| nave and choir | standing pew plaques every other row (fourteen families), stall labels (cantor, succentor, acolyte, "the tone-deaf") |
| scriptorium | five vestry desks and two penitent desks, each labelled with the copyist and the work, scroll racks |
| sacristy (two) | labelled vestment presses, candle racks, extra bookcases and wardrobes |
| baptistery | font entries ("Named: a girl. Her mother asked."), confessional booths, tombs, candle racks |
| ossuary room | labelled ossuary shelves (rows by who they kept), three tombs |
| crossing | four more tombs along the walls |

| measure | before | after |
|---|---|---|
| story carriers per 1000 indoor cells (benchmark) | 37.9 | 50.5 |
| furnishing / decor / containers per 1000 | 59.7 / 170.0 / 2.0 | 64.5 / 170.4 / 2.0 |
| lights per 1000, bare share | 56.0, 51.3% | 56.3, 51.1% |
| `emptiness`: furnishing, kinds, carriers, bare | not measured | 87.4, 25, 450, 37.4% |
| `walk_check` | OK | 22 / 22 rooms, 18 / 18 named, 0 of 28 containers lost |

Seen (client, seed 26012026, 40 cameras, `docs/gallery/struct-p4-cathedral-a.png`, `-b.png`, `-c.png`): the checker floor and inlay lattice read clearly; standing plaques on the pew ends ("Hymn 14. Quietly."), a litany lectern between two tombs under the stained windows, "Booth 1 / Brother Tomas / Tue and Thu", "Treasurer Vane. Counted it all, missed himself.", the scriptorium desks with names. No water seen inside any room in these captures. **Weak:** the vault above the furniture is still bare stone (the cause of the 51% bare share); several default cameras ended against a pier; the south chapels are still large for what stands in them; booths sit in rooms that are not churches' usual place for them.

### Eleven single-file structures, phase 4: the story pass

The singles (one `.nbt` each, furnished by `castle_dress.py`) carried almost no readable text: the benchmark gave 0.0 to 39.2 carriers per 1000 indoor cells. `tools/story_pass.py` is a generic pass over the finished template, driven by a `STORY` dict in `tools/rich_<id>.py` (notices wanted, books and their purposes, sign wood, spacing, seed) and the profile's `LORE` (English and Portuguese signs and books; `tools/story_lore.py` builds both from compact tables and wraps every line to the 90 pixel sign width).

How it places things:

1. It reads the template with `sgrid` and `structure_lint.Grid`, strips its own earlier notices (a sign or lectern whose block entity names `noctis.misc.<id>.`), and finds standing cells: passable air or carpet over a wall-grade floor (not grass, dirt, leaves), two cells of head room, a roof within three to nine cells, a wall block behind at the sign height and below it, and a passable, floored cell in front.
2. It keeps only cells the audit's reachability fill can reach from the ground (steps, stairs, ladders), so no notice hangs in a sealed hollow.
3. It picks the room's purpose from the furniture within a few cells (beds: sleep; bookcases, desks: study; altars, pews: holy; chests, barrels: store; weapon racks, armour stands: war; coffins, tombs: crypt; tables, kitchens: feast; else hall) and draws the next text of that purpose from a shuffled deck, skipping a text that already hangs within fourteen cells.
4. Spacing is `gap` cells apart. Lecterns (with `has_book` and a written book) go beside matching furniture, three per structure where the rooms allow.

| structure | carriers per 1000 before | after | notices / lecterns | bare before / after |
|---|---|---|---|---|
| vesper_manor | 39.2 | 55.5 | 45 / 3 | 29.9% / 26.5% |
| blood_cathedral | 12.1 | 54.4 | 126 / 3 | 33.9% / 28.0% |
| thorn_court | 28.8 | 56.7 | 160 / 3 | 32.5% / 26.1% |
| cinder_palace | 0.0 | 62.7 | 190 / 3 | 38.9% / 27.6% |
| vharn_citadel | 2.6 | 62.3 | 90 / 3 | 52.2% / 38.4% |
| penitent_monastery | 12.1 | 57.1 | 135 / 3 | 42.0% / 26.6% |
| dawn_chapel | 5.8 | 46.5 | 62 / 3 | 37.8% / 35.0% |
| dawn_bastion | 20.6 | 54.2 | 60 / 3 | 14.1% / 9.5% |
| seraph_gate | 7.7 | 55.3 | 85 / 2 | 6.5% / 5.8% |
| gunwarden_watchtower | 11.8 | 15.4 | 3 / 2 | 48.7% / 46.4% |
| sunken_cathedral | 0.0 | 22.4 | 2 / 2 | 73.1% / 73.1% |

Seen (client, flat world with the template placed by `NOCTIS_WALK_PLACE`, 15 to 18 cameras each, `docs/gallery/struct-p4-singles-<id>.png`): signs read at one to two cells ("Wipe the rim. Always the rim.", "Armour is oiled, not inherited.", "Light is a duty, not a gift.", "Hats to the steward. Manes too."), lectern books are open and visible, notices sit on plain wall between furniture. Weak spots: several cameras look at a lectern or sign from inside a corner or a pillar, the dawn_chapel has two notices a cell apart on one pier, the manor's first camera sits inside a wall, and the sunken_cathedral photographs show a drowned, dark vault with only two reachable notices (it is meant to be underwater; the world-water issue is another agent's task and was not touched). gunwarden_watchtower and sunken_cathedral remain under 50 carriers: the first has four wall cells with a free floor in front, the second has no walls to hang on. Not fixed here, all pre-existing: the `unreach_floor` clumps (upper storeys and hollows with no stair), the penitent bookcase facing into a blackstone block (`furniture_wall` 1), and the two shut chests in the dawn_bastion.

## Sixteenth batch: structures phase 5, commit A (20/12/2026): walkable floors

Phase 4 gave the singles words; phase 5 makes sure a visitor can reach them. The audit's `unreach_floor` is a lost clump of at least four standing cells in a roofed (indoor) area that the flood fill from the open ground cannot reach (steps of one block need a stair, slab or head room; ladders climb). Before: blood_cathedral 36, thorn_court 31, cinder_palace 24, vharn_citadel 15, penitent_monastery 13, ivory_keep 7, ember_bastion 7, ashen_warren 5, dawn_chapel 4, seraph_gate 2, gunwarden_watchtower 2 and 1 to 3 in six more. After: 0 everywhere, 0 `unreach_chest` everywhere except void_observatory (a chest on a sky pillar).

`tools/connect_floors.py` is the generic way-in pass. For a lost clump it ranks candidate edits by cost (door 1 + wall thickness, stair flight 10 + 3 per step, ladder 25 + height) and tries the cheapest ten, each time rebuilding the template in memory, flooding again and requiring that the clump became reachable. Ways in: arch doors through up to four blocks of wall, straight stair flights of one to nine steps over a filled wedge (head room and a hole in the floor above are cut, open sides get fences), and ladders for tower shafts. Everything uses the structure's own stair, fill and fence blocks. Corbels (top-half stairs round a 3x3 pier plate) replace plates nobody could stand on, so the audit stops counting them and no prop sits on them. The pass runs inside `castle_dress.dress` so a regenerated structure keeps its connectors.

What is honest about it: most of the large counts were towers and upper floors (blood_cathedral, cinder_palace, vharn_citadel: ladders and flights, 30 to 70 ladder blocks each), and thorn_court's 31 were exterior ledges, now classified as `rib_floor` (roof ledges with open sky, stair trims) after the audit gained that rule; they are decorative. A 26-block ladder up one nave pier of dawn_chapel is a real route but a poor one, and flights are solid wedges up to 63 cells. No client capture of the new routes exists yet.

## Sixteenth batch, part 2: structures phase 5, commit B (20/12/2026): the twelve without a voice

ember_bastion, lilin_spire, frost_longhouse, winter_lodge, winter_moot, lantern_hospice, vigil_chapel, ashen_warren, thornhide_grove, nightblade_hideout and bloodmaw_camp had no `rich_<id>.py`, and ivory_keep had no story text either; their carriers per 1000 indoor cells were 0.0 to 15.5 (ivory_keep 72.4 through its bookshelves). Each now has a table in `tools/lore_phase5.py` (notices by purpose: hall, study, holy, war, sleep, store, feast, crypt; books with a page in English and Portuguese) and the pass hangs them: 36 to 110 notices in the large halls, 10 to 40 in the small ones. Results are in the CHANGELOG table: 11 of 12 reach 50 or more (thornhide_grove 42.8).

Where the pass changed. A notice needs a wall behind it, and open camps have none: tents (wool, tent roofs on poles), a grove (logs and leaves), a chapel with a stair roof. The pass now treats stairs, slabs, tent roofs and leaves as a roof, wool, slate and ice as wall blocks, and (`posts=True`) stands a sign on a full block beside a pole, fence, log or wall, facing the open side. Standing signs are carriers like wall signs and obey the support rules (full floor block, two cells of air above). The six structures that got ways in during commit A were re-passed to use the new cells (blood_cathedral 54.4 to 69.7, dawn_chapel 46.5 to 52.5, seraph_gate 55.3 to 63.6).

## Sixteenth batch, part 3: structures phase 5, commit C (20/12/2026): the tower and the drowned church

gunwarden_watchtower: three storeys of 121 cells, one empty, one with a single table. The three rooms are furnished through `single_zones.ZONES` (the recipes `war_room`, `feast_hall`, `barracks` over the storey's 9 x 9 floor) and the notices follow. sunken_cathedral: the one dry place of a drowned nave is the sanctuary; it is now really dry (sealed shell, crimson door) and holds the altar, the throne set in its north wall, a bone pile, a lantern and two lecterns (the three chests of the template stand elsewhere). Under the blood the notices hang on walls and pew ends at floor level (y 2 to 4). The pass's three new options (`flooded`, `ymax`, `book_boxes`) are documented in `docs/TOOLS.md`.

## Sixteenth batch, part 4: structures phase 5, commit D (20/12/2026): cameras and sheets

The sheets of phase 4 were 2 to 3 MB each and several cameras stood in corners or inside walls. Cameras are now chosen against the template and the sheets are compressed (see the CHANGELOG for what the eight new sheets show and what they do not: the drowned nave of sunken_cathedral is too dark to read, frost_longhouse is dim). Gallery: `docs/gallery/struct-p5-<id>.png` and `struct-p5-sunken-vestry.png`.


## Seventeenth batch: structures phase 6 (20/12/2026, branch wt/structures2)

### Part A: lore reconciled and signs that do not repeat

Owner direction: "honest eye on captures is the bar". Phases 4 and 5 gave the single-file buildings words, but (1) the words introduced people and rules that docs/LORE.md did not carry, and (2) a big building hung the same few notices three or four times (ember_bastion: 110 notices from 36 texts; vharn_citadel: 90 from 11; the pool of a room was a shuffled deck of its purpose, and most cells have no furniture nearby, so the purpose was `hall` and the deck only 3 to 10 texts).

**Lore.** `docs/LORE.md` section 13 lists every invented name (Quartermaster Gunnar Ash, Sergeant Tove, Skald Ingrun, Marit the Eldest, Steward Ilse Marrow, Keeper Ulla, Sister Maud, Brother Tobias, Scout Brenna, Penitent Edrin and the cathedral, court and bastion voices), rule (the Lodge Rule, the rules of the moot, hospice cot 4, the vigil's nine candles, the Bloodmaw scout's tally) and place (the Red Abbey, Saint Vesper the Unlit, the Quiet Rule which is already canon as the vampire chain) with where it is read and what canon it leans on. The one structural rule it adds: the Elders of Gehena sleep, and their houses speak of them in the present tense because saying "asleep" is forbidden. Seven contradictions were edited in `tools/lore_phase5.py` and `tools/rich_vharn_citadel.py` and the structures regenerated. Status: **implemented in text, canon-proposed, to confirm with the owner.**

**Repetition.** `tools/lore_phase6*.py` hold 889 more bilingual notices in the voice of each building (the Host's debts, the Court's courtesies, the cup, the Gate's count, the grove's graves, the Abbey's tithe, the asylum's regimen); `story_lore.build` merges them; `story_pass.py` draws the least used text of the room's pool; `tools/sign_variety.py` does the same in place for the dungeon-engine buildings. Numbers are in the CHANGELOG table: for example vharn_citadel 11 to 63 distinct texts among 90 signs (most repeated 16 times to 2), cinder_palace 26 to 114 among 190, thornhide_grove 5 to 33 among 39. Carriers per 1000 indoor cells are unchanged (the number of notices is the same), except vesper_manor 45 to 60 notices.

Seen: not yet photographed in this part. Not verified: the texts in a client in either language; the wrap of each sign in game (checked by the sign-width function only).

## Eighteenth batch: structures phase 6 / Part B (20/12/2026)

| structure | before | after | what changed |
|---|---|---|---|
| thornhide_grove | 42.8 carriers per 1000 indoor cells | 62.4 | `tools/thornhide_library.py`: nine two-high bookshelf stacks against the bole wall; `story_pass.py organic=True` lets the notices hang on the moss and bark wall inside the trunk (41 notices, 1 lectern, 18 shelves) |
| gunwarden_watchtower | 34.5 | 45.5 (goal 50 missed) | `tools/gunwarden_hut.py` roofs the yard shed into a room; three new lectern books; `shelves=18` with a window-connectivity test (7 stacks fit); 17 notices, 5 lecterns |
| void_observatory | `unreach_chest` | 0 findings | `tools/void_balcony.py`: ladder from the spiral stair's last step to the dome floor, a two-high door, a 5 x 3 balcony with a wall rail, the chest moved one cell east |

Why gunwarden stays under 50: 19 of its 61 wall cells are reachable; the rest sit in the upper floors and on roof ribs that the audit reports as ribs (no way up). Padding with outdoor posts would raise the number and say nothing about the building, so it was not done. A way to the second floor would be the next step.

`story_pass.py` options added: `organic=True` (moss, grass and dirt floors count where the cell is enclosed) and `shelves=N` (two-high bookshelf stacks placed on free wall cells only where the surrounding walkable cells stay connected; cells recorded in `tools/story_shelves.json` so a rerun removes them first).

## Nineteenth batch: structures phase 6 / Part C (20/12/2026): natural worldgen, drowned nave, benchmark

**Natural worldgen of 22 structures on two seeds (observed, preview scene `castlewalk`, `-PnoctisNatural -PnoctisNormal`, seeds 26012026 and 777, `NOCTIS_SCAN_R=500`).** Each cell is seed 26012026 / seed 777. Buried = explicit air cells of the template that are solid in the world (of `air` cells); chests = chests reached by walking from the terrain four cells outside the footprint (doors, gates, ladders, steps of one block, drops of three) over chests in the footprint; barrels are left out.

| structure (dimension) | placed | buried air cells | flooded | chests reached by walking |
|---|---|---|---|---|
| ember_bastion (Overworld) | yes / yes | 3 / 3 (of 51,763) | 0 | 5 of 5 / 5 of 5 |
| frost_longhouse | yes / yes | 6 / 5 (birch logs of a tree) | 0 | 3 of 3 / 3 of 3 |
| gunwarden_watchtower | yes / yes | 0 / 0 | 0 | 2 of 2 / 2 of 2 |
| dawn_chapel | yes / yes | 0 / 0 | 0 | 3 of 3 / 3 of 3 |
| lilin_spire | yes / yes | 0 / 0 | 0 | 1 of 1 / 1 of 1 |
| nightblade_hideout | yes / yes | 66 / 0 | 0 | 2 of 2 / 2 of 2 |
| bloodmaw_camp | yes / yes | 0 / 8 | 0 | 2 of 3 / 2 of 3 |
| penitent_monastery | yes / yes | 0 / 0 | 0 | 6 of 7 / 6 of 7 |
| lantern_hospice, winter_moot, winter_lodge | yes / yes | 0 / 0 | 0 | no chests (barrels reached) |
| vesper_manor | yes / yes | 241 / 225 (dark oak and mushroom trees in the interior, 0.5%) | 0 | 4 of 4 / 4 of 4 |
| dawn_bastion | yes / yes | 0 / 0 | 0 | 20 of 20 / 20 of 20 |
| thorn_court (Gehena) | yes / yes | 0 / 0 | 0 | **10 of 22** / 21 of 22 |
| ivory_keep | yes / yes | 219 / 219 (foundation fill under raised floors by `Grounded`, intended) | 0 | 6 of 6 / 6 of 6 |
| cinder_palace | yes / yes | 0 / 0 | 0 | 4 of 4 / 4 of 4 |
| seraph_gate | yes / yes | 0 / 0 | 0 | **2 of 4** / **2 of 4** |
| sunken_cathedral | yes / yes | 0 / 0 | the nave is blood by design | not measurable (underwater) |
| thornhide_grove (Limiar) | yes / yes | 0 / 0 | 0 | 1 of 1 / 1 of 1 |
| ashen_warren (Limiar) | yes / yes | 0 / 0 | 0 | 6 of 6 / 6 of 6 |
| vharn_citadel (Nether) | yes / yes | 0 / 0 | 0 | not measurable (ceiling-height ground) |
| void_observatory (End) | yes / yes | 0 / 0 | 0 | 0 of 2: a floating island, reached only by flight (design) |

What the run says: every structure was found, placed and had its chunks generated without a generation error; `Grounded` refused some candidate sites for the right reasons (`cut`, `wet`, `fill`) and accepted others. No structure was flooded (apart from the drowned nave) and none was buried beyond a few dozen cells of tree intrusion; the ivory_keep figure is the foundation fill. The weak points are the entrances on steep ground (thorn_court on seed 26012026: 46 to 129 blocks of relief round the footprint, none of its ground-floor chests reached) and the same chests of seraph_gate, penitent_monastery and bloodmaw_camp on both seeds. A flat-ground model of the same walk reaches those chests, so it is either a gap of the walk (custom blocks, odd steps) or a step in the template; it was not resolved and nothing was changed for it. **Not seen:** no photograph of any of these natural placements (the probe prints numbers); the walk is an approximation (it knows doors, gates, trapdoors, ladders, stairs and slabs by tag and by name, not every custom block).

**Sunken Cathedral.** Dry vestry: 0 fluid cells in the vestry box at every probe over 8,568 server ticks in a flat world while the nave held 16,594 (the door shut). Readable captures: see `docs/gallery/struct-p6-sunken-readable.png` and the CHANGELOG; under the blood a camera sees fog, drained the notices read.

**Benchmark.** Table in `docs/STRUCTURE_BENCHMARK.md`, section "After phase 6": large buildings 62.2 story carriers per 1000 indoor cells (phase 5 end 61.2), When Dungeons Arise 75.4, Moog's Voyager Structures 61.9; furnishing 355.9 against 128.9 at most for the foreign sets.

## Twentieth batch: structures phase 7 / Part A (20/12/2026): books instead of signs

Owner feedback: signs for lore are clutter, use books. Phases 4 to 6 put 100 to 190 notice signs in each large building. This batch moves the lore to lecterns for the 23 single-file structures and leaves signs as labels. **Implemented and measured** (`python tools/book_census.py`; before = commit 4ddc9681, after = this commit):

| structure | signs before | signs after | volume lecterns | authored lecterns | bookshelves + chiseled |
|---|---|---|---|---|---|
| cinder_palace | 190 | 18 | 9 | 2 | 0 |
| blood_cathedral | 167 | 18 | 9 | 3 | 0 |
| thorn_court | 160 | 18 | 8 | 3 | 0 |
| penitent_monastery | 135 | 18 | 8 | 4 | 0 |
| ember_bastion | 110 | 14 | 6 | 2 | 0 |
| seraph_gate | 100 | 11 | 6 | 2 | 0 |
| ashen_warren | 99 | 11 | 7 | 1 | 0 |
| vharn_citadel | 90 | 10 | 8 | 2 | 0 |
| frost_longhouse | 86 | 10 | 6 | 2 | 0 |
| dawn_chapel | 71 | 10 | 5 | 3 | 0 |
| sunken_cathedral | 70 | 4 | 5 | 4 | 0 |
| vesper_manor | 60 | 16 | 4 | 5 | 8 + 18 |
| dawn_bastion | 60 | 11 | 3 | 3 | 0 |
| thornhide_grove | 41 | 6 | 4 | 1 | 18 |
| nightblade_hideout | 40 | 4 | 3 | 2 | 0 |
| ivory_keep | 36 | 9 | 2 | 4 | 3 + 8 |
| lilin_spire | 26 | 3 | 3 | 2 | 0 + 1 |
| bloodmaw_camp | 22 | 3 | 3 | 0 | 0 |
| gunwarden_watchtower | 17 | 6 | 3 | 3 | 16 + 2 |
| winter_lodge | 14 | 3 | 1 | 1 | 0 |
| lantern_hospice | 13 | 3 | 2 | 0 | 0 |
| winter_moot | 13 | 3 | 1 | 1 | 0 |
| vigil_chapel | 10 | 3 | 1 | 0 | 0 |

How it works (details in `tools/book_pass.py` and `tools/book_lore.py`): the notice pools of a profile (`lore.notes`, the phase 5 and 6 tables) are grouped by purpose into volumes; the labels are the shortest notices of each purpose; the pass removes every other sign, rewrites an existing sign of the right purpose into each missing label, and places one lectern per volume at the free wall cell nearest to where that purpose's notices hung. The text of a page is the paired sign text (English and pt_br were already checked), so no new translation exists except the titles, the title-page line and the author line (`THEME`, `GROUP` and `AUTHOR` tables in `book_lore.py`). Author of a volume: the author of the profile's own book of the same purpose, else its first book (ranks stay English in the Portuguese "Registrado por" line, as in the authored books).

**Seen** in a client (flat world): eight books read on screen, `docs/gallery/struct-p7-books-1.png`. **Not seen:** any pt_br page, the lectern rooms (the room-level cameras found no free view), natural placement.

**Part B (same day): the dungeon-engine buildings.** Per placement (base tiles plus the start file), signs before and after and volume lecterns: plague_asylum 778 to 16 and 9, blood_citadel 321 to 9 and 11, black_cathedral 368 to 7 and 19, crimson_castle 464 to 23 and 9, gallows_fort 276 to 17 and 8, werewolf_den 222 to 9 and 18. Lecterns only inside a recorded room; one `--dry` run shows what a pass would do. `tools/book_pass.py <id> --hints` drops the "cold draught" sign among bookcases (functional signs stay). The numbers of all 29 buildings are in `docs/STRUCTURE_BENCHMARK.md` (phase 7). The generators now emit 0 to 3 notices per room (`Lore.note_div` 80), so the pass reduces what a regeneration produces. **Not seen:** a lectern room of any dungeon-engine building in a client; Portuguese pages.


## Twenty-first batch: structures phase 8, do the furnishings make sense? (20/12/2026)

Owner question: are the decorations and furniture in the structures a pile of random props? The coherence audit (scratch report of 20/12/2026) said: mostly no, but there were rooms that were. This batch fixes them where the generator owns them and adds a lint so they cannot come back. **Implemented and measured** (`python tools/coherence_lint.py`, 71 structures outside the settlements; before = the committed templates of this branch's parent, after = this commit, both read with the same lint):

| structure | bed open | mount air | faces wall | rack open | chair orphan | loose box | scattered | single piece | kind mismatch |
|---|---|---|---|---|---|---|---|---|---|
| plague_asylum | 46 to 0 | 0 | 3 to 0 | 0 | 2 to 0 | 14 to 0 | 109 to 16 | 1 to 0 | 0 to 2 |
| vesper_city | 0 | 0 | 0 | 0 | 14 to 8 | 8 to 0 | 17 to 11 | 0 | 0 |
| gunwarden_watchtower | 6 to 2 | 2 to 0 | 3 to 0 | 4 to 0 | 0 | 3 to 0 | 6 to 4 | 0 | 0 |
| bjornheim_mead_hall | 0 | 0 | 0 | 10 to 0 | 0 | 7 to 0 | 15 to 13 | 0 | 0 |
| basalt_prison | 9 to 0 | 0 | 0 | 0 | 0 | 7 to 0 | 10 to 8 | 0 | 0 |
| gallows_fort | 0 to 1 | 0 | 2 to 0 | 0 | 0 | 14 to 0 | 18 to 3 | 1 | 0 |
| thorn_court | 0 | 0 | 6 to 0 | 0 | 8 | 0 | 14 | 0 | 0 |
| crimson_castle | 0 | 0 | 1 to 0 | 0 | 4 to 0 | 9 to 0 | 25 to 11 | 6 to 2 | 1 |
| silver_mine | 0 | 0 | 0 | 0 | 0 | 13 to 0 | 12 to 7 | 0 | 0 |
| vesper_manor | 1 to 0 | 5 to 0 | 1 to 0 | 0 | 3 to 0 | 0 | 6 to 4 | 0 | 0 |
| fang_hold | 0 | 0 | 0 | 0 | 4 | 5 to 0 | 13 to 8 | 0 | 0 |
| bloodmaw_camp | 3 to 0 | 1 to 0 | 0 | 4 to 0 | 0 | 0 | 7 to 3 | 0 | 0 |
| werewolf_den | 1 to 0 | 2 to 0 | 1 to 0 | 1 to 0 | 0 | 3 to 0 | 3 to 2 | 0 | 0 |
| nightblade_hideout | 1 | 1 to 0 | 0 | 1 to 0 | 4 to 2 | 0 | 1 to 0 | 0 | 0 |
| blood_citadel | 0 | 0 | 0 | 0 | 0 | 7 to 0 | 9 to 1 | 0 | 0 |
| ember_bastion | 2 to 0 | 0 | 2 to 0 | 0 | 2 to 0 | 0 | 4 to 3 | 0 | 0 |
| frost_longhouse | 0 | 2 to 0 | 0 | 4 to 0 | 0 | 0 | 6 | 0 | 0 |
| hunter_village | 0 | 0 | 0 | 0 | 2 | 4 to 0 | 7 to 3 | 0 | 0 |
| penitent_monastery | 0 | 0 | 5 to 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| cinder_palace | 0 | 0 | 1 to 0 | 0 | 0 | 4 to 3 | 0 | 0 | 0 |
| ivory_keep | 0 | 0 | 2 to 0 | 0 | 0 | 2 to 0 | 5 to 4 | 0 | 0 |
| lilin_spire | 0 | 0 | 4 to 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sunken_cathedral | 0 | 4 to 0 | 0 | 0 | 0 | 0 | 6 | 0 | 0 |
| vharn_citadel | 0 | 2 to 0 | 1 to 0 | 0 | 1 | 0 | 5 | 0 | 0 |
| witchfinder_spire | 3 to 2 | 0 | 0 | 0 | 1 to 0 | 0 | 2 to 1 | 0 | 0 |
| hunters_last_stand | 0 | 2 to 0 | 1 to 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pack_camp | 3 to 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| seraph_gate | 1 to 0 | 0 | 2 to 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| thornhide_grove | 0 | 0 | 3 to 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| winter_moot | 0 | 3 to 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| bone_colosseum | 0 | 0 | 0 | 0 | 1 to 0 | 2 to 0 | 5 to 2 | 0 | 0 |
| flesh_labyrinth | 0 | 0 | 0 | 0 | 0 | 3 to 0 | 4 to 1 | 0 | 0 |
| ashen_warren | 0 | 0 | 0 | 0 | 0 | 2 to 0 | 4 to 2 | 0 | 0 |
| draugr_barrow | 0 | 0 | 0 | 2 to 0 | 0 | 0 | 0 | 0 | 0 |
| witchfinder_pyre | 0 | 1 to 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| wolf_den | 2 to 0 | 0 | 0 | 0 | 0 | 0 | 2 to 0 | 0 | 0 |
| glacial_catacombs | 0 | 0 | 0 | 0 | 2 to 0 | 0 | 5 to 3 | 0 | 0 |
| blood_cathedral | 1 to 0 | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 0 | 0 |
| blood_font | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| blood_ossuary | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| capela | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| circulo | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| moon_circle | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| moon_shrine | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| vampire_graveyard | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 3 | 0 | 0 |
| vesper_blood_shrine | 0 | 1 to 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| vigil_chapel | 0 | 0 | 0 | 0 | 0 | 1 to 0 | 1 to 0 | 0 | 0 |
| void_observatory | 0 | 0 | 1 to 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| black_cathedral | 0 | 1 to 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 |
| sunken_catacombs | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 2 | 3 to 0 |
| **all 71 structures** | **79 to 6** | **27 to 0** | **39 to 0** | **26 to 0** | **49 to 26** | **116 to 3** | **380 to 192** | **13 to 8** | **4 to 3** |

Columns: `bed open` a bed with nothing beside it, `mount air` a wall sign or banner on air, `faces wall` a lectern or chair looking into a wall, `rack open` a wall rack with air behind it, `chair orphan` a chair looking at bare floor with no table within three cells, `loose box` a chest or barrel touching nothing, `scattered` a functional piece with no wall beside it and no other piece within two cells, `single piece` a recorded room of 30 cells or more with at most one functional piece, `kind mismatch` a recorded room whose declared kind has no anchor piece while another function does. The first four are hard defects (`tools/coherence_baseline.json`, `tools/check.py` fails if one rises). Signs 288 to 285 and lecterns with a book 290 to 290 (no volume was lost: a lectern is turned or moved, never removed). The lint was also corrected against the audit: the frost drying and pelt racks are free-standing frames and the wine rack is a full cube (they were counted as wall racks), and a flooded hall has no walls of blood or water (sunken_cathedral lecterns).

**What changed in the generators** (the rule: a room is laid out by what it is for, not scattered):

- `tools/castle_kit.py`: `islands()` is no longer a staggered lattice of random groups. It dispatches by kind: `bed_rows` (beds along the long walls, heads to the wall, a trunk at the foot, a bedside hutch in every second gap, one more head-to-head strip down the middle in a wide hall, a lane cell as every bed's access), `seat_rows` (tables and desks in an aligned grid with the chairs facing them), `stack_rows` (library stacks), `centre_line` (slabs, dummies, stakes down the middle with flank pieces), `wall_line` (benches, crates, barrels, anvils, cauldrons, statues, cages in an even rhythm against the walls, facing the room) and, for a yard open to the sky, `_open_rows`/`_run` (a row of three settles facing one way, a run of barrels, an anvil with its quenching cauldron). `scatter()` and `layers()` take `function=`: the floor litter comes from `FUNC_LAYERS[function]` (flower pots, decorated pots and brass candlesticks only in a bedchamber, cobwebs only where the room is abandoned), the item frames from `FUNC_FRAMES[function]` (maps and compasses in a war room, tools in a forge, food in a kitchen, nothing for an unknown function: no more milk bucket on a wall).
- `tools/rooms.py`: `barracks()` is driven by `BARRACKS[dungeon]`: beds in rows with trunks, the mess (tables with chairs facing them) at ONE short end only, the dungeon's own props on the opposite short wall, an optional line of dummies or candles down the middle. Bone colosseum, both catacombs, witchfinder spire, drowned abbey, silver mine and gallows fort have their own entry. The old hall of 16 to 18 beds, 16 tables and 32 chairs in one room is gone. `bed_pair(side=)` lets the bed be entered from the lane when a trunk stands at its foot (the first run put the trunk on the access cell and the flood fill removed every bed).
- `tools/rich_plague_asylum.py`: every role has a function and a kind (`FUNCTION`, `KIND`), the wards are bedroll rows, the surgery has slabs down the middle with cauldrons, no weapon racks or anvils in a hospital. `tools/castle_maren.py`: the cell hall is cages and benches only. `tools/rich_werewolf_den.py`: frames hold what the cave is for (the hoard keeps swords, shields, compasses, clocks; the larder keeps meat), the hoard vault is trunks, hutches, weapon racks and armour stands, no pelt racks or ribcage among them. `tools/rich_gallows_fort.py`: the laboratory has jars and a shelf, no flower pots. `tools/dungeon_ring.py`: the cells of the basalt prison are not clones any more (five variants, a pallet, a long-dead prisoner, an empty cell with its bucket). `tools/dungeons.py`: the six floating soul lanterns of the basalt prison stand on the rail or the floor; the sunken catacombs no longer offer a kitchen made of ossuary shelves or a library of sarcophagi.
- `tools/coherence_fix.py` (new, runs after `book_pass.py` in `tools/regen_structure.sh`, idempotent): on the stitched structure it turns a lectern or chair to a side where it works, slides a wall rack that stands one or two cells off its wall back to it, takes away a banner or sign on nothing and a rack with no back, moves a lectern that is buried in rock or walled in to the nearest wall cell of its floor (the book travels with it), moves a loose chest or barrel to the nearest wall (with the lantern that stood on it), puts a bedside table by a bed that touches nothing and a small tea table in front of a chair that faces bare floor. The tables are taken back for a structure if the audit's flood fill finds a room cut off afterwards (thorn_court needed that). The single-file buildings and the three towns it touched (vesper_city, hunter_village, fang_hold) were repaired in place, not regenerated; run `python tools/coherence_fix.py <id>` after `castle_dress.py` or `story_pass.py` for them.

**Seen** (client, flat world, temporary stitched copies of the buildings placed side by side by `tools/stitch_template.py`, cameras from `tools/room_cams.py`, before on the left and after on the right in every sheet): `docs/gallery/struct-coh-asylum-ward.png`, `struct-coh-asylum-torture.png`, `struct-coh-castle-cell-hall.png`, `struct-coh-colosseum-barracks.png`, `struct-coh-werewolf-hoard.png`.

- Plague asylum ward: clearly better. Before, beds stood at every angle with barrels and armchairs between them; after, two rows of beds head to the wall with a trunk at each foot and a clear lane in the middle.
- Bone colosseum barracks: better. Rows of beds with trunks, the refectory table block at the far end, a line of training dummies down the middle. Weak: the hall is 25 cells wide and the middle is a very large empty floor.
- Plague asylum torture chamber and crimson castle cell hall: calmer but **emptier**. The cauldrons, cages and racks now stand along the walls in a rhythm and the aisle is clear, but a person standing in the middle sees a big bare floor and the pieces far away. This is the weakest result of the batch: these two rooms need work stations in the middle (a rack with its brazier and a table, a cage block) instead of nothing.
- Werewolf hoard vault: slightly better (trunks and racks, no ribcage). The hoard cave keeps its ring of skull piles, ribcages and braziers, which reads as a trophy heap and was not changed much; the frames and lore are the same.

**Not done or not verified:** the vesper_castle bastion with four identical 18-bed rooms (a settlement piece, its generator was not found in this batch); the ember_bastion and thorn_court lone armchairs now have a small table but no lectern or shelf (26 chair orphans remain, 8 in thorn_court and 8 in vesper_city); `scattered` is 192 (from 380) and is only a report; the plague asylum log still lists two rooms whose declared kind (torture chamber, prison block) differs from what the profile put in them (`kind mismatch` 2: a bathhouse and a pharmacy; the profile sets the zone kind but the log keeps the generator slot too); the 6 beds that touch nothing (gunwarden, witchfinder spire, nightblade, gallows fort) found no free cell for a bedside table; the grindstones of the astral observatory are the lens-grinding benches of the generator, not random props (the audit flagged them); the 4 tile variants under `v/` of each dungeon were not linted (the lint reads the base tiles); no natural-world capture and no pt_br text was touched. The audit total stays at 14 findings (the same as the parent commit; the documented ceiling of 10 was already exceeded there by sovereign_dais, blood_font and blood_ossuary, which this batch did not touch).
## Twenty-first batch: structures phase 7 / Part C (20/12/2026): authored books, loot books, shelf books

Part A and B moved the notices onto lecterns as bullet lists. This batch writes the books. 246 volumes (1,445 pages) in 29 buildings, each with an in-world title and author in English and Portuguese, 3 to 8 pages, one voice per author (ledger, rota, diary, steward's accounts, sermon, unsent letter, field notes, inquisitor's record, architect's survey). Each points at something the player can see in that building (a labelled door, the cot-4 lantern, the stone by the door, the shelf of 3,008 ledgers) and at other buildings (the tithe cart on the Vharn road, the Hollow Seraph's wax pen, the Small Den that a wolf changes the blanket of each new moon). The text sources are `tools/book_texts/<id>.txt`; the lore frame is docs/LORE.md sections 5 and 13.

| structure | volumes / pages | structure | volumes / pages |
|---|---|---|---|
| ashen_warren | 10 / 56 | penitent_monastery | 9 / 54 |
| black_cathedral | 19 / 116 | plague_asylum | 9 / 48 |
| blood_cathedral | 11 / 57 | seraph_gate | 8 / 48 |
| blood_citadel | 13 / 77 | sunken_cathedral | 6 / 33 |
| bloodmaw_camp | 4 / 23 | thorn_court | 12 / 77 |
| cinder_palace | 16 / 82 | thornhide_grove | 5 / 32 |
| crimson_castle | 11 / 57 | vesper_manor | 7 / 42 |
| dawn_bastion | 6 / 37 | vharn_citadel | 12 / 69 |
| dawn_chapel | 8 / 53 | vigil_chapel | 2 / 14 |
| ember_bastion | 6 / 32 | werewolf_den | 24 / 134 |
| frost_longhouse | 11 / 54 | winter_lodge | 1 / 6 |
| gallows_fort | 10 / 74 | winter_moot | 1 / 6 |
| gunwarden_watchtower | 6 / 41 | lantern_hospice | 3 / 22 |
| ivory_keep | 6 / 36 | lilin_spire | 5 / 28 |
| nightblade_hideout | 5 / 37 | | |

- **Threads that run across buildings (implemented):** Dagan's unbroken door and the familiar scent on the latch (ashen_warren, unresolved on purpose); Aldric's 3,008 with one wrong entry in another ink (dawn_chapel, gallows_fort); Maren, nine, and the letters nobody sends (vesper_manor, ivory_keep); the heel of bread on the cellar step for the last of Rada's blood (ivory_keep); Naamah's one sentence missing its verb (thorn_court); Quell's name as a nine-letter gap in an index (penitent_monastery). The Elders are never "asleep" in a book; the Courts speak of them in the present tense.
- **The props and the book now agree (implemented):** a lectern still stands where a notice hung, so the room's book is about that room. Chests of studies, treasuries, vaults and libraries now also hold a copy of one of the building's volumes (below), and the chiseled bookshelves are no longer empty.
- **Loot books and shelf books (implemented):** 57 wrapper loot tables under `data/noctis/loot_table/chests/books/<id>/`; 107 chiseled bookshelves filled. Details in CHANGELOG.md. Nothing was added to any NBT except the `LootTable` of 123 chests and the contents of the shelves; no block or furniture moved.
- **Weak:** see the CHANGELOG list (the nine weakest volumes by the authors' own count) and the airy pages: 7% of content pages are 7 or 8 lines of 14.

## Twenty-second batch: structures phase 9, work stations, de-cloned rooms, orphans (20/12/2026)

Resumed from two unbuilt WIP commits (783c1a32, 9776fb10). The 84 structure_set edits and 7 deletions of the first WIP were already reverted by the second, so the net change against main is tools plus regenerated NBT, no worldgen set changes. Labels: **implemented** (code and NBT regenerated, lints and build pass), **observed** (client capture or probe, one run), **inferred**, **to test**.

**Implemented**

- **Work stations (`tools/stations.py`).** Composed groups (jailer desk with cage block, interrogation table with irons, rack with basin and bench, dissection table, drill line, whetstone, rack row back to back with armour stands at the ends, arming bench, fire pit) are laid on an aligned lattice, each group whole or not at all; `Zone.finish()` undoes a group that cuts a route. Free-standing wall racks are avoided (they read as `rack_open`): racks stand back to back. Used by the plague_asylum treatment and restraint rooms, the crimson_castle cell_hall (`Kit.stations`, `station:<name>` kinds) and the bone_colosseum barracks (`rooms.BARRACKS`).
- **vesper_castle bastion de-cloned.** The four 18-bed rooms now differ by function (`furnish_civic.barracks_role`: guard, mess, officers, armoury, infirmary, stores, recruits; `towns.barracks(..., roles=...)`).
- **Werewolf hoard cave.** `rich_werewolf_den.hoard()` rewritten: weapon, rifle and ammunition racks against the north wall, armour stands and pikes south, pelt racks east, stacked trunks west, a counting table with two lecterns. No ribcages, skull piles or fang clusters in the recipe.
- **Orphans.** `coherence_lint` chair_orphan fixes now put a lectern with a copy of a real book, the family table or a two-high bookcase beside the chair, or remove a chair in a one-block slit under stone; beds that touch nothing get the family hutch. `coherence_fix` keeps each put only if the audit reachability does not worsen (thorn_court keeps 6 of 8). Bunk beds no longer false-positive (lower bunk checked at y-1). The crimson larder reads as a larder (wine rack, salting cauldron), `dungeon_rich` records `authored` kind so plague_asylum kind_mismatch is gone.
- **Audit findings.** `tools/audit_patch.py` (idempotent, run by `regen_structure.sh`) removes seven specific blockers: the slab over the sovereign_dais chest, four vharn_citadel ladder fronts, the blood_cathedral bookcase in front of a ladder, the ivory_keep dead stair and two crimson_castle barrels in front of doors. audit_structures: 14 findings down to 6.
- **Cave lecterns.** `limiar_cave_pieces.py` now writes real books (translatable name and byline, empty author, keys `noctis.cave.book.<piece>.<n>`, en and pt_br); `check_books.py` also scans `cave/*.nbt` (499 lecterns in total, 0 errors).
- **Natural worldgen chests.** thorn_court grounding `max_wet` 15 (it was 30; the west rooms opened onto a blood lake): on seed 26012026 two wet sites are now refused and the accepted one has 22 of 22 chests reachable (was 11 of 22). The walker (`CastleWalk`, preview only) now treats a ladder top and a hatch over a ladder as standable: bloodmaw_camp 3 of 3 (was 2 of 3, a cellar under a hatch), seraph_gate 4 of 4 (found by raising `NOCTIS_SCAN_R` to 700; it was not within 500).

**Numbers (observed with the tools)**

- coherence_lint TOTAL: bed_open 6 to 0, chair_orphan 26 to 2 (thorn_court, kept to avoid cutting a route), kind_mismatch 1 to 0, rack_open/mount_air/faces_wall 0, scattered 192 to 191, loose_box 3 and single_piece 8 unchanged. Baseline rewritten.
- prop_lint 0, support_lint 0, check_books 253 volumes, 1468 pages, 499 lecterns, 0 errors, audit_interiors vesper_castle 0 floating, 0 lost, 1 dark cell.
- Remaining audit_structures: plague_asylum room_bare x2 (library, records), crimson_castle room_bare (tower), sunken_cathedral blocked_door (by design), sunken_catacombs room_nofunc (hall), ashen_warren unreach_floor 45 cells (the spawner den, probably by design).

**Seen** (client, flat world, stitched before (main) and after copies, `docs/gallery/struct-p9-*.png`, camera pair per room, before left and after right): cell-hall, asylum-treatment, asylum-restraint, colosseum-barracks, werewolf-hoard, werewolf-vault.

- Crimson cell hall: clearly better. Cage blocks with candles, a jailer desk and an interrogation table with irons stand where there was a bare aisle with two lanterns.
- Plague treatment and restraint rooms: better, with tables, basins, racks and braziers in the middle of the floor. Weak: the restraint room is 24 wide and still airy; stations are small against the ceiling height.
- Bone colosseum barracks: better but only partly solved. A drill line of dummies, a whetstone and a rack row now stand on the lane, but only 4 stations fit the band and a wide empty middle remains. The fire pit did not fit.
- Werewolf hoard cave: better (racks, armour stands, stacked trunks, counting table with lecterns, no ribcage). One camera ended up against a desk, so the sheet shows one frame close up. The vault sheet is unchanged in layout.
- vesper_castle bastion was regenerated and linted but **not photographed**.

**Not solved**

- penitent_monastery chest at template (54,31,13), the spawner room corner, is still reported unreachable by the walker (6 of 7). It sits between a corner pillar and the wall with a ladder above it; the cause was not found.
- Scattered (191) and the four room_bare findings remain.
- vesper_city had interiors filled with stone in one-block slits (a settlement-fill artifact); the orphan chairs there were removed, the fill itself was not investigated.


## Twenty-third batch: structures phase 10, strict walkers and the last empty rooms (21/12/2026)

**Implemented.** bone_colosseum barracks (training yard, drill lines, weapon racks, fire pit, whetstone, wash, arming stations), plague_asylum restraint room (gibbet row, two cage blocks, jailer, racks, irons, surgical), strict `CastleWalk` and `tools/strict_walk.py`, the grounding guard. See the CHANGELOG entry of the same date.

**Observed.** Photographs `docs/gallery/struct-p10-*.png` (barracks, restraint room, both vesper bastions and the wing barracks, before on the left). penitent_monastery is 7 of 7 chests with the corrected walker (the old 6 of 7 was a sign at head height).

**Not solved**

- crimson_castle (0 of 3 chests) and witchfinder_spire (0 of 2) failed the natural strict probe; solved in the twenty-fourth batch below (the suspect named here was only one of four causes).
- The restraint room floor is still large and light; the upper storeys of the vesper bastions and the wing barracks are plain.
- Scattered (191) and the four room_bare findings remain.

## Twenty-fourth batch: structures phase 11, reachability of crimson_castle and witchfinder_spire (21/12/2026)

**Implemented.** The four causes found by reading the stored blocks and walking them (details and numbers in the CHANGELOG entry of the same date): (1) `building()` lays its stair flights at `z1 + 2`, inside the radius of the round corner turrets, whose wall erases the first two steps, so every flight of witchfinder_spire started two blocks above the floor: new parameter `stair_z` (spire 5; the castle keep keeps 2 because `castle_maren.keep_circulation` re-lays its flights); (2) the spire gate towers closed the palisade gap to one block: moved to `cx +- 5`; (3) the crimson_castle road was paint on the crag top, with steps of two or more blocks and a 26-block climb: `grade_road()` lays a causeway (3 wide, at most one block per step, supports, head room, low walls, stair steps) from the ground to the gate, last in the generator and on its own random stream so no other block moves; (4) `rooms.hang_light` hung lamps at the head cell, which stop a one-wide passage (97 in the castle): lamps now hang at floor row + 3 or higher, none in a space under four high.

**Observed.** Whole-structure strict walk: crimson_castle 135 of 138 containers on foot and 3 secrets (two cracked-brick caches, the flooded diver's pit), witchfinder_spire 11 of 12 and 1 secret (the false-wall cache), 0 lost in both. Photographs `docs/gallery/struct-p10b-*.png`.

**Rule learned.** A change to a generator must come last or use its own `random.Random`, otherwise it shifts the shared stream and rewrites unrelated rooms (a first road attempt moved 27 000 blocks). A walker must read collision shapes: hanging lanterns, candles and grass blocks each gave wrong answers in one direction or the other.

**Not solved**

- Other dungeon-engine buildings read 0 on foot in the stitched model (gallows_fort 0 of 75, blood_citadel, cinder_forge, bone_basilica and others) and probably share the `building()` stair defect or have a buried entrance; not investigated.
- The castle road is functional but narrow and rubble-flanked.
- Hanging lamps of the other structures are still at head height until they are regenerated.

## Twenty-fifth batch: structures phase 12, nine more dungeon-engine buildings reachable on foot (22/12/2026)

**Implemented.** The two walkers (`tools/strict_walk.py` stitched, `CastleWalk` natural) were run over all 21 dungeon ids. Real defects, all in the generators and all fixed at the root: gallows_fort (cliff of four blocks at the gate and no road, closed yard wall, plateau hanging over the hill), ivory_colossus (door corridor one block short, planted sword sealing the alley, reliquary floor over the stair headroom, trench at the east spiral), bjornheim_mead_hall (wing floors laid over both spiral stair tops), silver_mine (shaft lining never opened), basalt_prison (three-thick wall cut one deep, iron cell doors with no plate, flight tops landing in cells, last flight capped by the crown disk), void_cathedral (east transept without a door), astral_observatory (two-thick dome wall cut one deep), bone_colosseum (spectator boxes with no stair), glacial_catacombs (descent headroom cutting a corridor floor, trench at the exit hut). Numbers, per-structure before and after, and the walker rules are in the CHANGELOG entry of the same date and in docs/TOOLS.md.

**Observed.** Every container of the 21 dungeons is reached on foot in the stitched model except the designed secrets (false-wall caches and swim pits: crimson 3, witchfinder 1, bone_basilica 3, end_ossuary 1, astral 1, drowned_abbey 1, sunken_catacombs 2). In the natural Java probe (seed 26012026) ivory_colossus, silver_mine, bjornheim_mead_hall and bone_colosseum read complete or nearly so, drowned_abbey 12 of 13. Photographs: `docs/gallery/struct-p11-*.png`.

**Furnishing.** No chest, barrel or book was added or moved except by the generators' own rerun; the loot of the doorways, aisles, plates and stairs is nothing: they are circulation. The pressure plates beside the basalt cell doors are polished blackstone and sit at the foot of each door, where a warder would stand.

**Not solved**

- At seed 26012026 the world places only 11 of the 18 gallows_fort tiles (also 14 of 17 blood_citadel and 17 of 19 bone_basilica), the road tile among them, so the Java probe still reads 0 of 14 chests; raising `max_distance_from_center.horizontal` did not change it. The cause is not found.
- The Java probe is not valid for Nether, End and buried starts (blood_citadel, cinder_forge, glacial_catacombs, end_ossuary, void_cathedral, astral_observatory); only the Python model speaks for them.
- Python and Java disagree for bone_colosseum (Python 4 lost before, Java complete before and after).
- The chain refresh rewrote about 270 blocks and the two book-loot files of gallows_fort without a generator change.
- Hanging lamps of the structures that were not regenerated are still at head height. Nothing was played: every claim above is from walkers and screenshots of flat placements.
