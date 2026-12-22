"""Validate the exported jigsaw tree of every multi-tile dungeon without loading the game."""
from pathlib import Path
import gzip, json, re, struct
D = Path(__file__).resolve().parents[1] / 'src/main/resources/data/noctis'
S = D / 'structure'
W = D / 'worldgen'
def values(raw, key):
    # NBT strings use a tag type byte and two big-endian, length-prefixed strings.
    prefix = b'\x08' + struct.pack('>H', len(key)) + key.encode()
    for hit in re.finditer(re.escape(prefix),raw):
        start = hit.end()
        length = int.from_bytes(raw[start:start+2], 'big')
        yield raw[start+2:start+2+length].decode()
def verify(folder):
    sid = folder.name
    children = {}
    targets, sockets = set(), set()
    for path in [S/(sid+'.nbt'), *folder.glob('*.nbt')]:
        raw = gzip.decompress(path.read_bytes())
        key = 'noctis:' + path.relative_to(S).with_suffix('').as_posix()
        pool = json.loads((W/'template_pool'/(key[7:]+'.json')).read_text())
        assert pool['elements'][0]['element']['location']==key,key
        children[key] = [t for t in values(raw,'pool') if t.startswith('noctis:')]
        for field, bucket in [('target',targets),('name',sockets)]:
            for tag in values(raw,field):
                if tag.startswith('noctis:'+sid+'/c'):
                    assert tag not in bucket,tag
                    bucket.add(tag)
    assert sockets==targets and len(targets)==len(children)-1,(sid,len(targets),len(children))
    seen=set()
    todo=[('noctis:'+sid,0)]
    depth=json.loads((W/'structure'/(sid+'.json')).read_text())['size']
    while todo:
        key,level=todo.pop()
        assert key not in seen and level<=depth,(key,level,depth)
        seen.add(key)
        todo.extend((dest,level+1) for dest in children[key])
    assert seen==children.keys(), (sid,children.keys()-seen)
    return len(seen)
folders=list((S/'dungeons').iterdir())
print(len(folders),'dungeons,',sum(map(verify,folders)),'reachable templates')
# parent connectors and the distance box: a tile outside either is silently never placed
import subprocess,sys
subprocess.run([sys.executable,__file__.replace('check_dungeons','repair_jigsaws'),'--check'],check=True)
