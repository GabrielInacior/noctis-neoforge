"""Three original road encounters, generated as rigid structure templates."""
from pathlib import Path
import json,io,gzip,random,math,os
ONLY=os.environ.get('CAMP_ONLY')   # CAMP_ONLY=<id> regenerates that camp's template alone and leaves worldgen JSON and loot tables as they are
import nbtlib as n
D=Path(__file__).resolve().parents[1]/'src/main/resources/data/noctis'
W=D/'worldgen'
def save(path,v):path.write_text(json.dumps(v,indent=2))
def camp(i,name,line,biomes):
    if ONLY and name!=ONLY:return
    rng=random.Random(1909+i)
    blocks={}
    mobs=[]
    def b(x,y,z,key,face=None):
        assert 0<=x<=28 and -3<=y<=19 and 0<=z<=26,(x,y,z)
        blocks[x,y,z]=(key if ':' in key else 'minecraft:'+key,face)
    def prop(x,y,z,k,f='north'):b(x,y,z,'noctis:'+line+'_'+k,f)
    def solid(x,y,z,k):prop(x,y,z,k,None)
    def person(x,z,role):
        faction=['vesper','frostfang','dawn'][i]
        tags=['noctis_npc',f'noctis_npc_{faction}_{role}_2']
        data=n.Compound(id=n.String('minecraft:armor_stand'),Invisible=n.Byte(1),Marker=n.Byte(1),Invulnerable=n.Byte(1),NoGravity=n.Byte(1),Tags=n.List[n.String](tags))
        mobs.append(n.Compound(pos=n.List[n.Double]([x+.5,4.,z+.5]),blockPos=n.List[n.Int]([x,4,z]),nbt=data))
    floor=['dark_oak_planks','spruce_planks','oak_planks'][i]
    stone=['polished_blackstone_bricks','cobbled_deepslate','stone_bricks'][i]
    flag=['red_wool','light_blue_wool','orange_wool'][i]
    for x in range(29):
        for z in range(27):
            border=min(x,z,28-x,26-z)
            if border==0 and abs(x-14)>2 and rng.random()<.61:continue
            if abs(x-14)+abs(z-13)>24:continue
            for y in range(-3,0):b(x,y,z,stone if border<2 else 'dirt')
            road=abs(x-14)<2 or abs(z-13)<2
            b(x,0,z,rng.choice(['gravel','andesite',stone] if road else ['coarse_dirt','grass_block','grass_block','moss_block']))
            for y in range(1,10):b(x,y,z,'air')
            if border<=2 and not road and rng.random()<.32:b(x,1,z,rng.choice(['fern','short_grass','sweet_berry_bush'] if i==1 else ['poppy','short_grass','fern']))
    def column(x,z,h):
        for y in range(1,h+1):prop(x,y,z,'plinth' if y==1 else 'capital' if y==h else 'pillar')
    def tent(x,z,width,deep,kind):
        # Ridgeline toward the road; a 3-block eave leaves walkable interiors.
        for dx in range(-width,width+1):
            u=x+dx
            for dz in range(-deep,deep+1):
                v=z+dz
                b(u,0,v,floor)
                b(u,1,v,'air')
                if dx==0:prop(u,3+width,v,'tent_ridge','east')
                else:prop(u,4+width-abs(dx),v,'tent_roof','west' if dx<0 else 'east')
                if abs(dx)==width:
                    if dz in (-deep,0,deep):
                        for h in (1,2,3):prop(u,h,v,'tent_pole')
                    else:
                        prop(u,3,v,'valance','west' if dx<0 else 'east')
                        if dz%2==0:prop(u,2,v,'curtain','east' if dx<0 else 'west')
                if abs(dz)==deep and abs(dx)<width:
                    for h in range(4,4+width-abs(dx)):
                        b(u,h,v,flag if (dx+h)%3 else 'white_wool')
                    if dz==deep and dx!=0:
                        for h in range(1,4):b(u,h,v,flag)
                    else:prop(u,3,v,'valance')
                if abs(dx)<=1 and abs(dz)<deep and (dx+dz)%2==0:prop(u,1,v,'runner')
        for side in (-1,1):
            for h in (1,2,3):prop(x+side*(width-1),h,z-deep,'tent_pole')
            prop(x+side*width,3,z-deep-1,'sconce')
            prop(x+side*(width-1),1,z+deep-1,'hutch')
            prop(x+side*(width-1),1,z,'settle','east' if side<0 else 'west')
        prop(x,3+width,z-deep,'banner')
        for dz in (-deep,deep):prop(x,4+width,z+dz,'pinnacle')
        for y in range(5,4+width):b(x,y,z,'iron_chain')
        prop(x,4,z,'pendant')
        if kind=='court':
            b(x,1,z+deep-1,'noctis:velvet_throne','north')
            for dx in (-2,2):
                prop(x+dx,1,z+1,'desk')
                prop(x+dx,1,z,'armchair','south')
                prop(x+dx,1,z+2,'screen')
        elif kind=='fortune':
            # a reader's table with a crystal ball between two chairs, candles and a curtain at the back
            prop(x,1,z,'desk');b(x,2,z,'enchanting_table')
            for dx in (-2,2):prop(x+dx,1,z,'armchair','east' if dx<0 else 'west')
            for dx in (-1,1):b(x+dx,2,z,'candle')
            for dx in (-2,-1,0,1,2):prop(x+dx,1,z+deep-1,'screen')
            prop(x-width+1,1,z-1,'trunk');prop(x+width-1,1,z-1,'votives')
        elif kind=='healer':
            for dx in (-1,1):
                for j in (-1,0,1):prop(x+dx,1,z+j,'settle','east' if dx==-1 else 'west')
                prop(x+2*dx,1,z-1,'trunk')
                prop(x+2*dx,2,z-1,'votives')
        else:
            for dx in (-1,0,1):
                b(x+dx,1,z-1,floor)
                prop(x+dx,2,z-1,'wares' if dx else 'votives')
        b(x-1,1,z+deep-1,'barrel','north')
        person(x,z+1,{'healer':'alchemist','court':'noble','goods':'merchant','fortune':'alchemist'}[kind])
    def pavilion(x,z):
        for a in (-1,1):
            for k in (-1,1):
                u=x+3*a;v=z+3*k
                column(u,v,5)
                prop(u,6,v,'pinnacle')
                prop(u,3,v-1,'sconce')
            for j in range(-2,3):
                for u,v in [(x+3*a,z+j),(x+j,z+3*a)]:solid(u,5,v,'bricks')
        for dx in range(-2,3):
            for dz in range(-2,3):
                dist=max(abs(dx),abs(dz))
                b(x+dx,8-dist,z+dz,flag if (dx+dz)%2 else 'white_wool')
                if dist==2:solid(x+dx,0,z+dz,'inlay')
        prop(x,9,z,'pinnacle')
        for y in (6,7):b(x,y,z,'iron_chain')
        prop(x,5,z,'pendant')
        b(x,1,z,'noctis:pact_altar')
        for dx in [-2,2]:
            for dz in [-2,2]:b(x+dx,1,z+dz,'candle')
    def hearth(x,z):
        for dx in range(-3,4):
            for dz in range(-3,4):
                rad=math.hypot(dx,dz)
                if rad<3.4:b(x+dx,0,z+dz,stone)
                if 1.3<rad<2.1:solid(x+dx,0,z+dz,'inlay')
        b(x,1,z,'campfire')
        for j in range(-1,2):
            for s in (-1,1):prop(x+j,1,z+s*3,'settle','north' if s==1 else 'south')
    def wagon(x,z,axis):
        """A covered wagon 3 wide and 6 long: planks bed on four barrel wheels, side rails, a wool tilt on fence hoops, a barrel and a trunk of wares in the bed."""
        def pos(u,v):return (x+u,z+v) if axis=='z' else (x+v,z+u)
        for u in range(3):
            for v in range(6):
                a,c=pos(u,v);b(a,2,c,'dark_oak_planks')
        for u in (-1,3):
            for v in (1,4):
                a,c=pos(u,v);b(a,1,c,'dark_oak_log');b(a,2,c,'dark_oak_fence')
        for v in (0,2,3,5):                                      # hoops: posts at both sides, a wool rib over the top
            for u in (0,2):
                a,c=pos(u,v);b(a,3,c,'spruce_fence');b(a,4,c,'spruce_fence')
        for v in range(6):
            for u in range(3):
                a,c=pos(u,v);b(a,5 if u!=1 else 6,c,flag if v in (0,5) else 'white_wool')
        for v in (1,4):
            for u in (0,2):
                a,c=pos(u,v);b(a,3,c,'spruce_fence');b(a,4,c,'spruce_fence')
        a,c=pos(1,1);b(a,3,c,'barrel','up')                       # wares at the front, reached down the aisle from the tail gate
        a,c=pos(1,0);prop(a,3,c,'trunk','north')
        a,c=pos(1,6);b(a,1,c,'dark_oak_stairs','north' if axis=='z' else 'west')   # a step up to the tail gate
        for v in (-1,-2):                                        # the draw-bar
            a,c=pos(1,v);b(a,2,c,'oak_fence')
    def stall(x,z,axis,mat=None):
        """A market stall 3 wide: counter, goods on it, four posts and a striped awning."""
        mat=mat or floor
        def pos(u,v):return (x+u,z+v) if axis=='z' else (x+v,z+u)
        for u in range(3):
            a,c=pos(u,0);prop(a,1,c,'desk');prop(a,2,c,'wares' if u!=1 else 'votives')
        for u in (0,2):
            for v in (-1,1):
                a,c=pos(u,v);
                for h in (1,2,3):b(a,h,c,'spruce_fence')
        for u in range(3):
            for v in (-1,0,1):
                a,c=pos(u,v);b(a,4,c,flag if (u+v)%2==0 else 'white_wool')
        a,c=pos(1,1);b(a,1,c,'barrel','north')
    if i==0:
        tent(14,20,5,4,'court')
        tent(6,8,3,3,'goods')
        pavilion(22,8)
        tent(5,20,3,3,'fortune')                       # the fortune-teller's tent at the west gate
        wagon(13,3,'z');wagon(3,13,'x')                  # two wagons parked on the road
        stall(20,17,'x');stall(20,21,'x')                # a street of stalls east of the court tent
        # a hidden stash under the court tent's floor: a closed trapdoor in the boards, a barrel below, a votive on the nearby desk as the hint
        b(17,0,18,'dark_oak_trapdoor','north');b(17,-1,18,'barrel','up');prop(16,1,18,'votives')
        for x in (24,):
            for z in (16,20,24):
                column(x,z,5)
                prop(x,6,z,'brazier')
                if z<24:
                    for j in range(1,4):solid(x,5,z+j,'bricks')
        for x in (11,17):
            for z in range(3,15,4):
                prop(x,1,z,'plinth');prop(x,2,z,'torch')
    elif i==1:
        tent(6,17,4,5,'goods')
        tent(22,17,4,5,'healer')
        hearth(14,8)
        for x in (12,16):
            column(x,21,5);prop(x,6,21,'brazier')
        for x in range(12,17):solid(x,5,21,'bricks')
        b(14,1,21,'noctis:bone_totem','north')
        # the moot ring round the hearth: a circle of bench stairs facing the fire with a gap for the road, a speaker stone on a stepped dais to the north,
        # six torch posts and four banner poles at the compass points of the ring
        for dx in range(-7,8):
            for dz in range(-7,8):
                rad=math.hypot(dx,dz);x=14+dx;z=8+dz
                if 5.2<=rad<6.2 and not(abs(x-14)<2 or abs(z-13)<2) and 0<z<26:
                    face=('east' if dx<0 else 'west') if abs(dx)>=abs(dz) else ('south' if dz<0 else 'north')
                    b(x,1,z,'spruce_stairs',face)
        for dx in range(-2,3):
            for dz in range(-1,2):
                b(14+dx,1,1+dz,'stone_bricks')
        for dx in range(-1,2):b(14+dx,2,1,'stone_brick_slab')
        b(14,2,1,'stone_bricks');b(14,3,1,'lectern','south')
        for dx in (-3,3):
            for h in (1,2,3,4):b(14+dx,h,1,'stripped_spruce_log')
            prop(14+dx,5,1,'brazier')
        for k in range(6):
            a=k*math.pi/3+math.pi/6;x=14+round(math.cos(a)*7.4);z=8+round(math.sin(a)*7.4)
            if 0<z<26 and not(abs(x-14)<2 or abs(z-13)<2):
                for h in (1,2,3):b(x,h,z,'spruce_fence')
                prop(x,4,z,'torch')
        for x,z in ((14,0),(14,16),(6,8),(22,8)):
            if (x,z)==(14,16):continue
            for h in (1,2,3,4,5):b(x,h,z,'spruce_fence')
            prop(x,6,z,'banner')
        for x in (4,24):
            for z in (4,7):
                for y in range(1,4):b(x,y,z,'stripped_spruce_log')
                b(x,4,z,'noctis:wolf_skull_trophy','north')
    else:
        tent(20,18,4,5,'healer')
        tent(7,7,3,3,'goods')
        pavilion(7,20)
        for x in (17,23):
            for z in (3,9):column(x,z,5)
        for x in range(17,24):
            for z in range(3,10):
                b(x,6,z,floor)
                if x in (17,23) or z in (3,9):b(x,7,z,'spruce_fence')
        for x in (17,23):
            for z in (3,9):
                prop(x,7,z,'plinth');prop(x,8,z,'torch')
        for y in range(1,7):b(19,y,6,'scaffolding')
        b(20,7,6,'noctis:sun_lectern','north')
        person(20,7,'smith')
    for side in (-1,1):
        for z in (1,25):
            column(14+side*2,z,3)
            prop(14+side*2,4,z,'brazier')
    palette=[];entries=n.List[n.Compound]()
    for (x,y,z),(block,face) in sorted(blocks.items(),key=lambda t:t[0][1]):
        state=n.Compound(Name=n.String(block))
        if face:state['Properties']=n.Compound(facing=n.String(face))
        if state not in palette:palette.append(state)
        entry=n.Compound(pos=n.List[n.Int]([x,y+3,z]),state=n.Int(palette.index(state)))
        if block=='minecraft:barrel':entry['nbt']=n.Compound(id=n.String('minecraft:barrel'),LootTable=n.String('noctis:chests/'+name))
        entries.append(entry)
    f=n.File(dict(DataVersion=n.Int(4786),size=n.List[n.Int]([29,14,27]),blocks=entries,palette=n.List[n.Compound](palette),entities=n.List[n.Compound](mobs)))
    buf=io.BytesIO();f.write(buf)
    (D/'structure'/f'{name}.nbt').write_bytes(gzip.compress(buf.getvalue(),mtime=0))
    for kind in (() if ONLY else ('structure','template_pool')):
        obj=json.loads((W/kind/'vesper_city.json').read_text().replace('vesper_city',name))
        if kind=='structure':
            obj['biomes']=biomes
            obj['start_height']['absolute']=-3
        else:
            obj['elements']=obj['elements'][:1]
            obj['elements'][0]['element']['location']='noctis:'+name
        save(W/kind/f'{name}.json',obj)
    if not ONLY:save(W/'structure_set'/f'{name}.json',{'structures':[{'structure':'noctis:'+name,'weight':1}],'placement':{'type':'minecraft:random_spread','spacing':36,'separation':15,'salt':3700801+i}})
    def item(k):return {'type':'minecraft:item','name':'noctis:'+line+'_'+k}
    if not ONLY:save(D/'loot_table/chests'/f'{name}.json',{'type':'minecraft:chest','pools':[{'rolls':3,'entries':[item(k) for k in ('wares','votives','sconce','inlay','runner','tent_pole','curtain','crest')]}]})
    print(name,len(entries),len(mobs))
camp(0,'velvet_caravan','vesper',['minecraft:dark_forest','noctis:thornlands'])
camp(1,'winter_moot','frost',['minecraft:taiga','minecraft:snowy_plains'])
camp(2,'lantern_hospice','dawn',['minecraft:plains','minecraft:meadow'])

