# Testing • Noctis 0.3 (alpha)

## Lighter 3D map (22/12/2026, branch wt/opt4)

**Automated** (`VoxelMapTest`): packed quad size; random chunks against a second, independent reading of the grid (every exposed face covered
once, corner colours, canopy flag); the buffer allocator under random use; no column under a floating island.

**Observed** (preview client, `map3d` and `map3dfar`): village, castle, Limiar and End near and far; packed against expanded pixel for pixel.

**To test:** other graphics vendors (Intel, AMD) and macOS; shader packs and Sodium or Iris; resource reload with the map open; changing
dimension and leaving the world repeatedly (card memory must not grow); back to the title screen after a world (the art must return); a long
session with much explored land (tiles evicted from the 16 MB buffer).
## Snow over tents and props (22/12/2026, branch wt/ground)

- Implemented (`cannot_support_snow_layer`), counted in 17 generated structures (no floating snow layer, no tent piece that would accept one) and observed in close-ups.
- To test in play: stand in a snowy town through a long snowfall and check the market roofs and crates.

## Market stalls, tents and hung lamps (22/12/2026, branch wt/ground)

- Implemented and checked by `tools/canopy_lint.py` on all 930 templates: ridges closed, no floating chain, lamp or lamp post, no unknown block id.
- Observed in preview close-ups of single templates (before and after) and in generated towns.
- To test in play: walk the market of each town and the war camp; look up into the halls whose chandeliers gained a chain; `penitent_monastery` where `sandstone_bricks` was missing.

## Structure access and placement, second round (22/12/2026)

- [x] Probe on seed 26012026: chests reachable on foot in the Nether, End and dungeon sites listed in GENERATION.md "Second round" (astral_observatory 10/13).
- [x] Locate on seeds 26012026, 777, 31337 for the Vesper pair and the `dominions` structures.
- [ ] Survival: walk a causeway into each End structure and reach a Nether forecourt from the wild.
- [ ] Look at newly generated Nether sites in person (forecourt shape over lava seas).
- [ ] Probe the second round on more seeds and on every structure again.

## Structures on real ground (22/12/2026, branch wt/ground)

- [x] Probe, seed 26012026, all structures, before and after; seed 777 after.
- [x] Preview screenshots of the structures from low angles (seed 26012026); Limiar sites hidden by canopy.
- [x] Build, GameTest (4 of 4), jar check, check.py, check_dungeons.py, prop_lint, support_lint.
- [ ] check_books.py reports 4 errors (black_cathedral bylines, werewolf_den pages) in text this branch did not edit.
- [ ] Walk into ten structures of different biomes in survival: doors reachable, no floating parts, rooms free of terrain and water.
- [ ] Nether: enter the citadels and the basilica from outside; report chests that need digging.
- [ ] End: the observatories have no bridge; decide whether that is wanted.
- [ ] A world that already had these chunks keeps the old placement; new chunks only.

## 3D map of real blocks (22/12/2026, branch wt/minimap3d)

**Automated** (`VoxelMapTest`, inside the Atlas test): tower, bridge, hidden cave, cave mouth, room with a door, snow paint, floating
island; a flat tile meshes to one quad; a one block wall survives three levels; the store round trip; a real chunk captured, edited and
captured again.

**Observed** (preview client, `-PnoctisShowcase=map3d` and `map3drealms`, with `-PnoctisNormal -PnoctisNatural`): village, castle, mountain,
player build and a live addition, top and far views, Nether, Gehena, Limiar, End; numbers in [MAP3D](MAP3D.md) section 6.

**To test:** a dedicated server with two players; a long session (memory, disk cap, eviction); GUI scales and pt_br of the two new options;
resource pack reload with the map open; changing dimension with the map open; waypoints and quest rings over tall builds; the Nether seen
from two very different heights; a weak graphics card.
## The people of the towns (22/12/2026, branch wt/people)

- **Second round, automated:** `PopulaceTest` also checks one body per station, stations and posed bodies, and that a carried-off townsperson is not replaced. The `runGameTestServer` run passed 4 of 4, `TradeTest` included.
- **Second round, observed (preview client):** the same camera places photographed with the first and second round code, `docs/gallery/people-before-after.png` (all after shots in `people-day.png` and `people-night.png`). Townsfolk counted per town went from 26 to 30 up to 49 to 68. Still visible: several Vesper and hunter village angles are cramped or blocked, a few people stand on top of furniture, and the views are framed where the people are, so they are not a sample of an average street.
- **Not observed:** walking the towns in play, the pose animations in motion, a raid carrying townsfolk off in a live world.

- **Automated:** `PopulaceTest` (inside the required `pactos` test): spots read from built blocks (none in a sealed box or on a roof), townsfolk by size, keepers for the five trades, guards, everyone on a free floor, no block changed, nothing saved, the dead and vacancies across a save, fallen town empties and refills slowly, same people on waking, barks by state, four towns inside the tick budget.
- **Observed, preview client** (`./gradlew runClient -PnoctisPreview -PnoctisShowcase=people -PnoctisNatural -PnoctisNormal`, world seed 26012026): Vesper town, Dawn bastion, Frostfang lodge, Bjornheim steading and a hunter village by day and night, `docs/gallery/people-day.png` and `people-night.png`. People at stalls, streets, yards and walls with varied bodies and tools; none seen inside a block (the run counted 0 suffocating). Weak points seen: large towns still read as thinly peopled from above, several camera angles are blocked by walls or roofs, the Frostfang day overview was taken while the server was still generating terrain, and at the hunter village some stand on the narrow bank outside the wall.
- **Not observed (needs a person):**
- [ ] Walk into a town of each faction in an old world: people appear, nobody inside walls, in the air or on roofs.
- [ ] Stay for a full day: vampire towns stir at dusk, hunter towns empty at night, wolves gather at dusk.
- [ ] Trade with a keeper, leave, come back: same name, shop and stock.
- [ ] Kill townsfolk and a guard, let a siege hit: fewer people, then slowly back.
- [ ] Listen for the barks (right click and in passing) in both languages; are they too frequent?
- [ ] A dedicated server with two players in two towns: tick time.

## Targeted quests and open searches (22/12/2026, branch wt/hunts)

- **Implemented and passing, GameTest** (`HuntTest`, inside `pactos`): every quest template is driven to completion; an open cull summons and marks nothing and counts any kill; a nest raises nothing at acceptance, waits for night, rises once on arrival, keeps progress, gathers again and is cleared on abandon; every creature a cull may name spawns in some biome; a lost relic returns.
- **Not observed:** nothing was seen in a client. Sites in real terrain (cliffs, forests, Gehena, the Limiar) were not inspected.
- [ ] Take a nest: walk to the mark, see the smoke, check nothing pops into view; repeat looking straight at the camp from a hill.
- [ ] A nest in the Overworld by day says they stir after dark; wait and see them.
- [ ] Hunt and relic in Gehena and the Limiar: the site is reachable and something rises there.
- [ ] Quit and reload with a pack alive; die near it; finish from far away.
- [ ] Two players with nests at once.
- [ ] The offer text and journal lines fit their panels in en_us and pt_br at scale 3.
- [ ] Lantern vigil and the collectors on the road start at a sensible moment.
## The Road of Realms (22/12/2026, branch wt/realms2)

- **Automated:** `RoadTest` (GameTest) and `tools/road_check.py` (in `check.py`).
- **Observed in a client:** nothing.
- **Not observed (needs a person):**
- [ ] First crossing of each realm with each pact: title and subtitle readable at 854x480, pt_br too.
- [ ] Journal: the road chapter first, legible with all eight steps; the Atlas entry beside the story.
- [ ] Vharn's heart with no Sovereign fallen: message, heart kept; after a Sovereign, the key attunes.
- [ ] Craft Profane Obsidian with Mirror Silver and open a gate.
- [ ] Tithe: is 10 to 12 kills a day a fair return trip in each realm.
## Title screen (22/12/2026, branch wt/title)

- **Observed, preview client** (`-PnoctisShowcase=title`): 854x480 (GUI 2), 1280x720 (GUI 1, 3), 1920x1080 (GUI 2, 3, 4), 2560x1080 (GUI 4), mouse at two corners, a forced lightning strike, the Options screen (blurred scene), the toggle off.
- **Measured:** about 0.2 to 0.3 ms of CPU a frame to build the scene (development client, one machine). GPU time was not measured. Frames stay at the 60 the game caps menus to.
- **Not observed (needs a person):**
- [ ] Watch the title for a minute: motion, flicker and lightning feel calm, nothing shimmers.
- [ ] Cold start: the fade from the Mojang loading screen looks right.
- [ ] Options, Singleplayer, Multiplayer, Mods and back; change language and resource packs on the way.
- [ ] `titleScene = false` gives the plain Minecraft title.
- [ ] Ultrawide beyond 21:9 and 4:3 windows (only the maths covers them).
- [ ] With other mods that add title buttons or their own title screen.

## Structure access and placement, second round (22/12/2026)

- [x] Probe on seed 26012026: chests reachable on foot in the Nether, End and dungeon sites listed in GENERATION.md "Second round" (astral_observatory 10/13).
- [x] Locate on seeds 26012026, 777, 31337 for the Vesper pair and the `dominions` structures.
- [ ] Survival: walk a causeway into each End structure and reach a Nether forecourt from the wild.
- [ ] Look at newly generated Nether sites in person (forecourt shape over lava seas).
- [ ] Probe the second round on more seeds and on every structure again.

## Structures on real ground (22/12/2026, branch wt/ground)

- [x] Probe, seed 26012026, all structures, before and after; seed 777 after.
- [x] Preview screenshots of the structures from low angles (seed 26012026); Limiar sites hidden by canopy.
- [x] Build, GameTest (4 of 4), jar check, check.py, check_dungeons.py, prop_lint, support_lint.
- [ ] check_books.py reports 4 errors (black_cathedral bylines, werewolf_den pages) in text this branch did not edit.
- [ ] Walk into ten structures of different biomes in survival: doors reachable, no floating parts, rooms free of terrain and water.
- [ ] Nether: enter the citadels and the basilica from outside; report chests that need digging.
- [ ] End: the observatories have no bridge; decide whether that is wanted.
- [ ] A world that already had these chunks keeps the old placement; new chunks only.

## Keys and menu flow (22/12/2026, branch wt/ui3)

- **Automated:** `PactTest.menus` (the gate for every screen, pact and bloodline).
- **Observed, preview client** (`flow` step of the `ui3` showcase): book in hand, hub, map, journal, factions, inventory, mortal and vampire, pt_br at 854x480. `docs/gallery/ui5-flow.png`.
- **Not observed (needs a person):**
- [ ] With a fresh `options.txt`: only K, M, R, Z, V, G are bound under Noctis, none marked as a conflict.
- [ ] Bind Web, Arts and Path as a mortal: the keys open the Pact Menu, not the screen.
- [ ] Click Map, Journal and Factions from each of the three at GUI scales 1 to 4.
- [ ] Esc from the compass options returns to the map.

## UI second pass (22/12/2026, branch wt/ui3)

- **Observed, preview client** (`-PnoctisShowcase=ui3`): vampire, werewolf, hunter and neutral characters in en_us at 1280x800; pt_br at 854x480 scale 2; en_us at GUI scale 1; story portraits, the confirmation box and a long title. Captures in `docs/gallery/ui4-*.png`.
- **Automated:** `python tools/ui_kit.py --check`, `i18n_check.py pt_br`, `ptbr_lint.py`.
- **Not observed (needs a person):**
- [ ] With the story branch merged: talk to Wenna Sallow and Hallam Wick; their busts appear, never an empty frame.
- [ ] Take more than 10 hearts of damage with a deep build: one row, number at its left, absorption as gold "+N", poison and wither change the hearts. Turn `compactHealth` off: vanilla rows come back.
- [ ] Night vision and the Web boons run without squares on screen; a potion you drink still shows its square.
- [ ] Runeforge and Anvil: shift-click and hover every slot at the new width.
- [ ] Click through the Path screen at GUI scale 3 and 4: glyph list and detail scroll separately.
## The Hall's organ (22/12/2026, branch wt/music)

- **Checked by machine:** no parallel fifths or octaves and no voice crossing in any piece (`music_score.check`, asserted at every render; the automatic alto and tenor obey it); no clipped samples; loop seams without a step (wrap-around notes and reverb); per-section levels rise to the climax; the tune sits above its accompaniment. `HallTest`: each altar is in its pact's music region, the arenas in none, the seven sound files exist.
- **Not verified:** how any of it sounds; the cross-fades, ducking and restarts in a running client.
- [ ] Listen to `docs/audio/music_hall.ogg` through, twice in a row: the seam, the climax, anything harsh or muddy.
- [ ] Listen to `docs/audio/music_hall_wolf.ogg` and `music_hall_hunter.ogg`: do the drums sound like skins and people, do the howls and the low voices convince or should they go, is the great drum too boomy on small speakers?
- [ ] In game: arrive (chord, then the music fades in), walk into each wing and back, speak with an Elder, swear an oath.
- [ ] Music slider at 0, then up again while standing in the Hall; F3+T; pause menu.
- [ ] Domain sounds still audible under the music; Vault and Seat arenas have no organ.
- [ ] Dedicated server with a client: the arrival chord and the swell are heard by their player only.

## Nemesis and named voice bodies (22/12/2026, branch wt/looks)

- **Implemented and passing, GameTest** (`NemesisLookTest`, inside `pactos`): every composed part exists and is painted, all thirty weapons have a model, 20000 random looks wear what they claim, the look survives the name, a glaive reaches further, every named voice has a distinct body.
- **Observed, preview client** (`-PnoctisShowcase=looks`): thirty weapon cases, all marks front and back, mid-blows, the thirty-two voices, the dossier portrait.
- **Inferred, not observed:** frame cost with many Nemeses at once (meshes are cached; not measured), animation while walking and fighting at speed.
- [ ] Fight one of each grip: the blow reads and the longer reach feels fair.
- [ ] Meet Wenna on a first night: the name plate shows and she walks and talks as before.
- [ ] Invisibility, glowing outline and F3+B hitboxes on a Nemesis and on Wenna.
- [ ] A crowded raid with several Nemeses: frame time.
## Hall of Oaths, compact (branch wt/hall)

Checked by the generator and `HallTest`: every altar, lectern and the return stone reachable on foot, rigs, particles, sounds, the organ. Seen in preview captures: the views in docs/HALL.md. **Not done by a person:**

- [ ] Arrive: the rotunda and the doors are in front of you; turn round, the organ is under the rose.
- [ ] Climb the three flights and walk the balcony; go down the red stair to Bloodmaw and back.
- [ ] Enter each of the thirteen doors; check the welcome line answers only for the altar on your floor.
- [ ] Swear at one upper and one lower altar; residents appear and leave; lectern books open.
- [ ] Fall from the balcony: no way to get stuck.
- [ ] Vault door and return stone still work.

## Commerce (22/12/2026, branch wt/trade)

- **GameTest** (`TradeTest.departments`, `loops`, `acquire`): each house is first in its own trade; every rotating line comes round; the exploit search still finds nothing with blocks, ores and seeds on sale; coins paid in by bags, off hand, chest (shift-click, cursor, swap, drag), full bags and ground, never twice; hoppers and creative players are not credited.
- [ ] Walk a town of each faction and check the specialist's counter; scroll and search a long shelf.
- **GameTest** (`TradeTest.gates`): no shelf, the back room included, carries a boss, key or Gehenite item or an Eternal blade; no recipe from bought goods reaches one; Limiar and Nether goods open only after the visit (the visit is recorded through `Market.visit`, not by travelling).
- **GameTest** (`TradeTest.outsiders`): for all nine houses a customer below standing is served by the specialist alone, with no orders, repair or back room, at least 8 open goods and no rank goods; at open enmity not at all.
- [ ] As a rival, walk up to a specialist (and a noble specialist by sneaking) and buy; check the dialogue note and the price reason.
- [ ] Cross to the Limiar and the Nether in play and check the locks open; the lock text on screen.
- [ ] The inventory wallet with JEI, the recipe book and potion effects open, at GUI scales 1 to 4.
- [ ] Is a mined ore worth the walk? Recipe ceilings now hold 251 sale values down.

- **Implemented and passing, GameTest** (`TradeTest`, inside `pactos`): catalogue integrity; no recipe, station or villager trade followed by any sale, order, fence or gather contract yields silver; wallet; a purse that falls short buys nothing; price paid equals price shown; stock falls; made-up requests move nothing; saturation; buy back at the same price; a deal from across the map is refused. `LessonsTest`, `NpcBrainTest`, `RaidTest`, `DialogueTest`, `PactTest` and `PolishTest` moved from emeralds and merchant offers to the counter.
- **Implemented and passing, GameTest** (`TradeTest.money`): farm guard; who carries a purse (spawner and beast carry none); only a player's kill drops it; treasury and vanilla chests hold coins and blocks do not; a Strongbox empties once; a one-time reward is paid once. Quest, dialogue and assault tests now check the wallet.
- **Simulated** (`tools/income_sim.py`): income per hour against prices, on assumed activity.
- **GameTest** (`TradeTest.deeds`, `RaidTest`): story thread, chapter, trial, capstone, Sovereign rule (full once, nothing inside three days, then 20% and 10% with no hoard), Elder, Nemesis and a raid turned away. The Sovereign rule and the chapter are called directly, not through a killed body or a clicked conversation.
- **Observed, preview client** (`-PnoctisPreview -PnoctisShowcase=trade`): `docs/gallery/trade-*.png`, flat world.
- **Inferred, not seen:** prices over many in-game days of a living realm; two players at one counter.
- **To test (needs a person):**
- [ ] Buy, sell, buy back, deliver an order and repair with mouse and with keys (1 to 4, Tab, arrows, Enter, Space) at GUI scale 1 to 4.
- [ ] Is money too scarce or too plentiful in the first hours? Orders, contracts and chests against the price of a first weapon.
- [ ] Money per hour as really played, early and late; a mob grinder built from natural spawns (the guard only shrinks it).
- [ ] Finish a thread, a capstone and a Sovereign, and see the sum arrive.
- [ ] A merchant at night: back room and fence; a town after an attack: bare shelves and surcharge.
- [ ] Two players buy the last of a ware; walk away with the screen open.
- [ ] Gamepad-less accessibility: every action reachable from the keyboard.

## UI design system (22/12/2026, branch wt/ui3)

- **Observed, preview client** (`-PnoctisShowcase=ui3`): every screen in en_us at 1280x800 scale 3, and passes in pt_br at 854x480 scale 2 and 1280x960 scale 4. Before and after pairs in `docs/gallery/ui3-*.png`.
- **Automated:** `python tools/ui_kit.py --check` (inside `tools/check.py`).
- **Not observed (needs a person):**
- [ ] Click every button, tab and row of the Pact Menu, Arts, Path, Clans, Journal, map and options at GUI scale 1, 2, 3 and 4: the hit box is where it is drawn.
- [ ] Runeforge and Sanguine Anvil with a real item: set, extract, swap, merge; hover the empty slots for their names.
- [ ] Sheet tab of Path: the five tabs answer the mouse; the Feats and Glyphs cards show their full text on hover.
- [ ] A werewolf and a hunter character: the material changes everywhere, text stays readable.
- [ ] Frame time on the Clans and Journal screens is as before (PanelBake).
## Story third round (22/12/2026, branch wt/story3)

- **Implemented and passing, GameTest** (`StoryTest`, inside `pactos`): the prologue walk (bell, warden, hunt, both talks, the chalice, the guide afterwards; none for a sworn player), the guide (next step, Atlas entry, follow toggle, HUD line, a place for every step), the Drowned Names and the Donor's Paper from first to last step with both fights, the echoes.
- **Observed, preview client** (`-PnoctisPreview -PnoctisShowcase=prologue`): `docs/gallery/story3-*.png` (flat world, night).
- **Inferred, not seen:** the structure search for a place not yet found (GameTest runs without structures); the storm on a real server with two players; the fights in the Limiar and Gehena themselves.
- **To test (needs a person):**
- [ ] New survival world, English: wait for night. Bell, darkness, title; Wenna appears in front of you; her words open; take the sword; two waves; she explains; choose the chalice; use it; the Hall opens. Is the pace right? Is the storm gone afterwards?
- [ ] Same, but die in the hunt: it starts again after respawn; walk 60 blocks away: Wenna comes to you. Log out mid-scene and back: no orphan husks or second Wenna.
- [ ] Choose "none yet": she leaves, the guide asks for a relic.
- [ ] Portuguese: the same, and read the lines for gender.
- [ ] After the oath, open the Journal, the map (M) and look at the compass: the guide says where; unfollow it with the follow key; follow it again.
- [ ] A step at a place you have not found: does the search hitch the server, and is the place right?
- [ ] Limiar (Blood Level 20, after the lamp's flame there): stand quietly; the Ferryman asks for glass; carry 4 amethyst shards; hold the ford (3 waves); die once and check it returns.
- [ ] Gehena (55): the ledger question, the collectors, the golden apple, the Steward.
- [ ] Talk to Dawn residents after saving the ferry or hiding deserters: some greetings mention it; prices move.

## Audit fixes (22/12/2026, branch wt/fixes1)

- **Implemented and passing, GameTest:** `FixesTest` (inside `pactos`): a torch-lit room spawns no Noctis monster and a dark one does; no form key survives a death clone; `vharn`, `nyx`, `blood_50` load; every Noctis recipe has an unlock; a lair survives the waking of its boss and an abandoned boss heals in full; the Elixir clears Blood Level, the progression layer, mastery and forms.
- **Reproduced before the fix:** the same test against the previous code (the light, death, advancement, recipe, lair and Elixir parts).
- **Not observed (needs a person):**
- [ ] New world, mortal, first three nights: a few zombies, archers and bats of Noctis, no Grave Champion, Grave Herald or Feral Brute near spawn; a torch-lit house and a village stay clear; nothing spawns under trees by day.
- [ ] After day 12, or far from spawn: the full roster appears.
- [ ] Die in an innate form, in Bat Form and in an art form: the respawned body is normal and cannot fly.
- [ ] Pick up an ingot, a garlic and a silver item: the matching recipes appear in the green book, not all of them at once.
- [ ] Wake a lair boss, run 60 blocks away: it stays; come back after 20 seconds: full health. Stand on a pillar: a warning, then it drags you down. Shoot from outside the arena: no damage.
- [ ] `/kill` a lair boss: the lair wakes it again about two minutes later. Kill it yourself: it does not.
- [ ] Kill Nyx over the void: the Void Eye is in your inventory.
- [ ] A night hunter still follows you.
- [ ] Controls screen: no red conflict on the Art Library (`,`) or Quick Arts (`Z`).
- [ ] Drink the Elixir at a high level: Blood Level 1, the Path screen empty, no leftover bonus hearts or speed.
- [ ] Put the JAR in a launcher: the mod list shows the new licence text.
## Structures on real ground (22/12/2026, branch wt/ground)

- [x] Probe, seed 26012026, all structures, before and after; seed 777 after.
- [x] Preview screenshots of the structures from low angles (seed 26012026); Limiar sites hidden by canopy.
- [x] Build, GameTest (4 of 4), jar check, check.py, check_dungeons.py, prop_lint, support_lint.
- [ ] check_books.py reports 4 errors (black_cathedral bylines, werewolf_den pages) in text this branch did not edit.
- [ ] Walk into ten structures of different biomes in survival: doors reachable, no floating parts, rooms free of terrain and water.
- [ ] Nether: enter the citadels and the basilica from outside; report chests that need digging.
- [ ] End: the observatories have no bridge; decide whether that is wanted.
- [ ] A world that already had these chunks keeps the old placement; new chunks only.

## Final optimization round (22/12/2026, branch wt/opt3)

- **Implemented and passing, GameTest:** `PerfBudget` (inside `pactos`): a full Nemesis book is written in under 100 ms (median of seven) and saves under 400 KB; the lite Nemesis card equals the full card on name, rank, epithet, knowledge, `mine`, `hidden`, trait count and rank, and costs less; the delivered story list is a list built once. `WorldBrainTest` and `NpcBrainTest` budgets use the quietest of three runs. Expect `All 4 required tests passed :)`.
- **Observed, harness (`docs/PERFORMANCE.md` "Final round"):** lite card 14.9 -> 0.72 us; Bonds screen 278 -> 217 us; the block hashes of Limiar and Gehena are the same in six runs and with the two worldgen variants that were tried and removed.
- **Inferred, not proved:** that the dialogue preload thread removes the 2.3 to 5.3 ms first Story step (the live harness still showed it); that `ArmourGlow` per piece is under 0.3 us.
- **Not observed (needs a person):**
- [ ] Open Clans, Bonds tab, with a clan that knows several bonds: the graph, the legend, the words under it and the focus (click a face) look as before; switch the language to Portuguese and back: the words are in the new language (the wrap cache is cleared by the reload).
- [ ] Open the Path screen (U), all five tabs, at GUI scale 2 and 3: wrapped texts look as before, nothing is cut that was not cut.
- [ ] Walk up to a Nemesis in a settlement and in the wild: the plate over the head shows rank, name, epithet and traits as before, and is not resent every tick.
- [ ] Generate a new Limiar and Gehena world on a seed you know: nothing changed against the previous build (no data of worldgen was changed).
- [ ] Run `./gradlew.bat build`, `runGameTestServer`, and `unzip -l build/libs/noctis-*.jar | grep -iE "Showcase|Preview|CastleWalk|GenScan"` prints nothing.

## Depth round (22/12/2026, branch wt/rpg2)

- **Implemented and passing, GameTest:** `DepthTest` (tables complete and bounded, doctrine rules and costs, Renown never negative, feats pay once and stay under the ten point cap, titles, glyph slots by mastery rank, Paragon points never pass the ranks, Torment ceiling, nothing leaks between two players, the state survives a copy of the player's data, payloads round trip, absurd requests change nothing). `PactTest` expectations of Web points count the bonus points.
- **Measured, simulation (`python tools/might_sim.py --check`, passes; `python tools/prog_sim.py` prints the tables):** one doctrine option moves a boss margin by x0.80 to x1.30, three by x0.65 to x1.65; Paragon plus resonance ceilings at most x1.30 (x1.20 to x1.26 measured); Torment X at level 100 leaves margins x0.57 to x0.60 for the best build.
- **Observed, preview client** (`-PnoctisPreview -PnoctisShowcase=path`): `docs/gallery/rpg2-*.png`, the Path screen at GUI scales 1 to 3.
- **Inferred, not seen:** glyph riders in a real fight (pierce, arc, burst, embers, siphon are unit-tested for rules, not played); the feel of Torment and the cost of a doctrine change; the clone after death with a real client.
- [ ] Reach Blood Level 38 as any pact: a chat line says a doctrine waits. Press U (or the Path tab): Doctrine tab, swear one of three; the Web and the numbers change; swear another: it costs 40 Renown and refuses without it.
- [ ] Blood Levels 52 and 78: tiers II and III open one after the other; tier II is refused before tier I is chosen.
- [ ] Kill a boss for the first time: Renown arrives (more at higher levels); kill it again: only 2. Kill a Nemesis (3) and an Elite (1).
- [ ] Take a hit during a boss fight and kill it: no "flawless" feat; kill another without being hit: the feat and 5 Renown.
- [ ] Cast one art until its mastery reaches rank 2: the Glyphs tab opens a slot; pierce or arc hits a second foe; the second slot needs rank 5; changing a glyph costs Renown; focus lowers the cost, quicken the cooldown, surge refunds energy, ward gives absorption.
- [ ] Wear two pieces of a plain set and slot two arts of one spoke: the Sheet tab shows the spoke's resonance pips and a green bonus.
- [ ] /noctis respec at level 10 or less: free; at level 40: costs Renown; a free token every 20 levels pays one.
- [ ] Level 55: the Torment tab opens; Torment I makes monsters tougher; kill a boss in it and Torment II opens when the level allows; two players with different tiers: foes follow the lower one.
- [ ] Every tenth Blood Level and a new Power Level tier: title, chord, ring of light and a chat line with Power Level, health, damage and speed before and after.
- [ ] Blood Level 100: experience becomes Paragon ranks; spend points on the tracks, take one back for 5 Renown; the Sheet shows the growth of the Power Level by level.
- [ ] Wear a feat title: it shows before your name in chat and on the nameplate in the colour of your Renown rank.
- [ ] Die and respawn, relog, change dimension: Renown, doctrines, feats, glyphs and Torment are all still there; a second player sees none of them.
- [ ] Path screen at GUI scales 1, 2 and 3 and in Portuguese: nothing is cut off or overlaps; the tabs, the cards and the lists scroll.
- [ ] Both sides use the same JAR (network registrar 20).
## Story depth (22/12/2026, branch wt/story2)

- **Implemented and passing, GameTest:** `StoryTest` runs 484 checks with 0 failures: data bounds (16 threads, 60 steps, 100 Chronicle lines), the three pacts walked end to end with fixed option picks (Vow, House chain, Tesserae and panes, the Hallam deduction on the wrong name path, the Register, the three trials, the Reckonings, the Corona, the testimony), each of the five endings offered only in its own state and nowhere else, the driver (spacing 2400 ticks, 6000 after an abandoned scene, `where:` places, realm effect, chronicle effect), the Chronicle (bounds, determinism, content) and the bounded save (every flag set at once, chapters at most 20, tag under 400 000 bytes, round trip).
- **Implemented and passing, tools:** `tools/story_check.py` (0 errors, 75 of 75 delivered scenes reachable), `tools/dialogue_check.py` (0 errors), `tools/check.py`, `i18n_check.py` pt_br 0 errors, `ptbr_lint.py` 0 problems, `guide_check.py`, `check_books.py`, `check_dungeons.py`, `coherence_lint.py --check`.
- **Inferred, not observed:** the Journal rendering of story chapters at GUI scales 1, 2 and 4, a chapter list longer than one screen, and the Chronicle pages after the first.
- **Observed, captures** (`-PnoctisShowcase=story`): `docs/gallery/story2-*.png`, in English and Portuguese: a scene of Hallam Wick, the Journal Compact tab with the story chapters, the first page of the Chronicle. The Compact tab lists the story first and then the Elders; only the first three chapters were looked at in the capture.
- Person test, per act (take notes of any line that does not make sense out of order):
  - [ ] Act I: bind each of the three pacts in a fresh world, speak to the Echo in the Hall, take a Vow (remember, endure, forget, deferred). The Journal Compact tab shows "A Name in the Roll" with a done step.
  - [ ] Act I: walk to a town of your faction and wait until calm; the first scene of your House, Pack or Order chain arrives by itself. Walk away mid-scene: it returns after about five minutes, not at once.
  - [ ] Act II: win a first Tessera, return to the Hall: the pane scene, then Hallam Wick. Answer the three questions right once and wrong once on another character; the Chronicle later says "true" or "thin copy" accordingly.
  - [ ] Act III: Vesper Manor (Calliope, then Odile). Try each way in, copy, take and burn the Register. Read the three clue volumes (hospice roll, manor lamp account, the longhouse tally post). Check Dawn and Vesper esteem afterwards.
  - [ ] Act III: Lantern Hospice night (defence quest, lose it once, win it once); Dawn Bastion (Wilf, the escort), then Penitent Monastery (Sabine).
  - [ ] Act IV: the trial scenes at the hospice, in the Limiar and in Gehena (level 20 and 55 gates). Answer enough in two and excess in one. The Last Boat at Seraph Gate: both defining choices. The bell: read the candle ledger, the visitors' book and the founder's diary before you speak to Gideon.
  - [ ] Act IV: the five Reckonings, once each outcome, and check the Realm map (World tab) shows the shifts.
  - [ ] Act V: the Cradle (Gehena), and the Ferryman's last crossing in the Limiar (tell the word, or keep it).
  - [ ] Act VI: with the Corona whole, enter the Hall: testimony, then pick a stance, then the Vault deed. Play all five endings in different worlds (reign with each epithet, release, mend). Take the Chronicle and read it in English and Portuguese: no mixed language, no blank page, no more than about 90 pages.
  - [ ] Journal: story chapters are listed with done steps and one next step; close and reopen at GUI scale 1 and 3.
  - [ ] Relog and death in the middle of a thread: the chapter and the next scene survive; the driver does not open two scenes at once.
## Nemesis depth round (22/12/2026, branch wt/nemesis2)

- **Implemented and passing, GameTest:** `All 4 required tests passed :)`; `NemesisTest` 12 420 checks, `NemesisBodyTest` 382, `NemesisLifeTest` and the new `NemesisDepthTest` 0 failed. The first full run of the depth test failed 715 checks for one reason (the recall was not repeatable because the anti-repeat memory of `NemesisLines.choose` changed between two calls; the test now clears it) and a later run failed one `PerfBudget` check that exposed a real gap (a memory of being killed, with no item and no known place, had no grammar clause: a fourth variant was added and the generator and the test now enforce a plain variant for every kind). `QuestTest` of another lane asserted `Mem.values().length == 17`; with the new `TOOK_FROM_YOU` it is `>= 17` (one-character change, same check of `Nemesis.tilt`). The depth test checks the save keys, graph invariants, temperaments, fairness caps, learning, fate, grief, betrayal, histories, encounter weights, the grammar in both languages, the bodies (collector, coward, duellist, berserker, counters at Level 20) and the 365-day plateau; `PerfBudget` checks the graph, a clan page's edges and a recall.
- **Observed, capture client** (`-PnoctisPreview -PnoctisShowcase=nemesis2`): `docs/gallery/nemesis2-*.png`, the Bonds tab and a file with a temper, ties, quotes and a timeline, in English and Portuguese at GUI scales 1 to 3.
- **Inferred, not observed:** the felt effect over a ten-hour game; the fairness of an ambush on a real weak player; the on-body brand, cloak and plates in daylight (the capture shows the Clans screen, not the world).
- [ ] Open the Clans screen (`I`), the Bonds tab: edges appear for people you know, filters switch each kind off, clicking a name opens its file, nothing is cut at GUI scales 1, 2, 3 in English and Portuguese.
- [ ] Open a file of a person you fought: How they fight, Ties, What they told you and Their life so far read well and match what happened.
- [ ] Hit one Nemesis fifty times with the same weapon at Blood Level 20: a plate appears on its body and the file shows the counter; with a different weapon the damage is back to normal after a few days.
- [ ] Meet a coward (flees, heals, comes back with escorts), a duellist (no escorts, waits when you are almost dead), a collector (takes an item, a cloak appears, killing it returns the item) and a berserker (frenzy below half health).
- [ ] Spare ten persons over several days: some come over, some turn, most settle; a vengeance comes after you kill one that had kin; a bounty hunter comes when you have a price on your head.
- [ ] A greeting after a fight names when, where and what: it never shows `%` or a key, and in Portuguese it is all Portuguese.
- [ ] Both sides use the same JAR (network registrar 19, unchanged).

## Atlas polish (22/12/2026, branch wt/polish-atlas)

- **Implemented and passing, GameTest:** `AtlasTest` runs 22 240 checks with 0 failures (21 358 in `MinisTest`: models have at most 24 columns, at most six runs a cell and valid boxes, at least 800 thin runs, the five villages and the seven portals are different plans, a surface model is hidden without a pose, label slots, priority, clash and leader lines; `AtlasOptionsTest`: plate positions at 640 wide for both hands, `followTarget`, the map icons; `AtlasCompassTest.xpWatch`; `AtlasTest.waypoints`: the death-mark preference round trip and `fell`). Run `runGameTestServer`; the task prints FAILED with exit value 1 even when "All 4 required tests passed :)" is shown (observed, normal for this harness). `WorldBrainTest` has a timing budget that can fail on a loaded machine and hides the Atlas checks (seen once: rerun).
- **Observed, capture client** (`-PnoctisPreview -PnoctisShowcase=atlaspolish -PnoctisNatural -PnoctisNormal -PnoctisSeed=7`): `docs/gallery/atlas-polish-*.png` (before and after sheet of the models, five villages, portals, castle, town, cathedral, mine, label crowd at three zooms, options screen at GUI scales 1, 2, 3 in English and Portuguese, plate left, right and off, map at scales 1, 3 and in Portuguese). The log line `[Atlas] locator bar: using the vanilla method ...` appears once at startup.
- **Inferred, not observed:** the compass fallback (only the pure watch is tested); the pose retry after a real chunk unload.
- [ ] Press the follow key (Controls, "Follow or stop following the quest", unbound by default) with a quest focused: it follows or unfollows and says so; with no quest it says so.
- [ ] Options, "Pact power plate": Left, Right and Off, with an offhand item, with a shield and at GUI scales 1 to 3; the form counter stays when it is Off.
- [ ] Options, "Make a waypoint where you fall": switch it off, die on a dedicated server, no skull waypoint appears; switch it on, die, it appears. Relog and check the choice stayed.
- [ ] Options: the beacon preview follows the three sliders and dims when the beacons are off; scroll to the end at GUI scale 1 and 3 in English and Portuguese, nothing is cut off.
- [ ] Map: stand near a vanilla village, unload and reload the chunks, the model appears with the right orientation or is hidden, never wrong.
- [ ] Map: a busy region (many structures close together) at the default and the far zoom: names do not overlap, followed quest names come first, proper names are kept.
- [ ] Both sides use the same JAR (network registrar 19).
## Spells, second polish (22/12/2026, branch wt/polish-spells)

- **Implemented and passing, GameTest:** `MightTest` (artGear x1.25 at level 1 and x1.8 at 100, clamps; `hitEnergy` and `blowEnergy` over every pact and level; `hitFloor`; `spellMult(pact, level, stage)` per pact; a wounded werewolf's rage x1.15 on `playerAttack` and x1.0 on `indirectMagic`), `SpellTest` section 11 (Thorn Volley once per cast, Volley arrow base damage x2 under a hook of 2 and held by `hitFloor` under 1000, `scaled` bound), the hit-cap assertion now `max(hitFloor, 25%)`, and the `artfx` test (every art must raise a prop at tick 0: the first Icicle Lance recipe failed this and was fixed).
- **Measured, simulation (`python tools/might_sim.py --check`, passes):** arts rotation share of the weapon 47 to 54% from level 5 to 100 for the three pacts, boss margins and five builds inside their bands; before and after table in BALANCE.md.
- **Observed, preview client:** sequence sheets of all powers, pact arts and 156 bloodline arts in docs/gallery (`spells-seq-*`, `spells-blood-*`); beams, bolts and chains show from the side. Chain Lightning and Deadeye are faint; some Arcanum props still read as boxes (POWERS section 9).
- **Inferred, not seen:** the energy flow in a live fight (blows paying energy, the HUD bar), the feel of the rotation at level 1 (about one art in two seconds of energy), cues in a four player fight, Particles set to Decreased or Minimal, daylight visibility of the bolts.
- [ ] A level 1 vampire, werewolf and hunter: hit zombies with the weapon and the energy bar rises with each blow; an art can be cast every few swings; at the same time the weapon is still clearly the main damage.
- [ ] Level 30 and 60: cast five arts in a rotation on a Warden-class boss with a build of your choice: the fight is shorter than with the weapon alone but not trivial; no art one-shots anything.
- [ ] A werewolf below 40% health in the dark: the claw hits harder, spells do not change.
- [ ] Volley, the Crossbow Sentry, bleeding wounds and Bark Ward thorns hurt more at level 60 than at level 1; Thorn Volley on a single zombie takes about a nine ray fan's worth once, not many times.
- [ ] Cast Hemorrhage Lance, Hunter's Mark, Night Rush, Judgment, Stormcaller, Grapple, Net Launcher from the side: a beam, bolt, lightning or chain is drawn; with Particles Minimal the cast still works.
## Brazilian Portuguese pass (21/12/2026, branch wt/polish-ptbr)

- **Implemented and passing:** `python tools/ptbr_lint.py` (0 problems on 26 513 keys; 458 on the file before the pass), `python tools/i18n_check.py` (pt_br 0 errors), `python tools/guide_check.py`, `python tools/check.py`, `build`, `runGameTestServer`.
- **Observed (by reading):** the 551 changed values were compared line by line against the old ones; regenerating `gear.py`, `gear2.py`, `guide_build.py`, `dialogue_build.py`, `atlas_pt.py` and `place_names.py --build` reproduces `pt_br.json` exactly (no key falls back to the old text), and `es_es.json` and `en_us.json` are unchanged.
- **Inferred:** the widths of the options screen come from the book-page glyph table (default font); a label cut by `MapUi.fit` would show `...`, so an overflow is ugly but never breaks the layout.
- **Not observed (needs a person):**
- [ ] Switch the client to Portuguese (Brazil). Open the options screen (key P in the map, or Controls) at GUI scale 1, 2, 3 and 4 on a 1280x720 window: no row label ends in `...`; the choices read `À direita`, `À esquerda`, `Todos os pontos`.
- [ ] Open the Atlas tabs: the dimension tab reads `End` (not `Fim`), the first is `Superfície`; the structure names read `Bastião em Ruínas`, `Monumento do Oceano`, `Câmara do Desafio`.
- [ ] Hold a Silver Lantern, a lingering Night Eyes potion, raw beast meat and an Elder's Draught: `Lampião de Prata`, `Poção Prolongada de Olhos da Noite`, `Carne Crua de Fera`, `Beberagem do Ancião`.
- [ ] Open the Gazetteer: the item, the empty page and the chat lines all say `Livro de Lugares`.
- [ ] Wear an Initiate vampire set: the boots and leggings read `(Iniciadas)`, the helmet `(Iniciado)`. Place a Draugr brazier: `Braseiro Votivo da Hoste Draugr`.
- [ ] Read the guide pages Gear, Ores and Worlds: no `drops`, no `Mundo Superior`, every link text reads with its sentence (`na escada de equipamento`).

## Client optimization stage (21/12/2026, branch wt/optclient)

- **Implemented and passing, GameTest:** `PerfBudget` (inside `pactos`) checks the translation helpers that every screen now leans on: `T.s` with arguments formats every call afresh, a bare `%` and a leading colour code survive, `T.format` reads `%2$s` and `%%` and leaves `%5d` as typed, `T.key` is stable, 400 000 repeated calls cost under 20 us each.
- **Observed, preview client (`-PnoctisShowcase=clientperf`, three runs each, docs/PERFORMANCE.md "Client"):** Journal extraction 1 481 -> 61 us, Clans Land 870 -> 35, Arts 1 458 -> 188, Guide 779 -> 132, Web whole-web view 1 269 -> 274, atlas map 1 408 -> 311; render-thread CPU per frame down 15 to 65 percent on those screens. Before-and-after screenshots: Arts, Guide and Web level 90 pixel-identical; Clans, Web level 1, Journal and the map differ only in animated or random content.
- **Not observed (needs a person at a real screen):** a different GUI scale (1, 2, 4) and a window resize with the Clans, Journal, Guide and Blood Web screens open (the panel texture is made for each size and the old ones go out after 16 MB); the panels after switching the resource pack or the language (the `panel_bake` listener drops them); a pt_br client (the text caches are per language); a panel that is bigger than 524 288 pixels (GUI scale 1 on a large window) falls back to tiles.
- [ ] Open the Blood Web, Arts, Clans (all tabs), Journal (all tabs), the Guide and the map (M) in turn at GUI scale 2 and 3: borders, corners and the tiled interior of every panel look the same as before (no seam between tiles, no missing corner, buttons and tabs intact).
- [ ] Resize the window and change the GUI scale with one of them open: no flash of the wrong panel, no missing texture (purple and black) and no stall.
- [ ] Reload the resources (F3+T) and switch the language to Portuguese and back with the Guide open: texts and panels come back, the search still finds pages, the first key typed does not hitch.
- [ ] Hold the Blood Web open at the whole-web zoom (F) with a level 90 character: the links, the nodes and the minimap draw in the same order as before (a lit link under its node, the next-up ring over the node).
- [ ] In the map (M) with 50 or more waypoints: icons keep their plates, the hovered one stays on top, the tabs and the rail stay above the icons.
- [ ] Run `./gradlew.bat build`, `runGameTestServer` and check `unzip -l build/libs/noctis-*.jar | grep -iE "Showcase|Preview|CastleWalk|GenScan"` prints nothing.
## Plain gear, round three (22/12/2026, branch wt/polish-gear)

Design: [GEAR.md](GEAR.md) section 2.7. **Implemented:** real capes for the two cloaks (`Mantle`, `Mantle.OnStand`), the waterskin, the Moon Farglass, seven boss trophies, two trim patterns with templates, redrawn whetstone, rope and hidewright icons. **Observed in the preview client (`-PnoctisShowcase=plaingear3`):** the cloak and the mantle hanging behind a walking third-person player and from the front (`docs/gallery/gear3_capes.png`), trophies on the floor and on a wall (`gear3_trophies.png`), armour stands (`gear3_stands.png`). **Observed passing:** `GearTest` 2238 checks in the required run, All 4 required tests passed (round-three section: swallows, use animation and duration, cone maths, trophy mapping of every boss kind, floor and wall survival of every trophy, templates and trim files, cape textures), `gear_check.py` round three, `guide_check.py`, `i18n_check.py`. **Inferred:** the balance of the numbers. **Still to test in play:**

1. Cloak and mantle: put each on in the chest slot (no chestplate fits at the same time), walk, run, jump and fall in third person: the cloth hangs from the shoulders, swings and lifts; stand still and look at the back; put it on an armour stand. A bloodline chestplate from the Ascendant tier up keeps its own cape. Check the shoulder layer alone from the front (arms and body show).
2. Waterskin: craft it (leather, string, glass bottle). Drink three times (24 ticks each, the picture goes from full to two thirds, one third, empty, and the bar follows); a fourth use says it is empty; look at a still water source within reach and use: it is full again; look at flowing water and at the ground: nothing. A burning drinker is put out; Hunger and Nausea are cleared. It never disappears. Creative: swallows are not used up.
3. Moon Farglass: craft it (amethyst shard, moonsteel, silver ingot). Hold use: spyglass arm pose, a fivefold zoom with a moon lens ring and black bars; release: the view eases back. With zombies and skeletons in front at night and in a cave: they glow within 48 blocks and a few degrees of the look; the player gets Night Vision; passive animals do not glow. The mouse speed is not lowered (known gap).
4. Trophies: kill (spawn with a Dread altar or `/summon`) a boss of each family and confirm the trophy drops (7 families: wolf, vampire, hunter, Steinar, Cinder Tyrant, Nyx, Hollow Seraph; kinds 0 to 18). Place it on a floor and against a wall; the shape and the emblem match (wall plaque against the side of a block, floor figure on top); remove the support: it drops; a pickaxe takes it back; the creative tab lists it.
5. Trim templates: craft both, duplicate each (seven materials and a rock block), apply them at a smithing table to a plain Noctis set, a vanilla set and with several materials (gold, copper, diamond, amethyst, lapis, netherite): the pattern shows on the worn model in the material colour. The icon in the inventory does not show the trim (known).
6. Icons: compare the silver and spirit-iron whetstones, the rope and the hidewright's kit at 1x in the inventory and the creative tab.
7. `./gradlew.bat build`, `runGameTestServer`, `unzip -l build/libs/noctis-*.jar | grep -iE "Showcase|Preview|CastleWalk|GenScan"` prints nothing.
## Plain gear armour art pass (22/12/2026, branch wt/armour-art)

Design: [GEAR.md](GEAR.md) section 3.1. **Observed passing:** `gear_check.py` (15 sets x 4), `check.py`, `i18n_check.py` (pt_br 0 errors), `guide_check.py`, `ore_check.py`, the required GameTest run, jar free of preview classes (see the final run in the commit message). **Observed in the preview client** (`-PnoctisShowcase=armourart`): every set on armour stands, daylight and dark, front, back and side; gehenite, sunstone and wolfhide on a simulated player; glow visible in the dark.
- [ ] Wear each of the 15 sets (full set) in survival, first and third person: the horns, crests, halos, ears and tails follow the head and body, do not clip the camera in first person and do not sink into the neck or shoulders when looking up or down.
- [ ] Crouch, swim, glide with an elytra and sleep: relief pieces move with the body parts (no floating pauldrons), the elytra stays visible.
- [ ] Hold a shield, a bow drawn and a trident: arm relief (pauldrons, cuffs) does not hide the held item.
- [ ] In a dark cave and at night: gehenite, sunstone, moonsteel, spirit iron, wraithshroud, batskin and chitin glow where intended and nothing else glows; in daylight the glow does not look washed out.
- [ ] Apply a trim from a vanilla template and one of the two Noctis templates over each set: the trim stays on the flat layer and the relief does not z-fight with it.
- [ ] Put the armour on an armour stand (small and normal) and a zombie: the stand shows relief and glow, the zombie shows the flat layers only.
- [ ] Open the inventory, creative tab and the Guide: the 60 icons read at 1x next to vanilla iron, diamond and netherite (no muddy cluster, distinct per set).
- [ ] With a shader pack and with Sodium-like renderers if present: the glow layer and rigs still draw.
- [ ] Frame rate with ten players in full relief armour (about 45 cubes per piece): no visible drop.

## Plain gear, round two (21/12/2026, branch wt/gear2)

Design: [GEAR.md](GEAR.md) section 2.6. Automated, **observed passing**: `GearTest` 2085 checks inside the required `pactos` run (All 4 required tests passed), `python tools/gear_check.py`, `guide_check.py`, `i18n_check.py` (pt_br 0 errors). **Implemented and unit-tested only, still to test in play:**

1. Whetstone: hold a sword in one hand and a whetstone in the other, use it; the tooltip of the sword shows the edge and the seconds left; hit a zombie with a silver edge (about 25 percent more) and a cow (no change); wait the time out and confirm the edge is gone; log out and in during the edge. Try an Armory sword: it must refuse.
2. Quench: sneak and use Holy Water (brew it first) and a Blood Vial with a sword in the other hand; the bottle returns empty. Forge Bench: the same on the block; double time; the sword is mended a tenth.
3. Silver, sunstone and moonsteel arrows and bolts in a bow, the Hunter's Crossbow and the Gehenite Arbalest; the Repeating Crossbow still takes only arrows.
4. Bandages cure Bleeding; the Hunter's Dressing also cures Poison and Silver Poison. Armourer's and Hidewright's kits mend only the right worn pieces.
5. Quiver refuses stone, pouch refuses iron, satchel takes both; drag and drop in the inventory and in a chest.
6. Grappling hook at 24 blocks, at a wall, at the sky (nothing), the rest between uses, fall damage after a pull; rope ladder on a wall and underwater.
7. Cloak on the chest slot in powder snow; mantle: sneak in the air and in a dark cave; headlamp in a cave and above ground. Look at the three worn layers in F5 and in third person on a moving player (observed on armour stands only: `docs/gallery/gear2_worn_*.png`).
8. Potions in a brewing stand: each drop on an Awkward Potion, redstone for the long form, Holy Water from Water and Silver Dust; drink, splash (the undead take damage), a tipped arrow; the effect icons and names in both languages; Night Eyes and Wolf Sense make creatures glow.
9. Purified lumps: raw ore + silver dust, furnace and blast furnace give two ingots; jerky in a smoker and a campfire; root stew returns the bowl; werewolves drop raw beast meat.
10. The five charms in their slots with and without a pact; lapis (breath, underwater mining), emerald (luck) and bloodstone (full set removes Bleeding) armour.

## Plain gear: tools, metal armour, monster armour (21/12/2026, branch wt/gear)

Design and numbers: [GEAR.md](GEAR.md). Automated: `GearTest` (inside the required `pactos` run), `python tools/gear_check.py` (also in `tools/check.py`), `python tools/ore_check.py`, `python tools/guide_check.py`, `python tools/i18n_check.py`.

- **Implemented and checked by `GearTest` (observed when the run passes):** 32 tools and 48 armour pieces (the full sunstone set burns an undead attacker; the lamps have light 15 and 12) are registered, have item definition, model, 16x16 icon, both names, a recipe; durability matches the table; every pickaxe opens what its tier should (frostgold not diamond ore; silver and spirit iron diamond ore not obsidian; vermilion, bloodstone, moonsteel, sunstone and gehenite obsidian and ancient debris); armour points climb across the ore sets and plain gehenite stays at 28 or less; repair items work; each of the five monster materials is dropped by a creature and none is an amulet material; the silver tool and the boneplate ward helpers return the documented multipliers; a three piece set is not a full set.
- **Needs a play session (to test):**
  1. Craft one of each tool from the recipe in the Guide and in JEI; mine stone, iron, diamond, obsidian with the right tier; check the right tier tooltips and that enchanting (Efficiency, Fortune, Silk Touch, Mending) is offered.
  2. Silver pickaxe on a zombie and a vampire: about 25 percent more damage than a spirit iron pickaxe; bloodstone hit heals half a heart at most once a second; moonsteel at night, sunstone by day, vermilion in the Nether: the dig speed change.
  3. Wear each set: tooltip lines, attribute values (wolfhide sneaking, batskin jump and fall, chitin step height), shroud slow fall while sneaking and falling, chitin removes Poison, boneplate against a zombie (15 percent), silver against a vampire, frostgold in powder snow, gehenite in lava (the item does not burn).
  4. (Observed on armour stands in the preview client, front and back, see `docs/gallery/gear_worn_*.png`.) Still to do on a moving player: look at the worn model of every set in third person (F5) and in a mirror: the UV mapping of the 22 layers, the helmet opening, the arms, the boots, the leggings belt. Apply an armour trim in a smithing table: it shows on the worn piece (the inventory icon has no trim overlay).
  5. Mine spirit iron ore and frostgold ore (raw lumps), smelt and blast them, craft nuggets and blocks both ways, blast the ingot back to iron and gold, melt a silver tool and a vermilion helmet to nuggets.
  6. Kill the creatures of each table row with and without Looting III: the drop rate climbs about 21 points and the monster materials add up to 3; kill a vanilla spider, a bat and a phantom as a player and as a trap: no drop without a player.
  7. Boss kills: the guaranteed share lands in the drops (Fenrath, the elders, Maren, Steinar, Vharn, Nyx, the Seraph).
  7c. Craft layer: craft silver dust, moonsilver and dawngold; drink each of the six tonics (one effect, bottle returns); shear a sheep with silver and moonsilver shears; place and break each of the 12 decorative blocks (pickaxe required except hide patchwork; they drop themselves); open the creative tabs and look for tonics under Alchemy, shears under Arsenal, blocks under Building.
  7b. Moonsteel and sunstone: a moonsteel sword-like hit (axe) at night under the open sky against the same hit by day: 15 percent more; full moonsteel set at night shows Speed I and no particles; sunstone axe on a zombie sets it alight; full sunstone set, let a skeleton shoot or a zombie hit you: it burns; the lamps light the room (15 and 12), break by hand and drop themselves; four shards and a glass pane craft a sunstone lamp.
  8. Creative inventory: the tools are in Arsenal, the armour in Armour, the metal items and the five monster materials in Materials, the blocks in the terrain tab.
  9. Multiplayer: a dedicated server and a client with the same JAR; the passive hooks run on the server; no desync of the attribute tooltips.

## Spell visuals, legacy arts, Might builds and Elites (21/12/2026, branch wt/spells)

- **Implemented and passing, GameTest:** `SpellTest` 240 checks (section 10: the legacy arts are scaled exactly once, ratio against a hook of x2 is about 2, the production hook is not squared, the cap holds, the seven blunderbuss pellets land, no friendly fire); `MightTest` 1246 checks (`eliteChance` bounds and monotone, `elite` false at level 20, true at level 100 with the tag and the name, health above 3x a native, never twice; `artGear` 1 at level 1, 2.0 at 100, monotone; `spellMult` under 10).
- **Measured, simulation (`python tools/might_sim.py --check`, passes):** five builds per pact at levels 10/30/60/100, parties of one to four, arts share, lone Elites; tables in BALANCE.md.
- **Observed, preview client:** the five spell sheets of docs/gallery were recaptured; the bolt and the chain no longer read as red boxes (POWERS section 9 lists what is still weak).
- **Inferred, not seen:** Elites in a live world (name, health bar, frequency); the Might HUD refreshing when the language is changed in the options screen; the particle cost of the new cues in a four player fight (the per-tick budgets were not changed, the cue budget of 40 still applies).
- [ ] Cast Blood Bolt, Icicle Lance, Chain Lightning, Crimson Chain on zombies at 8 and 20 blocks in a dark and a bright place: a glowing head, a thinning trail, a flash and a scorch at the end; chains show links (blood) or jagged arcs (storm); nothing remains afterwards.
- [ ] Set Particles to Decreased and Minimal: the cues thin out and the game does not stall; with the pact power keys held for 30 seconds there is no frame drop.
- [ ] Change the language in the options while the Might HUD is on screen: the tier and threat texts change at once.
- [ ] With a level 60 or higher character, spawn zombies around you (night, dark room): about one in ten is "Elite Zombie", tougher and harder hitting, same XP; none appear for a level 30 character.
- [ ] Dawn lance on a zombie: about double the damage of the same lance on a pig; the Gunwarden blunderbuss on a werewolf is x1.5.

## Structures phase 12: the dungeon-engine buildings reachable on foot (21/12/2026, branch wt/structures4)

- **Implemented:** root-cause fixes in `tools/dungeons.py`, `tools/dungeon_ring.py`, `tools/bjorn_hall.py` (gallows_fort road, yard gate and plateau fill; ivory_colossus seat door, sword notch, reliquary stair, shaft landing; bjornheim stair tops; silver_mine shaft doorways; basalt_prison entrance, cell-door plates, landing aisles, crown flight and arena gate; void_cathedral east transept portal; astral_observatory second dome cut; bone_colosseum box stairs; glacial_catacombs hut landing and descent moved), the regenerated NBT of those ten structures, `tools/strict_walk.py` (ground layer from `DT`, dimension, explicit air, End, wading, crawl holes, swim and false-wall split), `tools/strict_gap.py`, `CastleWalk` wading.
- **Observed:** `python tools/strict_walk.py <id> --secrets` over all 21: every container reached on foot except the designed secrets (crimson_castle 3, witchfinder_spire 1, bone_basilica 3, end_ossuary 1, astral_observatory 1, drowned_abbey 1, sunken_catacombs 2), none lost. Java natural probe, seed 26012026, `+whole`: ivory_colossus 12 of 12 chests, silver_mine 12 of 12 chests and 13 of 15 barrels, bjornheim_mead_hall 31 of 31 chests and 93 of 93 barrels, bone_colosseum 11 of 11, drowned_abbey 12 of 13. prop_lint, support_lint, coherence_lint, check_dungeons (348 templates), check_books (0 errors), grounding and waterproof checks, `tools/check.py` pass.
- **Observed, not fixed:** the world places only 11 of 18 tiles of gallows_fort at seed 26012026 (also 14 of 17 blood_citadel, 17 of 19 bone_basilica), the road tile among the missing, so the Java probe still reads 0 of 14 chests there; raising `max_distance_from_center.horizontal` to 100 did not change it. The probe cannot judge Nether and End starts or buried glacial_catacombs (0 reached before and after).
- **Inferred, not seen:** that a player can use the basalt pressure plates and the iron doors the way the walker assumes (a plate within two cells opens the door); that the bone_colosseum stands in a natural terrain read as in the flat pad; that the aisles in the basalt tower read as aisles and not as holes in the cell walls.
- [ ] gallows_fort in a world where all 18 tiles are placed: walk the road from the foot of the hill to the gate, into the yard, through the south opening of the yard wall into the pit, and check that no part of the plateau hangs over air.
- [ ] basalt_prison: enter at the south door, take each flight (every landing opens to the walkway through a three-wide gap), step on the plate beside a closed cell door and see it open, reach the Warden's yard and the arena through the parapet opening.
- [ ] ivory_colossus: from between the feet to the seat door, up the inner stair to the reliquary (the last three steps are open), the three chests; the east spiral shaft up to the tomb hall.
- [ ] bjornheim_mead_hall: both stair wings (north and south): down the spiral into the Bear Pit, the cellar and the vault.
- [ ] silver_mine: from the shaft landing at each of the three levels through a doorway into the drift.
- [ ] void_cathedral east transept portal, astral_observatory dome door (two blocks), bone_colosseum stair to a spectator box, glacial_catacombs descent beside the corridor from the north hall.

## Structures phase 11: crimson_castle and witchfinder_spire reachable (21/12/2026, branch wt/structures3)

- **Implemented:** `building(stair_z=)` and the spire gate towers (`tools/dungeons.py`), `grade_road()` for the castle road, `rooms.hang_light` no longer hangs lamps at head height, `strict_walk.py` whole-structure mode (`--secrets`, `--variants`, grass, fill, iron door with button, hanging lanterns solid), `CastleWalk` whole-structure line (`NOCTIS_WALK_WHOLE`) and iron-door-with-button rule; both structures regenerated with `regen_structure.sh`.
- **Observed:** `strict_walk.py crimson_castle witchfinder_spire --secrets --variants`: castle 135 of 138 containers on foot, 3 by pick or dive (two cracked-brick caches, the diver's pit), 0 lost; spire 11 of 12 on foot, 1 by pick (false-wall cache), 0 lost, same for the 20 variant swaps. Natural probe seed 26012026: spire start piece 2 of 2 chests (was 0 of 2), `witchfinder_spire+whole` 7 of 8 chests and 4 of 4 barrels, `crimson_castle+whole` 35 of 38 chests and 100 of 100 barrels (misses are the three secrets). prop_lint, support_lint 0; coherence hard defects at or under baseline; audit_structures 0 findings for both; check_dungeons, check_books 0 errors; photographs `docs/gallery/struct-p10b-*.png`.
- **Inferred, not seen:** that the unreached secrets open by pick or by swimming exactly as the Python model assumes (cracked bricks mined, the flooded cistern dived); that a player can really run up the castle road at normal speed (every step is at most one block and has head room in the model and the Java walk; nobody played it).
- **Known weak:** the castle road is a narrow flight of steps between low walls up a rubble crag, not an avenue; other dungeon-engine buildings (gallows_fort, blood_citadel, cinder_forge, bone_basilica and others) read 0 on foot in the stitched model and were not investigated; lamps in other structures are still at head height until they are regenerated.
- [ ] Walk from the ground at the foot of the crimson_castle crag to the gate on foot (no jumping beyond one block), then down into the dungeon through the exit hut, and open the three treasury chests.
- [ ] Walk the witchfinder_spire from the gate to the crown and the boss arena: the first step of every flight is on the floor, no flight ends in a wall.
- [ ] In crimson_castle walk the reliquary and the west and east halls: no hanging lantern hits your head in a doorway or aisle.
- [ ] Mine the cracked bricks of the crypt cache and the hidden study and swim to the diver's pit to confirm the three secrets open.

## Structures phase 10 (21/12/2026, branch wt/structures3)

- **Implemented:** strict `CastleWalk` (collision shapes, iron doors closed, strict chest reach, `loose=` and `lid_blocked=` counters, env `NOCTIS_WALK_TRACE`, `NOCTIS_WALK_BLOCKERS`, `NOCTIS_WALK_OLD`), `tools/strict_walk.py`, bone_colosseum barracks yard and stations, plague_asylum restraint room gibbets and cage blocks (`at:` tokens), `grounding.py` `ground_json` and `BEARD_KEPT`, the `regen_structure.sh` guard.
- **Observed:** `strict_walk.py penitent_monastery thorn_court` 41 of 41 containers; natural strict probe (seed 26012026, Java walker) thorn_court 22 of 22 chests, bloodmaw_camp 3 of 3, penitent_monastery 7 of 7, gallows_fort 3 of 3, seraph_gate 4 of 4; `grounding.py --check` ok; `audit_structures` bone_colosseum 0 findings, plague_asylum 2 (the old `room_bare` library and records); `prop_lint` and `support_lint` 0 in 915 templates; photographs in `docs/gallery/struct-p10-*.png`.
- **Observed, failing then, fixed in phase 11 (above):** natural strict probe crimson_castle 0 of 3 chests and witchfinder_spire 0 of 2 chests (loose rule too).
- **Inferred, not run in a game:** the phase 9 penitent_monastery "6 of 7" was the sign-at-head-height false negative of the old walker, not a template defect.
- **To test (not played):** walk the colosseum barracks and the restraint room and judge whether the drill lines and gibbets read as work and punishment; walk the crimson_castle and witchfinder_spire upper storeys and see whether the stairs reach them from the ground floor; try the bastion barracks roles.
- Regression check for the guard: change one number in a `LIMITS` entry or add a beard to a structure outside `BEARD_KEPT` and confirm `python tools/grounding.py --check` and `bash tools/regen_structure.sh <id>` exit non-zero.

## Structures phase 9 (20/12/2026, branch wt/structures3)

- **Implemented:** work stations (`tools/stations.py`), bastion roles, werewolf hoard cave rewrite, orphan chair and bed fixes, `tools/audit_patch.py`, cave lectern books, thorn_court `max_wet` 15, castle walker climbs ladders.
- **Observed:** lints and checks pass (coherence hard defects 0, prop 0, support 0, check_books 0 errors, pt_br 0 errors, build, GameTest 4 of 4, jar clean). Natural probe on seed 26012026: thorn_court 22/22, seraph_gate 4/4, bloodmaw_camp 3/3, penitent_monastery 6/7. Stitched captures in `docs/gallery/struct-p9-*.png`.
- **To test (not played):** walk the cell hall, asylum rooms, colosseum barracks and the hoard cave and judge whether each group reads as a work station; check that stations do not block doors when the structure is rotated; thorn_court on three more seeds and on a slope; open a bloodmaw cellar hatch by hand; penitent_monastery spawner-room chest at (54,31,13) is still unreachable by the walker; vesper_castle bastion rooms in game (the lectern books on the former lone-chair spots).
- This closes the earlier line about empty torture and cell-hall floors, the 4 identical bastion rooms and lone armchairs as far as lints can tell; the owner has not seen it.

## Place names, second pass (21/12/2026, branch wt/names)

**Implemented.** See the CHANGELOG entry of the same date and [PLACE_NAMES](PLACE_NAMES.md).

**Observed.**
- `python tools/place_names.py --check`: 2856 word parts, 78 kinds, 115 structures (34 of 34 vanilla), longest name 22 letters, raw repeats 479 in 5000 draws (was 797), harsh-letter-group share under 0.5 percent in every culture, golden file current. `--review` for the figures per culture.
- `runGameTestServer`: `PlaceNamesTest` 8491 checks passed (was 7378): the 34 vanilla ids, the 11 new kinds, the minor cap at 1024 while a castle is still named, the hidden reach, `PlaceBook.shown`, the fallback article in both languages.
- `python tools/ore_check.py`: 39 ores, 0 problems, with the new legibility gate (fewest vein pixels differing from the rock by delta E 20: 39 coal, 44 sunstone, 45 bloodstone).
- `tools/i18n_check.py` pt_br 0 errors; `guide_check.py` OK; the `tools/place_prep_pt.py --check` finds no template left.

**Inferred, not seen in a client.** The sheets of the realm ores judged at 1x and 8x only; the discovery of a mineshaft (hidden reach 12 below, 30 above, 20 across) is a guess that has not been felt in play.

**Still to test (by hand).**
1. Swim to a shipwreck and dig up buried treasure in a new world: each gets a name once; the title is not shown from the surface above a mineshaft or a buried chest until you are near it; the Gazetteer lists them after the villages.
2. Fly over a mineshaft, an igloo, an ocean ruin, a trail ruin and a Nether fossil: names read right in en_us and pt_br ("O Naufrágio de Weeping Heron", "As Ruínas Afundadas de ...").
3. Generate a very large area (thousands of chunks) and look at `PlaceNames` size in the log: minors stop at 1024 with one warning and castles are still named.
4. Quest and dialogue line in pt_br at a settlement whose name has not been recorded yet: "na Aldeia dos Caçadores", never "de Aldeia ...".
5. Gehena: look for coal in a cave in the dark and in a lit tunnel; the embers should glow without making it look like gold or redstone. Spirit iron, gloam copper and silverroot lapis against gloamstone.

## Place names (21/12/2026, branch wt/names)

**Implemented.** Generator, registry, discovery title, consumers, Gazetteer, guide page, `/noctis places`. See [PLACE_NAMES](PLACE_NAMES.md).

**Observed.**
- `python tools/place_names.py --check`: 2369 word parts, 71 kinds, 105 structures, 20000 draws clean, 3 x 5000 placements unique (raw repeat rate about 14.5 percent before the registry fixes it), golden file current.
- `runGameTestServer`: all 4 required tests passed; `PlaceNamesTest` ran 7378 checks (golden parity Java against Python, determinism, uniqueness, registry NBT round trip and cap, lang keys in en_us and pt_br, wire codec, discovery once per player, fallback, Gazetteer). A first run failed one check (a three-letter name of a werewolf den); the minimum word length is now four.
- Preview client (`-PnoctisShowcase=places`): the title and subtitle appear in the right colour for castle, crypt and camp, and in pt_br ([gallery](gallery/names-castle.png), [pt_br](gallery/names-chapel-pt.png)). A long name overflowed the screen in the first capture; fixed and recaptured.
- `check_dungeons.py`, `check_books.py` 0 errors, `guide_check.py` OK (244 pages), `i18n_check.py` pt_br 0 errors.

**Review fixes (22/12/2026), observed.** `python tools/place_names.py --check` (title rules, 0.30 percent word cap, 14 founding lines per culture, Java and Python parity); `python tools/place_prep_pt.py --check`; `tools/i18n_check.py` pt_br 0 errors; `check_books.py` 0 errors; `guide_check.py` OK; Gradle: `build`, jar free of Showcase, Preview, CastleWalk and GenScan, full `runGameTestServer` (see the report of the integrator for the final run). **Inferred, not seen in a client:** the scholar option, the library loot chance (35 percent, checked only by the loader), the book rewriting when opened (`RightClickItem`, then the inventory is resent), the paged sync.

**Still to test (by hand), added by the review.**
- Talk to a scholar after discovering two places: "Do you keep a record of the places hereabouts?" gives a Gazetteer; talk again and it updates the book you carry (no second book). Before any discovery it says there is nothing to record.
- Open a library chest in a town: about one in three holds a blank Gazetteer; right click it, it fills with your places (and shows "Nothing is written yet" when you have none); another player opening the same copy sees their own places.
- Hold a Gazetteer, discover a new place, open the book: the new place is there.
- In pt_br, read dialogue with `{place}` and `{near}` ("chegar ao Castelo X", "na Capela de Santa Orsa"), a quest title ("Defenda as muralhas do Castelo X"), an omen ("perto do ...") and the chronicle (`/noctis world chronicle`).
- Ask a faction's NPC for gossip: the rumour names a place of that faction; with the brain off the old line returns.
- Pre-existing world: log in, then `/noctis places all` lists the settlements of the world brain with names within a minute (adopt), and walking through their chunks does not give a second name.
- Relog with more than 1024 places discovered (use `/noctis places all reveal` in a world with many structures): nothing is forgotten.
- Leave a world and join another on the same client: the places list of the first world is not shown.

**Still to test (by hand).**
1. A new world: walk to a village, an outpost, a Noctis castle and a crypt; each shows a different name once, never again on the same visit.
2. Reload and relog: the names are the same; `/noctis places` lists them; `/noctis places gazetteer` gives a readable book.
3. Two players: the title shows only to the one who arrived; the other player's list stays separate.
4. A world saved before this branch: places gain names as chunks are revisited; nothing crashes.
5. Dialogue, quest and omen lines in en_us and pt_br with an instance name (check the "de {place}" lines in Portuguese).
6. `placeTitles=false` and `placeNames=false` in the config.
7. The atlas branch reading `PlaceNet.known()`; renumbering of the network registrar.

## Might, review fixes (20/12/2026, branch wt/might)

- **Nemesis flake (21/12/2026).** **Implemented and passing:** `NemesisBodyTest.kneelsEveryTime` runs 30 rounds of the downed scenario on a rank 3 body at Blood Level 40, every second body made an Elite and dressed again (the stale virtual health that used to make `downed` fail about one run in twenty); it asserts the health of the rank and that a blow of four times its health kneels the body. **Observed:** disabled fix, 15 failed rounds of 30; temporary 200-round loop, 10 failures before and 0 after. **Still to test:** a Nemesis fight at level 40 in a real world with the natural Elite roll (only the GameTest path was run).
- **Implemented and passing:** `MightTest` now also checks a relog (health fraction restored, not healed; a second relog; a disconnect before the first apply; a level and a stage that heal only what they add; a respawn at full health; turning; a mortal keeps no fraction), `fairLevel` (alone, equals, a level-1 friend with a level-40 player, margin and monotonicity over a grid), `difficultyEase` and a zombie raised at level 30 under each difficulty, `partyFactor`, `healAmount` and `healBoss`, and `stridePercent` while sprinting. 1,171 checks in the GameTest run. `python -I tools/might_sim.py --check` (ranged packs, raid packs, Nemesis duels, path spread, -20 levels for every path), `python -I tools/pacing_sim.py --check`.
- **To test in a client (nobody has):** log out at 40 percent health as a level-60 werewolf and back in: the bar must come back at 40 percent, not full; a level-1 and a level-40 player together against Overworld natives (their health should read like level 11); a boss with two players (it should take about 1.25 times as long, not half); a vampire's lifesteal on an Elder; the Build panel speed while sprinting (unchanged); the readout plate (the five pip bars under the title are not cut at the edge) at the three GUI scales; the Nightblade art with and without a target; every legacy art against a dummy at level 1 and level 100 (x1.30 and x4.27 of the old numbers); Easy and Hard difficulty against the same raid.
- **Test flake.** In an earlier run three GameTests failed once and passed on the next run. `CompactTest.trialWrit` is the suspect (it searched 96 blocks around the player for Trial bosses while other tests of the same level spawn their own; it now searches 32 blocks around the altar and prints the bosses it found when it fails). Not reproduced in the full runs since; treated as load-related cross-test pollution, not as a Might bug.

## Might: the power fantasy (20/12/2026, branch wt/might)

- **Implemented and passing:** `python -I tools/might_sim.py --check` (every band holds); `python -I tools/pacing_sim.py --check`; `MightTest` inside `runGameTestServer` (formulas monotonic and bounded, caps, path identity, rating golden values, jump on turning, no stacking on repeated `apply`, clean removal when the pact is erased, payload round trip); build, jar free of Preview and test classes; i18n pt_br 0 errors; guide check.
- **Observed (model only):** a fresh turned player kills a zombie in 1.2 to 1.8 hits (a mortal in iron 2.9) and loses 10 to 14 percent against four vanilla mobs (a mortal 90 percent); boss fights 65 to 142 seconds with margin x1.1 to x1.9 at the intended level.
- **To test in a client (nobody has):** turn on a fresh world and compare a zombie, a husk pack and a night in the Overworld with a mortal; check the Power Level readout, the tier aura budget (at most 15 particles a second), the flash and sound at a level-up and a tier-up, the threat word on a Fiend, a Dread boss and a raider; the four lines in the Build panel; the bars of Gehena fiends with virtual health above 1024; a kill's Blood XP in Gehena (should match the old table); a boss fight at its level and 20 levels under; multiplayer with two bound players (the world rises with the strongest near); relog and death (no stacked modifiers, health full after turning); a Caster and an Archer Web build, which the model does not cover; the config switches `mightHud`, `mightAura`, `mightThreat`.
## Spells anywhere (20/12/2026, branch wt/spells; review fixes the same day)

- **Implemented and passing, GameTest (`SpellTest`, run by `pactos`, or alone with `-PnoctisSpellOnly`):** 232 checks. Every innate power and every targetless art must show something (particles, props, cues, fields, flights, runes, effects, movement, absorption are counted; the log prints the counts per power). With a zombie in the path 9 or more of the 15 powers hurt it. Combos have bands of about 5% (fire on a bleeding foe x1.3, a frozen foe x1.35, Gloom x1.4, holy x2 on the undead, measured net of the Blood Web's flat bonus). No Blood Level scaling (level 1 and 100 deal the same), the power hook doubles, a bad hook is 1. Half armour for PHYS and SILVER, magic ignores it. Gap per spell, the hit cap, 16 hits a second. PvP off, flagged duellists only. Global caps with 16 casters (48 fields, 24 runes, 32 flights, 96 releases) and the oldest entry going first. Prints `NOCTIS SPELLS n checks passed`.
- **Measured, stress test:** 176 casts (all 5 powers and 6 arts for each of 16 players) in one server tick. Uncapped it asked for about 8,900 particles over the 41 ticks of the test (700 sent in the first tick and again in every later busy tick, about 8,000 refused in all; the figure varies a little between runs); props 60 of a cap of 60, cues 40 of 40; the worst later tick also stayed at 700. This proves the caps hold, not that 16 real players cost nothing: a dedicated-server profile is still to do.
- **Observed, preview client (`-PnoctisShowcase=spells`, docs/gallery/spells-*.png):** the arts sheets were recaptured at night with husks in front and a label per frame; see POWERS section 9 for what each frame shows and what is still weak.
- [ ] Press each of the 5 power keys in an empty field for the three pacts: something visible happens every time, energy is spent, the cooldown shows; no "No monsters in sight".
- [ ] Face a zombie 12 blocks away off-centre and cast Blood Tide, Sunburst, Icicle Lance: the aim assist picks it.
- [ ] Gloom then Hemorrhage on the same zombie: the shroud is spent for +40%. Burn a bleeding mob: +30%.
- [ ] Soul Harvest, Moonquake, Judgment: the telegraph appears before the hit; walking out of it avoids the damage.
- [ ] Crimson Ward and Iron Hide: the gold hearts appear (absorption was silently zero before this pass).
- [ ] Stack four Caltrops or Gloom fields on one boss: it takes one hit per field type every 15 ticks, not four.
- [ ] Tamed wolf, thrall, villager and iron golem stand in a nova: none is hurt. Two players in a nova: neither is hurt.
- [ ] `spellPvp=true` plus both players flagged by a duel system: spells hurt; with only one flagged: they do not.
- [ ] Shake: big casts shake the camera; `spellShake=false` or `spellShakeScale=0` turns it off. Check it is comfortable.
- [ ] Spam a power key and a cheap art for 30 seconds with four players: no TPS drop, no particle storm.
- [ ] Multiplayer: another player sees the effects and the shake only when near.
- [ ] After merging wt/might and the `Bloodline.java` edits of POWERS section 8: Nightblade signature with nothing in sight dashes; the Strigoi bat sigil and the Dawn lance scale with the hook.
## Ores of the realms (20/12/2026, branch wt/ores)

- [x] **Implemented and passing:** `python tools/ore_check.py --audit` (39 ore blocks, 0 problems: texture, state, glow, loot, en and pt_br names, tags, feature in exactly one realm, smelting recipe, Guide mention, no vanilla block in a realm ore feature, no orphan `*_ore.png`, no orphan placed ore feature); `tools/check.py` runs it; `python tools/guide_check.py` (244 pages); `python tools/i18n_check.py` (pt_br 0 errors); `check_dungeons.py`, `check_books.py` (0 errors); `./gradlew.bat build` and the jar holds no Showcase, Preview, CastleWalk or GenScan class.
- [x] **GameTest `OreTest` (inside `PactTest`), passing, "All 4 required tests passed" (rerun 20/12/2026 after the review pass):** for each of the 19 ores: registered block and item, hardness equals the Java table, requires the correct tool, in `mineable/pickaxe`, in at most one `needs_*_tool` tag and a wooden, iron and diamond pickaxe open exactly what the tier says, in `c:ores`, English and Brazilian Portuguese names present and different; loot table: 12 Silk Touch rolls drop exactly the block, 160 rolls at Fortune 0 never drop the block and never nothing, Fortune III never loses and (where the table has a bonus) raises the first drop; the 160-roll drop sums are printed (`NOCTIS ORE LOOT ...`, copied into docs/BALANCE.md). Real generation, bounded (windows of 4 x 4 chunks, 15 s each, about 30 s in all; `NOCTIS_ORE_RADIUS=4` for 64-chunk windows): Gehena (40,40) and Limiar (40,40), then the highest peak found in each realm (a search over a 64-block grid, no chunk generated): every block read, no vanilla ore, no ore of the other realm, heights inside the realm, coal not below y -8, every common ore of the realm present in the asserted window, and EMERALD present under the mountain biome of both realms (8 blocks in the Gehena window, 15 in the Limiar one) (`NOCTIS ORE COUNTS ...`, `NOCTIS ORE MOUNTAIN ...`, table in docs/ORES.md). The first version of the probe found 3 and 0 emerald blocks and the assertion failed: the feature was rewritten to start from the surface heightmap.
- [x] **Vanilla-vein textures (20/12/2026, owner order: the same ore texture, only the stone changes).** Implemented: `tools/tex_realm_ores2.py`; the old drawn faces are gone, so the paragraph below describes the superseded drawn version (its weak list no longer applies). **Observed on a sheet** (`docs/gallery/ores-realms-0.3.png`: vanilla twin | ours | ours among eight tiles of its rock | 3 x 3 wall | glow pass) **and in a real client** (`-PnoctisPreview -PnoctisShowcase=tex`, `docs/gallery/ores-realms-ingame-0.3.png`, six captures, ours left of each vanilla twin at noon, lit and unlit redstone included; view mirrored): all 19 blocks render, no missing texture, the glow overlay and the lit redstone faces work. Eyes first (EYE_LEDGER, 19 rows): 18 OK, 1 weak (abyssal coal is black speckle on black rock); spirit iron, gloam copper and silverroot lapis are the softest on gloamstone. **Measured:** vein pixels per ore 44 to 86 (coal 47), glow pixels 24 to 49 on the 13 glowing ores. **Checks run after the change (all passed):** `./gradlew.bat build` (the jar holds 0 Showcase, Preview, CastleWalk or GenScan classes), `runGameTestServer` (All 4 required tests passed), `ore_check.py` (39 ores, 0 problems), `check.py`, `i18n_check.py` (pt_br 0 errors), `guide_check.py` (244 pages). **To test by a person:** walk Gehena and the Limiar underground at night with the glow overlay (does the lightest 45 percent of a vein look right in the dark; does abyssal coal need a stronger read); judge whether an ore wall beside plain rock shows a tile edge; decide whether Gehena slate (violet-black) and gloamstone (blue-grey) say enough about the realm now that the ore shapes are vanilla. **Not observed:** dusk, a dark cave, generated terrain.
- [x] **Observed in a real client, again after the review pass** (`-PnoctisPreview -PnoctisShowcase=tex`, `docs/gallery/ores-realms-ingame-0.3.png`, six captures joined: ours on the left of each vanilla twin, 3 x 3 cubes at noon; the last two rows hold the lit and unlit redstone pairs): the 19 blocks render with the new models (host look, glow overlay, no missing texture or purple); abyssal slate and gloamstone beside them for the host. The lit redstone ores (`lit=true`) use their own faces and plainly differ from the unlit ones (bright pink halo, every ore pixel emissive); in the earlier capture the lit state was identical to the unlit one (a finding of the review, fixed). Judgement, eyes first: each ore reads as its family and not as a recolour; spirit iron now reads as iron and abyssal diamond as cut crystal. **Weak (7 rows in `docs/EYE_LEDGER.csv`):** silverroot diamond and silverroot lapis (the silver root is louder than the gems), gloam bloodstone (red icicles), gloam moonsteel (murky at 1:1), abyssal diamond (busy), moonlit redstone and gloam sunstone (one big motif per tile makes a visible lattice on a wall; vanilla ore has denser small clusters). `docs/gallery/ores-realms-0.3.png` is the 8x sheet (vanilla twin, ours, 3 x 3, glow pass, 1:1). `tools/compare.py` marks most faces FAIL (tones, span, contrast above the vanilla band). Not observed: dusk or night, the glow in a dark cave, the blocks inside generated terrain.
- [x] **Measured:** the generation probe (docs/ORES.md), before and after the review pass: the Gehena flesh maw (rock `flesh_block`) hosted no ore and now does (64 chunks: coal 1837 to 8845, copper 847 to 3889, iron 591 to 5290, gold 433 to 2034, lapis 267 to 1669, diamond 374 to 890); Limiar counts follow the nominal vein sizes (coal 150 and iron 87 blocks per chunk). Emerald was absent at first and is now generated under the four mountain biomes (probe: 8 and 15 blocks in 16 chunks of the two highest peaks; only those two windows were measured). Loot sums (160 rolls, per block, Fortune 0 and III): abyssal copper 4.05 and 9.25, gloam copper 3.5 and 7.9, silverroot diamond 1.0 and 2.3 with 29 spirit quartz; `python tools/brain_sim.py` gives the same history as before (economy unchanged: it never reads ores).
- [ ] **To test by a person:** mine each ore in survival with a wooden, stone, iron and diamond pickaxe (Gehena gold, redstone and emerald need diamond; Gehena copper, iron, lapis and the Limiar gold, redstone, diamond, emerald, bloodstone and sunstone need iron); Silk Touch and Fortune III on every ore; smelt and blast every ore; redstone ores light up and glow when touched; walk the Gehena flesh maw and check that its ore wall reads as ore and not as a rash on flesh; find emerald (rare: judge whether one block in two chunks is too little) (Obsidian Spires, Glacier of Sorrow, Glass Cliffs, Shrine Downs); fly through Gehena and the Limiar at the surface and underground and judge the glow in the dark; check that no vanilla ore is generated in either realm in an existing world (chunks generated before this pass keep their old ores: no migration is kept, the mod is unreleased); JEI shows the 19 items with their ores tag; read the Guide page "Ores of the Realms" in both languages.
- [ ] **Not run:** a full second pass of `python tools/generate.py` (it stops in `tools/twilight.py` before reaching the ore steps, as noted for round 17); `tools/gehena_census.py` aborts with `KeyError: 'minecraft:villages'` without the vanilla data (unrelated to ores, not changed here), `tools/limiar_census.py` ends with `FAILED` on two rare-biome shares under 1 percent (pale_heath, gloam_marsh); biome shares do not depend on ore features, but I did not run it on the commit before this pass to prove it.
## Atlas 5: structure models on the map (21/12/2026, branch wt/atlas)

- **Implemented and passing (GameTest, required `pactos`):** `MinisTest` (inside `AtlasTest`, 1153 checks in all): the baked file loads and holds a model for every place of the atlas, a damaged or foreign file is refused, rotation maths and wall faces for all four turns and the mirror, mesh determinism and bounds, three levels of detail, the cap by quality (none, 24, 64), nearest first and the same answer every time, the switch off draws nothing, an old filter word gets the layer on once, the places payload with poses (codec and size), the saved pose (and a pose without a discovery dropped), placement at a pose and on the relief. `python tools/atlas_minis.py --check` (in `tools/check.py`): ids complete, sizes bounded, six models re-baked identical.
- **Observed (capture client, natural seed 7, `-PnoctisShowcase=atlasminis`, `atlasminibench`):** 11 staged structures at the default zoom and zoomed in (castle, cathedral, town, colosseum, hunter village, camp, spire, crypt, circle), top view, far view, switch off, icon hidden, Portuguese; counters with models off: 0 placed, 0 drawn, 0 draw calls; with models on at MEDIUM 24 and at HIGH 64 draw calls. Numbers in ATLAS.md section 13.
- **Inferred, not seen:** that the pose the server reads from a real jigsaw start matches the staged poses of the capture (the capture stages poses with the offset 0; the pose code is tested through the codec and the save, not against a real generated structure of every type).
- **To test by a person (client and server on the same JAR, registrar "18"):**
  1. Discover a village, a castle and a camp in a fresh world, open the map (M): each stands on the relief as a model, turned as the real one is, the icon and the proper name above it. Walk round the real castle and compare the towers, the gate side and the wall.
  2. Fly to a structure whose chunk was not loaded when found (use the Gazetteer discovery): its model must still appear (turned north, on the ground) and not crash.
  3. Zoom out to the far view: models shrink to one block, then to the icon alone; zoom in again with no stall (6 meshes a frame at most).
  4. Filters, Layers, *Structure models* off: no model, no extra draw; on again: they return. The same in the options screen. Switch the quality to LOW (flat map): no models. MEDIUM: at most 24, HIGH: at most 64 (discover more than that).
  5. *Hide the icon on a close model*: the icon of a big model hides, the name stays, the icon returns under the pointer. Hover and click on the body of a model: the same tooltip and menu as the icon.
  6. Undiscovered places have no model anywhere (fog of war): check next to an undiscovered village.
  7. Two players on a server: each sees only the models of the places they discovered. Relog: the poses come back (saved with the discovery). Change dimension: the models of the other world are not drawn.
  8. A world from before this change (no poses saved): old discoveries show their model on the ground turned north, new ones turned right.
  9. Portuguese: *Modelos das estruturas* and *Ocultar o ícone num modelo próximo*.

## Atlas 4: place names, options, compact compass (21/12/2026, branch wt/atlas)

- **Implemented and passing (GameTest, required `pactos`):** `AtlasPlacesTest` (merge of the atlas list with the names: nearest pair gets the name, no duplicates, a named place the atlas lacks is added; `TileRetry` back-off and cap; the eviction rule; beacon fade), `AtlasOptionsTest` (defaults, clamps of width and opacity, the compass and beacon gates for all 32 combinations, fade distances, castle icons by culture, boss and Nemesis tiers, both icon sheets have one distinct cell per icon), `AtlasCompassTest` (12 px strip, tick lengths), `AtlasTest` (discovery within 128 blocks is the same place).
- **Observed (capture client, natural seed 7):** the options screen at GUI scales 1, 2 and 3, compass at the top and at the bottom, English and Portuguese (`docs/gallery/atlas-options-*.png`); the compact compass at scales 1 to 3; the map at scales 1 to 3 in both languages; counters with the compass off (0 frames, 0 beacon frames) and on.
- **Skyrim style compass (observed, capture client):** white pictograms over snow and in a deepslate room at GUI scales 1 to 3, coloured style, waypoint dot (`docs/gallery/atlas-compass-*.png`); a default check in `AtlasOptionsTest`. **To test by a person:** the style switch in the options screen with the compass live, the dim grey of unfollowed quests on snow, a waypoint with a chosen colour and the dot option, night and nether lighting.
- **To test by a person:** the options from the pause menu and the Mods screen; rebinding the options key; every switch with the compass behind it; a very narrow window with the options screen; the beacons with a real camera in third person; the plates and the coloured pictures at GUI scales 1 to 3 on a dense town; `vanillaBars` on a server that has players (the locator bar must come back); multiplayer; the key names in Controls.

## Atlas 3: block map, waypoints, filters (20/12/2026, branch wt/atlas)

- **Implemented and passing (GameTest, required `pactos`):** `AtlasTest` waypoint rules (add, clean names, refuse near duplicates, cap 64, edit, hide, here, delete, rate limit 8 a second, death mark), filters, MarkList/MarkAct/Info codec round trips, save and load of marks; `AtlasMapTest` block mesh (columns, terrace walls, water ranges, LOD steps, seams, store, bench).
- **Observed (capture client, natural seed 7, en_us and pt_br, GUI scales 1, 3, 4):** block relief, Quests, Filters, Waypoints and Legend panels, editor, context menu, search, top view with grid, compass with waypoints, floating waypoint markers; benchmark scene `atlasbench` (numbers in docs/ATLAS.md section 10); images `docs/gallery/atlas-*.png`.
- **To test by a person:** drag, zoom and pan with real input; place, rename and delete waypoints; relog (waypoints survive); die (death waypoint appears, can be hidden); two players on a server; resource pack reload with the map open; window narrower than 640 px; GUI scale 1 in pt_br; Nether, End, Gehena, Threshold tabs; HIGH quality on integrated graphics; 64 waypoints and the cap message; the key `B` in the Hall of Oaths (refused).

## Atlas 2: compass (20/12/2026, branch wt/atlas)

- **Implemented and passing:** `AtlasCompassTest` (bearing and offset in all four facings, wrap at 0 and 180, source x never leaves the picture, fade monotone, baked strip seam, letters at the four points, pt_br letters, tick lengths, nearest places against brute force).
- **Observed:** preview scene `atlas` (flat world): compass at yaw 15, -50 and 150 with three followed quests, a tracked Nemesis and four places; the Discovered line; the experience bar stays untouched.
- **To test by a person:** boss fight with the compass (it moves under the bars), `O` toggle, BOTTOM placement, language switch without restart, F1, a cutscene mod, a horse.

## Atlas 1: quest tracking (20/12/2026, branch wt/atlas)

- **Implemented and passing:** `AtlasTest` inside the required `pactos` GameTest: place table (ids unique, every structure JSON has a place, key packing at the extremes), follow rules (cap 5, order, auto-follow, prune, save and load, damaged data), groups, the `Waypoints` query for area and Gehena objectives, toggle and cap through `AtlasServer`, death and custom markers, Nemesis tracking with age uncertainty, payload round trips.
- **To test by a person:** Follow in the Journal with 6 quests (the message at the cap), relog keeps the followed set, `/noctis follow` suggestions, walking up to a village and a dungeon (discovery at 48 blocks, no discovery in the Hall).

## pt_BR editorial pass 1 (20/12/2026, branch wt/ptbr)

- **Implemented and passing:** `python tools/book_texts.py`, `python tools/check_books.py` (246 volumes, 1445 pages, 0 errors), `python tools/i18n_check.py` (pt_br 0 errors), `python tools/guide_check.py`.
- **Correction (gender policy, review fixes):** same four checks re-run after the revert to natural role nouns (0 errors). **To test by a person (native pt_BR reader):** read the ten bylines changed most (Linnet Pryce, Ull, Roskel, Isaure Dunn, Mora Quince, Ilka Broom, Burr, Hesta, Ingrun, Hild) and decide `Orador dos Ossos`, `Fabricante de Velas` and `Sacristã`; the rest of the checklist: read the books of three buildings in game with the language set to Portuguese (Brasil): bylines now read `Name, role phrase` and a page must not overflow; read the Lore chapter of the Guide (H) page by page; check `Anciãos` is consistent in the Guide and still `Anciões` in the Elder dialogue tone lines (dialogue owner).
## Texture round 17b: review fixes (20/12/2026, branch wt/tex17)

- [x] Observed on the regenerated sheets (`docs/gallery/blocks17-bricks-a.png`, `-bricks-b.png`, `-woods.png`, `-metals.png`, `-edges.png`): 15 distinct bond layouts on sheet a and 15 on sheet b, decor_iron / decor_bronze / decor_gold / decor_brass beside iron_block, copper_block and gold_block, dunecypress horizontal, cinderwood and glasswillow redrawn.
- [x] Measured: `tools/compare.py` blocks PASS 528 / FAIL 386 / strict 59 (items unchanged: PASS 409); of the 50 round 17 faces 38 PASS; `tools/tex_edges.py` 83 framed overall, none of the 50; `tools/check.py`, `tex17_*.py` twice (identical PNGs), i18n, i18n_check, guide_check, `./gradlew build` and the JAR check as in the CHANGELOG.
- [x] Reproduced: the wired tail of `generate.py` (rounds 12 to 17) over the committed PNGs in a scratch copy gives 4180 of 4188 files unchanged, the 8 exceptions being `salon_*_books` (`tex14_books.py` is not idempotent: it reads the face on disk).
- [ ] A full `python tools/generate.py <client jar>` end to end. At this commit it stops in `tools/twilight.py` (`KeyError: 'bone_warrens'`), so the claim "a full regeneration keeps these faces" holds only for the texture tail. Fix twilight.py (it has no sky colour for the bone_warrens biome) and re-run, then diff the block PNGs against the commit.
- [ ] The three eye-weak faces on a built wall (frost_bricks, rimeslate_bricks, sun_tiles) and the nine plank faces that fail the plank pool (accent colour and hue): are the rime dashes and the sun glyph acceptable at a distance?
- [ ] decor_iron (bright, about 190 luminance), decor_bronze (chevrons) and decor_gold / decor_brass (new highlight ramp) on the pieces that use them in torch light: too shiny?
- [ ] Wall coherence in a city: bloodmaw (Flemish), gloom (basketweave), draugr and thornhide (crazy paving) next to their court ashlars.

## Texture round 17: fine-grain bricks, woods and metals (20/12/2026, branch wt/tex17)

- [x] Observed on sheets (`docs/gallery/blocks17-bricks-a.png`, `-bricks-b.png`, `-woods.png`, `-metals.png`: before | now | vanilla neighbour(s) at 8x, then 3 x 3 walls of ours and of vanilla at 3x; `blocks17-edges.png`: before | now walls of twelve faces): 50 faces redrawn (30 bricks and tiles, decor_marble, 13 woods, 6 metals). Verdicts in `docs/EYE_LEDGER.csv`. NOT seen in a client (no GameTest, no run): the placed-wall shots are contact sheets only.
- [x] Reproducible: `python tools/tex17_stone.py`, `tex17_wood.py` and `tex17_metal.py` (each takes `--out DIR` and face names) run twice give identical PNGs; `cinderslate_bricks_s.png` and `veinrock_bricks_s.png` (glow maps) are written by `tex17_stone.py` from the accent pixels.
- [x] Measured: `tools/tex_edges.py` 99 to 83 framed over the whole set (16 to 0 over the 50 faces); `tools/compare.py` blocks PASS 495 to 522, none lost; 7 faces score a little worse and stay FAIL or PASS as before (list in CHANGELOG).
- [x] Checks run: `tools/check.py` (density warning harmless), `i18n.py`, `i18n_check.py` (pt_br 0 errors), `guide_check.py`, `check_books.py`, `check_dungeons.py`, `./gradlew build` and the JAR check (0 Showcase, Preview, CastleWalk or GenScan classes). GameTest not run: no Java or data that tests read changed.
- [ ] Bricks on built walls at 1:1 in daylight and torch light: strigoi (blood drips repeat once per tile, the dark charcoal now reads olive-grey), dawn and arcanum (pale limestone: is the fleck or rune a dot lattice at a distance?), cinderslate and veinrock (the glow map follows the new ember and vein pixels; check that the emission matches).
- [ ] The four weak faces (frost_bricks, rimeslate_bricks, gloamstone_bricks, decor_bronze) on a built wall; redraw if they stay weak.
- [ ] Brick faces that share a bond (5/5/6 with 6/5/5 and the long and short bond cover 15 of 30) beside each other in one city: are they still told apart by colour, accent and grain? If not, give the repeats their own layout.
- [ ] Woods on their furniture and floors (decor_oak and decor_oak_boards and crypt_wood are close in colour; salon_plank_rough, cinderwood ember gaps, thornwood spines, glasswillow glint stripes on a 3 x 3 wall).
- [ ] decor_gold, decor_brass, decor_bronze, decor_iron, crypt_gold and vermilion_block on the pieces that use them (decor_gold and decor_brass are duller than vanilla's gold by design; is that too dull in torch light?).
- [ ] The planks pool of `compare.py` has a band one tone wide (vanilla's 13 planks all count 7 tones and a cluster size of 1.97), so every plank with an accent colour fails `tones+`; round 17 left cinderwood, dunecypress and glasswillow at a higher score than before for that reason. Decide whether to widen the pool.
- [ ] Re-run `python tools/compare.py` and `python tools/tex_edges.py` after any further face.

## Blood Web callings, respec and captures (20/12/2026, branch wt/rpg)

- **Implemented and passing:** `WebTest` Callings and respec cases inside the required `pactos` GameTest.
- **Observed:** captures `docs/gallery/rpg-web-en-*.png` and `rpg-web-pt-*.png` (see CHANGELOG).
- **To test by a person:** every Calling in a fight (Butcher on a bleeding foe, Momentum over five kills, Oath Thorns against a Zombie and against a player, Night's Edge in a cave, Overcharge above and below half energy); the chat line at each tier; Respec at level 10 and 50 (cooldown, message); the hub tooltip in both languages; two players on a server taking nodes at once; the stat cache after death, relog and dimension change.

## Blood Web curve and screen (20/12/2026, branch wt/rpg)

- **Implemented and passing (GameTest, required `pactos`):** `WebTest` (see CHANGELOG). All 4 required tests pass. `python tools/web_audit.py build/web_audit.json --check` is the audit after a change of the web.
- **Observed:** audit numbers in docs/PROGRESSION.md; the layout picture `docs/gallery/web_layout.png` looks coherent (some long bridge links, a compact core wedge).
- **To test by a person:** open the Web (J) at level 1, 10, 40, 90 for each pact; the fog, the tooltips (en_us and pt_br), `N`, `S`, `B`, the map click and drag, zoom and drag together with the map, a pact with no bloodline, window resize, GUI scale 1 to 4, a second player on a server (take, reset, relog, death). Check that nothing the tooltip calls takeable is refused and that the next-up ring never rests on a locked node.
## Mobs 17: enemy skins (20/12/2026, branch wt/mobs)

- Implemented: painter, marks and runner (`tools/mob17_*.py`), 19 boss skins at 512x512, 72 fiend skins, 66 townsfolk skins, 15 guard atlases; preview scene `mobs`. Observed: before and after sheets and in-game grids in `docs/gallery/mobs17-*.png` (same camera and light), numbers in `docs/MOBS17_METRICS.csv`; checks `check.py`, `i18n.py`, `i18n_check.py`, `guide_check.py`, build, jar check 0, `runGameTestServer`.
- To test in play: stand within 3 blocks of each boss (the 512 atlases) in daylight and at night: no UV seam or smeared texel, face and marks read, glow marks (eyes, cracks, runes) light up and nothing flickers; fiends: glow eyes still glow (ghoul, mourner, charnel_crow, mirror_double, lantern_moth changed their glow texels); a clan raid: the three roles at 10 blocks (expected: hard to tell apart); F5 and third person on the player forms (untouched).
- Known weak: guard roles, translucent creatures, lantern_moth wings, the auto marks on some limbs, no per-fiend look beside vanilla for all 72 (see the ledger).
- Not touched: minions, player forms, traits, armour layers.
## The living world (20/12/2026, branch wt/brain)

- Implemented and run: `RealmTest` (42,811 checks, 0 failed), `BrainSimTest`, `python tools/brain_sim.py` (365 days, seeds 7, 11 and 23, every invariant held), WorldBrainTest, NpcBrainTest and RaidTest unchanged. Observed: sim tables and costs in [FACTION_AI](FACTION_AI.md) section 14.
- To test in play (nobody has): `/noctis world simulate 30` then `chronicle 20`; walk into a faction's land and read the action bar; open the Clans screen (default key I), tab World, and compare it with `/noctis world relations`, `wars`, `parties`; find a caravan on a road (they pass near towns at day), kill the guards, take the cart, and watch `/noctis world economy` and the chronicle; let a war host reach a town and watch the smoke; check that natural monsters keep away from the caravan (32 blocks) and in Order land; reload the world in the middle of a siege and check it continues; dedicated server with two players: the World tab and the payload (registrar 11) on both.
- Observed in a client (preview scene `realm`): World tab (en, pt_br), caravan, war host and burning town; gallery `docs/gallery/realm-*.png`. Not observed: the border announce, a siege before a real mod town, a real worldgen seed.
- Known weak: the packs lack steel more often than other goods; Vesper snowballed to 12 towns in one 365-day seed (seed 11); the bodies were only tested with a mock player.

## Ingots, raw metal, nuggets (20/12/2026, branch wt/water)

- Implemented: nine icons from `tools/item17_ingots.py`. Observed: 8x sheet beside vanilla ingots (`docs/gallery/item17-ingots.png`).
- To test in play: the icons in the inventory, hotbar, held and as dropped items; recipes and JEI show the new art; tooltips; the three raw lumps are told apart at 16 px next to raw iron and raw gold.
- Known weak: greyer, smaller raw lumps than vanilla; faint moonsteel crescent.

## Limiar caves, second pass (20/12/2026, branch wt/limiar)

- **Implemented (generated, `build` and `runGameTestServer` pass, jar has no preview class):** lit and layered cave biomes (glow veins, Silver Root light 8, `CaveDress` features, strata, `grotto` carver), the flooding decision (floodedness -1, no underground `deep_pools`), rewritten moon shafts with canopy clearing and rims, three new set pieces (Moon Shrine, Hunter's Mine, Spirit Hollow) with books, Wolf Warren `rarity 2`. See `docs/LIMIAR.md` Caves, second pass.
- **Observed (capture client, `-PnoctisShowcase=caves -PnoctisNatural -PnoctisNormal`, seeds 777, 26012026, 4242; spectator, no night vision, default brightness; gallery `limiar-caves2-*.jpg`):** every cave biome seen from inside on three seeds; measured light on seed 777 (mean and share at light 4 or more, 41 x 41 x 27 box, three spots per cave): Silverroot 1.1 to 2.1 and 13 to 25 percent, Moonshaft 0.6 to 2.3 and 7 to 26, Mirror 1.4 to 2.6 and 17 to 30, Mist 1.1 to 1.8 and 12 to 18, Bone 0.3 to 0.7 and 5 to 10 (first pass: 0.0 to 1.3 and 0 to 20); biome flips 0.1 to 1.8 per 100 blocks; moon shafts found (4 within 24 chunks on seeds 777 and 4242) and seen from above, from the rim and from the cave floor (`limiar-caves2-moon-shafts.jpg`); the three new pieces found on seeds 777, 26012026 and 4242 (Hunter's Mine 25 to 59, Moon Shrine 34 to 104, Spirit Hollow 27 to 55 in a 24-chunk radius); Wolf Warren 16 and 27 on seeds 26012026 and 4242, none on 777; `prop_lint` 0 floating props and `support_lint` 0 on 905 templates (the Hunter's Mine gate stood on air before its floor was widened).
- **Seen and weak:** Mist Halls and Bone Warrens are still dim and plain between features; some cameras face a wall; the lakeside flooding remains (up to about 4,600 water blocks in a box, vanilla near-surface aquifer; random deep flooding is gone); mouths are hidden by the canopy from a distance.
- **Not seen or inferred:** nobody walked a cave; chests and lecterns of the new pieces were not opened; sound and particles configured, not heard; mob spawns not watched; whether the extra glow veins and features cost chunk time (not measured: no baseline).
- **To test in game:** (1) walk Silverroot Hollows and Mirror Grotto without night vision: can you see where you go; (2) find a moon shaft crater from the surface and climb it; (3) read the three new books (title, author, pages, pt_br) and open the chests; (4) swim in a designed pool and look for water that has no pool around it near a lake; (5) a long tunnel: no flicker of the biome edge; (6) torch use in Bone Warrens; (7) multiplayer: the same jar on client and server (no new network field).

## Structures phase 6, part C: natural worldgen, drowned nave, benchmark (20/12/2026, branch wt/structures2)

- [x] Observed (flat world, 8,568 server ticks): the sunken_cathedral vestry stays at 0 fluid cells; the nave settles at 16,594 and no more.
- [x] Observed on 44 natural placements (22 structures, seeds 26012026 and 777, preview scene `castlewalk`): no generation error, none flooded, none buried beyond tree intrusions; table in docs/INTERIORS_STRUCTURES.md (nineteenth batch).
- [x] Measured: foreign benchmark re-run, table in docs/STRUCTURE_BENCHMARK.md.
- [ ] In game: walk into thorn_court on a steep slope (seed 26012026, chunk 97,107, overworld coordinates of the Gehena dimension) and check that the gate reaches the ground; seraph_gate (chunk 21,3 on seed 26012026) chests at the top and in the lower level; penitent_monastery chest at the top of the tower; bloodmaw_camp's far chest.
- [ ] In game: open the sunken_cathedral vestry door from the nave and watch whether blood follows the player in (the flat-world test never opens the door).
- [ ] In game: swim up to a wall notice in the sunken nave and read it; confirm that the fog really prevents reading it at a distance.
- [ ] Photograph natural placements (none was taken in this part).

## Structures phase 6, part B: thornhide library, gunwarden shed, void balcony (20/12/2026, branch wt/structures2)

- [x] Implemented and measured by script: thornhide_grove 42.8 to 62.4 carriers per 1000, gunwarden_watchtower 34.5 to 45.5 (goal 50 not reached), void_observatory `unreach_chest` fixed; `audit_structures.py` 0 findings for all three; `prop_lint` and `support_lint` clean; build, `runGameTestServer` (All 4 required tests passed) and the jar check (0 forbidden classes).
- [ ] In game: climb the void_observatory ladder from the spiral stair, step out on the balcony, open the chest in the dome; check the doorway is two high and the rail does not trap the player.
- [ ] In game: thornhide_grove, walk the inside of the trunk; the bookshelves must not block the stair, the chest or the lecterns, and the notices must be readable on the bark wall.
- [ ] In game: gunwarden_watchtower yard shed: the door opens, the racks and barrels are reachable, the lantern is lit; read the three new books in both languages.

## Structures phase 6, part A: lore and repeated signs (20/12/2026, branch wt/structures2)

- [x] Implemented: `docs/LORE.md` section 13; 889 new notices; `story_pass.py` least-used selection; `tools/sign_variety.py` for blood_citadel, plague_asylum, crimson_castle. Verified by script: `python tools/i18n_check.py` pt_br 0 errors, every new sign wraps within four lines of 90 pixels.
- [ ] In game: walk three of the large buildings (cinder_palace, blood_cathedral, vharn_citadel) and check that two neighbouring signs are never the same and that no line is cut off or mixes English with Portuguese.
- [ ] Switch the language to pt_br and read the signs of thorn_court and ashen_warren: accents, no cut line, same meaning as the English.
- [ ] Ask the owner to confirm or rename section 13 of the lore (the Red Abbey, the Penitent Order, the rule of the sleeping Elders).

## Texture round 16: weak woods, brick motifs, pressed metal (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round16-woods.png`, `-stone.png`, `-metal.png`, `-soft.png`, before | now with 3 x 3 walls at 3x) and in a real client (`-PnoctisShowcase=tex5`, `round16-planks-ingame.png`, `-bricks-ingame.png`, `-metal-ingame.png`, view mirrored, top row ours in reverse order, vanilla underneath): 36 faces redrawn; verdicts in `docs/EYE_LEDGER.csv`.
- [x] Reproducible: `python tools/tex16_wood.py`, `tex16_stone.py`, `tex16_metal.py` and `tex16_soft.py` run twice give identical PNGs. `python tools/check.py` (density warning harmless), `i18n_check.py` (pt_br 0 errors), `guide_check.py` and `./gradlew build` pass; the JAR holds no Showcase or Preview class.
- [x] Measured: `tools/tex_edges.py` 114 to 99 framed; `tools/compare.py` blocks PASS 487 to 491 (6 gained, 2 lost), items unchanged.
- [ ] The five weak faces (decor_oak, decor_marble, decor_gold, vermilion_block, salon_plank_rough) on a built wall at 1:1; redraw if they stay weak.
- [ ] Court metals (dawn, frost, arcanum) on pinnacles, braziers, capitals and pews; decor_gold, decor_brass, decor_silver, decor_blackiron and salon_copper on bookcases, wells, crucibles and the forge hearth (swatches judged on sheets only).
- [ ] salon_ashen_carpet as a floor, decor_violet on its furniture, alchemists_bench_stone on the bench, hemomancy_gold on the table.
- [ ] A moonhowl, strigoi, arcanum, dawn, thornhide and sun-tile house wall at distance and in torch light (mica flecks, blood in the mortar, the cut rune).
- [ ] A bjorn and a dawn pinnacle at 1:1 for the paw and the gold thread (court ashlars are only on small models).
- [ ] Triage not redrawn: coffin trims, rug centres, sign plates, sarcophagus and mirror monolith faces, blood basin top, crypt_rune_base (frames that are the object); say if one should be a seamless face.
- [ ] Re-run `python tools/compare.py` after any further face.

## Texture round 15: planks, court ashlars, stone faces (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round15-planks-sheet-1..2.png`, `-ashlar-sheet-1..2.png`, `-stone-sheet.png`, before-after tiled 3 x 3): ten planks with different structure, 12 court ashlars with 12 different bonds and no plaque, six stone faces without a frame; compared one by one beside polished_andesite, stone_bricks, quartz, calcite, oak, spruce, birch, dark oak and pale oak.
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round15-planks-ingame.png`, `round15-stone-ingame.png`, view mirrored): six planks beside vanilla; mirrorstone and polished_nightstone as full cubes.
- [x] Reproducible: `python tools/tex15_planks.py`, `tex15_ashlar.py` and `tex15_stone.py` twice give identical PNGs. `python tools/check.py`, `i18n_check.py` (pt_br 0 errors), `guide_check.py` and `./gradlew build` pass.
- [x] Measured: `tools/tex_edges.py` 130 to 114 framed; all redrawn faces not framed; `tools/compare.py` blocks PASS 487, items PASS 405 (28 faces of this round: 5 PASS).
- [ ] Court ashlars on a real pinnacle, brazier and bjorn pillar at 1:1 in a hall (only the small models show them; judged on sheets).
- [ ] Decor woods (oak, mahogany, sable) on a dining table, pew and library shelf; salon_plank_rough has no model.
- [ ] A thorn, frost, rime, ghost, mourn and bone house wall at distance and in torch light; ghostwood is the weakest.
- [ ] A floor or wall of crypt_slab and decor_marble laid in a crypt and a chapel (vein repeat at 16 px); howl_stone bottom is hidden from the side.
## Water in the rooms (20/12/2026, branch wt/water)

- **Implemented:** `liquid_settings: ignore_waterlogging` on 77 of 81 structure JSON files (`tools/waterproof.py`, wired into `generate.py`, `regen_structure.sh` and `check.py`); aquatic structures (`bjorn_longship`, `ferry_landing`, `drowned_abbey`, `sunken_cathedral`) keep the default on purpose. Preview-only probe `/waterprobe`.
- **Observed (server probe, seed 26012026, fresh world, after a restart):** template air cells holding water, werewolf_den 1756 to 0, black_cathedral 447 to 0, sunken_catacombs 5 to 0; no water in the air of crimson_castle, gallows_fort, plague_asylum, witchfinder_spire, silver_mine, bone_colosseum before or after; drowned_abbey 19 both (kept). Water that the structure took from the world into its blocks (waterlogged stairs, chains, lanterns, candles, signs, chests): 0 after in all of them except what the NBT writes.
- **Observed (client):** the same cameras of the den (moot, larder, hoard) and the cathedral treasury before and after: `docs/gallery/water-den-before-after.png`, `water-cathedral-before-after.png`. Dry after.
- **Inferred:** the other 70 structures that were not probed (surface villages, camps, towers) had the same flaw wherever they stood over water or flooded ground; the fix is the same JSON field. Flowing is what showed it, so structures in dry ground were never affected.
- **Not tested:** the structures that were not probed one by one; the Nether, End, Gehena and Limiar structures (no aquifers there, the setting is harmless); a world that already generated a den before this change (its chunks keep their water, nothing migrates); stairs and fences of a structure that now stands in a lake or sea without water in their cell (the setting also removes the intended waterlogging of a dock or pier outside the four aquatic structures; look at a camp or a village on a shore); whether a sunken_catacombs flooded room still reads as flooded in play (its own water is in the NBT, 13 blocks and the flooded rooms, it was probed only as numbers).
- **To test in play:** walk the whole werewolf den and the cathedral's crypt and treasury at night after waiting a few minutes (fluids tick late); look for any water that drips from a ceiling; place a bucket of water next to the den wall and check it does not fill a room through a door; check that a village on a river shore still looks right.
- **Method for the next time:** `./gradlew.bat runServer` with `enable-rcon`, `forceload add` over the structure, `/waterprobe <id> <x> <z>` (needs `-PnoctisPreview`), then stop and start the server and probe again: fluid ticks only show after a reload.

## Round 14: blocks that join (20/12/2026, branch wt/edges)

- **Implemented:** 40 textures redrawn so a floor, wall or ceiling of them joins instead of showing a grid of frames (12 court inlays, 8 carpets, 4 hall runners, 8 library walls, bloodstone and sunstone blocks, vesper lamp, pact altar, blood press, runeforge top and side, vesper tracery). Audit tool `tools/tex_edges.py`, use map `tools/tex_uses.py`. Details in CHANGELOG.md and docs/BLOCK_TEXTURES.md.
- **Observed:** tiled 3 x 3 before | now sheets for each family, and four in-game 3 x 3 panels (`docs/gallery/round14-ingame-*.png`) of the inlays, gem blocks, lamp, altar, carpets, runners, library walls, press, runeforge and tracery on the real renderer. `python tools/check.py`, `i18n_check.py` (0 errors), `guide_check.py` and `./gradlew build` pass.
- **Measured:** `tex_edges.py` framed count 154 -> 124 of 595. The ring metric is a guide only (it flags periodic patterns).
- **To test in game:** (1) a real court floor in a castle and a town (`*_inlay` blocks) laid wall to wall: no frame lines at block edges, motifs still readable at distance; (2) a hall with the four `*_runner` rugs laid in a row and rotated (facing east/west) and a 3 x 3 floor of each salon carpet in a Vesper, Dawn, Frost, Thorn, Pale, Cinder, Ashen and Penitent house; (3) a library wall of each `*_library_wall` next to the bookcases (the bookcases keep the side uprights); (4) pact altar and blood press: the altar is a cube on all six faces, check it in a rite room and the press in a hunter hall; (5) the runeforge top and side under light 0 and with a torch; (6) the inventory icons of carpets and runners (they use the block texture flat).
- **Weak / not done:** the vesper carpet and the pale carpet are busy at distance; the cinder wave and bjorn zigzag read as stripes; the dawn court field is a mid grey where it used to be a darker frame; rug centre pieces (circles) still show a repeated circle when several are laid; `vesper_lamp` slats are a regular stripe pattern. Brick faces keep their `tex_edges` seam flag (3.3 to 5.4) by design, judged by eye against vanilla stone_bricks.

## Wide bricks (20/12/2026)

- Implemented and observed (sheets, one in-game panel). To test: walk a castle and a town built from each brick set and check joint tone against vanilla stone bricks; the bjorn and dawn motifs; the `_s` emission maps of cinderslate and veinrock (unchanged coordinates).
## Dedicated server and two-player pass (20/12/2026, branch wt/server)

First time the mod was run on a dedicated server and with two real clients. Same jar (dev classes) on both sides, registrar version "10". Machine: Windows, JDK 25, other agents' clients running at the same time (free RAM between 0.6 and 12 GB during the pass), so every duration below is an upper bound and ratios mean more than absolutes.

**How to repeat it.** `run/eula.txt` with `eula=true`; `run/server.properties` with `online-mode=false`, a fixed `level-seed`, `view-distance=8`, `spawn-protection=0`, `enable-command-block=false`, `max-tick-time=-1`, a small `max-players`, and `enable-rcon=true` with a random password (never commit it). `./gradlew.bat runServer --console=plain` (set `JAVA_TOOL_OPTIONS=-Xmx3g` first: the default is a quarter of the machine's RAM). Clients: `./gradlew.bat runClient -PnoctisUser=Alice -PnoctisJoin=localhost:25575 -PnoctisGameDir=run/alice` (new optional properties in `build.gradle`; `--quickPlayMultiplayer` connects at start). A second client needs its own game directory; run `./gradlew.bat prepareClientRun` once, copy `build/moddev/clientRunProgramArgs.txt` with another `--username`, and start the same Java command line by hand from `run/bob` (a second Gradle in the same folder was avoided). Put `onboardAccessibility:false`, `pauseOnLostFocus:false` and `skipMultiplayerWarning:true` in the clients' `options.txt` or the first screen waits for a click. A small RCON script is enough for the commands; the player commands run as `execute as Alice run noctis ...`.

### What was run

1. **Boot** (default heap, new world). Observed: `Done (2.467s)`, 0 ERROR lines, 14 WARN lines of which 10 are vanilla "Ambiguity between arguments" command-tree notices and 4 are the offline-mode banner. 2911 recipes and 1665 advancements loaded with no datapack, loot, structure or worldgen error. No client class on the server (no `NoClassDefFoundError`, no "invalid dist"), no missing-translation or missing-sound warning. The five extra dimensions (`noctis:hall`, `noctis:gehena`, `noctis:limiar`, nether, end) save and stop cleanly. `/reload` took 11 s on the main thread and printed nothing; `save-all flush` 11.8 s.
2. **`/place structure` for all 81 ids** of `worldgen/structure`, overworld grid, 225-chunk forceload around each: 54 generated, 24 answered "Failed to place structure" (most likely biome; not checked one by one), 3 "That position is not loaded" (`pale_necropolis`, `penitent_fortress`, `thorn_capital`, which need a bigger area or Gehena). The second pass in the Limiar, Gehena, nether and end was stopped by hand after 8 steps because each Limiar step cost 11 to 14 s (one 40 s stall); `arcanum_observatory` was placed in the nether. **Not run:** the remaining 27 ids in their own dimensions.
3. **Natural generation**: forceloads of 225 chunks around three natural structure starts that `/locate` found (`winter_lodge`, `scarlet_belfry`, `vesper_city`): 0 errors. Forceload of 225 fresh chunks, time the main thread was busy: overworld 6.5 s, Limiar 10.6 s, Gehena 12.9 s, nether 5.3 s, Hall 0.3 s. The Limiar and Gehena are 1.6 to 2.4 times the overworld, which is plausible for their features but was measured under load.
4. **Entities**: all 86 `entity.noctis.*` types plus `denizen` summoned at once (87 per dimension) in the overworld, the Limiar and Gehena and left ticking for 500 ticks each: every `/summon` accepted, 0 ERROR, 0 "Can't keep up". A Denizen in the Hall as well.
5. **Two real clients** (`Alice` and `Bob`, offline accounts, both connected to the dedicated server at once). Observed, with the server and both client logs read afterwards (no ERROR or exception on any side; client WARNs are vanilla notices, the shader-sampler notice of NeoForge and JEI's "241 duplicate items in the Noctis creative tab", which the new test shows is not a duplicate stack):
   - login: Atlas given, `Web.Sync` and `Arts.Sync` sent; with no pact `/noctis` says to use the Atlas and sends nothing.
   - Alice used the Crimson Chalice by right click (pact 1) and Bob the Moon Fang (pact 2): both were taken to the Hall; the Art wheel (`Ledger`, mode -2) opened for Alice.
   - **Dialogue round trip**: Alice used the Vesper altar in the Hall, the Elder's screen (`View`) opened with portrait, answered with the number key (`Choose` to the server), the confirmation dialog ("This choice cannot be taken back") and "I am certain" swore the oath: `line` became 1, advancement "The Oath" showed. Image: `docs/gallery/server-dialogue-oath.jpg`.
   - **Dimension travel by one, the other stays**: Alice left the Hall (overworld) while Bob stayed in the Hall; then `tp` into the Limiar and Gehena and back by death. Both clients kept playing, no desync.
   - **Pact form and a cast seen by the other player**: Alice took her form (Nightwing) and cast; Bob, standing near, saw the bat body and the dark particles. Image: `docs/gallery/server-two-player-form.jpg`.
   - Screens fed by the server: Pact Menu (K) with the right pact, form, blood and stage; Blood Web (J) with level and points; Journal (N) with the Compact tab of a granted Tessera; Accessories (the `/noctis accessories` payload). Image: `docs/gallery/server-blood-web.jpg`.
   - **Blood Web talents**: `/noctis skill1` took the first node: the server's `web` and `tree` changed and the Blood Web screen showed the new points.
   - **Death and clone**: `kill Alice` with immediate respawn: she came back in the overworld with the pact, line, web, mastery and cooldowns, without form, `end`, feeding or the Hall return data.
   - Nemesis on the live server: `/noctis nemesis sim 30` and `sim 200`, `turn`, `compact grant`, `seat summon`, `quest list`, `peace status`, `accessories` ran from both players' sources. `raids list` and `plan` need their own arguments and were not exercised.
6. **GameTest** `NetworkTest` (new, inside `pactos`): 29 payload round trips (every payload of the registrar, including the Nemesis pages and the Journal built from real server state, written, read back, written again and compared byte for byte), every server send path for a player with no pact and for one with a pact and a form, 13 x 8 x 5 hostile `Ask`, 7 x 4 `JournalAct` and 6 x 9 x 3 `Choose` requests (out of range, stale, invalid UUID, `Integer.MIN_VALUE`), the clone event, and a check that no creative tab lists a stack twice. `./gradlew.bat runGameTestServer`: all 4 required tests passed.

### Found

- **No crash and no desync was found.** Nothing was changed in the game code.
- **Log noise, not a bug in the result (documented, not fixed):**
  - `Unprimed heightmap: WORLD_SURFACE_WG` (about 100 ERROR lines for one `crimson_castle`) when a `noctis:grounded` structure is placed with `/place` over chunks that are already full. It is absent when the same kind of structure generates naturally (three natural starts above) and absent for a vanilla village or a non-grounded Noctis structure. `Grounded.postProcess` reads `level.getHeight(WORLD_SURFACE_WG)` in its cut mode. Only an admin placing structures by hand sees it.
  - `Block-attached entity at invalid position: null` (76 ERROR lines per `crimson_castle`): the item frames written by `tools/castle_kit.py` carry no `block_pos`, and the game checks it before it moves the frame. The 76 frames exist afterwards with a correct `block_pos`, `Fixed` and items. The log is the price of every item frame in a template; a fix would be a structure processor or a data change that the game does not support, so it was left.
- **`/locate` of rare Noctis structures blocks the server thread**: `winter_lodge` 1 s, `vesper_city` 16 s, `frostfang_lodge` 19 s, `bjornheim_steading` 84 s, `black_cathedral` 145 s ("Can't keep up! Running 129869ms or 2597 ticks behind"). The first session (about nine of these locates on top of the 81-structure placement sweep and the attempts in the other dimensions) ended with about 145 000 chunk holders and 4 million chunk sections in memory and an `OutOfMemoryError` at the 8 GB default heap; the server then hung and was killed. Inferred from the class histogram, not proven: most of those chunks are the structure-start chunks that `/locate` loads and keeps while the thread is blocked and nothing unloads. Noctis never calls the locate API itself (grep), so only an admin command or a vanilla explorer-map trade can trigger it. Advice for hosts: give the server an explicit `-Xmx`, and do not `/locate` size-6 structures on a live server. Not profiled: how much of the cost is the Grounded survey and how much is vanilla start generation.
- **Forceload time** in the Limiar and Gehena is up to 2.4 times the overworld's (above); not profiled.

### Not run (and why)

- A vanilla (no mod) client against the server, a client with another registrar version, LAN (`Open to LAN`), a third player, online-mode authentication, and a long soak with players: not attempted; two clients plus a server already used about 9 GB.
- Raid march against a real player home, Nemesis plates over a Nemesis entity, quest accept and turn-in through the dialogue UI, Hall oaths of Bob, the Seat fights, Hunter forms, and most of the 24 art effects on a second client's screen: only one art and one form were watched on the other client.
- Heap behaviour after hours: after removing the forceloads and a full GC the live set stayed near 1.2 to 1.6 GB (4 GB heap), but only over about 30 minutes.
- Input to the clients was sent with synthetic key and mouse events (`user32`) and screenshots were taken with `PrintWindow` of the game windows only.
## Texture round 13b glass: six faces redrawn after a critic review (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round13b-glass-before-after-1..2.png`): moonhowl no longer sits on bjorn's or nightblade's blue; the dawn pane reads as a sunrise, the vesper pane as a glowing lancet apart from cinder, draugr's lantern is no longer bloodmaw's colour, thornhide's lantern shows a lit bud.
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13b-glass-ingame-1..2.png`): the moonhowl wolf reads over white and black concrete beside lilin, nightblade and bjorn; the draugr and thornhide lanterns glow beside vanilla lanterns.
- [ ] Still to test: the salon dawn and vesper panes in a lit and an unlit street lamp, hearth or armour stand; a shader pack reading the two new lantern `_s` maps.
- [x] Reproducible: `python tools/tex13_glass.py` twice gives identical PNGs; `python tools/check.py` passes.

## Texture round 13 glass: faction windows, salon and lantern glass, mirrors (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round13-glass-*.png`): every faction window has its own emblem and tint; none of the 14 shares a silhouette; the salon panes have eight different lead patterns; the mirror shows three clean bands and no dither.
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13-glass-ingame-1..5.png`): the emblems read over white and black concrete next to vanilla stained glass, the translucent field lets the background through, the mirror glass reads as silver glass beside clear glass.
- [x] `python tools/check.py` passes (stained faces: at least 40 percent of the pixels at alpha 60 to 135, none above 200).
- [x] Reproducible: `python tools/tex13_glass.py` twice gives identical PNGs.
- [ ] Salon lamp panes lit and dark in a street lamp, forge hearth, armour stand and lamp upper halves (small uv crops: the lead patterns may be cut off).
- [ ] Faction windows as panes (the pane model shows the face on a 2 pixel thick slab; the edge strip is the new two column strip) in a real building of each society, at night with torches behind, and in a lancet window with a stone frame.
- [ ] Lantern panes at close range on all 13 lanterns, standing and hanging; confirm the glow pixels still sit on the emission map in a labPBR shader pack.
- [ ] `_s` maps of the 14 stained glass faces (new: alpha 120 on the emblem, 190 on its core) in a shader pack; vanilla rendering ignores them.
- [ ] Mirror glass panes and the salon mirror in a room (vesper standing mirror, pale wall mirror, vanity).

## Texture round 13d: eleven flesh and bone faces redrawn (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round13d-flesh-bone-before-after-1..2.png`): none of the eleven faces shows a lone speckle, a gradient or a row of identical dashes; the walls tile without a seam.
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13d-flesh-ingame-1..3.png`): bone_mass reads as stacked bones, marrow_block as peach fat with drips (no longer sandstone), bone_mass_top and sinew_block_top from above as cut bone ends and pink cobble.
- [x] Reproducible: `python tools/tex13_flesh.py` twice gives identical PNGs and leaves scattered_bones, crypt_bones and skull_pile unchanged.
- [ ] Wolf skull trophy and bone totem up close: the new face (brow, dim glints), muzzle (nostrils, fangs) and the smoked plaque with bone pegs.
- [ ] gore_bone and gore_bone_charred on the bone campfire logs, ribcage, bone pile and gibbet (thin bars, automatic uv).
- [ ] decor_bone on the ashen bone table, bookcase and chandelier in a lit room; marrow_block and bone_mass inside Gehena fang geodes in a natural world.
- [ ] gore_flesh has no model: confirm it is unused before spending more time on it.

## Texture round 13c: flesh, bone and organic (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round13-flesh-bone-before-after-1..2.png`): the 14 redrawn faces have a clear structure with no lone speckle; the 3x3 walls of the full-block faces tile without a seam (gore_bone_charred was a plaid before).
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13-flesh-ingame-1..3.png`): skull_pile reads as a skull wall, scattered_bones from above reads as bones at once; bone_mass reads as pale bark, marrow_block as sandstone and sinew_block_top as a pink button (weak).
- [x] Reproducible: `python tools/tex13_flesh.py` twice gives identical PNGs.
- [ ] Wolf skull trophy and bone totem up close: the new face window (brow, blue glints, nostril, teeth) on the real models (only a few pixels in the capture).
- [ ] gore_bone on the ribcage, bone pile, bone campfire and gibbet models (thin bars, automatic uv) and gore_bone_charred on the campfire logs.
- [ ] crypt_bones on the sarcophagus interior and open sarcophagus; decor_bone on the ashen bone table, bookcase and chandelier in a lit room.
- [ ] Gehena fang geodes (marrow_block inside bone_mass) in a natural world.

## Texture round 13b: ten planks redrawn (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round13b-planks-before-after-1..2.png`): a 5x5 wall of each of the ten reads as planks (clear 1 px joint, calm body, short end marks), no dashes or dot grid, no wallpaper stripes except the deliberate standing staves of ghostwood and decor_oak.
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13b-planks-ingame-1..2.png`): the six planks plus thornwood stairs and mournwood slab beside vanilla planks; frostpine reads as icy spruce, rimewood as clean grey driftwood, thornwood shows its dark spike, ghostwood still reads a little as birch bark.
- [x] Reproducible: `python tools/tex13_planks.py` twice gives identical PNGs and leaves the nine other round 13 faces unchanged.
- [ ] Decor woods (decor_oak, decor_mahogany, decor_sable) and salon_plank_rough on furniture, pews, bookcases and salons in game (not shot).
- [ ] A bone, thorn, ghost or mourn house wall at distance and in torch light.

## Texture round thirteen: planks (20/12/2026, branch wt/textures)

- [x] Observed on sheets (`docs/gallery/round13-planks-before-after.png`, `round13-decor-planks-before-after.png`): a 5x5 wall of each of the nine planks shows no lattice of pale ticks, wisps, embers or caps; boards read as four clean rows with a 1 px joint.
- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13-planks-ingame-1..3.png`): the nine planks and stairs and slabs of bonewood, thornwood and ghostwood beside birch, crimson, pale oak, dark oak, acacia, spruce, warped, mangrove and cherry; bone, dunecypress, glasswillow and mournwood read as wood, thornwood reads as crimson planks in another red, rimewood reads as driftwood, frostpine as blue stone brick at a distance.
- [x] Reproducible: `python tools/tex13_planks.py` run twice gives identical PNGs.
- [ ] Walk a bone, thorn, cinder, ghost or rime house and confirm the walls do not show a lattice in torch light and at distance.
- [ ] Furniture built on the decor woods (decor_oak and decor_mahogany staves, decor_sable, decor_*_boards, salon_plank_rough) in the chapel pews, bookcases and salons: they were not shot in game.
- [ ] The nine doors and trapdoors beside the new planks (the door art was not redrawn and the planks changed mean colour by a few percent).
- [ ] Re-run `python tools/compare.py` for the metric (not done in this branch).
## Structures phase 3 (20/12/2026, branch wt/structures2)

- **Implemented:** `tools/walk_check.py`, `Kit.unshut`, `Kit.post_sign`, note and placard engine, castle fixes (see CHANGELOG, "Structures phase 3").
- **Observed (numbers):** `walk_check crimson_castle` OK (77 of 77 rooms, 31 of 31 named targets, 0 of 177 containers lost; 85 problems before the fixes); `audit_structures` 0 findings; `structure_benchmark` carriers 23.0 to 48.3 per 1000.
- **Observed (client):** 12 spectator cameras of the castle (seed 26012026, chunk 297,500, `NOCTIS_SCAN_R` 1500): cistern landings lit but sparse, tower, study, treasury, hall, library, courtyard, arena gate. `docs/gallery/struct-p3-castle-a.png` and `-b.png`.
- **Inferred:** the stair flights of the keep work for a player because the audit's stair rule is the vanilla one; the diver's cache is reachable by swimming (the walk test counts water beside a reached cell).
- **To test in play:** walk from the barbican gate to the treasury with the marshal's key, to the study through the cracked wall, to the top of every tower, through the arena's south gate; swim to the diver's chest; read the signs (their text is English; pt_br is merged).
- **gallows_fort:** `walk_check gallows_fort` OK (40 of 40 rooms, 28 of 28 named, 0 of 91 containers lost); carriers 22.0 to 37.5 per 1000; lights 95.5 to 69.0 per 1000; `audit_structures` 0 findings. Re-photographed in the client after the laboratory and tower fixes (`docs/gallery/struct-p3-fort.png`). **To test in play:** walk the yard to all four corner towers and up their ladders; open the dispensary chests; read the notices.
- **plague_asylum:** `walk_check plague_asylum` OK (42 of 42 rooms, 23 of 23 named, 0 of 110 containers lost; the treasury and 8 chests were shut off before); carriers 23.9 to 61.7 per 1000, lights 85.0 to 58.0 per 1000; `structure_lint` ceiling_hole, floor_hole and stair_floating identical to the committed templates, furniture_wall 3 to 8 (open). Photographed in the client (`docs/gallery/struct-p3-asylum.png`): surgery, ward, library, forecourt, treasury. **To test in play:** the exit hut, the shaft down to the drowned treasury (swim or walk), the eight treasury chests, Case Fourteen.
- **werewolf_den:** `emptiness` score 56.1 to 85.2, carriers 0.0 to 16.1 per 1000 (below the 50 target); `audit_structures` 0 findings. Photographed from inside the caves (docs/gallery/struct-p3-den.png): props, braziers, hanging meat; water sheets and waterfalls in the caves seen at first, **solved** (`liquid_settings`, see "Water in the rooms"). **To test in play:** every cave dry apart from the moon pool; walk from the mouth to every cavern and the hoard vault; sleeping in the whelping cave; read the placards.
- **blood_citadel:** `walk_check blood_citadel` OK (20 of 20 rooms, 0 containers lost; the keep was shut off before); carriers 9.4 to 52.9 per 1000; `audit_structures` 0 findings. Photographed in the Nether (10 rooms, `docs/gallery/struct-p3-citadel-a.png`, `-b.png`); the keep stairs and the exterior were not photographed. **To test in play:** cross the causeway, climb both keep flights, open the treasury and the bleeding hall; check lava and fire behaviour near the wooden furnishings; the lamp posts light the halls.
- **black_cathedral:** `walk_check black_cathedral` OK (22 of 22 rooms, 18 of 18 named, 0 containers lost; the twin towers and a library pocket were shut off before; starts on the nave floor, the outer door is not proven); carriers 6.8 to 39.8 per 1000; `audit_structures` 0 findings. Photographed (26 cameras; `docs/gallery/struct-p3-cathedral-a.png`, `-b.png`); the treasury showed a water column, **solved** (see "Water in the rooms"). **To test in play:** enter through the great door, walk to the belfries by the new doorways, open the treasury, read the notices, check why water appears in the treasury.

## Structures phase 5, commit D (20/12/2026, branch wt/structures2)

- **Capture cameras and sheets:** implemented `castle_walk --story` geometry checks and the compressed `struct_sheet.py`. Observed: eight sheets, 306 to 585 KB each, in `docs/gallery/struct-p5-*.png`; the vestry of sunken_cathedral is dry in a client with the template placed (flat world, a few seconds); the notices of the camps, halls and towers read. Not observed: the nave notices of sunken_cathedral (too dark), natural worldgen of any phase 5 structure, the new routes walked by a player. **To test in play:** in a world with the sanguine sea, find sunken_cathedral and check the vestry stays dry over minutes and that a swimmer can read a nave notice at floor level; walk every new ladder and flight of phase 5 A.

## Structures phase 5, commit A (20/12/2026, branch wt/structures2)

- **Floor connectors (`tools/connect_floors.py`):** implemented: ways in (doors, flights, ladders, corbels) for every lost floor clump; each edit is verified by a flood fill before it is kept. Observed: `audit_structures` unreach_floor 0 and unreach_chest 0 for all singles except void_observatory (1 chest on a sky pillar, open); `prop_lint`, `support_lint` 0 findings in 14 templates; build, `runGameTestServer` (4 of 4) and the jar check (0 Preview classes) pass; `check.py`, `check_dungeons.py`, `guide_check.py` OK. Inferred, not seen: the new routes are comfortable (the 26-block ladder in dawn_chapel and the 9-step wedge flights may look odd). **To test in play:** in blood_cathedral, cinder_palace, vharn_citadel, penitent_monastery, dawn_chapel, seraph_gate and ember_bastion climb every new ladder and flight and check that each upper floor reached has a way back down; check that no new door or flight cuts a window or a wall notice; in velvet_caravan open the floor hatch, climb down and find the barrel. `walk_check` is for jigsaw giants and was not applicable here.
- **Audit rules changed (reclassification, no blocks moved):** roof-ledge clumps are `rib_floor`; the passability regexes for blood and bone blocks were narrowed. Re-run `audit_structures` on any structure you doubt.
- **Story profiles for twelve structures (phase 5 B):** implemented: notices, lecterns and standing signs in ember_bastion, lilin_spire, ivory_keep, frost_longhouse, winter_lodge, winter_moot, lantern_hospice, vigil_chapel, ashen_warren, thornhide_grove, nightblade_hideout, bloodmaw_camp; re-pass of six connected structures. Observed: carriers 42.8 to 97.6 per 1000 (CHANGELOG table), `prop_lint`/`support_lint` 0, `audit_structures` 0 unreach, `i18n_check` pt_br 0 errors, no sign wider than 90 pixels (`fit_signs`). Not yet seen in a client. **To test in play:** read a standing sign in a tent camp and check it faces the open side and does not block a tent door or a path; read a wall notice in each Gehena keep; open each lectern book in both languages; confirm nothing floats after terrain adaptation; check the invented speakers listed in the CHANGELOG with the lore owner.
- **gunwarden_watchtower furnished, sunken_cathedral dry vestry (phase 5 C):** implemented as in the CHANGELOG. Observed: gunwarden carriers 34.5 per 1000 (below 50), `prop_lint`/`support_lint` 0, audit 0 unreach, pt_br 0 errors; sunken_cathedral vestry reachable in the audit (door counted open), 70 notices and 4 lecterns, `prop_lint`/`support_lint` 0. Not observed: whether the vestry stays dry in the real game (a fluid tick after placement), whether a swimmer can open the door and read signs under the blood. **To test in play:** place the structure in Gehena's sanguine sea, swim to the north end, find the crimson door in the south wall of the sanctuary (x 23, z 19 in template coordinates), open it and check the room is dry and stays dry for a minute with the door closed; read the sermon and the vestry book; read a notice on the nave floor while swimming; confirm blood does not flow into the vestry after the door is opened and closed. In the watchtower: climb to the war room (third storey) and check the map table, the chairs and the lectern are reachable and no sign hides a window.

## Structures phase 4 (20/12/2026, branch wt/structures2)

- **werewolf_den:** `walk_check werewolf_den` OK (6 of 6 caves and the vault, 0 of 38 containers lost); `audit_structures` 0 findings; `prop_lint`, `support_lint` 0; `structure_lint` furniture_wall 0, ceiling_hole 21 and floor_hole 2 as in the committed templates; carriers 18.5 to 58.6 per 1000 (`structure_benchmark`, `--min-indoor 100`). **Observed (client):** 22 rim cameras and 16 close cameras (`docs/gallery/struct-p4-den-*.png`): signs readable, item frames with items, lecterns, hide racks and chests in place; **open defect: every cavern is flooded**. **Inferred:** the item frames survive (the 32 `Block-attached entity at invalid position: null` lines are harmless; the frames are seen in the photographs). **To test in play:** read the seat plaques at the Moot, the pup names at the beds and the hunters' plaques on the racks; open the named chests and barrels (title in the container screen); read the nine new books; confirm the message stones leave the walking line free and the frames stay after a reload; confirm tunnel signs do not stand in a one-wide tunnel in a way that blocks a player (a sign has no collision).

- **gallows_fort (phase 4):** `walk_check gallows_fort` OK (40 of 40 rooms, 28 of 28 named, 0 of 92 containers lost); `audit_structures` 0; `prop_lint`, `support_lint` 0; carriers 39.4 to 72.1 per 1000. Photographed (54 cameras, `docs/gallery/struct-p4-fort-*.png`): notices readable, rooms dense; several cameras ended in corners or outside. **To test in play:** read the notices in the barracks, torture chamber and the four towers; confirm a notice never blocks a door front or a ladder; walk the yard to the towers.
- **plague_asylum (repair):** `structure_lint` furniture_wall 8 to 0 after `structure_repair` removed the rubble block in front of two pews, two desks and a bookcase in four variant tiles; ceiling_hole 764, floor_hole 133, stair_floating 6 unchanged; `walk_check` OK. **To test in play:** the asylum chapel pews and library bookcase of a variant tile face open floor (not re-photographed).

- **Eleven singles, story pass (phase 4):** implemented: `tools/story_pass.py` hangs reachable wall notices and places lecterns with books in vesper_manor, blood_cathedral, thorn_court, cinder_palace, vharn_citadel, penitent_monastery, dawn_chapel, dawn_bastion, seraph_gate, gunwarden_watchtower, sunken_cathedral (carriers per 1000: 39.2 to 55.5, 12.1 to 54.4, 28.8 to 56.7, 0.0 to 62.7, 2.6 to 62.3, 12.1 to 57.1, 5.8 to 46.5, 20.6 to 54.2, 7.7 to 55.3, 11.8 to 15.4, 0.0 to 22.4). Observed: `prop_lint` and `support_lint` 0 findings for all eleven; `audit_structures` unchanged from before the pass (blood_cathedral 36, thorn_court 31, cinder_palace 24, vharn_citadel 15, penitent_monastery 13, dawn_chapel 4, dawn_bastion 4, seraph_gate 2, gunwarden_watchtower 2, vesper_manor 0, sunken_cathedral 0, all before the pass too); `i18n_check` pt_br 0 errors; no sign line wider than 90 pixels in any profile (782 signs); 15 to 18 client cameras per structure read the notices. **To test in play (natural worldgen, not yet done: the natural scan did not find the manor in 400 chunks):** walk each structure and read the notices at head height; confirm none hides a door, ladder or chest front; open a lectern and read the book; confirm no notice floats over a void after terrain adaptation; check that reaching the `unreach_floor` upper storeys still needs the old routes (not fixed); read the pt_br text of a few notices (a sign shows both languages' line count the same).
- **black_cathedral (phase 4):** implemented: chapel dedications and litany lecterns, tombs, confessionals, desks, plaques, floor inlay, denser notes. Observed: `walk_check` OK (22 / 22 rooms, 0 of 28 containers lost), `audit_structures` 0, `prop_lint`/`support_lint` 0, furniture_wall 0, carriers 37.9 to 50.5 per 1000, 40 client cameras read (no water inside rooms). **To test in play:** read a litany at each of the seven chapels and open the loot chests behind new tombs; walk the transept from the crossing to the west chapel (rectangles grew by two cells); check that the standing pew plaques do not block the strip beside the pews.

## OpenAI item icons (19/12/2026)

- Implemented: 107 non-equipment icons replaced (tools/oai_picks.json), borders recoloured. Observed: inventory capture, 36 icons at 1:1.
- To test: look at every replaced icon in the hotbar, inventory, a dropped item and a held item; check dark-shade outlines on thin items (keys, wands, chalices); confirm swords, armour and crossbows are unchanged.
## Realms 7: night in the Limiar (19/12/2026, branch wt/realms)

- **Implemented:** `LimiarAmbience` (distant howls), retuned wolf packs and Wailing Spirit weight, preview scene `night`.
- **Observed (real client, seed 777, Elder Wood only):** census numbers and three wolf shots, one Mist Grove shot (`docs/gallery/realms-limiar-night.jpg`).
- **Not verified:** by ear: the howl volume at 40 to 75 blocks (range is 5 x 16 blocks); other biomes; a second seed; a multiplayer server (the howl is server-side and per player).
- **Open it once:** stand in the Limiar for two minutes with and without the werewolf pact and note how often a howl is heard and whether it comes from a believable direction.

## Realms 6: wolf hooks (19/12/2026, branch wt/realms)

- **Implemented:** `Faction.home`, realm-aware quarry/wants/hunt targets, Limiar relic destinations, three wolf sites in `WorldBrain`, Limiar reagents for three werewolf lines.
- **Test-only:** `LimiarGenTest.forestsAndHooks` (blocks, features, realms of factions, quarry never leaves the Limiar, wants, wolf sites, reagents, recipes present). All 4 required GameTests pass.
- **Not verified:** a relic quest in the client; crafting Initiate Moonhowl, Bloodmaw and Thornhide pieces; whether a Limiar noble offers enough quests without a Nemesis hunt.
- **Open it once:** talk to a Limiar noble, take a relic quest, check it names a place and that you arrive; craft an Initiate Moonhowl helmet with a Spirit Pearl.

## Realms 5: Gehena stragglers (19/12/2026, branch wt/realms)

- **Implemented:** new surface rules, trees, haze and colours for the Ivory Wastes, Salt of Ashes and Penitent Dunes; red dead trees everywhere in Gehena.
- **Observed (real client, seed 777):** all three biomes read red on the ground and from the air (`docs/gallery/realms-gehena-stragglers.jpg`). `GehenaGenTest` passes (the per-biome uniqueness asserts of `gehena_world.py` hold).
- **Not verified:** a second seed; the Mirror Lakes next to them; flying a bat form over the dunes.
- **Open it once:** walk the Penitent Dunes and the Salt of Ashes and judge whether they still read as a desert and as salt flats.

## Realms 4: forest variety (19/12/2026, branch wt/realms)

- **Implemented:** seven leaf blocks, six ground blocks, five mushroom blocks, `hang_moss`, per-biome leaf sets, logs, fog, light and particles, five new world features (`ForestWorks`), `WoodsShowcase` preview tool.
- **Observed (real client, natural generation, seeds 777 and 26012026):** the five forests on the ground and from the air, dens, walkways, root caves, giant mushrooms and brooks (`docs/gallery/realms-forests-ground.jpg`, `realms-forest-works.jpg`). No "setBlock in a far chunk" warning. Chunk time 23 to 75 ms per chunk.
- **Not verified:** climbing a walkway hatch by hand; opening the den and cave chests; stepping into a brook (does the water stay put?); fang thicket walkways (none generate there: it has no giants); a baseline chunk time from before this change.
- **Open it once:** find a trunk den in the Elder Wood, climb its ladder to the deck, climb a walkway vine, enter a root cave in Rootfall Hollow, break a giant mushroom cap, check the leaves do not decay.

## Merge with realms (19/12/2026)

- **Observed in a real client** (scenes `genscan`, `realms`, `castlewalk`, seed 26012026, natural generation): Limiar, Gehena and Overworld scans as in the CHANGELOG (0 overlaps in both realms); pack camp, moon shrine, wolf den and the ashen warcamp found by the real generator in the Limiar and photographed; the crimson castle still generates at chunk 297,500 with its gate and great hall intact (`struct-merge-castle-*.png`, `struct-merge-limiar-*.png`).
- **Test only:** `runGameTestServer` 4 of 4 after each merge (the Gehena exclusion test now expects at least six ranked sets and no monastery among them); `./gradlew build` jar has no preview, test or scene classes; `check.py`, `i18n.py` and `i18n_check.py` pass.
- **Not verified:** the Ashen Warren (buried, layer 11) on `noctis:grounded` in a live world (one site accepted in the scan, not photographed); thornhide_grove and penitent_monastery produced no start in the scanned windows; wolf den interior and chests as in the realms notes; seeds other than 26012026; a dedicated server.
- **Look at it once:** fly to a pack camp in the Limiar and check the bowl round it is not too deep; look at a moon shrine from the side for a stone skirt.

## Structures round 13: castle finished, engine, Gallows Hill, Plague Asylum (19/12/2026, branch wt/structures)

- **Observed in a real client** (natural world, seed 26012026, spectator cameras from `tools/castle_walk.py`, scene `castlewalk`): castle at chunk 297,500 (99 cameras), Gallows Hill at chunk -138,-193 (50 cameras), Plague Asylum at chunk 81,-336 rotated 90 degrees (42 cameras). Sheets in `docs/gallery/struct-*`. Seen: castle towers (all floors), study with its chest, treasury, barbican floors lit and furnished; fort barracks, forge, library, chapel, cells, interrogation hall dense and lit; asylum wards, surgery, library, chapel, antechamber and treasury dense and lit. Weak: cistern landings small and dim; fort laboratory still has the generator's banquet table; first fort photographs had a pitch dark powder-store tower floor (fixed afterwards by removing the no-light flag, not re-photographed); asylum surgery used banquet tables (changed to mortuary slabs, not re-photographed).
- **Observed as numbers**: `audit_structures` 0 findings for crimson_castle, gallows_fort, plague_asylum; `prop_lint` 0 floating props, `support_lint` 0, `check_dungeons` 21 dungeons 348 reachable templates, `i18n_check` pt_br 0 errors. `structure_lint` reports `ceiling_hole` and `stair_floating` in plague_asylum tiles (t1_0_*, t1_1_1); not compared with the committed version, probably the generator's own stairwells.
- **Test-only**: GameTest `RichLootTest` (every table under chests/castle and chests/rich loads and rolls items; the castle's treasury and vault keys open the vanilla lock the chests carry, a plain tripwire hook and another key do not; it first failed on the committed lock format, an `items` string where this version wants a list, now fixed), full GameTest and `./gradlew build` pass, the jar holds no Preview, CastleWalk or test classes.
- **Not verified**: play-through. Walk to the castle treasury with the key from the marshal's chest and open the three chests; open a chest in the fort and asylum and check the loot; stand at a guard post and wait for the guard; break the cracked blackstone at the map room north wall (castle study) and the cracked wall of the crypt cache; climb the curtain tower ladders; walk the cistern causeway at y 12; check that no room is shut by furniture (the audit says none). Torchlight levels were not measured in game.

## crimson_castle furnished (19/12/2026)

- Observed in a real client (natural generation, seed 26012026, scene `castlewalk`, 67 cameras): the castle generated on a hill at chunk 297,500 with grounded limits fill/cut 24 (at 14 the one candidate in 700 chunks was refused, cut 22), every room photographed; `docs/gallery/struct-castle-contact-sheet.png` and `struct-castle-*.png`. Weak points seen: dark rooms, large cobwebs near walls, crypt and cell hall still wide and dim.
- Observed as numbers: audit_structures 0 findings, dark cells 9.5%, structure_lint 0 apart from 4 roof stairs at y 67 that were already there; emptiness metric and benchmark in docs/STRUCTURE_BENCHMARK.md. Photographs before/after: `docs/gallery/struct-compare-ours-*.png` (flat world, templates placed alone).
- Test-only: loot tables and lang keys load (client started, no errors seen); i18n_check ran.
- Not verified: a locked treasury chest opening with the Marshal's key in the game (the `lock` component format was written from memory of the 26.1 codec); the loot of the 20 tables rolled in game; guard posts spawning Denizens in the barracks, guard hall and marshal's quarters; the pick-able cracked wall behind the crypt in survival; item frames with heads in the gallery (they are in the templates; entities were placed in the benchmark scene, check in a natural run); signs and book pages read in game; multiplayer; other seeds.

## Grounded structures and spacing (19/12/2026)

- GameTest: `GroundedTest` (survey accepts flat and gentle ground, refuses cliff, deep coast and a large pit; every surface structure is `noctis:grounded`). All 4 required tests pass.
- Observed in a real client (natural generation, seed 26012026, scene `genscan`, R=260): before, 5 to 6 thousand loose blocks under the plague asylum and bone colosseum on steep ground; after, surface piece overlaps 53 to 5 and no site with a platform. Screenshots in `docs/gallery/struct-ground-*.png`.
- Observed as numbers only: Gehena census, 0 overlaps over 91 starts and 6 seeds.
- Not verified: the same site before and after (refused sites do not generate, so the pairs are different sites); a Gehena shot of a feature crossing a structure; other seeds in the Overworld; the raised limits for gallows_fort, witchfinder_spire and bone_colosseum (not rescanned); structures kept with beards (sunken_cathedral, Nether and End ones); that rarer hilly structures still feel right to the owner.
## Quest families and audience scenes (19/12/2026)

- Test-only: `BacklogTest`, 389 checks, 0 failed; the five families, boss parley, audience scenes and the wander meetings of the Limiar.
- Not verified: an escort walked in the client, a defence with a real raid, a masquerade witness, a rivalry choice, a succession; the audience from a house Elder in play; multiplayer.
## Realms 3: the Limiar forest (19/12/2026, branch wt/realms)

- **Implemented:** five forests, eight tree generators, three blocks, plateau fixes, spawns and structures in the new biomes.
- **Observed (real client, natural generation, seeds 26012026 and 777):** the Elder Wood and Rootfall ground views show trunks four wide, buttress roots, fallen giants and root arches; the Pinewood shows tall bare trunks under tiered crowns; the Thicket shows thorn trees with hanging vines; one `Can't keep up` warning during a six-biome tour.
- **Not verified:** walking into a hollow trunk and through a root arch; moon vines climbed; chunk-generation time of a giant-heavy region (not measured); the Mist Grove's pools; a pack camp, Moon Shrine or Wolf Den inside a forest (the structure pass is the next commit); werewolf packs spawning in the forests; trees across chunk borders (the writer is bounded, no seam was looked for).
- **Pads (observed, real client, seeds 26012026 and 777):** all three wolf structures stand in a clean clearing, the slopes round them blend; interiors walked with a spectator at floor level and shot from three sides. **Not verified:** a survival player walking the den, the spawners (cadence, three young wolves at the camp), structure generation at a steeper site, chest loot of the larder.
- **Open it once:** fly over the Elder Wood and Rootfall Hollow, enter a hollow trunk, climb a moon vine, break an Elderwood Log and craft planks, check that no leaves decay after a day.

## Realms 2: vampiric Gehena ground (19/12/2026, branch wt/realms)

- **Implemented:** seven blood ground blocks, surface rules and features for six biomes, five new wonders (arch, gallows, dead tree, blood vein, skull heap), redder light.
- **Observed (real client, natural generation, seeds 26012026 and 777):** glacier is a frozen blood sea, dunes read rust-red, mirror lakes show blood lakes, ivory and salt are improved but still the greyest; see REALMS 3c for what is weak.
- **Passed:** `./gradlew build`, `runGameTestServer` (all required tests), `check.py`, `i18n_check.py` (0 errors for pt_br; other languages' errors predate this), `prop_lint`, `support_lint`, `guide_check`, jar holds no preview or test classes.
- **Inferred / not verified:** falling Stained Bone Sand and Rust Sand under structures in play; the Catacombs floor blocks inside the actual catacomb structures; Enderman pick-up of the new blocks; performance of the veins and heaps at world scale.
- **Open it once:** walk the glacier and the dunes, break each new block (tool needed for the stones), jump on Frozen Blood (it is slippery), check the arch's lantern and chain.

## Realms: Limiar werewolf country and vampire Gehena (19/12/2026, branch wt/realms)

- **Observed (real client, natural generation, `-PnoctisPreview -PnoctisNatural`, seeds 26012026 and 777):** the Limiar tour (eight biomes, aerial and ground) shows real relief, a night-blue palette, mixed ground, moon triliths, rune stones and totems; the Gehena tour shows the blood haze on every biome; the Pack Camp, Moon Shrine, Wolf Den, Moonhowl Circle, Thornhide Grove and Ashen Warren were found by the real generator in the Limiar (and not in Gehena); the Blood Ossuary, Blood Font and Vampire Graveyard in Gehena. `run/logs/latest.log` had 0 "Missing model" lines in both structure captures. Images: `docs/gallery/realms-*`.
- **Observed, with caveats:** with `noctis:dry_jigsaw` no new structure rose out of water in the captured seed; before it, the Moon Shrine and Wolf Den stood on islands in flooded valleys. Structures sit on a flat pad that can stand proud of slopes (see REALMS 3c).
- **Test-only:** `LimiarGenTest` (new site names allowed), `python tools/limiar_census.py` (OK: wolves reused, 5.4 structures per 100 x 100 chunks, no pair closer than 12 chunks), `python tools/gehena_census.py` (0 problems, no pair closer than 12 chunks), `python tools/limiar_structs_census.py` OK, `prop_lint` 0 floating props, `support_lint` none in the new templates, `check_dungeons` unchanged, `python tools/check.py` OK, `guide_check` OK.
- **Not verified:** wolf packs spawning and the distant howl (the spawn lists are proven by census, not by standing in the Limiar at night); chests and spawners of the six new templates in a live world; the Wolf Den interior; the Penitent Monastery in its new Overworld biomes; raids and missions that still name the Ashen Warren or the Penitent Fortress as Gehena places; a Gehena house with no hostile neighbours (the Ashen and Penitent clans still send war hosts); the Fang Cliffs fog change; Portuguese strings of the new guide rows are written by hand.
- **Open it once:** go to the Limiar at night as a werewolf, walk to a Moon Heath totem, listen for the howl, find a Pack Camp and a Wolf Den, open the chest; go to Gehena and find a Blood Ossuary; check that the Ashen Warren is only in the Limiar now.

## The Compact, Phase 6: the hunter Seats (19/12/2026)

**Implemented and tested by code (`HunterSeatTest`, plus the updated `PactTest`, `ElderSeatTest`, `SeatTest`, `MoleTest`, `WolfSeatTest`, `BacklogTest`; `runGameTestServer` passes):** the four hunter Elders map kind, line, faction and id both ways, belong to pact 3, have their own rig, numbers, Tessera, heirloom, passive, audience, pre, heist and Verdict scripts; each ward by direct calls (Aldric: first blow read, second lands, the Aldric of the field is not warded; Quell: first blow of a kind half again as hard, the same kind again a fifth, a new kind a surprise, forgetting after five seconds; Dorcas: a blade a tenth, a shot in full, all in full while she reloads; Lamb: a runner, a jumper and a flurry do nothing, a quiet blow lands); the three signature attacks driven tick by tick on the server against a survival player (the orrery burns off the gap and not in it; the dead eye hurts a player in the line and not one who steps out at the hold; the whistle makes Lamb vanish, return behind the player and cut); the Court of Dorcas and Lamb and the lull; both lodge Elders falling with the Tessera recorded as slain; the Corona of four; the four Given passives against their numbers; the Phase 5 `bond:` effect for a hunter line; Hesper's fire (see below).

**Implemented, observed in a client (preview scene `lodges`, flat world, one real client per Elder, `docs/gallery/phase5-seat-*.png` and `phase6-seat-*.png`):** all nine Seats of the wolves and hunters spawn waiting, begin with a Court of three, show their ward line in the overlay when struck from the wrong place ("He reads it once", "A blade in her face is a draught", "He knows the blade", "Too loud"), are damaged as designed from the right place (see the log numbers in the scene: Aldric 0.0 then 3.84, Dorcas 0.33 then 3.78, Quell 5.57 then 0.64, Lamb 0.0 then 4.22 for a blow of 6) and fall with the Tessera awarded. The hunter rigs read in game (Dorcas's hat with glowing flowers and Spotters on the rails, Quell's cyan orrery hood, Lamb's knives). The Oona, Dagan and Hesper rigs no longer float.

**Implemented, observed in a natural world (preview scene `lairs`, seed of the preview world, the six structures found by natural generation, `docs/gallery/phase6-lairs-natural.png`):** `LodgeSeats` puts the marker one cell from its anchor block in all six structures: the moonhowl circle on the dais beside the howl stone, the ashen warren beside the soul campfire in the great den 16 blocks under the surface, the thornhide grove beside the pact altar at ground level, the watch tower beside the top campfire (34 blocks above the surface), the observatory beside the enchanting table and the hideout beside the lectern; each on a standable cell (log lines `NOCTIS LAIR ...`). The photograph of the thornhide grove in that sheet repeats the warren's (the camera had not moved yet); its position is only known from the log.

**Found and fixed on the way:** `Hesper`'s "fire does double" never fired in the field, because the entity type is fire immune and vanilla turns fire away before the ward sees it (the unit test called the ward directly); `Dread.Boss.fireImmune()` is now false for her and a test asserts it. The Seat test of `Mole.cannotOrder` assumed Dawn had no Seat; every House has one now (it uses faction 99).

**Not observed:** a human playing any of the nine fights through; the lull and the heist (bread, honey, ink) in a client; the audience, pre-fight and Verdict scenes of the hunters in a client (they build, check and are reachable by the dialogue tests, but their screens were not looked at); the Court bodies (a vanilla Pillager or Vindicator with a name) beyond their rendering; the voices (made by `tools/sounds.py`, not listened to); the balance of every fight (health 900 to 1350 are first guesses).
**Not verified:** whether Dorcas's dead eye line is blocked by the real watch tower's blocks the way the test world's air is not (`clear()` uses a collider ray); the `wired:place` scenes in a client (tests only); the heirloom and Tessera icons in an inventory at 1:1 (viewed on a contact sheet only).
**Honest weak spots:** Lamb and Dorcas are very dark in the night captures; the hunter passives are first drafts; `aldric_post` and `bjarnulf_post` are still not hooked; the Guide has one paragraph on the four hunters (in Rites) and no page of their own.

## The Compact, Phase 5: the Seats of the Limiar (19/12/2026)

**Test only (`WolfSeatTest`, plus the updated `ElderSeatTest`, `SeatTest`, `MoleTest`, `VerdictTest`, `PactTest`):** the five Elders map kind, line and faction both ways, belong to pact 2, have their own rig, their audience, pre, heist and Verdict scripts, and an heirloom; Oona and Hesper are uncharted; each ward by direct calls (Hrodulf's rear arc with a facing and an attacker behind and in front; Bjarnulf's hearth at 9 blocks and at 2; Oona full and veiled; Dagan fed, starving and in between; Hesper's bark and fire); a lodge Court is raised (three bodies, counted by `Seat.courtLeft`) and the lull puts the Elder to sleep; a lodge Elder slain awards the Tessera as slain; five Tesserae make the wolf Corona whole and four do not; each line's Given gift gives its heirloom; the Coat, the Bear's Hour and the Lean Year by direct events (the mock player is a creative one, so damage events are built by hand). The new signature attacks are run by the existing every-boss test: each raises props, found a real bug (`Dread.begin` never planned attacks above `WRIT`).

**Not observed in a client:** nothing of Phase 5 has been played by a human or captured. The three rigs were checked on the turnaround and clip sheets of `tools/bosses.py --render` (readable, distinct: blue robe and lamp, lean brown wolf, bark and leaves), not in game. The fights, the Court bodies, the voices and the lair markers are unseen.
**Not verified:** `LimiarSeats` in a natural world (the marker is placed at the middle of the structure's box on the surface; the warren may be partly underground and the marker may stand above the room); the Seats' own arena rooms do not exist for wolves (they fight where the lair stands, in the field); the balance of every fight (health 1000 to 1600 are first guesses); the Moon-hound and Root-wight Court bodies are a vanilla wolf and husk with a name, not new creatures; the Orphaned effects for wolf Elders (they use the generic chart effects, untested for pact 2); the wolf Vault and Corona in a client; Hrodulf's and Bjarnulf's existing scenes now carry bond effects, unplayed.
**Honest weak spots:** the wolf passives are first drafts; the Limiar's own place scenes (`reach_pending.txt`) are still not hooked; no hunter Seat exists yet.

## The Compact, Phase 4 leftovers: the Vault, heirlooms, Gehena arrival (19/12/2026)

**Implemented and tested (`VaultTest`, in the integrated GameTest):** the Vault script has the three defining deeds and each ends its scene; the three rooms build with floor, throne, way out and air above; a deed cannot be done before the Corona is whole and only once after; each deed's effects (esteem and grudge with the pact's Houses, the Elders' states, the sun shield, the Warden's clearing of Orphaned, Deaf and the Seat hunt, the reward item); the four heirlooms are given once and only for a Given Tessera; the Last Word turns the first killing blow and not the second; the Held Mirror strikes back.
**Observed in a real client:** nothing yet. The capture scene `-PnoctisShowcase=vault` (`VaultShowcase.java`) is written but its run did not finish in this session, so no `docs/gallery/lore-vault-*.png` exists. It must be run before the room is judged by eye.
**Not verified:** the Strigoi Hatch and Draugr Debt in play (only the code path is covered by reading); the wolf and hunter Vaults and Coronas (their Tesserae do not exist until Phases 5 and 6, the rooms are only built in the test); the Reign tenth and Release fifth on a boss in a fight; the arrival scenes for wolves and hunters (only the vampire path was opened); crossing the Vault door with another player in the Hall; the Vault door as a block (it is the crossing inlay, not a door).

## The Compact, Phase 4 part 2: the Verdict and the Corona (19/12/2026)

**Observed in a real client** (scene `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=verdict`, survival vampire sworn to Maren with Strigoi Slain, Lilin Stolen and Draugr Given, shots in `docs/gallery/lore-verdict-*.png`): the altar opens the Verdict with the Echo's words and the three answers marked as defining (`lore-verdict-start.png`); each one asks for confirmation with what it costs (`lore-verdict-want-confirm.png`, `lore-verdict-take-confirm.png`); "say what she wanted" gives the Tessera as Given, lights the Corona, names the ending (the Concord) and says the Echo is a portrait; "take it" closes the dialogue, the Echo stands in the nave as Maren's boss with its bar and the Hall's rule lifted (`lore-verdict-fight.png`); when it falls the Tessera is Slain, the ending is the Tyrant, the oath is broken for good and the altar answers nothing (`lore-verdict-fell-chat.png`; the "oath is broken" line scrolls off the top of the chat in the shot).
**Test only** (`VerdictTest`): the four scripts exist with exactly three effects, each defining and confirmed; readiness needs the three others and not the sworn Elder's own, a vampire, not orphaned; each answer for each of the four Elders (state, Tessera, deafness, the Prince's memory, seven days); the endings from four Tesserae including ties, once only; the lifted rule is time bound.
**Not verified:** the Verdict for Rada, Naamah and Steinar in a client (only Maren's altar was played); the fight itself against the three other Echoes (the kits are the Seat kits, tested in their rooms); a dedicated server and a restart in the middle of a fight (the sweep map is not saved: a stale Echo would stay until killed); the player dying in the fight (damage lifted until the time runs out); the Corona sockets in the shots (particles too high for the camera, the Phase 1 scene shows them); other languages (English copies).

## The Compact, Phase 4 part 1: the three Gehena Seats, heir and Orphaned (19/12/2026)

**Observed in a real client** (scene `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=seats`, survival vampire at Blood Level 80, shots in `docs/gallery/lore-seat-*.png`): the three pocket rooms open and build (Rada's cellar with hearth, crates, jars and webs, `lore-seat-rada-room.png`; Naamah's round Scriptorium with the amethyst ring, `lore-seat-naamah-room.png`; Steinar's barrow court), each Elder stands at home with her own "expecting you" line, a real right click opens the audience with her portrait and the bond options greyed with their reasons (`lore-seat-rada-audience.png`), and the siege (`Seat.begin`) brings the Court out of the chart with the House's own message (`lore-seat-steinar-kit-a.png`, `lore-seat-naamah-kit-b.png`, `lore-seat-rada-kit-b.png`, where Rada is buried). Not played by a human: the attacks were running while the invulnerable player stood still.
- Weak: the Court members are the generic Nemesis bodies of the chart (skeleton and draugr rigs also stand in Naamah's room); the Court's boss bar overlaps the Elder's bar at the top; the Elder rigs are new but reuse the existing prop shapes.

**Test only** (`ElderSeatTest`, `SeatTest`, `MoleTest`): the four Specs map line, faction and kind both ways; every Elder's scenes exist; the three arenas build and carry the return stone; the arena only opens in Gehena in the matching house; kill, receive, steal, abdicate and hunt state survive a save; the chosen heir (and "let the House decide"); the Orphaned delay (the Prince seat stays empty for three days, then the Avenger takes it and the memory is recorded); each ward (Maren half, Rada while buried, Naamah while reading, Steinar under 6 while the Court stands); the hunt `ahead` places in front of the player and returns false without ground; boss tables, signatures and pools are distinct for kinds 10 to 12.

**Not verified:** the fights played end to end by a human (timings of the buried cycle, the glyph tell, the writ chain); the Cellar Key, Verdant Seal and Unpaid Writ in a natural Gehena world; the three rooms in a client; a dedicated server; the crown marker in the Clans pyramid in a real frame; translations other than pt_br (English copies); eggs (portraits are new, not compared with vanilla in a sheet).

## The Compact, Phase 3 slice: abdication, heir and ledger (19/12/2026)

**Observed in a real client** (scene `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=succession`, survival vampire): the gift through the engine (`Seat.gave`), a Mole at rank 5, the clock of the gift set back eight days by the scene, `Seat.succession` called once; the log reads `abdication: true heir <the Mole> elder 5`, the Clans Order tab says "has abdicated. X is her heir" (`docs/gallery/lore-heir-chart.png`) and the Journal Compact chapter lists the two chronicle lines, the Mole line and the heir (`docs/gallery/lore-heir-journal.png`; both lines read "Day 0" because the world is new). The heir is not marked on the pyramid itself.

**Test only** (`SuccessionTest`): nothing before the seventh day, abdication on it, the heir is the strongest claim including a Mole's patronage, the chronicle names the heir, the blessing counts in `claim`, it happens once, the heir and the state survive a save, a dead heir is nobody's.

**Not verified:** the Journal ledger in other languages, a long natural session through the real daily tick (only `Seat.succession` is called directly in the scene; the tick calls it, the test does not run the tick), a dedicated server.

## The Compact, Phase 2: the Mole (19/12/2026)

**Observed in a real client** (preview client, natural world, a survival vampire at Blood Level 25, difficulty normal; scene `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=mole`, shots in `docs/gallery/lore-mole-*.png`). The scene uses the real payloads (`Ask` for Supply, Frame and both Orders, the dialogue screen for the heist) and the real keys for the Clans screen and the Journal:
- A rank 4 Vesper Nemesis turned in the engine becomes the Mole (loyalty 60). The File tab shows the Mole panel; Supply raises loyalty to 75 and experience by 60 (`lore-mole-file-supplied.png`); Frame names the Elder above and exiles them (`lore-mole-framed.png`, chronicle FRAMED then PROMOTED, suspicion 18).
- The Mole, given the experience by the scene, climbs to Prince; the panel then shows the head of the clan, patronage and the two Orders; both are given and drawn as "Order in force" (`lore-mole-prince.png`, `lore-mole-orders.png`; long buttons wrap onto a second row).
- The manor with the Order given: no Court, Maren asleep in her chair, the message "The Court has been sent home..." (`lore-mole-maren-asleep.png`). A right click opens `maren_heist` (`lore-mole-heist-scene.png`), the confirm box says it cannot be taken back (`lore-mole-heist-confirm.png`), "I am certain" gives the Tessera as Stolen (keepsake in the hotbar), the Elder Robbed, hunt 7, the bell message (`lore-mole-heist-bell.png`), and the Order is spent. Her bar and eyes come back at the end of the alarm (`lore-mole-maren-awake.png`).
- The Journal "Compact" tab says Stolen, the robbery line, the Mole, the stand down and "She is hunting you. 7 more nights" (`lore-mole-journal.png`); the Clans screen Order tab shows the Elder line in red over the pyramid (`lore-mole-clans-robbed.png`).
- The night hunt: `Seat.hunt` returned true outdoors, the message "Countess Maren has come for what was taken. 6 more nights" and a Field Maren with a bar (`lore-mole-night-hunt.png`; she is half hidden behind a yard prop, the framing is poor).
- Things the scene does by hand, as its log says: the experience of the Mole before the frame and before the Prince's seat (the real daily experience is slow), the death of the Prince in the second step, the time of day and the night vision for the hunt shot.

**Test only** (`MoleTest`, called from `PactTest`): patronage (+40 at loyalty 50 or more, none at 49; a rival stronger by less than the bonus loses, measured before the refill); loyalty drift, shaken by killing its own clan, sold below 20 (and the owner is hunted when it is a rank 4+ Vesper Mole), dismiss and execute clear everything; discovery rates over 20000 days per rank (3 percent at rank 1, 11 at rank 6, rising); deeds: frame needs full knowledge and a held seat above, supply once a day and the silver is taken once, the climb text; Orders: only the Prince, loyalty 50 or more, `PUPPET` gate, `Mole.seatOpen`; persistence round trip and clamping; the heist: asleep only with the Order, no Court, Stolen plus keepsake, Elder Robbed, chronicle, Order spent, hunt 7, alarm 90 s and the wake, a second lift gives nothing, the hunt once a night, the last night sets the Elder Spent, a Field kill of a Robbed Elder ends the hunt. `RaidTest`: 14 gates.

**Not verified:** Portuguese and the other languages in these screens and in `maren_heist` (translated by hand, not seen); a multiplayer server with two players (the Mole is per owner in the code, never run with two); Mole exposure from the daily engine in a long natural session (only the rates are tested); GUI scales other than 3; a dedicated server with the new payload fields; a Mole of another faction (the panel works, Orders say the Elder is not behind a door); the hunt in a cave or a roof (the fallback spawn behind the player is tested only as a position).

## The Compact, Phase 1: the Tessera of Vesper (19/12/2026)

**Observed in a real client** (preview client, natural world, a survival vampire at Blood Level 25; scene `-PnoctisPreview -PnoctisNatural -PnoctisNormal -PnoctisShowcase=compact`, shots in `docs/gallery/lore-*.png`). The dialogue was clicked through the real payloads, the manor was placed with `place structure noctis:vesper_manor`:
- The manor wakes by itself for the vampire (the countdown overlay), Maren stands receiving ("Countess Maren is expecting you. Use her to speak."); a right click on her opens the audience (`lore-maren-audience.png`).
- Audience: bond 1 (the empty frame, described), bond 2 (a Mirror Monolith taken from the inventory), bond 3 (what the mirror shows), then the gift: Tessera in the record (`given`), keepsake in the hotbar, `elder=KIN`, esteem +25 to 35, message "Bond with the Countess, stage 3 of 3" (`lore-maren-gift.png`).
- Hall: the four socket styles in the Vesper nave (`lore-hall-tessera-slain.png`, `-stolen.png`, `-given.png`; the empty one is four grey corners and is hard to see, see below).
- Siege (same player, standing set to -100, chart elder reset to alive): she waits, invulnerable and with no bar, until the player is within 6 blocks; she speaks (`lore-maren-siege-scene.png`); on "draw" the Court of three Nemeses of the Vesper chart appears (Morwen Blackwood, Narcissa Black, Lucia Crane), the message names them and the ward is up (`lore-maren-court-and-ward.png`). A blow of 100 took 37 health with the Court standing and 75 with it fallen (the ward is 0.5). Killing her: Tessera `slain` and keepsake, `elder=DEAD`, chronicle 5 entries, Prince bounty 400, 4 kin memories, esteem 35 to 5 (`lore-maren-falls.png`).
- Item icon: the Tessera shows in the hotbar and in the gift scene.

**Test only** (`SeatTest`, `CompactTest`, GameTest `pactos`): the record's bit packing for all 13 lines, no overwrite, bonds never fall, bad lines refused; `award` is idempotent and gives one keepsake; Court selection on a hand-built chart (rank 5 first by power; never hidden, wounded, captive, exiled, dead or turned; a lone Prince is the last of the Court; an empty chart has none); `receives` (standing and kin memories); the `elder` array survives a tag round trip and a damaged tag is clamped; the scripts exist and carry the new effects; `bond:`, `fight` and the effects of the residents; the ward (a Field boss has none, a Seat boss takes half while a tagged Court mob lives, none after); `begin()` ends the waiting; a Field kill gives nothing and changes nothing; a Seat kill gives Slain plus the keepsake, no standing cost, Elder dead, chronicle line, Prince bounty, kin memories for rank 4 or more only, esteem down; a second vampire's kill gives the piece but does not rewrite the chart; a werewolf gets nothing; a gift sets KIN, chronicle, favours and esteem up.
- Run with difficulty NORMAL (the fights are skipped on peaceful), as in Phase 0.

**Not verified** (please look once):
- [ ] Portuguese and the other GUI scales for the Maren scenes and the new chat lines.
- [ ] Walking into the manor by hand at Blood Level 17 and at 18 (the silence lines are only tested by reading the code and in the scene at level 25).
- [ ] The siege against a Court member who is elsewhere on the map (the teleport branch), and a restart in the middle of the siege.
- [ ] Two vampires at once at the Seat; a vampire with a Tessera entering (silence line); a werewolf or hunter entering.
- [ ] The Hall socket tile in the empty state, from a normal standing position: it is four faint grey corners. It may need to be brighter.
- [ ] The Stolen Tessera has no way to it yet (Phase 3); only the Hall style was seen, set by `/noctis compact grant stolen`.
- [ ] Balance: the 600-tick patience, the ward at 0.5, how long the fight lasts with three Court members.
- [ ] Known and pre-existing: when a raid commander or a Nemesis boss bar is on screen at the same time as an Elder's, the two names overlap at the top (seen with a Dawn Order raid on Vesper).
- Tools: `python tools/dialogue_check.py` (0 errors, 103 unreachable scenes, may only shrink), `python tools/i18n_check.py` (0 errors, eight languages), `python tools/check.py`, `python tools/guide_check.py`.

## The Compact, Phase 0 (19/12/2026)

- **GameTest (`CompactTest`, run from `PactTest`):** client points equal server points at levels 1, 2, 10 and 50; only the four vampire helmets shield, in every tier (iron, pumpkin and a werewolf helmet do not); an Elder killed at an altar lowers `rep1`; a sworn player cannot call their own Elder; every oath scene of the 13 lines gives the Writ; the `give:` effect reaches the inventory; the Writ rite needs Blood Level 6 and calls the pact's own Trial (kinds 4, 5, 6).
- **Tools:** `python tools/dialogue_check.py` (0 errors, and fails on a new unreachable scene), `python tools/i18n_check.py` (0 errors, eight languages), `python tools/check.py`, `python tools/guide_check.py`.
- **Not observed in a client:** none of the five fixes. The sun rule is covered by a test of the helmet predicate, not by watching a vampire burn in a pumpkin. Open it once: wear a pumpkin at noon as a vampire and confirm the fire and the slower damage; swear an oath and find the Writ in the inventory; use it at an altar; read the Web screen on a new character.

## The Compact design (19/12/2026, design only)

Nothing was built or run. The items below were **inferred from the code**; each needs one look in a client before the fix in Phase 0 of `docs/PLAN_NEMESIS_CORE.md` is trusted.

- [ ] A fresh sworn vampire opens the Blood Web (`J`) and sees 0 points while the server holds 4 (`Web.Sync.points` against `Web.points`).
- [ ] Killing Maren at a Pact Altar raises the vampire standing by 60 (`Dread.java:1345`).
- [ ] A leather cap stops the sun from burning a vampire (`Noctis.java:693`).
- [ ] Walking into the Strigoi Crypt at Blood Level 1 wakes the Gorged One without any offering.
- [ ] `aldric_audience`, `*_pre`, `*_post` and the Limiar place scenes cannot be opened in game (104 of 332 scripts, see the plan).

Checklist of the build itself, per phase, is in `docs/PLAN_NEMESIS_CORE.md` section 3.
## Texture round eleven (19/12/2026, branch wt/textures): non-equipment items

Family 1 (doors) and 2 (chandeliers and altars): implemented in `tools/tex11_doors.py`, `tools/tex11_lights.py` (kit `tools/tex11_lib.py`). Observed on `docs/gallery/tex11-doors.png` and `tex11-lights.png` at 8x with a 1:1 copy next to vanilla doors, lantern and brewing stand; `compare.py` items 447 of 828 PASS (443 before). Metric note: the 26 light icons are measured against the vanilla block-item pool, which says little; the eye verdict is in the ledger. NOT verified yet: the icons in the real client (inventory, hotbar, dropped, item frame, guide pages), the placed door block next to its icon.

Family 3 (vials and oils): `tools/tex11_potions.py`; observed on `docs/gallery/tex11-potions.png` next to vanilla potion, honey, experience and ominous bottles. Not yet seen in the client.

Family 4 (oaths): `tools/tex11_oaths.py`; observed on `docs/gallery/tex11-oaths.png` beside vanilla paper, map and books.

Family 5 (charms, seals, circlets): `tools/tex11_charms.py`; observed on `docs/gallery/tex11-charms.png` beside vanilla clock, nautilus shell, totem, goat horn. Not yet seen in the client; fang_crown and umbral_quartz_clasp are the least sure.

Family 6 (tomes): `tools/tex11_books.py`; observed on `docs/gallery/tex11-books.png` beside vanilla books.

Family 7 (twins: flasks, belts, rings, dancing star): `tools/tex11_flasks.py`, `tex11_belts.py`, `tex11_rings.py`, observed on `docs/gallery/tex11-rings-belts-flasks.png`. The art scrolls stay twins in silhouette (IoU 1.0) on purpose; the ingots (vanilla's one frame) and runes (four qualities of one glyph) too.

Real client (`-PnoctisPreview -PnoctisShowcase=tex5`, lines `inv`, `ground`, `hotbar`; captures `docs/gallery/tex11-client-inv-a.png`, `-inv-b.png`, `-ground.png`, `-hotbar.png`): OBSERVED the 8 doors with vanilla oak and iron doors in the inventory grid and hotbar, the 26 chandeliers and altars, all vials, oaths, charms, tomes, belts, rings and the star beside vanilla potion, honey bottle, paper, written book, clock, totem and nautilus shell; the necrophage oil tooltip and the Howler's Band advancement toast render the new icons. Dropped items were shot but spin edge-on, so they say little. NOT verified: icons in an item frame, in the Guide pages, in JEI, the placed door block beside its icon in one frame (matched by feature from `block/<wood>_door_top.png`, not shot together), and the 3D held view of these items (they use `item/generated`, unchanged).

## Texture round ten (19/12/2026, branch wt/textures)

Family 1 (weak list and same-mask audit): implemented in `tools/blades.py`, `tools/tex9_polearms.py`, `tools/tex9_inlays.py`, `tools/mask_audit.py`. Observed on 5x and 10x sheets next to vanilla swords, hoe, axe and terracotta (`docs/gallery/tex10-blades.png`, `tex10-polearms.png`). Not yet verified in the real client: the new blades and scythes in hand (the held models in `tools/held.py` were built for the old silhouettes, see family 3), the strigoi inlay in a court.

Measured after round ten (ledger weak entries included): blocks 505 of 892 PASS, items 443 of 828 (the fall from about 495 is the 101 armour and blade icons now marked weak by eye, not a regression of the art).

Armour (leggings, boots, helmets, chestplate hems) and blade edges: implemented as above; observed on `docs/gallery/tex10-armour.png` and the mask sheets only. NOT verified: the worn armour layer in third person (icon and worn texture were not compared), the held blades in `tools/held.py`, left hand.

Crossbows, oaths, tomes and six trinkets (owner's believability complaint): implemented in `tools/tex10_crossbows.py`, `tex10_oaths.py`, `tex10_books.py`, `tex10_trinkets.py`. Observed on 10x and 12x sheets beside vanilla (`docs/gallery/tex10-crossbows.png`). To verify in the client: the three crossbows in hand and in the hotbar through standby, three pulls and loaded (the held 3D models come from `tools/held.py` and were not changed), the nine oaths in the inventory, the five tomes in the Guide and the hotbar.

## Texture round nine (19/12/2026, branch wt/textures)

Weak list and family 1 (scythes, sickles, axes, lances, scrolls, guns, crossbows, blade guards, dust, seeds, charms). Implemented: `tools/tex9_polearms.py`, `tex9_scrolls.py`, `tex9_trinkets.py`, `tex8_guns.py`, `tex7_bows.py`, `blades.py`, ledger helper `tex9_ledger.py`. Measured: `compare.py` items 534 PASS, blocks 497 (before 511 and 497); the eight scythes and axes still FAIL `area+ iso- coh+` against the 51 px hoe (a scythe needs length). `check.py` and `i18n_check.py` clean. Observed on 8x to 12x sheets next to vanilla (`docs/gallery/tex9-f0-weapons.png`, `tex9-f1-scrolls-dust.png`) and in the real client (`-PnoctisShowcase=tex5`): hotbar and inventory at 1:1 with the scythes, lances, crossbow, scroll and paper beside iron axe and hoe, and the dropped items on grass seen from above; they read as what they are. Not verified in game: the held 3D models of the scythes, crossbows and guns are separate builds (`tools/held.py`) and were not changed; the dust, seeds and charm icons were redrawn after the client launched, so they were only seen on sheets; the socket overlays of the redrawn weapons in the socketing screen; the other 60 blade icons and the four rune ladders in game.

Family 2 (glass, rug corners, faction inlays): implemented in `tools/tex9_glass.py`, `tex9_cloth.py`, `tex9_inlays.py`. Measured: blocks 493 of 892 PASS (497 before: the new inlays have fewer tones than glazed terracotta, the smoked glasses sit further from tinted glass), `check.py` clean except the pre-existing density-pass warning (not run, as instructed). Observed on sheets at 8x (`docs/gallery/tex9-f2-inlays.png`, `tex9-f2-glass.png`) next to vanilla glass, tinted glass, sea lantern and glazed terracotta. Real client (`-PnoctisShowcase=tex5`, `blocks over top|glass`; the first scene of a run is always shot before the panel is built, so a throwaway line goes first): the 12 inlays laid as 3 by 3 floor panels are 12 distinct mosaics beside vanilla's glazed terracotta (`docs/gallery/tex9-f2-inlays-ingame-a.png`, `-b.png`; block ids are `<line>_inlay`); the rug corners and edges on a floor show the base through the cut corners, no black squares (`tex9-f2-rugs-ingame.png`); the mirror glass is translucent silver over white and black concrete next to vanilla glass and tinted glass (`tex9-f2-glass-ingame.png`). Not verified: the smoked glass on the street lamps and shelves that use it, several rugs joined on a real floor, the inlays in a built court.

Family 3 (court fires): `tools/tex9_fires.py`. Measured: blocks 505 of 892 PASS. Observed: the 8 frames of all 12 strips on the sheet (`docs/gallery/tex9-f3-fires.png`, frames 0 and 3) and in the real client as braziers laid out from above (`blocks over top <line>_brazier`). Real client: all twelve fires seen as braziers from above (`docs/gallery/tex9-f3-fires-ingame-a.png`, `-b.png`); vanilla campfire smoke covers part of the comparison row. Not verified: frost_tiles in a built street, the animation speed in motion (frametime 2 kept from round eight, only still frames were shot), the pinnacles and the fireplace, the light level each fire should cast (the textures do not change it).

## Texture round eight (19/12/2026, branch wt/textures)

Family 1 (nuggets, firearms, hunter's crossbow, books, court ashlars): implemented in `tools/tex8_nuggets.py`, `tex8_guns.py`, `tex8_ashlar.py`, `tex7_bows.py`, `tex7_books.py`. Measured: icons 497 of 817 and blocks 497 of 892 PASS; `check.py` and `i18n_check.py` clean. Observed on the comparison sheets at 8x and 1:1 next to vanilla (not the game yet): nuggets read as chunks beside iron, gold and copper; the guns read as guns; the hunter's crossbow reads as a crossbow with a wooden prod; the emblems of the five books read at 1:1; the 13 ashlars are 13 different bonds. Inferred: the 3D held models of the guns are unchanged, so only the inventory icon differs in hand. Not verified: any of it in the running client.

Family 2 (sword lines, scythes, sickles, axes): implemented in `tools/blades.py`, `tools/tex8_polearms.py`. Measured: median blade area 90 to 81 px, items 495 of 817 PASS (weak ledger entries hold some back); `check.py` and `i18n_check.py` clean. Observed in the real client (`-PnoctisShowcase=tex5`, new `ground` scene): hotbar and inventory beside iron and diamond swords, dropped on grass, first person scythe and crossbow, third person pistol; the items read as what they are at 1:1. Not verified: every one of the 68 blades held (the held 3D models are separate and unchanged); multiplayer; all 13 ashlars in a built wall (only a flat wall row was planned, see the family 1 note).

Family 3a (runes): `tools/tex8_runes.py`. Measured: 49 of 133 PASS (0 before), items 506 of 817. Observed on sheets only (8x, 1:1 and 5x all 132 beside vanilla gems and sherds); to verify in the client: a rune in each of the four qualities in hotbar and inventory, and the rune slots in the socketing screen.

Family 3b (belts, three potions, umbral_quartz, rootstone): `tools/tex8_trinkets.py`. Observed on 10x sheets only. To verify in the client: the four belts in the trinket slots, the three brews in the hotbar next to a vanilla bottle, the held look of the potions (drink animation).

## Texture round seven (19/12/2026, branch wt/textures)

Implemented: the generators listed in CHANGELOG (`tex7_*`), roles re-paired in `tools/compare_roles.py`, the eye ledger in `compare.py`. Measured: icons 503 of 817 and blocks 491 of 892 PASS with the honest yardsticks; bows and crossbows all FAIL by metric (`iso- coh+ step+ light-`), the 11 ingot, nugget and raw icons PASS or miss by a hair, the 8 guns 7 of 8 PASS. Observed in the real client: ingots, bows, guns, books and templates in the inventory and hotbar; the hunter's crossbow held in first person (the 3D model is unchanged and reads as a crossbow) but its icon looks like a pick at 1:1. Not verified: dropped items, third person, the books and guns held, crypt_stone placed in a world (it is only on models such as the sarcophagus and broken column, there is no block of that name; the second run placed them next to vanilla stone bricks and deepslate bricks, but the screenshot was overwritten), sockets overlay alignment on the new bows and guns by eye in game, everything in the "Not done" list.

## Texture round six, part two: flesh and bone, log ends, templates, bloodstone (19/12/2026, branch wt/textures)

Implemented: `tools/tex6_flesh.py`, `tex6_logs.py` (both loaded by `finish_blocks.py`), `tex6_templates.py`, `tex6_gems.py`. Measured: blocks 490 to 498 of 892 PASS, icons 508 to 510 of 817. Observed in the real client (flat world, noon): log tops next to vanilla, bone and sinew blocks next to vanilla bone and netherrack, the four template cards and the bloodstone in the hotbar beside the vanilla netherite template, emerald and diamond. Not verified: `gore_flesh`, `gore_bone` and `gore_bone_charred` are not placeable blocks (only used inside models), so they were not seen in the world; the log tops on a placed log with the bark side next to them (the scene shows tops only); the templates in a smithing table or the creative tab; the icons in a Gehena or Limiar light.

## Texture round six: glass translucency, scythes in first person (19/12/2026, branch wt/textures)

Implemented: `tools/tex_glass.py` (stained glass alpha 104 field, 163 frame; `sorrow_ice` alpha 190), `tools/check.py` alpha check, `tools/held.py` `scythe_hold`, `Tex5Showcase` scenes `glass` and `fps`.
Observed in the real client (flat world, noon, `-PnoctisShowcase=tex5`): before, the 13 faction windows read as solid coloured blocks, only the white concrete column behind them showed through; after, they let the white and black columns and the sky show through the way vanilla's red and blue stained glass do beside them, with the emblem, frame and gleams still visible (`docs/gallery/tex6-glass-after-a.png`, `-b.png`, `-panes.png`). Panes connect and read as thin glass. `sorrow_ice` next to vanilla ice and packed ice: translucent, the backdrop shows. First person, standing: all five scythes show the long snath and the crescent; during the attack swing the weapon lies along the bottom of the screen with the crescent at its far end (same engine behaviour as for any long item) and now stays more readable (`tex6-scythes-fp-after.png`).
Measured: comparative totals unchanged (blocks 490 of 892, icons 508 of 817). `python tools/check.py` and `python tools/i18n_check.py` clean.
Not verified: glass at night with `light_emission` 15 (the windows glow by design), windows inside the real structures and against a Gehena or Limiar sky, the glass in the owner's installed jar (needs a new build), the scythes with a shield or two items in the off hand, left-handed players (the left-hand display is the mirror of the right and was computed, not seen), the swing at a different FOV or with view bobbing off.

## Texture round five: planks, trapdoors, doors, metal decor, stone, codices, first look at the real game (19/12/2026, branch wt/textures)

Implemented: `tools/tex5_planks.py` (hall woods, 5 planks, 8 trapdoors, 16 door faces), `tex5_metal.py` (9 faces), `tex5_grain.py` (10 stone faces), `icon_codex.py` (3 icons), `tex5_sheet.py`, `tex5_dump.py`, the preview scene `Tex5Showcase` (`-PnoctisPreview -PnoctisShowcase=tex5`, script `run/tex5.txt`), `compare.py --list`, and 24 armour icons restored from before the palette merge.
Measured: blocks 458 to 490 of 892 PASS (19 not measured: 13 grand chandelier atlases plus 6); planks 3 to 12 of 13, trapdoors 1 to 8 of 8, doors 10 to 23 of 24, metal decor 7 to 13 of 16 measured, stone 9 to 14 of 27; icons 527 to 508 of 817 (the 19 lost on purpose, see `docs/COMPARE_NOTES.md`).
Observed in the running game (3 client runs, all completed, the round-four hang did not recur): ores next to vanilla in daylight (read thinner than vanilla); Gehena red light and Limiar dusk, bricks, ores, crystal and flesh blocks read correctly, vanilla stone bricks in Gehena turn purple; faction stained glass renders as an opaque coloured block with raised squares; hotbar and inventory at GUI scale 3: scythes, bows, crossbows, runes, rings, books, potions and the restored armour icons are distinct and readable next to vanilla iron, diamond and netherite; the three new codices read as three different books; new planks in daylight (bonewood next to birch, cinderwood with ember specks, ghostwood vertical staves), trapdoors seen from above show frame, grain and bevelled windows. Held scythe: third person reads as a scythe; first person shows only a small grey head that reads like a pickaxe head (model angle, not texture, not changed).
Not verified: doors placed in a wall (the scene fills blocks, so only trapdoors were seen), the four hall woods and the crypt metal faces on their own models (they are not placeable blocks, they are used by furniture models), the mournwood and bonewood planks in Gehena light, mipmapped distance look, held items other than the scythes, 24 restored armour icons worn (the armour model uses its own texture).

## Texture round four: comparative, cloth, glass, ores, icons (19/12/2026, branch wt/textures)

Implemented: `tools/compare.py` with `tools/compare_roles.py`, `tex_misc.py`, `tex_glass.py`, `tex_cloth.py`, `icon_lib.py`, `icon_art4.py`, `icon_quant.py`, ore changes in `tex_ore.py`. Measured: blocks 458 of 892 PASS (strict 73), icons 527 of 817 (strict 80), per family in `docs/COMPARE_REPORT.md`. Observed on sheets: `docs/gallery/tex4-*.png` and `docs/gallery/compare/`. `python tools/check.py` and `python tools/i18n_check.py` clean. Not verified: everything in a running client (the showcase hung once), glass transparency and emblems on a real window, lamp glow in darkness, cloth on real rugs, the new icons in the inventory and in the hand, the armour icons on the inventory armour slots.

## Texture round three: crystal and metal blocks, roof trims, sapling, scythes (19/12/2026, branch wt/textures)

Implemented: `tools/tex_crystal.py` (8 faces, 15 companion files), roof trims in `tools/tex_roof.py` (13), `tools/tex_sapling.py`, three scythe icons in `tools/icon_art3.py`. Measured with `tools/tex_cmp.py HEAD ...` (CHANGELOG). Observed: `-PnoctisShowcase=tex` (`docs/gallery/tex3-crystals-metals-ingame.png`, `tex3-roofs-eaves-ingame.png`), sheets `tex3-crystals-metals.png`, `tex3-roof-trims.png`, `tex3-sapling.png`, `tex3-icons-scythes.png`. `python tools/check.py` and `python tools/i18n_check.py` clean. Not verified: the crystal glow overlays and glossy map in darkness and with a shader, roof trims on a real eave, the scythe icons in the hand and the inventory.

## Texture round three: ores, four stones, organic faces, six icons (19/12/2026, branch wt/textures)

Implemented: `tools/tex_ore.py` (24 ores), `tools/tex_stone3.py` (4), `tex_organic.py` (veined flesh, marrow block, profane obsidian), `tools/icon_art3.py` (grimorio, medalha, presa, bloodstone, sunstone, eclipse shard). Measured with `tools/tex_cmp.py HEAD "_ore$" ...` (CHANGELOG). Observed: `-PnoctisShowcase=tex` (`docs/gallery/tex3-ores-stones-ingame.png`), sheets `tex3-*.png`. `python tools/check.py` clean. Not verified: the icons in an inventory slot and in the hand (judged on the sheet at 1x and 8x), glow overlay of veined flesh and profane obsidian in darkness, the ores inside generated veins, mipmapped distance.

## Texture round three: masonry, roofs, stone bricks, trapdoors, dark sods (19/12/2026, branch wt/textures)

Implemented: `tools/tex_masonry.py` (26 faces), `tools/tex_roof.py` (39), `tex_stone_set.py` (10 bricks plus hollowstone, rimeslate, spirestone), `tools/tex_trapdoor.py` (8), `tex_soil.side_of` (5 dark sod sides). Measured with `tools/tex_cmp.py HEAD "<regex>" "<vanilla regex>"` (numbers in CHANGELOG). Observed: `-PnoctisShowcase=tex` (`docs/gallery/tex3-*-ingame.png`), sheets `docs/gallery/tex3-*.png`. `python tools/check.py` and `python tools/i18n_check.py` clean. Not verified: whole roofs on a building (stairs, slabs, the eave models use `shingle_top` and `shingle_butt`), the court ashlar on the braziers and pinnacles in a structure, far mipmaps, the Gehena red light, trapdoors open and in a doorway, the cinderslate ember pixels in darkness.

## Texture round two: ground covers (19/12/2026, branch wt/textures)

Implemented: 4 faces (`tex_organic.py`). Observed: `docs/gallery/tex2-covers*.png`. Not verified: placement of the patches on a real surface, tint under the Gehena light.

## Texture round two: faction masonry and roofs (19/12/2026, branch wt/textures)

Implemented: 84 faces enriched by `tools/tex_enrich.py` (idempotent, bases in `tools/enrich_base/`). Observed: `-PnoctisShowcase=tex`, `docs/gallery/tex2-masonry-roofs*.png`. Not verified: whole roofs on a building (stairs and slabs), far mipmaps, the Gehena red light.

## Texture round two: bricks and organic materials (19/12/2026, branch wt/textures)

Implemented: 10 stone bricks (`tex_stone_set.py`), 11 flesh, bone, ice faces (`tex_organic.py`). Measured with `tools/tex_cmp.py 99e6dded`. Observed: `-PnoctisShowcase=tex`, `docs/gallery/tex2-bricks*.png`, `tex2-organic.png`. Not verified: stairs, slabs and walls of these bricks in a structure, the veinrock and cinderslate glow in darkness, ice transparency behaviour.

## Texture round two: leaves (19/12/2026, branch wt/textures)

Implemented: ten leaves from `tools/tex_leaves.py`. Observed: `-PnoctisShowcase=tex`, `docs/gallery/tex2-leaves*.png`. Not verified: a whole tree canopy at distance, fast graphics (opaque leaves), glasswillow animation, saplings.

## Texture round two: soils, sods, sands (19/12/2026, branch wt/textures)

Implemented: 32 faces from `tools/tex_soil.py`. Measured with `tools/tex_cmp.py 75734eaf`. Observed: `-PnoctisShowcase=tex` (`top:` lines from above), `docs/gallery/tex2-soil-*.png`. Not verified: mipmaps, night glow, slopes, a real Gehena or Limiar landscape.

## Texture round two: stone (19/12/2026, branch wt/textures)

Implemented: 24 stone, slate, basalt and gravel faces from `tools/tex_stone_set.py`. Measured: `python tools/tex_cmp.py 4977598c "<regex>" "<vanilla regex>"` (cluster 4.6 to 3.6, vanilla 2.1). Observed: `-PnoctisShowcase=tex` with `run/tex_blocks.txt`, `docs/gallery/tex2-stone-*.png`. Not verified: far mipmaps, night, the glow overlays of cinderslate, hollowstone and ember gravel in darkness, stairs, slabs and walls made of these stones, structures that use them.

## Texture round two: woods (19/12/2026, branch wt/textures)

Implemented: planks, logs and stripped logs of eight woods painted by `tools/tex_paint.py` and `tools/wood_src_r2.py`, rimewood and sable, eight door icons. Measured: `python tools/tex_metric.py --compare c4de2fd5 --only "(ghostwood|thornwood|...)"` (cluster size 2.9, contrast 9.2, span 41 against vanilla 2.5, 13.6, 54). Observed: `-PnoctisShowcase=woods` (`docs/gallery/tex2-woods-ingame.png`) and `docs/gallery/tex2-wood-*.png`. `python tools/check.py` and `python tools/i18n_check.py` clean.
Not verified: far mipmaps, night, Gehena red light, door item icons in an inventory (only in the sheet), rimewood and sable in a structure.

## Hand-drawn woods (19/12/2026, branch wt/textures)

Implemented: 64 wood faces and 8 door icons from `tools/wood_src_*.py` (see CHANGELOG). Measured: `python tools/tex_metric.py --compare <rev> --only "(ghostwood|mournwood|...)"` (cluster size 4.2 to 2.4 against vanilla 2.2). Observed: scene `-PnoctisShowcase=woods` and the sheets `docs/gallery/tex-wood-*.png`.

To check in game:
- [ ] A wall of each wood at 5, 15 and 40 blocks (mipmaps), in sun, at night and in the Limiar and Gehena light.
- [ ] Doors open and closed, trapdoors open and closed, fence gates, buttons, plates, stairs and slabs of every wood (only the booth scene was photographed).
- [ ] Cinderwood log and top glow (two and four pixels); stripped variants of every log.
- [ ] Door item icons in the inventory next to a vanilla door; they are still the 2:1 squeeze of the new door.
- [ ] `python tools/finish_blocks.py` then `git status` shows no change in the 64 faces (deterministic), `generate.py` order unchanged.
- [ ] Judge against the owner's bar: does it still read smoother than vanilla anywhere?

## Nemesis bodies, Clans screen and choices (17/12/2026)

- GameTest: all suites pass (NemesisBodyTest 300 checks, including an ally beaten back by a mob and finished by another player).
- Observed in a real client with staged scenes: bodies with scars, Clans screen in en and pt at GUI scales 2 to 4, written scene, choice screen and its confirmation. Observed unforced: the director sent a first Nemesis in survival and it spoke first.
- Not verified in a client: a full loop by hand (beat one, spare or capture, see the file change; die and read it again), discovery of a weakness, trophies as tribute, Veiled, Gaoler, turned allies, multiplayer, balance. The automated play-through (`-PnoctisShowcase=nemesisplay`) died to the Nemesis's cub before reaching the choice and was not rerun after its gear and the minion fix.

## Seats and scythes (17/12/2026)

Observed in a real client, on a separate copy of the project with the same two patches (`docs/gallery/fix-seats-and-scythes.png`):

- [x] Seats: feet were at +1.325 over the block floor, now at -0.15 / -0.20. Checked on `velvet_chair`, `velvet_throne`, `log_bench` and `chapel_pew`.
- [x] Scythes: all five in third person with the blade forward. First person unchanged.

Not verified:

- [ ] The other seat pieces, and dismounting from each of them.

## The Elders of the Hall of Oaths (17/12/2026)

`ElderTest`, inside the `pactos` GameTest. Client run: `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=elders` (screenshots `showcase_elder_*`, state in the `NOCTIS ELDER` log lines; the kept ones are `docs/gallery/dialogue-elder-*.png`).

Observed in a real client (screenshots read; singleplayer, flat world):

- [x] A real right-click on the Vesper oath altar opens Countess Maren. Arms and arts opens the preview and Back returns to the same conversation.
- [x] en_us at GUI scale 3: Maren (first page, decision, confirmation), Baba Rada (what the blood gives, refused, and the different conversation on coming back).
- [x] pt_br: Jarl Bjarnulf before the oath and as the player's own Elder (scale 3), Mister Lamb through the confirmation box and his last words (scale 2). "Sair do Salão" put the player in the overworld, sworn.
- [x] pt_br Art Library top bar: full "Nível de Sangue 25" at 640x400, "Nv 25" at 427x267, no overlap with the Guia tab in either.

Covered only by the GameTest (server side, no screen):

- [x] All 39 conversations exist; every oath option is its own bloodline's, defining, with a confirmation; the sworn conversations have none.
- [x] For each of the thirteen: first meeting at its altar, refusal remembered, return conversation, the oath, the trip home, visiting after the oath, own conversation, no second oath at another altar.
- [x] Refused: `Hall.choose` without a conversation, with a conversation open, and with a confirmation pending; the old `/noctis hall <line>` command; `confirmed=true` on the first click; a stale page; another session id; an index not on screen; confirming from 40 blocks away; confirming after the altar was removed; an oath sworn elsewhere in the meantime; another pact; another bloodline's altar; replaying the confirmed packet.
- [x] Slot grammar (`TextFill.apply`): "Vela ×16", a kept English plural, no doubled article in en or pt_br.

Not verified:

- [ ] Most Elder pages have not been read on screen: 4 of the 13 Elders were opened in the client.
- [ ] Clicking answers and the Arms and arts button with the mouse (the capture calls the screen's methods; only the altar was a real click).
- [ ] A dedicated server, two players at the same altar, quitting the game between the oath and "Leave the Hall".
- [ ] Quest text with a counted item on screen; the grammar rule is tested on the string function only. Nemesis names carry no gender, so other pt_br lines may still agree with the wrong one.

## Foreign arts: scrolls and lessons (16/12/2026)

`LessonsTest`, inside the `pactos` GameTest, 664 checks, 0 failed (full run: all 4 required tests passed). Client run: `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=lessons` (screenshots `showcase_lessons_*`, state in the `NOCTIS LESSONS` log lines).

Observed in a real client (singleplayer, flat world, a Vesper vampire and a rank 3 scholar of the Thorns):

- [x] Sneak + right-click at Blood Level 12: no scrolls on the shelf, the scholar names the next art and the Blood Level it needs.
- [x] At Blood Level 30 and standing 20: right-click, "Show me what you have", five scrolls on top with their prices; Crimson Chain bought through the merchant menu for 32 emeralds and 2 ichor.
- [x] Right-click with the scroll teaches it and uses it up. It shows under Foreign arts at 24 energy / 12s (native 16 / 9s), binds to slot 1 and casts from it, taking 24 energy.
- [x] Still known and still bound after dying and respawning, and after saving, leaving the world and opening it again (server data and the client's copy).
- [x] Icons of the three pacts in the hotbar; tooltip and Art Library read in en_us and pt_br at GUI scale 3, 1280x800.

Covered only by the GameTest:

- [x] Which houses teach which lines, the standing / Blood Level / scholar rank gates, non-scholars and the player's own house offering nothing, offers rebuilt per customer.
- [x] Cross-pact lessons, refusal when reading without standing or level, creative reading for free.
- [x] Player clone event, Blood Web reset keeps lessons, Elixir of Oblivion erases them.
- [x] Quest rewards: direct lesson, scroll when not ready, payout of an old `art_owed:` flag.

Not verified:

- [ ] Multiplayer (two customers at one scholar; offers are rebuilt when each opens the trade).
- [ ] Balance of prices and of the +50% / +35% over a real playthrough.
- [ ] Each of the teachable arts cast as a foreigner. One was cast by hand; the casting path is shared, but arts that lean on their own line's passives may feel weaker.
- [ ] The seven other languages on screen (checked by `i18n_check.py` only).

## Dialogue, quests in play and the Journal (16/12/2026)

`DialogueTest`, inside the `pactos` GameTest, 402 checks, 0 failed (full run: all 4 required tests passed). Client run: `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=dialogue`.

Observed in a real client (screenshots read; singleplayer, flat world, night):

- [x] A real right-click on a resident opens the conversation screen; the real `N` key opens the Journal.
- [x] Hub, a story scene with a locked answer and its reason, a defining answer with its confirmation box and the line after confirming, a quest offer and the answer after accepting.
- [x] Journal tabs with content (active, finished, choices), the abandon confirmation, the HUD tracker with a counter, bar and deadline.
- [x] en_us at GUI scale 3 (427x267); pt_br at scale 2 (640x400), scale 3 and scale 4 (320x240, the smallest the game allows: no portrait, long text scrolls). No overflow or overlap seen in those shots.

Covered only by the GameTest (server side, no screen):

- [x] All 293 scripts load and every option points at a node that exists; conditions; scene order and variants; one character per slug; resume after leaving.
- [x] Effects: flags, esteem, conscience, items, rumours, `set_`/`clear_` ripples; an option pays once however often the scene is replayed.
- [x] Refused: no session, another session, a stale or repeated page, an index never offered, a locked answer, a condition that stopped holding, 30 blocks away, a resident that is gone, a defining answer without the server's confirmation, a second defining answer at the same node, abandoning somebody else's quest.
- [x] Offer to reward through the same calls the clicks make: cull, supply (in parts), amends (tribute and apology), hunt (the Nemesis takes a body near the place), relic (the item appears once and is consumed at turn-in); funeral is only checked up to the offer. Trade opens from the conversation. The noble's house contract is issued from it. A hostile faction offers only Farewell; a heavy grudge offers only amends.
- [x] Journal payload, pin and unpin, garbage from a client, NBT round trip of the new data.

Not verified:

- [ ] Clicking answers and buttons with the mouse, scrolling, and arrow/Enter/Esc navigation (the capture picks answers through the screen's methods).
- [ ] Listening to the `dialogue.*` and `journal.*` sounds.
- [ ] Walking to a hunt or relic site and finishing it in a client; a funeral from start to end.
- [ ] A dedicated server, two players with the same resident, a quest held across quit and relaunch in a real client.
- [ ] Residents inside generated towns (the capture spawns them on flat ground), and daytime refusals on the screen.
- [ ] Most of the 293 scenes have never been read on screen; only Bellamy's first and third were.

## Sound overhaul (16/12/2026)

Implemented and measured with scripts. **NOT heard by a human**: the author of this pass cannot listen to audio.

- [x] Measured: all 1465 OGG files decode completely; all 1465 references in `sounds.json` resolve.
- [x] Measured: the 20 `ambient/` and `region/` loops are byte-identical to the files from before the pass.
- [x] Measured: no clipping; loudness, duration, edge steps and spectral similarity before and after with `tools/sound_audit.py` (see `docs/gallery/sound-metrics-before-after.png`).
- [x] Measured: a forced re-render of 15 files across voices, spells, stingers, horns, footsteps and music is byte-identical.
- [x] Checked: `python tools/i18n_check.py` reports 0 errors with the 30 new subtitle keys.
- [ ] Not run: Gradle, GameTest, the client. This pass was not allowed to start them.
- [ ] Needs in-game listening: every creature voice (start with the common fiends, then lords and sovereigns), whether each still fits its model, whether anything is harsh, comic or tiring on repeat.
- [ ] Needs in-game listening: spell cues against their VFX, especially multi-wave novas and bursts, blinks and summons; volume against vanilla sounds.
- [ ] Needs in-game listening: the Crimson Gate, the Hall cues, level up.
- [ ] Needs listening: all eight music tracks from start to end.
- [ ] Needs Java work first, then listening: the 64 events in `docs/SOUND_HOOKS.md`, including whether the three loops are seamless in the game.
- [ ] Known, measured: 63 pairs of events from different owners still score as near-identical (mostly creatures of one archetype, lord against sovereign spawn roars, spells with the same element and shape); 23 older or long events are outside their class duration target.

## Quest engine D1 (16/12/2026)

`QuestTest`, inside the `pactos` GameTest, 303 checks. Observed in a client: nothing.

- Implemented, tested: every state transition and the illegal ones; stages; offer refusals (switch off, unknown template, pact, bloc, tier, cooldown, missing context, duplicate); the caps of 5/12/50/200/64/256; tier, danger and recommended level; full, partial, repeated and daily-capped pay; full inventory; decisions and the defining rule; conscience range; ripples (once, order, NBT round trip, a handler that throws); the four ripple handlers; a Nemesis killed by another cause or player; giver death; settlement fall; two players with one template; NBT, codec and compressed round trips, damaged data; the commands through the dispatcher at both permission levels.
- Implemented, tested by posting the real event on the bus: kills (`LivingDeathEvent`), crafting, brewing, item pickup, the death of a giver or escorted NPC.
- Implemented, tested by calling the function the hook calls, not through the game action: feeding, sabotage (right click on a block), raid resolution, player death, logout, talk, delivery, choice.
- Measured (headless server, one machine): 0.0015 ms per tick for one player with 5 active quests; 0.024 ms per unrelated death with 101 books and 500 quests.
- Inferred, not checked: that the `Nemesis.kill` queue credits the right player in real play (the killer is resolved by player name; the tests pass the killer directly); the extra blood drain of a ruthless vampire in `Noctis` (only `Quests.extraHunger` is asserted); that the reward sizes, the silver amounts and the danger bands feel right.
- Needs a test in a client: all chat and overlay lines in en_us and pt_br; a quest held across a real quit and relaunch; two real clients; a real raid that ends while a defence quest is active; the config switches from the file (tested through an override).
- Not testable until D2 to D4: taking a quest from an NPC, turning it in to them, the confirmation of a defining choice, offers that appear by themselves.
- `RaidTest.phases` failed in 2 of 4 runs while this was built ("Wave 1 has 2 bodies, within the cap"): wave 1 was the column that had materialised at the first loaded point of the road, and with the random test origin that point can sit at the edge of the loaded chunks, where the runners find no ground. The test now dematerialises the column as the assault opens, so wave 1 spawns at the target; no assertion changed. Inferred from the code, not observed in a client: a real column that materialises at the edge of loaded ground may likewise arrive short.
- Try it: `/noctis quest offer cull`, `/noctis quest list`, `/noctis quest accept <id>`, kill what it names near where you stood, `/noctis quest list` again, then `/noctis quest complete <id>`.

## Nemesis phase 1 (17/12/2026)

Implemented and checked by `NemesisTest` (inside the `pactos` GameTest, about 12,400 checks). Observed in a client: nothing; the engine has no body or screen yet, so there is nothing to see except chat output from the commands.

- Seat limits, promotion by experience, succession after a rank 6 and a rank 4 death, the usurper rule (implemented, tested), flight, player win and the vacancy, rival duel with a fixed seed and 1000 duels in aggregate, fear and exile, per-faction cap and pruning, round trip NBT to object to NBT, knowledge per player, the raid hook (the commander is a roster Nemesis, the system off falls back to invented champions), the cost (0.2 ms budget; measured about 0.0001 ms per tick), the 300-day ecosystem (seats of ranks 2 to 5 at least 95 percent, the Prince's seat never empty more than 3 days in a row).
- Commands (implemented, tested through the dispatcher): `/noctis nemesis list|inspect|promote|kill|spawn|reset|sim|cost`.
- Needs a test in a client or a long run: a real player killed by a real raider (the event hook is tested by posting the events; `Nemesis.init` registers the real `LivingDeathEvent` listener); a Nemesis's chat line wording; the config switches (`nemesis=false` is tested through an override, not through the file); a server restart in the middle of a raid with a Nemesis commander.
- Inferred, not checked: that the pace (about a seat change a day per faction in the 0.4 events/day model) feels right to a player. The tool constants come from `tools/nemesis_sim.py`; they are tuned numbers, not play-tested ones.
- Try it: `/noctis nemesis spawn vesper 4`, `/noctis nemesis list vesper`, `/noctis nemesis kill <id>` then `/noctis nemesis sim 10` and list again; the chain fills.

## Brain bug hunt (17/12/2026)

Implemented and checked by `RaidTest.brainBugs` (inside the `pactos` GameTest). Observed in a client: nothing. The disk-load cases are tested by posting `EntityJoinLevelEvent(entity, level, true)` by hand; the real chunk reload that fires it is inferred from the NeoForge source (`loadedFromDisk`), not observed.

- Raid body in an unloaded chunk (implemented, tested with the event posted by hand): plan a march, save and quit, or walk away until the column dematerialises; come back. No second, unled column of the same raid. A Wayfarer that the raid no longer lists leaves when its chunk loads. Needs a client check.
- Emissary (implemented, tested): send an emissary, leave until its chunk unloads past the 200 tick grace, return: no messenger stands in the town with nobody to ask. Needs a client check.
- Final wave with nobody there (implemented, tested): stand far away or log out in the third wave of a raid on your home: it is settled in the books ("while you were gone"), never counted as a repelled raid.
- Bounty hunters (implemented, tested): make peace while hunters are on your trail, or walk away from them, then wait 9000 ticks: they go away. Needs a client check.
- Switch (implemented): with `raids=false` the messengers' clocks still run (tested). With `worldBrain=false` a raid under way is now recalled on the 20 tick step (code path only, needs a test and a client check with a restart: the config cannot be flipped inside the GameTest).
- Not tested: raid body in a different dimension, banner and cobweb nets left in an unloaded chunk when a raid resolves, the tribute record cap (64) when full.

## Panes, creative tabs and travel commands (17/12/2026)

By hand in the game:
- Walk the corners of a Vesper town, a Dawn bastion and a cathedral with stained glass. Every pane must meet the wall behind it (an L at an inside corner, no gap at a pillar). Bars and the four tracery windows too. Regenerate a structure and run `python tools/pane_fix.py <id>` if a gap comes back.
- Open the creative inventory: the 4 Noctis tabs plus Creatures. Check that stairs, slabs and walls sit next to their block and nothing looks misfiled.
- As an operator: `/noctis gehena`, `/noctis threshold`, `/noctis limiar`, with and without a player name, then `/noctis return`. A non-operator must be refused. Try it in a flying machine, on a mount and in water.
- Run `python tools/pane_fix.py --dry`: it must report 0 panes to change.

## The Guide book (16/12/2026)

Implemented and checked by tools: `python tools/guide_check.py` (216 pages, 0 errors, 12 pictures pending) and `python tools/i18n_check.py` (0 errors in all eight languages). Written, not run: GameTest `GuideTest` (called from `PactTest.run`: every page parses, every link, item, entity, boss, recipe, milestone and lang key exists, search text is non-empty). Not seen in game: the whole screen. Hand checks, in this order:

- Opening: press `H`, run `/noctis guide`, use the Noctis Atlas and each of the three Codex books (right-click in hand or on a Pact Altar must still run the rite; in the air it opens the Guide). Each Codex opens on its pact's start page; the Atlas resumes the last page. The window is filled edge to edge at every GUI scale (1 to 4) and after resizing; the text is readable at scale 2.
- Navigation: scroll the page with the wheel and with the scroll bar; click a chapter to open it and a page to read it; click the links in the text; breadcrumb, previous and next arrows, `Alt` + Left/Right history, `Page Up/Down`, `Home`, `End`. The tab bar at the top (Pact Menu, Blood Web, Art Library, Guide) switches screens and `Tab` cycles them.
- Search: `/` or `Ctrl` + `F` focuses the box; type a word of a title and a word from the middle of a page (for example "Fissure"): both must list the page; "Results: N" and "Nothing found" appear; `Esc` clears the search and then closes.
- Bookmarks and history: bookmark with the `+` button next to the breadcrumb (it becomes `*`) or `B`; the ninth bookmark must say the limit is 8; remove one; reopen the game and check that bookmarks, recently read and the last page are still there (`config/noctis-guide.json`).
- Recipes: open Estate (Blood Basin, Blood Press), Gear Templates (smithing), Building (Coffin, Stained Glass), Alchemy pages. Slots show the right items, hover shows the tooltips, tag ingredients cycle, furnace and stonecutter recipes show their station name. A recipe you delete from a datapack shows "Recipe not available".
- Entities and items: Bosses pages show a rotating model for each boss (the Seraph and Nyx fly); the bestiary pages show each creature; leave the page and check that FPS returns. Item blocks show a bobbing icon with a tooltip.
- Checklist: on a fresh character the Welcome and Progress pages highlight "Use the Atlas"; bind a pact, swear an oath, do a rite, a trial, an elder challenge and see each box tick after reopening the Guide (the data are sent when the screen opens).
- Gating: with a Blood Level 1 character open Vharn, Nyx, the Seraph and a Gehena creature: they must show their title and "This page unlocks at Blood Level N", with no spoilers; then raise the level and recheck.
- Languages: switch to Portuguese: every page title, chapter and interface word is Portuguese and no key (`noctis.guide...`) shows. Switch to French: the interface and chapter titles are French and the body text is English (by design).
- Pictures: pages with a picture show it with its caption; the 12 pages listed in `docs/GUIDE_SHOTS.md` show the framed placeholder card.
- Performance: open the longest pages (Bloodline pages, Gehena Biomes, Structures) and scroll fast: no hitch while scrolling, no allocation per frame, opening the book does not stall the client (pages are parsed on first use). Leave the book open for a minute with an entity page visible: FPS must stay close to the normal in-game value.
- Multiplayer: client and server must run the same JAR; open the Guide on a dedicated server and check that the checklist and the gates follow your server-side progress.

Remaining risks: the layout was written without a capture; text wrapping of the long tables at GUI scale 4, the entity camera of large creatures, and the scrollbar hit test are the likeliest first bugs.

### The Limiar, round 3 hand checks (16/12/2026)

Observed in a client (sheets in `docs/gallery/limiar-*-ingame-0.3.png`): fog readable at 64 blocks in every biome, no sun square, the six structures sit on the terrain, the five spirits and the vanilla lineup. Still to check by hand: walk the shallows and look for sand islands; look for glass veins in a cliff face; stand at a Vigil Chapel altar with a redstone block over crying obsidian and at a Moon Circle altar with amethyst over lodestone and confirm the Seals; fight a Mirror Double, a Mist Weaver and a Lantern Moth at dusk (the moth wings looked grey in daylight, check them in the real twilight); check the loam pedestal under the shrine and the circle on a slope; confirm the old `capela` and `circulo` no longer appear anywhere in the Limiar; open the Hall (the biome effects are now inline in `hall.py`, not re-run, so only a regeneration would show a difference). GameTest: `LimiarGenTest` passes (biome shares 5% to 26%); at the time of writing `noctis:pactos` failed only in `GuideTest` ("search index has text to find"), which belongs to the Guide work and runs last in `PactTest.run`.

## The Limiar (17/12/2026)

Implemented and tested: `LimiarGenTest` (inside `noctis:pactos`) samples the real biome source below the real surface over 6000 x 6000 blocks (each of the 8 surface biomes at least 1%, none above 30%, Gloam Caverns at depth), asserts that no spawn list holds a non-Noctis mob and each biome has 3 or more kinds, that every Limiar block, item and spawn egg exists, that gloamstone, sod, ghostwood planks and leaves carry the right tags, that stairs, slabs, walls, doors, trapdoors, planks, mirror glass, smelting and stonecutting recipes work, and that no structure outside the Limiar sets can start in a Limiar biome. `python tools/limiar_census.py` repeats the checks from the JSON. To see in game (create a new Limiar; old chunks keep their old terrain):

- Travel with the Threshold Mirror. The sky is a permanent blue-violet dusk with stars and one large pale moon with a thin silver ring; no blood moon, no red.
- Walk 2000 blocks: only the eight biomes of docs/LIMIAR.md, grass and dirt are Twilight Sod and Gloam Loam, stone is Gloamstone. Any vanilla grass, dirt, stone or sand on the surface is a bug.
- Wait through a night: no zombie, skeleton, spider, creeper, animal or villager. Spirits only. Check each of the five new ones: the Mirror Double repeats your last art, the Ferryman drags you into water, the Mist Weaver blinds, Lantern Moths swarm, the Silver Stag flees and soothes (do not kill it).
- Find a chapel or circle (Seals), a ferry landing, a mirror shrine and a wraith ruin: each has a chest and a spawner. Walk 1000 blocks: you should meet very few sites and no city.
- Plant a ghostwood sapling on sod and wait: a real tree grows. Craft stairs, slabs, a wall and a door from gloamstone and ghostwood; craft mirror glass.
- Look at every new block at 1x in light and dark; report any texture dirtier than its vanilla counterpart.
- Find the Sovereign dais and summon at Blood Level 28 (unchanged contract).

### The Limiar, per-biome check (16/12/2026)

Observed in a client (sheets in docs/gallery): the nine biomes read as different places. To see in game still: the sand islands of the Mirror Shallows, glass veins in a cliff face, the gates of the Shrine Downs from the ground, willows and fallen logs in the marsh, lanterns on stalks in the fen, the five spirits in their habitats, and the new turfs when broken (they drop Gloam Loam, silk touch keeps them).

## Gehena generation (16/12/2026)

Implemented and tested: `GehenaGenTest` (inside `noctis:pactos`) samples the real biome source below the real surface over 6000 x 6000 blocks and asserts that each of the 11 surface biomes covers at least 1% and none more than 30%, that the four cave biomes exist at depth, that no Gehena spawn list holds a non-Noctis mob and each has 3 or more kinds, that every `Purity` block exists, and that the structure-set exclusions are in range, name real sets and form no cycle. `python tools/gehena_census.py` repeats the checks from the JSON. To see in game (create a new Gehena world; old chunks keep their old terrain):

- Fly 3000 blocks in any direction (spectator or elytra): about eleven different surface biomes, cold ones (glacier, ivory wastes, mirror lakes) together, the blood sea with its own coast, hot ones (salt, dunes, ember fen, spires) together. No band of one colour much wider than 2000 blocks.
- Dig and look at the ground in every biome: only Gehena blocks (sod, loam, sand, gravel, mud, stone of the biome kit, abyssal slate deep down, rime snow and sorrow ice in the cold). Any dirt, grass, sand or stone of the Overworld, also beside or under a structure, is a bug; note the biome and the position. Walls, bricks and furniture of structures may still be vanilla material (known).
- Water is blood, lava is hellfire everywhere, including in structure fountains and springs.
- Wait at night in several biomes: no zombie, skeleton, spider, creeper, enderman, bat, animal or squid at all. Each biome shows its own fiends (see the list in docs/GEHENA.md section "Census"). Overworld-roster fiends (feral vampire, ghoul, plague zombie, grave knight and so on) in Gehena are much tougher than in the Overworld: check health in the debug screen or with a spawn egg.
- Sea and lakes: blood leeches, drowned sailors, gore mantas and glass herons should appear in blood or on the shore, not inland.
- Structures: fly between two cities: dynasties, monasteries, warrens, gates and cathedrals never touch each other, there are at least 12 chunks between any two structures and 14 chunks around a city; a faction's settlements are visibly separate territories. `/noctis world settlements` should list them well apart.
- `Config` rarity multiplier: set a small and a large value, regenerate: spacing follows, no crash.

## World brain (16/12/2026)

Implemented and checked by `WorldBrainTest` inside the `pactos` GameTest (4146 assertions: tables and cadence offsets, relation seeding, influence growth and decay, ownership flip history, standing and grudge ladder, bounds, codec round trip through compressed NBT, discovery queue, cost, the real server brain, the `/noctis world` commands through the dispatcher). Not observed in game. To check on a world with the mod, as an operator:

- Walk into a town, castle or camp of any faction, wait about ten seconds and run `/noctis world settlements`: the structure appears with its faction, tier and distance. Fly 300 blocks to another structure and repeat. Stay away from dungeons: they must not appear.
- `/noctis world status`: nine factions with strength and site counts, a relations line, the cost line (the average must read a few thousandths of a millisecond).
- `/noctis world regions` beside a settlement: the cell under `@` shows its faction letter after a few minutes (claims need 3 influence cycles of 100 ticks); neighbouring cells show `+` or a letter; a cell between two rival towns shows a lowercase letter. Run it again after an hour in the middle of nowhere: far cells show `.`.
- `/noctis world events`: settlements found, flips, relation crossings. A first entry appears for every settlement found.
- `/noctis world grudge dawn 60`, then `/noctis world standing <you>`: Dawn shows grudge 60, rung 4 (Bounty), with a cause. Set 0 to clear. Wait 10 minutes: the value stays (cooling starts after 12000 quiet ticks, then one point per minute).
- Save and quit, reload the world: `status`, `settlements`, `regions` and `standing` show the same numbers. Look for any "noctis:world" error in the log.
- `/noctis world reset`: counts drop to zero, then the settlements around loaded chunks return within seconds; standing is cleared.
- Set `worldBrain=false` in the common config, restart: nothing is discovered or ticked; the commands still answer. Set it back.
- Run the commands as a non-operator: refused. Switch the language to Brazilian Portuguese and read the readout: no raw key, no `%s`, the map legend fits the chat width.
- Multiplayer: two players in different dimensions run `regions`; each sees the map of its own dimension.

## NPC brain and grudge ladder (16/12/2026)

Implemented and checked by `NpcBrainTest` inside the `pactos` GameTest (1029 assertions: tables, schedule edges per pact and moon, utility choice and hysteresis, alarm travel, range, fade and pack calls, memory and its codec, homes and posts on spawn, doors, persistence through `saveWithoutId`/`load`, crimes and their grudge and esteem deltas, guards, rung thresholds and notices, prices and refusals, rumours, bounty hunters and their conditions, the three pact flavours, `/noctis world npcs|alarm|calm|standing`, and the cost with 200 residents and 20 guards: 0.03 ms per tick, budget 0.4). Observed in the game: nothing yet. Hand checks in a new world with the client (use `/time set` and `/noctis world grudge <faction> <value>`):

- Walk into a town of each pact in daylight and run `/noctis world npcs`: residents and guards are counted, "Doing" shows most of them working. Watch one resident for two minutes: they stay near their stall, forge or desk and do not wander across the town.
- `/time set 13000` (dusk): Order residents gather at the square, then two shifts of watch at their posts and the rest go home; wolves gather at the den; vampire servants go home late and the nobles come out. `/time set 1000`: vampire nobles are indoors and lying in a coffin or bed; talking to one says "Return at dusk. The house sleeps." and no trade opens. At night the same noble trades.
- Full moon (the 8th night after `/time set 0`; the moon phase is the world's day count modulo 8, 0 is full): Order civilians stay indoors with the doors shut, wolves hold a moot at the den, no vampire is affected.
- Hit a resident once: the victim cries out, the settlement rings (a bell for the Order, a howl for a pack, a whisper and a puff of smoke for a house) and one line appears; residents within 40 blocks run indoors and shut doors; guards march to the spot. `/noctis world standing <you>` shows ASSAULT with a witness count and grudge 3 (1 if nobody looked). Hitting again within 30 seconds adds nothing.
- Wait 20 seconds after the bell: unease first, then everybody goes back to work. `/noctis world calm` stands the alarms down at once; `/noctis world alarm monster` rings the one under you.
- Wolf howl: from a pack settlement ring an alarm and wait near a second pack settlement within 192 blocks (its guards turn out, its civilians only look uneasy). The Order's bell does not call anybody else.
- Stand a few seconds in a wolf town as a vampire or hunter in plain view: a howl warns you off once; stay and the grudge climbs by 2 every 15 seconds while a packmate sees you. A werewolf player or a friend of the pack is left alone.
- Feed on a villager or a Denizen with others in sight, and change into a bat or wolf in front of an Order town: the Order grudge rises (10 and 5), vampire houses 6 and the pact elders message, packs 5. In the dark, with nobody looking, nothing happens.
- Open a chest inside a settlement with a resident watching and take something: theft, grudge 4; at esteem 50 or more nothing happens. Take it in the wilds: nothing.
- Kill a resident in front of a witness: murder, grudge 12, esteem -10, and the enemies of that faction gain esteem. Kill a guard: grudge 8. Check that bounty hunters from the faction count for nothing.
- Raise a grudge with `/noctis world grudge dawn 12`, then 25, 40, 55, 70: each step is announced once, in the voice of the pact, and at 40 a Writ arrives in the inventory (Sealed Letter for a house, Moot Summons for a pack), at 55 a Wanted Notice with the reward in silver. Read the lore: causes and the price of peace. Lower the value: a relief line.
- Rung effects with the Order: 12 prices up about a quarter and nobles will not give contracts (crouch to see their stall); 25 guards challenge within nine blocks once per half minute; 40 guards in the town strike you; 55 hunters appear at night or day, in pairs; the merchants refuse everything from 40.
- Hunters: with a house at 55 or more at night a single illusioner assassin appears within 25 blocks; with a pack, two or three wolves; they disappear after about seven minutes if you hide. They never appear in creative, on peaceful or in the first minute after joining.
- Friendly NPCs: at esteem 25 or more (`/noctis world standing` shows it) the resident tells you a rumour once per minute; prices fall by 5 percent at esteem 25, 10 at 50 and 15 at 75.
- Hold a bat or wolf form near Order civilians: they flee from you; near vampires, nothing; near a pack they are uneasy but trade.
- Save and quit, reload: residents keep their home and what they remember (a resident you hit still says "You. I remember what you did."). Check the log for "noctis" errors. The grudge notices do not repeat after a reload.
- Performance: a village of 30 residents beside you with F3: no tick spike at dusk when everybody paths at once; `/noctis world npcs` shows the cost line under 0.1 ms. Walk away 100 blocks: the cost line stops growing (residents far from every player are only a record).
- Multiplayer: two players with different grudges to the same faction: each sees his own refusals and prices; one alarm is heard by both.
- Switch the language to Brazilian Portuguese and read the notices, the Writ and the dialogue lines: no raw key, no `%s`.
- Set `worldBrain=false` in the common config and restart: residents stop following the schedule, no event touches the grudge, and nothing breaks.

## Raids and peace (17/12/2026)

Implemented and checked by `RaidTest` inside the `pactos` GameTest (gates, phases and timing for three pacts, cooldown, scouts, route, composition, resolution, peace routes, commands, switch, save and load, caps and cleanup, cost). Observed in the game: nothing yet. Hand checks in a new world (operator, survival, `/difficulty normal`). The natural planner needs Blood Level 18; the operator route `/noctis world raids plan <faction>` skips the level, the rung and the cooldown.

- Provoke: `/noctis world raids plan dawn` (or `vesper`, `frostfang`; factions are listed by `/noctis world status`). A line announces the plan with the times. `/noctis world raids list` shows phase, strength, intel and the waves. `advance` moves to the next phase at once, `abort` calls it off and removes every body, `report` reads the last report, `cost` prints the cost per tick.
- Natural trigger: `/noctis world grudge dawn 80`, have Blood Level 18 or more, wait on the ground of a loaded settlement of the faction within 800 blocks; at Blood Level 10 to 17 you only get a warning banner once a day. The first raid never starts in the first minute of a session.
- Scouts: after `plan`, look for one to three figures watching your home. Kill one: the assault slips a quarter of a day. Hit one down to a quarter of its health: it kneels; right-click it: the plan is told and the delay is more than a day.
- Warning: advance to WARNING and read the chat and action-bar lines of the pact, hear the distant sound (heartbeat and bats, a howl, a bell and a horn), find the banner at about 46 blocks.
- March: advance to MARCH and wait; the column appears on the road within 112 blocks and can be fought away from the home. Kill most of it: "Turned back".
- March, loaded edge (inferred from the GameTest fix, not observed in a client): with a low simulation distance, stand so that the road crosses the edge of the loaded chunks; the column must not vanish or turn back, and walking away until its chunks unload must leave the raid in MARCH (`raids list`), not "Turned back".
- Waves: advance to WAVES (houses: at dusk, wolves: at nightfall, the Order: at first light; use `/time set`). Check the roles: shield wall, archers, flankers, saboteurs, casters, rams, healers; commander in wave 1 and champion in wave 3 (name above the head). Build a wall, a moat, a tower or a trap before the scouts have seen it and compare the mix.
- Per pact: a guest called Wayfarer asks for shelter days before a House raid and opens your doors at the assault; wolves howl, the alpha calls two runners and the full moon makes them stronger; the Order lays cobweb nets and snares on the approach and its priests heal.
- Resolution: win and read the report (grudge, garrison, gem). Stand away from the home and let it fall: fires burn (at most 8), up to three stacks vanish from a chest, a villager is held at the outpost, the faction may claim the ground; right-click the glowing villager at the outpost to free it.
- Away: plan a raid, walk 300 blocks away, advance: nothing spawns; on return, a report line says the raid was settled while you were gone.
- Peace: `/noctis world grudge dawn 60`, then `/noctis world raids emissary dawn` next to a settlement; right-click the Emissary. Try `/noctis peace tribute dawn` (price in the pact's goods, -20 grudge), `atone` (read the task, do it), `truce` (three days; hit a guard and see the 25 point penalty and the broken truce), `duel` (8 emeralds; stay inside the ring; win for -45). `/noctis world standing <you>` shows the values.
- Switch: set `raids=false` in the common config and restart: no planning, live raids are called off, the commands still answer.
- Save and quit in the middle of the WARNING and again in the MARCH: the raid resumes with the same phase and strength, no body is left over, no "noctis_raids" error in the log.
- Multiplayer: two players with grudges at the same faction get separate raids; a player far away reads the report on login.
- Switch to Brazilian Portuguese and read the warnings, the report and the emissary; the guide pages "Raids on Your Home", "Scouts, Warning, March and Waves", "How Each Pact Raids" and "Tribute, Atonement, Truce and Duel".

## Progression pass (16/12/2026)

Implemented and checked by script: `python tools/progression_audit.py --check` (no unreachable item), `python tools/pacing_sim.py --check` (pacing rules), `ProgressionTest` inside the `pactos` GameTest. Observed: none in the game. Still to try in the game (inferred from the model):

- A level 5 vampire puts on an Ascendant Vesper chestplate (from a creative give): it slides back to the inventory with "needs Blood Level 18". The tooltip of every tier above Initiate shows "Wear or wield at Blood Level N". Weapons of a locked tier deal no damage and say why.
- Right-click a faction merchant, smith and noble at Blood Level 20 with standing 75: no Gehenite ingot (55), primordial core or Eternal blade (70), Elder Heart (28) on the shelf; at the right level the wares appear without closing the screen twice.
- Kill the same Trial twice: the first kill takes a bit under one level at level 8, the second a sliver. Kill zombies from a spawner and from a vanilla farm at 20 kills a minute: the experience falls off.
- Fight each Trial, elder, Vharn, Nyx and the Seraph with the gear of their level: the fight lasts 30 to 90 seconds and no single blow takes more than 40 percent of health. Compare with the table in PROGRESSION.md.
- Fight a Threshold Sovereign and a king in full armour: the slam hurts (magic damage), health and dodging decide.
- Stripped logs: use an axe on each of the seven Noctis logs (bonewood, cinderwood, dunecypress, frostpine, glasswillow, mournwood, thornwood): the log strips, keeping its axis.
- Elder challenge at Blood Level 18 with two minerals, a Bloodrose Petal and ichor on the altar.
- Rite of the Red Moon twice in one night: the second is refused.
- Pacing feel: level 8 about ten to fifteen minutes into play, level 18 about an hour. Check against the table; adjust `Web.need` if the first hour drags.

## Brazilian Portuguese pass (16/12/2026)

Implemented and checked by tools (`python tools/i18n_check.py`, `python tools/i18n.py --check`): every key of `pt_br.json` is translated, formats and `§` codes match English, no mojibake. Not observed in game. To check, with Options > Language > Portugues (Brasil):

- Grimoire (K): tabs, buttons and footer fit; no raw key (`noctis.t...`) and no `%s` visible. Blood Web (J): node tooltips, the hint line (`Arraste ...`), Blood Level in the HUD. Art Library (L): art names and descriptions, quick-cast bar.
- Codex chapters and an entry with a recipe; Hall of Oaths and the oath screen; an Estate altar, Bounty Board, Runeforge, Alchemist's Bench.
- Tooltips: an armour piece (`Botas Nightblade (Iniciado)`), a weapon, a ring, a Blood Vial, a spawn egg (`Ovo Gerador de ...`), a smithing template.
- Advancements screen (titles and descriptions, no truncation); death messages (`death.attack.noctis.impaled`); sound subtitles with Options > Accessibility > Show Subtitles (creature, boss, skill).
- A boss encounter: boss bar, warning lines (`Nome • instrução`), subtitles; the HUD with Blood and Fury; chat messages with arguments (a clan name or a number must sit in the right place).
- Watch for overflow in: narrow tabs, node tooltips, the long block names in the creative inventory, `Armadura do Guardião`, mastery rank labels, and `Costs +50%%%%` (check how many `%` show).
- Seven other languages: only 152 new keys each; open the Bjornheim Hold oath screen, a Bjornheim block and the Direwolf/Nightwing forms in one of them.

## Structure interiors outside the towns (16/12/2026)

Implemented and audited by `tools/audit_structures.py`; observed only in plan and isometric renders. Use the dev run, not a personal save. `/locate` the structure or enter through its jigsaw start.

1. black_cathedral nave: eight rows of pews face the altar, carpet down the aisle, candelabra at the altar; the floor is lit without torches in the hand.
2. black_cathedral side rooms (sacristy, scriptoria, chapels, ossuary): each has a chest against a wall that opens, with loot, and a purpose that matches its furniture.
3. black_cathedral crossing tomb and spawners: each spawner stands on a 3x3 plinth with candles and nothing in the 5x5 around it; mobs spawn and can walk out.
4. crimson_castle vault trap room: open each trapped chest (they must open, the dispenser is beside it), take the loot, check the arrow trap still fires.
5. crimson_castle bailey chapel and barracks: pews face the altar, beds along the wall, the barrel opens.
6. sunken_catacombs lower hall, library, chapel: tables and pews leave a walkable aisle; no bookcase stands in front of a window.
7. werewolf_den: no brazier hangs in the air.
8. blood_citadel (Nether), cinder_forge (Nether), void_cathedral (End): a walk from the entrance to the boss antechamber has no pitch-dark stretch and no chest shut under a block.
9. ivory_colossus: the arena is unchanged; the four sealed corner spawners are a known leftover.
10. Any chest in a dungeon: its loot table is the dungeon's (`dungeons/<id>_common|rich|vault`); none is empty.
11. A single structure (ivory_keep, thorn_court, seraph_gate): lantern posts stand against walls, none in a doorway or on a stair.
12. Hall of Oaths and the towns: unchanged (this pass did not rewrite them).

Second batch (authored rooms):

13. crimson_castle keep: climb the stairs from the boss hall: balcony ring with a balustrade (no fall except by choice), audience hall with the throne on a dais, war room with map table, library behind its door, bedchamber, private chapel, treasury (chests open, plinths with gold), armoury; every doorway and the top of every stair is free.
14. crimson_castle bailey: east building armoury and kitchen below, barracks above, stair arrival free; chapel pews face the altar.
15. cinder_forge: walk the four ground halls (foundry hearths and anvils, quench troughs, smithy, ore store) and the upper rooms; chests only in smithy, ore store, barracks, office and treasury.
16. ivory_colossus: the four corner spawners now have a lit 3x3x3 pocket; the arena fight is unchanged.
17. Any iron door in a dungeon swings freely (no bone piles or furniture in front).

Third batch (rooms for ten more dungeons, antechambers, singles' chests), all to check in game:

18. blood_citadel, bone_basilica, void_cathedral: walk nave, transepts and side rooms: pews face the altar, chests only in sacristies, side chapels, scriptoria and the treasury; the north nave of void_cathedral is the antechamber (runner, statues, braziers, a sealed-gate relief with crying obsidian, a lore lectern) before the boss door.
19. glacial_catacombs, witchfinder_spire, plague_asylum: the antechamber before the arena door (sealed-gate relief, braziers, lore lectern, sarcophagi or mortuary slabs); asylum wards (beds in rows, curtains), surgery and watch room: no furniture blocks the central spine or a door.
20. werewolf_den: five caverns (midden fire ring, whelping den, larder, moon pool shrine, hoard with four chests): each reads as a place, the burrow tunnels stay open, the hoard chests are against the dais or the wall.
21. gallows_fort: watch room, forge, barracks, prison block with cells, torture chamber; the yard stays open.
22. sunken_catacombs: hall with pews, crypt hall (sarcophagus bays), ossuary hall, prison block (cells, chained prisoner), torture chamber, three ritual chambers (rune ring, altar, candelabra ring), the antechamber at the arena tunnel.
23. drowned_abbey: roofless nave with rotted pews facing the chancel, altar group, cloister bays with statues and benches; the flooded reliquary has its offering chest in a three-sided niche on the island.
24. astral_observatory: climb all four island stairs: each flight reaches the upper floor (the cornice and the floor border no longer cover the stairwell).
25. Singles: no chest is shut in rock or stands in an open floor (sunken_cathedral chests now sit in carved niches); the door of dawn_chapel (21,11,42) and the manor door (24,21,8) open freely.
26. bone_colosseum: the hypogeum under the sand has beast pens (hay, trough, bone piles, a keeper's end with barrels), gladiator barracks and the ready-room antechamber (weapon racks, dummies) before the arena; the stands carry spectator boxes (carpeted platform, parapet, two stair seats facing the arena, a chest behind) instead of loose chests.
27. silver_mine: the four stopes read as tool store, ore face, rest stope (beds, table, lantern, no spawner) and collapse (rubble, pay chest behind the fall); the surface smelter shed and the foreman's office (desk, map table, scroll racks) are walkable; minecart chests sit in the galleries.
28. basalt_prison: the seven storeys of the ring have iron doors in the bars (opening inward), guard barracks with a mess barrel, cell blocks (cot, chained prisoner, every third cell broken open with a spawner on hay), interrogation racks, wardens' offices and death row; every storey is lit.
29. astral_observatory: lens hall with grindstones, glass and cartography tables on the diagonals; the north-west island's second floor is an orrery room (gold sun, hung planets, ring of lecterns); the other islands' libraries are star libraries (map tables, scroll racks).
30. end_ossuary: crypt nave, ossuary, library, ritual chamber under the cells, and the new antechamber (runner, statues, braziers, urn rows) between the descent and the orrery arena; the vault chest at (101,15,61) can be opened.
31. flesh_labyrinth: vein corridors carry a sinew strip along the way to the heart (follow it inward); dead ends are nests (bone eggs, brood spawner on a base), organ chambers (flesh lump round a vein crystal heart), larders (hooks, cauldron) and throat traps; the four gates of the heart chamber are throats with teeth in the floor and roof.
32. ivory_colossus: each of the four corner spawners stands on a plinth in a 7x7 bone-warden chamber carved into the base tier, with ossuary niches and a passage out to the plinth's face; the stair inside the statue starts from a landing (no step in mid-air).
33. bjorn_longship: the spawner sits in the hold, not in the gunwale; gunwarden_watchtower: the chest stands against the wall of the first upper room. black_cathedral: the bishop's throne behind the altar is part of the sanctuary (an audit false positive, now a recorded room).
34. Singles with furnished bare rooms (`single_rooms.py`): vharn_citadel corner towers (three storeys each), ivory_keep upper floors, thorn_court, vesper_city upper floors, fang_hold, nyx_sanctum, dawn_chapel crypt, void_observatory, scarlet_belfry, vesper_blood_shrine: the pieces face the room, nothing blocks a door or a stair.
35. Antechambers of witchfinder_spire (gibbet cages and skull candles) and blood_citadel (blood basins and braziers), werewolf_den caverns (moon banners, howl-stone, brazier, pelt rack, wolf-head pike), secret rooms (drag marks in the floor and two skull candles lead to the cracked false wall).
36. Signs: in a puzzle room (sunken_catacombs 'h_crypt' and 'd_torture', plague_asylum, crimson_castle), a trap gauntlet, a collapsed gallery, a flooded cistern and a secret room, the wall sign is present and its four lines read as written (they are plain-string text components in the block entity; if they show empty, the exporter's sign format needs a change).
37. Puzzle: only the alcove whose lintel has the gold block holds the reward; the sign says so in riddle form. Trap: the pressure plates sit on cracked stone bricks, a skeleton lies before the lava rift, the one-block ledge crosses the spikes.
38. Flooded: dive to the 3x3 basin (four deep) and open the waterlogged chest at its east wall; the air above the water lets you breathe; drowned spawners stay on their pedestals.
39. cinder_forge: the south-west upper hall is a prison block (cells, chained prisoner, barrel); lilin_spire: climb the spiral and check the study (y 11), alchemy (y 21) and enchanting (y 31) landings, the chest on the first landing is reachable.
40. cinder_palace: enter from the south forecourt through the stair gallery into the feast hall; the corridor joins the kitchen, foundry gallery, armoury and barracks (doors 3 wide, no blocked door); the throne hall has the dais and the chest behind it; every hall is lit (light 8 or more where you walk).
41. blood_cathedral towers: the west tower at the north-west corner (x11-17, z5-11) has three floors reached by stairs (7 steps each, no head bumps), a door at its foot and rooms on every floor; the south-east tower has two floors but no door found: check whether it can be entered at all.
42. `python tools/castle_dress.py blood_cathedral` and `cinder_palace` print no new changes on a second run (the pass is idempotent).
43. seraph_gate: walk through the passage (portcullis raised, chains and drum above) and up the west tower; every storey has a room and a flight, the bridge rooms open off the passage at z78 (barracks, winch room with two levers, barracks), the chapel above has altar, candelabra, pews, rose window; the covered walk at the top reaches both towers.
44. seraph_gate apse: the two chests behind the throne in the north apse open (they used to be inside the wall).
45. ember_bastion: enter at the south gate; the four towers (forge, armoury, vault, watch) have a door to the court and a door to the wall walk at level 7; the iron door of the vault tower opens; the keep hall has the dais, the throne and a stair to the gallery with four chambers; the smithy forge pit (magma at the bottom) is surrounded by bars and not a lava hazard on the way.
46. penitent_monastery: from the south gate you can reach the cloister through the south range passage, each of the 16 cells through its door from the cloister walk, the chapter house, refectory, kitchen, infirmary, abbot's lodging, ossuary and the church by the west door; no lamp post stands in a doorway; the bell tower stair reaches the belfry and the bell rings (right-click).
47. penitent_monastery chests: sacristy (church), library archive, abbot's strongbox, ossuary relic chest each open and hold loot from `noctis:chests/penitent_monastery`.
48. vesper_manor: climb the hall stair to the first floor (no head bump at the hole, rails round it); the three cut doors open into rooms; check that nothing stands on the stair.
49. blood_cathedral: enter through the aisle doors at the middle of the long walls; each of the four towers is entered by its outer door and climbed to the top (bell loft at the north towers, the bell is under the roof deck).
50. cinder_palace: from the south ramp climb to the throne hall (doorway in the podium front wall, rails round the floor opening); the barracks and foundry spawners are on a 3 x 3 plinth, spawn ash revenants and cinder imps and are not walled in.
51. `python tools/castle_dress.py penitent_monastery`, `vesper_manor`, `blood_cathedral`, `cinder_palace` print no new door cuts and no new flights on a second run.
52. Multiplayer or a world seed: generate each rebuilt structure (use `/place structure noctis:<id>`) and check it sits level (ember_bastion and seraph_gate are 41 and 96 wide; monastery 74).
53. blood_cathedral (Round 8, start_height is now -11 in `worldgen/structure/blood_cathedral.json`): `/place structure noctis:blood_cathedral` in a flat and in a hilly world. The nave floor is at ground level, the north facade has a pointed portal with raised portcullis bars and a rose window over the choir loft, and the template does not float or sink (the crypt below goes 10 blocks under the surface).
54. blood_cathedral crypt: from the south end of the nave take the stair shaft in the west aisle down eight steps (hanging lanterns at three heights); the ossuary (niches), the sarcophagus hall with its long runner, the bone chapel with the grave knight spawner on its plinth and the reliquary vault. The vault door is iron: the hidden lever is in the wall at the end of the hall beside the skull candles. Two chests in the vault use `noctis:chests/vesper_crypt`; the barrel in the ossuary uses `noctis:blood_cathedral`.
55. blood_cathedral choir loft: climb a tower stair, door at the loft level, the organ pipes (bank of four heights) and the console are on the loft; the balustrade is a fence and nothing clips the pipes.
56. vesper_manor: servants' wing (kitchen, pantry with chest, dormitory) reached by the covered walk from the south door and by the east lawn door; the conservatory (glass roof, fountain, beds, plants) from its east door; the wine cellar in the SE corner of the crypt hall (door at the end of the hall, chest `noctis:chests/vesper_manor`). The NE bedchamber and its attic stair are walkable; the turret interior and the roof floors are still not reachable (known).
57. penitent_monastery drums: each of the four corner drums has a spruce door onto the yard, a ladder through the first floor, and a room above (storeroom with grain loft, bell-rope room with the ringers' rest, penance cell with confessional loft, guard room with lookout). The ladder cell is not blocked and you can step off at the top.
58. bloodmaw_camp: lookouts on the four palisade corners (ladder to the hatch, brazier, banner), cauldrons and smokers at the cook fires, hide racks, and the hidden cache under the warlord's tent: the trapdoor in the tent floor next to the skull and bone block opens onto a ladder down; the tunnel leads to a vault with pelts, barrels and one `bloodmaw_camp` chest.
59. bjorn_longship: the boarding gangway on the landward side climbs over the rail and down into the hull; the centre aisle through the thwarts lets you walk bow to stern; the two drowned sailor spawners stand on a plank plinth with free air around them; the loot chest in the hold is reachable.
60. thornhide_grove: the spiral stair inside the trunk climbs without a break to the canopy platform (the old stair was a scatter of steps); the lectern landing and the cauldron landing are reachable; the platform is open to the crown and no branch blocks the exit.
61. dawn_chapel: the nave has a door (and a bare arch) from the narthex; the stair in the tower leads to the undercroft arena without a drop of two blocks at its foot. Do not change the arena itself.
62. gunwarden_watchtower: the spiral inside the tower runs from the door to the hatch in the roof deck without a ceiling across it at the gallery floors (y16 and y27), and both firing galleries open to the stair.
63. lilin_spire: the spiral ends on the ritual platform through a hatch over its last three cells; ivory_keep: the first steps of the keep stair stand where the throne-hall carpet used to cover them; thorn_court: the great hall has a door and a step at each end of its long axis, plus door cuts to the chancels.
64. `python tools/audit_structures.py` prints `unr%`, `unrFl` (clumps of at least four indoor floor cells that a flood fill from the ground cannot reach), `unrCh` (chests with no reachable neighbour) and `stRev` (stair chains turned the wrong way). `python tools/audit_structures.py <id> --dungeon-reach` adds the indicative dungeon figure. A reversed stair chain climbs the wrong way in game: look for it on the grand stairs and tower flights (every flight must climb toward its tall back).

## Block texture density (16/12/2026)

Implemented and measured by `tools/density.py --report`; observed only in contact sheets beside vanilla (`docs/gallery/block-density-*.png`). The metrics cannot judge how it looks in the world. Check in the client (use the dev run, not a personal save), at normal distance and from 30 blocks:

1. Gehena terrain: walk a slope of pale or charred sod over loam and a beach of bone sand. The grain should be fine and quiet like grass and sand, with no tiling pattern at 8 blocks.
2. A large wall of each of three faction bricks (Dawn, Bjornheim, Vesper): mortar and motifs must still read, bricks should be lit top-left, no moire at distance.
3. A cinderslate or veinrock cave: the glowing seams must still line up with the dark rock (glow overlays are unchanged).
4. Ore veins in stone and in abyssal slate: clusters keep their shape and read as before, host rock reads as stone.
5. A grove of each wood: logs from the side and top (rings), planks, doors and trapdoors next to vanilla oak.
6. A flesh and bone room (flesh_block, sinew, vertebra, skull piles): lumps, no checkerboard.
7. Roofs of two bloodlines from below and from a distance (shingles, butt and top).
8. Crystal and metal blocks (moonsteel, silver, sunstone, ember crystal): still crisp and recognisable.
9. A furnished salon and coffin interior: carpets, linings, pillows, rugs are textured but their patterns survive.
10. Leaves of three trees with fast graphics and fancy graphics: the transparent holes must be unchanged.

Pass 3 (clean masonry, 16/12/2026), replaces the earlier pass-2 spots 11 to 15:

11. A wall of Dawn bricks next to vanilla stone bricks at 1x: it should read as cream limestone with an occasional gold-framed brick, no grid, no tile boundary.
12. Bjornheim bricks: grey granite, one blue rune stone and blue-green weathering per 16 px; check that it is not a pattern from 15 blocks away.
13. Each other faction brick (arcanum, bloodmaw, draugr, frost, gunwarden, lilin, moonhowl, nightblade, strigoi, thornhide, vesper): the accent should read as decoration, not as stripes.
14. Court ashlar walls and pillars: two courses of large blocks; check they still read as the faction's court stone.
15. flesh_block, sinew_block, ember_crystal_block (glow still lines up with the bright facets) and moonsteel_block as 10x10 walls: organic or faceted, no repeated motif; the sinew tendon is the weakest spot.

Pass 4 (16/12/2026), also in the client:

16. Roofs of three factions from the street and from 30 blocks: shingle tiles in offset courses with a sparse accent tile, trims as plank beams; check that the roof still reads as a roof and the accent does not read as a pattern.
17. Cinderwood planks and crypt stone as 10x10 walls next to dark oak planks and stone bricks.
18. Ores in stone and in abyssal slate: are the clusters visible and chunky enough at 1x (silver_ore is the doubtful one)?
19. flesh_block and sinew_block rooms in Gehena's red light; ember_crystal_block with its glow overlay.

Also check `python tools/check.py` and that `python tools/density.py` reports 0 changed on a clean tree. Per-family MAD and the tiled-wall sheets are in [BLOCK_TEXTURES.md](BLOCK_TEXTURES.md).

## Boss signature attacks (16/12/2026)

Covered by the GameTest: every boss kind has a signature attack in each of its three pools; no two bosses share a pool; each signature attack runs to its end against a survivor (every damage, push and effect branch executes) and raises props; run with nobody in range it raises props and hurts nobody. The test accepts a missing rig for the ten new props while the art is in progress, but a present rig must have its texture and glow.

Not provable by the GameTest, check by hand in the client at the altars or lairs (a Peaceful world silences them):
- **Hollow Seraph, Feathers:** seven pale lines fan toward you; feathers drift down along each, ring after ring, nearest first. Step outside the 30 degree fan or between two lines far out. The fall must land as the damage does.
- **Countess Maren, Thorns:** three red spiral arms are drawn on the ground, then thorns erupt outward along them. Standing between arms is safe. A hit makes you wither and heals her (watch her bar).
- **Hrodulf, Frost Run:** a line shows the charge. He dashes through it, then icicles erupt in his wake at different heights. Contact with him hurts and knocks you back; icicles slow you.
- **Grandmaster Aldric, Consecration:** three gold circles around you, a sunblade lands in each after a second. The circles burn for four seconds; a vampire or werewolf should take clearly more and catch fire. Your starting spot is safe.
- **The Gorged One, Tendrils:** a ring and four sigils; four tendrils erupt and the whole disc inside the ring drags you toward him. Running out of the ring in time avoids it.
- **Fenrath, Rend:** a mark appears where you stand, he lunges at it, bites (a fang closes on the mark), pauses, and repeats twice. Each lunge must be dodgeable by moving once.
- **Witchfinder Kael, Pyre:** six stakes on a ring of radius 6. After two seconds the ring line, the stakes and the centre burn. Safe: just inside or outside the ring line, away from the centre.
- **Vharn, Fissure:** a line of embers about 14 blocks long, then geysers burst one after another away from him, launching and igniting. Leave the line sideways.
- **Nyx, Void Rift:** a rift opens near you and pulls everyone within ten blocks inward. It must be escapable by sprinting or dashing, and the final burst (four blocks, heavy) must be avoidable. Check that the pull does not feel like a stun.
- **Jarl Bjarnulf, Axe Hurl:** a mark, a great axe slams in (radius 3, knockback), half a second later a shockwave ring bursts out and can be jumped.
- For all ten: the mark or prop is visible before the hit, the warning line appears in the action bar, and the pools read as different fights (the three werewolf bosses must not play alike). Props need their rigs and textures to appear; until the art exists the attacks show only particles.

## Pact effects: common arts, innate powers, transformations (17/12/2026)

Implemented and covered by the GameTest `noctis:artfx_pact`: all 36 common arts, 15 innate powers and form arrivals and leavings have recipes made only of their pact's props (no two the same), and each is cast or triggered by a simulated player of its pact and raises props within the cap. Seen in game (preview scene `artcommon`, `NOCTIS_PACTS=1,2,3`, sheets `docs/gallery/artfx-common-<pact>.png`): see `docs/ART_FX.md`. Still to check by hand:
- Cast every common art of each pact in a real fight and watch the props near the caster: readable at normal distance, no screen-covering discs (Crimson Nova, Gaze, Alpha Howl, Judgment are the large ones), visible at least 10 ticks, bright at night.
- Traps: Bear Trap and Silver Mine show jaws or a mine for their whole life and snap or burst when triggered; they vanish when expired or when you die. The Sentry crossbow turns toward targets and shoots a bolt.
- Transform into every form (Bat, Mist, Nightwing, Ancient, Wolf, Direwolf, Primal, Warden and the 13 bloodline forms) and back: an arrival burst when it starts, a leaving burst when it ends (timeout, death, toggling). Mist Form leaves its effect when the mist ends.
- Innate powers 1 to 5 of each pact with and without targets; a multiplayer client sees the props (they are synced entities).

## Bloodline art effects (17/12/2026)

Implemented and covered by the GameTest `noctis:artfx`: every prop of `ArtFx.DEFS` has its rig, texture and glow; all 156 arts have a recipe made only of their own bloodline's props and no two arts of a bloodline share a recipe; every art casts at mastery 0 and at Paragon without error and raises props or an ally, never more than the cap; a mastered art raises more props than a novice one; a high-mastery Full Pack leads with an alpha (bigger attribute scale).

Since 17/12/2026 the 143 non-form arts were also seen in game (preview scene `artfx`, sheets `docs/gallery/artfx-ingame-<line>.png`, per-art result in `docs/ART_FX.md`). Previously observed only on contact sheets (`docs/gallery/art-fx-<line>.png`, `art-fx-summons.png`): the silhouettes and textures of the 90 props; their orientation convention (tip toward -z, crescent in the x/up plane) is verified in the software renderer, not in the real one.

To check by hand in the client (cannot be proven by the GameTest; this is the main risk of the pass):
- Props face and travel the way they should: cast Blood Rapier, Thrown Axe, Quickdraw, Poison Kiss, Valkyrie Spear and Moon Fang and watch the projectile prop fly from your hands to the target with its tip forward (not sideways or backwards), pitching with the aim. Flying props that tumble (axes, skulls, casings, flasks) must spin about their middle.
- Slashes (Riposte, Grave Cleave, Rime Claw, Gore, Backstab) must appear in front of you as a crescent that swings and thins, not behind you or edge-on. Check them left and right of the screen (the model space is mirrored).
- Ground discs (Scarlet Ballroom, Coven Circle, Consecrate, Caltrops, Time Glyph, Moonlight Pool) lie flat on the ground at the zone's radius for the whole zone and are still there after the last pulse; check them on a slope and on stairs.
- Orbiting props (Noble Blood roses, Ice Hide plates, Philosopher's Ward tomes, Sigil Ward runes, bat orbits) circle the caster smoothly even while running and turning (the server moves them every tick; look for stutter at high ping), and disappear when the art ends. Wings (Angel's Ward, Seraphic Form) and halos follow your turn.
- Ghost props (Nightblade afterimages, Bjorn ghost bear) and ghost allies (Spirit Wolf, Shadow Clone) are translucent: check them against water, glass and the sky, and in Gehena's red light. Check the glow layer is not left opaque when the body fades.
- Mastery: cast Full Pack at Novice and at Expert (4 or more): the first wolf is bigger and wears a silver ring, the pack is larger; every art grows 4% a level and gains extra props at levels 2 and 4 (Vesper scythe arcs, Frost claws, Bloodmaw claws, Thornhide briars); level 3 and 5 pieces (listed in `docs/ART_FX.md`) appear only when mastered.
- Allies arrive from their own prop (coffin, maw, glyph, grave hand, ice block, paw print, bloom, shadow gate...) and leave in their own puff when the art ends. They stay solid and fight as before.
- Brass Turret (Gunwarden): the turret prop stands for the whole summon and flashes and ejects a casing at each shot; it vanishes with the sentry.
- Performance: cast the 12 arts of one bloodline in a row in a crowd (or with `/noctis` test settings) and look at the frame rate and the entity count: a cast raises 14 props at most and each lives under 3 seconds (zone discs and totems live as long as the art).
- Sounds: arts keep their own `skill.*` sound; some props add a second cue (existing sounds, nothing new was recorded).
- Not done: the common pact arts (Hemorrhage Lance, Maul, Bear Trap and the other 33) keep their old particle effects because they belong to no bloodline; Strigoi has 6 props, not 7.

## Summoned allies and boss props (16/12/2026)

Implemented and covered by the GameTest: every summon art has an ally; allies are bound to the caster, cannot target them and expire; every boss attack runs and raises props; every prop shape has a rig and texture in every palette; props are inert and expire.

To check by hand in the client (not provable by the GameTest):
- Cast Pack Call, Winter Pack, Warband, Deathless Legion, Pine Bear, Angel's Ward, Shadow Clone and Homunculus: each ally looks different, follows you, fights your target and fades when the art ends. Compare their silhouettes at a glance.
- Fight a Trial boss: each telegraph shows a circle on the ground, lances rise out of it and blades fall onto it, and the slam and howl send a ring outward. Check that the circle is visible before the hit lands and that the timing reads fairly.
- Look at the props on a slope and in water, in daylight and in Gehena's red sky.
- Face Dawn, Gunwarden and Arcanum forms: no face should be visible at any stage.

## Mastery, forms and passive energy (16/12/2026)

- **Covered by the GameTest:** the innate form is free after the Oath and sits in the form slot; forms never fit a wheel slot; the form key casts and leaves a form; mastery lengthens the form (240 to 360 ticks at level 1) and makes it endless at the top; mastery improves damage and cost; passive energy trickles in for all three pacts.
- **Still to check in game:** the form slot in the Art Library, the HUD counter, mastery messages, an endless form ended with V, the Web with 5 art slots and the pan limit, the Gehena sky, blood moon, and mist for each pact and for a werewolf in beast form.

## Bjornheim Hold (fifth werewolf line)

- **Implemented, asserted in `PactTest.bloodlines` (not yet compiled or run):** table lengths, five werewolf lines, per-line oath, signature, 12 arts plus the form, every tier of gear, 24+ kit pieces, form rigs, trait rig, gui art, faction, patron, titles, trades, eggs, NPC rigs, Dread kind 9 tables, lair, `lord.9.*` and `npc.norse.*` sounds, bear `formScale` above wolf.
- **Checked by tools:** `check.py` (13 lines x 396 resources), `check_dungeons.py` (21 dungeons), `i18n.py --check`.
- **To test in game:** swear the oath at the new Hall star; wear each tier; swing the greataxe (first and third person) and block with the roundshield; cast all 12 arts and listen to each sound; transform to bear at stages I-III (hitbox, scale, face, step and growl sounds are not wired for `form.bear.*`); salons and the altar; find a steading, the longship wreck and the mead hall, wake Jarl Bjarnulf in the pit and check its hitbox and rewards; meet the five NPC roles and ranks and their trades.
- **Taller werewolves:** wolf forms, young/scarred/packlord/wild werewolves, Hrodulf, Fenrath, Seraph: check hitbox against model, door clearance and boss arenas.
- **Gehena blood:** no water anywhere in new chunks, lakes, springs and streams, bucket in and out, vampire drinking with an empty hand, bottle to Blood Vial, red rain, hellfire beside blood. Old Gehena chunks are not converted.

## Languages

- **Implemented, not played:** all in-game text is translatable (`T.tr`, `TC.s`, structured keys). All eight languages (Brazilian Portuguese, Spanish, French, German, Italian, Russian, Simplified Chinese, Japanese) cover every key in `en_us.json`: UI, HUD, tooltips, chat, Codex prose, art names and descriptions, bloodline texts, brews, advancements, enchantments, key names, items, blocks and the sound subtitles. The non-Portuguese files were written by the assistant, not reviewed by native speakers. Current counts are in [i18n-report.md](i18n-report.md).
- **Checked by tools:** `python tools/i18n.py --check` (every language file parses, no key outside `en_us.json`, `%s`/`%d` and `§` codes match, `noctis.t.*` keys match the Java sources) runs inside `tools/check.py`.
- **To test in game:** Options > Language, pick a language, accept the warning, then open each of: the Grimoire (K) tabs, the Blood Web (J) with a node tooltip, the Art Library (L), the quick-cast bar, the Codex chapters and an entry with a recipe, the Hall of Oaths and its oath screen, a Rune Forge, an Estate altar and Bounty Board, JEI categories if JEI is installed, and a boss encounter for chat lines and boss bars. Change language with the book open: the text must follow after reopening. On a dedicated server the chat lines must appear in each client's own language.
- **Watch for:** text that overflows a box or button (long German, French and Russian strings, and Japanese or Chinese with the narrow font), wrong word order where an argument was inserted, a stray `%s`, and `§` colours that end early. Chinese and Japanese rely on the vanilla font, which has no italics or bold width issues but wraps without spaces.
- **Still English by design:** clan guard nameplates, Sovereign and Gehena king names, thrall names, and the comments in `Config.java`. Coined weapon names (for example Glyphblade, Skullsplitter Greataxe), Codex book names (Codex Sanguinis, Aurorae, Lupinus) and the Latin rune and school names (Vitae, Umbra, Sanguis, Lupus, Sol, Magus) are also kept in every language.

## 0.3.2 verification

- The server suite exercises all three oath choices, rejection of a different pact, departure without a choice, return coordinates, intact altars, return stone, nave roofs and window blocks. It also covers malformed markers, countdown and retreat, vampire shelter and the existing combat, progression and crafting tests.
- `noctis:pactos` assembles 12 starts for each of three town pools. Each start requires 11 pieces. The sampled towns produced 12 distinct sorted building mixes per faction. Repetition remains possible. The pane checks cover four designs, two axes and five arrangements.
- `check_dungeons.py` follows exported socket names, pool edges and depth limits across 20 dungeon graphs with 336 reachable templates. `check_architecture.py` verifies block positions, artwork, alpha ranges and pane arrangements. The content count is 1,187 item definitions, 922 recipes, 66 structure starts, 22 biomes and 420 rigs.
- `hall` runs with JEI and checks the four survival inventory shortcuts for each pact, including a screen return after the oath. The preview directly activates the controls. Manual mouse hit testing at every GUI scale, hardware keypad layouts, multiplayer behaviour and an old production save migration remain pending. The arena scene stages nearby tiles in peaceful mode. It checks appearance separately from boss AI. No claim of a complete survival campaign.

Run `.\gradlew.bat build` and then `.\gradlew.bat runGameTestServer` with a JDK 25. `python tools/check.py` validates every item definition, model, texture, recipe, structure set, biome and rig without starting the game. Client captures use `.\gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=<scene>` with scenes `bosses`, `menus` and `gehena`; screenshots land in `run/screenshots/showcase_*`.

## Polish pass (enchantments, runes, accessories, brews)

**Covered by `PolishTest` (inside `noctis:pactos`, passes):** 19 enchantments, 13 advancements, 6 villager trades and 4 loot tables load; Noctis armour and blades take vanilla Protection, Mending and Sharpness; guns take Quickdraw and Hunter's Mark; exclusive sets (Silver Bane/Sharpness, Hearthfire/Fire Protection, Quickdraw/Quick Charge); Noctis undead are `minecraft:undead`; rune quality encoding; socket, duplicate refusal, foreign clan rune refusal, extract with Ichor, merge Cracked to Plain (free) and Plain to Flawless (Ichor), Radiant cannot merge; Sanguine Anvil offers, Blood Level gate, cost and exclusive closing; accessory gating by Blood Level and pact, ring stat, four piece set bonus, detaching returns the item; afflictions apply and each has a cure; the alchemy ladder.

**Energy from gear (written without running Gradle, so unverified):** `PolishTest` asserts the trickle of a charm, the per-hit energy of a signet, four Eternal Vesper pieces (8.8 per minute, 1.7 per hit), that three pieces make no set, a Radiant Vitae rune (4 per minute, energy per kill) and that no pact gives nothing. Not covered: the strike listener, day and night conditions, the whole-gear ceilings.

**Implemented but not observed:** the Runeforge, Sanguine Anvil and Accessories screens (hit boxes at every GUI scale, long translations), key Y, the worn models over each armour set, the Codex chapter The Craft, JEI notes. Offline capture client scene: `-PnoctisShowcase=craft` (accessories, runeforge, anvil).

**To test in a real world:** librarian and cartographer trades (the map should lead to a dungeon), wandering trader stock, injected loot in vanilla and dungeon chests per dimension, brewing stand recipes with long and strong variants, tipped arrows, advancement toasts, enchanted book loot, anvil and grindstone with Noctis enchantments (grindstone should remove them), enchanting table offers, multiplayer sync of worn accessories to other players, and death and respawn with worn pieces.

## Covered by the GameTest (`noctis:pactos`)

| Area | What is asserted |
|---|---|
| Pacts | Binding, form cost and cooldown, skill points, stage gates (trial for II, Sovereigns for III), Elixir reset |
| Bloodlines | All 12 have a set in every tier and a signature weapon; oaths bind only the matching pact; signature arts spend energy |
| Arts | Every one of the 36 pact arts equips and casts; every one of the 144 bloodline arts casts with no modifier and with each of its three |
| Blood Web | 169 nodes form one connected graph; Blood Level reaches 100; nodes need a connected path; reset refunds |
| Gear | Five tiers × twelve sets registered; sockets 1/1/2/2/3; rune storage and model data |
| Runes, rites, Veil | Rune items resolve; Rite of Vigor applies; Exposure rises in survival only and calms |
| Estate | Basin fills; a redstone pulse presses one measure into Ichor inside the chest under the press |
| Bosses | All nine kinds spawn with their health and tick for six seconds; a trial kill opens stage II |
| Travel | Threshold round trip; Pilgrim Key attunement with Cinder Heart and Void Eye; the key alone no longer opens Gehena; crossing the Crimson Gate raises a return gate |
| Structures | Every template in the list loads with a non-trivial size |

## Seen in a client capture

- Bosses render with their own rigs and play their attack clips (`docs/gallery/bosses-ingame-0.3.png`). Fixed during capture: NeoForge clears render-state data after extraction, so boss render data now lives in fields.
- Gehena generates and the ten surface biomes are reachable (`docs/gallery/gehena-ingame-0.3.png`). First pass, before the unique Gehena blocks.

## Not yet verified in game

- Natural generation of the 25 new structures and their placement heights on slopes, in the Nether and in the End.
- Gehena terrain shape with the unique blocks, trees and caves.
- The Crimson Gate frame detection and opening rite with real blocks (logic is covered, visuals are not).
- Sounds (being synthesised), cape and glow textures, Armory and alchemy art.
- Multiplayer: payload sync of Blood Web, arts and bloodline to other clients.

## Progression and balance pass, to check in game

- **Covered by the GameTest:** the level gates (stage II/III, elders, Gehena kings wait for level 70), the XP windows per dimension, Gehena monster scaling by depth, strictly rising armour defense and toughness per tier, boss health.
- **To play through (not yet observed):**
  1. A new character reaches level 8 in roughly 50 kills and the first Trial feels like a fair wall, not a trivial fight.
  2. Level 18 elders, level 28 Sovereigns, level 40 Vharn, level 50 Nyx and level 55 Gehena each feel like an even match with gear of the matching tier (Initiate, Adept, Ascendant, Exalted, Eternal).
  3. The Overworld stops paying meaningful XP around level 40 without feeling like a hard stop; the Nether and End take over.
  4. Gehena kills give 30 to 45 kills per level at level 55; nothing there is trivial for an Exalted player.
  5. Bosses above 1024 health (Vharn, Nyx, kings, Seraph) take damage at the reduced rate; the bar and the fight length feel right (aim 90 to 180 seconds).
  6. Each milestone prints its chat line once (levels 2, 6, 8, 18, 28, 40, 50, 55, 70, 90).
- Numbers and reasoning: [BALANCE.md](BALANCE.md).

## Second pass, to check in game

- Forms: transform at stages I, II and III for one bloodline of each pact; the vampire bat flies and shrinks, the werewolf stage I walks on four legs; swim, fly, break a block and attack in each form and confirm the matching clip plays.
- Armour: wear each tier of two sets in F5, walk and crouch; the 3D parts follow the limbs and the glowing parts glow in the dark.
- Weapons: hold a scythe, a bow while drawing, a crossbow loaded and a pair of pistols in first and third person.
- Pact screens: open K, J and L, switch with the bar and with Tab, equip an art with 1–5, choose a modifier, and repeat at GUI scale 2, 3 and 4.
- Bosses: kill a Trial and an Elder and confirm gear and rare drops appear.

## Gehena ground pass, to check in game

- Travel to Gehena in a new world and confirm no vanilla terrain block appears (F3 on dirt, sand, snow, stone, deep stone, spires); captures for every biome including the Charnel Fields and The Maw.
- Falling sands over caves, rime snow layers stacking and melting by light, sorrow ice slipperiness, ember magma damage, blood mud sinking, abyssal slate dropping cobbled slate, ores dropping vanilla items with Fortune.
- Wonders: one of each generates without floating or cut-off pieces (ribcage, floating isle, crystal spire, blood fall, colossus tree, lumen cap, ice column, thorn arch, rime spike, flesh pillar, fallen bone).
- Natives and vanilla creatures still spawn on the new ground (foxes, rabbits, wolves, goats, polar bears, frogs).
- The seven Gehena structures after `tools/gehena_palette.py`: stairs and slabs keep their orientation, no water holes in the Sunken Cathedral, vines that lost support.
- Colour grades `grade_charnel_fields` and `grade_flesh_maw` apply.

## Gore pass, to check in game

- Pikes, skeletons, carcass and heads: models face the player on placement, F3 shapes match, no z-fighting where the pole meets the mound, the tall pike collision does not trap players.
- Stakes: walking, jumping or being knocked into them slows and hurts (death message "impaled on a stake"); standing still does not; zombies route around stake fields.
- Pyre: places both halves, breaking either removes both and drops one pyre (not in creative); flint and steel, fire charge and a flaming arrow light it, water, a splash potion and a shovel douse it and the other half follows; food cooks on it; entities in it burn; light 15 at night; smoke rises through the upper half. Same checks for the Bone Campfire and the three braziers (braziers must not accept food).
- Hanging and wall pieces drop when their support is removed. Spilled blood shows four shapes, the pool is translucent and glossy with a shader pack.
- Structures (`/place structure noctis:<id>` in a new world): pikes along the Hunter Village, Vesper City and Fang Hold avenues, lit pyres in the witchfinder square, gibbets and butcher racks stand on the ground, nothing blocks doors, chests or boss arenas.
- Not yet verified: multiplayer sync of the pyre halves and the campfire renderer drawing food on the pyre and bone campfire.

- JEI: with JEI installed, open each Noctis category and press U/R on a blood vial, an Oath and a rune.
- Gehena survival: craft a crafting table, sticks, a furnace and stone tools from Gehena materials only; smelt Gehena sand into glass; place and open every wood door, trapdoor and gate.
- Hellfire: swim in it (burns), scoop it with a bucket, pour it next to water.

- Hall of Oaths: bind each pact in survival, confirm you land in the hall, open each altar, swear, and check you return to the same spot; die and log out inside the hall; try /noctis hall without a pact and with an oath; load an existing world and confirm the `noctis:hall` dimension exists.
- Gehena: walk a new Gehena chunk around a city and confirm no trees, spires or wonders overlap the buildings.
- Dungeons: `/locate structure` each of the twenty giants, walk one per dimension, wake a lair, open a vault and check spawners and traps.

## Presentation checks

- The web test checks the bounding squares of 169 nodes at 201 zoom factors from 0.20 to 2.20 inclusive. It requires a two-unit gap on at least one axis after conservative rounding. Both required GameTests passed on 2026-12-15. The flat client preview reported 749 of 749 Creative entries. The menus preview captures the twelve bloodline books, three codices, Art Library and Blood Web overview, intermediate, default and maximum zoom views. The standard preview places the four landmarks on flat ground and checks Creative tab completeness.
- Manual regression checklist for later sessions — change GUI scale while a book is open, rebind J and L, click the edges of scaled nodes, scroll both pages independently and test a locked art after picking an unlocked one. Verify the restored selection and portal with two real players. Captures alone do not validate these interactions.

## Ores and smithing ladder, to check in game

- [ ] With `Ores.init();` wired: the 32 new blocks and items appear in the creative tab with names and textures; templates show the "Smithing Template / Applies to / Ingredients" tooltip and the slot hints in the smithing table.
- [ ] Natural capture in a new world: silver in every biome; bloodstone in a dark forest, moonsteel on a mountain cliff, sunstone under plains; deepslate twins below y 0. Search caves with `/locate` disabled, compare density with iron and diamond.
- [ ] Nether: cinnabar in netherrack and blackstone; denser in basalt deltas. Gehena: gehenite below y 8 in abyssal slate, iolite in Glacier of Sorrow rimeslate, saltpetre in the Salt of Ashes, house gems in the slate only.
- [ ] Mining: correct tool tier (gehenite needs diamond), silk touch keeps the ore, fortune III multiplies drops, gem ores give experience; smelting and blasting every raw item and ore.
- [ ] Smithing: Initiate → Adept → Ascendant → Exalted → Eternal for one armour piece and one blade of each pact; a rune socketed at Initiate and an enchantment survive every step; the wrong pact mineral is refused.
- [ ] Template sources: a pact template in an Overworld clan chest, ascendant in a bastion treasure chest, exalted in a Gehena chest; boss drops (trial 2 pact, elder 1 ascendant, Vharn 2 ascendant, Nyx 1 exalted, Seraph 2 eternal, Sovereigns 1 ascendant, Gehena kings 2 exalted). Template duplication recipes.
- [ ] Old saves: existing gear, bloodstone/moonsteel/sunstone ore blocks and items keep their ids; Limiar ores still generate.

## Giant dungeons, to check in game

- [ ] The world loads with the five new structure sets; `/locate structure noctis:<id>` finds each of the 20 ids in its dimension (Overworld land biomes, Nether, End highlands and midlands, Gehena biomes listed in `has_structure/<id>`).
- [ ] Every piece assembles: no missing quarters, no jigsaw blocks left, connectors invisible (they turn back into the designed block). Watch the log for jigsaw or template errors.
- [ ] Natural capture on slopes, coast and in old worlds: surface giants sit on `beard_thin` ground; the catacombs, mine, den and glacial catacombs (`terrain_adaptation: none`) are sealed by their rock shell, their surface entrances on the ground, no flooding from aquifers.
- [ ] Spacing: no giant within roughly 300 blocks of another, none inside a town or citadel.
- [ ] Boss lairs: walking into each arena with a pact wakes the boss once (cathedral Kael, castle and citadel Maren, catacombs, asylum and labyrinth the Gorged One, spire, fort and prison Aldric, colosseum Fenrath, den and glacial catacombs Hrodulf, forge Vharn, void cathedral and ossuary Nyx, ivory colossus the Hollow Seraph); the vault and exit beyond each arena are reachable.
- [ ] Spawners spawn in lit rooms (custom light rules) and stop at five nearby mobs; arrow traps fire across their pressure plates; chests and barrels roll the three tiers; chest minecarts in the silver mine keep their loot.
- [ ] With `Crypt.init();` wired: the 18 crypt blocks render inside the dungeons (sarcophagi, maidens, chandeliers, ritual circles), carry names, drop themselves and are mined with the right tool.

## Dungeon interiors and variants, to check in game

- [ ] Two copies of the same dungeon (`/place structure` twice or two seeds) show different room types in some rooms; seams between pieces stay clean (no half rooms, no stray jigsaw blocks).
- [ ] Treasury: opening a trapped chest fires the dispenser above it; the buttons open the double vault door from both sides.
- [ ] The Choosing: each lever opens only its own door; the gold-marked door hides the reward, the others an elite spawner or an arrow volley.
- [ ] Lava grates pour lava through the floor beside the plate and the lava stays in the room; spike pits wound and the ledge is passable.
- [ ] False walls: the cracked block with a blood smear and skull candle breaks into a cache with a vault chest.
- [ ] Trial lairs in guard halls wake (Kael or the Gorged One) and the main boss only wakes once the trial boss is dead.
- [ ] Murals and rose windows glow from behind; sconces, fungi and crystals light rooms evenly; no floating lanterns or chains.
- [ ] Performance in the largest dungeons (catacombs, cathedral, glacial catacombs) with all spawners active.

## Roof rework, to check in game

- Implemented, not yet seen in game: `Rooftop.init();` in `Noctis.java` (before `Decor.init();`). Then place each `<line>_shingle_stairs`, `_eave_stairs` (all four facings, inner and outer corners, upside-down), `_ridge_cap` (north and east), `_ridge_half` (two facing away from each other), `_ridge_end`, `_finial`, `_weathervane`, `_eave_bracket` and `_gutter` in the architecture tab and check selection boxes and breaking.
- Observed in offline renders (`docs/gallery/roofs-0.3.png`): course direction follows the ridge in every facing, crest ornaments straddle the joint of two ridge halves, the eave lip overhangs the wall. Inferred: the 1 px overhang of the curved eave and the brackets do not flicker or cull in game; check from below and at a distance.
- Walk through a Vesper town, the Dawn bastion, Frostfang lodge, the manor, the Arcanum observatory and the Nightblade hideout in a natural world: no roof cell should show air, no vanilla stair should be left inside a roof plane, the crimson, verdigris and snow accents should not read as noise at 20+ blocks.
- Tent stalls (`city_details.py`) with the rebuilt `tent_roof`, `tent_ridge` and `tent_pole`: slope joins the ridge, fringe does not clip into the ground.

## Icon silhouette pass (15/12/2026)

- Implemented and seen in the galleries: sigils (3 bloodlines shown, all 12 checked by contrast sheet), arts contrast lift, books, ingots, dusts, opal, shard, eggs, shield emblems.
- To check in game: the quick-cast plate at GUI scale 2 and 3 for every pact (sigils 20-24 and a few equipped arts), the Web screen sigils, a creative-tab pass of the Creatures tab, the Codex and ingots in a slot beside iron and gold.
- Known weak: Rending Howl and Pounce are still the least readable sigils; many dark arts glyphs (bats, shadow forms) stay dim on purpose. Armour icons: 105 of 144 pieces are more than 6 px heavier than the vanilla maximum (chestplates +30 px, boots +24 px) and tiers differ only by a few trim pixels (`docs/gallery/armor-recheck-0.3.png`); not redrawn in this pass.
- Oath scrolls, medals and certificates, hearts, eyes and the rune tablets were compared and left as they were.

## Item icon pass (16/12/2026), to check in game

Implemented and judged in contact sheets next to vanilla (`docs/gallery/icons-density-*.png`), not seen in the client. Check `python tools/check.py` and that running `blades.py`, `gear_tiers.py` and `trinkets.py` twice leaves `textures/item` unchanged. Ten spots to look at in the inventory and hotbar:

1. Put one blade of each of the twelve lines (any tier) in the hotbar next to an iron sword: is each a sword at 1x, and none bigger than vanilla's in the slot?
2. Tell two lines apart at a glance without reading the tooltip (Vesper estoc against Draugr broadsword, Bloodmaw chopper against Gunwarden cutlass, Lilin ring guard against Nightblade sai).
3. Initiate, Adept, Ascendant, Exalted and Eternal of one line in a row: does the hilt grow (bare, full, gilt cap and gem, burning fuller, winged guard)?
4. The socket overlays: socket a rune into a blade, a helmet, a chestplate, leggings and boots of an older line (Vesper, Dawn, Frost) and of the Hold. The three white and grey marks must sit on solid metal in every tier, not on an opening or in the air (overlays of the twelve older lines were re-placed).
5. Wear a full set next to a vanilla iron and diamond set in the inventory: is the lit side on the left and the shaded side on the right, and does the footprint match (helmet 10 x 9, chestplate 14 x 13, leggings 10 x 12, boots 14 x 10)?
6. Helmets of the twelve lines in a row (tier 1 and tier 4): do the top profiles (bat ears, tall ears with an eye, circlet and halo, skull, wolf ears, crescent, horns, antlers, cross visor, tricorn, pointed hood, mask) read, or are they only noise at 1x? Each tier 4 has its own crest now.
7. The creative tab with the rings: garnet_signet, kings_signet, sanguine_signet, iolite_ring, silver_seal_ring, veil_silver_ring, cinder_opal_band, vermilion_band, howlers_band, plus crimson_cincture and pelt_girdle: each is different from the others at 1x.
8. blaze_sash, gehenite_girdle and bandolier_belt are new drawings (pass 2): is each a belt at 1x and do the three differ at a glance (sash with fringed tails, plate girdle with a violet gem, diagonal strap with shells)?
9. Inventory on the grey slot colour at GUI scale 2, 3 and 4 (scale 4 is where a 16 px icon shows its pixels): any stray single pixels on the new blades?
10. Dark-theme check: the Initiate (dark iron) blades and the Exalted blades (burning fuller) in a dark cave hotbar.
11. Armour pass 2: one bloodline at a time (`docs/gallery/icons-density-armour-<line>.png` shows what to expect), five tiers in a row in the inventory for each piece. Do the five tiers differ in silhouette (small hem and short boots for the Initiate, longer fauld and taller boots up the tiers, a crest on the Eternal)? Are two lines told apart by the chestplate outline alone (frock tails, fur mantle, robe bell, bandolier coat, hooded cloak)?
12. Pass 3, spawn eggs: open the creative tab with the 86 eggs next to a row of vanilla eggs (zombie, pig, villager, witch, wolf, enderman) at GUI scale 2 and 4. Do ours look like the same set (same oval, same outline, a portrait each)? Are the four hounds, the wraiths and the three birds told apart at 1x? Is the boss row (wide oval) readable?
13. Pass 3, weapons: hold each of the five scythes, the sickle, the cleaver, the kukris, the greatsword, the staffs and moonclaw next to an iron axe, sword and hoe: are they bigger than vanilla's mace (99 px)? Is the moonclaw a crescent and not a crown or a bucket?
14. Pass 3, guns: pistol, silver flintlock, ember pistol, pepperbox, double barrel, dragonmouth, blunderbuss, eclipse handcannon in a row: is each a pistol or a shotgun at 1x, and do they differ at a glance (hammer, bands, vents, barrel ends, two barrels, flaming maw, trumpet, violet gem)?
15. Pass 3, crossbows: hunters_crossbow, gehenite_arbalest and repeating_crossbow: pull one: standby, the three pulling stages (string back to the stock, bolt appears), loaded arrow and loaded firework must switch cleanly and look like vanilla's crossbow frames; the socket overlays of the three crossbows must sit on the wood or metal in every frame.
16. Pass 3, gems and codexes: bloodstone, iolite, hemolite and nyx_tear next to diamond, emerald, amethyst shard and lapis; codex_dawn, codex_vesper and codex_frost next to vanilla's book and enchanted book (three silhouettes: angled closed, upright with a strap, open).
17. Pass 3, brooches: bloodrose_clasp, wither_rose_pin, umbral_quartz_clasp, moon_tooth_brooch and sunburst_pin in the curios screen: each a distinct object at 1x (rose on a bar, dark rose on a pin, crystal in a bracket, crescent with a tooth, sun)? Sockets of the weapons: socket a rune into a scythe, a gun and a crossbow and check the white mark sits on the item.
12. Leggings of tiers 3 and 4 read as a short skirt with a slit: acceptable, or should the fauld stop earlier?
13. Boots (polish pass): the pair is joined at the sole and the right boot is the shaded one. Next to a vanilla pair in the slot, do the two boots read as two feet and match vanilla's size?
15. Leggings (polish pass): on tiers 0 to 4 do the legs reach the bottom with a gap between them, with a tabard strip between them only from tier 2, and no face (two dots) on any pair, especially the Vesper Eternal? Helmets of every line: are they as tall as wide (10 x 10)? Thornhide tiers 3 and 4, the Moonhowl cloak, the Arcanum robe and the Lilin gown: clean at 1x?
14. Sword guards of Vesper and Strigoi at tiers 3 and 4: straight symmetric bars now, no curled hooks.

## Salons and unique cities, to check in game

- Implemented, not yet seen in game: add `Salon.init();` after `Decor.init();` and the tab line in `Noctis.java`, then open the architecture tab: 158 new pieces with icons.
- [ ] Lit pieces (street lamps, hearths, fireplaces, forge hearth, crucible, brazier, censer, candle rack, lantern string, rune stone) emit light, toggle with a right click and the unlit model is dark.
- [ ] Tall pieces (bookcases, lamps, clocks, wardrobe, canopy bed, bunk bed, fountains, wells, statues) place two blocks, break as one and drop one item; placing under a ceiling is refused.
- [ ] Rug pieces: centre, edge and corner assemble a 3 x 3 round rug when placed facing as in the gallery; carpets keep their pattern when turned.
- [ ] Seats (benches, kneelers, stools) seat the player; pianos, harpsichord, gramophone, clocks play their sound and particles.
- [ ] Recipes in `recipe/salon/` all craft from mod materials; every piece drops itself with and without silk touch; axe/pickaxe mine them at the right speed.
- [ ] Walk each settlement (`/place structure noctis:<id>` in a natural world): furniture faces the room, nothing blocks a door, stairs or the street, lamps line the roads, the carpets and library walls match the city. Run it twice: the second pass must change nothing (`python tools/city_dressing.py` prints "already dressed").
- Inferred from renders only: the pieces fit 49 x 49 modules in all four rotations (facings were rotated by the structure placer).

## Twin Kukris, armour icons and furniture (Claude, 15/12)

- [ ] Twin Kukris in the main hand, off hand empty: a dagger appears in the left hand in first person and third person, and swings a beat after the first.
- [ ] Every blow lands a second strike for 45% damage; with the off hand full there is only one dagger and one blow.
- [ ] Other players see both daggers on a Nightblade (multiplayer).
- [ ] Armour icons: all 240 sit inside the vanilla footprint in the inventory and the five tiers are told apart at a glance.
- [ ] Every Salon block places, drops itself and crafts; tall pieces break as one block; lit pieces toggle; no "Unable to bake item model" in the log.

## Coffins (Claude, 15/12)

- [ ] As a vampire by day with no hostile near: a click on a lying coffin lies you down in it (lid closes, you are not drawn), the day passes to dusk when everyone sleeping is in one, and you stand up beside it with the dusk message.
- [ ] By night: "The night is for the hunt." A non-vampire: "The lid will not budge." A hostile mob within 8 blocks: "You cannot rest with enemies this close."
- [ ] The standing coffin does the same through its lower half; breaking either half breaks both and drops one item; the lying one drops when the head is broken.
- [ ] After setting a coffin as spawn, dying respawns you beside it; breaking the coffin falls back to the world spawn.
- [ ] Two players in coffins at 100% sleeping percentage skip together; one in a coffin and one awake does not skip, and the coffin sleeper rises when dusk comes.
- [ ] In Gehena a click only sets the respawn point (no sun to skip).
- [ ] All ten coffins craft (pine from planks, bone and black wool; the styled ones upgrade a pine coffin) and the standing and lying ones convert into each other.

## Redress pass and coffin art (pending in game)

- [ ] Every coffin model loads (no missing-model purple): 5 styles x lying foot/head x open/shut, and standing lower/upper x ajar/shut; the open lying lid stands on the east rim, the standing door swings out on the west hinge.
- [ ] The inventory icons of the ten coffins read at 16x16 (offline renders show a lying coffin on the diagonal and a standing coffin).
- [ ] Walk each redressed structure in a natural world with it rotated: bedchambers (Vesper manor, Thorn Court, Cinder palace) have a lying coffin with the foot to the wall and room to stand beside it; crypts (Strigoi crypt, Draugr barrow, blood cathedral, Dawn chapel) have coffin rows and niches; nothing blocks a door, stair or ladder.
- [ ] Libraries, chapels, forges, armouries, prisons, kitchens and lodges hold only what their function needs (see the table in docs/COORDENACAO.md) and no piece floats or stands in a wall.
- [ ] Pieces in rooms with low ceilings (crypts, caravan) do not clip the ceiling.
- [ ] Not covered: the 20 dungeons and the nine settlements' extra rooms were not redressed here.

## Town interiors, furnish engine (pending in game)

Implemented and measured with `tools/audit_interiors.py` and plan images only; nothing below has been seen in the client. Walk each room in a natural world with the structure rotated.

- [ ] Terraced house, one per faction (vesper, thorn, pale, dawn, cinder, penitent in the cities; frostfang and ashen lodges; bjornheim steading): the front door opens onto a free cell; every floor has a real staircase (five steps, rail at the well) or a ladder whose foot is free; you can walk from the door to every bed, table and chest.
- [ ] Beds stand with the head to a wall and a free side; chairs face their table; no chair, table or shelf stands in front of a window or a door; chests open (nothing above them).
- [ ] Hearth: the fireplace is on a wall without a window; its chimney stack continues through the floors above and out of the roof at the same place. The campfire in a hearth does not set the wooden floor alight.
- [ ] Candles on tables and on nightstands are not floating and stay lit; chandeliers hang over the table or the rug and do not touch the stairs.
- [ ] Shop floors (merchant, smith, alchemist, scholar): the counter has a gap at one end, the keeper stands behind it, wares are on the walls, the stock chest holds loot (not empty, not inside a wall).
- [ ] Attic of a terraced house: reachable by the ladder, a chest or a bed in it, nothing inside the roof slope.
- [ ] Manor of each city (vesper manor, thorn manors, pale and cinder manors): feast hall with a long table, entrance hall with the grand staircase and runner, library, lord's chamber with the seat, desk, treasury chests and the lord, bedrooms and a gallery above.
- [ ] Palace (thorn capital, others): a stair hall at the front of each wing, rooms in a row with doorways, no stair inside a corner tower.
- [ ] Cabin (frostfang cabins, ashen and Gehena shanties, farm cabins): table and kitchen run on the ground floor, the loft bed is reachable by the ladder and not over the hatch.
- [ ] Streets: no stack of barrels, crates or sacks and no signpost stands on the carriageway; benches stand on the pavement.
- [ ] Barracks (Dawn bastion, Penitent fortress, Vesper castle wings): bunks in rows against both long walls with a footlocker at each, a runner down the aisle, racks between windows, one mess table, the sergeant's desk and two armoury chests at the door; every floor reached by its ladder; the room reads as lit.
- [ ] Halls: chapel (raised chancel with steps, altar, candelabras; pews in two blocks with an aisle; font), opera (stage with steps, curtains, stalls; two side galleries each with its own ladder), moot hall and guild hall (high seat, two long tables with benches, hearths, treasury chests with loot), salon (bar with stools you can walk around, table groups).
- [ ] Longhouses and Bjornheim longhouses (Frostfang, Ashen, Bjornheim): sleeping alcoves along one wall, benches on both walls, the long hearth, weapon and trophy wall, stew cauldron by the fire; a smith, merchant, alchemist or scholar house has the trade corner with its stock chest.
- [ ] Forges (forge shed, Bjornheim smithy, foundry): the anvil stands on free ground in front of the forge with the quench cauldron beside it, workbench run, coal bins and ingot racks; the foundry has two stone bridges over the lava channel with rails and you can cross it.
- [ ] War tents (Ashen): open central aisle, bedrolls on both sides, brazier and table; the chief's tent has the throne, totems and treasury.
- [ ] Cloister (Penitent): arcade with statues, candle racks and kneelers on the ground floor, cells (cot, trunk, candle) on the upper ring behind the balustrade, scriptorium with desks and bookcases; the ladder reaches the ring.
- [ ] Mausoleum (Pale): coffins and a sarcophagus along both walls, an altar niche with candelabras, a kneeler; the keeper's bedroom above is reached by the ladder.
- [ ] Clock tower (Vesper): a floor every six blocks, alternating corner hatches with ladders, the mechanism room at the top with the orrery and chain weights.
- [ ] Keep of the Vesper castle: great hall, record room with stacks of bookcases, bunk floors with a hearth, council room with the map table; one ladder column reaches all five storeys.
- [ ] Stave church (Bjornheim): steps up to the chancel, votive stands and benches in the side aisles.
- [ ] Light: walk every room above after dark. No furnished corner should be pitch dark; sconces sit on plain wall at head height, lanterns on tables, chests and benches, hung lanterns under low roofs, pendants and chain lamps in tall halls; none stands in a doorway or blocks a passage.
- [ ] Streets: lamp posts stand on the kerb at regular spacing and never in front of a door; no barrel, crate, sack, bench or board stands on the carriageway; benches in gardens stand beside the paths facing them; market stalls stand in rows with counters under their cloth roof; the Vesper castle arena braziers stand on the floor.
- [ ] Known leftovers to look at: four chests in lofts and attics (Dawn ward house, Penitent house, two Frostfang lofts) may have a roof beam over the lid; fence gates of Bjornheim croft fields and one Frostfang kennel; seven lamp posts in the Thorn capital gate fields; the Penitent ossuary armchair over a gap.
- [ ] Not done yet, expect the old layout: `bj_storehouse`, market stalls of Bjornheim, the district cores, `sh_gate`, `sh_wing`, gallows, training yards and undercrofts of the strongholds, the throne hall of the palace.

### Third pass (implemented, observed in plans only; needs a game test)

- [ ] Bjornheim watchtower: climb the ladder from the ground room to the platform without the ladder dropping you; the guards' chest opens; the barrel at the top does not block the hatch.
- [ ] Vesper castle: climb the library tower and the bastion tower (ladders hang on stone); the guard cell has bunks and a chest you can open; the gate yard has a well, benches facing it and stalls with stock behind them, none on the road.
- [ ] Dawn and Frostfang: training yard (dummies, weapon stands, well) and gallows square read as a yard, benches face the scaffold or ring.
- [ ] Undercroft of one Gehena city: walk the stair down; casks, coffins or ossuary shelves stand in bays along the walls and nothing blocks the stair foot.
- [ ] Thorn court throne hall: dais with braziers, pillars, benches along the walls facing the aisle, rose planters on the carpet line.
- [ ] Signature rooms: Vesper tea salon, Pale embalming room and crypt library, Frostfang smokehouse and sled shed (smithy lots), Ashen moot ring, Cinder and Pale forecourts.
- [ ] Known leftovers to look at: two Bjornheim ward towers (eave of a neighbouring roof in the shaft), the Vesper castle gate yard benches on the road, one Frostfang kennel gate, the dark corners of Pale tombs and Penitent crypts.

### Fourth pass: signature rooms, plazas, streets and house types (implemented, observed in plans and audit only; needs a game test)

- [ ] Dawn chapel: sun disc of gold and glowstone on the north wall above the oath altar, pews facing it, choir benches at both sides, candelabras and banners.
- [ ] Penitent refectory (one quadrant of the houses district): pulpit with the chained lectern, two long tables with benches on both sides, kitchen corner; confessional booths in the penance and cloister pieces.
- [ ] Bjornheim mead hall: fire pit in the middle (campfires lit), mead barrels along the walls, long tables, skald's seat on the dais; market stalls with goods on the counters.
- [ ] Plazas: Thorn rose garden court (fountain, planters, arch), Dawn sun obelisk with the drill ground (dummies face the monument), Frostfang frozen well and totem; a market square with a stable and cart where one was placed.
- [ ] Streets of each settlement at night: lamp posts at regular spacing on the kerb (wall brackets where houses stand directly on the road), no stretch under light 4, nothing on the carriageway, nothing in front of a door, signposts at junctions, flower pots on window sills that look at the street.
- [ ] House types: walk one terrace row in Vesper, Thorn, Dawn, Pale, Cinder, Penitent and Ashen; gable fronts, hipped roofs with a porch canopy and steep roofs alternate with the row houses; attics under the new roofs are reachable and lit; doors face the street.
- [ ] Leftovers fixed: Bjornheim ward-tower ladders, Thorn garden stair, Frostfang kennel gate, Vesper-castle gate yard benches, dark corners of Pale tombs, Penitent crypts and the Vesper bastion towers (cells next to furniture should show light 8 or more).
- [ ] Facades: crates, barrels and sacks (Vesper), drying racks with fish, wood piles and sleds (Frostfang, Bjornheim), hide and smoke racks, drums and totems (Ashen), coal piles, ingot pallets, slag buckets (Cinder), rose planters (Thorn), gravestones (Pale), candle racks (Penitent), weapon and armour stands (Dawn) stand on the pavement beside the wall, never in front of a door and never on the road.
- [ ] Yards: Dawn drill yard (obelisk, dummies facing it), Ashen communal fire with log seats, Frostfang sled yard, Cinder forge yard; every core, market and park square has a well and a notice board.
- [ ] Sill boxes: flower pots on a slab under upper windows facing a street; none over a doorway.
- [ ] Banners: one per bay on manor, palace and gate fronts (hung on wall, facing out).
- [ ] Pale graveyard: iron fence with lantern posts, arched gate, lantern-lit path, headstones in rows, ossuary shed with shelves; Thorn gardens: 2 x 2 flower beds and rose arches over the paths.
- [ ] Known open: banners are not on halls or cloisters; two dark corners in Thorn and one in Dawn, two street stretches under light 4 (Penitent, Bjornheim).

## Final texture pass, to check in game (Claude, 16/12/2026)

- [ ] Gehena sods, loams and sands from a distance and close: no repeating 16 px motif, no mipmap shimmer (`finish_terrain`).
- [ ] Logs and stripped logs of the 11 woods, side and end grain; cinderwood fissure and ember top still glow.
- [ ] Roofs of 13 factions: shingle rows stagger, ridge trims and butt faces line up; silver and sunstone ore veins readable at 1x, in stone and deepslate.
- [ ] Glow: cinder_sod, glimmer_sod, silver_loam glints, hollowstone and cinderslate bricks, veinrock, frost_lamp_shroom, thornglow_bulb, lantern_fungus, the 12 lantern panes (the `_s` files were regenerated).
- [ ] Salon cloth and carpets, coffins, tents, halls (binding, canvas, parchment, rug) in place.
- [ ] Item icons: four lancet items, double_barrel, thornhide helmets, chestplates of the 13 lines in the inventory.
- [ ] `python tools/check.py` passes (ran it: OK on 16/12/2026).

## Fifth density pass, to check in game (Claude, 16/12/2026; implemented, observed on sheets only)

- [ ] Roof trims of the 13 factions along real eaves, brick walls of cinderslate, veinrock and rosestone, from 2 and from 30 blocks: no wallpaper repeat, no mipmap shimmer.
- [ ] Glow companions of cinderslate, veinrock, profane_obsidian, char_loam, cinder_sod, ember_gravel, cinderwood_log and the brick accents (one ember per tile; the lattice may show without blockstate variants). `silver_loam` has no emission map any more.
- [ ] Ember faces on a 6x6 wall in the dark: two glowing pixels per tile at most, on the mortar joints of the brick faces; the lattice must not read as a grid (if it does, blockstate variants are needed).
- [ ] Oath scrolls (13) and tomes (4) in the inventory beside vanilla paper and book: same footprint, each seal and emblem distinguishable.
- [ ] Court metals (13 factions), decor metals, shingles, awnings, hall bindings and parchments, coffin planks and linings in place.
- [ ] Icons: 4 books (symbol centred), 13 oath scrolls (distinct silhouettes), 10 gems, 8 vials and oils (glass bottle size), 3 ingots, 4 upgrade templates, 3 crowns, pilgrim_key, 5 charms in the hotbar and inventory next to vanilla items.
- [ ] `python tools/icons_pass5.py` and `python tools/finish_blocks.py` are idempotent (second run changes no file).

## Art FX fix pass (pending: not compiled, GameTest not run, not seen in game; Claude, 17/12/2026)

First run `gradlew build` and the GameTests `noctis:artfx` and `noctis:artfx_pact` (every Def needs its rig, texture and glow; the new rigs are listed in docs/ART_FX.md). Then in game (`-PnoctisShowcase=artfx` / `artcommon`):

- [ ] Blood Rapier, Thorn Bolt, Star Shards, Eclipse Bite, Poison Kiss, Blood Bolt, Thrown Axe, Valkyrie Spear, Icicle and Holy Lance, Bleeding Lance (Hemorrhage Lance): the projectile is readable at 10 blocks, points along its flight, the tail shows as four fading segments, the star, axe and flask turn without the tail twisting.
- [ ] Quickdraw, Fan the Hammer, Ricochet, Explosive Round, Deadeye, Piercing Shot: the flash is small and gone in 3 ticks, the tracer bullet is clearly brighter than the flash, the impact puff appears when the bullet arrives (not when it leaves; check at 25 blocks), Ricochet shows one puff per hit.
- [ ] Powder Keg trigger: smoke sphere, flame ring and six staves flying out; no grey disc.
- [ ] Carrion Rain, Starfall, Avalanche, Thunder Strike, Hemorrhage Storm, Blood Rain, Volley: the ring shows first and the props land 4 to 6 ticks later on it; falling props are visible at 20 blocks with a streak; Caltrops pennants visible at 15 blocks.
- [ ] Consecrate, Alpha Mark, Hunter's Pace, Pack Call, Moonlight Pool, Coven Circle, Time Glyph: posts are visible from the side at ground level; no disc wider than 2.5 blocks around the caster (Sanctuary Bell, Howl of the Moon: 2.5 disc plus the spreading ring to 5; Crimson Nova ring to 6; Holy Water ring to 4).
- [ ] Smite and Judgment: a pillar of light 6+ blocks tall, translucent (the world shows through), embers rising, no z-fighting at the drum seams.
- [ ] Pact props: Mist Form, Night Veil (bat wisps with red eyes), Soul Drain (face and tail), Alpha Howl (wolf head and three crescents ahead of it), Entangling Roots (not taller than 3 blocks, thorns), Hide, Stormcaller (fork 7 blocks), Smoke Bomb (canister, grey cloud, flare), Bear Trap set and snap, Grapple, Volley bolts, Holy Water flask, Stake (Power 3:4) read as described.
- [ ] Frame time with 14 props of the new rigs (the howl has 55 cuboids, the root 49, the blast 40+): no drop when casting Alpha Howl and Entangling Roots twice in a row.

65. thorn_court: walk into three townhouses (doors must not be blocked by hedges), climb to the top storey of each by the flight, then enter a corner tower of the curtain wall by its door from the yard and climb the spiral to the roof; check head room on every step (to test).
66. thorn_court palace: climb the throne dais by the two steps at the south end; the two tower doors at (29,2,22) and (59,2,23) have a stone brick step outside (to test).
67. vesper_manor: climb the NE turret by the spiral to the top floor, and the loft ladder from the upper hall to the room under the ridge (to test).
68. vharn_citadel: enter each of the four corner towers by its door and climb to the top; the NE tower door is the one the audit still flags (to test).
69. fang_hold, hunter_village, vesper_city: enter a house, climb every storey, enter the vesper_city hall and the two fang_hold corner towers by the cut doors (to test).
70. velvet_caravan: climb into both wagons by the tail-gate step and open the barrel; find the hidden stash under the trapdoor in the court tent floor (a votive on the nearby desk is the hint); visit the fortune-teller tent and the stalls (to test).
71. winter_moot: stand in the seat ring, at the speaker stone with the lectern, check the torch posts and banners; the road stays open (to test).
72. witchfinder_pyre ritual pit: enter by the west gap, the spawner is caged on its plinth, the cache chest on the step behind it opens; soul fires are lit (to test).
73. draugr_barrow: grave goods at the sarcophagi, niches in the dromos, the east spawner is no longer under a lid; loot tables are the same (to test).
74. circulo: the calcite cross and amethyst nodes are inlaid in the floor and the offering barrel still opens (to test).
75. blood_cathedral with start_height -11: generate it on a slope and on the coast; no floating base and no buried nave (inferred from the template data, to test).
76. Loot tiers: open the vault chests of an overworld, a Nether, an End and a Gehena dungeon and check that no Eternal gear appears before Gehena (inferred from the JSON, to test).
77. thorn_court: walk the townhouses, find the kitchen, armoury, library, apothecary, chapel and a ladies' chamber with its canopy bed; open the armoury and library chests (loot tables room_armoury and room_library) (to test).
78. thorn_court ballroom in the palace south hall: chandeliers, harpsichord, light 8 or more (to test).
79. vharn_citadel: enter the keep, go through the three doors of each wing (war room, barracks, forge pit, prison, armoury, mess, vault), nothing blocks a door (to test).
80. vharn_citadel: climb the ladder in the north-west and north-east alcove to the roof and out through the turret door; the boss arena is unchanged (to test).
81. fang_hold: pack hall long table and fire pit, trophy hall pikes, alpha's chamber upstairs, the four lookouts are reachable (to test).
82. hunter_village: armoury chest has weapons up to iron tier, alchemy lab and stable are furnished, no door is blocked (to test).
83. vesper_city: mansion libraries, apothecary, blood cellar and the grand hall atrium with its chandeliers (to test).
84. nyx_sanctum: the nave with crystal pillars, soul campfires, the boss platform at the north end and the reliquary alcove round the west chest; check the light level on the pews (to test).
85. room_treasury, room_larder and room_apothecary: open one chest of each and check the items are vanilla or royal garnet and make sense for the room (to test).
86. Light: no cell of the new rooms below light level 8 by F3 in the six structures (to test).
87. Generate thorn_court, vharn_citadel and fang_hold in a new world and check their bases fit the terrain as before (nothing in the footprint changed, to test).
88. Compare docs/gallery/interiors-*-rooms.png with the rooms in game (to test).

## Town interiors, fifth pass: stairs, voids, reachability (pending in game)

- [ ] Bjornheim mead hall and stave church: the dragon-horn barge boards rise outward at both gables; the gallery lean-to roof on the south side climbs toward the nave wall; no stair seems to climb backwards.
- [ ] Walk the upper floors of three terraced houses in each town (Vesper, Thorn, Pale, Cinder, Penitent): every floor has a ladder or stair you can reach from below, with nothing hanging in the corridor.
- [ ] Look for a ladder that `voidfill.py` added (a furnished room that had no way in): it hangs on a wall, the foot and the top are clear. Look for an archway it cut: it is two high, on a plain wall.
- [ ] Roofs: no hole, no gap between roof and ceiling; stand under a gable and look up: the ceiling is flat or the attic is a real room with a ladder, not a dark empty space.
- [ ] Banners: one hall or longhouse of each faction shows its banner on the front wall, not in front of a window or door.
- [ ] Thorn gardens: all four ward gardens and the manor district show rose arches over the paths.
- [x] Known open at that time: about 36 chests in rooms with no way in, 10 street stretches a little dark, 6 stained-glass cells flagged dark. Round 11 closed the chests (0 left) and the dark street stretches (1 left); see "Interiors round 11" below.

## Interiors round 11: ways in, spawner rooms, lamps (17/12/2026; implemented by Python tools, observed in the audit and plan images only; nothing seen in the game)

Plan sheets: `docs/gallery/interiors-<id>-round11.png` (before on the left, after on the right). Audit: `python tools/voidfill.py --list` (0 unreachable containers), `python tools/audit_interiors.py <ids>`, `python tools/audit_structures.py <ids>`.

- [ ] Frostfang Lodge: climb to the loft of the cabins, the moot hall, moot_hall_b and the ward cabins and shrine: every loft has a stair or ladder you reach from the floor below; the chest in it opens; no ladder hangs next to the hearth (one in moot_hall_b was fixed to hang on a plank post).
- [ ] Cinder Forge City: the five shanty chests (outer_shanties), the foundry attic, the forge ward upper room and the terrace room are reached by a flight or ladder that stands on a clear floor, not on a desk or a barrel.
- [ ] Vesper Castle: from the keep floor, take the new ladder shaft down to the undercroft (throne hall with two spawners and chests) and the two new doors into it; the round tower of the east bastion yard now has a door in its south wall: go up all five floors and down the ladder to the vault (two chests).
- [ ] Ashen Warcamp (6 chests), Dawn Bastion (2 doors), Thorn Capital (2 ladders), Penitent Fortress (1 flight): each chest room has a way in that matches its style; doors use the faction door with trim jambs and sit in a plain wall.
- [ ] Door quality: none of the new doors sits behind a table, stove or barrel; both sides are clear; the frame matches the wall (look for jambs in a different block).
- [ ] thorn_court palace: from the main gate reach the hall, the first floor and the 90-cell upper hall by the new flights without jumping; the two small upper rooms (flight and door).
- [ ] vesper_city: the grand-hall atrium balcony at y10 is reached by its new stairs. Known open: the y19 balcony and one 8-cell room have no way in.
- [ ] vharn_citadel: the tower rooms at y8 and y11 and the two doors at y23.
- [ ] hunter_village alchemy lab: the new chest stands against a wall, in a clear cell, and opens.
- [ ] Spawner rooms (new, 17 spawners added, 21 in total, in 9 structures, listed in INTERIORS_STRUCTURES, eleventh batch): walk into each room with a survival character at Blood Level 0 to 30 (Overworld) or the structure's own tier: the 3 x 3 plinth with four lantern posts is clear, mobs spawn only inside the room's radius and are the faction's (no Overworld mob in Gehena, no Nether mob outside vharn_citadel), the chest of the room opens and holds `room_*` loot with no Exalted or Eternal gear in an Overworld structure; the kit (bars and chains, bunks, anvil and grindstone, candles and bones, lectern, furnace) fits the room; the room is never both spawner and sleeping room.
- [ ] No spawner in a town, a street, vesper_city, fang_hold or hunter_village (by rule); sunken_cathedral has none (flooded nave).
- [ ] Street lamps: walk the raised yards of Penitent (ward_yard_e and w), the Cinder forge ward (ward_forge_w) and the Thorn terrace (ward_terraces_w) at night: no dark stretch longer than a lamp spacing. Known open: Bjornheim ward_tower_e has one 6 x 6 stretch under light 4.
- [ ] Known open: 6 stained-glass cells flagged dark (Dawn 3, Thorn 3); 31 sealed hollows in thorn_court, 10 in vharn_citadel and 1 in vesper_city that the audit counts as unreached floors but that are unlisted cells (terrain or air, not built rooms), three 5-cell tower tops in vharn_citadel.

## Pass 6: block and icon density (17/12/2026; implemented, seen only on sheets, not in game)

- [ ] Build a 6x6 wall of each Limiar ground block (twilight sod, silver turf, heather turf, silverwood duff, gloam peat, glimmer sod, pale gravel) beside the vanilla grass, podzol and mycelium: richness similar, no visible tile grid when looking down a long field, tops and sides join without a hard seam.
- [ ] Stand in a ghostwood grove: the leaves read as clumped foliage with gaps (not flat teal), as dark as oak leaves at the same light.
- [ ] A wall of Gehena blocks (cinderslate and veinrock bricks, night road, cinderwood logs, ember crystal block): glow dots stay at one or two per tile and still glow at night; the crystal glows in its facets, the lanterns in their flame.
- [ ] Lanterns of all 13 factions plus Bjorn side by side: each flame shape is different; stained-glass panes of every faction seen from above show a thin came, not one bright stripe.
- [ ] Salon awnings: stripes of unequal width and a soft hem; not a flat stripe pattern.
- [ ] Inventory: open the creative tab with all runes. 33 runes, each with its own outline at 1x; hold plain, cracked, flawless and radiant versions of one rune and tell them apart.
- [ ] Smithing templates: four different silhouettes (banner, shield, hexagon, arch) next to the vanilla netherite template.
- [ ] Herb seeds: five different grains; garlic, mandrake, moonpetal, nightshade, wolfsbane decoction and brews each read as a different vessel next to a vanilla potion and honey bottle.
- [ ] Known weak: brews are bulkier than vanilla bottles (about 100 to 130 px against 59); emblems and some faction charms are still small at 1x; spawn eggs untouched.
- [ ] `python tools/icons_pass6.py` and `python tools/finish_blocks.py` are idempotent (second run changes no file).

## Pass 7: ground without a grid, vanilla-sized bottles, readable emblems (17/12/2026; implemented, seen only on sheets)

- [ ] Fly low over a Limiar field of each ground (twilight sod, silver turf, heather turf, glimmer sod, pale gravel, mirror sand, gloam peat, silverwood duff) beside a vanilla grass and gravel field: no blob lattice, no stripes every few blocks; the sides of a one block step show a ragged fringe with no fixed rhythm.
- [ ] Stand on Gehena cinder sod, char loam, ember gravel: embers still glow (one or two per block face), the rest reads as dark grain.
- [ ] Inventory with all brews next to a vanilla potion, honey bottle and experience bottle: same size, 22 different vessels, liquid line and glint visible at 1x.
- [ ] Accessories screen: rings and signets, the three suns (dawn sigil, sunburst pin, zealot sigil), bats and mist sigils, grave, garlic and cinder charms: each is recognisable at 1x without the tooltip.
- [ ] Spawn eggs in the creative tab beside vanilla's: same family; the five Limiar creatures' eggs (mirror double, ferryman, mist weaver, lantern moth, silver stag) still have the older look.
- [ ] `python tools/icons_pass7.py`, `python tools/eggs_art.py` and `python tools/finish_blocks.py` are idempotent (second run changes no file).

## Fog, form stats, beds and furniture (17/12/2026)

- Implemented, GameTest-verified: form stats (`FormStatsTest`, 73 checks), `RaidTest` stable (514 checks).
- Implemented, **observed in captures** (three biomes); still walk the rest and the Limiar yourself: as a vampire (always-on night sight) walk through Gehena biomes and the Limiar: the fog must keep the biome colour (red haze in the Charnel Fields, blue in the Gloam Caverns), not a vivid pink wall; the light stays bright. Also check the Overworld at night.
- Implemented, **needs a look in game**: transform as each pact and read the chat line; open the character sheet and check max health, damage and armour rise and fall back on leaving the form; a werewolf at stage III should reach about +20 max health.
- Implemented, **needs a look in game**: beds in the plague asylum, the ring dungeons and Bjornheim now have the pillow against the wall; chairs and cabinets face the room. Break and replace a bed to confirm it no longer pops.
- Not fixed: tents (see ROADMAP).

## Floating props and falling blocks (17/12/2026)

- Implemented, **lint-verified** (prop, support and solid lints report 0 over 892 templates except 3 doors and 9 wall gaps): see CHANGELOG. Also walk a plague asylum tile and check the carpet runners lie on a floor and nothing drops. **Needs a look in game**: walk Thorn Court, Seraph Gate, Vesper City, the silver mine, the bone colosseum and Bjorn longship; nothing may hang in the air, nothing may drop when the chunk loads, no torch or lantern may pop off a slab.

## Language separation (16/12/2026)

- [x] Implemented and checked by tools: `guide_check.py` 0 errors including the new one-language-literal rule, `i18n_check.py` 0 errors in 8 languages.
- [ ] Needs a look in game, English: Guide > Factions (overview table and each faction's Patron line).
- [ ] Needs a look in game, pt_BR: Guide > Bosses, Guide > World (level ranges), Guide > Controls, Making peace; a bloodline weapon of each tier; the runes. Longer Portuguese names may need more room in tooltips and boss bars.

## Player forms (16/12/2026)

- [x] Reproduced, then observed fixed in a real client: all 20 forms with a duration, third person, singleplayer (`gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=formcheck`).
- [ ] Not tested: how another player sees them in multiplayer, first-person arms, and each form while swimming or gliding.
- The ancient, primal and supreme forms share the stage III body of the bloodline. They have no dedicated models yet.

## Sound wiring (16/12/2026)

- [x] Observed in a real client (`-PnoctisShowcase=soundcheck`): both heartbeats, the blood loop, the night bed, the four footstep events on their blocks, `music.limiar` selected in the Limiar.
- [ ] Wired but not exercised in a client: quest stingers, raid horns, Nemesis taunt and fall, Gehena one-shots, Hall and boss music.
- [ ] Not wired yet: dialogue and journal sounds (the screens do not exist), `nemesis.rank_up`, combat, hunter and menu music.
- [ ] Volumes are starting values and need a listening pass.

## Textures round 12: bricks and ashlar (19/12/2026)

- [x] Observed in a real client (capture `-PnoctisShowcase=tex5`, `docs/gallery/round12-bricks-ingame-1..5.png`): ivorite, mirrorstone, ossuary wall, vesper, sun and frost tiles, spirestone, bjorn, bloodcoral, veinrock, hollowstone, catacomb slate and ten more bases beside vanilla stone, tuff, deepslate, nether and clay bricks; all read as bricks with a visible joint and bevel, nothing is a flat plate.
- [x] Measured: `python tools/compare.py --kind blocks --family "bricks and ashlar"` PASS 33 of 44.
- [ ] Not tested: stairs, slabs and walls of the redrawn bases (they reuse the base texture), in a built structure (vesper city, crimson castle, the courts), the court ashlars as strips on braziers and pinnacles at 1:1, night and shader packs with the two rewritten emission maps (cinderslate_bricks, veinrock_bricks).
- [ ] Re-run `python tools/compare.py` after merging: this branch only regenerated the brick sheets, not the shared report and csv.

### Second pass (critic review, 19/12/2026)

- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12b-bricks-ingame-1..4.png` and `...-pinnacles-1..2.png`): the 14 redrawn bases and the two tiles read as bricks or tiles with a visible joint beside vanilla stone, tuff, deepslate, nether, quartz and end stone bricks; the eleven court ashlars show on the pinnacles and braziers with one emblem each.
- [ ] Walk a built castle or ruin in daylight and at night with the redrawn bases to confirm nothing looks like noise at distance (not done).
- [ ] veinrock_bricks: check the emission map (`veinrock_bricks_s.png`, now eight vein pixels) glows in the dark and nowhere else.
- [ ] A stair, slab and wall of arcanum, bjorn, spirestone, hollowstone and gloamstone bricks matches its full block (models reference the base texture; inferred).
- [ ] Confirm crypt_stone on the sarcophagi still reads (only used there).

## Textures round 12h: stone redrawn after a critic review (19/12/2026)

- [x] Observed on the sheet `docs/gallery/round12-stone2-before-after.png` and in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12-stone2-ingame-dark.png`, `round12-stone2-ingame-veined.png`): nightstone family beside blackstone, polished_blackstone, deepslate and gilded_blackstone; obsidian, veinrock, gehenite and bloodcoral beside obsidian, netherrack, netherite and stone.
- [x] Reproducible: `python tools/tex12_stone.py` rewrites the committed PNGs (git shows only the 13 faces and the four glow files of profane_obsidian and veinrock changed).
- [ ] veinrock and profane_obsidian at night: the glow overlay shows only the new vein and crack pixels (maps rewritten).
- [ ] broken_column (crypt_column, crypt_column_break), hemomancy_table (hemomancy_stone), holy water font (decor_marble) and frost hearth (salon_stone) in the client.
- [ ] abyssal_slate side and top on one placed block (the top is now flat plates).
- [ ] Re-run `python tools/compare.py` for the metric (not done).

## Textures round 12g: stone and plain stone faces (19/12/2026)

- [x] Observed on sheets (`docs/gallery/round12-stone-before-after-1..3.png`) and in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12-stone-ingame-1..4.png`): the nightstone family beside blackstone, polished_blackstone, deepslate and stone; gilded_nightstone, profane_obsidian, mirrorstone and howl_stone beside gold_ore, obsidian, calcite and stone_bricks; veinrock, raw_silver_block, gehenite_block and bloodcoral_rock beside netherrack, raw_iron_block, netherite_block and deepslate; broken_column, bat_gargoyle, holy_water_font and bone_totem beside quartz_pillar, diorite, granite and smooth_stone.
- [x] Reproducible: `python tools/tex12_stone.py` rewrites the committed PNGs (two runs give identical files).
- [ ] veinrock and profane_obsidian at night: the glow overlay shows only the vein and crack pixels (`_glow.png`, `_s.png`, `_glow_s.png` were rewritten) and nothing else.
- [ ] Stairs, slabs and walls of veinrock and spirestone beside their full blocks.
- [ ] howl_stone on a placed block: side wolf head, top ring and plain bottom line up at the edges; the head reads as a wolf (it may read as a fox).
- [ ] decor_marble, decor_granite and decor_gloomstone on the holy water font, pale statues, bone totem and bat gargoyle at normal distance (the client panel is too small to judge).
- [ ] broken_column with the new crypt_column and crypt_column_break.
- [ ] gilded_nightstone, hemomancy_stone (alchemy) and salon_stone (frost hearth, ashen bone table) in their structures.
- [ ] Re-run `python tools/compare.py` for the metric (not done).

## Textures round 12f: planks and woods after a critic review (19/12/2026)

- [x] Observed on sheets (`docs/gallery/round12f-*-before-after.png`) and in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12f-ingame-1..4.png`): seven planks beside birch, crimson, dark oak, pale oak, spruce, bamboo, cherry and oak; alchemist's bench, log bench, bounty board, cobwebbed shelf and the coffins as small models.
- [x] Reproducible: the three generators rewrite the committed PNGs (git shows only the intended 39 block files changed).
- [ ] Cinderwood and thornwood on a built wall at distance: does one ember or two thorns per 16 px read as lights or as a pattern.
- [ ] Standing and lying coffins of vesper, lilin, strigoi and draugr with lids open and closed after the brighter bases and darker iron.
- [ ] coffin_draugr_trim (not regenerated) beside the new emblem.
- [ ] Doors, trapdoors, stairs and slabs of the seven planks beside the new plank bodies.
- [ ] Re-run `python tools/compare.py` for the metric (not done).

## Textures round 12e: planks, decor woods, coffins and wooden furniture (19/12/2026)

- [x] Observed on sheets (`docs/gallery/round12e-*-before-after.png`) and in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12e-planks-ingame-1..4.png`): the nine planks beside birch, crimson, dark oak, pale oak and oak; furniture and coffins as small models.
- [x] Reproducible: the three generators were run into an empty folder and the 52 files match the committed PNGs byte for byte.
- [ ] Stairs and slabs of the nine woods (they reuse the plank texture; inferred) beside the full block.
- [ ] Doors and trapdoors of cinderwood, ghostwood, bonewood and the others are still built from the old plank colours (`tex5_planks.py`); put one next to its plank and decide whether to regenerate them.
- [ ] Walk a bonewood, cinderwood and ghostwood house in daylight and torch light: cinderwood may still read as dark bricks, ghostwood's teal wisp as a lattice.
- [ ] Alchemist's bench, blood press, chapel pew, dining table, log bench, hemomancy table, hide drum: face by face on the real models (only small models seen).
- [ ] Standing and lying coffins of the four styles with the lid open and closed (door_lo and door_hi seams, plank base under the bands).
- [ ] Hall woods (bjorn, dawn, frost, vesper) and `*_court_wood` beside the new planks (not looked at).
- [ ] Re-run `python tools/compare.py` for the metric (not done in this branch).

## Textures round 12d: six court faces redrawn (19/12/2026)

- [x] Observed on sheets (`docs/gallery/round12d-court-redraw-before-after.png`) and in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12d-court-ingame-inlays.png`, `-fittings.png`): bloodmaw, draugr and nightblade inlays read as claws, shield and dagger at 1:1.
- [x] Reproducible: `python tools/tex12_court.py` leaves the other 11 faces of round 12c byte for byte unchanged.
- [ ] Walk a built court and confirm the three inlays read at distance and in torch light.
- [ ] frost_court_metal, lilin_court_metal and bjorn_court_wood on a hutch, pillar, brazier and desk: the in-game shot shows them small.
- [ ] bjorn_court_wood nails: confirm they do not read as stray speckles on a large wall.
- [ ] Re-run `python tools/compare.py` for the metric (not done in this branch).

## Textures round 12c: court inlays and fittings (19/12/2026)

- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round12-court-ingame-1..3.png`): the 13 inlay blocks as 3x3 floors beside vanilla glazed terracotta and polished blackstone read as bevelled mosaic tiles with one motif each; the fittings beside cut copper and dark oak.
- [x] Reproducible: `python tools/tex12_court.py` run twice gives the same PNGs.
- [ ] Walk a built court (the court floors in vesper manor, thorn court, fang hold) and confirm the inlay tiles read at distance and in torch light.
- [ ] Braziers, pinnacles and furniture that use the redrawn metal and wood: the in-game shot only shows them small.
- [ ] strigoi and vesper inlays at 1:1 in a real floor (judged weak in the shot).
- [ ] Re-run `python tools/compare.py` for the metric (not done in this branch).

## Textures round 13: metal and minerals (20/12/2026)

- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13-metal-ingame-1..4.png`): the blood cauldron, sanguine anvil, silver, moonsteel, vermilion and raw silver blocks beside vanilla iron_block, anvil and copper; the five crystal blocks beside amethyst_block and quartz; the five clusters beside amethyst clusters; the braziers, lanterns, candlestick, chandelier and banner that use the redrawn court and decor metals.
- [x] Reproducible: `python tools/tex13_metal.py` run twice gives the same PNGs.
- [ ] Fill the blood cauldron to the three levels and look at the blood layer, the hoops and the drop from the side and from above (only the empty cauldron was shot).
- [ ] Place and use a sanguine anvil, check the base, pillar and striking face UV with the new body and top.
- [ ] The crystal blocks at night: glow and `_s` tiers with and without a shader pack; the ruby cluster's pulse animation.
- [ ] The court metals on braziers, lanterns, pinnacles and banners at 1:1, and decor_brass, decor_gold, decor_iron on chandeliers and candlesticks (they are material swatches and were only seen small).
- [ ] Judge pale_crystal_block (bark or bamboo?), vermilion_block (ball pit?) and raw_silver_block on a built wall; redraw if they stay weak.
- [ ] Re-run `python tools/compare.py` for the metric (not done in this branch).

## Textures round 13e: metal and minerals after a critic review (20/12/2026)

- [x] Observed in a real client (`-PnoctisShowcase=tex5`, `docs/gallery/round13-metal2-ingame-1..4.png`): raw silver, vermilion, rime, void, vein and ember blocks, the cauldron and the anvil beside vanilla iron, copper, raw iron, packed ice, amethyst, magma and gold blocks, the vein cluster beside amethyst clusters.
- [x] Reproducible: `python tools/tex13_metal.py` run twice gives the same PNGs; only the 13 faces and the `_s`, `_glow`, `_glow_s` of the crystal blocks changed.
- [ ] strigoi_court_metal on a strigoi brazier and pinnacle, decor_brass on candlesticks and chandeliers, decor_bronze on bjorn sconces and lanterns, gore_iron on the gibbet cage, meat hook and bloodied altar at 1:1 (the capture showed them tiny).
- [ ] The glow of the rime, void, vein and ember blocks at night, with and without a shader pack; the vein cluster pulse.
- [ ] Judge vein_crystal (coral?) and vein_crystal_block (meat?) on a built wall; redraw if they stay weak.
- [ ] Re-run `python tools/compare.py` for the metric (not done in this branch).

## Structures phase 7, part A: books instead of signs (20/12/2026)

- [x] Implemented: wall signs reduced to labels (3 to 18 per single template), the notices bound into 99 volumes on lecterns in 23 structures; lang keys of the removed sign texts pruned; `book_pass.py` idempotent (a second run changes nothing: same block set, checked on ember_bastion).
- [x] Observed (build): `./gradlew.bat build`, `runGameTestServer` ("All 4 required tests passed :)"), jar check 0, `check.py`, `i18n.py`, `i18n_check.py` (pt_br 0 errors), `guide_check.py`, `check_dungeons.py`, `prop_lint.py`, `support_lint.py`, `audit_structures.py` (10 findings, the same 10 as commit 4ddc9681), `waterproof.py` (0 changed).
- [x] Observed (client, preview scene `castlewalk`): the book of a lectern opened and read in ember_bastion, cinder_palace, blood_cathedral, thorn_court, dawn_chapel, frost_longhouse, vharn_citadel (`docs/gallery/struct-p7-books-1.png`).
- [ ] Read the same books in a Portuguese client (language set to pt_br); look for a line that overflows a page or a raw key.
- [ ] Walk each converted building and read one label sign per room: does it say what the room is? Count the lecterns you pass per room.
- [ ] Lift a book off a lectern: the item name and author are English strings. Decide whether that is acceptable.
- [ ] Natural generation: a lectern in a natural placement of each structure (rotation), and in multiplayer, two players reading the same lectern.
- [ ] Judge the book texts: some entries of the phase 6 pools are near duplicates and sit on one page now.
- [x] Observed (part B): `book_pass` on the six dungeon-engine buildings; `audit_structures.py` 10 findings (the same as 4ddc9681; an intermediate run showed 17 because lecterns stood outside the recorded rooms: fixed by the room filter); `check_dungeons.py` 21 dungeons, 348 templates reachable; `prop_lint`/`support_lint` 0.
- [x] Observed (client): before/after of one hall wall in cinder_palace, `docs/gallery/struct-p7-wall-before-after.png` (six notices gone, the rest of the room unchanged).
- [ ] Walk a dungeon-engine building with the pass applied (plague_asylum, black_cathedral): is a lectern in each tile with a room? Are the label signs enough to know a ward from a store?
- [ ] werewolf_den: six volumes (moot, tun2, pool, cask/misc, seat2) have no lectern; decide whether to add the rooms to `tools/rooms_log` or relax the room filter there.
- [ ] A regeneration with `tools/regen_structure.sh` ends with the pass (new line): run it on one structure in a throw-away tree and check the sign count stays under 25.

## Structures phase 8: furnishings that make sense (20/12/2026, branch wt/structures2)

- [x] Observed: `python tools/coherence_lint.py --check` hard defects at the baseline (bed open 6, the rest 0); `python tools/coherence_fix.py` is idempotent (a second run changes 0 blocks apart from the thorn_court tables, which it places and takes back); `audit_structures.py` 14 findings (parent commit 14); `check_dungeons.py` 21 dungeons, 348 templates; `prop_lint`, `support_lint` 0; `./gradlew build`, `runGameTestServer` ("All 4 required tests passed"), jar without Preview classes.
- [x] Observed (client, flat world, stitched copies): plague asylum ward (beds in rows, trunks at the foot), bone colosseum barracks (rows, refectory at one end), werewolf den hoard vault; `docs/gallery/struct-coh-*.png`.
- [ ] Walk the plague asylum wards, the crimson castle cell hall and the torture chambers in a natural world: are they too empty? Decide whether they need middle pieces (a rack with a brazier and a table, a cage block).
- [ ] Walk the 4 variant tiles of a regenerated dungeon (bone colosseum, silver mine, basalt prison): the lint reads only the base tiles.
- [ ] Look for a lectern relocated by `coherence_fix` (cinder_palace, ivory_keep, lilin_spire, penitent_monastery, seraph_gate, thorn_court, thornhide_grove, gunwarden_watchtower): is the book readable from its new cell, and is its room still the right one for the book?
- [ ] Count the small tea tables and bedside tables the repair added (about 40): do any block a door or a ladder in the game (the audit's flood fill says no)?
- [ ] vesper_castle bastion: four identical 18-bed rooms, a settlement piece, not changed; thorn_court and vesper_city lone armchairs.
- [ ] After any regeneration: `bash tools/regen_structure.sh <id>` runs the repair; for the single-file buildings run `python tools/coherence_fix.py <id>` yourself.
## Structures phase 7, part C: authored books, loot books, shelf books (20/12/2026)

- [x] Observed (build): `./gradlew.bat build`; `runGameTestServer` "All 4 required tests passed :)" with `BookLootTest` (57 wrapper tables load, roll 12 times, hand out volume copies: three pages or more, generation 1, blank author, translatable name and page keys); jar check 0; `check.py`; `i18n.py`; `i18n_check.py` pt_br 0 errors; `guide_check.py`; `check_dungeons.py`; `audit_structures.py` 10 findings; `prop_lint.py` and `support_lint.py` 0; `tools/check_books.py` 246 volumes, 1,445 pages, 0 errors.
- [x] Observed (client, preview scene): 13 books of 8 structures in en_us and 6 books of 4 structures in pt_br opened from lecterns, title page and two content pages each (`docs/gallery/books-en-1.png`, `books-en-2.png`, `books-pt-1.png`); the log prints the item name, lore and lang. No raw key, no clipped line, accents render.
- [ ] Open a chest of a library, a treasury or a vault in a world (natural generation) and take the book out: name and byline in the language of the client, "Copy of original", opens with all pages.
- [ ] Hover a lifted book in the inventory in pt_br and en_us; the vanilla English "by X" line must not appear.
- [ ] Look at a chiseled bookshelf of vesper_manor or ivory_keep in a world: full slots drawn, books can be taken out and put back.
- [ ] Switch the language while a book is open and read the next page (pages are keys; the screen resolves them when drawn).
- [ ] Read all 246 volumes: voice, repeated facts, contradictions of docs/LORE.md, Portuguese that sounds translated. Start with the nine weakest named in the CHANGELOG.
- [ ] werewolf_den and gunwarden_watchtower: the nine volumes with no lectern come only from chests; find one in a world.
- [ ] A regeneration of a template followed by `book_pass.py` then `book_loot.py` then `check_books.py` ends with 0 errors (run in a throw-away tree).
## RPG pass 1: Blood Web audit (20/12/2026)

- **Implemented:** `WebAuditDump` (GameTest, runs inside `pactos` and does nothing unless `NOCTIS_WEB_AUDIT` is set) and `tools/web_audit.py`.
- **Observed:** the dump of the web of `78d330cd` (218 nodes, 13 builds of 25 arts) and the audit report in PROGRESSION.md.
- **To test:** nothing in game; run the audit again after every change of `Web.java`.

### Guide lore chapter (20/12/2026)

- Implemented: chapter "Lore: The Compact" (16 pages) and 26 lore callouts. To test by hand: open the Guide (H), open the Lore chapter, follow the links between pages, read a boss page (e.g. Maren) and confirm the callout and its link; the Fourteenth Seat page is locked below Blood Level 55; switch the language to Brazilian Portuguese and confirm no English remains on these pages.

## Nemesis persons (20/12/2026, branch wt/nemesis)

- **Implemented, GameTest (in the required pactos test, `NemesisLifeTest` after `NemesisBodyTest`):** persona is stable and varied (6 styles, many weapons, some secrets), names are unique inside a faction and do not cross a House and a Pack, the line book has 200+ lines per pact and 800+ in all with every memory kind answered, no line back to back for 200 draws and a whole pool is told before a repeat, a greeting exists for every memory kind and `why` for each, bonds are mutual and inside the clan, an heir inherits the weapon and a lover swears vengeance (a memory and a bounty for a player's kill, a vow for a Nemesis's), retirement empties the seat and the seat is refilled, defection stays inside the bloc and humbles the rank, a sworn feud ends, the recruit cap is 1 / 2 at Blood Level 20 / 3 at 35, posts keep their bits, a spy learns, the new record fields survive NBT and dangling links are dropped, a faction life day costs about 0.001 ms and a line 7 us.
- **Existing tests touched:** the memory ring is 16 (was 12); duel and promotion tests clear mentor and kin so the heir bonus does not move their arithmetic; the fear test turns `NemesisLife.enabled` off while it counts days.
- **Not observed:** the draw layer (scars, eye patch, sash, trophies) on a live body; any line on screen; the barks in a real fight.
- **Implemented, GameTest (20/12/2026, same test, `encounterPick`, `scenes`, `dossier`):** the picker honours cooldowns, never repeats the kind just played, needs a haunt or night for an ambush, a pet for a hostage and a condemned captain for an execution, keeps its history in eight entries, and over 2000 picks every kind it can pick appears; the duel scene (accept, decline, forfeit by leaving, spared and executed outcomes), the hostage (pay, and kill on leaving), the trap effects by pact, the silver memory once a day, the chase through a gate, the execution (spare exiles and humiliates), the betrayal (the deal and its payment), the recruit cap message and the dossier at each knowledge level (a stranger has nothing, a face gives style and weapon, a fight adds origin and where to find, a file adds the secret) and the wanted flag.
- [ ] In a world with a Nemesis that has killed you: leave and come back after a day. The next meeting asks what you held, names the day, and is not a copy of the last one; ask again after a duel challenge was declined and the Nemesis mentions it.
- [ ] Take a Nemesis as recruit; open its file; the Post button cycles four posts, the tooltip explains each; after a day a spy reports captains learned; Hunt names a rival.
- [ ] Meet an ambush at a place you frequent (go back to the same house three days in a row at night): two escorts behind you.
- [ ] Hold a tamed wolf in a hostage scene; pay with silver; or kill the holder and see the wolf free.
- [ ] Open the Clans screen on a captain you know well and scroll: all five dossier headings read, English or Brazilian, with no mixed language and no clipped line at GUI scale 2, 3 and 4.

## Optimization stage checks (21/12/2026, branch wt/opt)

- **Implemented, automated:** `PerfBudget` (inside `pactos`): a full Nemesis book and the brain at 512 settlements stay within generous time budgets, an unchanged HUD `Ledger` update is held back until it changes or `REFRESH` passes, the dialogue scripts load after `preload()`. `GroundedTest`, `NpcBrainTest` (the coffin is found) and `DialogueTest` (relic, now with its chunk loaded first) pass.
- **Implemented, harness (not required):** `./gradlew.bat runGameTestServer -PnoctisPerf=live|scale|gen|memory ...` and `python tools/perf_report.py ...` (docs/PERFORMANCE.md). `python tools/surface_balance.py --check` fails when a surface rule still holds an unbalanced strata sequence.
- **Observed:** the numbers of docs/PERFORMANCE.md, one run each, one machine; the ten structures are found at the same blocks as before the `Grounded` changes.
- **Inferred:** the item-frame log line is gone because `FrameFix` runs for the pools of `crimson_castle` and `plague_asylum` (no log line in a full GameTest run, but those structures do not generate there); the unprimed heightmap fix likewise.
- [ ] In a client, in a new world, walk into `crimson_castle` and `plague_asylum` (or `/place structure`): item frames and paintings hang on their walls, the log has no "Block-attached entity at invalid position".
- [ ] In a client, find a Limiar and a Gehena area by flying: the terrain, strata bands in the Glass Cliffs and the cavern floors look the same as before (the rewrite is proved equal block by block in `surface_balance.py`, not seen).
- [ ] With two players near each other, one a vampire: the other sees the form at once on joining and after a dimension change; the HUD bars still move when energy changes; the Nemesis plate still appears, updates when the fight changes it, and clears when you walk away.
- [ ] With the harness off, check the game log has no `[Perf]` lines.

## Verbs, Guard spoke, Trials, tempering, grafts (22/12/2026, branch wt/verbs)

Automated (VerbsTest inside the required test): every verb's trigger and effect on live zombies; all nine glyphs; Guard spoke formulas; temper stages, sockets, attributes and recipes; graft offer/take/drop; the three trials' wards and victory; the three Ultimate Arts.

For a person, in game (none observed yet):

- [ ] Swear a tier II and a tier III doctrine on each pact; the card shows the verb line, chat explains it.
- [ ] Sprint and tap sneak: Night Step, Apex Pounce, Trip Charge fire and feel reliable; no accidental triggers when stopping.
- [ ] Stances: Moonwell and Vigil start when still, stop on a step.
- [ ] Telegraphs (overlay line, sound, particles) are readable and not noisy in a long fight.
- [ ] Order: alternate sword and crossbow; the smite arrives.
- [ ] Refuse Death against a boss blow; the 90 s rest is respected.
- [ ] Guard build against a caster boss: Grit message and sound at five stacks.
- [ ] Each Capstone Trial at 90, 95, 100: ring, slam warning, pact mechanic, death and leaving fail it, the champion's health feels right.
- [ ] Sneak and swap hands fires the Ultimate Art and does not swap items.
- [ ] Temper a sword and a chestplate on an anvil; enchantments kept; sockets accept runes.
- [ ] Kill a Nemesis; click a graft line; clan members hit harder.
- [ ] Two players on a dedicated server: verbs, trials and grafts never cross players.
## Attacks on towns (22/12/2026, branch wt/raids)

Automated: `AssaultTest` (arrival repro, gates, choices, four outcomes, recovery, prisoners, live fight, block safety, a year on three seeds). By a person:

- [ ] New world: visit towns by day and night for several days; nobody is attacked.
- [ ] Past day 12, wait near a town (or speed time) for an ultimatum: the cause, the days left and the five buttons read well; `/noctis siege` repeats them.
- [ ] Click each choice in its right and wrong place; sabotage and pay say what happened.
- [ ] Stay in the town through the assault on each side: waves, guards, no hunting by your own side, the report and the silver.
- [ ] Ignore one: the report arrives later, the town is changed (banner, burnt or occupied, prices), prisoners can be freed at the raiders' home, and the town recovers over days.
- [ ] Leave in the middle of a fight, and quit and reload during one: no stray attackers remain.
- [ ] With a claim mod or `mobGriefing false` and `raidGriefing true`: nothing protected is broken.
