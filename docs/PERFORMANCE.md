# Performance: method, numbers, budgets

Optimization stage (21/12/2026, branch `wt/opt`). Everything here was measured with the harness below, on one machine, and the order was: measure, fix what the numbers justify, measure again. Where a number is a single run it says so. **Observed** means a number from a run; **inferred** means read from code or from a profile and not proved by a before/after.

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

The jar is 76.2 MB, of which 46.5 MB is `assets/noctis` (sounds are 28 MB of Ogg and do not compress) and 22.1 MB is `data/noctis/structure` (969 templates, 61.6 MB uncompressed, deflated 2.8x); classes 2.7 MB, loot tables 0.43, worldgen 0.42. `lang/en_us.json` and `pt_br.json` are 2.8 MB each raw and about 0.8 MB each in the jar (25 924 keys). The 41 textures at 512 x 512 are 21 KB each on disk (874 KB in all, the largest PNG is `boss_seraph.png`, 181 KB); the "1 MB each" is the GPU copy, 19 boss textures are 19 MB of video memory when all are loaded, and entity textures load when an entity first renders. Nothing here was shrunk: the structure NBT is already deflated by the jar, the sounds are already Ogg, no PNG optimiser was available on the machine, and a palette or quantisation change to the art was not justified by a measurement. Noise-settings JSON grew (`limiar.json` and `gehena.json` doubled their `y_above` conditions to make the trees); the jar did not change measurably (76.4 to 76.2 MB). **Not measured:** startup time, resource reload time, client memory after loading.

## Client rendering, not measured

The scope asked for CPU time and allocations per frame of `WebScreen`, `ClansScreen`, the Might HUD, the atlas map and the compass in the preview client. That was **not done in this pass**: the budget of the session went to the server, generation and network, where the numbers were large. The server side of the HUD was reduced (ledger payload 3.7x smaller). The next step is a frame counter in the preview client (`-PnoctisPreview -PnoctisShowcase=<scene>`) that records `nanoTime` and `getCurrentThreadAllocatedBytes` per `render` call, exactly like `Perf.w` does for the server.

## What is still slow

- Limiar chunk generation (128 to 152 ms per chunk against the Nether's 42 to 50) and Gehena (89 to 110): vanilla noise and light cost on a 384-block-high world; fixing it means changing the terrain.
- Structure search for faction structures: `ashen_warcamp` takes 7.4 s on this seed, `bone_colosseum` 4.8 s. The survey costs one noise sample per few blocks of every member of the set at every candidate chunk. A cache of "this chunk is hopeless for Grounded" per structure set would remove the repeated members, and was not built.
- A packed crowd of 1 000 Denizens in one patch doubles the tick (vanilla pushing and pathing).
- `NpcBrain.step` has a worst step of 8 to 11 ms (`npcBrainMaxMs`); the 40 to 65 ms spikes seen on spawn in the first runs were not isolated again after `findCoffin` was changed.
- The `ledger` HUD still sends 150 packets per player per minute in a fight, because it really changes.
- Client frame cost, startup, client memory, dimension travel cost, atlas tiles per dimension, the Clans screen's own payloads, Nemesis body pathing: not measured.
