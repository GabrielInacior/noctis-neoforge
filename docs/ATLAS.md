# Compass and World Map (the Atlas)

Branch `wt/atlas`. Status per part is marked **implemented** (code exists), **observed** (seen running, a test or a capture) or **to test** (not yet seen). Nobody has played this in a long session.

The Atlas is four things that share one data source:

1. a **quest journal with tracking** (follow up to 5 quests; the Journal groups them);
2. a **compass** at the top of the screen (bearing strip, markers, off-screen arrow for the quest in focus);
3. a **world map** (key M) with a 3D relief built from what the player has already seen, and markers for what has been found;
4. a **Nemesis adapter** that puts met Nemeses on the compass and on the map.

It replaces the vanilla Locator Bar that used to sit where the experience bar is (section 2).

## 1. Quests and tracking (milestone 1, implemented)

| Piece | File | Notes |
|---|---|---|
| State per player | `AtlasData` (SavedData `noctis:atlas`) | `follow` (newest first, cap `FOLLOW` = 5), `seen`, a compact `long` set of discovered places (cap 4096), `tracked` Nemesis, one custom waypoint per dimension. No migration; the data is new. |
| Rules | `AtlasData.Entry` | `follow` refuses at 5 and moves an already followed quest to the front; `auto` follows a newly accepted quest while there is room (the pinned one first); `prune` drops finished quests; `discover` stops at the cap. All pure, so tested without a world. |
| Server glue | `AtlasServer` | One step per second per player (staggered by entity id). Login, logout, respawn and dimension events push the state. Mirrors the focus (first followed quest) into `Quests.book.pinned`, so the existing quest tracker panel and `Dialogue` auto-pin keep working unchanged. |
| Query API | `Waypoints.of(player, sites)` | The single query: quest objectives, discovered locations (when `sites`), tracked Nemesis, death site, bound bed, custom waypoint. Each `Point` has kind, icon, dimension, position, colour, radius, age, owner faction, group, id and label. |
| Wire | `AtlasNet` (registrar "1", separate from `Ledger`) | `atlas_state` (follows, groups, tracked, points, capped at 64), `atlas_sites` (full or delta: packed keys and owner bytes), `atlas_found` (the discovery line), `atlas_act` (waypoint, clear, track, untrack, resend, follow). |
| Commands | `AtlasCommand` | `/noctis follow [quest]`, `/noctis unfollow <quest>`, `/noctis atlas` (debug). |
| Journal | `JournalScreen`, `Journals` | Quests are grouped under Main story / Your pact / Faction work / Nemesis / Other; a diamond marks a followed quest; the button reads Follow / Stop following and sends the existing PIN action, which now toggles. |

Groups come from `Atlas.group`: the Nemesis flag first, then story templates (relic, funeral, masquerade) and tier 5 are the main story, then work for a clan of the player's own pact, then other factions, then the rest.

### Discovery

`AtlasServer.probe` looks every second at the structure starts referenced by the 7 by 7 loaded chunks around a player and marks a place discovered when the player is within `Atlas.FOUND_RADIUS` (48 blocks, true horizontal distance, at most 64 vertically). A place is a packed `long` (dimension 3 bits, structure type 9 bits, x and z 26 bits signed each), so 4096 places are 32 KB and travel as a long array. The Hall of Oaths never discovers anything. 97 structure types are listed in `Atlas.PLACES` (every `data/noctis/worldgen/structure/*.json` is covered by a test, plus the vanilla structures the world map should show).

## 2. The Locator Bar and the experience bar (milestone 2, implemented, observed)

**The mod never drew anything in place of the experience bar.** There are no references to the experience API in `br.noctis`. What the owner saw there is vanilla 26.1's **Locator Bar** (`LocatorBarRenderer`, sprite `hud/locator_bar_background`): `Gui.nextContextualInfoState` shows it whenever the client's waypoint manager holds any waypoint (other players, a server waypoint), except for 5 seconds after the experience changes.

What was done (`CompassHud.locator`, a `RenderGuiLayerEvent.Pre` listener): when the client has waypoints and the player is not on a jumpable mount, the two contextual-bar layers (`CONTEXTUAL_INFO_BAR_BACKGROUND` and `CONTEXTUAL_INFO_BAR`) are cancelled and the vanilla `ExperienceBarRenderer` is drawn in the background layer when the game mode has experience. So the experience bar and the level number behave as in vanilla without waypoints, and the locator never appears. Left as it was: on a horse or other jumpable mount the vanilla choice (jump bar or locator) is untouched, because the choice is private to `Gui`. **Open question for the owner:** the request can be read as "remove the bar and keep only the compass and the map". I kept the vanilla experience bar (enchanting still needs it); hiding it as well is one condition in `CompassHud.locator`.

Blood Level, Blood XP and the resource stay readable: the plate left of the hotbar (energy), the Pact Menu (K) and the Blood Web (J) as before, and a new small `Lv N` readout (gold, right of the compass strip, only with a pact).

## 3. Compass (milestone 2, implemented, observed in a client)

| Piece | File | Notes |
|---|---|---|
| Arithmetic | `CompassMath` | yaw to pixels (2 px a degree, one turn is 720 px), wrap-around, distance fade, the nearest places without allocation. No client imports, so the tests run it. |
| The strip | `CompassBake` | Ticks every 5 degrees (3, 5 and 7 px at 5, 15 and 45), big letters at the four points and two small letters at the four between, drawn from hand-made pixel fonts. One picture of 1280 by 15 px (a turn plus the widest strip), baked once per language and uploaded as a `DynamicTexture`. pt_br reads N, L, S, O (Norte, Leste, Sul, Oeste); the letters come from `noctis.ui.atlas.compass.*`. |
| Drawing | `CompassHud` | Per frame: 13 slices of the strip (six fade in, one whole, six fade out; they share one texture and batch), 13 fills for the dark band, at most 16 marker icons from one sheet, a notch at the middle. No string is built, nothing is allocated. Every 4 ticks (5 Hz) or when the data changes: the markers are read, the 3 nearest discovered places are picked, the distance text of the quest in focus is formatted, the strip is re-baked if the language changed. |
| Icons | `tools/atlas_icons.py` | 18 icons drawn from polygons at 8x and reduced: `atlas_small.png` (9 px cells, the compass) and `atlas_big.png` (15 px cells, near markers, the focus quest and the map). Near white with a dark outline, tinted by the game. Original shapes, no Bethesda art. |
| Settings | `AtlasConfig`, `AtlasMod` | `config/noctis-atlas.toml` (client only): `compass`, `compassPlace` TOP or BOTTOM, `compassWidth` 300 (160 to 560), `compassLocations` 3 (0 to 8), `discoveryLine`, and the map settings. Key `O` (Toggle Compass, rebindable) flips the compass and saves the setting. |

Rules: shown to everyone by default; hidden in any screen, with F1, when the camera is not the player (another mod's cutscene camera) or the setting is off. Markers: quests (diamond for a point, hollow for an area) in the colour of their group, the tracked Nemesis (crossed blades, fading with the age of the sighting), the nearest 3 discovered places in their faction's colour, the death site, the bed and the custom waypoint. Only the quest in focus (the first followed) clamps to the edge when it is off screen and shows its distance. Distance fades alpha down to 96/255 and swaps the icon from the 15 px to the 9 px sheet beyond 64 blocks. At the top, the strip moves under vanilla boss bars and the Nemesis plate. The line "Discovered: <place>" is drawn bottom left for 5 seconds with a fade.

Seen weak (captures `docs/gallery/atlas-compass-*.png` come with part 5): the strip is a pixel-art bar, not Skyrim's thin line with floating letters, and the icons hang under it instead of sitting on it; with clouds behind it the dark band is only just enough; at GUI scale 3 the 9 px icons are small. The Lv text sits flush against the fade at the right end.

## 4. World map (milestones 3 and 4, implemented, observed in a client)

### Data: what the map remembers

| Piece | File | Notes |
|---|---|---|
| Sample | `MapSample` | One `int` per 2 by 2 blocks: height (9 bits, -64 to 447), map colour id (6 bits, graded `MapColor` palette), water flag, water depth (8 bits), known flag, canopy flag. No block states are kept. 64 samples a chunk (8 by 8), 280 bytes with the key and the array header. |
| Capture | `MapCapture` | Reads a loaded chunk through its heightmaps (`MOTION_BLOCKING_NO_LEAVES`, `WORLD_SURFACE`), reads leaves and tree trunks as a canopy over the ground, scans a water column down to its bed. A dimension with a roof (the Nether) is scanned from the player's height. Common code with no client imports, so a GameTest runs it on a real chunk. **A bug found by the test:** `ChunkAccess.getHeight` already returns the top block, not the first free block, so the first version read everything one block low. |
| Collection | `MapAtlas` | `ChunkEvent.Load` and `Unload` on the client queue chunks (at most 4096, the oldest dropped); each tick spends at most 1 ms reading them, one chunk at least. About 46 us a chunk in the preview world. Stores are per world and per dimension, in `<game dir>/noctis/atlas/<world>/<dimension>/`. |
| Store | `MapStore` | Regions of 32 by 32 chunks. File `r.<rx>.<rz>.nmap`: magic `NMAP`, version byte, region coordinates, then a deflated body (a 1024 bit presence mask and four planes: heights as shorts, colour and flags, depth). Planes compress far better than interleaved ints. One daemon thread does all file work, so a read queued after a write of the same region sees it. A file with another magic or version, or any error, is ignored and replaced. Memory is capped (`mapCacheMb`, default 64; the least recently used regions go, dirty ones are written first) and disk is capped (`mapDiskMb`, default 128 per world; the oldest files are deleted down to 90 percent). |
| Mesh | `MapMesh` | A tile is 8 by 8 chunks (128 blocks), 64 by 64 cells at the finest detail. Vertex format `POSITION_COLOR`, 16 bytes, **absolute world x and z** (so there is no per-tile transform). Colour and light are baked: light from the north west, taken from a softened copy of the heights so the grid does not glitter, a coarse level uses the mean colour of what it covers, a vertex next to unexplored ground fades to the fog colour, skirts hide the cracks between tiles of different detail. Heights are stretched 1.7 times. Detail steps 1, 2, 4, 8 (cells of 2, 4, 8, 16 blocks): 4485, 1221, 357 and 117 vertices. Built on the worker thread from a snapshot of the chunk arrays. |
| Flat picture | `MapFlat` | 64 by 64 ARGB per tile (16 KB), same colours and light; used by the flat mode and by LOW quality. |
| Tiles on the card | `MapTiles` | One worker thread builds (a priority queue, nearest first, at most 5 in flight), at most 2 uploads a frame on the render thread, a hard cap on tiles (LOW 420 flat pictures, MEDIUM 260, HIGH 380 meshes) with least-recently-drawn eviction, and everything freed 100 ticks after the screen closes. `GpuBuffer` objects are closed on eviction. |

### Screen

`MapScreen` (key `M`, `key.noctis.map`, rebindable; the Hall of Oaths shows a line instead) and `MapRenderer`:

- The relief is drawn by a `PictureInPictureRenderer` into the screen's picture-in-picture target. It uses its own pipeline (`position_color` shaders, triangles, depth test and **depth write**, no culling) registered through `RegisterRenderPipelinesEvent`, a perspective projection and the orbit camera of `MapCamera`. One `drawIndexed` per visible tile, tiles frustum-culled with JOML `FrustumIntersection` against their height bounds, detail chosen from the real pixel size of a tile (GUI pixels times the GUI scale), nearest tiles first up to a cap (150, 220 at HIGH). When the camera, the size and the tiles are unchanged the previous picture is blitted again (`textureIsReadyToBlit`), so a still map costs one textured quad.
- Camera: drag with the left button turns and tilts, right button or `WASD` pans, wheel zooms, `T` toggles top-down, `Q` and `E` turn in steps, `R` recentres, `C` clears the waypoint, `F` toggles the flat mode, `1` to `5` or the tabs choose Overworld, Threshold, Nether, End and Gehena (each keeps its own view). A click without a drag casts a ray against the height field (`MapCamera.pick`) and sends a `WAYPOINT` act: the waypoint shows on the compass and on the map, clicking it clears it.
- Markers are projected on the CPU (`MapCamera.project`), so they stay crisp at any zoom and cost a few dozen multiplications: places in the colour of the faction that held them when found, the seat of an Elder in the Elder's own colour (`Bloodline.LINES[...].hue()`), quest diamonds and areas in their group colour, the tracked Nemesis with its fading mark and a dashed ring on the ground, the player's arrow turned by the heading, the death site, the bed, the custom waypoint. The nearest marker under the cursor gets a halo and a tooltip with its name and holder.
- Fog of war is the data itself: ground never seen is not in the store, so it is drawn in the fog colour, and its edge is softened.
- Quality (`mapQuality` in `config/noctis-atlas.toml`): LOW is the flat map (no 3D, one 16 KB picture per tile), MEDIUM is the relief with detail 2 or coarser (a 4 block grid at best), HIGH goes down to 2 blocks.
- Closing the screen by any route (`removed()`) starts a 100 tick clock. After it the worker is stopped and every buffer is freed. With nothing opened ever, the client tick runs one null check.

Not done: fast travel (out of scope on purpose), a texture on the relief (the colour is per vertex, so at a distance forests become a green wash and at the finest grid they are blocky), water that animates, rivers and roads as lines, a legend, map notes.

## 5. Nemesis integration (milestone 5, to do)

## 6. Numbers (milestone 5, to do)
