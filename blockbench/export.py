"""Export the three Noctis Blockbench rigs. Python 3.10+, no dependencies."""
import json,base64
from pathlib import Path
base=Path(__file__).parent
assets=base.parent/'src/main/resources/assets/noctis'
for name in [p.stem for p in base.glob('*.bbmodel')]:
 d=json.loads((base/(name+'.bbmodel')).read_text(encoding='utf8'))
 t=d['textures'][0]
 p=assets/'textures/entity'/f'{name}.png';p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(base64.b64decode(t['source'].split(',')[1]))
 cubes={c['uuid']:c for c in d['elements']}
 groups={c['uuid']:c for c in d.get('groups',[])}
 parts=[];clips=[]
 def add(node,parent,origin):
  g=groups.get(node['uuid'],node);x,y,z=g['origin'];boxes=[]
  parts.append(dict(name=g['name'],parent=parent,pivot=[origin[0]-x,origin[1]-y,z-origin[2]],boxes=boxes))
  for child in node['children']:
   if isinstance(child,dict):add(child,g['name'],[x,y,z]);continue
   c=cubes[child];a,b,e=c['from'];X,Y,Z=c['to']
   boxes.append([*c['uv_offset'],x-X,y-Y,e-z,X-a,Y-b,Z-e])
 for g in d['outliner']:add(g,'root',[0,24,0])
 for a in d['animations']:
  for k,track in a['animators'].items():
   keys=sorted([ [v['time']]+[float(v['data_points'][0][axis]) for axis in 'xyz'] for v in track['keyframes'] if v['channel']=='rotation'])
   if keys:clips.append(dict(bone=track['name'],clip=a['name'],duration=a['length'],keys=keys))
 path=assets/'rigs'/f'{name}.json';path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(dict(parts=parts,tracks=clips)))

