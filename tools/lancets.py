"""Four stained-glass cartoons. Each 48x80 canvas is sampled directly by 15 pane models."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageColor
import random,json,math
R=Path(__file__).resolve().parents[1]/'src/main/resources'
A=R/'assets/noctis';D=R/'data/noctis'
def save(p,v):p.write_text(json.dumps(v,indent=2))
def rgb(c):return ImageColor.getrgb('#'+c)
black='140f21';gold='f5c876';cream='fff6bd';silver='c1dfed'
art=[
 ('vesper_chalice','Chalice of Night','vesper',['4e102a','8f1834','cf2442','541949','a0355f']),
 ('vesper_moon','The Red Keep','vesper',['201947','4d2159','702043','b62740','733f74']),
 ('frost_moon','Winter Vigil','frost',['152051','16427d','1d789a','509caf','433276']),
 ('dawn_sun','First Light','dawn',['481e30','9b3325','c26622','d98a27','625276'])]
lang=A/'lang/en_us.json';en=json.loads(lang.read_text(encoding='utf8'))
tag=R/'data/minecraft/tags/block/mineable/pickaxe.json';mine=json.loads(tag.read_text())
for index,(name,title,line,pal) in enumerate(art):
    rng=random.Random(4839+index)
    im=Image.new('RGBA',(48,80),rgb(black));d=ImageDraw.Draw(im)
    def poly(points,c,outline=black):d.polygon(points,fill=rgb(c),outline=rgb(outline))
    def stroke(points,c,w=1):d.line(points,fill=rgb(c),width=w)
    def disc(x,y,r,c,outline=black):d.ellipse((x-r,y-r,x+r,y+r),fill=rgb(c),outline=rgb(outline))
    def jewel(x,y,r,c):poly([(x,y-r),(x+r,y),(x,y+r),(x-r,y)],c)
    def mirror(pts):return [(47-x,y) for x,y in pts]
    # Individually leaded pieces with subtle glass flecks.
    for i in range(-1,8):
        for j in range(-1,11):
            x=8*i+(j%2)*4;y=j*8
            poly([(x,y-8),(x+4,y),(x,y+8),(x-4,y)],rng.choice(pal))
    disc(23,28,17,pal[0]);disc(23,28,16,gold);disc(23,28,14,pal[2])
    for k in range(16):
        a=k*math.pi/8
        stroke([(23+round(r*math.cos(a)),28+round(r*math.sin(a))) for r in (6,14)],black)
    if index==0:
        for flip in [False,True]:
            p=[(23,33),(18,27),(14,21),(6,17),(8,26),(5,31),(9,31),(13,38),(16,36),(20,42),(23,37)]
            poly(mirror(p) if flip else p,'231830')
            for p in ([(8,20),(14,25),(19,34)],[(9,29),(14,25),(14,33)]):
                stroke(mirror(p) if flip else p,'a04c65')
        poly([(13,38),(34,38),(32,46),(26,51),(26,58),(33,62),(33,64),(14,64),(14,62),(21,58),(21,51),(15,46)],gold)
        poly([(15,40),(32,40),(29,46),(24,49),(18,46)],'c31336')
        stroke([(17,41),(19,45),(22,46)],cream)
        stroke([(24,51),(24,59),(29,62)],'9a552e')
        poly([(23,19),(18,30),(19,34),(23,36),(28,34),(29,30)],'ec143d')
        stroke([(22,26),(20,30),(21,32)],cream)
        for x in (10,37):jewel(x,50,3,cream)
    elif index==1:
        disc(23,28,13,'f34440');disc(23,28,11,'ff7960','ff7960')
        for x,w,top in [(9,3,42),(37,3,39),(16,4,30),(30,4,32),(23,4,22)]:
            poly([(x-w,63),(x-w,top+10),(x,top),(x+w,top+10),(x+w,63)],'241831')
            stroke([(x-w,top+11),(x+w,top+11)],'894460')
            stroke([(x,top-3),(x,top+2)],black)
            for j in range(top+14,61,5):stroke([(x,j),(x,j+2)],gold)
        poly([(5,60),(14,54),(24,57),(34,53),(42,58),(42,69),(5,69)],'301327')
        for x,y in ((12,22),(32,20),(36,25)):
            stroke([(x-3,y-1),(x,y+1),(x+3,y-1)],black)
    elif index==2:
        disc(23,28,13,cream)
        poly([(6,65),(10,50),(18,40),(17,28),(25,34),(36,25),(40,27),(34,36),(29,39),(34,40),(30,45),(37,57),(33,56),(38,65)],'192145')
        poly([(20,39),(28,35),(34,31),(27,40),(29,42),(24,51),(19,56),(23,44)],silver)
        stroke([(23,36),(26,35)],'fff292',2)
        for x,y in [(10,57),(38,60),(16,62)]:
            for h in range(3):poly([(x,y+h*3-9),(x-4,y+h*3),(x+4,y+h*3)],'245068')
    else:
        for j in range(12):
            a=math.pi*j/6
            poly([(23+round(r*math.sin(a+t)),29+round(r*math.cos(a+t))) for r,t in [(6,-.32),(16,0),(6,.32)]],gold)
        disc(23,29,7,cream)
        poly([(20,16),(26,16),(26,27),(35,27),(35,32),(26,32),(26,60),(20,60),(20,32),(12,32),(12,27),(20,27)],gold)
        stroke([(22,18),(22,58)],cream)
        jewel(23,29,4,'ae2127')
        for x in (10,36):
            for h in range(3):jewel(x,47+h*7,4,cream)
    # A continuous pointed lead line, with glass above it instead of a solid black wedge.
    # Trace each quarter circle so even the steep spring of the arch stays closed.
    for left in (True,False):
        def side(x):return x if left else 47-x
        # Two concentric quarter circles meet on the centre seam. Fill by distance
        # rather than several offset strokes, which left pinholes near the apex.
        lead=(black,'754038',gold,black,'c27d43',black)
        for y in range(27):
            for x in range(24):
                band=26-round(math.hypot(26-x,26-y))
                if band<0:
                    d.point((side(x),y),rgb(pal[1] if (x+y)//6%2 else pal[3]))
                elif band<len(lead):
                    d.point((side(x),y),rgb(lead[band]))
        jewel(side(4),4,3,gold)
        for x,c in [(0,black),(1,'754038'),(2,gold),(3,black),(4,'c27d43'),(5,black)]:
            u=x if left else 47-x
            stroke([(u,26),(u,78)],c)
        for y in (27,44,61,73):jewel(3 if left else 44,y,3,cream)
    for y,c in [(67,black),(68,gold),(69,black),(76,black),(77,gold),(78,'a36840'),(79,black)]:
        stroke([(0,y),(47,y)],c)
    for x in range(8,44,8):jewel(x,73,3,gold)
    jewel(23,10,5,gold);jewel(23,10,3,pal[2])
    for y in range(80):
        for x in range(48):
            r,g,b,_=im.getpixel((x,y))
            if (r,g,b)==rgb(black):continue
            value=rng.uniform(.9,1.1)
            im.putpixel((x,y),tuple(min(255,round(value*c)) for c in (r,g,b))+(228,))
    # 64x128 padded for atlas compatibility. UVs reference only the painted region.
    atlas=Image.new('RGBA',(64,128));atlas.paste(im,(0,0))
    # Lower 48x48 holds a rosette. Seven 16x16 strip and singleton variants sit alongside.
    d=ImageDraw.Draw(atlas)
    circle=(23,103)
    for radius,c in [(23,black),(22,gold),(21,black),(20,pal[1]),(18,pal[2]),(16,black)]:
        disc(*circle,radius,c)
    for j in range(12):
        a=math.pi*j/6
        def q(r,t=0):return round(23+r*math.cos(a+t)),round(103+r*math.sin(a+t))
        poly([q(4),q(13,-.26),q(19),q(13,.26)],pal[(j+index)%5])
        stroke([q(8),q(14)],gold)
    jewel(23,103,8,gold);jewel(23,103,6,pal[2]);jewel(23,103,3,cream)
    for j in range(7):
        y=16*j
        d.rectangle((48,y,63,y+15),fill=rgb(pal[0]))
        poly([(48,y+7),(55,y),(63,y+7),(55,y+15)],pal[2])
        if j<4:
            for v in (1,14):stroke([(48,y+v),(63,y+v)],gold)
        if j==0 or j>=4:
            for u in (49,62):stroke([(u,y),(u,y+15)],gold)
        jewel(55,y+7,5,gold);jewel(55,y+7,3,pal[3])
        if j in (1,3,4,6):disc(55,y+7,2,cream)
    # Composite the painted layer onto tinted glass in one pass so opposing faces
    # sort like ordinary panes. Only lead lines and gilding approach opacity.
    tints=[(210,66,100),(134,96,191),(105,190,227),(242,168,69)]
    for y in range(128):
        for x in range(64):
            r,g,b,old=atlas.getpixel((x,y))
            if not old:
                atlas.putpixel((x,y),tints[index]+(42,))
                continue
            if (r,g,b)==rgb(black):alpha=190
            elif r>190 and g>141 and b<212:alpha=180
            elif max(r,g,b)<58:alpha=136
            elif y<80 and x<48 and 6<=x<42 and 17<=y<66 and (r>200 or g>175):alpha=124
            else:alpha=67
            if alpha<100 and (x+y)%37 in (0,1):
                r,g,b=(int(v*.57+108) for v in (r,g,b))
                alpha=90
            atlas.putpixel((x,y),(r,g,b,alpha))
    atlas.save(A/f'textures/block/{name}.png')
    icon=atlas.crop((48,0,64,16));icon.putalpha(255);icon.save(A/f'textures/item/{name}.png')
    en['block.noctis.'+name]=title+' • Glass Pane'
    variants=[]
    for part in range(31):
        ref=f'noctis:block/{name}_{part}'
        if part<15:u,v=part%3*4,(4-part//3)*2
        elif 16<=part<=24:u,v=(part-16)%3*4,10+(2-(part-16)//3)*2
        else:u,v=12,0 if part==15 else 2*(part-24)
        faces={k:{'texture':'#edge','cullface':k} for k in ['east','west','up','down']}
        faces['north']={'texture':'#art','uv':[u,v,u+4,v+2]}
        faces['south']={'texture':'#art','uv':[u+4,v,u,v+2]}
        save(A/f'models/block/{name}_{part}.json',{'parent':'minecraft:block/block','render_type':'minecraft:translucent','textures':{'art':'noctis:block/'+name,'edge':'noctis:block/decor_iron','particle':'noctis:block/'+line+'_stained_glass'},'elements':[{'from':[0,0,7],'to':[16,16,9],'light_emission':3,'shade':False,'faces':faces}]})
        for direction,other,rot in [('east','west',0),('north','south',90)]:
            checks=[{direction:'true'},{other:'true'}]
            if not rot:checks.append({'north':'false','south':'false'})
            variants.append({'when':{'AND':[{'part':str(part)},{'OR':checks}]},'apply':{'model':ref,'y':rot}})
    save(A/f'blockstates/{name}.json',{'multipart':variants})
    save(A/f'models/item/{name}.json',{'parent':'minecraft:item/generated','textures':{'layer0':'noctis:item/'+name}})
    save(A/f'items/{name}.json',{'model':{'type':'minecraft:model','model':'noctis:item/'+name}})
    save(D/f'recipe/{name}.json',{'type':'minecraft:crafting_shaped','category':'decorations','pattern':['GGG','GIG','GGG'],'key':{'G':'noctis:'+line+'_stained_glass','I':'minecraft:'+['red_dye','purple_dye','light_blue_dye','yellow_dye'][index]},'result':{'id':'noctis:'+name,'count':16}})
    loot=json.loads((D/'loot_table/blocks/gothic_candelabra.json').read_text().replace('gothic_candelabra',name))

    save(D/f'loot_table/blocks/{name}.json',loot)
    if 'noctis:'+name not in mine['values']:mine['values'].append('noctis:'+name)
save(lang,en);save(tag,mine)

