"""Three purpose-built 2:1 pixel-scale backdrops for the Blood Web."""
from pathlib import Path
from random import Random
from PIL import Image,ImageDraw
from math import hypot,cos,sin,pi

out=Path(__file__).resolve().parents[1]/'src/main/resources/assets/noctis/textures/gui/web'
for pact,(ink,shade,tint,lit) in enumerate([
    ('#0e0914','#200f20','#491529','#9f4040'),
    ('#080d1a','#12192b','#193351','#5586a6'),
    ('#100d14','#22171a','#422723','#af7641')],1):
    im=Image.new('RGB',(640,400),ink)
    d=ImageDraw.Draw(im)
    rng=Random(31+pact)
    def rect(x,y,w,h,color):
        d.rectangle((x,y,x+w-1,y+h-1),fill=color)
    # Tracery is fixed to the viewport so it cannot be mistaken for a moving path.
    for r in (110,114,174,179,243,244):
        d.ellipse((320-r,200-r,320+r,200+r),outline=shade)
    for i in range(12):
        a=i*pi/6
        x,y=round(320+140*cos(a)),round(200+140*sin(a))
        d.ellipse((x-34,y-34,x+34,y+34),outline=shade)
    for _ in range(480):
        x,y=rng.randrange(640),rng.randrange(400)
        rect(x,y,1,1,tint if rng.random()<.16 else shade)
    for side in (0,1):
        def pillar(x,y,w,h,color):
            rect(640-x-w if side else x,y,w,h,color)
        for x in (0,40,80):
            y=55+x//2
            for j in range(18):
                edge=(18-j)**2//9
                pillar(x+j,y+edge,1,350-y-edge,shade)
                pillar(x+35-j,y+edge,1,350-y-edge,shade)
                if j in (1,6,17):
                    pillar(x+j,y+edge,1,350-y-edge,ink)
                    pillar(x+35-j,y+edge,1,350-y-edge,ink)
                else:
                    pillar(x+j,y+edge+4,1,100-edge,tint if x<80 else shade)
                    pillar(x+35-j,y+edge+4,1,100-edge,tint if x<80 else shade)
            for k in range(8):
                pillar(x+1,y+16*k+24,34,2,ink)
            for k in range(10):
                pillar(x+17-k,y+52-k,2*k+1,1,shade)
                pillar(x+17-k,y+52+k,2*k+1,1,shade)
            pillar(x+16,y+48,3,8,tint)
            pillar(x+14,y+51,7,2,tint)
            for j in range(3):
                pillar(x-3+j*2,44,2,308,(shade,tint,ink)[j])
            for k in (45,193,198,327):
                pillar(x-5,k,10,3,tint)
                pillar(x-4,k+3,8,2,ink)
        for i in range(7):
            x=10+i*11
            y=rng.randrange(288,340)
            pillar(x-1,y-8,3,8,lit)
            pillar(x,y-11,1,4,lit)
            pillar(x-3,y,7,350-y,tint)
            pillar(x-3,y,2,350-y,shade)
            pillar(x-2,y,5,2,lit)
        pillar(0,350,124,6,shade)
        pillar(0,350,119,1,tint)
    im.save(out/f'chapel_{pact}.png')

