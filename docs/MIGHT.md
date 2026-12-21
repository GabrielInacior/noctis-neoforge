# Might: the power fantasy (0.3.2, branch wt/might)

**Status.** Implemented: the Might module and its tests, the rebalance of enemies and bosses, the Power Level, the HUD pieces and the guide page. Observed: the combat model (`tools/might_sim.py`) and the compile, build and GameTests. **Not observed: nobody has played this in a real client yet.** The numbers are a ruler, not a promise.

## 1. What the owner asked

A player who becomes a vampire, a werewolf or a hunter must feel much stronger than a mortal at once, and keep feeling stronger as they grow, in the way the Dragon Ball mods make you feel it. The world must be rebalanced around that, so the new power does not turn every fight into nothing.

## 2. The design in one page

1. A **mortal is vanilla**. Nothing in `Might` touches a player without a pact.
2. **Turning is a jump.** At Blood Level 1 the pact already gives about twice a mortal's melee damage output, 8 to 14 more health, quicker blade and stride, armour, a damage ward and slow healing (table below). A fresh turned player kills a zombie in two hits or fewer and loses about 14 percent of its health to four vanilla mobs; a mortal in iron loses 90 percent.
3. **Growth is steady and visible.** Every Blood Level adds to damage (+3 percent of the base a level), health, armour, speed, regeneration, ward and critical chance; each stage adds a kicker. The Blood Web and gear come on top as before.
4. **The Power Level** is one number computed from those stats. It shows on the HUD, on the Blood Web sheet and in the threat word under the crosshair.
5. **The world rises**: raiders, bounty hunters, named enemies and the Overworld and Limiar horrors scale with the strongest bound player near them. Gehena natives and bosses are fixed for the level that opens them and were retuned with the model.

## 3. The gift table (`Might.GIFT`)

Each row is one pact: pairs of (at Blood Level 1, plus per level after the first) for melee damage multiplier, attack speed, maximum health, armour points, movement speed, regeneration a second, damage ward, critical chance, lifesteal, reach, toughness; then claws (flat damage), night damage bonus, critical damage bonus. Stage II adds +0.10 damage, +6 health and +1 armour; stage III twice that.

| | Vampire | Werewolf | Hunter |
|---|---|---|---|
| Identity | speed, lifesteal, strength at night | raw damage, health, claws, regeneration | reach, critical strikes, thick skin, ward against the two other kinds |
| Damage at level 1 / per level | x1.55 / +3.0% | x1.80 / +3.4% | x1.52 / +2.7% |
| Claws (flat) | +1 | +3 | +1 |
| Attack speed | +18% / +0.10% | +10% / +0.07% | +15% / +0.10% |
| Health | +8 / +0.45 | +14 / +0.55 | +8 / +0.42 |
| Armour | +1.0 / +0.045 | +2.0 / +0.06 | +3.5 / +0.10 |
| Ward | 6% / +0.12% | 7% / +0.10% | 14% / +0.16% |
| Speed | +12% / +0.11% | +7% / +0.07% | +3% / +0.04% |
| Regeneration a second | 0.25 / +0.008 | 0.45 / +0.018 | 0.20 / +0.006 |
| Critical chance | 4% / +0.06% | 3% / +0.04% | 9% / +0.10% |
| Lifesteal | 5% / +0.04% (at most 1.2% of max health a hit) | none | none |
| Reach | none | none | +0.6 / +0.01 (at most +2) |
| Also | +20% damage at night or in the dark; jump +0.06 | +15% damage below half health; step height +0.4; jump +0.10 | +25% critical damage; takes 15% less from vampire and werewolf kind |

Ceilings (`Might.CAP_*`) keep any sum inside the game: movement +32%, ward 45%, attack speed +55%, critical 45%, lifesteal 20%, reach +2. No blow of a monster takes more than 40% of the player's maximum health (`Might.MOB_HIT_CAP`, like `Dread.HIT_CAP`). Fall damage is halved for every bound player.

## 4. The Power Level

`Might.rating(Stats)` = `50 x sqrt(damage a second x effective health)`. Damage a second is hit x swings a second x critical share. Effective health is health divided by what armour (the vanilla formula, against a reference hit of 8) and the ward let through, times a little for lifesteal and regeneration. The square root makes the number scale like a person feels it: double both and the number doubles. A player is rated on a **reference iron sword**, not on the item in hand, so the number does not jump when you swap weapons; the sheet shows the real damage a hit.

| Tier | Starts at | Title | Reached by (Bruiser Web, gear of the level) |
|---|---|---|---|
| 0 | 0 | Mortal | a mortal in iron is about 1,000 |
| 1 | 1,400 | Awakened | turning: about 1,550 with no armour at all, 2,200 to 2,900 in the first gear |
| 2 | 4,200 | Bloodbound | Blood Level 10 |
| 3 | 9,500 | Dread | Blood Level 30 |
| 4 | 19,000 | Calamity | Blood Level 65 to 70 |
| 5 | 30,000 | Mythic | the cap, with a fully invested Web |

The server builds a `MightNet.Pulse` (about 40 bytes) when something changes or every five seconds. It carries the level, the number and tier, the sheet (health, damage a hit, swings a second, speed, damage taken less, critical, lifesteal, regeneration) and the creature in sight with its number and how it reads: **harmless** (below 0.2 of yours), **weaker** (below 0.7), **even** (below 1.3), **stronger** (below 2.2), **far stronger**. Bosses read through the boss tables with a 1.6 presence factor (they have phases and adds). The client draws everything; bosses' real health is virtual, so only the server knows it.

Client parts (each has a switch in the common config, `mightHud`, `mightAura`, `mightThreat`): the readout at the top left corner of the screen (title, number, five tier pips); the flash and sound at a new Blood Level (white wash) and at a new tier (tier colour and the title in the centre); the aura (dust of the pact's colour: one grain every 8 ticks at tier 1, every 6 at tier 2, two every 4 ticks at tiers 3 and 4, three at tier 5, so at most 15 particles a second, plus a pulse of end-rod light every two seconds at tier 5); the threat word and number under the crosshair; and four lines in the **Build** panel of the Blood Web screen. Only the local player has the aura (other players' tiers are not known to a client).

Captured with the preview client (`-PnoctisPreview -PnoctisShowcase=might`, `MightShowcase.java`, never shipped): [werewolf, Blood Level 100, Bruiser Web](gallery/might-hud-werewolf-L100.png) (readout top left, aura at tier 5), [hunter at the cap](gallery/might-hud-hunter-L100.png), [the threat word on an iron golem](gallery/might-threat-vampire-L100.png), [the Build panel at the cap](gallery/might-build-werewolf-L100.png) and [at level 1](gallery/might-build-vampire-L1.png). Seen in them: the aura is visible but modest from the front, the first-person aura was hidden because the grains sat in front of the camera, and a stacked movement speed of 169 percent for the werewolf at the cap (Might stride, the Web and the pact's form) that the model does not rate and a person should feel.

## 5. Wiring for the spells branch

`Might.spellMult(ServerPlayer)` returns 1.0 for a mortal and `1 + 0.30 + 0.028 x (level - 1) + 0.10 x (stage - 1)` for a bound player (1.30 at level 1, 4.27 at level 100 in stage III). `Might.powerLevel(ServerPlayer)` gives the number. In `Spellcraft.powerMult(ServerPlayer)`, whose default is 1.0f, return `Might.spellMult(p)` (or multiply by it). Nothing in `Powers.java` or `Arts.java` was touched. The Blood Web's Art Power stat still applies in `Web.outgoing`; `spellMult` is the base growth that keeps arts in step with the blade, and the sim's "x1.5 for arts" assumes it.

## 6. The world rebalance

All numbers come from `python tools/might_sim.py --solve` and are checked with `--check`. The model is in [BALANCE.md](BALANCE.md) (generated block) with the before and after.

| What | Where | Before | After |
|---|---|---|---|
| Gehena health by depth (outer, far, deep) | `Fiends.Kind.maxHealth` and `Fiend.finalizeSpawn` | x8, x12, x16 | x30, x34, x44 (health above 1024 is virtual, see below) |
| Gehena damage by depth | `Fiends.Kind.bite` | x4, x5, x6 | x5.5, x5.8, x8 |
| Overworld and Limiar horrors | `Might.zoneBody` on spawn | fixed | rise with the nearest bound player up to level 30 (x3.2 health at 10, x7 at 30) |
| Raiders, bounty hunters, garrisons, raid bodies | `Clans.spawn`, `RaidForces.spawn` | fixed (vanilla Vindicator, Pillager, Illusioner and the raid roster) | rise with the player, eased by 0.6 (they come in numbers) |
| Named enemies (Nemesis bodies) | `NemesisBody.dress` | `30 x rank health` | the same, raised like a raider |
| Elders, Trials, Vharn, Nyx, Seraph, Gehena Elders | `Dread.KINDS` health, `Dread.DAMAGE` | 420 to 4,200 health, x0.9 to x2.3 | 2,250 to 58,750 health, x0.75 to x1.5 |
| Sovereigns and Kings | `Sovereigns` | 820 to 3,200 health, slam x2.2 and x2.6 | 8,800 and 40,600 health, slam x1.3 and x1.35 |
| One blow on a boss | `Dread.HURT_CAP` | 80 | 600 (then scaled by the virtual health) |
| Blood XP of a kill | `Web.kill` reads `Might.xpHealth` | half the health | half the health the body had before the world rose, so the road to level 100 (28.7 hours at six kills a minute) is unchanged |

**Virtual health.** The game limits a maximum health to 1024. A body with more carries the number in the persistent tag `virtualHp` and takes `1024 / virtualHp` of every blow (`Sovereigns.tough`, also used by `Dread.Boss`). `Might.setHealth` writes both. Boss health bars show the 1024 attribute.

## 7. Bands the model holds (`tools/might_sim.py --check`)

- A fresh turned player kills a zombie in at most two hits and loses under 35 percent to four vanilla mobs while a mortal in iron loses more than twice that.
- A pack at the intended level costs 10 to 80 percent of health (measured: 20 to 55 percent for the Overworld horrors, 25 to 75 for Gehena packs).
- A boss at its intended level takes 60 to 150 seconds with survival over fight time between 0.95 and 2.4 (measured 1.1 to 1.9).
- At 20 levels over, the fight takes at most three quarters of that time and the margin is at least 1.25 times the intended one.
- At 20 levels under (in the gear of the boss's level), the margin is below 1.05: a straight trade is lost.

Weak spots, honest: the model uses one player per fight and the Bruiser Web; a Caster or an Archer with arts has a very different damage profile. The pacts differ by about 1.6 in boss margin (Werewolf over Vampire). Raids come in numbers the model treats as six bodies. The Hollow Seraph at 20 levels over is only 10 levels over (the cap). Nobody has felt any of it.

## 8. How to tune

1. Edit `Might.GIFT`, `ZONE_*`, `Fiends` multipliers, `Dread.KINDS` health and `Dread.DAMAGE` or the `Sovereigns` formulas.
2. `python tools/might_sim.py --check` must print nothing; `--solve` prints what the tables should be for the target seconds and margin; `--report` rewrites the generated block of BALANCE.md.
3. `python tools/pacing_sim.py --check` must stay green (it uses the same player model; Blood XP is paid on the health before the rise).
4. `MightTest` (run inside `PactTest`) checks the formulas, the caps and the modifiers on a real mock player.

## 9. Files

New: `Might.java` (formulas and game loop), `MightNet.java` (payload), `MightClient.java` (HUD, aura, flash, threat), `tools/might_sim.py`, `MightTest.java`. Edited: `Bloodline` (not at all: Might uses `Bloodline.modifier`), `Web` (two lines for critical hooks, one for XP), `Fiends`, `Dread`, `Sovereigns`, `Clans`, `RaidForces`, `NemesisBody`, `Noctis` (init and the awakening), `Ledger` (registrar 14), `NoctisClient` (three lines), `WebScreen` (the sheet lines), `Config`, `tools/pacing_sim.py`.
