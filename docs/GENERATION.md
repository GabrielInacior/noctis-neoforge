# World generation: grounded structures and spacing

Owner reports (December 2026): big chunks of dirt hanging in the air under castles, and structures overlapping in Gehena. This page records the cause, the fix, how to measure it and what is still open. Status words: **observed** = seen in a real client, **test-only** = GameTest or Python, **not verified** = needs a look.

## Cause of the floating dirt (observed)

Every surface structure was a `minecraft:jigsaw` with `terrain_adaptation: beard_thin`, `beard_box` or `bury`, `project_start_to_heightmap: WORLD_SURFACE_WG` and one absolute `start_height`. Two things combine:

1. The height is sampled at one point (the start). A 100 block wide building is laid flat at that height whatever the ground does below it.
2. The vanilla Beardifier adds terrain density in a 12 block kernel around every rigid piece, whether or not there is ground below. Where the ground is lower (valley, shore, cliff) the density becomes a slab of dirt and stone hanging under the building; where it is higher the pieces sit inside the hill.

Measured on seed 26012026, before: of 25 sites with relief above 24 blocks inside the footprint, bone_colosseum (30,32) had 5818 loose blocks, plague_asylum (100,211) 6677 and (90,-198) 5425, gallows_fort 1040. Sites with relief of 24 or less had none. Screenshots: `docs/gallery/struct-ground-before-*.png` (the asylum shot shows the platform; the colosseum and fort shots show the underside).

## Fix: `noctis:grounded` (`Grounded.java`)

A structure type that wraps `JigsawStructure` and does what the beard pretended to do, with the real ground:

- **Survey.** Before the pieces exist, the ground (OCEAN_FLOOR_WG) is sampled on a grid under every rigid piece rectangle (about 220 samples). The floor is the median ground. The site is refused (`Optional.empty`, the structure simply does not appear there) when the 90th percentile of the fill needed is above `max_fill`, of the cut above `max_cut`, or when more than `max_wet` percent of the samples are water. The biome is checked first, as vanilla does afterwards, so ocean candidates cost nothing.
- **Carve.** A `GroundPiece` placed first clears terrain above the floor inside the footprint plus a `pad` skirt (a cone, one block per block of distance).
- **Fill.** A `GroundPiece` placed last walks every column of the footprint down to solid ground (at most `depth` blocks) with the block that column's surface was made of (grass becomes dirt), or masonry where there is none. No Beardifier is involved (`terrain_adaptation: none`).
- JSON: `type: noctis:grounded`, plus `ground: {layer, max_fill, max_cut, max_wet, pad, depth, quantile, fallback, dry}`. `dry: true` (default false) refuses a start with a liquid column over the ground (WORLD_SURFACE_WG above OCEAN_FLOOR_WG) at the chunk centre or at four points 11 blocks round it, so a camp, den or hold never rises out of a lake or a blood pool; it replaces the retired structure type `noctis:dry_jigsaw` of the realms pass (one placement rule per structure) and is written by `tools/grounding.py` for the eleven holds in its `DRY` set. `tools/grounding.py` converts and maintains 48 structures (run by `tools/generate.py` after `spacing.py`; `--check` fails if a surface structure still uses a beard; `check.py` calls it). Defaults and per-structure limits are in `LIMITS` there. Kept on purpose, with their beard or absolute height: basalt_prison, blood_citadel, bone_basilica, cinder_forge, hunters_last_stand, nyx_sanctum, sunken_cathedral (ocean floor), vesper_blood_shrine, vharn_citadel, void_observatory.
- Cost, honestly: hilly and coastal candidates are refused now, so those structures are rarer. In the R=260 chunk scan, Noctis surface starts went from 467 to 177. Part of that is the spacing change below, part is refusals (reasons printed per structure by the scan: fill, cut, wet). gallows_fort, plague_asylum and drowned_abbey had no accepted site in that window; their limits were raised afterwards (fill 22, cut 16) and not rescanned.

## Real-terrain pass (22/12/2026, branch wt/ground)

The lints above read templates. `tools/ground_probe.py` generates every structure in real terrain and measures the blocks (usage in [TOOLS.md](TOOLS.md)). Status: **measured** by the probe and **observed** in preview screenshots on seed 26012026 (the probe also ran seed 777); not observed in survival play.

Causes found and fixed:

- **Lost tiles.** Two parent jigsaws of the gallows_fort start template had been overwritten (7 of 18 tiles never placed), and tiles with a negative grid index in blood_citadel, bone_basilica and cinder_forge lay outside `max_distance_from_center`. `tools/repair_jigsaws.py` rebuilds both and `check_dungeons.py` checks them.
- **Water and air under the walls.** The fill now follows the real footprint of the templates (not the piece rectangles), puts a pillar under every built column, replaces trunks and canopies already grown there, and banks a natural apron whose width grows with the drop. A wet site is floored at the water line unless it is meant to stand drowned (`max_wet` 70 or more). Ravine corners are refused ("gorge").
- **Trees and hills inside buildings.** Surface structures are placed in the `top_layer_modification` step, after vegetation.
- **Eleven surface jigsaws still on a beard** were converted to `noctis:grounded`.
- **Nether and End.** `ground.anchor: true` keeps the absolute height and builds only the support: a pier to solid ground (through the lava sea), or a tapering crag over the void. bone_basilica was raised from 12 to 23 so its halls stand above the lava sea.
- **Lamps at head height** were hung higher or recessed (`tools/fix_lamps.py`).

Images (seed 26012026): `gallery/ground-before-after.png` (one site per structure and side; placement changed, so the pair is usually not the same spot), `gallery/ground-after-overworld.png`, `gallery/ground-after-realms.png`. Judged honestly: tall banks such as the Gallows Fort cone read as man-made. Limiar sites under dense canopy could not be seen in the shots; their numbers come from the probe only.

Cost (measured by the probe, one machine, seed 26012026, 73 structures present in both runs): generating one site with its surroundings summed to 458 s before and 461 s after, median per-structure ratio 1.00. `PerfTest` was not rerun.

Still open: deep dungeon tiles over caves get no support of their own (the footprint is taken at floor level); several Nether structures are enclosed in netherrack and their chests need digging; the End observatories stand on islands with no bridge; vesper_castle was not found within 900 chunks (before and after).

## Stalls, tents and hung lamps (22/12/2026, branch wt/ground)

The tent slope (`<line>_tent_roof`) climbs one block across its cell. The ridge (`<line>_tent_ridge`) is a low gable and therefore belongs **one block above** the slopes on both sides. The stall generators (`towns.stall`, `wards.py`, `city_details.py`, `road_camps.py`) placed it at the slopes' own height. The blocks rotate and mirror correctly (they extend `HorizontalDirectionalBlock`), so jigsaw rotation was not the cause.

`tools/canopy_lint.py` rejects: a slope not continued upward by a slope, ridge, wall or opposing slope; a ridge without roof on both flanks; a floating tent pole; a canopy group that touches no pole or wall; a hung lamp or chain group, or a lamp post, that nothing holds; a roof of stepped wool cubes; a block id the game does not have (checked against the jar the build unpacks); and a tent model whose edges do not reach its neighbours. It does not judge other roofs: the pyramid and gable tents built of full wool blocks (road camps, caravan) read as closed and were left as they are.

![Stall ridges before and after](gallery/ground-stalls-ridge.png)

![Bjorn stalls, war tents, market and caravan](gallery/ground-stalls-types.png)

**Snow.** The freeze pass, snowfall and `rime_snow` all ask the same question: is the top face of the collision box below full? Our props are boxes, so snow settled over sloped roofs and drew as floating white slabs. `tools/canopy_lint.py` reads the block models and keeps `minecraft:cannot_support_snow_layer` complete. It also rejects snow layers in templates with nothing to carry them.

![Frostfang market before and after](gallery/ground-stalls-snow.png)

Side, ridge and top views in generated places:

![Stalls in the overworld](gallery/ground-stalls-world.png)

![Tents and stalls in the other realms](gallery/ground-stalls-realms.png)

In generated towns (seed 26012026: Vesper Town, Dawn Bastion, Frostfang Lodge, Bjornheim Steading, Ashen Warcamp, Hunter Village) the blocks in the world showed no open roof edge.

## Fix: spacing between sets (`tools/spacing.py`, `Spread.java`)

Overworld sets get an acyclic ranking, like the Gehena zones, with `exclusions` that include the vanilla sets (villages, outposts, mansions, trail ruins, portals). The radius per pair is the footprint half-size in chunks from the census (90th percentile of the measured boxes), capped at 14. `velvet_caravan` has no vanilla exclusion (it also stands in Gehena); `depths_overworld` is underground.

Surface piece overlaps (everything except vanilla mineshaft and trial chambers), R=260, 2472 vs 2182 starts: **53 before, 5 after**. None of the five is Noctis against a village; they are vanilla ruined portals against vanilla or catacomb pieces, village_snowy against werewolf_den and ember_bastion against sunken_catacombs.

## Gehena (test-only, observed as census)

Measured over 91 starts at R=200 and 6 more seeds: zero piece overlaps, zero box overlaps, nearest start 13 chunks. So the reported "structures overlap in Gehena" is not start against start. What was missing: roughly 85 underground and cave features (lakes, pillars, stalactites, spikes, crystal fields, geodes, springs, deco; ores excluded) had no `noctis:outside_structure` placement and cut through buildings. `tools/gehena_world.py` and `tools/limiar_world.py` now add it. Not verified by screenshot: I did not stage a Gehena capture of one of those features crossing a structure.

## Tools

- GameTest `GroundedTest` (in `PactTest`): flat site accepted with the floor on the ground, gentle slope accepted, 50 block cliff refused, deep coast refused, shallow shore accepted, a pit under a third of the footprint refused, and a registry scan that every surface structure is `noctis:grounded` with `terrain_adaptation: none` except the kept list. `GehenaGenTest` was adapted to the Overworld exclusions.
- Preview scene `genscan` (never shipped): `NOCTIS_SCAN_R=260 NOCTIS_FLOAT=bone_colosseum,hunter_village NOCTIS_FLOAT_N=3 NOCTIS_SHOTS=1 NOCTIS_SEED=26012026 gradlew runClient -PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=genscan`, `NOCTIS_DIM=gehena`, `NOCTIS_TERRAIN=solid`. Prints `NOCTIS GENSCAN START/SUMMARY/PAIR/FLOAT/GROUNDED/REFUSED` lines and takes shots into `run/screenshots`. The FLOAT metric counts solid blocks near pieces with no support path; it also counts natural overhangs and trees on steep ground, so read the shot.
- `python tools/grounding.py --check`, `python tools/gehena_census.py d --seeds 6`, `python tools/emptiness.py` (interior emptiness metric, see INTERIORS_STRUCTURES.md).

### Second round (22/12/2026)

| Structure | Chests reached before | After | Note |
|---|---|---|---|
| cinder_forge | 0/68 (two instances) | 34/34 | forecourt |
| blood_citadel | 0 | 73/73 | forecourt |
| bone_basilica | enclosed | 12/12 | forecourt |
| basalt_prison | 0 | 8/8 | forecourt |
| vharn_citadel | 1/28 | 14/14 | forecourt, yards hollowed before the pieces |
| vesper_blood_shrine, hunters_last_stand | 0 and partial | 1/1, 5/5 | forecourt; 11 open cells still hold terrain in the Last Stand |
| end_ossuary, void_cathedral, nyx_sanctum, void_observatory | little or none | all | forecourt and causeway |
| astral_observatory | 0 to 1 of 11 | 10/13 | causeway from the dome door; 3 chests still not reached |
| silver_mine, gallows_fort, lilin_spire | 8/54, partial, 0 | 27/27, 84/84, 1/1 | mostly a weak probe walker (trapdoor hatches, ladders, step heights) |

The "before" figures come from different sites and, for the last row, from a weaker walker: they are not a like-for-like comparison. All "after" figures are one instance on seed 26012026, on foot without digging.

- **Forecourt** (`ground.door`, anchored only): the walking level in template layers above the start piece's bottom (values in `tools/grounding.py`, `DOOR`). Under a ceiling the whole padded box is hollowed before the pieces and netherrack and the like removed again after; over the End it is a rim placed after the pieces that never roofs a lower walkway.
- **Causeway** (`ground.bridge`, `ground.gate`): three wide, end stone bricks and end rods. `gate` names the doorway when the outermost wall is not the way in; if no land lies that way the structure does not generate there.
- **Rarity**: `tools/spacing.py` now fails on a loop of exclusion zones. `dungeons.py` rewrites the giant structure sets, so `spacing.py` must run after it (a loop between `giants_overworld` and `dominions` overflowed the stack during this work).
- Gallery: ![access round](gallery/ground-access.png)

Still open: the Gallows Fort mound still reads as a regular hill; crypt rooms of the Void Cathedral show through the side of the End island; Nether sites cannot be photographed (netherrack all round); the causeways were measured, not looked at from close up.
