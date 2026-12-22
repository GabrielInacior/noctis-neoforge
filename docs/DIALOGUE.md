# Dialogue, quests and the Journal (design, 17/12/2026; status: D1 engine, D2 runtime and D3 screens built, D4 playable for seven of the twelve families, D5 and D6 not built; flags in `DIALOGUE_FLAGS.md`; see section 10)

Asked by the owner on 17/12/2026: a dialogue system that is **not the chat**, a quest **Journal screen**, and quests that are well made, scale with difficulty, rank and player level, run through explicit states, talk to the Nemesis system (for example one NPC causing a faction trouble), and include item deliveries, kill counts and elaborate missions in the mould of Vampire: The Masquerade, Bloodlines. Everything must hang on the procedural ecosystem (WorldBrain, NpcBrain, Nemesis, Peace, Raids, structures). Dialogue text is written in **English and Brazilian Portuguese first**; the other six languages fall back to English until later.

Nothing here is built. Build order is at the end and starts after Nemesis phase 1.

## 1. Principles

1. **The world writes the quests.** A quest is a *response to something the brain knows*: a Nemesis killing a faction's people, a vacant seat, a grudge rung, a raid in its omen phase, a rumour, a Masquerade breach, a settlement short of a good. Hand-written story chains exist too, but they are the exception.
2. **No chore without a consequence and a choice.** "Bring 10 X" is allowed only as a part of something that changes the world (the garrison you armed holds the next raid; the herbs you brought unlock a cure for a poisoned elder). Every generated quest has a stake, a deadline and at least one decision.
3. **Quests fail, expire and resolve without the player.** A target killed by someone else closes the quest with partial credit and a line of dialogue. No dead ends, no stuck quests.
4. **Text is rule-built, not a pile of scripts.** Few hand-authored scenes, many *lines assembled from tone tables* (faction, mood, topic, what the NPC knows). This keeps the translation load finite.
5. **Server owns the truth.** The client only sees what to draw. Every action is validated server side and idempotent (turning in twice cannot pay twice).

## 2. Quest model

```
QuestInstance (saved per player in the brain, not in player NBT)
  id UUID, template id, tier 1..5, giver NPC UUID | none, faction, settlement UUID
  state: OFFERED | ACTIVE | READY | COMPLETED | FAILED | EXPIRED | ABANDONED
  stage index, objectives[] {kind, params, progress, goal, optional}
  params: target Nemesis UUID, item id and count, structure id and pos, mob type and region, npc UUID, ...
  choices[] made (node id, option id), flags
  deadline (game time) | none, offered at, accepted at, resolved at
  reward plan {xp, esteem by faction, silver, items[], art|none, unlocks[]} (computed at offer, shown before accepting)
```

### State machine (every transition is a function with a test)

```
(generated) -> OFFERED --accept--> ACTIVE --objectives met--> READY --turn in--> COMPLETED
OFFERED --decline / 3 days--> EXPIRED
ACTIVE --deadline--> EXPIRED (faction reaction)     ACTIVE --abandon--> ABANDONED (esteem -2, cooldown)
ACTIVE --giver or target dies / settlement falls / brain resolves it--> RESOLVED_BY_WORLD (COMPLETED partial or FAILED, with a line)
ACTIVE --player dies--> stays ACTIVE (objectives that need survival fail, the rest keep)
```

Limits: five active quests, twelve offered at once per player, a quest log of fifty finished entries (oldest dropped), one daily XP cap per Blood Level band so quests are not a farm.

### Objective kinds (all hook an existing event, none polls the world)

| Kind | Completes when | Hook |
|---|---|---|
| KILL_MOB | n mobs of a type (or tag) die, optionally in a region or near a structure | `LivingDeathEvent` |
| KILL_NEMESIS | a given Nemesis dies (by the player, or by anyone, with partial credit) | Nemesis engine event |
| DELIVER_ITEM | n items handed to an NPC (consumed on the talk node) | dialogue effect |
| FETCH_ITEM | an item generated in a chest of a structure the quest named is picked up | structure loot hook |
| REACH_PLACE | the player enters a radius of a position, a structure or a settlement | server tick, throttled |
| TALK_TO | a dialogue node of a given NPC is reached | dialogue |
| ESCORT | an NPC walks from A to B alive | `NpcBrain` path goal |
| PROTECT | a settlement or NPC survives a raid wave | `Raids` resolution |
| SURVIVE | a time window passes (a night, a moon phase) in a place | clock |
| OBSERVE | the player sees a Nemesis or a place (raises Nemesis knowledge) | tick, line of sight |
| SABOTAGE | an item is used at a position (poison a well, burn a banner, plant a ward) | block interact |
| FEED / BREW / CRAFT | the player feeds on a given victim type, brews or crafts a given thing | existing hooks |
| CHOOSE | a decision is made in dialogue (the objective is the choice itself) | dialogue effect |

## 3. Quest families (generated from the brain)

Each family is a *generator*: it reads the ecosystem, picks parameters, builds a `QuestInstance` and a dialogue offer. A family has a tier range, a faction and pact filter and a cool-down.

| Family | Trigger in the world | Example | Resolution effects |
|---|---|---|---|
| **Hunt** | a Nemesis with a vendetta or many kills of a faction's people | "Corvin the Unburnt has taken eleven of ours. Bring us his hand." | Nemesis DEAD, vacancy, faction grudge and rumours |
| **Rivalry** | two Nemeses of one rank with a rival link | "Elda wants the seat. Make her duel go badly." (sabotage) or "Back her." (escort her challenger) | decides the off-screen duel |
| **Succession** | a vacant seat | "Whoever fills it rules the pack. Choose the candidate." | promotes the chosen Nemesis, raises its favour |
| **Defence** | a raid in its omen phase against a settlement | "Scouts saw riders at the old mill. Arm the east wall." (deliver items, then protect) | changes the garrison and the raid outcome |
| **Amends** | grudge rung 3 or above | "Bring tribute to the elder and say you are sorry." (a diplomacy chain through `Peace`) | grudge down, truce, rung back |
| **Bounty** | a bounty posted on a Nemesis by a faction, or on the player by one | "A bounty is open on a vampire who feeds on our children." | silver, esteem, trophy |
| **Supply** | a settlement low on a good (WorldBrain wealth and manpower) | "The infirmary has no silver. Bring twenty ingots before the moon wanes." | settlement power up, prices down |
| **Relic** | a structure with a named relic in its loot | "The seal of our chapel lies in the Sunken Catacombs." | an item and a lore page |
| **Masquerade** | a breach meter in a region | "A tourist saw you feed. Clean it up before the Prince hears." (cleanup chain, with a choice: silence or exposure) | meter down, or a hunter response |
| **Cull** | a dungeon or biome overrun by a creature type | "Forty ferals have the old quarry. Thin them." | zone danger down for a while |
| **Escort** | a caravan route between two settlements | "Walk the velvet caravan to Fang Hold." | trade stock, esteem |
| **Funeral / Oath** | a Nemesis or elder died | "Carry the ashes to the grove." (a quiet quest, a rite) | rumour, esteem, a unique trinket |

## 4. Difficulty, rank and level

- **Tier** is `clamp(1 + (BloodLevel - 1) / 12, 1, 5)` adjusted by the pact's stage (the oath's stage caps the tier) and by the player's standing with the giver's faction (a faction trusts you with tier n only at esteem `10*n - 20`).
- The generator picks **targets by tier**: tier 1 a rank 1 Nemesis or a pack of 6 to 10 common mobs, tier 3 a rank 3 Nemesis or a small raid party, tier 5 a rank 5 Nemesis or the defence of a settlement against a raid column. Counts, time limits and escort distances scale the same way.
- **Never trivial, never walled:** a quest is offered only if its target is within the player's reach (target power within `[0.6, 1.4]` of the player's power estimate from Blood Level, gear and mastery); the log shows the recommended level and a danger line ("deadly", "hard", "fair", "easy") computed by the same function.
- Rewards come from a table by tier and family (section 7); a quest that was dangerous pays more than the same quest done over the target's corpse.

## 5. Dialogue

### What the player sees (never the chat)

`DialogueScreen` opens when the player uses an NPC (replacing the plain trade GUI as the *first* screen; "Trade" becomes an option). It is full screen with a calm layout: the NPC's name, role and faction crest on the left with a rotating entity preview, the line in a clean text block with a short typewriter reveal (skippable with a click), two to four options on the right numbered 1 to 4 (keyboard and mouse), a thin bar for the NPC's mood (shown only with the right art or trait). One frame, no stacked boxes, in the Guide's style. Esc leaves; leaving mid-scene never loses state (a scene is a *position in a graph*, saved with the quest).

### What it is made of

A **script** is a small graph of nodes. A node has a *speaker line*, optional *options*, *conditions* for showing each option and *effects* when taken.

```
node: gate_greeting
  line: ruleset "greet" with topic "none"        (assembled from tone tables, section 5.3)
  options:
    "Ask about the town"        -> topic_town            [always]
    "Ask about Corvin"          -> topic_nemesis(Corvin) [knowledge >= 1 and a Nemesis of this faction exists]
    "I'm looking for work"      -> offer_quest           [esteem >= -20 and quests available]
    "About what happened..."    -> amends_start          [grudge rung >= 3]
    "Trade"                     -> open trade            [role is a trader]
    "Leave"                     -> end
```

Conditions are checked by one function against: pact, bloodline, Blood Level, stage, esteem with the faction, grudge rung, time of day and moon, items held, quest states, flags, what the NPC knows (its `NpcBrain` memory and rumours), Nemesis knowledge. Effects are: start, advance or fail a quest; give or take items; esteem and grudge deltas; set a flag; spread a rumour; teach an art (`Lessons`); open trade; start a rite.

### Rule-built lines (the part that keeps the volume sane)

For topics that repeat (greetings, town gossip, farewells, warnings, reactions to your deeds) the line is *assembled*: `tone(faction)` x `mood(NPC)` x `topic` x `fact`. A vampire house greets coldly and formally; a pack greets with blunt warmth and smell; an Order greets with a creed and a hand on the weapon. A fact slot inserts something real: "the north gate was breached three nights ago", "Marta the Unburnt was seen at the mill". Each tone table has at least four variants per slot so that two NPCs of one faction do not read the same. Hand-authored scenes are used for quest offers, turn-ins and the story chains.

### Choices and consequences (a first-class system, asked by the owner)

A choice is not a branch in a text file; it is a *recorded decision with a weight and a future*.

- **Weight.** Every option that is a decision carries a class: `minor` (flavour, recorded in the quest only), `major` (changes a faction, a Nemesis or a settlement), `defining` (changes who the player is; irreversible, shown with a plain "This cannot be undone" confirmation). Major and defining choices go into a world-level **decisions log** of the player (not only inside the quest), capped at 200, and are never dropped while their ripples are pending.
- **Immediate effects** are the ones listed above (esteem, grudge, items, flags, a Nemesis state). **Ripples** are *scheduled consequences*: `(when: game time or a world condition, what, who)`. Examples: a spared Nemesis comes back in about five days with either a favour or a knife (decided by the memory it kept: SPARED, HUMILIATED); a settlement you armed holds the next raid; a rival you silenced is replaced by someone worse within a week; a rumour of your cruelty reaches the next village and changes its greeting. A ripple fires once, survives a restart, and tells the player in the Journal and in one line when it lands.
- **Conscience axis (Humanity, in the Bloodlines spirit).** A single track from *Mercy* to *Ruthless* with five steps. It moves with decisions, not with kills. It changes how NPCs greet you, which options appear (the merciful are trusted by the weak, the ruthless are feared and obeyed), which quest families are offered, and one cost: a ruthless vampire feeds with less restraint (hunger rises faster at the last step) and a merciful hunter is refused by the zealots. It never locks the main road.
- **Gated options, shown and greyed.** Locked options stay visible with their requirement in a line ("[Dominate] you need the art", "[Knows the creed] read the Codex page", "[Feared] kill a rank 3 Nemesis of this house", "[Sworn to Dawn]", "[Blood Level 12]"), as Bloodlines does. The requirement is the system the player already plays (arts, mastery, bloodline, items, Nemesis knowledge, standing), never a dice roll.
- **Mutually exclusive threads.** Backing one candidate closes the offers of the other and tells the player why; the closed quest becomes FAILED with a line, not a silent removal.
- **The Journal keeps a Choices tab.** Each major and defining decision with the day it was made, what it caused so far and what is still pending.
- **Tests.** A decision is recorded exactly once; a ripple fires exactly once and survives save and reload; mutually exclusive quests close cleanly; a defining choice asks for confirmation and cannot be repeated through a second dialogue; the conscience axis moves only on decisions.

### Authoring format and translation

Sources live in `tools/dialogue_src/*.py` (data as Python structures, like `tools/guide_src`), compiled by `tools/dialogue_build.py` to `data/noctis/dialogue/*.json` plus `noctis.dlg.*` keys in the language files; `tools/dialogue_check.py` verifies that the graph has no dead ends or unreachable nodes, every option has a target, every key exists in **en_us and pt_br**, placeholders and section codes match, and no line exceeds a width. **Only en_us and pt_br are required for the `noctis.dlg.*` and `noctis.quest.*` keys**; the other six languages may omit them (the same rule as `noctis.guide.*`), and `tools/i18n_check.py` is changed to say so.

## 6. The Journal

`JournalScreen` (key `J`, also a seal in the Blood Web hub and the Codex), full screen, three columns of calm text:
- **Left:** tabs Active, Offered (rumours and offers you have heard), Done, Failed; a list with a tier mark, the faction crest and a deadline countdown.
- **Centre:** the selected quest: title, giver and place, the story paragraph (what is going on in the world), objectives with progress, a choices line ("you chose to spare her"), the reward plan, a danger line and a recommended level.
- **Right:** a map pin (region grid from the WorldBrain with the place and the target's last known position), the Nemesis dossier link if the quest names one, and Track and Abandon.
A minimal **tracker** at the top right of the HUD shows only the tracked quest's current objective in one line.

Network: `QuestSync` (full list on open and on change), `QuestAction` (accept, decline, track, abandon), `DialogueOpen` and `DialogueChoose` (server holds the scene; the client sends only the option index). Everything is server validated.

## 7. Rewards and the XP curve

- **XP of Blood Level**: quest XP is a share of the XP the same effort would earn by killing: `xp = base(tier) * family factor`, with a daily cap per band so a player cannot grind contracts instead of playing; the first completion of each template per week pays full, repeats half.
- **Esteem and grudge** with the faction concerned and a ripple to allies and rivals through the bloc matrix of the brain.
- **Silver**, **faction gear** (the item of the tier, not a copy of a drop), **trophies**, **art lessons** (a quest-gated way to learn an art from another faction, with the rank rule already in `Lessons`), **unlocks** (a settlement service, a gate, a Nemesis dossier page, a safe house).
- A quest that was a hard one and that the player did not skip adds *a story hook* for the next one (the next offer refers to this outcome), so the log reads as one life, not as a list.
- Numbers are tuned in an offline simulation (`tools/quest_sim.py`, like `nemesis_sim.py`) before they are written into code. Current constants: a contract pays a share of the XP of the level the player stands on (tier 1 5.2 percent, tier 2 6.0, tier 3 6.8, tier 4 3.2, tier 5 2.8), a daily cap of 20 percent of a level from contracts, repeats of one template in a week pay half. Result of the model: a player who only does contracts needs about 1.6 times as long as one who only kills (so contracts add to play, never replace it), two contracts a day give 10 to 14 percent of a level at tiers 1 to 3 and 6 to 7 percent at tiers 4 and 5. **The model assumes that a normal day of killing gives 9 to 20 percent of a level (`KILL_XP_PER_DAY`); that number is a guess and must be measured in game before the constants go into Java** (docs/TESTING.md).

## 8. Story chains (hand-authored, Bloodlines style)

A small number of long scenes with real choices and consequences. First candidates, one chain per pact, tied to the existing progression:
- **Oath and Trials** (levels 2 to 8): meeting your sire, the first Trial, the price of a name; choices set your first allies and enemies.
- **The Elders** (level 12 to 18): a seat on a council; two Elders want opposite things; the choice changes which Nemesis rises.
- **The Gate** (25 to 30): a pilgrimage to the Crimson Gate with three ways to the key (bargain, steal, earn).
- **Gehena** (30+): a quiet chain per region about its king, with a lie that the player can see through.
Each chain is a set of scripts plus a template; they use the same state machine and the same Journal.

## 9. Bugs to design out

An NPC giving a quest who dies, moves, is replaced or is in an unloaded chunk; a quest target in another dimension; two players on one server with the same quest; a quest that needs an item the player already consumed; a turn-in that happens during combat; a reward when the inventory is full (drops safely or holds in the Journal until claimed); a save mid-scene; a scene option whose condition changes while open (the server rechecks on choose); the brain's state changing the quest underneath (always resolved by the engine and told in a line). Each has a GameTest.

## 10. Build order

| Phase | Content | Needs |
|---|---|---|
| D1 Engine | `QuestData` per player, instances, objectives and their hooks, the state machine, caps, reward plan, persistence, `/noctis quest` commands, tests | none |
| D2 Dialogue | script graph engine, conditions and effects, rule-built lines, the build and check tools, 40 scripts and tone tables in en and pt_br | D1 |
| D3 Screens | `DialogueScreen`, `JournalScreen`, tracker, payloads | D1, D2 |
| D4 Generators | the twelve families on `WorldBrain`, `NpcBrain` and the Nemesis roster | Nemesis phase 1, D1 to D3 |
| D5 Story chains | the pact chains | D2, D3 |
| D6 Balance | `quest_sim.py`, tuning, a pass for frustration (no dead quest, no impossible target) | D4 |

Honest status (16/12/2026).

**D1, the engine: built, covered by `QuestTest` in the `pactos` GameTest, never seen in a client.** Code: `Quest` (instance and state machine), `QuestData` (`SavedData` `noctis:quests`), `QuestTemplates` (the twelve families and the `Context` record), `Quests` (rules, hooks, rewards, decisions, conscience), `QuestRipples`, `QuestCommand`. What the phases after it need to know:

- D2 calls `Quests.talk(player, npc, node)`, `Quests.deliver(player, npc)`, `Quests.turnIn(player, quest)` and `Quests.decide(player, questId, node, option, weight, fx)`. A quest with no giver turns itself in.
- `Fx.parse` reads `conscience`, `flag`, `unflag`, `esteem`, `grudge` and `ripple`. `quest.start:` and `quest.complete:` belong to the dialogue runtime (map them to `Quests.offer`/`accept`/`turnIn`). The screen must ask for confirmation when `Quests.needsConfirmation(weight)`.
- A minor decision outside a quest is not logged. The dialogue runtime remembers which options a player has taken (`Book.taken`) and applies the effects of a minor option once, through `Quests.applyOnce`.
- D4 builds a `QuestTemplates.Context` and calls `Quests.offer(player, template, giver, context.toParams())`. `Quests.reachable` is there for the 0.6 to 1.4 band; `tryOffer` does not apply it by itself. Quests that exclude each other share the param `exclusive`. The succession ripple reads the params `target` and `rival` and the flags `backed_elda`/`backed_a` and `backed_marta`/`backed_b`.
- Who reads the conscience (`Quests.conscience(player)`, -2 Mercy to +2 Ruthless): built, a vampire at +2 loses one more point of blood every 30 seconds; planned, dialogue conditions (D2), which families are offered (D4), and the zealots refusing a merciful hunter (the other cost named in section 5, not built).
- Open: an escorted NPC does not follow the player (needs an NpcBrain goal); nothing in the brain announces a replaced NPC, so `Quests.onNpcReplaced` has no caller; FETCH_ITEM counts any pickup of the item and BREW matches the item id only, not the potion; there is no Masquerade meter, so `witness_talks` is a rumour plus hunter grudge; SPARED and HUMILIATED memories are created by Nemesis phase 4, so `nemesis_returns` answers "nobody came back" until then; mastery is not part of the player's power (D6); rewards are not held in a Journal yet, a full inventory drops them at the feet; effective level for co-op is not built.

**D2, the runtime: built** (16/12/2026), covered by `DialogueTest` in the `pactos` GameTest and seen in a client. `DialogueScripts` loads the compiled scripts, `Dialogue` owns the sessions, picks the scene, evaluates conditions, applies effects and validates answers, `DialogueNet` holds the payloads. Characters are bound to residents by faction and role in `Dialogue.RESIDENTS` (first one spoken to, stored in `QuestData.cast`). Open: scenes with a trigger other than `talk` (boss, Nemesis, place), `trait:` conditions (always false), lore entries, characters that have no row in `RESIDENTS`, and recasting a character whose resident died.

**D3, the screens: built** (16/12/2026), seen in a client in en_us and pt_br at GUI scales 2 to 4; see `TESTING.md` for what was not clicked by hand. `DialogueScreen`, `JournalScreen` (key `N`), the pinned-quest tracker in `DialogueClient`, slot filling in `TextFill`.

**D4, the generators: a playable slice.** `DialogueQuests` offers cull, supply, hunt, bounty, relic, funeral and amends from a resident, and spawns the body of a hunted Nemesis and the relic when the player gets near. Not offered: escort (needs a following NPC), defence (needs a raid on demand), masquerade (needs witnesses), rivalry and succession (need seats and scripted sides). A scene that starts one of those sets `promised:<family>` and says so.

**The Elders of the Hall of Oaths** (17/12/2026) are conversations on the same runtime with an altar in place of a resident. `Elders` opens the session (`Session.elder`, `Session.altar`, one script), picks `oath_<line>_first`, `_return` (the flag `oath_<line>_refused` is set) or `_own` (sworn to that line), and holds it only while the player stands in the Hall within reach of that altar. The scripts are tagged `kind:oath` and built by `tools/dialogue_src/oath_lib.py`. The effect `oath:<line>` is the only way into `Hall.choose`, which checks the session again and leaves the rule itself to `Bloodline.swear`; it must sit on a defining option with a confirmation.

**D5 and D6: not built.** The offline tooling is `tools/dialogue_lib.py`, `tools/dialogue_build.py`, the scenes and tone tables in `tools/dialogue_src`, and `tools/quest_sim.py`.

**Update 19/12/2026 (Compact Phase 1).** `maren_audience` and `maren_pre` are now opened by code, from a boss-anchored session (`Seat.talk`, tagged `wired:seat`); 103 scenes remain unreachable and are listed in `tools/dialogue_src/reach_pending.txt` (`maren_post` is among them). New effects in `dialogue_lib.py`: `bond:<line>:<1-3>` (raises the bond and sets the flags `compact_<line>_bond1..3`), `tessera:<line>:<slain|stolen|given>` and `fight` (the Elder draws). New conditions: none; an option whose `take:` item the player does not carry is shown locked. Played in a client in English at GUI scale 3: the audience with its three bonds and the gift, and the opening scene of the siege. Not played: Portuguese in this scene, other GUI scales for the new nodes.

**Update 19/12/2026 (Compact Phase 2).** `maren_heist` (tags `wired:seat`) is opened by `Dread.mobInteract` when the Elder is asleep (`Seat.asleep`) instead of `maren_audience`. New effect `heist` (`Seat.take` runs `Seat.heist`). One confirm option; the other two leave. English and pt_br only, as for all dialogue.

## 11. The Nemesis line book (20/12/2026, branch wt/nemesis)

Nemesis speech is not written as scenes any more where the player does not choose; it is drawn from a book. `tools/nemesis_lines.py` (sources `nemesis_lines_house.py`, `_pack.py`, `_order.py`, `_flavor.py`) writes `data/noctis/nemesis/lines.json` (pact -> category -> keys) and `noctis.nem.<pact>.<category>.<n>` / `noctis.nem.f<faction>.flavor.<n>` into en_us and pt_br; 855 lines in each, `--check` validates quotas and placeholders. The tone is by pact: the Houses are courtly and patient, the Packs are blunt and physical, the Orders are procedural and certain; each of the nine factions has nine lines that name it. Brazilian Portuguese is written as its own text, not translated word for word ('Alcateia', 'Grao-Mestre', 'Ordem'). Placeholders: `%1$s` player, `%2$s` when, `%3$s` what the player held, `%4$s` the Nemesis home, `%5$s` a companion or the condemned, `%6$s` its weapon. The runtime is `NemesisLines` (choice, anti-repeat, tics and catchphrases, barks). The written scenes `nem_*` of `tools/dialogue_src` stay for the places where the player chooses (meet, taunt, beg, defect, captive).
- **Scenes (20/12/2026, commit 3):** `tools/nemesis_lines_scenes.py` adds five categories per pact (51 lines, 906 in all): `deal` (the betrayal pitch), `duel.accept`, `duel.decline`, `paid` (the thanks or the taking of a bribe) and `freed` (a hostage is let go). The scenes of `NemesisScenes` are real dialogue sessions (`NemesisTalk.begin`/`render`, the same Choose payload and the same confirmations), so a line is chosen from memory with the same anti-repeat; the answers on screen are English `T.tr` strings translated by `tools/nemesis_pt.py`.

## 12. Trials and echoes (22/12/2026, branch wt/story3)

- Effect `trial:<id>` (`Trials.java`, ids in `dialogue_lib.EFF`): a staged fight; winning sets `won_<id>`; a lost one stays pending and returns. Walking away from a scene (Esc) keeps it for later, but any answer that ends it marks it seen, so every answer of a required scene must move the thread on.
- Echoes (`tools/echo_data.py`, compiled into `story.json`): `flag: (owner, -1|0|1, en, pt)`. A resident of the owner may greet with the remark (one greeting in three); the sum, capped at 5, moves prices by 3 percent a step.
