"""Add court furnishings to existing structures, preserving palette indices and block entities."""
from pathlib import Path
from collections import Counter
import nbtlib as n
import gzip,io,sys
from palette import LINES

ROOT=Path(__file__).resolve().parents[1]/'src/main/resources/data/noctis/structure'
TOWNS={'vesper_city':0,'fang_hold':1,'hunter_village':2}
PATRON={'blood_cathedral':'vesper','thorn_court':'vesper','ivory_keep':'moonhowl','cinder_palace':'draugr',
 'hunter_village':'dawn','fang_hold':'frost','sunken_cathedral':'vesper','nyx_sanctum':'lilin',
 'vharn_citadel':'draugr','hunters_last_stand':'dawn','penitent_monastery':'dawn','seraph_gate':'arcanum'}
MASONRY=set('deepslate_bricks stone_bricks polished_blackstone_bricks tuff_bricks rosestone_bricks ivorite_bricks cinderslate_bricks veinrock_bricks end_stone_bricks saltstone_bricks mirrorstone_bricks dunesandstone_bricks polished_deepslate dark_prismarine chiseled_stone_bricks'.split())
def dress(path):
    name=path.stem
    line=PATRON.get(name,name.partition('_')[0])
    if line not in LINES:return
    f=n.load(path)
    pal=f['palette']
    names=[str(v['Name']).split(':')[-1] for v in pal]
    index={tuple(map(int,b['pos'])):b for b in f['blocks']}
    count=Counter()
    def existing(x,y,z):
        b=index.get((x,y,z))
        return names[b['state']] if b is not None else ''
    def put(x,y,z,item,face=None,part=None):
        pos=x,y,z
        assert all(0<=p<m for p,m in zip(pos,f['size'])),pos
        b=index.get(pos)
        if b is None:
            b=n.Compound(pos=n.List[n.Int](pos))
            index[pos]=b
            f['blocks'].append(b)
        assert 'nbt' not in b,(name,pos,item)
        state=n.Compound(Name=n.String(item if ':' in item else 'noctis:'+item))
        if face:state['Properties']=n.Compound(facing=n.String(face))
        if part is not None:
            attrs={'part':str(part),'waterlogged':'false'}
            for k in ('north','east','south','west'):attrs[k]=str((k in ('east','west'))==(face in ('north','south'))).lower()
            state['Properties']=n.Compound({k:n.String(v) for k,v in attrs.items()})
        if state not in pal:
            pal.append(state)
            names.append(item.split(':')[-1])
        b['state']=n.Int(pal.index(state))
        count[item]+=1
    # Deliberately sparse floor rosettes and wall keystones. Never touch multi-state blocks.
    for (x,y,z),b in index.items():
        key=names[b['state']]
        if 'nbt' in b or key not in MASONRY and key!=line+'_bricks':continue
        if y<1 or (x+z)%6:continue
        if existing(x,y+1,z)=='air' and (x-z)%4==0:
            put(x,y,z,line+'_inlay')
        elif y%18==9 and (x-z)%5==0 and existing(x,y+1,z) in MASONRY|{line+'_bricks'} and any(existing(x+i,y,z+j)=='air' for i,j in [(1,0),(-1,0),(0,1),(0,-1)]):
            put(x,y,z,line+'_crest')
    if name in TOWNS:
        c=TOWNS[name]
        houses=list(LINES)[c*4:c*4+4]
        def post(x,z,house,h):
            for y in range(1,h+1):
                put(x,y,z,house+('_crest' if y==h-1 else '_bricks'))
            put(x,h+1,z,house+'_brazier','north')
        # Monumental gate with four family shields and a stepped crown.
        for s in (-1,1):
            for k in range(5):
                x=32+s*k
                h=11-k//2
                for y in range(8,h+1):
                    put(x,y,2,line+'_bricks' if y<h else line+'_inlay')
                if k%2==0:put(x,h+1,2,line+'_pinnacle','north')
                if k in (1,3):put(x,9,2,houses[(k-1)//2+(2 if s>0 else 0)]+'_crest')
            put(32+s*6,4,0,line+'_crest')
            for z in (7,15):
                x=32+s*3
                if all(existing(x,y,z) in ('air','short_grass','fern','','poppy') for y in range(1,5)):
                    post(x,z,houses[(z//8)+(2 if s>0 else 0)],3)
            for dz in (-1,1):
                house=houses[(1 if dz==1 else 0)+(2 if s==1 else 0)]
                # Set back from the arterial roads, outside the fountain basin.
                x,z=32+s*5,32+dz*5
                if existing(x,1,z) in ('air','',house+'_bricks'):
                    post(x,z,house,3)
                put(32+s*4,0,32+dz*4,house+'_inlay')
            for z in range(4,23):
                if z%3:put(32+s*2,0,z,line+'_inlay')
        def prop(x,y,z,kind,face='north'):
            put(x,y,z,line+'_'+kind,face)
        # Roof treads rise one block per row and meet over the merchant counter.
        for k,(x,z) in enumerate(((22,30),(42,31))):
            house=houses[k+1]
            for i in range(-3,4):
                for j in (-2,-1,0,1,2):
                    for y in (4,5,6):put(x+i,y,z+j,'minecraft:air')
                    if j==0:prop(x+i,6,z,'tent_ridge')
                    else:prop(x+i,6-abs(j),z+j,'tent_roof','north' if j<0 else 'south')
                for side,face in ((-1,'north'),(1,'south')):
                    if abs(i)==3:
                        for h in (1,2,3):prop(x+i,h,z+2*side,'tent_pole')
                    else:prop(x+i,3,z+2*side,'valance',face)
                if i in (-2,2):prop(x+i,5,z,'pendant')
            put(x-2,2,z,house+'_lantern','north')
            prop(x-1,2,z,'wares')
            prop(x+1,2,z,'votives')
            prop(x+3,2,z,'wares','south')
            prop(x-2,1,z+1,'trunk')
            prop(x+2,1,z+1,'armchair')
            for dx in (-3,3):
                put(x+dx,3,z-3,house+'_banner','north')
        # Distinct libraries, parlours and upstairs studies. Keep the barrel, stairs and shop door.
        plans=[
            [(9,10,2),(24,9,3),(43,10,2),(56,11,1),(9,30,3),(54,32,2),(10,53,2),(26,53,2),(52,53,3)],
            [(10,12,1),(32,11,2),(54,12,1),(11,49,2),(53,49,1),(32,52,2)],
            [(8,12,1),(22,9,2),(53,13,1),(9,33,1),(50,52,2),(23,52,1)]
        ][c]
        for i,(x,z,floors) in enumerate(plans):
            front=1 if z<30 else -1
            face='south' if front==1 else 'north'
            for floor in range(floors):
                y=1+floor*5
                if (x,z)==(32,11) and not floor:continue
                def furnish(dx,dy,dz,kind,look=face):
                    xx,yy,zz=x+dx,y+dy,z+front*dz
                    if existing(xx,yy,zz) in ('air','') or existing(xx,yy,zz)==line+'_'+kind:
                        prop(xx,yy,zz,kind,look)
                for j in (-1,0,1):furnish(0,0,j,'runner')
                furnish(-3,0,-2,'hutch','east')
                furnish(-3,0,-1,'hutch','east')
                furnish(-2,0,2,'settle','east')
                furnish(-2,0,1,'settle','east')
                furnish(2,0,2,'desk','west')
                furnish(1,0,2,'armchair','east')
                furnish(2,0,-2,'trunk')
                furnish(2,1,-2,'votives')
                furnish(3,0,-1,'screen','west')
                furnish(-1,0,-2,'armchair')
                furnish(-1,3,1,'pendant')
                if floor>0:
                    for side in (-1,1):
                        furnish(3*side,0,2,'curtain',face)
        # Ground-floor passage through the Frostfang gatehouse, retaining its upper level.
        if c==1:
            for z in range(5,19):
                for x in range(31,34):
                    for y in (1,2,3):
                        put(x,y,z,'minecraft:air')
                    put(x,0,z,'frost_inlay' if z%4==0 and x==32 else 'frost_tiles')
                if z in (6,10,14,16):
                    for x in (30,34):
                        if 'nbt' not in index.get((x,1,z),{}):
                            prop(x,1,z,'plinth')
                            prop(x,2,z,'pillar')
                            prop(x,3,z,'capital')
                    prop(32,4,z,'pendant')
        for side in (-1,1):
            for h in range(1,8):
                prop(32+side*4,h,1,'plinth' if h==1 else 'capital' if h==7 else 'pillar')
            prop(32+side*4,5,0,'sconce')
            for z in (22,40):
                x=32+side*5
                prop(x,1,z,'plinth')
                prop(x,2,z,'pillar')
                prop(x,3,z,'capital')
                prop(x,4,z,'torch')
                for dx in (-1,1):
                    for h in (3,4):put(x+dx,h,z,'minecraft:air')
                put(x,5,z,'minecraft:air')
        # Crown the fountain without disturbing the sources below.
        prop(32,6,32,'capital')
        for h in range(7,13):
            for x in range(30,35):
                for z in range(30,35):
                    if existing(x,h,z) not in ('air',''):put(x,h,z,'minecraft:air')
        prop(32,7,32,'pillar')
        prop(32,8,32,'capital')
        put(32,9,32,line+'_brazier','north')
        # A pavilion opposite each market, seats flanking the long axis.
        for s in (-1,1):
            for j in (-1,0,1):
                x,z=32+s*8,24+j
                if existing(x,1,z) in ('air','short_grass','fern','poppy',''):
                    put(x,1,z,('velvet_chair','log_bench','chapel_pew')[c],'east' if s<0 else 'west')
        for y in (3,6):
            put(32,y,32,line+'_crest')
    def window(x,y,z,face,art):
        dx,dz=(-1,0) if face in ('north','south') else (0,-1)
        for k in range(15):put(x+dx*(k%3-1),y+k//3,z+dz*(k%3-1),art,face,k)
    if name=='blood_cathedral':
        for s in (-1,1):
            for z in (12,20,28,36):
                x=26+8*s
                put(x,3,z-1,'vesper_sconce','north')
                put(x,11,z-1,list(LINES)[z//8-1]+'_banner','north')
                put(x,10,z-1,'vesper_curtain','north')
                for row in (z-1,z+2):
                    for dx in range(3,8):
                        end='middle' if dx in (4,5,6) else 'left' if (dx==3)==(s>0) else 'right'
                        put(26+s*dx,1,row,'vesper_pew_'+end,'south')
                        put(26+s*dx,1,row-1,'minecraft:air')
            # Paired 3x5 lancets, one scene below the triforium and another above.
            for j,z in enumerate((16,24,32)):
                for k,y in enumerate((5,15)):
                    window(26+s*12,y,z,'west' if s>0 else 'east',('vesper_chalice','vesper_moon')[(j+k)%2])
            for z,h in ((8,32),(45,24)):
                x=26+12*s
                base=h+16
                for y in range(base,base+4):
                    put(x,y,z,'vesper_crest' if y==base else 'minecraft:polished_blackstone_bricks')
                for dx in (-1,1):put(x+dx,base+2,z,'minecraft:gold_block')
                put(x,base+3,z,'vesper_roof_cross','north')
            # Front transept glass flanking the portal.
            window(26+s*12,11,4,'north','vesper_chalice' if s<0 else 'vesper_moon')
            for dx in range(-1,2):
                for y in range(10,19):put(26+s*12+dx,y,3,'minecraft:air')
            for z in range(9,38):
                if z%2==0:put(26+s*3,0,z,'vesper_inlay')
            for z in (15,23,31):
                put(26+s*6,3,z,'vesper_capital','north')
                put(26+s*6,2,z,'vesper_pillar','north')
                put(26+s*6,1,z,'vesper_plinth','north')
                put(26+s*6,4,z,'gothic_candelabra','north')
            for x in (26+s*7,26+s*17):
                put(x,1,3,'vesper_bricks')
                put(x,2,3,'vesper_crest')
                put(x,3,3,'vesper_brazier','north')
            for y in (9,15,22):
                put(26+s*7,y,4,'vesper_crest')
                put(26+s*7,y+1,4,'bat_gargoyle','north')
            for offset in (9,15):
                put(26+s*offset,9,4,'vesper_pinnacle','north')
            put(26+s*2,3,42,'velvet_throne','north')
            for z in (12,20,28,36):
                for h in range(1,18):
                    part='plinth' if h==1 else 'capital' if h in (8,17) else 'pillar'
                    put(26+s*8,h,z-2,'vesper_'+part,'north')
                put(26+s*8,5,z-3,'vesper_sconce','north')
                put(26+s*8,18,z-3,'vesper_corbel','north')
            for h in range(1,7):
                put(26+s*4,h,5,'vesper_'+('plinth' if h==1 else 'capital' if h==6 else 'pillar'),'north')
            put(26+s*4,4,4,'vesper_sconce','north')
            put(26+s*5,2,39,'vesper_desk','north')
            put(26+s*5,2,38,'vesper_armchair','south')
        # Smaller radial lights and horizontal ribbons between the tall lancets.
        for x in (14,38):
            s=1 if x>26 else -1
            # Replace the cathedral's residual full glass cubes around each pane.
            # Stone mullions separate neighbouring patterns and hide the side edges.
            for z in range(14,39):
                for y in range(4,21):
                    if existing(x,y,z).endswith('_stained_glass') or existing(x,y,z)=='ochre_froglight':
                        put(x,y,z,'minecraft:polished_blackstone_bricks')
            for z in (14,18,22,26,30,34,38):
                for y in range(4,21):
                    put(x,y,z,'minecraft:chiseled_tuff_bricks' if y in (4,10,14,20) else 'minecraft:polished_basalt')
            for z in (16,24,32):
                for y in (5,15):
                    for dz in range(-1,2):
                        put(x,y-1,z+dz,'minecraft:chiseled_tuff_bricks')
                        put(x,y+5,z+dz,'minecraft:polished_blackstone_bricks')
                    for dz in (-2,2):
                        for j in range(5):put(x+s,y+j,z+dz,'minecraft:polished_basalt')
                for k in range(3):put(x,12,z+1-k,'vesper_chalice','east',25+k)
            for z in (20,28,36):
                # Frame roses between the ribs. Clear the old solid glass and external backing.
                for y in (6,16):
                    for k in range(9):
                        put(x,y+k//3,z+1-k%3,'vesper_moon','east',16+k)
                        put(x+s,y+k//3,z+1-k%3,'minecraft:air')
                    for dz in range(-2,3):
                        for j in (-1,3):put(x,y+j,z+dz,'minecraft:polished_blackstone_bricks')
                        if abs(dz)==2:
                            for j in range(3):put(x,y+j,z+dz,'minecraft:polished_basalt')
                    for j in (-1,3):put(x+s,y+j,z,'minecraft:chiseled_tuff_bricks')
                for k in range(3):put(x,12,z+1-k,'vesper_moon','east',25+k)
        # Crossing lantern. Clipped corners, illuminated belfry and a double-pitch cap.
        def mc(x,y,z,material,face=None):put(x,y,z,'minecraft:'+material,face)
        for h in range(31,51):
            r=4 if h in (33,39,40) else 3 if h<=42 else 2 if h<=44 else 1 if h<=47 else 0
            for dx in range(-r,r+1):
                for dz in range(-r,r+1):
                    a,b=sorted([abs(dx),abs(dz)])
                    if a+b>r+r//2 or (b<r and a+b<r+r//2 and h!=33):continue
                    mat='polished_blackstone_bricks'
                    if h in (33,39):mat='chiseled_tuff_bricks'
                    elif 34<=h<=38:
                        mat='polished_basalt' if a else ('ochre_froglight' if h==36 else 'red_stained_glass')
                    elif h>=40:mat='deepslate_tiles' if a else 'crimson_planks'
                    if h>=48:mat='polished_blackstone_wall' if h!=49 else 'gold_block'
                    mc(26+dx,h,26+dz,mat)
        put(26,51,26,'vesper_roof_cross','north')
        for s in (-1,1):
            face='east' if s<0 else 'west'
            # Transverse gables intersect the nave roof, with recessed luminous slit windows.
            for z0 in (16,26,36):
                span=4 if z0==26 else 2
                ridge=31 if span==4 else 29
                reach=14 if span==4 else 11
                for dz in range(-span,span+1):
                    top=ridge-abs(dz)
                    for d in range(4,reach+1):
                        x,z=26+s*d,z0+dz
                        if top<35-d:continue
                        for y in range(35-d,top):
                            mat='polished_blackstone_bricks' if d==reach else 'deepslate_tiles'
                            if d==reach and abs(dz)==span-1:mat='polished_basalt'
                            if d==reach and abs(dz)<span-1 and 25<=y<top-1:
                                mat='air'
                                mc(x-s,y,z,'ochre_froglight' if y==26 else 'red_stained_glass')
                            mc(x,y,z,mat)
                        color='deepslate_tile' if d==reach or d%4==0 else 'crimson'
                        if dz:mc(x,top,z,color+'_stairs','north' if dz>0 else 'south')
                        else:mc(x,top,z,'polished_blackstone_bricks')
                    x=26+s*reach
                    mc(x,34-reach,z0+dz,'chiseled_tuff_bricks')
                    if abs(dz)==span-1:
                        for y in range(32-reach,34-reach):mc(x,y,z0+dz,'polished_basalt')
                        mc(x,31-reach,z0+dz,'polished_blackstone_brick_stairs',face)
                put(26+s*reach,ridge+1,z0,'vesper_pinnacle','north')
        for z in (12,20,34,44):put(26,36,z,'vesper_roof_cross','north')
        for z in (16,24,32,40):
            put(26,14,z,'crimson_chandelier','north')
    if count:
        assert len(index)==len(f['blocks'])
        buf=io.BytesIO()
        f['DataVersion']=n.Int(4786)
        used=sorted(set(int(b['state']) for b in index.values()))
        remap={k:n.Int(i) for i,k in enumerate(used)}
        f['palette']=n.List[n.Compound]([pal[i] for i in used])
        for b in index.values():b['state']=remap[int(b['state'])]
        f.write(buf)
        path.write_bytes(gzip.compress(buf.getvalue(),mtime=0))
    print(name,sum(count.values()),flush=True)
if __name__=='__main__':
    for path in sorted(ROOT.glob('*.nbt')):
        if not sys.argv[1:] or path.stem in sys.argv[1:]:dress(path)

