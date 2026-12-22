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

## Overworld spawns and boss arenas (22/12/2026, branch wt/fixes1)

Natural spawns of Noctis monsters in the Overworld follow the vanilla light rules. `SpawnGate` then keeps a share of the attempts. Readiness is the best of: world days / `gentleStartDays` (12), (distance from world spawn - 500) / 1500, and the fair Blood Level of nearby bound players / 18.

| Kind by health | Share kept |
|---|---|
| below 30 | 35% at readiness 0, rising to 100% |
| 30 to 47 | equal to readiness |
| 48 and up | 0 up to readiness 0.25, then rising to 100% |

`overworldSpawnScale` (0 to 1) multiplies the share; `gentleStart=false` removes the curve. These numbers have not been played.

### Arena rules (`BossGuard`)

A boss woken by a lair, altar, Seat or command stays within 40 blocks of where it woke. With nobody alive to fight for 15 seconds it returns there at full health, first phase. Blows from a player more than 48 blocks from the arena do nothing. A boss on foot that cannot reach any challenger for 5 seconds drags the nearest one to it. Night hunters roam and only reset. A lair keeps its marker until a player kills its boss; if the boss vanishes otherwise, the lair may wake it again after 2 minutes.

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

**Ores and the economy (audit, 20/12/2026, wt/ores review pass).** `Economy.java` never reads an item: steel, silver, relics, food and blood are numbers per faction. Goods become items in two places only: `Parties.robbed` (a robbed caravan drops iron ingots for steel, silver ingots for silver, the faction's gem for relics) and `Peace.good` (the Order trades iron ingots). The realm ores feed those same items (raw iron smelts to the vanilla iron ingot; silver nuggets from gloam coal and frostgold make silver ingots; see the table in [ORES.md](ORES.md)), so the economy, its tuning and `tools/brain_sim.py` are unchanged by the ores: `python tools/brain_sim.py --report` was run on the review branch (365 days, seeds 7, 11 and 23, JDK 25): every invariant held and the numbers are those already in FACTION_AI section 14 (wars 13, 32, 12; sieges 32, 15, 16; falls 13, 9, 10; incidents 322, 411, 296; treaties 80, 122, 109; caravans home, lost, raided 2301/51/118, 2604/37/10, 3226/70/18; worst days short of food 9, 12 and 3 percent; `chronicle_hash` of the three runs unchanged), only the timing fields of `docs/data/brain_sim.json` moved. The sim has no steel or silver counter of its own (it reports food shortage only), so "steel and silver numbers before and after" are identical by construction: the economy code and its inputs did not change. Update (wt/gear): spirit iron and frostgold now have ingots of their own and plain tool and armour tiers ([GEAR.md](GEAR.md)); both ingots blast back to the vanilla iron and gold ingot, so the items the economy turns goods into are unchanged. The ores add a way for a player to reach the same items, no more.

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

The plain gear layer ([GEAR.md](GEAR.md), wt/gear) sits beside this table, outside it: ore sets frostgold 12, silver 14, spirit iron 17, moonsteel 19, sunstone 20, vermilion 22 and gehenite 26 points (toughness 0 to 4, no pact wall, no runes, no energy); monster sets wolfhide 13, batskin 12, wraithshroud 9, boneplate 17 and chitin 22. Plain gehenite sits between Ascendant and Exalted and `GearTest` caps it at 28. Plain tools are outside the Might curve: their damage is the vanilla attribute, a few points next to a Power Level, and their habits (silver x1.25 against vampires, werewolves and the undead; bloodstone 1 health a second; speed habits of 25 to 30 percent) change no art, no Web value and no boss margin (`tools/might_sim.py --check` unchanged).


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
| Vampire | 30 | 11.5 | 1.92 | 24.9 | 17.1 | 6% | 2,293 | 1.7 | 3 s, 11% |
| Werewolf | 32 | 16.5 | 1.79 | 31.4 | 18.1 | 7% | 2,775 | 1.2 | 2 s, 10% |
| Hunter | 29 | 11.2 | 1.87 | 22.3 | 19.6 | 14% | 2,562 | 1.8 | 3 s, 13% |

#### Growth: Power Level, damage and health by Blood Level (Bruiser Web, gear of the level)

| Blood Level | Stage | Tier | Vampire PL / hit / DPS / HP / ward | Werewolf PL / hit / DPS / HP / ward | Hunter PL / hit / DPS / HP / ward |
|---|---|---|---|---|---|
| 1 | 1 | Awakened | 2,293 / 12 / 25 / 30 / 6% | 2,775 / 16 / 31 / 32 / 7% | 2,562 / 11 / 22 / 29 / 14% |
| 5 | 1 | Awakened | 3,071 / 13 / 29 / 32 / 6% | 3,794 / 19 / 37 / 34 / 7% | 3,766 / 13 / 26 / 31 / 15% |
| 10 | 2 | Bloodbound | 4,966 / 19 / 45 / 40 / 7% | 5,638 / 25 / 53 / 42 / 8% | 4,828 / 18 / 40 / 39 / 15% |
| 20 | 2 | Bloodbound | 7,497 / 33 / 88 / 54 / 8% | 8,388 / 44 / 100 / 56 / 9% | 7,290 / 32 / 80 / 52 / 17% |
| 30 | 3 | Dread | 10,345 / 40 / 117 / 72 / 9% | 11,388 / 52 / 131 / 74 / 10% | 10,133 / 38 / 107 / 70 / 19% |
| 40 | 3 | Dread | 13,889 / 55 / 196 / 82 / 11% | 15,210 / 69 / 214 / 84 / 11% | 13,702 / 51 / 180 / 78 / 20% |
| 55 | 3 | Dread | 17,227 / 66 / 253 / 92 / 12% | 18,711 / 82 / 274 / 94 / 12% | 16,971 / 61 / 233 / 88 / 23% |
| 70 | 3 | Calamity | 20,626 / 84 / 346 / 105 / 14% | 22,173 / 103 / 364 / 107 / 14% | 20,333 / 77 / 318 / 100 / 25% |
| 90 | 3 | Mythic | 30,043 / 98 / 551 / 123 / 17% | 31,927 / 119 / 573 / 125 / 16% | 29,838 / 89 / 506 / 117 / 28% |
| 100 | 3 | Mythic | 32,182 / 104 / 596 / 128 / 18% | 34,024 / 127 / 617 / 130 / 17% | 31,974 / 95 / 548 / 121 / 30% |

Against a mortal in iron (damage a second 11.2, 20 health and 15 armour points) the turned player of level 1 is at x2.2 in damage and x1.5 in health. Spell power (`Might.spellMult`, a vampire) goes from x2.00 at level 1 to x8.94 at level 100 (stage III); werewolf x9.44 at 100 and hunter x8.14.

#### Packs at the intended level (Bruiser; seconds to kill them all, share of health lost)

| Encounter | Level | Pack | Vampire | Werewolf | Hunter | Caster Web (vampire) | Player PL vs one native PL |
|---|---|---|---|---|---|---|---|
| Overworld horrors | 1 | 2 | 3 s, 19% | 3 s, 16% | 4 s, 19% | 3 s, 21% | 2,293 / 649 |
| Overworld horrors | 5 | 3 | 8 s, 48% | 7 s, 38% | 9 s, 42% | 10 s, 81% | 3,071 / 972 |
| Overworld horrors | 10 | 3 | 9 s, 18% | 8 s, 27% | 10 s, 40% | 10 s, 11% | 4,966 / 1,324 |
| Overworld horrors | 20 | 4 | 9 s, 30% | 8 s, 40% | 10 s, 53% | 15 s, 19% | 7,497 / 1,908 |
| Overworld horrors | 30 | 4 | 10 s, 45% | 9 s, 34% | 11 s, 44% | 14 s, 46% | 10,345 / 2,974 |
| Raid warband (6 bodies) | 18 | 6 | 8 s, 22% | 7 s, 15% | 9 s, 24% | 10 s, 18% | 7,183 / 1,136 |
| Raid warband (6 bodies) | 40 | 6 | 7 s, 26% | 6 s, 20% | 7 s, 23% | 10 s, 26% | 13,889 / 2,356 |
| Raid warband (6 bodies) | 70 | 6 | 6 s, 23% | 6 s, 18% | 7 s, 19% | 8 s, 25% | 20,626 / 3,504 |
| Outer lands of Gehena | 55 | 3 | 10 s, 34% | 9 s, 25% | 11 s, 33% | 14 s, 35% | 17,227 / 6,389 |
| Outer lands of Gehena | 62 | 4 | 12 s, 56% | 11 s, 44% | 13 s, 54% | 16 s, 62% | 18,952 / 6,389 |
| Far lands of Gehena | 70 | 3 | 12 s, 52% | 11 s, 41% | 13 s, 49% | 15 s, 58% | 20,626 / 10,485 |
| Far lands of Gehena | 80 | 4 | 11 s, 55% | 11 s, 45% | 12 s, 51% | 11 s, 55% | 27,003 / 10,485 |
| Deepest caves of Gehena | 90 | 3 | 9 s, 47% | 9 s, 39% | 10 s, 44% | 9 s, 47% | 30,043 / 14,663 |
| Deepest caves of Gehena | 100 | 4 | 11 s, 79% | 11 s, 68% | 12 s, 73% | 11 s, 79% | 32,182 / 14,663 |

#### Archers, mystics, a raid pack and the named enemy (Bruiser; seconds, share of health lost)

Kiting: a ranged foe retreats at 3.2 blocks a second; the player sprints at 5.6 times the speed of the path, closes a 5 block gap and gets 3 seconds of contact (+1 second a block of reach). A raid pack is the first bodies of two shield walls, two archers, a mystic and a flanker (three at level 1, one more every 8 levels, all six from 24) and a champion (health x2.8, damage x1.3), raised with the raid ease; the duel is `NemesisBody.dress` at the rank, raised with the Nemesis eases (health x5, damage x0.57 of the rise of the world).

| Fight | Level | Vampire | Werewolf | Hunter |
|---|---|---|---|---|
| Archers and mystics x3 | 5 | 6 s, 39% | 5 s, 35% | 6 s, 51% |
| Archers and mystics x4 | 20 | 5 s, 32% | 4 s, 36% | 5 s, 47% |
| Archers and mystics x4 | 40 | 4 s, 34% | 4 s, 29% | 5 s, 33% |
| Archers and mystics x4 | 70 | 4 s, 30% | 4 s, 26% | 4 s, 28% |
| Archers and mystics x4 | 100 | 4 s, 36% | 4 s, 33% | 4 s, 32% |
| Raid pack (4 and a champion) | 10 | 8 s, 42% | 7 s, 46% | 9 s, 66% |
| Raid pack (5 and a champion) | 18 | 8 s, 47% | 7 s, 36% | 9 s, 51% |
| Raid pack (6 and a champion) | 30 | 8 s, 63% | 7 s, 51% | 8 s, 65% |
| Raid pack (6 and a champion) | 40 | 7 s, 70% | 7 s, 59% | 8 s, 68% |
| Raid pack (6 and a champion) | 55 | 7 s, 69% | 7 s, 59% | 8 s, 67% |
| Raid pack (6 and a champion) | 70 | 7 s, 62% | 6 s, 55% | 7 s, 60% |
| Raid pack (6 and a champion) | 100 | 7 s, 75% | 7 s, 69% | 7 s, 69% |
| Nemesis duel, rank 1 | 10 | 9 s, 0% | 7 s, 2% | 10 s, 10% |
| Nemesis duel, rank 2 | 25 | 11 s, 0% | 10 s, 0% | 12 s, 0% |
| Nemesis duel, rank 3 | 45 | 19 s, 0% | 17 s, 0% | 20 s, 0% |
| Nemesis duel, rank 4 | 65 | 35 s, 0% | 33 s, 0% | 38 s, 0% |
| Nemesis duel, rank 5 | 85 | 55 s, 8% | 53 s, 0% | 60 s, 0% |
| Nemesis duel, rank 6 | 100 | 80 s, 78% | 77 s, 21% | 87 s, 49% |

#### The three paths against the same boss (margin = survive over fight)

| Boss | Vampire | Werewolf | Hunter | Spread (highest over lowest) |
|---|---|---|---|---|
| Hollow Seraph | x1.33 | x1.39 | x1.36 | x1.05 |
| Countess Maren | x1.28 | x1.54 | x1.25 | x1.24 |
| Hrodulf | x1.28 | x1.54 | x1.25 | x1.24 |
| Grandmaster Aldric | x1.28 | x1.54 | x1.25 | x1.24 |
| Gorged One | x1.24 | x1.55 | x1.23 | x1.26 |
| Fenrath the Feral | x1.23 | x1.54 | x1.22 | x1.26 |
| Witchfinder Kael | x1.24 | x1.55 | x1.23 | x1.26 |
| Vharn | x1.33 | x1.47 | x1.25 | x1.17 |
| Nyx | x1.33 | x1.46 | x1.27 | x1.15 |
| Jarl Bjarnulf | x1.28 | x1.54 | x1.25 | x1.24 |
| Baba Rada | x1.33 | x1.46 | x1.29 | x1.13 |
| Mother Naamah | x1.29 | x1.43 | x1.29 | x1.11 |
| Steinar Unpaid | x1.28 | x1.40 | x1.29 | x1.10 |
| Oona Who Answers | x1.29 | x1.49 | x1.27 | x1.18 |
| Dagan the Lean | x1.34 | x1.47 | x1.27 | x1.16 |
| Hesper Rootbound | x1.31 | x1.44 | x1.30 | x1.11 |
| Marshal Dorcas Reed | x1.30 | x1.49 | x1.27 | x1.17 |
| Magister Quell | x1.34 | x1.47 | x1.28 | x1.15 |
| Mister Lamb | x1.31 | x1.45 | x1.31 | x1.11 |
| Threshold Sovereign 1 | x1.30 | x1.50 | x1.27 | x1.18 |
| Threshold Sovereign 3 | x1.29 | x1.48 | x1.25 | x1.18 |
| Gehena King 1 | x1.27 | x1.39 | x1.28 | x1.10 |
| Gehena King 3 | x1.26 | x1.38 | x1.27 | x1.10 |

#### Bosses at the level they are made for, and 20 levels over and 20 levels under

| Boss | Level | Health | Dmg x | Path | Fight (s) | Survive (s) | Margin | Heaviest hit | +20 levels: s / margin | -20 levels: margin | Player PL / boss PL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Hollow Seraph | 90 | 58750 | 1.21 | Vampire | 138 | 183 | x1.33 | 16% | 129 / x1.5 | x0.66 | 30,043 / 25,421 |
| Hollow Seraph | 90 | 58750 | 1.21 | Werewolf | 133 | 185 | x1.39 | 16% | 123 / x1.6 | x0.73 | 31,927 / 25,421 |
| Countess Maren | 18 | 5900 | 0.75 | Vampire | 95 | 122 | x1.28 | 24% | 46 / x3.7 | x0.33 | 7,183 / 4,590 |
| Countess Maren | 18 | 5900 | 0.75 | Werewolf | 83 | 127 | x1.54 | 23% | 41 / x4.3 | x0.37 | 8,035 / 4,590 |
| Hrodulf | 18 | 5800 | 0.75 | Vampire | 95 | 122 | x1.28 | 24% | 46 / x3.7 | x0.33 | 7,183 / 4,785 |
| Hrodulf | 18 | 5800 | 0.75 | Werewolf | 83 | 127 | x1.54 | 23% | 41 / x4.3 | x0.37 | 8,035 / 4,785 |
| Grandmaster Aldric | 18 | 5700 | 0.75 | Vampire | 95 | 122 | x1.28 | 24% | 46 / x3.7 | x0.31 | 7,183 / 5,015 |
| Grandmaster Aldric | 18 | 5700 | 0.75 | Werewolf | 83 | 127 | x1.54 | 23% | 41 / x4.3 | x0.37 | 8,035 / 5,015 |
| Gorged One | 8 | 2450 | 0.75 | Vampire | 68 | 85 | x1.24 | 34% | 26 / x6.1 | x0.68 | 4,767 / 2,827 |
| Gorged One | 8 | 2450 | 0.75 | Werewolf | 58 | 90 | x1.55 | 32% | 23 / x7.0 | x0.80 | 5,423 / 2,827 |
| Fenrath the Feral | 8 | 2500 | 0.75 | Vampire | 69 | 85 | x1.23 | 34% | 26 / x6.1 | x0.68 | 4,767 / 2,784 |
| Fenrath the Feral | 8 | 2500 | 0.75 | Werewolf | 58 | 90 | x1.54 | 32% | 23 / x7.0 | x0.80 | 5,423 / 2,784 |
| Witchfinder Kael | 8 | 2400 | 0.75 | Vampire | 68 | 85 | x1.24 | 34% | 26 / x6.2 | x0.69 | 4,767 / 2,928 |
| Witchfinder Kael | 8 | 2400 | 0.75 | Werewolf | 58 | 90 | x1.55 | 32% | 23 / x7.1 | x0.81 | 5,423 / 2,928 |
| Vharn | 40 | 22050 | 0.75 | Vampire | 137 | 182 | x1.33 | 16% | 99 / x2.2 | x0.39 | 13,889 / 10,500 |
| Vharn | 40 | 22050 | 0.75 | Werewolf | 127 | 187 | x1.47 | 15% | 92 / x2.4 | x0.46 | 15,210 / 10,500 |
| Nyx | 50 | 26950 | 0.82 | Vampire | 137 | 182 | x1.33 | 16% | 101 / x2.2 | x0.59 | 16,456 / 12,138 |
| Nyx | 50 | 26950 | 0.82 | Werewolf | 128 | 187 | x1.46 | 15% | 93 / x2.4 | x0.66 | 17,939 / 12,138 |
| Jarl Bjarnulf | 18 | 5700 | 0.75 | Vampire | 95 | 122 | x1.28 | 24% | 46 / x3.7 | x0.31 | 7,183 / 5,015 |
| Jarl Bjarnulf | 18 | 5700 | 0.75 | Werewolf | 83 | 127 | x1.54 | 23% | 41 / x4.3 | x0.37 | 8,035 / 5,015 |
| Baba Rada | 55 | 19650 | 1.29 | Vampire | 91 | 122 | x1.33 | 24% | 66 / x2.2 | x0.64 | 17,227 / 11,550 |
| Baba Rada | 55 | 19650 | 1.29 | Werewolf | 85 | 125 | x1.46 | 23% | 62 / x2.4 | x0.71 | 18,711 / 11,550 |
| Mother Naamah | 62 | 22700 | 1.37 | Vampire | 95 | 122 | x1.29 | 24% | 51 / x3.0 | x0.80 | 18,952 / 11,628 |
| Mother Naamah | 62 | 22700 | 1.37 | Werewolf | 87 | 124 | x1.43 | 23% | 49 / x3.2 | x0.88 | 20,496 / 11,628 |
| Steinar Unpaid | 70 | 25150 | 1.50 | Vampire | 96 | 122 | x1.28 | 24% | 58 / x2.6 | x0.87 | 20,626 / 17,035 |
| Steinar Unpaid | 70 | 25150 | 1.50 | Werewolf | 89 | 124 | x1.40 | 23% | 56 / x2.7 | x0.93 | 22,173 / 17,035 |
| Oona Who Answers | 32 | 9700 | 1.00 | Vampire | 94 | 122 | x1.29 | 24% | 45 / x3.4 | x0.40 | 10,696 / 6,796 |
| Oona Who Answers | 32 | 9700 | 1.00 | Werewolf | 84 | 126 | x1.49 | 23% | 42 / x3.7 | x0.48 | 11,761 / 6,796 |
| Dagan the Lean | 45 | 16550 | 1.16 | Vampire | 91 | 122 | x1.34 | 24% | 70 / x2.1 | x0.49 | 15,038 / 10,627 |
| Dagan the Lean | 45 | 16550 | 1.16 | Werewolf | 85 | 126 | x1.47 | 23% | 64 / x2.4 | x0.56 | 16,441 / 10,627 |
| Hesper Rootbound | 60 | 20750 | 1.33 | Vampire | 93 | 122 | x1.31 | 24% | 53 / x3.0 | x0.80 | 18,509 / 13,564 |
| Hesper Rootbound | 60 | 20750 | 1.33 | Werewolf | 87 | 125 | x1.44 | 23% | 51 / x3.1 | x0.88 | 20,050 / 13,564 |
| Marshal Dorcas Reed | 35 | 10600 | 1.02 | Vampire | 94 | 122 | x1.30 | 24% | 49 / x3.1 | x0.43 | 11,481 / 7,544 |
| Marshal Dorcas Reed | 35 | 10600 | 1.02 | Werewolf | 85 | 126 | x1.49 | 23% | 46 / x3.4 | x0.51 | 12,612 / 7,544 |
| Magister Quell | 50 | 18950 | 1.22 | Vampire | 91 | 123 | x1.34 | 23% | 67 / x2.2 | x0.59 | 16,456 / 10,492 |
| Magister Quell | 50 | 18950 | 1.22 | Werewolf | 85 | 125 | x1.47 | 23% | 62 / x2.5 | x0.67 | 17,939 / 10,492 |
| Mister Lamb | 65 | 23350 | 1.42 | Vampire | 93 | 122 | x1.31 | 24% | 51 / x3.0 | x0.82 | 19,560 / 12,007 |
| Mister Lamb | 65 | 23350 | 1.42 | Werewolf | 85 | 124 | x1.45 | 23% | 49 / x3.1 | x0.90 | 21,106 / 12,007 |
| Threshold Sovereign 1 | 28 | 8800 | 1.30 | Vampire | 93 | 121 | x1.30 | 32% | 44 / x3.5 | x0.31 | 9,943 / 7,211 |
| Threshold Sovereign 3 | 28 | 8900 | 1.30 | Vampire | 94 | 121 | x1.29 | 32% | 44 / x3.4 | x0.31 | 9,943 / 7,252 |
| Gehena King 1 | 70 | 40600 | 1.35 | Vampire | 143 | 181 | x1.27 | 21% | 86 / x2.5 | x0.86 | 20,626 / 15,784 |
| Gehena King 3 | 70 | 41000 | 1.35 | Vampire | 144 | 181 | x1.26 | 21% | 87 / x2.5 | x0.85 | 20,626 / 15,862 |
#### Five builds per pact (the stage boss of the level: the toughest met by a player of that level)

Builds are two spokes of the Blood Web each (see `BUILD_SPECS`): **Bruiser** Might + Guard, **Caster** Arcana + Vitality, **Dodger** Precision + Shadow (it keeps moving: 25% of the blows that would land miss it at most, for 15% of its uptime), **Tank** Vitality + Guard, **Hybrid** Might + Arcana. Gear, Elder Hearts and the pact are the same for all. Each cell is seconds to kill / margin (survive over fight) / Power Level.

| Level | Boss | Pact | Bruiser | Caster | Dodger | Tank | Hybrid |
|---|---|---|---|---|---|---|---|
| 10 | Fenrath the Feral (8) | Vampire | 64 s / x1.36 / 4,966 | 68 s / x1.81 / 4,996 | 69 s / x1.58 / 4,776 | 73 s / x1.71 / 5,070 | 59 s / x1.48 / 4,939 |
| 10 | Fenrath the Feral (8) | Werewolf | 54 s / x1.70 / 5,638 | 58 s / x2.24 / 5,631 | 59 s / x1.82 / 5,675 | 62 s / x2.11 / 5,716 | 50 s / x1.84 / 5,607 |
| 10 | Fenrath the Feral (8) | Hunter | 71 s / x1.29 / 4,828 | 78 s / x1.74 / 4,860 | 77 s / x1.35 / 4,922 | 83 s / x1.64 / 4,922 | 66 s / x1.40 / 4,805 |
| 30 | Threshold Sovereign 3 (28) | Vampire | 89 s / x1.38 / 10,345 | 110 s / x1.74 / 9,433 | 98 s / x1.65 / 9,818 | 128 s / x1.51 / 9,543 | 77 s / x1.66 / 10,056 |
| 30 | Threshold Sovereign 3 (28) | Werewolf | 80 s / x1.59 / 11,388 | 99 s / x2.00 / 10,313 | 88 s / x1.84 / 10,784 | 114 s / x1.73 / 10,452 | 69 s / x1.91 / 11,065 |
| 30 | Threshold Sovereign 3 (28) | Hunter | 98 s / x1.34 / 10,133 | 124 s / x1.73 / 9,208 | 107 s / x1.47 / 9,651 | 144 s / x1.49 / 9,302 | 85 s / x1.62 / 9,833 |
| 60 | Hesper Rootbound (60) | Vampire | 93 s / x1.31 / 18,509 | 114 s / x1.56 / 16,653 | 110 s / x1.48 / 18,237 | 137 s / x1.30 / 16,171 | 81 s / x1.59 / 17,863 |
| 60 | Hesper Rootbound (60) | Werewolf | 87 s / x1.44 / 20,050 | 107 s / x1.70 / 17,929 | 103 s / x1.61 / 19,721 | 128 s / x1.42 / 17,449 | 76 s / x1.74 / 19,256 |
| 60 | Hesper Rootbound (60) | Hunter | 102 s / x1.30 / 18,247 | 127 s / x1.59 / 16,400 | 121 s / x1.43 / 18,003 | 154 s / x1.31 / 15,844 | 89 s / x1.57 / 17,529 |
| 100 | Hollow Seraph (90) | Vampire | 129 s / x1.50 / 32,182 | 129 s / x1.50 / 32,182 | 152 s / x1.70 / 32,182 | 129 s / x1.50 / 32,182 | 129 s / x1.50 / 32,182 |
| 100 | Hollow Seraph (90) | Werewolf | 123 s / x1.58 / 34,024 | 123 s / x1.58 / 34,024 | 145 s / x1.79 / 34,024 | 123 s / x1.58 / 34,024 | 123 s / x1.58 / 34,024 |
| 100 | Hollow Seraph (90) | Hunter | 139 s / x1.54 / 31,974 | 139 s / x1.54 / 31,974 | 163 s / x1.75 / 31,974 | 139 s / x1.54 / 31,974 | 139 s / x1.54 / 31,974 |

#### Parties of one to four against the stage boss (boss health x`Might.partyFactor`, `AOE_SHARE` 35% of blows hit everyone)

Seconds to kill / margin of the player in most danger. Parties of 2 to 4 add the builds in the order Bruiser, Caster, Dodger, Tank; "mixed" is one of each. The last column is four Bruisers over a solo Bruiser: the time it takes (a party should be quicker, but never four times as quick) and the margin.

| Level | Boss | Pact | Bruiser solo | 2 | 3 | 4 | Mixed four | Four Bruisers: time / margin |
|---|---|---|---|---|---|---|---|---|
| 30 | Threshold Sovereign 3 | Vampire | 89 s / x1.38 | 79 s / x2.31 | 72 s / x3.01 | 73 s / x3.29 | 73 s / x3.29 | 70% / x3.84 |
| 30 | Threshold Sovereign 3 | Werewolf | 80 s / x1.59 | 71 s / x2.66 | 65 s / x3.46 | 66 s / x3.78 | 66 s / x3.78 | 70% / x4.43 |
| 30 | Threshold Sovereign 3 | Hunter | 98 s / x1.34 | 88 s / x2.22 | 80 s / x2.91 | 81 s / x3.17 | 81 s / x3.17 | 70% / x3.74 |
| 60 | Hesper Rootbound | Vampire | 93 s / x1.31 | 82 s / x2.21 | 77 s / x2.81 | 78 s / x3.06 | 78 s / x3.06 | 70% / x3.66 |
| 60 | Hesper Rootbound | Werewolf | 87 s / x1.44 | 77 s / x2.41 | 72 s / x3.06 | 73 s / x3.34 | 73 s / x3.34 | 70% / x4.01 |
| 60 | Hesper Rootbound | Hunter | 102 s / x1.30 | 90 s / x2.17 | 85 s / x2.75 | 86 s / x2.99 | 86 s / x2.99 | 70% / x3.62 |
| 100 | Hollow Seraph | Vampire | 129 s / x1.50 | 103 s / x2.78 | 100 s / x3.43 | 94 s / x4.03 | 94 s / x4.03 | 70% / x4.19 |
| 100 | Hollow Seraph | Werewolf | 123 s / x1.58 | 99 s / x2.92 | 95 s / x3.60 | 90 s / x4.23 | 90 s / x4.23 | 70% / x4.39 |
| 100 | Hollow Seraph | Hunter | 139 s / x1.54 | 111 s / x2.86 | 107 s / x3.53 | 101 s / x4.14 | 101 s / x4.14 | 70% / x4.30 |

#### Arts rotation: what the energy economy pays for (a Bruiser, a 100 second boss fight)

The pacing model above credits the arts with +50% of the weapon. Since 21/12/2026 that is played, not assumed: `rotation()` runs five arts (the damaging innate powers and the bloodline arts unlocked at the level, the five that pay most an energy) tick by tick beside the weapon. The pool is 80 + 20 a stage (+20 with all seven wins) plus Web capacity; the income is the pact trickle (`PassiveEnergy`), the gear (`GearEnergy`) and what every blow feeds (`Might.FLOW_HIT`; the weapon swings 60% of the time); a cast waits 0.5 s (the global lock) and its own cooldown (Web cooldown reduction applies); every hit obeys the per-hit cap of `Spellcraft.hit` (a quarter of a 1024 bar on a boss); spells are scaled by `Might.spellMult` once, then Art Power and critical strikes. "Before" is the economy of 20/12/2026 (`artGear` from x1.0 to x2.0, a pact-agnostic spell curve, no energy for a blow); "after" is the game now. Casts are the casts of the fight (averaged over the bloodlines of the pact).

| Level | Pact | spellMult before / after | Energy a blow | Art damage in the fight before / after | Weapon damage | Share of the weapon before / after | Casts after |
|---|---|---|---|---|---|---|---|
| 1 | Vampire | x1.30 / x2.00 | 6.40 | 122 / 778 | 1,495 | 8% / 52% | 39 |
| 1 | Werewolf | x1.30 / x2.23 | 7.00 | 101 / 689 | 1,882 | 5% / 37% | 41 |
| 1 | Hunter | x1.30 / x1.94 | 4.60 | 167 / 672 | 1,338 | 13% / 50% | 33 |
| 5 | Vampire | x1.51 / x2.24 | 6.31 | 136 / 947 | 1,767 | 8% / 54% | 46 |
| 5 | Werewolf | x1.51 / x2.48 | 7.13 | 157 / 1,101 | 2,206 | 7% / 50% | 49 |
| 5 | Hunter | x1.51 / x2.16 | 3.44 | 255 / 985 | 1,585 | 16% / 62% | 34 |
| 8 | Vampire | x1.79 / x2.56 | 6.24 | 217 / 1,216 | 2,541 | 9% / 48% | 52 |
| 8 | Werewolf | x1.79 / x2.81 | 7.23 | 227 / 1,407 | 3,025 | 8% / 47% | 55 |
| 8 | Hunter | x1.79 / x2.46 | 2.58 | 395 / 1,226 | 2,297 | 17% / 53% | 34 |
| 10 | Vampire | x1.91 / x2.70 | 6.20 | 272 / 1,368 | 2,674 | 10% / 51% | 52 |
| 10 | Werewolf | x1.91 / x2.95 | 7.30 | 265 / 1,585 | 3,171 | 8% / 50% | 57 |
| 10 | Hunter | x1.91 / x2.58 | 2.00 | 445 / 1,195 | 2,422 | 18% / 49% | 32 |
| 18 | Vampire | x2.44 / x3.25 | 5.24 | 486 / 2,183 | 4,423 | 11% / 49% | 55 |
| 18 | Werewolf | x2.44 / x3.54 | 6.54 | 486 / 2,586 | 5,053 | 10% / 51% | 62 |
| 18 | Hunter | x2.44 / x3.08 | 1.56 | 771 / 2,036 | 4,016 | 19% / 51% | 35 |
| 30 | Vampire | x3.38 / x4.18 | 3.80 | 1,021 / 3,564 | 7,013 | 15% / 51% | 47 |
| 30 | Werewolf | x3.38 / x4.50 | 5.40 | 971 / 3,933 | 7,881 | 12% / 50% | 58 |
| 30 | Hunter | x3.38 / x3.92 | 0.90 | 1,647 / 3,213 | 6,399 | 26% / 50% | 32 |
| 40 | Vampire | x4.15 / x4.88 | 3.17 | 1,830 / 6,366 | 11,738 | 16% / 54% | 54 |
| 40 | Werewolf | x4.15 / x5.23 | 4.57 | 1,719 / 6,670 | 12,828 | 13% / 52% | 66 |
| 40 | Hunter | x4.15 / x4.55 | 0.82 | 2,991 / 5,099 | 10,790 | 28% / 47% | 34 |
| 60 | Vampire | x5.67 / x6.27 | 1.90 | 3,158 / 8,425 | 16,667 | 19% / 51% | 49 |
| 60 | Werewolf | x5.67 / x6.68 | 2.90 | 2,923 / 8,972 | 17,975 | 16% / 50% | 58 |
| 60 | Hunter | x5.67 / x5.78 | 0.67 | 5,062 / 7,626 | 15,312 | 33% / 50% | 35 |
| 80 | Vampire | x7.18 / x7.65 | 1.15 | 7,703 / 14,770 | 29,131 | 26% / 51% | 44 |
| 80 | Werewolf | x7.18 / x8.10 | 1.45 | 7,148 / 15,122 | 30,466 | 23% / 50% | 53 |
| 80 | Hunter | x7.18 / x7.00 | 0.25 | 11,873 / 13,705 | 26,817 | 44% / 51% | 33 |
| 100 | Vampire | x8.54 / x8.94 | 1.20 | 9,591 / 17,475 | 35,745 | 27% / 49% | 47 |
| 100 | Werewolf | x8.54 / x9.44 | 1.60 | 8,491 / 18,596 | 37,017 | 23% / 50% | 58 |
| 100 | Hunter | x8.54 / x8.14 | 0.27 | 14,163 / 16,521 | 32,894 | 43% / 50% | 35 |

#### Lone enemies: a native at the cap against an Elite (level 30 and over)

Natives stop growing at level 30. Past it a share of the natives that spawn near a veteran are Elites, raised to the veteran's level and made x3 as tough and x1.4 as hard-hitting (`Might.ELITE_HP`, `ELITE_DMG`): 30% of them at level 100, none at 30 or under. Seconds to kill one and share of health lost, a Bruiser alone.

| Level | Pact | Native at the cap | Elite | Elite share of spawns |
|---|---|---|---|---|
| 30 | Vampire | 2.5 s, 0.0% | 2.5 s, 0.0% | 0% |
| 30 | Werewolf | 2.2 s, 0.0% | 2.2 s, 0.0% | 0% |
| 30 | Hunter | 2.7 s, 0.0% | 2.7 s, 0.0% | 0% |
| 50 | Vampire | 1.2 s, 0.0% | 7.7 s, 15.0% | 9% |
| 50 | Werewolf | 1.1 s, 0.0% | 7.1 s, 8.9% | 9% |
| 50 | Hunter | 1.3 s, 0.0% | 8.3 s, 11.2% | 9% |
| 70 | Vampire | 0.8 s, 0.0% | 7.4 s, 15.6% | 17% |
| 70 | Werewolf | 0.8 s, 0.0% | 7.1 s, 9.9% | 17% |
| 70 | Hunter | 0.9 s, 0.0% | 8.0 s, 11.6% | 17% |
| 100 | Vampire | 0.5 s, 0.0% | 7.7 s, 26.1% | 30% |
| 100 | Werewolf | 0.5 s, 0.0% | 7.5 s, 20.1% | 30% |
| 100 | Hunter | 0.5 s, 0.0% | 8.3 s, 19.7% | 30% |


Bands: fresh turned player kills a zombie in at most 2 hits and loses under 35% to four vanilla mobs while a mortal in iron loses more than twice that; an intended-level pack costs 10 to 80% of health; a boss at its level takes 60 to 150 s with margin x0.9 to x2.0; at +20 levels it takes under 78 percent of that time with a margin at least x1.25 the intended one; at -20 levels the margin is under x1.05 for every path; the three paths meet a boss within x1.35 of each other; a duel with a named enemy takes 6 to 120 s and costs at most 85% of health (the top rank at least 5%); any of the five builds beats the stage boss in 35 to 220 s with margin x0.8 to x3.2, the five within x2.0 of each other; four Bruisers take 45 to 100% of a solo Bruiser's time and are at least as safe; from level 8 the rotation of five arts delivers 42 to 62% of the weapon's damage in a 100 second boss fight (below it at least 25%): the pacing model's +50% is played, not assumed; a lone elite at level 50 to 100 costs 3 to 45% of health.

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

## Progression layer bands (22/12/2026, branch wt/rpg2)

Part of `python tools/might_sim.py --check` (through `tools/prog_sim.py`); the boss margin bands above (vampire 1.22 to 1.33, werewolf 1.35 to 1.55, hunter 1.22 to 1.36) are unchanged at Torment 0 with no doctrine.

| Band | Value | Measured |
|---|---|---|
| One doctrine option, margin ratio against none (any build, any pact) | x0.80 to x1.30 | x0.90 to x1.29 |
| Three doctrines (27 sets, five builds) | x0.65 to x1.65 | about x0.84 to x1.57 at level 80 |
| Paragon (all tracks at rank 10) plus resonance at the ceiling | at most x1.30 | x1.20 (Bruiser) to x1.26 (Caster) |
| Torment X at level 100, best build, margin against the stage boss | x0.45 to x3.2 | x0.57 to x0.60 (fights 290 to 330 s) |
| Torment tiers | each at most 0.985 times the margin of the tier below | holds |
| No option beaten for every build by a sibling of its tier | none | none |

Tuning lesson: regeneration is the strongest lever in the model (a build with none gains x3 to x4 on its margin from 0.6 to 1.0 a second), so doctrines give 0.1 to 0.15 a second at most.

## Bands added on 22/12/2026 (wt/verbs)

| Check | Band | Simulator |
|---|---|---|
| One verb, boss margin | x0.99 to x1.40 | `verb_sim.py` |
| Tier II plus tier III verb | x1.00 to x1.60 | `verb_sim.py` |
| One glyph / two glyphs, boss output | at most x1.20 / x1.35 | `verb_sim.py` |
| Guard spoke | -20 levels margin unchanged; no build strictly beats the Bruiser at 30 and 60 | `might_sim.py` |

Boss margins after the Guard spoke, stage boss, vampire / werewolf / hunter Bruiser: level 10 x1.43 / x1.78 / x1.35; 30 x1.70 / x1.96 / x1.65; 60 x1.62 / x1.77 / x1.60; 100 x1.85 / x1.94 / x1.90 (all five builds inside x0.8 to x3.2). The doctrine stats (now halved on verb tiers) times verb pair can stack to about x2.1 on margin in the best case; that product is not itself banded.
