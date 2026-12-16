"""Hand-built pixel furniture and structural parts. Run after court.py."""
from pathlib import Path
from PIL import Image,ImageColor
import json,random
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'src/main/resources'
A=R/'assets/noctis'
D=R/'data/noctis'
lang=A/'lang/en_us.json'
en=json.loads(lang.read_text(encoding='utf8'))
tags={k:R/f'data/minecraft/tags/block/mineable/{k}.json' for k in ['axe','pickaxe']}
mine={k:json.loads(p.read_text()) for k,p in tags.items()}
def save(path,v):path.write_text(json.dumps(v,indent=2,ensure_ascii=True))
# Faction names, wood, shade, cloth colour, fabric light, highlights
sets=[
 ('vesper','Vesper','#28101a','#602430','#600a23','#bc2741','#e6ae56'),
 ('frost','Frostfang','#291e1c','#75543f','#24405d','#508799','#eee4c8'),
 ('dawn','Dawnwatch','#362115','#895937','#674219','#c68331','#fbe6a5'),
 ('bjorn','Bjornheim','#2a1c12','#4a3524','#1d3f78','#2f6bb8','#d9b36a')]
# Decor.prop clan of each set: 1 vampires, 2 werewolves, 3 hunters (bjorn is the fifth werewolf line)
CLAN={'vesper':1,'frost':2,'dawn':3,'bjorn':2}
records=[]
for faction,(line,title,timber,bark,fabric,shine,edge) in enumerate(sets):
    rng=random.Random(854+faction)
    def mix(a,b,t):
        return tuple(round(u*(1-t)+v*t) for u,v in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
    tex={'stone':line+'_court_ashlar','trim':line+'_court_metal','gem':line+'_court_fire',
         'iron':'decor_iron','light':'decor_wax','ink':'gloom_bricks','glass':line+'_stained_glass'}
    for key in ['wood','silk','canvas','binding','rug','parchment']:
        im=Image.new('RGB',(16,16))
        for x in range(16):
            for y in range(16):
                n=rng.uniform(-.06,.06)
                if key=='wood':
                    v=(.13,.34,.57,.71,.53,.49,.38,.22)[x%8]
                    if (x*7+y//4)%11==0:v+=.15
                    c=mix(timber,bark,v+n)
                elif key=='silk':
                    v=(.13,.30,.56,.71,.91,.58,.32,.14)[x%8]
                    c=mix(fabric,shine,v+n)
                    if y%8==3 and x%8==4:c=mix(shine,edge,.53)
                elif key=='canvas':
                    stripe=x//4%2
                    c=mix(fabric,shine,.49+n+(x%4)*.1) if stripe else mix(edge,bark,.24+n-(x%4)*.05)
                    if y in (1,14):c=mix(timber,edge,.57)
                elif key=='rug':
                    u,v=abs(7.5-x),abs(7.5-y)
                    c=mix(fabric,shine,.4+n)
                    if max(u,v)==6.5 or u+v in (2,6):c=mix(edge,bark,.23+n)
                    elif u+v in (3,7) or max(u,v)>7:c=mix(timber,bark,.29)
                elif key=='binding':
                    c=mix([fabric,bark,'#25424b','#482131'][x//4],timber,.17+n)
                    if x%4==0:c=mix(timber,bark,.16)
                    elif y in (2,4,11,13):c=mix(edge,bark,.3)
                else:
                    c=mix('#f6e2ab',bark,.2+n)
                    if 2<=x<=13 and 2<y<13 and y%2 and rng.random()<.75:c=mix(timber,bark,.65)
                im.putpixel((x,y),c)
        tex[key]=line+'_hall_'+key
        im.save(A/f'textures/block/{tex[key]}.png')
    pieces=[]
    def box(x,y,z,X,Y,Z,key,glow=False):
        assert 0<=x<X<=16 and 0<=y<Y<=16 and 0<=z<Z<=16
        faces={face:{'texture':'#'+key} for face in ['north','east','south','west','up','down']}
        part={'from':[x,y,z],'to':[X,Y,Z],'faces':faces}
        if glow:
            part['light_emission']=13
            part['shade']=False
        pieces.append(part)
    def plate(w,y,h,k):box(8-w,y,8-w,8+w,y+h,8+w,k)
    def detail(id,recipe,label,light=0,seat=0,count=1,stone=False):
        name=line+'_'+id
        full='noctis:'+name
        bounds=[min(b['from'][k] for b in pieces) for k in range(3)]+[max(b['to'][k] for b in pieces) for k in range(3)]
        records.append('    Decor.prop("'+name+'", '+str(CLAN[line])+', '+str(light)+', '+str(seat)+', '+', '.join(map(str,bounds))+');')
        en['block.noctis.'+name]=title+' '+label
        used={next(iter(part['faces'].values()))['texture'][1:] for part in pieces}
        refs={k:'noctis:block/'+tex[k] for k in sorted(used)}
        # Let resource packs supply natural timber, masonry and iron grain.
        # Bjornheim keeps its own oak boards, dressed grey ashlar and hammered bronze (tools/court.py).
        for k,choices in {'wood':['stripped_dark_oak_log','stripped_spruce_log','stripped_oak_log','noctis:block/bjorn_court_wood'],
                          'stone':['polished_blackstone_bricks','stone_bricks','tuff_bricks','noctis:block/bjorn_court_ashlar'],
                          'iron':['netherite_block']*3+['noctis:block/decor_bronze']}.items():
            if k in refs:refs[k]=choices[faction] if ':' in choices[faction] else 'minecraft:block/'+choices[faction]
        refs['particle']=refs['stone' if 'stone' in refs else 'wood' if 'wood' in refs else sorted(refs)[0]]
        model={'parent':'minecraft:block/block','render_type':'minecraft:cutout','textures':refs,'elements':pieces}
        save(A/f'models/block/{name}.json',model)
        pieces.clear()
        ref='noctis:block/'+name
        save(A/f'blockstates/{name}.json',{'variants':{'facing='+v:{'model':ref,'y':i*90} for i,v in enumerate(('north','east','south','west'))}})
        save(A/f'items/{name}.json',{'model':{'type':'minecraft:model','model':ref}})
        save(D/f'recipe/{name}.json',{'type':'minecraft:crafting_shapeless','category':'decorations','ingredients':['noctis:'+line+'_inlay']+['minecraft:'+k for k in recipe.split()],'result':{'id':full,'count':count}})
        (D/f'loot_table/blocks/{name}.json').write_text((D/'loot_table/blocks/gothic_candelabra.json').read_text().replace('gothic_candelabra',name))
        target=mine['pickaxe' if stone else 'axe']['values']
        if full not in target:target.append(full)
    def legs(y):
        for x in (1,13):
            for z in (2,12):
                box(x,0,z,x+2,y,z+2,'wood')
                box(x,1,z,x+2,2,z+2,'trim')
    def horns(y,z):
        for x in (1,13):
            if faction==0:
                box(x,y,z,x+2,y+3,z+2,'iron')
                box(x+.5,y+3,z+.5,x+1.5,y+4,z+1.5,'trim')
            if faction==1:
                box(x,y,z,x+2,y+3,z+2,'light')
                box(x-1 if x==1 else x+2,y+2,z,x if x==1 else x+3,y+4,z+2,'light')
            if faction==2:
                box(x,y,z,x+2,y+4,z+2,'trim')
                box(x-1,y+2,z,x+3,y+3,z+2,'trim')
            if faction==3:      # carved newel with a round bear-ear knob and a bronze stud
                box(x,y,z,x+2,y+2,z+2,'wood')
                box(x-1 if x==1 else x,y+2,z,x+2 if x==1 else x+3,y+3.5,z+2,'wood')
                box(x-.5 if x==1 else x+1.5,y+3.5,z+.5,x+.5 if x==1 else x+2.5,y+4,z+1.5,'trim')
    # Bases and capitals have complementary profiles for modular colonnades.
    plate(8,0,3,'stone');plate(7,3,2,'trim');plate(6,5,4,'stone');plate(7,9,1,'trim');plate(5,10,6,'stone')
    detail('plinth','stone_bricks','Column Base',count=4,stone=True)
    plate(5,0,16,'stone')
    for x in (2,11):
        for z in (2,11):box(x,0,z,x+3,16,z+3,'wood' if faction in (1,3) else 'iron' if faction==0 else 'light')
    for s in (2,13):
        box(7,0,s,9,16,s+1,'trim')
        box(s,0,7,s+1,16,9,'trim')
    detail('pillar','stone_bricks stone_bricks','Fluted Pillar',count=4,stone=True)
    plate(5,0,5,'stone');plate(6,5,2,'trim');plate(7,7,5,'stone');plate(8,12,1,'trim');plate(8,13,3,'stone')
    for x in (1,12):
        for z in (1,12):box(x,3,z,x+3,10,z+3,'trim' if faction!=1 else 'light')
    detail('capital','chiseled_stone_bricks','Carved Capital',count=4,stone=True)
    # Two light fixtures plus a suspended cage with coloured embers.
    plate(4,0,2,'stone');plate(3,2,1,'trim');plate(1,3,6,'iron');plate(3,9,2,'trim')
    for x,z,h in [(7,7,16),(6,8,14),(8,6,15)]:box(x,11,z,x+2,h,z+2,'gem',True)
    detail('torch','torch stick','Processional Torch',14,count=4)
    box(5,2,14,11,14,16,'iron');box(6,5,8,10,7,14,'trim')
    box(5,7,6,11,9,12,'iron');box(6,9,7,10,13,11,'gem',True)
    box(7,13,8,9,16,10,'gem',True)
    for x in (5,10):box(x,9,6,x+1,12,7,'trim')
    detail('sconce','torch iron_nugget','Wall Sconce',13,count=4,stone=True)
    plate(1,12,4,'iron');plate(3,11,1,'trim');plate(5,9,2,'iron');plate(3,3,6,'gem')
    for x in (4,11):
        for z in (4,11):box(x,3,z,x+1,9,z+1,'trim')
    plate(5,2,1,'iron');plate(2,0,2,'trim')
    detail('pendant','lantern iron_nugget','Hanging Lantern',15,count=2,stone=True)
    # Soft furniture, formal seating, desks and small dressing items.
    legs(5);box(1,5,1,15,7,15,'wood');box(2,7,2,14,9,14,'silk')
    box(2,9,13,14,12,15,'wood');box(3,9,12,13,13,14,'silk')
    for x in (1,13):box(x,7,2,x+2,10,13,'wood')
    horns(12,13)
    detail('armchair','oak_stairs leather',['Tufted Armchair','Antler Seat','Chapter Chair','Jarl’s Armchair'][faction],seat=.52)
    legs(4);box(0,4,1,16,6,15,'wood');box(0,6,1,16,8,15,'silk')
    box(0,8,11,16,13,15,'silk');box(0,13,12,16,14,15,'trim')
    for x in (2,10):box(x,8,9,x+4,12,11,'canvas')
    detail('settle','oak_stairs white_wool',['Velvet Settee','Fur Settle','Officers’ Bench','Hall Settle'][faction],seat=.46)
    legs(10);box(0,10,0,16,12,16,'wood');box(2,7,2,14,10,6,'wood')
    box(7,8,1,9,9,2,'trim');box(2,12,3,10,12.3,11,'parchment')
    box(11,12,10,14,14,13,'ink');box(12,14,11,13,16,12,'light')
    detail('desk','paper black_dye',['Scribe’s Desk','Pathfinder Desk','Cartographer Desk','Skald’s Desk'][faction])
    box(1,0,2,15,2,15,'wood');box(1,14,2,15,16,15,'wood')
    for x in (1,13):box(x,2,3,x+2,14,15,'wood')
    box(3,2,13,13,14,15,'wood');box(3,7,3,13,8,13,'trim')
    if faction==0:
        box(3,2,5,13,7,13,'binding');box(3,8,5,10,14,13,'binding')
        box(10,8,7,13,12,10,'gem',True)
    elif faction==1:
        for y in [2,8]:
            for j in range(3):box(3,y+j*1.5,4,12,1.5+y+j*1.5,13,['silk','light','canvas'][j])
    elif faction==2:
        for y in [2,8]:
            for x in (4,7,10):
                box(x,y,5,x+2,y+4,8,'glass');box(x+.5,y+4,6,x+1.5,y+5,7,'trim')
    else:                   # mead kegs with bronze hoops and a drinking horn on each shelf
        for y in [2,8]:
            for x in (3,8):
                box(x,y,5,x+4,y+5,11,'wood');box(x-.3,y+1,4.7,x+4.3,y+1.6,11.3,'trim');box(x-.3,y+3.4,4.7,x+4.3,y+4,11.3,'trim')
            box(12,y,6,14,y+2,10,'light');box(12.5,y+2,7,13.5,y+3.5,9,'trim')
    detail('hutch','barrel bookshelf',['Occult Bookcase','Hide Cupboard','Apothecary Hutch','Mead Hutch'][faction],light=3 if faction==0 else 0)
    box(1,0,5,15,1,11,'wood');box(2,1,7,14,15,9,'silk');box(0,15,6,16,16,10,'trim')
    for x in (0,14):box(x,0,6,x+2,15,10,'wood')
    for x in (3,7,11):box(x,2,6,x+1,14,7,'trim')
    detail('screen','stick white_wool','Folding Screen',count=3)
    box(0,0,0,16,1,16,'rug')
    detail('runner','white_carpet gold_nugget','Embroidered Rug',count=6)
    # Tent construction pieces. The lean-to joins the ridgeline at its high edge.
    for j in range(4):
        box(0,1+4*j,4*j,16,4+4*j,4*j+4,'canvas')
        if j<3:box(0,2+4*j,3+4*j,16,6+4*j,4*j+4,'silk')
    detail('tent_roof','white_wool stick stick','Sloped Canvas',count=6)
    box(0,10,0,16,13,16,'canvas');box(0,13,3,16,15,13,'silk');box(0,15,6,16,16,10,'trim')
    detail('tent_ridge','white_wool oak_slab','Tent Ridge',count=6)
    box(0,13,0,16,16,16,'canvas');box(0,9,0,16,13,2,'silk')
    for i in range(4):
        box(i*4,7,0,i*4+3,9,2,'silk');box(i*4+1,6,0,i*4+2,7,2,'trim')
    detail('valance','white_wool string','Scalloped Awning',count=6)
    plate(1.5,0,16,'wood');plate(2,2,2,'trim');plate(2,12,2,'trim')
    detail('tent_pole','stick string','Bound Tent Pole',count=8)
    # Countertop dioramas vary in silhouette and material by faction.
    box(0,0,1,16,1,15,'wood')
    if faction==0:
        for x,z,h in ((2,3,6),(7,7,9),(11,4,5)):
            box(x,1,z,x+3,h,z+3,'gem',True);box(x+1,h,z+1,x+2,h+2,z+2,'trim')
            box(x+.5,h+2,z+.5,x+2.5,h+3,z+2.5,'wood')
    elif faction==1:
        for j in range(3):box(1,1+2*j,3,11,3+2*j,14,['silk','light','wood'][j])
        for x in (11,13):box(x,1,2,x+2,6,6,'light')
    elif faction==2:
        for x in (1,5,9):box(x,1,2,x+3,4,13,'parchment')
        box(4,4,3,10,6,12,'binding');box(12,1,5,15,7,8,'trim')
    else:                   # two mead kegs, a bronze-hooped cask on its side and a horn
        box(1,1,2,7,7,8,'wood');box(.7,2.5,1.7,7.3,3.2,8.3,'trim');box(.7,5,1.7,7.3,5.7,8.3,'trim')
        box(8,1,3,15,6,9,'wood');box(8,2,2.7,15,2.7,9.3,'trim');box(8,4.5,2.7,15,5.2,9.3,'trim')
        box(2,1,10,6,3,14,'light');box(3,3,11,5,4.5,13,'trim')
    detail('wares','barrel paper',['Tincture Tray','Trapper’s Bundle','Scroll Assortment','Mead Casks'][faction],light=4 if faction==0 else 0)
    box(0,0,1,16,2,15,'wood');box(1,2,2,15,11,14,'wood')
    for x in (1,13):box(x,2,1,x+2,11,15,'iron')
    box(0,11,1,16,12,15,'trim');box(0,12,1,16,14,15,'wood')
    box(6,7,0,10,12,1,'trim');box(7,8,0,9,10,.25,'ink')
    detail('trunk','chest iron_nugget',['Heirloom Trunk','Travel Chest','Expedition Trunk','Sea Chest'][faction])
    box(0,0,2,16,1,14,'wood')
    for x in (2,7,12):
        h=7+(x%3)*2
        box(x-1,1,6,x+2,3,9,'trim');box(x,3,7,x+1,h,8,'light')
        box(x,h,7,x+1,h+2,8,'gem',True)
    detail('votives','candle gold_nugget','Votive Candles',11,count=2)
    # Ribbed roof support and corbel, thin floor-to-ceiling hangings.
    for j in range(4):box(2,j*4,12-4*j,14,j*4+4,16,'stone' if faction not in (1,3) else 'wood')
    if faction==3:          # a bear skull in relief on the lowest step: cranium, snout, ears and dark sockets
        box(4.5,.5,10.6,11.5,4,12,'light');box(6.5,.5,9.6,9.5,2.5,10.6,'light');box(5,4,11,6.6,5,12,'light');box(9.4,4,11,11,5,12,'light')
        box(5.3,2,10.5,6.6,3.2,10.7,'ink');box(9.4,2,10.5,10.7,3.2,10.7,'ink');box(7.4,1.4,9.4,8.6,1.9,9.6,'ink')
        box(5.5,4.5,10,10.5,5.5,11,'trim')
    detail('corbel','stone_brick_stairs gold_nugget','Vault Corbel' if faction<3 else 'Bear-Skull Corbel',count=4,stone=faction!=3)
    box(0,14,12,16,16,15,'wood');box(1,2,13,15,14,14,'silk')
    for x in (1,13):box(x,0,12,x+2,14,13,'trim')
    for x in (5,9):box(x,1,13,x+2,14,15,'silk')
    detail('curtain','red_wool string','Drapery',count=4)
    # The centre rail spans the entire block. End pieces close only the outer edge.
    for end in ['left','middle','right']:
        box(0,5,3,16,7,14,'wood')
        box(0,7,3,16,8,12,'silk')
        box(0,7,12,16,12,14,'wood')
        box(0,12,12,16,13,14,'trim')
        box(0,13,12,16,14,15,'wood')
        box(0,2,9,16,4,11,'wood')
        for x in (2,12):box(x,0,4,x+2,5,13,'wood')
        for x in (3,7,11):box(x,8,11,x+1,12,12,'trim')
        if end!='middle':
            x=14 if end=='left' else 0
            box(x,0,2,x+2,10,15,'wood')
            box(x,10,2,x+2,11,14,'trim')
            box(x,11,11,x+2,16,14,'wood')
            if faction==3:      # bear-head end: skull, snout with a bronze nose, round ears
                box(x,11,3,x+2,15,8,'wood');box(x+.3,11.5,2.4,x+1.7,13.7,3.2,'wood');box(x+.5,12.4,2,x+1.5,13.3,2.6,'trim')
                box(x,15,4,x+.9,16,6,'wood');box(x+1.1,15,4,x+2,16,6,'wood')
            else:
                box(x,11,2,x+2,13,4,'trim')
        detail('pew_'+end,{'left':'stick oak_stairs','middle':'oak_stairs oak_slab','right':'stick oak_stairs stick'}[end],('Longbench • ' if faction==3 else 'Choir Pew • ')+end.title(),seat=.46,count=3)
    plate(5,0,2,'stone')
    plate(3,2,1,'trim')
    box(7,3,7,9,16,9,'iron')
    box(2,10,7,14,12,9,'iron')
    box(7.5,4,6.5,8.5,15,9.5,'trim')
    box(3,10.5,6.5,13,11.5,9.5,'trim')
    box(6.5,9.5,6,9.5,12.5,10,'gem',True)
    for x in (1,13):box(x,9,7,x+2,13,9,'trim')
    box(6,14,7,10,16,9,'trim')
    detail('roof_cross','gold_ingot iron_bars','Crested Roof Cross',9,count=2,stone=True)
save(lang,en)
for k,p in tags.items():save(p,mine[k])
(ROOT/'src/main/java/br/noctis/HallPieces.java').write_text("""package br.noctis;

// Generated by tools/joinery.py. Models and bounds share the same source.
final class HallPieces {
  static void register() {
"""+'\n'.join(records)+"""
  }
}
""")
print(len(records),'models and registrations')


