# The Compact: story and lore of Noctis (design, 19/12/2026)

Status: **design; Phases 0, 1 and 2 of the plan are built** (Phase 2: a turned Nemesis, the Mole, can be helped to Prince and opens the manor while Maren sleeps, so the Tessera can be Stolen; Maren then hunts the thief for seven nights; the +60 for killing an Elder is gone, the sun rule, the Trial Writ; and the first Tessera, Vesper, can be slain or given, with the Court, the ward and the Hall socket). Nothing else on this page is built unless it says *exists*. It sits on top of [NEMESIS.md](NEMESIS.md), [DIALOGUE.md](DIALOGUE.md) and [GEHENA.md](GEHENA.md) and does not replace them. Where it lives is in [WORLD_MAP.md](WORLD_MAP.md); how it is built is in [PLAN_NEMESIS_CORE.md](PLAN_NEMESIS_CORE.md). In-game text stays English in the source (`T.tr`), with pt_br written at the same time.

Owner's brief (19/12/2026, translated): the game revolves around the Nemesis system; the lore must be clear; the goal is to gather a piece from each Elder, by killing, betraying or befriending them, to open the Hall; Gehena is for the vampires and the Limiar for the werewolves.

## 1. Premise

**Thirteen Elders once sealed the night's three curses inside the Hall of Oaths and each kept one Tessera of the seal; the seal is cracking, and you, the newest heir of the Compact, must carry the Tesserae of your pact to the Hall, taking each one by blade, by treason or by friendship, and decide what the Compact becomes.**

## 2. Words used on these pages

| Word | Meaning | Status |
|---|---|---|
| **First** | The founder of a pact, dead and bound at the Threshold. Lysenne (vampire), Skoll (wolf), Morrow (hunter) | exists as the three Sovereigns (`Sovereigns.java`) |
| **Elder** | One of the thirteen witnesses of the Compact; the patriarch of one bloodline; keeper of its Tessera | exists as 13 Hall conversations (`Elders.java`) and 4 bosses (`Dread.java` kinds 1, 2, 3, 9) |
| **Prince** | Rank 6 of a clan's Nemesis chart (Prince, Ancestor, Grand Master): the Elder's hand in the world, and the top Nemesis | exists (`NemesisTraits.RANKS`); the Gehena kings are the Princes of Thorns, Pale and Cinder |
| **Court** | The living Nemeses of rank 4 and 5 (and the Prince) who stand with the Elder at the Seat | new, built from the chart |
| **Seat** | The Elder's lair, the one place a Tessera can be taken. Twelve lair structures exist | exists as `noctis_lair` markers; four have a boss |
| **Field** | Anywhere else. An Elder called by a rite or hunting you at night is in the Field and never carries the Tessera | exists as `Rites` elder_1..3 and `Dread.hunt`; the rule is new |
| **Tessera** | A tile of Hall glass in the Elder's hue; the Elder's piece of the seal | new item, 13 kinds |
| **Corona** | The broken ring of light above the Hall's crossing; one socket per arm | exists as the broken corona in `OathVault.java`; sockets are new |
| **Vault** | The room under the crossing that the full Corona opens | new |
| **Mole** | A turned Nemesis (`NemesisVerbs.TURN`, exists) that climbs the chart for you | the climb is new |

## 3. History in six beats

Each beat is already implied by something in the game; the right column says what.

| Beat | Story | Already in the game |
|---|---|---|
| **1. The Unbound Night** | Before the Compact the three curses (the blood, the moon, the zeal that answers them) ran wild. Gehena was the Cradle, where the first Blood Moon fell and the first houses grew in its red light. | Gehena, its houses and kings; the Blood Moon rite |
| **2. The Firsts** | Three began the curses: Lysenne the Red Abbess fed through a plague year and did not stop; Skoll the Winter King waits to eat a sun that never finishes setting; Morrow the Last Dawn is a morning without a concept of enough. They would not swear, so the Compact bound them where the worlds meet. | The Sovereigns on the Limiar dais; their scenes `lysenne_*`, `skoll_*`, `morrow_*` |
| **3. The Compact** | Thirteen who had suffered the curses and kept their minds met in a place between worlds and built the Hall. Each pressed a Tessera of their own blood-glass into the Corona and swore to keep the night's law: a rule for hunger, a rule for the moon, a rule for zeal. They called the arrangement the Pacts. | The Hall of Oaths, its thirteen altars, the thirteen Elder scripts (`oath_*`) |
| **4. The Exiles** | Two refused the terms and were cast out: Vharn, who would not give up his fire, and Nyx, who would not stop gathering those the Compact left to fall. They keep the road to the Cradle. The Pilgrim Key is attuned by Vharn's Cinder Heart and Nyx's Void Eye because they were the first keepers of the Gate. | Vharn (Nether, level 40), Nyx (End, level 50), the Crimson Gate (`Gate.java`) |
| **5. The Quiet Years** | The mortal world was told to forget. The Masquerade was kept by the Mother Houses of each pact: House Vesper for the vampires, Frostfang for the wolves, the Dawn Order for the hunters. They found newcomers, taught them the Quiet Rule, the Law of the Hunt, the Silver Rule. The Compact's steward, the Hollow Seraph, kept the office of the fourteenth seat in Gehena until its master did not come back. | The pact chains `chv_*`, `chw_*`, `chh_*`; the Seraph scenes (`seraph_throne_lit`, `_empty`, `_shut`) |
| **6. The Cracking** | The Elders are old and breaking in their own ways, and the Corona has cracked. Each Tessera is dimming. The Hall calls heirs: whoever binds a pact is sent there at once. | Binding a pact sends you to the Hall; the corona is already drawn broken |

**What the worlds are.** The **Hall** is the Compact's house, a pocket outside all worlds. The **Overworld** is the mortal day, the Masquerade, and the Mother Houses. **Gehena** is the vampires' homeland. The **Limiar** is the borderland of mirrors and moon where the werewolves keep watch over the Firsts. The **Nether** and **End** are the Exiles' realms. Hunters have no cursed land; their country is the day side of the Overworld. [WORLD_MAP.md](WORLD_MAP.md) has the detail.

## 4. The Hall, the Tessera and what opens

**What the Hall is in the story.** The house of the Compact, and its lock. Every bound character is sent there to choose a bloodline, and the choosing is an **oath that makes you the Elder's heir**. The lock is that only an heir can lift a Tessera out of its Elder's keeping; a stranger who kills an Elder finds only a dead body.

**What the pieces are.** Thirteen Tesserae, one per Elder, each a glass tile in the bloodline's hue (see `Bloodline.LINES[].hue`). A Tessera remembers how it was taken: *Slain*, *Stolen* or *Given*. The Hall remembers too: the socket for that arm lights in a different way (cracked and red, veiled and dark, clear and steady), so the way a Tessera was won can be read at a glance.

**Whether every Elder is required.** Every Elder **of your own pact**, not all thirteen. Your Hall has one arm per bloodline of your pact, so the Corona has four sockets for vampires, five for werewolves and four for hunters, and the Hall opens when they are all lit. Reasons: a character is bound to one pact, so the other pacts' Elders are not theirs to judge (they remain Nemesis targets and give no Tessera); thirteen would mean 39 scenes in one run, three times the content for no extra story; and four or five chapters is the length of a good arc. The sworn Elder's Tessera is always **the last** (section 7).

**What opens.** The Vault: the room of the fourteenth seat, the one the Seraph served. It holds the ending (section 9).

**Why not give the pieces for free at the oath?** Because the point is the road. The oath is the key to the lock; the road is what you do with it.

## 5. The clans: three layers, thirteen Elders

A clan has three layers above the common raiders, and the old design already had all of them without saying so:

1. **The First** (dead, on the Limiar dais; one per pact). Level 28 gate to Stage III. No change.
2. **The Elder** (living, ancient, behind a Seat). Keeper of the Tessera.
3. **The Prince** and the **Court** (the Nemesis chart: rank 6, and ranks 4 and 5). The people who run the clan in the world, and who stand between you and the Seat.

The Nemesis chart is therefore the **road to the Elder**. The Elder is not a seat of the chart; the Prince is, and is the top Nemesis. Paths act on the chart; the Tessera lives above it.

| Elder | Line (pact) | Clan with a chart | Kind | Seat (structure that exists) | What they want, from their own scene | Their secret |
|---|---|---|---|---|---|---|
| Countess Maren | Vesper (V) | Vesper | awake, boss exists | `vesper_manor` (lair kind 1) | One of her blood strong enough to stop fearing her; they will probably kill her; she would like to have chosen well | A girl of nine asked if feeding hurt her, not the horse |
| Baba Rada | Strigoi (V) | Pale Dynasty | held by a regent | `pale_necropolis` (Prince Vael) | A house of the living kept safe, unseen, rent paid in killing what comes for them | The last of her blood who breathes leaves a heel of bread on the cellar step |
| Mother Naamah | Lilin (V) | Court of Thorns | held by a regent | `thorn_court` (Prince Ilyra) | The verb of one sentence she has written for nine centuries, addressed to the sun | A woman walked into noon laughing and called one word back; that was the verb |
| Steinar Unpaid | Draugr (V) | Cinder Pact | held by a regent | `cinder_palace` (Prince Sareth) | Men of his Host who never let a thing go, and never find the grey horse | The horse was a gift, called a debt, so that nobody came to forgive him |
| Hrodulf | Frost (W) | Frostfang | awake, boss exists | `frost_longhouse` (lair kind 2) | One wolf who can be insulted on a Monday and still have all his cousins on the Friday (he started three wars, each just) | The cairn he could lift in one hand was Liv's, four months old |
| Oona Who Answers | Moonhowl (W) | none (needs a lodge) | wanderer | `moonhowl_circle` | Someone living to tell her she is wrong | Her wife is far back under all the others she has taken in |
| Dagan the Lean | Bloodmaw (W) | Ashen Pack | awake, boss missing | `ashen_warren` (new Seat marker) | Wolves in every country, and the thing that ate his children found alive | The door was unbroken; they let it in; it was somebody he knows |
| Hesper Rootbound | Thornhide (W) | none (needs a lodge) | wanderer | `thornhide_grove` | Something planted wherever people were killed | She grew hemlock along the stream the garrison drank from, and was not sorry |
| Jarl Bjarnulf | Bjorn (W) | Bjornheim Hold | awake, boss exists | `bjornheim_mead_hall` (lair kind 9) | Someone strong enough to come down the stairs before his son does | The change feels warm, and the first thing he feels is that he wants to go back |
| Grandmaster Aldric | Dawn (H) | Dawn Order | awake, boss exists | `dawn_chapel` (lair kind 3) | Knights who read the sentence twice | He found one innocent in 3,008 burnings; faith is what he picks up off the floor each day |
| Marshal Dorcas Reed | Gunwarden (H) | none (needs a lodge) | wanderer | `gunwarden_watchtower` | Hands that can wait; one shot, at the right thing | Wildflowers on the north watchtower sill, with claw marks under them |
| Magister Quell | Arcanum (H) | Penitent Order | awake, boss missing | `arcanum_observatory` | Students who notice the word that fits him; his own name | Whoever finds his hidden name can make him kneel; the final exam asks what they would do |
| Mister Lamb | Nightblade (H) | none (needs a lodge) | wanderer | `nightblade_hideout` | People who can pass the potatoes to a man and decide if the world is better with him in it | He caught himself whistling after the last one |

The wants and secrets are the real text of `tools/dialogue_src/scenes_oath_*.py` (the `wants` and `secret` nodes). They are the levers of the three paths (section 8): the **want** is what Befriending asks for, the **secret** is what Betrayal uses, and both are what the Elder says at the Verdict.

## 6. Where every existing piece goes

Nothing is deleted. Every piece gets a role in one story.

| Piece | Role in the Compact | Change |
|---|---|---|
| Hall of Oaths, 13 altars, Echoes (`Hall.java`, `Elders.java`, `OathVault.java`) | The Compact's house and lock; the Echo is "the portion this Hall is permitted to keep" (Maren's own words) | Add Corona sockets and the Vault; add two Echo scripts per Elder (coda, verdict) |
| Oath | The key: makes you heir. The sworn Elder is the Last | Rule and scene, no code change to swearing |
| Three Trials (Gorged One, Fenrath, Kael), level 6 to 8 | The Compact's failures: a vampire lost to hunger, a wolf lost to the moon, a hunter lost to zeal; what you become without the Compact. Proves you can hold your curse | none; add one line in the Elder's Echo that sends the player to the Trial lair |
| Four Elder bosses at level 18 (Maren, Hrodulf, Aldric, Bjarnulf) | Elders who are awake; their Seats are the lairs | Fight at the Seat gives the Tessera; the rite and the night hunt become Field fights (drops, no Tessera) |
| Three Sovereigns at level 28 (Lysenne, Skoll, Morrow) | The Firsts, bound Wardens of the Threshold; gate to Stage III | none |
| Vharn (Nether 40) and Nyx (End 50) | The Exiles, keepers of the Gate | none |
| Crimson Gate, Gehena at level 55 | The way to the Cradle | none |
| Three Gehena kings (Ilyra, Vael, Sareth, level 70) | The Princes of Thorns, Pale and Cinder, regents of the sleeping Elders Naamah, Rada, Steinar; their fall opens the Seat | Add the Seat scenes behind them (section 8) |
| Hollow Seraph (level 90) | Steward of the empty fourteenth seat | Stays in Gehena for now; moves to the Vault only if the owner wants (open question 4) |
| Prince Seraphine Black, Lucan, Cassian (vampire chain), Hrodulf, Sigrun, Ulfgar (wolf chain), Edric, Helena, Tomas (hunter chain) | Act I of each pact, in the Mother House. The chain is how the House takes you in | Make the 17 unreachable chain scenes reachable (PLAN, Phase 0) |
| Nemesis engine (ranks, traits, succession, verbs, Court) | The road to the Seat | Section 8 |
| Trophies, Elder Hearts, rites, `Dread.hunt` | Field economy | The hunt becomes the Robbed Elder's pursuit |
| Masquerade, Ladder, Peace | The Quiet Years' machinery | Peace gains a non-decaying Concord for the Befriended |

## 7. The oath contradiction, resolved as story

The old game let you swear to Maren and then call her out at an altar for hearts and drops, with a rule that gave you +60 standing for it (`Dread.java:1345`). That is a bug and also a hole in the story. The Compact fixes both:

- The oath is **heirship**. An Elder swears you in because she expects you to succeed her, one way or another. Maren says it herself: "they will probably kill me. I should like to have chosen them well." The Elders are old, afraid of what comes next and each wants a particular ending (section 5).
- Only an heir can lift the Tessera. So the sworn Elder is not a boss you may skip. She is the **Verdict**: the last scene of your arc, played in the Hall, after your other pieces are in the Corona.
- An Elder you did *not* swear to is a stranger's Elder. You may take their Tessera if your pact lists them, by the three paths. You are never their heir, so you are never their patricide.

**The Verdict** (`oath_<line>_verdict`, one per Elder, played at their altar): the Echo steps forward and the Hall's rule on damage is lifted for the scene.

| Choice | What happens | What it costs |
|---|---|---|
| **Kill** (patricide) | The Manifest becomes a boss in the Hall with that Elder's own kit. The Tessera is *Slain*. | Your oath is lost: you become *Orphaned* (the line's scholars refuse to teach you and its passive stays, but the Echo is silent forever). You keep the Elder's heirloom weapon. |
| **Betray** | You use the secret you were told in the `_own` scene (its two choices, `a` and `b`, already exist) to make the Elder give up the Tessera against their will. The Tessera is *Stolen*. | The Elder lives, ashamed, and hunts no one: the Echo cuts you out of the Hall's lessons for seven days and the line's Prince becomes your Nemesis for the rest of the game. |
| **Befriend** | You say what the Elder wanted. The Elder gives the Tessera and fades; the Echo becomes a portrait. The Tessera is *Given*. | The line has no living Elder after this. You are now the head of your own blood: a unique passive and the Elder's heirloom, and your own bloodline's Prince treats you as a patron. |

The Verdict is also where the three paths pay off personally: the Elder you killed, robbed or befriended earlier in the run is mentioned by name.

## 8. The three paths

Each path is played against **the same target**: the Elder at the Seat, reached through the clan's chart. Each leaves a different mark on the world and on the chart.

### 8.1 Kill: the Siege

**Idea.** The Elder is the last wall of a defence the chart has built, so how hard the fight is depends on what the Nemesis system has done to the clan.

- **The Court.** When you cross the Seat's threshold, the clan's living Nemeses of rank 5, then rank 4, then the Prince (up to three bodies, by power) are brought to the Seat as the Court. A Nemesis that is hiding, wounded, captive, exiled, dead or turned does not come (`state.seated()` and `turned`, exist).
- **The Ward.** While any Court body is alive the Elder takes half damage. Killing the Court is the fight; the Elder is the exam.
- **Before the day.** Anything the player has done to the chart helps: raids repelled wound leaders, executions leave vacancies, humiliation demotes, capture removes, a turned Nemesis refuses the summons. A player who has ignored the clan faces three bodies and a half-damage Elder; one who has dismantled it faces the Elder alone.
- **The fight.** The Elder uses the Dread kit that exists (Maren: thorns, drain, dive; Hrodulf: ice run, howl, leap; Aldric: consecration, volley, lances; Bjarnulf: axe hurl, leap, howl). The Tessera drops from the body only in the Seat.
- **Hunting a weak clan.** At rung 5 and above the clan's raids already come to you (exists); a player can answer by hitting the Court's homes first.

**Consequences, in the chart and the world.**

- The Elder is DEAD in the chronicle. The clan is **Orphaned**: it loses its blessing (its Nemeses stop getting the first trait at promotion), and the Prince's seat is not refilled for three days.
- Every living rank 3 or higher gets `YOU_KILLED_KIN` and fear 10 (exists in `Nemesis.playerWon`). The strongest of the survivors takes the Prince seat as a **usurper with the trait Avenger** (new: hits you harder, posts a bounty for thirty days).
- Grudge goes to the raid rung (exists in `Ladder`). Rumours spread: *"the one who killed Maren"* (exists in `NpcBrain`).
- **What you can tell afterwards:** "I broke the Court, I killed the Elder at her own table, and her house has been at my throat since."

### 8.2 Betray: the Mole

**Idea.** Turn someone inside the clan and let them climb. The Elder is robbed by their own house.

- **Recruit.** Use the existing TURN verb on a Nemesis of the clan (rank 3 or higher, `NemesisVerbs.cannotTurn`, exists). The cap on moles is one, two at level 20, three at level 35 (this was already planned).
- **Climb.** A Mole gets *Patronage*: while loyalty is 50 or more it counts +40 power when a seat is filled, so it beats stronger rivals for the seat above it (new, one line in `Nemesis.best`). The player makes vacancies the usual ways, and by a new verb **Frame**: leave proof that makes a superior fall (exile). Each rank the Mole climbs is announced by a note under a stone (the note exists, `NemesisVerbs.daily`).
- **Loyalty and risk.** Loyalty 0 to 100: gifts, favours and silver raise it; time, open violence against the Mole's clan, and rank lower it. The daily discovery chance rises with rank from 3 percent to 11 percent (today a flat 8 percent, `DISCOVERED`). At loyalty under 20 the Mole sells you to the Elder. When a Mole is found out the clan hunts it and you.
- **The Coup.** When the Mole is Prince, the clan is a **Puppet** and you can give it **Orders** (these were already proposed: stand down, strike another clan, open the Seat). The clan stops raiding you.
- **The Heist.** With the Court standing down the Seat is open. The Tessera sits in a reliquary block (`compact_reliquary`, new) in the Elder's room; lifting it starts a 90-second alarm: the Elder wakes (the Dread boss spawns) and you must leave the Seat. The Tessera is *Stolen* the moment it is in your inventory.

**Consequences.**

- The Elder is the **Robbed Elder**: alive, the Tessera gone, and from then on the existing night hunt (`Dread.hunt`) sends the Elder after you every night in the Overworld and the Limiar until you kill, appease or outlast the Elder (seven nights) (a Field fight, no Tessera).
- The Mole is the Prince. If it is exposed or loyalty falls under 20, **the counter-coup**: the Mole is killed, the Elder leads the clan's raids in person (a Field Elder at the head of a raid column, new), grudge goes to the maximum.
- While the Puppet lives the chart is a *friendly* chart: ranks below the Mole answer the Mole, and a recruited Mole can make a second one out of its own captains.
- **What you can tell afterwards:** "I had her chamberlain, then her Prince. The night I took the Tessera they threw a feast for me."

### 8.3 Befriend: the Bonds

**Idea.** The Elder gives the piece freely, because you have been what they asked for.

Three bonds, in order:

1. **Audience.** A talk with the Elder at the Seat (the scene `<elder>_audience`, exists for four Elders and unreachable today). Needs standing 25 with the clan and at most two `YOU_KILLED_KIN` memories in its chart.
2. **The want.** One deed that answers the Elder's want, played through the existing quest families (Defence, Relic, Funeral, Hunt, Amends). Examples for the vampire Elders: Maren, a **Mirror Monolith** (a Limiar block) set in her gallery so she can see her own face (Relic); Rada, hold a descendant's house against a raid (Defence); Naamah, find the one word the noon woman called back, from a Ferryman scene on the Limiar (Relic); Steinar, find the grey horse and not tell him where it is (Relic, with a choice).
3. **The secret.** The `secret` node, and a choice: keep it (Tessera *Given*) or use it (it becomes a Betrayal, and a Mole is not required).

**Consequences.**

- The Elder stays alive and names you **Kin** (a standing flag; the clan's Nemeses at rank 4 and up carry `FAVOUR`).
- A permanent **Concord** with the clan (`Peace` truces exist; one that never decays is new); the clan defends you in its own territory.
- The Elder **abdicates in seven days** to a successor. The player is asked to choose between the two strongest rank 5 Nemeses (this is the unbuilt *Succession* quest family, `promised:succession`): the chosen one gets `FAVOUR` and becomes the next Prince.
- The clan asks **one favour** within twenty days (a Defence or Hunt quest). Refusing it sours the clan (grudge 20) but you keep the Tessera.
- **What you can tell afterwards:** "I brought her a mirror, she cried at what she saw, and I chose who sits her chair."

### 8.4 The paths side by side

| | Kill | Betray | Befriend |
|---|---|---|---|
| Core verb | Siege the Court, duel the Elder | Turn, Frame, climb, Heist | Audience, deed, secret |
| Nemesis systems used | Court from the chart, wounds, raids, executions, humiliation | Turn, daily word, loyalty, patronage in succession, Orders | Standing, favour, Succession quest, Peace |
| Tessera | *Slain* | *Stolen* | *Given* |
| Elder after | Dead | Alive, hunting you | Alive, abdicating |
| Prince seat after | Usurper with Avenger | Your Mole | Your chosen heir |
| Clan after | Orphaned, at war | Puppet, then a coup or a civil war | Concord, one favour owed |
| Cost to you | A long feud | A long lie | A promise kept |
| Hall socket | Cracked, red | Veiled, dark | Clear, steady |

A player who does all three in one run (kill one Elder, rob another, befriend the third) has three different clans afterwards and a Corona that shows it.

## 9. Order of play

Levels are the existing gates; nothing is retuned here.

| Step | Vampire | Werewolf | Hunter |
|---|---|---|---|
| Bind, enter the Hall | level 1 | level 1 | level 1 |
| Swear (heir) | level 2 | level 2 | level 2 |
| Act I in the Mother House | Vesper (`chv`) | Frostfang (`chw`) | Dawn (`chh`) |
| Trial (level 6 to 8) | Gorged One | Fenrath | Kael |
| First Tessera (level 18, Overworld) | Maren | Hrodulf, Bjarnulf | Aldric |
| Stage III (level 28, Limiar dais) | Sovereigns | Sovereigns | Sovereigns |
| The Exiles (levels 40, 50) | Vharn, Nyx | Vharn, Nyx | Vharn, Nyx |
| Home world (level 55 or more) | Gehena: Rada, Naamah, Steinar (kings at level 70) | Limiar: Oona, Dagan, Hesper | Overworld day side: Dorcas, Quell, Lamb |
| The Verdict (your Elder, last) | Hall | Hall | Hall |
| The Vault | Hall | Hall | Hall |

Werewolves and hunters need their home-world Elders at levels that do not wait for Gehena: see [WORLD_MAP.md](WORLD_MAP.md), section 6, for the proposed gates (Limiar Seats open at level 28 after the Sovereigns; hunter Seats at level 40).

## 10. Endings

Behind the Vault door is the Seat of the fourteenth: the throne of the Compact's judge. Three deeds, and the tally of how the Tesserae were won (kills, thefts, gifts) colours each.

| Deed | Meaning | Existing text to reuse |
|---|---|---|
| **Reign** | Sit in the Seat and become the Compact's judge. The Elders become your Court. | `seraph_throne_lit` |
| **Release** | Leave the Seat empty. The pact's curses are no longer bound; the next night is lawless. | `seraph_throne_empty` |
| **Mend** | Shut the Vault and re-seal the Corona with the Tesserae inside. The Elders sleep. | `seraph_throne_shut` |

The tally gives the epithet (Tyrant if you mostly killed, Hidden Hand if you mostly robbed, Concord if you mostly befriended) and the world's reaction: the chart of every clan of your pact shows the result, and the Chronicle (the Nemesis chronicle, exists) records each Elder's end under your name. Details and the reward list are in the build plan, Phase 7.

## 11. Retired and renamed

- **Retired:** the +60 reputation for killing an Elder (`Dread.java:1345`); the rule that any of the three Elder rites hands over drops as a final victory; the idea that a Sovereign or an Elder is a "level gate" with no story.
- **Renamed (strings only):** the rank-5 title "Elder" in the vampire chart and in `Denizens.RANK` collides with the word for the thirteen. Suggested: "Lord" in the chart, keep "Elder" for the thirteen. The Elder bosses keep their names.
- **Not retired but moved in meaning:** the Sovereigns (the Firsts, bound Wardens) and the Gehena kings (Princes).

## 12. Decisions made here and what is the owner's

Decided, with reasons above: all Elders of your own pact (not thirteen); the sworn Elder last and as the Verdict; Elders sit above the chart, with the Prince as its top; Field versus Seat; Elders hold Tesserae, kings hold the doors; the Seraph's ending reused as the Vault's three deeds.

The questions that are the owner's are at the end of the Stage 1 report and in [PLAN_NEMESIS_CORE.md](PLAN_NEMESIS_CORE.md), section 7.

## 13. Canon-proposed lore of the structures (phases 4 to 6, 20/12/2026)

Status: **canon-proposed, not owner-approved.** The structure passes of phases 3 to 6 (`tools/lore_phase5.py`, `tools/lore_phase6*.py`, `tools/cathedral_tales.py`, `tools/den_tales.py`, the `rich_<id>.py` profiles) wrote notices and books in the voice of the people who live in each building. Sections 1 to 12 stayed the master; these additions are the names, rules and places that the notices introduced and that this page did not yet carry. Each row says what it is, where it is read, and what it depends on, so that the owner can accept, rename or cut it. Everything here is in-game text, English in the source with Brazilian Portuguese written beside it.

**Rule of the sleeping Elders (new, resolves a contradiction).** The three Gehena Elders (Naamah, Rada, Steinar) are asleep and held by their regents (section 5). The people of their houses are forbidden to say "asleep" aloud, so their notices speak of the Elder in the present tense ("Mother Naamah writes in her sleep", "Ask the Regent what Steinar is owed"). A person who describes talking to the Elder does so about the time before the sleep ("the year before he slept"). Awake Elders (Maren, Hrodulf, Aldric, Bjarnulf) are spoken of as present; the wanderers (Oona, Dagan, Hesper, Dorcas, Lamb) are spoken of as away.

| Name or thing | Where it is read | What it is | Depends on |
|---|---|---|---|
| **Quartermaster Gunnar Ash** | `ember_bastion` (The Host's Ledger) | The Cinder Host's quartermaster; he writes the lines of the grey horse. | Steinar's secret (the horse was a gift called a debt) |
| **Sergeant Tove** | `ember_bastion` (A Sergeant's Note) | Keeps the empty stall for the grey horse; spoke with Steinar before the sleep. | Rule of the sleeping Elders |
| **Skald Ingrun** | `frost_longhouse`, `werewolf_den` | Hrodulf's skald; sings the three wars and never the cairn. | Hrodulf's secret (Liv's cairn) |
| **Marit the Eldest** | `frost_longhouse`, `winter_moot`, `werewolf_den` | The eldest of the pack; guest-right and the moot. | Frostfang / Hrodulf's want |
| **Steward Ilse Marrow** | `ivory_keep` (The Rent Roll) | Keeps the roll of forty households under the keep. | Rada's want (a house of the living, rent paid in killing what comes for them) |
| **Keeper Ulla** | `winter_lodge` (The Lodge Rule) | Keeper of a wanderers' lodge; warms first, asks one thing. | Section 5: wanderers (Oona, Hesper, Dorcas, Lamb) need a lodge |
| **Sister Maud** | `lantern_hospice` (The Hospice Chart) | A nurse of the Dawn Order's hospice; counts the ones who walk out. | Aldric: faith picked up off the floor |
| **Brother Tobias** | `vigil_chapel` (The Vigil Book) | Keeper of the knights' vigil. | The nine candles (below) |
| **Scout Brenna** | `bloodmaw_camp` (A Scout's Tally) | Bloodmaw scout; "afraid is a kind of alive". | Dagan the Lean and the Ashen Pack |
| **Penitent Edrin** | `sunken_cathedral` (The Tide Book, The Dry Vestry) | A Penitent: a member of the Penitent Order that Magister Quell leads. | Quell (Arcanum); the sunk nave is their penance |
| **Warden Isak** | `seraph_gate` (The Register of Passage, On Keeping) | A warden at the Gehena gate; the Vharn Citadel's warden is Warden Eskil (the two were one name before phase 6). | The Hollow Seraph kept the road (beat 5) |
| **Cardinal Orsini, Brother Lysander, Sexton Bram** | `blood_cathedral` | The Vesper cathedral's three voices: the rite, the Book of Cups, the rim. | Maren's want; the willing rite |
| **Chamberlain Isolde, Gardener Wend** | `thorn_court` | The Court of Thorns' ledger and garden. | Prince Ilyra; Naamah's sentence |
| **Captain Reeve, Chaplain Odo, Quartermaster Hale** | `dawn_bastion` | The bastion's watch, doubt and roll. | Dawn Order |
| **Captain Rurik** | `cinder_palace` (Orders of the Host) | Captain of the Host under Sareth. | Cinder Pact |
| **Prior Ambrose, Brother Quill** | `penitent_monastery` | The Prior's Rule; a student's diary. | Magister Quell; his hidden name |
| **The Lodge Rule** | `winter_lodge` | Warmed before asked; asked one thing ("what are you running from"); the answer is kept and never repeated. | Keeper Ulla; the three wanderer lodges |
| **The rules of the moot** | `winter_moot`, `werewolf_den` | Held on the dark of the moon; each pack speaks once, in the order it arrived; what is agreed is carved on the post, what is not is carried home. | Marit; Hrodulf's "insult on Monday, cousins on Friday" |
| **Hospice cot 4** | `lantern_hospice` | A boy of nine whose fever broke on the third night; the hospice keeps a lantern for each who recovered. | Maren's secret is a girl of nine (a different child); the repetition is deliberate |
| **The vigil's nine candles** | `vigil_chapel`, `dawn_bastion` | Nine candles: one for the one innocent Aldric found among 3,008, and eight for the nights the Order did not read twice. At the bastion nine knights keep the vigil, one candle each. | Aldric's secret ("3,008"); rewritten in phase 6 (it said "nine we got wrong", which contradicted 3,008 and one) |
| **A Scout's Tally (Bloodmaw)** | `bloodmaw_camp` | The pack counts villages as empty or afraid; the scout counts afraid as alive and was never told to count it. | Dagan's want (wolves in every country) |
| **The Red Abbey** | `blood_citadel` (Nether) | The house of forty women Lysenne ran in the plague year; her letter ("I have not come back to the hall, and the house is still open") was left with the keepers. After the Compact bound her at the Threshold, the keepers took the tithe road out of the mortal world and the Exile who holds the road, Vharn, let them stand in the Nether. | Beats 2 and 4; Lysenne's scenes; Vharn. **To confirm with the owner.** |
| **Saint Vesper the Unlit** | `black_cathedral`, `blood_cathedral` | The saint of House Vesper's public church: a niche with no body in it ("Empty. By design."), named for the evening hour the first Vesper kept her lamp unlit. The church prays to the empty niche. | House Vesper (beat 5); the Quiet Rule is the vampire chain's own name (`chv_*`) and the rule the church teaches |
| **The Quiet Rule** | the vampire chain `chv_*`; `black_cathedral`, `vesper_manor` | Already canon: the code House Vesper teaches newcomers (beat 5). The structures only quote it. | Existing |
| **The Taken** | `werewolf_den` (the hoard) | Hunters whose gear the pack keeps with a plaque and gives back to their kin on request. | every pact is at -70 with the hunters (guide, factions) |

**Pt-br names used in the notices:** Hoste (Host), Ancião (Elder), Penitentes (Penitents), Intendente (Quartermaster), Camareira (Chamberlain), Grão-Mestre (Grandmaster), Regente (Regent), Portão (Gate), Marechal (Marshal). A notice may not mix the two languages on screen.

**Contradictions found and fixed in phase 6:** (1) Sergeant Tove spoke with Steinar as if awake; (2) "Ask Steinar what he is owed" and "Grey hoof-prints? Tell Steinar" now name the Regent; (3) the Frost Longhouse said Hrodulf was out hunting, but he is the awake boss of that hall: now "Hrodulf hears insults on Mondays"; (4) the vigil's nine candles against Aldric's 3,008; (5) "Warden Isak" wrote for two sites in two worlds (the Nether citadel's is now Warden Eskil); (6) a Portuguese line that said "Nobody saw it" with no English; (7) Mother Naamah "writes" while the Elders sleep: "writes in her sleep". Open questions for the owner: the Red Abbey's history; whether the Penitent Order is the Arcanum's school or a sect of it; whether the Elders of Gehena may be spoken of as awake at all.

## 14. Story depth round (22/12/2026, branch wt/story2)

Status legend: **implemented** (in the tree and covered by a tool or a GameTest), **observed** (seen in a capture or a run), **inferred** (reasoned from the code, not seen), **to test** (needs a person).

### 14.1 Audit: what the campaign was before this round

Measured with `tools/dialogue_check.py --registry` and a scene-reachability fixpoint (`tools/dialogue_check.py`, `tools/story_check.py --audit`).

| Finding | Number before | Cause | Fixed by |
|---|---|---|---|
| Scenes that could never be opened | 85 (17 pact-chain guests, 18 Masquerade street scenes, legacy family scenes, boss scenes mis-flagged) | Their speakers are not residents of any town, and nothing but `Dialogue.nextScene` opened scenes | `Story` driver delivers a `kind:chain` or `kind:masq` scene whose `char:` is not a resident (36 scenes), plus `wired:story` scenes; 15 legacy scenes stay in `reach_pending.txt` |
| Flags set and never read (choices without consequences) | 343 | Choices wrote a flag and nothing consumed it | About 100 are now read by the Chronicle table (`CHRON`), the rest by the reckonings, the trials and the testimonies |
| Acts | none, only a Hall visit then a long Nemesis chase | No spine between the Hall and the Vault | Six acts (14.2) |
| Gehena and Limiar side stories | 3 arrival scenes, 4 Limiar haunts | | `w_trial_limiar`, `w_trial_gehena`, `cradle_1`, `ferryman_4`, `ferryman_5` |
| Finale | Vault deed plus epithet changed one line each | Epilogues did not read the choices | Five distinct epilogue scenes, a Chronicle written from the stored history |
| Investigations | none (every quest was fetch or kill) | | Register of Lamps (`reg_*`), the three-question deduction (`w_hallam_2`), the bell (`bell_*`), clue volumes in four structures |

Still thin after the round (candid): scene text is longer than the "short natural lines" target (about 800 dialogue-lint warnings, mostly sentence count above three); the Journal tab is still named "Compact"; the Limiar and Gehena chains have one to three steps each; roughly 240 flags are still never read by anything.

### 14.2 The spine: six acts and the shared secret

The secret the campaign turns on (original, nothing taken from another work): the Compact never bound the three curses. It lent the *remembering* of what the thirteen did to a mortal witness, **Isbet Corrow**, a ferry-keeper's widow of the Mere road chosen by lot, who kept the fourteenth chair and the lamp of thirteen panes. A child knocked at the mortal door one night; she rose to answer it, walked into the noon laughing and called back one word: **"Enough."** The Cracking is the remembering coming back to the thirteen. The Tesserae are the panes. The Limiar Ferryman is her husband, who went into the river before the lot was drawn.

| Act | Name | Where it opens | Throughline per pact |
|---|---|---|---|
| I | The Oath | Hall (`w_vow_*`), then your House, Pack or Order (`house_*`) | Vampire: **The Hunger Remembers**. Werewolf: **The Moon Keeps the Count**. Hunter: **The Rule Reads Twice**. Each starts with a Vow (remember, endure, forget or defer) |
| II | The House | Faction towns (`town`), first Tessera (`pane`, `w_pane_*`, `w_hallam_1`) | A first Tessera shows a pane with a name scratched on it |
| III | The Witness | Vesper Manor (`register`), Lantern Hospice (`hospice_night`), Dawn Bastion (`deserters`), Hall (`w_hallam_2..4`), witnesses at markets and chapels | Who the fourteenth was; the lampwright asks you to choose the name (true or false) |
| IV | The Three Realms | Overworld hospice, Limiar, Gehena (`w_trial_*`); Seraph Gate (`last_boat`), Penitent Monastery (`bell`), Reckonings (`turn_*`) | Three trials with "enough" or "excess" answers; two moral choices that cost either way; five faction Reckonings that move the realm |
| V | The Cradle | Gehena (`cradle_1`), Limiar fords (`ferryman_4`, `ferryman_5`) | The rent of the Cradle, and the last crossing |
| VI | The Fourteenth | Hall, when the Corona is whole (`w_testimony_a`/`b`, `w_end_*`) | The last testimony, the Vault, the ending |

### 14.3 Cast (named and with an arc)

| Name | Role | Arc |
|---|---|---|
| The Echo of the Hall | Voice of the Compact | Vows in Act I; lets you retake a Vow once |
| Hallam Wick, Lampwright | Hall, Acts II to VI | Glass-grinder of the ninth generation; teaches the panes; his three-question deduction decides whether you carry the true name or a thin copy |
| Isbet Corrow, the Fourteenth | Act VI (testimony) | Speaks only once the Corona is whole; her stance (reign, release, mend, teach) sets which epilogue can open |
| Calliope (Vesper host), Odile Pryce, Chancery Clerk | Vesper Manor | Calliope opens four ways in; Odile copies the Register of Lamps eleven times; you copy, take or burn it |
| Private Wilf Ashby | Dawn Bastion | Escort quest; the report decides whether four deserters hang |
| Mother Sabine | Penitent Monastery | Receives the escorted men or does not |
| Tansy, Page of the Thorn Court | Gehena | Trial, then the Cradle's rent |
| Sister Cecily | Lantern Hospice | The defence of the hospice, and the lanterns |
| Brother Gideon, Brother Osric (bursar), Brother Cuthbert (guest-master), novice Piers | Penitent Monastery | The bell that rings itself at the third hour (Piers signs the visitors' book as his late mother) |
| The unregistered ferryman | Seraph Gate | Two defining choices, then a token |
| Beatrix (Dawn), Ottoline, Sigrun Redmaw, Seraphine Black, Edmund Pike and the other chain guests | Reckonings and pact chains | Their scenes now reach the player through the Story driver |

### 14.4 Threads and quests (16 threads, 60 steps)

Types: investigation with clues in books (register, witness_road, hospice clue volumes), infiltration (register: four ways in, some by pact), escort (deserters), siege defence (hospice_night), trial of three realms (witness_road: hospice, Limiar, Gehena), moral choice with loss either way (last_boat), haunted-place mystery (bell), heist (register: take the Register; reg_3), faction storylines with consequences (turns), deduction (pane), side-chains (cradle, last_crossing).

| Thread (id) | Act | Steps | Branch points that persist |
|---|---|---|---|
| A Name in the Roll (`first_light`) | I | 3 | Vow: remember, endure, forget, deferred (flags `vow_*`) |
| The Quiet Rule, Law of the Hunt, Silver Rule (`house_vampire|wolf|hunter`) | I | 6 each | Chain endings read by the Chronicle and by Seraph |
| What the Town Saw (`town`) | II | 3 | Witness at a market, a chapel, a child |
| A Pane of Glass (`pane`) | II | 4 | True or false name (`w_name_true`, `w_name_false`) |
| The Register of Lamps (`register`) | III | 4 | Copy, take or burn; esteem with Vesper; Dawn and Vesper trust |
| The Three Flames (`witness_road`) | III | 5 | "enough" or "excess" per realm (`story_enough_1..3`) |
| A Lantern for Each (`hospice_night`) | III | 2 | Defence won or lost, lantern lit |
| Four Men, One Road (`deserters`) | III | 3 | Dawn and Penitents friends or enemies |
| The Last Boat (`last_boat`) | IV | 2 | Standing with the Order or conscience |
| The Bell That Rings Itself (`bell`) | IV | 3 | One of two quiet endings |
| Reckonings (`turns`) | IV | 5 | `realm:` shifts between factions |
| The Cradle's Rent (`cradle`) | V | 1 | Thorn Court and Pale regard |
| The Last Crossing (`last_crossing`) | V | 3 | `ferryman_kept` read by the finale |
| The Fourteenth Chair (`door`) | VI | 4 | Stance and ending |

### 14.5 Endings (five)

Offered by `Story` from the Vault deed (`vault_reign|release|mend`, set by `Hall`/`OathVault`) and the epithet derived from how the Tesserae were won (`story_epithet_tyrant|hidden|concord`, derived by `Story.sync` from the verdict ending).

| Ending | Needs | Epilogue scene |
|---|---|---|
| The Tyrant | reign + tyrant epithet | `w_end_tyrant` |
| The Hidden Hand | reign + hidden epithet | `w_end_hidden` |
| The Concord | reign + concord epithet | `w_end_concord` |
| The Unbound Night | release | `w_end_release` |
| The Long Sleep | mend | `w_end_mend` |

Each epilogue offers the **Chronicle of your reign** (effect `chronicle`): a written book told from stored history: Vow, House chain endings, each Elder's fate, the true or false name, the three trials, the Reckonings, the epithet. 100 lines in five sections (`CHRON`), up to 2 per page, hard cap 90 pages; deterministic for a given history.

### 14.6 Flags the story reads and writes

Source of truth: `tools/story_data.py` `CHRON` (what the Chronicle reads) and the `FLAGS` dicts in `tools/dialogue_src/scenes_story_spine.py` and `scenes_story_threads.py`. The generated registry is in [DIALOGUE_FLAGS.md](DIALOGUE_FLAGS.md). Engine-derived flags (`Story.sync`): `story_sworn`, `story_tess_1..3`, `story_major_slain|stolen|given`, `story_corona`, `story_epithet_*`, `story_enough_1..3`. Scene flags: `vow_*`, `w_name_*`, `w_stance_*`, `w_chronicle_read`, `reg_*`, `hos_*`, `des_*`, `lb_*`, `bell_*`, `cradle_*`, `ferryman_kept`, `turn_*`. Rule kept: every flag a story scene sets is read by another scene, a thread step or the Chronicle (`story_check.py`).

### 14.7 How the driver works

`Story.step` runs every 60 ticks from `SceneTalk.onPlayerTick`. It picks the eligible story scene for the player (a thread's current step, a `needs:` condition, a `where:` place), waits 2400 ticks after a scene ends (6000 if the player walked away), and opens it through `SceneTalk`. `where:` is `hall`, `town`, `site:<structure id>` or `realm:limiar|gehena|overworld`. Scenes keep the existing format: [DIALOGUE.md](DIALOGUE.md). The Journal shows every thread as a chapter in the Compact tab (`Story.chapters`, read cap 16 to 48, no wire change; the Ledger registrar stays at '19'). Data tools: `tools/story_data.py` to `tools/story_build.py` to `story.json` and `noctis.story.*` keys; check with `tools/story_check.py` (also run by `tools/check.py`).

## 15. Story third round (22/12/2026, branch wt/story3)

**The first night.** `Prologue` waits about a minute of night (or five minutes of day) for a mortal, then: bell tolls, a per-player storm, souls drifting inward, Wenna Sallow (lamp-warden, a wandering trader body) under a visual-only bolt, scene `pro_1` (she lends her brother's sword), the trial `prologue` (2 then 3 Unremembered), `pro_2` (the thirteen lords paid to forget; the keeping is breaking) and `pro_3` (the chalice, the fang, the medal, or none). The relic still has to be used, so the pact is taken by two deliberate acts.

**The guide.** `Guidance` picks one next step: the prologue, then the relic, then the first unfinished step of the earliest act (town witnesses and reckonings last). `story_data.WHERE` gives each step a place: `hall`, `realm:x`, `site:x`, `faction:x` or `any`, with `@n` for a Blood Level. A site is the nearest settlement the world knows, else the nearest structure, searched once from the overworld.

**The Drowned Names** (thread `last_crossing`): glass for the Ferryman, the vigil at the ford, which name comes back first, the toll (a memory, a refusal or a promise), her testimony, and whether he rests. **The Donor's Paper** (thread `cradle`): the existing choice, the forged signature (a deduction with a wrong answer), the collectors on the road, a golden apple for the donor, the Steward (burn, buy, or sign in her place) and what came of it. New: Varo, Steward of the Cradle.

**Echoes.** Every flag a choice sets is read by a scene, a thread, the Chronicle, the code or `tools/echo_data.py`; `story_check.py` fails otherwise.
