# Compass and World Map (the Atlas)

Branch `wt/atlas`. Status per part is marked **implemented** (code exists), **observed** (seen running, a test or a capture) or **to test** (not yet seen). Nobody has played this in a long session.

The Atlas is five things that share one data source:

1. a **quest journal with tracking** (follow up to 5 quests; the Journal groups them);
2. a **compass** at the top of the screen (bearing strip, markers, off-screen arrow for the quest in focus);
3. a **world map** (key M) made of blocks, built from what the player has already seen, with fog of war, waypoints, filters and a quest panel;
4. **waypoints** the player places (on the map, with a key, and automatically where they die), shown on the map, on the compass and floating in the world;
5. a **Nemesis adapter** that puts met Nemeses on the compass and on the map.

It replaces the vanilla Locator Bar that used to sit where the experience bar is (section 2).

## 1. Quests and tracking (implemented)

| Piece | File | Notes |
|---|---|---|
| State per player | `AtlasData` (SavedData `noctis:atlas`) | `follow` (newest first, cap `FOLLOW` = 5), `seen`, a compact `long` set of discovered places (cap 4096), `tracked` Nemesis, and the waypoints (`marks`, section 7). No migration; the data is new. |
| Rules | `AtlasData.Entry` | `follow` refuses at 5 and moves an already followed quest to the front; `auto` follows a newly accepted quest while there is room (the pinned one first); `prune` drops finished quests; `discover` stops at the cap. All pure, so tested without a world. |
| Server glue | `AtlasServer` | One step per second per player (staggered by entity id). Login, logout, respawn and dimension events push the state. Mirrors the focus (first followed quest) into `Quests.book.pinned`, so the existing quest tracker panel and `Dialogue` auto-pin keep working unchanged. |
| Query API | `Waypoints.of(player, sites)` | The single query: quest objectives (the followed ones first, then up to `MORE` = 12 other live quests for the map), discovered locations (when `sites`), tracked Nemesis, bed. Each `Point` has kind, icon, dimension, position, colour, radius, age, owner faction, group, id and label. The player's own waypoints are not here: they are `Marks` and travel on their own. |
| Wire | `AtlasNet` (registered from the `Ledger` registrar, network version "17", with `PlaceNet`, `MightNet` and the others) | `atlas_state` (follows, the live quests with title, sub line and ready flag, tracked, points, capped at 64), `atlas_sites` (full or delta: packed keys and owner bytes), `atlas_found` (the discovery line), `atlas_marks` (the whole waypoint list, server to client), `atlas_mark_act` (add, here, edit, show, delete), `atlas_act` (track, untrack, resend, follow). |
| Commands | `AtlasCommand` | `/noctis follow [quest]`, `/noctis unfollow <quest>`, `/noctis atlas` (debug). |
| Journal | `JournalScreen`, `Journals` | Quests are grouped under Main story / Your pact / Faction work / Nemesis / Other; a diamond marks a followed quest; the button reads Follow / Stop following and sends the existing PIN action, which now toggles. The map has its own Quests panel (section 4). |

Groups come from `Atlas.group`: the Nemesis flag first, then story templates (relic, funeral, masquerade) and tier 5 are the main story, then work for a clan of the player's own pact, then other factions, then the rest.

The network registrar is **"17"** after the merge with main (main was at "16": dialogue, Nemesis, realm, place names, Might). `AtlasNet` no longer has a registrar of its own: `Ledger.register` calls `AtlasNet.register(r)` beside `DialogueNet`, `NemesisNet`, `RealmNet`, `PlaceNet` and `MightNet`, so the mod has one registrar and one number (a second registrar with a different version was a latent mismatch risk).

### Discovery

Two systems discover places: the Atlas probe (below) and the registry of names (`PlaceNames.discover`, docs/PLACE_NAMES.md, which shows the title). **They agree** (21/12/2026): when the probe finds a structure it calls `PlaceNames.discoverAt` for the nearest place of that structure id within 160 blocks (the title, the Gazetteer page and the `PlaceNet` message follow exactly as if the player had walked up to it); when the registry discovers a place `AtlasServer.named` adds it to the Atlas list, so the compass and the map have it too. `AtlasData.Entry.discover` refuses a second place of the same type within 128 blocks of one already found, because the probe centres a structure on its bounding box and the registry on its settlement centre, so the same structure could otherwise be listed twice. On the client `AtlasPlaces.merge` (section 4, "Names") joins the two lists, so a place found by either source is one marker.

`AtlasServer.probe` looks every second at the structure starts referenced by the 7 by 7 loaded chunks around a player and marks a place discovered when the player is within `Atlas.FOUND_RADIUS` (48 blocks, true horizontal distance, at most 64 vertically). A place is a packed `long` (dimension 3 bits, structure type 9 bits, x and z 26 bits signed each), so 4096 places are 32 KB and travel as a long array. The Hall of Oaths never discovers anything. 97 structure types are listed in `Atlas.PLACES` (every `data/noctis/worldgen/structure/*.json` is covered by a test, plus the vanilla structures the world map should show).

## 2. The Locator Bar and the experience bar (implemented, observed)

**The mod never drew anything in place of the experience bar.** What the owner saw there is vanilla 26.1's **Locator Bar** (`LocatorBarRenderer`, sprite `hud/locator_bar_background`): `Gui.nextContextualInfoState` shows it whenever the client's waypoint manager holds any waypoint (other players, a server waypoint), except for 5 seconds after the experience changes.

What was found in the review (21/12/2026), read from the game jar (`javap -c net.minecraft.client.gui.Gui`): vanilla draws the contextual bar in three layers, `CONTEXTUAL_INFO_BAR_BACKGROUND` (the empty bar), `EXPERIENCE_LEVEL` (the green number, only with experience and a level above 0) and `CONTEXTUAL_INFO_BAR` (the fill, or the locator's waypoints). The first version cancelled the background and the fill and drew only the experience *background*, so an empty experience bar was drawn for good with the vanilla level number floating over it. `nextContextualInfoState` is: a jumpable mount first; with waypoints, the experience bar for five seconds after the experience changed (`willPrioritizeExperienceInfo`), else the locator; without waypoints, the experience bar.

What is decided now (`CompassHud.locator`, one `RenderGuiLayerEvent.Pre` listener on those three layers), following the owner's wording ("remove what sits where the experience bar is; leave only the Skyrim compass and the map"):

- **The locator is always gone.** With waypoints in the client and the locator showing, all three layers are cancelled: no bar, no floating number.
- **The experience bar still flashes** for the five seconds after the experience changes (vanilla's own rule, read with one `MethodHandle` on the private `willPrioritizeExperienceInfo`): bar, fill and number together as vanilla draws them. If the reflection ever fails (a different game version) the number is hidden with the bar and the bar never flashes.
- **A mount** (horse, anything jumpable) keeps vanilla's choice untouched.
- **Without waypoints** (single player) vanilla keeps its permanent experience bar, because nothing replaced it there.
- **The setting `hideExperienceBar`** (`noctis-atlas.toml`, default false) hides the bar and the number in every case, for an owner who wants the compass and the map only. It is a setting and not the default because enchanting and anvils read the level from that number and the owner's sentence can be read either way; the default is the reading that loses nothing.

Blood Level, Blood XP and the resource stay readable: the plate left of the hotbar (energy), the Pact Menu (K) and the Blood Web (J) as before, and a small `Lv N` readout (gold, right of the compass strip, only with a pact).

## 3. Compass (implemented, observed in a client)

| Piece | File | Notes |
|---|---|---|
| Arithmetic | `CompassMath` | yaw to pixels (2 px a degree, one turn is 720 px), wrap-around, distance fade, the nearest places without allocation. No client imports, so the tests run it. |
| The strip | `CompassBake` | Ticks every 5 degrees (3, 5 and 7 px at 5, 15 and 45), big letters at the four points and two small letters at the four between, drawn from hand-made pixel fonts. One picture of 1280 by 15 px (a turn plus the widest strip), baked once per language and uploaded as a `DynamicTexture`. pt_br reads N, L, S, O (Norte, Leste, Sul, Oeste); the letters come from `noctis.ui.atlas.compass.*`. |
| Drawing | `CompassHud` | Per frame: 13 slices of the strip (six fade in, one whole, six fade out; they share one texture and batch), 13 fills for the dark band, at most 16 marker icons from one sheet, a notch at the middle. No string is built, nothing is allocated. Every 4 ticks (5 Hz) or when the data changes: the markers are read and filtered, the 3 nearest discovered places and the 4 nearest waypoints are picked, the distance text of the quest in focus is formatted, the strip is re-baked if the language changed. |
| Icons | `tools/atlas_icons.py` | 29 icons drawn from polygons at 8x and reduced: `atlas_small.png` (9 px cells, the compass and the lists) and `atlas_big.png` (15 px cells, near markers, the focus quest and the map). Near white with a dark outline, tinted by the game. Original shapes, no Bethesda art. The 11 waypoint icons (star, home, pickaxe, sword, tree, gem, chest, anchor, cross, drop, heart) share the sheets. |
| Settings | `AtlasConfig`, `AtlasMod` | `config/noctis-atlas.toml` (client only): `compass`, `compassPlace` TOP or BOTTOM, `compassWidth` 300 (160 to 560), `compassLocations` 3 (0 to 8), `discoveryLine`, `worldMarks`, `worldMarksMax`, and the map settings (quality, memory, disk, hints, panel, filters). Key `O` (Toggle Compass, rebindable) flips the compass and saves the setting. |

Rules: shown to everyone by default; hidden in any screen, with F1, when the camera is not the player (another mod's cutscene camera) or the setting is off. Markers: the followed quests (diamond for a point, hollow for an area) in the colour of their group, the tracked Nemesis (crossed blades, fading with the age of the sighting), the nearest 3 discovered places in their faction's colour, the nearest 4 waypoints (with their colour and icon) and the death mark and bed. **The compass answers to the same filters as the map** (`AtlasFilter`, section 8): a kind of place or a waypoint colour switched off on the map is also gone from the strip (the layer switches of the map, such as "Markers", do not hide the strip). Only the quest in focus (the first followed) clamps to the edge when it is off screen and shows its distance. Distance fades alpha down to 96/255 and swaps the icon from the 15 px to the 9 px sheet beyond 64 blocks. At the top, the strip moves under vanilla boss bars and the Nemesis plate. The line "Discovered: <place>" is drawn bottom left for 5 seconds with a fade.

## 4. World map (implemented, observed in a client)

### Data: what the map remembers

| Piece | File | Notes |
|---|---|---|
| Sample | `MapSample` | One `int` per 2 by 2 blocks: height (9 bits, -64 to 447), map colour id (6 bits, graded `MapColor` palette), water flag, water depth (8 bits), known flag, canopy flag. No block states are kept. 64 samples a chunk (8 by 8), 280 bytes with the key and the array header. |
| Capture | `MapCapture` | Reads a loaded chunk through its heightmaps (`MOTION_BLOCKING_NO_LEAVES`, `WORLD_SURFACE`), reads leaves and tree trunks as a canopy over the ground, scans a water column down to its bed. A dimension with a roof (the Nether) is scanned from the player's height. Common code with no client imports, so a GameTest runs it on a real chunk. **A bug found by the test:** `ChunkAccess.getHeight` already returns the top block, not the first free block, so the first version read everything one block low. |
| Collection | `MapAtlas` | `ChunkEvent.Load` and `Unload` on the client queue chunks (at most 4096, the oldest dropped); each tick spends at most 1 ms reading them, one chunk at least. About 46 us a chunk in the preview world. Stores are per world and per dimension, in `<game dir>/noctis/atlas/<world>/<dimension>/`. |
| Store | `MapStore` | Regions of 32 by 32 chunks. File `r.<rx>.<rz>.nmap`: magic `NMAP`, version byte, region coordinates, then a deflated body (a 1024 bit presence mask and four planes: heights as shorts, colour and flags, depth). One daemon thread does all file work, so a read queued after a write of the same region sees it. A file with another magic or version, or any error, is ignored and replaced. Memory is capped (`mapCacheMb`, default 64; the least recently used regions go, dirty ones are written first) and disk is capped (`mapDiskMb`, default 128 per world; the oldest files are deleted down to 90 percent). |
| Flat picture | `MapFlat` | 64 by 64 ARGB per tile (16 KB), same colours and light; used by the flat mode and by LOW quality. |
| Tiles on the card | `MapTiles` | One worker thread builds (a priority queue, nearest first, at most 5 in flight), at most 2 uploads a frame on the render thread, a hard cap on tiles (LOW 420 flat pictures, MEDIUM 260, HIGH 380 meshes) with least-recently-drawn eviction, and everything freed 100 ticks after the screen closes (not while another map screen is open: a map that replaces another keeps the card). `GpuBuffer` objects are closed on eviction. |

### The block mesh (`MapMesh`)

The first version of the 3D map was a smooth surface (one vertex per lattice point). The owner asked for **blocks, because it is a Minecraft map**, and the smooth version read as a clay model, so it was replaced. The relief is now a **voxel heightfield**, with no block entity, no model and no texture:

- A tile is 8 by 8 chunks (128 blocks), a lattice of 64 by 64 cells of two blocks. The level of detail `step` (1, 2, 4, 8) is how many cells make one **column**: 2, 4, 8 or 16 blocks wide. Every column is one flat top at a whole-block height with the colour of its surface block; where the next column is lower, the higher column draws the **wall** between them (a lip of one block in the surface colour, then the layer under it: dirt under grass, sandstone under sand, darkening toward the foot). So the land is made of terraces and steps, like the world it shows.
- Light is baked into the vertex colours: the tops from above, the four walls from the north west (west and north bright, east and south dark), the corners of a top that touch a taller column are shaded (ambient occlusion), and every column differs from its neighbour by a few percent so a field reads as blocks and not as a flat paint.
- **Trees are small cubes**: a 4 or 5 block cube on the ground at the fine detail (steps 1 and 2), a raised 4 block column at the coarse detail. High ground is snow-capped (the Overworld above Y 158).
- **Water** is a flat translucent sheet over its bed (a second index range, drawn after the land with blending and no depth write); where the water is deeper than 10 blocks the sheet is opaque, so the sea does not hide its floor in the distance.
- The edge of the explored land drops 24 blocks like a slab of earth, and the seam between two tiles reaches 3 blocks below the neighbour, so tiles of different detail never show a crack.
- Vertices are the vanilla `POSITION_COLOR` format (16 bytes, absolute world x and z so a tile has no transform of its own) and indices are `int` (a dense forest tile passes 65 535 vertices). The relief is stretched 1.35 times vertically in the picture (`EXAGGERATION`).
- A new tile **rises out of the dark** in 420 ms (a per-tile scale and fade, computed before the render pass opens): the fog of war lifts with an animation, and the screen keeps rendering only while a tile is rising.

Disk and memory are unchanged by this: the cache is the 2-block samples, the blocks are only how they are drawn.

### Screen

`MapScreen` (key `M`, `key.noctis.map`, rebindable; the Hall of Oaths shows a line instead) and `MapRenderer`:

- The relief is drawn by a `PictureInPictureRenderer` into the screen's picture-in-picture target. It uses two pipelines of its own (`position_color` shaders, triangles, depth test, no culling; the second blends and does not write depth, for the water), registered through `RegisterRenderPipelinesEvent`, a perspective projection and the orbit camera of `MapCamera`. At most two `drawIndexed` per visible tile (land, water), tiles frustum-culled against their height bounds, detail chosen from the real pixel size of a tile (GUI pixels times the GUI scale), nearest tiles first up to a cap (150, 220 at HIGH). When the camera, the size and the tiles are unchanged the previous picture is blitted again, so a still map costs one textured quad.
- Camera: drag with the left button turns and tilts, **with inertia** (the map keeps turning a little and slows down), right button or the arrow keys pans (also with inertia), the wheel and `+` `-` zoom (smoothly, towards a target), `T` toggles the top view, `A` and `D` turn in steps, `R` flies back to the player, `F` toggles the flat mode, `1` to `5` or the tabs choose Overworld, Threshold, Nether, End and Gehena (each keeps its own view). Clicking a quest or a waypoint in a list flies the map to it.
- Markers are projected on the CPU (`MapCamera.project`), so they stay crisp at any zoom: places in the colour of the faction that held them when found, the seat of an Elder in the Elder's own colour, quest diamonds and areas in their group colour, the tracked Nemesis with its fading mark and a dashed ring on the ground, the waypoints with their icon and colour, the death mark, the bed, and the player's arrow turned by the heading. Names: see "Names" and "Label declutter" below. The marker under the cursor gets a halo and a **tooltip** with its name, who holds it, its distance, whether it is followed and the hint "Click for more".
- The chrome (all immediate mode, so a layout change cannot leave a dead button): the five world tabs at the top (their width follows the text, so pt_br fits), a search box, a rail of buttons on the left (Quests Q, Filters G, Waypoints W, Legend L, then centre on me R, relief or flat F, top view T, waypoint here B), the side panel, at the bottom the coordinates of the ground under the mouse with its height, the biome (when the chunk is loaded) and the world, the scale ruler (a round number of blocks) and the zoom buttons, a line of hints (`H` hides it) and a toast line. The frame is aged parchment with a drop shadow, the panels are dark glass with the parchment accent, the buttons use the game's own `UiKit` frames in the player's pact colour. The unknown is a dusk-brown haze with drifting bands of fog.
- **Names** (21/12/2026): every discovered place is drawn with the proper name from the registry of names, e.g. "Castle Vharndale of the Ashen Court" (`PlaceNames.Place.full()`), the type noun as the tooltip's second line ("A castle of the night courts"), the icon of its kind and the colour of the house that holds it (the owner the probe saw; for a place only the registry knows the colour of its culture). `AtlasPlaces.merge` (pure, tested) joins the Atlas list (`siteKeys`) and `PlaceNet.places()`: a named place matches the nearest Atlas place of the same structure id and dimension within `max(128, radius + 64)` blocks (nearest pairs first, one name per place); an Atlas place with no name keeps the name of its type; a named place the Atlas does not list (a desert temple, a ruined portal) is added with an icon from its registry kind (`AtlasPlaces.kindOf`). The merged list is rebuilt only when either source changes (`AtlasClient.places()`). Nothing the player has not discovered is ever in either list, so the fog of war holds.
- **Label declutter:** names go on a dark plate; they are candidates by rank (`AtlasPlaces.rank`: followed quest 100, Nemesis 90, waypoint 80, castle 68, town 66, boss arena 64, dungeon 52, camp 44-46, shrine or ruin 38, vanilla place 30), only the ranks of 62 and over when the camera is far (over 620 blocks relief, 900 flat), 44 and over at medium range, all near; they are sorted by rank then by nearness to the middle of the screen and placed one by one on the right of the icon, else the left, else above; a name that would overprint one already placed, or sit under a panel, is not drawn. The marker under the pointer always gets its name, on top. At most 18 names. Replaces the first-come 14.
- Quality (`mapQuality`): LOW is the flat map (no 3D, one 16 KB picture per tile), MEDIUM is the relief with detail 2 or coarser (a 4 block column at best), HIGH goes down to 2 blocks.
- Closing the screen by any route (`removed()`) starts a 100 tick clock. After it the worker is stopped and every buffer is freed. With nothing opened ever, the client tick runs one null check.

**Screen changes of the review (21/12/2026):** the hint line is one short line that always fits ("H: all keys" at the narrowest) and **H or F1 opens an overlay with every key** (wheel scrolls it, any key or click closes it; Shift+H shows or hides the hint line); the Restore button of the filters is pinned to the foot of the panel outside the scrolling list, and the panel grows up to 250 px on a big window; a quest title or line that does not fit is cut with an ellipsis and **scrolls while the pointer is on its row**; the Legend panel has a **Buttons** section with the glyph and the name of the eight buttons of the rail and the toolbar (the four under the rail, the ones the reviewer could not identify, also have a tooltip each); water is smooth (the ripple that was twice the grain of the land is gone and the shallow sheet is more opaque, so shallows and deeps meet without patches).

**Tile back-off (`TileRetry`):** a bake or an upload that fails used to clear the tile's pending mark, so the next frame asked for the same tile again, for ever. A failure now waits 30 frames, then 60, 120 and so on up to 1920; after 6 failures in a row the tile is left alone until the terrain under it changes (one more try per new version of the data); a success forgets it. The pass that drops tiles over the cap no longer copies and sorts every tile every frame: it runs when the tile count changed or every 30 frames, on a list it reuses. Both rules are pure and tested (`AtlasPlacesTest`).

Not done: fast travel (out of scope on purpose), a texture on the blocks (the colour is per vertex), water that animates, rivers and roads as lines, sharing waypoints with other players, ore or structure icons discovered by mining, map notes.

## 5. Nemesis integration (implemented)

`AtlasNemesis` reads the Nemesis record read-only: a met Nemesis is a marker where it was last seen, with an uncertainty ring that grows with the age of the sighting (`uncertainty(age)`) and an alpha that falls with it. The Track button of the dossier and the map's menu (click a Nemesis marker: Track on the compass, Stop tracking) send `TRACK` and `UNTRACK`; the server accepts only a Nemesis the player has met and never writes to the Nemesis data (a test checks that the record is untouched). Only the tracked one is on the compass.

## 6. Images

In `docs/gallery`: `atlas-map-relief.png` (low angle block relief), `atlas-map-top-grid.png` (top view with the grid), `atlas-map-quests.png`, `atlas-map-filters.png`, `atlas-map-waypoints.png`, `atlas-map-editor.png`, `atlas-map-pt-quests.png` (Brazilian Portuguese), `atlas-map-gui-scale-1.png`, `atlas-compass-world-markers.png` (compass and the in-world markers). All are real captures from the preview client.

## 7. Waypoints (implemented, observed)

| Piece | File | Notes |
|---|---|---|
| Model and rules | `Marks` | A `Mark` is id, name, dimension, x, y, z, colour index (12), icon index (12), shown, auto. At most `CAP` = 64 per player, a name of at most `NAME` = 24 characters (control characters and `§` codes are dropped, spaces collapsed), a refusal when another waypoint of the same world lies within `APART` = 3 blocks, a refusal outside the real dimensions (not the Hall of Oaths) and outside +-29 999 999 blocks. Pure functions on a list, so tested without a world. |
| Storage | `AtlasData.Entry.marks` | Saved per player on the server in the Atlas file, every field validated again on load. A name left blank is blank in the data and shown as "Waypoint N" in the player's language. |
| Server | `AtlasServer.mark`, `AtlasServer.died` | One request, five operations (`ADD` at a position the client names, `HERE` at the player's own server-side position, `EDIT`, `SHOW`, `DELETE`), each checked in `Marks`. **Anti-spam:** at most 8 changes a second per player (a window that restarts); a refused change tells the player why in one chat line (the cap, a waypoint here already). **Death:** `LivingDeathEvent` puts one automatic waypoint (a skull) where the player fell, replacing the last one; the player can hide it, and hiding is remembered. |
| Client | `AtlasClient.marks`, `MapScreen`, `CompassHud`, `WorldMarks` | The list arrives whole at login and after every change. On the map: click bare ground for the editor (name, 12 colours, 12 icons, Place), right-click for a menu, the Waypoints panel lists them with distance, an eye to hide and a right-click menu to edit, hide or delete. Key `B` (`key.noctis.waypoint`, rebindable) drops one at the player's position from anywhere. |
| In the world | `WorldMarks` | A HUD layer, not world geometry. The nearest `worldMarksMax` (6 by default, at most 12) waypoints, plus the place of the followed quest, are projected with the **game camera** (`Camera.position`, `xRot`, `yRot`, `getFov`, so third person and the front view work and the field of view includes sprint and potion effects): an icon floating three blocks over the spot and a thin gradient beam. **Occlusion** (21/12/2026): five times a second each marker's line of sight to the camera is tested with one `Level.clip` (collider shapes, no fluids) for markers within 200 blocks; a marker with a block between it and the camera (the ray stops more than 2.5 blocks short of the icon) is not drawn. Beyond 200 blocks the world is not loaded and no test is possible, so those markers are drawn but fade from 250 blocks (whole) to 1500 blocks (a quarter of the opacity). The name and distance are written **below** the icon, on a dark plate that also covers the beam, for the one marker nearest the middle of the view only (the others stay clean); markers never draw above the compass strip (the strip's room is kept, boss bars and the Nemesis plate included). Off with `worldMarks = false`. |

The data model already carries what sharing would need (a stable id per mark, per player storage), but nothing is shared: no command, no packet.

## 8. Filters (implemented, observed)

`AtlasFilter` is one 64-bit word kept in the client settings (`filters`). Bits 0 to 12 are the categories, 16 to 20 the layers, 24 to 35 the twelve waypoint colours. The default shows everything except the grid, "every quest" and "only explored ground". The pure rules (no client imports, tested):

- **Places** pass when their kind is on (towns and strongholds, bosses, dungeons and crypts, ruins and shrines, other places, which are the vanilla structures) **and** the realm of the house that holds them is on (vampire, werewolf, hunter, from `WorldBrain.bloc`; a place nobody holds belongs to no realm).
- **Quests**: the followed ones always, the others when "every quest" is on. **Nemeses**, **where you fell and your bed**, **waypoints** (all, and each of the twelve colours; right-click a colour to keep only that one).
- **Only markers on explored ground**, and the **name search** (every word of the query must be in the name or the line under it).
- **Layers**: terrain, markers, names, grid (dotted lines on the ground every 16, 128 or 512 blocks by the zoom), fog.

The Filters button shows how many switches differ from the default. "Restore the defaults" resets all. The compass reads the same word.

## 9. Quest panel and legend

The Quests panel lists every live quest by group (Main story, Your pact, Faction work, Nemesis, Other) with its title, the line under it (the current objective, or who to return to), its distance in this world or the name of the world it is in, a pin that follows and unfollows it (a followed one is gold) and a green title when it is ready to hand in. Click the title to fly the map to its place; right-click for Follow and Centre. A quest with no place on the map says so. The Legend panel explains every icon and lists the keys (the same list is in the Guide, page "Compass, Journal and World Map").

## 10. Numbers

All numbers are **observed**, on one loaded development machine (other Gradle builds and clients were running), in the preview world (natural terrain, seed 7). Two sources: the GameTest `AtlasBench` lines (arithmetic, synthetic rough terrain) and the capture client (`-PnoctisShowcase=atlasbench`, lines `NOCTIS ATLAS ...`). The capture client renders at 30 frames a second (about 33.5 ms a frame, the preview's own limit), so **frame time is not a measure of the map**; the counters below are.

| What | Number |
|---|---|
| Block mesh of one tile (128 by 128 blocks, synthetic rough terrain, worker thread) | step 1: 2.60 ms, 56 016 vertices, 28 008 triangles, 1203 KB; step 2: 0.78 ms, 15 220 vertices, 326 KB; step 4: 0.31 ms, 4 488 vertices, 96 KB; step 8: 0.20 ms, 1 104 vertices, 23 KB; flat picture 0.56 ms, 16 KB |
| Same, real terrain in the client | MEDIUM 1.31 ms a tile on the worker, HIGH 0.92 ms, LOW (flat) 2.88 ms (all cold, first tiles included) |
| Smooth mesh it replaced (kept for comparison) | step 1: 0.85 ms, 4 485 vertices. The blocks cost more vertices (a wall and a cube per column) and more worker time, for a picture that reads as Minecraft |
| Draw, CPU side | MEDIUM 0.26 ms and HIGH 0.30 ms a render of the map picture, 37 to 38 draw calls (land and water per visible tile), 52 000 triangles at MEDIUM and 89 000 at HIGH, of 529 tiles considered 459 culled. A still map blits the last picture (one quad) |
| Tiles | cap 420 flat (LOW), 260 (MEDIUM), 380 meshes (HIGH). Observed: 69 to 169 tiles, 21 to 24 ready (the rest unexplored and drawn as nothing), 2.2 MB on the card at MEDIUM, 4.0 MB at HIGH (15 MB uploaded in total over the run, tiles come and go), 0.4 MB at LOW |
| Memory held | 280 bytes per explored chunk (about 1 MB a square kilometre); the Java heap kept after a full collection with the map open: LOW +3.7 MB, MEDIUM +0.5 MB, HIGH +3.9 MB; **after closing: +0.4 MB** (the 100 tick sweep frees every buffer, `resident=false`) |
| Disk | 70 bytes a chunk on synthetic rough terrain; **32 to 37 bytes a chunk on a real world** (557 chunks = 21 KB), so a square kilometre explored is about 9 MB at worst. A full region of 1024 chunks: encode and write 0.7 ms on the disk thread, read and decode 13 ms |
| Collecting chunks | 46 us a chunk in the preview world; the queue spends at most 1 ms a tick. Reading 960 chunks back from disk: 37.6 us each |
| Idle cost with the map closed | **55 to 77 ns a tick** (one null check, the capture step, the free check; the sweep every 20th tick included) |
| Compass (steady state) | 0.8 to 2.6 us a frame for the whole layer with 16 markers, **no allocation** (0.0 bytes), while the map is open (the capture client measures the layer there). Cold, in the first seconds with JIT not warmed up and 26 refreshes: 140 us a frame and 13 KB a frame, refresh 290 us; the GameTest, warmed up, measured 488 ns arithmetic for 16 markers, refresh 5.6 us for 3 of 4096 places, strip bake 56 us (75 KB, once per language) |
| World markers | 41 us a frame cold (the same first five seconds, including the refresh five times a second); no steady-state figure was taken |

Not measured: a long session, a big explored world (several hundred square kilometres, where the disk cap and the memory cap start to evict), a low-end GPU or integrated graphics, multiplayer latency of the waypoint packets.

## 11. What is weak or unverified

- **Nobody has played this for a real session.** Everything above was checked in the GameTest and in a capture client that flies a scripted ring; no human has dragged the map, typed in the search box for a quarter of an hour, or placed 64 waypoints.
- **The Locator Bar reading.** I removed the vanilla Locator Bar and kept the vanilla experience bar and level. If the owner wants the experience bar gone too, that is one condition in `CompassHud.locator`, but then enchanting and anvils lose their level read-out unless something else shows it.
- **World markers are a HUD projection, not world geometry.** The camera is approximated with the player's view angles and `options.fov()`; third person is ignored (the layer is off there), a wide FOV or a mod that changes the projection will place them off by some pixels, and a marker is not hidden by terrain (no depth test). In the capture the marker sat in the sky above the horizon because the test waypoints are at ground height far away; a close-up at ground level was not captured.
- **Compass numbers are not steady-state for the first seconds** (see section 10); the 13 KB a frame seen cold was not reproduced warmed up, but I did not run a long warm profile either.
- **Block map weak spots seen in captures:** names crowd a dense view (14 labels fit but still clutter near a town), water shows light noisy patches where the translucent sheet meets the opaque deep water, a tile that is still rising can look like a veil over the terrain for a fraction of a second, and the hint bar drops to its shortest form at GUI scale 3.
- **Untested:** multiplayer (two players, a dedicated server with the 8 changes a second limit under real latency), resource pack reload while the map is open, a very narrow window, GUI scale 1 with pt_br in the Filters panel (scale 1 was captured in English only), a world with 100 000 chunks explored, the disk and memory caps evicting, Nether and End relief in the capture client (the code path is the same, no capture was looked at), other mods that add a screen over the map.
- **Failure found late and fixed:** tiles with nothing explored were uploaded as zero-size buffers and threw in the render thread (353 failed uploads in one capture run); they now draw nothing and the counter reads 0. `MapTiles.lastError` keeps the last error text for the logs.
- **Not done:** fast travel (on purpose), block textures on the map, animated water, sharing waypoints with other players, rivers and roads as lines, map notes.
