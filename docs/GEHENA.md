# Gehena generation (16/12/2026)

Owner's complaint: only the orange and red biomes appear, structures stand next to each other (bad for the faction brain), normal dirt and stone are generated, Overworld mobs spawn, the new monsters do not. This page records what was measured, what was changed and what to look at in game. Numbers come from `python tools/gehena_census.py` (replica of the noise router, see TOOLS.md) and from `GehenaGenTest` (the real biome source).

Status words: **implemented** = in the files, **tested** = GameTest or census passes, **to see in game** = not yet seen in a client.

> **Vampire pass, 19/12/2026 (branch wt/realms, see [REALMS](REALMS.md)).** Gehena is the vampires' world: the three vampire houses now rule every biome (Charnel Fields, Glacier of Sorrow and Frozen Catacombs to the Pale Dynasty, Salt of Ashes and Penitent Dunes to the Cinder Pact), the cold and bleached biomes carry a blood haze in the fog, wolves and zealots are gone from the ecologies, the Ashen and Penitent holds left (Limiar and Overworld), and three vampire ruins were added (blood ossuary, blood font, vampire graveyard, set `gehena_ruins`). The text below is the 16/12 diagnosis.

## Diagnosis (before)

| Finding | Measured |
|---|---|
| One climate band fills the sky | The temperature noise used the Overworld's `xz_scale` 0.25 (wavelength about 4000 blocks), so a whole play area sat in one temperature band. Humidity almost never left the middle band, and the old humidity edges (-0.25, 0.3) made it nearly unused. Continents were shifted by -0.12: 44% ocean. |
| Sanguine Sea (red) | 36.8% of the surface, one region about 6450 blocks across. Thornlands 14.1%, ivory 10.5%, glacier 8.6%; salt of ashes 1.6%, ember fen 2.3%, spires 3.5%. |
| Vanilla blocks | Noise settings, surface rules, carvers and features were already pure (the only hits were the carvers' inactive `debug_settings`). The 16 Gehena structures use 222 templates that place about 70 000 vanilla blocks: calcite 3772, dirt 1725, sand 1374, sandstone 1299, snow_block 1032, gravel 836, packed_ice 600, grass_block 589, netherrack 579, granite 415, coarse_dirt 164 and others. That is the "normal earth". |
| Mobs | Every Gehena biome kept the Overworld spawns (zombie, skeleton, spider, creeper, witch, enderman, bat, fox, rabbit, squid, glow squid, axolotl, polar bear) next to 3 or 4 natives; none of the 27 Overworld-roster Fiends lived there. |
| Structures | 13.2 starts per 100 x 100 chunks. 35% of the starts had a neighbour closer than 12 chunks, 40 pairs within 6 chunks. Worst: dynasties + seraph_gate (34), dynasties + giants_gehena (23), seraph_gate + sunken_cathedral (16). Exclusion zones existed only against `gehena_cities`; monastery and seraph gate had none. |

## What changed

1. **Biome distribution** (`tools/gehena_world.py`, implemented, tested). `TEMPERATURE_SCALE` 0.8 (bands about 1300 blocks), `CONTINENT_SHIFT` +0.10, new temperature/humidity/erosion edges and a land grid with coherent neighbours: cold (ivory wastes, glacier of sorrow, mirror lakes), mild (thornlands, weeping grove, sanguine sea), hot (charnel fields, salt of ashes, penitent dunes, ember fen, obsidian spires). Cave biomes keep their depth bands and follow the climate (frozen catacombs under the cold, flesh maw and vein caverns under the hot).
2. **Spawns** (implemented, tested). All categories of every Gehena biome are empty except `monster`, which holds only `noctis:` Fiends: the biome's own natives plus its `ECOLOGY` entry (6 to 11 kinds each, a dominant house, the 27 Overworld-roster kinds placed as wanderers). `Fiends.java`: Overworld-roster Fiends that spawn in Gehena are scaled to the biome's depth tier (health x1/8/12/16, damage x1/4/5/6 as the natives); the aquatic kinds of the sea and lakes spawn in blood or on the shore.
3. **No vanilla terrain** (implemented, tested at table level, to see in game). `Purity.java`: when a new chunk of Gehena is generated, plain vanilla terrain (grass, dirt, sand, gravel, mud, stone family, netherrack, deepslate, basalt, snow, ice, clay, moss) becomes the ground kit of the biome it stands in (thorn sod and rose loam in the thornlands, pale sod and ivorite in the ivory wastes, rimeslate and rime snow in the glacier, and so on). Walls, bricks, glass, sandstone, calcite, furniture and every other building block of a structure are left alone. Lava becomes hellfire and water becomes blood, as before. The census allowlist is air, cave air, bedrock (void floor), lava, fire and soul fire.
4. **Structures** (`tools/spacing.py` + `Spread.java`, implemented, tested by simulation). `noctis:spread` accepts an `exclusions` list (several `other_set`/`chunk_count` entries, limit 16 like vanilla). `tools/spacing.py` ranks the Gehena sets and every set keeps clear of all the sets above it; the ranking must stay acyclic.

| Set (rank) | Spacing / separation before | after | Keeps clear of (chunks) |
|---|---|---|---|
| gehena_cities (1) | 102 / 51 | 70 / 44 | - |
| giants_gehena (2) | 51 / 26 | 64 / 40 | cities 14 |
| ashen_warren (3) | 35 / 14 | 44 / 24 | cities 14, giants 13 |
| penitent_monastery (4) | 35 / 14 | 44 / 24 | + warren 12 |
| seraph_gate (5) | 70 / 32 | 72 / 44 | + monastery 12 |
| sunken_cathedral (6) | 38 / 16 | 56 / 34 | + gate 12 |
| dynasties (7) | 26 / 14 | 48 / 30 | + cathedral 12 |
| velvet_caravan (8, shared with the Overworld) | 58 / 24 | 58 / 24 | all of the above 12 to 14, giants_overworld 6 |

   Gehena-only sets are not part of the Overworld's generator state, so these exclusions cost the Overworld nothing. The `Config` rarity multiplier still scales spacing and separation (`Spread.scaled`); at a large multiplier the gaps grow with it, at a small one the exclusions still hold.
5. **Features and structures**: the `noctis:outside_structure` filter is already on the 90 surface features of Gehena (trees, wonders, spires); nothing to change.

## Census, before and after

| Biome | Share before | after (replica, 6 seeds) | after (real noise, test seed, 6000 x 6000 blocks) |
|---|---|---|---|
| sanguine_sea | 36.8% | 17.8% | 21.5% |
| glacier_of_sorrow | 8.6% | 11.1% | 15.6% |
| ivory_wastes | 10.5% | 8.4% | 11.5% |
| thornlands | 14.1% | 9.3% | 9.2% |
| weeping_grove | 4.4% | 10.0% | 7.9% |
| salt_of_ashes | 1.6% | 9.1% | 5.7% |
| ember_fen | 2.3% | 8.7% | 3.0% |
| charnel_fields | 6.8% | 6.8% | 7.6% |
| mirror_lakes | 6.8% | 7.5% | 7.6% |
| penitent_dunes | 4.7% | 6.0% | 5.6% |
| obsidian_spires | 3.5% | 5.4% | 4.3% |

Distinct surface biomes within 3000 blocks of a point: 11 in every sample (before: 5.8 within 1000 blocks on average, one point saw only 1). In 6000 x 6000 windows the rarest biome (spires) is under 1% in only 1% of windows. Structures: 4.4 starts per 100 x 100 chunks, nearest neighbour at least 13 chunks (median 22), none closer than 12 (before 13.2 and 35%). Mob lists: 0 vanilla mobs (before 13 kinds in every biome), 67 of 67 Fiends placed, 6 to 11 kinds per biome.

## Not changed on purpose

- The structure templates still contain vanilla blocks (222 templates, 70 000 blocks, mostly building material and furnishing; `tools/gehena_palette.py` remaps seven of them). They belong to the structure generators of another author. `Purity` converts their terrain blocks when the chunk is generated; building blocks stay as designed. `tools/gehena_census.py b` lists what remains.
- Bedrock stays vanilla (void floor).

## Hand checks in game

See TESTING.md, "Gehena generation".

## Features stay outside structures (19/12/2026)

Non-ore placed features of Gehena and the Limiar (lakes, pillars, stalactites, spikes, crystal fields, geodes, springs, deco) carry the `noctis:outside_structure` placement. Before, about 85 of them could cut through buildings. The start census itself found no overlaps (docs/GENERATION.md).

## Ores (20/12/2026, branch wt/ores)

Abyssal slate now holds a twin of every ordinary ore: Abyssal Coal, Copper, Iron, Gold, Redstone, Lapis, Diamond and Emerald (the first four existed as `Flora.DEEP_ORES`; they moved into `RealmOres.java` with the same ids), beside the older house ores (hemolite, umbral quartz, gehenite, iolite, saltpetre, royal garnet, veil silver, cinder opal). Harder than deepslate ore, richer per block, glowing where it fits (embers, wire, stars, shards, clots). Emerald only under the Obsidian Spires and the Glacier of Sorrow. Placement, drops, tiers and numbers: [ORES](ORES.md). Written by `tools/gehena_world.py` (`ABYSSAL`), checked by `tools/ore_check.py` and the `OreTest` GameTest.
