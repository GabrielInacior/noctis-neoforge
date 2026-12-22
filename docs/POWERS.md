# Powers and arts (0.3.2)

Every power and art of a pact can be cast anywhere. There is no "No monsters in sight" any more: a cast with nothing to hit still
does something you can see and use (a wave that breaks where it ends, a dash, a leap, a ground spell at the crosshair, a ward,
or a rune that waits for the first foe). This page is the reference and the audit. Status: **implemented** unless it says
*to test*; nobody has played these in a live world yet, so every "observed" claim below is from the GameTest or the preview
client only (see docs/TESTING.md).

Files: `Spellcraft.java` (the damage method, the 156 bloodline arts), `SpellKit.java` (runtime: particle budget, delayed releases,
projectiles, snares, fields, aim assist, camera kick), `Innate.java` (the 15 innate powers), `Powers.java` (cost, cooldown,
dispatch), `Arts.java` (36+3 pact arts, equipped-art dispatch), `SpellCue` / `SpellLight` / `SpellShake` (client drawing and shake).
Tools: `python tools/spell_table.py` (this page's table of bloodline arts), `-PnoctisShowcase=spells` (captures).

## 1. The damage method

Everything a spell, art or innate power deals goes through `Spellcraft.hit(player, target, base, element)`, with two exceptions that
are listed honestly in 1.3 (the thrown Alchemy bombs and the Brews; the legacy signature arts now go through `Spellcraft.legacyHit`, which is `hit` with a fixed element).

`damage = base x powerMult x elementMult x combo`, then half of the target's armour for physical elements, then a cap, then
`Web.outgoing` adds the Blood Web's Art Power, crits and lifesteal on the hit event as before.

| Term | Value |
|---|---|
| `powerMult` | `Spellcraft.powerMult(ServerPlayer)`: **the single scaling entry point**. It reads `Spellcraft.powerHook` and is `1.0` when no hook is installed. A missing, non-finite or non-positive value counts as 1, the value is capped at 25. There is **no Blood Level term here any more** (an earlier draft had +0.5% a level): all player power growth belongs to wt/might. **Integrator: wire `Spellcraft.powerHook = Might::spellMult`** (a `ToDoubleFunction<ServerPlayer>`) once at startup; nothing else in the spell code needs to change |
| `elementMult` | HOLY x2 against the undead and vampires; SILVER x1.5 against vampires and werewolves; the other elements have no multiplier |
| `combo` | see below, capped at x1.8 |
| Armour | PHYS and SILVER (the physical shapes: claws, slams, silver shot) count **half** of the target's armour (`CombatRules` on half the damage, averaged with the unreduced number); the other elements ignore armour as magic always did |
| Cap | one hit never takes more than `max(hitFloor, 25% of the target's maximum health)` where `hitFloor = 40 x max(1, powerMult / 2)`, at most 200 (22/12/2026; it was a flat 40, which clipped an art of a veteran at x8 to a third of a sword blow on an ordinary 140 health native): a runaway multiplier cannot one-shot a boss in one blow (a quarter of a 1024 bar is 256) |
| Mastery | pact arts multiply by `Mastery.dmg()` in `Arts.hurt`; bloodline arts by `Mastery.dmg(p, id)` where the number is computed |

### 1.1 Who a spell may hurt (PvP decision)
Conservative, and stated here so nobody has to guess: **a spell never hurts another player.** `Spellcraft.foe` refuses players, the
caster, tamed animals of anyone, the caster's thralls, puppets and minions, townsfolk and other NPCs (unless one is hunting the
caster), armour stands and members of a faction friendly to the caster. The only exception is the server option `spellPvp` in
`config/noctis-common.toml` (default **false**): when it is true, two players who are both flagged duellists (`Spellcraft.duel(player,
ticks)`, the flag is `noctisDuel` in persistent data; nothing in this branch sets it, a duel system or `/data` does) and whom vanilla PvP
lets hurt each other (`canHarmPlayer`, so teams and the pvp option still apply) are foes of each other's spells. Sanctuary heals the
caster, owned pets and every player who is not a foe of the caster by that rule (with `spellPvp` off that is everyone nearby, with it on
it is self, pets and every player who is not an opposing duellist); it never heals a hostile creature.

### 1.2 Hit immunity, hit gaps and the hit budget
* A **discrete** hit (a bolt, a shock, a nova, a landing: `hit(p, t, base, el)`) resets the target's hit immunity, as before, so every
  bolt of a volley lands.
* A **repeating** source (a field, zone, aura or channel) uses `hit(p, t, base, el, key, gap)`: the same caster's spell `key` hurts the
  same target at most once every `gap` ticks however many fields or pulses overlap, and the target's hit immunity is **respected**,
  not reset. Gloom, Sanctuary and the burning ground of Judgment use a gap of 15, Exsanguinate 15, Blood Rain 8, Witchfire 9, and every
  bloodline zone art `ZONE_GAP` 15. Four overlapping zones of one art no longer deal four times the damage.
* Backstop for everything else: one caster lands at most `HITS_PER_SECOND` (16) spell hits a second on one target, and one hit can take
  at most 25% of the target's health (40 points on a small creature). Bosses keep their own armour on top of that: `Dread.hurtServer`
  already caps a blow at 80 times its resolve, so a spell hitting a Dread boss goes through that cap too. (The reviewer's "Dread.HURT_CAP"
  is that line; the constant that exists is `Dread.HIT_CAP`, which limits what a Dread hit takes from a *player*.)

### 1.3 The legacy signature arts, and what still does not go through `Spellcraft.hit`
* `Bloodline.art(...)` (the signature art of each house, reached from `Bloodline.use`, the Alchemy sigils and `Arts.java` Spirit Pack)
  deals every hit with `Spellcraft.legacyHit(p, m, base, line)` (done on 21/12/2026; section 8 has the table). `legacyHit` is `hit`
  with the element of the house (`LINE_ELEMENT`) and the key `legacy:<line>`, so these arts get the per-hit cap, the combos, the
  element multipliers (Dawn is now HOLY: x2 against the undead; Gunwarden SILVER: x1.5 against the cursed), the half-armour rule for
  physical elements and the 16-hits-a-second backstop like every other spell.
* **No double scaling, by construction.** `Spellcraft.powerMult` (`Might.spellMult`) is the *one* place a hit grows with the player.
  The legacy arts therefore pass their **unscaled** base numbers (`BLUNDERBUSS_PELLET` 3, Vesper 6, Strigoi 4, Lilin 9, Draugr 8,
  Dawn 7, Gunwarden 12, Arcanum 6, the Nightblade dash 6) and never multiply them themselves; the old `artDmg` helper that did is
  gone. `SpellTest` section 10 proves it: with no hook the art deals its base, with a hook of x2 the damage doubles (ratio 1.7 to 2.3,
  not 4), the production hook gives a ratio within 15% of `Might.spellMult` (not its square), and a hook of 1000 still obeys the cap.
* **Gap rules:** the legacy arts are discrete hits (one per cast per foe), so they pass no gap: each lands and resets hit immunity, the
  same as the bolt of a bloodline art. The blunderbuss fires seven pellets in one tick; before, only the first pellet could land
  (hit immunity swallowed the rest), now every pellet lands at 3 each (21 in all, scaled once). The damage source is `indirectMagic`
  (so the hit itself no longer knocks back; Draugr pushes its foes by hand as before).
* What else routed: the Blood sigil of bats (`Alchemy.swarmSigil` replaces the call to `Bloodline.art(STRIGOI)`). The other two
  call sites named in the review deal no damage (`rootstone` roots and poisons, Spirit Pack summons wolves) and so stay as they were.
* The thrown Alchemy bombs (silver dust bomb, dancing star) and the Brews are consumable items, not spells: they keep their own
  numbers and are not scaled by the power hook on purpose.
* **Audit of the other paths (22/12/2026).** Every route a cast can hurt by was walked: the 15 innate powers (`Spellcraft.hit`, once per foe per
  cast), the 156 bloodline arts (`Spellcraft.strike` -> `hit`, or `hurtEvery`/`hit` with a key for fields), the legacy signature arts
  (`legacyHit`), the pact arts (`Arts.hurt` / `hurtEvery` -> `hit`), and the cue-driven ones (the cue is only a drawing: it carries no damage
  and is never multiplied). Four things were found that were not scaled or were hit more than once; all are fixed and tested (`SpellTest` 11):
  **Volley** arrows (base 4) and the **Crossbow Sentry** bolt (base 3) carried a flat arrow damage at every level, now
  `Spellcraft.scaled(p, base)` (`base x powerMult`, held under the per-hit floor; an arrow deals its base times its speed, so the base is divided by
  2.2 and 2.6); the **bleed tick** (3 a second, Rend, Blood Tide and others) and **Bark Ward** thorns (3) are scaled by the spell power of whoever
  opened the wound; **Thorn Volley** hit a creature once for every ray and every step that crossed it (a nine ray fan, a step every 0.6 blocks:
  up to the 16 a second backstop), now once per cast. Still flat on purpose: the Alchemy bombs and Brews (consumables), the armour and rune
  procs of the gear (`Armory`, `Runes`: they scale with the gear, not the Blood Level), and the thorns of the `sp_thorns` art mod (3).
* **Night strength and rage are not spell multipliers.** `Might.outgoing` used to apply them to every hit whose direct entity was the player,
  and a spell is `indirectMagic(p, p)` (direct entity: the player), so a vampire's arts were x1.2 in the dark and a wounded werewolf's x1.15:
  a second scaling of the kind this section forbids. It now needs a player attack (`DamageTypes.PLAYER_ATTACK`); `MightTest` checks that a
  wounded werewolf's rage is on the blade (x1.15) and not on a spell (x1.0).

Elements: PHYS, BLOOD, SHADOW, FROST, NATURE, STORM, FIRE, HOLY, SILVER, ARCANE. A bloodline art takes its element from what it
does (holy, silver, burn) and otherwise from its house; the innate powers and pact arts name theirs.

**Friend and foe** (`Spellcraft.foe`): never the caster, other players, tamed animals of anyone, the caster's own thralls and
puppets, the caster's minions, townsfolk and other NPCs (unless one is hunting the caster), armour stands, or members of a
faction friendly to the caster. Every area search (`SpellKit.foes`, `Arts.around`) goes through it and is capped at 24 targets,
nearest first.

### Combos (status marks that other spells detonate)
| Mark | Made by | Detonated by | Effect |
|---|---|---|---|
| Bleeding | Blood Tide, Rend, Hemorrhage, most blood arts | FIRE or HOLY | x1.3, the bleed is cauterised, the foe ignites for 2s |
| Frozen (Slowness IV or more) | Frost Roar, Frozen Tomb, Entangling Roots, nets, binding glyphs | PHYS, STORM, SILVER, ARCANE | x1.35, the freeze shatters |
| Shrouded (Gloom) | Gloom (6s mark) | BLOOD or SHADOW | x1.4, the shroud is spent |
| Marked | Hunter's Mark, Inquest, Hex, Death Mark | anything | +30% (existing hook) |

## 2. Casting with no target

| Shape | With a target | With nothing in sight |
|---|---|---|
| Bolt (one or many) | flies, hits the first creature | aim assist first (nearest foe within about seven degrees of the crosshair, in line of sight); else flies to a block or its full range and bursts there, striking anything within 1.8 blocks |
| Lance / beam | pierces the line | same, with a burst at its end |
| Chain | leaps from the first foe | arcs to where you point, then to the nearest foe within 5 blocks of that spot; with none, a spark and the cost is spent |
| Single target, close (range 6 or less) | strikes the creature | lunges up to 3.2 blocks forward, then rakes the cone ahead (a gap closer) |
| Single target, far | strikes the creature | flies to the crosshair, strikes what stands there, else leaves a rune (radius 3, 8 seconds) that springs on the first foe to step in; three runes per caster |
| Cone, nova, burst, dash, blink, zone, trap, summon, self, form | as before | as before: they never needed a target |
| Pact arts that needed one | Blood Puppet, Exsanguinate, Hunter's Mark, Net Launcher: the rune; Maul and Rend: the lunge; Stormcaller: three bolts around the crosshair; Grappling Hook: no surface in reach gives an air dash |

Aim assist also applies to `Arts.target`, so every targeted art finds a creature you were pointing near.

## 3. Feel

* **Wind-up and release.** Soul Harvest (14 ticks), Moonquake (10 then 3 shocks at 10, 16, 22), Judgment (16), Sunburst and Blood
  Tide (projectiles that fly), Pounce (lands on the ground) are all telegraphed with a ground seal (`SpellCue.FIELD`) and release.
* **Particles and sound by pact.** Vampires: blood dust, crimson spores, soul wisps, smoke and ink. Werewolves: ash, snow,
  debris from the block under the impact, sonic rings. Hunters: gold dust, end-rod light, flame, silver sparks, cloud steps.
  Sounds are the mod's `innate.<pact>.<slot>` and `art.*` sounds plus a vanilla layer at the release (e.g. Warden sonic charge for the
  Moonquake wind-up). No new audio files.
* **Budgets (true, global, per server tick).** All spell particles of all players share `SpellKit.TICK_PARTICLES` (700) a server tick;
  the counter is zeroed in `ServerTickEvent.Pre`, and one cast, release or field pulse is still held to 200 (`PARTICLES`) inside it. The
  routes that used to bypass the budget (the raw `sendParticles` calls of `Spellcraft`, `Arts`, `ArtFx` and `PactFx`) now call
  `SpellKit.dust`. Art props (`Fx.spawnArt`: everything `ArtFx` and `PactFx.power` spawn) share `TICK_PROPS` (60) a tick, on top of
  the old 14 per play, and `SpellCue` drawings and camera kicks share `TICK_CUES` (40). Under saturation the cosmetic part is dropped,
  never the damage or the status. Queues: delayed releases 96, flights 32 (a full queue lands the projectile at once), snares 3 per
  caster and **24 in all**, fields 4 per caster and **48 in all**; when a global list is full the globally oldest entry of anyone fades
  first. Nothing survives a server stop. `SpellTest` measures it with 16 casters casting all powers and six arts each in one tick
  (figures in docs/TESTING.md).
* **Camera kick.** Big casts send a `SpellCue.KICK` (no new packet): a roll, pitch and yaw shake and a field-of-view kick on the
  client, strongest near the cast and gone beyond 30 blocks. `spellShake` (on/off) and `spellShakeScale` (0 to 1.5) in
  `config/noctis-common.toml`. No effect on the server.

## 4. The 15 innate powers

Cost and cooldown are the old table (`Powers.COST` 10/12/15/20/32, `Powers.CD` 5/7/13/22/30 seconds), reduced by the same
talents as before (-2 energy, -1 second, -a third for the upgrade of that slot); the reach talent adds 2 blocks. "x" is the
damage scale of section 1; all damage uses the element named.

| Power | Shape | Damage | Range / size | Status and extras | Keep or change |
|---|---|---|---|---|---|
| Vampire 1: Blood Tide | wave that flies, pierces | 9 BLOOD per foe (16 foes at most) | 13 blocks, 1.7 wide | bleeds 3s; heals 1.5 per foe up to 8; aim assist | was 4 damage and a drain of nearby foes, targets needed. Now a crest of blood that breaks where it ends |
| Vampire 2: Night Rush | dash strike | 8 SHADOW per foe passed | 9 blocks | slows 1.5s; untouchable 8 ticks; Speed II 4s; slow falling | was a plain push. Now cuts what it passes |
| Vampire 3: Gloom | ground pool (field) | 2 SHADOW a second to foes inside (hit gap 15) | radius 6, 7s, aimed up to 18 blocks | weakness, slowness II, blind 2s at the start; marks the foes Shrouded (x1.4 from blood and shadow); you gain Speed I inside | was a weakening pulse needing monsters |
| Vampire 4: Crimson Ward | ward and pulse | 3 BLOOD pulse | 3.4 blocks | absorption 6 x scale, regeneration 8s, 15% lifesteal 8s, knocks foes back | was absorption and regeneration; no pulse or lifesteal |
| Vampire 5: Soul Harvest | wind-up 14 ticks, then circle | 12 BLOOD per foe | radius 9 | heals 2.5 per foe up to 14, +3 energy per kill, absorption 3 + 2 per foe even with no foes | was an instant drain needing monsters |
| Werewolf 1: Rending Howl | cone of sound | 7 PHYS | 9 blocks, about 60 degrees | throws foes back, weakens them, they flee | was 6 damage and a push; needed monsters |
| Werewolf 2: Pounce | feral leap, landing shockwave | 9 PHYS around the landing | leaps up to 12 blocks, shock radius 3.8 | Strength II 4s; foes weakened and thrown | was a push and a buff, no impact |
| Werewolf 3: Frost Roar | nova | 5 FROST | radius 8 | deep freeze 4s (Slowness VII), weakness; frozen foes shatter under PHYS, STORM, SILVER, ARCANE | was a slow only |
| Werewolf 4: Iron Hide | ward | none | self | Resistance II 8s, absorption 6 x scale, thorns and no knockback 8s | was resistance and regeneration |
| Werewolf 5: Moonquake | ground telegraph, three shocks | 10, 10 or 14 PHYS by ring (one shock per foe, 14 at the rim) | aimed up to 14 blocks, radius 7.5 | throws foes skyward and slows; frozen foes shatter; screen shake | was an instant 14 damage; needed monsters |
| Hunter 1: Sunburst | projectile ball, detonation | 8 HOLY | 20 blocks, blast radius 3.4 | ignites 3s, blinds 1.5s, pushes; x2 against the undead; aim assist | was 5 damage and fire needing monsters |
| Hunter 2: Wind Step | blink and snare | 8 SILVER from the snare | 10 blocks; snare radius 2.4 for 10s | Speed II 3s, a moment of Resistance; the snare bursts on the first foe | was a push and a buff |
| Hunter 3: Inquest | reveal pulse | none | radius 14 | Glowing and weakness 10s, removes invisibility, marks (+30% damage 8s); Night Vision 12s for you | was reveal and weaken on monsters in sight |
| Hunter 4: Sanctuary | hallowed field | 3.5 HOLY a second to the unholy (hit gap 15) | radius 5, 8s | you, other players and your pets get Regeneration II and Resistance; undead, vampires and werewolves burn and are pushed out | was a self buff |
| Hunter 5: Judgment | seal, pillar, burning ground | 17 HOLY, then 3 a second for 4s | aimed up to 24 blocks, radius 4.5 | ignites, blinds; strong screen shake | was an instant 12 damage and a brand; needed monsters |

### 4.0 Expected damage at power 1.0, 1.5 and 3.0

At `powerMult` 1.0 (no Might hook, a level-1 player: 20 health; a zombie has 20, a skeleton 20, an enderman 40, an iron golem 100) every
power is meant to be a real tool and not a replacement for the sword: the 5-second powers (10 energy) take about half a zombie, the
30-second powers (32 energy) take a whole group. The columns are damage to **one** foe in one cast before armour and combos; generated
by `python tools/spell_table.py --innate`. Mastery, Callings and combos (up to x1.8) come on top; the power hook multiplies the numbers
linearly, so a 3.0 player (the Might "feel powerful" range) one-casts what the level-1 player half-casts.

| Power | Cost / cd | Per cast at x1.0 | x1.5 | x3.0 | Per energy at x1.0 | What the number is |
|---|---|---|---|---|---|---|
| Vampire 1 Blood Tide | 10 / 5s | 9 | 13.5 | 27 | 0.90 | BLOOD 9 once (pierces, 16 foes) |
| Vampire 2 Night Rush | 12 / 7s | 8 | 12 | 24 | 0.67 | SHADOW 8 once per foe passed |
| Vampire 3 Gloom | 15 / 13s | 14 | 21 | 42 | 0.93 | SHADOW 2 a second for 7s |
| Vampire 4 Crimson Ward | 20 / 22s | 3 | 4.5 | 9 | 0.15 | BLOOD 3 pulse; absorption 6 |
| Vampire 5 Soul Harvest | 32 / 30s | 12 | 18 | 36 | 0.38 | BLOOD 12 once (radius 9) |
| Werewolf 1 Rending Howl | 10 / 5s | 7 | 10.5 | 21 | 0.70 | PHYS 7 once (cone) |
| Werewolf 2 Pounce | 12 / 7s | 9 | 13.5 | 27 | 0.75 | PHYS 9 on landing |
| Werewolf 3 Frost Roar | 15 / 13s | 5 | 7.5 | 15 | 0.33 | FROST 5 once (radius 8); freeze |
| Werewolf 4 Iron Hide | 20 / 22s | - | - | - | - | - ward: resistance II, absorption 6 |
| Werewolf 5 Moonquake | 32 / 30s | 12 | 18 | 36 | 0.38 | PHYS 10, 10 or 14 by ring: one shock per foe, 14 at the rim |
| Hunter 1 Sunburst | 10 / 5s | 8 | 12 | 24 | 0.80 | HOLY 8 (x2 undead and vampires) |
| Hunter 2 Wind Step | 12 / 7s | 8 | 12 | 24 | 0.67 | SILVER 8 from the snare (x1.5 cursed) |
| Hunter 3 Inquest | 15 / 13s | - | - | - | - | - reveal and mark |
| Hunter 4 Sanctuary | 20 / 22s | 28 | 42 | 84 | 1.40 | HOLY 3.5 a second for 8s, unholy only |
| Hunter 5 Judgment | 32 / 30s | 29 | 43.5 | 87 | 0.91 | HOLY 17 pillar + 3 a second for 4s |

### 4.1 Review notes
* No two powers share a shape inside a pact, and no two pacts share an effect with different colours: the dash of the vampire cuts through
  foes along the ground, the leap of the werewolf lands in a shockwave, the hunter's step is a blink that leaves a trap. The three
  slot-4 powers are a drain circle, a three-shock quake and a pillar of light.
* Weakest before the pass: the slot 0 and slot 2 powers (tiny fixed numbers, no shape). Strongest now: Soul Harvest and Judgment, both
  with a wind-up the player can read and a payoff. Judgment's burning ground keeps working with nothing in it.
* Re-balance of the fix pass (at power 1.0): every innate base number went up about 25% (the +0.5% a level term was removed; growth
  now comes from the power hook). Moonquake was the real outlier: its three shocks of 5, 5 and 6 each hit a different ring, so a foe took
  one of them; now 10, 10 and 14. Judgment's burning ground 2 to 3 a second, Sanctuary 2.5 to 3.5, Gloom 1.5 to 2.
* Open: balance numbers are first drafts; Gloom's x1.4 and Soul Harvest's absorption want a live test.

## 5. The pact arts (36 learnable, plus the three innate forms)

Columns: shape, damage and element, cost / cooldown, range, status; the last column says what changed in this pass (nothing means
it already worked without a target).

| Art | Pact | Shape | Damage | Cost / cd | Range | Status | Changed |
|---|---|---|---|---|---|---|---|
| Nightwing, Direwolf, Warden Plate | 1, 2, 3 | form | stats of the form | 30 / 35 | self | winged / beast / armour | none (forms need no target) |
| Hemorrhage Lance | 1 | beam | 9 BLOOD to everything in 22 blocks | 12 / 6 | 22 | Bane, Wither | element |
| Crimson Nova | 1 | nova | 7 BLOOD | 18 / 12 | 6 | heals 2 per foe | element |
| Bat Form, Mist Form | 1 | form | none | 25 / 30, 20 / 25 | self | flight / untouchable 3s | none |
| Sanguine Shield | 1 | ward | none | 15 / 20 | self | absorbs half your missing health | none |
| Blood Puppet | 1 | control | none | 22 / 25 | 16 | 12s thrall | no target: tendril + rune; aim assist |
| Exsanguinate | 1 | channel | 4 BLOOD x 3 seconds, healing you | 20 / 14 | 14 | drain | no target: rune; aim assist |
| Night Veil | 1 | nova | none | 24 / 30 | 9 | blind 6s | none |
| Blood Rain | 1 | ground zone | 3 BLOOD every half second for 5s | 28 / 24 | 24 | rain | element |
| Gaze of Command | 1 | nova | none | 18 / 30 | 10 | freeze 4s, calms Exposure | none |
| Call the Thralls | 1 | summon | 3 thralls | 30 / 45 | self | 30s | friends excluded from area arts |
| Ancient Form | 1 | form | none | 40 / 60 | self | huge, strong 12s | none |
| Maul | 2 | melee | 3 x 5 PHYS | 10 / 5 | 4 | bleeds | no target: lunge 3.2 blocks and rake |
| Feral Leap | 2 | leap | 8 PHYS landing | 14 / 8 | 14 | thrown up | none |
| True Wolf, Primal Form | 2 | form | none | 20 / 25, 40 / 60 | self | speed / strength | none |
| Entangling Roots | 2 | nova | none | 16 / 16 | 7 | roots 4s | none |
| Alpha Howl | 2 | nova | none | 18 / 25 | 10 | foes flee; you and wolves Strength II | none |
| Thorn Volley | 2 | cone | 6 NATURE per thorn row | 15 / 9 | 10 | poison | element |
| Moonwell | 2 | ground zone | heals 2 a second for 6s | 22 / 30 | 5 | heals allies | none |
| Stormcaller | 2 | strike | 10 STORM on three foes | 26 / 22 | 16 | ignites | no target: three bolts around the crosshair, 2.8 radius |
| Bark Ward | 2 | ward | none | 18 / 25 | self | 8 absorption, thorns | none |
| Rend | 2 | melee | 5 PHYS, then bleed 3 a second for 6s | 14 / 10 | 4 | bleed | no target: lunge and rake |
| Spirit Pack | 2 | summon | 3 spirit wolves | 28 / 45 | self | 40s | none |
| Bear Trap, Silver Mine, Witchfire | 3 | trap, trap, ring | 10 PHYS; 12 SILVER (x1.5 to cursed); 3 FIRE a pulse | 10 / 6, 14 / 10, 30 / 35 | placed | hold 4s / burst / 8s fire | elements |
| Hunter's Mark | 3 | mark | none | 10 / 12 | 30 | +30% damage, glow | no target: rune; aim assist |
| Smoke Bomb | 3 | self | none | 12 / 18 | self | invisible, monsters lose you | none |
| Grappling Hook | 3 | hook | none | 8 / 6 | 24 | pull | no surface in reach: an air dash |
| Crossbow Sentry | 3 | summon | 3 per second for 20s | 24 / 30 | placed | bolts | none |
| Flash Powder | 3 | cone | none | 12 / 14 | 9 | blind, stun 3s | none |
| Volley | 3 | ground | 12 arrows, 4 each | 20 / 16 | 30 | none | none |
| Holy Water | 3 | nova | 8 HOLY to the unholy, heals allies | 18 / 20 | 6 | burn | element |
| Adrenaline | 3 | self | none | 20 / 40 | self | speed, haste, strength, regeneration | none |
| Net Launcher | 3 | control | none | 14 / 14 | 20 | pinned 5s | no target: rune; aim assist |

## 6. The 156 bloodline arts

Generated by `python tools/spell_table.py --write` from the grammar in `Spellcraft.java`. "Damage (total)" is damage x bolts or waves
(x seconds for a zone); "Per energy" is that over the cost; a row is flagged when its shape's median is off by a factor of 1.7 or 0.55.
The table is the audit: shape, cost, cooldown and statuses of all 12 arts of the 13 bloodlines.

<!-- ARTS:BEGIN -->
| Bloodline | Level | Art | Shape | Damage (total) | Range / size | Cost | Cooldown | Foe status | Self | Per energy |
|---|---|---|---|---|---|---|---|---|---|---|
| Vesper | 3 | Riposte | target | 9 | 4 | 10 | 5s | bleed | resist:1:40 | 0.90 |
| Vesper | 6 | Crimson Waltz | dash | 7 | 8 | 14 | 8s | bleed | speed:1:60 | 0.50 |
| Vesper | 10 | Sanguine Thrust | lance | 10 | 9 | 12 | 7s | bleed | - | 0.83 |
| Vesper | 14 | Noble Blood | self | - | - | 16 | 30s | - | strength:1:200 regen:0:200 | - |
| Vesper | 18 | Masquerade | self | - | - | 14 | 30s | - | invis:0:160 speed:1:160 | - |
| Vesper | 22 | Blood Rapier | bolt | 24 | 18 | 14 | 6s | bleed | - | 1.71 |
| Vesper | 26 | Court of Knives | nova | 12 | 5 | 18 | 12s | bleed | - | 0.67 |
| Vesper | 30 | Dominate | target | - | 16 | 20 | 24s | charm | - | - |
| Vesper | 35 | Exsanguine Kiss | target | 14 | 4 | 16 | 12s | lifesteal:60 | - | 0.88 |
| Vesper | 40 | Scarlet Ballroom | zone | 24 | 5 | 26 | 30s | slow:1 | - | 0.92 |
| Vesper | 50 | Vesper Guard | summon | - | - | 30 | 45s | - | summon vindicator | - |
| Vesper | 60 | Endless Night | form | - | - | 40 | 60s | - | strength:2:300 resist:1:300 regen:1:300 scale:0.25 | - |
| Strigoi | 3 | Plague Claw | cone | 7 | 4 | 10 | 5s | poison wither | - | 0.70 |
| Strigoi | 6 | Swarm Burst | burst | 6 | 4 | 14 | 9s | blind poison | - | 0.43 |
| Strigoi | 10 | Grave Step | blink | 6 | 3 | 12 | 7s | wither | invis:0:40 | 0.50 |
| Strigoi | 14 | Rot Cloud | zone | 20 | 4 | 18 | 24s | poison wither | - | 1.11 |
| Strigoi | 18 | Ambush | self | - | - | 12 | 20s | - | invis:0:100 ambush | - |
| Strigoi | 22 | Grave Horde | summon | - | - | 22 | 35s | - | summon zombie | - |
| Strigoi | 26 | Contagion | chain | 24 | 7 | 16 | 10s | poison | - | 1.50 |
| Strigoi | 30 | Night Feast | target | 12 | 4 | 14 | 10s | lifesteal:40 wither | - | 0.86 |
| Strigoi | 35 | Catacomb Shroud | nova | - | 8 | 16 | 25s | blind fear | - | - |
| Strigoi | 40 | Carrion Rain | burst | 20 | 5 | 24 | 18s | poison | - | 0.83 |
| Strigoi | 50 | Deathless Sleep | self | - | - | 20 | 60s | - | resist:4:60 regen:2:80 | - |
| Strigoi | 60 | Nosferatu | form | - | - | 40 | 60s | - | flight invis:0:300 speed:2:300 strength:1:300 | - |
| Lilin | 3 | Blood Bolt | bolt | 8 | 22 | 8 | 3s | - | - | 1.00 |
| Lilin | 6 | Hex of Frailty | target | - | 20 | 12 | 14s | weak:2 mark | - | - |
| Lilin | 10 | Crimson Chain | chain | 35 | 8 | 16 | 9s | bleed | - | 2.19 |
| Lilin | 14 | Sigil Ward | self | - | - | 14 | 20s | - | absorb:12 | - |
| Lilin | 18 | Boiling Blood | burst | 9 | 3.5 | 18 | 10s | burn | - | 0.50 |
| Lilin | 22 | Coven Circle | zone | 20 | 5 | 22 | 30s | slow:2 weak:0 | - | 0.91 |
| Lilin | 26 | Sanguine Volley | bolt | 30 | 22 | 20 | 10s | bleed | - | 1.50 |
| Lilin | 30 | Puppet Strings | target | - | 16 | 20 | 26s | charm | - | - |
| Lilin | 35 | Moon Eclipse | nova | 14 | 7 | 22 | 18s | blind slow:1 | - | 0.64 |
| Lilin | 40 | Hemorrhage Storm | burst | 30 | 5 | 30 | 20s | bleed | - | 1.00 |
| Lilin | 50 | Raise the Drowned Choir | summon | - | - | 24 | 40s | - | summon zombie | - |
| Lilin | 60 | Lilith Ascendant | form | - | - | 40 | 60s | - | flight regen:1:300 resist:0:300 artpower | - |
| Draugr | 3 | Grave Cleave | cone | 9 | 4.5 | 10 | 5s | knockup | - | 0.90 |
| Draugr | 6 | War Cry | self | - | - | 14 | 25s | - | strength:1:200 resist:0:200 | - |
| Draugr | 10 | Barrow Charge | dash | 8 | 9 | 14 | 9s | knockup | resist:1:40 | 0.57 |
| Draugr | 14 | Iron Will | self | - | - | 16 | 30s | - | resist:2:200 absorb:8 | - |
| Draugr | 18 | Earthsplitter | lance | 10 | 10 | 18 | 10s | knockup slow:1 | - | 0.56 |
| Draugr | 22 | Taunt of the Dead | nova | - | 10 | 10 | 15s | taunt weak:0 | resist:1:100 | - |
| Draugr | 26 | Grave Slam | nova | 11 | 5 | 20 | 12s | knockup | - | 0.55 |
| Draugr | 30 | Deathless Legion | summon | - | - | 28 | 45s | - | summon skeleton | - |
| Draugr | 35 | Blood Axe | bolt | 12 | 16 | 14 | 8s | bleed | - | 0.86 |
| Draugr | 40 | Unbroken Line | zone | - | 5 | 22 | 35s | slow:1 | resist:1:200 | - |
| Draugr | 50 | Reaping Whirl | nova | 24 | 4.5 | 24 | 14s | bleed | - | 1.00 |
| Draugr | 60 | Revenant King | form | - | - | 40 | 60s | - | strength:2:300 resist:2:300 scale:0.45 slow:0:300 | - |
| Frostfang | 3 | Rime Claw | cone | 8 | 4 | 10 | 5s | slow:1 | - | 0.80 |
| Frostfang | 6 | Glacial Roar | nova | 8 | 6 | 14 | 12s | slow:3 fear | - | 0.57 |
| Frostfang | 10 | Frost Lunge | dash | 8 | 9 | 12 | 7s | slow:2 | - | 0.67 |
| Frostfang | 14 | Ice Hide | self | - | - | 14 | 25s | - | resist:1:200 absorb:6 | - |
| Frostfang | 18 | Shatter Strike | target | 12 | 4 | 14 | 8s | - | - | 0.86 |
| Frostfang | 22 | Blizzard | zone | 30 | 6 | 24 | 30s | slow:2 | - | 1.25 |
| Frostfang | 26 | Icicle Lance | lance | 10 | 14 | 14 | 8s | slow:2 | - | 0.71 |
| Frostfang | 30 | Winter Pack | summon | - | - | 24 | 40s | - | summon wolf | - |
| Frostfang | 35 | Avalanche | burst | 12 | 5 | 22 | 14s | slow:3 knockup | - | 0.55 |
| Frostfang | 40 | Frozen Tomb | target | - | 16 | 18 | 20s | root | - | - |
| Frostfang | 50 | Polar Vortex | nova | 18 | 6 | 26 | 18s | slow:2 pull | - | 0.69 |
| Frostfang | 60 | Winter King | form | - | - | 40 | 60s | - | strength:2:300 resist:1:300 scale:0.35 frostaura | - |
| Moonhowl | 3 | Moon Fang | target | 9 | 4 | 10 | 4s | bleed | - | 0.90 |
| Moonhowl | 6 | Pack Call | summon | - | - | 18 | 30s | - | summon wolf | - |
| Moonhowl | 10 | Lunar Beam | lance | 9 | 20 | 14 | 8s | blind | - | 0.64 |
| Moonhowl | 14 | Hunter's Pace | self | - | - | 12 | 25s | - | speed:2:300 jump:1:300 | - |
| Moonhowl | 18 | Pounce | blink | 10 | 3 | 12 | 7s | slow:1 | - | 0.83 |
| Moonhowl | 22 | Moonlight Pool | zone | - | 5 | 20 | 30s | - | heal:2 | - |
| Moonhowl | 26 | Star Shards | bolt | 24 | 22 | 16 | 9s | - | - | 1.50 |
| Moonhowl | 30 | Alpha's Mark | target | - | 24 | 10 | 14s | mark sic | - | - |
| Moonhowl | 35 | Howl of the Moon | nova | - | 12 | 20 | 30s | fear | strength:1:240 speed:1:240 packbuff | - |
| Moonhowl | 40 | Eclipse Bite | chain | 24 | 8 | 18 | 10s | bleed | - | 1.33 |
| Moonhowl | 50 | The Full Pack | summon | - | - | 32 | 50s | - | summon wolf | - |
| Moonhowl | 60 | Moonwolf | form | - | - | 36 | 60s | - | speed:3:300 jump:2:300 strength:1:300 scale:-0.25 nightsight | - |
| Bloodmaw | 3 | Gore | target | 11 | 4 | 10 | 4s | bleed knockup | - | 1.10 |
| Bloodmaw | 6 | Frenzy | self | - | - | 14 | 24s | - | haste:2:200 strength:0:200 | - |
| Bloodmaw | 10 | Bone Crusher | nova | 9 | 4 | 14 | 9s | slow:1 weak:0 | - | 0.64 |
| Bloodmaw | 14 | Blood Frenzy | self | - | - | 10 | 30s | - | lifesteal strength:1:160 | - |
| Bloodmaw | 18 | Ravage | dash | 9 | 8 | 14 | 8s | bleed | - | 0.64 |
| Bloodmaw | 22 | Skull Toss | burst | 10 | 3 | 12 | 7s | stun | - | 0.83 |
| Bloodmaw | 26 | Chains of War | target | 6 | 16 | 12 | 10s | pull slow:2 | - | 0.50 |
| Bloodmaw | 30 | Bloodbath | nova | 21 | 5 | 24 | 15s | bleed | - | 0.88 |
| Bloodmaw | 35 | Trophy Totem | trap | 12 | 4 | 18 | 15s | fear | - | 0.67 |
| Bloodmaw | 40 | Unstoppable | self | - | - | 20 | 40s | - | resist:2:160 knockres strength:1:160 | - |
| Bloodmaw | 50 | Warband | summon | - | - | 28 | 45s | - | summon wolf | - |
| Bloodmaw | 60 | Maw of the World | form | - | - | 40 | 60s | - | strength:3:300 resist:1:300 scale:0.55 lifesteal | - |
| Thornhide | 3 | Thorn Bolt | bolt | 14 | 20 | 8 | 3s | poison | - | 1.75 |
| Thornhide | 6 | Rejuvenate | self | - | - | 14 | 20s | - | regen:2:200 cleanse | - |
| Thornhide | 10 | Grasping Roots | burst | 7 | 4 | 14 | 12s | root | - | 0.50 |
| Thornhide | 14 | Hive Call | summon | - | - | 18 | 24s | - | summon bee | - |
| Thornhide | 18 | Barkskin | self | - | - | 14 | 30s | - | resist:1:300 absorb:8 thorns | - |
| Thornhide | 22 | Wildfire Seed | trap | 10 | 4 | 14 | 12s | burn | - | 0.71 |
| Thornhide | 26 | Call of the Wild | summon | - | - | 22 | 40s | - | summon polar_bear | - |
| Thornhide | 30 | Thornwall | zone | 36 | 3 | 18 | 25s | slow:3 | - | 2.00 |
| Thornhide | 35 | Storm of Leaves | cone | 8 | 7 | 18 | 10s | blind | - | 0.44 |
| Thornhide | 40 | Lifebloom | nova | - | 8 | 22 | 25s | - | heal:10 healallies | - |
| Thornhide | 50 | Earthquake | nova | 21 | 7 | 28 | 20s | knockup slow:1 | - | 0.75 |
| Thornhide | 60 | Elder Stag | form | - | - | 40 | 60s | - | regen:2:300 resist:1:300 strength:1:300 scale:0.3 healaura | - |
| Bjornheim | 3 | Cleaving Stroke | cone | 10 | 4 | 10 | 5s | weak:0 | - | 1.00 |
| Bjornheim | 6 | Shield Wall | self | - | - | 14 | 25s | - | resist:1:200 knockres absorb:8 | - |
| Bjornheim | 10 | Thrown Axe | bolt | 9 | 18 | 10 | 4s | bleed | - | 0.90 |
| Bjornheim | 14 | War Horn | nova | - | 10 | 16 | 30s | - | strength:0:300 speed:0:300 packbuff | - |
| Bjornheim | 18 | Ward Rune | trap | 12 | 4 | 18 | 15s | stun | - | 0.67 |
| Bjornheim | 22 | Thunder Strike | burst | 14 | 4 | 20 | 9s | stun knockup | - | 0.70 |
| Bjornheim | 26 | Bear Charge | dash | 10 | 9 | 14 | 8s | knockup | - | 0.71 |
| Bjornheim | 30 | Honeyed Mead | self | - | - | 12 | 30s | - | heal:10 regen:1:200 | - |
| Bjornheim | 35 | Pine Bear | summon | - | - | 26 | 45s | - | summon polar_bear | - |
| Bjornheim | 40 | Fenrir's Chain | target | - | 16 | 18 | 20s | root | - | - |
| Bjornheim | 50 | Valkyrie Spear | lance | 16 | 18 | 22 | 10s | knockup | - | 0.73 |
| Bjornheim | 60 | Great Bear | form | - | - | 40 | 60s | - | strength:2:300 resist:2:300 scale:0.5 thorns knockres | - |
| Dawn | 3 | Smite | target | 10 | 5 | 10 | 5s | holy burn | - | 1.00 |
| Dawn | 6 | Consecrate | zone | 30 | 5 | 18 | 24s | holy burn | - | 1.67 |
| Dawn | 10 | Shield of Dawn | self | - | - | 14 | 25s | - | absorb:10 resist:0:200 | - |
| Dawn | 14 | Radiant Charge | dash | 8 | 9 | 14 | 8s | holy blind | - | 0.57 |
| Dawn | 18 | Judgment | burst | 12 | 3.5 | 20 | 14s | holy | - | 0.60 |
| Dawn | 22 | Aura of Valor | self | - | - | 16 | 35s | - | strength:0:300 resist:0:300 regen:0:300 healallies | - |
| Dawn | 26 | Holy Lance | lance | 11 | 16 | 16 | 9s | holy | - | 0.69 |
| Dawn | 30 | Sanctuary Bell | nova | - | 10 | 18 | 30s | fear holy | heal:8 | - |
| Dawn | 35 | Sunfire | cone | 9 | 6 | 18 | 10s | holy burn | - | 0.50 |
| Dawn | 40 | Angel's Ward | summon | - | - | 26 | 45s | - | summon iron_golem | - |
| Dawn | 50 | Dawnbreak | nova | 20 | 9 | 30 | 25s | holy burn blind | - | 0.67 |
| Dawn | 60 | Seraphic Form | form | - | - | 40 | 60s | - | flight strength:1:300 resist:1:300 regen:1:300 | - |
| Gunwardens | 3 | Quickdraw | bolt | 10 | 30 | 6 | 2s | silver | - | 1.67 |
| Gunwardens | 6 | Fan the Hammer | bolt | 30 | 24 | 14 | 8s | silver | - | 2.14 |
| Gunwardens | 10 | Explosive Round | burst | 11 | 3 | 14 | 9s | knockup burn | - | 0.79 |
| Gunwardens | 14 | Steady Aim | self | - | - | 12 | 30s | - | deadeye nightsight | - |
| Gunwardens | 18 | Piercing Shot | lance | 14 | 40 | 14 | 8s | silver | - | 1.00 |
| Gunwardens | 22 | Caltrops | zone | 18 | 4 | 12 | 18s | slow:2 bleed | - | 1.50 |
| Gunwardens | 26 | Brass Turret | summon | - | - | 22 | 30s | - | summon sentry | - |
| Gunwardens | 30 | Ricochet | chain | 36 | 10 | 16 | 9s | silver | - | 2.25 |
| Gunwardens | 35 | Smoke and Powder | nova | 6 | 5 | 14 | 16s | blind | invis:0:80 | 0.43 |
| Gunwardens | 40 | Deadeye | target | 30 | 40 | 24 | 20s | silver | - | 1.25 |
| Gunwardens | 50 | Powder Keg | trap | 20 | 5 | 22 | 20s | knockup burn | - | 0.91 |
| Gunwardens | 60 | High Noon | form | - | - | 36 | 60s | - | deadeye haste:2:300 speed:1:300 strength:1:300 | - |
| Arcanum | 3 | Arcane Missile | bolt | 21 | 22 | 10 | 4s | - | - | 2.10 |
| Arcanum | 6 | Glyph of Binding | trap | 7 | 4 | 12 | 12s | root | - | 0.58 |
| Arcanum | 10 | Transmute | target | 8 | 16 | 12 | 8s | poison weak:1 | - | 0.67 |
| Arcanum | 14 | Mirror Image | self | - | - | 14 | 30s | - | invis:0:160 resist:1:160 decoy | - |
| Arcanum | 18 | Alchemical Flask | burst | 8 | 3.5 | 12 | 7s | burn poison | - | 0.67 |
| Arcanum | 22 | Time Glyph | zone | - | 6 | 20 | 30s | slow:3 | haste:1:200 | - |
| Arcanum | 26 | Chain Lightning | chain | 45 | 9 | 18 | 10s | stun | - | 2.50 |
| Arcanum | 30 | Homunculus | summon | - | - | 22 | 40s | - | summon vex | - |
| Arcanum | 35 | Philosopher's Ward | self | - | - | 16 | 25s | - | absorb:16 cleanse | - |
| Arcanum | 40 | Starfall | burst | 35 | 5 | 30 | 22s | - | - | 1.17 |
| Arcanum | 50 | Elemental Vial | cone | 9 | 6 | 18 | 10s | burn slow:2 | - | 0.50 |
| Arcanum | 60 | Magnum Opus | form | - | - | 40 | 60s | - | flight artpower regen:1:300 resist:0:300 | - |
| Nightblade | 3 | Backstab | target | 12 | 4 | 10 | 5s | bleed | - | 1.20 |
| Nightblade | 6 | Shadow Dash | dash | 7 | 9 | 10 | 6s | bleed | invis:0:30 | 0.70 |
| Nightblade | 10 | Poison Kiss | bolt | 10 | 18 | 8 | 4s | poison wither | - | 1.25 |
| Nightblade | 14 | Vanish | self | - | - | 12 | 20s | - | invis:0:120 speed:1:120 ambush | - |
| Nightblade | 18 | Blade Flurry | nova | 15 | 4 | 16 | 10s | bleed | - | 0.94 |
| Nightblade | 22 | Garrote | target | 8 | 4 | 12 | 12s | root bleed | - | 0.67 |
| Nightblade | 26 | Shadow Clone | summon | - | - | 20 | 35s | - | summon vex | - |
| Nightblade | 30 | Smoke Veil | zone | - | 5 | 14 | 25s | blind | invis:0:100 | - |
| Nightblade | 35 | Throat Slit | blink | 16 | 2 | 18 | 14s | bleed | - | 0.89 |
| Nightblade | 40 | Deadly Poison | self | - | - | 12 | 30s | - | venomblade | - |
| Nightblade | 50 | Death Mark | target | - | 30 | 14 | 24s | mark mark2 | - | - |
| Nightblade | 60 | Phantom | form | - | - | 36 | 60s | - | invis:0:300 speed:2:300 ambushall | - |
<!-- ARTS:END -->

### 6.1 Audit of the bloodline arts
* The grammar already gives every art of a house a different shape or status; no two arts of one bloodline share both. Across pacts
  the shapes repeat (13 houses have a cone and a nova) but the statuses, elements and props differ (docs/ART_FX.md).
* The five outliers the review named were the control spells that traded all damage for a status, and Caltrops. Re-tuned in the fix pass
  (damage total / energy cost, per energy in brackets, before then after); `python tools/spell_table.py --flags` now flags nothing:

| Art | Before | After |
|---|---|---|
| Moon Eclipse (nova) | 8 / 24 (0.33) | 14 / 22 (0.64) |
| Glacial Roar (nova) | 5 / 14 (0.36) | 8 / 14 (0.57) |
| Grasping Roots (burst) | 4 / 14 (0.29) | 7 / 14 (0.50) |
| Glyph of Binding (trap) | 4 / 12 (0.33) | 7 / 12 (0.58) |
| Caltrops (zone) | 2 a second for 15s = 30 / 10 (3.00), cooldown 18s | 1.5 a second for 12s = 18 / 12 (1.50), cooldown 18s; zones also share the 15-tick hit gap per target, so stacking them no longer multiplies it |

* Changes that touch all of them: they never refuse a cast for lack of a target (section 2); their damage goes through the one method
  (holy and silver multipliers moved from `strike` into the element); the double mastery on equipped arts is gone; area arts skip
  friends, thralls, townsfolk, armour stands and other players and look at 24 foes at most; zones hit through the gap (15 ticks).

## 7. What is not done
* Nothing from the old integration list is open any more (section 8): Might is wired, the legacy arts go through `legacyHit`, and the
  Nightblade no-target case dashes through shadow.
* No dedicated-server profile of many real casters; the budgets are proven by a synthetic stress (docs/TESTING.md).
* Hit reactions are the vanilla hurt animation plus the particle on the struck creature; no custom hurt poses.
* The camera kick has no per-art tuning beyond the strength passed by the cast.
* No new sound files: layered vanilla sounds at the releases, the existing `art.*`, `skill.*` and `innate.*` ids elsewhere.
* The arts of three bloodlines still show the older prop recipes when cast with no target (the rune and the burst are particles; the
  props belong to the targeted cast).

## 8. Integration (done)

Three things were left for the integrator by the first spell pass. All are in the tree now:

1. **Power scaling.** `Spellcraft.powerHook = Might::spellMult;` in `Noctis.java`. It is the only place spell damage scales with the
   player. `Might.spellMult(level, stage)` is `(1.30 + 0.028 (level - 1) + stage bonus) x artGear(level)`: since 21/12/2026 it also
   climbs the gear tiers of the weapons (`ART_LEVEL` 1, 18, 40, 70, 100 against `ART_GEAR` 1.0, 1.3, 1.6, 1.9, 2.0), because the
   simulation showed arts delivering only 9 to 28% of the weapon damage of the same fight when swords went up five tiers and arts none.
   The multiplier is x8.54 at the cap (was x4.27); `MightTest` keeps it under 10.
2. **Legacy signature arts.** Every direct hit of `Bloodline.art` and the blunderbuss is `Spellcraft.legacyHit(p, m, base, line)`:

   | Art | Call now | What changed in play |
   |---|---|---|
   | Blunderbuss (7 pellets) | `legacyHit(p, m, BLUNDERBUSS_PELLET (3), GUNWARDEN)` | every pellet lands (it used to be the first only); SILVER x1.5 replaces the 6 against 4 rule |
   | Vesper | `legacyHit(p, m, 6, VESPER)` (hits++ heals as before) | cap, combos, half armour |
   | Strigoi | `legacyHit(p, m, 4, STRIGOI)` | cap, combos |
   | Lilin | `legacyHit(p, m, 9, LILIN)` | cap, combos |
   | Draugr | `hit.add(m) && legacyHit(p, m, 8, DRAUGR)` | half armour (PHYS), cap |
   | Dawn | `hit.add(m) && legacyHit(p, m, 7, DAWN)` | HOLY: x2 against the undead and vampires |
   | Gunwarden | `legacyHit(p, m, 12, GUNWARDEN)` | SILVER x1.5 replaces the 18 against 12 rule |
   | Arcanum | `legacyHit(p, m, 6, ARCANUM)` | cap, combos |
   | Nightblade, no target | `legacyHit(p, m, 6, NIGHTBLADE)` in the dash | scaled and capped like any hit |

   Design: one scaling point (`powerMult`), one set of rules (`hit`), and a base number that the art never touches. A new legacy art
   must pass its raw base and never `Might.spellMult` itself.
3. **The `No target in sight.` dead end** (NIGHTBLADE) calls `Spellcraft.shadowDash(p)` (a six-block dash through shadow that cuts
   what it passes and primes the ambush; it plays its own sound).

`Spellcraft.duel(player, ticks)` is the only switch that lets two players hurt each other with spells and only when the server turned
`spellPvp` on; a duel system should call it for both players when the duel starts.

## 9. Gallery and what it shows (spell visuals pass of 21/12/2026, second pass 22/12/2026; observed in the preview client)

**Second pass, 22/12/2026: sequences instead of stills.** A still cannot show a trail, so `SpellShowcase` now photographs six frames at fixed
ticks after the cast (+2, +4, +7, +11, +16, +24) and `tools/spell_sheet.py --strip` lays them out a row a spell (the tick in the corner of
each cell). Aimed arts and rushes are cast from behind and the camera swings a quarter turn at +2, because a beam or a bolt seen along its
own axis is a dot (the first sequences were shot from the caster's eyes and showed nothing of the beams: that is why the swing is there).
The old five stills sheets are gone. New sheets, every spell of the game:

* The fifteen innate powers: [vampire](gallery/spells-seq-vampire.png), [werewolf](gallery/spells-seq-werewolf.png), [hunter](gallery/spells-seq-hunter.png).
* The 36 pact arts and three forms: [vampire](gallery/spells-seq-pact-vampire.png), [werewolf](gallery/spells-seq-pact-werewolf.png), [hunter](gallery/spells-seq-pact-hunter.png), [buffs, shields and forms](gallery/spells-seq-pact-misc.png).
* A curated dozen of bloodline arts, [the redone ones](gallery/spells-seq-arts.png) (Icicle Lance, Chain Lightning, Deadeye, Earthquake, Moon Eclipse, Stormcaller, Judgment, Blood Bolt).
* All 156 bloodline arts, two frames each (+4 and +10), one sheet a bloodline: [Vesper](gallery/spells-blood-vesper.png), [Strigoi](gallery/spells-blood-strigoi.png), [Lilin](gallery/spells-blood-lilin.png), [Draugr](gallery/spells-blood-draugr.png), [Frostfang](gallery/spells-blood-frostfang.png), [Moonhowl](gallery/spells-blood-moonhowl.png), [Bloodmaw](gallery/spells-blood-bloodmaw.png), [Thornhide](gallery/spells-blood-thornhide.png), [Dawn](gallery/spells-blood-dawn.png), [Gunwardens](gallery/spells-blood-gunwardens.png), [Arcanum](gallery/spells-blood-arcanum.png), [Nightblade](gallery/spells-blood-nightblade.png), [Bjornheim](gallery/spells-blood-bjornheim.png).

**What changed (second pass).**

* **Pact arts and innate powers now use the layered cues.** Hemorrhage Lance and Hunter's Mark: BEAM. Blood Puppet, Exsanguinate and Grapple: CHAIN
  (the hook is a taut chain of links). Stormcaller (pact art): LIGHTNING from 26 blocks up to each target, the visual-only vanilla bolt only as a
  fallback. Thorn Volley: five of its nine rays are BOLTs. Volley: six of its twelve arrows are streaks. Net Launcher and the Crossbow Sentry: BOLT.
  Night Rush: a violet BEAM ribbon along the dash; Judgment: one BEAM pillar from the clouds instead of a column of sparks; Sunburst: the ball is a
  BOLT (the server keeps its sparks only when the cue cannot be sent); Pounce: a BOLT streak. Cues go through `SpellCue.coloured` (explicit colour,
  the family of the caster's bloodline) and the same 40 a tick budget; every one has a server fallback.
* **Bloodline arts.** Deadeye (a TARGET shape) is now a tight BOLT with its own impact and the bullet prop is gone (muzzle flash and a spark where it
  lands remain); Icicle Lance lost the flying lance prop (a pale shard at the hand, a small frost flower where it ends: the lance is the beam);
  Chain Lightning lost its crystal on every foe (one small rune ring each); far single-target spells with nothing under the crosshair fly as a BOLT
  and dashes draw a BEAM ribbon. The server impact (`SpellKit.impact`) is skipped when the client draws its own (it was drawn twice).
* **Declutter.** The impact flash was a camera-facing quad of 2 blocks (`.9 x big`) that at six blocks hid the foe behind a blob of pixels: now
  `.42 x big` at most `.75`, the muzzle and lightning flashes `.4`, six sparks instead of ten. Earthquake: four root vines and five briars instead of
  eight and ten, shorter lives, a smaller vine at the feet. Moon Eclipse: a disc of `sz.6` (was `1.1`), three runes (was six), shorter lives.
* **Night Rush framing.** The capture put the first husk at the camera (the dash ends 9.5 blocks away, the camera 4 behind: 5.5, where the husk stood):
  the husks now stand at 5, 7.5 and 10 blocks and the camera swings. The red husk was the hurt flash of a husk the rush had just cut.

**Reads well now (observed in the sequences):** Hunter's Mark (a golden beam to the marked husk), Net Launcher (a pale bolt, then the net), Earthquake
(a ground seal with a few roots, no wall of them), Moon Eclipse (a compact disc over the ring), Icicle Lance and Blood Bolt (a streak with a trail
from the hand to the husks), Stormcaller (columns where the bolts landed), the fifteen powers and the 36 pact arts as sheets, and most of the 156
bloodline arts as one still each: none is a coloured box.

### First pass (21/12/2026): the layered styles

**What was ugly and what was done.** Blood Bolt and Crimson Chain were drawn as one fat red 3D prop (a 40 pixel long box with a
ten pixel head: it read as a cannon) plus a server streak of dust. They are now built in layers on the client (`SpellCue` styles
BOLT, BEAM, LIGHTNING and CHAIN, drawn by `SpellLight`, no new packet type: the style is the last enum value, and the cue budget of 40
a tick still applies; a client that cannot take the cue falls back to the old streak):

* **BOLT** (every `Shape.BOLT` art): a travelling head (white END_ROD core, the colour of the spell around it, a rotating halo of six
  motes), a ten point trail behind it that is thinner and darker at every step and sheds a spark now and then, and at the end an impact:
  a camera-facing flash quad (`RiteParticle.flash`), a ring of sparks, an upward dome of the house mote, a puff of smoke and a ground
  scorch (dark flecks on the block below plus rising smoke and embers for six ticks).
* **BEAM** (lances and pierce traces): a coloured sheath with jitter, a helix around it, a white pulse that runs down it, a muzzle flash
  with sparks at the hand and the same impact at the end.
* **LIGHTNING** (storm and arcane chains): jagged segments with a flickering offset, short forks off the main line, spark bursts at
  the strike and a flash where it lands.
* **CHAIN** (all the other chains): links that alternate their plane and sag under their own weight, forming from the hand to the foe
  in four ticks, with drips of the house mote.
* Blood spells are drawn in crimson (`SpellCue.tone`) even for the violet Lilin line. The `lilin_blood_drop` rig was rebuilt slim (a
  round head from two crossed boxes with a white core, a twelve segment tail that thins a pixel at a time, 2.2 by 0.4 blocks against
  2.4 by 0.6 and far less bulk) and its prop is now `sz1.0`; Crimson Chain no longer spawns a bolt prop at all; the Deadeye bullet
  prop went from `sz1.4` to `sz.8` (it read as a plank).

**Still weak (be candid, second pass):**
* The beams and bolts are particle work at small sizes: in a 250 pixel cell they are a line of sparks, not a drawn bolt, and Chain Lightning and
  Deadeye are the faintest (Chain Lightning reads as a burst of electric sparks round the husks, the jagged arcs between them are hard to find in the
  frames; Deadeye is a short tracer). Nothing here shows the sound, the camera shake or the field-of-view kick.
* Night Rush: the violet ribbon is short-lived (a beam lives 9 ticks) and mostly out of frame at +4; the sequence shows the cut husk and the burst at the end
  better than the ribbon.
* The 156-art survey exposes old props that were not touched: **Arcane Missile, Transmute and Alchemical Flask** still fly a large cube-like flask or
  missile prop that reads as a box; the **Philosopher's Ward** and **Magnum Opus** books are huge; **Starfall** barely shows in two frames; Pounce of
  Moonhowl and Hunter's Pace show only a ring. The props of other arts that fly (`thorn_dart`, `war_chain`, `flask` and so on) were reviewed only
  in these two frames each.
* The player model turns red in several frames: it is the hurt flash (the preview player is hit by its own spawn conditions), not a spell colour.
* The captures use a flat grass world, four husks, night and no sound; a cave, a forest or a bright noon will read differently (the glow of a bolt is
  weakest in daylight).
* Not run: the cues in a four player fight, or with Particles set to Decreased or Minimal (the client budgets are 320, 140 and 32 a tick).
