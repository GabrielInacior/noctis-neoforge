# Noctis translation glossary

Source of truth is English (`en_us.json`, extracted from the Java sources by `tools/i18n.py`). Every other lang file
follows the decisions below. Check a language with `python tools/i18n_check.py --lang pt_br` (see [TOOLS](TOOLS.md)).
When you add a term, add it here first, then translate. Brazilian Portuguese is the reference language.
The Brazilian Portuguese decisions of 21/12/2026 (one name per concept, genders, contractions, what `tools/ptbr_lint.py` enforces) are in [PTBR_GLOSSARY.md](PTBR_GLOSSARY.md).

## Brazilian Portuguese (pt_br): voice and rules

- Brazilian Portuguese only (`você`, `tela`, `arquivo`, `time`, `gerenciar`, `baú`), never European forms (`ecrã`, `ficheiro`, `equipa`, `tu`).
- Voice: gothic, Victorian, literary but clear. Short sentences. Imperatives address the player with `você` forms
  (`Alcance`, `Use`, `Segure`), like vanilla pt_br. No machine-literal calques; rephrase when English idiom does not travel.
- Vanilla pt_br terminology wins over invention (taken from the 26.1 `pt_br.json`): `Escadas de ...`, `Laje de ...`, `Muro de ...`,
  `Portão de ...`, `Placa de Pressão de ...`, `Alçapão de ...`, `Botão de ...`, `Tábuas de ...`, `Tronco de ...`, `Folhas de ...`, `Minério de ...`,
  `Bloco de ...`, `Lingote de ...`, `Pepita de ...`, `Peitoral`, `Calças`, `Capacete`, `Botas`, `Ovo Gerador de ...`, `Molde de Ferraria`,
  `Frasco de Vidro` (vanilla glass bottle), `Bancada de Trabalho`, `Fornalha`, `Bigorna`, `Baú`, `Barril`, `Corrente`, `Lampião`, `Tocha`, `Vela`,
  `Estante`, `Atril`, `Caldeirão`, `Sino`, `Fogueira`, `Vidraça` (pane), `Tapete`, `Estandarte`, `Placa`, `Cerca`, `Escada` (ladder), `Arenito`,
  `Ardosiabissal` (deepslate; spelled as in vanilla), `Pedra-Negra` (blackstone), `Obsidiana`, `Basalto`, `Barro` (mud), `Musgo`, `Gelo`, `Neve`.
  Dimensions: `Superfície` (Overworld, as vanilla), `Nether`, `O End`. Mobs: `Esqueleto`, `Zumbi`, `Aldeão`, `Lobo`, `Morcego`, `Saqueador`, `Devastador` (ravager), `Golem`.
- Capitalisation: names (blocks, items, entities, arts, bloodlines, titles, tabs) use Title Case with lowercase `de da do dos das e com em a o`.
  Descriptions, tooltips and subtitles use sentence case. Effect names follow vanilla (Title Case); vanilla biomes keep vanilla's sentence case, while Noctis biomes are place names in Title Case (21/12/2026, [PTBR_GLOSSARY](PTBR_GLOSSARY.md)).
- Gender and agreement are always checked: `Escadas de Tijolos Strigoi`, `Laje de Tijolos Strigoi`, `Lustre Grandioso de Vesper`.
- Proper names that are the mod's identity stay untranslated (below). The generic words around them are translated:
  `Strigoi Brick Stairs` becomes `Escadas de Tijolos Strigoi`; `Oath of the Arcanum` becomes `Juramento do Arcanum`.
- Format is preserved exactly: `%s %d %1$s`, `%%`, `§x` codes, `\n`, `•`, `·`, `—`, `✦`, `◇`, leading and trailing spaces and the order of the arguments.
  Positional specifiers (`%1$s`) are used only where the English value already has them.
- Length: tabs, buttons and labels stay within about 1.3x the English length (the UI is narrow); prefer the short word (`Nível`, not `Nível de Experiência`).
- The English source contains typographic apostrophes and bullets; the Portuguese text uses a plain bullet `•` where English has one.

## Proper names kept in every language

Noctis, Gehena, Vesper, Strigoi, Lilin, Draugr, Frostfang, Moonhowl, Bloodmaw, Thornhide, Gunwarden, Arcanum, Nightblade, Bjornheim,
and the names of people, bosses and houses: Vharn, Nyx, Maren, Kael, Aldric, Bjarnulf, Hrodulf, Fenrath, Lysenne, Morrow and the other Sovereigns.
Also kept untranslated in every language (project policy, see [GLOSSARY.md](GLOSSARY.md)): the names of Sovereigns, Gehena kings, clan guards and thralls (game logic matches their custom names),
coined weapon names (Glyphblade, Gorecleaver, Solstice, Barrowbrand, Rimebrand, Warden Sabre, Hexblood Athame, Nightkiss, Gravehook, Briarheart, Skullsplitter Greataxe), the Codex book names
(Codex Sanguinis, Aurorae, Lupinus) and the Latin rune and school names (Vitae, Umbra, Sanguis, Lupus, Sol, Magus). Tiered copies are written `Glyphblade (Iniciado)`.
Weapons with ordinary-word names (`Thrall's Axe`, `Hearthguard Roundshield`) are translated.
Where this file and [GLOSSARY.md](GLOSSARY.md) differ, GLOSSARY.md decides, except for `Spawn Egg`: Minecraft 26.1 pt_br really says `Ovo Gerador de X`.

## Bloodlines and factions

| English | Portuguese (pt_br) | Note |
|---|---|---|
| House Vesper / Vesper | Casa Vesper / Vesper | Victorian aristocrats |
| Strigoi Brood | Ninhada Strigoi | |
| Lilin Coven | Sabá Lilin | `Sabá` as fixed in [GLOSSARY.md](GLOSSARY.md) |
| Draugr Host | Hoste Draugr | archaic `hoste` = army |
| Frostfang | Frostfang | |
| Moonhowl Pack | Matilha Moonhowl | |
| Bloodmaw Ravagers | Devastadores Bloodmaw | `Ravager` is `Devastador` in vanilla |
| Thornhide Circle | Círculo Thornhide | |
| Gunwardens | Gunwardens | |
| Nightblades | Nightblades | |
| Arcanum | Arcanum | |
| Dawn Order | Ordem da Aurora | `Dawn` is translated: `Aurora` |
| Dawnwarden / Dawnwatch | Guardião da Aurora / Vigília da Aurora | |
| Bjornheim Hold | Fortaleza de Bjornheim | in long block names `Bjornheim` alone is accepted |
| Bloodline | Linhagem | |
| Oath / Oath of X | Juramento / Juramento de X | |
| Hall of Oaths | Salão dos Juramentos | |
| Sovereign | Soberano | |
| Elder | Ancião | |
| Pact / Pact Menu / Pact Altar | Pacto / Menu do Pacto / Altar do Pacto | |
| Order, House, Court, Dynasty | Ordem, Casa, Corte, Dinastia | |
| Pack, Brood, Host, Circle, Coven | Matilha, Ninhada, Hoste, Círculo, Sabá | |
| Court of Thorns | Corte dos Espinhos | biome/area |

## Systems and resources

| English | Portuguese (pt_br) | Note |
|---|---|---|
| Blood Web | Teia de Sangue | |
| Blood Level | Nível de Sangue | |
| Blood / Blood XP | Sangue / XP de Sangue | resource / renown |
| Blood Vial | Frasco de Sangue | `Glass Bottle` is `Frasco de Vidro` |
| Ichor | Ícor | |
| Focus | Foco | mana-like resource |
| Fury | Fúria | werewolf resource |
| Toxicity | Toxicidade | alchemy |
| Exposure | Exposição | Masquerade |
| Mastery | Maestria | |
| Grimoire | Grimório | |
| Codex | Códice | |
| Atlas (Noctis Atlas) | Atlas (Atlas de Noctis) | |
| Art / Arts / Art Library | Arte / Artes / Biblioteca de Artes | the 24 active abilities |
| Quick Arts | Artes Rápidas | |
| Form / Form slot | Forma / Compartimento de forma | |
| Rite | Rito | |
| Trial | Provação | |
| Haven | Refúgio | |
| Veil / The Veil | Véu / O Véu | |
| Masquerade | Máscara / Mascarada | the art keeps `Mascarada` (the ball), the concept `A Máscara` |
| Ward | Resguardo | |
| Seal / Sigil / Signet | Selo / Sigilo / Sinete | |
| Rune / Runeforge | Runa / Forja de Runas | |
| Threshold | Limiar | dimension `O Limiar` |
| Hollow Mist | Névoa Oca | |
| Crimson Gate | Portal Carmesim | `Portal` for gate, as in `Portal do Nether` |
| Pilgrim Key | Chave do Peregrino | |
| Hellfire | Fogo Infernal | |
| Gehenite | Gehenita | |
| Moonsteel / Sunstone / Bloodstone | Aço-lunar / Pedra-solar / Pedra de Sangue | as in GLOSSARY.md |
| Silver | Prata | |
| Overworld / Nether / The End | Superfície / Nether / O End | vanilla |
| Spawn Egg | Ovo Gerador de X | vanilla |
| Smithing Template | Molde de Ferraria | vanilla |
| Upgrade Template | Molde de Melhoria | |
| Tier names Initiate / Adept / Ascendant / Exalted / Eternal | Iniciado / Adepto / Ascendente / Exaltado / Eterno | armour pattern `Botas Vesper (Exaltado)`, like es_es `Botas ... (Exaltado)` |
| Fledgling / Awakened / Ascended | Neófito / Desperto / Ascendido | vampire stages |
| Apprentice / Adept / Expert / Master / Paragon | Aprendiz / Adepto / Especialista / Mestre / Paragão | mastery ranks |

## Shapes of blocks (pt_br)

| English | Portuguese | | English | Portuguese |
|---|---|---|---|---|
| Bricks / Brick | Tijolos | | Stairs | Escadas |
| Slab | Laje | | Wall | Muro |
| Block (of X) | Bloco (de X) | | Ore | Minério |
| Pane | Vidraça | | Stained Glass | Vitral |
| Stained Glass Pane | Vidraça de Vitral | | Roof Block | Bloco de Telhado |
| Shingle | Telha de Madeira | | Tile (roof) | Telha |
| Ridge Cap / End / Half | Cumeeira / Ponta de Cumeeira / Meia Cumeeira | | Eave | Beiral |
| Eave Bracket | Mão-francesa de Beiral | | Gutter | Calha |
| Finial | Remate | | Pinnacle | Pináculo |
| Weathervane | Cata-vento | | Roof Cross | Cruz de Telhado |
| Crest | Brasão | | Corbel | Mísula |
| Capital / Plinth / Pillar / Column | Capitel / Plinto / Pilar / Coluna | | Sconce | Arandela |
| Brazier | Braseiro | | Chandelier | Lustre |
| Hanging Lantern | Lanterna Suspensa | | Votive Candles | Velas Votivas |
| Rug / Runner / Carpet | Tapete / Passadeira / Carpete | | Drapery | Cortinado |
| Awning / Valance | Toldo | | Folding Screen | Biombo |
| Pew | Banco de Igreja | | Settle | Banco de Encosto |
| Hutch | Aparador | | Trunk / Sea Chest | Arca / Arca Marinha |
| Mosaic / Inlay | Mosaico | | Altar | Altar |
| Banner | Estandarte | | Fence Gate | Portão |
| Planks / Log / Stripped Log | Tábuas / Tronco / Tronco Descascado | | Leaves | Folhas |
| Slate | Ardósia | | Moonslate / Rimeslate / Cinderslate | Ardósia Lunar / da Geada / de Cinzas |
| Greataxe | Grande Machado | | Greatsword | Montante |
| Scythe / Sickle | Gadanha / Foice | | Flintlock | Pistola de Pederneira |
| Staff / Tome | Cajado / Tomo | | Cleaver | Cutelo |

Compound structure blocks follow `<Shape> <of material> <faction>`, for example `Bjornheim Hold Rune-carved Shingle Roof Stairs` becomes
`Escadas de Telhado de Telhas Rúnicas de Bjornheim`. Left/Middle/Right pews: `Esquerda / Centro / Direita`.

## Decisions recorded during the pt_br pass (16/12/2026)

| English | Portuguese | Note |
|---|---|---|
| Ichor | Ícor | the correct accent; [GLOSSARY.md](GLOSSARY.md) lists `Icor`, this pass uses `Ícor` everywhere in pt_br |
| Cinder / Ember / Ash | Cinzas / Brasa (Ardente) / Cinza | `Cinder Heart` = `Coração de Cinzas`, `Cinder Pact` = `Pacto de Cinzas`, `Rite of Cinders` = `Rito das Cinzas`; `Ember Heart` = `Coração de Brasa`, `Ember Toad` = `Sapo Ardente`. es_es renders Cinder as `brasa`, pt_br keeps the two words apart |
| HP | HP | not `PV`; vanilla's `Vida` is used for the attribute name only |
| Glass Bottle | Frasco de Vidro | vanilla 26.1; `Blood Vial` = `Frasco de Sangue` |
| Spawn Egg | Ovo Gerador de X | vanilla 26.1 (GLOSSARY.md still says `Ovo de Geração`). Boss eggs keep the English name: `Ovo Gerador de Vharn` |
| Thrall | Servo | |
| Coven | Sabá | `Sabá Lilin`, `Círculo do Sabá` |
| Bjornheim Hold | Fortaleza de Bjornheim | block names drop `Hold`: `Pilar Canelado de Bjornheim` |
| Armour pieces | `Botas Nightblade (Iniciado)`, `Capacete Moonhowl`, `Botas da Aurora (Exaltado)` | same pattern as es_es; base tier has no suffix |
| Oath scrolls | `Juramento de Arcanum`, `Juramento da Ordem da Aurora` | |
| Ward / Aegis | Resguardo / Égide | |
| Direwolf / Nightwing / Warden Plate | Lobo Atroz / Asa Noturna / Armadura do Guardião | |
| Skills in sound subtitles | same text as the art name | `subtitles.noctis.skill.*` are copied from `noctis.art.*.name` |
| Woods | Tronco de Luto, de Osso, de Cinzas, de Geada ... | Mournwood = Luto, Bonewood = Osso, Cinderwood = Cinzas, Rimewood = Geada |
| Roof materials | Telhas Vidradas, Telhas Rúnicas, Estanho Rebitado, Placas Enferrujadas, Telhas de Azinhavre | Glazed Tile, Rune-carved Shingle, Riveted Tin, Rusted Plate, Verdigris Tile |
| Housecarl / Skald / Jarl | Huscarl / Escaldo / Jarl | |

Known source problem, not fixed here: 16 values of `en_us.json` (the `dawn_*`/`frost_*`/`vesper_*` pews and glass panes, `dawn_settle`, `frost_wares`, `vesper_desk`; all `block.noctis.*`) contain mojibake (`Ã¢â‚¬Â¢` for `•`, `Ã¢â‚¬â„¢` for `’`) and the same literal `%%%%` in `noctis.t.costs_50_energy_and`. The pt_br and other
translations use the intended characters; `tools/i18n_check.py` repairs the English before comparing.

## Other languages

The seven other languages keep the terms already established in their files; the table shows the Blood Web / Hall of Oaths / Oath / Bloodline / Ichor / Ward renderings in use.

| English | es_es | fr_fr | de_de | it_it | ru_ru | zh_cn | ja_jp |
|---|---|---|---|---|---|---|---|
| Blood Web | Red de Sangre | Toile de sang | Blutnetz | Rete di Sangue | Кровавая паутина | 血网 | 血の網 |
| Hall of Oaths | Salón de los Juramentos | Salle des serments | Halle der Eide | Sala dei Giuramenti | Зал клятв | 誓约大厅 | 誓いの間 |
| Oath | Juramento | Serment | Eid | Giuramento | Клятва | 誓约 | 誓い |
| Bloodline | Linaje | Lignée | Blutlinie | Stirpe | Родословная | 血脉 | 血統 |
| Ichor | Icor | Ichor | Ichor | Icore | Ихор | 灵血 | イコル |
| Blood Level | nivel de sangre | niveau de sang | Blutstufe | Livello di Sangue | уровень крови | 血之等级 | 血のレベル |
| Pilgrim Key | Llave del peregrino | Clé du pèlerin | Pilgerschlüssel | Chiave del pellegrino | Ключ пилигрима | 朝圣者钥匙 | 巡礼者の鍵 |
| Crimson Gate | Puerta carmesí | Porte cramoisie | Karmesintor | Cancello cremisi | Багровые врата | 绯红之门 | 深紅の門 |
| Hollow Mist | Niebla Hueca | Brume Creuse | Hohler Nebel | Nebbia Cava | Полый туман | 空洞迷雾 | うつろな霧 |
| Spawn Egg | Huevo generador de X | Œuf d'apparition de X | X-Spawn-Ei | Uovo generatore di X | Яйцо призыва: X | X刷怪蛋 | Xのスポーンエッグ |
| Bjornheim Hold | Bastión Bjornheim | Bastion de Bjornheim | Bjornheim-Feste | Roccaforte di Bjornheim | Оплот Bjornheim | Bjornheim 堡垒 | Bjornheim の砦 |
