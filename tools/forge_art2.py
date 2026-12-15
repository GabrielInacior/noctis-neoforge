from PIL import Image,ImageDraw
import json,uuid,random,base64,io,math
from pathlib import Path
R=Path('src/main/resources/assets/noctis')
B=Path('blockbench')
B.mkdir(exist_ok=True)
def uid():return str(uuid.UUID(int=rng.getrandbits(128),version=4))
def tint(color,d):
 c=bytes.fromhex(color)
 return tuple(max(0,min(255,k+d)) for k in c)
def build(f,name,stage=1,role=-1):
 global rng
 rng=random.Random(4421+f+stage*10+role)
 tex=Image.new('RGBA',(256,256));draw=ImageDraw.Draw(tex)
 x0=y0=height=0
 uv={};el=[];bones={};outline=[];anims=[]
 dark=['2a1d36','34263e','242d40','22313c'][f]
 coat=['','644569','596681','455463'][f]
 edge=['','89617a','8791a3','718389'][f]
 acc=['','ae2248','426887','905324'][f]
 glow=['','ff3755','59eaff','ffcb4c'][f]
 ivory='f8e5bd';gold='d99c4d';ink='110e1b'
 def bone(n,pivot,parent=None):
  obj=dict(name=n,uuid=uid(),origin=list(pivot),rotation=[0,0,0],color=0,children=[],visibility=True,export=True,isOpen=True)
  bones[n]=obj
  (bones[parent]['children'] if parent else outline).append(obj)
 def box(parent,mat,x,y,z,w,h,d,tag=''):
  nonlocal x0,y0,height
  k=(mat,w,h,d,tag)
  if k not in uv:
   W=2*(w+d);H=h+d
   if x0+W>256:x0=0;y0+=height+1;height=0
   assert y0+H<256
   uv[k]=[x0,y0]
   for X,Y,A,C in [(d,0,w,d),(d+w,0,w,d),(0,d,d,h),(d,d,w,h),(d+w,d,d,h),(2*d+w,d,w,h)]:
    for i in range(A):
     for j in range(C):
      v=rng.choice([-6,-3,0,0,0,3,6])
      if min(A,C)>2:v+=10 if j==0 else -14 if j==C-1 else 0
      if mat in (coat,edge,dark,acc) and A>=3 and C>=3:
       v+=(-13 if i==0 or i==A-1 else 4)
       v+=10 if j==1 and i%4 else 0
       if f==2:
        v+=18 if (j+2*(i%2))%5==0 else -9 if (i+3*j)%5==0 else 0
       elif (i+j)%6<2:v+=6
       if mat==acc and j==C-2:v+=20
      if mat==gold:v+=15 if j==0 else -7
      draw.point((x0+X+i,y0+Y+j),tint(mat,v))
   x0+=W+1;height=max(height,H)
  u,v=uv[k]
  faces={a:{'uv':b,'texture':0} for a,b in zip(['north','east','south','west','up','down'],[[u+d,v+d,u+d+w,v+d+h],[u,v+d,u+d,v+d+h],[u+2*d+w,v+d,u+2*d+2*w,v+d+h],[u+d+w,v+d,u+2*d+w,v+d+h],[u+d+w,v+d,u+d,v],[u+d+2*w,v,u+d+w,v+d]])}
  obj=dict(name=tag or parent+'_'+str(len(el)),type='cube',uuid=uid(),origin=bones[parent]['origin'],box_uv=True,uv_offset=[u,v],faces=faces,rotation=[0,0,0],color=1,**{'from':[x-w/2,y,z-d/2],'to':[x+w/2,y+h,z+d/2]})
  bones[parent]['children'].append(obj['uuid']);el.append(obj)
 bone('body',(0,12,0))
 bone('head',(0,23,-2 if f==2 else 0),'body')
 box('body',dark,0,11,0,8,11,5)
 box('body',coat,0,16,-.5,12 if f==2 else 10,7,6)
 box('body',acc,0,12,0,9,2,6)
 box('body',gold,0,12,-3,3,2,1)
 box('body',ink,0,12.5,-3.6,1,1,1)
 for s,side in [(-1,'R'),(1,'L')]:
  arm='arm'+side;leg='leg'+side
  bone(leg,(s*2.3,12,0))
  bone('foot'+side,(s*2.3,5,1),leg)
  box(leg,coat if f==2 else dark,s*2.3,5,0,4,7,4)
  box('foot'+side,dark,s*2.3,1,1 if f==2 else 0,4,5,4)
  box('foot'+side,ink,s*2.3,0,-1,4,2,6)
  box('foot'+side,edge if f==2 else acc,s*2.3,4,1 if f==2 else 0,4,1,5)
  X=7 if f==2 else 6
  bone(arm,(s*X,21,0),'body')
  bone('hand'+side,(s*X,16,0),arm)
  box(arm,coat,s*X,15,0,4,7,4)
  box(arm,edge if f==2 else dark,s*X,19,-.5,5,4,5)
  box(arm,coat if f==2 else gold,s*X,19,-.5,5,1,6)
  box('hand'+side,dark,s*X,10,-.5,4,6,4)
  box('hand'+side,acc if f!=2 else edge,s*X,13,-1,4,2,5)
  box('hand'+side,glow,s*X,13,-3.5,2,1,1)
  if f==2:
   for j in [-1,0,1]:
    box('hand'+side,ivory,s*X+j,8,-2.5,1,2,1)
    box('foot'+side,ivory,s*2.3+j,0,-4,1,1,1)
   for j in range(3):
    box('body',edge if j==0 else coat,s*(2+j),18+j,-3.5,2,4,2)
    box('body',coat,s*(5+j),22-j,.5,2,2,3)
   box('head',coat,s*4,25,-2,2,4,6)
   box('head',edge,s*4.5,24,-2,1,3,4)
   box('head',dark,s*3,30,-1,3,3,3)
   box('head',coat,s*3.5,33,-1,2,2,2)
   box('head',acc,s*3,31,-2.5,1,2,1)
  else:
   box('body',acc,s*3,14,-3.5,1,8,1)
   box('body',gold,s*2,17,-4,1,5,1)
   box('body',acc,s*4,7,1,2,6,5)
   box('body',gold,s*4,7,1,2,1,6)
   box('body',coat,s*4,22,-1,3,2,5)
   if f==1:
    wing='wing'+side;tip='tip'+side
    bone(wing,(s*3,21,2),'body');bone(tip,(s*14,29,4),wing)
    for j in range(6):
     box(wing,coat,s*(4+j*2),21+j,3.5,2,3,2)
     box(wing,'801e45',s*(4+j*2),12+j//2,4,2,10+j-j//2,1)
    for j in range(6):
     box(tip,dark,s*(15+j*2),27-j*2,4,2,3,2)
     box(tip,acc if j<3 else '831737',s*(15+j*2),12-[4,2,0,3,1,2][j],4.5,2,16-2*j+[4,2,0,3,1,2][j],1)
    for j in range(3):
     box(tip,coat,s*(15+j*2),13-j*2,3.5,1,15-2*j,1)
    box(tip,ivory,s*14,29,4,1,3,1)
    box('head',dark,s*3,30,0,2,4,3)
    box('head',gold,s*3.5,33,0,1,2,2)
    box('head',acc,s*4,25,0,1,5,7)
   else:
    bone('cape'+side,(s*2,22,3),'body')
    box('cape'+side,acc,s*2.5,5,4,5,17,1)
    box('cape'+side,gold,s*4.5,5,3.9,1,17,1)
    box('cape'+side,dark,s*2.5,4,4,5,2,1)
    box('head',gold,s*3,24,-4,1,4,1)
    box('head',edge,s*4,24,0,1,6,7)
    box('head',gold,s*5,29,0,1,2,2)
 if f==2:
  box('head',coat,0,23,-2,8,8,8)
  box('head',edge,0,24,-7,5,3,4)
  box('head',ink,0,26,-9,3,2,1)
  box('head',ink,0,23,-7,5,1,4)
  box('head',coat,0,22,-7,5,1,4)
  for s in [-1,1]:box('head',ivory,s*1.5,22.8,-9,1,2,1)
  bone('tail',(0,12,2),'body')
  box('tail',coat,0,10,6,3,3,8);box('tail',edge,0,9,11,3,3,3)
 else:
  box('head',dark,0,23,0,8,8,8)
  box('head',ink,0,24,-4,7,5,1)
  box('body',gold,0,19,-4,3,3,1)
  box('body',glow,0,20,-4.7,1,1,1)
  if f==1:
   box('head',edge,0,24,-4.6,5,2,1)
   for s in [-1,1]:box('head',ivory,s*1.5,23,-5,1,2,1)
   box('head',gold,0,28,-4.5,1,3,1)
   box('head',glow,0,29,-5,1,1,1)
  else:
   box('head',dark,0,29,-.5,14,1,12)
   box('head',coat,0,30,0,9,3,9)
   box('head',dark,0,33,0,7,1,7)
   box('head',acc,0,30,0,9,1,10)
   box('head',gold,0,29,-5.5,3,3,1)
   box('head',glow,0,30,-6,1,1,1)
   box('head',gold,0,24,-5,1,5,1)
   box('head',edge,0,23,-4,5,2,2)
   box('head',acc,4,32,1,1,3,2);box('head',gold,5,34,1,1,3,2)
 for s in [-1,1]:
  z=-6 if f==2 else -4.6
  box('head',ink,s*2.5,26,z,3,2,1)
  box('head',glow,s*2.2,26.5,z-.5,2,1,1)
  box('head',edge if f==2 else coat,s*2.8,28,z,3,1,1)
  box('head',ivory,s*1.6,26.5,z-.85,1,1,1)
 # Layered collars, armor inlays and evolved silhouettes.
 for s,side in [(-1,'R'),(1,'L')]:
  X=7 if f==2 else 6
  if f==2:
   for j in range(3):
    box('body',edge if j!=1 else coat,s*(2+j*1.25),17+j,-4.7,2,3,1)
    box('arm'+side,coat,s*(7.5+j*.5),20-j,-2,2,2,3)
   box('head',dark,s*2.7,27.8,-6.4,3,1,1)
   box('head',edge,s*2.5,24,-6.3,1,2,2)
   box('head',ink,0,25.8,-9.6,3,1,1)
  else:
   box('arm'+side,gold,s*X,21,-3.3,4,1,1)
   box('hand'+side,edge,s*X,11,-2.7,3,1,1)
   for j in range(3):box('body',gold if j==0 else acc,s*(1+j),20+j,-4.1,1,1,1)
   if f==1:
    box('head',edge,s*3,25,-4.8,1,1,1)
    box('head',gold,s*4.2,25,-3,1,2,1)
    for j in range(4):box('wing'+side,dark,s*(5+j*2),13+j,3.4,1,11,1)
   else:
    box('head',gold,s*5,29.5,-6.3,3,1,1)
    box('body',dark,s*3,10,-3,2,3,2)
  if stage>=2:
   box('arm'+side,gold if f!=2 else edge,s*(X+.5),22,-.4,5,2,5)
   box('arm'+side,glow,s*(X+.5),22,-3.2,3,1,1)
   box('leg'+side,edge,s*2.3,6,-2.3,3,3,1)
   box('leg'+side,glow,s*2.3,7,-2.9,1,1,1)
   for j in range(2):box('body',coat if f==2 else acc,s*(4+j),22+j,1,2,3,4)
  if stage>=3:
   for j in range(3):
    if f!=3:box('head',gold if f==1 else ivory,s*(4+j),31+j,-.3,1,2,2)
    else:box('head',acc if j!=2 else gold,s*(3+j),32+j,1,1,2,3)
    box('arm'+side,ivory if f==2 else gold,s*(X+j),23+j*.5,0,1,j+1,1)
   if f==1:box('tip'+side,gold,s*15,21,3,1,7,1)
   box('body',glow,s*2,18,-4.8,1,2,1)
  if role==0:box('arm'+side,edge,s*X,21,-.5,6,3,6)
  if role==1:
   box('head',gold,s*2,26,-7 if f==2 else -5.6,3,2,1)
   box('head',glow,s*2,26,-7.6 if f==2 else -6.2,2,1,1)
  if role==2:
   box('head',acc,s*3,31,0,2,5,3)
   box('hand'+side,glow,s*X,9,-1,3,2,3)
 if role==2:
  box('head',gold,0,34,0,8,1,6);box('head',glow,0,34,-3.2,2,2,1)
 if f==2:
  idleangle=19
 def anim(n,length,tracks,loop=True):
  a=dict(uuid=uid(),name=n,length=length,loop='loop' if loop else 'once',snapping=20,animators={})
  for b,vals in tracks.items():
   frames=[]
   for j,(x,y,z) in enumerate(vals):
    frames.append(dict(channel='rotation',uuid=uid(),time=length*j/(len(vals)-1),interpolation='linear',data_points=[dict(x=str(x),y=str(y),z=str(z))]))
   a['animators'][bones[b]['uuid']]=dict(name=b,type='bone',keyframes=frames)
  anims.append(a)
 idle={'body':[(3,0,0),(0,0,0),(3,0,0)]};walk={};attack={'body':[(0,0,0),(6,-22,0),(15,23,0),(0,0,0)],'armR':[(0,0,0),(-115,10,-20),(-48,-20,8),(0,0,0)]}
 rise={'body':[(26,0,0),(-9,0,0),(0,0,0)],'head':[(25,0,0),(-16,0,0),(0,0,0)]}
 for s,k in [(-1,'R'),(1,'L')]:
  idle['arm'+k]=[(-8,0,-5*s),(-13,0,-9*s),(-8,0,-5*s)]
  idle['hand'+k]=[(-12,0,0),(-19,0,0),(-12,0,0)]
  walk['leg'+k]=[(s*v,0,0) for v in [38,0,-38,0,38]]
  walk['foot'+k]=[(x,0,0) for x in ([0,22,5,0,0] if s==1 else [5,0,0,22,5])]
  walk['arm'+k]=[(-s*v,0,0) for v in [34,0,-34,0,34]]
  rise['arm'+k]=[(-30,0,0),(-30,0,-67*s),(0,0,0)]
  if f==1:
   idle['wing'+k]=[(0,s*x,0) for x in [-14,-54,-14]]
   idle['tip'+k]=[(0,s*x,0) for x in [-22,18,-22]]
   rise['wing'+k]=[(0,-52*s,20*s),(0,12*s,0),(0,0,0)]
  if f==3:
   idle['cape'+k]=[(v,s*5,0) for v in [8,15,8]]
   walk['cape'+k]=[(v,0,0) for v in [5,23,5]]
 if f==2:idle['tail']=[(14,v,0) for v in [24,-24,24]]
 if f==2:
  idle['body']=[(19,0,0),(23,0,0),(19,0,0)]
  idle['head']=[(-16,0,0),(-20,0,0),(-16,0,0)]
  for side in ['R','L']:
   idle['hand'+side]=[(-34,0,0),(-44,0,0),(-34,0,0)]
   idle['leg'+side]=[(-15,0,0),(-12,0,0),(-15,0,0)]
   idle['foot'+side]=[(26,0,0),(24,0,0),(26,0,0)]
 anim('idle',.9 if f==1 else 2,idle);anim('walk',1,walk);anim('strike',.35,attack,False);anim('awaken',.7,rise,False)
 buf=io.BytesIO();tex.save(buf,'PNG')
 obj=dict(meta=dict(format_version='4.10',model_format='free',box_uv=True),name=name,resolution=dict(width=256,height=256),elements=el,outliner=outline,animations=anims,textures=[dict(name=name+'.png',id='0',uuid=uid(),width=256,height=256,uv_width=256,uv_height=256,relative_path=name+'.png',source='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode(),internal=True)])
 (B/(name+'.bbmodel')).write_text(json.dumps(obj))
 print(name,len(el),len(bones))
for i,n in enumerate(['nightwing','direwolf','dawnwarden'],1):
 for stage in [1,2,3]:build(i,n+('' if stage==1 else str(stage)),stage)
 for role in [0,1,2]:build(i,n+'_guard'+str(role),1,role)
