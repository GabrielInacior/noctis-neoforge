# The Hall of Oaths

The house of the Compact ([LORE](LORE.md) section 4): where a bound player chooses a bloodline. One cathedral in the `noctis:hall`
dimension replaces the three small halls of 0.3 (one Greek cross or star per pact). No save compatibility is kept.

## Concept

**A cathedral built round a deep, whose chapels are whole countries.** You arrive on a high terrace at the head of a nave that
widens as it falls: below the great stair, through an arch twenty-four blocks high, the drum of the Corona opens over a sunken
floor. Four bridges cross the deep to the island of the seal, a great drop of blood-glass hangs in the eye of the broken ring,
and behind it the three doors of the pacts stand between their colossi: the caped lords of the Blood to the west, howling wolves
to the north, knights leaning on their swords to the east.

| Level (relative to the galleries) | What is there |
|---|---|
| +10 | the balcony of the Elders, their thirteen thrones between the four doors |
| +7 to +2 | the high domains: Dawn and the Lilin (+7), Frostfang (+6), Vesper and Bjornheim (+5), Arcanum (+4), Gunwardens (+3), Moonhowl (+2) |
| +6 | the arrival terrace, with the four books and the return stone |
| 0 | the lower nave, the ambulatory, the bridges and the three galleries |
| -3 to -6 | the low domains: Thornhide (-3), Bloodmaw (-4), Strigoi (-5), Draugr and Nightblades (-6) |
| -7 | the deep under the Corona, reached by two stairs, with a niche to every oath |

Outside, four towers ring the drum, two flank the front of the nave and two stand at the end of each wing; they are seen from
inside the domains that are open to the sky.

Each gallery is a progression, not a tunnel: a hall of colossi with its great lancets, a gate, the thresholds of the first pair
of domains, a second gate, the thresholds of the second pair, a last gate, and the closing window (or the doors of Bjornheim).
A **threshold** is the piece between a gallery and a domain: a portal in the oath's colour with barred windows either side, the
domain's own ground spilling into the gallery, a stair made of its stuff up or down to it, and courts that show it through the
windows. No domain is a rectangle: corners are cut to octagons, rounds and irregular shapes, and the domain's own wall is
carried across the cut.

## The great organ

On a loft over the door of arrival, under the rose window: two tall towers, two lesser ones and the flats between, with a console
and its bench. It is seen on turning round at the arrival and from the island of the seal through the great arch. The pipes are
two new scenery blocks, `hall_organ_pipe` and `hall_organ_mouth` (`tools/hall_organ.py` draws their textures and models). It makes
no sound of its own: the Hall's music is composed separately. `plan.json` carries its position as `organ`.

![The organ from the arrival](gallery/hall2-organ.png)

## The domains

| Domain | Ground | Architecture | Water, fire, growth, weather | Lived in | Set piece | Who is there | Answer to approach / oath |
|---|---|---|---|---|---|---|---|
| House Vesper | black and white marble | gothic ballroom: coffered gilt ceiling, galleries on pillars, red lancets, great rose | blood fountains, crimson motes, fires | two laid tables, harpsichord, gramophone, clocks, mirrors, coffin, gallery library and piano | rose window over a marble dais between the fountains | a noble at table, a scholar, a portrait-watcher, a bat | candles and fires flare, a bell / a storm of red and petals |
| Strigoi Brood | grave earth and bone | no straight lines: a cavern with bone ribs and burial niches | black water with a bone causeway, drips, roots, spore light | coffins pushed anywhere, bone fires, ossuary litter | the altar before four great ribs and a black throat with two eyes | bats on the wing, two ghouls | wings take off, soul breath / green-blue pyre |
| Lilin Coven | a ritual circle | a round witch tower: two ring galleries of books, violet windows, crooked pointed roof | a ring of blood with two bridges, witch smoke, drops orbiting an amethyst ring | cauldrons, stills, alchemist shelves, mirrors, herbs overhead | the hanging amethyst ring | a mist weaver, a still-keeper, two moths | glyphs rush inward / violet breath and dust |
| Draugr Host | cracked tiles split by embers | a squat barrel vault on fat round piers | soul fires, ash | ranks of standing coffins, weapon racks, banners, chains | a ziggurat before a lit niche holding a greatsword twenty blocks tall | four thralls and two archers who turn their heads together | the muster turns, iron clanks / horn and soul fire |
| Frostfang | snow and lake ice | open sky, ice cliffs, an A-frame lodge | icicles, frozen falls, snowfall, spruces | hearth, pallets, stew, pelt and drying racks, hide tents, totem, wolf statues | two fangs of blue ice closing over the altar | the smith, three frost wolves | gust and crackling ice / blizzard |
| Moonhowl | meadow and moss | no roof: a low wall, standing stones | mirror pool, pale oaks, fireflies, flowers | a fire ring, bedrolls, drums | a great crescent gate with chained stars | four spirit wolves pacing the circle, a teller | moonlight and a bell / a pillar of light and howls |
| Bloodmaw | red sand | mesa walls in strata, a sunken pit ringed with stakes | lava seeps, ash, embers | gallows beams with hooks, drums, hide awnings, butcher tables, trophies | an open jaw of bone over twenty high | two ravager wolves in the pit, a brute, a watcher | roar and drums / the maw burns |
| Thornhide | moss, roots, mud | living: leaning trunks carry a canopy vault pierced by sky | a brook with a root bridge, glow berries, falling spores | cauldron, herb bench, mandrake bed, log seat, hive | the Heart Tree, hollow and lit, with the altar in its roots | a thorn stag, a briar hound, a herbalist | heartbeat and spores / blossom storm |
| Bjornheim | boards | a long mead hall: log walls, king posts, a steep timber roof | a long fire trench, smoke | two long boards with benches, barrels, shields, antler lamps | the prow of the first ship behind the dais | three holders and a bear | horn / horn, flames and cheering sparks |
| Dawn Order | white stone with gold rays | a basilica: quartz colonnade, aisles, clerestory, pointed vault with gold ribs | shafts of first light | pews, fonts, kneelers, training dummies, armour, candle racks, reliquaries | a wall-high sunburst | two at prayer, one at drill, a scholar | bell and light / a pillar of dawn |
| Gunwardens | packed earth | open sky: palisade, catwalks with ladders, a two-storey watchtower | camp smoke, dust | gunsmith bench, anvil, forge, powder, racks, firing range, wildflowers on the sill | the tower with its cannons and the lantern over the altar | a lookout, the smith, a marksman, a sentry on the wall | a shot down range / both cannons fire |
| Arcanum | a star chart inlaid in copper | an octagon of books under a painted dome | orbiting light | telescope, globes, map table, scroll racks, desks, chained lectern | an armillary sphere: a sun inside three rings, a world on each | a scholar, two homunculi, a librarian upstairs | the rings quicken / a burst of stars |
| Nightblades | wet cobbles | a crooked alley: leaning houses with lit windows and steep gables | rain, puddles, smoke | a card table, wine, crates, a cage, a throwing board, lantern lines strung across | the stopped clock tower | a card player, two shades on the roofs, a double, a fence | smoke and a toll / black burst |

The dimension has a neutral moonlight (the colours of the old hall were pink) and green grass and leaves.

Each domain also has a lectern just inside its door with a short book in the faction's voice (the secrets of the Elders are not
given away).

## Music

The Hall has an organ in sound only (`tools/music_organ.py`, `HallMusic`): the great piece in the nave and rotunda, a theme per pact
in its wing (`Hall.musicAt`, by compass from the centre, so it survives a new layout), a hushed version during an Elder's
conversation, a chord on arrival and a swell at the oath. An organ to be seen is not built yet; a case of pipes on a loft over the
door of arrival, under the rose window, would be its natural place.

## How it is built

- `python tools/hall_build.py` is the whole Hall: `tools/hall_core.py` (layout, levels, rotunda, nave, wings, thresholds, towers, rock), `hall_vamp.py`,
  `hall_wolf.py`, `hall_hunt.py` (the domains), `hall_lib.py` (rooms with local axes, checks, NBT export). It is deterministic and
  writes `data/noctis/structure/hall/*.nbt` (one template per 32 x 32 column) and `data/noctis/hall/plan.json`.
- The generator fails if an altar, a lectern or the return stone cannot be walked to from the door by the strict walk rule, if a
  fluid has air under it, if any solid group of blocks floats, or if a resident's rig does not exist. `prop_lint.py hall/` and
  `support_lint.py hall/` cover the support rules.
- `HallBuilder` places the 125 templates (one per 16 x 16 column, about 190,000 blocks) from server start, as many per tick as
  fit in 15 ms; a lodestone under the crossing marks the Hall as built. A visitor who arrives earlier has the rest placed at
  once. Measured in the preview client and the GameTest server: 3 to 4 s of placing in all, worst single tick 150 to 230 ms
  (once per world; a single template that generates its chunk can exceed the budget).
- `HallLife` reads the plan: residents (`HallDweller`, the mod's own rigs) and manifestations exist only while a player is near a
  domain and are never saved; particles and sounds are sent only to players near; the first approach to an altar plays the welcome;
  `Hall.choose` plays the oath's answer.
- The furnishings are a stage: in the Hall only altars, the return stone, lecterns and doors answer a right click.

To change a domain, edit its function and run the generator, then look: `gradlew runClient -PnoctisPreview -PnoctisShowcase=hall`
(`-PnoctisIds=vesper,frost` limits it; `core` and `cut` are the shared views).

## Captures

Preview client, 1280 x 800, the last round of the review.

![The shared halls](gallery/hall2-core.png)

![Cutaway with the roofs off](gallery/hall2-cutaway.png)

![Vampire domains](gallery/hall2-vampire.png)

![Frostfang, Moonhowl, Bjornheim](gallery/hall2-wolf-a.png)

![Bloodmaw, Thornhide](gallery/hall2-wolf-b.png)

![Hunter domains](gallery/hall2-hunter.png)
