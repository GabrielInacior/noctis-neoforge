# Targeted quests and open searches (22/12/2026)

Every quest and story step is one of two kinds. The offer on the dialogue screen, "About the work", and the journal entry say which.

- **A, targeted.** Something particular in a particular place (a nest, a camp, a named enemy, a stolen thing) or a particular person. A place is marked on the map, compass and HUD; a person's marker is where they are. Nothing is raised at acceptance. What waits at a place appears only when the player travels to it (within 96 blocks), out of sight or already inside the camp, never beside the player. A column of smoke marks a camp.
- **B, open search.** Common creatures and ordinary goods. Nothing is spawned and nothing is marked; any kill counts, wherever it happens, and the journal says where the creature or the item is usually found.

## Templates

| Template | Kind | Why | Objectives and what appears | How the player is led |
|---|---|---|---|---|
| hunt | A | a named enemy | KILL_NEMESIS: the Nemesis takes a body at its camp, 180 to 280 blocks from the giver | marker with a 40 block search radius, smoke, journal line |
| bounty | A | a named enemy | as hunt | as hunt |
| cull, open | B | common creatures | KILL_MOB: nothing | no marker; journal says night and unlit ground, or the biomes of Gehena / the Limiar that spawn it |
| cull, nest | A | the giver knows of a pack (only a guard or an elder offers it, never creepers) | KILL_MOB inside 48 blocks: up to 8 alive, a leader with double health; Overworld zombies, skeletons and spiders only after dark; the rest gathers again 10 s after a pack is gone | marked area 170 to 260 blocks out; only kills there (or of pack members) count |
| relic | A | a stolen thing | REACH_PLACE, then FETCH_ITEM: the relic and 2 to 4 raiders guarding it; laid again if it was lost before the turn-in | marked ground, 160 to 240 blocks out (Limiar: a wolf place 130 to 360 blocks out) |
| funeral | A | a particular grove | REACH_PLACE, SURVIVE: nothing appears | marked ground, 130 to 190 blocks out |
| rivalry | A | a particular doorstep | CHOOSE with the giver, then SABOTAGE with the letters: nothing appears | marker on the giver, then on the ground 140 to 220 blocks out |
| succession | A (person) | a choice made to somebody's face | CHOOSE: nothing appears | marker on the giver |
| escort | A | a particular walker and road | ESCORT: an ambush at half way, rising 24 to 36 blocks away out of sight | marker on the destination |
| defence | B then A | iron is ordinary goods, the siege is at the giver's door | DELIVER_ITEM, then PROTECT: three waves after dark, half a minute after a horn, out of sight where the ground allows | source of iron in the journal; marker on the recipient once iron is carried; marked walls |
| masquerade | A (person) | one witness | TALK_TO, CHOOSE: the witness is a resident or villager already there | marker on the witness, distance on screen |
| supply | B | ordinary goods | DELIVER_ITEM: nothing | journal says where each good comes from; marker on the recipient once something is carried |
| amends | B | tribute is ordinary goods | DELIVER_ITEM, TALK_TO: nothing | as supply |

Objective kinds no template uses today: FEED, BREW, CRAFT (open search, no marker) and OBSERVE (only with an operator or a future template).

## Story steps

All story steps are A in the sense that they lead to a place or a person, and none spawns anything except the two staged trials below. The marker and the "Where:" line come from `Guidance`.

| Thread | Steps | Led to |
|---|---|---|
| first_light | oath, vow | the Hall of Oaths |
| first_light | house | anywhere (the pact chain opens it) |
| house_vampire, house_wolf, house_hunter | all | a town of Vesper, Frostfang or Dawn |
| pane, witness_road (lamp, lit), last_crossing (hear), turns (compact), door (testimony, deed, chronicle) | | the Hall of Oaths |
| pane (registers), witness_road (over), hospice_night | | the Lantern Hospice |
| register | in, read, choose / after | Vesper Manor / a town of Vesper |
| deserters, bell, last_boat, turns (dawn, pack, vesper) | | their named site |
| cradle, turns (gehena), witness_road (gehena) | | Gehena |
| last_crossing, witness_road (limiar) | | the Limiar |
| town, door (corona) | | anywhere (open) |

Staged fights: `prologue` rises around its mentor as part of the scripted first night (unchanged). `lim_vigil` (a vigil held on purpose) no longer rises on the spot where it was asked for: it starts at least 30 s later. `crd_collectors` also waits until the player is 48 blocks down the road. Their foes appear 14 to 18 blocks away. Capstone trials are started by the player with a command and are unchanged.

## Rules of the hunting grounds (`Hunt.java`)

- Site choice (at the offer, generator only): not ocean or river, not a settlement, not within 96 blocks of a respawn point. Placement (on arrival): solid dry floor with two blocks of air, block light under 8, no bed within 24 blocks. Claims and player builds without beds or light are not detected.
- A player sees nothing appear: never nearer than 24 blocks; between 24 and 72 only behind the player or behind cover.
- Persistence: pack members are persistent and tagged with the quest and a generation. Older generations and members of ended quests are refused when their chunk loads. Ending a quest removes the loaded ones.
- Two players: each has their own quest and their own ground (the site is salted with the player). A kill counts for the player who made it. At most 8 alive per quest and 32 hunt creatures around a player.
- Peaceful: no monsters appear; the journal says to raise the difficulty. Deadlines still run.

`HuntTest` walks every template to completion through the game's hooks and fails on an objective kind it has no way to do; it also checks that every creature a cull may name spawns in some biome.

## Other work outside the quest engine

| Source | Kind | Where the player is told |
|---|---|---|
| Noble's house contract: slay creatures | B | Vanilla creatures: a line saying when and where they walk. Gehena and the Limiar only name creatures their own biomes spawn, and the line lists them |
| House contract: kill guards of a rival clan | B | their towns and posts |
| House contract: bring a material | B | the creatures that drop it, else the Codex |
| House contract (rank 4 and up): slay a Trial boss | B | its lair, or its Trial at a ritual altar |
| Bounty Board (Dawn) | B | the same "when and where" line, on taking and on checking |

Nemesis posted bounties and the Estate hunt calls are not quests of this engine and were not changed.

A camp whose whole ground turns out to be unusable (water, lava, floodlit) moves its mark 72 to 120 blocks and says so.
