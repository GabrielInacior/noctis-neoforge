# Roadmap: next epics (set by the project owner, 16/12/2026)

Do these **one at a time, with full focus**, in this order, after the boss, ally and prop work in flight is finished and verified.

## Epic 1 (highest priority): interiors and streets, structure by structure

Go through **every structure, one at a time, room by room**, and make the inside coherent and beautiful. Applies to faction bases, cities and megacities, hunter forts, villages, dungeons, cathedrals, castles, towers, and the chests inside them.

Known problems to fix, not a complete list:
- Furniture placed at random, in places where it makes no sense, not fitted to walls or floors.
- Stairs that lead nowhere or do not connect floors; floors that do not meet walls.
- Loot chests with no logic (wrong room, wrong tier, empty or floating).
- Streets (exterior): stray furniture, lamp posts, benches and market stalls out of place; broken alignment of street dressing.
- Each room needs a purpose (bedroom, library, kitchen, armoury, chapel, cell, laboratory, treasury) and furnishings that belong to that purpose, using both Noctis blocks and vanilla blocks, with the faction's dominant colour and architecture.

Method: write an audit per structure (room list, what is wrong), fix the generator, regenerate, then view it in game (`tools/structures.py`, `tools/dressing.py`, `tools/roof_dressing.py`, the preview scenes `wards`, `courts`, `abbey`, `arenas`, `-PnoctisShowcase=...`). Run `tools/check_dungeons.py`. Keep a checklist of structures done in `docs/TESTING.md`.

## Epic 2: block texture density

Every block texture in the mod is too smooth next to current vanilla. Vanilla textures have many more distinct pixels, gradients and fine variation inside a block face (it reads like 64x64 detail packed into 16x16); ours read like 16x15 with large flat patches.

Plan: compare each block family side by side against the matching vanilla block (stone, deepslate, planks, logs, bricks, dirt, sand, ore, glass), then rework the generators so each face has 3 to 6 tone ramps, per-pixel dithering of neighbouring tones, grain direction, cracks and edge wear, and no large flat fills. Cover **all** blocks (Gehena terrain, wood variants, decoration, furniture, stained glass, ores). Validate with a contact sheet next to vanilla at 1x and 8x.

**Status (16/12/2026):** first pass implemented as `tools/density.py` (554 faces, all families above except the illustrated ones and sprites), metrics and method in [BLOCK_TEXTURES.md](BLOCK_TEXTURES.md); judged in contact sheets only, still needs a client look. Open: separate crack and chip polylines, a lower palette cap, and the structure-heavy faces that change least.

## Epic 3: item icon density

The same density problem affects the item icons mentioned earlier (weapons, armour, books, gems, charms, eggs). Rework them with the vanilla comparison method: same silhouette footprint, but with vanilla-level pixel density, shading and highlights. One family at a time, with a contact sheet against vanilla after each.

## Epic 4 (largest and most complex; start only when the work above has run out, then go deep and low-level)

Make the faction system and the faction AI a **living supernatural world**: intelligent, immersive, reacting to the world "like a big brain". The owner wants territories, NPCs that react, and a world that feels alive. Work minutely and with no hurry; low-level engineering is welcome.

Ideas to design and build (not a final list): faction territories with influence maps that grow, shrink and contest each other; scouts, patrols, raids and sieges that respond to what the player and the other factions do; economy and supply (food, silver, blood, weapons) that drives behaviour; rivalry, alliance, war and truce between the vampire, werewolf and hunter societies; NPC daily routines (sleep, work, pray, patrol, trade, flee at dawn or at the full moon); memory and reputation per NPC and per faction (who saw you do what, rumours spreading through towns); reactions to time of day, moon phase, weather, Gehena mist, fire, bloodshed, your transformation; dynamic events (raids on villages, hunts, rituals, plagues, sieges of castles); a world director that spawns stories on purpose; persistent state that survives restarts; server-friendly performance budgets.

The design document is written: [docs/FACTION_AI.md](FACTION_AI.md) (audit of what exists, the `WorldBrain` data model, ten systems, per-pact identity, performance budget, a ten-step build order and the test plan). Build it step by step, each step playable and tested.

## Also pending (from the earlier slices)

- Boss signature attacks and props (in flight), distinct ally models (in flight).
- The same "not just a recolour" rule for factions, bloodline arts and every effect: each faction and each art needs its own mechanic and visual, not a colour swap.
- Gehena blood moon (still only a halo), per-skill 3D models and effects, Blood Web v3 (attributes, oath-unique passives, active skills), art teaching between factions, altars and the Codex images, missing translations (about 14 plus 13 ally names), installing the 0.3.2 jar in the Prism instance.

## Gehena generation fix (asked by the owner, 16/12/2026; after the polish epics, parallel to Epic 4)

Observed problems: almost only the orange/red biomes appear (biome distribution is badly skewed); structures spawn one next to another (hurts the faction brain, which wants clearly separated territories); vanilla terrain blocks (dirt, grass, stone, sand, gravel, deepslate...) appear in the terrain, and Gehena must be 100% Noctis blocks; Overworld monsters spawn in Gehena; the new Gehena monsters (fiends, feral variants, undead variants) do not spawn per biome as designed. Fix at the generator level (tools/gehena_world.py, noise settings, biome source, spawn lists, structure sets), verify with the natural-generation capture and a biome/block census.

## Epic 6: dialogue, Journal and generated quests (approved 17/12/2026; design in docs/DIALOGUE.md, not started)

A dialogue screen (not the chat), a full-screen Journal with a Choices tab, twelve quest families generated from the WorldBrain and the Nemesis roster, hand-written Bloodlines-style chains, a choices system with weights, ripples and a conscience axis. Text in English and pt_br first. Build order: Nemesis phase 1, then D1 engine, D2 dialogue, D3 screens, D4 generators, D5 chains, D6 balance. Design pages: docs/NEMESIS.md and docs/DIALOGUE.md.

## Epic 5 proposal: Nemesis system + full-screen menus (asked 16/12/2026; design only, not started)

Idea from the owner: a Shadow-of-Mordor-style Nemesis layer on top of the WorldBrain. Each faction gets a rank ladder (grunt, veteran, captain, general, elder, boss). A resident or raider that kills the player, survives a fight or earns kills over time is promoted, gets a name, traits, strengths/weaknesses, a memory of the player and a visible rank, and can become a minor boss, general or elder with its own arena behaviour and drops. Defeating or dishonouring one has consequences in the brain (grudge, rumours, power vacuum, succession). Build on `WorldBrain` (settlements, ledger, rumours), `NpcBrain` (Mind/memory) and `Ladder` (grudge rungs, bounties, raidPressure). Also: the Clans screen is redone full screen with a detailed page per clan (hierarchy of ranks, known nemeses, territory map from `/noctis world regions`, relations, standing), and ALL mod menus (Grimoire, Blood Web, Art Library, Codex, Clans, Hall) become full screen.
Recommended order: raids (FACTION_AI step 5) first, then Nemesis ranks/promotion, then the full-screen UI pass.

## Tents (observed 17/12/2026, not yet fixed)

The canvas roof blocks (`*_tent_roof`, `*_tent_ridge`, `*_tent_pole`) read as tile roofs: the texture has the same rhythm as the shingles. The gable ends of the Velvet Caravan and the Winter Moot are a white checkerboard of wool squares, and the 30 tents of the Ashen camp are the same A-frame repeated. To do: a canvas texture and model (stitched panels, rope lines, a sag between poles), entrance flaps, three or four tent shapes (A-frame, round pavilion, lean-to, long hall), poles that stand, a bedroll, chest and lantern inside each, and generators that vary size and colour per tent. Look with `-PnoctisShowcase=structs -PnoctisIds=velvet_caravan,winter_moot,towns/ashen_warcamp/tents`.

## Structure lint follow-ups

`python tools/structure_lint.py` still reports stairs that lead nowhere, roofs with a missing shingle and floating furniture. Calibrate the roof-gap rule (it flags slots in valleys), then patch them in the generators and rerun `tools/structure_repair.py`.
