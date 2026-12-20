# Plan: the Nemesis core and the Compact (Stage 2 build plan, 19/12/2026)

Status: **Phases 0, 1 and 2 built** (19/12/2026; Phase 2 as a slice, see its section). Phase 0: Web points, Elder standing, sun and helmets, Trial Writ, reach lint, Aldric text. Phase 1, as a slice: the Tessera of Vesper end to end (deviations in its section). Tests are `CompactTest` and `SeatTest`; `docs/TESTING.md` says what was observed in a client and what was not. Phases 2 to 7 are plan only. Read [LORE.md](LORE.md) (the story and the three paths) and [WORLD_MAP.md](WORLD_MAP.md) (where things live) first. The verifications in section 1 are from the code of this branch and are marked with file and line; they were read, not run.

## 0. The shape of the work

The game's spine becomes one loop: **the Nemesis chart is the road to the Elder's Seat; the Tessera is the prize; the three paths are three ways to use the chart.** Phase 0 fixes what is wrong today and can ship on its own. Phase 1 builds the loop for one Elder, so it is playable the day it is merged. Phases 2 to 4 finish the vampire pact end to end. Phases 5 and 6 open the Limiar and the hunter frontier. Phase 7 tunes the numbers.

Rules that apply to every phase (from `CLAUDE.md`): a new network field means producer, consumer, tests and `CLAUDE.md` change together and the registrar number is bumped; every phase updates `CHANGELOG.md`, the system page and `docs/TESTING.md`; all text is English in source with pt_br written at once; no save compatibility is needed (owner decision of 15/12/2026), so `Web.NODES`, data keys and old Elder rules may change freely.

## 1. The reviewer's claims, checked against the code

| # | Claim | Verdict | Evidence | Fix | Phase |
|---|---|---|---|---|---|
| 1 | The Blood Web shows 0 points when there are 4 | **True** | Server: `Web.java:431` `earned` = `START_POINTS + level + level / 2`, `START_POINTS = 4` (`:435`), `points(Player)` (`:437`). Client: `Web.Sync.points()` (`:745`) returns `level - (n - 1)` and `WebScreen.java:340` uses it. A level 1 character with the innate node has 4 on the server and 0 on the screen | `Sync.points()` returns `Web.earned(level) - (n - 1)`; `ProgressionTest` asserts `Sync(p).points() == Web.points(p)` at levels 1, 2, 10 and 50 | 0 |
| 2 | The first Trial needs a long crafting chain | **Partly true** | The altar route: `Rites.java:53` (blood vial, fang from a feral vampire at 45 percent, grave dust from a ghoul at 55 percent), four lit candles, a Pact Altar (`recipe/pact_altar.json`: two obsidian, amethyst, gold, Ichor), Ichor from a Blood Press (piston, redstone, glass, iron, Bloodstone) and a pulse, level 6 (`Rites.java:185`). More than twenty raw items from several sources. The shortcut: walking into the Trial's lair wakes the boss with no level check (`Dread.lair`, `Dread.spawn` `:180`), and nothing tells the player | the Echo's `_own` scene names the lair and the Journal pins it; a **Trial Writ** (one item given at the oath, `give:` effect) calls the pact's Trial at a Pact Altar without the three offerings | 0 |
| 3 | 31 percent of dialogue scripts cannot be opened | **True** | 104 of 332 scripts (31.3 percent), plus 3 more behind flags nobody sets. Only three callers open scripts: `Dialogue.java:433` and `:554` (residents), `Elders.java:67` (altars), `NemesisTalk.java:93` (kneeling Nemeses). Breakdown below | an opener per group, and a reach lint that fails the build when a script has none | 0 (lint), 1 and 3 and 4 and 5 (openers) |
| 4 | Killing an Elder raises your standing with its clan | **True** | `Dread.java:1345` adds 60 to `rep<kind>`. `Rites.java:56-58` lets any bound player call any of the three Elders; no check for the oath. Standing feeds `OathStanding.standing` (`:11`) for all lines of that pact, and `Dread.hunt` (`:291`) stops sending the Elder once standing is above -60 | remove the +60; a Field kill costs the pact's standing; a Seat kill follows the three paths; an Elder cannot be called against its own sworn heir | 0 |
| 5 | Any helmet cancels the sun | **True** | `Noctis.java:693` `p.getItemBySlot(EquipmentSlot.HEAD).isEmpty()` is the only head check (a carved pumpkin or a leather cap counts). `docs/PLAY.md` says "a helmet" works | only the four vampire sets' helmets, the Rite of the Shroud and `Alchemy.sunshield` stop the burn; any other helmet halves the damage but you still ignite | 0 |
| 6 | Missions give at most 20 percent of a level a day, and Nemesis and factions barely move progression | **True** | `Quests.java:63` `DAILY_CAP = .20`, applied at `:406`. A Nemesis pays like any mob, by max health: `Web.kill` (`:521`) gives `max(3, health / 2)` scaled by the dimension window, so a rank 6 body (30 times 8 = 240 health, `NemesisBody.HEALTH`) pays about 120 XP, against `BOSS_SHARE = .8` of a level for any boss (`Web.java:498`). The Nemesis kill itself adds nothing to the player | a Nemesis XP table by rank (Phase 3); Tesserae pay the boss share once per Elder; Court members pay rank XP | 3 |
| 7 | 175 open verifications | **True** | 175 unchecked `- [ ]` and 37 checked in `docs/TESTING.md` | each phase adds its own short list; Phase 7 triages the old ones by area and closes what the Preview client can show | 7 |
| 8 | The story contradicts itself (swear to an Elder, then kill them) | **True, and worse inside the text** | Oath: `Elders.java` (swearing). Challenge: `Rites.java:56-58`, `Dread.java:1345`. Inside the scripts: the Hall's Aldric says he keeps **3,008** burnings and found a **midwife** (`scenes_oath_hunter.py:24`), while `aldric_audience` says **439** sentences and **Alys Marrable, fifteen** | the Compact (LORE section 7); make the two Aldric texts agree (439 and Alys) | 0 (text), 1 (rule) |

**The 104 unreachable scripts** (`tools/dialogue_src`, compiled to `data/noctis/dialogue`):

| Group | Count | Why it cannot open | Opener to build |
|---|---|---|---|
| Boss scenes `*_pre`, `*_post`, `*_leave` (16, 19, 3) | 38 | triggers `boss_pre`, `boss_post`, `boss_leave` have no code; the `boss_*_slain` flags are set nowhere | a boss-anchored session (Phase 1 for Maren, then each boss) and `Dread.die` sets the flag |
| Quest offers with no character (`hunt_offer`, `relic_offer`, `supply_offer`, `rivalry_offer`, `succession`, `amends`, `funeral`, `defence_warning`, `topic_nemesis`, `audience_prince`, `chapter_oath`, `pack_moot`, `masquerade_witness`, `mercy_at_the_stake`, `hunt_report`) | 15 | no `char:` tag, never picked | `DialogueQuests` already starts some families; map the rest by `kind` |
| Chain scenes whose character is not a resident (cassian, edmund, seraphine, tomas, fenrik, maelis, ulfgar, hrodulf) | 17 | `Dialogue.RESIDENTS` (`:94`) has no row; the chain needs a scripted visitor | a "story visitor" (a Denizen spawned for the scene) |
| Masquerade scenes (`drunk_*`, `scribe_*`, `witness_*`) | 19 | no witness event | the Masquerade witness hook (needs `Veil.witnesses`) |
| Place scenes (`ferryman`, `double`, `mothkeeper`, `stag`) | 11 | trigger `enter_place` has no code | a REACH_PLACE hook on the Limiar's wraith sites (Phase 5) |
| Elder audiences (`aldric`, `bjarnulf`, `hrodulf`, `maren`) | 4 | `kind:elder`, no row in `RESIDENTS` | the Seat session (Phase 1 for Maren) |
| Gated by a flag no one sets (`chv_4b`, `chw_6b`, `ottoline_4c`) | 3 | `chv_edmund_letter`, `chw_maelis_letter`, `ottoline_collector_due` | set the flags where the letter or the collector arrives, or drop the gate |

## 2. Data contracts (shared by all phases)

**Compact record** (per player, in `QuestData` next to the decisions log, not in player NBT): `long tess` with 2 bits per line (0 none, 1 Slain, 2 Stolen, 3 Given), `int bonds` for the Befriend stages per line (3 bits each), `byte moles`. Server owns it; the client gets a read-only copy through a `CompactSync` payload (registrar number bump, `CLAUDE.md` updated).

**Items**: `tessera_<line>` x13 (Foundry), stack 1, kept on death like the other soulbound relics (check the clone path in `Noctis`), component `how` (1 to 3). A Tessera in the Corona is *placed*: the record is the truth, the item is consumed.

**Elder state** (world, in `NemesisData`): per faction `ElderRec { line, state ALIVE | DEAD | ROBBED | KIN | SPENT, by, day, hearth }`. An Elder is not a chart rank. The Prince stays the top of the chart.

**Mole fields on `Nemesis.Rec`**: `loyalty` 0 to 100, `suspicion` 0 to 100, `avenger` flag, `puppet` flag. All defaulted and clamped on load like the others.

**Markers**: awake Elders keep `noctis_lair_<kind>`; the others get `noctis_seat_<line>` (armor stand, same pattern as `Dread.lair`).

**Seat vs Field**: a boss spawned by `Dread.lair` at a Seat carries `noctisSeat = 1`; one spawned by `Dread.summon` (the rites), by `Dread.hunt` or by a raid carries none. Only a Seat boss grants a Tessera.

**Shade rule (multiplayer)**: Elder state is world level; the Compact record is per player. If the world's Elder is dead, spent or gone, the Seat conjures a **Shade** for a player who lacks that Tessera: same body, same fight or scene, no effect on the world. Tune in Phase 7.

## 3. Phases

### Phase 0: truth fixes (one to two days; ships alone) - BUILT

Built as designed with two small differences: the Writ is one rite that calls the Trial of the player's own pact (not three writ rites), and the regression tests live in the new `CompactTest` (called from `PactTest`) instead of `ProgressionTest`. The reach allowlist is `tools/dialogue_src/reach_pending.txt` (explicit scene ids; the list may only shrink).

**What the player gets:** the Blood Web shows the right points; killing an Elder no longer pays standing; the sun means something; the first Trial can be called without a crafting marathon; the build refuses a dialogue script nobody can open.

| Item | Files | Test | See it in the game |
|---|---|---|---|
| Web points | `Web.java` (`Sync.points`) | `ProgressionTest`: `Sync(p).points() == Web.points(p)` for levels 1, 2, 10, 50 | open `J` as a fresh vampire: 4 points |
| Elder standing | `Dread.java` (`:1345`), `Rites.java` (elder cases: refuse the Elder you swore to), `OathStanding.java` | `PactTest`: Field kill lowers standing; the sworn Elder cannot be called | kill Maren at an altar and read the pact standing in the Clans screen |
| Sun and helmets | `Noctis.java` (`:693`), `Alchemy.sunshield` (exists), `docs/PLAY.md` | `PactTest`: leather cap ignites, vampire hood does not | wear a leather cap at noon |
| Trial Writ | new item in `Foundry`, `Rites.java` (writ variant of the three Trials), `Elders.java` (`take` applies only `oath:` and `flag:` today; add `give:`), `oath_lib.py` effect `give:noctis:trial_writ*1` on the `sworn` node | `PactTest`: writ plus 4 candles calls the Trial, level 6 still required | swear an oath, use the writ at a Pact Altar |
| Reach lint | `tools/dialogue_check.py` (`--reach`, fails on a script with no opener) with an allowlist for the groups in section 1 until their phase | the check itself | run it; it lists the 104 |
| Aldric text | `scenes_oath_hunter.py`, `scenes_elder_aldric.py` | `dialogue_check.py` | read both scenes |

### Phase 1: the First Tessera (Vesper; small, playable alone) - BUILT AS A SLICE (19/12/2026)

**Built and played in the client (see `docs/TESTING.md`):** the record, the keepsake item, the Seat with receiving and siege modes, the Court and the ward, the audience with three bonds, the given and slain paths, the chart consequences, the Hall display, the commands, `SeatTest`.

**Where the build differs from the table below, and why:**
- The record is a pair of numbers in the player's own data (`noctis.tess`, `noctis.bonds`), not in `QuestData`. It travels with the death clone and needs no second store.
- Only `tessera_vesper` is registered as an item (not thirteen); the other twelve come with their phases. The tool is `tools/compact_items.py`, not `tessera.py`.
- The Hall display is particles drawn by the server for the player in the Hall (`Compact.hall`), not a client renderer. So there is **no `CompactSync` payload and the registrar stays at 8**. A renderer can replace it later without touching the record.
- Consequences are lighter than designed: Elder state (`NemesisData.elder`, saved and clamped), a chronicle line, `YOU_KILLED_KIN` memory and a 400 bounty on the Prince for a kill, a `FAVOUR` memory for a gift, esteem -30 and +25. **Not built:** the usurper `avenger`, the three-day refill delay, the grudge to rung 5, Concord, the NpcBrain rumour, `maren_post`.
- The manor wakes for a vampire of Blood Level 18 or more who does not hold the Tessera yet (a simplified Shade rule); everyone else reads a line saying why it is quiet. This changes Maren's lair for kind 1 only.
- The siege starts when the player is within 6 blocks (the lair wakes at 14, the screen holds at 8), or after thirty seconds. The Court bodies are marked as engaged so that none stops the fight to introduce itself.
- Added `/noctis seat summon [receiving|siege]` for operators (the plan named `tp`).
- The bond-2 offering is a Mirror Monolith taken from the inventory in the dialogue (`take:`), not a Relic-family quest.

**What the player gets:** a vampire at Blood Level 18 walks into Vesper Manor and meets Maren. If they have dismantled her house, or came as an enemy, it is the Siege: a Court of up to three Nemeses and an Elder who takes half damage while any of them stands. If they came as a friend, it is an audience with three bonds. Either way they leave with the **Tessera of Vesper**, the Hall's Vesper socket lights (cracked and red, or clear and steady), and Vesper's chart changes in two different ways. Betrayal says "your house has no one you own yet".

| Part | Files (new unless marked) | Notes |
|---|---|---|
| Compact record, items, command | `Compact.java`, `CompactSync` payload, `Foundry` (13 items), `tools/tessera.py` (textures and models), `lang`, `NemesisCommand` (`/noctis compact`) | Only Vesper's Tessera can be earned; the other twelve exist for data stability |
| Seat logic | `Seat.java` (Court selection from the chart, ward, Seat vs Field flag), edit `Dread.java` (`lair` branch, `die`) | Court = rank 5, then 4, then the Prince, up to three, by power, skipping hidden, wounded, captive, exiled, dead and turned; spawned with `NemesisBody.spawn`; `ward` is 0.5 damage while a Court body lives (the boss's incoming-damage hook, as `Sovereigns.tough` does for virtual health) |
| Receiving mode | `Seat.java`, `Dialogue.java` (a boss-anchored session like `Elders.open`), scripts `maren_audience`, `maren_pre`, `maren_post` extended in `scenes_elder_maren.py` | The Elder spawns receiving (no AI, invulnerable) when standing is 25 or more and the chart holds at most two `YOU_KILLED_KIN` memories for this player; the audience has an option to draw |
| Bonds | `Quests.java` effect `bond:vesper:<n>`, a Relic-family quest "The Frame" (deliver a Mirror Monolith from the Limiar to Maren's gallery), the `secret` choice as the third bond | Effects `tessera:vesper:given` and `tessera:vesper:slain` in `Fx.parse` |
| Consequences | `NemesisData` (`ElderRec`, `avenger`), `Nemesis.java` (succession hook: usurper gets `avenger`, a three-day refill delay), `Ladder` (grudge to the raid rung), `Peace` (Concord), `NpcBrain` rumour "the one who killed Maren" | Kill: Elder DEAD, Prince usurper with Avenger, bounty thirty days, grudge to rung 5. Given: Elder KIN, Concord, favour owed in twenty days |
| Hall | `HallClient` (a client renderer for the Corona sockets, from `CompactSync`), `OathVault.java` (the corona positions) | no new block; the renderer draws the tile in three styles |
| Docs and tests | `LORE.md` status line, `NEMESIS.md` section 10, `DIALOGUE.md` status, `TESTING.md` list, `CHANGELOG.md` | `CompactTest`, `SeatTest` (below) |

**Tests**
- `CompactTest`: encode and decode of the two-bit record; award is idempotent; a second path does not overwrite the first; `Elixir of Oblivion` keeps Tesserae; sync round trip.
- `SeatTest`: Court picked from a seeded chart (no hidden, wounded, captive, exiled, dead or turned body); the ward halves damage and ends with the last Court body; a Field boss never drops a Tessera; Seat boss death sets Elder DEAD and Prince usurper with Avenger; restart keeps it.
- `DialogueTest`: the three `maren_*` scripts open, the bond effects fire once.
- `tools/dialogue_check.py --reach` passes for Maren's groups; `i18n_check.py` passes (en and pt_br).

**Cheapest way to see it:** `/noctis compact grant vesper slain|given`, `/noctis seat vesper tp`, `/noctis nemesis spawn vesper 5` twice to build a Court, the Preview scene `compact` with zero and one lit sockets in the Hall.

### Phase 2: the Mole (Betray) - BUILT AS A SLICE (19/12/2026)

Built: `Mole.java` (loyalty, suspicion, patronage, supply, frame, orders, discovery, heist consequences), `Seat.heist/alarm/hunt/hunted`, `Gate.PUPPET`, Clans screen Mole panel and Elder line, Journal Compact tab, `maren_heist`, `/noctis nemesis turn`, `MoleTest`. Registrar 8 to 9. **Deviations from the plan below:** no `compact_reliquary` block (using the sleeping Elder opens `maren_heist`, a script with one confirm option, which keeps the heist inside the Elder's own room and needs no new block, model or texture); `Verb.FRAME` is not a verb of the talk system but a Clans-screen action (`Mole.frame`, 12 silver); no appease option for the hunt (seven nights, or kill her in the Field); no Field Elder raid column on counter-coup (an exposed Vesper Mole of rank 4+ starts a three-night hunt instead); the Elder's Orders exist only for Vesper (`Mole.cannotOrder` says so for the others); recruit caps were not touched. The Journal tab lists the four Tesserae of the player's pact, not all 13. **Weak:** the experience that lets a Mole climb comes from the existing daily chart simulation, so the climb is slow in real time (the capture scene sets the experience by hand, as the log says); the hunt spawns the Field Maren behind the player if no surface is found within five tries; the numbers in `Mole` (start 60, 3 to 11 percent) have not been tuned against a long simulation. The original plan, for reference:

**What the player gets:** they can turn a Vesper Nemesis, help it climb, frame its superiors, watch it become Prince, give it Orders, and rob Maren while she sleeps. Maren then hunts them at night.

| Part | Files |
|---|---|
| Loyalty, suspicion, patronage | `Nemesis.java` (`best`: +40 power for a turned Nemesis with loyalty 50 or more), `NemesisVerbs.java` (discovery chance 3 to 11 percent by rank, `DISCOVERED` becomes a function; recruit cap 1, 2 at level 20, 3 at level 35) |
| Frame | `NemesisVerbs.java` (`Verb.FRAME`: exile a superior, needs knowledge 3 and silver), `NemesisTalk.java` (judge options), `NemesisQuirks.java` |
| Orders | `NemesisNet.java` (payload fields, registrar bump), `NemesisClient.java` and `ClansScreen.java` (a Mole panel: loyalty bar and three Orders) |
| Heist | `compact_reliquary` block (`Foundry` block, model by tools), `Seat.java` (ninety-second alarm, the Elder wakes), `Dread.hunt` (new `robbed` trigger: the Elder visits every night until killed, appeased or seven nights pass) |
| Counter-coup | `Nemesis.java` and `Raids.java` (a Field Elder leads a raid column when a Mole is exposed) |

**Tests:** `NemesisTest` additions (patronage beats a stronger rival; loyalty falls with violence and rises with gifts; discovery follows the rank curve; Coup at rank 6 sets puppet and stops raids on the owner; exposure kills the Mole and raises grudge), `SeatTest` (the heist alarm, Robbed Elder hunts), `ElderTest` (Hall rules while a Verdict fight runs, Phase 4). **Simulation first:** `tools/nemesis_sim.py --spy` must show a Mole reaching the Prince seat in 20 to 45 days at 3 signature events a day, with a discovery rate that makes it a risk and not a coin flip.

**See it:** `/noctis nemesis turn vesper 4`, `/noctis nemesis sim 30`, `/noctis nemesis inspect`, Clans screen.

**End of phase:** a vampire can finish Vesper by any of the three paths.

### Phase 3: the Court, succession and the Ledger - ONLY A SLICE BUILT (19/12/2026)

Built: the abdication seven days after a gift, the heir (`Rec.heir`, +25 in contests, saved), Elder state 5, the Elder line and the Journal ledger (chronicle of the Seat with days), `SuccessionTest`, capture scene `succession`. **Not built:** the player's choice of heir (the chart chooses by claim; a Mole counts), Orphaned effects after a kill, the favour quest, the Avenger and the refill delay, the Nemesis XP table, the openers for the other Elders, the thirteen rows. The plan as written, for reference:

**What the player gets:** the Kill and Befriend paths gain their full tails; the Nemesis system pays; every awake Elder's boss scenes open; the Journal has a Compact tab.

- Kill and Befriend depth: Orphaned effects, abdication and the choice of heir (the unbuilt *Succession* quest family), the favour quest, Avenger bounty. Files: `QuestTemplates.java`, `DialogueQuests.java`, `Nemesis.java`.
- **Nemesis pays:** first kill of each named Nemesis pays `need(level) * [0, 1, 2, 4, 8, 15]` percent for ranks 1 to 6, with a daily cap of 40 percent of a level, repeat half; Tessera pays the boss share once per Elder. Files: `Web.java` (`kill`), `Quests.java`. Tune with `tools/quest_sim.py` and `tools/pacing_sim.py`.
- **Openers:** boss scenes for Hrodulf, Aldric and Bjarnulf (the same boss-anchored session), the chain visitors (17 scenes), the quest offers (15). Files: `Dialogue.java` (`RESIDENTS` and a story-visitor spawn), `DialogueQuests.java`, `Dread.java` (`die` sets `boss_<name>_slain`).
- **The Ledger:** a Journal tab "Compact" with 13 rows (Elder, how it ended, who succeeded). Files: `JournalScreen.java`, `Journals.java`, `QuestData.java`.

**Tests:** `NemesisTest` for the XP table; `QuestTest` for the Succession family; `DialogueTest` for each opener; `tools/dialogue_check.py --reach` allowlist shrinks to place and Masquerade scenes.

### Phase 4 progress (19/12/2026)

Part 1 is built: the three Seats as code-built pocket rooms opened by keys (no change to Gehena structure NBT, which another worktree owns; the physical door is the weak spot), the three Elder kits, the three paths for each, the heir choice, the crown mark, the Orphaned effects and the Maren hunt fix. Part 2 (the Verdict, the Corona completing, the Vault) is listed below and is described in `docs/TESTING.md` as it lands. Weak spots: prop shapes reuse existing Fx shapes with new palettes; the tile glyph icons for the new items are murky at 16 px.

### Phase 4 part 2 (19/12/2026): the Verdict and the Corona are built; the Vault is not

Built: the Verdict for the four vampire Elders with its three answers and their costs, the Hall's lifted rule, the permanent Orphaned state (Echo silent, lessons closed), the Corona ending (Tyrant, Hidden Hand, Concord), `VerdictTest`, capture scene `verdict`. **Built later the same day (branch wt/lore5):** the Vault and its three deeds, the Given path's passive and heirloom, the Gehena arrival scenes for the three pacts. **Not built:** Verdicts for the other pacts, physical doors for the Seats.

### Phase 4: the vampire pact complete

**What the player gets:** the three Gehena Seats, the three sleeping Elders, the Verdict, the Vault and the ending. A vampire can finish the story.

- Seat markers and scenes behind the kings (`tools/dungeons.py`, `tools/towns.py`, `tools/arena_finish.py`; run `check_dungeons.py`). The kings stay as Princes (`Sovereigns.summon`, existing).
- Three new Elder bodies with **their own mechanics, models and effects, not recolours**: Rada (rises through the floor; rot and roots of the cellar), Naamah (a spoken sentence: a telegraphed ring of glyphs, one glyph is the missing verb), Steinar (a lawsuit: debts as marks and chains, a horse that must not be found). Files: `Dread.java` (kinds 10 to 12), `PactModel`/rigs via `tools/`, sounds via `SoundSet`.
- The Verdict scripts `oath_<line>_verdict` for the four vampire Elders, the Hall's damage rule lifted for the scene (`Hall.hurt`, `Hall.fighting`), the Manifest becoming a boss, the Orphaned and heir states. Files: `Elders.java`, `Hall.java`, `oath_lib.py`.
- The Corona completes, the Vault opens, the three deeds (Reign, Release, Mend) and the tally epithet (Tyrant, Hidden Hand, Concord). Files: `OathVault.java`, `Hall.java`, `Compact.java`, scenes reused from `scenes_boss_seraph.py`.
- Gehena first-arrival scene as a homecoming (`Gehena.route`).

**Tests:** `CompactTest` full record; `SeatTest` for Gehena Seats; a GameTest that walks the whole vampire ladder with commands; `check_dungeons.py`; capture the three arenas.

### Phase 5: the Limiar becomes the werewolf homeland

**What the player gets:** wolves hunt in a borderland that has packs; their Seats and a Verdict; the Limiar's own people.

- Tags and spacing (WORLD_MAP rows 1 and 3), census, `LimiarGenTest`, `docs/LIMIAR.md` role change. Files: `data/noctis/tags/worldgen/biome/has_structure/*.json`, `tools/limiar_world.py`, `tools/limiar_census.py`, `tools/spacing.py`.
- Faction home realm and mission filter (row 7): `Denizens.java`, `QuestTemplates.java`, `DialogueQuests.java`.
- Dagan's body (Dread kind 13 or the next free) and Seat; lodges for Moonhowl and Thornhide: `NemesisData.F`, `Nemesis.SEATS`, `NemesisTraits`.
- The Limiar's place scenes (11): a REACH_PLACE hook.
- Wolf Verdicts and the StarHall Corona and Vault.

### Phase 5 status (19/12/2026): the five wolf Seats are built; the world around them is not

Built: Seat specs, wards, Court, lull, attacks, rigs, voices, eggs, Tesserae, heirlooms, passives, dialogue and Verdicts for Hrodulf, Oona, Dagan, Hesper and Bjarnulf; the wolf Corona; lair markers placed by `LodgeSeats (was LimiarSeats)` in the realms structures without editing them; `WolfSeatTest`. Deviations: Oona and Hesper are lodge Elders with no chart faction (the plan said `NemesisData.F`; the chart has no row for them, so their Court is local and Betray is a lull). Not built: the place scenes hook (REACH_PLACE), a wolf Vault room check in a client, faction home realm and mission filter (row 7), tags and spacing (done by the realms branch).

### Phase 6: the hunter frontier

Penitent Order in the Overworld (row 2), Quell's body and Seat, lodges for Gunwarden and Nightblade, Dorcas and Lamb Seats, the crusade currency, the hunter Verdicts and the cruciform Vault. Same files as Phase 5 with hunter data.

### Phase 6 status (19/12/2026): the four hunter Seats are built

Built: Aldric (kind 3), Dorcas (16), Quell (17) and Lamb (18) as Seats with wards (`HunterKit`), three new attacks, rigs, voices, eggs, Tesserae, heirlooms, passives, dialogue (audience, pre, heist, four Verdicts) and the hunter Corona; the lodge markers of the three hunter structures by `LodgeSeats` (verified in a natural world); `HunterSeatTest`. Done with it: the Limiar place scenes (`REACH_PLACE`), the Phase 5 rig and portrait fixes. Deviations: the Gunwardens and the Nightblades have no clan on the chart (lodge Elders with a lull, like Oona and Hesper), so the crusade currency and the "Penitent Order in the Overworld (row 2)" item were not needed for the Seats; the cruciform Vault was not built (the Vault is round for every pact). Not built: the Seats' own arena rooms (they fight where the structure stands), a Guide page per Elder, the post-fight scenes of Aldric and Bjarnulf.

### Phase 7: tune and close

`tools/nemesis_sim.py`, `quest_sim.py`, `pacing_sim.py` against the numbers below; the Seraph decision (open question 4); a Guide page "The Compact"; the `docs/TESTING.md` triage of the 175; rank-5 "Elder" rename to "Lord" in strings; the second player's Shade rule; the Seat's arena size.

## 4. Numbers to tune (first values)

| Name | First value | Where |
|---|---|---|
| Court size | 3 (rank 5, then 4, then Prince) | `Seat.java` |
| Ward | 0.5 damage while a Court body lives | `Seat.java` |
| Patronage | +40 power at loyalty 50 or more | `Nemesis.best` |
| Discovery per day | 3 percent plus 1 per rank above 3, to 11 | `NemesisVerbs` |
| Recruit cap | 1, 2 at level 20, 3 at level 35 | `NemesisVerbs`, `Config` |
| Heist alarm | 90 seconds | `Seat.java` |
| Robbed Elder hunt | 7 nights | `Dread.hunt` |
| Avenger bounty | 30 days | `Nemesis.java` |
| Orphaned delay | 3 days to refill the Prince | `Nemesis.fill` |
| Abdication | 7 days; the favour is due in 20 | `Nemesis.java`, `Quests` |
| Standing gate for an audience | 25 with the clan; at most 2 `YOU_KILLED_KIN` | `Seat.java` |
| Nemesis XP | `need(level) * [0, 1, 2, 4, 8, 15]` percent by rank, cap 40 percent a day | `Web.kill` |

## 5. Risks

- **Multiplayer:** the Shade rule is a proposal and is untested.
- **Seat arenas:** four Seats were built for a single boss; a Court of three needs room. `tools/arena_finish.py` and `check_dungeons.py` decide.
- **Chart load:** the Court brings up to three bodies into a boss fight; `NemesisBody.LIVE` and the tick budget (0.2 ms per tick) must be re-measured with `NemesisTest`.
- **Scope:** Phases 4 to 6 contain new boss kits (six in all). Each must be a unique mechanic, model and effect, per the project rule against recolours.
- **Lodges:** four new Nemesis-only factions change array sizes in `NemesisData`, `WorldBrain`, `Clans screen` and tests; do it in one commit with the sim run.

## 6. Documentation that must move with each phase

`docs/NEMESIS.md` (section 10, status), `docs/DIALOGUE.md` (section 10, status), `docs/DIALOGUE_FLAGS.md` (regenerated by `tools/dialogue_build.py`), `docs/LIMIAR.md` and `docs/GEHENA.md` (Phase 5), `docs/PLAY.md` (helmets, Trial Writ), `docs/TESTING.md` (lists), `CHANGELOG.md`, `CLAUDE.md` (network version and the Compact contract).

## 7. Owner questions

1. **Every Elder of your pact, with the sworn one last (4, 5 and 4 Tesserae), instead of all 13 or a subset?** Recommended: yes. It matches the Hall's arms and keeps the scene count sane.
2. **Keep the three Gehena kings as the Princes, in front of their sleeping Elders (Rada, Naamah, Steinar)?** Recommended: yes; all their scenes survive and the chart stays the road to the Seat.
3. **No fourth realm for the hunters now?** Recommended: no; give them the Overworld day side and the crusade.
4. **Move the Hollow Seraph to the Vault so every pact shares the same final, or keep it a vampire boss in Gehena?** Recommended: move it in Phase 7.
5. **May a sworn player kill the Elder they swore to (the Orphaned cost), or must they always spare them?** Recommended: allow it, with the permanent cost.
6. **Keep Gehenite as the shared Exalted material for now?** Recommended: yes; per-pact materials later.
