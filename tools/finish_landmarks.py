"""Apply after world2.py. Only edits the four original Overworld landmarks."""
from math import hypot, sin, atan2
from pathlib import Path
import gzip
import io
import nbtlib as n

ROOT = Path(__file__).resolve().parents[1] / 'src/main/resources/data/noctis/structure'


def cathedral(block):
    # Two faces of each rose share a luminous core. The nave used to see its backing blocks.
    for z in (8, 45):
        for x in range(-7, 8):
            for y in range(-7, 8):
                r = hypot(x, y)
                if r > 7.25:
                    continue
                petal = abs(sin(4*atan2(y,x)))
                trim = r > 6.45 or 4.6 < r < 5.12 or (petal < .18 and r > 2)
                color = ('yellow' if r < 1.1 else 'orange' if r < 2.1 else
                         'red' if r < 4.6 else 'magenta' if petal > .8 else 'purple')
                block(26+x,19+y,z,'polished_blackstone' if trim else 'ochre_froglight')
                for face in (-1,1):
                    frame = 'chiseled_tuff_bricks' if r>6.45 else 'polished_blackstone_bricks'
                    block(26+x,19+y,z+face,frame if trim else color+'_stained_glass')
    # Pipe organ, dark oak case, bronze mouths and lit choir steps.
    for side in (-1,1):
        for i,h in enumerate((8,10,12,10,8,7,9,11)):
            x=26+side*(i+1)
            for y in range(1,h+1):
                mat = 'dark_oak_planks' if y<4 else 'polished_basalt' if i%2 else 'polished_diorite'
                block(x,y,44,'waxed_cut_copper' if y in (3,h) else mat)
            if i in (0,3,6):
                block(x,4,43,'polished_blackstone_bricks')
                block(x,5,43,'red_candle',lit='true',candles='3')
        for z in (15,23,31):
            x=26+side*6
            block(x,1,z,'polished_blackstone_bricks')
            block(x,2,z,'polished_blackstone_wall')
            block(x,3,z,'gold_block')
            block(x,4,z,'white_candle',lit='true',candles='4')
    for z in range(9,38):
        for x in range(-2,3):
            if z==26 and x==0:
                continue
            edge=abs(x)
            color='black' if edge==2 else 'red'
            if abs(z%8-4)+edge==2:
                color='yellow' if edge==2 else 'orange'
            block(26+x,1,z,color+'_carpet')


def square(block, clan):
    # A compass medallion around each fountain. Inlaid roads lead to the gates.
    stone,trim,light,cloth = [
        ('polished_blackstone','red_nether_bricks','ochre_froglight','red'),
        ('polished_deepslate','blue_terracotta','pearlescent_froglight','light_blue'),
        ('stone_bricks','waxed_cut_copper','ochre_froglight','orange')][clan]
    for u in range(-10,11):
        for v in range(-10,11):
            a,b=sorted((abs(u),abs(v)))
            r=hypot(u,v)
            if r<3.4:
                block(32+u,0,32+v,light if a==b else stone)
            elif 4.4<r<7.2 or b<=9 and a<=1:
                mat=trim if 5.4<r<6.5 or a==1 else stone
                if a==0 and b in (5,9) or a==b==4:
                    mat=light
                block(32+u,0,32+v,mat)
    for z in range(3,22):
        for side in (-1,1):
            block(32+side*2,0,z,light if z%6==0 else trim)
    for side in (-1,1):
        for dx in (-1,0,1):
            x=32+side*6+dx
            for y in range(5+abs(dx),10):
                block(x,y,0,('yellow' if abs(y-7)+abs(dx)==1 else cloth)+'_wool')
            block(x,10,0,'dark_oak_slab')


def finish(name, clan):
    path=ROOT/(name+'.nbt')
    f=n.load(path)
    palette=f['palette']
    by_pos={tuple(map(int,b['pos'])):b for b in f['blocks']}
    assert len(by_pos)==len(f['blocks'])
    def put(x,y,z,mat,**props):
        pos=(x,y,z)
        assert all(0<=p<m for p,m in zip(pos,f['size']))
        state=n.Compound(Name=n.String('minecraft:'+mat))
        if props:
            state['Properties']=n.Compound({k:n.String(v) for k,v in props.items()})
        if state not in palette:
            palette.append(state)
        b=by_pos.get(pos)
        if b is None:
            b=n.Compound(pos=n.List[n.Int](pos))
            f['blocks'].append(b)
            by_pos[pos]=b
        else:
            assert 'nbt' not in b
            if y!=0:
                assert not palette[b['state']]['Name'].startswith('noctis:')
        b['state']=n.Int(palette.index(state))
    if clan<0:
        cathedral(put)
    else:
        square(put,clan)
    buf=io.BytesIO()
    f.write(buf)
    path.write_bytes(gzip.compress(buf.getvalue(),mtime=0))
    print(name,len(by_pos))


if __name__=='__main__':
    for i,name in enumerate(('blood_cathedral','vesper_city','fang_hold','hunter_village')):
        finish(name,i-1)
