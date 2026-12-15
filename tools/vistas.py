"""Original low-resolution environment tiles for the vampire talent map. No input art."""
from PIL import Image, ImageDraw
from pathlib import Path
from random import Random
from math import sin
out=Path(__file__).resolve().parents[1]/'src/main/resources/assets/noctis/textures/gui'
schemes={
 'vesper': ('180f21','76233a','c55453','ffb477','361429','1d1021'),
 'strigoi':('0c131b','2e5046','729358','e0ca76','1c3030','111820'),
 'lilin':('110e27','4e2e74','9567ad','f8c7ff','302144','190f2c'),
 'draugr':('19111c','793331','c65d37','ffbb69','40202a','231421')}
for index,(name,colors) in enumerate(schemes.items()):
    rng=Random(121+index)
    sky,haze,halo,fire,far,near=['#'+v for v in colors]
    im=Image.new('RGB',(174,136),sky)
    d=ImageDraw.Draw(im)
    def box(x,y,w,h,c):
        d.rectangle((x,y,x+w-1,y+h-1),fill=c)
    def blend(a,b,t):
        return tuple(round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))
    for y in range(136):
        box(0,y,174,1,blend(sky,haze,min(1,(y//4*4/116)**1.6)))
    for _ in range(82):
        x,y=rng.randrange(174),rng.randrange(82)
        box(x,y,1,1,blend(sky,fire,rng.uniform(.18,.64)))
    # Moon offset from the central skill and outer branches.
    x=57 if index%2==0 else 116
    for r,c in ((14,blend(sky,haze,.48)),(11,blend(sky,halo,.44)),(9,halo),(8,fire)):
        d.ellipse((x-r,17-r,x+r,17+r),fill=c)
    if index in (1,2):
        d.ellipse((x-5,7,x+9,21),fill=blend(sky,haze,.15))
    for _ in range(30):
        xx,y=rng.randrange(174),rng.randrange(19,80)
        box(xx,y,rng.randrange(4,31),1,blend(sky,haze,min(1,y/110+.13)))
    for j in range(174):
        y=int(86+9*sin(j*.08)+5*sin(j*.15)+3*sin(j*.36))
        box(j,y,1,136-y,far)
    def tower(x,y,w,c,spire=1):
        box(x-w,y,w*2+1,136-y,c)
        box(x-w-1,y+2,2*w+3,2,c)
        if spire:
            for j in range(w+2):
                box(x-j,y-(w+2-j)*3,2*j+1,3,c)
            box(x,y-(w+2)*3-4,1,6,c)
        else:
            for j in range(x-w,x+w+1,3):
                box(j,y-3,2,3,c)
        for j in range(y+6,125,8):
            for u in range(x-w+2,x+w,3):
                if rng.random()<.45:
                    box(u,j,1,3,blend(c,fire,rng.uniform(.28,.78)))
    if name=='vesper':
        for j in range(5,174,12):
            tower(j,rng.randint(96,117),5,near,rng.randrange(2))
        for j in (9,150,162):
            tower(j,75+abs(155-j)%11,4,near)
        for j in (69,81,93,105):
            tower(j,108-abs(j-87)//2,5,near)
    if name=='lilin':
        for j in (5,23,145,165):
            tower(j,79+(j%7)*3,4,near)
        for j in range(0,175,24):
            box(j,105,24,31,near)
            d.ellipse((j+2,109,j+21,145),fill=far)
        for j in range(174):
            box(j,126,1,10,near)
        for _ in range(48):
            box(rng.randrange(174),rng.randrange(126,136),rng.randrange(2,9),1,far)
    if name=='strigoi':
        for j in range(0,174,7):
            y=rng.randrange(78,110)
            for k in range(4):
                d.polygon(((j,y+k*5),(j-3-k,y+9+k*5),(j+3+k,y+9+k*5)),fill=near)
            box(j,y+15,2,24,near)
        box(0,112,174,24,near)
        for j in (5,20,48,88,124,154):
            box(j,95,3,22,near)
            box(j-4,98,11,2,near)
        for _ in range(60):
            box(rng.randrange(174),rng.randrange(100,131),rng.randrange(3,17),1,far)
    if name=='draugr':
        for j in range(174):
            y=int(107+10*sin(j*.06))
            box(j,y,1,136-y,near)
        for j in (6,23,38,141,158,170):
            tower(j,76+j%13,3,near,False)
        for j in range(46):
            box(87-j,89+j,2*j+1,1,near)
            if j%4==0:
                box(87-j,89+j,2*j+1,1,far)
        for _ in range(45):
            box(rng.randrange(174),rng.randrange(100,135),1,1,halo)
    im.save(out/f'vista_{name}.png')
