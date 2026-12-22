# The Road of Realms: audit and design

Owner question (Dec 2026): do Gehena and the Limiar make sense, does the player have a real goal in each, is the progression clear? This page is the audit of what the code did before this pass, the chain that was built, and what is still weak. Sources: Java, recipes, loot tables, shop catalogue and worldgen data, and the solver of `tools/progression_audit.py` with each realm's sources removed. Nothing here was judged from a played session.

## 1. Audit: before this pass

| | Overworld | Nether | Limiar | Gehena | End |
|---|---|---|---|---|---|
| How the player learns of it | first night, Hall | vanilla; Pilgrim Key message | a milestone line at Blood Level 2 ("craft the Threshold Mirror"), guide, a few story steps | Pilgrim Key messages, milestone at 55, story | Pilgrim Key message |
| How to get in | start | obsidian portal | Mirror: glass + ender pearl + amethyst, no level | Pilgrim Key (Vharn + Nyx) + Profane Obsidian frame, Blood Level 55 | vanilla |
| Asked level | 1 | rite of Vharn 40 | none to enter; Sovereigns 28 | 55; Kings 70; Seraph 90 | rite of Nyx 50 |
| Only there | pact minerals, towns, Trials, Elders | cinnabar (Ascendant tier), Vharn | frostgold and spirit iron (own tool sets), mirror silver, spirit quartz, the Sovereigns, four wolf-line reagents, forests | gehenite (Exalted), gems, Kings, Seraph, houses, Eternal tier | Nyx, Void Eye |
| Merchants | factions | none | Ashen Pack | Court of Thorns, Pale Dynasty, Cinder Pact | none |
| Story | acts 1 to 4 | none | 7 thread steps | 8 thread steps | none |
| Reason to return | home | cinnabar | **none** that anything later needs | gems for template duplication | **none** |
| What it gated next | Nether by level | Gehena (key) | **only Stage III** (all three Sovereigns) | the Seraph and Eternal gear | Gehena (key) |

### Findings

1. **The Limiar was skippable.** Nothing on the way to Gehena or the Seraph needed it. Removing every Limiar source in the solver lost 98 items, but outside the realm they fed only each other (spirit iron and frostgold make their own tools and a temper core) and a handful of blocks. Its only pull was Stage III, which raises energy and form strength and gates nothing.
2. **Gehena had a goal but no sentence saying so.** The content is large (148 items only there) and it holds the last two bosses, but the player met it as the end of a key puzzle: no journal objective, no reason given for a werewolf or a hunter.
3. **No single chain.** The levels (6, 18, 28, 40, 50, 55, 70, 90) were in order, but each was announced by one chat line at level-up and then forgotten. "What now" in the Atlas followed story threads only.
4. **The boss rites are not the only way to a boss** (lairs in citadels), so a gate on a rite alone would not hold. The Pilgrim Key attunement is the one place every player passes.
5. **Leak:** the Vesper Castle hoard (Overworld) could drop a Primordial Core, the Seraph's drop. Removed.
6. **The audit tool was wrong about the Nether**: it counted deltas cinnabar as Overworld, hiding that the Ascendant tier is Nether-only. Fixed.

Not changed, but worth an owner decision:
- Every faction's noble counter sells a Primordial Core (standing tier 4, Blood Level 70), so the Seraph is not strictly needed for Eternal gear.
- The Court of Thorns noble sells mirror silver (only reachable inside Gehena, so it cannot open the gate the first time).
- Vesper Castle contains 8 Profane Obsidian blocks; two castles give a frame without the recipe. The key attunement still asks for the Limiar.
- The Crimson Castle crypt (Overworld) can hold a Royal Garnet, a Gehena gem.
- No Blood Art, doctrine or lesson is tied to a realm.

## 2. The chain

Overworld, Nether, Limiar, Nether, End, Gehena. The End stays **before** Gehena: Gehena is the endgame (levels 55 to 90, the largest content), and Nyx's eye already locks its gate. Moving the End last would leave it with one boss after the finale.

| Step | Level | Objective | Gate (needs the one before) | Given by that realm and needed later |
|---|---|---|---|---|
| 1 First Blood | 6 | win your pact's Trial | altar, Blood Level | Adept gear |
| 2 Borrowed Fire | 18 | Blaze Rods from the Nether | portal | cinnabar (Ascendant, the base of Exalted), Eyes of Ender |
| 3 Country of Wolves | 28 | fell a Sovereign in the Limiar | Mirror, Eye of Ender, pact mineral | the Sovereign; **mirror silver** (gate frame) |
| 4 Cinder Heart | 40 | Vharn, then the key in the Nether | **new: the key refuses the heart until a Sovereign has fallen** | stage II of the key |
| 5 Void Eye | 50 | Nyx, then the key in the End | key stage II | the finished key |
| 6 Country of the Night | 55 | frame the Crimson Gate, enter Gehena | finished key; **Profane Obsidian now takes mirror silver** | gehenite (Exalted), gems |
| 7 Broken Dynasty | 70 | defeat a King | gem of the house | Dynasty trophies |
| 8 Hollow Seraph | 90 | the Rite of Ascension | **the rite now also takes a Spirit Pearl of the Limiar** | Primordial Core (Eternal) |

Soft gates: nothing stops a crossing. The Mirror, the portals and early exploration work as before; a realm visited too soon says what the road still asks. The hard gates are the key (step 4), the key and level (step 6, as before), and the two recipes.

### Guidance
- Journal: the first chapter is "The Road of Realms": done steps, the current one, where it is, today's tithe.
- Atlas: a "road" entry beside the story; the guide's HUD line and `Next:` message fall back to the road when no story step is ready.
- Guide book: page "The Road of Realms". Level-up line at 28 rewritten.

### Reasons to return
- **Tithe**, once per Minecraft day per realm, for any pact: Nether 12 kills (cinnabar, ichor), Limiar 10 (mirror silver, spirit quartz, spirit pearl), End 12 (eclipse shard, blank rune), Gehena 12 (raw gehenite, ichor, a silver crown). Hunters read it as the Order's bounty.
- Later steps need earlier realms: mirror silver for any new gate, a spirit pearl for every Seraph summon.

### First crossing
Once per realm: a title, a line written for the pact (this is the hunters' stake: the Order's warrants on the Sovereigns, the crusade in Gehena), silver (2 crowns, 3, 4, one regal) and a fifth of the current level in Blood XP.

## 3. Balance

No gate level, boss number or zone value changed, so `tools/rpg_sim.py`, `tools/might_sim.py` and `tools/pacing_sim.py` model the same fights as before. The only new XP is four one-time grants of a fifth of a level (less than one level in the whole climb). The tithe's rarest pay is one spirit pearl or eclipse shard a day; both already drop from creatures. None of this was felt in play.

## 4. Proof

- `tools/road_check.py` (in `check.py`): every item a step asks for is obtainable by that step's stage, and with a realm's sources removed (shops aside) its road item is out of reach.
- `RoadTest` (GameTest): the order of the steps, the refused and accepted attunement, one-time crossing rewards, the daily tithe in the four realms, the Seraph offering and the gate recipe.

## 5. Weak points and next
- Not played: titles, chat timing, the Journal chapter's length on screen, whether 10 to 12 kills a day is right.
- Frostgold and spirit iron are still a side path: nothing later asks for them.
- The End and the Nether have no story steps or merchants; their pull is the boss and the tithe.
- Realm-exclusive arts or doctrines would give the Limiar and Gehena a stronger identity; that is a separate, larger pass.
- Sovereigns ask for an Eye of Ender; their dais chest and some shops give eyes or powder, so the Nether step is advice more than a wall there.
