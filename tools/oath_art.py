"""Original pixel heraldry from the court inlays and thirteen low-resolution oath landscapes (one per bloodline)."""
from pathlib import Path
from random import Random
from math import sin,cos,pi
from PIL import Image,ImageDraw,ImageColor
from palette import LINES
from heraldry import marks
out=Path(__file__).resolve().parents[1]/'src/main/resources/assets/noctis/textures/gui/oaths'
out.mkdir(exist_ok=True)
def mix(a,b,t):
    def rgb(v):return ImageColor.getrgb(v) if isinstance(v,str) else v
    return tuple(round(x*(1-t)+y*t) for x,y in zip(rgb(a),rgb(b)))
ink='#0b0915'
for idx,(name,p) in enumerate(LINES.items()):
    rng=Random(414+idx)
    hue,glint,metal=p['dominant'],p['light'],p['accent']
    silver=mix(metal,'#fff3cd',.48)
    im=Image.new('RGBA',(40,40))
    d=ImageDraw.Draw(im)
    # Three different mounts for the same symbols that repeat on architecture.
    def frame(r,c):
        if idx<4:
            pts=[(0,-18),(6,-14),(15,-14),(15,1),(12,9),(0,18),(-12,9),(-15,1),(-15,-14),(-6,-14)]
        elif idx<8:pts=[(0,-19),(12,-13),(18,0),(12,13),(0,19),(-12,13),(-18,0),(-12,-13)]
        else:pts=[(round(18*cos(pi*q/8)),round(18*sin(pi*q/8))) for q in range(16)]
        d.polygon([(round(19.5+x*r/18),round(19.5+y*r/18)) for x,y in pts],fill=c)
    for r,c in [(18,ink),(17,metal),(16,silver),(15,ink),(14,hue),(13,mix(ink,hue,.25))]:frame(r,c)
    for x,y in [(20,4),(20,35),(5,19),(34,19)]:
        d.polygon([(x,y-2),(x+2,y),(x,y+2),(x-2,y)],fill=glint,outline=ink)
        d.point((x,y),fill=silver)
    mark=marks[idx].split()
    for row,bits in enumerate(mark):
        for col,on in enumerate(bits):
            if on=='0':continue
            x,y=10+col*2,10+row*2
            d.rectangle((x,y,x+1,y+2),fill=ink)
            d.rectangle((x,y,x+1,y+1),fill=mix(silver,glint,.1+.065*row))
            if row==0 or mark[row-1][col]=='0':d.line((x,y,x+1,y),fill='#fff2cc')
    if idx==12:
        # a round Norse shield: a ring of bronze studs around the rim
        for q in range(16):
            a=q*pi/8+pi/16;d.point((round(19.5+15.4*cos(a)),round(19.5+15.4*sin(a))),fill=silver)
    im.save(out/(name+'_seal.png'))
    # Keep the most distinctive silhouettes in the outer margins of the open book.
    w,h=480,270
    im=Image.new('RGB',(w,h),ink)
    d=ImageDraw.Draw(im)
    haze=mix(hue,'#433456',.35)
    moon=mix(glint,'#ffeecb',.6)
    def box(x,y,w,h,c):d.rectangle((x,y,x+w-1,y+h-1),fill=c)
    def disk(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    def poly(pts,c):d.polygon(pts,fill=c)
    def pine(x,y,length,c):
        box(x-1,y-length,3,length,c)
        for j in range(5):
            a=int(length*(.09+.024*j));t=y-length+int(j*length*.14)
            poly([(x,t-6),(x+a,t+length//4),(x,t+length//5),(x-a,t+length//4)],c)
    for y in range(h):box(0,y,w,1,mix(ink,haze,min(.94,(y//5*5/175)**1.6)))
    if idx==12:
        # Bjornheim Hold: the hearth-fire glow of dusk along the fjord horizon
        for y in range(86,186):box(0,y,w,1,mix(mix(ink,haze,min(.94,(y//5*5/175)**1.6)),glint,.78*((y-86)/100)**1.35))
    for _ in range(370):
        x=rng.randrange(w);y=rng.randrange(150)
        d.point((x,y),fill=mix(haze,moon,rng.random()*.55))
    mx,my=36,67
    for r,t in [(29,.18),(23,.36),(18,.72),(17,1)]:disk(mx,my,r,mix(haze,moon,t))
    if idx in (1,2,5,11):disk(mx+7,my-6,15,mix(ink,haze,.26))
    for _ in range(33):
        x=rng.randint(-50,w);y=rng.randint(70,165)
        box(x,y,rng.randrange(20,85),rng.randrange(1,4),mix(haze,ink,rng.random()*.65))
    for layer in range(3):
        for x in range(-32,520,24):
            base=190+layer*15
            peak=rng.randint(109,170)+layer*16
            c=mix(ink,haze,.56-.17*layer)
            poly([(x-36,base),(x+3,peak+7),(x+12,peak),(x+42,base)],c)
            if idx in (4,5):
                poly([(x-8,peak+22),(x+12,peak),(x+23,peak+24),(x+12,peak+14),(x+6,peak+20)],mix(haze,moon,.4-.12*layer))
    far=mix(ink,haze,.28)
    box(0,185,480,85,far)
    if idx==12:
        for y in range(185,236):box(0,y,w,1,mix(far,glint,.34*(1-(y-185)/51)**1.4))
    for side in (0,1):
        def X(x):return 479-x if side else x
        x=X(34)
        if idx in (0,8,9):
            # Vesper's solitary keep, the Order's bell tower and the brass foundry.
            for j,(off,base) in enumerate([(0,96),(19,124),(-16,148),(37,144)]):
                xx=X(off+31); y=base+(26 if not side else 0)
                box(xx-8,y,17,210-y,ink)
                if idx==9:
                    for h0 in (0,5,25):box(xx-10,y+h0,21,3,far)
                    for k in range(5):disk(xx+2*k,y-10-k*8,4+k,mix(ink,haze,.45))
                else:
                    poly([(xx-12,y),(xx,y-37),(xx+12,y)],ink)
                    box(xx,y-45,1,12,metal)
                    if idx==8:box(xx-4,y-42,9,2,moon)
                    else:box(xx,y-43,8,4,hue)
                for yy in range(y+11,190,15):
                    for a in (-4,0,4):box(xx+a,yy,2,5,glint if rng.random()<.36 else far)
        elif idx in (2,10):
            for r in (24,27,34):
                d.ellipse((x-r,133-r,x+r,133+r),outline=metal if r==27 else far)
            for j in range(8):
                a=j*pi/4
                disk(x+round(27*cos(a)),133+round(27*sin(a)),2,moon)
            poly([(x,103),(x+10,133),(x,161),(x-10,133)],ink)
            poly([(x,108),(x+6,133),(x,154)],glint)
            box(x-2,165,5,42,ink)
        elif idx in (1,7,11):
            for j in range(6):
                xx=X(9+j*12);top=rng.randrange(75,143)
                d.line((xx,211,xx-4,top+33,xx+6,top),fill=ink,width=5)
                for sign in (-1,1):
                    yy=top+rng.randrange(9,26)
                    d.line((xx-3,yy+30,xx+sign*12,yy+14,xx+sign*18,yy),fill=ink,width=3)
                    if idx==1:
                        for k in range(7):box(xx+sign*(7+k*2),yy+13-k*2,1,rng.randrange(7,35),far)
                    if idx==7:disk(xx+sign*12,yy,13,far)
                if idx==11:
                    box(xx-7,top-2,15,4,ink)
                    box(xx+3,top+3,2,8,glint)
        elif idx in (3,6):
            for a in range(8):
                xx=X(a*9); y=rng.randint(139,188)
                poly([(xx-9,208),(xx,y-20),(xx+8,208)],ink)
                d.line((xx,y,xx+2,y+16,xx,y+27),fill=glint)
            for j in range(40):disk(X(rng.randrange(64)),rng.randrange(100,211),rng.choice((0,1)),moon)
        elif idx==12:
            # Bjornheim Hold: a turf-roofed longhouse with hearth light on the left shore, a dragon-prow
            # longship under a striped sail on the right, a runestone beside it
            def spoly(pts,c):poly([(X(px),py) for px,py in pts],c)
            def sbox(x0,y0,bw,bh,c):box(X(x0) if not side else X(x0)-bw+1,y0,bw,bh,c)
            lit=mix(haze,moon,.38)
            if side==0:
                spoly([(4,182),(20,154),(70,154),(88,182)],ink)
                d.line([(X(20),154),(X(70),154)],fill=lit)
                d.line([(X(20),155),(X(6),181)],fill=mix(ink,haze,.35))
                sbox(12,181,70,14,ink)
                sbox(20,177,56,2,mix(ink,haze,.22))
                for gx in (21,68):
                    d.line([(X(gx),153),(X(gx-5),141)],fill=ink,width=2)
                    d.line([(X(gx-5),141),(X(gx-8),140)],fill=ink)
                sbox(42,184,9,11,glint);sbox(44,186,5,9,mix(glint,'#fff1c0',.6))
                for wx in (22,30,60,68):sbox(wx,186,4,3,glint)
                for k in range(13):d.point((X(45+k//2+rng.randint(-2,2)),146-k*4),fill=mix(haze,moon,.22+.01*k))
                sbox(92,188,3,26,ink);sbox(100,191,3,26,ink);sbox(108,194,3,24,ink)
                for k in range(26):sbox(40+rng.randint(-8,8),197+k*2,rng.randint(3,12),1,mix(far,glint,rng.uniform(.25,.8)))
            else:
                spoly([(10,226),(22,238),(92,238),(106,218),(110,196)],ink)
                spoly([(110,196),(104,190),(100,196),(104,201)],ink)
                sbox(108,190,3,3,metal)
                sbox(54,144,3,74,ink);sbox(24,145,62,2,ink)
                spoly([(26,148),(84,148),(80,204),(30,204)],mix(hue,ink,.35))
                for k in range(5):spoly([(30+k*11,148),(35+k*11,148),(34+k*11,204),(31+k*11,204)],mix(metal,ink,.38))
                for k in range(8):disk(X(24+k*9),221,3,metal if k%2 else mix(hue,silver,.2))
                for k in range(22):sbox(18+rng.randint(0,70),242+k*1,rng.randint(6,26),1,mix(far,glint,rng.uniform(.1,.35)))
                spoly([(122,186),(123,158),(128,150),(134,158),(135,186)],ink)
                sbox(128,160,1,16,glint);d.line([(X(128),164),(X(131),161)],fill=glint);d.line([(X(128),168),(X(131),165)],fill=glint)
        else:
            for j in range(11):pine(X(j*7),204,rng.randrange(28,99),ink)
        for j in range(120):
            xx=X(rng.randrange(76));yy=rng.randrange(192,254)
            box(xx,yy,rng.randint(1,12),1,mix(haze,moon,rng.random()*.4))
        for j in range(9):pine(X(rng.randrange(70)),rng.randrange(260,290),rng.randrange(24,90),ink)
    box(0,255,480,15,ink)
    im.save(out/(name+'.png'))
print(len(LINES),'crests and',len(LINES),'landscapes')

