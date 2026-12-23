# Performance: method, numbers, budgets

Optimization stage (21/12/2026, branch `wt/opt`; the client half, below in "Client", branch `wt/optclient`). Everything here was measured with the harness below, on one machine, and the order was: measure, fix what the numbers justify, measure again. Where a number is a single run it says so. **Observed** means a number from a run; **inferred** means read from code or from a profile and not proved by a before/after.

## Machine and method

- AMD Ryzen 7 5700X (16 threads), 31.9 GB RAM, 11 to 17 GB free during the runs, Windows 11, JDK 25.0.5, NeoForge 26.1.2.130. Nothing but the Gradle daemon and the test server ran. Heap 3 GB (4 GB for the big sweeps).
- Run to run the same scenario moved by 20 to 30 percent (phase A, plain vanilla crowd: 6.4, 7.2, 8.2 and 10.5 ms mean tick in four runs). Compare ratios and repeat before believing a change. The mod's own share is 3 to 6 percent of a tick, so the whole-tick figures mostly measure vanilla.
- The harness is `src/gametest/java/br/noctis/PerfTest.java`. It is a GameTest of its own (`src/perf/resources/.../perf.json`, added to the run only with `-PnoctisPerf`, so it never counts in the required tests), and every switch is off by default. `Perf.java` wraps the 49 tick listeners (and the network send sites) with a `nanoTime` pair when `-Dnoctis.perf` is set; when it is not set `Perf.w` returns the listener itself, so a normal game pays nothing.
- `tools/perf_report.py` prints every table below from the JSON the harness writes, compares two runs (`--vs`), reads the jar sizes and checks the budgets. None of it needs Minecraft.

```
./gradlew.bat runGameTestServer -PnoctisPerf=live  -PnoctisPerfOut=build/perf/live.json -PnoctisXmx=3G [-PnoctisPerfPop=800,300,48] [-PnoctisJfr=build/perf/x.jfr]
./gradlew.bat runGameTestServer -PnoctisPerf=scale -PnoctisPerfOut=build/perf/scale.json -PnoctisXmx=4G [-PnoctisPerfSteps=nemesis,brain,growth,dimensions]
./gradlew.bat runGameTestServer -PnoctisPerf=gen   -PnoctisPerfOut=build/perf/gen.json -PnoctisPerfRadius=100 -PnoctisPerfStructures=black_cathedral,vesper_city
./gradlew.bat runGameTestServer -PnoctisPerf=memory -PnoctisPerfOut=build/perf/mem.json
python tools/perf_report.py live build/perf/live.json --vs build/perf/live_base.json
```

**Reference scenario (`live`).** 30 mock players on a real connection (so payloads are encoded and counted), 240 vanilla mobs, in four phases of 600 ticks each, first 40 ticks of a phase skipped. A: nobody has a pact. B: 20 players with a pact and 90 Blood Web nodes, `Sim.populate` (9 factions), 200 Denizens, 20 guards, 48 caravans and columns (the cap, `MAX_PARTIES`), 40 Nemeses of which 8 have bodies (1300 ticks). C: an alarm over the town (`NpcBrain.raise`). D: ten players cast an art every 15 ticks. `-PnoctisPerfPop=denizens,nemeses,bodies` scales B (800,300,48 below). Each phase reports p50/p95/p99/max per listener, the sum of all mod listeners, allocation per tick (`ThreadMXBean`), bytes per player per minute per payload id, and heap after GC.

## What was fixed, with the numbers

| # | Finding (observed) | Root cause | Fix | Before | After |
|---|---|---|---|---|---|
| 1 | A 137 ms tick the first time a Nemesis spoke or a dialogue opened (`NemesisBody.onTick` max) | `DialogueScripts.load` read 386 JSON files lazily on the server thread | `DialogueScripts.preload()` on `ServerStartingEvent`, on its own daemon thread (loading is `synchronized`, so a caller that comes first just waits) | max 136.9 ms | max 6.0 ms |
| 2 | Ledger payloads were the largest stream: 27.6 KB per player per minute in phase B | The HUD update (every 10 ticks) and the form update (every 20 ticks, to every tracker) were re-sent unchanged | `Ledger.news`: an update identical to the last one is held back for `REFRESH` = 100 ticks; a new watcher gets the form at once through `PlayerEvent.StartTracking`; maps are cleared on logout, dimension change and respawn | 27 625 B | 7 406 B |
| 3 | `nemesis_plate` 15.3 KB per player per minute | The plate was re-sent twice a second | `NemesisNet.HELD`: unchanged plate is held back 100 ticks | 15 294 B | 3 416 B |
| 4 | `/locate` and chunk generation at a candidate cell of the faction structures cost seconds per chunk | `Grounded` surveyed the ground with one `getBaseHeight` per 220 square blocks at 3.1 to 3.6 ms each (9.7 ms in Limiar), for every member of the structure set, for every candidate chunk | memoised heights; a coarse stride-2 survey first and a full one only when the coarse one is not hopeless (`hopeless`); a multi-height biome pre-check of 9 points before `jigsaw.findGenerationPoint`, which projects a height (3 to 10 ms) before the biome is asked; step area/80 | see table below | see table below |
| 5 | Limiar surface step 39 to 53 ms per chunk, 3 times the Nether's | The surface rules band whole biomes by height with sequences of 93 to 128 `y_above -> block` items, all read by every block below the surface | `tools/surface_balance.py` turns every such sequence into a balanced tree (about 7 comparisons); it checks each rewritten sequence against the original for every y from -64 to 320, and the generators call it | Limiar 39.3 (52.8 first run) ms | 19.3 and 25.1 ms in two runs. Gehena unchanged (16.7 to 15.2 to 17.2) |
| 6 | `NpcBrain.findCoffin` read 7 569 blocks per call, and loaded chunks that were not loaded | plain triple loop over `getBlockState` | skips whole sections whose palette has no coffin (`maybeHas`), uses `getChunkNow` | inferred (40 to 65 ms ticks seen at spawn in the first runs, not isolated) | not re-measured on its own; `NpcBrainTest` still finds the coffin |
| 7 | "Block-attached entity at invalid position: null" for every item frame and painting of `crimson_castle` and `plague_asylum` | the templates cannot carry `block_pos` (it is where the piece lands) | `FrameFix` structure processor (`noctis:frame_fix`) writes the absolute `block_pos` when the piece is placed; the pools of both structures use it (`tools/dungeons.py` writes it for the asylum) | log line per frame | none in a full GameTest run (inferred root cause; the real placement was not observed in a client) |
| 8 | "Unprimed heightmap" in development logs | `GroundPiece.postProcess` asked for `WORLD_SURFACE_WG` on a `LevelChunk` that had not primed it | primes the map first when `hasPrimedHeightmap` is false | log spam | none in the full GameTest run |
| 9 | `DialogueTest` relic check flaked under load | `DialogueQuests.ground` returns null when the chunk two blocks away is not loaded yet, and that chunk loads asynchronously | the test loads the chunk synchronously before the check (the game code is right to refuse an unloaded chunk) | flaky | deterministic (not a proof; it ran clean) |
| 10 | Garlic braid scan looked the item up 1 183 times per 40 ticks per vampire | `Foundry.item("garlic_braid")` inside the loop | hoisted | | |

### Structure search (`gen`, the real `/locate` work: `createStructures` on every candidate chunk of a ring-ordered search, radius 100 cells, seed 20261220)

| structure | dimension | cells to find | total ms before | total ms after | speed-up | position found |
|---|---|---|---|---|---|---|
| ashen_warcamp | limiar | 130 | 47 535 | 7 407 | 6.4x | same |
| bone_colosseum | overworld | 79 | 12 245 | 4 753 | 2.6x | same |
| cinder_forge_city | gehena | 7 | 8 397 | 2 725 | 3.1x | same |
| vesper_city | overworld | 58 | 5 157 | 3 253 | 1.6x | same |
| gallows_fort | overworld | 33 | 4 394 | 1 771 | 2.5x | same |
| arcanum_observatory | overworld | 901 | 3 478 | 2 155 | 1.6x | same |
| frostfang_lodge | overworld | 9 | 3 337 | 1 289 | 2.6x | same |
| bjornheim_steading | overworld | 7 | 2 732 | 1 185 | 2.3x | same |
| winter_lodge | overworld | 78 | 1 651 | 1 208 | 1.4x | same |
| black_cathedral | overworld | 7 | 1 041 | 497 | 2.1x | same |

The staging is an acceptance-preserving filter: all ten structures are found at the same block as before (and in the same number of cells), and `GroundedTest` passes. What is not proved: that no site a player would have accepted is now rejected by the "hopeless" coarse survey on a seed other than the one measured (the margin is `fillP90 > 1.6 x maxFill + 4`, `cutP90 > 1.6 x maxCut + 4`, `wet > maxWet + 25`).

**The 84 to 145 s stall and the 8 GB out-of-memory were not reproduced.** The worst structure of this seed took 47 s before and 7 s after; a rare size-6 structure in a seed where its biome is absent is the case that costs `cells x (candidate cost)` with 40 000 cells at radius 100, which is why the cost per candidate was attacked rather than the data. Data-only changes (spacing, separation, exclusion zones) cannot cut it, because `/locate`'s radius is counted in spacing units. For memory (`-PnoctisPerf=memory`): an empty `ProtoChunk` held by the search is 12.7 KB, so 145 000 candidate chunks held at once would be 1.7 GB; the 13 MB per chunk with a valid start in `mem.json` is the first template load (the template cache is shared), not a cost per start. Whether `/locate` really keeps every candidate chunk until it ends was not checked, and the 8 GB failure remains **unexplained**.

### Dimensions (`scale`, step `dimensions`; wall ms per chunk over 49 chunks with the worker threads busy, so a throughput figure; the overworld of the test server is flat, so the vanilla Nether and End are the references)

| dimension | total | biomes | noise | surface | carvers | features | light |
|---|---|---|---|---|---|---|---|
| the_end (vanilla) | 22 to 26 | 2.0 | 4.3 to 9.5 | 2.3 to 3.3 | 1.6 | 4.0 | 7.2 |
| the_nether (vanilla) | 42 to 50 | 2.4 to 3.0 | 3.6 to 4.2 | 9.2 to 11.9 | 2.1 | 15.5 to 17.4 | 15.3 to 16.7 |
| gehena before / after | 100 / 89 to 110 | 6 | 21.5 | 16.7 / 15.2 to 17.2 | 5.7 | 28.6 | 30.1 |
| limiar before / after | 173 / 128 to 152 | 12 | 16.7 to 21 | 39.3 to 52.8 / 19.3 to 25.1 | 2.5 to 3 | 35 to 65 | 42 to 77 |

Limiar stays three to four times the Nether. A JFR profile of the dimension run (1 946 samples) shows the cost in vanilla code (`NoiseBasedChunkGenerator.doFill`, `ImprovedNoise`, `SurfaceRules`, the light engine); Noctis feature code (`Wonders`, `CaveWorks`, `Forest`) is under 1 percent of the samples. What is left is terrain shape (height 384, `size_vertical` 2, biome count) and is not changed here because it would change the world. Not measured: portal and Threshold travel cost, map and atlas tile work per dimension.

### Server tick, reference scenario (before = `live_base3`, after = `live_v2`; ms per server tick, mean / p95 / max; one run each)

| phase | whole tick before | whole tick after | mod listeners before | mod listeners after |
|---|---|---|---|---|
| A vanilla crowd | 10.5 / 15.8 | 8.2 / 14.8 / 24.1 | 0.44 / 0.98 | 0.36 / 0.81 / 2.7 |
| B Noctis population | 16.9 / 25.2 | 13.5 / 23.3 / 42.1 | 0.95 / 2.27 | 0.63 / 1.82 / 11.5 |
| C alarm | 11.7 / 16.0 | 8.6 / 13.0 / 21.4 | 0.51 / 0.82 | 0.35 / 0.59 / 1.1 |
| D combat | 11.8 / 16.7 | 8.9 / 14.1 / 23.3 | 0.84 / 1.61 | 0.61 / 1.28 / 10.1 |

The whole-tick differences are mostly machine noise (phase A has no Noctis content and also moved 10.5 to 8.2). The honest reading: **the mod's listeners cost 0.35 to 0.95 ms per tick on average and under 2.3 ms at p95 with the reference population, that is 4 to 7 percent of a tick**; the tick itself is vanilla's. Heaviest listeners in B (mean / p95 / max ms): `NemesisNet.plates` 0.065 / 0.55 / 2.2 (was 0.113 / 0.82 / 8.9), `Noctis.tick` 0.064 / 0.40 / 3.1, `Might.tick` 0.067 / 0.41 / 1.4 (was 0.123), `NemesisBody.onTick` 0.025 / 0.09 / 6.0 (was max 137), `Clans.tick` 0.031, `Spellcraft.tick` in D 0.14 / 0.57 / 3.9 (a mean pulled up by casts). Allocation: 2.4 MB per tick (A), 3.8 (B), 2.9 (C), 2.8 (D); heap after GC 326 MB with the whole population.

**Big population (`-PnoctisPerfPop=800,300,48`: 800 Denizens, 300 Nemesis records asked for, 48 bodies).** Mod listeners stay at 0.7 to 1.0 ms mean and 1.0 to 2.1 ms p95, but the whole tick goes to 26.9 mean in B (13.5 with 200 Denizens), allocation to 7.8 MB per tick. A JFR profile of that run puts the cost in vanilla mob ticking: `Level.getEntities`, `hasLargeCollisionShape` and `EntitySection.getEntities` (entity pushing in a 40 x 40 block patch with more than 1 000 mobs, a density a real town does not reach), pathfinding (24 percent of the samples under `PathNavigation`) and villager brains; frames of `NpcBrain` are 5 percent of the samples. 1 000 Denizens packed in one town cost real tick time, but not because of Noctis code. Only 216 Nemesis records existed (the roster fills by need, see below), so the "300 Nemeses" case is covered by the `scale` sweep, not by this run.

### Network (bytes per player per minute, all Noctis payloads, per phase; 30 players)

Produced by `python tools/perf_report.py net build/perf/live_v2.json --vs build/perf/live_base3.json`. `sendTracking` counts one copy per watcher within 128 blocks, and in the harness every player stands in one patch, so form updates are over-counted relative to a spread-out server; the before and after use the same count.

| phase | before | after | main change |
|---|---|---|---|
| B Noctis population | 44 990 | 12 611 | ledger 27.6 -> 7.4 KB, plate 15.3 -> 3.4 KB |
| C alarm over the town | 14 345 | 2 743 | ledger 5.4 -> 1.2, plate 8.2 -> 1.3 |
| D combat | 25 284 | 11 449 | spell_cue 11.1 -> 7.9, plate 9.1 -> 0.6, ledger 3.3 -> 0.9 |

What is still large: `spell_cue` (105 packets per player per minute, 75 bytes the largest; sent per cast to every watcher, left alone because it is event data), `ledger` HUD (150 packets per player per minute in B: it changes for real while 20 players take damage and cast), `might` (53 per minute), `dialogue_view` (a single 1.5 KB payload per dialogue) and `arts` (1.2 KB on a sync). `RealmNet`, `PlaceNet`, `AtlasNet` payloads are sent on request and did not appear in the reference scenario; their sizes were not measured.

### Scale sweeps (`scale`; headless, deterministic; one run, `scale_1.json`)

**Nemesis.** The roster is bounded: the config caps it at 64 per faction (576 persons), `Nemesis.cap()` is at least 22 per faction (198), and it fills by need so it settles near 190 to 230 persons whatever the cap (over 365 simulated days: 189, 192, 208, 216, 214, 216, 216). To measure a full book the harness forces it with `Nemesis.create`.

| persons | daily tick, natural book (mean / p95 / max ms) | daily tick, full book | per-tick check | heap per person | saved (compressed) | pages payload (largest faction) | pages build |
|---|---|---|---|---|---|---|---|
| 198 | 0.061 / 0.14 / 0.81 | 0.033 / 0.15 / 0.26 | 0.001 / 0.0 / 0.25 | 0.8 to 1.2 KB (one run read -6.5 KB: GC noise) | 16.5 KB | 5.8 KB | 1.9 mean, 10 first call |
| 575 | 0.013 / 0.04 / 0.10 | 0.034 / 0.10 / 0.25 | 0.001 / 0.0 / 0.08 | 0.8 KB | 39.0 KB | 15.0 KB | 1.3 / 1.5 |
| 1 008 (forced, over the config cap) | 0.017 / 0.05 / 0.12 | 0.039 / 0.10 / 0.13 | 0.001 / 0.0 / 0.20 | 0.8 KB | 62.9 KB | 19.4 KB | 1.4 / 2.1 |

The daily tick is one faction per second at most, 9 per day, so even 1 000 persons cost 0.04 ms mean. Saved size is about 62 bytes per person compressed. The pages payload grows with the roster (19 KB for the largest faction at 1 000); it is sent on request when the Clans screen opens or refreshes, not on a timer. The first call of `NemesisNet.pages` costs 10 ms (class loading). Not changed: nothing here justified a fix, so there is no Nemesis code change except the plate dedupe. The 8 bodies in the reference scenario cost `NemesisBody.onTick` 0.025 ms mean; 48 bodies in the big run cost 0.069 / 0.44 / 9.2 ms, so body cost is roughly linear and small. Pathing and LOD of the bodies were not profiled separately.

**World brain.** Headless, `r.step` with the brain's four cycles, three days. Population is capped by design: `MAX_SETTLEMENTS` 512, `MAX_PARTIES` 48, so "1 000" is not reachable.

| settlements | influence (every 100 ticks) mean / p95 / max | economy (1 200) | diplomacy (1 200) | alloc per tick | realm saved | brain saved |
|---|---|---|---|---|---|---|
| 50 | 0.114 / 0.19 / 1.9 | 0.35 / 0.63 / 3.0 | 0.19 / 0.40 / 0.50 | 24 bytes | 2.6 KB | 12.5 KB |
| 200 | 0.42 / 0.50 / 4.4 | 0.26 / 0.67 / 1.0 | 0.18 / 0.40 / 0.94 | 28 bytes | 6.7 KB | 47.8 KB |
| 512 | 0.84 / 1.27 / 3.0 | 0.59 / 0.94 / 3.6 | 0.42 / 1.12 / 1.3 | 46 bytes | 14.6 KB | 104 KB |

Cycles are spread by design (`Realm.cycleAt`: 100@61, 1200@733, 1200@907, 600@397, 400@151, the brain's at 3, 17, 211, 411), so no two land on the same tick. In the live run the parties cycle costs 0.9 to 1.3 ms with 48 parties (max 2.2 to 3.7) and runs every 100 ticks. Influence is linear in settlements (about 1.6 ms per 1 000 would be the extrapolation; the cap is 512). No fix was justified. Parties' bodies and the Raids code look at `l.players()` of the party's own dimension, so a dimension with nobody in it spawns no bodies and loads no chunks (**inferred from the code, not measured**); the brain ticks once, off the overworld clock, and only touches data in other dimensions.

**Saved data over 365 simulated days** (compressed NBT; the Sim world with 50 settlements, Nemesis at the default cap): the realm book grows from 2.7 KB to 11 KB and plateaus by day 90 (its chronicle is capped at 600 entries, whispers 96, holds 512); the brain book stays at 16 to 18 KB; the Nemesis book goes from 10.8 KB to 19.6 KB and flattens (chronicle capped at 200). All three are bounded. `PlaceNames` (4 096 places), `QuestData` (2 048 books), `AtlasData` (4 096 players, 64 seen each), `Raids` are capped in code; their worst-case sizes were **not measured**.

**Nemesis depth round (22/12/2026, headless GameTest, `PerfBudget` and `NemesisDepthTest`).** Saved Nemesis book over 365 simulated days: 31.7 / 33.4 / 34.7 / 33.1 KB at days 100 / 200 / 300 / 365 (it was 19.6 KB before the relations graph, 14 beats and 3 quotes a person and the temperament fields; it plateaus because edges are capped at 240, beats at 14, quotes at 3 and the chronicle at 200). One faction-day 0.012 ms; a simulated year of 9 clans 116 to 150 ms. The graph of a full book (392 edges) is read in 0.44 ms, one clan's page of edges cut to what the player knows in 0.57 ms (at most 90 links and 24 outer persons in the payload), a recall composed in 16 us. Nothing ticks per frame: the graph is built when the Clans screen asks, bonds change once a day, the temperaments are derived, not stored. The depth budgets were added to `PerfBudget` (graph under 40 ms, clan page edges under 40 ms, recall under 0.4 ms).

## The people of the towns (22/12/2026, branch wt/people)

What keeps them cheap: a town wakes when a player is within 80 blocks of its edge (asleep beyond 128), at most 260 townsfolk a level, made at most 2 a tick and removed beyond 96 blocks from every player; a body with nobody within 24 blocks (posed at its station) or 56 (otherwise) has no AI (`isEffectiveAi` false, the order expires in 45 ticks); townsfolk have no memory and no entity scans of their own, think every 2 s and ask for a path at most every 3 s (15 s when there is none); the town's blocks are read once, about 1.2 ms a tick, one town at a time; the population pass runs once a second. Townsfolk, keepers and extra guards are never saved. Measurements are in the table below; budgets are enforced by `PopulaceTest` (four towns ticked by hand under 25 ms a tick, the population pass under 40 ms a second).

| measurement | result |
|---|---|
| `PopulaceTest`, four built towns, 440 bodies, every one ticked by hand | 7.67 ms a tick awake, 3.32 ms dormant (4.11 and 1.15 with 376 bodies in an earlier run on the same machine) |
| the same, population pass | 1.56 ms a second |
| preview client, generated world, one town at a time (49 to 68 townsfolk plus 10 to 27 residents and 4 to 8 guards) | whole server tick 3 to 12 ms (one reading of 25 ms right after arriving at the first town); the population system 0.15 to 0.7 ms a tick on average |
| longest single tick of the population system | 9 to 40 ms across the timed runs of the second round (26 to 95 ms in the first; 154 ms before the flood fill left the server thread) |

The longest ticks are the ones after arriving; what exactly costs most in them was not profiled. Not measured: several generated towns awake at once in a client, a dedicated server, two players.

## Budgets

Enforced in two places. `PerfBudget` (GameTest, run inside the required `pactos` test, thresholds about 40 times the quiet-machine figure so only a real regression fails): a full Nemesis book (daily tick worst under 400 ms, mean under 40 ms, per-tick check mean under 0.4 ms), the brain at 512 settlements for two days (worst cycle under 400 ms, mean under 0.4 ms per tick), a repeated HUD payload is held back until it changes or the refresh comes, the dialogue scripts load. `python tools/perf_report.py budget live.json scale.json` checks the percentiles of a harness run against these (exit 1 when broken):

| budget | limit | measured (reference) |
|---|---|---|
| all mod listeners, mean per tick | 2.0 ms | 0.35 to 0.63 |
| all mod listeners, p95 per tick | 5.0 ms | 0.59 to 1.82 |
| Noctis.tick, Might.tick, NemesisBody.onTick, NemesisNet.plates p95 | 1.5 ms | 0.09 to 0.55 |
| Spellcraft.tick p95 | 2.0 ms | 0.57 |
| WorldBrain.onTick p95 | 1.0 ms | 0.03 |
| AtlasServer.tick p95 | 0.5 ms | 0.04 |
| Nemesis daily tick, full book, p95 | 3.0 ms | 0.10 to 0.15 |
| brain influence / economy / diplomacy cycle p95 at 512 settlements | 4 / 6 / 4 ms | 1.3 / 0.9 / 1.1 |
| network, all payloads | 20 000 B per player per minute | 2.7 to 12.6 KB |

## Sizes (`python tools/perf_report.py sizes`)

The jar is 76.2 MB, of which 46.5 MB is `assets/noctis` (sounds are 28 MB of Ogg and do not compress) and 22.1 MB is `data/noctis/structure` (969 templates, 61.6 MB uncompressed, deflated 2.8x); classes 2.7 MB, loot tables 0.43, worldgen 0.42. `lang/en_us.json` and `pt_br.json` are 2.8 MB each raw and about 0.8 MB each in the jar (25 924 keys). The 41 textures at 512 x 512 are 21 KB each on disk (874 KB in all, the largest PNG is `boss_seraph.png`, 181 KB); the "1 MB each" is the GPU copy, 19 boss textures are 19 MB of video memory when all are loaded, and entity textures load when an entity first renders. Nothing here was shrunk: the structure NBT is already deflated by the jar, the sounds are already Ogg, no PNG optimiser was available on the machine, and a palette or quantisation change to the art was not justified by a measurement. Noise-settings JSON grew (`limiar.json` and `gehena.json` doubled their `y_above` conditions to make the trees); the jar did not change measurably (76.4 to 76.2 MB). Startup, reload and client memory are in "Client" below.

## Client (frame cost, allocation, startup; branch `wt/optclient`, 21/12/2026)

Measured first, fixed second, measured again, like the server half. **Observed** is a number from a run, **inferred** is read from code or a profile.

### Method and machine

- Same machine as above (Ryzen 7 5700X, JDK 25.0.5, NeoForge 26.1.2.130), one preview client at a time, GUI scale 3, particles ALL, 1280 x 800 window, vsync off. The machine was shared with other agents: three runs of each state, the figure is the median of the runs, and the unchanged HUD code moved by 10 to 25 percent between the before and after sets (the table "unchanged code" below shows it), so only ratios far outside that mean anything. The after sets were taken in the noisier stretch, so they are, if anything, pessimistic.
- The harness is `PerfShowcase` and `PreviewPerf` (`src/preview`, never in the jar; commands in docs/TOOLS.md). Per phase it drops 60 frames of warm-up and records at least 400 frames: CPU time and allocation (`ThreadMXBean.getCurrentThreadAllocatedBytes`) of each screen's extraction of the draw list (`ScreenEvent.Render`), of each Noctis HUD layer (`RenderGuiLayerEvent`), of the client tick, of the whole frame from one frame start to the next (`period`, which includes the game's GUI renderer and the world) and the render thread's mean CPU per frame (`thread cpu`). The capture window is never focused and the game caps such a window at 30 fps (the inactivity limit), so the harness lifts that limit and the figures are CPU time, not fps. GPU time was **not** measured.
- Everything the harness could not time with an event was profiled with JFR (`-PnoctisJfr`, `settings=profile`, 2 500 frames of the four screen groups, 8 943 render-thread samples before).

### Finding (observed, JFR before any change)

`GuiRenderState.hasIntersection` was **48.9 percent of the render thread's own time**, and `UiKit.panel` (now `UiKit.part` and `UiKit.window`, docs/UI.md) 43.1 percent of its inclusive time (WebScreen 21.2, ClansScreen 16.3, JournalScreen 15.2, GuideScreen 10.9). In 26.1 a screen only *extracts* a draw list; each element added to it is put above the highest earlier element of its stratum that it overlaps, which means comparing it with every earlier element of the stratum until one overlaps. Elements that touch but do not overlap never find one, so the cost of a stratum is quadratic in its element count. `UiKit.panel` drew a 9-slice panel as one 16 x 16 `blit` per tile (a full-screen panel is about 400 elements, a Clans or Journal frame several panels), and the Web, the map icons and the minimap added hundreds of one-pixel fills to one stratum. Next in the allocation profile: `T.key` (hash, two regular expressions, `toLowerCase`, `split` on every `TC.s` call, 9.0 percent of allocation), a fresh `Identifier` per tile (`UiKit.tex`, 5.2 percent), `Pattern.compile` in `Guide.strip` (3.2 percent), and about 8 KB of vanilla GUI element records per frame in the compass.

### What was fixed

| # | Change | Why it is safe |
|---|---|---|
| 1 | `PanelBake`: each panel (sheet, style, width, height) is composed once from the same tiles into one `DynamicTexture` and drawn with one `blit`; at most 16 MB (counted twice, CPU and card) with least-recently-used eviction, a delayed release of evicted textures (the draw list of the frame in progress may still name one), dropped on every resource reload (`AddClientReloadListenersEvent`). A panel under 16 pixels, over 524 288 pixels (a full-screen panel at GUI scale 1 in a 1280 x 800 window) or with an unreadable sheet is drawn as tiles, with the strata of change 2, as before. | Pixel for pixel the same copy rules as the tile loop; verified by screenshot diff (below). |
| 2 | `g.nextStratum()` every 8 to 24 elements in the Web (links, nodes, the minimap), the map (icons, rings, the chrome) and in the tile fallback of the panel. | A later stratum is drawn above an earlier one, which is the order the elements were drawn in; non-overlapping elements have no order. |
| 3 | `T` keeps the key, the leading colour codes and both escapes of every English text (`DERIVED`), and the resolved string of every argument-less text per `Language` instance (`Resolved`, dropped when the language changes or the resources reload); `T.format` no longer builds a `Matcher`. | `PerfBudget` checks the formatting rules (`%s`, `%1$s`, `%%`, a bare `%`, `%5d` left alone, a leading `§7`) and a 200 000-call timing. |
| 4 | `UiKit.tex` and `WebScreen.tex` cache their `Identifier`s. | |
| 5 | `GuideScreen`: the page order is built once per index (it was rebuilt every frame, twice), titles are cached per language (`Guide.title`), the search haystack is read about a millisecond per frame while the book is open instead of in the frame of the first key, `Guide.strip` uses compiled patterns. | A search typed before the haystack is complete reads the rest at once. |
| 6 | `ClansScreen`: faction names and initials once per language (they were resolved and split by regex for every faction in every frame). | |

### Result (observed; medians of three runs, before = `b1..b3`, after = `n1..n3`; atlas: four before runs, two after)

Screen extraction is the Noctis code's own cost per frame. "Thread CPU" is the render thread's mean CPU per frame over the whole phase (world, GUI renderer and all), "alloc" the allocation of the whole frame.

| screen / state | extraction us | extraction p95 us | thread CPU us/frame | alloc KB/frame |
|---|---|---|---|---|
| Blood Web, level 1, zoom 1 | 246 -> 153 | 321 -> 229 | 893 -> 894 | 377 -> 307 |
| Blood Web, level 1, whole web in view | 1 282 -> 264 | 1 500 -> 441 | 1 905 -> 1 039 | 418 -> 367 |
| Blood Web, level 90, zoom 1 | 449 -> 144 | 520 -> 262 | 893 -> 744 | 380 -> 310 |
| Blood Web, level 90, whole web in view | 1 269 -> 274 | 1 373 -> 403 | 1 799 -> 804 | 447 -> 393 |
| Blood Web, level 90, build summary open | 1 485 -> 268 | 1 640 -> 419 | 2 083 -> 1 059 | 846 -> 570 |
| Arts screen | 1 458 -> 188 | 1 648 -> 283 | 2 036 -> 777 | 581 -> 338 |
| Clans, Order (the pyramid, entity portraits) | 2 305 -> 1 548 | 2 715 -> 2 365 | 4 128 -> 3 481 | 1 028 -> 749 |
| Clans, File | 1 357 -> 270 | 1 532 -> 459 | 1 982 -> 819 | 762 -> 439 |
| Clans, Land (and Feuds, Chronicle) | 870 -> 35 | 999 -> 51 | 1 333 -> 424 | 441 -> 185 |
| Journal, Active | 1 481 -> 61 | 1 664 -> 87 | 2 071 -> 489 | 594 -> 307 |
| Journal, other tabs | 742 -> 24 | 868 -> 41 | 1 113 -> 402 | 337 -> 142 |
| Guide, a page open | 779 -> 132 | 996 -> 237 | 1 352 -> 731 | 493 -> 330 |
| Guide, search results shown | 789 -> 137 | 906 -> 250 | 1 334 -> 722 | 570 -> 408 |
| Atlas map, relief, still (medium) | 1 408 -> 311 | 1 623 -> 499 | 2 782 -> 2 838 | 855 -> 714 |
| Atlas map, relief, turning (medium) | 1 568 -> 382 | 1 897 -> 670 | 3 308 -> 3 716 | 912 -> 781 |
| Atlas map, relief, still (high) | 1 322 -> 306 | 1 492 -> 545 | 2 600 -> 3 053 | 843 -> 699 |

Reading it: every panel-heavy screen's own cost fell to 4 to 30 percent of what it was, and the whole frame's CPU fell by 15 to 65 percent where the screen was a big share of it (Journal 2.07 -> 0.49 ms, Arts 2.04 -> 0.78 ms, Clans Land 1.33 -> 0.42 ms, Guide 1.35 -> 0.73 ms). **Not improved:** the Web at normal zoom (it is mostly the world behind it), the Clans pyramid (3.5 ms per frame, see below) and the map's whole frame, where the 0.9 to 1.1 ms saved in extraction is inside the noise of the 2.6 to 4.2 ms the map's own renderer and the world cost (before 2.6 to 3.3 ms, after 2.8 to 4.2 ms in the runs with the machine busy; the HUD layers, which were not touched, were 10 to 40 percent slower in the same runs). Allocation per frame fell by 15 to 60 percent; what is left is mostly the game's own element records (the allocation profile before the change named `Matrix4f`, `TextureSetup`, `BlitRenderState`, `Matrix3x2f`, `ScreenPosition` and `ScreenRectangle` as the biggest classes; the allocation profile was not repeated after), which only fewer elements can reduce.

**Behaviour.** Screenshots of seven screens (Web level 1 and 90, Arts, Clans Order and Land, Journal, Guide) and of the map were taken before and after with the same harness and compared pixel by pixel: Arts, Guide and Web level 90 are **identical (0 pixels differ)**; Clans differs only in the world behind it (sky and clouds, 12 000 pixels, at most 18 of 255); the Web level 1 shot differs only in the pulsing "next up" rings (they read the wall clock, so no two shots agree), the Journal only in its quests (they are drawn at random for every run). The map cannot be compared that way (its camera drifts and the pointer rests on a different marker each run); by eye the plates, icons, labels, tabs and rail are the same. Side by side: [docs/gallery/client-opt-before-after-2026-12-21.png](gallery/client-opt-before-after-2026-12-21.png) (before left, after right).

### Unchanged code, for the record (observed; medians of three runs)

| what | median us | p95 us | alloc KB | note |
|---|---|---|---|---|
| compass layer, 64 marks and the world marks | 9 to 11 | 15 to 24 | 8 to 11 | 8 KB per frame are the game's element records (13 slices x 4 elements); no change made |
| world marks layer | 0.3 | 0.6 | 0.1 | |
| vitality layer | 5.5 to 6.7 | 9 to 15 | 3.8 | |
| Might layer (aura, threat, third person) | 5.0 to 6.2 | 8 to 13 | 4.8 to 5.6 | text cached already |
| Nemesis plate layer (nothing in sight / a Nemesis in sight) | 0.3 / 9.4 | 0.5 / 12.6 | 0.1 / 9.7 | |
| quest tracker layer (five followed quests) | 10 | 17 | 14 | |
| all HUD layers together | 82 to 94 | 134 to 174 | 57 | 0.5 to 1 percent of a 10 ms frame |
| client tick while casting an art every 8 ticks (7 live cues, 2 460 particles at the peak) | 1 235 to 1 443 | 1 678 to 2 208 | 581 | max 3.6 to 6.9 ms; the budget of 320 particles per tick is respected, and the time is the game's own particle engine (inferred, not profiled separately) |
| Guide: building one page (parse, layout), all 249 pages in turn | 2 610 | 6 800 to 8 170 | 305 -> 203 | cold; the second visit is 2 094 / 6 249 because the layout is not kept across pages |
| Guide: first key typed (rebuilds the whole search haystack; forced in the harness) | 12 740 -> 6 825 | | 13 752 -> 3 560 | now read ahead during the first frames, so a real first key costs the 0.47 ms of any other key |
| Guide: later keys | 438 to 468 | 917 to 950 | 39 -> 21 | |

### Atlas map and compass (observed; the figures of docs/ATLAS.md section 10 hold)

The compass and the world markers cost 9 to 14 us and 0.2 us per frame with 64 marks (steady, as measured before). The map's extraction (chrome, the icons, the rings, the labels) was 1.3 to 1.6 ms of which `drawMarkers` and `icon` were 21 and 12 percent of the render thread in the profile; it is now 0.31 to 0.40 ms. The 3D relief and its tile baking run outside the extraction and were not changed (`MapRenderer` 0.9 percent of the render thread). Map tile and mini model memory, the label declutter and the pump are as in docs/ATLAS.md.

### Startup, reload and memory (observed, three runs; the harness opens a world in the preview client)

| | before | after |
|---|---|---|
| JVM start to the first tick, loading overlay gone | 17.0 to 17.2 s | 19.4 to 20.4 s in the busy stretch (not a change in the code path; the heap and the reload are the same) |
| heap after a full GC, in a world | 454 to 456 MB (3 GB limit) | 454 to 456 MB |
| resource reload, same language / pt_br / en_us (reload plus the screen re-init) | 3.6 / 2.7 / 2.3 s | 4.0 / 2.9 / 2.5 s (noise: the vanilla listeners are 95 percent of it) |
| resident textures at that moment | 37 textures, 107.6 MB: 15 atlases 78.8 MB (blocks 4 096 x 2 048 with 5 mip levels 43.6 MB, items 2 048 x 1 024 8 MB, armor trims 8, particles 8, GUI 4) | same |
| blocks / items registered | 2 251 / 3 276, of which Noctis 1 083 / 1 770 (48 and 54 percent) | same |

A reload logs, per listener, how long it took (the harness turns that on): `ModelManager` 13 167 tasks, 5.5 to 11.5 s of task time; `AtlasManager` 6 327 tasks, 2.4 to 4.2 s; `TextureManager` 0.5 to 0.9 s; `FontManager` 0.3 to 0.7 s; `SoundManager` 0.2 to 0.4 s; the JEI listener 0.1 to 0.5 s; the whole reload finishes after 1.1 to 2.4 s of wall time with 0.4 to 1.0 s of **blocking** time on the main thread. Noctis registers no reload listener of its own except the one new `panel_bake` listener (a few microseconds); its cost in the vanilla listeners is its assets, about half of the models and sprites by count (**inferred** from the block and item counts, not measured per namespace). The disk holds 1 425 entity textures (1 222 of 256 x 256, 38 of 512 x 512, 156 of 64 x 32); they load on first use, so they are not in the 107.6 MB above, and all of them resident would be about 340 MB of card memory (**inferred** from the sizes, not measured). Text caches on a language change: `T` and `Guide` rebuild their caches the first time a text is asked for in the new language; the first 100 frames of the Web and the Guide after switching to pt_br or en_us cost the same extraction as the steady frames (observed after the changes: Web 0.43 ms, Guide 0.18 ms; before: 0.48 and 0.74 ms), so the one-time cost of refilling the caches is not visible in a frame.

### What was not changed, and why

- **Clans, Order tab: 3.5 ms of render thread per frame (after).** Every known Nemesis card draws its entity through `InventoryScreen.renderEntityInInventoryFollowsAngle`, one offscreen entity render per card per frame (20 or more cards), which is the game's picture-in-picture path and a full entity submit each. The pose is fixed, so a card could be rendered once into a texture and reused until its look changes; that changes the drawing path of the screen and was not done here.
- **Guide page build (2.6 ms median, 6 to 11 ms worst).** Font wrapping of every block of the page (`Font.split`), not the parse. The layout is dropped when another page opens. Caching laid-out pages (they are cheap in memory) or laying out the previous and the next page in the idle frames would hide it; not done, because a hitch of one to three frames when turning a page is not what a player complains about.
- **Spell cues.** Within their budget (320 particles per tick at "All"); the client tick spends 1.2 to 1.4 ms with seven cues alive, of which the particle engine is the larger part. Not profiled separately.
- **GPU time, input latency, texture upload stalls, the world renderer.** Not measured: the harness is a CPU clock around the extraction plus a thread-CPU mean.

## Final round (22/12/2026, branch wt/opt3)

The last pass, asked to be measured first and to keep every behaviour. One machine, one run each unless the cell says "median of N"; **observed** is a number from a run, **inferred** is read from code or a profile. The honest summary: the numbers the first two passes left were already small, so most of this round was measuring what remained, and **three of the five candidate changes did not pay and were not kept**.

| system | before | after | how measured | what remains |
|---|---|---|---|---|
| Chunk generation, Limiar (121 chunks, ms per chunk, all statuses) | 102.5 (median of 3; surface 19.1, noise 17, features 23.7, light 27.5, biomes 10.6) | **unchanged** (two changes tried, both exact, neither faster) | `PerfTest` `dimensions`, `-PnoctisPerfDimR=5`, alternating before and after runs, plus a JFR of the same run | Light (27%), features (23%), surface (19%) and noise (17%) are vanilla code on a 384-block world; Noctis features are about 4% of the samples (`Wonders`, `Forest*`). |
| Chunk generation, Gehena (same method) | 70.5 (median of 3; surface 14.7) | **unchanged** | same | same |
| Surface rules, biome tests grouped into a union guard and a balanced tree (`tools/surface_balance.py`) | surface 17.9 ms (JFR share 27.9%) | 19.4 ms (29.5%): **rejected, reverted** | JFR plus wall time, SURFACE block hash identical before and after in all four noise dimensions | `LazyCondition.test` + `TestRule` stayed 292 -> 288 samples: the cost is the number of rules met per stone block, not the shape of the biome test. |
| A chunk generator whose surface stage reads the nine biome chunks from an array (`BiomeManager.withDifferentSource`), as a registered `noctis:noise` type | JFR put `BiomeManager.getBiome` -> `WorldGenRegion.getChunk` at 8.9% of all samples | Limiar 102.5 -> 102.9, Gehena 70.5 -> 68.8 (median of 3, alternating): **no measurable change, rejected, removed** | block hashes (SURFACE and FULL) identical to the vanilla generator for both dimensions; wall time per status | The JFR share was the cost of reaching the biome through the surface rule, not of the region lookup. |
| The harness itself | block hashes of one build differed from run to run | **deterministic** | the area generated in `dimensions` was placed by the order of `server.getAllLevels()`, which is not stable; it is now placed by the dimension name. Hashes of the same build now match across 6 runs (Limiar `5fe0a919`, Gehena `7e4c32fc`, SURFACE and FULL) | A change to worldgen can now be proved exact with `blocksHash_*` in the JSON. |
| Server tick, 30 players + 240 mobs, Noctis population (B) | 14.68 mean / 22.8 p95 / 37.1 max ms; mod listeners 0.758 / 1.91 / 9.94 | 15.00 / 23.1 / 34.2; listeners 0.737 / 1.90 / 10.6 | `PerfTest live`, 560 to 1 260 ticks a phase; run to run the whole tick varies about 3% | Within noise. The mod is 3 to 8% of a tick; the rest is vanilla. |
| Server tick, 800 denizens + 300 Nemeses + 48 bodies (B / C / D) | 27.8 / 20.8 / 20.2 ms; listeners 1.21 / 0.88 / 1.22 | 27.4 / 21.5 / 20.1; listeners 1.10 / 0.77 / 1.03 | same, `-PnoctisPerfPop=800,300,48`, JFR of the base run | Of 3 949 server-thread samples 8.4% have a Noctis frame; the largest is `NpcBrain$GoToSlotGoal.start` (the A* search) at 3.2%, the next is under 0.5%. |
| Residents' path searches (`NpcBrain.GoToSlotGoal.start`), **newly measured** | not timed | 1.15 to 1.22 ms per tick in B and C (0.6 to 0.8 in D), 9 000 to 10 000 starts per run, so about 0.3 ms and 3 starts per tick | new section `>NpcBrain.moveTo` | The largest cost this mod owns at this population (4% of a tick). A cap of 2 starts per tick halved it by delaying or dropping walks and was **not kept** (it changes what residents do); a cap of 4 changed nothing. Not fixed. |
| Nemesis plate over a head (`NemesisNet.plates`, every 10 ticks for each player near a Nemesis) | built the whole card (memories, "seen where", dossier, mole file) to read six fields | a lite card: **14.9 us -> 0.72 us per card** (5 357 -> 259 us for 359 cards, 21x) | `PerfBudget`, median of 9, also checks the lite card says the same as the full one | In the live run the plate total is unchanged (0.061 -> 0.059 ms mean) because the packet dominates it: new sections show scan 0.013, card 0.007 (was inside the 0.061), send 0.030 (part of that is the harness counting bytes). |
| First Story step of a player | 2.3 to 5.3 ms (max of the phase) | the tables and the delivered list are built on the dialogue preload thread; **spike still seen** in the live harness (2.3 to 3.7 ms) | new sections `>Story.step`, `>SceneTalk.parley`, `>SceneTalk.due`, `>SceneTalk.wander` | The harness may not run the preload; whether the spike is the list or something else in `sync`/`SceneTalk.calm` is **not proved**. `SceneTalk.parley` (an entity scan every 10 ticks per player) is 0.033 to 0.047 ms mean, p99 0.9 ms. |
| Saving | not measured | Nemesis book 1.1 / 2.1 / 2.6 ms for 20 / 46 / 71 KB (198 / 575 / 1 008 persons); Realm 0.25 to 0.55 ms (2.6 to 14.6 KB); brain 2.7 / 7.1 / 12.8 ms (12 / 48 / 104 KB at 50 / 200 / 512 settlements) | new `encodeMs*` fields of `PerfTest scale` (median of 7) | Nothing to fix: a save is every five minutes. `PerfBudget` now holds the Nemesis book to 100 ms and 400 KB. |
| Clans, Bonds tab (240 edges; screen extraction, median) | 278 us, 362 KB allocated per frame | **217 us, 249 KB** (0.78x, 0.69x) | `-PnoctisClientGroups=bonds`, screen diff of the same scene | The faces are entity renders in the game's GUI renderer: the frame is 1.9 ms, of which the screen is 0.2. Not cached (a cached entity image needs an off-screen target per face). |
| Path screen, doctrines tab | 207 us, 358 KB | **161 us, 278 KB** (0.78x) | `-PnoctisClientGroups=path` | other tabs unchanged within noise (0.9 to 1.1x). |
| Wrapped text of the screens | `font.split` of the same strings every frame in Clans, Path, Arts, Grimoire | one cache (`UiKit.split`, 600 entries, cleared on reload) | same runs | Journal, Guide, Dialogue and Codex still wrap per frame or per build. |
| Pixel check of the client changes | | screenshots of `bonds.still`, `bonds.focus`, `path.tab0/2/4`, `clans.tab0/2` before and after | `-PnoctisClientShots=<prefix>`, difference per pixel | Everything differs by at most 24 in a channel except one 57 x 21 pixel number (a live stat on the Path sheet: "37.3" against "7.5", not text layout). The background of the preview world moves between runs, so a diff of zero is not available for the Clans screens. |
| `WorldBrainTest`, `NpcBrainTest` budgets | a single 6 000-tick average against 0.4 ms (it flaked once) | the quietest of three runs counts; the thresholds are unchanged | the games' own timers | The budgets still say 0.4 ms; the quiet figures are 0.0055 and 0.019. |

### What the round added to the harness

- `-PnoctisPerfDimR=<radius>` (default 3) sets the side of the area `dimensions` generates, `2r+1` chunks; every level reports `worldSeed`, `blocksHash_minecraft:surface` and `blocksHash_minecraft:full` (the FULL hash leaves out the outer two rings, which are decorated or not depending on thread timing), and `surfaceChunks` (a hash per chunk, to find which chunk differs).
- Perf sections `>SceneTalk.*`, `>Story.step`, `>NpcBrain.moveTo`, `>NemesisNet.plates.scan|card|send`; `PerfTest scale` writes `encodeMsNemesis`, `encodeMsRealm`, `encodeMsBrain`.
- Client: `-PnoctisClientGroups=bonds,path` (not in the default list), `-PnoctisClientShots=<prefix>`.
- `PerfBudget`: the Nemesis book is written in under 100 ms (median of 7) and under 400 KB; the lite card equals the full card on every field a plate reads and costs less; the delivered story list is built once. Budget code that timed a single worst sample now takes medians or the quietest of several runs where it can.

### Instrumentation overhead

A wrapped call costs about 45 to 50 ns (two clock reads). The ten per-entity-tick listeners are called 2.8 million times each in the large run, so their "mean per tick" is mostly the wrapper. Their real cost is about 5 ns a call.

### Not changed, and why

- `ArmourGlow` per worn piece: the string building per submit is a registry lookup and three concatenations, under 0.3 us a piece, **inferred**, not measured in a scene; the submits themselves are what draws.
- Language loading (28 023 keys, nine files), startup (`jvm_to_ready_ms` 26.8 s in the development client, 465 MB heap after a GC, atlases 78.8 MB): re-read from the harness, no change was justified by a measurement.
- Large JSON: `lang/en_us.json` and `pt_br.json` are 3.0 and 3.1 MB raw, `limiar.json` 1.5 MB, `density_function/limiar/offset.json` 0.5 MB, the 12 grand chandelier models 162 KB each and one of 297 KB (60 293 faces in all block models). They load once at reload; no lazy path was cheaper than the cost of reading them, and none was built.
- Not measured this round: GPU time, tracker and payload sizes (the byte counters of the previous round were not rerun), MapMesh and MapRenderer, spell-cue particles, dimension travel, a real multiplayer connection.

## Fourth round (22/12/2026, branch wt/opt4): the 3D map

Question: the 3D map cost 9 to 10.5 ms a frame and 100 to 140 MB of card memory in [MAP3D](MAP3D.md) section 6. Method: preview client, scene `map3d` (`-PnoctisShowcase=map3d -PnoctisNormal -PnoctisNatural`), default seed, view turning. One machine; other agents' game clients were running during part of the runs, and two runs of the same code differ by up to 2 ms a frame. **The 9 to 10.5 ms was not reproduced**: the unchanged code measured 3.2 to 3.9 ms here, so the frame times below say "no regression", not "faster".

| system | before | after | observed or inferred |
|---|---|---|---|
| Card memory, High at 400 | 93.7 MB (baseline run); 102 MB with the same quads as 16 byte vertices in the final run | **16 MB allocated, 12.8 MB used** | observed; the second pair is the same session and the same geometry |
| Card memory, Medium at 400 / High at 1200 | 67 / 93.7 MB | **16 / 8 MB allocated** (10.4 / 3.9 used) | observed |
| Uploaded during that step, High at 400 | 121 MB (baseline); 109 MB (same session, expanded) | **13.5 MB** | observed |
| Frame, Medium 400 / 1200 | 3.86 / 3.16 ms (relief 5.06 / 3.56) | 2.71 / 2.48 ms (relief 2.45 / 4.65) | observed, noise 2 ms: at or about the old relief |
| Frame, High 400 / 1200 | 3.48 / 3.71 ms (relief 3.81 / 2.88) | 2.83, 3.19 / 2.92, 2.80 ms (relief 3.49 / 3.89) | observed, same |
| Map CPU per redraw, High 400 | 0.27 ms | 0.31 ms (expanded path, same session: 0.29) | observed: unchanged |
| Map GPU per redraw, High 400 / 1200 (timer query) | 0.18 / 0.075 ms | 0.30 / 0.13 ms (expanded, same session: 0.19 / 0.09) | observed: **the packed path costs about 0.1 ms more GPU**, the price of reading a texel buffer in the vertex shader |
| Still map | redrawn about 3 times a second | redrawn only on change | observed in code and in fewer renders of the village capture (203 to 136) |
| Picture, packed against expanded, fog off (Limiar, End) | | 3 and 10 pixels of 1 024 000 differ, none by more than 16 | observed |

What was done: 8 byte quads with vertex pulling (`core/map3dq`), one shared buffer with a first-fit allocator (`VoxelArena`), colour tolerance 10 on the coarse levels only, front to back order, redraw only on change, a CPU-expanded fallback, the title art (about 6.3 MB of textures) released when a world is joined (**inferred** from `TextureManager`, which loads it again on the next title screen; not seen in a run).

Triangles are about the same per area (the finest level is limited by shape, not colour). Offline over 3106 explored chunks, a tolerance of 8 removed 0.2% of the quads at level 0, 4% at level 1, 13% at level 2 and 20% at level 3.

Tried and not kept: a texel buffer per tile (High 400: CPU 0.27 to 2.3 ms, GPU 0.18 to 2.3 ms); thinning or cutting away the Limiar canopies (owner's decision). Not built: draw call batching (the CPU is 0.3 ms a redraw), occlusion culling, adaptive quality by frame time (the frame limiter and vsync make frame time a poor signal; the existing **3D detail** and **Quality** settings are the manual controls).

Also new in the same round, with a cost: the Limiar now shades crowns by height (+1.5% quads on 743 chunks, offline), and chorus is drawn in the End (close view 134k to 201k triangles, far 230k to 374k; 0.2 to 0.7 ms CPU, within the runs' noise).

**Rest of the mod** (`PerfTest live`, one run): all budgets hold (`perf_report.py budget`: 0 broken). Mod listeners 0.48 / 0.95 / 0.53 / 0.81 ms mean in phases A to D; whole tick 8.7 to 14.2 ms mean. Network 14.4 KB per player per minute in B. Heaviest listener with the population is now `Populace.onTick` (0.18 mean, 1.2 p95, 5.6 ms max), then `Noctis.tick` (0.09 / 0.38). `NemesisBody.onTick` had a 14.5 ms worst tick and `WorldBrain.onTick` 9.5 ms; single samples, not chased. The Hall placement's worst tick was 112 to 113 ms (all templates at once when a visitor outruns the 15 ms budget, `HallBuilder.finish`); not changed. Jar 81.7 MB, mostly sounds (about 33 MB) and structure NBT (about 18 MB); no stray files; lossless PNG recompression would save 0.8%.

## What is still slow

- Limiar chunk generation (about 100 ms per chunk in the final round's runs against the Nether's 34 to 40) and Gehena (about 70): vanilla noise, light and surface cost on a 384-block-high world; the final round tried a faster biome lookup and a rebalanced surface rule and neither moved it. Fixing it means changing the terrain.
- Structure search for faction structures: `ashen_warcamp` takes 7.4 s on this seed, `bone_colosseum` 4.8 s. The survey costs one noise sample per few blocks of every member of the set at every candidate chunk. A cache of "this chunk is hopeless for Grounded" per structure set would remove the repeated members, and was not built.
- A packed crowd of 1 000 Denizens in one patch doubles the tick (vanilla pushing and pathing).
- The residents' path searches are the largest cost the mod owns at 800 denizens (1.2 ms a tick, 0.3 ms a search; "Final round"). `NpcBrain.step` has a worst step of 8 to 11 ms (`npcBrainMaxMs`); the 40 to 65 ms spikes seen on spawn in the first runs were not isolated again after `findCoffin` was changed.
- The `ledger` HUD still sends 150 packets per player per minute in a fight, because it really changes.
- Client: the Clans pyramid still costs 3.5 ms of render thread per frame (one entity render per known card), a Guide page takes 2.6 ms (up to 11) to lay out the first time it is shown, and the reload is vanilla's model and sprite baking of about 5 000 Noctis models and textures (1.1 to 2.4 s, 0.4 to 1.0 s of it blocking). GPU time was not measured.
- Not measured: dimension travel cost, atlas tiles per dimension, the Clans screen's own payloads, Nemesis body pathing, the card memory of all entity textures resident at once (inferred about 340 MB).
