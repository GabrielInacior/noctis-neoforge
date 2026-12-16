import sys, glob, re
from collections import Counter
from multiprocessing import Pool
sys.path.insert(0,'.')
import sgrid
ROOT='../src/main/resources/data/noctis/structure/'
def one(p):
    size,pal,b=sgrid.load(p)
    c=Counter()
    for s in b.values():
        c[pal[s][0].split(':')[-1]]+=1
    return c
if __name__=='__main__':
    files=glob.glob(ROOT+'**/*.nbt',recursive=True)
    tot=Counter()
    with Pool(8) as pool:
        for c in pool.imap_unordered(one,files,chunksize=8): tot.update(c)
    pat=re.compile(r'(lantern|candle|torch|chain|skull|skeleton|bone|stake|spike|impal|pike|cage|gibbet|rib|corpse|body|head|banner|hook|trophy|totem|pyre|brazier|chandelier|candelabra|sconce|lamp|cross|crucifix|hanging|noose|gallows|effigy|ossuary)')
    rows=sorted(((n,c) for n,c in tot.items() if pat.search(n)),key=lambda x:-x[1])
    for n,c in rows: print(c,n)
