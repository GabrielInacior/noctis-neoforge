# Place names (21/12/2026, branch wt/names)

Owner request: every village, castle, camp, dungeon and ruin must have a name, so that no two places feel the same. Until now the game knew only the TYPE of a structure (`WorldBrain.siteName("vesper_castle")` is "Vesper Castle" for every castle). Now every instance has its own proper noun, fixed for the life of the world.

**Status.** Implemented: generator (Java and Python mirror), registry, discovery title, use in quests, dialogue, omens, rumours, Clans World tab and commands, Gazetteer book, guide page, tests. Not yet seen in a running client (see TESTING.md). Not implemented: a cartographer NPC that sells the Gazetteer (there is only the command), names for vanilla structures other than the 24 listed below, the atlas side (another branch).

## What a name is

A name is three separate parts, so the descriptor can be translated and the proper noun never is:

| Part | Example | Translated | Stored |
|---|---|---|---|
| proper noun | `Vharndale`, `Aldous Venn`, `Orsa` | never | the string |
| pattern | `Castle %s` / `Castelo %s` | yes (`noctis.place.<kind>.<n>`) | the index of the kind's pattern |
| title (some great places) | `of the Ashen Court` / `da Corte Cinzenta` | yes (`noctis.place.title.<culture>.<n>`) | index or -1 |

Rendered: "Castle Vharndale", "Castelo Vharndale"; with a title "Castle Vharndale of the Ashen Court". Running text (dialogue, omens, quests) uses the short form without the title; lists and the discovery screen use the full form.

Brazilian Portuguese is built into the data, not patched afterwards. A saint's name carries its gender (`orsa:f`, `brannoc:m`), the pattern list of a kind has one entry per gender ("Chapel of Saint %s" has "Capela de Santo %s" and "Capela de Santa %s"), and the generator only picks the entry that agrees. The descriptor decides its own article (`Castelo de %s`, `Povoado de %s`, `Torre de Vigia de %s`), so no sentence has to contract it.

## Cultures

Seven voices, each with its own lists of syllables and compounds (2466 word parts together; each culture has at least 300):

| Culture | Used by | Grammar |
|---|---|---|
| `house` | Vesper, Thorn and the vampire houses (Gehena) | invented compounds (`vharn`+`hald`, `mor`+`vesper`), surnames, `given surname` for places named after somebody; titles of the court |
| `pack` | Frostfang, Ashen, Bjornheim, the Threshold | Norse-ish compounds (`hrafn`+`holt`, `skarn`+`fell`), patronymics, `Frode Moonwalker's Camp` |
| `order` | Dawn, Penitent, hunter places | ecclesiastic and martial English (`candle`+`wick`), saints with Santo or Santa, titles of the Order |
| `folk` | ferries, mines, vanilla villages, outposts, mansions | English countryside: `-ford -ham -wick -mere -by -ton -worth` |
| `dead` | crypts, catacombs, ruins, dungeons, ancient ruins | `given surname` for the dead of the place (`The Tomb of Aldous Venn`), and old fused syllables |
| `wild` | circles, shrines, hollows, the monument, swamp huts | `-moor -mere -tarn -dell -carr -gill` with a wild first half |
| `forge` | Cinder houses, Nether fortresses and bastions | smithing compounds (`stoke`+`wick`, `iron`+`mouth`) and titles of the forges |

The structure to culture and kind table is `tools/place_lex_text.py` (`STRUCT` for the 81 Noctis structures, `VANILLA` for 24 vanilla structure ids: five villages, pillager outpost, mansion, monument, ancient city, trial chambers, stronghold, desert pyramid, jungle temple, swamp hut, seven ruined portals, fortress, bastion remnant, end city). `tools/place_names.py --check` fails when a file of `data/noctis/worldgen/structure` has no entry.

71 kinds (hamlet, village, town, city, castle, keep, hold, fort, fortress, citadel, palace, manor, court, cathedral, chapel, abbey, monastery, hospice, shrine, bastion, watchtower, gate, pyre, hideout, spire, observatory, belfry, font, caravan, camp, warcamp, den, warren, grove, circle, moot, lodge, longhouse, mead hall, steading, longship, barrow, crypt, tomb, catacombs, ossuary, necropolis, graveyard, basilica, colosseum, prison, asylum, labyrinth, colossus, sanctum, mine, forge, ruin, landing, dais, hollow, outpost, monument, temple, hut, stronghold, vault, mansion, undercity, stand, portal) each have three to nine patterns. A pattern can be plain (`%s Hamlet`), for a person (`%s's Rest`, `The Tomb of %s`) or for a saint (`Chapel of Saint %s`). A form of the culture grammar is only chosen for a kind that has a pattern of that sort, so a castle is never named after a person and a tomb often is.

## Quality rules

`PlaceGen.ugly` / `ugly()` in Python (identical): a word is 3 to 11 letters, has a vowel, no letter three times in a row, no more than three consonants or two vowels in a row, and is not the same half twice (`mormor`). A fused join drops a doubled letter (`mor`+`ross` is `moross`). A proper noun is at most 26 letters. Draws that fail are redrawn up to 64 times. A blocklist of unfortunate fragments and whole words (`BLOCK_SUBSTR`, `BLOCK_WORD` in `tools/place_lex_words.py`) removes slurs and vulgar words even when they appear across a join. Words that read badly (tool-shop words for the forges, odd Latin) are listed in `PRUNE` in the same file.

The pass over the samples (60 names per culture, read after the first draft) removed: three-part compounds of long English words (`Cinderarcoal`, `Hymnbarn`), crop names for villages (`Lentilwick`), doubled-vowel syllables of the dead (`Nureruun`), the saint pattern `Saint %s Chapel` (now `Saint %s's Chapel`) and the tool names of the forge (`Wheeltail`). What is still weak is listed under "Known weaknesses".

## Determinism and uniqueness

`name = f(world seed, structure id, start chunk, attempt)`. The seed is mixed with SplitMix64 from the world seed, the FNV-1a of the structure id and the start chunk; `attempt` is the number of proper nouns already taken. Same seed and position always give the same name, in Java and in Python (forty golden names, `src/gametest/resources/place_names_golden.json`, are compared by `PlaceNamesTest`). The registry gives each place the first attempt (0 to 23) whose lowercase proper noun is not in use, then falls back to a Roman numeral (`Vharndale II`). So no two places of a world share a proper noun. The order of discovery decides which of two colliding places gets attempt 0, and that is then fixed forever by the saved name.

## Where it is stored and when (threads)

`PlaceNames` is a SavedData (`noctis:places` in the overworld's data folder): a list of places, version 1, bounded at 4096. A place holds the dimension, the structure id, the start chunk, the centre and radius, the proper noun, the pattern, the title, the saint gender, the seed of its founding line and `first`, the game time a player first came near (0 = never).

Worldgen runs on worker threads, so nothing is written there. `ChunkEvent.Load` only reads `chunk.getAllStarts()` and puts a record in a lock-free queue (at most 512); the server thread drains it every 20 ticks (64 per pass) and is the only writer. This is the same method the world brain uses for settlements. The alternative, naming at worldgen from the seed alone, would give names with no uniqueness guarantee, because two structures generated on different threads cannot see each other's names; so the pure function names a place and the registry settles collisions. A place has no name until its chunk has been loaded once; until then everything falls back to the type name.

Dirty is set on every new place and on the first discovery. A name is never changed after it is stored. A world with the brain switched off (`worldBrain=false`) still has names (`placeNames` is its own switch).

## Server API (for the rest of the mod and for the atlas)

All in `PlaceNames` (package `br.noctis`, server thread):

| Call | Returns |
|---|---|
| `PlaceNames.get(server)` | the registry |
| `PlaceNames.nameAt(ServerLevel, BlockPos)` | `Component` full name of the place at the point (inside, or within 24 blocks of its edge), or `null` in the wilds |
| `PlaceNames.nameOf(UUID siteId)` | full name by settlement id (`WorldBrain.Settlement.id`, the same id), or `null` |
| `PlaceNames.label(Settlement)`, `label(UUID, type)`, `label(type, x, z)` | the instance name, or the type name when the instance has none yet. Never `null` |
| `PlaceNames.shortLabel(UUID, type)` | the same without the title, for running text |
| `PlaceNames.all(ServerLevel)` | every named place of the dimension (for commands and tests, not for a player's map) |
| `PlaceNames.discoveredFor(ServerPlayer)` | `List<Known>`: what that player has discovered |
| `PlaceNames.neighbour(dim, x, z, exceptId)` | name of the nearest other place within 700 blocks, or `null` (the `{near}` slot of the dialogue) |

`record Known(long key, UUID id, Component name, Component noun, String kind, String culture, String dim, int x, int y, int z)`: a stable key, the settlement id, the full name, the type noun ("a castle"), the kind id (`castle`), the culture id (`house`), the dimension id (`minecraft:overworld`) and the centre of the structure.

## What the atlas must call (wt/atlas)

1. **Client list.** `PlaceNet.known()` returns an unmodifiable `List<PlaceNames.Known>`, oldest first, always on the client main thread, never `null`; empty before the first sync. Draw `k.name()` as the label, `k.noun()` as the tooltip's second line, `k.kind()` for the icon (71 kinds) and `k.culture()` for the colour (`PlaceNames.Place.hue()` has the same seven colours: `PlaceGen.lex().hue.get(culture)`), and `k.dim()` to filter by dimension. `k.x()`, `k.y()`, `k.z()` are the centre of the structure.
2. **When it changes.** The server sends the whole list on login (`PlaceNet.sendAll`) and one place on each discovery (`PlaceNet.add`); `PlaceNet.apply` updates the cache. There is no event; the atlas screen should read `known()` when it opens and when it redraws (it is a map lookup and a copy of at most 1024 small records). Nothing the player has not discovered is ever sent, so the map cannot leak.
3. **Server side** (an integrated or dedicated server can ask directly): `PlaceNames.discoveredFor(player)`.
4. **Waypoints.** A discovered place has a stable `key()` (FNV-1a of `dim|sid|cx|cz`), so a waypoint may refer to it and survive a reload.
5. **Registrar.** `PlaceNet` is registered in `Ledger.register` in the registrar `"15"`. Atlas uses `"13"` and might `"14"`; the integrator must give the final single number (the network version is the highest of the three, and the payload ids `noctis:places`, and the atlas's own, are different).
6. **Do not** put the names of undiscovered places on the map. For a creative or op view use `/noctis places all reveal` (marks every place of the dimension discovered, for the caller).

## Player-facing

- **Discovery title.** Every 40 ticks a player's surroundings are checked against the places of the dimension (a grid of 128-block cells, five by five cells, no allocation unless something is found). Inside `0.7 x radius + 36` blocks of the centre, the place is new to the player: it is saved in `noctis.places` (long array of keys, at most 1024, oldest dropped), the title shows the name coloured by culture and the subtitle says what it is: "A hamlet of the Hunter Order". `placeTitles=false` in `noctis-common.toml` keeps the discovery silent; `placeNames=false` turns the whole system off.
- **Where the proper name now appears.** Dialogue `{place}` and the new `{near}` slot, quest titles ("Hold the walls of Castle Vharndale"), the objective "Travel to Ravenmoor Hamlet (x, z)", escort and relic destinations, director omens, the chronicle and rumours, caravan arrivals, alarms, the Nemesis dossier places and homes, the Clans World tab list of towns, `/noctis world` commands.
- **Gazetteer.** `/noctis places gazetteer` writes a book with a cover and a page per discovered place: name, kind, position, dimension and its founding line ("Raised by Evander Venn in the year 412 of the Compact, on ground that had never once been warm."). Founder, year and line are derived from the place's seed, so they are the same every time. Lore stays in a book, there are no signs and no entrance markers.
- **Guide.** The page "Places and Names" (`places_names` in category World).
- **Commands.** `/noctis places [count]` (places you have found, nearest first), `/noctis places gazetteer`, `/noctis places all [reveal]` (op).

## Tools

`python tools/place_names.py --build` writes `data/noctis/places/lexicon.json` and the `noctis.place.*` keys of `en_us.json` and `pt_br.json` and the golden file. `--check` (wired into `tools/check.py`) fails on a stale lexicon, a structure without an entry, a pattern without exactly one `%s`, an untranslated pattern, an ugly or blocked name among 20000 draws, a duplicate among 5000 simulated placements, a stale golden file. `--samples N`, `--name SEED SID CX CZ`, `--sheet` (rewrites the block below). `python tools/i18n_places_pt.py` merges the Portuguese of the Java strings.

## Known weaknesses

- Nobody has seen a title or a book in a running client yet.
- Names are not retrofitted onto structures generated before the registry existed: a place is named when its chunk next loads.
- In Portuguese the dialogue lines that say "de {place}" give "de Castelo Vharndale": the descriptor is not contracted with the preposition. Natural enough on a map, a little stiff in a sentence.
- The founding lines are short and in the voice of the culture, not of the individual place. One in six places of a culture will share a template (with a different founder and year).
- The vanilla structures other than the 24 listed (shipwrecks, ocean ruins, buried treasure, mineshafts, igloos, ocean monument outposts) have no names.
- No cartographer NPC hands out the Gazetteer; the command is the only way. A town hall lectern would need a change to the structure templates, which another branch owns.
- The raw proper-noun space is about 8000 per culture before collisions (about 15 percent of 5000 draws repeat), which the registry absorbs; a world with thousands of places of one culture will see more `II` numerals.

## Samples

<!-- sample:begin (python tools/place_names.py --sheet) -->

Names made for world seed 4242, eight per culture, in English and Brazilian Portuguese. The proper noun is the same in both.

| Culture | Structure | English | Português |
|---|---|---|---|
| house | `blood_cathedral` | Cathedral of Sorrelspire | Catedral de Sorrelspire |
| house | `blood_citadel` | Mortlake Citadel of the Gilded Fast | Cidadela de Mortlake do Jejum Dourado |
| house | `blood_font` | Font of Dovsey | Fonte de Dovsey |
| house | `crimson_castle` | Castle Ysolnest | Castelo Ysolnest |
| house | `ivory_keep` | Keep of Lisoham | Fortaleza de Lisoham |
| house | `lilin_spire` | Sililarose Spire of the Hollow Crown | Torre de Sililarose da Coroa Oca |
| house | `scarlet_belfry` | Belfry of Dellacroix | Campanário de Dellacroix |
| house | `thorn_capital` | Mirlock of the Last Toast | Mirlock do Último Brinde |
| pack | `ashen_warcamp` | Warcamp of Nidhtun | Acampamento de Guerra de Nidhtun |
| pack | `ashen_warren` | Warren of Thrymane | Galeria de Thrymane |
| pack | `bjorn_longship` | Wake of Rimefang | Esteira de Rimefang |
| pack | `bjornheim_mead_hall` | Fjallvag Hall | Salão de Fjallvag |
| pack | `bjornheim_steading` | Thorpelt Steading | Aldeia de Thorpelt |
| pack | `bloodmaw_camp` | Camp of Skarpland | Acampamento de Skarpland |
| pack | `fang_hold` | Ulfrefall Hold | Reduto de Ulfrefall |
| pack | `frost_longhouse` | Grimnes Longhouse | Casa Comprida de Grimnes |
| order | `arcanum_observatory` | Vigilstow Orrery | Observatório de Vigilstow |
| order | `capela` | Chapel of Brandlock | Capela de Brandlock |
| order | `dawn_bastion` | Spearmere Bastion | Bastião de Spearmere |
| order | `dawn_chapel` | Chapel of Saint Edburga | Capela de Santa Edburga |
| order | `ember_bastion` | Keenstow Bulwark | Baluarte de Keenstow |
| order | `gunwarden_watchtower` | Pilgrim Watchtower | Torre de Vigia de Pilgrim |
| order | `hunter_village` | Village of Vigilcombe | Vila de Vigilcombe |
| order | `hunters_last_stand` | Plainreach Vigil | Vigília de Plainreach |
| folk | `minecraft:mansion` | Chipby Hall | Solar de Chipby |
| folk | `minecraft:pillager_outpost` | Nunburn Picket | Piquete de Nunburn |
| folk | `minecraft:village_desert` | Village of Hencroft | Vila de Hencroft |
| folk | `minecraft:village_plains` | Estonford Village | Vila de Estonford |
| folk | `minecraft:village_savanna` | Village of Tunwell | Vila de Tunwell |
| folk | `minecraft:village_snowy` | Village of Greenbrook | Vila de Greenbrook |
| folk | `minecraft:village_taiga` | Stowhill | Stowhill |
| folk | `ferry_landing` | Alderingham Landing | Embarcadouro de Alderingham |
| dead | `minecraft:ancient_city` | Buried Oeniakai | Cidade Soterrada de Oeniakai |
| dead | `minecraft:desert_pyramid` | Temple of Oenir | Templo de Oenir |
| dead | `minecraft:end_city` | Nyxdros Spire | Torre de Nyxdros |
| dead | `minecraft:jungle_temple` | The Lost Temple of Druvash | O Templo Perdido de Druvash |
| dead | `minecraft:ruined_portal` | Broken Gate of Azhmar | Portal Partido de Azhmar |
| dead | `minecraft:ruined_portal_desert` | Broken Gate of Ulvkar | Portal Partido de Ulvkar |
| dead | `minecraft:ruined_portal_jungle` | Broken Gate of Ghastrax | Portal Partido de Ghastrax |
| dead | `minecraft:ruined_portal_mountain` | Broken Gate of Sylmar | Portal Partido de Sylmar |
| wild | `minecraft:monument` | Dreadcopse Monument | Monumento de Dreadcopse |
| wild | `minecraft:swamp_hut` | Crookhaugh Hut | Cabana de Crookhaugh |
| wild | `circulo` | Circle of Banebourne | Círculo de Banebourne |
| wild | `mirror_shrine` | Vell's Shrine | Santuário de Vell |
| wild | `moon_circle` | Cressedge Circle | Círculo de Cressedge |
| wild | `sovereign_dais` | The Throne of Bleaklund | O Trono de Bleaklund |
| wild | `minecraft:monument` | The Deep of Swifthorn | As Profundezas de Swifthorn |
| wild | `minecraft:swamp_hut` | Toadslack Shack | Choupana de Toadslack |
| forge | `minecraft:bastion_remnant` | Bastion of Underfoot of the Deep Coal | Bastião de Underfoot do Carvão Profundo |
| forge | `minecraft:fortress` | Fortress of Nailsworth | Fortaleza de Nailsworth |
| forge | `cinder_forge` | Forge of Burnford | Forja de Burnford |
| forge | `cinder_forge_city` | Rolleding City | Cidade de Rolleding |
| forge | `cinder_palace` | Bellowsbolt Court | Corte de Bellowsbolt |
| forge | `minecraft:bastion_remnant` | Weldhall Bastion | Bastião de Weldhall |
| forge | `minecraft:fortress` | Fortress of Spikegate of the Ninth Furnace | Fortaleza de Spikegate da Nona Fornalha |
| forge | `cinder_forge` | Forgeson Foundry | Fundição de Forgeson |

<!-- sample:end -->
