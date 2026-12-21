# Mobs 17: texturing of the enemies (20/12/2026)

Owner request: "texturization must also cover the enemies, they are badly textured, very smooth." This page holds the diagnosis with numbers, what changed
per family, what was seen in the game before and after, and what is still weak. Status words: **implemented** (in the commit), **observed** (seen in the
real client or on a rendered sheet), **inferred** (from numbers only), **to test** (not yet seen).

## 1. Diagnosis

### 1.1 How it was measured

* In the game: `src/preview/java/br/noctis/MobsShowcase.java` (preview only, never in the JAR) lines up vanilla zombie, skeleton, husk, pillager, wolf and piglin
  beside Noctis creatures at the same scale and lighting on flat ground (`-PnoctisPreview -PnoctisShowcase=mobs`, env `NOCTIS_MOBS=ref,fiends,bosses,npcs,minions,clans`).
* On the atlas: `python tools/mob17_metrics.py BEFORE AFTER` (painted texels only, a 512 skin is read on its 256 grid):
  `tones` distinct colours, `flat` share of fully painted 3x3 windows whose luminance range is 4 or less, `edge` mean luminance step between neighbouring texels,
  `strong` share of neighbour pairs with a step of 5 or more.
* Vanilla yardsticks (client jar textures, read only): zombie, skeleton, husk, piglin, pillager, villager have 11 to 39 colours, `edge` 8.6 to 18.5,
  `strong` 0.4 to 0.7 and `flat` 0.00 to 0.16 (zombie 0.04, skeleton 0.00, pillager 0.11, witch 0.16, iron golem 0.11).

### 1.2 What the numbers say (observed)

| Group | skins | tones | flat | edge | strong |
|---|---|---|---|---|---|
| vanilla humanoids | 6 | 11 to 39 | 0.00 to 0.16 | 8.6 to 18.5 | 0.4 to 0.7 |
| bosses | 19 | 266 | 0.026 | 23.4 | 0.69 |
| fiends | 72 | 162 | 0.024 | 20.9 | 0.67 |
| townsfolk | 66 | 241 | 0.070 | 15.4 | 0.57 |
| clan guards, kings, house guards | 15 | 204 | 0.002 | 9.5 | 0.64 |

**The skins are not smooth in the pixel sense: they are noisier than vanilla.** What reads as smooth in the game is different, and the numbers show it only
indirectly:

1. Noise without structure. The grain is per-texel speckle; nothing says "fold", "seam", "wound", "plate edge". Vanilla's 11 to 39 colours are arranged into shapes.
2. Faces. Heads are 5 to 6 texels wide and the bosses' faces were two white squares on a flat skin (Aldric, Dorcas, Quell, Lamb, Rada, Steinar); no brow, nose, lips,
   cheek or jaw.
3. Texel size. Boss entity scales are 1.15 to 1.7 (Seraph and Gorged 1.7, Vharn 1.6, Steinar and Dagan 1.5) on tiny boxes (Maren's head is 6x7x6), so a boss texel was
   1.15 to 1.7 times bigger than vanilla's. Fiends are 1.0 to 1.25, equal to vanilla.
4. The same treatment everywhere: leather, cloth and metal shared one grain, and nothing was individual (every ghoul-like body was the same tone with the same lumps).
5. Clan guards: the three roles of one clan (Vanguard, Ember Shot, Hexweaver) are the same body with different hats, and the guard atlases have the lowest edge value
   of all groups (9.5).

### 1.3 Ranking, worst first (before; flat share, then fewest tones)

Whole list with before and after numbers: [MOBS17_METRICS.csv](MOBS17_METRICS.csv).

| # | skin | flat | tones | edge | seen in the game |
|---|---|---|---|---|---|
| 1 | fiend_lantern_moth | 0.238 | 134 | 28.0 | wings are flat grey panels with a border |
| 2 | npc_vesper_alchemist | 0.203 | 232 | 14.7 | dark coat, plain back and skirt |
| 3 | npc_cinder_alchemist | 0.181 | 232 | 14.4 | plain grey cloth |
| 4 | npc_vesper_merchant_2 | 0.160 | 269 | 15.9 | |
| 5 | npc_vesper | 0.158 | 166 | 16.1 | |
| 6 | npc_vesper_noble | 0.157 | 234 | 14.5 | |
| 7 | fiend_mirror_double | 0.155 | 99 | 20.4 | flat lilac with one flat X on the chest |
| 8 | npc_cinder_merchant | 0.136 | 278 | 15.1 | |
| 9 | npc_vesper_merchant | 0.135 | 275 | 18.0 | |
| 10 | npc_thorns_merchant | 0.121 | 280 | 15.0 | |
| 13 | fiend_charnel_crow | 0.110 | 151 | 26.8 | plain feathers, no face |
| 18 | fiend_packlord_werewolf | 0.088 | 380 | | even fur, big body |
| 19 | fiend_gore_manta | 0.078 | 104 | | |
| 20 | fiend_clot_golem | 0.071 | 93 | 13.6 | lowest edge of the fiends |
| 21 | fiend_scarred_werewolf | 0.062 | 226 | | |
| - | fiend_ghoul, fiend_mourner, fiend_frozen_knight | below 0.05 | | | ghoul almost uniform green, mourner robe soft, knight shield flat |
| - | boss_dorcas | 0.01 | | 15.6 | lowest edge of the bosses; no face |
| - | nightwing_guard0..2 | 0.01 | 172 to 197 | 7.6 | lowest edge of everything |

Flat share is only a part of it: a dark skin has a small luminance range everywhere. The eye decided the verdicts in the ledger.

## 2. What changed (implemented)

One painter, three families. Every generator is deterministic and hand written; two runs give identical files.

| piece | what it is |
|---|---|
| `tools/mob17_paint.py` | replaces `bosses.Rig.paint` and `Rig.save` for the rigs it rebuilds. Same boxes, UV layout, bones and clips; a layer of fine detail per material (veins, pits and bruises on skin, folds, weave and seams on cloth, strands on fur, cracks on leather, plate seams and rivets on metal, strata and moss on stone, bone cracks), a rim and ambient occlusion per texel, and marks. |
| `tools/mob17_lib.py` | the mark vocabulary: faces (brow, eyes, nose, lips, fangs, cheek and jaw shading), stitches, scars, wounds (gash, burn, rot, puncture), cracks (also glowing), claw marks, bites, bands, rivets, patches, 7x7 glyphs, tally strokes, brocade, hems, drips, freckles, spatter, creases. |
| `tools/mob17_marks_bosses.py` | 19 bosses, one signature each, tied to `docs/LORE.md` (see 2.1). |
| `tools/mob17_marks_fiends.py` | `auto`: a family painter for all 72 fiends (marks chosen by material, in tones of the part's own ramp, wound colour and glyph per creature in `THEME`, a brand or tattoo on the chest front and a wound or crack on the back) and hand marks for the flat ones. Marks never cover a glowing texel. |
| `tools/mob17_marks_npcs.py` | wear that tells the trade on the 66 townsfolk skins: soot and burns (smith), stains in the faction's gem colour (alchemist), ink (scholar), patches, creases and hems. The hand drawn faces are left alone. |
| `tools/mob17_guards.py` | post-pass on the 15 guard, king and elite atlases (they come from `forge_art2.py`, whose atlases are hand tuned): wear on every face, a vein and tip fold on the wing strips, role marks and scars. Marks the bbmodel (`mob17`), so a second run does nothing. |
| `tools/mob17_build.py` | the runner (`--out DIR` writes elsewhere, `--ss N` overrides the supersampling). `generate.py` runs it after `tools/townsfolk.py` and `mob17_guards.py` last, because both older generators write the same files. |
| `tools/mob17_sheet.py`, `mob17_parts.py`, `mob17_metrics.py` | review: before and after sheets (`--close` for faces), the address of every box, the metrics above. |

**Texel density (implemented).** The 19 bosses are now 512 by 512 atlases: the same UV layout on a 2x2 grid of texels. `PactModel` normalises UV by 256, so
**no Java change** was needed; the glow layer is 512 too. At the boss scales this brings a texel to 0.6 to 0.9 of vanilla's. The fiends stay at 256: their scale is
1.0 to 1.25 (vanilla's), and mixing 128-texel-per-block skins into a world of 16-texel pixel art looks foreign. `bosses.render` reads supersampled skins.

### 2.1 Boss marks (each says who they are)

Maren (a face that still has a tear track, brocade on the dress, a blood drop), Steinar (a tally of the debts on the chest, a cracked grey face), Hrodulf (three scars,
one per just war), Aldric (the sun on the heart and 3,008 strokes, one scarred cheek), Dorcas (claw marks under flowers), Naamah (a sentence of runes), Rada (the rent
roll tally, mended patches), Dagan (ribs through the fur), Oona (a crescent), Hesper (a knothole), Bjarnulf (woad bands and a paw), Kael (accusation marks),
Vharn (glowing cracks and a sun), Nyx (a star in a ring), Seraph (a hollow mask, brocade, void leaking through the hem), Gorged (a surgeon's seam and bite marks),
Fenrath (starved ribs, a torn eye), Quell (his hidden name nearly spelled, runes in glowing teal), Lamb (a stain he scrubs every night).

## 3. Before and after

Sheets (python render of the very skins, `docs/gallery/`): [bosses faces](gallery/mobs17-bosses-faces.png), [bosses a](gallery/mobs17-bosses-full-a.png),
[bosses b](gallery/mobs17-bosses-full-b.png), [flat fiends](gallery/mobs17-fiends-flat.png), [fiend bodies](gallery/mobs17-fiends-bodies.png),
[townsfolk](gallery/mobs17-npcs.png), [guards](gallery/mobs17-guards.png). In the real client (same camera and lighting, before | after):
bosses ([a](gallery/mobs17-ingame-bosses-a.png), [b](gallery/mobs17-ingame-bosses-b.png)), fiends ([a](gallery/mobs17-ingame-fiends-a.png), [b](gallery/mobs17-ingame-fiends-b.png)), [townsfolk](gallery/mobs17-ingame-npcs.png), [clans](gallery/mobs17-ingame-clans.png). **Observed in the game: at 8 to 10 blocks the change is mostly richer tone variation and darker, more varied cloth and plate; faces, scars and glyphs read only at close range (the python close-ups above show them).** The grids were captured before three last boss tweaks (Steinar, Dagan and Hesper eyes).

Measured (all skins of a group, mean before -> after):

| Group | flat | tones | edge | strong |
|---|---|---|---|---|
| bosses | 0.026 -> 0.005 | 266 -> 452 | 23.4 -> 27.7 | 0.69 -> 0.76 |
| fiends | 0.024 -> 0.007 | 162 -> 294 | 20.9 -> 26.4 | 0.67 -> 0.75 |
| townsfolk | 0.070 -> 0.041 | 241 -> 402 | 15.4 -> 21.1 | 0.57 -> 0.67 |
| guards | 0.002 -> 0.001 | 204 -> 1332 | 9.5 -> 12.2 | 0.64 -> 0.66 |

(Guard tones jump because the wear is a continuous shade; read `edge` instead.)

## 4. Honest status

**Looks better, observed:** the boss faces (real eyes, brows, scars: Aldric, Kael, Dorcas, Quell, Lamb, Oona, Rada, Maren), Vharn's glowing cracks, Gorged's bite marks
and seam, the Quell and Naamah runes, mirror_double, ghoul, mourner, charnel_crow, lantern_moth veins and eyespot, the vesper and cinder NPC stains.

**Still weak:**
* The **guard roles are still near twins** at game distance: Vanguard, Ember Shot and Hexweaver differ by a small mark on a chest that other boxes mostly cover and
  by a face scar. The real fix is a different silhouette per role (a rig change in `forge_art2.py`), which this pass does not do.
* The wing strips of the guards are two texels wide and cannot carry more than a vein.
* Translucent or glowing creatures (glass_heron, glass_wraith, wailing_spirit, fen_wisp, cinder_imp) changed very little: their look is the glow layer.
* The lantern_moth wings are still the flattest fiend panels (0.114).
* The `auto` marks are chosen by hash and material; a few land in places a hand would not (a wound on a shin). They are small by design.
* Hrodulf's face and the fur bodies of the werewolves changed the least.
* Minions, the player forms and the traits were not touched (their numbers are in the CSV; forms are the player's approved look).
* The 512 boss atlases cost 4x texture memory per boss (about 1 MB each); there are 19 and one is on screen at a time.
* The whole fiend line was not looked at one by one in the game; the grid shows them all, the ledger says which were looked at beside vanilla.

## 5. Tests

* `python tools/check.py` (the density warning is the known one), `python tools/i18n.py`, `python tools/i18n_check.py`, `python tools/guide_check.py`,
  `./gradlew.bat build`, no `Showcase|Preview|CastleWalk|GenScan` in the JAR, `./gradlew.bat runGameTestServer`.
* To test by a person: stand beside a boss at dusk and at noon and check the face reads (brow, eyes), the glow marks do not flicker, and no UV seam shows on the 512
  atlases (every boss, F5 too); fight a clan raid and check the three roles can be told apart at 10 blocks (expected: only just).
