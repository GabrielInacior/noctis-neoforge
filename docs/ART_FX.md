# Bloodline art effects (0.3.2)

Every bloodline has its own visual language: a set of 3D props (rigs `afx_<line>_<name>`), its own particle behaviours and its own
way of using mastery. The rule from the owner: no art, boss or ally may be "the same thing in another colour". Bosses keep their
ten signature props (`Fx.Shape`); the bloodline arts use only the props below, and no two bloodlines share a silhouette.

How it works: `Spellcraft` decides damage, targets and placement on the server (unchanged). `ArtFx` (server) then spawns the art's
recipe: a list of layers (prop, pattern, count, size, life, spread) with a mastery rule per layer. The props are the same
non-colliding client-rendered `Fx.Prop` entities as the boss props, animated by code (`ArtFx.DEFS`: animation, size, spin, rise,
fade) and by their own `idle` clips. Generators: `python tools/art_fx.py [line ...] [--sheet]` (see TOOLS.md).

## Prop roster (what each rig is, and what it is for)

Conventions are in `tools/art_fx_lib.py`: kinds `stand` (feet on the ground), `fly` (tip toward -z, centred 6 px up), `sweep` (crescent
in the x/up plane), `ground` (flat, at most 48 px across). 16 px = 1 block. Each prop has its palette baked in; a glow layer where
it matters.

### House Vesper: blood, bats, duels (crimson, black ink, ivory, gold filigree)
| prop | kind | silhouette |
|---|---|---|
| `vesper_scythe_arc` | sweep | a crescent scythe-slash of blood ink: thick at the middle, tapering to hooked tips, a drip fringe along the lower edge |
| `vesper_rapier` | fly | a slim blood-forged rapier with a swept basket hilt and a bright point |
| `vesper_bat_swarm` | stand | five small bats of different sizes in a loose ring, wings flapping (idle clip) |
| `vesper_rose` | stand | a thorned stem and a blood rose that opens petal by petal (idle sway) |
| `vesper_blood_pool` | ground | a gothic rosette of blood with a gilded outer ring and ripple bands |
| `vesper_fangs` | stand | a pair of long curved fangs with a drip, upper and lower jaw (SNAP) |
| `vesper_coffin` | stand | an upright coffin with a hinged lid ajar, red mist pouring from the gap |

### Strigoi Brood: predation, plague, eyes and wings (bile green, bruise purple, bone, rot yellow)
| prop | kind | silhouette |
|---|---|---|
| `strigoi_eye` | stand | a bloodshot eyeball on a sinew stalk, veins, a slit pupil, two small tendrils |
| `strigoi_talon` | stand | three long shadow talons bursting up, hooked, ridged, a torn-earth base |
| `strigoi_tendril` | stand | a barbed sinew tendril, curved, with a spade tip (lash) |
| `strigoi_plague_bat` | fly | a ragged diseased bat, torn membrane wings, green glow in the mouth, flapping |
| `strigoi_spore_cloud` | stand | a puffy cloud of rot: clustered lumpy spheres with sickly spots and floating spores |
| `strigoi_maw` | ground | a toothed burrow mouth in the earth, ringed with two rows of teeth |

### Lilin Coven: hexes and glyph geometry (violet, magenta, pale rose, ink black)
| prop | kind | silhouette |
|---|---|---|
| `lilin_hex_glyph` | ground | a witch circle: nested rings, an inverted triangle, a crescent and tick marks; counter-rotating inner ring |
| `lilin_hex_brand` | stand | a floating brand: an inverted triangle holding a closed eye, three small orbiting dots |
| `lilin_blood_drop` | fly | a teardrop of blood with two trailing ribbons and a glossy highlight |
| `lilin_marionette` | stand | a puppeteer's cross-bar with five strings falling to small hooks, hanging in the air |
| `lilin_boil_orb` | stand | a seething sphere of blood with bubbles breaking its surface and a steam crown |
| `lilin_eclipse` | stand | an upright black moon disc with a violet corona flare (rotating) |
| `lilin_ward_rune` | stand | a floating slab of violet glass carved with a blood rune, small and steady (orbits) |

### Draugr Host: bone, rust, chains, graves (rust orange, bone ivory, iron grey, grave moss)
| prop | kind | silhouette |
|---|---|---|
| `draugr_axe` | fly | a notched, rusted, bone-handled great axe with blood on the blade (spins) |
| `draugr_chain_ring` | ground | a ring of heavy chain links with a hook at four points, lying flat |
| `draugr_grave_spike` | stand | a jagged cracked slab of earth with bone shards and a rusted spearhead through it |
| `draugr_tombstone` | stand | a leaning cracked tombstone with a carved cross and moss, a skull on top |
| `draugr_banner` | stand | a ragged war standard: tall pole, a tattered cloth with a skull emblem, iron finial |
| `draugr_cleave_arc` | sweep | a broad, notched, rust-edged great-sword slash, jagged on its outer edge |
| `draugr_grave_hand` | stand | a skeletal arm and hand clawing out of the soil, a rusted bracer on the wrist |

### Frostfang: ice, rime and wolves of winter (ice blue, white rime, deep navy)
| prop | kind | silhouette |
|---|---|---|
| `frost_claw` | sweep | three parallel ice-claw slashes, each a tapered curved blade with frost spikes |
| `frost_ice_lance` | fly | a long faceted spear of ice, a needle tip, trailing rime feathers |
| `frost_rime_wolf` | stand | a howling wolf head and chest sculpted in ice, mouth open, breath of frost |
| `frost_snowflake` | stand | a big six-armed snowflake crystal standing upright, each arm branched, rotating |
| `frost_ice_block` | stand | a rough cube of ice with a dark silhouette frozen inside and cracked corners |
| `frost_boulder` | stand | a lumpy snow-and-rock boulder wrapped in rime with icicles hanging |
| `frost_ice_plate` | stand | a curved overlapping pair of ice armour plates (a pauldron) glinting, small (orbits) |

### Moonhowl Pack: lunar light and spirit wolves (silver, pale lavender, midnight blue)
| prop | kind | silhouette |
|---|---|---|
| `moonhowl_moon_wolf` | fly | a spectral wolf in mid-leap, long body, flowing mane and tail ribbons, glowing eyes (not a vanilla wolf) |
| `moonhowl_moon_ring` | ground | two concentric silver rings notched with crescents and paw marks, counter-rotating |
| `moonhowl_crescent` | sweep | a thin silver crescent blade with a pearl at the centre and a light trail |
| `moonhowl_moonbeam` | stand | a column of moonlight: a pale core, a wider veil, drifting motes, a silver base ring |
| `moonhowl_star_shard` | fly | a faceted four-point star shard with a comet tail |
| `moonhowl_moon_disc` | stand | an upright full moon with craters, a silver halo ring, and two small stars |
| `moonhowl_paw_glyph` | ground | a glowing silver paw print with four toes and a ring of small crescents |

### Bloodmaw Ravagers: brute rage (raw red, bone, soot black, iron)
| prop | kind | silhouette |
|---|---|---|
| `bloodmaw_claw` | sweep | three huge ragged claw slashes, torn and uneven, hot red core, soot edge |
| `bloodmaw_blood_fang` | stand | a huge blood-stained fang erupting at a slant from a ring of torn ground |
| `bloodmaw_shockwave` | ground | a cracked ring of upthrust rubble slabs and bone fragments (expands) |
| `bloodmaw_skull` | fly | a horned trophy skull with a cracked jaw and an ember glow in its sockets (spins) |
| `bloodmaw_war_chain` | fly | a heavy iron chain of five links ending in a barbed hook |
| `bloodmaw_totem` | stand | a bone totem pole: stacked skulls, a boar-jaw crown, hanging teeth strings and a red banner |
| `bloodmaw_rage_mask` | stand | a snarling tusked boar-demon face, flat and large, red flames licking up from it |

### Thornhide Circle: druids (leaf and moss green, bark brown, amber, petal pink)
| prop | kind | silhouette |
|---|---|---|
| `thornhide_vine` | stand | a thick writhing vine with a curl, leaves and small thorns, erupting from soil |
| `thornhide_briar` | stand | a burst of briar spikes: a dense fan of curved thorned canes from one root |
| `thornhide_antler` | stand | a pair of great stag antlers rising from a mossy skull-cap, glowing amber tines |
| `thornhide_seed` | fly | a spiky seed pod with a ember-amber heart and two small wings |
| `thornhide_leaves` | stand | a whirling stack of five leaves around a stem, each a different leaf shape (spins) |
| `thornhide_bloom` | stand | a giant flower on a stem: layered petals open, a golden centre releasing pollen |
| `thornhide_thorn_dart` | fly | a long barbed thorn with a green-glow tip and tuft of fletching leaves |

### Dawn Order: sun and holy light (gold, warm white, cream, sky blue)
| prop | kind | silhouette |
|---|---|---|
| `dawn_light_lance` | fly | a spear of pure light: a diamond head, a winged shaft, a trail of rays |
| `dawn_halo` | stand | a golden halo ring with a ring of small radiant spikes, tilted, rotating |
| `dawn_smite_pillar` | stand | a column of light with feathered wings at its base and a cross-flare at the top |
| `dawn_sun_circle` | ground | a consecrated circle: a sun in the middle, cross arms, a ring of rays and a rune border |
| `dawn_bell` | stand | a cathedral bell hanging from a small yoke, gilded, with a clapper (swings) |
| `dawn_wings` | stand | a pair of large feathered wings of white and gold, mirrored, raised (flaps) |
| `dawn_sun_burst` | stand | a spiked sun disc with a face, alternating long and short flame rays (spins) |

### Gunwardens: powder, shot, brass (brass, gunmetal, powder-smoke black, spark orange, silver)
| prop | kind | silhouette |
|---|---|---|
| `gunwarden_bullet` | fly | a silver ball with a spiral tracer and a hot tip |
| `gunwarden_muzzle_flash` | stand | an eight-point star flash with a cone of sparks (very short-lived) |
| `gunwarden_casing` | fly | a spent brass casing with a rim and a trace of smoke (tumbles) |
| `gunwarden_caltrops` | ground | a scatter of five iron caltrops, four-spiked, some with a bright edge |
| `gunwarden_powder_keg` | stand | an iron-banded powder barrel with a lit fuse and powder spilling |
| `gunwarden_turret` | stand | a brass sentry turret on a tripod: rotating three-barrel cluster, a lens, a hopper (idle spins) |
| `gunwarden_smoke` | stand | a plume of black powder smoke: lumpy dark puffs with orange-lit underside |

### Arcanum: arcane geometry (teal, cyan, brass, parchment, deep indigo)
| prop | kind | silhouette |
|---|---|---|
| `arcanum_rune_ring` | stand | an armillary: three nested gimbal rings on different axes with runes and a bright core (idle spins) |
| `arcanum_tome` | stand | an open floating spellbook, pages fanning, glowing glyph lines (page flutter) |
| `arcanum_crystal` | stand | a hexagonal prism crystal with a facet cut, a floating pair of shards (orbits) |
| `arcanum_rift` | stand | a vertical teal tear with a jagged rim and runes around it (not the boss's violet rift) |
| `arcanum_glyph_circle` | ground | a hexagram binding glyph with square-ring borders and corner nodes, rotating |
| `arcanum_flask` | fly | a round-bottom alchemical flask, glass, with a swirling liquid and a cork |
| `arcanum_hourglass` | stand | a brass-framed hourglass with falling sand and a sparkle ring (turns) |

### Nightblades: shadow steel (black steel, indigo, smoke grey, violet gleam)
| prop | kind | silhouette |
|---|---|---|
| `nightblade_dagger` | fly | a black kukri-style dagger with a curved blade and a violet edge gleam |
| `nightblade_slash_x` | sweep | two crossed thin slash lines, sharp at both ends, violet core |
| `nightblade_smoke` | stand | a layered twist of shadow smoke: dark rolling puffs with grey edges and violet wisps |
| `nightblade_afterimage` | stand | a flat dark hooded silhouette of a person mid-stride, violet outline, translucent feel |
| `nightblade_shadow_gate` | stand | an upright oval portal of black with a violet rim and curling smoke tendrils |
| `nightblade_dart` | fly | a slim envenomed dart with green-glow tip and black fletching |
| `nightblade_death_mark` | stand | a violet skull brand inside a thin ring, hovering, with a dagger crossing it |

### Bjornheim Hold: axes, runes, bears, the ice sea (oak wood, iron, ice blue, rune-blue glow, bone, fur)
| prop | kind | silhouette |
|---|---|---|
| `bjorn_axe` | fly | a bearded throwing axe: oak haft, iron head with a rune, leather grip (spins) |
| `bjorn_rune_stone` | stand | a standing rune stone, tapered slab with carved glowing runes and moss at the base |
| `bjorn_bear_paw` | ground | a huge bear paw print stamp with five claw marks, cracked ground around it |
| `bjorn_ice_wave` | stand | a curling ice-sea wave crest with foam teeth and floating ice shards |
| `bjorn_ghost_bear` | stand | a roaring spectral bear head and shoulders in rune-blue, fur ridges, tusk-bright fangs |
| `bjorn_shield` | stand | a round viking shield: painted boss and rim, planks, a bear emblem (a ring of them forms the wall) |
| `bjorn_spear` | fly | a runic spear with a leaf-shaped head and a wolf-fur tassel, a faint gold glow |

### Turret and other props shared in code
None: the 90 rigs above are all of one bloodline. The summons keep their own `minion_*` rigs.

## Motifs (decided from each bloodline's identity)

| bloodline | language | what it never shares with another |
|---|---|---|
| House Vesper | blood ink, bats, coffin lids, roses, gilt rapiers | the scythe crescent, the bat swarm |
| Strigoi Brood | eyes, sinew tendrils, shadow talons, plague bats, maws, spore clouds | the watching eye on a stalk, the toothed maw |
| Lilin Coven | glyph geometry, hex brands, marionette strings, boiling blood, eclipse | the triangle glyph, the strung puppet |
| Draugr Host | rust axes, chain rings, graves, tombstones, banners, reaching hands | the chain ring, the skeletal hand |
| Frostfang | claws of ice, rime wolves, snowflakes, ice blocks, boulders, plates | the three-claw rake, the ice cube |
| Moonhowl Pack | spirit wolves, crescents, moonbeams, moon discs, paw glyphs, star shards | the lunar crescent, the beam |
| Bloodmaw Ravagers | blazing claws, blood fangs, shock slabs, horned skulls, war chains, totems, rage masks | the burning claw triple, the rage mask |
| Thornhide Circle | vines, briars, antlers, seeds, leaf storms, blooms, thorn darts | the briar thicket, the bloom |
| Dawn Order | light lances, halos, smite pillars, sun circles, bells, wings, sun faces | the halo, the winged pillar |
| Gunwardens | bullets, muzzle flashes, brass casings, caltrops, powder kegs, turret, smoke | the casing and the keg |
| Arcanum | rune rings, tomes, crystals, rifts, glyph circles, flasks, hourglasses | the armillary ring, the hourglass |
| Nightblades | daggers, X slashes, smoke, afterimages, shadow gates, darts, death marks | the shadow gate, the afterimage |
| Bjornheim Hold | axes, rune stones, bear paws, ice waves, ghost bears, shields, spears | the ghost bear, the rune stone |

## How mastery changes what you see

Mastery levels 0 to 5 (`Mastery.level`, thresholds 6, 20, 50, 100, 180 casts). In the recipe of every art:
- Every prop grows 4% a level (`grow`, a few layers use another figure): a Paragon art is 20% larger than a Novice one.
- `moreN` adds N extra props per two levels (levels 2 and 4, so up to two steps): Vesper scythe arcs, Frost claws, Bloodmaw claws and shock slabs, Thornhide briars, bat swarms, sun burst pieces.
- `fromN` layers appear only once the art reaches level N: for example the crown of vines of Earthquake at level 3, extra halos and wings of Dawn forms at 3 and 5.
- Summons: the pack is larger (`Mastery.extra`, a pack gains one member per two levels, unchanged), and from level 4 the first member is an **alpha**: 1.4 times the size, 1.8 times the health, 1.3 times the bite, wearing a crown prop (spirit wolf: a moon ring; winter wolf: a snowflake; ravager: a rage mask; thorn stag: antlers of light; pine bear: a ghost bear above its head). Arrival props of a pack are limited to the first three members.
- Waves with several strikes (Earthquake, Bloodbath, Polar Vortex, Dawnbreak) show the first strike in full and the next ones with only the first layer at half count, so a cast never raises more than 14 props in one play (wind-up and strike are two plays).

## Summons

Each ally is a custom rig (`minion_*`, 13 of them, sheet in `docs/gallery/art-fx-summons.png`), none is a vanilla model. They are different silhouettes: Moonhowl's spirit wolf is a slim long-tailed translucent wolf with ribs of light; Frostfang's winter wolf a heavy ice-spiked wolf; Bloodmaw's ravager a hunched red boar-wolf with iron plates; Thornhide's stag walks on four legs with budding antlers; Bjornheim's pine bear is an upright bark-bear. Spirit wolves and shadow clones are drawn translucent (`MinionRenderer.getRenderType`, alpha about 65%). Every ally has a summon-in recipe (`in:<ally>`) and a leave recipe (`out:<ally>`) made of its own bloodline's props: a coffin lid and blood pool for the blood guard, a maw and spores for the grave thrall, a hex glyph for the drowned choir, a grave hand and chain ring for the legion archer, an ice block and snowflake for the winter wolf, a paw glyph and moonbeam for the spirit wolf, a shock ring and fang for the ravager, a bloom for the wasps, briars and leaves for the stag, bear paws for the pine bear, a smite pillar and sun circle for the angel, a glyph and crystal for the homunculus, a shadow gate for the clone. The Gunwarden turret is a prop that stands for the whole summon and flashes with a casing at each shot (`ArtFx.muzzle`, called from `Arts.device`).

## Particle signs

The mote that the server scatters where a prop appears, and that the client choreography (`SpellLight`) leaves along every art, is one per bloodline (`ArtFx.sign`): crimson spores (Vesper), warped spores (Strigoi), witch sparks (Lilin), ash (Draugr), snowflakes (Frostfang), end rods (Moonhowl), small flames (Bloodmaw), compost leaves (Thornhide), wax-on sparks (Dawn), fireworks (Gunwarden), enchant glyphs (Arcanum), smoke (Nightblades), soul fire (Bjornheim).

## Verification

- Implemented and tested (GameTest `noctis:artfx`, passed before the fix pass of 17/12/2026, which has not been compiled or tested yet): 90 rigs with textures and glow; 156 recipes, each only of its own bloodline's props and all different; every art casts at mastery 0 and 5 and raises props or an ally; mastery raises the total; Full Pack leads with a bigger alpha.
- Observed only on contact sheets (`docs/gallery/art-fx-<bloodline>.png`): silhouette and texture of every prop. Never seen in the game: orientation and travel of props, animation clips, glow, ghost translucency, timing of recipes, sizes (`ArtFx.DEFS` scale, rise, reach are first guesses set from the measured rig sizes).
- Not covered: the 36 common pact arts (line -1) and the three innate forms keep their old particle effects. No new sounds were recorded: props reuse the existing `art.*` and `boss.*` ids.
- Found and fixed on the way: the twelve Bjornheim arts had no `skill.<id>` sound and the cast threw a null pointer; `Spellcraft.sound` now falls back to the art's own sound id.

## Observed in game (17/12/2026)

Every non-form art was cast in the preview scene `artfx` (`NOCTIS_LINES=<line,...>`, two screenshots per art at +4 and +13 ticks,
third-person back camera, then moved off-axis so the caster's body does not hide the front, flat world, night vision). Contact
sheets: `docs/gallery/artfx-ingame-<line>.png`. The last column of the audit table below says per art whether it was seen and what
is still weak. The 13 form arts (shape FORM, one per bloodline) are not in the scene.

What the in-game shots changed:
- Size: the rigs were about twice the size the recipes assumed. `sz` of every recipe was capped by animation (thrust <= 3.4, sweep <=
  3.2, flying <= 3.0, grow/erupt/drop <= 3.2, smoke <= 2.4, flash <= 2.2) and the two smoke and flash props were scaled down
  (`gunwarden_smoke` .5, `gunwarden_muzzle_flash` .6 and no rise). A prop next to the caster is now 1 to 2.5 blocks; only Howl of the
  Moon (sky moon), Judgment (pillar) and the Great Bear are bigger on purpose. Close to the camera (a ring of smoke behind the caster)
  perspective doubles the apparent size: smoke rings now stay at 2.6 blocks and puffs are 0.75 to 0.8.
- Light: entities at night were nearly black. `FxRenderer` now lights art props with block light 14 and sky light of at least 12,
  so dark rigs (Draugr, Nightblade, Strigoi) keep their silhouette; glow layers still shine over it.
- Readability: shots fly at most 0.65 blocks a tick and live at least 10 ticks; every prop has a minimum plateau of in + out + 8 ticks;
  the particle signs were thinned (2 per cast, dust 0.5 to 0.7, no END_ROD or FIREWORK diamonds) so the models are not hidden.
- Leftovers: every prop has a bounded life (`Fx.Prop.tick` discards on the server at `tickCount >= LIFE`). Zone and trap props are
  kept in `ArtFx.armed` and discarded when the trap triggers, expires or its owner is gone (`Spellcraft` now also calls `disarm` when
  the owner is missing); `ArtFx.clear()` and the server-stop handler empty the follow tables. What looked like leaks in the first
  shots were zones, waves and allies that persist by design; the scene now clears them between casts.
- Distinct: after capping, Sanguine Volley and Blood Bolt had the same recipe; the volley is now a fan of three drops.

Still weak in game (from the last column of the table): the thin projectiles (Blood Rapier, Thrown Axe, Valkyrie Spear, Thunder
Strike, Icicle Lance, Holy Lance, Poison Kiss), Gunwarden shots whose flash outshines the bullet (Quickdraw, Fan the Hammer,
Ricochet, Explosive Round), props that are far or high (Carrion Rain, Rot Cloud, Swarm Burst, Starfall, Avalanche, Caltrops, Smoke
Veil), and flat ground discs seen from the side (Consecrate, Alpha Mark, Hunter's Pace).

## Fix pass for the weak spots seen in game (Claude, 17/12/2026)

Generators: `tools/art_fx_fix_bolts.py`, `art_fx_fix_guns.py`, `art_fx_fix_ground.py`, `art_fx_fix_pact.py` on the helpers of `art_fx_fix_lib.py`. They are loaded last by `tools/art_fx.py` (`GROUPS`) and register the same `(line, name)` keys again, so their builders replace the old ones (the old functions stay in the older files, dead). Contact sheets with before and after in three views and the box extents: `docs/gallery/art-fx-fix-<group>.png` made by `python tools/art_fx_fixsheet.py <group> [--before DIR]` (groups `bolts`, `guns`, `fall`, `rings`, `pillars`, `pact`, `pacttall`, `pactrings`). Status: implemented and seen on the sheets; NOT compiled, NOT run in the game, GameTest not run.

| # | Weak spot | What changed | Where |
|---|---|---|---|
| 1 | Thin projectiles (Blood Rapier, Thorn Bolt, Star Shards, Eclipse Bite, Bleeding Lance, Poison Kiss, Blood Bolt, Thrown Axe, Valkyrie Spear, Icicle and Holy Lance, flasks, plague bat) | Every flying rig now has a head 9 to 15 px across and a tail of four separate glowing segments that shrink and dim (the stagger of fading props, built into the rig so it costs no props). Lengths 46 to 62 px (was 30 to 46), widths 8 to 15 px (was 3 to 11). The star shard is 26 px across and turns in a bone, the axe head and the flask turn in a bone too (their Defs lost `spin`), the Eclipse Bite and Moon Fang wolves and crescents are 1.1 to 1.25 times bigger in the recipes | `art_fx_fix_bolts.py`, recipes |
| 2 | Gunwarden flash outshines the bullet | Bullet: silver ball, white-hot tip, four orange tracer segments, 7 x 7 x 39 px. Muzzle flash: a 22 px star (was 31) at `scale .42`, `life 3`, new `Def.brief()` (no `in + out + 8` plateau). New `gunwarden_impact` (spark rays and grey puffs, brief) placed with the layer key `arr1` so it appears when the shot lands (delay = distance / .65). Explosive Round adds a `gunwarden_blast` puff on its trigger | `art_fx_fix_guns.py`, `ArtFx.java` |
| 3 | Far or high props | New layer key `dly<ticks>`: the telegraph (ring, rune) is first in the recipe and shows alone for 4 to 6 ticks before the fall starts. Telegraphs added or moved first in Carrion Rain (`strigoi_maw`), Starfall, Avalanche (new `frost_rime_ring`), Thunder Strike, Hemorrhage Storm, Volley, Blood Rain (`dly6`), Rot Cloud and Smoke Veil (new `nightblade_shade_ring`). Falling props are 1.2 to 1.4 times bigger (Carrion bats 1.2, boulders 1.3, spears 1.4, lance 1.1) and have a vertical streak: the new `arcanum_star` (Starfall) has its own comet tail, `frost_boulder` has a five-step rime streak above it, bats, lances and bolts carry the tail of item 1 | `ArtFx.java` recipes, `art_fx_fix_ground.py` |
| 4 | Flat discs seen from the side | `dawn_sun_circle`, `moonhowl_paw_glyph`, `moonhowl_moon_ring`, `bjorn_bear_paw`, `lilin_hex_glyph`, `vesper_blood_pool`, `arcanum_glyph_circle`, `pact_vampire_nova`, `pact_vampire_bite`, `pact_werewolf_paw`, `quake`, `rime`, `pact_hunter_seal` get 3 to 5 standing posts of their own shape (gold candles, moon pillars, bone claws, glass spires, blood thorns, pennants) 12 to 20 px tall, so they read from the side (flat props only scale x and z, so the posts keep their height). Caltrops get four pennant posts. The expanding rings (`nova_ring`, `seal_ring`) have plain rigs because posts would smear while they spread | `art_fx_fix_ground.py` |
| 5 | Judgment and Smite | New `dawn_smite_pillar`: 127 px (7.9 blocks) tall, a base flare, five stacked drums of gold and cream, seam rings, a white core cut in 30 px chunks and a cross flare on top; Def `ghost().alpha(.75)` so it is translucent; Def scale .8 so Smite (sz 1.07) is about 6.8 blocks and Judgment (1.4) about 8.8. New `dawn_embers` (12 motes in a 5 block column that drifts up 2.5 blocks) added to both arts. The impact flash at the base is the foot flare of the pillar and Smite's `dawn_sun_burst` | `art_fx_fix_ground.py`, `ArtFx.java` |
| 6 | Powder Keg | The trigger now plays `gunwarden_blast`: a white-orange core flare, nine rounded smoke puffs lit orange from below and a ring of eight flames (43 px wide), six `gunwarden_stave` chunks (tumbling barrel staves with an iron band) thrown out with gravity, and a small flash. The grey disc is gone | `art_fx_fix_guns.py`, recipe |
| 7 | Pact props | See the table below | `art_fx_fix_pact.py`, `PactFx.java` |
| 8 | Discs too large close to the camera | `ArtFx.play`: a flat prop on `CASTER` or `RINGC` is capped at 2.5 blocks of radius; mastery `grow` still widens it. Layer key `big1` lifts the cap. Where the range is the point, the disc is now a 2.5 block disc plus an expanding ring: Sanctuary Bell (`dawn_sun_wave` r5), Howl of the Moon (`moonhowl_moon_wave` r5), Crimson Nova (`pact_vampire_nova_ring` r6), Holy Water (`pact_hunter_seal_ring` r4). `EXPAND` rings, zones (`ZONE`) and aimed discs keep their radius | `ArtFx.java`, `PactFx.java` |

Pact props (item 7):

| Prop | Before | Now |
|---|---|---|
| `pact_vampire_mist` | dark curtain | a thin funnel with ten bat-shaped wisps (23 x 13 px sprites, red eyes) spiralling up it, each on its own orbiting bone; Def alpha .62 |
| `pact_vampire_soul` | pink blob | a face (two hollow eyes, open mouth) and a tail of four wavering, thinning segments; recipes size 1.3 |
| `pact_vampire_lance`, `pact_vampire_drop` | small crystals | fat ruby lance (62 px, barbs, crossguard) and drop with a four-segment blood streak |
| `pact_werewolf_howl` | tree-like wolf | a wolf built of boxes with the head thrown back, a jaw that works and glowing eyes, and three nested crescents of boxes fanning out ahead of the muzzle; Def scale .8, alpha .75 |
| `pact_werewolf_root` | stack of cubes | two twisting rooted chains of 7 and 4 bone segments that writhe, pale thorns, torn turf and slabs of earth round the foot; recipe sizes lowered (.8 to .6) because the rig is taller |
| `pact_werewolf_hide` | pyramid | three overlapping bark plates with fur tufts and moss shimmer lines that sway |
| `pact_werewolf_bolt` | thin sprite | two crossed plates of a zig-zag bolt 7 blocks tall (blue edge, pale-blue glow, white core) with a side fork and a splash flash |
| `pact_hunter_smoke` | pile of cubes | a steel grenade canister at the front spitting a core flare and a three-tier grey cloud of nine puffs lit orange from below; Def alpha .62, recipe sizes doubled |
| `pact_hunter_jaw`, new `pact_hunter_jaw_closed` | clam | the set trap is a flat ring of toothed jaws round a pressure plate with a spring bar and chain; the snap (`jaw_snap`) is the new rig: two toothed arches standing on edge with locked teeth and a spark |
| `pact_hunter_hook`, `bolt`, `flask` | small | four-pronged grapnel with rope ring and chain trail (55 px); bolt with steel head, wooden shaft and three vanes (48 px); glass flask with shine, glowing water and droplet tail (flask spins in a bone, Def `spin` removed) |
| `pact_hunter_stake` | looks like a sword | a square timber 5 px thick with bark and a knot, a long sharpened foot, a split head and two riveted iron bands, no guard |

Not fixed or only partly: the DROP props (`frost_boulder` aside) fall as one piece and have no motion streak of their own (the stake, the net, the tombstone); the old `moonhowl_moon_wolf` and `crescent` rigs are unchanged (only their recipe sizes grew); `bjorn_axe` and `arcanum_flask` lost their rune and spiral detail to gain size; the translucent pillar is a Def alpha over solid boxes, so the drums show their back faces blended; `nightblade_shade_ring` and `frost_rime_ring` are new designs not yet seen with the recipes; every size and delay is an estimate from the sheets.

## Weak props (to redo first when seen in game)

`vesper_fangs` (reads like a trestle), `moonhowl_moon_wolf` (small, low detail at 1x), `frost_snowflake` (busy), `moonhowl_star_shard` (thin plates), `strigoi_spore_cloud` (boxy puffs), `nightblade_smoke` (lumpy), `dawn_light_lance` (cluttered, small), `dawn_smite_pillar` (messy top flare), `bloodmaw_shockwave` (grey slabs), `bloodmaw_war_chain` and the two thorn projectiles (thin at 1x), `lilin_blood_drop` (leaf-like from the side), `draugr_chain_ring` (small links), flat decals (`moon_ring`, `paw_glyph`) that read only from above.

## Art by art audit (generated by `python tools/art_fx_doc.py`)

The "before" column is what the shape gave: all arts of a shape looked alike and differed only in tint and in the particle each family used. "now" lists the layers of the recipe: the prop, its pattern, and how mastery changes it.

<!-- AUDIT -->
| # | art | bloodline | shape | before | now (props, pattern, mastery) | seen in game |
|---|---|---|---|---|---|---|
| 39 | Riposte | House Vesper | TARGET | a dust thread to the foe and a dust puff on it | `vesper_scythe_arc` target (+1 per 2 levels); `vesper_rapier_thrust` mid; `vesper_scythe_arc` target (from level 4) | yes |
| 40 | Crimson Waltz | House Vesper | DASH | dust along the path and a thread | `vesper_scythe_arc` trail (x3, +1 per 2 levels); `vesper_rose` trail (x2) | yes |
| 41 | Sanguine Thrust | House Vesper | LANCE | the same dust thread, pierce along a line | `vesper_rapier_thrust` front; `vesper_rapier` line (x4, +1 per 2 levels); `vesper_bat_swarm` aim (from level 3) | yes |
| 42 | Noble Blood | House Vesper | SELF | a rising crown of tinted dots around the caster | `vesper_rose_orbit` orbit (x3, +1 per 2 levels); `vesper_blood_pool` caster | yes |
| 43 | Masquerade | House Vesper | SELF | a rising crown of tinted dots around the caster (**duplicate of Noble Blood**) | `vesper_bat_swarm` caster; `vesper_bat_orbit` orbit (x2, +1 per 2 levels) | yes |
| 44 | Blood Rapier | House Vesper | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `vesper_rapier` shot | yes, weak: small rapiers, short flight |
| 45 | Court of Knives | House Vesper | NOVA | ring of tinted dots expanding (wave cue) | wind-up `vesper_blood_pool` caster; `vesper_scythe_arc` ring (x6, +2 per 2 levels); `vesper_rapier` burst (x6, from level 2) | yes |
| 46 | Dominate | House Vesper | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Riposte**) | `vesper_blood_pool` target; `vesper_rose` over (x1); `vesper_fangs` target (from level 4) | yes |
| 47 | Exsanguine Kiss | House Vesper | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Riposte**) | `vesper_fangs` target; `vesper_bat_swarm` over (+1 per 2 levels) | yes |
| 48 | Scarlet Ballroom | House Vesper | ZONE | a ground ring of tinted dots pulsing each second | `vesper_blood_pool` zone; each second `vesper_rose` ring (x5, +1 per 2 levels); each second `vesper_bat_swarm` ring (x2, +1 per 2 levels) | yes |
| 49 | Vesper Guard | House Vesper | SUMMON | a gate cue and dust, then the ally | `vesper_blood_pool` caster | yes |
| 50 | Endless Night | House Vesper | FORM | a rising crown of dots and a dust column | `vesper_bat_orbit` orbit (x3, +1 per 2 levels); `vesper_scythe_arc` ringc (x5); `vesper_blood_pool` caster; `vesper_coffin` behind (from level 3) | no (form, not in the scene) |
| 51 | Plague Claw | Strigoi Brood | CONE | fan of tinted dust and a sweep of dots | `strigoi_tendril` fan (x3, +1 per 2 levels); `strigoi_talon` fan (x2, from level 3) | yes |
| 52 | Swarm Burst | Strigoi Brood | BURST | the same ring cue at the aim point, with shard dots | `strigoi_plague_bat` burst (x6, +2 per 2 levels); `strigoi_eye` aim | yes, weak: small bats and eye far off |
| 53 | Grave Step | Strigoi Brood | BLINK | two dust puffs and a gate cue | `strigoi_maw` caster; `strigoi_maw` aim; `strigoi_talon` ringc (x4, from level 2) | yes |
| 54 | Rot Cloud | Strigoi Brood | ZONE | a ground ring of tinted dots pulsing each second | `strigoi_maw` aim; `strigoi_spore_cloud` zone; each second `strigoi_spore_cloud` ring (x3, +1 per 2 levels) | yes, weak: cloud far from the caster |
| 55 | Ambush | Strigoi Brood | SELF | a rising crown of tinted dots around the caster | `strigoi_eye_orbit` orbit (x2, +1 per 2 levels); `strigoi_maw` caster | yes |
| 56 | Grave Horde | Strigoi Brood | SUMMON | a gate cue and dust, then the ally | `strigoi_maw` caster | yes |
| 57 | Contagion | Strigoi Brood | CHAIN | tinted dust arcs between foes | `strigoi_spore_cloud` hits (x3, +1 per 2 levels); `strigoi_plague_bat` shot | yes |
| 58 | Night Feast | Strigoi Brood | TARGET | a dust thread to the foe and a dust puff on it | `strigoi_talon` target (x1); `strigoi_tendril` ring (x4, +1 per 2 levels) | yes |
| 59 | Catacomb Shroud | Strigoi Brood | NOVA | ring of tinted dots expanding (wave cue) | wind-up `strigoi_maw` caster; `strigoi_spore_cloud` ring (x6, +1 per 2 levels); `strigoi_eye` ring (x4, from level 3) | yes |
| 60 | Carrion Rain | Strigoi Brood | BURST | the same ring cue at the aim point, with shard dots (**duplicate of Swarm Burst**) | `strigoi_maw` aim; `strigoi_plague_bat` rain (x5, +2 per 2 levels); `strigoi_spore_cloud` aim (from level 2) | yes, weak: bats high above the frame |
| 61 | Deathless Sleep | Strigoi Brood | SELF | a rising crown of tinted dots around the caster (**duplicate of Ambush**) | `strigoi_spore_cloud` caster; `strigoi_eye_orbit` orbit (x3) | yes |
| 62 | Nosferatu | Strigoi Brood | FORM | a rising crown of dots and a dust column | `strigoi_eye_orbit` orbit (x3, +1 per 2 levels); `strigoi_plague_bat` ringc (x6, +2 per 2 levels); `strigoi_talon` ringc (x5, from level 3) | no (form, not in the scene) |
| 63 | Blood Bolt | Lilin Coven | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `lilin_blood_drop` shot | yes |
| 64 | Hex of Frailty | Lilin Coven | TARGET | a dust thread to the foe and a dust puff on it | `lilin_hex_brand` over; `lilin_hex_glyph` target | yes, weak: brand floats high |
| 65 | Crimson Chain | Lilin Coven | CHAIN | tinted dust arcs between foes | `lilin_blood_drop` shot; `lilin_hex_glyph` hits | yes |
| 66 | Sigil Ward | Lilin Coven | SELF | a rising crown of tinted dots around the caster | `lilin_ward_rune` orbit (x3, +1 per 2 levels); `lilin_hex_glyph` caster | yes |
| 67 | Boiling Blood | Lilin Coven | BURST | the same ring cue at the aim point, with shard dots | `lilin_boil_orb` aim; `lilin_boil_orb` ring (x5, +1 per 2 levels) | yes |
| 68 | Coven Circle | Lilin Coven | ZONE | a ground ring of tinted dots pulsing each second | `lilin_hex_glyph` zone; each second `lilin_hex_brand` ring (x3, +1 per 2 levels) | yes |
| 69 | Sanguine Volley | Lilin Coven | BOLT | tinted dust thread from the eyes to the hit, per-line mote (**duplicate of Blood Bolt**) | `lilin_blood_drop` fan (x3) | yes |
| 70 | Puppet Strings | Lilin Coven | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Hex of Frailty**) | `lilin_marionette` over; `lilin_hex_glyph` target | yes |
| 71 | Moon Eclipse | Lilin Coven | NOVA | ring of tinted dots expanding (wave cue) | wind-up `lilin_hex_glyph` caster; `lilin_eclipse` aim; `lilin_ward_rune` ring (x6, +1 per 2 levels) | yes |
| 72 | Hemorrhage Storm | Lilin Coven | BURST | the same ring cue at the aim point, with shard dots (**duplicate of Boiling Blood**) | `lilin_hex_glyph` aim; `lilin_boil_orb` rain (x5, +1 per 2 levels) | yes |
| 73 | Raise the Drowned Choir | Lilin Coven | SUMMON | a gate cue and dust, then the ally | `lilin_hex_glyph` caster | yes |
| 74 | Lilith Ascendant | Lilin Coven | FORM | a rising crown of dots and a dust column | `lilin_ward_rune` orbit (x4, +1 per 2 levels); `lilin_hex_glyph` caster; `lilin_eclipse` behind (from level 3) | no (form, not in the scene) |
| 75 | Grave Cleave | Draugr Host | CONE | fan of tinted dust and a sweep of dots | `draugr_cleave_arc` front (+1 per 2 levels); `draugr_grave_spike` fan (x3, from level 3) | yes |
| 76 | War Cry | Draugr Host | SELF | a rising crown of tinted dots around the caster | `draugr_banner` behind; `draugr_chain_ring` caster | yes |
| 77 | Barrow Charge | Draugr Host | DASH | dust along the path and a thread | `draugr_cleave_arc` trail (x3, +1 per 2 levels); `draugr_grave_hand` trail (x3, from level 2) | yes |
| 78 | Iron Will | Draugr Host | SELF | a rising crown of tinted dots around the caster (**duplicate of War Cry**) | `draugr_chain_ring` caster; `draugr_tombstone` behind | yes, weak: small tombstone |
| 79 | Earthsplitter | Draugr Host | LANCE | the same dust thread, pierce along a line | `draugr_grave_spike` line (x6, +2 per 2 levels); `draugr_cleave_arc` front (from level 3) | yes |
| 80 | Taunt of the Dead | Draugr Host | NOVA | ring of tinted dots expanding (wave cue) | `draugr_banner` caster; `draugr_chain_ring` caster; `draugr_grave_hand` ringc (x6, +1 per 2 levels) | yes |
| 81 | Grave Slam | Draugr Host | NOVA | ring of tinted dots expanding (wave cue) (**duplicate of Taunt of the Dead**) | wind-up `draugr_tombstone` caster; `draugr_grave_spike` ring (x8, +2 per 2 levels); `draugr_chain_ring` caster (from level 3) | yes |
| 82 | Deathless Legion | Draugr Host | SUMMON | a gate cue and dust, then the ally | `draugr_grave_hand` caster | yes |
| 83 | Blood Axe | Draugr Host | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `draugr_axe` shot | yes |
| 84 | Unbroken Line | Draugr Host | ZONE | a ground ring of tinted dots pulsing each second | `draugr_chain_ring` zone; `draugr_banner` caster; each second `draugr_grave_hand` ring (x4, +1 per 2 levels) | yes |
| 85 | Reaping Whirl | Draugr Host | NOVA | ring of tinted dots expanding (wave cue) (**duplicate of Taunt of the Dead**) | `draugr_cleave_arc` ring (x4, +1 per 2 levels); `draugr_axe` burst (x4, from level 3) | yes |
| 86 | Revenant King | Draugr Host | FORM | a rising crown of dots and a dust column | `draugr_banner` behind; `draugr_grave_hand` ringc (x6, +1 per 2 levels); `draugr_chain_ring` caster; `draugr_tombstone` ringc (x3, from level 3) | no (form, not in the scene) |
| 87 | Rime Claw | Frostfang | CONE | fan of tinted dust and a sweep of dots | `frost_claw` front (+1 per 2 levels); `frost_ice_lance` fan (x3, from level 3) | yes |
| 88 | Glacial Roar | Frostfang | NOVA | ring of tinted dots expanding (wave cue) | wind-up `frost_rime_wolf` caster; `frost_snowflake` ring (x4, +1 per 2 levels) | yes |
| 89 | Frost Lunge | Frostfang | DASH | dust along the path and a thread | `frost_claw` trail (x3, +1 per 2 levels); `frost_snowflake` trail (x2, from level 2) | yes |
| 90 | Ice Hide | Frostfang | SELF | a rising crown of tinted dots around the caster | `frost_ice_plate` orbit (x4, +1 per 2 levels); `frost_snowflake_orbit` orbit (x1, from level 3) | yes |
| 91 | Shatter Strike | Frostfang | TARGET | a dust thread to the foe and a dust puff on it | `frost_ice_block` target; `frost_claw` target (from level 3) | yes |
| 92 | Blizzard | Frostfang | ZONE | a ground ring of tinted dots pulsing each second | `frost_snowflake` zone; each second `frost_snowflake` ring (x4, +1 per 2 levels); each second `frost_ice_lance` rain (x3, +1 per 2 levels, from level 3) | yes |
| 93 | Icicle Lance | Frostfang | LANCE | the same dust thread, pierce along a line | `frost_ice_lance` shot; `frost_ice_lance_thrust` front (from level 3) | yes, weak: small, fast |
| 94 | Winter Pack | Frostfang | SUMMON | a gate cue and dust, then the ally | `frost_snowflake` caster | yes |
| 95 | Avalanche | Frostfang | BURST | the same ring cue at the aim point, with shard dots | `frost_rime_ring` aim; `frost_boulder` rain (x4, +2 per 2 levels); `frost_snowflake` aim (from level 2) | yes, weak: low slabs, far |
| 96 | Frozen Tomb | Frostfang | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Shatter Strike**) | `frost_ice_block` target; `frost_snowflake` over (from level 3) | yes |
| 97 | Polar Vortex | Frostfang | NOVA | ring of tinted dots expanding (wave cue) (**duplicate of Glacial Roar**) | `frost_snowflake` ring (x5, +1 per 2 levels); `frost_ice_lance` burst (x6, from level 2); `frost_rime_wolf` caster (from level 3) | yes |
| 98 | Winter King | Frostfang | FORM | a rising crown of dots and a dust column | `frost_ice_plate` orbit (x5, +1 per 2 levels); `frost_snowflake_orbit` orbit (x2); `frost_rime_wolf` behind; `frost_ice_block` caster (from level 3) | no (form, not in the scene) |
| 99 | Moon Fang | Moonhowl Pack | TARGET | a dust thread to the foe and a dust puff on it | `moonhowl_moon_wolf` shot; `moonhowl_crescent` target | yes |
| 100 | Pack Call | Moonhowl Pack | SUMMON | a gate cue and dust, then the ally | `moonhowl_paw_glyph` caster; `moonhowl_moonbeam` caster | yes |
| 101 | Lunar Beam | Moonhowl Pack | LANCE | the same dust thread, pierce along a line | `moonhowl_moonbeam` line (x5, +1 per 2 levels); `moonhowl_crescent` front (from level 3) | yes, weak: beams read, crescent short |
| 102 | Hunter's Pace | Moonhowl Pack | SELF | a rising crown of tinted dots around the caster | `moonhowl_paw_glyph` trail (x3); `moonhowl_moon_wolf` behind (from level 2) | yes, weak: ground glyph and particles |
| 103 | Pounce | Moonhowl Pack | BLINK | two dust puffs and a gate cue | `moonhowl_paw_glyph` caster; `moonhowl_paw_glyph` aim; `moonhowl_moon_wolf` front (from level 2) | yes |
| 104 | Moonlight Pool | Moonhowl Pack | ZONE | a ground ring of tinted dots pulsing each second | `moonhowl_moon_ring` zone; each second `moonhowl_moonbeam` ring (x3, +1 per 2 levels) | yes |
| 105 | Star Shards | Moonhowl Pack | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `moonhowl_star_shard` shot; `moonhowl_moon_disc` aim (from level 3); `moonhowl_moonbeam` hits | yes, weak: tiny shards, beam at the hit only |
| 106 | Alpha's Mark | Moonhowl Pack | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Moon Fang**) | `moonhowl_paw_glyph` target; `moonhowl_moon_wolf` over (from level 2) | yes, weak: only the paw glyph reads |
| 107 | Howl of the Moon | Moonhowl Pack | NOVA | ring of tinted dots expanding (wave cue) | wind-up `moonhowl_moon_disc` behind; `moonhowl_moon_ring` caster; `moonhowl_moon_wave` caster; `moonhowl_moonbeam` ring (x6, +2 per 2 levels) | yes |
| 108 | Eclipse Bite | Moonhowl Pack | CHAIN | tinted dust arcs between foes | `moonhowl_crescent` target; `moonhowl_moon_wolf` shot | yes, weak: small wolf and crescent |
| 109 | The Full Pack | Moonhowl Pack | SUMMON | a gate cue and dust, then the ally (**duplicate of Pack Call**) | `moonhowl_moon_ring` caster; `moonhowl_moonbeam` ringc (x4, from level 2) | yes |
| 110 | Moonwolf | Moonhowl Pack | FORM | a rising crown of dots and a dust column | `moonhowl_moon_disc` behind; `moonhowl_moon_ring` caster; `moonhowl_star_shard` burst (x6, +2 per 2 levels) | no (form, not in the scene) |
| 111 | Gore | Bloodmaw Ravagers | TARGET | a dust thread to the foe and a dust puff on it | `bloodmaw_blood_fang` target; `bloodmaw_claw` target (from level 3) | yes, weak: small fang |
| 112 | Frenzy | Bloodmaw Ravagers | SELF | a rising crown of tinted dots around the caster | `bloodmaw_rage_mask` caster | yes |
| 113 | Bone Crusher | Bloodmaw Ravagers | NOVA | ring of tinted dots expanding (wave cue) | `bloodmaw_shockwave` caster; `bloodmaw_blood_fang` ring (x6, +2 per 2 levels) | yes |
| 114 | Blood Frenzy | Bloodmaw Ravagers | SELF | a rising crown of tinted dots around the caster (**duplicate of Frenzy**) | `bloodmaw_rage_mask` behind; `bloodmaw_blood_fang` ringc (x4, from level 2) | yes |
| 115 | Ravage | Bloodmaw Ravagers | DASH | dust along the path and a thread | `bloodmaw_claw` trail (x3, +1 per 2 levels); `bloodmaw_shockwave` caster (from level 3) | yes |
| 116 | Skull Toss | Bloodmaw Ravagers | BURST | the same ring cue at the aim point, with shard dots | `bloodmaw_skull` shot; on trigger `bloodmaw_shockwave` aim | yes |
| 117 | Chains of War | Bloodmaw Ravagers | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Gore**) | `bloodmaw_war_chain` mid; `bloodmaw_blood_fang` target (from level 3) | yes, weak: thin chain |
| 118 | Bloodbath | Bloodmaw Ravagers | NOVA | ring of tinted dots expanding (wave cue) (**duplicate of Bone Crusher**) | `bloodmaw_claw` ring (x5, +1 per 2 levels); `bloodmaw_shockwave` caster | yes |
| 119 | Trophy Totem | Bloodmaw Ravagers | TRAP | three dust motes, then an explosion puff | `bloodmaw_totem` caster; on trigger `bloodmaw_rage_mask` caster; on trigger `bloodmaw_shockwave` caster | yes |
| 120 | Unstoppable | Bloodmaw Ravagers | SELF | a rising crown of tinted dots around the caster (**duplicate of Frenzy**) | `bloodmaw_rage_mask` caster; `bloodmaw_shockwave` caster; `bloodmaw_blood_fang` ringc (x6, from level 3) | yes |
| 121 | Warband | Bloodmaw Ravagers | SUMMON | a gate cue and dust, then the ally | `bloodmaw_shockwave` caster | yes |
| 122 | Maw of the World | Bloodmaw Ravagers | FORM | a rising crown of dots and a dust column | `bloodmaw_rage_mask` behind; `bloodmaw_shockwave` caster; `bloodmaw_blood_fang` ringc (x8, +2 per 2 levels); `bloodmaw_skull` burst (x6, from level 3) | no (form, not in the scene) |
| 123 | Thorn Bolt | Thornhide Circle | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `thornhide_thorn_dart` shot | yes, weak: tiny dart |
| 124 | Rejuvenate | Thornhide Circle | SELF | a rising crown of tinted dots around the caster | `thornhide_bloom` caster; `thornhide_leaves_orbit` orbit (x2, +1 per 2 levels) | yes |
| 125 | Grasping Roots | Thornhide Circle | BURST | the same ring cue at the aim point, with shard dots | `thornhide_vine` ring (x5, +2 per 2 levels); `thornhide_briar` aim (from level 2) | yes, weak: small vines far away |
| 126 | Hive Call | Thornhide Circle | SUMMON | a gate cue and dust, then the ally | `thornhide_bloom` caster | yes |
| 127 | Barkskin | Thornhide Circle | SELF | a rising crown of tinted dots around the caster (**duplicate of Rejuvenate**) | `thornhide_briar` ringc (x5, +1 per 2 levels); `thornhide_leaves_orbit` orbit (x2) | yes |
| 128 | Wildfire Seed | Thornhide Circle | TRAP | three dust motes, then an explosion puff | `thornhide_seed` aim; on trigger `thornhide_briar` ring (x6, +1 per 2 levels); on trigger `thornhide_bloom` aim | yes |
| 129 | Call of the Wild | Thornhide Circle | SUMMON | a gate cue and dust, then the ally (**duplicate of Hive Call**) | `thornhide_antler_aura` caster | yes |
| 130 | Thornwall | Thornhide Circle | ZONE | a ground ring of tinted dots pulsing each second | `thornhide_briar` line (x6, +2 per 2 levels); each second `thornhide_vine` line (x3) | yes |
| 131 | Storm of Leaves | Thornhide Circle | CONE | fan of tinted dust and a sweep of dots | `thornhide_leaves` fan (x4, +1 per 2 levels); `thornhide_thorn_dart` burst (x5, from level 3) | yes |
| 132 | Lifebloom | Thornhide Circle | NOVA | ring of tinted dots expanding (wave cue) | `thornhide_bloom` ring (x6, +2 per 2 levels); `thornhide_bloom` caster | yes |
| 133 | Earthquake | Thornhide Circle | NOVA | ring of tinted dots expanding (wave cue) (**duplicate of Lifebloom**) | wind-up `thornhide_vine` ringc (x6); `thornhide_briar` ring (x8, +2 per 2 levels); `thornhide_vine` caster (from level 3) | yes |
| 134 | Elder Stag | Thornhide Circle | FORM | a rising crown of dots and a dust column | `thornhide_antler_aura` caster; `thornhide_leaves_orbit` orbit (x3, +1 per 2 levels); `thornhide_bloom` ringc (x5, from level 3) | no (form, not in the scene) |
| 135 | Cleaving Stroke | Bjornheim Hold | CONE | fan of tinted dust and a sweep of dots | `bjorn_axe` front (+1 per 2 levels); `bjorn_bear_paw` front (from level 3) | yes |
| 136 | Shield Wall | Bjornheim Hold | SELF | a rising crown of tinted dots around the caster | `bjorn_shield` ringc (x5, +1 per 2 levels); `bjorn_rune_stone` caster | yes |
| 137 | Thrown Axe | Bjornheim Hold | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `bjorn_axe` shot | yes, weak: thin, short flight |
| 138 | War Horn | Bjornheim Hold | NOVA | ring of tinted dots expanding (wave cue) | wind-up `bjorn_rune_stone` ringc (x4); `bjorn_ice_wave` ring (x6, +1 per 2 levels); `bjorn_bear_paw` caster | yes |
| 139 | Ward Rune | Bjornheim Hold | TRAP | three dust motes, then an explosion puff | `bjorn_rune_stone` caster; on trigger `bjorn_spear` rain (x3); on trigger `bjorn_rune_stone` caster | yes |
| 140 | Thunder Strike | Bjornheim Hold | BURST | the same ring cue at the aim point, with shard dots | `bjorn_bear_paw` aim; `bjorn_spear` rain (x3, +1 per 2 levels); `bjorn_rune_stone` aim | yes, weak: thin spears, small |
| 141 | Bear Charge | Bjornheim Hold | DASH | dust along the path and a thread | `bjorn_ghost_bear_charge` front; `bjorn_bear_paw` trail (x3, +1 per 2 levels) | yes |
| 142 | Honeyed Mead | Bjornheim Hold | SELF | a rising crown of tinted dots around the caster (**duplicate of Shield Wall**) | `bjorn_rune_stone` caster; `bjorn_shield` ringc (x3) | yes |
| 143 | Pine Bear | Bjornheim Hold | SUMMON | a gate cue and dust, then the ally | `bjorn_bear_paw` caster | yes |
| 144 | Fenrir's Chain | Bjornheim Hold | TARGET | a dust thread to the foe and a dust puff on it | `bjorn_rune_stone` ring (x3); `bjorn_ice_wave` target (from level 3) | yes, weak: small chain stones |
| 145 | Valkyrie Spear | Bjornheim Hold | LANCE | the same dust thread, pierce along a line | `bjorn_spear` shot; `bjorn_spear` line (x4, from level 3) | yes, weak: thin spear |
| 146 | Great Bear | Bjornheim Hold | FORM | a rising crown of dots and a dust column | `bjorn_ghost_bear` behind; `bjorn_bear_paw` caster; `bjorn_shield` ringc (x6, from level 3) | no (form, not in the scene) |
| 147 | Smite | Dawn Order | TARGET | a dust thread to the foe and a dust puff on it | `dawn_smite_pillar` target; `dawn_embers` target; `dawn_sun_burst` over (from level 3) | yes |
| 148 | Consecrate | Dawn Order | ZONE | a ground ring of tinted dots pulsing each second | `dawn_sun_circle` zone; each second `dawn_smite_pillar` ring (x3, +1 per 2 levels) | yes, weak: thin flat circle |
| 149 | Shield of Dawn | Dawn Order | SELF | a rising crown of tinted dots around the caster | `dawn_halo_aura` caster; `dawn_sun_burst` caster | yes |
| 150 | Radiant Charge | Dawn Order | DASH | dust along the path and a thread | `dawn_light_lance_thrust` front; `dawn_sun_burst` trail (x2, from level 2) | yes |
| 151 | Judgment | Dawn Order | BURST | the same ring cue at the aim point, with shard dots | `dawn_sun_circle` aim; `dawn_smite_pillar` aim; `dawn_embers` aim; `dawn_light_lance` rain (x4, from level 2) | yes |
| 152 | Aura of Valor | Dawn Order | SELF | a rising crown of tinted dots around the caster (**duplicate of Shield of Dawn**) | `dawn_halo_aura` caster; `dawn_sun_burst` ringc (x4, +1 per 2 levels) | yes |
| 153 | Holy Lance | Dawn Order | LANCE | the same dust thread, pierce along a line | `dawn_light_lance` shot; `dawn_smite_pillar` line (x3, from level 3) | yes, weak: small, fast |
| 154 | Sanctuary Bell | Dawn Order | NOVA | ring of tinted dots expanding (wave cue) | `dawn_bell` caster; `dawn_sun_circle` caster; `dawn_sun_wave` caster | yes |
| 155 | Sunfire | Dawn Order | CONE | fan of tinted dust and a sweep of dots | `dawn_sun_burst` fan (x3, +1 per 2 levels); `dawn_light_lance` fan (x5, from level 3) | yes |
| 156 | Angel's Ward | Dawn Order | SUMMON | a gate cue and dust, then the ally | `dawn_wings` caster; `dawn_smite_pillar` caster | yes |
| 157 | Dawnbreak | Dawn Order | NOVA | ring of tinted dots expanding (wave cue) (**duplicate of Sanctuary Bell**) | wind-up `dawn_sun_circle` caster; `dawn_sun_burst` ring (x8, +2 per 2 levels); `dawn_smite_pillar` ring (x4, from level 3) | yes |
| 158 | Seraphic Form | Dawn Order | FORM | a rising crown of dots and a dust column | `dawn_wings` behind; `dawn_halo_aura` caster; `dawn_sun_circle` caster; `dawn_light_lance` ringc (x4, from level 3) | no (form, not in the scene) |
| 159 | Quickdraw | Gunwardens | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `gunwarden_muzzle_flash` front; `gunwarden_bullet` shot; `gunwarden_impact` target; `gunwarden_casing` behind | yes, weak: flash only |
| 160 | Fan the Hammer | Gunwardens | BOLT | tinted dust thread from the eyes to the hit, per-line mote (**duplicate of Quickdraw**) | `gunwarden_muzzle_flash` front; `gunwarden_bullet` shot; `gunwarden_impact` target; `gunwarden_casing` behind | yes, weak: flash only |
| 161 | Explosive Round | Gunwardens | BURST | the same ring cue at the aim point, with shard dots | `gunwarden_bullet` shot; `gunwarden_impact` aim; on trigger `gunwarden_blast` aim | yes, weak: flash and shell small |
| 162 | Steady Aim | Gunwardens | SELF | a rising crown of tinted dots around the caster | `gunwarden_casing` caster; `gunwarden_smoke` caster | yes |
| 163 | Piercing Shot | Gunwardens | LANCE | the same dust thread, pierce along a line | `gunwarden_bullet` shot; `gunwarden_muzzle_flash` front; `gunwarden_smoke` line (x3, from level 3) | yes |
| 164 | Caltrops | Gunwardens | ZONE | a ground ring of tinted dots pulsing each second | `gunwarden_caltrops` zone; each second `gunwarden_casing` ring (x3) | yes, weak: far from the caster |
| 165 | Brass Turret | Gunwardens | SUMMON | a gate cue and dust, then the ally | `gunwarden_smoke` caster | yes |
| 166 | Ricochet | Gunwardens | CHAIN | tinted dust arcs between foes | `gunwarden_bullet` shot; `gunwarden_impact` hits (x3) | yes, weak: flash only |
| 167 | Smoke and Powder | Gunwardens | NOVA | ring of tinted dots expanding (wave cue) | `gunwarden_smoke` caster; `gunwarden_smoke` ring (x6, +1 per 2 levels); `gunwarden_muzzle_flash` caster | yes |
| 168 | Deadeye | Gunwardens | TARGET | a dust thread to the foe and a dust puff on it | `gunwarden_muzzle_flash` front; `gunwarden_bullet` shot; `gunwarden_impact` target | yes |
| 169 | Powder Keg | Gunwardens | TRAP | three dust motes, then an explosion puff | `gunwarden_powder_keg` caster; on trigger `gunwarden_blast` caster; on trigger `gunwarden_stave` burst (x6); on trigger `gunwarden_muzzle_flash` caster | yes |
| 170 | High Noon | Gunwardens | FORM | a rising crown of dots and a dust column | `gunwarden_smoke` caster; `gunwarden_casing` burst (x6, +2 per 2 levels); `gunwarden_muzzle_flash` ringc (x6) | no (form, not in the scene) |
| 171 | Arcane Missile | Arcanum | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `arcanum_crystal_orbit` orbit (x1); `arcanum_flask` shot | yes |
| 172 | Glyph of Binding | Arcanum | TRAP | three dust motes, then an explosion puff | `arcanum_glyph_circle` caster; on trigger `arcanum_glyph_circle` caster; on trigger `arcanum_rift` caster | yes |
| 173 | Transmute | Arcanum | TARGET | a dust thread to the foe and a dust puff on it | `arcanum_flask` shot; `arcanum_glyph_circle` target | yes |
| 174 | Mirror Image | Arcanum | SELF | a rising crown of tinted dots around the caster | `arcanum_rune_ring_aura` caster; `arcanum_crystal_orbit` orbit (x3, +1 per 2 levels) | yes |
| 175 | Alchemical Flask | Arcanum | BURST | the same ring cue at the aim point, with shard dots | `arcanum_flask` shot; `arcanum_glyph_circle` aim; `arcanum_crystal` aim (from level 3) | yes, weak: small flask |
| 176 | Time Glyph | Arcanum | ZONE | a ground ring of tinted dots pulsing each second | `arcanum_glyph_circle` zone; `arcanum_hourglass` zone; each second `arcanum_crystal_orbit` ring (x4, +1 per 2 levels) | yes |
| 177 | Chain Lightning | Arcanum | CHAIN | tinted dust arcs between foes | `arcanum_crystal` hits (x5); `arcanum_rune_ring` target (from level 3) | yes |
| 178 | Homunculus | Arcanum | SUMMON | a gate cue and dust, then the ally | `arcanum_glyph_circle` caster; `arcanum_rift` front | yes |
| 179 | Philosopher's Ward | Arcanum | SELF | a rising crown of tinted dots around the caster (**duplicate of Mirror Image**) | `arcanum_rune_ring_aura` caster; `arcanum_tome` orbit (x2, +1 per 2 levels) | yes |
| 180 | Starfall | Arcanum | BURST | the same ring cue at the aim point, with shard dots (**duplicate of Alchemical Flask**) | `arcanum_glyph_circle` aim; `arcanum_star` rain (x5, +2 per 2 levels) | yes, weak: tiny crystals, far |
| 181 | Elemental Vial | Arcanum | CONE | fan of tinted dust and a sweep of dots | `arcanum_flask` fan (x3); `arcanum_rune_ring` front (from level 3) | yes, weak: small flask |
| 182 | Magnum Opus | Arcanum | FORM | a rising crown of dots and a dust column | `arcanum_tome` orbit (x3, +1 per 2 levels); `arcanum_rune_ring_aura` caster; `arcanum_glyph_circle` caster; `arcanum_hourglass` behind (from level 3) | no (form, not in the scene) |
| 183 | Backstab | Nightblades | TARGET | a dust thread to the foe and a dust puff on it | `nightblade_slash_x` target; `nightblade_dagger` shot; `nightblade_smoke` target (from level 3) | yes |
| 184 | Shadow Dash | Nightblades | DASH | dust along the path and a thread | `nightblade_afterimage` trail (x3, +1 per 2 levels); `nightblade_smoke` trail (x2) | yes |
| 185 | Poison Kiss | Nightblades | BOLT | tinted dust thread from the eyes to the hit, per-line mote | `nightblade_dart` shot | yes, weak: small dart |
| 186 | Vanish | Nightblades | SELF | a rising crown of tinted dots around the caster | `nightblade_smoke` caster; `nightblade_afterimage` caster; `nightblade_shadow_gate` behind (from level 3) | yes |
| 187 | Blade Flurry | Nightblades | NOVA | ring of tinted dots expanding (wave cue) | `nightblade_slash_x` ring (x4, +1 per 2 levels); `nightblade_dagger` burst (x6, from level 2) | yes |
| 188 | Garrote | Nightblades | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Backstab**) | `nightblade_death_mark` over; `nightblade_slash_x` target | yes, weak: small X and mark |
| 189 | Shadow Clone | Nightblades | SUMMON | a gate cue and dust, then the ally | `nightblade_afterimage` caster; `nightblade_smoke` ringc (x4) | yes |
| 190 | Smoke Veil | Nightblades | ZONE | a ground ring of tinted dots pulsing each second | `nightblade_shade_ring` zone; `nightblade_smoke` zone; each second `nightblade_smoke` ring (x4, +1 per 2 levels); each second `nightblade_afterimage` ring (x2, from level 3) | yes, weak: smoke far from the caster |
| 191 | Throat Slit | Nightblades | BLINK | two dust puffs and a gate cue | `nightblade_shadow_gate` caster; `nightblade_shadow_gate` aim; `nightblade_slash_x` aim | yes |
| 192 | Deadly Poison | Nightblades | SELF | a rising crown of tinted dots around the caster (**duplicate of Vanish**) | `nightblade_dart` burst (x5); `nightblade_smoke` caster | yes |
| 193 | Death Mark | Nightblades | TARGET | a dust thread to the foe and a dust puff on it (**duplicate of Backstab**) | `nightblade_death_mark` over; `nightblade_dagger` over (x1, from level 3) | yes, weak: small dagger over the outline |
| 194 | Phantom | Nightblades | FORM | a rising crown of dots and a dust column | `nightblade_afterimage` ringc (x4, +1 per 2 levels); `nightblade_smoke` caster; `nightblade_shadow_gate` behind (from level 3) | no (form, not in the scene) |
<!-- /AUDIT -->

## The pacts' own effects: 36 common arts, 15 innate powers, transformations (17/12/2026)

Implemented. The 156 bloodline arts above have props of their own bloodline; the arts every bloodline of a pact shares, the five innate powers of each pact and the moments a form begins and ends had only tinted vanilla particles. They now have a prop language per pact, in the same machinery (`Fx.Prop`, `ArtFx.Def`, the recipe grammar) but in the namespace `afx_pact_<pact>_*` and the Java class `PactFx.java`:

- Vampires (`tools/art_fx_pact_vamp.py`, 18 rigs): blood and shadow geometry. `lance` (coagulated crystal spear), `crystal` (blood crystal spikes), `nova` (ground ring of blood), `bat` (a tiny flapping bat), `mist` (translucent mist column), `plate` (orbiting blood plates), `vein` (vein tendrils), `chalice`, `umbra` (shadow figure), `drop`, `gaze` (upright eye disc), `hand` (reaching thrall hand), `crown`, `bite` (ground bite glyph), `aegis` (ward shield), `soul` (soul wisp), `streak` (night rush streak), `tide` (blood wave).
- Werewolves (`tools/art_fx_pact_wolf.py`, 15 rigs): primal and lunar. `claws` (three parallel slash decals), `paw` (paw prints), `quake` (moonlit cracks), `wolfmoon` (moon with a wolf-head silhouette), `howl` (spectral howling head with sound arcs), `shock` (ring), `thorn`, `root`, `well` (moonwell pool), `bolt`, `bark` (orbiting bark plates), `gash` (rend wound), `aura` (feral aura), `rime` (frost print), `hide` (iron hide plates).
- Hunters (`tools/art_fx_pact_hunt.py`, 19 rigs): silver, fire and craft. `jaw` (trap jaws), `mine`, `burst` (silver shards), `reticle` (mark), `smoke`, `hook` (grapnel), `sentry` (crossbow on a tripod), `flash`, `bolt`, `flask` (holy water), `seal` (sun glyph on the ground), `syringe`, `net`, `flame`, `flare`, `wingboot`, `lens`, `lantern`, `stake`.

How they are played: `PactFx.register()` appends the defs to `ArtFx.LIST` after every bloodline def (so the synced indices of the 90 bloodline props stay put), keeps the recipes under the keys `pact:<art>`, `power:<pact>:<slot>`, `pf-in:<form>` and `pf-out:<form|pact<N>>`. The hooks are one line each: `Arts.cast` (`PactFx.art`), `Arts.device` (the props of a trap or sentry live as long as the device), the trap trigger, the sentry shot (a crossbow bolt instead of the Gunwarden muzzle), the leap landing, the pulses of Blood Rain, Exsanguinate and the Moonwell, the end of Mist Form, `Powers.cast` (`PactFx.power`), `Forms.innate` (arrival) and `Forms.end` (leaving, for every form including the 13 bloodline forms, which share one leaving effect per pact). Server authority is unchanged: props are visual; damage, targets, cooldowns stay in `Arts` and `Powers`. Each play raises at most 14 props, fewer than that for the short ones.

Pact motifs, in what you can tell apart at a glance: a vampire effect is dark red crystal, bats, mist and eyes; a werewolf effect is pale blue moon light, claws, paws and roots; a hunter effect is silver, flame orange, rope and glass.

Observed in game (preview scene `artcommon`, night, three zombies in front, camera behind the caster; sheets `docs/gallery/artfx-common-vampire.png`, `-werewolf.png`, `-hunter.png`, 124 shots): every one of the 36 common arts, 15 powers and the form arrivals and leavings raised props that were visible and recognisable per pact. Changed after the first look: ground discs shrunk (Crimson Nova, Gaze, Alpha Howl, shock rings, sun seals), smoke puffs shrunk and made translucent, black squid-ink squares removed, blood plates smaller. Not seen in game: multiplayer clients, the sentry shooting at a real target, trap snap and mine burst with a real victim (the scene casts the device only), Mist Form's own leaving effect (the scene calls it directly), sounds.

Still weak (honest list): the vampire `mist` still reads as a dark red curtain rather than mist even at 40% opacity; `soul` wisps look like pink lumps; `tide` and `hand` are modest; `lance` is thin; the werewolf `howl` head is hard to read and the `root` is a stacked trunk more than a hand; `hide` reads as a fur mound; the hunter `smoke` is pale boxy lumps; `jaw` reads as a clam more than an open trap; `hook` and `bolt` and `flask` are small; `stake` looks like a sword. The three pacts' ground discs (nova, quake, seal) are still large when the camera is close. Stormcaller keeps the old vertical light beams (not part of this pass). The 13 bloodline forms share one leaving effect per pact.

<!-- PACT AUDIT -->
| id | pact | kind | before | now (props, pattern, parameters) |
|---|---|---|---|---|
| Nightwing (`nightwing_form`) | Vampire | form arrives | a model change only (no arrival effect, no leaving effect) | `bat` burst (n8 spd.3 sz.6 life16); `bat_orbit` orbit (n3 life36); `mist` caster (sz.7 life18) |
| Nightwing (`nightwing_form`) | Vampire | form ends | nothing | `bat` burst (n8 spd.22 sz.6 life14); `mist` caster (sz.7 life16) |
| Hemorrhage Lance (`hemorrhage_lance`) | Vampire | art | blood dust along the line, wave cue | `lance_thrust` front (r.8 sz.8 life14); `crystal` line (n5 sz.5 gap1 life16); `vein` hits (n3 sz.55 life16) |
| Crimson Nova (`crimson_nova`) | Vampire | art | wave cue only (tinted ring of dust) | `nova` caster (r2.5 life18); `nova_ring` caster (r6 life18); `crystal` ringc (n6 r3.8 sz.55 life14); `bat` burst (n5 spd.25 sz.5 life10) |
| Bat Form (`bat_form`) | Vampire | form arrives | 60 squid-ink puffs, crown cue | `bat` burst (n8 spd.28 sz.6 life18); `bat_orbit` orbit (n4 life30); `mist` caster (sz.7 life18) |
| Bat Form (`bat_form`) | Vampire | form ends | nothing | `bat` burst (n8 spd.2 sz.6 life14); `mist` caster (sz.7 life16) |
| Mist Form (`mist_form`) | Vampire | form arrives | 50 cloud puffs, crown cue | `mist` caster (sz1 life40); `mist` ringc (n3 r1.2 sz.7 life36); `streak` ringc (n2 r1 spd.0 sz.3 life12) |
| Mist Form (`mist_form`) | Vampire | form ends | nothing | `mist` caster (sz.8 life18); `bat` burst (n5 spd.15 sz.5 life12) |
| Sanguine Shield (`sanguine_shield`) | Vampire | art | three rings of blood dust, crown cue | `plate` orbit (n4 life70); `nova` caster (r1.4 life30) |
| Blood Puppet (`blood_puppet`) | Vampire | art | 30 blood dust on the foe, sigil cue | `vein` target (sz.8 life36); `vein` ring (n4 r.9 sz.5 life32); `bite` target (r1.1 life36) |
| Exsanguinate (`exsanguinate`) | Vampire | art | a line of blood dust each second | `chalice` caster (sz.6 life70); `vein` target (sz.7 life70); `bite` target (r1 life60); each pulse `soul` shot (sz1.3 spd.4) |
| Night Veil (`night_veil`) | Vampire | art | four rings of squid ink, sigil cue | `umbra` ringc (n5 r3 sz.55 life50); `mist` ringc (n4 r6 sz.9 life40); `gaze` caster (y2.6 sz.5 life30) |
| Blood Rain (`blood_rain`) | Vampire | art | dripping lava and blood dust above the aim | `nova` aim (r3.5 life100); each pulse `drop` rain (n4 sz1.3 spd.7 gap1 dly6) |
| Gaze of Command (`gaze_of_command`) | Vampire | art | 6 blood dust over each frozen foe | `gaze` caster (y2.5 sz.9 life40); `gaze` hits (n4 y2 sz.45 life34); `bite` caster (r3 life30) |
| Call the Thralls (`thrall_call`) | Vampire | art | 30 blood dust on each thrall, gate cue | `hand` ringc (n3 r1.5 sz.8 life32); `bite` caster (r2.2 life26) |
| Ancient Form (`ancient_form`) | Vampire | form arrives | 120 blood dust round the body, crown cue | `crown` caster (y1.9 sz.9 life50); `umbra` ringc (n4 r2 sz.5 life40); `bite` caster (r2.6 life30); `bat` burst (n5 spd.2 sz.6 life14) |
| Ancient Form (`ancient_form`) | Vampire | form ends | nothing | `umbra` ringc (n4 r1.8 sz.45 life20); `bat` burst (n6 spd.2 sz.6 life14) |
| Blood Tide | Vampire | innate power 1 | one witch mote per target, sigil cue | `nova_ring` caster (r5 life16); `tide` ring (n5 r3.4 sz.65 life18); `vein` hits (n4 sz.5 life16) |
| Night Rush | Vampire | innate power 2 | one witch mote per target, sigil cue | `streak` trail (n3 spd.4 sz.5 life12); `bat` trail (n4 spd.5 sz.6 life12) |
| Gloom | Vampire | innate power 3 | one witch mote per target, sigil cue | `umbra` hits (n5 sz.35 life34); `mist` ringc (n4 r5 sz.7 life30); `gaze` caster (y2.5 sz.55 life26) |
| Crimson Ward | Vampire | innate power 4 | one witch mote per target, sigil cue | `aegis` ringc (n3 r1.3 sz.7 life50); `nova` caster (r1.6 life24) |
| Soul Harvest | Vampire | innate power 5 | one witch mote per target, sigil cue | `nova_ring` caster (r6.5 life22); `chalice` caster (sz.65 life40); `bite` caster (r2.4 life34) |
| any bloodline form | Vampire | form ends | nothing | `bat` burst (n6 spd.2 sz.6 life14); `umbra` ringc (n3 r1.6 sz.4 life18) |
| Direwolf (`direwolf_form`) | Werewolf | form arrives | a model change only (no arrival effect, no leaving effect) | `wolfmoon` behind (r1.3 sz.9 life40); `paw` ringc (n4 r.6 sz.5 life20); `shock` caster (r2 life12) |
| Direwolf (`direwolf_form`) | Werewolf | form ends | nothing | `howl` caster (sz.7 life20); `shock` caster (r2 life12) |
| Maul (`maul`) | Werewolf | art | a sweep-attack puff on the target per blow | `claws` target (n3 gap4 sz.8 life9) |
| Feral Leap (`feral_leap`) | Werewolf | art | explosion puffs on landing | `paw` trail (n3 r.55 gap2 life20); on trigger `quake` caster (r2.5 life16); on trigger `shock` caster (r3 life10) |
| True Wolf (`wolf_form`) | Werewolf | art | a snowflake every 4 ticks, crown cue | `wolfmoon` behind (r1.3 sz.8 life40); `paw` ringc (n4 r.6 sz.5 life20) |
| True Wolf (`wolf_form`) | Werewolf | form ends | nothing | `howl` caster (sz.7 life20); `shock` caster (r2 life12) |
| Entangling Roots (`entangling_roots`) | Werewolf | art | green dust and compost on each foe, ring of dust | `root` hits (n6 sz.6 life40); `root` ringc (n6 r6 sz.45 life36) |
| Alpha Howl (`alpha_howl`) | Werewolf | art | rings of sonic booms, wave cue | `howl` caster (sz.9 life30); `shock` caster (r7 life20); `shock` caster (r4 life16) |
| Thorn Volley (`thorn_volley`) | Werewolf | art | a fan of rays of green dust | `thorn` fan (n7 ph40 r1 y1.3 spd.6 sz.8 life9) |
| Moonwell (`moonwell`) | Werewolf | art | a ring of pale dust each second | `well` zone (sz1 life120); each pulse `shock` caster (r3.5 life16) |
| Stormcaller (`stormcaller`) | Werewolf | art | vanilla lightning (visual only) | `bolt` hits (n3 sz1 life8); `quake` hits (n3 r.8 life12) |
| Bark Ward (`bark_ward`) | Werewolf | art | 50 green dust, crown cue | `bark` orbit (n4 life80); `root` ringc (n4 r1 sz.3 life30) |
| Rend (`rend`) | Werewolf | art | 30 blood dust on the foe | `gash` target (sz.8 life20); `claws` target (sz.8 ph90 life9) |
| Spirit Pack (`spirit_pack`) | Werewolf | art | only the arrival of the moonhowl wolves | `wolfmoon` behind (r1.2 sz.6 life30); `paw` ringc (n3 r.6 sz.5 life24) |
| Primal Form (`primal_form`) | Werewolf | form arrives | a crown cue only | `aura` caster (sz1.1 life60); `wolfmoon` behind (r1.5 sz1 life50); `quake` caster (r2.2 life20) |
| Primal Form (`primal_form`) | Werewolf | form ends | nothing | `aura` caster (sz1 life18); `shock` caster (r3 life14) |
| Rending Howl | Werewolf | innate power 1 | one snowflake per target, sigil cue | `howl` caster (sz.7 life20); `shock` caster (r4 life12); `claws` hits (n3 sz.6 life9) |
| Pounce | Werewolf | innate power 2 | one snowflake per target, sigil cue | `paw` trail (n3 r.5 gap2 life20); `shock` caster (r2 life10) |
| Frost Roar | Werewolf | innate power 3 | one snowflake per target, sigil cue | `rime` caster (r3 life24); `howl` caster (sz.6 life18); `rime` hits (n4 r.8 life20) |
| Iron Hide | Werewolf | innate power 4 | one snowflake per target, sigil cue | `hide` orbit (n2 life70); `aura` caster (sz.6 life30) |
| Moonquake | Werewolf | innate power 5 | one snowflake per target, sigil cue | `quake` caster (r4 life22); `wolfmoon` behind (r1.2 sz.8 life30); `shock` caster (r6 life18) |
| any bloodline form | Werewolf | form ends | nothing | `howl` caster (sz.6 life18); `shock` caster (r2 life12) |
| Warden Plate (`warden_form`) | Hunter | form arrives | a model change only (no arrival effect, no leaving effect) | `smoke` ringc (n4 r1.6 sz.7 life30); `seal` caster (r2.2 life30); `flare` caster (sz.6 life16); `burst` ringc (n4 r1.2 y1 sz.5 life8) |
| Warden Plate (`warden_form`) | Hunter | form ends | nothing | `smoke` ringc (n4 r1.5 sz.6 life22); `flash` caster (y1.2 sz.8 life6) |
| Bear Trap (`bear_trap`) | Hunter | art | gold dust twinkle, crit puff when it snaps | `jaw` aim (sz.9 life1200); on trigger `jaw_snap` aim (sz.9 life14); on trigger `burst` aim (sz.4 life8) |
| Silver Mine (`silver_mine`) | Hunter | art | gold dust twinkle, explosion puff | `mine` aim (sz.9 life1200); on trigger `burst` aim (sz1.3 life10); on trigger `seal` aim (r2.5 life14) |
| Hunter's Mark (`hunters_mark`) | Hunter | art | 20 gold dust over the foe, glowing | `reticle` over (sz.9 life240); `seal` target (r1 life60) |
| Smoke Bomb (`smoke_bomb`) | Hunter | art | 60 campfire smoke puffs | `smoke` caster (sz1 life30); `smoke` ringc (n3 r1.5 sz.65 life26); `flash` caster (y1 sz.5 life6) |
| Grappling Hook (`grapple`) | Hunter | art | a line of crit particles | `hook` shot (sz.9 spd.65); `flare` aim (sz.5 life12) |
| Crossbow Sentry (`sentry`) | Hunter | art | gold dust twinkle, Gunwarden muzzle flash at each shot | `sentry` aim (sz1 life400); `smoke` aim (sz.5 life14) |
| Flash Powder (`flash_powder`) | Hunter | art | 60 end-rod sparks | `flash` front (r2 y1 sz1 life6); `smoke` front (r2.6 sz.6 life16) |
| Volley (`volley`) | Hunter | art | arrows only | `seal` aim (r3 life30); `bolt` rain (n10 sz1.2 gap1 spd.7 dly4) |
| Holy Water (`holy_water`) | Hunter | art | ring of 60 gold dust and 80 splash puffs | `flask` front (r.6 y1.5 sz1 spd.15 life10); `seal` caster (r2.5 life36); `seal_ring` caster (r4 life22); `flame` ringc (n6 r3.5 sz.35 life30) |
| Adrenaline (`adrenaline`) | Hunter | art | a crown cue only | `syringe` orbit (n3 life50); `flare` caster (sz.5 life14); `seal` caster (r1.3 life20) |
| Net Launcher (`net_launcher`) | Hunter | art | a line of white ash and a puff | `net` target (sz1.1 life100); `seal` target (r.8 life60) |
| Witchfire (`witchfire`) | Hunter | art | a ring of flame particles | `flame` ring (n8 r3.6 sz.8 life160); `seal` aim (r4 life160) |
| Sunburst | Hunter | innate power 1 | one end-rod mote per target, sigil cue | `flare` ring (n6 r2.2 sz.6 life16); `burst` caster (y.8 sz.8 life8); `seal` caster (r3.5 life16) |
| Wind Step | Hunter | innate power 2 | one end-rod mote per target, sigil cue | `wingboot` trail (n3 spd.4 sz.7 life12); `smoke` trail (n2 sz.5 life14) |
| Inquest | Hunter | innate power 3 | one end-rod mote per target, sigil cue | `lens` hits (n6 y2 sz.6 life30); `seal` caster (r2.8 life24) |
| Sanctuary | Hunter | innate power 4 | one end-rod mote per target, sigil cue | `lantern` caster (y.1 sz.8 life70); `seal` caster (r3.2 life60) |
| Judgment | Hunter | innate power 5 | one end-rod mote per target, sigil cue | `stake` hits (n8 sz1.1 life30); `seal_ring` caster (r6.5 life24) |
| any bloodline form | Hunter | form ends | nothing | `smoke` ringc (n4 r1.4 sz.6 life20); `flash` caster (y1.2 sz.7 life6) |
<!-- /PACT AUDIT -->
