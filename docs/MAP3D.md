# The 3D map: the real world in miniature

Branch `wt/minimap3d`. Owner request: the 3D world map must replicate the real world (terrain, castles, villages, what players build), not
show ready-made models, and it must be very cheap. Status words as in ATLAS.md: **implemented**, **observed** (seen in a test or a capture),
**to test**.

The older column relief is still there (option **Real blocks in 3D** off), and the flat map (quality Low) is unchanged.

## 1. From chunk to map

| Step | Class | Where it runs |
|---|---|---|
| A chunk the client received is queued (load, unload, and a slow re-look round the player) | `VoxelAtlas` | client thread |
| The block containers of the sections that matter are copied, with two heightmaps and biome tints | `VoxelCapture.snapshot`, `VoxelColors.paint` | client thread, 1 ms budget a tick |
| The copy becomes a column summary | `VoxelChunk.summarise` | one worker thread |
| Summaries are kept in memory and on disk | `VoxelStore` | client thread, disk thread |
| A tile mesh is built from the summaries | `VoxelMesh` | two worker threads |
| Upload, selection, drawing | `VoxelTiles`, `MapRenderer` | render thread |

`VoxelChunk`, `VoxelCapture`, `VoxelStore` and `VoxelMesh` have no client imports and are run by the GameTest (`VoxelMapTest`).

### The summary

For each of the 256 columns of a chunk: runs of solid blocks (from, to, colour), bottom up. Towers, walls, roofs, bridges, overhangs and
floating islands keep their shape at one block. Blocks without collision (flowers, grass, torches, signs, rails) are left out; a thin snow
layer paints the block under it.

- **Floor.** The summary starts 6 blocks under the lowest ground of the chunk (at most 96 under the highest); the land is taken to be solid
  below. In the End there is no floor.
- **Hidden stays hidden.** Air is kept only when it is open to the sky or at most 6 steps from open air inside the chunk. Caves and closed
  rooms are filled in, so the map shows nothing the player could not see from outside.
- **Roofed dimensions** (Nether, and any with a ceiling) are cut a little above the player, on a 16 block step; air under the cut is kept when
  it connects to the cut (up to 96 steps). Two chunks captured from very different heights can disagree.
- **Colour.** The mean of the block's own top texture, times the biome tint for grass, leaves and water (the biome under the point, not the
  blended one). Stored as RGB565 in a palette per chunk.

### Building shows up

No mixin and no block event: the client looks again at the 3 by 3 chunks round the player, one every 3 ticks (about 1.4 s for all nine), and
at a 13 by 13 square, one every 4 ticks (about 34 s), and at all 169 when the map opens. A summary that did not change changes nothing.

## 2. Levels of detail and meshing

A quadtree of tiles of 64 by 64 cells: cells of 1, 2, 4 and 8 blocks (tiles of 64, 128, 256 and 512 blocks). A tile is subdivided when a
block at its nearest point is bigger on screen than a threshold (2.2 pixels on Medium, 1.3 on High, divided by the **3D detail** setting).
While the four children are being built their parent stays on screen.

A coarse cell is solid when at least 3/16 of its blocks are (at least 2), so a wall one block thick survives two levels out. Only faces next to
air are built, never bottom faces; equal faces are merged (greedy meshing). Corner shading is on the finest level only, and a short shadow from
the north west on the two finest. The merged faces get their blocks back in the shader (`shaders/core/map3d`): a grain per block and, when
blocks are big on screen, a thin line between them. Quads are stored per face direction, and the renderer skips the side directions the eye
cannot see. Vertices are 16 bytes; the index buffer is the game's shared quad buffer.

## 3. Budgets and storage

| Budget | Value |
|---|---|
| Capture on the client thread | 1 ms a tick |
| Summaries in flight | 48 |
| Tile builds in flight | 6 |
| Uploads a frame | 6 tiles or 4 MB |
| Meshes on the card | 160 MB (Medium), 320 MB (High), least recently drawn freed first |
| Summaries in memory, on disk | the two settings **Terrain memory** and **Disk cache** (each applies to this store and to the flat one separately) |

Files: `noctis/atlas/<world>/<dimension>/r.<x>.<z>.nvox`, one per 32 by 32 chunks, deflated. A damaged or unknown file is ignored.
Meshes are freed 5 seconds after the map closes.

## 4. Multiplayer

Everything is made on the client from chunks the server already sent it, so there is no new packet, no extra bandwidth, and nothing
unexplored can be revealed. The flip side: the map is per player and per computer, and what others build far from you shows only when you go
there again.

## 5. Settings

**Real blocks in 3D** (`mapVoxels`, on), **3D detail** (`mapDetail`, 50 to 200%), **Quality** (Low is the flat map, the off switch for 3D).

## 6. Measured

**Observed**, preview client, scene `map3d` (generated world, render distance 16, a village, a mountain, a placed castle and a hand-like build),
one Windows machine that other builds were also using. Single run of the final code; treat differences under 1 ms as noise.

| Capture | Value |
|---|---|
| Client thread per chunk | 20 us (the first version, with blended biome colours, was 287 us) |
| Worker per chunk (summary) | 680 us |
| Summary size | 2.8 KB raw, 3.3 KB in memory, 430 bytes on disk (flat map: 55 bytes on disk) |
| 3981 explored chunks | 13 MB of memory, 1.7 MB of disk |
| Snapshots taken | 8877 for 3981 chunks (load, unload and re-looks); unchanged ones change nothing |
| Tile build (worker) | 14 to 26 ms |
| Map CPU per redraw | 0.2 to 0.6 ms |

Whole frame time while the view turns (the worst case: a still map only blits one picture). Distance 400 and 1200 blocks.

| Mode | 400: ms, triangles | 1200: ms, triangles | On the card |
|---|---|---|---|
| Old relief, Medium | 4.8, 0.27 M | 5.2 (see below) | not measured |
| Old relief, High | 5.1, 0.37 M | 8.1 (see below) | not measured |
| Real blocks, Medium | 9.3, 0.75 M | 8.0, 0.16 M | 103 MB (cap 160) |
| Real blocks, High | 10.5, 1.34 M | 7.6, 0.58 M | 140 MB (cap 320) |

So the real blocks cost about twice the old relief close in, and stay above 90 frames a second. Java heap showed no measurable difference
(about 940 MB either way). In both runs the **old relief drew almost nothing at 1200** (2 thousand triangles, two patches of land), so its
times there are not a comparison. Its mesh code was not touched here; whether `main` does the same was not checked.

Captures in `docs/gallery`: `map3d-village`, `map3d-castle` (and `map3d-old-castle`, the same view on the old relief, where the castle does not appear; it was placed by the test after the terrain was first read, so stale old samples may be part of the reason),
`map3d-build`, `map3d-build-edited` (a pyramid added after the map had seen the place), `map3d-mountain`, `map3d-overview`, `map3d-nether`,
`map3d-gehena`, `map3d-end`.

## 7. Weak points and to test

- Terrain explored before this version has no summaries: in 3D it is dark until visited again.
- A hollow that straddles a chunk edge is judged inside each chunk alone, so a deep porch or the space under a wide bridge can be filled on one side.
- The flood does not know a cave from a room: the first 6 blocks of a cave mouth are shown, a lit room deeper than 6 blocks is not.
- Water is opaque (depth shows as a darker blue).
- Glass is opaque, in the colour of its texture.
- No live update through block events: far changes wait for the re-look.
- The Nether, Gehena, the Limiar and the End were looked at once each, from one spot: not walked through, and no test of two heights in a roofed dimension.
- In the Limiar the giant canopies are what the map shows: the ground under them is hidden at close range.
- The edge of the explored land is a bare cut face.
- No real multiplayer session and no long play session yet.
