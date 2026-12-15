"""Rigid street grids with independently sampled plots. Foundation depths are local to each lot."""
import gzip,io,json,math,random
from pathlib import Path
import nbtlib as n
D=Path(__file__).resolve().parents[1]/'src/main/resources/data/noctis'
W=D/'worldgen'
OUT=D/'structure/wards'
OUT.mkdir(exist_ok=True)
(W/'template_pool/wards').mkdir(exist_ok=True)
def save(p,v):p.write_text(json.dumps(v,indent=2))
def pool(key,parts):
    entries=[]
    for loc in parts:
        entries.append(dict(weight=1,element=dict(element_type='minecraft:single_pool_element',location='noctis:wards/'+loc,processors='minecraft:empty',projection='rigid')))
    save(W/'template_pool'/(key+'.json'),dict(name='noctis:'+key,fallback='minecraft:empty',elements=entries))
def begin(w,h,d,depth,seed):
    global width,height,length,off,tiles,people,rng
    width,height,length,off=w,h,d,depth
    tiles={};people=[];rng=random.Random(seed)
    for x in range(w):
        for z in range(d):
            for y in range(-depth,0):b(x,y,z,stone)
            b(x,0,z,rng.choice([stone,stone,'andesite','polished_andesite']))
            for y in range(1,9):b(x,y,z,'air')
def b(x,y,z,key,props=None,tag=None):
    assert 0<=x<width and 0<=y+off<height and 0<=z<length,(x,y,z,key)
    tiles[x,y+off,z]=(key if ':' in key else 'minecraft:'+key,tuple(sorted((props or {}).items())),tag)
def prop(x,y,z,k,face='north'):b(x,y,z,'noctis:'+line+'_'+k,dict(facing=face))
def block(x,y,z,k):b(x,y,z,'noctis:'+line+'_'+k)
def pillar(x,z,h):
    for y in range(1,h+1):prop(x,y,z,'plinth' if y==1 else 'capital' if y==h else 'pillar')
def post(x,z):
    pillar(x,z,3);prop(x,4,z,'brazier')
def socket(x,z,direction,kind='',anchor='street'):
    # The named heart supports /place jigsaw previews. It is inert during layout selection.
    poolname='noctis:wards/'+line+'_'+kind if kind else 'minecraft:empty'
    payload=n.Compound(id=n.String('minecraft:jigsaw'),name=n.String('noctis:'+anchor),target=n.String('noctis:lot'),pool=n.String(poolname),joint=n.String('aligned'),selection_priority=n.Int(0),placement_priority=n.Int(0),final_state=n.String('minecraft:'+stone))
    b(x,0,z,'jigsaw',dict(orientation='up_north' if direction=='up' else direction+'_up'),payload)
def npc(x,z,role):
    faction=['vesper','frostfang','dawn'][c]
    tags=['noctis_npc',f'noctis_npc_{faction}_{role}_2']
    if role=='post':tags=['noctis_post',('vesper','fang','dawn')[c]]
    data=n.Compound(id=n.String('minecraft:armor_stand'),Invisible=n.Byte(1),Marker=n.Byte(1),Invulnerable=n.Byte(1),NoGravity=n.Byte(1),Tags=n.List[n.String](tags))
    people.append(n.Compound(pos=n.List[n.Double]([x+.5,off+1.,z+.5]),blockPos=n.List[n.Int]([x,off+1,z]),nbt=data))
def output(key):
    states={};pal=[];entries=n.List[n.Compound]()
    for pos,(ident,attrs,nbt) in sorted(tiles.items(),key=lambda kv:kv[0][1]):
        if (ident,attrs) not in states:
            states[ident,attrs]=len(pal)
            st=n.Compound(Name=n.String(ident))
            if attrs:st['Properties']=n.Compound({k:n.String(str(v)) for k,v in attrs})
            pal.append(st)
        e=n.Compound(pos=n.List[n.Int](pos),state=n.Int(states[ident,attrs]))
        if nbt is not None:e['nbt']=nbt
        entries.append(e)
    f=n.File(dict(DataVersion=n.Int(4786),size=n.List[n.Int]([width,height,length]),blocks=entries,palette=n.List[n.Compound](pal),entities=n.List[n.Compound](people)))
    buf=io.BytesIO();f.write(buf)
    (OUT/(key+'.nbt')).write_bytes(gzip.compress(buf.getvalue(),mtime=0))
    return key
def loot(x,z):
    b(x,1,z,'barrel',dict(facing='north'),n.Compound(id=n.String('minecraft:barrel'),LootTable=n.String('noctis:'+city)))
def lancet(x,y,z,art):
    for k in range(15):b(x+1-k%3,y+k//3,z,'noctis:'+art,dict(part=k,east='true',west='true',north='false',south='false',waterlogged='false'))
def glazing(x,y,z,art,rows=3,side=False):
    for k in range(3*rows):
        u=1-k%3
        b(x+(0 if side else u),y+k//3,z+(u if side else 0),'noctis:'+art,
          dict(part=(16 if rows==3 else 0)+k,east=str(not side).lower(),west=str(not side).lower(),
               north=str(side).lower(),south=str(side).lower(),waterlogged='false'))
def gable(x,z,w,d,y,mat,steep=1):
    for u in range(-w,w+1):
        h=y+(w-abs(u))*steep
        for v in range(-d,d+1):
            for j in range(steep):b(x+u,h+j,z+v,'deepslate_tiles' if abs(v)==d or not u else mat)
            if u:b(x+u,h+steep,z+v,'deepslate_tile_stairs',dict(facing='east' if u<0 else 'west'))
        if abs(u)<w:
            for side in (-1,1):
                for j in range(y,h):b(x+u,j,z+side*(d-1),wood if u%3==0 else wall)
    for v in (-d,d):prop(x,y+w*steep+steep,z+v,'roof_cross' if c!=1 else 'pinnacle')
def ledge(x,y,z,half='bottom'):
    b(x,y,z,['deepslate_tile_slab','spruce_slab','stone_brick_slab'][c],dict(type=half))
def stair(x,y,z,face,half='bottom',key=None):
    b(x,y,z,key or ['deepslate_tile_stairs','spruce_stairs','stone_brick_stairs'][c],dict(facing=face,half=half))
def needle(x,y,z,r,slender=2):
    # Faceted spire with flared eaves, lead ribs and a slender iron terminal.
    for j in range((r+1)*slender):
        radius=r-j//slender
        for dx in range(-radius,radius+1):
            for dz in range(-radius,radius+1):
                if abs(dx)+abs(dz)>radius*1.55:continue
                mat=stone if (dx==0 or dz==0 or abs(dx)==abs(dz)) else roof
                b(x+dx,y+j,z+dz,mat if j else stone)
    q=y+(r+1)*slender
    b(x,q,z,'polished_blackstone_wall')
    b(x,q+1,z,'iron_bars')
    if c!=1:prop(x,q+2,z,'roof_cross')
    else:prop(x,q+2,z,'pinnacle')
def tower(x,z,h,r):
    for y in range(1,h+1):
        for dx in range(-r,r+1):
            for dz in range(-r,r+1):
                if max(abs(dx),abs(dz))!=r or abs(dx)+abs(dz)==2*r:continue
                edge=min(abs(dx),abs(dz))
                key=stone if y%6 in (0,1) else wood if edge==r-1 else wall
                if not edge and y%6 in (2,3,4):
                    key='ochre_froglight' if y%6==2 else 'noctis:'+line+'_stained_glass'
                if y>=h-5 and y<h and edge<r-1:key='air'
                b(x+dx,y,z+dz,key)
        for side in (-1,1):
            for cross in (-1,1):
                u=x+side*(r-1);v=z+cross*(r-1)
                b(u,y,v,stone)
                if y<h-4:
                    b(x+side*r,y,z+cross*r,wood if c==1 else 'polished_basalt')
                    if y%6==1:b(x+side*r,y,z+cross*r,'chiseled_stone_bricks')
    for y in range(6,h-4,6):
        for j in range(-r+1,r):
            ledge(x+j,y,z-r-1,'top')
        for j in (-1,1):
            stair(x+j,y-1,z-r-1,'south','top')
        b(x,y+1,z-r-1,'stone_brick_wall')
    for j in range(-r+1,r):
        for side in (-1,1):
            ledge(x+j,h-5,z+side*r)
            ledge(x+side*r,h-5,z+j)
    for j in (-1,1):
        for k in (-1,1):
            u,v=x+j*r,z+k*r
            for y in range(h-4,h+2):b(u,y,v,'stone_brick_wall' if c!=1 else 'spruce_fence')
            prop(u,h+2,v,'pinnacle')
    for y in range(h-3,h):b(x,y,z,'iron_chain')
    prop(x,h-4,z,'pendant')
    needle(x,h+1,z,r,3 if c==0 else 2)
def arch(x,z,r,spring):
    for sign in (-1,1):
        pillar(x+sign*r,z,spring)
        for j in range(1,r+1):
            u=x+sign*(r-j)
            y=spring+j
            b(u,y,z,stone)
            stair(u,y-1,z,'east' if sign>0 else 'west','top')
            ledge(u,y+1,z)
    b(x,spring+r,z,'chiseled_stone_bricks')
    prop(x,spring+r+1,z,'pinnacle')
def rose(x,y,z,r):
    for u in range(-r,r+1):
        for v in range(-r,r+1):
            t=math.hypot(u,v)
            if t>r+.4:continue
            if t>=r-.55:
                b(x+u,y+v,z,stone)
                b(x+u,y+v,z-1,'polished_basalt' if c==0 else 'chiseled_stone_bricks')
            else:
                lead=abs(u)==abs(v) or not u or not v
                key=['red_stained_glass','light_blue_stained_glass','orange_stained_glass'][c]
                b(x+u,y+v,z,'ochre_froglight' if t<1 or not lead else stone)
                b(x+u,y+v,z-1,('yellow_stained_glass' if t<1 or lead else key))
def lot(i):

    # Three trades, a scholarly gallery, a terraced garden and a bell tower.
    begin(11,39,15,3,1090+c*20+i)
    socket(5,0,'north',anchor='lot')
    if i==6:
        # Open striped pavilion over a travelling apothecary or fur stall.
        for x in range(1,10):
            for z in range(4,11):
                b(x,0,z,floor)
                if z==7:prop(x,6,z,'tent_ridge')
                else:prop(x,7-abs(z-7),z,'tent_roof','north' if z<7 else 'south')
            for z in (4,10):
                if x in (1,5,9):
                    for y in range(1,4):prop(x,y,z,'tent_pole')
                else:prop(x,3,z,'valance','north' if z==4 else 'south')
            if x!=8:
                b(x,1,6,floor)
                prop(x,2,6,'wares' if x%3 else 'votives')
        for x in (2,8):
            prop(x,1,9,'hutch');prop(x,4,6,'pendant')
        npc(4,7,'merchant');loot(3,9)
        return output(line+'_bazaar')
    if i==5:
        tower(5,8,17+c*2,3)
        for x in (2,8):post(x,2)
        prop(5,5,4,'banner')
        return output(f'{line}_belfry')
    if i==4:
        for x in range(1,10):
            for z in range(2,14):
                if x in (4,5,6):continue
                b(x,0,z,'grass_block')
                if rng.random()<.32:b(x,1,z,rng.choice(['fern','poppy','cornflower']))
        for x in (2,8):
            for z in (4,8,12):
                pillar(x,z,5)
                prop(x,6,z,'pinnacle')
                if z<12:
                    for j in (1,2,3):b(x,5,z+j,wood)
                prop(x,3,z-1,'sconce')
        for z in (5,6,7):prop(3,1,z,'settle','east')
        for x in range(4,7):prop(x,1,11,'votives')
        return output(line+'_cloister')
    floors=([3,2,2,4],[1,2,1,2],[2,1,3,2])[c][i]
    h=floors*5
    for x in range(1,10):
        for z in range(3,14):
            for y in range(0,h+1,5):b(x,y,z,floor)
            if x not in (1,9) and z not in (3,13):continue
            for y in range(1,h+1):
                if z==3 and 4<=x<=6 and y<4:continue
                key=wood if x in (1,9) and z in (3,13) or y%5==0 else wall if y>=5 else stone
                if (z in (3,13) and x in (3,7) or x in (1,9) and z in (6,10)) and y%5 in (2,3):
                    key='ochre_froglight' if y%5==2 else 'noctis:'+line+'_stained_glass'
                b(x,y,z,key)
    for x in (1,9):
        for y in range(1,h+1):b(x,y,2,wood)
        prop(x,3,1,'sconce')
    for y in range(1,h,5):
        for x in (2,8):
            for z in (5,7,11):prop(x,y,z,'hutch' if z==11 else 'settle','east' if x==2 else 'west')
        for z in range(5,11):prop(5,y,z,'runner')
        prop(4,y,10,'desk')
        prop(4,y,9,'armchair','south')
        prop(5,y+3,8,'pendant')
        b(5,y+4,8,'iron_chain')
        for x in (3,7):prop(x,y+1,4,'curtain','south')
        if y>1:
            for z in (2,):
                for x in range(2,9):b(x,y-1,z,floor)
            for x in (2,8):prop(x,y,2,'torch')
            b(5,y+1,3,'chiseled_stone_bricks')
    if floors>1:
        for y in range(1,h-3):b(8,y,12,'scaffolding')
    for x in range(3,8):prop(x,4,2,'valance')
    for x in (3,7):
        for y in range(1,4):prop(x,y,2,'tent_pole')
    for x in range(3,8):
        if x==6:continue
        b(x,1,7,[floor,'polished_blackstone','bookshelf','chiseled_deepslate'][i])
        if x!=5:prop(x,2,7,['wares','votives','wares','torch'][i])
    b(5,1,11,['brewing_stand','smithing_table','lectern','loom'][i])
    loot(2,12)
    npc(5,8,['alchemist','smith','scholar','merchant'][i])
    gable(5,8,5,6,h+1,[roof,'deepslate_tiles',roof,stone][i],2 if i in (0,3) and c!=1 else 1)
    # Recessed shop entrances, projecting bays, gable trusses and a side turret.
    for u in (2,8):
        b(u,1,2,stone)
        b(u,2,2,'flower_pot')
        stair(u,4,2,'south','top')
    for y in range(5,h+1,5):
        for u in range(1,10):ledge(u,y,2,'top')
        for u in (2,4,6,8):stair(u,y-1,2,'south','top')
    if h>5:
        mid=3 if i%2 else 7
        for u in range(mid-1,mid+2):
            for z in (1,2):
                b(u,5,z,wood)
                b(u,9,z,wood)
                for y in (6,7,8):b(u,y,z,'noctis:'+line+'_stained_glass' if z==1 else wall)
            stair(u,10,1,'south')
            stair(u,4,1,'south','top')
        for u in (mid-1,mid+1):
            for y in (6,7,8):b(u,y,1,wood)
        b(mid,7,2,'ochre_froglight')
    for u in (-1,1):
        for j in range(1,5):
            b(5+u*j,h+5-j,2,wood)
    # Rear oriel, lintels and cantilevered upper storeys. Leave a gutter between plots.
    for level in range(0,h,5):
        for side in (-1,1):
            x=5+side*5
            face='east' if side<0 else 'west'
            for z in (4,8,12):
                for dy in range(1,5):b(x,level+dy,z,stone if level==0 else wood)
                stair(x,level+4,z,face,'top')
            for z in (6,10):
                for j in (-1,0,1):
                    ledge(x,level+1,z+j,'top')
                    stair(x,level+4,z+j,face)
                    if j:
                        for dy in (2,3):b(x,level+dy,z+j,wood)
                if (level+i+z)%3==0:b(x,level+2,z,'potted_fern')
            for z in range(3,14):ledge(x,level+5,z,'top')
            for j in (-1,0,1):
                u=5+2*side+j
                stair(u,level+4,14,'north')
                b(u,level+1,14,wood)
                for dy in (2,3):b(u,level+dy,14,wood if j else 'noctis:'+line+'_stained_glass')
        for u in (1,5,9):
            for dy in range(1,6):b(u,level+dy,14,stone if not level else wood)
    for u in (-1,1):
        for j in range(1,5):
            stair(5+u*j,h+5-j,14,'east' if u<0 else 'west')
        for j in range(1,4):b(5+u,h+j,13,'noctis:'+line+'_stained_glass')
    for j in range(1,5):b(5,h+j,14,wood)
    # Cross gables, individual lead caps and deep-set dormer lights.
    steep=2 if i in (0,3) and c!=1 else 1
    for z in ((5,10) if i%2==0 else (8,)):
        for q in (-1,1):
            for dz in range(-2,3):
                top=h+6-abs(dz)
                for d in range(2,6):
                    base=h+1+(5-d)*steep
                    if top<=base:continue
                    x=5+q*d
                    for y in range(base,top):
                        b(x,y,z+dz,wood if dz else 'ochre_froglight' if d==4 else 'noctis:'+line+'_stained_glass')
                    if dz:stair(x,top,z+dz,'north' if dz>0 else 'south',key='deepslate_tile_stairs')
                    else:b(x,top,z,'deepslate_tiles')
            ledge(5+q*5,h+1,z,'top')
    if i!=2:
        chimney=h+5+steep*3
        for y in range(h,chimney):b(7,y,12,'bricks' if y!=chimney-2 else 'stone_bricks')
        b(7,chimney,12,'campfire')
        for x,z in ((6,12),(8,12),(7,11),(7,13)):ledge(x,chimney-1,z,'top')
    for x in (0,10):
        for z in (1,2,13,14):
            b(x,0,z,'grass_block')
            for y in range(1,2+(x+z+i)%3):b(x,y,z,['azalea_leaves','spruce_leaves','flowering_azalea_leaves'][c],{'persistent':'true'})
    art=['vesper_moon' if i%2 else 'vesper_chalice','frost_moon','dawn_sun'][c]
    glazing(5,h+1,3,art,5 if steep==2 else 3)
    glazing(5,h+1,13,art,5 if steep==2 else 3)
    for level in range(0,h,5):
        for x in (1,9):
            for z in (6,10):
                for j in (-1,0,1):
                    for dy in (2,3):
                        b(0 if x==1 else 10,level+dy,z+j,'air')
                glazing(x,level+1,z,art,3,True)
    if h>5:
        for j in (-1,0,1):
            for dy in range(6,9):
                for depth in (2,3):b(mid+j,dy,depth,'air')
        glazing(mid,6,1,art)
    return output(line+['_distillery','_forge','_archive','_guildhall'][i])
def grand(alt):
    begin(31,52,22,3,c+300)
    socket(15,0,'north',anchor='lot')
    h=[16,10,13][c]+alt*2
    for u in range(-8,9):
        for z in range(4,21):
            b(15+u,0,z,floor)
            if abs(u)<=1:prop(15+u,1,z,'runner')
            if abs(u)==8 or z in (4,20):
                for y in range(1,h+1):
                    if z==4 and abs(u)<=2 and y<7-abs(u):continue
                    k=stone if y%6==0 or y==1 else wall
                    if abs(u)==8 and z%4==2 and y in range(3,9):k='noctis:'+line+'_stained_glass'
                    b(15+u,y,z,k)
    for side in (-1,1):
        for z in (5,10,15,20):
            pillar(15+9*side,z,h-2)
            pillar(15+6*side,z,h)
            prop(15+6*side,4,z-1,'sconce')
            for k in range(6):b(15+side*(6-k),h+k,z,wood)
        for z in (7,9,12,14):
            for j in (2,3,4,5):
                prop(15+side*j,1,z,'pew_'+('middle' if j in (3,4) else 'left' if (j==2)==(side==1) else 'right'),'south')
        for z in (5,17):tower(15+side*12,z,[25,12,19][c]+(4 if (side>0)==bool(alt) else 0),3)
        for x in (3,7):
            pillar(15+side*x,3,h)
            prop(15+side*x,h+1,3,'pinnacle')
        prop(15+side*3,4,2,'sconce')
        for z in (6,11,16):prop(15+side*3,8,z,'pendant');[b(15+side*3,k,z,'iron_chain') for k in range(9,h+3)]
        prop(15+side*3,1,18,'votives')
    gable(15,12,9,9,h+1,roof,2 if c==0 else 1)
    art=['vesper_moon' if alt else 'vesper_chalice','frost_moon','dawn_sun'][c]
    for side in (-1,1):
        for z in (7,12,17):
            glazing(15+8*side,3,z,art,5,True)
            if h>=13:glazing(15+8*side,9,z,art,3,True)
        lancet(15+side*5,3,20,art)
        if h>=13:glazing(15+side*5,9,4,art)
    glazing(15,8,4,art,5 if h>=13 else 3)
    lancet(15,5,20,art)
    for x in (10,20):lancet(x,3,4,art)
    for z in range(3,22,4):prop(15,h+1+9*(2 if c==0 else 1)+(2 if c==0 else 1),z,'roof_cross' if c!=1 else 'pinnacle')
    # Deep ambulatory, pointed porch, pilaster caps and a cross-gabled transept.
    arch(15,1,3,4)
    for side in (-1,1):
        for u in range(3,9):
            for z in (1,2,3):
                b(15+side*u,7,z,stone)
                stair(15+side*u,8,z,'south')
            if u in (4,8):pillar(15+side*u,1,7)
        for j in range(3):
            stair(15+side*(4+j),8+j,2,'east' if side<0 else 'west')
        for z in (8,12,15):
            for u in range(9,14):
                y=h+5-2*(u-9)
                for dy in (0,1):b(15+side*u,y+dy,z,stone)
                stair(15+side*u,y+2,z,'east' if side<0 else 'west')
            pillar(15+side*13,z,h-3)
            prop(15+side*13,h-2,z,'pinnacle')
        for z in (7,13,18):
            for j in range(4):
                x=15+side*(6-j)
                y=h+4+j*(2 if c==0 else 1)
                for dz in (-1,0,1):
                    b(x,y,z+dz,stone)
                b(x,y+1,z,roof)
                if j==0:
                    b(x,y-1,z,'ochre_froglight')
                    b(x,y-1,z-1,wood);b(x,y-1,z+1,wood)
        for j in range(1,7):
            b(15+side*j,h+7-j,3,wood)
        for j in range(1,6):
            b(15+side*7,h+j,3,stone)
        prop(15+side*7,h+6,3,'pinnacle')
    if c==0:
        rose(15,h+5,4,5)
        for u in (-4,4):
            pillar(15+u,2,h+1)
            needle(15+u,h+2,2,1,3)
        needle(15,h+16,13,4,2)
    elif c==1:
        for side in (-1,1):
            for j in range(9):
                b(15+side*(8-j),h+1+j,2,wood)
                if j%2==0:ledge(15+side*(8-j),h+2+j,2)
        for j in (-1,1):
            for y in range(3,8):b(15+j*6,y,2,'stripped_spruce_log')
        rose(15,h+5,4,3)
    else:
        rose(15,h+4,4,3)
        for x in (11,19):
            pillar(x,2,h+1);prop(x,h+2,2,'roof_cross')
        needle(15,h+9,13,3,2)
    b(15,1,18,'noctis:pact_altar')
    npc(16,16,'noble')
    loot(11,18)
    return output(line+'_seat'+str(alt))
def gate():
    begin(11,33,12,3,c+40)
    socket(5,0,'north',anchor='lot')
    for u in (2,8):
        tower(u,6,[14,10,16][c],2)
        prop(u,6,3,'banner')
        prop(u,4,3,'sconce')
        prop(u,4,9,'sconce','south')
    for z in range(4,9):
        for x in (4,5,6):
            for y in range(1,7):
                b(x,y,z,stone if y>=6-abs(x-5) else 'air')
            b(x,7,z,wood)
    for z in (4,8):block(5,7,z,'crest')
    return output(line+'_gate')
def plaza(alt):
    begin(37,35,37,0,8220+c*23+alt)
    for x in range(37):
        for z in range(37):
            dx,dz=x-18,z-18
            r=math.hypot(dx,dz)
            lane=min(abs(dx),abs(dz),abs(abs(dz)-12),abs(abs(dx)-12))
            if lane==2 and (x+z)%3==0:block(x,0,z,'inlay')
            if lane>2:
                b(x,0,z,'grass_block' if c else stone)
                if rng.random()<.24:b(x,1,z,rng.choice(['poppy','cornflower','fern']) if c else 'moss_carpet')
            if alt and 10<r<12:b(x,0,z,floor)
            if 4<r<5.2:block(x,0,z,'inlay')
    if c==0:
        # Moon canal, vaulted bridges and opposing loggias.
        for x in (10,26):
            for z in range(2,35):
                for u in (-1,0,1):
                    b(x+u,0,z,'ochre_froglight' if z%6==0 else stone)
                    b(x+u,1,z,'water')
                for u in (-2,2):b(x+u,1,z,'polished_blackstone_bricks')
                if z in (2,34):
                    for u in (-1,0,1):b(x+u,1,z,stone)
                if min(abs(z-k) for k in (6,18,30))<=1:
                    for u in range(-3,4):b(x+u,1,z,floor)
            for z in (4,8,16,20,28,32):
                for u in (-2,2):prop(x+u,2,z,'torch')
        for x in (14,22):
            for z in (10,14,22,26):
                pillar(x,z,7);prop(x,8,z,'pinnacle')
                if z in (10,22):
                    for j in (1,2,3):block(x,7,z+j,'bricks')
    elif c==1:
        # Carved pine lodges around a bonfire and a ring of ceremonial posts.
        for x,z in ((10,10),(26,10),(10,26),(26,26),(3,22),(33,14)):
            h=rng.randint(12,18)
            for y in range(1,h):b(x,y,z,'spruce_log')
            for y in range(5,h+2):
                r=min(3,1+(h-y)//4) if y<h else 0
                if y%4==0:r=max(0,r-1)
                for dx in range(-r,r+1):
                    for dz in range(-r,r+1):
                        if abs(dx)+abs(dz)<=r+1 and (dx or dz or y>=h):b(x+dx,y,z+dz,'spruce_leaves',dict(persistent='true'))
        for x in (14,22):
            for z in (14,22):
                for y in range(1,6):b(x,y,z,'stripped_spruce_log')
                b(x,6,z,'noctis:bone_totem',dict(facing='north'))
        for u in range(-2,3):
            for side in (-1,1):prop(18+u,1,18+side*3,'settle','north' if side>0 else 'south')
    else:
        # Processional quads, cloistered dispensaries and planted courtyards.
        for x in (10,26):
            for z in (10,26):
                for u in (-2,2):
                    for v in (-2,2):
                        pillar(x+u,z+v,5)
                        prop(x+u,6,z+v,'roof_cross')
                for u in range(-2,3):
                    for v in range(-2,3):
                        if max(abs(u),abs(v))==2:b(x+u,5,z+v,stone)
                        else:
                            b(x+u,0,z+v,'grass_block')
                            b(x+u,1,z+v,rng.choice(['poppy','blue_orchid','allium']))
                b(x,1,z,'noctis:holy_water_font',dict(facing='south'))
        for x in (15,21):
            for z in (4,9,27,32):post(x,z)
    if alt:
        for side in (-1,1):
            for z in (10,26):
                for j in (-1,0,1):prop(18+j,1,z,'settle','north' if z>18 else 'south')
        pillar(18,18,7)
        prop(18,8,18,'brazier')
        for s in (-1,1):
            block(18+s,1,18,'crest');prop(18+s,2,18,'votives')
    elif c==1:b(18,1,18,'campfire')
    else:
        for x in range(15,22):
            for z in range(15,22):
                r=math.hypot(x-18,z-18)
                if r<=3.2:b(x,1,z,'water' if r<=2.2 else stone)
        pillar(18,18,5);prop(18,6,18,'roof_cross')
    # Two offset street stalls with textile ridges and a lantern under the canopy.
    for x,z in ((4,9),(32,27)):
        for u in range(-2,3):
            b(x+u,1,z,floor)
            prop(x+u,2,z,'wares' if u%2 else 'votives')
            for j in (-1,1):
                prop(x+u,4,z+j,'tent_roof','north' if j<0 else 'south')
                if abs(u)==2:
                    for y in range(1,4):prop(x+u,y,z+j,'tent_pole')
                else:prop(x+u,3,z+j,'valance','north' if j<0 else 'south')
            prop(x+u,4,z,'tent_ridge')
        prop(x,3,z,'pendant')
    for x in (4,32):
        for z in (4,12,24,32):post(x,z)
    npc(18,8,'merchant')
    npc(18,10,'post')
    b(16,1,8,'noctis:blood_press')
    b(15,1,8,'redstone_block')
    # Eight separately rolled shop/house lots, a monumental seat and the entry gate.
    socket(18,0,'north','seats')
    socket(18,36,'south','entry')
    for j in (6,18,30):
        socket(0,j,'west','homes' if (j==18)==bool(alt) else 'shops')
        socket(36,j,'east','shops' if (j==18)==bool(alt) else 'homes')
        if j!=18:socket(j,36,'south','shops' if alt else 'homes')
    socket(18,18,'up','',anchor='heart')
    return output(line+'_square'+str(alt))
for c,(line,city,stone,wood,wall,floor,roof) in enumerate([
 ('vesper','vesper_city','deepslate_bricks','dark_oak_log','polished_blackstone_bricks','dark_oak_planks','crimson_planks'),
 ('frost','fang_hold','stone_bricks','spruce_log','stripped_spruce_wood','spruce_planks','dark_prismarine'),
 ('dawn','hunter_village','tuff_bricks','dark_oak_log','calcite','oak_planks','waxed_cut_copper')]):
    parts=[lot(i) for i in range(7)]
    pool('wards/'+line+'_homes',[parts[k] for k in (2,3,4,5)])
    pool('wards/'+line+'_shops',[parts[k] for k in (0,1,2,3,6)])
    pool('wards/'+line+'_entry',[gate()])
    pool('wards/'+line+'_seats',[grand(i) for i in range(2)])
    roots=[plaza(i) for i in range(2)]
    pool(city,roots)
    p=W/'structure'/(city+'.json')
    obj=json.loads(p.read_text());obj['start_height']['absolute']=0
    save(p,obj)
    print(city,'built')

