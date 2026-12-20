"""How empty is a giant structure? A measurable answer for every template outside the towns.

For each structure the pieces are stitched into one grid (audit_structures.Scene) and these are measured:

  indoor      roofed standing cells (floor below, two free cells, a ceiling within 13 blocks)
  furn/k      furnishing blocks (tables, beds, shelves, racks, altars, statues, ...) per 1000 indoor cells
  kinds       distinct furnishing block names
  decor/k     soft dressing (carpets, banners, candles, lanterns, curtains, webs, bones) per 1000 indoor cells
  cont/k      containers (chests, barrels, trapped chests) per 1000 indoor cells, and how many carry a loot table
  books       bookshelves, lecterns and chiseled bookshelves: the story carriers (phase 7: wall signs are NOT carriers, they are counted apart as `signs`)
  bare%       share of indoor cells with no furnishing or decor block within 2 cells (the empty look)
  rooms       rooms recorded in tools/rooms_log/<id>.json and how many have a kind other than hall/none
  score       one number 0..100, so the structures can be ranked (see weights in score())

    python tools/emptiness.py                  table of all structures outside the towns
    python tools/emptiness.py crimson_castle   details of one
    python tools/emptiness.py --json out.json
"""
from pathlib import Path
import json, re, sys
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_structures as AS
import audit_interiors as AI

ROOT = Path(__file__).resolve().parents[1]
FURN = AI.FURN
DECOR = re.compile(r'(carpet|_rug|rug_|banner|candle|lantern|candelabr|chandelier|sconce|curtain|drapery|cobweb|bone|skull|skeleton|chain$|painting|tapestry|'
                   r'blood_pool|spilled|splatter|pot$|flower_pot|crate|sack|hay|bell$|brazier|torch)')
CONT = re.compile(r'(^|_)chest$|^barrel$|shulker_box$|^dispenser$')
BOOKS = re.compile(r'(bookshelf|bookcase|lectern|chiseled_bookshelf|library)')           # story carriers (before phase 7 this regex also counted every sign)
SIGNS = re.compile(r'(_sign$|wall_sign|hanging_sign)')
DEADROOM = {'hall', 'none', 'room', ''}


def measure(sid):
    sc = AS.Scene(sid)
    w, solid, free, ceil = AS.walkable(sc)
    indoor = w & ceil
    n_in = int(indoor.sum())
    names = np.array(sc.names + ['air'])
    ids_f = np.array([bool(FURN.search(n)) for n in names])
    ids_d = np.array([bool(DECOR.search(n)) for n in names])
    ids_c = np.array([bool(CONT.search(n)) for n in names])
    ids_b = np.array([bool(BOOKS.search(n)) for n in names])
    ids_s = np.array([bool(SIGNS.search(n)) for n in names])
    ids_l = np.array([n == 'lectern' for n in names])
    g = sc.g
    # the generator keeps the same block entity for repeated cells: count real block cells
    f = ids_f[g]
    d = ids_d[g]
    c = ids_c[g]
    b = ids_b[g]
    sg = ids_s[g]
    lc = ids_l[g]
    kinds = {}
    for i in np.unique(g[f]):
        kinds[names[i]] = int((g == i).sum())
    loot = 0
    contents = 0
    for pos, nb in sc.tiles.items():
        nm = sc.name_at(*pos)
        if CONT.search(nm):
            contents += 1
            if 'LootTable' in nb:
                loot += 1
    spawners = sum(1 for pos in sc.tiles if sc.name_at(*pos) == 'spawner')
    dress = ndimage.maximum_filter((f | d | c | b).astype(np.uint8), size=(5, 4, 5)) > 0
    bare = int((indoor & ~dress).sum())
    rooms = []
    lf = ROOT / 'tools/rooms_log' / (sid + '.json')
    if lf.exists():
        try:
            rooms = json.loads(lf.read_text(encoding='utf-8')).get('rooms', [])
        except Exception:
            rooms = []
    kinds_r = [r.get('kind', '') for r in rooms if isinstance(r, dict)]
    fn_rooms = sum(1 for k in kinds_r if k and k not in DEADROOM)
    res = dict(id=sid, size=list(sc.size), indoor=n_in, furn=int(f.sum()), kinds=len(kinds), decor=int(d.sum()), cont=int(c.sum()), loot=loot, spawners=spawners,
               books=int(b.sum()), signs=int(sg.sum()), lecterns=int(lc.sum()), bare_pct=round(100 * bare / max(n_in, 1), 1), rooms=len(kinds_r), fn_rooms=fn_rooms, top=sorted(kinds.items(), key=lambda kv: -kv[1])[:8])
    k = max(n_in, 1) / 1000
    res['furn_k'] = round(res['furn'] / k, 1)
    res['decor_k'] = round(res['decor'] / k, 1)
    res['cont_k'] = round(res['cont'] / k, 1)
    res['score'] = score(res)
    return res


def score(r):
    """0..100. A castle reads as furnished at about 25 furnishing blocks per 1000 indoor cells, 12 distinct kinds, 6 containers per 1000 cells,
    little bare floor, many rooms with a function. Each term is capped at its target."""
    t = lambda v, goal: min(v / goal, 1.0)
    return round(100 * (0.30 * t(r['furn_k'], 25) + 0.15 * t(r['kinds'], 24) + 0.15 * t(r['cont_k'], 6) + 0.20 * (1 - r['bare_pct'] / 100) + 0.10 * t(r['fn_rooms'], 20) + 0.10 * t(r['books'], 40)), 1)


def main():
    argv = sys.argv[1:]
    jpath = argv[argv.index('--json') + 1] if '--json' in argv else None
    args = [a for a in argv if not a.startswith('--') and a != jpath]
    singles, dun = AS.structure_ids()
    ids = args or (singles + dun)
    out = []
    for sid in ids:
        try:
            out.append(measure(sid))
        except Exception as e:      # a structure the stitcher cannot read is reported, not hidden
            print('skip', sid, type(e).__name__, e)
    out.sort(key=lambda r: r['score'])
    if jpath:
        Path(jpath).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('%-24s %-13s %6s %6s %5s %6s %6s %5s %5s %5s %6s %5s %6s' % ('structure', 'size', 'indoor', 'furn/k', 'kinds', 'decor/k', 'cont/k', 'loot', 'books', 'bare%', 'rooms', 'func', 'score'))
    for r in out:
        print('%-24s %-13s %6d %6.1f %5d %6.1f %6.1f %5d %5d %5.1f %6d %5d %6.1f' % (r['id'], 'x'.join(map(str, r['size'])), r['indoor'], r['furn_k'], r['kinds'], r['decor_k'],
              r['cont_k'], r['loot'], r['books'], r['bare_pct'], r['rooms'], r['fn_rooms'], r['score']))
    if len(out) == 1:
        print(out[0]['top'])


if __name__ == '__main__':
    main()
