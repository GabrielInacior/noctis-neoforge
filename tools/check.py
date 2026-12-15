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
 ns,rid=recipe['result']['id'].split(':')
 assert ns!='noctis' or rid in items,p
 if 'pattern' in recipe:
  pattern=recipe['pattern']
  assert 1<=len(pattern)<=3 and all(1<=len(row)==len(pattern[0])<=3 for row in pattern)
  assert set(''.join(pattern))-{' '}==set(recipe['key']),p
  keys=recipe['key'].values()
 elif 'ingredients' in recipe:
  keys=recipe['ingredients']
  assert 1<=len(keys)<=9
 else:  # smithing (template, base, addition) and cooking (ingredient)
  keys=[recipe[k] for k in ('template','base','addition','ingredient') if k in recipe]
  assert keys,p
  assert p.parent.name!='recipe',('smithing and cooking recipes live in subfolders',p)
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
 # 26.1: horizontal jigsaw reach plus the terrain adaptation padding (12 for beard and bury) must not exceed 128
 sj=read(world/'structure'/(k+'.json'));md=sj.get('max_distance_from_center',80)
 md=md['horizontal'] if isinstance(md,dict) else md
 assert md+(12 if sj.get('terrain_adaptation','none')!='none' else 0)<=128,(k,md)
for p in files(d/'dimension'):
 dim=read(p)
 assert (d/'dimension_type'/(dim['type'][7:]+'.json')).exists()
 if 'biome_source' in dim['generator']:
  for b in dim['generator']['biome_source']['biomes']:assert (world/'biome'/(b['biome'][7:]+'.json')).exists()
 else:assert (world/'biome'/(dim['generator']['settings']['biome'][7:]+'.json')).exists()
for pool in (world/'template_pool').rglob('*.json'):
 for part in read(pool)['elements']:
  loc=part['element'].get('location','')
  if loc.startswith('noctis:'):assert (d/'structure'/(loc[7:]+'.nbt')).is_file(),loc
for glass in ('vesper_chalice','vesper_moon','frost_moon','dawn_sun'):
 pieces=read(a/f'blockstates/{glass}.json')['multipart']
 assert len(pieces)==62
 for piece in pieces:
  model=read(a/'models'/(piece['apply']['model'][7:]+'.json'))
  assert model['render_type']=='minecraft:translucent'
  assert model['elements'][0]['from'][2:]==[7] and model['elements'][0]['to'][2:]==[9]
if len(sys.argv)>1:
 with zipfile.ZipFile(sys.argv[1]) as jar:
  assert not jar.testzip()
  assert 'br/noctis/Noctis.class' in jar.namelist()
  assert not any('Preview' in x or 'Showcase' in x or 'world_preset/flat.json' in x for x in jar.namelist())
  assert all(p.relative_to(res).as_posix() in jar.namelist() for p in res.rglob('*') if p.is_file() and 'test_instance' not in p.parts)
print(f"{len(items)} item definitions, {len(recipes)} recipes, {len(names)} structures, {len(files(world/'biome'))} biomes, {len(files(root/'blockbench','bbmodel'))} rigs. OK")

