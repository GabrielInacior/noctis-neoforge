from pathlib import Path
from PIL import Image,ImageDraw
import json
root=Path('src/main/resources')
for i,key in enumerate(['vesper_heart','fang_crown','dawn_sigil']):
 a=root/'assets/noctis';lang=json.loads((a/'lang/en_us.json').read_text())
 for section,obj in [('items',dict(model=dict(type='minecraft:model',model='noctis:item/'+key))),('models/item',dict(parent='minecraft:item/generated',textures=dict(layer0='noctis:item/'+key)))]:
  (a/section/(key+'.json')).write_text(json.dumps(obj))
 lang['item.noctis.'+key]=key.replace('_',' ').title()
 for l in ['en_us','pt_br']:(a/('lang/'+l+'.json')).write_text(json.dumps(lang,indent=2))
 img=Image.new('RGBA',(16,16));d=ImageDraw.Draw(img);d.ellipse((0,0,15,15),'#291427','#d88a4a')
 ui=Image.open(a/('textures/gui/sigils'+str(i+1)+'.png')).convert('RGBA')
 pic=ui.crop((24*16,0,25*16,16));img.paste(pic,(0,0),pic)
 img.save(a/('textures/item/'+key+'.png'))
 for part in ['helmet','chestplate','boots','leggings','blade']:
  name=['vesper','frost','dawn'][i]
  p=root/('data/noctis/recipe/ascendant_'+name+'_'+part+'.json')
  obj=json.loads(p.read_text());obj['ingredients'].append('noctis:'+key);p.write_text(json.dumps(obj))

