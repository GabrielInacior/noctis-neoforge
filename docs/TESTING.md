# Testing • Noctis 0.3 (alpha)

Run `.\gradlew.bat build` and then `.\gradlew.bat runGameTestServer` with a JDK 25. `python tools/check.py` validates every item definition, model, texture, recipe, structure set, biome and rig without starting the game. Client captures use `.\gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=<scene>` with scenes `bosses`, `menus` and `gehena`; screenshots land in `run/screenshots/showcase_*`.

## Covered by the GameTest (`noctis:pactos`)

| Area | What is asserted |
|---|---|
| Pacts | Binding, form cost and cooldown, skill points, stage gates (trial for II, Sovereigns for III), Elixir reset |
| Bloodlines | All 12 have a set in every tier and a signature weapon; oaths bind only the matching pact; signature arts spend energy |
| Arts | Every one of the 36 pact arts equips and casts; every one of the 144 bloodline arts casts with no modifier and with each of its three |
| Blood Web | 169 nodes form one connected graph; Blood Level reaches 100; nodes need a connected path; reset refunds |
| Gear | Five tiers × twelve sets registered; sockets 1/1/2/2/3; rune storage and model data |
| Runes, rites, Veil | Rune items resolve; Rite of Vigor applies; Exposure rises in survival only and calms |
| Estate | Basin fills; a redstone pulse presses one measure into Ichor inside the chest under the press |
| Bosses | All nine kinds spawn with their health and tick for six seconds; a trial kill opens stage II |
| Travel | Threshold round trip; Pilgrim Key attunement with Cinder Heart and Void Eye; the key alone no longer opens Gehena; crossing the Crimson Gate raises a return gate |
| Structures | Every template in the list loads with a non-trivial size |

## Seen in a client capture

- Bosses render with their own rigs and play their attack clips (`docs/gallery/bosses-ingame-0.3.png`). Fixed during capture: NeoForge clears render-state data after extraction, so boss render data now lives in fields.
- Gehena generates and the ten surface biomes are reachable (`docs/gallery/gehena-ingame-0.3.png`). First pass, before the unique Gehena blocks.

## Not yet verified in game

- Natural generation of the 25 new structures and their placement heights on slopes, in the Nether and in the End.
- Gehena terrain shape with the unique blocks, trees and caves.
- The Crimson Gate frame detection and opening rite with real blocks (logic is covered, visuals are not).
- Sounds (being synthesised), cape and glow textures, Armory and alchemy art.
- Multiplayer: payload sync of Blood Web, arts and bloodline to other clients.

## Presentation checks

- The web test checks the bounding squares of 169 nodes at 201 zoom factors from 0.20 to 2.20 inclusive. It requires a two-unit gap on at least one axis after conservative rounding. Both required GameTests passed on 2026-12-15. The flat client preview reported 749 of 749 Creative entries. The menus preview captures the twelve bloodline books, three codices, Art Library and Blood Web overview, intermediate, default and maximum zoom views. The standard preview places the four landmarks on flat ground and checks Creative tab completeness.
- Manual regression checklist for later sessions — change GUI scale while a book is open, rebind J and L, click the edges of scaled nodes, scroll both pages independently and test a locked art after picking an unlocked one. Verify the restored selection and portal with two real players. Captures alone do not validate these interactions.
