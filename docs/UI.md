# Noctis UI design system

Every Noctis screen and HUD element is built from the components below. Screens make no frames of their own.

Sources: `Skin.java` (colours), `UiKit.java` (components), `tools/ui_kit.py` (pixel art), `PanelBake.java` (one blit per component).
Style sheet with every component, state and material: [gallery/ui3-stylesheet.png](gallery/ui3-stylesheet.png).

## Materials

The four materials share geometry and differ in surface and accent. `Skin.of(pact)` picks one.

| Skin | Pact | Surface and metal |
|---|---|---|
| mortal | none (0) | night violet, pale steel, a small star |
| vampire | 1 | dark wine leather, antique brass rule, one ruby |
| werewolf | 2 | slate stone, carved groove, moon silver |
| hunter | 3 | dark walnut, aged brass, rivets |

Screens shared by every pact (the Guide text, the map ink) use the mortal ink on the reader's own surfaces.
The Codex is a printed book and keeps its parchment and dark ink.

## Tokens

- Text: `text` (body), `bright` (titles, selected, hover), `muted` (hints and secondary lines), `faint` (disabled only).
- Accent: `accent()` for headings and the selection bar.
- State: `Skin.GOOD`, `Skin.BAD`, `Skin.WARN`, `Skin.ARCANE`.
- Do not write new hex literals for ink or surfaces in a screen. Colours that are game data (bloodline hues, art kinds, faction colours, waypoint colours) stay data.
- Spacing: 4 px grid. Window padding `UiKit.PAD` (10). Widget padding 4 to 6.

## Components

| Component | Call | Use |
|---|---|---|
| Window | `window` | The only ornate element. One per screen or dialog. |
| Shade | `shade` | Dim behind a window. |
| Well | `well` | Recessed content: lists, portraits, previews, progress areas. |
| Pane | `pane` | The surface a tab strip opens; a popover over a map or the Web. |
| Card | `card` | A raised item: a doctrine, a feat, an art. States: plain, hover, on. |
| Button | `button`, `primary` | States: normal, hover, pressed art, disabled, primary (the one action wanted). |
| Tab | `tab` (draw the pane first at `y + TAB_H - 2`) | Selected is the pane's surface; others are only words. |
| List row | `row` | No border. Wash on hover; wash and a 2 px accent bar when selected. |
| Chip, keycap | `chip`, `keycap` | Small facts and key names. |
| Bar, pips | `bar`, `pips` | Progress and small counts. |
| Check, lock, close, slot | `check`, `lock`, `cross`, `slot` | |
| Rule, divider, heading | `rule`, `divider`, `heading` | The divider with its motif at most once per window. |
| Tooltip | `tooltip` | The material's tooltip. Item tooltips stay vanilla. |
| Search box | `searchBox` | Well behind a borderless `EditBox`. |
| Scrollbar | `scrollbar` | |
| Shortcut bar | `nav` | Shared by the five pact screens. |
| HUD plate | `hud` | Every HUD box: translucent, cut corners, optional accent bar, no frame. |

## Rules

1. Never more than one ornamental border around any piece of content. Separate with value and spacing before drawing a line.
2. A button is for an action, a tab for a view, a row for picking from a list, a card for an object. Do not use one as another.
3. Text is never cut and never ends in an ellipsis. Wrap it, grow the card, scroll the pane or go to one column; a single-line label that must fit is scaled (`shrunk`, `caption`). Check pt_br at 854x480.
4. The click target is the rectangle that was drawn.
5. One blit per component: use the calls above, which go through `PanelBake` (see [PERFORMANCE.md](PERFORMANCE.md)).

## HUD and vanilla pieces (`QuietHud`)

- Every HUD box is a `hud` plate or the same colours; no frames of its own.
- Effects without particles that are ambient or last at most 30 seconds (the mod's standing boons) draw no HUD or inventory square.
- Above 20 health the hearts stay one row (`compactHealth`).
- A title or subtitle wider than the screen is scaled to fit.

## Portraits

A dialogue with no entity to show draws a bust from `Portraits.draw`. A new story speaker needs a row in `Portraits.java` and a recipe in `tools/ui_portraits.py`; without them the hooded stranger is shown.

## Changing the art

Edit the grids in `tools/ui_kit.py`, run `python tools/ui_kit.py --sheet`, look at the style sheet, and commit the sheets with the script.
`python tools/ui_kit.py --check` fails when the committed sheets are stale. Colours live in `Skin.java`; the script reads them from there.

## Before and after (ui3 pass)

[Pact Menu](gallery/ui3-pactmenu.png), [Web and Arts](gallery/ui3-web-arts.png), [Guide, Codex, Hall](gallery/ui3-guide-codex-hall.png), [Path](gallery/ui3-path.png), [Clans](gallery/ui3-clans.png), [Journal and dialogue](gallery/ui3-journal-dialogue.png), [Map](gallery/ui3-map.png), [Forge screens](gallery/ui3-forge.png), [HUD and inventory](gallery/ui3-hud.png).

## Second pass captures (ui4)

[HUD, inventory and map](gallery/ui4-hud.png), [Path](gallery/ui4-path.png), [Web and Arts](gallery/ui4-web-arts.png), [Story portraits, confirmation and title](gallery/ui4-story.png), [Materials](gallery/ui4-materials.png), [Forge screens](gallery/ui4-forge.png), [Clans and Journal in pt_br](gallery/ui4-clans-ptbr.png).

## Capturing every screen

See [TOOLS.md](TOOLS.md): `-PnoctisShowcase=ui3` walks the screens and HUD states listed in `run/ui3.txt`.
