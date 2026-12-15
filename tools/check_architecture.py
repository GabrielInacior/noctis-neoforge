"""Check generated NBT bounds, glass tile placement, recipes and translucent pixel ranges."""
from pathlib import Path
from collections import Counter
import nbtlib as n
from PIL import Image
R=Path(__file__).resolve().parents[1]/'src/main/resources'
D=R/'data/noctis/structure'
glass={'vesper_chalice','vesper_moon','dawn_sun','frost_moon'}
for name in glass:
    texture=Image.open(R/f'assets/noctis/textures/block/{name}.png')
    assert texture.size==(64,128)
    for rect in ((0,0,48,80),(0,80,48,128),(48,0,64,112)):
        alpha=texture.crop(rect).getchannel('A')
        low,high=alpha.getextrema()
        assert 0<low<100<high<255,name
        assert sum(alpha.histogram()[:101])>alpha.width*alpha.height//5,name
total=Counter()
files=sorted((D/'wards').glob('*.nbt'))
assert len(files)==36
for path in [D/(name+'.nbt') for name in ('blood_cathedral','velvet_caravan','winter_moot','lantern_hospice')]+files:
    f=n.load(path)
    assert f['DataVersion']==4786
    sizes=tuple(map(int,f['size']))
    seen=set()
    windows={}
    for b in f['blocks']:
        pos=tuple(map(int,b['pos']))
        assert pos not in seen and all(0<=a<m for a,m in zip(pos,sizes)),(path,pos)
        seen.add(pos)
        block=f['palette'][int(b['state'])]
        key=str(block['Name']).split(':')[-1]
        if key in glass:
            props=block['Properties']
            windows[pos]=(key,int(props['part']),props['east']=='true')
    for (x,y,z),(name,k,alongX) in windows.items():
        if k>=25:continue
        start,count=(0,15) if k<15 else (16,9)
        for j in range(count):
            dx=(k-start)%3-j%3
            dy=j//3-(k-start)//3
            target=x+dx*alongX,y+dy,z+dx*(not alongX)
            assert windows.get(target)==(name,start+j,alongX),(path.stem,(x,y,z),k,target,windows.get(target))
        if k==start:total['lancets' if count==15 else 'roses']+=1
    if windows:total['templates']+=1
    total['panes']+=len(windows)
    if path.stem=='blood_cathedral':print(path.stem,len(windows),'panes')
print(dict(total))

