# Place names (21/12/2026, branch wt/names)

Owner request: every village, castle, camp, dungeon and ruin must have a name, so that no two places feel the same. Until now the game knew only the TYPE of a structure (`WorldBrain.siteName("vesper_castle")` is "Vesper Castle" for every castle). Now every instance has its own proper noun, fixed for the life of the world.

**Status.** Implemented: generator (Java and Python mirror), registry, discovery title, use in quests, dialogue, omens, rumours (a rumour now names a place of the faction it is about), Clans World tab and commands, Gazetteer book with in-world access (scholar dialogue, library loot, refresh on open), Portuguese grammar for places in sentences, guide page, tests. Not yet seen in a running client (see TESTING.md). Not implemented: names for vanilla structures other than the 24 listed below, the atlas side is on `wt/atlas` (below: done 21/12/2026).

## What a name is

A name is three separate parts, so the descriptor can be translated and the proper noun never is:

| Part | Example | Translated | Stored |
|---|---|---|---|
| proper noun | `Vharndale`, `Aldous Venn`, `Orsa` | never | the string |
| pattern | `Castle %s` / `Castelo %s` | yes (`noctis.place.<kind>.<n>`) | the index of the kind's pattern |
| title (some great places) | `of the Ashen Court` / `da Corte Cinzenta` | yes (`noctis.place.title.<culture>.<n>`) | index or -1 |

Rendered: "Castle Vharndale", "Castelo Vharndale"; with a title "Castle Vharndale of the Ashen Court". Running text (dialogue, omens, quests) uses the short form without the title; lists and the discovery screen use the full form.

Brazilian Portuguese is built into the data, not patched afterwards. A saint's name carries its gender (`orsa:f`, `brannoc:m`), the pattern list of a kind has one entry per gender ("Chapel of Saint %s" has "Capela de Santo %s" and "Capela de Santa %s"), and the generator only picks the entry that agrees.

### A place inside a sentence (Portuguese grammar)

A descriptor has a gender and a number, and a sentence puts a preposition in front of it ("de", "em", "a", "por" fuse with the article: "do Castelo Vharndale", "na Capela de Santa Orsa", "ao Reduto de Vargedalr", "pelas Tocas de Olvheim"). Three tools make that work without a sentence knowing the gender:

1. **Running-text form** (`noctis.place.<kind>.<n>.t`, `Place.text()`). The pattern with its article: "o Castelo Vharndale", "a Capela de Santa Orsa", "Mirwyck" (a bare pattern keeps no article). English is the same pattern with a lowercase leading "The" ("the Castle ..."). This is what the dialogue slots `{place}` and `{near}` carry. `TextFill.contract` then fuses the preposition in front of the slot ("de {place}" becomes "do Castelo ...", "em" becomes "no", "a" becomes "ao" or "à", "por" becomes "pelo"; a capital "Em" and "De" keep their capital; a capital "A" is never fused because it starts a sentence). The 600 Portuguese dialogue lines already used "de/em/a/por/até/para {place}" and needed no edit.
2. **Wrapper** (`PlaceNames.in(prep, ...)`, keys `noctis.place.in.<prep>.<o|a|os|as|n>`). For text built in Java with `%s` (omens, quest titles, the chronicle, rumours, caravan arrival, alarms) the template has no preposition of its own in front of the `%s` in Portuguese and the wrapper brings it: `in("de", ...)` is "do %s", "da %s", "dos %s", "das %s" or "de %s" (bare proper noun), by the article class of the descriptor (`art` in the third column of the lexicon pattern rows). `art` gives only the article (for com, até, contra), `start` the article with a capital (a sentence that begins with the place). In English every wrapper is `%s`, the template keeps its "of" and "at". `Realm.prepOf(kind)`, `Director.OMEN_PREP` and the call sites choose the preposition. `tools/place_prep_pt.py` removes the preposition from the existing Portuguese templates (idempotent, `--check` lists any left).
3. **Founding lines** use `%1$s` (the text form) after a verb and `%4$s` (the proper noun alone, "Vharndale") after "de", "em", "a", "por", so no founding line needs a contraction (`tools/i18n_check.py` accepts `%4$s` where English has `%1$s` in `noctis.place.found.*`).

What is still stiff is listed under "Known weaknesses".

## Cultures

Seven voices, each with its own lists of syllables and compounds (2369 word parts together; each culture has at least 300):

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

The pass over the samples (60 names per culture after the first draft, then 150 per culture twice after the review) removed: three-part compounds of long English words (`Cinderarcoal`, `Hymnbarn`), crop names for villages (`Lentilwick`), doubled-vowel syllables of the dead (`Nureruun`), the saint pattern `Saint %s Chapel` (now `Saint %s's Chapel`), the tool names of the forge (`Wheeltail`), the weak forge and folk words (awl, rasp, pig, bar, bolt, furnace, smithy, chip, dan, cad; the folk and order suffixes -ing, -place, -town, -sted), clumsy h-cluster and q/x/dz syllables of the dead, the fiction and real names (Ravenholm, Dunwich, Cambridge, Lambridge and about 140 real English towns) and the fragment `cnut`. What is still weak is listed under "Known weaknesses".

Rules of the generator added by the review (Python `title_clash` and Java `PlaceGen.titleClash` are identical):

- A title is dropped when the pattern is a bare `%s` (a title needs a kind noun to hang on: "Mirwyck of the Gilded Fast" is not made), when the pattern already contains "of" (no chained "of ... of ..."), or when a word of the title (four letters or more) is inside the proper noun (no "Ashenholt of the Ashen Court").
- Word frequency cap: no word part of five letters or more may be more than 0.30 percent of the draws (`python tools/place_names.py --freq`, run by `--check` over 600 placements; the top words today are quill 0.29, moros 0.28, umbra 0.28). Closed-class endings (the `suf` and `mid` lists: -mere, -ford, -wick, -holt, and the like) are exempt on purpose: a culture of fifteen endings cannot have each below 0.3 percent, and a repeated ending is what makes a culture recognisable. Those reach about 1.4 percent each.
- Founding lines: at least 14 per culture (7 cultures, 98 lines), none repeated, each has the year and the founder and names the place, none starts with the place.

## Determinism and uniqueness

`name = f(world seed, structure id, start chunk, attempt)`. The seed is mixed with SplitMix64 from the world seed, the FNV-1a of the structure id and the start chunk; `attempt` is the number of proper nouns already taken. Same seed and position always give the same name, in Java and in Python (forty golden names, `src/gametest/resources/place_names_golden.json`, are compared by `PlaceNamesTest`). The registry gives each place the first attempt (0 to 23) whose lowercase proper noun is not in use, then falls back to a Roman numeral (`Vharndale II`). So no two places of a world share a proper noun. The order of discovery decides which of two colliding places gets attempt 0, and that is then fixed forever by the saved name.

**What is and is not deterministic.** The function is exact for the first attempt: the same seed, structure and start chunk always propose the same name, and the golden file proves Java and Python agree. A later attempt (a collision) depends on which names were already taken, so on the order in which chunks loaded; it is stable once saved but not reproducible from the seed alone. A settlement named by `adopt` (below) has its start chunk taken from its centre, so its name is the one the generator gives for that chunk, not necessarily the one worldgen would have proposed. Nothing in the game needs to recompute a name; the saved one is the truth.

**Cap.** A world holds at most 4096 places. Past that `register` returns `null` and logs one warning ("the book of names is full"); structures found from then on keep the name of their type, and the places already named are never evicted (a name must never change under a player who has read it). 4096 is about 40 times the structures a normal world loads in a long game.

**Version.** `PlaceNames.VERSION` is 1. A saved registry with another version is read as empty: every place is renamed from scratch the next time its chunk loads or its settlement is adopted, in an order that may differ from before, so names can change. This is intended while the mod has no public release (CLAUDE.md: no save compatibility); the player records hold hashes of places, so a reset also means players rediscover them (a hash with no place is skipped by the Gazetteer and the atlas).

## Where it is stored and when (threads)

`PlaceNames` is a SavedData (`noctis:places` in the overworld's data folder): a list of places, version 1, bounded at 4096 (see the cap above). A place holds the dimension, the structure id, the start chunk, the centre and radius, the proper noun, the pattern, the title, the saint gender, the seed of its founding line and `first`, the game time a player first came near (0 = never).

Worldgen runs on worker threads, so nothing is written there. `ChunkEvent.Load` only reads `chunk.getAllStarts()` and puts a record in a lock-free queue (at most 512); the server thread drains it every 20 ticks (64 per pass) and is the only writer. This is the same method the world brain uses for settlements. The alternative, naming at worldgen from the seed alone, would give names with no uniqueness guarantee, because two structures generated on different threads cannot see each other's names; so the pure function names a place and the registry settles collisions. A place has no name until its chunk has been loaded once, or its settlement adopted; until then everything falls back to the type name.

**Places that already exist.** Three paths name them: (1) the chunk-load queue; (2) `PlaceNames.rescan(player)` on login looks at the loaded chunks within 16 chunks of the player (the same idea as `WorldBrain.rescan`), which catches starts that loaded before the registry existed or were dropped while the queue was full; (3) `PlaceNames.adopt(server, 64)`, run at server start and then every 20 ticks until done, gives a name to every settlement of the world brain that has none, 64 a pass. `register` also looks a structure up by its centre, so a chunk that loads after its settlement was adopted returns the same place and never a second name.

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
2. **When it changes.** The server sends the whole list on login (`PlaceNet.sendAll`, cut in batches of 256 places: the first replaces the cache, the rest add to it) and one place on each discovery (`PlaceNet.add`); `PlaceNet.apply` updates the cache; the client clears it when it leaves a world (`ClientPlayerNetworkEvent.LoggingOut`). There is no event; the atlas screen should read `known()` when it opens and when it redraws (it is a map lookup and a copy of at most 4096 small records). Nothing the player has not discovered is ever sent, so the map cannot leak.
3. **Server side** (an integrated or dedicated server can ask directly): `PlaceNames.discoveredFor(player)`.
4. **Waypoints.** A discovered place has a stable `key()` (FNV-1a of `dim|sid|cx|cz`), so a waypoint may refer to it and survive a reload.
5. **Registrar.** `PlaceNet` is registered in `Ledger.register` in the registrar `"18"` (17 before the structure models of the map added a pose to `atlas_sites`), with `AtlasNet` (now registered from the same registrar, `AtlasNet.register(r)`), `MightNet`, `DialogueNet`, `NemesisNet` and `RealmNet`.
6. **Done on `wt/atlas` (21/12/2026).** The map and the compass label every discovered structure with `Place.full()` and the type noun (`PlaceNet.places()` keeps the structure id the `Known` record leaves out, so the atlas can match its own list); `AtlasPlaces.merge` joins the two lists with no duplicate marker; the two discovery rules agree on the server (`PlaceNames.discoverAt` from the atlas probe, `AtlasServer.named` from `PlaceNames.found`). See docs/ATLAS.md section 4, "Names".
7. **Do not** put the names of undiscovered places on the map. For a creative or op view use `/noctis places all reveal` (marks every place of the dimension discovered, for the caller).

## Player-facing

- **Discovery title.** Every 40 ticks a player's surroundings are checked against the places of the dimension (a grid of 128-block cells, five by five cells, no allocation unless something is found). Inside `0.7 x radius + 36` blocks of the centre, the place is new to the player: it is saved in `noctis.places` (a long array of place hashes with no forgetting: a world has at most 4096 places, so it is at most 32 KB, and the server keeps a hash set per player for the look-around until logout), the title shows the name coloured by culture and the subtitle says what it is: "A hamlet of the Hunter Order". `placeTitles=false` in `noctis-common.toml` keeps the discovery silent; `placeNames=false` turns the whole system off.
- **Where the proper name now appears.** Dialogue `{place}` and the new `{near}` slot, quest titles ("Hold the walls of Castle Vharndale"), the objective "Travel to Ravenmoor Hamlet (x, z)", escort and relic destinations, director omens, the chronicle and rumours, caravan arrivals, alarms, the Nemesis dossier places and homes, the Clans World tab list of towns, `/noctis world` commands.
- **Gazetteer.** A written book with a cover and a page per discovered place: name, kind, position, dimension and its founding line ("Raised by Evander Venn in the year 412 of the Compact, on ground that had never once been warm."). Founder, year and line are derived from the place's seed, so they are the same every time. Lore stays in a book, there are no signs and no entrance markers. How a player gets one in the world:
  - **A scholar** of any house (the NPC with the scholar role, the same one that teaches the Web arts) has the option "Do you keep a record of the places hereabouts?" in the dialogue hub: it writes the Gazetteer, or brings the one you carry up to date, never a duplicate. With nothing discovered it says so and gives nothing.
  - **Library loot.** A 35 percent chance in the chests of the ten town libraries, the castle library and the library room (`loot_modifiers/gazetteer_libraries.json` adds `injects/gazetteer.json`). Found in a chest it is a blank Gazetteer (title "Gazetteer", a page that says it is blank) carrying the marker `noctis_gazetteer`.
  - **It rewrites itself.** A book with the marker is rewritten for whoever holds it when they discover a place, when they log in, and when they right click it (`PlayerInteractEvent.RightClickItem`, before the book opens), so a found copy fills with the reader's own places and a scholar's copy is never out of date. It lists the newest 96 places when there are more.
  - `/noctis places gazetteer` still writes one (for creative play and tests).
- **Rumours.** A whisper that is about a faction (war, hunger, weakness, a lost leader, a raid, peace) now also names a place of that faction ("The storehouses of Castle Vharndale are the first to run dry"): the hungriest settlement for hunger, the weakest garrison for weakness, the seat (highest tier) for a lost leader or for peace, and a settlement chosen by the tale's own time and kind for war and raids, so the same tale always names the same place. With no settlement of that faction or no brain the old line is used (`Gossip.siteOf`, `Realm.WHISPER_AT`).
- **Guide.** The page "Places and Names" (`places_names` in category World).
- **Commands.** `/noctis places [count]` (places you have found, nearest first), `/noctis places gazetteer`, `/noctis places all [reveal]` (op).

## Tools

`python tools/place_names.py --build` writes `data/noctis/places/lexicon.json` and the `noctis.place.*` keys of `en_us.json` and `pt_br.json` and the golden file. `--check` (wired into `tools/check.py`) fails on a stale lexicon, a structure without an entry, a pattern without exactly one `%s`, an untranslated pattern, an ugly or blocked name among 20000 draws, a duplicate among 5000 simulated placements, a stale golden file. `--samples N`, `--name SEED SID CX CZ`, `--sheet` (rewrites the block below), `--freq [N]` (word frequency report, cap 0.30 percent; also run by `--check`). `python tools/place_prep_pt.py` removes the preposition from the Portuguese templates that now receive a wrapper (`--check` lists any left). `python tools/i18n_places_pt.py` merges the Portuguese of the Java strings.

## Known weaknesses

- Nobody has seen a title, a book or a scholar's new option in a running client yet; the loot table is checked by the data loader and `check_books.py` only.
- A place with no name yet falls back to the type name, which has no gender in the data: after a preposition that fallback reads "de Hunter Village" in English-shaped text and "de Aldeia de Caçadores" in Portuguese. The Java-side wrappers fix named places only; and the few templates that were not on the list of `tools/place_prep_pt.py` (anything added later that puts a `%s` place after a preposition) still read "de Castelo X".
- The generated names are better than the first draft but not hand-written. Read at 150 per culture after the review, the rest of the weakness is: the dead names are often harsh and alien ("Rheshaezen", "Thornarmar"), the pack names sometimes pile up consonants ("Dvoleland", "Snobol"), the forge has occasional awkward compounds, a few surname-places read like a person with a trade ("Fisher Spire"). Roughly one in twelve draws would not be missed if cut by hand.
- Closed-class endings (-mere -ford -wick and the like) repeat at up to 1.4 percent of names by design; only words are capped at 0.30 percent.
- The founding lines are short, 14 per culture, in the voice of the culture and not of the individual place. About one in fourteen places of a culture will share a template (with a different founder and year).
- The vanilla structures other than the 24 listed (shipwrecks, ocean ruins, buried treasure, mineshafts, igloos, ocean monument outposts) have no names.
- A name derived by `adopt` is not the one worldgen would have proposed (see the determinism section); a collision-order name is not reproducible from the seed alone.
- The scholar writes the book for free. A price, or a house reputation requirement, was not asked for.
- The raw proper-noun space is about 8000 per culture before collisions (about 15 percent of 5000 draws repeat), which the registry absorbs; a world with thousands of places of one culture will see more `II` numerals.

## Samples

<!-- sample:begin (python tools/place_names.py --sheet) -->

Names made for world seed 4242, eight per culture, in English and Brazilian Portuguese. The proper noun is the same in both.

| Culture | Structure | English | Português |
|---|---|---|---|
| house | `blood_cathedral` | Cathedral of Sorrelwynd | Catedral de Sorrelwynd |
| house | `blood_citadel` | Mortlake Citadel of the Gilded Fast | Cidadela de Mortlake do Jejum Dourado |
| house | `blood_font` | Font of Dovale | Fonte de Dovale |
| house | `crimson_castle` | Castle Ysolthorne | Castelo Ysolthorne |
| house | `ivory_keep` | Keep of Lisorose | Fortaleza de Lisorose |
| house | `lilin_spire` | Spire of Roshurst | Torre de Roshurst |
| house | `scarlet_belfry` | Belfry of Dellacroix | Campanário de Dellacroix |
| house | `thorn_capital` | Mirwyck | Mirwyck |
| pack | `ashen_warcamp` | Warcamp of Kraftvoll | Acampamento de Guerra de Kraftvoll |
| pack | `ashen_warren` | Olvheim Burrows | Tocas de Olvheim |
| pack | `bjorn_longship` | Wake of Borkborg | Esteira de Borkborg |
| pack | `bjornheim_mead_hall` | Bergmoor Hall | Salão de Bergmoor |
| pack | `bjornheim_steading` | Stormhollow Steading | Aldeia de Stormhollow |
| pack | `bloodmaw_camp` | Camp of Kveldwynd | Acampamento de Kveldwynd |
| pack | `fang_hold` | Vargedalr Hold | Reduto de Vargedalr |
| pack | `frost_longhouse` | Raventind Longhouse | Casa Comprida de Raventind |
| order | `arcanum_observatory` | Starcliff Orrery | Observatório de Starcliff |
| order | `capela` | Saint Aldhelm's Chapel | Capela de Santo Aldhelm |
| order | `dawn_bastion` | Bastion of Wickvale | Bastião de Wickvale |
| order | `dawn_chapel` | Chapel of Saint Edburga | Capela de Santa Edburga |
| order | `ember_bastion` | Unitywell Bulwark | Baluarte de Unitywell |
| order | `gunwarden_watchtower` | Watch of Sundale | Vigia de Sundale |
| order | `hunter_village` | Village of Quillwick | Vila de Quillwick |
| order | `hunters_last_stand` | Palethorpe Vigil | Vigília de Palethorpe |
| folk | `minecraft:mansion` | Abbothurst Hall | Solar de Abbothurst |
| folk | `minecraft:pillager_outpost` | Outpost of Oldness | Posto de Oldness |
| folk | `minecraft:village_desert` | Reedford Village | Vila de Reedford |
| folk | `minecraft:village_plains` | Cherrysey Village | Vila de Cherrysey |
| folk | `minecraft:village_savanna` | Gilden | Gilden |
| folk | `minecraft:village_snowy` | Quillworth Village | Vila de Quillworth |
| folk | `minecraft:village_taiga` | Kelwick Village | Vila de Kelwick |
| folk | `ferry_landing` | Wystock Landing | Embarcadouro de Wystock |
| dead | `minecraft:ancient_city` | Buried Kariathar | Cidade Soterrada de Kariathar |
| dead | `minecraft:desert_pyramid` | Temple of Erevrax | Templo de Erevrax |
| dead | `minecraft:end_city` | Sylrax Spire | Torre de Sylrax |
| dead | `minecraft:jungle_temple` | The Lost Temple of Gravesh | O Templo Perdido de Gravesh |
| dead | `minecraft:ruined_portal` | Broken Gate of Dragast | Portal Partido de Dragast |
| dead | `minecraft:ruined_portal_desert` | Broken Gate of Tyreth | Portal Partido de Tyreth |
| dead | `minecraft:ruined_portal_jungle` | Broken Gate of Lethedros | Portal Partido de Lethedros |
| dead | `minecraft:ruined_portal_mountain` | Broken Gate of Bryntum | Portal Partido de Bryntum |
| wild | `minecraft:monument` | Sorrowscar Monument | Monumento de Sorrowscar |
| wild | `minecraft:swamp_hut` | Brackensand Hut | Cabana de Brackensand |
| wild | `circulo` | Circle of Hazeroot | Círculo de Hazeroot |
| wild | `mirror_shrine` | Vell's Shrine | Santuário de Vell |
| wild | `moon_circle` | Waneroot Circle | Círculo de Waneroot |
| wild | `sovereign_dais` | The Throne of Scrubpool | O Trono de Scrubpool |
| wild | `minecraft:monument` | Oakweald Monument | Monumento de Oakweald |
| wild | `minecraft:swamp_hut` | Knotfield Hut | Cabana de Knotfield |
| forge | `minecraft:bastion_remnant` | Bastion of Blackfell | Bastião de Blackfell |
| forge | `minecraft:fortress` | Fortress of Kilnworth | Fortaleza de Kilnworth |
| forge | `cinder_forge` | Forge of Hazehearth | Forja de Hazehearth |
| forge | `cinder_forge_city` | Brandrift City | Cidade de Brandrift |
| forge | `cinder_palace` | Leadheap Court | Corte de Leadheap |
| forge | `minecraft:bastion_remnant` | Fumefall Bastion | Bastião de Fumefall |
| forge | `minecraft:fortress` | Ochrewharf Fortress | Fortaleza de Ochrewharf |
| forge | `cinder_forge` | Dross Foundry | Fundição de Dross |

<!-- sample:end -->
