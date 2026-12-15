from PIL import Image,ImageDraw
from pathlib import Path
import random,math
root=Path('src/main/resources/assets/noctis/textures/gui');root.mkdir(parents=True,exist_ok=True)
rng=random.Random(877)
ink='#0d0b17';gold='#c48b4d';hi='#ffe2a0';mut='#754137';line='#463040';iv='#ffffda'
def make(w,h):
 global im,d
 im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
def save(n):im.save(root/(n+'.png'))
def rect(x,y,w,h,c):d.rectangle([x,y,x+w-1,y+h-1],fill=c)
def frame(x,y,w,h,c):
 d.rectangle([x,y,x+w-1,y+h-1],outline=c)
def diamond(x,y,r,c):
 d.polygon([(x,y-r),(x+r,y),(x,y+r),(x-r,y)],fill=c)
def star(x,y,c):
 rect(x-1,y,3,1,c);rect(x,y-2,1,5,c);d.point((x,y),iv)
def ring(x,y,r,c):
 d.ellipse((x-r,y-r,x+r,y+r),outline=c)
def moon(x,y,r,c):
 d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def tower(x,y,w,light):
 rect(x-w,y,2*w+1,190-y,'#100e1d')
 for j in range(3*w):rect(x-j//3,y-3*w+j,1+2*(j//3),1,'#100e1d')
 rect(x,y-3*w-4,1,7,ink)
 for yy in range(y+3,186,7):
  for xx in range(x-w+2,x+w-1,3):
   if rng.random()<.34:rect(xx,yy,1,3,light)
def border(x,y,w,h):
 for j,c in enumerate([ink,mut,gold,'#352132',line]):frame(x+j,y+j,w-2*j,h-2*j,c)
 for a in [0,1]:
  for b in [0,1]:
   X=x+(w-1)*a;Y=y+(h-1)*b;s=1-2*a;t=1-2*b
   for j in range(12):
    d.point((X+s*(4+j),Y+t*(15-j)),gold)
    d.point((X+s*(5+j),Y+t*(15-j)),mut)
   diamond(X+s*5,Y+t*5,4,ink);diamond(X+s*5,Y+t*5,3,gold);diamond(X+s*5,Y+t*5,2,'#ba2844');d.point((X+s*4,Y+t*4),hi)
pal=[('#955fa6','#e8a8f8','#4d284e'),('#c53356','#ff9479','#631e38'),('#3585ad','#9aeaff','#25405f'),('#b87034','#ffdd85','#593239')]
for f,(red,light,shade) in enumerate(pal):
 make(316,226);rect(0,0,316,226,ink)
 for j in range(3500):
  x=rng.randrange(316);y=rng.randrange(226);rect(x,y,rng.randrange(1,4),1,rng.choice(['#171421','#1b1626','#211925']))
 for y in range(49,191):
  k=(y-49)/141
  color=tuple(int(a*(1-k)+b*k) for a,b in zip([16,13,30],bytes.fromhex(shade[1:])))
  rect(11,y,177,1,color)
 for j in range(165):
  x=rng.randrange(13,185);y=rng.randrange(51,167)
  if j%18: d.point((x,y),rng.choice([mut,shade,gold,line]))
  else:star(x,y,red)
 for r in [73,70,56,55,39]:ring(99,122,r,shade)
 for j in range(60):
  a=j*math.pi/30;diamond(round(99+70*math.sin(a)),round(122+70*math.cos(a)),1 if j%5 else 2,mut if j%5==0 else shade)
 moon(99,119,25,shade);moon(99,119,23,red);moon(105,112,21,shade)
 for j in range(25):
  x=rng.randrange(15,180);y=rng.randrange(135,180)
  rect(x,y,min(185-x,rng.randrange(5,29)),1,shade)
 for x,y,w in [(17,128,5),(32,164,6),(46,176,4),(60,184,5),(138,179,5),(152,158,6),(165,141,5),(178,163,7)]:tower(x,y,w,red)
 for j in range(100):
  x=rng.randrange(14,185);y=188-rng.randrange(12);rect(x,y,2,190-y,ink)
 rect(10,20,181,29,ink);rect(10,191,184,21,ink)
 frame(10,48,179,143,mut);frame(11,49,177,141,line)
 rect(194,48,112,143,'#17111e');frame(194,48,112,143,mut);frame(195,49,110,141,line)
 for x in [10,194]:
  w=179 if x==10 else 112
  rect(x+1,48,w-2,1,gold);rect(x+1,190,w-2,1,gold)
  for xx in [x+1,x+w-2]:
   for y in [48,190]:diamond(xx,y,2,gold);d.point((xx,y),hi)
 rect(11,27,294,1,mut)
 for x in [13,302,157]:diamond(x,27,2,gold)
 for i in range(3):
  rect(19+i*4,15-i*2,3,3+i*2,red)
  rect(35-i*4,15-i*2,3,3+i*2,red)
 diamond(28,17,5,gold);diamond(28,17,3,red);d.point((27,16),hi)
 border(0,0,316,226)
 save('book'+str(f))
 make(164,164)
 moon(82,82,81,'#0c0916ed');ring(82,82,81,mut);ring(82,82,79,gold);ring(82,82,76,shade)
 for j in range(100):
  a=j*math.pi/50
  d.line([(82+math.cos(a)*72,82+math.sin(a)*72),(82+math.cos(a)*(78 if j%5 else 80),82+math.sin(a)*(78 if j%5 else 80))],fill=gold if j%5==0 else shade)
 for r in [53,51,29,26]:ring(82,82,r,shade)
 pts=[(82+round(53*math.sin(i*math.pi*.4)),82-round(53*math.cos(i*math.pi*.4))) for i in range(5)]
 for j in range(5):d.line([pts[j],pts[(j+2)%5]],fill=mut)
 for x,y in pts:moon(x,y,18,ink);ring(x,y,18,gold);ring(x,y,16,mut)
 save('dial'+str(f))
 make(40,40);moon(20,20,19,shade);ring(20,20,19,gold)
 def sym(x,y,w,h,c):
  rect(x,y,w,h,c);rect(40-x-w,y,w,h,c)
 if f==1:
  for i in range(6):
   sym(3+2*i,8+i,2,16-abs(i-2)*3,red);sym(3+2*i,7+i,2,2,light)
  sym(13,6,3,16,ink);sym(15,9,3,12,ink)
  rect(13,13,14,14,ink);rect(16,26,8,4,ink);sym(14,18,5,2,light);sym(16,24,2,4,iv)
  diamond(20,14,3,gold);diamond(20,14,2,red)
 elif f==2:
  sym(9,6,4,20,ink);sym(13,9,3,13,ink);sym(10,9,2,6,red)
  rect(11,14,18,14,ink)
  for i in range(5):sym(6+i*2,16+i*2,3,8,red);sym(7+i*2,16+i*2,3,2,light)
  rect(15,24,10,9,'#586074');sym(12,19,5,2,light);rect(17,24,6,4,ink);sym(16,29,2,3,iv)
 else:
  rect(11,9,18,20,ink);rect(14,7,12,5,ink);rect(10,12,20,3,red);rect(4,15,32,3,ink)
  rect(14,24,12,8,ink);sym(13,20,5,2,light);sym(12,23,3,7,gold);rect(19,19,2,12,gold);diamond(20,14,4,gold);diamond(20,14,2,iv)
  sym(8,27,5,4,red)
 save('face'+str(f))
 make(16*25,16)
 for i in range(25):
  tile=Image.new('RGBA',(16,16));old=d;d=ImageDraw.Draw(tile)
  def path(pts,c=light,w=1):d.line(pts,fill=c,width=w)
  k=i%16
  if k==0:
   moon(8,10,5,red);d.polygon([(8,1),(4,8),(12,8)],fill=red);path([(7,6),(5,9),(5,11),(7,12)],iv)
  elif k==1:
   moon(5,6,3,red);moon(10,6,3,red);d.polygon([(2,7),(13,7),(8,14)],fill=red);rect(7,5,2,7,iv);rect(5,7,6,2,iv)
  elif k==2:
   moon(8,8,6,light);moon(11,5,5,(0,0,0,0));star(11,4,gold)
  elif k==3:
   d.polygon([(2,3),(8,1),(13,3),(12,10),(8,14),(3,10)],fill=red,outline=gold);path([(8,3),(8,11)],iv);rect(5,6,7,1,iv)
  elif k==4:
   for j in range(3):path([(3+4*j,3),(2+4*j,9),(4+4*j,13)],light,2)
  elif k==5:
   path([(1,8),(5,4),(10,4),(14,8),(10,12),(5,12),(1,8)],gold);diamond(8,8,3,red);rect(8,6,1,5,iv)
  elif k==6:
   for j in range(3):diamond(4+j*4,9-(j%2)*4,3,light);diamond(4+j*4,9-(j%2)*4,1,red)
  elif k==7:
   path([(2,4),(4,11),(12,11),(14,4),(10,7),(8,2),(6,7),(2,4)],gold,2);diamond(8,9,2,light)
  elif k==8:
   for y in [3,8]:path([(2,y),(8,y+2),(13,y),(8,y+5),(2,y)],light)
  elif k==9:
   for j in [3,6]:ring(8,8,j,red)
   star(8,8,iv);rect(1,7,14,1,gold)
  elif k==10:
   for a,b in [(2,13),(13,2)]:path([(a,3),(b,12)],light,2)
   diamond(8,8,4,red);diamond(8,8,2,iv)
  elif k==11:
   for j in range(8):
    a=j*math.pi/4;path([(8,8),(8+round(7*math.cos(a)),8+round(7*math.sin(a)))],gold)
   moon(8,8,4,red);diamond(8,8,2,iv)
  elif k==12:
   path([(9,1),(4,8),(10,8),(6,14)],light,2)
  elif k==13:
   path([(3,2),(12,2),(4,13),(12,13),(3,2)],gold);diamond(8,10,2,light)
  elif k==14:
   for j in range(3):path([(2,4+4*j),(8,3+4*j),(13,1+4*j)],light)
  else:
   for j in range(3):
    path([(2+j*2,4+j*3),(7,7+j*3),(13-j*2,4+j*3)],red,2)
   star(8,4,iv)
  if i>=16:star(12,3,gold)
  d=old;im.paste(tile,(16*i,0))
 save('sigils'+str(f))

