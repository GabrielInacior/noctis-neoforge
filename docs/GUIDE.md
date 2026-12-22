# The Noctis Guide (in-game encyclopedia)

Status: implemented and checked by tools (`tools/guide_check.py`, `GuideTest`); the screen itself has been compiled but not yet seen in game. See [TESTING](TESTING.md) for the hand checks. Owner request (16/12/2026): a very complete, translated, illustrated guide book, full screen, in the spirit of Patchouli, the Thaumonomicon and the Vampire Book.

## What the player gets

- A full-screen screen opened only from a book item: the Noctis Atlas (`grimorio`; lost ones are crafted again from a book and black dye) or any Codex (`codex_vesper`, `codex_frost`, `codex_dawn`). No key, menu tab or button opens it, and it has no navigation to other menus. The three Codex books open on the start page of their pact; the Atlas resumes where you left off.
- A tree of 20 chapters on the left (240 pages, including the Lore chapter), a breadcrumb, previous and next arrows, back and forward history, a search box over every page (title and text, in the language in use), up to 8 bookmarks and the 6 pages read last. Bookmarks and history live on the client in `config/noctis-guide.json`.
- Pages with prose, lists, tables, pictures, real crafting recipes, rotating item and creature showcases, a progress checklist that follows the player's advancements, spoiler gating and links.
- The navigation bar of the other menus (Pact Menu K, Blood Web J, Art Library L) has a fourth tab for the Guide.

## Architecture

```
tools/guide_src/*.txt  --tools/guide_build.py-->  assets/noctis/guide/index.json
(English + Portuguese)                            assets/noctis/guide/pages/<id>.json
tools/guide_src/gen_text.py                       assets/noctis/guide/recipes.json
                                                  assets/noctis/lang/*.json (noctis.guide.*)
                                                  docs/GUIDE_SHOTS.md
```

| Piece | Where | What it does |
|---|---|---|
| `Guide` | common code, no client imports | Reads `index.json`, pages and `recipes.json` from the class path (so the GameTest and the dedicated server see what the client sees), lang keys, inline markup, milestones and the `Guide.Sync` packet |
| `GuideBlocks` | client | One `Elem` per block type: lays the block out for a width, draws it, answers hover and click. Also builds the search text |
| `GuideScreen` | client | Frame, tree, search, history, bookmarks, scrolling, lock screen, the page cache |
| `GuideState` | client | Bookmarks, recently read, last page (`config/noctis-guide.json`) |
| `UiKit` | client | Shared helpers: `panel`, `scrollbar`, `button`, `keycap`, `searchBox`, `table`, and the navigation bar. Written so the other menus can use them in the later full-screen pass |
| `Ledger`, `NoctisClient`, `Noctis`, `Codex` | | Register `Guide.Sync`, `/noctis guide` (progress only), and make the Atlas and Codex books open the screen |

`CodexScreen` and the chapters of `Codex.java` are the old guide: they are kept only as a source of facts and are no longer opened.

### Data layout

`index.json`: `start` (page opened by book 0 to 3: Atlas, Vesper, Frostfang, Dawn), `categories` (`id`, `icon`, `title`, `summary`, `pages` of `{id, icon, title, summary, unlock, see}`) and `milestones`.

A page is `{"blocks": [{"t": "...", ...}]}`. The block types:

| `t` | Fields | Rendering |
|---|---|---|
| `h`, `h3`, `p` | `text` | Headings and prose with inline markup |
| `ul` | `items` | Bullet list |
| `kv` | `rows` [[key, value]] | Two-column fact list |
| `table` | `head`, `rows` | Table with a header |
| `callout` | `kind` (tip, warn, lore), `text` | Boxed note |
| `img` | `src`, `w`, `h`, `cap` | Picture from `textures/gui/guide/`; a framed placeholder card when the file is missing |
| `recipe` | `result` (item id), `id` (recipe file), `max` | The real recipe(s): crafting grid (shaped or shapeless), smithing, furnace, blast furnace, stonecutter, with item slots and tooltips; up to `max` (default 2) recipes of the result are stacked one below the other |
| `item`, `items` | `id` / `ids` | A large bobbing icon with its name and tooltip for `item`, a row of icons for `items` |
| `entity` | `id` or `boss` | A rotating live model of a creature or boss |
| `fiend`, `boss` | `id` / `boss` | Creature or boss sheet from the code: health, damage, habitat, trick, drops, phases, signature attack |
| `bloodline` | `line` | Motto, passive, set bonus, signature art and gear of a bloodline |
| `arts` | `pact`, `line` | Every art of a pact (`common`) or a bloodline with cost, cooldown and effect |
| `rites`, `alchemy` | `filter`, `station` | Rites and alchemy recipes straight from `Rites.ALL` and `Alchemy` |
| `web` | `what` (spokes, talents, powers), `pact` | Web spokes, core talents and powers from `Web` and `Powers` |
| `check` | `steps` [{id}] | Checklist of milestones; the first undone step is highlighted |
| `link`, `index` | `page` / `cat` | Jump button, list of the pages of a chapter |
| `sep` | | Divider |

Inline markup in text: `**bold**`, `` `key` `` (a keycap) and `[[page|label]]` (a link).

### Text and translation

Every text has the key `noctis.guide.<page>.<block index>` plus a sub path: `.cap`, `.<n>` for list items and steps, `.h<c>` for table heads, `.<r>.<c>` for cells. Titles are `noctis.guide.<page>.title` and `.summary`, chapters `noctis.guide.cat.<id>.title`, milestones `noctis.guide.ms.<id>` and `.hint`. A text that starts with `=` is a literal that is never translated (names, numbers). The English text is also inline in the page JSON as the fallback.

- English and pt_BR are written together in `tools/guide_src` and both land in the lang files by `guide_build.py`. pt_BR must have every key (0 errors in `tools/i18n_check.py`).
- The other seven languages carry the interface strings (about 60 `noctis.t.*` strings of the screen, three key names), the chapter titles and the page titles (`tools/guide_src/titles_other.py`, 138 hand-written titles; generated pages take theirs from the creature and bloodline names); the body text falls back to English. `tools/i18n_check.py` therefore does not report missing `noctis.guide.*` keys outside pt_BR (the only exemption of rule a).
- The Java side uses `T.tr` and `TC.s`, extracted by `tools/i18n.py`. The translations of those strings in all eight languages are the table in `tools/guide_ui_i18n.py` (it owns those keys and overwrites them).

### Performance

- Pages are parsed on first use and cached (`Guide.page`). No JSON is read while drawing.
- The layout of a page is cached by page id, width and language (`GuideScreen.Laid`); only the elements that cross the visible area are drawn. Entities are created when their block first becomes visible.
- The search text of the whole book is built once per language, read ahead at about a millisecond per frame while the book is open (a search typed before it is done reads the rest at once): it was 13 ms and 14 MB in the frame of the first key. The order of the pages, the titles per language and the compiled mark-stripping patterns are cached (docs/PERFORMANCE.md, "Client"). Laying out a page the first time takes 2.6 ms (up to 11); the laid-out page is dropped when another opens.

### Spoiler gating

A header can carry `unlock: N` (Blood Level). Below that level the page shows only its title and the line "This page unlocks at Blood Level N". The level comes from `Guide.Sync` (server to client, sent when the screen opens and on `/noctis guide`). Bosses and the deep Gehena creatures use it (`vharn` 40, `nyx` 50, `seraph` 90, Gehena bestiary 40).

### Milestones

`Guide.MILESTONES` (27 ids) lists what the checklist can show; the index is the bit in `Sync.mask`. They are answered in `Guide.reached`, from the player's data (pact, oath, trials, Web, gate stage, sovereign bits) or from advancements (`codex`, `rite`, `form`, `signature`, `elder`, `gehena`, `seraph`, `feed`, `coffin`, `rune`, `alchemy`, `contract`, `bounty`, `thrall`, `anvil`, `amulet`, `keystone`). To add one: add the id at the end of `MILESTONES`, a case in `reached`, an entry in `gen_text.MILESTONES`, and use it in a `check:` line.

## How to add or change a page

1. Write it in the right file of `tools/guide_src` (`10_start.txt` to `160_bestiary.txt`) in the bilingual source format below.
2. `python tools/guide_build.py` (write) or `--check` (only compare). It rewrites the JSON, the recipe index and the lang keys, and refreshes `docs/GUIDE_SHOTS.md`.
3. `python tools/guide_check.py` must say OK (broken links, missing keys, items, entities, rites, pictures, sizes).
4. For a new Java string run `python tools/i18n.py`, then add the eight translations to `tools/guide_ui_i18n.py` and run it, then `python tools/i18n_check.py`.

Source format:

```
@page id | cat=<chapter> | icon=<item id> | unlock=<level> | see=a,b,c
title: English ¦ Português
summary: English ¦ Português
# Heading ¦ Título           (## for a small heading)
Paragraph in English. ¦ Parágrafo em português.        (every line has the " ¦ " separator)
- Bullet ¦ Item
!tip / !warn / !lore  text ¦ texto
K| key ¦ chave | value ¦ valor                          (fact row)
T| Header ¦ Cabeçalho | Header 2                        (table head, cells split by " | ")
R| cell ¦ célula | cell                                  (a cell without ¦ is a literal)
img: <name> | caption ¦ legenda
recipe: <result item> | recipefile: <file>
item: <id>   items: a b c   entity: <id>   fiend: <id>   boss: <0-9>
arts: <pact 1-3> common|<line>   bloodline: <id>   rites: prefix[,prefix]   alchemy: HEMOMANCY|CAULDRON|BENCH
web: spokes | web: talents <pact> | web: powers <pact>
check: milestone milestone    link: <page>    index: <chapter>    sep
```

Chapters, summaries and the generated pages (bloodlines, bestiary) are in `tools/guide_src/gen_text.py` and `guide_build.py`: a new bloodline or creature appears by itself the next time the builder runs.

## Pictures

- `tools/guide_images.py` crops the sheets in `docs/gallery` to at most 512 px wide, quantizes them to a small palette and writes `assets/noctis/textures/gui/guide/*.png` (45 files, 2.2 MB; each under 1 MB, total under 25 MB: checked by `guide_check.py`). Run it again when a gallery sheet changes.
- Pictures the pages ask for that do not exist yet show an intentional framed card ("Illustration pending") and are listed with a capture recipe in [GUIDE_SHOTS](GUIDE_SHOTS.md). Add the file, add the name to `guide_images.py` and run the builder.
- Do not name a picture after a bloodline reference (`tools/check.py` counts every file with that name as a template).

## Recipes, items and creatures

- Recipes are read from the same files the server loads (`data/noctis/recipe`), through `recipes.json` (result item to files, generated by the builder), so a changed recipe is shown by the Guide without editing a page. A block of a missing recipe shows "Recipe not available".
- Items are drawn with the vanilla item renderer (a 3x enlarged icon that bobs, not a 3D model), with tooltips. Creatures use the entity renderer the way the inventory screen does (`InventoryScreen.renderEntityInInventoryFollowsAngle`), created once per visible block and animated by the screen's clock.

## Tests

- `python tools/guide_check.py` (pure Python, also run by `tools/check.py`): index and pages agree, no duplicate ids, at least 120 pages, links in both languages, items, entities, bosses, rites, bloodlines, recipes, milestones, lang keys in en_us and pt_br, picture sizes.
- `GuideTest` (called from `PactTest.run`): the same rules against the live registries, plus the milestone switch and a search-text size check. It has been written and compiled; it has not been run yet (the GameTest server had to stay free for another session).
- Hand checks: [TESTING](TESTING.md), section "The Guide book".
