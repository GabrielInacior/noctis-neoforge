from pathlib import Path
from PIL import Image,ImageDraw
from copy import deepcopy
import nbtlib,random,json
R=Path('src/main/resources');A=R/'assets/noctis';D=R/'data/noctis';W=D/'worldgen'
def read(p):return json.loads(p.read_text())
def put(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2))
def no(x):return 'noctis:'+x
def copyjson(path,k,s):
 new=json.loads(json.dumps(read(path/(k+'.json'))).replace(no(k),no(s)))
 put(path/(s+'.json'),new);return new
def recipe(id,*args):put(D/'recipe'/(id+'.json'),dict(type='minecraft:crafting_shapeless',category='misc',ingredients=list(args),result=dict(id=no(id))))
lang=read(A/'lang/en_us.json');lang['dimension.noctis.gehena']='Gehena'
gems=['royal_garnet','veil_silver','cinder_opal'];charms=['rose_oath','veil_charm','ember_pact','thorn_diadem','hollow_eye','ashen_halo','eternal_crown','pilgrim_key']
pal=[('#672147','#f12e68','#ffb88b'),('#334879','#88c4ff','#d0fcff'),('#712c17','#ff8229','#fff9b2')]
rng=random.Random(788)
for i,key in enumerate(gems):
 ore=key+'_ore'
 lang['block.noctis.'+ore]=ore.replace('_',' ').title()
 for folder in [W/'configured_feature',W/'placed_feature',A/'items',A/'models/block',A/'blockstates']:copyjson(folder,'bloodstone_ore',ore)
 copyjson(D/'loot_table/blocks','bloodstone_ore',ore)
 put(D/'loot_table/blocks'/(ore+'.json'),dict(type='minecraft:block',pools=[dict(rolls=1,entries=[dict(type='minecraft:item',name=no(key))],conditions=[dict(condition='minecraft:survives_explosion')])]))
 p=W/'placed_feature'/(ore+'.json');v=read(p);v['placement'][0]['count']=18;put(p,v)
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
 for x in range(16):
  for y in range(16):d.point((x,y),rng.choice(['#292339','#37304a','#383043','#413248']))
 for x,y in [(4,4),(11,6),(7,11),(1,13),(14,14)]:
  for j,c in enumerate(pal[i]):
   w=3-j;d.polygon([(x,y-w),(x+w-1,y),(x,y+w),(x-w+1,y)],c)
 im.save(A/'textures/block'/(ore+'.png'))
for name in ['mineable/pickaxe','needs_iron_tool']:
 p=R/('data/minecraft/tags/block/'+name+'.json');v=read(p);v['values']=list(dict.fromkeys(v['values']+[no(g+'_ore') for g in gems]));put(p,v)
for idx,id in enumerate(gems+charms):
 lang['item.noctis.'+id]=id.replace('_',' ').title()
 put(A/'models/item'/(id+'.json'),dict(parent='minecraft:item/generated',textures=dict(layer0=no('item/'+id))))
 put(A/'items'/(id+'.json'),dict(model=dict(type='minecraft:model',model=no('item/'+id))))
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im);c,m,h=pal[idx%3];gold='#e3aa5e';dark='#241629'
 if idx<3:
  d.polygon([(3,5),(10,0),(13,8),(6,15),(2,12)],c,outline=dark);d.polygon([(4,6),(10,2),(11,8),(5,13)],m);d.line((5,7,9,3),h,2)
 elif idx<6:
  d.line([(1,1),(8,10),(14,1)],gold,2);d.ellipse((3,5,12,14),c,gold);d.polygon([(8,6),(10,10),(8,13),(5,10)],m);d.line((6,9,8,7),h)
 elif id=='pilgrim_key':
  d.line((2,13,10,5),dark,4);d.line((2,13,10,5),gold,2);d.ellipse((7,0,15,8),c,gold);d.rectangle((10,3,12,5),h);d.line((4,11,6,13),gold,2)
 else:
  d.polygon([(0,4),(5,8),(8,1),(11,8),(15,4),(13,13),(2,13)],c,gold);d.line((3,11,12,11),gold);d.polygon([(8,5),(10,8),(8,11),(6,8)],m);d.point((8,7),h)
  if id=='eternal_crown':
   for x,col in zip([4,8,12],pal):d.rectangle((x-1,7,x,9),col[2])
 im.save(A/'textures/item'/(id+'.png'))
recipe('pilgrim_key','minecraft:obsidian','minecraft:gold_ingot','minecraft:ender_pearl','minecraft:amethyst_shard')
for i in range(3):recipe(charms[i],no(gems[i]),no('ichor'),'minecraft:gold_ingot')
recipe('eternal_crown',*[no(x) for x in charms[3:6]],'minecraft:nether_star')
sky=read(D/'dimension_type/evershade.json');sky['attributes'].update({'minecraft:visual/sun_angle':156,'minecraft:visual/moon_angle':180.0,'minecraft:visual/sky_color':'#520709','minecraft:visual/fog_color':'#6e1417','minecraft:visual/sky_light_color':'#e8808e','minecraft:visual/ambient_light_color':'#401a22','minecraft:visual/sky_light_factor':.56,'minecraft:visual/sunrise_sunset_color':'#30701018','minecraft:visual/star_brightness':.8,'minecraft:visual/cloud_color':'#a0501416'})
put(D/'dimension_type/gehena.json',sky)
dim=read(D/'dimension/limiar.json');dim['type']=no('gehena');table=[]
for i,(id,base,title,sky,fog,temperature,humidity,depth,gem) in enumerate([
 ('thornlands','bosque_rubro','Thornlands','#230924','#7b1d47',.4,-.4,0,0),
 ('ivory_wastes','vale_lunar','Ivory Wastes','#181534','#584e88',-.4,0,0,1),
 ('ember_fen','ashen_moor','Ember Fen','#3c0c14','#bc3e22',.4,.4,0,2),
 ('hollow_deeps','moon_grotto','Hollow Deeps','#09071a','#211c57',0,0,.85,1)]):
 lang['biome.noctis.'+id]=title;b=read(W/'biome'/(base+'.json'))
 b['attributes']={'minecraft:visual/sky_color':sky,'minecraft:visual/fog_color':fog}
 b['effects']['water_color']=['#730934','#44377b','#b94215','#291a4d'][i]
 b['features'][6]=[s for s in b['features'][6] if not s.startswith('noctis:')]+[no(gems[gem]+'_ore')]
 put(W/'biome'/(id+'.json'),b)
 table.append(dict(biome=no(id),parameters=dict(temperature=temperature,humidity=humidity,continentalness=0,erosion=0,depth=depth,weirdness=0,offset=0)))
dim['generator']['biome_source']['biomes']=table;put(D/'dimension/gehena.json',dim)
p=Path('src/gametest/resources/data/minecraft/worldgen/world_preset/flat.json');v=read(p);v['dimensions']['noctis:gehena']=dim;put(p,v)
sites=['thorn_court','ivory_keep','cinder_palace']
for i,(base,site) in enumerate(zip(['vesper_city','fang_hold','blood_cathedral'],sites)):
 v=copyjson(W/'structure',base,site);v['biomes']=table[i]['biome'];put(W/'structure'/(site+'.json'),v)
 copyjson(W/'template_pool',base,site)
 obj=nbtlib.load(D/'structure'/(base+'.nbt'))
 swap=[{'stone_bricks':'nether_bricks','dark_oak_planks':'crimson_planks','white_terracotta':'red_terracotta','spruce_planks':'mangrove_planks'},{'stone_bricks':'quartz_bricks','spruce_planks':'warped_planks','tuff_bricks':'calcite','dark_prismarine':'blue_ice','dark_oak_log':'stripped_warped_stem'},{'crimson_planks':'red_nether_bricks','deepslate_tiles':'polished_blackstone_bricks','red_stained_glass':'orange_stained_glass','tuff_bricks':'resin_bricks'}][i]
 for b in obj['palette']:
  key=str(b['Name']).split(':')[1]
  if key in swap:b['Name']=nbtlib.String('minecraft:'+swap[key])
 for b in obj['blocks']:
  if 'nbt' in b and 'LootTable' in b['nbt']:b['nbt']['LootTable']=nbtlib.String(no(site))
 if i<2:
  obj['palette'].append(nbtlib.Compound(Name=nbtlib.String('noctis:pact_altar')))
  for b in obj['blocks']:
   if list(b['pos'])==[32,1,38]:b['state']=nbtlib.Int(len(obj['palette'])-1)
 obj.save(D/'structure'/(site+'.nbt'),gzipped=True)
 put(D/'loot_table'/(site+'.json'),dict(type='minecraft:chest',pools=[dict(rolls=2,entries=[dict(type='minecraft:item',name=no(x)) for x in [gems[i],'ichor','blood_vial']])]))
put(W/'structure_set/dynasties.json',dict(structures=[dict(structure=no(k),weight=1) for k in sites],placement=dict(type='minecraft:random_spread',spacing=16,separation=9,salt=71148)))
for l in ['en_us','pt_br']:put(A/'lang'/(l+'.json'),lang)
ui=Image.new('RGBA',(27,27))
for row,shape in enumerate([
 ['....o....','...oro...','...oro...','..orrro..','.owrrrro.','.owrrrdo.','.orrrddo.','..odddo..','...ooo...'],
 ['....oo...','...orro..','..owrrro.','.owrrrdo.','.orrddo..','..oodo...','..wo.....','.owo.....','..o......'],
 ['..oo..oo.','.owooooo.','.orrooro.','.orrrrrd.','..orrddo.','..orddo..','...odo...','...oo....','.........']]):
 for n in range(3):
  for y,s in enumerate(shape):
   for x,k in enumerate(s):
    if k=='.':continue
    col={'o':'#160e1e','w':'#fff3dd','r':['#ef3059','#d6986e','#63ddff'][row],'d':['#8f123b','#824957','#2179ae'][row]}[k]
    if k!='o' and (n==0 or n==1 and x>3):col='#433646'
    ui.putpixel((9*n+x,9*row+y),tuple(bytes.fromhex(col[1:]))+(255,))
ui.save(A/'textures/gui/vitals.png')

