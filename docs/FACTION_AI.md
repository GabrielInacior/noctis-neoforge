# Faction AI and the living world (Epic 4)

Status: **design, nothing built yet.** Started 16/12/2026. Rules of engagement: this epic is only worked on when the polish epics (interiors, block textures, icons) have nothing left to do; once started it is worked minutely and at whatever depth it needs. Every system below ships with a GameTest, a counter in `/noctis world` (debug command) and a page in `docs/TESTING.md`.

## 1. What exists today (audit, honest)

| Piece | File | What it really does | Gap |
|---|---|---|---|
| Raiders | `Clans.java` (172 lines) | Vanilla Vindicator/Pillager/Illusioner tagged with `noctisClan`. A war-post armour stand spawns three guards; at night it spawns three raiders of a rival clan; a 12,000-tick cooldown. Raiders pick the nearest rival in 22 blocks. | Faction is a tag on a mob, not a state of the world. No territory, no memory, no economy, no reaction to what happened last night, rivals are random. |
| Standing | `Clans.rep`, `OathStanding.java` | One number per player per clan plus one per bloodline. Kills move it by fixed amounts. | Nobody *witnesses* anything (except the Veil for feeding). No rumours, no per-NPC opinion, no decay, no consequences beyond refusing to trade. |
| Residents | `Denizens.java` (526 lines) | `AbstractVillager` with faction/role/rank, trades by tier, quests from nobles. Goals: float, avoid monsters, stroll, look at player. | No routine, no home, no work place, no schedule, no reaction to danger beyond fleeing monsters, no memory, no talk between residents, they never leave the spot. |
| Bosses and fiends | `Dread.java`, `Fiends.java` | Fixed arenas and biome spawns. | Not connected to any faction state. |
| Cities | `towns.py` and NBT | Markers (`noctis_npc_*`, `noctis_post`) spawn once. | The city has no owner state: nobody can capture, starve, burn or reinforce it. |

Conclusion: the *content* (cities, NPCs, trades, quests, raiders) is rich; the *simulation* is almost absent. The epic is to add a simulation layer under the content, not to add more content.

## 2. Design goals

1. **One brain, many bodies.** A server-side `WorldBrain` owns the truth (territories, treasuries, relations, events). Mobs and NPCs are bodies that read goals from it. Killing a body changes the brain; the brain changes what bodies do.
2. **Cause and effect the player can read.** Every change the player causes has a visible consequence within minutes (a patrol route changes, a guard post is reinforced, prices rise, a rumour is repeated by an NPC) and a way to read it (Codex page, a ledger item, the map, NPC dialogue).
3. **Stories on purpose.** A director builds raids, sieges, hunts, plagues and rituals from the state, instead of a random timer.
4. **Cheap and safe.** Strict tick budgets, chunk-aware, no entity scans per tick, deterministic where possible, persistent through restarts, correct on a dedicated server with several players.
5. **Identity.** Vampires, werewolves and hunters do not simulate the same way (see section 6). "Nothing is the same thing with another colour" applies to behaviour too.

## 3. Data model (all in one `SavedData`, `noctis_world`)

```
WorldBrain                       one per server (overworld-owned SavedData, dimension-keyed maps inside)
  tick: long                     brain clock (game time of last full update)
  factions: Map<FactionId, FactionState>
  regions: Map<RegionKey, Region>      region = 64x64 block cell, key = packed (dim, rx, rz)
  settlements: Map<UUID, Settlement>   a city, fort or camp found through its markers
  relations: byte[F][F]          -100..100 matrix, symmetric components for treaties
  events: ArrayDeque<WorldEvent> active, bounded (max 24)
  rumours: ArrayDeque<Rumour>    bounded ring (max 256)
  ledger: log of the last 200 notable acts for the Codex page and debugging

FactionState (9 factions: vesper, frostfang, dawn, thorns, pale, cinder, ashen, penitent, bjorn)
  stance: Expansionist | Defensive | Hunting | Besieged | Ritual
  treasury: silver, blood, food, steel, relics        (ints; each faction values them differently)
  manpower: by role (vanguard, shot, mystic, scout, noble, civilian)
  fear, anger, hope             (0..100, drive the stance)
  goals: up to 3 (ClaimRegion, DefendSettlement, Raid(target), Hunt(target), Feast, Ritual, Retake)

Region
  owner: FactionId | none; influence: short[F]; contested: bool
  threat: byte (monsters, bosses, player-made carnage); wealth: byte; last_seen_player: long

Settlement
  owner; population by role; morale; supplies; walls (0..5); guards_alive; garrison_slots
  markers: posts, beds, workplaces, wells, gates (found once from the NBT markers; cached)
  state: Thriving | Strained | Starving | Besieged | Burning | Fallen | Occupied(by)

Rumour
  subject (player uuid | faction | settlement), kind, severity, origin pos, age, believed_by: bitset(F)
```

```
PlayerFile (per player, per faction; stored in the brain, not in the player NBT)
  esteem: -100..100          grudge: 0..100        rung: 0..6 (the escalation ladder)
  causes: ring of (kind, severity, pos, time, witnessed_by)   why they hate or trust you
  truce: {terms, expires, surety, witness} | none          bounty: silver | none
  nemesis: UUID of the named lieutenant | none           favours: owed / owing (boons)
Haven (registered by a Haven Stone)
  owner, area, banner, defence rating (walls, wards, traps, guards), garrison UUIDs
  raid_log: last raids, outcome, cooldown
Raid
  plan {target, type, composition, method, commander, champion}, phase (intel/omen/muster/march/assault/aftermath),
  parties, route, morale, adaptation notes, deadline (dawn / moon wane)
MasqueradeMeter (per region): breach 0..100, witnesses seen, cleanup actions, hunter attention
```

NPC and raider bodies keep only a small `Memory` tag (home settlement, workplace, schedule seed, last 8 events about the player they witnessed, fear level).

## 4. Systems

### 4.1 Territory and influence
- Influence is a grid of regions (64 blocks). Each settlement radiates influence by its garrison, walls and supplies; patrols and outposts add some; neglected regions decay.
- Ownership flips when a rival's influence exceeds the owner's by a margin for a sustained period; the flip is a *story* (see 4.6), never silent.
- A territory border is visible: banners, patrol density, ambient audio shift, and on the Codex/map page. Entering enemy territory with a hostile standing makes patrols investigate (see 4.4).
- Territory affects gameplay: tolls and prices, spawn tables (a Dawn-held road has holy wards; a Pale-held crypt road has more undead), who attacks you, which quests exist.

### 4.2 Economy and supply
- Five stocks per faction (silver, blood, food, steel, relics). Settlements produce according to their buildings and roles (the smith makes steel, the alchemist consumes herbs/blood, farms make food, a basin makes blood for vampires, hunting parties bring pelts for werewolves).
- Stock levels bend behaviour: low food = more hunting/foraging parties and higher prices; low steel = fewer reinforcements; a blood famine makes vampires raid human settlements; a silver surplus pays bounties.
- The player affects the economy by trading, delivering supplies, destroying caravans, burning storehouses. Prices in `Denizens.trades` multiply by a faction scarcity factor.
- Caravans: low-frequency entities that walk between two settlements along a computed road and can be escorted or robbed.

### 4.3 Diplomacy and war
- `relations[f][g]` moves from events (border incidents, raids, assassinations, shared enemies, treaties). Thresholds create states: war, tension, neutral, truce, alliance.
- Natural blocs: the vampire houses scheme against each other but unite against hunters; werewolf packs are territorial and honour-bound; hunters are a federation with a command chain. Gehena houses have their own rivalries.
- The player can broker (deliver a message, kill an agitator, give a gift), betray, or exploit. Consequences are visible in the ledger.

### 4.4 NPC brain (bodies)
Each Denizen runs a small **utility AI** with goals scored from needs, schedule, memory and brain orders (all cheap, at most one re-evaluation per second per NPC, distance-throttled):

- Needs: safety, hunger/blood, rest, duty, social, faith/ritual.
- Schedule by faction and moon/time: vampires wake at dusk and sleep in coffins at dawn; werewolves roam and gather at the howl-stone at night, civilians shelter at the full moon; hunters keep watch rotations, drill in the yard by day, pray at dusk.
- Home, workplace, gathering place found from the settlement markers (bed, workbench, basin, board, well, bonfire, gate).
- Reactions: flee to the nearest safe building when a threat appears; ring a bell/howl to alert guards (the alert propagates through the settlement with a delay and distance falloff); guards respond, civilians bar doors; after dawn/danger they return to routine.
- Memory: the last events they *saw* involving the player (witnessed kills, theft, feeding, transformation, gifts). Opinion is `faction standing + personal bias + recent memory`. NPCs mention what they remember when spoken to; hostile memory can make them report you.
- Talk: residents exchange rumours at gathering places; a rumour needs a witness and travel time, so a crime in a far village reaches this one hours later if at all.

### 4.5 Raiders, patrols and war parties (bodies)
Replace the per-post spawn with *parties* assigned by the brain:
- Party types: patrol (loop between waypoints in own territory), scouting (probe enemy border), raid (hit a settlement or caravan), siege (several raids plus a siege leader and equipment), hunt (track a target, player or monster), escort, relief (reinforce a besieged settlement).
- A party has a leader, a role mix, supplies and morale. It retreats when morale breaks, returns survivors and loot to the brain (so losses cost manpower), and lets the brain reassign.
- Identity per pact: vampires strike at night with fewer, stronger fighters and drain victims; werewolves hunt in packs (flank, surround, howl for reinforcements, fear of silver); hunters use formations, traps, torches/flares, ranged cover and wards, and retreat to fortify.

### 4.6 World director (stories)
- Every N minutes of play it reads the brain and the players' situations and may start an event: a raid on a settlement near the player, a caravan ambush, a siege of a border keep, a hunt for a fugitive, a plague in a city, a blood moon ritual, a council meeting where two nobles negotiate, a defector asking for help, a faction messenger arriving.
- Events have a lifecycle (omen → active → resolution), bounded count, cooldowns by type and by region, never more than one intense event per player at a time, never in the first minutes after joining or dying.
- Event resolutions write back to the brain (capture, burn, resupply, flip territory) and to the ledger.

### 4.7 Player-facing reading
- Codex chapter "The World" with a live territory map (regions coloured by owner and contested hatching), faction relations, rumours known to the player, active events near them.
- NPC dialogue that cites real state ("The Pale are starving since the road burned").
- Notifications via the existing HUD overlay for an event omen, never spam.
- Items for interaction: a Faction Seal/Letter to deliver, a Banner to claim an outpost, a Ledger to read the world.

## 4.8 Grudges, bounties and war on the player (the escalation ladder)

Standing is replaced by two separate numbers per player per faction, because love and fear are different things:

- **Esteem** (-100..100): what they think of you. Raised by deeds that serve them, gifts, trade, quests, tribute; lowered by betrayal, theft, killing their own.
- **Grudge** (0..100, plus a memory list of *causes*): how much they want revenge. It rises faster than it falls and remembers *why* (killed a resident, burned a storehouse, broke a truce, fed in public, raided a caravan, stole a relic). Grudge decays slowly only while the faction has a bigger problem or the player stays out of sight.

Each faction reads Grudge against its own temperament and climbs a ladder. Every rung is announced (an omen the player can read, never a surprise from nowhere):

| Grudge | Rung | What happens |
|---|---|---|
| 10 | Cold shoulder | Prices up, quest givers refuse, rumours spread. |
| 25 | Watched | Scouts and spies shadow the player in their territory; guards challenge on sight. |
| 40 | Warning | A messenger delivers an ultimatum (a letter/token item) naming the causes and the price of peace. |
| 55 | Bounty | A bounty is posted; hunting parties and bounty-hunter NPCs track the player; a nemesis lieutenant is named. |
| 70 | Reprisals | Retaliation raids on the player's allies (a friendly settlement the player traded with is attacked), and caravans stop serving the player. |
| 85 | Open war | Siege-class raids against the player's registered havens; assassins; the faction's champion is sent. |
| 100 | Extermination | Total war: its leaders take the field, all parties target the player, peace needs a heavy price. |

The faction's **stance** and temperament change the rungs: vampire houses prefer intrigue and assassination before open war; werewolf packs give a warning howl and then hunt; hunters publish a writ, hold an inquest and march.

### Havens (what can be raided)
The player's base only counts as a target if it is a registered **haven**: a placed Haven Stone (new block; one per base, recipe in the progression) that records the area, a banner, the owner and the garrison. Unregistered builds are never raided, so the system cannot grief survival worlds that did not opt in. A haven has Defences (walls, wards, traps, turrets, hired guards and allied NPCs) that the raid planner reads when it chooses its composition and timing. Raids are also scaled by the player's Blood Level and the haven's defence rating so that they are hard but fair; server config can turn base raids off.

## 4.9 Raids as big, staged events

A raid is not "mobs appear at night". It is a scripted but state-driven event with a planner and phases. The raid planner picks the **target**, **composition**, **timing** and **method** from the brain:

1. **Intelligence**: spies or scouts visit the target days earlier (their sightings are written into the raid plan; the player can catch and interrogate a spy, kill it, or feed it false information).
2. **Omen**: an announced warning (drums, howls, bells, a letter, the sky and ambient sound changing, distant fires at the border), long enough for the player to prepare (minutes to an in-game day depending on rung).
3. **Muster and march**: a visible column forms at the faction's staging settlement and travels the real route (it can be intercepted, ambushed, slowed by traps, or turned back by killing the commander); siege equipment moves slower.
4. **Assault waves**: scaled waves with roles: breachers and rams to open walls, shield line, archers/shooters on high ground, mystics (curses, wards, blood magic), flankers/beasts, saboteurs who light fires and poison wells, a **commander** who directs and can be killed to break morale, and for the highest rungs a **champion** (a mini-boss with unique mechanics in the Dread style).
5. **Adaptation**: the raid reads the defences: if the front gate holds, flankers go to the weak wall; if the player hides indoors, saboteurs burn; if a commander falls, the plan changes; morale decides retreat or reinforcements.
6. **Aftermath**: survivors flee, loot and captives are recorded (a captured NPC ally can be rescued in a follow-up event), buildings burned stay burned, the brain updates (grudge, manpower, esteem of others who saw it), and a rumour spreads. Victory gives a trophy and a reputation boost with the enemy's enemies; defeat costs supplies and may cost the haven.

Raid types by faction identity: **Vampire** (night assault, blood fog, thralls and bats, a lord who dominates defenders, infiltrators who open the door from the inside, dawn is their deadline), **Werewolf** (a hunt moot: scouts, howl, pack surround, a berserk alpha, breaks palisades, they retreat if the moon wanes), **Hunter** (a crusade: formation, torches and flares, silver weapons, ballistae/cannons if the faction has them, inquisitor who purges, daylight assault, traps laid in advance). The Gehena houses have their own variants.

Raids never run unless: the player has been seen/registered, enough real time has passed since the last raid, the world is loaded around the target, and the total number of simultaneous raids in a world is capped. Every raid is logged in the ledger.

## 4.10 Making peace (every war has a way out)

Peace is a game of its own, not a button. Methods, from cheap to costly:

- **Atonement quests** tied to the causes in the grudge memory (return the stolen relic, free the captive, kill the agitator who blames you, rebuild what you burned, defeat the faction's own enemy).
- **Tribute**: deliver silver, blood, food or steel in the quantities the faction actually lacks (the brain knows), in a ritual at their gate.
- **Envoys and parley**: craft or earn an Envoy's Seal; a third faction or neutral power can broker (at a price and a favour owed). A parley is a short scripted negotiation with options shaped by the player's esteem and the causes.
- **Hostage / exchange**: give an ally or an item as surety; if the surety is harmed the truce breaks.
- **Duel of champions / trial by combat**: settle a feud one-on-one against the faction's champion or a proxy; lets a strong player skip the economy of peace.
- **Blood oath / Pact of Peace**: the strongest and longest peace, with terms (borders, tribute, mutual aid) and a witness; breaking it has the worst consequences.
- **Submission**: swear yourself to the faction's rank ladder, which resets grudge and opens its quests but costs standing with its rivals.

A truce has a duration, terms and a *betrayal cost*. Wars can also end on the faction's side: it loses a bigger war, starves, or its leader falls, and the brain opens a window for peace. Peace changes the world: guards stand down, the bounty is lifted, trade reopens, and former enemies may become allies.

## 4.11 Court politics, favours and the Masquerade (the Bloodlines layer)

- **Boons and debts**: favours are a currency. NPCs trade them, a noble can call one in (an errand, a vote, a hush), and unpaid debts turn into grudge. The player's ledger lists who owes what.
- **The Masquerade** (a world-level pressure): open feeding, transformation and killing in front of mortals raises the Masquerade breach meter in the region. At low levels the Hunter order notices and investigates; at high levels inquisitions, curfews and purges begin and vampire elders punish the breaker themselves (it is *their* secret too). The player can clean up (kill witnesses, bribe, glamour, destroy evidence) at a cost, or lean into chaos as an anarch.
- **Courts and councils**: each house has a hierarchy (ranks already exist in `Denizens.RANK`); the player can rise by deeds and be elected, accused, exiled or hunted by their own house. Rival houses can ask the player for covert work (assassinate, steal, frame), and the consequences ripple through relations.
- **Hunger and haven**: vampires need blood sources (a herd of willing humans, bottles, basins); the brain watches the player's behaviour, and neglect or abuse is observed by NPCs.
- **Werewolf society**: packs have an alpha, challenges, territory marking and moot councils; a player wolf can challenge for rank, which flips the pack's behaviour toward the player and its neighbours.
- **Hunter society**: orders with a chain of command, writs, inquests; the player can join, infiltrate, or be hunted; a hunter order that loses too many members opens recruitment and radicalises.
- **Secrets and information**: factions hold secrets about each other (leaked via spies, prisoners and rumours); the player can sell, use or bury them; truth spreads through the rumour network with fidelity loss, so false rumours can start wars.

These layers all read and write the same brain, so a single act (feeding on a merchant in a hunter town) can cause a Masquerade breach, shift esteem for three factions, raise a grudge cause, create a rumour, change a patrol route and, ten minutes later, a bounty letter.

## 5. Performance and persistence

- Brain update: split work over ticks. Budget target: **under 0.4 ms average server tick** with all 9 factions and 64 settlements; settlement and region updates are queued (round-robin, one slice per tick), full recompute of influence every 200 ticks, relations every 1,200 ticks, the director every 600 ticks.
- NPC AI: only NPCs within 96 blocks of a player (or in a loaded chunk with an active event) run the utility step; the rest are *abstracted* (their state advances with the settlement).
- No `getEntitiesOfClass` per NPC per tick: the brain keeps registries (UUID to entity data) populated from entity add/remove events; proximity uses region buckets.
- Persistence: `SavedData` with a version int, compact packed arrays, bounded rings. No save compatibility is needed before release.
- Safety: all brain mutations happen on the server thread; client only receives snapshots (a small payload: region owners, relations, rumours known), versioned and rate-limited.
- Config: master switch and intensity in the existing common config (`noctis-common.toml`) for server owners.

## 6. Per-pact simulation identity

| | Vampires | Werewolves | Hunters |
|---|---|---|---|
| Resource that matters | blood, influence | food, territory | steel, silver, faith |
| Social structure | courts, intrigue, debts | packs, alpha and challenges | orders, command chain, oaths |
| Expands by | infiltration and feasts, claiming havens | marking ground, driving rivals out | building forts, roads and wards |
| Raids look like | few elites at night, drain and vanish | pack surround, howls, retreat to the wild | squad with formation, flares, traps |
| Fears | dawn, holy wards, running out of blood | silver, fire, losing the alpha | the full moon, plagues, desertion |
| Unique events | blood feast, coup, masquerade breach | hunt moot, alpha challenge, moon rite | crusade, inquisition, muster |

## 7. Build order (each step playable and tested before the next)

1. **Foundation**: `WorldBrain` SavedData, factions registry, region grid, settlement discovery from markers, `/noctis world` debug output, tests for persistence and budgets.
2. **Bodies get a home**: NPC home/work/gathering assignment, schedules by time and moon, doors and beds used, shelter on alert. Residents visibly live.
3. **Alert and reaction**: danger sensing, bell/howl propagation, guards responding, civilians fleeing and barring, return to routine. Memory of witnessed events and hostility reports.
4. **Parties**: patrol, raid and relief parties replace the post spawner; morale, retreat, losses feed manpower.
5. **Territory**: influence, flips, borders, toll/price/spawn effects, Codex map.
6. **Economy and caravans**: stocks, scarcity prices, caravans, famine behaviours.
7. **Diplomacy**: relations, blocs, treaties, betrayal, player brokering.
8. **Director and stories**: events with omen/active/resolution, writes back to the brain.
9a. **Grudge, bounty and the escalation ladder** (4.8), including the Haven Stone and registered havens.
9b. **Staged raids** (4.9): planner, spies, omen, march, waves with roles, commander and champion, adaptation, aftermath.
9c. **Peace** (4.10): atonement, tribute, envoys, hostage, duel, blood oath, submission.
9d. **Masquerade and court politics** (4.11): breach meter, boons and debts, councils, pack and order politics, secrets.
9. **Rumours and dialogue**: witness-based spread and NPC lines that cite real state.
10. **Polish and balance**: tuning passes, performance capture on a dedicated server with several players, documentation, hand-check list.

## 8. Test plan

- GameTests (deterministic, small): brain persistence round-trip; influence flip at the margin; settlement discovery from markers; party loses morale and retreats; rumour needs witness and distance; director never exceeds bounds; relation thresholds; price scarcity factor; performance budget with synthetic 64 settlements and 400 NPCs.
- Observed runs: a night in a Vesper town (routine, alert, response), a raid on a border settlement, a faction flipped by neglect, a caravan robbed and the consequence read in the ledger; captures stored in `docs/gallery`.
- Multiplayer: two players in different regions do not starve each other's events; one player leaving mid-event; server restart mid-siege.
- Mark each system in `docs/TESTING.md` as implemented / observed / inferred / needs test.

## 9. Open questions to settle while building

- Does a *settlement* exist as a data object even if its chunks never loaded? (Proposed: yes, discovered when a marker first loads; before that the brain only knows a generation-time seed position.)
- How aggressive may raids be against a player's base? (Proposed: only against bases that hold a faction banner, opt-in, and scaled by the player's Blood Level.)
- Where does the player see the territory map in 3D space? (Proposed: a Codex page first; a held Cartographer's Map item later.)

## 10. Implementation status (steps 1 to 3 of the build order, Claude, 16/12/2026)

Marks: **implemented** = code exists and compiles; **tested** = covered by `WorldBrainTest` (run inside the `pactos` GameTest, 4146 assertions, "All 4 required tests passed"); **observed** = seen in the running game (nothing yet: no client was started); **needs test** = a hand check in `docs/TESTING.md`.

### Built

- **WorldBrain** (`src/main/java/br/noctis/WorldBrain.java`, common side, one `SavedData` per server named `noctis:world`, stored in the overworld data folder as `data/noctis_world.dat`). Codec serialization with a version number; a wrong version or malformed array decodes to a fresh seeded brain. Implemented and tested (round trip through compressed NBT).
  - Nine factions, indexed as in `Denizens.FACTIONS`: 0 vesper, 1 frostfang, 2 dawn, 3 thorns, 4 pale, 5 cinder, 6 ashen, 7 penitent, 8 bjorn. Pact from `Denizens.Faction.clan()` (1 vampire, 2 werewolf, 3 hunter); the "bloc" is the pact (Night Courts, Moon Packs, Hunter Federation).
  - Per faction: strength, food, silver, blood, steel, relics, stance, current goal slot. Seeded by pact. There is no production or consumption yet (step 6).
  - Region grid of 64 x 64 block cells per dimension, created lazily (key = 8-bit dimension index, 28-bit x, 28-bit z, in a `Long2ObjectOpenHashMap`), pruned after 24000 idle ticks with no influence and no owner. Per region: influence per faction, owner, contest flag, the tick a player last stood there.
  - Settlements: id (a name-UUID of dimension, site and position, so discovery is idempotent), faction, dimension, centre, radius, tier 1 to 5, state (thriving, strained, starving, burning, fallen, occupied), garrison, walls, supplies.
  - Relations: 9 x 9 matrix, -100..100, baseline by pact plus named overrides, states WAR (-60 and below), TENSION (-25), NEUTRAL, ACCORD (25), ALLIANCE (60). Drifts one point toward baseline per 1200 ticks.
  - Ledger of 200 entries (settlement found, loss, flip, relation crossing, rung change, grudge, note), history of 128 ownership changes, 256 rumours (life 168000 ticks), all bounded and trimmed on insertion.
  - Per-player standing as two numbers per faction, as in 4.8: esteem (-100..100) and grudge (0..100). Grudge causes are a bounded list (6 per faction; the same kind within 1200 ticks merges). The grudge cools one point per 1200 ticks after 12000 quiet ticks. Rungs at 10, 25, 40, 55, 70, 85 and 100 (see deviations). At most 256 player files; calm files are evicted first.
- **Settlement discovery** (implemented, tested at the table and queue level; needs a hand test for the real chunk path). `ChunkEvent.Load` queues every valid structure start whose id is in the `SITES` table (38 structures with faction and tier). The queue is a bounded `ConcurrentLinkedQueue` (256) drained 8 per fast cycle. Dungeons, boss sanctums, bloodline crypts and ambiguous structures are deliberately not settlements.
- **Staggered tick** (`WorldBrain.onTick` driven by the overworld game time, guarded by `Config.brain()`): fast cycle every 20 ticks (offset 3: discoveries, player presence), influence cycle every 100 (offset 17), slow cycle every 600 (offset 211: decay of grudges, rumours, settlement state), relations cycle every 1200 (offset 411). The offsets never coincide. Each game time is handled once. No allocation in the steady state.
- **Territories** (step 2, implemented and tested). Per region influence of every faction. A settlement is a source of power `tier * 100 + garrison * 2 + walls * 20 + supplies / 2` (0 when fallen) spread over a radius of 0 to 4 cells by tier with a squared falloff; the footprint of a large settlement is added. Influence grows by a quarter of the gap per cycle and fades by a sixteenth, with a ceiling of 1000. Ownership: a faction claims a free region after 3 cycles with 100 influence and a lead of 30; the owner holds above 40 and abandons after 6 cycles below; a rival flips an owned region after 12 cycles with a lead of 60. Every change goes to the history and flips and losses to the ledger (claims go to history only, so the ledger is not flooded).
- **World seeding of relations** (implemented and tested): vampire courts among themselves -8, werewolf packs among themselves -10, hunter orders among themselves +30, vampires against werewolves -40, any pact against the hunters -70, then explicit overrides (for example Vesper and Frostfang -35, Vesper and Thorns -25, Frostfang and Bjornheim +30, Dawn and Penitent +25).
- **/noctis world** (`WorldCommand.java`, permission level 2, English via `T.tr` / `T.n`, translated in all eight languages): `status`, `regions`, `settlements`, `events`, `standing <player>`, `grudge <faction> <value> [player]`, `reset`. `regions` draws a 15 x 15 map of cells around the player (letter per faction, lowercase when contested, bold on a settlement, `+` influence not yet claimed, `.` unknown, `@` the player) with a legend and the influence breakdown of the cell under the player. Tested through the real dispatcher with a capturing command source (permission 2 passes, permission 0 is refused).
- Master switch: `worldBrain` in the common config (default true). When false the tick and the discovery do nothing and the commands still read the stored brain.

### API other code calls

`WorldBrain.get(MinecraftServer | ServerLevel)`; `WorldBrain.owner(ServerLevel, BlockPos | x, z)` (faction index or -1), `influence(level, pos, faction)`, `contested(level, pos)`; instance: `settle(...)`, `settlementsOf(f)`, `nearest(dim, x, z, faction)`, `relation(a, b)`, `stateOf(a, b)`, `shiftRelation(a, b, d)`, `setRelation`, `log(...)`, `addRumour(...)`, `esteem(uuid, f)`, `grudge(uuid, f)`, `rung(uuid, f)`, `causes(uuid, f)`, `adjustEsteem`, `addGrudge(uuid, f, amount, Cause, ...)`, `setGrudge`, `reset()`. Cost counters: `WorldBrain.statTicks / statNanos / statMaxNanos / statCycles`, `resetStats()`.

### Cost

Measured by the test with 64 synthetic settlements and 1724 live regions over 6000 ticks of the real `step` method: 0.0015 to 0.0025 ms per tick on average (two runs), longest single cycle (the influence cycle) 0.24 to 0.37 ms. Saved size 20 KB compressed for that load. With the shipped 38 structure types an ordinary world holds a few dozen settlements, so the real cost is below the synthetic figure. Needs a capture on a dedicated server with several players.

### Deviations from the design, and why

- Rung scale is 0..7 with 0 meaning calm (design: 0..6) so that "calm" is a rung of its own in the readout.
- "Truce" is not a relation state; ACCORD takes its place until treaties exist (step 7).
- Discovery uses structure starts at chunk load, not NPC markers, because NPCs do not yet have homes (step 2 of the build order is still to come) and structure starts are exact, cheap and idempotent.
- Region claims are written to the history list only, not the ledger, to keep the ledger readable.
- Added the `worldBrain` config switch (not in the design).
- Stance is stored but unused; fear, anger, hope, wealth source, manpower table, goals, Haven, raid, truce, bounty and nemesis records are not built yet.
- Relation changes from border incidents (contested regions) are not built; only baseline drift is.

### Not built

Everything from build step 4 on: NPC homes and schedules, alert and reaction, parties, territory effects on gameplay (tolls, prices, spawns), the economy, diplomacy, the director, the escalation ladder behaviour, raids, peace, Masquerade, rumours in dialogue. The brain only observes and records; nothing reads it for behaviour.

### Recommended next step

Step 2 of the build order ("bodies get a home") is the natural consumer: give each resident a home and a work post from the settlement list and its building markers, and make `WorldBrain.settlementsOf` and `nearest` the lookup. Parties (step 4) can follow once residents exist, because losses must feed manpower. Hand-check discovery in a natural world first (docs/TESTING.md, "World brain").


## 11. Implementation status (build step 2 "bodies get a home" and the ladder of 4.8, Claude, 16/12/2026)

Marks: **implemented** = code exists and compiles; **tested** = covered by `NpcBrainTest` (run inside the `pactos` GameTest next to `WorldBrainTest`, 1029 assertions, "All 4 required tests passed"); **observed** = seen in the running game (nothing: no client was started); **needs hand test** = listed in TESTING.md "NPC brain and grudge ladder".

### Built (A, the NPC brain, `NpcBrain.java`)

- **Mind** (tested, saved with the entity under `Mind`, codec round trip through NBT and JSON, wild numbers clamped on load). Every `Denizens.Denizen` has `settlement` (UUID of a registered settlement, or none), `home` (a bed found through the point-of-interest index, else for vampires a coffin within the settlement, else the post), `homeKind` 0 post, 1 bed, 2 coffin, `post` (where the structure put the resident, so the work post is the stall, forge or desk the template placed it at), `tired` and `fear` 0..100 and a memory of at most 8 entries (kind, player, time, severity; the same kind about the same player within 600 ticks merges; entries fade after a week). Residents that stand outside every settlement keep their post as home.
- **Group register** (tested). `NpcBrain.GROUPS` maps a settlement id to its folk, its guards, the beds already claimed and the gathering square (the post nearest to the centre of the residents' posts). Residents join on `EntityJoinLevelEvent` and leave on `EntityLeaveLevelEvent`.
- **Schedule** (`scheduled(In)`, tested at every edge). Pure function of pact, role, rank, clock, moon and a per-resident seed. Vampires: nobles (role 4 or rank 3+) sleep shuttered by day, wake at dusk (12000), hold court (half of them, 13500 to 18500), work, go home at 22500; servants keep the day, attend the court at dusk, rest after 19000. Werewolves: labour by day, the pack gathers at the den from dusk to 19500 and goes home; a full-moon night (moon phase 0, from 12000) is a moot at the den until 22500. Hunters: drill by day, prayer at dusk (12000 to 13500), two shifts of watch (13500 to 18000 and 18000 to 22500, by seed), the captain keeps the whole night, civilians bar the doors on full-moon nights. Fixed-time dimensions (Gehena) run a synthetic night cycle.
- **Utility choice** (`decide(In)`, tested). The schedule scores 60 (rest 70), weariness scores 85 at 100 with hysteresis down to 60, safety scores the larger of fear and the alarm heard (90 alarm, 45 unease). Danger sends a vampire or hunter civilian to shelter (home, door closed), a wolf to muster at the den, a hunter captain to the post. A step runs every 20 ticks per resident (staggered by entity id), only when a player is within 96 blocks, and only when `worldBrain` is on.
- **Movement** (implemented, needs hand test). `GoToSlotGoal` walks to the target of the slot with a path no more often than every 40 ticks and stops when close; `LingerGoal` wanders a few blocks around it; `OpenDoorGoal` plus `setCanOpenDoors(true)`; sheltering residents shut the door of the house; `AvoidEntityGoal` for monsters and for beast-form players (a bat or a wolf, by the pact's own reaction table `formReaction`). The random stroll was removed from Denizens.
- **Alarm** (tested, `raise`, `hearing`, `calm`). One shared alert state per settlement lives on `WorldBrain.Settlement` (runtime only, never saved): kind (PACK, MONSTER, BEAST, CRIME, RAID), origin, who is blamed, start, end. It travels from the origin at the speed of the pact (vampire whisper 4.0 blocks per tick, range 64, 1200 ticks; werewolf howl 2.5, range 96, 1500; hunter bell 1.5, range 96, 1800), is heard at full strength inside 40 blocks and as unease beyond, fades to unease in its last 400 ticks, and guards hear half again as far and always at full strength. A raised alarm sounds (bat wings, howl, bell), shows smoke for vampires and sends one line to players within 96 blocks. A howl is answered: every calm settlement of the same pact within 192 blocks gets a short PACK alarm and its guards march to the origin.
- **Witnesses and memory** (tested). `witness` lets residents within 16 blocks with a line of sight and the guards remember a deed; `watchers` counts them for the Veil, whose Masquerade count now includes the residents.
- **Guards** (tested). The existing clan Raiders spawned at war posts by `Clans.tick` are marked as guards of the settlement they stand in (`NpcBrain.guard`, persistent data `noctisGuard`, `noctisPost`, `noctisFaction`, `noctisSite`). `GuardGoal` (every 20 ticks) walks the patrol around the post, answers an alarm by marching to its origin or the pack's rally point, and challenges known players.
- **Service** (`Ladder.meet`, `reprice`, tested). A resident in the middle of a refusal, a nap or fear does not trade: afraid (fear 80 and a remembered wrong, or a beast-form player a civilian of the hunters flees), refused (rung 3 and above for every merchant, rung 1 and above for the contracts of nobles), resting (vampire nobles by day unless an alarm woke them); sneaking while talking to a noble skips the contract refusal and opens the stall. Friendly esteem gives a discount, rung 1 and 2 raise prices by 25 and 40 percent. At esteem 25 or more and a calm rung a resident tells you a rumour chosen by pact (houses gossip about who is at war, packs about ground taken, the Order about crimes).

### Built (B, the ladder, `Ladder.java`)

- **Crimes** (`Crime`, tested): assault 3 seen / 1 unseen grudge, murder 12/4, guard killed 8/3, theft 4/0, feeding in public 10/3, beast shown 5/0, trespass 2/0, aided an enemy 3/3. Esteem moves with each (assault -2, murder -10, guard -8, theft -3, feeding -6, beast -2). Murder, guard and assault make the victim's enemies approve (+2 or +4 esteem) and, on a witnessed murder, its sworn allies resent (+3 grudge). Each commit writes a cause, and a witnessed one a rumour that the faction believes.
- **Wiring** (implemented, `Ladder.assault` and `killed` and `looted` tested directly; the events need hand tests): `LivingDamageEvent.Post` (hitting a resident), `LivingDeathEvent` (a resident or a guard; bounty hunters are never counted), `PlayerContainerEvent.Open/Close` (taking items from a container inside a settlement within 6 blocks, seen, esteem under 50), `Veil.fed` (also for Denizen victims) and `Veil.transformed` through `Ladder.masquerade`, contracts through `Ladder.contractDone`, trades through `Ladder.traded`.
- **Rung effects** (tested): rung 1 prices +25 percent and no contracts from nobles; rung 2 guards challenge in the pact's voice (once per 600 ticks per guard and player); rung 3 merchants refuse and guards in or near the settlement strike on sight; rung 4 and above guards strike anywhere and bounty hunters are sent. `Ladder.friendly/hostile` replace `Clans.friendly` for the raiders: guards no longer attack Denizens of factions that are not at war with them, and the vanilla illagers no longer target Denizens at all.
- **Announcements** (tested): every rung change is told once (`PlayerFile.told`, saved with the brain, `WorldBrain.VERSION` 2): a line at each rung, a warning when within four points of the next, a relief when it falls. Rung 3 delivers a paper item (Sealed Letter of a house, Moot Summons of a pack, Writ of the Order) and rung 4 a Wanted Notice with the reward (20 + (grudge - 54) x 5 silver), both with lore that lists the causes and the price of peace (placeholder `10 + 3 x grudge`).
- **Bounty hunters** (tested): from rung 4, one party at a time, only when a settlement of the faction is within 192 blocks of the player, never in the first 1200 ticks, never at a creative or peaceful player, cooldown by rung 6000/3600/2400/1200 ticks, cap 1/2/3 parties, life 9000 ticks. Vampire houses send one lone assassin (an Illusioner) at night, packs two or three wolves at night, the Order a pair of hunters at any hour.
- **Raid hook** (tested): `WorldBrain.raidPressure(UUID, faction)` is 0 below rung 4 and then `(grudge - 54) * 100 / 46` clamped to 1..100; `raidTarget(UUID)` is the faction with the highest pressure or -1. `raidPressure(ServerPlayer, faction)` is the static convenience. Nothing reads it yet. `/noctis world standing` prints the bounty and the pressure.

### Built (C, three pact flavours)

- Vampires, blood and intrigue: nobles keep the night and sleep shuttered; a house reacts to the Masquerade with double the esteem loss and "the elders will hear of this" (the breach is its own secret); alarms are whispers (fast, short range, silent, smoke); rung 3 is a sealed letter; hunters are a lone assassin by night; houses gossip about relations.
- Werewolves, pack and territory: the pack gathers at its den every evening and all night at the full moon; a howl is answered by neighbouring packs (`packCall`); a stranger lingering on the ground of a pack is howled at (warning, 2400 ticks) and then charged with trespass every 300 ticks while a packmate sees them (werewolf players and friends of the pack are exempt); rung 3 is a moot summons; hunters are wolves by night; packs gossip about ground taken.
- Hunters, order, steel and faith: drill, prayer at dusk and two shifts of watch; a bell with the longest ring; guards strike a shapeshifter on sight (`inForm`); a beast in view alarms and charges BEAST; civilians bar the doors at the full moon; rung 3 is a writ of inquest; hunters come in pairs at any hour; they gossip about crimes.

### API other code calls

`NpcBrain`: `GROUPS`, `group(UUID)`, `residents()`, `guards()`, `scheduled(In)`, `decide(In)`, `nocturnal(In)`, `phaseOf(clock)`, `think(Denizen, level, now, clock, moon)`, `step(Denizen, level, now)`, `raise(level, settlement, Alarm, pos, who, now)`, `hearing(settlement, x, z, now, trained)`, `calm(settlement, now)`, `witness(...)`, `watchers(player)`, `guard(Raider, post, clan)`, `isGuard`, `guardFaction`, `guardSettlement`, `guardPost`, `inForm(player)`, `formReaction(bloc, pact)`, `statThinks/statNanos/statMaxNanos/statTicks/statAlarms/statPackCalls`, `averageMs()`, `resetStats()`. `Ladder`: `commit`, `assault`, `killed`, `looted`, `masquerade(player, feeding)`, `contractDone`, `traded`, `meet`, `reprice`, `pricePct`, `priceDiff`, `rumourFor`, `hostile`, `friendly`, `challenge`, `deliver`, `announcement`, `bounty(grudge)`, `peacePrice(grudge)`, `sendHunters`, `hunters`, `bounties`, `trespass`. `WorldBrain`: `raidPressure(UUID, faction)`, `raidTarget(UUID)`, `within(dim, x, z, slack, faction)`. Commands: `/noctis world npcs` (counts, what they do, cost, active alarms), `/noctis world alarm [kind]` (rings the settlement under you), `/noctis world calm`.

### Cost

`NpcBrainTest.cost` builds 200 Denizens and 20 guards in one settlement with a player nearby, runs the real `NpcBrain.step` and the guard goal once per 20 ticks over 1200 ticks and reads the counters: 0.027 to 0.034 ms per tick on average in a calm town, 0.023 to 0.039 ms under alarm with 160 of 200 sheltering, slowest single step 0.09 to 0.36 ms (the first step after a path request). Budget 0.4 ms. The path requests are bounded: one per resident per 40 ticks and only for residents near a player.

### Deviations from the design, and why

- Guards are not a new entity: they are the clan Raiders that `Clans` already spawns at war posts, marked with persistent data; `Clans.java` gained one line there and `Ladder.friendly` replaces `Clans.friendly` in two places. There is no priest, smith or patrol role in `Denizen`, so the work post is the position the structure placed the resident at; "smiths at forges" and "priests in the chapel" follow from the templates placing them there.
- Memory of the player is per resident, not shared by gossip (4.7 propagates it through the rumour list only).
- Scouts at rung 2 are not built; the rung 2 effect is the challenge line. The peace price is a placeholder.
- The region Masquerade meter (4.11) is not built: the Masquerade works per witness through `Veil` and `Ladder.masquerade`.
- The `worldBrain` switch also gates the NPC brain (no separate config).
- Chest theft counts any drop in the item count of a container menu in a settlement; a hopper or a menu that moves items out without the player is not distinguished.

### Not built

Raids (4.9) and their planner; havens; peace and truces (4.10); the world director (4.6); parties (4.5) and the wandering emissary body; favours and the court (4.11); production and consumption (4.2); the Masquerade region meter; gossip between residents; scouts at rung 2. Blocks of the settlement are not saved with the guards: after a restart a guard is re-armed on join and keeps its post from the saved data.

### Recommended next step

Step 5 of the build order: raids on the base of a player, reading `WorldBrain.raidPressure` and `raidTarget` as the planner input, with `Ladder.hunters` and the alarm state as the departure points, the alarm kind `RAID` already accepted by `NpcBrain.raise`, and `Ladder.peacePrice` plus the notices as the front door of 4.10. First hand test everything in TESTING.md "NPC brain and grudge ladder" in a real world so that the schedules and the guard patrol are confirmed before they carry a raid.

## 12. Implementation status (build step 5 "raids in phases" and the peace system of 4.10, Claude, 17/12/2026)

Marks: **implemented** = code exists and compiles; **tested** = covered by `RaidTest` (run inside the `pactos` GameTest after `NpcBrainTest`); **observed** = seen in the game (nothing yet); **inferred** = designed from the rules above, not run; **needs test** = hand check in `docs/TESTING.md`.

### Built

- **Files.** `Raids.java` (the SavedData `noctis_raids`, the planner, the phase machine, resolution, reports, events), `RaidForces.java` (units, roles, composition, per-pact behaviour, defence scan, traps), `Peace.java` (emissary, tribute, atonement, truce, duel, `/noctis peace`), `RaidCommand.java` (`/noctis world raids`). Small hooks: `WorldBrain.step` (a `raids` tick every 20 ticks at offset 9, `Kind.RAID`, `shiftGrudge`, `claim`), `Ladder` (`friendly`, `hostile`, `commit`, `meet`, `bounties`), `Denizens.mobInteract`, `Noctis` (init), `Config` (five keys). A separate book from the world brain keeps the brain's codec untouched.
- **Hearth** (tested). The respawn point (bed, coffin, anchor) of the player, else the last Pact Altar used (`Raids.altar`, wired to a right click on the altar; the plain click is tested through the method, the event needs a hand test), else the player. One per player, 256 at most, with the last defence scan and its rating.
- **Gates** (tested, `Raids.Gate`, checked in this order): switch, creative or spectator, peaceful, Blood Level below 18 (banner warnings from level 10, once a day), rung below 5, first 1200 ticks of a session, a truce, a raid already planned, 8 raids in the world, cooldown (2 days for the player, 3 for the faction, times `raidCooldownScale`; a recalled or aborted raid costs a quarter of that), a faction at war (relation -60 or less) with a clearly bigger one (strength 1.5 times) with a settlement within 400 blocks of its staging town, no settlement within `raidRange` (800) of the target. `plan(force)` skips all but the switch and the mode.
- **Phases** (tested for each pact): SCOUTS (9000 to 13500 ticks; one to three spies by strength), WARNING (3, 2 or 1 day by rung 5, 6, 7; four announcements, a banner at 46 blocks when loaded), MARCH (length by distance, 2400 to 9600 ticks; a route of at most 24 waypoints; the column materialises within 112 blocks of a player and is only numbers elsewhere; a held-up column is late by at most 3000 ticks), WAVES (three, with 600 ticks between; deadline at the end of the pact's window), DONE. The assault is aligned to a window: vampires 13000, wolves 13500, hunters 1000.
- **Units** (tested): 11 roles (`RaidForces.Role`), composition from strength, wave, pact, difficulty scale and what is known of the home; at most 40 bodies per raid and 64 in the world; every body tagged `noctisRaid`, never despawns and is discarded on join when its raid is gone. Existing creatures only: Fiends for the houses and packs, Vindicators, Pillagers, Illusioners, a Ravager and a Witch for the Order.
- **Adaptation** (tested on the composition, `scan` tested on built blocks): a scan on a grid of one column in three within 24 blocks, at most 3200 block reads, loaded chunks only. Walls and traps bring sappers (rams or climbers), towers flankers, a moat archers (frost seers for a pack), crops one more saboteur, turrets two more shields.
- **Scouts** (tested): killed, the assault slips at least 6000 ticks, strength -4, intel -34; captured (hit to a quarter of health, it surrenders; right-click), the assault slips at least 30000 ticks, strength -8, intel 0, the plan is told to the player.
- **Resolution** (tested): REPELLED, BREACHED, STALEMATE, TURNED_BACK, RECALLED, ABORTED. The grudge moves by pact: houses -10 if half or more fell (+3 if a lieutenant fell), packs +10 if the alpha or champion fell else -8, the Order +6 if half or more fell else -4; a stalemate +2; a lost home -20, -15 or -10. A repelled raid cuts the staging garrison by twice the losses, makes the faction's enemies like the player (+3 esteem) and pays a gem and XP. A breached home costs at most three stacks of one container, one villager (held as a captive at the staging settlement; `Peace.free` frees them, +4 grudge), and the region (`WorldBrain.claim`). Fires set by hunters stay (at most 8 per raid); nets are removed. Lieutenants that lived are promoted in `Raids.roster` (32, Nemesis-ready: name, faction, trait, rank, kills).
- **Away** (tested): with no player within 128 blocks or the ground not loaded, the wave is settled in the books (`resolveAbstract`: 50 plus the hearth rating minus the strength, 10 to 90, by a roll seeded by the raid) and the report waits for the next login.
- **Pact flavours** (tested as composition, bodies and the rancor rules; behaviours **needs test**): houses at dusk, a Wayfarer guest who opens up to eight doors from inside and becomes a Feral Vampire, thralls, blood-mist casters, a matriarch who dominates; packs at nightfall, flankers by the weakest side, an alpha who howls and calls two runners, fence-breakers, the moon phase (+10 strength at the full moon, -10 at the new); the Order at first light, shield wall and crossbows, pyre-bearers, rams, priests who heal, a captain's horn and bell, three cobweb nets and three hidden snares on the approach. Champion traits (three per pact) in `RaidForces.champion`, `onHit`, `incoming`.
- **Peace** (tested): emissary (rung 3 to 5, within 96 blocks of a settlement, one per faction, a day), safe conduct within 16 blocks; tribute (4 + grudge/4 goods, +25 percent per purchase of the day, grudge -20, esteem +5); atonement by cause (restitution, a named rival champion, a cleansing of 6 to 20 monsters), grudge -8 to -30 and the cause struck; truce (1.5 times the tribute and a gem, three days, grudge -15, guards and hunters stand down, raids recalled; any crime breaks it for +25 grudge and -25 esteem); champion duel (8 emeralds, ring of 14, win -45, draw 3600 ticks, loss +6 and a stronger champion).
- **Commands** (tested): `/noctis world raids list|plan|advance|abort|report|emissary|cost`, `/noctis peace status|tribute|atone|truce|duel`.

### Cost

`RaidTest.cost` (measured, 17/12/2026): three raids in their waves with 38 bodies, the raid step cost 0.006 ms per tick on average (0.85 ms in the longest single step, 150 raid steps), the whole brain 0.006 ms per tick; the idle planner with 3 players 0.011 ms per tick. Budget 0.4 ms. 514 checks, 0 failed, "All 4 required tests passed".

### Deviations from the design, and why

- No "Haven" structure exists, so the hearth is defined as above. The `raidPressure` hook is still the planner's only read of the ladder for rung 4; raids themselves begin at rung 5.
- The column is a level-of-detail object, not a party of pathing mobs for its whole length: it is numbers on a planned straight road with a sideways wobble and gets bodies only near a player. Roads are not routed through terrain.
- No dialogue screen: the emissary talks in chat with clickable options that run `/noctis peace`.
- NpcBrain alarms of kind RAID are not raised yet at a settlement near the target.
- Other languages carry the new strings in English (the checker demands the keys); pt_br is translated.

### Not built (stubs)

- **Hostage swap**: a captive from a lost home could be traded back for a prisoner of the faction. `Raids.captives` exists and `Peace.free` frees one by force; the trade is not written.
- **Oath of blood**: high cost (max health), strong effect (grudge to 0 and a permanent alliance); needs the Blood Web to carry a vow. Not written.
- **Submission**: becoming a client of the faction (tribute every week, no raids). Not written.
- **Envoy broker**: an emissary who brings two factions to terms for the player. Not written; there is no emissary at rungs 6 and 7 by design.
- **Cursed ruin** as an atonement: the cleansing uses monsters near the settlement; a ruin with a boss needs the dungeon list.
- The Nemesis system that promotes roster champions; an NPC brain RAID alarm; wounded raiders limping home; raids in other dimensions than the one the player stands in when planned.


## 13. Nemesis phase 1 (Claude, 17/12/2026)

The Nemesis layer (design in `docs/NEMESIS.md`) sits on top of the brain; phase 1 is built and tested, with no bodies or screen.

- **What it reads and writes**: `Raids.plan` (through the private `leaders`) asks `Nemesis.leader` for the commander (rank 2 to 4 by raid strength) and the champion (one rank higher) of the raiding faction, never a Nemesis that is already out in another raid; if the system is off or the faction's book is full, the old invented champion is used. `Raids.unitDied` reports the death of a roster commander or champion (`Nemesis.raidDeath`), and `Raids.resolve` reports the result (`Nemesis.raidEnd`: won, breached, stalemate, repelled) before the old `remember` lines. `Nemesis.init()` (called from `Noctis` after `Raids.init()`) registers its own listeners for the tick, `LivingDeathEvent` and the hurt event: a player killed by a faction body (guard, bounty hunter, raider with a faction tag) advances that body as a Nemesis; a roster body killed by the player adds a grudge of `(rank - 2) * 3` and a rumour for rank 3 and above.
- **What it does not touch**: territory, economy, diplomacy, the escalation ladder, `NpcBrain`, `Peace` (duel champions are still invented, phase 4).
- **Cost**: one faction per once-a-second check, at most one day of catch-up per check, so no single big tick; 0.0001 ms per tick measured, the slowest check 0.05 to 0.08 ms.
- **Config**: `nemesis` (also needs `worldBrain`), `nemesisPromotionSpeed`, `nemesisMaxPerFaction`. Commands: `/noctis nemesis list|inspect|promote|kill|spawn|reset|sim|cost`.
- **Open**: the pace of promotion and the weight of raid xp are tuned against a model; the first client session decides them.

## 14. The realm: economy, caravans, diplomacy, sieges, director, gossip, territory (Claude, 20/12/2026, branch wt/brain)

The "Not built" lists of sections 10 to 12 (economy, diplomacy, territory effects, director, rumours) are built on top of the brain in a second `SavedData`, `noctis:realm` (`Realm.java`, codec, VERSION 1), so the old `noctis:world` stays small and its version only moved to 3 (a lasting `bias` layer on the relations, drift one point per 1200 ticks, which the realm pushes through `WorldBrain.setBias`). Everything is a pure function of the brain state and one splitmix64 stream saved in the realm (`rs`): the same seed gives the same history, and a save reloaded in the middle of a run continues exactly as an unbroken run does (checked in `RealmTest`).

Status marks: **implemented** (code), **tested** (GameTest or the simulation), **observed** (seen in a run, a log or a screenshot), **not built**.

### 14.1 Cadences and files

| Cycle | Period @ offset | File | What it does |
|---|---|---|---|
| PARTY | 100 @ 61 | `Parties` | moves caravans, relief columns and war hosts; raids on the road; spawns and removes LOD bodies near players |
| ECON | 1200 @ 733 | `Economy` | production, consumption, treasury, shortages, relief and trade caravans, recruits, prices and tolls |
| DIPLO | 1200 @ 907 | `Diplomacy` | moods, treaties, incidents, wars, sieges, tribute, marriages, spies, leaders, packs, crusades |
| DIRECTOR | 600 @ 397 | `Director` | events from world state, with a gap of 9000 to 30000 ticks between two |
| TALK | 400 @ 151 | `Gossip` | rumours spread along social links, with a reliability that decays per hop |

The offsets are co-prime with the brain cycles (FAST 20@3, INFLUENCE 100@17, SLOW 600@211, RELATIONS 1200@411) and the raid tick (20@9); `RealmTest` checks that no two cycles ever land on the same tick. Day = 24000 ticks.

### 14.2 Economy and supply (implemented, tested, observed in the simulation)

- Five goods: food, blood, steel, silver, relics. Each settlement kind (market, farm, fortress, shrine, forge, camp, outpost; from its structure id) makes a table of goods per tier per day (`Economy.PROD`); each bloc has a bent (`BENT`: the courts make 1.9 times the blood, the packs hunt for food and steel, the Order forges steel and silver) and eats what its people need (`CONS`; only courts drink blood). 45 percent of the food a settlement eats is raised by its own people (`SUBSISTENCE`); 18 percent of what is made goes up to the faction's treasury (`TITHE`). The Cinder Pact has `FOOD_BENT` 1.22, found with the simulation (it was starving on 46 percent of the days).
- A labour controller per faction and good (`lab`, 0.6 to 1.9) shifts the effort toward what the faction lacks. State changes output (`STATE_OUT`: thriving 1.0, strained 0.85, starving 0.55, besieged 0.4, burning 0.15, fallen 0, occupied 0.6), damage and plague lower it.
- A shortage is real: it sets `h.shortage` bits, lowers morale, raises unrest, makes the garrison desert, pushes the faction's tolls and the merchants' prices (`Economy.priceShift` is added to the price in `Ladder.reprice`), and, when it is the faction's whole need, feeds its war goal.
- Supply lines: a **relief caravan** leaves the capital for a settlement that has less than 1.5 days of food, blood or steel (cooldown one day, at least 10 units); a **trade caravan** goes between two capitals that are not at war when the seller holds more than 1.2 times its reserve and the buyer lacks the good. Both are `Parties.Party` objects that walk the real road at cart speed, can be robbed, lost in the wilds or taken by an enemy party, and when they reach their town they deliver the cargo. `/noctis world parties` lists them.
- Not built: per-item goods in the player's inventory (the player is paid in silver), a market the player can buy a share of, price memory per merchant.

### 14.3 Parties and bodies (implemented, tested in a world with a mock player)

- A party is a number on a road (position along a polyline, speed, men, cargo, goal); it has bodies only while a player is within `NEAR` 110 blocks: a Denizen caravaneer plus Clans guards (`noctisParty` and `noctisAnchor` tags, at most 28 bodies at once). Bodies are removed when the player leaves and respawned in place, so the party never costs entities far from anyone. `NpcBrain.think` returns early for party bodies, and `NpcBrain.threat` asks `Parties.enemyOf`.
- The player's options: kill the guards and take the cart (`robbed`: the goods are the player's, the faction's anger and fear change through `Territory.deed`, and the faction hears of it); walk with a caravan to its end for silver and standing; leave a war host alone and watch the siege.
- Not built: players escorting a party with an order (the escort is "stay near"), a party with its own pathfinding off the road, physical toll gates on the road.

### 14.4 Diplomacy, war and sieges (implemented, tested, observed in the simulation)

- Every faction has a mood (fear, anger, hope), a treasury need and surplus, spies, and a record of its last war, event and deed. Treaties: truce, accord, alliance, tribute, marriage (each with terms and an expiry); incidents (a caravan raided, a spy caught, a border party meeting) wear a treaty out and name who gave the last offence.
- War has a goal (plunder, claim land, revenge, purge the unclean, drive them out, make them kneel), picked from the declarer's need, anger and bloc. The campaign is a staged siege: MUSTER (a day) then MARCH (along the road, as a party) then INVEST (the town starves, defenders thin) then ASSAULT; a relief column from an ally may break it; the outcome decides the goal's reward (plunder the stores, take the town, abandon it). Peace conditions: exhaustion, a faction down to its last two towns kneels (`Diplomacy.LAST_HOLDS`), tribute for ten days.
- Court and pack and order variants (section 14.7) fire through the same ladders.
- Not built: marriages with a named bride from the Nemesis roster, a treaty the player can broker (the player's peace system of 4.10 is separate), and sieges the player can join as a named mercenary.

### 14.5 Territory effects (implemented; the visual part observed in captures)

- `Territory` announces the land a player walks into (action bar: "Lands of X", tolls, at war, they watch you, they hunt you), warns on contested ground, and draws smoke over burning or besieged towns. A natural monster spawn in Order land is cancelled 45 percent of the time, and none spawns within 32 blocks of a caravan or a relief party. Deeds change hold unrest and morale and faction anger (`Territory.deed`). A war post is held by the holder's clan, or by none when the town fell (`garrisonClan`), and the night raiders of a war post come from the rival faction (`rival`).
- The Clans screen has a **World** tab (`RealmNet.Snap`, a 23 by 23 map of owners with contested hatch, towns with state, caravans, war hosts; the nine factions with their strength, tolls and treaties; wars and sieges with the force on each side; the roads; the chronicle). Network registrar version 11.
- Not built: physical border markers and banners in the world (the screen and the action bar are the only readouts), a damage state on the buildings (the garrison clan changes; the blocks do not), patrol bodies that hunt a hostile player on the road.

### 14.6 Director and gossip (implemented, tested)

- The director (`Director.KINDS`, 15: plague, festival, blight, harvest, defection, assassination, hunt, court, blood feast, coup, hunt moot, alpha challenge, muster, inquisition, scheme) weighs the kinds by the state of each faction (plague where there is hunger, festival where bread is, coup where fear and anger are, hunt moot where the packs are hungry, and so on), with a cooldown per kind and per faction, announces an omen to players near (`OMEN` templates), starts it, and ends it with a chronicle line. About 1.8 events per day.
- Gossip: a whisper has an origin faction, a truth flag and a reliability that drops a step per hop. A resident asked for a rumour (`Ladder.rumourFor`, two thirds of the time when one is available) says it with the wording of the hops: first hand, "They whisper that", "I would not swear to it, but people say". Some whispers are false on purpose ("a false rumour pushed X toward war with Y") and the counter of false rumours is in `/noctis world whispers`.
- The chronicle is a ring of lines (`Realm.Ch` kinds with `%1$s %2$s %3$s %4$s` templates, all through `T.tr`, 8 languages); `/noctis world chronicle [n]` and the World tab read it. It is deterministic for a seed (`chronicle_hash` in the simulation report).
- Not built: a journal chapter that records the player's own part in the chronicle, rumours that the player can start, hearing a rumour in a tavern scene.

### 14.7 Per-pact identity (implemented in the director, the economy and diplomacy)

| | Courts (vampires) | Packs (werewolves) | Order (hunters) |
|---|---|---|---|
| Economy | bent: blood 1.9, food 0.95, steel 0.9; eat 4.5 blood per tier | bent: food 1.3, steel 1.3, no blood; eat 3.0 food | bent: steel 1.35, silver 1.25, relics 1.3; eat 1.3 steel, 1.5 silver |
| Events only they have (`Director.PACTS`) | blood feast (a blood surplus), coup (anger 45 and fear 30), scheme | hunt moot (hungry, or every eighth day), alpha challenge (anger or hope) | muster (the unclean within reach), inquisition (hunger or need) |
| Events shared | court (courts and Order), plague, festival, blight, harvest, defection, assassination, hunt | the same, except court, inquisition | the same, except coup, feast, moot |
| War goals (`Diplomacy.goalFor`) | plunder when blood or food is lacking, claim land, revenge, make them kneel | drive them out (pack against pack: territorial, cells count double), plunder | purge the unclean against any other pact, with a crusade ready (+14 appetite); may fight two wars at once |
| Treaties and borders | a marriage between two courts (1.2 percent a cycle at relation -5 to 44, 25 to 50 days) | border incidents between two packs are 1.8 times as likely as the base rate (between two courts 1.1) | incidents between two orders are the rarest (0.6) |
| Fears | blood, losing the leader, spies | hunger, losing the alpha | desertion, plague |

### 14.8 Commands (implemented, tested)

`/noctis world economy [faction] | relations | treaties | wars | parties | director | chronicle [n] | whispers | cost | simulate <days>` (operator). `simulate` runs on a codec copy of the realm (or a synthetic world with the real structure sites when the real brain has fewer than 8 settlements), so it never changes the world; `cost` reads the real counters.

### 14.9 Simulation (the headless harness, `tools/brain_sim.py`, `BrainSimTest`, `Sim.java`)

The mod cannot run outside the game (the NeoForge loader), so the sim runs inside the GameTest server: `./gradlew.bat runGameTestServer -PnoctisSimOnly -PnoctisSimDays=365 -PnoctisSimSeed=7,11,23` or simply `python tools/brain_sim.py [--days N] [--seeds a,b,c] [--report]`. The world is synthetic (47 settlements over the nine factions, overlapped homes, radii 200 to 1300) and each run checks invariants (`Sim.judge`): no faction is extinct, none holds more than 60 percent of the settlements or reached 55 percent of the strength, at least 3 wars in 100 days and wars that end, never above `MAX_WARS`, no faction short of food on more than 45 percent of the days, no hoard above six reserves, events per day between 0.5 and 12, lists within their bounds, no negative or non-finite stock, parties and settlements in range, and the realm survives an NBT round trip. Wall time is about 10 seconds per 365-day seed.

| Run (seeds 7, 11, 23) | Wars | Sieges | Falls | Incidents | Treaties | Trades | Events per day | Caravans home / lost / raided |
|---|---|---|---|---|---|---|---|---|
| 30 days | 1, 2, 4 | 4, 3, 9 | 2, 2, 5 | 38, 38, 34 | 7, 8, 11 | 14, 16, 20 | 1.77, 1.73, 1.80 | 141/2/20, 138/0/3, 143/1/5 |
| 100 days | 5, 6, 9 | 13, 11, 16 | 5, 8, 10 | 100, 119, 90 | 21, 32, 41 | 22, 24, 24 | 1.79, 1.80, 1.82 | 516/10/60, 566/1/9, 660/14/17 |
| 365 days | 13, 32, 12 | 32, 15, 16 | 13, 9, 10 | 322, 411, 296 | 80, 122, 109 | 34, 39, 31 | 1.81, 1.80, 1.79 | 2301/51/118, 2604/37/10, 3226/70/18 |

Days short of food at 365 days: worst faction 9 percent (Cinder, seed 7), 12 percent (Penitent, seed 11), 3 percent (seed 23); every other faction at most 6 percent. Largest share of settlements ever held: 22.5 percent (Thorns, seed 7). Settlement counts at the end of seed 7: Vesper 7, Frostfang 6, Dawn 8, Thorns 7, Pale 2, Cinder 5, Ashen 6, Penitent 4, Bjorn 4 (the world drifts, no one is wiped out). The data is in `docs/data/brain_sim.json`. Tuning found with it: permanent famines (added subsistence, tithe, treasury seed, labour range, relief cooldown), zero sieges (the campaign was never called), faction extinction (last holds protected, a rest period after a war), a steel drain (recruit throttle, war upkeep one step in five), too many events (director gap). Open: the packs still run short of steel more often than other goods (a structural result of the pack bent).

### 14.10 Cost (measured; for the optimization stage)

Measured with the same method as `WorldBrainTest` (time inside the cycle divided by ticks), in `RealmTest.longRun` (120 days, 47 settlements, 9 factions) and in the 365-day sim:

| System | Mean ms per tick | Slowest single call |
|---|---|---|
| Economy (ECON) | 0.00005 | 0.34 ms |
| Parties (PARTY) | 0.00001 | 0.54 ms |
| Diplomacy (DIPLO) | 0.00003 | 0.16 ms |
| Director | 0.00001 | 0.32 ms |
| Gossip (TALK) | 0.00001 | 0.15 ms |
| Whole realm | 0.00011 (limit asserted: 0.05) | |

With the brain it was already there: WorldBrainTest (64 settlements) 0.0067 ms per tick and 2.2 ms in its longest cycle; NpcBrainTest 0.0216; RaidTest 0.0084 for the raids. Territory (spawn ward, border announce) is per player tick and per spawn event and is not in the table; it does two hash lookups and was not measured separately. Spikes of 40 ms were seen once on a single diplomacy call in an early run (before the per-cycle `gap()` cache) and not since; unconfirmed whether JIT or GC. Not measured: the World tab (client) and the network payload size (23 by 23 bytes plus the lists, under 4 KB).

### 14.11 Not built, honest list

Physical toll gates and border markers; damage and banners on the structure blocks as the holder changes; patrol bodies for hostile players; a journal chapter for the realm; spawn "safe corridors" beyond the 32-block ward around a party; the marriages of Nemesis characters; the player brokering treaties; goods the player can buy and sell on the road; any language but English and pt_br beyond the fallback for the new strings. **Never played**: nobody has walked the world with the realm on in a client for a session; the captures and the GameTest world show the pieces only.

### 14.12 Captures (observed in a client, preview scene `realm`)

`./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=realm` (`RealmShowcase.java`, never in the jar) puts the synthetic world of the simulation into the flat preview world, runs 70 days, and photographs: the World tab in English, scrolled, and in Portuguese (`docs/gallery/realm-world-tab-0.3.png`, `realm-world-tab-scrolled-0.3.png`, `realm-world-tab-pt-0.3.png`), and a caravan with its guards, a war host of nine, and a burning town with its smoke (`docs/gallery/realm-scenes-0.3.png`, left to right).

- **Seen working:** the map reads (nine colours, hatch on contested ground, towns, the player's cross); the side panel, treaties, wars with the leader named, the roads and the chronicle scroll and wrap; the Portuguese is complete after fixes (below); a caravan (a caravaneer and three guards) and a war host (nine bodies of the Cinder Pact) appear as bodies next to the player and walk; smoke and flames rise over a burning town.
- **Found by looking and fixed:** a chronicle line "Ashen Pack broke its treaty with Ashen Pack" (the breaker and the other party were drawn with two independent coin flips; `Sim.judge` now fails a run if any line pits a faction against itself); two towns of one faction with the same site name read as "Pale Necropolis to Pale Necropolis" (party and siege lines now carry the coordinates); "(under way)" and "omen" were not translated and the names of caravan guards, relief soldiers and war hosts were not extracted (non-literal `T.tr` arguments, now `T.n` constants); "day -67" on a war (a preview artefact of the clock, the snapshot now clamps at zero).
- **Seen weak:** a caravan is people on foot: no cart, no animals, no road; a war host is nine raiders standing in a field; the town in the burning scene is four plank boxes I placed by command (the preview world is flat grass; no structure of the mod stands where the realm's settlements are, because the synthetic world's coordinates are not those of real worldgen); the World tab shows "Nothing stirs" when the director is quiet; with 70 days and the seed used, steel was short on 40 to 76 percent of the days for five factions in the primed run (the 365-day sims pass the food invariant, nothing asserts steel), which is why wars in this world are slow to field.
- **Not captured:** the border announce on the action bar and the contested notice (hideGui in the scene), a siege with a visible host before a real town of the mod, and any scene on a real worldgen seed.

## 15. Attacks on settlements (`Assaults.java`, 22/12/2026, branch wt/raids)

### 15.1 The bug this replaces
`Clans.tick` treated every war post (the armour stands tagged `noctis_post`, dozens per town) as a raid trigger: at night, any post with a player within 36 blocks spawned three rival raiders and announced "X raids Y!". The per-post timer started at 0 (first arrival attacks at once), lasted 12000 ticks and was per post, not per town. "Rival" was any relation below -24, and the baselines between blocs are -35 to -70, so no war was needed; Gehena's fixed time is always night. Nothing followed from the fight. Reproduced by `AssaultTest.arrival`: 40 unprovoked raids in 40 visits before, 0 after. War posts now only garrison.

### 15.2 When an attack may happen
Only through `Diplomacy.campaign`, from an existing war. Causes shown to the player: war over land, broken treaty (within 20 days), old grudge, empty stores, crusade, sworn vengeance (Nemesis commander with a vow), a player's deeds (rung 5 with the attacker and esteem 50 with the defender). Gates: `townRaids`, at most `townRaidMaxActive` (2) at once, 10 days between any two ultimatums, none before day `townRaidGraceDays` (12), a town is left alone for `townRaidCooldownDays` (90), a player told of one is not dragged into another nearby for 6 days. `raidFrequency` scales the pauses and the chance. All timers are saved in `noctis:realm`.

### 15.3 Stages and choices
Ultimatum (`townRaidWarningDays`, 1.5) -> muster -> march (a real party that can be ambushed) -> investment -> assault. `/noctis siege` lists what a player knows; the clickable choices are defend, attack, warn, pay, sabotage. Outriders visit the town during the first two stages. Nobody who has not been told sees a fight start: a witness gets the notice and 2400 ticks first. With a witness within 128 blocks the assault is up to three waves against the town's guards; otherwise (or if the witnesses leave) strength and the seeded generator decide. A peace or a change of owner calls the host home.

### 15.4 Consequences (`Assaults.settle`, the same for every path)
Tiers crushed, held, pyrrhic, sacked, withdrawn. Sacked: burning, fallen or occupied by war goal; garrison, stores, morale, `Hold.losses` (less production and dearer shops, healing slowly), dead and named prisoners (freed by interacting with them at the raiders' home), occupier's banner. All tiers: war score, grief, hope and fear, chronicle, rumour, Nemesis commander (`Nemesis.raidEnd`), esteem and grudge for those who took part, a battle report and silver (delivered when the player is next online).

### 15.5 Block safety
`raidGriefing` is off by default. With it on, breaking and burning still pass `mobGriefing` and NeoForge's destroy events; banners and traps go only into air and can be cancelled by a claim mod through the place event. The same gate now covers the hearth raids (`RaidForces`).

### 15.6 Measured (headless, 365 days, 49 settlements, seeds 7, 11, 13)
| | Before | After |
|---|---|---|
| Sieges a year | 32 / 15 / 21 | 22 / 9 / 12 |
| Per town per year | 0.65 / 0.31 / 0.43 | 0.45 / 0.18 / 0.24 |
| Most on one town | 6 / 2 / 5 | 2 / 1 / 2 |
| First day | 12 / 12 / 11 | 12 / 12 / 12 |
| Towns that fell | 13 / 9 / 16 | 4 / 6 / 3 |
Outcomes after (crushed / held / pyrrhic / sacked / withdrawn): 5/2/3/4/8, 1/1/0/6/1, 1/1/1/3/6. The night raids of 15.1 are not in the "before" column: they were unbounded (one every visit).

### 15.7 Limits
The live fight is simple (waves, guards, one heart radius). Attacking side play is only marching with the host. Dead residents are a record and a slower town, not removed NPCs. No marker on the block map (the World tab of Clans lists sieges). The simulation cannot produce the player and vendetta causes. Not yet played by a person.

### 15.8 Captures (preview scene `raids`, flat world with stand-in houses)

![ultimatum-en](gallery/raids-ultimatum-en.png)
![assault-en](gallery/raids-assault-en.png)
![report-en](gallery/raids-report-en.png)
![report-pt](gallery/raids-report-pt.png)
![prisoners-en](gallery/raids-prisoners-en.png)
