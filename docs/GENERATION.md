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

## Fix: spacing between sets (`tools/spacing.py`, `Spread.java`)

Overworld sets get an acyclic ranking, like the Gehena zones, with `exclusions` that include the vanilla sets (villages, outposts, mansions, trail ruins, portals). The radius per pair is the footprint half-size in chunks from the census (90th percentile of the measured boxes), capped at 14. `velvet_caravan` has no vanilla exclusion (it also stands in Gehena); `depths_overworld` is underground.

Surface piece overlaps (everything except vanilla mineshaft and trial chambers), R=260, 2472 vs 2182 starts: **53 before, 5 after**. None of the five is Noctis against a village; they are vanilla ruined portals against vanilla or catacomb pieces, village_snowy against werewolf_den and ember_bastion against sunken_catacombs.

## Gehena (test-only, observed as census)

Measured over 91 starts at R=200 and 6 more seeds: zero piece overlaps, zero box overlaps, nearest start 13 chunks. So the reported "structures overlap in Gehena" is not start against start. What was missing: roughly 85 underground and cave features (lakes, pillars, stalactites, spikes, crystal fields, geodes, springs, deco; ores excluded) had no `noctis:outside_structure` placement and cut through buildings. `tools/gehena_world.py` and `tools/limiar_world.py` now add it. Not verified by screenshot: I did not stage a Gehena capture of one of those features crossing a structure.

## Tools

- GameTest `GroundedTest` (in `PactTest`): flat site accepted with the floor on the ground, gentle slope accepted, 50 block cliff refused, deep coast refused, shallow shore accepted, a pit under a third of the footprint refused, and a registry scan that every surface structure is `noctis:grounded` with `terrain_adaptation: none` except the kept list. `GehenaGenTest` was adapted to the Overworld exclusions.
- Preview scene `genscan` (never shipped): `NOCTIS_SCAN_R=260 NOCTIS_FLOAT=bone_colosseum,hunter_village NOCTIS_FLOAT_N=3 NOCTIS_SHOTS=1 NOCTIS_SEED=26012026 gradlew runClient -PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=genscan`, `NOCTIS_DIM=gehena`, `NOCTIS_TERRAIN=solid`. Prints `NOCTIS GENSCAN START/SUMMARY/PAIR/FLOAT/GROUNDED/REFUSED` lines and takes shots into `run/screenshots`. The FLOAT metric counts solid blocks near pieces with no support path; it also counts natural overhangs and trees on steep ground, so read the shot.
- `python tools/grounding.py --check`, `python tools/gehena_census.py d --seeds 6`, `python tools/emptiness.py` (interior emptiness metric, see INTERIORS_STRUCTURES.md).
