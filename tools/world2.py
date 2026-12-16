from items import *
from nbtlib import Compound,Int,List,Double,Byte,File,String
from copy import deepcopy
import math
dim=read(D+'dimension/limiar');table=[]
for idx,(id,title,temp,hum,depth,tint,base) in enumerate([
 ('bosque_rubro','Crimson Grove',.3,-.38,0,'#972640','bosque_rubro'),
 ('vale_lunar','Moonlit Vale',-.45,.32,0,'#476c85','vale_lunar'),
 ('ashen_moor','Ashen Moor',-.32,-.4,0,'#634452','bosque_rubro'),
 ('gilded_hollow','Gilded Hollow',.4,.4,0,'#ad662b','vale_lunar'),
 ('vein_hollows','Vein Hollows',.2,0,.88,'#b33b53','dripstone_caves'),
 ('moon_grotto','Moon Grotto',-.35,0,.88,'#2385ae','lush_caves')]):
 lang['biome.noctis.'+id]=title
 b=read(W+'biome/'+base) if idx<4 else json.load(open('build/baseline/data/minecraft/worldgen/biome/'+base+'.json'))
 if idx>=2:
  b['effects']={'grass_color':tint,'foliage_color':tint,'water_color':['#48334e','#417476','#862344','#1a5383'][idx-2]}
  b['attributes']={'minecraft:visual/sky_color':tint,'minecraft:visual/fog_color':['#76617b','#d58e66','#732641','#3a6988'][idx-2]}
  if idx==3:b.update(temperature=.75,downfall=.34)
  if idx==2:b['features'][9]=['minecraft:glow_lichen','minecraft:patch_grass_plain','minecraft:patch_pumpkin']
  if idx>=4:
   c=json.load(open('build/baseline/data/minecraft/worldgen/configured_carver/cave.json'));c['config']['probability']=.26
   c['config']['horizontal_radius_multiplier'].update(min_inclusive=1.2,max_exclusive=2.0)
   c['config']['y']['max_inclusive']={'absolute':34};write(W+'configured_carver/'+id,c)
   b['carvers']=[no(id)]
  else:b['carvers']=['minecraft:cave','minecraft:cave_extra_underground','minecraft:canyon']
 b['features'][6]=[x for x in b['features'][6] if not x.startswith('noctis:')]+[no(g+'_ore') for g in gems]
 write(W+'biome/'+id,b)
 table.append(dict(biome=no(id),parameters=dict(temperature=temp,humidity=hum,continentalness=.12,erosion=0,depth=depth,weirdness=0,offset=0)))
dim['generator']['biome_source']['biomes']=table;write(D+'dimension/limiar',dim)
for l in ['en_us','pt_br']:write(A+'lang/'+l,lang)
flat=json.load(open('build/baseline/data/minecraft/worldgen/world_preset/flat.json'));flat['dimensions']['noctis:limiar']=dim
Path('src/gametest/resources/data/minecraft/worldgen/world_preset/flat.json').write_text(json.dumps(flat))
def state(k):
 name,_,props=k.partition('|')
 data=Compound(Name=String(name))
 if props:data['Properties']=Compound({v.split('=')[0]:String(v.split('=')[1]) for v in props.split(',')})
 return data
def site(name,clan,N,kind,spacing,idx):
 town=kind in ['city','hamlet'];cat=kind=='cathedral'
 M=N//2;blocks={};palette=[];entities=List[Compound]();loot=[]
 wall=['deepslate_bricks','stone_bricks','tuff_bricks'][clan];roof=['crimson_planks','dark_prismarine','dark_oak_planks'][clan]
 beam=['polished_blackstone_bricks','stripped_spruce_log','dark_oak_log'][clan]
 window=['red_stained_glass','light_blue_stained_glass','orange_stained_glass'][clan]
 paving=no(mats[clan]);lamp='soul_lantern' if clan==1 else 'lantern';dark='deepslate_tiles'
 def b(x,y,z,k):
  if 0<=x<N and 0<=z<N and y>=0:blocks[(x,y,z)]=k
 def fill(x1,y1,z1,x2,y2,z2,k):
  for x in range(x1,x2+1):
   for z in range(z1,z2+1):
    for y in range(y1,y2+1):b(x,y,z,k)
 def pole(x,z,h):
  fill(x,1,z,x,h,z,'polished_blackstone_wall');b(x,h+1,z,lamp)
 def tower(x,z,h,w):
  for y in range(1,h+1):
   for a in range(-w,w+1):
    for u,v in [(a,w),(a,-w),(w,a),(-w,a)]:
     k=beam if abs(a)==w else 'shroomlight' if a==0 and y%6 in [3,4] else wall
     b(x+u,y,z+v,k)
  fill(x-w-1,h,z-w-1,x+w+1,h,z+w+1,dark)
  for r in range(w,-1,-1):
   y=h+1+3*(w-r)
   fill(x-r,y,z-r,x+r,y+2,z+r,roof)
   for a in [-r,r]:
    for u in [-r,r]:fill(x+a,y,z+u,x+a,y+2,z+u,dark)
  y=h+3*w+4
  fill(x,y,z,x,y+2,z,'iron_bars');b(x,y+3,z,'gold_block' if cat else 'lantern')
 def house(x,z,w,h,face):
  for j in range(-w,w+1):
   for k in range(-w,w+1):
    if max(abs(j),abs(k))==w:
     for y in range(1,h+1):
      if j==0 and k==face*w and y<4:continue
      mat=beam if abs(j)==abs(k) or y%5==0 else window if y%5 in [2,3] and (abs(j)==2 and abs(k)==w or abs(k)==2 and abs(j)==w) else wall if y<=4 else 'stripped_dark_oak_wood'
      b(x+j,y,z+k,mat)
    else:
     if h>6:b(x+j,5,z+k,'spruce_planks')
    b(x+j,0,z+k,'spruce_planks')
  for j in range(-w-1,w+2):
   y=h+1+w-abs(j)
   fill(x+j,y,z-w-1,x+j,y+1,z+w+1,roof)
   for k in [-w,w]:
    fill(x+j,h+1,z+k,x+j,y-1,z+k,beam if j%3==0 else 'spruce_planks')
    b(x+j,y,z+k+(1 if k>0 else -1),dark)
  fill(x+w-1,h,z+1,x+w-1,h+w+2,z+1,'bricks')
  b(x,4,z+face*(w+1),lamp)
  b(x-2,1,z,'crafting_table');b(x+2,1,z,'barrel');b(x+2,2,z,lamp);b(x,1,z-face*(w-1),'bookshelf')
  if h>6:
   for y in range(1,7):b(x, y,z-face*(w-1),'scaffolding')
  b(x,3,z,'shroomlight')
 def marker(x,z):
  nbt=Compound(id=String('minecraft:armor_stand'),Invisible=Byte(1),Marker=Byte(1),Invulnerable=Byte(1),NoGravity=Byte(1),Tags=List[String]([String('noctis_post'),String(['vesper','fang','dawn'][clan])]))
  entities.append(Compound(pos=List[Double]([x+.5,1.,z+.5]),blockPos=List[Int]([x,1,z]),nbt=nbt))
 for x in range(N):
  for z in range(N):
   b(x,0,z,paving if min(abs(x-M),abs(z-M))<=2 else rng.choice([wall,wall,'cobblestone','andesite']))
   for y in range(1,12):b(x,y,z,'air')
   if z==0 and x==M:b(x,0,z,paving)
   if x in (0,N-1) or z in (0,N-1):
    fill(x,0,z,x,1,z,beam)
    if abs(x-M)<3 or abs(z-M)<3:b(x,1,z,'air')
 # Architectural kit. All height coordinates relative to plaza paving.
 def setpath(x,z,material):b(x,0,z,material)
 def stairs(base,side,top=False):return base+'_stairs|facing='+side+',half='+('top' if top else 'bottom')
 def arch(x,y,z,width,straight,material,trim):
  for dx in range(-width,width+1):
   peak=y+straight+width-abs(dx)
   if material:fill(x+dx,y,z,x+dx,peak,z,material)
   b(x+dx,peak+1,z,trim)
   if dx:b(x+dx,peak,z,stairs('stone_brick','west' if dx<0 else 'east',True))
  for u in [x-width-1,x+width+1]:
   fill(u,y,z,u,y+straight+1,z,trim)
   b(u,y+straight,z,'chiseled_stone_bricks')
 def tree(x,z,h,species):
  leaves=species+'_leaves|persistent=true'
  for y in range(3,h+2):
   r=(2 if y<h-1 else 1) if species!='spruce' else max(1,(h-y)//3+1-(y%2))
   for u in range(-r,r+1):
    for v in range(-r,r+1):
     if abs(u)+abs(v)>r*1.55 and rng.random()<.86:continue
     if (x+u,y,z+v) not in blocks or blocks[(x+u,y,z+v)]=='air':b(x+u,y,z+v,leaves)
  fill(x,1,z,x,h-1,z,species+'_log')
 def hedge(x,z):
  b(x,1,z,'azalea_leaves|persistent=true')
  if rng.random()>.6:b(x,2,z,'flowering_azalea_leaves|persistent=true')
 def light(x,z):
  b(x,1,z,'chiseled_stone_bricks');fill(x,2,z,x,4,z,'dark_oak_fence')
  b(x,5,z,'polished_blackstone_slab')
  for u in [x-1,x+1]:
   b(u,4,z,'dark_oak_fence');b(u,3,z,lamp+'|hanging=true')
 def finial(x,y,z):
  b(x,y,z,'chiseled_deepslate');b(x,y+1,z,'deepslate_tile_wall');b(x,y+2,z,'iron_bars');b(x,y+3,z,'end_rod')
 def spire(x,z,y,r,mat):
  for t in range(r*3+3):
   w=max(0,r-(t+1)//3)
   for i in range(-w,w+1):
    for j in range(-w,w+1):
     if abs(i)+abs(j)>w*1.65:continue
     b(x+i,y+t,z+j,dark if abs(i)==abs(j) or i==0 or j==0 else mat)
  b(x,y+r*3+3,z,'gold_block');fill(x,y+r*3+4,z,x,y+r*3+6,z,'iron_bars')
 def belltower(x,z,h,r):
  for y in range(1,h+1):
   for j in range(-r,r+1):
    for side in [-1,1]:
     for u,v in [(j,r*side),(r*side,j)]:
      k=rng.choice([wall,wall,'polished_deepslate','deepslate_tiles'])
      if abs(j)==r:k='polished_basalt'
      if abs(j)==2:k='tuff_bricks'
      if y%9 in [0,1]:k='chiseled_tuff_bricks' if y%9==0 else dark
      if abs(j)<=1 and y%9 in range(3,8-abs(j)):k=window if abs(j)==1 else 'ochre_froglight' if y%9==5 else 'iron_bars'
      if y>=h-6 and abs(j)<=1 and y<h-1:k='air'
      b(x+u,y,z+v,k)
   if y in [2,9,18,h-7,h-1]:
    for u in range(-r-1,r+2):
     for v in [-r-1,r+1]:
      b(x+u,y,z+v,'polished_blackstone_brick_slab')
      b(x+v,y,z+u,'polished_blackstone_brick_slab')
  fill(x-r,h,z-r,x+r,h,z+r,dark)
  fill(x,h-5,z,x,h-1,z,'iron_chain');b(x,h-5,z,'shroomlight')
  for s in [-1,1]:
   for t in [-1,1]:
    u=x+s*r;v=z+t*r
    fill(u,1,v,u,h+1,v,'polished_basalt');finial(u,h+1,v)
    for y in [3,10,19,h-5]:
     b(u,y,v+t,'chiseled_deepslate');b(u,y+1,v+t,lamp)
  spire(x,z,h+1,r,roof)
 if cat:
  # Nave and side aisles
  for x in range(-12,13):
   for z in range(8,N-7):
    b(M+x,0,z,'polished_blackstone' if (abs(x)+z)%2 else 'polished_deepslate')
    if abs(x)<=2:b(M+x,1,z,'red_carpet' if abs(x)!=2 else 'black_carpet')
    if x%6==0 and z%6==0:b(M+x,0,z,'shroomlight')
    for y in range(1,23):
     if abs(x)==12 or z in [8,N-8]:
      mat=rng.choice([wall,wall,wall,wall,dark,'polished_deepslate'])
      if abs(x)==12:
       a=abs(z%8-4)
       if a<=2 and (4<=y<13-a or 15<=y<=20-a):
        mat='red_stained_glass' if a==1 else 'purple_stained_glass' if a==2 else 'ochre_froglight' if y%4==0 else 'yellow_stained_glass'
       if a==4:mat='polished_basalt'
       if y in [2,14,21]:mat='chiseled_tuff_bricks'
      b(M+x,y,z,mat)
    peak=33-abs(x)
    if z in [8,N-8]:fill(M+x,22,z,M+x,peak,z,wall if x%4 else beam)
    fill(M+x,peak,z,M+x,peak+1,z,roof if z%7 and abs(x)%6 else dark)
    b(M+x,peak+2,z,stairs('crimson' if z%7 else 'deepslate_tile','east' if x<0 else 'west'))
  for s in [-1,1]:
   for z in range(12,N-10,8):
    x=M+s*13
    fill(x,1,z,x,23,z,'polished_basalt');finial(x,23,z)
    for j in range(1,7):
     y=19-j*2
     fill(x+s*j,y,z,x+s*j,y+1,z,'tuff_bricks')
     b(x+s*j,y+2,z,stairs('deepslate_tile','west' if s>0 else 'east'))
    fill(x+6*s,1,z,x+6*s,12,z,wall);finial(x+6*s,13,z)
    # Interior fan vaults and paired seats
    u=M+s*8;fill(u,1,z,u,22,z,'polished_basalt')
    for y in [1,3,12,18]:
     fill(u-1,y,z-1,u+1,y,z+1,'polished_blackstone_bricks')
    for j in range(8):
     fill(u-s*j,19+j,z,u-s*j,20+j,z,'tuff_bricks')
    for k in [z-1,z+2]:
     for j in range(3,8):
      b(M+s*j,1,k,stairs('dark_oak','north'));b(M+s*j,1,k-1,'dark_oak_slab')
    b(u-s,4,z,'lantern')
   for z in range(9,N-8):
    b(M+s*13,14,z,'polished_blackstone_brick_slab');b(M+s*13,22,z,'deepslate_tile_slab')
  for z in [16,24,32,40]:
   fill(M,15,z,M,32,z,'iron_chain')
   for u,v in [(2,0),(-2,0),(0,2),(0,-2),(1,0),(-1,0),(0,1),(0,-1)]:
    b(M+u,15,z+v,'dark_oak_fence');b(M+u,14,z+v,'lantern|hanging=true')
   b(M,15,z,'gold_block')
  # Layered entrance and recessed rose window
  for z in [8,N-8]:
   for x in range(-7,8):
    for dy in range(-7,8):
     r=math.hypot(x,dy);theta=math.atan2(dy,x)
     if r>7.25:continue
     mat=dark if r>6.4 or 4.7<r<5.1 else 'orange_stained_glass' if r<1.4 else 'shroomlight' if r<2 or abs(math.sin(6*theta))<.28 else 'red_stained_glass' if r<4.7 else 'purple_stained_glass'
     b(M+x,19+dy,z,mat)
     if mat==dark:b(M+x,19+dy,z-1,'polished_tuff')
     if mat.endswith('glass'):b(M+x,19+dy,z+1,'ochre_froglight')
  for k in range(3):arch(M,1,8-k,3+k,5,'air',['polished_blackstone_bricks','tuff_bricks','polished_basalt'][k])
  for j in range(-7,8):
   y=33-abs(j)
   fill(M+j,y,6,M+j,y+1,8,'polished_blackstone_bricks')
   b(M+j,y+2,6,stairs('stone_brick','east' if j<0 else 'west'))
   if j%2==0:fill(M+j,27,7,M+j,y-1,7,'polished_basalt')
  for s in [-1,1]:
   for z in [8,N-8]:belltower(M+s*12,z,32 if z==8 else 24,4)
   x=M+s*7
   fill(x,1,5,x,27,5,'polished_basalt');finial(x,28,5)
   for y in [1,9,15,22,26]:
    fill(x-1,y,4,x+1,y,6,'chiseled_tuff_bricks')
   for y in [2,10,16,23]:b(x,y,4,'lantern')
   for u in [-1,0,1]:
    x=M+s*12+u
    fill(x,10+abs(u),3,x,18,3,'red_wool' if u==0 else 'red_concrete')
    b(x,16,3,'yellow_wool')
    if u==0:fill(x,13,3,x,17,3,'yellow_wool')
   for x in [M+s*4,M+s*17]:light(x,2)
   for u in [20,23]:
    for z in [5,17,27,39,46]:tree(M+s*u,z,9+(z%4),'spruce')
   for j in range(5,21):hedge(M+s*j,1)
   for z in range(10,N-11,5):
    b(M+s*10,1,z,'bookshelf');b(M+s*10,2,z,'bookshelf');b(M+s*10,3,z,'lantern')
  fill(M,35,6,M,40,6,'gold_block');fill(M-2,38,6,M+2,38,6,'gold_block')
  fill(M-6,1,N-15,M+6,1,N-9,'polished_blackstone_bricks')
  fill(M-4,2,N-13,M+4,2,N-9,'red_wool')
  b(M,3,N-11,no('pact_altar'));marker(M,M)
  for j in [-3,3]:b(M+j,3,N-11,'barrel');b(M+j,4,N-11,'lantern')
 elif town:
  # Each parcel has its own height, trade, palette and roof pitch.
  def manor(x,z,w,q,levels,style,face):
   h=levels*5
   white=['calcite','white_terracotta','stripped_birch_wood','mushroom_stem'][style%4]
   wood=['dark_oak','spruce','dark_oak','spruce'][style%4]
   tile=[['crimson','deepslate_tile','dark_oak','nether_brick'],['dark_prismarine','deepslate_tile','spruce','dark_oak'],['spruce','brick','dark_oak','mud_brick']][clan][style%4]
   for i in range(-w,w+1):
    for j in range(-q,q+1):
     b(x+i,0,z+j,wood+'_planks')
     for y in range(1,h+1):
      if y%5==0:b(x+i,y,z+j,wood+'_planks')
      if abs(i)!=w and abs(j)!=q:continue
      if i==0 and j==face*q and y<4:continue
      a=i if abs(j)==q else j
      k=wall if y<5 else white
      if y%5 in [2,3] and abs(a)==2:k='yellow_stained_glass' if y%5==3 else 'ochre_froglight'
      if abs(i)==w and abs(j)==q or a%4==0 or y%5==0:k=wood+'_log'
      if y==1:k='stone_bricks'
      b(x+i,y,z+j,k)
   for i in range(-w-1,w+2):
    y=h+w+2-abs(i)
    for j in range(-q-1,q+2):
     k='deepslate_tile' if abs(j)==q+1 else tile
     b(x+i,y,z+j,stairs(k,'east' if i<0 else 'west') if i else dark)
     b(x+i,y-1,z+j,stairs(k,'west' if i<0 else 'east',True))
    for s in [-1,1]:
     for Y in range(h+1,y-1):b(x+i,Y,z+s*q,wood+'_log' if i%3==0 else 'shroomlight' if abs(i)==1 and Y==h+2 else white)
     if i==0:finial(x,y,z+s*(q+1))
   for s in [-1,1]:
    for a in [-2,2]:
     for y in range(1,h,5):
      b(x+a,y,z+s*(q+1),'spruce_trapdoor')
      b(x+a,y+1,z+s*(q+1),'flower_pot' if y==1 else 'potted_red_tulip')
      b(x+a,y+3,z+s*(q+1),'dark_oak_slab')
    for j in range(-q,q+1):
     b(x+s*(w+1),5,z+j,'dark_oak_slab')
     if j%3==0:b(x+s*(w+1),4,z+j,stairs('spruce','east' if s<0 else 'west',True))
    for j in [-q,q]:
     fill(x+s*w,1,z+j,x+s*w,h,z+j,'dark_oak_log')
     b(x+s*w,1,z+j,'chiseled_stone_bricks')
     b(x+s*w,4,z+j+(1 if j>0 else -1),'lantern')
   # Sheltered shopfront and furnishings
   for a in range(-3,4):
    for j in [1,2]:b(x+a,5-j,z+face*(q+j),['red_wool','cyan_wool','green_wool'][clan] if a%2 else 'white_wool')
    if abs(a)==3:fill(x+a,1,z+face*(q+2),x+a,3,z+face*(q+2),'spruce_fence')
   b(x-2,1,z,'barrel');b(x-2,2,z,'lantern');b(x+2,1,z,['smoker','cartography_table','loom','fletching_table'][style%4])
   fill(x-2,1,z-face*(q-1),x+1,2,z-face*(q-1),'bookshelf')
   for j in range(1,h,5):
    b(x,j+3,z,'lantern|hanging=true');b(x,j+4,z,'iron_chain');b(x+1,j,z,'crafting_table')
   if levels>1:
    for y in range(1,h-3):b(x+w-1,y,z,'scaffolding')
   fill(x+2,h,z-2,x+2,h+w+3,z-2,'bricks')
   b(x+2,h+w+4,z-2,'brick_slab')
   if style%2:b(x+2,h+w+5,z-2,'campfire')
  if clan==0:
   for i,(x,z,w,q,levels) in enumerate([(9,10,5,5,2),(24,9,5,4,3),(43,10,6,5,2),(56,11,4,5,1),(9,30,5,6,3),(54,32,6,5,2),(10,53,6,5,2),(26,53,5,5,2),(52,53,6,5,3)]):
    manor(x,z,w,q,levels,i,1 if z<30 else -1)
   belltower(40,51,24,4)
   for x in [20,44]:
    for z in [22,42]:light(x,z)
   for x in [3,N-4]:
    for z in [3,N-4]:tower(x,z,12,2)
  elif clan==1:
   for i,(x,z) in enumerate([(10,12),(32,11),(54,12),(11,49),(53,49)]):manor(x,z,6,5,1+i%2,i,1 if z<30 else -1)
   for x in [5,59]:belltower(x,31,15,3)
   manor(M,52,8,6,2,0,-1)
   for z in [23,39]:
    for x in [15,49]:tree(x,z,14,'spruce')
  else:
   for i,(x,z) in enumerate([(8,12),(22,9),(53,13),(9,33),(50,52),(23,52)]):manor(x,z,5+(i%2),4+i%2,1+(i%3==1),i,1 if z<30 else -1)
   # Timber watchtower and grain field
   tower(54,34,13,3)
   for x in range(33,42):
    for z in range(46,60):
     b(x,0,z,'farmland|moisture=7');b(x,1,z,'wheat|age=7')
     if x==37:b(x,0,z,'water');b(x,1,z,'air')
   for x in [32,42]:
    for z in range(45,61):b(x,1,z,'oak_fence')
   for x,z in [(6,49),(12,53),(18,22),(45,25),(39,11),(45,38),(18,34),(58,43)]:tree(x,z,7,'oak')
  # Irregular garden beds and clustered trees
  for x in range(2,N-2):
   for z in range(2,N-2):
    if blocks.get((x,1,z))!='air' or blocks.get((x,0,z)) not in [wall,'cobblestone','andesite',paving]:continue
    if min(abs(x-M),abs(z-M))<3 or abs(x-M)+abs(z-M)<14:
     b(x,0,z,rng.choice([paving,paving,'stone_bricks','polished_andesite']));continue
    if (math.sin(z*.4)+math.cos(x*.45)>.67 or min(x,z,N-x,N-z)<4):
     b(x,0,z,'grass_block')
     if rng.random()<.26:b(x,1,z,rng.choice(['short_grass','fern','poppy','cornflower']))
  for x,z in [(18,5),(3,20),(5,42),(58,22),(44,59),(17,59),(60,58)]:
   tree(x,z,rng.randrange(7,13),'spruce' if clan!=2 else 'oak')
  # Two market stalls
  for x,z in [(22,30),(42,31)]:
   for i in range(-3,4):
    for j in range(-2,3):
     b(x+i,5-abs(j)//2,z+j,'white_wool' if i%2 else 'red_wool' if x==22 else 'blue_wool')
     if abs(j)==2 and abs(i)==3:fill(x+i,1,z+j,x+i,4,z+j,'spruce_fence')
    b(x+i,1,z,'barrel' if i==2 else 'spruce_planks')
   b(x,2,z,'potted_allium');b(x-2,2,z,'lantern')
  for u in range(-4,5):
   for v in range(-4,5):
    r=math.hypot(u,v)
    if r<=4.4:b(M+u,1,M+v,'chiseled_stone_bricks' if r>3.3 else 'water')
  fill(M,1,M,M,7,M,beam)
  for x,z in [(M+1,M),(M-1,M),(M,M+1),(M,M-1)]:
   b(x,4,z,'stone_brick_slab');b(x,5,z,'water')
  spire(M,M,7,2,dark)
  for x in [M-5,M+5]:
   for z in [22,40]:light(x,z)
  marker(M,M-8);b(M+2,1,M+6,no('blood_press'));b(M+3,1,M+6,'redstone_block')
  for x in range(N):
   for z in [0,N-1]:
    if abs(x-M)>3:
     fill(x,1,z,x,2,z,beam)
     if x%3==0:b(x,3,z,'stone_brick_wall')
  for s in [-1,1]:
   x=M+s*6
   tower(x,3,9,2)
   b(x,4,0,'lantern')
  arch(M,1,2,3,4,None,'stone_bricks')
  fill(M-4,8,2,M+4,8,4,dark)
  for j in range(-4,5,2):b(M+j,9,2,'stone_brick_wall')

 else:
  if kind=='spire':tower(M,M+3,16,3)
  else:house(M,M+4,5,6,-1)
  for x in [3,N-4]:
   tower(x,3,7,1);pole(x,N-4,4)
  marker(M,5);b(M+3,1,5,no('pact_altar'))
 entries=List[Compound]()
 for pos,k in sorted(blocks.items(),key=lambda q:q[0][1]):
  k=mc(k) if ':' not in k else k
  if k not in palette:palette.append(k)
  entry=Compound(pos=List[Int](pos),state=Int(palette.index(k)))
  if k==mc('barrel'):entry['nbt']=Compound(id=String('minecraft:barrel'),LootTable=String(no(name)))
  entries.append(entry)
 File(dict(size=List[Int]([N,1+max(p[1] for p in blocks),N]),blocks=entries,palette=List[Compound]([state(k) for k in palette]),entities=entities)).save(path(D+'structure/'+name+'.nbt'),gzipped=True)
 biome=[['minecraft:dark_forest','minecraft:pale_garden','minecraft:swamp'],['minecraft:taiga','minecraft:snowy_taiga','minecraft:grove','minecraft:old_growth_spruce_taiga','minecraft:snowy_plains'],['minecraft:plains','minecraft:meadow','minecraft:sunflower_plains','minecraft:savanna','minecraft:windswept_hills']][clan]  # Overworld biomes: the Limiar holds no cities (docs/LIMIAR.md)
 st=read(W+'structure/capela');st.update(biomes=list(biome),start_pool=no(name),project_start_to_heightmap='WORLD_SURFACE_WG',terrain_adaptation='beard_box')
 write(W+'structure/'+name,st)
 for k in ['template_pool']:
  a=json.loads(json.dumps(read(W+k+'/capela')).replace('noctis:capela',no(name)))
  write(W+k+'/'+name,a)
 write(D+'loot_table/'+name,dict(type=mc('chest'),pools=[dict(rolls=2,entries=[dict(type=mc('item'),name=no(x)) for x in [gems[clan],'blood_vial','ichor']])]))
 print(name,len(entries))
for i,args in enumerate([('scarlet_belfry',0,23,'spire',16),('winter_lodge',1,23,'keep',14),('ember_bastion',2,23,'keep',16),('vesper_city',0,65,'city',25),('blood_cathedral',0,53,'cathedral',19),('hunter_village',2,65,'hamlet',20),('fang_hold',1,65,'city',23)]):site(*args,i)


for key,names,spacing,separation,salt in [
 ('citadels',['blood_cathedral','vesper_city','hunter_village','fang_hold'],16,9,691214),
 ('sanctuaries',['winter_lodge','scarlet_belfry','ember_bastion'],10,5,824413)]:  # capela and circulo belong to noctis:limiar_sanctuaries (tools/limiar_structures.py)
 placement=dict(type=mc('random_spread'),spacing=spacing,separation=separation,salt=salt)
 if key=='sanctuaries':placement.update(exclusion_zone=dict(other_set=no('citadels'),chunk_count=5))
 write(W+'structure_set/'+key,dict(structures=[dict(structure=no(k),weight=1) for k in names],placement=placement))
