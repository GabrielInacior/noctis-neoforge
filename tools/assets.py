import json, math
from pathlib import Path
from PIL import Image,ImageDraw
from nbtlib import File,Compound,String,Int,List
R=Path('src/main/resources')
def path(name):
 p=R/name;p.parent.mkdir(parents=True,exist_ok=True);return p
def write(name,d):path(name+'.json').write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf8')
D='data/noctis/';A='assets/noctis/';W=D+'worldgen/'
names='grimorio calice presa medalha elixir espelho'.split()
lang={'key.noctis.book':'Open Pact Menu','key.noctis.form':'Transform','key.noctis.wheel':'Quick Arts','key.category.noctis.grimoire':'Noctis','dimension.noctis.limiar':'The Threshold'}
for i,(id,title,recipe,color) in enumerate(zip(names,['Noctis Atlas','Crimson Chalice','Moon Fang','Dawn Medallion','Elixir of Oblivion','Threshold Mirror'],['book black_dye','bowl redstone spider_eye','bone leather amethyst_shard','iron_ingot gold_ingot coal','glass_bottle golden_apple milk_bucket','glass ender_pearl amethyst_shard'],['be375a','fa233e','73cdf5','ffc85e','62ebae','c471ff'])):
 lang['item.noctis.'+id]=title
 write(D+'recipe/'+id,dict(type='minecraft:crafting_shapeless',category='misc',ingredients=['minecraft:'+s for s in recipe.split()],result=dict(id='noctis:'+id)))
 write(A+'items/'+id,dict(model=dict(type='minecraft:model',model='noctis:item/'+id)))
 write(A+'models/item/'+id,dict(parent='minecraft:item/generated',textures=dict(layer0='noctis:item/'+id)))
 im=Image.new('RGBA',(16,128));g=ImageDraw.Draw(im)
 for frame in range(8):
  tile=Image.new('RGBA',(16,16));a=ImageDraw.Draw(tile)
  ink='#20152e';gold='#eeaf59';shade='#855047';light='#fff4bd';c='#'+color
  def poly(pts,col,edge=ink):a.polygon(pts,col,edge)
  def gem(x,y):
   poly([(x,y-4),(x+3,y),(x,y+4),(x-3,y)],c)
   a.point((x-1,y),light)
  if i==0:
   a.rounded_rectangle((1,1,14,14),2,'#542045',ink);a.rectangle((3,12,13,13),light);a.line((4,1,4,11),gold);gem(9,6)
  if i==1:
   poly([(1,2),(14,2),(12,8),(9,10),(9,12),(13,14),(2,14),(6,12),(6,10),(3,8)],gold)
   a.rectangle((3,3,12,5),c);a.line((5,6,7,8),light);a.point((8,9),c)
  if i==2:
   poly([(2,3),(10,1),(13,3),(12,9),(9,13),(3,15),(7,10),(7,7),(3,7)],'#b3bed9')
   a.line([(11,4),(10,9),(7,12)],light,2);a.line((3,6,12,3),gold,2);a.line((4,4,10,2),c)
  if i==3:
   a.line([(2,0),(7,7),(13,0)],shade,2);a.ellipse((2,4,13,15),gold,ink);a.ellipse((4,6,11,13),ink);gem(8,9)
  if i==4:
   a.ellipse((2,5,13,15),'#58959f',ink);a.rectangle((6,1,9,6),gold,ink);a.ellipse((4,8,11,13),c);a.line((4,9,5,7),light)
  if i==5:
   a.rectangle((6,9,9,15),gold,ink);a.ellipse((2,0,13,12),gold,ink);a.ellipse((4,2,11,10),'#513981');gem(8,6)
  for x in range(16):
   for y in range(16):
    r,b,v,t=tile.getpixel((x,y))
    if t and r+b+v>180 and (x+y-frame*3)%24<2:tile.putpixel((x,y),tuple(min(255,u+75) for u in (r,b,v))+(255,))
  im.paste(tile,(0,16*frame))
 p=path(A+'textures/item/'+id+'.png');im.save(p);Path(str(p)+'.mcmeta').write_text('{"animation":{"frametime":3,"interpolate":true}}')
biomes=[]
for i,(id,base,title,site) in enumerate([('bosque_rubro','dark_forest','Crimson Grove','capela'),('vale_lunar','snowy_taiga','Moonlit Vale','circulo')]):
 lang['biome.noctis.'+id]=title
 d=json.load(open('build/baseline/data/minecraft/worldgen/biome/'+base+'.json'))
 d['attributes']={'minecraft:visual/sky_color':['#762844','#343166'][i],'minecraft:visual/fog_color':['#ba7987','#8991cc'][i]}
 d['effects']=dict(grass_color=['#73304a','#638394'][i],foliage_color=['#b52749','#5a88a7'][i],water_color=['#611a3c','#494397'][i])
 write(W+'biome/'+id,d)
 biomes.append(dict(biome='noctis:'+id,parameters=dict(temperature=0,humidity=[-.35,.35][i],continentalness=0,erosion=0,depth=0,weirdness=0,offset=0)))
 s='noctis:'+site
 write(W+'structure/'+site,dict(type='minecraft:jigsaw',biomes=[['noctis:pale_heath','noctis:shrine_downs','noctis:silverwood'],['noctis:shrine_downs','noctis:wraith_moors','noctis:pale_heath']][i],max_distance_from_center=80,project_start_to_heightmap='WORLD_SURFACE_WG',size=1,spawn_overrides={},start_height=dict(absolute=-1),start_pool=s,step='surface_structures',terrain_adaptation='beard_thin',use_expansion_hack=False))
 write(W+'template_pool/'+site,dict(name=s,fallback='minecraft:empty',elements=[dict(weight=1,element=dict(element_type='minecraft:single_pool_element',location=s,processors='minecraft:empty',projection='rigid'))]))
 blocks={};palette=[]
 def setb(x,y,z,b):blocks[x,y,z]=b
 for x in range(11):
  for z in range(11):
   r=math.hypot(x-5,z-5)
   if i and r>5.4:continue
   for y in range(1,10):setb(x,y,z,'air')
   setb(x,0,z,('polished_blackstone_bricks' if (x+z)%3 else 'cracked_deepslate_bricks') if not i else ('calcite' if 3<r<4.2 else 'tuff_bricks'))
   if not i:
    if x in [1,9] or z in [1,9]:
     for y in range(1,6):
      if z==1 and 4<=x<=6 and y<5:continue
      setb(x,y,z,'red_stained_glass' if y in [2,3,4] and (x+z)%3==0 else 'deepslate_bricks')
    setb(x,5+min(x,10-x),z,'dark_oak_planks')
    if z in [1,9]:
     for y in range(6,5+min(x,10-x)):setb(x,y,z,'deepslate_tiles')
    if x==5 and z in range(1,9):setb(x,1,z,'red_carpet')
 for x,z in [(2,2),(8,2),(8,8),(2,8),(1,5),(9,5)]:
  h=4 if i else 1
  for y in range(1,h+1):setb(x,y,z,'chiseled_stone_bricks')
  setb(x,h+1,z,'soul_lantern' if i else 'lantern')
 setb(5,1,7,'lodestone' if i else 'crying_obsidian')
 setb(5,2,7,'amethyst_block' if i else 'redstone_block')
 setb(5,1,5,'barrel')
 entries=List[Compound]()
 for pos,b in sorted(blocks.items(),key=lambda k:k[0][1]):
  if b not in palette:palette.append(b)
  entry=Compound(pos=List[Int](pos),state=Int(palette.index(b)))
  if b=='barrel':entry['nbt']=Compound(id=String('minecraft:barrel'),LootTable=String(s))
  entries.append(entry)
 File({'size':List[Int]([11,11,11]),'blocks':entries,'palette':List[Compound]([Compound(Name=String('minecraft:'+b)) for b in palette]),'entities':List[Compound]([])}).save(path(D+'structure/'+site+'.nbt'),gzipped=True)
 write(D+'loot_table/'+site,dict(type='minecraft:chest',pools=[dict(rolls=1,entries=[dict(type='minecraft:item',name=n)]) for n in ['noctis:'+names[i+1],'minecraft:golden_apple','minecraft:amethyst_shard']]))
write(D+'dimension/limiar',dict(type='minecraft:overworld',generator=dict(type='minecraft:noise',settings='minecraft:overworld',biome_source=dict(type='minecraft:multi_noise',biomes=biomes))))
for locale in ['pt_br','en_us']:write(A+'lang/'+locale,lang)
