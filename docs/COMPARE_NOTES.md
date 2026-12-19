## Where the eye and the metric disagree (hand-kept; `tools/compare.py` copies this file into the report)

The rule is: the metric serves the eye. Where they disagree the eye wins, the disagreement is written here and the rule is changed only with a stated reason.

1. **Armour icons (round five).** Round four merged 144 armour icons down to 8 colours to lower `tones+`. By eye at 8x, against the originals and vanilla armour, 120 of them lost nothing visible (one to three near-identical tones). 24 lost four to six tones and came out flatter (frost visors, gold bands on elite boots, highlight steps on elite chestplates). Those 24 are back to their original palettes (`KEEP` in `tools/icon_quant.py`) and fail `tones+` again; icons PASS fell by 19 (527 to 508) for that reason and is correct.
2. **Runes (129 icons, 36 PASS).** The comparative maps them to smithing templates and pottery sherds, which are big flat cards; the runes are small carved tablets with an outline, a glyph and four quality tiers. On the sheets they read better than the counterparts and carry the shading the owner asked for. Their failures (`area-`, `iso+`, `contr+`, `rim-`) are the wrong yardstick, not a drawing problem. Left as drawn.
3. **Codices.** Redrawn with their own silhouettes (open book, fur-spined tome, chained tome). They carry more tones and more area than vanilla's book (`tones+ ramp+ area+`) on purpose: gradients, shadow, light and many worked pixels were asked for.
4. **Bows (16 icons, 6 PASS).** The limbs are two pixels thick against vanilla's one to two (`area+`); on the sheets and in the hotbar they read as bows and sit in the vanilla footprint. Not changed.
5. **Cutout props** (stalactites, rib bones, skull spikes, flesh growth, stained-glass windows, candles) are measured against full cube faces (coral, netherrack, tinted glass), so `span+`, `step-`, `cl+` mostly measure the empty pixels. Not corrected: no honest vanilla counterpart is wired in yet.
6. **Grand chandeliers** are UV atlases, not block faces: role `model atlas (not measured)`, NA (round five, reason in `tools/compare_roles.py`).
7. **Patterned rugs, banners, books of cloth** fail `span+` against plain wool; they are pictures. **Faction stained glass** is an emblem, vanilla's is one flat colour.
8. **Ores** read thinner than vanilla's in the real game although the metric passes: coverage is not gated.
9. **Illustrated stones** (howl stone side and top, bloodstone block, gilded nightstone, profane obsidian): the emblem or glow pixels are the design; vanilla stone is the wrong yardstick.
