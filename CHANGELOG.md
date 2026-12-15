# Changelog

Entries mark each change as **implemented** (code and data exist), **verified** (covered by the GameTest or seen in a client capture) or **pending** (designed, not yet done).

## 0.3.0 (alpha)

### Presentation and integration

- Responsive Grimoire and Codex with a shared dusk frame, lateral shortcuts, arrow navigation, independent reading scroll and four original vampire landscapes. Journey now describes the current key and gate requirements.
- Replaced the Grimoire wordmark with the sworn house name. Fixed stained glass behind each pact’s Blood Web keeps movable links distinct. The web enforces frame clearance through zoom and switches to dots in the overview.
- Smaller talent icons, separated Blood Web forks, compact distant nodes, F overview and R reset. Save IDs and prerequisites are unchanged.
- Art Library now measures its scroll range and clears stale selections. Blood Cathedral, Vesper City, Hunter Village and Fang Hold received new detailing. See [handoff](docs/COORDENACAO.md) and [screenshots](docs/GALLERY.md).
- The following sections record earlier development milestones. The current pack has 19 biome definitions and 34 structure templates. See TESTING for remaining validation.

### Progression
- Implemented, verified by GameTest: stage II now needs 20 renown and one Trial boss; stage III needs 50 renown and the three Sovereigns. Characters created before 0.3 keep the stage their renown had earned (`legacy`).
- Implemented, verified by GameTest: the Pilgrim Key attunes with Vharn's Cinder Heart in the Nether and Nyx's Void Eye in the End instead of Blaze Powder and Chorus Fruit.
- Implemented, verified by GameTest: Blood Level 1–100 from kills (experience scales with the victim's health) and the Blood Web, a 169-node passive constellation in six spokes with six keystones. Key J.

### Bloodlines
- Implemented, verified by GameTest: twelve bloodlines, four per pact, sworn with an Oath item after binding a pact. Each has a passive kit, a set bonus, an armour set in five tiers and a signature weapon with an art.
- Implemented: the Grimoire shows the bloodline's own book art once it exists; forms may use a `form_<line>` rig and the Moonhowl, Bloodmaw and Draugr forms change size.

### Gear
- Implemented, verified by GameTest: five tiers (Initiate, Adept, Ascendant, Exalted, Eternal) for all twelve sets; Exalted needs Gehenite, Eternal needs Primordial Cores.
- Implemented, verified by GameTest: runes and sockets. Sixteen runes, the Runeforge, visible socket gems on the item.
- Implemented: the Armory, 22 weapons any pact can use: scythes, bows, crossbows, a repeating crossbow, scatterguns, pistols that pair across both hands, shields with block effects. Pending: sprites, models and recipes.
- Implemented: capes on Ascendant and higher chestplates. Pending: cape textures.

### Bosses
- Implemented, verified in a client capture: nine bosses on one entity type with their own rigs and attack clips: the Hollow Seraph, three elders, three trials, Vharn and Nyx. Every attack is telegraphed on the ground. Fixed difficulty per boss; health above 1024 is modelled as damage resolve.
- Implemented: elders hunt a player at −60 standing; structures can wake a boss with a `noctis_lair_<kind>` marker.
- Implemented: emissive glow pass for bosses. Pending: glow textures.

### World and systems
- Implemented, verified by GameTest: the Veil (Exposure from feeding or changing before witnesses, hunting parties, the Inquisitor), thralls, the Blood Moon, fourteen rites at the Pact Altar.
- Implemented, verified by GameTest: Blood Basin, Blood Press automation into a container, Bloodrose farming, Howl Stone, Bounty Board, Warding Lantern, Coffin.
- Implemented: three faction guide books (Codex) with chapters, recipes and rites; eighteen advancements.
- Implemented: decoration blocks for every bloodline (glass, panes, lanterns, banners, masonry, stairs, slabs, walls, furniture with seats). Pending: art and recipes in progress.
- Gehena biome definitions and bloodline templates are present. Natural placement still needs wider sampling.
