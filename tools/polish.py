from items import *
for i,key in enumerate(sets):
 c,m,h=colors[i]
 for stage in range(1,4):
  im=Image.new('RGBA',(64,64));d=ImageDraw.Draw(im)
  for s in [0,1]:
   x=9+4*s
   d.rectangle((x,12,x+1,12),h);d.point((x+s,12),m)
   if stage>=2:
    d.point((x+s,13),c);d.point((x+s,14),m)
    if i==0:d.point((10+2*s,14),white)
    for j in range(3):d.line((20+s*7,20+j,23+s,23+j),[c,h,m][j])
   if stage>=3:
    for u,v in [(44,20),(36,52)]:d.line((u,v+1,u+3,v+1),m);d.point((u+1,v+2),h)
    d.line((8,9,15,9),gold);d.point((11,10),h)
  texture('entity/mark'+str(i+1)+str(stage),im)
 ui=Image.open(path(A+'textures/gui/sigils'+str(i+1)+'.png')).convert('RGBA')
 for j in range(5):
  im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
  def line(p,col=white,w=1):d.line(p,col,w)
  def rect(p,col):d.rectangle(p,col)
  def gem(x,y,r,col):d.polygon([(x,y-r),(x+r,y),(x,y+r),(x-r,y)],col)
  if j==0:
   if i==0:
    d.polygon([(8,0),(9,4),(13,9),(12,13),(9,15),(5,15),(2,12),(2,9),(6,4)],c)
    d.polygon([(8,2),(12,10),(10,13),(6,14),(3,11)],m);line([(8,5),(5,9),(5,11),(7,12)],h);d.point((6,9),white)
   if i==1:
    for k in range(3):
     x=1+4*k;line([(x,1),(x+3,6),(x+4,11),(x+3,14)],m,2);line([(x,1),(x+3,7),(x+3,12)],h)
   if i==2:
    for x,y in [(1,1),(8,0),(14,1),(15,8),(14,14),(8,15),(1,14),(0,8)]:line([(8,8),(x,y)],gold)
    d.ellipse((3,3,12,12),m,outline=h);gem(8,8,3,white)
  if j==1:
   for k in range(3):
    y=2+k*4;line([(1+k,y),(7,y),(13-k,y-2),(9-k,y+3),(6,y+3)],m,2);line([(2+k,y),(7,y),(13-k,y-2)],h)
   if i==1:gem(6,9,3,white)
   if i==0:rect((6,6,8,11),c);d.point((7,6),white)
  if j==2:
   if i==1:
    for v in [[(7,0),(7,15)],[(0,7),(15,7)],[(2,2),(13,13)],[(2,13),(13,2)]]:line(v,h)
    gem(7,7,5,m);gem(7,7,3,white);gem(7,7,2,c)
   else:
    d.polygon([(0,8),(5,3),(10,3),(15,8),(11,12),(4,12)],c,outline=h);gem(8,8,4,m);gem(8,8,2,white);line([(8,5),(8,10)],ink)
    for x in [4,8,12]:line([(x,1),(x,3)],gold)
  if j==3:
   d.polygon([(1,2),(8,0),(14,2),(13,10),(8,15),(2,10)],c,outline=gold);d.polygon([(3,4),(8,2),(8,13),(4,9)],m)
   if i==0:gem(8,8,3,h)
   if i==1:d.ellipse((5,4,11,10),h);d.ellipse((7,3,12,8),c)
   if i==2:rect((7,3,8,12),white);rect((4,6,11,7),white)
  if j==4:
   for x,y in [(1,3),(8,0),(14,3)]:line([(x,y),(8,10)],h,2)
   line([(1,4),(4,12),(11,12),(14,4)],gold,2);rect((4,14,11,14),h);gem(8,8,4,c);gem(8,8,2,white)
  ui.paste(im,(16*(20+j),0))
 texture('gui/sigils'+str(i+1),ui)
 for j,tier in enumerate(['initiate','ascendant']):
  name=tier+'_'+key
  for part in ['helmet','chestplate','leggings','boots','blade']:
   base=key+'_'+part;id=name+'_'+part
   item(id,tier.title()+' '+lang['item.noctis.'+base])
   recipe(id,[no(gems[i]),'iron_'+('sword' if part=='blade' else part)] if not j else [no(base),no('ichor'),no(gems[i]),'diamond'])
   im=Image.open(path(A+'textures/item/'+base+'.png')).convert('RGBA');d=ImageDraw.Draw(im)
   for x in range(16):
    for y in range(16):
     r,g,b,a=im.getpixel((x,y))
     if a and not j:im.putpixel((x,y),((r+50)//2,(g+54)//2,(b+62)//2,255))
   if j:
    if part!='blade':
     for u in [1,12]:d.polygon([(u,0),(u+1,5),(u+3,5)],h,outline=gold)
     d.rectangle((7,2,8,4),h)
    else:
     for u,v in [(5,4),(12,11),(2,3)]:
      d.line((u-1,v,u+1,v),h);d.line((u,v-1,u,v+1),white)
   texture('item/'+id,im)
  layers={}
  for layer in ['humanoid','humanoid_leggings']:
   im=Image.open(path(A+'textures/entity/equipment/'+layer+'/'+key+'.png')).convert('RGBA')
   d=ImageDraw.Draw(im)
   for x in range(64):
    for y in range(32):
     r,g,b,a=im.getpixel((x,y))
     if a and not j:im.putpixel((x,y),((r+70)//2,(g+74)//2,(b+84)//2,255))
     if a and j and (x+y)%8==0:d.point((x,y),h)
   if j:
    for u in [4,20,44]:
     d.line((u,20,u+3,23),gold);d.line((u,21,u+3,24),m);d.line((u,29,u+3,29),h)
   texture('entity/equipment/'+layer+'/'+name,im);layers[layer]=[dict(texture=no(name))]
  write(A+'equipment/'+name,dict(layers=layers))
item('silver_brand','Silver Brand');recipe('silver_brand',['iron_sword','quartz',no('moonsteel')])
im=Image.new('RGBA',(16,16));d=ImageDraw.Draw(im)
d.line((2,13,12,3),ink,4);d.polygon([(5,9),(11,2),(15,0),(13,5),(7,11)],'#98b3ce',ink);d.line((6,9,13,2),white);d.line((3,7,8,12),gold,2);d.rectangle((1,12,3,14),gold);d.point((6,10),white)
texture('item/silver_brand',im);write(A+'models/item/silver_brand',dict(parent='minecraft:item/handheld',textures=dict(layer0='noctis:item/silver_brand')))
for l in ['en_us','pt_br']:write(A+'lang/'+l,lang)

