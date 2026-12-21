# Balance and road map (0.3.2)

Blood XP needed per level is `40 + 20L + 1.4 L²` (progression pass, 16/12/2026; it was `25 + 9L + 0.55 L²`). Points: `4 + L + L/2`, 153 at level 100. Renown (kill count) opens nothing any more: **Blood Level** is the single gate, and every boss is tuned for the level that opens it.

| Level | Blood XP in total | Unlocks |
|---|---|---|
| 2 | 61 | **First Steps**: Altars give Seals; the Pilgrim Key can be used |
| 6 | 575 | **Trials**: Trial rites open (hp 420-480, recommended level 8) |
| 8 | 1,033 | **Stage II**: needs one Trial win |
| 18 | 6,232 | **Elders**: the three faction elders (hp 900-1050) |
| 28 | 18,331 | **Stage III**: the three Sovereigns of the Threshold, then Stage III |
| 40 | 45,900 | **Vharn**: Rite of Cinders in the Nether (hp 2100) |
| 50 | 83,035 | **Nyx**: Rite of the Void in the End (hp 2600) |
| 55 | 107,375 | **Gehena**: the Crimson Gate opens (key attuned by Vharn and Nyx) |
| 70 | 207,685 | **Kings**: the three royal houses of Gehena |
| 90 | 418,175 | **Seraph**: Rite of Ascension: the Hollow Seraph (hp 4200) |
| 100 | 562,610 | **Maximum** |

## Ores of the realms: drop tables (20/12/2026, branch wt/ores)

Vanilla ore tables, the same shape, one step richer; the full block table (hardness, tier, light, XP, glow) is in [ORES.md](ORES.md). Rolls below are measured from the real loot tables by `OreTest` (160 rolls each with a diamond pickaxe, Fortune 0 and Fortune III; the first drop is the one Fortune multiplies). Extras never drop under Silk Touch.

| Ore | Fortune 0 (first drop) | Fortune III | Extras seen in 160 rolls |
|---|---|---|---|
| Abyssal Coal | 2.4 coal | 5.3 | 25 saltpetre (nominal 12%) |
| Abyssal Copper | 4.1 raw copper (3 to 5) | 9.3 | none |
| Abyssal Iron | 1.6 raw iron | 3.5 | none |
| Abyssal Gold | 1.0 raw gold | 2.1 | 3.5 gold nuggets per block, always |
| Abyssal Redstone | 6.0 redstone | 7.6 | none |
| Abyssal Lapis | 8.6 lapis | 10.2 | none |
| Abyssal Diamond | 1.0 | 2.1 | 12 umbral quartz in 160 (10%) |
| Abyssal Emerald | 1.5 | 3.2 | none |
| Gloam Coal | 1.0 coal | 2.3 | 14 silver nuggets (10%) |
| Gloam Copper | 3.5 raw copper (2 to 5) | 7.9 | none |
| Spirit Iron | 1.0 raw iron | 2.2 | 21 moonsteel nuggets (12%) |
| Frostgold | 1.0 raw gold | 2.3 | 1.5 gold nuggets always; 30 silver nuggets (18%) |
| Moonlit Redstone | 5.1 redstone | 6.2 | 12 glowstone dust (10%) |
| Silverroot Lapis | 7.1 lapis | 8.4 | 18 amethyst shards (12%) |
| Silverroot Diamond | 1.0 | 2.3 | 29 spirit quartz (15%, one) |
| Cliff Emerald | 1.0 | 2.1 | 21 mirror silver (10%) |
| Gloam Bloodstone, Moonsteel, Sunstone | 1.0 (bloodstone, raw moonsteel, sunstone) | 2.2 to 2.3 | none |

Reading: the Gehena ores pay more per block (copper 4.1 against vanilla 3.5 average, lapis 8.6 against 6.5, gold gives nuggets as well) and are harder (5.0 against deepslate ore 4.5) and one tier up (gold, redstone, emerald need a diamond pickaxe); that offsets the vanilla-sized veins. The Limiar ores keep the vanilla yields of the main drop and pay in the realm's own materials (silver and moonsteel nuggets, spirit quartz, amethyst, mirror silver, glowstone). Experience: Gehena diamond and emerald 5 to 9, lapis 3 to 7, coal 1 to 4; Limiar diamond 3 to 7, emerald 4 to 8, lapis 2 to 5. **Unverified:** nobody has played these numbers. The two risks the first review flagged were tuned on 20/12/2026 (review pass): Gehena copper paid 4 to 7 raw per block (best case 28 with Fortune III against vanilla's 20) and is now 3 to 5 (best case 20, measured average 4.1 and 9.3 with Fortune III); Gloam copper was 3 to 6 and is now the vanilla 2 to 5; the spirit quartz bonus on Limiar diamond was 25 percent of one or two (67 in 160 rolls, 0.42 a diamond) and is now 15 percent of one (29 in 160 rolls). Why that is enough: copper is not a progression material anywhere in the gear ladder (it feeds lightning rods, spyglasses and decoration), and spirit quartz is the early Bloodmaw Initiate pieces (one each) and the spirit lamp (four for two lamps): at the nominal 15 percent Limiar diamond gives about 3 quartz a chunk (18 diamond blocks a chunk in the probe), against 41 a chunk from the dedicated Spirit Quartz Ore (654 blocks in 16 chunks in the probe), so the diamond bonus is a supplement and not the route. Still unverified in play: the feel of Gehena gold (nuggets always plus 2 to 5) as a gold faucet for the economy; every number above comes from loot tests and a generation probe, not from a session.

## The realm economy (20/12/2026)

Per tier per day, a settlement eats `CONS` (courts: food 2.2, blood 4.5, steel 0.7, silver 1.2; packs: food 3.0, steel 0.8, silver 0.8; Order: food 2.4, steel 1.3, silver 1.5) and makes `PROD[site kind] * BENT[bloc]` of each good, 45 percent of its food as subsistence; the faction keeps 18 percent of what is made. The Cinder Pact raises food by 1.22. Tuned with `tools/brain_sim.py` until no faction lacked food on more than 12 percent of 365 days over three seeds (it was 46); events about 1.8 a day; sieges 15 to 32 and falls 9 to 13 a year in the synthetic world. Full tables in [FACTION_AI](FACTION_AI.md) section 14.

**Ores and the economy (audit, 20/12/2026, wt/ores review pass).** `Economy.java` never reads an item: steel, silver, relics, food and blood are numbers per faction. Goods become items in two places only: `Parties.robbed` (a robbed caravan drops iron ingots for steel, silver ingots for silver, the faction's gem for relics) and `Peace.good` (the Order trades iron ingots). The realm ores feed those same items (raw iron smelts to the vanilla iron ingot; silver nuggets from gloam coal and frostgold make silver ingots; see the table in [ORES.md](ORES.md)), so the economy, its tuning and `tools/brain_sim.py` are unchanged by the ores: `python tools/brain_sim.py --report` was run on the review branch (365 days, seeds 7, 11 and 23, JDK 25): every invariant held and the numbers are those already in FACTION_AI section 14 (wars 13, 32, 12; sieges 32, 15, 16; falls 13, 9, 10; incidents 322, 411, 296; treaties 80, 122, 109; caravans home, lost, raided 2301/51/118, 2604/37/10, 3226/70/18; worst days short of food 9, 12 and 3 percent; `chronicle_hash` of the three runs unchanged), only the timing fields of `docs/data/brain_sim.json` moved. The sim has no steel or silver counter of its own (it reports food shortage only), so "steel and silver numbers before and after" are identical by construction: the economy code and its inputs did not change. No recipe or smithing path was added: there is no realm ingot, and one would need a new gear tier. The ores add a way for a player to reach the same items, no more.

## Where the XP comes from

Kill XP is half the victim's health (minimum 3) times the dimension window below. Eclipsed monsters pay x1.5 (it was x2). A boss pays 0.8 of the level being climbed, **only the first time a player fells it** (later kills pay 5 percent of that); it used to pay 1.5 x half its health every time. Mobs from spawners, summons, minions and boss adds pay 10 percent. More than 14 kills in a rolling minute pay half, beyond 28 only 5 percent. Contracts pay at most a third of the level being climbed.

Each dimension pays full while the player is inside its level window and fades to a quarter after it, so the road keeps leading outward:

| Dimension | Full pay until | Fades to 25% at | Multiplier |
|---|---|---|---|
| Overworld | 18 | 40 | x1 |
| Nether | 25 | 60 | x1.5 |
| End | 40 | 75 | x2 |
| Gehena | flat | | x0.4 |

## Monster strength

`Fiends.java` lists Overworld values (made for levels 1-30). Gehena multiplies them by depth: outer lands x8 health and x4 damage, far lands x12 and x5, deepest caves and catacombs x16 and x6. A Gehena kill counts for 40 percent, so it is worth about 40 to 110 XP: 55 to 60 kills per level at level 55 and about 50 at level 90.

## Bosses

Health above the game limit of 1024 is virtual: incoming damage shrinks by the same ratio (`Dread.hurtServer`, `Sovereigns.tough`). Damage multipliers rise with the level each boss is made for.

| Boss | Level | Health | Damage |
|---|---|---|---|
| Trials (Gorged One, Fenrath, Kael) | 8 | 420-480 | x0.9-0.95 |
| Elders (Maren, Hrodulf, Aldric, Bjarnulf) | 18 | 900-1100 | x1.0-1.15 |
| Sovereigns of the Threshold | 28 | 820-1060 | slam x2.2 (magic) |
| Vharn | 40 | 2100 | x1.4 |
| Nyx | 50 | 2600 | x1.55 |
| Kings of Gehena | 70 | 2800-3200 | slam x2.6 (magic) |
| Hollow Seraph | 90 | 4200 | x2.3 |

No single boss blow takes more than 40 percent of the target's maximum health (`Dread.HIT_CAP`, also used by the Sovereign slam). Boss attacks are magic damage and ignore armour, so armour tiers matter against the mobs of each dimension and health, healing and dodging decide the boss fights. The fairness table in [PROGRESSION.md](PROGRESSION.md) gives the modelled margin of each boss at its own level.

## Armour

Defense points (helmet, chestplate, leggings, boots) and toughness per tier:

| Tier | Points | Total | Toughness |
|---|---|---|---|
| Initiate | 2/6/5/2 | 15 | 0 |
| Adept | 3/8/6/3 | 20 | 2 |
| Ascendant | 4/9/7/4 | 24 | 3 |
| Exalted | 5/10/8/5 | 28 | 4.5 |
| Eternal | 5/12/9/6 | 32 | 6 |


## Blood Energy from gear (0.3.2, polish pass)

Energy (the pact's `power`) used to come only from feeding, kills, rites and the Blood Web. Gear now adds four slow sources, all in `GearEnergy.java`. The energy loop calls `GearEnergy.energyRegen(player)` (energy per second) and `GearEnergy.energyOnHit(player)` (energy per hit) and passes the result through `Noctis.gain`, so the Web, accessory and rune multipliers and the capacity still apply. Energy per kill and per strike taken is handled inside `GearEnergy` (`Trinkets.kill` calls it; a damage listener does the rest). Fractions are kept in the player's data. Players without a pact get nothing.

Whole-gear ceilings: trickle 30 energy per minute (0.5 per second), 3 per hit, 8 per kill (armour and runes), 4 per strike taken (at most once per half second, and only from an attacker). Night means no daylight outside; day means bright with open sky.

| Source | Where the numbers live | Size |
|---|---|---|
| Accessories | `Accessories.java`, stats `regen`, `nightRegen`, `dayRegen`, `hitEnergy`, `hurtEnergy`, `killEnergy` | 2 to 5 per minute at Blood Level 8 to 40, 6 to 9 in Gehena, 12 for the Seraph Feather; 0.25 to 1 per hit or strike; 2 to 3 per kill |
| Armour pieces | `GearEnergy.PIECE_PM`, own pact only | Initiate 0.3, Adept 0.6, Ascendant 1, Exalted 1.5, Eternal 2.2 per minute per piece |
| Armour full set | `GearEnergy.PROFILE` times `SET_K` by the lowest tier | table below; tier multipliers 0.5, 1, 1.6, 2.4, 3.4 |
| Runes | `GearEnergy.RUNE`, held weapon and armour, quality scaled (Cracked 0.5, Radiant 2) | per rune: Vitae 2/min and 1 per kill, Umbra 3/min, Fang 0.25 per hit, Aegis 0.4 when struck, Frenzy 1.5 per kill and so on; capped at 12/min, 1.2 per hit, 4 per kill, 1.5 per strike for all runes together |

Full-set bonus by bloodline, at Adept and at Eternal (a full set is four pieces of one bloodline, the bonus uses the lowest tier):

| Bloodline | Adept | Eternal |
|---|---|---|
| House Vesper | 0.5 per hit | 1.7 per hit |
| Strigoi Brood | 3/min, 3/min at night | 10.2/min, 10.2/min at night |
| Lilin Coven | 5/min | 17/min |
| Draugr Host | 0.8 when struck | 2.72 when struck |
| Frostfang | 0.3 per hit, 0.3 when struck | 1.02 per hit, 1.02 when struck |
| Moonhowl Pack | 6/min at night | 20.4/min at night |
| Bloodmaw Ravagers | 0.4 per hit, 1.5 per kill | 1.36 per hit, 5.1 per kill |
| Thornhide Circle | 5/min | 17/min |
| Bjornheim Hold | 2/min, 0.6 when struck | 6.8/min, 2.04 when struck |
| Dawn Order | 6/min by day | 20.4/min by day |
| Gunwardens | 0.4 per hit | 1.36 per hit |
| Arcanum | 5/min, 0.2 per hit | 17/min, 0.68 per hit |
| Nightblades | 0.5 per hit | 1.7 per hit |

Examples. A full Eternal Lilin set trickles 8.8 + 17 = 25.8 per minute, nearly the ceiling; a full Eternal Vesper set gives 1.7 energy per hit; an Eternal Bloodmaw set with a Frenzy rune returns about 8 energy per kill. These are meant to stretch a long fight, not replace feeding: even at the ceiling an art costing 30 energy takes about a minute of waiting.

Tooltips show the numbers on every accessory, rune, armour piece and socketed weapon (lines starting "Energy:", "Each piece:", "Full set:"), and the Accessories screen shows the total of the worn pieces under the grid. **To test:** the numbers in a real fight, how the lead's loop rounds the per-second trickle, and whether the 30 per minute ceiling feels right with all three sources at once.


## Callings and respec (20/12/2026, branch wt/rpg)

The six Callings (`Callings.java`, tiers at 5, 12 and 22 nodes of a spoke) are small rules, each about 5 to 20 percent in a stated situation, never a flat multiplier: the strongest is Night's Edge (+20% invisible, sneaking or in the dark) and First Blood (+20% on a foe at full health); Butcher (+10%) and Hunter's Eye (+10%) are conditional; Momentum is +30% at five kills in eight seconds. Oath Thorns returns 15% of the damage taken as thorns (never against thorns: no loops). The numbers are first estimates: they are not simulated against the bosses (the pacing model has no state effects), and a build with two spokes at tier 3 around level 40 may beat the margins of docs/PROGRESSION.md by 15 to 25 percent in the situations that wake them. To be tuned in play. Respec cooldown: 5 s to level 10, then 60 s + 6 s per level, 10 minutes at the cap.

## Blood Web economy (20/12/2026, branch wt/rpg): before and after

Source: `tools/web_audit.py` (real data from the GameTest dump) and `tools/pacing_sim.py` (reads `Web.POWER`).

| Constant | Where | Before | After | Why |
|---|---|---|---|---|
| Points earned | `Web.earned` | `4 + L + L/2` (154 at the cap) | `4 + 2 L + L/5` (6 at level 1, 224 at the cap) | The old web had 218 takeable nodes and 154 points: 71 percent of it, with 176 of 188 gated nodes at gate 1 (nothing but points decided). Now 224 points cover 218 nodes only near the cap |
| Stat value scale | `Web.POWER`, `Stat` constructor | none | 0.7 on every minor and notable value | 2.2 points a level times 0.7 is 1.54, the old 1.5: the total power at a level stays within 2 percent, only the order in which it is taken changes |
| Node gate | `Web.gateOf` | a table, 1 for most nodes | `max(1, floor(0.55 ring^2 + 0.5))`, notables +2 | A ring-9 node was takeable at level 1 as soon as the player had the points |
| Art seal gate | `Web.gateFor` | the art's level, seal at a fixed ring | the art's level, seal on the ring of its band | A level 60 form sat in the first ring |

Pacing model after the change (`tools/pacing_sim.py`, 6 kills a minute): the road to level 100 is unchanged at 28.7 hours; player health and damage at the boss levels move by under 3 percent (Hollow Seraph margin x1.0, elders x1.2 to x3.1, Vharn x1.0). **To test:** whether the 6 points at level 1 and the 0.7 values feel generous enough in the first hour, and whether the fogged web lets a new player find the first notable (level 6) without a guide.

<!-- RPGSIM:BEGIN (generated by tools/rpg_sim.py) -->
### Web power curve (generated by `tools/rpg_sim.py`)

A person who leans on two spokes spends every point of a Blood Level on the cheapest open node of those spokes (notables first), never past a gate or a prerequisite. The table is the multiplier the Web alone gives (gear, arts and potions come on top; see the pacing model). Offence is melee damage x attack speed x critical for the Bruiser, ranged damage x critical for the Archer and art power over cooldown for the Caster. Survival is maximum health and armour against a base of 20 health and 15 armour points. The old web had 1.5 points a level and no gates; the new one 2.2 points a level, node values x0.7 and gates by ring. Callings are the tiers of the spokes the build leans on (5, 12 and 22 nodes).

#### Bruiser (Might + Guard)

| Blood Level | Points old / new | Nodes open old / new | Offence old | Offence new | Pacing model | Survival old | Survival new | Callings new |
|---|---|---|---|---|---|---|---|---|
| 5 | 11 / 15 | 168 / 48 | x1.30 | x1.14 | x1.15 | x1.16 | x1.75 | Mig I, Gua I |
| 10 | 19 / 26 | 168 / 54 | x2.28 | x1.22 | x1.25 | x1.00 | x1.91 | Mig I, Gua I |
| 20 | 34 / 48 | 168 / 102 | x2.77 | x1.74 | x1.47 | x1.13 | x2.68 | Mig II, Gua II |
| 30 | 49 / 70 | 168 / 120 | x2.95 | x1.93 | x1.69 | x2.76 | x3.55 | Vit I, Mig II, Pre I, Arc I, Gua II, Sha I |
| 40 | 64 / 92 | 168 / 132 | x2.95 | x2.49 | x1.90 | x3.30 | x4.53 | Vit II, Mig III, Pre I, Arc I, Gua III, Sha I |
| 60 | 94 / 136 | 168 / 168 | x3.67 | x2.86 | x2.33 | x5.40 | x5.10 | Vit II, Mig III, Pre II, Arc II, Gua III, Sha II |
| 80 | 124 / 180 | 168 / 174 | x3.96 | x3.66 | x2.76 | x6.10 | x7.66 | Vit III, Mig III, Pre III, Arc III, Gua III, Sha III |
| 100 | 154 / 224 | 168 / 174 | x4.42 | x3.83 | x3.20 | x7.25 | x7.66 | Vit III, Mig III, Pre III, Arc III, Gua III, Sha III |

#### Archer (Precision + Shadow)

| Blood Level | Points old / new | Nodes open old / new | Offence old | Offence new | Pacing model | Survival old | Survival new | Callings new |
|---|---|---|---|---|---|---|---|---|
| 5 | 11 / 15 | 168 / 48 | x1.02 | x1.17 | x1.15 | x1.16 | x1.00 | Pre I, Sha I |
| 10 | 19 / 26 | 168 / 54 | x2.32 | x1.29 | x1.25 | x1.00 | x1.09 | Pre I, Sha I |
| 20 | 34 / 48 | 168 / 102 | x3.11 | x1.93 | x1.47 | x1.00 | x1.24 | Pre II, Sha II |
| 30 | 49 / 70 | 168 / 120 | x3.23 | x2.04 | x1.69 | x1.00 | x3.14 | Vit I, Mig I, Pre II, Arc I, Gua I, Sha II |
| 40 | 64 / 92 | 168 / 132 | x3.62 | x2.60 | x1.90 | x1.00 | x4.05 | Vit II, Mig I, Pre III, Arc I, Gua I, Sha III |
| 60 | 94 / 136 | 168 / 168 | x3.94 | x2.81 | x2.33 | x4.50 | x4.65 | Vit II, Mig II, Pre III, Arc II, Gua II, Sha III |
| 80 | 124 / 180 | 168 / 174 | x4.14 | x3.10 | x2.76 | x5.57 | x7.39 | Vit III, Mig III, Pre III, Arc III, Gua III, Sha III |
| 100 | 154 / 224 | 168 / 174 | x4.23 | x3.10 | x3.20 | x6.84 | x7.66 | Vit III, Mig III, Pre III, Arc III, Gua III, Sha III |

#### Caster (Arcana + Vitality)

| Blood Level | Points old / new | Nodes open old / new | Offence old | Offence new | Pacing model | Survival old | Survival new | Callings new |
|---|---|---|---|---|---|---|---|---|
| 5 | 11 / 15 | 168 / 48 | x1.00 | x1.25 | x1.15 | x1.89 | x1.27 | Vit I, Arc I |
| 10 | 19 / 26 | 168 / 54 | x1.00 | x1.34 | x1.25 | x3.17 | x1.58 | Vit I, Arc I |
| 20 | 34 / 48 | 168 / 102 | x1.00 | x2.01 | x1.47 | x3.90 | x2.70 | Vit II, Arc II |
| 30 | 49 / 70 | 168 / 120 | x1.28 | x2.11 | x1.69 | x3.90 | x5.30 | Vit II, Mig I, Pre I, Arc II, Gua I, Sha I |
| 40 | 64 / 92 | 168 / 132 | x2.63 | x2.46 | x1.90 | x3.90 | x6.40 | Vit III, Mig II, Pre II, Arc III, Gua I, Sha I |
| 60 | 94 / 136 | 168 / 168 | x3.44 | x2.57 | x2.33 | x5.79 | x7.04 | Vit III, Mig II, Pre II, Arc III, Gua II, Sha II |
| 80 | 124 / 180 | 168 / 174 | x3.44 | x2.57 | x2.76 | x9.30 | x7.66 | Vit III, Mig III, Pre III, Arc III, Gua III, Sha III |
| 100 | 154 / 224 | 168 / 174 | x3.44 | x2.57 | x3.20 | x9.45 | x7.66 | Vit III, Mig III, Pre III, Arc III, Gua III, Sha III |

Reading the table. **Pacing model** is the damage multiplier `tools/pacing_sim.py` assumes (1 + 0.04 x 35 percent of the points x the value scale), which the boss margins were set against. The old web gave a focused build far more than the model at levels 10 to 40 (x2.3 to x3.0 for the Bruiser, because deep notables were takeable at level 1 with enough points), so those margins were pessimistic in practice; the new web is close to the model at levels 5 and 10 and above it from 20, so the margins hold, and its offence at the cap is 10 to 25 percent under the old web (values x0.7 spread over 224 points) while its survival is slightly higher (the whole web is taken: x7.66 for every build). One thing to watch in play: at the cap every build owns the whole web, so the choice is made in the first 60 levels, not at the end (the Callings are what keeps two builds different late: they depend on what was taken first, but at 224 points all six reach tier III). The indices of the three builds are different measures and must not be compared with each other.

<!-- RPGSIM:END -->

## Progression pass (16/12/2026): before and after

Source of the numbers: [PROGRESSION.md](PROGRESSION.md), generated by `tools/pacing_sim.py` (6 kills a minute, best reachable dimension) and `tools/progression_audit.py`.

| Constant | Where | Before | After | Why |
|---|---|---|---|---|
| XP to climb a level | `Web.need` | `25 + 9L + 11L^2/20` (cap in about 12 h) | `40 + 20L + 7L^2/5` (cap in about 29 h at 6 kills a minute, 43 h at 4) | Level 8 took 7 minutes and level 18 took 37: far too fast for a cap of 100 |
| Boss XP | `Web.kill`, `BOSS_SHARE`, `REPEAT_SHARE` | 1.5 x health / 2 on every kill (a Trial paid 2.5 levels at level 8, again and again) | 0.8 of the level being climbed, first kill per player and boss only; 5 percent afterwards | Cheap re-summons and elder farms were a level machine |
| Eclipsed multiplier | `Web.kill` | x2 | x1.5 | Blood Moon trickle plus the Red Moon rite was the best grinder |
| Eclipse shard from eclipsed mobs | `Veil.death` | 40 percent | 10 percent | Shards gate the primordial core, the Ascension rite and the eternal trades |
| Cheap spawns | `Web.cheapSpawn` | full XP | 10 percent (spawner, trial spawner, summon, reinforcement, jockey, breeding, dispenser, boss adds) | Spawner and minion loops |
| Kill saturation | `Web.saturation`, `FARM_RATE`, `FARM_TAIL` | none | 14 kills a minute at full value, half to 28, then 5 percent | Grinders and AFK farms |
| Contract XP | `Denizens.contract` | `60 x rank` | `min(60 x rank, need/3)` | A rank-1 contract gave two levels at level 1 |
| Boss blow cap | `Dread.HIT_CAP` | none | 40 percent of the target's maximum health | A heavy hit took 65 to 78 percent of a player at the boss's own level |
| Dread damage multipliers | `Dread.DAMAGE` (Seraph, Maren, Hrodulf, Aldric, Vharn, Nyx, Bjarnulf) | 4.2, 1.7, 1.8, 1.6, 2.6, 3.1, 1.8 | 2.3, 1.1, 1.0, 1.15, 1.4, 1.55, 1.0 | The model gave a margin of 0.1 to 0.8 at the boss's own level; now 0.9 to 1.4. Trials unchanged (margin 1.4 to 1.6) |
| Sovereign slam | `Sovereigns` | `mobAttack` (armour cut it to 2.6 against 20+ armour points) x2.2 and x5 | magic damage (ignores armour, like the elders) x2.2 and x2.6, capped at 40 percent of health | Armour made the Sovereigns and kings a walkover in damage while the model said their health made them endless |
| Gehena king health | `Sovereigns.summon` | `2600 + 300 f` (2900 to 3500) | `2600 + 200 f` (2800 to 3200) | Fights lasted up to 80 s past a player's survival |
| Gear walls | `Exclusive.TIER_LEVEL`, `ARMORY_LEVEL` | none: Eternal gear from a Vesper Castle chest was usable at level 1 | Adept 6, Ascendant 18, Exalted 40, Eternal 70, Gehenite weapons 55, primordial weapons 70 | Chest and trade shortcuts could skip the whole ladder |
| Trade walls | `Denizens.wareLevel`, `WARE_LEVEL` | tiers by standing only | a ware waits for its wear level; Gehenite ingot 55, primordial core 70, Elder Heart 28 | Standing alone bought Eternal blades and primordial cores |
| Elder challenge offering | `Rites` | `minecraft:wither_rose` (needs the Wither) at Blood Level 18 | `noctis:bloodrose_petal` (farmed) | A Stage 3 rite asked for a post-Nether boss item |
| Red Moon rite | `Rites` | could be cast while the moon was up | refused while a Blood Moon is up | No stacking |
| Bjarnulf template | `Ores.templateOf` | exalted | ascendant | An Elder dropped the template of two tiers later |
| Stripped logs | `data/neoforge/data_maps/block/strippables.json` | no way to make them | axe strips the seven wood families | Seven items unobtainable |

### Expected times after the pass

Cumulative play time at 6 kills a minute: Blood Level 8 in 12 minutes, 18 in 1.2 hours, 28 in 3 hours, 40 in 8.6, 50 in 11.7, 55 (Gehena) in 14.2, 70 (kings) in 19.1, 90 (Seraph) in 25.3, 100 in 29 hours.
