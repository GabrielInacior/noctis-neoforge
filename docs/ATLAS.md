# Compass and World Map (the Atlas)

Branch `wt/atlas`. Status per part is marked **implemented** (code exists), **observed** (seen running, a test or a capture) or **to test** (not yet seen). Nobody has played this in a long session.

The Atlas is four things that share one data source:

1. a **quest journal with tracking** (follow up to 5 quests; the Journal groups them);
2. a **compass** at the top of the screen (bearing strip, markers, off-screen arrow for the quest in focus);
3. a **world map** (key M) with a 3D relief built from what the player has already seen, and markers for what has been found;
4. a **Nemesis adapter** that puts met Nemeses on the compass and on the map.

It replaces the vanilla Locator Bar that used to sit where the experience bar is (section 2).

## 1. Quests and tracking (milestone 1, implemented)

| Piece | File | Notes |
|---|---|---|
| State per player | `AtlasData` (SavedData `noctis:atlas`) | `follow` (newest first, cap `FOLLOW` = 5), `seen`, a compact `long` set of discovered places (cap 4096), `tracked` Nemesis, one custom waypoint per dimension. No migration; the data is new. |
| Rules | `AtlasData.Entry` | `follow` refuses at 5 and moves an already followed quest to the front; `auto` follows a newly accepted quest while there is room (the pinned one first); `prune` drops finished quests; `discover` stops at the cap. All pure, so tested without a world. |
| Server glue | `AtlasServer` | One step per second per player (staggered by entity id). Login, logout, respawn and dimension events push the state. Mirrors the focus (first followed quest) into `Quests.book.pinned`, so the existing quest tracker panel and `Dialogue` auto-pin keep working unchanged. |
| Query API | `Waypoints.of(player, sites)` | The single query: quest objectives, discovered locations (when `sites`), tracked Nemesis, death site, bound bed, custom waypoint. Each `Point` has kind, icon, dimension, position, colour, radius, age, owner faction, group, id and label. |
| Wire | `AtlasNet` (registrar "1", separate from `Ledger`) | `atlas_state` (follows, groups, tracked, points, capped at 64), `atlas_sites` (full or delta: packed keys and owner bytes), `atlas_found` (the discovery line), `atlas_act` (waypoint, clear, track, untrack, resend, follow). |
| Commands | `AtlasCommand` | `/noctis follow [quest]`, `/noctis unfollow <quest>`, `/noctis atlas` (debug). |
| Journal | `JournalScreen`, `Journals` | Quests are grouped under Main story / Your pact / Faction work / Nemesis / Other; a diamond marks a followed quest; the button reads Follow / Stop following and sends the existing PIN action, which now toggles. |

Groups come from `Atlas.group`: the Nemesis flag first, then story templates (relic, funeral, masquerade) and tier 5 are the main story, then work for a clan of the player's own pact, then other factions, then the rest.

### Discovery

`AtlasServer.probe` looks every second at the structure starts referenced by the 7 by 7 loaded chunks around a player and marks a place discovered when the player is within `Atlas.FOUND_RADIUS` (48 blocks, true horizontal distance, at most 64 vertically). A place is a packed `long` (dimension 3 bits, structure type 9 bits, x and z 26 bits signed each), so 4096 places are 32 KB and travel as a long array. The Hall of Oaths never discovers anything. 97 structure types are listed in `Atlas.PLACES` (every `data/noctis/worldgen/structure/*.json` is covered by a test, plus the vanilla structures the world map should show).

## 2. The Locator Bar and the experience bar (milestone 2, implemented, observed)

**The mod never drew anything in place of the experience bar.** There are no references to the experience API in `br.noctis`. What the owner saw there is vanilla 26.1's **Locator Bar** (`LocatorBarRenderer`, sprite `hud/locator_bar_background`): `Gui.nextContextualInfoState` shows it whenever the client's waypoint manager holds any waypoint (other players, a server waypoint), except for 5 seconds after the experience changes.

What was done (`CompassHud.locator`, a `RenderGuiLayerEvent.Pre` listener): when the client has waypoints and the player is not on a jumpable mount, the two contextual-bar layers (`CONTEXTUAL_INFO_BAR_BACKGROUND` and `CONTEXTUAL_INFO_BAR`) are cancelled and the vanilla `ExperienceBarRenderer` is drawn in the background layer when the game mode has experience. So the experience bar and the level number behave as in vanilla without waypoints, and the locator never appears. Left as it was: on a horse or other jumpable mount the vanilla choice (jump bar or locator) is untouched, because the choice is private to `Gui`. **Open question for the owner:** the request can be read as "remove the bar and keep only the compass and the map". I kept the vanilla experience bar (enchanting still needs it); hiding it as well is one condition in `CompassHud.locator`.

Blood Level, Blood XP and the resource stay readable: the plate left of the hotbar (energy), the Pact Menu (K) and the Blood Web (J) as before, and a new small `Lv N` readout (gold, right of the compass strip, only with a pact).

## 3. Compass (milestone 2, implemented, observed in a client)

| Piece | File | Notes |
|---|---|---|
| Arithmetic | `CompassMath` | yaw to pixels (2 px a degree, one turn is 720 px), wrap-around, distance fade, the nearest places without allocation. No client imports, so the tests run it. |
| The strip | `CompassBake` | Ticks every 5 degrees (3, 5 and 7 px at 5, 15 and 45), big letters at the four points and two small letters at the four between, drawn from hand-made pixel fonts. One picture of 1280 by 15 px (a turn plus the widest strip), baked once per language and uploaded as a `DynamicTexture`. pt_br reads N, L, S, O (Norte, Leste, Sul, Oeste); the letters come from `noctis.ui.atlas.compass.*`. |
| Drawing | `CompassHud` | Per frame: 13 slices of the strip (six fade in, one whole, six fade out; they share one texture and batch), 13 fills for the dark band, at most 16 marker icons from one sheet, a notch at the middle. No string is built, nothing is allocated. Every 4 ticks (5 Hz) or when the data changes: the markers are read, the 3 nearest discovered places are picked, the distance text of the quest in focus is formatted, the strip is re-baked if the language changed. |
| Icons | `tools/atlas_icons.py` | 18 icons drawn from polygons at 8x and reduced: `atlas_small.png` (9 px cells, the compass) and `atlas_big.png` (15 px cells, near markers, the focus quest and the map). Near white with a dark outline, tinted by the game. Original shapes, no Bethesda art. |
| Settings | `AtlasConfig`, `AtlasMod` | `config/noctis-atlas.toml` (client only): `compass`, `compassPlace` TOP or BOTTOM, `compassWidth` 300 (160 to 560), `compassLocations` 3 (0 to 8), `discoveryLine`, and the map settings. Key `O` (Toggle Compass, rebindable) flips the compass and saves the setting. |

Rules: shown to everyone by default; hidden in any screen, with F1, when the camera is not the player (another mod's cutscene camera) or the setting is off. Markers: quests (diamond for a point, hollow for an area) in the colour of their group, the tracked Nemesis (crossed blades, fading with the age of the sighting), the nearest 3 discovered places in their faction's colour, the death site, the bed and the custom waypoint. Only the quest in focus (the first followed) clamps to the edge when it is off screen and shows its distance. Distance fades alpha down to 96/255 and swaps the icon from the 15 px to the 9 px sheet beyond 64 blocks. At the top, the strip moves under vanilla boss bars and the Nemesis plate. The line "Discovered: <place>" is drawn bottom left for 5 seconds with a fade.

Seen weak (captures `docs/gallery/atlas-compass-*.png` come with part 5): the strip is a pixel-art bar, not Skyrim's thin line with floating letters, and the icons hang under it instead of sitting on it; with clouds behind it the dark band is only just enough; at GUI scale 3 the 9 px icons are small. The Lv text sits flush against the fade at the right end.

## 4. World map (milestones 3 and 4, to do)

## 5. Nemesis integration (milestone 5, to do)

## 6. Numbers (milestone 5, to do)
