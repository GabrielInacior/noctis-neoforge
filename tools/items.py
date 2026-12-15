from pathlib import Path
from PIL import Image,ImageDraw
import random,json,math
R=Path('src/main/resources')
A='assets/noctis/';D='data/noctis/';W=D+'worldgen/'
def path(file):
 p=R/file;p.parent.mkdir(parents=True,exist_ok=True);return p
def write(k,v):path(k+'.json').write_text(json.dumps(v,indent=2))
def read(k):return json.loads(path(k+'.json').read_text())
def mc(s):return 'minecraft:'+s
def no(s):return 'noctis:'+s
def recipe(id,ls,count=1):
 write(D+'recipe/'+id,dict(type=mc('crafting_shapeless'),category='misc',ingredients=[x if ':' in x else mc(x) for x in ls],result=dict(id=no(id),count=count)))
def texture(name,im):im.save(path(A+'textures/'+name+'.png'))
lang=read(A+'lang/en_us')
def item(id,title,block=False):
 lang[('block' if block else 'item')+'.noctis.'+id]=title
 model=('block/' if block else 'item/')+id
 write(A+'items/'+id,dict(model=dict(type=mc('model'),model=no(model))))
 if not block:write(A+'models/'+model,dict(parent='minecraft:item/'+('handheld' if id.endswith('blade') else 'generated'),textures=dict(layer0=no(model))))
colors=[('#4e172e','#c52a4e','#ff7782'),('#253d63','#4986ac','#93eeff'),('#553124','#cf7537','#ffdb68')]
sets=['vesper','frost','dawn'];gems=['bloodstone','moonsteel','sunstone'];mats=['gloom_bricks','frost_tiles','amber_masonry']
ink='#130f20';gold='#eebc6b';white='#ffeace'
def shade(c,v):return tuple(max(0,min(255,k+v)) for k in bytes.fromhex(c[1:]))
rng=random.Random(789)
blocks=[]
for i,id in enumerate([g+'_ore' for g in gems]+mats+['blood_press','pact_altar']):
 c,m,h=colors[i%3];blocks.append(no(id));item(id,id.replace('_',' ').title(),True)
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
 base=['#433946','#787f93','#805840'][i%3] if i>=3 else '#46414d'
 for y in range(16):
  for x in range(16):
   v=rng.randrange(-8,9)
   if i>=3:v+=-30 if y%4==0 or (x+(y//4%2)*4)%8==0 else 12 if y%4==1 else 0
   d.point((x,y),shade(base,v))
 if i<3:
  for x,y in [(1,2),(5,4),(11,1),(10,9),(3,12),(13,13),(0,8)]:
   d.rectangle((x,y,x+2,y+2),c);d.rectangle((x,y,x+1,y+1),m);d.point((x,y),h);d.point((x-1,y+1),m)
  ore=json.load(open('build/baseline/data/minecraft/worldgen/configured_feature/ore_diamond_small.json'))
  ore['config'].update(size=7,discard_chance_on_air_exposure=0.0)
  for t in ore['config']['targets']:t['state']['Name']=no(id)
  write(W+'configured_feature/'+id,ore)
  placement=json.load(open('build/baseline/data/minecraft/worldgen/placed_feature/ore_diamond.json'))
  placement['feature']=no(id);placement['placement'][0]['count']=10
  placement['placement'][2]['height']=dict(type=mc('uniform'),min_inclusive=dict(absolute=-54),max_inclusive=dict(absolute=48))
  write(W+'placed_feature/'+id,placement)
 elif i>=6:
  d.rectangle((0,0,15,15),outline=ink);d.rectangle((1,1,14,14),outline=gold)
  if i==6:
   d.rectangle((3,3,12,12),ink);d.rectangle((5,5,10,11),'#832239');d.rectangle((5,7,10,10),'#e32b58');d.line((6,6,6,9),white)
   for x in [3,11]:d.rectangle((x,2,x+1,13),'#97888d')
  else:
   d.polygon([(8,2),(13,8),(8,13),(3,8)],ink,outline=h);d.ellipse((6,5,10,10),m);d.point((8,6),white)
 else:recipe(id,[no(gems[i-3]),'stone_bricks'],16)
 texture('block/'+id,im)
 write(A+'blockstates/'+id,dict(variants={'':dict(model=no('block/'+id))}))
 write(A+'models/block/'+id,dict(parent='minecraft:block/cube_all',textures=dict(all=no('block/'+id))))
 write(D+'loot_table/blocks/'+id,dict(type=mc('block'),pools=[dict(rolls=1,entries=[dict(type=mc('item'),name=no(gems[i] if i<3 else id))],conditions=[dict(condition=mc('survives_explosion'))])]))
for tag in ['mineable/pickaxe','needs_iron_tool']:write('data/minecraft/tags/block/'+tag,dict(replace=False,values=blocks))
recipe('blood_press',['piston','redstone','glass','iron_ingot',no('bloodstone')])
recipe('pact_altar',['obsidian','obsidian','amethyst_shard','gold_ingot',no('ichor')])
for i,key in enumerate(gems+['blood_vial','ichor']):
 item(key,key.replace('_',' ').title());c,m,h=colors[i%3 if i<3 else 0]
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
 if i<3:
  d.polygon([(1,8),(6,2),(11,2),(14,7),(8,14),(4,13)],c,outline=ink)
  d.polygon([(2,8),(6,3),(11,3),(8,10),(4,12)],m);d.polygon([(3,8),(7,3),(9,3),(5,8)],h);d.line((7,4,5,6),white)
 else:
  d.rectangle((5,2,10,8),'#494257',ink);d.rectangle((4,1,11,3),gold,ink)
  d.rounded_rectangle((3,5,12,14),2,'#897380',ink);d.rectangle((5,7,10,12),m if i==3 else '#a14fe7');d.line((5,7,5,9),white)
  if i==4:d.line((3,10,12,10),gold)
 texture('item/'+key,im)
for i,key in enumerate(sets):
 c,m,h=colors[i];dark=['#271827','#202433','#2c2325'][i]
 for j,part in enumerate(['helmet','chestplate','leggings','boots','blade']):
  id=key+'_'+part;item(id,key.title()+' '+part.title() if j!=4 else ['Sanguine Edge','Rimebrand','Solstice'][i])
  recipe(id,[no(gems[i])]*[4,6,5,3,2][j]+(['stick'] if j==4 else ['iron_ingot']))
  im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
  if j<4:
   shapes=[[(2,3,13,11),(4,1,11,5),(2,9,4,13),(11,9,13,13)],[(1,2,14,7),(3,4,12,14)],[(2,1,13,5),(2,5,6,14),(9,5,13,14)],[(2,4,6,13),(9,4,13,13),(1,10,6,13),(9,10,14,13)]][j]
   for x,y,X,Y in shapes:
    d.rectangle((x,y,X,Y),dark,ink);d.line((x+1,y+1,X-1,y+1),h);d.line((x+1,y+2,x+1,Y-1),m);d.line((x+1,Y-1,X-1,Y-1),gold)
   if j==0:d.rectangle((5,7,10,11),(0,0,0,0));d.line((4,6,11,6),m)
   if j in [1,2]:d.rectangle((7,3,8,5),h)
  else:
   d.line((2,13,12,3),ink,4);d.polygon([(5,9),(11,2),(14,1),(13,5),(7,11)],m,ink);d.line((6,9,13,2),h);d.line((3,7,8,12),gold,2);d.rectangle((1,12,3,14),gold);d.point((6,10),white)
  texture('item/'+id,im)
 layers={}
 for layer in ['humanoid','humanoid_leggings']:
  im=Image.new('RGBA',(64,32));d=ImageDraw.Draw(im)
  for x in range(64):
   for y in range(32):
    v=rng.randint(-6,6)
    if y in [9,21,27,30]:d.point((x,y),gold)
    elif y in [8,10,20,22,26,31] or x%8==0:d.point((x,y),m)
    else:d.point((x,y),shade(dark,v))
  if layer=='humanoid':
   d.rectangle((9,11,14,15),(0,0,0,0));d.rectangle((11,8,12,10),h);d.polygon([(24,21),(26,24),(24,27),(21,24)],m,gold);d.point((24,23),h)
  texture('entity/equipment/'+layer+'/'+key,im);layers[layer]=[dict(texture=no(key))]
 write(A+'equipment/'+key,dict(layers=layers))
for l in ['en_us','pt_br']:write(A+'lang/'+l,lang)

