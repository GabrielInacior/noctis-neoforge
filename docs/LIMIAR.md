# The Limiar (the Threshold), 17/12/2026

Status words: **implemented** = in the files, **tested** = GameTest or census passes, **to see in game** = not yet seen in a client.

Owner's complaint (16/12/2026, translated): the Limiar is bad, badly made and crowded with Gehena megacities; give it exclusive blocks, careful textures, its own monsters (it still has Overworld mobs) and a clear role that is different from Gehena.

> **Role change, 19/12/2026 (branch wt/realms, see [REALMS](REALMS.md)).** The Limiar is now the **werewolves' country**: wolf packs, pack camps, moon shrines, dens, the holds of Oona, Hesper and Dagan and the Ashen Pack, howls on the wind. The lines below that say nobody lives here, that the land never holds a clan stronghold, that it has only spirits, or that the five biomes are called Pale Heath, Shrine Downs, Silverwood, Wraith Moors and Glass Cliffs describe the 17/12 state; the biomes are now Moon Heath, Standing Downs, Elder Wood, Howling Moors and Fang Cliffs (same ids), the shrine gate is a moon trilith, and the terrain, sky and ground colours were redone.

## Role

The Limiar is the **liminal twilight borderland between the mortal world and Gehena**: a mirror-world of the Overworld under a permanent dusk. Pale moon, silver mist, still mirror-water, ghost-lit marshes, ruined shrines and chapels, stone circles, ferry landings and standing mirror monoliths. Almost nobody lives here. It is where oaths are sworn and tested.

| | Limiar | Gehena |
|---|---|---|
| Place in the road | mid game (Blood Level 2 to 28): oaths, Seals, Trials, the three Sovereigns of the Threshold | late game (Blood Level 55 to 100): the vampire and werewolf homeland, kings, the Seraph |
| Colours | blue, violet, silver, pale green glow | blood red, ember orange, bone, black |
| Fluid | water, still and mirror-like | blood, hellfire |
| People | none to speak of: ritual sites, spirits, wraiths | houses, dynasties, megacities, fortresses |
| Density | sparse: one site per several hundred blocks | crowded with cities, giants and monasteries |
| Mood | quiet, eerie, spectral, patient | hostile, massive, loud |
| Own resources | gloamstone, ghostwood, mirror glass, spirit quartz, mirror silver, spirit pearls | gehenite, hemolite, umbral quartz, the three royal gems |

What the player does here:

- Swear the first oaths and take a Seal (Crimson Seal at the chapel, Lunar Seal at the stone circle, Blood Level 2).
- Survive the Trials and the clan mineral rites; challenge the three Sovereigns of the Threshold (Blood Level 28) on the dais.
- Gather the Limiar materials that mid-game crafts need (mirror glass, spirit lamps, mirror monoliths, spirit quartz and mirror silver tools of the rite, spirit pearls) and hunt spirits that exist nowhere else.
- Cross the mirror to go home. The Limiar never holds a city, a clan stronghold or a megacity: those live in the Overworld (and, far later, in Gehena).

Contract with the rest of the mod (nothing changes): travel is the Threshold Mirror (`Noctis.travel`), the dimension key is `noctis:limiar`, the dimension type is `noctis:evershade` (permanent twilight, fixed time), Seals are placed by the block pattern in the chapel and circle, the Sovereigns are summoned on a Pact Altar at Blood Level 28 and every text stays in English.

## Names used by the generators (the contract between the tools)

Surface biomes (`noctis:`): `pale_heath`, `shrine_downs`, `silverwood`, `gloam_marsh`, `wraith_moors`, `glass_cliffs`, `spirit_fen`, `mirror_shallows`. Cave biomes: `gloam_caverns`, `silverroot_hollows`, `moonshaft_caverns`, `mirror_grotto`, `mist_halls`, `bone_warrens` (see Caves below). Biome tag: `noctis:is_limiar` (all of them). Noise settings: `noctis:limiar`. Generator: `tools/limiar_world.py`. Census: `tools/limiar_census.py`.

## How the megacities got in (observed, from the files)

The Limiar had four surface biomes of its own (`bosque_rubro`, `vale_lunar`, `ashen_moor`, `gilded_hollow`), and the structure sets of the Overworld and Gehena listed **those biomes** in their `biomes`, so every one of them was valid ground there: `citadels` (blood cathedral, Vesper City, Hunter Village, Fang Hold), `sanctuaries` (capela, circulo, winter lodge, scarlet belfry, ember bastion, very dense at 16/8), `dominions` (83/38), and, through the `has_structure` tags, the Vesper town and castle, the Frostfang lodge and the Dawn bastion, plus the caravan, moot and hospice sets. The biomes also shared the Overworld climate (`minecraft:overworld` noise settings and the Overworld spawn lists). The measured result was about 54 starts per 100 x 100 chunks, a median distance of 8 chunks between neighbours and 5,220 pairs closer than 12 chunks. Fix: the city structures were re-homed to Overworld biomes (`tools/world2.py`, `towns.py`, `road_camps.py`, `assets.py`), the old Limiar biomes were deleted, and the Limiar now has three structure sets of its own (`limiar_*`) that name only Limiar biomes. `tools/limiar_census.py d` proves that no other structure can start in a Limiar biome.

## Biomes (implemented, census-checked, seen in game on 16/12/2026)

Each biome has its own ground cover, relief, water and signature feature, so that a screenshot tells them apart. Relief follows the erosion axis of the climate (flat country is heath and drowned marsh, rolling country the downs and the forest, rugged country the moors, ranges the cliffs). Shares of the 6000 x 6000 climate, from `python tools/limiar_census.py a`:

| Biome | Share | Ground | Relief | Signature |
|---|---|---|---|---|
| Pale Heath | 20.3% | Silver Turf, Pale Gravel | flat, open | standing stones in ones and twos, mirror pools, sparse trees |
| Shrine Downs | 18.3% | Twilight Sod, gravel paths, polished plazas | rolling | stone gates (`LimiarArch`), lamp posts, polished plinths, monoliths |
| Silverwood | 16.5% | Silverwood Duff, sod clearings | rolling, forested | dense ghostwood conifers, glow-cap rings |
| Gloam Marsh | 7.9% | Gloam Peat, loam | flat, wet | willows, fallen ghostwood logs, glow-caps, peat pools |
| Wraith Moors | 8.7% | Heather Turf, bare gloamstone, gravel | rugged | leaning dead snags, cairns, boulders |
| Glass Cliffs | 8.6% | polished gloamstone strata, Silver Turf caps | ranges, raised 1.8x over +15 blocks | veins of mirror glass in the faces, shards, monoliths |
| Spirit Fen | 5.9% | Gloam Loam with sod patches, many pools | flat | lanterns on fence stalks, wisp reeds, willows |
| Mirror Shallows | 13.9% | Mirror Sand, Pale Gravel | lakes at most 9 blocks deep, sand islands | glass shards and stones on the islands, reeds, silver-violet water |
| Gloam Caverns | underground (dry, mild, gentle) | gloamstone, loam, gravel | caves | glow-caps, lanterns, moss, lamps |

All nine are in the tag `noctis:is_limiar`, none is in `minecraft:is_overworld`, and the surface is made only of Noctis blocks (the census lists the only vanilla blocks reachable: bedrock, water and lava; the ores are the Limiar's own, see [ORES](ORES.md)). The terrain uses its own `noctis:limiar` noise settings (offset pivoted at sea level with k=0.55, lakes clamped to 9 blocks of depth with islands from a slow noise, ranges boosted, jaggedness x0.3, own continent scale), no ore veins, own carvers (`limiar/cave`, `hall`, `ravine`) and own surface rules. Colours: blue-violet sky and fog, a silver-violet water in the shallows, darker teal and slate water in the fen and the marsh.

## Blocks (implemented; generated by `tools/limiar_blocks.py`)

Ground: five turfs that count as dirt, one per landscape (Twilight Sod, Silver Turf, Heather Turf, Silverwood Duff, Gloam Peat, each with its own top and side), Gloam Loam, Pale Gravel, Mirror Sand. Stone: Gloamstone (hosts the realm ores, counts as stone for tools), Cobbled, Polished, Bricks, Chiseled, with stairs, slabs and walls where cobblestone and stone bricks have them. Wood: Ghostwood log, stripped log, planks, stairs, slab, fence, fence gate, door, trapdoor, button, pressure plate, leaves and a sapling that grows the real tree (`noctis:limiar/ghostwood_tree`). Plants: Silverbloom, Wisp Reed, Spirit Lantern, Glow Caps, Mist Moss (carpet). Glass and light: Mirror Glass, Mirror Glass Pane, Spirit Lamp, Mirror Monolith (decor, facing). Ores: Spirit Quartz Ore and Mirror Silver Ore, dropping Spirit Quartz and Mirror Silver. Spirit Pearl drops from spirits. 45 blocks with items and 38 recipes under `data/noctis/recipe/limiar/` (stone and wood craft exactly like their vanilla twins, cobbled smelts to gloamstone, mirror glass is glass plus mirror silver, pearls and quartz feed the lamps and rites).

Textures (`tools/finish_limiar.py` for the cubes, `tools/limiar_sprites.py` for plants and items) are 16x16, four to eight tones and a bevelled highlight and shadow, no noise. The sheets `docs/gallery/limiar-blocks-0.3.png` (ours beside the vanilla block of the same job) and `docs/gallery/limiar-blocks-sprites-0.3.png` were compared at 1x and 3x. Tags make them work: `minecraft:dirt`, `sand`, `stone_ore_replaceables`, logs, planks, leaves, saplings, small flowers.

### Fog and colour per biome (round 3, 16/12/2026)

The first captures were a white-out in the moors and the shallows: every biome fogged from 0 blocks, so at 64 blocks the terrain was already 70% fog colour, and the fog colours were all pale lavender. Now each biome has a fog start and end (`minecraft:visual/fog_start_distance`, `fog_end_distance`, set by `biome_def(fog_start=, fog_end=)` in `tools/limiar_world.py`) and its own, darker and more saturated fog colour; only the fen and the marsh keep a close mist.

| Biome | Fog start / end | Fog colour |
|---|---|---|
| Pale Heath | 48 / 240 | steel blue `#8196c4` |
| Shrine Downs | 44 / 230 | violet-grey `#8a84c6` |
| Silverwood | 22 / 140 | dark teal `#436e80` |
| Gloam Marsh | 12 / 104 | slate green `#4c6676` |
| Wraith Moors | 44 / 210 | heather grey `#7a6c9c` |
| Glass Cliffs | 64 / 280 | sky blue `#8fb2e2` |
| Spirit Fen | 8 / 92 | teal `#3a747e` |
| Mirror Shallows | 56 / 250 | periwinkle `#7a86d6` |

The dimension type `noctis:evershade` lost most of its sunset wash (`sunrise_sunset_color` alpha 0x58 to 0x2a) and its sun (`sun_angle` 94 to 160) is now well below the horizon: at 94 degrees the vanilla sun showed as a white square in the sky next to the pale moon (seen in the structure captures).

## Monsters (implemented; GameTest and census checked, models to see in game)

No Overworld mob can spawn here: every Limiar biome has empty creature, ambient, monster, water and axolotl lists, and only `neoforge/biome_modifier/limiar_*.json` (bound to `noctis:is_limiar`) add spirits. `tools/limiar_census.py c` and `LimiarGenTest` check that every spawn entry is a Noctis kind and that every biome has at least three.

New kinds (tier 0, spawn only on the tag `noctis:limiar_ground`, own rigs, textures, glow layers and spawn eggs; `tools/fiends2_limiar.py`):

| Kind | Mechanic | Habitat |
|---|---|---|
| Mirror Double | replays the last art you cast within 1200 ticks, against you. Model (round 3): player-sized (Steve proportions, 2.1 blocks), every limb a facet of silver-violet glass, a blank mirror for a face, a cracked mirror plate on the chest, shoulder spikes, back shards, one arm ending in a shard blade, loose shards circling | moors, cliffs, downs |
| Ferryman Wraith | drags you toward deep water; Darkness and Slowness in the water | shallows, fen, marsh |
| Mist Weaver | weaves a blinding mist and teleports into it. Model (round 3): a hunched bulk of grey cloth on a two-legged skirt, a deep hood with four eyes, a loom hoop on its back strung with silver thread, two long arms and four small weaving hands, six ribbons of mist trailing from the hem and the loom (2.5 blocks, not an Enderman) | moors, cliffs, shallows |
| Lantern Moth | flying swarm of 3 to 5 that dazzles. Model (round 3): wings 15 x 17 and 11 x 13 pixels in pale blue with a dark violet outline and a glowing eye, a furry thorax, a 7 x 9 bright lantern abdomen; a 2.7-block wingspan, hitbox 0.9 | silverwood, fen |
| Silver Stag | neutral omen: flees, soothing aura (Regeneration, Night Vision); killing it brings Darkness and Weakness | rare, silverwood and downs |

Existing wraith-kin reused: Wailing Spirit (everywhere, 1 to 2), Grave Herald, Crypt Archer and Grave Knight (downs and moors). Drops: Mirror Silver, Spirit Pearl, Spirit Quartz, Silverbloom, ectoplasm. No Gehena fiend lives here (the Gehena kill quest uses `Fiends.gehenaQuestKinds()`).

## Structures (implemented; census checked, to see in game)

| Set | Before | After | Contents |
|---|---|---|---|
| all Overworld and Gehena city sets | valid in the Limiar | none | cities, castles, lodges, bastions, caravans |
| `sanctuaries` | 16 / 8, in the Limiar | Overworld only, 22 / 11, 12 chunks from `dominions` | winter lodge, scarlet belfry, ember bastion |
| `limiar_dais` | n/a | 108 / 72 | `sovereign_dais` with the Pact Altar |
| `limiar_sanctuaries` | n/a | 66 / 42, 14 chunks from the dais | `vigil_chapel` (Crimson Seal), `moon_circle` (Lunar Seal) |
| `limiar_sites` | n/a | 84 / 56, 14 from the dais, 12 from sanctuaries | `ferry_landing`, `mirror_shrine`, `wraith_ruin` |

Result: 2.91 starts per 100 x 100 chunks (Gehena 4.4, old Limiar about 54), nearest neighbour median 30 chunks, minimum 14, no pair under 12. The four new templates (`tools/limiar_structures.py`, sheet `docs/gallery/limiar-structures-0.3.png`) each have a loot chest and a themed spawner (Ferryman, Mirror Double, Wailing Spirit); the dais has none. The Seal sites were restyled in round 3 as **new Limiar-only templates**, `vigil_chapel` (an open-raftered nave of gloamstone brick and ghostwood with mirror-glass lancets, pews, lamp posts, an offering barrel and the altar pair for the Crimson Seal: redstone block on crying obsidian) and `moon_circle` (eight gloamstone uprights, lintels, a pale gravel cross inlaid with four amethyst nodes, the barrel and the altar pair for the Lunar Seal: amethyst block on lodestone). They reuse the loot tables `noctis:capela` and `noctis:circulo` (so the pact loot modifiers still apply). The old `capela` and `circulo` structures stay in the data for `tools/world2.py` and `castle_dress.py` but belong to no structure set and name Overworld biomes; the Seal logic reads the block pattern, so it is unchanged.

Bug found by the capture and fixed in round 3: the first four templates named `noctis:gloamstone_brick_wall`, `_slab` and `_stairs`, blocks that do not exist (the registered names are `gloamstone_bricks_*`), so the wall posts, slabs and roof stairs of the shrine, the ruin and the dais would have loaded as air. `tools/limiar_structures.py` now fails when a template names a noctis block without a blockstate file. The same stale names were still in the `minecraft:walls`, `stairs`, `slabs` and `mineable/pickaxe` tags (the client log printed "Couldn't load tag ... missing following references"); removed.

## Features (implemented)

Under `noctis:limiar/*`: ghostwood trees (four shapes), flora clusters, mirror, marsh and deep pools, shore disks, standing stones, lamp posts, mirror monoliths, glass shards, boulders, cave glow-caps, lanterns, moss, reeds and lamps, ores. Surface features use the `noctis:outside_structure` placement filter so they do not overlap structures. The gate of the Shrine Downs is a Java feature (`LimiarArch`, registered as `noctis:limiar_arch`; the unused `noctis:evershade` world feature and its JSON were removed in round 3, `Evershade.java` now only registers the Overworld town materials and the feature register).

## Caves (implemented 20/12/2026, branch wt/limiar; generated, seen in captures, never played)

The underground used to be one biome, `gloam_caverns`, nearly pure gloamstone with block light 0 (measured). It is now six, chosen under every column by the same climate that picks the surface (temperature x humidity x erosion, depth band 0.2 to 1.1), so a cave is one kind from its roof to its floor and its borders follow the country above it. `gloam_caverns` is kept for dry, mild, gentle country (5% of the underground in the census). The identity is a twilight borderland under a pale moon: loam, roots, limestone, polished stone, silver, quartz, wolf bone and standing stone. None of it is red, none of it burns, no crystal is a Gehena crystal.

| Cave | Rock (own blocks) | Shape (carvers) | Signature | Spawns |
|---|---|---|---|---|
| Silverroot Hollows | Rooted Loam, root mat, deep moss, peat | tall roofs, chimneys | Silver Root curtains, elderwood root pillars with buttresses, giant pale and dusk mushrooms with hanging roots, ferns, spring pools | lantern moth, mist weaver, silver stag |
| Moonshaft Caverns | Moonlime (strata with fossil spirals), pale gravel, silver turf | wide halls, chimneys | Moon Crystal clusters and Block of Moon Crystal, mirror glass veins, geodes, moon shafts to the open sky with a ring of dressed stones and a lamp at the top | lantern moth, mirror double |
| Mirror Grotto | polished gloamstone, mirror sand, pale gravel | smooth wide halls | basins of still water, glass icicles and spires, crystal fields, geodes | ferryman, mirror double, mist weaver |
| Mist Halls | old gloamstone, mist turf | wide low halls (`mist_hall` carver) | heavy pale fog, rings of standing stones round a monolith, lamp posts, moss drifts | grave herald, grave knight, mist weaver, crypt archer |
| Bone Warrens | gloam loam, peat, bone seams | narrow winding tunnels (`warren` carver) | pups' fur nests, bone piles, scattered bones, cold and lit hearths, rune stones, wolf statues, moon vines | the four werewolves |

New blocks (`tools/limiar_caves_blocks.py`): Rooted Loam, Moonlime, Silver Root (cross model, hanging beads, light 2, drops with shears or silk touch), Moon Crystal (five-prism cluster like an amethyst cluster, light 9, drops 1 to 2 Spirit Quartz, fortune applies, silk touch keeps it) and Block of Moon Crystal (light 8). Java: `CaveWorks.java` registers the feature types `cave_mushroom`, `root_pillar`, `moon_shaft`, `standing_ring`, `warren_nest` and the four set pieces. Data: `tools/limiar_caves.py`, called from `limiar_world.py`, writes the surface rules, carvers (`mist_hall`, `warren`, `chimney`, `mouth`, and per-biome lists), 60 or so features, five biome files (fog, ambient light, particles, sound) and the biome modifiers for spawns. Placed features LIFT: a try starts anywhere over the rock, climbs to the first air and settles on the floor or roof, because random-height tries in a hollow world landed in rock and left the first cave pass nearly bare (observed: silver_root 5 in a 13 block cube before, 29 after).

Set pieces (feature, not jigsaw: a jigsaw has a fixed height and would sit in rock or float; `CaveWorks.piece` finds a dry flat floor, clears the rock above the footprint and fills dips). Templates in `data/noctis/structure/cave/`, built by `tools/limiar_cave_pieces.py` (`--sheet` writes `docs/gallery/limiar-cave-pieces.png`):

| Piece | Where | What it is | Lore (a written book on a lectern, no signs) |
|---|---|---|---|
| Wolf Warren | Bone Warrens | pups' bed of fur on peat, bone piles, two unlit rune stones, a cairn with a den chest, a wild werewolf spawner | "The Warren Tally" (Hild) |
| Spirit Spring | Moonshaft, Mirror Grotto | still pool in polished stone, islet with a mirror monolith, four spirit lamps, silverblooms, offerings chest | "A Pilgrim's Note" |
| Stone Hollow | Mist Halls | oath dais with an altar, four cold braziers, four menhirs and a trilithon, a cache | "The Oath of the Hollow" |
| Hunter's Camp | most caves, rare | a Dawn hunter's last camp: cold fire, three log benches, bedroll, ammunition crates, rifle rack, skeleton, chest | "A Hunter's Journal" (Anselm) |
| Moon Shrine | Moonshaft, Mirror Grotto, Mist Halls | a ring of eight menhirs with lintels round a pool with an islet monolith and crystals, two chests | "The Moon Rite" (the Keeper of Stones) |
| Hunter's Mine | most caves, rare | a collapsed hunter's mine: timber gate and frames, a fallen frame, rubble, an ore face of mirror silver and spirit quartz, tool store, chest, lantern | "The Foreman's Ledger" (Osric) |
| Spirit Hollow | Silverroot Hollows | an elderwood ring wall and dome, silver roots, a pool with four lamps and a ghostwood sapling, a chest | "The Hollow Keeper" (unsigned) |

### Second pass (20/12/2026): lit, layered, with real mouths

Owner brief: "beautiful caves like Gehena's, but different". Gehena's caves glow red; the Limiar's glow cold: teal root beads, violet crystal, white caps, mirror water. Same rule as Gehena for pictures: a cave is judged without night vision at default brightness.

| Cave | What was added | Light now (mean, share of air at light 4 or more) | Still weak |
|---|---|---|---|
| Silverroot Hollows | Silver Root light 8, pale and dusk cap glow veins, root curtains, mushroom groves, pillars and arches of root, floor pools, spires, calmer Rooted Loam | 1.1 to 2.1, 13 to 25 percent (was 0.2 to 0.5, 0 to 5) | roots read busy at a distance |
| Moonshaft Caverns | crystal mounds and drips, glow veins of crystal block, spires, arches, pools, moon shafts with a lit floor disc | 0.6 to 2.3, 7 to 26 (was 0.0 to 0.6, 0 to 7) | outside crystal fields it is large plain lilac stone |
| Mirror Grotto | mirror pools with reeds, crystal mounds and drips, glass shard arches, `grotto` rooms | 1.4 to 2.6, 17 to 30 (was 0.0 to 1.3, up to 20) | lakeside flooding |
| Mist Halls | spires, crystal mounds and drips, lamp columns, root sheets, glow veins, groves, more fog layers | 1.1 to 1.8, 12 to 18 (was 0.1, 1) | dim between features, cameras often face a wall |
| Bone Warrens | frost lamp shroom veins, groves, spires, root sheets, bone bands | 0.3 to 0.7, 5 to 10 (was 0.0 to 0.1, 2) | narrow tunnels, still dark |

Method: `NOCTIS_CAVE_STATS=1` (preview client, no pictures) prints per spot the air cells, the mean block light and shares at light 1, 4 and 8, water, decoration, emitters next to air, the blocks exposed to air and biome flips per 100 blocks along four 200 block lines; seed 777, three spots per cave. The Gehena figures, taken the same way, are Vein Caverns 1.7 to 2.7 and 38 to 52 percent, Flesh Maw about 2, Hollow Deeps 0.8 to 1.1, Frozen Catacombs 0.1 to 0.4; the Limiar's best caves now sit in the same range and its worst below it.

Features (`CaveDress.java`, placed at step 7, tools in `limiar_caves.py`): `root_curtain` (hanging sheet from the roof), `crystal_mound` and `crystal_drip` (Block of Moon Crystal with clusters), `cave_pool` (designed pool, rim, reeds, lanterns, optional islet), `mushroom_grove`, `spire_floor` and `spire_ceil` (tapered or waisted columns in the cave's rock), `cave_arch`. Glow veins are ore veins of a glowing block replacing the wall rock (tag `limiar_glow_hosts`), step 6, y -40 to 80. The cave rock is banded (`strata()` in `limiar_caves.py`) and the `grotto` carver (`cave(0.045, ...)`) cuts mid-size round rooms.

Water: `fluid_level_floodedness` is -1 and the underground `deep_pools` lake is gone, so no random deep flooding. Designed pools: `cave_pool`, spring and shrine pieces. Left as vanilla: a cave within about 12 blocks below the surface of any column that is a lake or sea within about 48 blocks is filled up to sea level by the aquifer; that is up to 4,600 water blocks in a measuring box (Mirror Grotto #3 and Mist Halls #3 on seed 777). Structures use `tools/waterproof.py` as before. To remove it entirely a custom aquifer would be needed (not done).

Mouths: `moon_shaft` (`CaveWorks.moonShaft`): bore of radius 2.0 to 3.3, a funnel to a crater at the top, canopy leaves and logs cleared above, a floor disc, hanging roots, moss and vines on the bore wall, and a rim per cave (elderwood stubs with fern in Silverroot, mirror glass shards in Mirror Grotto, a cobbled cairn with a bone pile in Bone Warrens, dressed stones with a spirit lamp elsewhere). Step 10, `rarity 2` per cave biome. At least four were found inside 24 chunks of the origin on seeds 777 and 4242 and they appear as a hole in the canopy from straight above and at the rim; they are invisible from a distance through the forest canopy. The cliff mouth (the `mouth` carver) and rock arches are old and were not redesigned.

Pieces: the Wolf Warren is `rarity 2` with a floor tolerance of 18 (16 and 27 within 24 chunks on seeds 26012026 and 4242); every piece's site test now accepts a quarter of the footprint cells as not flat (was an eighth), so pieces appear more often.

Page text is in translation keys (`noctis.cave.<piece>.<n>`, English and Brazilian Portuguese); the book title and author are plain English strings, which is what a vanilla written book allows (known limit: they do not translate).

Proofs without a game: `python tools/limiar_census.py a` (cave shares and that no cave biome is missing; the census also lists the vanilla blocks a cave palette could reach, which must be only air, water, lava, bedrock and ores), `LimiarGenTest` (18 biomes in the tag, deep samples are cave biomes only and at least five distinct over 6000 x 6000, every biome has spawn entries of own spirits only). Capture: `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=caves -PnoctisNatural -PnoctisNormal -PnoctisSeed=<long>` with `NOCTIS_DIM`, `NOCTIS_CAVE_BIOMES`, `NOCTIS_CAVE_N`, `NOCTIS_CAVE_ENTRANCES`, `NOCTIS_CAVE_SHAFTS`, `NOCTIS_CAVE_PIECES`, `NOCTIS_CAVE_R` (preview only, never in the jar).

## Sky (implemented, to see in game)

The dimension type `noctis:evershade` is a permanent blue-violet dusk (fixed light, stars at 0.9, silver-blue fog). The vanilla moon is parked (`moon_angle` 180) and `SkyClient` draws a large pale moon with a thin silver halo (`textures/environment/pale_moon.png`, `pale_halo.png`, made by `tools/limiar_moon.py`, sheet `docs/gallery/limiar-moon-0.3.png`). Gehena keeps its blood moon.

## Place in the progression

Blood Level 2: Seals at the chapel or circle. Blood Level 6 and 8: Trials and the clan mineral rites. Blood Level 28: the three Sovereigns of the Threshold on the dais (Stage III). After that the road leads to the Nether, the End and Gehena. Clan strongholds and cities (Vesper City, Fang Hold, Hunter Village and the others) stand in the Overworld; the Limiar is only the quiet place of the oaths.

## Tools

`tools/limiar_blocks.py` (blocks, models, recipes, lang), `tools/finish_limiar.py` and `tools/limiar_sprites.py` (textures), `tools/limiar_world.py` (biomes, noise, features, carvers, retires the old biomes), `tools/limiar_structures.py` (structures and sets), `tools/fiends2_limiar.py` (creatures), `tools/limiar_lang.py` (names in the other languages), `tools/limiar_moon.py` (sky art, manual), `tools/limiar_caves.py`, `tools/limiar_caves_blocks.py` and `tools/limiar_cave_pieces.py` (caves), `tools/limiar_census.py` and `tools/limiar_structs_census.py` (proofs). Game test: `LimiarGenTest`.

## In-game review, 16/12/2026 (observed in a client)

Sheets: `docs/gallery/limiar-ingame-natural-0.3.png` (aerial, nine biomes), `limiar-ingame-ground-0.3.png` (walker's view), `limiar-fiends-ingame-0.3.png` (the five spirits, daylight flat world). Scene: `NOCTIS_DIM=limiar ./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=gehena` (aerial and ground shots), and `NOCTIS_TIME=6000 NOCTIS_FIENDS=mirror_double,ferryman,mist_weaver,lantern_moth,silver_stag ./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=fiends`.

- Observed: the first capture showed one teal sod on the same hills in four biomes and noisy, high-contrast leaves. Fixed with five turfs, erosion-driven relief, per-biome features, and leaves redrawn in five close tones with soft gaps.
- Observed: the water of the Mirror Shallows reads as pale silver-violet and the fen and marsh water as darker slate-teal; it is vanilla water with a biome colour.
- Observed weak: the Mirror Double (squat, a silver stub with a white plate, no mirror quality), the Mist Weaver (a thin pole figure close to an Enderman silhouette) and the Lantern Moth (small, low detail). Strongest: the Ferryman Wraith (hooded, with a lantern staff) and the Silver Stag.
- Not seen (round 2): the sand islands of the shallows, the glass veins in a cliff face, the cave biome after the changes, mobs in their habitats.

## In-game review, round 3 (16/12/2026, observed in a client)

Sheets (overwritten): `docs/gallery/limiar-ingame-natural-0.3.png` (aerial, nine biomes), `limiar-ingame-ground-0.3.png` (walker's eye, eight biomes plus the moon circle), `limiar-fiends-ingame-0.3.png` (two scale lineups against a vanilla villager, iron golem and enderman, then each spirit idle and striking), new `limiar-structures-ingame-0.3.png` (the six Limiar structures found by the real generator, aerial and walker's view each; scene `-PnoctisNatural -PnoctisShowcase=lstructs`). Lineups: `NOCTIS_LINEUP=villager,iron_golem,enderman,mirror_double,... NOCTIS_LINEUP_TAG=a` with the `fiends` scene.

- Observed, fixed: the fog was a white-out; with fog start and end per biome (table above) the terrain is readable at 64 blocks and further in every biome, the fen and the marsh keep a close mist, and the sky and horizon are blue, violet, teal and grey instead of one lavender. The vanilla sun showed as a white square (fixed, `sun_angle` 160).
- Observed: the models. The Mirror Double now stands at player height with a visible mirror plate, the Mist Weaver is a broad hooded bulk with a loom hoop and clearly not an Enderman, the Lantern Moth reads at ten blocks as a pair of wings above a green lamp. Still weak: the moth wings render grey-blue in daylight rather than pale (the entity shading of the shared renderer, not the texture), the Mist Weaver head is a plain cube, the Mirror Double reads as armour at a distance.
- Observed: the templates. The first four named blocks that did not exist (see Structures). The shrine and the moon circle stand on a visible loam pedestal where the ground falls away (a 3-block skirt in the template, plus the slope; `beard_box` did not hide it): to improve with a deeper, tapered skirt.
- Observed: a walker's eye in the silverwood and the marsh still has leaves at the edge of the frame, though not over the lens. The pale moon is large (about 33 degrees): by design, to review.
- Not seen: sand islands in the shallows, glass veins in a cliff face, mobs in their habitats, the interiors of the chapel and the ruin, the Seal altars in use.

## Ores (20/12/2026, branch wt/ores)

The Limiar no longer places vanilla ores. Gloamstone holds a twin of every ordinary ore (Gloam Coal, Gloam Copper, Spirit Iron, Frostgold, Moonlit Redstone, Silverroot Lapis, Silverroot Diamond, Cliff Emerald) and the three pact minerals redrawn for it (Gloam Bloodstone, Moonsteel, Sunstone), each with its own silhouette on the blue rock, a glow layer where it fits and a drop of the realm (silver and moonsteel nuggets, spirit quartz, amethyst, mirror silver, glowstone). Placement, drops, tiers and numbers: [ORES](ORES.md). Emerald only under the Glass Cliffs and the Shrine Downs. One rock under the surface, so no deepslate-style deeper variant. Written by `tools/limiar_world.py` (`LIMIAR_ORES`), checked by `tools/ore_check.py` and the `OreTest` GameTest.
