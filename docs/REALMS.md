# REALMS: the Limiar is the werewolves' world, Gehena is the vampires'

Owner brief (Dec 2026): supercharge the Limiar into a well-themed werewolf dimension and make it much prettier; make Gehena unmistakably vampiric. Clans, missions and items must separate cleanly between the two. This page is the audit, the plan and the status. Labels: **implemented** (in the data/code of this branch), **observed** (seen in the real client with natural generation), **test-only** (only a GameTest/census), **not verified**.

Generators: `tools/limiar_world.py` (terrain, palette, features, biomes), `tools/limiar_wolves.py` (pack camp, moon shrine, wolf den), `tools/gehena_world.py` (Gehena biomes, ecology, houses), `tools/gehena_vampires.py` (blood ossuary, blood font, vampire graveyard), `tools/realms.py` (post-process: wolf spawns, structure re-homing, spacing). Order: `limiar_world`, `gehena_world`, `towns`, `spacing`, `limiar_wolves`, `gehena_vampires`, `realms`.

## 1. Audit (seed 26012026, real client, before)

Captures are kept in `docs/gallery/realms-before-limiar.jpg` and `realms-before-gehena.jpg` (contact sheets).

**Limiar**
- Palette: pastel mint, lavender and white in large flat patches of one ground colour (a mint "golf course", lavender heather). It read as a fairy meadow, not a wolf country.
- Terrain: low terraced relief with big flat plateaus (the Glass Cliffs and Mirror Shallows shots show contour-line steps); sparse small trees; no silhouettes on the horizon.
- Sky and fog: flat violet dusk, no moon presence, fog too far to hide chunk edges.
- Landmarks: torii-like shrine gates (Japanese, nothing to do with wolves). No structures, no packs, no dens met on the tour.
- Fauna: only spirits (mirror double, ferryman and kin). No wolves, no pack content, nothing that howls. The docs said "nobody lives here".
- Sound: soul-sand-valley base sounds and `music.limiar`; no wind, no howl.
- Resources: the clan minerals (bloodstone, moonsteel, sunstone) all generate; left shared because the rites of bloodline levels 6 to 8 need them, noted below.

**Gehena**
- Strongly vampiric already: Thornlands, Charnel Fields, Weeping Grove, Sanguine Sea, Obsidian Spires (blood sea, bone forests, crimson light).
- Not vampiric: Ivory Wastes (bleached white, blue-grey sky), Glacier of Sorrow (blue ice), Mirror Lakes (white/blue), Salt of Ashes (beige), Penitent Dunes (orange sand).
- Other pacts' content living in Gehena: houses 4 and 5 (Ashen Pack and Penitent Order) ruled Charnel Fields, Glacier, Frozen Catacombs, Salt of Ashes and Penitent Dunes; wolf and hunter fiends in those ecologies; the structures `ashen_warcamp`, `ashen_warren`, `penitent_fortress`, `penitent_monastery` in the Gehena sets; native patrols of the wolf and hunter clans.

## 2. Limiar: the werewolf country (implemented; terrain/palette/features observed on seed 26012026)

- **Names**: Moon Heath, Standing Downs, Elder Wood, Howling Moors, Fang Cliffs (ids unchanged: `pale_heath`, `shrine_downs`, `silverwood`, `wraith_moors`, `glass_cliffs`; the water and cave biomes keep theirs).
- **Terrain with shape**: offset 0.82, range boost 1.5, jaggedness 0.6, factor 1.2 (was 0.55 / 0.8 / 0.3 / 1.3). Ridges, tors and valleys instead of terraces.
- **Palette**: deeper night-blue sky, fog and ambient light (`sky #161f58`, `fog #3a4a82`, ambient `#303d70`), full star brightness, shorter fog so ridgelines fade into dark. The ground is no longer a flat patch of one colour: needle duff as the base, sod dells, heather blooms, moon-silver only on the high crags.
- **Wolf-country features** (placed by the biomes, vegetation and local-modification steps): `wolf_totems` and `wolf_statues` (existing `frost_totem_pole`, `frost_wolf_statue`), `rune_stones`, `kill_cairns` (stakes, skulls, bone), `bone_litter`, `wild_hearths` (cold bone campfires), `fallen_elders`, and giant `elder_giants`/`elder_trees`/`moor_pines` (mega trunk, wide crown) for a real ancient forest.
- **Landmarks**: the shrine gate (`LimiarArch`) is now a **moon trilith**: two thick standing stones with a lintel, a capstone, a spirit lamp under it and a lit rune stone at its foot.
- **Structures** (three new, `tools/limiar_wolves.py`, set `limiar_packs`): *Pack Camp* (palisade of ghostwood stakes, frost-hide tents, bone campfire, drum, pelt racks, totem, chest, wolf spawners), *Moon Shrine* (ring of eight standing stones with spirit lamps, a moon altar, offering chest), *Wolf Den* (a heather-skinned mound with a low mouth, a straw-and-fur chamber, bones, cairn and totem at the entrance, loot from `werewolf_den`).
- **Holds re-homed to the Limiar**: Moonhowl Circle (Oona), Thornhide Grove (Hesper), Ashen Warren (Dagan) and the Ashen Warcamp now stand only in Limiar biomes (`tools/realms.py`: biome tags plus a `noctis:spread` set each, ranked after the Limiar's own sites so nothing overlaps).
- **Fauna**: the four werewolf fiends (young, wild, scarred, packlord) spawn in the Limiar by biome modifier, in packs; spirits stay as the rarer, eerier layer.
- **Sound**: the biomes loop `noctis:ambient.frost` (cold wind) and a distant `art.howl` plays every one to three minutes in the dimension (`SoundLoops`).

Not verified: wolf-only crafting inputs, quest/Nemesis hooks (see section 5), and the three seats' pocket rooms are unchanged.

## 2b. Limiar: the primeval forest (owner direction 19/12/2026; implemented, observed on seeds 26012026 and 777)

The Limiar is now a dark forest country. Share of the surface (GameTest census, 6000 x 6000 blocks): Moonlit Pinewood 21.3%, Elder Wood 17.9%, Rootfall Hollow 7.2%, Fang Thicket 6.4%, Mist Grove 5.7% (58% of everything, 72% of the dry land); lakes 19%; Standing Downs 6.0%, Spirit Fen 4.4%, Howling Moors 3.9%, Moon Heath 2.6%, Fang Cliffs 2.6%, Gloam Marsh 2.1% are the edges. The mapping is `surface_biome` in `tools/limiar_world.py`.

- **Trees** (`Forest.java`, features registered through `Wonders`): *Elder giant* (56 to 103 blocks, trunk four wide narrowing to two, 5 to 8 buttress roots that follow the ground, stepped crown of tiers with open layers so light falls in shafts, branches with leaf clumps, moon vines, 40% hollow with a door and a lamp); *Elder tree* (26 to 46); *Moon pine* (28 to 54, bare trunk under the first tier); *Rootfall tree* (34 to 62, three-wide trunk standing on six to eight arches of root you can walk under, flat layered crown, hanging vines); *Thorn tree* (crooked, spikes of wood, flat plates of leaves); *Mist willow* (curtains of leaves and vines); *fallen giants* (12 to 24 blocks, mossy) and *root stumps*. Every tree writes at most 15 blocks outside the chunk of its origin (`Forest.W`), leaves are persistent so crowns never decay.
- **New blocks** (`tools/limiar_forest.py`, drawn from rules, nothing recoloured): `elderwood_log` (furrowed dark bark, rings on the ends, crafts into ghostwood planks), `moon_fern` (undergrowth), `moon_vine` (climbable hanging lichen).
- **Biomes**: Elder Wood (`silverwood`: giants, big trees, fallen giants, stumps), Moonlit Pinewood, Fang Thicket (dense thorn trees on black peat, wisp reeds), Rootfall Hollow (arched roots, giants, glow caps), Mist Grove (willows, pools, fog from 0 to 52 blocks). Fog is 0 to 88 blocks in the forests (200 on the heath), with fireflies and glow motes. Werewolf packs, the other spirits, the three wolf structures, the holds and the sanctuaries are registered in the new biomes (`tools/realms.py`, `limiar_wolves.py`, `limiar_structures.py`). Features keep clear of chunks a structure touches (`noctis:outside_structure`), so a pack camp or shrine stands in a natural glade.
- **Plateaus**: bare stone only above y 92 (84 in the moors) and on the crags; gravel only in small bald patches; ravine carver 0.02 from y 40 to 100; tors (`Wonders.tor`), pack trails, lone elders and moon-flower fields in the open biomes.

### 2d. Forest variety and depth (owner direction 19/12/2026; implemented, observed on seeds 777 and 26012026)

Phase 2 left the five forests too alike (Rootfall and Fang Thicket read the same, one flat teal leaf, a bare mint floor). Now each forest has its own leaves, trunk, floor, fog, light and particles, and the forests contain places to find.

| Forest | Leaves | Trunk | Floor | Air |
|---|---|---|---|---|
| Elder Wood `silverwood` | `amberwood_leaves` + `russet_leaves` | `elderwood_log` | `elder_litter`, `deep_moss` | warm fog, fireflies, `hang_moss` |
| Moonlit Pinewood `moon_pinewood` | `silver_needles` + `ghostwood_leaves` | `ghostwood_log` | `needle_mat` | blue fog to 96 blocks, snowflakes |
| Rootfall Hollow `rootfall` | `duskleaf` + `plumleaf` | `mournwood_log` | `root_mat`, `deep_moss` | violet haze, portal motes |
| Fang Thicket `fang_thicket` | `thornleaf` + `russet_leaves` | `thornwood_log` | `thorn_litter`, peat | plum fog to 48 blocks, crimson spores |
| Mist Grove `mist_grove` | `mistleaf` + `ghostwood_leaves` | `ghostwood_log` | `mist_turf`, `deep_moss` | grey-blue fog 0 to 40, white ash, `hang_moss` |

Works (`ForestWorks.java`, all inside the 15-block window of `Forest.W`): giant mushrooms (stalk 5 to 20, hollow dome cap per biome), trunk dens (stump 15 to 22 high, furnished chamber, ladder, deck), tree-top walkways (two giants about 18 apart, plank deck with fences and lamps, vine hatch), root caves (furnished chamber, tunnel, chest), forest brooks (winding channel into a pool). Chests use the existing `werewolf_den_*` loot tables. Preview: `WoodsShowcase` (`-PnoctisShowcase=woods`, env `NOCTIS_WOODS`, `NOCTIS_WOODS_R`). Gallery: `realms-forests-ground.jpg`, `realms-forest-works.jpg`. Chunk time 23 to 75 ms per chunk over 225 chunks (full pipeline).

Weak: Fang Thicket has no walkways (no giants); the biome ambient light override is set but its effect at full brightness is not judged; mushrooms are rare (one per scan); walkways and dens use plain planks and logs, nothing hand-built.

### 2e. Night in the Limiar: observation and tuning (implemented; observed on seed 777, one biome)

The Limiar has a fixed twilight (`has_fixed_time`), so there is no day and night to compare: "night" here means the permanent dusk. A wolf-pact player (invulnerable, survival, normal difficulty) stood in the Elder Wood and was watched for 4800 ticks (four minutes) with the preview scene `night` (`NightShowcase`, env `NOCTIS_NIGHT_BIOME`, `NOCTIS_NIGHT_TICKS`), which prints one census line every 200 ticks.

- **Before** (23 lines, 128-block radius): 20 werewolves on average (almost all young, a wild one or two, never a scarred wolf or a packlord), 22 Wailing Spirits (the most common creature of the dimension: weight 40 in every Limiar biome), 15 to 26 Lantern Moths, 5 new creatures per 10 seconds on average (59 at the start: chunk-generation spawns), and no howl at all: the Limiar had no wolf sound of its own.
- **Tuned**: Wailing Spirit weight 40 to 12 (`limiar_wailing_spirit.json`); Young Werewolf packs 2 to 4 become 3 to 5, Scarred weight 5 to 8, Packlord 1 to 2 (`tools/realms.py` `PACKS`); a new `LimiarAmbience`: a pack howls out of sight every 45 to 120 seconds, 40 to 75 blocks away (twice as often for a wolf-pact player), using the Howl art's voice.
- **After** (23 lines): 27 werewolves on average, Scarred Werewolves now always present (1 to 3), 10 Wailing Spirits, 5.5 new creatures per 10 seconds, 7 howls in four minutes (one per 34 seconds for the wolf-pact player).
- **Seen** (`docs/gallery/realms-limiar-night.jpg`): two young wolves and a scarred wolf among the trunks of the Elder Wood; the Mist Grove's grey-blue fog over a pool. A wandering Limiar NPC (the Mothkeeper) opened a dialogue on the player during the first run, so the Limiar's wander meetings do fire in play.
- **Weak**: the "packs" are not packs once they walk: 27 wolves form 17 groups when grouped by 14 blocks, so most spawn in twos and threes and scatter; the howl is not heard in the capture (the preview records no sound), only counted; one biome and one seed; the spirits and moths were not tuned; the first screenshot of each run (the sky) was wasted.

### 2c. Structure pads and furnished wolf sites (implemented, observed on seeds 26012026 and 777)

- **Merged with the structures branch (19/12/2026):** the optional `pad` of `noctis:dry_jigsaw` (`DryJigsaw.java`, `PADS` in `tools/realms.py`) is gone and so is the type. Pack camp, moon shrine and wolf den now use `noctis:grounded` like every surface structure: its survey refuses sites that are too steep, wet or in need of long pillars, it carves the hill round the footprint and fills the columns under it, and `ground.dry` (written by `tools/grounding.py`) keeps the flooded-ground check. The loam and gloamstone embankment of the old pad is not reproduced: the fill under the building takes the block it stands on. Observed in a real client on the merge branch: see CHANGELOG, 'Merge with realms'.
- Wolf Den: a larder alcove in the west wall (two drying racks, pelt rack, cache), skulls on stone blocks, bones, moon vines from the roof. Moon Shrine: four planters of moon flowers and lanterns, rival-head pikes at the stair, bones round the plinth. Pack Camp: stacked fur bales, five glow shrooms for the night watch, a second hide drum.
- Gallery: `realms-limiar-structures-pads.jpg` (top row seed 26012026, bottom row seed 777: den, shrine, camp) and `realms-limiar-structures-interiors.jpg`.

## 3. Gehena: the vampires' world (implemented; palette observed for the already-red biomes)

- **Houses**: only the three vampire houses rule land (`Gehena.BIOMES`): Charnel Fields, Glacier of Sorrow and Frozen Catacombs now belong to the Pale Dynasty; Salt of Ashes and Penitent Dunes to the Cinder Pact. The Ashen Pack and Penitent Order remain in `HOUSES` only as war hosts for raids and missions.
- **Blood haze**: the cold and bleached biomes (Ivory Wastes, Mirror Lakes, Glacier, Frozen Catacombs, Salt, Dunes, Hollow Deeps, Ember Fen) now carry a blood-dusk fog tint (`gehena_world.py` `HAZE`), so no region reads as another world.
- **Fauna**: wolves and zealots removed from Gehena ecologies; replaced by ghouls, vampire bats, feral vampires and matriarchs. `gehena_world.py` keeps the asserts that every other Overworld fiend is hosted.
- **Structures**: `ashen_warcamp` and `ashen_warren` moved to the Limiar, `penitent_monastery` to the Overworld's dry lands (badlands, desert, savanna), `penitent_fortress` left out of the sets (asset kept). New: *Blood Ossuary* (ivorite mausoleum with a blood basin, bone throne, standing coffins, ghoul spawner), *Blood Font* (ruined fountain court of blood, weeping statues), *Vampire Graveyard* (walled burying ground, crosses, urns, coffin alcove), set `gehena_ruins`.

- **Vampiric ground (commit 1, `tools/gehena_blood.py`, `tools/gehena_world.py`)**: seven new blocks graded from the pale ones by luminance onto a blood ramp: Bloodrime, Frozen Blood, Stained Bone Sand, Rust Sand, Rust Sandstone, Crimson Moss, Stained Ivorite. Glacier = a frozen sea of blood (bloodrime plains, frozen-blood plates, veined flesh cracks, dead trees, no blue frostpines); Ivory Wastes = stained bone desert crossed by flesh veins; Mirror Lakes = polished nightstone shores and crimson moss around lakes of blood; Salt of Ashes = ash and blood sand; Penitent Dunes = rust sand and rust sandstone. New set pieces (Java `Wonders`): ruined gothic arch with chain and hanging lantern, gallows with chained lanterns, dead trees (twisted trunk, climbing limbs, blood vine), blood veins (ribbon of veined flesh with blood mud rim), skull heaps. Structures converted at generation use the same blocks (`Purity` kits). The dimension's light is redder and dimmer (`sky_light_color #e8808e`, `ambient_light_color #401a22`), and the fog tint keeps its haze.

Not verified: the new structures in natural Gehena; the Seats of Rada, Naamah and Steinar stay where WORLD_MAP.md puts them.

## 3b. Gallery (real client, natural generation)

- Forests (owner direction): `realms-limiar-forest-before-after.jpg` (four rows, before left, after right), `realms-limiar-forests-ground.jpg` (all five forests on the ground, two seeds).
- Limiar after: `realms-limiar-after-a.jpg`, `realms-limiar-after-b.jpg` (seed 26012026), `realms-limiar-seed777.jpg` (second seed). Structures: `realms-limiar-structures.jpg` (pack camp, moon shrine, wolf den); templates: `realms-limiar-wolves.png`.
- Gehena after: `realms-gehena-after.jpg`; vampiric ground: `realms-gehena-blood-aerial.jpg` and `realms-gehena-blood-ground.jpg` (seed 777, eight biomes; seed 26012026 judged by eye, not kept); structures `realms-gehena-structures.jpg`; templates `realms-gehena-vampires.png`.
- The Fang Cliffs fog was darkened after the capture of `realms-limiar-after-b.jpg` (it still shows the washed-out haze); not re-captured.

## 3c. Known weak points (honest list)

- The new structures stand on a flat round pad that can sit proud of sloping ground (a short vertical skirt of stone shows on the low side). A blended skirt or a per-structure terrain fit is the next step.
- The Wolf Den mouth and chamber were checked in the template render and the GameTest data, not walked through in the client.
- Gehena ground is now vampiric (3 above), but: (fixed in 3d: Ivory Wastes, Salt of Ashes and Penitent Dunes now read red); a Mirror Lakes sample can sit on open blood with grey terraces from the neighbour biome. Bats and gloom are the existing fauna and haze, not new. No new hanging chains outside the gallows and arches.
- Pads: the wolf-den chamber is dark (only glow shrooms and the fire pit light it); the pad was seen on two slopes only (a steeper site is refused rather than shaped, so such a pack camp simply does not generate there); the camera at `pack_camp_a` of seed 777 sat inside the wall (preview artifact).
- Two seeds were judged by eye. The forest tour samples one place per biome, so lakes and edges decide what a seed shows; the aerial views are fogged (fog ends 52 to 88 blocks) and mostly show sky, the ground views carry the evidence.
- Built since (section 2d): tree-top walkways, trunk dens, root caves, giant mushrooms, a leaf set per forest, brooks. Still not built: rivers as a density feature, tree houses with rooms, boats on the pools.
- Cost measured in 2d: 23 to 75 ms per chunk over 225 chunks around each forest (full first generation); no baseline from before the forest work exists, and a "Can't keep up" warning was seen once in the earlier tour.
- Seat markers in the Limiar holds are not built (section 5); wolf-only crafting, `Faction.home` filtering and Limiar `REACH_PLACE` are in 5a.

### 3d. Gehena stragglers: Ivory Wastes, Salt of Ashes, Penitent Dunes (implemented, observed on seed 777)

The three biomes that still read grey, dark or olive are now blood country (`tools/gehena_world.py`, `Wonders.deadWood`):

- **Ivory Wastes**: stained ivorite only on the steepest 28% of the noise, bone mass pillars rarer, the floor is blood sand, stained bone sand, veined flesh and rust sand; trees are red-barked `thornwood` instead of bonewood; fog haze 0.8; grass and foliage pulled to rose.
- **Salt of Ashes**: char loam, rust sand and blood sand instead of ash sand; the ceiling and underlayer are rust sandstone, not saltstone; cinderwood trees instead of bonewood; fog haze 0.8.
- **Penitent Dunes**: red thornwood replaces the olive dunecypress groves, grass and foliage are rust-red, fog haze 0.7.
- Every dead tree of Gehena (`dead_trees`) now grows red thornwood or cinderwood, never pale or olive snags.
- **Observed** (real client, natural generation, seed 777; `docs/gallery/realms-gehena-stragglers.jpg`, ground, close ground and air views of all three): all three read red; the Ivory Wastes keep pale bone pillars in a crimson floor. Chunk time with the structures and trees: 53 to 113 ms per chunk over 81 chunks.
- **Weak**: the Penitent Dunes are now a very saturated red and lose some of their desert read; Salt of Ashes has fewer bone silhouettes than its name promises; one seed, ground and air only; the Mirror Lakes and Hollow Deeps were not touched.

## 4. Collisions

Every re-homed set has `exclusions` against the Limiar's own order (dais, sanctuaries, sites, then warcamp, warren, circle, grove, packs); Gehena sets lost their exclusions against the moved warren and monastery. `LimiarGenTest` and the census scripts count the new sites. The structures worktree may carry its own Gehena spacing: if both land, re-run `tools/spacing.py` then `tools/realms.py` and keep the latter's output for the holds listed above.

### 5a. Wolf hooks that need no new Seats (implemented; mission logic test-only, not played)

- **Faction home** (`Denizens.Faction.home`, `Faction.livesIn(realm)`, `Denizens.realm(level)`): Vesper, Dawn (also Gehena: the Seraph Gate), Penitent, Bjornheim and Frostfang (also the Limiar: the Moonhowl Circle, the Thornhide Grove and the Moon Shrine) live in the Overworld; the Court of Thorns, Pale Dynasty and Cinder Pact only in Gehena; the Ashen Pack only in the Limiar.
- **Missions follow the realm**: a hunt (`DialogueQuests.target`) only names a Nemesis of a faction that lives where the giver stands; kill quests (`Denizens.quarry`, `DialogueQuests.cullMob`) ask for Gehena's fiends in Gehena, and in the Limiar for its spirits and the stray and scarred wolves (`Fiends.limiarQuestKinds`), never an Overworld monster; gathering quests (`Denizens.wants`) ask for Limiar goods (spirit pearls, spirit quartz, mirror silver, silverbloom, pelts) there and for blood goods in Gehena.
- **Limiar `REACH_PLACE`**: a relic quest given in the Limiar sends the player to a real wolf place the world brain knows (Moon Shrine, Wolf Den, Pack Camp, Moonhowl Circle, Thornhide Grove or Ashen Warren, 60 to 320 blocks away); the objective names it ("Travel to the Moon Shrine (x, z)"). The relic itself is a Limiar good.
- **Hold markers**: `pack_camp`, `wolf_den` (Ashen Pack) and `moon_shrine` (Frostfang) are now sites of `WorldBrain`, so the brain records them as settlements like the holds.
- **Wolf-only crafting inputs**: the Initiate pieces and lanterns of three werewolf lines ask for a Limiar good as their third ingredient (`Bloodline.REAGENT`, `tools/arsenal.py`, `tools/decor.py`): Moonhowl a Spirit Pearl (was a feather), Bloodmaw Spirit Quartz (was a bone), Thornhide Silverbloom (was moss). Frostfang and Bjornheim, the Overworld wolves, keep theirs.
- **Weak**: a pack in the Limiar has no Nemesis hunt to give (its bloc has no enemy faction there), so only cull, relic, supply and bring quests are offered; a Frostfang lodge in the Overworld still asks Overworld things, so Frostfang as a whole is not Limiar-only; the hold markers add settlements to the brain (cost not measured); nothing was played in the client: the checks are `LimiarGenTest.forestsAndHooks`.

## 5. Plan, in order

1. Seat markers: Oona/Hesper/Dagan Seats inside the Limiar holds; vampire Seats in the Gehena courts (WORLD_MAP.md Phase 5).
2. (done, 5a) Faction home for missions, `REACH_PLACE` to the Limiar places.
3. Werewolf-only crafting inputs from Limiar drops (fur, fang, moon-silver) and moving the clan minerals' rites to Limiar-first.
4. More wolf kinds with their own tricks, Nemesis hooks for packlords.
5. Vampire-only resources in Gehena (blood-gem tier) and a blood-court estate (large structure).
