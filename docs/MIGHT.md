# Might: the power fantasy (0.3.2, branch wt/might)

**Status.** Implemented: the Might module and its tests, the rebalance of enemies and bosses, the Power Level, the HUD pieces and the guide page; after the independent review (20/12/2026, second pass): no free heal on relog, a fair world level for groups, difficulty, boss parties, capped boss self-heals, lifesteal that works on virtual-health bosses, a Build-panel speed without the sprint, ranged enemies, raid packs and Nemesis duels in the model, the three paths within about x1.3 of each other, arts that grow with the pact. Observed: the combat model (`tools/might_sim.py`) and the compile, build and GameTests. **Not observed: nobody has played this in a real client yet.** The numbers are a ruler, not a promise.

## 1. What the owner asked

A player who becomes a vampire, a werewolf or a hunter must feel much stronger than a mortal at once, and keep feeling stronger as they grow, in the way the Dragon Ball mods make you feel it. The world must be rebalanced around that, so the new power does not turn every fight into nothing.

## 2. The design in one page

1. A **mortal is vanilla**. Nothing in `Might` touches a player without a pact.
2. **Turning is a jump.** At Blood Level 1 the pact already gives about twice a mortal's melee damage output, 8 to 14 more health, quicker blade and stride, armour, a damage ward and slow healing (table below). A fresh turned player kills a zombie in two hits or fewer and loses about 14 percent of its health to four vanilla mobs; a mortal in iron loses 90 percent.
3. **Growth is steady and visible.** Every Blood Level adds to damage (+3 percent of the base a level), health, armour, speed, regeneration, ward and critical chance; each stage adds a kicker. The Blood Web and gear come on top as before.
4. **The Power Level** is one number computed from those stats. It shows on the HUD, on the Blood Web sheet and in the threat word under the crosshair.
5. **The world rises**: raiders, bounty hunters, named enemies and the Overworld and Limiar horrors scale with the *fair level* of the bound players near them (section 6), eased by the vanilla difficulty. Gehena natives and bosses are fixed for the level that opens them (a boss gets more health for each other fighter) and were retuned with the model.

## 3. The gift table (`Might.GIFT`)

Each row is one pact: pairs of (at Blood Level 1, plus per level after the first) for melee damage multiplier, attack speed, maximum health, armour points, movement speed, regeneration a second, damage ward, critical chance, lifesteal, reach, toughness; then claws (flat damage), night damage bonus, critical damage bonus. Stage II adds +0.10 damage, +6 health and +1 armour; stage III twice that.

| | Vampire | Werewolf | Hunter |
|---|---|---|---|
| Identity | speed, lifesteal, strength at night | raw damage, health, claws, regeneration | reach, critical strikes, thick skin, ward against the two other kinds |
| Damage at level 1 / per level | x1.60 / +3.2% | x1.78 / +3.3% | x1.55 / +2.8% |
| Claws (flat) | +1 | +3 | +1 |
| Attack speed | +18% / +0.10% | +10% / +0.07% | +15% / +0.10% |
| Health | +10 / +0.50 | +12 / +0.50 | +9 / +0.44 |
| Armour | +1.0 / +0.045 | +2.0 / +0.06 | +3.5 / +0.10 |
| Ward | 6% / +0.12% | 7% / +0.10% | 14% / +0.16% |
| Speed | +12% / +0.11% | +7% / +0.07% | +3% / +0.04% |
| Regeneration a second | 0.25 / +0.008 | 0.45 / +0.018 | 0.20 / +0.006 |
| Critical chance | 4% / +0.06% | 3% / +0.04% | 9% / +0.10% |
| Lifesteal | 5% / +0.04% (at most 1.2% of max health a hit) | none | none |
| Reach | none | none | +0.6 / +0.01 (at most +2) |
| Also | +20% damage at night or in the dark; jump +0.06 | +15% damage below half health (`RAGE_BONUS`, `RAGE_BELOW`); step height +0.4; jump +0.10 | +25% critical damage; takes 15% less from vampire and werewolf kind (`KIN_TAKE`) |

Ceilings (`Might.CAP_*`) keep any sum inside the game: movement +32%, ward 45%, attack speed +55%, critical 45%, lifesteal 20%, reach +2. No blow of a monster takes more than 40% of the player's maximum health (`Might.MOB_HIT_CAP`, like `Dread.HIT_CAP`). Fall damage is halved for every bound player. Lifesteal heals at most 1.2% of the maximum health a hit (`STEAL_HIT_CAP`) and reads the blow a boss with virtual health really took (before its tough skin), so it works on bosses too.

**Health on relog.** Attribute modifiers are transient: on a login the game clamps health to the bare 20 and the first `apply` used to heal the whole gift (a level-100 werewolf reconnecting got a free full heal). Now the character saves its health *fraction* (`hpf` in the noctis tag, written once a second and on logout) and the first `apply` of a new body restores that fraction; later `apply` calls (a level, a stage or a new pact) heal exactly the hearts they add. Death forgets the fraction (the respawn is whole). A body in the settled set is a body whose modifiers were written since it loaded; a relog, a clone and an End return make a new one.

## 4. The Power Level

`Might.rating(Stats)` = `50 x sqrt(damage a second x effective health)`. Damage a second is hit x swings a second x critical share. Effective health is health divided by what armour (the vanilla formula, against a reference hit of 8) and the ward let through, times a little for lifesteal and regeneration. The square root makes the number scale like a person feels it: double both and the number doubles. A player is rated on a **reference iron sword**, not on the item in hand, so the number does not jump when you swap weapons; the sheet shows the real damage a hit.

| Tier | Starts at | Title | Reached by (Bruiser Web, gear of the level) |
|---|---|---|---|
| 0 | 0 | Mortal | a mortal in iron is about 1,000 |
| 1 | 1,400 | Awakened | turning: 2,300 to 2,800 in the first gear (the model, section 7) |
| 2 | 4,200 | Bloodbound | Blood Level 10 |
| 3 | 9,500 | Dread | Blood Level 30 |
| 4 | 19,000 | Calamity | Blood Level 65 to 70 |
| 5 | 30,000 | Mythic | the cap, with a fully invested Web |

The server builds a `MightNet.Pulse` (about 40 bytes) when something changes or every five seconds. It carries the level, the number and tier, the sheet (health, damage a hit, swings a second, speed, damage taken less, critical, lifesteal, regeneration) and the creature in sight with its number and how it reads: **harmless** (below 0.2 of yours), **weaker** (below 0.7), **even** (below 1.3), **stronger** (below 2.2), **far stronger**. Bosses read through the boss tables with a 1.6 presence factor (they have phases and adds). The client draws everything; bosses' real health is virtual, so only the server knows it.

Client parts (each has a switch in the common config, `mightHud`, `mightAura`, `mightThreat`): the readout at the top left corner of the screen (title, number, five tier pips); the flash and sound at a new Blood Level (white wash) and at a new tier (tier colour and the title in the centre); the aura (dust of the pact's colour: one grain every 8 ticks at tier 1, every 6 at tier 2, two every 4 ticks at tiers 3 and 4, three at tier 5, so at most 15 particles a second, plus a pulse of end-rod light every two seconds at tier 5); the threat word and number under the crosshair; and four lines in the **Build** panel of the Blood Web screen. Only the local player has the aura (other players' tiers are not known to a client). The three config switches live in the common config: the server's copy of `mightThreat` also decides whether the server scans for the creature in sight at all. The readout, the threat text and the flash text are cached and rebuilt only when their numbers change; the readout is a plate of 17 pixels with five 5 by 2 pip bars under the title.

**The speed shown.** The Build panel speed is the walking speed of a mortal (100) times the base and the modifiers that carry the namespace `noctis` (this module, the Blood, the Web, accessories): sprinting, potions and item runes are left out, so the number does not move while running (`Might.stridePercent`, tested).

Captured with the preview client (`-PnoctisPreview -PnoctisShowcase=might`, `MightShowcase.java`, never shipped): [werewolf, Blood Level 100, Bruiser Web](gallery/might-hud-werewolf-L100.png) (readout top left, aura at tier 5), [hunter at the cap](gallery/might-hud-hunter-L100.png), [the threat word on an iron golem](gallery/might-threat-vampire-L100.png), [the Build panel at the cap](gallery/might-build-werewolf-L100.png) and [at level 1](gallery/might-build-vampire-L1.png). Seen in them (recaptured after the review fixes): the aura is visible but modest from the front, the first-person aura was hidden because the grains sat in front of the camera, the plate of the readout now keeps its five pip bars clear of the title and the threat word sits on a dark plate so it reads on grass; the speed line of the Build panel says 141 percent for the werewolf at the cap (Might stride, the Web and the form: sprinting is no longer counted, the first capture said 169) and 112 percent for a vampire at level 1.

## 5. Spells: Might owns the scaling

**Rule: the strength of an art comes only from `Might.spellMult`, and it is applied exactly once, in `Spellcraft.powerMult`.** `Might.spellMult(ServerPlayer)` returns exactly 1.0 for a mortal and, for a bound player, `(1 + gift.dmg(pact, level, stage)) x artGear(level)` (22/12/2026). The first factor is **the pact's own melee multiplier** (it was a pact-agnostic `1.30 + 0.028 x (level - 1) + 0.10 x (stage - 1)`), so a werewolf's arts keep pace with its claws and a hunter's with its lighter blow. **`artGear`** now runs `ART_LEVEL` 1, 18, 40, 70, 100 against `ART_GEAR` **1.25, 1.45, 1.60, 1.75, 1.80** (it was 1.0 to 2.0): a gentler climb that opens higher, because an art at level 10 dealt less than one swing. The multiplier is x2.00 / x2.23 / x1.94 at level 1 and x8.94 / x9.44 / x8.14 at level 100 (vampire / werewolf / hunter; under 10, tested).

**Arts rotation (22/12/2026).** The pacing model credited the arts with +50 percent of the weapon, flat. `tools/might_sim.py` now plays that: five arts (the four damaging innate powers and the bloodline arts unlocked at the level, the five that pay most an energy) in an energy-limited rotation beside the weapon, tick by tick, with the pool, the trickle of the pact and the gear, the global lock, each cooldown and the per-hit cap. The old economy delivered **5 to 13 percent of the weapon at level 1 to 10, 12 to 26 at level 30 and 23 to 43 at the cap** (a Bruiser, BALANCE.md "Arts rotation"); it was a burst tool until level 60. Two levers changed it: the `spellMult` above and **the flow**: **every blow of a blade or a missile on a hostile creature feeds the arts** (`Might.feed`, `FLOW_HIT` by pact and level, `blowEnergy`; before this `GearEnergy.energyOnHit` existed and was tested but nothing called it, so "energy per hit" on rings and armour was dead text). Half of the table is free (`FLOW_BARE`), the gear's energy per hit adds the rest up to the table. The werewolf feeds on its violence (7.0 a blow at level 1, 1.6 at the cap), the vampire on spilled blood (6.4 to 1.2), the hunter on discipline (4.6 to 0.27: its energy is time, 14 a minute and gear). Spells never feed themselves, animals and armour stands never pay, nothing to a mortal. Result: **the rotation delivers 47 to 54 percent of the weapon from level 5 to 100 for every pact** (band 42 to 62; 37 for a werewolf at level 1, which cannot spend faster than its cooldowns allow), 33 to 58 casts in 100 seconds, and the pacing model's x1.5 is now true. The boss margins moved by under 0.04 (vampire 1.22 to 1.33, werewolf 1.35 to 1.55, hunter 1.22 to 1.36).

- **The per-hit floor grows with the caster.** `Spellcraft.hit` capped one hit at `max(40, a quarter of the target's health)`; at x8 an art hit for 40 against an ordinary 140 health native, a third of a sword blow. The floor is now `hitFloor(mult) = 40 x max(1, mult / 2)`, at most 200 (a quarter of a 1024 bar is 256, so no boss is ever one-shot).
- **Night strength and rage are for the blade.** `Might.outgoing` multiplied by the night strength (+20 percent for a vampire in the dark) and the werewolf's rage whenever the direct entity was the player, and a spell is dealt as `indirectMagic(p, p)`, whose direct entity is the player too: a vampire's arts were x1.2 at night and a wounded werewolf's x1.15. It now requires the damage type to be a player attack; the sim never counted that bonus.

- The spells branch (`Spellcraft.powerHook`, default 1.0f) is wired by the integrator to `Might.spellMult(p)`. `Spellcraft.levelMult` (+0.5 percent a Blood Level) is being removed from the spells so that nothing scales twice; until it is removed a spell would be about x1.5 too strong at the cap. The Blood Web's Art Power stat still applies in `Web.outgoing` on top (the build's choice, not the level's).
- The legacy bloodline arts (`Bloodline.art`, reached from `Bloodline.use`, the Alchemy sigils and `Arts` line 493) deal every hit with `Spellcraft.legacyHit(p, m, base, line)`: the same hit method as every other spell (element of the house, combos, half armour, per-hit cap, hit budget) and the one scaling point. They pass the **unscaled** base (Vesper 6, Strigoi 4, Lilin 9, Draugr 8, Dawn 7, the Arcanum 6 a target, the silver pellets 3 each and the Gunwarden 12) and never multiply it; the former helper `Bloodline.artDmg` multiplied by `Might.spellMult` and so would have counted twice once the hit method scaled too. A mortal (the sigil items work for anyone) keeps the base. `SpellTest` section 10 checks that the damage is scaled exactly once. Details: [POWERS.md](POWERS.md) 1.3.
- **Nightblade without a target** (it used to say "No target in sight." and do nothing): a dash strike forward, six blocks, cutting whatever stands in the line for a `legacyHit` of base 6 and keeping the ambush window; with a target it still steps behind it.

## 6. The world rebalance

All numbers come from `python tools/might_sim.py --solve` and are checked with `--check`. The model is in [BALANCE.md](BALANCE.md) (generated block) with the before and after.

| What | Where | Before | After |
|---|---|---|---|
| Gehena health by depth (outer, far, deep) | `Fiends.Kind.maxHealth` and `Fiend.finalizeSpawn` | x8, x12, x16 | x30, x34, x44 (health above 1024 is virtual, see below) |
| Gehena damage by depth | `Fiends.Kind.bite` | x4, x5, x6 | x5.5, x5.8, x8 |
| Overworld and Limiar horrors | `Might.zoneBody` on spawn | fixed | rise with the fair level of the players near, up to level 30 (x3.2 health at 10, x7 at 30) |
| Raiders, bounty hunters, garrisons, raid bodies | `Clans.spawn`, `RaidForces.spawn` | fixed (vanilla Vindicator, Pillager, Illusioner and the raid roster) | rise with the fair level, eased by `RAID_EASE` 0.4 (the first pass had 0.6, which made a raid pack of seven cost 100 to 180 percent of a player's health in the new model) |
| Named enemies (Nemesis bodies) | `NemesisBody.dress` | `30 x rank health` | the same, raised by `NEMESIS_HP_EASE` 5 on health and `NEMESIS_DMG_EASE` 0.57 on damage (the zone rises in damage faster than a lone body can threaten a player who heals through lifesteal and regeneration, so health carries the duel) |
| Elders, Trials, Vharn, Nyx, Seraph, Gehena Elders | `Dread.KINDS` health, `Dread.DAMAGE` | 420 to 4,200 health, x0.9 to x2.3 | 2,250 to 58,750 health, x0.75 to x1.5 |
| Sovereigns and Kings | `Sovereigns` | 820 to 3,200 health, slam x2.2 and x2.6 | 8,800 and 40,600 health, slam x1.3 and x1.35 |
| One blow on a boss | `Dread.HURT_CAP` | 80 | 600 (then scaled by the virtual health) |
| Blood XP of a kill | `Web.kill` reads `Might.xpHealth` | half the health | half the health the body had before the world rose, so the road to level 100 (28.7 hours at six kills a minute) is unchanged |

### 6.1 Who the world rises for (the fair level)

The first version used the highest-level bound player within 128 blocks: a level-1 friend beside a level-40 player met monsters made for level 40 (x12 health). Now `Might.fairLevel`: the **weighted mean** of the Blood Levels of every bound, non-spectating player within 128 blocks (weight 1 within 64 blocks, 0.5 beyond), **never more than `FAIR_MARGIN` = 10 levels above the lowest**. Alone it is your own level; two equals meet their level; a level-1 friend with a level-40 player gives 11 (not 40); adding a lower player never raises it (tested over a grid). The price is honest: the veteran meets weaker natives while a newcomer is in the party. The body keeps the level it was raised at (one tag, `mightZone`), so a body that spawned for the party does not change if someone leaves. Natives still stop at `NATIVE_CAP` 30.

### 6.2 Vanilla difficulty

The rise is **on top of** vanilla, not instead of it. Vanilla keeps its own multiplier on every blow that scales with difficulty (easy about half, hard x1.5; it applies to the raised damage too) and none on health. Might adds one rule, `Might.difficultyEase`, applied to the *rise* in `zoneBody` (health and damage both): **peaceful 0** (hostile bodies do not exist; nothing is raised), **easy 0.75** of the rise, **normal and hard 1.0**. The Gehena depth multipliers and the bosses are fixed and do not read the difficulty (the vanilla damage rule still applies to their blows). Tested on a zombie at level 30: peaceful 20 health, easy 110, normal and hard 140.

### 6.3 Parties and bosses

A boss has the health it has for one player. For each **other** bound, living, non-spectating player within 48 blocks of it the boss takes 60 percent less of each blow's share, up to five fighters (`Might.partyFactor`: x1.0, 1.6, 2.2, 2.8, 3.4): it is applied where the 1024 bar is converted (`Dread.Boss.hurtServer`, `Sovereigns.tough`). Two players kill a boss in about 1.25 times the time one would, not half of it. Boss damage does not change with the party. The sim plays one player; a party is the same fight with more health.

### 6.4 Self-heals of bosses

Boss heals were written as points of the 1024 bar, but a boss with 58,750 health takes only 1/57 of every blow on that bar, so a `heal(8)` was worth 456 points of damage. Fight heals (`Dread.Boss`: a thorn strike 5 and a drain 8; the Sovereign slam 6) now go through `Might.healBoss`: **a body with more than 1024 health heals at most a thousandth of its bar (1.02) per event**, others as before. Resting heals (4 a second with no target) are unchanged: the Elder walks back to full while nobody fights it. Fiends are untouched (their virtual health is a few times the bar at most, and their own heals are 1 to 4).

**Virtual health.** The game limits a maximum health to 1024. A body with more carries the number in the persistent tag `virtualHp` and takes `1024 / virtualHp` of every blow (`Sovereigns.tough`, also used by `Dread.Boss`). `Might.setHealth` writes both. Boss health bars show the 1024 attribute.

### 6.5 Elites: a lone enemy is no longer harmless (21/12/2026)

Natives stop growing at `NATIVE_CAP` 30, so a level 100 build kills a lone native in half a second and takes no damage. `Fiends.finalizeSpawn` now also calls `Might.elite(mob, nearestLevel, roll)`: past the cap the chance of an Elite is `eliteChance(level)`, zero up to level 30 and growing linearly to `ELITE_MAX_CHANCE` 30 percent at level 100 (9 percent at 50, 17 at 70). An Elite is rezoned to the veteran's level, has `ELITE_HP` x3 the health and `ELITE_DMG` x1.4 the damage, carries the tag `mightElite`, is named "Elite <name>" (translatable) and gives the same Blood XP as the native. It never becomes an Elite twice. In the simulation a level 100 build needs 7.5 to 8.3 seconds and loses 20 to 26 percent of its health to one (a native: 0.5 seconds, nothing); at 50 to 70 it loses 9 to 16 percent. The band is 3 to 45 percent, and the share of spawns is the cap above, so most bodies stay easy and a few matter. To test in game: spawn zombies next to a level 60 or higher player (`/noctis` level commands) and look for the name; unobserved so far.

## 7. Bands the model holds (`tools/might_sim.py --check`)

- A fresh turned player kills a zombie in at most two hits and loses under 35 percent to four vanilla mobs while a mortal in iron loses more than twice that (measured: 1.2 to 1.8 hits, 10 to 13 percent against 90).
- A pack at the intended level costs 10 to 80 percent of health (measured: 20 to 55 percent for the Overworld horrors, 25 to 75 for Gehena packs). Natives with the SHOOT trick (the Crypt Archer, Rose Widow, Glass Heron and Crystal Scorpion) kite.
- **Ranged enemies** (archers and mystics): a ranged foe retreats at 3.2 blocks a second, the player sprints at 5.6 times the speed of the path, closes a 5 block gap and gets 3 seconds of contact (+1 second a block of reach) before the foe breaks away again. Packs of 3 to 4 cost 28 to 51 percent of health (hunter the most, werewolf the least).
- **Raid packs** (shield walls, archers, a mystic, a flanker and a champion at health x2.8, damage x1.3; three bodies at level 1, all six from level 24): 37 to 78 percent of health at the intended level, every path.
- **Nemesis duels** (rank 1 at level 10 to rank 6 at level 100): 6 to 120 seconds and at most 85 percent of health; the top rank must cost at least 5 percent (measured 85, 28 and 56 percent for vampire, werewolf, hunter). Mid ranks cost almost nothing to a build that lifesteals and regenerates (0 to 10 percent): the model has no Nemesis traits, which are what make the real duel.
- **Five builds** (Bruiser, Caster, Dodger, Tank, Hybrid) against the stage boss at levels 10, 30, 60 and 100: 35 to 220 seconds, margin 0.8 to 3.2, at most x2.0 apart. **Parties** of four Bruisers need 0.45 to 1.0 of the solo time. **Arts** deliver at least 12 percent of the weapon damage of a 100 second fight. **Elites** cost a level 50 to 100 build 3 to 45 percent of its health.
- A boss at its intended level takes 60 to 150 seconds with survival over fight time between 0.95 and 2.4 (measured 1.20 to 1.59).
- At 20 levels over, the fight takes at most 78 percent of that time and the margin is at least 1.25 times the intended one.
- At 20 levels under (in the gear of the boss's level), the margin is below 1.05 **for each of the three paths**.
- **Path balance**: the three paths meet each boss with margins within x1.35 of each other (aim about x1.2). Measured: vampire 1.25 to 1.32, werewolf 1.39 to 1.59, hunter 1.20 to 1.34; the widest spread is x1.32 (the early Trials, where the werewolf's health and claws count most), the narrowest x1.05.
- Model additions that carry the path identities: the vampire's night strength counts as half a fight (`NIGHT_SHARE` 0.5), the werewolf's rage as 30 percent of one (`RAGE_SHARE` 0.3), the hunter's 15 percent less from vampire and werewolf kind as the share of such natives in a pack (the two feral natives of the Overworld; bosses are not marked as kin). The cap on a monster's blow (0.40), the rage, the kin factor, the margin, the party step and the heal share are read from `Might.java` by regular expression, so the simulator and the game cannot drift.

How the vampire was tuned (first pass: x1.03 to x1.09 against the werewolf's x1.43 to x1.62): the gift table gained health and damage (damage x1.60 and +3.2 percent a level, health +10 and +0.50), the werewolf gave back a little (x1.78 and +3.3 percent, health +12 and +0.50), the hunter gained a little (x1.55 and +2.8 percent, health +9 and +0.44), lifesteal was made to work on bosses (it read the sliver on the 1024 bar before), and the model counts night strength and rage. The lifesteal term of pack fights was also corrected: it paid one heal per `health / hit` instead of one per swing, which overpaid every path by the crit and Web factor.

Weak spots, honest (updated 22/12/2026): the model now plays five builds per pact (Bruiser, Caster, Dodger, Tank, Hybrid, two Web spokes each) alone and in parties of one to four, with an arts check and a lone-enemy table (BALANCE.md). At the cap every build owns the whole Web, so they converge (the Dodger is slower because the bow of its web counts for less); at levels 30 and 60 the Tank is the slowest (128 to 154 seconds) and the Hybrid the fastest, all inside the bands. **The arts are an engine now (22/12/2026, section 5)**: the rotation of five arts delivers 47 to 54 percent of the weapon damage of a 100 second fight at every level from 5 to 100, so the pacing model's `ARTS_FACTOR` 1.5 holds. The rotation model is still an average over the bloodlines and a single target: area arts and the bloodline's own mods are not credited, the casts are perfectly timed, and **no one has felt the flow in a live world** (the energy a blow feeds is fitted to the model, not played). **Lone enemies** used to be harmless to a high-level build; now past level 30 a share of the natives that spawn near a veteran are **Elites** (see 6.5). The Hollow Seraph at 20 levels over is only 10 levels over (the cap). Nobody has felt any of it in a live world.

## 8. How to tune

1. Edit `Might.GIFT`, `ZONE_*`, `Fiends` multipliers, `Dread.KINDS` health and `Dread.DAMAGE` or the `Sovereigns` formulas.
2. `python tools/might_sim.py --check` must print nothing; `--solve` prints what the tables should be for the target seconds and margin; `--report` rewrites the generated block of BALANCE.md.
3. `python tools/pacing_sim.py --check` must stay green (it uses the same player model; Blood XP is paid on the health before the rise).
4. `MightTest` (run inside `PactTest`) checks the formulas, the caps and the modifiers on a real mock player.

## 9. Files

New: `Might.java` (formulas and game loop), `MightNet.java` (payload), `MightClient.java` (HUD, aura, flash, threat), `tools/might_sim.py`, `MightTest.java`. Edited: `Bloodline` (every legacy art damage through `Spellcraft.legacyHit`, the Nightblade dash), `Web` (two lines for critical hooks, one for XP), `Fiends`, `Dread` (boss heals, party), `Sovereigns` (boss heals, party), `Clans`, `RaidForces`, `NemesisBody` (Nemesis eases), `Noctis` (init and the awakening), `Ledger` (registrar 14), `NoctisClient` (three lines), `WebScreen` (the sheet lines), `Config`, `tools/pacing_sim.py`.

## 10. The Depth round (22/12/2026, branch wt/rpg2)

The progression layer adds to the Web's totals and never replaces them: `Web.stat` adds `Progress.bonus` (doctrines, Paragon, resonance; a take stops at zero) and `Might.stats` reads the same vector, so the Power Level sees it. Torment enters through three places that already scale the world: `zoneBody` (monsters), `partyFactor` (bosses, with the lowest Torment of the bound players near the boss) and `incoming` (the blows a player takes from creatures). Doctrines are balanced in `tools/prog_sim.py`: one option moves a boss margin by x0.80 to x1.30 at most, and the Paragon plus resonance ceilings by at most x1.30. The Power Level of three doctrines against none is checked in `DepthTest` (under a quarter). Details: docs/PROGRESSION.md "Depth round".

## The Guard spoke: Warded Plate and Grit (22/12/2026)

`Bulwark.java`. The vanilla armour attribute stops at 30 and does nothing against magic, so a Guard lean was strictly beaten by Might with Arcana. While the Guard spoke is deeper than the Arcana spoke (or complete, 29 nodes) the nodes above 6 wake two rules, full at 20 nodes:

- **Warded Plate**: blows that ignore armour are cut by armour x 0.45%, at most 13.5%.
- **Grit**: each blow taken from a creature adds a stack for 6 s (max 5), each +3% damage dealt.

Neither holds against a foe more than 10 Blood Levels above the player (so the -20 levels band stays). Simulated stage bosses (`might_sim.py`), Bruiser against Hybrid margins: level 30 x1.70/x1.66, x1.96/x1.91, x1.65/x1.62 (vampire, werewolf, hunter); level 60 x1.62/x1.59, x1.77/x1.74, x1.60/x1.57. At level 100 every build owns the whole Web and they tie, as before.
