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
import re
for mob in re.findall(r'new Kind\("([a-z_]+)"', (root/'src/main/java/br/noctis/Fiends.java').read_text(encoding='utf8')):
 assert mob+'_spawn_egg' in items,mob
# Every bloodline (parsed from Bloodline.java) has everything the reference line (nightblade) has: its oath, its signature
# weapon, 5 tiers x 5 pieces, the altar and the 24-piece kit, the gui art, the rigs and the particle sprites, at the sizes the Java reads.
def png_size(p):
 b=p.read_bytes()[:24]
 assert b[:8]==b'\x89PNG\r\n\x1a\n',p
 return int.from_bytes(b[16:20],'big'),int.from_bytes(b[20:24],'big')
bloodlines=re.findall(r'new Line\("(\w+)", "[^"]*", "[^"]*", 0x[0-9a-fA-F]+, "(\w+)"',(root/'src/main/java/br/noctis/Bloodline.java').read_text(encoding='utf8'))
assert len(bloodlines)>=13 and bloodlines[-1][0]=='bjorn',bloodlines
REF='nightblade'
template=sorted(p.relative_to(res).as_posix() for p in res.rglob('*') if p.is_file() and REF in p.name and '_hideout' not in p.name and not p.name.startswith('afx_'))  # afx_* are each line's own art-effect props, never a shared template
assert len(template)>350,len(template)
gui=a/'textures/gui'
sizes={'oaths/{}.png':(480,270),'oaths/{}_seal.png':(40,40),'sigils_{}.png':(400,16),'plate_{}.png':(56,22),'book_{}.png':(316,226),'web/backdrop_{}.png':(640,400)}
missing=[]
for n,(line,weapon) in enumerate(bloodlines):
 need={t.replace(REF,line) for t in template}|{f'assets/noctis/items/{weapon}.json'}
 need|={f'assets/noctis/textures/particle/rite_{n}_{layer}.png' for layer in ('circle','orbit','spark')}
 if line in ('vesper','strigoi','lilin','draugr','bjorn'):need.add(f'assets/noctis/textures/gui/vista_{line}.png')
 absent=sorted(x for x in need if not (res/x).is_file())
 missing+=[(line,x) for x in absent]
 for pat,size in sizes.items():
  f=gui/pat.format(line)
  if f.is_file() and png_size(f)!=size:missing.append((line,f'{f.name} is {png_size(f)}, expected {size}'))
 # the 24-piece kit and the tiers, counted explicitly so a renamed template cannot hide a gap
 for piece in ('helmet','chestplate','leggings','boots','blade'):
  for prefix in ('initiate_','','ascendant_','exalted_','eternal_'):
   if not (a/'items'/f'{prefix}{line}_{piece}.json').is_file():missing.append((line,f'tier item {prefix}{line}_{piece}'))
 if not (a/'items'/f'oath_{line}.json').is_file() or not (a/'blockstates'/f'{line}_oath_altar.json').is_file():missing.append((line,'oath item or altar'))
 kit=[x for x in need if x.startswith('assets/noctis/items/'+line+'_') and not x.endswith(tuple('_'+p+'.json' for p in ('helmet','chestplate','leggings','boots','blade')))]
 assert len(kit)>=24 or any(l==line for l,_ in missing),(line,len(kit))
for line,_ in bloodlines:
 for sheet,(w,h) in {'web/seal_lines.png':(102,34),'web/talent_lines.png':(60,20)}.items():
  assert png_size(gui/sheet)==(w,h*len(bloodlines)),(sheet,png_size(gui/sheet))
 break
assert png_size(gui/'arts.png')==(256,16*((36+12*len(bloodlines)+15)//16)),png_size(gui/'arts.png')
if missing:
 by={}
 for line,x in missing:by.setdefault((line,x.rsplit('/',1)[0] if '/' in x else x),[]).append(x.rsplit('/',1)[-1])
 for (line,folder),names in sorted(by.items()):print('MISSING',line,folder,len(names),'e.g.',', '.join(names[:3]))
 print(len(missing),'bloodline assets missing:',sorted({l for l,_ in missing}))
assert not missing,'bloodline coverage'
print(f'{len(bloodlines)} bloodlines x {len(template)} reference resources, tiers, kit, gui art and rigs. OK')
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
# The vampire lines and Bjornheim Hold (bjorn) have a Grimoire landscape (vista_<line>); the other lines fall back to none.
for p in recipes:
 recipe=read(p)
 if recipe.get('type')=='minecraft:smithing_trim':continue  # trim recipes name a pattern, not a result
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
assert names=={p.stem for p in files(world/'structure')}-{'capela','circulo'}-{'penitent_fortress'}  # penitent_fortress left the structure sets on 19/12/2026 (docs/REALMS.md), the asset is kept; the old Overworld Seal sites: tools/world2.py still writes them, the Limiar uses vigil_chapel and moon_circle (tools/limiar_structures.py)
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
# Block texture density pass (tools/density.py): the densified faces must keep the size and alpha of their base; stale ones only warn.
import hashlib
dm=root/'tools/density_manifest.json'
if dm.is_file():
 man=json.loads(dm.read_text(encoding='utf8'));stale=[]
 for stem,ent in man.items():
  cur=a/'textures/block'/(stem+'.png')
  assert cur.is_file(),('density manifest names a missing texture',stem)
  if hashlib.sha1(cur.read_bytes()).hexdigest()!=ent['out']:stale.append(stem);continue
  base=root/'tools/density_base'/(stem+'.png')
  assert base.is_file(),('density base missing',stem)
  assert png_size(base)==png_size(cur),('density changed the size of',stem)
 if stale:print(f"WARNING {len(stale)} block textures changed since the density pass (run python tools/density.py):",', '.join(stale[:6]))
 else:print(f"{len(man)} block textures densified and up to date")
# Glass keeps its translucency (round six): a stained-glass window drawn at alpha 170 to 240 under a translucent render type read as an opaque coloured block
# in the game.  Vanilla's stained glass is alpha 102 on 191 of 256 pixels with a 163 frame, and vanilla ice is alpha 190 everywhere.
import zlib
def png_alpha(p):
 """Alpha channel of an 8-bit PNG as a list of 256..n values (standard library only); None when the file has no alpha at all."""
 b=p.read_bytes();assert b[:8]==b'\x89PNG\r\n\x1a\n',p
 i,idat,plte,trns=8,b'',b'',b''
 while i<len(b):
  n=int.from_bytes(b[i:i+4],'big');t=b[i+4:i+8];d=b[i+8:i+8+n];i+=12+n
  if t==b'IHDR':w,h,depth,ct=int.from_bytes(d[:4],'big'),int.from_bytes(d[4:8],'big'),d[8],d[9]
  elif t==b'IDAT':idat+=d
  elif t==b'PLTE':plte=d
  elif t==b'tRNS':trns=d
 if ct in (0,2):return None
 assert depth==8 or ct==3,(p,depth,ct)
 bpp={4:2,6:4,3:1}[ct];row=w*bpp if depth==8 else (w*depth+7)//8
 raw=zlib.decompress(idat);out=[];prev=bytearray(row);pos=0
 for _ in range(h):
  f=raw[pos];line=bytearray(raw[pos+1:pos+1+row]);pos+=1+row
  for x in range(row):
   a=line[x-bpp] if x>=bpp else 0;c=prev[x-bpp] if x>=bpp else 0;u=prev[x]
   if f==1:line[x]=(line[x]+a)&255
   elif f==2:line[x]=(line[x]+u)&255
   elif f==3:line[x]=(line[x]+(a+u)//2)&255
   elif f==4:
    pa,pb,pc=abs(u-c),abs(a-c),abs(a+u-2*c);line[x]=(line[x]+(a if pa<=pb and pa<=pc else u if pb<=pc else c))&255
  prev=line
  if ct==6:out+=line[3::4]
  elif ct==4:out+=line[1::2]
  elif depth==8:out+=[trns[v] if v<len(trns) else 255 for v in line]
  else:
   bits=[(line[k//(8//depth)]>>(8-depth*(k%(8//depth)+1)))&(2**depth-1) for k in range(w)]
   out+=[trns[v] if v<len(trns) else 255 for v in bits]
 return out
bad=[]
for p in sorted((a/'textures/block').glob('*.png')):
 n=p.stem
 stained=re.fullmatch(r'[a-z]+_stained_glass',n);edge=re.fullmatch(r'[a-z]+_stained_glass_pane_top',n)
 if not (stained or edge or n=='sorrow_ice'):continue
 al=png_alpha(p)
 if al is None:bad.append((n,'no alpha channel'));continue
 part=[v for v in al if 0<v<255]
 if not part:bad.append((n,'no translucent pixel'))
 elif stained and (sum(1 for v in al if 60<=v<=135)<len(al)*4//10 or max(al)>200):bad.append((n,'under 40 percent of the pixels at vanilla stained-glass alpha (60 to 135), or a pixel above 200; it would read opaque'))
 elif n=='sorrow_ice' and max(al)>200:bad.append((n,'ice must stay at vanilla ice alpha (190)'))
# every texture a translucent block model draws, other than particle and cutout props, keeps the same promise when it is named glass
for m in sorted((a/'models/block').glob('*.json')):
 j=read(m)
 if j.get('render_type')!='minecraft:translucent':continue
 for k,v in j.get('textures',{}).items():
  tn=v.split(':')[-1].split('/')[-1]
  if k=='particle' or not re.search(r'glass|_ice$|chalice|_moon$|_sun$',tn) or tn in ('mirror_glass',):continue
  f=a/'textures/block'/(tn+'.png')
  if f.is_file():
   al=png_alpha(f)
   if al is None or not any(0<x<255 for x in al):bad.append((m.stem+' uses '+tn,'translucent render type on a texture with no translucent pixel'))
assert not bad,('glass or ice that would render opaque',sorted(set(bad))[:12])
print('glass and ice textures translucent where vanilla\'s are')
if len(sys.argv)>1:
 with zipfile.ZipFile(sys.argv[1]) as jar:
  assert not jar.testzip()
  assert 'br/noctis/Noctis.class' in jar.namelist()
  assert not any('Preview' in x or 'Showcase' in x or 'world_preset/flat.json' in x for x in jar.namelist())
  assert all(p.relative_to(res).as_posix() in jar.namelist() for p in res.rglob('*') if p.is_file() and 'test_instance' not in p.parts)
print(f"{len(items)} item definitions, {len(recipes)} recipes, {len(names)} structures, {len(files(world/'biome'))} biomes, {len(files(root/'blockbench','bbmodel'))} rigs. OK")
# Translations: every lang file parses, placeholders match, no orphan keys (tools/i18n.py --check).
import subprocess
r=subprocess.run([sys.executable,str(root/'tools/i18n.py'),'--check'],capture_output=True,text=True,encoding='utf8')
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else '')
assert r.returncode==0,r.stdout+r.stderr
# Brazilian Portuguese: articles and contractions, European forms, English leftovers, one name per concept, options-screen widths (tools/ptbr_lint.py; docs/PTBR_GLOSSARY.md).
r=subprocess.run([sys.executable,str(root/'tools/ptbr_lint.py')],capture_output=True,text=True,encoding='utf8')
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else '')
assert r.returncode==0,r.stdout+r.stderr
# The Guide book: pages, links, lang keys, recipes, pictures (tools/guide_check.py; docs/GUIDE.md).
r=subprocess.run([sys.executable,str(root/'tools/guide_check.py')],capture_output=True,text=True,encoding='utf8')
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else '')
assert r.returncode==0,r.stdout+r.stderr
# Place names: lexicon current, every structure has a culture and a kind, no ugly or blocked name, 5000 placements unique, golden file (tools/place_names.py; docs/PLACE_NAMES.md).
r=subprocess.run([sys.executable,'-I',str(root/'tools/place_names.py'),'--check'],capture_output=True,text=True,encoding='utf8',timeout=300)
print(r.stdout.strip().splitlines()[0] if r.stdout.strip() else '')
assert r.returncode==0,r.stdout+r.stderr
# The ores of the realms: every ore has its block pieces, loot, tags, lang and a feature in one realm only (tools/ore_check.py; docs/ORES.md).
_r=subprocess.run([sys.executable,str(root/'tools/ore_check.py')],capture_output=True,text=True,encoding='utf8')
print(_r.stdout.strip().splitlines()[-1] if _r.stdout.strip() else '')
assert _r.returncode==0,_r.stdout+_r.stderr
# The plain gear layer: tools, armour, metal items, mob materials and their blocks have every asset, name and recipe (tools/gear_check.py; docs/GEAR.md).
_r=subprocess.run([sys.executable,str(root/'tools/gear_check.py')],capture_output=True,text=True,encoding='utf8')
print(_r.stdout.strip().splitlines()[-1] if _r.stdout.strip() else '')
assert _r.returncode==0,_r.stdout+_r.stderr
# The UI component sheets are the output of tools/ui_kit.py (docs/UI.md); needs Pillow, like the script itself.
_r=subprocess.run([sys.executable,str(root/'tools/ui_kit.py'),'--check'],capture_output=True,text=True,encoding='utf8')
print((_r.stdout.strip().splitlines() or [''])[-1])
assert _r.returncode==0,_r.stdout+_r.stderr
# Surface structures never use a vanilla beard: a rigid jigsaw under a beard leaves slabs of dirt in the air over valleys (docs/GENERATION.md).
import subprocess
_r=subprocess.run([sys.executable,str(root/'tools/grounding.py'),'--check'],capture_output=True,text=True)
assert _r.returncode==0,_r.stdout+_r.stderr
# Structures do not take the world's water into their blocks (waterlogged stairs and lanterns made water pour into underground rooms; tools/waterproof.py).
_r=subprocess.run([sys.executable,str(root/'tools/waterproof.py'),'--check'],capture_output=True,text=True)
assert _r.returncode==0,_r.stdout+_r.stderr
# Tents and stalls close at the ridge and rest on something; no lamp or lamp post floats (tools/canopy_lint.py).
_r=subprocess.run([sys.executable,str(root/'tools/canopy_lint.py')],capture_output=True,text=True,encoding='utf8')
print((_r.stdout.strip().splitlines() or [''])[-1])
assert _r.returncode==0,_r.stdout+_r.stderr
# Furniture and props make sense: no bed, rack, seat, lectern, sign or banner in a way that cannot work (tools/coherence_lint.py; hard counts may not rise over tools/coherence_baseline.json).
_r=subprocess.run([sys.executable,str(root/'tools/coherence_lint.py'),'--check'],capture_output=True,text=True,encoding='utf8')
print((_r.stdout.strip().splitlines() or [''])[-1])
assert _r.returncode==0,_r.stdout+_r.stderr
# The structure miniatures of the world map: one for every structure, bounded in size, deterministic (tools/atlas_minis.py --check; docs/ATLAS.md section 13).
_r=subprocess.run([sys.executable,'-I',str(root/'tools/atlas_minis.py'),'--check'],capture_output=True,text=True,encoding='utf8',timeout=600)
print((_r.stdout.strip().splitlines() or [''])[-1])
assert _r.returncode==0,_r.stdout+_r.stderr
# The Road of Realms: every step's requirement is obtainable in survival and each realm really is the source of what the road takes from it (tools/road_check.py).
_r=subprocess.run([sys.executable,str(root/'tools/road_check.py')],capture_output=True,text=True,encoding='utf8')
print(_r.stdout.strip().splitlines()[-1] if _r.stdout.strip() else _r.stderr)
assert _r.returncode==0,'road_check failed: '+_r.stdout+_r.stderr
# The campaign spine: every flag read is set and every flag set is read, every story scene, thread step and ending is reachable, every speaker has a name, en/pt agree (tools/story_check.py; docs/LORE.md 'Story depth round').
_r=subprocess.run([sys.executable,str(root/'tools/story_check.py')],capture_output=True,text=True,encoding='utf8')
print((_r.stdout.strip().splitlines() or [''])[0 if _r.returncode==0 else -1])
assert _r.returncode==0,_r.stdout+_r.stderr
# Every advancement the code awards by name exists (Deeds.award ignores a missing id in silence).
_ids=set()
for _f in (root/'src/main/java/br/noctis').glob('*.java'):
 for _line in _f.read_text(encoding='utf8').splitlines():
  if 'Deeds.award(' in _line:_ids.update(re.findall(r'"([a-z_0-9]+)"',_line.split('Deeds.award(',1)[1]))
_missing=sorted(i for i in _ids if not i.endswith('_') and not (d/'advancement'/(i+'.json')).is_file())
assert not _missing,'advancements awarded but not defined: %s'%_missing
# The recipe book: every recipe has an unlock advancement, and they are current (tools/recipe_unlocks.py).
_r=subprocess.run([sys.executable,str(root/'tools/recipe_unlocks.py'),'--check'],capture_output=True,text=True,encoding='utf8')
print((_r.stdout.strip().splitlines() or [''])[-1])
assert _r.returncode==0,_r.stdout+_r.stderr
# The mod's money (docs/TRADE.md): the shop catalogues match tools/trade_data.py and no chest still pays in emeralds (tools/coin_loot.py).
for _t in ('trade_data.py','coin_loot.py','income_sim.py'):
 _r=subprocess.run([sys.executable,str(root/'tools'/_t),'--check'],capture_output=True,text=True,encoding='utf8')
 print((_r.stdout.strip().splitlines() or [''])[-1])
 assert _r.returncode==0,_r.stdout+_r.stderr
