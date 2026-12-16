"""Final pass after dungeon generation. Works across jigsaw boundaries without moving sockets.

`apply(sid, center, edit)` holds the arena finish itself (porticoes, ribs, inlays and lamps round the
boss dais) and talks to the template only through `edit(x, y, z, block, mode, **props)` with
coordinates relative to `center` (the floor four below the lair marker). tools/dungeons.py calls it on
the designed structure before the pieces are cut, so every jigsaw variant carries the same arena.
`dress(sid)` keeps the original file-based route for already exported, single-variant dungeons.
"""
from pathlib import Path
import gzip,io,math,struct
import nbtlib as n
D=Path(__file__).resolve().parents[1]/'src/main/resources/data/noctis/structure'
# Distance between the boss and the floor beneath the original dais is four.
# Each pattern has a separate vault profile, radial inlay and pillar finish.
styles={
    'winter':('polished_deepslate','blue_ice','sea_lantern','packed_ice','deepslate_tile'),
    'court':('polished_blackstone_bricks','red_nether_bricks','ochre_froglight','crimson_planks','polished_blackstone_brick'),
    'order':('tuff_bricks','waxed_cut_copper','ochre_froglight','chiseled_tuff_bricks','stone_brick'),
    'ash':('nether_bricks','polished_blackstone','shroomlight','red_nether_bricks','nether_brick'),
    'void':('end_stone_bricks','purpur_block','pearlescent_froglight','obsidian','purpur'),
    'crypt':('deepslate_bricks','bone_block','verdant_froglight','chiseled_deepslate','deepslate_brick')}
# Minimum heights chosen from the original arenas. Outdoor arenas get broken arches.
rooms={
 'sunken_catacombs':('crypt',14),'black_cathedral':('court',13),'witchfinder_spire':('order',10),
 'plague_asylum':('crypt',12),'crimson_castle':('court',9),'gallows_fort':('order',10),
 'bone_colosseum':('crypt',10),'werewolf_den':('winter',14),'blood_citadel':('court',14),
 'cinder_forge':('ash',16),'basalt_prison':('ash',10),'void_cathedral':('void',26),
 'end_ossuary':('void',13),'flesh_labyrinth':('crypt',13),'ivory_colossus':('void',15),
 'glacial_catacombs':('winter',12)}


def apply(sid,edit):
    """The arena finish for sid through edit(x, y, z, material, mode='air', **attrs) (relative coordinates)."""
    style,height=rooms[sid]
    stone,inset,lamp,band,stairs=styles[style]
    # Inset aisle lights lead across the threshold. Four diagonal lanes stay open for dodging.
    for x in range(-9,10):
        for z in range(-9,10):
            r=math.hypot(x,z)
            if r>9.25:continue
            a,b=sorted((abs(x),abs(z)))
            if b<=4:
                y=min(3,5-b)
                if b==0:continue
                edit(x,y,z,lamp if a==b and b==2 else stone if b==4 else inset if a in (0,b) else band,'stone')
            elif b>=6:
                angle=math.atan2(x,z)
                flutes={'order':4,'winter':6,'court':8,'void':5,'ash':3,'crypt':4}[style]
                if abs(r-7.6-.95*math.cos(angle*flutes))<.52:edit(x,0,z,inset,'stone')
                if a==1:edit(x,0,z,lamp if b in (6,9) else band,'stone')
    # Rib heights change the silhouette. Narrower halls have lower, flatter arches.
    profiles={'order':[5,6,7,7,7], 'crypt':[4,6,7,8,8], 'court':[4,5,6,8,9],
              'void':[5,7,8,9,11], 'winter':[4,5,6,7,8], 'ash':[4,5,6,6,6]}
    # Four corbelled gateways facing the dais. The central 5x5 column is left clear, even overhead.
    for sx,sz in ((1,0),(0,1),(-1,0),(0,-1)):
        for side in (-1,1):
            for j in range(5):
                across=(4-j)*side
                x,z=sx*7-sz*across,sz*7+sx*across
                top=min(height-1,profiles[style][j])
                # Buttress each pier with a stepped foot and a second, outer arc.
                outward=('east' if sx>0 else 'west') if sx else ('south' if sz>0 else 'north')
                if j==0:
                    for dy in range(1,top+1):
                        edit(x+sx,dy,z+sz,band if dy in (1,top) else stone)
                    edit(x-sx,1,z-sz,stairs+'_stairs',facing=outward)
                    edit(x-sx,top-1,z-sz,stairs+'_stairs',facing=outward,half='top')
                    if style in ('court','order'):
                        edit(x-sx,top,z-sz,'lantern')
                if style=='winter' and j in (1,3):
                    for rise in range(2,5 if j==1 else 4):
                        edit(x,top+rise,z,'packed_ice' if rise==2 else 'blue_ice')
                if style=='void' and j==4:
                    for dy in range(3):edit(x,top+dy,z,'amethyst_block' if dy!=1 else lamp)
                    continue
                if style=='ash' and j in (1,3):
                    edit(x,top-2,z,'iron_chain')
                    edit(x,top-3,z,'lantern',hanging='true')
                if style=='court' and j in (1,2,3):
                    edit(x+sx,top+1,z+sz,'red_stained_glass')
                    edit(x+sx,top+2,z+sz,stone)
                if style=='crypt' and j<3:
                    edit(x+sx,top+1,z+sz,'bone_block')
                if style=='order':
                    edit(x+sx,top,z+sz,'waxed_cut_copper')
                    edit(x+sx,top+1,z+sz,'waxed_cut_copper_slab')
                if j==0:
                    for h in range(1,top+1):edit(x,h,z,lamp if h==3 else band if h==1 or h==5 else stone)
                if j==4 and style=='winter':continue
                edit(x,top,z,band if j==4 else stone)
                edit(x,top+1,z,stone if j%2 else inset)
                if j>0:
                    face=('east' if -sz*side>0 else 'west') if sz else ('south' if sx*side>0 else 'north')
                    edit(x,top-1,z,stairs+'_stairs',facing=face,half='top')
                if j==4:
                    edit(x,top-2,z,'iron_chain')
                    edit(x,top-3,z,'soul_lantern' if style in ('winter','crypt','void') else 'lantern',hanging='true')
        if height>=12:
            for j in range(2,8):
                y=height+1-j//2
                for dv in (-1,1):
                    x,z=sx*j-sz*dv*3,sz*j+sx*dv*3
                    edit(x,y,z,band if j in (3,6) else stone)
                    for dy in range(1,6):edit(x,y+dy,z,stone)


def blocked(old,mode):
    if mode=='air':return old!='air'
    return old in ('air','water','lava','bedrock','ritual_circle') or old.endswith(('_stairs','_slab','_plate','_bars','_wall'))


def dress(sid):
    here=D/'dungeons'/sid
    paths={tuple(map(int,p.stem[1:].split('_'))):p for p in here.glob('t*.nbt')}
    # Original emitter chooses the most central bottom tile (lower coordinates break ties).
    start=tuple(max(i[j] for i in paths)//2 if j!=1 else 0 for j in range(3))
    assert start not in paths,(sid,start)
    paths[start]=D/(sid+'.nbt')
    size=[0,0,0]
    anchor=None
    for key,path in paths.items():
        data=gzip.decompress(path.read_bytes())
        header=data.index(b'\x09\x00\x04size\x03\x00\x00\x00\x03')+12
        size=list(map(max,size,struct.unpack_from('>iii',data,header)))
        if b'noctis_lair_' in data:anchor=key
    if anchor is None:return
    cache={}
    def read(key):
        if key not in cache:
            f=n.load(paths[key])
            cache[key]=(f,{tuple(map(int,e['pos'])):e for e in f['blocks']},{})
        return cache[key]
    f=read(anchor)[0]
    marker=next(e for e in f['entities'] if 'noctis_lair' in e['nbt'].get('Tags',[]))
    center=[k*s+int(v) for k,s,v in zip(anchor,size,marker['blockPos'])]
    center[1]-=4
    assert center[1]>=1, (sid,"arena foundation below template",center)
    def edit(x,y,z,material,mode='air',**attrs):
        pos=[c+q for c,q in zip(center,(x,y,z))]
        key=tuple(v//s for v,s in zip(pos,size))
        if key not in paths:return
        f,index,pal=read(key)
        e=index.get(tuple(v%s for v,s in zip(pos,size)))
        if e is None or 'nbt' in e:return
        old=str(f['palette'][e['state']]['Name']).split(':')[-1]
        if blocked(old,mode):return
        k=material,tuple(attrs.items())
        if k not in pal:
            v=n.Compound(Name=n.String('minecraft:'+material))
            if attrs:v['Properties']=n.Compound({a:n.String(b) for a,b in attrs.items()})
            if v not in f['palette']:f['palette'].append(v)
            pal[k]=f['palette'].index(v)
        e['state']=n.Int(pal[k])
    apply(sid,edit)
    for key,(f,index,pal) in cache.items():
        if not pal:continue
        # Side gallery spawners start in staggered waves rather than all on one tick.
        for (x,y,z),e in index.items():
            tag=e.get('nbt')
            if tag and tag.get('id')=='minecraft:mob_spawner':
                tag['Delay']=n.Short(45+(x*13+y*7+z*5)%90)
        buf=io.BytesIO();f.write(buf)
        paths[key].write_bytes(gzip.compress(buf.getvalue(),mtime=0))
    print(sid,rooms[sid][0],center,len(cache),flush=True)
if __name__=='__main__':
    for sid in rooms:dress(sid)
