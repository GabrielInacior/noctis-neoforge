# Item icons: vanilla craft (Epic 3)

Status legend: **Implemented** = in the repository and run; **Observed** = judged by eye in contact sheets next to vanilla, not in the game; **Measured** = `tools/icon_metric.py`; **To test** = needs the client.

## Direction

The owner's words (16/12/2026): the icons suffer the same problem the blocks had, "density". The block epic taught that Minecraft's textures are clean: noise and thick pixels do not help, craft does ([BLOCK_TEXTURES.md](BLOCK_TEXTURES.md)). So nothing here adds speckle. Icons are improved by design: a strong silhouette, one light from the top left, a short ramp per material, outline only where vanilla has one, purposeful details. Earlier feedback is kept: same footprint as the matching vanilla item, symmetric swords, never a recolour.

## What the audit found (Observed, Measured)

Inventory: 1,068 PNGs in `textures/item` (not 1,600): 267 socket overlays, 260 armour pieces (13 bloodlines x 5 tiers x 4), 132 rune icons, 86 spawn eggs, 65 tiered blades, 20 books, 238 others (weapons, gems, ingots, charms, potions, plants, block items). Almost all are generated from tools, not hand-painted PNGs: `sprites.py` and `regalia.py` (blades and armour, then overwritten), `gear_tiers.py` (armour, final), `gaps_art.py`, `curios.py`, `icons_items.py`, `icons_pass.py`, `eggs.py`, `ui_lines.py`, `alchemy.py`, `survival.py`.

What was weak was **sameness, not noise**. Cleanliness was already inside or cleaner than vanilla (iso, coh, chk below). The three real problems:

1. **The 60 blades of the twelve sword lines were the vanilla iron sword recoloured** (`regalia.blade_icon` painted vanilla's mask). Tiers 0, 1 and 2 of a line also shared one silhouette.
2. **The armour of the twelve older lines shared one set of half maps per tier**: only the palette and a 2x3 emblem differed, and both sides were lit alike (mirrored), so no piece had a lit side. Light direction was far from vanilla's (leggings 0.14 against 0.39).
3. **Nine rings were one icon in nine colours** (a tilted band with a stone), and five belts were one strap with one buckle.

Everything else judged in the sheets at 5x and 1x next to vanilla (books, gems, ingots, charms, potions, plants, runes, spawn eggs, the unique weapons, bows and guns) is at a comparable craft: clean, outlined as vanilla's, 6 to 12 tones.

## Metrics (Measured)

`python tools/icon_metric.py [--src now|DIR] [--family sword ...]`. All on luminance of the opaque pixels (transparent ignored, nothing wraps). iso = share of pixels that differ by more than 6 from all opaque neighbours (speckle), coh = share in a same-tone cluster of 3 or more, chk = checkerboard 2x2 windows, tones = colours of 3 px or more, light = correlation of luminance with "up and left" (vanilla lights from the top left), area = opaque pixels. "p25 / median / p75". Vanilla = the 16x16 item sprites of the dev jar (784), taken per family (swords: wooden to netherite and copper, n 7; armour: leather, chainmail, iron, gold, diamond, netherite, copper, n 7 per piece). Vanilla families are small samples; read the medians, not the tails. Before = the tree at HEAD, after = now.

| family | | iso | coh | chk | tones | area | light |
|---|---|---|---|---|---|---|---|
| sword (65) | vanilla | 0.63 | 0.30 | 0.07 | 7 | 84 | 0.21 |
| | before | 0.63 | 0.30 | 0.16 | 9 | 84 | 0.26 |
| | after | 0.58 | 0.20 | 0.02 | 11 | 90 | 0.16 |
| helmet (65) | vanilla | 0.14 | 0.81 | 0.00 | 6 | 78 | 0.39 |
| | before | 0.16 | 0.72 | 0.00 | 8 | 94 | 0.26 |
| | after (pass 1) | 0.16 | 0.73 | 0.00 | 9 | 98 | 0.35 |
| | after (pass 2) | 0.17 | 0.71 | 0.00 | 8 | 84 | 0.30 |
| | after (polish) | 0.19 | 0.67 | 0.00 | 8 | 86 | 0.28 |
| chestplate (65) | vanilla | 0.20 | 0.76 | 0.00 | 7 | 138 | 0.08 |
| | before | 0.12 | 0.82 | 0.00 | 8 | 150 | 0.08 |
| | after (pass 1) | 0.12 | 0.82 | 0.00 | 9 | 150 | 0.24 |
| | after (pass 2) | 0.18 | 0.71 | 0.01 | 9 | 146 | 0.27 |
| | after (polish) | 0.19 | 0.70 | 0.01 | 9 | 146 | 0.27 |
| leggings (65) | vanilla | 0.05 | 0.86 | 0.00 | 6 | 104 | 0.39 |
| | before | 0.07 | 0.86 | 0.00 | 6 | 100 | 0.14 |
| | after (pass 1) | 0.04 | 0.79 | 0.00 | 8 | 100 | 0.31 |
| | after (pass 2) | 0.08 | 0.80 | 0.00 | 8 | 102 | 0.31 |
| | after (polish) | 0.16 | 0.71 | 0.00 | 8 | 100 | 0.29 |
| boots (65) | vanilla | 0.17 | 0.76 | 0.02 | 6 | 88 | 0.14 |
| | before | 0.15 | 0.61 | 0.00 | 5 | 82 | 0.06 |
| | after (pass 1) | 0.10 | 0.68 | 0.00 | 6 | 82 | 0.17 |
| | after (pass 2) | 0.15 | 0.65 | 0.00 | 6 | 76 | 0.17 |
| | after (polish) | 0.11 | 0.78 | 0.00 | 6 | 92 | 0.18 |

Reading: speckle and cluster coherence were already inside vanilla's range; they stay there (iso 0.04 to 0.16, coh 0.68 to 0.82 for armour). What moved is the **light direction** of the armour (helmet 0.26 to 0.35, leggings 0.14 to 0.31, boots 0.06 to 0.17, vanilla 0.39, 0.39, 0.14) and the **checkerboard share of blades** (0.16 to 0.02: the old vanilla clone stepped tones in a dither on its diagonals). Not met: the chestplate light is now 0.24 against vanilla's 0.08 (vanilla's iron plate is lit evenly, ours has the lit edge on purpose); tones per blade are 11 against 7 because three materials each carry 3 to 5 tones, and coherence of the diagonal blades is 0.20 against 0.30. Silhouette identity is not a number in this tool; it is counted by identical alpha masks over the 325 helmet, chestplate, leggings, boots and blade icons: 28 distinct silhouettes before (315 icons shared one with another: blades 62 of 65, helmets 60, chestplates 63, leggings 65, boots 65) and 115 distinct after pass 1 (232 shared). **After pass 2 every slot has 65 distinct silhouettes in 65 pieces** (12 lines + the Hold x 5 tiers: helmet 65/65, chestplate 65/65, leggings 65/65, boots 65/65, no collision; blades 60/60 plus the Hold's axes). Pass 2 also brought the armour footprint back toward vanilla: helmet area 84 (was 98; vanilla 78), chestplate 146 (150; 138), leggings 102 (100; 104), boots 76 (82; 88).

## Method

For each family: a contact sheet of ours next to the six closest vanilla items at 5x and 1x, a written list of what is weaker, the metric, a prototype of a few icons, then the generator. All sheets are in `docs/gallery/icons-density-*.png`.

Design rules that came out of the sheets: one light from the top left; steel 3 pixels across (lit edge 5, ridge 3, shade 4); guard and grip 3 to 4 tones; the outline is added by the code around the whole silhouette, one step lighter on the lit sides, never inside a hole; a silhouette is symmetric in code (coordinates `a` along the sword, `c` across, `c` to `-c`), so a sword cannot come out lopsided; tier details are cells that exist from a tier on, so the silhouette itself grows.

## Done

### 1. Swords: one silhouette per bloodline (Implemented, Observed, Measured) `tools/blades.py`

60 blade icons (12 lines x 5 tiers) on the vanilla sword's footprint (diagonal corner to corner, 1 to 3 pixels of steel; a few teeth and the broad and leaf blades excepted, area 67 to 100 against 84). The Hold keeps its greataxe (`lineage.py`).

| line | silhouette |
|---|---|
| Vesper | estoc: a two pixel needle, a bar with an anchor drop and upswept tips |
| Strigoi | falchion with hooked quillons and a disc pommel |
| Lilin | dagger-sword with a diamond ring guard |
| Draugr | broadsword: five pixels at the forte, a heavy bar |
| Frost | leaf blade: swells into an ice spearhead, a short bar |
| Moonhowl | crescent horns sweeping toward the tip |
| Bloodmaw | chopper with a flat end, iron blade and a blooded fuller |
| Thornhide | thorn blade: alternating barbs, a leaf guard, a vine grip |
| Dawn | bar, a second bar and a solid sun diamond at the cross |
| Gunwarden | cutlass with a long knuckle bow |
| Arcanum | slender blade with a dotted rune fuller and a floating pommel gem |
| Nightblade | sai: forked prongs curving toward the tip |

Tiers: Initiate dark iron and a bare hilt (bar and pommel smaller), Adept the set steel and the full guard, Ascendant a gilt guard, a gem at the cross and a gilt pommel cap, Exalted the fuller burns with the pact gem and the guard grows, Eternal pale gold, a longer winged guard. No two of the 60 share a silhouette (checked by alpha mask). The socket overlays of the blades are placed again on the new drawings (`socket_<line>_blade_0..2`, three spots opaque in all five tiers). Held 3D models and item JSONs are untouched.

Sheet: `docs/gallery/icons-density-swords.png` (before | after | vanilla).

### 2. Armour: light, rim, and (pass 2) one silhouette per line, per tier and per piece (Implemented, Observed, Measured) `tools/gear_tiers.py`, `tools/armour_sets.py`

260 icons regenerated (all 13 lines, all tiers, all four pieces). Pass 1 only changed the light and a few helmet cells and the owner found it almost identical to before; pass 2 redraws the pieces.

- **Light** (pass 1, kept): the mirrored right half steps every ramp letter one tone down, its outermost cell two; a rim on the lit up and left edges and a core shadow on the down and right edges, only on parts at least three cells thick. No tone is added.
- **Own drawings** (`tools/armour_sets.py`, `SETS[line][piece][tier]`): each of the twelve older lines draws its own half maps for helmet (4 x 9), chestplate (6 x 11), leggings (4 x 10) and boots (4 x 8) in five tiers, 240 maps. The renderer (`gear_tiers.own`) mirrors them (a row already twice as wide is kept as it stands, used for the Gunwarden's diagonal bandolier), shades, outlines and places them. New material letters for the sets: fur `f g h i`, bone `m n o`, steel `q r s v`, leather `y Y z`.
- **The ladder** every line follows: 0 Initiate plain cloth or leather, little mass (short boots and hem, no cheek guards); 1 Adept straps and a small pauldron; 2 Ascendant plates, bigger pauldrons, a flared boot cuff, gilt; 3 Exalted heavy plate, spikes or horns, the pact gem, a cape where the line has one; 4 Eternal the ornate gilded piece with the line's own crest. Three tier ladders are code, so the same rule holds in every line: the cheek guards of the helmet grow from nothing to a full chin plate (`CHIN_ROW`), the waistband of the leggings grows from 3 to 5 rows and a tabard strip hangs between the legs on tiers 2 to 4 (`FAULD`, `TAB`; the legs always reach the bottom), the boot cuff folds out more with the tier (`BOOT_TOP`, `shape_boots`) and the two boots are joined at the sole.
- **The lines** (the silhouette each is built on):

| line | helmet | chestplate | leggings | boots | tier 4 crest |
|---|---|---|---|---|---|
| Vesper | bat ears, wing tips | frock coat: standing collar, waist, split tails | tail-coat hem | riding boots, folded cuff | bat-wing crown around a gem |
| Strigoi | tall pointed ears, a forehead eye | hunched, spines on the shoulders, ragged hem | tattered cuffs | clawed toes | the eye in a gold frame |
| Lilin | veiled hood, circlet | robe: sloping shoulders that widen with the tier into a bell | long robe | curled slippers | a floating rune halo |
| Draugr | a bone skull face, teeth | ribcage in bone, skull pauldrons, ragged hem | bone knees | bone sabatons | horned skull crown |
| Frostfang | pelt hood, fur ruff | white fur mantle that wraps the neck | fur chaps | fur-cuffed boots | ice crown of unequal icicles |
| Moonhowl | wolf hood with a moon pearl | ruff and a ragged cloak behind the arm | loincloth strips | paws | crescent horns |
| Bloodmaw | curved horns, jaw | bare hide with claw scars, spiked pauldrons, hide-strip hem | tassets with spikes | spiked, claw toe | horn crest |
| Thornhide | bark mask under an antler rack | bark plates, vine strap, leaf collar and fringe | leaf fringe | leaf cuffs | great antlers, gold |
| Dawn | closed great helm with a cross visor | tall gorget between round pauldrons, a tabard that hangs below the belt | tasset plates over a tabard | pointed sabatons | ray crown |
| Gunwarden | tricorn with a brim | long coat, flat epaulettes, a diagonal bandolier of shells, coat tails | coat tails | raised-heel tall boots | feathered tricorn |
| Arcanum | tall pointed hood | robe: high round rune collar, wide sleeves, sash, scalloped hem | robe hem | wrapped slippers | star-gem hood |
| Nightblade | hood over a masked face, glowing eyes | hooded cloak: a hood peak, sloping shoulders, ragged cape | slim wrapped legs, a trailing sash | soft wrapped boots | a crown of blades |

- **Silhouette identity** (alpha masks of the final icons): every slot has 65 distinct silhouettes in 65 pieces. This needed two things besides hand edits: a profile per line for leggings and boots (`LEG_PROFILE`, `BOOT_FOOT` in `armour_sets.py`; a leggings hem row and a foot are chosen so that each line's hem or foot differs) and the three tier ladders above. A hole of one cell between two filled cells is filled by the outline, so it does not count as a silhouette difference; only real offsets were used.
- **Footprint**: no piece is larger than vanilla's bounding box (helmet 10 x 10, chestplate 14 x 13, leggings 10 x 12, boots 14 x 10); the median areas moved toward vanilla (see the table).
- Socket overlays are placed again on the final drawings of every line (`write_sockets`). The Hold keeps its own maps and letters (`BJORN`), but now also uses the leggings and boots profile so it differs from the other lines.

Sheets: `docs/gallery/icons-density-armour.png` (before | after | vanilla, six lines), one per bloodline `docs/gallery/icons-density-armour-<line>.png` (5 tiers x 4 pieces next to vanilla leather, chainmail, iron, gold, diamond, netherite at 6x) and one per slot `docs/gallery/icons-density-armour-slot-<piece>.png` (13 lines x 5 tiers).

#### Polish pass (Implemented, Observed, Measured) after the owner's review of pass 2

- **Boots are a joined pair**: the soles of the two boots run on to the middle (rows 6 and 7), where the two dark seams touch, so the pair reads as one pair of feet as in vanilla's icon (measured: vanilla's iron boots keep a 2 px gap between the shafts; ours keep the same gap above the sole and touch only at the sole, which is what the review asked for). The shaft is taller (the boot only starts one row lower on the Initiate) and the cuff folds out more with the tier (`BOOT_TOP`, `shape_boots`). Area 92 against vanilla's 88 (was 76). Foot options per row were reworked (`FOOT_ROW`) so the 65 pairs stay distinct.
- **Leggings keep their length**: the waistband grows only from 3 to 5 rows (`FAULD`), the legs part from row 3 or 4 down and reach the bottom of the box on every tier, with a 2 px gap as in vanilla. The tier ladder is now a tabard strip that hangs between the legs on tiers 2 to 4 (`TAB`, rows 4, 5 and 6) instead of a longer skirt. No leggings map carries a gem any more (two gem cells over an opening read as a face on the Vesper Eternal): the Exalted and Eternal get a gilded knee plate instead.
- **Helmets are never squat**: every helmet is 8 filled rows high where the crest is not drawn (a cheek flap on row 8 fills it), 10 x 10 with the outline; the chin guard ladder is now 1 cell, 2, a narrower middle chin, 3, a full bevor (`CHIN_ROW`). Dawn tiers 0 and 1 got a one-cell plume.
- **Shading**: the lit and shadow edges are now set on parts two cells thick (before three), which models the small pieces; the rest is unchanged. Thornhide tiers 3 and 4, Frostfang leggings and the Moonhowl cloak were redrawn with a few clean tufts or strips instead of fur and bark texture. Arcanum chestplate is now an hourglass robe (sleeves that stop short, sash, flared hem) with a rune collar and an open front panel; Lilin chestplate is a sloping gown that narrows to the bodice.
- Still 65/65 distinct silhouettes in every slot (helmet, chestplate, leggings, boots). Sheets regenerated: `docs/gallery/icons-density-armour-<line>.png` (13), `icons-density-armour-slot-<piece>.png` (4), `icons-density-armour.png`.

### 3. Rings and belts (Implemented, Observed) `tools/trinkets.py`

Nine rings with their own setting: garnet_signet (square seal plate), kings_signet (crown), sanguine_signet (teardrop between claws), iolite_ring (octagon in prongs), silver_seal_ring (seal disc with a cross), veil_silver_ring (trefoil of three stones), cinder_opal_band (wide band with a flat opal), vermilion_band (two interlocked bands), howlers_band (crescent inlay). crimson_cincture got two hanging tails and pelt_girdle a fur fringe and a pelt tail. Pass 2 redrew the other three belts from scratch with their own palettes and silhouettes: blaze_sash (a flame-edged cloth sash, a knot and two fringed tails), gehenite_girdle (black iron lames with silver rims around a faceted violet gem), bandolier_belt (a diagonal leather strap with four brass shells). Sheet: `docs/gallery/icons-density-trinkets.png`.

### 4. Spawn eggs: vanilla 26.1's portrait eggs (Implemented, Observed, Measured) `tools/eggs.py`, `tools/egg_portraits.py`

**Finding that changes the brief.** The 26.1 vanilla eggs (87 in the dev jar) are no longer the old speckled egg with two colours. Every one is an oval (12 x 14, rows 1..14, the wider 14 x 16 oval for the ghast, slime and magma cube) that holds a small portrait of the creature: a face, a hat brim or ears that stick out of the oval (witch, wolf, cow horns), a body colour band (zombie: skin, shirt, trousers). The outline is one pixel in the darkest tone of whatever it surrounds (lit one step on the upper left, darkest on the lower right), the light comes from the upper left and a little of the creature's skin texture shows in the shell (3 to 5 mid tones). The two-colour speckle layout the task described is the pre-1.21 style, so the eggs follow the portrait style, not the speckle one. Our old template (one oval, one face with the same mouth band, a few spot layouts) was a recognisable egg but not that style.

- **Template** (`egg_portraits.py`): the vanilla oval mask (identical row spans to pig, zombie, skeleton, creeper, villager) and the big oval (ghast, slime) for the ten bosses; a tone ramp per colour (`ramp()`: light, base, mid, dark, outline lit, outline shade, darker tones more saturated as in vanilla's pig ramp ffb9b5 f19e98 e6716f c6615a a64b4b 914040); outline 0.52 and 0.42 of the colour's value (measured on pig, zombie, skeleton: 0.4 to 0.7); five light zones by the diagonal position (rim, lit, base, shade, dark); skin texture strokes of two cells from a hash of the id, never on the rim.
- **16 portrait archetypes**, each drawn from a few primitives: ghoul (bare undead face: brow, eyes, nose, mouth, collar or cap), skull (sockets, nose notch, teeth, hood or helm), hood (cloth over a dark opening with eyes, robe and trim, optional beak, brim, flame, twigs), helm (visor slit, cheek plates, crest, plume, horns, gorget), hound (ears out of the oval, lighter snout, nose, fangs, scar, crown), bat (wings out of the oval), wraith (hollow bright eyes, open mouth, ragged hem), spider (eyes, fangs, legs out of the oval; scorpion and beetle variants), golem (brow, square glowing eyes, grille mouth, cracks, horns, core), fish (angler lure, manta wings, toad, leech maw), vamp (slicked hair, red eyes, fangs, high collar, crown or thorns), wisp, beetle, crystal, moth, bird (crow, harpy, heron). `SPEC` gives each of the 77 creatures an archetype, its two identity colours, a glow colour and options (so the portrait is a drawing of its own, not a recolour), `FOLK` the nine factions (a villager-style face under the faction's headgear: bat-collar hair, fur hood, sun helm, thorn crown, veil, horns, wolf ears, cowl, horned helm with beard; the tunic is the faction colour), and ten boss portraits (seraph halo and feathers, countess crown, Hrodulf frosted wolf king, Aldric gold crested helm, Gorged One maw, Fenrath, Kael hat and mask with one lit eye, Vharn horned demon, Nyx hood and crescent, Bjarnulf horned jarl).
- Colours: the identity colours are the creature's own (the two main tones of its entity texture as the earlier script read them, tidied by hand where the texture was muddy) and the glow is the mod's registered egg colour (`Fiends.java`, `Dread.java`, `Eggs.java`).
- Metric (egg family, p25 / median / p75, vanilla n 87, before n 86, after n 86): iso 0.28 / 0.10 / 0.17, coherence 0.59 / 0.82 / 0.74, tones 12 / 9 / 13, area 148 / 134 / 138, light 0.215 / 0.324 / 0.224, rim -52 / -61 / -57. Tones, light and the dark outline moved to vanilla's values; our coherence (0.74) and speckle (0.17) are still cleaner than vanilla's (0.59, 0.28), which is texture detail vanilla keeps from the creature skins.
- Not done: the eggs were judged at 8x and in a 1x row next to vanilla (`docs/gallery/icons-density-eggs.png`, vanilla row on top, all 86 labelled below); not seen in the client. Several portraits are siblings (the four hounds, the three birds, the ghouls, the wraiths are told apart by colour, crest or ears and by 2 or 3 cells of the face, not by silhouette). The seraph and the glass heron are the least convincing. The wider vanilla egg is used for the bosses only; vanilla uses it for big creatures (the Clot Golem and the Plague Hulk could take it).

### 5. Signature weapons on vanilla's footprint (Implemented, Observed, Measured) `tools/weapons.py`

The unique weapons were drawn corner to corner (median area 101 against vanilla's 60 for axes, hoes, pickaxes; the vanilla sword is 84, the mace 99, the crossbow 116). 34 icons are redrawn (the stairstep handle of the iron hoe: dark left edge, lit centre, darkest right edge, three cells wide; a small head; outline made by the code) and the socket overlays of these items (one to three each, 20 items) are placed again on the new drawings:

| item | drawing | area before / after |
|---|---|---|
| crimson_scythe, reaper_scythe, sanguine_scythe, gehenite_reaper, last_night | five blades on one snath: smooth crescent, long straight blade with a back spur, thin crescent with three hanging teeth, broad violet blade with a rising horn and a burning edge, slim moonlit crescent with a gem at its root | 88 to 102 / 88 to 99 |
| carrion_sickle | a short bone-bound sickle with a hooked rotten blade | 117 / 70 |
| ripper_cleaver | a square cleaver blade on a short grip | 99 / 81 |
| twin_kukris | two daggers crossed in an X (one readable pair, each with a gold guard) | 122 / 102 |
| grave_greatsword | pewter blade, blood-red rune line, horned guard, bone grip (the sword's diagonal and width) | 104 / 94 |
| hemomancer_staff, thornroot_staff | a rose gem in four iron claws; a green stone in root fingers | 105, 112 / 67, 60 |
| moonclaw | a crescent moon blade on a short haft (was a gauntlet that read as a crown or a bucket) | 85 |
| flintlock_pistol, silver_flintlock, ember_pistol, pepperbox_revolver | a pistol each: long iron barrel with a hammer; fat silver barrel with gold bands; orange vents; a block of barrel ends | 109 to 126 / 87 to 91 |
| double_barrel, dragonmouth, blunderbuss | a straight stock and two stacked barrels; a stock and a barrel that opens into a flaming dragon maw; a flared brass trumpet | 116, 96, 101 / 91, 88, 77 |
| eclipse_handcannon | a short fat violet barrel with gold bands and a gem on the receiver | 129 / 94 |
| hunters_crossbow, gehenite_arbalest, repeating_crossbow | vanilla's layout: the limb across the upper left, the stock down to the right; a taller arc and a gem on the arbalest, a box magazine and a gear on the repeater; the six frames of each (standby, three pulling stages, arrow, firework) draw the string back to the stock and load a bolt or a rocket | 148 to 167 / 108 to 125 |

Weapon family, p25 / median / p75: area 91 / 101 / 114 before, 83 / 90 / 94 after (vanilla 53 / 60 / 69 for the small tools; the large vanilla tools are the sword 84, the mace 99, the crossbow 116); isolated pixels 0.49 to 0.42 (vanilla 0.60); checkerboard 0.012 to 0.000. The bows (yew_longbow, bone_recurve, starfall_bow, gehenite_warbow, area 85 to 94 against the bow's 70), moonhowl_glaive, sunlance, silver_brand and skullsplitter (72 to 90) stay as they were: they already sit on vanilla's diagonal. Pull stages of the bows were not touched. Sheet: `docs/gallery/icons-density-weapons.png` (vanilla row on top, then each item old | new).

### 6. Gems, books and brooches (Implemented, Observed, Measured) `tools/gems_icons.py`

By eye on sheets at 1x and 8x next to vanilla the books and most gems of the mod turned out to be as good as vanilla's (the owner's complaint is mostly about a few). Redrawn: **gems** bloodstone, iolite, hemolite, nyx_tear as a cut by vanilla's rule (an 11 x 13 shape mask, a tone from the diagonal position, a lighter table, a lit edge on the upper left, a shaded edge on the lower right, one white glint; outline by the code); **codexes**: codex_vesper (an upright oxblood tome with a spine, parchment edges, a buckled strap and a gold emblem) and codex_frost (an open book with rune lines), so the three codexes (dawn kept) have three different silhouettes and not one vanilla book in three colours; **brooches**: bloodrose_clasp (a rose with leaves on a gold pin bar), wither_rose_pin (a dark rose on a silver pin), umbral_quartz_clasp (a crystal in a silver bracket), moon_tooth_brooch (a crescent with a hanging tooth). These four were one icon (a stone on a long diagonal needle). sunburst_pin (a one pixel diagonal) is now a sun brooch (gold disc, an opal core, eight rays, 108 px).
Numbers (p25 / median / p75): gem tones 6 / 6 / 7 before and after (vanilla 7 / 7 / 9), light 0.347 to 0.361 (0.286), area unchanged (109, vanilla 120); charm area 62 / 82 / 113 to 88 / 105 / 118 (vanilla 89 / 104 / 122), tones 7 to 9 (8); book area 170 to 174 (vanilla 152), tones 12 (9). Sheets: `docs/gallery/icons-density-books.png`, `-gems.png`, `-charms.png` (vanilla row on top, then old | new).
Not done: the rest of the gems and materials (cinnabar, umbral_quartz, eclipse_shard, spiritstone, saltpetre, grave_dust, nuggets, pelts, bones, fangs, dusts), the oath scrolls and medallions, grimorio, sigil_tome, the other charms, keys and seals, and `frost_moon` / `dawn_sun` / `vesper_moon` / `vesper_chalice` (one tile in four colours) were judged comparable by eye and left as they are. The vesper emblem reads as a crown as much as a bat.

## Not done, or not good enough (honest)

- **Armour craft is not at vanilla's level yet**, even though the silhouettes are all different: the maps are small and the shading is the automatic relight, so many pieces have a flat colour field with a few trim cells; fur and bark read as noise at 1x in a few tiers (Thornhide tiers 3 and 4, Frostfang leggings, Moonhowl cloak); (fixed in the polish pass: the leggings keep their length, the boots are a joined pair of 92 px) the shading is still the automatic relight, only thinner parts are now modelled, so some cloth tier 0 pieces are still flat; some distinctions are a cell or two and will be hard to see in the inventory at 1x.
- Boots of tier 0 are 62 to 70 pixels against vanilla leather's 50 and iron's 88 (short on purpose).
- Arcanum chestplate is a wide barrel at tier 0 (12 px) and the hourglass reads only from tier 1; Lilin tier 0 is a plain gown. Helmets are 86 px against vanilla's 78 and a cell or two wider than vanilla's 10 x 9 bbox in height (10 x 10).
- The three new belts are first drawings: the blaze_sash band is a heavy block, the bandolier strap is thin.
- **Chestplate light 0.24 against vanilla 0.08** and **leggings 0.31 against 0.39**: the relight is not tuned per piece.
- Blade tones 11 against 7 and coherence 0.20 against 0.30 (diagonal strips are 4-connected only at the corners, the metric penalises them for vanilla too: its swords are 0.30).
- Done in pass 3 (sections 4 to 6): spawn eggs, signature weapons, four gems, two codexes, four brooches, `moonclaw`, `sunburst_pin`. Still not touched: the seed icons are loose dots (as vanilla's seeds), the bows, potions, plants, runes, ingots, most gems and materials, the oath scrolls.
- Observed only in sheets. Nothing was seen in the client.

## Fifth pass (16/12/2026) (Implemented, Observed on sheets, Measured)

Books use the vanilla `book` footprint and the oath scrolls the vanilla `paper` footprint (oaths are paper items that swear a bloodline). `tools/icons_pass5.py` redraws 51 icons by hand: books, 13 oath scrolls, gems, vials and oils, ingots, upgrade templates, crowns, pilgrim_key and charms (list and metrics in CHANGELOG.md). Sheets: `docs/gallery/icons-pass5-*.png` (vanilla row, ours, black silhouette, 1x). Still weak: the 132 rune icons share one rounded-square silhouette; the upgrade templates read as plaques, not the vanilla template card; plants are noisier than vanilla; shields are 32x32 entity textures and were not touched; sigil_tome was left alone because the socket overlays depend on it. Not seen in the client.

## Tools and order

`tools/blades.py`, `tools/gear_tiers.py`, `tools/trinkets.py`, `tools/weapons.py` and `tools/gems_icons.py` run in `tools/generate.py` in this order, after `regalia.py` (which wrote the vanilla clones and the old sockets) and `gaps.py`: `... icons_pass.py, gear_tiers.py, blades.py, gaps.py, trinkets.py, weapons.py, gems_icons.py, accessory_rigs.py`. `tools/eggs.py` (with `tools/egg_portraits.py`) is run by hand whenever the creature list changes, as before. Each writes only icons (`textures/item`), is deterministic and idempotent (run twice, the item folder hashes the same). `python tools/gear_tiers.py [line ...] [--out=DIR] [--sheet=FILE]`, `python tools/blades.py [line ...] [--out=DIR] [--sheet=FILE]`, `python tools/trinkets.py`, `python tools/icon_metric.py`. `python tools/check.py` passes.

## What to check in game (To test)

See "Item icon pass" in [TESTING.md](TESTING.md) (spots 12 to 17 are the pass 3 items): the hotbar and the inventory grid (does a sword read as a sword at 1x, are two lines told apart at a glance, is anything bigger than vanilla's sword in the slot), the socket overlays on the new blades and armour, and the ring and belt icons next to the curios screen.

## Final pass (16/12/2026) (Implemented, Observed on sheets, Measured)

- Armour: `gear_tiers.py` shades chestplates symmetrically (`sym_light`), icon_metric `light` 0.27 to 0.19 (vanilla 0.08); thornhide exalted and eternal helmets drop the alternating-pixel antlers. Tier ladder unchanged (cloth or leather, reinforced, mail, plate, ornate).
- `tools/icons_final.py`: frost_moon (crescent), dawn_sun (eight rays), vesper_moon (bat), vesper_chalice (goblet) replace the one medallion in four colours (they were the one true recolour in the alpha-silhouette scan). `weapons.py`: double_barrel with grip, guard and its own stock.
- Scan: 35 silhouette groups, the rest are vanilla-style (eggs, doors, seeds, ingots, templates, runes, scrolls, flasks). Still weak: exalted and eternal bjorn blades (38 px apart), the rune tiles and oath scrolls vary by glyph only, grave_greatsword pommel, glass_heron and hollow_seraph eggs unchanged. Sheets `docs/gallery/icons-density-final-{armour,items}.png`. To check in game: the four lancet icons in hand and in the inventory, chestplates on grey.

Pass 6 (17/12/2026): `tools/runes6.py` gives each of the 33 runes its own silhouette (132 icons); `tools/icons_pass6.py` redraws the 4 smithing templates, 5 herb seeds, 5 brews and 2 gems with distinct shapes. Sheets: `docs/gallery/icons-pass6-*.png`. Brews are still bulkier than vanilla bottles; eggs, oaths and ingots were left on purpose (see CHANGELOG).

Pass 7 (17/12/2026): brews at vanilla bottle size (`tools/icons_pass7.py`), rings, sigils and charms with their own silhouettes, eggs with a light mottle (`tools/eggs_art.py`). Sheets: `docs/gallery/icons-pass7-*.png`.
