# Testing • Noctis 0.3 (alpha)

## Mastery, forms and passive energy (16/12/2026)

- **Covered by the GameTest:** the innate form is free after the Oath and sits in the form slot; forms never fit a wheel slot; the form key casts and leaves a form; mastery lengthens the form (240 to 360 ticks at level 1) and makes it endless at the top; mastery improves damage and cost; passive energy trickles in for all three pacts.
- **Still to check in game:** the form slot in the Art Library, the HUD counter, mastery messages, an endless form ended with V, the Web with 5 art slots and the pan limit, the Gehena sky, blood moon, and mist for each pact and for a werewolf in beast form.

## Bjornheim Hold (fifth werewolf line)

- **Implemented, asserted in `PactTest.bloodlines` (not yet compiled or run):** table lengths, five werewolf lines, per-line oath, signature, 12 arts plus the form, every tier of gear, 24+ kit pieces, form rigs, trait rig, gui art, faction, patron, titles, trades, eggs, NPC rigs, Dread kind 9 tables, lair, `lord.9.*` and `npc.norse.*` sounds, bear `formScale` above wolf.
- **Checked by tools:** `check.py` (13 lines x 396 resources), `check_dungeons.py` (21 dungeons), `i18n.py --check`.
- **To test in game:** swear the oath at the new Hall star; wear each tier; swing the greataxe (first and third person) and block with the roundshield; cast all 12 arts and listen to each sound; transform to bear at stages I-III (hitbox, scale, face, step and growl sounds are not wired for `form.bear.*`); salons and the altar; find a steading, the longship wreck and the mead hall, wake Jarl Bjarnulf in the pit and check its hitbox and rewards; meet the five NPC roles and ranks and their trades.
- **Taller werewolves:** wolf forms, young/scarred/packlord/wild werewolves, Hrodulf, Fenrath, Seraph: check hitbox against model, door clearance and boss arenas.
- **Gehena blood:** no water anywhere in new chunks, lakes, springs and streams, bucket in and out, vampire drinking with an empty hand, bottle to Blood Vial, red rain, hellfire beside blood. Old Gehena chunks are not converted.

## Languages

- **Implemented, not played:** all in-game text is translatable (`T.tr`, `TC.s`, structured keys). All eight languages (Brazilian Portuguese, Spanish, French, German, Italian, Russian, Simplified Chinese, Japanese) cover every key in `en_us.json`: UI, HUD, tooltips, chat, Codex prose, art names and descriptions, bloodline texts, brews, advancements, enchantments, key names, items, blocks and the sound subtitles. The non-Portuguese files were written by the assistant, not reviewed by native speakers. Current counts are in [i18n-report.md](i18n-report.md).
- **Checked by tools:** `python tools/i18n.py --check` (every language file parses, no key outside `en_us.json`, `%s`/`%d` and `§` codes match, `noctis.t.*` keys match the Java sources) runs inside `tools/check.py`.
- **To test in game:** Options > Language, pick a language, accept the warning, then open each of: the Grimoire (K) tabs, the Blood Web (J) with a node tooltip, the Art Library (L), the quick-cast bar, the Codex chapters and an entry with a recipe, the Hall of Oaths and its oath screen, a Rune Forge, an Estate altar and Bounty Board, JEI categories if JEI is installed, and a boss encounter for chat lines and boss bars. Change language with the book open: the text must follow after reopening. On a dedicated server the chat lines must appear in each client's own language.
- **Watch for:** text that overflows a box or button (long German, French and Russian strings, and Japanese or Chinese with the narrow font), wrong word order where an argument was inserted, a stray `%s`, and `§` colours that end early. Chinese and Japanese rely on the vanilla font, which has no italics or bold width issues but wraps without spaces.
- **Still English by design:** clan guard nameplates, Sovereign and Gehena king names, thrall names, and the comments in `Config.java`. Coined weapon names (for example Glyphblade, Skullsplitter Greataxe), Codex book names (Codex Sanguinis, Aurorae, Lupinus) and the Latin rune and school names (Vitae, Umbra, Sanguis, Lupus, Sol, Magus) are also kept in every language.

## 0.3.2 verification

- The server suite exercises all three oath choices, rejection of a different pact, departure without a choice, return coordinates, intact altars, return stone, nave roofs and window blocks. It also covers malformed markers, countdown and retreat, vampire shelter and the existing combat, progression and crafting tests.
- `noctis:pactos` assembles 12 starts for each of three town pools. Each start requires 11 pieces. The sampled towns produced 12 distinct sorted building mixes per faction. Repetition remains possible. The pane checks cover four designs, two axes and five arrangements.
- `check_dungeons.py` follows exported socket names, pool edges and depth limits across 20 dungeon graphs with 336 reachable templates. `check_architecture.py` verifies block positions, artwork, alpha ranges and pane arrangements. The content count is 1,187 item definitions, 922 recipes, 66 structure starts, 22 biomes and 420 rigs.
- `hall` runs with JEI and checks the four survival inventory shortcuts for each pact, including a screen return after the oath. The preview directly activates the controls. Manual mouse hit testing at every GUI scale, hardware keypad layouts, multiplayer behaviour and an old production save migration remain pending. The arena scene stages nearby tiles in peaceful mode. It checks appearance separately from boss AI. No claim of a complete survival campaign.

Run `.\gradlew.bat build` and then `.\gradlew.bat runGameTestServer` with a JDK 25. `python tools/check.py` validates every item definition, model, texture, recipe, structure set, biome and rig without starting the game. Client captures use `.\gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=<scene>` with scenes `bosses`, `menus` and `gehena`; screenshots land in `run/screenshots/showcase_*`.

## Polish pass (enchantments, runes, accessories, brews)

**Covered by `PolishTest` (inside `noctis:pactos`, passes):** 19 enchantments, 13 advancements, 6 villager trades and 4 loot tables load; Noctis armour and blades take vanilla Protection, Mending and Sharpness; guns take Quickdraw and Hunter's Mark; exclusive sets (Silver Bane/Sharpness, Hearthfire/Fire Protection, Quickdraw/Quick Charge); Noctis undead are `minecraft:undead`; rune quality encoding; socket, duplicate refusal, foreign clan rune refusal, extract with Ichor, merge Cracked to Plain (free) and Plain to Flawless (Ichor), Radiant cannot merge; Sanguine Anvil offers, Blood Level gate, cost and exclusive closing; accessory gating by Blood Level and pact, ring stat, four piece set bonus, detaching returns the item; afflictions apply and each has a cure; the alchemy ladder.

**Energy from gear (written without running Gradle, so unverified):** `PolishTest` asserts the trickle of a charm, the per-hit energy of a signet, four Eternal Vesper pieces (8.8 per minute, 1.7 per hit), that three pieces make no set, a Radiant Vitae rune (4 per minute, energy per kill) and that no pact gives nothing. Not covered: the strike listener, day and night conditions, the whole-gear ceilings.

**Implemented but not observed:** the Runeforge, Sanguine Anvil and Accessories screens (hit boxes at every GUI scale, long translations), key Y, the worn models over each armour set, the Codex chapter The Craft, JEI notes. Offline capture client scene: `-PnoctisShowcase=craft` (accessories, runeforge, anvil).

**To test in a real world:** librarian and cartographer trades (the map should lead to a dungeon), wandering trader stock, injected loot in vanilla and dungeon chests per dimension, brewing stand recipes with long and strong variants, tipped arrows, advancement toasts, enchanted book loot, anvil and grindstone with Noctis enchantments (grindstone should remove them), enchanting table offers, multiplayer sync of worn accessories to other players, and death and respawn with worn pieces.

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

## Progression and balance pass, to check in game

- **Covered by the GameTest:** the level gates (stage II/III, elders, Gehena kings wait for level 70), the XP windows per dimension, Gehena monster scaling by depth, strictly rising armour defense and toughness per tier, boss health.
- **To play through (not yet observed):**
  1. A new character reaches level 8 in roughly 50 kills and the first Trial feels like a fair wall, not a trivial fight.
  2. Level 18 elders, level 28 Sovereigns, level 40 Vharn, level 50 Nyx and level 55 Gehena each feel like an even match with gear of the matching tier (Initiate, Adept, Ascendant, Exalted, Eternal).
  3. The Overworld stops paying meaningful XP around level 40 without feeling like a hard stop; the Nether and End take over.
  4. Gehena kills give 30 to 45 kills per level at level 55; nothing there is trivial for an Exalted player.
  5. Bosses above 1024 health (Vharn, Nyx, kings, Seraph) take damage at the reduced rate; the bar and the fight length feel right (aim 90 to 180 seconds).
  6. Each milestone prints its chat line once (levels 2, 6, 8, 18, 28, 40, 50, 55, 70, 90).
- Numbers and reasoning: [BALANCE.md](BALANCE.md).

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

## Dungeon interiors and variants, to check in game

- [ ] Two copies of the same dungeon (`/place structure` twice or two seeds) show different room types in some rooms; seams between pieces stay clean (no half rooms, no stray jigsaw blocks).
- [ ] Treasury: opening a trapped chest fires the dispenser above it; the buttons open the double vault door from both sides.
- [ ] The Choosing: each lever opens only its own door; the gold-marked door hides the reward, the others an elite spawner or an arrow volley.
- [ ] Lava grates pour lava through the floor beside the plate and the lava stays in the room; spike pits wound and the ledge is passable.
- [ ] False walls: the cracked block with a blood smear and skull candle breaks into a cache with a vault chest.
- [ ] Trial lairs in guard halls wake (Kael or the Gorged One) and the main boss only wakes once the trial boss is dead.
- [ ] Murals and rose windows glow from behind; sconces, fungi and crystals light rooms evenly; no floating lanterns or chains.
- [ ] Performance in the largest dungeons (catacombs, cathedral, glacial catacombs) with all spawners active.

## Roof rework, to check in game

- Implemented, not yet seen in game: `Rooftop.init();` in `Noctis.java` (before `Decor.init();`). Then place each `<line>_shingle_stairs`, `_eave_stairs` (all four facings, inner and outer corners, upside-down), `_ridge_cap` (north and east), `_ridge_half` (two facing away from each other), `_ridge_end`, `_finial`, `_weathervane`, `_eave_bracket` and `_gutter` in the architecture tab and check selection boxes and breaking.
- Observed in offline renders (`docs/gallery/roofs-0.3.png`): course direction follows the ridge in every facing, crest ornaments straddle the joint of two ridge halves, the eave lip overhangs the wall. Inferred: the 1 px overhang of the curved eave and the brackets do not flicker or cull in game; check from below and at a distance.
- Walk through a Vesper town, the Dawn bastion, Frostfang lodge, the manor, the Arcanum observatory and the Nightblade hideout in a natural world: no roof cell should show air, no vanilla stair should be left inside a roof plane, the crimson, verdigris and snow accents should not read as noise at 20+ blocks.
- Tent stalls (`city_details.py`) with the rebuilt `tent_roof`, `tent_ridge` and `tent_pole`: slope joins the ridge, fringe does not clip into the ground.

## Icon silhouette pass (15/12/2026)

- Implemented and seen in the galleries: sigils (3 bloodlines shown, all 12 checked by contrast sheet), arts contrast lift, books, ingots, dusts, opal, shard, eggs, shield emblems.
- To check in game: the quick-cast plate at GUI scale 2 and 3 for every pact (sigils 20-24 and a few equipped arts), the Web screen sigils, a creative-tab pass of the Creatures tab, the Codex and ingots in a slot beside iron and gold.
- Known weak: Rending Howl and Pounce are still the least readable sigils; many dark arts glyphs (bats, shadow forms) stay dim on purpose. Armour icons: 105 of 144 pieces are more than 6 px heavier than the vanilla maximum (chestplates +30 px, boots +24 px) and tiers differ only by a few trim pixels (`docs/gallery/armor-recheck-0.3.png`); not redrawn in this pass.
- Oath scrolls, medals and certificates, hearts, eyes and the rune tablets were compared and left as they were.


## Salons and unique cities, to check in game

- Implemented, not yet seen in game: add `Salon.init();` after `Decor.init();` and the tab line in `Noctis.java`, then open the architecture tab: 158 new pieces with icons.
- [ ] Lit pieces (street lamps, hearths, fireplaces, forge hearth, crucible, brazier, censer, candle rack, lantern string, rune stone) emit light, toggle with a right click and the unlit model is dark.
- [ ] Tall pieces (bookcases, lamps, clocks, wardrobe, canopy bed, bunk bed, fountains, wells, statues) place two blocks, break as one and drop one item; placing under a ceiling is refused.
- [ ] Rug pieces: centre, edge and corner assemble a 3 x 3 round rug when placed facing as in the gallery; carpets keep their pattern when turned.
- [ ] Seats (benches, kneelers, stools) seat the player; pianos, harpsichord, gramophone, clocks play their sound and particles.
- [ ] Recipes in `recipe/salon/` all craft from mod materials; every piece drops itself with and without silk touch; axe/pickaxe mine them at the right speed.
- [ ] Walk each settlement (`/place structure noctis:<id>` in a natural world): furniture faces the room, nothing blocks a door, stairs or the street, lamps line the roads, the carpets and library walls match the city. Run it twice: the second pass must change nothing (`python tools/city_dressing.py` prints "already dressed").
- Inferred from renders only: the pieces fit 49 x 49 modules in all four rotations (facings were rotated by the structure placer).


## Twin Kukris, armour icons and furniture (Claude, 15/12)

- [ ] Twin Kukris in the main hand, off hand empty: a dagger appears in the left hand in first person and third person, and swings a beat after the first.
- [ ] Every blow lands a second strike for 45% damage; with the off hand full there is only one dagger and one blow.
- [ ] Other players see both daggers on a Nightblade (multiplayer).
- [ ] Armour icons: all 240 sit inside the vanilla footprint in the inventory and the five tiers are told apart at a glance.
- [ ] Every Salon block places, drops itself and crafts; tall pieces break as one block; lit pieces toggle; no "Unable to bake item model" in the log.

## Coffins (Claude, 15/12)

- [ ] As a vampire by day with no hostile near: a click on a lying coffin lies you down in it (lid closes, you are not drawn), the day passes to dusk when everyone sleeping is in one, and you stand up beside it with the dusk message.
- [ ] By night: "The night is for the hunt." A non-vampire: "The lid will not budge." A hostile mob within 8 blocks: "You cannot rest with enemies this close."
- [ ] The standing coffin does the same through its lower half; breaking either half breaks both and drops one item; the lying one drops when the head is broken.
- [ ] After setting a coffin as spawn, dying respawns you beside it; breaking the coffin falls back to the world spawn.
- [ ] Two players in coffins at 100% sleeping percentage skip together; one in a coffin and one awake does not skip, and the coffin sleeper rises when dusk comes.
- [ ] In Gehena a click only sets the respawn point (no sun to skip).
- [ ] All ten coffins craft (pine from planks, bone and black wool; the styled ones upgrade a pine coffin) and the standing and lying ones convert into each other.

## Redress pass and coffin art (pending in game)

- [ ] Every coffin model loads (no missing-model purple): 5 styles x lying foot/head x open/shut, and standing lower/upper x ajar/shut; the open lying lid stands on the east rim, the standing door swings out on the west hinge.
- [ ] The inventory icons of the ten coffins read at 16x16 (offline renders show a lying coffin on the diagonal and a standing coffin).
- [ ] Walk each redressed structure in a natural world with it rotated: bedchambers (Vesper manor, Thorn Court, Cinder palace) have a lying coffin with the foot to the wall and room to stand beside it; crypts (Strigoi crypt, Draugr barrow, blood cathedral, Dawn chapel) have coffin rows and niches; nothing blocks a door, stair or ladder.
- [ ] Libraries, chapels, forges, armouries, prisons, kitchens and lodges hold only what their function needs (see the table in docs/COORDENACAO.md) and no piece floats or stands in a wall.
- [ ] Pieces in rooms with low ceilings (crypts, caravan) do not clip the ceiling.
- [ ] Not covered: the 20 dungeons and the nine settlements' extra rooms were not redressed here.

