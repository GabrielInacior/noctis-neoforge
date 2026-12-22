# The Hall of Oaths

The house of the Compact ([LORE](LORE.md) section 4): where a bound player chooses a bloodline. One cathedral in the `noctis:hall`
dimension replaces the three small halls of 0.3 (one Greek cross or star per pact). No save compatibility is kept.

## Concept

**A cathedral whose chapels are whole countries.** You arrive at the foot of a processional nave and see, straight ahead, the
broken Corona: a golden ring hung under a thirteen-coloured dome, over the seal that is the door of the Vault. Everything else
is read from that point: the Blood keeps the western wing, the Moon the northern, the hunters the eastern. Each oath has a domain
of its own, about 29 x 30 blocks, with its own ground, walls, roof or sky, weather, sound, people and welcome. No domain is another
one recoloured: the test for a domain is that a player can name the faction from a screenshot with the altar cropped out.

```
                       [ Bjornheim mead hall ]
                [ Bloodmaw ] |       | [ Thornhide ]
                [ Frostfang ]| wolf  | [ Moonhowl  ]
   [Lilin][Vesper]           |       |            [Dawn][Arcanum]
   ===== vampire wing ====[ ROTUNDA OF THE CORONA ]==== hunter wing =====
   [Draugr][Strigoi]             |                [Gunwarden][Nightblade]
                          [ processional nave ]
                          [   you arrive      ]
```

| Part | What is there |
|---|---|
| Nave | pointed vault, two arcades with side aisles, chandeliers of the pacts, the rose window behind the door of arrival, four lecterns with the Compact's account of itself, the return stone |
| Rotunda | radius 24, thirteen-ray floor, drum with four great arches, the oaths' banners over each wing arch, thirteen thrones of the Elders, the broken Corona (the sockets of the Tesserae hang under it), ribbed dome in the thirteen glasses with a lantern on top |
| Wings | a gallery per pact (red-carpeted black court, open timber walk, white chapter house) with a doorway to each domain; the vampire and hunter galleries end in a great rose window, the wolf gallery in the doors of Bjornheim |

## The domains

| Domain | Ground | Architecture | Water, fire, growth, weather | Lived in | Set piece | Who is there | Answer to approach / oath |
|---|---|---|---|---|---|---|---|
| House Vesper | black and white marble | gothic ballroom: coffered gilt ceiling, galleries on pillars, red lancets, great rose | blood fountains, crimson motes, fires | two laid tables, harpsichord, gramophone, clocks, mirrors, coffin, gallery library and piano | rose window over a marble dais between the fountains | a noble at table, a scholar, a portrait-watcher, a bat | candles and fires flare, a bell / a storm of red and petals |
| Strigoi Brood | grave earth and bone | no straight lines: a cavern with bone ribs and burial niches | black water with a bone causeway, drips, roots, spore light | coffins pushed anywhere, bone fires, ossuary litter | the altar inside the jaws of a giant skull | bats on the wing, two ghouls | wings take off, soul breath / green-blue pyre |
| Lilin Coven | a ritual circle | a round witch tower: two ring galleries of books, violet windows, crooked pointed roof | a ring of blood with two bridges, witch smoke, drops orbiting an amethyst ring | cauldrons, stills, alchemist shelves, mirrors, herbs overhead | the hanging amethyst ring | a mist weaver, a still-keeper, two moths | glyphs rush inward / violet breath and dust |
| Draugr Host | cracked tiles split by embers | a squat barrel vault on fat round piers | soul fires, ash | ranks of standing coffins, weapon racks, banners, chains | a ziggurat before a greatsword twenty blocks tall | four thralls and two archers who turn their heads together | the muster turns, iron clanks / horn and soul fire |
| Frostfang | snow and lake ice | open sky, ice cliffs, an A-frame lodge | icicles, frozen falls, snowfall, spruces | hearth, pallets, stew, pelt and drying racks, hide tents, totem, wolf statues | two fangs of blue ice closing over the altar | the smith, three frost wolves | gust and crackling ice / blizzard |
| Moonhowl | meadow and moss | no roof: a low wall, standing stones | mirror pool, pale oaks, fireflies, flowers | a fire ring, bedrolls, drums | a moon gate with the whole moon set in it | four spirit wolves pacing the circle, a teller | moonlight and a bell / a pillar of light and howls |
| Bloodmaw | red sand | mesa walls in strata, a sunken pit ringed with stakes | lava seeps, ash, embers | gallows beams with hooks, drums, hide awnings, butcher tables, trophies | an open jaw of bone fourteen high | two ravager wolves in the pit, a brute, a watcher | roar and drums / the maw burns |
| Thornhide | moss, roots, mud | living: leaning trunks carry a canopy vault pierced by sky | a brook with a root bridge, glow berries, falling spores | cauldron, herb bench, mandrake bed, log seat, hive | the Heart Tree, hollow and lit, with the altar in its roots | a thorn stag, a briar hound, a herbalist | heartbeat and spores / blossom storm |
| Bjornheim | boards | a long mead hall: log walls, king posts, a steep timber roof | a long fire trench, smoke | two long boards with benches, barrels, shields, antler lamps | the prow of the first ship behind the dais | three holders and a bear | horn / horn, flames and cheering sparks |
| Dawn Order | white stone with gold rays | a basilica: quartz colonnade, aisles, clerestory, pointed vault with gold ribs | shafts of first light | pews, fonts, kneelers, training dummies, armour, candle racks, reliquaries | a wall-high sunburst | two at prayer, one at drill, a scholar | bell and light / a pillar of dawn |
| Gunwardens | packed earth | open sky: palisade, catwalks with ladders, a two-storey watchtower | camp smoke, dust | gunsmith bench, anvil, forge, powder, racks, firing range, wildflowers on the sill | the tower with its cannons and the lantern over the altar | a lookout, the smith, a marksman, a sentry on the wall | a shot down range / both cannons fire |
| Arcanum | a star chart inlaid in copper | an octagon of books under a painted dome | orbiting light | telescope, globes, map table, scroll racks, desks, chained lectern | the orrery: a sun, two brass rings and five planets | a scholar, two homunculi, a librarian upstairs | the rings quicken / a burst of stars |
| Nightblades | wet cobbles | a crooked alley: leaning houses with lit windows and steep gables | rain, puddles, smoke | a card table, wine, crates, a cage, a throwing board, lantern lines strung across | the stopped clock tower | a card player, two shades on the roofs, a double, a fence | smoke and a toll / black burst |

The gallery doors stand out as porches in the colour of their oath, with a floor seal across the walk, so a door is known from
far off. The dimension has a neutral moonlight (the colours of the old hall were pink) and green grass and leaves.

Each domain also has a lectern just inside its door with a short book in the faction's voice (the secrets of the Elders are not
given away).

## Music

The Hall has an organ in sound only (`tools/music_organ.py`, `HallMusic`): the great piece in the nave and rotunda, a theme per pact
in its wing (`Hall.musicAt`, by compass from the centre, so it survives a new layout), a hushed version during an Elder's
conversation, a chord on arrival and a swell at the oath. An organ to be seen is not built yet; a case of pipes on a loft over the
door of arrival, under the rose window, would be its natural place.

## How it is built

- `python tools/hall_build.py` is the whole Hall: `tools/hall_core.py` (layout, rotunda, nave, wings, rock), `hall_vamp.py`,
  `hall_wolf.py`, `hall_hunt.py` (the domains), `hall_lib.py` (rooms with local axes, checks, NBT export). It is deterministic and
  writes `data/noctis/structure/hall/*.nbt` (one template per 32 x 32 column) and `data/noctis/hall/plan.json`.
- The generator fails if an altar, a lectern or the return stone cannot be walked to from the door by the strict walk rule, if a
  fluid has air under it, if any solid group of blocks floats, or if a resident's rig does not exist. `prop_lint.py hall/` and
  `support_lint.py hall/` cover the support rules.
- `HallBuilder` places the 114 templates (one per 16 x 16 column, about 213,000 blocks) from server start, as many per tick as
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

Preview client, 1280 x 800, round three of the review.

![The shared halls](gallery/hall2-core.png)

![Cutaway with the roofs off](gallery/hall2-cutaway.png)

![Vampire domains](gallery/hall2-vampire.png)

![Frostfang, Moonhowl, Bjornheim](gallery/hall2-wolf-a.png)

![Bloodmaw, Thornhide](gallery/hall2-wolf-b.png)

![Hunter domains](gallery/hall2-hunter.png)
