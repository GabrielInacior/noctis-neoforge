# Balance and road map (0.3.2)

Blood XP needed per level is `25 + 9L + 0.55 L²`. Points: `3 + L + L/2`, 153 at level 100. Renown (kill count) opens nothing any more: **Blood Level** is the single gate, and every boss is tuned for the level that opens it.

| Level | Blood XP in total | Unlocks |
|---|---|---|
| 2 | 34 | **First Steps**: Altars give Seals; the Pilgrim Key can be used |
| 6 | 287 | **Trials**: Trial rites open (hp 420-480, recommended level 8) |
| 8 | 499 | **Stage II**: needs one Trial win |
| 18 | 2,773 | **Elders**: the three faction elders (hp 900-1050) |
| 28 | 7,872 | **Stage III**: the three Sovereigns of the Threshold, then Stage III |
| 40 | 19,269 | **Vharn**: Rite of Cinders in the Nether (hp 2100) |
| 50 | 34,455 | **Nyx**: Rite of the Void in the End (hp 2600) |
| 55 | 44,359 | **Gehena**: the Crimson Gate opens (key attuned by Vharn and Nyx) |
| 70 | 84,962 | **Kings**: the three royal houses of Gehena |
| 90 | 169,649 | **Seraph**: Rite of Ascension: the Hollow Seraph (hp 4200) |
| 100 | 227,560 | **Maximum**:  |

## Where the XP comes from

Kill XP is half the victim's health (minimum 3). Every boss pays x1.5 of that, which is about one level at the level it was made for. Eclipsed monsters pay double.

Each dimension pays full while the player is inside its level window and fades to a quarter after it, so the road keeps leading outward:

| Dimension | Full pay until | Fades to 25% at | Multiplier |
|---|---|---|---|
| Overworld | 18 | 40 | x1 |
| Nether | 25 | 60 | x1.5 |
| End | 40 | 75 | x2 |
| Gehena | flat | | x0.4 |

## Monster strength

`Fiends.java` lists Overworld values (made for levels 1-30). Gehena multiplies them by depth: outer lands x8 health and x4 damage, far lands x12 and x5, deepest caves and catacombs x16 and x6. A Gehena kill counts for 40 percent, so it is worth about 50 to 100 XP: 30 to 45 kills per level at level 55.

## Bosses

Health above the game limit of 1024 is virtual: incoming damage shrinks by the same ratio (`Dread.hurtServer`, `Sovereigns.tough`). Damage multipliers rise with the level each boss is made for.

| Boss | Level | Health | Damage |
|---|---|---|---|
| Trials (Gorged One, Fenrath, Kael) | 8 | 420-480 | x0.9-0.95 |
| Elders (Maren, Hrodulf, Aldric) | 18 | 900-1050 | x1.6-1.8 |
| Sovereigns of the Threshold | 28 | 820-940 | x2.2 |
| Vharn | 40 | 2100 | x2.6 |
| Nyx | 50 | 2600 | x3.1 |
| Kings of Gehena | 70 | 2900-3200 | x5 |
| Hollow Seraph | 90 | 4200 | x4.2 |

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
