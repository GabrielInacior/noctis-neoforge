# The people of the towns

Every settlement the world brain knows (the sites of `WorldBrain.SITES`: towns, cities, castles, lodges, camps and outposts of the
nine factions) is peopled while a player is near. Code: `Populace` (who, how many, what is remembered), `TownLayout` (where they can
stand), `TownFolk` (the body), `TownLook` (faces and tools), `TownBarks` (what they say).

## Who is there

| | tier 1 (outpost, camp) | tier 2 | tier 3 (town) | tier 4 | tier 5 (city) |
|---|---|---|---|---|---|
| townsfolk, before residents thin them | 16 | 32 | 72 | 100 | 130 |
| guards (not on peaceful) | 2 | 3 | 4 | 6 | 8 |
| trades that are never missing | merchant | merchant, smith, alchemist, and the house's own | all five | all five | all five |

- **Residents of the trades** are the `Denizens` the structures already place. Where a settlement has nobody of a trade, a *keeper*
  is made at a fitting workplace (counter, forge, brewing stand, lectern, table). A keeper is a normal resident: shop, dialogue, quests.
- **Specialties.** What each house is known for (furniture, arms, ores, provisions and so on) is sold by one of the five trades, so
  the rule above gives every specialty a seller. The keeper or resident of that trade carries its tool (`TownLook.SPECIALTY`, the
  same table as `tools/trade_catalog.py` on the commerce branch; keep them in step).
- **Townsfolk** (`noctis:townsfolk`): labourers, porters, farmhands, artisans, miners, water carriers, sweepers, tavern regulars,
  clerks, lamplighters, foragers and travellers (a guest of another house of the same blood). No children. The mix differs by faction.
- **Guards** are clan raiders on the town's streets, with the same posts, patrols and alarms as the war-post guards. They count toward
  the cap of the war posts, so a town with posts does not get a second garrison on top.
- Townsfolk in a town with many residents are thinned (`wanted = clamp(base - residents / 4, base / 2, base)`), and at most 260 are
  alive in one level.

## Where the crowd gathers

`TownLayout` turns the spots into **stations**, one person to each: whole places (a market stall with its counter and queue, a ring
of people talking, a tavern's seats, a forge, a field, a gate with its pair of guards) rather than people scattered over the streets.
Open places near the densest run of stalls come first, and one place is filled before the next is started. At its station a body
holds a pose: talking with gestures, working with the arm, waiting in a queue, sitting on a stool, bench or chair, or standing.
In play the town puts its people on the stations nearest the players (within 72 blocks, in bands of 24), so the crowd is where
somebody is. Nobody appears within 20 blocks of a player, except in the first filling of a town: after a teleport straight into a
square that was not being peopled, the places beside you stay empty until you step away.

## Their day

The schedule is the pact's (`NpcBrain.scheduled`): about half of a vampire town's people rest by day and keep the night, the Packs
work by day and gather at dusk and at the full moon, the hunter towns turn in at night while the lamplighters walk. An alarm of the
settlement sends them home. A body walks between its work, the square or tavern, and its bed; porters, sweepers, lamplighters and
travellers make rounds.

## Looks

Residents and townsfolk are composed from the parts of the Nemesis bodies (`tools/nemesis_parts.py`): faction clothes by rank, face,
hair, beard, ears for the Packs, hat, and the tool of the work (hammer, pickaxe, hoe, fork, broom, buckets, basket, sack, book,
tankard, lantern, staff and others). There are 24 faces per faction and work; a client builds each look once and keeps the last 384.
The named voices of the story keep their own bodies (`CastLook`). This replaces the one hand-made rig per faction and trade
(`rigs/npc_*`), which are no longer drawn for residents.

## What they say

Right click: one line in the chat. In passing: now and then a line above the hot bar (at most one in 45 seconds per player). The line
follows, in this order: siege, alarm, the town burned, the listener in beast shape, the listener hated; hunger, occupation, war;
honoured or a stranger of another blood; night or day, then the talk of the work and of the pact. All text is in `en_us` and `pt_br`
(`tools/i18n_people_pt.py`).

## Life and death

- A townsperson carried off by a raiding party of another faction counts as lost and is not replaced until the next day, like a
  death.
- Townsfolk are made a few a tick (at most 2), so arriving at a town does not make everybody at once. A body is removed beyond 96
  blocks from every player; one with nobody within 24 (posed) or 56 (walking) blocks has no AI and only holds its pose, and is put
  straight on its next station if nobody can see it.
- Townsfolk, keepers and the town's extra guards are **never written to the save**. They appear when a player comes within 80 blocks of
  the town's edge and leave beyond 128. The same names and faces come back.
- What is saved (`data/noctis/populace`): the dead (a townsperson or keeper is replaced after a day, by somebody new), a fallen
  guard (no replacement guards for a quarter of a day), residents placed by the structure who died (a *vacancy*; somebody takes the
  post after a day, two days in a troubled town, out of sight), and how full the town is.
- The town's state sets how full it may be: thriving 100 %, strained 80 %, starving 60 %, occupied 60 %, besieged 50 %, burning 35 %,
  fallen 0. It drops at once and climbs back over a day. A town that changes hands changes people.
- Killing or striking a townsperson is the same crime as with a resident (grudge, esteem, witnesses, alarm). Townsfolk count as
  mortals for the Veil and a vampire may feed on them.
- **No block is ever placed or broken.**

## Where they stand

`TownLayout` reads the blocks of the built structure (its pieces only, within 96 blocks of the centre), about a millisecond a tick,
one column at a time; the flood fill that follows runs off the server thread.
A spot is a sturdy floor or path with two free blocks and at least two open sides, and not on a ledge with water a few blocks
below and beside it (the bank outside a town wall). Parts of the town with no bed or workplace and
fewer than 400 cells are thrown out (roofs, sealed pockets), and so is any open spot high above the ground beside it. Every spot is
checked again at the moment somebody appears there. Limits: a town whose chunks are not all loaded is read without the far ones and
read again, beside the old reading, when the player walks in (at most three times); a large flat roof with a way up can still be taken for a floor.

## Existing worlds and settings

Old worlds get their people when a settlement's chunks load (the brain registers the settlement; nothing is migrated). Server config
`townsfolk = false` turns the whole layer off; it also needs `worldBrain`. Structures that are not settlements (dungeons, crypts, the
Bjornheim mead hall on its own, ruins) are not peopled.

## Pictures

Preview client, generated world. [Before and after the second round](gallery/people-before-after.png) from the same camera places; all views of the second round [by day](gallery/people-day.png) and [by night](gallery/people-night.png).
