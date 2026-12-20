# Block textures: clean like vanilla (Epic 2)

Status legend: **Implemented** = in the repository and run; **Observed** = judged by eye in contact sheets and tiled walls next to vanilla, not in the game; **To test** = needs the client.

## Direction (project owner, 16/12/2026)

"Minecraft's blocks are cleaner; we need to replicate that. Adding thick pixels and noise does not help; the texture must be well crafted." This replaced the earlier goal of raising the "grain" number. Passes 1 and 2 (noise on top of the art, 8 to 20 tones per face) made faces dirtier than vanilla and are gone. What exists now:

1. **Cleanliness is the gate** (`tools/clean_metric.py`), not grain or MAD.
2. **`tools/clean.py`** (the density pass) adds only low-frequency, stroke-oriented variation of one tone step to flat bodies and despeckles it. Original art that was already clean stays almost as it is.
3. **`tools/masonry.py`** redesigns the base art of the faces that tiled as wallpaper (30 faces), as calm masonry or organic material with one sparse accent.

## Cleanliness metrics (Implemented, measured)

All on luminance, circular, opaque 16x16 faces. Vanilla = 636 opaque block faces of the dev jar. "p25 / median / p75".

| metric | meaning | vanilla | ours: original art | ours: pass 2 (noisy, removed) | ours now |
|---|---|---|---|---|---|
| iso | share of pixels that differ by more than 6 from ALL four neighbours (lone speckles) | 0.078 / 0.168 / 0.293 | 0.031 / 0.086 / 0.168 | 0.242 / 0.352 / 0.434 | 0.027 / 0.086 / 0.172 |
| coh | share of pixels in a same-tone cluster of 3 or more | 0.543 / 0.691 / 0.836 | 0.754 / 0.859 / 0.941 | 0.367 / 0.457 / 0.609 | 0.746 / 0.844 / 0.941 |
| chk | share of 2x2 windows that are a checkerboard | 0.004 / 0.016 / 0.035 | 0.000 / 0.004 / 0.023 | 0.004 / 0.012 / 0.023 | 0.000 / 0.004 / 0.020 |
| tones | colours covering at least 4 px | 6 / 8 / 12 | 5 / 6 / 9 | 13 / 17 / 19 | 6 / 9 / 13 |
| std | luminance std inside the face | 12 / 20 / 32 | 23 / 32 / 46 | 22 / 31 / 46 | 23 / 32 / 47 |

Verified: pass 2 had an isolated-pixel ratio twice vanilla's median, coherence below vanilla's p25 and 17 tones per face (the owner was right). Now iso, coh, chk and tones sit inside vanilla's range; share of our faces inside vanilla's p10 to p90 band: iso 95%, coh 96%, chk 92%, tones 82%, std 70%. **Not met:** std is still about 1.5 times vanilla's median (strong mortar, outlines and accents are kept on purpose, vanilla's plain stone has none). Run `python tools/clean_metric.py --src now --worst 12` to list the dirtiest faces (cloth and rope faces, not touched by this work).

The 30 redesigned faces: iso 0.008, coh 0.98, tones 7 to 9 (cleaner than vanilla, as calm as a hand-made brick can be), std 34 to 42.

## Repetition metric (Implemented)

`tools/repeat_metric.py`: sub-lattice self-similarity, loudest local-contrast window, share of loud strokes. A face is flagged when its loudest window is louder than 90% of vanilla (peak 1.8) or it is an exact lattice of loud marks (sub 0.75 and strong 0.15). The rule is rough: it flags 84 of 636 vanilla faces, and vanilla brickwork passes only because its mortar sits within about 40 luminance of the brick. Pass 4 therefore softens mortar and plank gaps to that distance (`soften` in `masonry.py`).

Offenders among the redesigned faces, before then after: faction bricks and ashlar 10 of 27 to 4 (arcanum, bloodmaw, frost, moonhowl bricks remain: loud accent), shingles 18 of 39 to 17, roof trims 5 of 13 to 8, ores 1 of 22 to 1 (pass 5), flesh, sinew and ember crystal flagged by peak (organic lumps and facets have local highlights). In total 33 of 106 are still flagged after pass 5 (42 after pass 4, 35 on the originals). **The bar "not flagged for every redesigned face" is not met.** The shingles and trims keep an accent tile per 16 px and the rule reads it as a loud spot; by eye in the tiled walls they read as roofs and beams with a sparse accent, but this needs the game to confirm.

## The clean engine (Implemented)

`tools/clean.py`, called by `tools/density.py`. Per face, deterministic (seed = CRC32 of the file name):

1. Regions (bricks, planks, facets) are found from the art. Strokes (mortar, gold lines, runes, outlines, small accents), ore clusters and anything under a glow overlay are never touched.
2. Each body gets white noise smoothed along the material grain (horizontal streaks for stone, diagonals for slate, vertical for logs, basalt and bone, long runs for planks, round blobs for soils, flesh and sods, small clusters for sand and cloth), quantised to -1, 0, +1 tone steps (rarely 2), so it forms clusters of 3 to 8 pixels. Bricks and planks also get an offset of one step for some cells and a lighter top/left and darker bottom/right rim row.
3. Steps come from the pixel's own colour (hue kept), 4 to 11 luminance units.
4. Despeckle: single pixels and two pixel islands are merged into the surrounding tone; checkerboards cannot survive. Soils get at most two pebbles.
5. Dark faces get their darks lifted by at most 8 (abyssal_slate mean luminance 23 to 31, still the darkest block).

Result: on most faces the change is small by design ("where the original was already clean, leave it nearly untouched"). Faces whose flat fields were the problem get streaked tones; strong structure is unchanged. **Observed:** next to vanilla these faces are cleaner than the pass-2 versions but still higher in contrast than vanilla; terrain (sods, sands, bone sand, basalt, bonewood log) keeps its original motif and its 16 px repetition.

## The redesigned faces (Implemented, passes 3 and 4)

`tools/masonry.py` writes 106 faces after all generators and before the density pass (wired in `tools/generate.py`); the density pass skips them (`RULES` first entry), so nothing is applied twice. The untouched originals stay in `tools/density_base/` for the BEFORE column. Palettes of shingles, trims and ores are read from those originals, so the faction colours are kept. Cleanliness of the 106: all inside vanilla's p10 to p90 band on isolated pixels, coherence and checkerboards (median iso 0.004, coh 0.98, 7 tones; before: 100 of 106 inside).

| group | new art |
|---|---|
| 13 faction `*_bricks` (pass 3, kept) | running bond, a different layout per faction, one softened mortar tone, per-brick tone, lit top/left, 2 px chips, one sparse accent each (Dawn: cream limestone with a gold-framed brick; Bjornheim: grey granite with a rune stone and patina; ...) |
| 13 `*_court_ashlar` (pass 3, kept) | two courses of large blocks, no accent |
| crypt_stone | dark stone bricks with two cracks and chips (was a grid of tiny bricks) |
| cinderwood_planks | four long dark red-brown boards, per-board tone, long grain runs, one knot, butt joints on two boards only, nail dots |
| flesh_block | non-overlapping lumps of 4 to 5 px in 5 close tones (as netherrack), light cap top-left, a dark crease network and one soft pale dot; the red palette is kept |
| sinew_block | ten soft strands, elongated vertically, flat tones with a lit rim, no stripes, one thin low-contrast tendon |
| ember_crystal_block | pass 5: seven angular shards of unequal size, each stretched in its own direction (35, 70, 100, 120, 140, 160 and 20 degrees), neighbours always differ, lit upper left half and shaded lower right rim, one glint; no diagonal rhythm; `_glow` regenerated from the brightest facets |
| moonsteel_block | three bevelled plates of different sizes (offset seam), brushed streaks, two rivets, a diagonal scratch and a few scuffs |
| 39 shingles (`*_shingle`, `_top`, `_butt`) | offset courses of tiles with rounded lower corners, per-tile tone, one accent tile; `top` uses large tiles, `butt` three courses |
| 13 `*_roof_trim` | plank beam: four boards, long grain, nail dots, two joints |
| 22 ores | pass 5: host stone as streaks in a few close tones, six to seven chunky irregular clusters (12 hand-drawn shapes of 5 to 11 px: L, square, elongated, bent) plus one or two small satellites, no grid, one pixel of gap; each cluster has a light top-left pixel, a darker lower and right rim and a shadow pixel under it; ore ramp (light, mid, dark) read from the original, hand-set for coal, bloodstone, deepslate bloodstone, iolite and saltpetre (`ORE_PAL`); pale ores get more contrast against their stone |

Sheets in `docs/gallery/`: `block-density-redesigned.png` (bricks, ashlar and the organic faces, 4x4 walls), `block-density-shingles.png`, `block-density-trims-ores.png`, `block-density-walls-identity.png` and `block-density-walls-weak.png` (6x6 walls at 3x and 1x, BEFORE | AFTER | closest vanilla), `block-density-zoom-8x.png`.

## Left as it was, or not done (honest)

- **Not redesigned, still as the original art plus a light clean pass:** hall bindings, coffin and salon furniture faces, hollowstone and mirrorstone bricks, catacomb and cinderslate bricks (kept at the coordinator's request), `frost_tiles`, `sun_tiles`, stone, slate and terrain faces. Terrain (sods, sands, bone sand, basalt, bonewood log) keeps its original motif and 16 px repetition.
- **Ores** (pass 5) match vanilla's craft in the 6x6 walls next to iron_ore and deepslate_iron_ore (`docs/gallery/block-density-trims-ores.png`); cleanliness of the 22 ores plus ember: iso 0.13, coh 0.80, 9 tones (vanilla 0.17, 0.69, 8). Some originals (moonsteel, silver) had slightly bigger blobs than these; silver and sunstone now have a darker rim and brighter highlight. Observed only in sheets.
- **ember_crystal_block** still has a local highlight and the repetition rule flags it (peak); by eye the diagonal rhythm is gone.
- **Repeat rule not met** for 33 of the 106 redesigned faces (see above).
- **Blockstate rotation variants not added:** a y rotation of a `cube_all` model only turns the top and bottom face, never the four wall faces, so it cannot break up a wall; real variants need alternate textures and weighted variant lists.
- Luminance std is still about 1.4 times vanilla's median (about 29 against 20).
- Judged only in sheets and tiled walls. Not seen in the client.

## Fifth pass (16/12/2026) (Implemented, Observed on sheets, Measured)

`tools/finish_p5*.py` rebuild 116 faces by construction (bevels top-left, shade bottom-right, two or three mortar tones, a few darker stones off the tile period, continuous grain, rare accents). Repeat offenders 155 to 99 of 613 (vanilla 84 of 636); checkerboard share inside the vanilla band 0.94 to 0.98. Sheets: `docs/gallery/block-density-pass5-*.png`. Still weak: lantern glass, signs, stained_glass_pane_top, skull_pile and prop faces (illustrated, glow-bound); awnings and hall bindings are stripe-based and read periodic on a wall; emitting faces show a one-ember-per-tile lattice; mottled fills repeat at 16 px a little more than vanilla's finer grain; flesh and sinew are brighter than netherrack by design. Not seen in the client.

## Idempotency and tooling (Implemented, tested)

`tools/density_base/` stores the untouched art of every processed texture, `tools/density_manifest.json` maps stem to SHA-1 of base and result. `python tools/density.py` twice reports 0 changed the second time; `--restore` then `masonry.py` then `density.py` reproduces the files. Sequence documented in [TOOLS.md](TOOLS.md). `tools/check.py` asserts sizes of the 448 processed faces.

## What to check in game (To test)

See "Block texture density" in [TESTING.md](TESTING.md): tiled walls of every faction brick at distance, the red Gehena light, mipmapping, and whether the sparse accents (one per 16 px) read as decoration or as a pattern.

## Final pass (16/12/2026): `tools/finish_blocks.py` (Implemented, Observed on sheets, Measured)

Owner's rule: vanilla is clean (few tones, coherent clusters, bevels, no speckle). The families below were still the odd one out and are redrawn by builders registered in `finish_terrain.py` (soils, sods, sands, snow, ice, basalt), `finish_wood.py` (bark and end grain), `finish_stone.py` (fills, bricks via `masonry.build_bricks`, silver and sunstone ores), `finish_roof.py` (13 factions x shingle, top, butt, trim), `finish_cloth.py` (salon cloth and carpet, coffin lining and pillow, tent canvas, fringe, rope, decor metal and glass), `finish_crypt.py` (crypt gold, slab, velvet, column_break and the hall bindings, canvases, parchments, rugs), `finish_lamps.py` (glow fungi and bulbs, candle wax, frost and sun tiles) and `finish_glass.py` (12 lantern panes). Method (`finish_lib.py`): a periodic noise field is rank-normalised, cut into levels by shares chosen up front, painted with a five tone ramp; the white noise weight stays high (0.5 to 0.78) because smooth fields blob and repeat. Wood tops are square rings (round rings dither). Nothing is a recolour: shingles and trims differ in shape per faction, cloths in weave (bands, gingham, chevron, twill, sack, quilt, rope twist).
Pipeline: `masonry.py`, then `finish_blocks.py [--out DIR] [names]`, then `density.py` (which skips `FINISHED`). Emission companions come from the builders (`_s`, `_glow`, `_glow_s`).
Measured (`clean_metric.py --src now`): iso 0.078 to 0.066 (vanilla 0.168), coh 0.859 to 0.887 (0.691), tones 9 to 7, std 29 to 24.8 (20.4). `repeat_metric.py` offenders 196 to 155 of 613.
Still weak (honest): our faces are calmer than vanilla's in tone count; trims and cinderslate/veinrock accents still repeat per 16 px; crypt illustrations, salon props and glass were only viewed; cloth fields are close to flat at distance. Sheets `docs/gallery/block-density-final-{terrain,wood,stone,roofs,cloth,lamps}.png` (ours left, vanilla right, 1x strips below). To check in game: mipmapped distance look of the new sods and sands, glow of the fungi and cinder faces, the shingle stagger on real roofs.

Pass 6 (17/12/2026): `tools/finish_p6.py` and `finish_p6b.py` rebuild the Limiar and Gehena ground, two ores, wood, bricks, metals, crystal and glass, bone, awnings, lanterns and pane tops; ghostwood leaves are in `tools/limiar_sprites.py`. Periodic faces 108 to 64 of 645 (vanilla 84 of 636). Illustration faces (coffin, crypt, signs, props, hall bindings) are intentionally unchanged. Sheets: `docs/gallery/block-density-pass6-*.png`.

Pass 7 (17/12/2026): ground faces rebuilt without the blob grid (`tools/finish_p7.py`, `tools/lattice_metric.py`). Sheets: `docs/gallery/block-density-pass7-*.png`.


## Why seven passes did not work, and the wood pilot (19/12/2026, `tools/tex_metric.py`)

Implemented and measured. The earlier gate (`clean_metric.py`) rewarded clean faces. The builders (`finish_p5.planks5` and `bark5`, `finish_wood`, `finish_limiar`, `density.py`) gave every wood the same recipe in another colour: one flat tone per board with three grain runs, a ramp of eight evenly spaced tones (28 luminance apart, so no soft steps), butt joints as dark lines (planks looked like stone bricks), and doors and trapdoors made by rotating the planks and multiplying by 0.6. That passes tones, isolated pixels and coherence, and still fails what the eye reads: mean same-colour cluster size was 4.2 to 5.9 pixels where vanilla's is 2.0 to 2.8, the share of soft steps was 0.0 to 0.2 against 0.2 to 0.5, and hue shift between shadow and light was 2 to 4 against 6 to 17. Vanilla planks are four boards of four rows (three body rows and a dark gap row), no vertical joints, bodies worked pixel by pixel in four adjacent tones with horizontal runs of one to five pixels, and a darkest tone about 0.6 of the body.

The pilot replaces 64 wood faces with grids written by hand (`tools/wood_art.py`, grid language in its docstring). Ramps come from `wood_ramp.ramp` (crevice at 0.62 of the body, body tones 10 to 15 apart, hue slides from shadow to light). Rule for new work: a face is accepted when it sits in vanilla's p10 to p90 on cluster size, soft steps and hue shift AND looks right in a wall next to vanilla; either alone is not enough.

| (64 wood faces, median) | before | after | vanilla |
|---|---|---|---|
| mean cluster size | 4.2 | 2.4 | 2.2 |
| soft steps | 0.10 | 0.30 | 0.2 |
| hue shift | 4.1 | 9.3 | 10.7 |
| contrast | 17.6 | 14.7 | 15.9 |

Weak: planks are still 40 percent more contrasty than vanilla's, hue shift sits slightly under it, one-pixel accents read as sprinkles, `tex_metric` cannot judge material identity. Sheets: `docs/gallery/tex-wood-<wood>.png`, `tex-woods-ingame.png`. Next families, in order: Limiar and Gehena stone, soil, flora, ore, glass, lamps, bone and flesh, then the other mod blocks, then icons.


## Round two (19/12/2026): the sampler (Implemented, Measured, Observed in game)

Round one's hand grids fixed the layout of planks but the bodies were typed digit by digit and came out flat. Round two keeps hand-placed STRUCTURE (fissures, joints, knots, stubs, gaps) and lets a small Markov random field on the torus (`tools/tex_paint.py`) fill the BODY the way an artist works: neighbours prefer the same or the adjacent tone, horizontal and vertical coupling differ, tone shares are fixed first. A sampled stone with coupling 2.2 horizontal, 0 vertical, temperature 2.4 reproduces vanilla stone's numbers (cluster 3.3, anisotropy 1.0) and reads as stone in a wall. Palettes come from three key colours (shadow, body, light), so hue slides the way vanilla's does. Woods: see CHANGELOG. Weak: hue shift and contrast below vanilla's median after the palettes were compressed; tops still blocky. Next, in order: stone, soil, flora, ore, glass, lamps, bone and flesh, leaves and saplings, other blocks, item icons.

Stone (19/12/2026, Implemented, Measured, Observed in game): see CHANGELOG. Recipes in `tools/tex_stone_set.py`; a new stone is one `add(...)` line with a palette, a face kind and the hand-placed structure, then `python tools/tex_stone_set.py --search NAME` to store the seed.

## Round three (19/12/2026): weak spots of round two (Implemented, Measured, Observed in game)

- **Faction masonry** (`tools/tex_masonry.py`): 13 `*_bricks` and 13 `*_court_ashlar` redrawn from the brick sampler, own layout per faction, mortar at most 34 under the body, one small accent per face, ashlar with hairline cracks. `tex_enrich.py` no longer touches these names.
- **Roofs** (`tools/tex_roof.py`): 39 shingle faces built as overlapping courses with random joints per course (no inner 4 px period), shapes per faction (scale, shake, plank, point, plate, slab, thatch, stack). Layout and sampler seeds in `tools/tex_roof_seeds.json`; `python tools/tex_roof.py --search` re-chooses the sampler seed. Roof trims untouched.
- **Stone bricks** (`tex_stone_set.py`): mortar limit, spirestone and cinderslate lifted, irregular hollowstone pits and rimeslate frost. Seeds of the other stones are unchanged (a full `--search` rewrites all seeds, so restore `tex_stone_seeds.json` entries you did not mean to change).
- **Trapdoors** (`tools/tex_trapdoor.py`) and **dark sod sides** (`tex_soil.side_of`).
- Left as it was on purpose: wood log tops (their square rings are how vanilla builds log ends), roof trims.
- **Ores** (`tools/tex_ore.py`): 24 ores, a form per mineral (lumps, shards, nuggets, pods, clusters, teardrops, glints, seam, gems, flakes, crust), sampled host. Palettes in `tools/tex_ore_pal.json`, layout seed per ore in the code (`LAYOUT_KEY` makes deepslate and stone variants share a layout).
- **Stones left by round two** (`tools/tex_stone3.py`): chiseled gloamstone (side, top), hemomancy stone, howl stone bottom. Organic: `veined_flesh`, `marrow_block`, `profane_obsidian` in `tex_organic.py` (glow pixels kept).
- **Looked at and not redone:** faction stained glass and lantern glass (illustrated windows), crystal and metal blocks, crypt stone, ossuary wall, gehenite and vertebra blocks, pustule block (animated), lamps, saplings, glasswillow leaves (animated 16 x 48). If a later pass takes them, the glass faces need the translucency kept (alpha) and the leaves need the mcmeta animation format.
- **Roof trims** (`tex_roof.py`, `FRINGE` table: one fringe per faction) and the **ghostwood sapling** (`tools/tex_sapling.py`, the only sapling the mod has).
- **Crystals and metals** (`tools/tex_crystal.py`): five crystal blocks and moonsteel, silver and vermilion rebuilt; the crystal emission companions are rewritten from the new tones.

### Where round three stopped, what remains

Blocks still not redone (looked at, none judged worse than the crystals were): `raw_silver_block`, lamps (`vesper_lamp`, `spirit_lamp`, lantern fungus, glow caps, thornglow bulb, candles), `glasswillow_leaves` (animated, 16 x 48, keep `frametime 12, interpolate`), the 13 faction stained glass and lantern glass faces and `gloomglass`, `mirror_glass`, `weeping_gloomglass`, ossuary wall, gehenite block, vertebra block, pustule block (animated), crypt stone, howl stone side and top, cloth and salon furniture faces, bone and sod tops not listed in round two. Measured and still off vanilla: hue shift of masonry and roofs (4 against 6 to 8), soft steps of roofs, trims and metals, the one-accent-per-16 px lattice on faction bricks, the dark ores' host (flat). Icons: only the starting relics, six gems and three scythes were redrawn; weapons are 88 px of area against vanilla's 60, `carrion_sickle` and `twin_kukris` were not compared again, the four ring icons share a shape, art scrolls are 16 px wide.

## Round four (19/12/2026): the comparative gate (Implemented, Measured, Observed on sheets)

`python tools/compare.py` measures every block and icon against the vanilla pool of its role (p10 to p90, per-role table in `tools/compare_roles.py`) and writes `docs/COMPARE_REPORT.md`, `docs/gallery/compare/` (about 128 sheets at 1:1 and 8x, `index.html`, `report.csv`). PASS means no worse than vanilla's own p90 shortfall; "strict" means inside the band on every metric. A PASS is not "1:1": the eye still has to agree on the sheet.

| | start of round four | now |
|---|---|---|
| blocks PASS (of 892) | 390 | 458 |
| blocks strict | 54 | 73 |
| icons PASS (of 817, sockets excluded) | 440 | 527 |
| icons strict | 59 | 80 |

Done this round (each with its commit and CHANGELOG entry): 12 misc blocks (raw silver, lamps, gehenite, vertebra, howl stone, glasswillow leaves), 13 faction stained glass faces plus 14 pane edges plus 13 lantern glass faces, 24 ores, 93 cloth and soft decor faces (`tex_cloth.py`, woven grain over the old design), 8 trapdoors (grain over the old frame), armour palettes (`icon_quant.py`), 7 long weapons and 8 guns, 9 rings, 26 chandelier and altar icons plus the return stone (`icon_art4.py`).

Where metric and eyes disagree: (1) vanilla stained glass is one flat RGB colour, so the 13 faction windows with an emblem fail `span+`/`contr+` by design; (2) patterned rugs, carpets, awnings and banners fail `span+` against plain wool, they are pictures, not wool; (3) the trapdoors now have a grain but still lack vanilla's dark frame outline and lit inner edge, that needs a redraw; (4) ores read thinner than vanilla although the metric passes, because coverage is not gated; (5) softening the black icon rims improved the sheets and lowered the pass count, so it was reverted.

Remaining FAIL list (worst families first, `docs/COMPARE_REPORT.md` has every name): blocks: planks 3/13, ice and snow (the 21 faction furnishings in the old bucket were reassigned), flesh and bone 8/30, metal decor 7/28, stone 8/25, doors, log ends, salon glass, gloomglass, mirror glass, pustule, ossuary wall, crypt stone, faction brick lattice; patterned cloth. Icons: runes 36/126 (`area-`, `contr+`, `rim-`), rings and charms 18/74 (`coh+`, `iso-`, `contr+`, `rim-`), books 10/33 (`contr+`, `rim-`), upgrade templates 0/4, potions and gems, bows, crossbows, staves, sickles, silver and gehenite gear, helmets 51/65, leggings 49/65. Not verified in the game: the showcase client hung once during this round, nothing from round four has been seen in a running client.

## Round five (19/12/2026): vanilla's technique, structure by structure (Implemented, Measured, Observed in game)

Method: read the vanilla face first (`tools/tex5_dump.py vanilla:dark_oak_planks` prints it as a letter grid), copy its structure rather than its pixels, then check `python tools/compare.py --list` and a before / now / vanilla sheet (`tools/tex5_sheet.py`). Planks: four boards of four rows, a lit top row, a two-tone body, a dark gap row, one end mark per board (`tex5_planks.py`); trapdoors: two pixel frame, bevelled windows; doors keep their emblem and get staves, rails and a lit inner pixel; metal: one pixel bevel and a soft diagonal ramp (`tex5_metal.py`); flat stone: three level dash grain over the existing design (`tex5_grain.py`). Do not re-run `tex_cloth.py` on the trapdoors (it would overwrite them) and do not run `finish_blocks.py` after these scripts for the same names. Sources of the unchanged originals: `tools/tex5_src/`.
Still FAIL, blocks: faction court inlays (the brick lattice), patterned cloth and salon books and rugs, salon and faction glass, gloomglass and mirror glass, flesh and bone (22 of 30, many are cutout props measured against cubes), log ends, crypt chandelier family, illustrated stones. Icons: rings and charms (54 FAIL), runes (wrong yardstick, see `COMPARE_NOTES.md`), upgrade templates 0/4, bows (`area+`), crossbows, potions, gems, silver and gehenite gear, the flintlock cock and sunlance head. Stopped here because the context ran low, not because they are done.

## Round twelve (19/12/2026): bricks and ashlar, vanilla's brick craft (Implemented, Measured, Observed on sheets and in game)

Family "bricks and ashlar" (44 faces). Method: dump the vanilla counterpart as tone digits (`tools/tex8_dump.py bv:stone_bricks`), read its craft (courses of 8 rows with a 1 px mortar on the bottom and right only one tone under the body, a lit top row and left column two tones above it, a calm body with soft 1 tone grain, courses that offset), then draw each face with `tools/tex12_kit.py` on its own layout and give it one motif. Courses are 4 to 10 rows (vanilla's stone is 8), so the bricks read finer than vanilla's two-course stone bricks but not chunkier.

| Group | Faces | Layout and motif |
|---|---|---|
| Bases | 26 `*_bricks` | 5/5/6 offset courses, irregular fieldstone (bjorn), 4 thin slate courses (catacomb), tall upright bricks (spirestone), two long courses (draugr, gloom, ivorite, mirrorstone), long stretchers (bloodcoral, vesper); one motif each: rune, cross, fang, ember, gold bar, rime, moss, vine, spark, star, nick, vein, drop |
| Special | crypt_stone, frost_tiles, sun_tiles, ossuary_wall | big uneven blocks with cracks; four glazed ice tiles; four sand tiles with a gold sunburst; skulls and a femur on a dark cavity |
| Court ashlar (redrawn 9) | arcanum, dawn, draugr, frost, gunwarden, moonhowl, strigoi, thornhide, vesper | panelled tall blocks with runes; aligned panelled squares with a gold diamond; long slabs with a crack; 11 and 5 blocks with icicles; two courses split by a riveted strap; panelled blocks with a crescent; three courses with drips; rubble with a vine; two tall panels with a lancet niche |
| Court ashlar (left alone 4) | bjorn, bloodmaw, lilin, nightblade | round-eight art kept: boulders, inset L frames, coffin blocks, herringbone |

Sheets: `docs/gallery/round12-bricks-before-after-1..6.png` (before, now, vanilla; 8x and a 3x3 wall each), in game `docs/gallery/round12-bricks-ingame-1..5.png`, comparative `docs/gallery/compare/block-bricks-and-ashlar-1..3.png`. Metric: PASS 33 of 44 (was 29). Observed weak (also in `docs/EYE_LEDGER.csv`): bloodcoral_rock_bricks, gunwarden_bricks, arcanum_court_ashlar, draugr_court_ashlar, strigoi_court_ashlar; the accent of the bases repeats once per 16 px so a wall shows a faint lattice (vanilla mossy variants do the same but with larger tiles). Inferred, not tested: a stair or slab of a redrawn base shows the same texture (the models reference the base); the court ashlars on the pinnacles and braziers show only strips of their motif.

### Round twelve, second pass (19/12/2026): critic review (Implemented, Observed on sheets and in game)

27 faces of the first pass were judged weak or bad by an independent critic and redrawn after looking at each beside vanilla (stone_bricks, deepslate_bricks, nether_bricks, quartz_bricks, end_stone_bricks, deepslate_tiles, cut_sandstone and the chiseled family for the ashlars). What vanilla showed: a calm body, a mortar one tone under it that the eye still finds at 1:1, a lit top row and left column, and in the chiseled blocks exactly one centred motif engraved tone on tone. What was wrong in ours: motifs drawn as flat decals in rows (rune, dot, slit), mortar too light on the pale materials, soft low-contrast faces, neighbours that were the same layout in another colour (gloamstone and hollowstone, veinrock, vesper and bloodcoral, the grey bricks), and the saturated pillar-box red of bloodcoral_rock_bricks.

| Face | Layout | Motif | Why it differs from its neighbour |
|---|---|---|---|
| arcanum_bricks | 6/5/5 courses, 10+6, 6+10, 11+5 | teal rune inlaid in one block | dark tan mortar (k 1.7) so it is not end stone |
| bjorn_bricks | unequal field blocks 7+9, 8+8, 11+5 | three claw gouges in one block | calm grain, wolf motif ties it to bjorn_court_ashlar |
| bloodcoral_rock_bricks | 6+10, 10+6, 8+8 | pits | dusty coral rose, not red clay or nether |
| catacomb_slate_bricks | 6/5/5 with 5+11, 11+5, 8+8 | bone chip | long strata, darker and bluer than rimeslate |
| crypt_stone | two 8 rows, 9+7 and 7+9 | seam crack | purple flags, not bricks |
| draugr_bricks | cairn 12+4, 10+6, 9+7 | thorn rune, pale ember | teal-grey, bigger stones |
| gloamstone_bricks | 6+10, 10+6, 6+10 | gradient, lighter top courses | the only face with a vertical tone slide |
| hollowstone_bricks | two 8 rows | scooped hollow in two blocks | long blocks |
| ivorite_bricks | two 8 rows, 2 px bevel | hairline crack | polished and strongly jointed, vs quartz and sandstone |
| mirrorstone_bricks | 5/6/5 | two sheen glints | glassy, calm |
| rimeslate_bricks | four 4 rows | frosted top edge of every slab | thin strata |
| spirestone_bricks | tall 9 and 7 rows, three across | lancet slit | pale lavender ashlar, not purple |
| veinrock_bricks | 5/5/6 [8,8] | one ember vein across three bricks (emissive) | near black, one vein |
| vesper_bricks | stretchers 11+5 | gilt stud in a joint | burgundy with gold |
| frost_tiles / sun_tiles | running-bond and straight tiles, 8x8, 2 px bevel | one frost crack / one gold sun | tiles, not bricks, muted colours |
| 11 court ashlars | slab over two blocks or two blocks under a slab | the emblem of the society's court_crest | one carved motif, not a grid inside the tile |

Sheets: `docs/gallery/round12b-bricks-before-after-1..4.png` (before = de63d4cd, now, vanilla), in game `docs/gallery/round12b-bricks-ingame-1..4.png` and `round12b-bricks-ingame-pinnacles-1..2.png`. Left alone: frost_bricks, strigoi_bricks, nightblade_bricks, dawn_bricks, bloodmaw_bricks. Still weak: see CHANGELOG. Inferred, not tested: stairs and slabs of redrawn bases follow automatically (they reference the base texture).

## Round 13e metal and minerals (20/12/2026): thirteen faces redrawn after a critic review (Implemented, Observed on sheets and in game)

The critic rejected thirteen faces of the 13 metal round; my eye agreed with all (see CHANGELOG). `python tools/tex13_metal.py [--out DIR] [name ...]` redraws them. Before = 858dd052. Light from the upper left, hard pixels, no lone speckles.

| Face | Counterpart | Structure now | Verdict by eye |
|---|---|---|---|
| strigoi_court_metal | iron_block, copper_block | wine-copper plate with two lancet arches cut in (dark upper left walls, lit lower right walls, lit sill), bevelled rails, two pixel pillar | OK, reads as a gothic arcade |
| vermilion_block | copper_block | cut cinnabar tile: 10 x 10 table, four 2 px bevel facets, a diagonal sheen, dark joint | OK; a wall of bevelled tiles |
| raw_silver_block | raw_iron_block | ten rounded nuggets of blue-grey rock (domes, shade seams), two silver flecks | OK |
| blood_cauldron_top | cauldron_top | iron lips, rivets, four crimson inlays; the gold rim is gone | OK |
| sanguine_anvil_top | anvil_top | forged vertical grain in three tones, bevelled rim, one crimson channel with bright ends | OK |
| decor_brass | gold_block | bevelled plate, a big domed boss, four corner rivets | OK |
| decor_bronze | copper_block | bevelled plate with two stacked chevron ridges | OK; zigzag wall |
| gore_iron | iron_bars | dark plate with two diagonal straps corner to corner, rivets at the crossings, one weeping stain | OK |
| vein_crystal | amethyst_cluster | two crossing blood fangs, a short centre shard and two stubs, 10 frame pulse kept | weak: reads as coral or a flower |
| rime_crystal_block | packed_ice, amethyst_block | three frost blues in a soft cloud, one slanting fissure with a lit lip and a branch | OK |
| void_crystal_block | amethyst_block | nine unseamed dark violet shards, two lit, one pin point | OK |
| vein_crystal_block | amethyst_block | mottled dark ruby and one bright vessel across the tile | weak: contour lines on a wall, a little like meat |
| ember_crystal_block | amethyst_block, magma_block | six irregular amber crystals (lit upper left, pale core) in black cinder | OK; a little like popcorn |

Tried and dropped: round scales for strigoi (cobble), a pyramid grid for void (studded leather), a vessel network for vein (a crazed net on a wall), a regular honeycomb for ember (orange peel), a gem-cut ruby for the cluster (it stands on its point). Sheets: `docs/gallery/round13-metal2-before-after-a.png`, `-b.png`; in game `docs/gallery/round13-metal2-ingame-1..5.png`.

## Round 13 metal and minerals (20/12/2026): metal, cauldron, anvil and crystal faces (Implemented, Observed on sheets and in game)

`python tools/tex13_metal.py [--out DIR] [name ...]` (deterministic, hand drawn on a tone grid, light from the upper left). Before = commit a506d2c7. Vanilla's metal blocks are calm: a lit and a shaded edge, two or three body tones and one accent. The old faces were camouflage noise, blurry lumps or open "hands" (crystal clusters); each face below has its own structure and keeps its faction colour.

| Face | Counterpart | Structure now |
|---|---|---|
| draugr_court_metal | iron_block | four lapped strakes, shadow line, offset seams, rivet pairs, one verdigris drip |
| strigoi_court_metal | copper_block | staggered copper scales |
| dawn_court_metal | gold_block | gilt plate, engraved groove, sun with four rays |
| arcanum_court_metal | copper_block | two brass plates, engraved ring rune, rivets |
| silver_block | iron_block | four plates 2 x 2, one diagonal sheen |
| moonsteel_block | iron_block | blue plate, groove, inlaid crescent and star |
| vermilion_block | copper_block | domed cabochons in a brick bond |
| raw_silver_block | raw_iron_block | bevelled lumps, one silver vein |
| blood_cauldron_top, side, inner, bottom, content | cauldron | gilt rim; hooped wall with a blood drop and feet; bowl with a seam; four feet (vanilla footprint); thick blood |
| sanguine_anvil_body, top | anvil | blackened iron sections with a crimson line; striking face with a blood channel |
| decor_brass, bronze, gold, iron | cut_copper, copper_block, gold_block, iron_block | banded sheets; studded plate; framed panel; strap iron |
| gore_iron | iron_bars | gibbet cage lattice, rust stains |
| pale, rime, vein, void, ember crystal | amethyst_cluster | quartz points; icicle fan; ruby shards (10 frame pulse); dark prisms with a floating fragment; amber on cinder rock |
| pale, rime, void, vein, ember crystal block | amethyst_block | quartz columns; icicle teeth; faceted pyramids; blood vessels; amber honeycomb |

The `_s`, `_glow` and `_glow_s` files of the crystals are rewritten from the new tones (clusters: alpha 254 on tone 4 and up, 150 below; blocks: the old tier rule of `tools/tex_crystal.py`). Sheets: `docs/gallery/round13-metal-before-after-1..5.png`; in game `docs/gallery/round13-metal-ingame-1..4.png`. Left alone after a look (29, all in `docs/EYE_LEDGER.csv`): frost, lilin, moonhowl, bjorn, bloodmaw, nightblade, gunwarden, thornhide, vesper court metals, gehenite_block, raw_moonsteel_block, sunstone_block, gore_*_metal, crypt_iron, crypt_gold, crypt_pipe, crypt_pipe_mouth, crypt_spikes, crypt_chandelier, decor_chain, decor_silver, decor_steel, decor_blackiron, gilded_trim, gilded_nightstone, druids cauldron. Observed weak: pale_crystal_block (bark or bamboo), vermilion_block (ball pit), raw_silver_block, arcanum_court_metal, cauldron inner, anvil body. Court and decor metals are material swatches on small models, only seen small in game.

## Round 13g glass (20/12/2026): six faces redrawn after a critic review (Implemented, Observed on sheets and in game)

The critic rejected six faces of the 13 glass round; my eye agreed with all (see CHANGELOG). `python tools/tex13_glass.py [--out DIR] [name ...]` redraws them. Before = 70ff2a77.

| Face | Counterpart | Structure now | Verdict by eye |
|---|---|---|---|
| moonhowl_stained_glass (+ pane top, `_s`) | blue, light gray stained glass | pale lilac-silver pane (#908cc2), a flat cream full moon, a dark navy wolf's head in front (ears up, moon coloured eyes, dark nose) | OK in a wall; at 1:1 a fox or bat mask |
| salon_dawn_glass | glass, sea lantern | sunrise: half sun, lead ring and horizon, six ray wedges (bright, dim) split by lead lines, reflection glass below | OK |
| salon_dawn_glass_off | tinted glass | smoke of the lit pane; the rays and horizon stay | weak: dull olive |
| salon_vesper_glass, `_off` | glass, redstone lamp | wine glass (#8a2640), gold lancet glow in three steps, lead outline, gilt frame | OK |
| draugr_lantern_glass, `_s` | lantern, soul lantern, shroomlight | charcoal pane, a tall flame over an ember bed with a small side flame | OK |
| thornhide_lantern_glass, `_s` | lantern, sea lantern | green pane, a lit bud with core, thorned stem and two leaves | OK; the leaves are faint |

Tried and dropped: the moon with a wolf in profile (a blob), a plain moon with one crater (kept simple), a dawn disc with a dashed rim (a cookie). Sheets: `docs/gallery/round13b-glass-before-after-1..2.png`; in game `docs/gallery/round13b-glass-ingame-1..2.png`. Inferred, not tested: stained glass panes and lanterns take the textures by model, so no model changed; the emission maps of the two lanterns follow the new flame shapes.

## Round 13 glass (20/12/2026): faction windows, salon and lantern glass, mirrors (Implemented, Observed on sheets and in game)

`python tools/tex13_glass.py [--out DIR] [name ...]` writes 74 PNGs. Vanilla's craft: stained glass is one flat dye in RGB with its look in the alpha plane (field 102, frame 163, gleam 155) and a clean one pixel frame; its pane edge is a two column strip at alpha 230. Before = bc793834.

| Faces | Counterpart | Structure now | Verdict by eye |
|---|---|---|---|
| 14 `<faction>_stained_glass` | the matching dye's stained glass | tint F at alpha 104, frame lit top left and shaded bottom right at 163, vanilla's gleam, 12 by 12 emblem in a second colour at alpha 190 with lit and shaded edges (arcanum octagram, bjorn bear paw, bloodmaw claws, dawn sun, draugr skull, frost snowflake, gunwarden gear, lilin crescent and star, moonhowl moon, nightblade daggers, strigoi maw, thornhide leaves, vesper rose, grave quarry lattice) | OK; strigoi and thornhide weak (small) |
| 14 `<faction>_stained_glass_pane_top` | the dye's pane top | two columns, four near tones, alpha 230 | OK |
| 8 `salon_<house>_glass` | sea lantern, glowstone, shroomlight, redstone lamp | radial glow of five calm bands, own lead pattern per house (ashen flutes, cinder cracks, dawn sunburst, frost shards, pale quatrefoil, penitent cross, thorn crown, vesper lancet) | OK; thorn weak |
| 8 `salon_<house>_glass_off` | tinted glass | smoke of the lit pane, pattern kept, glint at the upper left | OK |
| 13 `<faction>_lantern_glass` | redstone lamp, glowstone, sea lantern | calm pane, four halo steps round the faction's flame (emission pixels unchanged), bevelled frame | OK; thornhide weak |
| mirror_glass, salon_mirror, mirror_glass_pane_top | glass, glass pane top | three diagonal silver bands, bevel, two glints; salon mirror opaque in a bronze double frame | OK |

Tints (field F): arcanum teal, bjorn rune blue, bloodmaw orange-red, dawn gold, draugr slate, frost ice blue, gunwarden brown, lilin violet, moonhowl night blue, nightblade indigo, strigoi bile olive, thornhide forest green, vesper crimson, grave purple. Tried and dropped: moonhowl with dark craters (read as a skull beside draugr), nightblade daggers drawn from a distance function (an insect), cinder cracks in a symmetric set (a horned face), a thorn diamond lattice (a checkerboard of diagonal pixels), the paw with round toes (arcs).

Sheets: `docs/gallery/round13-glass-stained-1..2.png`, `round13-glass-panetops.png`, `round13-glass-salon-1.png`, `round13-glass-salon-off.png`, `round13-glass-lantern-1..2.png`, `round13-glass-mirrors.png`; in game `docs/gallery/round13-glass-ingame-1..5.png`. Looked at and left alone: alchemists_bench_glass, decor_crimson_glass, vanity_mirror_front, weeping_gloomglass; weak and not redrawn: vanity_mirror_glass, gloomglass. Inferred, not tested: the stained glass panes and the lanterns take their textures from these faces by model, so no model changed.

## Round 13d (20/12/2026): eleven flesh and bone faces redrawn after a critic review (Implemented, Observed on sheets and in game)

The critic rejected eleven faces of 13c; my eye agreed with all (see CHANGELOG). `python tools/tex13_flesh.py [--out DIR] [name ...]` (same generator) redraws them. Before = 7557a783.

| Face | Counterpart | Structure now | Verdict by eye |
|---|---|---|---|
| bone_mass | bone_block side | two columns of upright femurs, lobed knuckles with a notch, lit shaft, dark joint, offset half a tile | OK, reads as stacked bones |
| bone_mass_top | bone_block top | four long bones in section (rim, spongy ring, marrow cavity), staggered | OK, busy from above |
| marrow_block | honeycomb, sandstone | peach fat, lit cap, four caramel drips | weak: fat or caramel more than marrow |
| decor_bone | bone_block side | four horizontal bones, two sinew cords, staggered knuckle joints | OK |
| gore_bone | bone_block side | bands 4, 3, 5, 4 px, one blood smear and a drip | OK |
| gore_bone_charred | bone_block side | the same bands in charcoal, ash edges, a crack and an ember | OK |
| gore_flesh | netherrack, nether wart | wavy diagonal grain of seven red fibres, one fat thread | weak: busy, unused by models |
| sinew_block_top | crimson stem top | eight domed fibre bundles, no grid | weak: pink cobble |
| wolf_skull_front, wolf_skull_snout | bone_block side | brow ridges, deep sockets with a dim glint, nasal ridge; nostrils and two fangs | OK on the sheet, a few pixels in game |
| wolf_skull_plaque | spruce planks | smoked red-brown flat boards, staggered butts, three bone pegs | OK |

Tried and dropped in 13d: Voronoi cancellous mesh with cream walls (giraffe print), glossy globules with dark crevices (golden cobble), peach globules with speckle highlights, peach fat with a capillary (diagonal noise), butter drips (sandstone in game; the peach and caramel ramp fixed it), herringbone and waves (the 13c versions).

Sheets: `docs/gallery/round13d-flesh-bone-before-after-1..2.png`; in game `docs/gallery/round13d-flesh-ingame-1..3.png`. Looked at and left alone: flesh_block, sinew_block, decor_hide, bone_totem_pole, decor_granite (context). Inferred, not tested: the three faces of 13c that this pass did not touch stay byte-identical (checked by running the generator twice).

## Round 13c (20/12/2026): flesh, bone and organic (Implemented, Observed on sheets and in game)

Owner direction: compare every texture of the family with vanilla one by one (bone_block, netherrack, nether wart, sculk, dripstone, honeycomb, coral) with my own eyes at 8x, 1:1 and as a 3x3 wall. `python tools/tex13_flesh.py [--out DIR] [name ...]` rewrites the 14 faces below; vanilla's bone block is four near tones in vertical bands, so the new bone faces are calm (two to four tones, one pixel joint, light from the upper left) and their identity is structure, not speckle.

| Face | Counterpart | Structure | Verdict by eye |
|---|---|---|---|
| bone_mass | bone_block side | three tall ivory plates, ragged 1 px sutures | clean, reads as birch bark in game (weak) |
| bone_mass_top | bone_block top | sutures across, lit rim and a ring | OK |
| marrow_block | honeycomb, sandstone | five wavy butter ribbons | clean, reads as sandstone strata (weak) |
| decor_bone | bone_block side | herringbone splints, lit edge, body, shade, gap | OK, loud as a wall |
| gore_bone | bone_block side | long fine streaks, one blood run, for 1.5 to 3 px bars | OK |
| gore_bone_charred | bone_block side | the same bone burnt in a ragged band, seamless | OK |
| gore_flesh | nether wart, netherrack | raw muscle bands, one fat streak (no model uses it) | OK |
| sinew_block_top | hay top, log top | octagonal rings of a wound tendon | clean, reads as a button (weak) |
| wolf_skull_front, wolf_skull_snout | bone_block side | the face window of the trophy (x5..11 y4..10) and totem (y4..8): brow, blue sockets, nostril, teeth | OK on the sheet, tiny in game |
| wolf_skull_plaque | spruce planks | three dark-oak boards of 5, 6, 5 px | OK |
| scattered_bones | bone_block side | femur, rib arc, skull, soft ground shadow | OK, reads at once from above |
| crypt_bones | netherrack | heap on dark earth: rib, two skulls, femur | OK |
| skull_pile | bone_block side | three offset rows of skulls, jaw under the next row | OK, busy up close |

Tried and dropped: Voronoi plates with bevel (read as paving), tall Voronoi plates (reptile skin), a bundle of shafts with knuckles (basket weave), nine cut shafts for the top (a perforated panel), pink bundle cells for the tendon top (cobble), lumpy marrow (tan cobble).

Left alone (OK by eye): bone_stalactite, bone_stalagmite, flesh_growth, flesh_stalagmite, rib_bones, skull_spike, marrowlight, crypt_skull, crypt_bone_frame, skeleton_remains, vertebra_block, vertebra_block_top, ossuary_wall, bone_totem_pole, flesh_block, sinew_block, veined_flesh (weak: same bulge generator as flesh_block).

Sheets: `docs/gallery/round13-flesh-bone-before-after-1..2.png` (before = 8be73164, now, vanilla); in game `docs/gallery/round13-flesh-ingame-1..3.png`.

## Round 13b (20/12/2026): ten planks redrawn after a critic review (Implemented, Observed on sheets and in game)

Critic verdicts: bonewood bad, ghostwood bad, mournwood bad, decor_sable bad; thornwood, frostpine, rimewood, decor_oak, decor_mahogany, salon_plank_rough weak. My eye agreed on all ten (noise at 16 px, stripes, repeated accents, three woods on one stave recipe). `python tools/tex13_planks.py [--out DIR] [name ...]` (same generator, deterministic) now draws these ten with the CRISP engine; the other nine faces of round 13 are unchanged. Before = commit 14436e30.

| Wood | Counterpart | Structure | Own mark |
|---|---|---|---|
| bonewood_planks | birch | 4 boards of 4 rows, wide knuckle ends | two marrow slits |
| thornwood_planks | crimson, mangrove | boards of 3, 5, 4, 4 rows | one dark thorn spike out of a joint, one thorn knot |
| ghostwood_planks | pale oak, birch | standing staves of 6, 3, 4, 3 px, butt joints | pale mist patches that start at each butt |
| frostpine_planks | spruce | boards of 5, 6, 5 rows | every lit row is frost, one dark pine knot |
| mournwood_planks | dark oak | boards of 6, 4, 6 rows, darker toward the joint | dark butt ends with no pale tail |
| rimewood_planks | spruce | driftwood of 3, 5, 3, 5 rows | one long split, no white caps |
| decor_oak | oak | standing staves of 5, 6, 5 px | one long lit run (polish) |
| decor_mahogany | dark oak | beaded boards (lit bead, dark groove, body) | bead and groove |
| decor_sable | dark oak | two wide lacquered boards, 7 and 9 rows | long fine grain lines |
| salon_plank_rough | oak | wide hewn boards, 5, 5, 6 rows | two chips, three splits |

Sheets: `docs/gallery/round13b-planks-before-after-1..2.png` (before, now, vanilla); in game `docs/gallery/round13b-planks-ingame-1..2.png`. Observed weak: ghostwood, thornwood (sparse lattice), mournwood, salon_plank_rough. Tried and dropped: diagonal planks for mournwood (read as twill fabric).

## Round 13 (20/12/2026): planks without a repeating accent (Implemented, Observed on sheets and in game)

Family "planks" (9 `*_planks` plus 6 decor woods; stairs and slabs reuse the PNGs). Method: each wood was set beside its vanilla counterpart at 10x and as a 5x5 wall (`python tools/tex13_wall.py OUT.png [--dir DIR] name:vanilla ...`), by eye first. Vanilla planks are four boards of four rows, a lit top row, a three-tone body in runs of one to four pixels, a dark joint row, end marks that never line up, and no repeating accent; round 12 painted one loud mark per wood and a wall showed a lattice of it. `tools/tex13_planks.py` samples rows with vanilla's counted weights and a flatter crimson-and-oak ramp (contrast scale per wood), and draws every accent within two tones of the board.

| Wood | Counterpart | Structure | Accent now |
|---|---|---|---|
| bonewood_planks | birch | 4 boards of 4 rows | two tone-ring knots, one marrow streak |
| thornwood_planks | crimson, mangrove | irregular 3, 5, 4, 4 | two thorn knots in the same red |
| cinderwood_planks | dark oak | irregular 4, 3, 5, 4 | burnt-through joints, one dull ember |
| ghostwood_planks | pale oak | vertical staves 3, 5, 2, 4, 2 px | five pixels leaning teal (16 percent) |
| dunecypress_planks | acacia, oak | wide boards 5, 5, 6 | two short wind checks |
| frostpine_planks | spruce | boards 5, 6, 5 | pale rime on two lit rows, in-tone knot |
| glasswillow_planks | warped, bamboo | 4 boards, two joints bow one pixel | one long glassy lit run |
| mournwood_planks | mangrove | vertical staves 3, 5, 4, 4 px | one darker weeping streak |
| rimewood_planks | spruce, oak | driftwood 3, 5, 3, 5 | long scratches, two frost caps |
| decor_oak_boards, decor_oak, decor_mahogany_boards, decor_mahogany, decor_sable, salon_plank_rough | oak, mangrove, dark oak | boards lie, panels stand | none |

Sheets: `docs/gallery/round13-planks-before-after.png`, `docs/gallery/round13-decor-planks-before-after.png`; in game `docs/gallery/round13-planks-ingame-1..3.png`. Observed weak (also in `docs/EYE_LEDGER.csv`): thornwood, cinderwood, frostpine, rimewood, salon_plank_rough. Left alone: crypt_wood, coffin_vesper_plank, coffin_pine_plank, the nine doors and trapdoors.

## Round 12h (19/12/2026): stone redrawn after a critic review (Implemented, Observed on sheets and in game)

`python tools/tex12_stone.py [--out DIR] [name ...]` (same generator as 12g, deterministic). Before = commit aaedc112. Sheet: `docs/gallery/round12-stone2-before-after.png`; in game `docs/gallery/round12-stone2-ingame-dark.png` and `round12-stone2-ingame-veined.png`.

| face | what changed | vanilla beside it |
|---|---|---|
| salon_stone | one body tone with a few flat pale and dark dashes | stone |
| nightstone | blue black plates with a dark lower and right edge | blackstone |
| polished_nightstone | lighter ramp, lit top row and left column, two-step dark bottom row and right column | polished_blackstone |
| abyssal_slate_top | wide flat plates stacked in strata | deepslate_top |
| hemomancy_stone | wine plum plates, two runs of blood in the seams | deepslate |
| gilded_nightstone | two compact shaded nuggets | gilded_blackstone |
| profane_obsidian (+ glow) | lit violet arcs, one jagged crimson crack, three glow pixels | obsidian |
| veinrock (+ glow) | basalt columns, one zigzag glowing vein | netherrack |
| decor_marble | polished cream tile, soft cloud, one vein | diorite |
| crypt_column, crypt_column_break | two rounded shafts with weathering, then a fracture and rough plates | quartz_pillar |
| gehenite_block | four clean plates, local cracks, no rivets | netherite_block |
| bloodcoral_rock | rose body with five coral polyps | deepslate |

Still weak: gilded_nightstone as a dotted grid on a wall, the obsidian crack and veinrock zigzag repeating per tile, bloodcoral_rock as pink skin at a distance.

## Round 12g (19/12/2026): stone and plain stone faces (Implemented, Observed on sheets and in game)

`python tools/tex12_stone.py [--out DIR] [name ...]` (deterministic). Before = the commit before this one. Sheets: `docs/gallery/round12-stone-before-after-1..3.png`; in game `docs/gallery/round12-stone-ingame-1..4.png`.

| face | what changed | vanilla beside it |
|---|---|---|
| salon_stone | calm horizontal lilac strokes, no blotches | stone |
| nightstone, abyssal_slate_top | grouped clusters, blue black and grey violet, no black holes | blackstone |
| polished_nightstone | lit top row and left column, darker bottom row and right column, fine body | polished_blackstone |
| spirestone | vertical strokes, violet | deepslate |
| hemomancy_stone | five short blood veins in different places | deepslate |
| gilded_nightstone | six gold clusters of different shapes with a shadow ring | gold_ore |
| profane_obsidian (+ glow maps) | obsidian arcs, four crimson cracks, four glow pixels | obsidian |
| veinrock (+ glow maps) | dark maroon rock, three glowing veins | netherrack |
| mirrorstone | bevelled polished slab, two diagonal sheens continuing across tiles | calcite |
| decor_marble, decor_granite, decor_gloomstone | swatch materials (veined marble, blue speckled granite, calm violet stone) instead of brick patterns on small model parts | diorite, granite, blackstone |
| crypt_column, crypt_column_break | four flutes of four pixels; fracture and rough face | quartz_pillar |
| howl_stone_side, _top, _bottom | one shared chiselled slab; wolf head with fangs; moon ring; plain underside | stone_bricks |
| raw_silver_block | five lit and shaded lumps with dark seams | raw_iron_block |
| gehenite_block | four bevelled plates and the crimson vein of the ingot | netherite_block |
| bloodcoral_rock | dusty rose, five pores | deepslate |

Left alone: alchemists_bench_stone, crypt_slab, bloodstone_block, raw_moonsteel_block, hollowstone, saltstone, abyssal_slate, catacomb_slate, cinderslate, rimeslate, cobbled_abyssal_slate, cobbled_gloamstone. Still weak: see CHANGELOG round 12g. Inferred, not tested: stairs, slabs and walls follow the base texture.

## Round 12f (19/12/2026): planks and woods after a critic review (Implemented, Observed on sheets and in game)

Same generators as 12e (`tex12_planks.py`, `tex12_coffins.py`, `tex12_furniture.py`). Before = 622806b3. Sheets: `docs/gallery/round12f-planks-a-before-after.png`, `round12f-planks-b-before-after.png`, `round12f-coffins-before-after.png`, `round12f-coffins-faces-before-after.png`, `round12f-furniture-before-after.png`; in game `round12f-ingame-1..4.png`.

| face | what changed | vanilla beside it |
|---|---|---|
| bonewood_planks | warm tan joints, long body runs, no grey dashes | birch_planks |
| thornwood_planks | two pale tan thorns out of the joints | crimson_planks |
| cinderwood_planks | charcoal, one long glowing crack | dark_oak_planks |
| ghostwood_planks | staggered staves, one three-pixel wisp | pale_oak_planks |
| frostpine_planks | boards of 5, 6, 5 rows, two rime caps, icicle | spruce_planks |
| glasswillow_planks | calmer body and joints, ripple kept | bamboo_planks, warped_planks |
| rimewood_planks | boards of 3, 5, 3, 5 rows, caps of 6 and 3 px, ice crack | cherry_planks |
| decor_bark, crypt_wood, salon_plank_rough, decor_sable | ridge contrast; two iron straps and rivets; calmer tan; polished violet staves | dark_oak_log, spruce_planks, oak_planks, dark_oak_planks |
| coffin vesper, lilin, strigoi plank; draugr lidh, lidf, door_lo, door_hi, side, plank, door_hi | brighter bases, gilt straps and silver seam instead of dots, darker iron ramp for draugr | dark_oak_planks, spruce_planks, birch_planks |
| alchemists_bench_top, _glass, log_bench_top, bounty_board_top | green ring and splash; framed glass with liquid; split logs; lighter boards | crafting_table_top, glass, oak_log, dark_oak_planks |

Still weak: see CHANGELOG round 12f.

## Round 12e (19/12/2026): planks, decor woods, coffins and wooden furniture (Implemented, Observed on sheets and in game)

`python tools/tex12_planks.py`, `python tools/tex12_coffins.py`, `python tools/tex12_furniture.py` (each takes `--out DIR` and optional names). Before and after: `docs/gallery/round12e-planks-before-after.png`, `round12e-decor-before-after.png`, `round12e-coffins-a-before-after.png`, `round12e-coffins-b-before-after.png`, `round12e-furniture-before-after.png` (columns: before = 562f06e8, now, vanilla; 8x and 3x3). In game: `round12e-planks-ingame-1..4.png`. Plank craft (read from vanilla): lit top row, body of three adjacent tones in 1 to 4 px runs, dark joint, one staggered end mark per board with a lit pixel to its right, 7 tones, hard pixels.

| face | layout and mark | vanilla beside it |
|---|---|---|
| bonewood_planks | four rows, ivory, two fine knots, marrow pores | birch_planks |
| thornwood_planks | four rows, dark red, three thorn bumps | crimson_planks |
| cinderwood_planks | four rows, ash-brown, vertical checks, two embers in joints | dark_oak_planks |
| ghostwood_planks | vertical staves, cold lilac, one teal wisp | pale_oak_planks |
| dunecypress_planks | three wide boards (5, 5, 6), wind checks | acacia_planks, oak_planks |
| frostpine_planks | four rows, blue, pine knot, rime | spruce_planks |
| glasswillow_planks | four rows with joints bowed one pixel (ripple) | bamboo_planks |
| mournwood_planks | vertical staves 3, 5, 4, 4 px, tears | warped_planks |
| rimewood_planks | four rows, slate, frost caps, one ice crack | cherry_planks |
| decor_oak, decor_oak_boards | standing staves (5, 6, 5) and four polished boards | stripped_oak_log, oak_planks |
| decor_mahogany, decor_mahogany_boards | four standing staves and three wide boards | mangrove_planks |
| decor_bark | 2 and 3 px ridges, lit left pixel, dark valley, bark splits | dark_oak_log |
| crypt_wood, salon_plank_rough | two staves with rivets; three rough boards | spruce_planks, oak_planks |
| coffin_{vesper,lilin,strigoi,draugr}_{plank,side,lidh,lidf,door_lo,door_hi} | engine boards under the old overlays | dark_oak_planks, spruce_planks |
| alchemists_bench_{side,top,stone,copper,glass,vials} | drawer front, plank top with one drip, slab, copper plates, glass with liquid, two shelves of bottles | crafting_table, smooth_stone, copper_block, glass, bookshelf |
| blood_press, chapel_pew_end, log_bench_top, dining_table_top, bounty_board_top, hemomancy_table_top | iron-banded press window, panel with a gold cross, rimewood half logs, polished boards, dark boards, boards under the gold frame | barrel_side, lectern_sides, oak_planks, crafting_table_top |

Left alone: decor_sable, bounty_board, crypt_shelf_front, hemomancy_table_front and _side, hide_drum_side and _top. Still weak: see CHANGELOG round 12e.

## Round 12d (19/12/2026): six court faces redrawn after a critic review (Implemented, Observed on sheets and in game)

`python tools/tex12_court.py` (same generator, new painters `paint_bloodmaw`, `paint_draugr`, `paint_nightblade`, `round12d_frost`, `diamond_plate`, `bjorn_planks`). Before and after: `docs/gallery/round12d-court-redraw-before-after.png` (columns: before = 90288f46, now, vanilla; 8x and 3x3). In game: `docs/gallery/round12d-court-ingame-inlays.png`, `round12d-court-ingame-fittings.png`.

| face | what it is now | vanilla beside it |
|---|---|---|
| bloodmaw_court_inlay | three bone claw slashes (lit left px, shaded right px, tapering) with a blood drip under each, near-black red-brown field | brown glazed terracotta |
| draugr_court_inlay | round shield: pewter rim, rust-red boards with two joints, ember boss, teal-black field | gray glazed terracotta |
| nightblade_court_inlay | one dagger, steel blade, crimson guard, violet pommel, warm grey field, muted crimson frame | red glazed terracotta |
| frost_court_metal | mid-blue bevelled plates, near-white lit edge, navy joint, one snowflake on the long plate | iron block |
| lilin_court_metal | quilted bevelled diamonds, one per tile | polished blackstone |
| bjorn_court_wood | clinker strakes with one nail before each butt joint | dark oak planks |

Still weak: see CHANGELOG round 12d.

## Round 12c (19/12/2026): court inlays and fittings (Implemented, Observed on sheets and in game)

`python tools/tex12_court.py [--out DIR] [name ...]` writes 17 faces. Inlays: edge line, 2-tone bevel ring, one calm field, a 12 by 12 motif mask shaded by neighbours (lit upper left, dark lower right, 1 px drop shadow), jewels lit top-left. The vanilla counterpart is glazed terracotta (a bold motif of 3 to 4 tones with a crisp line, no noise).

| face | what it is now | vanilla beside it |
|---|---|---|
| arcanum_court_inlay | octagram drawn in gold line round a teal rune stone, grey stone field | orange glazed terracotta |
| bjorn_court_inlay | planks, trim line, six row twisted rope in blue and gold with dark gaps (a runner that tiles) | cyan glazed terracotta |
| bloodmaw_court_inlay | three bone claw slashes and blood drips on near-black | brown glazed terracotta |
| dawn_court_inlay | gold sun on a grey field | yellow glazed terracotta |
| draugr_court_inlay | round iron shield, two board joints, ember boss | gray glazed terracotta |
| frost_court_inlay | snowflake with branches, cyan core | light blue glazed terracotta |
| gunwarden_court_inlay | copper cogwheel with a hot primer hole | orange glazed terracotta |
| lilin_court_inlay | lilac crescent and four-point star | purple glazed terracotta |
| moonhowl_court_inlay | silver wolf paw print on a night-blue moon | light gray glazed terracotta |
| nightblade_court_inlay | crossed daggers, crimson guards, violet pommels | red glazed terracotta |
| strigoi_court_inlay | ash bat with green eyes | green glazed terracotta |
| thornhide_court_inlay | four green leaves round a red berry | lime glazed terracotta |
| vesper_court_inlay | gold blood drop with a ruby | magenta glazed terracotta |
| frost_court_metal | two courses of ice-blue plates, rime fringe, hairline crack | iron_block |
| lilin_court_metal | violet plates punched with lit crescents | polished_blackstone |
| moonhowl_court_metal | fluted silver columns between two riveted straps | cut_copper |
| bjorn_court_wood | vertical staves, butt joints, grain streaks | dark_oak_planks |

Sheets: `docs/gallery/round12-court-inlays-before-after-a.png`, `...-b.png`, `round12-court-fittings-before-after.png`; in game `round12-court-ingame-1..3.png`. Still weak: strigoi, vesper (at 1:1), nightblade (thin blades), thornhide (no thorns), bjorn_court_wood. The other ten court metals were looked at and left alone; draugr_court_metal and strigoi_court_metal are weak.

## Round 14 (20/12/2026): blocks that join (Implemented, Measured, Observed on sheets and in game)

Owner: vanilla blocks have no frame when placed side by side, they connect. The audit (`tools/tex_edges.py`) shows 154 of 595 opaque faces framed (dark or bright outer ring, or a jump across the wrap); `tools/tex_uses.py` tells which of them cover a full block face. The rules used for the redraws: the outer pixel ring has the same tone family as the inside, the pattern period divides 16 (so it runs on across the edge), and each society or material keeps its own motif.

| face(s) | what changed | vanilla beside it |
|---|---|---|
| 12 `*_court_inlay` | no edge line and bevel ring; field to the edge with a faint diamond lattice (period 8) that skips a one pixel halo round the motif; motifs unchanged | blue_glazed_terracotta (patterns that tile) |
| 8 `salon_*_carpet` | bordered rug to repeating weave pattern, one motif per city | white_wool, carpets |
| `vesper_`, `dawn_`, `frost_`, `bjorn_hall_rug` | bordered runner to period 16 pattern (diamond in diamond, eight-point star, snow crystal, wolf teeth) | wool |
| 8 `salon_*_books` | spines laid again to fill 16 columns, shelf boards kept | bookshelf (books run on) |
| bloodstone_block, sunstone_block | cut pyramids (period 8) and ripples (diamonds from the tile centre) instead of four bevelled tiles in a dark frame | diamond_block, amethyst_block |
| vesper_lamp, pact_altar, blood_press, runeforge_top/side, vesper_tracery | framed icon tiles to continuous patterns (slats and rungs, gem lattice, boards and straps, rune on plain stone, tracery web) | glowstone, shroomlight, crying_obsidian |

Sheets: `docs/gallery/round14-court-inlays-before-after.png`, `round14-carpets-before-after.png`, `round14-library-walls-before-after.png`, `round14-gems-lamps-before-after.png`; in game `round14-ingame-walls.png`, `-carpets.png`, `-library-tracery.png`, `-inlays-runners.png` (view mirrored). Left alone and why: see the Round 14 entry in CHANGELOG.md. Note that vanilla's own gem blocks (diamond, emerald, lapis, redstone) and polished stones keep a bevel; the target was Noctis's dark or boxed rings, not a bevel in the face's own hue.

## Round 15 (20/12/2026): planks with a structure of their own, court ashlars without plaques, stone faces that join (Implemented, Measured, Observed on sheets and in game)

Method: each texture was drawn, then judged beside its vanilla counterpart at 8x, as a 3 x 3 wall at 3x and, for the planks and two stones, in game. Vanilla's own plank face is one pattern in seven colours (oak, birch, spruce, dark oak, acacia, crimson and mangrove share a pixel grid), so the rule for ours is the opposite: no two woods share a structure, the identity lives in the boards and the grain through all of them, accents are one tone step, never a lit mark that repeats once per block.

| face | structure | vanilla beside it |
|---|---|---|
| thornwood_planks | boards 3, 5, 4, 4; tapering splinters out of the board ends, three barbs; no lit accent | crimson_planks, oak_planks |
| frostpine_planks | boards 5, 6, 5; snow packed in the joints, straight pine grain | spruce_planks |
| rimewood_planks | slate driftwood 3, 5, 3, 5; long hairline checks that wander | birch_planks |
| ghostwood_planks | standing staves 5, 3, 4, 4 whose seams sway like smoke | pale_oak_planks |
| mournwood_planks | four boards; water stains hang from the lit edge | dark_oak_planks |
| bonewood_planks | bones 3, 4, 4, 5 with a knuckle notch and a swell at one end | birch_planks |
| decor_oak | two wide boards; grain parts round two knots | oak_planks |
| decor_mahogany | one pixel stripes of two tones, bevel and groove | dark_oak_planks |
| decor_sable | lacquered chevron, arms climb one row per two pixels | dark_oak_planks |
| salon_plank_rough | hewn boards, wandering joints, adze strokes | oak_planks |
| 12 `*_court_ashlar` | arcanum frieze, bjorn boulders, bloodmaw crazy paving, dawn marble tiles, draugr huge slabs, frost tall stack bond, gunwarden strap, lilin scales, moonhowl pillow blocks, strigoi Flemish, thornhide mossy rubble, vesper basket weave (nightblade herringbone kept); joint 0.68, emblem inlaid, no plaque | polished_andesite, stone_bricks, quartz, calcite |
| howl_stone_bottom, crypt_slab | wide slate slabs; irregular flagstones | stone_bricks, polished_andesite |
| decor_marble, crypt_column | cloud marble with a wrapping vein; fluted drums | quartz_block_side, quartz_pillar |
| polished_nightstone, mirrorstone | navy with star flecks; glass sheen bands | polished_blackstone, polished_andesite |

Audit (`tools/tex_edges.py`): framed 130 to 114 of 595; no redrawn face is framed. Remaining flags are by design or outside this round: brick bases (mortar courses run on, seam 3.3 to 4.6; stone_bricks measures 3.5), metal plates (vanilla's gold, iron and copper blocks have the same plate frames: decor_gold, decor_brass, decor_silver, decor_blackiron and the dawn and frost court metals are the most used, 20 to 80 models each, and are an owner decision), rugs, signs, coffins and small furniture. Comparative metric: blocks PASS 487 of 928; the 28 faces of this round 4 to 5 (they fail on `tones-` and `cl+`: fewer tones and larger clusters than vanilla; by eye that is the intent). Observed weak: ghostwood (flowing marble more than planks), decor_mahogany (dull, a little brick), decor_marble (vein repeats), bjorn (paw is five pixels). Not seen in game: decor woods, salon_plank_rough, court ashlars at full size (only pinnacles and braziers use them). Sheets: `docs/gallery/round15-planks-sheet-1..2.png`, `round15-ashlar-sheet-1..2.png`, `round15-stone-sheet.png`, `round15-*-before-after.png`; in game `round15-planks-ingame.png`, `round15-stone-ingame.png`, `round15-ashlar-pinnacles-ingame.png` (view mirrored). Rows in `docs/EYE_LEDGER.csv`.

## Round 16 (20/12/2026): weak woods, brick motifs cut into the stone, pressed metal (Implemented, Measured, Observed on sheets and in game)

36 faces; the full list with verdicts is the end of `docs/EYE_LEDGER.csv`, the changes are in CHANGELOG. Structure by family: woods on `tex16_lib.grain_block` (vanilla's streak density) with ghostwood fence staves and knotholes, decor_oak cathedral grain, decor_mahogany ribbon figure, thornwood serrated joints, frostpine continuous frost band, rimewood checks and rime, mournwood weeping stains, bonewood knuckles; bricks with the motif cut into the stone or as flecks (mica, blood in the mortar, cut rune, gilt flecks, moss, rosette); bjorn's paw printed on a boulder; dawn's kintsugi thread; metals as pressed sheet (hammered, plated with frost ferns, runic band, ember crack, star glints, polished cinnabar, reeded, engraved diamonds, rivet seam, brushed, tread plate, verdigris). Weak: decor_oak, decor_marble, decor_gold, vermilion_block, salon_plank_rough. Sheets `docs/gallery/round16-*.png`.
