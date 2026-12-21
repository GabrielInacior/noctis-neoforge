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

## 1. The one damage method

All damage of every art and power goes through `Spellcraft.hit(player, target, base, element)`:

`damage = base x levelMult x powerMult x elementMult x combo`, then `Web.outgoing` adds the Blood Web's Art Power, crits and
lifesteal on the hit event as before.

| Term | Value |
|---|---|
| `levelMult` | `1 + 0.005 x (Blood Level - 1)`: +50% at level 100 |
| `powerMult` | `Spellcraft.powerMult(ServerPlayer)`, `1.0f` unless `Spellcraft.powerHook` is set. **Hook for wt/might**: assign `Spellcraft.powerHook = p -> multiplier` once at startup; a missing, non-finite or non-positive value counts as 1, the value is capped at 25. Nothing else in the spell code needs to change when player growth lands |
| `elementMult` | HOLY x2 against the undead and vampires; SILVER x1.5 against vampires and werewolves; the other elements have no multiplier |
| `combo` | see below, capped at x1.8 |
| Mastery | pact arts multiply by `Mastery.dmg()` in `Arts.hurt`; bloodline arts by `Mastery.dmg(p, id)` where the number is computed (fixed: it used to apply twice to bloodline arts cast from the wheel) |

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
* **Budgets.** One cast or release sends at most 200 particles (`SpellKit.PARTICLES`); delayed releases 96, flights 32, snares 3 and
  fields 4 per caster. Nothing survives a server stop.
* **Camera kick.** Big casts send a `SpellCue.KICK` (no new packet): a roll, pitch and yaw shake and a field-of-view kick on the
  client, strongest near the cast and gone beyond 30 blocks. `spellShake` (on/off) and `spellShakeScale` (0 to 1.5) in
  `config/noctis-common.toml`. No effect on the server.

## 4. The 15 innate powers

Cost and cooldown are the old table (`Powers.COST` 10/12/15/20/32, `Powers.CD` 5/7/13/22/30 seconds), reduced by the same
talents as before (-2 energy, -1 second, -a third for the upgrade of that slot); the reach talent adds 2 blocks. "x" is the
damage scale of section 1; all damage uses the element named.

| Power | Shape | Damage | Range / size | Status and extras | Keep or change |
|---|---|---|---|---|---|
| Vampire 1: Blood Tide | wave that flies, pierces | 7 BLOOD per foe (16 foes at most) | 13 blocks, 1.7 wide | bleeds 3s; heals 1.5 per foe up to 8; aim assist | was 4 damage and a drain of nearby foes, targets needed. Now a crest of blood that breaks where it ends |
| Vampire 2: Night Rush | dash strike | 6 SHADOW per foe passed | 9 blocks | slows 1.5s; untouchable 8 ticks; Speed II 4s; slow falling | was a plain push. Now cuts what it passes |
| Vampire 3: Gloom | ground pool (field) | 1.5 SHADOW a second to foes inside | radius 6, 7s, aimed up to 18 blocks | weakness, slowness II, blind 2s at the start; marks the foes Shrouded (x1.4 from blood and shadow); you gain Speed I inside | was a weakening pulse needing monsters |
| Vampire 4: Crimson Ward | ward and pulse | 2 BLOOD pulse | 3.4 blocks | absorption 6 x scale, regeneration 8s, 15% lifesteal 8s, knocks foes back | was absorption and regeneration; no pulse or lifesteal |
| Vampire 5: Soul Harvest | wind-up 14 ticks, then circle | 10 BLOOD per foe | radius 9 | heals 2.5 per foe up to 14, +3 energy per kill, absorption 3 + 2 per foe even with no foes | was an instant drain needing monsters |
| Werewolf 1: Rending Howl | cone of sound | 5 PHYS | 9 blocks, about 60 degrees | throws foes back, weakens them, they flee | was 6 damage and a push; needed monsters |
| Werewolf 2: Pounce | feral leap, landing shockwave | 7 PHYS around the landing | leaps up to 12 blocks, shock radius 3.8 | Strength II 4s; foes weakened and thrown | was a push and a buff, no impact |
| Werewolf 3: Frost Roar | nova | 3 FROST | radius 8 | deep freeze 4s (Slowness VII), weakness; frozen foes shatter under PHYS, STORM, SILVER, ARCANE | was a slow only |
| Werewolf 4: Iron Hide | ward | none | self | Resistance II 8s, absorption 6 x scale, thorns and no knockback 8s | was resistance and regeneration |
| Werewolf 5: Moonquake | ground telegraph, three shocks | 5, 5, 6 PHYS | aimed up to 14 blocks, radius 7.5 | throws foes skyward and slows; frozen foes shatter; screen shake | was an instant 14 damage; needed monsters |
| Hunter 1: Sunburst | projectile ball, detonation | 6 HOLY | 20 blocks, blast radius 3.4 | ignites 3s, blinds 1.5s, pushes; x2 against the undead; aim assist | was 5 damage and fire needing monsters |
| Hunter 2: Wind Step | blink and snare | 6 SILVER from the snare | 10 blocks; snare radius 2.4 for 10s | Speed II 3s, a moment of Resistance; the snare bursts on the first foe | was a push and a buff |
| Hunter 3: Inquest | reveal pulse | none | radius 14 | Glowing and weakness 10s, removes invisibility, marks (+30% damage 8s); Night Vision 12s for you | was reveal and weaken on monsters in sight |
| Hunter 4: Sanctuary | hallowed field | 2.5 HOLY a second to the unholy | radius 5, 8s | you, other players and your pets get Regeneration II and Resistance; undead, vampires and werewolves burn and are pushed out | was a self buff |
| Hunter 5: Judgment | seal, pillar, burning ground | 14 HOLY, then 2 a second for 4s | aimed up to 24 blocks, radius 4.5 | ignites, blinds; strong screen shake | was an instant 12 damage and a brand; needed monsters |

### 4.1 Review notes
* No two powers share a shape inside a pact, and no two pacts share an effect with different colours: the dash of the vampire cuts through
  foes along the ground, the leap of the werewolf lands in a shockwave, the hunter's step is a blink that leaves a trap. The three
  slot-4 powers are a drain circle, a three-shock quake and a pillar of light.
* Weakest before the pass: the slot 0 and slot 2 powers (tiny fixed numbers, no shape). Strongest now: Soul Harvest and Judgment, both
  with a wind-up the player can read and a payoff. Judgment's burning ground keeps working with nothing in it.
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
| Lilin | 35 | Moon Eclipse | nova | 8 | 7 | 24 | 18s | blind slow:1 | - | 0.33 (flag) |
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
| Frostfang | 6 | Glacial Roar | nova | 5 | 6 | 14 | 12s | slow:3 fear | - | 0.36 (flag) |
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
| Thornhide | 10 | Grasping Roots | burst | 4 | 4 | 14 | 12s | root | - | 0.29 (flag) |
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
| Gunwardens | 22 | Caltrops | zone | 30 | 4 | 10 | 18s | slow:2 bleed | - | 3.00 (flag) |
| Gunwardens | 26 | Brass Turret | summon | - | - | 22 | 30s | - | summon sentry | - |
| Gunwardens | 30 | Ricochet | chain | 36 | 10 | 16 | 9s | silver | - | 2.25 |
| Gunwardens | 35 | Smoke and Powder | nova | 6 | 5 | 14 | 16s | blind | invis:0:80 | 0.43 |
| Gunwardens | 40 | Deadeye | target | 30 | 40 | 24 | 20s | silver | - | 1.25 |
| Gunwardens | 50 | Powder Keg | trap | 20 | 5 | 22 | 20s | knockup burn | - | 0.91 |
| Gunwardens | 60 | High Noon | form | - | - | 36 | 60s | - | deadeye haste:2:300 speed:1:300 strength:1:300 | - |
| Arcanum | 3 | Arcane Missile | bolt | 21 | 22 | 10 | 4s | - | - | 2.10 |
| Arcanum | 6 | Glyph of Binding | trap | 4 | 4 | 12 | 12s | root | - | 0.33 (flag) |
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
* Flagged rows are all control spells that trade damage for a status (Moon Eclipse, Glacial Roar, Grasping Roots, Glyph of Binding)
  and Caltrops, a cheap 18-second zone; none was changed. Caltrops is the one to watch in the first live test.
* Changes in this pass that touch all of them: they never refuse a cast for lack of a target (section 2); their damage goes through
  the one method (holy and silver multipliers moved from `strike` into the element); the double mastery on equipped arts is gone;
  area arts skip friends, thralls, townsfolk and armour stands and look at 24 foes at most.

## 7. What is not done
* Hit reactions are the vanilla hurt animation plus the particle on the struck creature; no custom hurt poses.
* The camera kick has no per-art tuning beyond the strength passed by the cast.
* No new sound files: layered vanilla sounds at the releases, the existing `art.*`, `skill.*` and `innate.*` ids elsewhere.
* The arts of three bloodlines still show the older prop recipes when cast with no target (the rune and the burst are particles; the
  props belong to the targeted cast).
