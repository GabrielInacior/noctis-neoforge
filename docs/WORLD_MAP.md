# World map of the Compact: what lives where (design, 19/12/2026)

Status: **design only**, written from the code and data of this branch (`wt/lore`, from `6ec4f0af`); nobody ran the game for this page. Companion to [LORE.md](LORE.md) (the story) and [PLAN_NEMESIS_CORE.md](PLAN_NEMESIS_CORE.md) (the build). Owner's rule: **Gehena is the vampires', the Limiar is the werewolves'**, so clans, missions and items can be told apart.

## 1. The decision in one table

| Realm | Whose home | What it is for | Gate | Bosses and Elders | Today |
|---|---|---|---|---|---|
| **Hall of Oaths** (`noctis:hall`) | no one's; the Compact's house | choose a bloodline; the Corona; the Verdict; the Vault | binding a pact sends you; Grimoire or `/noctis hall` returns | the Echoes of the 13; the Seraph's seat | exists, three halls |
| **Overworld** | **the hunters**, and the Mother Houses of all pacts (Vesper, Frostfang, Dawn) | the mortal day, the Masquerade, Act I, the first Elder of each pact, the hunters' whole arc | start | Trials 6 to 8; Maren, Hrodulf, Aldric, Bjarnulf at 18; the hunters' Elders | exists, crowded with clans |
| **Limiar** (`noctis:limiar`) | **the werewolves** | borderland of mirrors and moon; the Firsts' dais; the wolves' packs and Seats | Threshold Mirror, from the start | Sovereigns at 28 (shared); Oona, Dagan, Hesper | exists, empty of people; no clan content |
| **Gehena** (`noctis:gehena`) | **the vampires** | the Cradle; the three houses; the kings and their sleeping Elders; the Seraph | Crimson Gate at 55 | kings at 70; Rada, Naamah, Steinar; Seraph at 90 | exists; five houses live here, two are not vampires |
| **Nether** | no one's: the Exiles' | Vharn, the key's first half | portal; Rite of Cinders at 40 | Vharn | exists |
| **End** | no one's: the Exiles' | Nyx, the key's second half | portal; Rite of the Void at 50 | Nyx | exists |

The decision keeps every dimension and every boss. It moves meaning, not assets: what changes is who lives where, which missions are offered where, and which Elders sit in which world.

## 2. Audit: what exists, per pact and bloodline

**By pact.**

| Pact | Mother House (Overworld, Act I) | Chain | Trial | Hall | Gear and art | Nemesis hooks |
|---|---|---|---|---|---|---|
| Mortal (path 0) | none | none | none | cannot enter | none | can be recruited by no one; factions treat the player as a mortal |
| Vampire | House Vesper (`vesper_town`, `vesper_castle`, `vesper_city`) | `chv_*`: The Quiet Rule (Lucan, Prince Seraphine Black) | The Gorged One, lair `strigoi_crypt` | cruciform, four arms | Bloodstone ladder, 4 sets | House ranks Fledgling to Prince; 4 factions (Vesper, Thorns, Pale, Cinder) |
| Werewolf | Frostfang (`frostfang_lodge`, `winter_lodge`, `fang_hold`) | `chw_*`: The Law of the Hunt (Sigrun, Hrodulf, Ulfgar) | Fenrath, lair `bloodmaw_camp` | `StarHall`, five naves | Moonsteel ladder, 5 sets | Pack ranks Cub to Ancestor; 3 factions (Frostfang, Ashen, Bjornheim) |
| Hunter | Dawn Order (`dawn_bastion`, `hunter_village`, `dawn_chapel`) | `chh_*`: The Silver Rule (Edric, Helena, Tomas) | Witchfinder Kael, lair `witchfinder_pyre` | cruciform, four arms | Sunstone ladder, 4 sets | Order ranks Initiate to Grand Master; 2 factions (Dawn, Penitent) |

**By bloodline** (13). "Faction" is the Nemesis and Denizens faction whose patron is the bloodline (`OathStanding.PATRONS`).

| Bloodline | Pact | Elder | Faction (chart) | Where the Elder's lair stands today | Elder body | Hall scripts | Gap |
|---|---|---|---|---|---|---|---|
| Vesper | V | Maren | Vesper | Overworld: `vesper_manor` (dark forest, pale garden), lair kind 1 | `Dread` kind 1, level 18 | `oath_vesper_*` (3) | audience, pre, post scripts unreachable |
| Strigoi | V | Rada | Pale Dynasty | Overworld: `strigoi_crypt` (swamps), but its lair is the Gorged One's | none; King Vael in Gehena | `oath_strigoi_*` | no Seat; no body |
| Lilin | V | Naamah | Court of Thorns | Overworld: `lilin_spire` (birch, flower forest, swamp) | none; King Ilyra in Gehena | `oath_lilin_*` | no Seat; no body |
| Draugr | V | Steinar | Cinder Pact | Overworld: `draugr_barrow` (plains, taiga) | none; King Sareth in Gehena | `oath_draugr_*` | no Seat; no body |
| Frost | W | Hrodulf | Frostfang | Overworld: `frost_longhouse` (snowy taiga), lair kind 2 | `Dread` kind 2, level 18 | `oath_frost_*` | pre, post, audience unreachable |
| Moonhowl | W | Oona | none | Overworld: `moonhowl_circle` (plains) | none | `oath_moonhowl_*` | no faction, no chart, no body |
| Bloodmaw | W | Dagan | Ashen Pack | Overworld: `bloodmaw_camp` (badlands); lair is Fenrath's | none | `oath_bloodmaw_*` | no Seat; no body |
| Thornhide | W | Hesper | none | Overworld: `thornhide_grove` (old growth) | none | `oath_thornhide_*` | no faction, no chart, no body |
| Bjorn | W | Bjarnulf | Bjornheim Hold | Overworld: `bjornheim_mead_hall`, lair kind 9 | `Dread` kind 9, level 18 | `oath_bjorn_*` | post, pre, audience unreachable |
| Dawn | H | Aldric | Dawn Order | Overworld: `dawn_chapel` (plains, forest), lair kind 3 | `Dread` kind 3, level 18 | `oath_dawn_*` | pre, post, audience unreachable |
| Gunwarden | H | Dorcas | none | Overworld: `gunwarden_watchtower` | none | `oath_gunwarden_*` | no faction, chart or body |
| Arcanum | H | Quell | Penitent Order | Overworld: `arcanum_observatory` (meadow, cherry grove, hills) | none | `oath_arcanum_*` | no body; Penitent lives only in Gehena |
| Nightblade | H | Lamb | none | Overworld: `nightblade_hideout` | none | `oath_nightblade_*` | no faction, chart or body |

Totals: 13 Elders, 13 lair structures, 4 with a boss, 9 with a Nemesis faction, 4 without any clan (Moonhowl, Thornhide, Gunwarden, Nightblade), 39 Hall scripts all reachable.

**By realm: structure sets and bosses today** (from `data/noctis/worldgen/structure_set`).

| Realm | Sets and structures | Bosses |
|---|---|---|
| Overworld | `citadels` (blood_cathedral, vesper_city, hunter_village, fang_hold), `sanctuaries` (winter_lodge, scarlet_belfry, ember_bastion), `dominions` (vesper_town, frostfang_lodge, dawn_bastion, vesper_castle, bjornheim_steading), the 12 bloodline lairs, `giants_overworld` (7), `depths_overworld` (3), caravan, moot, hospice, witchfinder_pyre | Trials 3, Elders 4 |
| Limiar | `limiar_dais` (sovereign_dais), `limiar_sanctuaries` (vigil_chapel, moon_circle), `limiar_sites` (ferry_landing, mirror_shrine, wraith_ruin); spirits only | Sovereigns 3 (summoned on a Pact Altar) |
| Gehena | `gehena_cities` (thorn_capital, pale_necropolis, cinder_forge_city, **ashen_warcamp**, **penitent_fortress**), `dynasties` (thorn_court, ivory_keep, cinder_palace), `giants_gehena` (3), **`ashen_warren`**, **`penitent_monastery`**, `seraph_gate`, `sunken_cathedral`, caravan; 15 biomes, 10 ruled by vampire houses and 5 by the Ashen Pack and the Penitent Order (`Gehena.BIOMES`) | Kings 3, Seraph |
| Nether | `vharn_citadel`, `vesper_blood_shrine`, `hunters_last_stand`, `giants_nether` (4) | Vharn |
| End | `nyx_sanctum`, `void_observatory`, `giants_end` (3) | Nyx |
| Hall | three halls (`Hall.build`), `StarHall` for wolves | Echoes (no body) |

How the player gets around today: bind a pact (relic) to the Hall; Threshold Mirror (glass, ender pearl, amethyst shard) to the Limiar from the Overworld; Pilgrim Key attuned by Vharn's Cinder Heart and Nyx's Void Eye, then a Crimson Gate of Profane Obsidian at Blood Level 55, to Gehena (`Gate.java`, `Gehena.route`); `/noctis return` anywhere.

## 3. Where each pact's content lives (target)

| Pact | Mother House | Homeland | Last stand | What the pact's player does there |
|---|---|---|---|---|
| **Vampire** | Overworld, House Vesper: Act I, the Masquerade, Maren | **Gehena** (Thorns, Pale, Cinder), reached by the Gate | the Hall; Rada, Naamah, Steinar behind their kings | feed in the Court's hierarchy; face the Princes; win the sleeping Elders; the Cradle is theirs |
| **Werewolf** | Overworld, Frostfang: Act I, the moot, Hrodulf and Bjarnulf | **Limiar** (Moonhowl, Ashen, Thornhide packs), reached by the Mirror | the Hall; Oona, Dagan, Hesper | hunt and run in packs through the borderland; the Firsts' dais is their sacred ground |
| **Hunter** | Overworld, Dawn Order: Act I, the Silver Rule, Aldric | **the Overworld day side** | the Hall; Dorcas, Quell, Lamb | crusade into the other two pacts' homelands; hold the frontier |

**Why the Limiar for wolves.** It is already a mirror of the Overworld under a permanent dusk, with moon, standing stones, silverwood, heath, moors, cliffs and shallows; the docs already say almost nobody lives there. Wolves are born of the moon on a mirror: they fit as the natives who keep the borderland, and the Firsts' dais stays there because the wolves keep it. The Limiar remains neutral at its sacred sites (chapel, circle, dais, ferry); packs hold the country around them.

**Why Gehena for vampires.** Ten of its fifteen biomes already belong to vampire houses, its blood sky and its blocks are the vampire aesthetic, the kings already exist as Princes, and Masquerade is the game's inspiration, with the Overworld as the quiet side of it.

**Hunters, honestly.** They have no cursed land and should not get a fourth dimension in this stage. Their country is the Overworld day side: the Dawn Order bastions and villages, Gunwarden watchtowers, Arcanum observatories, Nightblade hideouts, and the Overworld's giants (witchfinder_spire, gallows_fort, black_cathedral, crimson_castle). Their late game is **crusade**: Gehena incursions (the hunter bonus already exists in `Gehena.route`), the Nether's `hunters_last_stand`, and the Limiar's wolves. Risk: hunters will feel the thinnest of the three. Mitigation: give the Overworld a hunter frontier tier (Seats of Dorcas, Quell and Lamb in the roughest Overworld biomes) and make the crusade quests of the Order pay in a unique currency. A hunters' fourth realm is the owner's call and is not recommended now (open question 3).

**What Overworld, Nether and End are for.** Overworld: the Masquerade, Mother Houses, Act I, first Elders, hunters. Nether and End: the Exiles' realms, one boss and one structure family each, the road to the Gate. Neither is anyone's homeland; they are the cost of the key.

## 4. Access by pact

| Step | Vampire | Werewolf | Hunter |
|---|---|---|---|
| Bind and Hall | relic, Hall | relic, Hall | relic, Hall |
| Limiar | Mirror, mid game, for the dais at 28 | Mirror from the start (their homeland), with more to do each ring | Mirror, for the dais at 28 |
| Gehena | Gate at 55, an arrival scene as a homecoming | Gate at 55, as an expedition (a war party of the Pack lives there) | Gate at 55, as a crusade (the existing incursion) |
| Hall return | return stone, Grimoire | same | same |

Optional later, for flavour only: werewolves may enter the Limiar by a standing circle at the full moon (no new asset), and vampires may open a short Gate in a Vesper cathedral once they hold a Gehena house's Tessera.

## 5. Re-homing plan (minimal churn)

Principle: **add, do not move.** Nothing is deleted from Gehena. Tag edits and census updates move meaning. New assets are limited to Seat markers, a few Limiar and Overworld structure tags, and the clan data for four lodges.

| # | What | Today | Target | Action (files) | Cost |
|---|---|---|---|---|---|
| 1 | Ashen Pack | **DONE 19/12 (branch wt/realms, `tools/realms.py`)**. Was: Gehena only: 3 biomes (charnel_fields, glacier_of_sorrow, frozen_catacombs), `ashen_warcamp`, `ashen_warren`; natives are wolf bodies | **Limiar home**, plus a Gehena war host | add Limiar biomes to `tags/worldgen/biome/has_structure/ashen_warcamp.json` and `ashen_warren.json`; add a Limiar spacing set with exclusions in `tools/spacing.py` and `Spread.java` terms; update `tools/limiar_world.py` and `tools/limiar_census.py` allowlist and the `LimiarGenTest`; Gehena keeps its copies, now described as a war host | tags and census; no NBT change |
| 2 | Penitent Order | **DONE 19/12 (monastery to badlands, desert, savanna; fortress left out of the sets)**. Was: Gehena only: `penitent_fortress`, `penitent_monastery`, salt_of_ashes, penitent_dunes | **Overworld home** (badlands, desert, savanna), plus a Gehena war host | add Overworld biomes to `has_structure/penitent_monastery.json`; the fortress stays Gehena-only (a war host); check `tools/spacing.py` exclusions | tag edit |
| 3 | Wolf Seats | **Holds moved to the Limiar 19/12 (circle, grove, warren); Seat markers still to do**. Was: all in the Overworld | Hrodulf and Bjarnulf stay (Mother House); Oona, Dagan, Hesper in the **Limiar** | add Limiar biomes to `has_structure/moonhowl_circle.json`, `thornhide_grove.json`; Dagan sits in `ashen_warren` (row 1); census update as in row 1 | tags |
| 4 | Vampire Seats | Overworld lairs of Rada, Naamah, Steinar | the three Gehena courts (`pale_necropolis`, `thorn_court`, `cinder_palace`) behind their kings | new Seat markers `noctis_seat_<line>` placed by `tools/dungeons.py` or `tools/towns.py` boss arena code (the king's arena exists); the Overworld structures stay as the Elder's old lodges | one marker each |
| 5 | Hunter Seats | Overworld lairs of Dorcas, Quell, Lamb | same structures, Seat markers | marker only | marker |
| 6 | Lodges (4 clanless Elders) | no faction, chart or Nemesis | four **lodges**: Nemesis-only factions with a chart of 9 seats and no settlements | `NemesisData.F` from 9 to 13, `Nemesis.SEATS` per lodge, `NemesisTraits` blocs, `Denizens.FACTIONS` unchanged (no residents) | new engine work, Phase 5 and 6 |
| 7 | Missions by home | quests offered by any faction anywhere | a faction offers its main quests only in its home realm; elsewhere only war parties, emissaries and raids | add `Faction.home` (Overworld, Limiar, Gehena) in `Denizens.java`, filter in `QuestTemplates` and `DialogueQuests` | small |
| 8 | Items | Gehenite ingot and gems are the Exalted material for every pact | keep shared in Stage 2; later give wolves a Limiar alternative (mirror silver, spirit quartz) and hunters an Overworld one | `tools/ores.py`, `recipe/smithing`, `docs/PROGRESSION.md` | later |
| 9 | Texts | `docs/LIMIAR.md` says the Limiar never holds a clan; `Gehena` comments say five houses | update | doc edits | doc only |

**What must be built.** Seat markers and the Seat logic; the Elder bodies of Dagan and Quell (Dread kinds 10 and 11, like Bjarnulf's kind 9) and Seat scenes for the three regent-held Elders; four lodge clans; Limiar wolf holds (tags, not new NBT first); a per-faction home realm; the Corona sockets and the Vault.

**What is moved in meaning.** Ashen and Penitent: war hosts in Gehena, homes elsewhere. The kings: Princes. The Sovereigns: the Firsts, neutral Wardens on werewolf ground.

**What is retired.** Nothing from the assets. Retired as rules: the "Limiar has no clan content" rule; the single shared home of all five houses in Gehena; the +60 standing for killing an Elder.

## 6. Elder gates per pact (proposal)

The level gates of the Elders should span the same arc for every pact so that no pact finishes its Tesserae early. The existing gates are kept; new Seats slot between them.

| Pact | Seats in order | Proposed gates |
|---|---|---|
| Vampire | Maren (Overworld), then the Exiles and Gehena | 18; Rada 55 (Gehena opens); Naamah 62; Steinar 70 (the Prince fights are the existing level 70 kings; their order is free) |
| Werewolf | Hrodulf and Bjarnulf (Overworld), then the Limiar rings | 18 and 18; Oona 32 (Pale Heath, nearest the Mirror); Dagan 45 (Wraith Moors); Hesper 60 (Silverwood heart) |
| Hunter | Aldric (Overworld), then the frontier | 18; Dorcas 35; Quell 50; Lamb 65 |

All pacts then play the Verdict at about 75 to 90 and open the Vault. These numbers are for a first pass and go through `tools/pacing_sim.py` before they are written into code.

## 7. Open points in this map

- The structures that serve as Seats were generated for other uses (trials and boss arenas for four of them); the Seat's Court needs an arena where several bodies can stand. Check `tools/arena_finish.py` and `check_dungeons.py` after the markers are added.
- The Limiar docs promise "sparse"; wolf holds must respect that (spacing, `Spread` exclusions), or the old megacity crowding returns (see [LIMIAR.md](LIMIAR.md), "How the megacities got in").
- The Limiar's beauty pass is a separate task and is not part of this plan.
