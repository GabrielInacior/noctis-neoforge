"""Architectural sets. Run after decor.py, before city_details.py."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor
from random import Random
from palette import LINES
import json

R=Path(__file__).resolve().parents[1]/'src/main/resources'
A=R/'assets/noctis'
D=R/'data/noctis'
T=A/'textures/block'
LANG=A/'lang/en_us.json'
TAG=R/'data/minecraft/tags/block/mineable/pickaxe.json'
lang=json.loads(LANG.read_text(encoding='utf8'))
tags=json.loads(TAG.read_text())
from heraldry import marks
import bjorn_decor as BJ
def write(p,obj):
    p.write_text(json.dumps(obj,indent=2,ensure_ascii=True))
def blend(a,b,t):
    return tuple(round(x*(1-t)+y*t) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
def box(a,b,tex):
    return {'from':a,'to':b,'faces':{face:{'texture':'#'+tex} for face in ('north','east','south','west','up','down')}}
def paint_bjorn():
    """Bjornheim Hold: grey ashlar, bronze, oak, a braided inlay, a glowing rune-knot crest and hearth fire (tools/bjorn_decor.py)."""
    for key,im in (('ashlar',BJ.court_ashlar()),('metal',BJ.court_metal()),('wood',BJ.court_wood()),('inlay',BJ.court_inlay()),('crest',BJ.court_crest()),('fire',BJ.court_fire())):
        name=T/f'bjorn_court_{key}.png'
        im.save(name)
        if im.height>16:write(Path(str(name)+'.mcmeta'),{'animation':{'frametime':3 if key=='crest' else 2}})
def paint(line,p,i):
    if line=='bjorn':
        return paint_bjorn()
    rng=Random(100+i)
    base=p['second']
    metal=p['accent']
    tint=p['dominant']
    hot=p['light']
    dark=blend(base,'#080611',.55)
    for key in ('ashlar','metal','inlay','crest','fire'):
        frames=8 if key in ('fire','crest') else 1
        atlas=Image.new('RGB',(16,16*frames))
        for f in range(frames):
            im=Image.new('RGB',(16,16))
            d=ImageDraw.Draw(im)
            for x in range(16):
                for y in range(16):
                    noise=rng.random()*.08
                    a,b=sorted((min(x,15-x),min(y,15-y)))
                    c=blend(base,'#aba0a7',.07+noise)
                    if key=='metal':
                        c=blend(metal,'#130d17',(.18,.33,.52,.32,.12,.03,.25,.46)[x%8]+noise)
                    elif key=='fire':
                        t=(y+((x*13+f*3+y//4)%7)-2)/18
                        c=blend(tint,hot,max(0,t*1.6)) if t<.6 else blend(hot,'#fff6ca',min(1,(t-.6)*2.3))
                    elif key in ('inlay','crest'):
                        if a==0:c=dark
                        elif a==1:c=blend(metal,base,.2 if x+y<16 else .5)
                        elif a==2:c=dark
                        if a==b==1:c=hot
                        if key=='inlay':
                            if a+b in (7,8):c=blend(metal,base,.25 if a+b==7 else .7)
                            if a+b==9:c=dark
                            if a+b>9:c=blend(tint,base,.25+noise)
                            if a+b>11:c=metal if a+b==12 else hot
                        elif a>=3:
                            if marks[i].split()[y-3][x-3]=='1':
                                c=blend(hot,'#fffad9',max(0,.75-abs(y-2*f)*.24))
                            else:c=blend(tint,'#120d1a',.65+noise)
                    elif x%8==0:c=dark
                    elif x%8==1:c=blend(base,metal,.23)
                    im.putpixel((x,y),ImageColor.getrgb(c) if isinstance(c,str) else c)
            atlas.paste(im,(0,f*16))
        name=T/f'{line}_court_{key}.png'
        atlas.save(name)
        if frames>1:write(Path(str(name)+'.mcmeta'),{'animation':{'frametime':3 if key=='crest' else 2}})
def model(kind,line,i):
    tex={k:'noctis:block/'+line+'_court_'+k for k in ('ashlar','metal','fire','inlay','crest')}
    tex['particle']=tex['ashlar']
    if line=='bjorn' and kind in ('brazier','pinnacle'):
        tex['wood']='noctis:block/bjorn_court_wood'
        return {'parent':'minecraft:block/block','textures':tex,'elements':(BJ.brazier_elems if kind=='brazier' else BJ.pinnacle_elems)(box)}
    elems=[]
    def add(a,b,c):elems.append(box(a,b,c))
    if kind in ('inlay','crest'):
        return {'parent':'minecraft:block/cube_all','textures':{'all':tex[kind]}}
    add([1,0,1],[15,2,15],'ashlar')
    add([2,2,2],[14,3,14],'metal')
    if kind=='pinnacle':
        add([3,3,3],[13,7,13],'ashlar')
        add([2,7,2],[14,8,14],'metal')
        for y,w in [(8,4),(10,3),(12,2),(14,1)]:
            add([8-w,y,8-w],[8+w,y+2,8+w],'metal' if y==14 else 'ashlar')
        for x,z in ((1,1),(1,13),(13,1),(13,13)):
            add([x,2,z],[x+2,8+i%4,z+2],'ashlar')
            add([x,8+i%4,z],[x+2,9+i%4,z+2],'metal')
    else:
        add([5,3,5],[11,6,11],'ashlar')
        add([3,6,3],[13,8,13],'metal')
        add([1,8,1],[15,10,15],'ashlar')
        add([2,10,2],[14,11,14],'metal')
        add([4,11,4],[12,13,12],'fire')
        add([6,13,6],[10,16,10],'fire')
        for x,z in ((2,2),(2,12),(12,2),(12,12)):
            add([x,10,z],[x+2,13+i%3,z+2],'metal')
        for x,z in ((4,4),(10,9),(5,10),(9,4)):
            add([x,12,z],[x+2,14+(x+i)%2,z+2],'fire')
    return {'parent':'minecraft:block/block','textures':tex,'elements':elems}
for i,(line,p) in enumerate(LINES.items()):
    paint(line,p,i)
    for kind,ingredient,count,title in [('inlay','quartz',4,'Mosaic'),('crest','glowstone_dust',2,'Illuminated Crest'),('pinnacle','iron_nugget',2,'Pinnacle'),('brazier','blaze_powder',1,'Votive Brazier')]:
        ident=line+'_'+kind
        key='noctis:'+ident
        ref='noctis:block/'+ident
        lang['block.noctis.'+ident]=p['name']+' '+title
        write(A/f'models/block/{ident}.json',model(kind,line,i))
        variants={'':{'model':ref}} if kind in ('inlay','crest') else {'facing='+f:{'model':ref,'y':90*n} for n,f in enumerate(('north','east','south','west'))}
        write(A/f'blockstates/{ident}.json',{'variants':variants})
        write(A/f'items/{ident}.json',{'model':{'type':'minecraft:model','model':ref}})
        write(D/f'recipe/{ident}.json',{'type':'minecraft:crafting_shapeless','category':'decorations','ingredients':['noctis:'+line+'_bricks','minecraft:'+ingredient,'minecraft:gold_nugget'],'result':{'id':key,'count':count}})
        loot=(D/'loot_table/blocks/gothic_candelabra.json').read_text().replace('gothic_candelabra',ident)
        (D/f'loot_table/blocks/{ident}.json').write_text(loot)
        if key not in tags['values']:tags['values'].append(key)
write(TAG,tags)
write(LANG,lang)
print(len(LINES)*4,'court pieces')

