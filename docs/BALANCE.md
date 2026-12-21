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

## The realm economy (20/12/2026)

Per tier per day, a settlement eats `CONS` (courts: food 2.2, blood 4.5, steel 0.7, silver 1.2; packs: food 3.0, steel 0.8, silver 0.8; Order: food 2.4, steel 1.3, silver 1.5) and makes `PROD[site kind] * BENT[bloc]` of each good, 45 percent of its food as subsistence; the faction keeps 18 percent of what is made. The Cinder Pact raises food by 1.22. Tuned with `tools/brain_sim.py` until no faction lacked food on more than 12 percent of 365 days over three seeds (it was 46); events about 1.8 a day; sieges 15 to 32 and falls 9 to 13 a year in the synthetic world. Full tables in [FACTION_AI](FACTION_AI.md) section 14.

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

Since the Might rebalance (20/12/2026, [MIGHT.md](MIGHT.md)) the numbers below are the new ones; the generated "Might model" block further down checks them against the player. `Fiends.java` lists Overworld values (made for levels 1-30); the Overworld and Limiar natives rise with the nearest bound player up to level 30 (`Might.ZONE_HP`, `ZONE_DMG`). Gehena multiplies the table by depth: outer lands x30 health and x5.5 damage, far lands x34 and x5.8, deepest caves and catacombs x44 and x8 (they were x8/x4, x12/x5, x16/x6). Health above the game limit of 1024 is virtual. A Gehena kill still pays Blood XP on the old health (`Fiends.Kind.xpHealth`), so it counts for 40 percent of 8x, 12x or 16x: the road is unchanged.

Raiders, bounty hunters, garrisons, raid bodies and named enemies rise with the nearest bound player, eased by 0.6 (`Might.RAID_EASE`).

## Bosses

Health above the game limit of 1024 is virtual: incoming damage shrinks by the same ratio (`Dread.hurtServer`, `Sovereigns.tough`). A single blow is capped at 600 before that scaling (it was 80). Damage multipliers and health were solved with `tools/might_sim.py --solve` for a fight of about 70 seconds (Trials), 100 (Elders, Sovereigns), 130 to 150 (Vharn, Nyx, Seraph, Kings) at a survival margin of 1.25, then checked on all three pacts.

| Boss | Level | Health (before / after) | Damage (before / after) |
|---|---|---|---|
| Trials (Gorged One, Fenrath, Kael) | 8 | 420-480 / 2,250-2,500 | x0.9-0.95 / x0.75 |
| Elders (Maren, Hrodulf, Aldric, Bjarnulf) | 18 | 900-1,100 / 5,400-5,900 | x1.0-1.15 / x0.75 |
| Sovereigns of the Threshold | 28 | 820-1,060 / 8,800-8,900 | slam x2.2 / x1.3 |
| Vharn | 40 | 2,100 / 22,050 | x1.4 / x0.75 |
| Nyx | 50 | 2,600 / 26,950 | x1.55 / x0.82 |
| Gehena Elders (Rada, Naamah, Steinar, Oona, Dagan, Hesper, Dorcas, Quell, Lamb) | 32-70 | 1,000-1,600 / 9,700-25,150 | x1.2-1.7 / x1.0-1.5 |
| Kings of Gehena | 70 | 2,800-3,200 / 40,600-41,000 | slam x2.6 / x1.35 |
| Hollow Seraph | 90 | 4,200 / 58,750 | x2.3 / x1.21 |

The damage multipliers fell because a bound player now has 60 to 180 health and a ward, and because one typical hit in eight seconds is what the pacing model measures; the fights are longer and the boss's attacks (areas, summons, phases) matter more. No single boss blow takes more than 40 percent of the target's maximum health (`Dread.HIT_CAP`, also used by the Sovereign slam). Boss attacks are magic damage and ignore armour, so armour tiers matter against the mobs of each dimension while health, ward, healing and dodging decide the boss fights. The fairness table in [PROGRESSION.md](PROGRESSION.md) gives the modelled margin of each boss at its own level.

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

<!-- MIGHTSIM:BEGIN (generated by tools/might_sim.py) -->
### Might model (generated by `tools/might_sim.py`)

Constants are read from `Might.java` (gift table, stage kicker, caps, rating), `Fiends.java` (depth multipliers), `Dread.java`, `Sovereigns.java` and the Web walk of `tools/rpg_sim.py`. Player: gear tier by level (Initiate to Eternal), 1.6 swings a second, Elder Hearts (+6 health) from level 18, the Bruiser Web (Might and Guard) unless stated. Pack fights are toe to toe against enemies that attack 0.75 times a second. Boss fights use the pacing model (60 percent uptime, x1.5 arts, x1.5 sustain, 50 percent of boss blows land).

#### The jump: a fresh turned player (Blood Level 1, Initiate gear) against a mortal in vanilla iron

| Who | Health | Hit | Swings/s | Damage/s | Armour | Ward | Power Level | Hits for a zombie | Four vanilla mobs: seconds, health lost |
|---|---|---|---|---|---|---|---|---|---|
| Mortal in iron | 20 | 7.0 | 1.60 | 11.2 | 15 | 0% | 1,000 | 2.9 | 7 s, 90% |
| Vampire | 28 | 11.2 | 1.92 | 21.9 | 17.1 | 6% | 2,185 | 1.8 | 3 s, 14% |
| Werewolf | 34 | 16.7 | 1.79 | 30.4 | 18.1 | 7% | 2,866 | 1.2 | 3 s, 10% |
| Hunter | 28 | 10.9 | 1.87 | 21.9 | 19.6 | 14% | 2,496 | 1.8 | 3 s, 14% |

#### Growth: Power Level, damage and health by Blood Level (Bruiser Web, gear of the level)

| Blood Level | Stage | Tier | Vampire PL / hit / DPS / HP / ward | Werewolf PL / hit / DPS / HP / ward | Hunter PL / hit / DPS / HP / ward |
|---|---|---|---|---|---|
| 1 | 1 | Awakened | 2,185 / 11 / 22 / 28 / 6% | 2,866 / 17 / 30 / 34 / 7% | 2,496 / 11 / 22 / 28 / 14% |
| 5 | 1 | Awakened | 2,922 / 13 / 26 / 30 / 6% | 3,924 / 19 / 36 / 36 / 7% | 3,665 / 13 / 26 / 30 / 15% |
| 10 | 2 | Bloodbound | 4,741 / 18 / 39 / 38 / 7% | 5,817 / 26 / 51 / 45 / 8% | 4,710 / 18 / 40 / 38 / 15% |
| 20 | 2 | Bloodbound | 7,163 / 32 / 77 / 51 / 8% | 8,645 / 44 / 97 / 59 / 9% | 7,117 / 31 / 78 / 51 / 17% |
| 30 | 3 | Dread | 9,912 / 39 / 102 / 69 / 9% | 11,712 / 53 / 128 / 78 / 10% | 9,910 / 37 / 104 / 68 / 19% |
| 40 | 3 | Dread | 13,294 / 52 / 170 / 78 / 11% | 15,649 / 70 / 208 / 87 / 11% | 13,396 / 50 / 175 / 76 / 20% |
| 55 | 3 | Dread | 16,445 / 63 / 220 / 87 / 12% | 19,287 / 84 / 268 / 98 / 12% | 16,572 / 59 / 227 / 85 / 23% |
| 70 | 3 | Calamity | 19,660 / 80 / 299 / 99 / 14% | 22,876 / 105 / 356 / 112 / 14% | 19,842 / 75 / 309 / 97 / 25% |
| 90 | 3 | Calamity | 28,607 / 93 / 476 / 117 / 17% | 32,959 / 122 / 561 / 132 / 16% | 29,107 / 87 / 492 / 114 / 28% |
| 100 | 3 | Mythic | 30,603 / 99 / 515 / 121 / 18% | 35,157 / 130 / 604 / 137 / 17% | 31,171 / 92 / 533 / 118 / 30% |

Against a mortal in iron (damage a second 11.2, 20 health and 15 armour points) the turned player of level 1 is at x2.0 in damage and x1.4 in health. Spell power (`Might.spellMult`) goes from x1.30 at level 1 to x4.27 at level 100 (stage III).

#### Packs at the intended level (Bruiser; seconds to kill them all, share of health lost)

| Encounter | Level | Pack | Vampire | Werewolf | Hunter | Caster Web (vampire) | Player PL vs one native PL |
|---|---|---|---|---|---|---|---|
| Overworld horrors | 1 | 2 | 3 s, 22% | 3 s, 14% | 4 s, 20% | 4 s, 23% | 2,185 / 649 |
| Overworld horrors | 5 | 3 | 9 s, 55% | 6 s, 34% | 9 s, 44% | 8 s, 69% | 2,922 / 972 |
| Overworld horrors | 10 | 3 | 9 s, 20% | 7 s, 24% | 9 s, 41% | 9 s, 3% | 4,741 / 1,324 |
| Overworld horrors | 20 | 4 | 10 s, 33% | 8 s, 36% | 9 s, 55% | 8 s, 0% | 7,163 / 1,908 |
| Overworld horrors | 30 | 4 | 11 s, 47% | 8 s, 27% | 10 s, 40% | 10 s, 14% | 9,912 / 2,974 |
| Raid warband (6 bodies) | 18 | 6 | 11 s, 38% | 9 s, 20% | 11 s, 37% | 11 s, 21% | 6,881 / 1,359 |
| Raid warband (6 bodies) | 40 | 6 | 10 s, 60% | 8 s, 37% | 10 s, 46% | 10 s, 31% | 13,294 / 3,180 |
| Raid warband (6 bodies) | 70 | 6 | 10 s, 56% | 8 s, 34% | 10 s, 39% | 11 s, 48% | 19,660 / 4,886 |
| Outer lands of Gehena | 55 | 3 | 11 s, 28% | 9 s, 13% | 10 s, 17% | 11 s, 7% | 16,445 / 6,389 |
| Outer lands of Gehena | 62 | 4 | 13 s, 49% | 10 s, 27% | 12 s, 32% | 14 s, 30% | 18,074 / 6,389 |
| Far lands of Gehena | 70 | 3 | 13 s, 45% | 11 s, 25% | 13 s, 28% | 14 s, 35% | 19,660 / 10,485 |
| Far lands of Gehena | 80 | 4 | 12 s, 33% | 10 s, 17% | 12 s, 12% | 18 s, 78% | 25,753 / 10,485 |
| Deepest caves of Gehena | 90 | 3 | 10 s, 28% | 9 s, 14% | 10 s, 9% | 15 s, 73% | 28,607 / 14,663 |
| Deepest caves of Gehena | 100 | 4 | 13 s, 59% | 11 s, 36% | 12 s, 31% | 19 s, 127% | 30,603 / 14,663 |

#### Bosses at the level they are made for, and 20 levels over and 20 levels under

| Boss | Level | Health | Dmg x | Path | Fight (s) | Survive (s) | Margin | Heaviest hit | +20 levels: s / margin | -20 levels: margin | Player PL / boss PL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Hollow Seraph | 90 | 58750 | 1.21 | Vampire | 160 | 174 | x1.09 | 17% | 148 / x1.2 | x0.56 | 28,607 / 25,421 |
| Hollow Seraph | 90 | 58750 | 1.21 | Werewolf | 136 | 194 | x1.43 | 15% | 126 / x1.6 | x0.75 | 32,959 / 25,421 |
| Countess Maren | 18 | 5900 | 0.75 | Vampire | 109 | 116 | x1.07 | 25% | 51 / x3.2 | x0.27 | 6,881 / 4,590 |
| Countess Maren | 18 | 5900 | 0.75 | Werewolf | 86 | 134 | x1.56 | 22% | 41 / x4.5 | x0.42 | 8,265 / 4,590 |
| Hrodulf | 18 | 5800 | 0.75 | Vampire | 109 | 116 | x1.07 | 25% | 51 / x3.2 | x0.27 | 6,881 / 4,785 |
| Hrodulf | 18 | 5800 | 0.75 | Werewolf | 86 | 134 | x1.56 | 22% | 41 / x4.5 | x0.42 | 8,265 / 4,785 |
| Grandmaster Aldric | 18 | 5700 | 0.75 | Vampire | 109 | 116 | x1.07 | 25% | 51 / x3.2 | x0.25 | 6,881 / 5,015 |
| Grandmaster Aldric | 18 | 5700 | 0.75 | Werewolf | 86 | 134 | x1.56 | 22% | 41 / x4.5 | x0.42 | 8,265 / 5,015 |
| Gorged One | 8 | 2450 | 0.75 | Vampire | 77 | 80 | x1.04 | 36% | 30 / x5.0 | x0.56 | 4,555 / 2,827 |
| Gorged One | 8 | 2450 | 0.75 | Werewolf | 59 | 95 | x1.62 | 30% | 24 / x7.1 | x0.91 | 5,592 / 2,827 |
| Fenrath the Feral | 8 | 2500 | 0.75 | Vampire | 77 | 80 | x1.03 | 36% | 30 / x5.0 | x0.55 | 4,555 / 2,784 |
| Fenrath the Feral | 8 | 2500 | 0.75 | Werewolf | 59 | 95 | x1.62 | 30% | 24 / x7.1 | x0.90 | 5,592 / 2,784 |
| Witchfinder Kael | 8 | 2400 | 0.75 | Vampire | 77 | 80 | x1.04 | 36% | 30 / x5.1 | x0.56 | 4,555 / 2,928 |
| Witchfinder Kael | 8 | 2400 | 0.75 | Werewolf | 58 | 95 | x1.63 | 30% | 24 / x7.2 | x0.91 | 5,592 / 2,928 |
| Vharn | 40 | 22050 | 0.75 | Vampire | 162 | 174 | x1.07 | 17% | 114 / x1.8 | x0.36 | 13,294 / 10,500 |
| Vharn | 40 | 22050 | 0.75 | Werewolf | 132 | 196 | x1.48 | 15% | 94 / x2.5 | x0.52 | 15,649 / 10,500 |
| Nyx | 50 | 26950 | 0.82 | Vampire | 162 | 173 | x1.07 | 17% | 113 / x1.9 | x0.48 | 15,723 / 12,138 |
| Nyx | 50 | 26950 | 0.82 | Werewolf | 133 | 196 | x1.48 | 15% | 95 / x2.5 | x0.67 | 18,481 / 12,138 |
| Jarl Bjarnulf | 18 | 5700 | 0.75 | Vampire | 109 | 116 | x1.07 | 25% | 51 / x3.2 | x0.25 | 6,881 / 5,015 |
| Jarl Bjarnulf | 18 | 5700 | 0.75 | Werewolf | 86 | 134 | x1.56 | 22% | 41 / x4.5 | x0.42 | 8,265 / 5,015 |
| Baba Rada | 55 | 19650 | 1.29 | Vampire | 108 | 116 | x1.07 | 25% | 73 / x1.9 | x0.52 | 16,445 / 11,550 |
| Baba Rada | 55 | 19650 | 1.29 | Werewolf | 89 | 131 | x1.48 | 22% | 61 / x2.5 | x0.73 | 19,287 / 11,550 |
| Mother Naamah | 62 | 22700 | 1.37 | Vampire | 108 | 116 | x1.07 | 25% | 59 / x2.5 | x0.64 | 18,074 / 11,628 |
| Mother Naamah | 62 | 22700 | 1.37 | Werewolf | 89 | 131 | x1.47 | 22% | 50 / x3.3 | x0.89 | 21,139 / 11,628 |
| Steinar Unpaid | 70 | 25150 | 1.50 | Vampire | 107 | 116 | x1.08 | 25% | 67 / x2.1 | x0.70 | 19,660 / 17,035 |
| Steinar Unpaid | 70 | 25150 | 1.50 | Werewolf | 90 | 130 | x1.45 | 22% | 57 / x2.7 | x0.94 | 22,876 / 17,035 |
| Oona Who Answers | 32 | 9700 | 1.00 | Vampire | 108 | 116 | x1.07 | 25% | 53 / x2.7 | x0.34 | 10,244 / 6,796 |
| Oona Who Answers | 32 | 9700 | 1.00 | Werewolf | 87 | 132 | x1.52 | 22% | 43 / x3.8 | x0.51 | 12,098 / 6,796 |
| Dagan the Lean | 45 | 16550 | 1.16 | Vampire | 108 | 116 | x1.08 | 25% | 80 / x1.8 | x0.41 | 14,378 / 10,627 |
| Dagan the Lean | 45 | 16550 | 1.16 | Werewolf | 88 | 132 | x1.49 | 22% | 66 / x2.4 | x0.58 | 16,930 / 10,627 |
| Hesper Rootbound | 60 | 20750 | 1.33 | Vampire | 108 | 116 | x1.08 | 25% | 62 / x2.4 | x0.64 | 17,653 / 13,564 |
| Hesper Rootbound | 60 | 20750 | 1.33 | Werewolf | 89 | 131 | x1.48 | 22% | 52 / x3.2 | x0.89 | 20,679 / 13,564 |
| Marshal Dorcas Reed | 35 | 10600 | 1.02 | Vampire | 109 | 116 | x1.07 | 25% | 58 / x2.5 | x0.35 | 10,986 / 7,544 |
| Marshal Dorcas Reed | 35 | 10600 | 1.02 | Werewolf | 87 | 132 | x1.52 | 22% | 48 / x3.5 | x0.52 | 12,981 / 7,544 |
| Magister Quell | 50 | 18950 | 1.22 | Vampire | 108 | 116 | x1.08 | 25% | 75 / x1.9 | x0.49 | 15,723 / 10,492 |
| Magister Quell | 50 | 18950 | 1.22 | Werewolf | 89 | 132 | x1.49 | 22% | 63 / x2.5 | x0.68 | 18,481 / 10,492 |
| Mister Lamb | 65 | 23350 | 1.42 | Vampire | 108 | 116 | x1.07 | 25% | 60 / x2.4 | x0.66 | 18,649 / 12,007 |
| Mister Lamb | 65 | 23350 | 1.42 | Werewolf | 89 | 130 | x1.46 | 22% | 51 / x3.2 | x0.91 | 21,772 / 12,007 |
| Threshold Sovereign 1 | 28 | 8800 | 1.30 | Vampire | 108 | 115 | x1.07 | 33% | 52 / x2.8 | x0.26 | 9,533 / 7,211 |
| Threshold Sovereign 3 | 28 | 8900 | 1.30 | Vampire | 109 | 115 | x1.06 | 33% | 52 / x2.8 | x0.26 | 9,533 / 7,252 |
| Gehena King 1 | 70 | 40600 | 1.35 | Vampire | 160 | 172 | x1.08 | 22% | 100 / x2.1 | x0.69 | 19,660 / 15,784 |
| Gehena King 3 | 70 | 41000 | 1.35 | Vampire | 161 | 172 | x1.07 | 22% | 101 / x2.0 | x0.69 | 19,660 / 15,862 |

Bands: fresh turned player kills a zombie in at most 2 hits and loses under 35% to four vanilla mobs while a mortal in iron loses more than twice that; an intended-level pack costs 10 to 80% of health; a boss at its level takes 60 to 150 s with margin x0.9 to x2.0; at +20 levels it takes under 78 percent of that time with a margin at least x1.25 the intended one; at -20 levels the margin is under x1.05.

#### Rule checks

All bands hold.

<!-- MIGHTSIM:END -->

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
