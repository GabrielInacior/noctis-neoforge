# Nemesis system (design, 17/12/2026; status: phase 1 core built, phases 2 to 4 designed)

The owner asked for a Shadow-of-Mordor-style Nemesis layer, fully working and built down to the low level, with a full-screen Clans screen. This page is the contract. Phases and tests are at the bottom. Phase 1 (section 8) is implemented; everything else is still design. Section 10 says what is real.

## 1. What a Nemesis is

A **Nemesis** is a named individual of one of the nine factions who exists as *data first, entity second*. The data lives in a world-level `SavedData` (`NemesisData`) and survives restarts, the death of the player, dimension changes and unloaded chunks. The entity is created ("materialised") only when the story needs a body: a raid column, a settlement patrol, an ambush, the player walking into the settlement. When the entity dies the data is updated, never deleted: a dead Nemesis stays in the chronicle.

This replaces `Raids.Champion` (a thin named lieutenant). The raid code keeps asking for "a commander" and "a champion"; after Phase 1 it asks the roster for a living Nemesis of the right rank and only invents a fresh one when none exists (and the invented one enters the roster as a Grunt who earned a name).

### Record (all fields saved)

```
Nemesis
  id UUID, faction 0..8, name, epithet (earned: "Slayer of Aldric", "the Unburnt")
  rank 1..6, xp, kills (players), duels won/lost, raids led
  traits[2..3]        from the faction trait pool (section 3)
  knowledge per player 0..3   0 unknown, 1 name and rank, 2 + one trait, 3 + all traits, weakness and fear
  scars[]             visible marks earned (burnt face, missing eye, silver brand), synced to the model
  state               ALIVE | WOUNDED(until) | HIDING(until) | CAPTIVE(by) | DEAD(by, when, how) | EXILED
  home settlement UUID, post pos, last seen (pos, dim, time)
  superior UUID | none, subordinates (derived)
  rival UUID | none   (a Nemesis of the same or next rank who wants the same slot)
  memory[]            ring of (kind, player, time, pos): KILLED_YOU, YOU_FLED, SPARED, HUMILIATED, YOU_KILLED_KIN, BETRAYED, FAVOUR
  appearance seed     picks skin variant, scars layer, banner, height scale (0.95 to 1.12)
  bounty              silver on the player's head that this Nemesis personally posted | none
  entity UUID | none  (runtime link, revalidated on load)
```

## 2. Ranks and the Order chart

Six ranks, named per faction so that no two read the same:

| Rank | Vampires (Houses) | Werewolves (Packs) | Hunters (Orders) |
|---|---|---|---|
| 1 | Fledgling | Cub | Initiate |
| 2 | Blooded | Hunter | Brother |
| 3 | Reeve | Packguard | Sergeant |
| 4 | Primogen | Packleader | Captain |
| 5 | Elder | Alpha | Inquisitor |
| 6 | Prince | Ancestor | Grand Master |

Each faction has a fixed number of seats per rank (the **Order chart**): rank 6 one seat (the Sovereign; this one is the existing king / final boss of the faction, it never dies to a normal raid), rank 5 two, rank 4 four, rank 3 six, rank 2 eight, rank 1 unlimited (they are the common raiders). A seat is the slot a Nemesis holds; ranks above 3 only exist as Nemeses (they are never anonymous). A vacancy at rank r is filled by **succession** (section 4). The chart is what the Clans screen draws.

A Nemesis has a **power** number used to compare individuals: `power = 40*rank + xp/20 + 6*traits + 4*scars + 8*kills - fear` (fear 0..30 is how scared it is of the player after being beaten).

## 3. Traits

Each faction has a pool of twelve traits. A Nemesis has two or three, never contradictory. A trait has a **perk**, a **flaw** and a **tell** (how the player can learn it). The three trait families already coded for raid champions (vampire drain / blink / mist, wolf rage / call / harden, order burn / smite / endure) become the first three of each pool and keep their behaviour in `RaidForces.champion`.

Pool design rules, each with an example:
- Every perk has a counter that a player can prepare for: *Unburnt* (immune to fire) is weak to silver; *Hollow-bones* (takes half knockback) is weak to cold; *Moonbound* (regenerates under the moon) is weak at noon.
- Every flaw is reachable through play, not a lookup: *Coward* flees under 30 percent health and returns healed in two days (a hunting target, an escape); *Proud* enrages when addressed by name (a use for the name the player learned); *Oathbound* will not attack a player who holds its faction's truce token.
- A trait can change how a Nemesis behaves outside combat: *Spymaster* (it knows where the player's Haven is and plans raids against it), *Gluttonous* (it can be baited with a feast), *Devout* (it holds a vigil at the chapel at night and is vulnerable there).
- Twelve per faction, so thirty-six in all, written into `NemesisTraits.java` as data (id, perk text, flaw text, tell, weight by rank). Text goes through `T.n` and the translations.

## 4. Life of a Nemesis: events and promotion

Everything is driven by a small number of events, each handled in one place in `Nemesis.java` (the engine) and logged to a capped chronicle (200 entries) that the screen shows.

1. **The player dies to a faction NPC.** If the killer is a raider, resident, guard or Nemesis of faction F and not yet a Nemesis, it becomes one (a name, 2 traits, rank 1 or 2, epithet "Slayer of <player>"). A Nemesis that kills the player gains xp (80), a memory KILLED_YOU, a scar (30 percent) and a rank step if it has the xp. The player respawns; the Nemesis may be promoted by the time they meet again. This is the signature loop.
2. **The player flees.** A fight where the NPC took damage from the player, survived, and the player left combat range or died to something else: memory YOU_FLED, xp +25, fear -5 (it feels brave).
3. **The player wins.** A Nemesis killed by the player: state DEAD, a **Trophy** drops (an item carrying its name, rank and faction; use: tribute in Peace, bounty claim, a Codex page), fear +10 across its faction's captains, a rumour is created, the faction grudge rises by rank, the vacancy opens. A *spared* Nemesis (the player lets it flee below 15 percent health through the surrender prompt, Phase 4) stays ALIVE with SPARED, fear +20, and may later repay it with a favour or betray the faction.
4. **Raids.** Commander and champion of a raid column are living Nemeses of the right rank. Survivors of a raid gain xp (raid led +60, a breached house +40, a repelled raid -20 and a chance of a scar). A Nemesis that dies in a raid is DEAD.
5. **Time.** Every in-game day, per faction (budgeted, one faction per few seconds): xp trickles (+8 for a Nemesis with a post, +20 with a settlement under its command); a wounded Nemesis heals; a hiding one returns; an exiled one may found a minor settlement later (not Phase 1).
6. **Succession.** A vacancy at rank r is filled by the highest-power Nemesis at rank r-1 of the same faction that has the xp (cost 100*r). If none qualifies, the highest-power at r-2 is promoted two steps with a flag USURPER (it is less stable: a rival appears). If none exists a Grunt who has earned a name is promoted. The chain repeats one rank down.
7. **Rivalry and duels.** Two Nemeses of the same rank with a similar power get a rival link. Each in-game week a rival pair may duel off screen: the outcome uses `power` plus noise; the loser is WOUNDED or DEAD, the winner gains the seat and a scar. If the player has a favour with one of them (they helped it), the outcome tilts.
8. **Fear and flight.** A Nemesis with fear above 60 hides (HIDING for a day) instead of attending raids; above 75 it defects (EXILED, the faction loses its trait bonuses; the screen shows "fled the clan").
9. **Capture.** A Nemesis below 15 percent health with a leash item is CAPTIVE. A captive can be interrogated (learn all traits, +knowledge), ransomed to its faction (silver and grudge down), dominated (vampires: it serves the player as a thrall for a time), broken (wolves), or converted (hunters). Phase 4.

Knowledge is per player and per Nemesis: encountering it raises it to 1, surviving a fight to 2, interrogating, scouting (a Spymaster-like skill from the Blood Web later) or reading a Rumour raises it further. A trait the player does not know is drawn as "?" on the screen and in the name plate.

## 5. World effects

A Nemesis is connected to the rest of the WorldBrain, not a decoration:
- **Power of a settlement** counts the ranks of its Nemeses (`WorldBrain` reads `NemesisData.powerOf(settlement)`); a dead commander lowers its defence and its raid pressure for a while, a promoted one raises it.
- **Raid plans** use the Nemesis with `Spymaster` for intel and the one with the highest power as the commander; a vengeful Nemesis (memory KILLED_YOU or YOU_KILLED_KIN) raises the target score of that player's Haven.
- **Peace** accepts a Trophy as tribute; killing a rank 4+ Nemesis of a faction at truce breaks the truce (it was an assassination) unless the player holds a writ; a high-rank Nemesis that owes the player a favour can sponsor a peace.
- **Rumours** about Nemeses reach NPCs through `NpcBrain` (a villager says "Marta the Unburnt was seen at the north gate" and the player learns a position and one trait).
- **Bounty hunts:** at grudge rung 5 and above a Nemesis with an ambusher trait shadows the player at night (a patrol that materialises near the Haven or the road).

## 6. Entity and visuals

A Nemesis uses the same entity types as the faction's units (raid unit or Denizen) but is *not* a copy of the base unit:
- Rank scales health, damage and armour (rank 3 = 2x, 4 = 3.5x, 5 = 6x of the unit); the Sovereign remains a boss entity.
- Name plate with rank icon, name, epithet, and the traits the local player knows.
- Appearance: a skin variant, up to three scar layers, a banner or cloak, a height scale, and a unique weapon from the faction's armoury. Every Nemesis must be visually distinguishable at ten blocks.
- Behaviour: the traits switch on at the first hit and at 50 percent health; a Nemesis speaks (a line in chat/overhead) when it recognises the player: "You again." for YOU_FLED, "The one who burned my face." for a scar the player gave it.
- Drops: rank-scaled loot, the Trophy, and a unique item from its own table (named after it).

## 7. The Clans screen (full screen)

`ClansScreen` replaces the current Clans tab and opens from the Blood Web hub and the key. It is a full-screen page with a faction rail on the left and five pages:
1. **Overview**: banner, sigil, doctrine (what the faction believes), standing bar, grudge rung and what the next rung does, active raids and truce, bounty.
2. **Order**: the Order chart as a pyramid of name plates by rank; vacancies drawn as empty seats; rivalry as a red line; the Sovereign on top; the selected plate opens the dossier.
3. **Dossier** of one Nemesis: a rotating entity preview, name, epithet, rank, power, traits (known and "?"), strengths and weaknesses (only at knowledge 3), a scar list, the memory timeline with the player, last seen location with a "track" button (marks it on the world map), bounty.
4. **Territory**: the region grid from `WorldBrain` with settlement icons and where each Nemesis was last seen.
5. **Relations and chronicle**: the faction relation matrix (allies, rivals, blocs) and the capped chronicle ("Corvin the Unburnt died at Fang Hold").

The screen reads a **snapshot**: the client asks, the server sends a `NemesisSnapshot` payload (only what the player knows, filtered by knowledge) and refreshes it every few seconds while open. Design rules for the UI follow the Guide: one frame, no stacked boxes, text first, clean.

## 8. Phases, files and tests

| Phase | Content | Files | Test |
|---|---|---|---|
| 1 Core | `NemesisData` SavedData, record, ranks and seats, power, traits pool and data, event engine (player death, player win, flee, raids, daily tick, succession, rivalry, fear), persistence, capped chronicle, `/noctis nemesis list/inspect/promote/kill/spawn/reset`, Config options, hook into `Raids` (commander and champion come from the roster) | `Nemesis.java`, `NemesisData.java`, `NemesisTraits.java`, `NemesisCommand.java`, small edits in `Raids.java`, `RaidForces.java`, `Noctis.java` | `NemesisTest`: promotion, succession chain, kill, flee, rivalry duel, fear and exile, save and reload round trip, per tick budget |
| 2 Bodies | materialise and dematerialise, name plates, rank stat scaling, traits in combat, scars synced to the model, speech lines, ambush patrol at rung 5+, trophy item and drops | `NemesisBody.java`, `NemesisItems` (via `Foundry`), renderer layers in `Appearance` | `NemesisBodyTest`: spawn by rank, stats scale, trait fires, trophy drop, unload and reload |
| 3 Screen | `NemesisSnapshot` payload, `ClansScreen` full screen with the five pages, dossier with an entity preview, translations in 8 languages | `ClansScreen.java`, `NemesisSync.java`, `UiKit` helpers | capture of each page, a snapshot round-trip test |
| 4 Verbs | surrender prompt (spare), capture and interrogate, dominate, break, convert, ransom, trophy as tribute in `Peace`, favours, defection, exile | `NemesisVerbs.java`, edits in `Peace.java` | `NemesisVerbTest` |

Hard rules: a per-tick budget of 0.2 ms average for the whole system (daily work is spread, never one big tick); no unbounded lists (chronicle 200, memories 12 per Nemesis, Nemeses 24 per faction with the oldest dead ones pruned); every saved field has a default; server-only code in the common package; no client class outside `ClansScreen` and the renderer.

## 9. Simulation (tools/nemesis_sim.py)

The ecosystem was simulated offline (nine factions, 300 days, 5 seeds) before any Java: with succession over 99 percent of the seats of every rank stay filled at every player activity level from 0.4 to 12 signature events a day, the Sovereign seat is empty less than 1 percent of the time, 4 to 10 percent of the Nemeses above Grunt die per week, 31 to 44 percent carry a scar. Exile by fear at the original 90 almost never fired (only above 6 events a day), so the threshold is 75. The simulator is a model, not the game: Phase 1 repeats these measurements inside `NemesisTest`.

## 10. Status (honest)

### Phase 1 Core (17/12/2026): implemented and tested, never seen in a client

- **Files**: `NemesisData.java` (world `SavedData` `noctis:nemesis`, records, chronicle 200, 24 per faction, 12 memories, 64 known players, every field defaulted and clamped on load), `Nemesis.java` (engine, events, daily tick, duels, succession, fear, glue to the Forge events), `NemesisTraits.java` (36 traits, rank names per pact), `NemesisCommand.java`; small edits in `Config.java`, `Raids.java`, `RaidForces.java`, `Noctis.java`. Test: `NemesisTest` (called from `PactTest.run`, about 12,400 checks).
- **Constants**: seats 6:1 5:2 4:4 3:6 2:8 1:unlimited; xp to reach 2:60 3:160 4:320 5:560 6:900; `power = 40*rank + xp/20 + 6*traits + 4*scars + 8*kills - fear`; xp gains: killed the player +80, player fled +25, raid won +60, breached +100, stalemate +30, repelled -20, duel won +40, post held +8 a day; daily fear decay 2, hide above 60 (a day), exile above 75; duels once a week per faction (day + faction index divisible by 7), 35 percent chance per pairing, noise 25 power, a favour owed counts 15; wounds last 1 to 3 days (duel 2 to 5); off-screen skirmishes a quarter of the time (60 percent win); a Nemesis uses the check once a second (tick % 20 = 13), one faction per call, catch-up capped at a week of days.
- **Where I changed the design, and why**:
  - Succession costs are the table values (60/160/320/560/900), not `100*rank` from section 4: the table is what the sim used, so the 99 percent fill result only holds with it.
  - Rank 6 is never exiled by fear (a faction always keeps a Prince; fear above 75 only makes it hide). The sim exiled it, which made the seat flap.
  - The Prince's seat is never left empty: when nobody reaches the cost, the strongest of the highest populated rank is acclaimed (a usurper), else a stranger is named. This is what keeps the empty stretch under 3 days.
  - Rank 2 vacancies are filled with fresh named grunts (they also enter the roster) rather than waiting for rank 1 to earn 60 xp: with 24 per faction there is not room for a pool of rank 1 as well as 21 seats.
  - Cap default 24, configuration minimum 22 (the chart needs 21 seats plus one spare).
  - Added the off-screen skirmish (a model of the raids that nobody attends); without it nobody earns xp when there are no raids and the ecosystem stalls. Toggle `Nemesis.skirmishes`.
  - Vacancies from events (killed by the player, raid deaths) are marked and filled on the next once-a-second check, not inside the death event, to keep the event cheap.
  - `Peace` duel champions still come from `Raids.Champion`, not from the roster (phase 4). `Raids.roster` is kept as a mirror, since `RaidTest` and the old call sites read it.
  - The clock is game time plus `skew` (days skipped by `/noctis nemesis sim`); a day is 24000 ticks.
- **Measured** (`NemesisTest`, headless): 0.0001 ms per tick on average (budget 0.2); slowest single check 0.05 to 0.08 ms; 300 days with 9 factions: ranks 2 to 5 filled 99.9 to 100 percent of the time at 0.4 events a day, 98.6 to 99 percent at 6 a day, the Prince's seat never empty for more than one day in a row.
- **Not built (phases 2 to 4)**: bodies (materialise, name plates, stat scaling, traits in combat, scars on the model, speech, ambush patrol, trophy item), the `NemesisSnapshot` payload and the Clans screen, the verbs (spare, capture, interrogate, dominate, break, convert, ransom, trophy as tribute, favours, defection). Of the traits only the first three per pact (drain/blink/mist, rage/call/harden, burn/smite/endure) change a body today, and only the raid champion; the other nine are data with perk, flaw and tell text.
- **Not confirmed**: everything in a client (the death hook is tested by posting the events, a chat line may read badly); whether the pace is right for a player; a restart in the middle of a raid with a Nemesis commander (the id is saved with the raid, the reload path is covered only by the round trip test of the data).
- Decisions I made that the owner may want to change: six ranks with fixed seats per rank; twelve traits per pact; the Trophy as the one item that links combat to Peace; Nemesis data kept at world level (shared by all players on a server) with the *knowledge* per player.

### Compact Phase 2 (19/12/2026): the Mole

- **Record.** `Rec.loyalty` (0 to 100, 60 when turned), `suspicion` (0 to 100), `orders` (bit 1 stand down, bit 2 open the Seat, bits 8 to 10 the last rank announced), `gifted` (the day of the last supply). Saved as `"mole"` and `"gf"`, clamped on load. Everything lives in `Mole`.
- **Chart.** `Nemesis.claim(Rec) = power + Mole.bonus`: +40 while loyalty is 50 or more. `exile(d,n,now,framed)` writes a FRAMED chronicle line. New chronicle kinds appended: FRAMED, ELDER_ROBBED, MOLE_FOUND.
- **Daily.** `NemesisVerbs.daily` calls `Mole.day` for each turned Nemesis: drift, suspicion decay, found-out chance by rank, sold below loyalty 20. `Mole.exposed` records MOLE_FOUND, adds grudge, and a Vesper Mole of rank 4+ puts the owner under a three-night hunt.
- **Orders** reach the world through `Raids.Gate.PUPPET` (no raid on the owner) and `Seat.arrive` (Maren asleep, no Court).
- **Screen.** `NemesisNet.Card.mole` (a `MoleFile`) and `Pages.elder`; `Ask` actions 4 to 7. Registrar 9.
- Not simulated: `tools/nemesis_sim.py` does not know loyalty yet.

### Compact Phase 1 (19/12/2026): the Court and the Seat of Vesper

- **What the chart gives the Seat.** `Seat.pickCourt` takes up to three Nemeses of the Vesper chart for Maren's Court: rank 5 first, then 4, then the Prince (6), by `power`, and only records that are `ALIVE`, not turned and not held by a captor. The bodies come from `NemesisBody.find` (teleported to her hall if they live elsewhere) or `NemesisBody.spawn`. They are tagged `noctisCourt` and marked engaged so that `NemesisBody.think` does not stop the fight for their speak-first scene. A Nemesis that dies in her Court dies as in any fight.
- **What the Seat gives the chart.** New saved field `NemesisData.elder[faction]` (0 alive, 1 dead, 2 robbed, 3 kin, 4 spent) with `elderAt[faction]`, clamped on load, cleared by `reset()`. Two new chronicle kinds appended at the end: `ELDER_FELL`, `ELDER_GAVE`. Killing Maren (state alive only, once): `elder=DEAD`, every seated record of rank 4 or more gets `YOU_KILLED_KIN` for the killer, the Prince also +400 bounty, esteem -30. Being given the Tessera: `elder=KIN`, those records get `FAVOUR`, esteem +25. A later kill by another vampire gives that player the piece but does not rewrite the chart.
- **Receiving.** `Seat.receives(chart, player)`: Vesper standing at least 25 and at most two `YOU_KILLED_KIN` memories for this player. Otherwise it is a siege.
- **Not built:** `avenger` and the usurper refill delay, the grudge to rung 5, Concord, the NpcBrain rumour. The Elder's state is read by the Seat only; no other system in `Nemesis` looks at it yet, so Vesper's succession still behaves as before.
- **Seen in a client** (staged, a survival vampire with Blood Level 25 in a natural world): the Court of three walking out of the chart, the ward at 0.5, the kill and its chronicle (5 entries), the Prince's bounty (400), 4 kin memories. Not seen: the usurper, a Court member who was elsewhere on the map, two players at once, a restart in the middle of the siege.

## 11. Persons, not slots (20/12/2026, branch wt/nemesis)

Owner order of 20/12/2026: every Nemesis is a person with a history, the player's story with them is reactive, they live when the player is away, and all of it is read in the Clans screen. This section is built in six commits; each lists what is implemented (code and tests), observed (a client, a log) and not built.

### 11.1 Identity (commit 1)

- **Persona (implemented, tested):** `NemesisPersona` derives a profile from `Rec.seed` and `Rec.id` only (nothing of it is stored, so the tables can grow): a tic of speech (the `T.n` words in `VOICE`, per pact), a signature weapon (`WEAPONS`, 8 per pact), a fighting style (duellist, brawler, ambusher, bulwark, skirmisher, butcher; small attribute changes in `fight()` applied when the body is dressed: a duellist resists knock-back, a brawler hits 8 percent harder, an ambusher is 8 percent faster, a bulwark has 4 more armour, a skirmisher is 12 percent faster with half the armour, a butcher hits 12 percent harder and is 8 percent slower; health is never touched, the rank table owns it), a fear and a love (8 each per pact, the fear is the first thing the Nemesis weakness lines answer to), two catchphrases out of the 24 of its pact, an origin (a place of its own faction: `NemesisLife.place`), a turning point, an ambition, a secret (lover, debt, a spared enemy, a forged oath, a forbidden love, a faithless oath) and a sash colour. `history()` turns it into the lines of the dossier.
- **Names (implemented, tested):** 12 first and 12 last names per faction (`FIRST[9][12]`, `LAST[9][12]`: Vesper is courtly and Latin-minted, Frostfang is northern and bare, Dawn is saintly, Thorns botanical, Pale glacial and long, Cinder smithy words, Ashen scorched, Penitent confessional, Bjorn Norse); `Nemesis.create` never gives a name that is taken inside the book.
- **Body look (implemented, tested in logic; seen only on the rig):** `Rec.scarMask` records where the player wounded it (face, eye, brow, neck, chest, arm, hand, leg; `scar(Rec, site)` picks by the weapon: a critical blow marks the brow or the eye, silver the arm or the chest), `Rec.trophies` (up to four names from companions of the player it has killed). `NemesisPersona.look(n)` packs the sites (bits 0 to 7), the sash (8 to 11) and the number of trophies (12 to 14) into the sixth field of the name insertion (`noctis.nemesis:faction:rank:scars:seed:traits:look`), so a body and the Clans portrait draw the same thing. `NemesisClient.Scars` now draws a scar stroke on the head, chest and leg faces, an eye patch over the eye site, a diagonal sash across the chest and a row of trophy tokens on the lower chest. The wire: `NemesisNet.Card.look`, registrar 11.
- **Memories (implemented, tested):** the ring is 16 (was 12). Ten new kinds: `STOLE_FROM`, `KILLED_FRIEND`, `BROKE_PROMISE`, `USED_SILVER`, `USED_FIRE`, `USED_GARLIC`, `DECLINED`, `HONOURED`, `BRIBED`, `BLACKMAILED`; `Memory.note` is what the player held (an item name, 40 characters). `NemesisQuirks.why` has a reason for each. Where each is recorded is in 11.2 (hooks) and 11.3 (verbs).
- **Relations (implemented, tested):** `Rec.mentor`, `lover`, `kin`, `plot`, `vow`, `condemnedBy`, `dealWith`; `NemesisLife.bond` draws them at creation (kin 22 percent, a lover among rank 2 and above of the same bloc 8 percent, a mentor for fledglings 35 percent). Links are mutual where they are symmetrical and are dropped on load when the other record is gone.
- **Not built / not seen:** the new draw layer has not been looked at on a live body in a world (the preview scene in 11.6 shows the Clans portrait); the persona has no effect on drops.

### 11.2 Lines and memory (commit 2)

- **The book (implemented, tested):** `tools/nemesis_lines.py` builds `data/noctis/nemesis/lines.json` and the `noctis.nem.*` lang keys (en_us and pt_br) from `tools/nemesis_lines_{house,pack,order,flavor}.py`: 855 lines in each language: per pact (House, Pack, Order) 258 lines in 58 categories (first sight 14, 24 catchphrases, a reaction to each of the 17 memory kinds with the 'what you held' variant for the two kinds the player holds something in (killed you, you fled), barks by the player's health, build, hands, armour, hour and by the Nemesis's own health, gloat, respect, last words, plea, bribe yes/no, surrender, betrayal, challenge, ambush, hostage, trap, execution, interrogation, blackmail, chase, rematch) and 9 flavour lines for each of the nine factions (81) (Vesper, Frostfang, Dawn, Thorns, Pale, Cinder, Ashen, Penitent, Bjorn). Every line exists in en_us and pt_br (258 x 3 + 81 = 855 keys each). A checker (`--check`) fails when a category is below its quota, the two languages disagree on placeholders, a `+w` line does not use the held item or a plain one does.
- **Choice (implemented, tested):** `NemesisLines.greeting` takes the newest memory of this player, fills `%1$s` the player, `%2$s` when ('3 days ago', translated on the client), `%3$s` what the player held, `%4$s` the Nemesis home, `%5$s` a companion, `%6$s` its own weapon; a quarter of the opening lines are the faction's own; the tic goes in front a third of the time; a catchphrase after a gloat, respect or last word one time in eight. `choose` keeps a per-player list of the last 48 keys, so no line is told twice in a row, and when a pool is exhausted the line told longest ago returns first (tested: 200 draws, no back-to-back repeat, a pool of 14 is told whole before one returns).
- **In the fight (implemented, tested in the pure part):** `NemesisBody.think` asks `NemesisLines.bark` at most once every 8 to 14 seconds for an engaged Nemesis: the occasions are the player's health under 35 percent (twice the weight) or over 85, the Nemesis under 40 percent, the player's pact (vampire, wolf, hunter, mortal), the weapon class in the main hand (sword, axe, bow, silver, fire, bare), a shield in the offhand, armour 14 or more, the hour; it never repeats the occasion it used last. The cost of a line is 6.7 us (the tests ask for under 200).
- **Not built:** barks for the player's death and for each trait (the traits keep their old messages), last words on `kill` in the world (the pool exists), the plea and surrender pages (the scenes of `nem_*` still use the written dialogue); they wait for the verbs of 11.3, which are the places those pools are called from.

### 11.3 Verbs and encounters (commit 3)

- **The director (implemented, tested):** `NemesisBody.director` still runs every 100 ticks per player; what changed is that when it has decided a Nemesis comes, `NemesisEncounters.pick` chooses the kind of meeting from the relationship and the place (`Ctx`: Blood Level, the Nemesis's home, truce, night, a haunt of the player, the player's tamed animal, pact, rung with the clan, whether somebody is condemned). Twelve kinds, each with a cooldown in days (`PARLEY` 1, `DUEL` 5, `AMBUSH` 6, `HOSTAGE` 9, `TRAP` 7, `TRUCE_DUEL` 8, `EXECUTION` 12, `INTERROGATION` 6, `BLACKMAIL` 10, `BETRAYAL` 14, `REMATCH` 4, `CHASE` follows a gate and is never picked); the player's last eight kinds and when (`nemKinds` in player data) are the memory of the picker: a kind inside its cooldown has weight 0, the kind just played is never repeated, and a parley after a parley is a third as likely. Weights come from memory: an ambush needs a place the player haunts (`nemHaunt`: six places sampled every minute and a half of play, 8 blocks wide) or night; a hostage needs a tamed animal; a trap needs a known weakness (`NemesisQuirks`); an execution needs a condemned captain (`condemned`: a plotter, a feuder, a low loyalty); a blackmail needs a secret and a file of knowledge 3; a rematch needs the player to have fled or won.
- **Scenes (implemented, tested with a simulated player; never seen in a client):** `NemesisScenes.meet` opens the scene for the kind. Duel challenge: accept (yield, the kneel at 15 percent as before), to the death (no yielding; `Live.duel` 2), decline (remembered, the Nemesis leaves); a duel left (more than 36 blocks away) is a forfeit, `YOU_FLED` plus `DECLINED`. A spared duellist is honoured (`HONOURED`, grudge -3), an executed one that had yielded is an oath-breaking (`BROKE_PROMISE`, grudge +8, a rumour that the player breaks truces). Hostage: the Nemesis takes a tamed animal of the player's (`Live.hostage`): pay `8 x rank` silver ingots (`BRIBED`) or fight; if the holder dies the animal is freed, if the player runs more than 48 blocks the animal dies and the Nemesis gets a trophy (`KILLED_FRIEND`). Trap: the Nemesis stands where the player's weakness hurts (a vampire is set alight for 4 seconds, a wolf takes Weakness II for 6, plus Slowness; once every 5 seconds). Execution: a captain of its own clan is condemned in front of the player: Witness (it dies, the captain gains `FAVOUR` and the Nemesis 30 xp) or Spare (it is exiled and defects to the player, the executioner is `HUMILIATED` and the grudge rises by 6). Interrogation: tell the truth or lie (35 percent plus the Blood Level, at most 85, minus 15 against a Pack), or refuse. Blackmail: pay `6 x rank` silver (`BRIBED`) or call the bluff (the grudge rises by 6 and a rumour of theft is spread). Betrayal: a plotting captain offers a deal against its superior: agree (a deal for five days; its coup chance is multiplied by 2.5 and gets 10 power; a successful coup pays the player a favour) or warn the superior (the plot is dropped, the plotter is `BETRAYED`, the superior's clan favours the player). Rematch: the Nemesis from a lost fight returns, its opening line from the `rematch` pool.
- **Chase (implemented, tested; not seen):** a Nemesis that is engaged when the player changes dimension through a gate follows (`Rec.chasing`, `chaseUntil`) and is spawned on the other side by the chase check every 2 seconds.
- **Ambush (implemented; not seen):** spawned behind the player at 9 blocks or more with two escorts (a ghoul, a young werewolf, none for the Orders; the Orders instead get Strength); the first words are a line, not a session.
- **Memory of the weapon (implemented, tested):** `Memory.note` of the killing blow holds the item the player held; a silver weapon, fire or garlic is remembered once a day (`USED_SILVER`, `USED_FIRE`, `USED_GARLIC`).
- **Companions (implemented, tested):** the player's tamed animal killed by a Nemesis body is `KILLED_FRIEND` and a trophy on the Nemesis (shown on its body).
- **Recruit cap (implemented, tested):** `cannotTurn` refuses a second recruit below Blood Level 20 and a third below 35 with a message that says how many are held and the level that opens the next.
- **Cost (measured in the GameTest):** the picker and a scene cost nothing between meetings (they run when the director fires, every 100 ticks per player at most, and only where there is a Nemesis that wants to come); the haunt sampler is a few array lookups every 1200 ticks.
- **Not built:** truce duels with rules agreed in advance (the duel scene covers yield or death only) and a public execution of the player's own prisoner (the executions are of a Nemesis's captain); both are named in the owner order and wait.

### 11.4 Life off-screen (commit 4)

- **Rules (implemented, tested, simulated):** `NemesisLife.day` runs after `Nemesis.dailyTick` for each faction: mentoring (a captain of rank 3 or more takes at most two young ones; the young one gains 6 xp a day), feuds to the death between the two of a close contest (rank gap of claim 25 or less; 20 percent a day, 65 percent of duels are fatal), plots (0.4 percent a day for a passed-over captain with 60 percent of the next rank's experience, who is not its target's pupil, kin or lover) and coups (8 percent a day; the plotter wins with its power plus 15 against its superior's: a loss costs it its life or its place), sworn vengeance on a killer (15 percent a day), retirement (rank 4 or 5 with two scars and 40 days of age, 2 percent a day: it lays its arms down and its weapon goes to an heir), defection (an exile of two days or more, 6 percent a day, to another clan of the same bloc, humbled to rank 1; a clan at its cap takes nobody). Constants changed after the simulation: a plot was 2 percent and a coup 12 percent a day, which gave 26.7 coups per 100 days per faction and a rank 4 tenure of 30 days (below the 40 to 150 target); 0.4 and 8 percent give 5.9 coups, 1 success and 47 days.
- **Legacy (implemented, tested):** a dead or retired Nemesis leaves an heir (its kin, its lover, its pupil, in that order) that inherits the weapon (`heirloom`), 40 xp, and the vow of vengeance if it was killed by a player; a lover swears a vow. A grave (a block of polished blackstone bricks and a black candle) is set where a Nemesis of rank 3 or more dies in the world (`NemesisLife.bury`); the dossier says where it lies.
- **Recruits (implemented, tested):** the cap is 1, 2 at Blood Level 20 and 3 at 35. A recruit has a post (Keep to the clan, Spy, Hunt a rival, Watch your haven), set from its file with a button that cycles them (`Ask.POST`); the Hunt post picks its rival or the strongest unbonded captain (`huntTarget`). `recruitDay` runs on the player's note: a spy learns up to two captains a day, a hunter settles its quarry off-screen. A recruit is mistreated (loyalty -4) when it is beaten back in a fight it was called to and (-3) when it is called twice in a day; below 20 loyalty it sells the player out (Mole rule).
- **World (implemented, tested):** `NemesisLife.BrainHearth` is the one place that talks to the world brain (the Nemesis's clan home as its place, the mood of the garrison after a fall, a grudge when a plot succeeds). It calls `WorldBrain` and does not change it.
- **Chart consistency (tested):** the seat counts of section 2 are unchanged: coups, retirements, defections and feuds free seats and `Nemesis.dailyTick` fills them the same day (simulated: rank 3 to 5 seats empty after the daily refill 0.00 percent of seat-days).

### 11.5 The dossier and the reading (commit 5)

- **Dossier (implemented, tested; seen in section 11.7):** `NemesisNet.Card.dossier` (registrar 12) carries, cut to what the player knows (knowledge 1 a face, 2 a fight, 3 a file): the persona (style, weapon, tic; at 2 what it loves; at 3 what it fears, otherwise "something frightens them"), the history (origin at 2; the turning point, the ambition and the secret at 3), its ties (trainer, kin, rival if sworn, pupils, vow, lover, the weapon it carries), the eight latest chronicle lines that name it, the bounty, where to find it (its clan's place and the hour it keeps), its grave if it is dead, its post if it is the player's, and the wanted flag. Wanted is a red bar down the left edge of its seat in the Order and a line in the file: "Wanted: they have put N silver on your head" or "They want you, and have not forgotten why" when the Nemesis holds a memory that is a grudge (killed you, killed your kin or friend, humiliated, betrayed, stole, declined) or has a bounty.
- **File page (implemented):** `ClansScreen.file` lists Who they are, Where they came from, Ties, Traits, Between you and What the chronicle says, scrolls, and a button Post for a recruit with the post's text as a tooltip. English and Brazilian Portuguese are never mixed: every line is translated on the client from its key.
- **Not built:** the journal (Compact chapters) does not mention individual Nemeses; a relations tree as a drawn graph (the ties are written lines; the chart keeps its feud lines); a sorted list of the wanted.

### 11.6 Simulation (commit 6)

`python tools/nemesis_sim.py 300 5` (life on) and `--nolife` (the section 9 numbers). Seats filled, per rank 2 to 6: 99.9 to 100 percent either way; rank 3 to 5 empty after the daily refill: 0.00 percent of seat-days; weekly deaths of rank 2 and above: 3.3 percent (without life 3.7; target under 12); tenure per rank 47 (rank 2), 51 (rank 3), 47 (rank 4) and 41 (rank 5) days with life, 57 to 74 without (target 40 to 150 for rank 4 and above, 15 to 60 for 2 and 3); events per 100 days per faction: mentored 22, coups 5.9 (1.0 wins), defected 2.4, retired 1.1, recruited 0.17 (three recruits in a run), recruits sold 0.07; recruit loyalty over 1965 recruit-days with a supply every fourth day: p10 48, median 96, p90 100, 0.5 percent below 20; a recruit never supplied has a median of 40 and sells the player out in 3 percent of its days. The sim and the engine share the constants in `NemesisLife`; they were retuned together.

### 11.7 Captures (commit 6)

Made with `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=nemlife` (scene `NemesisLifeShowcase`, preview only, flat creative world, GUI scale 3, 1280 x 800), observed by eye; PNGs are 128-colour and all under 120 KB: `docs/gallery/nemlife-en-dossier1/2/3.png` (the dossier of a captain with a bounty, a feud, a pupil, kin and a vow, scrolled to three positions), `nemlife-en-recruit.png` (a recruit with the Post button), `nemlife-en-duel.png`, `-execution.png`, `-blackmail.png` (the three scenes), `nemlife-en-memory.png` (a parley that answers from memory), `nemlife-en-ambush.png` (an ambusher with two ghoul escorts behind the player), and the Brazilian `nemlife-pt-dossier1/2.png`, `-recruit.png`, `-duel.png`, `-memory.png`.

- **Seen and judged good:** the dossier reads as a person (a style, a knife called Courtesy, what it loves and fears, where it came from, its secret, its kin, its feud); the wanted line in red; the Post button and the recruit's file; the three scenes use the same dialogue screen as the rest of the game with a locked answer showing why ("You do not have 30 silver"); the memory parley names an event (a glove kept from the night the player died), and refers to a declined challenge; Portuguese is complete on every shot, no English key leaks.
- **Seen and fixed after the first capture:** a duel line read "My a long knife it calls Courtesy against your nerve" (the weapon carries its own article: three lines rewritten); a tic that ended in a comma was followed by a capital ("Quietly now, Your secret...": the commas became full stops); "Trains 1 younger ones"; "poços de o ermo" in Portuguese (the fallback place is now the proper name "the Wilds" / "Terras Ermas"); "Keeps to the wilds" became "Home: ...".
- **Seen and still weak:** the home of a Nemesis reads "the Wilds" in the flat capture world because no settlement of its clan exists there; the ambush scene shows the Nemesis already at the player's face (it walks in during the capture delay), the escorts are small in the frame; the scar strokes and the sash on the body are too small to read at this distance (the portrait in the Clans file shows the sash; the scars are not clear); the memory line quotes "the glove" (an authored line) rather than the item the player held in the capture (a Silver Spear): the `+w` lines that name the held item were not drawn in this one capture.
- **Not captured:** the hostage, trap, interrogation, betrayal and chase scenes and the recruit orders after a day; the wanted bar on a seat in the Order (the `en_order` capture was taken but is not in the gallery because it has no wanted Nemesis on the visible seats at that scale).

## 12. Depth round (22/12/2026, branch wt/nemesis2)

Goal set by the owner: take the Nemesis system to the level of the absurd, in depth, personality and consequence. Status tags: **implemented** (code and test exist), **observed** (measured in the headless GameTest or seen in a capture), **inferred** (reasoned, not measured), **needs a person** (not testable headless).

### 12.1 Audit: what ten hours looked like before this round

Read from the code and the 12 420 + 382 + life checks, not from a play session (**inferred** for the felt experience, **observed** for the code facts).

- **Roster.** 9 clans, about 216 persons in the book (rank 1 to 6), 22 to 64 a clan. Over ten hours a player meets perhaps 15 to 25 of them; the rest are names in the Clans screen. That is enough; the problem was what they did with each other.
- **Relations were one UUID each.** `mentor`, `rival`, `kin`, `vow`, `captor`, `turned` are single slots. A person could have at most one rival and one friend, nobody could hate two people, and nothing could be a debt or a betrayal between persons. There was no graph, only pairs, and nothing showed them.
- **History was the chronicle and a ring of 16 memories.** The chronicle is capped at 200 lines for the whole world, so after a long game a person's past was gone. A person did not keep its own story.
- **Lines used the newest memory only.** `NemesisLines.greeting` picked one pool by the newest memory and filled `%3` (held item), `%4` (home) and `%6` (weapon). Two memories of the same kind gave the same pool; a player who had killed, fled, spared and robbed one person heard only the last of them. 17 memory kinds, 906 static lines, about 2 to 5 per situation per bloc.
- **Personality was a trait list and a persona.** Traits change numbers; the persona gives a style and a knife. None of it changed what the person does in a fight. Two Nemeses of the same clan fought alike.
- **Dead memory kind.** `Mem.STOLE_FROM` ("you stole from its clan") is never recorded by any code, so its lines are unreachable (**not fixed**, still dead: there is no theft of clan property in the game to hang it on; the new `TOOK_FROM_YOU` is a different thing, see below).
- **A real bug found.** `Rec` saved the summon time and the scar mask under the same NBT key `"sm"`: a turned Nemesis grew phantom scars on load. The mask is now `"sk"`. (Mod unreleased, no migration.)
- **Mercy had one outcome.** Spared enemies came back as a coin flip between ally and traitor in `NemesisFate`, with no regard for what the person was. Death had no price except the promotion chain: the dead one's friends did not care.
- **The pt_br speaker adjectives are masculine** in the 906 static lines regardless of the speaker's gender (**not fixed**; the new grammar avoids speaker-gendered adjectives and articles before placeholders, a lint in `tools/nemesis_grammar.py` enforces it).

### 12.2 What was built

**Relations graph (`NemesisBonds`, implemented, observed).** A bounded, persistent graph. Derived links come from the single slots (kin, teacher and pupil, lover through the vow, rival, plot, home) and stored edges add what the slots could not hold: alliances, hatreds, debts and betrayals (`NemesisData.bonds`, at most 240 edges; per person 4 alliances, 5 hatreds, 3 debts). Edges are made by events (a spared enemy sworn to the player's side, a death mourned by its friends, a wounded duel loser who owes its life, a traitor), decay with `fade`, and are checked by the invariants below. Nodes can also be a whole clan (`factionNode`), so a person can hate a clan; ordinary NPCs are only reachable as a home settlement (honest limit).

**Temperaments (`NemesisArc`, implemented, observed).** Seven, derived from the person's seed and bloc, not stored: coward (flees at low health, heals, comes back with three more escorts), duellist (honour code: no escorts, stands back from a player who is almost dead, a chance of a second bout), schemer (poisons the allies and animals around its enemy), berserker (frenzy below half health: hits 20 percent harder, guards 15 percent less), tactician (marks the ground with snares before the first blow), collector (takes a trophy from the one it strikes, returns it when killed), zealot (hunts one pact above the rest, 10 percent harder against it). Distribution over 945 persons: COWARD 75, DUELIST 172, SCHEMER 130, BERSERKER 139, TACTICIAN 165, COLLECTOR 135, ZEALOT 129.

**Growth (`NemesisArc.learn`, implemented, observed).** A person that is hurt by the same class of weapon or art (bare hands, sword, axe, bow, silver, fire, arts) learns to resist it: one level for every 24 blows of a class, on evidence of 8 blows, one adaptation every 3 days, at most three levels a class and four in all, each worth 10 percent (resist floor 0.7), and the level that counts is capped by the player's Blood Level (none below 10, one from 10, two from 20, three from 35), so a weak player never meets a person that has outgrown them; habits decay with days. Plates slow a person by 8 percent from three levels. Visible body marks (client, `NemesisClient.Scars`): a brand of ember strokes for kills, a dark cloak for a taken trophy, shoulder piece, breastplate or full cuirass for plating. At Blood Level 20 the deepest counter took the same ten blows from 3.65 to 2.90 damage (observed, one mob, ABAB).

**Fate (`NemesisFate`, implemented, observed).** Mercy now rolls three ways by temperament and memory: ally, traitor or settled (most mercies settle). Over 180 spared persons: 34 came over, 41 turned, 105 settled. A killed person's kin, lovers, teachers and pupils may swear vengeance (`avenges`), which makes a VENGEANCE encounter and a chronicle line; a ghost can be seen at a grave at night. Bounty hunters (BOUNTY encounter) follow a head price.

**Encounters (implemented, observed in the weight tests).** `BOUNTY`, `VENGEANCE`, ambush timed to a player who is weak (frailty 0 to 3 from health, hunger and gear; level 10 or more, rank 2 or more, knowledge 2 or more), and a returning coward or traitor. Duellists ask for a duel instead of an ambush on a weak player.

**Memory-driven speech (`NemesisRecall` + `tools/nemesis_grammar.py`, implemented, observed).** A combinatorial grammar of 155 fragments (5 openers per bloc, 55 event clauses for the 18 memory kinds, 13 when-phrases with six hour bands, 4 where-phrases, temperament riders, learned counters, bonds with the person's name, marks, closes by tone) builds a recall from the record: when, where, how, the weapon, the item taken, the lost companion, the pact. 55 percent of greetings and 35 percent of rematch, ambush, bounty, vengeance and traitor lines add one. It is written as translation keys, so the client composes in its own language; the two languages are never mixed. In 720 tries over the 18 memory kinds it composed 703 distinct English and 703 distinct Portuguese texts. The generator lints placeholder parity, English words in Portuguese, gendered adjectives and articles before placeholders.

**Dossier and Bonds tab (`ClansScreen`, `NemesisNet`, implemented; seen in captures, see 12.5).** The file gains "How they fight" (temper, how to meet it, the learned counters), bonds under "Ties", "What they told you" (the last three quotes) and "Their life so far" (a 14-beat timeline: raised, promoted, met, killed you, scarred, spared, humbled, betrayed, avenged, adapted, robbed, exiled, returned, allied, lost kin, retired, ghosted). The new Bonds tab draws the relations graph: ranks as rows, other clans and "Elsewhere" below, edges coloured by kind with elbow routing, filters per group of kinds, hover and focus highlight, a legend and a text list that opens a file. Only what the player knows is sent: an edge needs knowledge level 2 of one end (3 for lovers, debts and plots), and both persons met. No new payload: `Pages` gained `links` and `outer`, `Dossier` gained habits, life, quotes and bonds. The Ledger registrar stays at 19.

### 12.3 Bounds and cost

- Book: 240 edges, 14 beats and 3 quotes a person, memory ring 16, chronicle 200. **Observed plateau over 365 simulated days** (compressed NBT): 31.7 KB (day 100), 33.4 KB (200), 34.7 KB (300), 33.1 KB (365) with 216 persons and at most 138 edges in play. It plateaus; the book before this round was 19.6 KB, so the depth costs about 14 KB, 65 bytes per person-year.
- One faction-day: 0.012 ms (the life layer plus bonds, arcs and fate); one year of all 9 clans 150 ms in the headless test.
- **Observed in `PerfBudget`:** the graph of a full book (9 clans, 392 edges) is read in 0.44 ms, the edges of one clan's page are cut in 0.57 ms, a recall is composed in 16 us (limits 40 ms, 40 ms and 0.4 ms).
- Network: nothing is sent on a timer; the pages payload is built when the Clans screen opens or refreshes and now carries at most 90 links and 24 outer persons.

### 12.4 Tests

`NemesisDepthTest` (run inside `pactos`): save keys (the `sm`/`sk` collision, every depth field, the graph, dangling edges), graph invariants over three seeds x 150 days (bounded, no self edge, no duplicate, deterministic, caps per kind), temperament distribution and behaviour, fairness (resist floor, at most four levels, decay, three classes always open), learning, fate (ally, traitor, settled, a Prince never leaves), oaths, grief, betrayal, histories, encounter weights, the grammar (every key in both languages, same fills in both, no English in Portuguese, bounded length, deterministic, 700 distinct texts), bodies (collector lift and return, coward flight, duellist honour, berserker frenzy, counter takes about 20 percent off at Level 20), and the year plateau. `PerfBudget` gained the cost of the graph, a clan's page edges and a recall.

### 12.5 What is still shallow (candid)

- The felt effect of all of this is **inferred**, not played: no ten-hour session was made. The fairness rules were checked by numbers and by one-mob tests, not by a person.
- NPC nodes in the graph are only homes. A Nemesis cannot love a villager or hate a named Denizen.
- Ghosts are data and a line at a grave; there is no ghost body on screen.
- Collector theft takes a named item from the pack into the record and a visible cloak; the stolen stack is not a real item that can be dropped when the person dies in a way no test covers beyond the return line.
- Static lines (906 + 78) are still the bulk of what is said in scenes; the grammar is on greetings and as a clause on six scene categories. The pt_br static lines keep masculine speaker adjectives.
- The recall's time of day is an approximation from `time % 24000`.
- `Mem.STOLE_FROM` is still never recorded.
- **Needs a person:** a play session of two or more hours with the Bonds tab, a coward's return, a vengeance encounter, the visible marks on a body in daylight, and Portuguese on every new line.

### 12.6 Captures (22/12/2026)

Made with `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=nemesis2` (scene `Nemesis2Showcase`, preview only; a world with 70 simulated days, every Nemesis known to level 3, a few memories, quotes, counters and marks on the ranks 3 and above), 1280 x 800, GUI scales 3, 2 and 1, English and Brazilian Portuguese; 19 PNGs in `docs/gallery/nemesis2-*.png`, each under 260 KB, all looked at: `en-bonds-s3/s2/s1` (the graph of the Dawn Order, ranks as rows, a row of people met elsewhere), `en-bonds-focus-s*` (one person focused, the rest dimmed), `en-bonds-filtered-s3` (only Blood and love on), `en-file1` to `en-file4` (the file: who they are, How they fight, Where they came from, Ties, Traits, Between you, What they told you, Their life so far, the chronicle), `pt-bonds-s3/s2/s1`, `pt-file1` to `pt-file4`, and `bodies` (two Order Nemeses in the world, one from the front with sash, pauldrons, breastplate frame and a brand, one from behind).

- **Seen and judged good:** the Bonds graph reads as a family tree with coloured, elbow-routed edges, the filters and the focus work, the file reads like a dossier (the quotes name the item that was taken; the timeline is dated), Portuguese is complete and fits at the three scales (one label, "Elsewhere", was cut at scale 1 in Portuguese and is now "Fora daqui").
- **Seen and fixed after the first captures:** the focus picked a person who was not on the visible clan (the scene now picks the busiest person of the page); in the world, none of the persona marks (scars, sash, trophies) had ever been drawn on the three Nemesis rigs: `NemesisClient.faces` looked for a bone called `chest` and the rigs `dawnwarden`, `nightwing` and `direwolf` call the torso `body`, and it used the first box of the bone, which the plates and belts of the model stand in front of. It now falls back to `body` and pushes the face out to the outermost box. This is the first time the sash, scars and trophies of a Nemesis can be seen on its body (observed in `bodies`), and the new brand and plates share the same code.
- **Seen and still weak:** the marks are crude flat quads (plates read as grey slabs, the brand is a small tally); the cloak is hidden behind the Order's own cape on `dawnwarden` (it can only show on a rig without a cape; not seen in any capture); the Clans portrait does not show the new marks (it was not looked at after the fix); the dark rows of the graph's lowest rank are cut by the window (it scrolls); busy rows of the graph overlap their edges.
- **Not captured:** a coward's flight, a bounty hunter, a vengeance scene, a grammar recall in a dialogue (covered by the headless test, not seen in a screen).

## Grafts (22/12/2026)

`Graft.java`. Killing a Nemesis offers each of its traits in chat for 5 minutes (`/noctis graft take <n>`). All 36 (bloc x trait) have a perk and a flaw, listed in `Graft.TABLE`. One graft at a time; `/noctis graft remove` removes it. Stored in the progression compound (`graft`, `graftF`), so it survives death and relog. Living Nemeses of the donor's faction deal x1.2 to the bearer. The taunt and donor's rival discount that were considered are **not implemented**. Implemented and unit-tested (offer, take, effects multiplier, drop); the kill-to-offer path with a real Nemesis body and the clan smell have **not been observed**.

## 13. Bodies that match the words (22/12/2026, branch wt/looks)

Before this section one rig per faction wore every Nemesis: the text named thirty weapons, six styles, scars, trophies, traits and a sex, and the body showed a rank scale, a sash and a few flat quads. Now the body is composed from parts after the record.

### 13.1 How it travels and is built

No new payload; the registrar is unchanged. The look sits in the name's insertion as before (`noctis.nemesis:faction:rank:scars:seed:traits:look`). `look` gained bits 19-22 weapon, 23-25 style, 26-28 temperament, 29 heirloom, 30 child's drawing; `seed` gained bits 16-27 trait mask, 28 female, 29-31 epithet. The dossier sends the same numbers, so the portrait in the Clans screen is the same body (the screen was not edited).

- `NemesisLook` (common): decodes the numbers, `compose` picks the pieces (deterministic), grips and reach.
- `NemesisModel` (client): bakes one mesh per distinct look (LRU of 192), animates grip, style and limp. Nothing is rebuilt per frame.
- `tools/nemesis_parts.py`: the only source of `assets/noctis/nemesis/parts.json` and `textures/entity/nemesis_parts{,_glow}.png`.

### 13.2 Claim and what is seen

| The game says | On the body |
|---|---|
| Weapon (10 per bloc) | its own 3D model; grip and blow by family (one hand, thrust, pair, two hands, pole, flail, crossbow, claws); a longer reach for pole, flail, great and thrusting weapons |
| Style | kit and stance: duellist, brawler, ambusher, bulwark, skirmisher, butcher |
| Scars | at the site named (face, eye, brow, neck, chest, arm, hand, leg with a limp) |
| Trophies (count), sash, brand, taken cloak | that many things on the belt, the sash colour, a burnt tally, the other cloak |
| Rank | garments by rank, hats and crowns, capes, height |
| Faction and bloc | colours and emblem; pale skin and red eyes, muzzle, ears and tail, or a person of the Order |
| Man or woman (first name) | build, hair, locks in front of the shoulders, no beard |
| Traits (masked, torch, keys, bell, wire, book, purse, prayer, letters, foam, iron fur, moon, fangs) | the object itself |
| Temperament | vial, war paint, coil, rack or prayer strip; coward and duellist wear nothing |
| Epithet, heirloom, child's drawing | scarred, usurper, unbroken, warlord and avenger marks; a ribbon; a paper on the chest |

### 13.3 Not on the body

Thrall collars of servants, origin, loves and fears, and behaviour tells are told in words only. Coward and duellist have no object.

### 13.4 Pictures

`docs/gallery/looks-houses.png`, `looks-packs.png`, `looks-orders.png` (ten weapons of each bloc beside the description the game gave), `looks-marks.png` (every mark at once, front and back), `looks-blows.png` (mid-blow).

### 13.5 The named voices

Wenna Sallow and the thirty-one residents who take a name have bodies of their own from the same parts (`CastLook`, a table by slug, written after the CAST descriptions of `tools/dialogue_src`). The slug travels in the name's insertion (`noctis.cast:<slug>`). Wenna is still a wandering trader to the server; only her body is drawn over it. Pictures: `looks-voices-1.png`, `looks-voices-2.png`. Ordinary townsfolk keep their faction and role rigs. Story voices without an entity have no body; the Elders and the Ferryman keep their own rigs.
