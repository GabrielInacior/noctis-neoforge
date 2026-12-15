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

## Second pass, to check in game

- Forms: transform at stages I, II and III for one bloodline of each pact; the vampire bat flies and shrinks, the werewolf stage I walks on four legs; swim, fly, break a block and attack in each form and confirm the matching clip plays.
- Armour: wear each tier of two sets in F5, walk and crouch; the 3D parts follow the limbs and the glowing parts glow in the dark.
- Weapons: hold a scythe, a bow while drawing, a crossbow loaded and a pair of pistols in first and third person.
- Pact screens: open K, J and L, switch with the bar and with Tab, equip an art with 1–5, choose a modifier, and repeat at GUI scale 2, 3 and 4.
- Bosses: kill a Trial and an Elder and confirm gear and rare drops appear.

## Gehena ground pass, to check in game

- Travel to Gehena in a new world and confirm no vanilla terrain block appears (F3 on dirt, sand, snow, stone, deep stone, spires); captures for every biome including the Charnel Fields and The Maw.
- Falling sands over caves, rime snow layers stacking and melting by light, sorrow ice slipperiness, ember magma damage, blood mud sinking, abyssal slate dropping cobbled slate, ores dropping vanilla items with Fortune.
- Wonders: one of each generates without floating or cut-off pieces (ribcage, floating isle, crystal spire, blood fall, colossus tree, lumen cap, ice column, thorn arch, rime spike, flesh pillar, fallen bone).
- Natives and vanilla creatures still spawn on the new ground (foxes, rabbits, wolves, goats, polar bears, frogs).
- The seven Gehena structures after `tools/gehena_palette.py`: stairs and slabs keep their orientation, no water holes in the Sunken Cathedral, vines that lost support.
- Colour grades `grade_charnel_fields` and `grade_flesh_maw` apply.

## Gore pass, to check in game

- Pikes, skeletons, carcass and heads: models face the player on placement, F3 shapes match, no z-fighting where the pole meets the mound, the tall pike collision does not trap players.
- Stakes: walking, jumping or being knocked into them slows and hurts (death message "impaled on a stake"); standing still does not; zombies route around stake fields.
- Pyre: places both halves, breaking either removes both and drops one pyre (not in creative); flint and steel, fire charge and a flaming arrow light it, water, a splash potion and a shovel douse it and the other half follows; food cooks on it; entities in it burn; light 15 at night; smoke rises through the upper half. Same checks for the Bone Campfire and the three braziers (braziers must not accept food).
- Hanging and wall pieces drop when their support is removed. Spilled blood shows four shapes, the pool is translucent and glossy with a shader pack.
- Structures (`/place structure noctis:<id>` in a new world): pikes along the Hunter Village, Vesper City and Fang Hold avenues, lit pyres in the witchfinder square, gibbets and butcher racks stand on the ground, nothing blocks doors, chests or boss arenas.
- Not yet verified: multiplayer sync of the pyre halves and the campfire renderer drawing food on the pyre and bone campfire.

- JEI: with JEI installed, open each Noctis category and press U/R on a blood vial, an Oath and a rune.
- Gehena survival: craft a crafting table, sticks, a furnace and stone tools from Gehena materials only; smelt Gehena sand into glass; place and open every wood door, trapdoor and gate.
- Hellfire: swim in it (burns), scoop it with a bucket, pour it next to water.

- Hall of Oaths: bind each pact in survival, confirm you land in the hall, open each altar, swear, and check you return to the same spot; die and log out inside the hall; try /noctis hall without a pact and with an oath; load an existing world and confirm the `noctis:hall` dimension exists.
- Gehena: walk a new Gehena chunk around a city and confirm no trees, spires or wonders overlap the buildings.
- Dungeons: `/locate structure` each of the twenty giants, walk one per dimension, wake a lair, open a vault and check spawners and traps.

## Presentation checks

- The web test checks the bounding squares of 169 nodes at 201 zoom factors from 0.20 to 2.20 inclusive. It requires a two-unit gap on at least one axis after conservative rounding. Both required GameTests passed on 2026-12-15. The flat client preview reported 749 of 749 Creative entries. The menus preview captures the twelve bloodline books, three codices, Art Library and Blood Web overview, intermediate, default and maximum zoom views. The standard preview places the four landmarks on flat ground and checks Creative tab completeness.
- Manual regression checklist for later sessions — change GUI scale while a book is open, rebind J and L, click the edges of scaled nodes, scroll both pages independently and test a locked art after picking an unlocked one. Verify the restored selection and portal with two real players. Captures alone do not validate these interactions.

## Ores and smithing ladder, to check in game

- [ ] With `Ores.init();` wired: the 32 new blocks and items appear in the creative tab with names and textures; templates show the "Smithing Template / Applies to / Ingredients" tooltip and the slot hints in the smithing table.
- [ ] Natural capture in a new world: silver in every biome; bloodstone in a dark forest, moonsteel on a mountain cliff, sunstone under plains; deepslate twins below y 0. Search caves with `/locate` disabled, compare density with iron and diamond.
- [ ] Nether: cinnabar in netherrack and blackstone; denser in basalt deltas. Gehena: gehenite below y 8 in abyssal slate, iolite in Glacier of Sorrow rimeslate, saltpetre in the Salt of Ashes, house gems in the slate only.
- [ ] Mining: correct tool tier (gehenite needs diamond), silk touch keeps the ore, fortune III multiplies drops, gem ores give experience; smelting and blasting every raw item and ore.
- [ ] Smithing: Initiate → Adept → Ascendant → Exalted → Eternal for one armour piece and one blade of each pact; a rune socketed at Initiate and an enchantment survive every step; the wrong pact mineral is refused.
- [ ] Template sources: a pact template in an Overworld clan chest, ascendant in a bastion treasure chest, exalted in a Gehena chest; boss drops (trial 2 pact, elder 1 ascendant, Vharn 2 ascendant, Nyx 1 exalted, Seraph 2 eternal, Sovereigns 1 ascendant, Gehena kings 2 exalted). Template duplication recipes.
- [ ] Old saves: existing gear, bloodstone/moonsteel/sunstone ore blocks and items keep their ids; Limiar ores still generate.


## Giant dungeons, to check in game

- [ ] The world loads with the five new structure sets; `/locate structure noctis:<id>` finds each of the 20 ids in its dimension (Overworld land biomes, Nether, End highlands and midlands, Gehena biomes listed in `has_structure/<id>`).
- [ ] Every piece assembles: no missing quarters, no jigsaw blocks left, connectors invisible (they turn back into the designed block). Watch the log for jigsaw or template errors.
- [ ] Natural capture on slopes, coast and in old worlds: surface giants sit on `beard_thin` ground; the catacombs, mine, den and glacial catacombs (`terrain_adaptation: none`) are sealed by their rock shell, their surface entrances on the ground, no flooding from aquifers.
- [ ] Spacing: no giant within roughly 300 blocks of another, none inside a town or citadel.
- [ ] Boss lairs: walking into each arena with a pact wakes the boss once (cathedral Kael, castle and citadel Maren, catacombs, asylum and labyrinth the Gorged One, spire, fort and prison Aldric, colosseum Fenrath, den and glacial catacombs Hrodulf, forge Vharn, void cathedral and ossuary Nyx, ivory colossus the Hollow Seraph); the vault and exit beyond each arena are reachable.
- [ ] Spawners spawn in lit rooms (custom light rules) and stop at five nearby mobs; arrow traps fire across their pressure plates; chests and barrels roll the three tiers; chest minecarts in the silver mine keep their loot.
- [ ] With `Crypt.init();` wired: the 18 crypt blocks render inside the dungeons (sarcophagi, maidens, chandeliers, ritual circles), carry names, drop themselves and are mined with the right tool.
