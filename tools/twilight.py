from pathlib import Path
import json,random
from PIL import Image,ImageDraw
R=Path('src/main/resources')
A=R/'assets/noctis';D=R/'data/noctis';W=D/'worldgen'
def read(p):return json.loads(p.read_text())
def put(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2))
def save(id,im):im.save(A/'textures/block'/(id+'.png'))
lang=read(A/'lang/en_us.json')
rng=random.Random(6001)
def palette(name,colors):
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
 for y in range(16):
  for x in range(16):
   d.point((x,y),colors[rng.choice([0,1,1,2,2,2,3])])
 for j in range(24):
  x=rng.randrange(16);y=rng.randrange(16)
  d.line((x,y,x+1,y),rng.choice(colors[:3]))
 save(name,im);return im
soil=['#302235','#423040','#57394a','#63444d'];sod=['#351834','#502448','#632444','#84304d']
palette('dusk_sod_top',sod)
im=palette('dusk_sod_side',soil);d=ImageDraw.Draw(im)
for x in range(16):
 for y in range(rng.choice([3,4,4,5,7])):d.point((x,y),rng.choice(sod))
save('dusk_sod_side',im)
im=palette('sable_log',['#181320','#281b29','#36212e','#45303b']);d=ImageDraw.Draw(im)
for x in range(16):
 for y in [0,8]:
  c=rng.choice(['#201621','#4e3041','#160f1b','#593044'])
  d.line((x,y,x,y+rng.randint(3,10)),c)
d.line([(4,2),(4,7),(5,8),(5,9)],'#9c3250');d.line([(12,10),(12,13),(11,14)],'#77223c');save('sable_log',im)
im=palette('sable_log_top',soil);d=ImageDraw.Draw(im)
for r,c in enumerate(['#1d1720','#362531','#70424c','#563040','#7c454e','#673041','#a4495b','#6c2536']):d.rectangle((r,r,15-r,15-r),outline=c)
save('sable_log_top',im)
for name,cols in [('garnet_leaves',['#361027','#601535','#a01e41','#d83b59']),('wine_leaves',['#220f29','#421633','#68183c','#991e4f']),('pale_leaves',['#223044','#304963','#6891a0','#94bec4'])]:
 im=palette(name,cols);d=ImageDraw.Draw(im)
 for i in range(33):
  x=rng.randrange(16);y=rng.randrange(16)
  d.line([(x,y),(x+1,y),(x+1,y+1)],cols[rng.choice([1,2,3])]);d.point((x+2,y+1),cols[0])
 for i in range(40):d.point((rng.randrange(16),rng.randrange(16)),(0,0,0,0))
 save(name,im)
im=palette('night_road',['#312536','#504353','#574955','#5d5260']);d=ImageDraw.Draw(im)
for j in range(4):
 for x in range(-4 if j%2 else 0,16,8):
  y=j*4;d.line([(x,y+3),(x,y),(x+7,y)],'#281e2b');d.line((x+2,y+1,x+5,y+1),'#786470')
for x,y in [(1,8),(9,2),(6,14)]:d.line((x,y,x+1,y),'#ad3452')
save('night_road',im)
im=Image.new('RGBA',(16,16),'#181320');d=ImageDraw.Draw(im)
for x in [2,7,12]:
 d.rectangle((x,3,x+2,12),'#c22350');d.rectangle((x,5,x+2,10),'#ff803c');d.line((x+1,6,x+1,9),'#fff1ab')
for y in [1,13]:
 d.line((0,y,15,y),'#af6f4f');d.line((0,y+1,15,y+1),'#764343')
save('vesper_lamp',im)
for id in ['mourning_grass','heart_bloom','ghost_bloom']:
 im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
 for j in range(7):
  x=1+j*2;y=rng.randint(5,12);a=1 if x>7 else -1
  d.line([(x-a,15),(x,11),(x+a,y)],rng.choice(['#652148','#84345a','#572354']),2);d.point((x+a,y),'#d4496a')
 if id!='mourning_grass':
  bright,main,shadow=('#ffb58b','#f03a54','#b51541') if id=='heart_bloom' else ('#efffff','#8cf7fa','#278bb9')
  d.line([(8,15),(8,7),(7,4)],'#753551',2)
  d.polygon([(3,2),(6,4),(8,1),(10,4),(12,2),(11,7),(8,9),(5,7)],shadow);d.polygon([(5,3),(8,5),(11,3),(9,7),(7,7)],main);d.line((7,4,8,6),bright,2)
 save(id,im)
blocks=['sable_log','garnet_leaves','wine_leaves','pale_leaves','dusk_sod','mourning_grass','heart_bloom','night_road','vesper_lamp','ghost_bloom']
for id in blocks:
 n='noctis:'+id;t='noctis:block/'+id
 lang['block.noctis.'+id]=id.replace('_',' ').title()
 m=dict(parent='minecraft:block/cube_all',textures=dict(all=t))
 if id=='sable_log':m=dict(parent='minecraft:block/cube_column',textures=dict(end=t+'_top',side=t))
 if id=='dusk_sod':m=dict(parent='minecraft:block/cube_bottom_top',textures=dict(top=t+'_top',side=t+'_side',bottom='minecraft:block/dirt'))
 if id.endswith('bloom') or id=='mourning_grass':m=dict(parent='minecraft:block/cross',textures=dict(cross=t),render_type='minecraft:cutout')
 if id.endswith('leaves'):m.update(render_type='minecraft:cutout')
 put(A/'models/block'/(id+'.json'),m)
 put(A/'blockstates'/(id+'.json'),dict(variants={'':dict(model=t)}))
 put(A/'items'/(id+'.json'),dict(model=dict(type='minecraft:model',model=t)))
 put(D/'loot_table/blocks'/(id+'.json'),dict(type='minecraft:block',pools=[dict(rolls=1,entries=[dict(type='minecraft:item',name=n)],conditions=[dict(condition='minecraft:survives_explosion')])]))
for l in ['pt_br','en_us']:put(A/'lang'/(l+'.json'),lang)
for id,choices in [('leaves',blocks[1:4]),('mineable/axe',['sable_log']),('mineable/shovel',['dusk_sod']),('mineable/hoe',blocks[1:4])]:
 put(R/'data/minecraft/tags/block'/(id+'.json'),dict(replace=False,values=['noctis:'+s for s in choices]))
put(W/'configured_feature/evershade.json',dict(type='noctis:evershade',config={}))
put(W/'placed_feature/evershade.json',dict(feature='noctis:evershade',placement=[]))
for p in (W/'biome').glob('*.json'):
 b=read(p);id=p.stem
 if id not in ('moon_grotto','vein_hollows'):
  b['features'][9]=[v for v in b['features'][9] if v!='noctis:evershade' and 'dark_forest_vegetation' not in v and not (id=='gilded_hollow' and 'trees_taiga' in v)]
  b['features'][9].insert(0,'noctis:evershade')
  b['attributes']['minecraft:visual/sky_color']={'bosque_rubro':'#2c133f','vale_lunar':'#21234a','ashen_moor':'#331932','gilded_hollow':'#493047'}[id]
  b['attributes']['minecraft:visual/fog_color']={'bosque_rubro':'#aa4760','vale_lunar':'#635c90','ashen_moor':'#71314f','gilded_hollow':'#b36358'}[id]
  put(p,b)
sky=dict(ambient_light=.15,default_clock='minecraft:overworld',has_ceiling=False,has_ender_dragon_fight=False,has_skylight=True,has_fixed_time=True,height=384,min_y=-64,logical_height=384,infiniburn='#minecraft:infiniburn_overworld',coordinate_scale=1.0,monster_spawn_block_light_limit=0,monster_spawn_light_level=dict(type='minecraft:uniform',max_inclusive=7,min_inclusive=0),timelines=[],attributes={'minecraft:gameplay/sky_light_level':5.0,'minecraft:gameplay/bed_rule':dict(can_sleep='never',can_set_spawn='never'),'minecraft:gameplay/respawn_anchor_works':False})
for k,v in dict(ambient_light_color='#34253f',cloud_color='#a0ca647e',cloud_height=171.0,fog_color='#8c405f',sky_color='#34143e',sun_angle=94.0,moon_angle=274.,star_angle=42.,star_brightness=.6,sunrise_sunset_color='#bdff5233',sky_light_color='#ffb6ab',sky_light_factor=.62).items():sky['attributes']['minecraft:visual/'+k]=v
put(D/'dimension_type/evershade.json',sky)
dim=read(D/'dimension/limiar.json');dim['type']='noctis:evershade';put(D/'dimension/limiar.json',dim)
p=Path('src/gametest/resources/data/minecraft/worldgen/world_preset/flat.json');f=read(p);f['dimensions']['noctis:limiar']=dim;put(p,f)

