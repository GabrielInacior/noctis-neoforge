# Brazilian Portuguese glossary and style (pt_br)

Status: decisions of the native-quality pass of 21/12/2026 (branch `wt/polish-ptbr`). It completes [I18N_GLOSSARY.md](I18N_GLOSSARY.md) (voice, vanilla terms, proper names) and [GLOSSARY.md](GLOSSARY.md) (the eight-language table). Where they disagree, this page is the later decision. `python tools/ptbr_lint.py` (run by `tools/check.py`) enforces every row marked **lint**.

Implemented: the table below, the lint, the fixes in `pt_br.json` and in the generating tools. Inferred: that these are the forms a Brazilian player reads as natural (vanilla pt_br of 26.1 is the reference wherever it has a word). Not observed: anything on screen in a live client, and no native reader other than the author has read the 26 513 keys.

## 1. One name per concept

| Concept | pt_br | Not | Why |
|---|---|---|---|
| Overworld (the dimension) | Superfície | Mundo Superior | the Atlas tab, the quests and `docs/I18N_GLOSSARY.md` already said so; the guide mixed both (67 against 14). Lower case `superfície` still means the surface of the ground. **lint** |
| Nemesis | Nêmesis (masculine, plural invariable: `os Nêmesis`) | Nêmese, Nêmeses, Nemesis, nêmesis | one spelling in the HUD, the guide, the commands and the subtitles. **lint** |
| Moot (the werewolf gathering) | Assembleia (feminine) | Moot | the dialogues already said `Assembleia de Inverno`; the books kept the English word. **lint** |
| Pack | matilha (faction: Matilha) | alcateia | `docs/GLOSSARY.md` already fixed `Pack = Matilha`; 310 against 77. **lint** |
| Host (Draugr army) | a Hoste (feminine): `da Hoste Draugr` | do Hoste | `hoste` is feminine in Portuguese. **lint** |
| Gazetteer | Livro de Lugares | Registro de Lugares, Gazetteiro | the item the player holds is a book; `CLAUDE.md` calls it that. **lint** |
| Lantern block | Lampião (vanilla: `Lampião`, `Lampião das Almas`) | Lanterna de Prata, ... | 60 other blocks already said Lampião. `Lanterna Suspensa` (hanging lantern) and `Lanterna de Resguardo` (the Ward Lantern, a different object) stay. **lint** |
| Lingering potion | Poção Prolongada de X | Poção Persistente | vanilla. Splash is `Poção Arremessável`, tipped arrow `Flecha de X`. **lint** |
| Elder's, Beast, Moon, Wraith Draught | Beberagem do Ancião, da Fera, Lunar, do Espectro | Poção ... | a `Poção` is brewed in a stand; these four are drunk items. **lint** |
| Raw meat | Carne Crua (`Carne Crua de Fera`) | Carne Bruta | vanilla (`Bife Cru`). **lint** |
| Armor toughness | resistência da armadura | robustez | vanilla attribute. **lint** |
| Knockback resistance | resistência à repulsão | resistência a empurrão, a repulsão | vanilla attribute (`Repulsão` is the enchantment). **lint** |
| Sneaking speed, step height | velocidade furtiva, altura dos passos | velocidade agachado, altura de passo | vanilla attributes. **lint** |
| Moon Madness, Bane (effects) | Loucura Lunar, Ruína | Loucura da Lua, Perdição, `Envenenamento por Prata` | the effect names the game shows; `Veneno de Prata`. **lint** |
| Slime Ball, Ender Pearl | Bola de Slime, Pérola de Ender | Bola de Gosma, Pérola do Ender | vanilla. **lint** |
| Bastion Remnant, Ocean Monument, Trial Chambers | Bastião em Ruínas, Monumento do Oceano, Câmara do Desafio | Ruínas do Bastião, Monumento Oceânico, Câmaras de Provação | vanilla advancements and maps. A Noctis `Provação` is a Pact rite, so the vanilla chamber must not borrow the word. **lint** |
| The End (tab, dimension) | End | Fim | vanilla leaves `End` and `Nether` in English. |
| Drop (an item that falls from a creature) | espólio (creature), item obtido (ore), material (crafting) | drop, drops | not Portuguese; vanilla says `Saque` only for the Looting enchantment. **lint** |
| Mod loanwords that stay | vanilla, chunk, tick, zoom, redstone, Nether, End, blaze, Slime | | used by vanilla pt_br or by every Brazilian player. |

## 2. Names: capitalisation

- Material compounds keep a lower-case second element: `Aço-lunar`, `Pedra-solar`, `Ouro-geada`, `Ferro-espírito`, `Madeira-fantasma`, `Prata-espelho`, `Pedra-rosa`. Vanilla's own compounds keep vanilla's capitals: `Lápis-Lazúli`, `Pedra-Negra`. **lint**
- Noctis biomes are place names: Title Case with lower-case prepositions in the lang file and in the guide (`Pináculos de Obsidiana`, `Sal das Cinzas`, `Campos Fúnebres`). Vanilla biomes keep vanilla's sentence case. **lint**
- Tier suffixes of armour agree with the piece: `Capacete ... (Iniciado)`, `Peitoral ... (Exaltado)`, `Botas ... (Iniciadas)`, `Calças ... (Eternas)`, `Lâmina ... (Iniciada)`. `Ascendente` has one form.
- Bylines: `Por Capitão Roan Ashby`, but with an article `Pela Guardiã das Pedras`, `Pelo Sineiro`. The tools (`book_lore.by_line`, `limiar_cave_pieces.by_line`) contract the preposition. **lint**

## 3. Grammar the lint checks

- Contract `de/em/por + a/o` (`da`, `no`, `pelas`), and `a + a/o` (`à`, `ao`). `de a|o` stays only before the subject of a clause after `antes, depois, apesar, em vez, além, hora, tempo, motivo, razão, caso, ponto, fim` (`antes de a lua nascer`). A link text never starts with the article that the sentence needs outside it: write `na [[page|escada de equipamento]]`, not `em [[page|a escada de equipamento]]`.
- Gender of the mod's nouns: feminine `hoste, teia, tessera, runa, relíquia, arte, linhagem, matilha, lâmina, ordem, casa ...`; masculine `frasco, juramento, selo, Nêmesis, limiar, pacto, sangue, altar, lampião, braseiro, molde, lingote, conjunto, nível ...`. The lint reads the article right before the noun (`uma Frasco`, `o Hoste`). The full lists are `NOUN_F` and `NOUN_M` in `tools/ptbr_lint.py`.
- No European forms: `ecrã, ficheiro, equipa, rapariga, estás/tens/queres` (tu-forms), `estar a + infinitive`, `vosso`. `contigo` and `comboio` (convoy) are Brazilian too and are not flagged.
- No English function word (`the, and, with, your ...`) in a Portuguese sentence; backticked commands and `[[links]]` are not read.
- A double space or a space before a mark is an error only where the English value does not have it too (legends and the aligned HUD lines keep theirs).

## 4. Decisions without a lint

- `Elite %s` is `%s de Elite`: the phrase takes the creature's name as is and never needs an agreement.
- The word under the crosshair (`Inofensiva`, `Mais fraca`, `Igual`, `Mais forte`, `Muito mais forte`) reads as a comment on the criatura, so the first two are feminine. Kept; the other three have one form.
- `Nêmesis` as a common noun is masculine (`um Nêmesis`, `o Nêmesis que você rastreia`).
- `Pack = Matilha`, `Brood = Ninhada`, `Circle = Círculo`, `Coven = Sabá`, `Thrall = Servo`, `Ichor = Ícor`, `Threshold = Limiar`, `Blood Web = Teia de Sangue`: unchanged from `docs/GLOSSARY.md`.
- `Pact` is `Pacto` and the Might rank `Bloodbound` is `Ligado ao Sangue`; the enchantment of the same English name uses the same two words instead of `Pacto de Sangue`, which read as a second Pact.
- Art `Gore`: `Perfure com os chifres a criatura à sua frente` (`chifrar` is slang for being cheated on).
- Options screen: a row label fits 170 px, a heading 266 px, a choice button 88 px (`AtlasOptionsScreen`); widths use the default-font table of `tools/book_texts.py`. The four strings that overflowed were shortened: `Ponto de cor sob cada ponto`, `Ocultar ícone perto do modelo`, `Todos os pontos`, `À direita` / `À esquerda`. **lint**
