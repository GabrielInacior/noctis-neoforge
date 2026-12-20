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

## 2. The Locator Bar and the experience bar

Finding, to be implemented in milestone 2: **the mod never drew anything in place of the experience bar.** There are no references to the experience API in `br.noctis`. What the owner saw there is vanilla 26.1's **Locator Bar** (`LocatorBarRenderer`, sprite `hud/locator_bar_background`): `Gui.nextContextualInfoState` shows it whenever the client's waypoint manager holds any waypoint (other players, or a server waypoint), except for 5 seconds after the experience changes. Milestone 2 cancels the two contextual-bar layers when the locator would be shown and draws the vanilla experience bar instead, so the experience bar behaves as before and the locator never appears.

## 3. Compass (milestone 2, to do)

## 4. World map (milestones 3 and 4, to do)

## 5. Nemesis integration (milestone 5, to do)

## 6. Numbers (milestone 5, to do)
