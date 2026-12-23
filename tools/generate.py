"""Rebuild authored resources using a locally installed Minecraft 26.1 client."""
from pathlib import Path
import argparse,sys,os,zipfile,subprocess
root=Path(__file__).resolve().parents[1]
os.chdir(root)
parser=argparse.ArgumentParser()
parser.add_argument("client",type=Path,help="Minecraft 26.1 client JAR")
parser.add_argument("--recreate-models",action="store_true",help="Overwrite all generated .bbmodel originals")
args=parser.parse_args()
with zipfile.ZipFile(args.client) as jar:
 for kind,names in {
  "biome":["dark_forest","snowy_taiga","lush_caves","dripstone_caves"],
  "configured_carver":["cave"],"world_preset":["flat"],
  "placed_feature":["ore_diamond"],"configured_feature":["ore_diamond_small"]
 }.items():
  for name in names:
   k=f"data/minecraft/worldgen/{kind}/{name}.json"
   p=Path("build/baseline")/k
   p.parent.mkdir(parents=True,exist_ok=True)
   p.write_bytes(jar.read(k))
# Order matters: the 0.3 generators run last and own gear, estate, decor, bloodline, world and boss art.
scripts=["tools/assets.py","tools/world2.py","tools/paint.py","tools/polish.py","tools/trophy.py","tools/twilight.py","tools/gehena.py",
 "tools/sprites.py","tools/ores.py","tools/chandeliers.py","tools/hall.py","tools/arsenal.py","tools/regalia.py","tools/estate.py","tools/decor.py","tools/rooftop.py","tools/gore.py","tools/salon.py","tools/coffin.py","tools/lineage.py","tools/flora.py","tools/limiar_blocks.py","tools/limiar_caves_blocks.py","tools/gehena_ground.py","tools/survival.py","tools/hellfire.py","tools/gehena_world.py","tools/limiar_world.py","tools/bosses.py","tools/fiends2.py","tools/forms.py","tools/townsfolk.py","tools/mob17_build.py","tools/structures.py","tools/ember_bastion_build.py","tools/towns.py","tools/crypt.py","tools/castle_loot.py","tools/castle_lore.py","tools/dungeons.py","tools/gore_dressing.py","tools/chandelier_dressing.py","tools/city_dressing.py","tools/redress.py","tools/roof_dressing.py","tools/castle_dress.py","tools/limiar_structures.py","tools/limiar_cave_pieces.py","tools/spacing.py","tools/realms.py","tools/grounding.py","tools/waterproof.py","tools/fix_lamps.py","tools/repair_jigsaws.py","tools/held.py",
 "tools/spoils.py","tools/curios.py","tools/icons_items.py","tools/ui_lines.py","tools/icons_pass.py","tools/gear_tiers.py","tools/blades.py","tools/gaps.py","tools/trinkets.py","tools/weapons.py","tools/gems_icons.py","tools/icons_final.py","tools/icons_pass5.py","tools/icons_pass6.py","tools/icons_pass7.py","tools/eggs_art.py","tools/tex6_templates.py","tools/tex7_ingots.py","tools/tex7_bows.py","tools/tex7_books.py","tools/tex7_guns.py","tools/item17_ingots.py","tools/accessory_rigs.py","tools/art_fx.py","tools/art_fx_pact_doc.py"]
if args.recreate_models:scripts.append("tools/forge_art2.py")
scripts.append("tools/mob17_guards.py")   # after forge_art2: it marks the bbmodels it has dressed, so a second run changes nothing
# density.py (block texture density, see docs/BLOCK_TEXTURES.md): --restore puts the untouched base textures back first so no generator
# reads a densified face, and the pass itself runs after every generator that writes a block texture, before the Blockbench export.
subprocess.run([sys.executable,"tools/density.py","--restore"],check=True)
# gehena_palette.py runs last: it remaps the vanilla blocks left in the Gehena templates structures.py writes.
# Block texture rounds 12 to 16 (see docs/TOOLS.md, "Order of the block texture generators"): each later round redraws names of the earlier ones, so they run in
# round order, after density.py, and before round 17.  Without this a full regeneration brought the density and masonry faces back over them.
TEX_ROUNDS=["tools/tex12_bricks.py","tools/tex12_stone.py","tools/tex12_planks.py","tools/tex12_coffins.py","tools/tex12_furniture.py","tools/tex12_court.py",
 "tools/tex13_planks.py","tools/tex13_flesh.py","tools/tex13_glass.py","tools/tex13_metal.py",
 "tools/tex14_court.py","tools/tex14_cloth.py","tools/tex14_books.py","tools/tex14_gems.py",
 "tools/tex15_ashlar.py","tools/tex15_planks.py","tools/tex15_stone.py",
 "tools/tex16_wood.py","tools/tex16_stone.py","tools/tex16_metal.py","tools/tex16_soft.py"]
# tex17_*.py (round 17, block textures) run after density.py so a full regeneration does not overwrite them; they write the same names as tex12..16.
# i18n.py merges the Java-derived text keys into en_us.json last, so no other lang writer can drop them.
for script in scripts+["tools/masonry.py","tools/finish_blocks.py","tools/gehena_blood.py","tools/limiar_forest.py","tools/limiar_forest2.py","tools/density.py"]+TEX_ROUNDS+["tools/tex17_stone.py","tools/tex17_wood.py","tools/tex17_metal.py","tools/tex_realm_ores2.py","tools/realm_ores.py","blockbench/export.py","tools/gehena_palette.py","tools/i18n.py"]:
 if Path(script).exists():subprocess.run([sys.executable,script],check=True)
# after every template writer: close tent ridges, give hung lamps their chains
subprocess.run([sys.executable,"tools/canopy_lint.py","--fix"],check=True)



