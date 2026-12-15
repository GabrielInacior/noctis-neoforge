"""Validate resource contracts without running a client. Uses only the Python standard library."""
from pathlib import Path
import json,sys,zipfile
root=Path(__file__).resolve().parents[1]
res=root/'src/main/resources'
a=res/'assets/noctis';d=res/'data/noctis'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def files(p,ext='json'):return sorted(p.glob('*.'+ext))
for p in [*res.rglob('*.json'),*res.rglob('*.mcmeta')]:read(p)
items={p.stem for p in files(a/'items')}
lang=read(a/'lang/en_us.json')
for key in items:
 assert 'item.noctis.'+key in lang or 'block.noctis.'+key in lang,key
 def models(node):
  if node.get('type')=='minecraft:model':yield node['model']
  for k in ['models','cases']:
   for child in node.get(k,[]):yield from models(child.get('model',child) if k=='cases' else child)
  for k in ['on_true','on_false','fallback']:
   if isinstance(node.get(k),dict):yield from models(node[k])
 found=list(models(read(a/'items'/(key+'.json'))['model']))
 assert found,key
 for model in found:
  m=read(a/'models'/(model.split(':')[1]+'.json'))
  for v in m.get('textures',{}).values():
   if v.startswith('noctis:'):assert (a/'textures'/(v.split(':')[1]+'.png')).exists(),v
recipes=sorted((d/'recipe').rglob('*.json'))
for pact in (1,2,3):
 assert (a/f'textures/gui/web/chapel_{pact}.png').is_file()
for line in ['vesper','strigoi','lilin','draugr']:
 assert (a/'textures/gui'/('vista_'+line+'.png')).is_file()
for p in recipes:
 recipe=read(p)
 assert recipe['result']['id'].split(':')[1] in items
 if 'pattern' in recipe:
  pattern=recipe['pattern']
  assert 1<=len(pattern)<=3 and all(1<=len(row)==len(pattern[0])<=3 for row in pattern)
  assert set(''.join(pattern))-{' '}==set(recipe['key']),p
  keys=recipe['key'].values()
 else:
  keys=recipe['ingredients']
  assert 1<=len(keys)<=9
 for k in keys:
  if k.startswith('noctis:'):assert k[7:] in items,(p,k)
for p in files(root/'blockbench','bbmodel'):
 bb=read(p);rig=read(a/'rigs'/(p.stem+'.json'))
 assert sum(len(k['boxes']) for k in rig['parts'])==len(bb['elements'])
 assert {'idle','strike','walk','awaken'}<={k['clip'] for k in rig['tracks']}
 assert (a/'textures/entity'/(p.stem+'.png')).is_file()
world=d/'worldgen'
names={s['structure'][7:] for p in files(world/'structure_set') for s in read(p)['structures']}
assert names=={p.stem for p in files(world/'structure')}
for k in names:
 assert (d/'structure'/(k+'.nbt')).is_file()
 assert (world/'template_pool'/(k+'.json')).is_file()
 assert read(world/'structure'/(k+'.json'))['size']>0
for p in files(d/'dimension'):
 dim=read(p)
 assert (d/'dimension_type'/(dim['type'][7:]+'.json')).exists()
 for b in dim['generator']['biome_source']['biomes']:assert (world/'biome'/(b['biome'][7:]+'.json')).exists()
if len(sys.argv)>1:
 with zipfile.ZipFile(sys.argv[1]) as jar:
  assert not jar.testzip()
  assert 'br/noctis/Noctis.class' in jar.namelist()
  assert not any('Preview' in x or 'world_preset/flat.json' in x for x in jar.namelist())
  assert all(p.relative_to(res).as_posix() in jar.namelist() for p in res.rglob('*') if p.is_file() and 'test_instance' not in p.parts)
print(f"{len(items)} item definitions, {len(recipes)} recipes, {len(names)} structures, {len(files(world/'biome'))} biomes, {len(files(root/'blockbench','bbmodel'))} rigs. OK")

