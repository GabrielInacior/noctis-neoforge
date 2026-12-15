"""Pixel-precise transmutation circles, circling tracery and impact stars."""
from pathlib import Path
from math import sin,cos,tau
from PIL import Image, ImageDraw, ImageColor
from palette import LINES
from heraldry import marks

out=Path(__file__).resolve().parents[1]/'src/main/resources/assets/noctis/textures/particle'
out.mkdir(exist_ok=True)
for family,(line,p) in enumerate(LINES.items()):
    ink=ImageColor.getrgb(p['light'])
    trim=ImageColor.getrgb(p['accent'])
    hot=tuple((x+255)//2 for x in ink)
    for layer in ('circle','orbit','spark'):
        im=Image.new('RGBA',(128,128))
        d=ImageDraw.Draw(im)
        def pt(r,a):
            return round(63.5+r*sin(a)),round(63.5-r*cos(a))
        def border(r,c):
            d.ellipse((64-r,64-r,63+r,63+r),outline=c)
        def diamond(r,x,y,c):
            d.polygon([(x,y-r),(x+r,y),(x,y+r),(x-r,y)],fill=c)
        spokes=4+family%4
        if layer=='circle':
            for r,c in ((60,ink),(59,(*ink,140)),(52,hot),(49,(*ink,180)),(21,trim),(18,ink)):
                border(r,c)
            for j in range(spokes):
                a=tau*j/spokes
                b=a+tau/spokes
                d.line([pt(21,a),pt(49,a+.14),pt(40,(a+b)/2),pt(49,b-.14),pt(21,b)],fill=(*ink,190))
                d.line([pt(39,a),pt(21,(a+b)/2),pt(39,b)],fill=(*hot,160))
                diamond(3,*pt(44,a),hot)
                diamond(2,*pt(44,a),ink)
                for k in range(1,8):
                    x,y=pt(56,a+(b-a)*k/8)
                    if k%2:
                        d.line((pt(54,a+(b-a)*k/8),pt(58,a+(b-a)*k/8)),fill=trim)
                    else:diamond(1,x,y,ink)
            for y,row in enumerate(marks[family].split()):
                for x,pixel in enumerate(row):
                    if pixel=='1': d.rectangle((54+x*2,54+y*2,55+x*2,55+y*2),fill=hot)
        elif layer=='orbit':
            for j in range(spokes):
                a=tau*j/spokes
                b=a+tau/spokes
                d.line([pt(61,a),pt(54,a+.12),pt(43,(a+b)/2),pt(54,b-.12),pt(61,b)],fill=trim)
                diamond(4,*pt(55,a),hot)
                diamond(2,*pt(55,a),ink)
                for k in range(30):
                    d.point(pt(50,a+(b-a)*k/30),fill=(*ink,90+5*k))
        else:
            for j in range(spokes*2):
                a=tau*j/(spokes*2)
                d.polygon([pt(5,a-.47),pt(60 if j%2 else 32,a),pt(5,a+.47)],fill=ink)
                d.line([pt(0,a),pt(48 if j%2 else 25,a)],fill=hot)
            border(16,trim)
            diamond(7,64,64,'white')
        im.save(out/f'rite_{family}_{layer}.png')

