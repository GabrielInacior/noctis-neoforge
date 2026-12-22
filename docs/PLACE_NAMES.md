# Place names (21/12/2026, branch wt/names; second pass 21/12/2026)

Owner request: every village, castle, camp, dungeon and ruin must have a name, so that no two places feel the same. Until now the game knew only the TYPE of a structure (`WorldBrain.siteName("vesper_castle")` is "Vesper Castle" for every castle). Now every instance has its own proper noun, fixed for the life of the world.

**Status.** Implemented: generator (Java and Python mirror), registry, discovery title, use in quests, dialogue, omens, rumours (a rumour now names a place of the faction it is about), Clans World tab and commands, Gazetteer book with in-world access (scholar dialogue, library loot, refresh on open), Portuguese grammar for places in sentences, guide page, tests. Not yet seen in a running client (see TESTING.md). Second pass: the names were re-read at about 330 per culture and the dead and the pack were rebuilt (see "Quality rules"), the 11 vanilla structures that had no name now have one (shipwrecks, buried treasure, mineshafts, igloos, ocean ruins, trail ruins, Nether fossils, and the jungle temple, whose id was wrong), a place with no name yet reads correctly in Brazilian Portuguese after a preposition, and the registry keeps minor places apart so that they cannot use up the room of the castles. Not implemented: the desert well and the fossils of the Overworld are features, not structures, so they have no start in a chunk and cannot be named this way. The atlas side is on `wt/atlas` (below: done 21/12/2026).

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

A place that has no name yet (its chunk has not been seen, or the registry is full) reads correctly in Brazilian Portuguese too: the lexicon carries `siteart`, the article (`o`, `a`) of the Portuguese name of each of the 40 settlement types, read from the translation of the name, so the wrapper puts the article in front of the type name and the dialogue slot `{place}` reads "na Aldeia dos Caçadores", "do Castelo Vesper", "da Última Resistência dos Caçadores" and not "em Aldeia dos Caçadores" (`PlaceNames.typeText`, `PlaceGen.siteArt`; `--check` fails when a settlement type has no Portuguese name).

What is still stiff is listed under "Known weaknesses".

## Cultures

Eight voices, each with its own lists of syllables and compounds (2856 word parts together; each culture has at least 300):

| Culture | Used by | Grammar |
|---|---|---|
| `house` | Vesper, Thorn and the vampire houses (Gehena) | invented compounds (`vharn`+`hald`, `mor`+`vesper`), surnames, `given surname` for places named after somebody; titles of the court |
| `pack` | Frostfang, Ashen, Bjornheim, the Threshold | Norse-ish compounds (`hrafn`+`holt`, `skarn`+`fell`), patronymics, `Frode Moonwalker's Camp` |
| `order` | Dawn, Penitent, hunter places | ecclesiastic and martial English (`candle`+`wick`), saints with Santo or Santa, titles of the Order |
| `folk` | ferries, mines, vanilla villages, outposts, mansions | English countryside: `-ford -ham -wick -mere -by -ton -worth` |
| `dead` | crypts, catacombs, ruins, dungeons, ancient ruins | `given surname` for the dead of the place (`The Tomb of Aldous Venn`), and old fused syllables |
| `wild` | circles, shrines, hollows, the monument, swamp huts | `-moor -mere -tarn -dell -carr -gill` with a wild first half |
| `forge` | Cinder houses, Nether fortresses and bastions | smithing compounds (`stoke`+`wick`, `iron`+`mouth`) and titles of the forges |
| `sea` | shipwrecks and buried treasure | the name of a ship (`Weeping Heron`, `Saltmaid`) or of a sailor with the nickname the harbour gave them (`Jory Blackfin`); added in the second pass |

The structure to culture and kind table is `tools/place_lex_text.py` (`STRUCT` for the 81 Noctis structures, `VANILLA` for all 34 vanilla structure ids of the 26.1.2 jar: five villages, pillager outpost, mansion, monument, ancient city, trial chambers, stronghold, desert pyramid, jungle pyramid, swamp hut, seven ruined portals, fortress, bastion remnant, end city, and the eleven added by the second pass: two shipwrecks, buried treasure, two ocean ruins, two mineshafts, igloo, Nether fossil, trail ruins). `tools/place_names.py --check` fails when a file of `data/noctis/worldgen/structure` has no entry, when a vanilla structure of `VANILLA_IDS` has none, or when `VANILLA` lists an id that is not a structure (the first draft listed `minecraft:jungle_temple`, which does not exist, so jungle temples had no name until the second pass).

78 kinds (hamlet, village, town, city, castle, keep, hold, fort, fortress, citadel, palace, manor, court, cathedral, chapel, abbey, monastery, hospice, shrine, bastion, watchtower, gate, pyre, hideout, spire, observatory, belfry, font, caravan, camp, warcamp, den, warren, grove, circle, moot, lodge, longhouse, mead hall, steading, longship, barrow, crypt, tomb, catacombs, ossuary, necropolis, graveyard, basilica, colosseum, prison, asylum, labyrinth, colossus, sanctum, mine, forge, ruin, landing, dais, hollow, outpost, monument, temple, hut, stronghold, vault, mansion, undercity, stand, portal, and the seven of the second pass: wreck, hoard, drowned, diggings, igloo, fossil, buried) each have three to nine patterns. A pattern can be plain (`%s Hamlet`), for a person (`%s's Rest`, `The Tomb of %s`) or for a saint (`Chapel of Saint %s`). A form of the culture grammar is only chosen for a kind that has a pattern of that sort, so a castle is never named after a person and a tomb often is.

## Quality rules

`PlaceGen.ugly` / `ugly()` in Python (identical): a word is 3 to 11 letters, has a vowel, no letter three times in a row, no more than three consonants or two vowels in a row, and is not the same half twice (`mormor`). A fused join drops a doubled letter (`mor`+`ross` is `moross`). A proper noun is at most 26 letters. Draws that fail are redrawn up to 64 times. A blocklist of unfortunate fragments and whole words (`BLOCK_SUBSTR`, `BLOCK_WORD` in `tools/place_lex_words.py`) removes slurs and vulgar words even when they appear across a join. Words that read badly (tool-shop words for the forges, odd Latin) are listed in `PRUNE` in the same file.

The pass over the samples (60 names per culture after the first draft, then 150 per culture twice after the review) removed: three-part compounds of long English words (`Cinderarcoal`, `Hymnbarn`), crop names for villages (`Lentilwick`), doubled-vowel syllables of the dead (`Nureruun`), the saint pattern `Saint %s Chapel` (now `Saint %s's Chapel`), the tool names of the forge (`Wheeltail`), the weak forge and folk words (awl, rasp, pig, bar, bolt, furnace, smithy, chip, dan, cad; the folk and order suffixes -ing, -place, -town, -sted), clumsy h-cluster and q/x/dz syllables of the dead, the fiction and real names (Ravenholm, Dunwich, Cambridge, Lambridge and about 140 real English towns) and the fragment `cnut`. What is still weak is listed under "Known weaknesses".

**Second review (21/12/2026, branch wt/names).** About 330 names per culture were read again with a critical eye, in English and in the Portuguese patterns, plus `python tools/place_names.py --review` (harsh, long and monotonous shares per culture). What was wrong, and what was done:

- **The dead and the pack were assembled from syllables with no rule for how two halves meet.** Examples from the first draft: `Ilxkesh`, `Skululeth`, `Qordros`, `Azhaemir`, `Yrnkoth` (dead); `Dvolspear`, `Bloodlid`, `Coldlag`, `Snobol`, `Hjalmpelt` (pack). Both cultures were rebuilt with a join rule that is only data (no change to the generator): the halves are sorted by the letter they end and start with. The dead now join a consonant ending to a vowel start (`Karoth`, `Venaeth`, `Thulora`) or a vowel ending to a consonant start (`Ossamar`, `Lethedess`, `Nyxawyr`), 125 + 100 syllables; the pack joins an English kenning to an English word (`Frostfang`, `Wolfhowl`), a Norse root to a Norse ending (`Skarnfors`, `Hrimtind`) and the two only through a short list of endings that work in both (`-heim -gard -dal -holt -fell -hold`), so `Bloodlid` can no longer happen. Patronymics (`Eriksson`) are used only after a given name, never as a place by themselves.
- **Real towns and fiction came through.** `Mortlake` (7 of 21000 draws before), `Ulverston` (15), `Jarrow` (21), `Elminster` (a Forgotten Realms wizard, from `-minster`), `Dunhall`, `Ingland`; the `-chester`, `-minster`, `-ingham`, `-hampton`, `-land` and `-sey` endings of the folk and `-sea`, `-end` of the order and the wild are gone, so no culture is one real English ending repeated. Real persons and TV characters out of the pack names (Ulfric, Lagertha, Leif Eriksson, Ragnar).
- **Words that read as something else.** `Temperend`, `Unityward`, `Sniperill` (a sniper), `Nightsoil` (a euphemism for sewage), `Squallbell`, the order's `Nunn` and `Meek`, `Fisher Spire` and `Fletcher Hideout` (surname-only places for the order are now only used with a possessive: `Mercer's Chapel`).
- **Blocklist.** `BLOCK_SUBSTR` and `BLOCK_WORD` in `tools/place_lex_words.py` now carry the slurs and vulgar words of Brazilian Portuguese as well as English (`bosta`, `merda`, `caralh`, `porra`, `puta`, `buceta`, `piroca`, `cacete`, `viado`, `bicha`, `foda`, `arrombad`, `bundao`, `cagar`, `gozar`, `macaco`, `crioulo` and so on, as substrings; `cu`, `pau`, `rola`, `pica`, `pinto`, `teta`, `rabo` as whole words) and a few English ones (`cock`, `dick`, `fart`, `pimp`, `slave`, `gash`, `dong`, `bollock`, `wanker`), plus the names of fiction and the real Scandinavian towns (`dunhall`, `moria`, `bergen`, `oslo`). A blocked draw is redrawn up to 64 times.
- **Gate.** `--check` fails when more than 1.0 percent of the names of a culture contain a letter group nobody can say (`xh zh jh dz ghl xk ilx yrn tsch`, a `q` not followed by `u`, four consonants in a row of the unvoiced kind). Before the pass, 3.3 percent of the names of the dead had one; now none of them do, and 7 of 6900 names do (0.10 percent) over all cultures.
- **Variety.** More saints for the order (24 more), more syllables for the dead, more nouns and names for the sea. Raw repeat rate over 5000 draws: 479 (9.6 percent; was 797, 15.9 percent), so the registry has fewer collisions to settle.

Rules of the generator added by the review (Python `title_clash` and Java `PlaceGen.titleClash` are identical):

- A title is dropped when the pattern is a bare `%s` (a title needs a kind noun to hang on: "Mirwyck of the Gilded Fast" is not made), when the pattern already contains "of" (no chained "of ... of ..."), or when a word of the title (four letters or more) is inside the proper noun (no "Ashenholt of the Ashen Court").
- Word frequency cap: no word part of five letters or more may be more than 0.30 percent of the draws (`python tools/place_names.py --freq`, run by `--check` over 600 placements; the top words today are quill 0.29, moros 0.28, umbra 0.28). Closed-class endings (the `suf` and `mid` lists: -mere, -ford, -wick, -holt, and the like) are exempt on purpose: a culture of fifteen endings cannot have each below 0.3 percent, and a repeated ending is what makes a culture recognisable. Those reach about 1.4 percent each.
- Founding lines: at least 14 per culture (7 cultures, 98 lines), none repeated, each has the year and the founder and names the place, none starts with the place.

## Determinism and uniqueness

`name = f(world seed, structure id, start chunk, attempt)`. The seed is mixed with SplitMix64 from the world seed, the FNV-1a of the structure id and the start chunk; `attempt` is the number of proper nouns already taken. Same seed and position always give the same name, in Java and in Python (forty golden names, `src/gametest/resources/place_names_golden.json`, are compared by `PlaceNamesTest`). The registry gives each place the first attempt (0 to 23) whose lowercase proper noun is not in use, then falls back to a Roman numeral (`Vharndale II`). So no two places of a world share a proper noun. The order of discovery decides which of two colliding places gets attempt 0, and that is then fixed forever by the saved name.

**What is and is not deterministic.** The function is exact for the first attempt: the same seed, structure and start chunk always propose the same name, and the golden file proves Java and Python agree. A later attempt (a collision) depends on which names were already taken, so on the order in which chunks loaded; it is stable once saved but not reproducible from the seed alone. A settlement named by `adopt` (below) has its start chunk taken from its centre, so its name is the one the generator gives for that chunk, not necessarily the one worldgen would have proposed. Nothing in the game needs to recompute a name; the saved one is the truth.

**Minor places.** A shipwreck, a mineshaft, a ruined portal, a buried hoard, an ocean ruin, an igloo, a fossil or a buried road (the `MINOR` kinds in `tools/place_lex_text.py`) are many and small. At most `PlaceNames.MAX_MINOR` = 1024 of the 4096 places are minor; after that `register` returns `null` for a minor place (one warning in the log) and a castle or a village is still named. A Gazetteer that holds more than 96 places drops the minor ones first (`PlaceBook.shown`), keeping the order of discovery.

**Hidden places.** The `HIDDEN` kinds (buried treasure, mineshafts, trail ruins) are discovered only from 12 blocks below to 30 above the lowest block of their bounding box and within 20 blocks across (`Place.reaches`, `Place.trigger`), so walking over a mineshaft or along a beach does not announce what is under the feet. The same rule applies to the atlas probe only through `discoverAt`, which already requires the structure to be found.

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
5. **Registrar.** `PlaceNet` is registered in `Ledger.register` in the registrar `"19"` (17 before the structure models of the map added a pose to `atlas_sites`, 18 with that pose, 19 with the `PREF` action of `atlas_act`), with `AtlasNet` (now registered from the same registrar, `AtlasNet.register(r)`), `MightNet`, `DialogueNet`, `NemesisNet` and `RealmNet`.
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

`python tools/place_names.py --build` writes `data/noctis/places/lexicon.json` and the `noctis.place.*` keys of `en_us.json` and `pt_br.json` and the golden file. `--check` (wired into `tools/check.py`) fails on a stale lexicon, a structure without an entry, a pattern without exactly one `%s`, an untranslated pattern, an ugly or blocked name among 20000 draws, a duplicate among 5000 simulated placements, a stale golden file. `--samples N`, `--name SEED SID CX CZ`, `--sheet` (rewrites the block below), `--freq [N]` (word frequency report, cap 0.30 percent; also run by `--check`), `--review [N]` (per culture the share of harsh, long and monotonous names and a dozen of them). `python tools/place_prep_pt.py` removes the preposition from the Portuguese templates that now receive a wrapper (`--check` lists any left). `python tools/i18n_places_pt.py` merges the Portuguese of the Java strings.

## Known weaknesses

- Nobody has seen a title, a book or a scholar's new option in a running client yet; the loot table is checked by the data loader and `check_books.py` only.
- The fallback of a place with no name yet is fixed for the 40 settlement types, and `tools/place_prep_pt.py --check` finds no template left; a template added later that puts a place after a preposition with no wrapper still reads "de Castelo X". The admin commands (`/noctis world`, `RealmCommand`) print the plain label without an article on purpose.
- The generated names are better than the first draft but not hand-written. After the second review (330 per culture) what remains: the dead are now melodic but similar to each other (`-oth -eth -ath -orn` are 3.2 to 4.2 percent of their endings each, and `Cynedess`, `Brunadrel` read as one family), the order still leans on virtue and church words (`Faithmoor`, `Psalmbury`, `Vigilwatch`), the wild has some animal plus landform pairs that are comic (`Toadbush`), the folk has `-by -wick -worth` in about a fifth of its names, the forge has `-ell` and `-rth` in one name of nine, and ship names are two words (`Weeping Heron`), which is longer than anything else (half of the sea names have 13 letters or more, so the discovery title shows only the proper noun). Roughly one draw in fifteen would still be cut by hand.
- Portuguese: a ship or a sailor keeps its English proper noun (`O Naufrágio de Weeping Heron`), with no article of its own, because the gender of an invented English name cannot be known. A mineshaft with a person's name reads "Escavações de Orrin Knucklebone", which is grammatical but plain.
- Closed-class endings (-mere -ford -wick and the like) repeat at up to 1.4 percent of names by design; only words are capped at 0.30 percent.
- The founding lines are short, 14 per culture, in the voice of the culture and not of the individual place. About one in fourteen places of a culture will share a template (with a different founder and year).
- The desert well, the Overworld fossils and every other placed feature (as opposed to structure) are not named: a feature leaves no start in a chunk. The 11 vanilla structures of the second pass were checked by the generator, the lang keys and the GameTest, not by walking to them in a client; the hidden-kind discovery rule (12 below, 30 above, 20 across) is a guess that has not been felt in play.
- A name derived by `adopt` is not the one worldgen would have proposed (see the determinism section); a collision-order name is not reproducible from the seed alone.
- The scholar writes the book for free. A price, or a house reputation requirement, was not asked for.
- The raw proper-noun space is about 8000 per culture before collisions (about 15 percent of 5000 draws repeat), which the registry absorbs; a world with thousands of places of one culture will see more `II` numerals.

## Samples

<!-- sample:begin (python tools/place_names.py --sheet) -->

Names made for world seed 4242, eight per culture, in English and Brazilian Portuguese. The proper noun is the same in both.

| Culture | Structure | English | Português |
|---|---|---|---|
| house | `blood_cathedral` | Ebonfall Cathedral | Catedral de Ebonfall |
| house | `blood_citadel` | Ellery Citadel of the Gilded Fast | Cidadela de Ellery do Jejum Dourado |
| house | `blood_font` | Wynvale Font | Fonte de Wynvale |
| house | `crimson_castle` | Castle Zephmarrow | Castelo Zephmarrow |
| house | `ivory_keep` | Korsorrow Donjon | Torre de Korsorrow |
| house | `lilin_spire` | Kendrick Spire | Torre de Kendrick |
| house | `scarlet_belfry` | Ravtower Belfry | Campanário de Ravtower |
| house | `thorn_capital` | City of Vance | Cidade de Vance |
| pack | `minecraft:igloo` | Bjorness Igloo | Iglu de Bjorness |
| pack | `ashen_warcamp` | Hoarstad Muster | Ponto de Reunião de Hoarstad |
| pack | `ashen_warren` | Thunderidge Warren | Galeria de Thunderidge |
| pack | `bjorn_longship` | Wake of Eldwake | Esteira de Eldwake |
| pack | `bjornheim_mead_hall` | Mead Hall of Bonemoor | Salão de Hidromel de Bonemoor |
| pack | `bjornheim_steading` | Hrafnvoll Garth | Aldeia de Hrafnvoll |
| pack | `bloodmaw_camp` | Falkreach Encampment | Acampamento Falkreach |
| pack | `fang_hold` | Fangden Hold | Reduto de Fangden |
| order | `arcanum_observatory` | Vigilholm Orrery | Observatório de Vigilholm |
| order | `capela` | Chapel of Choirmarch | Capela de Choirmarch |
| order | `dawn_bastion` | Bastion of Psalmbury | Bastião de Psalmbury |
| order | `dawn_chapel` | Mercer's Chapel | Capela de Mercer |
| order | `ember_bastion` | Beaconrise Bulwark | Baluarte de Beaconrise |
| order | `gunwarden_watchtower` | Watch of Faithmoor | Vigia de Faithmoor |
| order | `hunter_village` | Village of Vigilwatch | Vila de Vigilwatch |
| order | `hunters_last_stand` | Vesperclose Vigil | Vigília de Vesperclose |
| folk | `minecraft:mansion` | Wynford Hall | Solar de Wynford |
| folk | `minecraft:mineshaft` | Old Southford Diggings | Velhas Escavações de Southford |
| folk | `minecraft:mineshaft_mesa` | Old Bushburn Diggings | Velhas Escavações de Bushburn |
| folk | `minecraft:pillager_outpost` | Haleborough Outpost | Posto de Haleborough |
| folk | `minecraft:village_desert` | Duckfield Village | Vila de Duckfield |
| folk | `minecraft:village_plains` | Oxgate | Oxgate |
| folk | `minecraft:village_savanna` | Fencross Village | Vila de Fencross |
| folk | `minecraft:village_snowy` | Village of Newcot | Vila de Newcot |
| dead | `minecraft:ancient_city` | Undercity of Aeriamere | Cidade Soterrada de Aeriamere |
| dead | `minecraft:desert_pyramid` | Temple of Venior | Templo de Venior |
| dead | `minecraft:end_city` | Fioralor Spire | Torre de Fioralor |
| dead | `minecraft:jungle_pyramid` | The Lost Temple of Oriavel | O Templo Perdido de Oriavel |
| dead | `minecraft:nether_fossil` | The Bones of Odile Mourne | Os Ossos de Odile Mourne |
| dead | `minecraft:ocean_ruin_cold` | The Drowned Tomb of Yolande | A Tumba Afogada de Yolande |
| dead | `minecraft:ocean_ruin_warm` | The Sunken Ruins of Ulvura | As Ruínas Afundadas de Ulvura |
| dead | `minecraft:ruined_portal` | Broken Gate of Auramor | Portal Partido de Auramor |
| wild | `minecraft:monument` | Gloamloch Monument | Monumento de Gloamloch |
| wild | `minecraft:swamp_hut` | Aspenslope Hut | Cabana de Aspenslope |
| wild | `circulo` | Circle of Kestrelbush | Círculo de Kestrelbush |
| wild | `mirror_shrine` | Vell's Shrine | Santuário de Vell |
| wild | `moon_circle` | Glenhaugh Circle | Círculo de Glenhaugh |
| wild | `sovereign_dais` | The Throne of Voledge | O Trono de Voledge |
| wild | `minecraft:monument` | The Deep of Bleakcombe | As Profundezas de Bleakcombe |
| wild | `minecraft:swamp_hut` | Mirewood Hut | Cabana de Mirewood |
| forge | `minecraft:bastion_remnant` | Bastion of Tarfell | Bastião de Tarfell |
| forge | `minecraft:fortress` | Fortress of Kilnworth | Fortaleza de Kilnworth |
| forge | `cinder_forge` | Forge of Leadhearth | Forja de Leadhearth |
| forge | `cinder_forge_city` | Bloomdrift City | Cidade de Bloomdrift |
| forge | `cinder_palace` | Tinheap Court | Corte de Tinheap |
| forge | `minecraft:bastion_remnant` | Clinkerfall Bastion | Bastião de Clinkerfall |
| forge | `minecraft:fortress` | Fortress of Steamcombe | Fortaleza de Steamcombe |
| forge | `cinder_forge` | Dross Foundry | Fundição de Dross |
| sea | `minecraft:buried_treasure` | The Silver Guillemot Hoard | O Tesouro de Silver Guillemot |
| sea | `minecraft:shipwreck` | The Last Berth of Verity Greybeard | O Último Ancoradouro de Verity Greybeard |
| sea | `minecraft:shipwreck_beached` | The Wreck of the Noble Pearl | O Naufrágio de Noble Pearl |
| sea | `minecraft:buried_treasure` | The Sweet Teal Hoard | O Tesouro de Sweet Teal |
| sea | `minecraft:shipwreck` | The Last Berth of Yvonne Saltpetre | O Último Ancoradouro de Yvonne Saltpetre |
| sea | `minecraft:shipwreck_beached` | The Wrenglint Wreck | O Naufrágio de Wrenglint |
| sea | `minecraft:buried_treasure` | The Hoard of Lorne Goldtooth | O Tesouro de Lorne Goldtooth |
| sea | `minecraft:shipwreck` | The Silver Eider Wreck | O Naufrágio de Silver Eider |

<!-- sample:end -->
