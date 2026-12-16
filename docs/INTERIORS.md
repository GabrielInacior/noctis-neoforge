# Interiors of the faction towns and cities

Status (16/12/2026, Claude, second pass). Scope: `tools/towns.py`, the engine `tools/furnish.py` and its civic programs `tools/furnish_civic.py`, the post passes `tools/city_dressing.py`, `tools/city_plans.py` and `tools/lighting.py`. The structure generators `structures.py`, `dungeons.py` and `crypt.py` are not touched yet; they can call the same engine later.

Legend used below: **Implemented** = in the generators and in the regenerated NBT. **Observed** = looked at in top-down plan images (`tools/plan_view.py`) and measured by `tools/audit_interiors.py`; no game run. **Needs game test** = listed in [TESTING](TESTING.md#town-interiors-furnish-engine).

## Why the old interiors looked wrong

`room()`, `shop_interior()`, `manor()`, `palace()` and the other builders in `towns.py` placed furniture at fixed offsets from the room rectangle (fireplace always on the west wall, chairs at x1+2, bed in the middle of the north wall) without knowing where the door, the windows or the stairs were. `house()` built its ladder after furnishing, so a ladder could land on a bed, a bookcase could stand in front of a window and a door could open onto a chest. The post-pass `city_dressing.py` then added a second layer of Salon pieces on top of that, and its street mode scattered stacks, boards and benches over any free exterior cell, including the carriageway.

## The engine: `tools/furnish.py`

The shell is built first (walls, windows, doors, floor slabs). The engine then **reads** it and furnishes it room by room.

1. **Reading** (`Room.scan`). For a floor rectangle it records, per cell, whether there is a solid floor, whether the cell and the one above are free, the head room, and for every rim neighbour whether it is a wall, a window, a low block, a door, an opening or an object. Door cells reserve a hard path (the cell inside and the next one) and soft lateral cells. Ladders and flights reserve their entry and the cells where they arrive.
2. **Placing** is by rules with validation: every cell must be free, supported, not reserved, and a flood fill over the walkable cells must still reach every entrance and every target (the cell in front of a hearth, a desk, a chest). A piece that cannot be placed legally is skipped (the reason is kept in `furnish.LOG`), never forced.
3. **Rules per piece**: beds head to a wall, away from the door, foot to the room, one free side, nightstand beside the head; tables with chairs on the long sides and the ends, a candle on the table, centred in the free floor; shelves, hutches, wardrobes and clocks flush to a wall without a window in front, never in a door path; chests and barrels against a wall with the lid free and a free cell in front; hearths on a wall without a window (a window behind it is bricked up) with the stack carried up through the floors above; lights hung over the main group (one per six cells in a long room), sconces beside doors and stairs; rugs under the group on free ground only; stairs and ladders are reserved before furnishing and keep their access cell clear.
4. **Stairs** (`Flight`): a straight flight of five steps over a solid riser, a two-cell well in the slab, rails, head room cleared (including any decoration the shell left on the landing). Flights alternate between two columns on the door side, so a four-storey house has three real flights. A ladder is used only where a house is too shallow for a flight and for the attic.
5. **Purposes** (`PROGRAMS`): living (parlour), dining (a hall of state with a long table in a big room), kitchen, bedroom, study/library, nursery, storeroom, attic, servants, foyer, gallery, audience (lord's chamber with seat, desk, treasury chests and the lord), shop floor (counter with a gap for the keeper, wares of the trade, stock chest, worktable, runner) and shop front. Rank 1 to 5 chooses plain or fine pieces (bunks, pallets and cots up to canopy beds, mirrors, pianos, clocks). Each faction keeps its own kit (`Kit`): vesper, thorn and pale use the Salon pieces (canopy bed, wardrobe, grandfather clock, standing mirror, upright piano, rose planter, reliquary niche), frostfang, ashen and bjornheim use pelts, pallets, bedrolls and drying racks, dawn uses armour stands and rifle racks, cinder a coal bin and anvil, penitent cots, kneelers and candle racks.
6. **Variation** uses the settlement's seeded `v.r`: two houses of one type differ in layout, never in rule validity.
7. **Civic programs** (`tools/furnish_civic.py`, second pass): the same engine drives the big buildings: barracks, halls, longhouses, forges, tents, the cloister, the mausoleum, the clock tower, the keep and the stave church. See the checklist for what each room holds.
8. **Hand-over to the later passes**: rooms the engine furnished are written to `tools/furnished/<settlement>.json` (template-space rectangles). `city_dressing.py` reads that file and does not dress those rooms again; it now treats a piece as "dressed" only when its streets carry Salon pieces (the engine's rooms also contain Salon pieces).

Reproduce (per settlement, about one minute each; an unfiltered run also rewrites the worldgen sets):

```
python tools/towns.py vesper_town --no-render
python tools/city_dressing.py vesper_town
python tools/roof_dressing.py vesper_town
python tools/audit_interiors.py vesper_town
```

## Civic building programs (second pass)

| Building | What the rooms hold | Faction identity |
|---|---|---|
| `barracks` (every floor) | ladders and arrival cells reserved first; bunks in rows against both long walls with a footlocker at each; a runner down the aisle; weapon racks and armour stands between windows; one mess table with benches on the ground floor; sergeant desk and two armoury chests at the door; the smith near the racks | dawn: bunk beds, rifle racks, ammunition crates and armour stands; penitent: monk cots, kneelers, a lectern and candle racks; vesper, thorn, pale: plain bunks and trunks |
| `hall` chapel | raised chancel with steps, altar, candelabras, lectern, banners; nave pews in two blocks with a central aisle and side aisles; font by the door; runner; shrine pieces of the faction | dawn: sunlit nave; pale and thorn: reliquary niches and weeping statues |
| `hall` opera | stage one step high with front steps, curtains and valance, instrument; stalls in rows; two side galleries each with its own ladder against a real wall, rail and armchairs | vesper |
| `hall` moot and guild | dais with the high seat and banners, two long tables with benches, hearths on the side walls, treasury chests with loot, trophy wall; the guild adds bounty boards, counters and shelves | frostfang, ashen and Bjornheim: totems, drums, pelts; guilds: boards and counters |
| `hall` salon | host seat on a dais, a hearth, a bar run with stools, table groups, an instrument, shelves, a rug | vesper |
| `longhouse`, `bj_longhouse` | sleeping alcoves along the north wall with screens, benches along both walls, the central hearth strip, weapon and trophy wall, pelt rack, a stew cauldron by the fire, stores near the door; the moot variant is a hall; a trade corner when the house has a role | Bjornheim: dark oak, runes, trophy heads; frostfang and ashen: pelts, pallets, bones |
| `forge_shed`, `bj_smithy`, `foundry` | anvil on free ground in front of the forge with a quench cauldron beside it, a workbench run (smithing table, blast furnace, grindstone), coal bins, ingot racks, tool wall, bellows; the foundry has two stone bridges over the lava channel with rails and a symmetrical row of stations | cinder: coal and ingot racks; Bjornheim: corbelled hearth and axe racks |
| `war_tent` | central aisle kept open, bedrolls on both sides, a brazier, a table with stools, a trunk, spoils, drums; the chief's tent adds the throne, totems and a treasury | ashen |
| `cloister` | arcade with statues, candle racks, kneelers and benches; the upper ring holds cells (cot, trunk, candle) on four strips behind a balustrade, a scriptorium with desks and bookcases and a library chest | penitent |
| `mausoleum` | tomb with coffins and a sarcophagus along both walls, an altar niche with candelabras, a kneeler; a keeper's bedroom above reached by a ladder | pale |
| `clocktower` | a floor every six blocks with alternating corner hatches and ladders, desks, clocks and a globe, the mechanism room with an orrery, chain weights and gear wheels | vesper |
| keep (`sh_core`) | great hall (moot or guild program), record room with stacks of bookcases and a reading table, bunk floors with hearth and tables, council room with the map table | vesper castle |
| `bj_stave` | steps to the chancel, votive stands, a rune stone and benches in the side aisles | Bjornheim |

## Lighting

`tools/lightmap.py` reads the light of the Noctis blocks from the Java sources (read only) and the vanilla table, and floods block light (15 steps, sky light excluded on purpose) through a template. The audit counts a cell as `dark` when it is a standing cell within three blocks of furniture and its block light is below 8. `tools/lighting.py` then adds, by gain score: a wall sconce at head height on plain wall, a lantern on a low piece of furniture, a lantern hung under a low roof or stair, a floor lantern against a wall (never in a passage or next to a door), and a pendant under the ceiling (on a chain four blocks above the floor in a tall hall). It runs as the last step of `city_dressing.py` and can be run alone (`python tools/lighting.py <ids>`, `wards` for the standalone ward pieces).

## Streets and exteriors

- Lamp posts (`lamp()`) are never placed within one cell of a door or gate. The post-pass `street_lamps` puts them on street edges at spacing 8 and only on the settlement's own street materials (a field piece has none).
- `tidy_street()` (towns.py, after every piece): loose props (barrels, boards, crates, sacks, signposts, benches) that stand on the carriageway move to the nearest pavement cell that touches a building front and is not in front of a door, or are removed. Plazas keep their furniture.
- `clear_gates()`: leaves in front of a fence gate are cut, a trunk or log pile there turns the gate into fence.
- `city_dressing.place_outdoor` skips carriageway cells with the same definition as the audit (`audit_interiors.carriage_layer`: street material, not part of a plaza, in a run of four to six cells or in the two outer rows of the piece).
- Garden benches stand beside the paths facing them, not on them.
- The Vesper castle's arena braziers stand on the floor beside their pillars (they floated three blocks up).
- Not reviewed in depth: canal bridges, terrace fronts and guard posts (no audit finding left for them); `garden` planting is still random within its beds.

## Checklist per building type

| Building type | Status | Notes |
|---|---|---|
| (a) Terraced `house()`, `room()`, `shop_interior()` shop floors | **done** (implemented, observed in plans and audit; game test pending) | First pass. Real flights or ladders built first; rooms by floor and rank; attic by ladder. |
| (b) `manor`, `palace` wings | **done** (same status) | First pass. The palace throne hall is unchanged. |
| (c) `cabin` | **done** (same status) | First pass. |
| (c) `longhouse`, `bj_longhouse` | **done** (implemented, observed in plans, audited on 3 styles x 4 roles x 3 seeds) | Second pass. |
| (c) `bj_smithy` | **done** (same status) | Second pass, forge program. |
| (c) `bj_stave` | **done, light** | Steps and side-aisle furniture added to the old nave; pews and lectern keep their fixed layout (clear in the plan). |
| (c) `bj_storehouse`, `bj_tower` | **done, round 3** (implemented, plan-observed, audited; game test pending) | Third pass. Storehouse: ladder on a stone block, sacks, barrels and a chest by `furnish_yards.storehouse_interior`; tower: closed shaft, full platform, ladder on the inner wall with a barrel at the top, ground room with racks, barrels, bench and the guards' chest. |
| (c) `bj_stall`, `stall` | **stock only** | Counters keep their fixed layout; round 3 adds barrel and crate stacks behind them and the well, benches and notice board of the square (`square_dress`). |
| (d) `hall` (opera, chapel, moot, guild, salon) | **done** (same status) | Second pass. |
| (d) `barracks`, `forge_shed`, `foundry`, `war_tent`, `cloister`, `mausoleum`, `clocktower` | **done** (same status) | Second pass. Mausoleum tomb and keeper's room, cloister cells and scriptorium were seen only in standalone test builds and in the regenerated plans. |
| (d) `sh_core` keep | **done** | Second pass. |
| (d) `sh_gate` yard, `sh_wing` library tower, `sh_bastion` tower and guard cell, `guardroom` | **done, round 3** | Ladders now hang on a solid block (119 unsupported ladders in the Vesper castle before); the library tower floor has shelves, a reading table with chairs and candles; the bastion tower floor is an armoury; the guard cell has bunks, racks, barrels, a table and a chest whose access cells are reserved. |
| (d) `gallows`, `training_yard` | **done, round 3** | Gallows: benches facing the scaffold, pitch barrels, bounty board, lamps. Training yard: dummies, weapon stands and an armour stand on fence posts, benches round the ring, a corner well, a board. |
| (d) `undercroft` | **done, round 3** | Casks, coffins or ossuary shelves in bays along the long walls (`cellar_bays`), the stair's access cells kept free. The Penitent ossuary stair now starts in the street, not inside a house (that was the floating armchair). |
| (d) `palace` throne hall | **done, round 3** | Dais with two braziers, flanking pillars, benches along the side walls facing the aisle; the Thorn court adds rose planters down the aisle. |
| (d) district cores (`vt_core`, `ft_core`, `dt_core`, `pa_core`, `ci_core`, `as_core`) and market squares | **done, round 3, light** | Forecourt with a centre piece and a ring of benches for Pale (angel statue) and Cinder (crucible); Ashen moot ring with a howl stone; wells, notice boards and benches through `square_dress` for the markets of Vesper, Frostfang, Dawn and Bjornheim, Pale/Cinder/Penitent through the `city_plans` core rules. Thorn, Dawn and Frostfang cores keep their existing monument (fountain, chapel, standing stones); no extra plaza was added. |
| (e) Street dressing in `city_dressing.py` and `towns.py` | **done for the audit rules** | See Streets and exteriors above; stalls, wells and fountains keep the fixed layouts of the district builders. |
| Lighting | **done** | See Lighting. |
| `wards/` pieces (generated by `tools/wards.py`) | **lit only** | Only `lighting.py wards` ran on them; their furniture is the generator's own. Their 47 `lost` benches are garden settles in open squares and cloister courts: the audit no longer counts them (`OPEN_SQUARE`), `wards.py` was not edited. |

## Audit before and after (second pass)

`python tools/audit_interiors.py` on the templates at the start of this pass ("before": the output of the first pass) and on the regenerated ones ("after"). Counts of findings. The new columns (`road_prop`, `lamp_off`, `dark`) did not exist in the first pass; the "before" values were measured with the first version of those rules (the ceiling search was shorter and runners counted as solid, so `lost` and `dark` before are somewhat inflated), the "after" values with the final rules.

| structure | floating | blocked_chest | blocked_door | foot_blocked | lost | road_prop | lamp_off | dark | furniture cells |
|---|---|---|---|---|---|---|---|---|---|
| ashen_warcamp | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 | 70 -> 0 | 14 -> 0 | 20 -> 0 | 461 -> 9 | 1330 -> 1819 |
| bjornheim_steading | 0 -> 0 | 5 -> 0 | 8 -> 3 | 0 -> 0 | 3 -> 0 | 7 -> 0 | 0 -> 0 | 352 -> 0 | 1532 -> 2298 |
| cinder_forge_city | 0 -> 0 | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 25 -> 0 | 0 -> 0 | 2526 -> 4 | 4601 -> 4687 |
| dawn_bastion | 0 -> 0 | 1 -> 1 | 0 -> 0 | 0 -> 0 | 81 -> 0 | 12 -> 0 | 0 -> 0 | 2784 -> 6 | 4952 -> 4761 |
| frostfang_lodge | 0 -> 0 | 2 -> 2 | 0 -> 1 | 0 -> 0 | 74 -> 3 | 14 -> 0 | 0 -> 0 | 485 -> 6 | 1545 -> 1431 |
| pale_necropolis | 0 -> 0 | 1 -> 0 | 0 -> 0 | 34 -> 0 | 17 -> 2 | 12 -> 0 | 54 -> 0 | 2970 -> 68 | 31231 -> 31070 |
| penitent_fortress | 1 -> 1 | 1 -> 1 | 0 -> 0 | 0 -> 0 | 8 -> 0 | 16 -> 0 | 27 -> 0 | 1497 -> 39 | 5147 -> 5124 |
| thorn_capital | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 57 -> 7 | 6 -> 0 | 51 -> 7 | 3694 -> 26 | 9421 -> 9252 |
| vesper_castle | 8 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 222 -> 4 | 2 -> 0 | 0 -> 0 | 3351 -> 4 | 3806 -> 3833 |
| vesper_town | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 161 -> 13 | 24 -> 0 | 0 -> 0 | 2507 -> 13 | 6714 -> 6530 |
| wards | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 59 -> 47 | 0 -> 0 | 0 -> 0 | 9 -> 0 | 851 -> 851 |
| **total** | **9 -> 1** | **11 -> 4** | **9 -> 4** | **34 -> 0** | **752 -> 76** | **132 -> 0** | **152 -> 7** | **20636 -> 175** | |

How to read it. `floating`: furniture with no floor under it. `blocked chest`: a block over the lid. `blocked door`: a wall, a prop or furniture in the doorway of a door or gate. `foot blocked`: something stands in front of the foot of a ladder. `lost`: indoor furniture under the open sky (stall counters under their cloth roof and the Ashen open-air feast tables do not count). `road prop`: an outdoor prop or a barrel, crate, chest, anvil or brazier on a carriageway cell. `lamp off`: a lamp post with no street cell under or next to it. `dark`: standing cells within three blocks of furniture with block light below 8. Furniture cells are the blocks the audit recognises as furniture.

Leftovers (honest list):
- 1 floating: a Dawn-style armchair at a desk in the Penitent ossuary, standing over a gap in the floor (cause not traced).
- 4 blocked chests: one under the roof of a Dawn ward house attic, one in a Penitent house loft, two in Frostfang cabin and kennel lofts (a log of the roof frame over the chest cell; cause not traced, the engine only places a chest under free air).
- 4 blocked doors: fence gates of Bjornheim croft fields and one Frostfang kennel gate whose neighbour cell is a tree or log pile from a fixed district layout.
- 7 lamp posts of the Thorn capital's gate fields stand on field ground beside the cart track (the outskirts builder places them, not the street pass).
- `lost` 76 left: the Vesper and Thorn parks and garden benches under the open sky, plus 47 in the standalone ward pieces (generated by `tools/wards.py`, not touched).
- 175 dark cells left (68 in the Pale necropolis tombs, 39 in Penitent): tomb and crypt corners where the only free wall cells are behind coffins.

## Third pass: yards, squares, towers and signature rooms

New module `tools/furnish_yards.py` (outdoor placement `Out`, benches, wells, forecourts, tower floors, guard cell, cellar bays, throne hall). Rules it follows: every cell must be free, on solid ground and not reserved; nothing stands on the carriageway (same rule as the audit, `audit_interiors.carriage_layer`, applied when the builder works on a whole piece); a bench faces what it is for and keeps its front free; a lamp post needs free ground and is never next to a door; ladders always hang on a solid block and keep their foot free; chests are removed by `tidy_chests` when a roof, tree or wall built later closes their lid or access cells. `audit_interiors.py` gained `bad_ladder` (ladder with nothing to hang on).

Signature interiors per settlement (what exists, and where):

| Settlement | Signature | Status |
|---|---|---|
| Vesper | opera box and balcony (hall opera, first pass), tea salon with two tea tables (`hall_salon`, third pass) | done |
| Thorn capital | court with a throne (palace throne hall) and a rose garden (rose planters down the aisle, garden district) | done |
| Pale | embalming room (slabs), crypt library (ossuary shelves, reading lectern) in `mausoleum_interior`; angel statue forecourt | done |
| Cinder | foundry floor with ingot racks and a crucible (second pass), crucible forecourt | done |
| Ashen | hide war tents (second pass), moot ring with a howl stone and benches (`as_core`), bone totem in the camp pieces | done |
| Frostfang | smokehouse with smokers and drying racks, sled shed (`smokehouse`, `sled_shed` in the smithy lots), moot hall | done |
| Dawn | chapel hall and barracks (second pass), training yard with dummies, weapon stands and a well, gallows square | sun chancel added in the fourth pass (see below) |
| Penitent | cloister cells and scriptorium (second pass), ossuary and undercroft cellars | refectory added in the fourth pass; confessional booths are in the penance and cloister pieces |
| Bjornheim | stave church, smithy, long tables in the longhouses (second pass); watchtower, storehouse, market well | mead hall with fire pit, long tables and skald's seat added in the fourth pass |

Plan images of this pass: [throne hall](gallery/interiors-throne-hall.png) (Thorn), [gate yard](gallery/interiors-gate-yard.png) and [library tower floor](gallery/interiors-library-tower.png) (Vesper castle), [gallows square](gallery/interiors-gallows-yard.png) (Dawn), [smithy lots with smokehouse and sled shed](gallery/interiors-frost-smokehouse.png) (Frostfang), [Bjornheim market](gallery/interiors-bj-market.png) and [ward tower](gallery/interiors-bj-tower-ward.png), [Pale core](gallery/interiors-pale-core.png). All observed only in plan images.

### Audit, third pass (before = round-2 final templates with the new `bad_ladder` metric, after = regenerated)

| structure | floating | blocked chest | blocked door | foot blocked | bad ladder | dead stair | lost | road prop | lamp off | dark |
|---|---|---|---|---|---|---|---|---|---|---|
| ashen_warcamp | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 9 -> 7 |
| bjornheim_steading | 0 -> 0 | 0 -> 0 | 3 -> 0 | 0 -> 2 | 54 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| cinder_forge_city | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 4 -> 2 |
| dawn_bastion | 0 -> 0 | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 6 -> 3 |
| frostfang_lodge | 0 -> 0 | 0 -> 0 | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 15 -> 0 | 0 -> 0 | 0 -> 0 | 372 -> 6 |
| pale_necropolis | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 2 -> 2 | 0 -> 0 | 0 -> 0 | 68 -> 69 |
| penitent_fortress | 1 -> 0 | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 39 -> 37 |
| thorn_capital | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 1 | 7 -> 0 | 0 -> 0 | 7 -> 0 | 26 -> 22 |
| vesper_castle | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 119 -> 0 | 0 -> 0 | 4 -> 2 | 0 -> 2 | 0 -> 0 | 4 -> 34 |
| vesper_town | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 13 -> 0 | 0 -> 0 | 0 -> 0 | 13 -> 13 |
| wards | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| **total** | **1 -> 0** | **2 -> 0** | **3 -> 1** | **0 -> 2** | **173 -> 0** | **0 -> 1** | **41 -> 4** | **0 -> 2** | **7 -> 0** | **541 -> 193** |

Honest reading of the numbers. `bad ladder` 173 -> 0 is the main structural fix (119 ladders hung on air or window panes in the Vesper castle, 54 in Bjornheim); the metric did not exist in the second pass. The Frostfang `lost` and `dark` before-values (15, 372) are the state of a template regenerated without the dressing passes, not the second-pass result (6 dark). `wards` shows 0 -> 0 because the baseline already used the open-square exemption (the second-pass table counted its 47 garden benches). `dark` in the Vesper castle rose 4 -> 34: the new guard cells, bunks and cellars add furniture in corners the light pass does not reach; not fixed. The 2 `foot blocked` in Bjornheim are the top ladder segments of two ward towers where the eave of a neighbouring longhouse roof reaches into the shaft; the 1 `dead stair` is a thornwood stair in `ward_garden_e` (Thorn) that is a garden step, not traced; the 1 Frostfang `blocked door` is the kennel gate; the 2 Pale and 2 Vesper-castle `lost` are garden settles in the ossuary and chapel-wing courts; the 2 Vesper-castle `road prop` are park benches of the gate yard on the carriageway (the carriageway test only works when the builder sees the finished street, which the gate yard does not). Pale (69), Penitent (37) and Vesper castle (34) keep most of the 193 dark cells (crypt corners behind coffins).


## Fourth pass: leftovers, signature rooms, plazas, streets and house types

Status key: **implemented** (code and regenerated templates), **observed** (seen in plan images or audit numbers), **game test** (still to be looked at in the client). Nothing in this pass has been seen in the game.

### What was added

| Item | Where | Status |
|---|---|---|
| Dawn sun chancel: dais, altar `dawn_oath_altar`, sun disc (gold, glowstone, quartz) on the north wall, candelabras, choir stalls of benches on both sides, pews facing the altar, banners | `furnish_civic.sun_chancel`, called from `hall_chapel` when the family is Dawn | implemented, observed ([plan](gallery/interiors-dawn-chancel.png)), game test |
| Penitent refectory: pulpit step with a chained lectern, two long tables with benches, a runner, candle racks, a kitchen corner (furnace/smoker/barrels through `PROGRAMS['kitchen']`) | `furnish_civic.hall_refectory`, one quadrant of the `houses` district | implemented, observed ([plan](gallery/interiors-penitent-refectory.png)), game test |
| Penitent confessional booths and scriptorium | already in `penance`, `cloister` (24 and 18 confessionals) and `houses` (scriptorium desks) | observed in block counts |
| Bjornheim mead hall: central fire pit (campfires on a stone-brick bed), mead barrels along both long walls, long tables with benches, skald's seat on the dais, votives | `furnish_civic.hall_moot`, family `bjorn` | implemented, observed ([plan](gallery/interiors-bj-mead-hall.png)), game test |
| `bj_stall` counters now carry goods (baker, fishmonger, potter by stall) | `towns.bj_stall` | implemented |
| Thorn rose garden court: round pool with the thorn fountain, rose planters, trellis arches over the paths, benches facing the pool | `furnish_yards.rose_court`, `th_core` | implemented, observed ([plan](gallery/interiors-thorn-court.png)); only one of the four arches fits in the built core, the rest are skipped by the free-cell test |
| Dawn sun monument: stepped plinth, nine-high obelisk with a gold and glowstone disc, four braziers, a drill ground of training dummies in front with ammunition crates and benches | `furnish_yards.sun_monument`, `dt_core` | implemented, observed; the plaza is paved road so the monument and the drill ground ignore the carriageway test (`Out.free(road=True)`) |
| Frostfang frozen court: frozen well and a totem, tried at the four ends of the core until one fits | `furnish_yards.frozen_court`, `ft_core` | implemented, observed only as block counts |
| Stable with cart (lean-to, hay, trough, cart bed on legs with fence-post wheels) at the back of market squares | `furnish_yards.stable_cart`, called by `square_dress` | implemented; placed only where a 9 x 4 free footing exists, not confirmed in every market |

### House types (item 4)

`house()` has a `kind` parameter. `row` (ridge along the street, dormers, bay: the old house), `gablefront` (gable toward the street, no overhang at the party walls, a round light in the gable), `hipped` (hip roof, no dormers, a posted porch canopy over the door), `steep` (pitch of two blocks per step, windows in the gables). `towns.HOUSE_KINDS` weights the four per style (Vesper favours rows and gable fronts, Thorn hips and steep roofs, Pale steep roofs, Cinder gable fronts, and so on) and `house_kind` never puts two gable fronts or two hips side by side. Vesper, Thorn, Dawn, Pale, Cinder, Penitent and Ashen terraces therefore have four house types; Frostfang and Bjornheim have no terraced houses and keep their cabins, longhouses, stave church, smithies and storehouses (five or more building types). Observed in a height map of the Vesper terrace pieces (ridges run both ways). Not measured by the audit: doors face the street because every row is built with its lot's `face` toward the street; there is no `door_far` metric yet. Game test: roofs of the new kinds, attic rooms under a hip roof.

### Streets and exteriors: `tools/street_pass.py` (new, runs last on every settlement)

It works on finished templates with the audit's own carriageway map, so it can do what the builders cannot (the build-time street is not the finished one; that was the cause of the two gate-yard benches). Steps:

1. clears gore bodies from the landing at the top of a stair (the gore pass knows nothing of stairs; this was the Thorn and Penitent dead stairs);
2. makes a ladder's backing wall a real wall block when an eave, buttress or window pass left a stair, slab or glass pane there (Penitent ward houses);
3. lowers or removes street props with nothing under them (the Cinder pit rim lamps);
4. moves props that stand on the carriageway or in front of / behind a door to the nearest wall-flush free cell, or removes them; thins lamp posts closer than 4 blocks;
5. flower pots (vanilla `potted_*`, per faction) under windows that look onto the street;
6. one `street_signpost` at a corner of each junction, nine blocks from the next;
7. faction stock, yards, squares and sill boxes (`tools/street_items.py`, next section);
8. lamp spacing: any stretch of street left under light 4 gets a lamp post on the kerb, or, where houses stand directly on both sides of the carriageway (most Vesper streets), a wall lamp bracket at head height.

The pass is idempotent: it keeps a record of every cell it changed (`tools/street_log/<settlement>/<piece>.json`, old and new state), undoes that record before it runs and writes a new one, and every choice comes from a generator seeded with the structure id and piece name. Two runs in a row give byte-identical templates (checked on the Ashen and Bjornheim pieces). `towns.py` deletes the record of a settlement when it rebuilds it. Order in `city_dressing.py`: `lighting.run` first, then `street_pass.run`, because the lamp spacing reads the light of the finished piece; run `python tools/lighting.py <id>` once more after the street pass to light the few interior corners the new stock created (a re-run of the street pass after that starts from the undone state and may differ in those lamp positions).

New audit metrics (`tools/audit_interiors.py`): `prop_door` (a blocking prop at the front or back cell of a door), `lamp_cluster` (two lamps closer than 4), `lamp_gap` (6 x 6 block of street layer left under light 4, only on the layers that are real streets: wall tops and foundations repeat the road blocks). Calibration changes made in this pass, which also change the baseline of the earlier tables: the ceiling search is 48 blocks (a 46-wide Pale nave had false `lost` benches), a cell needs two free blocks of head room and may not be water to count as a room cell (a corbel gap or a fountain pool is not a dark room), and outdoor props are only "under a roof" within 8 blocks and not under their own lamp post.

### Fourth pass, part two: facades, yards, squares, banners, graveyards, gardens

`tools/street_items.py` (new) is called by the street pass. It places on the **pavement strip beside the facades**, two cells away from every door and not under a roof, so the raised stoop in front of a door no longer matters (the first version searched for a free cell in front of the door and found the stoop stairs). Items per faction, in rotation, at most one per 5 blocks and 16 per piece: Vesper barrel, crate and sack stacks (castle: weapon racks); Frostfang drying racks with fish, wood piles (logs two long, one on top), pelt racks, sleds (three slabs, a fur pallet, a handle); Bjornheim drying racks, wood piles, barrels, pelts; Ashen pelt racks, smoke racks, hide drums, bone totems; Cinder coal piles, ingot pallets (slabs under iron and raw iron blocks), coal bins, slag buckets (a lava cauldron), anvil stands; Thorn rose planters and crates; Pale arched gravestones and lantern posts (iron fence posts with a lantern); Penitent candle racks, crates and cracked gravestones; Dawn weapon racks, armour stands, ammunition crates and rifle racks.

- **Yards** (one per piece where 7 x 7 free ground exists): Dawn drill yard (stepped plinth, quartz obelisk with a gold and glowstone top, three training dummies facing it, weapon rack, armour stand); Ashen communal fire (stone-slab ring, lit campfire, four log benches facing it, bone totem); Frostfang and Bjornheim sled yard (two sleds with fur loads, a drying rack between, log stacks); Cinder forge yard (anvil stand, two coal piles, two ingot pallets, slag bucket). Observed in the plan images; in the plans these props are mostly unlettered coloured cells.
- **Squares:** every piece named core, market, park or plaza gets a well or fountain (the faction's own where one exists, else a stone ring round water with two posts and a slab roof) and a notice board (`vesper_notice_board`, `dawn_notice_board`, else `bounty_board`) if it has none.
- **Sill boxes** (flower boxes under windows): on the lowest pane of every upper-floor window that looks onto a street: a top slab on the outside of the wall and a potted flower of the faction on it, never above a door, 3 apart. The outside is the side open to the sky; the room has a ceiling.
- **Banners** (`towns.front_banners`): one faction banner per bay (every 4 blocks, two blocks high on plain wall) on the fronts of manors and palaces, on the pylons of rail gates and palisade gates, and on the curtain wall on both sides of the gate towers. The norse gate keeps its own banners. Not hung on halls, cloisters or the longhouses.
- **Pale graveyards** (`towns.tombs`): fence of iron bars between stone posts with a lantern on each post, a gate with an arch of bars and two lanterns, a path up the middle with lantern posts, headstones in straight rows every third cell (a walkway every third row), an ossuary shed in a corner (stone shed, roof of slabs, five ossuary shelves along the back wall, a lantern). The other factions' graveyards use the same rows and path with the style's own rail.
- **Thorn gardens** (`towns.garden`): the scattered plants are replaced by a parterre of 2 x 2 beds, one flower to a bed; in the Thorn gardens rose arches (trellis posts, fence beam, flowering leaves) stand over the four arms of the path at 7 and 11 blocks from the middle. Only one arch fits in some ward gardens.
- **Dawn obelisks**: the sun monument in the core and the obelisks of the drill yards.

Audit support: `outdoor` (a cell beside an open column of sky) is no room cell for the dark metric, so street stock under an eave does not need a lantern; the lighting pass uses the same rule, and its last resort is a lantern on the floor.

### Leftovers from the third pass

| Finding | Cause | Fix |
|---|---|---|
| 2 Bjornheim ward-tower ladder feet | the longhouse beside the tower overlapped the shaft by three rows and its eaves cut the ladder | tower lot moved to `z2-6..z2`, longhouse depth 8; tower run drawn last on the norse wall |
| Thorn `ward_garden_e` stair | a lantern on the stair landing, then a gore body there | the lighting pass never lights landings; `street_pass` clears gore from them |
| Frostfang kennel gate | divider fence blocked one side | fence stops before the gate: the gate opens into a lane |
| 2 Pale ossuary and 2 Vesper-castle chapel-wing `lost` benches | not benches in the open: hall ridge higher than the audit's ceiling search | audit ceiling search raised to 48 |
| 2 gate-yard benches on the carriageway | build-time carriageway differs from the finished one | `street_pass` moves them |
| dark cells (193) | tall pews and towers out of reach of the lantern search, doubled tower floors in the Vesper bastion (two sets of floors left one-block crawl spaces), tents with no opaque roof | pendants hang on chains in tall halls, roof stairs count as ceiling, tent roofs are opaque in the light model, a floor lantern is the last resort, `sh_bastion` uses the gate tower's own floors |

### Audit, fourth pass (before = round-3 final templates, after = regenerated and street pass run)

The before-values use the old room-cell definition (no head-room, water or open-sky rule); `prop door`, `lamp cluster` and `lamp gap` did not exist, so their before-values are not available (the Vesper town measured 96 `lamp gap` blocks before the lamp-spacing step was added).

| structure | floating | blocked chest | blocked door | foot blocked | bad ladder | dead stair | lost | road prop | lamp off | prop door | lamp cluster | lamp gap | dark |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vesper_town | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 13 -> 0 |
| frostfang_lodge | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 6 -> 0 |
| dawn_bastion | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 3 -> 1 |
| thorn_capital | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 22 -> 2 |
| pale_necropolis | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 2 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 69 -> 0 |
| cinder_forge_city | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 2 -> 0 |
| ashen_warcamp | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 7 -> 0 |
| penitent_fortress | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 1 | 37 -> 0 |
| bjornheim_steading | 0 -> 0 | 0 -> 0 | 0 -> 0 | 2 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 1 | 0 -> 0 |
| vesper_castle | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 2 -> 0 | 2 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 34 -> 0 |
| wards | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | n/a -> 0 | n/a -> 0 | n/a -> 0 | 0 -> 0 |
| **total** | **0 -> 0** | **0 -> 0** | **1 -> 0** | **2 -> 0** | **0 -> 0** | **1 -> 0** | **4 -> 0** | **2 -> 0** | **0 -> 0** | **n/a -> 0** | **n/a -> 0** | **n/a -> 2** | **193 -> 3** |

Reading the numbers. Every structural metric is 0 in all ten settlements and the wards. `dark` fell from 193 to 3 (1 Dawn, 2 Thorn: a tower corner behind a library globe and a glass tower in the canals piece, where the light search finds no cell) and `lamp gap` stands at 2 blocks of 6 x 6 (1 Penitent barracks court, 1 Bjornheim). The audit is a heuristic and none of this is seen in the game.

Street furniture census of the regenerated templates (block counts over all pieces of a settlement; vanilla wells made of stone and water are not in the well column): lamp posts 184 to 890, benches 18 to 471, signposts 2 to 40, notice or bounty boards 3 to 19, flower pots and sill boxes 6 to 479, banners 37 to 82, rose trellis posts 110 (Thorn), gravestones 192 (Pale) and 93 (Penitent), training dummies 54 (Dawn), coal blocks 162 (Cinder), totems 72 (Ashen) and 66 (Frostfang). Frostfang, Bjornheim and Ashen have almost no wells named as such (stone wells are counted as water and stone).


## Fifth pass: stair direction, sealed voids, unreachable rooms (round 6)

### Stair convention (the stRev bug)

A Minecraft stair faces the way it climbs: stand at the low end, look along `facing`, and the steps rise ahead. `tools/audit_structures.py` counts `stair_reversed` (stRev): chains of three or more bottom stairs whose next step up lies behind them. Checked on every template of the ten settlements (the roots and the pieces under `towns/<id>/`): only Bjornheim had chains (12, three pieces: the mead halls and the stave church); the other nine settlements had none in the templates as they stood. Two generator bugs in `tools/towns.py`, both in the Bjornheim family:

- `gable_horns` (the crossed barge boards that rise past the ridge): the tips climb outward, but the two sides faced inward. Now `((1, 'east'), (-1, 'west'))`.
- `bj_stave`, lean-to roof of the gallery ring on the south side: the stairs climb toward the nave wall (north) but faced south. Now `north`.

Everything else was checked against the rule and is right: stoops and porches (`stairs(..., 'north')` at the door's outside cell climb toward the door), the straight flights of `furnish.Flight` (facing = direction of travel), crypt and cellar stairs (they face back toward the surface), roof stairs from `structures.gable`/`gable_line` (low side faces the ridge), wall-run access stairs. `audit_interiors.py` (`dead_stair`), `lighting.py` (landing cells) and `street_pass.py` (landing cleared) already read `facing` as the climb direction, so they needed no change. Result: stRev 0 in every template (also the Bjornheim roots); chains of two that remain are valley and corner stairs where two roof planes meet (checked by eye: dawn ward graves, Vesper opera, Thorn core_b spire).

### Reachability and sealed voids: `tools/voidfill.py` (new, last step of a settlement)

The dungeon agent's `audit_structures.py` has a flood fill (`unrFl`, `unrCh`, `unr%`): every standing cell indoors that nobody can walk to from the open ground, and every chest or barrel with no reached cell beside it. Run on the town pieces it found mostly voids, not rooms: the cavity under every gable, hip and flat deck, hollow wall cores, the space behind a gallery. Nobody can enter them, they are dark, and vanilla mobs spawn in dark cavities. A few were real rooms with furniture cut off from their stair or ladder.

`voidfill.py` works per template, with the flood fill seeded from every open-sky standing cell and every standing cell on the template edge (a wall walk, a stair or a street continues in the neighbouring jigsaw piece), in this order:

1. **Unblock**: gore (bodies, chained skeletons, blood) and small furniture that stands in a doorway, a corridor or a landing and separates a reached cell from a lost one is removed (gore first, furniture only on the third try). Chests, barrels, beds, doors, walls and stairs are never touched. Example: a chained skeleton hung in the corridor between two flights shut in the whole upper floor of a Vesper ward terrace (97 cells).
2. **Connect**: a furnished lost room gets a ladder straight to the floor below or above it (deck at most two blocks thick, backing wall and free cells in front at both ends), or, when it only lies behind one or two blocks of wall on the same level as a reached floor, a two-high archway.
3. **Fill**: a lost clump with no furniture in it is a void; the column of air over each cell is filled with the style's planks (`S.planks`), roof cavities included (the cells of a cavity the generator never wrote are air in the world: the tool treats them so).
4. **Backing**: a ladder whose back cell is air or unwritten gets a plank block there (a ladder drops in game when there is nothing to hang on; `audit_interiors.py` `bad_ladder`).

It is idempotent (a second run changes nothing) and runs after `roof_dressing.py`: `towns.py <id> --no-render`, `city_dressing.py <id>`, `roof_dressing.py <id>`, `voidfill.py <id>`, `lighting.py <id>` last (`street_pass` runs once, inside `city_dressing.py`). `python tools/voidfill.py <id> --list` only reports.

Numbers, per settlement, whole settlement (root plus pieces), before = templates of round 5 with the new tool, after = this pass. `unrFl` counts clumps of four or more cells, `unr%` is the share of indoor standing cells. Two seeds: **dungeon agent** = the tool's own seeds (ground at the template edge only), **town seeds** = the seeds above.

| settlement | unrFl before > after (tool seeds) | unrCh before > after (tool seeds) | unr% before > after (tool seeds) | unrFl (town seeds) | unrCh (town seeds) | unr% (town seeds) |
|---|---|---|---|---|---|---|
| ashen_warcamp | 33 > 11 | 6 > 6 | 7.8 > 5.1 | 32 > 11 | 6 > 6 | 7.7 > 5.1 |
| bjornheim_steading | 25 > 3 | 0 > 0 | 4.8 > 3.3 | 18 > 0 | 0 > 0 | 3.2 > 1.7 |
| cinder_forge_city | 725 > 154 | 17 > 11 | 35.1 > 22.3 | 466 > 21 | 15 > 9 | 21.4 > 5.9 |
| dawn_bastion | 509 > 100 | 17 > 4 | 28.5 > 19.1 | 296 > 6 | 17 > 2 | 16.9 > 6.0 |
| frostfang_lodge | 16 > 8 | 8 > 8 | 6.1 > 5.0 | 15 > 10 | 8 > 8 | 6.0 > 4.9 |
| pale_necropolis | 602 > 164 | 0 > 0 | 38.5 > 29.1 | 281 > 15 | 0 > 0 | 17.5 > 5.1 |
| penitent_fortress | 848 > 164 | 8 > 3 | 37.5 > 24.8 | 506 > 13 | 6 > 1 | 20.8 > 4.9 |
| thorn_capital | 1029 > 193 | 10 > 2 | 34.7 > 21.7 | 641 > 9 | 10 > 2 | 21.0 > 5.8 |
| vesper_castle | 452 > 117 | 12 > 8 | 46.3 > 29.8 | 234 > 32 | 12 > 8 | 29.2 > 10.7 |
| vesper_town | 381 > 40 | 8 > 15 | 22.0 > 16.5 | 259 > 11 | 7 > 0 | 16.1 > 7.4 |

Reading the numbers: with the tool's strict seeds many remaining clumps are upper floors, wall walks and gate rooms whose way in lies in the neighbouring piece (the flood fill sees one piece at a time), so unr% stays at 17 to 30 there; with the town seeds the figure is 2 to 11 %. The chest count with the tool's seeds went from 86 to 57 and with the town seeds from 81 to 36. What is left (observed in the flood fill, causes not yet analysed one by one): about 36 chests in rooms that still have no way in by the town seeds (Frostfang 8, Cinder 9, Vesper castle 8, Ashen 6, Dawn 2, Thorn 2, Penitent 1; Bjornheim, Pale and Vesper town 0). Vesper town shows 15 with the tool's seeds and 0 with the town seeds. They are listed by `python tools/voidfill.py <id> --list`; most are rooms that need a door or stair designed by the building, not an archway. Not done.

Clumps with the tool's seeds went from 4620 to 954 in total (minus 79 %), with the town seeds from 2748 to 128 (minus 95 %): the voids are filled, so the "rooms" that remain are real rooms or wall walks and gate rooms entered from the neighbouring piece.

### Banners and gardens (leftovers of round 5)

- `front_banners` now also on the halls (a second pair on the bays outside the flanking lancets), the log longhouses, the Bjornheim longhouses and mead halls, and the cloisters (south front, every fifth bay between the gate towers). Banners go only where the wall behind is plain and the cell in front free.
- Thorn gardens: rose arches stood only on gardens 24 or more wide; now every third cell from the fountain outward (5, 8, 11) on both arms, as far as the garden goes. Garden east 0 > 4 arches, garden west 4 > 6, the manor district 8.
- `street_pass.py` lamp filler: when no kerb or wall cell within five cells takes a lamp, it searches eleven. Lamp gaps 11 > 10 in the same layout (the last ones sit at piece edges where the lamp belongs to the neighbouring piece).

### Audit, fifth pass (after, all settlements regenerated, voidfill and lighting run)

Floating, blocked chest or door, dead stair, foot blocked, bad ladder, lost, road prop, lamp off, prop door, lamp cluster: 0 in all ten settlements. `lamp_gap` 10 (Penitent 6, Cinder 2, Thorn 1, Bjornheim 1), `dark` 6 (Dawn 3, Thorn 3, all stained-glass nooks of towers that the lighting model sees as lit and the audit does not). `python tools/check.py` and `python tools/check_dungeons.py` pass.

Plan images: [upper floors of a Vesper ward terrace, every floor reachable](gallery/interiors-reach-ward-terraces.png), [Thorn garden with rose arches](gallery/interiors-thorn-garden-arches.png), [Bjornheim stave church](gallery/interiors-bj-stave-church.png).

## Images

Fourth pass: [Dawn chancel](gallery/interiors-dawn-chancel.png), [Penitent refectory](gallery/interiors-penitent-refectory.png), [Bjornheim mead hall](gallery/interiors-bj-mead-hall.png), [Vesper ward houses](gallery/interiors-ward-houses.png), [Thorn court](gallery/interiors-thorn-court.png), [Thorn garden](gallery/interiors-thorn-garden.png), [Pale graveyard](gallery/interiors-pale-graveyard.png), [Ashen camp](gallery/interiors-ashen-camp.png), [Dawn drill yard](gallery/interiors-dawn-drill-yard.png), [Frostfang yards](gallery/interiors-frost-yards.png).

Top-down plans (`tools/plan_view.py`; letters B bed, C chair, T table or counter, K storage, S shelf, L light, F other furniture, D door, H ladder; unmarked coloured cells are other pieces such as benches, pallets or runners). Second pass:

- [Barracks, ground floor](gallery/interiors-barracks.png) (Dawn bastion)
- [Chapel hall](gallery/interiors-hall-chapel.png) (Dawn bastion), [moot hall](gallery/interiors-hall-moot.png) (Frostfang), [opera](gallery/interiors-hall-opera.png) (Vesper)
- [Longhouses](gallery/interiors-longhouse.png) (Frostfang)
- [Foundry](gallery/interiors-foundry.png) (Cinder)
- [War tents](gallery/interiors-tents.png) (Ashen), [cloister](gallery/interiors-cloister.png) (Penitent, ground floor), [mausoleum](gallery/interiors-mausoleum.png) (Pale), [stave church](gallery/interiors-stave.png) (Bjornheim)
- [Market square with stalls and fountain](gallery/interiors-street.png) (Vesper)

First pass: [terraced houses](gallery/interiors-house-ground.png) and [first floor](gallery/interiors-house-first.png), [manor](gallery/interiors-manor.png).

## Known limits and things to look at

- Implemented, not seen in game: candles and lanterns stand on tables, barrels and slabs; whether they all find a sturdy top in the real client is on the test list. Lanterns hung under stairs and roofs and floor lanterns beside walls are new in this pass.
- The light model is an estimate (it ignores sky light and the engine's light-opacity details); the real game may show a few dark corners the audit does not, or the other way round.
- `furnish.LOG` lists the pieces that could not be placed (mostly hutches, clocks and mirrors in crowded parlours). Small rooms are sparser than big ones by design.
- Generated pieces are rewritten by `tools/towns.py`; run `tools/city_dressing.py` (it now runs `tools/lighting.py` as well) and `tools/roof_dressing.py` afterwards for the same settlement. The structure sets were not rewritten (filtered runs).
- Third pass checks: `python tools/check.py` stops at its bloodline coverage assertion (249 `afx_*` rig and texture files of the new bloodlines missing, another author's work) and `python tools/check_dungeons.py` stops with missing `template_pool/dungeons/*` files (another process is rewriting `structure/dungeons`). Neither failure involves the town templates; the audit is the measurable gate for towns.
